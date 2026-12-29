import numpy as np
import pandas as pd
import pytest

from touchguard.touch_ex import label_for
from touchguard.unseen import representations, proximity, transfer


def test_temporal_feature_is_signed_and_within_contact():
    x = np.zeros((3, 2, 384))
    x[0, 1, :] = 2
    blocks = representations(x)
    np.testing.assert_array_equal(blocks["mean"], representations(x[:, ::-1])["mean"])
    assert (blocks["temporal"][0, :384] == 1).all()
    assert (blocks["temporal"][0, 384:] == 2).all()
    assert not blocks["temporal"][1:].any()
    with pytest.raises(ValueError):
        representations(x[:, 0])


def test_nearest_excludes_own_catalog():
    train = pd.DataFrame({"split": ["train"] * 3, "material_id": ["a", "a", "b"]})
    cutoff, s = proximity(train, np.array([[1, 0], [1, 0], [0, 1]]), np.eye(2))
    assert cutoff == 0
    assert s.tolist() == [1, 1]
    with pytest.raises(RuntimeError):
        proximity(train.assign(split="val"), np.eye(3), np.eye(3))


def test_conservative_labels():
    assert label_for("tin_can", "body", "metal") is None
    assert label_for("tin_can", "lid", "metal") == "Metal"
    assert label_for("mug", "body", "ceramic") is None
    assert label_for("dish_brush", "head", "nylon") is None
    assert label_for("tea_towel", "edge", "cotton") == "Textiles_Leather"


def test_external_weighting_and_full_output_space(tmp_path):
    meta = pd.DataFrame({"split": ["test_a", "test_a", "test_b", "validation"],
                         "label": ["Metal"] * 4, "object": list("aabc")})
    scores = transfer(meta, {"model": ["Metal", "Metal", "Crafts", "Metal"]}, tmp_path)
    s = scores["test_combined"]["model"]
    assert s["outside"] == 1 and s["correct"] == 2
    assert s["accuracy"] == 2/3 and s["object_accuracy"] == .5


def test_alpha_evidence():
    from pathlib import Path
    from touchguard.unseen_audit import audit

    audit(Path("reports/v2-alpha1"))
