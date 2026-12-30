"""Verify alpha.2 from saved decision scores without loading raw images or weights."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

from .first_contact import cohort
from .nonlinear_contact import fold_ids
from .replay import construct_episodes
from .splits import read_table


def require(ok, message):
    if not ok:
        raise ValueError(message)


def same(a, b):
    np.testing.assert_array_equal(np.asarray(a), np.asarray(b))


def close(a, b):
    np.testing.assert_allclose(a, b, rtol=0, atol=1e-11)


def independent_curve(training):
    # Direct weighted pool-adjacent-violators on deciles, independent of sklearn.
    edges = np.percentile(training.gap, np.arange(10, 100, 10))
    bins = np.digitize(training.gap, edges)
    blocks, count = [], []
    for k in range(10):
        subset = training.change[bins == k]
        count.append(len(subset))
        blocks.append((int(subset.sum()), len(subset) + 20, 1))
        while len(blocks) > 1:
            a, b = blocks[-2:]
            if a[0] * b[1] >= b[0] * a[1]:
                break
            blocks[-2:] = [tuple(x + y for x, y in zip(a, b))]
    return edges, np.array([s / w for s, w, n in blocks for _ in range(n)]), count


def bootstrap_rows(table):
    # Generate the same catalog draws as the protocol, indexed by observation.
    rng = np.random.default_rng(42)
    lookup = table.groupby("material_id").label.first()
    require(table.groupby("material_id").label.nunique().max() == 1, "Mixed catalog")
    draws = {}
    for _, group in lookup.groupby(lookup):
        mult = rng.multinomial(len(group), [1 / len(group)] * len(group), 10000)
        draws.update(zip(group.index, mult.T))
    return np.column_stack([draws[key] for key in table.material_id])


def verify_intervals(pred, report, classes):
    weights = bootstrap_rows(pred)
    truth = pred.label.to_numpy()[:, None] == classes

    def resample(k):
        guess = pred[k].to_numpy()[:, None] == classes
        hit = weights @ (truth & guess)
        total = weights @ (truth.astype(int) + guess)
        return hit.sum(1) / weights.sum(1), (2 * hit / np.maximum(total, 1)).mean(1)

    for key, base, proposal in zip(("accuracy", "macro_f1"), resample("mean"), resample("metric")):
        close(np.quantile(proposal - base, [.025, .975]),
              report["recognition"]["metric"]["delta_95"][key])


def check_partition(train, val, out, report, classes, full):
    fit = pd.read_csv(out / "gate_fit.csv", dtype=str).astype(
        {"gap": float, "change": int, "fold": int})
    require(set(fit.split) == {"train"} and set(fit.fold) == set(range(5)), "Bad folds")
    require(len(fit) == report["gate_pairs"] and len(train) == report["training_contacts"], "Fit size")
    folds = fold_ids(train)
    one, two = "contact1_sequence_id", "contact2_sequence_id"
    all_ids = pd.concat([fit[one], fit[two]])
    require(all_ids.is_unique and train.loc[all_ids].component_id.is_unique, "Repeated training contact")
    for key in (one, two):
        contacts = train.loc[fit[key]]
        same(folds.loc[fit[key]], fit.fold)
        for col in ("label", "material_id", "sensor_id"):
            same(contacts[col], fit[col])
    same((fit["first"] != fit.label).astype(int) - (fit.fused != fit.label).astype(int), fit.change)
    edges, gains, counts = independent_curve(fit)
    close(report["rule"]["boundaries"], edges)
    close(report["rule"]["gains"], gains)
    same(report["rule"]["support"], counts)
    pred = read_table(out / "contacts.csv").set_index("sequence_id")
    same(pred.index, val.index)
    for key in ("sensor_id", "material_id", "label", "split"):
        same(pred[key], val[key])
    for name, result in report["recognition"].items():
        close((val.label == pred[name]).mean(), result["accuracy"])
        close(f1_score(val.label, pred[name], labels=classes, average="macro"), result["macro_f1"])
    scores = pred[["score_" + c for c in classes]]
    same(classes[scores.to_numpy().argmax(1)], pred["mean"])
    p = read_table(out / "pairs.csv")

    def replay(pairs, reverse=False):
        x = scores.loc[pairs[two if reverse else one]].to_numpy()
        z = scores.loc[pairs[one if reverse else two]].to_numpy()
        truth = pairs.label.to_numpy()
        gap = np.diff(np.sort(x)[:, -2:], axis=1).ravel()
        est = gains[np.digitize(gap, edges)]
        first = classes[x.argmax(1)]
        fused = classes[(x + z).argmax(1)]
        delta = (first != truth).astype(int) - (fused != truth).astype(int)
        return first, fused, delta, gap, est

    original = read_table(Path("reports/v2-alpha1/pairs.csv"))
    original = original[original.contact1_sequence_id.isin(val.index)]
    for k in (one, two, "label", "material_id"):
        same(original[k], p[k])
    same(pred.loc[p[one], "position_id"].astype(str), p.position.astype(str))
    first, fused, delta, gap, est = replay(p)
    same(p["first"], first)
    same(p.fused, fused)
    same(delta, p.change)
    close(p.gap, gap)
    close(p.benefit, est)
    same(p.request, est > .05)
    same(p.earlier, gap < edges[0])

    def check(row, change, take, price=.05):
        selected = change[take]
        same([row[k] for k in ("n", "requests", "fixes", "harms")],
             [len(take), len(selected), sum(selected > 0), sum(selected < 0)])
        close(row["net"], (sum(selected) - len(selected) * price) / len(change))

    for cost, result in report["cost"].items():
        fee = float(cost)
        check(result["learned"], delta, est > fee, fee)
        check(result["earlier"], delta, gap < edges[0], fee)
        check(result["always"], delta, np.ones(len(p), bool), fee)
    weights = bootstrap_rows(p)
    for ref, action in [("vs_stop_95", 0), ("vs_earlier_95", p.earlier.to_numpy(dtype=int))]:
        change = (p.request.to_numpy(dtype=int) - action) * (delta - .05)
        samples = (weights * change).sum(1) / weights.sum(1)
        close(report["cost"]["0.05"][ref], np.quantile(samples, [.025, .975]))
    if full:
        verify_intervals(pred, report, classes)
        for pos, row in report["position"].items():
            group = p.position.astype(str) == pos
            check(row, delta[group], est[group] > .05)
        for key, value in report["equal_weight"].items():
            close(pd.Series((delta - .05) * (est > .05)).groupby(p[key]).mean().mean(), value)
        stress = pd.read_csv(out / "stress.csv")
        same(stress.seed, ["reverse", *map(str, range(200, 230))])
        for row in stress.to_dict("records"):
            rev = row["seed"] == "reverse"
            pairs = p if rev else pd.DataFrame(construct_episodes(
                val.reset_index(), seed=int(row["seed"]), split="val")[0])
            _, _, change, _, benefit = replay(pairs, rev)
            check(row, change, benefit > .05)
        check(report["reverse"], replay(p, True)[2], replay(p, True)[4] > .05)


def audit(out):
    stats = json.loads((out / "metrics.json").read_text())
    rows, _ = cohort()
    train, val = [rows[rows.split == s] for s in ("train", "val")]
    classes = np.array(sorted(train.label.unique()))
    same(classes, stats["classes"])
    cv = read_table(out / "folds.csv").set_index("sequence_id")
    fold = fold_ids(train)
    same(sorted(cv.index), sorted(train.index[fold >= 0]))
    same(cv.fold, fold.loc[cv.index])
    same(cv.label, train.loc[cv.index].label)
    for name, result in stats["cv"].items():
        close(f1_score(cv.label, cv[name], average="macro", labels=sorted(cv.label.unique())),
              result["macro_f1"])
    check_partition(train, val, out, stats, classes, True)
    same(sorted(stats["sensors"]), sorted(val.sensor_id.unique()))
    for s, block in stats["sensors"].items():
        keep = train.groupby("component_id").sensor_id.transform(lambda x: s not in set(x))
        check_partition(train[keep], val[val.sensor_id == s], out / f"sensor-{s}",
                        block, classes, False)
    print("Verified folds, learned gains, scores, fees, positions, order and three held-out sensors.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    audit(parser.parse_args().directory)
