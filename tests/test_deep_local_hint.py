"""Deep-local candidate hint after a local expert return."""

from __future__ import annotations

import json

import numpy as np
import pytest
from PIL import Image

from experts.base import BaseExpert, ExpertResult
from state_machine.controller import ForensicStateMachine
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
    assert "主要候选" in note and "c1" in note
    assert "bbox" in note and "同区可靠性" in note
    assert "分档只解释专家证据" in note
    assert "候选由你结合原图" in note
    assert "不要用全图其他" in note
    assert "区域边界" in note
    assert "整物体" in note
    assert "外扩 25%" in note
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
    assert "复核后新增/更新候选" in note
    assert "c2" in note and "100, 200, 300, 400" in note
    assert "候选只是证据引用，不是标签" in note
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
    assert note.count("本次 `trufor` 返回主要候选") == 1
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
    assert "TruFor" in pim_note and "bbox" in pim_note


def test_pim_overlap_is_described_only_when_hotspots_intersect(tmp_path):
    _, notes = _run_two_local(tmp_path, 0.9, 0.9)
    pim_note = next(note for note in notes if "本次 `pim`" in note)
    assert "两位专家的自有热区实际相交" in pim_note
    assert "mask IoU" in pim_note
    assert "可作为同区响应" in pim_note


CALL_PROBE = ("<planning>\nSuspected Region: none\n</planning>\n"
              "<call_probe></call_probe>")
PROBE_ONLY_UNCERTAIN = (
    '<reasoning>PROBE 已返回总体测量；局部编辑尚未调查。</reasoning>\n'
    '<verdict>{"verdict": "Fake", "local_manipulation": "Uncertain", '
    '"suspicious_regions": [], "certainty": "Medium", '
    '"primary_evidence": ["probe_dino_expert"], '
    '"report": "总体证据支持 Fake；局部尚未调查。"}</verdict>')


def test_local_investigation_review_is_state_driven_and_deduped(tmp_path):
    path = tmp_path / "probe-only.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    fsm = ForensicStateMachine(
        _Scripted([CALL_PROBE, PROBE_ONLY_UNCERTAIN, PROBE_ONLY_UNCERTAIN]),
        {"probe_dino_expert": _Expert("probe_dino_expert", 0.9),
         "trufor_expert": _Expert("trufor_expert", 0.9, with_map=True)},
        logger=SessionLogger(sft_dir=str(tmp_path / "traces_local_review")),
        request_mode="deep",
        last_check=True,
    )
    result = fsm.run(str(path), "Fake")
    notes = [turn["value"] for turn in result["conversation"]
             if turn["from"] == "user" and "深判结案复核" in turn["value"]]
    assert len(notes) == 1
    assert "两个独立调查目标" in notes[0]
    assert "局部问题没有任何有效测量" in notes[0]
    assert "trufor" in notes[0]
    assert result["final_verdict"]["local_manipulation"] == "Uncertain"
    checks = result["final_verdict"]["last_check_checks"]
    assert [row["kind"] for row in checks].count("closure_review") == 1
