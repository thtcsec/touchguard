import json
from hashlib import sha256

import numpy as np
import pandas as pd
import pytest
from threadpoolctl import threadpool_limits

from touchguard.alpha5 import OUT, episodes, policies, rules, run
from touchguard.prospective import MEASURE, plan, validate


@pytest.fixture(scope="module")
def models():
    return rules()


def test_separation():
    inv = pd.read_csv(OUT / "inventory.csv")
    assert len(inv) == 1136 and inv.contact.is_unique
    assert inv.groupby("material_id").split.nunique().max() == 1
    assert inv[~inv.duplicate].digest.is_unique
    assert inv.groupby("material_id").duplicate.nunique().max() == 1
    for task in ["direct", "refit"]:
        s = pd.read_csv(OUT / (task+".csv"))
        eligible = ["Metal", "Rubber", "Plastic", "Wood"] + (["Foam"] if task == "refit" else [])
        target = inv[(inv.split == "test") & ~inv.duplicate & inv.material.isin(eligible)]
        assert set(s.contact) == set(target.contact)
        assert s.groupby("material_id").size().eq(4).all()
        for r in s.itertuples():
            assert r.contact.split("/")[0] == r.material_id


def test_request_blind(models):
    pairs, scores = episodes("direct", OUT)
    d = policies(pairs, scores, models)
    scores.loc[pairs.candidate] = 1e4
    e = policies(pairs.assign(label="Hidden"), scores, models)
    for key in ["value", "gap", "request", "matched", "risk", "legacy"]:
        np.testing.assert_array_equal(d[key], e[key])


@pytest.mark.parametrize("task", ["direct", "refit", "val", "test"])
def test_signed_value(task):
    saved = json.loads((OUT / "results.json").read_text())
    pairs, scores = episodes(task, OUT)
    for reverse in [False, True]:
        name = task + ("_reverse" if reverse else "")
        d = pd.read_csv(OUT / (name+"_pairs.csv"), dtype={"material_id": str})
        result = saved[name]
        assert d.request.sum() == d.risk.sum() == d.matched.sum()
        assert set(d.anchor).isdisjoint(d.candidate)
        assert set(d.anchor) == set(pairs.candidate if reverse else pairs.anchor)
        for r in d.itertuples():
            a, b = scores.loc[r.anchor], scores.loc[r.candidate]
            assert a.idxmax() == r.first and (a+b).idxmax() == r.fused
            assert (r.value > .05) == r.request
            assert r.change == int(r.fused == r.label) - int(r.first == r.label)
            assert r.keep == (r.fused != r.first and r.after <= 0)
        for key in ["request", "legacy", "matched", "risk", "request_veto", "legacy_veto"]:
            chosen = d[d[key.split("_")[0]]]
            used = chosen[~chosen.keep] if key.endswith("_veto") else chosen
            effect = (used.change.sum() - .05*len(chosen))*100/len(d)
            assert effect == pytest.approx(result[key]["net"][0])
        diff = result["request"]["net"][0] - result["legacy"]["net"][0]
        assert diff == pytest.approx(result["vs_legacy"][0])


def test_rebuild(tmp_path):
    for name in ["direct.csv", "refit.csv"]:
        (tmp_path/name).write_bytes((OUT/name).read_bytes())
    with threadpool_limits(limits=2):
        run(tmp_path)
    a, b = [json.loads((p/"results.json").read_text()) for p in [OUT, tmp_path]]
    for k in a:
        for key in a[k]:
            if isinstance(a[k][key], dict):
                assert a[k][key] == b[k][key]
            else:
                np.testing.assert_allclose(a[k][key], b[k][key], atol=1e-9)


def test_measurements():
    sites = pd.DataFrame(dict(specimen="pilot1", label="A", split="pilot", sensor="S",
                              site=list("abcd"), x_mm=range(4), y_mm=0))
    expected = plan(sites, 42)
    pd.testing.assert_frame_equal(expected, plan(sites.iloc[::-1], 42))
    actual = expected.copy()
    actual[MEASURE] = 1.
    actual["contact_id"] = list("abcd")
    actual["rest_id"] = "rest"
    actual["frame_sha256"] = [sha256(x.encode()).hexdigest() for x in "abcd"]
    assert validate(expected, actual).total_j.sum() == 4
    for bad in [actual.iloc[:3], actual.assign(energy_j=-1), actual.assign(frame_sha256="0"*64),
                actual.assign(contact_id="repeated"), actual.assign(order=[2, 1, 3, 4])]:
        with pytest.raises(ValueError):
            validate(expected, bad)
