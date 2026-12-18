"""Capability interface: call ID / capability / actual expert separation.

The model must know which tools exist, but a tool's identity is a stable call
ID bound to a capability, not the Python class behind it.  These tests use
mock experts so no GPU is needed:

* rebinding a local call ID to another expert routes to that expert, while the
  model still sees the call ID and capability;
* two local tools keep independent status and evidence attribution;
* one valid local measurement is an evidence base, not automatic closure, and the model does
  not have to call every local tool;
* the backend trace keeps the actual expert and raw score.
"""

from __future__ import annotations

import json

import pytest
from PIL import Image

from experts.base import BaseExpert, ExpertResult
from experts.capabilities import load_registry
from mllm.message_builder import build_forensic_prompt
from state_machine.controller import ForensicStateMachine
from utils.coverage import coverage_issues
from utils.evidence_ledger import Ledger
from utils.logger import SessionLogger

pytestmark = pytest.mark.core


class _LocalExpert(BaseExpert):
    """A local manipulation expert with a deterministic score."""

    counter_explanation = ""

    def __init__(self, source_name: str, score: float):
        self.source_name = source_name
        self.evidence_name = "mock_local_manipulation_score"
        self.score = score

    def analyze(self, img_patch):
        return ExpertResult(
            evidence_name=self.evidence_name,
            region="full_image",
            phenomenon=f"mock local score {self.score:.2f}.",
            reasoning="deterministic mock.",
            strength=self.score,
            source=self.source_name,
            support="AI-generated" if self.score >= 0.5 else "Uncertain",
            interpretation_text="mock.",
            raw_metric=self.score,
        )


class _Scripted:
    def __init__(self, responses):
        self._responses = list(responses)
        self._index = 0

    def generate(self, image_path, history):
        value = self._responses[min(self._index, len(self._responses) - 1)]
        self._index += 1
        return value

    def reset(self):
        self._index = 0

    @property
    def name(self):
        return "scripted"

    @property
    def mode(self):
        return "scripted"


CALL_TRUFOR = ("<planning>\nSuspected Region: none\n</planning>\n"
               "<call_trufor></call_trufor>")
CALL_LOCAL_B = ("<planning>\nSuspected Region: none\n</planning>\n"
                "<call_local_b></call_local_b>")
FAST_VERDICT = ('<reasoning>局部测量足够。</reasoning>\n<verdict>'
                '{"verdict": "Fake", "report": "局部分数支持伪造。"}</verdict>')
DEEP_VERDICT = (
    '<reasoning>局部测量支持篡改，整图未测。</reasoning>\n<verdict>'
    '{"verdict": "Fake", "whole_image_generation": "Uncertain", '
    '"local_manipulation": "Tampered", "suspicious_regions": [], '
    '"certainty": "Medium", "primary_evidence": [], '
    '"synthesis": "局部工具给出高响应，整图来源未测，总体按局部证据判假。", '
    '"report": "局部工具支持篡改。"}</verdict>')
DEEP_AFTER_LOCAL_B = (
    "<planning>\n"
    "Local Evidence Review:\n"
    "- Response location: no significant high response; this local score has no map.\n"
    "- Visible cue / natural explanation: no visible content change is asserted here.\n"
    "- Effect on local judgment: the score is a local candidate, so verify with the other local tool.\n"
    "Suspected Region: none\n"
    "</planning>\n<call_trufor></call_trufor>")
DEEP_AFTER_TRUFOR = (
    '<reasoning>\n'
    'Local Evidence Review:\n'
    '- Response location: no significant high response; the mock local score has no map.\n'
    '- Visible cue / natural explanation: no visible content change is asserted here.\n'
    '- TruFor reliability at this response: no reliability map is available in this mock.\n'
    '- Effect on local judgment: the second local score supports the same local candidate.\n'
    '- Local evidence relation: the two local measurements support the same local judgment.\n'
    '局部测量支持篡改，整图未测。</reasoning>\n<verdict>'
    '{"verdict": "Fake", "whole_image_generation": "Uncertain", '
    '"local_manipulation": "Tampered", "suspicious_regions": [], '
    '"certainty": "Medium", "primary_evidence": [], '
    '"synthesis": "局部工具给出高响应，整图来源未测，总体按局部证据判假。", '
    '"report": "局部工具支持篡改。"}</verdict>')


def _image(tmp_path) -> str:
    path = tmp_path / "input.png"
    Image.new("RGB", (64, 64), (90, 120, 60)).save(path)
    return str(path)


def _run(tmp_path, responses, experts, registry, request_mode="fast"):
    fsm = ForensicStateMachine(
        _Scripted(responses), experts,
        logger=SessionLogger(sft_dir=str(tmp_path / "traces")),
        request_mode=request_mode,
        capability_registry=registry,
    )
    return fsm.run(_image(tmp_path), "Fake")


def test_rebinding_a_local_call_id_routes_to_the_replacement_expert(tmp_path):
    registry = load_registry().with_binding(
        "trufor", "second_local_expert", "local_manipulation", order=40)
    prompt = build_forensic_prompt(
        ["probe", "trufor"], capability_registry=registry)
    assert "tool `trufor`" in prompt
    assert "capability `local_manipulation`" in prompt
    # The model-facing text names the call ID and capability, not the class.
    assert "second_local_expert" not in prompt

    result = _run(
        tmp_path,
        [CALL_TRUFOR, FAST_VERDICT],
        {"second_local_expert": _LocalExpert("second_local_expert", 0.91)},
        registry,
    )
    chain = result["evidence_chain"]
    assert len(chain) == 1
    token = chain[0]
    assert token["source"] == "second_local_expert"       # backend truth
    assert token["call_id"] == "trufor"                    # model-facing identity
    assert token["capability"] == "local_manipulation"
    assert token["raw_metric"] == 0.91

    packs = [turn["value"] for turn in result["conversation"]
             if turn["from"] == "user" and turn["value"].startswith("{")]
    pack = json.loads(packs[0])
    assert pack["expert"] == "trufor"
    assert pack["capability"] == "local_manipulation"
    assert "second_local_expert" not in packs[0]
    assert result["final_verdict"]["verdict"] == "Fake"


def test_ledger_attributes_a_rebound_call_id_to_the_replacement_expert():
    token = {
        "evidence_id": "E-rebound",
        "source": "second_local_expert",
        "call_id": "trufor",
        "capability": "local_manipulation",
        "evidence_name": "mock_local_manipulation_score",
        "status": "measured",
        "measurement_scope": "global",
        "raw_metric": 0.91,
        "phenomenon": "mock local score 0.91.",
    }
    ledger = Ledger.from_session(
        [token], served=["second_local_expert"],
        tool_names={"second_local_expert": "trufor"})
    # "trufor" is bound to the replacement in this session; it must not be
    # attributed to the old TruFor source as a fabricated result.
    assert ledger.findings("trufor 的分数为 0.91。") == []


def test_two_local_tools_keep_independent_status_and_evidence(tmp_path):
    registry = load_registry().with_binding(
        "local_b", "second_local_expert", "local_manipulation", order=50)
    prompt = build_forensic_prompt(
        ["trufor", "local_b"], capability_registry=registry)
    assert "<call_trufor>" in prompt and "<call_local_b>" in prompt
    assert "one valid local measurement is a local evidence base" in prompt
    assert "depends on LOCAL DECISION SEMANTICS: a concrete unresolved doubt" in prompt

    result = _run(
        tmp_path,
        [CALL_LOCAL_B, DEEP_AFTER_LOCAL_B, DEEP_AFTER_TRUFOR],
        {
            "trufor_expert": _LocalExpert("trufor_expert", 0.20),
            "second_local_expert": _LocalExpert("second_local_expert", 0.88),
        },
        registry,
        request_mode="deep",
    )
    chain = result["evidence_chain"]
    assert len(chain) == 2
    by_call = {token["call_id"]: token for token in chain}
    assert set(by_call) == {"trufor", "local_b"}
    assert by_call["trufor"]["source"] == "trufor_expert"
    assert by_call["local_b"]["source"] == "second_local_expert"
    assert by_call["trufor"]["evidence_id"] != by_call["local_b"]["evidence_id"]

    # The first state note is the one after local_b measured.  It must show
    # independent statuses: local_b measured, trufor still untried.
    notes = [turn["value"] for turn in result["conversation"]
             if turn["from"] == "user" and "本会话状态" in turn["value"]]
    assert "- local_b：已测量" in notes[0]
    assert "- trufor：尚未测量" in notes[0]
    assert "- local_b：已测量" in notes[1]
    assert "- trufor：已测量" in notes[1]

    # One valid local measurement covers the local question; the other local
    # tool being untried is not a coverage defect.
    issues = coverage_issues(
        {"verdict": "Fake", "whole_image_generation": "Uncertain",
         "local_manipulation": "Tampered"},
        "", [chain[0]], ["trufor", "local_b"], registry=registry)
    assert not any(issue["code"].startswith("local_")
                   and issue["code"].endswith("_without_trufor")
                   for issue in issues)

    # The backend still keeps the raw scores; the model-visible packs name the
    # call IDs and do not mix the two local tools.
    packs = [json.loads(turn["value"]) for turn in result["conversation"]
             if turn["from"] == "user" and turn["value"].startswith("{")]
    visible = {pack["expert"]: pack for pack in packs}
    assert visible["local_b"]["score"]["value"] == 0.88
    assert visible["trufor"]["score"]["value"] == 0.20
    assert all(pack["capability"] == "local_manipulation"
               for pack in visible.values())
    assert result["final_verdict"]["verdict"] == "Fake"
