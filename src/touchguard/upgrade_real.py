"""Opt-in, bounded real RCT integration with separate manifest and execution."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from time import perf_counter
from zipfile import ZipFile

import joblib
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from .config import load_config
from .contact_features import image_descriptors
from .download import verify_archive
from .finalist_data import dump, order_archive_frames
from .finalist_metrics import calibrated
from .rct import load_categories, lookup_category
from .sequence_io import sha256_file
from .specimens import stable_key
from .splits import read_table
from .sprint import load_assignments
from .sprint_demo import probabilities, prediction_card
from .sprint_features import rest_member
from .sprint_sparsh import WEIGHTS_SHA256, decode, same_shape_background

FALLBACK = "0701320__p1__s3"


def build_manifest(owner, out):
    split = load_assignments(Path("reports/finalist"))
    dev = split[split.split.isin(("train", "val"))]
    mats = dev.groupby("material_id").label.first()
    reserve = dev.loc[FALLBACK].material_id
    by_class = [sorted(members.index, key=lambda key: stable_key(key, 42))
                for _, members in mats.groupby(mats)]
    ordered = [reserve] + [values[j] for j in range(max(map(len, by_class))) for values in by_class
                           if j < len(values) and values[j] != reserve]
    pairs, exclusions = [], []
    for material in ordered:
        records = dev[dev.material_id == material]
        first_ids = [FALLBACK] if material == reserve else sorted(records.index, key=lambda key: stable_key(key, 43))
        eligible = []
        for sid in first_ids:
            first = records.loc[sid]
            if first.n_frames < 4:
                continue
            second = records[(records.sensor_id == first.sensor_id) & (records.position_id != first.position_id)
                             & (records.component_id != first.component_id) & (records.n_frames >= 4)]
            if not second.empty:
                partner = min(second.index, key=lambda key: stable_key(key, 44))
                eligible.append((sid, partner))
        if eligible:
            pairs.append(eligible[0])
        else:
            exclusions.append(material)
        if len(pairs) == 24:
            break
    ids = [sid for pair in pairs for sid in pair]
    if len(pairs) < 20 or len(set(dev.loc[ids].label)) < 7 or len(set(dev.loc[ids].sensor_id)) < 2:
        raise ValueError("Integration cohort lacks independent groups or coverage")
    frames = read_table(owner / "reports/category/manifest.csv")
    if frames.loc[frames.sequence_id.isin(ids), "sequence_id"].nunique() != len(ids):
        raise ValueError("Curated frames missing")
    out.mkdir(parents=True, exist_ok=False)
    path = out / "frames.csv"
    frames[frames.sequence_id.isin(ids)].to_csv(path, index=False, lineterminator="\n")
    manifest = {"seed": 42, "manifest_sha256": sha256_file(path), "pairs": pairs,
                "catalogs": len(pairs), "contacts": len(ids), "exclusions": exclusions,
                "classes": dev.loc[ids].label.value_counts().to_dict(),
                "sensors": dev.loc[ids].sensor_id.value_counts().to_dict(),
                "authorized_splits": ["train", "val"], "predefined_fallback": FALLBACK}
    dump(out / "integration_manifest.json", manifest)
    print(f"Locked {len(ids)} contacts in {len(pairs)} development catalogs.")


def inspect_frames(root, frames, row, config):
    values, raw_by_index = [], []
    for image in frames.itertuples():
        path = (root / image.relative_image_path).resolve()
        raw = path.read_bytes()
        if not path.is_relative_to(root) or hashlib.md5(raw).hexdigest() != image.md5:
            raise ValueError(f"Image provenance mismatch for {image.relative_image_path}")
        decoded = decode(raw)
        if decoded.ndim != 3 or decoded.shape[2] != 3 or decoded.dtype != np.int16 or not np.isfinite(decoded).all():
            raise ValueError("Invalid decoded RGB input")
        raw_by_index.append(decoded)
        values.append(image_descriptors(path, config.image_size, config.quality, raw))
    assert frames.label.nunique() == 1 and frames.label.iloc[0] == row.label
    assert frames.height.is_monotonic_decreasing and len(frames) == row.n_frames
    assert frames.material_id.eq(row.material_id).all() and frames.sensor_id.eq(row.sensor_id).all()
    return values, raw_by_index


def verify_gpu(integration, a, b):
    path = integration / "frames.csv"
    manifest = json.loads((integration / "integration_manifest.json").read_text())
    if sha256_file(path) != manifest["manifest_sha256"]:
        raise ValueError("Integration manifest changed")
    items = [joblib.load(source) for source in (a, b)]
    for item in items:
        assert item["manifest_sha256"] == sha256_file(path)
        assert item["provenance"]["weights_sha256"] == WEIGHTS_SHA256
    keys = {sid for pair in manifest["pairs"] for sid in pair}
    assert all(set(item["vectors"]) == keys for item in items)
    deltas = []
    for sid in sorted(keys):
        x, y = (item["vectors"][sid] for item in items)
        assert x.shape == y.shape == (384,) and np.isfinite(x).all() and np.isfinite(y).all()
        deltas.append(float(np.max(np.abs(x-y))))
    assert max(deltas) <= 1e-7
    assert items[0]["provenance"]["fallback_trace"] == items[1]["provenance"]["fallback_trace"]
    dump(integration / "sparsh_verification.json", {
        "RD-06": "PASS", "contacts": len(keys), "max_absolute_difference": max(deltas),
        "exact_match_all_embeddings": max(deltas) == 0, "provenance": [item["provenance"] for item in items],
    })


def run(owner, out):
    started = perf_counter()
    manifest = json.loads((out / "integration_manifest.json").read_text())
    frames_file = out / "frames.csv"
    assert sha256_file(frames_file) == manifest["manifest_sha256"]
    archive = owner / "data/raw/rct_dataset.zip"
    integrity = verify_archive(archive)
    if integrity["status"] != "OK" or not integrity["published_md5_matched"]:
        raise ValueError("Official RCT checksum mismatch or unavailable")
    root = (owner / "data/rct/rct_dataset").resolve()
    rows = load_assignments(Path("reports/finalist"))
    audit = json.loads(Path("reports/finalist/split_audit.json").read_text())
    assert (rows.groupby("material_id").split.nunique() == 1).all()
    assert (rows.groupby("component_id").split.nunique() == 1).all()
    assert rows.index.is_unique
    source_manifest = owner / "reports/category/manifest.csv"
    original = read_table(source_manifest)
    assert original.groupby("md5").sequence_id.apply(lambda ids: rows.loc[sorted(set(ids))].split.nunique()).max() == 1
    table = read_table(frames_file)
    assert set(table.sequence_id) == {sid for pair in manifest["pairs"] for sid in pair}
    assert rows.loc[sorted(set(table.sequence_id))].split.isin(("train", "val")).all()
    labels = load_categories(root / "material_categories.json")
    exp = Path("reports/sprint-cpu/selection_lock.json")
    lock = json.loads(exp.read_text())
    model_path = owner / "reports/sprint-cpu/model.joblib"
    if sha256_file(model_path) != lock["model_sha256"]:
        raise ValueError("CPU model differs from the verified lock")
    model = joblib.load(model_path)
    known = json.loads(Path("reports/sprint-cpu/protocol_lock.json").read_text())
    assert known["split_sha256"] == sha256_file(Path("reports/finalist/split_duplicate_aware.csv"))
    assert model["spec"][1] == "frame_mean"
    config = load_config(Path("configs/default.yaml"))
    fallback_trace = []
    records = {}

    def score(sid, z, inspect):
        row = rows.loc[sid]
        actual = order_archive_frames(table[table.sequence_id == sid])
        assert lookup_category(row.material_id, labels) == row.label
        values, images = inspect_frames(root, actual, row, config)
        rest = decode(z.read(rest_member(actual.iloc[0])))
        for i in sorted(set((len(images) // 2, max(0, len(images) // 2 - 5), len(images) - 1, max(0, len(images) - 6)))):
            image = images[i]
            if image.shape != rest.shape:
                ref, bg = same_shape_background(images.__getitem__, image, i)
                assert ref <= i and bg.shape == image.shape
                if inspect:
                    fallback_trace.append({"sequence_id": sid, "frame": i, "reference": ref,
                                           "shape": list(image.shape), "rest_shape": list(rest.shape)})
        raw = probabilities(np.stack([v[0] for v in values]), None, model["model"], model["spec"])
        assert np.isfinite(raw).all() and np.isclose(raw.sum(), 1, rtol=0, atol=1e-12)
        assert len(raw) == len(lock["classes"])
        flagged = sum(v[4] is not None for v in values)
        card = prediction_card(raw, lock, flagged, len(values), .5)
        return raw, card, {"material_id": row.material_id, "label": row.label, "sensor": row.sensor_id,
                           "split": row.split, "frame_paths": actual.relative_image_path.tolist(),
                           "frame_md5": actual.md5.tolist(), "rgb_shape": list(images[0].shape),
                           "observed_png_dtypes": "uint8 source converted via pinned Sparsh RGB loader to int16",
                           "archive_background_same_shape": all(image.shape == rest.shape for image in images)}

    signatures = []
    for turn in (0, 1):
        decisions = {}
        with ZipFile(archive) as z:
            for first, second in manifest["pairs"]:
                a, b = rows.loc[first], rows.loc[second]
                assert a.material_id == b.material_id and a.sensor_id == b.sensor_id and a.position_id != b.position_id
                assert a.component_id != b.component_id and first != second
                pa, action, facts = score(first, z, turn == 0)
                # The first action is computed and sealed before the second input is opened.
                first_only = json.dumps(action, sort_keys=True, allow_nan=False)
                pb, second_card, second_facts = score(second, z, turn == 0)
                avg = (pa + pb) / 2
                fused = lock["classes"][int(avg.argmax())]
                assert first_only == json.dumps(action, sort_keys=True, allow_nan=False)
                decisions[first] = {"second_sequence": second, "first_only": action, "second": second_card,
                                    "fused": fused, "reference_label": a.label, "signed_gain":
                                    int(fused == a.label) - int(action["category"] == a.label)}
                if turn == 0:
                    records[first] = facts
                    records[second] = second_facts
        signatures.append(json.dumps(decisions, sort_keys=True))
    assert signatures[0] == signatures[1]
    assert FALLBACK in {item["sequence_id"] for item in fallback_trace}
    assert all(record["reference"] == 0 for record in fallback_trace if record["sequence_id"] == FALLBACK)
    dump(out / "decisions.json", {"model_sha256": lock["model_sha256"], "policy_lock_sha256": sha256_file(exp),
                                  "recorded_pairs": json.loads(signatures[0]), "source_observations": records})
    dump(out / "real_data_report.json", {
        "checks": {f"RD-{i:02d}": ("SEE sparsh_verification.json" if i == 6 else "PASS")
                   for i in range(1, 11)},
        "code_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "archive": integrity, "source_manifest_sha256": sha256_file(source_manifest),
        "split_sha256": known["split_sha256"], "cpu_model_sha256": lock["model_sha256"],
        "fallback_trace": fallback_trace,
        "identical_cpu_serialization": True,
        "catalogs": manifest["catalogs"], "contacts": manifest["contacts"], "pairs": len(manifest["pairs"]),
        "frames": len(table), "sensor_coverage": manifest["sensors"], "category_coverage": manifest["classes"],
        "unavailable_metadata": ["physical specimen UUID", "calibrated inter-contact time or measured acquisition cost"],
        "prior_copy_audit_sha256": sha256_file(Path("reports/finalist/split_audit.json")),
        "prior_catalog_only_copy_components_across_splits": audit["catalog_only_copy_components_across_splits"],
        "seconds": perf_counter() - started,
    })
    print(f"Real RCT integration completed for {len(table)} frames and {len(records)} contacts.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("mode", choices=("prepare", "run", "gpu-compare"))
    parser.add_argument("--gpu-first", type=Path)
    parser.add_argument("--gpu-repeat", type=Path)
    args = parser.parse_args()
    with threadpool_limits(limits=2):
        if args.mode == "prepare":
            build_manifest(args.owner, args.out)
        elif args.mode == "run":
            run(args.owner, args.out)
        else:
            verify_gpu(args.out, args.gpu_first, args.gpu_repeat)
