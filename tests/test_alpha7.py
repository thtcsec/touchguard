import json

import pandas as pd
import pytest

from touchguard.alpha7 import OUT, INPUTS, LIMITS, METHODS, plan, settle, replay, summarize
from touchguard.batch7 import scores, decide


def test_skip_never_fetches_over_limit():
    d = pd.read_csv(OUT/"review.csv")
    p = plan(d[INPUTS], "rank", 180)
    calls = []

    def fetch(anchor):
        calls.append(anchor)
        return "Crafts"

    log = settle(p, fetch, LIMITS, skip=True)
    assert len(calls) == 2
    assert (log.reason=="skip_limit").sum() == 178
    assert LIMITS["Metal"] == 1


def test_validation_and_ties():
    d = pd.read_csv(OUT/"review.csv")
    with pytest.raises(ValueError):
        plan(d)
    p = d[INPUTS].assign(value=0)
    assert plan(p.iloc[::-1],"rank",1).anchor.iloc[0] == p.anchor.min()
    for fee in [-1, float("nan")]:
        with pytest.raises(ValueError):
            plan(p, fee=fee)
    with pytest.raises(ValueError):
        settle(plan(p,"rank",1),{}, LIMITS)
    with pytest.raises(ValueError):
        settle(plan(p),{}, {"Metal":-1})


def test_families():
    d = pd.read_csv(OUT/"families.csv")
    assert d.material_id.is_unique and len(d)==180
    assert d.groupby("family").fold.nunique().eq(1).all()
    assert d.fold.nunique()==5
    assert d.family.nunique()==65
    g = pd.read_csv(OUT/"grouped.csv")
    assert g.anchor.is_unique and g.groupby("material_id").size().eq(2).all()
    assert g.groupby("family").fold.nunique().eq(1).all()
    assert g.lower.le(g.upper).all()


@pytest.mark.parametrize("cohort", ["replay","grouped"])
def test_policy_grid(cohort):
    d = pd.read_csv(OUT/("review.csv" if cohort=="replay" else "grouped.csv"))
    saved = json.loads((OUT/"results.json").read_text())[cohort]
    batches = [g for _,g in d.groupby("fold")] if cohort=="grouped" else [d]
    for policy in METHODS:
        for suffix in ("","_limited","_skip"):
            outputs = []
            for batch in batches:
                a = replay(batch, policy, LIMITS if suffix else None, skip=suffix=="_skip")
                outputs.append(a)
                assert a.request.sum() <= len(a)*15//100
                if suffix:
                    for k in LIMITS:
                        assert ((a["first"]==k)&(a.answer!=k)).sum() <= LIMITS[k]
                        assert ((a.label==k)&(a.change==-1)).sum() <= LIMITS[k]
            joined = pd.concat(outputs)
            expected = saved[policy+suffix]
            for k,v in summarize(joined).items():
                assert v == pytest.approx(expected[k])
            assert joined.gain.sum() == pytest.approx(expected["fixes"]-expected["harms"]-.05*expected["requests"])


def test_unlabeled_batch():
    first, second = [scores(OUT/(k+"_scores.csv")) for k in ["first","second"]]
    log = decide(first,lambda key:second.loc[key])
    d = replay(pd.read_csv(OUT/"review.csv"), "lower", LIMITS, skip=True)
    assert log.answer.to_dict() == d.answer.to_dict()
    assert log.requested.sum()==2
    assert log.cost.sum()==pytest.approx(.10)
