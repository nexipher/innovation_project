"""§14.139: structured suspicious_regions / evidence_id citation consistency."""
from __future__ import annotations

import json
import re

import numpy as np
from PIL import Image

from experts.base import BaseExpert, ExpertResult
from state_machine.controller import (
    ForensicStateMachine,
    _same_region_citation_findings,
    _structured_region_citation_findings,
)
from utils.logger import SessionLogger


def _ps(source, eid, bbox, mean=0.8, reliability=None):
    entry = {
        "bbox_normalized_1000": bbox,
        "evidence_id": eid,
        "mean_response": mean,
        "area_fraction": 0.02,
        "high_response_pixels": 100,
    }
    if reliability is not None:
        entry["reliability"] = reliability
    return entry


def _cand(cid, bbox, per_source, overlap=None):
    item = {
        "candidate_id": cid,
        "bbox_normalized_1000": bbox,
        "sources": list(per_source),
        "mean_response": max((v.get("mean_response", 0) for v in per_source.values()),
                             default=0),
        "reliability": next((v.get("reliability") for v in per_source.values()
                             if v.get("reliability") is not None), None),
        "per_source": per_source,
    }
    if overlap is not None:
        item["overlap"] = overlap
    return item


def _token(source, eid, candidates, status="measured"):
    call_id = {"trufor_expert": "trufor", "pim_expert": "pim",
               "probe_dino_expert": "probe"}.get(source, source)
    return {
        "source": source,
        "call_id": call_id,
        "evidence_id": eid,
        "status": status,
        "candidate_regions": candidates,
    }


def _out(text, verdict):
    return "<reasoning>" + text + "</reasoning>\n<verdict>" + json.dumps(
        verdict, ensure_ascii=False) + "</verdict>"


def _separate_tokens():
    """TruFor c1 and PIM c2 are different regions with no merge."""
    trufor = _token("trufor_expert", "E-aa11bb22", [
        _cand("c1", [100, 100, 300, 300],
              {"trufor": _ps("trufor", "E-aa11bb22", [100, 100, 300, 300],
                             0.90, 0.80)})])
    pim = _token("pim_expert", "E-cc33dd44", [
        _cand("c2", [600, 600, 800, 800],
              {"pim": _ps("pim", "E-cc33dd44", [600, 600, 800, 800],
                          0.93)})])
    return trufor, pim


def _merged_tokens(overlap_pixels=3094):
    """TruFor c1 and PIM c1 merged with actual same-region overlap, plus c4."""
    trufor = _token("trufor_expert", "E-aa11bb22", [
        _cand("c1", [946, 854, 1000, 991],
              {"trufor": _ps("trufor", "E-aa11bb22",
                             [946, 854, 1000, 991], 0.8955, 0.6545)})])
    pim = _token("pim_expert", "E-cc33dd44", [
        _cand("c4", [710, 558, 845, 1000],
              {"pim": _ps("pim", "E-cc33dd44",
                          [710, 558, 845, 1000], 0.7665)}),
        _cand("c1", [946, 854, 1000, 991],
              {"trufor": _ps("trufor", "E-aa11bb22",
                             [946, 854, 1000, 991], 0.8955, 0.6545),
               "pim": _ps("pim", "E-cc33dd44",
                          [946, 879, 982, 990], 0.6608)},
              {"high_response_pixels": overlap_pixels, "mask_iou": 0.5089,
               "bbox_normalized_1000": [947, 879, 982, 990]}),
    ])
    return trufor, pim


def test_wrong_cross_region_pim_id_in_region_evidence_is_flagged():
    trufor, pim = _separate_tokens()
    verdict = {
        "local_manipulation": "Tampered",
        "suspicious_regions": [{
            "bbox": [100, 100, 300, 300],
            "reason": "TruFor 和 PIM 的局部编辑检测结果表明该区域可能有局部编辑",
            "evidence": ["E-aa11bb22", "E-cc33dd44"],
        }],
    }
    output = _out(
        "TruFor 的 c1 [100, 100, 300, 300] 与 PIM 的 c2 [600, 600, 800, 800] "
        "是不同区域；局部 Tampered 由 TruFor 支持。", verdict)
    findings = _structured_region_citation_findings(
        output, verdict, None, [trufor, pim])
    assert findings
    codes = {f["code"] for f in findings}
    assert "evidence_candidate_mismatch" in codes
    finding = next(f for f in findings
                   if f["code"] == "evidence_candidate_mismatch")
    assert finding["candidate_id"] == "c1"
    assert finding["wrong_evidence_id"] == "E-cc33dd44"
    assert finding["actual_source"] == "pim"
    assert "c2" in finding["why"] and "600" in finding["why"]
    assert finding["cited_evidence_ids"] == ["E-aa11bb22", "E-cc33dd44"]


def test_legal_independent_regions_and_single_expert_reference_not_flagged():
    trufor, pim = _separate_tokens()
    verdict = {
        "local_manipulation": "Tampered",
        "suspicious_regions": [
            {"bbox": [100, 100, 300, 300], "reason": "TruFor c1 支持该区域",
             "evidence": ["E-aa11bb22"]},
            {"bbox": [600, 600, 800, 800], "reason": "PIM c2 独立发现异常",
             "evidence": ["E-cc33dd44"]},
        ],
    }
    output = _out(
        "TruFor 的 c1 [100, 100, 300, 300] 支持局部 Tampered；PIM 的 c2 "
        "[600, 600, 800, 800] 是不同区域的独立发现，单独列为第二个区域，"
        "不把它们写成同区共同支持。", verdict)
    assert _structured_region_citation_findings(
        output, verdict, None, [trufor, pim]) == []
    # Single expert can support Tampered; a different-region PIM result may be
    # discussed as not reproduced/different without being registered in the
    # region's positive evidence list.
    single = {
        "local_manipulation": "Tampered",
        "suspicious_regions": [{
            "bbox": [100, 100, 300, 300],
            "reason": "TruFor c1 支持该区域；PIM 已测但无同区支持，不影响结论。",
            "evidence": ["E-aa11bb22"],
        }],
    }
    single_out = _out(
        "TruFor 的 c1 支持局部 Tampered；PIM 的 c2 与 TruFor c1 不重叠，"
        "未复现同区异常，不把它当作同区支持。", single)
    assert _structured_region_citation_findings(
        single_out, single, None, [trufor, pim]) == []
    assert _same_region_citation_findings(single_out, trufor["candidate_regions"]) == []


def test_true_dual_expert_same_region_support_passes_and_needs_overlap():
    trufor, pim = _merged_tokens(overlap_pixels=3094)
    verdict = {
        "local_manipulation": "Tampered",
        "suspicious_regions": [{
            "bbox": [946, 854, 1000, 991],
            "reason": "TruFor 和 PIM 的高响应区域重叠，共同支持该区域。",
            "evidence": ["E-aa11bb22", "E-cc33dd44"],
        }],
    }
    output = _out(
        "TruFor c1 与 PIM c1 的响应区域高度重叠（mask IoU 0.509），同区支持；"
        "PIM 独立候选 c4 位于另一区域。", verdict)
    assert _structured_region_citation_findings(
        output, verdict, None, [trufor, pim]) == []
    # Both per_source entries but zero overlap is not same-region support.
    trufor0, pim0 = _merged_tokens(overlap_pixels=0)
    findings = _structured_region_citation_findings(
        output, verdict, None, [trufor0, pim0])
    assert any(f["code"] == "same_region_support_missing" for f in findings)


def test_explicit_text_negation_with_pim_id_registered_as_support_is_flagged():
    trufor, pim = _merged_tokens(overlap_pixels=3094)
    verdict = {
        "local_manipulation": "Tampered",
        "suspicious_regions": [{
            "bbox": [946, 854, 1000, 991],
            "reason": "TruFor 和 PIM 的局部编辑检测结果表明该区域可能存在局部编辑",
            "evidence": ["E-aa11bb22", "E-cc33dd44"],
        }],
    }
    output = _out(
        "TruFor 的 c1 候选区域（[946, 854, 1000, 991]）响应值为 0.896。"
        "PIM 的 c4 候选区域（[710, 558, 845, 1000]）响应值为 0.766，"
        "与 TruFor 的 c1 候选区域在空间上不重叠，但 PIM 在该区域的响应值较高，"
        "表明该区域也可能存在局部编辑。", verdict)
    findings = _structured_region_citation_findings(
        output, verdict, None, [trufor, pim])
    assert len(findings) == 1
    finding = findings[0]
    assert finding["code"] == "text_structured_same_region_conflict"
    assert finding["candidate_id"] == "c1"
    assert finding["wrong_evidence_id"] == "E-cc33dd44"
    assert "不重叠" in finding["text_window"]
    assert "c4" in finding["why"] and "3094" in finding["why"]
    assert "c1" in finding["why"] and "E-aa11bb22" in finding["why"]


def test_single_expert_independent_tampered_support_is_not_flagged():
    trufor = _token("trufor_expert", "E-aa11bb22", [
        _cand("c1", [63, 0, 1000, 823],
              {"trufor": _ps("trufor", "E-aa11bb22", [63, 0, 1000, 823],
                             0.744, 0.414)})])
    pim = _token("pim_expert", "E-cc33dd44",
                 [_cand("c4", [900, 900, 990, 990],
                        {"pim": _ps("pim", "E-cc33dd44",
                                    [900, 900, 990, 990], 0.60)})])
    verdict = {
        "local_manipulation": "Tampered",
        "suspicious_regions": [{
            "bbox": [63, 0, 1000, 823],
            "reason": "TruFor c1 响应 0.744、可靠性 0.414，非强候选；"
                      "结合原图结构支持局部 Tampered。",
            "evidence": ["E-aa11bb22"],
        }],
    }
    output = _out(
        "TruFor c1 非强候选，但原图结构提供额外证据，单专家足以支持局部 Tampered；"
        "PIM 未提供同区支持。", verdict)
    assert _structured_region_citation_findings(
        output, verdict, None, [trufor, pim]) == []


def test_candidate_id_bbox_unknown_failed_and_source_mismatch_codes():
    trufor, pim = _separate_tokens()
    probe = _token("probe_dino_expert", "E-ff001122", [], status="measured")
    failed = _token("pim_expert", "E-fail0011",
                    [_cand("c2", [600, 600, 800, 800],
                           {"pim": _ps("pim", "E-fail0011",
                                       [600, 600, 800, 800], 0.9)})],
                    status="failed")
    chain = [trufor, pim, probe, failed]

    def check(region):
        verdict = {"local_manipulation": "Tampered",
                   "suspicious_regions": [region]}
        return _structured_region_citation_findings(
            _out("局部判断。", verdict), verdict, None, chain)

    # candidate_id says c1 but bbox is c2
    codes = {f["code"] for f in check({
        "candidate_id": "c1", "bbox": [600, 600, 800, 800],
        "reason": "x", "evidence": ["E-aa11bb22"]})}
    assert "bbox_candidate_mismatch" in codes
    # unknown candidate_id
    codes = {f["code"] for f in check({
        "candidate_id": "c99", "bbox": [100, 100, 300, 300],
        "reason": "x", "evidence": ["E-aa11bb22"]})}
    assert "candidate_id_not_found" in codes
    # bbox not matching any delivered candidate
    codes = {f["code"] for f in check({
        "bbox": [400, 400, 450, 450], "reason": "x",
        "evidence": ["E-aa11bb22"]})}
    assert "bbox_candidate_mismatch" in codes
    # unknown evidence id
    codes = {f["code"] for f in check({
        "bbox": [100, 100, 300, 300], "reason": "x",
        "evidence": ["E-deadbeef"]})}
    assert "unknown_evidence_id" in codes
    # failed token cannot support a region
    codes = {f["code"] for f in check({
        "bbox": [600, 600, 800, 800], "reason": "x",
        "evidence": ["E-fail0011"]})}
    assert "unmeasured_evidence_id" in codes
    # whole-image probe token is not a local region support token
    codes = {f["code"] for f in check({
        "bbox": [100, 100, 300, 300], "reason": "x",
        "evidence": ["E-ff001122"]})}
    assert "evidence_source_mismatch" in codes


# ---------------------------------------------------------------------------
# End-to-end evidence_check correction flow
# ---------------------------------------------------------------------------

class _MapExpert(BaseExpert):
    counter_explanation = ""

    def __init__(self, source_name: str, score: float, box):
        self.source_name = source_name
        self.evidence_name = "mock_score"
        self.score = score
        self._box = box
        y0, x0, y1, x1 = box
        anomaly = np.zeros((64, 64), dtype=np.float32)
        anomaly[y0:y1, x0:x1] = score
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


class _DynamicMLLM:
    def __init__(self, builder):
        self._builder = builder
        self.calls = []
        self.protocol_modes = []

    def generate(self, image_path, history, protocol_mode="normal"):
        response = self._builder(len(self.calls), list(history), protocol_mode)
        self.calls.append(list(history))
        self.protocol_modes.append(protocol_mode)
        return response

    def reset(self):
        self.calls = []
        self.protocol_modes = []

    @property
    def name(self):
        return "dynamic-14139"

    @property
    def mode(self):
        return "scripted"


def _history_ids(history):
    ids = {}
    for turn in history:
        if turn.get("from") != "user":
            continue
        text = str(turn.get("value") or "")
        for expert, eid in re.findall(
                r"(trufor|pim)（(E-[0-9a-fA-F]+)）", text):
            ids[expert] = eid
    return ids


CALL_TRUFOR = "<planning>\nSuspected Region: none\n</planning>\n<call_trufor></call_trufor>"
CALL_PIM = "<planning>\nSuspected Region: none\n</planning>\n<call_pim></call_pim>"


def _bad_verdict(ids):
    return (
        "<reasoning>TruFor 的 c1 支持该区域；PIM 的 c2 与 TruFor 的 c1 "
        "不重叠，是不同区域；但仍按 TruFor 和 PIM 一起支持 c1 结案。</reasoning>\n"
        "<verdict>" + json.dumps({
            "verdict": "Fake", "local_manipulation": "Tampered",
            "suspicious_regions": [{
                "bbox": [250, 250, 375, 375],
                "reason": "TruFor 和 PIM 的局部编辑检测结果表明该区域可能存在局部编辑",
                "evidence": [ids["trufor"], ids["pim"]],
            }],
            "certainty": "High",
            "primary_evidence": [ids["trufor"], ids["pim"]],
            "synthesis": "局部编辑候选来自专家响应。",
            "report": "局部 Tampered。",
        }, ensure_ascii=False) + "</verdict>")


def _good_verdict(ids):
    return (
        "<reasoning>TruFor 的 c1 支持该区域；PIM 的 c2 与 TruFor c1 不重叠，"
        "是独立的不同区域，不作为 c1 的同区支持。</reasoning>\n"
        "<verdict>" + json.dumps({
            "verdict": "Fake", "local_manipulation": "Tampered",
            "suspicious_regions": [{
                "bbox": [250, 250, 375, 375],
                "reason": "仅 TruFor c1 支持该区域，单专家可独立支持局部 Tampered",
                "evidence": [ids["trufor"]],
            }],
            "certainty": "High",
            "primary_evidence": [ids["trufor"], ids["pim"]],
            "synthesis": "局部编辑候选由 TruFor 独立支持；PIM 是另一区域。",
            "report": "局部 Tampered。",
        }, ensure_ascii=False) + "</verdict>")


def _run_citation_session(tmp_path, corrected: bool):
    path = tmp_path / "citation.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    responses = []

    def builder(index, history, protocol_mode):
        ids = _history_ids(history)
        if index == 0:
            return CALL_TRUFOR
        if index == 1:
            return CALL_PIM
        if index == 2:
            return _bad_verdict(ids)
        if index == 3:
            return _good_verdict(ids) if corrected else _bad_verdict(ids)
        return _bad_verdict(ids)

    mllm = _DynamicMLLM(builder)
    experts = {
        "trufor_expert": _MapExpert("trufor_expert", 0.90, (16, 16, 24, 24)),
        "pim_expert": _MapExpert("pim_expert", 0.80, (40, 40, 48, 48)),
    }
    fsm = ForensicStateMachine(
        mllm, experts,
        logger=SessionLogger(sft_dir=str(tmp_path / "traces")),
        request_mode="deep", last_check=False, candidate_exclusion=False)
    result = fsm.run(str(path), "Fake")
    return result, mllm


def test_evidence_check_corrects_structured_cross_region_citation(tmp_path):
    result, mllm = _run_citation_session(tmp_path, corrected=True)
    check = result["final_verdict"]["evidence_check"]
    assert check["status"] == "pass_after_correction"
    assert result["final_verdict"]["conclusion"]["source"] == "correction"
    assert check["structured_region_check"]["status"] == "pass_after_correction"
    assert check["structured_region_check"]["after_correction"] == []
    findings = check["structured_region_check"]["findings"]
    assert findings and any(
        f["code"] == "evidence_candidate_mismatch" for f in findings)
    note = check["correction_note"]
    assert "结构化候选/证据引用核对" in note
    assert "c1" in note and "E-" in note
    assert "c2" in note and "625" in note
    assert check["original_closing"] and check["original_verdict"]
    # Original evidence ids are preserved in metadata.
    original_ids = check["original_verdict"]["suspicious_regions"][0]["evidence"]
    assert len(original_ids) == 2
    # The adopted answer is the model's correction, not a controller rewrite.
    adopted = result["final_verdict"]["suspicious_regions"]
    assert adopted[0]["evidence"] == [original_ids[0]]
    assert result["final_verdict"]["verdict"] == "Fake"
    assert result["final_verdict"]["local_manipulation"] == "Tampered"
    assert any("结构化候选/证据引用核对" in str(turn.get("value") or "")
               for turn in result["conversation"] if turn.get("from") == "user")
    assert len(mllm.calls) == 4
    assert mllm.protocol_modes[-1] == "final"


def test_evidence_check_records_failed_correction_without_mutating_verdict(tmp_path):
    result, mllm = _run_citation_session(tmp_path, corrected=False)
    check = result["final_verdict"]["evidence_check"]
    assert check["status"] == "failed"
    assert check["correction_incomplete"] == "evidence_reference_failed"
    assert check["structured_region_check"]["status"] == "failed"
    assert check["structured_region_check"]["after_correction"]
    assert check["after_correction"]
    assert check["original_closing"]
    final = result["final_verdict"]
    # The controller never silently replaces the model's label, bbox or
    # evidence ids when the correction still fails.
    assert final["verdict"] == "Fake"
    assert final["local_manipulation"] == "Tampered"
    region = final["suspicious_regions"][0]
    assert region["bbox"] == [250, 250, 375, 375]
    assert len(region["evidence"]) == 2
    assert len(mllm.calls) == 4
