from pathlib import Path

from touchguard.rct import choose_task, scan_frames, select_adequate_categories
from touchguard.splits import make_sequence_split, records_to_frame


def test_no_sequence_overlap(synthetic_rct: Path):
    records, _ = scan_frames(synthetic_rct, categories_path=synthetic_rct / "material_categories.json")
    task = choose_task(records, min_frames_per_sequence=4)
    assert task["name"] == "category"
    df = records_to_frame(records, task["label_field"])
    split_df, audit = make_sequence_split(df, seed=42, train_frac=0.6, val_frac=0.2)
    sets = {s: set(split_df.loc[split_df["split"] == s, "sequence_id"]) for s in ("train", "val", "test")}
    assert not (sets["train"] & sets["val"])
    assert not (sets["train"] & sets["test"])
    assert not (sets["val"] & sets["test"])
    assert audit["overlap"] == {"train_val": [], "train_test": [], "val_test": []}
    # All frames of a sequence share a split.
    for _, sub in split_df.groupby("sequence_id"):
        assert sub["split"].nunique() == 1
    assert audit["unseen_material_generalization"] is False
    assert audit["n_materials_in_more_than_one_split"] >= 1


def test_sparse_category_is_disclosed(synthetic_rct: Path):
    records, _ = scan_frames(synthetic_rct, categories_path=synthetic_rct / "material_categories.json")
    # Raise the material bar so both fixture classes would still pass; then
    # require an impossible sequence count to force exclusion.
    selected = select_adequate_categories(records, min_sequences_per_class=10_000)
    assert selected["included_categories"] == []
    assert selected["excluded_categories"]


def test_choose_position_when_categories_missing(synthetic_rct: Path):
    records, _ = scan_frames(synthetic_rct, categories_path=None)
    task = choose_task(records, min_frames_per_sequence=4)
    assert task["name"] == "contact_position"
    assert task["label_field"] == "position_id"
