"""Studio release acceptance. Requires no RCT pixels, PyTorch or pickle weights."""
import base64
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from http.client import HTTPConnection
from io import BytesIO
import json
import threading

import numpy as np
from PIL import Image
import pytest

from touchguard.features import extract_vector
from touchguard.studio import engine
from touchguard.studio.service import Studio, MAX_BODY, registry


def image(seed=1, size=48, fmt="PNG"):
    stream = BytesIO()
    pixels = (np.random.default_rng(seed).integers(0, 256, (size,size,3),dtype=np.uint8)
              if seed else np.zeros((size,size,3),dtype=np.uint8))
    Image.fromarray(pixels).save(stream, format=fmt)
    return stream.getvalue()


def encoded(seed=1):
    return base64.b64encode(image(seed)).decode()


@pytest.fixture
def api():
    with Studio(0) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        def query(method="GET", path="contacts", payload=None, headers=None):
            conn = HTTPConnection("127.0.0.1",server.server_port, timeout=8)
            try:
                body = json.dumps(payload) if payload is not None else None
                conn.request(method,"/api/v1/"+path, body, {"Content-Type":"application/json", **(headers or {})})
                response = conn.getresponse()
                raw = response.read()
                return response.status, json.loads(raw) if response.headers.get_content_type()=="application/json" else raw
            finally:
                conn.close()

        try:
            yield query
        finally:
            server.shutdown()
            thread.join()


def test_registry():
    assert registry()["models"][0]["sha256"] == sha256((engine.HERE/"category.json").read_bytes()).hexdigest()
    assert len(engine.CLASSES)==7


@pytest.mark.parametrize("fmt",["JPEG","PNG"])
def test_portable_features(tmp_path, fmt):
    path = tmp_path/"input"
    raw = image(fmt=fmt)
    path.write_bytes(raw)
    vec = extract_vector(path,24)
    z = ((vec-engine.MEAN)/engine.SCALE) @ engine.W.T + engine.B
    prob = np.exp(z-z.max())
    r = engine.analyze([raw])
    np.testing.assert_allclose(list(r["scores"].values()),prob/prob.sum(),atol=1e-5)
    assert r["count"]==1 and r["frames"][0]["sha256"]==sha256(raw).hexdigest()


def test_batch_and_gates(monkeypatch):
    a,b = image(),image(2)
    r = engine.analyze([a,b,a])
    assert r["unique"]==2
    np.testing.assert_allclose(list(r["scores"].values()), (2*engine.frame(a)[1]+engine.frame(b)[1])/3, atol=1e-6)
    monkeypatch.setitem(engine.SPEC, "threshold", 1.01)
    result = engine.analyze([a,b])
    assert result["action"]=="ABSTAIN" and result["prediction"] is None
    result = engine.analyze([a,image(0)])
    assert result["action"]=="REACQUIRE" and result["failed"]==1 and result["prediction"] is None


@pytest.mark.parametrize("frames",[[], [b"garbage"], [image(size=12)], [image(),image(size=64)],
                                   [image(fmt="GIF")], [image()]*49])
def test_invalid(frames):
    with pytest.raises(engine.Invalid):
        engine.analyze(frames)


def test_session(api):
    assert api(path="health")[0]==200
    assert api(path="models")[1]==registry()
    assert len(api(path="examples")[1])==3
    status,r = api("POST",payload={"frames":[encoded(0)],"sample":"<img src=x>"})
    assert status==201 and r["action"]=="REACQUIRE"
    route = "contacts/"+r["id"]
    assert api(path=route)[1]==r==api(path=route+"/json")[1]
    doc = api(path=route+"/report")[1]
    assert b"<img src=x>" not in doc and b"&lt;img src=x&gt;" in doc
    again = api("POST",payload={"frames":[encoded()],"parent":r["id"]})[1]
    assert again["parent"]==r["id"] and api()[1]==[again,r]
    assert api("DELETE")[0]==200 and not api()[1] and api(path=route)[0]==404
    assert api("POST",payload={"frames":[encoded()],"parent":r["id"]})[0]==409


def test_bad_requests(api):
    for payload in [[],{},{"frames":"bad"},{"frames":["!"]},{"frames":[encoded()],"path":"a"}]:
        assert api("POST",payload=payload)[0]==422
    assert api("POST",payload={},headers={"Content-Type":"text/plain"})[0]==415
    assert api("POST",headers={"Content-Length":str(MAX_BODY+1)})[0]==413
    assert api(headers={"Origin":"https://example.org"})[0]==403
    assert api(headers={"Host":"example.org"})[0]==403
    assert not api()[1]


def test_retention(api):
    for i in range(51):
        status,r = api("POST",payload={"frames":[encoded()],"sample":str(i)})
        assert status==201
    results=api()[1]
    assert len(results)==50 and results[0]["sample"]=="50" and results[-1]["sample"]=="1"
