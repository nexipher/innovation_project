"""Unit tests for §14.156 independent inference acceleration helpers (CPU only)."""
from __future__ import annotations

import threading
from types import SimpleNamespace

import mllm.inference_runtime as rt
from mllm.inference_runtime import (
    _PendingRequest, SessionExpertProxy, SharedBackend, _text_stats,
    _install_unpadded_attention, _restore_unpadded_attention,
)


class _FakePIM:
    source_name = "pim_expert"
    evidence_name = "pim_local_anomaly"
    counter_explanation = ""

    def __init__(self):
        self._last_map = [1]
        self.last_artifact_layout = {}

    def analyze(self, img):
        self._last_map = [len(img)]
        return {"v": self._last_map}

    def render_artifacts(self, img):
        return {"anomaly_map": self._last_map}

    def delivered_maps(self):
        return {"map": self._last_map}

    def region_summary(self, *args, **kwargs):
        return {"v": self._last_map}


class _FakeTruFor:
    source_name = "trufor_expert"
    evidence_name = "manipulation_anomaly_score"
    counter_explanation = ""

    def __init__(self):
        self._last = {"map": [1]}
        self.last_artifact_layout = {"map": {"a": 1}}

    def analyze(self, img):
        self._last = {"map": [len(img)]}
        return {"v": self._last["map"]}

    def render_artifacts(self, img):
        self.last_artifact_layout = {"map": {"img": list(img)}}
        return {"map": self._last["map"]}

    def delivered_maps(self):
        return {"map": self._last.get("map")}


def test_text_stats_counts_text_and_roles():
    msgs = [
        {"role": "system", "content": "sys"},
        {"role": "user", "content": [{"type": "image"}, {"type": "text", "text": "abc"}]},
        {"role": "assistant", "content": "de"},
        {"role": "user", "content": [{"type": "text", "text": "f"}]},
    ]
    n, nu, na, chars = _text_stats(msgs)
    assert (n, nu, na) == (4, 2, 1)
    assert chars == len("sys") + 3 + 2 + 1


def test_expert_proxy_snapshot_isolates_sessions():
    raw = _FakePIM()
    lock = threading.RLock()
    t1, t2 = [], []
    p1 = SessionExpertProxy(raw, lock, "s1", t1)
    p2 = SessionExpertProxy(raw, lock, "s2", t2)
    assert p1.analyze([1, 2, 3]) == {"v": [3]}
    assert p2.analyze([1, 2, 3, 4, 5]) == {"v": [5]}
    # raw now holds s2's state; s1 proxy must restore its snapshot
    assert p1.region_summary() == {"v": [3]}
    assert p1.delivered_maps() == {"map": [3]}
    assert p1.render_artifacts([9]) == {"anomaly_map": [3]}
    assert p2.region_summary() == {"v": [5]}
    assert len(t1) == 1 and len(t2) == 1


def test_trufor_proxy_snapshot_and_layout():
    raw = _FakeTruFor()
    lock = threading.RLock()
    p = SessionExpertProxy(raw, lock, "s1", [])
    assert p.analyze([1, 2]) == {"v": [2]}
    raw._last = {"map": [99]}
    assert p.delivered_maps() == {"map": [2]}
    assert p.render_artifacts([7]) == {"map": [2]}
    assert p.last_artifact_layout == {"map": {"img": [7]}}
    assert raw._last == {"map": [99]}  # proxy restores raw's prior state


def test_select_batch_respects_memory_and_prefers_short_subset():
    backend = object.__new__(SharedBackend)
    backend.memory_safe = True
    backend.max_batch = 4
    backend._batch_fits = lambda subset: sum(
        r.prepared.input_tokens for r in subset) <= 50
    group = []
    for i, length in enumerate((60, 60, 20, 20)):
        p = SimpleNamespace(input_tokens=length)
        group.append(_PendingRequest(p))
    subset = backend._select_batch(group)
    # shortest two fit exactly (20+20); three shortest fail (20+20+60 > 50)
    assert len(subset) == 2
    assert [r.prepared.input_tokens for r in subset] == [20, 20]


def test_unpadded_attention_matches_masked_reference():
    import torch
    _install_unpadded_attention()
    try:
        assert rt._ORIG_SDPA_ATTENTION is not None
        mod = SimpleNamespace(num_key_value_groups=2)
        torch.manual_seed(0)
        # decode-like: q_len=1, kv_len=5, row0 has two left-pad keys
        q = torch.randn(2, 4, 1, 8)
        k = torch.randn(2, 2, 5, 8)
        v = torch.randn(2, 2, 5, 8)
        mask = torch.ones(2, 1, 1, 5, dtype=torch.bool)
        mask[0, 0, 0, :2] = False
        ref, _ = rt._ORIG_SDPA_ATTENTION(
            mod, q, k, v, mask, dropout=0.0, scaling=None, is_causal=None,
            position_bias=None)
        from mllm.inference_runtime import _unpadded_sdpa_attention_forward
        got, _ = _unpadded_sdpa_attention_forward(
            mod, q, k, v, mask, dropout=0.0, scaling=None, is_causal=None,
            position_bias=None)
        assert torch.allclose(got, ref, atol=1e-5, rtol=1e-5)
    finally:
        _restore_unpadded_attention()
