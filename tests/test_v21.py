import numpy as np
import pytest

from touchguard.policy21 import combine, rank
from touchguard.studio.engine import CLASSES, Invalid
from touchguard.vision21 import describe


def row(key, top, p=0.8):
    scores = {k: (1 - p) / 6 for k in CLASSES}
    scores[top] = p
    return dict(
        id=key,
        model="test",
        failed=0,
        candidate=top,
        scores=scores,
        threshold=0.4,
        frames=[dict(sha256=key)],
        sample="A",
        gap=0.1,
        policy=dict(value=0.15, lower=0.01, calibrated=0.1, cutoff=0.08),
    )


def test_guard_and_veto():
    a = row("a", "Metal", 0.45)
    b = row("b", "Plastic_Rubber", 0.99)
    used = {}
    combine(b, a, lambda x: [-0.1], "guarded", used)
    assert (
        b["fusion"]["decision"] == "veto" and b["fusion"]["answer"] is None and not used
    )
    combine(b, a, lambda x: [0.1], "guarded", used)
    assert b["fusion"]["answer"] == "Plastic_Rubber" and used == {"Metal": 1}
    combine(b, a, lambda x: [0.1], "guarded", used)
    assert b["fusion"]["reason"] in ("below threshold", "limit") and used == {
        "Metal": 1
    }
    combine(b, a, lambda x: [-0.1], "mean", used)
    assert b["fusion"]["answer"] == "Plastic_Rubber"


@pytest.mark.parametrize(
    "field,val",
    [
        ("sample", "B"),
        ("model", "other"),
        ("failed", 1),
        ("frames", [dict(sha256="a")]),
    ],
)
def test_mismatches(field, val):
    a = row("a", "Metal")
    b = row("b", "Metal")
    b[field] = val
    with pytest.raises(Invalid):
        combine(b, a, None, "mean", {})


def test_rank_and_budget():
    a, b = row("a", "Metal"), row("b", "Crafts")
    b["policy"]["value"] = 0.25
    assert [r["request"] for r in rank([a, b], "lower", 2, 0.05)] == [False, False]
    assert [r["anchor"] for r in rank([a, b], "rank", 1, 0.05) if r["request"]] == ["b"]
    with pytest.raises(ValueError):
        rank([a, b], "rank", -1, 0.05)


def test_descriptors():
    x = np.zeros((4, 224, 224, 3), dtype=np.uint8)
    f = describe(x)
    assert all(np.isfinite(v).all() for v in f.values())
    assert not f["delta"].any()


def test_cpu_bundle_rejects_unrecognized_manifest(tmp_path, monkeypatch):
    from touchguard.studio import runtime

    monkeypatch.setattr(runtime, "PACK", tmp_path)
    monkeypatch.setattr(runtime, "ONNX", True)
    (tmp_path / "pack.json").write_text('{"bundle":"unknown"}')
    with pytest.raises(RuntimeError, match="Unexpected Studio"):
        runtime.manifest.__wrapped__()


def test_release_registry_and_tag():
    from touchguard import __version__
    from touchguard.studio.service import registry

    assert registry()["version"] == __version__
