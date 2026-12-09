import argparse
import json
import zipfile
from pathlib import Path

from touchguard.cli import cmd_run_category
from touchguard.download import (
    extract_experiment_subset,
    inspect_zip,
    md5_file,
    validate_extract_reuse,
    verify_archive,
    write_extract_provenance,
)


def _tiny_zip(path: Path) -> Path:
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(
            "material_categories.json",
            json.dumps(
                [{"id": "000111", "id_short": "111", "top_category": "SynthMetal", "name_en": "SYNTH"}]
            ),
        )
        archive.writestr(
            "materials/material_000111/tactile_data/position_1/sensor_1/contact_frames/depth_0.1.png",
            b"\x89PNG\r\n\x1a\nnot-a-real-png",
        )
        archive.writestr("materials/material_000111/vision/material_image.JPG", b"skip-me")
        archive.writestr("force_data/position_1_sensor_1.txt", b"# synthetic force log\n")
        archive.writestr("../escape.txt", b"nope")
    return path


def test_inspect_zip_lists_catalog_and_skips_payload_read(tmp_path: Path):
    zpath = _tiny_zip(tmp_path / "rct_dataset.zip")
    listing = inspect_zip(zpath)
    assert listing["status"] == "OK"
    assert listing["catalog_members"] == ["material_categories.json"]
    assert listing["n_contact_image_members"] == 1
    assert listing["n_force_txt_members"] == 1
    assert "material_000111" in listing["material_dir_ids"]
    assert "1" in listing["sensor_ids_in_paths"]


def test_extract_keeps_catalog_and_contact_skips_vision(tmp_path: Path):
    zpath = _tiny_zip(tmp_path / "rct_dataset.zip")
    dest = tmp_path / "extracted"
    result = extract_experiment_subset(zpath, dest)
    assert result["status"] == "OK"
    assert (dest / "material_categories.json").is_file()
    assert (
        dest
        / "materials/material_000111/tactile_data/position_1/sensor_1/contact_frames/depth_0.1.png"
    ).is_file()
    assert not (dest / "materials/material_000111/vision/material_image.JPG").exists()
    assert not (tmp_path / "escape.txt").exists()


def test_verify_archive_mismatch_is_blocked(tmp_path: Path):
    zpath = _tiny_zip(tmp_path / "rct_dataset.zip")
    info = verify_archive(zpath, published_md5="deadbeef" * 4)
    assert info["status"] == "BLOCKED"
    assert info["published_md5_matched"] is False
    assert info["local_md5"]


def test_catalog_alone_is_not_official(tmp_path: Path):
    dest = tmp_path / "extracted"
    dest.mkdir()
    (dest / "material_categories.json").write_text("[]", encoding="utf-8")
    reuse = validate_extract_reuse(dest)
    assert reuse["status"] == "BLOCKED"
    assert reuse["official"] is False
    assert reuse["catalog_present"] is True
    assert "alone" in reuse["reason"]


def test_provenance_reuse_validates_files(tmp_path: Path):
    zpath = _tiny_zip(tmp_path / "rct_dataset.zip")
    dest = tmp_path / "extracted"
    extracted = extract_experiment_subset(zpath, dest)
    verify = verify_archive(zpath, published_md5=md5_file(zpath))
    provenance = write_extract_provenance(dest, verify, extracted)
    assert provenance["status"] == "OK"
    assert provenance["official"] is True
    reuse = validate_extract_reuse(dest, verify=verify)
    assert reuse["status"] == "OK"
    assert reuse["official"] is True

    (dest / "material_categories.json").write_text('[{"tampered": true}]', encoding="utf-8")
    reuse_bad = validate_extract_reuse(dest, verify=verify)
    assert reuse_bad["status"] == "BLOCKED"
    assert reuse_bad["official"] is False


def test_failed_verify_blocks_reuse_even_with_catalog(tmp_path: Path):
    zpath = _tiny_zip(tmp_path / "bad.zip")
    dest = tmp_path / "extracted"
    dest.mkdir()
    (dest / "material_categories.json").write_text("[]", encoding="utf-8")
    verify = verify_archive(zpath)
    assert verify["status"] == "BLOCKED"
    reuse = validate_extract_reuse(dest, verify=verify)
    assert reuse["status"] == "BLOCKED"
    assert reuse["official"] is False


def _category_ns(tmp_path: Path, extract_dir: Path, zip_path: str | None) -> argparse.Namespace:
    return argparse.Namespace(
        zip=zip_path,
        extract_dir=str(extract_dir),
        work=str(tmp_path / "work"),
        report=str(tmp_path / "report.md"),
        config=None,
        skip_corruptions=True,
        no_rerun=True,
    )


def test_run_category_bad_zip_with_existing_catalog_stops(synthetic_rct: Path, tmp_path: Path):
    zpath = _tiny_zip(tmp_path / "bad.zip")
    ns = _category_ns(tmp_path, synthetic_rct, str(zpath))
    assert cmd_run_category(ns) == 2
    work = tmp_path / "work"
    verify = json.loads((work / "archive_verify.json").read_text(encoding="utf-8"))
    assert verify["status"] == "BLOCKED"
    assert not (work / "inspect.json").exists()
    assert not (work / "manifest.csv").exists()
    assert not (work / "model" / "train_meta.json").exists()
    assert not (work / "eval" / "eval.json").exists()
    report = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert "BLOCKED" in report
    assert "not labelled official" in report
    assert "Official verified extract: False" in report


def test_run_category_catalog_without_provenance_is_blocked(
    synthetic_rct: Path, tmp_path: Path, monkeypatch
):
    monkeypatch.setattr("touchguard.cli.locate_archive_zip", lambda explicit=None: None)
    ns = _category_ns(tmp_path, synthetic_rct, None)
    assert cmd_run_category(ns) == 2
    work = tmp_path / "work"
    reuse = json.loads((work / "extract_provenance.json").read_text(encoding="utf-8"))
    assert reuse["status"] == "BLOCKED"
    assert reuse["official"] is False
    assert not (work / "inspect.json").exists()
    assert not (work / "manifest.csv").exists()
    report = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert "BLOCKED" in report
    assert "not labelled official" in report
