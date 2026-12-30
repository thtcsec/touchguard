"""Selective recontact learned on catalog-held-out training predictions."""
import argparse
import json
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler, normalize
from threadpoolctl import threadpool_limits

from .finalist_metrics import bootstrap_counts
from .first_contact import cohort, compare
from .nonlinear_contact import fold_ids
from .replay import construct_episodes
from .splits import assert_fit_split, read_table
from .unseen import fit_scores, proximity, representations

SIGNALS = ["top", "gap", "similarity", "movement", "disagree"]
COST = .05
BASE = Path("reports/v2-alpha1")


def signals(scores, deep, similarity, windows):
    top = np.sort(scores, axis=1)[:, -2:]
    movement = 1 - (normalize(windows[:, 0]) * normalize(windows[:, 1])).sum(1)
    return pd.DataFrame(dict(top=top[:, 1], gap=top[:, 1] - top[:, 0],
                             similarity=similarity, movement=movement,
                             disagree=(scores.argmax(1) != deep.argmax(1)).astype(int)))


def score_contacts(train, held, windows):
    assert_fit_split(train, "train")
    for key in ("material_id", "component_id", "cluster"):
        if set(train[key]) & set(held[key]):
            raise ValueError(f"Overlap in {key}")
    classes = np.array(sorted(train.label.unique()))
    x, z = (np.stack([windows[k] for k in block.index]) for block in (train, held))
    a, b = representations(x), representations(z)
    score, deep = [fit_scores(train, a[k], b[k]) for k in ("mean", "deep")]
    _, sim = proximity(train, a["mean"], b["mean"])
    features = signals(score, deep, sim, z)
    return classes, features, score, deep


def episode_features(held, pairs, scored):
    classes, features, score, deep = scored
    i, j = [held.index.get_indexer(pairs[f"contact{k}_sequence_id"]) for k in (1, 2)]
    if (i < 0).any() or (j < 0).any() or len(np.unique(np.r_[i, j])) != 2 * len(i):
        raise ValueError("Missing or repeated contact")
    for idx in (i, j):
        for key in ("material_id", "label"):
            np.testing.assert_array_equal(held[key].to_numpy()[idx], pairs[key])
    result = pairs[["episode_id", "material_id", "label", "contact1_sequence_id",
                    "contact2_sequence_id"]].reset_index(drop=True).copy()
    result[SIGNALS] = features.iloc[i][SIGNALS].to_numpy()
    result["first"] = classes[score[i].argmax(1)]
    result["fused"] = classes[(score[i] + score[j]).argmax(1)]
    result["change"] = ((result.fused == result.label).astype(int)
                        - (result["first"] == result.label).astype(int))
    return result


def fit_gate(training):
    assert_fit_split(training, "train")
    if training.episode_id.duplicated().any() or training.groupby("material_id").fold.nunique().max() > 1:
        raise ValueError("Training episode or catalog reused across folds")
    return make_pipeline(StandardScaler(), Ridge(alpha=50)).fit(training[SIGNALS], training.change)


def choose(model, first_signals, fee=COST):
    if not np.isfinite(fee) or not 0 <= fee <= 1:
        raise ValueError("Invalid fee")
    gain = model.predict(first_signals[SIGNALS])
    if not np.isfinite(gain).all():
        raise ValueError("Nonfinite estimated gain")
    return gain, gain > fee


def top_k(values, count):
    if not 0 <= count <= len(values):
        raise ValueError("Invalid budget")
    take = np.zeros(len(values), dtype=bool)
    take[np.argsort(-np.asarray(values), kind="stable")[:count]] = True
    return take


def evaluate(p):
    weights, ids = bootstrap_counts(p.material_id, p.label, 10000, 42)
    w = weights[:, ids]
    delta = p.change.to_numpy()
    n = len(p)
    count = int(p.request.sum())
    margin = -p.gap.to_numpy()
    masks = {"selective": p.request.to_numpy(), "never": np.zeros(n, bool),
             "always": np.ones(n, bool), "matched_margin": top_k(margin, count)}
    masks["train_margin"] = p.train_margin.to_numpy()
    for pct in (10, 25, 50):
        k = n * pct // 100
        masks[f"rank_{pct}"] = top_k(p.estimate, k)
        masks[f"margin_{pct}"] = top_k(margin, k)
    results = {}
    for key, take in masks.items():
        gain = take * (delta - COST)
        sampled = w @ gain / w.sum(1)
        results[key] = dict(requests=int(take.sum()), fixes=int((take & (delta == 1)).sum()),
                            harms=int((take & (delta == -1)).sum()), net=float(gain.mean()),
                            ci95=np.quantile(sampled, [.025, .975]).tolist())
    return dict(n=n, fee=COST, policies=results,
                matched_random_expected_net=float(count / n * (delta.mean() - COST)))


def stress(val, ref, scored, gate, threshold):
    rows = []
    first, second = "contact1_sequence_id", "contact2_sequence_id"
    for seed in ["reverse", *range(100, 130)]:
        if seed == "reverse":
            pairs = ref.rename(columns={first: second, second: first})
        else:
            pairs = pd.DataFrame(construct_episodes(val.reset_index(), seed=seed, split="val")[0])
        table = episode_features(val, pairs, scored)
        _, take = choose(gate, table[SIGNALS])
        for rule, mask in (("train_margin", table.gap < threshold), ("selective", take),
                           ("always", np.ones(len(table), bool)), ("never", np.zeros(len(table), bool))):
            selected = table.change[mask]
            rows.append(dict(seed=seed, policy=rule, n=len(table), requests=len(selected),
                             fixes=int((selected == 1).sum()), harms=int((selected == -1).sum()),
                             net=(selected.sum() - COST * len(selected)) / len(table)))
    return pd.DataFrame(rows)


def run(cache, out):
    rows, _ = cohort()
    if hashlib.sha256(cache.read_bytes()).hexdigest() != (
        "9ad2254213a80984950c3343632f38fc543e7f342653ff958c05778a011ab37e"
    ):
        raise ValueError("Expected frozen alpha.1 train/validation windows")
    train, val = [rows[rows.split == part] for part in ("train", "val")]
    with np.load(cache) as data:
        np.testing.assert_array_equal(data["ids"], rows.index)
        windows = dict(zip(data["ids"], data["windows"], strict=True))
    folds = fold_ids(train)
    pieces, cv = [], []
    for k in range(5):
        held = train[folds == k]
        pairs, _ = construct_episodes(held.reset_index(), seed=42, split="train")
        scored = score_contacts(train[folds != k], held, windows)
        classes, _, mean, deep = scored
        cv.append(held.assign(fold=k, mean=classes[mean.argmax(1)],
                              mean_deep=classes[(mean + deep).argmax(1)]))
        table = episode_features(held, pd.DataFrame(pairs), scored)
        pieces.append(table.assign(fold=k, split="train"))
    oof = pd.concat(pieces, ignore_index=True)
    gate = fit_gate(oof)
    ref = read_table(BASE / "pairs.csv")
    scored = score_contacts(train, val, windows)
    p = episode_features(val, ref, scored)
    scores = {"mean": scored[2], "mean_deep": (scored[2] + scored[3]) / 2}
    for name in ("first", "fused"):
        np.testing.assert_array_equal(p[name], ref["mean_" + name])
    classes = np.array(sorted(train.label.unique()))
    np.testing.assert_array_equal(classes[scores["mean"].argmax(1)],
                                  read_table(BASE / "validation.csv").set_index("sequence_id").loc[val.index, "mean"])
    p["estimate"], p["request"] = choose(gate, p[SIGNALS])
    threshold = float(oof.gap.quantile(.1))
    p["train_margin"] = p.gap < threshold
    result = evaluate(p)
    result["threshold"] = threshold
    sensitivity = stress(val, ref, scored, gate, threshold)
    cv = pd.concat(cv)
    result["train_cv"] = {}
    for key in ("mean", "mean_deep"):
        result["train_cv"][key] = dict(accuracy=float((cv[key] == cv.label).mean()),
            macro_f1=float(f1_score(cv.label, cv[key], average="macro", labels=sorted(cv.label.unique()))))
    result["recognition"] = compare(val, classes, scores, reference="mean")
    out.mkdir(parents=True, exist_ok=True)
    sensitivity.to_csv(out / "sensitivity.csv", index=False)
    cv.to_csv(out / "folds.csv")
    p.to_csv(out / "decisions.csv", index=False)
    oof.to_csv(out / "training.csv", index=False)
    val.assign(**{name: classes[s.argmax(1)] for name, s in scores.items()}).to_csv(out / "recognition.csv")
    (out / "metrics.json").write_text(json.dumps(result, indent=2, allow_nan=False))
    payload = dict(threshold=threshold, policies=result["policies"], recognition=result["recognition"],
                   rows=p.to_dict("records"), n=len(p), training=len(oof),
                   seeds=sensitivity[sensitivity.policy == "train_margin"].to_dict("records"))
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf8")
    embedded = json.dumps(payload, allow_nan=False).replace("<", "\\u003c")
    (out / "index.html").write_text(template.replace("@PAYLOAD@", embedded), encoding="utf8")
    print(len(oof), "training pairs", result["policies"]["selective"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("cache", type=Path)
    parser.add_argument("--out", type=Path, default=Path("reports/v2-alpha2"))
    args = parser.parse_args()
    with threadpool_limits(limits=2):
        run(args.cache, args.out)
