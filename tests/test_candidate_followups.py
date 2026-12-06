"""Stable candidate IDs and the Not-tampered candidate exclusion review."""

from __future__ import annotations

from PIL import Image

from main import build_pipeline
from state_machine.candidate_regions import assign_stable_ids
from state_machine.controller import (
    _candidate_assessment_audit,
    _candidate_exclusion_gap,
    _candidate_followup_hint,
    _candidate_policy_gap,
    _normalize_measured_tool_status,
    _same_region_citation_findings,
    _same_region_correction,
)
from state_machine.evidence_tokenizer import EvidenceTokenizer
from tests.test_controller import ScriptedMLLM
from utils.logger import SessionLogger

CALL_PROBE = ("<planning>\nSuspected Region: none\n</planning>\n"
              "<call_probe></call_probe>")
CALL_TRUFOR = ("<planning>\nSuspected Region: none\n</planning>\n"
               "<call_trufor></call_trufor>")

NOT_TAMPERED = (
    '<reasoning>局部没有编辑。</reasoning>\n<verdict>'
    '{"verdict": "Real", "whole_image_generation": "Real", '
    '"local_manipulation": "Not tampered", "suspicious_regions": [], '
    '"certainty": "High", "primary_evidence": [], '
    '"synthesis": "整图真实，局部无编辑。", "report": "局部无编辑。"}'
    '</verdict>')

NOT_TAMPERED_WITH_EXPLANATION = (
    '<reasoning>c1 的热区对应自然边缘和压缩纹理，已逐项排除。</reasoning>\n'
    '<verdict>'
    '{"verdict": "Real", "whole_image_generation": "Real", '
    '"local_manipulation": "Not tampered", "suspicious_regions": [], '
    '"certainty": "High", "primary_evidence": [], '
    '"synthesis": "c1 对应自然边缘和压缩纹理，未发现编辑。", '
    '"report": "c1 的同区响应已有自然边缘解释。"}'
    '</verdict>')

MERGED_WITH_PIM_GAP = (
    '<reasoning>整图来源未定；PIM 尚未调用，能补足局部疑点。</reasoning>\n'
    '<verdict>'
    '{"verdict": "Uncertain", "whole_image_generation": "Uncertain", '
    '"local_manipulation": "Not tampered", "suspicious_regions": [], '
    '"certainty": null, "primary_evidence": [], '
    '"synthesis": "整图来源未定；局部暂判 Not tampered，但 PIM 尚未调用，可补足疑点。", '
    '"report": "整图来源未定，PIM 可复核局部疑点。"}'
    '</verdict>')


def _run(tmp_path, responses, last_check=True, candidate_exclusion=True):
    path = tmp_path / "followup.png"
    Image.new("RGB", (128, 128), (20, 40, 60)).save(path)
    fsm = build_pipeline("mock", tools=("probe", "trufor", "pim"),
                         request_mode="deep", last_check=last_check,
                         candidate_exclusion=candidate_exclusion)
    fsm._mllm = ScriptedMLLM(responses)
    fsm._logger = SessionLogger(sft_dir=str(tmp_path / "traces"))
    return fsm.run(str(path), "Real")


def _user_notes(result):
    return [turn["value"] for turn in result["conversation"]
            if turn["from"] == "user" and "LAST CHECK" in turn["value"]]


def test_stable_ids_keep_previous_region_and_mint_new_full_frame_id():
    previous = [
        {"candidate_id": "c1", "bbox_normalized_1000": [711, 277, 917, 964]},
        {"candidate_id": "c2", "bbox_normalized_1000": [722, 231, 731, 273]},
    ]
    new = [
        {"bbox_normalized_1000": [0, 0, 1000, 1000]},
        {"bbox_normalized_1000": [711, 277, 917, 964]},
        {"bbox_normalized_1000": [722, 231, 731, 273]},
    ]
    assigned = assign_stable_ids(new, previous)
    assert assigned[0]["candidate_id"] == "c3"   # full-frame is new
    assert assigned[1]["candidate_id"] == "c1"   # same PIM region
    assert assigned[2]["candidate_id"] == "c2"   # same tiny PIM region
    assert len({item["candidate_id"] for item in assigned}) == 3


def test_local_36_percent_bbox_does_not_match_a_later_full_frame_region():
    previous = [{
        "candidate_id": "c1",
        "bbox_normalized_1000": [200, 200, 800, 800],
        "area_fraction": 0.36,
    }]
    new = [{"bbox_normalized_1000": [0, 0, 1000, 1000]}]
    assigned = assign_stable_ids(new, previous)
    assert assigned[0]["candidate_id"] != "c1"
    assert assigned[0]["candidate_id"] == "c2"


def test_candidate_exclusion_gap_requires_same_region_explanation():
    candidates = [{
        "candidate_id": "c1",
        "bbox_normalized_1000": [100, 100, 300, 300],
        "sources": ["trufor"],
        "reliability": 0.91,
    }, {
        "candidate_id": "c2",
        "bbox_normalized_1000": [0, 0, 1000, 1000],
        "sources": ["trufor"],
        "reliability": 0.70,
    }]
    missing = _candidate_exclusion_gap("局部没有编辑。", candidates)
    assert missing and missing["candidate_ids"] == ["c1"]
    only_id = _candidate_exclusion_gap("已查看 c1，局部无编辑。", candidates)
    assert only_id and only_id["candidate_ids"] == ["c1"]
    coincidental = _candidate_exclusion_gap(
        "分数 0.100、0.100、0.300、0.300，局部无编辑。", candidates)
    assert coincidental and coincidental["candidate_ids"] == ["c1"]
    separate_sentences = _candidate_exclusion_gap(
        "已查看 c1。水印和自然边缘已排除。", candidates)
    assert separate_sentences and separate_sentences["candidate_ids"] == ["c1"]
    explained = _candidate_exclusion_gap(
        "c1 的热区 [100,100,300,300] 是自然边缘和压缩纹理，已排除。",
        candidates)
    assert explained is None
    bbox_explained = _candidate_exclusion_gap(
        "区域 [100,100,300,300] 的水印和自然边缘已排除。", candidates)
    assert bbox_explained is None


def test_policy_gap_rejects_generic_background():
    strong = {
        "candidate_id": "c1",
        "bbox_normalized_1000": [100, 100, 300, 300],
        "sources": ["pim", "trufor"],
        "per_source": {
            "trufor": {"mean_response": 0.91, "reliability": 0.84},
            "pim": {"mean_response": 0.95, "reliability": None},
        },
        "overlap": {"high_response_pixels": 900, "mask_iou": 0.81},
    }
    not_tampered = {"local_manipulation": "Not tampered"}
    generic = _candidate_policy_gap(
        "c1 的热区是自然背景（树木、草地），已排除。", [strong], not_tampered)
    assert generic and generic["candidate_ids"] == ["c1"]
    assert generic["reasons"][0]["reason"] == "strong_same_region_evidence"
    watermark = _candidate_policy_gap(
        "c1 位于右下角 Imagen 水印，水印文字和边界清楚。", [strong],
        not_tampered)
    assert watermark is None
    negated = _candidate_policy_gap(
        "c1 区域没有水印，是自然背景。", [strong], not_tampered)
    assert negated and negated["candidate_ids"] == ["c1"]
    assert _candidate_policy_gap(
        "c1 的热区是自然背景，已排除。", [strong],
        {"local_manipulation": "Uncertain"}) is None


def test_policy_gap_flags_low_same_region_reliability():
    weak = {
        "candidate_id": "c1",
        "bbox_normalized_1000": [100, 100, 300, 300],
        "sources": ["trufor"],
        "per_source": {
            "trufor": {"mean_response": 0.68, "reliability": 0.42},
        },
        "overlap": None,
    }
    gap = _candidate_policy_gap(
        "c1 的手绘纹理看起来自然，已排除。", [weak],
        {"local_manipulation": "Not tampered"})
    assert gap and gap["candidate_ids"] == ["c1"]
    assert gap["reasons"][0]["reason"] == "low_reliability"


def test_missing_explanation_triggers_once(tmp_path):
    result = _run(tmp_path, [CALL_TRUFOR, NOT_TAMPERED, NOT_TAMPERED])
    notes = [note for note in _user_notes(result) if "候选复核" in note]
    assert len(notes) == 1
    assert "c1" in notes[0]
    check = next(row for row in result["final_verdict"]["last_check_checks"]
                 if row["kind"] == "candidate_exclusion")
    assert check["candidate_ids"] == ["c1"]
    assert check["after_check"] == "concluded_without_new_measurement"
    assert result["expert_call_count"] == 1


def test_sufficient_explanation_does_not_trigger(tmp_path):
    result = _run(tmp_path, [CALL_TRUFOR, NOT_TAMPERED_WITH_EXPLANATION])
    assert not any("候选复核" in note for note in _user_notes(result))
    assert not any(row["kind"] == "candidate_exclusion"
                   for row in result["final_verdict"].get(
                       "last_check_checks", []))


def test_candidate_exclusion_off_skips_the_review(tmp_path):
    result = _run(tmp_path, [CALL_TRUFOR, NOT_TAMPERED],
                  candidate_exclusion=False)
    assert not any("候选复核" in note for note in _user_notes(result))
    assert not any(row["kind"] == "candidate_exclusion"
                   for row in result["final_verdict"].get(
                       "last_check_checks", []))


def test_candidate_check_joins_consolidated_last_check_feedback(tmp_path):
    result = _run(tmp_path, [CALL_TRUFOR, MERGED_WITH_PIM_GAP,
                             MERGED_WITH_PIM_GAP])
    notes = [note for note in _user_notes(result) if "同一份结案的复核意见" in note]
    assert len(notes) == 1
    assert "深判结案补测复核" in notes[0]
    assert "候选复核" in notes[0]
    kinds = [row["kind"] for row in result["final_verdict"]["last_check_checks"]]
    assert "closing_gap" in kinds
    assert "candidate_exclusion" in kinds
    assert all(row["after_check"] == "concluded_without_new_measurement"
               for row in result["final_verdict"]["last_check_checks"])


def test_candidate_followup_hint_only_covers_new_or_updated_local_candidates():
    old = {
        "candidate_id": "c1",
        "bbox_normalized_1000": [100, 100, 300, 300],
        "sources": ["trufor"],
        "mean_response": 0.8,
        "area_fraction": 0.04,
        "reliability": 0.9,
    }
    same = dict(old)
    new = {
        "candidate_id": "c2",
        "bbox_normalized_1000": [500, 500, 700, 700],
        "sources": ["pim"],
        "mean_response": 0.7,
        "area_fraction": 0.02,
        "reliability": None,
    }
    full = {
        "candidate_id": "c3",
        "bbox_normalized_1000": [0, 0, 1000, 1000],
        "area_fraction": 1.0,
    }
    checks = [{"kind": "coverage_review"}]
    assert _candidate_followup_hint([same], [old], checks) is None
    hint = _candidate_followup_hint([same, new, full], [old], checks)
    assert hint["candidate_ids"] == ["c2"]
    assert hint["last_check_kinds"] == ["coverage_review"]
    updated = dict(old, reliability=0.7)
    updated_hint = _candidate_followup_hint([updated], [old], checks)
    assert updated_hint["candidate_ids"] == ["c1"]
    assert _candidate_followup_hint([new], [old], []) is None


def _run_review_then_candidate(tmp_path, candidate_exclusion=True):
    path = tmp_path / "review_then_candidate.png"
    Image.new("RGB", (128, 128), (20, 40, 60)).save(path)
    fsm = build_pipeline("mock", tools=("probe", "trufor", "pim"),
                         request_mode="deep", last_check=True,
                         candidate_exclusion=candidate_exclusion)
    fsm._mllm = ScriptedMLLM([
        CALL_PROBE,
        NOT_TAMPERED,
        CALL_TRUFOR,
        NOT_TAMPERED,
    ])
    fsm._logger = SessionLogger(sft_dir=str(tmp_path / "traces"))
    return fsm.run(str(path), "Real")


def test_review_then_candidate_merges_hint_and_rechecks_new_verdict(tmp_path):
    result = _run_review_then_candidate(tmp_path)
    by_source = {row["source"]: row for row in result["evidence_chain"]}
    trufor = by_source["trufor_expert"]
    hint = trufor.get("candidate_followup_hint")
    assert hint, trufor
    assert hint["candidate_ids"] == ["c1"]
    visible = EvidenceTokenizer.model_visible(trufor)
    assert visible["candidate_followup_hint"]["candidate_ids"] == ["c1"]
    # Deep mode merges the review-return candidate note into the one deep
    # local-evidence note; no second "复核后候选核对提示" message.
    assert not any(
        turn.get("from") == "user" and "复核后候选核对提示" in turn["value"]
        for turn in result["conversation"])
    notes = [turn["value"] for turn in result["conversation"]
             if turn.get("from") == "user"
             and "深判局部证据提示" in turn["value"]]
    assert len(notes) == 1
    assert "本次为复核后返回，主要候选同上" in notes[0]
    assert "复核后新增/更新候选" not in notes[0]
    assert "c1" in notes[0]
    checks = result["final_verdict"]["last_check_checks"]
    kinds = [row["kind"] for row in checks]
    # The new LAST CHECK runs again on the later verdict; the candidate hint
    # itself is still merged into the single deep local-evidence note.
    assert "coverage_review" in kinds
    assert "candidate_exclusion" in kinds
    assert result["final_verdict"]["candidate_followup_hints"][0][
        "candidate_ids"] == ["c1"]


def test_review_then_candidate_hint_respects_the_switch(tmp_path):
    result = _run_review_then_candidate(tmp_path, candidate_exclusion=False)
    trufor = next(row for row in result["evidence_chain"]
                  if row["source"] == "trufor_expert")
    assert "candidate_followup_hint" not in trufor
    assert "candidate_followup_hints" not in result["final_verdict"]


def test_measured_tool_status_contradiction_is_normalized():
    text = "PIM 未调用，所以局部为 Not tampered；未使用 trufor。"
    corrected, changes = _normalize_measured_tool_status(
        text, ["probe", "trufor", "pim"])
    assert changes == 2
    assert "PIM 已测量" in corrected
    assert "trufor 已测量" in corrected.lower()
    assert "未调用" not in corrected


def test_measured_pim_with_de_is_corrected():
    text = "未调用的 pim 工具已提供补充证据。"
    corrected, changes = _normalize_measured_tool_status(
        text, ["probe", "trufor", "pim"])
    assert changes == 1
    assert "PIM 已测量" in corrected
    assert "未调用" not in corrected


def test_unmeasured_pim_keeps_uncalled_wording():
    text = "未调用的 pim 工具可作为补充证据。"
    corrected, changes = _normalize_measured_tool_status(
        text, ["probe", "trufor"])
    assert changes == 0
    assert corrected == text
    assert "未调用" in corrected


def _region_candidate(cid, bbox, sources, per_source, overlap=None):
    return {
        "candidate_id": cid,
        "bbox_normalized_1000": bbox,
        "sources": sources,
        "per_source": per_source,
        "overlap": overlap,
    }


def test_same_region_claim_rejects_pim_hotspot_borrowed_from_another_candidate():
    c1 = _region_candidate(
        "c1", [145, 861, 523, 1000], ["trufor"],
        {"trufor": {"bbox_normalized_1000": [145, 861, 523, 1000],
                    "evidence_id": "E-aaaaaa",
                    "mean_response": 0.73, "reliability": 0.57}})
    c3 = _region_candidate(
        "c3", [51, 874, 148, 928], ["pim"],
        {"pim": {"bbox_normalized_1000": [51, 874, 148, 928],
                 "evidence_id": "E-bbbbbb",
                 "mean_response": 0.53, "reliability": None}})
    text = ("TruFor 和 PIM 在区域 [145,861,523,1000] 均检测到高异常响应，"
            "PIM 的响应与 TruFor 重叠，且无反证，足以支持局部 Tampered"
            "（E-aaaaaa、E-bbbbbb）。")
    findings = _same_region_citation_findings(text, [c1, c3])
    assert len(findings) == 1
    assert findings[0]["candidate_id"] == "c1"
    assert "PIM 的实际热区" in findings[0]["why"]
    assert "当前候选证据未确认" in findings[0]["why"]
    assert "足够的热区重叠" in findings[0]["why"]
    assert "无实际交集" not in findings[0]["why"]
    assert "不要再调用专家" in _same_region_correction(findings)


def test_same_region_claim_accepts_real_actual_overlap():
    c1 = _region_candidate(
        "c1", [100, 100, 300, 300], ["pim", "trufor"],
        {"trufor": {"bbox_normalized_1000": [100, 100, 300, 300],
                    "evidence_id": "E-aaaaaa",
                    "mean_response": 0.9, "reliability": 0.8},
         "pim": {"bbox_normalized_1000": [110, 110, 290, 290],
                 "evidence_id": "E-bbbbbb",
                 "mean_response": 0.8, "reliability": None}},
        {"high_response_pixels": 120, "mask_iou": 0.5})
    text = ("TruFor 和 PIM 在同一区域 [100,100,300,300] 均检测到高异常响应，"
            "响应重叠，支持局部 Tampered（E-aaaaaa、E-bbbbbb）。")
    assert _same_region_citation_findings(text, [c1]) == []


def test_same_region_claim_rejects_both_called_but_no_actual_overlap():
    c1 = _region_candidate(
        "c1", [100, 100, 300, 300], ["pim", "trufor"],
        {"trufor": {"bbox_normalized_1000": [100, 100, 300, 300],
                    "evidence_id": "E-aaaaaa",
                    "mean_response": 0.9, "reliability": 0.8},
         "pim": {"bbox_normalized_1000": [50, 50, 150, 150],
                 "evidence_id": "E-bbbbbb",
                 "mean_response": 0.8, "reliability": None}},
        None)
    text = ("TruFor 和 PIM 在同一区域 [100,100,300,300] 均检测到高异常响应，"
            "支持局部 Tampered（E-aaaaaa、E-bbbbbb）。")
    findings = _same_region_citation_findings(text, [c1])
    assert len(findings) == 1
    assert findings[0]["candidate_id"] == "c1"
    assert "当前候选证据未确认" in findings[0]["why"]
    assert "足够的热区重叠" in findings[0]["why"]
    assert "实际 mask 交集为空" in findings[0]["why"]


def test_negated_same_region_correction_is_not_flagged():
    c1 = _region_candidate(
        "c1", [145, 861, 523, 1000], ["trufor"],
        {"trufor": {"bbox_normalized_1000": [145, 861, 523, 1000],
                    "evidence_id": "E-aaaaaa",
                    "mean_response": 0.73, "reliability": 0.57}})
    c3 = _region_candidate(
        "c3", [51, 874, 148, 928], ["pim"],
        {"pim": {"bbox_normalized_1000": [51, 874, 148, 928],
                 "evidence_id": "E-bbbbbb",
                 "mean_response": 0.53, "reliability": None}})
    text = ("不能将 TruFor 和 PIM 的证据引用为同一区域的一致支持。"
            "TruFor 的 c1 区域响应高，但 PIM 的 c3 区域与 c1 无实际交集；"
            "PIM 的 c3 响应虽支持局部编辑，但无 TruFor 重叠响应，"
            "因此局部编辑判断为 Uncertain（E-aaaaaa、E-bbbbbb）。")
    assert _same_region_citation_findings(text, [c1, c3]) == []


def test_single_expert_support_is_not_a_same_region_claim():
    c1 = _region_candidate(
        "c1", [100, 100, 300, 300], ["trufor"],
        {"trufor": {"bbox_normalized_1000": [100, 100, 300, 300],
                    "evidence_id": "E-aaaaaa",
                    "mean_response": 0.9, "reliability": 0.8}})
    c3 = _region_candidate(
        "c3", [50, 50, 150, 150], ["pim"],
        {"pim": {"bbox_normalized_1000": [50, 50, 150, 150],
                 "evidence_id": "E-bbbbbb",
                 "mean_response": 0.8, "reliability": None}})
    text = ("TruFor 在 c1 [100,100,300,300] 支持局部 Tampered；"
            "PIM 在 c3 [50,50,150,150] 有响应，但不足以支持 Tampered。")
    assert _same_region_citation_findings(text, [c1, c3]) == []


def test_candidate_assessment_audit_requires_id_and_term_in_same_sentence():
    candidates = [{
        "candidate_id": "c1",
        "bbox_normalized_1000": [100, 100, 300, 300],
        "area_fraction": 0.04,
        "sources": ["trufor"],
    }]
    assert _candidate_assessment_audit("c1 支持编辑。", candidates)[
        "status"] == "pass"
    assert _candidate_assessment_audit("c1 有高响应；支持编辑。", candidates)[
        "status"] == "partial"
    assert _candidate_assessment_audit("支持编辑。", candidates)[
        "status"] == "partial"
