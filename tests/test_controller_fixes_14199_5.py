"""§14.199.5 objective-fact false-reject regressions and paired guards.

Replays the actual model-facing outputs and delivered evidence for
``e1101959fb512615daaf`` (unmeasured status scoping) and
``ba0730606167d3fa6ad8`` (measured range vs rule threshold), plus
positive/negative cases for coordinated experts, conditional rules,
unmeasured negative results, response/reliability/image-score/area ranges,
and genuine wrong citations.
"""
from __future__ import annotations

import json

from state_machine.validation_pipeline import (
    evaluate_objective_facts,
    validate_measurement_state,
)
from utils.evidence_ledger import Ledger
from tests.test_validation_pipeline_14189 import (
    REGISTRY,
    SERVED,
    TOOL_NAMES,
    _tracker,
)

E110_OUTPUT = (
    "<reasoning>\n"
    "PROBE 已测量整图 AI 生成倾向，其原始分数为 0.0037，位于“低”分档"
    "（[0.0, 0.2)），大幅减弱整图 AI 生成嫌疑，支持真实照片倾向。该分数未校准，"
    "但其低值与图像为常规打印文本、无明显生成痕迹的视觉观察一致。"
    "局部编辑与定位工具（trufor/pim）尚未测量，但整图 AI 生成倾向已明确支持 "
    "Real，且无视觉或证据表明存在局部编辑。根据 FAST 模式规则，低 PROBE 且"
    "无可信局部异常即可支持 Real 结论。局部测量虽未执行，但无证据表明其结果"
    "可能改变总体结论，因此无需补测。\n"
    "</reasoning>\n<verdict>\n"
    '{"verdict": "Real", "report": "整图AI生成倾向极低（PROBE原始分0.0037，'
    '低分档），且无局部编辑迹象，支持为真实打印文件。"}\n</verdict>'
)
E110_REPORT = ("整图AI生成倾向极低（PROBE原始分0.0037，低分档），"
               "且无局部编辑迹象，支持为真实打印文件。")

BA073_OUTPUT = (
    "<reasoning>\n"
    "TruFor 的图级异常分数高达 0.9899（高），并检测到多个强候选区域（如 c1、"
    "c2、c3），其响应强度高且可靠性高（>0.9），表明图像存在局部编辑嫌疑。"
    "尽管图像整体外观自然，但局部热区（如 c1 区域）在原图中对应的是收据文字区域，"
    "其高响应与高可靠性结合，支持存在局部编辑。PROBE 的低分（0.25）仅支持整图"
    "真实拍摄倾向，但无法否定局部编辑。因此，局部证据已足够支持总体 Fake。\n"
    "</reasoning>\n<verdict>\n"
    '{"verdict": "Fake", "report": "局部取证检测呈现高响应且高可靠性的异常区域，'
    '支持存在局部编辑；整图AI生成倾向低不抵消局部编辑证据。"}\n</verdict>'
)
BA073_REPORT = ("局部取证检测呈现高响应且高可靠性的异常区域，支持存在局部编辑；"
                "整图AI生成倾向低不抵消局部编辑证据。")


def _probe(raw=0.003656):
    return {
        "source": "probe_dino_expert", "call_id": "probe",
        "evidence_id": "E-probe", "evidence_name": "aigi_discriminator_score",
        "status": "measured", "raw_metric": raw, "strength": raw,
        "threshold": 0.5, "measurement_scope": "global",
        "capability": "whole_image_origin", "phenomenon": "probe anomaly score",
        "model_delivered": "slim",
    }


def _trufor(raw=0.989893, regions=None):
    if regions is None:
        regions = {
            "c1": (0.860162, 0.915134, 0.031622),
            "c2": (0.943638, 0.947596, 0.007395),
            "c3": (0.788723, 0.902267, 0.002445),
        }
    token = {
        "source": "trufor_expert", "call_id": "trufor",
        "evidence_id": "E-trufor", "evidence_name": "manipulation_anomaly_score",
        "status": "measured", "raw_metric": raw, "strength": raw,
        "threshold": 0.5, "measurement_scope": "global",
        "capability": "local_manipulation", "phenomenon": "local score",
        "model_delivered": "slim",
    }
    token["candidate_regions"] = []
    for cid, (mean, rel, area) in regions.items():
        token["candidate_regions"].append({
            "candidate_id": cid, "bbox_normalized_1000": [0, 0, 100, 100],
            "sources": ["trufor"], "mean_response": mean,
            "reliability": rel, "area_fraction": area,
            "area_percent": area * 100,
            "per_source": {"trufor": {
                "bbox_normalized_1000": [0, 0, 100, 100],
                "mean_response": mean, "reliability": rel,
                "area_fraction": area, "area_percent": area * 100,
                "evidence_id": "E-trufor"}},
        })
    return token


def _ledger(tokens):
    return Ledger.from_session(
        tokens, served=list(SERVED.values()), tool_names=TOOL_NAMES,
        strict_local_aliases=True)


def _objective(tokens, raw, verdict_payload, measured, request_mode="fast"):
    snap = _tracker(measured=measured)
    ledger = _ledger(tokens)
    raw_with_verdict = (
        raw if "<verdict>" in raw else
        "<verdict>" + json.dumps(verdict_payload, ensure_ascii=False)
        + "</verdict>")
    return evaluate_objective_facts(
        raw_with_verdict, verdict_payload, snap, tokens,
        capabilities=REGISTRY, tool_names=TOOL_NAMES,
        served_sources=list(SERVED.values()), request_mode=request_mode,
        has_local_capability=any(
            SERVED.get(item) == "trufor_expert" or
            SERVED.get(item) == "pim_expert" for item in measured),
        ledger=ledger, ledger_findings=ledger.findings(raw_with_verdict))


def _state_findings(text, measured=("probe",)):
    snap = _tracker(measured=measured)
    return validate_measurement_state(
        text, {"verdict": "Real", "report": text}, snap,
        capabilities=REGISTRY, tool_names=TOOL_NAMES,
        served_sources=list(SERVED.values()), request_mode="fast")


def test_e110_original_output_no_longer_false_rejects():
    tokens = [_probe(0.003656)]
    ledger = _ledger(tokens)
    assert ledger.findings(E110_OUTPUT) == []
    res = _objective(tokens, E110_OUTPUT,
                     {"verdict": "Real", "report": E110_REPORT},
                     ("probe",))
    assert res["status"] == "pass", res["issues"]
    assert res["defects"] == []


def test_ba073_original_output_no_longer_false_rejects():
    tokens = [_probe(0.251676), _trufor(0.989893)]
    ledger = _ledger(tokens)
    assert ledger.findings(BA073_OUTPUT) == []
    res = _objective(tokens, BA073_OUTPUT,
                     {"verdict": "Fake", "report": BA073_REPORT},
                     ("probe", "trufor"))
    assert res["status"] == "pass", res["issues"]
    assert res["defects"] == []


def test_unmeasured_status_does_not_leak_to_independent_visual_judgment():
    tokens = [_probe()]
    ledger = _ledger(tokens)
    for text in (
        "局部编辑与定位工具（trufor/pim）尚未测量，但整图 AI 生成倾向已明确支持 "
        "Real，且无视觉或证据表明存在局部编辑。",
        "PIM 尚未测量，当前没有证据支持局部编辑。",
        "未观察到明显局部编辑迹象。",
        "PIM 尚未调用，因此 PIM 没有提供任何证据。",
        "TruFor 与 PIM 均尚未调用，当前没有证据支持局部编辑。",
        "若 TruFor 尚未测量，就不能判定局部编辑。",
    ):
        assert ledger.findings(text) == [], text
        state = _state_findings(text)
        assert not any(
            f["code"] in {
                "unmeasured_tool_claimed_negative_result",
                "fabricated_budget_or_tool_limitation"} for f in state), (
                    text, state)


def test_unmeasured_expert_negative_results_still_rejected():
    ledger = _ledger([_probe()])
    state = _state_findings("PIM 未发现异常。")
    assert any(f["code"] == "unmeasured_tool_claimed_negative_result"
               for f in state)
    assert [f["kind"] for f in ledger.findings("PIM 未发现异常。")] == [
        "fabricated_expert_result"]

    state = _state_findings("TruFor 检测结果为阴性。")
    assert any(f["code"] == "unmeasured_tool_claimed_negative_result"
               for f in state)
    assert [f["kind"] for f in ledger.findings("TruFor 检测结果为阴性。")] == [
        "fabricated_expert_result"]

    # Explicit anaphoric result after a status clause is still a result claim.
    for text in (
        "TruFor 尚未测量，其检测结果为阴性。",
        "PIM 尚未调用，其响应为 0.9。",
    ):
        findings = ledger.findings(text)
        assert any(f["kind"] == "fabricated_expert_result" for f in findings), (
            text, findings)


def test_multi_expert_same_sentence_scope_and_negative_result():
    ledger = _ledger([_probe()])
    # Coordinated truthful unmeasured status is allowed.
    allowed = "TruFor 与 PIM 尚未调用，当前没有证据支持局部编辑。"
    assert ledger.findings(allowed) == []
    assert not any(
        f["code"] == "unmeasured_tool_claimed_negative_result"
        for f in _state_findings(allowed))

    # Coordinated uncalled negative results remain rejected for every expert.
    for text in (
        "TruFor 与 PIM 均未发现异常。",
        "TruFor 与 PIM 的检测结果均为阴性。",
        "TruFor 与 PIM 尚未调用，其检测结果均为阴性。",
    ):
        findings = ledger.findings(text)
        sources = {f["source"] for f in findings
                   if f["kind"] == "fabricated_expert_result"}
        assert sources == {"trufor_expert", "pim_expert"}, (text, findings)

    state = _state_findings("TruFor 与 PIM 均未发现异常。")
    assert any(f["code"] == "unmeasured_tool_claimed_negative_result"
               for f in state)


def test_conditional_negative_and_rule_paraphrases_are_not_claims():
    ledger = _ledger([_trufor()])
    for text in (
        "PIM 未发现异常时，不能否定 TruFor。",
        "如果 PIM 未发现异常，也不能否定 TruFor。",
        "当 PIM 未发现异常时，不能否定 TruFor。",
        "即使 PIM 未发现异常，也不能否定 TruFor。",
    ):
        assert ledger.findings(text) == [], text
        state = _state_findings(text, measured=("probe", "trufor"))
        assert not any(
            f["code"] == "unmeasured_tool_claimed_negative_result"
            for f in state), (text, state)

    # An independent later false result in the same sentence is still caught.
    text = "若 PIM 未发现异常，也不能否定 TruFor，但 PIM 未发现异常。"
    findings = ledger.findings(text)
    assert any(f["kind"] == "fabricated_expert_result"
               and f.get("source") == "pim_expert" for f in findings)
    state = _state_findings(text, measured=("probe", "trufor"))
    assert any(f["code"] == "unmeasured_tool_claimed_negative_result"
               for f in state)


def test_measured_range_descriptions_accepted_for_all_supported_fields():
    ledger = _ledger([_trufor()])
    for text in (
        "候选区域（如 c1、c2、c3）的响应强度高、可靠性高（>0.9）。",
        "三个候选的可靠性均 >0.9。",
        "三个候选的可靠性均高于 0.9。",
        "三个候选的响应均 > 0.75。",
        "图级异常分数高（>0.98）。",
        "面积占比均 > 0.1%。",
        "面积分数均 > 0.001。",
    ):
        assert ledger.findings(text) == [], text


def test_measured_range_violations_identify_candidate_and_actual_value():
    ledger = _ledger([_trufor()])
    finding = ledger.findings("三个候选的可靠性均 >0.95。")[0]
    assert finding["kind"] == "fabricated_value"
    assert finding["field"] == "reliability"
    for token in ("c1: 0.915134", "c2: 0.947596", "c3: 0.902267",
                  "reliability > 0.95"):
        assert token in finding["why"]

    # One candidate below the claimed range is named with its measured value.
    low_rel = _ledger([_trufor(regions={
        "c1": (0.93, 0.85, 0.05),
        "c2": (0.70, 0.947596, 0.12),
        "c3": (0.91, 0.902267, 0.02),
    })])
    for text in (
        "候选区域（如 c1、c2、c3）的响应强度高、可靠性高（>0.9）。",
        "三个候选的可靠性均 >0.9。",
    ):
        finding = low_rel.findings(text)[0]
        assert finding["kind"] == "fabricated_value"
        assert finding["field"] == "reliability"
        assert "c1: 0.85" in finding["why"], finding["why"]

    # Response range identifies the weak candidate.
    response = low_rel.findings("三个候选的响应均 >0.75。")[0]
    assert response["kind"] == "fabricated_value"
    assert "mean_response" in response["field"]
    assert "c2: 0.7" in response["why"], response["why"]

    # Image-level score compares against raw_metric/strength.
    score = _ledger([_trufor(raw=0.95)]).findings(
        "TruFor 图级异常分数高（>0.99）。")[0]
    assert score["kind"] == "fabricated_value"
    assert "raw_metric" in score["field"]
    assert "0.95" in score["why"], score["why"]

    # Area uses the correct 0-100 vs 0-1 scale and names weak candidates.
    area_pct = _ledger([_trufor(regions={
        "c1": (0.93, 0.95, 0.05),
        "c2": (0.80, 0.95, 0.12),
        "c3": (0.91, 0.95, 0.02),
    })]).findings("面积占比均 >10%。")[0]
    assert area_pct["kind"] == "fabricated_value"
    assert area_pct["field"] == "area_percent"
    assert "c1: 5" in area_pct["why"] and "c3: 2" in area_pct["why"]

    area_frac = _ledger([_trufor(regions={
        "c1": (0.93, 0.95, 0.05),
        "c2": (0.80, 0.95, 0.12),
        "c3": (0.91, 0.95, 0.02),
    })]).findings("面积分数均 >0.1。")[0]
    assert area_frac["field"] == "area_fraction"
    assert "c1: 0.05" in area_frac["why"], area_frac["why"]


def test_negated_range_and_coverage_area_descriptions_validated_correctly():
    ledger = _ledger([_probe(0.568419), _trufor(
        0.455438,
        regions={
            "c1": (0.748625, 0.46014, 0.097915),
            "c2": (0.840157, 0.404818, 0.023811),
            "c3": (0.695479, 0.370734, 0.002856),
        })])
    for text in (
        "probe 分数未达到强支持（如 >0.8），因此不足以直接结案。",
        "所有候选响应均未达到强候选标准（TruFor 强候选需响应≥0.75 且可靠性≥0.60），"
        "且同区可靠性均未达到高可靠性（≥0.60）。",
        "TruFor 的高响应区域（c1、c2、c3）可靠性均不足（低于 0.60）。",
    ):
        assert ledger.findings(text) == [], text

    # A negated bound is still checked: actual 0.9 does satisfy ">0.8".
    wrong = _ledger([_probe(0.9)]).findings(
        "probe 分数未达到强支持（如 >0.8）。")
    assert any(f["kind"] == "fabricated_value" for f in wrong), wrong

    all_high = _ledger([_trufor()]).findings(
        "三个候选的可靠性均未达到高可靠性（≥0.9）。")
    assert any(f["kind"] == "fabricated_value"
               and f.get("field") == "reliability" for f in all_high), all_high

    # 2% coverage is compared on area_percent (0-100), not fractional area.
    area_token = _trufor(regions={
        "c1": (0.82, 0.37, 0.015863),
        "c2": (0.80, 0.35, 0.015557),
        "c3": (0.76, 0.35, 0.010766),
    })
    area_ledger = _ledger([area_token])
    assert area_ledger.findings("且覆盖区域极小（<2%）。") == []
    high_area = area_ledger.findings("覆盖区域均 >2%。")
    assert any(f["kind"] == "fabricated_value"
               and f.get("field") == "area_percent" for f in high_area), high_area
    assert "c1: 1.5863" in high_area[0]["why"] or "1.59" in high_area[0]["why"]

    # Generic candidate range checks candidate fields, not whole-image raw scores.
    scoped = _ledger([_probe(0.000195), _trufor(
        0.04691,
        regions={
            "c1": (0.572247, 0.763915, 0.001883),
            "c2": (0.646507, 0.739982, 0.000459),
            "c3": (0.548731, 0.933764, 0.00049),
        })]).findings("三个候选区域的响应均低于 0.6。")
    finding = next(f for f in scoped
                   if f["kind"] == "comparison_inequality_mismatch")
    assert "c2: 0.646507" in finding["why"], finding["why"]
    assert "probe_dino_expert" not in finding["why"], finding["why"]


def test_rule_threshold_and_conditional_rule_declarations_still_validated():
    ledger = _ledger([_trufor()])
    for text in (
        "系统规定可靠性必须 >0.9 才是强候选。",
        "若同区可靠性 >0.9，才可视为强候选。",
        "PIM 响应≥0.75。",
    ):
        findings = ledger.findings(text)
        assert any(f["kind"] == "unsupported_rule_threshold"
                   for f in findings), (text, findings)

    # Genuine current rule requirements remain legal citations.
    for text in (
        "TruFor 强候选要求自有区域响应≥0.75 且同区可靠性≥0.60。",
        "PIM 响应≥0.90。",
    ):
        assert ledger.findings(text) == [], text


def test_real_wrong_citations_still_rejected_alongside_range_fix():
    ledger = _ledger([_trufor()])
    for text in (
        "c1 的可靠性为 0.99。",
        "PIM 未测量，但 PIM 的响应为 0.80。",
    ):
        findings = ledger.findings(text)
        assert findings, text
        assert findings[0]["kind"] in {
            "fabricated_value", "fabricated_expert_result"}

    misattributed = ledger.findings("TruFor 在 c1 的实测平均响应为 0.99。")
    assert any(f["kind"] == "misattributed_value" for f in misattributed)
    fabricated = ledger.findings("TruFor 在 c1 的实测平均响应为 0.70。")
    assert any(f["kind"] == "fabricated_value" for f in fabricated)
