"""Recover temporal and spatial information discarded by mean pooling."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

from .gel5 import download, frames
from .sprint_sparsh import encoder, sparsh_image


def extract(owner, dest):
    import torch
    base = owner/"data/rct/sprint-sparsh"
    model = encoder(base/"source", base/"dino_vitsmall.safetensors").cuda().eval()
    dest.mkdir(parents=True, exist_ok=True)
    ids, batch, features = [], [], []
    for name, buf in download(owner/"reports/v2-alpha5"):
        ids.append("/".join(name.split("/")[1:3]))
        x = [sparsh_image(frame*255, 127.) for frame in frames(buf)]
        batch.extend([np.concatenate([x[1], x[0]]), np.concatenate([x[2], x[1]])])
        if len(batch) == 16:
            with torch.inference_mode():
                z = model.forward_features(torch.from_numpy(np.stack(batch)).cuda())["x_norm_patchtokens"]
                windows = z.mean(1).reshape(-1, 2, 384)
                spread = z.std(1, unbiased=False).reshape(-1, 2, 384).mean(1)
                features.extend(torch.cat([windows.mean(1), windows[:,1]-windows[:,0], spread], 1).cpu().numpy())
            batch.clear()
            if len(ids) % 160 == 0:
                print(len(ids), flush=True)
    matrix = np.stack(features)
    with np.load(owner/"reports/v2-alpha5/features.npz") as original:
        np.testing.assert_array_equal(ids, original["ids"])
        np.testing.assert_allclose(matrix[:,:384], original["vectors"], atol=1e-5)
    use = pd.read_csv("reports/v2-alpha6-evidence/gel.csv")
    keep = use[use.role != "seen"].contact.tolist()
    row = {k:i for i,k in enumerate(ids)}
    np.savez_compressed(dest/"features.npz", ids=keep, x=matrix[[row[k] for k in keep]])


if __name__ == "__main__":
    extract(Path(sys.argv[1]), Path(sys.argv[2]))
