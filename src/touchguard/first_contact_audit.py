"""Independent checks on the saved first-contact predictions."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score

from .first_contact import cohort
from .splits import read_table


def audit(out):
    rows, _ = cohort()
    val = rows[rows.split == "val"]
    cv = read_table(out / "train_folds.csv").set_index("sequence_id")
    train = rows[rows.split == "train"]
    expected = train[train.groupby("label").material_id.transform("nunique") > 1]
    assert cv.index.is_unique and set(cv.index) == set(expected.index)
    for key in ("component_id", "material_id", "cluster"):
        assert expected.assign(fold=cv.fold).groupby(key).fold.nunique().max() == 1
    assert set(cv.fold) == set(range(5))
    summary = {}
    for table, file in [("predictions.csv", "metrics.json"), ("nonlinear_val.csv", "nonlinear.json")]:
        raw = read_table(out / table).set_index("sequence_id")
        assert raw.index.is_unique and set(raw.index) == set(val.index)
        raw = raw.loc[val.index]
        for field in ["material_id", "label", "split"]:
            np.testing.assert_array_equal(raw[field], val[field])
        data = json.loads((out / file).read_text())
        if "training_cv" in data:
            for key, pair in data["training_cv"]["pooled"].items():
                np.testing.assert_allclose(pair, [accuracy_score(cv.label, cv[key]),
                    f1_score(cv.label, cv[key], labels=sorted(cv.label.unique()), average="macro")])
        for key, result in data["results"].items():
            pred = raw[key if key in raw else key + "__pred"]
            if key not in raw:
                p = raw[[key + "__p_" + c for c in data["classes"]]].to_numpy()
                np.testing.assert_allclose(p.sum(1), 1)
                np.testing.assert_array_equal(np.array(data["classes"])[p.argmax(1)], pred)
            np.testing.assert_allclose([result["accuracy"], result["macro_f1"]],
                [accuracy_score(val.label, pred), f1_score(val.label, pred, average="macro")])
            if key == "sparsh" and key in summary:
                np.testing.assert_array_equal(summary[key], pred)
            summary[key] = pred
    delta = (summary["rbf"] == val.label).astype(int) - (summary["sparsh"] == val.label).astype(int)
    groups = delta.groupby(val.material_id).agg(["sum", "size"])
    draw = np.random.default_rng(42).integers(0, len(groups), size=(10000, len(groups)))
    gain = groups["sum"].to_numpy()[draw].sum(1) / groups["size"].to_numpy()[draw].sum(1)
    checks = {
        "unstratified_accuracy_delta_95": np.quantile(gain, [.025, .975]).tolist(),
        "one_per_component_accuracy_delta": delta[~val.component_id.duplicated()].mean(),
        "multi_frame_accuracy_delta": delta[val.n_frames > 1].mean(),
        "net_correct_by_class": delta.groupby(val.label).sum().to_dict(),
        "net_correct_by_sensor": delta.groupby(val.sensor_id).sum().to_dict(),
        "net_correct_by_catalog": groups["sum"].to_dict(),
    }
    (out / "audit.json").write_text(json.dumps(checks, indent=2, allow_nan=False), encoding="utf8")
    print(checks)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    audit(parser.parse_args().out)
