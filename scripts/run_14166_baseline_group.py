#!/usr/bin/env python3
"""§14.166 A group: one-process Transformers serial baseline, four fixed
batches (1-50..151-200), model loaded once, sample-level resume."""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

EXP_DEFAULT = ROOT / "sft_data/inference_acceleration_14166_20261221"
CACHE_DIR = ROOT / "sft_data/five_dataset_200_20260808/cache"  # placeholder fixed below
CACHE_DIR = ROOT / "sft_data/five_dataset_200_20261208/cache"
BATCHES = (1, 2, 3, 4)


def now_iso():
    return datetime.now().isoformat(timespec="seconds")


def write_json(path: Path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def load_json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def gpu_summary(samples, interval=0.25):
    if not samples:
        return {"n": 0, "gpu_util_mean": None, "gpu_util_max": None,
                "mem_used_mb_mean": None, "mem_used_mb_max": None}
    utils = [s["gpu_util_pct"] for s in samples]
    mems = [s["mem_used_mb"] for s in samples]
    us = sorted(utils); ms = sorted(mems)
    return {
        "n": len(samples), "interval_s": interval,
        "gpu_util_mean": round(sum(utils) / len(utils), 2),
        "gpu_util_p50": us[len(us) // 2],
        "gpu_util_p95": us[min(len(us) - 1, int(0.95 * (len(us) - 1)))],
        "gpu_util_max": max(utils),
        "mem_used_mb_mean": round(sum(mems) / len(mems), 1),
        "mem_used_mb_max": max(mems),
        "mem_total_mb": samples[-1].get("mem_total_mb"),
    }


def existing_records(out: Path, expected_ids):
    recs = []
    p = out / "records.json"
    if p.exists():
        try:
            recs = json.loads(p.read_text(encoding="utf-8")) or []
        except Exception:  # noqa: BLE001
            recs = []
    if not recs:
        p = out / "records.jsonl"
        if p.exists():
            for line in p.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                try:
                    recs.append(json.loads(line))
                except Exception:  # noqa: BLE001
                    pass
    by = {r.get("sample_id"): r for r in recs if isinstance(r, dict)
          and r.get("sample_id") in expected_ids}
    return by


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", default="A")
    ap.add_argument("--exp-dir", default=str(EXP_DEFAULT))
    args = ap.parse_args()
    if args.group != "A":
        raise SystemExit("baseline group runner only supports --group A")
    exp = Path(args.exp_dir).resolve()
    group_dir = exp / args.group
    group_dir.mkdir(parents=True, exist_ok=True)
    probe_cache_path = exp / "expert_cache/probe_cache.json"
    if not probe_cache_path.exists():
        raise SystemExit(f"missing probe cache {probe_cache_path}")
    payload = load_json(exp / "samples_200.json")
    samples_all = payload["samples"]
    samples_by_id = {s["sample_id"]: s for s in samples_all}
    manifests = {}
    for b in BATCHES:
        m = load_json(exp / f"samples_batch{b}.json")
        manifests[b] = m["samples"]

    # determine pending work
    pending = {}
    existing_by_batch = {}
    for b in BATCHES:
        out = group_dir / f"batch{b}"
        out.mkdir(parents=True, exist_ok=True)
        (out / "traces").mkdir(exist_ok=True)
        ids = [s["sample_id"] for s in manifests[b]]
        ex = existing_records(out, set(ids))
        existing_by_batch[b] = ex
        missing = [sid for sid in ids if sid not in ex]
        if missing:
            pending[b] = missing
    if not pending:
        print("[A] all 4 batches already complete; nothing to run", flush=True)
        # ensure progress and group meta if missing
        try:
            import progress_14166
            progress_14166.update_progress(exp)
        except Exception as exc:  # noqa: BLE001
            print(f"[A] progress update warning: {exc}", flush=True)
        return 0

    os.environ["FORENSIC_ALLOW_GPU"] = "1"
    import mllm.qwen3_client as q3
    from main import build_pipeline
    from mllm.perf_profile import GpuSampler, PerfCollector, ProfiledQwen3VLClient, perf_env_info
    from scripts.eval200_14142_common import install_timing, load_probe_cache
    from scripts.run_perf_14156 import _record_from_run, _release, _sample_path, _setup_env
    from utils.logger import SessionLogger

    _setup_env(CACHE_DIR)
    probe_cache = load_probe_cache(probe_cache_path)
    missing_probe = [s["sample_id"] for s in samples_all if s["sample_id"] not in probe_cache]
    if missing_probe:
        raise SystemExit(f"probe cache missing {missing_probe[:3]}")

    group_started_at = now_iso()
    t_group0 = time.perf_counter()
    sampler = GpuSampler(0.25)
    sampler.start()
    env_before = perf_env_info()

    # build pipeline once (model weights lazy-load on first session)
    t_build0 = time.perf_counter()
    orig_cls = q3.Qwen3VLClient
    q3.Qwen3VLClient = ProfiledQwen3VLClient
    try:
        fsm = build_pipeline(
            "qwen", greedy=True, inference_mode="non-thinking",
            local_files_only=True, tools=("probe", "trufor", "pim"),
            request_mode="deep", first_look=False, fast_first_look=False,
            fast_real_guard=False, last_check=True, candidate_exclusion=True)
    finally:
        q3.Qwen3VLClient = orig_cls
    pipeline_build_s = round(time.perf_counter() - t_build0, 3)
    holder = {"sample_id": None}
    timings = install_timing(fsm, holder, probe_cache)
    model_load_s_recorded = False
    model_load_s_value = None
    batch_entries = []
    try:
        for b in BATCHES:
            if b not in pending:
                print(f"[A/batch{b}] already complete; skip", flush=True)
                continue
            out = group_dir / f"batch{b}"
            ids = [s["sample_id"] for s in manifests[b]]
            by_id = {s["sample_id"]: s for s in manifests[b]}
            old_recs = dict(existing_by_batch[b])
            old_perf = ""
            if (out / "perf_calls.jsonl").exists():
                old_perf = (out / "perf_calls.jsonl").read_text(encoding="utf-8")
            old_failures = load_json(out / "failures.json", []) or []
            old_failures = [f for f in old_failures if f.get("sample_id") not in old_recs]
            collector = PerfCollector(out / "perf_calls.jsonl")
            if old_perf:
                (out / "perf_calls.jsonl").write_text(old_perf, encoding="utf-8")
            arm = f"14166_A_batch{b}"
            ns = SimpleNamespace(runtime="baseline", concurrency=1, mode="deep", arm=arm,
                                 release_mode="per_sample")
            (out / "records.jsonl").write_text("", encoding="utf-8")
            (out / "failures.jsonl").write_text("", encoding="utf-8")
            batch_started_at = now_iso()
            t_batch0 = time.perf_counter()
            gpu_idx0 = len(sampler.samples)
            new_records = {}
            failures = list(old_failures)
            batch_meta = {
                "schema": "inference_accel_166_baseline_batch/1",
                "group": "A", "batch": b, "runtime": "baseline", "concurrency": 1,
                "mode": "deep", "release_mode": "per_sample", "arm": arm,
                "samples": [s["sample_id"] for s in manifests[b]],
                "started_at": batch_started_at,
                "cache_dir": str(CACHE_DIR.resolve()),
                "probe_cache": str(probe_cache_path.resolve()),
                "max_new_tokens_investigation": 2048,
                "max_new_tokens_synthesis": 1024,
                "resolved_existing_n": len(old_recs),
                "pending_n": len(pending[b]),
                "env_before": env_before,
            }
            write_json(exp / "logs" / f"A_batch{b}.cmd.json", {
                "group": "A", "batch": b, "kind": "baseline",
                "note": "in-process multi-batch A group (model loaded once); no per-batch subprocess",
                "pipeline_build_s": pipeline_build_s,
                "cache_dir": str(CACHE_DIR), "probe_cache": str(probe_cache_path),
            })
            failed = False
            run_meta_now = dict(batch_meta)
            for i, sid in enumerate(ids, 1):
                if sid in old_recs:
                    continue
                sample = by_id[sid]
                logger = SessionLogger(sft_dir=str(out / "traces"))
                fsm._logger = logger
                holder["sample_id"] = sid
                timings.clear()
                fsm._mllm.perf_collector = collector
                fsm._mllm.perf_session_id = sid
                fsm._mllm._perf_kind = "investigation"
                fsm._mllm._perf_protocol_mode = "normal"
                collector.log({"schema": "perf_session_14156/1", "event": "session_start",
                               "session_id": sid, "t": time.perf_counter(),
                               "mode": "deep", "runtime": "baseline", "concurrency": 1})
                t0 = time.perf_counter()
                try:
                    result = fsm.run(str(_sample_path(sample)), ground_truth=sample["label"])
                    elapsed = round(time.perf_counter() - t0, 3)
                    trace_path = Path(result["sft_data_path"]).resolve()
                    trace = json.loads(trace_path.read_text(encoding="utf-8"))
                    sample_timings = [dict(x) for x in timings if x.get("sample_id") == sid]
                    ml_now = getattr(fsm._mllm, "model_load_s", None)
                    if not model_load_s_recorded and ml_now is not None:
                        model_load_s_value = float(ml_now)
                        model_load_s_recorded = True
                        runtime_meta = {"model_load_s": model_load_s_value,
                                        "pipeline_build_s": pipeline_build_s}
                    else:
                        runtime_meta = {"model_load_s": None,
                                        "pipeline_build_s": pipeline_build_s}
                    rec = _record_from_run(sample, ns, result, trace_path, trace,
                                           elapsed, sample_timings, runtime_meta=runtime_meta)
                    new_records[sid] = rec
                    merged_ids = [sid2 for sid2 in ids
                                  if sid2 in old_recs or sid2 in new_records]
                    merged = [old_recs.get(sid2) or new_records.get(sid2) for sid2 in merged_ids]
                    write_json(out / "records.json", merged)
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
                    print(f"[A/batch{b} {len(old_recs)+len(new_records)}/{len(ids)}] {sid} "
                          f"{rec['verdict']}/{rec['local_manipulation']} "
                          f"calls={rec['executed_order']} turns={rec['model_turns']} "
                          f"elapsed={elapsed}s", flush=True)
                except Exception as exc:  # noqa: BLE001
                    failure = {"sample_id": sid, "error": f"{type(exc).__name__}: {exc}",
                               "elapsed_s": round(time.perf_counter() - t0, 3),
                               "timestamp": now_iso()}
                    failures.append(failure)
                    with (out / "failures.jsonl").open("a", encoding="utf-8") as fh:
                        fh.write(json.dumps(failure, ensure_ascii=False) + "\n")
                    collector.log({"schema": "perf_session_14156/1", "event": "session_end",
                                   "session_id": sid, "t": time.perf_counter(),
                                   "elapsed_s": failure["elapsed_s"], "status": "failed",
                                   "error": failure["error"]})
                    print(f"[A/batch{b}] {sid} FAILED: {failure['error']}", flush=True)
                    failed = True
                finally:
                    _release()
                if failed:
                    break
            batch_wall = round(time.perf_counter() - t_batch0, 3)
            batch_finished_at = now_iso()
            collector.close()
            merged_ids = [sid2 for sid2 in ids if sid2 in old_recs or sid2 in new_records]
            merged = [old_recs.get(sid2) or new_records.get(sid2) for sid2 in merged_ids]
            write_json(out / "records.json", merged)
            (out / "records.jsonl").write_text(
                "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in merged), encoding="utf-8")
            write_json(out / "failures.json", failures)
            (out / "failures.jsonl").write_text(
                "".join(json.dumps(f, ensure_ascii=False) + "\n" for f in failures),
                encoding="utf-8")
            batch_samples = sampler.samples[gpu_idx0:]
            b_gpu = gpu_summary(batch_samples)
            with (out / "gpu_samples.jsonl").open("w", encoding="utf-8") as fh:
                for x in batch_samples:
                    fh.write(json.dumps(x) + "\n")
            write_json(out / "gpu_summary.json", b_gpu)
            batch_meta.update({
                "finished_at": batch_finished_at,
                "wall_elapsed_s": batch_wall,
                "n_records": len(merged),
                "n_failures": len(failures),
                "failures": failures[:5],
                "gpu_summary": b_gpu,
                "model_load_s": model_load_s_value if b == 1 else 0.0,
                "runtime_meta": {
                    "model_load_s": model_load_s_value,
                    "pipeline_build_s": pipeline_build_s,
                    "group_model_load_charged_to_batch1": True,
                },
                "env_after": perf_env_info(),
                "gpu_samples_file": str(out / "gpu_samples.jsonl"),
                "ok": (not failures and len(merged) == len(ids)),
            })
            write_json(out / "run_meta.json", batch_meta)
            b_entry = {
                "batch": f"batch{b}", "out": str(out.relative_to(ROOT)) if ROOT in out.parents else str(out),
                "manifest": f"samples_batch{b}.json",
                "samples_n": len(ids), "records_n": len(merged),
                "failures_n": len(failures), "ok": batch_meta["ok"],
                "started_at": batch_started_at, "finished_at": batch_finished_at,
                "batch_wall_s": batch_wall, "wall_elapsed_s": batch_wall,
            }
            batch_entries.append(b_entry)
            try:
                import progress_14166
                progress_14166.update_progress(exp)
            except Exception as exc:  # noqa: BLE001
                print(f"[A] progress update warning: {exc}", flush=True)
            print(f"[{'DONE' if batch_meta['ok'] else 'FAIL'}] A/batch{b}: "
                  f"records={len(merged)}/{len(ids)} fails={len(failures)} wall={batch_wall}s",
                  flush=True)
            if failed or not batch_meta["ok"]:
                raise RuntimeError(f"A batch{b} failed: records={len(merged)}/{len(ids)} failures={failures[:1]}")
        # finalize group
        total_wall = round(time.perf_counter() - t_group0, 3)
        gpu_all = sampler.stop()
        with (group_dir / "gpu_samples.jsonl").open("w", encoding="utf-8") as fh:
            for x in sampler.samples:
                fh.write(json.dumps(x) + "\n")
        write_json(group_dir / "gpu_summary.json", gpu_all)
        # include any skipped batches in batch_entries from existing run_meta
        all_batches = []
        recs_all = []
        fails_all = []
        for b in BATCHES:
            out = group_dir / f"batch{b}"
            rm = load_json(out / "run_meta.json", {}) or {}
            ids = [s["sample_id"] for s in manifests[b]]
            by = existing_records(out, set(ids))
            recs = [by[sid] for sid in ids if sid in by]
            fs = load_json(out / "failures.json", []) or []
            recs_all += recs; fails_all += fs
            all_batches.append({
                "batch": f"batch{b}", "out": str(out.relative_to(ROOT)) if ROOT in out.parents else str(out),
                "manifest": f"samples_batch{b}.json", "samples_n": len(ids),
                "records_n": len(recs), "failures_n": len(fs),
                "ok": (not fs and len(recs) == len(ids)),
                "started_at": rm.get("started_at"), "finished_at": rm.get("finished_at"),
                "batch_wall_s": rm.get("wall_elapsed_s"),
                "wall_elapsed_s": rm.get("wall_elapsed_s"),
            })
        batch_wall_span = round(sum(float(b.get("batch_wall_s") or 0) for b in all_batches), 3)
        gm = {
            "schema": "inference_accel_166_group_meta/1",
            "group": "A", "kind": "baseline", "status": "completed",
            "runtime": "baseline", "concurrency": 1, "release_mode": "per_sample",
            "started_at": group_started_at, "finished_at": now_iso(),
            "cold_start_s": None,
            "model_load_s": model_load_s_value,
            "pipeline_build_s": pipeline_build_s,
            "model_load_s_per_batch": [model_load_s_value if b == 1 else 0.0 for b in BATCHES],
            "total_wall_s": total_wall,
            "batch_wall_s": batch_wall_span,
            "inter_batch_gap_s": 0.0,
            "batches": all_batches,
            "records_n": len(recs_all), "failures_n": len(fails_all),
            "samples_n": sum(b["samples_n"] for b in all_batches),
            "enable_prefix_caching": False,
            "max_num_seqs": 1,
            "max_new_tokens_investigation": 2048,
            "max_new_tokens_synthesis": 1024,
            "cache_dir": str(CACHE_DIR.resolve()),
            "probe_cache": str(probe_cache_path.resolve()),
            "gpu_summary_full_group": gpu_all,
            "note": "Single process/model load across all four A batches; release-mode per_sample; prefix cache disabled.",
        }
        write_json(group_dir / "group_meta.json", gm)
        try:
            import progress_14166
            progress_14166.update_progress(exp)
        except Exception as exc:  # noqa: BLE001
            print(f"[A] progress update warning: {exc}", flush=True)
        print(f"[GROUP DONE] A: records={len(recs_all)}/200 failures={len(fails_all)} "
              f"total_wall={total_wall}s batch_wall={batch_wall_span}s "
              f"model_load={model_load_s_value}s gpu_peak={gpu_all.get('mem_used_mb_max')}MB",
              flush=True)
        return 0
    except Exception as exc:  # noqa: BLE001
        try:
            sampler.stop()
        except Exception:  # noqa: BLE001
            pass
        print(f"[STOP] A: {type(exc).__name__}: {exc}", flush=True)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
