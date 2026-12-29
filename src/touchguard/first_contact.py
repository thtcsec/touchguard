"""One recorded contact per decision. Run from the repository root."""
import argparse
import hashlib
import io
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import joblib
import numpy as np
from PIL import Image
from threadpoolctl import threadpool_limits

from .final_research_models import predict_probe, train_probe
from .finalist_data import order_archive_frames
from .sequence_io import sha256_file
from .splits import read_table

MANIFEST = "1fa929ecbba0a7bbe63a0cfacd866e3497d0f08f1a3dc5d3d9546acc5c33bf32"
BASE = Path("reports")
SPEC = ("incumbent", "logistic", "standard", "catalog", .05)


def checked(path, expected):
    if sha256_file(path) != expected:
        raise ValueError(f"Fingerprint mismatch for {path}")
    return path


def cohort():
    lock = json.loads((BASE / "sprint-sparsh/protocol_lock.json").read_text())
    path = BASE / "finalist/split_duplicate_aware.csv"
    rows = read_table(checked(path, lock["split_sha256"])).set_index("sequence_id")
    for key in ("material_id", "component_id", "cluster"):
        if rows.groupby(key).split.nunique().max() != 1:
            raise ValueError(f"Split overlap in {key}")
    if not rows.index.is_unique:
        raise ValueError("Repeated contact")
    return rows[rows.split.isin(["train", "val"])], lock


def describe(delta):
    # Signed color change and local deformation energy at three relative scales.
    blocks = [delta.mean((0, 1))]
    for step in [0, 1, len(delta) // 12, len(delta) // 4]:
        if step:
            x = np.concatenate([(delta[step:] - delta[:-step]).reshape(-1, 3),
                                (delta[:, step:] - delta[:, :-step]).reshape(-1, 3)])
        else:
            x = delta.reshape(-1, 3)
        x = np.abs(x)
        blocks.extend([x.mean(0), x.std(0), np.percentile(x, [90, 99], axis=0).ravel()])
    return np.concatenate(blocks)


def extract(root, group):
    frames = order_archive_frames(group)
    images = []
    for i in np.linspace(0, len(frames) - 1, 5).round().astype(int):
        row = frames.iloc[i]
        path = (root / row.relative_image_path).resolve()
        if not path.is_relative_to(root):
            raise ValueError("Invalid archive path")
        raw = path.read_bytes()
        if hashlib.md5(raw).hexdigest() != row.md5:
            raise ValueError(f"Changed image {path}")
        with Image.open(io.BytesIO(raw)) as image:
            images.append(image.convert("RGB"))
    result = []
    for size in (24, 128):
        x = np.stack([np.asarray(im.resize((size, size), Image.Resampling.BOX),
                                 dtype=np.float32) for im in images])
        result.append([describe(delta) for delta in x[1:] - x[0]])
    return np.array(result)


def features(owner, rows):
    manifest = read_table(checked(owner / "reports/category/manifest.csv", MANIFEST))
    groups = manifest[manifest.sequence_id.isin(rows.index)].groupby("sequence_id")
    counts = groups.size().reindex(rows.index)
    if not counts.eq(rows.n_frames).all() or not groups.first().label.reindex(rows.index).eq(rows.label).all():
        raise ValueError("Archive disagrees with cohort")
    root = (owner / "data/rct/rct_dataset").resolve()
    with ThreadPoolExecutor(5) as pool:
        values = np.stack(list(pool.map(lambda sid: extract(root, groups.get_group(sid)), rows.index)))
    if not np.isfinite(values).all():
        raise ValueError("Nonfinite descriptor")
    return values


def compare(val, classes, probs, reference="sparsh"):
    from .finalist_metrics import bootstrap_counts, confusion, intervals, scores

    if set(val.split) != {"val"}:
        raise ValueError("Validation only")
    y = np.searchsorted(classes, val.label)
    k = len(classes)
    weights, ids = bootstrap_counts(val.material_id, val.label, 10000, 42)
    cats = sorted(val.material_id.unique())
    names = ("accuracy", "macro_f1", "balanced_accuracy")
    results = {}
    original = probs[reference].argmax(1) == y
    for name in [reference] + sorted(set(probs) - {reference}):
        pred = probs[name].argmax(1)
        correct = y == pred
        parts = np.stack([confusion(y[ids == i], pred[ids == i], k) for i in range(len(cats))])
        matrix = parts.sum(0)
        overall, _, recall, support = scores(matrix)
        per_cat = scores(parts)[0][:, 0]
        dropped = scores(matrix - parts)[0]
        samples = scores((weights @ parts.reshape(len(cats), -1)).reshape(-1, k, k))[0]
        if name == reference:
            base, draws, omitted = overall, samples, dropped
        results[name] = {
            **dict(zip(names, overall.tolist())),
            "correct": int(correct.sum()), "catalog_accuracy": float(per_cat.mean()),
            "accuracy_by_catalog": dict(zip(cats, per_cat.tolist())),
            "accuracy_by_sensor": {str(s): float(correct[val.sensor_id == s].mean())
                                   for s in sorted(val.sensor_id.unique())},
            "support": dict(zip(classes, support.tolist())),
            "recall": dict(zip(classes, recall.tolist())), "confusion": matrix.tolist(),
            "rescues": int((correct & ~original).sum()), "harms": int((~correct & original).sum()),
            "delta": dict(zip(names, (overall - base).tolist())),
            "delta_95": dict(zip(names, intervals(samples - draws))),
            "drop_catalog_delta": {key: dict(zip(names, diff.tolist()))
                                   for key, diff in zip(cats, dropped - omitted)},
        }
        print(name, int(correct.sum()), overall.round(4), np.round(intervals(samples - draws)[:2], 4))
    return results


def evaluate(owner, out, rows, lock, x):
    from .finalist import save_predictions

    train, val = [rows[rows.split == s] for s in ("train", "val")]
    classes = np.asarray(sorted(train.label.unique()))
    path = owner / "data/rct/sprint-sparsh/features.joblib"
    payload = joblib.load(checked(path, lock["features"]["frozen_sha256"]))
    if payload["manifest_sha256"] != MANIFEST:
        raise ValueError("Unexpected embedding manifest")

    def probe(vectors):
        model = train_probe(train, vectors, SPEC, 42)
        np.testing.assert_array_equal(model[1].classes_, classes)
        return predict_probe(model, val, vectors)

    baseline = probe(payload["vectors"])
    ref = read_table(BASE / "final-research/probabilities_val.csv").set_index("sequence_id")
    expected = ref.loc[val.index, [f"incumbent__p_{c}" for c in classes]].to_numpy()
    np.testing.assert_allclose(baseline, expected, rtol=0, atol=1e-12)
    probs = {"sparsh": baseline}
    for name, block in [("rgb24", x[:, 0]), ("rgb128", x[:, 1]), ("deep128", x[:, 1, -1])]:
        aux = probe(dict(zip(rows.index, block.reshape(len(rows), -1))))
        probs[name] = aux
        probs["mix_" + name] = (baseline + aux) / 2
    results = compare(val, classes, probs)
    report = {
        "scope": "Historical validation only", "primary": "mix_rgb128",
        "baseline_max_abs_difference": float(np.max(np.abs(baseline - expected))),
        "split_sha256": lock["split_sha256"], "manifest_sha256": MANIFEST,
        "sparsh_sha256": lock["features"]["frozen_sha256"],
        "descriptor_sha256": hashlib.sha256(x.tobytes()).hexdigest(),
        "classes": classes.tolist(), "results": results,
    }
    out.mkdir(parents=True, exist_ok=True)
    save_predictions(out / "predictions.csv", val, probs, classes)
    (out / "metrics.json").write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--owner", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=BASE / "v2-first-contact")
    args = parser.parse_args()
    rows, lock = cohort()
    with threadpool_limits(limits=2):
        evaluate(args.owner, args.out, rows, lock, features(args.owner, rows))


if __name__ == "__main__":
    main()
