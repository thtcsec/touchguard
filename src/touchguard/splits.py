from __future__ import annotations

import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import pandas as pd

from touchguard.rct import FrameRecord


FORBIDDEN_FEATURE_COLUMNS = {
    "relative_image_path",
    "material_id",
    "sequence_id",
    "category",
    "position_id",
    "sensor_id",
    "layout",
}


def records_to_frame(records: list[FrameRecord], label_field: str) -> pd.DataFrame:
    rows = []
    for r in records:
        label = getattr(r, label_field)
        if label is None or str(label) == "":
            continue
        rows.append(
            {
                "relative_image_path": r.relative_image_path,
                "category": r.category,
                "material_id": r.material_id,
                "sensor_id": r.sensor_id,
                "sequence_id": r.sequence_id,
                "frame_index": r.frame_index,
                "position_id": r.position_id,
                "depth_mm": r.depth_mm,
                "force_abs_fz": r.force_abs_fz,
                "layout": r.layout,
                "md5": r.md5,
                "label": str(label),
            }
        )
    if not rows:
        raise ValueError(f"No labeled rows for field {label_field}")
    return pd.DataFrame(rows)


def _assign_sequences(
    seq_ids: list[str],
    seq_labels: dict[str, str],
    seed: int,
    train_frac: float,
    val_frac: float,
) -> dict[str, str]:
    """Sequence-disjoint split. Stratify by label when every class has >=3 sequences."""
    rng = random.Random(seed)
    by_label: dict[str, list[str]] = defaultdict(list)
    for sid in seq_ids:
        by_label[seq_labels[sid]].append(sid)

    assignment: dict[str, str] = {}
    counts = Counter()

    def take(pool: list[str], n: int, split_name: str) -> None:
        for sid in pool[:n]:
            assignment[sid] = split_name
            counts[split_name] += 1

    # Stratify by label whenever possible so rare classes are not dropped.
    groups = list(by_label.values()) if by_label else [list(seq_ids)]
    for group in groups:
        group = list(group)
        rng.shuffle(group)
        n = len(group)
        if n == 1:
            assignment[group[0]] = "train"
            counts["train"] += 1
            continue
        if n == 2:
            assignment[group[0]] = "train"
            assignment[group[1]] = "val"
            counts["train"] += 1
            counts["val"] += 1
            continue
        n_test = max(1, int(round((1.0 - train_frac - val_frac) * n)))
        n_val = max(1, int(round(val_frac * n)))
        n_train = n - n_test - n_val
        if n_train < 1:
            n_train = 1
            n_val = max(1, n - n_train - n_test)
        take(group, n_train, "train")
        take(group[n_train:], n_val, "val")
        for sid in group[n_train + n_val :]:
            assignment[sid] = "test"
            counts["test"] += 1
    return assignment


def make_sequence_split(
    df: pd.DataFrame,
    seed: int,
    train_frac: float,
    val_frac: float,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    seq_labels = (
        df.groupby("sequence_id")["label"].agg(lambda s: s.iloc[0]).to_dict()
    )
    seq_ids = sorted(seq_labels)
    assignment = _assign_sequences(seq_ids, seq_labels, seed, train_frac, val_frac)
    out = df.copy()
    out["split"] = out["sequence_id"].map(assignment)
    if out["split"].isna().any():
        missing = out.loc[out["split"].isna(), "sequence_id"].unique().tolist()
        raise RuntimeError(f"Unassigned sequences: {missing}")
    audit = audit_splits(out, seed)
    return out, audit


def make_sensor_holdout_split(
    df: pd.DataFrame,
    seed: int,
    holdout_sensor: str,
    train_frac: float,
    val_frac: float,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Test is entirely the held-out sensor. Val is drawn only from other sensors."""
    holdout = str(holdout_sensor)
    test_seq = sorted(df.loc[df["sensor_id"].astype(str) == holdout, "sequence_id"].unique())
    rest = df.loc[df["sensor_id"].astype(str) != holdout].copy()
    if rest.empty or not test_seq:
        raise ValueError(f"Sensor holdout {holdout} is not feasible with the current rows")
    inner, inner_audit = make_sequence_split(rest, seed, train_frac / (train_frac + val_frac), val_frac / (train_frac + val_frac))
    out = df.copy()
    mapping = dict(zip(inner["sequence_id"], inner["split"]))
    out["split"] = out["sequence_id"].map(mapping)
    out.loc[out["sequence_id"].isin(test_seq), "split"] = "test"
    if (out.loc[out["split"] == "test", "sensor_id"].astype(str) != holdout).any():
        raise RuntimeError("Sensor holdout leaked non-holdout sequences into test")
    if (out.loc[out["split"] != "test", "sensor_id"].astype(str) == holdout).any():
        raise RuntimeError("Held-out sensor leaked into train/val")
    audit = audit_splits(out, seed)
    audit["holdout_sensor"] = holdout
    audit["inner_train_val"] = inner_audit
    return out, audit


def audit_splits(df: pd.DataFrame, seed: int) -> dict[str, Any]:
    by_split = {s: set(df.loc[df["split"] == s, "sequence_id"]) for s in ("train", "val", "test")}
    overlap = {
        "train_val": sorted(by_split["train"] & by_split["val"]),
        "train_test": sorted(by_split["train"] & by_split["test"]),
        "val_test": sorted(by_split["val"] & by_split["test"]),
    }
    if any(overlap.values()):
        raise RuntimeError(f"Sequence overlap across splits: {overlap}")

    def counts(split: str) -> dict[str, Any]:
        sub = df[df["split"] == split]
        return {
            "n_frames": int(len(sub)),
            "n_sequences": int(sub["sequence_id"].nunique()),
            "n_materials": int(sub["material_id"].nunique()),
            "n_sensors": int(sub["sensor_id"].nunique()),
            "n_labels": int(sub["label"].nunique()),
            "frames_per_label": sub.groupby("label").size().astype(int).to_dict(),
            "sequences_per_label": sub.groupby("label")["sequence_id"].nunique().astype(int).to_dict(),
            "sensors": sorted(sub["sensor_id"].astype(str).unique().tolist()),
        }

    dup_groups = _cross_split_duplicates(df)
    materials = {s: set(df.loc[df["split"] == s, "material_id"].astype(str)) for s in ("train", "val", "test")}
    shared_materials = {
        "train_val": sorted(materials["train"] & materials["val"]),
        "train_test": sorted(materials["train"] & materials["test"]),
        "val_test": sorted(materials["val"] & materials["test"]),
        "all_three": sorted(materials["train"] & materials["val"] & materials["test"]),
    }
    return {
        "seed": seed,
        "unit": "contact_sequence",
        "overlap": overlap,
        "train": counts("train"),
        "val": counts("val"),
        "test": counts("test"),
        "cross_split_md5_duplicates": dup_groups,
        "blocked_for_duplicate_leakage": bool(dup_groups),
        "materials_shared_across_splits": shared_materials,
        "n_materials_in_more_than_one_split": len(
            (materials["train"] & materials["val"])
            | (materials["train"] & materials["test"])
            | (materials["val"] & materials["test"])
        ),
        "unseen_material_generalization": False,
        "unseen_material_note": (
            "Sequence-disjoint splits may place the same material in train, val, and test. "
            "This experiment does not test unseen-material generalization."
        ),
    }


def _cross_split_duplicates(df: pd.DataFrame) -> list[dict[str, Any]]:
    if "md5" not in df.columns or df["md5"].isna().all():
        return []
    groups = []
    for md5, sub in df.dropna(subset=["md5"]).groupby("md5"):
        splits = sorted(sub["split"].unique().tolist())
        if len(splits) > 1:
            groups.append(
                {
                    "md5": md5,
                    "splits": splits,
                    "paths": sub["relative_image_path"].tolist(),
                    "sequences": sorted(sub["sequence_id"].unique().tolist()),
                }
            )
    return groups


STRING_COLS = (
    "relative_image_path",
    "category",
    "material_id",
    "sensor_id",
    "sequence_id",
    "position_id",
    "layout",
    "md5",
    "label",
    "split",
)


def read_table(path: Path) -> pd.DataFrame:
    header = pd.read_csv(path, nrows=0)
    dtype = {c: "string" for c in STRING_COLS if c in header.columns}
    df = pd.read_csv(path, dtype=dtype)
    for col in STRING_COLS:
        if col in df.columns:
            df[col] = df[col].apply(lambda v: None if pd.isna(v) else str(v))
    return df


def write_split_tables(df: pd.DataFrame, out_dir: Path, audit: dict[str, Any]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_dir / "all.csv", index=False)
    for split in ("train", "val", "test"):
        df[df["split"] == split].to_csv(out_dir / f"{split}.csv", index=False)
    (out_dir / "audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")


def _normalize_split_label(value: Any) -> str | None:
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    text = str(value).strip()
    if text == "" or text.lower() in {"nan", "none", "<na>", "nat", "null"}:
        return None
    return text


def assert_no_test_in_fit(used_splits: set[str]) -> None:
    if "test" in used_splits:
        raise RuntimeError("Attempted to fit preprocessing, model, or thresholds on test data")


def assert_fit_split(df: pd.DataFrame, expected_split: str) -> None:
    """Require every input row to belong to a single expected split. Missing/null/mixed values fail."""
    if "split" not in df.columns:
        raise RuntimeError(
            f"Missing split column; refusing to fit on rows not verified as '{expected_split}'"
        )
    normalized = df["split"].map(_normalize_split_label)
    if bool(normalized.isna().any()):
        raise RuntimeError(
            f"Null or empty split values present; refusing to fit on unverified '{expected_split}' rows"
        )
    used = {str(v) for v in normalized.tolist()}
    assert_no_test_in_fit(used)
    if used != {expected_split}:
        raise RuntimeError(
            f"Expected every row to belong to '{expected_split}' split, found {sorted(used)}"
        )
