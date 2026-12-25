"""§14.199.2a regression tests: objective validation, citations, measurement
state, certainty and failure-status propagation.

CPU-only; no model weights are loaded.  Positive and negative cases are
paired so that removing a defect does not silently weaken real-error checks.
"""
from __future__ import annotations

import json

import pytest

from state_machine import controller as controller_module
from state_machine.controller import (
    ForensicStateMachine,
    _candidate_scoped_windows,
    _same_region_citation_findings,
    _same_region_claim_text,
)
from state_machine.investigation_state import InvestigationTracker
from state_machine.validation_pipeline import (
    evaluate_objective_facts,
    normalize_primary_evidence_reference,
    validate_measurement_state,
    validate_primary_evidence,
)
from utils.evidence_ledger import Ledger

from tests.test_controller import FAKE_PATH, ScriptedMLLM
from tests.test_validation_pipeline_14189 import (
    REGISTRY,
    SERVED,
    TOOL_NAMES,
    _Expert,
    _tracker,
    _tokens_for,
)


def _ledger(tokens, aliases=False):
    return Ledger.from_session(
        tokens, served=list(SERVED.values()), tool_names=TOOL_NAMES,
        strict_local_aliases=aliases)


def _cand_token(values):
    """Build one measured TruFor token with explicit candidate fields."""
    token = {
        "source": SERVED["trufor"], "call_id": "trufor",
        "evidence_id": "E-trufor", "status": "measured",
        "capability": "local_manipulation", "raw_metric": 0.5,
        "strength": 0.5, "reliability": 0.8, "support": "Fake",
    }
    fields = {}
    for cid, vals in values.items():
        if "response" in vals:
            fields[f"candidate_regions.{cid}.mean_response"] = vals["response"]
        if "reliability" in vals:
            fields[f"candidate_regions.{cid}.reliability"] = vals["reliability"]
        if "area" in vals:
            fields[f"candidate_regions.{cid}.area_fraction"] = vals["area"]
            fields[f"candidate_regions.{cid}.area_percent"] = vals["area"] * 100
        if "bbox" in vals:
            fields[f"candidate_regions.{cid}.bbox_normalized_1000"] = vals["bbox"]
    token["candidate_regions"] = []
    token["_test_fields"] = fields
    return token


# The Ledger builds delivered fields from token JSON by itself; use explicit
# candidate-like values via a real evidence token shape instead of hidden keys.
def _token_with_candidates(values):
    regions = []
    for cid, vals in values.items():
        regions.append({
            "candidate_id": cid,
            "bbox_normalized_1000": vals.get("bbox", [0, 0, 500, 500]),
            "mean_response": vals.get("response", 0.0),
            "reliability": vals.get("reliability", 0.0),
            "area_fraction": vals.get("area", 0.01),
            "area_percent": vals.get("area", 0.01) * 100,
            "sources": ["trufor"],
            "per_source": {"trufor": {
                "mean_response": vals.get("response", 0.0),
                "reliability": vals.get("reliability", 0.0),
                "area_fraction": vals.get("area", 0.01),
                "area_percent": vals.get("area", 0.01) * 100,
                "bbox_normalized_1000": vals.get("bbox", [0, 0, 500, 500]),
            }},
        })
    return {
        "source": SERVED["trufor"], "call_id": "trufor",
        "evidence_id": "E-trufor", "status": "measured",
        "capability": "local_manipulation", "raw_metric": 0.5,
        "strength": 0.5, "reliability": 0.8, "support": "Fake",
        "candidate_regions": regions,
    }


def _pim_token(raw=0.7):
    return {
        "source": SERVED["pim"], "call_id": "pim", "evidence_id": "E-pim",
        "status": "measured", "capability": "local_manipulation",
        "raw_metric": raw, "strength": raw, "support": "Fake",
        "candidate_regions": [{
            "candidate_id": "c9", "mean_response": raw,
            "sources": ["pim"], "per_source": {"pim": {"mean_response": raw}},
            "bbox_normalized_1000": [100, 100, 120, 120],
            "area_fraction": 0.01, "area_percent": 1.0,
        }],
    }


class TestNumericScopeAndThresholds:
    def test_measurement_inequality_satisfied_passes(self):
        led = _ledger([_token_with_candidates({"c1": {"response": 0.782}})])
        assert led.findings("c1 区域响应高于 0.77。") == []

    def test_measurement_inequality_violated_fails(self):
        led = _ledger([_token_with_candidates({"c1": {"response": 0.750}})])
        fs = led.findings("c1 区域响应高于 0.77。")
        assert any(f.get("kind") == "comparison_inequality_mismatch" for f in fs)

    @pytest.mark.parametrize("text,ok", [
        ("c2 区域响应约为 0.9。", True),
        ("c2 区域响应为 0.8985。", True),
        ("c2 区域响应严格大于 0.9。", False),
    ])
    def test_rounding_vs_strict_inequality(self, text, ok):
        led = _ledger([_token_with_candidates({"c2": {"response": 0.8985}})])
        fs = led.findings(text)
        assert (not fs) is ok

    def test_invented_rule_threshold_still_rejected(self):
        led = _ledger([_token_with_candidates({"c1": {"response": 0.8}})])
        fs = led.findings("只要 TruFor 分数超过 0.77，系统就必须判 Tampered。")
        assert any(f.get("kind") == "unsupported_rule_threshold" for f in fs)

    def test_legal_reliability_rule_threshold_not_fabricated(self):
        led = _ledger([_token_with_candidates({"c1": {"reliability": 0.46}})])
        assert led.findings(
            "TruFor 强候选要求自有区域响应≥0.75 且同区可靠性≥0.60。") == []
        assert led.findings(
            "TruFor 的 c1 可靠性不足（低于 0.60）。") == []

    def test_legal_rule_cannot_hide_wrong_measurement(self):
        led = _ledger([_token_with_candidates({"c1": {"reliability": 0.46}})])
        fs = led.findings(
            "TruFor 强候选要求可靠性≥0.60；本图图级异常分数实测为 0.9999。")
        assert any(f.get("kind") == "fabricated_value" and f.get("value") == 0.9999
                   for f in fs)

    def test_multi_candidate_explicit_scope(self):
        vals = {"c1": {"response": 0.82, "reliability": 0.81},
                "c2": {"response": 0.86, "reliability": 0.77},
                "c3": {"response": 0.50, "reliability": 0.40}}
        led = _ledger([_token_with_candidates(vals)])
        assert led.findings("c1 和 c2 的可靠性均高于 0.7。") == []
        fs = led.findings("c1、c2、c3 的可靠性均高于 0.7。")
        assert any(f.get("kind") == "comparison_inequality_mismatch" for f in fs)

    def test_pim_value_cannot_satisfy_trufor_claim(self):
        tokens = [_token_with_candidates({"c1": {"response": 0.15}}),
                  _pim_token(raw=0.85)]
        led = _ledger(tokens)
        fs = led.findings("TruFor 图级分数为 0.85。")
        assert any(f.get("kind") in ("misattributed_value", "fabricated_value")
                   for f in fs)

    def test_true_cross_expert_error_still_rejected(self):
        tokens = [_token_with_candidates({"c2": {"response": 0.596}}),
                  _pim_token(raw=0.702)]
        led = _ledger(tokens)
        fs = led.findings("TruFor 的 c2 区域响应为 0.702。")
        assert fs, "genuine TruFor/PIM misattribution must remain a defect"


class TestToolValueAndBudgetClaims:
    def test_value_judgment_not_tool_exhaustion(self):
        snap = _tracker(measured=("probe", "trufor"))
        fs = validate_measurement_state(
            "现有证据已经足够，且无可用工具可改变此结论。",
            {"verdict": "Fake", "report": "无可用工具可改变此结论。"},
            snap, capabilities=REGISTRY, tool_names=TOOL_NAMES,
            served_sources=list(SERVED.values()), request_mode="fast")
        assert not any(f["code"] == "available_tools_claimed_exhausted"
                       for f in fs)

    def test_fake_budget_exhaustion_rejected(self):
        snap = _tracker(measured=("probe", "trufor"))
        fs = validate_measurement_state(
            "当前预算已经耗尽，无法调用 PIM。",
            {"verdict": "Real", "report": "当前预算已经耗尽，无法调用 PIM。"},
            snap, capabilities=REGISTRY, tool_names=TOOL_NAMES,
            served_sources=list(SERVED.values()), request_mode="deep")
        assert any(f["code"] == "fabricated_budget_or_tool_limitation"
                   for f in fs)

    def test_mixed_budget_and_value_claim_still_checks_budget(self):
        snap = _tracker(measured=("probe", "trufor"))
        fs = validate_measurement_state(
            "预算已经耗尽，因此没有必要再调用 PIM。",
            {"verdict": "Real", "report": "预算已经耗尽，因此没有必要再调用 PIM。"},
            snap, capabilities=REGISTRY, tool_names=TOOL_NAMES,
            served_sources=list(SERVED.values()), request_mode="deep")
        assert any(f["code"] == "fabricated_budget_or_tool_limitation"
                   for f in fs)

    def test_actual_budget_exhaustion_allowed(self):
        snap = _tracker(measured=("probe", "trufor"),
                                 budget_exhausted=True)
        fs = validate_measurement_state(
            "预算已经耗尽，无法调用 PIM。",
            {"verdict": "Uncertain", "certainty": None,
             "report": "预算已经耗尽。"},
            snap, capabilities=REGISTRY, tool_names=TOOL_NAMES,
            served_sources=list(SERVED.values()), request_mode="deep")
        assert not any(f["code"] == "fabricated_budget_or_tool_limitation"
                       for f in fs)

    def test_uncalled_negative_result_rejected(self):
        snap = _tracker(measured=("probe", "trufor"))
        for text in ("PIM 未发现异常。", "PIM 未在该区域提供佐证。",
                     "PIM 结果为阴性。", "PIM 响应较低。"):
            fs = validate_measurement_state(
                text, {"verdict": "Real", "report": text}, snap,
                capabilities=REGISTRY, tool_names=TOOL_NAMES,
                served_sources=list(SERVED.values()), request_mode="deep")
            assert any(f["code"] == "unmeasured_tool_claimed_negative_result"
                       for f in fs), text

    def test_truthful_unmeasured_statements_allowed(self):
        snap = _tracker(measured=("probe", "trufor"))
        for text in ("PIM 尚未调用。", "当前没有来自 PIM 的测量证据。",
                     "当前未获得 PIM 佐证。", "PIM 可能有助于进一步检查。",
                     "不能判断 PIM 是否会发现异常。"):
            fs = validate_measurement_state(
                text, {"verdict": "Real", "report": text}, snap,
                capabilities=REGISTRY, tool_names=TOOL_NAMES,
                served_sources=list(SERVED.values()), request_mode="deep")
            assert not any(f["code"] == "unmeasured_tool_claimed_negative_result"
                           for f in fs), text


class TestMeasurementStateLocal:
    def test_measured_but_not_detected_is_evidence_judgment(self):
        snap = _tracker(measured=("probe", "trufor"))
        for text in ("局部编辑未检测，TruFor 已测量。",
                     "未检测到明显局部编辑。",
                     "现有证据不足以确认局部编辑。"):
            fs = validate_measurement_state(
                text, {"verdict": "Fake", "report": text}, snap,
                capabilities=REGISTRY, tool_names=TOOL_NAMES,
                served_sources=list(SERVED.values()), request_mode="deep")
            assert not any(f["code"] == "local_measured_claimed_unmeasured"
                           for f in fs), text

    def test_measured_but_explicit_unmeasured_still_rejected(self):
        snap = _tracker(measured=("probe", "trufor"))
        fs = validate_measurement_state(
            "但局部编辑尚未测量。",
            {"verdict": "Real", "report": "但局部编辑尚未测量。"},
            snap, capabilities=REGISTRY, tool_names=TOOL_NAMES,
            served_sources=list(SERVED.values()), request_mode="deep")
        assert any(f["code"] == "local_measured_claimed_unmeasured" for f in fs)


class TestPrimaryEvidenceContract:
    def test_composite_source_and_id_resolves(self):
        tokens = _tokens_for(measured=("probe", "trufor"))
        snap = _tracker(measured=("probe", "trufor"))
        verdict = {"verdict": "Real",
                   "primary_evidence": ["probe(E-probe)", "trufor(E-trufor)"]}
        audit = []
        out = validate_primary_evidence(
            verdict, snap, tokens, capabilities=REGISTRY,
            tool_names=TOOL_NAMES, audit_log=audit)
        assert out == []
        assert [a["status"] for a in audit] == ["measured", "measured"]
        assert [a["normalized"] for a in audit] == ["E-probe", "E-trufor"]

    def test_composite_source_mismatch_rejected(self):
        tokens = _tokens_for(measured=("probe", "trufor"))
        snap = _tracker(measured=("probe", "trufor"))
        out = validate_primary_evidence(
            {"primary_evidence": ["pim(E-trufor)"]}, snap, tokens,
            capabilities=REGISTRY, tool_names=TOOL_NAMES)
        assert any(f.get("code") == "primary_evidence_source_mismatch"
                   and (f.get("details") or {}).get("failure_reason")
                   == "primary_evidence_source_mismatch"
                   for f in out)

    def test_composite_unknown_id_rejected(self):
        tokens = _tokens_for(measured=("probe", "trufor"))
        snap = _tracker(measured=("probe", "trufor"))
        out = validate_primary_evidence(
            {"primary_evidence": ["probe(E-deadbeef00)"]}, snap, tokens,
            capabilities=REGISTRY, tool_names=TOOL_NAMES)
        assert any(f.get("code") == "primary_evidence_unknown" for f in out)

    def test_raw_primary_evidence_is_not_mutated(self):
        verdict = {"primary_evidence": ["probe(E-probe)"]}
        snap = _tracker(measured=("probe",))
        out = validate_primary_evidence(
            verdict, snap, _tokens_for(measured=("probe",)),
            capabilities=REGISTRY, tool_names=TOOL_NAMES)
        assert out == [] and verdict["primary_evidence"] == ["probe(E-probe)"]


class TestSameRegionScope:
    def _candidate(self):
        return {
            "candidate_id": "c1", "bbox_normalized_1000": [141, 327, 547, 620],
            "sources": ["trufor"],
            "per_source": {
                "trufor": {"evidence_id": "E-trufor",
                           "bbox_normalized_1000": [141, 327, 547, 620]},
            },
            "overlap": {},
        }

    def test_field_name_and_negated_pim_not_joint_support(self):
        candidates = [self._candidate()]
        text = ("TruFor 在镜片反射区域（候选 c1，bbox [141, 327, 547, 620]）"
                "检测到中等强度的异常响应（mean_response=0.71523），同区可靠性为中等"
                "（reliability=0.47549），支持局部编辑。PIM 在该区域未检测到高响应，"
                "但 PIM 无图级分数和可靠性图，其结果不能否定 TruFor 的独立证据。")
        assert _same_region_citation_findings(text, candidates) == []

    def test_true_positive_joint_support_still_flagged(self):
        candidates = [self._candidate()]
        text = ("TruFor 和 PIM 均在 c1 发现异常，两位专家对同一区域形成共同支持，"
                "支持局部 Tampered。")
        findings = _same_region_citation_findings(text, candidates)
        assert findings and findings[0]["kind"] == "same_region_citation"

    def test_negated_actual_overlap_allows_single_expert_support(self):
        candidates = [self._candidate()]
        text = ("PIM 与 TruFor 的实际掩码无交集，因此当前仅使用 TruFor 证据；"
                "TruFor 独立支持局部编辑。")
        assert _same_region_citation_findings(text, candidates) == []


class TestCertaintyAndPathStatus:
    def test_uncertain_with_invalid_certainty_is_objective_defect(self):
        snap = _tracker(measured=("probe", "trufor"))
        verdict = {"verdict": "Uncertain", "certainty": "Low",
                   "local_manipulation": "Uncertain",
                   "primary_evidence": [], "report": "证据不足。"}
        res = evaluate_objective_facts(
            "<verdict>" + json.dumps(verdict, ensure_ascii=False) + "</verdict>",
            verdict, snap, _tokens_for(measured=("probe", "trufor")),
            capabilities=REGISTRY, tool_names=TOOL_NAMES,
            served_sources=list(SERVED.values()), request_mode="deep",
            has_local_capability=True)
        assert any(i["code"] == "certainty_invalid" for i in res["defects"])

    def test_uncertain_with_null_certainty_passes_certainty(self):
        snap = _tracker(measured=("probe", "trufor"))
        verdict = {"verdict": "Uncertain", "certainty": None,
                   "local_manipulation": "Uncertain",
                   "primary_evidence": [], "report": "证据不足。"}
        res = evaluate_objective_facts(
            "<verdict>" + json.dumps(verdict, ensure_ascii=False) + "</verdict>",
            verdict, snap, _tokens_for(measured=("probe", "trufor")),
            capabilities=REGISTRY, tool_names=TOOL_NAMES,
            served_sources=list(SERVED.values()), request_mode="deep",
            has_local_capability=True)
        assert not any(i["code"] == "certainty_invalid" for i in res["defects"])

    def test_fast_has_no_certainty_requirement(self):
        snap = _tracker(measured=("probe",))
        verdict = {"verdict": "Real", "primary_evidence": ["E-probe"],
                   "report": "整图真实。"}
        res = evaluate_objective_facts(
            "<verdict>" + json.dumps(verdict, ensure_ascii=False) + "</verdict>",
            verdict, snap, _tokens_for(measured=("probe",)),
            capabilities=REGISTRY, tool_names=TOOL_NAMES,
            served_sources=list(SERVED.values()), request_mode="fast",
            has_local_capability=False)
        assert not any(i["code"] == "certainty_invalid" for i in res["defects"])

    def test_fast_validation_failure_propagates_to_status_and_abstention(self, tmp_path,
                                                                        monkeypatch):
        monkeypatch.setattr(controller_module, "HALTING_POLICY", "v3")
        from utils.logger import SessionLogger
        experts = {}
        for call_id, source in SERVED.items():
            binding = REGISTRY.binding(call_id)
            experts[source] = _Expert(
                source, 0.9, with_map=(binding.capability == "local_manipulation"))
        call = ("<planning>\nSuspected Region: none\n</planning>\n"
                "<call_probe></call_probe>")
        bad = ('<reasoning>已测。</reasoning>\n<verdict>'
               '{"verdict": "Real", "report": "PIM 未发现异常，整图真实。"}</verdict>')
        mllm = ScriptedMLLM([call, bad, bad])
        fsm = ForensicStateMachine(
            mllm, experts, logger=SessionLogger(sft_dir=str(tmp_path)),
            request_mode="fast", capability_registry=REGISTRY)
        result = fsm.run(FAKE_PATH, "Real")
        fv = result["final_verdict"]
        assert fv["verdict_validation_failed"] is True
        assert fv["final_status"]["validation_failed"] is True
        assert fv["final_status"]["verdict_accepted"] is False
        assert "verdict_validation" in fv
        with open(result["sft_data_path"], encoding="utf-8") as fh:
            trace = json.load(fh)
        ab = trace["metadata"]["abstention_reasons"]["overall"]
        assert ab["abstention_kind"] == "system_execution_failure"
        assert ab["system_execution_failure"] is True

    def test_fast_local_projection_is_na_not_system_failure(self):
        from utils.eval_metrics import project_prediction
        rec = {"mode": "fast", "verdict": "Real",
               "report": "ok", "verdict_status": "model_concluded"}
        tr = {"final_verdict": rec, "metadata": {"request_mode": "fast"}}
        row = project_prediction(rec, tr)
        assert row["raw_local"] is None and row["valid_local"] is None
        assert row["local_applicable"] is False
