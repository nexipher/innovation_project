"""Optional performance instrumentation for §14.156 baseline/optimized inference.

Kept separate from the production client so the original main runtime stays
unchanged when profiling is not requested.  The profiled client overrides only
`_inference` (plus lightweight StoppingCriteria/CUDA event hooks) and records
per-call timings/tokens/GPU stats without changing prompts, images, generation
arguments or outputs.
"""
from __future__ import annotations

import json
import os
import platform
import subprocess
import threading
import time
from pathlib import Path
from typing import Optional

import torch
from transformers import StoppingCriteria, StoppingCriteriaList

from mllm.qwen3_client import (
    MODEL_ID, MODEL_LICENCE, MODEL_REVISION, Qwen3VLClient, _sha256,
)


class FirstTokenTimer(StoppingCriteria):
    """Record wall time when the first generated token passes stopping checks."""

    def __init__(self):
        self.first_token_time: Optional[float] = None

    def __call__(self, input_ids, scores, **kwargs):
        if self.first_token_time is None:
            self.first_token_time = time.perf_counter()
        return False


def perf_env_info(extra: Optional[dict] = None) -> dict:
    def cmd(args):
        try:
            return subprocess.run(args, cwd=os.getcwd(), capture_output=True,
                                  text=True, timeout=20).stdout.strip()
        except Exception as exc:  # noqa: BLE001
            return f"error:{exc}"

    info = {
        "time": time.strftime("%Y-%m-%d %H:%M:%S %Z"),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "torch": torch.__version__,
        "cuda": torch.version.cuda,
        "cuda_available": bool(torch.cuda.is_available()),
        "cudnn": int(torch.backends.cudnn.version() or 0),
        "gpu_nvidia_smi": cmd([
            "nvidia-smi",
            "--query-gpu=name,memory.total,memory.free,memory.used,compute_cap",
            "--format=csv,noheader"]),
        "gpu_props": None,
        "pynvml": False,
        "transformers": None,
        "PIL": None,
        "cv2": None,
        "flash_attn": None,
        "vllm": None,
        "cgroup_memory_limit": (
            cmd(["cat", "/sys/fs/cgroup/memory/memory.limit_in_bytes"])
            or cmd(["cat", "/sys/fs/cgroup/memory.max"])),
        "git_commit": cmd(["git", "rev-parse", "HEAD"]),
        "git_branch": cmd(["git", "rev-parse", "--abbrev-ref", "HEAD"]),
    }
    if torch.cuda.is_available():
        p = torch.cuda.get_device_properties(0)
        info["gpu_props"] = {
            "name": p.name, "total_memory_mb": round(p.total_memory / 1024**2, 1),
            "major": p.major, "minor": p.minor,
            "multi_processor_count": p.multi_processor_count,
            "l2_cache_size": getattr(p, "L2_cache_size", None),
        }
    for module, key in (("transformers", "transformers"), ("PIL", "PIL"),
                        ("cv2", "cv2"), ("flash_attn", "flash_attn"),
                        ("vllm", "vllm")):
        try:
            info[key] = __import__(module).__version__
        except Exception:
            pass
    try:
        import pynvml  # noqa: F401
        info["pynvml"] = True
    except Exception:
        pass
    if extra:
        info.update(extra)
    return info


class GpuSampler:
    """Background nvidia-smi/nvml sampler for GPU utilization and memory."""

    def __init__(self, interval_s: float = 0.25):
        self.interval_s = interval_s
        self.samples: list[dict] = []
        self._stop = threading.Event()
        self._thread = None
        self._nvml = None
        self._handle = None

    def start(self):
        try:
            import pynvml
            pynvml.nvmlInit()
            self._nvml = pynvml
            self._handle = pynvml.nvmlDeviceGetHandleByIndex(0)
        except Exception:
            self._nvml = None
            self._handle = None
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="gpu-sampler",
                                        daemon=True)
        self._thread.start()

    def _sample_once(self):
        if self._nvml is None or self._handle is None:
            return None
        try:
            util = self._nvml.nvmlDeviceGetUtilizationRates(self._handle)
            mem = self._nvml.nvmlDeviceGetMemoryInfo(self._handle)
            # some handles expose name; keep minimal fields
            return {
                "t": time.perf_counter(),
                "gpu_util_pct": int(util.gpu),
                "mem_util_pct": int(util.memory),
                "mem_used_mb": round(mem.used / 1024**2, 1),
                "mem_total_mb": round(mem.total / 1024**2, 1),
            }
        except Exception:
            return None

    def _run(self):
        while not self._stop.is_set():
            s = self._sample_once()
            if s:
                self.samples.append(s)
            self._stop.wait(self.interval_s)

    def stop(self):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=5)
        return self.summary()

    def summary(self) -> dict:
        if not self.samples:
            return {"n": 0, "gpu_util_mean": None, "gpu_util_max": None,
                    "mem_used_mb_mean": None, "mem_used_mb_max": None}
        utils = [s["gpu_util_pct"] for s in self.samples]
        mems = [s["mem_used_mb"] for s in self.samples]
        utils_s = sorted(utils)
        mems_s = sorted(mems)
        return {
            "n": len(self.samples),
            "interval_s": self.interval_s,
            "gpu_util_mean": round(sum(utils) / len(utils), 2),
            "gpu_util_p50": utils_s[len(utils_s) // 2],
            "gpu_util_p95": utils_s[min(len(utils_s) - 1,
                                        int(0.95 * (len(utils_s) - 1)))],
            "gpu_util_max": max(utils),
            "mem_used_mb_mean": round(sum(mems) / len(mems), 1),
            "mem_used_mb_max": max(mems),
            "mem_total_mb": self.samples[-1].get("mem_total_mb"),
        }


class PerfCollector:
    def __init__(self, path: Optional[str | Path] = None):
        self.events: list[dict] = []
        self._lock = threading.Lock()
        self.path = Path(path) if path else None
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text("", encoding="utf-8")

    def log(self, event: dict):
        with self._lock:
            self.events.append(event)
            if self.path:
                with self.path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(event, ensure_ascii=False, default=str) + "\n")

    def close(self):
        pass


class ProfiledQwen3VLClient(Qwen3VLClient):
    """Baseline-compatible Qwen3VLClient with per-call profiling.

    The inference call executes exactly the original sequence and arguments
    (chat template -> collect images -> processor -> generate -> decode);
    only timing before/after each step, a first-token StoppingCriteria and
    CUDA events around the vision module are added.
    """

    def __init__(self, *args, perf_collector: Optional[PerfCollector] = None,
                 perf_session_id: str = "", **kwargs):
        super().__init__(*args, **kwargs)
        self.perf_collector = perf_collector
        self.perf_session_id = perf_session_id
        self._perf_kind = "investigation"
        self._perf_protocol_mode = "normal"
        self._prev_prompt_tokens = 0
        self._prev_generated_tokens = 0
        self._prev_call_end = None
        self._visual_hooked = False
        self._visual_module = None
        self._perf_events: list = []
        self._global_peak_alloc_gb = 0.0
        self._system_prompt_tokens = None
        self.model_load_s = None

    def _ensure_loaded(self):
        if self._loaded:
            return
        t0 = time.perf_counter()
        super()._ensure_loaded()
        self.model_load_s = round(time.perf_counter() - t0, 3)
        self._global_peak_alloc_gb = torch.cuda.max_memory_allocated() / 1e9
        self._install_visual_hooks()

    def _install_visual_hooks(self):
        if self._visual_hooked or self._model is None:
            return
        visual = None
        for name, module in self._model.named_modules():
            cls = module.__class__.__name__.lower()
            if "visual" in cls and "model" in cls and name.count(".") <= 2:
                visual = module
                break
        if visual is None:
            # fallback: common attribute path
            visual = getattr(getattr(self._model, "model", None), "visual", None)
        if visual is None:
            return

        def pre_hook(module, args):
            ev0 = torch.cuda.Event(enable_timing=True)
            ev1 = torch.cuda.Event(enable_timing=True)
            ev0.record()
            self._perf_events.append((ev0, ev1))

        def post_hook(module, args, output):
            if self._perf_events:
                self._perf_events[-1][1].record()

        visual.register_forward_pre_hook(pre_hook)
        visual.register_forward_hook(post_hook)
        self._visual_module = visual
        self._visual_hooked = True

    def reset(self):
        super().reset()
        self._prev_prompt_tokens = 0
        self._prev_generated_tokens = 0
        self._prev_call_end = None
        self._perf_kind = "investigation"

    def generate(self, image_path, history, protocol_mode: str = "normal"):
        self._perf_protocol_mode = protocol_mode
        self._perf_kind = "investigation"
        return super().generate(image_path, history, protocol_mode=protocol_mode)

    def generate_independent_report(self, messages, max_new_tokens: int = 1024):
        old_kind = self._perf_kind
        old_mode = self._perf_protocol_mode
        self._perf_kind = "synthesis"
        self._perf_protocol_mode = "synthesis"
        try:
            return super().generate_independent_report(
                messages, max_new_tokens=max_new_tokens)
        finally:
            self._perf_kind = old_kind
            self._perf_protocol_mode = old_mode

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
        inputs = self._processor(text=[text], images=images if images else None,
                                 return_tensors="pt")
        t_proc = time.perf_counter()
        input_ids = inputs["input_ids"]
        image_token_id = getattr(getattr(self._model, "config", None),
                                 "image_token_id", None)
        image_tokens = (int((input_ids == image_token_id).sum())
                        if image_token_id is not None else None)
        self.last_input_stats = {
            "input_tokens": int(input_ids.shape[1]),
            "image_tokens": image_tokens,
            "pil_images_attached": len(images),
        }
        # Reset per-call peak while preserving a global maximum semantically
        # equal to torch.cuda.max_memory_allocated() in the original client.
        if torch.cuda.is_available():
            self._global_peak_alloc_gb = max(
                self._global_peak_alloc_gb,
                torch.cuda.max_memory_allocated() / 1e9)
            torch.cuda.reset_peak_memory_stats()
        t_cuda0 = time.perf_counter()
        inputs = inputs.to("cuda")
        torch.cuda.synchronize()
        t_cuda = time.perf_counter()
        sampling = ({"temperature": self._temperature} if self._do_sample else {})
        timer = FirstTokenTimer()
        criteria = StoppingCriteriaList([timer])
        self._perf_events = []
        torch.cuda.synchronize()
        t_gen0 = time.perf_counter()
        with torch.no_grad():
            generated = self._model.generate(
                **inputs,
                max_new_tokens=limit,
                do_sample=self._do_sample,
                pad_token_id=getattr(self._processor.tokenizer, "pad_token_id", None),
                **sampling,
                stopping_criteria=criteria,
            )
        torch.cuda.synchronize()
        t_gen1 = time.perf_counter()
        vision_s = None
        if self._perf_events:
            try:
                vision_ms = sum(a.elapsed_time(b) for a, b in self._perf_events
                                if a.query() and b.query())
                vision_s = round(vision_ms / 1000.0, 6)
            except Exception:
                vision_s = None
        input_tokens = int(input_ids.shape[1])
        generated_ids = generated[0, input_tokens:]
        generated_tokens = int(generated_ids.shape[0])
        eos = getattr(getattr(self._model, "generation_config", None),
                      "eos_token_id", None)
        eos_ids = set(eos if isinstance(eos, (list, tuple)) else [eos])
        last_token = (int(generated_ids[-1]) if generated_tokens else None)
        truncated = bool(generated_tokens >= limit and last_token not in eos_ids)
        call_peak_gb = round(torch.cuda.max_memory_allocated() / 1e9, 3)
        self._global_peak_alloc_gb = max(self._global_peak_alloc_gb, call_peak_gb)
        self.last_generation_stats = {
            "generated_tokens": generated_tokens,
            "prompt_tokens": input_tokens,
            "max_new_tokens": limit,
            "truncated": truncated,
            "last_token": last_token,
            "eos": sorted(int(value) for value in eos_ids if value is not None),
            "peak_vram_gb": round(self._global_peak_alloc_gb, 2),
        }
        t_dec0 = time.perf_counter()
        output = self._processor.decode(
            generated_ids, skip_special_tokens=True).strip()
        t_dec1 = time.perf_counter()
        if self._system_prompt_tokens is None and self._system_prompt:
            try:
                self._system_prompt_tokens = len(
                    self._processor.tokenizer.encode(self._system_prompt,
                                                     add_special_tokens=False))
            except Exception:
                self._system_prompt_tokens = None
        # Text/history size (cheap character statistics; no extra tokenizer call)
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
        ttft = (round(timer.first_token_time - t_gen0, 6)
                if timer.first_token_time is not None else None)
        gen_total = t_gen1 - t_gen0
        decode_s = round(max(0.0, gen_total - ttft), 6) if ttft is not None else None
        decode_rate = (round(generated_tokens / decode_s, 3)
                       if decode_s and decode_s > 0 else None)
        repeat_prefix = self._prev_prompt_tokens + self._prev_generated_tokens
        repeat_ratio = (round(repeat_prefix / max(1, input_tokens), 4)
                        if self._prev_prompt_tokens else 0.0)
        attempt = sum(1 for e in self._call_log
                      if e.get("turn") == self._call_index)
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
