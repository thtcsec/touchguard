from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter

SEVERITIES = ("mild", "medium", "severe")
CORRUPTION_TYPES = ("black", "blur", "darken")


def apply_corruption(
    image: Image.Image,
    kind: str,
    severity: str,
    blur_radius: dict[str, float],
    darken_factor: dict[str, float],
) -> Image.Image:
    rgb = image.convert("RGB")
    if kind == "black":
        return Image.new("RGB", rgb.size, (0, 0, 0))
    if kind == "blur":
        radius = float(blur_radius[severity])
        return rgb.filter(ImageFilter.GaussianBlur(radius=radius))
    if kind == "darken":
        factor = float(darken_factor[severity])
        return ImageEnhance.Brightness(rgb).enhance(factor)
    raise ValueError(f"Unknown corruption kind: {kind}")


def corruption_relpath(source_rel: str, kind: str, severity: str) -> str:
    src = Path(source_rel)
    return str(Path("corruptions") / kind / severity / src)


def write_corrupted_copy(
    source_path: Path,
    dest_path: Path,
    kind: str,
    severity: str,
    blur_radius: dict[str, float],
    darken_factor: dict[str, float],
) -> None:
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(source_path) as im:
        out = apply_corruption(im, kind, severity, blur_radius, darken_factor)
        out.save(dest_path)
