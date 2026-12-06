"""Bounded, pinned VidTouch weave method-transfer pilot."""
import argparse
import json
from pathlib import Path
import subprocess
from time import perf_counter
from urllib.parse import quote
from urllib.request import urlopen

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score
from threadpoolctl import threadpool_limits

from .final_research_models import geometry, predict_probe, train_probe, train_prototypes
from .finalist_data import dump
from .finalist_metrics import uncertainty
from .sequence_io import sha256_file
from .specimens import stable_key
from .sprint_sparsh import WEIGHTS_SHA256, encoder, sparsh_image
from .upgrade_failure import BASE, GEOMETRY, evaluate, meta_model, splits

REVISION = "0e23af023af1dacc6f5cbffcdff4280fb0c483af"
LIMIT = 300_000_000
CONF = ["confidence", "margin", "entropy"]


def freeze(cache, out):
    ledger = dict((path, digest) for digest, path in (
        line.split(maxsplit=1) for line in (cache / "checksums.sha256").read_text().splitlines()))
    assets = {"fabrics.csv": "metadata/fabrics.csv", "metadata.csv": "TACs/metadata.csv",
              "LICENSE": "LICENSE", "fabric_common_v2.json": "splits/fabric_common_v2.json",
              "release_manifest.json": "release_manifest.json"}
    for filename, path in assets.items():
        if sha256_file(cache / filename) != ledger[path]:
            raise ValueError(f"VidTouch metadata hash differs for {path}")
    fabrics = pd.read_csv(cache / "fabrics.csv", dtype={"fabric_id": str}).set_index("fabric_id")
    clips = pd.read_csv(cache / "metadata.csv", dtype={"fabric_id": str}).sort_values("file_name")
    split = json.loads((cache / "fabric_common_v2.json").read_text())
    ids = {key: set(split[f"{key}_ids"]) for key in ("train", "val", "test")}
    if any(ids[a] & ids[b] for a, b in (("train", "val"), ("train", "test"), ("val", "test"))):
        raise ValueError("Official VidTouch split overlaps")
    common = set(split["metadata"]["label_filter"]["allowed_labels"]["weave"])
    counts = fabrics.loc[sorted(ids["train"])].weave.value_counts()
    labels = sorted(common, key=lambda name: (-counts.get(name, 0), name))[:2]
    plan = []
    for part, group in ids.items():
        for label in labels:
            eligible = [key for key in group if fabrics.at[key, "weave"] == label]
            selected = sorted(eligible, key=lambda key: stable_key(key, 42))[:8 if part == "train" else 4]
            if len(selected) < (6 if part == "train" else 2):
                raise RuntimeError("Underpowered VidTouch metadata pilot")
            for key in selected:
                clip = clips[clips.fabric_id == key].iloc[0]
                if clip.weave != label or clip.split != ("validation" if part == "val" else part):
                    raise ValueError("Clip annotations disagree with its specimen or split")
                path = "TACs/" + clip.file_name
                plan.append({"material_id": key, "cluster": key, "split": part, "label": label,
                             "path": path, "sha256": ledger[path]})
    out.mkdir(parents=True, exist_ok=False)
    dump(out / "pilot_lock.json", {
        "revision": REVISION, "dataset": "AQUILA-espresso/VidTouch", "license": "CC BY 4.0",
        "official_split_sha256": ledger["splits/fabric_common_v2.json"],
        "published_checksum_file_sha256": sha256_file(cache / "checksums.sha256"),
        "metadata_hashes": {path: ledger[path] for path in assets.values()}, "checkpoint": WEIGHTS_SHA256,
        "mapping": {label: label for label in labels}, "rct_mapping": None, "seed": 42,
        "checkpoint_non_overlap": "unverified", "session_ids": None, "observations": plan,
        "protocol_sha256": sha256_file(Path("docs/competitive_upgrade_external.md")),
    })
    print(f"Recorded pilot before decoding {len(plan)} pinned videos: {labels}")


def obtain(cache, path, digest, used):
    local = cache / Path(path).name
    temporary = local.with_suffix(".tmp")
    if not local.exists():
        url = f"https://huggingface.co/datasets/AQUILA-espresso/VidTouch/resolve/{REVISION}/{quote(path)}"
        with urlopen(url, timeout=35) as response, temporary.open("wb") as dest:
            length = 0
            while block := response.read(1 << 20):
                length += len(block)
                if used + length > LIMIT:
                    raise RuntimeError("External video cap reached")
                dest.write(block)
        if sha256_file(temporary) != digest:
            raise ValueError(f"Downloaded video failed checksum: {path}")
        temporary.replace(local)
    if sha256_file(local) != digest:
        raise ValueError(f"Local external video checksum differs: {path}")
    return local, local.stat().st_size


def extract_rows(rows, cache, model, torch, media, used):
    vectors = {}
    for sid, row in rows.iterrows():
        path, size = obtain(cache, row.path, row.sha256, used)
        used += size
        if used > LIMIT:
            raise RuntimeError("External video cap reached")
        cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-threads", "1", "-i", str(path),
               "-vf", "fps=5,scale=240:320:flags=bilinear", "-frames:v", "16", "-pix_fmt", "rgb24",
               "-f", "rawvideo", "pipe:1"]
        decoded = subprocess.check_output(cmd, timeout=30)
        frames = np.frombuffer(decoded, dtype=np.uint8).reshape(-1, 320, 240, 3).astype(np.int16)
        if len(frames) < 6:
            raise ValueError(f"Too few fixed-window samples: {sid}")
        arrays = [np.concatenate([sparsh_image(frames[i], frames[0]) for i in (end, max(0, end-5))])
                  for end in (len(frames)//2, len(frames)-1)]
        with torch.inference_mode():
            tokens = model.forward_features(torch.from_numpy(np.stack(arrays)).to("cuda"))["x_norm_patchtokens"]
            vectors[sid] = tokens.mean(dim=(0, 1)).cpu().numpy()
        media[sid] = {"frames": len(frames), "bytes": size, "sha256": row.sha256}
    return vectors, used


def recognition(fit, other, vectors):
    if set(fit.material_id) & set(other.material_id):
        raise ValueError("External method transfer overlaps specimens")
    model = train_probe(fit, vectors, BASE, 42)
    raw = predict_probe(model, other, vectors)
    labels = model[1].classes_
    pred = labels[raw.argmax(axis=1)]
    centers = train_prototypes(fit, vectors)
    g = geometry(other, vectors, centers, pred)
    return pd.DataFrame({"predicted": pred, "error": pred != other.label, **uncertainty(raw)},
                        index=other.index).join(g[GEOMETRY]), raw


def execute(cache, out, owner):
    import torch
    t0 = perf_counter()
    model = encoder(owner / "data/rct/sprint-sparsh/source",
                    owner / "data/rct/sprint-sparsh/dino_vitsmall.safetensors").to("cuda")
    torch.cuda.reset_peak_memory_stats()
    plan = json.loads((out / "pilot_lock.json").read_text())
    rows = pd.DataFrame(plan["observations"]).set_index("path", drop=False)
    train, val, test = [rows[rows.split == split] for split in ("train", "val", "test")]
    media = {}
    vectors, byte_count = extract_rows(pd.concat([train, val]), cache, model, torch, media, 0)
    inner = pd.concat([recognition(fit, assess, vectors)[0]
                       for fit, assess in splits(train, 2, 42)])
    if inner.error.nunique() < 2:
        raise ValueError("External training OOF errors have a single outcome")
    val_score, _ = recognition(train, val, vectors)
    specs = {"F5": CONF, "F6": CONF + GEOMETRY}
    heads = {name: meta_model(inner, cols, .05) for name, cols in specs.items()}
    thresholds = {name: float(np.median(head.predict_proba(val_score[specs[name]])[:, 1]))
                  for name, head in heads.items()}
    dump(out / "selection_lock.json", {"F5_F6_C": .05, "thresholds": thresholds,
                                      "selection": "Fixed protocol; validation medians, then test video decoding",
                                      "fit_fabrics": sorted(train.material_id),
                                      "validation_fabrics": sorted(val.material_id),
                                      "code_commit": subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()})
    held, byte_count = extract_rows(test, cache, model, torch, media, byte_count)
    scored, probability = recognition(train, test, {**vectors, **held})
    known = sorted(train.label.unique())
    for i, name in enumerate(known):
        scored[f"p_{name}"] = probability[:, i]
    summaries = {}
    for name, head in heads.items():
        risk = head.predict_proba(scored[specs[name]])[:, 1]
        accept = risk <= thresholds[name]
        scored[f"{name}_risk"] = risk
        scored[f"{name}_accept"] = accept
        outcome = scored.error.to_numpy()
        summaries[name] = evaluate(outcome, risk, accept)
        p = np.clip(risk, 1e-12, 1 - 1e-12)
        summaries[name]["brier"] = float(np.mean((p-outcome)**2))
        summaries[name]["nll"] = float(np.mean(-np.where(outcome, np.log(p), np.log1p(-p))))
    scored.join(test[["label","material_id"]]).to_csv(out / "predictions_test.csv")
    dump(out / "metrics.json", {
        "status": "DESCRIPTIVE PILOT", "split_fabric_counts": rows.split.value_counts().to_dict(),
        "test_per_class": {name: {"n": int(mask.sum()),
                                    "correct": int((mask & (scored.predicted == test.label)).sum())}
                           for name in known for mask in [test.label == name]},
        "accuracy": accuracy_score(test.label, scored.predicted),
        "macro_f1": f1_score(test.label, scored.predicted, labels=known, average="macro", zero_division=0),
        "train_majority_accuracy": float((test.label == train.label.mode()[0]).mean()),
        "reliability": summaries, "video_bytes": byte_count, "media": media,
        "gpu_peak_bytes": torch.cuda.max_memory_allocated(), "seconds": perf_counter()-t0,
    })
    print(f"VidTouch transfer scored {len(test)} held-out fabrics. Downloaded cohort {byte_count} bytes.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--owner", type=Path, required=True)
    p.add_argument("--cache", type=Path, default=Path(".cache/vidtouch"))
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("mode", choices=("freeze", "execute"))
    args = p.parse_args()
    with threadpool_limits(limits=2):
        if args.mode == "freeze":
            freeze(args.cache, args.out)
        else:
            execute(args.cache, args.out, args.owner)
