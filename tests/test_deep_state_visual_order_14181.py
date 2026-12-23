"""§14.181: dynamic deep local state note and observation-first deep planning."""

from __future__ import annotations

import hashlib

from PIL import Image

from main import build_pipeline
from mllm.message_builder import (
    DEEP_STRUCTURE_A_BLOCK,
    LEGACY_STRUCTURE_A_BLOCK,
    build_forensic_prompt,
)
from state_machine.controller import ForensicStateMachine
from utils.logger import SessionLogger
from utils.parser import Parser

SERVED = ["probe_dino_expert", "trufor_expert", "pim_expert"]


def _failed(source: str, reason: str = "RuntimeError: no map"):
    return {
        "source": source,
        "evidence_id": f"E-failed-{source}",
        "evidence_name": "failed_measurement",
        "status": "failed",
        "reason": reason,
        "capability": "local_manipulation",
        "measurement_scope": "global",
        "model_delivered": "slim",
    }


def _note(chain=None, served=None, measured=None, **kwargs):
    return ForensicStateMachine._state_note(
        chain or [], list(SERVED if served is None else served),
        dict(measured or {}), **kwargs)


def test_deep_probe_only_state_says_local_measurement_missing():
    note = _note(measured={"probe_dino_expert": "E-probe"})
    assert "当前尚未取得局部编辑测量" in note
    assert "不能确认或排除局部编辑" in note
    assert "未取得有效局部测量时，局部分项只能保持 Uncertain" in note
    assert "选择合适的局部专家继续调查" in note
    assert "已有一份局部证据" not in note
    assert "另一位局部专家" not in note
    assert "若局部工具尚未尝试且预算允许，先补测" not in note
    assert "- trufor：尚未测量" in note
    assert "- pim：尚未测量" in note


def test_deep_one_local_measured_names_actual_tool_and_remaining_complement():
    trufor = _note(measured={
        "probe_dino_expert": "E-probe", "trufor_expert": "E-trufor"})
    assert "当前已取得trufor的局部测量" in trufor
    assert "考虑使用pim复核" in trufor
    assert "PIM 可对疑似生成式填补、重绘、移除或替换区域进行补充定位与复核" in trufor
    assert "已有证据充分时可以直接结案" in trufor
    assert "当前尚未取得局部编辑测量" not in trufor
    assert "另一位局部专家" not in trufor

    pim = _note(measured={
        "probe_dino_expert": "E-probe", "pim_expert": "E-pim"})
    assert "当前已取得pim的局部测量" in pim
    assert "考虑使用trufor复核" in pim
    assert "TruFor 可补充通用局部异常检测及同一区域可靠性分析" in pim
    assert "当前尚未取得局部编辑测量" not in pim


def test_deep_all_served_local_measured_stops_suggesting_local_calls():
    note = _note(measured={
        "probe_dino_expert": "E-probe",
        "trufor_expert": "E-trufor",
        "pim_expert": "E-pim",
    })
    assert "当前可用的局部专家均已完成测量" in note
    assert "综合判断局部编辑问题" in note
    assert "可以保留 Uncertain 并说明具体原因" in note
    assert "考虑使用" not in note
    assert "局部专家继续调查" not in note
    assert "- probe：已测量" in note


def test_deep_local_failure_is_missing_not_negative_and_other_local_still_allowed():
    note = _note(
        chain=[_failed("trufor_expert")],
        measured={"probe_dino_expert": "E-probe"},
    )
    assert "局部工具 trufor 执行失败" in note
    assert "这是缺失的测量，不能当作阴性证据" in note
    assert "仍可调用局部专家：pim" in note
    assert "当前尚未取得局部编辑测量" in note
    assert "当前已取得trufor的局部测量" not in note

    all_failed = _note(
        chain=[_failed("trufor_expert"), _failed("pim_expert")],
        measured={"probe_dino_expert": "E-probe"},
    )
    assert "局部工具 trufor、pim 执行失败" in all_failed
    assert "当前没有其他可调用的局部工具" in all_failed
    assert "局部测量缺失" in all_failed or "未取得有效局部测量" in all_failed
    assert "请根据尚未解决的局部问题，选择合适的局部专家继续调查" not in all_failed


def test_deep_served_subset_does_not_mention_unserved_local_tool():
    note = _note(
        served=["probe_dino_expert", "trufor_expert"],
        measured={"probe_dino_expert": "E-probe", "trufor_expert": "E-trufor"},
    )
    assert "当前可用的局部专家均已完成测量" in note
    assert "pim" not in note


def test_deep_calls_disallowed_only_describes_existing_evidence():
    note = _note(
        measured={"probe_dino_expert": "E-probe"},
        calls_allowed=False,
    )
    assert "当前预算耗尽或阶段不允许继续调用工具" in note
    assert "当前尚未取得局部编辑测量" in note
    assert "尚未尝试（当前预算耗尽或阶段不允许调用）" in note
    assert "尚可调用" not in note
    assert "选择合适的局部专家继续调查" not in note
    assert "考虑使用pim复核" not in note

    measured_note = _note(
        measured={"probe_dino_expert": "E-probe", "trufor_expert": "E-trufor"},
        calls_allowed=False,
    )
    assert "当前已取得trufor的局部测量" in measured_note
    assert "考虑使用pim复核" not in measured_note
    assert "尚未调用的局部专家：pim" in measured_note
    assert "不要建议调用不可用工具" in measured_note


def test_deep_planning_template_puts_observation_before_region_and_fast_is_unchanged():
    deep = build_forensic_prompt(("probe", "trufor", "pim"), request_mode="deep")
    assert DEEP_STRUCTURE_A_BLOCK in deep
    assert LEGACY_STRUCTURE_A_BLOCK not in deep
    positions = [
        deep.index("Visual Observation:"),
        deep.index("Suspected Anomalies:"),
        deep.index("Suspected Region: [ymin, xmin, ymax, xmax] or none"),
        deep.index("Tool Target & Hypothesis:"),
    ]
    assert positions == sorted(positions)
    assert "On the FIRST" in deep and "later turns" in deep
    assert "Either local expert may be called first" in deep
    assert "When you have described a concrete, locatable anomaly" in deep
    assert "Do not\n  invent a region merely to call a local expert" in deep

    fast = build_forensic_prompt(("probe", "trufor", "pim"), request_mode="fast")
    assert LEGACY_STRUCTURE_A_BLOCK in fast
    assert DEEP_STRUCTURE_A_BLOCK not in fast
    assert hashlib.sha256(fast.encode()).hexdigest()[:16] == "7d4bfa117fab7a84"


def test_planner_parser_is_order_independent_for_old_and_new_planning():
    old = (
        "<planning>\n"
        "Suspected Region: [100, 200, 300, 400]\n"
        "Visual Observation: 书架右侧有黄色橡皮鸭。\n"
        "Suspected Anomalies: 橡皮鸭边缘有白色轮廓，接触关系不自然。\n"
        "Tool Target & Hypothesis: trufor — 检查局部异常。\n"
        "</planning>\n"
        "<call_trufor>[100, 200, 300, 400]</call_trufor>"
    )
    new = (
        "<planning>\n"
        "Visual Observation: 书架右侧有黄色橡皮鸭。\n"
        "Suspected Anomalies: 橡皮鸭边缘有白色轮廓，接触关系不自然。\n"
        "Suspected Region: [100, 200, 300, 400]\n"
        "Tool Target & Hypothesis: trufor — 检查局部异常。\n"
        "</planning>\n"
        "<call_trufor>[100, 200, 300, 400]</call_trufor>"
    )
    for raw in (old, new):
        fields = Parser.parse_planning_fields(raw)
        assert fields["Visual Observation"].startswith("书架右侧")
        assert "白色轮廓" in fields["Suspected Anomalies"]
        assert fields["Suspected Region"] == "[100, 200, 300, 400]"
        assert fields["Tool Target & Hypothesis"].startswith("trufor")
        assert Parser.parse_planning(raw)
        assert Parser.extract_all_calls(
            raw, known_tools=("probe", "trufor", "pim")
        ) == [("trufor", [100, 200, 300, 400])]


class _ScriptedMLLM:
    def __init__(self, responses):
        self._responses = list(responses)
        self._index = 0

    def generate(self, image_path, history):
        response = self._responses[min(self._index, len(self._responses) - 1)]
        self._index += 1
        return response

    def reset(self):
        self._index = 0

    @property
    def name(self):
        return "scripted"

    @property
    def mode(self):
        return "scripted"


def test_new_planning_order_call_bbox_reaches_evidence_chain(tmp_path):
    image = tmp_path / "duck.png"
    Image.new("RGB", (64, 64), (90, 120, 60)).save(image)
    call = (
        "<planning>\n"
        "Visual Observation: 书架右侧有黄色橡皮鸭，接触阴影不自然。\n"
        "Suspected Anomalies: 橡皮鸭边缘有白色轮廓，接触关系不自然。\n"
        "Suspected Region: [100, 200, 300, 400]\n"
        "Tool Target & Hypothesis: probe — 先测整图，再决定局部。\n"
        "</planning>\n"
        "<call_probe>[100, 200, 300, 400]</call_probe>"
    )
    verdict = (
        "<reasoning>当前只有一次整图测量，局部未测，保持 Uncertain。</reasoning>\n"
        "<verdict>{\"verdict\": \"Uncertain\", \"local_manipulation\": \"Uncertain\", "
        "\"suspicious_regions\": [], \"certainty\": null, "
        "\"primary_evidence\": [], \"report\": \"仅完成整图测量。\"}</verdict>"
    )
    fsm = build_pipeline(
        "mock", mode="probe_then_trufor", tools=("probe", "trufor"),
        request_mode="deep", last_check=False,
    )
    fsm._mllm = _ScriptedMLLM([call, verdict])
    fsm._logger = SessionLogger(sft_dir=str(tmp_path / "traces"))
    result = fsm.run(str(image), "Fake")
    token = result["evidence_chain"][0]
    assert token["region_normalized_1000"] == [100, 200, 300, 400]
    assert token["source"] == "probe_dino_expert"
