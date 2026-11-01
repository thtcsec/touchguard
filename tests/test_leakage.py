import pytest

from touchguard.splits import assert_no_test_in_fit


def test_fit_rejects_test_split():
    with pytest.raises(RuntimeError, match="test"):
        assert_no_test_in_fit({"train", "test"})


def test_train_and_val_allowed():
    assert_no_test_in_fit({"train"})
    assert_no_test_in_fit({"val"})
