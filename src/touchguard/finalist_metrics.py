"""Scoring, calibration and catalog-cluster intervals for frozen predictions."""
import math

import numpy as np
from scipy.optimize import minimize_scalar
from scipy.special import softmax, xlogy
from sklearn.metrics import average_precision_score, roc_auc_score

from .splits import assert_fit_split


def confusion(truth, prediction, n_classes):
    return np.bincount(n_classes * truth + prediction, minlength=n_classes ** 2).reshape(
        n_classes, n_classes
    )


def scores(matrix):
    tp = matrix.diagonal(axis1=-2, axis2=-1)
    support = matrix.sum(axis=-1)
    predicted = matrix.sum(axis=-2)
    precision = tp / np.maximum(1, predicted)
    recall = tp / np.maximum(1, support)
    f1 = 2 * tp / np.maximum(1, support + predicted)
    return np.stack((tp.sum(axis=-1) / matrix.sum(axis=(-1, -2)), f1.mean(axis=-1),
                     recall.mean(axis=-1)), axis=-1), precision, recall, support


def bootstrap_counts(clusters, strata, replicates, seed):
    """Multinomial cluster multiplicities, preserving the number of clusters per stratum."""
    rng = np.random.default_rng(seed)
    keys, inverse = np.unique(clusters, return_inverse=True)
    groups = {}
    for index, label in zip(inverse, strata):
        if groups.setdefault(index, label) != label:
            raise ValueError("A bootstrap cluster spans strata")
    weights = np.zeros((replicates, len(keys)), dtype=int)
    for label in sorted(set(groups.values())):
        indices = [index for index in range(len(keys)) if groups[index] == label]
        weights[:, indices] = rng.multinomial(len(indices), np.full(len(indices), 1 / len(indices)), replicates)
    return weights, inverse


def intervals(samples):
    return np.quantile(samples, [0.025, 0.975], axis=0).T.tolist()


def classification(rows, prob, classes, replicates, seed):
    y = np.searchsorted(classes, rows.label)
    pred = prob.argmax(axis=1)
    k = len(classes)
    matrix = confusion(y, pred, k)
    overall, precision, recall, support = scores(matrix)
    weights, inverse = bootstrap_counts(rows.cluster, rows.label, replicates, seed)
    matrices = np.stack([confusion(y[inverse == i], pred[inverse == i], k)
                         for i in range(weights.shape[1])])
    sampled, _, _, _ = scores((weights @ matrices.reshape(len(matrices), -1)).reshape(-1, k, k))
    per_catalog = (
        rows.assign(correct=y == pred).groupby(["material_id", "label"]).correct
        .agg(["size", "mean"]).rename(columns={"size": "sequences", "mean": "accuracy"}).reset_index()
    )
    names = ("accuracy", "macro_f1", "balanced_accuracy")
    return {
        **dict(zip(names, overall.tolist())),
        "cluster_95_intervals": dict(zip(names, intervals(sampled))),
        "confusion_matrix": matrix.tolist(),
        "per_class": {label: {"precision": float(p), "recall": float(r), "support": int(n)}
                      for label, p, r, n in zip(classes, precision, recall, support)},
        "catalog_equal_accuracy": float(per_catalog.accuracy.mean()),
        "per_catalog": per_catalog.to_dict("records"),
    }


def paired_accuracy_gain(rows, challenger, baseline, classes, replicates, seed):
    truth = rows.label.to_numpy()
    gains = (classes[challenger.argmax(axis=1)] == truth).astype(int) - (
        classes[baseline.argmax(axis=1)] == truth
    )
    weights, inverse = bootstrap_counts(rows.cluster, rows.label, replicates, seed)
    sampled = (weights @ np.bincount(inverse, weights=gains)) / (weights @ np.bincount(inverse))
    return {"difference": float(gains.mean()), "cluster_95_interval": intervals(sampled)}


def calibrated(prob, temperature):
    return softmax(np.log(np.clip(prob, 1e-15, 1)) / temperature, axis=1)


def normalized_probabilities(prob):
    values = np.asarray(prob, dtype=np.float64)
    return values / values.sum(axis=1, keepdims=True)


def fit_temperature(rows, prob, classes):
    assert_fit_split(rows, "val")
    y = np.searchsorted(classes, rows.label)
    index = np.arange(len(rows))

    def nll(log_temperature):
        return -np.log(calibrated(prob, np.exp(log_temperature))[index, y]).mean()

    result = minimize_scalar(nll, bounds=(-3, 3), method="bounded")
    if not result.success:
        raise RuntimeError("Temperature fit failed")
    return float(np.exp(result.x)) if result.fun < nll(0) else 1.0


def uncertainty(prob):
    ordered = np.sort(prob, axis=1)
    return {
        "confidence": 1 - ordered[:, -1],
        "margin": 1 - (ordered[:, -1] - ordered[:, -2]),
        "entropy": -xlogy(prob, prob).sum(axis=1),
    }


def error_ranking(errors, suspicion):
    order = np.argsort(suspicion, kind="stable")
    ordered = suspicion[order]
    ends = np.flatnonzero(np.r_[ordered[1:] != ordered[:-1], True])
    coverage = (ends + 1) / len(errors)
    risk = errors[order].cumsum()[ends] / (ends + 1)
    return {
        "auroc": float(roc_auc_score(errors, suspicion)) if len(np.unique(errors)) == 2 else None,
        "auprc": float(average_precision_score(errors, suspicion)) if errors.any() else None,
        "aurc": float(risk @ np.diff(np.r_[0, coverage])),
        "risk_by_coverage": {str(c): {"coverage": float(coverage[j]), "risk": float(risk[j])}
                             for c in (0.50, 0.75, 0.90) for j in [np.searchsorted(coverage, c)]},
        "curve": np.column_stack((coverage, risk)).tolist(),
    }


def probability_metrics(rows, prob, classes):
    y = np.searchsorted(classes, rows.label)
    predicted = prob.argmax(axis=1)
    errors = predicted != y
    confidence = prob.max(axis=1)
    bin_ids = np.minimum(np.floor(confidence * 10).astype(int), 9)
    bins = []
    for i in range(10):
        mask = bin_ids == i
        n = int(mask.sum())
        bins.append({"lower": i / 10, "upper": (i + 1) / 10, "n": n,
                     "confidence": float(confidence[mask].mean()) if n else None,
                     "accuracy": float((~errors[mask]).mean()) if n else None})
    q = np.eye(len(classes))[y]
    return {
        "nll": float(-np.log(np.clip(prob[np.arange(len(rows)), y], 1e-15, 1)).mean()),
        "brier": float(((prob - q) ** 2).sum(axis=1).mean()),
        "ece": sum(b["n"] * abs(b["accuracy"] - b["confidence"]) for b in bins if b["n"]) / len(rows),
        "reliability_bins": bins,
        "error_ranking": {name: error_ranking(errors, values)
                          for name, values in uncertainty(prob).items()},
    }


def fixed_coverage_threshold(score, fraction):
    """Select a validation score cutoff, with equality accepted by the caller."""
    return float(np.sort(score)[math.ceil(fraction * len(score)) - 1])
