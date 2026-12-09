"""Execute the frozen two-contact replay protocol and write compact reports."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import pandas as pd

from touchguard.infer import load_experiment_context, load_frozen_artifacts
from touchguard.replay import (
    BUDGET_SEEDS,
    PROTOCOL_PATH,
    PROTOCOL_SEED,
    compact_audit,
    construct_episodes,
    cluster_interval,
    evaluate_policy,
    load_needed_frames,
    load_split_contacts,
    random_request_flags,
    score_sequences_with_model,
    scores_from_frame_df,
    select_illustrations,
    verify_artifacts,
    write_plots,
)
from touchguard.sequence_io import sha256_file


def _dump(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, default=str), encoding="utf-8")


def audit_splits(splits_dir: Path, out_dir: Path) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "protocol": PROTOCOL_PATH,
        "seed": PROTOCOL_SEED,
        "splits": {},
        "cross_split_sequence_overlap": {},
        "cross_split_component_overlap": {},
    }
    all_eps: dict[str, list[dict]] = {}
    all_seq: dict[str, set[str]] = {}
    all_comp: dict[str, set[str]] = {}
    for split in ("val", "test"):
        contacts = load_split_contacts(splits_dir, split)
        episodes, audit = construct_episodes(contacts, seed=PROTOCOL_SEED, split=split)
        all_eps[split] = episodes
        all_seq[split] = {
            s for e in episodes for s in (e["contact1_sequence_id"], e["contact2_sequence_id"])
        }
        all_comp[split] = {
            c for e in episodes for c in (e["contact1_component_id"], e["contact2_component_id"])
        }
        payload["splits"][split] = compact_audit(audit)
        _dump(out_dir / f"episodes_{split}.json", episodes)
    payload["cross_split_sequence_overlap"]["val_test"] = sorted(all_seq["val"] & all_seq["test"])
    payload["cross_split_component_overlap"]["val_test"] = sorted(all_comp["val"] & all_comp["test"])
    if payload["cross_split_sequence_overlap"]["val_test"]:
        raise RuntimeError("Episode sequences overlap val and test")
    if payload["cross_split_component_overlap"]["val_test"]:
        raise RuntimeError("Episode components overlap val and test")
    train_contacts = load_split_contacts(splits_dir, "train")
    train_seq = set(train_contacts["sequence_id"].astype(str))
    train_comp = set(train_contacts["component_id"].astype(str))
    payload["test_uses_train_sequences"] = sorted(all_seq["test"] & train_seq)
    payload["test_uses_train_components"] = sorted(all_comp["test"] & train_comp)
    if payload["test_uses_train_sequences"] or payload["test_uses_train_components"]:
        raise RuntimeError("Test episodes borrowed train contacts or components")
    _dump(out_dir / "audit.json", payload)
    return {"audit": payload, "episodes": all_eps}


def _maybe_reuse_test_frames(eval_dir: Path, classes: list[str], needed: set[str]) -> dict[str, dict]:
    frames_path = Path(eval_dir) / "test_frames_clean.csv"
    seq_path = Path(eval_dir) / "test_sequences_clean.csv"
    if not frames_path.is_file() or not seq_path.is_file():
        return {}
    frames = pd.read_csv(frames_path)
    rebuilt = scores_from_frame_df(frames, classes)
    saved = pd.read_csv(seq_path)
    mismatches = []
    for rec in saved.to_dict(orient="records"):
        sid = str(rec["sequence_id"])
        if sid not in needed:
            continue
        got = rebuilt.get(sid)
        if got is None:
            mismatches.append(sid)
            continue
        if got["pred"] != rec["pred"]:
            mismatches.append(sid)
            continue
        if abs(float(got["confidence"]) - float(rec["confidence"])) > 1e-9:
            mismatches.append(sid)
    if mismatches:
        return {}
    return {sid: rebuilt[sid] for sid in needed if sid in rebuilt}


def run_replay(
    *,
    splits_dir: Path,
    root: Path,
    model_dir: Path,
    gates_dir: Path,
    eval_dir: Path,
    out_dir: Path,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    artifacts = load_frozen_artifacts(Path(model_dir), Path(gates_dir))
    provenance = verify_artifacts(artifacts)
    if not provenance["matches_demo_freeze"]:
        print("WARNING:", provenance["notes"])
    audit_bundle = audit_splits(Path(splits_dir), out_dir)
    episodes = audit_bundle["episodes"]
    classes = artifacts["classes"]
    threshold = float(artifacts["gate"].confidence_threshold)

    needed = {
        split: {
            s
            for e in eps
            for s in (e["contact1_sequence_id"], e["contact2_sequence_id"])
        }
        for split, eps in episodes.items()
    }

    scores: dict[str, dict[str, dict]] = {"val": {}, "test": {}}
    t_score = time.perf_counter()
    reused_test = _maybe_reuse_test_frames(Path(eval_dir), classes, needed["test"])
    score_source = {"test": "recomputed", "val": "recomputed"}
    if reused_test and len(reused_test) == len(needed["test"]):
        scores["test"] = reused_test
        score_source["test"] = "test_frames_clean.csv_verified_against_test_sequences_clean.csv"
    else:
        test_frames = load_needed_frames(splits_dir, "test", needed["test"])
        scores["test"] = score_sequences_with_model(test_frames, Path(root), artifacts)
        score_source["test"] = "predict_frames_on_test_split_rows"
    val_frames = load_needed_frames(splits_dir, "val", needed["val"])
    scores["val"] = score_sequences_with_model(val_frames, Path(root), artifacts)
    score_seconds = float(time.perf_counter() - t_score)

    missing = [sid for sid in needed["test"] if sid not in scores["test"]] + [
        sid for sid in needed["val"] if sid not in scores["val"]
    ]
    if missing:
        raise RuntimeError(f"Missing sequence scores: {missing[:8]}")

    policy_rows: dict[str, dict[str, list[dict]]] = {"val": {}, "test": {}}
    policy_sum: dict[str, dict[str, dict]] = {"val": {}, "test": {}}
    for split in ("val", "test"):
        for pid in ("A", "B", "C", "D", "E"):
            rows, summary = evaluate_policy(
                episodes[split],
                scores[split],
                policy_id=pid,
                classes=classes,
                threshold=threshold,
            )
            policy_rows[split][pid] = rows
            policy_sum[split][pid] = summary

    p_d = policy_sum["val"]["D"]["fraction_request_second"] or 0.0
    p_e = policy_sum["val"]["E"]["fraction_request_second"] or 0.0

    f_summaries = {"F_D": [], "F_E": []}
    for seed in BUDGET_SEEDS:
        flags_d = random_request_flags(episodes["test"], p_d, seed)
        flags_e = random_request_flags(episodes["test"], p_e, seed)
        rows_d, sum_d = evaluate_policy(
            episodes["test"],
            scores["test"],
            policy_id="F_D",
            classes=classes,
            threshold=threshold,
            request_flags=flags_d,
        )
        rows_e, sum_e = evaluate_policy(
            episodes["test"],
            scores["test"],
            policy_id="F_E",
            classes=classes,
            threshold=threshold,
            request_flags=flags_e,
        )
        sum_d["budget_seed"] = seed
        sum_e["budget_seed"] = seed
        sum_d["target_request_rate_from_val"] = p_d
        sum_e["target_request_rate_from_val"] = p_e
        f_summaries["F_D"].append(sum_d)
        f_summaries["F_E"].append(sum_e)
        policy_rows["test"][f"F_D_{seed}"] = rows_d
        policy_rows["test"][f"F_E_{seed}"] = rows_e

    def _mean_f(items: list[dict], key: str):
        vals = [x[key] for x in items if x.get(key) is not None]
        if not vals:
            return None
        return {
            "mean": sum(vals) / len(vals),
            "min": min(vals),
            "max": max(vals),
            "seeds": [x["budget_seed"] for x in items],
        }

    f_aggregate = {
        pid: {
            "target_request_rate_from_val": items[0]["target_request_rate_from_val"],
            "achieved_request_rate": _mean_f(items, "fraction_request_second"),
            "coverage": _mean_f(items, "coverage"),
            "selective_risk": _mean_f(items, "selective_risk"),
            "wrong_accepted_over_episodes": _mean_f(items, "wrong_accepted_over_episodes"),
            "mean_contacts": _mean_f(items, "mean_contacts"),
            "per_seed": items,
        }
        for pid, items in f_summaries.items()
    }

    intervals = {}
    for pid in ("B", "D", "E"):
        intervals[pid] = {
            "selective_risk": cluster_interval(policy_rows["test"][pid], "selective_risk"),
            "coverage": cluster_interval(policy_rows["test"][pid], "coverage"),
            "wrong_accepted_over_episodes": cluster_interval(
                policy_rows["test"][pid], "wrong_accepted_over_episodes"
            ),
        }

    illustrations = select_illustrations(policy_rows["test"]["D"], episodes["test"])
    c_map = {r["episode_id"]: r for r in policy_rows["test"]["C"]}
    for key in ("improvement", "confident_wrong", "harm_or_unresolved"):
        item = illustrations.get(key)
        if item:
            crow = c_map.get(item["episode_id"]) or {}
            item["policy_C"] = {
                "decision": crow.get("decision"),
                "prediction": crow.get("prediction"),
                "confidence": crow.get("confidence"),
                "contacts_consumed": crow.get("contacts_consumed"),
                "final_correct": crow.get("final_correct"),
            }
    plot_names = write_plots(policy_sum["test"], out_dir)
    original = load_experiment_context(Path(eval_dir) / "eval.json")
    raw_path = original.get("path")
    if raw_path:
        try:
            original["path"] = Path(raw_path).resolve().relative_to(Path.cwd().resolve()).as_posix()
        except ValueError:
            original["path"] = Path(raw_path).as_posix()

    detail_path = out_dir / "cache" / "policy_rows_test.jsonl"
    detail_path.parent.mkdir(parents=True, exist_ok=True)
    with detail_path.open("w", encoding="utf-8") as fh:
        for pid, rows in policy_rows["test"].items():
            for row in rows:
                fh.write(json.dumps({"policy": pid, **row}, default=str) + "\n")

    comparison = _comparison_notes(policy_sum["test"], f_aggregate, audit_bundle["audit"]["splits"]["test"])
    summary = {
        "schema": "touchguard.replay.summary.v1",
        "exploratory_test_reuse": True,
        "protocol": PROTOCOL_PATH,
        "runtime_seconds": float(time.perf_counter() - t0),
        "score_seconds": score_seconds,
        "score_source": score_source,
        "provenance": provenance,
        "threshold": threshold,
        "classes": classes,
        "val_request_rate_D": p_d,
        "val_request_rate_E": p_e,
        "n_val_episodes": len(episodes["val"]),
        "n_test_episodes": len(episodes["test"]),
        "policies_val": policy_sum["val"],
        "policies_test": policy_sum["test"],
        "budget_controls_test": f_aggregate,
        "intervals_test_material_cluster": intervals,
        "original_full_test_context": original,
        "plots": plot_names,
        "comparison": comparison,
        "limitations": [
            "Eligible paired cohort is a subset of each split; original 362-sequence test remains separate.",
            "The test split was previously inspected; replay is exploratory offline analysis.",
            "material_id is a catalog identifier, not a unique specimen UUID.",
            "Same catalog materials appear in train, validation, and test.",
            "Averaged softmax is not calibrated confidence.",
            "This is replay of recorded contacts, not robot reacquisition or sensor-failure recovery.",
            "Cluster intervals are descriptive only.",
        ],
    }
    _dump(out_dir / "summary.json", summary)
    _dump(out_dir / "illustrations.json", illustrations)
    _dump(
        out_dir / "protocol_lock.json",
        {
            "protocol": PROTOCOL_PATH,
            "pairing_seed": PROTOCOL_SEED,
            "budget_seeds": list(BUDGET_SEEDS),
            "threshold": threshold,
            "fusion": "arithmetic_mean_of_valid_sequence_softmax",
            "no_threshold_search": True,
            "no_fusion_search": True,
            "no_fitting": True,
        },
    )
    (out_dir / "tables.md").write_text(_tables_md(summary), encoding="utf-8")
    return summary


def _comparison_notes(test_sum: dict, f_agg: dict, test_audit: dict) -> dict[str, Any]:
    d = test_sum["D"]
    b = test_sum["B"]
    e = test_sum["E"]
    c = test_sum["C"]
    a = test_sum["A"]
    fd = f_agg["F_D"]
    benefit = (
        d["selective_risk"] is not None
        and b["selective_risk"] is not None
        and (
            d["selective_risk"] < b["selective_risk"] - 1e-12
            or d["wrong_accepted_over_episodes"] < b["wrong_accepted_over_episodes"] - 1e-12
        )
        and d["mean_contacts"] >= b["mean_contacts"]
    )
    # Stronger: adaptive should beat one-contact selective without collapsing coverage,
    # and beat random extra-contact at similar budget.
    fd_risk = (fd["selective_risk"] or {}).get("mean")
    vs_random = (
        d["selective_risk"] is not None
        and fd_risk is not None
        and d["selective_risk"] < fd_risk - 1e-12
    )
    vs_always_two = (
        d["wrong_accepted_over_episodes"] is not None
        and c["wrong_accepted_over_episodes"] is not None
        and d["mean_contacts"] < c["mean_contacts"]
    )
    return {
        "n_test_episodes": test_audit.get("n_episodes"),
        "sparse_labels": test_audit.get("sparse_labels"),
        "D_vs_B_lower_selective_risk": (
            None
            if d["selective_risk"] is None or b["selective_risk"] is None
            else d["selective_risk"] < b["selective_risk"]
        ),
        "D_vs_B_lower_wrong_accepted_rate": d["wrong_accepted_over_episodes"] < b["wrong_accepted_over_episodes"],
        "D_vs_F_D_lower_selective_risk_mean": vs_random,
        "D_uses_fewer_contacts_than_C": vs_always_two,
        "E_matches_D_on_clean": (
            abs((e["fraction_request_second"] or 0) - (d["fraction_request_second"] or 0)) < 1e-12
            and e["n_accepted"] == d["n_accepted"]
            and e["selective_risk"] == d["selective_risk"]
        ),
        "demonstrated_adaptive_benefit": bool(benefit and vs_random),
        "A_ungated_accuracy": a.get("ungated_accuracy"),
        "C_ungated_accuracy": c.get("ungated_accuracy"),
        "D_transitions": d.get("transitions"),
        "verdict_rule": (
            "Adaptive benefit requires a better error/coverage tradeoff than one-contact selective B "
            "and than budget-matched random F_D, at lower contact cost than always-two C. "
            "No benefit is a valid outcome."
        ),
    }


def _fmt(value, digits=4):
    if value is None:
        return "undefined"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def _tables_md(summary: dict) -> str:
    test = summary["policies_test"]
    lines = [
        "# Two-contact offline replay (eligible cohort)",
        "",
        "Exploratory reuse of the previously inspected test split. Denominator = eligible episodes.",
        "",
        f"Validation episodes: {summary['n_val_episodes']}. Test episodes: {summary['n_test_episodes']}.",
        f"Frozen threshold τ = {summary['threshold']}.",
        "",
        "| Policy | N | Accepted | Coverage | Selective risk | Correct acc/N | Wrong acc/N | Mean contacts | Request 2 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for pid in ("A", "B", "C", "D", "E"):
        m = test[pid]
        lines.append(
            f"| {pid} | {m['n_episodes']} | {m['n_accepted']} | {_fmt(m['coverage'])} | "
            f"{_fmt(m['selective_risk'])} | {_fmt(m['correct_accepted_over_episodes'])} | "
            f"{_fmt(m['wrong_accepted_over_episodes'])} | {_fmt(m['mean_contacts'], 3)} | "
            f"{_fmt(m['fraction_request_second'])} |"
        )
    lines += ["", "## Budget controls on test (mean over seeds 101, 202, 303)", ""]
    for pid, block in summary["budget_controls_test"].items():
        ar = block["achieved_request_rate"]
        lines.append(
            f"- {pid}: target p={_fmt(block['target_request_rate_from_val'])}, "
            f"achieved request { _fmt(ar['mean']) } (min { _fmt(ar['min']) }, max { _fmt(ar['max']) }), "
            f"coverage {_fmt((block['coverage'] or {}).get('mean'))}, "
            f"risk {_fmt((block['selective_risk'] or {}).get('mean'))}."
        )
    dtr = test["D"]["transitions"]
    lines += [
        "",
        "## Policy D transitions (test)",
        "",
        f"- Recovery (first wrong → final correct): {dtr['recovery_first_wrong_final_correct']}",
        f"- Harm (first correct → final wrong): {dtr['harm_first_correct_final_wrong']}",
        f"- Final abstain: {dtr['final_abstain']}",
        f"- Confidently wrong first contact accepted without request: {dtr['confident_wrong_no_request']}",
        "",
        "## Ungated episode-cohort accuracy (classifies every episode)",
        "",
        f"- A: accuracy {_fmt(test['A']['ungated_accuracy'])}, macro-F1 {_fmt(test['A']['ungated_macro_f1'])}",
        f"- C: accuracy {_fmt(test['C']['ungated_accuracy'])}, macro-F1 {_fmt(test['C']['ungated_macro_f1'])}",
        "",
    ]
    return "\n".join(lines) + "\n"
