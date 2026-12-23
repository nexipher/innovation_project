"""
Qwen2.5-VL-7B-Instruct client for the Active Forensic Agent system.

Loads the Qwen2.5-VL model (FP16 on GPU) and provides the generate() interface
conforming to BaseMLLMClient.  Includes a format-correction feedback loop that
re-prompts the model if XML tags are missing or malformed.
"""

import json
import os
import re
import time
from typing import Dict, List, Optional

import torch
import numpy as np
from PIL import Image
from transformers import Qwen2_5_VLForConditionalGeneration, AutoProcessor

from .base import BaseMLLMClient
from .message_builder import (
    FORENSIC_SYSTEM_PROMPT,
    build_context_audit,
    build_messages,
    build_messages_with_audit,
    collect_images,
)
from config import QWEN_MODEL_PATH
from utils.parser import Parser


def with_image_marker(history: List[Dict[str, str]]) -> List[Dict[str, str]]:
    """Guarantee the marker on the first *user* turn, never on an assistant.

    §14.185: the old helper blindly prefixed ``history[0]``.  If a legacy
    caller passed an assistant-first history, that added an image marker to
    an assistant message (which build_messages never attaches) and masked the
    real problem.  Only the first user turn is marked; histories without a
    user turn are returned unchanged.
    """
    if not history:
        return history
    for index, turn in enumerate(history):
        if turn.get("from", "user") != "user":
            continue
        if "<image>" in (turn.get("value") or ""):
            return history
        marked = {**turn, "value": "<image>\n" + (turn.get("value") or "")}
        return list(history[:index]) + [marked] + list(history[index + 1:])
    return history



def _sha256(value: Optional[str]) -> Optional[str]:
    """提示文本的哈希：与原文并存，用来在事后核对"这段文本没被改过"。"""
    if not value:
        return None
    import hashlib

    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]

class QwenVLClient(BaseMLLMClient):
    """
    Real Qwen2.5-VL-7B-Instruct client.

    Loads the model in FP16 on GPU.  Implements the BaseMLLMClient interface
    so it is a drop-in replacement for MockMLLMClient in the state machine.
    """

    def __init__(self, max_retries: int = 2, system_prompt: str = None,
                 adapter_path: str = None, request_mode: str = "deep"):
        if request_mode not in ("fast", "deep"):
            raise ValueError(
                f"request_mode must be 'fast' or 'deep', got {request_mode!r}")
        self._max_retries = max_retries
        self._request_mode = request_mode
        self._last_build_audit: Optional[dict] = None
        self._processor = None
        self._model = None
        self._loaded = False
        self._retry_count = 0  # per-session retry counter
        # 每次模型调用的记录（阶段 4.6，用户第 7 条）：原文、格式校验结果、
        # 注入的纠正、以及**那次调用真正发出去的完整提示文本**。曾经这些都不留，
        # 于是 trace 里"一轮模型输出"可能其实是内部重试后的第三次结果，
        # 而中间那两次与纠正文本无从核对。逐会话累积，`reset()` 清空。
        self._call_log: List[dict] = []
        self._call_index = 0
        # 独立 synthesis 报告调用单独记录，不混入调查阶段 _call_log。
        self._report_log: List[dict] = []
        # 上一次 `_inference` 真正送进模型的文本与图像数（由子类填写）
        self.last_prompt_text: Optional[str] = None
        self.last_prompt_image_count = 0
        self.last_input_stats: Optional[dict] = None
        self.last_generation_stats: Optional[dict] = None
        # G2-d: optional prompt variant (the no-tool baseline uses its own)
        self._system_prompt = system_prompt
        # G4-g: optional LoRA adapter, so the four-arm comparison can measure a
        # fine-tuned model with the same harness that measured the base one.
        self._adapter_path = adapter_path
        # §14.163: last client-side format diagnosis/repair state (the
        # controller uses these for format-contract alignment without
        # re-running inference or accepting a client-rejected output).
        self._last_attempt_valid: Optional[bool] = None
        self._last_diagnosis: Optional[dict] = None
        self._last_repair: Optional[dict] = None
        self._last_effective_output: Optional[str] = None
        self._last_raw_output: Optional[str] = None

    # ------------------------------------------------------------------
    # Lazy loading (model is heavy — load once, reuse across sessions)
    # ------------------------------------------------------------------

    def _ensure_loaded(self):
        if self._loaded:
            return
        if not torch.cuda.is_available():
            raise RuntimeError(
                "QwenVLClient requires CUDA GPU. "
                "Use MockMLLMClient for CPU mode."
            )
        # 权重不在就**明说**。不查的话，`from_pretrained(不存在的本地路径)` 会把路径
        # 当成 hub 仓库名，报 "Repo id must be in the form 'namespace/repo_name'" ——
        # 一句和真实原因毫无关系的话，而且发生在第一次推理时（构造是懒加载）。
        # 阶段 4.6 的旧模型下架就是靠这一步暴露的。
        if not os.path.exists(QWEN_MODEL_PATH):
            raise RuntimeError(
                f"Qwen2.5-VL 权重不在：{QWEN_MODEL_PATH}\n"
                "这是**历史复算**用的旧模型（g8 主线用 Qwen3-VL，不受影响）。\n"
                "若它已被改名/删除：把目录改回原名，或把 config.QWEN_MODEL_PATH "
                "指向一份完整的 ModelScope 快照。")

        print("[QwenVLClient] Loading Qwen2.5-VL-7B-Instruct (FP16)...")
        t0 = time.time()

        self._processor = AutoProcessor.from_pretrained(
            QWEN_MODEL_PATH, trust_remote_code=True,
        )
        self._model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
            QWEN_MODEL_PATH,
            torch_dtype=torch.float16,
            device_map="auto",
            trust_remote_code=True,
        )
        if self._adapter_path:
            from peft import PeftModel

            self._model = PeftModel.from_pretrained(self._model, self._adapter_path)
            print(f"[QwenVLClient] LoRA adapter loaded: {self._adapter_path}")
        self._model.eval()

        elapsed = time.time() - t0
        vram = torch.cuda.max_memory_allocated() / 1e9
        print(f"[QwenVLClient] Loaded in {elapsed:.1f}s, VRAM: {vram:.1f} GB")
        self._loaded = True

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def ask(self, image_path: str, history: List[Dict[str, str]]) -> str:
        """
        One plain call: no forensic protocol, no format-correction loop.

        For tooling that needs the model as a reader rather than as the agent —
        the G4-f visual-grounding screen asks it to compare a description with
        an image, and a retry loop that demands `<verdict>` tags would waste
        two calls per sample answering a question it was not asked.

        The primary image is attached whether or not the caller remembered the
        `<image>` marker: `build_messages` only attaches it when the marker is
        present, and a caller that does not know that — as the screen's first
        three rounds did not — gets a text-only call and an invented answer.
        """
        self._ensure_loaded()
        return self._inference(self._build_messages(image_path, with_image_marker(history)))

    @property
    def system_prompt(self):
        """The prompt this client builds messages with (G7 entry 4).

        Read fresh on every `generate`, so a batch run can serve several tool
        policies from one 16.7 GB model instead of either loading one model per
        session (slow) or keeping one per policy (out of memory).
        """
        return self._system_prompt

    @system_prompt.setter
    def system_prompt(self, value) -> None:
        self._system_prompt = value

    def generate(
        self,
        image_path: str,
        history: List[Dict[str, str]],
        protocol_mode: str = "normal",
    ) -> str:
        """
        Run Qwen2.5-VL inference with format-correction feedback loop.

        Args:
            image_path: Absolute path to the image under analysis.
            history: Conversation history (list of {"from": "...", "value": "..."}).

        Returns:
            Raw text output containing XML forensic tags.
        """
        self._ensure_loaded()
        self._retry_count = 0
        self._call_index += 1
        turn = self._call_index

        # Build Qwen-format messages from our conversation history
        self._last_build_audit = None
        messages = self._build_messages(image_path, history)
        base_audit = getattr(self, "_last_build_audit", None)

        # Generate with retry loop for format correction
        correction = None
        temporary_feedback: List[str] = []
        raw_output = ""
        effective_output = ""
        self._last_attempt_valid = False
        self._last_diagnosis = None
        self._last_repair = None
        for attempt in range(self._max_retries + 1):
            raw_output = self._inference(messages)
            gen_stats = dict(getattr(self, "last_generation_stats", None) or {})

            # §14.163: deterministic structural repair for a complete unique
            # action/verdict that only lacks closing tag(s).  Original output
            # is preserved in raw_output; repaired text is separate.
            repair = Parser.repair_structural_output(
                raw_output, protocol_mode=protocol_mode)
            effective_output = repair["repaired_text"] if repair else raw_output
            repair_log = None
            if repair:
                repair_log = {k: v for k, v in repair.items()
                              if k != "repaired_text"}
                repair_log["repaired_output"] = repair["repaired_text"]

            diagnosis = Parser.diagnose_format(
                effective_output, protocol_mode=protocol_mode,
                generation_stats=gen_stats)
            valid = bool(diagnosis["valid"])
            error_msg = "" if valid else diagnosis["message"]
            parsed_verdict = None
            if valid:
                try:
                    parsed_verdict = Parser.parse_verdict(effective_output)
                except Exception:  # noqa: BLE001
                    parsed_verdict = None
            entry = {
                "turn": turn,
                "attempt": attempt,
                "valid": valid,
                "format_error": None if valid else error_msg,
                "format_error_code": diagnosis.get("code"),
                "format_diagnosis": {
                    k: v for k, v in diagnosis.items()
                    if k not in ("repetition",)
                },
                "repetition_detected": bool(
                    (diagnosis.get("repetition") or {}).get("degenerate")),
                "protocol_mode": protocol_mode,
                # `raw_output` is ALWAYS the model's unmodified output.
                "raw_output": raw_output,
                "effective_output": effective_output,
                "repaired_output": (repair_log.get("repaired_output")
                                    if repair_log else None),
                "repair_type": (repair_log.get("repair_type")
                                if repair_log else None),
                "repair": repair_log,
                "parsed_verdict": parsed_verdict if valid else None,
                # **这次调用真正发出去的东西**：完整提示文本 + 图像数 + 统计。
                "prompt_text": self.last_prompt_text,
                "prompt_sha256": _sha256(self.last_prompt_text),
                "images_attached": self.last_prompt_image_count,
                "input_stats": dict(getattr(self, "last_input_stats", None) or {}),
                "generation_stats": gen_stats,
                "messages_len": len(messages),
                # 上一次尝试被拒后注入的纠正（第一次尝试为 None）
                "correction_from_previous_attempt": correction,
                "request_mode": self._request_mode,
                "context_audit": build_context_audit(
                    messages,
                    request_mode=self._request_mode,
                    base_audit=base_audit,
                    model_turn=turn,
                    attempt=attempt,
                    protocol_mode=protocol_mode,
                    prompt_text=self.last_prompt_text,
                    input_stats=getattr(self, "last_input_stats", None),
                    temporary_feedback=temporary_feedback,
                ),
            }
            self._call_log.append(entry)
            self._last_attempt_valid = valid
            self._last_diagnosis = diagnosis
            self._last_repair = repair_log
            self._last_effective_output = effective_output
            self._last_raw_output = raw_output
            if valid:
                return effective_output

            # Format error — inject targeted correction and retry
            if attempt < self._max_retries:
                self._retry_count += 1
                diag_code = diagnosis.get("code")
                if diag_code in ("repetition_degenerate",
                                 "truncated_generation"):
                    targeted = (
                        "请立即停止重复已有说明，不要再次复述；基于已经获得的"
                        "专家证据直接输出一个简洁、完整、所有标签闭合的合法动作"
                        "或裁决。已经执行的专家结果和执行状态已保留，不要重复"
                        "调用已执行专家。")
                    if protocol_mode == "final":
                        targeted += (
                            " 本轮是结案/仅重写裁决轮：只允许输出简短的 "
                            "<reasoning> 和完整的 <verdict>；也接受结构完整、"
                            "可解析的裸 <verdict>。不要输出 <call_*>，"
                            "不要调用任何专家。")
                    correction = (
                        f"[System: 输出格式错误 — {error_msg} {targeted}]")
                elif protocol_mode == "final":
                    correction = (
                        f"[System: 输出格式错误 — {error_msg} "
                        "本轮是结案/仅重写裁决轮：只允许输出简短的 "
                        "<reasoning> 和完整的 <verdict>；也接受结构完整、"
                        "可解析的裸 <verdict>。不要输出 <call_*>，"
                        "不要调用任何专家。]"
                    )
                else:
                    correction = (
                        f"[System: 输出格式错误 — {error_msg} "
                        f"请严格按照 SOP 格式重新输出。"
                        f"必须包含 <call_*> 或 <verdict> 标签。]"
                    )
                # Append correction as a user message
                temporary_feedback.append(correction)
                messages.append({
                    "role": "user",
                    "content": [{"type": "text", "text": correction}],
                })

        # All retries exhausted — return last output anyway (controller sees
        # _last_attempt_valid=False and must apply the same contract rather
        # than adopting a client-rejected output).
        return effective_output

    # ------------------------------------------------------------------
    # 会话级记录（阶段 4.6）
    # ------------------------------------------------------------------

    def call_log(self) -> List[dict]:
        """本次会话里每次模型调用的记录（逐次尝试，含被格式校验拒掉的）。"""
        return [dict(entry) for entry in self._call_log]

    def report_log(self) -> List[dict]:
        """本次会话独立 synthesis 记录（与调查阶段 call_log 分开）。"""
        return [dict(entry) for entry in self._report_log]

    def system_prompt_record(self) -> Optional[dict]:
        """
        初始 system prompt 的原文与哈希。

        "模型看了什么提示词"是根事实：以前只留 digest，等于只能证明"提示词变过"，
        不能证明"当时用的是哪一版"。原文照存（8 KB 量级）。
        """
        if not self._system_prompt:
            return None
        return {"text": self._system_prompt, "sha256": _sha256(self._system_prompt),
                "chars": len(self._system_prompt)}

    def reset(self) -> None:
        self._retry_count = 0
        self._call_log = []
        self._call_index = 0
        self._report_log = []
        self._last_attempt_valid = None
        self._last_diagnosis = None
        self._last_repair = None
        self._last_effective_output = None
        self._last_raw_output = None
        self._last_build_audit = None

    @property
    def name(self) -> str:
        return "Qwen2.5-VL-7B-Instruct"

    @property
    def mode(self) -> str:
        return "qwen_real"

    @property
    def retry_count(self) -> int:
        return self._retry_count

    # ------------------------------------------------------------------
    # Internal: message building
    # ------------------------------------------------------------------

    def _build_messages(
        self,
        image_path: str,
        history: List[Dict[str, str]],
    ) -> List[dict]:
        """Delegate to the shared, CPU-testable message builder (G1)."""
        self._last_build_audit = None
        if self._system_prompt:
            messages, audit = build_messages_with_audit(
                image_path, history, system_prompt=self._system_prompt,
                request_mode=self._request_mode)
        else:
            messages, audit = build_messages_with_audit(
                image_path, history, request_mode=self._request_mode)
        self._last_build_audit = audit
        return messages

    def _inference(self, messages: List[dict]) -> str:
        """Run a single forward pass and decode the output."""
        # Apply chat template
        text = self._processor.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True,
        )
        # 阶段 4.6：这次调用到底发了什么——原文由 generate() 记进调用日志。
        self.last_prompt_text = text

        # Collect images from messages for processor
        images = self._collect_images(messages)
        self.last_prompt_image_count = len(images)

        inputs = self._processor(
            text=[text],
            images=images if images else None,
            return_tensors="pt",
        ).to("cuda")

        with torch.no_grad():
            generated = self._model.generate(
                **inputs,
                max_new_tokens=1024,
                temperature=0.1,
                do_sample=True,
                pad_token_id=self._processor.tokenizer.pad_token_id,
            )

        # Decode only the newly generated tokens
        output = self._processor.decode(
            generated[0, inputs["input_ids"].shape[1]:],
            skip_special_tokens=True,
        )
        return output.strip()

    def _collect_images(self, messages: List[dict]) -> List[Image.Image]:
        """Delegate to the shared image collector (G1)."""
        return collect_images(messages)
