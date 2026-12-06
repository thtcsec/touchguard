"""Validation-frozen first-contact routing on score-blind recorded pairs."""
import math

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .finalist_metrics import bootstrap_counts, error_ranking, fixed_coverage_threshold, intervals, uncertainty
from .replay import construct_episodes
from .specimens import stable_key
from .splits import assert_fit_split


ROUTING_SIGNALS = ("confidence", "margin", "entropy", "quality", "combined")


def quality_inputs(rows, prob, quality, name):
    q = np.asarray([quality[sid] for sid in rows.index])
    confidence = uncertainty(prob)["confidence"][:, None]
    return {"quality": q, "combined": np.column_stack((confidence, q))}[name]


def fit_quality(rows, prob, classes, quality):
    assert_fit_split(rows, "val")
    errors = classes[prob.argmax(axis=1)] != rows.label.to_numpy()
    if len(np.unique(errors)) < 2:
        return {}
    return {name: make_pipeline(StandardScaler(), LogisticRegression(C=0.1)).fit(
        quality_inputs(rows, prob, quality, name), errors
    ) for name in ("quality", "combined")}


def signals(rows, prob, quality, quality_models):
    result = uncertainty(prob)
    for name, model in quality_models.items():
        result[name] = model.predict_proba(quality_inputs(rows, prob, quality, name))[:, 1]
    return result


def replay_episodes(rows, prob, classes, quality, models, split, seed):
    contacts = rows.reset_index()
    episodes, audit = construct_episodes(contacts, seed=seed, split=split)
    if not episodes:
        raise ValueError(f"No {split} replay episodes")
    rows_by_id = pd.Series(np.arange(len(rows)), index=rows.index)
    episode = pd.DataFrame(episodes)
    first = rows_by_id.loc[episode.contact1_sequence_id].to_numpy()
    second = rows_by_id.loc[episode.contact2_sequence_id].to_numpy()
    first_prob, second_prob = prob[first], prob[second]
    fused = (first_prob + second_prob) / 2
    episode["cluster"] = rows.iloc[first].cluster.to_numpy()
    episode["first_pred"] = classes[first_prob.argmax(axis=1)]
    episode["second_pred"] = classes[second_prob.argmax(axis=1)]
    episode["fused_pred"] = classes[fused.argmax(axis=1)]
    episode["first_confidence"] = first_prob.max(axis=1)
    episode["second_confidence"] = second_prob.max(axis=1)
    episode["fused_confidence"] = fused.max(axis=1)
    episode["first_quality_failed_frames"] = [int(quality[sid][-1]) for sid in episode.contact1_sequence_id]
    episode["first_correct"] = episode.first_pred == episode.label
    episode["second_correct"] = episode.second_pred == episode.label
    episode["fused_correct"] = episode.fused_pred == episode.label
    episode["gain"] = episode.fused_correct.astype(int) - episode.first_correct.astype(int)
    episode["transition"] = np.select(
        [episode.gain > 0, episode.gain < 0, episode.first_correct],
        ["rescue", "harm", "neutral"], default="unresolved"
    )
    episode["prediction_changed"] = episode.first_pred != episode.fused_pred
    for key, values in signals(rows.iloc[first], first_prob, quality, models).items():
        episode[key] = values
    return episode, audit


def utility_fit(val, cost, replicates, seed):
    assert_fit_split(val, "val")
    edges = np.unique(val.confidence.quantile([1/3, 2/3]).to_numpy())
    bins = np.searchsorted(edges, val.confidence.to_numpy(), side="right")
    records = []
    for i in range(len(edges) + 1):
        rows = val.loc[bins == i]
        n = len(rows)
        expected_gain = float(rows.gain.sum() / (n + 10))
        lower = None
        if n:
            # This screen is unstratified because confidence bins are not class strata.
            weights, inverse = bootstrap_counts(rows.cluster, ["all"] * n, replicates, seed)
            gains = np.bincount(inverse, weights=rows.gain)
            sizes = np.bincount(inverse)
            lower = float(np.quantile((weights @ gains) / (weights @ sizes), 0.05))
        records.append({
            "bin": i, "episodes": n, "catalogs": int(rows.material_id.nunique()),
            "clusters": int(rows.cluster.nunique()), "rescues": int((rows.gain == 1).sum()),
            "harms": int((rows.gain == -1).sum()), "expected_gain": expected_gain,
            "net_score": expected_gain - cost, "lower_bound": lower,
            "eligible": bool(rows.cluster.nunique() >= 5 and lower > cost and expected_gain > cost),
        })
    return {"edges": edges.tolist(), "bins": records, "contact_cost": cost}


def utility_lookup(suspicion, fit):
    bins = np.searchsorted(fit["edges"], suspicion, side="right")
    expected = np.asarray([record["expected_gain"] for record in fit["bins"]])[bins]
    eligible = np.asarray([record["eligible"] for record in fit["bins"]])[bins]
    return expected, eligible


def request_mask(episode, policy, budget, freeze, seed):
    if policy == "accept":
        return np.zeros(len(episode), dtype=bool)
    if policy == "always_two":
        return np.ones(len(episode), dtype=bool)
    limit = math.floor(budget * len(episode))
    if policy == "utility":
        _, eligible = utility_lookup(episode.confidence.to_numpy(), freeze["utility"])
        eligible &= freeze["utility_status"][str(budget)] == "SELECTED"
    elif policy == "random":
        eligible = np.ones(len(episode), dtype=bool)
    else:
        eligible = episode[policy].to_numpy() >= freeze["thresholds"][str(budget)][policy]
    ordered = sorted(np.flatnonzero(eligible), key=lambda i: stable_key(episode.iloc[i].episode_id, seed))
    requested = np.zeros(len(episode), dtype=bool)
    requested[ordered[:limit]] = True
    return requested


def fit_policy(val, config):
    assert_fit_split(val, "val")
    budgets, seed, cost = config["budgets"], config["seed"], config["contact_cost"]
    freeze = {
        "utility": utility_fit(val, cost, config["bootstrap_replicates"], seed),
        "thresholds": {},
        "utility_status": {},
        "val_signal_quantiles": {},
    }
    for name in ROUTING_SIGNALS:
        if name in val:
            freeze["val_signal_quantiles"][name] = {
                str(q): float(val[name].quantile(q)) for q in (0, 0.25, 0.5, 0.75, 1)
            }
    for budget in budgets:
        freeze["thresholds"][str(budget)] = {
            name: -fixed_coverage_threshold(-val[name].to_numpy(), budget)
            for name in ROUTING_SIGNALS if name in val
        }
        freeze["utility_status"][str(budget)] = "SELECTED"
        mask = request_mask(val, "utility", budget, freeze, seed)
        if not mask.any() or float((val.gain.to_numpy()[mask] - cost).sum()) <= 0:
            freeze["utility_status"][str(budget)] = "NO_CANDIDATE"
    return freeze


def evaluate_policies(episode, freeze, config):
    seed = config["seed"]
    weights, inverse = bootstrap_counts(
        episode.cluster, episode.label, config["bootstrap_replicates"], seed
    )
    sizes = weights @ np.bincount(inverse)

    def summarize(policy, budget, mask, rows):
        net = mask * episode.gain.to_numpy()
        request_rate = float(mask.mean())
        utility = net - mask * config["contact_cost"]
        rows["requested"] = mask
        rows["final_prediction"] = np.where(mask, episode.fused_pred, episode.first_pred)
        rows["final_correct"] = rows.final_prediction == episode.label
        counts = {label: int((mask & (episode.transition == label)).sum())
                  for label in ("rescue", "harm", "neutral", "unresolved")}
        return {
            "policy": policy, "budget": budget, "episodes": len(episode),
            "requests": int(mask.sum()), "decision_coverage": 1.0, "request_rate": request_rate,
            "additional_contacts_per_episode": request_rate, "mean_contacts": 1 + request_rate,
            "accuracy": float(rows.final_correct.mean()), "accuracy_gain": float(net.mean()),
            "gain_95_interval": intervals((weights @ np.bincount(inverse, weights=net)) / sizes),
            "utility_95_interval": intervals((weights @ np.bincount(inverse, weights=utility)) / sizes),
            "counts": counts,
            "rates_among_requested": {key: val / mask.sum() if mask.any() else None
                                      for key, val in counts.items()},
            "unresolved_prediction_changed": int((mask & (episode.transition == "unresolved")
                                                  & episode.prediction_changed).sum()),
            "utility": {str(cost): float(net.mean() - cost * request_rate)
                        for cost in config["cost_sensitivity"]},
        }

    schedules = [("accept", 0), ("always_two", 1)]
    schedules.extend((policy, budget) for budget in config["budgets"]
                     for policy in (*freeze["thresholds"][str(budget)], "utility", "random"))
    metrics, decisions = [], []
    for policy, budget in schedules:
        rows = episode[["episode_id", "label"]].assign(policy=policy, budget=budget)
        mask = request_mask(episode, policy, budget, freeze, seed)
        metrics.append(summarize(policy, budget, mask, rows))
        decisions.append(rows)
    return metrics, pd.concat(decisions, ignore_index=True)


def quality_evaluation(rows, prob, classes, quality, models):
    errors = rows.label.to_numpy() != classes[prob.argmax(axis=1)]
    raw = signals(rows, prob, quality, models)
    return {**{name: error_ranking(errors, raw[name]) for name in ("confidence", "quality", "combined") if name in raw},
            "contacts_with_flagged_frame": int(sum(quality[sid][-1] > 0 for sid in rows.index))}
