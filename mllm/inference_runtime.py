"""§14.156 independent inference acceleration layer.

Baseline main runtime is untouched; this module provides:
  * SharedBackend: one loaded Qwen3-VL model/processor shared by independent
    sessions, optional dynamic microbatching of prepared requests (same
    max_new_tokens, memory-aware), image-load cache and perf logging.
  * SessionQwen3VLClient: per-session Qwen3VLClient (own call_log/report_log/
    retry loop/prompt state) backed by SharedBackend.
  * thread-safe expert proxies so independent controllers can share the loaded
    PROBE/TruFor/PIM expert instances without cross-session map-state races.

No prompts, images, experts, thresholds, generation budgets or verdict logic
are changed here.
"""
from __future__ import annotations

import copy
import gc
import json
import os
import threading
import time
from dataclasses import dataclass
from typing import Optional

import torch
from transformers import StoppingCriteriaList

from mllm.message_builder import collect_images
from mllm.perf_profile import FirstTokenTimer
from mllm.qwen3_client import (
    MODEL_ID, MODEL_LICENCE, MODEL_REVISION, Qwen3VLClient,
)

_PAD_FALLBACK = 151643
_UNPADDED_MASK_CACHE = {"mask": None, "shape": None, "starts": None}
_ORIG_SDPA_ATTENTION = None


def _unpadded_sdpa_attention_forward(
        module, query, key, value, attention_mask, dropout=0.0,
        scaling=None, is_causal=None, position_bias=None, **kwargs):
    """SDPA attention that avoids the masked (4D bool mask) slow path for
    left-padded batches.  Each row is attended over its own contiguous real
    token suffix with attention_mask=None, so PyTorch can use the flash/cuDNN
    SDPA kernel exactly as for an unpadded single sequence.  Rows without
    padding (and all unpadded calls) delegate to the original implementation
    unchanged."""
    # Fast path: identical to stock transformers when no mask is provided or
    # a non-4D/position-bias mask is used.
    if (attention_mask is None or position_bias is not None
            or attention_mask.ndim != 4):
        return _ORIG_SDPA_ATTENTION(
            module, query, key, value, attention_mask, dropout=dropout,
            scaling=scaling, is_causal=is_causal, position_bias=position_bias,
            **kwargs)
    if kwargs.get("output_attentions", False):
        return _ORIG_SDPA_ATTENTION(
            module, query, key, value, attention_mask, dropout=dropout,
            scaling=scaling, is_causal=is_causal, position_bias=position_bias,
            **kwargs)

    bsz, num_heads, q_len, head_dim = query.shape
    kv_len = key.shape[2]
    cache = _UNPADDED_MASK_CACHE
    if cache["mask"] is attention_mask and cache["shape"] == attention_mask.shape:
        starts = cache["starts"]
    else:
        row_idx = -1 if (attention_mask.shape[2] == q_len and q_len > 1) else 0
        row = attention_mask[:, 0, row_idx, :]
        if row.dtype == torch.bool:
            valid = row
        else:
            valid = row > -1e4
        counts = valid.sum(dim=-1).to(torch.int64).tolist()
        starts = [kv_len - int(c) for c in counts]
        cache["mask"] = attention_mask
        cache["shape"] = attention_mask.shape
        cache["starts"] = starts

    sdpa_kwargs = {}
    groups = getattr(module, "num_key_value_groups", 1)
    if groups and groups > 1:
        if (query.device.type == "cuda"
                and key.shape[-1] == value.shape[-1] <= 256):
            sdpa_kwargs = {"enable_gqa": True}
        else:
            key = key.repeat_interleave(groups, dim=1)
            value = value.repeat_interleave(groups, dim=1)

    out = query.new_zeros((bsz, num_heads, q_len, head_dim))
    cache_offset = kv_len - q_len
    for b in range(bsz):
        start_k = starts[b]
        if start_k < 0:
            start_k = 0
        if start_k > kv_len:
            start_k = kv_len
        start_q = start_k - cache_offset
        if start_q < 0:
            start_q = 0
        q_b = query[b:b + 1, :, start_q:q_len, :]
        k_b = key[b:b + 1, :, start_k:kv_len, :]
        v_b = value[b:b + 1, :, start_k:kv_len, :]
        if q_b.shape[2] == 0 or k_b.shape[2] == 0:
            continue
        # Prefill has q_len == kv_len <=> start offset 0 and full causal
        # square; decode has q_len == 1 and attends to all valid past keys.
        causal_b = bool(q_b.shape[2] > 1 and q_b.shape[2] == k_b.shape[2]
                        and cache_offset == 0)
        o_b = torch.nn.functional.scaled_dot_product_attention(
            q_b, k_b, v_b, attn_mask=None, dropout_p=dropout,
            scale=scaling, is_causal=causal_b, **sdpa_kwargs)
        out[b:b + 1, :, start_q:q_len, :] = o_b
    return out.transpose(1, 2).contiguous(), None


def _install_unpadded_attention():
    global _ORIG_SDPA_ATTENTION
    from transformers.modeling_utils import ALL_ATTENTION_FUNCTIONS
    if _ORIG_SDPA_ATTENTION is None:
        _ORIG_SDPA_ATTENTION = ALL_ATTENTION_FUNCTIONS["sdpa"]
    ALL_ATTENTION_FUNCTIONS["sdpa"] = _unpadded_sdpa_attention_forward


def _restore_unpadded_attention():
    global _ORIG_SDPA_ATTENTION
    if _ORIG_SDPA_ATTENTION is not None:
        from transformers.modeling_utils import ALL_ATTENTION_FUNCTIONS
        ALL_ATTENTION_FUNCTIONS["sdpa"] = _ORIG_SDPA_ATTENTION
        _ORIG_SDPA_ATTENTION = None


def load_optimized_pipeline_seed(mode: str):
    """Build the normal main pipeline once (loads experts + model exactly as
    baseline), timing model loading.  The seed's model/processor and experts
    are then shared across optimized sessions."""
    from main import build_pipeline
    if mode == "fast":
        fsm = build_pipeline(
            "qwen", greedy=True, inference_mode="non-thinking",
            local_files_only=True, tools=("probe", "trufor", "pim"),
            request_mode="fast", first_look=False, fast_first_look=False,
            fast_real_guard=False, last_check=False,
            candidate_exclusion=False)
    else:
        fsm = build_pipeline(
            "qwen", greedy=True, inference_mode="non-thinking",
            local_files_only=True, tools=("probe", "trufor", "pim"),
            request_mode="deep", first_look=False, fast_first_look=False,
            fast_real_guard=False, last_check=True,
            candidate_exclusion=True)
    t0 = time.perf_counter()
    fsm._mllm._ensure_loaded()
    fsm._mllm.model_load_s = round(time.perf_counter() - t0, 3)
    fsm._mllm._global_peak_alloc_gb = round(
        torch.cuda.max_memory_allocated() / 1e9, 3) if torch.cuda.is_available() else 0.0
    return fsm


def _tensor_dict(inputs) -> dict:
    if hasattr(inputs, "data"):
        raw = inputs.data
    elif isinstance(inputs, dict):
        raw = inputs
    else:
        raw = dict(inputs)
    return {str(k): (v.detach().cpu() if torch.is_tensor(v) else v)
            for k, v in raw.items()}


def _text_stats(messages: list[dict]) -> tuple[int, int, int, int]:
    history_text_chars = 0
    n_user = n_assistant = 0
    for m in messages:
        role = m.get("role")
        content = m.get("content")
        if isinstance(content, list):
            for b in content:
                if isinstance(b, dict) and b.get("type") == "text":
                    history_text_chars += len(str(b.get("text") or ""))
        else:
            history_text_chars += len(str(content or ""))
        if role == "user":
            n_user += 1
        elif role == "assistant":
            n_assistant += 1
    return len(messages), n_user, n_assistant, history_text_chars


@dataclass
class PreparedRequest:
    inputs_cpu: dict
    meta: dict
    prompt_text: str
    images_count: int
    image_tokens: Optional[int]
    input_tokens: int
    input_stats: dict
    timing: dict
    system_prompt_tokens: Optional[int]


class _PendingRequest:
    __slots__ = ("prepared", "event", "submit_t", "result", "error")

    def __init__(self, prepared: PreparedRequest):
        self.prepared = prepared
        self.event = threading.Event()
        self.submit_t = time.perf_counter()
        self.result = None
        self.error = None


class SharedBackend:
    def __init__(self, seed_client: Qwen3VLClient, mode: str = "deep",
                 max_batch: int = 1, batch_window_ms: float = 15.0,
                 memory_safe: bool = True, image_cache: bool = False,
                 collector=None, concurrency: int = 1,
                 unpadded_attention: bool = True):
        self.mode = mode
        self.seed_client = seed_client
        self.model = seed_client._model
        self.processor = seed_client._processor
        self.tokenizer = self.processor.tokenizer
        self.model_id = getattr(seed_client, "_model_id", MODEL_ID)
        self.revision = getattr(seed_client, "_revision", MODEL_REVISION)
        self.dtype_name = getattr(seed_client, "_dtype_name", "bfloat16")
        self.inference_mode = getattr(seed_client, "_inference_mode", "non-thinking")
        self.supports_thinking = bool(getattr(seed_client, "_supports_thinking", False))
        self.loaded_identity = copy.deepcopy(getattr(seed_client, "_loaded_identity", None))
        self.model_load_s = getattr(seed_client, "model_load_s", None)
        self.max_batch = max(1, int(max_batch))
        self.batch_window_s = max(0.0, float(batch_window_ms) / 1000.0)
        self.memory_safe = bool(memory_safe)
        self.image_cache = bool(image_cache)
        self.unpadded_attention = bool(unpadded_attention)
        self.collector = collector
        self.concurrency = max(1, int(concurrency))
        self._processor_lock = threading.Lock()
        self._pending: list[_PendingRequest] = []
        self._cond = threading.Condition()
        self._stop = False
        self._coordinator = None
        self._global_peak_alloc_gb = float(
            getattr(seed_client, "_global_peak_alloc_gb", 0.0) or 0.0)
        self._system_prompt_tokens_cache = None
        # Vision encoder hooks (coordinator is the only generate caller)
        self._vision_events = []
        self._install_visual_hooks()
        # KV size estimate per token
        self._kv_bytes_per_token = self._estimate_kv_bytes_per_token()
        self._gpu_total_bytes = 0
        try:
            self._gpu_total_bytes = torch.cuda.get_device_properties(0).total_memory
        except Exception:
            pass
        self._stats_lock = threading.Lock()
        self._batch_counter = 0
        self._stats = {
            "requests_total": 0,
            "batch_executions": 0,
            "batch_size_counts": {},
            "memory_reduced_batches": 0,
            "single_fallbacks": 0,
            "errors": 0,
            "queue_wait_s_sum": 0.0,
            "batch_size_sum": 0,
            "generate_s_sum": 0.0,
            "generated_tokens_sum": 0,
            "batches": [],
        }
        self._orig_load_image = None
        if self.unpadded_attention:
            _install_unpadded_attention()
        if self.image_cache:
            self._install_image_cache()
        if self.concurrency > 1 or self.max_batch > 1:
            self._coordinator = threading.Thread(
                target=self._coord_loop, name="inference-batcher", daemon=True)
            self._coordinator.start()

    # ------------------------------------------------------------------
    # Config / identity
    # ------------------------------------------------------------------
    def _estimate_kv_bytes_per_token(self) -> int:
        try:
            cfg = getattr(self.model.config, "text_config", self.model.config)
            layers = int(getattr(cfg, "num_hidden_layers", 36))
            heads = int(getattr(cfg, "num_key_value_heads",
                                getattr(cfg, "num_attention_heads", 8)))
            head_dim = int(getattr(cfg, "head_dim", 128))
            dtype_bytes = 2 if str(self.dtype_name) in ("bfloat16", "float16") else 4
            # K and V per layer per token
            return 2 * layers * heads * head_dim * dtype_bytes
        except Exception:
            return 147456

    def _install_visual_hooks(self):
        visual = None
        for name, module in self.model.named_modules():
            cls = module.__class__.__name__.lower()
            if "visual" in cls and "model" in cls and name.count(".") <= 2:
                visual = module
                break
        if visual is None:
            visual = getattr(getattr(self.model, "model", None), "visual", None)
        if visual is None:
            self._visual_module = None
            return
        self._visual_module = visual

        def pre_hook(module, args):
            ev0 = torch.cuda.Event(enable_timing=True)
            ev1 = torch.cuda.Event(enable_timing=True)
            ev0.record()
            self._vision_events.append((ev0, ev1))

        def post_hook(module, args, output):
            if self._vision_events:
                self._vision_events[-1][1].record()

        visual.register_forward_pre_hook(pre_hook)
        visual.register_forward_hook(post_hook)

    def _install_image_cache(self):
        import mllm.message_builder as mb
        self._orig_load_image = mb._load_image
        cache = {}
        lock = threading.Lock()
        orig = self._orig_load_image

        def cached_load(path: str):
            try:
                resolved = path if os.path.isabs(path) else os.path.join(
                    mb.PROJECT_ROOT, path)
                st = os.stat(resolved)
                key = (resolved, st.st_mtime_ns, st.st_size)
            except Exception:
                return orig(path)
            with lock:
                hit = cache.get(key)
            if hit is not None:
                return hit
            image = orig(path)
            if image is not None:
                with lock:
                    cache[key] = image
            return image

        mb._load_image = cached_load

    def _restore_image_loader(self):
        if self._orig_load_image is not None:
            import mllm.message_builder as mb
            mb._load_image = self._orig_load_image
            self._orig_load_image = None

    def identity(self) -> dict:
        ident = {
            "name": "Qwen3-VL-8B-Instruct",
            "checkpoint": self.model_id,
            "revision": self.revision,
            "licence": MODEL_LICENCE,
            "dtype": self.dtype_name,
            "inference_mode": self.inference_mode,
            "thinking_supported_by_template": self.supports_thinking,
            "generation": {"temperature": 0.0, "do_sample": False,
                           "max_new_tokens": 2048 if self.mode == "deep" else 1024},
        }
        if self.loaded_identity:
            ident.update(self.loaded_identity)
        return ident

    # ------------------------------------------------------------------
    # Preparation (worker thread, CPU-only)
    # ------------------------------------------------------------------
    def prepare(self, messages: list[dict], *, session_id: str, kind: str,
                protocol_mode: str, call_index: int, attempt: int,
                max_new_tokens: int, meta_extra: Optional[dict] = None
                ) -> PreparedRequest:
        t0 = time.perf_counter()
        template_kwargs = {}
        if self.supports_thinking:
            template_kwargs["enable_thinking"] = (
                self.inference_mode == "thinking")
        text = self.processor.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True,
            **template_kwargs)
        t1 = time.perf_counter()
        images = collect_images(messages)
        t2 = time.perf_counter()
        with self._processor_lock:
            inputs = self.processor(text=[text],
                                    images=images if images else None,
                                    return_tensors="pt")
        t3 = time.perf_counter()
        input_dict = _tensor_dict(inputs)
        input_tokens = int(input_dict["input_ids"].shape[1])
        image_token_id = getattr(getattr(self.model, "config", None),
                                 "image_token_id", None)
        image_tokens = (int((input_dict["input_ids"] == image_token_id).sum())
                        if image_token_id is not None else None)
        if self._system_prompt_tokens_cache is None:
            try:
                sp = getattr(self.seed_client, "_system_prompt", None)
                if sp:
                    self._system_prompt_tokens_cache = len(
                        self.tokenizer.encode(sp, add_special_tokens=False))
            except Exception:
                self._system_prompt_tokens_cache = None
        n_messages, n_user, n_assistant, history_chars = _text_stats(messages)
        timing = {
            "message_build_s": (meta_extra or {}).get("message_build_s", 0.0),
            "chat_template_s": round(t1 - t0, 6),
            "image_collect_s": round(t2 - t1, 6),
            "processor_s": round(t3 - t2, 6),
            "prepare_s": round(t3 - t0, 6),
            "prompt_chars": len(text),
            "history_text_chars": history_chars,
            "n_messages": n_messages,
            "n_user_messages": n_user,
            "n_assistant_messages": n_assistant,
            "system_prompt_tokens": self._system_prompt_tokens_cache,
            "images_attached": len(images),
            "prompt_text": text,
        }
        meta = {
            "session_id": session_id,
            "kind": kind,
            "protocol_mode": protocol_mode,
            "call_index": call_index,
            "attempt": attempt,
            "max_new_tokens": int(max_new_tokens),
            **(meta_extra or {}),
        }
        return PreparedRequest(
            inputs_cpu=input_dict, meta=meta, prompt_text=text,
            images_count=len(images), image_tokens=image_tokens,
            input_tokens=input_tokens,
            input_stats={"input_tokens": input_tokens,
                         "image_tokens": image_tokens,
                         "pil_images_attached": len(images)},
            timing=timing,
            system_prompt_tokens=self._system_prompt_tokens_cache)

    # ------------------------------------------------------------------
    # Submit / coordinator
    # ------------------------------------------------------------------
    def submit(self, prepared: PreparedRequest) -> dict:
        with self._stats_lock:
            self._stats["requests_total"] += 1
        if self._coordinator is None:
            req = _PendingRequest(prepared)
            self._execute_batch([req], batch_start=time.perf_counter())
            if req.error is not None:
                raise req.error
            return req.result
        req = _PendingRequest(prepared)
        with self._cond:
            self._pending.append(req)
            self._cond.notify_all()
        req.event.wait()
        if req.error is not None:
            raise req.error
        return req.result

    def _coord_loop(self):
        while True:
            group = []
            remaining = []
            try:
                with self._cond:
                    while not self._pending and not self._stop:
                        self._cond.wait(0.1)
                    if self._stop and not self._pending:
                        break
                    first = self._pending.pop(0)
                    limit = first.prepared.meta["max_new_tokens"]
                    group = [first]
                    deadline = time.perf_counter() + self.batch_window_s
                    while len(group) < self.max_batch:
                        idx = None
                        for i, r in enumerate(self._pending):
                            if r.prepared.meta["max_new_tokens"] == limit:
                                idx = i
                                break
                        if idx is not None:
                            group.append(self._pending.pop(idx))
                            continue
                        rem = deadline - time.perf_counter()
                        if rem <= 0:
                            break
                        self._cond.wait(timeout=rem)
                # process group, possibly shrinking to fit memory
                remaining = list(group)
                force_single = False
                while remaining:
                    if force_single:
                        n_before = len(remaining)
                        subset = [remaining[0]]
                    else:
                        n_before = len(remaining)
                        subset = self._select_batch(remaining)
                    if len(subset) < n_before:
                        with self._stats_lock:
                            self._stats["memory_reduced_batches"] += 1
                    remaining = [r for r in remaining if r not in subset]
                    err = self._execute_batch_catch(subset)
                    if err is not None:
                        # Release exception traceback/tensors and allocator
                        # cache BEFORE any single retry (otherwise the failed
                        # batch's live tensors keep OOMing retries/other work).
                        gc.collect()
                        try:
                            torch.cuda.empty_cache()
                        except Exception:
                            pass
                        if len(subset) > 1:
                            with self._stats_lock:
                                self._stats["single_fallbacks"] += 1
                            force_single = True
                            for r in subset:
                                err_single = self._execute_batch_catch([r])
                                if err_single is not None:
                                    with self._stats_lock:
                                        self._stats["errors"] += 1
                                    r.error = RuntimeError(err_single)
                        else:
                            with self._stats_lock:
                                self._stats["errors"] += 1
                            subset[0].error = RuntimeError(err)
                    for r in subset:
                        if not r.event.is_set():
                            r.event.set()
            except Exception as exc:  # noqa: BLE001
                with self._stats_lock:
                    self._stats["errors"] += 1
                err_msg = f"{type(exc).__name__}: {exc}"
                pending_errors = list(remaining or group)
                with self._cond:
                    pending_errors.extend(self._pending)
                    self._pending.clear()
                for r in pending_errors:
                    if not r.event.is_set():
                        r.error = RuntimeError(err_msg)
                        r.event.set()
                time.sleep(0.05)

    def _execute_batch_catch(self, subset: list["_PendingRequest"]):
        """Run a batch and return a plain error string (no traceback/tensor
        references retained) on failure."""
        try:
            self._execute_batch(subset, batch_start=time.perf_counter())
            return None
        except Exception as exc:  # noqa: BLE001
            return f"{type(exc).__name__}: {exc}"

    def _select_batch(self, group: list[_PendingRequest]) -> list[_PendingRequest]:
        if not group:
            return []
        if len(group) == 1 or not self.memory_safe:
            return list(group)[: self.max_batch]
        ordered = sorted(group, key=lambda r: r.prepared.input_tokens)
        max_n = min(self.max_batch, len(ordered))
        for k in range(max_n, 0, -1):
            subset = ordered[:k]
            if self._batch_fits(subset):
                return subset
        return [ordered[0]]

    def _batch_fits(self, subset: list["_PendingRequest"]) -> bool:
        try:
            batch_size = len(subset)
            if (self.mode == "deep" and batch_size > 1
                    and max(r.prepared.input_tokens for r in subset) > 20000):
                # Long deep contexts already approach the 32GB card limit even
                # at batch 2 (measured peak ~33GB at max input ~21-27k).
                return False
            free_b, total_b = torch.cuda.mem_get_info()
            reserved = torch.cuda.memory_reserved()
            allocated = torch.cuda.memory_allocated()
            available = free_b + max(0, reserved - allocated)
            # KV grows for input + full generation budget (max_new_tokens).
            if self.mode == "deep":
                kv_factor, base_gib, per_gib = 1.35, 8.5, 1.5
            else:
                kv_factor, base_gib, per_gib = 1.25, 5.0, 1.0
            kv_required = int(sum(
                (r.prepared.input_tokens
                 + int(r.prepared.meta.get("max_new_tokens") or 0))
                for r in subset) * self._kv_bytes_per_token * kv_factor)
            activation_margin = int(
                (base_gib + per_gib * (batch_size - 1)) * 1024**3)
            return available > kv_required + activation_margin
        except Exception:
            return len(subset) <= 1

    # ------------------------------------------------------------------
    # Execution (single thread: coordinator or caller when c=1)
    # ------------------------------------------------------------------
    def _execute_batch(self, group: list[_PendingRequest],
                       batch_start: Optional[float] = None):
        batch_start = batch_start or time.perf_counter()
        B = len(group)
        prepared0 = group[0].prepared
        limit = int(prepared0.meta["max_new_tokens"])
        pad_id = getattr(self.tokenizer, "pad_token_id", None)
        if pad_id is None:
            try:
                gen_cfg = getattr(self.model, "generation_config", None)
                pad_id = getattr(gen_cfg, "pad_token_id", None)
            except Exception:
                pad_id = None
        if pad_id is None:
            pad_id = _PAD_FALLBACK
        if B > 1:
            # compatible keys only; otherwise fall back to singles
            keys0 = set(prepared0.inputs_cpu)
            if any(set(r.prepared.inputs_cpu) != keys0 for r in group):
                with self._stats_lock:
                    self._stats["single_fallbacks"] += 1
                for r in group:
                    r.event.clear()
                    self._execute_batch([r], batch_start=time.perf_counter())
                return
        try:
            self._global_peak_alloc_gb = max(
                self._global_peak_alloc_gb,
                torch.cuda.max_memory_allocated() / 1e9)
            torch.cuda.reset_peak_memory_stats()
            t_h0 = time.perf_counter()
            if B == 1:
                req = group[0]
                p = req.prepared
                inputs_cuda = {k: (v.to("cuda") if torch.is_tensor(v) else v)
                               for k, v in p.inputs_cpu.items()}
                torch.cuda.synchronize()
                max_len = p.input_tokens
            else:
                p_list = [r.prepared for r in group]
                max_len = max(p.input_tokens for p in p_list)
                keys = list(p_list[0].inputs_cpu.keys())
                batch_inputs = {}
                token_2d_keys = {"input_ids", "attention_mask", "mm_token_type_ids"}
                has_attn = "attention_mask" in keys
                input_ids = torch.full((B, max_len), int(pad_id), dtype=torch.long)
                attn_mask = torch.zeros((B, max_len), dtype=torch.long)
                for i, p in enumerate(p_list):
                    L = p.input_tokens
                    ids = p.inputs_cpu["input_ids"]
                    input_ids[i, max_len - L:] = ids[0].to(torch.long)
                    if has_attn:
                        am = p.inputs_cpu["attention_mask"][0].to(torch.long)
                        attn_mask[i, max_len - L:] = am
                    else:
                        attn_mask[i, max_len - L:] = 1
                batch_inputs["input_ids"] = input_ids
                batch_inputs["attention_mask"] = attn_mask
                for key in keys:
                    if key in ("input_ids", "attention_mask"):
                        continue
                    vals = [p.inputs_cpu[key] for p in p_list]
                    if key in token_2d_keys:
                        out = torch.zeros((B, max_len), dtype=vals[0].dtype)
                        for i, p in enumerate(p_list):
                            L = p.input_tokens
                            out[i, max_len - L:] = vals[i][0]
                        batch_inputs[key] = out
                    elif all(torch.is_tensor(v) for v in vals):
                        batch_inputs[key] = torch.cat(
                            [v.to(vals[0].dtype) for v in vals], dim=0)
                    else:
                        # unexpected non-tensor payload: fall back to singles
                        with self._stats_lock:
                            self._stats["single_fallbacks"] += 1
                        for r in group:
                            if r is not group[0] or B > 1:
                                self._execute_batch([r], batch_start=time.perf_counter())
                        return
                inputs_cuda = {k: (v.to("cuda") if torch.is_tensor(v) else v)
                               for k, v in batch_inputs.items()}
                torch.cuda.synchronize()
            t_h1 = time.perf_counter()
            timer = FirstTokenTimer()
            criteria = StoppingCriteriaList([timer])
            self._vision_events = []
            torch.cuda.synchronize()
            t_g0 = time.perf_counter()
            sampling = {"temperature": 0.0} if False else {}
            do_sample = False
            with torch.no_grad():
                generated = self.model.generate(
                    **inputs_cuda,
                    max_new_tokens=limit,
                    do_sample=do_sample,
                    pad_token_id=pad_id,
                    **sampling,
                    stopping_criteria=criteria,
                )
            torch.cuda.synchronize()
            t_g1 = time.perf_counter()
            vision_s = None
            if self._vision_events:
                try:
                    vision_s = round(sum(a.elapsed_time(b)
                                         for a, b in self._vision_events
                                         if a.query() and b.query()) / 1000.0, 6)
                except Exception:
                    vision_s = None
            call_peak_gb = round(torch.cuda.max_memory_allocated() / 1e9, 3)
            self._global_peak_alloc_gb = max(self._global_peak_alloc_gb,
                                             call_peak_gb)
            eos = getattr(getattr(self.model, "generation_config", None),
                          "eos_token_id", None)
            eos_ids = set(eos if isinstance(eos, (list, tuple)) else [eos])
            t_d0 = time.perf_counter()
            results = []
            for i, req in enumerate(group):
                p = req.prepared
                row = generated[i, max_len:]
                # stop at first eos id (matches single-sequence generate output)
                tokens = []
                last_tok = None
                for value in row.tolist():
                    tokens.append(int(value))
                    last_tok = int(value)
                    if int(value) in eos_ids:
                        break
                tokens_t = torch.tensor(tokens, dtype=torch.long)
                output_text = self.processor.decode(
                    tokens_t, skip_special_tokens=True).strip()
                gen_tokens = len(tokens)
                truncated = bool(gen_tokens >= limit and last_tok not in eos_ids)
                ttft = (round(timer.first_token_time - t_g0, 6)
                        if timer.first_token_time is not None else None)
                gen_total = t_g1 - t_g0
                decode_s = (round(max(0.0, gen_total - ttft), 6)
                            if ttft is not None else None)
                decode_rate = (round(gen_tokens / decode_s, 3)
                               if decode_s and decode_s > 0 else None)
                prev_prompt = int(p.meta.get("prev_prompt_tokens") or 0)
                prev_gen = int(p.meta.get("prev_generated_tokens") or 0)
                repeat_prefix = prev_prompt + prev_gen
                repeat_ratio = (round(repeat_prefix / max(1, p.input_tokens), 4)
                                if prev_prompt else 0.0)
                gen_stats = {
                    "generated_tokens": gen_tokens,
                    "prompt_tokens": p.input_tokens,
                    "max_new_tokens": limit,
                    "truncated": truncated,
                    "last_token": last_tok,
                    "eos": sorted(int(v) for v in eos_ids if v is not None),
                    "peak_vram_gb": round(self._global_peak_alloc_gb, 2),
                }
                elapsed_total = round(
                    (t_g1 + (t_d0 - t_g0)) - req.submit_t, 4) if False else None
                result = {
                    "output_text": output_text,
                    "generation_stats": gen_stats,
                    "input_stats": p.input_stats,
                    "prompt_text": p.prompt_text,
                    "images_attached": p.images_count,
                    "truncated": truncated,
                    "generated_tokens": gen_tokens,
                    "last_token": last_tok,
                    "eos_ids": sorted(int(v) for v in eos_ids if v is not None),
                    "call_peak_vram_gb": call_peak_gb,
                    "batch_size": B,
                    "ttft_s": ttft,
                    "generate_s": round(gen_total, 4),
                    "h2d_s": round(t_h1 - t_h0, 6),
                    "vision_encoder_s": vision_s,
                }
                results.append((req, result))
            t_d1 = time.perf_counter()
            with self._stats_lock:
                self._batch_counter += 1
                batch_id = self._batch_counter
            batch_evt = {
                "schema": "perf_batch_14156/1",
                "event": "batch_execution",
                "runtime": "shared_batch",
                "batch_id": batch_id,
                "batch_size": B,
                "max_input_tokens": max_len,
                "limit": limit,
                "sessions": [r.prepared.meta["session_id"] for r in group],
                "h2d_s": round(t_h1 - t_h0, 6),
                "generate_s": round(t_g1 - t_g0, 4),
                "ttft_s": (round(timer.first_token_time - t_g0, 6)
                           if timer.first_token_time is not None else None),
                "vision_encoder_s": vision_s,
                "decode_text_s": round(t_d1 - t_d0, 6),
                "generated_tokens": [r[1]["generated_tokens"] for r in results],
                "peak_vram_gb": call_peak_gb,
                "batch_window_s": self.batch_window_s,
                "queue_wait_s": [round(batch_start - r.submit_t, 6)
                                 for r in group],
            }
            if self.collector is not None:
                self.collector.log(batch_evt)
            for i, (req, result) in enumerate(results):
                req.result = result
                result["batch_id"] = batch_id
                self._log_perf(req, result, batch_start=batch_start,
                               t_d0=t_d0, t_d1=t_d1, group=group, idx=i)
            with self._stats_lock:
                st = self._stats
                st["batch_executions"] += 1
                st["batch_size_sum"] += B
                st["batch_size_counts"][str(B)] = st["batch_size_counts"].get(str(B), 0) + 1
                st["generate_s_sum"] += (t_g1 - t_g0)
                st["generated_tokens_sum"] += sum(r[1]["generated_tokens"] for r in results)
                st["batches"].append({
                    "batch_size": B,
                    "max_input_tokens": max_len,
                    "limit": limit,
                    "sessions": [r.prepared.meta["session_id"] for r in group],
                    "generate_s": round(t_g1 - t_g0, 3),
                    "h2d_s": round(t_h1 - t_h0, 4),
                    "peak_vram_gb": call_peak_gb,
                    "generated_tokens": [r[1]["generated_tokens"] for r in results],
                })
        except Exception:
            raise

    def _log_perf(self, req: _PendingRequest, result: dict, *, batch_start: float,
                  t_d0: float, t_d1: float, group: list[_PendingRequest], idx: int):
        p = req.prepared
        meta = p.meta
        timing = p.timing
        queue_wait = round(batch_start - req.submit_t, 6)
        with self._stats_lock:
            self._stats["queue_wait_s_sum"] += queue_wait
        ttft = result["ttft_s"]
        gen_total = result["generate_s"]
        decode_s = (round(max(0.0, gen_total - ttft), 6)
                    if ttft is not None else None)
        req_start = meta.get("request_start_t") or req.submit_t
        end_t = time.perf_counter()
        elapsed_total = round(end_t - req_start, 4)
        record = {
            "schema": "perf_call_14156/1",
            "runtime": "shared_batch",
            "session_id": meta["session_id"],
            "kind": meta["kind"],
            "protocol_mode": meta["protocol_mode"],
            "call_index": meta["call_index"],
            "attempt": meta["attempt"],
            "start_t": req_start,
            "end_t": end_t,
            "elapsed_total_s": elapsed_total,
            "message_build_s": timing.get("message_build_s", 0.0),
            "chat_template_s": timing.get("chat_template_s", 0.0),
            "image_collect_s": timing.get("image_collect_s", 0.0),
            "processor_s": timing.get("processor_s", 0.0),
            "h2d_s": result["h2d_s"],
            "generate_s": gen_total,
            "ttft_s": ttft,
            "decode_s": decode_s,
            "vision_encoder_s": result["vision_encoder_s"],
            "decode_text_s": round(t_d1 - t_d0, 6),
            "generated_tokens": result["generated_tokens"],
            "decode_tokens_per_s": (
                round(result["generated_tokens"] / decode_s, 3)
                if decode_s and decode_s > 0 else None),
            "prefill_tokens_per_s_approx": (
                round(p.input_tokens / ttft, 1) if ttft and ttft > 0 else None),
            "input_tokens": p.input_tokens,
            "image_tokens": p.image_tokens,
            "images_attached": p.images_count,
            "n_messages": timing.get("n_messages"),
            "n_user_messages": timing.get("n_user_messages"),
            "n_assistant_messages": timing.get("n_assistant_messages"),
            "prompt_chars": timing.get("prompt_chars"),
            "history_text_chars": timing.get("history_text_chars"),
            "system_prompt_tokens": timing.get("system_prompt_tokens"),
            "prefix_repeat_tokens_est": (
                int(meta.get("prev_prompt_tokens") or 0)
                + int(meta.get("prev_generated_tokens") or 0)),
            "prefix_repeat_ratio_est": (
                round((int(meta.get("prev_prompt_tokens") or 0)
                       + int(meta.get("prev_generated_tokens") or 0))
                      / max(1, p.input_tokens), 4)
                if int(meta.get("prev_prompt_tokens") or 0) else 0.0),
            "previous_call_gap_s": meta.get("previous_call_gap_s"),
            "truncated": result["truncated"],
            "call_peak_vram_gb": result["call_peak_vram_gb"],
            "global_peak_vram_gb": round(self._global_peak_alloc_gb, 3),
            "allocated_after_gb": round(torch.cuda.memory_allocated() / 1e9, 3),
            "reserved_after_gb": round(torch.cuda.memory_reserved() / 1e9, 3),
            "batch_size": result["batch_size"],
            "batch_id": result.get("batch_id"),
            "batch_partners": [r.prepared.meta["session_id"]
                               for r in group if r is not req],
            "queue_wait_s": queue_wait,
            "model_load_s": self.model_load_s,
            "output_chars": len(result["output_text"]),
        }
        if self.collector is not None:
            self.collector.log(record)

    def stats(self) -> dict:
        with self._stats_lock:
            s = copy.deepcopy(self._stats)
        batches = s.pop("batches", [])
        s["batch_size_mean"] = (round(s["batch_size_sum"] / max(1, s["batch_executions"]), 3))
        s["decode_throughput_tokens_per_s"] = (
            round(s["generated_tokens_sum"] / max(1e-9, s["generate_s_sum"]), 3))
        s["batches_sample"] = batches[:20]
        s["batches_total_n"] = len(batches)
        return s

    def close(self):
        self._restore_image_loader()
        if self.unpadded_attention:
            _restore_unpadded_attention()
        if self._coordinator is not None:
            with self._cond:
                self._stop = True
                self._cond.notify_all()
            self._coordinator.join(timeout=5)
            self._coordinator = None


class SessionQwen3VLClient(Qwen3VLClient):
    """Per-session client sharing one SharedBackend; keeps original protocol."""

    def __init__(self, backend: SharedBackend, *, system_prompt: Optional[str],
                 max_new_tokens: int, session_id: str,
                 temperature: float = 0.0, do_sample: bool = False,
                 max_retries: int = 2):
        super().__init__(
            model_id=backend.model_id, revision=backend.revision,
            inference_mode=backend.inference_mode, dtype=backend.dtype_name,
            max_retries=max_retries, system_prompt=system_prompt,
            temperature=temperature, do_sample=do_sample,
            max_new_tokens=max_new_tokens, local_files_only=True)
        self._backend = backend
        self._session_id = session_id
        self._loaded = True
        self._model = None
        self._processor = backend.processor
        self._supports_thinking = backend.supports_thinking
        self._loaded_identity = copy.deepcopy(backend.loaded_identity)
        self._perf_kind = "investigation"
        self._perf_protocol_mode = "normal"
        self._prev_prompt_tokens = 0
        self._prev_generated_tokens = 0
        self._prev_call_end = None
        self._build_start = None
        self._last_build_s = 0.0
        self.last_prompt_text = None
        self.last_prompt_image_count = 0
        self.last_input_stats = None
        self.last_generation_stats = None
        self.model_load_s = backend.model_load_s

    def _ensure_loaded(self):
        return

    def reset(self):
        super().reset()
        self._prev_prompt_tokens = 0
        self._prev_generated_tokens = 0
        self._prev_call_end = None
        self._perf_kind = "investigation"
        self._perf_protocol_mode = "normal"

    def _build_messages(self, image_path, history):
        t0 = time.perf_counter()
        out = super()._build_messages(image_path, history)
        self._last_build_s = round(time.perf_counter() - t0, 6)
        return out

    def generate(self, image_path, history, protocol_mode: str = "normal"):
        self._perf_protocol_mode = protocol_mode
        self._perf_kind = "investigation"
        self._last_build_s = 0.0
        return super().generate(image_path, history,
                                protocol_mode=protocol_mode)

    def generate_independent_report(self, messages, max_new_tokens: int = 1024):
        old_kind, old_mode = self._perf_kind, self._perf_protocol_mode
        self._perf_kind = "synthesis"
        self._perf_protocol_mode = "synthesis"
        try:
            return super().generate_independent_report(
                messages, max_new_tokens=max_new_tokens)
        finally:
            self._perf_kind, self._perf_protocol_mode = old_kind, old_mode

    def _inference(self, messages, max_new_tokens: Optional[int] = None) -> str:
        limit = (self._max_new_tokens if max_new_tokens is None
                 else int(max_new_tokens))
        kind = self._perf_kind
        protocol_mode = self._perf_protocol_mode
        if kind == "investigation":
            self._call_index += 0  # parent already incremented
            attempt = sum(1 for e in self._call_log
                          if e.get("turn") == self._call_index)
        else:
            attempt = 0
        request_start = time.perf_counter()
        prev_prompt = self._prev_prompt_tokens
        prev_gen = self._prev_generated_tokens
        prev_gap = (round(request_start - self._prev_call_end, 4)
                    if self._prev_call_end else None)
        prepared = self._backend.prepare(
            messages, session_id=self._session_id, kind=kind,
            protocol_mode=protocol_mode, call_index=self._call_index,
            attempt=attempt, max_new_tokens=limit,
            meta_extra={
                "message_build_s": self._last_build_s,
                "prev_prompt_tokens": prev_prompt,
                "prev_generated_tokens": prev_gen,
                "previous_call_gap_s": prev_gap,
                "request_start_t": request_start,
            })
        self.last_prompt_text = prepared.prompt_text
        self.last_prompt_image_count = prepared.images_count
        self.last_input_stats = dict(prepared.input_stats)
        result = self._backend.submit(prepared)
        self.last_generation_stats = dict(result["generation_stats"])
        end_t = time.perf_counter()
        if kind == "investigation":
            self._prev_prompt_tokens = prepared.input_tokens
            self._prev_generated_tokens = result["generated_tokens"]
        self._prev_call_end = end_t
        return result["output_text"]


def build_optimized_session(mode: str, backend: SharedBackend, experts: dict,
                            logger, *, system_prompt: Optional[str],
                            session_id: str):
    from state_machine.controller import ForensicStateMachine
    from experts.capabilities import load_registry
    max_new = 2048 if mode == "deep" else 1024
    client = SessionQwen3VLClient(
        backend, system_prompt=system_prompt, max_new_tokens=max_new,
        session_id=session_id, temperature=0.0, do_sample=False)
    fsm = ForensicStateMachine(
        client, experts, logger, request_mode=mode,
        capability_registry=load_registry(),
        fast_real_guard=False,
        last_check=(mode == "deep"),
        candidate_exclusion=(mode == "deep"))
    return fsm, client


class SessionExpertProxy:
    """One session's view of a shared raw expert; serialized by a lock.

    Local experts keep their stateful maps in instance fields (`_last` for
    TruFor, `_last_map` for PIM).  The proxy snapshots them right after
    `analyze` and restores the snapshot for artifact/summary calls, so another
    session cannot overwrite this session's maps between calls.
    """

    def __init__(self, raw, lock, session_id: str, timings: list,
                 probe_cache: Optional[dict] = None):
        self._raw = raw
        self._lock = lock
        self._session_id = session_id
        self._timings = timings
        self._probe_cache = probe_cache
        self._snapshot_last = None
        self._snapshot_map = None
        self._layout: dict = {}
        self._source = getattr(raw, "source_name", "")

    @property
    def source_name(self):
        return getattr(self._raw, "source_name", "")

    @property
    def last_artifact_layout(self):
        return self._layout

    def __getattr__(self, name):
        return getattr(self._raw, name)

    def _tool(self) -> str:
        return ("probe" if self._source == "probe_dino_expert" else
                "trufor" if self._source == "trufor_expert" else
                "pim" if self._source == "pim_expert" else self._source)

    def _snapshot(self):
        if hasattr(self._raw, "_last"):
            self._snapshot_last = self._raw._last
        if hasattr(self._raw, "_last_map"):
            self._snapshot_map = self._raw._last_map

    def analyze(self, img):
        # Probe cached result (same payload as eval200 probe_cache)
        if (self._probe_cache is not None
                and self._source == "probe_dino_expert"
                and self._session_id in self._probe_cache):
            from experts.base import ExpertResult
            payload = self._probe_cache[self._session_id]
            ts = time.perf_counter()
            result = (payload if isinstance(payload, ExpertResult)
                      else ExpertResult(**payload))
            self._timings.append({
                "sample_id": self._session_id, "source": self._source,
                "tool": "probe",
                "elapsed_s": round(time.perf_counter() - ts, 6),
                "cached": True})
            return result
        with self._lock:
            ts = time.perf_counter()
            result = self._raw.analyze(img)
            elapsed = round(time.perf_counter() - ts, 4)
            self._snapshot()
            cached = False
            try:
                raw_timings = getattr(self._raw, "timings", None)
                if raw_timings and isinstance(raw_timings[-1], dict):
                    cached = bool(raw_timings[-1].get("cached"))
            except Exception:
                cached = False
            self._timings.append({
                "sample_id": self._session_id, "source": self._source,
                "tool": self._tool(), "elapsed_s": elapsed,
                "cached": cached})
            return result

    def _call_with_snapshot(self, method_name: str, *args, **kwargs):
        fn = getattr(self._raw, method_name, None)
        if not callable(fn):
            return None
        with self._lock:
            saved_last = getattr(self._raw, "_last", None)
            saved_map = getattr(self._raw, "_last_map", None)
            if self._source == "trufor_expert" and self._snapshot_last is not None:
                self._raw._last = self._snapshot_last
            if self._source == "pim_expert" and self._snapshot_map is not None:
                self._raw._last_map = self._snapshot_map
            try:
                out = fn(*args, **kwargs)
                layout = getattr(self._raw, "last_artifact_layout", None)
                if isinstance(layout, dict):
                    self._layout = copy.deepcopy(layout)
                return out
            finally:
                if hasattr(self._raw, "_last"):
                    self._raw._last = saved_last
                if hasattr(self._raw, "_last_map"):
                    self._raw._last_map = saved_map

    def render_artifacts(self, img):
        if self._source == "probe_dino_expert" and self._snapshot_last is None:
            # cached PROBE result has no artifacts; default is {}
            fn = getattr(self._raw, "render_artifacts", None)
            if callable(fn):
                with self._lock:
                    return fn(img)
            return {}
        return self._call_with_snapshot("render_artifacts", img) or {}

    def render_region_artifacts(self, *args, **kwargs):
        out = self._call_with_snapshot("render_region_artifacts", *args, **kwargs)
        return out if out is not None else ({}, {})

    def render_aligned_evidence(self, *args, **kwargs):
        out = self._call_with_snapshot("render_aligned_evidence", *args, **kwargs)
        return out if out is not None else ({}, {})

    def delivered_maps(self):
        out = self._call_with_snapshot("delivered_maps")
        return out or {}

    def region_summary(self, *args, **kwargs):
        out = self._call_with_snapshot("region_summary", *args, **kwargs)
        return out or {}


def wrap_raw_experts(raw_experts: dict, locks: dict, session_id: str,
                     timings: list, *, probe_cache: Optional[dict] = None,
                     locks_map: Optional[dict] = None) -> dict:
    out = {}
    for name, raw in raw_experts.items():
        lock = (locks_map or locks).get(name) or threading.RLock()
        out[name] = SessionExpertProxy(raw, lock, session_id, timings,
                                       probe_cache=probe_cache)
    return out
