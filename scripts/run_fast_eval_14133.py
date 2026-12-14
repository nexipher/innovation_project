#!/usr/bin/env python3
"""§14.133: run the §14.84-legacy fast pipeline on one 30-image manifest.

Only the model-visible evidence paths changed in this branch (anonymous
paths shared with deep mode). Fast prompt, switches, tools, cropping and
closing policy stay at §14.111 / §14.84.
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
            "cuda_available": bool(torch.cuda.is_available()),
            "cuda_device_count": int(torch.cuda.device_count()),
            "cudnn": int(torch.backends.cudnn.version() or 0),
        })
    except Exception as exc:  # noqa: BLE001
        info["torch_error"] = str(exc)
    try:
        import transformers
        info["transformers"] = transformers.__version__
    except Exception:
        pass
    try:
        import PIL
        info["pillow"] = PIL.__version__
    except Exception:
        pass
    try:
        import cv2
        info["opencv"] = cv2.__version__
    except Exception:
        pass
    return info


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cache-dir", type=Path, required=True)
    parser.add_argument("--arm", default="fast_anonymous_14_133")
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
        request_mode="fast", first_look=False, fast_first_look=False,
        fast_real_guard=False, last_check=False, candidate_exclusion=False)
    fast_prompt = build_forensic_prompt(
        ("probe", "trufor", "pim"), request_mode="fast")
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
            verdict = trace.get("final_verdict") or result.get("final_verdict") or {}
            chain = result.get("evidence_chain") or []
            order, scores, evidence_ids = [], {}, []
            for token in chain:
                cid = token.get("call_id") or token.get("source")
                if cid in ("probe_dino_expert", "probe"):
                    cid = "probe"
                elif cid in ("trufor_expert", "trufor"):
                    cid = "trufor"
                elif cid in ("pim_expert", "pim"):
                    cid = "pim"
                if cid:
                    order.append(cid)
                    if token.get("evidence_id"):
                        evidence_ids.append(token["evidence_id"])
                    if isinstance(token.get("raw_metric"), (int, float)):
                        scores[cid] = token["raw_metric"]
            meta = trace.get("metadata") or {}
            model_calls = meta.get("model_calls") or []
            gen_stats = [call.get("generation_stats") or {} for call in model_calls]
            first_assistant = next(
                (t.get("value") or "" for t in trace.get("conversations", [])
                 if t.get("from") == "gpt"), "")
            visible_paths = []
            for turn in trace.get("conversations") or []:
                value = (turn.get("value") or "").strip()
                if not value.startswith("{"):
                    continue
                try:
                    pack = json.loads(value)
                except Exception:
                    continue
                if isinstance(pack, dict) and "evidence_id" in pack:
                    visible_paths.extend(pack.get("visual_artifacts") or [])
            record = {
                **sample,
                "record_schema": "fast_anonymous_14_133/1",
                "arm": args.arm,
                "request_mode": "fast",
                "verdict": verdict.get("verdict"),
                "whole_image_generation": verdict.get("whole_image_generation"),
                "local_manipulation": verdict.get("local_manipulation"),
                "certainty": verdict.get("certainty"),
                "report": verdict.get("report"),
                "synthesis": verdict.get("synthesis"),
                "first_tool": order[0] if order else None,
                "executed_order": order,
                "evidence_ids": evidence_ids,
                "probe_score": scores.get("probe"),
                "trufor_score": scores.get("trufor"),
                "pim_called": "pim" in order,
                "expert_calls": result.get("expert_call_count"),
                "model_turns": result.get("model_turn_count"),
                "halting_reason": result.get("halting_reason"),
                "elapsed_s": elapsed,
                "first_assistant": first_assistant,
                "visible_artifact_paths": visible_paths,
                "report_tool_status": verdict.get("tool_status"),
                "trace_path": str(trace_path.relative_to(ROOT)),
                "model_call_attempts": len(model_calls),
                "format_retries": sum(
                    int(call.get("attempt") or 0) > 0 for call in model_calls),
                "protocol_violations": int(meta.get("protocol_violations") or 0),
                "generated_tokens": sum(
                    int(stats.get("generated_tokens") or 0) for stats in gen_stats),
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
                  f"{record['verdict']} calls={order} {elapsed:.1f}s", flush=True)
        except Exception as exc:  # noqa: BLE001
            failures.append({"sample_id": sample["sample_id"],
                             "error": f"{type(exc).__name__}: {exc}",
                             "elapsed_s": round(time.perf_counter() - t0, 2)})
            with (out / "failures.jsonl").open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(failures[-1], ensure_ascii=False) + "\n")
            print(f"[{index}/{len(samples)}] {sample['sample_id']} FAILED: "
                  f"{failures[-1]['error']}", flush=True)
        finally:
            _release()
    (out / "records.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "failures.json").write_text(
        json.dumps(failures, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "run_meta.json").write_text(json.dumps({
        "schema": "fast_anonymous_14_133/1",
        "arm": args.arm,
        "started_at": started_at,
        "finished_at": datetime.now().isoformat(timespec="seconds"),
        "model": "Qwen3-VL-8B-Instruct",
        "model_revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
        "model_identity": (fsm._mllm.identity()
                           if callable(getattr(fsm._mllm, "identity", None))
                           else {}),
        "request_mode": "fast",
        "tools": ["probe", "trufor", "pim"],
        "first_look": False,
        "fast_first_look": False,
        "fast_real_guard": False,
        "last_check": False,
        "candidate_exclusion": False,
        "decoding": "greedy",
        "inference_mode": "non-thinking",
        "max_new_tokens": getattr(fsm._mllm, "_max_new_tokens", None),
        "prompt": {
            "sha16": hashlib.sha256(fast_prompt.encode("utf-8")).hexdigest()[:16],
            "chars": len(fast_prompt),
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
            "elapsed_s": round(sum(float(r.get("elapsed_s") or 0)
                                   for r in records), 1),
            "peak_vram_gb": max(
                (float(r.get("peak_vram_gb") or 0) for r in records),
                default=0.0),
        },
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"done: {out} ({len(records)} records, {len(failures)} failures)")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
