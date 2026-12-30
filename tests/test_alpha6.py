import json
import shutil

import numpy as np
import pandas as pd
import pytest
from threadpoolctl import threadpool_limits

from touchguard.alpha6 import OUT, assignments, calibrate, pair, rules, run
from touchguard.alpha6_audit import check


def test_isolation():
    d = assignments()
    assert d.groupby("material_id").role.nunique().max() == 1
    assert d.groupby("material_id").size().eq(4).all()
    assert d.groupby("role").material_id.nunique().to_dict() == {"holdout":90, "pilot":90, "seen":64}
    assert d.digest.is_unique
    tac = pd.read_csv(OUT/"tac.csv")
    assert len(tac) == 72 and tac.digest.is_unique and tac.included.all()
    mapping = pd.read_csv("docs/tacquad6.csv")
    labels = {m.scene+"/"+o:m.label for m in mapping.itertuples() for o in m.folders.split("|")}
    assert labels == dict(zip(tac.material_id, tac.label))
    for t in tac.itertuples():
        zero, *frames = map(int, t.frames.split())
        assert zero == 0 < t.start <= min(frames) and max(frames) < t.end
        assert len(set(frames)) == 4


def test_feature_boundary():
    g = pd.read_csv(OUT/"gel.csv").sort_values("contact")
    cols = list(g.columns[4:11])
    models = rules()[:2]
    p, f, _ = pair(g[g.role == "pilot"], cols, models)
    apply = calibrate(p, f)
    with pytest.raises(ValueError):
        apply(p, f)
    t = g[g.role == "holdout"].copy()
    d, z, _ = pair(t, cols, models)
    apply(d, z)
    t.loc[t.index[1::2], cols] = -200
    t["label"] = "masked"
    e, w, _ = pair(t, cols, models)
    apply(e, w)
    for key in ["calibrated", "value", "margin", "entropy", "risk", "difference"]:
        np.testing.assert_array_equal(d[key], e[key])
    assert d.sort_values("value").calibrated.is_monotonic_increasing


@pytest.mark.parametrize("role", ["digit", "gelsight", "holdout", "seen"])
def test_accounts(role):
    d = pd.read_csv(OUT/(role+"_pairs.csv"))
    r = json.loads((OUT/"results.json").read_text())[role]
    assert set(d.anchor).isdisjoint(d.partner)
    if role in ["digit","gelsight"]:
        assert d.anchor.str.endswith("/"+role).all()
    else:
        for k in ["original","adapted","restricted","majority"]:
            acc = (d["prediction_"+k] == d.label)
            assert 100*acc.groupby(d.label).mean().mean() == pytest.approx(r["first"][k]["balanced"])
    np.testing.assert_array_equal(d.change, (d.fused==d.label)*1-(d["first"]==d.label)*1)
    for q, row in r["budget"].items():
        for key in ["risk","value","entropy","margin","difference"]:
            k = len(d)*int(q)//100
            top = d.sort_values([key,"anchor"], ascending=[False,True]).head(k)
            assert 100*(top.change.sum()-.05*k)/len(d) == pytest.approx(row[key][0])
            if q == "15":
                assert set(d[d["take_"+key]].anchor) == set(top.anchor)
    for key in ["value","calibrated","constant","difference"]:
        take = d[d[key]>.05]
        assert 100*(take.change.sum()-.05*len(take))/len(d) == pytest.approx(r["pricing"][key]["net"][0])


def test_independent_intervals():
    check(OUT)


def test_portable(tmp_path):
    for name in ["gel.csv", "tac.csv"]:
        shutil.copy(OUT/name, tmp_path/name)
    with threadpool_limits(limits=2):
        run(tmp_path)
    old, new = (json.loads((p/"results.json").read_text()) for p in [OUT, tmp_path])
    for role in old:
        assert old[role]["budget"] == new[role]["budget"]
        for method in ["value", "calibrated", "constant", "difference"]:
            for k, v in old[role]["pricing"][method].items():
                np.testing.assert_allclose(new[role]["pricing"][method][k], v, atol=1e-10)
