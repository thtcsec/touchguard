"""Fixed image and force descriptors for an ordered RCT archive contact."""
import hashlib
from io import BytesIO
import re

import numpy as np
from PIL import Image

from .features import laplacian_var, load_rgb
from .gates import quality_fail


FORCE_PATTERN = re.compile(
    r"_z_position-\[([^\]]+)\].*?Raw Force: \[([^\]]+)\]"
)


def force_descriptor(log_path, heights):
    if len(heights) < 2:
        return None, "insufficient_heights"
    if not log_path.is_file():
        return None, "missing_log"
    readings = []
    raw = log_path.read_bytes()
    for z, forces in FORCE_PATTERN.findall(raw.decode("utf-8")):
        values = np.fromstring(forces, sep=",")
        if len(values) == 6 and np.isfinite(values).all() and np.isfinite(float(z)):
            readings.append((float(z), abs(values[2])))
    if not readings:
        return None, "invalid_log"
    z, f = np.asarray(readings).T
    aligned = []
    for height in heights:
        matches = np.flatnonzero(np.abs(z - height) <= 0.01)
        if len(matches) != 1:
            return None, "ambiguous_height" if len(matches) else "unmatched_height"
        aligned.append(f[matches[0]])
    travel = heights[0] - heights
    values = np.asarray(aligned)
    slope = np.polyfit(travel, values, 1)[0] if np.ptp(travel) else 0.0
    return np.array([values.mean(), values.std(), values.max(), values[-1],
                     values[-1] - values[0], slope, travel[-1]]), hashlib.sha256(raw).hexdigest()


def image_descriptors(path, image_size, quality, raw=None):
    rgb = load_rgb(path if raw is None else BytesIO(raw))
    gray = rgb[..., 0].astype(np.float64)
    gray += rgb[..., 1]
    gray += rgb[..., 2]
    gray /= 3.0
    image = Image.fromarray(rgb).convert("L").resize((image_size, image_size), Image.Resampling.BILINEAR)
    pixels = np.asarray(image, dtype=np.float32).ravel()
    normalized = pixels / 255.0
    hist, _ = np.histogram(normalized, bins=16, range=(0, 1), density=True)
    vector = np.concatenate((normalized, hist.astype(np.float32)))
    stats = dict(readable=1.0, pixel_mean=float(gray.mean()), pixel_std=float(gray.std()),
                 laplacian_var=laplacian_var(gray))
    digest = hashlib.sha256(str(rgb.shape).encode() + rgb.tobytes()).hexdigest()
    return vector, pixels, digest, stats, quality_fail(stats, quality)


def sequence_vectors(features, force):
    uniform = features[np.rint(np.linspace(0, len(features) - 1, 5)).astype(int)]
    steps = np.diff(features, axis=0) if len(features) > 1 else np.zeros_like(features)
    vectors = {
        "deepest": features[-1],
        "deep_five": features[-5:].mean(axis=0),
        "uniform_five": uniform.mean(axis=0),
        "mean_std": np.concatenate((features.mean(axis=0), features.std(axis=0))),
        "differences": np.concatenate((features[-1] - features[0], np.abs(steps).mean(axis=0))),
    }
    if force is not None:
        vectors["force_depth"] = force
    return vectors
