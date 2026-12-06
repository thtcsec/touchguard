import numpy as np
import pandas as pd
import pytest

from touchguard.sprint import fit_model
from touchguard.sprint_demo import render
from touchguard.sprint_features import rest_descriptor
from touchguard.sprint_policy import action, fit_contexts, route_context
from touchguard.sprint_sparsh import sparsh_image


def test_rest_descriptor_removes_additive_background_before_pooling():
    rng = np.random.default_rng(8)
    rest = rng.uniform(.2, .5, size=(72, 72, 3))
    frames = rest + rng.normal(0, .02, size=(5, 72, 72, 3))
    field = np.ones((72, 72, 3)) * [.1, .2, .3]
    np.testing.assert_allclose(rest_descriptor(frames, rest), rest_descriptor(frames + field, rest + field))


def test_sprint_model_and_policy_refuse_test_rows():
    test = pd.DataFrame({"split": ["test"]})
    with pytest.raises(RuntimeError, match="test"):
        fit_model(test, {}, {}, (), None, 42)
    with pytest.raises(RuntimeError, match="test"):
        fit_contexts(test, {})


def unsupported_policy():
    fit = {"edges": [], "contact_cost": 0.05, "bins": [
        {"expected_gain": 0.15, "eligible": False, "lower_bound": -0.1, "episodes": 10, "catalogs": 6}
    ]}
    return {"selected_by_budget": {"0.5": None}, "abstain_cost": 0.60,
            "policy_config": {"seed": 42}, "candidates": {"calibrated_error": {"fit": fit}}}


def test_no_candidate_stays_unavailable_with_positive_point_estimate():
    policy = unsupported_policy()
    prob = np.array([.7, .3])
    value = action(prob, prob, 0, 5, policy)
    assert value["decision"] == "ACCEPT"
    assert value["candidate_status"] == "NO_CANDIDATE"
    assert value["expected_gain"] > value["contact_cost"]
    assert not route_context(pd.DataFrame({"gain": [1, 1]}), policy, 0.5).any()


def test_abstain_when_estimated_loss_exceeds_cost_or_quality_fails():
    policy = unsupported_policy()
    prob = np.array([.32, .30, .20, .18])
    assert action(prob, prob, 0, 5, policy)["decision"] == "ABSTAIN"
    certain = np.array([.9, .1])
    assert action(certain, certain, 5, 5, policy)["decision"] == "ABSTAIN"


def test_replay_escapes_embedded_json_and_disables_live_mode():
    html = render({"value": "</script>"}, online=False).decode()
    assert '''"value": "\\u003c/script>"''' in html
    assert "const online=false" in html


def test_sparsh_background_subtraction_and_layout():
    bg = np.full((240, 320, 3), 30, dtype=np.int16)
    actual = sparsh_image(bg + 10, bg)
    assert actual.shape == (3, 320, 240)
    np.testing.assert_allclose(actual, 137 / 255)
