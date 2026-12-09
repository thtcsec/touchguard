from pathlib import Path

import pytest

from touchguard.infer import infer_sequence

REPO = Path(__file__).resolve().parents[1]
MODEL = REPO / "reports" / "category" / "model"
GATES = REPO / "reports" / "category" / "gates"
EVAL = REPO / "reports" / "category" / "eval" / "eval.json"
DATA = REPO / "data" / "rct" / "rct_dataset"
BLACK = REPO / "reports" / "category" / "eval" / "corruption_files" / "black" / "severe"
CATS = DATA / "material_categories.json"

pytestmark = pytest.mark.skipif(
    not (MODEL / "model.joblib").is_file(),
    reason="category model.joblib is not present",
)


def test_smoke_clean_accepted_illustration():
    payload = infer_sequence(
        DATA,
        MODEL,
        GATES,
        sequence_id="0700050__p2__s2",
        eval_path=EVAL,
        categories_path=CATS if CATS.is_file() else None,
    )
    assert payload["decision"] == "PREDICT"
    assert payload["prediction"] == "Plastic_Rubber"
    assert payload["confidence"] == pytest.approx(0.674706069752574, rel=1e-5)
    assert payload["frozen_threshold"] == pytest.approx(0.360006186645478)
    assert payload["experiment_context"]["ungated_accuracy"] == pytest.approx(0.5165745856353591)
    assert payload["retrospective_reference"]["used_for_decision"] is False


def test_smoke_low_confidence_illustration():
    payload = infer_sequence(
        DATA,
        MODEL,
        GATES,
        sequence_id="0700010__p1__s2",
        eval_path=EVAL,
        categories_path=CATS if CATS.is_file() else None,
    )
    assert payload["decision"] == "REACQUIRE"
    assert payload["prediction"] == "Metal"
    assert payload["confidence"] == pytest.approx(0.35809675557538867, rel=1e-5)
    assert "below_confidence_threshold" in payload["reason_codes"]
    assert payload["quality_fail"] in (None, "none")


def test_smoke_synthetic_black_illustration():
    if not BLACK.is_dir():
        pytest.skip("saved black corruption copy is not present")
    payload = infer_sequence(
        BLACK,
        MODEL,
        GATES,
        sequence_id="0700000__p2__s1",
        eval_path=EVAL,
    )
    assert payload["decision"] == "REACQUIRE"
    assert payload["quality_fail"] == "constant_or_black"
    assert "quality_constant_or_black" in payload["reason_codes"]
    assert payload["gate_views"]["B"]["accept"] is True
    assert payload["gate_views"]["C"]["accept"] is False
