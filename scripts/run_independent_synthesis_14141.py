#!/usr/bin/env python3
"""§14.141: run formal deep review with independent post-verdict synthesis.

Investigation configuration is the §14.139 formal Base: Qwen3-VL-8B-Instruct
Base (pinned revision), BF16, greedy, non-thinking, max_new_tokens=2048,
FIRST LOOK=false, LAST CHECK=true, candidate_exclusion=true, PROBE/TruFor/PIM,
anonymous evidence paths, baseline60 expert cache.  The independent synthesis
stage runs after the frozen verdict and uses max_new_tokens=1024, no parser
protocol/retry loop, and separate timing/token logs.
"""
from __future__ import annotations

import argparse
import gc
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _release() -> None:
    gc.collect()
    try:
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:  # noqa: BLE001
        pass


def _cmd(args: list[str]) -> str:
    try:
        return subprocess.run(args, cwd=ROOT, capture_output=True, text=True,
                              timeout=30).stdout.strip()
    except Exception as exc:  # noqa: BLE001
        return f"error: {exc}"


def _env_info() -> dict:
    info = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "git_commit": _cmd(["git", "rev-parse", "HEAD"]),
        "git_branch": _cmd(["git", "rev-parse", "--abbrev-ref", "HEAD"]),
        "gpu": _cmd(["nvidia-smi",
                     "--query-gpu=name,memory.total,memory.free,memory.used",
                     "--format=csv,noheader"]),
    }
    try:
        import torch
        info.update({
            "torch": torch.__version__,
            "cuda": torch.version.cuda,
            "cuda_available": bool(torch.cuda.is_available()),
            "cuda_device_count": int(torch.cuda.device_count()),
            "cudnn": int(torch.backends.cudnn.version() or 0),
        })
    except Exception as exc:  # noqa: BLE001
        info["torch_error"] = str(exc)
    for module, key in (("transformers", "transformers"),
                        ("PIL", "pillow"), ("cv2", "opencv")):
        try:
            info[key] = __import__(module).__version__
        except Exception:
            pass
    return info


def _tool_name(token: dict) -> str:
    cid = token.get("call_id") or token.get("source")
    if cid in ("probe_dino_expert", "probe"):
        return "probe"
    if cid in ("trufor_expert", "trufor"):
        return "trufor"
    if cid in ("pim_expert", "pim"):
        return "pim"
    return str(cid)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cache-dir", type=Path, required=True)
    parser.add_argument("--arm", default="deep_independent_synthesis_14141_12")
    args = parser.parse_args()
    if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("GPU 未授权：设置 FORENSIC_ALLOW_GPU=1")

    os.environ.setdefault(
        "PROBE_WEIGHTS",
        "/root/autodl-tmp/third_party/probe/DINOv2_best_model_step_34999.pth")
    os.environ.setdefault("TRUFOR_HOME", "/root/autodl-tmp/third_party/TruFor")
    os.environ.setdefault("TRUFOR_PYTHON", "/root/miniconda3/bin/python")
    os.environ.setdefault("NO_ALBUMENTATIONS_UPDATE", "1")
    os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
    os.environ.setdefault("PIM_WEIGHTS",
                          "/root/autodl-tmp/third_party/pim/weights/ckpt.pth")
    os.environ.setdefault("PIM_HOME", "/root/autodl-tmp/third_party/pim/repo")
    os.environ.setdefault(
        "PIM_VENV_SITE",
        "/root/autodl-tmp/third_party/pim/venv/lib/python3.12/site-packages")
    cache = args.cache_dir.resolve()
    os.environ["TRUFOR_RESULTS"] = str(cache / "trufor_raw")
    os.environ["PIM_RESULTS"] = str(cache / "pim_raw")

    from mllm.message_builder import (
        INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT,
        build_forensic_prompt,
    )
    from state_machine.synthesis_report import SYNTHESIS_CONTEXT_VERSION
    from state_machine.investigation_state import (
        extract_investigation_record_fields,
    )
    from main import build_pipeline
    from utils.logger import SessionLogger

    payload = json.loads(args.samples.read_text(encoding="utf-8"))
    samples = payload["samples"]
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / "traces").mkdir(exist_ok=True)

    fsm = build_pipeline(
        "qwen", greedy=True, inference_mode="non-thinking",
        local_files_only=True, tools=("probe", "trufor", "pim"),
        request_mode="deep", first_look=False, fast_first_look=False,
        fast_real_guard=False, last_check=True, candidate_exclusion=True)
    system_prompt = build_forensic_prompt(
        ("probe", "trufor", "pim"), request_mode="deep", first_look=False)
    started_at = datetime.now().isoformat(timespec="seconds")
    records, failures = [], []
    (out / "records.jsonl").write_text("", encoding="utf-8")
    (out / "failures.jsonl").write_text("", encoding="utf-8")
    for index, sample in enumerate(samples, 1):
        logger = SessionLogger(sft_dir=str(out / "traces"))
        fsm._logger = logger
        sample_path = Path(sample["path"])
        image_path = (sample_path if sample_path.is_absolute()
                      else ROOT / sample_path)
        t0 = time.perf_counter()
        try:
            result = fsm.run(str(image_path), ground_truth=sample["label"])
            elapsed = round(time.perf_counter() - t0, 2)
            trace_path = Path(result["sft_data_path"]).resolve()
            trace = json.loads(trace_path.read_text(encoding="utf-8"))
            verdict = trace.get("final_verdict") or result.get(
                "final_verdict") or {}
            chain = result.get("evidence_chain") or []
            order, scores = [], {}
            pim_token = None
            for token in chain:
                tool = _tool_name(token)
                if tool:
                    order.append(tool)
                if isinstance(token.get("raw_metric"), (int, float)):
                    scores[tool] = token["raw_metric"]
                if tool == "pim":
                    pim_token = token
            meta = trace.get("metadata") or {}
            model_calls = meta.get("model_calls") or []
            gen_stats = [call.get("generation_stats") or {}
                         for call in model_calls]
            input_stats = [call.get("input_stats") or {}
                           for call in model_calls]
            audit = verdict.get("candidate_adoption_audit") or {}
            review_audit = verdict.get("review_action_permission_audit") or {}
            synthesis_record = verdict.get("independent_synthesis") or {}
            stage_timing = verdict.get("stage_timing") or {}
            frozen_fields = synthesis_record.get("frozen_fields") or {}
            synthesis_input = synthesis_record.get("actual_input") or {}
            synthesis_gen = synthesis_record.get("generation_stats") or {}
            synthesis_input_stats = synthesis_record.get("input_stats") or {}
            synthesis_calls_log = meta.get("independent_synthesis_calls") or []
            investigation_fields = extract_investigation_record_fields({
                "investigation_state": (
                    meta.get("investigation_state")
                    or result.get("investigation_state")),
                "abstention_reasons": (
                    meta.get("abstention_reasons")
                    or result.get("abstention_reasons")),
            })
            phase_protocol = (meta.get("phase_protocol")
                              or result.get("phase_protocol"))
            phase_fields = {}
            if phase_protocol:
                phase_fields = {
                    "phase": meta.get("phase") or result.get("phase"),
                    "phase_protocol": phase_protocol,
                    "investigation_snapshots": (
                        meta.get("investigation_snapshots")
                        or result.get("investigation_snapshots") or []),
                    "finish_investigation": (
                        meta.get("finish_investigation")
                        or result.get("finish_investigation") or []),
                }
            record = {
                **sample,
                "record_schema": "independent_synthesis_14141/1",
                "arm": args.arm,
                "adapter": None,
                "request_mode": "deep",
                "verdict": verdict.get("verdict"),
                "whole_image_generation": verdict.get("whole_image_generation"),
                "whole_image_generation_semantics": verdict.get(
                    "whole_image_generation_semantics"),
                "output_schema": verdict.get("output_schema"),
                "local_manipulation": verdict.get("local_manipulation"),
                "suspicious_regions": verdict.get("suspicious_regions"),
                "certainty": verdict.get("certainty"),
                "report": verdict.get("report"),
                "reasoning": frozen_fields.get("reasoning"),
                "synthesis": verdict.get("synthesis"),
                "synthesis_status": synthesis_record.get("status"),
                "synthesis_context_version": synthesis_record.get(
                    "context_version"),
                "synthesis_failure_reason": synthesis_record.get(
                    "failure_reason") or synthesis_record.get("skipped_reason"),
                "synthesis_check": verdict.get("synthesis_check"),
                "synthesis_input_prompt_sha256": synthesis_record.get(
                    "prompt_sha256"),
                "synthesis_context_text": synthesis_input.get("context_text"),
                "synthesis_prompt_text": synthesis_input.get("prompt_text"),
                "synthesis_images": synthesis_input.get("images") or [],
                "synthesis_mapping": synthesis_input.get("mapping") or {},
                "synthesis_raw_output": synthesis_record.get("raw_output"),
                "synthesis_elapsed_s": synthesis_record.get("elapsed_s"),
                "synthesis_max_new_tokens": synthesis_record.get(
                    "max_new_tokens"),
                "synthesis_input_tokens": synthesis_record.get("input_tokens"),
                "synthesis_generated_tokens": synthesis_record.get(
                    "generated_tokens"),
                "synthesis_truncated": synthesis_record.get("truncated"),
                "synthesis_images_attached": synthesis_record.get(
                    "images_attached"),
                "synthesis_call_attempts": synthesis_record.get("call_attempts"),
                "synthesis_retry_count": synthesis_record.get("retry_count"),
                "synthesis_parser_protocol_used": synthesis_record.get(
                    "parser_protocol_used"),
                "synthesis_frozen_fields_preserved": synthesis_record.get(
                    "frozen_fields_preserved"),
                "synthesis_evidence_chain_preserved": synthesis_record.get(
                    "evidence_chain_preserved"),
                "synthesis_report_log_entries": len(synthesis_calls_log),
                "investigation_elapsed_s": stage_timing.get(
                    "investigation_elapsed_s"),
                "total_elapsed_s": stage_timing.get("total_elapsed_s"),
                "end_to_end_elapsed_s": stage_timing.get(
                    "end_to_end_elapsed_s"),
                "tool_status": verdict.get("tool_status"),
                **investigation_fields,
                **phase_fields,
                "candidate_assessment_check": verdict.get(
                    "candidate_assessment_check"),
                "first_tool": order[0] if order else None,
                "executed_order": order,
                "probe_score": scores.get("probe"),
                "trufor_score": scores.get("trufor"),
                "pim_called": pim_token is not None,
                "pim_map_stats": (pim_token or {}).get("map_stats"),
                "pim_region_check": (pim_token or {}).get("pim_region_check"),
                "evidence_check": verdict.get("evidence_check"),
                "evidence_check_status": (verdict.get("evidence_check") or {}).get("status"),
                "structured_region_check": (verdict.get("evidence_check") or {}).get(
                    "structured_region_check"),
                "review_action_permission_audit_rounds": len(
                    (review_audit.get("rounds") or [])),
                "local_followup_hints": meta.get(
                    "local_followup_hints") or [],
                "candidate_followup_hints": verdict.get(
                    "candidate_followup_hints") or [],
                "last_check_checks": (verdict.get("last_check_checks")
                                      or meta.get("last_check_checks") or []),
                "last_check_unresolved": verdict.get("last_check_unresolved"),
                "verdict_validation": verdict.get("verdict_validation"),
                "verdict_validation_failed": verdict.get(
                    "verdict_validation_failed"),
                "coverage_check": verdict.get("coverage_check"),
                "joint_verdict_issues": verdict.get("joint_verdict_issues"),
                "candidate_adoption_audit_summary": audit.get("summary") or {},
                "local_investigation_unfinished_direct_close": bool(
                    (audit.get("summary") or {}).get(
                        "unfinished_local_investigation_direct_close")),
                "review_action_permission_audit_summary": review_audit.get(
                    "summary") or {},
                "counters": meta.get("counters") or {},
                "expert_calls": result.get("expert_call_count"),
                "model_turns": result.get("model_turn_count"),
                "halting_reason": result.get("halting_reason"),
                "elapsed_s": elapsed,
                "trace_path": str(trace_path.relative_to(ROOT)),
                # Investigation-stage statistics (independent synthesis excluded).
                "model_call_attempts": len(model_calls),
                "format_retries": sum(
                    int(call.get("attempt") or 0) > 0 for call in model_calls),
                "protocol_violations": int(
                    meta.get("protocol_violations") or 0),
                "generated_tokens": sum(
                    int(stats.get("generated_tokens") or 0)
                    for stats in gen_stats),
                "input_tokens": sum(
                    int(stats.get("input_tokens") or 0)
                    for stats in input_stats),
                "truncated_calls": sum(
                    bool(stats.get("truncated")) for stats in gen_stats),
                "max_new_tokens": getattr(fsm._mllm, "_max_new_tokens", None),
                "peak_vram_gb": max(
                    (float(stats.get("peak_vram_gb") or 0)
                     for stats in gen_stats), default=0.0),
                "investigation_model_call_attempts": len(model_calls),
                "investigation_generated_tokens": sum(
                    int(stats.get("generated_tokens") or 0)
                    for stats in gen_stats),
                "investigation_input_tokens": sum(
                    int(stats.get("input_tokens") or 0)
                    for stats in input_stats),
                "synthesis_generation_stats": synthesis_gen,
                "synthesis_input_stats": synthesis_input_stats,
            }
            records.append(record)
            with (out / "records.jsonl").open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
            with (out / "records.json").open("w", encoding="utf-8") as fh:
                json.dump(records, fh, ensure_ascii=False, indent=2)
                fh.write("\n")
            print(f"[{index}/{len(samples)}] {sample['sample_id']} "
                  f"{record['verdict']}/{record['local_manipulation']} "
                  f"calls={order} pim={record['pim_called']} "
                  f"synthesis={record['synthesis_status']} "
                  f"inv={record['investigation_elapsed_s']}s "
                  f"syn={record['synthesis_elapsed_s']}s {elapsed:.1f}s",
                  flush=True)
        except Exception as exc:  # noqa: BLE001
            failures.append({
                "sample_id": sample["sample_id"],
                "error": f"{type(exc).__name__}: {exc}",
                "elapsed_s": round(time.perf_counter() - t0, 2),
            })
            with (out / "failures.jsonl").open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(failures[-1], ensure_ascii=False) + "\n")
            print(f"[{index}/{len(samples)}] {sample['sample_id']} FAILED: "
                  f"{failures[-1]['error']}", flush=True)
        finally:
            _release()
    (out / "records.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (out / "failures.json").write_text(
        json.dumps(failures, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    prompt_record = fsm._mllm.system_prompt_record()
    deep_prompt = prompt_record.get("text") if prompt_record else system_prompt
    deep_sha16 = (hashlib.sha256(deep_prompt.encode("utf-8")).hexdigest()[:16]
                  if deep_prompt else None)
    synth_prompt = INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT
    synth_prompt_record = {
        "text": synth_prompt,
        "chars": len(synth_prompt),
        "sha16": hashlib.sha256(synth_prompt.encode("utf-8")).hexdigest()[:16],
        "context_version": SYNTHESIS_CONTEXT_VERSION,
        "max_new_tokens": 1024,
        "parser_protocol": False,
        "retry_loop": False,
    }
    (out / "run_meta.json").write_text(json.dumps({
        "schema": "independent_synthesis_14141/1",
        "arm": args.arm,
        "started_at": started_at,
        "finished_at": datetime.now().isoformat(timespec="seconds"),
        "model": "Qwen3-VL-8B-Instruct",
        "model_revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
        "model_identity": (fsm._mllm.identity()
                           if callable(getattr(fsm._mllm, "identity", None))
                           else {}),
        "request_mode": "deep",
        "tools": ["probe", "trufor", "pim"],
        "first_look": False,
        "fast_first_look": False,
        "fast_real_guard": False,
        "last_check": True,
        "candidate_exclusion": True,
        "decoding": "greedy",
        "inference_mode": "non-thinking",
        "dtype": "bfloat16",
        "max_new_tokens": getattr(fsm._mllm, "_max_new_tokens", None),
        "synthesis": synth_prompt_record,
        "prompt": prompt_record or {
            "text": system_prompt,
            "sha16": deep_sha16,
            "chars": len(system_prompt or ""),
        },
        "prompt_chars": len(deep_prompt or ""),
        "prompt_sha16": deep_sha16,
        "n": len(records),
        "failed": len(failures),
        "cache_dir": str(cache),
        "environment": _env_info(),
        "generation_totals": {
            "model_call_attempts": sum(
                int(r.get("model_call_attempts") or 0) for r in records),
            "format_retries": sum(
                int(r.get("format_retries") or 0) for r in records),
            "protocol_violations": sum(
                int(r.get("protocol_violations") or 0) for r in records),
            "generated_tokens": sum(
                int(r.get("generated_tokens") or 0) for r in records),
            "input_tokens": sum(
                int(r.get("input_tokens") or 0) for r in records),
            "truncated_calls": sum(
                int(r.get("truncated_calls") or 0) for r in records),
            "peak_vram_gb": max(
                (float(r.get("peak_vram_gb") or 0) for r in records),
                default=0.0),
            "elapsed_s": round(sum(
                float(r.get("elapsed_s") or 0) for r in records), 1),
            "investigation_elapsed_s": round(sum(
                float(r.get("investigation_elapsed_s") or 0)
                for r in records), 2),
        },
        "synthesis_totals": {
            "completed": sum(
                r.get("synthesis_status") == "completed" for r in records),
            "failed": sum(
                r.get("synthesis_status") == "failed" for r in records),
            "skipped_invalid_verdict": sum(
                r.get("synthesis_status") == "skipped_invalid_verdict"
                for r in records),
            "call_attempts": sum(
                int(r.get("synthesis_call_attempts") or 0)
                for r in records),
            "generated_tokens": sum(
                int(r.get("synthesis_generated_tokens") or 0)
                for r in records),
            "input_tokens": sum(
                int(r.get("synthesis_input_tokens") or 0)
                for r in records),
            "truncated": sum(
                bool(r.get("synthesis_truncated")) for r in records),
            "elapsed_s": round(sum(
                float(r.get("synthesis_elapsed_s") or 0)
                for r in records), 2),
            "total_elapsed_s": round(sum(
                float(r.get("total_elapsed_s") or 0)
                for r in records), 2),
        },
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if prompt_record:
        (out / "prompt_deep.txt").write_text(
            prompt_record.get("text") or "", encoding="utf-8")
        (out / "system_prompt.json").write_text(
            json.dumps(prompt_record, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
    (out / "synthesis_system_prompt.txt").write_text(
        synth_prompt, encoding="utf-8")
    (out / "synthesis_system_prompt.json").write_text(
        json.dumps(synth_prompt_record, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(f"done: {out} ({len(records)} records, {len(failures)} failures)")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
