from pathlib import Path

import pytest

from touchguard.demo_catalog import PathEscapeError, assert_under_root, resolve_example_dir


def test_path_cannot_escape_configured_root(tmp_path: Path):
    root = tmp_path / "examples"
    outside = tmp_path / "secret"
    root.mkdir()
    outside.mkdir()
    (outside / "note.txt").write_text("nope", encoding="utf-8")
    with pytest.raises(PathEscapeError):
        assert_under_root(outside, root)
    with pytest.raises(PathEscapeError):
        resolve_example_dir("0700050__p2__s2/../../secret", root)
    with pytest.raises(PathEscapeError):
        resolve_example_dir("..__p1__s1", root)
    with pytest.raises(PathEscapeError):
        resolve_example_dir("0700050__p2__s2\\..\\..\\secret", root)


def test_sequence_id_must_match_pattern(tmp_path: Path):
    root = tmp_path / "examples"
    root.mkdir()
    with pytest.raises(PathEscapeError):
        resolve_example_dir("/etc/passwd", root)
    with pytest.raises(PathEscapeError):
        resolve_example_dir("not-a-sequence", root)
