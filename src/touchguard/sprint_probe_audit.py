"""Apply the fixed sprint calibration and utility protocol to the Sparsh probe."""
import argparse
import json
from pathlib import Path
import subprocess

import joblib
import numpy as np
import pandas as pd

from .finalist_data import dump
from .finalist_metrics import calibrated, fit_temperature, probability_metrics
from .finalist_policy import fit_quality, replay_episodes
from .sequence_io import sha256_file
from .sprint import load_assignments, select
from .sprint_policy import add_calibrated_error, evaluate_routes, fit_contexts, route_context


def load_probe(study, rows, split, classes):
    path = study / f"probabilities_{split}.csv"
    table = pd.read_csv(path).set_index("sequence_id")
    if not table.index.is_unique or set(table.index) != set(rows.index):
        raise ValueError(f"Sparsh {split} cohort differs from its frozen assignment")
    table = table.loc[rows.index]
    if not np.array_equal(table.label, rows.label):
        raise ValueError(f"Sparsh {split} labels differ from its frozen assignment")
    prob = table[[f"sparsh_linear__p_{label}" for label in classes]].to_numpy()
    if not np.allclose(prob.sum(axis=1), 1, atol=1e-12, rtol=0):
        raise ValueError("Invalid Sparsh sequence probabilities")
    return prob


def run(args):
    rows = load_assignments(args.baseline)
    original = json.loads((args.study / "protocol_lock.json").read_text())
    if original["split_sha256"] != sha256_file(args.baseline / "split_duplicate_aware.csv"):
        raise ValueError("Sparsh split lock differs from the frozen finalist manifest")
    config = original["config"]
    classes = np.asarray(sorted(rows.label.unique()))
    qualities = joblib.load(args.cache)["qualities"]
    val = rows[rows.split == "val"]
    validation_probabilities = load_probe(args.study, val, "val", classes)
    temperature = fit_temperature(val, validation_probabilities, classes)
    quality_models = fit_quality(val, validation_probabilities, classes, qualities)
    val_pairs, val_audit = replay_episodes(
        val, validation_probabilities, classes, qualities, quality_models, "val", config["seed"])
    val_pairs = add_calibrated_error(val_pairs, val, validation_probabilities, temperature)
    policy = fit_contexts(val_pairs, config)
    policy["abstain_cost"] = config["abstain_cost"]

    args.out.mkdir(parents=True, exist_ok=False)
    dump(args.out / "selection_lock.json", {
        "model": "sparsh_linear", "git_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True).strip(),
        "parent_protocol_sha256": sha256_file(args.study / "protocol_lock.json"),
        "validation_probabilities_sha256": sha256_file(args.study / "probabilities_val.csv"),
        "temperature": temperature, "policy": policy,
    })
    print(f"Sparsh routing frozen: {policy['selected_by_budget']}", flush=True)
    test = rows[rows.split == "test"]
    probability = load_probe(args.study, test, "test", classes)
    scaled = calibrated(probability, temperature)
    test_pairs, test_audit = replay_episodes(test, probability, classes, qualities, quality_models,
                                           "test", config["seed"])
    test_pairs = add_calibrated_error(test_pairs, test, probability, temperature)
    replay = {}
    for split, pairs, audit in (("val", val_pairs, val_audit), ("test", test_pairs, test_audit)):
        metrics, ledger = evaluate_routes(pairs, policy)
        for budget in config["budgets"]:
            selected = ledger[(ledger.policy == "context_utility") & (ledger.budget == budget)]
            if not np.array_equal(selected.requested, route_context(pairs, policy, budget)):
                raise RuntimeError("Sparsh routing trace differs from its validation lock")
        pairs.to_csv(args.out / f"pairs_{split}.csv", index=False)
        ledger.to_csv(args.out / f"routing_{split}.csv", index=False)
        replay[split] = {"audit": audit, "metrics": metrics}
    decisions = pd.DataFrame(select(test, probability, scaled, qualities, policy), index=test.index)
    errors = classes[probability.argmax(axis=1)] != test.label.to_numpy()
    accepted = decisions.decision == "ACCEPT"
    decisions.assign(label=test.label, predicted=classes[probability.argmax(axis=1)], error=errors).to_csv(
        args.out / "contact_decisions.csv"
    )
    dump(args.out / "metrics.json", {
        "test_probabilities_sha256": sha256_file(args.study / "probabilities_test.csv"),
        "temperature": temperature, "calibration": {
            "raw": probability_metrics(test, probability, classes),
            "scaled": probability_metrics(test, scaled, classes),
        },
        "standalone_accept_or_abstain": {
            "coverage": float(accepted.mean()),
            "selective_risk": float(errors[accepted].mean()) if accepted.any() else None,
            "cost": float(np.where(accepted, errors, config["abstain_cost"]).mean()),
        },
        "routing": replay,
    })
    print(f"Saved {args.out / 'metrics.json'}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path, default=Path("reports/sprint-sparsh"))
    parser.add_argument("--baseline", type=Path, default=Path("reports/finalist"))
    parser.add_argument("--cache", type=Path, default=Path("reports/finalist_verified_features.joblib"))
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args())
