"""Validation-locked abstention, geometry scores and retrospective routing."""
import numpy as np
import pandas as pd

from .finalist_metrics import (
    bootstrap_counts, calibrated, error_ranking, fixed_coverage_threshold, intervals, uncertainty,
)
from .finalist_policy import replay_episodes
from .splits import assert_fit_split


def signals(raw, scaled, geometry):
    return {
        **{f"{name}_{variant}": score
           for variant, prob in (("raw", raw), ("scaled", scaled))
           for name, score in uncertainty(prob).items()},
        **{name: geometry[name].to_numpy() for name in ("catalog_distance", "predicted_catalog_gap")},
    }


def select_abstention(val, raw, scaled, geometry, classes, good, config):
    assert_fit_split(val, "val")
    scores = signals(raw, scaled, geometry)
    cost = config["abstain_cost"]
    errors = classes[raw.argmax(axis=1)] != val.label.to_numpy()
    candidates = [("confidence_scaled", cost, "cost_cutoff")]
    candidates.extend((name, fixed_coverage_threshold(value, target), str(target))
                      for name, value in scores.items() for target in config["coverage_targets"])
    ranking = []
    for axis, threshold, label in candidates:
        accept = (scores[axis] <= threshold) & good
        ranking.append({"axis": axis, "threshold": float(threshold), "target": label,
                        "coverage": float(accept.mean()), "cost": float(np.where(accept, errors, cost).mean())})
    feasible = [row for row in ranking if row["coverage"] >= config["minimum_validation_coverage"]]
    if not feasible:
        raise ValueError("No abstention rule meets validation coverage floor")
    chosen = min(feasible, key=lambda item: (item["cost"], -item["coverage"]))
    return {"selected": chosen, "scenarios": ranking, "abstain_cost": cost}


def abstention_report(rows, raw, scaled, geometry, classes, good, lock, config):
    ranking = signals(raw, scaled, geometry)
    truth = rows.label.to_numpy()
    errors = classes[raw.argmax(axis=1)] != truth
    cost = lock["abstain_cost"]
    choices = {"selected": lock["selected"], "fixed_cost": {"axis": "confidence_scaled", "threshold": cost}}
    output, decisions = {}, pd.DataFrame(ranking, index=rows.index)
    weights, inverse = bootstrap_counts(rows.cluster, truth, config["bootstrap"], config["seed"])
    sizes = weights @ np.bincount(inverse)
    for name, choice in choices.items():
        accepted = (ranking[choice["axis"]] <= choice["threshold"]) & good
        loss = np.where(accepted, errors, cost)
        improvement = cost - loss
        output[name] = {
            "accepted": int(accepted.sum()), "coverage": float(accepted.mean()),
            "risk": float(errors[accepted].mean()) if accepted.any() else None,
            "mean_loss": float(loss.mean()), "gain_vs_abstain_all": float(improvement.mean()),
            "gain_vs_abstain_all_95_interval": intervals((weights @ np.bincount(inverse, weights=improvement)) / sizes),
            "per_class": {label: {"support": int(mask.sum()), "accepted": int((mask & accepted).sum()),
                                   "coverage": float(accepted[mask].mean()),
                                   "risk": float(errors[mask & accepted].mean()) if (mask & accepted).any() else None}
                          for label in classes for mask in [truth == label]},
        }
        decisions[f"accept_{name}"] = accepted
    return {
        "metrics": output,
        "rankings": {name: error_ranking(errors, value) for name, value in ranking.items()},
    }, decisions.assign(label=truth, error=errors)


def paired_contacts(rows, raw, classes, qualities, quality_models, split, seed, temperature, geometry):
    pairs, audit = replay_episodes(rows, raw, classes, qualities, quality_models, split, seed)
    scaled = calibrated(raw, temperature)
    map_rows = geometry.assign(calibrated_error=1 - scaled.max(axis=1))
    first = map_rows.loc[pairs.contact1_sequence_id]
    for name in ("catalog_distance", "predicted_catalog_gap", "calibrated_error"):
        pairs[name] = first[name].to_numpy()
    return pairs, audit


def outcome_discrimination(pairs, axes):
    from scipy.stats import spearmanr
    from sklearn.metrics import roc_auc_score

    report = {}
    for name in axes:
        values = pairs[name].to_numpy()
        auc = {}
        for outcome in ("rescue", "harm"):
            targets = pairs.transition == outcome
            auc[outcome] = float(roc_auc_score(targets, values)) if targets.any() and not targets.all() else None
        correlation = spearmanr(values, pairs.gain.to_numpy()).statistic if np.ptp(values) and np.ptp(pairs.gain) else None
        report[name] = {"auroc": auc, "gain_spearman": None if correlation is None else float(correlation)}
    return report
