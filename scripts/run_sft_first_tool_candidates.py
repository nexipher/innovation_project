#!/usr/bin/env python3
"""Execute the fast-mode first-tool SFT candidate turns with real experts.

The assistant turns are scripted candidate text, not Qwen output.  PROBE and
TruFor are the real adapters; the controller is the unchanged fast-mode
controller with fast_first_look=False.  Ground truth and masks are stored only
in the review record, never in the assistant text.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))

OUT = ROOT / "sft_data/sft_first_tool_20261201"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    out = args.out.resolve()
    if (out / "records.json").exists():
        raise SystemExit(f"records already exist: {out}")
    if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("GPU 未授权：设置 FORENSIC_ALLOW_GPU=1")
    os.environ.setdefault(
        "PROBE_WEIGHTS",
        "/root/autodl-tmp/third_party/probe/DINOv2_best_model_step_34999.pth")
    os.environ.setdefault("TRUFOR_HOME", "/root/autodl-tmp/third_party/TruFor")
    os.environ.setdefault("TRUFOR_PYTHON", "/root/miniconda3/bin/python")
    os.environ.setdefault("NO_ALBUMENTATIONS_UPDATE", "1")
    (out / "traces").mkdir(parents=True, exist_ok=True)
    os.environ["TRUFOR_RESULTS"] = str(out / "trufor_raw")

    from experts.probe_dino import ProbeDinoExpert
    from experts.trufor import TruForExpert
    from mllm.message_builder import build_forensic_prompt
    from mllm.scripted_candidate import ScriptedCandidateMLLM
    from state_machine.controller import ForensicStateMachine
    from utils.logger import SessionLogger

    manifest = _load(out / "manifest.json")
    scripts = {row["sample_id"]: row for row in _load(out / "candidate_scripts.json")["samples"]}
    system_prompt = build_forensic_prompt(
        ("probe", "trufor"), request_mode="fast", fast_first_look=False)
    experts = {
        "probe_dino_expert": ProbeDinoExpert(device="cuda"),
        "trufor_expert": TruForExpert(device="cuda"),
    }
    for name, expert in experts.items():
        reason = expert.unavailable_reason()
        if reason:
            raise SystemExit(f"{name} unavailable: {reason}")

    records = []
    for index, sample in enumerate(manifest["samples"], 1):
        sid = sample["sample_id"]
        script = scripts[sid]
        logger = SessionLogger(sft_dir=str(out / "traces"))
        client = ScriptedCandidateMLLM(script["outputs"], system_prompt,
                                       call_order=script["call_order"])
        fsm = ForensicStateMachine(client, experts, logger=logger,
                                   request_mode="fast", fast_real_guard=False)
        started = time.perf_counter()
        result = fsm.run(str(ROOT / sample["path"]),
                         ground_truth=sample["ground_truth"])
        elapsed = round(time.perf_counter() - started, 2)
        trace_path = Path(result["sft_data_path"]).resolve()
        trace = _load(trace_path)
        verdict = result.get("final_verdict") or {}
        chain = result.get("evidence_chain") or []
        first_gpt = next((turn.get("value") or "" for turn in trace.get("conversations", [])
                          if turn.get("from") == "gpt"), "")
        scores = {}
        for token in chain:
            cid = token.get("call_id") or token.get("source")
            if cid and isinstance(token.get("raw_metric"), (int, float)):
                scores[cid] = token["raw_metric"]
        if len(chain) != len(script["call_order"]):
            raise SystemExit(f"{sid}: calls {len(chain)} != {len(script['call_order'])}")
        if result.get("halting_reason") != "model_concluded":
            raise SystemExit(f"{sid}: halting {result.get('halting_reason')}")
        if verdict.get("verdict") != script["final_verdict"]:
            raise SystemExit(f"{sid}: verdict {verdict.get('verdict')} != {script['final_verdict']}")
        if (trace.get("metadata") or {}).get("failed_experts"):
            raise SystemExit(f"{sid}: failed experts: {(trace.get('metadata') or {}).get('failed_experts')}")
        record = {
            **sample,
            "record_schema": "sft_first_tool_candidate/1",
            "status": "completed",
            "trajectory_id": result["session_id"],
            "trace_path": str(trace_path.relative_to(ROOT)),
            "elapsed_s": elapsed,
            "final_verdict": verdict.get("verdict"),
            "report": verdict.get("report"),
            "image_path": sample["path"],
            "source_image": sample.get("source_path"),
            "expert_calls": result.get("expert_call_count"),
            "model_turns": result.get("model_turn_count"),
            "halting_reason": result.get("halting_reason"),
            "executed_order": [t.get("call_id") or t.get("source") for t in chain],
            "probe_score": scores.get("probe"),
            "trufor_score": scores.get("trufor"),
            "first_assistant": first_gpt,
            "first_action_is_local": (script["call_order"][0] == "trufor"),
            "first_action_is_global": (script["call_order"][0] == "probe"),
            "target_matches_record": True,
        }
        records.append(record)
        print(f"[{index}/{len(manifest['samples'])}] {sid} "
              f"verdict={record['final_verdict']} calls={record['executed_order']} "
              f"{elapsed:.1f}s", flush=True)
    (out / "records.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    fields = ["sample_id", "training_class", "source_id", "ground_truth",
              "first_tool", "call_order", "executed_order", "final_verdict",
              "probe_score", "trufor_score", "expert_calls", "model_turns",
              "elapsed_s", "path", "mask_path", "trace_path"]
    with (out / "per_sample.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in records:
            writer.writerow({key: (json.dumps(row.get(key), ensure_ascii=False)
                                   if isinstance(row.get(key), list) else row.get(key))
                             for key in fields})
    (out / "run_meta.json").write_text(json.dumps({
        "schema": "sft_first_tool_run/1",
        "started_at": datetime.now().isoformat(timespec="seconds"),
        "model": "none (scripted candidate turns)",
        "request_mode": "fast",
        "fast_first_look": False,
        "tools": ["probe", "trufor"],
        "n": len(records),
        "errors": 0,
        "trufor_results": str((out / "trufor_raw").relative_to(ROOT)),
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"done: {out}")


if __name__ == "__main__":
    main()
