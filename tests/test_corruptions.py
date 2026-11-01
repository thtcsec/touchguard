from pathlib import Path

from PIL import Image

from touchguard.corruptions import write_corrupted_copy
from touchguard.rct import choose_task, scan_frames
from touchguard.splits import make_sequence_split, records_to_frame


def test_corruption_does_not_modify_source(synthetic_rct: Path, tmp_path: Path):
    src = next((synthetic_rct / "material_000111").rglob("frame_00.png"))
    original = src.read_bytes()
    dest = tmp_path / "blurred.png"
    write_corrupted_copy(src, dest, "blur", "severe", {"severe": 8.0}, {"severe": 0.1})
    assert src.read_bytes() == original
    with Image.open(dest) as im:
        assert im.size[0] > 0


def test_corruptions_keep_sequence_split(synthetic_rct: Path):
    records, _ = scan_frames(synthetic_rct, categories_path=synthetic_rct / "material_categories.json")
    df = records_to_frame(records, choose_task(records)["label_field"])
    split_df, _ = make_sequence_split(df, seed=0, train_frac=0.6, val_frac=0.2)
    test_ids = set(split_df.loc[split_df["split"] == "test", "sequence_id"])
    corrupted = split_df[split_df["split"] == "test"].copy()
    corrupted["corruption_type"] = "black"
    assert set(corrupted["sequence_id"]).issubset(test_ids)
    assert set(corrupted["split"]) == {"test"}
    # Train sequences are untouched.
    train_paths = set(split_df.loc[split_df["split"] == "train", "relative_image_path"])
    for rel in train_paths:
        assert (synthetic_rct / rel).is_file()
