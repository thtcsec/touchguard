"""Touch-Ex native train partition used only as a frozen transfer benchmark."""
from pathlib import Path
import sys
import hashlib

import numpy as np
import pandas as pd

from .touch_ex import label_for, decode, encoder, sparsh_image, fetch

SHA = [
    "f1db16e363c74b8609d230d42f9f4941d1c20ea92c57383374afc649d8aea713",
    "e9b090f1fe299f753f80a226e9b36fe77273bbc24aecba36fc7d6b0ac919dd77",
    "836100f4df462da9a8e20b59b40cdefaf120401fb1df1cb4a33b6b131a1dcf06",
    "10c1f76ba570abf6e9028db1cf4348954f3475a2e0f3539a9622a5ec61072ea6",
]


def mapping(obj, region, material):
    extra = {"cardboard": "Paper_Cardboard", "tissue paper": "Paper_Cardboard",
             "wood": "Wood_Bamboo_Cork"}
    return extra.get(material, label_for(obj, region, material))


def extract(owner, folder):
    import pyarrow.parquet as pq
    import torch

    folder.mkdir(parents=True, exist_ok=True)
    base = owner / "data/rct/sprint-sparsh"
    model = encoder(base / "source", base / "dino_vitsmall.safetensors").cuda()
    rest = decode(fetch(folder, "baseline.jpg", "baseline.jpg",
                          "2de4fa56fd1d70bd02524685384651391d929cbe2318af7df055e2f206e3a928").read_bytes())
    old = pd.read_csv("reports/v2-alpha1/touch_ex_inventory.csv")
    seen = set(old.sample_sha256.dropna())
    records, features, batch = [], [], []

    def flush():
        with torch.inference_mode():
            tok = model.forward_features(torch.from_numpy(np.stack(batch)).cuda())
            features.extend(tok["x_norm_patchtokens"].mean(1).cpu().numpy().reshape(-1, 2, 384).mean(1))
        batch.clear()

    fields = ["object", "region", "material", "motion", "force_level"]
    for i, sha in enumerate(SHA):
        path = fetch(folder, f"train-{i}.parquet", f"data/train-{i:05d}-of-00004.parquet", sha)
        table = pq.ParquetFile(path)
        for chunk in table.iter_batches(batch_size=1200, columns=fields+["interaction_id", "frame_num", "image"]):
            raw = chunk.to_pandas()
            raw["ordinal"] = raw.frame_num.astype(int)
            for key, group in raw.groupby("interaction_id", sort=False):
                g = group.sort_values("ordinal")
                if g.ordinal.tolist() != list(range(1, 121)) or not g[fields].nunique().eq(1).all():
                    raise ValueError(f"Malformed interaction {key}")
                meta = g.iloc[0][fields].to_dict()
                label = mapping(meta["object"], meta["region"], meta["material"])
                record = dict(contact="train/"+key, novel_category=meta["object"] not in set(old.object),
                              label=label, status="excluded", **meta)
                records.append(record)
                if not label:
                    continue
                images = [decode(g.image.iloc[j]["bytes"]) for j in (60, 55, 119, 114)]
                digest = hashlib.sha256(np.stack(images).tobytes()).hexdigest()
                record["sample_sha256"] = digest
                if digest in seen:
                    record["status"] = "duplicate"
                    continue
                seen.add(digest)
                if any(x.shape != rest.shape for x in images):
                    raise ValueError("Geometry mismatch")
                record["status"] = "included"
                batch.extend(np.stack([sparsh_image(x, rest) for x in images]).reshape(2, 6, 320, 240))
                if len(batch) == 16:
                    flush()
        print(i, len(records), len(features), flush=True)
    if batch:
        flush()
    inventory = pd.DataFrame(records)
    if len(inventory) != 1008 or not inventory.contact.is_unique:
        raise ValueError("Check native interaction coverage")
    inventory.to_csv(folder / "inventory.csv", index=False)
    ids = inventory.loc[inventory.status == "included", "contact"].to_numpy(dtype=str)
    np.savez(folder / "touch-ex.npz", ids=ids, x=np.stack(features))


if __name__ == "__main__":
    extract(Path(sys.argv[1]), Path(sys.argv[2]))
