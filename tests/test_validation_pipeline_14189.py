"""§14.189: unified always-on objective validation and closing flow."""
from __future__ import annotations

import copy
import json

import numpy as np
import pytest
from PIL import Image

from experts.base import BaseExpert, ExpertResult
from experts.capabilities import load_registry
from state_machine import controller as controller_module
from state_machine.controller import (
    ForensicStateMachine,
    _last_check_evidence_key,
    _structured_region_citation_findings,
)
from state_machine.investigation_state import InvestigationTracker
from state_machine.validation_pipeline import (
    ValidationCandidateManager,
    evaluate_objective_facts,
    validate_measurement_state,
)
from utils.evidence_ledger import Ledger
from utils.logger import SessionLogger

REGISTRY = load_registry()
SERVED = {
    "probe": "probe_dino_expert",
    "trufor": "trufor_expert",
    "pim": "pim_expert",
}
TOOL_NAMES = {source: call for call, source in SERVED.items()}


class _Expert(BaseExpert):
    counter_explanation = ""

    def __init__(self, source_name: str, score: float, *, with_map=False,
                 fail: bool = False):
        self.source_name = source_name
        self.evidence_name = "mock_score"
        self.score = score
        self._map = None
        self._conf = None
        self.fail = fail
        if with_map:
            anomaly = np.zeros((64, 64), dtype=np.float32)
            anomaly[20:40, 20:40] = score
            self._map = anomaly
            self._conf = np.full((64, 64), 0.8, dtype=np.float32)

    def analyze(self, img_patch):
        if self.fail:
            raise RuntimeError("mock expert failure")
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


class _Scripted:
    def __init__(self, responses):
        self._responses = list(responses)
        self._index = 0
        self.protocol_modes = []
        self.inputs = []
        self.calls = []

    def generate(self, image_path, history, protocol_mode="normal"):
        value = self._responses[min(self._index, len(self._responses) - 1)]
        self._index += 1
        self.protocol_modes.append(protocol_mode)
        self.inputs.append(list(history))
        self.calls.append(list(history))
        return value

    def reset(self):
        self._index = 0
        self.protocol_modes = []
        self.inputs = []
        self.calls = []

    @property
    def name(self):
        return "scripted-14189"

    @property
    def mode(self):
        return "scripted"


CALL_TRUFOR = (
    "<planning>\nSuspected Region: none\n</planning>\n"
    "<call_trufor></call_trufor>")
CALL_PIM = (
    "<planning>\nSuspected Region: none\n</planning>\n"
    "<call_pim></call_pim>")
CALL_PROBE = (
    "<planning>\nSuspected Region: none\n</planning>\n"
    "<call_probe></call_probe>")


def _verdict(payload: dict) -> str:
    return ("<reasoning>" + str(payload.pop("_reasoning", "已检查证据。"))
            + "</reasoning>\n<verdict>"
            + json.dumps(payload, ensure_ascii=False) + "</verdict>")


def _run(tmp_path, responses, *, mode="deep", last_check=False,
         experts=None, max_turns=None, max_experts=None, monkeypatch=None):
    path = tmp_path / f"case_{mode}.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    if max_turns is not None and monkeypatch is not None:
        monkeypatch.setattr(controller_module, "MAX_MODEL_TURNS", max_turns)
    if max_experts is not None and monkeypatch is not None:
        monkeypatch.setattr(controller_module, "MAX_EXPERT_CALLS", max_experts)
    mllm = _Scripted(responses)
    experts = experts or {
        "probe_dino_expert": _Expert("probe_dino_expert", 0.2),
        "trufor_expert": _Expert("trufor_expert", 0.9, with_map=True),
        "pim_expert": _Expert("pim_expert", 0.8, with_map=True),
    }
    fsm = ForensicStateMachine(
        mllm, experts,
        logger=SessionLogger(sft_dir=str(tmp_path / f"traces_{mode}")),
        request_mode=mode, last_check=last_check,
        candidate_exclusion=False,
    )
    return fsm.run(str(path), "Fake"), mllm


def _tracker(measured=(), failed=(), *, budget_exhausted=False):
    tracker = InvestigationTracker(
        REGISTRY, {"trufor": "trufor_expert", "pim": "pim_expert",
                   "probe": "probe_dino_expert"})
    for call_id in measured:
        tracker.record_measurement(
            call_id, evidence_id=f"E-{call_id}", expert=SERVED[call_id])
    for call_id in failed:
        tracker.record_failure(
            call_id, reason="timeout", expert=SERVED[call_id])
    if budget_exhausted:
        tracker.update_execution_context(
            budget_exhausted=True, tools_allowed=False,
            forced_closure=True, restriction_reason="budget_exhausted")
    return tracker.snapshot(turn=3, include_history=False)


def _tokens_for(measured=(), failed=()):
    tokens = []
    for call_id in measured:
        tokens.append({
            "source": SERVED[call_id], "call_id": call_id,
            "evidence_id": f"E-{call_id}", "status": "measured",
            "capability": REGISTRY.binding(call_id).capability,
            "raw_metric": 0.9, "strength": 0.9, "reliability": 0.8,
            "support": "AI-generated",
        })
    for call_id in failed:
        tokens.append({
            "source": SERVED[call_id], "call_id": call_id,
            "evidence_id": f"E-{call_id}", "status": "failed",
            "capability": REGISTRY.binding(call_id).capability,
            "reason": "timeout",
        })
    return tokens


def _objective(raw_output, candidate, tracker_snapshot, tokens):
    ledger = Ledger.from_session(
        tokens, served=list(SERVED.values()), tool_names=TOOL_NAMES)
    return evaluate_objective_facts(
        raw_output, candidate, tracker_snapshot, tokens,
        capabilities=REGISTRY, tool_names=TOOL_NAMES,
        served_sources=list(SERVED.values()),
        ledger=ledger, ledger_findings=ledger.findings(raw_output))


# 1. measured-but-claims-unmeasured
def test_measured_but_claims_unmeasured_is_detected():
    snapshot = _tracker(measured=("trufor",))
    tokens = _tokens_for(measured=("trufor",))
    raw = "<reasoning>局部编辑未被测量，因此无法确认。</reasoning>"
    findings = validate_measurement_state(
        raw, {}, snapshot, capabilities=REGISTRY,
        tool_names=TOOL_NAMES, served_sources=list(SERVED.values()))
    assert any(f["code"] == "local_measured_claimed_unmeasured"
               for f in findings)
    result = _objective(raw, {}, snapshot, tokens)
    assert result["status"] == "issues"
    assert result["measurement_state"]["status"] == "issues"
    # Works with LAST CHECK off: controller sends a correction, does not
    # silently normalize the report.
    stale = _verdict({
        "_reasoning": "局部编辑未被测量，因此无法确认。",
        "verdict": "Uncertain", "local_manipulation": "Uncertain",
        "certainty": None, "primary_evidence": [],
        "suspicious_regions": [], "report": "局部编辑未被测量。"})
    clean = _verdict({
        "_reasoning": "TruFor 已测量，现有局部证据有限但测量已完成。",
        "verdict": "Uncertain", "local_manipulation": "Uncertain",
        "certainty": None, "primary_evidence": ["trufor_expert"],
        "suspicious_regions": [], "report": "TruFor 已测量，局部证据有限。"})


def test_stale_measurement_report_corrected_with_last_check_off(tmp_path):
    stale = _verdict({
        "_reasoning": "局部编辑未被测量，因此无法确认。",
        "verdict": "Uncertain", "local_manipulation": "Uncertain",
        "certainty": None, "primary_evidence": [],
        "suspicious_regions": [], "report": "局部编辑未被测量。"})
    clean = _verdict({
        "_reasoning": "TruFor 已测量；现有局部证据不足，因此保持 Uncertain。",
        "verdict": "Uncertain", "local_manipulation": "Uncertain",
        "certainty": None, "primary_evidence": ["trufor_expert"],
        "suspicious_regions": [], "report": "TruFor 已测量，局部证据不足。"})
    result, _ = _run(
        tmp_path, [CALL_TRUFOR, stale, clean], last_check=False)
    final = result["final_verdict"]
    assert "last_check_checks" not in final
    feedback = [t["value"] for t in result["conversation"]
                if t["from"] == "user" and "客观事实校验" in t["value"]]
    assert len(feedback) == 1
    assert "TruFor" in feedback[0] and "已测量" in feedback[0]
    assert final["verdict"] == "Uncertain"
    assert final["report"] == "TruFor 已测量，局部证据不足。"
    assert final["report_check"]["verbatim_preserved"] is True
    assert final["validation_pipeline"]["objective_facts"]["status"] == "pass"
    assert final["conclusion"]["source"] == "correction"
    checks = final["validation_pipeline"]["objective_facts"]["checks"]
    assert any(c["status"] == "issues" for c in checks)
    assert checks[-1]["adopted"] is True


# 2. unmeasured expert claimed to return result / primary evidence
def test_unmeasured_expert_result_and_primary_evidence_flagged():
    snapshot = _tracker(measured=("trufor",))
    tokens = _tokens_for(measured=("trufor",))
    raw = ("<reasoning>PIM 已返回高分结果，支持局部编辑。</reasoning>\n"
           "<verdict>{\"verdict\":\"Fake\","
           "\"primary_evidence\":[\"pim_expert\"],"
           "\"report\":\"PIM 已返回结果。\"}</verdict>")
    result = _objective(raw, {
        "verdict": "Fake", "primary_evidence": ["pim_expert"],
        "report": "PIM 已返回结果。"}, snapshot, tokens)
    codes = {i["code"] for i in result["defects"]}
    assert "unmeasured_tool_claimed_measured" in codes
    assert "primary_evidence_unmeasured_expert" in codes


# 3. measured-but-insufficient valid wording passes
def test_insufficient_evidence_wording_is_not_flagged():
    snapshot = _tracker(measured=("trufor",))
    for text in (
        "未发现明确局部编辑证据，现有测量不足以确认局部篡改。",
        "现有局部测量不足以确认局部编辑，局部为 Uncertain。",
        "未发现明显编辑痕迹，但这只是证据判断，需保持谨慎。",
    ):
        findings = validate_measurement_state(
            text, {}, snapshot, capabilities=REGISTRY,
            tool_names=TOOL_NAMES, served_sources=list(SERVED.values()))
        assert findings == [], (text, findings)


# 4. TruFor measured/PIM uncalled normal status is valid
def test_per_expert_truthful_status_is_not_flagged():
    snapshot = _tracker(measured=("trufor",))
    for text in (
        "TruFor 已测量，PIM 尚未调用；已有局部测量。",
        "PIM 未调用，TruFor 已提供局部测量。",
    ):
        findings = validate_measurement_state(
            text, {}, snapshot, capabilities=REGISTRY,
            tool_names=TOOL_NAMES, served_sources=list(SERVED.values()))
        assert findings == [], (text, findings)


# 5. failed vs budget-exhausted vs untried distinctions
def test_failed_unmeasured_budget_states_are_distinguished():
    failed_snap = _tracker(failed=("trufor",))
    failed_tokens = _tokens_for(failed=("trufor",))
    claimed = validate_measurement_state(
        "TruFor 已测得有效响应 0.9。", {}, failed_snap,
        capabilities=REGISTRY, tool_names=TOOL_NAMES,
        served_sources=list(SERVED.values()))
    assert [f["code"] for f in claimed] == ["failed_tool_claimed_measured"]
    truthful = validate_measurement_state(
        "TruFor 执行失败，没有有效测量。", {}, failed_snap,
        capabilities=REGISTRY, tool_names=TOOL_NAMES,
        served_sources=list(SERVED.values()))
    assert truthful == []
    failed_result = _objective(
        "TruFor 已测得有效响应 0.9。", {}, failed_snap, failed_tokens)
    assert any(i["code"] == "failed_tool_claimed_measured"
               for i in failed_result["defects"])

    untried_snap = _tracker(measured=("trufor",))
    untried_tokens = _tokens_for(measured=("trufor",))
    claimed_pim = validate_measurement_state(
        "PIM 已返回候选 c3。", {}, untried_snap,
        capabilities=REGISTRY, tool_names=TOOL_NAMES,
        served_sources=list(SERVED.values()))
    assert [f["code"] for f in claimed_pim] == [
        "unmeasured_tool_claimed_measured"]
    truthful_pim = validate_measurement_state(
        "PIM 尚未调用，因此局部仍不完整。", {}, untried_snap,
        capabilities=REGISTRY, tool_names=TOOL_NAMES,
        served_sources=list(SERVED.values()))
    assert truthful_pim == []

    # Budget exhausted: "not called due to budget" is not a failed measurement
    # and "all tools exhausted" is not misread as a factual conflict when
    # budget is the actual blocking reason.
    budget_snap = _tracker(measured=("trufor",), budget_exhausted=True)
    budget_findings = validate_measurement_state(
        "PIM 因预算耗尽未调用，并非测量失败。", {}, budget_snap,
        capabilities=REGISTRY, tool_names=TOOL_NAMES,
        served_sources=list(SERVED.values()))
    assert budget_findings == []
    exhausted = validate_measurement_state(
        "所有可用工具均已耗尽。", {}, budget_snap,
        capabilities=REGISTRY, tool_names=TOOL_NAMES,
        served_sources=list(SERVED.values()))
    assert exhausted == []
    avail = validate_measurement_state(
        "所有可用工具均已耗尽。", {}, untried_snap,
        capabilities=REGISTRY, tool_names=TOOL_NAMES,
        served_sources=list(SERVED.values()))
    assert [f["code"] for f in avail] == ["available_tools_claimed_exhausted"]


# 6. region/spatial facts
def test_region_spatial_citation_errors_aggregate():
    trufor = {
        "source": "trufor_expert", "call_id": "trufor",
        "evidence_id": "E-aa11bb22", "status": "measured",
        "capability": "local_manipulation",
        "candidate_regions": [{
            "candidate_id": "c1", "bbox_normalized_1000": [100, 100, 300, 300],
            "sources": ["trufor"], "mean_response": 0.90,
            "per_source": {"trufor": {
                "bbox_normalized_1000": [100, 100, 300, 300],
                "evidence_id": "E-aa11bb22", "mean_response": 0.90,
                "reliability": 0.80}},
        }],
    }
    verdict = {
        "verdict": "Fake", "local_manipulation": "Tampered",
        "suspicious_regions": [{
            "bbox": [100, 100, 300, 300],
            "reason": "TruFor 与 PIM 同区支持该区域",
            "evidence": ["E-aa11bb22", "E-cc33dd44"],
        }],
        "report": "局部存在编辑证据。",
    }
    raw = ("<reasoning>TruFor c1 与 PIM c2 同区重叠并共同支持。</reasoning>"
           + "<verdict>" + json.dumps(verdict, ensure_ascii=False)
           + "</verdict>")
    structured = _structured_region_citation_findings(
        raw, verdict, None, [trufor])
    assert structured
    snapshot = _tracker(measured=("trufor",))
    ledger = Ledger.from_session([trufor], served=list(SERVED.values()),
                                 tool_names=TOOL_NAMES)
    result = evaluate_objective_facts(
        raw, verdict, snapshot, [trufor], capabilities=REGISTRY,
        tool_names=TOOL_NAMES, served_sources=list(SERVED.values()),
        ledger=ledger, ledger_findings=ledger.findings(raw),
        structured_region_findings=structured)
    assert result["region_spatial"]["status"] == "issues"
    assert any(issue["category"] == "region_spatial"
               for issue in result["defects"])


# 7. rule threshold vs actual measured values
def test_rule_threshold_and_fabricated_value_flagged():
    tokens = [{
        "source": "trufor_expert", "call_id": "trufor",
        "evidence_id": "E-real", "status": "measured",
        "capability": "local_manipulation",
        "raw_metric": 0.42, "strength": 0.42, "reliability": 0.55,
        "support": "Real",
        "candidate_regions": [{
            "candidate_id": "c1", "bbox_normalized_1000": [100, 100, 300, 300],
            "sources": ["trufor"], "mean_response": 0.42,
            "reliability": 0.55,
            "per_source": {"trufor": {
                "bbox_normalized_1000": [100, 100, 300, 300],
                "evidence_id": "E-real", "mean_response": 0.42,
                "reliability": 0.55}},
        }],
    }]
    snapshot = _tracker(measured=("trufor",))
    raw = ("<reasoning>TruFor 响应为 0.95，超过强候选阈值 0.3，"
           "支持局部编辑。</reasoning>\n<verdict>"
           "{\"verdict\":\"Fake\",\"local_manipulation\":\"Tampered\","
           "\"primary_evidence\":[\"E-real\"],\"report\":\"阈值满足。\"}</verdict>")
    ledger = Ledger.from_session(tokens, served=list(SERVED.values()),
                                 tool_names=TOOL_NAMES)
    findings = ledger.findings(raw)
    assert any(f.get("severity") == "defect" for f in findings)
    result = evaluate_objective_facts(
        raw, {"verdict": "Fake", "local_manipulation": "Tampered",
              "primary_evidence": ["E-real"], "report": "阈值满足。"},
        snapshot, tokens, capabilities=REGISTRY, tool_names=TOOL_NAMES,
        served_sources=list(SERVED.values()),
        ledger=ledger, ledger_findings=findings)
    assert result["status"] == "issues"
    assert any(i["category"] == "evidence_citation"
               for i in result["defects"])


# 8. Tampered vs overall conflict independent of LAST CHECK
def test_label_conflict_is_objective_and_independent_of_last_check(tmp_path):
    conflict = _verdict({
        "_reasoning": "局部专家在具体内容区域给出强响应，但总体仍写 Uncertain。",
        "verdict": "Uncertain", "local_manipulation": "Tampered",
        "suspicious_regions": [], "certainty": None,
        "primary_evidence": ["trufor_expert"],
        "synthesis": "局部 Tampered 与总体 Uncertain 冲突。",
        "report": "局部存在编辑证据，但总体未写 Fake。"})
    conflict_rt = _verdict({
        "_reasoning": "局部强响应，但总体写 Real。",
        "verdict": "Real", "local_manipulation": "Tampered",
        "suspicious_regions": [], "certainty": "Medium",
        "primary_evidence": ["trufor_expert"],
        "synthesis": "冲突。", "report": "局部 Tampered 但总体 Real。"})
    clean = _verdict({
        "_reasoning": "局部强响应，总体 Fake。",
        "verdict": "Fake", "local_manipulation": "Tampered",
        "suspicious_regions": [], "certainty": "Medium",
        "primary_evidence": ["trufor_expert"],
        "synthesis": "局部与总体一致。", "report": "局部编辑成立，总体 Fake。"})
    snapshot = _tracker(measured=("trufor",))
    tokens = _tokens_for(measured=("trufor",))
    for payload, label in ((conflict, "Uncertain"), (conflict_rt, "Real")):
        parsed = {"verdict": label, "local_manipulation": "Tampered",
                  "suspicious_regions": [], "primary_evidence": ["trufor_expert"],
                  "report": "x"}
        result = _objective(parsed["verdict"], parsed, snapshot, tokens)
        assert any(i["code"] == "local_tampered_overall_not_fake"
                   for i in result["defects"])
    result, _ = _run(
        tmp_path, [CALL_TRUFOR, conflict, clean], last_check=False)
    final = result["final_verdict"]
    assert "last_check_checks" not in final
    notes = [t["value"] for t in result["conversation"]
             if t["from"] == "user" and "最终裁决一致性校验" in t["value"]]
    assert notes
    assert final["verdict"] == "Fake"
    assert final["local_manipulation"] == "Tampered"
    assert final["verdict_validation"]["status"] == "pass_after_correction"


# 9. objective validation works with LAST CHECK off (citation correction)
def test_citation_objective_validation_runs_with_last_check_off(tmp_path):
    bad = _verdict({
        "_reasoning": "TruFor 的响应为 0.99，支持局部编辑。",
        "verdict": "Fake", "local_manipulation": "Tampered",
        "suspicious_regions": [], "certainty": "High",
        "primary_evidence": ["E-fake9999"],
        "synthesis": "局部编辑成立。", "report": "TruFor 响应 0.99。"})
    good = _verdict({
        "_reasoning": "TruFor 已测量；下方热区与结构不一致，支持局部编辑。",
        "verdict": "Fake", "local_manipulation": "Tampered",
        "suspicious_regions": [],
        "certainty": "High", "primary_evidence": ["trufor_expert"],
        "synthesis": "局部编辑成立。", "report": "TruFor 热区支持局部编辑。"})
    result, _ = _run(tmp_path, [CALL_TRUFOR, bad, good], last_check=False)
    final = result["final_verdict"]
    assert "last_check_checks" not in final
    assert final["evidence_check"]["status"] == "pass_after_correction"
    assert final["validation_pipeline"]["objective_facts"]["status"] == "pass"
    assert final["report"] == "TruFor 热区支持局部编辑。"


# 10. same-evidence repeated feedback: LAST CHECK dedup does not exempt
# objective validation
def test_last_check_dedup_does_not_skip_objective_revalidation(tmp_path):
    stale = _verdict({
        "_reasoning": "TruFor 未测量，所以局部不能确认编辑。",
        "verdict": "Real", "local_manipulation": "Not tampered",
        "suspicious_regions": [], "certainty": "High",
        "primary_evidence": [],
        "synthesis": "整图真实，局部未测量。",
        "report": "未调用 TruFor，局部 Not tampered。"})
    clean = _verdict({
        "_reasoning": "TruFor 已测量；c1 位于水印，可解释热区。",
        "verdict": "Real", "local_manipulation": "Not tampered",
        "suspicious_regions": [], "certainty": "High",
        "primary_evidence": ["trufor_expert"],
        "synthesis": "整图真实，局部 c1 水印可解释。",
        "report": "TruFor 已测量；c1 水印可解释。"})
    result, _ = _run(
        tmp_path, [CALL_TRUFOR, stale, stale, clean],
        last_check=True,
        experts={
            "trufor_expert": _Expert("trufor_expert", 0.9, with_map=True),
            "pim_expert": _Expert("pim_expert", 0.8, with_map=True),
        })
    final = result["final_verdict"]
    local_checks = [c for c in final.get("last_check_checks", [])
                    if c.get("kind") == "local_closing"]
    assert len(local_checks) == 1  # LAST CHECK feedback deduped
    obj_checks = final["validation_pipeline"]["objective_facts"]["checks"]
    stale_checks = [c for c in obj_checks
                    if c.get("status") == "issues"
                    and any(i.get("category") == "measurement_state"
                            for i in c.get("issues") or [])]
    assert len(stale_checks) >= 2  # revalidated on both formal verdicts
    assert final["verdict"] == "Real"
    assert final["report"] == "TruFor 已测量；c1 水印可解释。"


# 11. new evidence re-evaluates and resets LAST CHECK evidence state
def test_new_evidence_changes_evidence_key_and_rechecks():
    before = _tracker(measured=("trufor",))
    after = _tracker(measured=("trufor", "pim"))
    keys_before = tuple(sorted(
        before["local_investigation"]["measurements"][i]["evidence_id"]
        for i in range(len(before["local_investigation"]["measurements"]))))
    keys_after = tuple(sorted(
        after["local_investigation"]["measurements"][i]["evidence_id"]
        for i in range(len(after["local_investigation"]["measurements"]))))
    assert keys_before != keys_after
    assert _last_check_evidence_key(_tokens_for(measured=("trufor",))) != (
        _last_check_evidence_key(_tokens_for(measured=("trufor", "pim"))))
    # After new evidence the same stale phrase is still detected.
    findings = validate_measurement_state(
        "TruFor 尚未调用。", {}, after, capabilities=REGISTRY,
        tool_names=TOOL_NAMES, served_sources=list(SERVED.values()))
    assert any(f["code"] == "measured_tool_claimed_not_called"
               for f in findings)


# 12. multiple simultaneous issues merged into one feedback
def test_multi_issue_objective_and_last_check_merged_one_feedback(tmp_path):
    stale_bad_primary = _verdict({
        "_reasoning": "TruFor 未测量，局部整体自然。",
        "verdict": "Real", "local_manipulation": "Not tampered",
        "suspicious_regions": [], "certainty": "High",
        "primary_evidence": ["E-deadbeef"],
        "synthesis": "整图真实，局部未见异常。",
        "report": "未调用 TruFor，局部 Not tampered。"})
    clean = _verdict({
        "_reasoning": "TruFor 已测量；c1 位于水印，可解释热区。",
        "verdict": "Real", "local_manipulation": "Not tampered",
        "suspicious_regions": [], "certainty": "High",
        "primary_evidence": ["trufor_expert"],
        "synthesis": "整图真实，局部 c1 水印可解释。",
        "report": "TruFor 已测量；c1 水印可解释。"})
    result, mllm = _run(
        tmp_path, [CALL_TRUFOR, stale_bad_primary, clean],
        last_check=True,
        experts={
            "trufor_expert": _Expert("trufor_expert", 0.9, with_map=True),
            "pim_expert": _Expert("pim_expert", 0.8, with_map=True),
        })
    feedback = [t["value"] for t in result["conversation"]
                if t["from"] == "user"
                and ("LAST CHECK" in t["value"]
                     or "客观事实校验" in t["value"])]
    assert len(feedback) == 1
    assert "深判局部结案复核" in feedback[0]
    assert "E-deadbeef" in feedback[0] or "primary_evidence" in feedback[0]
    assert result["final_verdict"]["verdict"] == "Real"
    assert result["final_verdict"]["report"] == "TruFor 已测量；c1 水印可解释。"
    assert result["model_turn_count"] == 3


# 13/14. correction failure does not overwrite prior verdict; both invalid
# explicit failure
def test_correction_failure_does_not_overwrite_prior_valid_verdict(tmp_path):
    bad = _verdict({
        "_reasoning": "TruFor 响应 0.99 支持局部编辑。",
        "verdict": "Fake", "local_manipulation": "Tampered",
        "suspicious_regions": [], "certainty": "High",
        "primary_evidence": ["E-fake9999"],
        "synthesis": "局部编辑成立。", "report": "TruFor 响应 0.99。"})
    result, mllm = _run(
        tmp_path, [CALL_TRUFOR, bad, bad], last_check=False)
    final = result["final_verdict"]
    assert final["verdict"] == "Fake"
    assert final["local_manipulation"] == "Tampered"
    assert final["report"] == "TruFor 响应 0.99。"
    assert final["evidence_check"]["status"] == "failed"
    assert final["evidence_check"]["adopted"] is False
    assert final["verdict_validation_failed"] is True
    assert final["validation_pipeline"]["objective_facts"]["status"] == "failed"
    candidates = final["validation_pipeline"]["candidates"]["candidates"]
    assert len(candidates) >= 2
    assert all(not c["adopted"] for c in candidates)
    assert all(c.get("rejected_reason") for c in candidates)
    assert final["validation_pipeline"]["candidates"]["final_adopted"] is None
    assert len(mllm.calls) == 3


def test_correction_tool_call_only_rejected_and_both_invalid_recorded(tmp_path):
    bad = _verdict({
        "_reasoning": "TruFor 未调用，局部整体自然。",
        "verdict": "Real", "local_manipulation": "Not tampered",
        "suspicious_regions": [], "certainty": "High",
        "primary_evidence": [],
        "synthesis": "局部未测量。", "report": "未调用 TruFor。"})
    result, mllm = _run(
        tmp_path, [CALL_TRUFOR, bad, CALL_PIM], last_check=False)
    final = result["final_verdict"]
    assert len(mllm.calls) == 3
    assert final["evidence_check"]["status"] == "failed"
    assert final["evidence_check"]["correction_incomplete"] == "tool_call_only"
    assert final["evidence_check"]["adopted"] is False
    # Original labels/report are retained verbatim; no fabricated fallback.
    assert final["verdict"] == "Real"
    assert final["local_manipulation"] == "Not tampered"
    assert final["report"] == "未调用 TruFor。"
    assert final["verdict_validation_failed"] is True
    candidates = final["validation_pipeline"]["candidates"]["candidates"]
    assert len(candidates) >= 2
    assert candidates[-1]["rejected_reason"] == "tool_call_only"
    assert result["expert_call_count"] == 1


def test_candidate_manager_retains_prior_passing_only_when_valid():
    manager = ValidationCandidateManager()
    good = manager.add(
        raw_output="good", parsed_verdict={"verdict": "Fake"},
        entry="formal", objective_result={"status": "pass", "issues": [],
                                          "defects": [], "by_category": {}})
    manager.mark_adopted(good["candidate_id"], "passed")
    assert manager.latest_passing()["candidate_id"] == good["candidate_id"]
    bad = manager.add(
        raw_output="bad", parsed_verdict={"verdict": "Fake"},
        entry="extra_final_only",
        objective_result={"status": "issues", "issues": [{"code": "x"}],
                          "defects": [{"code": "x"}], "by_category": {"x": 1}})
    manager.reject(bad["candidate_id"], "objective_validation_failed")
    assert manager.latest_passing()["candidate_id"] == good["candidate_id"]
    assert manager.final_adopted["candidate_id"] == good["candidate_id"]
    payload = manager.to_dict()
    assert payload["adopted_count"] == 1
    assert payload["rejected_count"] == 1


# 15. normal / forced / extra-final-only consistency
def test_forced_conclusion_uses_same_objective_validation(tmp_path, monkeypatch):
    stale = _verdict({
        "_reasoning": "PIM 已返回高分候选，局部编辑成立。",
        "verdict": "Fake", "local_manipulation": "Tampered",
        "suspicious_regions": [], "certainty": "Medium",
        "primary_evidence": ["trufor_expert"],
        "synthesis": "PIM 已返回结果。", "report": "PIM 已返回结果，支持编辑。"})
    result, _ = _run(
        tmp_path, [CALL_TRUFOR, stale], max_turns=1, monkeypatch=monkeypatch)
    final = result["final_verdict"]
    assert "validation_pipeline" in final
    assert final["validation_pipeline"]["objective_facts"]["always_on"] is True
    assert final["report_check"]["verbatim_preserved"] is True
    # PIM was never called; the forced formal verdict is still checked.
    statuses = [c["status"] for c in
                final["validation_pipeline"]["objective_facts"]["checks"]]
    assert "issues" in statuses or final["verdict_validation_failed"] is True


def test_extra_final_only_correction_must_pass_objective_facts(tmp_path,
                                                               monkeypatch):
    conflict = _verdict({
        "_reasoning": "局部强响应但总体 Uncertain。",
        "verdict": "Uncertain", "local_manipulation": "Tampered",
        "suspicious_regions": [], "certainty": None,
        "primary_evidence": ["trufor_expert"],
        "synthesis": "冲突。", "report": "局部 Tampered，总体 Uncertain。"})
    bad_extra = _verdict({
        "_reasoning": "PIM 已返回高分，局部编辑成立，总体 Fake。",
        "verdict": "Fake", "local_manipulation": "Tampered",
        "suspicious_regions": [], "certainty": "Medium",
        "primary_evidence": ["pim_expert"],
        "synthesis": "PIM 已返回结果。", "report": "PIM 已返回高分。"})
    result, _ = _run(
        tmp_path, [CALL_TRUFOR, conflict, bad_extra],
        max_turns=2, monkeypatch=monkeypatch)
    final = result["final_verdict"]
    extra = final["verdict_validation"]["extra_final_only"]
    assert extra["used"] is True
    assert extra["adopted"] is False
    assert extra["failure_reason"] == (
        "extra_final_correction_objective_validation_failed")
    assert final["verdict_validation_failed"] is True
    assert final["verdict"] == "Uncertain"
    assert final["local_manipulation"] == "Tampered"
    assert final["report"] == "局部 Tampered，总体 Uncertain。"
    assert final["validation_pipeline"]["objective_facts"]["status"] == "failed"


# 16. no silent report/label rewrite; missing report explicit
def test_controller_never_silently_rewrites_report_or_label(tmp_path):
    stale = _verdict({
        "_reasoning": "TruFor 未调用，局部整体自然。",
        "verdict": "Real", "local_manipulation": "Not tampered",
        "suspicious_regions": [], "certainty": "High",
        "primary_evidence": [],
        "synthesis": "局部未测量。", "report": "未调用 TruFor，局部自然。"})
    result, _ = _run(
        tmp_path, [CALL_TRUFOR, stale, stale], last_check=False)
    final = result["final_verdict"]
    assert final["report"] == "未调用 TruFor，局部自然。"
    assert "工具状态：" not in final["report"]
    assert final.get("tool_status_corrections") is None
    assert final["verdict"] == "Real"
    assert final["local_manipulation"] == "Not tampered"
    assert final["report_check"]["source"] == "model"
    assert final["report_check"]["normalization_applied"] is False
    assert final["report_check"]["auto_prefix_applied"] is False
    assert final["report_check"]["fallback_generated"] is False
    # Tool status is stored separately and reflects the actual measurement.
    assert [item["tool"] for item in final["tool_status"]["measured"]] == [
        "trufor"]


def test_missing_report_records_failure_without_model_like_fallback(
        tmp_path, monkeypatch):
    no_report = ('<reasoning>TruFor 已测量，证据有限。</reasoning>\n'
                 '<verdict>{"verdict": "Uncertain", "certainty": null,'
                 ' "local_manipulation": "Uncertain", '
                 '"suspicious_regions": [], "primary_evidence": []}'
                 '</verdict>')
    result, _ = _run(
        tmp_path, [CALL_TRUFOR, no_report, no_report],
        max_turns=2, monkeypatch=monkeypatch)
    final = result["final_verdict"]
    assert final["report"] == ""
    assert final["report_check"]["status"] == "missing"
    assert final["report_check"]["fallback_generated"] is False
    assert final["verdict_validation_failed"] is True
    assert final["validation_pipeline"]["objective_facts"]["failure_reason"]
    assert "分析过程异常终止" not in final["report"]
    assert "取证后仍未形成" not in final["report"]


# 17. fast compatibility and concurrent session isolation
def test_fast_mode_objective_validation_and_report_preservation(tmp_path):
    clean = _verdict({
        "_reasoning": "整图分数支持真实，未发现明确局部编辑证据。",
        "verdict": "Real", "report": "整图与局部证据均支持真实。"})
    result, _ = _run(
        tmp_path, [CALL_PROBE, clean], mode="fast", last_check=False,
        experts={
            "probe_dino_expert": _Expert("probe_dino_expert", 0.2),
            "trufor_expert": _Expert("trufor_expert", 0.1, with_map=True),
        })
    final = result["final_verdict"]
    assert final["report"] == "整图与局部证据均支持真实。"
    assert final["validation_pipeline"]["objective_facts"]["always_on"] is True
    assert final["report_check"]["verbatim_preserved"] is True


def test_sessions_are_isolated_for_objective_validation(tmp_path):
    def make(name, measured):
        tokens = _tokens_for(measured=measured)
        snap = _tracker(measured=measured)
        ledger = Ledger.from_session(
            tokens, served=list(SERVED.values()), tool_names=TOOL_NAMES)
        return _objective("TruFor 尚未调用。", {}, snap, tokens)

    # Reuse fresh Ledger inside helper; each call only sees its own snapshot.
    first = make("a", ("trufor",))
    second = make("b", ("trufor", "pim"))
    assert first["status"] == "issues"
    assert second["status"] == "issues"
    # Controller sessions do not share tracker snapshots either.
    first_result, _ = _run(
        tmp_path, [CALL_TRUFOR, _verdict({
            "_reasoning": "TruFor 已测量，证据不足。", "verdict": "Uncertain",
            "local_manipulation": "Uncertain", "certainty": None,
            "primary_evidence": ["trufor_expert"], "suspicious_regions": [],
            "report": "证据不足。"})], last_check=False)
    second_result, _ = _run(
        tmp_path, [CALL_PROBE, _verdict({
            "_reasoning": "PROBE 已测量，局部未测。", "verdict": "Uncertain",
            "local_manipulation": "Uncertain", "certainty": None,
            "primary_evidence": ["probe_dino_expert"], "suspicious_regions": [],
            "report": "整图已测，局部未测。"})], last_check=False)
    assert [i["tool"] for i in
            first_result["final_verdict"]["tool_status"]["measured"]] == [
        "trufor"]
    assert [i["tool"] for i in
            second_result["final_verdict"]["tool_status"]["measured"]] == [
        "probe"]


def test_global_and_verb_first_measurement_variants():
    snapshot = _tracker(measured=("probe", "trufor"))
    for text, expected in (
        ("整体真实性目标：未测量", "global_measured_claimed_unmeasured"),
        ("尚未测量局部篡改", "local_measured_claimed_unmeasured"),
        ("没有做过局部测量", "local_measured_claimed_unmeasured"),
    ):
        findings = validate_measurement_state(
            text, {}, snapshot, capabilities=REGISTRY,
            tool_names=TOOL_NAMES, served_sources=list(SERVED.values()))
        assert expected in [f["code"] for f in findings], (text, findings)
    # Wording like "未检测到局部编辑证据/未检测到强响应" is an evidence
    # judgment, not a measurement-state contradiction.
    for text in (
        "未检测到局部编辑证据。",
        "TruFor 未检测到强局部响应。",
        "PROBE 未返回任何局部编辑证据。",
        "probe 未测量局部区域，因为其能力仅覆盖整图。",
    ):
        assert validate_measurement_state(
            text, {}, snapshot, capabilities=REGISTRY,
            tool_names=TOOL_NAMES, served_sources=list(SERVED.values())) == []


def test_local_judgment_without_measurement_corrected_last_check_off(
        tmp_path):
    bad = _verdict({
        "_reasoning": "PROBE 已测量，局部为 Not tampered。",
        "verdict": "Fake", "local_manipulation": "Not tampered",
        "suspicious_regions": [], "certainty": "Medium",
        "primary_evidence": ["probe_dino_expert"],
        "synthesis": "局部未见异常。", "report": "局部 Not tampered。"})
    good = _verdict({
        "_reasoning": "PROBE 已测量，但没有局部测量，因此局部为 Uncertain。",
        "verdict": "Fake", "local_manipulation": "Uncertain",
        "suspicious_regions": [], "certainty": "Medium",
        "primary_evidence": ["probe_dino_expert"],
        "synthesis": "局部未测量，保持 Uncertain。",
        "report": "局部未测量，因此局部 Uncertain。"})
    result, _ = _run(
        tmp_path, [CALL_PROBE, bad, good], last_check=False,
        experts={
            "probe_dino_expert": _Expert("probe_dino_expert", 0.9),
            "trufor_expert": _Expert("trufor_expert", 0.9, with_map=True),
            "pim_expert": _Expert("pim_expert", 0.8, with_map=True),
        })
    final = result["final_verdict"]
    assert final["local_manipulation"] == "Uncertain"
    assert final["evidence_check"]["status"] == "pass_after_correction"
    assert "last_check_checks" not in final
    feedback = [t["value"] for t in result["conversation"]
                if t["from"] == "user" and "局部判断" in t["value"]
                or t["from"] == "user" and "明确局部判断" in t["value"]]
    assert feedback


def test_objective_validation_respects_turn_budget_and_extra_final_only(
        tmp_path, monkeypatch):
    stale = _verdict({
        "_reasoning": "局部编辑未被测量，因此保持 Uncertain。",
        "verdict": "Uncertain", "local_manipulation": "Uncertain",
        "certainty": None, "primary_evidence": [],
        "suspicious_regions": [], "report": "局部编辑未被测量。"})
    clean = _verdict({
        "_reasoning": "TruFor 已测量，当前局部证据不足以确认编辑。",
        "verdict": "Uncertain", "local_manipulation": "Uncertain",
        "certainty": None, "primary_evidence": ["trufor_expert"],
        "suspicious_regions": [], "report": "TruFor 已测量，局部证据不足。"})
    result, mllm = _run(
        tmp_path, [CALL_TRUFOR, stale, clean],
        max_turns=2, monkeypatch=monkeypatch)
    final = result["final_verdict"]
    validation = final["verdict_validation"]
    assert result["model_turn_count"] == 3
    assert final["verdict"] == "Uncertain"
    assert final["report"] == "TruFor 已测量，局部证据不足。"
    assert validation["status"] == "pass_after_correction"
    extra = validation["extra_final_only"]
    assert extra["used"] is True
    assert extra["status"] == "resolved"
    assert extra["trigger_reason"] == (
        "normal_turn_budget_exhausted_objective_validation")
    assert final["evidence_check"]["status"] == "pass_after_correction"
    assert final["validation_pipeline"]["objective_facts"]["status"] == "pass"
    assert validation["checks"][0]["status"] == "pending_extra_final_only"
    assert len(mllm.calls) == 3


def test_real_run_false_positive_regressions():
    # "未提供具体同区反证" is not a denial of same-region support.
    from state_machine.controller import _region_text_negates_same_region
    candidate = {
        "candidate_id": "c2",
        "bbox_normalized_1000": [944, 854, 1000, 991],
        "per_source": {"trufor": {"evidence_id": "E-t"},
                       "pim": {"evidence_id": "E-p"}},
    }
    text = ("该候选区域覆盖全图 33.5%，但其响应和可靠性均未达到强档要求，"
            "且未提供具体同区反证。PIM 工具返回的 c2 与 TruFor 的 c2 "
            "存在实际掩码交叠（overlap），两者响应区域高度重合，"
            "同区支持局部编辑。")
    assert _region_text_negates_same_region(text, candidate, [candidate]) == ""
    # Legal strong-candidate threshold comparisons in parenthetical form and
    # "confidence" as a probability modifier are not fabricated/misattributed.
    tokens = _tokens_for(measured=("probe", "trufor"))
    tokens[0]["raw_metric"] = 0.980495
    tokens[0]["strength"] = 0.9805
    ledger = Ledger.from_session(
        tokens, served=list(SERVED.values()), tool_names=TOOL_NAMES)
    assert ledger.findings(
        "该区域响应未达到强候选标准（响应<0.75，可靠性<0.60）。") == []
    assert ledger.findings(
        "PROBE工具返回高置信度AI生成概率（0.9805），支持整体Fake。") == []


def test_final_status_projection_is_injected_without_modifying_verdict(tmp_path):
    """§14.191: unified closing status is derived, never rewrites model fields."""
    clean = _verdict({
        "_reasoning": "TruFor 已测量；c1 位于水印，可解释热区。",
        "verdict": "Real", "local_manipulation": "Not tampered",
        "suspicious_regions": [], "certainty": "High",
        "primary_evidence": ["trufor_expert"],
        "synthesis": "整图真实，局部 c1 水印可解释。",
        "report": "TruFor 已测量；c1 水印可解释。"})
    result, _ = _run(
        tmp_path, [CALL_TRUFOR, clean, "独立生成的综合鉴伪说明。"],
        last_check=False,
        experts={"trufor_expert": _Expert("trufor_expert", 0.9,
                                          with_map=True)})
    final = result["final_verdict"]
    assert final["verdict"] == "Real"
    assert final["local_manipulation"] == "Not tampered"
    assert final["report"] == "TruFor 已测量；c1 水印可解释。"
    status = final["final_status"]
    assert status["schema"] == "final_status_14191/1"
    assert status["model_submitted"] is True
    assert status["verdict_accepted"] is True
    assert status["validation_status"] in ("pass", "pass_after_correction")
    assert status["failure_category"] == "none"
    assert status["failure_reason"] is None
    # The lightweight scripted client has no independent_report interface;
    # acceptance/detection stay valid and report-generation failure is separate.
    assert status["synthesis_status"] == "failed"
    assert status["synthesis_completed"] is False
    assert status["report_generation_failed"] is True


def test_final_status_marks_correction_failure_without_editing_raw(tmp_path):
    bad = _verdict({
        "_reasoning": "TruFor 响应 0.99 支持局部编辑。",
        "verdict": "Fake", "local_manipulation": "Tampered",
        "suspicious_regions": [], "certainty": "High",
        "primary_evidence": ["E-fake9999"],
        "synthesis": "局部编辑成立。", "report": "TruFor 响应 0.99。"})
    result, _ = _run(tmp_path, [CALL_TRUFOR, bad, bad], last_check=False)
    final = result["final_verdict"]
    assert final["verdict"] == "Fake"
    assert final["local_manipulation"] == "Tampered"
    assert final["report"] == "TruFor 响应 0.99。"
    status = final["final_status"]
    assert status["model_submitted"] is True
    assert status["verdict_accepted"] is False
    assert status["validation_status"] == "failed"
    assert status["failure_category"] in (
        "correction_failed", "objective_validation_failed")
    assert status["failure_reason"]
    assert status["synthesis_status"] == "skipped_invalid_verdict"
