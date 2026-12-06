"""Verify sprint outputs against the frozen split and emitted decision rows."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

from .finalist_verify import check_classifier, close, read
from .sequence_io import sha256_file
from .sprint import load_assignments
from .sprint_policy import route_context


def verify(folder, baseline):
    assignment = load_assignments(baseline)
    protocol = json.loads((folder / "protocol_lock.json").read_text())
    lock = json.loads((folder / "selection_lock.json").read_text())
    metrics = json.loads((folder / "metrics.json").read_text())
    if protocol["split_sha256"] != sha256_file(baseline / "split_duplicate_aware.csv"):
        raise ValueError("Sprint used another split")
    if protocol["baseline_metrics_sha256"] != sha256_file(baseline / "metrics.json"):
        raise ValueError("Frozen baseline metrics changed")
    if (folder / "model.joblib").exists() and lock["model_sha256"] != sha256_file(folder / "model.joblib"):
        raise ValueError("Sprint model differs from the selection lock")
    classes = lock["classes"]
    val, test = [read(folder / f"probabilities_{split}.csv").set_index("sequence_id") for split in ("val", "test")]
    for split, table in (("val", val), ("test", test)):
        expected = assignment[assignment.split == split]
        actual, reference = table.label.sort_index(), expected.label.sort_index()
        if not actual.index.equals(reference.index) or not np.array_equal(actual, reference):
            raise ValueError(f"Incorrect {split} sequence cohort or labels")
    for name, summary in metrics["test"].items():
        check_classifier(test, name, summary, classes)
    for name, summary in metrics["validation"].items():
        check_classifier(val, name, summary, classes)
    names = [spec[0] for spec in protocol["config"]["models"]]
    winner = max(names, key=lambda name: f1_score(val.label, val[f"{name}__pred"], labels=classes,
                                                  average="macro", zero_division=0))
    if winner != lock["selected"] or winner != metrics["selection"]:
        raise ValueError("Sprint selection differs from validation ranking")
    for split in ("val", "test"):
        pairs = read(folder / f"pairs_{split}.csv")
        ledger = read(folder / f"routing_{split}.csv")
        for side in (1, 2):
            contact = assignment.loc[pairs[f"contact{side}_sequence_id"]]
            if not (contact.split == split).all() or not np.array_equal(contact.label, pairs.label):
                raise ValueError("Replay contact crossed its split or label")
        for rec in metrics["routing"][split]["metrics"]:
            active = ledger[(ledger.policy == rec["policy"]) & (ledger.budget == rec["budget"])]
            active = active.set_index("episode_id").loc[pairs.episode_id]
            request = active.requested.to_numpy()
            final = np.where(request, pairs.fused_pred, pairs.first_pred)
            if not np.array_equal(final, active.final_prediction):
                raise ValueError("Story in the routing ledger differs from the fused score")
            accuracy = float((final == pairs.label).mean())
            close(accuracy, rec["accuracy"])
            close(request.mean(), rec["request_rate"])
            for cost, utility in rec["utility"].items():
                close(accuracy - pairs.first_correct.mean() - float(cost) * request.mean(), utility)
            if rec["policy"] == "context_utility" and not np.array_equal(
                request, route_context(pairs, lock["policy"], rec["budget"])
            ):
                raise ValueError("Context request differs from the frozen policy")
    print(f"Verified sprint split, {len(metrics['test'])} test models, {len(metrics['validation'])} validation models,"
          " and both routing ledgers.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, default=Path("reports/finalist"))
    parser.add_argument("--experiment", type=Path, required=True)
    args = parser.parse_args()
    verify(args.experiment, args.baseline)
