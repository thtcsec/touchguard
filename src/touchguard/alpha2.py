"""Experiments 07-09. Frozen RCT development cohorts only."""
import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.linalg import solve_triangular
from scipy.spatial.distance import cdist
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import f1_score
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from threadpoolctl import threadpool_limits

from .first_contact import checked, cohort, compare
from .finalist_metrics import bootstrap_counts
from .nonlinear_contact import fold_ids
from .replay import construct_episodes
from .splits import assert_fit_split, read_table
from .unseen import fit_scores

CACHE = "9ad2254213a80984950c3343632f38fc543e7f342653ff958c05778a011ab37e"
FEES = [0, .01, .025, .05, .10]
BASE = Path("reports/v2-alpha1")


def metric_transform(train, x, z):
    assert_fit_split(train, "train")
    scale = StandardScaler().fit(x)
    x, z = (scale.transform(a).astype(float) for a in (x, z))
    w = 1 / (train.groupby("material_id").label.transform("size") *
             train.groupby("label").material_id.transform("nunique")).to_numpy()
    labels, idx = np.unique(train.label, return_inverse=True)
    centers = np.stack([np.average(x[idx == i], axis=0, weights=w[idx == i])
                        for i in range(len(labels))])
    r = x - centers[idx]
    cov = (r.T * w) @ r / w.sum()
    sphere = np.trace(cov) / len(cov)
    if sphere <= 0:
        raise ValueError("No residual feature variation")
    chol = np.linalg.cholesky((cov + sphere * np.eye(len(cov))) / 2)
    a, b, c = [solve_triangular(chol, t.T, lower=True).T for t in (x, z, centers)]
    norm = np.sqrt((a ** 2).sum(1).mean())
    return a / norm, b / norm, c / norm, -cdist(z, centers), w / w.mean()


def predict(train, held, features, include_metric=True):
    for key in ("material_id", "component_id", "cluster"):
        if set(train[key]) & set(held[key]):
            raise ValueError("Overlapping fit and target groups")
    x, z = [np.stack([features[s] for s in block.index]) for block in (train, held)]
    scores = {"mean": fit_scores(train, x, z)}
    if include_metric:
        a, b, centers, euclidean, w = metric_transform(train, x, z)
        head = SVC(C=3, gamma="scale", break_ties=True).fit(a, train.label, sample_weight=w)
        scores.update(metric=head.decision_function(b), centroid=euclidean,
                      metric_centroid=-cdist(b, centers))
    return scores


def make_pairs(held, scores, classes, seed=42, reverse=False, frozen=None):
    split = held.split.unique().item()
    if frozen is None:
        pairs = pd.DataFrame(construct_episodes(held.reset_index(), seed=seed, split=split)[0])
    else:
        assert_fit_split(held, "val")
        pairs = frozen[frozen.contact1_sequence_id.isin(held.index)].reset_index(drop=True)
        pairs = pairs.assign(split=split, sensor_id=held.loc[pairs.contact1_sequence_id, "sensor_id"].to_numpy())
    keys = ["contact1_sequence_id", "contact2_sequence_id"]
    if reverse:
        pairs[keys] = pairs[keys[::-1]].to_numpy()
    i, j = [held.index.get_indexer(pairs[key]) for key in keys]
    if min(i.min(), j.min()) < 0 or len(np.unique(np.r_[i, j])) != 2 * len(i):
        raise ValueError("Invalid pairing")
    top = np.sort(scores[i], axis=1)[:, -2:]
    first, fused = classes[scores[i].argmax(1)], classes[(scores[i] + scores[j]).argmax(1)]
    keep = ["split", "material_id", "label", "sensor_id", *keys]
    return pairs[keep].assign(position=held.position_id.to_numpy()[i],
                              gap=top[:, 1] - top[:, 0], first=first, fused=fused,
                              change=(pairs.label == fused).astype(int) - (pairs.label == first).astype(int))


@dataclass(frozen=True)
class RequestRule:
    boundaries: list
    gains: list
    support: list

    def benefit(self, gap):
        if not np.isfinite(gap).all() or np.any(np.asarray(gap) < 0):
            raise ValueError("Invalid decision gap")
        return np.asarray(self.gains)[np.searchsorted(self.boundaries, gap, side="right")]

    def request(self, gap, fee):
        if not np.isfinite(fee) or fee < 0:
            raise ValueError("Invalid repeat cost")
        return self.benefit(gap) > fee


def learn(pairs):
    assert_fit_split(pairs, "train")
    if not pairs.change.isin([-1, 0, 1]).all() or not np.isfinite(pairs.gap).all():
        raise ValueError("Invalid training pairs")
    edges = np.unique(np.quantile(pairs.gap, np.arange(1, 10) / 10))
    idx = np.searchsorted(edges, pairs.gap, side="right")
    count = np.bincount(idx, minlength=len(edges) + 1)
    total = np.bincount(idx, weights=pairs.change, minlength=len(count))
    est = IsotonicRegression(increasing=False).fit_transform(
        np.arange(len(count)), total / (count + 20), sample_weight=count + 20)
    return RequestRule(edges.tolist(), est.tolist(), count.tolist())


def summary(p, action, fee=.05):
    delta = p.change.to_numpy()
    net = action * (delta - fee)
    return dict(n=len(p), requests=int(action.sum()), fixes=int((action & (delta == 1)).sum()),
                harms=int((action & (delta == -1)).sum()), net=float(net.mean()))


def cv_score(df, name):
    return dict(accuracy=float((df.label == df[name]).mean()),
                macro_f1=float(f1_score(df.label, df[name], labels=sorted(df.label.unique()), average="macro")))


def decisions(pairs, rule):
    return pairs.assign(benefit=rule.benefit(pairs.gap), request=rule.request(pairs.gap, .05),
                        earlier=pairs.gap < rule.boundaries[0])


def cost_report(p):
    w, ids = bootstrap_counts(p.material_id, p.label, 10000, 42)
    weights = w[:, ids]

    def interval(values):
        return np.quantile(weights @ values / weights.sum(1), [.025, .975]).tolist()

    ans = {}
    for fee in FEES:
        take = p.benefit.to_numpy() > fee
        prior = p.earlier.to_numpy()
        value = p.change.to_numpy() - fee
        ans[str(fee)] = dict(learned=summary(p, take, fee), earlier=summary(p, prior, fee),
            always=summary(p, np.ones(len(p), bool), fee), never=0,
            random_expected_net=float(take.mean() * value.mean()),
            vs_stop_95=interval(take * value), vs_earlier_95=interval((take.astype(int) - prior) * value))
    return ans


def study(train, val, vectors, out, sensor=None):
    classes = np.array(sorted(train.label.unique()))
    frozen = read_table(BASE / "pairs.csv")
    if sensor is not None:
        excluded = train.loc[train.sensor_id == sensor, "component_id"]
        train = train[~train.component_id.isin(excluded)]
        val = val[val.sensor_id == sensor]
    fold = fold_ids(train)
    cv, tables = [], []
    for i in range(5):
        held = train[fold == i]
        fit = train[fold != i]
        np.testing.assert_array_equal(sorted(fit.label.unique()), classes)
        scores = predict(fit, held, vectors, sensor is None)
        tables.append(make_pairs(held, scores["mean"], classes).assign(fold=i))
        cv.append(held.assign(fold=i, **{k: classes[s.argmax(1)] for k, s in scores.items()}))
    oof = pd.concat(tables, ignore_index=True)
    rule = learn(oof)
    scores = predict(train, val, vectors)
    p = decisions(make_pairs(val, scores["mean"], classes, frozen=frozen), rule)
    pred = val.assign(**{k: classes[s.argmax(1)] for k, s in scores.items()})
    for key, column in zip(classes, scores["mean"].T, strict=True):
        pred["score_" + key] = column
    out.mkdir(exist_ok=True, parents=True)
    pred.to_csv(out / "contacts.csv")
    p.to_csv(out / "pairs.csv", index=False)
    oof.to_csv(out / "gate_fit.csv", index=False)
    report = dict(rule=asdict(rule), training_contacts=len(train), gate_pairs=len(oof),
                  cost=cost_report(p), recognition={key: cv_score(pred, key) for key in scores})
    if sensor is not None:
        return report
    expected = frozen
    for key in ("contact1_sequence_id", "contact2_sequence_id"):
        np.testing.assert_array_equal(p[key], expected[key])
    for key in ("first", "fused"):
        np.testing.assert_array_equal(p[key], expected["mean_" + key])
    cv = pd.concat(cv)
    cv.to_csv(out / "folds.csv")
    report["cv"] = {k: cv_score(cv, k) for k in scores}
    report["recognition"] = compare(val, classes, scores, reference="mean")
    net = p.request * (p.change - .05)
    report["equal_weight"] = {key: float(net.groupby(p[key]).mean().mean()) for key in ("label", "material_id")}
    report["position"] = {str(key): summary(group, group.request.to_numpy()) for key, group in p.groupby("position")}
    alt = []
    for seed in ["reverse", *range(200, 230)]:
        pairs = make_pairs(val, scores["mean"], classes, 42 if seed == "reverse" else seed, seed == "reverse")
        alt.append(dict(seed=seed, **summary(pairs, rule.request(pairs.gap, .05))))
    pd.DataFrame(alt).to_csv(out / "stress.csv", index=False)
    report["reverse"] = alt[0]
    nets = np.array([r["net"] for r in alt[1:]])
    report["repairing"] = dict(min=float(nets.min()), max=float(nets.max()),
                                median=float(np.median(nets)), positive=int((nets > 0).sum()))
    return report


def run(cache, out):
    rows, _ = cohort()
    with np.load(checked(cache, CACHE)) as f:
        np.testing.assert_array_equal(f["ids"], rows.index)
        vectors = dict(zip(rows.index, f["windows"].mean(1), strict=True))
    train, val = [rows[rows.split == s] for s in ("train", "val")]
    report = study(train, val, vectors, out)
    report.update(cache_sha256=CACHE, classes=sorted(train.label.unique()), fee=.05, seed=42, replicates=10000)
    report["sensors"] = {str(s): study(train, val, vectors, out / f"sensor-{s}", s)
                         for s in sorted(val.sensor_id.unique())}
    metric = report["recognition"]["metric"]
    cost = report["cost"]["0.05"]
    report["passes"] = {
        "metric": bool(report["cv"]["metric"]["macro_f1"] > report["cv"]["mean"]["macro_f1"]
                       and min(metric["delta_95"][k][0] for k in ("accuracy", "macro_f1")) > 0),
        "cost": min(cost["vs_stop_95"][0], cost["vs_earlier_95"][0]) > 0,
        "robustness": bool(min(report["reverse"]["net"], report["equal_weight"]["label"],
                               *(r["cost"]["0.05"]["learned"]["net"] for r in report["sensors"].values())) > 0),
    }
    (out / "metrics.json").write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("cache", type=Path)
    parser.add_argument("--out", type=Path, default=Path("reports/v2-alpha2/studies"))
    args = parser.parse_args()
    with threadpool_limits(limits=2):
        run(args.cache, args.out)
