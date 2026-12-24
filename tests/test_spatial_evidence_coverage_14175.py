"""§14.175 cross-expert spatial relation computation, delivery and audit tests."""
from __future__ import annotations

import json

import numpy as np

from state_machine.candidate_regions import (
    build_candidates, build_candidates_with_spatial,
)
from state_machine.controller import (
    ForensicStateMachine, _pim_region_check, _same_region_citation_findings,
    _structured_region_citation_findings,
)
from state_machine.evidence_tokenizer import EvidenceTokenizer
from state_machine.spatial_relations import (
    SPATIAL_RELATION_THRESHOLDS, classify_spatial_relation,
    compute_spatial_relation, format_spatial_relations_for_model,
    relation_delivery_text,
)
from state_machine.spatial_evidence_audit import audit_spatial_evidence
from state_machine.investigation_audit import _evidence_audit
from state_machine import synthesis_report as S
from utils.evidence_ledger import Ledger
from experts.pim import PIMExpert


def _rect_map(shape, boxes, value=0.9):
    arr = np.zeros(shape, dtype=np.float32)
    for y0, x0, y1, x1 in boxes:
        arr[y0:y1, x0:x1] = value
    return arr


def _synthetic_relations_maps():
    h = w = 200
    # TruFor: three small regions inside one larger PIM face-like region.
    tru = _rect_map((h, w), [(20, 20, 26, 26), (40, 30, 47, 37), (65, 25, 71, 31)], 0.85)
    pim = _rect_map((h, w), [(10, 10, 100, 110)], 0.90)
    conf = np.full((h, w), 0.2, dtype=np.float32)
    for box in [(20, 20, 26, 26), (40, 30, 47, 37), (65, 25, 71, 31)]:
        y0, x0, y1, x1 = box
        conf[y0:y1, x0:x1] = 0.8
    return {
        "trufor_expert": {"map": tru, "conf": conf},
        "pim_expert": {"map": pim, "conf": None},
    }


def test_spatial_relation_classification_all_categories():
    assert classify_spatial_relation(0.25, 0.9, 0.27, intersection_pixels=10)[
        "spatial_relation"] == "overlap"
    c = classify_spatial_relation(0.04, 1.0, 0.04, intersection_pixels=10)
    assert c["spatial_relation"] == "containment" and c["containment"] == "pim_contains_trufor"
    c2 = classify_spatial_relation(0.04, 0.04, 1.0, intersection_pixels=10)
    assert c2["containment"] == "trufor_contains_pim"
    assert classify_spatial_relation(0.05, 0.5, 0.1, intersection_pixels=10)[
        "spatial_relation"] == "partial_overlap"
    assert classify_spatial_relation(0.03, 0.1, 0.1, intersection_pixels=10)[
        "spatial_relation"] == "weak_overlap"
    assert classify_spatial_relation(0.0, 0.0, 0.0, intersection_pixels=0)[
        "spatial_relation"] == "disjoint"
    assert SPATIAL_RELATION_THRESHOLDS == {
        "overlap_mask_iou": 0.20,
        "containment_coverage": 0.80,
        "partial_overlap_coverage": 0.20,
    }


def test_compute_spatial_relation_actual_masks_vs_bbox_stats():
    h = w = 100
    tru_mask = np.zeros((h, w), bool)
    tru_mask[20:30, 20:30] = True
    pim_mask = np.zeros((h, w), bool)
    pim_mask[10:60, 10:60] = True
    tru_map = np.full((h, w), 0.1, dtype=np.float32)
    tru_map[tru_mask] = 0.9
    pim_map = np.full((h, w), 0.1, dtype=np.float32)
    pim_map[pim_mask] = 0.9
    conf = np.full((h, w), 0.8, dtype=np.float32)
    rel = compute_spatial_relation(
        trufor_mask=tru_mask, pim_mask=pim_mask,
        trufor_map=tru_map, trufor_conf=conf, pim_map=pim_map,
        height=h, width=w, trufor_candidate_id="c1", pim_candidate_id="c4",
        trufor_bbox_normalized_1000=[200, 200, 300, 300],
        pim_bbox_normalized_1000=[100, 100, 600, 600],
        trufor_evidence_id="E-t", pim_evidence_id="E-p")
    assert rel["spatial_relation"] == "containment"
    assert rel["containment"] == "pim_contains_trufor"
    assert rel["mask_iou"] == round(100 / 2500, 6)
    assert rel["trufor_covered_by_pim"] == 1.0
    assert rel["pim_covered_by_trufor"] == round(100 / 2500, 6)
    assert rel["trufor_area_pixels"] == 100 and rel["pim_area_pixels"] == 2500
    assert rel["pim_in_trufor_mask"]["mean_response"] == 0.9
    assert rel["pim_in_trufor_mask"]["high_response_fraction"] == 1.0
    assert rel["pim_in_trufor_mask"]["trufor_reliability_mean"] == 0.8
    assert rel["trufor_in_pim_mask"]["reliability_mean"] == 0.8
    assert rel["trufor_bbox_area_fraction"] == 0.01
    assert rel["pim_bbox_area_fraction"] == 0.25
    # bbox stats are separate: the bbox has low background too.
    assert rel["bbox_response_stats"]["pim_in_trufor_bbox"]["mean_response"] == 0.9
    assert rel["bbox_response_stats"]["trufor_in_pim_bbox"]["mean_response"] < 0.9
    assert rel["bbox_response_stats"]["note"].startswith("bbox-region")


def test_many_to_one_containment_keeps_all_relations_and_prior_ids():
    maps = _synthetic_relations_maps()
    labels = {"trufor_expert": "trufor", "pim_expert": "pim"}
    ids = {"trufor_expert": "E-t", "pim_expert": "E-p"}
    step1 = build_candidates_with_spatial(
        {"trufor_expert": maps["trufor_expert"]}, 200, 200,
        source_labels=labels, evidence_ids=ids)
    assert [c["candidate_id"] for c in step1["candidates"]] == ["c1", "c2", "c3"]
    step2 = build_candidates_with_spatial(
        maps, 200, 200, source_labels=labels, evidence_ids=ids,
        previous=step1["candidates"])
    ids_now = [c["candidate_id"] for c in step2["candidates"]]
    assert ids_now == ["c4", "c1", "c2"]  # limit preserved; c3 from history
    rels = step2["spatial_relations"]
    assert len(rels) == 3
    assert {(r["trufor_candidate_id"], r["pim_candidate_id"]) for r in rels} == {
        ("c1", "c4"), ("c2", "c4"), ("c3", "c4")}
    assert all(r["spatial_relation"] == "containment" and
               r["containment"] == "pim_contains_trufor" for r in rels)
    assert all(r["trufor_covered_by_pim"] == 1.0 for r in rels)
    # c1/c2 current pack refs include peer c4; c3 remains available in history
    # relation list and the token-level full list.
    c1 = next(c for c in step2["candidates"] if c["candidate_id"] == "c1")
    c4 = next(c for c in step2["candidates"] if c["candidate_id"] == "c4")
    assert c1["spatial_relations"][0]["peer_candidate_id"] == "c4"
    assert c4["spatial_relations"] and len(c4["spatial_relations"]) == 3
    # Existing legacy build_candidates output is identical to the bundle candidates.
    legacy = build_candidates(
        maps, 200, 200, source_labels=labels, evidence_ids=ids,
        previous=step1["candidates"])
    assert legacy == step2["candidates"]
    note = format_spatial_relations_for_model(
        rels, current_candidate_id="c4", include_bbox=True)
    for token in ("c1", "c2", "c3", "空间包含关系", "100.0%", "merged_by_existing_rule=false"):
        assert token in note
    assert "已合并为同一候选" in note  # in the negated "不能写成..." clause
    assert "不能写成已合并为同一候选" in note


def test_overlap_merge_still_works_and_enriches_overlap():
    h = w = 100
    tru = _rect_map((h, w), [(10, 10, 30, 30)], 0.9)
    pim = _rect_map((h, w), [(15, 15, 35, 35)], 0.8)
    conf = np.full((h, w), 0.9, dtype=np.float32)
    maps = {
        "trufor_expert": {"map": tru, "conf": conf},
        "pim_expert": {"map": pim, "conf": None},
    }
    bundle = build_candidates_with_spatial(
        maps, h, w,
        source_labels={"trufor_expert": "trufor", "pim_expert": "pim"},
        evidence_ids={"trufor_expert": "E-t", "pim_expert": "E-p"})
    assert len(bundle["candidates"]) == 1
    merged = bundle["candidates"][0]
    assert merged["sources"] == ["pim", "trufor"]
    assert merged["merge_iou"] >= 0.20
    assert merged["overlap"]["spatial_relation"] == "overlap"
    assert merged["overlap"]["merged_by_existing_rule"] is True
    assert bundle["spatial_relations"][0]["merged_by_existing_rule"] is True
    assert bundle["spatial_relations"][0]["merged_candidate_id"] == merged["candidate_id"]
    assert 0.4 < bundle["spatial_relations"][0]["pim_in_trufor_mask"]["mean_response"] < 0.5


def test_pim_region_check_distinguishes_bbox_and_actual_mask():
    class _FakePIM:
        def region_summary(self, pixels, normalized, source, shape):
            return {
                "pim_mean": 0.5, "pim_peak": 0.9, "pim_high_fraction": 0.4,
                "high_response_pixels": 40, "has_significant_high_response": True,
                "requested_region_normalized_1000": [0, 0, 100, 100],
                "pim_high_response_bbox_normalized_1000": [0, 0, 100, 100]}

    prior = [{"candidate_id": "c1", "sources": ["trufor"],
              "bbox_normalized_1000": [0, 0, 100, 100],
              "mean_response": 0.9, "reliability": 0.8,
              "per_source": {"trufor": {"mean_response": 0.9, "reliability": 0.8}}}]
    candidates = [{"candidate_id": "c4", "sources": ["pim"],
                   "bbox_normalized_1000": [0, 0, 100, 100],
                   "mean_response": 0.8}]
    rel = {
        "relation_id": "xrel-c1-c4",
        "trufor_candidate_id": "c1", "pim_candidate_id": "c4",
        "trufor_evidence_id": "E-t", "pim_evidence_id": "E-p",
        "spatial_relation": "containment", "relation_type": "containment",
        "containment": "pim_contains_trufor", "mask_basis": "actual_response_mask",
        "mask_iou": 0.04, "trufor_covered_by_pim": 1.0,
        "pim_covered_by_trufor": 0.04, "merged_by_existing_rule": False,
        "merged_candidate_id": None,
        "pim_in_trufor_mask": {"mean_response": 0.88, "peak_response": 0.93,
                               "high_response_fraction": 1.0,
                               "high_response_pixels": 100,
                               "trufor_reliability_mean": 0.78},
        "trufor_in_pim_mask": {"mean_response": 0.2, "peak_response": 0.9,
                               "high_response_fraction": 0.1,
                               "high_response_pixels": 100,
                               "reliability_mean": 0.9},
    }
    check = _pim_region_check(
        _FakePIM(), None, None, prior, candidates, 100, 100,
        spatial_relations=[rel])
    item = check["prior_candidate_regions"][0]
    assert item["region_basis"] == "bbox"
    assert item["mean_response"] == 0.5
    assert item["same_region_support"] is False
    assert item["mask_relation_available"] is True
    assert item["spatial_relation"] == "containment"
    assert item["actual_mask_response"]["mean_response"] == 0.88
    assert item["trufor_covered_by_pim"] == 1.0
    assert "legacy same_region_support=false" in item["same_region_support_basis"]
    # No masks -> no inferred containment.
    no_mask = _pim_region_check(_FakePIM(), None, None, prior, candidates, 100, 100)
    item2 = no_mask["prior_candidate_regions"][0]
    assert item2["mask_relation_available"] is False
    assert item2["spatial_relation"] is None
    assert "bbox_region_statistics_only" in item2["mask_relation_status"]


def _containment_tokens():
    maps = _synthetic_relations_maps()
    labels = {"trufor_expert": "trufor", "pim_expert": "pim"}
    ids = {"trufor_expert": "E-tttttt", "pim_expert": "E-pppppp"}
    step1 = build_candidates_with_spatial(
        {"trufor_expert": maps["trufor_expert"]}, 200, 200,
        source_labels=labels, evidence_ids=ids)
    step2 = build_candidates_with_spatial(
        maps, 200, 200, source_labels=labels, evidence_ids=ids,
        previous=step1["candidates"])
    trufor_token = {
        "source": "trufor_expert", "call_id": "trufor",
        "capability": "local_manipulation", "evidence_id": "E-tttttt",
        "evidence_name": "manipulation_anomaly_score", "status": "measured",
        "support": "Uncertain", "raw_metric": 0.4, "strength": 0.4,
        "threshold": 0.5, "model_delivered": "slim",
        "candidate_regions": step1["candidates"],
    }
    pim_token = {
        "source": "pim_expert", "call_id": "pim",
        "capability": "local_manipulation", "evidence_id": "E-pppppp",
        "evidence_name": "manipulation_probability_map", "status": "measured",
        "support": "Uncertain", "raw_metric": None, "strength": 0.5,
        "threshold": 0.5, "model_delivered": "slim",
        "candidate_regions": step2["candidates"],
        "candidate_spatial_relations": step2["spatial_relations"],
        "candidate_spatial_relation_basis": "actual_response_mask",
        "candidate_spatial_relation_thresholds": SPATIAL_RELATION_THRESHOLDS,
    }
    return trufor_token, pim_token, step2["spatial_relations"]


def test_evidence_tokenizer_ledger_and_citation_accept_containment():
    tru, pim, rels = _containment_tokens()
    # Attach a minimal pim_region_check like the controller does.
    pim["pim_region_check"] = {
        "schema": "pim_region_check/1", "requested_region": None,
        "prior_candidate_regions": [{
            "candidate_id": "c1", "bbox": [100, 100, 500, 500],
            "source": "prior_trufor_candidate", "region_basis": "bbox",
            "mean_response": 0.88, "peak_response": 0.93,
            "high_response_fraction": 1.0, "high_response_pixels": 100,
            "same_region_support": False,
            "same_region_support_basis": (
                "legacy same_region_support=false (not merged into one candidate); "
                "actual-mask spatial_relation=containment"),
            "mask_relation_available": True, "spatial_relation": "containment",
            "containment": "pim_contains_trufor", "mask_iou": 0.04,
            "trufor_covered_by_pim": 1.0, "pim_covered_by_trufor": 0.04,
            "merged_by_existing_rule": False,
            "actual_mask_response": rels[0]["pim_in_trufor_mask"],
            "actual_mask_response_key": "pim_in_trufor_mask",
        }],
        "independent_candidates": [],
        "independent_candidate_details": [],
        "actual_high_response": {"has_high_response": True,
                                 "bbox_normalized_1000": [50, 50, 500, 550],
                                 "peak_response": 0.9,
                                 "high_response_pixels_global": 8100},
    }
    visible = EvidenceTokenizer.model_visible(pim, request_mode="deep")
    assert "candidate_spatial_relations" not in visible
    assert len(visible["spatial_evidence"]["relations"]) == 3
    assert "containment/pim_contains_trufor" in visible["spatial_evidence"]["relations"][0]
    assert "100.0%" in visible["spatial_evidence"]["relations"][0]
    assert visible["candidate_regions"]
    assert all("spatial_relations" not in c for c in visible["candidate_regions"])
    assert "legend" in visible["spatial_evidence"]
    ledger = Ledger.from_session(
        [tru, pim], served=["trufor_expert", "pim_expert"],
        tool_names={"trufor_expert": "trufor", "pim_expert": "pim"})
    for sentence in (
        "PIM 覆盖了 TruFor 候选 c1 实际响应区域的 100.0%，mask_iou 0.040，"
        "PIM 在该区域平均响应 0.900。",
        "TruFor 候选 c1 与 PIM 候选 c4 存在空间包含关系，不是已合并为同一候选。",
    ):
        findings = ledger.findings(sentence)
        assert not [f for f in findings if f.get("kind") in (
            "fabricated_value", "misattributed_field", "misattributed_value")], (sentence, findings)
    # Truthful containment dual-expert citation is accepted (text and structured).
    cand = next(c for c in pim["candidate_regions"] if c["candidate_id"] == "c1")
    text = ("TruFor 候选 c1 与 PIM 候选 c4 存在实际响应掩码空间包含关系，"
            "PIM 覆盖了 c1 实际响应区域的 100%，两者在 c1 区域重叠响应并共同支持"
            "局部编辑（E-tttttt、E-pppppp），并非合并为同一候选。")
    assert _same_region_citation_findings(text, pim["candidate_regions"]) == []
    verdict = {
        "verdict": "Fake", "local_manipulation": "Tampered",
        "suspicious_regions": [{
            "bbox": cand["bbox_normalized_1000"], "candidate_id": "c1",
            "evidence": ["E-tttttt", "E-pppppp"],
            "reason": "TruFor 与 PIM 存在空间包含关系，PIM 覆盖 c1 实际区域并支持该区域存在局部编辑"}],
    }
    assert _structured_region_citation_findings(text, verdict, None, [tru, pim]) == []
    # A false claim on a disjoint relation is still rejected.
    disjoint = dict(rels[0])
    disjoint.update({
        "spatial_relation": "disjoint", "relation_type": "disjoint",
        "containment": None, "mask_iou": 0.0, "trufor_covered_by_pim": 0.0,
        "pim_covered_by_trufor": 0.0,
    })
    pim_dis = dict(pim)
    pim_dis["candidate_spatial_relations"] = [disjoint]
    pim_dis["candidate_regions"] = [dict(c) for c in pim["candidate_regions"]]
    for c in pim_dis["candidate_regions"]:
        if c["candidate_id"] == "c1":
            c["spatial_relations"] = [{
                "relation_id": disjoint["relation_id"],
                "spatial_relation": "disjoint", "relation_type": "disjoint",
                "containment": None, "mask_iou": 0.0,
                "trufor_covered_by_pim": 0.0, "pim_covered_by_trufor": 0.0,
                "peer_candidate_id": "c4", "peer_expert": "pim",
                "peer_evidence_id": "E-pppppp",
            }]
    findings = _structured_region_citation_findings(
        text, verdict, None, [tru, pim_dis])
    assert any(f["code"] in ("evidence_candidate_mismatch",
                             "same_region_support_missing") for f in findings)
    false_claim = ("TruFor 候选 c1 与 PIM 候选 c4 在同区重叠并共同支持局部编辑"
                   "（E-tttttt、E-pppppp）。")
    findings_text = _same_region_citation_findings(
        false_claim, pim_dis["candidate_regions"])
    assert findings_text
    # The original truthful containment wording is not rejected either.
    assert _same_region_citation_findings(text, pim["candidate_regions"]) == []


def test_deep_note_reports_containment_without_false_no_reproduction():
    tru, pim, rels = _containment_tokens()
    fsm = object.__new__(ForensicStateMachine)
    fsm._call_by_source = {"trufor_expert": "trufor", "pim_expert": "pim"}
    fsm._capabilities = {}
    # Avoid needing the full registry in this unit test.
    fsm._tool_id = lambda source: fsm._call_by_source.get(source, source)
    fsm._capability_key = lambda source: "local_manipulation"
    note = ForensicStateMachine._deep_local_evidence_note(
        fsm, [tru, pim], "pim_expert")
    text = note["note"]
    assert "空间包含关系" in text
    assert "c1" in text and "c2" in text and "c3" in text
    assert "spatial_evidence" in text
    assert "不能写成已合并为同一候选" in text
    assert "当前候选没有记录到与该候选的同区 mask 交叠" not in text
    visible = EvidenceTokenizer.model_visible(pim, request_mode="deep")
    compact_text = json.dumps(visible["spatial_evidence"], ensure_ascii=False)
    assert "pim_contains_trufor" in compact_text
    assert "两候选未合并" in compact_text
    assert "100.0%" in compact_text


def test_spatial_and_investigation_audit_include_actual_mask_relations():
    tru, pim, rels = _containment_tokens()
    audit = audit_spatial_evidence(
        {"verdict": "Real", "local_manipulation": "Not tampered",
         "suspicious_regions": []},
        "未发现异常", [tru, pim], [])
    assert audit["summary"]["actual_mask_spatial_relation_n"] == 3
    assert audit["summary"]["actual_mask_spatial_relation_counts"]["containment"] == 3
    assert any(r["kind"] == "trufor_vs_pim_actual_mask_relation"
               for r in audit["spatial_relations"])
    assert audit["candidates"][0]["spatial_relations"]
    evidence = _evidence_audit([tru, pim],
                               {"verdict": "Real", "local_manipulation": "Not tampered"})
    assert evidence["spatial_relation_present"] is True
    assert evidence["spatial_relation_counts"]["containment"] == 3
    assert evidence["candidates"][0]["spatial_relations"]


def test_synthesis_naturalizes_spatial_relation_and_removes_false_denial():
    tru, pim, rels = _containment_tokens()
    sentence = S._relation_natural_sentence(rels[0], {"c1": "中部", "c4": "中上部"})
    assert "空间包含" in sentence and "100.0%" in sentence
    assert "未合并为同一局部区域" in sentence
    assert "空间包含" in S._relation_natural_sentence(rels[0], {})
    check = {
        "requested_region": None,
        "prior_candidate_regions": [{
            "candidate_id": "c1", "bbox": [100, 100, 500, 500],
            "mean_response": 0.88, "peak_response": 0.93,
            "high_response_fraction": 1.0, "same_region_support": False,
            "mask_relation_available": True,
            "spatial_relation": "containment", "containment": "pim_contains_trufor",
            "mask_iou": 0.04, "trufor_covered_by_pim": 1.0,
            "pim_covered_by_trufor": 0.04, "merged_by_existing_rule": False,
            "actual_mask_response": rels[0]["pim_in_trufor_mask"],
            "actual_mask_response_key": "pim_in_trufor_mask",
        }],
        "independent_candidates": [], "independent_candidate_details": [],
    }
    lines = S._format_pim_check_natural(
        check, {"c1": "中部"}, {}, spatial_relations_present=True)
    joined = "\n".join(lines)
    assert "bbox 响应统计" in joined
    assert "legacy same_region_support=false" in joined
    assert "没有形成可确认的同区响应" not in joined
    assert "后文空间关系汇总" in joined


def test_reverse_order_pim_first_then_trufor_produces_valid_relation_and_note():
    maps = _synthetic_relations_maps()
    labels = {"trufor_expert": "trufor", "pim_expert": "pim"}
    ids = {"trufor_expert": "E-tttttt", "pim_expert": "E-pppppp"}
    p1 = build_candidates_with_spatial(
        {"pim_expert": maps["pim_expert"]}, 200, 200,
        source_labels=labels, evidence_ids=ids)
    step2 = build_candidates_with_spatial(
        maps, 200, 200, source_labels=labels, evidence_ids=ids,
        previous=p1["candidates"])
    assert step2["candidates"][0]["candidate_id"] == "c1"  # PIM ID stays stable
    assert "pim" in step2["candidates"][0]["sources"]
    rels = step2["spatial_relations"]
    assert rels and all(r["spatial_relation"] == "containment" for r in rels)
    pim_token = {
        "source": "pim_expert", "call_id": "pim",
        "capability": "local_manipulation", "evidence_id": "E-pppppp",
        "evidence_name": "manipulation_probability_map", "status": "measured",
        "support": "Uncertain", "raw_metric": None, "strength": 0.5,
        "model_delivered": "slim",
        "candidate_regions": p1["candidates"],
    }
    tru_token = {
        "source": "trufor_expert", "call_id": "trufor",
        "capability": "local_manipulation", "evidence_id": "E-tttttt",
        "evidence_name": "manipulation_anomaly_score", "status": "measured",
        "support": "Uncertain", "raw_metric": 0.4, "strength": 0.4,
        "threshold": 0.5, "model_delivered": "slim",
        "candidate_regions": step2["candidates"],
        "candidate_spatial_relations": rels,
    }
    fsm = object.__new__(ForensicStateMachine)
    fsm._call_by_source = {"trufor_expert": "trufor", "pim_expert": "pim"}
    fsm._capabilities = {}
    fsm._tool_id = lambda source: fsm._call_by_source.get(source, source)
    fsm._capability_key = lambda source: "local_manipulation"
    note = ForensicStateMachine._deep_local_evidence_note(
        fsm, [pim_token, tru_token], "trufor_expert")
    assert note is not None
    assert "空间包含关系" in note["note"]
    assert "PIM" in note["note"] and "覆盖" in note["note"]


def test_independent_candidate_legacy_list_carries_actual_containment_semantics():
    maps = _synthetic_relations_maps()
    labels = {"trufor_expert": "trufor", "pim_expert": "pim"}
    ids = {"trufor_expert": "E-tttttt", "pim_expert": "E-pppppp"}
    step1 = build_candidates_with_spatial(
        {"trufor_expert": maps["trufor_expert"]}, 200, 200,
        source_labels=labels, evidence_ids=ids)
    step2 = build_candidates_with_spatial(
        maps, 200, 200, source_labels=labels, evidence_ids=ids,
        previous=step1["candidates"])
    expert = PIMExpert(device="cpu")
    expert._last_map = maps["pim_expert"]["map"]
    check = _pim_region_check(
        expert, None, None, step1["candidates"], step2["candidates"],
        200, 200, spatial_relations=step2["spatial_relations"])
    assert "c4" in check["independent_candidates"]
    detail = next(d for d in check["independent_candidate_details"]
                  if d["candidate_id"] == "c4")
    assert detail["spatial_relation"] == "containment"
    assert detail["containment"] == "pim_contains_trufor"
    assert detail["merged_by_existing_rule"] is False
    assert detail["mask_iou"] < 0.20
    assert len(detail["spatial_relations"]) == 3
    assert check["prior_candidate_regions"]
    assert all(p["spatial_relation"] == "containment"
               and p["mask_relation_available"] is True
               for p in check["prior_candidate_regions"])
    tru, pim_token, rels = _containment_tokens()
    pim_token["pim_region_check"] = check
    fsm = object.__new__(ForensicStateMachine)
    fsm._call_by_source = {"trufor_expert": "trufor", "pim_expert": "pim"}
    fsm._capabilities = {}
    fsm._tool_id = lambda source: fsm._call_by_source.get(source, source)
    fsm._capability_key = lambda source: "local_manipulation"
    note = ForensicStateMachine._deep_local_evidence_note(
        fsm, [tru, pim_token], "pim_expert")["note"]
    # §14.197: full legacy list/relation facts stay in the token's
    # pim_region_check + spatial_evidence; the short note points there.
    assert "pim_region_check" in note and "spatial_evidence" in note
    assert "legacy independent_candidates 列表口径" not in note
    assert "PIM 在其他位置发现的独立候选：c4" not in note
    visible = EvidenceTokenizer.model_visible(pim_token, request_mode="deep")
    assert any("containment/pim_contains_trufor" in item
               for item in visible["spatial_evidence"]["relations"])
    lines = S._format_pim_check_natural(
        check, {"c1": "中上部", "c4": "中部"}, {},
        spatial_relations_present=True)
    joined = "\n".join(lines)
    assert "在其他位置发现独立热点" not in joined
    assert "实际掩码关系见后文空间关系汇总" in joined


def test_single_first_local_note_keeps_original_pre_fix_tail():
    tru, pim, rels = _containment_tokens()
    fsm = object.__new__(ForensicStateMachine)
    fsm._call_by_source = {"trufor_expert": "trufor", "pim_expert": "pim"}
    fsm._capabilities = {}
    fsm._tool_id = lambda source: fsm._call_by_source.get(source, source)
    fsm._capability_key = lambda source: "local_manipulation"
    note = ForensicStateMachine._deep_local_evidence_note(
        fsm, [tru], "trufor_expert")["note"]
    assert ("PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，"
            "不能据此直接否定 TruFor 的独立证据。") in note
    assert "未形成合并同区支持" not in note
    assert "必须按 spatial_relation 事实描述" not in note
