import numpy as np
import pandas as pd
import pytest

from touchguard.contact_features import force_descriptor, sequence_vectors
from touchguard.finalist import fit_contact_model
from touchguard.finalist_metrics import calibrated, error_ranking, fit_temperature, normalized_probabilities
from touchguard.finalist_policy import fit_policy, request_mask
from touchguard.specimens import find_copy_links, make_assignment


def test_duplicate_group_transitive_and_order_invariant():
    rows = pd.DataFrame({"material_id": list("abcdefg"), "label": ["one"] * 7},
                        index=list("ABCDEFG"))
    edges = [("A", "B"), ("B", "C")]
    split = make_assignment(rows, edges, 42, 0.2, 0.2, True)
    again = make_assignment(rows.iloc[::-1], edges[::-1], 42, 0.2, 0.2, True)
    assert split.split.equals(again.split.reindex(split.index))
    assert split.loc[["A", "B", "C"], "cluster"].nunique() == 1
    assert split.loc[["A", "B", "C"], "split"].nunique() == 1
    assert set(split.split) == {"train", "val", "test"}
    rows.loc["B", "label"] = "other"
    with pytest.raises(ValueError, match="conflicting"):
        make_assignment(rows, edges, 42, 0.2, 0.2, True)


def test_near_copy_screen_requires_matching_trajectory():
    frame = pd.DataFrame({"sequence_id": list("ABCD"), "md5": ["shared", "shared", "c", "d"],
                          "pixel_sha256": ["a", "b", "c", "d"]})
    a = np.array([[10, 20], [60, 80]], dtype=float)
    trajectories = {"A": a, "B": a + 0.1, "C": a[::-1], "D": a[:1]}
    exact, near = find_copy_links(frame, trajectories)
    assert exact == near == [("A", "B")]


def test_training_and_calibration_reject_test():
    test = pd.DataFrame({"split": ["test"], "label": ["a"]})
    with pytest.raises(RuntimeError, match="test"):
        fit_contact_model(test, {}, "deepest", None)
    with pytest.raises(RuntimeError, match="test"):
        fit_temperature(test, np.array([[0.9, 0.1]]), np.array(["a", "b"]))
    with pytest.raises(RuntimeError, match="test"):
        fit_policy(test, {})
    probabilities = np.array([[0.8, 0.2], [0.3, 0.7]])
    assert np.array_equal(probabilities.argmax(axis=1), calibrated(probabilities, 2.0).argmax(axis=1))


def test_equal_suspicion_does_not_rank_using_labels():
    got = error_ranking(np.array([True, False, True, False]), np.full(4, 0.2))
    assert got["curve"] == [[1.0, 0.5]]
    assert got["risk_by_coverage"]["0.5"] == {"coverage": 1.0, "risk": 0.5}
    assert got["auroc"] == 0.5


def test_float32_probability_exports_are_normalized_in_float64():
    raw = np.array([[0.2, 0.3, 0.5]], dtype=np.float32)
    normalized = normalized_probabilities(raw)
    assert normalized.dtype == np.float64
    np.testing.assert_allclose(normalized.sum(axis=1), 1.0, atol=1e-12, rtol=0)
    assert normalized.argmax() == raw.argmax()


def test_force_uses_unique_raw_channel_at_each_height(tmp_path):
    path = tmp_path / "force.txt"
    template = "touch_iteration-1_joint7-1_z_position-[{}], External Force: [0, 0, 99, 0, 0, 0], Raw Force: [0, 0, {}, 0, 0, 0]\n"
    text = template.format(10.001, -2) + template.format(9.9, -5)
    path.write_text(text)
    force, digest = force_descriptor(path, np.array([10, 9.9]))
    assert len(digest) == 64
    assert force[:5].tolist() == [3.5, 1.5, 5.0, 5.0, 3.0]
    path.write_text(text + template.format(9.899, -4))
    assert force_descriptor(path, np.array([10, 9.9])) == (None, "ambiguous_height")


def test_single_frame_contact_keeps_finite_features():
    result = sequence_vectors(np.array([[0.1, 0.2]]), None)
    assert result["differences"].tolist() == [0, 0, 0, 0]
    np.testing.assert_allclose(result["uniform_five"], [0.1, 0.2])


def test_budget_never_exceeds_cap_and_utility_can_abstain():
    episode = pd.DataFrame({"episode_id": [f"ep{i}" for i in range(7)], "confidence": 0.5})
    freeze = {"utility_status": {"0.25": "NO_CANDIDATE"}, "utility": {
        "edges": [], "bins": [{"expected_gain": 0.1, "eligible": True}]
    }}
    assert request_mask(episode, "random", 0.25, freeze, 42).sum() == 1
    assert not request_mask(episode, "utility", 0.25, freeze, 42).any()
