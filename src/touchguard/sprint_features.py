"""Archive-verified, rest-referenced tactile descriptors."""
import argparse
import hashlib
from io import BytesIO
from pathlib import Path
from time import perf_counter
from zipfile import ZipFile

import joblib
import numpy as np
from PIL import Image

from .finalist_data import order_archive_frames
from .sequence_io import sha256_file
from .splits import read_table


def rgb72(raw):
    with Image.open(BytesIO(raw)) as image:
        return np.asarray(image.convert("RGB").resize((72, 72), Image.Resampling.BILINEAR), dtype=np.float32) / 255


def pooled(field, cells):
    step = field.shape[1] // cells
    tiled = field.reshape(len(field), cells, step, cells, step, field.shape[-1])
    return np.concatenate((tiled.mean(axis=(2, 4)), tiled.std(axis=(2, 4))), axis=-1)


def rest_descriptor(frames, rest):
    delta = frames - rest
    gray = delta.mean(axis=-1)
    dy, dx = np.gradient(gray, axis=(1, 2))
    energy = np.stack([abs(dx), abs(dy), np.sqrt(dx*dx + dy*dy)], axis=-1)
    color = pooled(delta, 3)
    texture = pooled(energy, 3)
    deepest = np.concatenate((color[-1].ravel(), texture[-1].ravel()))
    progression = np.concatenate((color.mean(axis=0).ravel(), texture.mean(axis=0).ravel(),
                                  color.std(axis=0).ravel(), texture.std(axis=0).ravel()))
    magnitudes = np.abs(delta).mean(axis=(1, 2, 3))
    return np.concatenate((deepest, progression, magnitudes))


def rest_member(row):
    return f"rct_dataset/materials/material_{row.material_id}/frame/sensor_{row.sensor_id}.png"


def build(root, archive, manifest, output):
    started = perf_counter()
    rows = read_table(manifest)
    data, trace = {}, {}
    root = root.resolve()
    with ZipFile(archive) as z:
        rests = {}
        for i, (sid, contact) in enumerate(rows.groupby("sequence_id", sort=True)):
            contact = order_archive_frames(contact)
            indices = np.rint(np.linspace(0, len(contact) - 1, 5)).astype(int)
            sample = contact.iloc[indices]
            key = rest_member(sample.iloc[0])
            if key not in rests:
                raw = z.read(key)
                rests[key] = (rgb72(raw), hashlib.sha256(raw).hexdigest())
            images = {}
            for row in sample.itertuples():
                if row.relative_image_path in images:
                    continue
                path = (root / row.relative_image_path).resolve()
                if not path.is_relative_to(root):
                    raise ValueError("Image path escaped RCT root")
                raw = path.read_bytes()
                if hashlib.md5(raw).hexdigest() != row.md5:
                    raise ValueError(f"Changed archive frame: {sid}")
                images[row.relative_image_path] = rgb72(raw)
            rest, digest = rests[key]
            data[sid] = rest_descriptor(np.stack([images[name] for name in sample.relative_image_path]), rest)
            trace[sid] = {"position": contact.iloc[0].position_id, "frames": len(contact),
                          "span_mm": float(contact.height.max() - contact.height.min()),
                          "rest_sha256": digest}
            if i % 400 == 0:
                print(f"Prepared {i + 1} tactile contacts", flush=True)
    joblib.dump({"vectors": data, "trace": trace, "manifest_sha256": sha256_file(manifest),
                 "seconds": perf_counter() - started}, output, compress=3)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("data/rct/rct_dataset"))
    parser.add_argument("--archive", type=Path, default=Path("data/raw/rct_dataset.zip"))
    parser.add_argument("--manifest", type=Path, default=Path("reports/category/manifest.csv"))
    parser.add_argument("--out", type=Path, default=Path("data/rct/sprint-rest.joblib"))
    args = parser.parse_args()
    build(args.root, args.archive, args.manifest, args.out)


if __name__ == "__main__":
    main()
