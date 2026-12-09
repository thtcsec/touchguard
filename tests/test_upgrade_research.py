from pathlib import Path
import json
import os
import shutil

import numpy as np
import pandas as pd
import pytest

from touchguard.upgrade_failure import assert_isolated, rank_uniform, splits
from touchguard.upgrade_real import run


def test_grouped_splits_keep_singleton_class_as_train_only_anchor():
    rows = pd.DataFrame({"material_id": ["a", "a", "b", "c"],
                         "cluster": ["a", "a", "b", "c"], "label": ["A", "A", "A", "B"],
                         "split": ["train"] * 4}, index=["q", "r", "s", "t"])
    fitted = list(splits(rows, 2, 42))
    for train, evaluated in fitted:
        assert "t" in train.index and "t" not in evaluated.index
        assert_isolated(train, evaluated)
    assert set().union(*(set(b.index) for _, b in fitted)) == {"q", "r", "s"}


def test_rejects_test_rows_and_alias_copy_groups():
    df = pd.DataFrame({"material_id": ["a", "b"], "cluster": ["x", "x"],
                       "label": ["A", "A"], "split": ["train", "val"]})
    with pytest.raises(ValueError, match="copy group"):
        assert_isolated(df.iloc[:1], df.iloc[1:])
    fixed = df.assign(cluster=["x", "y"], split=["train", "test"])
    with pytest.raises(ValueError, match="development"):
        assert_isolated(fixed.iloc[:1], fixed.iloc[1:])


def test_rank_mapping_uses_only_given_inner_scores_and_keeps_ties_together():
    np.testing.assert_allclose(rank_uniform(np.array([1, 2, 3, 4]), [2, 2, 3]), [0, 1/3, 5/6, 1])


@pytest.mark.real_data
def test_verified_real_data_pipeline(tmp_path):
    if not (owner := os.getenv("TG_RCT_OWNER")):
        pytest.skip("Set TG_RCT_OWNER to opt into local real RCT integration")
    integration = Path("reports/competitive-upgrade/real")
    for name in ("frames.csv", "integration_manifest.json"):
        shutil.copyfile(integration / name, tmp_path / name)
    run(Path(owner), tmp_path)
    actual = json.loads((tmp_path / "real_data_report.json").read_text())
    assert sum(state == "PASS" for state in actual["checks"].values()) == 9
    assert (tmp_path / "decisions.json").read_bytes() == (integration / "decisions.json").read_bytes()
    sparsh = json.loads((integration / "sparsh_verification.json").read_text())
    assert sparsh["RD-06"] == "PASS" and sparsh["contacts"] == actual["contacts"]
