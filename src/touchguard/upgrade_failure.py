"""Catalog-blocked failure detection on development observations only."""
import argparse
import json
from pathlib import Path
import subprocess
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from .final_research_models import geometry, matrix, predict_probe, train_probe, train_prototypes
from .finalist_data import dump
from .finalist_metrics import bootstrap_counts, error_ranking, intervals, uncertainty
from .sequence_io import sha256_file
from .specimens import stable_key
from .sprint import load_assignments

SEED = 42
CONFIDENCE = ["F0", "F1", "F2", "F3"]
GEOMETRY = ["catalog_distance", "predicted_catalog_gap"]
META = {"F4": GEOMETRY, "F5": CONFIDENCE, "F6": CONFIDENCE + GEOMETRY}
GRID = [0.05, 0.5]
BASE = ["incumbent", "logistic", "standard", "catalog", 0.05]
METHODS = CONFIDENCE + list(META)
CRITERIA = {"auroc_gain_min": 0.03, "risk_reduction_min": 0.05, "auprc_gain_min": 0,
            "majority_of_valid_outer_folds": True}
REPLICATES = 1000


def splits(rows, folds, seed):
    if (rows.groupby("cluster").label.nunique() != 1).any():
        raise ValueError("A duplicate-connected cluster spans classes")
    groups = rows.groupby("cluster").label.first()
    assignments = {}
    for _, lab in groups.groupby(groups):
        identifiers = sorted(lab.index, key=lambda key: stable_key(key, seed))
        if len(identifiers) > 1:
            assignments.update({key: i % folds for i, key in enumerate(identifiers)})
    for i in range(folds):
        assessed = rows.cluster.map(assignments).eq(i)
        train, assessment = rows.loc[~assessed], rows.loc[assessed]
        if assessment.empty or set(train.label) != set(rows.label):
            raise ValueError(f"Invalid fold {i}")
        yield train, assessment


def assert_isolated(train, assessment):
    if any(set(train[field]) & set(assessment[field]) for field in ("cluster", "material_id")):
        raise ValueError("Fitting and assessment share a catalog or copy group")
    if set(train.index) & set(assessment.index):
        raise ValueError("Fitting and assessment share a sequence")
    if not set(train.split).union(assessment.split).issubset({"train", "val"}):
        raise ValueError("Research fitting/evaluation may use only development rows")


def reference(train, evaluation, vectors, audit, stage):
    assert_isolated(train, evaluation)
    audit.append({"stage": stage, "fit": sorted(train.cluster.unique()),
                  "assess": sorted(evaluation.cluster.unique()), "fit_catalogs": int(train.material_id.nunique()),
                  "assess_contacts": len(evaluation)})
    tr = train.assign(split="train")
    head = train_probe(tr, vectors, BASE, SEED)
    prototype = train_prototypes(tr, vectors)
    t0 = perf_counter()
    probabilities = predict_probe(head, evaluation, vectors)
    logits = head[1].decision_function(head[0].transform(matrix(evaluation, vectors)))
    logits = logits - logits.mean(axis=1, keepdims=True)
    pred = head[1].classes_[probabilities.argmax(axis=1)]
    scores = uncertainty(probabilities)
    g = geometry(evaluation, vectors, prototype, pred)
    result = pd.DataFrame({"F0": scores["confidence"], "F1": scores["margin"], "F2": scores["entropy"],
                           "F3": -logits.max(axis=1) / np.maximum(np.linalg.norm(logits, axis=1), 1e-12),
                           "predicted": pred, "error": pred != evaluation.label.to_numpy()},
                          index=evaluation.index).join(g[GEOMETRY])
    if not np.isfinite(result[CONFIDENCE + GEOMETRY]).all().all():
        raise RuntimeError("Missing inference-time features")
    return result, perf_counter() - t0


def crossfit(rows, vectors, folds, seed, audit, stage):
    return pd.concat([reference(fit, assessed, vectors, audit, f"{stage}.{j}")[0]
                      for j, (fit, assessed) in enumerate(splits(rows, folds, seed))])


def meta_model(rows, cols, c):
    return make_pipeline(StandardScaler(), LogisticRegression(C=c, max_iter=1000)).fit(rows[cols], rows.error)


def rank_uniform(values, inner):
    ordered = np.sort(np.asarray(inner))
    return (np.searchsorted(ordered, values, side="left") +
            np.searchsorted(ordered, values, side="right")) / (2 * len(ordered))


def auc(y, values):
    return float(roc_auc_score(y, values)) if len(np.unique(y)) == 2 else None


def evaluate(y, scores, accepted=None):
    ranked = error_ranking(y, scores)
    for target in (.25, .50, .75):
        curve = np.asarray(ranked["curve"])
        j = np.searchsorted(curve[:, 0], target)
        ranked["risk_by_coverage"][str(target)] = {"coverage": float(curve[j, 0]), "risk": float(curve[j, 1])}
    ranked.pop("risk_by_coverage", None) if len(y) == 0 else None
    if accepted is not None:
        ranked["operating"] = {"accepted": int(sum(accepted)), "coverage": float(np.mean(accepted)),
                               "risk": float(np.mean(y[accepted])) if accepted.any() else None}
    ranked["prevalence"] = float(y.mean())
    return ranked


def compare(truth, score_a, score_b):
    y = np.asarray(truth, dtype=bool)
    def risk50(s):
        order = np.argsort(s, kind="stable")
        values = np.asarray(s)[order]
        n = np.searchsorted(values, values[(len(values) - 1) // 2], side="right")
        return float(y[order[:n]].mean())
    return [roc_auc_score(y, score_a) - roc_auc_score(y, score_b),
            average_precision_score(y, score_a) - average_precision_score(y, score_b),
            risk50(score_a) - risk50(score_b)]


def outer(train, assessment, vectors, audit, index):
    inner_results = []
    for j, (fit, val) in enumerate(splits(train, 3, SEED + index)):
        tuning_rows = crossfit(fit, vectors, 2, SEED + j, audit, f"outer.{index}.inner.{j}.meta_oof")
        ref, _ = reference(fit, val, vectors, audit, f"outer.{index}.inner.{j}.assessment")
        for name, cols in META.items():
            for c in GRID:
                ref[f"{name}:{c}"] = meta_model(tuning_rows, cols, c).predict_proba(ref[cols])[:, 1]
        ref["inner"] = j
        inner_results.append(ref)
    inner = pd.concat(inner_results)
    def strength(name):
        values = [auc(frame.error, frame[name]) for frame in inner_results]
        return np.mean([score for score in values if score is not None])
    chosen = {name: max(GRID, key=lambda c: strength(f"{name}:{c}")) for name in META}
    candidates = {name: name for name in CONFIDENCE}
    candidates.update({name: f"{name}:{c}" for name, c in chosen.items()})
    baseline = max(CONFIDENCE + ["F5"], key=lambda name: strength(candidates[name]))
    outer_oof = crossfit(train, vectors, 3, SEED + index, audit, f"outer.{index}.meta_oof")
    scored, reference_seconds = reference(train, assessment, vectors, audit, f"outer.{index}.assessment")
    t0 = perf_counter()
    for name, cols in META.items():
        fitted = meta_model(outer_oof, cols, chosen[name])
        scored[name] = fitted.predict_proba(scored[cols])[:, 1]
    meta_seconds = perf_counter() - t0
    thresholds = {}
    for name, col in candidates.items():
        thresholds[name] = float(inner[col].median())
        scored[f"rank_{name}"] = rank_uniform(scored[name].to_numpy(), inner[col])
        scored[f"accept_{name}"] = scored[name] <= thresholds[name]
    scored["best_confidence"] = baseline
    scored["rank_confidence_baseline"] = scored[f"rank_{baseline}"]
    scored["accept_confidence_baseline"] = scored[f"accept_{baseline}"]
    return scored.assign(outer=index), {
        "outer_fold": index, "strongest_confidence": baseline, "selected_C": chosen, "thresholds": thresholds,
        "inner_assessment_contacts": len(inner), "inner_training_anchor_groups": sorted(set(train.cluster) -
                                                set(train.loc[inner.index].cluster)),
        "inner_auroc": {name: float(strength(col)) for name, col in candidates.items()},
        "reference_seconds": reference_seconds, "meta_fit_and_inference_seconds": meta_seconds,
        "delta": compare(scored.error, scored.F6, scored[baseline]),
    }


def describe(table, columns):
    return {key: {"contacts": len(group), "catalogs": int(group.material_id.nunique()),
                  "error_prevalence": float(group.error.mean()),
                  "auroc": {col: auc(group.error, group[f"rank_{col}"]) for col in columns}}
            for key, group in table.groupby(table.label if table.attrs["group"] == "label" else table.sensor_id)}


def run(args):
    t0 = perf_counter()
    assignment = load_assignments(args.baseline)
    rows = assignment[assignment.split.isin(("train", "val"))].assign(cluster=lambda data: data.cluster.astype(str))
    lock = json.loads((args.old / "protocol_lock.json").read_text())
    if sha256_file(args.embeddings) != lock["features"]["frozen_sha256"]:
        raise ValueError("Sparsh embedding SHA-256 differs from verified sprint artifact")
    all_vectors = joblib.load(args.embeddings)["vectors"]
    vectors = {sid: all_vectors[sid] for sid in rows.index}
    del all_vectors
    assign_counts = rows.groupby("label").cluster.nunique().to_dict()
    args.out.mkdir(parents=True, exist_ok=False)
    if min(assign_counts.values()) < 2:
        dump(args.out / "metrics.json", {"verdict": "UNDERPOWERED", "class_groups": assign_counts})
        return
    audit, frames, folds = [], [], []
    for index, (fit, assessment) in enumerate(splits(rows, 2, SEED)):
        frame, info = outer(fit, assessment, vectors, audit, index)
        frames.append(frame)
        folds.append(info)
    result = pd.concat(frames).loc[rows.index].join(rows[["label", "material_id", "cluster", "sensor_id"]])
    if not result.index.is_unique or set(result.index) != set(rows.index):
        raise ValueError("Every authorized contact must be scored exactly once")
    y = result.error.to_numpy()
    observed = compare(y, result.rank_F6, result.rank_confidence_baseline)
    weights, groups = bootstrap_counts(result.cluster, result.label, REPLICATES, SEED)
    scores = result[["rank_F6", "rank_confidence_baseline"]].to_numpy()
    sampled = []
    for weight in weights:
        take = np.repeat(np.arange(len(result)), weight[groups])
        if len(np.unique(y[take])) == 2:
            sampled.append(compare(y[take], *scores[take].T))
    ci = intervals(np.asarray(sampled))
    verdict = ("GO" if observed[0] >= .03 and observed[1] >= 0 and observed[2] <= -.05
               and sum(fold["delta"][0] > 0 for fold in folds) > len(folds) / 2 else "NO_GO")
    methods = {}
    for name in METHODS + ["confidence_baseline"]:
        method = evaluate(y, result[f"rank_{name}"].to_numpy(), result[f"accept_{name}"].to_numpy())
        if name in META:
            p = np.clip(result[name].to_numpy(), 1e-12, 1 - 1e-12)
            method.update(nll=float(np.mean(-np.where(y, np.log(p), np.log1p(-p)))),
                          brier=float(np.mean((p - y) ** 2)))
        catalogs = result.assign(accepted=result[f"accept_{name}"]).groupby("material_id")
        method["catalog_balanced_coverage"] = float(catalogs.accepted.mean().mean())
        method["catalog_balanced_selective_risk"] = float(
            result.loc[result[f"accept_{name}"]].groupby("material_id").error.mean().mean())
        complete = catalogs.error.all()
        rejected = ~catalogs.accepted.any()
        method["complete_failure_catalogs"] = {"n": int(complete.sum()),
                                               "all_contacts_rejected": int((complete & rejected).sum())}
        methods[name] = method
    result.to_csv(args.out / "failure_oof.csv", float_format="%.17g")
    dump(args.out / "fold_manifest.json", audit)
    per = {}
    for field in ("label", "sensor_id"):
        result.attrs["group"] = field
        per[field] = describe(result, ["F5", "F6", "confidence_baseline"])
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    seconds = perf_counter() - t0
    dump(args.out / "metrics.json", {
        "code_commit": commit, "protocol_sha256": sha256_file(Path("docs/competitive_upgrade_protocol.md")),
        "split_sha256": lock["split_sha256"], "checkpoint_sha256": lock["features"]["pretrained"]["weights_sha256"],
        "cached_embeddings_sha256": lock["features"]["frozen_sha256"], "seed": SEED,
        "verdict": verdict, "preliminary": verdict == "GO" and ci[0][0] <= 0,
        "criteria": CRITERIA, "contacts": len(result), "catalogs": int(result.material_id.nunique()),
        "groups": int(result.cluster.nunique()), "class_groups": assign_counts, "invalid_outer_folds": 0,
        "catalog_balanced_accuracy": float(1 - result.groupby("material_id").error.mean().mean()),
        "folds": folds, "methods": methods, "paired_delta_auroc_auprc_risk50": observed,
        "paired_catalog_95_intervals": ci, "bootstrap_samples": len(sampled), "per_slice": per, "seconds": seconds,
    })
    print(f"{verdict}, {len(result)} development contacts, {len(folds)} outer folds, elapsed {seconds:.2f}s")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, default=Path("reports/finalist"))
    parser.add_argument("--old", type=Path, default=Path("reports/sprint-sparsh"))
    parser.add_argument("--embeddings", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    with threadpool_limits(limits=2):
        run(parser.parse_args())
