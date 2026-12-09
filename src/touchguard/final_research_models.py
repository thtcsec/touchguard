"""Fixed supervised probes and catalog-space diagnostics for Sparsh."""
import numpy as np
import pandas as pd
from scipy.special import softmax
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import Normalizer, StandardScaler, normalize
from sklearn.svm import LinearSVC

from .finalist_metrics import normalized_probabilities
from .splits import assert_fit_split


def matrix(rows, vectors):
    return np.stack([vectors[sid] for sid in rows.index])


def balanced_indices(labels, seed):
    rng = np.random.default_rng(seed)
    groups = [np.flatnonzero(labels == label) for label in np.unique(labels)]
    target = max(map(len, groups))
    return rng.permutation(np.concatenate([
        np.r_[group, rng.choice(group, target - len(group), replace=True)] for group in groups
    ]))


def train_probe(rows, vectors, spec, seed):
    assert_fit_split(rows, "train")
    _, kind, normalization, weighting, strength = spec
    raw = matrix(rows, vectors)
    transform = StandardScaler() if normalization == "standard" else Normalizer()
    features = transform.fit_transform(raw)
    labels = rows.label.to_numpy()
    weight = None
    if weighting == "catalog":
        counts = rows.groupby("material_id").label.transform("size")
        catalogs = rows.groupby("label").material_id.transform("nunique")
        weight = 1 / (counts * catalogs)
        weight /= weight.mean()
    if weighting == "sample":
        take = balanced_indices(labels, seed)
        features, labels = features[take], labels[take]
    class_weight = "balanced" if weighting == "class" else None
    if kind == "svm":
        head = LinearSVC(C=strength, class_weight=class_weight, dual="auto", max_iter=10000, random_state=seed)
    else:
        head = LogisticRegression(C=strength, max_iter=2000, class_weight=class_weight)
    head.fit(features, labels, sample_weight=weight)
    return transform, head


def predict_probe(model, rows, vectors):
    transformer, head = model
    x = transformer.transform(matrix(rows, vectors))
    if isinstance(head, LinearSVC):
        logits = head.decision_function(x)
        logits = logits if logits.ndim == 2 else np.column_stack((-logits, logits))
        return softmax(logits, axis=1)
    return normalized_probabilities(head.predict_proba(x))


def train_prototypes(train, vectors):
    assert_fit_split(train, "train")
    embedded = pd.DataFrame(normalize(matrix(train, vectors)), index=train.index)
    average = embedded.groupby(train.material_id).mean()
    labels = train.groupby("material_id").label.first().loc[average.index]
    return average.index.to_numpy(), labels.to_numpy(), normalize(average.to_numpy())


def geometry(rows, vectors, prototype, predicted):
    ids, labels, centers = prototype
    x = normalize(matrix(rows, vectors))
    similarity = x @ centers.T
    similarity[rows.material_id.to_numpy()[:, None] == ids] = -np.inf
    nearest = similarity.argmax(axis=1)
    matching = labels[None, :] == predicted[:, None]
    correct_class = labels[None, :] == rows.label.to_numpy()[:, None]
    predicted_similarity = np.where(matching, similarity, -np.inf).max(axis=1)
    other_similarity = np.where(~matching, similarity, -np.inf).max(axis=1)
    true_similarity = np.where(correct_class, similarity, -np.inf).max(axis=1)
    entries = pd.DataFrame({
        "nearest_train_catalog": ids[nearest], "nearest_train_class": labels[nearest],
        "catalog_distance": 1 - similarity.max(axis=1),
        "predicted_catalog_gap": other_similarity - predicted_similarity,
        "true_class_similarity": true_similarity,
        "other_class_similarity": np.where(~correct_class, similarity, -np.inf).max(axis=1),
    }, index=rows.index)
    return entries.replace([np.inf, -np.inf], np.nan)


def representation_summary(rows, vectors):
    raw = matrix(rows, vectors)
    x = normalize(raw)
    i, j = np.triu_indices(len(rows), 1)
    cosine = (x @ x.T)[i, j]
    same_id = rows.material_id.to_numpy()[i] == rows.material_id.to_numpy()[j]
    same_class = rows.label.to_numpy()[i] == rows.label.to_numpy()[j]
    scale = np.square(np.linalg.svd(raw - raw.mean(axis=0), compute_uv=False))
    distribution = scale[scale > 0] / scale.sum()
    return {
        "n": len(rows), "dimension": raw.shape[1],
        "centered_effective_rank": float(np.exp(-np.sum(distribution * np.log(distribution)))),
        "top_component_fraction": float(distribution[0]),
        "cosine": {
            label: {"n": int(mask.sum()), "mean": float(cosine[mask].mean()),
                    "p10_p50_p90": np.quantile(cosine[mask], [.1, .5, .9]).tolist()}
            for label, mask in (("within_catalog", same_id), ("between_catalog_same_class", same_class & ~same_id),
                                ("between_classes", ~same_class)) if mask.any()
        },
    }
