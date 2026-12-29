"""Touch-Ex DIGIT pilot. Download only the three evaluation splits."""
import hashlib
from pathlib import Path
import sys
from urllib.request import urlretrieve

import numpy as np
import pandas as pd

from .first_contact import checked
from .sprint_sparsh import decode, encoder, sparsh_image

REV = "889c8ada115dacb0d5019151ab257ecd757171fb"
FILES = {
    "test_unseen_matched": "6dba6597b775a1fcd90178aca22d10869ff4b4d1ce5edc0d49e659d12e9c6a8f",
    "test_unseen_related": "a79fad9b5b2040e59b069b0a5ae6fcf7fcead146e83dcf92c62e2d8c34143470",
    "validation_unseen_matched": "b68bb405d57b97bc9ffd46488bfc9c02894a910be0a177b183e4982e12fe3398",
}
MAPPING = dict.fromkeys(["rubber", "plastic", "pet plastic", "tpu"], "Plastic_Rubber")
MAPPING.update(metal="Metal", cotton="Textiles_Leather")


def fetch(out, filename, path, digest):
    dest = out / filename
    if not dest.exists():
        urlretrieve(f"https://huggingface.co/datasets/gemixin/touch-ex/resolve/{REV}/{path}", dest)
    return checked(dest, digest)


def label_for(obj, region, material):
    if (obj, region) == ("tin_can", "body"):
        return None
    return MAPPING.get(material.strip().lower())


def prepare(owner, out):
    import torch
    import pyarrow.parquet as pq

    out.mkdir(parents=True, exist_ok=True)
    base = owner / "data/rct/sprint-sparsh"
    model = encoder(base / "source", base / "dino_vitsmall.safetensors").cuda()
    rest = decode(fetch(out, "baseline.jpg", "baseline.jpg",
                        "2de4fa56fd1d70bd02524685384651391d929cbe2318af7df055e2f206e3a928").read_bytes())
    records, vectors, seen = [], [], set()
    for split, sha in FILES.items():
        path = fetch(out, split + ".parquet", f"data/{split}-00000-of-00001.parquet", sha)
        raw = pq.read_table(path).to_pandas()
        raw["ordinal"] = raw.frame_num.astype(int)
        for key, group in raw.groupby("interaction_id"):
            g = group.sort_values("ordinal")
            fields = ["object", "region", "material", "force_level", "motion"]
            if g.ordinal.tolist() != list(range(1, 121)) or not g[fields].nunique().eq(1).all():
                raise ValueError(f"Malformed interaction {key}")
            meta = g.iloc[0][fields].to_dict()
            label = label_for(meta["object"], meta["region"], meta["material"])
            record = dict(split=split, contact=key, label=label, **meta)
            records.append(record)
            if not label:
                continue
            images = [decode(g.image.iloc[i]["bytes"]) for i in (60, 55, 119, 114)]
            digest = hashlib.sha256(np.stack(images).tobytes()).hexdigest()
            if digest in seen or any(x.shape != rest.shape for x in images):
                raise ValueError(f"Duplicate or geometry mismatch {key}")
            record["sample_sha256"] = digest
            seen.add(digest)
            x = np.stack([sparsh_image(im, rest) for im in images]).reshape(2, 6, 320, 240)
            with torch.inference_mode():
                tokens = model.forward_features(torch.from_numpy(x).cuda())
                vectors.append(tokens["x_norm_patchtokens"].mean(1).cpu().numpy())
        print(split, len(records), len(vectors), flush=True)
    meta = pd.DataFrame(records)
    if meta.contact.duplicated().any() or meta.groupby("object").split.nunique().max() != 1:
        raise ValueError("Touch-Ex object or contact overlap")
    meta.to_csv(out / "touch_ex_inventory.csv", index=False)
    np.savez(out / "touch_ex.npz", windows=np.stack(vectors),
             ids=meta.loc[meta.label.notna(), "contact"].to_numpy(dtype=str))


if __name__ == "__main__":
    prepare(Path(sys.argv[1]), Path(sys.argv[2]))
