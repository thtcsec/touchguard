"""RCT adapters based on inspected public files, not invented schemas.

Verified layouts
----------------
Archive / paper-code layout (from RCT `viz_depth_progression.py` and
`diagnose_rct_depth_signal.py`, accessed 2026-11-01):

    {root}/materials/material_{id}/
        vision/material_image.JPG|png
        frame/sensor_{S}.png
        tactile_data/position_{P}/sensor_{S}/contact_frames/depth_{x.x|x}.png

TVL overlay CSV (from `tvl_modifications.patch` RCTDataset):
    columns url, tactile, tactile_background, caption
    tactile path contains
    material_{id}/tactile_data/position_{P}/sensor_{S}/contact_frames/depth_{x.x}.png

Category labels (from `make_category_holdout_split.py`):
    material_categories.json entries with id, id_short, top_category

Website demo layout (GitHub `docs/static/data/material_0701420`, public):
    material_0701420/tactile_data/position_{P}/sensor_{S}/frame_{NN}.webp
    Depth/force are NOT in filenames; they are in the project-page DATA object
    copied from force_data/position_P_sensor_S.txt. Rest frames live under
    frame/sensor_{S}.webp and are excluded from contact-sequence classification.

Force files in the 9.23 GB Figshare zip were not opened. Force is therefore
attached only when a verified sidecar exists (website DATA object). The archive
adapter does not guess a .txt schema.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

MATERIAL_DIR_RE = re.compile(r"^material_(\d+)$")
POSITION_DIR_RE = re.compile(r"^position_(\d+)$")
SENSOR_DIR_RE = re.compile(r"^sensor_(\d+)$")
DEPTH_FILE_RE = re.compile(r"^depth_(\d+(?:\.\d+)?)\.(png|jpg|jpeg|webp)$", re.I)
FRAME_FILE_RE = re.compile(r"^frame_(\d+)\.(png|jpg|jpeg|webp)$", re.I)
ARCHIVE_TAC_RE = re.compile(
    r"material_(\d+)/tactile_data/position_(\d+)/sensor_(\d+)/contact_frames/depth_(\d+(?:\.\d+)?)\.(png|jpg|jpeg|webp)$",
    re.I,
)

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}


@dataclass
class FrameRecord:
    relative_image_path: str
    material_id: str
    sensor_id: str
    position_id: str
    sequence_id: str
    frame_index: int
    category: str | None
    depth_mm: float | None
    force_abs_fz: float | None
    layout: str
    md5: str | None = None


def md5_file(path: Path, chunk: int = 1 << 16) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        while True:
            block = f.read(chunk)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def load_categories(path: Path | None) -> dict[str, dict[str, str]]:
    """Map any of id / id_short / zero-padded forms to catalog fields."""
    if path is None or not path.is_file():
        return {}
    entries = json.loads(path.read_text(encoding="utf-8"))
    lookup: dict[str, dict[str, str]] = {}
    if not isinstance(entries, list):
        raise ValueError(f"material_categories.json must be a list, got {type(entries)}")
    for entry in entries:
        if not isinstance(entry, dict) or "top_category" not in entry:
            raise ValueError("material_categories.json entries must include top_category")
        info = {
            "top_category": str(entry["top_category"]),
            "name_en": str(entry.get("name_en") or ""),
            "id": str(entry.get("id") or ""),
            "id_short": str(entry.get("id_short") or ""),
        }
        for key in (entry.get("id"), entry.get("id_short")):
            if key:
                lookup[str(key)] = info
    return lookup


def lookup_category(material_id: str, catalog: dict[str, dict[str, str]]) -> str | None:
    candidates = [
        material_id,
        material_id.zfill(7),
        material_id.lstrip("0") or "0",
        (material_id.lstrip("0") or "0").zfill(6),
    ]
    for cand in candidates:
        if cand in catalog:
            return catalog[cand]["top_category"]
    return None


def find_extracted_root(dest: Path) -> Path:
    """Locate the RCT layout root under an extracted tree."""
    dest = dest.resolve()
    candidates = [dest, *sorted({p.parent for p in dest.rglob("material_categories.json")})]
    for parent in dest.rglob("material_*"):
        if parent.is_dir():
            candidates.append(parent.parent)
            if parent.parent.name.lower() == "materials":
                candidates.append(parent.parent.parent)
    seen: set[Path] = set()
    for cand in candidates:
        if cand in seen or not cand.is_dir():
            continue
        seen.add(cand)
        try:
            detect_layout(cand)
            return cand
        except FileNotFoundError:
            continue
    raise FileNotFoundError(f"No RCT layout detected under {dest}")


def detect_layout(root: Path) -> str:
    root = root.resolve()
    materials_dir = root / "materials"
    if materials_dir.is_dir() and any(materials_dir.glob("material_*")):
        sample = next(materials_dir.glob("material_*"))
        if (sample / "tactile_data").is_dir():
            return "archive"
    if any(root.glob("material_*")):
        sample = next(root.glob("material_*"))
        if (sample / "tactile_data").is_dir():
            contact = next((sample / "tactile_data").glob("position_*/sensor_*"), None)
            if contact is not None:
                if (contact / "contact_frames").is_dir():
                    return "archive_flat"
                if any(contact.glob("frame_*")):
                    return "website_demo"
                if any(contact.glob("depth_*")):
                    return "archive_flat"
    raise FileNotFoundError(
        f"No RCT layout detected under {root}. Expected materials/material_*/tactile_data "
        "or material_*/tactile_data."
    )


def _material_dirs(root: Path, layout: str) -> list[Path]:
    if layout == "archive":
        base = root / "materials"
    else:
        base = root
    dirs = sorted(p for p in base.iterdir() if p.is_dir() and MATERIAL_DIR_RE.match(p.name))
    if not dirs:
        raise FileNotFoundError(f"No material_* directories under {base}")
    return dirs


def _iter_contact_dirs(mat_dir: Path) -> Iterable[tuple[str, str, Path]]:
    tactile = mat_dir / "tactile_data"
    if not tactile.is_dir():
        return
    for pos_dir in sorted(p for p in tactile.iterdir() if p.is_dir() and POSITION_DIR_RE.match(p.name)):
        pos = POSITION_DIR_RE.match(pos_dir.name).group(1)
        for sens_dir in sorted(
            p for p in pos_dir.iterdir() if p.is_dir() and SENSOR_DIR_RE.match(p.name)
        ):
            sens = SENSOR_DIR_RE.match(sens_dir.name).group(1)
            yield pos, sens, sens_dir


def _load_force_sidecar(root: Path) -> dict[tuple[str, str, str], dict[str, list[float]]]:
    """Website demo sidecar: {material_id: {position: {sensor: {z, f}}}} or DATA-shaped."""
    candidates = [
        root / "force_depth.json",
        root / "demo_force_depth.json",
        root.parent / "force_depth.json",
    ]
    path = next((p for p in candidates if p.is_file()), None)
    if path is None:
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    out: dict[tuple[str, str, str], dict[str, list[float]]] = {}
    # Shape A: {"material_id": "0701420", "presses": {"1":{"1":{"z":[],"f":[]}}}}
    if "presses" in raw:
        mid = str(raw.get("material_id") or "")
        for pos, sensors in raw["presses"].items():
            for sens, payload in sensors.items():
                out[(mid, str(pos), str(sens))] = payload
        return out
    # Shape B: DATA object keyed by position -> sensor
    for pos, sensors in raw.items():
        if not isinstance(sensors, dict):
            continue
        for sens, payload in sensors.items():
            if isinstance(payload, dict) and "z" in payload:
                out[("", str(pos), str(sens))] = payload
    return out


def _sidecar_for(record_key: tuple[str, str, str], sidecar: dict) -> dict[str, list[float]] | None:
    mid, pos, sens = record_key
    if record_key in sidecar:
        return sidecar[record_key]
    if ("", pos, sens) in sidecar:
        return sidecar[("", pos, sens)]
    if (mid.lstrip("0") or "0", pos, sens) in sidecar:
        return sidecar[(mid.lstrip("0") or "0", pos, sens)]
    return None


def scan_frames(
    root: Path,
    *,
    categories_path: Path | None = None,
    compute_md5: bool = True,
    exclude_rest_frames: bool = True,
) -> tuple[list[FrameRecord], dict[str, Any]]:
    root = root.resolve()
    layout = detect_layout(root)
    catalog = load_categories(categories_path)
    sidecar = _load_force_sidecar(root)
    records: list[FrameRecord] = []
    rejected_ambiguous: list[str] = []

    for mat_dir in _material_dirs(root, layout):
        mid = MATERIAL_DIR_RE.match(mat_dir.name).group(1)
        category = lookup_category(mid, catalog)
        for pos, sens, sens_dir in _iter_contact_dirs(mat_dir):
            contact_dir = sens_dir / "contact_frames"
            search_dir = contact_dir if contact_dir.is_dir() else sens_dir
            files = sorted(
                p for p in search_dir.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES
            )
            parsed: list[tuple[int, float | None, Path]] = []
            for fpath in files:
                depth_m = DEPTH_FILE_RE.match(fpath.name)
                frame_m = FRAME_FILE_RE.match(fpath.name)
                if depth_m:
                    parsed.append((len(parsed), float(depth_m.group(1)), fpath))
                elif frame_m:
                    parsed.append((int(frame_m.group(1)), None, fpath))
                else:
                    rejected_ambiguous.append(str(fpath.relative_to(root)))
            if not parsed:
                continue
            # Archive depth files: sort by filename depth as stored. Website
            # frames: sort by frame index (docs: frame_00 = shallow).
            if all(item[1] is not None for item in parsed):
                parsed.sort(key=lambda item: item[2].name)
            else:
                parsed.sort(key=lambda item: item[0])

            seq_id = f"{mid}__p{pos}__s{sens}"
            force_payload = _sidecar_for((mid, pos, sens), sidecar)
            z_list = force_payload.get("z") if force_payload else None
            f_list = force_payload.get("f") if force_payload else None
            if force_payload and (z_list is None or f_list is None):
                rejected_ambiguous.append(f"force sidecar missing z/f for {seq_id}")
                z_list, f_list = None, None
            if z_list is not None and len(z_list) != len(parsed):
                # Do not silently zip mismatched force logs.
                z_list, f_list = None, None

            for order, (frame_idx, depth_from_name, fpath) in enumerate(parsed):
                depth = depth_from_name
                force = None
                if z_list is not None:
                    depth = float(z_list[order])
                    force = float(f_list[order]) if f_list is not None else None
                rel = fpath.relative_to(root).as_posix()
                records.append(
                    FrameRecord(
                        relative_image_path=rel,
                        material_id=mid,
                        sensor_id=sens,
                        position_id=pos,
                        sequence_id=seq_id,
                        frame_index=int(frame_idx if depth_from_name is None else order),
                        category=category,
                        depth_mm=depth,
                        force_abs_fz=force,
                        layout=layout,
                        md5=md5_file(fpath) if compute_md5 else None,
                    )
                )

    summary = {
        "root": str(root),
        "layout": layout,
        "n_frames": len(records),
        "n_sequences": len({r.sequence_id for r in records}),
        "n_materials": len({r.material_id for r in records}),
        "n_sensors": len({r.sensor_id for r in records}),
        "n_positions": len({r.position_id for r in records}),
        "categories_present": sorted({r.category for r in records if r.category}),
        "n_frames_with_category": sum(1 for r in records if r.category),
        "n_frames_with_force": sum(1 for r in records if r.force_abs_fz is not None),
        "n_frames_with_depth": sum(1 for r in records if r.depth_mm is not None),
        "categories_json": str(categories_path) if categories_path else None,
        "rejected_ambiguous_paths": rejected_ambiguous,
        "exclude_rest_frames": exclude_rest_frames,
    }
    return records, summary


def category_coverage(records: list[FrameRecord], min_frames_per_sequence: int = 4) -> dict[str, Any]:
    """Counts from verified catalog labels only. Never infers labels from filenames."""
    usable = _usable_sequences(records, min_frames_per_sequence)
    by_cat: dict[str, dict[str, set[str]]] = {}
    unlabeled_sequences = 0
    for seq in usable:
        cat = seq[0].category
        if not cat:
            unlabeled_sequences += 1
            continue
        slot = by_cat.setdefault(cat, {"materials": set(), "sequences": set(), "sensors": set()})
        slot["materials"].add(seq[0].material_id)
        slot["sequences"].add(seq[0].sequence_id)
        slot["sensors"].add(seq[0].sensor_id)
    return {
        "n_usable_sequences": len(usable),
        "n_unlabeled_sequences": unlabeled_sequences,
        "per_category": {
            cat: {
                "n_materials": len(vals["materials"]),
                "n_sequences": len(vals["sequences"]),
                "n_sensors": len(vals["sensors"]),
                "material_ids": sorted(vals["materials"]),
                "sensor_ids": sorted(vals["sensors"]),
            }
            for cat, vals in sorted(by_cat.items())
        },
    }


def select_adequate_categories(
    records: list[FrameRecord],
    *,
    min_frames_per_sequence: int = 4,
    min_sequences_per_class: int = 3,
    min_materials_per_class: int = 1,
) -> dict[str, Any]:
    """Keep classes with enough sequences for a three-way sequence split.

    Exclusions are disclosed. This is coverage filtering, not a learned gate.
    """
    coverage = category_coverage(records, min_frames_per_sequence)
    included: list[str] = []
    excluded: dict[str, str] = {}
    for cat, stats in coverage["per_category"].items():
        if stats["n_sequences"] < min_sequences_per_class:
            excluded[cat] = (
                f"{stats['n_sequences']} sequences < min_sequences_per_class={min_sequences_per_class}"
            )
            continue
        if stats["n_materials"] < min_materials_per_class:
            excluded[cat] = (
                f"{stats['n_materials']} materials < min_materials_per_class={min_materials_per_class}"
            )
            continue
        included.append(cat)
    kept = [r for r in records if r.category in included]
    return {
        "included_categories": included,
        "excluded_categories": excluded,
        "min_sequences_per_class": min_sequences_per_class,
        "min_materials_per_class": min_materials_per_class,
        "n_records_kept": len(kept),
        "n_records_dropped": len(records) - len(kept),
        "coverage": coverage,
        "records": kept,
    }


def choose_task(records: list[FrameRecord], min_frames_per_sequence: int = 4) -> dict[str, Any]:
    """Select a supervised task from verified labels only.

    Default: material category classification.
    Fallback: contact-position classification when category coverage is insufficient.
    Never treats unseen material IDs as a closed-set target.
    """
    usable = _usable_sequences(records, min_frames_per_sequence)
    cats = {r.category for seq in usable for r in seq if r.category}
    if len(cats) >= 2:
        seq_by_cat: dict[str, set[str]] = {}
        for seq in usable:
            cat = seq[0].category
            if cat:
                seq_by_cat.setdefault(cat, set()).add(seq[0].sequence_id)
        if all(len(v) >= 2 for v in seq_by_cat.values()):
            return {
                "name": "category",
                "label_field": "category",
                "classes": sorted(cats),
                "reason": "Verified top_category labels cover at least two classes with multiple sequences.",
            }
        return {
            "name": "blocked_category_sparse",
            "label_field": None,
            "classes": sorted(cats),
            "reason": "Category labels exist but at least one class has fewer than 2 sequences.",
        }

    positions = {seq[0].position_id for seq in usable}
    if len(positions) >= 2:
        return {
            "name": "contact_position",
            "label_field": "position_id",
            "classes": sorted(positions, key=lambda x: int(x) if x.isdigit() else x),
            "reason": (
                "Category classification is not possible: material_categories.json is missing "
                "or only one category is present in the accessible subset. Falling back to "
                "contact-position classification using verified directory identifiers. "
                "This is not unseen-material generalization."
            ),
        }
    return {
        "name": "blocked",
        "label_field": None,
        "classes": [],
        "reason": "Neither category nor position coverage supports a supervised experiment.",
    }


def _usable_sequences(records: list[FrameRecord], min_frames: int) -> list[list[FrameRecord]]:
    grouped: dict[str, list[FrameRecord]] = {}
    for r in records:
        grouped.setdefault(r.sequence_id, []).append(r)
    out = []
    for seq_id in sorted(grouped):
        frames = sorted(grouped[seq_id], key=lambda r: r.frame_index)
        if len(frames) >= min_frames:
            out.append(frames)
    return out
