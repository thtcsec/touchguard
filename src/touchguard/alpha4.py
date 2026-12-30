"""Frozen nearest replay. The portable input contains scores and XY, no images."""
import argparse
import json
from pathlib import Path
import re
import zipfile

import joblib
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from .first_contact import checked, cohort, MANIFEST
from .finalist_metrics import bootstrap_counts
from .location import menu, outcomes
from .replay import construct_episodes
from .splits import read_table
from .unseen import fit_scores

BASE = Path("reports")
THRESHOLD = 0.9952899960780024
FEE = .05
KEYS = ["contact1_sequence_id", "contact2_sequence_id"]


def prepare(owner, train, rows, lock):
    payload = joblib.load(checked(owner / "data/rct/sprint-sparsh/features.joblib",
                                  lock["features"]["frozen_sha256"]))
    if payload["manifest_sha256"] != MANIFEST:
        raise ValueError("Wrong feature source")

    def matrix(frame):
        return np.stack([payload["vectors"][k] for k in frame.index])

    scores = fit_scores(train, matrix(train), matrix(rows))
    data = pd.DataFrame(scores, index=rows.index, columns=sorted(train.label.unique()))
    poses = []
    for row in rows.itertuples():
        path = (owner / "data/rct/rct_dataset/materials" / f"material_{row.material_id}"
                / "force_data" / f"position_{row.position_id}_sensor_{row.sensor_id}.txt")
        if not path.exists() and row.Index == "0700070__p1__s3":
            poses.append((np.nan,) * 3)
            continue
        trace = re.findall(r"Position: \[([^\]]+)\]", path.read_text())
        xy = np.array([line.split(",")[:2] for line in trace], float)
        poses.append((*xy[0], np.linalg.norm(xy[-1] - xy[0])))
    data[["x", "y", "drift"]] = poses
    return data


def inventory(path):
    with zipfile.ZipFile(path) as z:
        files = [n for n in z.namelist() if n.startswith("rct_dataset/") and not n.endswith("/")]
        pattern = r"calibrat|homograph|intrinsic|extrinsic|pixel_to|camera_matrix|image_to"
        hits = [n for n in files if re.search(pattern, n, re.I)]
        metadata = [n for n in files if n.endswith((".json", ".jsonl", ".md", ".csv"))]
        matches = [n for n in metadata if re.search(pattern.encode(), z.read(n), re.I)]
    return dict(vision_files=sum("/vision/" in n for n in files), metadata=len(metadata),
                filename_hits=hits, metadata_hits=matches, visual_policy_enabled=False)


def choose(geometry):
    if list(geometry) != ["anchor", "candidate", "distance"]:
        raise ValueError("Only geometry and stable identifiers allowed")
    return geometry.sort_values(["anchor", "distance", "candidate"]).drop_duplicates("anchor").index


def replay(rows, pairs, data, reverse=False, rounded=True):
    coords = data[["x", "y"]].dropna()
    xy = coords.to_numpy()
    table = menu(rows, pairs, dict(zip(coords.index, np.round(xy) if rounded else xy)), reverse)
    scores = data.drop(columns=["x", "y", "drift"])
    first = np.sort(scores.loc[table.anchor.unique()].to_numpy())[:, -2:]
    gaps = pd.Series(first[:, 1] - first[:, 0], index=table.anchor.unique())
    table["gap"] = table.anchor.map(gaps)
    table["request"] = table.gap < THRESHOLD
    table["nearest"] = table.index.isin(choose(table[["anchor", "candidate", "distance"]]))
    outcomes(table, scores)
    g = table.groupby("anchor")
    a = table[table.nearest].set_index("anchor").sort_index().copy()
    a["uniform"] = g.change.mean()
    a["varies"] = g.change.nunique() > 1
    a["ties"] = table.distance.eq(g.distance.transform("min")).groupby(table.anchor).sum()
    a["location"] = a.request * (a.change - a.uniform)
    a["repeat"] = a.request * (a.uniform - FEE)
    a["net"] = a.request * (a.change - FEE)
    return table, a


def summarize(table, a):
    r = a[a.request]
    n = len(a)
    w, ids = bootstrap_counts(a.material_id, a.label, 10000, 42)
    weights = w[:, ids]
    un, ix = bootstrap_counts(a.material_id, np.zeros(n), 10000, 42)

    def avg(v, b=weights):
        return (b @ np.asarray(v, float)) / b.sum(1)

    def effect(point, draws):
        return [100 * float(point), *np.quantile(100 * draws, [.025, .975]).tolist()]

    stats = {key: effect(a[key].mean(), avg(a[key])) for key in ("location", "repeat", "net")}
    budget = a.request.mean() * (a.uniform.mean() - FEE)
    draws = avg(a.request) * avg(a.uniform - FEE)
    stats["random_budget"] = effect(budget, draws)
    stats["targeting"] = effect(a.repeat.mean() - budget, avg(a.repeat) - draws)
    np.testing.assert_allclose(a.net, a.repeat + a.location)
    cats = a.groupby("material_id").location
    loo = 100 * (a.location.sum() - cats.sum()) / (n - cats.size())
    best = table.groupby("anchor").change.max().loc[r.index]
    dist = np.ones(1)
    for _, group in table[table.request].groupby("anchor"):
        dist = np.convolve(dist, np.bincount(group.change + 1, minlength=3) / len(group))
    np.testing.assert_allclose(dist.sum(), 1)
    return dict(anchors=n, catalogs=a.material_id.nunique(), actions=len(table),
                correct_first=int((a["first"] == a.label).sum()), requests=len(r),
                requested_catalogs=r.material_id.nunique(), options=int(table.request.sum()),
                informative=int(r.varies.sum()), informative_catalogs=r[r.varies].material_id.nunique(),
                hindsight_fixes=int((best == 1).sum()), unavoidable_harms=int((best == -1).sum()),
                hindsight_net=100 * (best - FEE).sum() / n,
                tied=int((r.ties > 1).sum()), fixes=int((r.change == 1).sum()),
                harms=int((r.change == -1).sum()), points=stats,
                positive_replication=bool(stats["location"][1] > 0),
                uniform_match_or_beat=float(dist[len(r)+int(r.change.sum()):].sum()),
                unstratified=effect(a.location.mean(), avg(a.location, un[:, ix])),
                equal_catalog=100 * cats.mean().mean(), loo=[loo.min(), loo.max()],
                forced_location=100 * (a.change - a.uniform).mean(),
                forced_net=100 * (a.change.mean() - FEE))


def run(out, owner=None):
    out.mkdir(parents=True, exist_ok=True)
    known, lock = cohort()
    train = known[known.split == "train"]
    full = read_table(BASE / "finalist/split_duplicate_aware.csv").set_index("sequence_id")
    threshold = json.loads((BASE / "v2-alpha3-evidence/12/location.json").read_text())["threshold"]
    if threshold != THRESHOLD or full.isna().any().any():
        raise ValueError("Lock mismatch")
    for split in ["val", "test"]:
        rows = full[full.split == split]
        pairs = pd.DataFrame(construct_episodes(rows.reset_index(), seed=42, split=split)[0])
        original = read_table(BASE / f"final-research/pairs_incumbent_{split}.csv")
        np.testing.assert_array_equal(pairs[KEYS], original[KEYS])
        path = out / f"{split}_inputs.csv"
        if owner:
            prepare(owner, train, rows, lock).to_csv(path, float_format="%.17g")
        data = pd.read_csv(path, index_col=0, dtype=str).astype(float)
        np.testing.assert_array_equal(rows.index, data.index)
        np.testing.assert_array_equal(data.columns, sorted(train.label.unique()) + ["x", "y", "drift"])
        missing = ["0700070__p1__s3"] if split == "val" else []
        if (data.index[data.isna().any(axis=1)].tolist() != missing or
                not data.loc[missing].iloc[:, -3:].isna().all().all() or
                not np.isfinite(data.iloc[:, :-3]).all().all() or np.isinf(data).any().any()):
            raise ValueError("Incomplete scores or geometry")
        if split == "val":
            ref = read_table(BASE / "v2-alpha2-evidence/contacts.csv").set_index("sequence_id")
            np.testing.assert_allclose(data.iloc[:, :-3], ref.loc[data.index].filter(regex="^score_"),
                                       atol=1e-6, rtol=0)
        table, a = replay(rows, pairs, data)
        result = summarize(table, a)
        if split == "val":
            np.testing.assert_allclose([len(a), a.request.sum(), a.net.sum(), a.location.sum()],
                                       [159, 20, 4, 1.5])
        for name, kwargs in [("reverse", dict(reverse=True)), ("raw", dict(rounded=False))]:
            t, b = replay(rows, pairs, data, **kwargs)
            result[name] = summarize(t, b)
            if name == "raw":
                result["changed_requested"] = int(((a.candidate != b.candidate) & a.request).sum())
        result.update(contacts=len(rows), pairs=len(pairs), drift=data.drift.quantile([.5, .95, 1]).tolist())
        table.to_csv(out / f"{split}_actions.csv", index=False, float_format="%.17g")
        (out / f"{split}.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
        print(split, result["points"])
    if owner:
        audit = inventory(owner / "data/raw/rct_dataset.zip")
        (out / "vision.json").write_text(json.dumps(audit, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--owner", type=Path)
    parser.add_argument("--out", type=Path, default=BASE / "v2-alpha4-evidence")
    args = parser.parse_args()
    with threadpool_limits(limits=2):
        run(args.out, args.owner)
