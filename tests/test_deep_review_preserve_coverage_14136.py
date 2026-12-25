"""§14.136: unified deep review permissions while preserving §14.130
coverage wording/investigation behaviour, plus read-only audit."""
from __future__ import annotations

import copy
import json

import numpy as np
from PIL import Image

import state_machine.controller as controller_module
from experts.base import BaseExpert, ExpertResult
from mllm.qwen_client import QwenVLClient
from state_machine.controller import (
    ForensicStateMachine,
    _build_candidate_adoption_audit,
    _review_permission_decision,
)
from utils.coverage import coverage_final_note, coverage_note
from utils.logger import SessionLogger


class _Expert(BaseExpert):
    counter_explanation = ""

    def __init__(self, source_name: str, score: float, with_map=False):
        self.source_name = source_name
        self.evidence_name = "mock_score"
        self.score = score
        self._map = None
        self._conf = None
        if with_map:
            anomaly = np.zeros((64, 64), dtype=np.float32)
            anomaly[20:40, 20:40] = score
            self._map = anomaly
            self._conf = np.full((64, 64), 0.8, dtype=np.float32)

    def analyze(self, img_patch):
        return ExpertResult(
            evidence_name=self.evidence_name,
            region="full_image",
            phenomenon=f"mock score {self.score:.2f}.",
            reasoning="deterministic mock.",
            strength=self.score,
            source=self.source_name,
            support="AI-generated" if self.score >= 0.5 else "Real",
            interpretation_text="mock.",
            raw_metric=self.score,
        )

    def delivered_maps(self):
        return {"map": self._map, "conf": self._conf}


class _ProtocolScripted:
    def __init__(self, responses):
        self._responses = list(responses)
        self._index = 0
        self.protocol_modes = []
        self.inputs = []

    def generate(self, image_path, history, protocol_mode="normal"):
        value = self._responses[min(self._index, len(self._responses) - 1)]
        self._index += 1
        self.protocol_modes.append(protocol_mode)
        self.inputs.append(list(history))
        return value

    def reset(self):
        self._index = 0
        self.protocol_modes = []
        self.inputs = []

    @property
    def name(self):
        return "protocol-scripted"

    @property
    def mode(self):
        return "scripted"


CALL_TRUFOR = ("<planning>\nSuspected Region: none\n</planning>\n"
               "<call_trufor></call_trufor>")
CALL_PIM = ("<planning>\nSuspected Region: none\n</planning>\n"
            "<call_pim></call_pim>")
CALL_PROBE = ("<planning>\nSuspected Region: none\n</planning>\n"
              "<call_probe></call_probe>")

NOT_TAMPERED_STALE = (
    '<reasoning>TruFor 未测量，因此局部不能确认编辑。局部整体自然。'
    '</reasoning>\n<verdict>'
    '{"verdict": "Real", "whole_image_generation": "Real", '
    '"local_manipulation": "Not tampered", "suspicious_regions": [], '
    '"certainty": "High", "primary_evidence": [], '
    '"synthesis": "整图真实，局部未见异常。", '
    '"report": "未调用 TruFor，局部 Not tampered。"}</verdict>')

NOT_TAMPERED_CLEAN = (
    '<reasoning>TruFor 已测量；c1 的热区位于水印，水印文字和边界清楚，'
    '已逐项排除。局部整体自然。</reasoning>\n<verdict>'
    '{"verdict": "Real", "whole_image_generation": "Real", '
    '"local_manipulation": "Not tampered", "suspicious_regions": [], '
    '"certainty": "High", "primary_evidence": ["trufor_expert"], '
    '"synthesis": "整图真实，c1 的水印可解释热区。", '
    '"report": "TruFor 已测量；c1 位于水印，已排除。"}</verdict>')

NOT_TAMPERED_GENERIC = (
    '<reasoning>局部整体自然，未见明显接缝。</reasoning>\n<verdict>'
    '{"verdict": "Real", "whole_image_generation": "Real", '
    '"local_manipulation": "Not tampered", "suspicious_regions": [], '
    '"certainty": "High", "primary_evidence": [], '
    '"synthesis": "画面自然，没有明显编辑痕迹。", '
    '"report": "画面自然，未见明显异常。"}</verdict>')

UNCERTAIN_NEEDS_PIM = (
    '<reasoning>整图来源未定；PIM 尚未调用，能补足局部疑点。</reasoning>\n'
    '<verdict>{"verdict": "Uncertain", "whole_image_generation": "Uncertain", '
    '"local_manipulation": "Uncertain", "suspicious_regions": [], '
    '"certainty": null, "primary_evidence": [], '
    '"synthesis": "整图来源未定，局部未测，PIM 尚未调用。", '
    '"report": "整图来源未定，PIM 尚未调用，可补足局部疑点。"}</verdict>')


def _run(tmp_path, responses, experts=None, *, last_check=True,
         candidate_exclusion=True, monkeypatch=None, max_turns=None,
         max_experts=None):
    path = tmp_path / "review.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    if max_turns is not None and monkeypatch is not None:
        monkeypatch.setattr(controller_module, "MAX_MODEL_TURNS", max_turns)
    if max_experts is not None and monkeypatch is not None:
        monkeypatch.setattr(controller_module, "MAX_EXPERT_CALLS", max_experts)
    mllm = _ProtocolScripted(responses)
    experts = experts or {
        "trufor_expert": _Expert("trufor_expert", 0.9, with_map=True),
        "pim_expert": _Expert("pim_expert", 0.8, with_map=True),
    }
    fsm = ForensicStateMachine(
        mllm, experts,
        logger=SessionLogger(sft_dir=str(tmp_path / "traces")),
        request_mode="deep", last_check=last_check,
        candidate_exclusion=candidate_exclusion,
    )
    result = fsm.run(str(path), "Real")
    return result, mllm


def _review_messages(result):
    return [turn["value"] for turn in result["conversation"]
            if turn["from"] == "user" and "LAST CHECK" in turn["value"]]


def test_rewrite_only_status_correction_keeps_main_wording_and_final(tmp_path):
    result, mllm = _run(tmp_path, [
        CALL_TRUFOR, NOT_TAMPERED_STALE,
        NOT_TAMPERED_STALE.replace("未调用 TruFor", "TruFor 已测量").replace(
            "TruFor 未测量", "TruFor 已测量"),
    ], experts={
        "trufor_expert": _Expert("trufor_expert", 0.9),
        "pim_expert": _Expert("pim_expert", 0.8),
    })
    notes = _review_messages(result)
    assert len(notes) == 1
    note = notes[0]
    assert "深判局部结案复核" in note
    assert "请按最新工具状态重写结案文本" in note
    # No §14.135 generic footer; main rewrite-only wording preserved.
    assert "本轮允许的动作：" not in note
    assert "你可以自主选择补测" not in note
    checks = result["final_verdict"]["last_check_checks"]
    local_check = next(c for c in checks if c["kind"] == "local_closing")
    assert local_check["allows_retest"] is False
    assert local_check["action_permission"] == "rewrite_only"
    assert local_check["retest_permission_reason"] == "rewrite_only_correction"
    assert mllm.protocol_modes[-1] == "final"
    assert result["expert_call_count"] == 1
    audit = result["final_verdict"]["review_action_permission_audit"]
    assert audit["rounds"][0]["permission"]["retest_allowed"] is False
    assert audit["rounds"][0]["permission"]["protocol_mode"] == "final"
    assert audit["rounds"][0]["model_protocol_mode"] == "final"
    assert audit["rounds"][0]["model_action"] == "rewrite_verdict"


def test_candidate_exclusion_retest_keeps_main_wording_and_normal(tmp_path):
    result, mllm = _run(tmp_path, [
        CALL_TRUFOR, NOT_TAMPERED_GENERIC, CALL_PIM, NOT_TAMPERED_CLEAN,
    ])
    notes = _review_messages(result)
    assert len(notes) == 1
    note = notes[0]
    assert "深判 Not tampered 候选复核" in note
    # main candidate-exclusion feedback untouched
    assert "若需要补测，只输出一个 <call_x>" in note
    assert "本轮允许的动作：" not in note
    checks = result["final_verdict"]["last_check_checks"]
    cand_check = next(c for c in checks if c["kind"] == "candidate_exclusion")
    assert cand_check["allows_retest"] is True
    assert cand_check["applicable_tools"] == ["pim"]
    assert result["expert_call_count"] == 2
    assert mllm.protocol_modes[-1] == "normal"
    audit = result["final_verdict"]["review_action_permission_audit"]
    review = audit["rounds"][0]
    assert review["allowed_retest"] is True
    assert review["allowed_tools"] == ["pim"]
    assert review["model_protocol_mode"] == "normal"
    assert review["model_action"] == "retest"
    assert review["new_evidence_added_after_review"] is True


def test_tool_status_correction_and_candidate_review_merge_allow_retest(tmp_path):
    result, mllm = _run(tmp_path, [
        CALL_TRUFOR, NOT_TAMPERED_STALE, CALL_PIM, NOT_TAMPERED_CLEAN,
    ])
    notes = _review_messages(result)
    assert len(notes) == 1
    note = notes[0]
    assert "深判局部结案复核" in note
    assert "深判 Not tampered 候选复核" in note
    assert "未调用或未测量" in note
    assert "若需要补测，只输出一个 <call_x>" in note
    assert "本轮允许的动作：" not in note
    assert "同一份结案的复核意见" in note
    checks = result["final_verdict"]["last_check_checks"]
    local_check = next(c for c in checks if c["kind"] == "local_closing")
    cand_check = next(c for c in checks if c["kind"] == "candidate_exclusion")
    assert local_check["allows_retest"] is False  # entry-level record
    assert cand_check["allows_retest"] is True
    assert result["expert_call_count"] == 2
    audit = result["final_verdict"]["review_action_permission_audit"]
    review = audit["rounds"][0]
    assert review["permission"]["protocol_mode"] == "normal"
    assert [e["kind"] for e in review["review_entries"]] == [
        "local_closing", "candidate_exclusion"]
    assert review["model_action"] == "retest"
    assert review["model_protocol_mode"] == "normal"
    assert mllm.protocol_modes[2] == "normal"


def test_multiple_evidence_reviews_keep_main_coverage_wording(tmp_path):
    result, _mllm = _run(tmp_path, [
        UNCERTAIN_NEEDS_PIM, UNCERTAIN_NEEDS_PIM,
    ], experts={
        "probe_dino_expert": _Expert("probe_dino_expert", 0.4),
        "trufor_expert": _Expert("trufor_expert", 0.5),
        "pim_expert": _Expert("pim_expert", 0.5),
    })
    notes = _review_messages(result)
    assert len(notes) == 1
    note = notes[0]
    assert "深判结案补测复核" in note
    assert "深判证据覆盖复核" in note
    # main coverage prescription preserved, not §14.135 action-free wording
    assert "请先输出一个局部 <call_x> 再结案" in note
    assert "不要在没有局部测量时把 Uncertain 当作已调查" in note
    assert "本轮允许的动作：" not in note
    checks = [c for c in result["final_verdict"]["last_check_checks"]
              if c["kind"] in ("closing_gap", "coverage_review")]
    assert {c["kind"] for c in checks} == {"closing_gap", "coverage_review"}
    assert all(c["allows_retest"] for c in checks)
    assert result["expert_call_count"] == 0
    assert len(_review_messages(result)) == 1


def test_all_local_experts_used_final_rewrite_without_call_prompt(tmp_path):
    result, mllm = _run(tmp_path, [
        CALL_TRUFOR, CALL_PIM, NOT_TAMPERED_GENERIC, NOT_TAMPERED_CLEAN,
    ])
    notes = _review_messages(result)
    assert len(notes) == 1
    note = notes[0]
    assert "深判 Not tampered 候选复核" in note
    assert "本轮不要输出工具调用" in note
    assert "<call_" not in note
    assert "只输出一个 <call_x>" not in note
    checks = result["final_verdict"]["last_check_checks"]
    cand_checks = [c for c in checks if c["kind"] == "candidate_exclusion"]
    assert cand_checks
    assert all(c["allows_retest"] is False for c in cand_checks)
    assert all(c["applicable_tools"] == [] for c in cand_checks)
    assert all(c["retest_permission_reason"] == "no_applicable_callable_tool"
               for c in cand_checks)
    assert result["expert_call_count"] == 2
    assert mllm.protocol_modes[-1] == "final"
    audit = result["final_verdict"]["review_action_permission_audit"]
    assert audit["rounds"][0]["permission"]["retest_allowed"] is False
    assert audit["rounds"][0]["model_protocol_mode"] == "final"


def test_budget_insufficient_and_final_validation_pending_force_final():
    entries = [{
        "kind": "candidate_exclusion", "issues": [], "candidate_ids": ["c1"],
        "substantive": True, "applicable_tools": ["pim"],
        "note": "problem", "check": {},
    }]
    budget = _review_permission_decision(
        entries, budget_remaining=False, final_validation_pending=False)
    assert budget["protocol_mode"] == "final"
    assert budget["retest_allowed"] is False
    assert budget["allowed_tools"] == []
    assert entries[0]["allows_retest"] is False
    entries2 = [{
        "kind": "candidate_exclusion", "issues": [], "candidate_ids": ["c1"],
        "substantive": True, "applicable_tools": ["pim"],
        "note": "problem", "check": {},
    }]
    pending = _review_permission_decision(
        entries2, budget_remaining=True, final_validation_pending=True)
    assert pending["protocol_mode"] == "final"
    assert pending["retest_allowed"] is False
    assert entries2[0]["retest_permission_reason"] == (
        "final_label_validation_rewrite_pending")


def test_final_review_permission_refuses_tool_call(tmp_path):
    final_call = '<planning>再补测一次。</planning>\n<call_pim></call_pim>'
    result, mllm = _run(tmp_path, [
        CALL_TRUFOR, CALL_PIM, NOT_TAMPERED_GENERIC,
        final_call, NOT_TAMPERED_CLEAN,
    ])
    assert result["expert_call_count"] == 2
    assert any("只允许重写裁决，不接受新的专家调用" in turn["value"]
               for turn in result["conversation"]
               if turn["from"] == "user")
    audit = result["final_verdict"]["review_action_permission_audit"]
    assert audit["summary"]["permission_refusals"] == 1
    assert audit["rounds"][0]["model_attempts"][0]["refused"] is True
    assert audit["rounds"][0]["model_action"] == "rewrite_verdict"
    assert mllm.protocol_modes[-1] == "final"


class _RetryClient(QwenVLClient):
    def __init__(self, outputs):
        super().__init__(max_retries=2)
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


def test_normal_and_final_format_retry_inherit_protocol_permission():
    bare_verdict = (
        '<verdict>{"verdict": "Uncertain", "local_manipulation": "Uncertain", '
        '"certainty": null, "report": "test"}</verdict>')
    normal = _RetryClient(["<reasoning>缺少动作。</reasoning>", CALL_TRUFOR])
    out = normal.generate("x", [], protocol_mode="normal")
    assert out == CALL_TRUFOR
    nlog = normal.call_log()
    assert len(nlog) == 2 and nlog[0]["valid"] is False
    ncor = nlog[1]["correction_from_previous_attempt"] or ""
    assert "必须包含 <call_*> 或 <verdict>" in ncor
    reasoned_verdict = "<reasoning>修正后的结论。</reasoning>\n" + bare_verdict
    final = _RetryClient([CALL_TRUFOR, reasoned_verdict])
    out = final.generate("x", [], protocol_mode="final")
    assert out == reasoned_verdict
    flog = final.call_log()
    assert len(flog) == 2 and flog[0]["valid"] is False
    fcor = flog[1]["correction_from_previous_attempt"] or ""
    assert "结案/仅重写裁决轮" in fcor
    assert "不要输出 <call_*>" in fcor
    assert fcor != ncor
    # A bare verdict is also rejected on a final turn (§14.199.2c).
    bare_final = _RetryClient([bare_verdict, reasoned_verdict])
    assert bare_final.generate("x", [], protocol_mode="final") == reasoned_verdict
    assert [e["valid"] for e in bare_final.call_log()] == [False, True]


def test_coverage_final_note_has_no_call_prompt_and_main_note_unchanged():
    issues = [
        {"code": "local_manipulation_without_trufor", "value": "Not tampered",
         "tools": ["trufor", "pim"]},
        {"code": "local_uncertain_without_trufor", "tools": ["trufor", "pim"]},
        {"code": "overall_fake_without_support"},
        {"code": "overall_real_with_unmeasured_whole",
         "tools": ["probe"]},
    ]
    main_note = coverage_note(issues)
    assert "<call_trufor>" in main_note
    assert "请先调用其中一位" in main_note
    assert "请先输出一个局部 <call_x> 再结案" in main_note
    final_note = coverage_final_note(issues)
    assert "<call_" not in final_note
    assert "只输出一个 <call_x>" not in final_note
    assert "请先调用" not in final_note
    assert "不能使用“未测量”等非法 local_manipulation 值" in final_note
    assert "不要在有局部测量时" not in final_note


def test_audit_candidate_categories_downgrade_and_unfinished_local():
    strong = {
        "candidate_id": "c1",
        "bbox_normalized_1000": [100, 100, 300, 300],
        "area_fraction": 0.04,
        "sources": ["pim", "trufor"],
        "mean_response": 0.9,
        "reliability": 0.8,
        "per_source": {
            "trufor": {"mean_response": 0.9, "reliability": 0.8,
                       "evidence_id": "E-trufor",
                       "bbox_normalized_1000": [100, 100, 300, 300]},
            "pim": {"mean_response": 0.8, "evidence_id": "E-pim",
                    "bbox_normalized_1000": [105, 105, 295, 295]},
        },
        "overlap": {"high_response_pixels": 100, "mask_iou": 0.5},
    }
    adopted_verdict = {
        "verdict": "Fake", "local_manipulation": "Tampered",
        "suspicious_regions": [
            {"bbox": [100, 100, 300, 300], "evidence": ["E-trufor"]}],
    }
    a = _build_candidate_adoption_audit(
        'c1 支持编辑，bbox [100,100,300,300]。', adopted_verdict, [],
        [strong], [], [])
    rec = a["candidates"][0]
    assert rec["is_strong_candidate"] is True
    assert rec["adopted_as_tampered"] is True
    assert rec["outcome_class"] == "strong_adopted_tampered"
    assert rec["two_local_experts_same_region_support"] is True
    assert a["summary"]["strong_candidates_adopted_as_tampered"] == 1
    generic_verdict = {
        "verdict": "Real", "local_manipulation": "Not tampered",
        "suspicious_regions": [],
    }
    b = _build_candidate_adoption_audit(
        "c1 区域整体自然，未见明显接缝，局部无编辑。", generic_verdict, [],
        [strong], [], [],
        local_investigation={"local_capability_measured": False,
                             "callable_local_tools_at_close": ["pim"],
                             "unfinished_local_investigation_direct_close": True,
                             "direct_close_reason_raw": {
                                 "reasoning": "仅用 PROBE 直接结案"}})
    recb = b["candidates"][0]
    assert recb["discussed_by_model"] is True
    assert recb["outcome_class"] == "strong_not_adopted_exclusion_basis_only"
    assert b["summary"]["unfinished_local_investigation_direct_close"] is True
    assert b["summary"]["local_capability_measured"] is False
    assert b["summary"]["callable_local_tools_at_close"] == ["pim"]
    assert b["summary"]["unfinished_local_investigation_reason_raw"][
        "reasoning"] == "仅用 PROBE 直接结案"
    watermark = _build_candidate_adoption_audit(
        "c1 位于右下角水印，水印文字和边界清楚，已排除。",
        generic_verdict, [], [strong], [], [])
    assert watermark["candidates"][0][
        "existing_specific_exclusion_rule_hit"] is True
    assert watermark["candidates"][0]["outcome_class"] == (
        "strong_not_adopted_specific_rule_hit")
    weak = copy.deepcopy(strong)
    weak["per_source"]["trufor"].update(
        {"mean_response": 0.6, "reliability": 0.4})
    weak["per_source"]["pim"].update({"mean_response": 0.6})
    weak["mean_response"] = 0.6
    weak["reliability"] = 0.4
    e = _build_candidate_adoption_audit(
        "c1 仍有响应，依据视觉判断 Tampered。", adopted_verdict, [],
        [weak], [], [])
    assert e["candidates"][0]["is_strong_candidate"] is False
    assert e["summary"]["no_strong_candidate_but_final_tampered"] is True
    rounds = [
        {"round_index": 0, "verdict": "Fake",
         "local_manipulation": "Tampered", "suspicious_regions": [],
         "evidence_ids": ["E-trufor"], "tools_measured": ["trufor"],
         "local_measurement_present": True, "raw_output": "r0"},
        {"round_index": 1, "verdict": "Fake",
         "local_manipulation": "Uncertain", "suspicious_regions": [],
         "evidence_ids": ["E-trufor"], "tools_measured": ["trufor"],
         "local_measurement_present": True, "raw_output": "r1",
         "received_review_round_id": 0},
    ]
    reviews = [{
        "review_round_id": 0, "source_verdict_round_index": 0,
        "review_entries": [{"kind": "local_closing",
                            "issues": ["tampered_without_strong_candidate"]}],
        "permission": {"protocol_mode": "normal", "retest_allowed": False,
                       "allowed_tools": []},
        "model_action": "rewrite_verdict",
    }]
    f = _build_candidate_adoption_audit(
        "r1", {"verdict": "Fake", "local_manipulation": "Uncertain"},
        [], [], rounds, reviews)
    assert f["summary"]["tampered_downgraded_after_review"] == 1
    assert f["summary"][
        "tampered_downgraded_after_review_without_new_evidence"] == 1
    assert f["summary"][
        "tampered_downgraded_after_review_without_new_evidence_to_uncertain"] == 1
    assert f["downgrade_events_after_review"][0]["from_local"] == "Tampered"
    assert f["downgrade_events_after_review"][0]["to_local"] == "Uncertain"
    assert f["review_rounds"][0]["judgment_after_review"] == "changed"
    assert f["review_rounds"][0]["tools_measured_before_review"] == ["trufor"]
    rounds_fv = [
        {"round_index": 0, "verdict": "Real",
         "local_manipulation": "Tampered", "suspicious_regions": [],
         "evidence_ids": ["E-trufor"], "tools_measured": ["trufor"],
         "raw_output": "r0"},
        {"round_index": 1, "verdict": "Real",
         "local_manipulation": "Uncertain", "suspicious_regions": [],
         "evidence_ids": ["E-trufor"], "tools_measured": ["trufor"],
         "raw_output": "r1", "received_final_validation_feedback": True},
    ]
    g = _build_candidate_adoption_audit(
        "r1", {"verdict": "Real", "local_manipulation": "Uncertain"},
        [], [], rounds_fv, [])
    assert g["summary"]["tampered_downgraded_after_final_validation"] == 1
    assert g["summary"]["tampered_downgraded_after_review"] == 0
    assert len(g["downgrade_events_after_final_validation"]) == 1


def test_audit_fields_present_and_do_not_change_decisions(tmp_path, monkeypatch):
    def make_flow(tag):
        path = tmp_path / f"audit-{tag}.png"
        Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
        mllm = _ProtocolScripted([
            CALL_TRUFOR, NOT_TAMPERED_GENERIC, CALL_PIM, NOT_TAMPERED_CLEAN,
        ])
        experts = {
            "trufor_expert": _Expert("trufor_expert", 0.9, with_map=True),
            "pim_expert": _Expert("pim_expert", 0.8, with_map=True),
        }
        fsm = ForensicStateMachine(
            mllm, experts,
            logger=SessionLogger(sft_dir=str(tmp_path / f"traces-{tag}")),
            request_mode="deep", last_check=True, candidate_exclusion=True)
        return fsm.run(str(path), "Real")

    baseline = make_flow("with-audit")
    trace = json.loads(open(baseline["sft_data_path"], encoding="utf-8").read())
    assert "candidate_adoption_audit" in trace["final_verdict"]
    assert "review_action_permission_audit" in trace["final_verdict"]
    assert "candidate_adoption_audit" in trace["metadata"]
    assert "review_action_permission_audit" in trace["metadata"]

    original = controller_module._build_candidate_adoption_audit
    stub_calls = []

    def stub(*args, **kwargs):
        stub_calls.append(1)
        return {
            "schema": "stub", "candidates": [], "verdict_rounds": [],
            "review_rounds": [], "downgrade_events_after_review": [],
            "downgrade_events_after_final_validation": [],
            "summary": {}, "notes": [],
        }

    monkeypatch.setattr(controller_module,
                        "_build_candidate_adoption_audit", stub)
    without_audit = make_flow("stub-audit")
    monkeypatch.setattr(controller_module,
                        "_build_candidate_adoption_audit", original)
    assert stub_calls == [1]
    for key in ("verdict", "local_manipulation", "report", "synthesis",
                "whole_image_generation"):
        assert baseline["final_verdict"].get(key) == without_audit[
            "final_verdict"].get(key)
    assert baseline["expert_call_count"] == without_audit["expert_call_count"]
    assert [t["source"] for t in baseline["evidence_chain"]] == [
        t["source"] for t in without_audit["evidence_chain"]]
    assert [t["value"] for t in baseline["conversation"]] == [
        t["value"] for t in without_audit["conversation"]]
    audit = baseline["final_verdict"]["review_action_permission_audit"]
    assert audit["summary"]["review_rounds_allowing_retest"] == 1
    assert audit["summary"]["review_rounds_with_model_retest"] == 1
