"""Transfer signed repeat value and a post-acquisition veto across sensors."""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from .alpha4 import THRESHOLD, FEE
from .finalist_metrics import bootstrap_counts
from .first_contact import checked, cohort
from .nonlinear_contact import fold_ids
from .splits import read_table
from .unseen import fit_scores

BASE = Path("reports")
OUT = BASE / "v2-alpha5-evidence"
MAP = {"Metal": "Metal", "Plastic": "Plastic_Rubber", "Rubber": "Plastic_Rubber",
       "Wood": "Wood_Bamboo_Cork"}


def external(owner, folder, out):
    known, lock = cohort()
    train = known[known.split == "train"]
    vectors = joblib.load(checked(owner / "data/rct/sprint-sparsh/features.joblib",
                                  lock["features"]["frozen_sha256"]))["vectors"]
    meta = json.loads((folder / "metadata.json").read_text())
    with np.load(folder / "features.npz") as data:
        ids, hashes, x = (data[k] for k in ("ids", "hashes", "vectors"))
    for obj in ("squishy_toy_animal_4", "squishy_toy_animal_6"):
        del meta[obj]  # Missing grasp 1 and 0 respectively.
    expected = {f"{obj}/grasp={i}" for obj in meta for i in range(4)}
    if len(ids) != 1136 or set(ids) != expected or not np.isfinite(x).all():
        raise ValueError("Unexpected external coverage")
    inv = pd.DataFrame(dict(contact=ids, digest=hashes))
    inv["material_id"] = inv.contact.str.split("/").str[0]
    for key in ["material", "used_in_training", "object_name"]:
        inv[key] = [meta[k][key] for k in inv.material_id]
    if not inv.material_id.eq(inv.object_name).all() or inv.used_in_training.dtype != bool:
        raise ValueError("Metadata mismatch")
    bad = inv[inv.digest.duplicated(False)].material_id
    inv["duplicate"] = inv.material_id.isin(bad)
    inv["split"] = np.where(inv.used_in_training, "train", "test")
    inv.to_csv(out / "inventory.csv", index=False)
    for name in ["direct", "refit"]:
        use = inv[~inv.duplicate & inv.material.isin(list(MAP) + (["Foam"] if name == "refit" else []))].copy()
        use["label"] = use.material.map(MAP) if name == "direct" else use.material
        held = use[use.split == "test"]
        if name == "direct":
            tr = train
            features = np.stack([vectors[k] for k in train.index])
        else:
            tr = use[use.split == "train"]
            features = x[tr.index]
        if set(tr.material_id) & set(held.material_id):
            raise ValueError("Object leakage")
        z = fit_scores(tr, features, x[held.index])
        scores = pd.DataFrame(z, columns=sorted(tr.label.unique()), index=held.index)
        pd.concat([held[["contact", "material_id", "label"]], scores], axis=1).to_csv(
            out / (name + ".csv"), index=False, float_format="%.17g")


def features(x):
    if not np.isfinite(x).all():
        raise ValueError("Nonfinite score")
    a, b, c = np.sort(x)[:, -3:].T
    return np.column_stack([c-b, b-a, (c-b)**2, c-np.rint(c)])


def joint(a, b):
    return np.column_stack([features(a), features(b), features(a+b)])


def fit(x, y, w):
    scale = StandardScaler().fit(x, sample_weight=w)
    model = LogisticRegression(C=1, max_iter=2000, tol=1e-9).fit(scale.transform(x), y, sample_weight=w)
    if model.n_iter_.max() == 2000:
        raise ValueError("Model failed to converge")
    return lambda z: model.predict_proba(scale.transform(z)) @ model.classes_


def rules():
    root = BASE / "v2-alpha3-evidence/12"
    t = read_table(root / "train_actions.csv")
    scores = pd.read_csv(root / "oof.csv", index_col=0)
    known, _ = cohort()
    train = known[known.split == "train"]
    folds = fold_ids(train)
    if not t.split.eq("train").all() or set(scores.index) != set(train[folds >= 0].index):
        raise ValueError("Invalid training folds")
    for key in ["anchor", "candidate"]:
        np.testing.assert_array_equal(train.loc[t[key], "material_id"], t.material_id)
        np.testing.assert_array_equal(train.loc[t[key], "label"], t.label)
    a, b = (scores.loc[t[k]].to_numpy() for k in ["anchor", "candidate"])
    classes = scores.columns.to_numpy()
    err = (classes[a.argmax(1)] != t.label).to_numpy().astype(int)
    y = err - (classes[(a+b).argmax(1)] != t.label).to_numpy().astype(int)
    np.testing.assert_array_equal(y, t.change)
    w = 1 / t.groupby("anchor").anchor.transform("size").to_numpy()
    changed = a.argmax(1) != (a+b).argmax(1)
    return (fit(features(a), y, w), fit(features(a), err, w),
            fit(joint(a, b)[changed], y[changed], w[changed]))


def episodes(name, folder):
    if name in ("direct", "refit"):
        d = pd.read_csv(folder / (name+".csv")).sort_values("contact").set_index("contact")
        if not d.groupby("material_id").size().eq(4).all():
            raise ValueError("Incomplete objects")
        pairs = d.iloc[::2, :2].reset_index().rename(columns={"contact": "anchor"})
        pairs["candidate"] = d.index[1::2]
        return pairs, d.iloc[:, 2:]
    p = read_table(BASE / f"final-research/pairs_incumbent_{name}.csv")
    p = p.rename(columns={"contact1_sequence_id": "anchor", "contact2_sequence_id": "candidate"})
    scores = pd.read_csv(BASE / f"v2-alpha4-evidence/{name}_inputs.csv", index_col=0)
    return p[["anchor", "candidate", "material_id", "label"]], scores.iloc[:, :-3]


def policies(pairs, scores, models):
    gate, error, veto = models
    a, b = (scores.loc[pairs[k]].to_numpy() for k in ["anchor", "candidate"])
    classes = scores.columns.to_numpy()
    z = features(a)
    d = pairs.copy()
    d["value"] = gate(z)
    d["gap"] = z[:, 0]
    d["request"] = d.value > FEE
    d["legacy"] = d.gap < THRESHOLD
    d["error"] = error(z)
    for key, metric in [("matched", d.gap), ("risk", -d.error)]:
        d[key] = metric.rank(method="first") <= d.request.sum()
    d["first"] = classes[a.argmax(1)]
    d["fused"] = classes[(a+b).argmax(1)]
    d["after"] = veto(joint(a, b))
    d["keep"] = (d["first"] != d.fused) & (d.after <= 0)
    d["change"] = (d.fused == d.label).astype(int) - (d["first"] == d.label).astype(int)
    return d


def evaluate(d):
    counts, idx = bootstrap_counts(d.material_id, d.label, 10000, 42)
    w = counts[:, idx]
    n = len(d)

    def ci(v):
        v = np.array(v, float)
        return [100*v.mean(), *np.percentile(100*(w@v)/w.sum(1), [2.5, 97.5]).tolist()]

    result = dict(n=n, objects=d.material_id.nunique(), correct=int((d["first"] == d.label).sum()),
                  predictions=d["first"].value_counts().to_dict(), value_range=[d.value.min(), d.value.max()])
    gains = {}
    for key in ["legacy", "request", "matched", "risk", "always", "legacy_veto", "request_veto"]:
        g = np.ones(n, bool) if key == "always" else d[key.split("_")[0]].to_numpy()
        reject = g & d.keep if key.endswith("_veto") else np.zeros(n, bool)
        change = d.change * (g & ~reject)
        gains[key] = change - FEE*g
        result[key] = dict(requests=int(g.sum()), vetoes=int(reject.sum()), fixes=int((change == 1).sum()),
                           harms=int((change == -1).sum()), net=ci(gains[key]))
    result["random_expected"] = 100*d.request.mean()*(d.change.mean()-FEE)
    for key in ["legacy", "matched", "risk"]:
        result["vs_"+key] = ci(gains["request"] - gains[key])
    result["veto_increment"] = ci(gains["request_veto"] - gains["request"])
    result["promote"] = bool(min(result["vs_legacy"][1], result["request"]["net"][1],
                                 result["vs_matched"][0]) > 0)
    return result


def run(folder):
    models = rules()
    results = {}
    for name in ["val", "test", "direct", "refit"]:
        p, s = episodes(name, folder)
        for reverse in [False, True]:
            key = name + ("_reverse" if reverse else "")
            if reverse:
                p = p.rename(columns={"anchor": "candidate", "candidate": "anchor"})
            d = policies(p, s, models)
            d.to_csv(folder / (key+"_pairs.csv"), index=False, float_format="%.17g")
            r = results[key] = evaluate(d)
            print(key, r["n"], r["correct"], r["legacy"]["requests"], r["request"], r["vs_legacy"])
    (folder / "results.json").write_text(json.dumps(results, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--owner", type=Path)
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    with threadpool_limits(limits=2):
        if args.owner:
            external(args.owner, args.cache, args.out)
        run(args.out)
