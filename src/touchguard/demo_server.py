"""Local 127.0.0.1 inspector. stdlib HTTP; no cloud APIs or disk browsing."""

from __future__ import annotations

import html
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from touchguard.demo_catalog import (
    PathEscapeError,
    build_ui_catalog,
    paths_from_env,
    resolve_example_dir,
)
from touchguard.infer import infer_sequence, render_report_html

MIME = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".bmp": "image/bmp",
}


def _page(body: str, status_note: str = "") -> bytes:
    note = f"<p class='warn'>{html.escape(status_note)}</p>" if status_note else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>TouchGuard</title>
<style>
html {{ color-scheme: light; background: #fff; }}
body {{ font-family: Segoe UI, Helvetica, Arial, sans-serif; margin: 1.25rem auto; max-width: 980px; color: #222; background: #fff; }}
h1 {{ margin-bottom: 0.25rem; }}
.sub {{ color: #444; margin-top: 0; }}
.warn, .note {{ background: #f4f4f4; padding: 0.7rem 0.9rem; }}
.warn {{ background: #f8efe6; }}
label, select, button {{ font-size: 1rem; }}
select {{ max-width: 100%; }}
.frames {{ display: flex; flex-wrap: wrap; gap: 0.4rem; }}
.frames img {{ width: 96px; height: 96px; object-fit: contain; background: #111; }}
table {{ border-collapse: collapse; width: 100%; }}
td, th {{ border: 1px solid #ccc; padding: 0.35rem 0.5rem; text-align: left; }}
a.dl {{ display: inline-block; margin-right: 1rem; }}
</style>
</head>
<body>
<h1>TouchGuard</h1>
<p class="sub">Inspect a tactile contact sequence and understand its prediction or reacquisition recommendation. Offline decision support — not robot control, not a safety certification.</p>
{note}
{body}
</body>
</html>""".encode("utf-8")


def make_handler(paths: dict[str, Path]):
    catalog = build_ui_catalog(paths)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args) -> None:
            print("[demo]", fmt % args)

        def _send(self, code: int, body: bytes, content_type: str = "text/html; charset=utf-8") -> None:
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _item(self, key: str) -> dict | None:
            for row in catalog:
                if row.get("key") == key or row.get("sequence_id") == key:
                    return row
            return None

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path == "/":
                self._send(200, self._index(parse_qs(parsed.query)))
                return
            if parsed.path == "/frame":
                self._frame(parse_qs(parsed.query))
                return
            if parsed.path in {"/download.json", "/download.html"}:
                self._download(parsed.path, parse_qs(parsed.query))
                return
            self._send(404, _page("<p>Not found.</p>", "INPUT_ERROR"))

        def _index(self, query: dict[str, list[str]]) -> bytes:
            model_ok = (paths["model_dir"] / "model.joblib").is_file()
            if not model_ok:
                return _page(
                    "<p>The category model at reports/category/model/model.joblib is missing. "
                    "This UI will not substitute the demo-stage contact-position model or retrain.</p>",
                    "Category model missing",
                )
            if not catalog:
                return _page("<p>No held-out examples were found under the configured data root.</p>")
            selected_key = (query.get("example") or [catalog[0]["key"]])[0]
            item = self._item(selected_key) or catalog[0]
            options = []
            for row in catalog:
                mark = "illustration" if row.get("illustration") else row.get("tag")
                sel = " selected" if row.get("key") == item.get("key") else ""
                label = html.escape(f"{row['sequence_id']} [{mark}]")
                options.append(f"<option value='{html.escape(row['key'])}'{sel}>{label}</option>")
            form = (
                "<form method='get' action='/'>"
                "<label>Select a curated illustration or another eligible held-out sequence. "
                "Accepted wrong predictions are listed, not hidden.</label><br>"
                f"<select name='example' onchange='this.form.submit()'>{''.join(options)}</select> "
                "<button type='submit'>Inspect</button>"
                "</form>"
                "<p>Arbitrary folders are CLI-only. This UI does not browse the rest of the disk.</p>"
            )
            try:
                result, seq_dir = _run_item(paths, item)
            except (PathEscapeError, FileNotFoundError, RuntimeError) as exc:
                return _page(form + f"<p>{html.escape(str(exc))}</p>", "INPUT_ERROR")
            body = form + _result_html(item, result)
            return _page(body)

        def _frame(self, query: dict[str, list[str]]) -> None:
            key = (query.get("example") or [""])[0]
            name = (query.get("name") or [""])[0]
            item = self._item(key)
            if item is None or not name or "/" in name or "\\" in name or ".." in name:
                self._send(404, b"not found", "text/plain")
                return
            try:
                seq_dir = _seq_dir(paths, item)
                path = (seq_dir / Path(name).name).resolve()
                path.relative_to(seq_dir.resolve())
            except (PathEscapeError, FileNotFoundError, ValueError):
                self._send(404, b"not found", "text/plain")
                return
            if not path.is_file():
                self._send(404, b"not found", "text/plain")
                return
            data = path.read_bytes()
            self._send(200, data, MIME.get(path.suffix.lower(), "application/octet-stream"))

        def _download(self, path: str, query: dict[str, list[str]]) -> None:
            key = (query.get("example") or [""])[0]
            item = self._item(key)
            if item is None:
                self._send(404, b"not found", "text/plain")
                return
            result, seq_dir = _run_item(paths, item)
            if path.endswith(".json"):
                body = json.dumps(result, indent=2, default=str).encode("utf-8")
                self._send(200, body, "application/json")
                return
            frames = result.get("input", {}).get("frames") or []
            previews = []
            for frame in frames[:12]:
                img = seq_dir / frame["filename"]
                if img.is_file():
                    previews.append((frame["filename"], img.read_bytes()))
            body = render_report_html(result, previews).encode("utf-8")
            self._send(200, body, "text/html; charset=utf-8")

    return Handler


def _seq_dir(paths: dict[str, Path], item: dict) -> Path:
    root = paths["synthetic_root"] if item.get("synthetic") else paths["data_root"]
    return resolve_example_dir(item["sequence_id"], root)


def _run_item(paths: dict[str, Path], item: dict) -> tuple[dict, Path]:
    seq_dir = _seq_dir(paths, item)
    cats = paths["categories"] if paths["categories"].is_file() else None
    result = infer_sequence(
        seq_dir,
        paths["model_dir"],
        paths["gates_dir"],
        sequence_id=item["sequence_id"],
        eval_path=paths["eval_json"],
        categories_path=cats,
        illustration={k: item.get(k) for k in ("key", "title", "note", "synthetic", "kind")},
    )
    return result, seq_dir


def _result_html(item: dict, result: dict) -> str:
    decision = html.escape(str(result.get("decision")))
    pred = html.escape(str(result.get("prediction") or "NOT PROVIDED"))
    conf = result.get("confidence")
    conf_s = "NOT PROVIDED" if conf is None else f"{conf:.6f}"
    known = html.escape(str((result.get("retrospective_reference") or {}).get("known_category")))
    reasons = "".join(f"<li><code>{html.escape(str(c))}</code></li>" for c in result.get("reason_codes") or [])
    texts = "".join(f"<p>{html.escape(str(t))}</p>" for t in result.get("explanations") or [])
    scores = result.get("class_scores") or {}
    score_rows = "".join(
        f"<tr><td>{html.escape(str(k))}</td><td>{v:.6f}</td></tr>" for k, v in scores.items()
    ) or "<tr><td colspan='2'>NOT PROVIDED</td></tr>"
    frames = result.get("input", {}).get("frames") or []
    key = html.escape(item["key"])
    figs = []
    caption = (
        "SYNTHETIC black corruption of RCT frames. Not a real sensor failure."
        if item.get("synthetic")
        else "RCT data (CC BY 4.0). Shown as recorded contact frames, not as TouchGuard originals."
    )
    for frame in frames[:8]:
        name = html.escape(frame["filename"])
        figs.append(
            f"<figure><img src='/frame?example={key}&name={name}' alt='{name}'>"
            f"<figcaption>{name}</figcaption></figure>"
        )
    ctx = result.get("experiment_context") or {}
    if ctx.get("status") == "OK":
        ctx_html = (
            f"<p>Ungated accuracy {ctx.get('ungated_accuracy'):.4f}, "
            f"macro-F1 {ctx.get('ungated_macro_f1'):.4f}, "
            f"majority {ctx.get('majority_accuracy'):.4f} "
            f"({html.escape(str(ctx.get('majority_class')))}) on {ctx.get('n_test_sequences')} sequences. "
            f"Clean B and C coverage are identical: {ctx.get('B_and_C_identical_on_clean')}.</p>"
        )
    else:
        ctx_html = "<p>Aggregate metrics: NOT PROVIDED.</p>"
    limits = "".join(f"<li>{html.escape(str(x))}</li>" for x in ctx.get("limitations") or [])
    hashes = json.dumps(result.get("artifacts", {}).get("hashes"), indent=2)
    return f"""
<p class="note"><strong>{html.escape(item.get('title') or '')}</strong> {html.escape(item.get('note') or '')}</p>
<h2>Recommendation: {decision}</h2>
<p>{html.escape(str((result.get('notes') or {}).get(str(result.get('decision') or '').lower(), '')))}</p>
<table>
<tr><th>Predicted category</th><td>{pred}</td></tr>
<tr><th>Confidence score</th><td>{conf_s}</td></tr>
<tr><th>Frozen threshold</th><td>{result.get('frozen_threshold')}</td></tr>
<tr><th>Quality fail</th><td>{html.escape(str(result.get('quality_fail') or 'none'))}</td></tr>
</table>
<p class="note">{html.escape(str(result.get('confidence_note')))}</p>
<h3>Why this recommendation</h3>
<ul>{reasons}</ul>
{texts}
<p>Retrospective catalog label (not used for the decision): <strong>{known}</strong></p>
<h3>Contact frames in order</h3>
<p>{html.escape(caption)}</p>
<div class="frames">{''.join(figs)}</div>
<h3>Class scores (mean frame softmax)</h3>
<table><tr><th>Category</th><th>Score</th></tr>{score_rows}</table>
<h3>Recorded category-test context</h3>
{ctx_html}
<ul>{limits}</ul>
<p>
<a class="dl" href="/download.json?example={key}">Download decision.json</a>
<a class="dl" href="/download.html?example={key}">Download report.html</a>
</p>
<details>
<summary>Evidence and provenance</summary>
<pre>{html.escape(hashes)}</pre>
<pre>{html.escape(json.dumps(result.get('gate_views'), indent=2, default=str))}</pre>
<pre>{html.escape(json.dumps(result.get('unresolved_metadata'), indent=2, default=str))}</pre>
<p>Inference latency seconds (excludes loading): {result.get('inference_latency_seconds')}</p>
<p>Checksums record file identity. They are not proof that the prediction is reliable.</p>
</details>
"""


def serve(address: str = "127.0.0.1", port: int = 8501) -> None:
    paths = paths_from_env()
    httpd = ThreadingHTTPServer((address, port), make_handler(paths))
    print(f"TouchGuard demo: http://{address}:{port}/")
    httpd.serve_forever()
