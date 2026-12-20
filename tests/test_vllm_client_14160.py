"""CPU tests for §14.160 vLLM HTTP client message conversion and SSE parsing."""
from __future__ import annotations

import json
import threading

import torch
from PIL import Image

from mllm.vllm_client import VLLMHttpQwen3VLClient


class _FakeTokenizer:
    chat_template = ""

    def convert_tokens_to_ids(self, token):
        assert token == "<|image_pad|>"
        return 151655

    def encode(self, text, add_special_tokens=False):
        return [1] * max(1, len(text) // 4)


class _FakeProcessor:
    chat_template = ""

    def __init__(self):
        self.tokenizer = _FakeTokenizer()

    def apply_chat_template(self, messages, tokenize=False,
                            add_generation_prompt=True, **kwargs):
        return "<|system|>prompt"

    def __call__(self, text, images=None, return_tensors="pt"):
        return {
            "input_ids": torch.tensor([[1, 2, 151655, 151655, 3]], dtype=torch.long),
            "attention_mask": torch.ones((1, 5), dtype=torch.long),
            "mm_token_type_ids": torch.tensor([[0, 0, 1, 1, 0]], dtype=torch.long),
            "pixel_values": torch.zeros((4, 2), dtype=torch.float32),
            "image_grid_thw": torch.tensor([[1, 2, 4]], dtype=torch.long),
        }


class _FakeResp:
    def __init__(self, lines, status_code=200, text=""):
        self._lines = lines
        self.status_code = status_code
        self.text = text

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def raise_for_status(self):
        return None

    def iter_lines(self, decode_unicode=False):
        for line in self._lines:
            yield line.encode("utf-8")


def test_openai_message_conversion_and_image_cache():
    proc = _FakeProcessor()
    client = VLLMHttpQwen3VLClient(server_url="http://localhost:1",
                                   processor=proc,
                                   perf_collector=None,
                                   perf_session_id="s1")
    img = Image.new("RGB", (4, 4), (10, 20, 30))
    msgs = [
        {"role": "system", "content": "sys"},
        {"role": "user", "content": [
            {"type": "image", "image": img},
            {"type": "text", "text": "hello"}]},
        {"role": "assistant", "content": "prev"},
    ]
    oai = client._to_openai_messages(msgs)
    assert oai[0] == {"role": "system", "content": "sys"}
    assert oai[1]["content"][0]["type"] == "image_url"
    assert oai[1]["content"][0]["image_url"]["url"].startswith("data:image/png;base64,")
    assert oai[1]["content"][1] == {"type": "text", "text": "hello"}
    assert oai[2] == {"role": "assistant", "content": "prev"}
    assert len(client._image_url_cache) == 1
    _ = client._to_openai_messages(msgs)
    assert len(client._image_url_cache) == 1


def test_inference_parses_sse_usage_and_logs_prefix_fields():
    proc = _FakeProcessor()
    events = []

    class Collector:
        def log(self, ev):
            events.append(ev)

    client = VLLMHttpQwen3VLClient(server_url="http://localhost:1",
                                   processor=proc,
                                   perf_collector=Collector(),
                                   perf_session_id="s1",
                                   max_new_tokens=2048)
    lines = [
        'data: ' + json.dumps({"id": "req1", "choices": [
            {"delta": {"content": "<verdict>"}, "finish_reason": None}]}),
        'data: ' + json.dumps({"id": "req1", "choices": [
            {"delta": {"content": "ok"}, "finish_reason": "stop"}]}),
        'data: ' + json.dumps({"id": "req1", "choices": [], "usage": {
            "prompt_tokens": 5, "completion_tokens": 2,
            "prompt_tokens_details": {"cached_tokens": 3}}}),
        "data: [DONE]",
    ]
    captured = {}

    def fake_post(url, json=None, stream=True, timeout=None):
        captured["url"] = url
        captured["json"] = json
        return _FakeResp(lines)

    client._http.post = fake_post
    img = Image.new("RGB", (4, 4), (1, 2, 3))
    msgs = [
        {"role": "system", "content": "sys"},
        {"role": "user", "content": [
            {"type": "image", "image": img},
            {"type": "text", "text": "hello"}]},
    ]
    out = client._inference(msgs, max_new_tokens=32)
    assert out == "<verdict>ok"
    assert captured["url"].endswith("/v1/chat/completions")
    assert captured["json"]["model"] == "qwen3-vl-8b"
    assert captured["json"]["max_tokens"] == 32
    assert captured["json"]["temperature"] == 0.0
    assert len(events) == 1
    ev = events[0]
    assert ev["schema"] == "perf_call_14156/1"
    assert ev["backend"] == "vllm_http"
    assert ev["input_tokens"] == 5
    assert ev["generated_tokens"] == 2
    assert ev["vllm_prompt_tokens"] == 5
    assert ev["vllm_completion_tokens"] == 2
    assert ev["vllm_cached_prompt_tokens"] == 3
    assert ev["prompt_tokens_match_local"] is True
    assert ev["vllm_finish_reason"] == "stop"
    assert ev["truncated"] is False
    assert ev["input_hashes"]["input_ids_sha16"]
    assert ev["input_hashes"]["pixel_values_sha16"]


def test_inference_http_error_includes_response_body():
    proc = _FakeProcessor()
    client = VLLMHttpQwen3VLClient(server_url="http://localhost:1",
                                   processor=proc,
                                   perf_collector=None,
                                   perf_session_id="s1")
    body = ('{"error":{"message":"The decoder prompt (length 42137) is longer '
            'than the maximum model length of 40960."}}')

    def fake_post(url, json=None, stream=True, timeout=None):
        return _FakeResp([], status_code=400, text=body)

    client._http.post = fake_post
    msgs = [{"role": "system", "content": "sys"},
            {"role": "user", "content": "hello"}]
    try:
        client._inference(msgs, max_new_tokens=16)
    except RuntimeError as exc:
        assert "vLLM HTTP 400" in str(exc)
        assert "length 42137" in str(exc)
    else:
        raise AssertionError("expected RuntimeError for HTTP 400")
