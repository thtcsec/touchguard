from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from touchguard.metrics import SelectiveMetrics, selective_metrics


GATES = ("A", "B", "C")
GATE_NAMES = {
    "A": "ungated_classifier",
    "B": "confidence_abstention",
    "C": "quality_plus_confidence",
}


def evaluate_split(
    seq_df: pd.DataFrame,
    classes: list[str],
    is_clean: bool,
) -> dict[str, Any]:
    out: dict[str, Any] = {"n_sequences": int(len(seq_df))}
    for gate in GATES:
        metrics = selective_metrics(
            seq_df["label"],
            seq_df["pred"].fillna("__none__"),
            seq_df[f"accept_{gate}"],
            is_clean=is_clean,
            labels=classes,
        )
        out[gate] = {
            "name": GATE_NAMES[gate],
            **metrics.to_dict(),
        }
    return out


def risk_coverage_curve(seq_df: pd.DataFrame, classes: list[str]) -> list[dict[str, float | None]]:
    rows = seq_df.dropna(subset=["pred"]).copy()
    if rows.empty:
        return []
    conf = rows["confidence"].astype(float)
    thresholds = sorted(set(conf.tolist()), reverse=True)
    curve = []
    for t in thresholds:
        accepted = conf >= t
        m = selective_metrics(rows["label"], rows["pred"], accepted, is_clean=True, labels=classes)
        curve.append(
            {
                "threshold": float(t),
                "coverage": m.coverage,
                "selective_risk": m.selective_risk,
                "n_accepted": m.n_accepted,
            }
        )
    return curve


def plot_risk_coverage(curve: list[dict[str, float | None]], out_path: Path) -> None:
    pts = [p for p in curve if p["selective_risk"] is not None]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(6, 4))
    if pts:
        ax.plot([p["coverage"] for p in pts], [p["selective_risk"] for p in pts], marker="o")
    ax.set_xlabel("Coverage (accepted / eligible sequences)")
    ax.set_ylabel("Selective risk (error among accepted)")
    ax.set_title("Validation risk–coverage (confidence gate)")
    ax.set_xlim(0, 1.02)
    ax.set_ylim(0, 1.02)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_path, dpi=140)
    plt.close(fig)


def compare_at_matched_coverage(seq_df: pd.DataFrame, classes: list[str]) -> dict[str, Any]:
    """Compare C to a confidence-only gate with approximately the same acceptance count.

    A lower error obtained only by rejecting more examples is not evidence of an
    improved gate. C is always a subset of B at the frozen threshold.
    """
    if seq_df.empty:
        return {"status": "undefined", "reason": "no sequences"}
    n_c = int(seq_df["accept_C"].sum())
    n_b = int(seq_df["accept_B"].sum())
    c_metrics = selective_metrics(
        seq_df["label"], seq_df["pred"].fillna("__none__"), seq_df["accept_C"], is_clean=True, labels=classes
    )
    b_metrics = selective_metrics(
        seq_df["label"], seq_df["pred"].fillna("__none__"), seq_df["accept_B"], is_clean=True, labels=classes
    )
    ranked = seq_df.dropna(subset=["pred"]).sort_values("confidence", ascending=False)
    if n_c == 0:
        matched_accept = np.zeros(len(seq_df), dtype=bool)
        matched_note = "C accepted nothing; matched-B is also empty and selective risk stays undefined."
    elif ranked.empty:
        matched_accept = np.zeros(len(seq_df), dtype=bool)
        matched_note = "No scored sequences; matched-B is empty."
    else:
        keep_ids = set(ranked.head(n_c)["sequence_id"].astype(str))
        matched_accept = seq_df["sequence_id"].astype(str).isin(keep_ids).to_numpy()
        matched_note = (
            f"Matched-B keeps the {n_c} highest-confidence sequences, equal to C's accepted count."
        )
    matched = selective_metrics(
        seq_df["label"], seq_df["pred"].fillna("__none__"), matched_accept, is_clean=True, labels=classes
    )
    c_better = False
    claim = (
        "C cannot be claimed better than B: a lower error rate obtained only by "
        "rejecting more examples is not sufficient evidence of an improved gate."
    )
    if c_metrics.selective_risk is not None and matched.selective_risk is not None:
        if c_metrics.n_accepted == matched.n_accepted and c_metrics.selective_risk < matched.selective_risk - 1e-12:
            c_better = True
            claim = (
                "At matched accepted counts, C had lower selective risk than a "
                "confidence-only ranking. This is still not a reliability guarantee."
            )
        else:
            claim = (
                "At matched accepted counts, C did not have lower selective risk than "
                "confidence-only ranking. Quality checks did not show an incremental benefit."
            )
    return {
        "status": "compared",
        "n_accepted_B": n_b,
        "n_accepted_C": n_c,
        "B": b_metrics.to_dict(),
        "C": c_metrics.to_dict(),
        "matched_B": matched.to_dict(),
        "C_better_at_matched_coverage": c_better,
        "note": matched_note,
        "claim": claim,
    }


def assess_deployment_readiness(
    val_seq: pd.DataFrame,
    classes: list[str],
    *,
    chance_margin: float = 0.05,
    confident_wrong_mean_conf: float = 0.55,
) -> dict[str, Any]:
    """Mark FAILED when validation is unusable or the model is confidently wrong.

    The ~90% coverage policy remains a labelled coverage-based comparator. It is
    not a reliability guarantee and is not converted into a successful gate.
    """
    n = int(len(val_seq))
    n_classes = max(len(classes), 1)
    chance = 1.0 / n_classes
    metrics = evaluate_split(val_seq, classes, is_clean=True)
    acc = metrics["A"].get("ungated_accuracy")
    reasons: list[str] = []
    failed = False
    if n == 0:
        failed = True
        reasons.append("validation set is empty")
    if acc is None or acc <= chance + chance_margin:
        failed = True
        reasons.append(
            f"validation ungated accuracy {acc} is at or near chance {chance:.3f} "
            f"(margin {chance_margin})"
        )
    scored = val_seq.dropna(subset=["pred"]).copy()
    if not scored.empty:
        wrong = scored[scored["pred"].astype(str) != scored["label"].astype(str)]
        if len(wrong) >= max(1, int(0.5 * len(scored))):
            mean_conf = float(wrong["confidence"].astype(float).mean()) if len(wrong) else 0.0
            if mean_conf >= confident_wrong_mean_conf:
                failed = True
                reasons.append(
                    f"model is confidently wrong on validation "
                    f"({len(wrong)}/{len(scored)} errors, mean confidence {mean_conf:.3f})"
                )
    status = "FAILED" if failed else "NOT_CLAIMED"
    if not failed:
        reasons.append(
            "Validation is above the near-chance / confidently-wrong failure bar. "
            "This is not a deployment-ready claim."
        )
    return {
        "deployment_readiness": status,
        "reasons": reasons,
        "n_val_sequences": n,
        "n_classes": n_classes,
        "chance_accuracy": chance,
        "val_ungated_accuracy": acc,
        "val_ungated_macro_f1": metrics["A"].get("ungated_macro_f1"),
        "val_metrics": metrics,
        "coverage_policy": "labelled_coverage_based_comparator_not_a_reliability_guarantee",
        "uncertainty_note": (
            f"Validation uses {n} sequences. Interval estimates are wide at this "
            "sample size; do not treat a single operating point as stable."
        ),
    }


def compare_quality_vs_confidence(eval_json: dict[str, Any]) -> str:
    clean = eval_json.get("clean_test", {})
    b = clean.get("B", {})
    c = clean.get("C", {})
    if not b or not c:
        return "NOT RUN: missing clean-test B/C comparison."
    if c.get("n_accepted") == 0 and b.get("n_accepted") == 0:
        return (
            "Both confidence-only and quality+confidence gates accepted zero clean test "
            "sequences. Selective risk is undefined for both."
        )
    b_risk = b.get("selective_risk")
    c_risk = c.get("selective_risk")
    if b_risk is None or c_risk is None:
        return (
            "Cannot claim a quality-gate advantage: at least one gate has undefined "
            "selective risk because it accepted zero sequences."
        )
    if c_risk >= b_risk - 1e-12 and c.get("coverage", 1) <= b.get("coverage", 0) + 1e-12:
        return (
            "The quality+confidence gate (C) did not improve selective risk over "
            "confidence-only abstention (B) on clean test sequences at the frozen "
            "validation operating point."
        )
    return (
        "On clean test sequences, adding quality checks changed the operating point "
        f"(B risk={b_risk:.4f}, coverage={b.get('coverage'):.3f}; "
        f"C risk={c_risk:.4f}, coverage={c.get('coverage'):.3f}). "
        "This is not evidence of industrial reliability."
    )


def _fmt_metric(value, digits: int = 4) -> str:
    if value is None:
        return "undefined"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def write_category_feasibility_report(bundle: dict[str, Any], out_path: Path) -> None:
    """Write the real-archive category experiment report. Demo reports stay untouched."""
    eval_payload = bundle.get("eval") or {}
    gate = bundle.get("gate") or {}
    audit = bundle.get("split_audit") or {}
    selection = bundle.get("category_selection") or {}
    train_meta = bundle.get("train_meta") or {}
    archive = bundle.get("archive") or {}
    inspect = bundle.get("inspect") or {}
    readiness = (gate.get("deployment_readiness") or eval_payload.get("deployment_readiness") or {})
    classes = eval_payload.get("classes") or gate.get("classes") or selection.get("included_categories") or []
    n_classes = max(len(classes), 1)
    chance = 1.0 / n_classes
    clean = eval_payload.get("clean_test") or {}
    ungated = clean.get("A") or {}
    acc = ungated.get("ungated_accuracy")
    f1 = ungated.get("ungated_macro_f1")
    eval_ran = bool(clean)
    train_ran = bool(train_meta)
    gate_ran = bool(gate.get("confidence_threshold") is not None or gate.get("n_val_sequences") is not None)
    model_useful = (
        eval_ran
        and acc is not None
        and f1 is not None
        and acc > chance + 0.10
        and f1 > chance + 0.05
    )
    matched = eval_payload.get("matched_coverage_clean") or {}
    c_compared = bool(eval_ran and "C_better_at_matched_coverage" in matched)
    c_benefit = bool(matched.get("C_better_at_matched_coverage")) if c_compared else None
    pipeline_ok = bundle.get("pipeline_ok", False)
    blocked = bundle.get("blocked")
    if blocked:
        proposal = "NO"
        proposal_reason = f"Experiment blocked: {blocked}"
        usefulness = "NOT EVALUATED"
        c_vs_b = "NOT EVALUATED"
        pipeline_status = "BLOCKED"
        decision = "NO-GO"
    elif not eval_ran:
        proposal = "NO"
        proposal_reason = "Held-out evaluation was NOT RUN, so usefulness is NOT EVALUATED."
        usefulness = "NOT EVALUATED"
        c_vs_b = "NOT EVALUATED"
        pipeline_status = "PARTIAL" if train_ran or gate_ran else "NOT RUN"
        decision = "NO-GO"
    elif not model_useful:
        proposal = "NO"
        proposal_reason = (
            "The simple category baseline is not useful enough on this sequence-disjoint "
            "split to justify a competition proposal."
        )
        usefulness = "NO / unusable"
        c_vs_b = (
            "YES at matched coverage (still not a reliability method)"
            if c_benefit
            else "NO"
        )
        pipeline_status = "YES" if pipeline_ok else "PARTIAL"
        decision = "NO-GO"
    elif readiness.get("deployment_readiness") == "FAILED" and not c_benefit:
        proposal = "NO"
        proposal_reason = (
            "Validation failed the deployment-readiness check and gate C did not beat "
            "confidence-only abstention at matched coverage."
        )
        usefulness = "YES, limited"
        c_vs_b = "NO"
        pipeline_status = "YES" if pipeline_ok else "PARTIAL"
        decision = "NO-GO"
    else:
        proposal = "NOT YET"
        proposal_reason = (
            "There is a working pipeline and a category signal, but this is one bounded "
            "offline experiment on public data. It is not enough to justify writing a "
            "competition proposal in this round."
        )
        usefulness = "YES, limited"
        c_vs_b = (
            "YES at matched coverage (still not a reliability method)"
            if c_benefit
            else "NO"
        )
        pipeline_status = "YES" if pipeline_ok else "PARTIAL"
        decision = "CONDITIONAL GO"

    lines = [
        "# TouchGuard category feasibility report",
        "",
        f"Date: {date.today()}. This report is the real-archive category experiment.",
        "The previous `docs/feasibility_report.md` and `reports/` outputs remain the demo-only stage.",
        "The blocked sequence-only split audit is preserved under `reports/category/blocked_sequence_split/`.",
        "",
        "Working title context: TouchGuard — predict or abstain/reacquire on tactile contact sequences.",
        "This is a software study on public RCT data. No robot, partner, UI, or competition document.",
        "",
        "## Final verdict",
        "",
        f"- **Pipeline feasibility:** {pipeline_status}.",
        f"- **Category-model usefulness:** {usefulness}.",
        f"- **Incremental benefit of C over B:** {c_vs_b}.",
        f"- **Enough evidence to justify a competition proposal:** **{proposal}**. {proposal_reason}",
        f"- **Method-effectiveness decision:** **{decision}** "
        "(a verified download or passing tests alone do not establish method effectiveness).",
        "",
        "Quality checks in gate C are ordinary input validation (unreadable / near-black / extremely blurred frames). "
        "They are not a novel tactile reliability method.",
        "",
        "## Archive access",
        "",
    ]
    lines.append(f"- Official URL: `{archive.get('figshare_url', '')}`")
    lines.append(f"- Local path: `{archive.get('path', '')}`")
    lines.append(f"- Size: {archive.get('size_bytes')} bytes ({archive.get('size_gib')} GiB)")
    lines.append(f"- Published MD5: `{archive.get('published_md5')}`")
    lines.append(f"- Local MD5: `{archive.get('local_md5')}`")
    lines.append(f"- Publisher checksum match: {archive.get('published_md5_matched')}")
    lines.append(f"- Status: {archive.get('status')} — {archive.get('reason', '')}")
    provenance = bundle.get("extract_provenance") or {}
    lines.append(f"- Extract provenance: {provenance.get('status')} — {provenance.get('reason', '')}")
    lines.append(f"- Official verified extract: {bool(bundle.get('official'))}")
    lines.append("")
    zip_listing = bundle.get("zip_listing") or {}
    csv_members = zip_listing.get("csv_members") or []
    n_csv = len(csv_members)
    n_macosx_csv = sum(1 for name in csv_members if str(name).replace("\\", "/").startswith("__MACOSX/"))
    lines += [
        "## Zip inspection (before extraction)",
        "",
        f"- Entries: {zip_listing.get('n_entries')}",
        f"- Catalog members: {zip_listing.get('catalog_members')}",
        f"- Contact image members: {zip_listing.get('n_contact_image_members')}",
        f"- Force txt members: {zip_listing.get('n_force_txt_members')}",
        f"- CSV members: {n_csv} ({n_macosx_csv} AppleDouble `__MACOSX` entries)",
        f"- Material directories named in the zip: {zip_listing.get('n_material_dirs')}",
        f"- Sensor IDs in paths: {zip_listing.get('sensor_ids_in_paths')}",
        f"- Position IDs in paths: {zip_listing.get('position_ids_in_paths')}",
        f"- Suffix counts: `{json.dumps(zip_listing.get('suffix_counts') or {})}`",
        "",
    ]
    if not bundle.get("official"):
        lines.append(
            "This run did **not** use official verified RCT extracted data. "
            "Unverified trees are not labelled official. A catalog file alone is not provenance."
        )
        if blocked:
            lines.append(f"BLOCKED: {blocked}")
    elif blocked:
        lines.append(
            "Category labels were taken only from `material_categories.json` inside the archive. "
            "Filenames were not used as class names. Evaluation did not complete."
        )
        lines.append(f"BLOCKED: {blocked}")
    else:
        lines.append(
            "Category labels were taken only from `material_categories.json` inside the archive. "
            "Filenames were not used as class names."
        )
    lines += [
        "",
        "## Dataset / subset",
        "",
    ]
    summary = (inspect.get("summary") if isinstance(inspect, dict) else None) or bundle.get("scan_summary") or {}
    lines.append(f"- Layout: {summary.get('layout')}")
    lines.append(f"- Frames scanned: {summary.get('n_frames')}")
    lines.append(f"- Sequences: {summary.get('n_sequences')}")
    lines.append(f"- Materials: {summary.get('n_materials')}")
    lines.append(f"- Sensors: {summary.get('n_sensors')}")
    lines.append(f"- Positions: {summary.get('n_positions')}")
    lines.append(f"- Categories present after official mapping: {summary.get('categories_present')}")
    lines.append(f"- Frames with official category: {summary.get('n_frames_with_category')}")
    n_unlabeled_frames = None
    if summary.get("n_frames") is not None and summary.get("n_frames_with_category") is not None:
        n_unlabeled_frames = int(summary["n_frames"]) - int(summary["n_frames_with_category"])
    lines.append(f"- Frames without official catalog match: {n_unlabeled_frames}")
    lines.append(
        f"- Unlabeled sequences (no official top_category): {(selection.get('coverage') or {}).get('n_unlabeled_sequences')}"
    )
    lines.append(f"- Records kept after coverage filter: {selection.get('n_records_kept')}")
    lines.append(f"- Records dropped (unlabeled or sparse class): {selection.get('n_records_dropped')}")
    lines.append(f"- Included categories: {selection.get('included_categories')}")
    lines.append(f"- Excluded categories: `{json.dumps(selection.get('excluded_categories') or {})}`")
    lines.append(
        "- Directory `material_070020` did not match an `id` / `id_short` in official "
        "`material_categories.json`; those frames were left unlabeled. No substitute mapping was invented."
    )
    lines.append(
        "- Opened archive contact files use both `depth_107.png` and `depth_106.8.png`. "
        "The adapter accepts integer and dotted depth stems from those inspected names."
    )
    lines.append("")
    lines += [
        "## Splits (duplicate-connected sequence components)",
        "",
        "Unit: connected component of contact sequences that share any non-null exact-file MD5, "
        "including transitive links. Every frame in a sequence and every sequence in a component "
        "is assigned to one split.",
        "These groups prevent known exact-duplicate leakage; they do **not** establish independence "
        "between materials or eliminate all possible similarities.",
        "**This experiment does not test unseen-material generalization.**",
        "",
        f"- Components: {audit.get('n_components')}",
        f"- Linked (multi-sequence) components: {audit.get('n_linked_components')}",
        f"- Size histogram: `{json.dumps(audit.get('component_size_histogram') or {})}`",
        f"- Achieved proportions: `{json.dumps(audit.get('achieved_proportions') or {})}`",
        f"- Class coverage: `{json.dumps(audit.get('class_coverage') or {})}`",
        "",
        "| Split | Frames | Sequences | Components | Materials | Sensors | Labels |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for split in ("train", "val", "test"):
        row = audit.get(split) or {}
        lines.append(
            f"| {split} | {row.get('n_frames')} | {row.get('n_sequences')} | "
            f"{row.get('n_components')} | {row.get('n_materials')} | {row.get('n_sensors')} | {row.get('n_labels')} |"
        )
    lines.append("")
    lines.append(f"- Sequence overlap: `{json.dumps(audit.get('overlap'))}`")
    lines.append(f"- Component overlap: `{json.dumps(audit.get('component_overlap'))}`")
    dup_groups = audit.get("cross_split_md5_duplicates") or []
    dup_seqs = sorted({seq for group in dup_groups for seq in group.get("sequences") or []})
    lines.append(f"- Cross-split MD5 duplicates blocked: {audit.get('blocked_for_duplicate_leakage')}")
    lines.append(f"- Component overlap blocked: {audit.get('blocked_for_component_overlap')}")
    lines.append(f"- Duplicate MD5 groups remaining: {len(dup_groups)}")
    lines.append(f"- Sequences in remaining duplicate groups: {dup_seqs}")
    linked = audit.get("linked_components") or []
    lines.append(f"- Linked component sequence IDs: `{json.dumps([c.get('sequences') for c in linked])}`")
    lines.append(
        f"- Materials in more than one split: {audit.get('n_materials_in_more_than_one_split')}"
    )
    lines.append(f"- Sequences per label (train): `{json.dumps((audit.get('train') or {}).get('sequences_per_label'))}`")
    lines.append(f"- Sequences per label (val): `{json.dumps((audit.get('val') or {}).get('sequences_per_label'))}`")
    lines.append(f"- Sequences per label (test): `{json.dumps((audit.get('test') or {}).get('sequences_per_label'))}`")
    lines.append("")
    lines += [
        "## Model",
        "",
    ]
    if not train_ran:
        lines.append("- Status: **NOT RUN**.")
        lines.append("- No additional models were searched.")
    else:
        lines += [
            f"- Baseline: `{train_meta.get('model')}` with `{train_meta.get('features')}`",
            f"- Train seconds (features + fit): {train_meta.get('train_seconds')}",
            f"- Fit-only seconds: {train_meta.get('fit_seconds')}",
            f"- Train frames / sequences: {train_meta.get('n_train_frames')} / {train_meta.get('n_train_sequences')}",
            "- No additional models were searched.",
        ]
    lines += [
        "",
        "## Validation gate (frozen before test)",
        "",
    ]
    if not gate_ran:
        lines.append("- Status: **NOT RUN**.")
        lines.append("- Coverage policy: labelled ~90% coverage comparator, **not** a reliability guarantee.")
    else:
        lines += [
            f"- n_val_sequences: {gate.get('n_val_sequences')}",
            f"- Coverage policy: labelled ~90% coverage comparator, **not** a reliability guarantee.",
            f"- Confidence threshold: {gate.get('confidence_threshold')}",
            f"- Achieved val coverage: {gate.get('achieved_val_coverage')}",
            f"- Deployment readiness: **{readiness.get('deployment_readiness')}**",
            f"- Reasons: {readiness.get('reasons')}",
            f"- Uncertainty: {readiness.get('uncertainty_note')}",
        ]
    lines += [
        "",
        "If validation is unusable or the model is confidently wrong, readiness is FAILED. "
        "Hitting the coverage target does not convert that into a successful gate.",
        "",
        "## Reference predictors (sequence-level)",
        "",
    ]
    for split_name, key in (("validation", "baselines"), ("test", "baselines_test")):
        base = (gate.get("baselines") if split_name == "validation" else eval_payload.get("baselines_test")) or {}
        maj = base.get("majority_class") or {}
        rnd = base.get("class_balanced_random") or {}
        lines.append(f"### {split_name}")
        lines.append(
            f"- Majority-class ({maj.get('majority_class')}): accuracy {_fmt_metric(maj.get('accuracy'))}, "
            f"macro-F1 {_fmt_metric(maj.get('macro_f1'))}"
        )
        lines.append(
            f"- Class-balanced random (expected acc {_fmt_metric(rnd.get('expected_accuracy'))}): "
            f"draw accuracy {_fmt_metric(rnd.get('accuracy'))}, mean accuracy {_fmt_metric(rnd.get('mean_accuracy'))}, "
            f"mean macro-F1 {_fmt_metric(rnd.get('mean_macro_f1'))}"
        )
        lines.append("")
    lines += [
        "## Clean held-out test (untouched until after validation freeze)",
        "",
    ]
    if not eval_ran:
        lines.append("Status: **NOT COMPUTED** (held-out evaluation was not run).")
        lines.append("A blocked or incomplete experiment does not show that the model is unusable or that gate C is ineffective.")
        lines.append("")
    else:
        lines.append(f"Chance accuracy for {n_classes} classes is {chance:.3f}.")
        lines.append("If a gate accepts zero predictions, selective risk is undefined and accepted count is 0.")
        lines.append("")
        lines.append("| Gate | Coverage | Selective risk | Ungated acc | Ungated macro-F1 | Accepted | Clean reject |")
        lines.append("|---|---:|---:|---:|---:|---:|---:|")
        for g in ("A", "B", "C"):
            m = clean.get(g) or {}
            lines.append(
                f"| {g} {m.get('name', '')} | {_fmt_metric(m.get('coverage'), 3)} | "
                f"{_fmt_metric(m.get('selective_risk'))} | {_fmt_metric(m.get('ungated_accuracy'))} | "
                f"{_fmt_metric(m.get('ungated_macro_f1'))} | {m.get('n_accepted')} | "
                f"{_fmt_metric(m.get('clean_rejection_rate'), 3)} |"
            )
    lines += [
        "",
        f"Matched-coverage B vs C: {matched.get('claim', '')}",
        "",
        eval_payload.get("quality_vs_confidence") or "",
        "",
        "## Synthetic corruptions (paired copies of the same test sequences)",
        "",
        "These are software stress tests, not verified sensor-failure models.",
        "",
        "| Type | Severity | Cover B | Cover C | Risk B | Risk C | Accepted C |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for kind, sevs in (eval_payload.get("corruptions") or {}).items():
        for sev, m in sevs.items():
            lines.append(
                f"| {kind} | {sev} | {_fmt_metric(m.get('B', {}).get('coverage'), 3)} | "
                f"{_fmt_metric(m.get('C', {}).get('coverage'), 3)} | "
                f"{_fmt_metric(m.get('B', {}).get('selective_risk'))} | "
                f"{_fmt_metric(m.get('C', {}).get('selective_risk'))} | "
                f"{m.get('C', {}).get('n_accepted')} |"
            )
    lines += [
        "",
        "## Environment and commands",
        "",
        f"```json\n{json.dumps(bundle.get('environment') or {}, indent=2)}\n```",
        "",
        "Commands actually run:",
        "",
        "```",
        "\n".join(bundle.get("commands") or []),
        "```",
        "",
        "## Corrective rerun",
        "",
        bundle.get("corrective_rerun") or "No corrective rerun.",
        "",
        "## What this is not",
        "",
        "- Not unseen-material generalization.",
        "- Not a sensor-held-out study (not run in this round).",
        "- Not a foundation-model result.",
        "- Not industrial or robot-in-the-loop validation.",
        "- Not a claim that ordinary quality checks are a novel tactile reliability method.",
        "",
    ]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

