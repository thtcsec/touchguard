"""Compare one-by-one inference from original images against offline batched results."""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from .bench21 import measure
from .studio.engine import CLASSES, analyze
from .studio.runtime import ONNX, sparsh_vector, classify, kernel_head, manifest
from .vision21 import sample

root, folder = map(Path, sys.argv[1:])
d = pd.read_csv(folder / "meta.csv")
g = (
    pd.read_csv(root / "reports/category/splits/all.csv")
    .sort_values("frame_index")
    .groupby("sequence_id")
)
ix = d[d.split == "test"].index
truth = np.array([CLASSES.index(k) for k in d.label[ix]])
ref = np.load(folder / "scores.npz")
x = np.load(folder / "x.npy", mmap_mode="r")


def load(i):
    f = [
        (root / "data/rct/rct_dataset" / k).read_bytes()
        for k in g.get_group(d.sequence_id[i]).relative_image_path
    ]
    r = analyze(f)
    images = sample(f)
    assert np.array_equal(images, x[i])
    return images, r["failed"], [r["scores"][k] for k in CLASSES]


out = []
with ThreadPoolExecutor(3) as pool:
    for j, (images, fail, baseline) in enumerate(pool.map(load, ix)):
        z = sparsh_vector(images)
        row = {k: kernel_head(k, z) for k in ("hard", "balanced", "metric", "sparsh")}
        for k in (
            "hand",
            "resnet18_mean",
            "efficientnet_b0_mean",
            "resnet18_attention",
            "efficientnet_b0_attention",
        ):
            row[k] = classify(k, images)
        row["deep"] = (row["resnet18_mean"] + row["efficientnet_b0_mean"]) / 2
        row["ensemble"] = np.mean(
            [
                row[k]
                for k in ("sparsh", "hand", "efficientnet_b0_mean", "resnet18_mean")
            ],
            axis=0,
        )
        out.append(dict(**row, baseline=baseline, failed=fail))
        if j % 50 == 0:
            print(j, flush=True)
a = {k: np.stack([r[k] for r in out]) for k in out[0]}
stem = "cpu" if ONNX else "live"
np.savez(folder / (stem + ".npz"), **a)
summary = {}
for k, z in a.items():
    if k == "failed":
        continue
    m = measure(truth, z)
    if k != "baseline":
        t = manifest()["metrics"]["thresholds"][k]
        accept = (z.max(1) >= t) & (a["failed"] == 0)
        m.update(
            accepted=measure(truth[accept], z[accept]),
            max_diff=float(abs(z - ref[k][ix]).max()),
            changed=int(sum(z.argmax(1) != ref[k][ix].argmax(1))),
            gate_changes=int(sum(accept != (ref[k][ix].max(1) >= t))),
        )
    summary[k] = m
print(summary)
(folder / (stem + ".json")).write_text(json.dumps(summary, indent=2))
