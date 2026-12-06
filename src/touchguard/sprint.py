"""Run the validation-locked competitive shortlist on the original catalog split."""
import argparse
import json
from pathlib import Path
import subprocess
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
from sklearn.kernel_approximation import Nystroem
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from .config import load_config
from .finalist import environment, fit_contact_model, predict_contacts, save_predictions
from .finalist_data import dump
from .finalist_metrics import (
    calibrated, classification, fit_temperature, normalized_probabilities,
    paired_accuracy_gain, probability_metrics,
)
from .finalist_policy import fit_quality, replay_episodes
from .sequence_io import sha256_file
from .splits import assert_fit_split, read_table
from .sprint_policy import action, add_calibrated_error, evaluate_routes, fit_contexts


def fit_model(rows, cache, features, spec, cfg, seed):
    assert_fit_split(rows, "train")
    name, representation, weighting, c = spec
    if representation == "frame_mean":
        return fit_contact_model(rows, cache, representation, cfg)
    matrix = np.stack([features[representation][sid] for sid in rows.index])
    steps = [("scale", StandardScaler())]
    if name.endswith("_rbf"):
        steps.append(("kernel", Nystroem(gamma=1 / matrix.shape[1], n_components=min(256, len(rows)),
                                        random_state=seed)))
    steps.append(("clf", LogisticRegression(C=c, max_iter=2000,
                                           class_weight="balanced" if weighting == "balanced" else None)))
    sample_weight = None
    if weighting == "catalog":
        group_counts = rows.groupby("material_id").label.transform("size")
        catalogs = rows.groupby("label").material_id.transform("nunique")
        sample_weight = 1 / (group_counts * catalogs)
        sample_weight /= sample_weight.mean()
    return Pipeline(steps).fit(matrix, rows.label, clf__sample_weight=sample_weight)


def predict(model, rows, cache, features, spec):
    representation = spec[1]
    if representation == "frame_mean":
        return predict_contacts(model, rows, cache, representation)
    return normalized_probabilities(model.predict_proba(np.stack([features[representation][sid] for sid in rows.index])))


def load_assignments(baseline):
    path = baseline / "split_duplicate_aware.csv"
    lock = json.loads((baseline / "protocol_lock.json").read_text())
    if sha256_file(path) != lock["split_sha256"]["duplicate_aware"]:
        raise ValueError("Frozen finalist split fingerprint changed")
    rows = read_table(path).set_index("sequence_id")
    if not rows.index.is_unique or (rows.groupby("material_id").split.nunique() > 1).any():
        raise ValueError("Frozen split isolation check failed")
    return rows


def baseline_diagnostics(baseline, rows, trace, out, catalogs):
    pred = read_table(baseline / "predictions_selected_calibrated_test.csv").set_index("sequence_id")
    test = rows[rows.split == "test"]
    if not pred.label.sort_index().equals(test.label.sort_index()):
        raise ValueError("Baseline predictions disagree with frozen test labels")
    metadata = pd.DataFrame.from_dict(trace, orient="index")
    data = test[["label", "material_id", "sensor_id"]].join(metadata).join(pred[["raw__pred"]])
    data["confidence"] = pred.filter(like="raw__p_").max(axis=1)
    data["correct"] = data.label == data.raw__pred
    data["confidence_bin"] = pd.cut(data.confidence, [0, .35, .50, .70, .90, 1], include_lowest=True).astype(str)
    data["span_bin"] = pd.cut(data.span_mm, [-.001, .1, 1.0, 1.6, 2.0, np.inf]).astype(str)
    data.to_csv(out / "diagnostic_contacts.csv")
    summary = {}
    for field in ("material_id", "label", "sensor_id", "position", "frames", "span_bin", "confidence_bin"):
        summary[field] = (data.groupby(field).correct.agg(["size", "mean"]).reset_index()
                          .rename(columns={"size": "n", "mean": "accuracy"}).to_dict("records"))
    summary["confusions"] = (data.loc[~data.correct].groupby(["label", "raw__pred"]).size()
                             .sort_values(ascending=False).rename("n").reset_index().to_dict("records"))
    summary["catalogs_per_class"] = catalogs
    return summary


def select(rows, prob, scaled, quality, lock):
    return [action(raw, cal, int(quality[sid][-1]), int(rows.at[sid, "n_frames"]), lock)
            for sid, raw, cal in zip(rows.index, prob, scaled)]


def run(args):
    started = perf_counter()
    config = json.loads(args.config.read_text())
    cfg = load_config(Path("configs/default.yaml"))
    rows = load_assignments(args.baseline)
    cache = joblib.load(args.cache)
    rest = joblib.load(args.rest)
    if (rest["manifest_sha256"] != cache["provenance"]["frame_manifest_sha256"]
            or set(rows.index) != set(rest["vectors"]) or set(rows.index) != set(cache["frame_vectors"])):
        raise ValueError("Feature inputs or frozen split disagree")
    features = {"mean_std": {sid: data["mean_std"] for sid, data in cache["vectors"].items()},
                "rest_texture": rest["vectors"]}
    source = {"rest_sha256": sha256_file(args.rest), "frame_cache_sha256": sha256_file(args.cache),
              "dataset": cache["provenance"]}
    if args.frozen:
        pretrained = joblib.load(args.frozen)
        if pretrained["manifest_sha256"] != rest["manifest_sha256"] or set(pretrained["vectors"]) != set(rows.index):
            raise ValueError("Frozen representations use a different RCT cohort")
        features["sparsh"] = pretrained["vectors"]
        source["pretrained"] = pretrained["provenance"]
        source["frozen_sha256"] = sha256_file(args.frozen)
    args.out.mkdir(parents=True, exist_ok=False)
    protocol = {
        "git_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "config": config, "config_sha256": sha256_file(args.config),
        "protocol_sha256": sha256_file(Path("docs/sprint_protocol.md")),
        "split_sha256": sha256_file(args.baseline / "split_duplicate_aware.csv"),
        "baseline_metrics_sha256": sha256_file(args.baseline / "metrics.json"),
        "features": source, "environment": environment(),
    }
    dump(args.out / "protocol_lock.json", protocol)
    train, val, test = [rows[rows.split == split] for split in ("train", "val", "test")]
    classes = np.array(sorted(train.label.unique()))
    reps, seed = config["bootstrap"], config["seed"]
    models, val_prob, validation, timings = {}, {}, {}, {}
    specs = config["models"] + (config["frozens"] if args.frozen else [])
    for spec in specs:
        name = spec[0]
        t0 = perf_counter()
        fit = fit_model(train, cache, features, spec, cfg, seed)
        models[name] = fit
        val_prob[name] = predict(fit, val, cache, features, spec)
        validation[name] = classification(val, val_prob[name], classes, reps, seed)
        timings[name] = perf_counter() - t0
    selected = max((spec[0] for spec in config["models"]), key=lambda name: validation[name]["macro_f1"])
    temperature = fit_temperature(val, val_prob[selected], classes)
    quality_models = fit_quality(val, val_prob[selected], classes, cache["qualities"])
    val_eps, val_audit = replay_episodes(val, val_prob[selected], classes, cache["qualities"], quality_models, "val", seed)
    val_eps = add_calibrated_error(val_eps, val, val_prob[selected], temperature)
    policy = fit_contexts(val_eps, config)
    policy["abstain_cost"] = config["abstain_cost"]
    spec = next(spec for spec in specs if spec[0] == selected)
    bundle = args.out / "model.joblib"
    joblib.dump({"model": models[selected], "spec": spec}, bundle)
    lock = {"selected": selected, "classes": classes.tolist(), "temperature": temperature, "policy": policy,
            "model_sha256": sha256_file(bundle), "validation_macro_f1": {
                name: row["macro_f1"] for name, row in validation.items()}}
    dump(args.out / "selection_lock.json", lock)
    print(f"Validation frozen: {selected}; {policy['selected_by_budget']}", flush=True)

    test_prob = {spec[0]: predict(models[spec[0]], test, cache, features, spec) for spec in specs}
    frozen = read_table(args.baseline / "predictions_selected_calibrated_test.csv").set_index("sequence_id")
    expected = frozen.loc[test.index].raw__pred.to_numpy()
    if not np.array_equal(classes[test_prob["frame_mean"].argmax(axis=1)], expected):
        raise ValueError("Control refit disagrees with frozen finalist predictions")
    majority = np.tile((classes == train.label.mode()[0]).astype(float), (len(test), 1))
    test_prob["majority"] = majority
    test_results = {}
    for name, prob in test_prob.items():
        test_results[name] = classification(test, prob, classes, reps, seed)
        test_results[name]["paired_vs_frame_mean"] = paired_accuracy_gain(
            test, prob, test_prob["frame_mean"], classes, reps, seed)
        test_results[name]["paired_vs_majority"] = paired_accuracy_gain(test, prob, majority, classes, reps, seed)
    save_predictions(args.out / "probabilities_test.csv", test, test_prob, classes)
    save_predictions(args.out / "probabilities_val.csv", val, val_prob, classes)
    selected_prob = test_prob[selected]
    scaled = calibrated(selected_prob, temperature)
    test_eps, test_audit = replay_episodes(test, selected_prob, classes, cache["qualities"], quality_models, "test", seed)
    test_eps = add_calibrated_error(test_eps, test, selected_prob, temperature)
    replay = {}
    for split, eps, audit in (("val", val_eps, val_audit), ("test", test_eps, test_audit)):
        metrics, decisions = evaluate_routes(eps, policy)
        eps.to_csv(args.out / f"pairs_{split}.csv", index=False)
        decisions.to_csv(args.out / f"routing_{split}.csv", index=False)
        replay[split] = {"audit": audit, "metrics": metrics}
    decisions = pd.DataFrame(select(test, selected_prob, scaled, cache["qualities"], policy), index=test.index)
    errors = classes[selected_prob.argmax(axis=1)] != test.label.to_numpy()
    accepted = decisions.decision == "ACCEPT"
    terminal = decisions.assign(label=test.label, predicted=classes[selected_prob.argmax(axis=1)], error=errors)
    terminal.to_csv(args.out / "contact_decisions.csv")
    performance = {"coverage": float(accepted.mean()),
                   "selective_risk": float(errors[accepted].mean()) if accepted.any() else None,
                   "standalone_accept_or_abstain_cost": float(np.where(
                       accepted, errors, config["abstain_cost"]).mean())}
    catalogs = rows.groupby(["split", "label"]).material_id.nunique().rename("catalogs").reset_index().to_dict("records")
    diagnostic = baseline_diagnostics(args.baseline, rows, rest["trace"], args.out, catalogs)
    dump(args.out / "metrics.json", {
        "selection": selected, "classes": classes.tolist(), "validation": validation,
        "test": test_results, "temperature": temperature, "terminal": performance,
        "calibration": {"raw": probability_metrics(test, selected_prob, classes),
                        "scaled": probability_metrics(test, scaled, classes)},
        "routing": replay, "baseline_diagnostics": diagnostic,
        "seconds": perf_counter() - started, "fit_seconds": timings,
    })
    print(f"Saved {args.out / 'metrics.json'}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/sprint.json"))
    parser.add_argument("--baseline", type=Path, default=Path("reports/finalist"))
    parser.add_argument("--cache", type=Path, default=Path("reports/finalist_verified_features.joblib"))
    parser.add_argument("--rest", type=Path, default=Path("data/rct/sprint-rest.joblib"))
    parser.add_argument("--frozen", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with threadpool_limits(limits=2):
        run(args)


if __name__ == "__main__":
    main()
