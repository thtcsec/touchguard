"""Shared four-frame sampling, texture descriptors and optional neural encoders."""

from functools import lru_cache
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image


def sample(frames):
    images = []
    for i in np.linspace(0, len(frames) - 1, 4).round().astype(int):
        with Image.open(BytesIO(frames[i])) as im:
            images.append(
                np.asarray(
                    im.convert("RGB").resize((224, 224), Image.Resampling.BILINEAR)
                )
            )
    return np.stack(images)


def describe(x):
    # Low-frequency pressure pattern, colour change and multiscale texture.
    rgb = x.astype(np.float32)
    delta = rgb[-1] - rgb[0]
    features = {}
    for n in (24, 64, 128, 224):
        g = np.asarray(Image.fromarray(x[-1]).convert("L").resize((n, n)), float)
        blocks = g.reshape(8, n // 8, 8, n // 8)
        features[str(n)] = np.r_[
            blocks.mean((1, 3)).ravel(), blocks.std((1, 3)).ravel()
        ]
    features["rgb"] = rgb.mean(0).reshape(8, 28, 8, 28, 3).mean((1, 3)).ravel()
    features["delta"] = delta.reshape(8, 28, 8, 28, 3).mean((1, 3)).ravel()
    texture = []
    for im in [rgb[-1], delta]:
        for step in [1, 2, 4, 8, 16]:
            for axis in [0, 1]:
                a = np.abs(np.diff(im[::step, ::step], axis=axis))
                texture.extend(
                    np.concatenate(
                        [a.mean((0, 1)), a.std((0, 1)), np.sqrt(a).mean((0, 1))]
                    )
                )
        g = im.mean(2)
        amp = np.abs(np.fft.rfft2(g * np.outer(np.hanning(224), np.hanning(224))))
        for a, b in zip([1, 3, 6, 12, 24, 48, 80], [3, 6, 12, 24, 48, 80, 112]):
            texture.extend(
                [np.log1p(amp[a:b, :b]).mean(), np.log1p(amp[:b, a:b]).mean()]
            )
    features["texture"] = np.array(texture)
    return features


@lru_cache(None)
def network(path, name, device):
    import torch

    if name == "sparsh":
        from .sprint_sparsh import encoder

        return encoder(path / "source", path / "dino_vitsmall.safetensors").to(device)
    from torchvision import models

    net = getattr(models, name)(num_classes=7)
    net.load_state_dict(
        torch.load(path / (name + ".pt"), map_location="cpu", weights_only=True)
    )
    return net.eval().to(device)


def embed(path, x, device="cpu"):
    import torch

    from .sprint_sparsh import sparsh_image

    batch = []
    for images in x.astype(np.int16):
        for end in [2, 3]:
            batch.append(
                np.concatenate(
                    [sparsh_image(images[i], images[0]) for i in (end, end - 1)]
                )
            )
    with torch.inference_mode():
        model = network(path, "sparsh", device)
        y = model.forward_features(torch.from_numpy(np.stack(batch)).to(device))
        return y["x_norm_patchtokens"].mean(1).cpu().numpy().reshape(-1, 2, 384).mean(1)


if __name__ == "__main__":
    import sys

    folder, source = map(Path, sys.argv[1:])
    x = np.load(folder / "x.npy", mmap_mode="r")
    if not (folder / "features.npz").exists():
        rows = [describe(a) for a in x]
        np.savez(
            folder / "features.npz",
            **{k: np.stack([r[k] for r in rows]) for k in rows[0]},
        )
    outputs = []
    for i in range(0, len(x), 6):
        outputs.append(embed(source, x[i : i + 6], "cuda"))
        if i % 300 == 0:
            print(i, flush=True)
    np.save(folder / "sparsh.npy", np.concatenate(outputs))
