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
<p><a href="/">One-contact inspector</a> · <a href="/replay">Two-contact offline replay</a> · <a href="/budgeted">Experimental request trigger</a></p>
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
            if parsed.path == "/budgeted":
                self._send(200, _budgeted_page(paths))
                return
            if parsed.path == "/replay":
                self._send(200, self._replay(parse_qs(parsed.query)))
                return
            if parsed.path == "/replay/plot":
                self._replay_plot(parse_qs(parsed.query))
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

        def _replay(self, query: dict[str, list[str]]) -> bytes:
            return _replay_page(paths, query)

        def _replay_plot(self, query: dict[str, list[str]]) -> None:
            name = Path((query.get("name") or [""])[0]).name
            allowed = {"cost_vs_risk.png", "wrong_accepted_per_episode.png"}
            if name not in allowed:
                self._send(404, b"not found", "text/plain")
                return
            path = (paths["replay_dir"] / name).resolve()
            try:
                path.relative_to(paths["replay_dir"].resolve())
            except ValueError:
                self._send(404, b"not found", "text/plain")
                return
            if not path.is_file():
                self._send(404, b"not found", "text/plain")
                return
            self._send(200, path.read_bytes(), "image/png")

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


def _replay_page(paths: dict[str, Path], query: dict[str, list[str]]) -> bytes:
    summary_path = paths["replay_summary"]
    illus_path = paths["replay_illustrations"]
    if not summary_path.is_file():
        return _page(
            "<p>Two-contact replay results are not present. Run "
            "<code>python -m touchguard run-replay</code> first.</p>"
        )
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    illustrations = json.loads(illus_path.read_text(encoding="utf-8")) if illus_path.is_file() else {}
    test = summary.get("policies_test") or {}
    rows = []
    for pid in ("A", "B", "C", "D", "E"):
        m = test.get(pid) or {}
        rows.append(
            "<tr>"
            f"<td>{pid}</td><td>{m.get('n_episodes')}</td><td>{m.get('n_accepted')}</td>"
            f"<td>{_num(m.get('coverage'))}</td><td>{_num(m.get('selective_risk'))}</td>"
            f"<td>{_num(m.get('wrong_accepted_over_episodes'))}</td>"
            f"<td>{_num(m.get('mean_contacts'), 3)}</td>"
            f"<td>{_num(m.get('fraction_request_second'))}</td>"
            "</tr>"
        )
    fd = ((summary.get("budget_controls_test") or {}).get("F_D") or {})
    if fd:
        rows.append(
            "<tr>"
            "<td>F_D mean</td>"
            f"<td>{summary.get('n_test_episodes')}</td><td>—</td>"
            f"<td>{_num((fd.get('coverage') or {}).get('mean'))}</td>"
            f"<td>{_num((fd.get('selective_risk') or {}).get('mean'))}</td>"
            f"<td>{_num((fd.get('wrong_accepted_over_episodes') or {}).get('mean'))}</td>"
            f"<td>{_num((fd.get('mean_contacts') or {}).get('mean'), 3)}</td>"
            f"<td>{_num((fd.get('achieved_request_rate') or {}).get('mean'))}</td>"
            "</tr>"
        )
    benefit = summary.get("comparison", {}).get("demonstrated_adaptive_benefit")
    improve_note = illustrations.get("improvement_note") or (
        "An improvement example exists." if illustrations.get("improvement_exists") else "No improvement example exists."
    )
    keys = [
        ("confident_wrong", "Confidently wrong first contact (accepted, no request)"),
        ("harm_or_unresolved", "Unresolved or harmful second contact"),
        ("improvement", "Improvement (first wrong → final correct)"),
    ]
    selected = (query.get("example") or ["confident_wrong"])[0]
    if selected not in {k for k, _ in keys} or not illustrations.get(selected):
        selected = "confident_wrong" if illustrations.get("confident_wrong") else "harm_or_unresolved"
    options = []
    for key, label in keys:
        if not illustrations.get(key):
            options.append(f"<option value='{key}' disabled>{html.escape(label)} (none)</option>")
            continue
        sel = " selected" if key == selected else ""
        options.append(f"<option value='{key}'{sel}>{html.escape(label)}</option>")
    item = illustrations.get(selected) or {}
    body = f"""
<h2>Two-contact offline replay</h2>
<p class="warn">Exploratory reuse of the previously inspected test split. Replay of recorded RCT contacts.
This is not robot control. Adaptive benefit on this cohort: <strong>{"yes" if benefit else "no"}</strong>.</p>
<p>{html.escape(improve_note)}</p>
<table>
<tr><th>Policy</th><th>N</th><th>Accepted</th><th>Coverage</th><th>Selective risk</th><th>Wrong acc/N</th><th>Mean contacts</th><th>Request 2</th></tr>
{''.join(rows)}
</table>
<p>Original full-test ungated accuracy remains { _num((summary.get("original_full_test_context") or {}).get("ungated_accuracy")) }
on 362 sequences and is a separate baseline. Eligible paired cohort N={summary.get("n_test_episodes")}.
F_D is a label-independent random extra-contact schedule matched to D’s validation request rate
(target p={_num(fd.get("target_request_rate_from_val") if fd else None)}; achieved test rate is not forced equal).</p>
<p><img src="/replay/plot?name=cost_vs_risk.png" alt="Cost versus selective risk" style="max-width:100%"></p>
<form method="get" action="/replay">
<label>Selected illustrations after evaluation. They do not represent overall effectiveness.</label><br>
<select name="example" onchange="this.form.submit()">{''.join(options)}</select>
<button type="submit">Show</button>
</form>
{_replay_item_html(paths, item)}
<details>
<summary>Artifact / protocol provenance</summary>
<pre>{html.escape(json.dumps(summary.get("provenance"), indent=2, default=str))}</pre>
<p>Protocol: {html.escape(str(summary.get("protocol")))}. Threshold τ={html.escape(str(summary.get("threshold")))}.</p>
</details>
"""
    return _page(body)


def _num(value, digits=4) -> str:
    if value is None:
        return "undefined"
    try:
        return f"{float(value):.{digits}f}"
    except (TypeError, ValueError):
        return str(value)


def _replay_item_html(paths: dict[str, Path], item: dict) -> str:
    if not item:
        return "<p>No illustration is available for this slot.</p>"
    d = item.get("policy_D") or {}
    c = item.get("policy_C") or {}
    label = html.escape(str(item.get("label") or "NOT PROVIDED"))
    sid1 = item.get("contact1_sequence_id") or ""
    sid2 = item.get("contact2_sequence_id") or ""
    requested = bool(d.get("requested_second"))
    final = html.escape(str(d.get("decision") or "ABSTAIN"))
    figs1 = _seq_figs(paths, sid1, "contact1")
    figs2 = _seq_figs(paths, sid2, "contact2")
    second_note = (
        "Additional contact requested."
        if requested
        else "Additional contact not requested. Second contact is shown only as unused recorded evidence."
    )
    return f"""
<h3>{html.escape(str(item.get("title") or "Illustration"))}</h3>
<p class="note">{html.escape(str(item.get("note") or ""))}</p>
<table>
<tr><th>First contact</th><td>{html.escape(sid1)} → {html.escape(str(d.get("contact1_pred")))} (conf {_num(d.get("contact1_confidence"), 4)})</td></tr>
<tr><th>Request second?</th><td>{"yes" if requested else "no"}</td></tr>
<tr><th>Second contact</th><td>{html.escape(sid2)} → {html.escape(str(d.get("contact2_pred")))} (conf {_num(d.get("contact2_confidence"), 4)})</td></tr>
<tr><th>Policy D terminal</th><td>{final} / pred {html.escape(str(d.get("prediction") or "none"))} / contacts {d.get("contacts_consumed")}</td></tr>
<tr><th>Always-two C on same episode</th><td>{html.escape(str(c.get("decision") or "NOT PROVIDED"))} / pred {html.escape(str(c.get("prediction") or "none"))}</td></tr>
<tr><th>Retrospective catalog label</th><td><strong>{label}</strong> (not used for the decision)</td></tr>
</table>
<p>{html.escape(second_note)}</p>
<h4>First recorded contact</h4>
<p>RCT data (CC BY 4.0).</p>
<div class="frames">{figs1}</div>
<h4>Second recorded contact</h4>
<p>RCT data (CC BY 4.0). Unused if not requested.</p>
<div class="frames">{figs2}</div>
"""


def _seq_figs(paths: dict[str, Path], sequence_id: str, which: str) -> str:
    if not sequence_id:
        return ""
    try:
        seq_dir = resolve_example_dir(sequence_id, paths["data_root"])
    except (PathEscapeError, FileNotFoundError):
        return "<p>Frames not available under the configured data root.</p>"
    files = sorted(p.name for p in seq_dir.iterdir() if p.suffix.lower() in MIME)
    parts = []
    for name in files[:6]:
        safe = html.escape(name)
        sid = html.escape(sequence_id)
        parts.append(
            f"<figure><img src='/frame?example={sid}&name={safe}' alt='{safe}'><figcaption>{safe}</figcaption></figure>"
        )
    return "".join(parts)


def serve(address: str = "127.0.0.1", port: int = 8501) -> None:
    paths = paths_from_env()
    httpd = ThreadingHTTPServer((address, port), make_handler(paths))
    print(f"TouchGuard demo: http://{address}:{port}/")
    httpd.serve_forever()


def _budgeted_page(paths):
    source = paths["repo_root"] / "reports/replay_budgeted/summary.json"
    if not source.exists():
        return _page("<p>Budgeted trigger experiment NOT RUN.</p>")
    data = json.loads(source.read_text(encoding="utf-8"))
    body = "<h2>Validation-selected request trigger</h2><p class='warn'>Exploratory offline replay. The historical test was already inspected. No physical reacquisition.</p>"
    body += "<p><a href='/replay'>Original negative replay result</a>: zero adaptive recoveries at the original trigger; this result remains visible separately.</p>"
    body += "<h3>Validation candidates</h3><table><tr><th>Target</th><th>Trigger</th><th>Coverage</th><th>Wrong accepted/N</th><th>Contacts</th></tr>"
    for c in data['validation']:
        m=c['metrics']
        body += f"<tr><td>{c['target']}</td><td>{c['request_threshold']:.6f}</td><td>{m['coverage']:.4f}</td><td>{m['wrong_accepted_over_episodes']:.4f}</td><td>{m['mean_contacts']:.4f}</td></tr>"
    body += '</table><p>Selection: '+html.escape(data['selection'])+'</p>'
    if data['selection']=='NO_CANDIDATE':
        body += '<p>New test comparison and random controls: NOT RUN. No candidate met coverage ≥90% and mean contacts ≤1.50. Final acceptance threshold remains 0.360006186645478. No selected trigger or demonstrated improvement.</p>'
    if data.get('test'):
        body += '<h3>Same test cohort; measured outcomes</h3><table><tr><th>Policy</th><th>Accepted/N</th><th>Coverage</th><th>Risk</th><th>Wrong accepted/N</th><th>Contacts</th></tr>'
        for name,r in data['test'].items():
            m=r['selective']
            body += f"<tr><td>{name}</td><td>{m['n_accepted']}/{m['n_episodes']}</td><td>{m['coverage']:.4f}</td><td>{_num(m['selective_risk'])}</td><td>{m['wrong_accepted_over_episodes']:.4f}</td><td>{m['mean_contacts']:.4f}</td></tr>"
        body += '</table><p>Routing score is uncalibrated; final confidence threshold remains 0.360006186645478. Additional contacts and coverage must be considered alongside errors.</p>'
        body += '<p>Dominating measured reference policies: '+html.escape(str(data.get('dominators')))+'. No general superiority claim.</p>'
    body += '<details><summary>Protocol and evidence</summary><pre>'+html.escape(json.dumps({k:v for k,v in data.items() if k not in ('random_controls','test')},indent=2))+'</pre></details>'
    return _page(body)
