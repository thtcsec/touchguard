"""CPU-only verification from alpha.3 saved observations and reference scores."""
from pathlib import Path
import json
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

from .alpha2_audit import same, close, require, bootstrap_rows
from .first_contact import cohort
from .nonlinear_contact import fold_ids
from .splits import read_table
from .transfer13 import mapping


def audit_location(folder, train, val):
    base = Path("reports/v2-alpha2-evidence")
    info = json.loads((folder / "location.json").read_text())
    xy = read_table(folder / "xy.csv").set_index("sequence_id")
    oof = read_table(folder / "oof.csv").set_index("sequence_id")
    folds = fold_ids(train)
    same(sorted(oof.index), sorted(train.index[folds >= 0]))
    saved = read_table(base / "contacts.csv").set_index("sequence_id")
    scores = saved[["score_" + k for k in oof]].set_axis(oof.columns, axis=1)
    fit = read_table(base / "gate_fit.csv")
    threshold = np.percentile(fit.gap, 10)
    close(info["threshold"], threshold)
    held = read_table(base / "pairs.csv")
    for name in ("train", "forward", "reverse"):
        t = read_table(folder / f"{name}_actions.csv")
        pairs, rows, score = (fit, train, oof) if name == "train" else (held, val, scores)
        first = pairs["contact2_sequence_id" if name == "reverse" else "contact1_sequence_id"]
        same(sorted(first), sorted(t.anchor.unique()))
        require(not t.duplicated(["anchor", "candidate"]).any(), "Repeated action")
        a, b = rows.loc[t.anchor], rows.loc[t.candidate]
        for field in ("sensor_id", "material_id", "label"):
            same(a[field], b[field])
            same(t[field], a[field])
        for field in ("position_id", "component_id"):
            require((a[field].to_numpy() != b[field].to_numpy()).all(), "Self action")
        distance = np.linalg.norm(xy.loc[t.anchor].to_numpy() - xy.loc[t.candidate].to_numpy(), axis=1)
        close(t.distance, distance)
        rel = distance / t.groupby("anchor").distance.transform("max").clip(lower=1)
        close(t.relative, rel)
        x, y = score.loc[t.anchor].to_numpy(), score.loc[t.candidate].to_numpy()
        same(score.columns.to_numpy()[x.argmax(1)], t["first"])
        same(score.columns.to_numpy()[(x + y).argmax(1)], t.fused)
        close(t.gap, np.diff(np.sort(x)[:, -2:]).ravel())
        same((t["first"] != t.label).astype(int) - (t.fused != t.label).astype(int), t.change)
        use = t.gap < threshold
        features = np.column_stack([rel, rel**2, rel*t.gap, rel**2*t.gap, rel*use, rel**2*use])
        if name == "train":
            same(folds.loc[t.anchor], folds.loc[t.candidate])
            same(oof.loc[fit.contact1_sequence_id].idxmax(axis=1), fit["first"])
            normal, rhs = np.eye(6) * 10, np.zeros(6)
            for _, idx in t.groupby("anchor").indices.items():
                h = features[idx] - features[idx].mean(0)
                normal += h.T @ h / len(idx)
                rhs += h.T @ t.change.to_numpy()[idx] / len(idx)
            beta = np.linalg.solve(normal, rhs)
            close(info["beta"], beta)
            continue
        same(t.request, use)
        t["rank_value"] = features @ beta
        chosen = t[t.selected].sort_values("anchor")
        same(t.groupby("anchor").selected.sum(), np.ones(t.anchor.nunique()))
        close(chosen.rank_value, t.groupby("anchor").rank_value.max())
        summary = read_table(folder / f"{name}.csv").set_index("anchor")
        same(summary.index, chosen.anchor)
        same(summary.request, chosen.request)
        same(summary.learned, chosen.change)
        for method, idx in (("nearest", "idxmin"), ("farthest", "idxmax")):
            same(summary[method], t.loc[getattr(t.groupby("anchor").distance, idx)(), "change"])
        close(summary.uniform, t.groupby("anchor").change.mean())
        same(summary.oracle, t.groupby("anchor").change.max())
        same(summary.available, t.groupby("anchor").size())
        weights = bootstrap_rows(summary)
        for key in ("nearest", "learned", "farthest", "uniform", "oracle", "increment"):
            gain = summary.learned-summary.uniform if key == "increment" else summary[key]-.05
            values = (gain * summary.request).to_numpy()
            expected = info[name][key]
            close(expected["net"], values.mean())
            close(expected["ci"], np.quantile((weights * values).sum(1)/weights.sum(1), [.025,.975]))
        if name == "forward":
            same(summary.request, held.set_index("contact1_sequence_id").loc[summary.index, "request"])


def audit(folder):
    rows, _ = cohort()
    train, val = [rows[rows.split == k] for k in ("train", "val")]
    audit_location(folder / "12", train, val)
    bench = folder / "bench"
    report = json.loads((bench / "metrics.json").read_text())
    for mode in ("held_sensor", "ordinary"):
        pred = read_table(bench / f"{mode}.csv").set_index("sequence_id")
        same(pred.index, val.index)
        same(pred.label, val.label)
        for model, metrics in report[mode].items():
            close(metrics["accuracy"], (pred[model] == val.label).mean())
            close(metrics["macro_f1"], f1_score(val.label, pred[model], average="macro"))
    previous = pd.read_csv("reports/v2-alpha1/touch_ex_inventory.csv")
    raw = pd.read_csv(folder / "inventory.csv")
    ext = pd.read_csv(bench / "external.csv")
    require(raw.contact.is_unique and len(raw) == 1008, "Bad source coverage")
    same(raw[raw.status == "included"].contact, ext.contact)
    same(ext.label, [mapping(r.object, r.region, r.material) for r in ext.itertuples()])
    same(ext.novel_category, ~ext.object.isin(previous.object))
    require(ext.sample_sha256.is_unique and not ext.sample_sha256.isin(previous.sample_sha256).any(),
            "Duplicate sampled image tuples")
    for name, group in (("all", ext), ("new_categories", ext[ext.novel_category])):
        entry = report["transfer"][name]
        require(entry["n"] == len(group) and entry["objects"] == group.object.nunique(), "Bad denominator")
        for model in ("mean", "random", "supcon", "invariant", "constant"):
            hits = group.label == group[model]
            close(hits.mean(), entry[model]["accuracy"])
            close(hits.groupby(group.object).mean().mean(), entry[model]["object_accuracy"])
    print("Verified spatial regression, actions, bootstrap intervals, recognition and external denominators.")


if __name__ == "__main__":
    audit(Path(sys.argv[1]))
