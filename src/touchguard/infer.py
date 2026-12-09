"""Single-sequence inference against a frozen category model and gate."""

from __future__ import annotations

import html
import json
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from touchguard.gates import load_gate_dir
from touchguard.model import aggregate_sequences, apply_gates, load_model, predict_frames
from touchguard.sequence_io import SequenceLoad, load_sequence_folder, retrospective_category, sha256_file

CONFIDENCE_NOTE = (
    "This confidence score is the maximum class score of the mean frame-level softmax. "
    "It is not a calibrated probability that the prediction is correct."
)
PREDICT_NOTE = (
    "PREDICT means the configured quality-and-confidence gate accepted this input. "
    "Acceptance does not establish that the prediction is correct."
)
REACQUIRE_NOTE = (
    "REACQUIRE is a recommendation to obtain another contact. "
    "It is not an executed robot action and has not been shown to improve outcomes."
)
INPUT_ERROR_NOTE = (
    "The sequence could not be processed. No class prediction was produced."
)


def load_frozen_artifacts(model_dir: Path, gates_dir: Path) -> dict[str, Any]:
    model_dir = Path(model_dir)
    gates_dir = Path(gates_dir)
    model_path = model_dir / "model.joblib"
    meta_path = model_dir / "train_meta.json"
    gate_path = gates_dir / "gate.json"
    missing = [str(p) for p in (model_path, meta_path, gate_path) if not p.is_file()]
    if missing:
        raise FileNotFoundError(
            "Category artifacts missing: " + ", ".join(missing) + ". Not substituting another model."
        )
    train_meta = json.loads(meta_path.read_text(encoding="utf-8"))
    gate, gate_raw = load_gate_dir(gates_dir)
    pipe = load_model(model_dir)
    model_classes = [str(c) for c in pipe.named_steps["clf"].classes_]
    meta_classes = [str(c) for c in train_meta.get("classes") or []]
    if meta_classes and meta_classes != model_classes:
        raise RuntimeError("train_meta.json classes do not match model.joblib classes.")
    return {
        "pipe": pipe,
        "gate": gate,
        "gate_raw": gate_raw,
        "train_meta": train_meta,
        "classes": model_classes,
        "image_size": int(train_meta.get("image_size") or 24),
        "model_path": model_path,
        "meta_path": meta_path,
        "gate_path": gate_path,
        "hashes": {
            "model.joblib": {"sha256": sha256_file(model_path), "bytes": model_path.stat().st_size},
            "train_meta.json": {"sha256": sha256_file(meta_path), "bytes": meta_path.stat().st_size},
            "gate.json": {"sha256": sha256_file(gate_path), "bytes": gate_path.stat().st_size},
        },
    }


def load_experiment_context(eval_path: Path | None) -> dict[str, Any]:
    if eval_path is None:
        return {"status": "NOT PROVIDED"}
    path = Path(eval_path)
    if path.is_dir():
        path = path / "eval.json"
    if not path.is_file():
        return {"status": "NOT PROVIDED", "reason": f"eval.json not found: {path}"}
    payload = json.loads(path.read_text(encoding="utf-8"))
    clean = payload.get("clean_test") or {}
    baselines = payload.get("baselines_test") or {}
    matched = payload.get("matched_coverage_clean") or {}
    black = ((payload.get("corruptions") or {}).get("black") or {}).get("severe") or {}
    return {
        "status": "OK",
        "path": str(path),
        "sha256": sha256_file(path),
        "unit": payload.get("unit"),
        "n_test_sequences": clean.get("n_sequences"),
        "ungated_accuracy": (clean.get("A") or {}).get("ungated_accuracy"),
        "ungated_macro_f1": (clean.get("A") or {}).get("ungated_macro_f1"),
        "majority_accuracy": (baselines.get("majority_class") or {}).get("accuracy"),
        "majority_class": (baselines.get("majority_class") or {}).get("majority_class"),
        "gate_B": {
            "coverage": (clean.get("B") or {}).get("coverage"),
            "selective_risk": (clean.get("B") or {}).get("selective_risk"),
            "n_accepted": (clean.get("B") or {}).get("n_accepted"),
        },
        "gate_C": {
            "coverage": (clean.get("C") or {}).get("coverage"),
            "selective_risk": (clean.get("C") or {}).get("selective_risk"),
            "n_accepted": (clean.get("C") or {}).get("n_accepted"),
        },
        "B_and_C_identical_on_clean": (
            (clean.get("B") or {}).get("coverage") == (clean.get("C") or {}).get("coverage")
            and (clean.get("B") or {}).get("selective_risk") == (clean.get("C") or {}).get("selective_risk")
        ),
        "C_better_at_matched_coverage": matched.get("C_better_at_matched_coverage"),
        "black_severe_C_coverage": (black.get("C") or {}).get("coverage"),
        "black_severe_C_n_accepted": (black.get("C") or {}).get("n_accepted"),
        "black_severe_C_selective_risk": (black.get("C") or {}).get("selective_risk"),
        "deployment_readiness": (payload.get("deployment_readiness") or {}).get("deployment_readiness"),
        "unseen_material_generalization": payload.get("unseen_material_generalization"),
        "limitations": [
            "Same materials may appear in train, validation, and test. This is not unseen-material generalization.",
            "Reacquisition is recommended, not executed, and has not been shown to improve outcomes.",
            "Synthetic corruption tests are not real sensor-failure validation.",
            "No robot or industrial deployment validation.",
            "Dataset checksum and model integrity checks are not proof of predictive reliability.",
            "A PREDICT decision is gate acceptance, not a correctness claim.",
        ],
    }


def _reason_bundle(seq: SequenceLoad, gated: pd.Series | None, gate_threshold: float) -> tuple[str, list[str], list[str]]:
    if not seq.ok:
        codes = list(seq.reason_codes)
        return "INPUT_ERROR", codes, [seq.explanation]
    if gated is None or gated.get("pred") in (None, "") or (isinstance(gated.get("pred"), float) and np.isnan(gated.get("pred"))):
        return "INPUT_ERROR", ["no_prediction"], [INPUT_ERROR_NOTE]

    quality = gated.get("quality_fail")
    if quality is not None and not (isinstance(quality, float) and np.isnan(quality)):
        quality_text = str(quality)
    else:
        quality_text = None
    conf = float(gated.get("confidence") or 0.0)
    accept_c = bool(gated.get("accept_C"))
    codes: list[str] = []
    texts: list[str] = []
    if quality_text:
        codes.append(f"quality_{quality_text}")
        texts.append(f"Quality check recorded {quality_text}.")
    if conf < gate_threshold:
        codes.append("below_confidence_threshold")
        texts.append(
            f"Sequence confidence {conf:.6f} is below the frozen validation threshold {gate_threshold:.12f}."
        )
    if accept_c:
        codes.append("gate_accepted")
        texts.append(
            "Quality checks passed and confidence met the frozen threshold. "
            "This is gate acceptance, not a correctness guarantee."
        )
        return "PREDICT", codes, texts
    if not codes:
        codes.append("gate_rejected")
        texts.append("The quality-and-confidence gate did not accept this sequence.")
    return "REACQUIRE", codes, texts


def infer_sequence(
    input_dir: Path,
    model_dir: Path,
    gates_dir: Path,
    *,
    out_dir: Path | None = None,
    sequence_id: str | None = None,
    eval_path: Path | None = None,
    categories_path: Path | None = None,
    min_frames: int = 4,
    illustration: dict[str, Any] | None = None,
    embed_previews: bool = False,
) -> dict[str, Any]:
    artifacts = load_frozen_artifacts(model_dir, gates_dir)
    context = load_experiment_context(eval_path)
    loaded = load_sequence_folder(Path(input_dir), sequence_id=sequence_id, min_frames=min_frames)
    input_hashes = [
        {"filename": f.filename, "sha256": f.sha256, "bytes": f.path.stat().st_size if f.path.is_file() else None}
        for f in loaded.frames
    ]

    retrospective = None
    if loaded.material_id:
        retrospective = retrospective_category(loaded.material_id, categories_path)

    payload: dict[str, Any] = {
        "schema": "touchguard.infer_sequence.v1",
        "decision": "INPUT_ERROR",
        "prediction": None,
        "class_scores": None,
        "confidence": None,
        "confidence_note": CONFIDENCE_NOTE,
        "frozen_threshold": artifacts["gate"].confidence_threshold,
        "threshold_fitted_on": artifacts["gate"].fitted_on_split,
        "quality_fail": None,
        "reason_codes": list(loaded.reason_codes),
        "explanations": [loaded.explanation] if loaded.explanation else [],
        "n_frames": len(loaded.frames),
        "n_readable_frames": sum(1 for f in loaded.frames if f.readable),
        "ordering_rule": loaded.ordering_rule,
        "layout": loaded.layout,
        "sequence_id": loaded.sequence_id or "UNKNOWN",
        "material_id": loaded.material_id or "NOT PROVIDED",
        "position_id": loaded.position_id or "NOT PROVIDED",
        "sensor_id": loaded.sensor_id or "NOT PROVIDED",
        "unresolved_metadata": loaded.unresolved,
        "retrospective_reference": {
            "known_category": retrospective or "NOT PROVIDED",
            "source": str(categories_path) if categories_path else "NOT PROVIDED",
            "used_for_decision": False,
            "note": (
                "If present, this catalog label is shown only as retrospective reference. "
                "It is not used to compute the prediction or recommendation."
            ),
        },
        "gate_views": None,
        "inference_latency_seconds": None,
        "latency_excludes": "model_and_gate_loading",
        "artifacts": {
            "model_dir": str(Path(model_dir)),
            "gates_dir": str(Path(gates_dir)),
            "hashes": artifacts["hashes"],
            "classes": artifacts["classes"],
            "image_size": artifacts["image_size"],
            "features": artifacts["train_meta"].get("features"),
            "model": artifacts["train_meta"].get("model"),
            "n_train_sequences": artifacts["train_meta"].get("n_train_sequences"),
        },
        "experiment_context": context,
        "illustration": illustration,
        "input": {
            "dir": loaded.input_dir or str(Path(input_dir)),
            "n_sequences_found": loaded.n_sequences_found,
            "frames": [
                {
                    "filename": f.filename,
                    "frame_index": f.frame_index,
                    "sha256": f.sha256,
                    "width": f.width,
                    "height": f.height,
                    "format": f.format,
                    "readable": f.readable,
                    "error": f.error,
                }
                for f in loaded.frames
            ],
            "input_hashes": input_hashes,
            "raw_inputs_modified": False,
        },
        "notes": {
            "predict": PREDICT_NOTE,
            "reacquire": REACQUIRE_NOTE,
            "input_error": INPUT_ERROR_NOTE,
        },
    }

    if not loaded.ok:
        payload["decision"] = "INPUT_ERROR"
        _maybe_write(payload, out_dir, loaded, embed_previews=False)
        return payload

    rows = []
    for frame in loaded.frames:
        rows.append(
            {
                "relative_image_path": frame.relative_image_path,
                "sequence_id": loaded.sequence_id or "UNKNOWN",
                "frame_index": frame.frame_index,
                "label": "",
                "material_id": loaded.material_id or "",
                "sensor_id": loaded.sensor_id or "",
                "position_id": loaded.position_id or "",
                "category": "",
                "split": "",
            }
        )
    frame_df = pd.DataFrame(rows)
    t0 = time.perf_counter()
    frame_pred = predict_frames(
        frame_df,
        Path(loaded.input_dir),
        artifacts["pipe"],
        artifacts["image_size"],
        artifacts["gate"].quality,
    )
    seq_pred = aggregate_sequences(frame_pred, artifacts["classes"])
    gated_df = apply_gates(seq_pred, artifacts["gate"])
    latency = float(time.perf_counter() - t0)
    payload["inference_latency_seconds"] = latency

    gated = gated_df.iloc[0]
    scores = _mean_class_scores(frame_pred, artifacts["classes"])
    pred = gated.get("pred")
    if pred is not None and isinstance(pred, float) and np.isnan(pred):
        pred = None
    quality = gated.get("quality_fail")
    if quality is not None and isinstance(quality, float) and np.isnan(quality):
        quality = None

    decision, codes, texts = _reason_bundle(loaded, gated, artifacts["gate"].confidence_threshold)
    payload["decision"] = decision
    payload["prediction"] = None if decision == "INPUT_ERROR" else pred
    payload["class_scores"] = None if decision == "INPUT_ERROR" else scores
    payload["confidence"] = None if decision == "INPUT_ERROR" else float(gated.get("confidence") or 0.0)
    payload["quality_fail"] = quality
    payload["reason_codes"] = codes
    payload["explanations"] = texts
    payload["gate_views"] = {
        "A": {"accept": bool(gated.get("accept_A")), "recommend": str(gated.get("recommend_A"))},
        "B": {"accept": bool(gated.get("accept_B")), "recommend": str(gated.get("recommend_B"))},
        "C": {"accept": bool(gated.get("accept_C")), "recommend": str(gated.get("recommend_C"))},
        "primary": "C",
        "note": "The exported decision uses gate C (quality checks plus the frozen confidence threshold).",
    }
    if decision == "INPUT_ERROR":
        payload["prediction"] = None
        payload["class_scores"] = None
        payload["confidence"] = None

    # Verify input bytes still match the pre-inference hashes.
    after = [sha256_file(f.path) for f in loaded.frames]
    before = [f.sha256 for f in loaded.frames]
    payload["input"]["raw_inputs_modified"] = after != before

    _maybe_write(payload, out_dir, loaded, embed_previews=embed_previews)
    return payload


def _mean_class_scores(frame_pred: pd.DataFrame, classes: list[str]) -> dict[str, float]:
    mats = []
    for raw in frame_pred["proba_json"].tolist():
        if not raw:
            continue
        parsed = json.loads(raw)
        mats.append([float(parsed.get(c, 0.0)) for c in classes])
    if not mats:
        return {c: 0.0 for c in classes}
    mean_p = np.mean(np.asarray(mats), axis=0)
    return {c: float(p) for c, p in zip(classes, mean_p)}


def _relativize(obj: Any, repo_root: Path) -> Any:
    root = str(repo_root.resolve())
    root_slash = root.replace("\\", "/")
    if isinstance(obj, str):
        text = obj
        if text.startswith(root):
            return Path(text).resolve().relative_to(repo_root.resolve()).as_posix()
        if text.replace("\\", "/").startswith(root_slash):
            return text.replace("\\", "/")[len(root_slash) :].lstrip("/")
        return obj
    if isinstance(obj, list):
        return [_relativize(x, repo_root) for x in obj]
    if isinstance(obj, dict):
        return {k: _relativize(v, repo_root) for k, v in obj.items()}
    return obj


def _maybe_write(payload: dict[str, Any], out_dir: Path | None, loaded: SequenceLoad, *, embed_previews: bool) -> None:
    if out_dir is None:
        return
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    repo_root = Path(__file__).resolve().parents[2]
    written = _relativize(payload, repo_root)
    (out / "decision.json").write_text(json.dumps(written, indent=2, default=str), encoding="utf-8")
    previews = []
    if embed_previews:
        for frame in loaded.frames[:16]:
            try:
                previews.append((frame.filename, frame.path.read_bytes()))
            except OSError:
                continue
    (out / "report.html").write_text(render_report_html(written, previews or None), encoding="utf-8")


def render_report_html(payload: dict[str, Any], previews: list[tuple[str, bytes]] | None = None) -> str:
    decision = str(payload.get("decision") or "INPUT_ERROR")
    tone = {"PREDICT": "#1d4f91", "REACQUIRE": "#8a5a00", "INPUT_ERROR": "#8b1e1e"}.get(decision, "#333")
    scores = payload.get("class_scores") or {}
    score_rows = "".join(
        f"<tr><td>{html.escape(str(k))}</td><td>{v:.6f}</td></tr>" for k, v in scores.items()
    ) or "<tr><td colspan='2'>NOT PROVIDED</td></tr>"
    reasons = "".join(f"<li><code>{html.escape(str(c))}</code></li>" for c in payload.get("reason_codes") or [])
    texts = "".join(f"<p>{html.escape(str(t))}</p>" for t in payload.get("explanations") or [])
    ctx = payload.get("experiment_context") or {}
    limits = "".join(f"<li>{html.escape(str(x))}</li>" for x in ctx.get("limitations") or [])
    hashes = payload.get("artifacts", {}).get("hashes") or {}
    hash_rows = "".join(
        f"<tr><td>{html.escape(name)}</td><td><code>{html.escape(info.get('sha256', ''))}</code></td></tr>"
        for name, info in hashes.items()
    )
    preview_html = ""
    if previews:
        parts = []
        for name, blob in previews:
            b64 = __import__("base64").b64encode(blob).decode("ascii")
            parts.append(
                f"<figure><img src='data:image/png;base64,{b64}' alt='{html.escape(name)}'>"
                f"<figcaption>{html.escape(name)}</figcaption></figure>"
            )
        preview_html = "<h2>Contact frames</h2><div class='frames'>" + "".join(parts) + "</div>"
    illustration = payload.get("illustration") or {}
    illust = ""
    if illustration:
        illust = (
            f"<p class='note'><strong>{html.escape(str(illustration.get('title') or 'Selected illustration'))}.</strong> "
            f"{html.escape(str(illustration.get('note') or ''))}</p>"
        )
    acc = ctx.get("ungated_accuracy")
    f1 = ctx.get("ungated_macro_f1")
    maj = ctx.get("majority_accuracy")
    ctx_block = "<p>Aggregate experiment metrics: NOT PROVIDED.</p>"
    if ctx.get("status") == "OK":
        ctx_block = (
            f"<ul>"
            f"<li>Ungated accuracy: {acc:.4f} on {ctx.get('n_test_sequences')} test sequences</li>"
            f"<li>Ungated macro-F1: {f1:.4f}</li>"
            f"<li>Majority-class accuracy: {maj:.4f} ({html.escape(str(ctx.get('majority_class')))})</li>"
            f"<li>Clean B coverage { (ctx.get('gate_B') or {}).get('coverage') } / "
            f"C coverage { (ctx.get('gate_C') or {}).get('coverage') } "
            f"(identical on this recorded clean test: {ctx.get('B_and_C_identical_on_clean')})</li>"
            f"<li>Deployment readiness: {html.escape(str(ctx.get('deployment_readiness')))}</li>"
            f"</ul>"
        )
    pred = payload.get("prediction")
    conf = payload.get("confidence")
    conf_s = "NOT PROVIDED" if conf is None else f"{conf:.6f}"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>TouchGuard sequence report</title>
<style>
html {{ color-scheme: light; background: #fff; }}
body {{ font-family: Segoe UI, Helvetica, Arial, sans-serif; margin: 1.5rem; color: #222; background: #fff; max-width: 900px; }}
h1 {{ margin-bottom: 0.2rem; }}
.decision {{ font-size: 1.4rem; font-weight: 700; color: {tone}; }}
.note, .warn {{ background: #f4f4f4; padding: 0.8rem 1rem; }}
.warn {{ background: #f8efe6; }}
table {{ border-collapse: collapse; width: 100%; margin: 0.8rem 0; }}
td, th {{ border: 1px solid #ccc; padding: 0.35rem 0.5rem; text-align: left; }}
code {{ font-size: 0.9em; }}
.frames {{ display: flex; flex-wrap: wrap; gap: 0.5rem; }}
.frames img {{ width: 96px; height: 96px; object-fit: contain; background: #111; }}
figcaption {{ font-size: 0.75rem; }}
details {{ margin-top: 1rem; }}
</style>
</head>
<body>
<h1>TouchGuard</h1>
<p>Offline tactile predict / abstain / reacquire report. No robot action. Not a safety certification.</p>
{illust}
<p class="decision">Recommendation: {html.escape(decision)}</p>
<table>
<tr><th>Predicted category</th><td>{html.escape(str(pred if pred is not None else "NOT PROVIDED"))}</td></tr>
<tr><th>Confidence score</th><td>{conf_s}</td></tr>
<tr><th>Frozen threshold</th><td>{payload.get("frozen_threshold")}</td></tr>
<tr><th>Quality fail</th><td>{html.escape(str(payload.get("quality_fail") or "none"))}</td></tr>
<tr><th>Frames</th><td>{payload.get("n_readable_frames")} readable / {payload.get("n_frames")} listed</td></tr>
<tr><th>Sequence id</th><td>{html.escape(str(payload.get("sequence_id")))}</td></tr>
<tr><th>Inference latency (s)</th><td>{payload.get("inference_latency_seconds")}</td></tr>
<tr><th>Retrospective catalog label</th><td>{html.escape(str((payload.get("retrospective_reference") or {}).get("known_category")))}</td></tr>
</table>
<p class="note">{html.escape(CONFIDENCE_NOTE)}</p>
<p class="warn">{html.escape(payload.get("notes", {}).get(decision.lower(), PREDICT_NOTE if decision=="PREDICT" else REACQUIRE_NOTE if decision=="REACQUIRE" else INPUT_ERROR_NOTE))}</p>
<h2>Why</h2>
<ul>{reasons}</ul>
{texts}
<h2>Class scores</h2>
<table><tr><th>Category</th><th>Mean softmax</th></tr>{score_rows}</table>
{preview_html}
<h2>Recorded experiment context</h2>
{ctx_block}
<ul>{limits}</ul>
<details>
<summary>Evidence and provenance</summary>
<table>
<tr><th>Model / gate files</th><th>SHA-256</th></tr>
{hash_rows}
</table>
<pre>{html.escape(json.dumps({k: payload[k] for k in ("gate_views", "unresolved_metadata", "artifacts", "input") if k in payload}, indent=2, default=str))}</pre>
</details>
</body>
</html>
"""
