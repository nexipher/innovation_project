"""§14.199.2c unified output protocol, prompt cleanup and dead-path guards."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from PIL import Image

from experts.capabilities import load_registry
from mllm import message_builder
from mllm import output_protocol as op
from mllm.initial_context import FAST_INITIAL_TASK, build_initial_user_message
from mllm.message_builder import build_forensic_prompt
from mllm.qwen_client import QwenVLClient
from state_machine import controller as controller_module
from state_machine.controller import ForensicStateMachine, _state_line
from state_machine.evidence_tokenizer import EvidenceTokenizer
from tests.test_deep_local_hint import _Expert, _Scripted
from utils.coverage import coverage_issues
from utils.logger import SessionLogger
from utils.parser import Parser

pytestmark = pytest.mark.core

CALL_PROBE = ("<planning>\nSuspected Region: none\n</planning>\n"
              "<call_probe></call_probe>")
DEEP_UNCERTAIN = (
    '<reasoning>整图低分但证据不足。</reasoning>\n'
    '<verdict>{"verdict": "Uncertain", "local_manipulation": "Uncertain", '
    '"suspicious_regions": [], "certainty": null, '
    '"primary_evidence": ["probe_dino_expert"], "report": "证据不足。"}</verdict>')
FAST_REAL = ('<reasoning>整图低分，局部未见异常。</reasoning>\n'
             '<verdict>{"verdict": "Real", "report": "整图来源低分。"}</verdict>')
DEEP_BARE = (
    '<verdict>{"verdict": "Uncertain", "local_manipulation": "Uncertain", '
    '"suspicious_regions": [], "certainty": null, '
    '"primary_evidence": ["probe_dino_expert"], "report": "test"}</verdict>')
FAST_BARE = '<verdict>{"verdict": "Real", "report": "整图来源低分。"}</verdict>'


def test_unified_protocol_stage_contracts_are_consistent():
    normal = op.normal_review_contract_cn("fast", allowed_tools=["probe"])
    assert "<planning>...</planning>" in normal and "<call_x>" in normal
    assert "<reasoning>...</reasoning>" in normal and "<verdict>" in normal
    assert "不得输出裸 <verdict> 或裸 <call_*>" in normal
    assert '"report"' in normal and '"local_manipulation"' not in normal
    deep_normal = op.normal_review_contract_cn("deep", allowed_tools=["probe"])
    assert "local_manipulation" in deep_normal and "primary_evidence" in deep_normal

    for stage in ("rewrite_only", "objective_correction", "forced_closing", "closing"):
        c = op.closing_contract_cn("deep", stage=stage, mention_call_tag=False)
        assert "<reasoning>...</reasoning>" in c and "<verdict>" in c
        assert "不要输出裸 <verdict>" in c
        assert "不要调用任何工具或专家" in c
        assert "<call_*>" not in c
        assert "结案/仅重写裁决轮" in c
    extra = op.closing_contract_cn("deep", stage="extra_final_only")
    assert "唯一一次额外的 final-only" in extra
    assert "不重新开放调查、不调用专家" in extra
    assert "不要输出 <call_*>" in extra
    fast_close = op.closing_contract_cn("fast", stage="closing")
    assert '"report"' in fast_close and '"local_manipulation"' not in fast_close


def test_fast_and_deep_prompts_have_unified_wrapper_and_mode_schemas():
    fast = build_forensic_prompt(("probe", "trufor", "pim"), request_mode="fast")
    deep = build_forensic_prompt(("probe", "trufor", "pim"), request_mode="deep")
    assert "ONE ACTION PER RESPONSE — UNIFIED OUTPUT PROTOCOL" in fast
    assert "ONE ACTION PER RESPONSE — UNIFIED OUTPUT PROTOCOL" in deep
    # Fast: no stale certainty rule, no deep fields in the fast schema.
    assert "FAST SCHEMA AND OVERALL LABEL" in fast
    assert "certainty = your own qualitative certainty" not in fast
    assert "do not output a certainty field" in fast
    assert '"whole_image_generation"' not in fast
    assert '"local_manipulation"' not in fast
    # Deep: certainty + full schema + explicit primary_evidence form.
    assert "certainty = your own qualitative certainty" in deep
    assert ('"primary_evidence": ["evidence_id or source(E-id) or measured '
            'expert/call id"]') in deep
    assert 'do not output whole_image_generation' in deep
    # PCF-04: PIM is map-only with no score/confidence/reliability in both.
    for p in (fast, deep):
        assert "PIM returns only an anomaly heatmap and high-response region " \
               "with NO image-level score, NO confidence map and NO reliability score" in p
        assert "NO image-level score, NO confidence map and NO reliability score" in p
        assert "TruFor returns a local image-level tampering score plus anomaly " \
               "and confidence maps" in p


def test_fast_initial_task_states_wrapper_but_keeps_short_delivery():
    msg = build_initial_user_message("fast")["value"]
    assert "最终只交付总体结论和一句依据" in msg
    assert "<planning>...</planning>" in msg and "<call_x>" in msg
    assert "<reasoning>...</reasoning>" in msg and "<verdict>" in msg
    assert "JSON 仅含 verdict 和 report" in msg
    assert len(FAST_INITIAL_TASK) == 196
    assert build_initial_user_message("deep")["value"] == (
        "<image>\n请分析这张图像的真实性，并使用法证工具箱开展多轮质证。"
        "首先输出 <planning> 标签，然后根据需要调用本会话提供的工具。")


def test_parser_replays_all_protocol_stages_and_fast_schema_repair():
    # Normal: wrapper + one action; bare verdict/call rejected.
    assert Parser.validate_tag_structure(CALL_PROBE, protocol_mode="normal")[0]
    assert Parser.validate_tag_structure(DEEP_UNCERTAIN, protocol_mode="normal")[0]
    assert not Parser.validate_tag_structure(DEEP_BARE, protocol_mode="normal")[0]
    assert not Parser.validate_tag_structure(
        "<call_probe></call_probe>", protocol_mode="normal")[0]
    # Final: reasoning + complete verdict, fast fields accepted by fast mode.
    assert Parser.validate_tag_structure(DEEP_UNCERTAIN, protocol_mode="final")[0]
    assert Parser.validate_tag_structure(FAST_REAL, protocol_mode="final")[0]
    assert not Parser.validate_tag_structure(FAST_BARE, protocol_mode="final")[0]
    assert not Parser.validate_tag_structure(DEEP_BARE, protocol_mode="final")[0]
    assert not Parser.validate_tag_structure(
        "<planning>缺 reasoning。</planning>\n" + DEEP_BARE,
        protocol_mode="final")[0]
    assert not Parser.validate_tag_structure(
        CALL_PROBE, protocol_mode="final")[0]
    assert not Parser.validate_tag_structure(
        CALL_PROBE + "\n" + DEEP_UNCERTAIN, protocol_mode="final")[0]
    assert not Parser.validate_tag_structure(
        FAST_REAL + "\n" + CALL_PROBE, protocol_mode="final")[0]
    # Closing tags missing: conservative repair is mode-schema aware.
    fast_unclosed = ('<reasoning>整图低分。</reasoning>\n'
                     '<verdict>{"verdict": "Real", "report": "低分"}')
    deep_unclosed = ('<reasoning>证据不足。</reasoning>\n'
                     '<verdict>{"verdict": "Uncertain", "local_manipulation": "Uncertain",'
                     ' "suspicious_regions": [], "certainty": null,'
                     ' "primary_evidence": [], "report": "不足"}')
    assert Parser.repair_structural_output(
        fast_unclosed, protocol_mode="final", request_mode="fast")["repaired_text"] == \
        fast_unclosed + "</verdict>"
    assert Parser.repair_structural_output(
        fast_unclosed, protocol_mode="final", request_mode="deep") is None
    assert Parser.repair_structural_output(
        deep_unclosed, protocol_mode="final", request_mode="deep")["repaired_text"] == \
        deep_unclosed + "</verdict>"
    # Missing reasoning wrapper cannot be repaired by closing tags.
    assert Parser.repair_structural_output(
        '<verdict>{"verdict": "Real", "report": "低分"}',
        protocol_mode="final", request_mode="fast") is None


def test_format_correction_client_and_controller_share_one_contract():
    buried = "<planning>Target: <call_probe></planning>"
    client_msg = op.format_error_correction_cn(
        "缺少 <verdict> 或 <call_*> 标签", protocol_mode="normal",
        request_mode="deep", buried_calls=Parser.prose_only_calls(buried))
    ctrl_msg = ForensicStateMachine._format_correction(
        buried, "缺少 <verdict> 或 <call_*> 标签",
        protocol_mode="normal", request_mode="deep")
    assert client_msg == ctrl_msg
    assert "<call_probe></call_probe>" in client_msg
    normal = op.format_error_correction_cn(
        "缺少标签", protocol_mode="normal", request_mode="fast")
    assert "必须包含 <call_*> 或 <verdict>" in normal
    assert "<planning>..." in normal and "<reasoning>..." in normal
    final = op.format_error_correction_cn(
        "缺少标签", protocol_mode="final", request_mode="fast")
    assert "结案/仅重写裁决轮" in final
    assert "不要输出 <call_*>" in final
    assert "必须包含 <call_*>" not in final
    repetition = op.format_error_correction_cn(
        "重复", protocol_mode="normal", request_mode="deep", repetition=True)
    assert "已保留" in repetition and "不要重复调用已执行专家" in repetition


class _TrackingClient:
    def __init__(self, responses):
        self.responses = list(responses)
        self.protocol_modes = []

    def generate(self, image_path, history, protocol_mode="normal"):
        self.protocol_modes.append(protocol_mode)
        response = self.responses.pop(0)
        return response

    def reset(self):
        pass

    @property
    def name(self):
        return "tracking"

    @property
    def mode(self):
        return "tracking"


def _run(tmp_path, client, request_mode="deep", last_check=False):
    path = tmp_path / "x.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    fsm = ForensicStateMachine(
        client,
        {"probe_dino_expert": _Expert("probe_dino_expert", 0.2)},
        logger=SessionLogger(sft_dir=str(tmp_path / "traces")),
        request_mode=request_mode, last_check=last_check,
        candidate_exclusion=False)
    return fsm.run(str(path), "Fake")


def test_controller_certainty_rewrite_arms_final_protocol_and_no_tools(tmp_path):
    low = ('<reasoning>证据不足。</reasoning>\n'
           '<verdict>{"verdict": "Uncertain", "local_manipulation": "Uncertain",'
           ' "suspicious_regions": [], "certainty": "Low",'
           ' "primary_evidence": ["probe_dino_expert"], "report": "证据不足。"}</verdict>')
    fixed = ('<reasoning>证据仍不足。</reasoning>\n'
             '<verdict>{"verdict": "Uncertain", "local_manipulation": "Uncertain",'
             ' "suspicious_regions": [], "certainty": null,'
             ' "primary_evidence": ["probe_dino_expert"], "report": "证据不足。"}</verdict>')
    client = _TrackingClient([CALL_PROBE, low, fixed])
    result = _run(tmp_path, client, request_mode="deep", last_check=False)
    assert client.protocol_modes == ["normal", "normal", "final"]
    check = result["final_verdict"]["certainty_check"]
    assert check["status"] == "pass_after_correction"
    # A call in the rewrite-only final turn is not executed; the scripted
    # rewrite output is a verdict.
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Uncertain"


class _RetryClient(QwenVLClient):
    def __init__(self, outputs):
        super().__init__(max_retries=2, request_mode="deep")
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


def test_client_retry_and_controller_turn_accounting_are_consistent(tmp_path):
    client = _RetryClient([
        "<call_probe></call_probe>",  # invalid normal turn: bare call
        CALL_PROBE,                   # client retry inside the same turn
        DEEP_UNCERTAIN,
    ])
    result = _run(tmp_path, client, request_mode="deep", last_check=False)
    log = client.call_log()
    assert [(e["turn"], e["attempt"], e["valid"]) for e in log] == [
        (1, 0, False), (1, 1, True), (2, 0, True)]
    assert result["model_turn_count"] == 2
    assert result["expert_call_count"] == 1
    with open(result["sft_data_path"], encoding="utf-8") as fh:
        trace = json.load(fh)
    meta = trace["metadata"]
    assert len(meta["model_calls"]) == 3
    assert meta["model_calls"][1]["correction_from_previous_attempt"]
    assert "必须包含 <call_*> 或 <verdict>" in (
        meta["model_calls"][1]["correction_from_previous_attempt"])
    assert meta["format_diagnoses"][0]["valid"] is True
    assert meta["format_diagnoses"][0]["legacy_lenient_normal"] is False
    assert meta["format_diagnoses"][0]["contract_enforced"] is True


def test_forced_closing_and_extra_final_only_use_closing_contract(tmp_path):
    forced = ForensicStateMachine._final_output_contract("deep")
    assert "结案/仅重写裁决轮" in forced and "<reasoning>" in forced
    assert "不要输出 <call_*>" in forced
    extra = op.closing_contract_cn("deep", stage="extra_final_only")
    assert "唯一一次额外的 final-only" in extra
    assert "不重新开放调查、不调用专家" in extra
    # Label-conflict extra feedback uses the same closing contract.
    fb = controller_module._final_validation_feedback(
        "Uncertain", "Tampered", extra_final_only=True)
    assert "唯一一次额外的 final-only" in fb
    assert "<reasoning>..." in fb and "<verdict>" in fb
    assert "不要输出裸 <verdict>" in fb
    # Budget forced closing appends the contract and changes no label itself.
    client = _TrackingClient([CALL_PROBE, DEEP_UNCERTAIN])
    # A one-turn budget run forces the closing turn through _request_conclusion.
    path = tmp_path / "force.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    from state_machine import halting_v3
    old_max = (controller_module.MAX_MODEL_TURNS, halting_v3.MAX_MODEL_TURNS)
    try:
        controller_module.MAX_MODEL_TURNS = 1
        halting_v3.MAX_MODEL_TURNS = 1
        fsm = ForensicStateMachine(
            client,
            {"probe_dino_expert": _Expert("probe_dino_expert", 0.2)},
            logger=SessionLogger(sft_dir=str(tmp_path / "traces")),
            request_mode="deep", last_check=False,
            candidate_exclusion=False)
        result = fsm.run(str(path), "Fake")
    finally:
        controller_module.MAX_MODEL_TURNS, halting_v3.MAX_MODEL_TURNS = old_max
    assert result["final_verdict"]["conclusion"]["source"] == "closing_turn"
    assert client.protocol_modes[-1] == "final"
    msgs = [t["value"] for t in result["conversation"] if t["from"] == "user"]
    assert any("结案输出格式" in m and "结案/仅重写裁决轮" in m for m in msgs)


def test_fast_deep_alternation_is_stable_and_reuses_semantics():
    fast_prompt = build_forensic_prompt(("probe", "trufor", "pim"), request_mode="fast")
    deep_prompt = build_forensic_prompt(("probe", "trufor", "pim"), request_mode="deep")
    fast_hash = hashlib.sha256(fast_prompt.encode()).hexdigest()[:16]
    deep_hash = hashlib.sha256(deep_prompt.encode()).hexdigest()[:16]
    assert fast_hash != deep_hash
    tok = {
        "source": "trufor_expert", "call_id": "trufor", "evidence_id": "E-x",
        "status": "measured", "measurement_scope": "region",
        "capability": "local_manipulation", "raw_metric": 0.91,
        "candidate_regions": [{
            "candidate_id": "c1", "bbox_normalized_1000": [10, 10, 200, 200],
            "sources": ["trufor"], "mean_response": 0.91, "reliability": 0.7,
            "per_source": {"trufor": {"mean_response": 0.91, "reliability": 0.7}},
        }],
    }
    before = json.dumps(tok, sort_keys=True)
    seen_fast, seen_deep = set(), set()
    for _ in range(20):
        p_f = build_forensic_prompt(("probe", "trufor", "pim"), request_mode="fast")
        p_d = build_forensic_prompt(("probe", "trufor", "pim"), request_mode="deep")
        seen_fast.add(hashlib.sha256(p_f.encode()).hexdigest()[:16])
        seen_deep.add(hashlib.sha256(p_d.encode()).hexdigest()[:16])
        assert build_initial_user_message("fast")["value"].startswith("<image>\n")
        assert build_initial_user_message("deep")["value"].startswith("<image>\n")
        f_tok = EvidenceTokenizer.model_visible(tok, request_mode="fast")
        d_tok = EvidenceTokenizer.model_visible(tok, request_mode="deep")
        assert f_tok != d_tok
        assert "该图级分数的五档方向" in f_tok["reading"]
        assert "五档方向" not in d_tok["reading"]
        assert _state_line({**tok, "model_delivered": "slim"}, request_mode="fast") != \
               _state_line({**tok, "model_delivered": "slim"}, request_mode="deep")
        _ = op.normal_review_contract_cn("fast")
        _ = op.closing_contract_cn("deep", stage="closing")
    assert seen_fast == {fast_hash} and seen_deep == {deep_hash}
    assert json.dumps(tok, sort_keys=True) == before


def test_pcf04_05_06_07_cleanup_regressions():
    reg = load_registry()
    cap = reg.capability("local_manipulation")
    assert "NO reliability score" in cap.provides
    assert "no reliability score" in cap.model_description
    pim = reg.binding("pim")
    assert "NO reliability score" in (pim.model_note or "")
    # primary_evidence prompt schema matches validator normalization form.
    deep = build_forensic_prompt(("probe", "trufor", "pim"), request_mode="deep")
    assert "evidence_id or source(E-id) or measured expert/call id" in deep
    # Rule7 is scoped: local-local same-region support allowed; whole/local
    # mutual validation still flagged; explicit non-mutual disclaimer allowed.
    assert "Same-region TruFor/PIM responses" in deep
    assert "may be described as corroborating/supporting the local evidence" in deep
    issues = coverage_issues(
        {"whole_image_generation": "AI-generated",
         "local_manipulation": "Tampered"},
        "TruFor 和 PIM 在同一区域提供响应，两者同区相互支持。",
        [{"source": "probe_dino_expert", "status": "measured", "evidence_id": "E-p"},
         {"source": "trufor_expert", "status": "measured", "evidence_id": "E-t"}],
        ["probe_dino_expert", "trufor_expert"])
    assert not any(i["code"] == "cross_task_mutual_validation" for i in issues)
    flagged = coverage_issues(
        {"whole_image_generation": "AI-generated",
         "local_manipulation": "Tampered"},
        "整图 PROBE 与局部 TruFor 共同支持总体判断。",
        [{"source": "probe_dino_expert", "status": "measured", "evidence_id": "E-p"},
         {"source": "trufor_expert", "status": "measured", "evidence_id": "E-t"}],
        ["probe_dino_expert", "trufor_expert"])
    assert any(i["code"] == "cross_task_mutual_validation" for i in flagged)
    disclaimer = coverage_issues(
        {"whole_image_generation": "AI-generated",
         "local_manipulation": "Tampered"},
        "整图生成证据与局部编辑证据可以分别或共同支持总体判断，但不能互相证明。",
        [{"source": "probe_dino_expert", "status": "measured", "evidence_id": "E-p"},
         {"source": "trufor_expert", "status": "measured", "evidence_id": "E-t"}],
        ["probe_dino_expert", "trufor_expert"])
    assert not any(i["code"] == "cross_task_mutual_validation" for i in disclaimer)


def test_dead_legacy_paths_removed():
    assert not hasattr(controller_module, "_normalize_measured_tool_status")
    assert not hasattr(message_builder, "TOOL_ACTIONS")
    from mllm import legacy_fast_policy as lfp
    for name in (
            "FAST_PROBE_ACTION_OLD", "FAST_PROBE_ACTION_CURRENT",
            "FAST_RULE7_OLD", "FAST_RULE7_CURRENT",
            "PROBE_PROMPT_NOTE", "PROBE_HIGH_NOTE", "PROBE_LOW_NOTE",
            "restore_fast_prompt", "FAST_REAL_OLD", "FAST_REAL_CURRENT",
            "FAST_RULE10_11_OLD", "FAST_RULE10_11_CURRENT"):
        assert not hasattr(lfp, name), name
    src = Path(controller_module.__file__).read_text(encoding="utf-8")
    assert "SYSTEM_PROMPT" not in src.split("from config import", 1)[1].split(")", 1)[0]
    assert "legacy_lenient_normal = bool(" not in src


def test_last_check_footers_match_normal_vs_final_permission(tmp_path):
    from tests.test_deep_review_preserve_coverage_14136 import (
        CALL_PIM, CALL_TRUFOR, NOT_TAMPERED_CLEAN, NOT_TAMPERED_GENERIC, _run,
    )
    # Normal permission: the review footer allows exactly one wrapped call
    # from the permitted tools OR a wrapped verdict.
    (tmp_path / "normal").mkdir(parents=True, exist_ok=True)
    (tmp_path / "final").mkdir(parents=True, exist_ok=True)
    normal_result, normal_client = _run(
        tmp_path / "normal",
        [CALL_TRUFOR, NOT_TAMPERED_GENERIC, NOT_TAMPERED_CLEAN])
    assert normal_client.protocol_modes[-1] == "normal"
    normal_notes = [
        t["value"] for t in normal_result["conversation"]
        if t["from"] == "user" and "LAST CHECK" in t["value"]]
    assert normal_notes and all(
        "本轮按普通调查/裁决协议执行" in n for n in normal_notes)
    assert any("<planning>...</planning>" in n and "<call_x>" in n
               for n in normal_notes)
    # Final permission: only a wrapped verdict; no tool call prompt/tag.
    final_result, final_client = _run(
        tmp_path / "final",
        [CALL_TRUFOR, CALL_PIM, NOT_TAMPERED_GENERIC, NOT_TAMPERED_CLEAN])
    assert final_client.protocol_modes[-1] == "final"
    final_notes = [
        t["value"] for t in final_result["conversation"]
        if t["from"] == "user" and "LAST CHECK" in t["value"]]
    assert final_notes and all(
        "本轮是结案/仅重写裁决轮" in n and "<reasoning>" in n
        and "<verdict>" in n and "不要输出裸 <verdict>" in n
        and "<call_" not in n for n in final_notes)


def test_objective_feedback_uses_permission_matched_protocol_contracts():
    from state_machine.validation_pipeline import format_objective_feedback
    issues = [{
        "category": "measurement_state",
        "code": "local_measured_claimed_unmeasured",
        "message": "局部编辑实际已测量，但结案文本声称未测量。",
    }]
    rewrite = format_objective_feedback(
        issues, allow_retest=False, request_mode="deep")
    assert "结案/仅重写裁决轮" in rewrite
    assert "<reasoning>..." in rewrite and "不要输出裸 <verdict>" in rewrite
    assert "不要输出 <call_*>" in rewrite and "不要调用新专家" in rewrite
    retest = format_objective_feedback(
        issues, allow_retest=True, allowed_tools=["pim"], request_mode="deep")
    assert "本轮按普通调查/裁决协议执行" in retest
    assert "<planning>...</planning>" in retest and "`pim`" in retest
    assert "<reasoning>...</reasoning>" in retest
    extra = format_objective_feedback(
        issues, extra_final_only=True, request_mode="deep")
    assert "唯一一次额外的 final-only" in extra
    assert "不重新开放调查、不调用专家" in extra
    assert "<reasoning>..." in extra and "不要输出裸 <verdict>" in extra
    fast_rewrite = format_objective_feedback(
        issues, allow_retest=False, request_mode="fast")
    assert '"report"' in fast_rewrite
    assert '"local_manipulation"' not in fast_rewrite
