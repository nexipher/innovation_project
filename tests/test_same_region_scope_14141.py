"""§14.141: candidate-scoped same-region citation text regression tests."""
from __future__ import annotations

from state_machine.controller import _same_region_citation_findings


def _ps(source, eid, bbox, mean, reliability=None):
    entry = {
        "bbox_normalized_1000": bbox,
        "evidence_id": eid,
        "mean_response": mean,
        "area_fraction": 0.005,
        "high_response_pixels": 100,
    }
    if reliability is not None:
        entry["reliability"] = reliability
    return entry


def _cand(cid, bbox, per_source, overlap=None, area=0.005):
    item = {
        "candidate_id": cid,
        "bbox_normalized_1000": bbox,
        "sources": list(per_source),
        "mean_response": max((v.get("mean_response", 0)
                              for v in per_source.values()), default=0),
        "area_fraction": area,
        "reliability": next((v.get("reliability") for v in per_source.values()
                             if v.get("reliability") is not None), None),
        "per_source": per_source,
    }
    if overlap is not None:
        item["overlap"] = overlap
    return item


def _c026_candidates():
    """Candidate snapshot values for EditBench 026 bird original."""
    return [
        _cand("c1", [731, 114, 983, 593], {
            "trufor": _ps("trufor", "E-88988c98bc",
                          [731, 114, 983, 593], 0.680705, 0.415422),
        }, area=0.054631),
        _cand("c2", [945, 854, 1000, 991], {
            "trufor": _ps("trufor", "E-88988c98bc",
                          [946, 854, 1000, 990], 0.888823, 0.656176),
            "pim": _ps("pim", "E-8f35ff150c",
                       [945, 855, 992, 991], 0.817549),
        }, overlap={
            "bbox_normalized_1000": [946, 855, 992, 990],
            "high_response_pixels": 5360,
            "mask_iou": 0.851334,
            "overlap_fraction_of_trufor": 0.877538,
            "overlap_fraction_of_pim": 0.966114,
        }, area=0.005825),
        _cand("c3", [298, 440, 315, 453], {
            "trufor": _ps("trufor", "E-88988c98bc",
                          [298, 440, 315, 453], 0.577449, 0.643527),
        }, area=0.000149),
        _cand("c4", [429, 306, 575, 475], {
            "pim": _ps("pim", "E-8f35ff150c",
                       [429, 306, 575, 475], 0.677007),
        }, area=0.009435),
    ]


# Exact original investigation reasoning output from EditBench 026 bird
# original (§14.141 run12 trace) that previously produced the false positive.
ORIGINAL_026_OUTPUT = (
    "PROBE 工具返回的原始分数为 0.9805，位于 [0.8, 1.0] 高档，显著增强整图 "
    "AI 生成嫌疑，足以支持整体 Fake 判定。\n\n"
    "局部编辑方面，trufor 和 pim 工具均已测量。trufor 的主要候选 c1（bbox "
    "[731, 114, 983, 593]）响应 0.681（区域响应中等），同区可靠性 0.415（中等），"
    "未达到强候选标准，且该区域在原图中为珊瑚礁的一部分，属于自然结构，可解释，"
    "应排除。候选 c2（bbox [946, 854, 1000, 990]）响应 0.888823（区域响应明显），"
    "同区可靠性 0.656176（较高），但该区域在原图中为“Imagen”水印，属于非内容结构，"
    "可解释，应排除。pim 的主要候选 c2（bbox [945, 855, 992, 991]）响应 0.818"
    "（区域响应明显），与 trufor 的 c2 重叠，mask IoU 0.851，但该区域在原图中为"
    "“Imagen”水印，属于非内容结构，可解释，应排除。pim 的独立候选 c4（bbox "
    "[429, 306, 575, 475]）响应 0.677007（区域响应中等），但该区域在原图中为珊瑚礁"
    "的一部分，属于自然结构，可解释，应排除。因此，所有候选均被原图内容解释，"
    "无证据支持局部编辑。\n\n"
    "由于所有候选均被原图内容解释，且 trufor 和 pim 的图级异常分数偏低，局部编辑的"
    "判断为 Not tampered。但整体 Fake 已由 PROBE 的高分支持，且局部编辑的判断不影响"
    "整体 Fake 的结论。"
)


def test_original_026_output_has_no_cross_candidate_same_region_false_positive():
    candidates = _c026_candidates()
    findings = _same_region_citation_findings(
        ORIGINAL_026_OUTPUT, candidates)
    assert findings == []
    # The text really does contain a same-region statement for c2 and an
    # independent PIM-only c4; the checker must bind each to its candidate.
    assert "trufor 的 c2 重叠" in ORIGINAL_026_OUTPUT
    assert "独立候选 c4" in ORIGINAL_026_OUTPUT


def test_correct_dual_expert_same_region_claim_passes():
    candidates = _c026_candidates()
    text = (
        "TruFor 的主要候选 c2 与 PIM 的候选 c2 在右下角水印区域有实际热区重叠，"
        "同区共同支持局部编辑；两者的可靠性中等偏高。")
    assert _same_region_citation_findings(text, candidates) == []


def test_independent_candidate_claim_passes_and_does_not_borrow_neighbor_claim():
    candidates = _c026_candidates()
    text = (
        "TruFor 的 c2 与 PIM 的 c2 在右下角水印区域重叠，共同支持局部编辑。"
        "PIM 的独立候选 c4 位于画面中部珊瑚区域，是另一处独立响应，不构成同区共同支持。")
    assert _same_region_citation_findings(text, candidates) == []


def test_wrong_dual_expert_claim_on_single_source_candidate_is_flagged():
    candidates = _c026_candidates()
    text = (
        "PIM 的独立候选 c4（[429, 306, 575, 475]）响应 0.677，与 TruFor 在同区"
        "重叠，两位专家共同支持局部编辑。")
    findings = _same_region_citation_findings(text, candidates)
    assert len(findings) == 1
    finding = findings[0]
    assert finding["kind"] == "same_region_citation"
    assert finding["candidate_id"] == "c4"
    assert finding["bbox"] == [429, 306, 575, 475]
    assert "只有 PIM 来源" in finding["why"]


def test_wrong_dual_expert_claim_on_trufor_only_candidate_is_flagged():
    candidates = _c026_candidates()
    text = (
        "TruFor 的候选 c1 与 PIM 的热区在左上区域重叠，二者同区支持局部编辑。")
    findings = _same_region_citation_findings(text, candidates)
    assert len(findings) == 1
    assert findings[0]["candidate_id"] == "c1"
    assert "只有 TruFor 来源" in findings[0]["why"]


def test_same_region_claim_must_not_be_triggered_by_negated_summary_sentence():
    candidates = _c026_candidates()
    text = (
        "TruFor 的候选 c2 与 PIM 的候选 c2 在右下角水印区域重叠，但该处为水印，"
        "应排除。因此，所有候选均被原图内容解释，无证据支持局部编辑。")
    assert _same_region_citation_findings(text, candidates) == []
