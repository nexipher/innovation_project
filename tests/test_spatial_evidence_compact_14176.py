"""§14.176 compact spatial evidence delivery and synthesis-scope tests."""
from __future__ import annotations

import copy
import json

import numpy as np
from PIL import Image

from state_machine.candidate_regions import build_candidates_with_spatial
from state_machine.controller import (
    ForensicStateMachine, _spatial_relation_note_hint,
)
from state_machine.evidence_tokenizer import EvidenceTokenizer
from state_machine.spatial_relations import (
    SPATIAL_EVIDENCE_LEGEND, format_spatial_evidence_compact,
)
from state_machine.synthesis_report import prepare_independent_synthesis
from utils.evidence_ledger import Ledger, correction_note


def _rect_map(shape, boxes, value=0.9):
    arr = np.zeros(shape, dtype=np.float32)
    for y0, x0, y1, x1 in boxes:
        arr[y0:y1, x0:x1] = value
    return arr


def _synthetic_bundle():
    h = w = 200
    tru = _rect_map((h, w), [(20, 20, 26, 26), (40, 30, 47, 37),
                             (65, 25, 71, 31)], 0.85)
    pim = _rect_map((h, w), [(10, 10, 100, 110)], 0.90)
    conf = np.full((h, w), 0.2, dtype=np.float32)
    for box in [(20, 20, 26, 26), (40, 30, 47, 37), (65, 25, 71, 31)]:
        y0, x0, y1, x1 = box
        conf[y0:y1, x0:x1] = 0.8
    maps = {
        "trufor_expert": {"map": tru, "conf": conf},
        "pim_expert": {"map": pim, "conf": None},
    }
    labels = {"trufor_expert": "trufor", "pim_expert": "pim"}
    ids = {"trufor_expert": "E-t", "pim_expert": "E-p"}
    step1 = build_candidates_with_spatial(
        {"trufor_expert": maps["trufor_expert"]}, h, w,
        source_labels=labels, evidence_ids=ids)
    step2 = build_candidates_with_spatial(
        maps, h, w, source_labels=labels, evidence_ids=ids,
        previous=step1["candidates"])
    return step1, step2


def _tokens():
    step1, step2 = _synthetic_bundle()
    tru = {
        "source": "trufor_expert", "call_id": "trufor",
        "capability": "local_manipulation", "evidence_id": "E-t",
        "evidence_name": "manipulation_anomaly_score", "status": "measured",
        "measurement_scope": "global", "raw_metric": 0.4, "strength": 0.4,
        "threshold": 0.5, "model_delivered": "slim",
        "candidate_regions": step1["candidates"],
    }
    pim = {
        "source": "pim_expert", "call_id": "pim",
        "capability": "local_manipulation", "evidence_id": "E-p",
        "evidence_name": "manipulation_probability_map", "status": "measured",
        "measurement_scope": "global", "raw_metric": None, "strength": 0.5,
        "threshold": 0.5, "model_delivered": "slim", "score_available": False,
        "candidate_regions": step2["candidates"],
        "candidate_spatial_relations": step2["spatial_relations"],
        "candidate_spatial_relation_basis": "actual_response_mask",
        "candidate_spatial_relation_thresholds": {
            "overlap_mask_iou": 0.20, "containment_coverage": 0.80,
            "partial_overlap_coverage": 0.20},
    }
    return tru, pim, step2["spatial_relations"]


def test_compact_spatial_evidence_keeps_required_fields_and_single_legend():
    step1, step2 = _synthetic_bundle()
    rels = step2["spatial_relations"]
    compact = format_spatial_evidence_compact(rels)
    assert compact["basis"] == "actual_response_mask"
    assert compact["legend"] == SPATIAL_EVIDENCE_LEGEND
    for name in ("containment", "overlap", "partial_overlap",
                 "weak_overlap", "disjoint"):
        assert name in compact["legend"]
    assert "未合并不代表无交集" in compact["legend"]
    assert "bbox" in compact["legend"]
    assert len(compact["relations"]) == 3
    first = compact["relations"][0]
    assert "TruFor c1 ⊂ PIM c4" in first
    assert "containment/pim_contains_trufor" in first
    assert "实际掩码IoU 0.005" in first
    assert "TruFor c1被PIM c4覆盖 100.0%" in first
    assert "PIM c4被TruFor c1覆盖 0.5%" in first
    assert "PIM在TruFor c1实际掩码内" in first
    assert "TruFor可靠性0.800" in first
    assert "两候选未合并" in first
    assert "bbox" not in first  # bbox stats stay separate in pim_region_check
    # Definitions are stated once, not repeated per relation.
    assert SPATIAL_EVIDENCE_LEGEND.count("containment=") == 1
    assert sum(item.count("containment=") for item in compact["relations"]) == 0


def test_partial_overlap_compact_is_explicit_about_intersection():
    rel = {
        "trufor_candidate_id": "c2", "pim_candidate_id": "c5",
        "spatial_relation": "partial_overlap",
        "mask_iou": 0.018667,
        "trufor_covered_by_pim": 0.504231,
        "pim_covered_by_trufor": 0.019016,
        "pim_in_trufor_mask": {"mean_response": 0.494751,
                               "peak_response": 0.537255,
                               "high_response_fraction": 0.511283,
                               "trufor_reliability_mean": 0.517178},
        "trufor_in_pim_mask": {"mean_response": 0.0877,
                               "peak_response": 0.687,
                               "high_response_fraction": 0.019,
                               "reliability_mean": 0.926},
        "merged_by_existing_rule": False,
    }
    compact = format_spatial_evidence_compact(
        [rel, {"trufor_candidate_id": "c1", "pim_candidate_id": "c4",
               "spatial_relation": "disjoint"}])
    assert compact["relations"][0].startswith("TruFor c2 ⋂ PIM c5")
    assert "partial_overlap，存在部分实际掩码交集" in compact["relations"][0]
    assert "未合并不代表无交集" in compact["legend"]
    assert "disjoint" in compact["disjoint"]
    assert "TruFor c1 – PIM c4" in compact["disjoint"]


def test_disjoint_relations_are_grouped_not_expanded_per_pair():
    rels = []
    for tc in ("c1", "c2", "c3"):
        for pc in ("c4", "c5"):
            rels.append({"trufor_candidate_id": tc,
                         "pim_candidate_id": pc,
                         "spatial_relation": "disjoint"})
    compact = format_spatial_evidence_compact(rels)
    assert compact["relations"] == []
    assert "TruFor c1/c2/c3 – PIM c4" in compact["disjoint"]
    assert "TruFor c1/c2/c3 – PIM c5" in compact["disjoint"]


def test_tokenizer_keeps_backend_full_but_model_visible_spatial_is_compact():
    tru, pim, rels = _tokens()
    visible = EvidenceTokenizer.model_visible(pim, request_mode="deep")
    raw = json.dumps(visible, ensure_ascii=False)
    assert "candidate_spatial_relations" not in raw
    assert "candidate_spatial_relations_note" not in raw
    assert all("spatial_relations" not in c
               for c in visible["candidate_regions"])
    assert visible["spatial_evidence"]["relations"] == \
        format_spatial_evidence_compact(rels)["relations"]
    assert raw.count("未合并不代表无交集") == 1
    assert "merged_by_existing_rule" not in raw
    assert raw.count("两候选未合并") == 3
    # relation facts appear once in compact form; no full backend dict in view
    assert raw.count("TruFor c1 ⊂ PIM c4") == 1
    assert "pim_region_check" not in visible
    # §14.176: a merged candidate's legacy `overlap` relation and derived
    # overlap summary are removed from the model view when spatial_evidence
    # is present (they stay on the backend token).
    pim_overlap = dict(pim)
    pim_overlap["candidate_regions"] = [dict(c) for c in pim["candidate_regions"]]
    pim_overlap["candidate_regions"][0]["overlap"] = copy.deepcopy(rels[0])
    pim_overlap["candidate_regions"][0]["cross_expert_overlap_iou"] = 0.005
    pim_overlap["candidate_regions"][0]["cross_expert_overlap_bbox"] = [1, 2, 3, 4]
    visible_overlap = EvidenceTokenizer.model_visible(
        pim_overlap, request_mode="deep")
    visible_overlap_raw = json.dumps(visible_overlap, ensure_ascii=False)
    first_candidate = visible_overlap["candidate_regions"][0]
    assert "overlap" not in first_candidate
    assert "cross_expert_overlap_iou" not in first_candidate
    assert "cross_expert_overlap_bbox" not in first_candidate
    assert "merged_by_existing_rule" not in visible_overlap_raw
    assert "`overlap` is the actual mask intersection" not in \
        visible_overlap["candidate_regions_note"]
    assert "spatial_evidence" in visible_overlap["candidate_regions_note"]
    # Compact pim_region_check keeps bbox stats but drops spatial duplicates.
    pim_with_check = dict(pim)
    pim_with_check["pim_region_check"] = {
        "schema": "pim_region_check/1", "requested_region": None,
        "prior_candidate_regions": [{
            "candidate_id": "c1", "bbox": [100, 100, 130, 130],
            "source": "prior_trufor_candidate", "region_basis": "bbox",
            "mean_response": 0.88, "peak_response": 0.93,
            "high_response_fraction": 1.0, "high_response_pixels": 10,
            "same_region_support": False,
            "mask_relation_available": True,
            "spatial_relation": "containment", "mask_iou": 0.005,
            "actual_mask_response": rels[0]["pim_in_trufor_mask"],
            "bbox_response_stats": rels[0]["bbox_response_stats"],
            "spatial_relations": [],
        }],
        "independent_candidates": ["c4"],
        "independent_candidate_details": [{
            "candidate_id": "c4", "bbox": [50, 50, 500, 550],
            "mean_response": 0.9, "response_band": "区域响应很强",
            "sources": ["pim"], "spatial_relation": "containment",
            "mask_iou": 0.005}],
        "actual_high_response": {"has_high_response": True},
        "candidate_spatial_relations": rels,
        "spatial_relation_thresholds": {"overlap_mask_iou": 0.20},
    }
    visible2 = EvidenceTokenizer.model_visible(
        pim_with_check, request_mode="deep")
    check = visible2.get("pim_region_check") or {}
    assert check.get("region_basis") == "bbox"
    assert "candidate_spatial_relations" not in check
    assert "spatial_relation_thresholds" not in check
    prior = (check.get("prior_candidate_regions") or [])[0]
    assert prior["region_basis"] == "bbox"
    assert "mean_response" in prior and "peak_response" in prior
    assert "spatial_relations" not in prior
    assert "actual_mask_response" not in prior
    assert "bbox_response_stats" not in prior
    indep = (check.get("independent_candidate_details") or [])[0]
    assert "spatial_relation" not in indep and "mask_iou" not in indep
    assert "spatial_evidence" in visible2
    # Backend token still keeps the complete exact relation records.
    assert len(pim["candidate_spatial_relations"]) == 3
    assert "mask_iou" in pim["candidate_spatial_relations"][0]
    assert "bbox_response_stats" in pim["candidate_spatial_relations"][0]
    # Single-expert token (no cross-expert relations) has no spatial field.
    tru_visible = EvidenceTokenizer.model_visible(tru, request_mode="deep")
    assert "spatial_evidence" not in tru_visible


def test_compact_values_remain_citation_valid():
    tru, pim, rels = _tokens()
    ledger = Ledger.from_session(
        [tru, pim], served=["trufor_expert", "pim_expert"],
        tool_names={"trufor_expert": "trufor", "pim_expert": "pim"})
    visible = EvidenceTokenizer.model_visible(pim, request_mode="deep")
    compact_text = "；".join(visible["spatial_evidence"]["relations"])
    # Sentence cites rounded values that actually appear in the compact
    # spatial evidence (and are exact fields in the backend ledger).
    sentence = (
        "TruFor c1 与 PIM c4 实际掩码 IoU 为 0.005，TruFor c1 被 PIM c4 覆盖 "
        "100.0%，PIM 在 TruFor c1 实际掩码内平均响应 0.900，TruFor 可靠性 0.800，"
        "未按现有 IoU 规则合并。")
    findings = ledger.findings(sentence)
    assert not [f for f in findings if f.get("kind") in (
        "fabricated_value", "misattributed_field", "misattributed_value")], findings
    assert compact_text


def test_deep_note_points_to_spatial_evidence_without_repeating_values():
    tru, pim, rels = _tokens()
    fsm = object.__new__(ForensicStateMachine)
    fsm._call_by_source = {"trufor_expert": "trufor", "pim_expert": "pim"}
    fsm._capabilities = {}
    fsm._tool_id = lambda source: fsm._call_by_source.get(source, source)
    fsm._capability_key = lambda source: "local_manipulation"
    note = ForensicStateMachine._deep_local_evidence_note(
        fsm, [tru, pim], "pim_expert")["note"]
    assert "spatial_evidence" in note
    assert "空间包含关系" in note
    assert "实际掩码IoU" not in note
    assert "100.0%" not in note
    hint = _spatial_relation_note_hint(rels)
    assert "空间包含关系" in hint
    assert "0.005" not in hint


def test_single_expert_synthesis_matches_a0_scope_without_spatial_lines():
    tru, pim, rels = _tokens()
    tmp = __import__("tempfile").mkdtemp()
    image_path = f"{tmp}/x.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(image_path)
    verdict = {"verdict": "Real", "local_manipulation": "Not tampered",
               "certainty": "Medium",
               "report": "仅依据 TruFor 的测量，局部证据不足。",
               "suspicious_regions": []}
    served = [
        {"source": "trufor_expert", "tool": "trufor",
         "capability": "local_manipulation"},
        {"source": "pim_expert", "tool": "pim",
         "capability": "local_manipulation"},
    ]
    res = prepare_independent_synthesis(
        verdict, "<reasoning>证据有限。</reasoning>", [tru], image_path,
        served, measured_sources={"trufor_expert": "E-t"})
    ctx = res["context_text"]
    assert "跨专家实际响应掩码空间关系" not in ctx
    assert "提到两专家同区响应时写明 TruFor 与 PIM 是否在该区域实际重叠" in ctx
    assert "只有实际热区重叠才算同区响应" in ctx
    assert "包含/部分重合关系时" not in ctx
    assert "spatial_relation_count" not in res
    # A0/main wording preserved character-for-character on these lines.
    assert ("- 以上各局部区域应分别评价；只有实际热区重叠才算同区响应，"
            "不同位置的平均响应、峰值或可靠性不能互相替代或拼成同区支持。") in ctx


def test_dual_synthesis_uses_one_compact_spatial_block():
    tru, pim, rels = _tokens()
    tmp = __import__("tempfile").mkdtemp()
    image_path = f"{tmp}/x.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(image_path)
    verdict = {"verdict": "Uncertain", "local_manipulation": "Uncertain",
               "certainty": "Low", "report": "两专家测量均有限。",
               "suspicious_regions": []}
    served = [
        {"source": "trufor_expert", "tool": "trufor",
         "capability": "local_manipulation"},
        {"source": "pim_expert", "tool": "pim",
         "capability": "local_manipulation"},
    ]
    res = prepare_independent_synthesis(
        verdict, "<reasoning>证据有限。</reasoning>", [tru, pim], image_path,
        served, measured_sources={
            "trufor_expert": "E-t", "pim_expert": "E-p"})
    ctx = res["context_text"]
    assert res.get("spatial_relation_count") == 3
    assert ctx.count("containment=") == 1
    assert ctx.count("TruFor c1 ⊂ PIM c4") == 1
    assert "未合并不代表无交集" in ctx
    assert "pim_region_check 中 region_basis=bbox" in ctx
    assert "空间包含/部分重合关系时" in ctx
    assert "在其他位置发现独立热点" not in ctx
    # A candidate-level legacy `overlap` summary must not duplicate the
    # compact cross-expert spatial block in synthesis context.
    tru_merged = dict(tru)
    pim_merged = dict(pim)
    cand0 = dict(pim["candidate_regions"][0])
    cand0["overlap"] = {
        "bbox_normalized_1000": [20, 20, 26, 26],
        "high_response_pixels": 36, "overlap_fraction_of_trufor": 1.0,
        "mask_iou": 0.005, "spatial_relation": "overlap",
        "merged_by_existing_rule": True,
    }
    pim_merged["candidate_regions"] = [cand0]
    res_dup = prepare_independent_synthesis(
        verdict, "<reasoning>证据有限。</reasoning>", [tru_merged, pim_merged],
        image_path, served, measured_sources={
            "trufor_expert": "E-t", "pim_expert": "E-p"})
    ctx_dup = res_dup["context_text"]
    assert "两专家热区在" not in ctx_dup
    assert "重叠部分约相当于 TruFor 响应区域" not in ctx_dup
    assert ctx_dup.count("TruFor c1 ⊂ PIM c4") == 1


def test_ledger_summary_does_not_redeliver_spatial_arrays():
    tru, pim, rels = _tokens()
    # Attach a minimal region check with prior bbox stats + relation fields
    pim = dict(pim)
    pim["pim_region_check"] = {
        "requested_region": None,
        "prior_candidate_regions": [{
            "candidate_id": "c1", "bbox": [100, 100, 500, 500],
            "source": "prior_trufor_candidate", "region_basis": "bbox",
            "mean_response": 0.88, "peak_response": 0.93,
            "high_response_fraction": 1.0, "high_response_pixels": 100,
            "same_region_support": False,
            "mask_relation_available": True,
            "spatial_relation": "containment", "mask_iou": 0.04,
            "trufor_covered_by_pim": 1.0, "pim_covered_by_trufor": 0.04,
            "actual_mask_response": rels[0]["pim_in_trufor_mask"],
            "bbox_response_stats": rels[0]["bbox_response_stats"],
            "spatial_relations": rels[0].get("spatial_relations", []),
        }],
        "independent_candidates": ["c4"],
        "independent_candidate_details": [{
            "candidate_id": "c4", "mean_response": 0.9,
            "spatial_relation": "containment", "mask_iou": 0.04}],
        "actual_high_response": {"has_high_response": True},
        "candidate_spatial_relations": rels,
    }
    ledger = Ledger.from_session(
        [tru, pim], served=["trufor_expert", "pim_expert"],
        tool_names={"trufor_expert": "trufor", "pim_expert": "pim"})
    summary = ledger.summary()
    assert "candidate_regions.c1.rank_score=" not in summary
    assert "candidate_spatial_relations.c1.c4.mask_iou=" not in summary
    assert "已投递 token 的 spatial_evidence" in summary
    assert "已投递 token 的 candidate_regions" in summary
    assert "pim_region_check.prior_candidate_regions" not in summary
    assert "候选" in summary and "跨专家空间关系" in summary
    assert "raw_metric=" in summary
    assert "Fake" not in summary and "Real" not in summary
    note = correction_note(ledger, [{
        "kind": "fabricated_value",
        "sentence": "PIM 响应 0.999，支持编辑。",
        "why": "数值不存在"}])
    assert len(note) < 2500


def test_single_pim_synthesis_also_has_no_spatial_block():
    _, pim, _ = _tokens()
    pim = dict(pim)
    pim.pop("candidate_spatial_relations", None)
    pim["candidate_spatial_relation_basis"] = None
    pim["pim_region_check"] = {
        "requested_region": {
            "candidate_id": None, "bbox": [10, 10, 500, 550],
            "source": "model_bbox", "region_basis": "bbox",
            "mean_response": 0.7, "peak_response": 0.9,
            "high_response_fraction": 0.8, "high_response_pixels": 100,
            "same_region_support": False,
            "mask_relation_available": False,
            "mask_relation_status": "bbox_region_statistics_only",
        },
        "prior_candidate_regions": [],
        "independent_candidates": ["c4"],
        "independent_candidate_details": [{
            "candidate_id": "c4", "bbox": [10, 10, 500, 550],
            "mean_response": 0.9, "response_band": "区域响应很强",
            "sources": ["pim"]}],
        "actual_high_response": {"has_high_response": True,
                                 "bbox_normalized_1000": [10, 10, 500, 550],
                                 "peak_response": 0.9},
    }
    tmp = __import__("tempfile").mkdtemp()
    image_path = f"{tmp}/x.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(image_path)
    verdict = {"verdict": "Uncertain", "local_manipulation": "Uncertain",
               "certainty": "Low", "report": "仅依据 PIM 的测量。",
               "suspicious_regions": []}
    served = [{"source": "pim_expert", "tool": "pim",
               "capability": "local_manipulation"}]
    res = prepare_independent_synthesis(
        verdict, "<reasoning>只有 PIM 测量。</reasoning>", [pim], image_path,
        served, measured_sources={"pim_expert": "E-p"})
    ctx = res["context_text"]
    assert "跨专家实际响应掩码空间关系" not in ctx
    assert "提到两专家同区响应时写明 TruFor 与 PIM 是否在该区域实际重叠" in ctx
    assert "spatial_relation_count" not in res
    assert "PIM 在其他位置发现独立热点" in ctx
    assert "只有 bbox" not in ctx  # A0/main legacy synthesis text preserved
