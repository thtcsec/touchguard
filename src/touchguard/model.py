from __future__ import annotations

import json
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from touchguard.config import ExperimentConfig, QualityConfig
from touchguard.features import extract_vector, image_stats
from touchguard.gates import GateConfig, calibrate_confidence_threshold, quality_fail, sequence_quality_fail
from touchguard.splits import assert_fit_split


def build_pipeline(cfg: ExperimentConfig) -> Pipeline:
    clf = LogisticRegression(
        C=cfg.model.C,
        max_iter=cfg.model.max_iter,
        class_weight="balanced",
        solver="lbfgs",
    )
    return Pipeline(
        [
            ("scaler", StandardScaler()),
            ("clf", clf),
        ]
    )


def _xy(df: pd.DataFrame, root: Path, image_size: int) -> tuple[np.ndarray, np.ndarray, list[str]]:
    X = []
    y = []
    paths = []
    for row in df.itertuples(index=False):
        path = root / row.relative_image_path
        X.append(extract_vector(path, image_size))
        y.append(row.label)
        paths.append(row.relative_image_path)
    return np.stack(X, axis=0), np.asarray(y), paths


def train_baseline(
    train_df: pd.DataFrame,
    root: Path,
    cfg: ExperimentConfig,
    out_dir: Path,
) -> dict[str, Any]:
    assert_fit_split(train_df, "train")
    pipe = build_pipeline(cfg)
    t_feat = time.perf_counter()
    X, y, _ = _xy(train_df, root, cfg.image_size)
    feature_seconds = float(time.perf_counter() - t_feat)
    t0 = time.perf_counter()
    pipe.fit(X, y)
    fit_seconds = float(time.perf_counter() - t0)
    out_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipe, out_dir / "model.joblib")
    classes = [str(c) for c in pipe.named_steps["clf"].classes_]
    meta = {
        "n_train_frames": int(len(train_df)),
        "n_train_sequences": int(train_df["sequence_id"].nunique()),
        "feature_seconds": feature_seconds,
        "fit_seconds": fit_seconds,
        "train_seconds": feature_seconds + fit_seconds,
        "classes": classes,
        "image_size": cfg.image_size,
        "features": "24x24_grayscale_pixels_plus_16bin_histogram" if cfg.image_size == 24 else f"{cfg.image_size}x{cfg.image_size}_gray_plus_hist",
        "model": "StandardScaler + LogisticRegression",
        "seed": cfg.seed,
        "forbidden_predictive_fields": [
            "material_id",
            "relative_image_path",
            "sequence_id",
            "category_filename",
            "label_shortcuts",
        ],
    }
    (out_dir / "train_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def load_model(model_dir: Path) -> Pipeline:
    return joblib.load(model_dir / "model.joblib")


def predict_frames(
    df: pd.DataFrame,
    root: Path,
    pipe: Pipeline,
    image_size: int,
    quality: QualityConfig,
) -> pd.DataFrame:
    rows = []
    classes = [str(c) for c in pipe.named_steps["clf"].classes_]
    for rec0 in df.to_dict(orient="records"):
        path = root / rec0["relative_image_path"]
        stats = image_stats(path)
        q_reason = quality_fail(stats, quality)
        pred = None
        conf = None
        proba = None
        if stats.get("readable"):
            try:
                vec = extract_vector(path, image_size).reshape(1, -1)
                proba_vec = pipe.predict_proba(vec)[0]
                pred = classes[int(np.argmax(proba_vec))]
                conf = float(np.max(proba_vec))
                proba = {c: float(p) for c, p in zip(classes, proba_vec)}
            except (OSError, ValueError):
                q_reason = q_reason or "unreadable"
        rec = dict(rec0)
        rec.update(
            {
                "pred": pred,
                "confidence": conf,
                "quality_fail": q_reason,
                "pixel_mean": stats.get("pixel_mean"),
                "pixel_std": stats.get("pixel_std"),
                "laplacian_var": stats.get("laplacian_var"),
                "proba_json": json.dumps(proba) if proba is not None else None,
            }
        )
        rows.append(rec)
    return pd.DataFrame(rows)


def aggregate_sequences(frame_df: pd.DataFrame, classes: list[str]) -> pd.DataFrame:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for rec in frame_df.to_dict(orient="records"):
        grouped[rec["sequence_id"]].append(rec)
    rows = []
    for seq_id, frames in grouped.items():
        frames = sorted(frames, key=lambda r: int(r["frame_index"]))
        head = frames[0]
        proba_mats = []
        q_reasons = []
        for fr in frames:
            q_reasons.append(fr.get("quality_fail"))
            if fr.get("proba_json"):
                p = json.loads(fr["proba_json"])
                proba_mats.append([p.get(c, 0.0) for c in classes])
        if proba_mats:
            mean_p = np.mean(np.asarray(proba_mats), axis=0)
            pred = classes[int(np.argmax(mean_p))]
            conf = float(np.max(mean_p))
        else:
            pred = None
            conf = 0.0
        rows.append(
            {
                "sequence_id": seq_id,
                "label": head["label"],
                "material_id": head["material_id"],
                "sensor_id": head["sensor_id"],
                "position_id": head["position_id"],
                "category": head.get("category"),
                "split": head.get("split"),
                "n_frames": len(frames),
                "pred": pred,
                "confidence": conf,
                "quality_fail": sequence_quality_fail(q_reasons),
                "corruption_type": head.get("corruption_type", "clean"),
                "corruption_severity": head.get("corruption_severity", "none"),
            }
        )
    return pd.DataFrame(rows)


def apply_gates(seq_df: pd.DataFrame, gate: GateConfig) -> pd.DataFrame:
    out = seq_df.copy()
    conf = out["confidence"].fillna(0.0).astype(float)
    out["accept_A"] = out["pred"].notna()
    out["accept_B"] = out["pred"].notna() & (conf >= gate.confidence_threshold)
    out["accept_C"] = out["accept_B"] & out["quality_fail"].isna()
    out["recommend_A"] = np.where(out["accept_A"], "predict", "reacquire")
    out["recommend_B"] = np.where(out["accept_B"], "predict", "reacquire")
    out["recommend_C"] = np.where(out["accept_C"], "predict", "reacquire")
    return out


def calibrate_from_val(val_seq: pd.DataFrame, cfg: ExperimentConfig) -> GateConfig:
    assert_fit_split(val_seq, "val")
    conf = val_seq.loc[val_seq["pred"].notna(), "confidence"].astype(float).tolist()
    threshold, achieved = calibrate_confidence_threshold(conf, cfg.target_clean_coverage)
    return GateConfig(
        confidence_threshold=threshold,
        target_clean_coverage=cfg.target_clean_coverage,
        achieved_val_coverage=achieved,
        quality=cfg.quality,
        fitted_on_split="val",
    )
