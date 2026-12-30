"""Build image caches and fine-tune two contact classifiers on category train only."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from PIL import Image
from torchvision import models

root, out = map(Path, sys.argv[1:3])
data = pd.read_csv(root / "reports/category/splits/all.csv", dtype={"material_id": str})
groups = list(data.sort_values("frame_index").groupby("sequence_id"))
d = pd.DataFrame([g.iloc[0] for _, g in groups]).reset_index(drop=True)
d.to_csv(out / "meta.csv", index=False)
assert data.groupby("md5").split.nunique().max() == 1
assert data.groupby("sequence_id").split.nunique().max() == 1


def read(item):
    _, g = item
    images = []
    for i in np.linspace(0, len(g) - 1, 4).round().astype(int):
        with Image.open(
            root / "data/rct/rct_dataset" / g.iloc[i].relative_image_path
        ) as im:
            images.append(
                np.asarray(
                    im.convert("RGB").resize((224, 224), Image.Resampling.BILINEAR)
                )
            )
    return np.stack(images)


if not (out / "x.npy").exists():
    x = np.lib.format.open_memmap(
        out / "work.npy", "w+", dtype="uint8", shape=(len(d), 4, 224, 224, 3)
    )
    with ThreadPoolExecutor(6) as pool:
        for i, a in enumerate(pool.map(read, groups)):
            x[i] = a
            if i % 300 == 0:
                print(i, flush=True)
    del x
    (out / "work.npy").replace(out / "x.npy")
x = np.load(out / "x.npy", mmap_mode="r")
torch.manual_seed(42)
y = torch.tensor(pd.Categorical(d.label).codes.copy(), device="cuda", dtype=torch.long)
train = np.where(d.split == "train")[0]
mean = torch.tensor([0.485, 0.456, 0.406], device="cuda")[:, None, None]
std = torch.tensor([0.229, 0.224, 0.225], device="cuda")[:, None, None]


def batch(ii):
    return (
        torch.tensor(x.reshape(-1, 224, 224, 3)[ii], device="cuda").permute(0, 3, 1, 2)
        / 255
        - mean
    ) / std


for name in ["resnet18", "efficientnet_b0"]:
    model = getattr(models, name)(weights="DEFAULT")
    if name == "resnet18":
        model.fc = torch.nn.Linear(512, 7)
    else:
        model.classifier[1] = torch.nn.Linear(1280, 7)
    model.cuda()
    opt = torch.optim.AdamW(model.parameters(), lr=0.00025)
    rng = np.random.default_rng(42)
    for epoch in range(6):
        model.train()
        idx = rng.permutation(train)
        for i in range(0, len(idx), 24):
            ii = idx[i : i + 24]
            b = batch(ii * 4 + rng.integers(1, 4, len(ii)))
            opt.zero_grad()
            loss = torch.nn.functional.cross_entropy(model(b), y[ii])
            loss.backward()
            opt.step()
        print(name, epoch, float(loss.detach()), flush=True)
    torch.save(model.state_dict(), out / (name + ".pt"))
    model.eval()
    with torch.no_grad():
        logits = torch.cat(
            [
                model(batch(ii)).cpu()
                for ii in np.array_split(np.arange(len(d) * 4), 250)
            ]
        )
    np.save(out / (name + ".npy"), logits.numpy().reshape(-1, 4, 7))
