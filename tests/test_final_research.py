import numpy as np
import pandas as pd
import pytest

from touchguard.final_research import selection
from touchguard.final_research_decision import select_abstention
from touchguard.final_research_models import balanced_indices, geometry, train_probe, train_prototypes
from touchguard.sprint_sparsh import same_shape_background


def test_balanced_sampling_preserves_originals_and_is_seeded():
    labels = np.array(["A", "A", "A", "B"])
    indices = balanced_indices(labels, 42)
    assert set(indices) == set(range(len(labels)))
    assert (labels[indices] == "B").sum() == 3
    np.testing.assert_array_equal(indices, balanced_indices(labels, 42))


def test_fallback_never_selects_a_future_frame_and_uses_earliest_geometry():
    frames = [np.ones((4, 6, 3)), np.ones((8, 6, 3)), np.zeros((8, 6, 3))]
    index, background = same_shape_background(frames.__getitem__, frames[2], 2)
    assert index == 1
    assert background is frames[1]
    assert same_shape_background(frames.__getitem__, frames[1], 1)[0] == 1


def test_validation_and_fit_guards():
    test = pd.DataFrame({"split": ["test"]})
    with pytest.raises(RuntimeError, match="test"):
        train_probe(test, {}, (), 42)
    with pytest.raises(RuntimeError, match="test"):
        train_prototypes(test, {})
    with pytest.raises(RuntimeError, match="test"):
        selection(test, {}, np.array([]), {})
    with pytest.raises(RuntimeError, match="test"):
        select_abstention(test, None, None, None, None, None, {})


def test_prediction_geometry_is_label_blind():
    rows = pd.DataFrame({"material_id": ["T"], "label": ["B"]}, index=["s"])
    centers = (np.array(["X", "Y"]), np.array(["A", "B"]), np.eye(2))
    vectors = {"s": np.array([1., .1])}
    actual = geometry(rows, vectors, centers, np.array(["A"]))
    changed = geometry(rows.assign(label="A"), vectors, centers, np.array(["A"]))
    for axis in ("catalog_distance", "predicted_catalog_gap"):
        np.testing.assert_allclose(actual[axis], changed[axis])
    assert actual.true_class_similarity.iloc[0] != changed.true_class_similarity.iloc[0]
