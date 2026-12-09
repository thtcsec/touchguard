"""Frozen-split Sparsh study. Lock validation decisions before testing."""
import argparse
import json
from pathlib import Path
import subprocess
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from .finalist import save_predictions
from .finalist_data import dump
from .finalist_metrics import calibrated, classification, fit_temperature, paired_accuracy_gain, probability_metrics
from .finalist_policy import fit_quality
from .final_research_decision import abstention_report, outcome_discrimination, paired_contacts, select_abstention
from .final_research_models import geometry, matrix, predict_probe, representation_summary, train_probe, train_prototypes
from .sequence_io import sha256_file
from .sprint import load_assignments
from .sprint_policy import evaluate_routes, fit_contexts
from .splits import assert_fit_split, read_table


def selection(val, predictions, classes, config, incumbent="incumbent"):
    assert_fit_split(val, "val")
    summaries = {name: classification(val, prob, classes, config["bootstrap"], config["seed"])
                 for name, prob in predictions.items()}
    challenger = max((name for name in predictions if name != incumbent), key=lambda name: summaries[name]["macro_f1"])
    for name, prob in predictions.items():
        summaries[name]["paired_vs_incumbent"] = paired_accuracy_gain(
            val, prob, predictions[incumbent], classes, config["bootstrap"], config["seed"])
    improved_f1 = summaries[challenger]["macro_f1"] > summaries[incumbent]["macro_f1"]
    lower = summaries[challenger]["paired_vs_incumbent"]["cluster_95_interval"][0]
    promoted = challenger if improved_f1 and lower > 0 else incumbent
    ranks = sorted(summaries, key=lambda name: -summaries[name]["macro_f1"])
    return challenger, promoted, ranks, summaries


def assert_frozen_inputs(args, rows):
    source = json.loads((args.previous / "protocol_lock.json").read_text())
    expected_split = sha256_file(args.baseline / "split_duplicate_aware.csv")
    if source["split_sha256"] != expected_split or source["features"]["frozen_sha256"] != sha256_file(args.embeddings):
        raise ValueError("Primary split or Sparsh embedding artifact differs from original sprint")
    payload, alternate = [joblib.load(path) for path in (args.embeddings, args.alternate)]
    if payload["manifest_sha256"] != alternate["manifest_sha256"]:
        raise ValueError("Preprocessing sensitivity cache used another manifest")
    if (alternate["provenance"]["background_mode"] != "shallow"
            or set(rows.index) != set(payload["vectors"]) or set(rows.index) != set(alternate["vectors"])):
        raise ValueError("Feature caches disagree with the frozen cohort or sensitivity protocol")
    if payload["provenance"]["weights_sha256"] != alternate["provenance"]["weights_sha256"]:
        raise ValueError("Preprocessing sensitivity changed encoder weights")
    return payload, alternate


def analysis(rows, cpu, pred, geometry_table, alternate, rest, classes):
    row = rows[["material_id", "label", "sensor_id", "position_id", "n_frames"]].copy()
    row["predicted"] = classes[pred.argmax(axis=1)]
    row["cpu_prediction"] = cpu.loc[row.index].raw__pred
    row["confidence"] = pred.max(axis=1)
    row["correct"] = row.predicted == row.label
    row["cpu_correct"] = row.cpu_prediction == row.label
    row["span_mm"] = pd.Series({sid: values["span_mm"] for sid, values in rest["trace"].items()})
    row["span_mm"] = row.span_mm.round(3)
    row["nearest_class_correct"] = geometry_table.nearest_train_class == row.label
    row = row.join(geometry_table)
    if alternate is not None:
        row["shallow_reference_cosine"] = alternate
    agg = row.groupby(["material_id", "label"]).agg(
        contacts=("correct", "size"), correct=("correct", "sum"), cpu_correct=("cpu_correct", "sum"),
        nearest_class_correct=("nearest_class_correct", "sum"), average_confidence=("confidence", "mean"),
        catalog_distance=("catalog_distance", "mean"), true_class_similarity=("true_class_similarity", "mean"),
        other_class_similarity=("other_class_similarity", "mean"),
    ).reset_index()
    evidence = {
        "catalogs": agg.to_dict("records"),
        "sparsh_zero_catalogs": agg.loc[agg.correct == 0, "material_id"].tolist(),
        "cpu_zero_catalogs": agg.loc[agg.cpu_correct == 0, "material_id"].tolist(),
        "slices": {field: row.groupby(field).correct.agg(["size", "mean"]).reset_index().to_dict("records")
                   for field in ("label", "sensor_id", "position_id", "n_frames", "span_mm")},
        "worst_confusions": row.loc[~row.correct].groupby(["label", "predicted"]).size()
        .sort_values(ascending=False).head(15).rename("n").reset_index().to_dict("records"),
    }
    return evidence, row


def run(args):
    started = perf_counter()
    config = json.loads(args.config.read_text())
    rows = load_assignments(args.baseline)
    payload, alternate = assert_frozen_inputs(args, rows)
    vectors, shallow = payload["vectors"], alternate["vectors"]
    train, val, test = [rows[rows.split == split] for split in ("train", "val", "test")]
    classes = np.asarray(sorted(train.label.unique()))
    seed, reps = config["seed"], config["bootstrap"]
    quality = joblib.load(args.cache)["qualities"]
    rest = joblib.load(args.rest)
    args.out.mkdir(parents=True, exist_ok=False)
    dump(args.out / "protocol_lock.json", {
        "source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "config": config, "config_sha256": sha256_file(args.config),
        "protocol_sha256": sha256_file(Path("docs/final_research_protocol.md")),
        "split_sha256": sha256_file(args.baseline / "split_duplicate_aware.csv"),
        "incumbent_cache_sha256": sha256_file(args.embeddings),
        "alternate_cache_sha256": sha256_file(args.alternate), "alternate_provenance": alternate["provenance"],
    })
    models = {spec[0]: train_probe(train, vectors, spec, seed) for spec in config["models"]}
    val_prob = {name: predict_probe(model, val, vectors) for name, model in models.items()}
    challenger, promoted, ranks, validation = selection(val, val_prob, classes, config)
    alternate_model = train_probe(train, shallow, config["models"][0], seed)
    shallow_prob = predict_probe(alternate_model, val, shallow)
    alternate_metrics = classification(val, shallow_prob, classes, reps, seed)
    alternate_metrics["paired_vs_archive"] = paired_accuracy_gain(val, shallow_prob, val_prob["incumbent"], classes, reps, seed)
    alternate_metrics["argmax_agreement"] = float((shallow_prob.argmax(axis=1) == val_prob["incumbent"].argmax(axis=1)).mean())
    primary, secondary = matrix(val, vectors), matrix(val, shallow)
    cosine = np.sum(primary * secondary, axis=1) / (np.linalg.norm(primary, axis=1) * np.linalg.norm(secondary, axis=1))
    alternate_metrics["paired_cosine_p10_p50_p90"] = np.quantile(cosine, [.1, .5, .9]).tolist()
    functions = {}
    prior_val = read_table(args.previous / "probabilities_val.csv").set_index("sequence_id")
    np.testing.assert_allclose(val_prob["incumbent"], prior_val.loc[val.index, [
        f"sparsh_linear__p_{label}" for label in classes]], rtol=0, atol=1e-12)
    prototypes = train_prototypes(train, vectors)
    chosen = ("incumbent", challenger)
    for name in chosen:
        raw = val_prob[name]
        temp = fit_temperature(val, raw, classes)
        geom = geometry(val, vectors, prototypes, classes[raw.argmax(axis=1)])
        quality_models = fit_quality(val, raw, classes, quality)
        abstention = select_abstention(val, raw, calibrated(raw, temp), geom, classes,
                                       valid_frames(val, quality), config)
        episodes, audit = paired_contacts(val, raw, classes, quality, quality_models, "val", seed, temp, geom)
        routing = fit_contexts(episodes, config)
        functions[name] = (temp, abstention, routing, quality_models, episodes, audit)
        joblib.dump(models[name], args.out / f"{name}.joblib")
    lock = {
        "challenger": challenger, "retained": promoted, "validation_order": ranks,
        "models": {name: {"temperature": state[0], "abstention": state[1], "routing": state[2],
                          "sha256": sha256_file(args.out / f"{name}.joblib")}
                   for name, state in functions.items()},
    }
    dump(args.out / "selection_lock.json", lock)
    save_predictions(args.out / "probabilities_val.csv", val, {**val_prob, "shallow_reference": shallow_prob}, classes)
    print(f"Validation lock written: challenger={challenger}, retained={promoted}", flush=True)

    test_prob = {name: predict_probe(models[name], test, vectors) for name in chosen}
    prior_test = read_table(args.previous / "probabilities_test.csv").set_index("sequence_id")
    np.testing.assert_allclose(test_prob["incumbent"], prior_test.loc[test.index, [
        f"sparsh_linear__p_{label}" for label in classes]], rtol=0, atol=1e-12)
    majority = np.tile((classes == train.label.mode()[0]).astype(float), (len(test), 1))
    test_results, reliability, playback = {}, {}, {}
    for name, (temp, abstain, policy, quality_models, val_pairs, val_audit) in functions.items():
        prob = test_prob[name]
        scaled = calibrated(prob, temp)
        geom = geometry(test, vectors, prototypes, classes[prob.argmax(axis=1)])
        summary = classification(test, prob, classes, reps, seed)
        summary["paired_vs_incumbent"] = paired_accuracy_gain(test, prob, test_prob["incumbent"], classes, reps, seed)
        summary["paired_vs_majority"] = paired_accuracy_gain(test, prob, majority, classes, reps, seed)
        test_results[name] = summary
        result, decisions = abstention_report(test, prob, scaled, geom, classes,
                                               valid_frames(test, quality), abstain, config)
        decisions.to_csv(args.out / f"abstention_{name}.csv", float_format="%.17g")
        reliability[name] = {
            **result, "raw": probability_metrics(test, prob, classes), "scaled": probability_metrics(test, scaled, classes)
        }
        eps, audit = paired_contacts(test, prob, classes, quality, quality_models, "test", seed, temp, geom)
        replay = {}
        for split, pairs, manifest in (("val", val_pairs, val_audit), ("test", eps, audit)):
            metrics, ledger = evaluate_routes(pairs, policy)
            pairs.to_csv(args.out / f"pairs_{name}_{split}.csv", index=False, float_format="%.17g")
            ledger.to_csv(args.out / f"routing_{name}_{split}.csv", index=False)
            replay[split] = {"audit": manifest, "metrics": metrics,
                             "outcome_ranking": outcome_discrimination(pairs, config["utility_contexts"])}
        playback[name] = replay
    cpu = read_table(args.baseline / "predictions_selected_calibrated_test.csv").set_index("sequence_id")
    inc = test_prob["incumbent"]
    diagnostics, diagnostic_rows = analysis(test, cpu, inc, geometry(test, vectors, prototypes,
                                                                    classes[inc.argmax(axis=1)]),
                                            None, rest, classes)
    diagnostics["train_catalogs_by_class"] = train.groupby("label").material_id.nunique().to_dict()
    diagnostics["space"] = {name: representation_summary(subset, vectors)
                            for name, subset in (("train", train), ("val", val), ("test", test))}
    diagnostics["split_distance"] = {}
    for name, subset, prob in (("train", train, None), ("val", val, val_prob["incumbent"]), ("test", test, inc)):
        predicted = subset.label.to_numpy() if prob is None else classes[prob.argmax(axis=1)]
        g = geometry(subset, vectors, prototypes, predicted)
        diagnostics["split_distance"][name] = {
            "median_nearest_catalog_distance": float(g.catalog_distance.median()),
            "nearest_catalog_class_accuracy": float((g.nearest_train_class == subset.label).mean()),
        }
    diagnostic_rows.to_csv(args.out / "catalog_errors.csv", float_format="%.17g")
    save_predictions(args.out / "probabilities_test.csv", test, {**test_prob, "majority": majority}, classes)
    dump(args.out / "metrics.json", {
        "classes": classes.tolist(), "validation": validation, "sensitivity_validation": alternate_metrics,
        "test": test_results, "reliability": reliability, "replay": playback, "diagnostics": diagnostics,
        "seconds": perf_counter() - started,
    })
    print(f"Saved {args.out / 'metrics.json'}", flush=True)


def valid_frames(rows, quality):
    return np.array([quality[sid][-1] < rows.at[sid, "n_frames"] for sid in rows.index])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name, default in {
        "config": "configs/final_research.json", "baseline": "reports/finalist",
        "previous": "reports/sprint-sparsh", "cache": "reports/finalist_verified_features.joblib",
        "embeddings": "data/rct/sprint-sparsh/features.joblib",
        "alternate": "data/rct/sprint-sparsh/final-research-shallow.joblib",
        "rest": "data/rct/sprint-rest.joblib",
    }.items():
        parser.add_argument(f"--{name}", type=Path, default=Path(default))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with threadpool_limits(limits=2):
        run(args)


if __name__ == "__main__":
    main()
