"""Export only numeric kernels, validation pilot and local CNN checkpoints."""

import json
import shutil
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from .alpha2 import metric_transform
from .studio.engine import CLASSES
from .studio.runtime import NAMES


def export(cache, pack):
    pack.mkdir(exist_ok=True)
    d = pd.read_csv(cache / "meta.csv", dtype={"material_id": str})
    t = d.split == "train"
    v = d.split == "val"
    y = np.array([CLASSES.index(k) for k in d.label[t]])
    features = np.load(cache / "features.npz")
    for name in ["hand", "hard", "metric", "sparsh", "balanced"]:
        if name == "hand":
            x = np.column_stack([features[k] for k in ("texture", "rgb", "delta")])[t]
        else:
            x = np.load(cache / "sparsh.npy")[t]
        sc = StandardScaler().fit(x)
        z = sc.transform(x).astype(float)
        w = np.ones(len(x))
        info = {}
        if name == "metric":
            a, b, _, _, w = metric_transform(
                d[t], x, sc.inverse_transform(np.eye(x.shape[1]))
            )
            info["transform"] = b
            z = a
        if name == "hard":
            s = SVC(C=3, break_ties=True).fit(z, y).decision_function(z)
            w += np.diff(np.sort(s)[:, -2:], axis=1).ravel() < 1.2
        m = SVC(
            C=3,
            break_ties=True,
            class_weight="balanced" if name == "balanced" else None,
        ).fit(z, y, sample_weight=w)
        coef = np.zeros((len(m.support_), 21))
        start = np.r_[0, m.n_support_.cumsum()]
        for k, (i, j) in enumerate(zip(*np.triu_indices(7, 1))):
            for c, row in [(i, j - 1), (j, i)]:
                sl = slice(start[c], start[c + 1])
                coef[sl, k] = m.dual_coef_[row, sl]
        np.savez_compressed(
            pack / (name + ".npz"),
            mean=sc.mean_,
            std=sc.scale_,
            gamma=m._gamma,
            support=m.support_vectors_,
            coef=coef,
            intercept=m.intercept_,
            **info,
        )
    for n in ("resnet18", "efficientnet_b0"):
        shutil.copyfile(cache / (n + ".pt"), pack / (n + ".pt"))
    scores = np.load(cache / "scores.npz")
    np.savez(
        pack / "pilot.npz",
        **{
            k: d.loc[v, k].to_numpy(dtype=str)
            for k in ["label", "material_id", "component_id", "sensor_id"]
        },
        **{k: scores[k][v] for k in NAMES},
    )
    hashes = {
        f.name: sha256(f.read_bytes()).hexdigest()
        for f in sorted(pack.iterdir())
        if f.suffix in (".npz", ".pt")
    }
    metrics = json.loads((cache / "metrics.json").read_text())
    bundle = sha256(json.dumps([hashes, metrics], sort_keys=True).encode()).hexdigest()
    (pack / "pack.json").write_text(
        json.dumps(dict(hashes=hashes, bundle=bundle, metrics=metrics), indent=2)
    )


if __name__ == "__main__":
    export(*map(Path, sys.argv[1:]))
