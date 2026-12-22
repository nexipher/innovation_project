#!/usr/bin/env python3
"""§14.169 offline replay of historical conflict outputs through a chosen code root.

This is a scripted-controller replay, not new model inference.  It feeds the
historical §14.152 conflict raw output (or a normal legal verdict for the
already-legal sample) and the historical §14.154 corrected output through the
selected controller implementation to verify the final-label conflict path.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--code-root", required=True)
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    code_root = Path(args.code_root).resolve()
    sys.path.insert(0, str(code_root))
    from experts.base import BaseExpert, ExpertResult
    from state_machine.controller import ForensicStateMachine
    from utils.logger import SessionLogger

    class MockTruFor(BaseExpert):
        counter_explanation = ""
        source_name = "trufor_expert"
        evidence_name = "mock_score"

        def analyze(self, img_patch):
            return ExpertResult(
                evidence_name=self.evidence_name, region="full_image",
                phenomenon="mock score 0.90.", reasoning="deterministic mock.",
                strength=0.9, source=self.source_name, support="AI-generated",
                interpretation_text="mock.", raw_metric=0.9)

        def delivered_maps(self):
            anomaly = np.zeros((64, 64), dtype=np.float32)
            anomaly[20:40, 20:40] = 0.9
            conf = np.full((64, 64), 0.8, dtype=np.float32)
            return {"map": anomaly, "conf": conf}

    class MockProbe(BaseExpert):
        counter_explanation = ""
        source_name = "probe_dino_expert"
        evidence_name = "mock_score"

        def analyze(self, img_patch):
            return ExpertResult(
                evidence_name=self.evidence_name, region="full_image",
                phenomenon="mock score 0.20.", reasoning="deterministic mock.",
                strength=0.2, source=self.source_name, support="Real",
                interpretation_text="mock.", raw_metric=0.2)

    class Scripted:
        def __init__(self, responses):
            self._responses = list(responses)
            self._i = 0

        def generate(self, image_path, history):
            value = self._responses[min(self._i, len(self._responses) - 1)]
            self._i += 1
            return value

        def reset(self):
            self._i = 0

        @property
        def name(self):
            return "scripted"

        @property
        def mode(self):
            return "scripted"

    CALL_TRUFOR = (
        "<planning>\nSuspected Region: none\n</planning>\n"
        "<call_trufor></call_trufor>")
    data = json.loads(Path(args.inputs).read_text(encoding="utf-8"))["samples"]
    results = {}
    tmp = Path(tempfile.mkdtemp(prefix="replay14169_"))
    image_path = tmp / "replay.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(image_path)
    for sid, item in data.items():
        old_output = item.get("old_conflict_output")
        corrected = item.get("new_corrected_output")
        if old_output and "local_manipulation" in old_output:
            # Five conflicting formal verdicts: turn 2..6 (with MAX_MODEL_TURNS=6).
            responses = [CALL_TRUFOR] + [old_output] * 5 + [corrected]
            replay_mode = "historical_conflict_output_x5_then_historical_correction"
        else:
            responses = [CALL_TRUFOR, corrected]
            replay_mode = "historical_legal_verdict_normal_pass"
        fsm = ForensicStateMachine(
            Scripted(responses),
            {"probe_dino_expert": MockProbe(), "trufor_expert": MockTruFor()},
            logger=SessionLogger(sft_dir=str(tmp / "traces")),
            request_mode="deep", last_check=True, candidate_exclusion=True)
        result = fsm.run(str(image_path), "Fake")
        fv = result.get("final_verdict") or {}
        vv = fv.get("verdict_validation") or {}
        extra = vv.get("extra_final_only") or {}
        feedbacks = [t["value"] for t in result.get("conversation", [])
                     if t.get("from") == "user"
                     and "最终裁决一致性校验" in str(t.get("value", ""))]
        results[sid] = {
            "replay_mode": replay_mode,
            "verdict": fv.get("verdict"),
            "local_manipulation": fv.get("local_manipulation"),
            "verdict_status": fv.get("verdict_status"),
            "verdict_validation_status": vv.get("status"),
            "verdict_validation_failed": fv.get("verdict_validation_failed"),
            "trigger_reason": vv.get("trigger_reason"),
            "extra_final_only_used": extra.get("used"),
            "extra_final_only_status": extra.get("status"),
            "extra_final_only_failure_reason": extra.get("failure_reason"),
            "extra_final_only": extra,
            "model_turn_count": result.get("model_turn_count"),
            "expert_call_count": result.get("expert_call_count"),
            "turn_accounting": fv.get("turn_accounting"),
            "validation_feedback_messages_n": len(feedbacks),
            "feedback_has_four_points": bool(feedbacks and "整图生成或局部篡改任一成立" in feedbacks[0]),
            "validation_checks": vv.get("checks"),
            "last_check_checks": fv.get("last_check_checks"),
            "conversation_events": [
                {"from": turn.get("from"),
                 "kind": ("system_note" if str(turn.get("value", "")).startswith("[System:")
                          else "model_output" if turn.get("from") == "gpt" else "evidence_or_user"),
                 "excerpt": str(turn.get("value", ""))[:220]}
                for turn in result.get("conversation", []) if turn.get("from") in ("gpt", "user")],
            "local_downgrade_audit": vv.get("local_downgrade_audit"),
            "synthesis_status": (fv.get("independent_synthesis") or {}).get("status"),
            "synthesis_note": "scripted replay client does not implement independent synthesis interface; validation path only",
        }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "schema": "historical_validation_replay_14169/1",
        "kind": "offline_scripted_replay_not_real_inference",
        "code_root": str(code_root),
        "note": "No model inference; scripted controller replay with mock local expert and historical raw outputs.",
        "results": results,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "code_root": str(code_root), "results": {
        k: {q: v[q] for q in ("verdict", "local_manipulation",
                              "verdict_validation_status",
                              "verdict_validation_failed",
                              "extra_final_only_used",
                              "extra_final_only_status",
                              "model_turn_count", "expert_call_count",
                              "validation_feedback_messages_n")}
        for k, v in results.items()}}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
