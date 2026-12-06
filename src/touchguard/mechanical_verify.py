"""Compare two locked runs and independently replay saved mechanical fusion logits."""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy.special import softmax
from sklearn.metrics import f1_score

from .finalist_data import dump
from .mechanical_ablation import digest
from .sequence_io import sha256_file


def verify(first, repeat, owner):
    files = ("contacts.csv", "features.csv", "folds.json", "force_image_frames.csv", "predictions.csv",
             "joint_sensor_predictions.csv", "models.json", "metrics.json")
    hashes = {name: sha256_file(first / name) for name in files}
    if any(sha256_file(repeat / name) != expected for name, expected in hashes.items()):
        raise ValueError("Independent runs differ")
    metrics = json.loads((first / "metrics.json").read_text())
    classes = metrics["classes"]
    manifest = json.loads((first / "folds.json").read_text())
    models = json.loads((first / "models.json").read_text())
    rows = pd.read_csv(first / "contacts.csv", dtype={"cluster": str}, index_col="sequence_id")
    rows = rows.loc[rows.status == "eligible"]
    raw = pd.read_csv(first / "features.csv", index_col="sequence_id", float_precision="round_trip")
    saved = pd.read_csv(first / "predictions.csv", dtype={"fold": str}, float_precision="round_trip")
    cache = owner / "data/rct/sprint-sparsh/features.joblib"
    lock = json.loads(Path("reports/mechanical-ablation/protocol_lock.json").read_text())
    if sha256_file(cache) != lock["sparsh_cache_sha256"]:
        raise ValueError("Cannot replay against a different embedding cache")
    payload = joblib.load(cache)["vectors"]
    visual = pd.DataFrame(np.stack([payload[sid] for sid in rows.index]), index=rows.index)
    blocks = {"sparsh": visual, "response": raw.iloc[:, 7:16]}
    max_error = 0.
    replayed = 0
    for fold, spec in manifest.items():
        for name, model in models[fold].items():
            if name in metrics["folds"][fold]:
                assert digest(model) == metrics["folds"][fold][name]["model_sha256"]
        model = models[fold]["M6"]
        test = saved.loc[saved["method"].eq("M6") & saved["fold"].eq(fold)].set_index("sequence_id")
        train = rows.loc[rows.cluster.isin(spec["fit"])]
        assert set(test.index) == set(rows.index[rows.cluster.isin(spec["assess"])])
        assert not set(test.index) & set(train.index)
        blocks_transformed = []
        for scaler in model["scaling"]:
            source = blocks[scaler["block"]]
            x = source.loc[train.index].to_numpy(dtype=np.float64)
            y = source.loc[test.index].to_numpy(dtype=np.float64, copy=True)
            assert scaler["n_fit"] == len(train)
            np.testing.assert_allclose(scaler["mean"], x.mean(axis=0), rtol=1e-10, atol=1e-12)
            y -= scaler["mean"]
            y /= scaler["scale"]
            blocks_transformed.append(y * scaler["multiplier"])
        logits = np.column_stack(blocks_transformed) @ np.asarray(model["coef"]).T + model["intercept"]
        prob = softmax(logits, axis=1)
        expected = test[classes].to_numpy()
        max_error = max(max_error, float(np.max(np.abs(prob - expected))))
        # The independent float64 replay can differ from float32 Sparsh scaling.
        np.testing.assert_allclose(prob, expected, atol=5e-7, rtol=0)
        assert np.array_equal(np.asarray(classes)[prob.argmax(axis=1)], test.predicted)
        replayed += len(prob)
    assert replayed == len(rows)
    for method, subset in saved.groupby("method"):
        assert len(subset) == len(rows) and set(subset.sequence_id) == set(rows.index)
        assert subset.label.tolist() == rows.loc[subset.sequence_id].label.tolist()
        np.testing.assert_allclose(f1_score(subset.label, subset.predicted, labels=classes, average="macro"),
                                   metrics["methods"][method]["macro_f1"], atol=1e-15)
    return {"verdict": metrics["verdict"], "byte_identical": hashes,
            "fusion_inference_contacts": replayed, "fusion_inference_max_abs_discrepancy": max_error,
            "macro_f1_recomputed_methods": sorted(saved.method.unique()),
            "code_commit": metrics["code_commit"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("first", "repeat", "owner", "output"):
        parser.add_argument(f"--{arg}", type=Path, required=True)
    args = parser.parse_args()
    result = verify(args.first, args.repeat, args.owner)
    dump(args.output, result)
    print(json.dumps(result, indent=2))
