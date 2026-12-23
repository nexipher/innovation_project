"""§14.130: final-only output contract and retry wording."""
from __future__ import annotations

from mllm.qwen_client import QwenVLClient
from utils.parser import Parser

BARE_VERDICT = (
    '<verdict>{"verdict": "Uncertain", "local_manipulation": "Uncertain", '
    '"certainty": null, "report": "test"}</verdict>'
)
REASONED_VERDICT = (
    "<reasoning>结论。</reasoning>\n" + BARE_VERDICT
)
CALL = "<planning>x</planning><call_probe></call_probe>"
CALL_AND_VERDICT = CALL + BARE_VERDICT


def test_final_mode_accepts_bare_verdict():
    valid, msg = Parser.validate_tag_structure(
        BARE_VERDICT, protocol_mode="final")
    assert valid, msg


def test_final_mode_accepts_reasoning_and_verdict():
    valid, msg = Parser.validate_tag_structure(
        REASONED_VERDICT, protocol_mode="final")
    assert valid, msg


def test_normal_mode_still_rejects_bare_verdict():
    valid, _ = Parser.validate_tag_structure(BARE_VERDICT)
    assert not valid


def test_final_mode_rejects_tool_calls_and_mixed_action():
    valid, msg = Parser.validate_tag_structure(CALL, protocol_mode="final")
    assert not valid
    assert "结案" in msg and "call" in msg.lower()
    valid, _ = Parser.validate_tag_structure(
        CALL_AND_VERDICT, protocol_mode="final")
    assert not valid


def test_final_mode_rejects_missing_verdict():
    valid, msg = Parser.validate_tag_structure(
        "<reasoning>没有裁决。</reasoning>", protocol_mode="final")
    assert not valid
    assert "verdict" in msg.lower()


class _ScriptedClient(QwenVLClient):
    def __init__(self, outputs):
        super().__init__(max_retries=2)
        self.outputs = list(outputs)

    def _ensure_loaded(self):
        return None

    def _build_messages(self, image_path, history):
        return []

    def _inference(self, messages):
        self.last_prompt_text = "prompt"
        self.last_prompt_image_count = 0
        self.last_input_stats = {}
        self.last_generation_stats = {}
        return self.outputs.pop(0)


def test_final_retry_inherits_verdict_only_contract():
    client = _ScriptedClient([CALL, BARE_VERDICT])
    output = client.generate("x", [], protocol_mode="final")
    assert output == BARE_VERDICT
    log = client.call_log()
    assert len(log) == 2
    assert log[0]["valid"] is False
    assert log[1]["valid"] is True
    retry = log[1]["prompt_text"]
    assert isinstance(retry, str)  # _inference above returns prompt marker
    correction = log[1].get("correction_from_previous_attempt") or ""
    assert "结案/仅重写裁决轮" in correction
    assert "不要输出 <call_*>" in correction
    assert "必须包含 <call_*>" not in correction


def test_pipeline_untried_pim_sentence_does_not_mean_measured_trufor_is_missing():
    from experts.capabilities import load_registry
    from state_machine.validation_pipeline import validate_measurement_state
    snapshot = {
        "global_investigation": {
            "status": "Unmeasured", "served_experts": ["probe_dino_expert"],
            "unused_experts": ["probe_dino_expert"]},
        "local_investigation": {
            "status": "Measured",
            "measurements": [{"expert": "trufor_expert", "tool": "trufor",
                              "evidence_id": "E-t"}],
            "measured_tools": ["trufor"],
            "served_experts": ["trufor_expert", "pim_expert"],
            "unused_experts": ["pim_expert"],
            "available_experts": ["pim_expert"]},
    }
    findings = validate_measurement_state(
        "PIM 尚未测量，但 TruFor 的响应已足够支持局部 Tampered",
        {}, snapshot, capabilities=load_registry(),
        served_sources=["trufor_expert", "pim_expert"],
        tool_names={"trufor_expert": "trufor", "pim_expert": "pim"})
    assert findings == []
    findings = validate_measurement_state(
        "局部工具 pim 尚未测量", {}, snapshot,
        capabilities=load_registry(),
        served_sources=["trufor_expert", "pim_expert"],
        tool_names={"trufor_expert": "trufor", "pim_expert": "pim"})
    assert not any("trufor" in str(item).lower() for item in findings)


def test_pipeline_generic_local_missing_phrase_is_scoped():
    from experts.capabilities import load_registry
    from state_machine.validation_pipeline import validate_measurement_state
    snapshot = {
        "global_investigation": {"status": "Unmeasured"},
        "local_investigation": {
            "status": "Measured",
            "measurements": [{"expert": "trufor_expert", "tool": "trufor",
                              "evidence_id": "E-t"}],
            "measured_tools": ["trufor"],
            "served_experts": ["trufor_expert", "pim_expert"],
            "unused_experts": ["pim_expert"]},
    }
    for sentence in ("局部编辑尚未测量", "未测量局部编辑"):
        findings = validate_measurement_state(
            sentence, {}, snapshot, capabilities=load_registry(),
            served_sources=["trufor_expert", "pim_expert"],
            tool_names={"trufor_expert": "trufor", "pim_expert": "pim"})
        assert any(item["code"] == "local_measured_claimed_unmeasured"
                   for item in findings), sentence
    for sentence in ("局部工具 pim 尚未测量", "未调用的局部工具"):
        findings = validate_measurement_state(
            sentence, {}, snapshot, capabilities=load_registry(),
            served_sources=["trufor_expert", "pim_expert"],
            tool_names={"trufor_expert": "trufor", "pim_expert": "pim"})
        assert findings == [], sentence
