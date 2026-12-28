import json
from pathlib import Path

import numpy as np
import pytest

from touchguard.fusion_audit import evaluate, weighted_prediction


def test_weight_and_tie():
    a = np.array([[.9, .05, .05], [.25, .75, 0], [.4, .35, .25]])
    b = np.array([[.1, .6, .3], [.75, .25, 0], [.2, .3, .5]])
    assert weighted_prediction(a, b).tolist() == [0, 0, 2]
    assert weighted_prediction(b, a).tolist() == [0, 0, 2]


def test_published_validation():
    root = Path(__file__).resolve().parents[1]
    expected = json.loads((root / "docs/defense/fusion_validation.json").read_text(encoding="utf-8"))
    assert evaluate(root / "reports/final-research") == expected


def test_reject_other_split(tmp_path):
    (tmp_path / "probabilities_val.csv").write_text("sequence_id,split\nx,test\n")
    (tmp_path / "pairs_incumbent_val.csv").write_text("split\nval\n")
    with pytest.raises(ValueError, match="validation only"):
        evaluate(tmp_path)

def test_confidence_can_overturn_equal_mean():
    first = np.array([[.70, .25, .05]])
    second = np.array([[.01, .50, .49]])
    assert ((first + second) / 2).argmax() == 1
    assert weighted_prediction(first, second).item() == 0
