"""Audit frozen historical utility and contact-position predictions."""
import argparse
import json
from pathlib import Path
import subprocess
from time import perf_counter

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score
from threadpoolctl import threadpool_limits

from .config import load_config
from .finalist_data import dump
from .finalist_metrics import bootstrap_counts, intervals
from .model import _xy, aggregate_sequences, build_pipeline, predict_frames
from .sequence_io import sha256_file
from .splits import read_table


def utility(out):
    root = Path("reports/final-research")
    source = root / "pairs_incumbent_test.csv"
    pairs = read_table(source)
    probs = read_table(root / "probabilities_test.csv").set_index("sequence_id")
    ledger = read_table(root / "routing_incumbent_test.csv")
    locks = json.loads((root / "selection_lock.json").read_text())
    settings = locks["models"]["incumbent"]["routing"]["policy_config"]
    classes = json.loads((root / "metrics.json").read_text())["classes"]
    keys = [f"incumbent__p_{label}" for label in classes]
    first, second = [probs.loc[pairs[f"contact{i}_sequence_id"], keys].to_numpy() for i in (1, 2)]
    predicted = np.asarray(classes)
    assert np.array_equal(predicted[first.argmax(axis=1)], pairs.first_pred)
    assert np.array_equal(predicted[((first+second)/2).argmax(axis=1)], pairs.fused_pred)
    a, b = (pairs[f"{col}_pred"] == pairs.label for col in ("first", "fused"))
    gain = b.astype(int) - a.astype(int)
    assert np.array_equal(gain, pairs.gain)
    counts = {"rescue": int((~a & b).sum()), "harm": int((a & ~b).sum()),
              "neutral": int((a & b).sum()), "unresolved": int((~a & ~b).sum())}
    assert len(gain) == 147 and counts["rescue"] == 7 and counts["harm"] == 5
    n = len(pairs)
    cost = settings["contact_cost"]
    assert cost == .05 and all(locks["models"]["incumbent"]["routing"]["selected_by_budget"].get(str(cap)) is None
                               for cap in settings["budgets"])
    weights, inverse = bootstrap_counts(pairs.material_id, pairs.label, 2000, 42)
    sizes = weights @ np.bincount(inverse)
    net_gain = weights @ np.bincount(inverse, weights=gain)
    rescue = weights @ np.bincount(inverse, weights=gain == 1)
    delta = net_gain / sizes
    bounds, random_controls = {}, []
    for cap in settings["budgets"]:
        limit = int(np.floor(cap * n))
        best = min(counts["rescue"], limit) / n
        bounds[str(cap)] = {
            "capacity": limit, "exercised": min(counts["rescue"], limit), "accuracy_gain": best,
            "utility": {str(c): best * (1-c) for c in settings["cost_sensitivity"]},
            "utility_at_primary_cost_95": intervals(
                np.minimum(rescue, np.floor(cap*sizes)) * (1-cost) / sizes),
        }
        for method, group in ledger[ledger.budget == cap].groupby("policy"):
            group = group.set_index("episode_id").loc[pairs.episode_id]
            mask = group.requested.to_numpy()
            np.testing.assert_array_equal(np.where(mask, pairs.fused_pred, pairs.first_pred), group.final_prediction)
            count = int(mask.sum())
            earned = mask * (gain.to_numpy()-cost)
            observed = float(earned.mean())
            expected = (count/n)*(float(gain.mean())-cost)
            sampled = (weights @ np.bincount(inverse, weights=earned)) / sizes
            sampled_expected = (count/n)*(delta-cost)
            random_controls.append({"cap": cap, "policy": method, "actual_requests": count,
                                    "observed": observed, "matched_random_expected": expected,
                                    "advantage_95": intervals(sampled-sampled_expected)})
    examples = {}
    for label, select in (("rescue", gain == 1), ("harm", gain == -1)):
        chosen = pairs.loc[select].sort_values("episode_id").iloc[0]
        examples[label] = {key: chosen[key] for key in (
            "episode_id", "label", "first_pred", "second_pred", "fused_pred", "first_confidence",
            "contact1_sequence_id", "contact2_sequence_id", "catalog_distance", "predicted_catalog_gap")}
        examples[label]["utility_at_primary_cost_if_requested"] = float(chosen.gain - cost)
    dump(out / "utility.json", {
        "source_sha256": sha256_file(source), "probability_sha256": sha256_file(root / "probabilities_test.csv"),
        "policy_sha256": sha256_file(root / "selection_lock.json"),
        "code_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "pairs": n, "catalogs": int(pairs.material_id.nunique()),
        "first_accuracy": float(a.mean()), "fused_accuracy": float(b.mean()), "counts": counts,
        "always_two_raw_gain": float(gain.mean()), "break_even_cost": float(gain.mean()),
        "always_two_raw_gain_95": intervals(delta), "always_two_primary_utility_95": intervals(delta-cost),
        "sensitivity": {str(c): float(gain.mean()-c) for c in settings["cost_sensitivity"]},
        "oracle_only_retrospective": bounds, "matched_random": random_controls,
        "examples": examples, "operational_status": "NO_CANDIDATE", "bootstrap_seed": 42, "bootstrap": 2000,
    })


def position(owner, out):
    t0 = perf_counter()
    train, val, test = [read_table(Path("reports/splits") / f"{split}.csv") for split in ("train", "val", "test")]
    for split, frame in zip(("train", "val", "test"), (train, val, test)):
        assert set(frame.split) == {split}
        assert frame.label.astype(str).equals(frame.position_id.astype(str))
        assert frame.sequence_id.nunique() == 6
    all_rows = pd.concat([train, val, test])
    assert (all_rows.groupby("sequence_id").split.nunique() == 1).all()
    assert (all_rows.groupby("md5").split.nunique() == 1).all()
    cfg = load_config(Path("configs/default.yaml"))
    root = owner / "data/demo"
    X, y, _ = _xy(train, root, cfg.image_size)
    model = build_pipeline(cfg).fit(X, y)
    classes = model.classes_.tolist()
    assert classes == json.loads(Path("reports/eval/eval.json").read_text())["classes"]
    inferred = aggregate_sequences(predict_frames(test, root, model, cfg.image_size, cfg.quality), classes)
    old = read_table(owner / "reports/eval/test_sequences_clean.csv").set_index("sequence_id")
    old["pred"] = old.pred.astype(str)
    result = inferred.set_index("sequence_id").loc[old.index]
    assert np.array_equal(old.label, result.label)
    matches = int((old.pred == result.pred).sum())
    report = {"classes": classes, "materials": sorted(all_rows.material_id.unique()),
              "train_contacts_per_class": train.drop_duplicates("sequence_id").label.value_counts().to_dict(),
              "mirrors_historical_predictions": matches == len(old), "refit_matching_count": matches,
              "historical_accuracy": accuracy_score(old.label, old.pred),
              "historical_macro_f1": f1_score(old.label, old.pred, labels=classes, average="macro", zero_division=0),
              "refit_accuracy": accuracy_score(result.label, result.pred),
              "refit_macro_f1": f1_score(result.label, result.pred, labels=classes, average="macro", zero_division=0),
              "test_rows": len(old), "dominant_saved_predictions": old.pred.value_counts().to_dict(),
              "source_sha256": sha256_file(owner / "reports/eval/test_sequences_clean.csv"), "seconds": perf_counter()-t0}
    result[["label", "pred", "confidence"]].to_csv(out / "position_refit.csv")
    dump(out / "position.json", report)
    print(report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--owner", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    with threadpool_limits(limits=2):
        utility(args.out)
        position(args.owner, args.out)
