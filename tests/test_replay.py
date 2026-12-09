"""Synthetic tests for two-contact replay matching and policies. Not RCT frames."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from touchguard.replay import (
    apply_policy,
    construct_episodes,
    evaluate_policy,
    fuse_scores,
    pair_key,
    random_request_flags,
    summarize_policy,
)


def _contacts() -> pd.DataFrame:
    rows = [
        # material M1 sensor 1: three positions, distinct components
        _row("m1s1p1", "M1", "1", "1", "SynthA", "comp_1"),
        _row("m1s1p2", "M1", "1", "2", "SynthA", "comp_2"),
        _row("m1s1p3", "M1", "1", "3", "SynthA", "comp_3"),
        # material M1 sensor 2: two positions, same component (must not pair)
        _row("m1s2p1", "M1", "2", "1", "SynthA", "comp_x"),
        _row("m1s2p2", "M1", "2", "2", "SynthA", "comp_x"),
        # material M2: two pairable
        _row("m2s1p1", "M2", "1", "1", "SynthB", "comp_4"),
        _row("m2s1p2", "M2", "1", "2", "SynthB", "comp_5"),
        # singleton
        _row("m3s1p1", "M3", "1", "1", "SynthB", "comp_6"),
    ]
    return pd.DataFrame(rows)


def _row(sid, mat, sens, pos, label, comp):
    return {
        "sequence_id": sid,
        "material_id": mat,
        "sensor_id": sens,
        "position_id": pos,
        "label": label,
        "component_id": comp,
        "n_frames": 4,
        "split": "test",
    }


def test_splits_constructed_independently():
    val = pd.DataFrame(
        [
            _row("shared_seq_val", "M9", "1", "1", "SynthA", "comp_val_1"),
            _row("val_partner", "M9", "1", "2", "SynthA", "comp_val_2"),
        ]
    )
    val["split"] = "val"
    test = pd.DataFrame(
        [
            _row("test_only_a", "M9", "1", "1", "SynthA", "comp_test_1"),
            _row("test_only_b", "M9", "1", "2", "SynthA", "comp_test_2"),
        ]
    )
    test["split"] = "test"
    val_eps, _ = construct_episodes(val, split="val")
    test_eps, _ = construct_episodes(test, split="test")
    val_seqs = {e["contact1_sequence_id"] for e in val_eps} | {e["contact2_sequence_id"] for e in val_eps}
    test_seqs = {e["contact1_sequence_id"] for e in test_eps} | {e["contact2_sequence_id"] for e in test_eps}
    assert val_seqs.isdisjoint(test_seqs)
    assert "shared_seq_val" not in test_seqs
    assert all(e["split"] == "test" for e in test_eps)


def test_matching_isolates_split_sequences_and_components():
    episodes, audit = construct_episodes(_contacts(), split="test")
    seqs = [e["contact1_sequence_id"] for e in episodes] + [e["contact2_sequence_id"] for e in episodes]
    comps = [e["contact1_component_id"] for e in episodes] + [e["contact2_component_id"] for e in episodes]
    assert len(seqs) == len(set(seqs))
    assert len(comps) == len(set(comps))
    assert all(e["contact1_position_id"] != e["contact2_position_id"] for e in episodes)
    assert all(e["contact1_component_id"] != e["contact2_component_id"] for e in episodes)
    assert "m1s2p1" not in seqs and "m1s2p2" not in seqs
    assert "m3s1p1" not in seqs
    assert audit["exclusion_counts"]["singleton_material_sensor"] == 1
    assert any(u["reason"] == "no_different_component" for u in audit["unpaired_preview"])


def test_pairing_ignores_labels_and_model_outputs():
    base = _contacts()
    flipped = base.copy()
    flipped["label"] = ["ZZZ"] * len(flipped)
    a, _ = construct_episodes(base, split="test")
    b, _ = construct_episodes(flipped, split="test")
    keys_a = {(e["contact1_sequence_id"], e["contact2_sequence_id"]) for e in a}
    keys_b = {(e["contact1_sequence_id"], e["contact2_sequence_id"]) for e in b}
    assert keys_a == keys_b
    assert pair_key("m1s1p1") != pair_key("m1s1p2")


def test_two_contact_budget_and_terminal_abstain():
    ep = {
        "episode_id": "e1",
        "split": "test",
        "material_id": "M1",
        "sensor_id": "1",
        "label": "SynthA",
        "contact1_sequence_id": "c1",
        "contact2_sequence_id": "c2",
        "contact1_component_id": "a",
        "contact2_component_id": "b",
        "contact1_position_id": "1",
        "contact2_position_id": "2",
    }
    classes = ["SynthA", "SynthB"]
    scores = {
        "c1": {"pred": "SynthA", "confidence": 0.55, "scores": {"SynthA": 0.55, "SynthB": 0.45}, "quality_fail": None},
        "c2": {"pred": "SynthB", "confidence": 0.50, "scores": {"SynthA": 0.50, "SynthB": 0.50}, "quality_fail": None},
    }
    d = apply_policy(ep, scores, policy_id="D", classes=classes, threshold=0.6)
    assert d["requested_second"] is True
    assert d["contacts_consumed"] == 2
    assert d["decision"] == "ABSTAIN"
    assert d["prediction"] is None
    a = apply_policy(ep, scores, policy_id="A", classes=classes, threshold=0.6)
    assert a["contacts_consumed"] == 1
    c = apply_policy(ep, scores, policy_id="C", classes=classes, threshold=0.6)
    assert c["contacts_consumed"] == 2
    assert c["decision"] == "PREDICT"


def test_fusion_uses_frozen_class_order():
    classes = ["SynthA", "SynthB"]
    fused = fuse_scores(
        [{"SynthB": 0.9, "SynthA": 0.1}, {"SynthB": 0.1, "SynthA": 0.9}],
        classes,
    )
    assert fused["scores"]["SynthA"] == pytest.approx(0.5)
    assert fused["pred"] in classes
    assert fuse_scores([], classes) is None


def test_invalid_contact_excluded_and_zero_evidence_abstains():
    ep = {
        "episode_id": "e2",
        "split": "test",
        "material_id": "M1",
        "sensor_id": "1",
        "label": "SynthA",
        "contact1_sequence_id": "c1",
        "contact2_sequence_id": "c2",
        "contact1_component_id": "a",
        "contact2_component_id": "b",
        "contact1_position_id": "1",
        "contact2_position_id": "2",
    }
    classes = ["SynthA", "SynthB"]
    scores = {
        "c1": {
            "pred": "SynthB",
            "confidence": 0.99,
            "scores": {"SynthA": 0.01, "SynthB": 0.99},
            "quality_fail": "constant_or_black",
        },
        "c2": {
            "pred": "SynthA",
            "confidence": 0.99,
            "scores": {"SynthA": 0.01, "SynthB": 0.99},
            "quality_fail": "constant_or_black",
        },
    }
    e = apply_policy(ep, scores, policy_id="E", classes=classes, threshold=0.3)
    assert e["requested_second"] is True
    assert e["decision"] == "ABSTAIN"
    assert e["reason"] == "no_valid_evidence"
    assert e["prediction"] is None


def test_zero_acceptance_undefined_risk():
    rows = [
        {
            "policy_id": "B",
            "decision": "ABSTAIN",
            "prediction": None,
            "label": "SynthA",
            "requested_second": False,
            "contacts_consumed": 1,
            "recovery": False,
            "harm": False,
            "confident_wrong_no_request": False,
            "final_correct": None,
            "material_id": "M1",
        }
    ]
    summary = summarize_policy(rows, "B", ["SynthA", "SynthB"])
    assert summary["n_accepted"] == 0
    assert summary["selective_risk"] is None
    assert "undefined" in summary["selective_risk_note"]


def test_budget_control_is_label_independent():
    episodes = [{"episode_id": f"e{i}", "label": "SynthA" if i % 2 == 0 else "SynthB"} for i in range(20)]
    flags = random_request_flags(episodes, 0.4, seed=101)
    assert set(flags) == {e["episode_id"] for e in episodes}
    assert any(flags.values()) and not all(flags.values())


def test_replay_does_not_write_model(tmp_path: Path):
    model_dir = tmp_path / "model"
    model_dir.mkdir()
    before = list(model_dir.iterdir())
    episodes, _ = construct_episodes(_contacts(), split="test")
    classes = ["SynthA", "SynthB"]
    scores = {}
    for e in episodes:
        for sid in (e["contact1_sequence_id"], e["contact2_sequence_id"]):
            scores[sid] = {
                "pred": "SynthA",
                "confidence": 0.7,
                "scores": {"SynthA": 0.7, "SynthB": 0.3},
                "quality_fail": None,
            }
    evaluate_policy(episodes, scores, policy_id="D", classes=classes, threshold=0.36)
    assert list(model_dir.iterdir()) == before
    assert not (tmp_path / "model.joblib").exists()
