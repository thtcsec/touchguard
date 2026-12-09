from __future__ import annotations

import threading
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from touchguard.demo_catalog import paths_from_env
from touchguard.demo_server import make_handler

REPO = Path(__file__).resolve().parents[1]
MODEL = REPO / "reports" / "category" / "model" / "model.joblib"

pytestmark = pytest.mark.skipif(not MODEL.is_file(), reason="category model.joblib is not present")


@pytest.fixture(scope="module")
def demo_http():
    paths = paths_from_env(REPO)
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(paths))
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    host, port = httpd.server_address[:2]
    yield host, port
    httpd.shutdown()
    httpd.server_close()


def _get(host: str, port: int, path: str):
    conn = HTTPConnection(host, port, timeout=60)
    conn.request("GET", path)
    resp = conn.getresponse()
    body = resp.read()
    conn.close()
    return resp.status, body


def test_index_shows_recommendation_and_not_certified(demo_http):
    host, port = demo_http
    status, body = _get(host, port, "/?example=clean_accepted")
    text = body.decode("utf-8", errors="replace")
    assert status == 200
    assert "Recommendation:" in text
    assert "PREDICT" in text
    assert "CERTIFIED" not in text
    assert "SAFE" not in text
    assert "not a calibrated probability" in text.lower() or "not a calibrated" in text


def test_frame_path_cannot_escape(demo_http):
    host, port = demo_http
    status, body = _get(host, port, "/frame?example=clean_accepted&name=..%2F..%2Fsecret.png")
    assert status == 404
    status2, _ = _get(host, port, "/frame?example=clean_accepted&name=..\\..\\secret.png")
    assert status2 == 404


def test_replay_page_shows_aggregates_and_no_improvement(demo_http):
    host, port = demo_http
    status, body = _get(host, port, "/replay")
    text = body.decode("utf-8", errors="replace")
    assert status == 200
    assert "Two-contact offline replay" in text
    assert "Adaptive benefit on this cohort" in text
    assert "No improvement example exists" in text or "no first-wrong" in text.lower()
    assert "CERTIFIED" not in text
    assert "SAFE" not in text
    assert "robot control" in text.lower()
