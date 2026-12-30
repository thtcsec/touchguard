"""Training-only representation fits for Experiments 10, 11 and 13."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from .alpha2 import CACHE
from .first_contact import checked, cohort, compare
from .splits import assert_fit_split, read_table
from .unseen import fit_scores


def remove_sensor_span(x, z, sensor):
    means = np.stack([x[sensor == k].mean(0) for k in sorted(set(sensor))])
    _, s, vt = np.linalg.svd(means - means.mean(0), full_matrices=False)
    basis = vt[:len(means)-1][s[:-1] > 1e-8]
    return tuple(a - (a @ basis.T) @ basis for a in (x, z))


def contrastive(x, z, train):
    import torch
    from torch.nn.functional import normalize

    torch.set_num_threads(2)
    torch.manual_seed(42)
    rng = np.random.default_rng(42)
    proj = torch.nn.Linear(x.shape[1], 64, bias=False)
    opt = torch.optim.AdamW(proj.parameters(), lr=.001)
    catalog_groups = []
    for label in sorted(train.label.unique()):
        mask = train.label.to_numpy() == label
        cats = train.material_id.to_numpy()
        catalog_groups.append([np.flatnonzero(cats == k) for k in sorted(set(cats[mask]))])
    x, z = [torch.tensor(a, dtype=torch.float32) for a in (x, z)]

    @torch.no_grad()
    def embed():
        return tuple(normalize(proj(a)).numpy() for a in (x, z))

    initial = embed()
    labels = torch.arange(len(catalog_groups)).repeat_interleave(8)
    self_mask = torch.eye(len(labels), dtype=torch.bool)
    positive = (labels[:, None] == labels) & ~self_mask
    for _ in range(100):
        idx = [rng.choice(groups[rng.integers(len(groups))]) for groups in catalog_groups for _ in range(8)]
        h = normalize(proj(x[idx]))
        logits = (h @ h.T / .1).masked_fill(self_mask, -torch.inf)
        loss = -logits.log_softmax(dim=1)[positive].mean()
        opt.zero_grad()
        loss.backward()
        opt.step()
    return initial, embed()


def evaluate(train, val, vectors, external=None):
    assert_fit_split(train, "train")
    if set(train.material_id) & set(val.material_id):
        raise ValueError("Catalog overlap")
    a, b = [np.stack([vectors[k] for k in rows.index]) for rows in (train, val)]
    if external is not None:
        b = np.vstack([b, external])
    scaler = StandardScaler().fit(a)
    x, z = scaler.transform(a), scaler.transform(b)
    corrected = remove_sensor_span(x, z, train.sensor_id.to_numpy())
    random, fitted = contrastive(x, z, train)
    methods = dict(mean=(a,b), invariant=corrected, random=random, supcon=fitted)
    return {k: fit_scores(train, *pair) for k, pair in methods.items()}


def transfer(meta, scores, classes, out):
    for key, pred in scores.items():
        meta[key] = classes[pred.argmax(1)]
    meta["constant"] = "Plastic_Rubber"
    meta.to_csv(out / "external.csv")
    result = {}
    for name, part in (("all", meta), ("new_categories", meta[meta.novel_category])):
        block = dict(n=len(part), objects=part.object.nunique(), support=part.label.value_counts().to_dict())
        for method in [*scores, "constant"]:
            hits = part[method] == part.label
            objects = hits.groupby(part.object).mean()
            block[method] = dict(correct=int(hits.sum()), accuracy=float(hits.mean()),
                                 object_accuracy=float(objects.mean()), by_object=objects.to_dict(),
                                 recall=hits.groupby(part.label).mean().to_dict())
        delta = np.array(list(block["mean"]["by_object"].values())) - np.array(list(block["constant"]["by_object"].values()))
        block["object_delta"] = float(delta.mean())
        block["delta_ci"] = np.quantile(np.random.default_rng(42).choice(
            delta, (10000, len(delta))).mean(1), [.025, .975]).tolist()
        result[name] = block
    return result


def run(cache, out, external):
    rows, _ = cohort()
    train, val = [rows[rows.split == k] for k in ("train", "val")]
    classes = np.array(sorted(train.label.unique()))
    with np.load(checked(cache, CACHE)) as data:
        np.testing.assert_array_equal(data["ids"], rows.index)
        vectors = dict(zip(rows.index, data["windows"].mean(1), strict=True))
    out.mkdir(exist_ok=True, parents=True)
    pooled, report = {}, {}
    for s in sorted(train.sensor_id.unique()):
        excluded = train.loc[train.sensor_id == s, "component_id"]
        fit = train[~train.component_id.isin(excluded)]
        held = val[val.sensor_id == s]
        scores = evaluate(fit, held, vectors)
        ref = read_table(Path(f"reports/v2-alpha2-evidence/sensor-{s}/contacts.csv"))
        np.testing.assert_array_equal(classes[scores["mean"].argmax(1)], ref["mean"])
        for k, values in scores.items():
            pooled.setdefault(k, np.zeros((len(val), len(classes))))[val.sensor_id == s] = values
    for mode in ("held_sensor", "ordinary"):
        if mode == "ordinary":
            meta = pd.read_csv(external / "inventory.csv")
            meta = meta[meta.status == "included"].set_index("contact")
            with np.load(external / "touch-ex.npz") as f:
                np.testing.assert_array_equal(f["ids"], meta.index)
                scores = evaluate(train, val, vectors, f["x"])
            report["transfer"] = transfer(meta, {k: v[len(val):] for k, v in scores.items()}, classes, out)
            pooled = {k: v[:len(val)] for k, v in scores.items()}
            ref = read_table(Path("reports/v2-alpha2-evidence/contacts.csv"))
            np.testing.assert_array_equal(classes[pooled["mean"].argmax(1)], ref["mean"])
        pred = val.assign(**{k: classes[v.argmax(1)] for k, v in pooled.items()})
        pred.to_csv(out / f"{mode}.csv")
        report[mode] = compare(val, classes, pooled, reference="mean")
    from sklearn.metrics import f1_score
    held = read_table(out / "held_sensor.csv")
    report["sensor_f1"] = {str(k): {m: f1_score(g.label, g[m], labels=classes, average="macro")
                                      for m in pooled} for k, g in held.groupby("sensor_id")}
    report["passes"] = {m: all(report[mode][m]["delta_95"][key][0] > 0
                                for key in ("accuracy", "macro_f1")) and
                        all(f[m] >= f["mean"] for f in report["sensor_f1"].values())
                        for m, mode in (("invariant", "held_sensor"), ("supcon", "ordinary"))}
    (out / "metrics.json").write_text(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("cache", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("external", type=Path)
    args = parser.parse_args()
    with threadpool_limits(limits=2):
        run(args.cache, args.out, args.external)
