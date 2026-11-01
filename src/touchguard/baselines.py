"""Train-only reference predictors. Not additional learned models."""

from __future__ import annotations

from collections import Counter
from typing import Any, Iterable

import numpy as np
from sklearn.metrics import accuracy_score, f1_score


def _stringify(values: Iterable) -> list[str]:
    return [str(v) for v in values]


def majority_class_reference(
    train_labels: Iterable,
    eval_labels: Iterable,
    classes: list[str],
) -> dict[str, Any]:
    """Always predict the majority train class. Fitted on train labels only."""
    train = _stringify(train_labels)
    eval_y = _stringify(eval_labels)
    if not train:
        raise ValueError("majority-class reference requires non-empty train labels")
    majority = Counter(train).most_common(1)[0][0]
    pred = [majority] * len(eval_y)
    acc = float(accuracy_score(eval_y, pred)) if eval_y else None
    f1 = (
        float(f1_score(eval_y, pred, average="macro", labels=classes, zero_division=0))
        if eval_y
        else None
    )
    return {
        "name": "majority_class",
        "fitted_on": "train_labels_only",
        "majority_class": majority,
        "n_eval": len(eval_y),
        "accuracy": acc,
        "macro_f1": f1,
    }


def class_balanced_random_reference(
    eval_labels: Iterable,
    classes: list[str],
    seed: int,
    n_trials: int = 200,
) -> dict[str, Any]:
    """Uniform draws over classes. Reports mean and a single seeded draw.

    Expected accuracy is 1/n_classes. This is not a learned model.
    """
    eval_y = np.asarray(_stringify(eval_labels))
    class_list = [str(c) for c in classes]
    n_classes = max(len(class_list), 1)
    expected_acc = 1.0 / n_classes
    if eval_y.size == 0:
        return {
            "name": "class_balanced_random",
            "fitted_on": "class_list_only",
            "n_classes": n_classes,
            "expected_accuracy": expected_acc,
            "n_eval": 0,
            "accuracy": None,
            "macro_f1": None,
            "mean_accuracy": None,
            "mean_macro_f1": None,
            "n_trials": n_trials,
            "seed": seed,
        }
    rng = np.random.default_rng(seed)
    draw = rng.choice(class_list, size=eval_y.size, replace=True)
    acc = float(accuracy_score(eval_y, draw))
    f1 = float(f1_score(eval_y, draw, average="macro", labels=class_list, zero_division=0))
    accs = []
    f1s = []
    for i in range(n_trials):
        trial = rng.choice(class_list, size=eval_y.size, replace=True)
        accs.append(float(accuracy_score(eval_y, trial)))
        f1s.append(float(f1_score(eval_y, trial, average="macro", labels=class_list, zero_division=0)))
    return {
        "name": "class_balanced_random",
        "fitted_on": "class_list_only",
        "n_classes": n_classes,
        "expected_accuracy": expected_acc,
        "n_eval": int(eval_y.size),
        "accuracy": acc,
        "macro_f1": f1,
        "mean_accuracy": float(np.mean(accs)),
        "mean_macro_f1": float(np.mean(f1s)),
        "n_trials": n_trials,
        "seed": seed,
    }
