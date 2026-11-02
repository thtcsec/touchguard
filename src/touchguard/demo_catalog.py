"""Curated local examples. Paths must stay under configured roots."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pandas as pd

from touchguard.sequence_io import SEQUENCE_ID_RE, resolve_rct_sequence_dir, sha256_file

ILLUSTRATIONS: list[dict[str, Any]] = [
    {
        "key": "clean_accepted",
        "sequence_id": "0700050__p2__s2",
        "kind": "clean_rct",
        "title": "Selected illustration: clean accepted prediction",
        "note": (
            "Selected illustration, not a representative accuracy claim. "
            "The recorded test still contains accepted wrong predictions."
        ),
        "synthetic": False,
    },
    {
        "key": "low_confidence",
        "sequence_id": "0700010__p1__s2",
        "kind": "clean_rct",
        "title": "Selected illustration: low-confidence reacquisition",
        "note": (
            "Selected illustration of a real held-out abstention. "
            "Reacquisition was not executed or evaluated."
        ),
        "synthetic": False,
    },
    {
        "key": "synthetic_black",
        "sequence_id": "0700000__p2__s1",
        "kind": "synthetic_black",
        "title": "Selected illustration: synthetic black-input rejection",
        "note": (
            "Software black copy of one held-out sequence. "
            "This is not a real sensor-failure validation."
        ),
        "synthetic": True,
    },
]


class PathEscapeError(ValueError):
    pass


def default_paths(repo_root: Path | None = None) -> dict[str, Path]:
    root = Path(repo_root) if repo_root is not None else Path(__file__).resolve().parents[2]
    return {
        "repo_root": root,
        "model_dir": root / "reports" / "category" / "model",
        "gates_dir": root / "reports" / "category" / "gates",
        "eval_json": root / "reports" / "category" / "eval" / "eval.json",
        "clean_csv": root / "reports" / "category" / "eval" / "test_sequences_clean.csv",
        "data_root": root / "data" / "rct" / "rct_dataset",
        "synthetic_root": root
        / "reports"
        / "category"
        / "eval"
        / "corruption_files"
        / "black"
        / "severe",
        "categories": root / "data" / "rct" / "rct_dataset" / "material_categories.json",
        "manifest": root / "docs" / "demo_manifest.json",
        "replay_summary": root / "reports" / "replay" / "summary.json",
        "replay_illustrations": root / "reports" / "replay" / "illustrations.json",
        "replay_tables": root / "reports" / "replay" / "tables.md",
        "replay_dir": root / "reports" / "replay",
    }


def paths_from_env(repo_root: Path | None = None) -> dict[str, Path]:
    base = default_paths(repo_root)
    mapping = {
        "model_dir": "TOUCHGUARD_MODEL_DIR",
        "gates_dir": "TOUCHGUARD_GATES_DIR",
        "eval_json": "TOUCHGUARD_EVAL_JSON",
        "clean_csv": "TOUCHGUARD_CLEAN_CSV",
        "data_root": "TOUCHGUARD_DATA_ROOT",
        "synthetic_root": "TOUCHGUARD_SYNTHETIC_ROOT",
        "categories": "TOUCHGUARD_CATEGORIES",
        "manifest": "TOUCHGUARD_DEMO_MANIFEST",
        "repo_root": "TOUCHGUARD_ROOT",
    }
    out = dict(base)
    for key, env_name in mapping.items():
        raw = os.environ.get(env_name)
        if raw:
            out[key] = Path(raw)
    return out


def assert_under_root(path: Path, root: Path) -> Path:
    root_r = Path(root).resolve()
    path_r = Path(path).resolve()
    try:
        path_r.relative_to(root_r)
    except ValueError as exc:
        raise PathEscapeError(f"{path_r} is outside the configured root {root_r}") from exc
    return path_r


def resolve_example_dir(sequence_id: str, root: Path) -> Path:
    if not SEQUENCE_ID_RE.match(sequence_id):
        raise PathEscapeError("sequence_id is not an allowed identifier.")
    if any(sep in sequence_id for sep in ("/", "\\", "..")):
        raise PathEscapeError("sequence_id must not contain path separators.")
    found = resolve_rct_sequence_dir(Path(root), sequence_id)
    if found is None:
        raise FileNotFoundError(f"Sequence {sequence_id} was not found under {root}")
    return assert_under_root(found, root)


def load_heldout_catalog(clean_csv: Path) -> list[dict[str, Any]]:
    if not Path(clean_csv).is_file():
        return []
    df = pd.read_csv(clean_csv)
    rows = []
    for rec in df.to_dict(orient="records"):
        sid = str(rec.get("sequence_id"))
        pred = rec.get("pred")
        label = rec.get("label")
        accept = bool(rec.get("accept_C"))
        if accept and pred == label:
            tag = "accepted_matches_label"
        elif accept:
            tag = "accepted_differs_from_label"
        else:
            tag = "rejected"
        rows.append(
            {
                "sequence_id": sid,
                "saved_pred": pred,
                "saved_label": label,
                "saved_confidence": rec.get("confidence"),
                "saved_accept_C": accept,
                "saved_recommend_C": rec.get("recommend_C"),
                "tag": tag,
                "illustration": False,
            }
        )
    return rows


def build_ui_catalog(paths: dict[str, Path]) -> list[dict[str, Any]]:
    held = load_heldout_catalog(paths["clean_csv"])
    by_id = {row["sequence_id"]: row for row in held}
    items: list[dict[str, Any]] = []
    used: set[str] = set()
    for illus in ILLUSTRATIONS:
        sid = illus["sequence_id"]
        used.add(sid)
        base = dict(by_id.get(sid) or {})
        base.update(illus)
        base["illustration"] = True
        items.append(base)
    for row in held:
        if row["sequence_id"] in used:
            continue
        item = dict(row)
        item.update(
            {
                "key": f"heldout_{row['sequence_id']}",
                "kind": "clean_rct",
                "title": f"Held-out example ({row['tag']})",
                "note": "Additional eligible held-out sequence. Not hidden because it is accepted or wrong.",
                "synthetic": False,
            }
        )
        items.append(item)
    return items


def freeze_demo_manifest(paths: dict[str, Path] | None = None) -> dict[str, Any]:
    paths = paths or default_paths()
    repo = paths["repo_root"]

    def describe(path: Path, *, required: bool) -> dict[str, Any]:
        rel = None
        try:
            rel = path.resolve().relative_to(repo.resolve()).as_posix()
        except ValueError:
            rel = path.as_posix()
        info: dict[str, Any] = {
            "relative_path": rel,
            "present": path.is_file() or path.is_dir(),
        }
        if path.is_file():
            info["sha256"] = sha256_file(path)
            info["bytes"] = path.stat().st_size
        elif required:
            info["blocker"] = f"Required artifact missing: {rel}"
        return info

    model = describe(paths["model_dir"] / "model.joblib", required=True)
    meta = describe(paths["model_dir"] / "train_meta.json", required=True)
    gate = describe(paths["gates_dir"] / "gate.json", required=True)
    evalj = describe(paths["eval_json"], required=True)
    cfg = describe(repo / "configs" / "default.yaml", required=True)
    sources = {
        rel: describe(repo / rel, required=True)
        for rel in (
            "src/touchguard/features.py",
            "src/touchguard/gates.py",
            "src/touchguard/model.py",
            "src/touchguard/infer.py",
            "src/touchguard/sequence_io.py",
            "src/touchguard/demo_server.py",
            "src/touchguard/demo_catalog.py",
        )
    }
    tied = bool(model.get("present") and meta.get("present") and gate.get("present") and evalj.get("present"))
    payload = {
        "schema": "touchguard.demo_manifest.v1",
        "purpose": "Local demonstrator freeze of the recorded category experiment artifacts.",
        "model_is_category_experiment": tied,
        "not_a_demo_stage_contact_position_model": True,
        "artifacts": {
            "model.joblib": {**model, "gitignored": True},
            "train_meta.json": meta,
            "gate.json": gate,
            "eval.json": evalj,
            "configs/default.yaml": cfg,
            "source_files": sources,
        },
        "source_reports": [
            "docs/category_feasibility_report.md",
            "reports/category/tables.md",
            "reports/category/model/train_meta.json",
            "reports/category/gates/gate.json",
            "reports/category/eval/eval.json",
        ],
        "illustrations": ILLUSTRATIONS,
        "tie_evidence": (
            "model.joblib sits beside committed train_meta.json from the category experiment. "
            "Classes in train_meta.json, gate.json and eval.json match. "
            "This is not the demo-stage contact-position model under reports/model/."
        ),
        "integrity_is_not_reliability": (
            "Matching checksums and file hashes record provenance. "
            "They are not evidence that predictions are reliable."
        ),
    }
    if not model.get("present"):
        payload["blocker"] = "Category model reports/category/model/model.joblib is missing. Do not retrain automatically."
    return payload
