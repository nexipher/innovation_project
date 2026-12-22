"""§14.160 session-level prefix/KV cache for the Transformers Qwen3-VL runtime.

This is an opt-in experimental client used by the deep single-stream prefix
cache arm.  It keeps one `DynamicCache` per session/client and, on each model
call, reuses only the exact multimodal-safe token prefix that is still present
in the cache.  Text tokens must match exactly; every image block covered by the
prefix must have identical token span, grid_thw and preprocessed pixel values.
Only the remaining suffix (including newly attached evidence images) is
forwarded, with explicit M-RoPE `position_ids` computed from the full prompt so
M-RoPE semantics are unchanged.  Generated tokens are cached as well, allowing
the next turn's appended assistant output to be reused when tokenization
matches.

No other session's state, generated text, verdict or expert evidence is reused;
`reset()` clears the cache at every new sample.  Decoding remains greedy with
the same EOS/max_new_tokens semantics as `Qwen3VLClient._inference`.
"""
from __future__ import annotations

import hashlib
import time
from typing import Optional

import torch

from mllm.perf_profile import FirstTokenTimer, ProfiledQwen3VLClient


def _sha16_tensor(t: torch.Tensor) -> str:
    b = t.detach().cpu().contiguous()
    if b.dtype in (torch.bfloat16, torch.float16):
        b = b.view(torch.uint16)
    import numpy as np
    return hashlib.sha256(np.ascontiguousarray(b.numpy()).tobytes()).hexdigest()[:16]


def image_blocks_from_inputs(input_ids: torch.Tensor,
                             image_grid_thw: Optional[torch.Tensor],
                             image_token_id: int,
                             merge_size: int = 2,
                             pixel_values: Optional[torch.Tensor] = None):
    """Locate image-token runs and map them to image_grid_thw / pixel rows.

    Qwen3-VL expands each image to ``prod(grid_thw) // merge_size**2`` copies
    of ``image_token_id``; ``pixel_values`` has ``prod(grid_thw)`` rows per
    image (patch patches), in the same image order.
    """
    ids = input_ids[0].tolist()
    runs = []
    i = 0
    while i < len(ids):
        if ids[i] == image_token_id:
            j = i
            while j < len(ids) and ids[j] == image_token_id:
                j += 1
            runs.append((i, j))
            i = j
        else:
            i += 1
    grids = (image_grid_thw.tolist() if image_grid_thw is not None else [])
    if len(runs) != len(grids):
        raise ValueError(f"image token runs {len(runs)} != image_grid_thw {len(grids)}")
    blocks = []
    off = 0
    for (start, end), grid in zip(runs, grids):
        patches = 1
        for x in grid:
            patches *= int(x)
        tokens = patches // (merge_size * merge_size)
        if end - start != tokens:
            raise ValueError(
                f"image token run {end - start} != expected {tokens} for grid {grid}")
        blocks.append({
            "start": start, "end": end, "grid": [int(x) for x in grid],
            "p0": off, "p1": off + patches, "tokens": tokens,
        })
        off += patches
    if pixel_values is not None and blocks:
        total_rows = sum(b["p1"] - b["p0"] for b in blocks)
        if total_rows != int(pixel_values.shape[0]):
            raise ValueError(
                f"pixel_values rows {pixel_values.shape[0]} != {total_rows}")
    return blocks


def safe_prefix_length(cached_ids, cached_blocks, cached_pixel_values,
                       new_ids, new_blocks, new_pixel_values):
    """Longest reusable prefix given exact token + multimodal image equality."""
    n = min(len(cached_ids), len(new_ids))
    i = 0
    while i < n and cached_ids[i] == new_ids[i]:
        i += 1
    safe = i
    new_by_start = {b["start"]: b for b in new_blocks}
    for b in cached_blocks:
        if b["start"] >= safe:
            break
        nb = new_by_start.get(b["start"])
        ok = bool(
            nb is not None and nb["end"] == b["end"]
            and nb["grid"] == b["grid"]
            and nb["tokens"] == b["tokens"])
        if ok and cached_pixel_values is not None and new_pixel_values is not None:
            cp = cached_pixel_values[b["p0"]:b["p1"]]
            npv = new_pixel_values[nb["p0"]:nb["p1"]]
            ok = bool(cp.shape == npv.shape and torch.equal(cp, npv))
        elif cached_pixel_values is not None or new_pixel_values is not None:
            ok = False
        if not ok or b["end"] > safe:
            # Do not reuse a partial image block, and never cross a changed image.
            safe = min(safe, b["start"])
            break
    return safe


class PrefixCachedProfiledQwen3VLClient(ProfiledQwen3VLClient):
    """Opt-in §14.160 single-stream prefix-cache client (Transformers)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._pc_cache = None
        self._pc_ids = []
        self._pc_blocks = []
        self._pc_pixel_values = None
        self._pc_kv_bytes_per_token = self._estimate_kv_bytes_per_token()

    def _estimate_kv_bytes_per_token(self) -> int:
        try:
            cfg = self._model.config.text_config
            head_dim = getattr(cfg, "head_dim", None) or (
                cfg.hidden_size // cfg.num_attention_heads)
            layers = cfg.num_hidden_layers
            kv_heads = cfg.num_key_value_heads
            # K and V, BF16 (2 bytes), all layers
            return int(2 * layers * kv_heads * head_dim * 2)
        except Exception:  # noqa: BLE001
            return 147456

    def _clear_prefix_cache(self):
        self._pc_cache = None
        self._pc_ids = []
        self._pc_blocks = []
        self._pc_pixel_values = None

    def reset(self):
        self._clear_prefix_cache()
        super().reset()

    def _inference(self, messages, max_new_tokens: Optional[int] = None) -> str:
        limit = (self._max_new_tokens if max_new_tokens is None
                 else int(max_new_tokens))
        started = time.perf_counter()
        template_kwargs = {}
        if self._supports_thinking:
            template_kwargs["enable_thinking"] = (self._inference_mode == "thinking")
        t0 = time.perf_counter()
        text = self._processor.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True, **template_kwargs)
        t_template = time.perf_counter()
        self.last_prompt_text = text
        images = self._collect_images(messages)
        self.last_prompt_image_count = len(images)
        t_img = time.perf_counter()
        inputs_cpu = self._processor(text=[text], images=images if images else None,
                                     return_tensors="pt")
        t_proc = time.perf_counter()
        full_ids = inputs_cpu["input_ids"]
        input_tokens = int(full_ids.shape[1])
        image_token_id = int(self._model.config.image_token_id)
        image_tokens = int((full_ids == image_token_id).sum())
        self.last_input_stats = {
            "input_tokens": input_tokens,
            "image_tokens": image_tokens,
            "pil_images_attached": len(images),
        }
        full_grid = inputs_cpu.get("image_grid_thw")
        full_pv = inputs_cpu.get("pixel_values")
        full_mm = inputs_cpu.get("mm_token_type_ids")
        merge_size = int(getattr(self._model.config.vision_config,
                                 "spatial_merge_size", 2) or 2)
        blocks = image_blocks_from_inputs(
            full_ids, full_grid, image_token_id, merge_size=merge_size,
            pixel_values=full_pv)
        full_ids_list = full_ids[0].tolist()

        # Longest multimodal-safe prefix present in this client's prior cache.
        cache = self._pc_cache
        cache_before = int(cache.get_seq_length()) if cache is not None else 0
        prefix = 0
        if cache is not None and self._pc_ids:
            prefix = safe_prefix_length(
                self._pc_ids, self._pc_blocks, self._pc_pixel_values,
                full_ids_list, blocks, full_pv)
            if prefix > cache_before:
                prefix = cache_before
            if prefix < cache_before:
                cache.crop(prefix)
            # cached metadata is truncated to the retained prefix
            self._pc_blocks = [b for b in self._pc_blocks if b["end"] <= prefix]
            self._pc_ids = self._pc_ids[:prefix]
        else:
            prefix = 0
        if prefix == 0:
            cache = None

        # Full-sequence M-RoPE positions (identical semantics to the original
        # full forward); only the suffix is passed to the model.
        position_ids, rope_deltas = self._model.model.get_rope_index(
            input_ids=full_ids, image_grid_thw=full_grid,
            mm_token_type_ids=full_mm, attention_mask=inputs_cpu["attention_mask"])
        suffix_ids = full_ids[:, prefix:]
        suffix_mm = full_mm[:, prefix:] if full_mm is not None else None
        suffix_pos = position_ids[:, :, prefix:]
        keep_blocks = [b for b in blocks if b["start"] >= prefix]
        if any(b["start"] < prefix < b["end"] for b in blocks):
            raise RuntimeError("prefix cuts through an image block")
        if keep_blocks:
            suffix_pv = torch.cat(
                [full_pv[b["p0"]:b["p1"]] for b in keep_blocks], dim=0)
            suffix_grid = torch.tensor(
                [b["grid"] for b in keep_blocks], dtype=torch.long)
        else:
            suffix_pv = None
            suffix_grid = None

        if torch.cuda.is_available():
            self._global_peak_alloc_gb = max(
                self._global_peak_alloc_gb,
                torch.cuda.max_memory_allocated() / 1e9)
            torch.cuda.reset_peak_memory_stats()
        t_cuda0 = time.perf_counter()
        full_attn_gpu = inputs_cpu["attention_mask"].to("cuda")
        suffix_ids_gpu = suffix_ids.to("cuda")
        suffix_pos_gpu = suffix_pos.to("cuda")
        suffix_mm_gpu = suffix_mm.to("cuda") if suffix_mm is not None else None
        suffix_pv_gpu = suffix_pv.to("cuda") if suffix_pv is not None else None
        suffix_grid_gpu = suffix_grid.to("cuda") if suffix_grid is not None else None
        torch.cuda.synchronize()
        t_cuda = time.perf_counter()

        eos = getattr(getattr(self._model, "generation_config", None),
                      "eos_token_id", None)
        eos_ids = set(eos if isinstance(eos, (list, tuple)) else [eos])
        generated_ids = []
        self._perf_events = []
        torch.cuda.synchronize()
        t_gen0 = time.perf_counter()
        with torch.no_grad():
            fwd_kwargs = {
                "input_ids": suffix_ids_gpu,
                "attention_mask": full_attn_gpu,
                "position_ids": suffix_pos_gpu,
                "past_key_values": cache,
                "use_cache": True,
                "pixel_values": suffix_pv_gpu,
                "image_grid_thw": suffix_grid_gpu,
            }
            if suffix_mm_gpu is not None:
                fwd_kwargs["mm_token_type_ids"] = suffix_mm_gpu
            out = self._model(**fwd_kwargs)
            cache = out.past_key_values
            next_id = int(torch.argmax(out.logits[0, -1, :]).item())
            torch.cuda.synchronize()
            first_token_time = time.perf_counter()
            generated_ids.append(next_id)
            full_len = input_tokens
            delta = int(position_ids.max().item()) + 1 - full_len
            while len(generated_ids) < limit and generated_ids[-1] not in eos_ids:
                tok = generated_ids[-1]
                step_pos_idx = full_len + delta + (len(generated_ids) - 1)
                step_pos = torch.full(
                    (3, 1, 1), step_pos_idx, dtype=torch.long, device="cuda")
                step_attn = torch.ones(
                    (1, full_len + len(generated_ids)),
                    dtype=torch.long, device="cuda")
                out = self._model(
                    input_ids=torch.tensor([[tok]], dtype=torch.long, device="cuda"),
                    attention_mask=step_attn,
                    position_ids=step_pos,
                    past_key_values=cache,
                    use_cache=True,
                )
                cache = out.past_key_values
                generated_ids.append(int(torch.argmax(out.logits[0, -1, :]).item()))
            torch.cuda.synchronize()
            t_gen1 = time.perf_counter()

        vision_s = None
        vision_calls = len(self._perf_events)
        if self._perf_events:
            try:
                vision_ms = sum(a.elapsed_time(b) for a, b in self._perf_events
                                if a.query() and b.query())
                vision_s = round(vision_ms / 1000.0, 6)
            except Exception:  # noqa: BLE001
                vision_s = None
        generated_tokens = len(generated_ids)
        last_token = generated_ids[-1] if generated_ids else None
        truncated = bool(generated_tokens >= limit and last_token not in eos_ids)
        call_peak_gb = round(torch.cuda.max_memory_allocated() / 1e9, 3)
        self._global_peak_alloc_gb = max(self._global_peak_alloc_gb, call_peak_gb)
        cache_seq_after = int(cache.get_seq_length()) if cache is not None else 0
        # Cache contains full prompt + generated tokens except the last sampled
        # token (which has not been forwarded yet).
        cached_generated = generated_ids[:-1]
        self._pc_cache = cache
        self._pc_ids = full_ids_list + [int(x) for x in cached_generated]
        self._pc_blocks = blocks
        self._pc_pixel_values = full_pv
        if len(self._pc_ids) != cache_seq_after:
            # Defensive repair; should not happen for greedy decode semantics.
            self._pc_ids = self._pc_ids[:cache_seq_after]
        self.last_generation_stats = {
            "generated_tokens": generated_tokens,
            "prompt_tokens": input_tokens,
            "max_new_tokens": limit,
            "truncated": truncated,
            "last_token": last_token,
            "eos": sorted(int(v) for v in eos_ids if v is not None),
            "peak_vram_gb": round(self._global_peak_alloc_gb, 2),
        }
        t_dec0 = time.perf_counter()
        output = self._processor.decode(
            torch.tensor(generated_ids, dtype=torch.long),
            skip_special_tokens=True).strip()
        t_dec1 = time.perf_counter()
        if self._system_prompt_tokens is None and self._system_prompt:
            try:
                self._system_prompt_tokens = len(
                    self._processor.tokenizer.encode(
                        self._system_prompt, add_special_tokens=False))
            except Exception:  # noqa: BLE001
                self._system_prompt_tokens = None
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
        ttft = round(first_token_time - t_gen0, 6)
        gen_total = t_gen1 - t_gen0
        decode_s = round(max(0.0, gen_total - ttft), 6)
        decode_rate = (round(generated_tokens / decode_s, 3)
                       if decode_s and decode_s > 0 else None)
        repeat_prefix = self._prev_prompt_tokens + self._prev_generated_tokens
        repeat_ratio = (round(repeat_prefix / max(1, input_tokens), 4)
                        if self._prev_prompt_tokens else 0.0)
        attempt = sum(1 for e in self._call_log
                      if e.get("turn") == self._call_index)
        input_hashes = {
            "prompt_sha16": hashlib.sha256(text.encode("utf-8")).hexdigest()[:16],
            "input_ids_sha16": _sha16_tensor(full_ids),
            "pixel_values_sha16": (_sha16_tensor(full_pv) if full_pv is not None else None),
            "image_grid_thw_sha16": (_sha16_tensor(full_grid) if full_grid is not None else None),
            "mm_token_type_ids_sha16": (_sha16_tensor(full_mm) if full_mm is not None else None),
        }
        record = {
            "schema": "perf_call_14156/1",
            "session_id": self.perf_session_id,
            "kind": self._perf_kind,
            "protocol_mode": self._perf_protocol_mode,
            "call_index": self._call_index,
            "attempt": attempt,
            "start_t": started,
            "end_t": t_dec1,
            "elapsed_total_s": round(t_dec1 - started, 4),
            "message_build_s": round(t0 - started, 6),
            "chat_template_s": round(t_template - t0, 6),
            "image_collect_s": round(t_img - t_template, 6),
            "processor_s": round(t_proc - t_img, 6),
            "h2d_s": round(t_cuda - t_cuda0, 6),
            "generate_s": round(t_gen1 - t_gen0, 4),
            "ttft_s": ttft,
            "decode_s": decode_s,
            "vision_encoder_s": vision_s,
            "vision_encoder_calls": vision_calls,
            "decode_text_s": round(t_dec1 - t_dec0, 6),
            "generated_tokens": generated_tokens,
            "decode_tokens_per_s": decode_rate,
            "prefill_tokens_per_s_approx": (
                round(input_tokens / ttft, 1) if ttft and ttft > 0 else None),
            "input_tokens": input_tokens,
            "image_tokens": image_tokens,
            "images_attached": len(images),
            "n_messages": len(messages),
            "n_user_messages": n_user,
            "n_assistant_messages": n_assistant,
            "prompt_chars": len(text),
            "history_text_chars": history_text_chars,
            "system_prompt_tokens": self._system_prompt_tokens,
            "prefix_repeat_tokens_est": repeat_prefix,
            "prefix_repeat_ratio_est": repeat_ratio,
            "prefix_cache_enabled": True,
            "prefix_cache_reused_tokens": int(prefix),
            "prefix_cache_recomputed_tokens": int(input_tokens - prefix),
            "prefix_cache_hit_ratio": round(prefix / max(1, input_tokens), 4),
            "prefix_cache_cache_seq_before": cache_before,
            "prefix_cache_cache_seq_after": cache_seq_after,
            "prefix_cache_cropped_tokens": int(max(0, cache_before - prefix)),
            "prefix_cache_suffix_tokens": int(input_tokens - prefix),
            "prefix_cache_new_image_blocks": len(keep_blocks),
            "prefix_cache_kv_bytes_per_token": self._pc_kv_bytes_per_token,
            "prefix_cache_kv_est_gb": round(
                cache_seq_after * self._pc_kv_bytes_per_token / 1e9, 3),
            "input_hashes": input_hashes,
            "previous_call_gap_s": (round(started - self._prev_call_end, 4)
                                    if self._prev_call_end else None),
            "truncated": truncated,
            "call_peak_vram_gb": call_peak_gb,
            "global_peak_vram_gb": round(self._global_peak_alloc_gb, 3),
            "allocated_after_gb": round(torch.cuda.memory_allocated() / 1e9, 3),
            "reserved_after_gb": round(torch.cuda.memory_reserved() / 1e9, 3),
            "batch_size": 1,
            "queue_wait_s": 0.0,
            "model_load_s": self.model_load_s,
            "output_chars": len(output),
        }
        if self.perf_collector is not None:
            self.perf_collector.log(record)
        if self._perf_kind == "investigation":
            self._prev_prompt_tokens = input_tokens
            self._prev_generated_tokens = generated_tokens
        self._prev_call_end = t_dec1
        return output
