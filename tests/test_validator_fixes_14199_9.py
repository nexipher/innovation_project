"""§14.199.9 regressions for KI-14199.8-01..05.

All tests are offline/deterministic.  They cover:
* 01 unexecuted-expert status/capability/conditional vs fabricated results;
* 02/03 area coverage, reliability, response and high-response fraction;
* 04 field-located feedback, correction revalidation and adoption;
* 05 LAST CHECK / certainty merge action-permission consistency;
* fast/deep isolation (A3 fast and B2 deep behaviours stay separate).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from PIL import Image

import state_machine.controller as controller_module
from state_machine import halting_v3
from experts.base import BaseExpert, ExpertResult
from mllm.output_protocol import closing_contract_cn, normal_review_contract_cn
from state_machine.controller import (
    ForensicStateMachine,
    _effective_retest_permission,
    _final_validation_feedback,
    _review_permission_decision,
    _review_protocol_footer,
)
from state_machine.validation_pipeline import (
    evaluate_objective_facts,
    format_objective_feedback,
)
from tests.test_validation_pipeline_14189 import (
    CALL_PROBE,
    CALL_TRUFOR,
    REGISTRY,
    SERVED,
    TOOL_NAMES,
    _Expert,
    _Scripted,
    _tracker,
)
from tests.test_deep_review_preserve_coverage_14136 import (
    NOT_TAMPERED_CLEAN,
    NOT_TAMPERED_GENERIC,
)
from utils.certainty import certainty_feedback_body, certainty_note
from utils.evidence_ledger import Ledger
from utils.logger import SessionLogger


# ---------------------------------------------------------------------------
# Issue 01: unexecuted expert meta statements vs fabricated results
# ---------------------------------------------------------------------------

def _empty_ledger():
    return Ledger.from_session(
        [], served=list(SERVED.values()), tool_names=TOOL_NAMES)


@pytest.mark.parametrize("sentence", [
    "PIM 尚未调用，目前仍可用于复核。",
    "PIM 若在同一区域返回高响应，也只能说明存在局部异常。",
    "PIM 仅提供异常热图，不提供图级分数和可靠性图。",
    "即使调用 PIM，也不一定能够解决当前疑点。",
    "PIM 未调用，但 PIM 仅提供异常热图，不提供图级分数和可靠性图。",
    "PIM 尚未测量，但其仅返回异常热图，不提供图级分数和可靠性图，无法补充 trufor 的证据。",
    "已执行记录显示局部工具trufor、pim仍可调用，但本轮为结案轮，不可再调用工具。",
    "当前 TruFor 的所有候选均已排除，PIM 的响应若在相同区域，也需结合原图内容判断，但无证据表明其能改变局部结论。",
    "trufor/pim 尚未测量，且无视觉或证据表明存在局部编辑。",
    "PIM 尚未调用，但画面自然，未见异常。",
    "PIM 若返回高响应，但无法证明编辑。",
    "PROBE 尚未调用，目前仍可用于复核。",
    "TruFor 尚未调用，目前仍可用于复核。",
    "PROBE 若返回高分，也只能支持整体 Fake，不能单独证明局部编辑。",
    "TruFor 若返回高响应，也只能说明存在局部异常。",
    "PROBE 仅返回整图分数，不提供局部热图。",
    "TruFor 仅提供异常热图，不提供图级分数和可靠性图。",
    "PIM 仍可调用，但其仅提供异常图，无置信度图，且无图级分数。",
    "若调用 trufor，其返回的局部编辑分数和异常图可提供更精确的编辑位置和强度。",
    "调用 trufor 后，将根据其返回的局部篡改分数、异常图和置信度图，判断是否存在局部编辑。",
    "此处选择调用trufor，因其可同时返回局部编辑分数、异常图与置信度图。",
    "TruFor 是局部编辑检测工具，可返回局部篡改分数、异常图和置信度图。",
    "其返回的局部篡改分数、异常图和置信度图可提供更精细的证据。",
])
def test_issue01_allowed_meta_and_conditional_statements(sentence):
    findings = _empty_ledger().findings(sentence)
    assert not [f for f in findings if f.get("severity") == "defect"], findings


@pytest.mark.parametrize("sentence,source", [
    ("PIM 返回了低响应。", "pim_expert"),
    ("PIM 未发现异常。", "pim_expert"),
    ("PIM 的热图显示该区域没有编辑。", "pim_expert"),
    ("PIM 在 c1 的响应为0.82。", "pim_expert"),
    ("PIM 尚未调用，但 PIM 返回了低响应。", "pim_expert"),
    ("PIM 尚未调用但返回了低响应。", "pim_expert"),
    ("PIM 尚未调用，但返回了低响应。", "pim_expert"),
    ("PIM 尚未调用，但未发现异常。", "pim_expert"),
    ("PIM 尚未调用，但其响应为0.82。", "pim_expert"),
    ("PIM 尚未调用，然而热图显示没有编辑。", "pim_expert"),
    ("PIM 尚未调用，该热图显示该区域没有编辑。", "pim_expert"),
    ("PIM 尚未调用，其结果显示响应为0.82。", "pim_expert"),
    ("PIM 尚未调用，结果表明该区域没有异常。", "pim_expert"),
    ("若 PIM 返回低响应，则说明没有异常，但 PIM 返回了低响应。", "pim_expert"),
    ("即使未调用 PIM，PIM 未发现异常。", "pim_expert"),
    ("PIM 若返回高响应，则 PIM 未发现异常。", "pim_expert"),
    ("PIM 若返回高响应，但实际返回了低响应。", "pim_expert"),
    ("PIM 仅提供异常热图，不提供图级分数，但 PIM 返回了0.82响应。", "pim_expert"),
    ("PROBE 返回了低分。", "probe_dino_expert"),
    ("PROBE 尚未调用，但 PROBE 的响应为0.91。", "probe_dino_expert"),
    ("PROBE 仅返回整图分数0.91。", "probe_dino_expert"),
    ("TruFor 返回了低响应。", "trufor_expert"),
    ("TruFor 尚未测量，但其图级分数为0.2。", "trufor_expert"),
    ("TruFor 仅返回了一个强候选。", "trufor_expert"),
])
def test_issue01_mixed_or_real_results_still_rejected(sentence, source):
    findings = _empty_ledger().findings(sentence)
    assert any(
        f.get("kind") == "fabricated_expert_result"
        and f.get("source") == source
        and f.get("severity") == "defect"
        for f in findings), findings


# ---------------------------------------------------------------------------
# Candidate / snapshot fixtures for 02, 03, 04
# ---------------------------------------------------------------------------

def _candidate_token(*, source="trufor_expert", call_id="trufor",
                     evidence_id="E-trufor", candidates=None, extra=None):
    candidates = candidates or {
        "c1": (0.688222, 0.639005, 0.222072, 19386),
        "c2": (0.568543, 0.750429, 0.00866, 756),
        "c3": (0.547157, 0.463335, 0.002577, 225),
    }
    expert = source.replace("_expert", "")
    regions = []
    for cid, (mean, rel, area, pixels) in candidates.items():
        stats = {
            "bbox_normalized_1000": [10, 20, 300, 400],
            "evidence_id": evidence_id,
            "mean_response": mean,
            "area_fraction": area,
            "high_response_pixels": pixels,
        }
        if rel is not None:
            stats["reliability"] = rel
        region = {
            "candidate_id": cid,
            "bbox_normalized_1000": [10, 20, 300, 400],
            "sources": [expert],
            "mean_response": mean,
            "area_fraction": area,
            "high_response_pixels": pixels,
            "per_source": {expert: stats},
        }
        if rel is not None:
            region["reliability"] = rel
        regions.append(region)
    token = {
        "source": source, "call_id": call_id,
        "evidence_id": evidence_id, "status": "measured",
        "capability": "local_manipulation", "measurement_scope": "global",
        "raw_metric": 0.630864, "candidate_regions": regions,
        "condition_metadata": {"region_area_ratio": 1.0},
    }
    if extra:
        token.update(extra)
    return token


def _ledger_for_tokens(tokens):
    return Ledger.from_session(
        tokens, served=list(SERVED.values()), tool_names=TOOL_NAMES)


def _defects_ledger(ledger, text):
    return [f for f in ledger.findings(text) if f.get("severity") == "defect"]


def test_issue02_area_reliability_response_binding_and_json_context():
    token = _candidate_token()
    led = _ledger_for_tokens([token])
    assert _defects_ledger(
        led, "区域响应为0.688，同区可靠性为0.639，覆盖图像22.2%。") == []
    reason = (
        '"suspicious_regions": [{"bbox": [293, 109, 832, 674], "reason": '
        '"TruFor 检测到该区域存在局部编辑候选，响应为 0.688（区域响应中等），'
        '同区可靠性为 0.639（较高），覆盖图像 22.2%。该区域包含主要文字，可能'
        '存在局部编辑。", "evidence": ["E-11d7cb54af"]}]')
    assert _defects_ledger(led, reason) == []
    # Genuine wrong numbers are still rejected, including inside JSON quotes.
    assert _defects_ledger(
        led, "区域响应为0.688，同区可靠性为0.639，覆盖图像30.2%。")
    assert _defects_ledger(
        led, "区域响应为0.688，同区可靠性为0.72，覆盖图像22.2%。")
    assert _defects_ledger(led, reason.replace("22.2%", "30.2%"))
    assert _defects_ledger(led, reason.replace("0.639", "0.72"))
    # A prior field cue must not leak to the next independent number.
    assert _defects_ledger(
        led, "同区可靠性为0.639，覆盖图像0.302%。")
    assert _defects_ledger(
        led, "c1 响应为0.688，同区可靠性为0.639，覆盖图像30.2%。")
    # "平均" contains 均 but is not a max/mean comparison cue making an
    # otherwise valid PIM response statement a misattribution.
    assert _defects_ledger(
        led, "其高响应（平均 0.688）与 TruFor 的 c1 候选存在空间包含关系。") == []


def test_issue02_candidate_ownership_across_multiple_candidates():
    token = _candidate_token()
    led = _ledger_for_tokens([token])
    assert _defects_ledger(
        led, "c1 响应为0.688，覆盖图像22.2%；c2 响应为0.569，覆盖图像0.87%；"
             "c3 响应为0.547，覆盖图像0.26%。") == []
    for text in (
        "c2 响应为0.688。",
        "c2 覆盖图像22.2%。",
        "c2 可靠性为0.639。",
    ):
        findings = _defects_ledger(led, text)
        assert findings, text
        assert findings[0]["kind"] == "misattributed_value", findings
        assert "c1" in findings[0]["why"], findings


def test_issue03_area_fraction_inequalities_and_high_response_fraction():
    token = _candidate_token(
        evidence_id="E-trufor",
        candidates={
            "c1": (0.836219, 0.404522, 0.302029, 712228),
            "c2": (0.573581, 0.83172, 0.00016, 377),
            "c3": (0.553584, 0.846013, 7.9e-05, 187),
        })
    led = _ledger_for_tokens([token])
    # 310b final sentence: >0.55 true, <0.02% true (strict boundary with
    # exact 0.016% must pass).
    assert _defects_ledger(
        led, "其他候选 c2、c3 响应均高于 0.55，可靠性高，但响应区域极小"
             "（<0.02%），无实际内容意义，不构成局部编辑证据。") == []
    # The original v1 real numeric error is preserved.
    assert _defects_ledger(led, "c2 响应低于 0.57。")
    assert _defects_ledger(led, "其他候选 c2、c3 响应均低于 0.57。")
    # Strict inequalities stay strict.
    assert _defects_ledger(led, "c2、c3 响应均高于 0.56。")
    assert _defects_ledger(led, "c2 响应区域极小（<0.01%）。")
    # Area wording/units and response/reliability remain distinct.
    assert _defects_ledger(led, "响应区域占图像面积的30.2%。") == []
    assert _defects_ledger(led, "c1 异常区域仅覆盖30.2029%。") == []
    assert _defects_ledger(led, "c1 热区面积小于0.31。") == []
    assert _defects_ledger(led, "c1 热区面积小于0.30。")
    assert _defects_ledger(led, "c1 区域平均响应为0.836219。") == []
    assert _defects_ledger(led, "c1 区域平均响应为0.90。")
    assert _defects_ledger(led, "c1 高响应像素为712228。") == []

    # A compact summary with an actual wrong field attribution must remain
    # checkable (the 0.621 response value belongs to reliability here).
    summary_token = _candidate_token(
        evidence_id="E-summary",
        candidates={
            "c1": (0.609679, 0.621015, 0.024872, 4278),
            "c2": (0.609266, 0.530924, 0.023448, 4033),
            "c3": (0.621540, 0.656695, 0.002186, 376),
        })
    summary_led = _ledger_for_tokens([summary_token])
    summary_defects = _defects_ledger(
        summary_led,
        "TruFor 返回的候选 c1 和 c2 均未达到强档标准（区域响应中等，"
        "最高 0.621，同区可靠性最高 0.621）。")
    assert summary_defects, "compact response/reliability summary must be checked"
    assert summary_defects[0]["kind"] == "misattributed_field"

    # high_response_fraction (PIM spatial summary) is distinct from
    # area_fraction/area_percent.
    pim = _candidate_token(
        source="pim_expert", call_id="pim", evidence_id="E-pim",
        candidates={"c1": (0.8, None, 0.222072, 100)},
        extra={
            "region_summary": {"pim_high_response_fraction_global": 0.302029},
            "pim_region_check": {
                "actual_high_response": {
                    "high_response_pixels_global": 712228}},
        })
    pim_led = _ledger_for_tokens([pim])
    assert _defects_ledger(pim_led, "PIM 高响应像素占比为30.2029%。") == []
    assert _defects_ledger(pim_led, "PIM 高响应像素占比30.2029%。") == []
    assert _defects_ledger(pim_led, "PIM 高响应像素占比为22.2%。")
    assert _defects_ledger(pim_led, "PIM 高响应像素占比为0.302%。")
    assert _defects_ledger(pim_led, "PIM 覆盖图像22.2%。") == []
    assert _defects_ledger(pim_led, "PIM 高响应像素为712228。") == []


# ---------------------------------------------------------------------------
# Issue 04: field location, feedback, revalidation and adoption
# ---------------------------------------------------------------------------

def _raw_with_reasoning(reasoning, verdict):
    return (
        "<reasoning>" + reasoning + "</reasoning>\n<verdict>"
        + json.dumps(verdict, ensure_ascii=False) + "</verdict>")


def test_issue04_reasoning_reported_and_both_locations():
    token = _candidate_token()
    snapshot = _tracker(measured=("trufor",))
    led = _ledger_for_tokens([token])
    base = {
        "verdict": "Uncertain", "local_manipulation": "Uncertain",
        "suspicious_regions": [], "certainty": None,
        "primary_evidence": ["trufor_expert"],
    }
    good_report = "TruFor 已测量（E-trufor），局部证据不足，故局部 Uncertain。"
    bad_report = "局部编辑尚未测量，无法判断。"
    stale_reasoning = "已测量局部编辑（trufor），但局部编辑尚未测量。"

    def evaluate(reasoning, report, suspicious=None):
        verdict = dict(base, report=report)
        if suspicious is not None:
            verdict["suspicious_regions"] = suspicious
        raw = _raw_with_reasoning(reasoning, verdict)
        return evaluate_objective_facts(
            raw, verdict, snapshot, [token],
            capabilities=REGISTRY, tool_names=TOOL_NAMES,
            served_sources=list(SERVED.values()),
            request_mode="deep", has_local_capability=True,
            ledger=led, ledger_findings=led.findings(raw))

    # report correct, reasoning stale -> one finding located at reasoning,
    # feedback says report is already correct and quotes the original sentence.
    res = evaluate(stale_reasoning, good_report)
    defects = [i for i in res["defects"]
               if i["code"] == "local_measured_claimed_unmeasured"]
    assert len(defects) == 1, res["defects"]
    issue = defects[0]
    assert issue["details"]["field"] == "reasoning"
    assert issue["details"]["source_sentence"] == stale_reasoning.rstrip("。")
    assert "reasoning 字段中的“局部编辑尚未测量”" in issue["message"]
    assert "TruFor=E-trufor" in issue["message"]
    assert "report 字段已正确记录该测量" in issue["message"]
    feedback = format_objective_feedback(
        res["defects"], allow_retest=False, request_mode="deep")
    assert "字段/位置：reasoning" not in feedback  # already named inline
    assert "reasoning 字段中的“局部编辑尚未测量”" in feedback
    assert "原句：“" + stale_reasoning.rstrip("。") in feedback
    assert "修正要求：" in feedback
    assert "report 字段已正确记录" in feedback
    assert "结案/仅重写裁决轮" in feedback
    assert "普通调查/裁决协议" not in feedback

    # reasoning correct, report stale -> finding located at report.
    res2 = evaluate("TruFor 已测量（E-trufor），局部 Uncertain。", bad_report)
    report_defects = [i for i in res2["defects"]
                      if i["code"] == "local_measured_claimed_unmeasured"]
    assert len(report_defects) == 1, res2["defects"]
    assert report_defects[0]["details"]["field"] == "report"
    assert "report 字段中的“局部编辑尚未测量”" in report_defects[0]["message"]
    fb2 = format_objective_feedback(
        res2["defects"], allow_retest=False, request_mode="deep")
    assert "原句：“" + bad_report.rstrip("。") in fb2

    # both stale -> two located findings, not deduplicated away.
    res3 = evaluate(stale_reasoning, bad_report)
    both = [i for i in res3["defects"]
            if i["code"] == "local_measured_claimed_unmeasured"]
    assert sorted(i["details"]["field"] for i in both) == [
        "reasoning", "report"]
    assert any("report 字段也存在相同的过时描述" in i["message"]
               for i in both if i["details"]["field"] == "reasoning")

    # structured suspicious_regions.reason is also located precisely.
    res4 = evaluate(
        "TruFor 已测量（E-trufor），局部 Uncertain。", good_report,
        suspicious=[{"bbox": [10, 20, 300, 400],
                     "reason": "局部编辑尚未测量。",
                     "evidence": ["E-trufor"]}])
    struct = [i for i in res4["defects"]
              if i["code"] == "local_measured_claimed_unmeasured"]
    assert len(struct) == 1, res4["defects"]
    assert "suspicious_regions[0].reason" in str(
        struct[0]["details"].get("field"))

    # both corrected -> no defect.
    res5 = evaluate(
        "TruFor 已测量（E-trufor），局部 Uncertain。", good_report)
    assert not [i for i in res5["defects"]
                if i["code"] == "local_measured_claimed_unmeasured"]


def _run_controller(tmp_path, responses, *, experts, request_mode="deep",
                    last_check=False, candidate_exclusion=False,
                    monkeypatch=None, max_turns=None):
    tmp_path.mkdir(parents=True, exist_ok=True)
    path = tmp_path / "case.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    if max_turns is not None and monkeypatch is not None:
        monkeypatch.setattr(controller_module, "MAX_MODEL_TURNS", max_turns)
        monkeypatch.setattr(halting_v3, "MAX_MODEL_TURNS", max_turns)
    client = _Scripted(responses)
    fsm = ForensicStateMachine(
        client, experts,
        logger=SessionLogger(sft_dir=str(tmp_path / "traces")),
        request_mode=request_mode, last_check=last_check,
        candidate_exclusion=candidate_exclusion)
    return fsm.run(str(path), "Real"), client


STALE_REASONING_VERDICT = (
    "<reasoning>TruFor 已测量，但局部编辑尚未测量，因此无法判断局部。</reasoning>\n"
    '<verdict>{"verdict":"Uncertain","local_manipulation":"Uncertain",'
    '"suspicious_regions":[],"certainty":null,'
    '"primary_evidence":["trufor_expert"],'
    '"report":"TruFor 已测量，局部 Uncertain。"}</verdict>')

FIXED_REASONING_VERDICT = (
    "<reasoning>TruFor 已测量，低响应，未见局部编辑。</reasoning>\n"
    '<verdict>{"verdict":"Real","local_manipulation":"Not tampered",'
    '"suspicious_regions":[],"certainty":"High",'
    '"primary_evidence":["trufor_expert"],'
    '"report":"TruFor 已测量，低响应，局部未见编辑，整体真实。"}</verdict>')


def test_issue04_controller_revalidates_latest_candidate(tmp_path):
    result, client = _run_controller(
        tmp_path, [CALL_TRUFOR, STALE_REASONING_VERDICT,
                   FIXED_REASONING_VERDICT],
        experts={"trufor_expert": _Expert("trufor_expert", 0.02,
                                          with_map=True)})
    assert client.protocol_modes == ["normal", "normal", "final"]
    fv = result["final_verdict"]
    assert fv["verdict"] == "Real"
    assert fv["local_manipulation"] == "Not tampered"
    assert fv["report"] == "TruFor 已测量，低响应，局部未见编辑，整体真实。"
    assert fv["report_check"]["verbatim_preserved"] is True
    assert fv["final_status"]["verdict_accepted"] is True
    assert fv["final_status"]["validation_status"] == "pass_after_correction"
    assert fv["evidence_check"]["adopted"] is True
    assert fv["evidence_check"]["status"] == "pass_after_correction"
    assert fv["evidence_check"]["after_correction"] == []
    assert fv["validation_pipeline"]["objective_facts"]["latest"]["status"] == "pass"
    checks = fv["validation_pipeline"]["objective_facts"]["checks"]
    assert checks[0]["status"] == "issues"
    assert checks[0]["issues"][0]["details"]["field"] == "reasoning"
    assert checks[1]["status"] == "pass" and checks[1]["adopted"] is True
    candidates = fv["validation_pipeline"]["candidates"]["candidates"]
    by_id = {c["candidate_id"]: c for c in candidates}
    assert by_id["v1"]["adopted"] is False
    assert by_id["v1"]["rejected_reason"] == "objective_validation_failed"
    assert by_id["v2"]["adopted"] is True
    assert by_id["v2"]["adoption_reason"] == "correction_passed_validation"
    assert by_id["v2"]["raw_output"] == FIXED_REASONING_VERDICT
    assert by_id["v1"]["raw_output"] == STALE_REASONING_VERDICT
    # The correction message named the field, original sentence and actual
    # measured tool/evidence; no stale finding survives into latest.
    feedback = fv["evidence_check"]["correction_note"]
    assert "reasoning 字段中的“局部编辑尚未测量”" in feedback
    assert "原句：“TruFor 已测量，但局部编辑尚未测量，因此无法判断局部”" in feedback
    assert re.search(r"TruFor=E-[0-9a-f]+", feedback)
    assert "report 字段已正确记录该测量" in feedback


def test_issue04_incomplete_correction_not_adopted_wrong_status(tmp_path):
    result, _client = _run_controller(
        tmp_path, [CALL_TRUFOR, STALE_REASONING_VERDICT,
                   STALE_REASONING_VERDICT],
        experts={"trufor_expert": _Expert("trufor_expert", 0.02,
                                          with_map=True)})
    fv = result["final_verdict"]
    assert fv["evidence_check"]["adopted"] is False
    assert fv["evidence_check"]["status"] == "failed"
    assert fv["evidence_check"]["adoption_reason"] == \
        "objective_validation_failed"
    assert fv["final_status"]["verdict_accepted"] is False
    assert fv["final_status"]["correction_attempted"] is True
    assert fv["final_status"]["correction_adopted"] is False
    assert fv["final_status"]["failure_reason"] == \
        "correction_objective_validation_failed"
    after = fv["evidence_check"]["after_correction"]
    assert any(i["code"] == "local_measured_claimed_unmeasured"
               and i["details"]["field"] == "reasoning" for i in after)
    # The old candidate is not silently marked valid either.
    candidates = fv["validation_pipeline"]["candidates"]["candidates"]
    by_id = {c["candidate_id"]: c for c in candidates}
    assert by_id["v1"]["adopted"] is False
    assert by_id["v2"]["adopted"] is False
    assert by_id["v2"]["rejected_reason"] == "objective_validation_failed"


# ---------------------------------------------------------------------------
# Issue 05: permission-consistent feedback and one unified protocol
# ---------------------------------------------------------------------------

def _review_entry(substantive=True, tools=("trufor",)):
    return {
        "kind": "coverage_review", "substantive": substantive,
        "applicable_tools": list(tools),
        "note": "[System: coverage finding]", "check": {},
    }


def test_issue05_permission_and_contract_are_single_source():
    normal_perm = _review_permission_decision(
        [_review_entry(True, ("trufor", "pim"))],
        budget_remaining=True, final_validation_pending=False)
    allow, tools = _effective_retest_permission(normal_perm)
    assert allow is True and tools == ["trufor", "pim"]
    assert normal_perm["allowed_actions"] == [
        "call_one_untried_expert", "rewrite_verdict"]
    normal_footer = _review_protocol_footer(normal_perm, "deep")
    assert "本轮按普通调查/裁决协议执行" in normal_footer
    assert "`trufor`" in normal_footer and "`pim`" in normal_footer
    for forbidden in ("不要调用任何工具", "不要再调用工具", "仅重写裁决轮",
                      "本轮是结案"):
        assert forbidden not in normal_footer

    for entries, budget, final_pending, reason in (
        ([_review_entry(False, ("trufor",))], True, False,
         "rewrite_only_correction"),
        ([_review_entry(True, ("trufor",))], False, False,
         "budget_remaining_insufficient"),
        ([_review_entry(True, ("trufor",))], True, True,
         "final_label_validation_rewrite_pending"),
        ([_review_entry(True, ())], True, False,
         "no_applicable_callable_tool"),
    ):
        perm = _review_permission_decision(
            entries, budget_remaining=budget,
            final_validation_pending=final_pending)
        assert perm["protocol_mode"] == "final"
        assert perm["retest_allowed"] is False
        assert perm["allowed_actions"] == ["rewrite_verdict_only"]
        assert perm["reason"] == reason
        assert _effective_retest_permission(perm) == (False, [])
        footer = _review_protocol_footer(perm, "deep")
        assert "本轮是结案/仅重写裁决轮" in footer
        assert "不要调用任何工具或专家" in footer
        for forbidden in ("普通调查/裁决协议", "继续调查", "仅可使用当前仍可调用"):
            assert forbidden not in footer

    # Pure structured-field correction keeps rewrite-only protocol.
    issues = [{
        "category": "label_consistency", "code": "certainty_invalid",
        "message": "certainty 字段不符合当前正式schema"}]
    rewrite = format_objective_feedback(
        issues, allow_retest=False, request_mode="deep")
    assert "结案/仅重写裁决轮" in rewrite
    assert "普通调查/裁决协议" not in rewrite
    extra = format_objective_feedback(
        issues, extra_final_only=True, request_mode="deep")
    assert "唯一一次额外的 final-only" in extra
    assert "不重新开放调查、不调用专家" in extra
    assert "普通调查/裁决协议" not in extra
    conflict = _final_validation_feedback(
        "Uncertain", "Tampered", extra_final_only=True,
        other_feedback=certainty_feedback_body(
            ["certainty must be null when the overall verdict is Uncertain"]),
        request_mode="deep")
    assert "唯一一次额外的 final-only" in conflict
    for forbidden in ("普通调查/裁决协议", "继续调查", "不要调用任何工具"):
        assert forbidden not in conflict

    # certainty_note retains its backward-compatible standalone contract;
    # the mergeable body carries no action footer at all.
    body = certainty_feedback_body(
        ["certainty must be null when the overall verdict is Uncertain"])
    assert "必须为 null" in body and "confidence" in body
    for forbidden in ("不要调用任何工具", "不要再调用工具", "仅重写裁决轮",
                      "普通调查/裁决协议", "继续调查"):
        assert forbidden not in body
    legacy = certainty_note(
        ["certainty must be null when the overall verdict is Uncertain"])
    assert "<reasoning>" in legacy and "只重新输出" not in legacy


UNCERTAIN_LOW_CERTAINTY = (
    "<reasoning>PROBE 低分，局部尚未测量。</reasoning>\n"
    '<verdict>{"verdict":"Uncertain","local_manipulation":"Uncertain",'
    '"suspicious_regions":[],"certainty":"Low",'
    '"primary_evidence":["probe_dino_expert"],'
    '"report":"整图 PROBE 低分，局部尚未测量。"}</verdict>')

UNCERTAIN_FIXED_AFTER_TRUFOR = (
    "<reasoning>PROBE 低分，已调用 trufor 复核，局部证据不足。</reasoning>\n"
    '<verdict>{"verdict":"Uncertain","local_manipulation":"Uncertain",'
    '"suspicious_regions":[],"certainty":null,'
    '"primary_evidence":["probe_dino_expert","trufor_expert"],'
    '"report":"整图 PROBE 低分，trufor 已测量，局部仍 Uncertain。"}</verdict>')


def _normal_coverage_experts():
    return {
        "probe_dino_expert": _Expert("probe_dino_expert", 0.1),
        "trufor_expert": _Expert("trufor_expert", 0.02, with_map=True),
        "pim_expert": _Expert("pim_expert", 0.02, with_map=True),
    }


def test_issue05_last_check_normal_retest_with_certainty_merge(tmp_path):
    result, client = _run_controller(
        tmp_path,
        [CALL_PROBE, UNCERTAIN_LOW_CERTAINTY, CALL_TRUFOR,
         UNCERTAIN_FIXED_AFTER_TRUFOR],
        experts=_normal_coverage_experts(), last_check=True,
        candidate_exclusion=False)
    assert client.protocol_modes == ["normal", "normal", "normal", "normal"]
    assert result["expert_call_count"] == 2
    fv = result["final_verdict"]
    assert fv["verdict"] == "Uncertain" and fv["certainty"] is None
    assert fv["final_status"]["verdict_accepted"] is True
    msgs = [
        t["value"] for t in result["conversation"]
        if t["from"] == "user" and "LAST CHECK" in t["value"]]
    assert len(msgs) == 1
    message = msgs[0]
    assert "本轮按普通调查/裁决协议执行" in message
    assert "结论字段检查：certainty 与总体标签不一致" in message
    assert "`trufor`" in message and "`pim`" in message
    for forbidden in ("不要调用任何工具", "不要再调用工具", "仅重写裁决轮",
                      "本轮是结案"):
        assert forbidden not in message, forbidden
    audit = fv["review_action_permission_audit"]
    round0 = audit["rounds"][0]
    assert round0["feedback_text"] == message
    assert round0["permission"]["protocol_mode"] == "normal"
    assert round0["permission"]["allowed_actions"] == [
        "call_one_untried_expert", "rewrite_verdict"]
    assert round0["permission"]["allowed_tools"] == ["trufor", "pim"]
    assert round0["allowed_retest"] is True
    assert round0["model_protocol_mode"] == "normal"
    assert round0["model_action"] == "retest"
    assert fv["certainty_check"]["status"] == "pass_after_correction"


def test_issue05_normal_permission_allows_direct_legal_rewrite(tmp_path):
    bad_generic = NOT_TAMPERED_GENERIC.replace(
        '"certainty": "High"', '"certainty": "Very sure"')
    result, client = _run_controller(
        tmp_path,
        [CALL_TRUFOR, bad_generic, NOT_TAMPERED_CLEAN],
        experts={
            "trufor_expert": _Expert("trufor_expert", 0.9, with_map=True),
            "pim_expert": _Expert("pim_expert", 0.8, with_map=True),
        },
        last_check=True, candidate_exclusion=True)
    assert client.protocol_modes == ["normal", "normal", "normal"]
    assert result["expert_call_count"] == 1  # no tool call; direct rewrite
    msgs = [
        t["value"] for t in result["conversation"]
        if t["from"] == "user" and "LAST CHECK" in t["value"]]
    assert len(msgs) == 1
    message = msgs[0]
    assert "本轮按普通调查/裁决协议执行" in message
    assert "结论字段检查：certainty 与总体标签不一致" in message
    assert "`pim`" in message
    for forbidden in ("不要调用任何工具", "不要再调用工具", "仅重写裁决轮",
                      "本轮是结案"):
        assert forbidden not in message, forbidden
    round0 = result["final_verdict"][
        "review_action_permission_audit"]["rounds"][0]
    assert round0["permission"]["protocol_mode"] == "normal"
    assert round0["permission"]["allowed_actions"] == [
        "call_one_untried_expert", "rewrite_verdict"]
    assert round0["permission"]["allowed_tools"] == ["pim"]
    assert round0["model_protocol_mode"] == "normal"
    assert round0["model_action"] == "rewrite_verdict"
    assert result["final_verdict"]["final_status"]["verdict_accepted"] is True


def test_issue05_rewrite_only_merge_has_no_retest_action(tmp_path):
    bad_generic = NOT_TAMPERED_GENERIC.replace(
        '"certainty": "High"', '"certainty": "Very sure"')
    result, client = _run_controller(
        tmp_path,
        [CALL_TRUFOR, bad_generic, NOT_TAMPERED_CLEAN],
        experts={"trufor_expert": _Expert("trufor_expert", 0.9,
                                          with_map=True)},
        last_check=True, candidate_exclusion=True)
    assert client.protocol_modes == ["normal", "normal", "final"]
    msgs = [
        t["value"] for t in result["conversation"]
        if t["from"] == "user" and "LAST CHECK" in t["value"]]
    assert len(msgs) == 1
    message = msgs[0]
    assert "本轮是结案/仅重写裁决轮" in message
    assert "不要调用任何工具或专家" in message
    for forbidden in ("普通调查/裁决协议", "继续调查", "仅可使用当前仍可调用",
                      "不要再调用工具"):
        assert forbidden not in message, forbidden
    round0 = result["final_verdict"][
        "review_action_permission_audit"]["rounds"][0]
    assert round0["permission"]["protocol_mode"] == "final"
    assert round0["permission"]["allowed_actions"] == ["rewrite_verdict_only"]
    assert round0["permission"]["allowed_tools"] == []
    assert round0["allowed_retest"] is False
    assert round0["model_protocol_mode"] == "final"
    assert round0["model_action"] == "rewrite_verdict"
    assert result["expert_call_count"] == 1


def test_issue05_budget_exhausted_and_forced_keep_no_tool_contract(
        tmp_path, monkeypatch):
    # Budget exhausted is decided before any review footer is generated.
    perm = _review_permission_decision(
        [_review_entry(True, ("pim",))],
        budget_remaining=False, final_validation_pending=False)
    assert _effective_retest_permission(perm) == (False, [])
    footer = _review_protocol_footer(perm, "deep")
    assert "本轮是结案/仅重写裁决轮" in footer
    assert "不要调用任何工具或专家" in footer
    assert "继续调查" not in footer and "普通调查/裁决协议" not in footer

    # Forced closing turn (one-turn budget) still uses the closing contract.
    result, client = _run_controller(
        tmp_path,
        [CALL_PROBE,
         '<reasoning>证据不足。</reasoning>\n<verdict>'
         '{"verdict":"Uncertain","local_manipulation":"Uncertain",'
         '"suspicious_regions":[],"certainty":null,'
         '"primary_evidence":["probe_dino_expert"],"report":"证据不足。"}'
         '</verdict>'],
        experts=_normal_coverage_experts(), monkeypatch=monkeypatch,
        max_turns=1)
    assert client.protocol_modes[-1] == "final"
    assert result["final_verdict"]["conclusion"]["source"] == "closing_turn"
    user_msgs = [t["value"] for t in result["conversation"]
                 if t["from"] == "user" and "结案输出格式" in t["value"]]
    assert user_msgs
    assert all("结案/仅重写裁决轮" in m for m in user_msgs)
    assert any("不要调用任何工具" in m or "不要输出 <call_*>" in m
               for m in user_msgs)


def test_issue05_standalone_certainty_rewrite_only_feedback(tmp_path):
    low = (
        "<reasoning>证据不足。</reasoning>\n"
        '<verdict>{"verdict": "Uncertain", "local_manipulation": "Uncertain",'
        ' "suspicious_regions": [], "certainty": "Low",'
        ' "primary_evidence": ["probe_dino_expert"], "report": "证据不足。"}'
        "</verdict>")
    fixed = (
        "<reasoning>证据仍不足。</reasoning>\n"
        '<verdict>{"verdict": "Uncertain", "local_manipulation": "Uncertain",'
        ' "suspicious_regions": [], "certainty": null,'
        ' "primary_evidence": ["probe_dino_expert"], "report": "证据不足。"}'
        "</verdict>")
    experts = {"probe_dino_expert": _Expert("probe_dino_expert", 0.2)}
    result, client = _run_controller(
        tmp_path, [CALL_PROBE, low, fixed], experts=experts)
    assert client.protocol_modes == ["normal", "normal", "final"]
    fb = result["final_verdict"]["certainty_check"]["feedback"]
    assert "结论字段检查" in fb
    assert "本轮是结案/仅重写裁决轮" in fb
    assert "不要调用任何工具或专家" in fb
    assert "普通调查/裁决协议" not in fb
    for forbidden in ("继续调查", "仅可使用当前仍可调用", "不要再调用工具"):
        assert forbidden not in fb


def test_fast_deep_isolation_for_retest_contract_and_certainty(tmp_path):
    # Fast mode still allows retest when callable tools exist, uses fast
    # schema, and never runs the deep certainty correction.
    fast_ok = ('<reasoning>PROBE 低分。</reasoning>\n<verdict>'
               '{"verdict":"Real","report":"PROBE 低分，整体真实。"}</verdict>')
    result, client = _run_controller(
        tmp_path,
        [CALL_PROBE, fast_ok],
        experts={"probe_dino_expert": _Expert("probe_dino_expert", 0.1)},
        request_mode="fast")
    assert client.protocol_modes == ["normal", "normal"]
    fv = result["final_verdict"]
    assert fv["verdict"] == "Real"
    assert fv.get("certainty_check") is None
    assert "certainty" not in fv
    assert fv["final_status"]["verdict_accepted"] is True

    # Permission helper itself is mode-independent; contract text is mode
    # specific and contains no deep fields in fast mode.
    perm = _review_permission_decision(
        [_review_entry(True, ("trufor",))],
        budget_remaining=True, final_validation_pending=False)
    fast_footer = _review_protocol_footer(perm, "fast")
    deep_footer = _review_protocol_footer(perm, "deep")
    assert "本轮按普通调查/裁决协议执行" in fast_footer
    assert "verdict、report" in fast_footer
    assert "certainty" not in fast_footer
    assert "local_manipulation" not in fast_footer
    assert "certainty" in deep_footer
    assert "local_manipulation" in deep_footer
    # Fast objective feedback uses fast schema only when retest is permitted.
    issue = [{"category": "measurement_state",
              "code": "unmeasured_tool_claimed_measured",
              "message": "局部工具尚未调用，但结案文本声称已返回结果。"}]
    fast_retest = format_objective_feedback(
        issue, allow_retest=True, allowed_tools=["trufor"],
        request_mode="fast")
    assert "普通调查/裁决协议" in fast_retest
    assert "certainty" not in fast_retest
    assert "local_manipulation" not in fast_retest
