"""Build catalog-disjoint assignments with cross-catalog copy protection."""
from collections import defaultdict
from hashlib import sha256

import numpy as np
import pandas as pd


def stable_key(value, seed):
    return sha256(f"{seed}|{value}".encode()).hexdigest()


def connected_groups(items, links):
    parents = {item: item for item in items}

    def root(item):
        while parents[item] != item:
            parents[item] = parents[parents[item]]
            item = parents[item]
        return item

    for left, right in links:
        lo, hi = sorted((root(left), root(right)))
        parents[hi] = lo
    return {item: root(item) for item in parents}


def catalog_rows(frames):
    fields = ["material_id", "label", "sensor_id", "position_id"]
    if frames[fields + ["sequence_id"]].isna().any().any():
        raise ValueError("Missing sequence identity or category")
    if frames["relative_image_path"].duplicated().any():
        raise ValueError("Repeated path in input manifest")
    if (frames.groupby("sequence_id")[fields].nunique() > 1).any().any():
        raise ValueError("Inconsistent sequence metadata")
    if (frames.groupby("material_id").label.nunique() > 1).any():
        raise ValueError("Inconsistent catalog label")
    return frames.groupby("sequence_id", sort=True)[fields].first().assign(
        n_frames=frames.groupby("sequence_id").size()
    )


def find_copy_links(frames, trajectories):
    """Whole-sequence near copies plus any shared exact byte or decoded frame."""
    exact = set()
    for column in ("md5", "pixel_sha256"):
        for _, members in frames.groupby(column).sequence_id:
            ids = sorted(set(members))
            exact.update((ids[0], sid) for sid in ids[1:])

    by_length = defaultdict(list)
    for sid, pixels in trajectories.items():
        by_length[len(pixels)].append((float(pixels.mean()), sid))
    near = []
    for candidates in by_length.values():
        candidates.sort()
        for i, (brightness, sid) in enumerate(candidates):
            for j in range(i + 1, len(candidates)):
                other_brightness, other = candidates[j]
                if other_brightness - brightness > 0.15:
                    break
                differences = np.abs(trajectories[sid] - trajectories[other]).mean(axis=1)
                if differences.mean() <= 0.15 and differences.max() <= 0.35:
                    near.append(tuple(sorted((sid, other))))
    return sorted(exact), sorted(near)


def make_assignment(contacts, links, seed, val_fraction, test_fraction, duplicate_aware):
    out = contacts.copy()
    copy_groups = connected_groups(out.index, links)
    out["component_id"] = out.index.map(copy_groups)
    if (out.groupby("component_id").label.nunique() > 1).any():
        raise ValueError("Duplicate-connected sequences have conflicting labels")
    catalog_links = [(out.at[a, "material_id"], out.at[b, "material_id"]) for a, b in links]
    groups = connected_groups(out.material_id.unique(), catalog_links if duplicate_aware else [])
    out["cluster"] = out.material_id.map(groups)

    assignment = {}
    for label, group in out.groupby("label"):
        ids = sorted(group.cluster.unique(), key=lambda item: (stable_key(item, seed), item))
        n = len(ids)
        if n < 3:
            raise ValueError(f"{label} has only {n} independent groups across three requested splits")
        n_test = min(max(1, int(n * test_fraction + 0.5)), n - 2)
        n_val = min(max(1, int(n * val_fraction + 0.5)), n - n_test - 1)
        assignment.update(dict(zip(ids, ["test"] * n_test + ["val"] * n_val + ["train"] * (n - n_test - n_val))))
    out["split"] = out.cluster.map(assignment)
    if (out.groupby("material_id").split.nunique() > 1).any():
        raise ValueError("Catalog overlap")
    if duplicate_aware and (out.groupby("component_id").split.nunique() > 1).any():
        raise ValueError("Duplicate leakage")
    return out


def split_inventory(assignment):
    return (
        assignment.groupby(["split", "label"])
        .agg(sequences=("material_id", "size"), catalogs=("material_id", "nunique"),
             independent_groups=("cluster", "nunique"), frames=("n_frames", "sum"))
        .reset_index()
        .to_dict("records")
    )
