from pathlib import Path

from PIL import Image

from touchguard.config import QualityConfig
from touchguard.features import image_stats
from touchguard.gates import quality_fail


def test_black_image_fails_quality(tmp_path: Path):
    path = tmp_path / "black.png"
    Image.new("RGB", (32, 32), (0, 0, 0)).save(path)
    reason = quality_fail(image_stats(path), QualityConfig())
    assert reason == "constant_or_black"


def test_missing_file_fails_quality(tmp_path: Path):
    reason = quality_fail(image_stats(tmp_path / "nope.png"), QualityConfig())
    assert reason == "unreadable"
