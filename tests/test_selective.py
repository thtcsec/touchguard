import numpy as np
import pandas as pd
import pytest

from touchguard.selective import SIGNALS, choose, episode_features, evaluate, fit_gate, top_k


def sample():
    x = pd.DataFrame({key: np.arange(6) for key in SIGNALS})
    return x.assign(episode_id=list("abcdef"), material_id=list("aabbcc"), fold=[1,1,2,2,3,3],
                    split="train", change=[1,-1,0,-1,0,1])


def test_validation_never_used_by_gate():
    with pytest.raises(RuntimeError):
        fit_gate(sample().assign(split="val"))
    with pytest.raises(ValueError):
        fit_gate(sample().assign(fold=range(6)))


def test_future_contact_cannot_change_request():
    held = pd.DataFrame({"material_id": ["c", "c"], "label": ["A", "A"]}, index=["x", "y"])
    pair = pd.DataFrame([dict(episode_id="e", contact1_sequence_id="x",
                              contact2_sequence_id="y", label="A", material_id="c")])
    model = fit_gate(sample())
    choices = []
    for second in ([0, 2], [2, 0]):
        scored = (np.array(["A", "B"]), sample()[SIGNALS].iloc[:2],
                  np.array([[0, 1], second]), None)
        obs = episode_features(held, pair, scored)
        choices.append((obs.change.iloc[0], choose(model, obs)[0][0]))
    assert choices[0][0] != choices[1][0]
    assert choices[0][1] == choices[1][1]


def test_exact_cost_and_budget_ties():
    class Mock:
        def predict(self, x):
            return np.array([.05, .051])

    assert choose(Mock(), sample().iloc[:2])[1].tolist() == [False, True]
    assert top_k([1, 1, 1], 2).tolist() == [True, True, False]
    assert not top_k([1, 2], 0).any()
    with pytest.raises(ValueError):
        choose(Mock(), sample(), float("nan"))


def test_net_uses_all_pairs_and_charges_even_when_unchanged():
    x = sample().assign(label="A", request=[True, False, True, False, False, False],
                        estimate=0., train_margin=False)
    d = evaluate(x)["policies"]
    assert d["selective"]["net"] == pytest.approx(.9 / 6)
    assert d["always"]["net"] == pytest.approx(-.05)
    assert d["never"]["ci95"] == [0, 0]
    assert d["matched_margin"]["requests"] == 2
