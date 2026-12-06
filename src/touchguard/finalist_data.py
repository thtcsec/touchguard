"""Verify the historical RCT cohort and prepare fixed contact representations."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import time

import joblib
import numpy as np
import pandas as pd

from .config import load_config
from .contact_features import force_descriptor, image_descriptors, sequence_vectors
from .rct import load_categories, lookup_category
from .sequence_io import sha256_file
from .specimens import catalog_rows, find_copy_links
from .splits import read_table


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def aligned_force(root, sequence):
    if sequence.height.duplicated().any():
        return None, "repeated_image_height"
    first = sequence.iloc[0]
    log = (root / first.relative_image_path).parents[4] / "force_data" / (
        f"position_{first.position_id}_sensor_{first.sensor_id}.txt"
    )
    return force_descriptor(log, sequence.height.to_numpy())


def order_archive_frames(sequence):
    parsed = sequence.relative_image_path.map(
        lambda path: re.fullmatch(r"depth_(\d+(?:\.\d+)?)\.png", Path(path).name)
    )
    if not parsed.map(bool).all():
        raise ValueError("Expected archive height filenames")
    return sequence.assign(height=parsed.map(lambda match: float(match[1]))).sort_values(
        ["height", "relative_image_path"], ascending=[False, True]
    )


def describe_contact(root, sequence, cfg):
    sequence = order_archive_frames(sequence)
    features, pixels, stats, reasons, digests = [], [], [], [], {}
    for row in sequence.itertuples():
        path = (root / row.relative_image_path).resolve()
        if not path.is_relative_to(root):
            raise ValueError(f"Path escapes dataset: {row.relative_image_path}")
        raw = path.read_bytes()
        if hashlib.md5(raw).hexdigest() != row.md5:
            raise ValueError(f"Input copy differs from verified manifest: {row.relative_image_path}")
        feature, gray, digest, stat, reason = image_descriptors(path, cfg.image_size, cfg.quality, raw)
        features.append(feature)
        pixels.append(gray)
        stats.append(stat)
        reasons.append(reason)
        digests[row.Index] = digest
    feature_matrix = np.stack(features)
    trajectory = np.stack(pixels)
    old_order = np.argsort(sequence.frame_index.to_numpy(), kind="stable")
    differences = np.abs(np.diff(trajectory, axis=0)).mean(axis=1)
    force, provenance = aligned_force(root, sequence)
    quality = [
        float(len(sequence)), min(stat["pixel_mean"] for stat in stats),
        np.log1p(min(stat["laplacian_var"] for stat in stats)),
        float(np.median(differences)) if len(differences) else 0.0,
        float(sum(reason is not None for reason in reasons)),
    ]
    return feature_matrix[old_order], trajectory, sequence_vectors(feature_matrix, force), quality, provenance, digests


def prepare(root, manifest_path, historical_path, output, workers=6):
    started = time.perf_counter()
    cfg = load_config(Path("configs/default.yaml"))
    data = read_table(manifest_path)
    catalog_file = root / "material_categories.json"
    catalog = load_categories(catalog_file)
    expected = data.material_id.map(lambda value: lookup_category(value, catalog))
    if not expected.fillna("").eq(data.label.fillna("")).all():
        raise ValueError("Manifest label differs from official catalog")
    frames = data.loc[expected.notna()].copy().reset_index(drop=True)
    contacts = catalog_rows(frames)
    historical = read_table(historical_path)
    if not frames.set_index("relative_image_path")[["md5", "sequence_id", "label"]].sort_index().equals(
        historical.set_index("relative_image_path")[["md5", "sequence_id", "label"]].sort_index()
    ):
        raise ValueError("Historical split manifest does not describe this cohort")
    if (historical.groupby("sequence_id").split.nunique() != 1).any():
        raise ValueError("Historical sequence overlap")
    contacts["historical_split"] = historical.groupby("sequence_id").split.first()

    vectors, trajectories, frame_vectors, qualities, force_audit = {}, {}, {}, {}, {}
    decoded_hashes = {}
    root = root.resolve()
    with ThreadPoolExecutor(max_workers=workers) as executor:
        grouped = frames.groupby("sequence_id", sort=True)
        extracted = executor.map(lambda item: describe_contact(root, item[1], cfg), grouped)
        for i, ((sid, _), result) in enumerate(zip(grouped, extracted, strict=True)):
            frame_vectors[sid], trajectories[sid], vectors[sid], qualities[sid], force_audit[sid], hashes = result
            decoded_hashes.update(hashes)
            if i % 300 == 0:
                print(f"Verified and decoded {i + 1}/{len(contacts)} contacts", flush=True)
    frames["pixel_sha256"] = pd.Series(decoded_hashes)
    exact, near = find_copy_links(frames, trajectories)
    provenance = {
        "dataset": "RCT Figshare file 65037834",
        "catalog_sha256": sha256_file(catalog_file),
        "frame_manifest_sha256": sha256_file(manifest_path),
        "historical_manifest_sha256": sha256_file(historical_path),
        "frame_manifest_rows": len(data),
        "verified_labeled_frames": len(frames),
        "excluded_unlabeled_frames": int(expected.isna().sum()),
        "excluded_unlabeled_catalogs": sorted(data.loc[expected.isna(), "material_id"].unique()),
        "force_channel": "abs_raw_force_z",
        "force_status_counts": pd.Series(
            ["matched" if len(value) == 64 else value for value in force_audit.values()]
        ).value_counts().to_dict(),
        "workers": workers,
        "prepare_seconds": time.perf_counter() - started,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_suffix(".tmp")
    joblib.dump(dict(contacts=contacts, vectors=vectors, frame_vectors=frame_vectors,
                     qualities=qualities, exact=exact, near=near, provenance=provenance,
                     force_audit=force_audit), temp, compress=3)
    temp.replace(output)
    print(json.dumps(provenance, indent=2), flush=True)
    print(f"Exact links {len(exact)}, near links {len(near)}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("data/rct/rct_dataset"))
    parser.add_argument("--manifest", type=Path, default=Path("reports/category/manifest.csv"))
    parser.add_argument("--historical", type=Path, default=Path("reports/category/splits/all.csv"))
    parser.add_argument("--cache", type=Path, default=Path("reports/finalist_features.joblib"))
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    prepare(args.root, args.manifest, args.historical, args.cache, args.workers)


if __name__ == "__main__":
    main()
