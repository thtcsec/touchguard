import hashlib

import numpy as np
import pandas as pd
import pytest
from PIL import Image

from touchguard.first_contact import cohort, compare, extract
from touchguard.nonlinear_contact import fold_ids, predict


def test_archive_single_frame_and_integrity(tmp_path):
    path = tmp_path / "depth_101.5.png"
    Image.new("RGB", (24, 24), "red").save(path)
    frame = pd.DataFrame({"relative_image_path": [path.name],
                          "md5": [hashlib.md5(path.read_bytes()).hexdigest()]})
    features = extract(tmp_path.resolve(), frame)
    assert features.shape == (2, 4, 51)
    assert not features.any()
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="Changed image"):
        extract(tmp_path.resolve(), frame)


def test_isolation():
    rows, _ = cohort()
    assert rows.split.value_counts().to_dict() == {"train": 1134, "val": 351}
    train = rows[rows.split == "train"]
    folds = fold_ids(train)
    assert set(folds) == {-1, 0, 1, 2, 3, 4}
    assert set(train[folds == -1].label) == {"Small_Items"}
    for key in ("material_id", "component_id", "cluster"):
        assert train.assign(fold=folds).groupby(key).fold.nunique().max() == 1
    with pytest.raises(ValueError, match="leakage"):
        predict(train, train.iloc[:1], {})


def test_paired_catalog_scores():
    val = pd.DataFrame(dict(label=list("aabb"), split=["val"] * 4,
                            material_id=list("wxyz"), sensor_id=[1, 2, 1, 2]))
    classes = np.array(["a", "b"])
    p = np.eye(2)[[0, 1, 1, 0]]
    q = np.eye(2)[[0, 0, 1, 1]]
    r = compare(val, classes, {"sparsh": p, "copy": p, "perfect": q})
    assert r["copy"]["delta_95"]["macro_f1"] == [0, 0]
    assert r["perfect"]["rescues"] == 2 and r["perfect"]["harms"] == 0
    assert r["perfect"]["delta"]["macro_f1"] == .5
    with pytest.raises(ValueError, match="Validation only"):
        compare(val.assign(split="test"), classes, {"sparsh": p})
