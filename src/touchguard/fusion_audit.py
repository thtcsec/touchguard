"""Reproduce the December validation-only comparison. Run from the repository root."""
import json
from pathlib import Path

import numpy as np
import pandas as pd


def weighted_prediction(first, second):
    """Weight the two distributions by their own maximum class probability."""
    w1 = first.max(axis=1, keepdims=True)
    w2 = second.max(axis=1, keepdims=True)
    return ((w1 * first + w2 * second) / (w1 + w2)).argmax(axis=1)


def interval(draws, delta, counts):
    totals = np.bincount(counts, weights=delta)
    sizes = np.bincount(counts)
    sample = totals[draws].sum(axis=1) / sizes[draws].sum(axis=1)
    return np.quantile(sample, [0.025, 0.975]).round(8).tolist()


def evaluate(directory):
    df = pd.read_csv(directory / "probabilities_val.csv", dtype=str).set_index(
        "sequence_id"
    )
    if not df.index.is_unique:
        raise ValueError("Duplicate sequence ID")
    pairs = pd.read_csv(directory / "pairs_incumbent_val.csv", dtype=str)
    if not (pairs.split.eq("val").all() and df.split.eq("val").all()):
        raise ValueError("Expected validation only")
    if len(pairs) != 159 or not pairs.episode_id.is_unique or pairs.material_id.nunique() != 24:
        raise ValueError("Unexpected cohort")
    prefix = "incumbent__p_"
    cols = [k for k in df if k.startswith(prefix)]
    classes = np.array([k[len(prefix):] for k in cols])
    if len(cols) != 7 or not pairs.label.isin(classes).all():
        raise ValueError("Unexpected class vocabulary")

    def lookup(key):
        rows = df.loc[pairs[key]]
        for col in ("material_id", "label", "sensor_id"):
            if not np.array_equal(rows[col], pairs[col]):
                raise ValueError(f"Unmatched {col}")
        p = rows[cols].to_numpy(dtype=float)
        if not np.allclose(p.sum(axis=1), 1) or (p < 0).any():
            raise ValueError("Invalid probabilities")
        return p

    a, b = lookup("contact1_sequence_id"), lookup("contact2_sequence_id")
    for p, key in [(a, "first_pred"), (b, "second_pred"), ((a+b)/2, "fused_pred")]:
        if not np.array_equal(classes[p.argmax(axis=1)], pairs[key]):
            raise ValueError(f"Failed to reconstruct {key}")
    weighted = classes[weighted_prediction(a, b)]
    labels = pairs.label.to_numpy()
    first = pairs.first_pred.to_numpy() == labels
    equal = pairs.fused_pred.to_numpy() == labels
    correct = weighted == labels
    catalogs, codes = np.unique(pairs.material_id, return_inverse=True)
    draws = np.random.default_rng(711216).integers(len(catalogs), size=(20000, len(catalogs)))
    delta = correct.astype(float) - equal
    net = correct.astype(float) - first - 0.05
    ci_delta, ci_net = (interval(draws, x, codes) for x in (delta, net))
    return {
        "scope": "validation only, descriptive, no deployment change",
        "catalogs": len(catalogs), "pairs": len(labels),
        "first_correct": int(first.sum()), "equal_correct": int(equal.sum()),
        "weighted_correct": int(correct.sum()),
        "equal_rescues": int((equal & ~first).sum()), "equal_harms": int((first & ~equal).sum()),
        "weighted_rescues": int((correct & ~first).sum()), "weighted_harms": int((first & ~correct).sum()),
        "changed_vs_equal": int((weighted != pairs.fused_pred.to_numpy()).sum()),
        "wins_vs_equal": int((delta > 0).sum()), "losses_vs_equal": int((delta < 0).sum()),
        "delta_vs_equal": round(float(delta.mean()), 8), "delta_95": ci_delta,
        "net_vs_first": round(float(net.mean()), 8), "net_95": ci_net,
        "passes_both": ci_delta[0] > 0 and ci_net[0] > 0,
    }


if __name__ == "__main__":
    print(json.dumps(evaluate(Path("reports/final-research")), indent=2))
