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


def _dynamic_backend(max_batch=4, fits_fn=None):
    backend = object.__new__(SharedBackend)
    backend.memory_safe = True
    backend.max_batch = max_batch
    backend.memory_profile = "dynamic48"
    backend.length_similarity_ratio = 2.0
    backend._kv_bytes_per_token = 1000
    backend._prefill_act_bytes_per_batch_token = 10
    backend._vision_base_bytes = 0
    backend._vision_pixel_factor = 2
    backend._vision_per_image_bytes = 5
    backend._decode_act_base_bytes = 7
    backend._decode_act_per_row_bytes = 3
    backend._fixed_overhead_bytes = 11
    backend._stats_lock = threading.Lock()
    backend._stats = {"selection_rejections": {}, "selection_decisions": 0}
    backend._last_fit_detail = {}
    if fits_fn is not None:
        backend._batch_fits = fits_fn
    return backend


def _pending_req(sid, length, limit=10):
    p = SimpleNamespace(input_tokens=length,
                        meta={"session_id": sid, "max_new_tokens": limit},
                        images_count=1, image_tokens=0, pixel_bytes=0)
    return _PendingRequest(p)


def test_dynamic48_prefers_similar_lengths_and_records_rejections():
    backend = _dynamic_backend()

    def fit(subset):
        ok = len(subset) <= 2
        backend._last_fit_detail = {"fits": ok, "reason": None if ok else "memory_limit"}
        return ok

    backend._batch_fits = fit
    group = [_pending_req("a", 100), _pending_req("b", 105),
             _pending_req("c", 300), _pending_req("d", 305)]
    subset, info = backend._select_batch_ex(group)
    assert [r.prepared.meta["session_id"] for r in subset] == ["a", "b"]
    assert info["chosen_batch_size"] == 2
    assert {d["session_id"]: d["reason"] for d in info["deferred"]} == {
        "c": "length_spread", "d": "length_spread"}
    backend._record_selection_decision(info)
    assert backend._stats["selection_rejections"]["length_spread"] == 2


def test_dynamic48_memory_estimator_includes_padding_and_components():
    backend = _dynamic_backend()
    subset = [_pending_req("a", 100), _pending_req("b", 50)]
    est = backend._estimate_batch_memory(subset)
    assert est["batch_size"] == 2
    assert est["padding_tokens"] == 50
    assert est["kv_tokens_including_padding"] == 2 * (100 + 10)
    assert est["kv_cache_gb"] == round(220000 / 1e9, 3)
    assert est["kv_padding_gb"] == round(50000 / 1e9, 3)
    assert est["prefill_activation_gb"] == round(2000 / 1e9, 3)
    assert est["padding_activation_gb"] == round(500 / 1e9, 3)
    assert est["vision_encoder_gb"] == round(10 / 1e9, 3)
    assert est["decode_activation_gb"] == round(13 / 1e9, 3)
    assert est["incremental_bytes"] == 220000 + 2000 + 10 + 13 + 11


def test_preprocess_cache_combines_singleton_outputs_exactly():
    import torch

    class Img:
        def __init__(self, tag):
            self.tag = tag

    class Proc:
        def _process_images(self, images, **kwargs):
            vals = torch.tensor([[float(getattr(im, "tag", 0))] for im in images])
            grid = torch.tensor([[1, 1, len(images)]])
            return {"pixel_values": vals, "image_grid_thw": grid}, [
                f"<image_{getattr(im, 'tag', 0)}>" for im in images]

    backend = object.__new__(SharedBackend)
    backend.processor = Proc()
    backend._orig_process_images = None
    backend._image_key_by_id = {}
    backend._stats_lock = threading.Lock()
    backend._stats = {"preprocess_cache_hits": 0, "preprocess_cache_misses": 0}
    im1, im2 = Img(1), Img(2)
    backend._image_key_by_id[id(im1)] = ("a.jpg", 1, 10)
    backend._image_key_by_id[id(im2)] = ("b.jpg", 2, 20)
    backend._install_preprocess_cache()
    out1, repl1 = backend.processor._process_images([im1, im2], foo=1)
    assert out1["pixel_values"].tolist() == [[1.0], [2.0]]
    assert out1["image_grid_thw"].tolist() == [[1, 1, 1], [1, 1, 1]]
    assert repl1 == ["<image_1>", "<image_2>"]
    out2, repl2 = backend.processor._process_images([im1, im2], foo=1)
    assert torch.equal(out1["pixel_values"], out2["pixel_values"])
    assert repl2 == repl1
    assert backend._stats["preprocess_cache_misses"] == 1
    assert backend._stats["preprocess_cache_hits"] == 1
