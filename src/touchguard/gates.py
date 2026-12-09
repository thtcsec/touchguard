from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from touchguard.config import QualityConfig
from touchguard.metrics import threshold_for_target_coverage


@dataclass
class GateConfig:
    confidence_threshold: float
    target_clean_coverage: float
    achieved_val_coverage: float
    quality: QualityConfig
    fitted_on_split: str


def quality_fail(stats: dict, quality: QualityConfig) -> str | None:
    if not stats.get("readable"):
        return "unreadable"
    mean = stats.get("pixel_mean")
    std = stats.get("pixel_std")
    lap = stats.get("laplacian_var")
    if mean is None or std is None or lap is None:
        return "unreadable"
    if std < quality.min_pixel_std:
        return "constant_or_black"
    if mean < quality.min_pixel_mean:
        return "constant_or_black"
    if lap < quality.min_laplacian_var:
        return "blurred"
    return None


def sequence_quality_fail(frame_reasons: list[str | None]) -> str | None:
    if any(r == "unreadable" for r in frame_reasons):
        return "unreadable"
    if frame_reasons and all(r is not None for r in frame_reasons):
        return frame_reasons[0]
    return None


def calibrate_confidence_threshold(
    val_confidences: list[float],
    target_coverage: float,
) -> tuple[float, float]:
    threshold = threshold_for_target_coverage(val_confidences, target_coverage)
    accepted = sum(1 for c in val_confidences if c >= threshold)
    achieved = accepted / len(val_confidences) if val_confidences else 0.0
    return threshold, achieved


def load_gate_dir(gates_dir: Path) -> tuple[GateConfig, dict]:
    """Load the frozen validation gate. Refuses a gate fitted on test."""
    raw = json.loads((Path(gates_dir) / "gate.json").read_text(encoding="utf-8"))
    if raw.get("fitted_on_split") == "test":
        raise RuntimeError("Gate was fitted on test; refusing inference")
    quality_raw = raw.get("quality") or {}
    gate = GateConfig(
        confidence_threshold=float(raw["confidence_threshold"]),
        target_clean_coverage=float(raw["target_clean_coverage"]),
        achieved_val_coverage=float(raw.get("achieved_val_coverage") or 0.0),
        quality=QualityConfig(**quality_raw),
        fitted_on_split=str(raw.get("fitted_on_split") or "UNKNOWN"),
    )
    return gate, raw
