"""Recalculate historical metrics directly from the frozen predictions."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score

from .budgeted_replay import choose, flags_for, run_schedule, trigger
from .replay import quality_failed
from .sequence_io import sha256_file
from .splits import read_table


def historical_audit():
    root = Path("reports/category")
    manifest = root / "splits/all.csv"
    seq = read_table(manifest).drop_duplicates("sequence_id")
    preds_path = root / "eval/test_sequences_clean.csv"
    preds = read_table(preds_path)
    expected = seq[seq.split == "test"].set_index("sequence_id").label.sort_index()
    if not preds.set_index("sequence_id").label.sort_index().equals(expected):
        raise ValueError("Historical predictions do not match historical test manifest")
    majority = seq.loc[seq.split == "train", "label"].mode()[0]
    category = dict(
        test_sequences=len(preds), labeled_catalogs=int(seq.material_id.nunique()),
        overlapping_catalogs=int((seq.groupby("material_id").split.nunique() > 1).sum()),
        accuracy=accuracy_score(preds.label, preds.pred), macro_f1=f1_score(preds.label, preds.pred, average="macro"),
        balanced_accuracy=balanced_accuracy_score(preds.label, preds.pred),
        majority_accuracy=float((preds.label == majority).mean()),
        matching_bc_decisions=bool(preds.accept_B.equals(preds.accept_C)),
        gates={gate: {"coverage": float(accepted.mean()),
                      "selective_risk": float((preds.loc[accepted, "label"] != preds.loc[accepted, "pred"]).mean())}
               for gate in "BC" for accepted in [preds["accept_" + gate]]},
        split_manifest_sha256=sha256_file(manifest), predictions_sha256=sha256_file(preds_path),
    )
    cache_path = Path("reports/replay/cache/policy_rows_test.jsonl")
    replay = {"status": "missing frozen per-episode predictions"}
    if cache_path.is_file():
        raw = pd.read_json(cache_path, lines=True)
        first = raw[raw.policy == "A"].set_index("episode_id").sort_index()
        both = raw[raw.policy == "C"].set_index("episode_id").sort_index()
        if not first.label.equals(both.label) or not first.material_id.equals(both.material_id):
            raise ValueError("Historical replay cohorts differ")
        first_ok, both_ok = first.prediction == first.label, both.prediction == both.label
        replay = {"status": "recalculated", "n": len(first),
                  "one_contact_accuracy": float(first_ok.mean()), "two_contact_accuracy": float(both_ok.mean()),
                  "rescue": int((~first_ok & both_ok).sum()), "harm": int((first_ok & ~both_ok).sum()),
                  "neutral": int((first_ok & both_ok).sum()), "unresolved": int((~first_ok & ~both_ok).sum()),
                  "prediction_cache_sha256": sha256_file(cache_path)}
    old = Path("reports/replay_budgeted")
    cache = old / "cache/val.json"
    config = json.loads((old / "chosen_config.json").read_text(encoding="utf-8"))
    budgeted = {"recorded_status": config["selection"], "validation_recomputed": False}
    if cache.is_file():
        provenance = json.loads((old / "provenance.json").read_text(encoding="utf-8"))
        if sha256_file(cache) != provenance["cache_sha256"]:
            raise ValueError("Historical routing cache provenance mismatch")
        raw = json.loads(cache.read_text(encoding="utf-8"))
        val_path = Path("reports/replay/episodes_val.json")
        if sha256_file(val_path) != raw["identity"][str(val_path)]:
            raise ValueError("Historical routing validation cohort provenance mismatch")
        episodes = json.loads(val_path.read_text(encoding="utf-8"))
        score = raw["scores"]
        classes, tau = raw["identity"]["classes"], config["final_threshold"]
        candidates = []
        compact = []
        for target in config["protocol"]["targets"]:
            threshold = trigger(episodes, score, target)
            _, result = run_schedule(episodes, score, classes, tau, flags_for(episodes, score, threshold))
            m = result["selective"]
            candidates.append({"metrics": m, "target": target})
            compact.append({"target": target, "threshold": threshold, "coverage": m["coverage"],
                            "mean_contacts": m["mean_contacts"],
                            "wrong_accepted_over_episodes": m["wrong_accepted_over_episodes"]})
        chosen = "SELECTED" if choose(candidates) else "NO_CANDIDATE"
        if chosen != config["selection"]:
            raise ValueError("Historical validation selection differs from freeze")
        first_scores = [score[e["contact1_sequence_id"]] for e in episodes]
        budgeted.update(validation_recomputed=True, n=len(episodes), candidates=compact,
                        quality_failed_first=sum(quality_failed(s.get("quality_fail")) for s in first_scores),
                        first_confidence_quantiles=np.quantile([s["confidence"] for s in first_scores],
                                                              [0, 0.25, 0.5, 0.75, 1]).tolist(),
                        per_class=pd.Series([e["label"] for e in episodes]).value_counts().to_dict())
    return {"category": category, "replay": replay, "budgeted": budgeted}
