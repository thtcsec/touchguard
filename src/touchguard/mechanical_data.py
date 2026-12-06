"""Development-only RCT force-row alignment and same-contact descriptors."""
from hashlib import md5, sha256
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

from .contact_features import FORCE_PATTERN
from .finalist_data import aligned_force, order_archive_frames
from .sequence_io import sha256_file
from .sprint import load_assignments
from .splits import read_table


def align(raw, heights):
    if len(heights) < 2:
        return None, "insufficient_heights"
    if len(np.unique(heights)) != len(heights):
        return None, "repeated_image_height"
    readings = []
    for z, vector in FORCE_PATTERN.findall(raw.decode("utf-8")):
        values = [float(value) for value in vector.split(",")]
        if len(values) != 6 or not np.isfinite([float(z), *values]).all():
            return None, "invalid_log"
        readings.append((float(z), abs(values[2])))
    if not readings:
        return None, "invalid_log"
    z, force = np.asarray(readings).T
    matched = np.abs(heights[:, None] - z) <= 0.01
    counts = matched.sum(axis=1)
    if np.any(counts != 1):
        first = counts[np.flatnonzero(counts != 1)[0]]
        return None, "ambiguous_height" if first else "unmatched_height"
    indices = matched.argmax(axis=1)
    if len(np.unique(indices)) != len(indices):
        return None, "ambiguous_height"
    return (np.round(heights[0] - heights, 8), force[indices], z[indices], indices), "aligned"


def response_features(travel, force, knots):
    if not np.isfinite(travel).all() or not np.isfinite(force).all() or np.any(np.diff(travel) <= 0):
        raise ValueError("Invalid force response or travel")
    if travel[0] > knots[0] or travel[-1] < knots[-1]:
        return None
    # Keep actual interior measurements for slopes, residuals and integration.
    x = np.unique(np.r_[knots, travel[(travel > knots[0]) & (travel < knots[-1])]])
    y = np.interp(x, travel, force)
    early, late = x <= knots[1], x >= knots[-2]
    overall = np.polyfit(x, y, 1)
    area = np.sum(np.diff(x) * (y[:-1] + y[1:]) / 2)
    residual = np.sqrt(np.mean((y - np.polyval(overall, x)) ** 2))
    return np.r_[np.interp(knots, travel, force), np.polyfit(x[early], y[early], 1)[0],
                 np.polyfit(x[late], y[late], 1)[0], overall[0], area, residual]


def development(owner):
    assignments = load_assignments(Path("reports/finalist"))
    rows = assignments.loc[assignments.split.isin(("train", "val"))].copy().sort_index()
    rows["cluster"] = rows.cluster.astype(str)
    path = owner / "reports/category/manifest.csv"
    raw = read_table(path)
    raw = raw.loc[raw.sequence_id.isin(rows.index)]
    if raw.sequence_id.nunique() != len(rows):
        raise ValueError("Incomplete frame coverage")
    ledger = pd.read_csv("reports/finalist/force_alignment.csv").set_index("sequence_id").iloc[:, 0]
    return rows, raw, ledger


def extract(owner, rows, raw, ledger, knots, verify_images):
    root = (owner / "data/rct/rct_dataset").resolve()
    contacts, frame_rows, features = [], [], {}
    for sid, source in raw.groupby("sequence_id", sort=True):
        ordered = order_archive_frames(source)
        first = ordered.iloc[0]
        row = rows.loc[sid]
        fields = ["material_id", "label", "sensor_id", "position_id"]
        if len(ordered) != row.n_frames or not all(ordered[key].eq(row[key]).all() for key in fields):
            raise ValueError(f"Inconsistent contact identity: {sid}")
        log = (root / first.relative_image_path).parents[4] / "force_data" / (
            f"position_{first.position_id}_sensor_{first.sensor_id}.txt"
        )
        status, force_hash, span, record = "missing_log", "", None, None
        if log.is_file():
            content = log.read_bytes()
            force_hash = sha256(content).hexdigest()
            record, status = align(content, ordered.height.to_numpy())
        legacy, legacy_audit = aligned_force(root, ordered)
        if legacy_audit != ledger.loc[sid]:
            raise ValueError(f"Archived force alignment provenance mismatch: {sid}")
        nonmonotonic = None
        if record is not None:
            travel, force, z, indices = record
            span = float(travel[-1])
            nonmonotonic = bool(np.any(np.diff(force) < 0))
            new = response_features(travel, force, knots)
            if legacy is None or legacy_audit != force_hash:
                raise ValueError(f"New join disagrees with verified legacy alignment: {sid}")
            if new is None:
                status = "insufficient_common_travel"
            else:
                features[sid] = (legacy, new, [span, len(ordered)])
                status = "eligible"
            for frame, mm, value, matched_z, force_index in zip(
                ordered.itertuples(), travel, force, z, indices, strict=True
            ):
                if verify_images:
                    path = (root / frame.relative_image_path).resolve()
                    if not path.is_relative_to(root) or md5(path.read_bytes()).hexdigest() != frame.md5:
                        raise ValueError(f"Frame checksum mismatch: {frame.relative_image_path}")
                frame_rows.append((sid, frame.relative_image_path, frame.md5, frame.height, int(force_index),
                                   matched_z, mm, value))
        contacts.append({"sequence_id": sid, **{key: row[key] for key in fields}, "split": row.split,
                         "cluster": row.cluster, "n_frames": len(ordered), "status": status, "travel_mm": span,
                         "nonmonotonic": nonmonotonic, "log_sha256": force_hash,
                         "log_path": log.relative_to(root).as_posix()})
    return (pd.DataFrame(contacts).set_index("sequence_id"),
            pd.DataFrame(frame_rows, columns=["sequence_id", "image_path", "image_md5", "image_height_mm",
                         "parsed_force_row_index", "force_robot_z_mm", "relative_travel_mm",
                         "abs_raw_force_component_3_logged_units"]), features)


def timed_sample(owner, rows, frames, ledger, knots, pair_ids):
    ids = set(pair_ids) | set(ledger.loc[rows.index].loc[lambda status: status.str.len() != 64]
                             .groupby(ledger, sort=True).head(2).index)
    sample_rows, sample_frames = rows.loc[rows.index.isin(ids)], frames.loc[frames.sequence_id.isin(ids)]
    start = perf_counter()
    first = extract(owner, sample_rows, sample_frames, ledger, knots, verify_images=True)
    elapsed = perf_counter() - start
    second = extract(owner, sample_rows, sample_frames, ledger, knots, verify_images=True)
    if not first[0].equals(second[0]) or not first[1].equals(second[1]) or first[2].keys() != second[2].keys():
        raise ValueError("Real sample provenance or features changed on repeat")
    for sid, values in first[2].items():
        for a, b in zip(values, second[2][sid], strict=True):
            np.testing.assert_array_equal(a, b)
    contacts, aligned, eligible = first
    return {"contacts_checked": len(contacts), "catalogs_checked": int(contacts.material_id.nunique()),
            "matched_frames_verified_against_image_bytes": len(aligned), "eligible_contacts": len(eligible),
            "eligible_catalogs": int(contacts.loc[list(eligible)].material_id.nunique()),
            "status_counts": contacts.status.value_counts().to_dict(), "elapsed_first_seconds": elapsed,
            "elapsed_two_passes_seconds": perf_counter() - start, "manifest_sha256": sha256_file(
                owner / "reports/category/manifest.csv"), "repeat_exact": True}
