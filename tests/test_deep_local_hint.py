"""Deep-local candidate hint after a local expert return."""

from __future__ import annotations

import json

import numpy as np
import pytest
from PIL import Image

from experts.base import BaseExpert, ExpertResult
from state_machine.controller import ForensicStateMachine
from state_machine.evidence_tokenizer import EvidenceTokenizer
from utils.logger import SessionLogger

pytestmark = pytest.mark.core

CALL_TRUFOR = ("<planning>\nSuspected Region: none\n</planning>\n"
               "<call_trufor></call_trufor>")
CALL_PIM = ("<planning>\nSuspected Region: none\n</planning>\n"
            "<call_pim></call_pim>")
DEEP_FAKE = (
    '<reasoning>局部热区与内容区域一致，支持局部编辑。</reasoning>\n'
    '<verdict>{"verdict": "Fake", "whole_image_generation": "Real", '
    '"local_manipulation": "Tampered", "suspicious_regions": '
    '[{"bbox": [250, 250, 750, 750], "description": "专家高响应区域"}], '
    '"certainty": "Medium", "primary_evidence": ["trufor_expert"], '
    '"synthesis": "整图来源与局部编辑分开判断，局部证据支持 Tampered。", '
    '"report": "局部专家在具体内容区域给出强响应。"}</verdict>')


class _Expert(BaseExpert):
    counter_explanation = ""

    def __init__(self, source_name: str, score: float, with_map=False):
        self.source_name = source_name
        self.evidence_name = "mock_score"
        self.score = score
        self._map = None
        self._conf = None
        if with_map:
            anomaly = np.zeros((64, 64), dtype=np.float32)
            anomaly[20:40, 20:40] = score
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


def test_deep_local_hint_uses_actual_candidates(tmp_path):
    path = tmp_path / "x.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    fsm = ForensicStateMachine(
        _Scripted([CALL_TRUFOR, DEEP_FAKE]),
        {"probe_dino_expert": _Expert("probe_dino_expert", 0.2),
         "trufor_expert": _Expert("trufor_expert", 0.9, with_map=True)},
        logger=SessionLogger(sft_dir=str(tmp_path / "traces")),
        request_mode="deep",
        last_check=False,
    )
    result = fsm.run(str(path), "Fake")
    notes = [turn["value"] for turn in result["conversation"]
             if turn["from"] == "user" and "深判局部证据提示" in turn["value"]]
    assert len(notes) == 1
    note = notes[0]
    # §14.197: the token carries numbers/bboxes; the note points to it and
    # gives a conditional next-action instruction instead of duplicating all
    # candidate values or forcing a verdict alongside a possible call.
    assert "主要自有候选 c1" in note
    assert "响应分档" in note and "同区可靠性分档" in note
    assert "见上方 token" in note
    assert "本轮必须在 verdict 中明确回答" not in note
    assert "如果决定结案" in note and "继续调用仍可用且尚未测量的适用工具" in note
    visible = next(
        EvidenceTokenizer.model_visible(tok, request_mode="deep")
        for tok in result["evidence_chain"] if tok.get("call_id") == "trufor")
    assert visible["candidate_regions"][0]["bbox_normalized_1000"]
    assert visible["candidate_regions"][0]["reliability"] is not None
    assert result["final_verdict"]["verdict"] == "Fake"
    assert result["final_verdict"]["local_manipulation"] == "Tampered"
    assert result["final_verdict"]["whole_image_generation"] == "Fake"
    hints = result["final_verdict"]["deep_local_evidence_hints"]
    assert hints and hints[0]["candidate_id"] == "c1"
    assert hints[0]["reliability"] is not None


def test_review_candidate_hint_is_merged_into_one_deep_note(tmp_path, monkeypatch):
    import state_machine.controller as controller_module

    def fake_followup(candidates, previous, checks):
        return {
            "reason": "local_candidate_after_last_check",
            "candidate_ids": ["c2"],
            "candidates": [{
                "candidate_id": "c2",
                "bbox_normalized_1000": [100, 200, 300, 400],
                "sources": ["pim"],
                "mean_response": 0.71,
                "reliability": 0.62,
            }],
            "last_check_kinds": ["coverage_review"],
        }

    monkeypatch.setattr(controller_module, "_candidate_followup_hint",
                        fake_followup)
    path = tmp_path / "z.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    fsm = ForensicStateMachine(
        _Scripted([CALL_TRUFOR, DEEP_FAKE]),
        {"probe_dino_expert": _Expert("probe_dino_expert", 0.2),
         "trufor_expert": _Expert("trufor_expert", 0.9, with_map=True)},
        logger=SessionLogger(sft_dir=str(tmp_path / "traces_merge")),
        request_mode="deep",
        last_check=True,
    )
    result = fsm.run(str(path), "Fake")
    user_texts = [turn["value"] for turn in result["conversation"]
                  if turn["from"] == "user"]
    assert sum("深判局部证据提示" in text for text in user_texts) == 1
    assert not any("复核后候选核对提示" in text for text in user_texts)
    note = next(text for text in user_texts if "深判局部证据提示" in text)
    assert "复核后新增/更新候选" in note and "c2" in note
    assert "数值与位置见上方 token" in note
    assert "100, 200, 300, 400" not in note
    hints = result["final_verdict"]["deep_local_evidence_hints"]
    assert hints[0]["followup_candidate_ids"] == ["c2"]
    assert result["final_verdict"]["candidate_followup_hints"]


def test_review_candidate_matching_main_is_not_repeated(
        tmp_path, monkeypatch):
    import state_machine.controller as controller_module

    def fake_followup(candidates, previous, checks):
        first = candidates[0]
        return {
            "reason": "local_candidate_after_last_check",
            "candidate_ids": [first["candidate_id"]],
            "candidates": [{
                "candidate_id": first["candidate_id"],
                "bbox_normalized_1000": first["bbox_normalized_1000"],
                "sources": first.get("sources"),
                "mean_response": first.get("mean_response"),
                "reliability": first.get("reliability"),
            }],
            "last_check_kinds": ["coverage_review"],
        }

    monkeypatch.setattr(controller_module, "_candidate_followup_hint",
                        fake_followup)
    path = tmp_path / "same.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    fsm = ForensicStateMachine(
        _Scripted([CALL_TRUFOR, DEEP_FAKE]),
        {"probe_dino_expert": _Expert("probe_dino_expert", 0.2),
         "trufor_expert": _Expert("trufor_expert", 0.9, with_map=True)},
        logger=SessionLogger(sft_dir=str(tmp_path / "traces_same")),
        request_mode="deep",
        last_check=True,
    )
    result = fsm.run(str(path), "Fake")
    user_texts = [turn["value"] for turn in result["conversation"]
                  if turn["from"] == "user"]
    assert sum("深判局部证据提示" in text for text in user_texts) == 1
    assert not any("复核后候选核对提示" in text for text in user_texts)
    note = next(text for text in user_texts if "深判局部证据提示" in text)
    assert "本次为复核后返回，主要候选同上" in note
    assert "复核后新增/更新候选" not in note
    assert "100, 200" not in note and "完整数值、bbox" in note
    hints = result["final_verdict"]["deep_local_evidence_hints"]
    assert hints[0]["followup_candidate_ids"] == [hints[0]["candidate_id"]]


def test_deep_hint_is_not_attached_to_fast_mode(tmp_path):
    path = tmp_path / "y.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    fsm = ForensicStateMachine(
        _Scripted([CALL_TRUFOR, DEEP_FAKE]),
        {"probe_dino_expert": _Expert("probe_dino_expert", 0.2),
         "trufor_expert": _Expert("trufor_expert", 0.9, with_map=True)},
        logger=SessionLogger(sft_dir=str(tmp_path / "traces_fast")),
        request_mode="fast",
        last_check=False,
    )
    result = fsm.run(str(path), "Fake")
    assert not any("深判局部证据提示" in turn["value"]
                   for turn in result["conversation"]
                   if turn["from"] == "user")


def _run_two_local(tmp_path, trufor_score, pim_score):
    path = tmp_path / "two-local.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    fsm = ForensicStateMachine(
        _Scripted([CALL_TRUFOR, CALL_PIM, DEEP_FAKE]),
        {"probe_dino_expert": _Expert("probe_dino_expert", 0.2),
         "trufor_expert": _Expert("trufor_expert", trufor_score, with_map=True),
         "pim_expert": _Expert("pim_expert", pim_score, with_map=True)},
        logger=SessionLogger(sft_dir=str(tmp_path / "traces-two-local")),
        request_mode="deep",
        last_check=False,
    )
    result = fsm.run(str(path), "Fake")
    notes = [turn["value"] for turn in result["conversation"]
             if turn["from"] == "user" and "深判局部证据提示" in turn["value"]]
    return result, notes


def test_pim_without_own_candidate_is_not_called_a_pim_confirmation(tmp_path):
    _, notes = _run_two_local(tmp_path, 0.9, 0.2)
    pim_note = next(note for note in notes if "本次 `pim`" in note)
    assert "PIM 未在该区域提供佐证" in pim_note
    assert "已有 TruFor 证据仍按其区域响应和同区可靠性判断" in pim_note
    assert "其他专家候选只能作为参考" not in pim_note
    assert "本次 `pim` 返回主要候选" not in pim_note
    assert "TruFor" in pim_note and "见 token 的 per_source" in pim_note


def test_pim_overlap_is_described_only_when_hotspots_intersect(tmp_path):
    _, notes = _run_two_local(tmp_path, 0.9, 0.9)
    pim_note = next(note for note in notes if "本次 `pim`" in note)
    assert "本证据含其他专家候选或跨专家空间关系" in pim_note
    assert "spatial_evidence" in pim_note
    assert "未合并不等于无交集" in pim_note
    assert "存在交集也不直接等于确认同一编辑事实" in pim_note
