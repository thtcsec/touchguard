from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image

from touchguard.cli import cmd_calibrate, cmd_manifest, cmd_split, cmd_train
from touchguard.infer import infer_sequence, render_report_html
from touchguard.sequence_io import load_sequence_folder


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _train_frozen(synthetic_rct: Path, work: Path) -> argparse.Namespace:
    ns = argparse.Namespace(
        root=str(synthetic_rct),
        categories=str(synthetic_rct / "material_categories.json"),
        config=None,
        min_frames=4,
        out=str(work / "manifest.csv"),
        manifest=str(work / "manifest.csv"),
        out_dir=str(work / "splits"),
        splits=str(work / "splits"),
        model=str(work / "model"),
        gates=str(work / "gates"),
        skip_corruptions=True,
        sensor_holdout=None,
        sensor_holdout_note=None,
        eval=str(work / "eval"),
    )
    assert cmd_manifest(ns) == 0
    assert cmd_split(ns) == 0
    assert cmd_train(argparse.Namespace(**{**vars(ns), "out": str(work / "model")})) == 0
    assert cmd_calibrate(argparse.Namespace(**{**vars(ns), "out": str(work / "gates")})) == 0
    return ns


def _one_sequence(synthetic_rct: Path) -> Path:
    return synthetic_rct / "material_000111" / "tactile_data" / "position_1" / "sensor_1"


def test_empty_input_is_input_error(tmp_path: Path, synthetic_rct: Path):
    ns = _train_frozen(synthetic_rct, tmp_path / "work")
    empty = tmp_path / "empty"
    empty.mkdir()
    payload = infer_sequence(empty, Path(ns.model), Path(ns.gates), out_dir=tmp_path / "out_empty")
    assert payload["decision"] == "INPUT_ERROR"
    assert payload["prediction"] is None
    assert "empty_input" in payload["reason_codes"]


def test_unreadable_input_is_input_error(tmp_path: Path, synthetic_rct: Path):
    ns = _train_frozen(synthetic_rct, tmp_path / "work")
    bad = tmp_path / "bad"
    bad.mkdir()
    for i in range(4):
        (bad / f"{i}.png").write_bytes(b"not-an-image")
    payload = infer_sequence(bad, Path(ns.model), Path(ns.gates), out_dir=tmp_path / "out_bad")
    assert payload["decision"] == "INPUT_ERROR"
    assert payload["prediction"] is None
    assert any(code in {"unreadable_frames", "invalid_dimensions"} for code in payload["reason_codes"])


def test_multi_sequence_rejected(tmp_path: Path, synthetic_rct: Path):
    ns = _train_frozen(synthetic_rct, tmp_path / "work")
    loaded = load_sequence_folder(synthetic_rct)
    assert loaded.ok is False
    assert "multi_sequence" in loaded.reason_codes
    payload = infer_sequence(synthetic_rct, Path(ns.model), Path(ns.gates), out_dir=tmp_path / "out_multi")
    assert payload["decision"] == "INPUT_ERROR"
    assert payload["prediction"] is None
    assert "multi_sequence" in payload["reason_codes"]


def test_ground_truth_does_not_affect_decision(tmp_path: Path, synthetic_rct: Path):
    ns = _train_frozen(synthetic_rct, tmp_path / "work")
    seq = _one_sequence(synthetic_rct)
    other_cat = tmp_path / "other_categories.json"
    other_cat.write_text(
        json.dumps(
            [{"id": "000111", "id_short": "111", "top_category": "InventedLabel", "name_en": "SYNTHETIC"}]
        ),
        encoding="utf-8",
    )
    a = infer_sequence(
        seq,
        Path(ns.model),
        Path(ns.gates),
        categories_path=synthetic_rct / "material_categories.json",
    )
    b = infer_sequence(seq, Path(ns.model), Path(ns.gates), categories_path=other_cat)
    assert a["prediction"] == b["prediction"]
    assert a["decision"] == b["decision"]
    assert a["confidence"] == b["confidence"]
    assert a["reason_codes"] == b["reason_codes"]
    assert a["retrospective_reference"]["used_for_decision"] is False
    assert b["retrospective_reference"]["known_category"] == "InventedLabel"
    assert a["retrospective_reference"]["known_category"] != b["retrospective_reference"]["known_category"]


def test_frozen_threshold_and_preprocessing(tmp_path: Path, synthetic_rct: Path):
    ns = _train_frozen(synthetic_rct, tmp_path / "work")
    gate_path = Path(ns.gates) / "gate.json"
    raw = json.loads(gate_path.read_text(encoding="utf-8"))
    raw["confidence_threshold"] = 0.999
    gate_path.write_text(json.dumps(raw), encoding="utf-8")
    meta = json.loads((Path(ns.model) / "train_meta.json").read_text(encoding="utf-8"))
    payload = infer_sequence(_one_sequence(synthetic_rct), Path(ns.model), Path(ns.gates))
    assert payload["frozen_threshold"] == 0.999
    assert payload["artifacts"]["image_size"] == meta["image_size"] == 24
    assert payload["decision"] in {"REACQUIRE", "PREDICT"}
    if payload["confidence"] is not None and payload["confidence"] < 0.999:
        assert payload["decision"] == "REACQUIRE"
        assert "below_confidence_threshold" in payload["reason_codes"]


def test_input_files_unchanged_and_json_html_agree(tmp_path: Path, synthetic_rct: Path):
    ns = _train_frozen(synthetic_rct, tmp_path / "work")
    seq = _one_sequence(synthetic_rct)
    before = {p.name: _sha(p) for p in seq.iterdir() if p.is_file()}
    out = tmp_path / "out_ok"
    payload = infer_sequence(seq, Path(ns.model), Path(ns.gates), out_dir=out)
    after = {p.name: _sha(p) for p in seq.iterdir() if p.is_file()}
    assert before == after
    assert payload["input"]["raw_inputs_modified"] is False
    saved = json.loads((out / "decision.json").read_text(encoding="utf-8"))
    html = (out / "report.html").read_text(encoding="utf-8")
    assert saved["decision"] == payload["decision"]
    assert saved["prediction"] == payload["prediction"]
    assert saved["frozen_threshold"] == payload["frozen_threshold"]
    assert payload["decision"] in html
    if payload["prediction"]:
        assert str(payload["prediction"]) in html
    assert "not a calibrated probability" in html.lower() or "not a calibrated" in html
    rebuilt = render_report_html(saved)
    assert payload["decision"] in rebuilt


def test_filename_not_used_as_label(tmp_path: Path, synthetic_rct: Path):
    ns = _train_frozen(synthetic_rct, tmp_path / "work")
    src = _one_sequence(synthetic_rct)
    original = infer_sequence(src, Path(ns.model), Path(ns.gates))
    dest = tmp_path / "Crafts"
    dest.mkdir()
    for i, path in enumerate(sorted(src.glob("*.png"))):
        Image.open(path).save(dest / f"{i}.png")
    payload = infer_sequence(dest, Path(ns.model), Path(ns.gates))
    assert payload["decision"] != "INPUT_ERROR"
    assert payload["prediction"] == original["prediction"]
    assert payload["prediction"] in {"SynthMetal", "SynthPaper"}
    assert payload["retrospective_reference"]["known_category"] == "NOT PROVIDED"
