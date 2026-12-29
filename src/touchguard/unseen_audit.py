"""Recompute the main endpoints from saved prediction tables."""
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

from .first_contact import cohort
from .splits import read_table
from .touch_ex import label_for


def audit(out):
    if not __debug__:
        raise RuntimeError("Run the audit without Python optimization")
    stats = json.loads((out / "results.json").read_text())
    rows, _ = cohort()
    val = read_table(out / "validation.csv").set_index("sequence_id")
    expected = rows[rows.split == "val"]
    np.testing.assert_array_equal(expected.index, val.index)
    for field in ("label", "material_id", "split", "sensor_id"):
        np.testing.assert_array_equal(expected[field], val[field])
    np.testing.assert_array_equal(val.near, val.similarity >= stats["similarity_cutoff"])
    cv = read_table(out / "folds.csv").set_index("sequence_id")
    train = rows[rows.split == "train"]
    eligible = train[train.groupby("label").material_id.transform("nunique") > 1]
    np.testing.assert_array_equal(eligible.index, cv.index)
    for key in ("material_id", "component_id", "cluster"):
        assert eligible.assign(fold=cv.fold).groupby(key).fold.nunique().max() == 1
    for key, result in stats["validation"].items():
        assert int((val[key] == expected.label).sum()) == result["correct"]
        np.testing.assert_allclose(f1_score(expected.label, val[key], average="macro"), result["macro_f1"])
        if key in stats["train_cv"]:
            np.testing.assert_allclose(f1_score(eligible.label, cv[key], average="macro",
                labels=sorted(eligible.label.unique())), stats["train_cv"][key]["macro_f1"])
    pairs = read_table(out / "pairs.csv")
    original = read_table(Path("reports/final-research/pairs_incumbent_val.csv"))
    for field in ("episode_id", "material_id", "label", "contact1_sequence_id", "contact2_sequence_id"):
        np.testing.assert_array_equal(original[field], pairs[field])
    assert len(pairs) == pairs.episode_id.nunique() == 159
    assert len(set(pairs.contact1_sequence_id) | set(pairs.contact2_sequence_id)) == 318
    np.testing.assert_array_equal(val.loc[pairs.contact1_sequence_id, "near"], pairs.near)
    for key in ("mean", "temporal"):
        np.testing.assert_array_equal(val.loc[pairs.contact1_sequence_id, key], pairs[key + "_first"])
        first = pairs[key + "_first"] == pairs.label
        both = pairs[key + "_fused"] == pairs.label
        record = stats["replay"][key]["all"]
        assert (first & ~both).sum() == record["harms"] and (~first & both).sum() == record["fixes"]
        np.testing.assert_allclose(both.mean() - first.mean() - .05, record["net"])
    inventory = pd.read_csv(out / "touch_ex_inventory.csv")
    assert len(inventory) == inventory.contact.nunique() == 162
    ext = pd.read_csv(out / "external.csv")
    assert ext.sample_sha256.nunique() == len(ext) == 126
    selected = {r.contact: label_for(r.object, r.region, r.material) for r in inventory.itertuples()}
    assert {k: v for k, v in selected.items() if v} == dict(zip(ext.contact, ext.label))
    source = inventory.set_index("contact").loc[ext.contact]
    assert ext.contact.is_unique
    for field in ("split", "object", "region", "sample_sha256"):
        np.testing.assert_array_equal(source[field], ext[field])
    assert (ext.constant == "Plastic_Rubber").all()
    for split, data in stats["external"].items():
        subset = ext[ext.split.str.startswith("test_") if split == "test_combined" else ext.split == split]
        assert len(subset) == data["n"]
        for name in ("mean", "temporal", "logistic", "constant"):
            corr = subset[name] == subset.label
            np.testing.assert_allclose(corr.mean(), data[name]["accuracy"])
            np.testing.assert_allclose(corr.groupby(subset.object).mean().mean(), data[name]["object_accuracy"])
    print("Validation, CV isolation, pair transitions and external denominators verified.")


if __name__ == "__main__":
    audit(Path(sys.argv[1]))
