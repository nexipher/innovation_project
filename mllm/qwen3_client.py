"""
Qwen3-VL-8B client (the g8 generation's judge).

Same protocol as `QwenVLClient` — the message builder, the format-correction
loop and `ask()` are inherited unchanged, because the *protocol* is what the
controller depends on and it must not change with the model.  What differs is
the model class, the processor, and the fact that the weights are pinned:

    Instruct: Qwen/Qwen3-VL-8B-Instruct
              revision 0c351dd01ed87e9c1b53cbc748cba10e6187ff3b
    Thinking: Qwen/Qwen3-VL-8B-Thinking
              revision 92f3c4b4feadd3a016ef468d103bb5f58b2a2c6b
    licence:  apache-2.0 (stated by the model card)

The Thinking checkpoint has no `enable_thinking` switch: its chat template
always opens `<think>` and the model emits reasoning followed by `</think>`.
The client therefore detects two template styles, `switch` and `always`, and
returns only the post-`</think>` formal answer to the controller.  The full
thinking text and per-call token/VRAM statistics stay in `call_log()` for the
batch metadata.

Two things this client refuses to do quietly:

  * **claim an inference mode it could not set.**  Thinking / non-thinking is a
    chat-template switch; if the template has no such switch, asking for
    "thinking" raises instead of silently running non-thinking and recording
    the wrong mode in the batch's `VERSIONS.json`.
  * **report weights without saying how it knows.**  The revision pin is the
    content identity (the hub resolves it to the exact bytes); the per-shard
    sizes and the index digest are recorded for free at load time, and a full
    digest is available on demand rather than assumed.
"""

from __future__ import annotations

import hashlib
import json
import os
import random
import re
import time
from collections import Counter
from typing import List, Optional

import torch

from .qwen_client import QwenVLClient

MODEL_ID = "Qwen/Qwen3-VL-8B-Instruct"
# Pinned by the user on 2026-10-15.  A revision is a content address: the hub
# serves exactly this commit's files, so "which weights produced this batch?"
# has an answer that does not depend on the model's name.
MODEL_REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
MODEL_ID_THINKING = "Qwen/Qwen3-VL-8B-Thinking"
MODEL_REVISION_THINKING = "92f3c4b4feadd3a016ef468d103bb5f58b2a2c6b"
MODEL_LICENCE = "apache-2.0"
MODEL_VARIANTS = {
    "instruct": (MODEL_ID, MODEL_REVISION),
    "thinking": (MODEL_ID_THINKING, MODEL_REVISION_THINKING),
}

INFERENCE_MODES = ("thinking", "non-thinking")


def thinking_template_style(template: str) -> str:
    """`switch` (enable_thinking), `always` (official Thinking), or `none`."""
    if "enable_thinking" in template:
        return "switch"
    if "<think>" in template or "</think>" in template:
        return "always"
    return "none"


def split_thinking_answer(full_text: str, inference_mode: str):
    """Return (thinking_text, formal_answer) from one decoded generation.

    Thinking checkpoints emit reasoning followed by ``</think>`` and then the
    formal answer.  Without that marker the formal answer never started (most
    likely truncation), so the caller gets an empty answer and the normal
    format-retry path can respond.
    """
    if inference_mode != "thinking":
        return "", full_text.strip()
    marker = re.search(r"</think\s*>", full_text or "", re.I)
    if not marker:
        return (full_text or "").strip(), ""
    thinking = (full_text or "")[:marker.start()].strip()
    thinking = re.sub(r"^<think\s*>", "", thinking, flags=re.I).strip()
    return thinking, (full_text or "")[marker.end():].strip()


def repetition_diagnostics(text: str) -> dict:
    """Cheap post-hoc repetition/loop diagnostic; no generation penalty."""
    text = text or ""
    segments = [part.strip() for part in re.split(r"(?<=[。！？!?\n])", text)
                if len(part.strip()) >= 20]
    counts = Counter(segments)
    repeated = {segment: count for segment, count in counts.items()
                if count > 1}
    max_count = max(counts.values(), default=0)
    repeated_chars = sum(len(segment) * (count - 1)
                         for segment, count in repeated.items())
    return {
        "segment_count": len(segments),
        "max_segment_repeat": max_count,
        "repeated_segment_kinds": len(repeated),
        "repeated_chars": repeated_chars,
        "suspected": bool(max_count >= 3 or repeated_chars >= 500),
    }


class GenerationMonitor:
    """Progress logging and hard per-sample deadline for one generate call."""

    def __init__(self, prompt_tokens: int, deadline: Optional[float],
                 callback, think_end_id: Optional[int], interval: int = 1024):
        self.prompt_tokens = prompt_tokens
        self.deadline = deadline
        self.callback = callback
        self.think_end_id = think_end_id
        self.interval = interval
        self.next_log = interval
        self.started = time.monotonic()
        self.phase = "thinking"
        self.timed_out = False
        self.last_logged = 0

    def _emit(self, generated: int, event: str = "progress") -> None:
        elapsed = max(1e-9, time.monotonic() - self.started)
        self.callback({
            "event": event,
            "generated_tokens": int(generated),
            "elapsed_s": round(elapsed, 3),
            "tokens_per_s": round(generated / elapsed, 2),
            "phase": self.phase,
            "timed_out": bool(self.timed_out),
        })

    def __call__(self, input_ids, scores, **kwargs):
        generated = int(input_ids.shape[1]) - self.prompt_tokens
        if generated > 0 and self.think_end_id is not None:
            if int(input_ids[0, -1]) == int(self.think_end_id):
                self.phase = "formal"
        while generated >= self.next_log:
            self._emit(generated)
            self.last_logged = generated
            self.next_log += self.interval
        if self.deadline is not None and time.monotonic() >= self.deadline:
            self.timed_out = True
            self._emit(generated, "timeout")
            return True
        return False


class Qwen3VLClient(QwenVLClient):
    """Qwen3-VL-8B Instruct or Thinking, loaded by pinned revision."""

    def __init__(self,
                 model_id: Optional[str] = None,
                 revision: Optional[str] = None,
                 inference_mode: str = "non-thinking",
                 dtype: str = "bfloat16",
                 max_retries: int = 2,
                 system_prompt: Optional[str] = None,
                 adapter_path: Optional[str] = None,
                 temperature: float = 0.1,
                 do_sample: bool = True,
                 max_new_tokens: int = 1024,
                 local_files_only: bool = False,
                 model_variant: str = "instruct",
                 top_p: Optional[float] = None,
                 top_k: Optional[int] = None,
                 repetition_penalty: float = 1.0,
                 presence_penalty: float = 0.0,
                 seed: Optional[int] = None):
        super().__init__(max_retries=max_retries, system_prompt=system_prompt,
                         adapter_path=adapter_path)
        if inference_mode not in INFERENCE_MODES:
            raise ValueError(
                f"inference_mode 必须是 {INFERENCE_MODES} 之一，收到 {inference_mode!r}")
        if model_variant not in MODEL_VARIANTS:
            raise ValueError(
                f"model_variant 必须是 {tuple(MODEL_VARIANTS)} 之一，"
                f"收到 {model_variant!r}")
        variant_id, variant_revision = MODEL_VARIANTS[model_variant]
        self._model_id = model_id or variant_id
        self._source_model_id = (
            variant_id if (self._model_id == variant_id
                          or os.path.isdir(self._model_id))
            else self._model_id)
        self._revision = revision or variant_revision
        self._model_variant = model_variant
        self._inference_mode = inference_mode
        self._dtype_name = dtype
        self._temperature = temperature
        self._do_sample = do_sample
        self._max_new_tokens = max_new_tokens
        self._top_p = top_p
        self._top_k = top_k
        self._repetition_penalty = repetition_penalty
        self._presence_penalty = presence_penalty
        self._seed = seed
        self._local_files_only = local_files_only
        self._supports_thinking = None      # decided from the real template
        self._thinking_template_style: Optional[str] = None
        self._loaded_identity: Optional[dict] = None
        # What the model actually received on the last call — the mechanical
        # form of "the picture entered the input" (a path in a message is not).
        self.last_input_stats: Optional[dict] = None
        self.last_generation_stats: Optional[dict] = None
        self.last_inference_status: Optional[str] = None
        self.active_sample_id: Optional[str] = None
        self.progress_log_path: Optional[str] = None
        self._sample_started_at: Optional[float] = None
        self._sample_deadline: Optional[float] = None
        self._current_attempt: Optional[int] = None
        self.sample_timed_out = False
        self.inference_failed = False

    def begin_sample(self, sample_id: str, timeout_s: float = 1200.0,
                     progress_log_path: Optional[str] = None) -> None:
        """Start the wall-clock budget covering all turns and retries."""
        self.active_sample_id = str(sample_id)
        self._sample_started_at = time.monotonic()
        self._sample_deadline = self._sample_started_at + float(timeout_s)
        self.sample_timed_out = False
        self.inference_failed = False
        self.progress_log_path = (str(progress_log_path)
                                  if progress_log_path else None)
        if self._seed is not None:
            random.seed(self._seed)
            torch.manual_seed(self._seed)
            if torch.cuda.is_available():
                torch.cuda.manual_seed_all(self._seed)

    def end_sample(self) -> None:
        self._sample_started_at = None
        self._sample_deadline = None

    def _log_progress(self, event: dict) -> None:
        if not self.progress_log_path:
            return
        payload = {
            "sample_id": self.active_sample_id,
            "model_turn": self._call_index,
            "attempt": self._current_attempt,
            **event,
        }
        try:
            with open(self.progress_log_path, "a", encoding="utf-8") as handle:
                handle.write(json.dumps(payload, ensure_ascii=False) + "\n")
                handle.flush()
        except OSError:
            # Logging must never break the forensic session.
            pass

    # ------------------------------------------------------------------
    # Identity
    # ------------------------------------------------------------------

    @property
    def model_id(self) -> str:
        return self._model_id

    @property
    def revision(self) -> str:
        return self._revision

    @property
    def inference_mode(self) -> str:
        return self._inference_mode

    @property
    def model_variant(self) -> str:
        return self._model_variant

    def template_supports_thinking(self) -> Optional[bool]:
        """Whether the loaded template supports thinking (None: not loaded)."""
        return self._supports_thinking

    @property
    def thinking_template_style(self) -> Optional[str]:
        """`switch` (enable_thinking), `always` (official Thinking), or `none`."""
        return self._thinking_template_style

    def identity(self) -> dict:
        """
        What to write into a batch's `VERSIONS.json`.

        `weights_sha256` is deliberately absent until `hash_weights()` is asked
        for: a 17.5 GB digest costs real time, and a *missing* field is honest
        where a stale or partial one is not.
        """
        identity = {
            "name": self.name,
            "checkpoint": self._source_model_id,
            "revision": self._revision,
            "model_variant": self._model_variant,
            "licence": MODEL_LICENCE,
            "dtype": self._dtype_name,
            "inference_mode": self._inference_mode,
            "thinking_supported_by_template": self._supports_thinking,
            "thinking_template_style": self._thinking_template_style,
            "generation": {
                "temperature": self._temperature,
                "do_sample": self._do_sample,
                "max_new_tokens": self._max_new_tokens,
                "top_p": self._top_p,
                "top_k": self._top_k,
                "repetition_penalty": self._repetition_penalty,
                "presence_penalty": self._presence_penalty,
                "seed": self._seed,
            },
        }
        if self._model_id != self._source_model_id:
            identity["local_path"] = self._model_id
        if self._loaded_identity:
            identity.update(self._loaded_identity)
        return identity

    def hash_weights(self) -> dict:
        """
        Full digest of the weight shards, streamed once.

        ~17.5 GB of reads; call it when the digest is actually being recorded
        (smoke report, batch VERSIONS), not on every session.
        """
        self._ensure_loaded()
        snap = self._snapshot_dir()
        digest = hashlib.sha256()
        files = []
        for name in sorted(os.listdir(snap)):
            if not name.endswith(".safetensors"):
                continue
            path = os.path.join(snap, name)
            size = os.path.getsize(path)
            digest.update(name.encode())
            digest.update(str(size).encode())
            with open(path, "rb") as handle:
                for chunk in iter(lambda: handle.read(1 << 22), b""):
                    digest.update(chunk)
            files.append({"name": name, "bytes": size})
        return {"weights_sha256": digest.hexdigest()[:16],
                "weights_files": files,
                "weights_bytes": sum(f["bytes"] for f in files)}

    def _snapshot_dir(self) -> str:
        """Where the pinned revision actually landed on disk."""
        if os.path.isdir(self._model_id):
            return os.path.abspath(self._model_id)
        from huggingface_hub import snapshot_download

        return snapshot_download(self._model_id, revision=self._revision,
                                 local_files_only=True)

    def _pretrained_kwargs(self) -> dict:
        """Local directories do not need (and may reject) a hub revision."""
        if os.path.isdir(self._model_id):
            return {"local_files_only": True}
        return {"revision": self._revision,
                "local_files_only": self._local_files_only}

    # ------------------------------------------------------------------
    # Loading
    # ------------------------------------------------------------------

    def _ensure_loaded(self):
        if self._loaded:
            return
        if not torch.cuda.is_available():
            raise RuntimeError(
                "Qwen3VLClient requires CUDA.  CPU 协议验证请用 MockMLLMClient"
                "（scripts/g8_smoke.py --client mock）。")

        from transformers import Qwen3VLForConditionalGeneration, Qwen3VLProcessor

        print(f"[Qwen3VLClient] Loading {self._model_id}@{self._revision[:8]} "
              f"({self._dtype_name}, mode={self._inference_mode})...")
        t0 = time.time()

        dtype = {"bfloat16": torch.bfloat16, "float16": torch.float16}[self._dtype_name]
        load_kwargs = self._pretrained_kwargs()
        self._processor = Qwen3VLProcessor.from_pretrained(
            self._model_id, **load_kwargs)
        self._model = Qwen3VLForConditionalGeneration.from_pretrained(
            self._model_id, **load_kwargs,
            # `dtype=`, not `torch_dtype=`: transformers 5.x keeps the old name
            # only for backward compatibility and warns on every load.
            dtype=dtype, device_map="auto")
        if self._adapter_path:
            from peft import PeftModel

            self._model = PeftModel.from_pretrained(self._model, self._adapter_path)
        self._model.eval()

        # Does the template actually have the switch we are about to claim?
        template = (getattr(self._processor, "chat_template", None)
                    or getattr(self._processor.tokenizer, "chat_template", "") or "")
        self._thinking_template_style = thinking_template_style(template)
        self._supports_thinking = self._thinking_template_style != "none"
        if (self._inference_mode == "thinking"
                and self._thinking_template_style == "none"):
            raise RuntimeError(
                "inference_mode=thinking 但该模板没有 enable_thinking/<think>："
                "要么换模板，要么改用 non-thinking——不记录一个没真正设上的模式。")
        if (self._thinking_template_style == "always"
                and self._inference_mode != "thinking"):
            raise RuntimeError(
                "该 Thinking 权重模板总是开启 <think>，不能标记为 non-thinking；"
                "请用 inference_mode=thinking。")

        snapshot = self._snapshot_dir()
        index = os.path.join(snapshot, "model.safetensors.index.json")
        index_digest = None
        if os.path.exists(index):
            with open(index, "rb") as handle:
                index_digest = hashlib.sha256(handle.read()).hexdigest()[:16]
        shards = sorted(name for name in os.listdir(snapshot)
                        if name.endswith(".safetensors"))
        elapsed = time.time() - t0
        vram = torch.cuda.max_memory_allocated() / 1e9
        self._loaded_identity = {
            "snapshot": snapshot,
            "shards": shards,
            "shard_bytes": sum(os.path.getsize(os.path.join(snapshot, name))
                               for name in shards),
            "index_sha256": index_digest,
            "local_files_only": (self._local_files_only
                                  or os.path.isdir(self._model_id)),
            "thinking_template_style": self._thinking_template_style,
            "peak_vram_gb": round(vram, 2),
        }
        print(f"[Qwen3VLClient] Loaded in {elapsed:.1f}s｜峰值显存 {vram:.2f} GB｜"
              f"thinking 模板支持：{self._supports_thinking}"
              f"（{self._thinking_template_style}）")
        self._loaded = True

    # ------------------------------------------------------------------
    # Inference
    # ------------------------------------------------------------------

    def _inference(self, messages: List[dict]) -> str:
        self.last_generation_stats = None
        self.last_inference_status = "ok"
        now = time.monotonic()
        if self._sample_deadline is not None and now >= self._sample_deadline:
            self.sample_timed_out = True
            self.last_inference_status = "timeout"
            self.last_generation_stats = {
                "generated_tokens": 0, "prompt_tokens": None,
                "thinking_chars": 0, "final_chars": 0,
                "thinking_text": "", "final_answer": "",
                "truncated": False, "thinking_truncated": False,
                "thinking_unclosed": False, "timed_out": True,
                "peak_vram_gb": round(
                    torch.cuda.max_memory_allocated() / 1e9, 2),
                "repetition": repetition_diagnostics(""),
            }
            self._log_progress({
                "event": "timeout_before_call", "generated_tokens": 0,
                "elapsed_s": 0, "tokens_per_s": 0, "phase": "thinking",
                "timed_out": True,
            })
            return ""
        template_kwargs = {}
        if self._thinking_template_style == "switch":
            template_kwargs["enable_thinking"] = (
                self._inference_mode == "thinking")
        text = self._processor.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True, **template_kwargs)
        # 阶段 4.6：这次调用到底发了什么（原文 + 图像数进调用日志）。
        self.last_prompt_text = text

        images = self._collect_images(messages)
        self.last_prompt_image_count = len(images)
        inputs = self._processor(text=[text],
                                 images=images if images else None,
                                 return_tensors="pt").to("cuda")
        input_ids = inputs["input_ids"]
        # Count the image placeholder tokens: if the processor dropped the
        # picture, this is 0 and the smoke says so instead of guessing.
        image_token_id = getattr(getattr(self._model, "config", None),
                                 "image_token_id", None)
        image_tokens = (int((input_ids == image_token_id).sum())
                        if image_token_id is not None else None)
        self.last_input_stats = {
            "input_tokens": int(input_ids.shape[1]),
            "image_tokens": image_tokens,
            "pil_images_attached": len(images),
        }
        prompt_tokens = int(inputs["input_ids"].shape[1])
        think_end_id = None
        if self._inference_mode == "thinking":
            try:
                candidate = self._processor.tokenizer.convert_tokens_to_ids(
                    "</think>")
                if isinstance(candidate, int) and candidate >= 0:
                    think_end_id = candidate
            except Exception:
                think_end_id = None
            if think_end_id is None:
                think_end_id = 151668  # official Qwen3-VL-Thinking tokenizer
        monitor = GenerationMonitor(
            prompt_tokens=prompt_tokens,
            deadline=self._sample_deadline,
            callback=self._log_progress,
            think_end_id=think_end_id,
        )
        self._log_progress({
            "event": "call_start", "generated_tokens": 0, "elapsed_s": 0,
            "tokens_per_s": 0, "phase": "thinking", "timed_out": False,
        })
        # `temperature` only when sampling: passing it with do_sample=False
        # makes transformers warn that the flag is ignored, and a warning that
        # says "ignored" is exactly the kind of noise that hides a real one.
        sampling = ({"temperature": self._temperature} if self._do_sample else {})
        if self._do_sample:
            if self._top_p is not None:
                sampling["top_p"] = self._top_p
            if self._top_k is not None:
                sampling["top_k"] = self._top_k
            if self._repetition_penalty is not None:
                sampling["repetition_penalty"] = self._repetition_penalty
            if self._presence_penalty:
                # Transformers accepts presence_penalty natively for models
                # that expose it; the official value 0.0 is a no-op and is
                # recorded in identity without being passed.
                sampling["presence_penalty"] = self._presence_penalty
        generate_kwargs = {}
        if self._sample_deadline is not None:
            generate_kwargs["stopping_criteria"] = [monitor]
        with torch.no_grad():
            generated = self._model.generate(
                **inputs,
                max_new_tokens=self._max_new_tokens,
                do_sample=self._do_sample,
                pad_token_id=getattr(self._processor.tokenizer, "pad_token_id", None),
                **sampling,
                **generate_kwargs,
            )
        generated_ids = generated[0, prompt_tokens:]
        generated_tokens = int(generated_ids.shape[0])
        full_text = self._processor.decode(
            generated_ids, skip_special_tokens=True).strip()
        thinking_text, final_text = split_thinking_answer(
            full_text, self._inference_mode)
        has_close = (self._inference_mode != "thinking" or bool(
            re.search(r"</think\s*>", full_text, re.I)))
        eos = getattr(getattr(self._model, "generation_config", None),
                      "eos_token_id", None)
        eos_ids = set(eos if isinstance(eos, (list, tuple)) else [eos])
        last_token = (int(generated_ids[-1]) if generated_tokens else None)
        truncated = (generated_tokens >= self._max_new_tokens
                     and last_token not in eos_ids)
        thinking_truncated = bool(
            self._inference_mode == "thinking" and not has_close
            and generated_tokens >= self._max_new_tokens)
        thinking_unclosed = bool(
            self._inference_mode == "thinking" and not has_close
            and not thinking_truncated)
        timed_out = bool(monitor.timed_out)
        if timed_out:
            self.sample_timed_out = True
            self.last_inference_status = "timeout"
        elif thinking_truncated:
            self.last_inference_status = "thinking_truncated"
        elif thinking_unclosed:
            self.last_inference_status = "thinking_unclosed"
        elif not final_text:
            self.last_inference_status = "format_error"
        peak_vram = torch.cuda.max_memory_allocated() / 1e9
        repetition = repetition_diagnostics(
            thinking_text if self._inference_mode == "thinking" else full_text)
        self.last_generation_stats = {
            "generated_tokens": generated_tokens,
            "prompt_tokens": prompt_tokens,
            "thinking_chars": len(thinking_text),
            "final_chars": len(final_text),
            "thinking_text": thinking_text,
            "final_answer": final_text,
            "truncated": bool(truncated),
            "thinking_truncated": thinking_truncated,
            "thinking_unclosed": thinking_unclosed,
            "timed_out": timed_out,
            "hit_max_new_tokens": generated_tokens >= self._max_new_tokens,
            "last_token": last_token,
            "eos": sorted(int(value) for value in eos_ids if value is not None),
            "peak_vram_gb": round(peak_vram, 2),
            "repetition": repetition,
            "inference_status": self.last_inference_status,
            "phase_at_end": monitor.phase,
        }
        self._log_progress({
            "event": "call_end",
            "generated_tokens": generated_tokens,
            "elapsed_s": round(max(0.001, time.monotonic() - monitor.started), 3),
            "tokens_per_s": round(generated_tokens / max(
                0.001, time.monotonic() - monitor.started), 2),
            "phase": monitor.phase,
            "timed_out": timed_out,
            "thinking_truncated": thinking_truncated,
            "thinking_unclosed": thinking_unclosed,
            "final_chars": len(final_text),
            "repetition": repetition,
            "inference_status": self.last_inference_status,
        })
        if self._loaded_identity is not None:
            self._loaded_identity["peak_vram_gb"] = round(max(
                peak_vram, self._loaded_identity.get("peak_vram_gb", 0.0)), 2)
        return final_text

    # ------------------------------------------------------------------

    @property
    def name(self) -> str:
        if self._model_variant == "thinking":
            return "Qwen3-VL-8B-Thinking"
        return "Qwen3-VL-8B-Instruct"

    @property
    def mode(self) -> str:
        return "qwen3_real"
