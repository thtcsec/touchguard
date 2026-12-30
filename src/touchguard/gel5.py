"""Fetch pinned GelSight metadata and distinct grasps via HTTP ranges. Never unpickle."""
import hashlib
import json
from pathlib import Path
import pickletools
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
import zipfile
import zlib

import numpy as np

URL = ("https://huggingface.co/datasets/mburgjr/GelSight-YoungsModulus/resolve/"
       "288be3dd295c3b67220df74da98a125e37231dfd/gelsight_youngs_modulus_dataset.zip")
START = 20696184250


def download(folder):
    folder.mkdir(exist_ok=True, parents=True)
    index = folder / "index"

    def fetch(path, span, size):
        if not path.exists() or path.stat().st_size != size:
            subprocess.run(["curl.exe" if sys.platform == "win32" else "curl", "-fsSL",
                            "--max-time", "70", "--retry", "3", "--max-filesize", str(size),
                            "-r", span, URL, "-o", str(path)], check=True)
        if path.stat().st_size != size:
            raise ValueError(span)

    fetch(index, "-5079176", 5079176)
    if hashlib.sha256(index.read_bytes()).hexdigest() != "a721dbba910aa63e916b6fc659c5e89326ee7005ed3fa777f73b9c713dcd91d0":
        raise ValueError("Archive index changed")
    with zipfile.ZipFile(index) as z:
        files = z.infolist()

    def get(pair):
        i, j = pair
        start = START + i.header_offset
        size = (j.header_offset if j else 0) - i.header_offset
        dest = folder / str(start)
        fetch(dest, f"{start}-{start+size-1}", size)
        buf = dest.read_bytes()
        offset = 30 + sum(struct.unpack_from("<HH", buf, 26))
        if buf[30:30+len(i.filename)] != i.filename.encode():
            raise ValueError("Unexpected archive member")
        raw = buf[offset:offset+i.compress_size]
        if i.compress_type == 8:
            raw = zlib.decompress(raw, -15)
        if zlib.crc32(raw) != i.CRC or len(raw) != i.file_size:
            raise ValueError("Archive CRC mismatch")
        return i.filename, raw

    with ThreadPoolExecutor(8) as pool:
        items = list(zip(files, files[1:] + [None]))
        meta = {n.split("/")[1]: json.loads(b) for n, b in pool.map(
            get, [p for p in items if p[0].filename.endswith("/metadata.json")])}
        (folder / "metadata.json").write_text(json.dumps(meta))
        print(len(meta), flush=True)
        targets = [p for p in items if p[0].filename.endswith("/augmentation=0/RGB.pkl")
                   and int(p[0].filename.split("/")[2].split("=")[1]) < 4]
        counts = {obj: 0 for obj in meta}
        for p in targets:
            counts[p[0].filename.split("/")[1]] += 1
        targets = [p for p in targets if counts[p[0].filename.split("/")[1]] == 4]
        if len(meta) != 286 or len(targets) != 1136:
            raise ValueError("Unexpected coverage")
        for i in range(0, len(targets), 16):
            yield from pool.map(get, targets[i:i+16])


def frames(buf):
    # Extract only the contiguous data bytes. Do not execute pickle instructions.
    ops = [(op.name, v) for op, v, _ in pickletools.genops(buf)]
    raw, = [v for op, v in ops if op == "BINBYTES"]
    ints = [v for op, v in ops if op.startswith("BININT")]
    if (ints[2:6] != [3, 250, 350, 3] or ("SHORT_BINUNICODE", "f8") not in ops
            or ("SHORT_BINUNICODE", "<") not in ops or ops[ops.index(("BINBYTES", raw))-1][0] != "NEWFALSE"):
        raise ValueError("Unexpected array encoding")
    a = np.frombuffer(raw, "<f8").reshape(3, 250, 350, 3)
    if not np.isfinite(a).all():
        raise ValueError("Unexpected pixel range")
    return a


def extract(owner, folder):
    import torch
    from .sprint_sparsh import encoder, sparsh_image

    base = owner / "data/rct/sprint-sparsh"
    model = encoder(base / "source", base / "dino_vitsmall.safetensors").cuda().eval()
    ids, hashes, batch, vectors = [], [], [], []
    for name, buf in download(folder):
        a = frames(buf)
        if a.min() < 0 or a.max() > 1:
            print("clip", name, a.min(), a.max(), ((a<0)|(a>1)).sum(), flush=True)
        ids.append("/".join(name.split("/")[1:3]))
        hashes.append(hashlib.sha256(a.tobytes()).hexdigest())
        if len(ids) % 100 == 0:
            print(len(ids), flush=True)
        # sparsh_image applies +127. Compensate because the data are already centered.
        x = [sparsh_image(frame*255, 127.) for frame in a]
        batch.extend([np.concatenate([x[1], x[0]]), np.concatenate([x[2], x[1]])])
        if len(batch) == 16:
            with torch.inference_mode():
                z = model.forward_features(torch.from_numpy(np.stack(batch)).cuda())
                vectors.extend(z["x_norm_patchtokens"].mean(1).cpu().numpy().reshape(-1, 2, 384).mean(1))
            batch.clear()
    if batch or len(set(ids)) != 1136:
        raise ValueError("Incomplete coverage")
    np.savez(folder / "features.npz", ids=ids, hashes=hashes, vectors=vectors)


if __name__ == "__main__":
    extract(Path(sys.argv[1]), Path(sys.argv[2]))
