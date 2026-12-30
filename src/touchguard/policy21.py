"""Refit the signed-value and veto heads on same-sensor validation pairs."""

import numpy as np
import pandas as pd

from .alpha5 import features, fit, joint
from .alpha7 import INPUTS, LIMITS, calibrate, plan, settle
from .studio.engine import CLASSES, Invalid


def pairs(d, split):
    groups = d[d.split == split].groupby(["material_id", "sensor_id"])
    return np.array(
        [
            (i, j)
            for _, g in groups
            for i, j in zip(g.index, np.roll(g.index, -1))
            if i != j and d.at[i, "component_id"] != d.at[j, "component_id"]
        ]
    ).T


def prepare(d, scores):
    a, b = pairs(d, "val")
    ids = d.material_id.to_numpy()[a]
    train = np.isin(ids, np.unique(ids)[::2])
    target = np.array([CLASSES.index(k) for k in d.label])[a]
    original = scores[a].argmax(1)
    fused = (scores[a] + scores[b]).argmax(1)
    change = (target == fused).astype(int) - (target == original)

    def head(x, mask):
        if len(np.unique(change[mask])) < 2:
            return lambda z: np.zeros(len(z))
        return fit(x[mask], change[mask], np.ones(mask.sum()))

    gate = head(features(scores[a]), train)
    veto = head(joint(scores[a], scores[b]), train & (original != fused))
    pilot = pd.DataFrame(
        dict(
            material_id=ids,
            family=ids,
            label=target,
            change=change,
            value=gate(features(scores[a])),
        )
    )[~train]
    grid = np.linspace(-1, 1, 2001)
    table, _ = calibrate(pilot, pd.DataFrame(dict(material_id="grid", value=grid)), 42)

    def assess(x):
        raw = gate(features(x))
        out = table.iloc[
            np.clip(np.rint((raw + 1) * 1000).astype(int), 0, 2000)
        ].reset_index(drop=True)
        out["value"] = raw
        return out

    return assess, veto


def rank(records, method, budget, fee):
    if not records:
        return []
    df = pd.DataFrame(
        [
            dict(anchor=r["id"], first=r["candidate"], margin=-r["gap"], **r["policy"])
            for r in records
        ]
    )
    return plan(df[INPUTS], method, budget, fee)[
        ["anchor", "first", "value", "lower", "request"]
    ].to_dict("records")


def combine(record, prior, veto, mode, used):
    if prior["model"] != record["model"] or prior["failed"] or record["failed"]:
        raise Invalid(
            "Fusion requires two quality-passing contacts from the same model."
        )
    if prior.get("parent") or prior["sample"] != record["sample"]:
        raise Invalid("Use a first contact and the same sample name for fusion.")
    if {f["sha256"] for f in prior["frames"]} & {f["sha256"] for f in record["frames"]}:
        raise Invalid(
            "Repeat shares frames with the first contact. Record a new press."
        )
    a, b = [np.array([[r["scores"][k] for k in CLASSES]]) for r in (prior, record)]
    z = (a + b) / 2
    proposal = CLASSES[z.argmax()]
    after = float(veto(joint(a, b))[0])
    original = prior["candidate"]
    remaining = {k: max(0, v - used.get(k, 0)) for k, v in LIMITS.items()}
    planned = pd.DataFrame(
        [dict(anchor="pair", first=original, eligible=True, request=True)]
    )
    outcome = settle(
        planned, {"pair": proposal}, remaining if mode == "guarded" else None
    ).iloc[0]
    answer, reason = outcome.answer, outcome.reason
    if mode == "guarded" and proposal != original and after <= 0:
        answer, reason = original, "veto"
    confidence = float(z[0, CLASSES.index(answer)])
    decision = reason
    if confidence < record["threshold"]:
        answer, reason = None, "below threshold"
    if mode == "guarded" and reason == "changed":
        used[original] = used.get(original, 0) + 1
    record["fusion"] = dict(
        mode=mode,
        first=original,
        proposal=proposal,
        answer=answer,
        score=confidence,
        decision=decision,
        reason=reason,
        veto_value=after,
    )
