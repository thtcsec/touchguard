"""Locked budgeted recontact and target-pilot calibration."""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy.special import softmax, entr
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import f1_score, recall_score
from threadpoolctl import threadpool_limits

from .alpha5 import MAP, THRESHOLD, FEE, features, fit, rules
from .finalist_metrics import bootstrap_counts
from .first_contact import checked, cohort
from .unseen import fit_scores

OUT = Path("reports/v2-alpha6-evidence")
OLD = Path("reports/v2-alpha5-evidence")
CACHE = "9e2211b87a339e82dab2af8b820f58ddeb05c91d9a72c34b641b6ee6ada8cc5d"
LABELS = sorted(set(MAP.values()))
RANKS = ["value", "margin", "risk", "entropy", "difference"]


def assignments():
    inv = pd.read_csv(OLD/"inventory.csv")
    rows = inv[~inv.duplicate & inv.material.isin(MAP)].copy()
    rng = np.random.default_rng(42)
    pilot = set()
    for _, g in rows[rows.split == "train"].groupby("material"):
        pilot.update(rng.permutation(sorted(g.material_id.unique()))[::2])
    rows["role"] = np.where(rows.split == "test", "seen",
                            np.where(rows.material_id.isin(pilot), "pilot", "holdout"))
    rows["label"] = rows.material.map(MAP)
    return rows


def prepare(owner, cache, out):
    known, lock = cohort()
    tr = known[known.split == "train"]
    vectors = joblib.load(checked(owner/"data/rct/sprint-sparsh/features.joblib",
                                  lock["features"]["frozen_sha256"]))["vectors"]
    rows = assignments()
    tac = pd.read_csv(cache/"tac.csv")
    y = np.load(cache/"tac.npy")
    with np.load(checked(owner/"reports/v2-alpha5/features.npz", CACHE)) as archive:
        np.testing.assert_array_equal(archive["ids"][rows.index], rows.contact)
        np.testing.assert_array_equal(archive["hashes"][rows.index], rows.digest)
        x = archive["vectors"]
    z = fit_scores(tr, np.stack([vectors[k] for k in tr.index]), np.vstack([x[rows.index], y]))
    columns = sorted(tr.label.unique())
    table = rows[["contact", "material_id", "label", "role"]].copy()
    table[columns] = z[:len(rows)]
    prior = pd.read_csv(OLD/"direct.csv").set_index("contact")
    np.testing.assert_allclose(table.set_index("contact").loc[prior.index, columns], prior[columns], atol=1e-7)
    pilot, held = rows[rows.role == "pilot"], rows[rows.role != "pilot"]
    adapted = fit_scores(pilot, x[pilot.index], x[held.index])
    table.loc[held.index, ["adapt_"+k for k in LABELS]] = adapted
    table.to_csv(out/"gel.csv", index=False, float_format="%.17g")
    tac[columns] = z[len(rows):]
    tac.to_csv(out/"tac.csv", index=False, float_format="%.17g")


def pair(table, columns, models):
    gate, error = models
    a = table.iloc[::2].reset_index(drop=True)
    b = table.iloc[1::2].reset_index(drop=True)
    np.testing.assert_array_equal(a[["label", "material_id"]], b[["label", "material_id"]])
    if table.contact.duplicated().any():
        raise ValueError("Repeated contact")
    x, y = a[columns].to_numpy(), b[columns].to_numpy()
    f = features(x)
    d = a[["material_id", "label"]].copy()
    d["anchor"], d["partner"] = a.contact, b.contact
    d["value"], d["risk"] = gate(f), error(f)
    d["margin"] = -f[:, 0]
    d["entropy"] = entr(softmax(x, axis=1)).sum(1)
    d["first"] = np.array(columns)[x.argmax(1)]
    d["fused"] = np.array(columns)[(x+y).argmax(1)]
    d["change"] = (d.fused == d.label).astype(int)-(d["first"] == d.label).astype(int)
    return d, f, a


def calibrate(pilot, f):
    iso = IsotonicRegression(increasing=True, out_of_bounds="clip").fit(pilot.value, pilot.change)
    correct = [fit(f, (pilot[k] == pilot.label).astype(int).to_numpy(), np.ones(len(f)))
               for k in ["first", "fused"]]

    def apply(d, x):
        if set(d.material_id) & set(pilot.material_id):
            raise ValueError("Calibration overlap")
        d["calibrated"] = iso.predict(d.value)
        d["constant"] = pilot.change.mean()
        d["difference"] = correct[1](x)-correct[0](x)
    return apply


def draws(d):
    counts, ids = bootstrap_counts(d.material_id, d.label, 10000, 42)
    return np.vstack([np.ones(len(d), dtype=int), counts[:, ids]])


def interval(values):
    return [float(values[0]), *np.percentile(values[1:], [2.5, 97.5]).tolist()]


def budget(d, weights):
    n = len(d)
    fractions = [5, 10, 15, 25, 50, 100]
    result = {str(q): dict(k=n*q//100) for q in fractions}
    baseline = {}
    for method in RANKS:
        order = np.lexsort((d.anchor.to_numpy(str), -d[method].to_numpy()))
        counts = weights[:, order]
        before = counts.cumsum(1)-counts
        change = d.change.to_numpy()[order]
        for q in fractions:
            entry = result[str(q)]
            k = entry["k"]
            selected = np.minimum(counts, np.maximum(0, k-before))
            net = 100*((selected*change).sum(1)-k*FEE)/n
            entry[method] = interval(net)
            if method == "value":
                baseline[q] = net
                if q == 15:
                    entry["fixes"] = int((change[:k] == 1).sum())
                    entry["harms"] = int((change[:k] == -1).sum())
            else:
                entry["vs_"+method] = interval(baseline[q]-net)
            if q == 15:
                d["take_"+method] = False
                d.loc[d.index[order[:k]], "take_"+method] = True
    for entry in result.values():
        entry["random_expected"] = 100*entry["k"]/n*(d.change.mean()-FEE)
    return result


def price(d, weights):
    result, net = {}, {}
    delta = d.change.to_numpy()
    for method in ["value", "calibrated", "constant", "difference", "margin"]:
        v = d[method].to_numpy()
        req = v > (-THRESHOLD if method == "margin" else FEE)
        gain = req*(delta-FEE)
        net[method] = 100*(weights @ gain)/len(d)
        row = dict(requests=int(req.sum()), fixes=int((delta[req] == 1).sum()),
                   harms=int((delta[req] == -1).sum()), net=interval(net[method]))
        if method != "margin":
            row.update(mse=float(np.mean((v-delta)**2)), bias=float(np.mean(v-delta)))
        result[method] = row
    result["vs_raw"] = interval(net["calibrated"]-net["value"])
    result["vs_gap"] = interval(net["calibrated"]-net["margin"])
    return result


def recognition(d, a, majority, weights):
    result = {}
    labels = a.label.to_numpy()
    for name, pred in [("original", d["first"].to_numpy()), ("restricted", a[LABELS].idxmax(axis=1)),
                       ("majority", np.repeat(majority, len(d))),
                       ("adapted", np.array(LABELS)[a[["adapt_"+k for k in LABELS]].to_numpy().argmax(1)])]:
        pred = np.asarray(pred)
        correct = (pred == labels).astype(float)
        result[name] = dict(accuracy=100*correct.mean(),
                            balanced=100*recall_score(labels, pred, labels=LABELS, average="macro"),
                            macro_f1=100*f1_score(labels, pred, labels=LABELS, average="macro"))
        d["prediction_"+name] = pred
    for name in ["restricted", "original", "majority"]:
        change = (d.prediction_adapted == d.label).astype(int)-(d["prediction_"+name] == d.label).astype(int)
        ba = np.mean([(weights[:, labels == k] @ change[labels == k].to_numpy())/(labels == k).sum()
                      for k in LABELS], axis=0)
        result["balanced_vs_"+name] = interval(100*ba)
    return result


def run(folder):
    models = rules()[:2]
    gel = pd.read_csv(folder/"gel.csv").sort_values("contact")
    ref = assignments().sort_values("contact")
    ref_columns = ["contact", "material_id", "label", "role"]
    np.testing.assert_array_equal(gel[ref_columns], ref[ref_columns])
    cols = list(gel.columns[4:11])
    if cols != sorted(pd.read_csv(OLD/"direct.csv", nrows=0).columns[3:]):
        raise ValueError("Score order changed")
    pilot, pf, _ = pair(gel[gel.role == "pilot"], cols, models)
    apply = calibrate(pilot, pf)
    tac = pd.read_csv(folder/"tac.csv")
    tac = tac[tac.included].copy()
    tac["contact"] = tac.material_id+"/"+tac.sensor
    if tac.digest.duplicated().any() or not tac.groupby("material_id").sensor.nunique().eq(2).all():
        raise ValueError("Bad TacQuad pairing")
    results = {}
    for role in ["holdout", "seen", "digit", "gelsight"]:
        same = role in ["holdout", "seen"]
        table = gel[gel.role == role] if same else tac.sort_values(
            ["material_id","sensor"], ascending=[True, role == "digit"])
        d, f, a = pair(table, cols, models)
        apply(d, f)
        w = draws(d)
        ranks, fees = budget(d, w), price(d, w)
        q = ranks["15"]
        r = results[role] = dict(anchors=len(d), objects=d.material_id.nunique(), budget=ranks,
            pricing=fees, positive_rank=bool(min(q["value"][1], q["vs_margin"][1]) > 0),
            positive_calibration=bool(fees["calibrated"]["mse"] < fees["value"]["mse"]
                                      and fees["vs_raw"][1] > 0))
        if same:
            r["first"] = recognition(d, a, pilot.label.mode()[0], w)
        d.to_csv(folder/(role+"_pairs.csv"), index=False, float_format="%.17g")
        print(role, len(d), q["vs_margin"], fees["vs_raw"], flush=True)
    (folder/"results.json").write_text(json.dumps(results, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--owner", type=Path)
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    with threadpool_limits(limits=2):
        if args.owner:
            prepare(args.owner, args.cache, args.out)
        run(args.out)
