#!/usr/bin/env python3
"""Regression for a local candidate returned after a LAST CHECK retest."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from PIL import Image

from main import build_pipeline
from state_machine.evidence_tokenizer import EvidenceTokenizer
from tests.test_controller import ScriptedMLLM
from utils.logger import SessionLogger

CALL_PROBE = ("<planning>\nSuspected Region: none\n</planning>\n"
              "<call_probe></call_probe>")
CALL_TRUFOR = ("<planning>\nSuspected Region: none\n</planning>\n"
               "<call_trufor></call_trufor>")
NOT_TAMPERED = (
    '<reasoning>局部没有编辑。</reasoning>\n<verdict>'
    '{"verdict": "Real", "whole_image_generation": "Real", '
    '"local_manipulation": "Not tampered", "suspicious_regions": [], '
    '"certainty": "High", "primary_evidence": [], '
    '"synthesis": "整图真实，局部无编辑。", "report": "局部无编辑。"}'
    '</verdict>')


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "review_then_candidate.png"
        Image.new("RGB", (128, 128), (20, 40, 60)).save(path)
        fsm = build_pipeline("mock", tools=("probe", "trufor", "pim"),
                             request_mode="deep", last_check=True)
        fsm._mllm = ScriptedMLLM([
            CALL_PROBE,
            NOT_TAMPERED,       # local Not without a local measurement
            CALL_TRUFOR,        # LAST CHECK asks for a retest
            NOT_TAMPERED,       # the retest returns candidates
        ])
        fsm._logger = SessionLogger(sft_dir=str(Path(tmp) / "traces"))
        result = fsm.run(str(path), "Real")

    trufor = next(row for row in result["evidence_chain"]
                  if row["source"] == "trufor_expert")
    hint = trufor.get("candidate_followup_hint")
    assert hint, "candidate follow-up hint was not attached to TruFor evidence"
    assert hint["candidate_ids"] == ["c1"], hint
    visible = EvidenceTokenizer.model_visible(trufor)
    assert visible["candidate_followup_hint"]["candidate_ids"] == ["c1"]
    notes = [turn["value"] for turn in result["conversation"]
             if turn.get("from") == "user"
             and "复核后候选核对提示" in turn["value"]]
    assert len(notes) == 1 and "c1" in notes[0], notes
    checks = result["final_verdict"]["last_check_checks"]
    assert [row["kind"] for row in checks] == ["coverage_review"], checks
    assert not any(row.get("kind") == "candidate_exclusion" for row in checks)
    assert result["final_verdict"]["candidate_followup_hints"][0][
        "candidate_ids"] == ["c1"]
    print("PASS review -> local return -> candidate hint")
    print("PASS only one independent LAST CHECK; hint is evidence-attached")
    print("PASS candidate IDs visible in token and trace")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
