from pathlib import Path

from touchguard.cli import (
    cmd_calibrate,
    cmd_evaluate,
    cmd_manifest,
    cmd_report,
    cmd_split,
    cmd_train,
)
import argparse


def test_category_pipeline_on_synthetic(synthetic_rct: Path, tmp_path: Path):
    work = tmp_path / "work"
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
    assert (
        cmd_evaluate(
            argparse.Namespace(
                **{**vars(ns), "out": str(work / "eval"), "gates": str(work / "gates")}
            )
        )
        == 0
    )
    assert cmd_report(argparse.Namespace(eval=str(work / "eval"), out=str(work))) == 0
    gate = (work / "gates" / "gate.json").read_text(encoding="utf-8")
    assert "labelled_coverage_based_comparator" in gate
    assert "deployment_readiness" in gate
    eval_text = (work / "eval" / "eval.json").read_text(encoding="utf-8")
    assert "matched_coverage_clean" in eval_text
    assert "does not test unseen-material" in eval_text
