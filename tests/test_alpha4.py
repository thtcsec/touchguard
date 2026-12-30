"""Rebuild all forward decisions without the replay selector, menu or fusion code."""
import csv
import json
import math
from pathlib import Path
from collections import defaultdict
from statistics import mean

import numpy as np
import pandas as pd
import pytest

from touchguard.alpha4 import choose, run

BASE = Path("reports")
OUT = BASE / "v2-alpha4-evidence"


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def test_feature_boundary():
    menu = pd.DataFrame([["x", "b", 1], ["x", "a", 1]], columns=["anchor", "candidate", "distance"])
    assert choose(menu).tolist() == [1]
    with pytest.raises(ValueError):
        choose(menu.assign(label="Metal"))


@pytest.mark.parametrize("split", ["val", "test"])
def test_independent(split):
    manifest = read(BASE / "finalist/split_duplicate_aware.csv")
    meta = {v["sequence_id"]: v for v in manifest if v["split"] == split}
    scores = {v["sequence_id"]: v for v in read(OUT / f"{split}_inputs.csv")}
    labels = sorted({v["label"] for v in manifest})
    xy = {k: (round(float(v["x"])), round(float(v["y"]))) for k, v in scores.items() if v["x"]}
    pairs = read(BASE / f"final-research/pairs_incumbent_{split}.csv")
    actions = read(OUT / f"{split}_actions.csv")
    observed = {(v["anchor"], v["candidate"]): v for v in actions}
    result = json.loads((OUT / f"{split}.json").read_text())
    location, changes, best, seen = [], [], [], set()
    groups = defaultdict(list)
    for pair in pairs:
        key = pair["contact1_sequence_id"]
        m = meta[key]
        candidates = {}
        for other in sorted(xy):
            o = meta[other]
            if (o["sensor_id"] == m["sensor_id"] and o["material_id"] == m["material_id"]
                    and o["position_id"] != m["position_id"] and o["component_id"] != m["component_id"]):
                candidates.setdefault(o["component_id"], other)
        assert len(candidates) >= 2
        closest = min(candidates.values(), key=lambda x: (math.dist(xy[key], xy[x]), x))
        first = {c: float(scores[key][c]) for c in labels}
        hi, lo = sorted(first.values())[-2:][::-1]
        request = hi - lo < 0.9952899960780024
        delta = {}
        for other in candidates.values():
            seen.add((key, other))
            rec = observed[key, other]
            assert rec["request"] == str(request) and rec["nearest"] == str(other == closest)
            assert math.isclose(float(rec["distance"]), math.dist(xy[key], xy[other]))
            pred = max(labels, key=lambda c: first[c] + float(scores[other][c]))
            delta[other] = int(pred == m["label"]) - int(max(first, key=first.get) == m["label"])
            assert int(rec["change"]) == delta[other] and rec["fused"] == pred
        location.append(request * (delta[closest] - mean(delta.values())))
        groups[m["label"], m["material_id"]].append(location[-1])
        if request:
            changes.append(delta[closest])
            best.append(max(delta.values()))
    assert seen == set(observed) and len(seen) == len(actions)
    assert [len(changes), changes.count(1), changes.count(-1)] == [
        result[k] for k in ["requests", "fixes", "harms"]]
    assert result["points"]["net"][0] == pytest.approx(100*(sum(changes)-.05*len(changes))/len(pairs))
    assert result["hindsight_net"] == pytest.approx(100*(sum(best)-.05*len(best))/len(pairs))
    # Independent cluster totals, same draw order as the frozen bootstrap.
    rng = np.random.default_rng(42)
    num, den = np.zeros(10000), np.zeros(10000)
    for label in labels:
        cells = [groups[k] for k in sorted(groups) if k[0] == label]
        w = rng.multinomial(len(cells), [1/len(cells)]*len(cells), 10000)
        num += (w * list(map(sum, cells))).sum(1)
        den += (w * list(map(len, cells))).sum(1)
    np.testing.assert_allclose(result["points"]["location"],
                               [100*mean(location), *np.percentile(100*num/den, [2.5, 97.5])])


def test_portable(tmp_path):
    for s in ("val", "test"):
        name = f"{s}_inputs.csv"
        (tmp_path / name).write_bytes((OUT / name).read_bytes())
    run(tmp_path)
    for s in ("val", "test"):
        for suffix in (".json", "_actions.csv"):
            name = s + suffix
            assert (tmp_path / name).read_text() == (OUT / name).read_text()
