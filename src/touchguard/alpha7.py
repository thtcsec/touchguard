"""Batch recontact controls and retrospective evaluation on recorded GelSight pairs."""
from pathlib import Path
import json
import re

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import f1_score, recall_score
from sklearn.model_selection import StratifiedGroupKFold
from threadpoolctl import threadpool_limits

from .alpha6 import LABELS, pair, rules
from .unseen import fit_scores

OUT = Path("reports/v2-alpha7-evidence")
LIMITS = {"Metal": 1, "Plastic_Rubber": 1, "Wood_Bamboo_Cork": 0}
METHODS = ["stop", "gap", "rank", "calibrated", "lower", "robust"]
INPUTS = ["anchor", "first", "value", "margin", "calibrated", "lower", "cutoff"]


def family(name):
    for token in ("silicone", "eraser", "lego", "elastic_ball", "rubber_donut", "rubber_rope",
                  "squishy_toy", "screwdriver", "spatula", "nut", "bolt", "screw", "washer",
                  "hammer", "clamp", "brass", "steel", "aluminum", "pencil", "scraps",
                  "wooden", "pipe", "bracket", "plastic", "popsicle", "bearing", "spoon"):
        if token in name:
            return token
    return re.sub(r"(_(small|medium|large|long|big|massive|wide|thin|tiny|simple|\d+))+$","",name)


def plan(first, method="lower", budget=27, fee=.05):
    """Only first-stage features are allowed. Return requests in stable priority order."""
    if (list(first) != INPUTS or method not in METHODS or type(budget) is not int or budget < 0
            or not 0 <= fee <= 1 or first.isna().any().any() or first.anchor.duplicated().any()
            or not np.isfinite(first[INPUTS[2:]].to_numpy(float)).all()):
        raise ValueError("Invalid decision inputs")
    priority = "margin" if method == "gap" else "value"
    d = first.sort_values([priority, "anchor"], ascending=[False, True]).copy()
    eligible = {"stop": np.zeros(len(d), bool), "gap": np.ones(len(d), bool),
                "rank": np.ones(len(d), bool), "lower": d.lower > fee,
                "calibrated": d.calibrated > fee, "robust": d.value >= d.cutoff}[method]
    d["eligible"] = eligible
    d["request"] = d.eligible & (d.eligible.cumsum() <= budget)
    return d


def settle(planned, acquired, limits, skip=False):
    """Charge all requests. Count changed answers by original prediction, never by truth."""
    if limits is not None and any(type(v) is not int or v < 0 for v in limits.values()):
        raise ValueError("Nonnegative integer change limits required")
    if not callable(acquired) and set(acquired) != set(planned.loc[planned.request, "anchor"]):
        raise ValueError("Expected exactly the requested second observations")
    left = None if limits is None else limits.copy()
    answers = []
    for r in planned.itertuples():
        result = r.first
        reason = "below_rule" if not r.eligible else "budget"
        if r.request and skip and left is not None and left.get(r.first, 0) == 0:
            reason = "skip_limit"
        elif r.request:
            second = acquired(r.anchor) if callable(acquired) else acquired[r.anchor]
            if not isinstance(second, str) or not second:
                raise ValueError("Missing fused prediction")
            if second == r.first:
                reason = "confirmed"
            elif left is not None and left.get(r.first, 0) == 0:
                reason = "limit"
            else:
                result, reason = second, "changed"
                if left is not None:
                    left[r.first] -= 1
        answers.append((r.anchor, result, reason))
    return pd.DataFrame(answers, columns=["anchor", "answer", "reason"]).set_index("anchor")


def replay(d, method, limits, budget=None, fee=.05, skip=False):
    if budget is None:
        budget = len(d)*15//100
    p = plan(d[INPUTS], method, budget, fee)
    truth = d.set_index("anchor")
    answers = settle(p, lambda key: truth.at[key,"fused"], limits, skip)
    a = p.set_index("anchor").join(answers).join(truth[["label","material_id","fused","family"]])
    a["request"] &= a.reason != "skip_limit"
    a["change"] = (a.answer == a.label).astype(int)-(a["first"] == a.label).astype(int)
    a["gain"] = a.change - fee*a.request
    return a


def summarize(a):
    return dict(n=len(a), requests=int(a.request.sum()), blocked=int((a.reason=="limit").sum()),
                skipped=int((a.reason=="skip_limit").sum()),
                fixes=int((a.change==1).sum()), harms=int((a.change==-1).sum()),
                points=100*a.gain.mean())


def iso(p, target):
    return IsotonicRegression(out_of_bounds="clip").fit(p.value, p.change).predict(target)


def calibrate(p, test, seed):
    if set(p.material_id) & set(test.material_id):
        raise ValueError("Overlapping objects")
    test = test.copy()
    test["calibrated"] = iso(p, test.value)
    groups = list(p.groupby("family").indices.values())
    rng = np.random.default_rng(seed)
    runs = []
    for _ in range(300):
        idx = np.concatenate([groups[j] for j in rng.integers(len(groups), size=len(groups))])
        runs.append(iso(p.iloc[idx], test.value))
    test["lower"], test["upper"] = np.percentile(runs, [20,80], axis=0)
    candidates = []
    for pct in [0,5,10,15,25]:
        k = pct*len(p)//100
        threshold = float(p.value.nlargest(k).min()) if k else 2.
        gain = (p.value >= threshold)*(p.change-.05)
        worst = gain.groupby(p.label).mean().min()
        candidates.append(dict(pct=pct, cutoff=threshold, mean=gain.mean(), worst=worst,
                               objective=.75*gain.mean()+.25*worst))
    test["cutoff"] = max(candidates, key=lambda c:c["objective"])["cutoff"]
    return test, candidates


def assess(d):
    result = {}
    for method in METHODS:
        for mode in ["", "_limited", "_skip"]:
            batches = [g for _, g in d.groupby("fold")] if "fold" in d else [d]
            a = pd.concat([replay(g, method, LIMITS if mode else None, skip=mode=="_skip")
                           for g in batches])
            result[method+mode] = dict(
                **summarize(a), materials={k:summarize(v) for k,v in a.groupby("label")})
    return result


def recognition(tr, te, matrix, ids):
    train = tr.assign(split="train")
    i = ids.get_indexer(train.contact)
    j = ids.get_indexer(te.contact)
    if min(i.min(),j.min()) < 0 or set(i)&set(j):
        raise ValueError("Feature alignment")
    pred = te[["contact","material_id","family","label"]].copy()
    for key, width in [("mean",384), ("rich",1152)]:
        z = fit_scores(train, matrix[i,:width], matrix[j,:width])
        pred[key] = np.array(LABELS)[z.argmax(1)]
    return pred


def metrics(pred):
    return {k:dict(acc=100*(pred[k]==pred.label).mean(),
                   balanced=100*recall_score(pred.label,pred[k], labels=LABELS, average="macro"),
                   macro_f1=100*f1_score(pred.label,pred[k], labels=LABELS, average="macro"))
            for k in ["mean","rich"]}


def samples(p,t):
    records = []
    ids = sorted(p.material_id.unique())
    rng = np.random.default_rng(42)
    for n in [10,25,50,90]:
        for trial in range(100):
            use = p[p.material_id.isin(rng.choice(ids,n,replace=False))]
            pred = iso(use, t.value)
            a = replay(t.assign(calibrated=pred), "calibrated", None)
            records.append(dict(objects=n, trial=trial, mse=np.mean((pred-t.change)**2), **summarize(a)))
    return pd.DataFrame(records)


def run(folder=OUT):
    gel = pd.read_csv("reports/v2-alpha6-evidence/gel.csv").sort_values("contact")
    gel = gel[gel.role!="seen"].copy()
    gel["family"] = gel.material_id.map(family)
    cols = list(gel.columns[4:11])
    d, _, _ = pair(gel, cols, rules()[:2])
    d["family"] = d.material_id.map(family)
    with np.load(folder/"features.npz") as archive:
        matrix, ids = archive["x"], pd.Index(archive["ids"])
    if matrix.shape != (720,1152) or not ids.is_unique or not np.isfinite(matrix).all():
        raise ValueError("Invalid embedding table")
    objects = gel.drop_duplicates("material_id").reset_index(drop=True)
    split = StratifiedGroupKFold(5, shuffle=True, random_state=42)
    fold_records, predictions, report = [], [], {}
    for fold, (train, test) in enumerate(split.split(objects, objects.label, objects.family)):
        objects.loc[test,"fold"] = fold
        if set(objects.loc[train,"family"]) & set(objects.loc[test,"family"]):
            raise ValueError("Family leakage")
    objects[["material_id","label","role","family","fold"]].to_csv(folder/"families.csv",index=False)
    for i in [-1,0,1,2,3,4]:
        test = objects[objects.role=="holdout" if i==-1 else objects.fold==i].material_id
        tr, te = gel[~gel.material_id.isin(test)], gel[gel.material_id.isin(test)]
        anchors = te.iloc[::2]
        p, t = d[~d.material_id.isin(test)], d[d.material_id.isin(test)]
        t, choices = calibrate(p, t, 42+i+1)
        pred = recognition(tr, anchors, matrix, ids)
        if i == -1:
            np.testing.assert_array_equal(pred["mean"], anchors[["adapt_"+k for k in LABELS]].idxmax(axis=1).str[6:])
            t.to_csv(folder/"review.csv", index=False)
            pred.to_csv(folder/"first.csv",index=False)
            report["replay"] = assess(t)
            report["first"] = metrics(pred)
            report["overlap"] = len(set(tr.family)&set(te.family))
            samples(p,t).to_csv(folder/"pilot.csv",index=False)
            replay(t,"rank", LIMITS).to_csv(folder/"trace.csv")
        else:
            fold_records.append(t.assign(fold=i))
            predictions.append(pred.assign(fold=i))
        report[str(i)] = dict(candidates=choices, cutoff=float(t.cutoff.iloc[0]), objects=len(test))
    held = pd.concat(fold_records)
    pred = pd.concat(predictions)
    held.to_csv(folder/"grouped.csv",index=False)
    pred.to_csv(folder/"grouped_first.csv",index=False)
    report["grouped"] = assess(held)
    report["grouped_first"] = metrics(pred)
    (folder/"results.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(report["first"], report["grouped_first"])


if __name__ == "__main__":
    with threadpool_limits(limits=2):
        run()
