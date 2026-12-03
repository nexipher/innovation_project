#!/usr/bin/env python3
"""Focused regressions for B7 stable candidate IDs and exclusion review."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from PIL import Image

from main import build_pipeline
from state_machine.candidate_regions import assign_stable_ids
from state_machine.controller import _candidate_exclusion_gap
from tests.test_controller import ScriptedMLLM
from utils.logger import SessionLogger

# Candidate lists copied from the B7 Columbia canong3_canonxt_sub_05
# PIM -> TruFor trace; the experiment trace itself stays on the B7 branch.
PREVIOUS = [
    {"candidate_id": "c1", "bbox_normalized_1000": [711, 277, 917, 964]},
    {"candidate_id": "c2", "bbox_normalized_1000": [722, 231, 731, 273]},
]
LATEST = [
    {"bbox_normalized_1000": [0, 0, 1000, 1000]},
    {"bbox_normalized_1000": [711, 277, 917, 964]},
    {"bbox_normalized_1000": [722, 231, 731, 273]},
]
CALL_TRUFOR = ("<planning>\nSuspected Region: none\n</planning>\n"
               "<call_trufor></call_trufor>")
MERGED = (
    '<reasoning>整图来源未定；PIM 尚未调用，能补足局部疑点。</reasoning>\n'
    '<verdict>'
    '{"verdict": "Uncertain", "whole_image_generation": "Uncertain", '
    '"local_manipulation": "Not tampered", "suspicious_regions": [], '
    '"certainty": null, "primary_evidence": [], '
    '"synthesis": "整图来源未定；局部暂判 Not tampered，PIM 尚未调用。", '
    '"report": "整图来源未定，PIM 尚未调用。"}'
    '</verdict>')


def check_stable_ids():
    assigned = assign_stable_ids(LATEST, PREVIOUS)
    print("Columbia canong3_canonxt_sub_05 PIM -> TruFor fixture")
    by_bbox = {tuple(item["bbox_normalized_1000"]): item["candidate_id"]
               for item in assigned}
    pim_bbox = (711, 277, 917, 964)
    tiny_bbox = (722, 231, 731, 273)
    full_bbox = (0, 0, 1000, 1000)
    assert by_bbox[pim_bbox] == "c1", by_bbox
    assert by_bbox[tiny_bbox] == "c2", by_bbox
    assert by_bbox[full_bbox] not in ("c1", "c2"), by_bbox
    assert len(set(by_bbox.values())) == 3, by_bbox
    local36 = assign_stable_ids(
        [{"bbox_normalized_1000": [0, 0, 1000, 1000]}],
        [{"candidate_id": "c1",
          "bbox_normalized_1000": [200, 200, 800, 800],
          "area_fraction": 0.36}])
    assert local36[0]["candidate_id"] != "c1", local36
    print("PASS stable IDs:", by_bbox)
    print("PASS 36% local bbox -> full-frame new ID:", local36[0]["candidate_id"])


def check_exclusion_contrast():
    candidates = [{
        "candidate_id": "c1",
        "bbox_normalized_1000": [100, 100, 300, 300],
        "sources": ["trufor"],
        "reliability": 0.91,
    }]
    missing = _candidate_exclusion_gap("局部没有编辑。", candidates)
    only_id = _candidate_exclusion_gap("已查看 c1，局部无编辑。", candidates)
    coincidental = _candidate_exclusion_gap(
        "分数 0.100、0.100、0.300、0.300，局部无编辑。", candidates)
    explained = _candidate_exclusion_gap(
        "c1 的 [100,100,300,300] 对应自然边缘和压缩纹理，已排除。",
        candidates)
    bbox_explained = _candidate_exclusion_gap(
        "区域 [100,100,300,300] 的水印和自然边缘已排除。", candidates)
    assert missing and missing["candidate_ids"] == ["c1"], missing
    assert only_id and only_id["candidate_ids"] == ["c1"], only_id
    assert coincidental and coincidental["candidate_ids"] == ["c1"], coincidental
    assert explained is None, explained
    assert bbox_explained is None, bbox_explained
    print("PASS exclusion contrast: missing/ID-only/coincidental=triggered; "
          "same-region explanation=skipped")


def check_merged_feedback():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "merged.png"
        Image.new("RGB", (128, 128), (20, 40, 60)).save(path)
        fsm = build_pipeline("mock", tools=("probe", "trufor", "pim"),
                             request_mode="deep", last_check=True)
        fsm._mllm = ScriptedMLLM([CALL_TRUFOR, MERGED, MERGED])
        fsm._logger = SessionLogger(sft_dir=str(Path(tmp) / "traces"))
        result = fsm.run(str(path), "Real")
        notes = [turn["value"] for turn in result["conversation"]
                 if turn["from"] == "user"
                 and "同一份结案的复核意见" in turn["value"]]
        assert len(notes) == 1, notes
        assert "候选复核" in notes[0], notes[0]
        assert "结案补测复核" in notes[0], notes[0]
        kinds = [row["kind"]
                 for row in result["final_verdict"]["last_check_checks"]]
        assert "candidate_exclusion" in kinds, kinds
        assert "closing_gap" in kinds, kinds
        assert all(row["after_check"] == "concluded_without_new_measurement"
                   for row in result["final_verdict"]["last_check_checks"])
        print("PASS merged feedback:", kinds)


if __name__ == "__main__":
    check_stable_ids()
    check_exclusion_contrast()
    check_merged_feedback()
