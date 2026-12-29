from __future__ import annotations

import argparse
import os
import json
import platform
import sys
from datetime import date, datetime, timezone
from importlib import metadata
from pathlib import Path

import pandas as pd

from touchguard.baselines import class_balanced_random_reference, majority_class_reference
from touchguard.config import load_config
from touchguard.corruptions import (
    CORRUPTION_TYPES,
    SEVERITIES,
    corruption_relpath,
    write_corrupted_copy,
)
from touchguard.download import (
    FIGSHARE_PUBLISHED_MD5,
    FIGSHARE_ZIP_URL,
    disk_free_bytes,
    download_demo,
    extract_experiment_subset,
    figshare_download_command,
    inspect_zip,
    validate_extract_reuse,
    verify_archive,
    write_extract_provenance,
)
from touchguard.demo_catalog import freeze_demo_manifest, paths_from_env
from touchguard.infer import infer_sequence
from touchguard.replay_run import audit_splits, run_replay
from touchguard.model import (
    aggregate_sequences,
    apply_gates,
    calibrate_from_val,
    load_model,
    predict_frames,
    train_baseline,
)
from touchguard.rct import choose_task, find_extracted_root, scan_frames, select_adequate_categories
from touchguard.report import (
    assess_deployment_readiness,
    compare_at_matched_coverage,
    compare_quality_vs_confidence,
    evaluate_split,
    plot_risk_coverage,
    risk_coverage_curve,
    write_category_feasibility_report,
)
from touchguard.splits import (
    make_sensor_holdout_split,
    make_sequence_split,
    read_table,
    records_to_frame,
    write_split_tables,
)


def _json_dump(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, default=str), encoding="utf-8")


def _environment() -> dict:
    pkgs = ["numpy", "pillow", "pandas", "scikit-learn", "matplotlib", "pyyaml"]
    versions = {}
    for name in pkgs:
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = None
    return {
        "python": sys.version,
        "platform": platform.platform(),
        "executable": sys.executable,
        "cwd": str(Path.cwd()),
        "packages": versions,
        "utc_time": datetime.now(timezone.utc).isoformat(),
    }


def _sequence_labels(df: pd.DataFrame) -> pd.Series:
    return df.groupby("sequence_id")["label"].agg(lambda s: str(s.iloc[0]))


def _baselines_for_split(train_df: pd.DataFrame, eval_seq: pd.DataFrame, classes: list[str], seed: int) -> dict:
    train_labels = _sequence_labels(train_df)
    eval_labels = eval_seq["label"].astype(str)
    return {
        "majority_class": majority_class_reference(train_labels, eval_labels, classes),
        "class_balanced_random": class_balanced_random_reference(eval_labels, classes, seed=seed),
        "unit": "contact_sequence",
    }


def cmd_download_demo(args: argparse.Namespace) -> int:
    info = download_demo(Path(args.out))
    print(json.dumps(info, indent=2))
    return 0


def cmd_figshare_command(args: argparse.Namespace) -> int:
    print(figshare_download_command(Path(args.out)))
    return 0


def cmd_inspect(args: argparse.Namespace) -> int:
    root = Path(args.root)
    cats = Path(args.categories) if args.categories else _find_categories(root)
    records, summary = scan_frames(root, categories_path=cats, compute_md5=False)
    task = choose_task(records, min_frames_per_sequence=args.min_frames)
    payload = {"summary": summary, "task": task, "access_date": str(date.today())}
    if args.out:
        _json_dump(Path(args.out), payload)
    print(json.dumps(payload, indent=2))
    return 0


def cmd_manifest(args: argparse.Namespace) -> int:
    cfg = load_config(Path(args.config) if args.config else None)
    root = Path(args.root)
    cats = Path(args.categories) if args.categories else _find_categories(root)
    records, summary = scan_frames(root, categories_path=cats, compute_md5=True)
    task = choose_task(records, min_frames_per_sequence=cfg.min_frames_per_sequence)
    if task["label_field"] is None:
        _json_dump(Path(args.out).with_suffix(".blocked.json"), {"summary": summary, "task": task})
        print("BLOCKED:", task["reason"], file=sys.stderr)
        return 2
    df = records_to_frame(records, task["label_field"])
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    _json_dump(
        out.with_suffix(".meta.json"),
        {"summary": summary, "task": task, "n_manifest_rows": int(len(df))},
    )
    print(f"wrote {out} ({len(df)} rows) task={task['name']}")
    return 0


def cmd_split(args: argparse.Namespace) -> int:
    cfg = load_config(Path(args.config) if args.config else None)
    df = read_table(Path(args.manifest))
    if args.sensor_holdout:
        split_df, audit = make_sensor_holdout_split(
            df,
            seed=cfg.seed,
            holdout_sensor=str(args.sensor_holdout),
            train_frac=cfg.splits.train_fraction,
            val_frac=cfg.splits.val_fraction,
        )
    else:
        split_df, audit = make_sequence_split(
            df,
            seed=cfg.seed,
            train_frac=cfg.splits.train_fraction,
            val_frac=cfg.splits.val_fraction,
        )
    out_dir = Path(args.out_dir)
    write_split_tables(split_df, out_dir, audit)
    print(
        json.dumps(
            {
                k: audit[k]
                for k in (
                    "seed",
                    "n_components",
                    "n_linked_components",
                    "train",
                    "val",
                    "test",
                    "blocked_for_duplicate_leakage",
                    "blocked_for_component_overlap",
                    "achieved_proportions",
                )
                if k in audit
            },
            indent=2,
        )
    )
    if audit["blocked_for_duplicate_leakage"] or audit.get("blocked_for_component_overlap"):
        print("BLOCKED: exact image duplicates or component overlap cross splits. See audit.json.", file=sys.stderr)
        return 2
    return 0


def cmd_train(args: argparse.Namespace) -> int:
    cfg = load_config(Path(args.config) if args.config else None)
    train_df = read_table(Path(args.splits) / "train.csv")
    meta = train_baseline(train_df, Path(args.root), cfg, Path(args.out))
    print(json.dumps(meta, indent=2))
    return 0


def cmd_calibrate(args: argparse.Namespace) -> int:
    cfg = load_config(Path(args.config) if args.config else None)
    val_df = read_table(Path(args.splits) / "val.csv")
    pipe = load_model(Path(args.model))
    classes = [str(c) for c in pipe.named_steps["clf"].classes_]
    frame_pred = predict_frames(val_df, Path(args.root), pipe, cfg.image_size, cfg.quality)
    seq_pred = aggregate_sequences(frame_pred, classes)
    gate = calibrate_from_val(seq_pred, cfg)
    gated = apply_gates(seq_pred, gate)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    gated.to_csv(out / "val_sequences.csv", index=False)
    curve = risk_coverage_curve(seq_pred, classes)
    train_df = read_table(Path(args.splits) / "train.csv")
    readiness = assess_deployment_readiness(gated, classes)
    baselines = _baselines_for_split(train_df, gated, classes, cfg.seed)
    matched = compare_at_matched_coverage(gated, classes)
    payload = {
        "confidence_threshold": gate.confidence_threshold,
        "target_clean_coverage": gate.target_clean_coverage,
        "achieved_val_coverage": gate.achieved_val_coverage,
        "fitted_on_split": gate.fitted_on_split,
        "quality": vars(gate.quality),
        "classes": classes,
        "n_val_sequences": int(len(gated)),
        "n_val_frames": int(len(frame_pred)),
        "coverage_policy": "labelled_coverage_based_comparator_not_a_reliability_guarantee",
        "coverage_policy_note": (
            "The ~90% clean-coverage target is a labelled coverage-based comparator. "
            "It is not a reliability guarantee. Hitting the coverage target on a "
            "useless or confidently wrong model does not make the gate successful."
        ),
        "deployment_readiness": readiness,
        "baselines": baselines,
        "matched_coverage_val": matched,
        "risk_coverage_curve": curve,
    }
    _json_dump(out / "gate.json", payload)
    plot_risk_coverage(curve, out / "risk_coverage_val.png")
    print(
        json.dumps(
            {
                "confidence_threshold": gate.confidence_threshold,
                "achieved_val_coverage": gate.achieved_val_coverage,
                "target_clean_coverage": gate.target_clean_coverage,
                "deployment_readiness": readiness["deployment_readiness"],
                "n_val_sequences": int(len(gated)),
            },
            indent=2,
        )
    )
    return 0


def cmd_evaluate(args: argparse.Namespace) -> int:
    cfg = load_config(Path(args.config) if args.config else None)
    root = Path(args.root)
    splits = Path(args.splits)
    test_df = read_table(splits / "test.csv")
    audit = json.loads((splits / "audit.json").read_text(encoding="utf-8"))
    if audit.get("blocked_for_duplicate_leakage"):
        print("BLOCKED: refusing evaluation because cross-split duplicates exist.", file=sys.stderr)
        return 2
    pipe = load_model(Path(args.model))
    classes = [str(c) for c in pipe.named_steps["clf"].classes_]
    gate_raw = json.loads((Path(args.gates) / "gate.json").read_text(encoding="utf-8"))
    from touchguard.config import QualityConfig
    from touchguard.gates import GateConfig

    gate = GateConfig(
        confidence_threshold=float(gate_raw["confidence_threshold"]),
        target_clean_coverage=float(gate_raw["target_clean_coverage"]),
        achieved_val_coverage=float(gate_raw["achieved_val_coverage"]),
        quality=QualityConfig(**gate_raw["quality"]),
        fitted_on_split=gate_raw["fitted_on_split"],
    )
    if gate.fitted_on_split == "test":
        raise RuntimeError("Gate was fitted on test; refusing evaluation")

    clean_frames = predict_frames(test_df, root, pipe, cfg.image_size, cfg.quality)
    clean_seq = apply_gates(aggregate_sequences(clean_frames, classes), gate)
    clean_seq["corruption_type"] = "clean"
    clean_seq["corruption_severity"] = "none"

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    clean_frames.to_csv(out / "test_frames_clean.csv", index=False)
    clean_seq.to_csv(out / "test_sequences_clean.csv", index=False)

    train_df = read_table(splits / "train.csv")
    payload = {
        "unit": "contact_sequence",
        "classes": classes,
        "gate": {
            k: gate_raw[k]
            for k in (
                "confidence_threshold",
                "target_clean_coverage",
                "achieved_val_coverage",
                "fitted_on_split",
                "quality",
                "coverage_policy",
                "coverage_policy_note",
            )
            if k in gate_raw
        },
        "deployment_readiness": gate_raw.get("deployment_readiness"),
        "n_val_sequences": gate_raw.get("n_val_sequences"),
        "baselines_test": _baselines_for_split(train_df, clean_seq, classes, cfg.seed),
        "matched_coverage_clean": compare_at_matched_coverage(clean_seq, classes),
        "clean_test": evaluate_split(clean_seq, classes, is_clean=True),
        "corruptions": {},
        "sensor_holdout": "NOT RUN" if not args.sensor_holdout_note else args.sensor_holdout_note,
        "unseen_material_generalization": False,
        "unseen_material_note": (
            "The same material may appear in train, validation, and test. "
            "This experiment does not test unseen-material generalization."
        ),
    }

    if not args.skip_corruptions:
        corr_root = out / "corruption_files"
        corr_rows = []
        for kind in CORRUPTION_TYPES:
            for severity in SEVERITIES if kind != "black" else ("severe",):
                corrupted_df = test_df.copy()
                rels = []
                for rel in corrupted_df["relative_image_path"]:
                    dest_rel = corruption_relpath(rel, kind, severity)
                    write_corrupted_copy(
                        root / rel,
                        corr_root / Path(dest_rel).relative_to("corruptions"),
                        kind,
                        severity,
                        cfg.corruptions.blur,
                        cfg.corruptions.darken,
                    )
                    rels.append(str(Path(dest_rel).relative_to("corruptions")).replace("\\", "/"))
                corrupted_df = corrupted_df.copy()
                corrupted_df["relative_image_path"] = rels
                corrupted_df["corruption_type"] = kind
                corrupted_df["corruption_severity"] = severity
                frame_pred = predict_frames(corrupted_df, corr_root, pipe, cfg.image_size, cfg.quality)
                seq_pred = apply_gates(aggregate_sequences(frame_pred, classes), gate)
                seq_pred["corruption_type"] = kind
                seq_pred["corruption_severity"] = severity
                corr_rows.append(seq_pred)
                payload["corruptions"].setdefault(kind, {})[severity] = evaluate_split(
                    seq_pred, classes, is_clean=False
                )
                payload["corruptions"][kind][severity]["rejection_rate"] = 1.0 - payload["corruptions"][kind][severity]["B"]["coverage"]
                payload["corruptions"][kind][severity]["rejection_rate_C"] = 1.0 - payload["corruptions"][kind][severity]["C"]["coverage"]
        if corr_rows:
            pd.concat(corr_rows, ignore_index=True).to_csv(out / "test_sequences_corrupted.csv", index=False)

    payload["quality_vs_confidence"] = compare_quality_vs_confidence(payload)
    if payload.get("corruptions"):
        matched_corr = {}
        all_corr = pd.concat(corr_rows, ignore_index=True)
        for kind, sevs in payload["corruptions"].items():
            matched_corr[kind] = {}
            for sev in sevs:
                sub = all_corr[
                    (all_corr["corruption_type"] == kind) & (all_corr["corruption_severity"] == sev)
                ]
                matched_corr[kind][sev] = compare_at_matched_coverage(sub, classes)
        payload["matched_coverage_corruptions"] = matched_corr
    payload["disclaimer"] = (
        "Corruptions are software stress tests, not verified real-world sensor failure models. "
        "Sequence-level metrics are primary. This experiment does not claim unseen-material "
        "generalization from a sequence-only split. Quality checks are ordinary input "
        "validation, not a novel tactile reliability method."
    )
    _json_dump(out / "eval.json", payload)
    print(json.dumps({"clean_test": payload["clean_test"], "quality_vs_confidence": payload["quality_vs_confidence"]}, indent=2))
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    eval_path = Path(args.eval) / "eval.json" if Path(args.eval).is_dir() else Path(args.eval)
    payload = json.loads(eval_path.read_text(encoding="utf-8"))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    lines = ["# TouchGuard evaluation tables", ""]
    lines.append("Primary unit: contact sequence (not frame).")
    lines.append("")
    lines.append("## Clean held-out test")
    lines.append("")
    lines.append("| Gate | Coverage | Selective risk | Ungated acc | Ungated macro-F1 | Accepted seqs |")
    lines.append("|---|---:|---:|---:|---:|---:|")
    for gate in ("A", "B", "C"):
        m = payload["clean_test"][gate]
        risk = "undefined" if m["selective_risk"] is None else f"{m['selective_risk']:.4f}"
        acc = "" if m["ungated_accuracy"] is None else f"{m['ungated_accuracy']:.4f}"
        f1 = "" if m["ungated_macro_f1"] is None else f"{m['ungated_macro_f1']:.4f}"
        lines.append(
            f"| {gate} {m['name']} | {m['coverage']:.3f} | {risk} | {acc} | {f1} | {m['n_accepted']} |"
        )
    lines.append("")
    lines.append(payload.get("quality_vs_confidence", ""))
    lines.append("")
    if payload.get("corruptions"):
        lines.append("## Rejection rates by corruption (gate C coverage complement)")
        lines.append("")
        lines.append("| Type | Severity | Reject C | Reject B | Accepted C |")
        lines.append("|---|---|---:|---:|---:|")
        for kind, severities in payload["corruptions"].items():
            for sev, m in severities.items():
                rej_c = m.get("rejection_rate_C")
                rej_b = 1.0 - m["B"]["coverage"]
                lines.append(
                    f"| {kind} | {sev} | {rej_c:.3f} | {rej_b:.3f} | {m['C']['n_accepted']} |"
                )
    (out / "tables.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out / 'tables.md'}")
    return 0


def cmd_run_all(args: argparse.Namespace) -> int:
    """Smoke path: inspect → manifest → split → train → calibrate → evaluate → report."""
    ns = argparse.Namespace(**vars(args))
    steps = [
        ("manifest", cmd_manifest, {"out": str(Path(args.work) / "manifest.csv")}),
        ("split", cmd_split, {"manifest": str(Path(args.work) / "manifest.csv"), "out_dir": str(Path(args.work) / "splits"), "sensor_holdout": args.sensor_holdout}),
        ("train", cmd_train, {"splits": str(Path(args.work) / "splits"), "out": str(Path(args.work) / "model")}),
        ("calibrate", cmd_calibrate, {"splits": str(Path(args.work) / "splits"), "model": str(Path(args.work) / "model"), "out": str(Path(args.work) / "gates")}),
        ("evaluate", cmd_evaluate, {"splits": str(Path(args.work) / "splits"), "model": str(Path(args.work) / "model"), "gates": str(Path(args.work) / "gates"), "out": str(Path(args.work) / "eval"), "skip_corruptions": args.skip_corruptions, "sensor_holdout_note": None}),
        ("report", cmd_report, {"eval": str(Path(args.work) / "eval"), "out": str(Path(args.work))}),
    ]
    for name, fn, extra in steps:
        merged = argparse.Namespace(**{**vars(ns), **extra})
        print(f"== {name} ==")
        rc = fn(merged)
        if rc != 0:
            return rc
    return 0


def cmd_versions(args: argparse.Namespace) -> int:
    pkgs = ["numpy", "pillow", "pandas", "scikit-learn", "matplotlib", "pyyaml"]
    versions = {}
    for name in pkgs:
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = None
    print(json.dumps({"python": sys.version, "packages": versions}, indent=2))
    return 0


def locate_archive_zip(explicit: str | None = None) -> Path | None:
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit))
    if owner := os.environ.get("TG_RCT_OWNER"):
        candidates.append(Path(owner) / "data/raw/rct_dataset.zip")
    downloads = Path.home() / "Downloads"
    candidates.extend(
        [
            Path("data/raw/rct_dataset.zip"),
            downloads / "rct_dataset.zip",
            downloads / "rct_dataset (1).zip",
            downloads / "rct_dataset (2).zip",
        ]
    )
    best = None
    for path in candidates:
        if path.is_file() and path.stat().st_size > 8_000_000_000:
            if best is None or path.stat().st_mtime > best.stat().st_mtime:
                best = path
    return best


def cmd_verify_archive(args: argparse.Namespace) -> int:
    path = Path(args.zip) if args.zip else locate_archive_zip()
    if path is None:
        print("BLOCKED: no complete rct_dataset.zip found.", file=sys.stderr)
        return 2
    info = verify_archive(path)
    if args.out:
        _json_dump(Path(args.out), info)
    print(json.dumps(info, indent=2))
    return 0 if info["status"] in {"OK", "LOCAL_CHECKSUM_ONLY"} else 2


def cmd_inspect_zip(args: argparse.Namespace) -> int:
    path = Path(args.zip) if args.zip else locate_archive_zip()
    if path is None:
        print("BLOCKED: no complete rct_dataset.zip found.", file=sys.stderr)
        return 2
    listing = inspect_zip(path)
    if args.out:
        _json_dump(Path(args.out), listing)
    print(json.dumps({k: listing[k] for k in listing if k not in {"sample_contact_members", "sample_entries"}}, indent=2))
    return 0 if listing.get("status") == "OK" else 2


def cmd_extract_archive(args: argparse.Namespace) -> int:
    path = Path(args.zip) if args.zip else locate_archive_zip()
    if path is None:
        print("BLOCKED: no complete rct_dataset.zip found.", file=sys.stderr)
        return 2
    verify = verify_archive(path)
    if verify["status"] == "BLOCKED":
        print("BLOCKED:", verify["reason"], file=sys.stderr)
        _json_dump(Path(args.out) / "verify.json", verify) if args.out else None
        return 2
    listing = inspect_zip(path)
    extracted = extract_experiment_subset(path, Path(args.dest), listing)
    provenance = None
    if extracted.get("status") == "OK":
        provenance = write_extract_provenance(Path(args.dest), verify, extracted)
    payload = {"verify": verify, "zip_listing": listing, "extract": extracted, "provenance": provenance}
    if args.out:
        _json_dump(Path(args.out), payload)
    print(json.dumps({"verify": verify["status"], "extract": extracted["status"], "n_extracted": extracted.get("n_extracted")}, indent=2))
    return 0 if extracted.get("status") == "OK" else 2


def _filter_manifest_categories(df: pd.DataFrame, drop_labels: list[str]) -> pd.DataFrame:
    return df[~df["label"].astype(str).isin(drop_labels)].copy()


def cmd_run_category(args: argparse.Namespace) -> int:
    """Bounded real-archive category experiment. Writes reports/category, not demo reports/."""
    work = Path(args.work)
    work.mkdir(parents=True, exist_ok=True)
    commands: list[str] = []
    env = _environment()
    env["disk_free_bytes_work"] = disk_free_bytes(work)
    env["disk_free_bytes_extract"] = disk_free_bytes(Path(args.extract_dir))
    env["figshare_url"] = FIGSHARE_ZIP_URL
    _json_dump(work / "environment.json", env)
    bundle: dict = {
        "environment": env,
        "commands": commands,
        "pipeline_ok": False,
        "blocked": None,
        "corrective_rerun": "No corrective rerun.",
    }

    def record(cmd: str) -> None:
        commands.append(cmd)
        (work / "commands.txt").write_text("\n".join(commands) + "\n", encoding="utf-8")

    def block(reason: str, *, unverify: bool = False) -> int:
        bundle["blocked"] = reason
        if unverify or bundle.get("official") is not True:
            bundle["official"] = False
        write_category_feasibility_report(bundle, Path(args.report))
        print("BLOCKED:", reason, file=sys.stderr)
        return 2

    extract_dir = Path(args.extract_dir)
    zip_path = Path(args.zip) if args.zip else locate_archive_zip()
    verify = None
    if zip_path is not None:
        record(f"verify-archive --zip {zip_path}")
        verify = verify_archive(zip_path)
        bundle["archive"] = verify
        bundle["official"] = False
        _json_dump(work / "archive_verify.json", verify)
        if verify.get("status") != "OK":
            return block(verify.get("reason") or "Supplied archive failed verification.", unverify=True)

    reuse = validate_extract_reuse(extract_dir, verify=verify)
    bundle["extract_provenance"] = {k: v for k, v in reuse.items() if k != "files"}
    _json_dump(work / "extract_provenance.json", bundle["extract_provenance"])
    if reuse.get("status") == "OK":
        archive_meta = dict(verify or reuse.get("archive") or {})
        archive_meta.update(
            {
                "status": "REUSED_EXTRACT",
                "reason": reuse.get("reason"),
                "official": True,
                "published_md5": archive_meta.get("published_md5") or FIGSHARE_PUBLISHED_MD5,
            }
        )
        bundle["archive"] = archive_meta
        bundle["official"] = True
        _json_dump(work / "archive_verify.json", archive_meta)
        listing_path = work / "zip_listing.json"
        if listing_path.is_file():
            bundle["zip_listing"] = json.loads(listing_path.read_text(encoding="utf-8"))
        elif zip_path is not None:
            bundle["zip_listing"] = inspect_zip(zip_path)
            _json_dump(listing_path, bundle["zip_listing"])
    elif zip_path is not None and verify is not None and verify.get("status") == "OK":
        record(f"inspect-zip --zip {zip_path}")
        listing = inspect_zip(zip_path)
        bundle["zip_listing"] = listing
        _json_dump(work / "zip_listing.json", listing)
        if listing.get("status") != "OK":
            return block(listing.get("reason") or "Zip inspection failed.")
        record(f"extract-archive --zip {zip_path} --dest {extract_dir}")
        extracted = extract_experiment_subset(zip_path, extract_dir, listing)
        extract_summary = {k: v for k, v in extracted.items() if k != "extracted_members"}
        bundle["extract"] = extract_summary
        _json_dump(work / "extract.json", extract_summary)
        if extracted.get("status") != "OK":
            return block(extracted.get("reason") or "Archive extract failed.", unverify=True)
        provenance = write_extract_provenance(extract_dir, verify, extracted)
        bundle["extract_provenance"] = {k: v for k, v in provenance.items() if k != "files"}
        _json_dump(work / "extract_provenance.json", bundle["extract_provenance"])
        if provenance.get("status") != "OK":
            return block(provenance.get("reason") or "Could not record verified-archive provenance.")
        bundle["official"] = True
        bundle["archive"] = {**verify, "official": True}
    else:
        return block(
            reuse.get("reason")
            or "Complete rct_dataset.zip was not available, and extracted data has no verified provenance.",
            unverify=True,
        )

    try:
        root = find_extracted_root(extract_dir)
    except FileNotFoundError as exc:
        return block(str(exc))

    cats = _find_categories(root)
    if cats is None:
        return block("Official material_categories.json was not found after extract.")

    cfg = load_config(Path(args.config) if args.config else None)
    record(f"inspect --root {root} --categories {cats}")
    records, summary = scan_frames(root, categories_path=cats, compute_md5=True)
    selection = select_adequate_categories(records, min_frames_per_sequence=cfg.min_frames_per_sequence)
    kept = selection.pop("records")
    bundle["category_selection"] = selection
    bundle["scan_summary"] = summary
    bundle["inspect"] = {"summary": summary, "task_preview": choose_task(kept)}
    _json_dump(work / "inspect.json", bundle["inspect"])
    _json_dump(work / "category_selection.json", selection)
    if len(selection["included_categories"]) < 2:
        bundle["blocked"] = "Fewer than two adequate categories after official mapping."
        write_category_feasibility_report(bundle, Path(args.report))
        return 2

    ns = argparse.Namespace(
        root=str(root),
        categories=str(cats),
        config=args.config,
        min_frames=cfg.min_frames_per_sequence,
        manifest=str(work / "manifest.csv"),
        out_dir=str(work / "splits"),
        splits=str(work / "splits"),
        skip_corruptions=args.skip_corruptions,
        sensor_holdout=None,
        sensor_holdout_note=None,
        work=str(work),
    )
    record(f"manifest --root {root} --out {work / 'manifest.csv'}")
    kept_md5 = kept
    task = choose_task(kept_md5, min_frames_per_sequence=cfg.min_frames_per_sequence)
    if task["label_field"] != "category":
        bundle["blocked"] = task.get("reason")
        bundle["inspect"]["task"] = task
        write_category_feasibility_report(bundle, Path(args.report))
        return 2
    df = records_to_frame(kept_md5, "category")
    df.to_csv(work / "manifest.csv", index=False)
    _json_dump(work / "manifest.meta.json", {"summary": summary, "task": task, "selection": selection, "n_manifest_rows": int(len(df))})

    record(f"split --manifest {work / 'manifest.csv'} --out-dir {work / 'splits'}")
    rc = cmd_split(ns)
    audit_path = work / "splits" / "audit.json"
    if audit_path.is_file():
        bundle["split_audit"] = json.loads(audit_path.read_text(encoding="utf-8"))
    if rc != 0:
        audit = bundle.get("split_audit") or {}
        n_dups = len(audit.get("cross_split_md5_duplicates") or [])
        n_seq = len(
            {
                seq
                for group in (audit.get("cross_split_md5_duplicates") or [])
                for seq in group.get("sequences") or []
            }
        )
        return block(
            "Split audit blocked: "
            f"{n_dups} exact-image MD5 groups cross splits ({n_seq} sequences). "
            "Evaluation refused; this is not a clean held-out test."
        )
    audit = bundle["split_audit"]

    record(f"train --root {root} --splits {work / 'splits'} --out {work / 'model'}")
    rc = cmd_train(argparse.Namespace(**{**vars(ns), "out": str(work / "model")}))
    if rc != 0:
        return rc
    train_meta = json.loads((work / "model" / "train_meta.json").read_text(encoding="utf-8"))
    bundle["train_meta"] = train_meta
    if train_meta.get("train_seconds", 0) > 15 * 60:
        print("WARNING: first model fit exceeded 15 minutes; not adding other models.", file=sys.stderr)

    record(f"calibrate --root {root} --splits {work / 'splits'} --model {work / 'model'} --out {work / 'gates'}")
    rc = cmd_calibrate(argparse.Namespace(**{**vars(ns), "model": str(work / "model"), "out": str(work / "gates")}))
    if rc != 0:
        return rc
    gate = json.loads((work / "gates" / "gate.json").read_text(encoding="utf-8"))
    bundle["gate"] = gate

    missing = []
    for label in task["classes"]:
        n_train = (audit.get("train") or {}).get("sequences_per_label", {}).get(label, 0)
        n_val = (audit.get("val") or {}).get("sequences_per_label", {}).get(label, 0)
        if n_train < 1 or n_val < 1:
            missing.append(label)
    if missing and not args.no_rerun:
        bundle["corrective_rerun"] = (
            f"One validation-only corrective rerun: dropped classes missing from train or val: {missing}. "
            "Test predictions were not used to make this decision."
        )
        record(f"# corrective rerun excluding {missing}")
        df2 = _filter_manifest_categories(read_table(work / "manifest.csv"), missing)
        df2.to_csv(work / "manifest.csv", index=False)
        rc = cmd_split(ns)
        if rc != 0:
            bundle["blocked"] = "Corrective split failed."
            write_category_feasibility_report(bundle, Path(args.report))
            return rc
        audit = json.loads((work / "splits" / "audit.json").read_text(encoding="utf-8"))
        bundle["split_audit"] = audit
        rc = cmd_train(argparse.Namespace(**{**vars(ns), "out": str(work / "model")}))
        if rc != 0:
            return rc
        bundle["train_meta"] = json.loads((work / "model" / "train_meta.json").read_text(encoding="utf-8"))
        rc = cmd_calibrate(argparse.Namespace(**{**vars(ns), "model": str(work / "model"), "out": str(work / "gates")}))
        if rc != 0:
            return rc
        gate = json.loads((work / "gates" / "gate.json").read_text(encoding="utf-8"))
        bundle["gate"] = gate
    elif missing:
        bundle["corrective_rerun"] = f"Classes missing from train/val ({missing}) but rerun disabled."

    record(f"evaluate --root {root} --splits {work / 'splits'} --model {work / 'model'} --gates {work / 'gates'} --out {work / 'eval'}")
    rc = cmd_evaluate(
        argparse.Namespace(
            **{
                **vars(ns),
                "model": str(work / "model"),
                "gates": str(work / "gates"),
                "out": str(work / "eval"),
            }
        )
    )
    if rc != 0:
        bundle["blocked"] = "Evaluation refused (duplicate leakage or gate fitted on test)."
        write_category_feasibility_report(bundle, Path(args.report))
        return rc
    eval_payload = json.loads((work / "eval" / "eval.json").read_text(encoding="utf-8"))
    bundle["eval"] = eval_payload
    record(f"report --eval {work / 'eval'} --out {work}")
    cmd_report(argparse.Namespace(eval=str(work / "eval"), out=str(work)))
    bundle["pipeline_ok"] = True
    write_category_feasibility_report(bundle, Path(args.report))
    _json_dump(work / "category_bundle.json", {k: v for k, v in bundle.items() if k != "eval"})
    print(f"wrote {args.report}")
    return 0


def cmd_infer_sequence(args: argparse.Namespace) -> int:
    cfg = load_config(Path(args.config) if args.config else None)
    eval_path = Path(args.eval) if args.eval else None
    cats = Path(args.categories) if args.categories else None
    if cats is None:
        guessed = _find_categories(Path(args.input))
        cats = guessed
    try:
        payload = infer_sequence(
            Path(args.input),
            Path(args.model),
            Path(args.gates),
            out_dir=Path(args.out),
            sequence_id=args.sequence_id,
            eval_path=eval_path,
            categories_path=cats,
            min_frames=cfg.min_frames_per_sequence,
            embed_previews=bool(args.embed_previews),
        )
    except FileNotFoundError as exc:
        print("BLOCKED:", exc, file=sys.stderr)
        return 2
    print(
        json.dumps(
            {
                "decision": payload.get("decision"),
                "prediction": payload.get("prediction"),
                "confidence": payload.get("confidence"),
                "frozen_threshold": payload.get("frozen_threshold"),
                "reason_codes": payload.get("reason_codes"),
                "sequence_id": payload.get("sequence_id"),
                "out": args.out,
            },
            indent=2,
        )
    )
    return 0 if payload.get("decision") != "INPUT_ERROR" else 2


def cmd_serve_demo(args: argparse.Namespace) -> int:
    from touchguard.demo_server import serve

    serve(address=args.address, port=int(args.port))
    return 0


def cmd_freeze_demo(args: argparse.Namespace) -> int:
    payload = freeze_demo_manifest(paths_from_env())
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps({"out": str(out), "blocker": payload.get("blocker"), "model_present": payload["artifacts"]["model.joblib"]["present"]}, indent=2))
    return 0 if not payload.get("blocker") else 2


def cmd_audit_replay(args: argparse.Namespace) -> int:
    bundle = audit_splits(Path(args.splits), Path(args.out))
    compact = {
        split: {
            "n_episodes": payload["n_episodes"],
            "n_sequences_in_split": payload["n_sequences_in_split"],
            "exclusion_counts": payload.get("exclusion_counts"),
            "episodes_per_label": payload.get("episodes_per_label"),
            "sparse_labels": payload.get("sparse_labels"),
        }
        for split, payload in bundle["audit"]["splits"].items()
    }
    print(json.dumps({"out": args.out, "splits": compact}, indent=2))
    return 0


def cmd_run_replay(args: argparse.Namespace) -> int:
    try:
        summary = run_replay(
            splits_dir=Path(args.splits),
            root=Path(args.root),
            model_dir=Path(args.model),
            gates_dir=Path(args.gates),
            eval_dir=Path(args.eval),
            out_dir=Path(args.out),
        )
    except (FileNotFoundError, RuntimeError) as exc:
        print("BLOCKED:", exc, file=sys.stderr)
        return 2
    print(
        json.dumps(
            {
                "n_val_episodes": summary["n_val_episodes"],
                "n_test_episodes": summary["n_test_episodes"],
                "demonstrated_adaptive_benefit": summary["comparison"]["demonstrated_adaptive_benefit"],
                "D": {
                    k: summary["policies_test"]["D"][k]
                    for k in (
                        "n_accepted",
                        "coverage",
                        "selective_risk",
                        "mean_contacts",
                        "fraction_request_second",
                        "transitions",
                    )
                },
                "out": args.out,
            },
            indent=2,
        )
    )
    return 0


def _find_categories(root: Path) -> Path | None:
    for cand in (
        root / "material_categories.json",
        root / "materials" / "material_categories.json",
        root.parent / "material_categories.json",
    ):
        if cand.is_file():
            return cand
    return None


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="touchguard", description="TouchGuard feasibility CLI")
    from touchguard.contact_value import register as register_contact_value

    sub = p.add_subparsers(dest="cmd", required=True)
    register_contact_value(sub)

    d = sub.add_parser("download-demo", help="Download the public GitHub demo material (~few MB)")
    d.add_argument("--out", default="data/demo")
    d.set_defaults(func=cmd_download_demo)

    f = sub.add_parser("figshare-command", help="Print the explicit 9.23 GB Figshare download command")
    f.add_argument("--out", default="data/raw/rct_dataset.zip")
    f.set_defaults(func=cmd_figshare_command)

    i = sub.add_parser("inspect", help="Inspect a local RCT root and propose a task")
    i.add_argument("--root", required=True)
    i.add_argument("--categories")
    i.add_argument("--out")
    i.add_argument("--min-frames", type=int, default=4)
    i.set_defaults(func=cmd_inspect)

    m = sub.add_parser("manifest", help="Write a verified-field manifest")
    m.add_argument("--root", required=True)
    m.add_argument("--out", default="reports/manifest.csv")
    m.add_argument("--config", default="configs/default.yaml")
    m.add_argument("--categories")
    m.set_defaults(func=cmd_manifest)

    s = sub.add_parser("split", help="Create sequence-disjoint splits and audit them")
    s.add_argument("--manifest", required=True)
    s.add_argument("--out-dir", default="reports/splits")
    s.add_argument("--config", default="configs/default.yaml")
    s.add_argument("--sensor-holdout")
    s.set_defaults(func=cmd_split)

    t = sub.add_parser("train", help="Fit scaler+logistic regression on train split only")
    t.add_argument("--root", required=True)
    t.add_argument("--splits", required=True)
    t.add_argument("--out", default="reports/model")
    t.add_argument("--config", default="configs/default.yaml")
    t.set_defaults(func=cmd_train)

    c = sub.add_parser("calibrate", help="Freeze gate thresholds on validation only")
    c.add_argument("--root", required=True)
    c.add_argument("--splits", required=True)
    c.add_argument("--model", required=True)
    c.add_argument("--out", default="reports/gates")
    c.add_argument("--config", default="configs/default.yaml")
    c.set_defaults(func=cmd_calibrate)

    e = sub.add_parser("evaluate", help="Evaluate frozen gates on held-out test sequences")
    e.add_argument("--root", required=True)
    e.add_argument("--splits", required=True)
    e.add_argument("--model", required=True)
    e.add_argument("--gates", required=True)
    e.add_argument("--out", default="reports/eval")
    e.add_argument("--config", default="configs/default.yaml")
    e.add_argument("--skip-corruptions", action="store_true")
    e.add_argument("--sensor-holdout-note")
    e.set_defaults(func=cmd_evaluate)

    r = sub.add_parser("report", help="Write markdown tables from eval.json")
    r.add_argument("--eval", default="reports/eval")
    r.add_argument("--out", default="reports")
    r.set_defaults(func=cmd_report)

    a = sub.add_parser("run-all", help="Run the bounded experiment on a local root")
    a.add_argument("--root", required=True)
    a.add_argument("--work", default="reports")
    a.add_argument("--config", default="configs/default.yaml")
    a.add_argument("--categories")
    a.add_argument("--sensor-holdout")
    a.add_argument("--skip-corruptions", action="store_true")
    a.set_defaults(func=cmd_run_all)

    v = sub.add_parser("versions", help="Print installed dependency versions")
    v.set_defaults(func=cmd_versions)

    va = sub.add_parser("verify-archive", help="MD5-check a local rct_dataset.zip against the published checksum")
    va.add_argument("--zip")
    va.add_argument("--out")
    va.set_defaults(func=cmd_verify_archive)

    iz = sub.add_parser("inspect-zip", help="List zip entries without extracting payloads")
    iz.add_argument("--zip")
    iz.add_argument("--out")
    iz.set_defaults(func=cmd_inspect_zip)

    xa = sub.add_parser("extract-archive", help="Extract catalog + contact frames from the official zip")
    xa.add_argument("--zip")
    xa.add_argument("--dest", default="data/rct")
    xa.add_argument("--out")
    xa.set_defaults(func=cmd_extract_archive)

    rc = sub.add_parser("run-category", help="Bounded real-archive category experiment (writes reports/category)")
    rc.add_argument("--zip")
    rc.add_argument("--extract-dir", default="data/rct")
    rc.add_argument("--work", default="reports/category")
    rc.add_argument("--report", default="docs/category_feasibility_report.md")
    rc.add_argument("--config", default="configs/default.yaml")
    rc.add_argument("--skip-corruptions", action="store_true")
    rc.add_argument("--no-rerun", action="store_true")
    rc.set_defaults(func=cmd_run_category)

    inf = sub.add_parser("infer-sequence", help="Run frozen category model/gate on one contact sequence")
    inf.add_argument("--input", required=True, help="Single sequence folder, or RCT extract root with --sequence-id")
    inf.add_argument("--model", default="reports/category/model")
    inf.add_argument("--gates", default="reports/category/gates")
    inf.add_argument("--out", required=True)
    inf.add_argument("--sequence-id")
    inf.add_argument("--eval", default="reports/category/eval/eval.json")
    inf.add_argument("--categories")
    inf.add_argument("--config", default="configs/default.yaml")
    inf.add_argument("--embed-previews", action="store_true")
    inf.set_defaults(func=cmd_infer_sequence)

    sd = sub.add_parser("serve-demo", help="Launch the local 127.0.0.1 inspector")
    sd.add_argument("--address", default="127.0.0.1")
    sd.add_argument("--port", type=int, default=8501)
    sd.set_defaults(func=cmd_serve_demo)

    fd = sub.add_parser("freeze-demo", help="Write docs/demo_manifest.json from local category artifacts")
    fd.add_argument("--out", default="docs/demo_manifest.json")
    fd.set_defaults(func=cmd_freeze_demo)

    ar = sub.add_parser("audit-replay", help="Build and audit two-contact replay episodes (no model fit)")
    ar.add_argument("--splits", default="reports/category/splits")
    ar.add_argument("--out", default="reports/replay")
    ar.set_defaults(func=cmd_audit_replay)

    rr = sub.add_parser("run-replay", help="Run frozen two-contact offline replay on val/test episodes")
    rr.add_argument("--splits", default="reports/category/splits")
    rr.add_argument("--root", default="data/rct/rct_dataset")
    rr.add_argument("--model", default="reports/category/model")
    rr.add_argument("--gates", default="reports/category/gates")
    rr.add_argument("--eval", default="reports/category/eval")
    rr.add_argument("--out", default="reports/replay")
    rr.set_defaults(func=cmd_run_replay)
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)
