"""Catalog bootstrap of paired differences and recorded repeat checks, without tuning."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from .policy21 import combine, pairs, rank
from .studio.engine import CLASSES
from .studio.runtime import manifest, policy


def audit(folder):
    manifest()
    meta = pd.read_csv(folder / "meta.csv")
    d = meta[meta.split == "test"].reset_index(drop=True)
    data = np.load(folder / "live.npz")
    assert not data["failed"].any()
    truth = np.array([CLASSES.index(k) for k in d.label])
    a, b = pairs(d, "test")
    baseline = (data["baseline"].argmax(1) == truth).astype(int)
    group = pd.factorize(d.material_id)[0]
    sizes = np.bincount(group)
    samples = np.random.default_rng(42).integers(len(sizes), size=(10000, len(sizes)))
    summary = {}
    for name in ("hard", "deep", "ensemble", "hand"):
        z = data[name]
        delta = (z.argmax(1) == truth).astype(int) - baseline
        total = np.bincount(group, weights=delta)
        interval = np.percentile(
            total[samples].sum(1) / sizes[samples].sum(1), [2.5, 97.5]
        )
        gate, veto = policy(name)
        fields = gate(z)
        rows = [
            dict(
                id=str(i),
                candidate=CLASSES[p.argmax()],
                scores=dict(zip(CLASSES, p)),
                model=name,
                failed=0,
                sample=str(d.material_id[i]),
                frames=[dict(sha256=str(i))],
                threshold=manifest()["metrics"]["thresholds"][name],
                gap=float(np.diff(np.sort(p)[-2:])[0]),
                policy=fields.iloc[i][
                    ["lower", "calibrated", "cutoff", "value"]
                ].to_dict(),
            )
            for i, p in enumerate(z)
        ]
        policies = {}
        for mode in ("gap", "rank", "lower", "calibrated", "robust"):
            plan = rank([rows[i] for i in a], mode, len(a) * 15 // 100, 0.05)
            used = {}
            fixes = harms = withheld = requests = 0
            for entry in plan:
                if not entry["request"]:
                    continue
                i = int(entry["anchor"])
                j = int(b[np.flatnonzero(a == i)[0]])
                record = rows[j].copy()
                combine(record, rows[i], veto, "guarded", used)
                requests += 1
                answer = record["fusion"]["answer"]
                if answer is None:
                    withheld += 1
                else:
                    before = rows[i]["candidate"] == d.label[i]
                    after = answer == d.label[i]
                    fixes += int(after and not before)
                    harms += int(before and not after)
            policies[mode] = dict(
                requests=requests, fixes=fixes, harms=harms, withheld=withheld
            )
        fused = (z[a] + z[b]).argmax(1)
        correct = z[a].argmax(1) == truth[a]
        summary[name] = dict(
            delta=float(delta.mean()),
            interval=interval.tolist(),
            pairs=len(a),
            unrestricted_fixes=int(sum((~correct) & (fused == truth[a]))),
            unrestricted_harms=int(sum(correct & (fused != truth[a]))),
            guarded=policies,
        )
    (folder / "paired.json").write_text(json.dumps(summary, indent=2))


if __name__ == "__main__":
    audit(Path(sys.argv[1]))
