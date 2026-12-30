"""Offline prospective acquisition schedule and measured-log validation."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

META = ["specimen", "label", "split", "sensor"]
SITE = ["site", "x_mm", "y_mm"]
MEASURE = ["actual_x_mm", "actual_y_mm", "move_ms", "contact_ms", "energy_j", "peak_n"]
LOG = ["contact_id", "rest_id", "frame_sha256"]


def plan(sites, seed):
    s = sites[META + SITE].copy()
    if s.empty or s.isna().any().any() or not set(s.split) <= {"pilot", "confirmation"}:
        raise ValueError("Missing or invalid site metadata")
    if not np.isfinite(s[["x_mm", "y_mm"]].to_numpy(float)).all():
        raise ValueError("Invalid coordinates")
    rng = np.random.default_rng(seed)
    rows = []
    for _, g in s.groupby("specimen"):
        if len(g) != 4 or len(g[META].drop_duplicates()) != 1 or g.site.nunique() != 4 or len(
                g[["x_mm", "y_mm"]].drop_duplicates()) != 4:
            raise ValueError("Require a single specimen, split, sensor and four unique sites")
        group = g.sort_values("site").iloc[rng.permutation(4)].copy()
        group["order"] = range(1, 5)
        rows.append(group)
    return pd.concat(rows, ignore_index=True).reindex(columns=META + SITE + ["order"] + LOG + MEASURE)


def validate(schedule, log):
    for frame in [schedule, log]:
        if frame.duplicated(["specimen", "order"]).any():
            raise ValueError("Duplicate visit")
    keys = META + SITE + ["order"]
    ordered = log.sort_values(["specimen", "order"]).reset_index(drop=True)
    if not ordered[keys].equals(schedule[keys].reset_index(drop=True)):
        raise ValueError("Schedule mismatch")
    if ordered[LOG].isna().any().any() or ordered[LOG].astype(str).apply(
            lambda col: col.str.strip().eq("")).any().any():
        raise ValueError("Missing recording identifiers")
    sha = ordered.frame_sha256.str.lower()
    if (ordered.contact_id.duplicated().any() or sha.duplicated().any() or
            not sha.str.fullmatch("[0-9a-f]{64}").all()):
        raise ValueError("Missing or repeated contact")
    if (not np.isfinite(ordered[MEASURE].to_numpy(float)).all() or
            (ordered[["move_ms", "energy_j"]] < 0).any().any() or
            (ordered[["contact_ms", "peak_n"]] <= 0).any().any()):
        raise ValueError("Invalid measurements")
    displacement = np.hypot(ordered.actual_x_mm-ordered.x_mm, ordered.actual_y_mm-ordered.y_mm)
    return ordered.assign(target_error_mm=displacement).groupby("specimen").agg(
        elapsed_move_ms=("move_ms", "sum"), elapsed_touch_ms=("contact_ms", "sum"),
        total_j=("energy_j", "sum"), max_error_mm=("target_error_mm", "max"))


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("sites", type=Path)
    cli.add_argument("--log", type=Path)
    cli.add_argument("--seed", type=int, default=42)
    args = cli.parse_args()
    types = {k: str for k in META+["site"]+LOG}
    expected = plan(pd.read_csv(args.sites, dtype=types), args.seed)
    if args.log:
        print(validate(expected, pd.read_csv(args.log, dtype=types)).to_csv())
    else:
        print(expected.to_csv(index=False, lineterminator="\n"), end="")
