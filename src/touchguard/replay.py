"""Two-contact offline replay: episode matching, frozen-model policies, audit."""

from __future__ import annotations

import hashlib
import json
import math
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from touchguard.gates import sequence_quality_fail
from touchguard.infer import load_frozen_artifacts
from touchguard.metrics import selective_metrics
from touchguard.model import aggregate_sequences, predict_frames
from touchguard.sequence_io import sha256_file

PROTOCOL_SEED = 42
BUDGET_SEEDS = (101, 202, 303)
N_BOOT = 200
BOOT_SEED = 42
PROTOCOL_PATH = "docs/replay_protocol.md"

EXPECTED_MODEL_SHA = "806b91238ed9f81c136df54f488606916494f8a74b50afda0bc1aa96d6af32b0"
EXPECTED_GATE_SHA = "77f7a397c657357fa6a43a9831fece1280b9bdab37f57ac84bb8c328d79e42ab"


def pair_key(*parts: str, seed: int = PROTOCOL_SEED) -> str:
    text = "|".join([str(seed), *[str(p) for p in parts]])
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _norm(value: Any) -> str:
    if value is None:
        return ""
    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass
    text = str(value).strip()
    if text.lower() in {"nan", "none", "<na>", "null"}:
        return ""
    if text.endswith(".0") and text.replace(".", "", 1).isdigit():
        text = text[:-2]
    return text


def quality_failed(value: Any) -> bool:
    text = _norm(value)
    return bool(text)


def load_split_contacts(splits_dir: Path, split: str) -> pd.DataFrame:
    path = Path(splits_dir) / f"{split}.csv"
    df = pd.read_csv(path)
    if "split" in df.columns and not (df["split"].astype(str) == split).all():
        raise RuntimeError(f"{path} contains rows outside split={split}")
    rows = []
    for sid, sub in df.groupby("sequence_id", sort=True):
        head = sub.iloc[0]
        rows.append(
            {
                "sequence_id": str(sid),
                "material_id": _norm(head["material_id"]),
                "sensor_id": _norm(head["sensor_id"]),
                "position_id": _norm(head["position_id"]),
                "label": str(head["label"]),
                "component_id": str(head["component_id"]),
                "n_frames": int(len(sub)),
                "split": split,
            }
        )
    return pd.DataFrame(rows)


def construct_episodes(contacts: pd.DataFrame, *, seed: int = PROTOCOL_SEED, split: str) -> tuple[list[dict], dict]:
    """Matching inside (material, sensor). Label- and score-blind."""
    if contacts.empty:
        return [], _empty_audit(split, seed)
    used_seq: set[str] = set()
    used_comp: set[str] = set()
    episodes: list[dict] = []
    unpaired: list[dict] = []
    excl = Counter()
    groups = list(contacts.groupby(["material_id", "sensor_id"], sort=False))
    groups.sort(key=lambda item: pair_key(item[0][0], item[0][1], seed=seed))
    for (mat, sens), g in groups:
        rows = sorted(g.to_dict(orient="records"), key=lambda r: pair_key(r["sequence_id"], seed=seed))
        if len(rows) < 2:
            for r in rows:
                excl["singleton_material_sensor"] += 1
                unpaired.append(_unpaired_row(r, "singleton_material_sensor"))
            continue
        local_pairs = 0
        for i, a in enumerate(rows):
            if a["sequence_id"] in used_seq or a["component_id"] in used_comp:
                continue
            partner = None
            for b in rows[i + 1 :]:
                if b["sequence_id"] in used_seq or b["component_id"] in used_comp:
                    continue
                if b["position_id"] == a["position_id"]:
                    continue
                if b["component_id"] == a["component_id"]:
                    continue
                partner = b
                break
            if partner is None:
                continue
            used_seq.add(a["sequence_id"])
            used_seq.add(partner["sequence_id"])
            used_comp.add(a["component_id"])
            used_comp.add(partner["component_id"])
            ordered = sorted([a, partner], key=lambda r: pair_key(r["sequence_id"], seed=seed))
            first, second = ordered
            local_pairs += 1
            episodes.append(
                {
                    "episode_id": f"{split}__{mat}__s{sens}__{first['sequence_id']}__{second['sequence_id']}",
                    "split": split,
                    "material_id": mat,
                    "sensor_id": str(sens),
                    "label": first["label"],
                    "contact1_sequence_id": first["sequence_id"],
                    "contact2_sequence_id": second["sequence_id"],
                    "contact1_component_id": first["component_id"],
                    "contact2_component_id": second["component_id"],
                    "contact1_position_id": first["position_id"],
                    "contact2_position_id": second["position_id"],
                    "n_frames_1": first["n_frames"],
                    "n_frames_2": second["n_frames"],
                }
            )
        for r in rows:
            if r["sequence_id"] not in used_seq:
                reason = "leftover_after_matching"
                if all(x["position_id"] == r["position_id"] for x in rows):
                    reason = "no_different_position"
                elif all(x["component_id"] == r["component_id"] for x in rows):
                    reason = "no_different_component"
                excl[reason] += 1
                unpaired.append(_unpaired_row(r, reason))
        if local_pairs == 0 and len(rows) >= 2:
            excl["group_no_valid_pair"] += 1

    _assert_isolation(episodes, split)
    audit = {
        "split": split,
        "seed": seed,
        "pairing": "greedy_matching_sha256_seed_sequence",
        "label_blind": True,
        "score_blind": True,
        "n_sequences_in_split": int(len(contacts)),
        "n_materials_in_split": int(contacts["material_id"].nunique()),
        "n_components_in_split": int(contacts["component_id"].nunique()),
        "n_episodes": len(episodes),
        "n_paired_sequences": 2 * len(episodes),
        "n_unpaired_sequences": len(unpaired),
        "exclusion_counts": dict(excl),
        "episodes_per_label": dict(Counter(e["label"] for e in episodes)),
        "episodes_per_sensor": dict(Counter(e["sensor_id"] for e in episodes)),
        "unpaired_reason_counts": dict(Counter(u["reason"] for u in unpaired)),
        "material_identity_note": (
            "material_id is the RCT catalog directory identifier, not a unique specimen UUID."
        ),
        "sequence_overlap_within_episodes": [],
        "component_overlap_within_episodes": [],
        "unpaired_preview": unpaired[:25],
        "sparse_labels": [
            lab for lab, n in Counter(e["label"] for e in episodes).items() if n < 5
        ],
        "cohort_limitation": (
            "Eligible episodes are a matching subset of the split. "
            "The original full-split sequence evaluation remains a separate baseline."
        ),
    }
    return episodes, audit


def _unpaired_row(row: dict, reason: str) -> dict:
    return {
        "sequence_id": row["sequence_id"],
        "material_id": row["material_id"],
        "sensor_id": row["sensor_id"],
        "position_id": row["position_id"],
        "component_id": row["component_id"],
        "reason": reason,
    }


def _empty_audit(split: str, seed: int) -> dict:
    return {
        "split": split,
        "seed": seed,
        "n_episodes": 0,
        "n_sequences_in_split": 0,
        "exclusion_counts": {},
        "episodes_per_label": {},
        "episodes_per_sensor": {},
    }


def _assert_isolation(episodes: list[dict], split: str) -> None:
    seqs = []
    comps = []
    for ep in episodes:
        seqs.extend([ep["contact1_sequence_id"], ep["contact2_sequence_id"]])
        comps.extend([ep["contact1_component_id"], ep["contact2_component_id"]])
        if ep["contact1_sequence_id"] == ep["contact2_sequence_id"]:
            raise RuntimeError("Episode reuses a sequence")
        if ep["contact1_component_id"] == ep["contact2_component_id"]:
            raise RuntimeError("Episode reuses a component")
        if ep["contact1_position_id"] == ep["contact2_position_id"]:
            raise RuntimeError("Episode contacts share position")
        if ep["split"] != split:
            raise RuntimeError("Episode split mismatch")
    if len(seqs) != len(set(seqs)):
        raise RuntimeError("Sequence reused across episodes")
    if len(comps) != len(set(comps)):
        raise RuntimeError("Component reused across episodes")


def fuse_scores(score_dicts: list[dict[str, float]], classes: list[str]) -> dict[str, Any] | None:
    if not score_dicts:
        return None
    mats = []
    for scores in score_dicts:
        mats.append([float(scores.get(c, 0.0)) for c in classes])
    mean_p = np.mean(np.asarray(mats, dtype=float), axis=0)
    idx = int(np.argmax(mean_p))
    return {
        "pred": classes[idx],
        "confidence": float(mean_p[idx]),
        "scores": {c: float(p) for c, p in zip(classes, mean_p)},
        "n_vectors": len(score_dicts),
    }


def scores_from_frame_df(frame_df: pd.DataFrame, classes: list[str]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    if frame_df.empty:
        return out
    grouped = frame_df.groupby("sequence_id", sort=True)
    for sid, sub in grouped:
        mean = None
        if "proba_json" in sub.columns:
            mats = []
            for raw in sub["proba_json"].tolist():
                if not raw or (isinstance(raw, float) and math.isnan(raw)):
                    continue
                parsed = json.loads(raw) if isinstance(raw, str) else raw
                mats.append([float(parsed.get(c, 0.0)) for c in classes])
            if mats:
                mean_p = np.mean(np.asarray(mats), axis=0)
                mean = {c: float(p) for c, p in zip(classes, mean_p)}
        q_reasons = [None if not quality_failed(v) else _norm(v) for v in sub.get("quality_fail", [])]
        q = sequence_quality_fail(q_reasons) if q_reasons else None
        if mean is None:
            continue
        pred = max(mean, key=mean.get)
        out[str(sid)] = {
            "sequence_id": str(sid),
            "pred": pred,
            "confidence": float(mean[pred]),
            "scores": mean,
            "quality_fail": q,
            "n_frames": int(len(sub)),
            "label": str(sub.iloc[0]["label"]) if "label" in sub.columns else None,
        }
    return out


def score_sequences_with_model(
    frame_df: pd.DataFrame,
    root: Path,
    artifacts: dict[str, Any],
) -> dict[str, dict]:
    pred_frames = predict_frames(
        frame_df,
        Path(root),
        artifacts["pipe"],
        artifacts["image_size"],
        artifacts["gate"].quality,
    )
    return scores_from_frame_df(pred_frames, artifacts["classes"])


def load_needed_frames(splits_dir: Path, split: str, sequence_ids: set[str]) -> pd.DataFrame:
    df = pd.read_csv(Path(splits_dir) / f"{split}.csv")
    return df[df["sequence_id"].astype(str).isin(sequence_ids)].copy()


def verify_artifacts(artifacts: dict[str, Any]) -> dict[str, Any]:
    model_sha = artifacts["hashes"]["model.joblib"]["sha256"]
    gate_sha = artifacts["hashes"]["gate.json"]["sha256"]
    meta_classes = [str(c) for c in artifacts["train_meta"].get("classes") or []]
    notes = []
    if model_sha != EXPECTED_MODEL_SHA:
        notes.append(f"model.joblib sha256 {model_sha} differs from demo freeze {EXPECTED_MODEL_SHA}")
    if gate_sha != EXPECTED_GATE_SHA:
        notes.append(f"gate.json sha256 {gate_sha} differs from demo freeze {EXPECTED_GATE_SHA}")
    if meta_classes != artifacts["classes"]:
        raise RuntimeError("train_meta.json class order does not match model.joblib")
    if artifacts["gate"].fitted_on_split == "test":
        raise RuntimeError("Refusing replay: gate fitted on test")
    return {
        "model_sha256": model_sha,
        "gate_sha256": gate_sha,
        "classes": artifacts["classes"],
        "image_size": artifacts["image_size"],
        "confidence_threshold": artifacts["gate"].confidence_threshold,
        "fitted_on_split": artifacts["gate"].fitted_on_split,
        "matches_demo_freeze": model_sha == EXPECTED_MODEL_SHA and gate_sha == EXPECTED_GATE_SHA,
        "notes": notes,
        "no_fitting": True,
    }


def apply_policy(
    episode: dict,
    scores: dict[str, dict],
    *,
    policy_id: str,
    classes: list[str],
    threshold: float,
    request_second: bool | None = None,
) -> dict[str, Any]:
    s1 = scores[episode["contact1_sequence_id"]]
    s2 = scores[episode["contact2_sequence_id"]]
    tau = float(threshold)
    c1_valid = not quality_failed(s1.get("quality_fail"))
    c2_valid = not quality_failed(s2.get("quality_fail"))

    requested = False
    if policy_id == "A":
        requested = False
        fused = fuse_scores([s1["scores"]], classes)
        decision = "PREDICT"
        reason = "one_contact_ungated"
    elif policy_id == "B":
        requested = False
        fused = fuse_scores([s1["scores"]], classes)
        if fused and fused["confidence"] >= tau:
            decision, reason = "PREDICT", "one_contact_confidence_accept"
        else:
            decision, reason = "ABSTAIN", "one_contact_below_threshold"
    elif policy_id == "C":
        requested = True
        fused = fuse_scores([s1["scores"], s2["scores"]], classes)
        decision, reason = "PREDICT", "always_two_ungated"
    elif policy_id in {"D", "F_D"}:
        if request_second is None:
            requested = float(s1["confidence"]) < tau
        else:
            requested = bool(request_second)
        if requested:
            fused = fuse_scores([s1["scores"], s2["scores"]], classes)
        else:
            fused = fuse_scores([s1["scores"]], classes)
        if fused and fused["confidence"] >= tau:
            decision, reason = "PREDICT", "confidence_accept"
        else:
            decision, reason = "ABSTAIN", "budget_exhausted_below_threshold" if requested else "first_below_threshold_no_request"
    elif policy_id in {"E", "F_E"}:
        if request_second is None:
            requested = (not c1_valid) or float(s1["confidence"]) < tau
        else:
            requested = bool(request_second)
        valid = []
        if c1_valid:
            valid.append(s1["scores"])
        if requested and c2_valid:
            valid.append(s2["scores"])
        if not requested:
            valid = [s1["scores"]] if c1_valid else []
        fused = fuse_scores(valid, classes)
        if not fused:
            decision, reason = "ABSTAIN", "no_valid_evidence"
        elif fused["confidence"] >= tau:
            decision, reason = "PREDICT", "quality_confidence_accept"
        else:
            decision, reason = "ABSTAIN", "budget_exhausted_below_threshold" if requested else "first_below_threshold_no_request"
    else:
        raise ValueError(policy_id)

    pred = None if decision != "PREDICT" else (fused["pred"] if fused else None)
    conf = None if fused is None else fused["confidence"]
    first_pred = s1["pred"]
    label = episode["label"]
    first_correct = first_pred == label
    first_accept_alone = float(s1["confidence"]) >= tau and c1_valid
    final_correct = pred == label if pred is not None else None
    return {
        "policy_id": policy_id,
        "episode_id": episode["episode_id"],
        "decision": decision,
        "prediction": pred,
        "confidence": conf,
        "reason": reason,
        "requested_second": requested,
        "contacts_consumed": 2 if requested else 1,
        "contact1_pred": first_pred,
        "contact1_confidence": float(s1["confidence"]),
        "contact1_quality_fail": s1.get("quality_fail"),
        "contact2_pred": s2["pred"],
        "contact2_confidence": float(s2["confidence"]),
        "contact2_quality_fail": s2.get("quality_fail"),
        "first_correct": first_correct,
        "final_correct": final_correct,
        "confident_wrong_no_request": (
            (not requested)
            and decision == "PREDICT"
            and first_correct is False
            and float(s1["confidence"]) >= tau
        ),
        "recovery": requested and first_correct is False and final_correct is True,
        "harm": requested and first_correct is True and final_correct is False,
        "label": label,
        "material_id": episode["material_id"],
        "n_valid_fused": None if fused is None else fused.get("n_vectors"),
    }


def evaluate_policy(
    episodes: list[dict],
    scores: dict[str, dict],
    *,
    policy_id: str,
    classes: list[str],
    threshold: float,
    request_flags: dict[str, bool] | None = None,
) -> tuple[list[dict], dict[str, Any]]:
    rows = []
    for ep in episodes:
        flag = None if request_flags is None else bool(request_flags[ep["episode_id"]])
        rows.append(
            apply_policy(
                ep,
                scores,
                policy_id=policy_id,
                classes=classes,
                threshold=threshold,
                request_second=flag,
            )
        )
    return rows, summarize_policy(rows, policy_id, classes)


def summarize_policy(rows: list[dict], policy_id: str, classes: list[str]) -> dict[str, Any]:
    n = len(rows)
    accepted_mask = [r["decision"] == "PREDICT" for r in rows]
    y_true = [r["label"] for r in rows]
    y_pred = [r["prediction"] if r["prediction"] is not None else "__ABSTAIN__" for r in rows]
    sel = selective_metrics(y_true, y_pred, accepted_mask, is_clean=True, labels=classes)
    n_req = sum(1 for r in rows if r["requested_second"])
    n_correct_acc = sum(1 for r in rows if r["decision"] == "PREDICT" and r["final_correct"])
    n_wrong_acc = sum(1 for r in rows if r["decision"] == "PREDICT" and r["final_correct"] is False)
    every = policy_id in {"A", "C"}
    payload = {
        "policy_id": policy_id,
        "n_episodes": n,
        "n_accepted": sel.n_accepted,
        "n_rejected": sel.n_rejected,
        "coverage": sel.coverage,
        "selective_risk": sel.selective_risk,
        "selective_risk_note": sel.note,
        "n_correct_accepted": n_correct_acc,
        "n_wrong_accepted": n_wrong_acc,
        "correct_accepted_over_episodes": n_correct_acc / n if n else None,
        "wrong_accepted_over_episodes": n_wrong_acc / n if n else None,
        "mean_contacts": (sum(r["contacts_consumed"] for r in rows) / n) if n else None,
        "fraction_request_second": n_req / n if n else None,
        "n_request_second": n_req,
        "ungated_accuracy": sel.ungated_accuracy if every else None,
        "ungated_macro_f1": sel.ungated_macro_f1 if every else None,
        "denominators": {
            "episodes": n,
            "accepted": sel.n_accepted,
            "coverage": "accepted/episodes",
            "selective_risk": "errors among accepted; undefined if accepted=0",
            "correct_accepted_over_episodes": "correct accepted / episodes",
            "wrong_accepted_over_episodes": "wrong accepted / episodes",
        },
        "transitions": {
            "recovery_first_wrong_final_correct": sum(1 for r in rows if r["recovery"]),
            "harm_first_correct_final_wrong": sum(1 for r in rows if r["harm"]),
            "final_abstain": sum(1 for r in rows if r["decision"] == "ABSTAIN"),
            "confident_wrong_no_request": sum(1 for r in rows if r["confident_wrong_no_request"]),
        },
    }
    return payload


def random_request_flags(episodes: list[dict], rate: float, seed: int) -> dict[str, bool]:
    rng = np.random.default_rng(seed)
    flags = {}
    for ep in episodes:
        flags[ep["episode_id"]] = bool(rng.random() < rate)
    return flags


def cluster_interval(rows: list[dict], field: str, *, n_boot: int = N_BOOT, seed: int = BOOT_SEED) -> dict | None:
    if not rows:
        return None
    by_mat: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_mat[str(r["material_id"])].append(r)
    mats = list(by_mat)
    rng = np.random.default_rng(seed)
    stats = []
    for _ in range(n_boot):
        chosen = rng.choice(mats, size=len(mats), replace=True)
        subset = [row for m in chosen for row in by_mat[str(m)]]
        stats.append(_metric_from_rows(subset, field))
    arr = np.asarray(stats, dtype=float)
    arr = arr[np.isfinite(arr)]
    if arr.size == 0:
        return None
    return {
        "field": field,
        "n_boot": n_boot,
        "cluster": "material_id",
        "mean": float(arr.mean()),
        "p025": float(np.percentile(arr, 2.5)),
        "p975": float(np.percentile(arr, 97.5)),
        "note": "Descriptive interval under material resampling. Not population inference. Materials overlap splits.",
    }


def _metric_from_rows(rows: list[dict], field: str) -> float:
    n = len(rows)
    if n == 0:
        return float("nan")
    if field == "coverage":
        return sum(r["decision"] == "PREDICT" for r in rows) / n
    if field == "mean_contacts":
        return sum(r["contacts_consumed"] for r in rows) / n
    if field == "wrong_accepted_over_episodes":
        return sum(r["decision"] == "PREDICT" and r["final_correct"] is False for r in rows) / n
    if field == "selective_risk":
        acc = [r for r in rows if r["decision"] == "PREDICT"]
        if not acc:
            return float("nan")
        return sum(r["final_correct"] is False for r in acc) / len(acc)
    return float("nan")


def select_illustrations(d_rows: list[dict], episodes: list[dict]) -> dict[str, Any]:
    by_id = {e["episode_id"]: e for e in episodes}
    recovery = next((r for r in d_rows if r["recovery"]), None)
    confident_wrong = next((r for r in d_rows if r["confident_wrong_no_request"]), None)
    harm = next((r for r in d_rows if r["harm"]), None)
    unresolved = next((r for r in d_rows if r["decision"] == "ABSTAIN" and r["requested_second"]), None)

    def pack(row: dict | None, title: str, note: str) -> dict | None:
        if row is None:
            return None
        ep = by_id[row["episode_id"]]
        return {
            "key": title,
            "title": title,
            "note": note,
            "episode_id": row["episode_id"],
            "material_id": row["material_id"],
            "label": row["label"],
            "contact1_sequence_id": ep["contact1_sequence_id"],
            "contact2_sequence_id": ep["contact2_sequence_id"],
            "policy_D": row,
        }

    chosen = {
        "improvement": pack(
            recovery,
            "improvement_if_present",
            "Selected illustration of first-wrong then final-correct under policy D. Not a representative success rate.",
        ),
        "confident_wrong": pack(
            confident_wrong,
            "Confidently wrong first contact, accepted without a second look",
            "First contact was confidently wrong and accepted without requesting a second contact.",
        ),
        "harm_or_unresolved": pack(
            harm,
            "harmful_second_contact",
            "Second recorded contact changed a correct first prediction into a wrong accepted prediction.",
        ),
    }
    if chosen["harm_or_unresolved"] is None:
        chosen["harm_or_unresolved"] = pack(
            unresolved,
            "Two contacts consumed; still abstained",
            "Budget exhausted: two contacts consumed and the episode still abstained.",
        )
    chosen["improvement_exists"] = chosen["improvement"] is not None
    if not chosen["improvement_exists"]:
        chosen["improvement_note"] = "No first-wrong → final-correct episode exists under policy D on this cohort."
    return chosen


def write_plots(summaries: dict[str, dict], out_dir: Path) -> list[str]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out_dir.mkdir(parents=True, exist_ok=True)
    items = [summaries[k] for k in ("A", "B", "C", "D", "E") if k in summaries]
    if not items:
        return []
    fig, ax = plt.subplots(figsize=(6.2, 4.4))
    for item in items:
        risk = item["selective_risk"]
        if risk is None:
            continue
        ax.scatter(item["mean_contacts"], risk, s=60 + 8 * item["n_accepted"])
        ax.annotate(item["policy_id"], (item["mean_contacts"], risk), textcoords="offset points", xytext=(6, 4))
    ax.set_xlabel("Mean contacts consumed")
    ax.set_ylabel("Selective risk (undefined omitted)")
    ax.set_title("Replay cohort: contact cost vs selective risk")
    fig.tight_layout()
    p1 = out_dir / "cost_vs_risk.png"
    fig.savefig(p1, dpi=120)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.2, 4.4))
    xs = [item["policy_id"] for item in items]
    ys = [item["wrong_accepted_over_episodes"] or 0.0 for item in items]
    ax.bar(xs, ys, color="#4a6fa5")
    ax.set_ylabel("Wrong accepted / episodes")
    ax.set_title("Replay cohort: accepted errors per episode")
    fig.tight_layout()
    p2 = out_dir / "wrong_accepted_per_episode.png"
    fig.savefig(p2, dpi=120)
    plt.close(fig)
    return [p1.name, p2.name]


def compact_audit(audit: dict) -> dict:
    keep = dict(audit)
    keep.pop("unpaired_preview", None)
    return keep
