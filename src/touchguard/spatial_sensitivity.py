"""Post hoc sensitivity of action selection to spatial precision and anchor choice."""
from pathlib import Path
import re
import sys

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from .first_contact import cohort
from .location import BASE, evaluate, learn_ranker, menu, first_features, outcomes
from .splits import read_table


def check(owner, folder):
    rows, _ = cohort()
    train, val = [rows[rows.split == k] for k in ("train", "val")]
    raw, shifts = {}, []
    for r in rows.itertuples():
        path = (owner / "data/rct/rct_dataset/materials" / f"material_{r.material_id}/force_data"
                / f"position_{r.position_id}_sensor_{r.sensor_id}.txt")
        if not path.exists():
            continue
        series = [np.array(x.split(",")[:2], float) for x in
                  re.findall(r"Position: \[([^\]]+)\]", path.read_text())]
        if series:
            raw[r.Index] = series[0]
            shifts.append(np.linalg.norm(series[0] - series[-1]))
    print("XY shifts first-to-last", len(shifts), np.quantile(shifts, [.5, .95, 1]))
    oof = read_table(folder / "oof.csv").set_index("sequence_id")
    pairs = read_table(BASE / "gate_fit.csv")
    threshold = pairs.gap.quantile(.1)
    scores = read_table(BASE / "contacts.csv").set_index("sequence_id")
    scores = scores[["score_" + name for name in oof]].set_axis(oof.columns, axis=1)
    report = []
    for scale in (1, 0, 5, 10):
        xy = {key: np.round(x / scale)*scale if scale else x for key, x in raw.items()}
        fit = menu(train, pairs, xy)
        first_features(fit, oof)
        outcomes(fit, oof)
        beta = learn_ranker(fit, threshold)
        for mode in ("forward", "reverse", "all"):
            anchors = read_table(BASE / "pairs.csv")
            if mode == "all":
                # Include every position once. Outcomes for shared catalogs are dependent.
                anchors = pd.DataFrame(dict(contact1_sequence_id=val.index, contact2_sequence_id=""))
            actions = menu(val, anchors, xy, mode == "reverse")
            table, result = evaluate(actions, beta, threshold, scores)
            x = table[table.request]
            report.append(dict(precision=scale, cohort=mode, n=len(table), requests=len(x),
                farthest_chosen=int(np.isclose(x.learned_travel, x.farthest_travel).sum()),
                learned=result["learned"]["net"], uniform=result["uniform"]["net"],
                nearest=result["nearest"]["net"], farthest=result["farthest"]["net"]))
    pd.DataFrame(report).to_csv(folder / "sensitivity.csv", index=False)
    print(pd.DataFrame(report).to_string(index=False))


if __name__ == "__main__":
    with threadpool_limits(limits=2):
        check(Path(sys.argv[1]), Path(sys.argv[2]))
