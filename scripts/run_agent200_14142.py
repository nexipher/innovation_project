#!/usr/bin/env python3
"""§14.142: run one Agent group (F fast, G autonomous deep, D fixed dual,
E fixed triple) on one locked batch, reading the fresh expert cache only.

All MLLM investigation/verdict/report/independent-synthesis outputs are
freshly generated.  D/E use the current ``FixedDualMLLM`` wrapper (evaluation
only) to program-control the fixed expert order; the real controller,
evidence packages, candidate regions, closing/label checks and independent
synthesis are unchanged.
"""

from __future__ import annotations

import argparse
import gc
import hashlib
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from scripts.eval200_14142_common import (  # noqa: E402
    MODEL_NAME, MODEL_REVISION, env_info, install_timing, load_probe_cache,
    load_samples, now_iso, setup_runtime_env,
)
from state_machine.investigation_state import (  # noqa: E402
    extract_investigation_record_fields,
)


def _release() -> None:
    gc.collect()
    try:
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:  # noqa: BLE001
        pass


def _write_json(path: Path, payload) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    tmp.replace(path)


def _tool_name(token: dict) -> str:
    cid = token.get("call_id") or token.get("source")
    if cid in ("probe_dino_expert", "probe"):
        return "probe"
    if cid in ("trufor_expert", "trufor"):
        return "trufor"
    if cid in ("pim_expert", "pim"):
        return "pim"
    return str(cid)


def _load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


class Progress:
    def __init__(self, log_file: Path | None, state_file: Path | None,
                 batch: int, group: str, stage_total: int, eta_after_s: float):
        self.log_file = log_file
        self.state_file = state_file
        self.batch = batch
        self.group = group
        self.stage_total = stage_total
        self.eta_after_s = max(0.0, float(eta_after_s or 0.0))
        state = {}
        if state_file and state_file.exists():
            try:
                state = json.loads(state_file.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                state = {}
        now = time.time()
        if "experiment_started_epoch" not in state:
            state["experiment_started_epoch"] = now
        stage_key = f"batch{batch}/{group}"
        if state.get("stage_key") != stage_key:
            state["stage_started_epoch"] = now
            state["stage_key"] = stage_key
        self.state = state
        if state_file:
            self.state_file.parent.mkdir(parents=True, exist_ok=True)

    def log(self, message: str) -> None:
        line = f"{now_iso()} {message}"
        print(line, flush=True)
        if self.log_file:
            self.log_file.parent.mkdir(parents=True, exist_ok=True)
            with self.log_file.open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")

    def update(self, sample_id: str, completed: int, status: str = "running",
               extra: dict | None = None) -> None:
        now = time.time()
        stage_elapsed = max(0.0, now - float(
            self.state.get("stage_started_epoch") or now))
        cumulative = max(0.0, now - float(
            self.state.get("experiment_started_epoch") or now))
        avg = stage_elapsed / max(1, completed)
        remaining = max(0, self.stage_total - completed)
        eta = avg * remaining + self.eta_after_s
        payload = {
            **self.state,
            "current_batch": self.batch,
            "current_group": self.group,
            "current_sample": sample_id,
            "completed_in_group": completed,
            "total_in_group": self.stage_total,
            "stage_elapsed_s": round(stage_elapsed, 1),
            "cumulative_elapsed_s": round(cumulative, 1),
            "eta_s": round(eta, 1),
            "status": status,
            "last_update": now_iso(),
            **(extra or {}),
        }
        self.state = payload
        if self.state_file:
            _write_json(self.state_file, payload)
        self.log(
            f"[batch{self.batch}][{self.group}] sample={sample_id} "
            f"completed={completed}/{self.stage_total} "
            f"current={stage_elapsed:.1f}s cumulative={cumulative:.1f}s "
            f"eta={eta:.0f}s status={status}"
            + (f" " + json.dumps(extra, ensure_ascii=False)
               if extra else "")
        )


def _record_from_run(sample: dict, args, fsm, result: dict, trace_path: Path,
                     trace: dict, elapsed: float, sample_timings: list,
                     forced_calls: list, record_schema: str = "base200_agent_14142/1"
                     ) -> dict:
    verdict = trace.get("final_verdict") or result.get("final_verdict") or {}
    chain = result.get("evidence_chain") or trace.get("evidence_chain") or []
    order: list[str] = []
    scores: dict[str, float] = {}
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
    gen_stats = [call.get("generation_stats") or {} for call in model_calls]
    input_stats = [call.get("input_stats") or {} for call in model_calls]
    audit = verdict.get("candidate_adoption_audit") or {}
    review_audit = verdict.get("review_action_permission_audit") or {}
    synthesis_record = verdict.get("independent_synthesis") or {}
    stage_timing = verdict.get("stage_timing") or {}
    frozen_fields = synthesis_record.get("frozen_fields") or {}
    synthesis_input = synthesis_record.get("actual_input") or {}
    synthesis_gen = synthesis_record.get("generation_stats") or {}
    synthesis_input_stats = synthesis_record.get("input_stats") or {}
    synthesis_calls_log = meta.get("independent_synthesis_calls") or []
    investigation_calls = len(model_calls)
    inv_gen = sum(int(stats.get("generated_tokens") or 0)
                  for stats in gen_stats)
    inv_in = sum(int(stats.get("input_tokens") or 0)
                 for stats in input_stats)
    synthesis_elapsed = stage_timing.get("synthesis_elapsed_s")
    if synthesis_elapsed is None:
        synthesis_elapsed = synthesis_record.get("elapsed_s")
    investigation_elapsed = stage_timing.get("investigation_elapsed_s")
    if investigation_elapsed is None:
        investigation_elapsed = elapsed
    expert_calls_timing = round(sum(
        float(item.get("elapsed_s") or 0) for item in sample_timings), 3)
    expert_lookup_s = round(sum(
        float(item.get("elapsed_s") or 0) for item in sample_timings
        if item.get("cached")), 3)
    first_forced = [entry.get("call") for entry in forced_calls]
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
        "record_schema": record_schema,
        "arm": args.arm,
        "exp_group": args.group,
        "dataset_group": sample.get("group"),
        "mode": args.mode,
        "adapter": None,
        "request_mode": args.mode,
        "model": MODEL_NAME,
        "model_revision": MODEL_REVISION,
        "verdict": verdict.get("verdict"),
        "verdict_status": verdict.get("verdict_status"),
        "whole_image_generation": verdict.get("whole_image_generation"),
        "whole_image_generation_semantics": verdict.get(
            "whole_image_generation_semantics"),
        "output_schema": verdict.get("output_schema"),
        "local_manipulation": verdict.get("local_manipulation"),
        "suspicious_regions": verdict.get("suspicious_regions") or [],
        "certainty": verdict.get("certainty"),
        "report": verdict.get("report"),
        "reasoning": frozen_fields.get("reasoning"),
        "synthesis": verdict.get("synthesis"),
        "synthesis_status": synthesis_record.get("status"),
        "synthesis_context_version": synthesis_record.get("context_version"),
        "synthesis_failure_reason": (
            synthesis_record.get("failure_reason")
            or synthesis_record.get("skipped_reason")),
        "synthesis_check": verdict.get("synthesis_check"),
        "synthesis_input_prompt_sha256": synthesis_record.get("prompt_sha256"),
        "synthesis_images": synthesis_input.get("images") or [],
        "synthesis_mapping": synthesis_input.get("mapping") or {},
        "synthesis_raw_output": synthesis_record.get("raw_output"),
        "synthesis_elapsed_s": synthesis_elapsed,
        "synthesis_max_new_tokens": synthesis_record.get("max_new_tokens"),
        "synthesis_input_tokens": synthesis_record.get("input_tokens"),
        "synthesis_generated_tokens": synthesis_record.get(
            "generated_tokens"),
        "synthesis_truncated": synthesis_record.get("truncated"),
        "synthesis_images_attached": synthesis_record.get("images_attached"),
        "synthesis_call_attempts": synthesis_record.get("call_attempts"),
        "synthesis_retry_count": synthesis_record.get("retry_count"),
        "synthesis_parser_protocol_used": synthesis_record.get(
            "parser_protocol_used"),
        "synthesis_frozen_fields_preserved": synthesis_record.get(
            "frozen_fields_preserved"),
        "synthesis_evidence_chain_preserved": synthesis_record.get(
            "evidence_chain_preserved"),
        "synthesis_report_log_entries": len(synthesis_calls_log),
        "investigation_elapsed_s": investigation_elapsed,
        "total_elapsed_s": stage_timing.get("total_elapsed_s"),
        "end_to_end_elapsed_s": stage_timing.get("end_to_end_elapsed_s"),
        "stage_timing": stage_timing,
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
        "evidence_check_status": (verdict.get("evidence_check") or {}).get(
            "status"),
        "structured_region_check": (verdict.get("evidence_check") or {}).get(
            "structured_region_check"),
        "review_action_permission_audit_rounds": len(
            (review_audit.get("rounds") or [])),
        "local_followup_hints": meta.get("local_followup_hints") or [],
        "candidate_followup_hints": verdict.get(
            "candidate_followup_hints") or [],
        "last_check_checks": (verdict.get("last_check_checks")
                              or meta.get("last_check_checks") or []),
        "last_check_unresolved": verdict.get("last_check_unresolved"),
        "verdict_validation": verdict.get("verdict_validation"),
        "verdict_validation_failed": verdict.get("verdict_validation_failed"),
        "coverage_check": verdict.get("coverage_check"),
        "joint_verdict_issues": verdict.get("joint_verdict_issues"),
        "candidate_adoption_audit_summary": audit.get("summary") or {},
        "local_investigation_unfinished_direct_close": bool(
            (audit.get("summary") or {}).get(
                "unfinished_local_investigation_direct_close")),
        "review_action_permission_audit_summary": review_audit.get(
            "summary") or {},
        "expert_calls": result.get("expert_call_count"),
        "model_turns": result.get("model_turn_count"),
        "halting_reason": result.get("halting_reason"),
        "elapsed_s": elapsed,
        "expert_timings": sample_timings,
        "expert_inference_s": expert_calls_timing,
        "expert_lookup_s": expert_lookup_s,
        "trace_path": (str(trace_path.relative_to(ROOT))
                       if ROOT in trace_path.parents else str(trace_path)),
        "model_call_attempts": investigation_calls,
        "format_retries": sum(
            int(call.get("attempt") or 0) > 0 for call in model_calls),
        "protocol_violations": int(
            meta.get("protocol_violations") or 0),
        "generated_tokens": inv_gen,
        "input_tokens": inv_in,
        "truncated_calls": sum(
            bool(stats.get("truncated")) for stats in gen_stats),
        "max_new_tokens": getattr(
            getattr(fsm._mllm, "_client", fsm._mllm), "_max_new_tokens", None),
        "peak_vram_gb": max(
            (float(stats.get("peak_vram_gb") or 0)
             for stats in gen_stats), default=0.0),
        "investigation_model_call_attempts": investigation_calls,
        "investigation_generated_tokens": inv_gen,
        "investigation_input_tokens": inv_in,
        "synthesis_generation_stats": synthesis_gen,
        "synthesis_input_stats": synthesis_input_stats,
        "suppressed_duplicate_count": result.get(
            "suppressed_duplicate_count"),
        "skipped_duplicate_calls": result.get("skipped_duplicate_calls"),
        "unavailable_tool_calls": meta.get("unavailable_tool_calls") or [],
        "failed_tool_calls": meta.get("failed_tool_calls") or [],
        "model_abstained": meta.get("model_abstained"),
        "conclusion_source": meta.get("conclusion_source"),
        "fixed_calls_requested": list(args.fixed_calls),
        "forced_calls": forced_calls,
        "forced_call_count": len(forced_calls),
        "forced_call_sequence": first_forced,
        "group_config": {
            "tools": list(args.tools),
            "request_mode": args.mode,
            "first_look": False,
            "fast_first_look": False,
            "fast_real_guard": False,
            "last_check": bool(args.last_check),
            "candidate_exclusion": bool(args.candidate_exclusion),
            "fixed_calls": list(args.fixed_calls),
            "fixed_wrapper": bool(args.fixed_calls),
            "max_new_tokens": (2048 if args.mode == "deep" else 1024),
        },
    }
    return record


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cache-dir", type=Path, required=True)
    parser.add_argument("--probe-cache", type=Path, required=True)
    parser.add_argument("--batch", type=int, required=True)
    parser.add_argument("--mode", choices=("fast", "deep"), required=True)
    parser.add_argument("--arm", required=True)
    parser.add_argument("--group", required=True)
    parser.add_argument("--tools", required=True,
                        help="comma-separated tool pool for this group")
    parser.add_argument("--fixed-calls", default="",
                        help="comma-separated fixed sequence (uses FixedDualMLLM)")
    parser.add_argument("--last-check", action="store_true")
    parser.add_argument("--candidate-exclusion", action="store_true")
    parser.add_argument("--log-file", type=Path, default=None)
    parser.add_argument("--progress-state", type=Path, default=None)
    parser.add_argument("--eta-after-s", type=float, default=0.0)
    args = parser.parse_args()
    args.tools = [item.strip() for item in args.tools.split(",") if item.strip()]
    args.fixed_calls = [item.strip() for item in args.fixed_calls.split(",")
                        if item.strip()]
    cache = setup_runtime_env(args.cache_dir)

    from main import build_pipeline
    from utils.logger import SessionLogger
    from mllm.message_builder import (
        INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT, build_forensic_prompt)
    from state_machine.synthesis_report import SYNTHESIS_CONTEXT_VERSION

    samples = load_samples(args.samples.resolve(), args.batch)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / "traces").mkdir(exist_ok=True)
    probe_cache = load_probe_cache(args.probe_cache.resolve())
    missing = [s["sample_id"] for s in samples
               if s["sample_id"] not in probe_cache]
    if missing:
        raise SystemExit(
            f"probe cache missing {len(missing)} samples: {missing[:3]}")

    if args.mode == "fast":
        fsm = build_pipeline(
            "qwen", greedy=True, inference_mode="non-thinking",
            local_files_only=True, tools=tuple(args.tools),
            request_mode="fast", first_look=False, fast_first_look=False,
            fast_real_guard=False, last_check=False,
            candidate_exclusion=False)
    else:
        fsm = build_pipeline(
            "qwen", greedy=True, inference_mode="non-thinking",
            local_files_only=True, tools=tuple(args.tools),
            request_mode="deep", first_look=False,
            fast_first_look=False, fast_real_guard=False,
            last_check=bool(args.last_check),
            candidate_exclusion=bool(args.candidate_exclusion))
    if args.fixed_calls:
        from mllm.fixed_dual import FixedDualMLLM
        fsm._mllm = FixedDualMLLM(fsm._mllm, calls=tuple(args.fixed_calls))

    prompt_record = fsm._mllm.system_prompt_record()
    deep_prompt = prompt_record.get("text") if prompt_record else None
    prompt_sha16 = (hashlib.sha256(deep_prompt.encode("utf-8")).hexdigest()[:16]
                    if deep_prompt else None)
    holder = {"sample_id": None}
    timings = install_timing(fsm, holder, probe_cache)

    existing = {r["sample_id"]: r for r in _load_jsonl(out / "records.jsonl")}
    existing_failures = {r.get("sample_id"): r
                         for r in _load_jsonl(out / "failures.jsonl")}
    started_at = datetime.now().isoformat(timespec="seconds")
    progress = Progress(args.log_file, args.progress_state, args.batch,
                        args.group, len(samples), args.eta_after_s)
    progress.log(
        f"[batch{args.batch}][{args.group}] start group={args.arm} mode={args.mode} "
        f"tools={args.tools} fixed={args.fixed_calls} prompt_sha16={prompt_sha16} "
        f"existing={len(existing)}/{len(samples)}")
    failures: list[dict] = []
    for index, sample in enumerate(samples, 1):
        sid = sample["sample_id"]
        if sid in existing:
            progress.update(sid, len(existing), status="skip_resume")
            continue
        logger = SessionLogger(sft_dir=str(out / "traces"))
        fsm._logger = logger
        holder["sample_id"] = sid
        timings.clear()
        started = time.perf_counter()
        forced_calls: list[dict] = []
        try:
            result = fsm.run(str(ROOT / sample["path"]),
                             ground_truth=sample["label"])
            elapsed = round(time.perf_counter() - started, 2)
            if args.fixed_calls:
                forced_calls = [dict(entry) for entry in
                                (fsm._mllm.forced_calls or [])]
            trace_path = Path(result["sft_data_path"]).resolve()
            trace = json.loads(trace_path.read_text(encoding="utf-8"))
            sample_timings = [dict(item) for item in timings
                              if item.get("sample_id") == sid]
            record = _record_from_run(
                sample, args, fsm, result, trace_path, trace, elapsed,
                sample_timings, forced_calls)
            existing[sid] = record
            with (out / "records.jsonl").open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
            existing_failures.pop(sid, None)
            progress.update(
                sid, len(existing), status="done",
                extra={"verdict": record.get("verdict"),
                       "order": record.get("executed_order"),
                       "elapsed_s": elapsed})
            print(f"[{index}/{len(samples)}] {sid} "
                  f"{record.get('verdict')}/{record.get('local_manipulation')} "
                  f"calls={record.get('executed_order')} "
                  f"inv={record.get('investigation_elapsed_s')}s "
                  f"syn={record.get('synthesis_elapsed_s')}s elapsed={elapsed}s",
                  flush=True)
        except Exception as exc:  # noqa: BLE001
            failure = {
                "sample_id": sid,
                "batch": args.batch,
                "group": args.group,
                "error": f"{type(exc).__name__}: {exc}",
                "elapsed_s": round(time.perf_counter() - started, 2),
                "timestamp": now_iso(),
            }
            failures.append(failure)
            existing_failures[sid] = failure
            with (out / "failures.jsonl").open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(failure, ensure_ascii=False) + "\n")
            progress.log(
                f"[batch{args.batch}][{args.group}] sample={sid} FAILED: "
                f"{failure['error']}")
            print(f"[{index}/{len(samples)}] {sid} FAILED: "
                  f"{failure['error']}", flush=True)
            # Preserve completed progress and stop this group on runtime
            # error/OOM/systemic failure for inspection/report.
            _write_json(out / "records.json", [
                existing[s["sample_id"]] for s in samples
                if s["sample_id"] in existing])
            _write_json(out / "failures.json", failures)
            _release()
            return 1
        finally:
            _release()

    records = [existing[s["sample_id"]] for s in samples
               if s["sample_id"] in existing]
    _write_json(out / "records.json", records)
    all_failures = list(existing_failures.values())
    _write_json(out / "failures.json", all_failures)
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
    run_meta = {
        "schema": "base200_agent_14142/1",
        "arm": args.arm,
        "group": args.group,
        "mode": args.mode,
        "batch": args.batch,
        "started_at": started_at,
        "finished_at": datetime.now().isoformat(timespec="seconds"),
        "model": MODEL_NAME,
        "model_revision": MODEL_REVISION,
        "model_identity": (fsm._mllm.identity()
                           if callable(getattr(fsm._mllm, "identity", None))
                           else {}),
        "request_mode": args.mode,
        "tools": list(args.tools),
        "first_look": False,
        "fast_first_look": False,
        "fast_real_guard": False,
        "last_check": bool(args.last_check),
        "candidate_exclusion": bool(args.candidate_exclusion),
        "fixed_calls": list(args.fixed_calls),
        "fixed_wrapper": "FixedDualMLLM" if args.fixed_calls else None,
        "decoding": "greedy",
        "inference_mode": "non-thinking",
        "dtype": "bfloat16",
        "max_new_tokens": (2048 if args.mode == "deep" else 1024),
        "synthesis": (synth_prompt_record if args.mode == "deep" else None),
        "prompt": prompt_record or {
            "text": deep_prompt or "",
            "sha16": prompt_sha16,
            "chars": len(deep_prompt or ""),
        },
        "prompt_chars": len(deep_prompt or ""),
        "prompt_sha16": prompt_sha16,
        "n": len(records),
        "failed": len(all_failures),
        "cache_dir": str(cache),
        "probe_cache": str(args.probe_cache.resolve()),
        "environment": env_info(),
    }
    _write_json(out / "run_meta.json", run_meta)
    if prompt_record:
        (out / "prompt_deep.txt").write_text(
            prompt_record.get("text") or "", encoding="utf-8")
        _write_json(out / "system_prompt.json", prompt_record)
    if args.mode == "deep":
        (out / "synthesis_system_prompt.txt").write_text(
            synth_prompt, encoding="utf-8")
        _write_json(out / "synthesis_system_prompt.json",
                    synth_prompt_record)
    progress.log(
        f"[batch{args.batch}][{args.group}] done records={len(records)} "
        f"failures={len(all_failures)}")
    print(f"done: {out} ({len(records)} records, {len(all_failures)} failures)")
    return 0 if not all_failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
