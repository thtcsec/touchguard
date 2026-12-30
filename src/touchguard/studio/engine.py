"""Portable inference for one recorded DIGIT contact. No pickle or external service."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import numpy as np
from PIL import Image

from ..features import laplacian_var

HERE = Path(__file__).parent
MODEL_HASH = "f36aec960caff5a236c145f1e4291c404b9d1ad4cbbf9e110fad93b1ca0a33e0"
MAX_FRAMES = 48
MAX_BYTES = 32 * 1024**2
MAX_PIXELS = 2048 * 2048


class Invalid(ValueError):
    """A user-correctable request problem."""


def load_model():
    buf = (HERE / "category.json").read_bytes()
    if sha256(buf).hexdigest() != MODEL_HASH:
        raise RuntimeError("TouchGuard model checksum mismatch. Restore the release files.")
    return json.loads(buf)


SPEC = load_model()
CLASSES = SPEC["classes"]
MEAN, SCALE = (np.array(SPEC[k]) for k in ("mean", "scale"))
W, B = (np.array(SPEC[k], dtype=np.float32) for k in ("coef", "bias"))


def frame(raw):
    try:
        with Image.open(BytesIO(raw), formats=["PNG", "JPEG"]) as image:
            w, h = image.size
            if min(w, h) < 24 or w*h > MAX_PIXELS or max(w,h) > 4096:
                raise Invalid("Use frames at least 24 × 24, at most 4 MP and 4096 px per side.")
            if getattr(image, "n_frames", 1) != 1:
                raise Invalid("Export individual frames from animated images first.")
            rgb = image.convert("RGB")
    except Invalid:
        raise
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        raise Invalid("Unreadable frame. Use a valid PNG or JPEG.") from exc
    gray = np.asarray(rgb).mean(axis=2)
    mean, std, lap = float(gray.mean()), float(gray.std()), laplacian_var(gray)
    q = SPEC["quality"]
    issue = None
    if mean < q["min_pixel_mean"] or std < q["min_pixel_std"]:
        issue = "constant_or_black"
    elif lap < q["min_laplacian_var"]:
        issue = "blurred"
    pixels = np.asarray(rgb.convert("L").resize((24, 24), Image.Resampling.BILINEAR),
                        dtype=np.float32).ravel() / 255.0
    hist = np.histogram(pixels, bins=16, range=(0.,1.), density=True)[0]
    x = np.concatenate([pixels, hist.astype(np.float32)])
    x -= MEAN
    x /= SCALE
    logits = W @ x + B
    p = np.exp(logits-logits.max())
    p /= p.sum()
    return dict(sha256=sha256(raw).hexdigest(), width=w, height=h, mean=mean, std=std,
                sharpness=lap, issue=issue, candidate=CLASSES[p.argmax()], score=float(p.max())), p


def analyze(frames):
    if not 1 <= len(frames) <= MAX_FRAMES:
        raise Invalid(f"Provide 1–{MAX_FRAMES} ordered frames of one contact.")
    if sum(map(len, frames)) > MAX_BYTES:
        raise Invalid("Use at most 32 MiB of images per contact.")
    details, scores = [], []
    for i, raw in enumerate(frames):
        info, p = frame(raw)
        if details and (info["width"], info["height"]) != (details[0]["width"], details[0]["height"]):
            raise Invalid("Frame sizes differ. Submit a single sensor sequence.")
        details.append(dict(index=i+1, **info))
        scores.append(p)
    probs = np.mean(np.array(scores, dtype=float), axis=0)
    top, runner = np.argsort(-probs, kind="stable")[:2]
    score = float(probs[top])
    failed = sum(d["issue"] is not None for d in details)
    if failed:
        action, reason = "REACQUIRE", "One or more frames failed quality checks. Record a clean contact."
    elif score < SPEC["threshold"]:
        action, reason = "ABSTAIN", "Score below the frozen threshold. Withhold the label."
    else:
        action, reason = "PREDICT", "Quality checks passed and the score met the threshold."
    return dict(model=SPEC["id"], model_sha256=MODEL_HASH, threshold=SPEC["threshold"],
                action=action, reason=reason, prediction=CLASSES[top] if action=="PREDICT" else None,
                candidate=CLASSES[top], score=score, gap=float(score-probs[runner]),
                scores=dict(zip(CLASSES, probs.tolist())), failed=failed, count=len(frames),
                unique=len({d["sha256"] for d in details}), frames=details,
                note="A class score is not a probability of correctness. For DIGIT contact images only.")
