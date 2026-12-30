"""Range-read pinned TacQuad contact windows, including split ZIP boundaries."""
import csv
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import io
from pathlib import Path
import struct
import subprocess
import sys
import zipfile
import zlib

import numpy as np
import pandas as pd

from .sprint_sparsh import encoder, decode, sparsh_image

SIZE = 10737418240
URL = ("https://huggingface.co/datasets/xxuan01/TacQuad/resolve/"
       "7b46e7836f6688788eb52e6988d563ea334f5dd0/tacquad.zip.00")


def fetch(path, part, span, size):
    if not path.exists() or path.stat().st_size != size:
        subprocess.run(["curl.exe" if sys.platform == "win32" else "curl", "-fsSL",
                        "--max-time", "50", "--retry", "3", "--max-filesize", str(size),
                        "-r", span, URL+str(part), "-o", str(path)], check=True)
    if path.stat().st_size != size:
        raise ValueError(span)
    return path.read_bytes()


def windows(folder):
    folder.mkdir(exist_ok=True, parents=True)
    idx = fetch(folder/"index", 7, "-40551814", 40551814)
    if sha256(idx).hexdigest() != "d24175d8218537c2255ce37187e610e164591926ca4a0e36e55c77be6d27dd76":
        raise ValueError("Wrong ZIP directory")
    with zipfile.ZipFile(io.BytesIO(idx)) as z:
        files = z.infolist()
        offset = files[0].header_offset
        lookup = {i.filename: (i, j.header_offset-i.header_offset) for i, j in zip(files, files[1:])}

    def member(name):
        info, length = lookup[name]
        pos = info.header_offset - offset
        blocks = []
        while length:
            part, start = divmod(pos, SIZE)
            count = min(length, SIZE-start)
            blocks.append(fetch(folder/str(pos), part+1, f"{start}-{start+count-1}", count))
            pos += count
            length -= count
        buf = b"".join(blocks)
        n, m = struct.unpack_from("<HH", buf, 26)
        if buf[30:30+n].decode() != name:
            raise ValueError(name)
        raw = buf[30+n+m:30+n+m+info.compress_size]
        if info.compress_type == 8:
            raw = zlib.decompress(raw, -15)
        if zlib.crc32(raw) != info.CRC or len(raw) != info.file_size:
            raise ValueError("Corrupt member")
        return raw

    meta = {}
    for scene in ["fine", "indoor", "outdoor"]:
        data = member(f"contact_{scene}.csv").decode("utf8")
        for row in csv.reader(io.StringIO(data)):
            if row:
                meta[scene, row[0]] = row[1:5]
    records, paths = [], []
    for group in pd.read_csv("docs/tacquad6.csv").itertuples():
        for obj in group.folders.split("|"):
            g0, g1, d0, d1 = map(int, meta[group.scene, obj])
            for sensor, start, end in [("digit", d0, d1), ("gelsight", g0, g1)]:
                mid = (start+end)//2
                frames = [0, mid, mid-5, end-1, end-6]
                keys = [f"data_{group.scene}/{obj}/{sensor}/{k}.png" for k in frames]
                if min(frames[1:]) < start or start <= 0 or len(set(frames)) != 5 or not all(
                        key in lookup for key in keys):
                    print("invalid", obj, sensor, frames, flush=True)
                    continue
                records.append(dict(material_id=group.scene+"/"+obj, label=group.label, sensor=sensor,
                                    start=start, end=end, frames=" ".join(map(str, frames))))
                paths.extend(keys)
    print("members", len(paths), flush=True)
    hashes, features = [], []
    with ThreadPoolExecutor(8) as pool:
        images = []
        for buf in pool.map(member, paths):
            images.append(decode(buf))
            if len(images) == 5:
                raw = np.stack(images)
                hashes.append(sha256(raw[1:].tobytes()).hexdigest())
                if any(np.array_equal(images[0], a) for a in images[1:]):
                    raise ValueError("Repeated reference")
                features.append(np.stack([sparsh_image(a, images[0]) for a in images[1:]]))
                images.clear()
    df = pd.DataFrame(records)
    df["digest"] = hashes
    df["included"] = (df.groupby("material_id").sensor.transform("size") == 2) & ~df.material_id.isin(
        df[df.digest.duplicated(False)].material_id)
    df.to_csv(folder/"tac.csv", index=False)
    return np.stack(features)


def extract(owner, folder):
    x = windows(folder)
    import torch
    base = owner/"data/rct/sprint-sparsh"
    net = encoder(base/"source", base/"dino_vitsmall.safetensors").cuda().eval()
    vectors = []
    with torch.inference_mode():
        for i in range(0, len(x), 8):
            t = torch.from_numpy(x[i:i+8].reshape(-1, 6, 320, 240)).cuda()
            out = net.forward_features(t)["x_norm_patchtokens"].mean(1)
            vectors.extend(out.cpu().numpy().reshape(-1, 2, 384).mean(1))
    np.save(folder/"tac.npy", vectors)


if __name__ == "__main__":
    extract(Path(sys.argv[1]), Path(sys.argv[2]))
