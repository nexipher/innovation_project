"""§14.160 experimental vLLM OpenAI-compatible HTTP backend for deep mode.

Keeps the existing controller/client protocol (`Qwen3VLClient` interface):
`generate(image_path, history, protocol_mode)` and
`generate_independent_report(messages, max_new_tokens)` are unchanged; only
`_inference` sends the exact same chat-template messages/images to a locally
served vLLM instance.  Local Transformers processor is used for prompt text,
token/image counts and input hashes so prompt/token/visual consistency can be
verified against the Transformers baseline; no local model weights are loaded
in the controller process.  The vLLM server process is launched separately in
an isolated virtual environment.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import threading
import time
from typing import Optional
from urllib.parse import urljoin

import requests
import torch
from PIL import Image

from .qwen_client import _sha256
from .qwen3_client import MODEL_ID, MODEL_LICENCE, MODEL_REVISION, Qwen3VLClient


def _sha16_tensor(t: torch.Tensor) -> str:
    b = t.detach().cpu().contiguous()
    if b.dtype in (torch.bfloat16, torch.float16):
        b = b.view(torch.uint16)
    import numpy as np
    return hashlib.sha256(np.ascontiguousarray(b.numpy()).tobytes()).hexdigest()[:16]


class VLLMHttpQwen3VLClient(Qwen3VLClient):
    """Qwen3-VL client backed by a local vLLM OpenAI chat server."""

    def __init__(self,
                 server_url: str,
                 model_name: str = "qwen3-vl-8b",
                 system_prompt: Optional[str] = None,
                 max_new_tokens: int = 2048,
                 max_retries: int = 2,
                 temperature: float = 0.0,
                 do_sample: bool = False,
                 timeout_s: float = 1200.0,
                 processor=None,
                 processor_lock=None,
                 perf_collector=None,
                 perf_session_id: str = "",
                 request_extra: Optional[dict] = None,
                 log_submit_events: bool = False,
                 request_mode: str = "deep"):
        super().__init__(
            model_id=MODEL_ID, revision=MODEL_REVISION,
            inference_mode="non-thinking", dtype="bfloat16",
            max_retries=max_retries, system_prompt=system_prompt,
            temperature=temperature, do_sample=do_sample,
            max_new_tokens=max_new_tokens, local_files_only=True,
            request_mode=request_mode)
        self._vllm_server_url = server_url.rstrip("/") + "/"
        self._vllm_model_name = model_name
        self._vllm_timeout_s = float(timeout_s)
        self._vllm_processor_shared = processor
        self._vllm_processor_lock = processor_lock
        self._vllm_request_extra = dict(request_extra or {})
        self._vllm_log_submit_events = bool(log_submit_events)
        self.perf_collector = perf_collector
        self.perf_session_id = perf_session_id
        self._perf_kind = "investigation"
        self._perf_protocol_mode = "normal"
        self._prev_prompt_tokens = 0
        self._prev_generated_tokens = 0
        self._prev_call_end = None
        self._image_url_cache: dict[str, str] = {}
        self._image_url_lock = threading.Lock()
        self._http = requests.Session()
        self.model_load_s = 0.0
        self._processor = processor
        self._supports_thinking = False
        self._loaded = True
        self._loaded_identity = {
            "backend": "vllm_http",
            "server_url": server_url,
            "served_model_name": model_name,
            "dtype": "bfloat16",
            "revision": MODEL_REVISION,
            "licence": MODEL_LICENCE,
        }
        if processor is not None:
            template = (getattr(processor, "chat_template", None)
                        or getattr(getattr(processor, "tokenizer", None),
                                   "chat_template", "") or "")
            self._supports_thinking = "enable_thinking" in template

    def _ensure_loaded(self):
        if self._processor is not None:
            self._loaded = True
            return
        return super()._ensure_loaded()

    def reset(self):
        super().reset()
        self._prev_prompt_tokens = 0
        self._prev_generated_tokens = 0
        self._prev_call_end = None
        self._perf_kind = "investigation"
        self._perf_protocol_mode = "normal"

    def generate(self, image_path, history, protocol_mode: str = "normal"):
        self._perf_kind = "investigation"
        self._perf_protocol_mode = protocol_mode
        return super().generate(image_path, history, protocol_mode=protocol_mode)

    def generate_independent_report(self, messages, max_new_tokens: int = 1024):
        old_kind, old_mode = self._perf_kind, self._perf_protocol_mode
        self._perf_kind = "synthesis"
        self._perf_protocol_mode = "synthesis"
        try:
            return super().generate_independent_report(
                messages, max_new_tokens=max_new_tokens)
        finally:
            self._perf_kind, self._perf_protocol_mode = old_kind, old_mode

    def _image_data_url(self, image: Image.Image) -> str:
        img = image.convert("RGB")
        raw = img.tobytes()
        key = hashlib.sha256(
            f"{img.width}x{img.height}|".encode() + raw).hexdigest()
        with self._image_url_lock:
            cached = self._image_url_cache.get(key)
        if cached is not None:
            return cached
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        url = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
        with self._image_url_lock:
            self._image_url_cache[key] = url
        return url

    def _to_openai_messages(self, messages):
        out = []
        for m in messages:
            role = m.get("role")
            content = m.get("content")
            if isinstance(content, list):
                blocks = []
                for b in content:
                    if not isinstance(b, dict):
                        continue
                    if b.get("type") == "image":
                        im = b.get("image")
                        if isinstance(im, Image.Image):
                            blocks.append({
                                "type": "image_url",
                                "image_url": {"url": self._image_data_url(im)},
                            })
                    elif b.get("type") == "text":
                        blocks.append({"type": "text", "text": str(b.get("text") or "")})
                out.append({"role": role, "content": blocks})
            else:
                out.append({"role": role, "content": "" if content is None else str(content)})
        return out

    def _inference(self, messages, max_new_tokens: Optional[int] = None) -> str:
        limit = (self._max_new_tokens if max_new_tokens is None
                 else int(max_new_tokens))
        kind = self._perf_kind
        protocol_mode = self._perf_protocol_mode
        started = time.perf_counter()
        template_kwargs = {}
        if self._supports_thinking:
            template_kwargs["enable_thinking"] = (self._inference_mode == "thinking")
        t0 = time.perf_counter()
        if self._vllm_processor_lock is not None:
            self._vllm_processor_lock.acquire()
        try:
            text = self._processor.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True, **template_kwargs)
            t_template = time.perf_counter()
            self.last_prompt_text = text
            images = self._collect_images(messages)
            self.last_prompt_image_count = len(images)
            t_img = time.perf_counter()
            # Local processor computation is used only for verification/metrics;
            # the actual generation is done by the vLLM server from the same
            # messages/images (PNG data URLs preserve decoded RGB pixels exactly).
            local_inputs = self._processor(
                text=[text], images=images if images else None, return_tensors="pt")
            t_proc = time.perf_counter()
        finally:
            if self._vllm_processor_lock is not None:
                self._vllm_processor_lock.release()
        input_ids = local_inputs["input_ids"]
        full_input_tokens = int(input_ids.shape[1])
        image_token_id = int(self._model_image_token_id())
        image_tokens = int((input_ids == image_token_id).sum())
        self.last_input_stats = {
            "input_tokens": full_input_tokens,
            "image_tokens": image_tokens,
            "pil_images_attached": len(images),
        }
        hashes = {
            "prompt_sha16": hashlib.sha256(text.encode("utf-8")).hexdigest()[:16],
            "input_ids_sha16": _sha16_tensor(input_ids),
            "pixel_values_sha16": (
                _sha16_tensor(local_inputs["pixel_values"])
                if local_inputs.get("pixel_values") is not None else None),
            "image_grid_thw_sha16": (
                _sha16_tensor(local_inputs["image_grid_thw"])
                if local_inputs.get("image_grid_thw") is not None else None),
            "mm_token_type_ids_sha16": (
                _sha16_tensor(local_inputs["mm_token_type_ids"])
                if local_inputs.get("mm_token_type_ids") is not None else None),
        }
        oai_messages = self._to_openai_messages(messages)
        t_build = time.perf_counter()
        payload = {
            "model": self._vllm_model_name,
            "messages": oai_messages,
            "max_tokens": limit,
            "temperature": 0.0 if not self._do_sample else self._temperature,
            "top_p": 1.0,
            "n": 1,
            "stream": True,
            "stream_options": {"include_usage": True},
        }
        payload.update(self._vllm_request_extra)
        url = urljoin(self._vllm_server_url, "v1/chat/completions")
        if self._perf_kind == "investigation":
            attempt = sum(1 for e in self._call_log
                          if e.get("turn") == self._call_index)
        else:
            attempt = 0
        t_req0 = time.perf_counter()
        if self._vllm_log_submit_events and self.perf_collector is not None:
            self.perf_collector.log({
                "schema": "perf_vllm_submit_14162/1",
                "event": "request_submit",
                "session_id": self.perf_session_id,
                "kind": kind,
                "protocol_mode": protocol_mode,
                "call_index": self._call_index,
                "attempt": attempt,
                "t_submit": t_req0,
                "input_tokens": full_input_tokens,
                "image_tokens": image_tokens,
                "images_attached": len(images),
                "max_tokens": limit,
                "thread": threading.get_ident(),
            })
        first_token_t = None
        chunks = []
        usage = {}
        finish_reason = None
        request_id = None
        with self._http.post(url, json=payload, stream=True,
                             timeout=(15.0, self._vllm_timeout_s)) as resp:
            if resp.status_code >= 400:
                try:
                    detail = resp.text[:2000]
                except Exception:  # noqa: BLE001
                    detail = ""
                raise RuntimeError(
                    f"vLLM HTTP {resp.status_code} for {self._vllm_model_name}: "
                    f"{detail}")
            for line in resp.iter_lines(decode_unicode=False):
                if not line:
                    continue
                line_s = line.decode("utf-8", errors="replace").strip()
                if not line_s.startswith("data:"):
                    continue
                data_s = line_s[5:].strip()
                if data_s == "[DONE]":
                    break
                try:
                    obj = json.loads(data_s)
                except json.JSONDecodeError:
                    continue
                if obj.get("id") and request_id is None:
                    request_id = obj.get("id")
                if obj.get("usage"):
                    usage = obj.get("usage") or usage
                for ch in obj.get("choices") or []:
                    delta = ch.get("delta") or {}
                    piece = delta.get("content")
                    if piece:
                        if first_token_t is None:
                            first_token_t = time.perf_counter()
                        chunks.append(piece)
                    fr = ch.get("finish_reason")
                    if fr:
                        finish_reason = fr
        t_req1 = time.perf_counter()
        output_text = "".join(chunks).strip()
        if first_token_t is None:
            first_token_t = t_req1
        server_prompt_tokens = usage.get("prompt_tokens")
        server_completion_tokens = usage.get("completion_tokens")
        generated_tokens = int(server_completion_tokens
                               if server_completion_tokens is not None
                               else len(chunks))
        truncated = bool(finish_reason == "length" or (
            finish_reason is None and generated_tokens >= limit))
        self.last_generation_stats = {
            "generated_tokens": generated_tokens,
            "prompt_tokens": server_prompt_tokens if server_prompt_tokens is not None
            else full_input_tokens,
            "prompt_tokens_local": full_input_tokens,
            "prompt_tokens_match_local": (
                server_prompt_tokens == full_input_tokens
                if server_prompt_tokens is not None else None),
            "max_new_tokens": limit,
            "truncated": truncated,
            "finish_reason": finish_reason,
            "last_token": None,
            "eos": [],
            "peak_vram_gb": None,
            "usage": usage,
        }
        ttft = round(first_token_t - t_req0, 6)
        decode_s = round(max(0.0, t_req1 - first_token_t), 6)
        request_wall = round(t_req1 - t_req0, 6)
        decode_rate = (round(generated_tokens / decode_s, 3)
                       if decode_s > 0 else None)
        prompt_details = (usage.get("prompt_tokens_details") or {})
        cached_tokens = prompt_details.get("cached_tokens")
        record = {
            "schema": "perf_call_14156/1",
            "session_id": self.perf_session_id,
            "kind": kind,
            "protocol_mode": protocol_mode,
            "call_index": self._call_index,
            "attempt": attempt,
            "start_t": started,
            "end_t": t_req1,
            "t_submit": t_req0,
            "elapsed_total_s": round(t_req1 - started, 4),
            "message_build_s": round(t0 - started, 6),
            "chat_template_s": round(t_template - t0, 6),
            "image_collect_s": round(t_img - t_template, 6),
            "processor_s": round(t_proc - t_img, 6),
            "h2d_s": 0.0,
            "request_build_s": round(t_build - t_proc, 6),
            "generate_s": request_wall,
            "ttft_s": ttft,
            "decode_s": decode_s,
            "vision_encoder_s": None,
            "vision_encoder_calls": None,
            "decode_text_s": 0.0,
            "generated_tokens": generated_tokens,
            "decode_tokens_per_s": decode_rate,
            "prefill_tokens_per_s_approx": (
                round(full_input_tokens / ttft, 1) if ttft > 0 else None),
            "input_tokens": full_input_tokens,
            "image_tokens": image_tokens,
            "images_attached": len(images),
            "n_messages": len(messages),
            "n_user_messages": sum(1 for m in messages if m.get("role") == "user"),
            "n_assistant_messages": sum(1 for m in messages if m.get("role") == "assistant"),
            "prompt_chars": len(text),
            "history_text_chars": 0,
            "system_prompt_tokens": None,
            "prefix_repeat_tokens_est": (
                self._prev_prompt_tokens + self._prev_generated_tokens),
            "prefix_repeat_ratio_est": (
                round((self._prev_prompt_tokens + self._prev_generated_tokens)
                      / max(1, full_input_tokens), 4)
                if self._prev_prompt_tokens else 0.0),
            "backend": "vllm_http",
            "vllm_usage": usage,
            "vllm_prompt_tokens": server_prompt_tokens,
            "vllm_completion_tokens": server_completion_tokens,
            "vllm_cached_prompt_tokens": cached_tokens,
            "prompt_tokens_match_local": (
                server_prompt_tokens == full_input_tokens
                if server_prompt_tokens is not None else None),
            "vllm_finish_reason": finish_reason,
            "vllm_request_id": request_id,
            "input_hashes": hashes,
            "previous_call_gap_s": (round(started - self._prev_call_end, 4)
                                    if self._prev_call_end else None),
            "truncated": truncated,
            "call_peak_vram_gb": None,
            "global_peak_vram_gb": None,
            "allocated_after_gb": None,
            "reserved_after_gb": None,
            "batch_size": 1,
            "queue_wait_s": 0.0,
            "model_load_s": 0.0,
            "output_chars": len(output_text),
        }
        if self.perf_collector is not None:
            self.perf_collector.log(record)
        if kind == "investigation":
            self._prev_prompt_tokens = full_input_tokens
            self._prev_generated_tokens = generated_tokens
        self._prev_call_end = t_req1
        return output_text

    def _model_image_token_id(self) -> int:
        # Qwen3-VL image placeholder id is fixed by the pinned tokenizer; use
        # the tokenizer's added token if available.
        try:
            tok = self._processor.tokenizer
            return int(tok.convert_tokens_to_ids("<|image_pad|>"))
        except Exception:  # noqa: BLE001
            return 151655
