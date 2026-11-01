import pandas as pd
import pytest

from touchguard.splits import build_duplicate_components, make_sequence_split


def _rows(items: list[dict]) -> pd.DataFrame:
    base = {
        "material_id": "m1",
        "sensor_id": "1",
        "position_id": "1",
        "frame_index": 0,
        "category": None,
        "layout": "synthetic",
    }
    out = []
    for i, item in enumerate(items):
        row = dict(base)
        row.update(item)
        row.setdefault("relative_image_path", f"frame_{i}.png")
        row["category"] = row["label"]
        out.append(row)
    return pd.DataFrame(out)


def test_duplicate_linked_sequences_stay_together():
    df = _rows(
        [
            {"sequence_id": "A", "label": "metal", "md5": "aaa"},
            {"sequence_id": "B", "label": "metal", "md5": "aaa"},
            {"sequence_id": "C", "label": "paper", "md5": "ccc"},
            {"sequence_id": "D", "label": "paper", "md5": "ddd"},
            {"sequence_id": "E", "label": "paper", "md5": "eee"},
            {"sequence_id": "F", "label": "metal", "md5": "fff"},
        ]
    )
    split_df, audit = make_sequence_split(df, seed=42, train_frac=0.6, val_frac=0.2)
    splits = split_df.groupby("sequence_id")["split"].nunique()
    assert (splits == 1).all()
    a_split = split_df.loc[split_df["sequence_id"] == "A", "split"].iloc[0]
    b_split = split_df.loc[split_df["sequence_id"] == "B", "split"].iloc[0]
    assert a_split == b_split
    assert split_df.loc[split_df["sequence_id"] == "A", "component_id"].iloc[0] == split_df.loc[
        split_df["sequence_id"] == "B", "component_id"
    ].iloc[0]
    assert audit["blocked_for_duplicate_leakage"] is False
    assert audit["blocked_for_component_overlap"] is False
    assert audit["n_linked_components"] == 1


def test_transitive_links_stay_together():
    df = _rows(
        [
            {"sequence_id": "A", "label": "metal", "md5": "ab"},
            {"sequence_id": "B", "label": "metal", "md5": "ab"},
            {"sequence_id": "B", "label": "metal", "md5": "bc", "relative_image_path": "b2.png", "frame_index": 1},
            {"sequence_id": "C", "label": "metal", "md5": "bc"},
            {"sequence_id": "D", "label": "paper", "md5": "d1"},
            {"sequence_id": "E", "label": "paper", "md5": "e1"},
            {"sequence_id": "F", "label": "paper", "md5": "f1"},
        ]
    )
    split_df, audit = make_sequence_split(df, seed=42, train_frac=0.6, val_frac=0.2)
    group = split_df.loc[split_df["sequence_id"].isin(["A", "B", "C"])]
    assert group["split"].nunique() == 1
    assert group["component_id"].nunique() == 1
    linked = audit["linked_components"]
    assert len(linked) == 1
    assert linked[0]["sequences"] == ["A", "B", "C"]
    assert audit["blocked_for_duplicate_leakage"] is False


def test_component_ids_are_deterministic_under_row_reorder():
    df = _rows(
        [
            {"sequence_id": "A", "label": "metal", "md5": "dup"},
            {"sequence_id": "B", "label": "metal", "md5": "dup"},
            {"sequence_id": "C", "label": "paper", "md5": "c"},
            {"sequence_id": "D", "label": "paper", "md5": "d"},
            {"sequence_id": "E", "label": "paper", "md5": "e"},
        ]
    )
    first, audit_a = make_sequence_split(df, seed=42, train_frac=0.6, val_frac=0.2)
    shuffled = df.sample(frac=1.0, random_state=7).reset_index(drop=True)
    second, audit_b = make_sequence_split(shuffled, seed=42, train_frac=0.6, val_frac=0.2)
    map_a = first.drop_duplicates("sequence_id").set_index("sequence_id")[["component_id", "split"]].sort_index()
    map_b = second.drop_duplicates("sequence_id").set_index("sequence_id")[["component_id", "split"]].sort_index()
    pd.testing.assert_frame_equal(map_a, map_b)
    assert audit_a["linked_components"] == audit_b["linked_components"]


def test_conflicting_component_labels_fail_explicitly():
    df = _rows(
        [
            {"sequence_id": "A", "label": "metal", "md5": "same"},
            {"sequence_id": "B", "label": "paper", "md5": "same"},
        ]
    )
    with pytest.raises(RuntimeError, match="conflicting category labels"):
        build_duplicate_components(df)
    with pytest.raises(RuntimeError, match="conflicting category labels"):
        make_sequence_split(df, seed=42, train_frac=0.6, val_frac=0.2)


def test_unlinked_sequences_remain_separate_components():
    df = _rows(
        [
            {"sequence_id": "A", "label": "metal", "md5": "a"},
            {"sequence_id": "B", "label": "metal", "md5": "b"},
            {"sequence_id": "C", "label": "paper", "md5": "c"},
            {"sequence_id": "D", "label": "paper", "md5": "d"},
            {"sequence_id": "E", "label": "paper", "md5": "e"},
        ]
    )
    components = build_duplicate_components(df)
    assert all(c["n_sequences"] == 1 for c in components)
    split_df, audit = make_sequence_split(df, seed=42, train_frac=0.6, val_frac=0.2)
    assert audit["n_linked_components"] == 0
    assert audit["n_components"] == 5
    assert split_df["sequence_id"].nunique() == 5
    assert audit["blocked_for_duplicate_leakage"] is False
