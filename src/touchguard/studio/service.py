"""Loopback-only service. In-memory history, no uploaded files written to disk."""

import argparse
import base64
import binascii
import html
import json
import re
import threading
import uuid
import webbrowser
from collections import OrderedDict
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import runtime
from .engine import HERE, MAX_BYTES, MAX_FRAMES, MODEL_HASH, SPEC, Invalid, analyze

MAX_BODY = 45 * 1024**2
ASSETS = {
    "/": ("index.html", "text/html"),
    "/studio.js": ("studio.js", "text/javascript"),
    "/studio.css": ("studio.css", "text/css"),
    "/replay": ("replay.html", "text/html"),
}


def registry():
    record = json.loads((HERE / "registry.json").read_text(encoding="utf8"))
    if record["active"] != SPEC["id"] or record["models"][0]["sha256"] != MODEL_HASH:
        raise RuntimeError("Model registry mismatch")
    return runtime.extend(record)


def decode(data):
    if not isinstance(data, dict) or set(data) - {
        "frames",
        "sample",
        "parent",
        "model",
        "fusion",
        "locations",
    }:
        raise Invalid("Expected frames and optional sample and parent.")
    name = data.get("sample", "Untitled contact")
    if (
        not isinstance(name, str)
        or not 1 <= len(name.strip()) <= 80
        or not name.isprintable()
    ):
        raise Invalid("Use a sample name with 1–80 printable characters.")
    items = data.get("frames")
    if not isinstance(items, list) or not 1 <= len(items) <= MAX_FRAMES:
        raise Invalid("Expected 1–48 PNG or JPEG frames in order.")
    if not all(isinstance(s, str) and s for s in items):
        raise Invalid("Frames must be base64 strings.")
    try:
        return name.strip(), [base64.b64decode(s, validate=True) for s in items]
    except (ValueError, binascii.Error) as exc:
        raise Invalid("Invalid base64 image data.") from exc


def document(r):
    e = html.escape
    rows = "".join(
        f"<tr><td>{k.replace('_', ' / ')}</td><td>{v:.2%}</td></tr>"
        for k, v in sorted(r["scores"].items(), key=lambda kv: -kv[1])
    )
    frames = "".join(
        f"<tr><td>{f['index']}</td><td>{f['candidate']}</td><td>{f['score']:.2%}</td>"
        f"<td>{f['issue'] or 'Pass'}</td><td>{f['sha256']}</td></tr>"
        for f in r["frames"]
    )
    return f"""<!doctype html><meta charset=utf-8><title>TouchGuard contact report</title>
<style>body{{font:15px/1.5 system-ui;color:#16343a;max-width:850px;margin:3em auto;padding:0 18px;overflow-wrap:anywhere}}
h1{{border-top:5px solid #0a796e;padding-top:16px}}table{{border-collapse:collapse;width:100%}}
th,td{{padding:6px;text-align:left;border-bottom:1px solid #ddd}}tr{{break-inside:avoid}}
td:last-child{{word-break:break-all;font:12px monospace}}h2{{break-after:avoid}}</style>
<b>TOUCHGUARD / CONTACT REPORT • {r["version"]}</b><h1>{e(r["sample"])}</h1>
{r["time"]} • {r["id"]}<p>Prior contact: {r.get("parent") or "None"}</p>
<h2>{r["action"]} · {r["prediction"] or "Label withheld"}</h2>{r["reason"]}
<p>Highest score {r["score"]:.2%} · threshold {r["threshold"]:.2%} · gap {r["gap"]:.2%}.
{r["failed"]} quality failures in {r["count"]} frames. {r["unique"]} unique files.</p>
<p>{r["note"]} Fusion and planning details follow when available. No robot action is executed.</p>
<pre>{e(json.dumps({k: r[k] for k in ("fusion", "policy", "nearest") if k in r}, indent=2))}</pre>
<h2>Diagnostic scores</h2><table>{rows}</table><h2>Frame record</h2>
<table><thead><tr><th>#</th><th>Candidate</th><th>Score</th><th>Quality</th><th>SHA-256</th></tr></thead>{frames}</table>
<p>Model {r["model"]} • SHA-256 {r["model_sha256"]}</p>"""


class Studio(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port=8765):
        self.history = OrderedDict()
        self.lock = threading.Lock()
        self.used = {}
        self.workers = threading.BoundedSemaphore(1 if runtime.PACK else 2)
        self.models = registry()
        super().__init__(("127.0.0.1", port), Handler)

    def get_request(self):
        client, addr = super().get_request()
        client.settimeout(30)
        return client, addr


class Handler(BaseHTTPRequestHandler):
    server_version = "TouchGuard/2.1"
    sys_version = ""

    def log_message(self, *args):
        pass

    def valid(self):
        host = self.headers.get("Host", "")
        port = self.server.server_port
        return (
            host in (f"127.0.0.1:{port}", f"localhost:{port}")
            and self.headers.get("Origin", "http://" + host) == "http://" + host
            and self.headers.get("Sec-Fetch-Site") not in {"cross-site", "same-site"}
        )

    def send(self, payload, status=200, kind="application/json", download=None):
        if kind == "application/json":
            payload = json.dumps(payload, allow_nan=False)
        if isinstance(payload, str):
            payload = payload.encode()
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        scripts = "'unsafe-inline'" if self.path == "/replay" else "'self'"
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; img-src 'self' blob:; "
            f"script-src {scripts}; style-src 'self' 'unsafe-inline'; connect-src 'self'; "
            "frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        )
        if download:
            self.send_header(
                "Content-Disposition", f'attachment; filename="{download}"'
            )
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if not self.valid():
            return self.send({"error": "Local requests only"}, 403)
        path = self.path
        if path in ASSETS:
            file, mime = ASSETS[path]
            return self.send((HERE / file).read_bytes(), kind=mime)
        if path == "/api/v1/health":
            return self.send(
                dict(
                    status="ready",
                    version=self.server.models["version"],
                    model=self.server.models["active"],
                )
            )
        if path.partition("?")[0] == "/api/v1/plan":
            from urllib.parse import parse_qs, urlsplit

            args = parse_qs(urlsplit(self.path).query)
            if not runtime.PACK:
                return self.send({"error": "Local model pack required"}, 400)
            from ..policy21 import rank

            with self.server.lock:
                rows = [
                    r
                    for r in self.server.history.values()
                    if r.get("policy")
                    and not r["parent"]
                    and r["model"]
                    == args.get("model", [self.server.models["active"]])[0]
                ]
            try:
                return self.send(
                    rank(
                        rows,
                        args.get("method", ["lower"])[0],
                        int(args.get("budget", [3])[0]),
                        float(args.get("fee", [0.05])[0]),
                    )
                )
            except ValueError:
                return self.send({"error": "Invalid planning options"}, 400)
        if path == "/api/v1/models":
            return self.send(self.server.models)
        if path == "/api/v1/examples":
            return self.send(json.loads((HERE / "examples.json").read_text()))
        if path == "/api/v1/contacts":
            with self.server.lock:
                results = list(reversed(self.server.history.values()))
            return self.send(results)
        match = re.fullmatch(r"/api/v1/contacts/([0-9a-f]{32})(/report|/json)?", path)
        if match:
            with self.server.lock:
                r = self.server.history.get(match[1])
            if r:
                if match[2] == "/report":
                    return self.send(
                        document(r), kind="text/html", download=match[1] + ".html"
                    )
                return self.send(r, download=match[1] + ".json" if match[2] else None)
        self.send({"error": "Resource unavailable"}, 404)

    def do_DELETE(self):
        if not self.valid():
            return self.send({"error": "Local requests only"}, 403)
        if self.path != "/api/v1/contacts":
            return self.send({"error": "Resource unavailable"}, 404)
        with self.server.lock:
            self.server.history.clear()
            self.server.used.clear()
        self.send({"cleared": True})

    def do_POST(self):
        if not self.valid():
            return self.send({"error": "Local requests only"}, 403)
        if self.path != "/api/v1/contacts":
            return self.send({"error": "Resource unavailable"}, 404)
        if self.headers.get_content_type() != "application/json":
            return self.send({"error": "Use application/json"}, 415)
        length = self.headers.get("Content-Length", "")
        if (
            not re.fullmatch("[0-9]{1,9}", length)
            or self.headers.get("Transfer-Encoding")
            or len(self.headers.get_all("Content-Length", [])) != 1
        ):
            return self.send({"error": "Content-Length required"}, 411)
        if int(length) > MAX_BODY:
            return self.send({"error": "Request too large"}, 413)
        if not self.server.workers.acquire(blocking=False):
            return self.send({"error": "Busy. Retry shortly."}, 503)
        try:
            try:
                data = json.loads(self.rfile.read(int(length)))
            except (ValueError, RecursionError):
                return self.send({"error": "Invalid JSON"}, 400)
            name, frames = decode(data)
            parent = data.get("parent")
            with self.server.lock:
                if parent is not None and (
                    not isinstance(parent, str) or parent not in self.server.history
                ):
                    return self.send(
                        {"error": "Previous contact expired. Start a new sample."}, 409
                    )
            if sum(map(len, frames)) > MAX_BYTES:
                return self.send({"error": "Image batch exceeds 32 MiB"}, 413)
            name_id = data.get("model", self.server.models["active"])
            mode = data.get("fusion", "separate")
            if mode not in ("separate", "mean", "guarded") or (
                mode != "separate" and not parent
            ):
                raise Invalid("Select a first contact before fusion.")
            if name_id not in [
                m["id"]
                for m in self.server.models["models"]
                if m["id"] != "sparsh-rbf-alpha1"
            ]:
                raise Invalid("Unknown model")
            result = analyze(frames)
            if name_id != SPEC["id"]:
                result = runtime.upgrade(result, frames, name_id)
            if "locations" in data:
                import math

                points = data["locations"]
                if (
                    not isinstance(points, list)
                    or not 2 <= len(points) <= 100
                    or any(
                        not isinstance(point, list)
                        or len(point) != 2
                        or any(
                            type(q) not in (float, int) or not -1e6 <= q <= 1e6
                            for q in point
                        )
                        for point in points
                    )
                ):
                    raise Invalid(
                        "Use [x,y] pairs with the first location followed by alternatives."
                    )
                result["nearest"] = min(
                    points[1:], key=lambda point: math.dist(points[0], point)
                )
            if mode != "separate" and name_id == SPEC["id"]:
                raise Invalid("Use a 2.1 model for fusion.")
            result.update(
                id=uuid.uuid4().hex,
                sample=name,
                time=datetime.now(UTC).isoformat(),
                version=self.server.models["version"],
                parent=parent,
            )
            with self.server.lock:
                if parent and parent not in self.server.history:
                    return self.send({"error": "Previous contact expired."}, 409)
                if mode != "separate":
                    from ..policy21 import combine

                    combine(
                        result,
                        self.server.history[parent],
                        runtime.policy(name_id)[1],
                        mode,
                        self.server.used,
                    )
                self.server.history[result["id"]] = result
                if len(self.server.history) > 50:
                    self.server.history.popitem(last=False)
            self.send(result, 201)
        except Invalid as exc:
            self.send({"error": str(exc)}, 422)
        except (RuntimeError, ImportError, OSError):
            self.send(
                {
                    "error": "Local model unavailable. Verify the pack, device and dependencies."
                },
                503,
            )
        except TimeoutError:
            self.send({"error": "Upload timed out"}, 408)
        finally:
            self.server.workers.release()


def main():
    args = argparse.ArgumentParser(description="Local TouchGuard Studio")
    args.add_argument("--port", type=int, default=8765)
    args.add_argument("--open", action="store_true")
    options = args.parse_args()
    with Studio(options.port) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"TouchGuard Studio  {url}   |   Ctrl+C to stop", flush=True)
        if options.open:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
