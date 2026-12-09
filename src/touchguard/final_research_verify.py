"""Recalculate locked research predictions and recorded decisions from saved rows."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .final_research import selection
from .finalist_verify import check_classifier, close
from .sequence_io import sha256_file
from .sprint import load_assignments
from .sprint_policy import route_context


def verify(folder, baseline):
    assignment = load_assignments(baseline)
    protocol, lock, metrics = [json.loads((folder / name).read_text(encoding="utf-8"))
                               for name in ("protocol_lock.json", "selection_lock.json", "metrics.json")]
    if protocol["split_sha256"] != sha256_file(baseline / "split_duplicate_aware.csv"):
        raise ValueError("Research manifest does not match frozen split")
    classes = metrics["classes"]
    tables = {}
    for split in ("val", "test"):
        table = pd.read_csv(folder / f"probabilities_{split}.csv").set_index("sequence_id")
        rows = assignment[assignment.split == split]
        if not table.index.equals(rows.index) or not np.array_equal(table.label, rows.label):
            raise ValueError(f"Different {split} cohort or labels")
        tables[split] = table
    predictions = {}
    for name, summary in metrics["validation"].items():
        table = tables["val"]
        check_classifier(table, name, summary, classes)
        predictions[name] = table[[f"{name}__p_{label}" for label in classes]].to_numpy()
    challenger, retained, order, _ = selection(assignment.loc[tables["val"].index], predictions,
                                               np.asarray(classes), protocol["config"])
    if [challenger, retained, order] != [lock["challenger"], lock["retained"], lock["validation_order"]]:
        raise ValueError("Research winner disagrees with validation data")
    check_classifier(tables["val"], "shallow_reference", metrics["sensitivity_validation"], classes)
    checks = 0
    for name, summary in metrics["test"].items():
        check_classifier(tables["test"], name, summary, classes)
        artifact = folder / f"{name}.joblib"
        if artifact.exists() and sha256_file(artifact) != lock["models"][name]["sha256"]:
            raise ValueError("Saved head differs from lock")
        table = pd.read_csv(folder / f"abstention_{name}.csv").set_index("sequence_id")
        if not table.index.equals(tables["test"].index) or not np.array_equal(table.label, tables["test"].label):
            raise ValueError("Abstention predictions disagree with the frozen cohort")
        for scenario in ("selected", "fixed_cost"):
            accepted = table[f"accept_{scenario}"]
            recorded = metrics["reliability"][name]["metrics"][scenario]
            close(accepted.mean(), recorded["coverage"])
            if accepted.any():
                close(table.loc[accepted, "error"].mean(), recorded["risk"])
            checks += 1
        for split in ("val", "test"):
            pairs = pd.read_csv(folder / f"pairs_{name}_{split}.csv")
            ledger = pd.read_csv(folder / f"routing_{name}_{split}.csv")
            for side in (1, 2):
                contacts = assignment.loc[pairs[f"contact{side}_sequence_id"]]
                if not (contacts.split == split).all() or not np.array_equal(contacts.label, pairs.label):
                    raise ValueError("Episode crossed its split or class boundary")
            for result in metrics["replay"][name][split]["metrics"]:
                selected = ledger[(ledger.policy == result["policy"]) & (ledger.budget == result["budget"])]
                active = selected.set_index("episode_id").loc[pairs.episode_id]
                requested = active.requested.to_numpy()
                pred = np.where(requested, pairs.fused_pred, pairs.first_pred)
                if not np.array_equal(pred, active.final_prediction):
                    raise ValueError("Fused prediction differs from locked schedule")
                accuracy = float((pred == pairs.label).mean())
                close(accuracy, result["accuracy"])
                close(requested.mean(), result["request_rate"])
                for cost, expected in result["utility"].items():
                    close(accuracy - pairs.first_correct.mean() - float(cost) * requested.mean(), expected)
                if result["policy"] == "context_utility" and not np.array_equal(
                    requested, route_context(pairs, lock["models"][name]["routing"], result["budget"])
                ):
                    raise ValueError("Context schedule does not match validation lock")
                checks += 1
    print(f"Verified selection, {len(predictions)} validation probes, {len(metrics['test'])} test probes, "
          f"and {checks} reliability / replay groups.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, default=Path("reports/finalist"))
    parser.add_argument("--experiment", type=Path, required=True)
    args = parser.parse_args()
    verify(args.experiment, args.baseline)
