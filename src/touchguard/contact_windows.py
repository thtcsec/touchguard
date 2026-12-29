"""Preserve the two frozen Sparsh windows before pooling."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib
import sys
from zipfile import ZipFile

import joblib
import numpy as np

from .first_contact import MANIFEST, checked, cohort
from .finalist_data import order_archive_frames
from .sprint_sparsh import decode, encoder, same_shape_background, sparsh_image
from .sprint_features import rest_member
from .splits import read_table


def extract(owner, out):
    import torch

    rows, lock = cohort()
    rct = owner / "data/rct"
    base = rct / "sprint-sparsh"
    model = encoder(base / "source", base / "dino_vitsmall.safetensors").cuda()
    previous = joblib.load(checked(base / "features.joblib", lock["features"]["frozen_sha256"]))
    root = (rct / "rct_dataset").resolve()
    meta = read_table(checked(owner / "reports/category/manifest.csv", MANIFEST))
    groups = meta[meta.sequence_id.isin(rows.index)].groupby("sequence_id")
    results, batch, rests = [], [], {}
    with ZipFile(owner / "data/raw/rct_dataset.zip") as archive, torch.inference_mode():
        def prepare(sid):
            windows = []
            seq = order_archive_frames(groups.get_group(sid))
            member = rest_member(seq.iloc[0])
            if member not in rests:
                rests[member] = decode(archive.read(member))
            rest = rests[member]

            def read(i):
                row = seq.iloc[i]
                path = (root / row.relative_image_path).resolve()
                if not path.is_relative_to(root):
                    raise ValueError("Archive path mismatch")
                raw = path.read_bytes()
                if hashlib.md5(raw).hexdigest() != row.md5:
                    raise ValueError(sid)
                return decode(raw)

            for end in (len(seq) // 2, len(seq) - 1):
                frames = []
                for i in (end, max(0, end - 5)):
                    image = read(i)
                    bg = rest if image.shape == rest.shape else same_shape_background(read, image, i)[1]
                    frames.append(sparsh_image(image, bg))
                windows.append(np.concatenate(frames))
            return windows

        # The original cohort had 1,817 contacts with a final singleton batch.
        # Replicate that batch shape without reading any held-out images.
        with ThreadPoolExecutor(4) as pool:
            for n, windows in enumerate(pool.map(prepare, rows.index), 1):
                batch.extend(windows)
                if len(batch) == 16 or n >= len(rows) - 1:
                    count = len(batch)
                    if n != len(rows):
                        batch.extend([batch[-1]] * (16 - count))
                    tokens = model.forward_features(torch.from_numpy(np.stack(batch)).cuda())
                    results.extend(tokens["x_norm_patchtokens"][:count].mean(1).cpu().numpy())
                    batch.clear()
                if n % 250 == 0:
                    print(n, flush=True)
    x = np.reshape(results, (-1, 2, 384))
    ref = np.stack([previous["vectors"][sid] for sid in rows.index])
    print("max mean discrepancy", np.abs(x.mean(1) - ref).max(), flush=True)
    np.testing.assert_allclose(x.mean(1), ref, atol=1e-5, rtol=1e-5)
    np.savez(out, windows=x, ids=rows.index.to_numpy(dtype=str))


if __name__ == "__main__":
    extract(Path(sys.argv[1]), Path(sys.argv[2]))
