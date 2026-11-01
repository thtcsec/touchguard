from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class QualityConfig:
    min_pixel_std: float = 1.0
    min_pixel_mean: float = 5.0
    min_laplacian_var: float = 0.5


@dataclass
class CorruptionConfig:
    blur: dict[str, float] = field(
        default_factory=lambda: {"mild": 1.5, "medium": 4.0, "severe": 10.0}
    )
    darken: dict[str, float] = field(
        default_factory=lambda: {"mild": 0.55, "medium": 0.28, "severe": 0.10}
    )


@dataclass
class SplitConfig:
    train_fraction: float = 0.60
    val_fraction: float = 0.20
    test_fraction: float = 0.20


@dataclass
class ModelConfig:
    C: float = 1.0
    max_iter: int = 2000


@dataclass
class ExperimentConfig:
    seed: int = 42
    image_size: int = 24
    target_clean_coverage: float = 0.90
    min_frames_per_sequence: int = 4
    exclude_rest_frames: bool = True
    quality: QualityConfig = field(default_factory=QualityConfig)
    corruptions: CorruptionConfig = field(default_factory=CorruptionConfig)
    splits: SplitConfig = field(default_factory=SplitConfig)
    model: ModelConfig = field(default_factory=ModelConfig)


def load_config(path: Path | None) -> ExperimentConfig:
    if path is None:
        return ExperimentConfig()
    raw: dict[str, Any] = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    quality = QualityConfig(**raw.get("quality", {}))
    corruptions = CorruptionConfig(**raw.get("corruptions", {}))
    splits = SplitConfig(**raw.get("splits", {}))
    model = ModelConfig(**raw.get("model", {}))
    top = {k: v for k, v in raw.items() if k not in {"quality", "corruptions", "splits", "model"}}
    return ExperimentConfig(
        quality=quality,
        corruptions=corruptions,
        splits=splits,
        model=model,
        **top,
    )
