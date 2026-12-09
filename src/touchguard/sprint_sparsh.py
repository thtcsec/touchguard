"""Extract frozen Sparsh DINO-Small features from checksum-pinned RCT inputs."""
import argparse
import hashlib
from io import BytesIO
from importlib import import_module
from pathlib import Path
import subprocess
import sys
from time import perf_counter
from types import ModuleType
from zipfile import ZipFile

import joblib
import numpy as np
from PIL import Image

from .finalist_data import order_archive_frames
from .sequence_io import sha256_file
from .splits import read_table
from .sprint_features import rest_member

WEIGHTS_SHA256 = "4126ba669f0fbe62b50893f46185d021f86d7a3dc671ac6397b2e9e3b9aeb8b8"
SOURCE_COMMIT = "fee6a05a97330eca014b59c71ac41596fe3974a7"


def encoder(source, weights):
    from safetensors.torch import load_file

    upstream = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
    result = subprocess.check_output(["git", "-C", str(source), "status", "--porcelain"], text=True)
    if upstream != SOURCE_COMMIT or result.strip() or sha256_file(weights) != WEIGHTS_SHA256:
        raise ValueError("Sparsh source or checkpoint differs from pinned inputs")
    # Import the official encoder and layers without initializing unrelated Lightning task modules.
    sys.path.insert(0, str(source.resolve()))
    parent = ModuleType("tactile_ssl.model")
    parent.__path__ = [str(source.resolve() / "tactile_ssl/model")]
    sys.modules["tactile_ssl.model"] = parent
    layers = ModuleType("tactile_ssl.model.layers")
    layers.__path__ = [str(source.resolve() / "tactile_ssl/model/layers")]
    sys.modules[layers.__name__] = layers
    for module, fields in {
        "mlp": ("Mlp",), "attention": ("MemEffAttention",), "block": ("NestedTensorBlock",),
        "patch_embed": ("PatchEmbed", "PatchEmbed3D", "SinusoidalEmbed"),
        "swiglu_ffn": ("SwiGLUFFNFused",),
    }.items():
        implementation = import_module(f"{layers.__name__}.{module}")
        for field in fields:
            setattr(layers, field, getattr(implementation, field))
    from tactile_ssl.model.vision_transformer import vit_small

    model = vit_small(img_size=(320, 240), in_chans=6, pos_embed_fn="sinusoidal", num_register_tokens=1)
    model.load_state_dict(load_file(str(weights)), strict=True)
    return model.eval().requires_grad_(False)


def decode(raw):
    with Image.open(BytesIO(raw)) as img:
        return np.asarray(img.convert("RGB"), dtype=np.int16)


def sparsh_image(image, rest):
    delta = np.clip(image - rest + 127, 0, 255).astype(np.uint8)
    frame = Image.fromarray(delta)
    if frame.width > frame.height:
        frame = frame.transpose(Image.Transpose.ROTATE_270)
    height = int(frame.width * 4 / 3)
    if frame.height > height:
        offset = (frame.height - height) // 2
        frame = frame.crop((0, offset, frame.width, offset + height))
    return np.asarray(frame.resize((240, 320), Image.Resampling.BILINEAR), dtype=np.float32).transpose(2, 0, 1) / 255


def same_shape_background(read_frame, image, index):
    """Use the earliest matching geometry at or before the current frame."""
    for earlier_index in range(index):
        earlier = read_frame(earlier_index)
        if earlier.shape == image.shape:
            return earlier_index, earlier
    return index, image


def extract(args):
    import torch
    if not torch.cuda.is_available() and args.device == "cuda":
        raise RuntimeError("Requested CUDA is unavailable in the optional Sparsh environment")
    started = perf_counter()
    torch.manual_seed(42)
    device = torch.device(args.device)
    model = encoder(args.source, args.weights).to(device)
    rows = read_table(args.manifest)
    if args.out.exists():
        raise FileExistsError(f"Refusing to overwrite feature cache: {args.out}")
    rests, vectors, fallback_contacts, fallback_trace = {}, {}, set(), []
    if args.device == "cuda":
        torch.cuda.reset_peak_memory_stats()
    parameter_count = sum(p.numel() for p in model.parameters())
    batch, identifiers = [], []
    root = args.root.resolve()

    def flush():
        images = torch.from_numpy(np.stack(batch)).to(device)
        tokens = model.forward_features(images)["x_norm_patchtokens"].mean(dim=1)
        for sid, vector in zip(identifiers, tokens.cpu().numpy().reshape(-1, 2, 384).mean(axis=1), strict=True):
            vectors[sid] = vector
        batch.clear()
        identifiers.clear()

    with ZipFile(args.archive) as z, torch.inference_mode():
        for index, (sid, sequence) in enumerate(rows.groupby("sequence_id", sort=True)):
            sequence = order_archive_frames(sequence)
            member = rest_member(sequence.iloc[0])
            if member not in rests:
                rests[member] = decode(z.read(member))
            rest = rests[member]
            contact_images = {}
            local_backgrounds = {}

            def verified_image(index):
                row = sequence.iloc[index]
                path = (root / row.relative_image_path).resolve()
                if not path.is_relative_to(root):
                    raise ValueError("Sparsh sample escaped RCT root")
                data = path.read_bytes()
                if hashlib.md5(data).hexdigest() != row.md5:
                    raise ValueError(f"Sparsh frame changed: {sid}")
                return decode(data)

            for end in (len(sequence) // 2, len(sequence) - 1):
                pair = []
                for i in (end, max(0, end - 5)):
                    if i not in contact_images:
                        image = verified_image(i)
                        background = rest
                        mismatch = image.shape != rest.shape
                        if mismatch:
                            fallback_contacts.add(sid)
                        if mismatch or args.background == "shallow":
                            if image.shape not in local_backgrounds:
                                local_backgrounds[image.shape] = same_shape_background(verified_image, image, i)
                            earlier_index, background = local_backgrounds[image.shape]
                            if mismatch:
                                fallback_trace.append({"sequence_id": sid, "frame": i, "reference": earlier_index,
                                                       "frame_shape": list(image.shape), "rest_shape": list(rest.shape)})
                        contact_images[i] = sparsh_image(image, background)
                    pair.append(contact_images[i])
                batch.append(np.concatenate(pair))
            identifiers.append(sid)
            if len(identifiers) == args.batch:
                flush()
            if index % 300 == 0:
                print(f"Queued paired depth windows for {index + 1} contacts", flush=True)
        if batch:
            flush()
    provenance = {
        "source_commit": SOURCE_COMMIT, "weights_sha256": WEIGHTS_SHA256,
        "parameters": parameter_count, "window_batch": 2 * args.batch,
        "device": str(device), "torch": str(torch.__version__), "cuda": torch.version.cuda,
        "gpu": torch.cuda.get_device_name() if args.device == "cuda" else None,
        "peak_allocated_vram_bytes": torch.cuda.max_memory_allocated() if args.device == "cuda" else 0,
        "peak_reserved_vram_bytes": torch.cuda.max_memory_reserved() if args.device == "cuda" else 0,
        "mismatched_background_fallback": sorted(fallback_contacts),
        "fallback_trace": fallback_trace,
        "background_mode": args.background,
        "seconds": perf_counter() - started,
        "transform": "RGB rest subtraction, clockwise landscape rotation, bilinear 320x240, two stride-five depth windows; mean patch and window pooling",
    }
    joblib.dump({"manifest_sha256": sha256_file(args.manifest), "vectors": vectors,
                 "provenance": provenance}, args.out, compress=3)
    print(provenance, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path("data/rct/sprint-sparsh/source"))
    parser.add_argument("--weights", type=Path, default=Path("data/rct/sprint-sparsh/dino_vitsmall.safetensors"))
    parser.add_argument("--manifest", type=Path, default=Path("reports/category/manifest.csv"))
    parser.add_argument("--archive", type=Path, default=Path("data/raw/rct_dataset.zip"))
    parser.add_argument("--root", type=Path, default=Path("data/rct/rct_dataset"))
    parser.add_argument("--out", type=Path, default=Path("data/rct/sprint-sparsh/features.joblib"))
    parser.add_argument("--device", choices=("cuda", "cpu"), default="cuda")
    parser.add_argument("--batch", type=int, choices=(1, 2, 4, 8, 16), default=8)
    parser.add_argument("--background", choices=("archive", "shallow"), default="archive")
    extract(parser.parse_args())
