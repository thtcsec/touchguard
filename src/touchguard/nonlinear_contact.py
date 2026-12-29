"""Fixed training folds and nonlinear Sparsh probes for experiment 03."""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from threadpoolctl import threadpool_limits

from .final_research_models import matrix, predict_probe, train_probe
from .first_contact import BASE, SPEC, MANIFEST, checked, cohort, compare
from .splits import assert_fit_split, read_table


def fold_ids(train):
    assert_fit_split(train, "train")
    rng = np.random.default_rng(42)
    ids = {}
    for _, group in train.groupby("label"):
        catalogs = rng.permutation(sorted(group.material_id.unique()))
        for i, cat in enumerate(catalogs):
            ids[cat] = i % 5 if len(catalogs) > 1 else -1
    return train.material_id.map(ids)


def predict(train, val, vectors):
    assert_fit_split(train, "train")
    if set(train.material_id) & set(val.material_id):
        raise ValueError("Catalog leakage")
    linear = train_probe(train, vectors, SPEC, 42)
    predictions = {"sparsh": predict_probe(linear, val, vectors).argmax(1)}
    weights = 1 / (train.groupby("material_id").label.transform("size") *
                   train.groupby("label").material_id.transform("nunique"))
    x, z = matrix(train, vectors), matrix(val, vectors)
    for name in ("rbf", "centered_rbf"):
        if name == "centered_rbf":
            centers = {s: x[train.sensor_id == s].mean(0) for s in train.sensor_id.unique()}
            x = x - np.stack([centers[s] for s in train.sensor_id])
            z = z - np.stack([centers[s] for s in val.sensor_id])
        scaler = StandardScaler().fit(x)
        head = SVC(C=3, gamma="scale", break_ties=True)
        head.fit(scaler.transform(x), train.label, sample_weight=weights / weights.mean())
        np.testing.assert_array_equal(head.classes_, linear[1].classes_)
        predictions[name] = head.decision_function(scaler.transform(z)).argmax(1)
    return predictions


def run(owner, out):
    rows, lock = cohort()
    path = checked(owner / "data/rct/sprint-sparsh/features.joblib", lock["features"]["frozen_sha256"])
    payload = joblib.load(path)
    if payload["manifest_sha256"] != MANIFEST:
        raise ValueError("Wrong manifest")
    train, val = [rows[rows.split == s] for s in ("train", "val")]
    classes = np.asarray(sorted(train.label.unique()))
    folds = fold_ids(train)
    pieces = []
    for i in range(5):
        held = train[folds == i].copy()
        for name, pred in predict(train[folds != i], held, payload["vectors"]).items():
            held[name] = classes[pred]
        pieces.append(held.assign(fold=i))
    oof = pd.concat(pieces)
    labels = sorted(oof.label.unique())

    def score(frame):
        return {key: [accuracy_score(frame.label, frame[key]),
                      f1_score(frame.label, frame[key], labels=labels, average="macro", zero_division=0)]
                for key in ("sparsh", "rbf", "centered_rbf")}

    cv = {"pooled": score(oof), "folds": [score(p) for p in pieces],
          "labels": labels, "metrics": ["accuracy", "macro_f1"], "n": len(oof)}
    print(cv["pooled"])
    pred = predict(train, val, payload["vectors"])
    ref = read_table(BASE / "final-research/probabilities_val.csv").set_index("sequence_id")
    np.testing.assert_array_equal(classes[pred["sparsh"]], ref.loc[val.index, "incumbent__pred"])
    results = compare(val, classes, {key: np.eye(len(classes))[v] for key, v in pred.items()})
    out.mkdir(parents=True, exist_ok=True)
    oof.to_csv(out / "train_folds.csv")
    val.assign(**{key: classes[v] for key, v in pred.items()}).to_csv(out / "nonlinear_val.csv")
    (out / "nonlinear.json").write_text(json.dumps(
        {"training_cv": cv, "results": results, "classes": classes.tolist()},
        allow_nan=False, indent=2), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--owner", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=BASE / "v2-first-contact")
    args = parser.parse_args()
    with threadpool_limits(limits=2):
        run(args.owner, args.out)
