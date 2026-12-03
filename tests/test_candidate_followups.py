"""Stable candidate IDs and the Not-tampered candidate exclusion review."""

from __future__ import annotations

from PIL import Image

from main import build_pipeline
from state_machine.candidate_regions import assign_stable_ids
from state_machine.controller import _candidate_exclusion_gap
from tests.test_controller import ScriptedMLLM
from utils.logger import SessionLogger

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
