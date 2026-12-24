"""§14.191 EvidenceLedger contextual numeric attribution tests."""
from __future__ import annotations

import json

import pytest

from state_machine.controller import (
    _latest_candidate_regions,
    _same_region_citation_findings,
    _structured_region_citation_findings,
)
from state_machine.validation_pipeline import validate_primary_evidence
from utils.evidence_ledger import Ledger

SERVED = ["probe_dino_expert", "trufor_expert", "pim_expert"]
TOOL_NAMES = {
    "probe_dino_expert": "probe",
    "trufor_expert": "trufor",
    "pim_expert": "pim",
}
DEFECT_KINDS = {"misattributed_value", "misattributed_field",
                "fabricated_value", "undelivered_field_reference"}


def _cand(cid, bbox, sources, mean, reliability=None, area=0.01,
          per_source=None):
    item = {
        "candidate_id": cid,
        "bbox_normalized_1000": bbox,
        "sources": list(sources),
        "mean_response": mean,
        "area_fraction": area,
        "high_response_pixels": 100,
        "per_source": per_source or {},
    }
    if reliability is not None:
        item["reliability"] = reliability
    return item


def _real_like_tokens():
    """024-like evidence: TruFor c1, merged PIM/TruFor c2, disjoint c1/c2."""
    trufor_c1 = _cand(
        "c1", [27, 0, 1000, 1000], ["trufor"], 0.829808,
        reliability=0.620, area=0.518466,
        per_source={"trufor": {
            "bbox_normalized_1000": [27, 0, 1000, 1000],
            "evidence_id": "E-tru", "mean_response": 0.829808,
            "area_fraction": 0.518466, "high_response_pixels": 543651,
            "reliability": 0.620}})
    trufor_c2 = _cand(
        "c2", [946, 856, 996, 990], ["trufor"], 0.761987,
        reliability=0.921513, area=0.004653,
        per_source={"trufor": {
            "bbox_normalized_1000": [946, 856, 996, 990],
            "evidence_id": "E-tru", "mean_response": 0.761987,
            "area_fraction": 0.004653, "high_response_pixels": 4879,
            "reliability": 0.921513}})
    trufor_c3 = _cand(
        "c3", [495, 583, 530, 609], ["trufor"], 0.512,
        reliability=0.700, area=0.001,
        per_source={"trufor": {
            "bbox_normalized_1000": [495, 583, 530, 609],
            "evidence_id": "E-tru", "mean_response": 0.512,
            "area_fraction": 0.001, "high_response_pixels": 100,
            "reliability": 0.700}})
    probe = {
        "source": "probe_dino_expert", "call_id": "probe",
        "evidence_id": "E-probe", "status": "measured",
        "raw_metric": 0.754647, "strength": 0.754647,
        "measurement_scope": "global",
    }
    trufor = {
        "source": "trufor_expert", "call_id": "trufor",
        "evidence_id": "E-tru", "status": "measured",
        "capability": "local_manipulation",
        "raw_metric": 0.369151, "strength": 0.369151,
        "measurement_scope": "global",
        "candidate_regions": [trufor_c1, trufor_c2, trufor_c3],
    }
    pim_c1 = dict(trufor_c1)
    pim_c1["spatial_relations"] = [{
        "relation_id": "xrel-c1-c2", "spatial_relation": "disjoint",
        "relation_type": "disjoint", "containment": None,
        "mask_basis": "actual_response_mask", "mask_iou": 0.0,
        "trufor_covered_by_pim": 0.0, "pim_covered_by_trufor": 0.0,
        "merged_by_existing_rule": False, "merged_candidate_id": None,
        "peer_candidate_id": "c2", "peer_expert": "pim",
        "peer_evidence_id": "E-pim", "evidence_id": "E-tru",
    }]
    pim_c2 = _cand(
        "c2", [946, 856, 996, 990], ["pim", "trufor"], 0.761987,
        reliability=0.921661, area=0.004653,
        per_source={
            "trufor": {
                "bbox_normalized_1000": [946, 856, 996, 990],
                "evidence_id": "E-tru", "mean_response": 0.761987,
                "area_fraction": 0.004653, "high_response_pixels": 4879,
                "reliability": 0.921513},
            "pim": {
                "bbox_normalized_1000": [946, 872, 983, 990],
                "evidence_id": "E-pim", "mean_response": 0.686902,
                "area_fraction": 0.004653, "high_response_pixels": 4879},
        })
    pim_c2["overlap"] = {
        "bbox_normalized_1000": [947, 872, 983, 990],
        "area_fraction": 0.002526, "high_response_pixels": 2649,
        "mask_iou": 0.52811, "overlap_fraction_of_trufor": 0.542939,
        "overlap_fraction_of_pim": 0.950826,
        "trufor_reliability_mean": 0.915636,
    }
    pim_c2["spatial_relations"] = [
        {"relation_id": "xrel-c1-c2", "spatial_relation": "disjoint",
         "relation_type": "disjoint", "containment": None,
         "mask_basis": "actual_response_mask", "mask_iou": 0.0,
         "trufor_covered_by_pim": 0.0, "pim_covered_by_trufor": 0.0,
         "merged_by_existing_rule": False, "merged_candidate_id": None,
         "peer_candidate_id": "c1", "peer_expert": "trufor",
         "peer_evidence_id": "E-tru", "evidence_id": "E-pim"},
        {"relation_id": "xrel-c2-c2", "spatial_relation": "overlap",
         "relation_type": "overlap", "containment": None,
         "mask_basis": "actual_response_mask", "mask_iou": 0.52811,
         "trufor_covered_by_pim": 0.542939,
         "pim_covered_by_trufor": 0.950826,
         "merged_by_existing_rule": True, "merged_candidate_id": "c2",
         "peer_candidate_id": "c2", "peer_expert": "pim",
         "peer_evidence_id": "E-pim", "evidence_id": "E-tru"},
        {"relation_id": "xrel-c3-c2", "spatial_relation": "disjoint",
         "relation_type": "disjoint", "containment": None,
         "mask_basis": "actual_response_mask", "mask_iou": 0.0,
         "trufor_covered_by_pim": 0.0, "pim_covered_by_trufor": 0.0,
         "merged_by_existing_rule": False, "merged_candidate_id": None,
         "peer_candidate_id": "c3", "peer_expert": "trufor",
         "peer_evidence_id": "E-tru", "evidence_id": "E-pim"},
    ]
    pim_c3 = dict(trufor_c3)
    pim_c3["sources"] = ["pim"]
    pim_c3["per_source"] = {"pim": {
        "bbox_normalized_1000": [495, 583, 530, 609],
        "evidence_id": "E-pim", "mean_response": 0.512,
        "area_fraction": 0.001, "high_response_pixels": 100}}
    pim = {
        "source": "pim_expert", "call_id": "pim",
        "evidence_id": "E-pim", "status": "measured",
        "capability": "local_manipulation",
        "raw_metric": None, "strength": 0.5,
        "measurement_scope": "global",
        "candidate_regions": [pim_c1, pim_c2, pim_c3],
        "candidate_spatial_relations": [
            {"trufor_candidate_id": "c1", "pim_candidate_id": "c2",
             "spatial_relation": "disjoint", "relation_type": "disjoint",
             "mask_basis": "actual_response_mask", "mask_iou": 0.0,
             "trufor_covered_by_pim": 0.0,
             "pim_covered_by_trufor": 0.0,
             "merged_by_existing_rule": False,
             "pim_in_trufor_mask": {
                 "mean_response": 0.016971, "peak_response": 0.905882,
                 "high_response_fraction": 0.003039},
             "trufor_in_pim_mask": {
                 "mean_response": 0.795823, "peak_response": 0.939477}},
            {"trufor_candidate_id": "c2", "pim_candidate_id": "c2",
             "spatial_relation": "overlap", "relation_type": "overlap",
             "mask_basis": "actual_response_mask", "mask_iou": 0.52811,
             "trufor_covered_by_pim": 0.542939,
             "pim_covered_by_trufor": 0.950826,
             "merged_by_existing_rule": True,
             "pim_in_trufor_mask": {
                 "mean_response": 0.520071, "peak_response": 0.905882,
                 "high_response_fraction": 0.542939},
             "trufor_in_pim_mask": {
                 "mean_response": 0.795823, "peak_response": 0.939477}},
        ],
    }
    return [probe, trufor, pim]


def _ledger():
    return Ledger.from_session(
        _real_like_tokens(), served=SERVED, tool_names=TOOL_NAMES)


def _defects(findings):
    return [f for f in findings if f.get("severity") == "defect"]


def _dual_source_tokens():
    """One candidate c1 measured by both experts with different values."""
    candidate = _cand(
        "c1", [100, 100, 300, 300], ["trufor", "pim"], 0.830,
        reliability=0.620, area=0.04,
        per_source={
            "trufor": {
                "bbox_normalized_1000": [100, 100, 300, 300],
                "evidence_id": "E-tru", "mean_response": 0.830,
                "reliability": 0.620, "area_fraction": 0.04,
                "high_response_pixels": 100},
            "pim": {
                "bbox_normalized_1000": [100, 100, 300, 300],
                "evidence_id": "E-pim", "mean_response": 0.910,
                "reliability": 0.410, "area_fraction": 0.04,
                "high_response_pixels": 100},
        })
    probe = {"source": "probe_dino_expert", "call_id": "probe",
             "evidence_id": "E-probe", "status": "measured",
             "raw_metric": 0.7546, "strength": 0.7546,
             "measurement_scope": "global"}
    trufor = {"source": "trufor_expert", "call_id": "trufor",
              "evidence_id": "E-tru", "status": "measured",
              "raw_metric": 0.3692, "strength": 0.3692,
              "measurement_scope": "global",
              "candidate_regions": [candidate]}
    pim = {"source": "pim_expert", "call_id": "pim",
           "evidence_id": "E-pim", "status": "measured",
           "raw_metric": None, "strength": 0.5,
           "measurement_scope": "global",
           "candidate_regions": [candidate]}
    return [probe, trufor, pim]


# --- §2.3 required scenarios ------------------------------------------------

def test_sequence_probe_then_trufor_candidate():
    ledger = _ledger()
    for text in (
        "PROBE 0.7546，TruFor c1 响应0.830。",
        "TruFor c1 响应0.830，PROBE 为0.7546。",
        "整图AI生成嫌疑高（PROBE 0.7546），局部篡改证据强"
        "（TruFor c1 响应0.830，覆盖全图；PIM c2 与之交叠）。",
    ):
        findings = ledger.findings(text)
        assert not _defects(findings), (text, findings)


def test_parenthetical_probe_and_trufor_claims():
    ledger = _ledger()
    text = ("PROBE（0.7546）支持总体 Fake，"
            "TruFor c1（响应0.830，可靠性0.620）支持局部疑点。")
    findings = ledger.findings(text)
    assert not _defects(findings), findings
    assert ledger.measured["trufor_expert"].delivered[
        "candidate_regions.c1.mean_response"] == pytest.approx(0.829808)


def test_same_sentence_multiple_experts_different_candidates():
    ledger = _ledger()
    text = "TruFor c1 响应0.830，PIM c2 响应0.687。"
    findings = ledger.findings(text)
    assert not _defects(findings), findings
    # Values are actually bound to the right candidate and source.
    wrong = ledger.findings("PIM c1 响应0.830。")
    assert any(f["kind"] == "misattributed_value"
               and f["source"] == "trufor_expert" for f in wrong), wrong


def test_same_candidate_two_experts_different_response_and_reliability():
    ledger = Ledger.from_session(
        _dual_source_tokens(), served=SERVED, tool_names=TOOL_NAMES)
    clean = ("TruFor c1 响应0.830，同区可靠性0.620；"
             "PIM c1 响应0.910，可靠性0.410。")
    assert not _defects(ledger.findings(clean)), ledger.findings(clean)
    wrong_trufor = ledger.findings("TruFor c1 响应0.910。")
    assert wrong_trufor and wrong_trufor[0]["kind"] == "misattributed_value"
    assert wrong_trufor[0]["source"] == "pim_expert"
    wrong_pim = ledger.findings("PIM c1 同区可靠性0.620。")
    assert wrong_pim and wrong_pim[0]["kind"] == "misattributed_value"
    assert wrong_pim[0]["source"] == "trufor_expert"


def test_multiple_candidates_response_and_reliability():
    ledger = _ledger()
    clean = ("TruFor c1 响应0.830、可靠性0.620；"
             "c2 响应0.762、可靠性0.922。")
    assert not _defects(ledger.findings(clean)), ledger.findings(clean)
    wrong = ledger.findings("TruFor c1 同区可靠性0.922。")
    assert any(f["kind"] == "misattributed_value"
               and f["source"] == "trufor_expert" for f in wrong), wrong


def test_image_level_score_and_region_score_together():
    ledger = _ledger()
    text = ("PROBE 图级分数0.7546，TruFor 图级异常分数0.3692，"
            "c1 区域响应0.830。")
    assert not _defects(ledger.findings(text)), ledger.findings(text)
    # A region value attributed to PROBE is still caught.
    wrong = ledger.findings("PROBE 区域响应0.830。")
    assert _defects(wrong), wrong


def test_measured_score_and_rule_threshold_together():
    ledger = _ledger()
    for text in (
        "TruFor c1 响应0.830，可靠性0.620，超过强候选阈值0.75/0.60。",
        "PIM c2 响应0.687，未达到强候选标准0.90。",
    ):
        findings = ledger.findings(text)
        assert not _defects(findings), (text, findings)
    # A bare wrong measured value equal to a threshold is still a defect.
    bad = ledger.findings("TruFor c1 响应0.900。")
    assert _defects(bad), bad


def test_iou_coverage_area_and_expert_scores_coexist():
    ledger = _ledger()
    for text in (
        "TruFor c1 与 PIM c2 的 mask_iou 为0.000，"
        "TruFor c1 响应0.830，覆盖全图51.8%。",
        "TruFor c1 与 PIM c2 的 mask_iou 为0.528，"
        "PIM c2 响应0.687，可靠性0.922 为 TruFor 侧可靠性。",
    ):
        findings = ledger.findings(text)
        assert not _defects(findings), (text, findings)


def test_true_wrong_value_attributed_to_another_expert():
    ledger = _ledger()
    cases = (
        ("TruFor 响应0.7546。", "probe_dino_expert"),
        ("PROBE 0.3692。", "trufor_expert"),
        ("PIM c2 响应0.762。", "trufor_expert"),
        ("TruFor c2 响应0.687。", "pim_expert"),
    )
    for text, source in cases:
        findings = ledger.findings(text)
        assert any(f["kind"] == "misattributed_value"
                   and f["source"] == source for f in findings), (text, findings)
    wrong_field = ledger.findings("TruFor c1 同区可靠性0.830。")
    assert any(f["kind"] == "misattributed_field" for f in wrong_field), wrong_field


def test_nonexistent_candidate_and_evidence_id_are_reported():
    ledger = _ledger()
    wrong_cand = ledger.findings("TruFor c9 响应0.830。")
    assert _defects(wrong_cand), wrong_cand
    chain = _real_like_tokens()
    candidates = _latest_candidate_regions(chain)
    verdict = {
        "verdict": "Fake", "local_manipulation": "Tampered",
        "primary_evidence": ["E-does-not-exist"],
        "suspicious_regions": [{
            "candidate_id": "c9", "bbox": [100, 100, 300, 300],
            "reason": "TruFor c9 支持局部篡改",
            "evidence": ["E-does-not-exist"]}],
        "report": "局部篡改。",
    }
    structured = _structured_region_citation_findings(
        "TruFor c9 支持局部篡改", verdict, candidates, chain)
    assert any(f.get("code") == "candidate_id_not_found" for f in structured), structured
    primary = validate_primary_evidence(
        verdict, None, chain, tool_names=TOOL_NAMES)
    assert any(f.get("code") == "primary_evidence_unknown" for f in primary), primary


def test_correct_numbers_but_wrong_spatial_claim_is_still_caught():
    ledger = _ledger()
    chain = _real_like_tokens()
    text = ("PIM c2 与 TruFor c1 存在实际掩码交叠（overlap），"
            "TruFor c1 响应0.830，支持局部篡改。")
    assert not _defects(ledger.findings(text)), ledger.findings(text)
    spatial = _same_region_citation_findings(
        text, _latest_candidate_regions(chain))
    assert spatial and spatial[0]["kind"] == "same_region_citation", spatial
    verdict = {
        "verdict": "Fake", "local_manipulation": "Tampered",
        "primary_evidence": ["E-tru", "E-pim"],
        "suspicious_regions": [{
            "bbox": [27, 0, 1000, 1000], "scope": "local_candidate",
            "reason": "TruFor c1 响应0.830，且 PIM c2 与之存在实际掩码交叠"
                      "（overlap），支持局部篡改。",
            "evidence": ["E-tru", "E-pim"]}],
        "report": text,
    }
    structured = _structured_region_citation_findings(
        text, verdict, _latest_candidate_regions(chain), chain)
    assert any(f.get("code") in (
        "evidence_candidate_mismatch", "same_region_support_missing")
        for f in structured), structured


def test_024_report_no_misattributed_probe_value():
    ledger = _ledger()
    report = ("整图AI生成嫌疑高（PROBE 0.7546），局部篡改证据强"
              "（TruFor c1 响应0.830，覆盖全图；PIM c2 与之交叠），"
              "支持整体为AI生成图像且局部被篡改。")
    findings = ledger.findings(report)
    assert not any(f.get("kind") == "misattributed_value"
                   and f.get("value") == pytest.approx(0.7546)
                   for f in findings), findings
    assert not _defects(findings), findings


def test_ambiguous_multi_expert_clause_is_flagged_as_ambiguous_not_defect():
    ledger = _ledger()
    findings = ledger.findings("PROBE 与 TruFor 分别返回 0.7546 与 0.830。")
    assert any(f["kind"] == "ambiguous_attribution" for f in findings), findings
    assert not _defects(findings), findings


def test_contextual_candidate_does_not_leak_backwards_into_probe():
    ledger = _ledger()
    # Candidate only appears after the PROBE value in the same clause /
    # sentence; the earlier value must remain a global score.
    findings = ledger.findings("PROBE 0.7546（见 c1 的局部证据）。")
    assert not _defects(findings), findings


def test_bare_expert_value_is_checked():
    ledger = _ledger()
    bad = ledger.findings("PROBE 0.3692。")
    assert any(f["kind"] == "misattributed_value"
               and f["source"] == "trufor_expert" for f in bad), bad


def test_parenthetical_fields_quoted_digits_and_area_percent_context():
    ledger = _ledger()
    for text in (
        "TruFor 的主要候选 c1（全图响应0.830，可靠性0.620）和"
        "PIM 的主要候选 c2（右下角响应0.687）在区域有重叠（IoU 0.000）。",
        "TruFor 候选 c1（覆盖全图51.85%，响应明显且可靠性较高）。",
        "TruFor 返回的强候选 c1 覆盖图像顶部手写数字“31803055”下方的文字区域。",
        "PIM c2 (mean 0.687, area 0.47%) is the local candidate.",
    ):
        findings = ledger.findings(text)
        assert not _defects(findings), (text, findings)


def test_measured_probability_with_parenthetical_comparison_threshold_is_clean():
    ledger = _ledger()
    for text in (
        "PROBE 工具返回整图 AI 生成类预测概率 0.7546（低于其诊断阈值 0.5），支持图像为真实（Real）。",
        "TruFor 工具返回局部篡改检测分数 0.3692（低于其诊断阈值 0.5）。",
        "TruFor c1 响应0.830（符合强候选标准）。",
    ):
        findings = ledger.findings(text)
        assert not _defects(findings), (text, findings)
