"""Run with python -m touchguard.bench21 CACHE. Selection uses validation only."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import softmax
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from .alpha2 import metric_transform
from .studio.engine import CLASSES


def measure(y, p):
    pred = p.argmax(1)
    return dict(
        n=len(y),
        correct=int(sum(pred == y)),
        accuracy=accuracy_score(y, pred),
        macro=f1_score(y, pred, labels=range(7), average="macro", zero_division=0),
    )


def fit(x, y, t, mode="plain", groups=None):
    scale = StandardScaler().fit(x[t])
    z = scale.transform(x).astype(float)
    weights = np.ones(len(t))
    if mode == "metric":
        a, z, _, _, weights = metric_transform(
            groups.iloc[t].assign(split="train"), x[t], x
        )
    if mode == "hard":
        temp = SVC(C=3, break_ties=True).fit(z[t], y[t])
        s = temp.decision_function(z[t])
        weights += np.diff(np.sort(s)[:, -2:], axis=1).ravel() < 1.2
    svm = SVC(
        C=3, break_ties=True, class_weight="balanced" if mode == "balanced" else None
    )
    svm.fit(z[t], y[t], sample_weight=weights)
    return softmax(svm.decision_function(z) * 1.5, axis=1)


def pool(z, method):
    p = softmax(z, axis=-1)
    if method == "last":
        return p[:, -1]
    if method == "attention":
        weights = softmax(p.max(2) * 5, axis=1)
        return (weights[:, :, None] * p).sum(1)
    return p.mean(1)


def make(d, features, t, y):
    results = {}
    for name, x in features.items():
        results[name] = fit(x, y, t)
    for mode in ["metric", "balanced", "hard"]:
        results[mode] = fit(features["sparsh"], y, t, mode, d)
    return results


def main(folder):
    d = pd.read_csv(folder / "meta.csv", dtype={"material_id": str})
    y = np.array([CLASSES.index(k) for k in d.label])
    t, v, h = [np.where(d.split == s)[0] for s in ("train", "val", "test")]
    features = dict(np.load(folder / "features.npz"))
    features["sparsh"] = np.load(folder / "sparsh.npy")
    features["hand"] = np.column_stack(
        [features[k] for k in ("texture", "rgb", "delta")]
    )
    results = make(d, features, t, y)
    for name in ("resnet18", "efficientnet_b0"):
        z = np.load(folder / (name + ".npy"))
        for method in ("mean", "last", "attention"):
            results[name + "_" + method] = pool(z, method)
    for name, members in {
        "portable": ["texture", "hand", "rgb"],
        "hybrid": ["texture", "sparsh", "hand"],
        "ensemble": ["sparsh", "hand", "efficientnet_b0_mean", "resnet18_mean"],
        "deep": ["efficientnet_b0_mean", "resnet18_mean"],
    }.items():
        results[name] = np.mean([results[k] for k in members], axis=0)
    val = {k: measure(y[v], z[v]) for k, z in results.items()}
    best = max(val, key=lambda k: val[k]["accuracy"] + val[k]["macro"])
    # Use the 30th percentile of validation confidence for a target 70% coverage.
    thresholds = {k: float(np.quantile(z[v].max(1), 0.3)) for k, z in results.items()}
    lock = dict(selected=best, thresholds=thresholds, val=val)
    (folder / "selection.json").write_text(json.dumps(lock, indent=2))
    print("Locked", best, val[best], flush=True)
    test = {}
    for k, z in results.items():
        accepted = h[z[h].max(1) >= thresholds[k]]
        test[k] = dict(
            **measure(y[h], z[h]), accepted=measure(y[accepted], z[accepted])
        )
    # Neural networks saw category training contacts. Exclude them from grouped CV.
    cv = {}
    for a, b in StratifiedGroupKFold(5, shuffle=True, random_state=42).split(
        d, y, d.material_id
    ):
        assert not set(d.material_id[a]) & set(d.material_id[b])
        assert not set(d.component_id[a]) & set(d.component_id[b])
        for k, z in make(
            d, {k: features[k] for k in ("hand", "texture", "sparsh")}, a, y
        ).items():
            cv.setdefault(k, np.zeros_like(z))[b] = z[b]
    cv["hybrid"] = (cv["hand"] + cv["texture"] + cv["sparsh"]) / 3
    report = dict(**lock, test=test, unseen={k: measure(y, z) for k, z in cv.items()})
    (folder / "metrics.json").write_text(json.dumps(report, indent=2))
    np.savez(folder / "scores.npz", **results)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
