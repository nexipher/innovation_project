#!/usr/bin/env python3
"""Dump representative feedback/prompt texts from a given code root.

Used twice by cost_analysis_14199_2c.py: once against the pre-2c HEAD archive
and once against the §14.199.2c worktree.  No model/GPU is loaded.
"""
from __future__ import annotations

import inspect
import json
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
out_path = Path(sys.argv[2]).resolve()
sys.path.insert(0, str(root))

from mllm.initial_context import (  # noqa: E402
    DEEP_INITIAL_TASK, FAST_INITIAL_TASK, build_initial_user_message)
from mllm.message_builder import (  # noqa: E402
    INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT, build_forensic_prompt)
from mllm.qwen_client import QwenVLClient  # noqa: E402
from state_machine import controller as ctrl  # noqa: E402
from state_machine.candidate_policy import (  # noqa: E402
    CANDIDATE_EVIDENCE_POLICY_CN, CANDIDATE_EVIDENCE_POLICY_CN_FAST)
from state_machine.validation_pipeline import format_objective_feedback  # noqa: E402
from utils.certainty import certainty_note  # noqa: E402
from utils.coverage import coverage_final_note, coverage_note  # noqa: E402
from utils.evidence_ledger import Ledger, correction_note  # noqa: E402

CALL_PROBE = ("<planning>\nSuspected Region: none\n</planning>\n"
              "<call_probe></call_probe>")
REASONED = ('<reasoning>基于已有证据。</reasoning>\n<verdict>'
            '{"verdict": "Uncertain", "local_manipulation": "Uncertain",'
            ' "suspicious_regions": [], "certainty": null,'
            ' "primary_evidence": ["probe_dino_expert"], "report": "证据不足。"}</verdict>')
FAST_REASONED = ('<reasoning>整图低分。</reasoning>\n<verdict>'
                 '{"verdict": "Real", "report": "整图来源低分。"}</verdict>')


class _Client(QwenVLClient):
    def __init__(self, outputs, mode="deep"):
        super().__init__(max_retries=1, request_mode=mode)
        self.outputs = list(outputs)

    def _ensure_loaded(self):
        return None

    def _build_messages(self, image_path, history):
        return []

    def _inference(self, messages):
        self.last_prompt_text = "prompt"
        self.last_prompt_image_count = 0
        self.last_input_stats = {}
        self.last_generation_stats = {}
        return self.outputs.pop(0)


def correction_from_client(bad, good, mode="deep", protocol_mode="normal"):
    c = _Client([bad, good], mode=mode)
    c.generate("x", [], protocol_mode=protocol_mode)
    log = c.call_log()
    return (log[1].get("correction_from_previous_attempt") or "") if len(log) > 1 else ""


def call_with_mode(fn, request_mode="deep", **kwargs):
    sig = inspect.signature(fn)
    if "request_mode" in sig.parameters:
        kwargs["request_mode"] = request_mode
    return fn(**kwargs)


def main():
    texts = {}
    # Prompt/initial snapshots
    texts["fast_system_prompt"] = build_forensic_prompt(
        ("probe", "trufor", "pim"), request_mode="fast")
    texts["deep_system_prompt"] = build_forensic_prompt(
        ("probe", "trufor", "pim"), request_mode="deep")
    texts["fast_initial_task"] = FAST_INITIAL_TASK
    texts["deep_initial_task"] = DEEP_INITIAL_TASK
    texts["fast_initial_message"] = build_initial_user_message("fast")["value"]
    texts["deep_initial_message"] = build_initial_user_message("deep")["value"]
    texts["synthesis_system_prompt"] = INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT
    texts["candidate_policy_deep"] = CANDIDATE_EVIDENCE_POLICY_CN
    texts["candidate_policy_fast"] = CANDIDATE_EVIDENCE_POLICY_CN_FAST
    # Client format retry corrections
    texts["client_retry_normal_generic"] = correction_from_client(
        "<reasoning>缺少动作。</reasoning>", CALL_PROBE, "deep", "normal")
    texts["client_retry_normal_repetition"] = correction_from_client(
        "<reasoning>\n" + "\n\n".join(["重复说明同一判断，没有给出动作。" * 4] * 4),
        CALL_PROBE, "deep", "normal")
    texts["client_retry_final_generic"] = correction_from_client(
        CALL_PROBE, REASONED, "deep", "final")
    texts["client_retry_final_repetition"] = correction_from_client(
        "<reasoning>\n" + "\n\n".join(["重复说明同一判断，没有给出动作。" * 4] * 4),
        REASONED, "deep", "final")
    texts["client_retry_final_fast"] = correction_from_client(
        CALL_PROBE, FAST_REASONED, "fast", "final")
    texts["client_retry_buried_call"] = correction_from_client(
        "<planning>Target: <call_probe></planning>", CALL_PROBE, "deep", "normal")
    # Controller static/direct corrections
    texts["controller_format_normal_generic"] = ctrl.ForensicStateMachine._format_correction(
        "我觉得没问题。", "缺少 <verdict> 或 <call_*> 标签")
    texts["controller_format_normal_buried"] = ctrl.ForensicStateMachine._format_correction(
        "<planning>Target: <call_probe></planning>", "缺少 <verdict> 或 <call_*> 标签")
    texts["controller_format_normal_repetition"] = ctrl.ForensicStateMachine._format_correction(
        "重复", "检测到重复段落/周期性循环生成")
    sig_fc = inspect.signature(ctrl.ForensicStateMachine._format_correction)
    extra = {}
    if "protocol_mode" in sig_fc.parameters:
        extra = {"protocol_mode": "final", "request_mode": "deep"}
    texts["controller_format_final"] = ctrl.ForensicStateMachine._format_correction(
        REASONED, "缺少 <verdict> 或 <call_*> 标签", **extra)
    sig_contract = inspect.signature(ctrl.ForensicStateMachine._final_output_contract)
    if "request_mode" in sig_contract.parameters:
        texts["final_output_contract"] = ctrl.ForensicStateMachine._final_output_contract("deep")
        texts["final_output_contract_fast"] = ctrl.ForensicStateMachine._final_output_contract("fast")
    else:
        texts["final_output_contract"] = ctrl.ForensicStateMachine._final_output_contract()
    # certainty / coverage / objective / ledger / region corrections
    cert = certainty_note(["certainty must be null when the overall verdict is Uncertain"])
    texts["certainty_note"] = cert
    cov_issues = [
        {"code": "local_manipulation_without_trufor", "value": "Not tampered",
         "tools": ["trufor", "pim"]},
        {"code": "local_uncertain_without_trufor", "tools": ["trufor", "pim"]},
        {"code": "overall_fake_without_support"},
        {"code": "overall_real_with_unmeasured_whole", "tools": ["probe"]},
    ]
    texts["coverage_note"] = coverage_note(cov_issues)
    texts["coverage_final_note"] = coverage_final_note(cov_issues)
    obj_issues = [{
        "category": "measurement_state", "code": "local_measured_claimed_unmeasured",
        "message": "局部编辑实际已测量（TruFor=E-1），但结案文本声称局部编辑尚未测量。",
        "feedback": "按实际状态改写。",
    }]
    texts["objective_feedback_rewrite"] = call_with_mode(
        format_objective_feedback, "deep", issues=obj_issues,
        extra_final_only=False, allow_retest=False)
    texts["objective_feedback_retest"] = call_with_mode(
        format_objective_feedback, "deep", issues=obj_issues,
        extra_final_only=False, allow_retest=True, allowed_tools=["pim"])
    texts["objective_feedback_extra"] = call_with_mode(
        format_objective_feedback, "deep", issues=obj_issues,
        extra_final_only=True)
    sig_fv = inspect.signature(ctrl._final_validation_feedback)
    fv_kwargs = {"request_mode": "deep"} if "request_mode" in sig_fv.parameters else {}
    texts["final_validation_feedback"] = ctrl._final_validation_feedback(
        "Uncertain", "Tampered", extra_final_only=False, **fv_kwargs)
    texts["final_validation_feedback_extra"] = ctrl._final_validation_feedback(
        "Uncertain", "Tampered", extra_final_only=True, **fv_kwargs)
    tok = {"source": "probe_dino_expert", "call_id": "probe",
           "evidence_id": "E-p1", "evidence_name": "mock",
           "status": "measured", "raw_metric": 0.9, "threshold": 0.5,
           "measurement_scope": "global"}
    led = Ledger.from_session([tok], served=["probe_dino_expert"])
    finding = {"kind": "fabricated_value", "sentence": "TruFor 返回 0.999。",
               "why": "TruFor 未执行"}
    texts["ledger_correction_verdict_only"] = correction_note(
        led, [finding], verdict_only=True)
    texts["ledger_correction_normal"] = correction_note(
        led, [finding], verdict_only=False)
    finding_region = {"kind": "same_region_citation",
                      "why": "候选 c1 的 PIM 实际热区没有足够重叠，不能写成同区一致支持。"}
    texts["same_region_correction"] = ctrl._same_region_correction([finding_region])
    finding_struct = {"region_index": 0, "bbox": [1, 2, 3, 4],
                      "candidate_id": "c1", "why": "evidence 归属与 per_source 不一致。"}
    texts["structured_region_correction"] = ctrl._structured_region_correction(
        [finding_struct])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps({
        "root": str(root), "texts": texts,
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(root, len(texts))


if __name__ == "__main__":
    main()
