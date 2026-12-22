#!/usr/bin/env python3
"""§14.156 baseline/optimized fast & deep benchmark on the 12-sample manifest.

Baseline path (`--runtime baseline`) runs the current main runtime unchanged
except for optional per-call profiling (`mllm.perf_profile`) and cached expert
lookups.  Optimized path (`--runtime shared_batch`) uses the standalone
inference layer in `mllm/inference_runtime.py` (shared weights, concurrent
sessions, batched generation, thread-safe expert proxies).
"""
from __future__ import annotations

import argparse
import gc
import hashlib
import json
import os
import sys
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from mllm.perf_profile import GpuSampler, PerfCollector, perf_env_info  # noqa: E402
from mllm.runtime_profiles import (  # noqa: E402
    PROFILES, RUNNER_PROFILES, apply_profile_to_namespace, get_profile,
)

BASELINE_CACHE = Path(
    "/root/autodl-tmp/innovation_project_baseline60/sft_data/"
    "five_dataset_baseline60_20261206/cache")


def _setup_env(cache_dir: Path):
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
    os.environ["TRUFOR_RESULTS"] = str(cache_dir / "trufor_raw")
    os.environ["PIM_RESULTS"] = str(cache_dir / "pim_raw")


def _release():
    gc.collect()
    try:
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:  # noqa: BLE001
        pass


def _tool_name(token: dict) -> str:
    cid = token.get("call_id") or token.get("source")
    if cid in ("probe_dino_expert", "probe"):
        return "probe"
    if cid in ("trufor_expert", "trufor"):
        return "trufor"
    if cid in ("pim_expert", "pim"):
        return "pim"
    return str(cid)


def _record_from_run(sample: dict, args, result: dict, trace_path: Path,
                     trace: dict, elapsed: float, sample_timings: list,
                     runtime_meta: dict | None = None) -> dict:
    verdict = trace.get("final_verdict") or result.get("final_verdict") or {}
    chain = result.get("evidence_chain") or trace.get("evidence_chain") or []
    order = []
    scores = {}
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
    # §14.170 audit fields live beside the verdict (trace counters/metadata or
    # returned result), never inside final_verdict itself.
    audit_source = meta if meta.get("investigation_state") is not None else result
    model_calls = meta.get("model_calls") or []
    gen_stats = [call.get("generation_stats") or {} for call in model_calls]
    input_stats = [call.get("input_stats") or {} for call in model_calls]
    synth_record = verdict.get("independent_synthesis") or {}
    stage_timing = verdict.get("stage_timing") or {}
    frozen = synth_record.get("frozen_fields") or {}
    synth_input = synth_record.get("actual_input") or {}
    return {
        "schema": "inference_accel_14156_record/1",
        **sample,
        "runtime": args.runtime,
        "concurrency": int(args.concurrency),
        "mode": args.mode,
        "arm": args.arm,
        "verdict": verdict.get("verdict"),
        "verdict_status": verdict.get("verdict_status"),
        "local_manipulation": verdict.get("local_manipulation"),
        "suspicious_regions": verdict.get("suspicious_regions") or [],
        "certainty": verdict.get("certainty"),
        "report": verdict.get("report"),
        "reasoning": frozen.get("reasoning"),
        "synthesis": verdict.get("synthesis"),
        "synthesis_status": synth_record.get("status"),
        "synthesis_failure_reason": synth_record.get("failure_reason") or synth_record.get("skipped_reason"),
        "synthesis_output_text": synth_record.get("output_text") or synth_record.get("raw_output"),
        "synthesis_elapsed_s": synth_record.get("elapsed_s"),
        "synthesis_input_tokens": synth_record.get("input_tokens"),
        "synthesis_generated_tokens": synth_record.get("generated_tokens"),
        "synthesis_truncated": synth_record.get("truncated"),
        "first_tool": order[0] if order else None,
        "executed_order": order,
        "probe_score": scores.get("probe"),
        "trufor_score": scores.get("trufor"),
        "pim_called": pim_token is not None,
        "expert_calls": result.get("expert_call_count"),
        "model_turns": result.get("model_turn_count"),
        "halting_reason": result.get("halting_reason"),
        "elapsed_s": round(elapsed, 3),
        "investigation_elapsed_s": stage_timing.get("investigation_elapsed_s"),
        "total_elapsed_s": stage_timing.get("total_elapsed_s"),
        "end_to_end_elapsed_s": stage_timing.get("end_to_end_elapsed_s"),
        "stage_timing": stage_timing,
        "model_call_attempts": len(model_calls),
        "format_retries": sum(
            int(call.get("attempt") or 0) > 0 for call in model_calls),
        "truncated_calls": sum(
            bool(stats.get("truncated")) for stats in gen_stats),
        "protocol_violations": int(meta.get("protocol_violations") or 0),
        "input_tokens": sum(int(stats.get("input_tokens") or 0)
                            for stats in input_stats),
        "generated_tokens": sum(int(stats.get("generated_tokens") or 0)
                                for stats in gen_stats),
        "peak_vram_gb": max(
            (float(stats.get("peak_vram_gb") or 0) for stats in gen_stats),
            default=0.0),
        "expert_timings": sample_timings,
        "expert_inference_s": round(sum(float(x.get("elapsed_s") or 0)
                                        for x in sample_timings), 4),
        "remote_probe_score": result.get("probe_score"),
        "trace_path": (str(trace_path.relative_to(ROOT))
                       if ROOT in trace_path.parents else str(trace_path)),
        "runtime_meta": runtime_meta or {},
        "model_calls": model_calls,
        "verdict_validation": verdict.get("verdict_validation"),
        "verdict_validation_failed": verdict.get("verdict_validation_failed"),
        "evidence_check_status": (verdict.get("evidence_check") or {}).get("status"),
        "last_check_checks": verdict.get("last_check_checks") or [],
        "last_check_unresolved": verdict.get("last_check_unresolved"),
        "candidate_adoption_audit_summary": (verdict.get("candidate_adoption_audit") or {}).get("summary") or {},
        "investigation_state": audit_source.get("investigation_state"),
        "investigation_targets": audit_source.get("investigation_targets"),
        "investigation_events": audit_source.get("investigation_events"),
        "first_verdict_attempt": audit_source.get("first_verdict_attempt"),
        "abstention_reasons": audit_source.get("abstention_reasons"),
        "spatial_evidence_audit": audit_source.get("spatial_evidence_audit"),
        "evidence_audit": audit_source.get("evidence_audit"),
    }


def _write_json(path: Path, payload):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    tmp.replace(path)


def _sample_path(sample: dict) -> Path:
    p = Path(sample["path"])
    return p if p.is_absolute() else (ROOT / p).resolve()


def run_baseline(args, samples, out: Path, collector: PerfCollector):
    import mllm.qwen3_client as q3
    from main import build_pipeline
    from scripts.eval200_14142_common import install_timing, load_probe_cache
    from utils.logger import SessionLogger
    from mllm.perf_profile import ProfiledQwen3VLClient

    orig_cls = q3.Qwen3VLClient
    if getattr(args, "prefix_cache", False):
        from mllm.prefix_cache import PrefixCachedProfiledQwen3VLClient
        q3.Qwen3VLClient = PrefixCachedProfiledQwen3VLClient
    else:
        q3.Qwen3VLClient = ProfiledQwen3VLClient
    try:
        if args.mode == "fast":
            fsm = build_pipeline(
                "qwen", greedy=True, inference_mode="non-thinking",
                local_files_only=True, tools=("probe", "trufor", "pim"),
                request_mode="fast", first_look=False, fast_first_look=False,
                fast_real_guard=False, last_check=False,
                candidate_exclusion=False)
        else:
            fsm = build_pipeline(
                "qwen", greedy=True, inference_mode="non-thinking",
                local_files_only=True, tools=("probe", "trufor", "pim"),
                request_mode="deep", first_look=False, fast_first_look=False,
                fast_real_guard=False, last_check=True,
                candidate_exclusion=True)
    finally:
        q3.Qwen3VLClient = orig_cls

    if getattr(args, "real_experts", False):
        probe_cache = {}
    else:
        probe_cache = load_probe_cache(args.probe_cache.resolve())
    missing = [s["sample_id"] for s in samples if s["sample_id"] not in probe_cache]
    if missing:
        raise SystemExit(f"probe cache missing: {missing[:3]}")
    holder = {"sample_id": None}
    timings = install_timing(fsm, holder, probe_cache)
    fsm._mllm.perf_collector = collector
    records = []
    failures = []
    (out / "records.jsonl").write_text("", encoding="utf-8")
    (out / "failures.jsonl").write_text("", encoding="utf-8")
    for index, sample in enumerate(samples, 1):
        sid = sample["sample_id"]
        logger = SessionLogger(sft_dir=str(out / "traces"))
        fsm._logger = logger
        holder["sample_id"] = sid
        timings.clear()
        fsm._mllm.perf_session_id = sid
        fsm._mllm._perf_kind = "investigation"
        fsm._mllm._perf_protocol_mode = "normal"
        collector.log({"schema": "perf_session_14156/1", "event": "session_start",
                       "session_id": sid, "t": time.perf_counter(),
                       "mode": args.mode, "runtime": args.runtime,
                       "concurrency": int(args.concurrency)})
        t0 = time.perf_counter()
        try:
            result = fsm.run(str(_sample_path(sample)), ground_truth=sample["label"])
            elapsed = round(time.perf_counter() - t0, 3)
            trace_path = Path(result["sft_data_path"]).resolve()
            trace = json.loads(trace_path.read_text(encoding="utf-8"))
            sample_timings = [dict(x) for x in timings if x.get("sample_id") == sid]
            rec = _record_from_run(sample, args, result, trace_path, trace,
                                   elapsed, sample_timings,
                                   runtime_meta={"model_load_s": getattr(fsm._mllm, "model_load_s", None)})
            records.append(rec)
            with (out / "records.jsonl").open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            collector.log({"schema": "perf_session_14156/1", "event": "session_end",
                           "session_id": sid, "t": time.perf_counter(),
                           "elapsed_s": elapsed, "status": "done",
                           "verdict": rec.get("verdict"),
                           "local": rec.get("local_manipulation"),
                           "order": rec.get("executed_order"),
                           "expert_calls": rec.get("expert_calls"),
                           "model_turns": rec.get("model_turns"),
                           "synthesis_status": rec.get("synthesis_status")})
            print(f"[{index}/{len(samples)}] {sid} {rec['verdict']}/{rec['local_manipulation']} "
                  f"calls={rec['executed_order']} turns={rec['model_turns']} "
                  f"elapsed={elapsed}s", flush=True)
        except Exception as exc:  # noqa: BLE001
            failure = {"sample_id": sid, "error": f"{type(exc).__name__}: {exc}",
                       "elapsed_s": round(time.perf_counter() - t0, 3),
                       "timestamp": datetime.now().isoformat(timespec="seconds")}
            failures.append(failure)
            with (out / "failures.jsonl").open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(failure, ensure_ascii=False) + "\n")
            collector.log({"schema": "perf_session_14156/1", "event": "session_end",
                           "session_id": sid, "t": time.perf_counter(),
                           "elapsed_s": failure["elapsed_s"], "status": "failed",
                           "error": failure["error"]})
            print(f"[{index}/{len(samples)}] {sid} FAILED: {failure['error']}",
                  flush=True)
            if args.release_mode == "per_sample":
                _release()
            break
        finally:
            if args.release_mode == "per_sample":
                _release()
    (out / "records.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _write_json(out / "failures.json", failures)
    return records, failures, fsm


def run_optimized(args, samples, out: Path, collector: PerfCollector):
    from mllm.inference_runtime import (  # lazy: only needed for optimized runtime
        SharedBackend, build_optimized_session, wrap_raw_experts,
        load_optimized_pipeline_seed,
    )
    seed_fsm = load_optimized_pipeline_seed(args.mode)
    backend = SharedBackend(
        seed_fsm._mllm, mode=args.mode,
        max_batch=int(args.max_batch or args.concurrency),
        batch_window_ms=float(args.batch_window_ms),
        memory_safe=bool(args.memory_safe),
        image_cache=bool(args.image_cache),
        collector=collector,
        concurrency=int(args.concurrency),
        unpadded_attention=not bool(getattr(args, "no_unpadded_attention", False)),
        memory_profile=str(getattr(args, "memory_profile", "auto")),
        length_similarity_ratio=float(getattr(args, "length_similarity_ratio", 2.0)),
        expert_reserve_gb=float(getattr(args, "expert_reserve_gb", 0.0)),
        preprocess_cache=bool(getattr(args, "preprocess_cache", False)))
    raw_experts = seed_fsm._experts
    if getattr(args, "real_experts", False):
        probe_cache = {}
    else:
        probe_cache = json.loads(args.probe_cache.read_text(encoding="utf-8"))
    locks = {name: threading.RLock() for name in raw_experts}
    failures = []
    records = [None] * len(samples)
    (out / "records.jsonl").write_text("", encoding="utf-8")
    (out / "failures.jsonl").write_text("", encoding="utf-8")

    def run_one(index: int, sample: dict):
        sid = sample["sample_id"]
        backend.session_enter()
        try:
            from utils.logger import SessionLogger
            logger = SessionLogger(sft_dir=str(out / "traces"))
            session_timings = []
            experts = wrap_raw_experts(
                raw_experts, locks, sid, session_timings,
                probe_cache=probe_cache, locks_map=locks)
            fsm, client = build_optimized_session(
                args.mode, backend, experts, logger,
                system_prompt=seed_fsm._mllm._system_prompt,
                session_id=sid)
            collector.log({"schema": "perf_session_14156/1", "event": "session_start",
                           "session_id": sid, "t": time.perf_counter(),
                           "mode": args.mode, "runtime": args.runtime,
                           "concurrency": int(args.concurrency)})
            t0 = time.perf_counter()
            try:
                result = fsm.run(str(_sample_path(sample)), ground_truth=sample["label"])
                elapsed = round(time.perf_counter() - t0, 3)
                trace_path = Path(result["sft_data_path"]).resolve()
                trace = json.loads(trace_path.read_text(encoding="utf-8"))
                rec = _record_from_run(
                    sample, args, result, trace_path, trace, elapsed,
                    [dict(x) for x in session_timings],
                    runtime_meta={
                        "model_load_s": backend.model_load_s,
                        "batch_stats": backend.stats(),
                    })
                collector.log({"schema": "perf_session_14156/1", "event": "session_end",
                               "session_id": sid, "t": time.perf_counter(),
                               "elapsed_s": elapsed, "status": "done",
                               "verdict": rec.get("verdict"),
                               "local": rec.get("local_manipulation"),
                               "order": rec.get("executed_order"),
                               "expert_calls": rec.get("expert_calls"),
                               "model_turns": rec.get("model_turns"),
                               "synthesis_status": rec.get("synthesis_status")})
                if args.release_mode == "per_sample":
                    _release()
                return index, rec, None
            except Exception as exc:  # noqa: BLE001
                failure = {"sample_id": sid, "error": f"{type(exc).__name__}: {exc}",
                           "elapsed_s": round(time.perf_counter() - t0, 3),
                           "timestamp": datetime.now().isoformat(timespec="seconds")}
                collector.log({"schema": "perf_session_14156/1", "event": "session_end",
                               "session_id": sid, "t": time.perf_counter(),
                               "elapsed_s": failure["elapsed_s"], "status": "failed",
                               "error": failure["error"]})
                if args.release_mode == "per_sample":
                    _release()
                return index, None, failure
        finally:
            backend.session_exit()

    try:
        with ThreadPoolExecutor(max_workers=int(args.concurrency)) as pool:
            futures = [pool.submit(run_one, i, s) for i, s in enumerate(samples)]
            for fut in as_completed(futures):
                index, rec, failure = fut.result()
                if rec is not None:
                    records[index] = rec
                    with (out / "records.jsonl").open("a", encoding="utf-8") as fh:
                        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    print(f"[{index+1}/{len(samples)}] {rec['sample_id']} "
                          f"{rec['verdict']}/{rec['local_manipulation']} "
                          f"calls={rec['executed_order']} turns={rec['model_turns']} "
                          f"elapsed={rec['elapsed_s']}s", flush=True)
                else:
                    failures.append(failure)
                    with (out / "failures.jsonl").open("a", encoding="utf-8") as fh:
                        fh.write(json.dumps(failure, ensure_ascii=False) + "\n")
                    print(f"[{index+1}/{len(samples)}] {failure['sample_id']} "
                          f"FAILED: {failure['error']}", flush=True)
    finally:
        backend.close()
    backend_summary = backend.stats()
    records = [r for r in records if r is not None]
    (out / "records.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _write_json(out / "failures.json", failures)
    _write_json(out / "backend_stats.json", backend_summary)
    return records, failures, backend_summary


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path,
                        default=ROOT / "sft_data/inference_acceleration_14156_20261220/samples_12.json")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--mode", choices=("fast", "deep"), default=None,
                        help="required unless a profile providing mode is used")
    parser.add_argument("--profile", choices=tuple(RUNNER_PROFILES), default=None,
                        help="named runtime profile (default: none = existing serial defaults); vLLM deep profiles use scripts/run_deep_profile.py")
    parser.add_argument("--runtime", choices=("baseline", "shared_batch"),
                        default="baseline")
    parser.add_argument("--concurrency", type=int, default=1)
    parser.add_argument("--max-batch", type=int, default=0)
    parser.add_argument("--batch-window-ms", type=float, default=15.0)
    parser.add_argument("--memory-safe", action=argparse.BooleanOptionalAction,
                        default=True)
    parser.add_argument("--image-cache", action="store_true")
    parser.add_argument("--preprocess-cache", action="store_true")
    parser.add_argument("--prefix-cache", action="store_true",
                        help="§14.160 experimental session prefix/KV cache for baseline Transformers runtime")
    parser.add_argument("--memory-profile", choices=("auto", "legacy32", "dynamic48"),
                        default="auto")
    parser.add_argument("--length-similarity-ratio", type=float, default=2.0)
    parser.add_argument("--expert-reserve-gb", type=float, default=0.0)
    parser.add_argument("--no-unpadded-attention", action="store_true")
    parser.add_argument("--cache-dir", type=Path, default=BASELINE_CACHE)
    parser.add_argument("--probe-cache", type=Path,
                        default=ROOT / "sft_data/inference_acceleration_14156_20261220/expert_measurements/probe_cache.json")
    parser.add_argument("--release-mode", choices=("per_sample", "none"),
                        default="per_sample")
    parser.add_argument("--real-experts", action="store_true",
                        help="bypass PROBE/TruFor/PIM caches and run real online experts")
    parser.add_argument("--arm", default="")
    parser.add_argument("--max-samples", type=int, default=0)
    return parser


def resolve_profile_args(parser: argparse.ArgumentParser, args) -> argparse.Namespace:
    explicit_mode = args.mode
    if args.profile:
        try:
            profile = get_profile(args.profile)
        except ValueError as exc:
            parser.error(str(exc))
        if explicit_mode and profile.get("mode") and explicit_mode != profile["mode"]:
            parser.error(
                f"--mode {explicit_mode} conflicts with --profile {args.profile} "
                f"(mode={profile['mode']})")
        apply_profile_to_namespace(args, args.profile)
    elif explicit_mode is None:
        parser.error("the following arguments are required: --mode")
    if args.mode is None:
        parser.error(
            f"--profile {args.profile} does not define --mode; pass --mode explicitly")
    if getattr(args, "prefix_cache", False) and args.runtime != "baseline":
        parser.error("--prefix-cache currently supports --runtime baseline only")
    return args


def parse_args(argv=None) -> argparse.Namespace:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    return resolve_profile_args(parser, args)


def main() -> int:
    args = parse_args()
    if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("set FORENSIC_ALLOW_GPU=1")
    _setup_env(args.cache_dir.resolve())
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / "traces").mkdir(exist_ok=True)
    payload = json.loads(args.samples.read_text(encoding="utf-8"))
    samples = payload["samples"]
    if args.max_samples:
        samples = samples[:args.max_samples]
    if not args.arm:
        args.arm = f"{args.runtime}_{args.mode}_c{args.concurrency}"
    started_at = datetime.now().isoformat(timespec="seconds")
    collector = PerfCollector(out / "perf_calls.jsonl")
    sampler = GpuSampler(0.25)
    env_before = perf_env_info()
    _write_json(out / "run_meta.json", {
        "schema": "inference_accel_run_14156/1",
        "runtime": args.runtime,
        "mode": args.mode,
        "profile": getattr(args, "profile", None),
        "concurrency": int(args.concurrency),
        "max_batch": int(args.max_batch or args.concurrency),
        "batch_window_ms": float(args.batch_window_ms),
        "memory_safe": bool(args.memory_safe),
        "image_cache": bool(args.image_cache),
        "preprocess_cache": bool(getattr(args, "preprocess_cache", False)),
        "prefix_cache": bool(getattr(args, "prefix_cache", False)),
        "memory_profile": str(getattr(args, "memory_profile", "auto")),
        "length_similarity_ratio": float(getattr(args, "length_similarity_ratio", 2.0)),
        "expert_reserve_gb": float(getattr(args, "expert_reserve_gb", 0.0)),
        "release_mode": args.release_mode,
        "real_experts": bool(getattr(args, "real_experts", False)),
        "arm": args.arm,
        "started_at": started_at,
        "samples": [s["sample_id"] for s in samples],
        "cache_dir": str(args.cache_dir.resolve()),
        "probe_cache": (None if bool(getattr(args, "real_experts", False))
                        else str(args.probe_cache.resolve())),
        "env_before": env_before,
    })
    sampler.start()
    t_wall0 = time.perf_counter()
    runtime_meta = {}
    try:
        if args.runtime == "baseline":
            records, failures, fsm = run_baseline(args, samples, out, collector)
            runtime_meta["model_load_s"] = getattr(fsm._mllm, "model_load_s", None)
            runtime_meta["model_identity"] = (fsm._mllm.identity()
                                              if callable(getattr(fsm._mllm, "identity", None))
                                              else {})
        else:
            records, failures, backend_summary = run_optimized(args, samples, out, collector)
            runtime_meta["backend_stats"] = backend_summary
    finally:
        gpu_summary = sampler.stop()
        wall_elapsed = round(time.perf_counter() - t_wall0, 3)
        collector.close()
    meta = json.loads((out / "run_meta.json").read_text(encoding="utf-8"))
    meta.update({
        "finished_at": datetime.now().isoformat(timespec="seconds"),
        "wall_elapsed_s": wall_elapsed,
        "gpu_summary": gpu_summary,
        "n_records": len(records),
        "n_failures": len(failures),
        "runtime_meta": runtime_meta,
        "env_after": perf_env_info(),
        "gpu_samples_file": str(out / "gpu_samples.jsonl"),
    })
    with (out / "gpu_samples.jsonl").open("w", encoding="utf-8") as fh:
        for s in getattr(sampler, "samples", []):
            fh.write(json.dumps(s) + "\n")
    _write_json(out / "run_meta.json", meta)
    _write_json(out / "gpu_summary.json", gpu_summary)
    print(f"done: {out} records={len(records)} failures={len(failures)} "
          f"wall={wall_elapsed}s", flush=True)
    return 0 if not failures and len(records) == len(samples) else 1


if __name__ == "__main__":
    raise SystemExit(main())
