import json
import zipfile
from pathlib import Path

from touchguard.download import extract_experiment_subset, inspect_zip, verify_archive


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
