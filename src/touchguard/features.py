from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image


def load_rgb(path: Path) -> np.ndarray:
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB"), dtype=np.uint8)


def laplacian_var(gray: np.ndarray) -> float:
    """3x3 Laplacian variance; used as a blur/structure statistic."""
    x = gray.astype(np.float64)
    if x.shape[0] < 3 or x.shape[1] < 3:
        return 0.0
    kernel_center = -4.0 * x[1:-1, 1:-1]
    neigh = x[:-2, 1:-1] + x[2:, 1:-1] + x[1:-1, :-2] + x[1:-1, 2:]
    lap = kernel_center + neigh
    return float(lap.var())


def image_stats(path: Path) -> dict[str, float | str | None]:
    try:
        rgb = load_rgb(path)
    except (OSError, ValueError) as exc:
        return {
            "readable": 0.0,
            "error": str(exc),
            "pixel_mean": None,
            "pixel_std": None,
            "laplacian_var": None,
        }
    gray = rgb.mean(axis=2)
    return {
        "readable": 1.0,
        "error": None,
        "pixel_mean": float(gray.mean()),
        "pixel_std": float(gray.std()),
        "laplacian_var": laplacian_var(gray),
    }


def extract_vector(path: Path, image_size: int) -> np.ndarray:
    rgb = load_rgb(path)
    resample = Image.Resampling.BILINEAR if hasattr(Image, "Resampling") else Image.BILINEAR
    im = Image.fromarray(rgb).convert("L").resize((image_size, image_size), resample)
    pixels = np.asarray(im, dtype=np.float32).reshape(-1) / 255.0
    hist, _ = np.histogram(pixels, bins=16, range=(0.0, 1.0), density=True)
    hist = hist.astype(np.float32)
    return np.concatenate([pixels, hist], axis=0)
