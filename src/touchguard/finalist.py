"""Fit on training contacts, freeze selection on validation, then score the test cohorts."""
import argparse
from dataclasses import asdict
import importlib.metadata
import json
from pathlib import Path
import platform
import subprocess
import time

import joblib
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from .config import load_config
from .finalist_data import dump
from .finalist_history import historical_audit
from .finalist_metrics import (
    calibrated, classification, fit_temperature, fixed_coverage_threshold, normalized_probabilities, paired_accuracy_gain,
    probability_metrics,
)
from .finalist_policy import evaluate_policies, fit_policy, fit_quality, quality_evaluation, replay_episodes, signals
from .model import build_pipeline
from .sequence_io import sha256_file
from .specimens import make_assignment, split_inventory
from .splits import assert_fit_split, read_table


def fit_contact_model(rows, cache, strategy, cfg):
    assert_fit_split(rows, "train")
    pipe = build_pipeline(cfg)
    if strategy == "frame_mean":
        data = [cache["frame_vectors"][sid] for sid in rows.index]
        pipe.fit(np.concatenate(data), np.repeat(rows.label.to_numpy(), [len(a) for a in data]))
    else:
        pipe.fit(np.stack([cache["vectors"][sid][strategy] for sid in rows.index]), rows.label)
    if int(pipe.named_steps["clf"].n_iter_.max()) >= cfg.model.max_iter:
        raise RuntimeError(f"{strategy} reached the configured iteration limit")
    return pipe


def predict_contacts(pipe, rows, cache, strategy):
    if strategy != "frame_mean":
        prob = pipe.predict_proba(np.stack([cache["vectors"][sid][strategy] for sid in rows.index]))
        return normalized_probabilities(prob)
    data = [cache["frame_vectors"][sid] for sid in rows.index]
    lengths = np.asarray([len(a) for a in data])
    prob = pipe.predict_proba(np.concatenate(data)).astype(np.float64)
    means = np.add.reduceat(prob, np.r_[0, lengths.cumsum()[:-1]], axis=0) / lengths[:, None]
    return normalized_probabilities(means)


def save_predictions(path, rows, probabilities, classes):
    predictions = rows[["label", "material_id", "sensor_id", "cluster", "split"]].copy()
    for name, prob in probabilities.items():
        predictions[f"{name}__pred"] = classes[prob.argmax(axis=1)]
        for column, values in zip(classes, prob.T):
            predictions[f"{name}__p_{column}"] = values
    predictions.to_csv(path, float_format="%.17g")


def environment():
    return {
        "python": platform.python_version(), "os": platform.platform(),
        "processor": platform.processor(), "device": "CPU", "blas_thread_limit": 2,
        "dependencies": {name: importlib.metadata.version(name) for name in
                         ("numpy", "scipy", "pandas", "pillow", "scikit-learn", "joblib", "matplotlib",
                          "threadpoolctl", "pytest")},
    }


def plots(output, raw, temperature):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (reliability, risk) = plt.subplots(1, 2, figsize=(10, 4))
    reliability.plot([0, 1], [0, 1], ":", color="#778698")
    for name, result, color in (("Raw", raw, "#2158a5"), ("Temperature scaled", temperature, "#a95023")):
        bins = [b for b in result["reliability_bins"] if b["n"]]
        reliability.scatter([b["confidence"] for b in bins], [b["accuracy"] for b in bins],
                            s=[10 + b["n"] for b in bins], label=name, color=color, alpha=0.7)
    for name, result in raw["error_ranking"].items():
        curve = np.asarray(result["curve"])
        risk.plot(curve[:, 0], curve[:, 1], label=name)
    reliability.set(xlabel="Mean confidence in bin", ylabel="Observed accuracy", xlim=(0, 1), ylim=(0, 1),
                    title="Reliability · marker area reflects count")
    risk.set(xlabel="Coverage", ylabel="Error among accepted", title="Selective prediction · raw scores")
    reliability.legend(fontsize=8)
    risk.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(output / "reliability_and_risk.png", dpi=150)
    plt.close(fig)


def fit_models(assignments, cache, config, cfg, classes):
    models, validation, validation_scores, elapsed = {}, {}, {}, {}
    primary = assignments["duplicate_aware"]
    complete = primary.index.map(lambda sid: "force_depth" in cache["vectors"][sid])
    force_subset = primary.loc[complete]
    force_supported = all(set(force_subset[force_subset.split == split].label) == set(classes)
                          for split in ("train", "val", "test"))
    for protocol, rows in assignments.items():
        variants = [(strategy, strategy, rows) for strategy in config["strategies"]
                    if strategy != "force_depth" and (protocol == "duplicate_aware" or strategy == "frame_mean")]
        if protocol == "duplicate_aware" and force_supported:
            variants.extend([("force_depth", "force_depth", force_subset),
                             ("deepest_force_cohort", "deepest", force_subset)])
        for name, strategy, subset in variants:
            started = time.perf_counter()
            train, val = [subset[subset.split == split] for split in ("train", "val")]
            estimator = fit_contact_model(train, cache, strategy, cfg)
            key = f"{protocol}/{name}"
            if list(estimator.classes_) != classes.tolist():
                raise ValueError(f"Inconsistent class order for {key}")
            prob = predict_contacts(estimator, val, cache, strategy)
            models[key] = (estimator, strategy, subset)
            validation[key] = (val, prob)
            validation_scores[key] = classification(
                val, prob, classes, config["bootstrap_replicates"], config["seed"]
            )
            elapsed[key] = time.perf_counter() - started
    eligible = [f"duplicate_aware/{name}" for name in config["strategies"] if name != "force_depth"]
    selected = max(eligible, key=lambda key: validation_scores[key]["macro_f1"])
    return models, validation, validation_scores, elapsed, selected, force_subset, force_supported


def run(cache_path, config_path, output):
    started = time.perf_counter()
    config = json.loads(config_path.read_text(encoding="utf-8"))
    cfg = load_config(Path("configs/default.yaml"))
    cache = joblib.load(cache_path)
    if cache["provenance"].get("force_channel") != "abs_raw_force_z":
        raise ValueError("Rebuild the cache with the verified archive raw force channel")
    output.mkdir(parents=True, exist_ok=False)
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    code_hashes = {path.name: sha256_file(path) for path in sorted(Path(__file__).parent.glob("*.py"))}
    contacts = cache["contacts"]
    links = sorted(set(cache["exact"]) | set(cache["near"]))
    seed = config["seed"]
    val_fraction, test_fraction = config["validation_fraction"], config["test_fraction"]
    primary = make_assignment(contacts, links, seed, val_fraction, test_fraction, True)
    catalog = make_assignment(contacts, links, seed, val_fraction, test_fraction, False)
    sensitivity = make_assignment(contacts, links, config["sensitivity_seed"], val_fraction, test_fraction, True)
    historical = primary.assign(split=contacts.historical_split)
    assignments = {"historical": historical, "duplicate_aware": primary, "sensitivity": sensitivity}
    same_assignment = primary.split.equals(catalog.split)
    if not same_assignment:
        assignments["catalog_only"] = catalog
    split_paths = {}
    for name, table in {**assignments, "catalog_only": catalog}.items():
        path = output / f"split_{name}.csv"
        table.drop(columns="historical_split").to_csv(path)
        split_paths[name] = sha256_file(path)
    cross_catalog_pairs = sorted({tuple(sorted((contacts.at[a, "material_id"], contacts.at[b, "material_id"])))
                                  for a, b in links if contacts.at[a, "material_id"] != contacts.at[b, "material_id"]})
    dump(output / "split_audit.json", {
        "exact_sequence_edges": cache["exact"], "near_sequence_edges": cache["near"],
        "cross_catalog_pairs": cross_catalog_pairs,
        "catalog_only_copy_components_across_splits": int((catalog.groupby("component_id").split.nunique() > 1).sum()),
        "historical_copy_components_across_splits": int((historical.groupby("component_id").split.nunique() > 1).sum()),
        "catalog_assignments_identical": same_assignment,
        "inventory": {name: split_inventory(table)
                      for name, table in {**assignments, "catalog_only": catalog}.items()},
    })
    dump(output / "protocol_lock.json", {
        "git_commit": commit, "source_sha256": code_hashes,
        "research_protocol_sha256": sha256_file(Path("docs/finalist_protocol.md")),
        "config_sha256": sha256_file(config_path), "config": config,
        "pipeline_config_sha256": sha256_file(Path("configs/default.yaml")),
        "pipeline_config": asdict(cfg), "split_sha256": split_paths, "cache_sha256": sha256_file(cache_path),
    })
    dump(output / "environment.json", environment())
    dump(output / "dataset.json", cache["provenance"])
    pd.Series(cache["force_audit"], name="force_log_sha256_or_exclusion").rename_axis("sequence_id").to_csv(
        output / "force_alignment.csv"
    )
    classes = np.asarray(sorted(contacts.label.unique()))
    print(f"Frozen {len(split_paths)} split manifests. Fitting fixed models.", flush=True)

    models, val, val_scores, timings, selected, force_subset, force_supported = fit_models(
        assignments, cache, config, cfg, classes
    )
    val_rows, val_prob = val[selected]
    temperature = fit_temperature(val_rows, val_prob, classes)
    quality_models = fit_quality(val_rows, val_prob, classes, cache["qualities"])
    val_episode, val_pair_audit = replay_episodes(val_rows, val_prob, classes, cache["qualities"],
                                                 quality_models, "val", seed)
    policy = fit_policy(val_episode, config)
    acceptance = 1 - fixed_coverage_threshold(1 - val_prob.max(axis=1), 0.90)
    joblib.dump({"model": models[selected][0], "strategy": models[selected][1],
                 "quality_models": quality_models, "image_size": cfg.image_size, "quality_config": cfg.quality},
                output / "selected_model.joblib")
    lock = {"selected": selected, "classes": classes.tolist(), "temperature": temperature,
            "acceptance_threshold": acceptance, "routing": policy,
            "fit_manifest_sha256": split_paths["duplicate_aware"],
            "model_sha256": sha256_file(output / "selected_model.joblib")}
    dump(output / "selection_lock.json", lock)
    dump(output / "validation_classification.json", val_scores)
    print(f"Selection frozen: {selected}; routing {policy['utility_status']}", flush=True)

    test_scores, predictions, primary_val_probabilities = {}, {}, {}
    per_protocol = {}
    reps = config["bootstrap_replicates"]
    for key, (model, strategy, rows) in models.items():
        protocol, name = key.split("/")
        test = rows[rows.split == "test"]
        prob = predict_contacts(model, test, cache, strategy)
        predictions[key] = (test, prob)
        test_scores[key] = classification(test, prob, classes, reps, seed)
        if name in ("force_depth", "deepest_force_cohort"):
            save_predictions(output / f"predictions_{name}_test.csv", test, {name: prob}, classes)
        else:
            per_protocol.setdefault(protocol, {})[name] = prob
            if protocol == "duplicate_aware":
                primary_val_probabilities[name] = val[key][1]

    for protocol, probs in per_protocol.items():
        rows = assignments[protocol]
        train, test = [rows[rows.split == split] for split in ("train", "test")]
        majority = train.label.mode()[0]
        probs["majority"] = np.tile((classes == majority).astype(float), (len(test), 1))
        test_scores[f"{protocol}/majority"] = classification(test, probs["majority"], classes, reps, seed)
        save_predictions(output / f"predictions_{protocol}_test.csv", test, probs, classes)
    save_predictions(output / "predictions_primary_validation.csv", val_rows, primary_val_probabilities, classes)

    test_rows, test_prob = predictions[selected]
    test_calibrated = calibrated(test_prob, temperature)
    val_calibrated = calibrated(val_prob, temperature)
    raw_metrics = probability_metrics(test_rows, test_prob, classes)
    calibrated_metrics = probability_metrics(test_rows, test_calibrated, classes)
    save_predictions(output / "predictions_selected_calibrated_test.csv", test_rows,
                     {"raw": test_prob, "calibrated": test_calibrated}, classes)
    uncertainty_signals = signals(test_rows, test_prob, cache["qualities"], quality_models)
    pd.DataFrame(uncertainty_signals, index=test_rows.index).assign(label=test_rows.label).to_csv(
        output / "uncertainty_selected_test.csv", float_format="%.17g"
    )
    test_accepted = (test_prob.max(axis=1) >= acceptance) & np.asarray(
        [cache["qualities"][sid][-1] < test_rows.at[sid, "n_frames"] for sid in test_rows.index]
    )
    test_correct = classes[test_prob.argmax(axis=1)] == test_rows.label.to_numpy()
    depth_gains = {
        name: paired_accuracy_gain(test_rows, prob, per_protocol["duplicate_aware"]["frame_mean"], classes, reps, seed)
        for name, prob in per_protocol["duplicate_aware"].items() if name not in ("frame_mean", "majority")
    }
    test_episode, test_pair_audit = replay_episodes(
        test_rows, test_prob, classes, cache["qualities"], quality_models, "test", seed
    )
    replay_metrics = {}
    for split, episodes, audit in (("val", val_episode, val_pair_audit), ("test", test_episode, test_pair_audit)):
        metrics, decisions = evaluate_policies(episodes, policy, config)
        episodes.to_csv(output / f"episodes_{split}.csv", index=False, float_format="%.17g")
        decisions.to_csv(output / f"decisions_{split}.csv", index=False)
        replay_metrics[split] = {"matching": audit, "policies": metrics}
    raw_history = historical_audit()
    old = read_table(Path("reports/category/eval/test_sequences_clean.csv")).set_index("sequence_id")
    old_rows, old_prob = predictions["historical/frame_mean"]
    raw_history["category"]["refit_prediction_agreement"] = float(
        (classes[old_prob.argmax(axis=1)] == old.loc[old_rows.index].pred.to_numpy()).mean()
    )
    plots(output, raw_metrics, calibrated_metrics)
    dump(output / "metrics.json", {
        "experiment_id": config["experiment_id"], "git_commit": commit, "classes": classes.tolist(),
        "seed": seed, "selected": selected, "historical": raw_history, "classification": test_scores,
        "paired_depth_gains_vs_frame_mean": depth_gains,
        "force_ablation": {"supported": force_supported, "inventory": split_inventory(force_subset),
                           "selection_eligible": False},
        "calibration": {"val_raw": probability_metrics(val_rows, val_prob, classes),
                        "val_temperature": probability_metrics(val_rows, val_calibrated, classes),
                        "test_raw": raw_metrics, "test_temperature": calibrated_metrics},
        "quality": quality_evaluation(test_rows, test_prob, classes, cache["qualities"], quality_models),
        "selective_operating_point": {
            "cutoff": acceptance, "val_target": 0.90, "test_accepted": int(test_accepted.sum()),
            "test_coverage": float(test_accepted.mean()),
            "test_selective_risk": float((~test_correct[test_accepted]).mean()) if test_accepted.any() else None,
        },
        "replay": replay_metrics,
        "resources": {"run_seconds": time.perf_counter() - started, "train_and_validate_seconds": timings,
                      "frame_descriptor_cache_bytes": cache_path.stat().st_size, "gpu_vram_bytes": 0},
        "limitations": ["Catalog IDs proxy physical specimens", "RCT has limited independent rare-category samples",
                        "Fixed-split cluster intervals are conditional on observed catalogs",
                        "Validation supports both selection and temperature optimization",
                        "Near-copy check is limited to closely aligned low-resolution trajectories",
                        "Recorded matched pairs and batch quotas do not simulate online arrival or robot action"],
    })
    print(f"Saved {output / 'metrics.json'}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path("reports/finalist_features.joblib"))
    parser.add_argument("--config", type=Path, default=Path("configs/finalist.json"))
    parser.add_argument("--out", type=Path, default=Path("reports/finalist"))
    args = parser.parse_args()
    with threadpool_limits(limits=2):
        run(args.cache, args.config, args.out)


if __name__ == "__main__":
    main()
