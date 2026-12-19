#!/usr/bin/env python3
"""§14.146 deep investigation / formal verdict separation runner.

Same model (Qwen3-VL-8B-Instruct Base @ 0c351dd0, BF16, greedy,
non-thinking), expert pool (probe/trufor/pim), thresholds, JPEG-q95 inputs,
max_new_tokens=2048 investigation budget, expert-call budget=5, LAST CHECK and
independent synthesis as §14.141, with the §14.146 separated-phase switch on.
The only budget adjustment is the model-turn budget (6 -> 9, +3; recorded).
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
        "git_status_short": _cmd(["git", "status", "--short"]),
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


def _count_tokens(tokenizer, text: str):
    if tokenizer is None or text is None:
        return None
    try:
        encoded = tokenizer(text, add_special_tokens=False)
        ids = (encoded.get("input_ids")
               if hasattr(encoded, "get") else encoded)
        if isinstance(ids, list) and ids and isinstance(ids[0], list):
            ids = ids[0]
        return len(ids)
    except Exception:  # noqa: BLE001
        return None


def _prompt_record(tokenizer, text: str) -> dict:
    return {
        "chars": len(text or ""),
        "tokens": _count_tokens(tokenizer, text),
        "sha16": hashlib.sha256((text or "").encode("utf-8")).hexdigest()[:16],
        "text": text or "",
    }


def _phase_model_stats(model_calls: list, phase_protocol: dict) -> dict:
    turn_records = {
        int(rec.get("turn")): rec
        for rec in (phase_protocol.get("turn_records") or [])
        if rec.get("turn") is not None}
    buckets: dict[str, dict] = {}
    for call in model_calls or []:
        turn = call.get("turn")
        rec = turn_records.get(int(turn)) if turn is not None else None
        phase = (rec or {}).get("phase") or "unknown"
        context = (rec or {}).get("context") or "unknown"
        key = f"{phase}:{context}"
        bucket = buckets.setdefault(key, {
            "calls": 0, "attempts": 0, "retries": 0,
            "input_tokens": 0, "generated_tokens": 0,
            "truncated": 0, "protocol_modes": []})
        bucket["calls"] += 1
        bucket["attempts"] += 1
        if int(call.get("attempt") or 0) > 0:
            bucket["retries"] += 1
        stats_in = call.get("input_stats") or {}
        stats_gen = call.get("generation_stats") or {}
        bucket["input_tokens"] += int(stats_in.get("input_tokens") or 0)
        bucket["generated_tokens"] += int(
            stats_gen.get("generated_tokens") or 0)
        bucket["truncated"] += int(bool(stats_gen.get("truncated")))
        mode = call.get("protocol_mode")
        if mode and mode not in bucket["protocol_modes"]:
            bucket["protocol_modes"].append(mode)
    return buckets


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cache-dir", type=Path, required=True)
    parser.add_argument("--arm", default="deep_phased_14146")
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()
    if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("GPU 未授权：设置 FORENSIC_ALLOW_GPU=1")
    os.environ["FORENSIC_DEEP_SEPARATED_PHASES"] = "1"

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

    from main import build_pipeline
    from state_machine.investigation_state import (
        extract_investigation_record_fields,
    )
    from utils.logger import SessionLogger
    from utils.parser import Parser

    payload = json.loads(args.samples.read_text(encoding="utf-8"))
    all_samples = payload["samples"]
    start = max(0, int(args.start or 0))
    end = (len(all_samples) if args.limit is None
           else min(len(all_samples), start + int(args.limit)))
    samples = all_samples[start:end]
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / "traces").mkdir(exist_ok=True)

    fsm = build_pipeline(
        "qwen", greedy=True, inference_mode="non-thinking",
        local_files_only=True, tools=("probe", "trufor", "pim"),
        request_mode="deep", first_look=False, fast_first_look=False,
        fast_real_guard=False, last_check=True, candidate_exclusion=True,
        separated_phases=True)
    started_at = datetime.now().isoformat(timespec="seconds")
    records, failures = [], []
    (out / "records.jsonl").write_text("", encoding="utf-8")
    (out / "failures.jsonl").write_text("", encoding="utf-8")
    for index, sample in enumerate(samples, start + 1):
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
            phase_protocol = meta.get("phase_protocol") or result.get(
                "phase_protocol") or {}
            snapshots = meta.get("investigation_snapshots") or result.get(
                "investigation_snapshots") or []
            finish_events = meta.get("finish_investigation") or result.get(
                "finish_investigation") or []
            formal_snaps = [s for s in snapshots
                            if s.get("node") == "formal_verdict"]
            first_formal = formal_snaps[0] if formal_snaps else None
            final_snap = next(
                (s for s in reversed(snapshots)
                 if s.get("node") == "final_closure"), None)
            turn_counts = phase_protocol.get("turn_counts") or {}
            record = {
                **sample,
                "record_schema": "deep_phased_investigation_14146/1",
                "arm": args.arm,
                "phased_investigation_separation": True,
                "adapter": None,
                "request_mode": "deep",
                "verdict": verdict.get("verdict"),
                "verdict_status": verdict.get("verdict_status"),
                "whole_image_generation": verdict.get("whole_image_generation"),
                "whole_image_generation_semantics": verdict.get(
                    "whole_image_generation_semantics"),
                "output_schema": verdict.get("output_schema"),
                "local_manipulation": verdict.get("local_manipulation"),
                "suspicious_regions": verdict.get("suspicious_regions"),
                "certainty": verdict.get("certainty"),
                "report": verdict.get("report"),
                "reasoning": frozen_fields.get("reasoning") or (
                    Parser.parse_reasoning(
                        (verdict.get("verdict_validation") or {}).get(
                            "final_output") or "")
                    or Parser.parse_reasoning(
                        next((turn.get("value", "") for turn in reversed(
                            result.get("conversation") or [])
                            if turn.get("from") == "gpt"), ""))
                    or ""),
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
                "phase": meta.get("phase"),
                "phase_protocol": phase_protocol,
                "investigation_snapshots": snapshots,
                "finish_investigation": finish_events,
                "phase_turn_counts": turn_counts,
                "phase_turn_records": phase_protocol.get("turn_records") or [],
                "phase_transitions": phase_protocol.get("phase_transitions") or [],
                "phase_finish_count": phase_protocol.get(
                    "finish_investigation_count"),
                "phase_formal_verdict_count": phase_protocol.get(
                    "formal_verdict_count"),
                "phase_pure_verdict_rewrites": phase_protocol.get(
                    "pure_verdict_rewrites"),
                "phase_post_last_check_retests": phase_protocol.get(
                    "post_last_check_retests"),
                "phase_investigation_stage_calls": phase_protocol.get(
                    "investigation_stage_calls"),
                "phase_investigation_stage_autonomous_retests": phase_protocol.get(
                    "investigation_stage_autonomous_retests"),
                "phase_early_verdict_protocol_violations": phase_protocol.get(
                    "early_verdict_protocol_violations"),
                "phase_last_check_returns_to_investigation": phase_protocol.get(
                    "last_check_returns_to_investigation"),
                "phase_last_check_rewrite_only": phase_protocol.get(
                    "last_check_rewrite_only"),
                "first_formal_verdict_snapshot": first_formal,
                "final_closure_snapshot": final_snap,
                "phase_model_stats": _phase_model_stats(
                    model_calls, phase_protocol),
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
                "turn_accounting": verdict.get("turn_accounting"),
                "phase_extra_final_validation_turns": turn_counts.get(
                    "extra_final_validation_turns"),
                "coverage_check": verdict.get("coverage_check"),
                "joint_verdict_issues": verdict.get("joint_verdict_issues"),
                "candidate_adoption_audit_summary": audit.get("summary") or {},
                "local_investigation_unfinished_direct_close": bool(
                    (audit.get("summary") or {}).get(
                        "unfinished_local_investigation_direct_close")),
                "review_action_permission_audit_summary": review_audit.get(
                    "summary") or {},
                "counters": {
                    key: value for key, value in meta.items()
                    if key not in {
                        "phase_protocol", "investigation_snapshots",
                        "finish_investigation", "investigation_state",
                        "global_investigation", "local_investigation",
                        "abstention_reasons", "model_calls",
                        "system_prompt", "independent_synthesis_calls",
                        "last_check_checks", "closing_consistency_checks",
                        "local_followup_hints", "fast_local_evidence_hints",
                        "deep_local_evidence_hints",
                        "candidate_followup_hints",
                        "local_explanation_checks",
                        "candidate_adoption_audit",
                        "review_action_permission_audit",
                        "preclose_checks", "fast_real_guard_checks"}},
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
            print(f"[{index}/{len(all_samples)}] {sample['sample_id']} "
                  f"{record['verdict']}/{record['local_manipulation']} "
                  f"calls={order} finish={record['phase_finish_count']} "
                  f"inv_turns={turn_counts.get('investigation_turns')} "
                  f"ver_turns={turn_counts.get('formal_verdict_turns')} "
                  f"review={turn_counts.get('review_turns')} "
                  f"syn={record['synthesis_status']} {elapsed:.1f}s",
                  flush=True)
        except Exception as exc:  # noqa: BLE001
            failures.append({
                "sample_id": sample["sample_id"],
                "error": f"{type(exc).__name__}: {exc}",
                "elapsed_s": round(time.perf_counter() - t0, 2),
            })
            with (out / "failures.jsonl").open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(failures[-1], ensure_ascii=False) + "\n")
            print(f"[{index}/{len(all_samples)}] {sample['sample_id']} FAILED: "
                  f"{failures[-1]['error']}", flush=True)
        finally:
            _release()
    (out / "records.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (out / "failures.json").write_text(
        json.dumps(failures, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    # Prompt comparison from the actual phase artifacts used in this run.
    tokenizer = getattr(getattr(fsm._mllm, "_processor", None),
                        "tokenizer", None)
    pp = (records[0].get("phase_protocol") if records else {}) or {}
    artifacts = pp.get("prompt_artifacts") or {}
    prompt_comp = {
        "schema": "deep_phased_14146_prompt_comparison/1",
        "token_count_method": ("processor.tokenizer(text, add_special_tokens=False) "
                               "input_ids length; separate from actual conversation "
                               "input_stats recorded per model call"),
        "items": {},
    }
    for key in ("before_deep_prompt", "investigation_system_prompt",
                "formal_verdict_system_prompt",
                "phase_switch_formal_template",
                "last_check_return_template", "verdict_schema_line"):
        raw = artifacts.get(key) or {}
        text = raw.get("text") or ""
        prompt_comp["items"][key] = _prompt_record(tokenizer, text)
    prompt_comp["deltas"] = {}
    base_item = prompt_comp["items"].get("before_deep_prompt") or {}
    for key in ("investigation_system_prompt", "formal_verdict_system_prompt"):
        item = prompt_comp["items"].get(key) or {}
        prompt_comp["deltas"][key] = {
            "chars_delta": (item.get("chars", 0) - base_item.get("chars", 0)),
            "token_delta": (
                item.get("tokens") - base_item["tokens"]
                if isinstance(item.get("tokens"), int)
                and isinstance(base_item.get("tokens"), int) else None),
        }
    # Actual state-note / phase-switch / LAST-CHECK return examples.
    examples = {"state_notes": [], "phase_switch": [], "last_check_return": []}
    for rec in records:
        for msg in (rec.get("phase_protocol") or {}).get("prompt_messages") or []:
            kind = msg.get("kind")
            if kind == "state_note_after_measurement" and len(
                    examples["state_notes"]) < 3:
                examples["state_notes"].append({
                    "sample_id": rec["sample_id"], "turn": msg.get("turn"),
                    **_prompt_record(tokenizer, msg.get("text") or "")})
            elif kind == "phase_switch_to_formal" and not examples["phase_switch"]:
                examples["phase_switch"] = [{
                    "sample_id": rec["sample_id"], "turn": msg.get("turn"),
                    **_prompt_record(tokenizer, msg.get("text") or "")}]
            elif kind == "last_check_return_to_investigation" and not examples[
                    "last_check_return"]:
                examples["last_check_return"] = [{
                    "sample_id": rec["sample_id"], "turn": msg.get("turn"),
                    **_prompt_record(tokenizer, msg.get("text") or "")}]
    prompt_comp["examples"] = examples
    (out / "prompt_comparison.json").write_text(
        json.dumps(prompt_comp, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    prompt_dir = out / "prompts"
    prompt_dir.mkdir(exist_ok=True)
    for key, item in prompt_comp["items"].items():
        (prompt_dir / f"{key}.txt").write_text(
            item.get("text") or "", encoding="utf-8")
    for kind, rows in examples.items():
        for idx, row in enumerate(rows, 1):
            (prompt_dir / f"example_{kind}_{idx}.txt").write_text(
                row.get("text") or "", encoding="utf-8")

    prompt_record = fsm._mllm.system_prompt_record() or {}
    with (out / "run_meta.json").open("w", encoding="utf-8") as fh:
        json.dump({
            "schema": "deep_phased_investigation_14146/1",
            "arm": args.arm,
            "sample_slice": {"start": start, "end": end,
                             "selected": len(samples),
                             "total_source": len(all_samples)},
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
            "separated_phases": True,
            "switch_env": "FORENSIC_DEEP_SEPARATED_PHASES=1",
            "deep_phased_active": bool(getattr(fsm, "_deep_phased", False)),
            "turn_budget": {
                "original": 6, "adjusted": 9, "delta": 3,
                "reason": ("为新增 finish_investigation 动作、正式裁决提交及 "
                           "LAST CHECK 返回调查/复核预留模型轮次；单次生成预算 "
                           "(2048) 与专家调用预算 (5) 不变")},
            "decoding": "greedy",
            "inference_mode": "non-thinking",
            "dtype": "bfloat16",
            "max_new_tokens": getattr(fsm._mllm, "_max_new_tokens", None),
            "prompt_comparison": prompt_comp,
            "client_system_prompt_at_end": {
                "chars": len(prompt_record.get("text") or ""),
                "sha16": prompt_record.get("sha256"),
            },
            "n": len(records),
            "failed": len(failures),
            "cache_dir": str(cache),
            "environment": _env_info(),
            "records": [r["sample_id"] for r in records],
            "failures": failures,
        }, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    if failures:
        print(f"done with failures: {out} ({len(records)} records, "
              f"{len(failures)} failures)")
    else:
        print(f"done: {out} ({len(records)} records, 0 failures)")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
