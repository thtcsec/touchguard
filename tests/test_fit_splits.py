import numpy as np
import pandas as pd
import pytest

from touchguard.config import ExperimentConfig
from touchguard.model import calibrate_from_val, train_baseline
from touchguard.splits import assert_fit_split


def _rows(splits, **extra) -> pd.DataFrame:
    n = len(splits)
    payload = {
        "split": splits,
        "label": ["a"] * n,
        "relative_image_path": [f"frame_{i}.png" for i in range(n)],
        "sequence_id": [f"s{i}" for i in range(n)],
        "pred": ["a"] * n,
        "confidence": [0.9] * n,
    }
    payload.update(extra)
    return pd.DataFrame(payload)


def test_assert_fit_split_rejects_missing_column():
    df = pd.DataFrame({"label": ["a"]})
    with pytest.raises(RuntimeError, match="Missing split column"):
        assert_fit_split(df, "train")


def test_assert_fit_split_rejects_null_and_empty():
    with pytest.raises(RuntimeError, match="Null or empty"):
        assert_fit_split(_rows([np.nan, "train"]), "train")
    with pytest.raises(RuntimeError, match="Null or empty"):
        assert_fit_split(_rows([None, "val"]), "val")
    with pytest.raises(RuntimeError, match="Null or empty"):
        assert_fit_split(_rows(["train", ""]), "train")


def test_assert_fit_split_rejects_mixed_values():
    with pytest.raises(RuntimeError, match="Expected every row to belong to 'train'"):
        assert_fit_split(_rows(["train", "val"]), "train")


def test_train_baseline_validates_actual_train_rows(tmp_path):
    with pytest.raises(RuntimeError, match="Missing split column"):
        train_baseline(_rows(["train"]).drop(columns=["split"]), tmp_path, ExperimentConfig(), tmp_path / "out")
    with pytest.raises(RuntimeError, match="Null or empty"):
        train_baseline(_rows(["train", np.nan]), tmp_path, ExperimentConfig(), tmp_path / "out")
    with pytest.raises(RuntimeError, match="test"):
        train_baseline(_rows(["train", "test"]), tmp_path, ExperimentConfig(), tmp_path / "out")
    with pytest.raises(RuntimeError, match="Expected every row to belong to 'train'"):
        train_baseline(_rows(["train", "val"]), tmp_path, ExperimentConfig(), tmp_path / "out")
    assert not (tmp_path / "out" / "model.joblib").exists()


def test_calibrate_from_val_validates_actual_val_rows():
    cfg = ExperimentConfig()
    with pytest.raises(RuntimeError, match="Missing split column"):
        calibrate_from_val(_rows(["val"]).drop(columns=["split"]), cfg)
    with pytest.raises(RuntimeError, match="Null or empty"):
        calibrate_from_val(_rows(["val", None]), cfg)
    with pytest.raises(RuntimeError, match="test"):
        calibrate_from_val(_rows(["val", "test"]), cfg)
    with pytest.raises(RuntimeError, match="Expected every row to belong to 'val'"):
        calibrate_from_val(_rows(["val", "train"]), cfg)
    gate = calibrate_from_val(_rows(["val", "val"]), cfg)
    assert gate.fitted_on_split == "val"
