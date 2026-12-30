"""Optional local model pack. Only immutable numeric arrays and pinned weights are loaded."""

import json
import os
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

import numpy as np

from .engine import CLASSES, Invalid

DEVICE = os.getenv("TG_DEVICE", "cpu")
NAMES = {
    "hard": "Sparsh · hard examples",
    "metric": "Sparsh · learned metric",
    "balanced": "Sparsh · class balanced",
    "sparsh": "Sparsh · RBF",
    "hand": "Texture + RGB + deformation",
    "ensemble": "Four-model ensemble",
    "deep": "CNN ensemble",
    "resnet18_mean": "ResNet18",
    "efficientnet_b0_mean": "EfficientNet-B0",
    "resnet18_attention": "ResNet18 · confidence attention",
    "efficientnet_b0_attention": "EfficientNet · confidence attention",
}
PACK = Path(os.environ["TG_MODELS"]) if os.getenv("TG_MODELS") else None
BUNDLED = Path(__file__).resolve().parents[3] / "models"
if PACK is None and (BUNDLED / "pack.json").is_file():
    PACK = BUNDLED
ONNX = PACK is not None and (PACK == BUNDLED or (PACK / "sparsh.onnx").exists())
SOURCE = Path(os.environ["TG_SPARSH"]) if os.getenv("TG_SPARSH") else None


@lru_cache(None)
def manifest():
    if not PACK:
        return {}
    records = json.loads((PACK / "pack.json").read_text())
    if (
        ONNX
        and records["bundle"]
        != "5ac9c3c593c673cad35106b2431a9fffefa423cf016999444a77cb05b6aa75d8"
    ):
        raise RuntimeError("Unexpected Studio 2.1 model bundle")
    digest = sha256(
        json.dumps([records["hashes"], records["metrics"]], sort_keys=True).encode()
    ).hexdigest()
    if digest != records["bundle"]:
        raise RuntimeError("Model metadata mismatch")
    for name, digest in records["hashes"].items():
        if Path(name).name != name or name in (".", ".."):
            raise RuntimeError("Invalid model entry")
        if sha256((PACK / name).read_bytes()).hexdigest() != digest:
            raise RuntimeError("Model pack mismatch: " + name)
    return records


def extend(reg):
    if not PACK:
        return reg
    reg["models"][0]["state"] = "CPU baseline"
    metrics = manifest()["metrics"]
    report = Path(__file__).resolve().parents[3] / "reports/v2.1/live.json"
    live = json.loads(report.read_text()) if report.exists() else {}
    cpu_path = report.with_name("cpu.json")
    cpu = json.loads(cpu_path.read_text()) if cpu_path.exists() else {}
    for k, title in NAMES.items():
        if (
            k in ("hard", "metric", "balanced", "sparsh", "ensemble")
            and SOURCE is None
            and not ONNX
        ):
            continue
        evaluations = []
        for split, name in [
            ("val", "Validation"),
            ("test", "Category test · batch"),
            ("unseen", "Grouped CV"),
        ]:
            if k in metrics[split]:
                a = metrics[split][k]
                evaluations.append(
                    dict(name=name, unit="Contacts", correct=a["correct"], total=a["n"])
                )
        if k in cpu:
            for label, stats in [
                ("Studio · CPU", cpu[k]),
                ("CPU · accepted", cpu[k]["accepted"]),
            ]:
                evaluations.append(
                    dict(
                        name=label,
                        unit="Contacts",
                        correct=stats["correct"],
                        total=stats["n"],
                    )
                )
        if k in live:
            for title2, record in [
                ("Individual · CUDA", live[k]),
                ("CUDA · accepted", live[k]["accepted"]),
            ]:
                evaluations.append(
                    dict(
                        name=title2,
                        unit="Contacts",
                        correct=record["correct"],
                        total=record["n"],
                    )
                )
        reg["models"].append(
            dict(
                id=k,
                name=title,
                state="Local · selectable",
                summary="Four sampled frames per press. Score threshold fitted on validation.",
                evaluations=evaluations,
                limit="Grouped CV excludes fine-tuned CNNs. Scores are uncalibrated.",
                sha256=manifest()["bundle"],
            )
        )
    if metrics["selected"] in [m["id"] for m in reg["models"]]:
        reg["active"] = metrics["selected"]
    return reg


@lru_cache(None)
def policy(name):
    import pandas as pd

    from ..policy21 import prepare

    with np.load(PACK / "pilot.npz") as d:
        meta = pd.DataFrame(
            {k: d[k] for k in ("label", "material_id", "component_id", "sensor_id")}
        )
        return prepare(meta.assign(split="val"), d[name])


@lru_cache(None)
def session(name):
    import onnxruntime as ort

    manifest()
    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    options.inter_op_num_threads = 1
    return ort.InferenceSession(
        str(PACK / (name + ".onnx")), options, providers=["CPUExecutionProvider"]
    )


def sparsh_vector(images):
    from ..vision21 import embed

    if not ONNX:
        return embed(SOURCE, images[None], DEVICE)[0]
    from ..sprint_sparsh import sparsh_image

    imgs = images.astype(np.int16)
    data = np.stack(
        [
            np.concatenate([sparsh_image(imgs[i], imgs[0]) for i in (j, j - 1)])
            for j in (2, 3)
        ]
    )
    return session("sparsh").run(None, {"frames": data})[0].mean(0)


def classify(name, images):

    from ..bench21 import pool
    from ..vision21 import describe, network

    if name in ("deep", "ensemble"):
        members = ["resnet18_mean", "efficientnet_b0_mean"]
        if name == "ensemble":
            members += ["sparsh", "hand"]
        return np.mean([classify(m, images) for m in members], axis=0)
    if name.startswith(("resnet", "efficientnet")):
        net, method = name.rsplit("_", 1)
        if ONNX:
            x = images.transpose(0, 3, 1, 2).astype(np.float32) / 255
            x = (
                x - np.array([0.485, 0.456, 0.406], np.float32)[:, None, None]
            ) / np.array([0.229, 0.224, 0.225], np.float32)[:, None, None]
            return pool(session(net).run(None, {"frames": x})[0][None], method)[0]
        import torch

        with torch.inference_mode():
            x = torch.tensor(images).permute(0, 3, 1, 2) / 255
            x = (x - torch.tensor([0.485, 0.456, 0.406])[:, None, None]) / torch.tensor(
                [0.229, 0.224, 0.225]
            )[:, None, None]
            return pool(
                network(PACK, net, DEVICE)(x.to(DEVICE)).cpu().numpy()[None], method
            )[0]
    if name == "hand":
        f = describe(images)
        x = np.concatenate([f[k] for k in ("texture", "rgb", "delta")])
    else:
        x = sparsh_vector(images)
    return kernel_head(name, x)


@lru_cache(None)
def head_data(name):
    with np.load(PACK / (name + ".npz")) as data:
        return dict(data)


def kernel_head(name, x):
    from scipy.special import softmax

    head = head_data(name)
    z = (x.astype(float) - head["mean"]) / head["std"]
    if "transform" in head:
        z = z @ head["transform"]
    kernel = np.exp(-head["gamma"] * ((head["support"] - z) ** 2).sum(1))
    raw = kernel @ head["coef"] + head["intercept"]
    # Match sklearn multiclass one-vs-one tie breaking.
    votes = np.zeros(7)
    margins = np.zeros(7)
    for score, (i, j) in zip(raw, zip(*np.triu_indices(7, 1))):
        votes[i if score >= 0 else j] += 1
        margins[i] += score
        margins[j] -= score
    return softmax(1.5 * (votes + margins / (3 * (np.abs(margins) + 1))))


def upgrade(r, frames, name):
    from ..vision21 import sample

    if name not in NAMES or not PACK:
        raise Invalid("Unavailable classifier")
    x = sample(frames)
    if name not in ("hand", "deep") and not name.startswith(("efficientnet", "resnet")):
        if np.array_equal(x[0], x[-1]) and not r["failed"]:
            raise Invalid(
                "Sparsh needs a sequence with changing contact. Choose RGB or a CNN for a single image."
            )
    if name == "ensemble" and len(frames) < 2:
        raise Invalid("Ensemble requires a sequence.")
    z = classify(name, x)
    threshold = manifest()["metrics"]["thresholds"][name]
    top, second = np.argsort(-z)[:2]
    answer = CLASSES[top]
    action = (
        "REACQUIRE"
        if r["failed"]
        else ("PREDICT" if z[top] >= threshold else "ABSTAIN")
    )
    reason = {
        "PREDICT": "Sequence score meets the validation threshold.",
        "ABSTAIN": "Score below the validation threshold.",
        "REACQUIRE": r["reason"],
    }[action]
    r.update(
        model=name,
        model_sha256=manifest()["bundle"],
        candidate=answer,
        prediction=answer if action == "PREDICT" else None,
        score=float(z[top]),
        threshold=threshold,
        gap=float(z[top] - z[second]),
        scores=dict(zip(CLASSES, z.tolist())),
        action=action,
        reason=reason,
        note="Contact model uses four sampled frames. Per-frame labels are 24px CPU diagnostics.",
    )
    if not r["failed"]:
        a = policy(name)[0](z[None]).iloc[0]
        r["policy"] = {
            k: float(a[k]) for k in ("value", "lower", "calibrated", "cutoff")
        }
    return r
