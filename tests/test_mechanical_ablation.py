from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from touchguard.mechanical_ablation import KNOTS, transformed
from touchguard.mechanical_data import align, response_features


def raw_rows(heights, values):
    return "\n".join(f"_z_position-[{height}] External Force: [0,0,99,0,0,0] "
                     f"Raw Force: [8,7,{value},6,5,4]"
                     for height, value in zip(heights, values)).encode()


def test_join_preserves_nonmonotonic_raw_channel_and_travel():
    heights = np.array([100., 99.6, 99., 98.6])
    record, status = align(raw_rows(heights, [-1, -3, 2, -4]), heights)
    assert status == "aligned"
    travel, force, z, index = record
    np.testing.assert_array_equal(travel, KNOTS)
    np.testing.assert_array_equal(force, [1, 3, 2, 4])
    np.testing.assert_array_equal(z, heights)
    np.testing.assert_array_equal(index, range(4))
    np.testing.assert_allclose(response_features(travel, force, KNOTS)[:4], force)


def test_common_interval_edge_cases():
    features = response_features(KNOTS, np.full(4, 2.), KNOTS)
    np.testing.assert_allclose(features, [2, 2, 2, 2, 0, 0, 0, 2.8, 0], atol=1e-12)
    assert response_features(KNOTS[:3], np.ones(3), KNOTS) is None
    with pytest.raises(ValueError, match="Invalid"):
        response_features(KNOTS[::-1], np.ones(4), KNOTS)
    heights = np.array([100., 99.6])
    assert align(raw_rows([100, 99.6, 99.605], [1, 2, 3]), heights)[1] == "ambiguous_height"
    assert align(raw_rows([100], [1]), heights)[1] == "unmatched_height"
    assert align(raw_rows([100, 99.6], [1, np.inf]), heights)[1] == "invalid_log"
    assert align(raw_rows([100], [1]), np.array([100., 100.]))[1] == "repeated_image_height"


def test_scaling_is_fit_only_and_overlap_is_rejected():
    rows = pd.DataFrame({"cluster": ["a", "b", "c"], "material_id": ["a", "b", "c"],
                         "split": ["train", "train", "val"]})
    blocks = {"response": pd.DataFrame([1., 3., 1e5])}
    fit, val, scaling = transformed(blocks, "M4", rows.iloc[:2], rows.iloc[2:])
    np.testing.assert_array_equal(fit[:, 0], [-1, 1])
    assert val[0, 0] == 99998
    assert scaling[0]["mean"] == [2.]
    assert scaling[0]["n_fit"] == 2
    with pytest.raises(ValueError, match="share"):
        transformed(blocks, "M4", rows.iloc[:2], rows.iloc[1:])


@pytest.mark.real_data
def test_recorded_mechanical_sample():
    import json
    import os
    from touchguard.mechanical_ablation import REAL_SAMPLE
    from touchguard.mechanical_data import development, timed_sample

    owner = os.environ.get("TG_RCT_OWNER")
    if not owner:
        pytest.skip("TG_RCT_OWNER required for actual RCT integration")
    owner = Path(owner)
    pair_ids = sum(json.loads(REAL_SAMPLE.read_text())["pairs"], [])
    actual = timed_sample(owner, *development(owner), KNOTS, pair_ids)
    assert actual["contacts_checked"] == 54
    assert actual["eligible_catalogs"] == 24
    assert actual["matched_frames_verified_against_image_bytes"] == 704
    assert actual["status_counts"] == {"eligible": 44, "repeated_image_height": 5,
                                       "ambiguous_height": 3, "missing_log": 2}
    assert actual["repeat_exact"]
