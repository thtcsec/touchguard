"""Apply the local policy to new batches of compatible seven-way RCT decision scores."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from .alpha5 import features, rules
from .alpha7 import INPUTS, LIMITS, METHODS, calibrate, family, pair, plan, settle

SOURCE = Path("reports/v2-alpha6-evidence/gel.csv")
CLASSES = ["Crafts", "Metal", "Paper_Cardboard", "Plastic_Rubber",
           "Small_Items", "Textiles_Leather", "Wood_Bamboo_Cork"]


def scores(path):
    s = pd.read_csv(path, dtype={"anchor": str})
    if (list(s) != ["anchor"]+CLASSES or s.anchor.duplicated().any() or s.anchor.isna().any()
            or not s.anchor.str.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_./=:-]*").all()):
        raise ValueError("Expected unique anchor IDs followed by the seven ordered score columns")
    s = s.set_index("anchor").astype(float)
    if not np.isfinite(s.to_numpy()).all():
        raise ValueError("Nonfinite score")
    return s


def decide(first, fetch, *, method="lower", budget=27, fee=.05, mode="skip", limits=None):
    """fetch(anchor) supplies a second score vector only after that request is approved."""
    if first.empty or list(first) != CLASSES or mode not in ("skip", "limited", "open"):
        raise ValueError("Invalid score batch or mode")
    m = rules()[:2]
    gel = pd.read_csv(SOURCE).sort_values("contact")
    p, _, _ = pair(gel[gel.role=="pilot"], CLASSES, m)
    p["family"] = p.material_id.map(family)
    x = features(first.to_numpy())
    d = pd.DataFrame(dict(anchor=first.index, first=first.idxmax(axis=1).to_numpy(),
                          value=m[0](x), margin=-x[:,0]))
    d["material_id"] = d.anchor.str.split("/grasp=").str[0]
    d, _ = calibrate(p, d, 42)
    planned = plan(d[INPUTS], method, budget, fee)
    if not planned.anchor.is_unique:
        raise ValueError("IDs must be unique")

    def acquire(key):
        second = np.asarray(fetch(key), float)
        if second.shape != (len(CLASSES),) or not np.isfinite(second).all():
            raise ValueError("Invalid second observation")
        return CLASSES[np.argmax(first.loc[key].to_numpy()+second)]

    caps = (LIMITS if limits is None else limits) if mode != "open" else None
    result = settle(planned, acquire, caps, skip=mode=="skip")
    log = planned.set_index("anchor").rename(columns={"request":"scheduled"}).join(result)
    log["requested"] = log.scheduled & (log.reason!="skip_limit")
    log["cost"] = fee*log.requested
    return log


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("first", type=Path)
    cli.add_argument("second", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--method", choices=METHODS, default="lower")
    cli.add_argument("--mode", choices=["skip","limited","open"], default="skip")
    cli.add_argument("--fee", type=float, default=.05)
    cli.add_argument("--budget", type=int, default=27)
    cli.add_argument("--limits", type=int, nargs=3, default=list(LIMITS.values()), metavar=("METAL","PLASTIC","WOOD"))
    args = cli.parse_args()
    with threadpool_limits(limits=2):
        one, two = scores(args.first), scores(args.second)
        log = decide(one, lambda k:two.loc[k], method=args.method, mode=args.mode, budget=args.budget,
                     fee=args.fee, limits=dict(zip(LIMITS, args.limits)))
        log.to_csv(args.output, mode="x")
        print(f"{int(log.requested.sum())} paid repeats for {len(log)} anchors")
