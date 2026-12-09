from __future__ import annotations

import json
import os
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")

import numpy as np
import pytest
from PIL import Image


def _write_png(path: Path, color: tuple[int, int, int], noise: int = 12, seed: int = 0) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    arr = np.zeros((48, 48, 3), dtype=np.uint8)
    arr[:, :] = np.array(color, dtype=np.uint8)
    if noise:
        arr = np.clip(arr.astype(np.int16) + rng.integers(-noise, noise + 1, size=arr.shape), 0, 255).astype(np.uint8)
    Image.fromarray(arr, mode="RGB").save(path)


@pytest.fixture
def synthetic_rct(tmp_path: Path) -> Path:
    """Visibly synthetic RCT-shaped tree. Not real tactile data."""
    root = tmp_path / "synthetic_rct"
    colors = {
        ("1", "1"): (220, 40, 40),
        ("1", "2"): (200, 60, 60),
        ("2", "1"): (40, 40, 220),
        ("2", "2"): (60, 60, 200),
        ("3", "1"): (40, 200, 40),
        ("3", "2"): (60, 180, 60),
    }
    for mat, cat_seed in (("000111", 1), ("000222", 2)):
        mat_dir = root / f"material_{mat}"
        for pos in ("1", "2", "3"):
            for sens in ("1", "2"):
                color = colors[(pos, sens)]
                for i in range(6):
                    _write_png(
                        mat_dir / "tactile_data" / f"position_{pos}" / f"sensor_{sens}" / f"frame_{i:02d}.png",
                        color,
                        noise=15 + i,
                        seed=int(mat) + int(pos) * 10 + int(sens) * 100 + i,
                    )
    catalog = [
        {"id": "000111", "id_short": "111", "top_category": "SynthMetal", "name_en": "SYNTHETIC fixture A"},
        {"id": "000222", "id_short": "222", "top_category": "SynthPaper", "name_en": "SYNTHETIC fixture B"},
    ]
    (root / "material_categories.json").write_text(json.dumps(catalog), encoding="utf-8")
    (root / "SYNTHETIC.txt").write_text("These images are synthetic fixtures, not RCT frames.\n", encoding="utf-8")
    return root
