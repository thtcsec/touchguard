"""Post-lock comparison to a direct signed correctness regression (Jitkrittum et al., §4)."""
import json

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

from .alpha6 import OUT, features, draws, budget


def direct(x, y, w, target):
    norm = StandardScaler().fit(x, sample_weight=w)
    model = Ridge(alpha=1).fit(norm.transform(x), y, sample_weight=w)
    return model.predict(norm.transform(target))


def compare(folder):
    source = folder.parent/"v2-alpha3-evidence/12"
    scores = pd.read_csv(source/"oof.csv", index_col=0)
    actions = pd.read_csv(source/"train_actions.csv")
    z = features(scores.loc[actions.anchor].to_numpy())
    w = 1/actions.groupby("anchor").anchor.transform("size").to_numpy()
    gel = pd.read_csv(folder/"gel.csv").sort_values("contact")
    p = gel[gel.role == "pilot"]
    s = p.iloc[:,4:11].to_numpy()
    truth = p.label.to_numpy()[::2]
    classes = scores.columns.to_numpy()
    np.testing.assert_array_equal(classes, p.columns[4:11])
    gain = ((classes[(s[::2]+s[1::2]).argmax(1)] == truth).astype(int)
            - (classes[s[::2].argmax(1)] == truth).astype(int))
    records = {}
    for role in ["holdout", "seen", "digit", "gelsight"]:
        d = pd.read_csv(folder/(role+"_pairs.csv"))
        raw = gel if role in ["holdout","seen"] else pd.read_csv(folder/"tac.csv")
        if "contact" not in raw:
            raw["contact"] = raw.material_id+"/"+raw.sensor
        x = features(raw.set_index("contact").loc[d.anchor, classes].to_numpy())
        d["source_direct"] = direct(z, actions.change, w, x)
        d["pilot_direct"] = direct(features(s[::2]), gain, np.ones(len(gain)), x)
        d[["anchor","source_direct","pilot_direct"]].to_csv(folder/(role+"_ridge.csv"), index=False)
        # Reuse the two secondary control slots in the generic budget evaluator.
        contrast = budget(d.assign(risk=d.source_direct, difference=d.pilot_direct), draws(d))["15"]
        records[role] = {a:contrast[b] for a,b in [
            ("source","risk"),("pilot","difference"),("value_minus_source","vs_risk"),
            ("value_minus_pilot","vs_difference")]}
    (folder/"ridge.json").write_text(json.dumps(records,indent=2)+"\n")
    return records


if __name__ == "__main__":
    print(compare(OUT)["holdout"])
