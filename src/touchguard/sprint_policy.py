"""Select supported cost-aware routes using validation contact pairs."""
import numpy as np
import pandas as pd

from .finalist_metrics import bootstrap_counts, calibrated
from .finalist_policy import evaluate_policies, fit_policy, replay_episodes, request_mask, utility_fit, utility_lookup
from .splits import assert_fit_split


def add_calibrated_error(episodes, rows, probability, temperature):
    score = pd.Series(1 - calibrated(probability, temperature).max(axis=1), index=rows.index)
    return episodes.assign(calibrated_error=score.loc[episodes.contact1_sequence_id].to_numpy())


def fit_contexts(val, config):
    assert_fit_split(val, "val")
    policy_config = {
        "seed": config["seed"], "bootstrap_replicates": config["bootstrap"],
        "contact_cost": config["contact_cost"], "cost_sensitivity": config["cost_sensitivity"],
        "budgets": config["budgets"],
    }
    comparator = fit_policy(val, policy_config)
    cost = config["contact_cost"]
    weights, inverse = bootstrap_counts(val.cluster, val.label, config["bootstrap"], config["seed"])
    sizes = weights @ np.bincount(inverse)
    candidates, selected = {}, {}
    for axis in config["utility_contexts"]:
        remapped = val.assign(confidence=val[axis])
        fit = utility_fit(remapped, cost, config["bootstrap"], config["seed"])
        candidates[axis] = {"fit": fit, "budgets": {}}
        for budget in config["budgets"]:
            key = str(budget)
            freeze = {"utility": fit, "utility_status": {key: "SELECTED"}}
            request = request_mask(remapped, "utility", budget, freeze, config["seed"])
            reward = request * (val.gain.to_numpy() - cost)
            samples = (weights @ np.bincount(inverse, weights=reward)) / sizes
            candidates[axis]["budgets"][key] = {
                "requested": int(request.sum()), "mean_utility": float(reward.mean()),
                "lower_95_one_sided": float(np.quantile(samples, 0.05)),
            }
    for budget in config["budgets"]:
        key = str(budget)
        best = max(candidates, key=lambda axis: candidates[axis]["budgets"][key]["lower_95_one_sided"])
        bound = candidates[best]["budgets"][key]["lower_95_one_sided"]
        selected[key] = best if bound > 0 else None
    return {"comparators": comparator, "policy_config": policy_config,
            "candidates": candidates, "selected_by_budget": selected}


def route_context(episodes, policy, budget):
    axis = policy["selected_by_budget"][str(budget)]
    config = policy["policy_config"]
    if axis is None:
        return np.zeros(len(episodes), dtype=bool)
    fit = policy["candidates"][axis]["fit"]
    freeze = {"utility": fit, "utility_status": {str(budget): "SELECTED"}}
    return request_mask(episodes.assign(confidence=episodes[axis]), "utility", budget, freeze, config["seed"])


def evaluate_routes(episodes, policy):
    # Reuse the same episode denominators, costs and bootstrap as the frozen comparators.
    config = policy["policy_config"]
    comparisons, decisions = evaluate_policies(episodes, policy["comparators"], config)
    context_rows = []
    for budget in config["budgets"]:
        axis = policy["selected_by_budget"][str(budget)]
        fit = policy["candidates"][axis]["fit"] if axis else policy["comparators"]["utility"]
        table = episodes.assign(confidence=episodes[axis]) if axis else episodes
        freeze = {
            "thresholds": {str(budget): {}}, "utility": fit,
            "utility_status": {str(budget): "SELECTED" if axis else "NO_CANDIDATE"},
        }
        scoped = {**config, "budgets": [budget]}
        metrics, ledger = evaluate_policies(table, freeze, scoped)
        result = next(item for item in metrics if item["policy"] == "utility")
        comparisons.append({**result, "policy": "context_utility", "axis": axis,
                            "status": "SELECTED" if axis else "NO_CANDIDATE"})
        context_rows.append(ledger.loc[ledger.policy == "utility"].assign(policy="context_utility"))
    return comparisons, pd.concat([decisions, *context_rows], ignore_index=True)


def action(raw, scaled, flagged, frame_count, policy, budget=0.5):
    suspicion = {"confidence": 1 - float(np.max(raw)),
                 "margin": 1 - float(np.sort(raw)[-1] - np.sort(raw)[-2]),
                 "calibrated_error": 1 - float(np.max(scaled))}
    axis = policy["selected_by_budget"][str(budget)]
    # A diagnostic is available for an unsupported policy, and its status stays explicit.
    diagnostic = axis or "calibrated_error"
    fit = policy["candidates"][diagnostic]["fit"]
    value = suspicion[diagnostic]
    expected, eligible = utility_lookup(np.array([value]), fit)
    record = fit["bins"][int(np.searchsorted(fit["edges"], value, side="right"))]
    if flagged == frame_count:
        decision, reason = "ABSTAIN", "All input frames failed the image quality screen."
    elif axis and eligible[0]:
        decision, reason = "REACQUIRE", "Validation supports another contact for this score range, subject to available budget."
    elif suspicion["calibrated_error"] > policy["abstain_cost"]:
        decision, reason = "ABSTAIN", "Estimated classification error exceeds the assumed abstention cost."
    else:
        decision, reason = "ACCEPT", "Estimated error is within the abstention cost and no supported request applies."
    return {"decision": decision, "reason": reason, "axis": diagnostic,
            "candidate_status": "SELECTED" if axis else "NO_CANDIDATE",
            "expected_gain": float(expected[0]), "gain_lower_bound": record["lower_bound"],
            "validation_pairs": record["episodes"], "validation_catalogs": record["catalogs"],
            "contact_cost": fit["contact_cost"], "estimated_error": suspicion["calibrated_error"],
            "abstain_cost": policy["abstain_cost"]}
