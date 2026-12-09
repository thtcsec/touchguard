"""Lock, run, and reproduce the exploratory TouchGuard mechanical ablation."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import subprocess
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
import scipy
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from .finalist_data import dump
from .finalist_metrics import bootstrap_counts, confusion, intervals, probability_metrics, scores
from .mechanical_data import development, extract, timed_sample
from .sequence_io import sha256_file
from .upgrade_failure import assert_isolated

REPORT = Path("reports/mechanical-ablation")
FOLDS = Path("reports/competitive-upgrade/failure/fold_manifest.json")
REAL_SAMPLE = Path("reports/competitive-upgrade/real/integration_manifest.json")
KNOTS = np.array([0., .4, 1., 1.4])
GRID = [.005, .05, .5]
METHODS = {"M0": (), "M1": ("metadata",), "M2": ("sparsh",), "M3": ("legacy",),
           "M4": ("response",), "M5": ("sparsh", "legacy"), "M6": ("sparsh", "response"),
           "D0": ("depth",)}
SEED, REPLICATES = 42, 2000


def cohort(owner, out):
    rows, frames, ledger = development(owner)
    contacts, joined, features = extract(owner, rows, frames, ledger, KNOTS, verify_images=False)
    contacts.to_csv(out / "contacts.csv")
    joined.to_csv(out / "force_image_frames.csv", index=False)
    eligible = rows.loc[contacts.index[contacts.status == "eligible"]]
    config = {entry["stage"]: entry for entry in json.loads(FOLDS.read_text())}
    manifest = {}
    assessments = []
    for outer in range(2):
        prefix = f"outer.{outer}"
        inner_folds = []
        train, assess = partitions(eligible, config[f"{prefix}.assessment"])
        assessments.extend(assess.index)
        assessed_inner_ids = []
        for j in range(3):
            a, b = partitions(train, config[f"{prefix}.inner.{j}.assessment"])
            assessed_inner_ids.extend(b.index)
            inner_folds.append(describe_split(a, b))
        if len(assessed_inner_ids) != len(set(assessed_inner_ids)):
            raise ValueError("Repeated inner assessments")
        anchors = sorted(set(train.cluster) - set(train.loc[assessed_inner_ids].cluster))
        if any(train.groupby("label").cluster.nunique()[label] != 1
               for label in train.loc[train.cluster.isin(anchors)].label.unique()):
            raise ValueError("An unassessed inner group is not a singleton class anchor")
        manifest[str(outer)] = dict(**describe_split(train, assess), inner=inner_folds,
                                    inner_anchor_clusters=anchors)
    if len(assessments) != len(eligible) or set(assessments) != set(eligible.index):
        raise ValueError("Outer assessments must partition all eligible contacts")
    dump(out / "folds.json", manifest)
    values = pd.DataFrame.from_dict({sid: np.r_[old, new, depth]
                                     for sid, (old, new, depth) in features.items()}, orient="index")
    values.index.name = "sequence_id"
    values.columns = ["legacy_mean", "legacy_std", "legacy_max", "legacy_end", "legacy_change",
                      "legacy_slope", "legacy_span", "response_0", "response_04", "response_10",
                      "response_14", "slope_early", "slope_late", "slope_overall", "response_integral",
                      "residual_rms", "travel_span", "frame_count"]
    values.to_csv(out / "features.csv", float_format="%.17g")
    return eligible


def partitions(rows, spec):
    train = rows.loc[rows.cluster.isin(spec["fit"])]
    assess = rows.loc[rows.cluster.isin(spec["assess"])]
    assert_isolated(train, assess)
    if assess.empty or len(train) + len(assess) != len(rows):
        raise ValueError("Empty or incomplete fold")
    if set(train.label) != set(rows.label):
        raise ValueError("UNDERPOWERED: class absent in a fitting partition")
    return train, assess


def describe_split(train, assess):
    return dict(fit=sorted(train.cluster.unique()), assess=sorted(assess.cluster.unique()),
                fit_contacts=len(train), assess_contacts=len(assess),
                fit_catalogs=int(train.material_id.nunique()), assess_catalogs=int(assess.material_id.nunique()),
                fit_class_groups=train.groupby("label").cluster.nunique().to_dict(),
                assess_class_groups=assess.groupby("label").cluster.nunique().to_dict(),
                unsupported_assessment_classes=sorted(set(train.label) - set(assess.label)))


def fingerprints(owner, out):
    cache = owner / "data/rct/sprint-sparsh/features.joblib"
    lock = json.loads(Path("reports/sprint-sparsh/protocol_lock.json").read_text())
    digest = sha256_file(cache)
    if digest != lock["features"]["frozen_sha256"]:
        raise ValueError("Frozen Sparsh cache fingerprint mismatch")
    files = [REPORT / "protocol.md", REPORT / "owner_confirmation.md", FOLDS, REAL_SAMPLE,
             Path("src/touchguard/mechanical_data.py"), Path("src/touchguard/mechanical_ablation.py"),
             Path("reports/finalist/split_duplicate_aware.csv"), Path("reports/finalist/force_alignment.csv")]
    return {"repository": {p.as_posix(): hashlib.sha256(p.read_text(encoding="utf-8").encode()).hexdigest() for p in files},
            "cohort": {n: sha256_file(out / n) for n in
                       ("contacts.csv", "folds.json", "features.csv", "force_image_frames.csv")},
            "raw_manifest_sha256": sha256_file(owner / "reports/category/manifest.csv"),
            "sparsh_cache_sha256": digest, "sparsh_checkpoint_sha256": lock["features"]["pretrained"]["weights_sha256"],
            "source_archive_verified_md5": "96ea9966d9e203fd8f1acbbf029985f6",
            "controls": METHODS, "regularization_grid": GRID, "seed": SEED, "replicates": REPLICATES}


def transformed(blocks, method, train, assess):
    fit, held, scaling = [], [], []
    assert_isolated(train, assess)
    for name in METHODS[method]:
        x, y = blocks[name].loc[train.index], blocks[name].loc[assess.index]
        scaler = StandardScaler().fit(x)
        multiplier = np.sqrt(384 / x.shape[1]) if method in ("M5", "M6") and name != "sparsh" else 1.
        fit.append(scaler.transform(x) * multiplier)
        held.append(scaler.transform(y) * multiplier)
        scaling.append({"block": name, "mean": scaler.mean_.tolist(), "scale": scaler.scale_.tolist(),
                        "multiplier": float(multiplier), "n_fit": int(scaler.n_samples_seen_)})
    return np.column_stack(fit), np.column_stack(held), scaling


def fit_predict(blocks, method, train, assess, classes, c):
    assert_isolated(train, assess)
    if method == "M0":
        p = train.label.value_counts(normalize=True).reindex(classes, fill_value=0).to_numpy()
        return np.tile(p, (len(assess), 1)), {"class_frequency": p.tolist()}
    x, y, scaling = transformed(blocks, method, train, assess)
    weights = 1 / (train.groupby("material_id").label.transform("size")
                   * train.groupby("label").material_id.transform("nunique"))
    head = LogisticRegression(C=c, max_iter=2000).fit(x, train.label, sample_weight=weights / weights.mean())
    if not np.array_equal(head.classes_, classes) or head.n_iter_.max() >= head.max_iter:
        raise ValueError("Unexpected head classes or failed convergence")
    return head.predict_proba(y), {"C": c, "scaling": scaling, "classes": classes.tolist(),
                                  "coef": head.coef_.tolist(), "intercept": head.intercept_.tolist()}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def evaluate(rows, prob, classes, reliability=False):
    truth, pred = np.searchsorted(classes, rows.label), prob.argmax(axis=1)
    cm = confusion(truth, pred, len(classes))
    overall, precision, recall, support = scores(cm)
    by_catalog = rows.assign(correct=truth == pred).groupby("material_id").correct.agg(["size", "mean"])
    result = {"accuracy": overall[0], "macro_f1": overall[1], "class_balanced_accuracy": overall[2],
              "catalog_equal_accuracy": by_catalog["mean"].mean(), "contacts": len(rows),
              "catalogs": len(by_catalog), "confusion": cm.tolist(),
              "complete_catalog_failures": by_catalog.index[by_catalog["mean"].eq(0)].tolist(),
              "per_category": {label: {"precision": p, "recall": r, "support": int(n)}
                               for label, p, r, n in zip(classes, precision, recall, support)}}
    if reliability:
        result["probability"] = probability_metrics(rows, prob, classes)
        curve = np.asarray(result["probability"]["error_ranking"]["confidence"]["curve"])
        coverage, risk = np.vstack(([0., 0.], curve)).T
        result["selective_risk_at_exact_50"] = np.interp(.5, coverage, coverage * risk) / .5
    return result


def paired(rows, all_prob, classes):
    truth = np.searchsorted(classes, rows.label)
    weights, index = bootstrap_counts(rows.cluster, rows.label, REPLICATES, SEED)
    samples = {}
    for method in ("M2", "M5", "M6"):
        pred = all_prob[method].argmax(axis=1)
        matrices = np.stack([confusion(truth[index == i], pred[index == i], len(classes))
                             for i in range(weights.shape[1])])
        sampled = (weights @ matrices.reshape(len(matrices), -1)).reshape(-1, len(classes), len(classes))
        if not np.all(sampled.sum(axis=2) > 0):
            raise ValueError("Stratified paired bootstrap lost a class")
        samples[method] = scores(sampled)[0][:, 1]
    return {f"M6-{ref}": {"95_interval": intervals(samples["M6"] - samples[ref]),
                         "replicates": len(samples[ref])} for ref in ("M2", "M5")}


def run(owner, out, locked, commit):
    rows = cohort(owner, out)
    actual = fingerprints(owner, out)
    if json.loads(json.dumps(actual)) != locked:
        raise ValueError("Registered protocol or cohort fingerprint changed")
    feature = pd.read_csv(out / "features.csv", index_col="sequence_id", float_precision="round_trip").loc[rows.index]
    all_vectors = joblib.load(owner / "data/rct/sprint-sparsh/features.joblib")["vectors"]
    visual = np.stack([all_vectors[sid] for sid in rows.index])
    del all_vectors
    if visual.shape != (len(rows), 384) or not np.isfinite(visual).all():
        raise ValueError("Unexpected frozen embedding shape or values")
    blocks = {"sparsh": pd.DataFrame(visual, index=rows.index),
              "legacy": feature.iloc[:, :7], "response": feature.iloc[:, 7:16],
              "depth": feature.iloc[:, 16:18]}
    sensor = pd.Categorical(rows.sensor_id.astype(int), categories=range(1, 4))
    position = pd.Categorical(rows.position_id.astype(int), categories=range(1, 19))
    if np.any(sensor.codes < 0) or np.any(position.codes < 0):
        raise ValueError("Unknown acquisition categories")
    blocks["metadata"] = pd.DataFrame(np.column_stack((pd.get_dummies(sensor), pd.get_dummies(position),
                                                        blocks["depth"])), index=rows.index)
    classes = np.sort(rows.label.unique())
    if len(classes) != 7 or rows.groupby("label").cluster.nunique().min() < 2:
        raise ValueError("UNDERPOWERED: insufficient independent class groups")
    folds = json.loads((out / "folds.json").read_text())
    probabilities = {method: pd.DataFrame(index=rows.index, columns=classes, dtype=float) for method in METHODS}
    predictions, joint_predictions, models, diagnostics, detail = [], [], {}, [], {}
    for fold, spec in folds.items():
        train, assess = partitions(rows, spec)
        detail[fold] = {}
        models[fold] = {}
        for method in METHODS:
            tuning = {}
            if method != "M0":
                for c in GRID:
                    inner = []
                    for inner_spec in spec["inner"]:
                        fit, val = partitions(train, inner_spec)
                        prob, _ = fit_predict(blocks, method, fit, val, classes, c)
                        inner.append(pd.DataFrame(prob, index=val.index))
                    inner = pd.concat(inner)
                    truth = np.searchsorted(classes, train.loc[inner.index].label)
                    cm = confusion(truth, inner.to_numpy().argmax(axis=1), len(classes))
                    diagonal = cm.diagonal()
                    support = cm.sum(axis=1)
                    denominator = support + cm.sum(axis=0)
                    tuning[c] = float(np.mean((2 * diagonal / np.maximum(denominator, 1))[support > 0]))
            c = max(tuning, key=tuning.get) if tuning else None
            prob, model = fit_predict(blocks, method, train, assess, classes, c)
            probabilities[method].loc[assess.index] = prob
            detail[fold][method] = dict(**evaluate(assess, prob, classes), chosen_C=c, inner_macro_f1=tuning,
                                        model_sha256=digest(model))
            models[fold][method] = model
            predictions.append(pd.DataFrame(prob, index=assess.index, columns=classes).assign(
                method=method, fold=fold, label=assess.label, predicted=classes[prob.argmax(axis=1)]))
            if method == "M2":
                fixed, _ = fit_predict(blocks, method, train, assess, classes, .05)
                detail[fold]["M2_fixed_C_0.05"] = evaluate(assess, fixed, classes)
        for sensor_id in sorted(rows.sensor_id.unique()):
            fit = train.loc[train.sensor_id != sensor_id]
            val = assess.loc[assess.sensor_id == sensor_id]
            info = {"fold": fold, "sensor": str(sensor_id), **describe_split(fit, val)}
            if val.empty or set(fit.label) != set(classes):
                diagnostics.append(dict(**info, status="unsupported", absent_fitting_classes=sorted(
                    set(classes) - set(fit.label))))
                continue
            for method in ("M2", "M6"):
                prob, model = fit_predict(blocks, method, fit, val, classes, .05)
                diagnostics.append(dict(**info, status="scored", method=method, model_sha256=digest(model),
                                        metrics=evaluate(val, prob, classes)))
                models[fold][f"joint_sensor_{sensor_id}_{method}"] = model
                joint_predictions.append(pd.DataFrame(prob, index=val.index, columns=classes).assign(
                    method=method, fold=fold, sensor=sensor_id, label=val.label, predicted=classes[prob.argmax(axis=1)]))
    probabilities = {key: value.to_numpy() for key, value in probabilities.items()}
    if any(not np.isfinite(p).all() or not np.allclose(p.sum(axis=1), 1) for p in probabilities.values()):
        raise ValueError("Incomplete or invalid outer predictions")
    summary = {m: evaluate(rows, p, classes, reliability=True) for m, p in probabilities.items()}
    per_sensor = {str(sensor): {m: evaluate(rows.loc[mask], p[mask], classes)
                               for m, p in probabilities.items()} for sensor in rows.sensor_id.unique()
                  for mask in [rows.sensor_id.eq(sensor).to_numpy()]}
    differences = paired(rows, probabilities, classes)
    for ref in ("M2", "M5"):
        differences[f"M6-{ref}"]["delta"] = summary["M6"]["macro_f1"] - summary[ref]["macro_f1"]
    delta = differences["M6-M2"]["delta"]
    lower = differences["M6-M2"]["95_interval"][0]
    gates = {"catalog_gain": summary["M6"]["catalog_equal_accuracy"] > summary["M2"]["catalog_equal_accuracy"],
             "both_folds_positive": all(d["M6"]["macro_f1"] > d["M2"]["macro_f1"] for d in detail.values()),
             "metadata_and_depth_below_fusion": all(summary[m]["macro_f1"] < summary["M6"]["macro_f1"]
                                                     for m in ("M1", "D0")),
             "two_positive_sensors": sum(d["M6"]["macro_f1"] > d["M2"]["macro_f1"]
                                         for d in per_sensor.values()) >= 2}
    gates = {name: bool(passed) for name, passed in gates.items()}
    verdict = ("NO_GO" if delta < .03 else "INCONCLUSIVE" if lower <= 0 else
               "GO_PENDING_REPRODUCTION" if all(gates.values()) else "NO_GO")
    pd.concat(predictions).to_csv(out / "predictions.csv", float_format="%.17g")
    if joint_predictions:
        pd.concat(joint_predictions).to_csv(out / "joint_sensor_predictions.csv", float_format="%.17g")
    dump(out / "models.json", models)
    dump(out / "metrics.json", {"id": "rct-mechanical-response-v1", "code_commit": commit,
         "protocol_lock_sha256": sha256_file(REPORT / "protocol_lock.json"), "verdict": verdict, "gates": gates,
         "classes": classes.tolist(), "comparisons": differences, "methods": summary, "folds": detail,
         "sensors": per_sensor, "joint_sensor_holdout": diagnostics})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["sample", "freeze", "evaluate"])
    parser.add_argument("--owner", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    started = perf_counter()
    if args.stage == "sample":
        pairs = json.loads(REAL_SAMPLE.read_text())["pairs"]
        result = timed_sample(args.owner, *development(args.owner), KNOTS, sum(pairs, []))
        dump(args.out / "timed_integration.json", result)
        print(result)
        return
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    with threadpool_limits(limits=2):
        if args.stage == "freeze":
            cohort(args.owner, args.out)
            dump(args.out / "protocol_lock.json", fingerprints(args.owner, args.out))
        else:
            locked = json.loads((REPORT / "protocol_lock.json").read_text(encoding="utf-8-sig"))
            run(args.owner, args.out, locked, commit)
    dump(args.out / "execution.json", {"stage": args.stage, "wall_seconds": perf_counter() - started,
         "code_commit": commit, "python": platform.python_version(), "platform": platform.platform(),
         "numpy": np.__version__, "pandas": pd.__version__, "sklearn": sklearn.__version__,
         "scipy": scipy.__version__, "joblib": joblib.__version__, "cpu_threads": 2})
    print(f"{args.stage} completed in {perf_counter() - started:.2f}s")


if __name__ == "__main__":
    main()
