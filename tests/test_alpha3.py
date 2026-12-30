from pathlib import Path
import numpy as np
import pandas as pd
import pytest

from touchguard.alpha3 import remove_sensor_span
from touchguard.alpha3_audit import audit
from touchguard.location import select, learn_ranker, menu
from touchguard.transfer13 import mapping


def test_geometry_selection_ignores_future_information():
    options = pd.DataFrame(dict(anchor=["a"]*3, candidate=list("bdc"),
                                distance=[4, 1, 1], relative=[1, .25, .25], gap=.4))
    beta = np.array([-1, 0, 0, 0, 0, 0])
    before = select(options, beta, .7)
    after = select(options.assign(label="Metal", change=[1, 0, -1], fused="Crafts"), beta, .7)
    assert list(before) == list(after) == [2]
    with pytest.raises(RuntimeError):
        learn_ranker(options.assign(split="val"), .7)


def test_menu_isolated_and_distinct():
    contacts = pd.DataFrame(dict(split="val", material_id="x", label="y",
        sensor_id=[1, 1, 1, 1, 1, 2], position_id=[1, 2, 3, 4, 5, 6],
        component_id=list("abbacd")), index=list("abcdef"))
    p = pd.DataFrame([dict(contact1_sequence_id="a", contact2_sequence_id="b")])
    xy = {key: np.array([i, 0]) for i, key in enumerate(contacts.index)}
    options = menu(contacts, p, xy)
    assert options.candidate.tolist() == ["b", "e"]
    del xy["e"]
    assert menu(contacts, p, xy).empty


def test_sensor_projection_ignores_target_statistics():
    x = np.array([[1., 2], [1., -2], [-1., 2], [-1., -2]])
    labels = np.array([0, 0, 1, 1])
    fitted, observed = remove_sensor_span(x, x[:1], labels)
    other, changed = remove_sensor_span(x, np.vstack([x[:1], [55., 9]]), labels)
    np.testing.assert_allclose(fitted, other)
    np.testing.assert_allclose(observed, changed[:1])
    np.testing.assert_allclose(fitted[:2].mean(0), fitted[2:].mean(0))


def test_transfer_mapping():
    assert mapping("wooden_spoon", "handle", "wood") == "Wood_Bamboo_Cork"
    assert mapping("tin_can", "body", "metal") is None
    assert mapping("tennis_ball", "body", "felt") is None


def test_alpha3_records():
    audit(Path("reports/v2-alpha3-evidence"))
