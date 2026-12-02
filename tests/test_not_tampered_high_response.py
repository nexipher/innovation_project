"""Deep LAST CHECK: re-ask Not tampered when a strong reliable hotspot remains."""

from __future__ import annotations

import numpy as np
from PIL import Image

from experts.trufor import MockTruForExpert
from main import build_pipeline
from state_machine.controller import _trufor_hotspot_summary
from tests.test_controller import ScriptedMLLM
from utils.logger import SessionLogger

CALL_TRUFOR = ("<planning>\nSuspected Region: none\n</planning>\n"
               "<call_trufor></call_trufor>")

NOT_TAMPERED = (
    '<reasoning>局部响应看起来是自然内容，未发现编辑。</reasoning>\n'
    '<verdict>'
    '{"verdict": "Real", "whole_image_generation": "Real", '
    '"local_manipulation": "Not tampered", "suspicious_regions": [], '
    '"certainty": "High", "primary_evidence": [], '
    '"synthesis": "整图真实，局部响应可解释为自然内容。", '
    '"report": "局部未发现编辑。"}'
    '</verdict>')

LOCAL_UNCERTAIN = (
    '<reasoning>局部响应仍不足以确认编辑。</reasoning>\n'
    '<verdict>'
    '{"verdict": "Real", "whole_image_generation": "Real", '
    '"local_manipulation": "Uncertain", "suspicious_regions": [], '
    '"certainty": "Medium", "primary_evidence": [], '
    '"synthesis": "整图真实，局部证据不足。", '
    '"report": "局部不确定。"}'
    '</verdict>')


def _run(tmp_path, responses, score=0.95):
    path = tmp_path / "hotspot.png"
    Image.new("RGB", (128, 128), (20, 40, 60)).save(path)
    fsm = build_pipeline("mock", tools=("probe", "trufor", "pim"),
                         request_mode="deep", last_check=True)
    fsm._experts["trufor_expert"]._fixed_score = score
    fsm._mllm = ScriptedMLLM(responses)
    fsm._logger = SessionLogger(sft_dir=str(tmp_path / "traces"))
    return fsm.run(str(path), "Real")


def _notes(result):
    return [turn["value"] for turn in result["conversation"]
            if turn["from"] == "user"
            and "深判 Not tampered 高响应复核" in turn["value"]]


def _check(result):
    return next(row for row in result["final_verdict"]["last_check_checks"]
                if row["kind"] == "not_tampered_high_response_review")


def test_not_tampered_with_strong_reliable_hotspot_triggers_once(tmp_path):
    result = _run(tmp_path, [CALL_TRUFOR, NOT_TAMPERED, NOT_TAMPERED])
    notes = _notes(result)
    assert len(notes) == 1
    assert "热区位置（原图归一化" in notes[0]
    assert "高响应像素平均可靠性=" in notes[0]
    check = _check(result)
    assert check["candidate_local"] == "Not tampered"
    assert check["trufor_score"] >= 0.90
    assert check["high_response_confidence_mean"] >= 0.80
    assert check["after_check"] == "concluded_without_new_measurement"
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["local_manipulation"] == "Not tampered"


def test_low_score_does_not_trigger(tmp_path):
    result = _run(tmp_path, [CALL_TRUFOR, NOT_TAMPERED], score=0.50)
    assert _notes(result) == []
    assert not any(row["kind"] == "not_tampered_high_response_review"
                   for row in result["final_verdict"]["last_check_checks"])


def test_local_uncertain_is_not_touched(tmp_path):
    result = _run(tmp_path, [CALL_TRUFOR, LOCAL_UNCERTAIN])
    assert _notes(result) == []
    assert result["final_verdict"]["local_manipulation"] == "Uncertain"


def test_low_hotspot_reliability_does_not_trigger(tmp_path):
    path = tmp_path / "low-reliability.png"
    Image.new("RGB", (128, 128), (20, 40, 60)).save(path)
    fsm = build_pipeline("mock", tools=("probe", "trufor", "pim"),
                         request_mode="deep", last_check=True)
    expert = fsm._experts["trufor_expert"]
    expert._fixed_score = 0.95
    height, width = expert._shape

    def arrays():
        rows = np.linspace(0.0, 1.0, height).reshape(-1, 1)
        return {
            "score": np.array(0.95),
            "map": np.repeat(rows, width, axis=1).astype(np.float32),
            "conf": np.full((height, width), 0.5, dtype=np.float32),
            "imgsize": np.array([height, width]),
        }

    expert._arrays = arrays
    fsm._mllm = ScriptedMLLM([CALL_TRUFOR, NOT_TAMPERED])
    fsm._logger = SessionLogger(sft_dir=str(tmp_path / "traces"))
    result = fsm.run(str(path), "Real")
    assert _notes(result) == []
    assert not any(row["kind"] == "not_tampered_high_response_review"
                   for row in result["final_verdict"].get(
                       "last_check_checks", []))


def test_trigger_is_off_without_last_check(tmp_path):
    path = tmp_path / "no-last-check.png"
    Image.new("RGB", (128, 128), (20, 40, 60)).save(path)
    fsm = build_pipeline("mock", tools=("probe", "trufor", "pim"),
                         request_mode="deep", last_check=False)
    fsm._experts["trufor_expert"]._fixed_score = 0.95
    fsm._mllm = ScriptedMLLM([CALL_TRUFOR, NOT_TAMPERED])
    fsm._logger = SessionLogger(sft_dir=str(tmp_path / "traces"))
    result = fsm.run(str(path), "Real")
    assert _notes(result) == []
    assert not any(row["kind"] == "not_tampered_high_response_review"
                   for row in result["final_verdict"].get(
                       "last_check_checks", []))


def test_hotspot_summary_reports_high_response_reliability():
    expert = MockTruForExpert()
    map_array = np.zeros((100, 100), dtype=np.float32)
    map_array[50:, :] = 0.9
    conf = np.full((100, 100), 0.2, dtype=np.float32)
    conf[50:, :] = 0.9
    expert._last = {"map": map_array, "conf": conf}
    summary = _trufor_hotspot_summary(expert, 100, 100)
    assert summary["region_source"] == "anomaly_region"
    assert summary["high_response_pixels"] > 0
    assert summary["high_response_confidence_mean"] > 0.85
    assert summary["region_normalized_1000"][0] >= 0
