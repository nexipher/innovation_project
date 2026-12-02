"""Deep LAST CHECK: a verdict must not contradict its own stated PIM gap."""

from __future__ import annotations

import json

from PIL import Image

from main import build_pipeline
from state_machine.controller import _closing_consistency_gap
from tests.test_controller import ScriptedMLLM
from utils.logger import SessionLogger

CALL_PROBE = ("<planning>\nSuspected Region: none\n</planning>\n"
              "<call_probe></call_probe>")
CALL_TRUFOR = ("<planning>\nSuspected Region: [100, 100, 900, 900]\n</planning>\n"
               "<call_trufor>[100, 100, 900, 900]</call_trufor>")
CALL_PIM = ("<planning>\nSuspected Region: [100, 100, 900, 900]\n</planning>\n"
            "<call_pim>[100, 100, 900, 900]</call_pim>")

DEEP_NEEDS_PIM = (
    '<reasoning>\n'
    'Local Evidence Review:\n'
    '- Response location: the requested socket rim, normalized [100, 100, 900, 900].\n'
    '- Visible cue / natural explanation: the metal frame boundary is visible there; no watermark is present.\n'
    '- TruFor reliability at this response: the high-response reliability is low in this crop.\n'
    '- Effect on local judgment: the uncovered rim keeps the local manipulation judgment uncertain.\n'
    '整图来源高分；TruFor 只覆盖插口内壁，金属框仍未被覆盖。'
    'PIM 仍可用，会帮助确认这个未覆盖的疑点，因此当前局部不能定论。</reasoning>\n'
    '<verdict>'
    '{"verdict": "Fake", "whole_image_generation": "AI-generated", '
    '"local_manipulation": "Uncertain", "suspicious_regions": [], '
    '"certainty": "Medium", "primary_evidence": [], '
    '"synthesis": "整图来源高分支持生成；TruFor 覆盖不足，PIM 会帮助确认未覆盖疑点；'
    '总体按整图证据判 Fake，局部保留 Uncertain。", '
    '"report": "整图来源高分；局部覆盖不足，PIM 可复核。"}'
    '</verdict>')

DEEP_NEEDS_PIM_NEGATED = (
    '<reasoning>\n'
    'Local Evidence Review:\n'
    '- Response location: the requested socket rim, normalized [100, 100, 900, 900].\n'
    '- Visible cue / natural explanation: the metal frame boundary is visible there; no watermark is present.\n'
    '- TruFor reliability at this response: the high-response reliability is low in this crop.\n'
    '- Effect on local judgment: the local question remains uncertain after this measurement.\n'
    '整图来源高分；局部 Uncertain，PIM 未调用，无需复核，现有证据已足够。'
    '</reasoning>\n'
    '<verdict>'
    '{"verdict": "Fake", "whole_image_generation": "AI-generated", '
    '"local_manipulation": "Uncertain", "suspicious_regions": [], '
    '"certainty": "Medium", "primary_evidence": [], '
    '"synthesis": "整图来源高分；局部 Uncertain，但现有证据已足够结案。", '
    '"report": "整图来源高分；局部不确定性不影响总体。"}'
    '</verdict>')

DEEP_FINAL = (
    '<reasoning>\n'
    'Local Evidence Review:\n'
    '- Response location: PIM responds on the same socket rim, normalized [100, 100, 900, 900].\n'
    '- Visible cue / natural explanation: the metal frame boundary is visible at that original-image location.\n'
    '- TruFor reliability at this response: the high-response reliability remains low there.\n'
    '- Effect on local judgment: the PIM response supports the local Tampered candidate on the rim.\n'
    '- Local evidence relation: PIM and TruFor support the same local region, while reliability stays limited.\n'
    'PIM 已返回，覆盖了原来的疑点；局部按 Tampered。</reasoning>\n'
    '<verdict>'
    '{"verdict": "Fake", "whole_image_generation": "AI-generated", '
    '"local_manipulation": "Tampered", "suspicious_regions": [], '
    '"certainty": "Medium", "primary_evidence": [], '
    '"synthesis": "整图来源高分；PIM 覆盖了原来的疑点，局部按 Tampered。", '
    '"report": "PIM 覆盖原疑点，局部按篡改。"}'
    '</verdict>')


def _run(tmp_path, responses, last_check=True):
    path = tmp_path / "consistency.png"
    Image.new("RGB", (128, 128), (20, 40, 60)).save(path)
    fsm = build_pipeline("mock", tools=("probe", "trufor", "pim"),
                         request_mode="deep", last_check=last_check)
    fsm._mllm = ScriptedMLLM(responses)
    fsm._logger = SessionLogger(sft_dir=str(tmp_path / "traces"))
    return fsm.run(str(path), "Fake")


def _notes(result):
    return [turn["value"] for turn in result["conversation"]
            if turn["from"] == "user" and "深判结案一致性复核" in turn["value"]]


def test_consistency_check_asks_once_and_pim_call_executes(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, CALL_TRUFOR, DEEP_NEEDS_PIM,
                             CALL_PIM, DEEP_FINAL])
    notes = _notes(result)
    assert len(notes) == 1
    assert "pim" in notes[0]
    checks = result["final_verdict"]["last_check_checks"]
    check = next(row for row in checks if row["kind"] == "closing_consistency")
    assert check["after_check"] == "called"
    assert check["called_tool"] == "pim"
    assert result["expert_call_count"] == 3
    assert result["final_verdict"]["local_manipulation"] == "Tampered"
    metadata = json.loads(open(result["sft_data_path"], encoding="utf-8").read())["metadata"]
    assert metadata["closing_consistency_checks"][0]["kind"] == "closing_consistency"


def test_negated_or_mere_pim_mention_does_not_trigger(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, CALL_TRUFOR, DEEP_NEEDS_PIM_NEGATED])
    assert _notes(result) == []
    assert result["expert_call_count"] == 2
    metadata = json.loads(open(result["sft_data_path"], encoding="utf-8").read())["metadata"]
    assert metadata["closing_consistency_checks"] == []


def test_consistency_check_is_off_without_last_check(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, CALL_TRUFOR, DEEP_NEEDS_PIM],
                  last_check=False)
    assert _notes(result) == []
    assert result["expert_call_count"] == 2
    metadata = json.loads(open(result["sft_data_path"], encoding="utf-8").read())["metadata"]
    assert metadata["closing_consistency_checks"] == []


def _gap(text):
    return _closing_consistency_gap(
        text,
        {"verdict": "Fake", "whole_image_generation": "AI-generated",
         "local_manipulation": "Uncertain"},
        ["pim_expert"],
        {"pim_expert": "local_manipulation"},
        {"pim_expert": "pim"},
    )


def test_the_two_known_false_positives_do_not_trigger():
    assert _gap("是否篡改需要结合原图判断。PIM 未调用，现有证据足以结案。") is None
    assert _gap("PIM 可以作为参考。当前疑点是自然边缘，可以结案。") is None


def test_the_65749_positive_still_triggers():
    gap = _gap("这些硬边会影响是否后期合成的判断，需要 PIM 复核。")
    assert gap is not None
    assert gap["cited_experts"] == ["pim_expert"]
    assert gap["cited_tools"] == ["pim"]
