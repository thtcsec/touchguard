"""Spatial replay. The action scorer sees only relative XY distance and first-contact gap."""
import argparse
import json
from pathlib import Path
import re

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from threadpoolctl import threadpool_limits

from .alpha2 import CACHE
from .first_contact import cohort, checked
from .finalist_metrics import bootstrap_counts
from .nonlinear_contact import fold_ids
from .splits import assert_fit_split, read_table
from .unseen import fit_scores

BASE = Path("reports/v2-alpha2-evidence")
FEE = .05


def coordinates(root, rows):
    xy = {}
    for r in rows.itertuples():
        path = (root / f"material_{r.material_id}/force_data" /
                f"position_{r.position_id}_sensor_{r.sensor_id}.txt")
        if not path.is_file():
            continue
        with path.open() as f:
            match = re.search(r"Position: \[([^\]]+)\]", f.readline())
        if match:
            x = np.array(match[1].split(",")[:2], float)
            if x.shape == (2,) and np.isfinite(x).all():
                xy[r.Index] = np.round(x)
    return xy


def menu(rows, pairs, xy, reverse=False):
    groups = {(m, s): g.sort_index() for (m, s), g in rows.groupby(["material_id", "sensor_id"])}
    records = []
    for pair in pairs.itertuples():
        anchor, original = pair.contact1_sequence_id, pair.contact2_sequence_id
        if reverse:
            anchor, original = original, anchor
        if anchor not in xy:
            continue
        r = rows.loc[anchor]
        group = groups[r.material_id, r.sensor_id]
        candidates = group[(group.position_id != r.position_id) &
                           (group.component_id != r.component_id) &
                           group.index.isin(xy)].drop_duplicates("component_id")
        if len(candidates) < 2:
            continue
        distance = np.array([np.linalg.norm(xy[k] - xy[anchor]) for k in candidates.index])
        for key, dist in zip(candidates.index, distance):
            records.append((r.split, r.material_id, r.label, r.sensor_id, anchor, key,
                            key == original, dist, dist / max(distance.max(), 1)))
    return pd.DataFrame(records, columns=["split", "material_id", "label", "sensor_id", "anchor",
                                         "candidate", "original", "distance", "relative"])


def design(relative, gap, threshold):
    d = np.asarray(relative)
    g = np.asarray(gap)
    flag = (g < threshold).astype(float)
    return np.column_stack([d, d*d, d*g, d*d*g, d*flag, d*d*flag])


def learn_ranker(table, threshold):
    assert_fit_split(table, "train")
    features = design(table.relative, table.gap, threshold)
    joint = pd.DataFrame(np.column_stack([features, table.change]))
    groups = joint.groupby(table.anchor.to_numpy())
    centered = (joint - groups.transform("mean")).to_numpy()
    weights = 1 / groups[0].transform("size")
    model = Ridge(alpha=10, fit_intercept=False)
    model.fit(centered[:, :-1], centered[:, -1], sample_weight=weights)
    return model.coef_


def select(actions, beta, threshold):
    # Predictions, labels and candidate tactile signals are unavailable to this function.
    scores = design(actions.relative, actions.gap, threshold) @ beta
    order = actions.assign(priority=scores).sort_values(
        ["anchor", "priority", "distance", "candidate"], ascending=[True, False, True, True])
    return order.drop_duplicates("anchor").index


def first_features(actions, scores):
    first = scores.loc[actions.anchor].to_numpy()
    actions["gap"] = np.diff(np.sort(first)[:, -2:], axis=1).ravel()


def outcomes(actions, scores):
    first = scores.loc[actions.anchor].to_numpy()
    second = scores.loc[actions.candidate].to_numpy()
    classes = scores.columns.to_numpy()
    actions["first"] = classes[first.argmax(1)]
    actions["fused"] = classes[(first + second).argmax(1)]
    actions["change"] = ((actions.fused == actions.label).astype(int)
                         - (actions["first"] == actions.label).astype(int))


def evaluate(actions, beta, threshold, scores):
    first_features(actions, scores)
    selected = select(actions[["anchor", "candidate", "distance", "relative", "gap"]], beta, threshold)
    actions["selected"] = actions.index.isin(selected)
    actions["request"] = actions.gap < threshold
    outcomes(actions, scores)
    g = actions.groupby("anchor", sort=True)
    a = g[["material_id", "label", "sensor_id", "request", "gap"]].first()
    a["available"] = g.size()
    a["uniform"] = g.change.mean()
    a["uniform_travel"] = g.relative.mean()
    a["oracle"] = g.change.max()
    a["original"] = actions[actions.original].set_index("anchor").change
    for key, index in [("learned", selected), ("nearest", g.distance.idxmin()),
                       ("farthest", g.distance.idxmax())]:
        chosen = actions.loc[index].set_index("anchor")
        a[key] = chosen.change
        a[key + "_travel"] = chosen.relative
    counts, ids = bootstrap_counts(a.material_id, a.label, 10000, 42)
    w = counts[:, ids]

    def effect(values):
        values = np.asarray(values)
        return dict(net=float(values.mean()), ci=np.quantile(w @ values / w.sum(1), [.025, .975]).tolist())

    result = dict(n=len(a), catalogs=a.material_id.nunique(), actions=len(actions),
                  requests=int(a.request.sum()), requested_catalogs=a[a.request].material_id.nunique())
    use = a.request.astype(int)
    for name in ("learned", "nearest", "farthest", "uniform", "oracle"):
        result[name] = effect(use * (a[name] - FEE))
        result[name]["forced"] = float(a[name].mean() - FEE)
        if name != "uniform":
            result[name].update(fixes=int((use*a[name] == 1).sum()), harms=int((use*a[name] == -1).sum()))
    result["increment"] = effect(use * (a.learned - a.uniform))
    result["travel_increment"] = effect(use * (a.learned - a.uniform -
                                               .01*(a.learned_travel - a.uniform_travel)))
    result["travel_net"] = effect(use * (a.learned - FEE - .01*a.learned_travel))
    common = a.dropna(subset=["original"])
    result["partner"] = dict(n=len(common), net=float((common.request*(common.original-FEE)).mean()),
                             learned=float((common.request*(common.learned-FEE)).mean()))
    return a, result


def run(owner, out):
    rows, _ = cohort()
    train, val = [rows[rows.split == x] for x in ("train", "val")]
    with np.load(checked(owner / "reports/v2-unseen/windows.npz", CACHE)) as data:
        np.testing.assert_array_equal(rows.index, data["ids"])
        x = pd.DataFrame(data["windows"].mean(1), index=rows.index)
    xy = coordinates(owner / "data/rct/rct_dataset/materials", rows)
    classes = sorted(train.label.unique())
    fold = fold_ids(train)
    pieces = []
    for i in range(5):
        t, h = train[fold != i], train[fold == i]
        z = fit_scores(t, x.loc[t.index].to_numpy(), x.loc[h.index].to_numpy())
        pieces.append(pd.DataFrame(z, index=h.index, columns=classes))
    oof = pd.concat(pieces)
    pairs = read_table(BASE / "gate_fit.csv")
    training = menu(train, pairs, xy)
    first_features(training, oof)
    outcomes(training, oof)
    threshold = float(pairs.gap.quantile(.1))
    beta = learn_ranker(training, threshold)
    reference = read_table(BASE / "contacts.csv").set_index("sequence_id")
    scores = reference[["score_" + key for key in classes]].set_axis(classes, axis=1)
    out.mkdir(exist_ok=True, parents=True)
    training.to_csv(out / "train_actions.csv", index=False)
    oof.to_csv(out / "oof.csv")
    pd.DataFrame.from_dict(xy, orient="index", columns=["x","y"]).rename_axis("sequence_id").to_csv(out / "xy.csv")
    result = dict(beta=beta.tolist(), threshold=threshold, poses=len(xy), training_actions=len(training),
                  training_anchors=training.anchor.nunique())
    for name in ("forward", "reverse"):
        actions = menu(val, read_table(BASE / "pairs.csv"), xy, name == "reverse")
        anchors, result[name] = evaluate(actions, beta, threshold, scores)
        actions.to_csv(out / f"{name}_actions.csv", index=False)
        anchors.to_csv(out / f"{name}.csv")
    main = result["forward"]
    result["passes"] = (min(main["increment"]["ci"][0], main["learned"]["ci"][0],
                            result["reverse"]["increment"]["net"]) > 0)
    (out / "location.json").write_text(json.dumps(result, allow_nan=False, indent=2))
    print(json.dumps(result))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("owner", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    with threadpool_limits(limits=2):
        run(args.owner, args.out)
