"""Cross-check a finalist run from its emitted manifests and prediction files."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, log_loss

from .sequence_io import sha256_file


def read(path):
    return pd.read_csv(path, dtype={"material_id": str})


def close(actual, expected):
    if not np.isclose(actual, expected, atol=1e-12, rtol=0):
        raise ValueError(f"Metric mismatch: {actual} vs {expected}")


def verify(root):
    protocol = json.loads((root / "protocol_lock.json").read_text(encoding="utf-8"))
    metrics = json.loads((root / "metrics.json").read_text(encoding="utf-8"))
    split_audit = json.loads((root / "split_audit.json").read_text(encoding="utf-8"))
    classes = metrics["classes"]
    checks = 0
    for name, digest in protocol["split_sha256"].items():
        path = root / f"split_{name}.csv"
        if sha256_file(path) != digest:
            raise ValueError(f"Split integrity failed for {name}")
        assignment = read(path).set_index("sequence_id")
        if not assignment.index.is_unique or set(assignment.split) != {"train", "val", "test"}:
            raise ValueError(f"Invalid split manifest {name}")
        if name != "historical" and (assignment.groupby("material_id").split.nunique() > 1).any():
            raise ValueError(f"Catalog leaked in {name}")
        if name in ("duplicate_aware", "sensitivity"):
            for a, b in split_audit["exact_sequence_edges"] + split_audit["near_sequence_edges"]:
                if assignment.at[a, "split"] != assignment.at[b, "split"]:
                    raise ValueError(f"Copy leaked in {name}")
        path = root / f"predictions_{name}_test.csv"
        if not path.exists() and name == "catalog_only" and split_audit["catalog_assignments_identical"]:
            continue
        predicted = read(path).set_index("sequence_id")
        subset = assignment[assignment.split == "test"]
        if not predicted.label.sort_index().equals(subset.label.sort_index()):
            raise ValueError(f"Prediction rows differ from the held-out cohort in {name}")
        for column in predicted.columns:
            if not column.endswith("__pred"):
                continue
            strategy = column.removesuffix("__pred")
            check_classifier(predicted, strategy, metrics["classification"][f"{name}/{strategy}"], classes)
            checks += 1
    assignment = read(root / "split_duplicate_aware.csv").set_index("sequence_id")
    if metrics["force_ablation"]["supported"]:
        for name in ("force_depth", "deepest_force_cohort"):
            rows = read(root / f"predictions_{name}_test.csv").set_index("sequence_id")
            subset = assignment.loc[rows.index]
            if not (subset.split == "test").all() or not rows.label.equals(subset.label):
                raise ValueError("Force predictions include unexpected contacts")
            check_classifier(rows, name, metrics["classification"][f"duplicate_aware/{name}"], classes)
            checks += 1
    calibrated = read(root / "predictions_selected_calibrated_test.csv")
    if not calibrated.raw__pred.equals(calibrated.calibrated__pred):
        raise ValueError("Temperature scaling changed an argmax")
    for name, metric in (("raw", "test_raw"), ("calibrated", "test_temperature")):
        prob = calibrated[[f"{name}__p_{label}" for label in classes]].to_numpy()
        close(log_loss(calibrated.label, prob, labels=classes), metrics["calibration"][metric]["nll"])
        checks += 1
    for split in ("val", "test"):
        episode = read(root / f"episodes_{split}.csv").set_index("episode_id")
        for n in (1, 2):
            contacts = assignment.loc[episode[f"contact{n}_sequence_id"]]
            if not (contacts.split == split).all() or not np.array_equal(contacts.label, episode.label):
                raise ValueError("Replay episode crosses split or label boundaries")
        decisions = read(root / f"decisions_{split}.csv")
        for result in metrics["replay"][split]["policies"]:
            rows = decisions[(decisions.policy == result["policy"]) & (decisions.budget == result["budget"])]
            if len(rows) != len(episode) or not rows.episode_id.is_unique:
                raise ValueError("Replay cohort differs between policies")
            actual = episode.loc[rows.episode_id]
            final = np.where(rows.requested, actual.fused_pred, actual.first_pred)
            if not np.array_equal(final, rows.final_prediction):
                raise ValueError("Replay prediction does not follow the recorded routing action")
            close((final == rows.label).mean(), result["accuracy"])
            close(rows.requested.mean(), result["request_rate"])
            gain = (final == rows.label).mean() - actual.first_correct.mean()
            close(gain, result["accuracy_gain"])
            for cost, utility in result["utility"].items():
                close(gain - float(cost) * rows.requested.mean(), utility)
            if rows.requested.sum() > int(result["budget"] * len(rows)):
                raise ValueError("Replay policy exceeded contact cap")
            checks += 1
    print(f"Verified {checks} classifier, calibration and routing result groups against saved rows.")


def check_classifier(rows, strategy, result, classes):
    pred = rows[f"{strategy}__pred"]
    prob = rows[[f"{strategy}__p_{label}" for label in classes]].to_numpy()
    np.testing.assert_allclose(prob.sum(axis=1), 1, atol=1e-12, rtol=0)
    if not np.array_equal(np.asarray(classes)[prob.argmax(axis=1)], pred):
        raise ValueError("Saved prediction does not match probability argmax")
    close(accuracy_score(rows.label, pred), result["accuracy"])
    close(f1_score(rows.label, pred, average="macro", labels=classes, zero_division=0), result["macro_f1"])
    close(balanced_accuracy_score(rows.label, pred), result["balanced_accuracy"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", type=Path, default=Path("reports/finalist"))
    verify(parser.parse_args().experiment)
