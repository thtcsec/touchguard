import pandas as pd

from touchguard.report import assess_deployment_readiness, compare_at_matched_coverage


def test_confidently_wrong_val_is_failed():
    df = pd.DataFrame(
        {
            "sequence_id": ["s1", "s2", "s3", "s4"],
            "label": ["a", "a", "b", "b"],
            "pred": ["b", "b", "a", "a"],
            "confidence": [0.95, 0.92, 0.91, 0.90],
            "accept_A": [True, True, True, True],
            "accept_B": [True, True, True, True],
            "accept_C": [True, True, True, True],
            "quality_fail": [None, None, None, None],
        }
    )
    result = assess_deployment_readiness(df, ["a", "b"])
    assert result["deployment_readiness"] == "FAILED"
    assert any("confidently wrong" in r or "near chance" in r for r in result["reasons"])
    assert result["coverage_policy"].startswith("labelled_coverage")


def test_matched_coverage_does_not_reward_extra_rejections():
    df = pd.DataFrame(
        {
            "sequence_id": ["s1", "s2", "s3", "s4"],
            "label": ["a", "a", "b", "b"],
            "pred": ["a", "b", "b", "a"],
            "confidence": [0.9, 0.8, 0.7, 0.6],
            "accept_B": [True, True, True, False],
            "accept_C": [True, False, False, False],
        }
    )
    result = compare_at_matched_coverage(df, ["a", "b"])
    assert result["n_accepted_C"] == 1
    assert result["matched_B"]["n_accepted"] == 1
    assert result["C_better_at_matched_coverage"] is False
