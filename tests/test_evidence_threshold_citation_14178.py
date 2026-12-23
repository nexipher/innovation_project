"""§14.178 validator semantics: rule thresholds vs measured values."""
from __future__ import annotations

import json
from pathlib import Path

from state_machine.candidate_policy import (
    PIM_STRONG_MEAN_RESPONSE,
    TRUFOR_STRONG_MEAN_RESPONSE,
    TRUFOR_STRONG_RELIABILITY,
)
from utils.evidence_ledger import (
    Ledger,
    _local_rule_thresholds,
    _strong_rule_thresholds,
)

ROOT = Path(__file__).resolve().parent.parent
A3_1002_TRACE = next(
    (ROOT / "sft_data/spatial_evidence_coverage_14175_20261223/"
     "real_compare/A3_scope_14177/traces").glob("*1002b0012ba52394e29a*.json"))


def _pim_token(mean=0.826):
    return {
        "source": "pim_expert", "call_id": "pim",
        "evidence_id": "E-P", "evidence_name": "manipulation_probability_map",
        "status": "measured", "measurement_scope": "global",
        "raw_metric": None, "strength": 0.5, "threshold": 0.5,
        "score_available": False,
        "candidate_regions": [{
            "candidate_id": "c4", "bbox_normalized_1000": [0, 0, 10, 10],
            "mean_response": mean, "reliability": None, "area_fraction": 0.1,
            "high_response_pixels": 10,
            "per_source": {"pim": {
                "mean_response": mean, "reliability": None,
                "area_fraction": 0.1, "bbox_normalized_1000": [0, 0, 10, 10]}},
        }],
    }


def _trufor_token(mean=0.75, reliability=0.60):
    return {
        "source": "trufor_expert", "call_id": "trufor",
        "evidence_id": "E-T", "evidence_name": "manipulation_anomaly_score",
        "status": "measured", "measurement_scope": "global",
        "raw_metric": 0.4, "strength": 0.4, "threshold": 0.5,
        "candidate_regions": [{
            "candidate_id": "c1", "bbox_normalized_1000": [0, 0, 10, 10],
            "mean_response": mean, "reliability": reliability,
            "area_fraction": 0.1, "high_response_pixels": 10,
            "per_source": {"trufor": {
                "mean_response": mean, "reliability": reliability,
                "area_fraction": 0.1, "bbox_normalized_1000": [0, 0, 10, 10]}},
        }],
    }


def _ledger(pim_mean=0.826, tru_mean=0.75, tru_rel=0.60):
    return Ledger.from_session(
        [_pim_token(pim_mean), _trufor_token(tru_mean, tru_rel)],
        served=["pim_expert", "trufor_expert"],
        tool_names={"pim_expert": "pim", "trufor_expert": "trufor"})


def test_threshold_definitions_reuse_candidate_policy_constants():
    cfg = _strong_rule_thresholds()
    assert cfg["trufor_response"] == TRUFOR_STRONG_MEAN_RESPONSE
    assert cfg["trufor_reliability"] == TRUFOR_STRONG_RELIABILITY
    assert cfg["pim_response"] == PIM_STRONG_MEAN_RESPONSE
    assert _local_rule_thresholds() == (0.5, 0.6, 0.75, 0.9)


def test_1002_a3_original_closing_no_longer_flags_legal_thresholds():
    trace = json.loads(A3_1002_TRACE.read_text(encoding="utf-8"))
    ledger = Ledger.from_session(
        trace["evidence_chain"],
        served=["probe_dino_expert", "trufor_expert", "pim_expert"],
        tool_names={"probe_dino_expert": "probe", "trufor_expert": "trufor",
                    "pim_expert": "pim"})
    ec = trace["final_verdict"]["evidence_check"]
    # The original closing recorded 0.75 (old sentence) and 0.90 (PIM
    # strong-candidate threshold); both are rule citations, not measurements.
    original = ec.get("original_closing") or ""
    assert "0.90" in original or "0.75" in original
    assert ledger.findings(original) == []
    for sentence in (
            "且所有候选（c1、c2、c3）响应均低于强候选阈值（0.75）",
            "且 PIM 响应未达到强候选标准（0.90）",
            "且所有候选（c1、c2、c3）响应均未达到强候选标准"
            "（TruFor 强候选需响应≥0.75 且同区可靠性≥0.60）"):
        assert ledger.findings(sentence) == [], sentence
    # Every recorded model output turn in this trace is clean after the fix.
    for turn in trace["conversations"]:
        if turn.get("from") in ("gpt", "assistant"):
            assert ledger.findings(str(turn.get("value") or "")) == []


def test_legal_rule_threshold_citations_chinese_and_english():
    ledger = _ledger()
    allowed = [
        "PIM 响应未达到强候选标准（0.90）。",
        "PIM 响应未达到强候选标准(0.90)。",
        "PIM 响应未达到强候选标准：0.90。",
        "TruFor 区域响应未达到强候选阈值（0.75）。",
        "TruFor 区域响应未达到强候选阈值(0.75)。",
        "同区可靠性未达到强候选要求（0.60）。",
        "TruFor 同区可靠性未达到强候选要求（0.60）。",
        "PIM 自有区域平均响应需达到0.90才属于强候选。",
        "PIM 区域平均响应需达到0.90（强候选标准）。",
        "PIM 响应达到0.90即为强候选。",
        "PIM 响应低于强候选阈值0.90。",
        "PIM 响应不高于强候选阈值0.90。",
        "PIM 响应未达到强候选标准>=0.90。",
        "PIM 响应未达到强候选标准（>=0.90）。",
        "PIM 响应≥0.90。",
        "PIM response >= 0.90.",
        "PIM response did not reach the strong-candidate threshold (0.90).",
        "TruFor response did not reach the strong-candidate threshold (0.75).",
        "The same-region reliability did not reach the strong-candidate "
        "threshold (0.60).",
        "PIM response must be at least 0.90 to be a strong candidate.",
        "PIM response must reach 0.90 to be a strong candidate.",
        "PIM response must meet the strong-candidate threshold of 0.90.",
        "PIM response does not meet the strong-candidate threshold of 0.90.",
        "TruFor 需响应≥0.75 且同区可靠性≥0.60；PIM 需响应≥0.90。",
    ]
    for sentence in allowed:
        assert ledger.findings(sentence) == [], sentence


def test_measured_values_equal_to_thresholds_are_still_checked():
    ledger = _ledger(pim_mean=0.826, tru_mean=0.75, tru_rel=0.60)
    # Real measured values pass.
    for sentence in (
            "PIM 在该区域的平均响应为0.826。",
            "PIM 当前区域响应0.826，低于强候选标准0.90。",
            "当前区域响应0.826，低于强候选标准0.90。",
            "TruFor 测得区域响应0.75、可靠性0.60。",
            "TruFor measured region response 0.75 and reliability 0.60."):
        assert ledger.findings(sentence) == [], sentence
    # A fabricated/unsupported measured value is not exempt just because the
    # digits happen to equal a rule threshold (actual values are .826/.75/.60).
    cases = [
        ("PIM 在该区域的平均响应为0.90。", "fabricated_value", 0.9),
        ("PIM response is 0.90.", "fabricated_value", 0.9),
        ("PIM 在该区域的平均响应为0.75。", "misattributed_value", 0.75),
    ]
    for sentence, kind, value in cases:
        findings = ledger.findings(sentence)
        assert any(f["kind"] == kind and f.get("value") == value
                   for f in findings), (sentence, findings)
    # Both names in one measured sentence are checked (not just the first).
    findings = ledger.findings("TruFor 测得区域响应0.90、可靠性0.75。")
    assert {f.get("value") for f in findings
            if f.get("severity") == "defect"} >= {0.9, 0.75}
    findings = ledger.findings(
        "TruFor measured region response 0.90 and reliability 0.75.")
    assert {f.get("value") for f in findings
            if f.get("severity") == "defect"} >= {0.9, 0.75}


def test_unattributed_measurement_claims_are_checked():
    ledger = _ledger(pim_mean=0.826)
    for sentence in ("专家检测结果为0.90。",
                     "Expert detection result is 0.90.",
                     "当前区域响应0.999，低于强候选标准0.90。"):
        findings = ledger.findings(sentence)
        assert any(f["kind"] == "fabricated_value"
                   and f.get("value") in (0.9, 0.999)
                   for f in findings), (sentence, findings)


def test_wrong_expert_or_metric_threshold_is_not_accepted():
    ledger = _ledger()
    wrong = [
        "PIM 强候选阈值 0.75。",
        "PIM 响应未达到强候选标准（0.75）。",
        "TruFor 强候选阈值 0.90。",
        "TruFor 响应未达到强候选标准（0.90）。",
        "TruFor 同区可靠性强候选阈值 0.75。",
        "TruFor 同区可靠性未达到强候选要求（0.75）。",
        "PIM 强候选阈值 0.60。",
        "PIM 同区可靠性强候选阈值 0.60。",
        "PIM 响应≤0.75 或可靠性≤0.60 未达强候选标准。",
        "PIM 响应≥0.75。",
        "TruFor 响应≥0.90。",
        "PIM response >= 0.75.",
        "PIM response below the strong-candidate threshold 0.75.",
        "PIM strong-candidate threshold is 0.75.",
        "TruFor strong-candidate threshold is 0.90.",
    ]
    for sentence in wrong:
        findings = ledger.findings(sentence)
        assert any(f["kind"] == "unsupported_rule_threshold"
                   for f in findings), (sentence, findings)


def test_measurement_and_threshold_in_same_sentence_are_split_correctly():
    ledger = _ledger(pim_mean=0.826)
    assert ledger.findings(
        "PIM 当前区域响应0.826，低于强候选标准0.90。") == []
    # The measured value is fabricated, while the threshold reference is legal.
    bad = ledger.findings("PIM 当前区域响应0.999，低于强候选标准0.90。")
    assert [(f["kind"], f.get("value")) for f in bad] == [
        ("fabricated_value", 0.999)]
    # The threshold is wrong for PIM, while the measured value is real.
    wrong_th = ledger.findings("PIM 当前区域响应0.826，低于强候选标准0.75。")
    assert [(f["kind"], f.get("value")) for f in wrong_th] == [
        ("unsupported_rule_threshold", 0.75)]


def test_ad1_regressions_and_invented_thresholds_remain_intact():
    ledger = _ledger(tru_mean=0.765, tru_rel=0.507)
    # AD-1 legal comparisons remain clean.
    for sentence in (
            "TruFor 响应 0.765，同区可靠性 0.507，另有两个响应高于 0.75 的候选。",
            "TruFor 返回的三个候选（c1、c2、c3）均未达到强候选标准"
            "（响应未达 0.75 或可靠性未达 0.60）。",
            "TruFor 的局部编辑检测分数 0.4 低于其判定阈值（0.5）。"):
        assert ledger.findings(sentence) == [], sentence
    # Unknown measured bounds / invented thresholds still fire.
    bad = ledger.findings("TruFor 的 c1 响应未达强候选标准（0.999）。")
    assert [(f["kind"], f.get("value")) for f in bad] == [
        ("fabricated_value", 0.999)]
    invented = ledger.findings("强候选标准（0.533418）即强候选。")
    assert [(f["kind"], f.get("value")) for f in invented] == [
        ("unsupported_rule_threshold", 0.533418)]
    illegal_bound = ledger.findings(
        "TruFor 的候选响应均未达 0.53，强候选标准要求响应≥0.75 且可靠性≥0.60。")
    assert any(f.get("value") == 0.53 and f["severity"] == "defect"
               for f in illegal_bound)
    assert not any(f.get("value") in (0.75, 0.6) and f["severity"] == "defect"
                   for f in illegal_bound)


# --- §14.179: actual measurements must not be exempted by rule wording ---

def _defect_pairs(findings):
    return {(f["kind"], f.get("value")) for f in findings
            if f.get("severity", "defect") == "defect"}


def test_measured_response_reaching_threshold_is_not_exempted_by_rule_clause():
    ledger = _ledger(pim_mean=0.826, tru_mean=0.655, tru_rel=0.47)
    cases = [
        "PIM在c4的实测平均响应达到0.90，符合强候选标准。",
        "PIM在c4的实测平均响应达到0.90，因此属于强候选。",
        "PIM该区域平均响应达到0.90，超过强候选标准。",
        "符合强候选标准，PIM在c4的实测平均响应达到0.90。",
        "超过强候选标准，PIM该区域平均响应达到0.90。",
        "PIM平均响应达到0.90，符合强候选标准。",
        "PIM在c4的实测响应达到0.90，符合0.90的强候选标准。",
        "PIM在c4的实测平均响应达到0.90（符合强候选标准）。",
        "PIM measured mean response in c4 reached 0.90, meeting the "
        "strong-candidate standard.",
        "PIM c4 mean response reached 0.90, exceeding the strong-candidate "
        "threshold.",
        "Meeting the strong-candidate standard, PIM measured mean response "
        "in c4 reached 0.90.",
        "PIM's measured mean response in c4 reached 0.90, meeting the "
        "strong-candidate threshold.",
    ]
    for sentence in cases:
        findings = ledger.findings(sentence)
        assert _defect_pairs(findings) == {("fabricated_value", 0.9)}, (
            sentence, findings)


def test_measured_response_and_reliability_declarations_checked():
    ledger = _ledger(pim_mean=0.826, tru_mean=0.655, tru_rel=0.47)
    valid = [
        "PIM在c4的实测平均响应为0.826。",
        "TruFor在c1的实测平均响应为0.655。",
        "TruFor在c1的同区可靠性为0.47。",
        "TruFor在c1测得区域响应0.655、可靠性0.47。",
        "PIM measured mean response in c4 is 0.826.",
        "TruFor measured response in c1 is 0.655 and reliability 0.47.",
        "TruFor measured reliability in c1 was 0.47.",
    ]
    for sentence in valid:
        assert ledger.findings(sentence) == [], sentence
    invalid = [
        ("PIM在c4的实测平均响应为0.90。", 0.9),
        ("PIM在c4的实测平均响应为0.75。", 0.75),
        ("PIM在c4的实测同区可靠性为0.60。", 0.6),
        ("PIM c4 mean response reached 0.90.", 0.9),
        ("PIM measured mean response in c4 reached 0.90.", 0.9),
        ("PIM在c4的实测响应≥0.90。", 0.9),
        ("TruFor在c1的实测平均响应为0.75。", 0.75),
        ("TruFor在c1的实测区域响应为0.75。", 0.75),
        ("TruFor在c1的同区可靠性为0.60。", 0.6),
        ("TruFor在c1的实测同区可靠性达到0.60。", 0.6),
        ("TruFor在c1的同区可靠性≥0.60。", 0.6),
        ("TruFor measured average response in c1 reached 0.75, meeting "
         "the strong-candidate standard.", 0.75),
        ("TruFor measured reliability in c1 is 0.60, exceeding the "
         "strong-candidate threshold.", 0.6),
    ]
    for sentence, value in invalid:
        findings = ledger.findings(sentence)
        assert any(f["kind"] == "fabricated_value" and f.get("value") == value
                   for f in findings), (sentence, findings)
    # Both values in a dual measurement sentence are checked.
    for sentence in (
            "TruFor测得区域响应0.75、可靠性0.60。",
            "TruFor measured response in c1 is 0.75 and reliability 0.60."):
        findings = ledger.findings(sentence)
        assert {0.75, 0.6} <= {
            f.get("value") for f in findings
            if f["kind"] == "fabricated_value"}, (sentence, findings)


def test_measured_values_equal_to_legal_thresholds_pass_when_supported():
    ledger = _ledger(pim_mean=0.90, tru_mean=0.75, tru_rel=0.60)
    valid = [
        "PIM在c4的实测平均响应达到0.90，符合强候选标准。",
        "PIM在c4的实测平均响应达到0.90，因此属于强候选。",
        "PIM该区域平均响应达到0.90，超过强候选标准。",
        "PIM在c4的实测响应达到0.90，符合0.90的强候选标准。",
        "PIM在c4的实测平均响应为0.90。",
        "PIM在c4的实测响应≥0.90。",
        "PIM measured mean response in c4 reached 0.90, meeting the "
        "strong-candidate standard.",
        "PIM measured mean response in c4 is 0.90, exceeding the "
        "strong-candidate threshold.",
        "TruFor在c1的实测平均响应为0.75，同区可靠性为0.60。",
        "TruFor测得区域响应0.75、可靠性0.60。",
        "TruFor在c1的实测响应达到0.75，符合0.75的强候选标准。",
        "TruFor在c1的同区可靠性≥0.60。",
        "TruFor measured response in c1 is 0.75 and reliability 0.60.",
    ]
    for sentence in valid:
        assert ledger.findings(sentence) == [], sentence


def test_same_sentence_measurement_and_threshold_split_and_order():
    ledger = _ledger(pim_mean=0.826, tru_mean=0.655, tru_rel=0.47)
    valid = [
        "PIM在c4的实测响应为0.826，低于强候选阈值0.90。",
        "低于强候选阈值0.90，PIM在c4的实测响应为0.826。",
        "PIM在c4的实测响应为0.826，低于强候选标准（0.90）。",
        "PIM measured response in c4 is 0.826, below the "
        "strong-candidate threshold 0.90.",
        "Below the strong-candidate threshold 0.90, PIM measured response "
        "in c4 is 0.826.",
    ]
    for sentence in valid:
        assert ledger.findings(sentence) == [], sentence
    cases = [
        ("PIM在c4的实测响应为0.999，高于强候选阈值0.90。",
         {("fabricated_value", 0.999)}),
        ("高于强候选阈值0.90，PIM在c4的实测响应为0.999。",
         {("fabricated_value", 0.999)}),
        ("PIM measured response in c4 is 0.999, above the strong-candidate "
         "threshold 0.90.", {("fabricated_value", 0.999)}),
        ("PIM在c4的实测响应为0.826，低于强候选阈值0.75。",
         {("unsupported_rule_threshold", 0.75)}),
        ("低于强候选阈值0.75，PIM在c4的实测响应为0.826。",
         {("unsupported_rule_threshold", 0.75)}),
        ("PIM measured response in c4 is 0.826, below the strong-candidate "
         "threshold 0.75.", {("unsupported_rule_threshold", 0.75)}),
        ("Below the strong-candidate threshold 0.75, PIM measured response "
         "in c4 is 0.826.", {("unsupported_rule_threshold", 0.75)}),
        ("PIM在c4的实测响应达到0.90，符合0.90的强候选标准。",
         {("fabricated_value", 0.9)}),
        ("符合0.90的强候选标准，PIM在c4的实测响应达到0.90。",
         {("fabricated_value", 0.9)}),
        ("PIM measured response in c4 reached 0.90, meeting the 0.90 "
         "strong-candidate threshold.", {("fabricated_value", 0.9)}),
        ("PIM在c4的实测响应达到0.75，符合0.75的强候选标准。",
         {("unsupported_rule_threshold", 0.75),
          ("fabricated_value", 0.75)}),
    ]
    for sentence, expected in cases:
        findings = ledger.findings(sentence)
        assert _defect_pairs(findings) == expected, (sentence, findings)


def test_rule_requirements_and_level_bounds_remain_legal_citations():
    ledger = _ledger(pim_mean=0.826, tru_mean=0.655, tru_rel=0.47)
    valid = [
        "PIM响应未达到强候选标准（0.90）。",
        "PIM自有区域平均响应需达到0.90才属于强候选。",
        "PIM该区域平均响应需达到0.90才属于强候选。",
        "TruFor强候选要求区域平均响应≥0.75且同区可靠性≥0.60。",
        "PIM响应达到0.90即为强候选。",
        "PIM response must reach 0.90 to be a strong candidate.",
        "PIM response reaches 0.90 to be a strong candidate.",
        "其三个自有候选（c1、c2、c3）的响应在区域层面达到“明显”水平"
        "（mean_response ≥ 0.75）。",
        "局部 Tampered 需要强同区响应（TruFor 自有区域响应≥0.75 且同区"
        "可靠性≥0.60）或 PIM 强响应（自有区域响应≥0.90）。",
    ]
    for sentence in valid:
        assert ledger.findings(sentence) == [], sentence
