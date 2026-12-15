#!/usr/bin/env python3
"""§14.139: run the formal deep pipeline with §14.138 base strategy + structured suspicious_regions citation check.

Configuration matches §14.130 F60 exactly: Qwen3-VL-8B-Instruct Base, no LoRA,
BF16, greedy, non-thinking, max_new_tokens=2048, FIRST LOOK=false,
LAST CHECK=true, candidate_exclusion=true, PROBE/TruFor/PIM, anonymous paths.
§14.136 unified review permission, candidate/review audit and §14.130
investigation policy are preserved; §14.139 adds structured suspicious_regions candidate_id/bbox/evidence_id
and per_source ownership validation on top of the §14.138 base strategy.
"""
from __future__ import annotations

import argparse
import gc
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
    parser.add_argument("--arm", default="deep_review_14139_focus8")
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

    from mllm.message_builder import build_forensic_prompt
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
            audit = verdict.get("candidate_adoption_audit") or {}
            review_audit = verdict.get("review_action_permission_audit") or {}
            record = {
                **sample,
                "record_schema": "deep_review_14139/1",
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
                "synthesis": verdict.get("synthesis"),
                "tool_status": verdict.get("tool_status"),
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
                "model_call_attempts": len(model_calls),
                "format_retries": sum(
                    int(call.get("attempt") or 0) > 0 for call in model_calls),
                "protocol_violations": int(
                    meta.get("protocol_violations") or 0),
                "generated_tokens": sum(
                    int(stats.get("generated_tokens") or 0)
                    for stats in gen_stats),
                "truncated_calls": sum(
                    bool(stats.get("truncated")) for stats in gen_stats),
                "max_new_tokens": getattr(fsm._mllm, "_max_new_tokens", None),
                "peak_vram_gb": max(
                    (float(stats.get("peak_vram_gb") or 0)
                     for stats in gen_stats), default=0.0),
            }
            records.append(record)
            with (out / "records.jsonl").open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
            print(f"[{index}/{len(samples)}] {sample['sample_id']} "
                  f"{record['verdict']}/{record['local_manipulation']} "
                  f"calls={order} pim={record['pim_called']} {elapsed:.1f}s",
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
    (out / "run_meta.json").write_text(json.dumps({
        "schema": "deep_review_14139/1",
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
        "max_new_tokens": getattr(fsm._mllm, "_max_new_tokens", None),
        "prompt": prompt_record or {
            "text": system_prompt,
            "sha16": None,
            "chars": len(system_prompt or ""),
        },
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
            "truncated_calls": sum(
                int(r.get("truncated_calls") or 0) for r in records),
            "peak_vram_gb": max(
                (float(r.get("peak_vram_gb") or 0) for r in records),
                default=0.0),
            "elapsed_s": round(sum(
                float(r.get("elapsed_s") or 0) for r in records), 1),
        },
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if prompt_record:
        (out / "prompt_deep.txt").write_text(
            prompt_record.get("text") or "", encoding="utf-8")
        (out / "system_prompt.json").write_text(
            json.dumps(prompt_record, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
    print(f"done: {out} ({len(records)} records, {len(failures)} failures)")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
