#!/usr/bin/env python3
"""Replay a small deep-mode SFT candidate batch with real PROBE/TruFor/PIM.

The assistant text is scripted; experts, evidence tokens, artifact panels and
controller checks are the real runtime.  Ground truth and masks stay in the
record/report only and are never passed to the assistant.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))


def _write(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def _compact(token: dict) -> dict:
    return {
        "evidence_id": token.get("evidence_id"),
        "expert": token.get("expert") or token.get("source"),
        "measurement": token.get("measurement") or token.get("evidence_name"),
        "status": token.get("status", "measured"),
        "scope": token.get("scope") or token.get("measurement_scope"),
        "strength": token.get("strength"),
        "raw_metric": token.get("raw_metric"),
        "score_available": token.get("score_available"),
        "map_stats": token.get("map_stats"),
        "region_pixels": token.get("region_pixels"),
        "visual_artifacts": token.get("visual_artifacts"),
        "model_image_layout": token.get("model_image_layout"),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--device", default="cuda")
    args = parser.parse_args()
    if args.device.startswith("cuda") and os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("GPU 未授权：设置 FORENSIC_ALLOW_GPU=1")

    os.environ.setdefault(
        "PROBE_WEIGHTS",
        "/root/autodl-tmp/third_party/probe/DINOv2_best_model_step_34999.pth")
    os.environ.setdefault("TRUFOR_HOME", "/root/autodl-tmp/third_party/TruFor")
    os.environ.setdefault("TRUFOR_PYTHON", "/root/miniconda3/bin/python")
    os.environ.setdefault("NO_ALBUMENTATIONS_UPDATE", "1")
    os.environ.setdefault("PIM_WEIGHTS",
                          "/root/autodl-tmp/third_party/pim/weights/ckpt.pth")
    os.environ.setdefault("PIM_HOME",
                          "/root/autodl-tmp/third_party/pim/repo")
    os.environ.setdefault(
        "PIM_VENV_SITE",
        "/root/autodl-tmp/third_party/pim/venv/lib/python3.12/site-packages")

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / "traces").mkdir(exist_ok=True)
    os.environ.setdefault("TRUFOR_RESULTS", str(out / "trufor_raw"))
    os.environ.setdefault("PIM_RESULTS", str(out / "pim_raw"))

    from experts.pim import PIMExpert
    from experts.probe_dino import ProbeDinoExpert
    from experts.trufor import TruForExpert
    from mllm.message_builder import build_forensic_prompt
    from mllm.scripted_candidate import ScriptedCandidateMLLM
    from state_machine.controller import ForensicStateMachine
    from utils.logger import SessionLogger

    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    scripts = json.loads((out / "candidate_scripts.json").read_text(encoding="utf-8"))
    script_by_id = {row["sample_id"]: row for row in scripts["samples"]}
    manifest_by_id = {row["sample_id"]: row for row in manifest["samples"]}
    missing = set(script_by_id) - set(manifest_by_id)
    if missing:
        raise SystemExit(f"scripts without manifest samples: {sorted(missing)}")
    run_samples = [row for row in manifest["samples"]
                   if row["sample_id"] in script_by_id]
    skipped = [row["sample_id"] for row in manifest["samples"]
               if row["sample_id"] not in script_by_id]

    experts = {
        "probe_dino_expert": ProbeDinoExpert(device=args.device),
        "trufor_expert": TruForExpert(device=args.device),
        "pim_expert": PIMExpert(device=args.device),
    }
    for name, expert in experts.items():
        reason = expert.unavailable_reason()
        if reason:
            raise SystemExit(f"{name} unavailable: {reason}")
    system_prompt = build_forensic_prompt(
        ("probe", "trufor", "pim"), request_mode="deep",
        first_look=False)

    records, failures = [], []
    started = time.time()
    for index, sample in enumerate(run_samples, 1):
        sid = sample["sample_id"]
        script = script_by_id[sid]
        logger = SessionLogger(sft_dir=str(out / "traces"))
        client = ScriptedCandidateMLLM(
            script["outputs"], system_prompt, call_order=script["call_order"])
        fsm = ForensicStateMachine(
            client, experts, logger=logger, request_mode="deep", last_check=False)
        t0 = time.perf_counter()
        try:
            result = fsm.run(str(ROOT / sample["path"]),
                             ground_truth=sample["ground_truth"])
            elapsed = time.perf_counter() - t0
            trace_path = Path(result["sft_data_path"])
            trace = json.loads(trace_path.read_text(encoding="utf-8"))
            verdict = result.get("final_verdict") or {}
            meta = trace.get("metadata") or {}
            target = script["verdict"]
            if len(result.get("evidence_chain") or []) != len(script["call_order"]):
                raise RuntimeError(
                    f"expected {len(script['call_order'])} evidence tokens, got "
                    f"{len(result.get('evidence_chain') or [])}")
            if result.get("halting_reason") != "model_concluded":
                raise RuntimeError(f"session did not conclude: {result.get('halting_reason')}")
            for key in ("verdict", "whole_image_generation", "local_manipulation"):
                if verdict.get(key) != target.get(key):
                    raise RuntimeError(
                        f"record {key}={verdict.get(key)!r} != target {target.get(key)!r}")
            if meta.get("failed_experts") or meta.get("failed_tool_calls"):
                raise RuntimeError(f"expert failure: {meta.get('failed_experts')} "
                                   f"{meta.get('failed_tool_calls')}")
            first_planning = ""
            for turn in trace.get("conversations", []):
                if turn.get("from") in ("gpt", "assistant"):
                    first_planning = turn.get("value", "")
                    break
            evidence = [_compact(token)
                        for token in (result.get("evidence_chain") or [])]
            pim_token = next((tok for tok in evidence
                              if tok["expert"] in ("pim", "pim_expert")), None)
            record = {
                "index": index,
                "record_schema": "deep_local_sft_candidate/1",
                "sample_id": sid,
                "short_id": sample.get("short_id"),
                "category": sample.get("category"),
                "role": sample.get("role"),
                "split": sample.get("split"),
                "path": sample.get("path"),
                "source_path": sample.get("source_path"),
                "mask_path": sample.get("mask_path"),
                "ground_truth": sample.get("ground_truth"),
                "task_truth": sample.get("task_truth"),
                "selection_note": sample.get("selection_note"),
                "screening_review_only": sample.get("screening_review_only"),
                "assistant_source": "scripted candidate writer; real experts through controller",
                "call_order": script["call_order"],
                "executed_calls": [tok["expert"] for tok in evidence],
                "target_verdict": target,
                "target_matches_record": True,
                "final_verdict": verdict.get("verdict"),
                "whole_image_generation": verdict.get("whole_image_generation"),
                "local_manipulation": verdict.get("local_manipulation"),
                "certainty": verdict.get("certainty"),
                "suspicious_regions": verdict.get("suspicious_regions"),
                "primary_evidence": verdict.get("primary_evidence"),
                "synthesis": verdict.get("synthesis"),
                "report": verdict.get("report"),
                "evidence": evidence,
                "pim_called": pim_token is not None,
                "pim_map_stats": (pim_token or {}).get("map_stats"),
                "pim_artifacts": (pim_token or {}).get("visual_artifacts"),
                "local_followup_hints": meta.get("local_followup_hints") or [],
                "coverage_check": verdict.get("coverage_check"),
                "certainty_check": verdict.get("certainty_check"),
                "evidence_check": verdict.get("evidence_check"),
                "expert_calls": result.get("expert_call_count"),
                "model_turns": result.get("model_turn_count"),
                "elapsed_s": round(elapsed, 2),
                "trajectory_path": str(trace_path.relative_to(ROOT)),
                "first_planning": first_planning,
                "review_note": ("Scripted assistant text; PROBE/TruFor/PIM and all "
                                "evidence tokens are real runtime output. Truth and "
                                "mask are review-only."),
            }
            records.append(record)
            print(f"[{index}/{len(run_samples)}] {sid} "
                  f"{record['final_verdict']}/{record['whole_image_generation']}/"
                  f"{record['local_manipulation']} calls={record['executed_calls']} "
                  f"{elapsed:.1f}s", flush=True)
        except Exception as exc:  # noqa: BLE001
            elapsed = time.perf_counter() - t0
            failure = {
                "index": index, "sample_id": sid,
                "error": f"{type(exc).__name__}: {exc}",
                "traceback": traceback.format_exc()[-6000:],
                "elapsed_s": round(elapsed, 2),
            }
            failures.append(failure)
            print(f"[{index}/{len(run_samples)}] {sid} FAILED: {failure['error']}",
                  flush=True)

    _write(out / "records.json", records)
    _write(out / "failures.json", failures)
    _write(out / "run_meta.json", {
        "schema": "deep_local_sft_candidates/1",
        "started_at": datetime.fromtimestamp(started).isoformat(timespec="seconds"),
        "finished_at": datetime.now().isoformat(timespec="seconds"),
        "model": "scripted candidate writer",
        "experts": ["probe", "trufor", "pim"],
        "request_mode": "deep",
        "first_look": False,
        "last_check": False,
        "n": len(records),
        "skipped_without_script": skipped,
        "failed": len(failures),
        "elapsed_s": round(time.time() - started, 1),
    })
    fields = ["index", "short_id", "sample_id", "category", "role",
              "ground_truth", "final_verdict", "whole_image_generation",
              "local_manipulation", "certainty", "call_order", "pim_called",
              "elapsed_s", "trajectory_path"]
    with (out / "candidate_list.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields,
                                extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        for row in records:
            out_row = dict(row)
            out_row["call_order"] = "→".join(row["executed_calls"])
            writer.writerow({key: out_row.get(key) for key in fields})
    print(f"done: {out} ({len(records)} records, {len(failures)} failures)")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
