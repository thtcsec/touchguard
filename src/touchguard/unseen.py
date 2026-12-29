"""Evaluate catalog shift, paired replay and Touch-Ex transfer without test tuning."""
import json
from pathlib import Path
import sys

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score
from sklearn.preprocessing import StandardScaler, normalize
from sklearn.svm import SVC
from threadpoolctl import threadpool_limits

from .contact_value import load_pairs
from .final_research_models import train_probe, predict_probe
from .finalist_metrics import bootstrap_counts
from .first_contact import BASE, SPEC, cohort, checked, compare
from .nonlinear_contact import fold_ids
from .splits import read_table, assert_fit_split
from .touch_ex import MAPPING


def representations(x):
    if x.ndim != 3 or x.shape[1:] != (2, 384) or not np.isfinite(x).all():
        raise ValueError("Expected two finite Sparsh windows")
    mean = x.mean(1)
    return dict(mean=mean, temporal=np.column_stack((mean, x[:, 1] - x[:, 0])),
                mid=x[:, 0], deep=x[:, 1])


def fit_scores(train, train_x, target_x):
    assert_fit_split(train, "train")
    w = 1 / (train.groupby("material_id").label.transform("size") *
             train.groupby("label").material_id.transform("nunique"))
    scale = StandardScaler().fit(train_x)
    model = SVC(C=3, gamma="scale", break_ties=True)
    model.fit(scale.transform(train_x), train.label, sample_weight=w / w.mean())
    np.testing.assert_array_equal(model.classes_, sorted(train.label.unique()))
    return model.decision_function(scale.transform(target_x))


def proximity(train, x, z):
    assert_fit_split(train, "train")
    centers = pd.DataFrame(normalize(x), index=train.index).groupby(train.material_id).mean()
    prototypes = normalize(centers.to_numpy())
    sim = normalize(x) @ prototypes.T
    sim[train.material_id.to_numpy()[:, None] == centers.index.to_numpy()] = -np.inf
    return float(np.median(sim.max(1))), (normalize(z) @ prototypes.T).max(1)


def replay(val, classes, scores, near, out):
    load_pairs()  # Verify the pre-existing validation ledger before joining.
    p = read_table(BASE / "final-research/pairs_incumbent_val.csv")
    idx = [val.index.get_indexer(p[f"contact{i}_sequence_id"]) for i in (1, 2)]
    for ids in idx:
        if (ids < 0).any() or not np.array_equal(val.label.to_numpy()[ids], p.label):
            raise ValueError("Unknown contact or label")
        np.testing.assert_array_equal(val.material_id.to_numpy()[ids], p.material_id)
    a, b = idx
    p = p[["episode_id", "material_id", "label", "contact1_sequence_id", "contact2_sequence_id"]].copy()
    p["near"] = near[a]
    summary = {}
    for name in ("mean", "temporal"):
        x = scores[name]
        p[name + "_first"] = classes[x[a].argmax(1)]
        p[name + "_fused"] = classes[(x[a] + x[b]).argmax(1)]
        first = (p[name + "_first"] == p.label).astype(int)
        d = (p[name + "_fused"] == p.label).astype(int) - first
        summary[name] = {}
        for group, part in (("all", p), ("near", p[p.near]), ("far", p[~p.near])):
            if part.empty:
                continue
            delta = d.loc[part.index].to_numpy()
            weights, ids = bootstrap_counts(part.material_id, part.label, 10000, 42)
            w = weights[:, ids]
            boot = w @ delta / w.sum(1) - .05
            summary[name][group] = dict(n=len(part), catalogs=part.material_id.nunique(),
                first_correct=int(first.loc[part.index].sum()), fixes=int((delta > 0).sum()),
                harms=int((delta < 0).sum()), net=float(delta.mean() - .05),
                net_95=np.quantile(boot, [.025, .975]).tolist())
    p.to_csv(out / "pairs.csv", index=False)
    return summary


def transfer(meta, predictions, out):
    for name, pred in predictions.items():
        meta[name] = pred
    meta["constant"] = "Plastic_Rubber"
    meta.to_csv(out / "external.csv", index_label="contact")
    parts = dict(list(meta.groupby("split")))
    parts["test_combined"] = meta[meta.split.str.startswith("test_")]
    summary = {}
    for split, group in parts.items():
        result = {"objects": group.object.nunique(), "n": len(group),
                  "support": group.label.value_counts().to_dict()}
        for key in [*predictions, "constant"]:
            ok = group[key] == group.label
            result[key] = dict(correct=int(ok.sum()), accuracy=float(ok.mean()),
                object_accuracy=float(ok.groupby(group.object).mean().mean()),
                outside=int((~group[key].isin(set(MAPPING.values()))).sum()),
                correct_by_class=ok.groupby(group.label).sum().to_dict())
        summary[split] = result
    return summary


def run(owner, out):
    rows, lock = cohort()
    train, val = [rows[rows.split == s] for s in ("train", "val")]
    classes = np.asarray(sorted(train.label.unique()))
    meta = pd.read_csv(out / "touch_ex_inventory.csv").dropna(subset=["label"]).set_index("contact")
    with np.load(out / "touch_ex.npz") as ext, np.load(out / "windows.npz") as data:
        np.testing.assert_array_equal(ext["ids"], meta.index)
        np.testing.assert_array_equal(data["ids"], rows.index)
        ex = representations(ext["windows"])
        rct = representations(data["windows"])
    path = owner / "data/rct/sprint-sparsh/features.joblib"
    frozen = joblib.load(checked(path, lock["features"]["frozen_sha256"]))["vectors"]
    original = np.stack([frozen[s] for s in rows.index])
    np.testing.assert_allclose(rct["mean"], original, atol=1e-5, rtol=1e-5)
    rct["mean"] = original
    rct["temporal"][:, :384] = original
    linear = train_probe(train, frozen, SPEC, 42)
    scores = {"logistic": predict_probe(linear, val, frozen)}
    ext_probs = predict_probe(linear, meta, dict(zip(meta.index, ex["mean"])))
    external = {"logistic": classes[ext_probs.argmax(1)]}
    folds = fold_ids(train)
    cv = train[folds >= 0].assign(fold=folds[folds >= 0]).copy()
    pooled = {}
    for name, x in rct.items():
        t, v = x[rows.split == "train"], x[rows.split == "val"]
        for i in range(5):
            sel = folds == i
            pred = fit_scores(train[~sel], t[~sel], t[sel])
            cv.loc[train.index[sel], name] = classes[pred.argmax(1)]
        pooled[name] = dict(accuracy=float((cv.label == cv[name]).mean()),
            macro_f1=float(f1_score(cv.label, cv[name], labels=sorted(cv.label.unique()), average="macro")))
        full = fit_scores(train, t, np.vstack([v, ex[name]]))
        scores[name] = full[:len(v)]
        if name in ("mean", "temporal"):
            external[name] = classes[full[len(v):].argmax(1)]
    cv.to_csv(out / "folds.csv")
    prior = read_table(owner / "reports/v2-first-contact/nonlinear_val.csv").set_index("sequence_id")
    for key, old in (("mean", "rbf"), ("logistic", "sparsh")):
        np.testing.assert_array_equal(classes[scores[key].argmax(1)], prior.loc[val.index, old])
    cutoff, sim = proximity(train, original[rows.split == "train"], original[rows.split == "val"])
    predictions = {k: classes[v.argmax(1)] for k, v in scores.items()}
    val.assign(**predictions, similarity=sim, near=sim >= cutoff).to_csv(out / "validation.csv")
    results = dict(classes=classes.tolist(), train_cv=pooled, similarity_cutoff=cutoff,
                   validation=compare(val, classes, scores, reference="mean"),
                   replay=replay(val, classes, scores, sim >= cutoff, out),
                   external=transfer(meta, external, out))
    (out / "results.json").write_text(json.dumps(results, indent=2, allow_nan=False))


if __name__ == "__main__":
    with threadpool_limits(limits=2):
        run(Path(sys.argv[1]), Path(sys.argv[2]))
