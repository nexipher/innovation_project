"""§14.199.6 BG-01: tracker budget/state-note always matches live counters.

Covers first call, consecutive calls, last available call / budget exhausted,
failed execution, duplicate-skip, and unexecuted/unavailable requests in both
fast and deep modes.  No real MLLM/expert/GPU is used.
"""
from __future__ import annotations

import json
import re

import pytest

from tests.test_validation_pipeline_14189 import (
    CALL_PIM,
    CALL_PROBE,
    CALL_TRUFOR,
    _Expert,
    _run,
    _verdict,
)

pytestmark = pytest.mark.core

_BUDGET_RE = re.compile(
    r"剩余预算：专家调用 (\d+)/(\d+)，模型轮次 (\d+)/(\d+)（预算(未耗尽|已耗尽)）；"
    r"动作权限：([^。]+)。")
_NOTE_MARK = "当前阶段/权限"


class _FailingExpert(_Expert):
    def __init__(self, source_name: str):
        super().__init__(source_name, 0.9, with_map=False)

    def analyze(self, img_patch):
        raise RuntimeError("mock expert failure")


def _uncertain(mode: str, report: str = "现有证据不足以判定。"):
    if mode == "fast":
        return (
            "<reasoning>" + report + "</reasoning>\n<verdict>"
            + json.dumps({"verdict": "Uncertain", "report": report},
                         ensure_ascii=False)
            + "</verdict>")
    return _verdict({
        "_reasoning": report,
        "verdict": "Uncertain",
        "local_manipulation": "Uncertain",
        "certainty": None,
        "primary_evidence": [],
        "suspicious_regions": [],
        "synthesis": report,
        "report": report,
    })


def _state_notes(result):
    return [turn["value"] for turn in result["conversation"]
            if turn.get("from") == "user"
            and _NOTE_MARK in str(turn.get("value") or "")]


def _budget_entries(result):
    entries = []
    for note in _state_notes(result):
        for match in _BUDGET_RE.finditer(note):
            entries.append({
                "exp_remaining": int(match.group(1)),
                "exp_limit": int(match.group(2)),
                "turn_remaining": int(match.group(3)),
                "turn_limit": int(match.group(4)),
                "budget_label": match.group(5),
                "action": match.group(6),
                "note": note,
            })
    return entries


def _trace(result):
    return json.load(open(result["sft_data_path"], encoding="utf-8"))


def _snapshot_label(result, label):
    trace = _trace(result)
    return [s for s in trace["metadata"]["investigation_state_snapshots"]
            if s.get("label") == label]


@pytest.mark.parametrize("mode", ["fast", "deep"])
def test_first_call_state_note_budget_matches_counters(tmp_path, mode):
    result, _ = _run(
        tmp_path, [CALL_PROBE, _uncertain(mode)], mode=mode, last_check=False)
    entries = _budget_entries(result)
    assert entries, "state note must be delivered after the first call"
    first = entries[0]
    assert (first["exp_remaining"], first["exp_limit"]) == (4, 5)
    assert (first["turn_remaining"], first["turn_limit"]) == (5, 6)
    assert first["budget_label"] == "未耗尽"
    assert "可调用一个尚未测量的适用工具" in first["action"]
    snaps = _snapshot_label(result, "after_measurement")
    assert snaps
    ec = snaps[0]["snapshot"]["execution_context"]
    assert ec["expert_calls_used"] == 1
    assert ec["expert_calls_remaining"] == 4
    assert ec["model_turns_used"] == 1
    assert ec["model_turns_remaining"] == 5
    assert ec["tools_allowed"] is True
    assert ec["allowed_tools"] == ["probe", "trufor", "pim"]
    assert ec["budget_exhausted"] is False


@pytest.mark.parametrize("mode", ["fast", "deep"])
def test_consecutive_calls_refresh_each_state_note(tmp_path, mode):
    result, _ = _run(
        tmp_path,
        [CALL_PROBE, CALL_TRUFOR, CALL_PIM, _uncertain(mode)],
        mode=mode, last_check=False)
    entries = _budget_entries(result)
    assert len(entries) >= 3
    assert [(e["exp_remaining"], e["turn_remaining"]) for e in entries[:3]] == [
        (4, 5), (3, 4), (2, 3)]
    assert all(e["budget_label"] == "未耗尽" for e in entries[:3])
    snaps = _snapshot_label(result, "after_measurement")
    assert len(snaps) == 3
    assert [s["snapshot"]["execution_context"]["expert_calls_remaining"]
            for s in snaps] == [4, 3, 2]
    assert [s["snapshot"]["execution_context"]["model_turns_remaining"]
            for s in snaps] == [5, 4, 3]


@pytest.mark.parametrize("mode", ["fast", "deep"])
def test_last_available_call_exhausts_expert_budget(tmp_path, mode,
                                                    monkeypatch):
    result, _ = _run(
        tmp_path, [CALL_PROBE, _uncertain(mode)],
        mode=mode, last_check=False, max_experts=1,
        monkeypatch=monkeypatch)
    entries = _budget_entries(result)
    assert entries
    note = entries[0]
    assert (note["exp_remaining"], note["exp_limit"]) == (0, 1)
    assert note["budget_label"] == "已耗尽"
    assert "当前不可调用工具" in note["action"]
    assert "可调用一个尚未测量的适用工具" not in note["action"]
    # No state note may claim tools remain callable when budget is exhausted.
    for item in entries:
        if item["budget_label"] == "已耗尽":
            assert "可调用一个尚未测量的适用工具" not in item["action"]
    snaps = _snapshot_label(result, "after_measurement")
    assert snaps
    ec = snaps[0]["snapshot"]["execution_context"]
    assert ec["expert_calls_used"] == 1
    assert ec["expert_calls_remaining"] == 0
    assert ec["budget_exhausted"] is True
    # Tracker views must expose the real budget block, not stale availability.
    local = snaps[0]["snapshot"].get("local_investigation") or {}
    assert local.get("available_tools") == []
    assert local.get("blocking_reason") == "budget_exhausted"


@pytest.mark.parametrize("mode", ["fast", "deep"])
def test_consecutive_budget_exhaustion_after_second_call(tmp_path, mode,
                                                         monkeypatch):
    result, _ = _run(
        tmp_path,
        [CALL_PROBE, CALL_TRUFOR, _uncertain(mode)],
        mode=mode, last_check=False, max_experts=2,
        monkeypatch=monkeypatch)
    entries = _budget_entries(result)
    assert len(entries) >= 2
    assert (entries[0]["exp_remaining"], entries[0]["exp_limit"]) == (1, 2)
    assert entries[0]["budget_label"] == "未耗尽"
    assert (entries[1]["exp_remaining"], entries[1]["exp_limit"]) == (0, 2)
    assert entries[1]["budget_label"] == "已耗尽"
    assert "当前不可调用工具" in entries[1]["action"]
    assert "可调用一个尚未测量的适用工具" not in entries[1]["action"]
    snaps = _snapshot_label(result, "after_measurement")
    assert len(snaps) == 2
    ec = snaps[1]["snapshot"]["execution_context"]
    assert ec["expert_calls_used"] == 2
    assert ec["expert_calls_remaining"] == 0
    assert ec["budget_exhausted"] is True
    assert ec["tools_allowed"] is True
    assert (snaps[1]["snapshot"].get("local_investigation") or {}).get(
        "available_tools") == []


@pytest.mark.parametrize("mode", ["fast", "deep"])
def test_failed_expert_consumes_budget_and_state_note_refreshes(tmp_path, mode):
    experts = {
        "probe_dino_expert": _Expert("probe_dino_expert", 0.2),
        "trufor_expert": _FailingExpert("trufor_expert"),
        "pim_expert": _Expert("pim_expert", 0.8, with_map=True),
    }
    result, _ = _run(
        tmp_path,
        [CALL_PROBE, CALL_TRUFOR, _uncertain(mode, "测量失败，证据不足。")],
        mode=mode, last_check=False, experts=experts)
    entries = _budget_entries(result)
    assert len(entries) >= 2
    assert (entries[0]["exp_remaining"], entries[0]["exp_limit"]) == (4, 5)
    assert (entries[1]["exp_remaining"], entries[1]["exp_limit"]) == (3, 5)
    assert entries[1]["turn_remaining"] == 4
    assert "trufor" in entries[1]["note"]
    assert "失败" in entries[1]["note"]
    snaps = _snapshot_label(result, "after_failure")
    assert snaps
    ec = snaps[0]["snapshot"]["execution_context"]
    assert ec["expert_calls_used"] == 2
    assert ec["expert_calls_remaining"] == 3
    assert ec["model_turns_remaining"] == 4


@pytest.mark.parametrize("mode", ["fast", "deep"])
def test_duplicate_skipped_call_does_not_consume_budget(tmp_path, mode):
    result, _ = _run(
        tmp_path,
        [CALL_PROBE, CALL_PROBE, CALL_TRUFOR, _uncertain(mode)],
        mode=mode, last_check=False)
    notices = [turn["value"] for turn in result["conversation"]
               if turn.get("from") == "user"
               and "重复调用不会产生新的测量" in str(turn.get("value") or "")]
    assert notices, "duplicate call should return the existing skip notice"
    assert result["skipped_duplicate_calls"] == 1
    assert result["expert_call_count"] == 2
    snaps = _snapshot_label(result, "after_duplicate_skipped")
    assert snaps
    ec = snaps[0]["snapshot"]["execution_context"]
    assert ec["expert_calls_used"] == 1
    assert ec["expert_calls_remaining"] == 4
    assert ec["model_turns_used"] == 2
    assert ec["model_turns_remaining"] == 4
    entries = _budget_entries(result)
    assert len(entries) >= 2
    # After the duplicate skip (turn2) and the real trufor call (turn3):
    assert (entries[1]["exp_remaining"], entries[1]["exp_limit"]) == (3, 5)
    assert entries[1]["turn_remaining"] == 3


@pytest.mark.parametrize("mode", ["fast", "deep"])
def test_unavailable_unexecuted_request_does_not_consume_budget(tmp_path,
                                                               mode):
    experts = {"probe_dino_expert": _Expert("probe_dino_expert", 0.2)}
    result, _ = _run(
        tmp_path, [CALL_TRUFOR, _uncertain(mode, "工具不可用，证据不足。")],
        mode=mode, last_check=False, experts=experts)
    trace = _trace(result)
    assert trace["metadata"]["unavailable_tool_calls"] == ["trufor"]
    assert result["expert_call_count"] == 0
    snaps = _snapshot_label(result, "after_unavailable_request")
    assert snaps
    ec = snaps[0]["snapshot"]["execution_context"]
    assert ec["expert_calls_used"] == 0
    assert ec["expert_calls_remaining"] == 5
    assert ec["model_turns_used"] == 1
    assert ec["model_turns_remaining"] == 5
    assert ec["budget_exhausted"] is False
    # No state note after unavailable is required, but any later note must
    # still start from the real counters (no hidden spend).
    for entry in _budget_entries(result):
        assert (entry["exp_remaining"], entry["exp_limit"]) == (5, 5)


@pytest.mark.parametrize("mode", ["fast", "deep"])
def test_model_turn_exhaustion_blocks_call_claim_in_state_note(tmp_path, mode,
                                                               monkeypatch):
    result, _ = _run(
        tmp_path, [CALL_PROBE, _uncertain(mode)],
        mode=mode, last_check=False, max_turns=1,
        monkeypatch=monkeypatch)
    entries = _budget_entries(result)
    assert entries
    note = entries[0]
    assert (note["exp_remaining"], note["exp_limit"]) == (4, 5)
    assert (note["turn_remaining"], note["turn_limit"]) == (0, 1)
    assert note["budget_label"] == "已耗尽"
    assert "当前不可调用工具" in note["action"]
    assert "可调用一个尚未测量的适用工具" not in note["action"]
    snaps = _snapshot_label(result, "after_measurement")
    assert snaps
    ec = snaps[0]["snapshot"]["execution_context"]
    assert ec["model_turns_used"] == 1
    assert ec["model_turns_remaining"] == 0
    assert ec["budget_exhausted"] is True
    local = snaps[0]["snapshot"].get("local_investigation") or {}
    assert local.get("available_tools") == []
    assert local.get("blocking_reason") == "budget_exhausted"
