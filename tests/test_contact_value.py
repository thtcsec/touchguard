import json
from argparse import Namespace
from dataclasses import replace

import pytest

from touchguard.contact_value import (
    Estimate, Pair, analyze, cross_fit, decide, evaluate, gap_bin, load_pairs, run
)


def test_no_held_out_outcome_leaks_into_estimates_or_decisions():
    pairs = load_pairs()
    held = pairs[0].catalog
    changed = [replace(p, first_error=1-p.first_error, fused_error=1-p.fused_error)
               if p.catalog == held else p for p in pairs]
    def held_scores(rows):
        return [(e, decide(e, .05, .6, True)) for p, e in cross_fit(rows) if p.catalog == held]
    assert held_scores(changed) == held_scores(pairs)


def test_intervals_and_ties():
    assert [gap_bin(x) for x in (0, .249, .25, .5, .75, 1)] == [0, 0, 1, 2, 3, 3]
    assert decide(Estimate(.5, .25, 1, 1), .25, .5, True) == "accept"
    assert decide(Estimate(.6, .25, 1, 1), .25, .5, True) == "review"
    assert decide(Estimate(.6, .25, 1, 1), .24, .5, True) == "fuse"


def test_charges_contact_even_on_new_error():
    scored = [(Pair("x", "a", .4, 0, 1), Estimate(.7, .1, 5, 5)),
              (Pair("y", "b", .4, 1, 0), Estimate(.7, .7, 5, 5))]
    r = evaluate(scored, .05, .6, "three_actions")
    assert r["loss"] == pytest.approx((1 + .05 + .6)/2)
    assert r["harm"] == r["review"] == r["fuse"] == 1


def test_sparse_group_uses_other_catalogs_only():
    pairs = [Pair("a", "a", .1, 1, 1), Pair("b", "b", .1, 0, 1), Pair("c", "c", .6, 1, 1)]
    assert cross_fit(pairs)[0][1] == Estimate(.5, 1, 1, 1)


def test_rejects_other_cohorts_and_modified_ledgers(tmp_path):
    path = tmp_path / "wrong.csv"
    for split in ("test", "val"):
        path.write_text(f"split\n{split}\n")
        with pytest.raises(ValueError):
            load_pairs(path)


@pytest.mark.parametrize("cost", [float("nan"), -1, 1.1])
def test_invalid_costs(cost):
    with pytest.raises(ValueError):
        analyze(load_pairs(), cost)


def test_default_replay():
    d = analyze(load_pairs())
    assert (d["n"], d["catalogs"]) == (159, 24)
    assert d["results"]["fuse"]["rescue"] == 13
    assert d["results"]["fuse"]["harm"] == 8
    assert d["results"]["three_actions"]["accept"] == 23
    assert d["results"]["three_actions"]["review"] == 136
    assert d["gain"] == 0
    assert set(d["refit_gain_omitting_catalog"].values()) == {0}
    assert json.loads(json.dumps(d, allow_nan=False)) == d


def test_offline_report_matches_refits(tmp_path):
    run(Namespace(out=tmp_path, contact_cost=.05, review_loss=.8))
    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    payload = json.loads(html.split('id="report">')[1].split("</script>")[0])
    refits = payload.pop("refits")
    assert payload == json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    assert payload["gain"] == pytest.approx(6.6 / 159)
    assert len(refits) == 24
    for catalog, rows in refits.items():
        gain = sum((y if a <= .8 else .8) - z - .05
                   for a, b, y, z in rows if b + .05 < min(a, .8))
        assert gain / len(rows) == pytest.approx(payload["refit_gain_omitting_catalog"][catalog])
    assert payload["refit_gain_omitting_catalog"]["0701260"] < 0
