from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np
from sklearn.metrics import accuracy_score, f1_score


@dataclass
class SelectiveMetrics:
    n_eligible: int
    n_accepted: int
    n_rejected: int
    coverage: float
    n_correct_accepted: int | None
    selective_risk: float | None
    clean_rejection_rate: float | None
    ungated_accuracy: float | None
    ungated_macro_f1: float | None
    note: str

    def to_dict(self) -> dict:
        return {
            "n_eligible": self.n_eligible,
            "n_accepted": self.n_accepted,
            "n_rejected": self.n_rejected,
            "coverage": self.coverage,
            "n_correct_accepted": self.n_correct_accepted,
            "selective_risk": self.selective_risk,
            "clean_rejection_rate": self.clean_rejection_rate,
            "ungated_accuracy": self.ungated_accuracy,
            "ungated_macro_f1": self.ungated_macro_f1,
            "note": self.note,
        }


def _as_bool(mask: Iterable[bool]) -> np.ndarray:
    return np.asarray(list(mask), dtype=bool)


def selective_metrics(
    y_true: Iterable,
    y_pred: Iterable,
    accepted: Iterable[bool],
    *,
    is_clean: bool = True,
    labels: Iterable | None = None,
) -> SelectiveMetrics:
    """Coverage / selective risk with explicit zero-acceptance handling.

    Selective risk is the error rate among accepted cases. If nothing is
    accepted, risk is reported as None (not 0.0).
    """
    y_true_arr = np.asarray([str(v) for v in y_true])
    y_pred_arr = np.asarray([str(v) for v in y_pred])
    acc_mask = _as_bool(accepted)
    if y_true_arr.shape[0] != y_pred_arr.shape[0] or y_true_arr.shape[0] != acc_mask.shape[0]:
        raise ValueError("y_true, y_pred, and accepted must have the same length")

    n = int(y_true_arr.shape[0])
    n_accepted = int(acc_mask.sum())
    n_rejected = n - n_accepted
    coverage = float(n_accepted / n) if n else 0.0

    ungated_acc = None
    ungated_f1 = None
    if n:
        ungated_acc = float(accuracy_score(y_true_arr, y_pred_arr))
        ungated_f1 = float(
            f1_score(
                y_true_arr,
                y_pred_arr,
                average="macro",
                labels=list(labels) if labels is not None else None,
                zero_division=0,
            )
        )

    if n_accepted == 0:
        return SelectiveMetrics(
            n_eligible=n,
            n_accepted=0,
            n_rejected=n_rejected,
            coverage=coverage,
            n_correct_accepted=None,
            selective_risk=None,
            clean_rejection_rate=1.0 if is_clean and n else (0.0 if n == 0 else None),
            ungated_accuracy=ungated_acc,
            ungated_macro_f1=ungated_f1,
            note="zero accepted predictions; selective risk is undefined (not 0)",
        )

    correct = y_true_arr[acc_mask] == y_pred_arr[acc_mask]
    n_correct = int(correct.sum())
    risk = float(1.0 - (n_correct / n_accepted))
    clean_rej = float(n_rejected / n) if is_clean else None
    return SelectiveMetrics(
        n_eligible=n,
        n_accepted=n_accepted,
        n_rejected=n_rejected,
        coverage=coverage,
        n_correct_accepted=n_correct,
        selective_risk=risk,
        clean_rejection_rate=clean_rej,
        ungated_accuracy=ungated_acc,
        ungated_macro_f1=ungated_f1,
        note="",
    )


def coverage_at_threshold(confidences: Iterable[float], threshold: float) -> float:
    conf = np.asarray(list(confidences), dtype=float)
    if conf.size == 0:
        return 0.0
    return float((conf >= threshold).mean())


def threshold_for_target_coverage(
    confidences: Iterable[float],
    target_coverage: float,
) -> float:
    """Smallest threshold whose clean coverage is >= target, else the max conf.

    Uses validation confidences only. If even the lowest threshold (accept all
    finite confidences) cannot reach the target, the returned threshold is 0.0
    and achieved coverage must be reported separately.
    """
    conf = np.asarray(list(confidences), dtype=float)
    if conf.size == 0:
        return 1.0
    conf_sorted = np.sort(conf)[::-1]
    n = conf_sorted.size
    target_n = int(np.ceil(target_coverage * n))
    target_n = min(max(target_n, 1), n)
    return float(conf_sorted[target_n - 1])
