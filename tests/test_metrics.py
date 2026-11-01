from touchguard.metrics import selective_metrics, threshold_for_target_coverage


def test_zero_acceptance_risk_is_undefined():
    m = selective_metrics(
        y_true=["a", "b"],
        y_pred=["a", "a"],
        accepted=[False, False],
        is_clean=True,
    )
    assert m.n_accepted == 0
    assert m.coverage == 0.0
    assert m.selective_risk is None
    assert m.n_correct_accepted is None
    assert m.clean_rejection_rate == 1.0
    assert "undefined" in m.note


def test_selective_risk_is_error_among_accepted():
    m = selective_metrics(
        y_true=["a", "a", "b", "b"],
        y_pred=["a", "b", "b", "a"],
        accepted=[True, True, True, False],
        is_clean=True,
        labels=["a", "b"],
    )
    assert m.n_accepted == 3
    assert m.n_correct_accepted == 2
    assert abs(m.selective_risk - (1 / 3)) < 1e-9
    assert abs(m.coverage - 0.75) < 1e-9
    assert m.ungated_accuracy is not None
    assert m.ungated_macro_f1 is not None


def test_mixed_string_and_int_labels():
    m = selective_metrics(
        y_true=[1, 2],
        y_pred=["1", "2"],
        accepted=[True, True],
        labels=["1", "2"],
    )
    assert m.ungated_accuracy == 1.0
    assert m.selective_risk == 0.0


def test_threshold_targets_coverage():
    conf = [0.9, 0.8, 0.7, 0.6, 0.5]
    t = threshold_for_target_coverage(conf, 0.6)
    accepted = [c >= t for c in conf]
    assert sum(accepted) / len(conf) >= 0.6
