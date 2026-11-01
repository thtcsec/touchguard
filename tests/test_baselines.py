from touchguard.baselines import class_balanced_random_reference, majority_class_reference


def test_majority_class_uses_train_labels_only():
    result = majority_class_reference(
        train_labels=["paper", "paper", "metal"],
        eval_labels=["metal", "paper", "metal"],
        classes=["paper", "metal"],
    )
    assert result["majority_class"] == "paper"
    assert result["fitted_on"] == "train_labels_only"
    assert abs(result["accuracy"] - (1 / 3)) < 1e-9


def test_balanced_random_expected_accuracy():
    result = class_balanced_random_reference(
        eval_labels=["a", "b", "c", "a"],
        classes=["a", "b", "c"],
        seed=0,
        n_trials=50,
    )
    assert abs(result["expected_accuracy"] - (1 / 3)) < 1e-9
    assert result["n_eval"] == 4
    assert 0.0 <= result["mean_accuracy"] <= 1.0
