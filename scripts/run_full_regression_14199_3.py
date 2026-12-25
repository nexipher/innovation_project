#!/usr/bin/env python3
"""§14.199.3 staged real regression runner for A2 (fast) and B2 (deep).

Runs only new sessions (280 = 140 A2 + 140 B2); A0/A1/B0/B1 are read-only reused
from §14.198.  Uses the unchanged §14.198 fast_batch_c6 / deep_vllm_d configs
and caches; never edits runtime code/prompts/experts/strategy.
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
sys.path.insert(0, str(FIX))
sys.path.insert(0, str(FIX / "scripts"))

import full_regression_14199_3_common as C  # noqa: E402
from scripts.eval200_14142_common import mask_data, regions_iou  # noqa: E402
from utils.eval_metrics import dual_metrics, rows_from_records  # noqa: E402

EXP = C.EXP
RUN_LOG = EXP / "run.log"
PROGRESS_TXT = EXP / "progress.txt"
PROGRESS_JSONL = EXP / "progress.jsonl"
SEQ = EXP / "sequence_status.json"
VLLM_BIN = "/root/autodl-tmp/vllm_env_14164/bin/vllm"


def ts():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def log(msg):
    EXP.mkdir(parents=True, exist_ok=True)
    with RUN_LOG.open("a", encoding="utf-8") as fh:
        fh.write(f"[{ts()}] {msg}\n")
    print(f"[{ts()}] {msg}", flush=True)


def cache_key_for_batch(batch):
    if batch.startswith("orig60"):
        return "orig60"
    if "pilot50" in batch:
        return "pilot50"
    return "eval30"


def build_command(arm, batch, out_dir):
    man = C.BATCH_MANIFESTS[batch]
    meta = C.ARM_META[arm]
    cache_key = cache_key_for_batch(batch)
    cache = C.CACHES[cache_key]
    arm_tag = f"{arm}_14199_3_{batch}"
    if meta["mode"] == "fast":
        cmd = [
            sys.executable, str(FIX / "scripts/run_fast_batch_c6.py"),
            "--samples", str(man), "--out", str(out_dir),
            "--probe-cache", cache["probe_cache"],
            "--cache-dir", cache["cache_dir"],
            "--arm", arm_tag,
        ]
        env = dict(os.environ)
        env["FORENSIC_ALLOW_GPU"] = "1"
        env["PYTHONUNBUFFERED"] = "1"
        return cmd, env
    cmd = [
        sys.executable, str(FIX / "scripts/run_vllm_14160.py"),
        "--samples", str(man), "--out", str(out_dir),
        "--mode", "deep", "--runtime", "vllm_http", "--concurrency", "4",
        "--arm", arm_tag,
        "--vllm-bin", VLLM_BIN,
        "--model-id", "Qwen/Qwen3-VL-8B-Instruct",
        "--model-revision", "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
        "--served-model-name", "qwen3-vl-8b",
        "--max-model-len", "65536", "--gpu-memory-utilization", "0.78",
        "--max-num-seqs", "4", "--max-num-batched-tokens", "8192",
        "--limit-images", "16", "--mm-processor-cache-gb", "4.0",
        "--enable-prefix-caching", "--batch-invariant",
        "--attention-backend", "FLASH_ATTN", "--seed", "0",
        "--cache-dir", cache["cache_dir"],
        "--probe-cache", cache["probe_cache"],
        "--log-submit-events",
    ]
    env = dict(os.environ)
    env["PYTHONUNBUFFERED"] = "1"
    return cmd, env


def validate_batch(out_dir, arm, batch, samples):
    """Validate complete batch outputs against expected manifest/config/prompts."""
    if not out_dir.exists():
        return {"ok": False, "errors": ["out_dir_missing"]}
    recs = C.load_records_from_dir(out_dir)
    failures = C.jload(out_dir / "failures.json", []) or []
    if not isinstance(failures, list):
        failures = [failures]
    expected_ids = [s["sample_id"] for s in samples]
    errors = []
    if len(recs) != len(expected_ids):
        errors.append(f"records_count={len(recs)} expected={len(expected_ids)}")
    if set(recs) != set(expected_ids):
        errors.append("sample_id_set_mismatch")
    if failures:
        errors.append(f"failures={len(failures)}")
    meta = C.jload(out_dir / "run_meta.json", {}) or {}
    am = C.ARM_META[arm]
    mode = am["mode"]
    expected_meta = ({"runtime": "shared_batch", "mode": "fast",
                      "profile": "fast_batch_c6", "concurrency": 6,
                      "max_batch": 6, "batch_window_ms": 500.0,
                      "memory_safe": True, "image_cache": True,
                      "preprocess_cache": True, "prefix_cache": False,
                      "release_mode": "none", "real_experts": False}
                     if mode == "fast" else
                     {"runtime": "vllm_http", "backend": "vllm_http",
                      "mode": "deep", "concurrency": 4,
                      "vllm_version": "0.35.0",
                      "model_id": "Qwen/Qwen3-VL-8B-Instruct",
                      "model_revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
                      "enable_prefix_caching": True, "batch_invariant": True,
                      "attention_backend": "FLASH_ATTN", "max_model_len": 65536,
                      "gpu_memory_utilization": 0.78, "max_num_seqs": 4,
                      "max_num_batched_tokens": 8192, "limit_images": 16,
                      "mm_processor_cache_gb": 4.0, "seed": 0,
                      "served_model_name": "qwen3-vl-8b",
                      "real_experts": False})
    for k, v in expected_meta.items():
        if meta.get(k) != v:
            errors.append(f"run_meta.{k}={meta.get(k)!r} expected={v!r}")
    cache_key = cache_key_for_batch(batch)
    cache = C.CACHES[cache_key]
    if str(meta.get("cache_dir")) != cache["cache_dir"]:
        errors.append("run_meta.cache_dir_mismatch")
    if str(meta.get("probe_cache")) != cache["probe_cache"]:
        errors.append("run_meta.probe_cache_mismatch")
    if meta.get("samples") != expected_ids:
        errors.append("run_meta.samples_mismatch")
    if not str(meta.get("arm", "")).startswith(f"{arm}_14199_3_"):
        errors.append(f"run_meta.arm_mismatch:{meta.get('arm')}")
    sample_map = {s["sample_id"]: s for s in samples}
    prompt_ok = init_ok = trace_ok = image_ok = final_ok = 0
    for sid, rec in recs.items():
        tr = C.trace_of(rec)
        if not tr:
            errors.append(f"missing_trace:{sid}")
            continue
        trace_ok += 1
        md = tr.get("metadata") or {}
        sp = (md.get("system_prompt") or {}).get("text") if isinstance(md.get("system_prompt"), dict) else ""
        ph = C.sha256_text(sp or "")[:16]
        if ph == am["prompt_hash"]:
            prompt_ok += 1
        else:
            errors.append(f"prompt_hash:{sid}:{ph}")
        conv = tr.get("conversations") or []
        first = conv[0].get("value") if conv and isinstance(conv[0], dict) else None
        if first == am["initial_user"]:
            init_ok += 1
        else:
            errors.append(f"initial_user:{sid}")
        tp = str(tr.get("image_path") or "")
        if Path(tp).resolve() == Path(sample_map[sid]["path"]).resolve():
            image_ok += 1
        else:
            errors.append(f"image_path:{sid}")
        if isinstance(tr.get("final_verdict"), dict) and tr["final_verdict"].get("verdict"):
            final_ok += 1
        else:
            errors.append(f"missing_final_verdict:{sid}")
    return {
        "ok": not errors, "errors": errors[:50],
        "n_errors": len(errors), "records": len(recs),
        "failures": len(failures), "prompt_ok": prompt_ok,
        "initial_ok": init_ok, "trace_ok": trace_ok,
        "image_path_ok": image_ok, "final_ok": final_ok,
        "run_meta_config": expected_meta,
    }


def stats_from_recs(recs):
    st = C.aggregate_records(recs)
    els = st.pop("elapsed_s")
    st["elapsed_mean_s"] = round(statistics.mean(els), 3) if els else None
    st["elapsed_median_s"] = round(statistics.median(els), 3) if els else None
    if els:
        s = sorted(els)
        k = 0.9 * (len(s) - 1)
        lo, hi = int(k), min(len(s) - 1, int(k) + 1)
        st["elapsed_p90_s"] = round(s[lo] + (s[hi] - s[lo]) * (k - lo), 3)
    else:
        st["elapsed_p90_s"] = None
    st["peak_vram_gb"] = max((float((mc.get("generation_stats") or {}).get("peak_vram_gb") or 0)
                              for r in recs.values() for mc in (r.get("model_calls") or [])),
                             default=0.0) if isinstance(recs, dict) else 0.0
    return st


def compute_stage_metrics(stage, arm, task_set):
    """Compute raw/formal dual metrics for all comparison arms on stage task set."""
    truth = C.load_truth()
    subset = {sid: s for sid, s in truth.items() if s.get("task_set") == task_set}
    labeled = {sid: s for sid, s in subset.items() if bool(s.get("score_primary"))
               and s.get("truth_overall") and s.get("truth_local")}
    mask_cache = {sid: (mask_data(s) if s.get("mask_path") else None)
                  for sid, s in truth.items()}

    def iou_calc(regions, sample):
        md = mask_cache.get(sample.get("sample_id"))
        if md is None:
            return {"iou_bbox": None, "iou_mask": None, "hit": False}
        return regions_iou(regions or [], md)

    arms = (("A0", "A1", "A2") if task_set == "orig60" and C.ARM_META[arm]["mode"] == "fast"
            else ("B0", "B1", "B2") if task_set == "orig60"
            else ("A0", "A1", "A2") if C.ARM_META[arm]["mode"] == "fast"
            else ("B0", "B1", "B2"))
    out = {}
    for a in arms:
        entries = C.load_arm_entries(a, samples_filter=set(labeled))
        recs = {}
        for sid in labeled:
            if sid in entries:
                recs[sid] = entries[sid]["record"]
        if len(recs) != len(labeled):
            out[a] = {"available": False, "records": len(recs),
                      "expected": len(labeled)}
            continue
        # rows_from_records needs trace_loader keyed by record; use simple closure cache
        trace_cache = {}
        def trace_loader(rec):
            sid = rec.get("sample_id")
            if sid not in trace_cache:
                trace_cache[sid] = C.trace_of(rec)
            return trace_cache[sid]
        rows = rows_from_records([recs[sid] for sid in labeled],
                                 labeled, trace_loader=trace_loader)
        dm = dual_metrics(rows, iou_calculator=iou_calc)
        # cost/protocol stats
        cost = stats_from_recs(recs)
        files_data = {}
        for sid, rec in recs.items():
            tr = trace_loader(rec)
            meta = tr.get("metadata") or {}
            mcs = meta.get("model_calls") or rec.get("model_calls") or []
            first_invalid = bool(mcs) and not bool(mcs[0].get("valid", True))
            files_data[sid] = {
                "first_attempt_invalid": first_invalid,
                "attempts": len(mcs),
                "format_retries": int(rec.get("format_retries") or 0),
                "validation_failed": bool(rec.get("verdict_validation_failed")
                                          or (rec.get("verdict_validation") or {}).get("status") == "failed"),
                "synthesis_status": rec.get("synthesis_status"),
            }
        out[a] = {
            "available": True, "records": len(recs),
            "dual_metrics": dm, "cost": cost,
            "protocol": {
                "sessions_with_first_attempt_invalid": sum(
                    1 for v in files_data.values() if v["first_attempt_invalid"]),
                "sessions_with_format_retry": sum(
                    1 for v in files_data.values() if v["format_retries"] > 0),
                "format_retries_total": sum(v["format_retries"] for v in files_data.values()),
                "truncated_calls": cost["truncations"],
                "validation_failures": cost["validation_failures"],
                "protocol_violations": sum(int(r.get("protocol_violations") or 0)
                                           for r in recs.values()),
                "synthesis_done": sum(1 for v in files_data.values()
                                      if v["synthesis_status"] in ("done", "completed")),
            },
        }
    return out


def write_sequence(stage, stage_name, status, batches_summary, extra=None):
    data = C.jload(SEQ, {}) or {"schema": "full_regression_14199_3_sequence/1", "stages": []}
    stages = [s for s in data.get("stages", []) if int(s.get("stage", -1)) != int(stage)]
    entry = {"stage": int(stage), "name": stage_name, "status": status,
             "updated_at": ts()}
    if batches_summary:
        entry["batches"] = batches_summary
    if extra:
        entry.update(extra)
    stages.append(entry)
    stages.sort(key=lambda x: int(x.get("stage", 0)))
    data.update({"updated_at": ts(), "current_stage": int(stage),
                 "current_stage_name": stage_name, "status": status,
                 "stages": stages})
    C.jwrite(SEQ, data)


def run_stage(stage, force=False):
    arm, batches = C.STAGE_BATCHES[stage]
    stage_name = C.STAGE_NAMES[stage]
    task_set = "orig60" if stage in (1, 2) else "cross80"
    log(f"stage {stage} {stage_name} start arm={arm} batches={batches}")
    batches_summary = []
    stage_started = time.time()
    for batch in batches:
        samples = C.load_manifest_samples(C.BATCH_MANIFESTS[batch])
        out_dir = C.new_arm_dir(arm, batch)
        out_dir.mkdir(parents=True, exist_ok=True)
        bs_path = out_dir / "batch_status.json"
        if not force and bs_path.exists():
            prev = C.jload(bs_path, {}) or {}
            if prev.get("status") == "completed":
                chk = validate_batch(out_dir, arm, batch, samples)
                if chk["ok"]:
                    log(f"skip completed valid batch {arm}/{batch}")
                    batches_summary.append({**prev, "resumed": True})
                    continue
        cmd, env = build_command(arm, batch, out_dir)
        log(f"batch {arm}/{batch} n={len(samples)} cmd={' '.join(cmd)}")
        runner_log = out_dir / "runner.log"
        t0 = time.time()
        with runner_log.open("w", encoding="utf-8") as lf:
            proc = subprocess.Popen(cmd, cwd=str(FIX), env=env,
                                    stdout=lf, stderr=subprocess.STDOUT)
            last_prog = 0.0
            while proc.poll() is None:
                now = time.time()
                if now - last_prog >= 15:
                    last_prog = now
                    done = len(C.load_records_from_dir(out_dir))
                    cur = ""
                    rj = out_dir / "records.jsonl"
                    if rj.exists():
                        lines = [x for x in rj.read_text(encoding="utf-8", errors="ignore").splitlines()
                                 if x.strip()]
                        if lines:
                            try:
                                cur = json.loads(lines[-1]).get("sample_id", "")
                            except Exception:  # noqa: BLE001
                                pass
                    msg = (f"[{ts()}] stage={stage} {stage_name} arm={arm} batch={batch} "
                           f"done={done}/{len(samples)} last={cur} "
                           f"elapsed={round(now-t0,1)}s")
                    log(msg)
                    with PROGRESS_JSONL.open("a", encoding="utf-8") as pf:
                        pf.write(json.dumps({"timestamp": ts(), "stage": stage,
                                             "stage_name": stage_name, "arm": arm,
                                             "batch": batch, "done": done,
                                             "total": len(samples),
                                             "current_sample_id": cur,
                                             "elapsed_s": round(now-t0, 1)},
                                            ensure_ascii=False) + "\n")
                    PROGRESS_TXT.write_text(msg + "\n", encoding="utf-8")
                time.sleep(2.0)
            rc = proc.returncode
        wall_s = round(time.time() - t0, 3)
        chk = validate_batch(out_dir, arm, batch, samples)
        recs = C.load_records_from_dir(out_dir)
        st = stats_from_recs(recs)
        status = "completed" if (rc == 0 and chk["ok"]) else "failed"
        bs = {
            "schema": "full_regression_14199_3_batch_status/1",
            "stage": stage, "arm": arm, "batch": batch,
            "dir": str(out_dir.relative_to(EXP)),
            "manifest": str(C.BATCH_MANIFESTS[batch].relative_to(EXP)),
            "n": len(samples), "records": len(recs),
            "failures": chk["failures"], "rc": rc, "status": status,
            "wall_s": wall_s, "started_at": datetime.fromtimestamp(t0).astimezone().isoformat(timespec="seconds"),
            "finished_at": ts(), "stats": st,
            "validation": chk,
        }
        C.jwrite(bs_path, bs)
        log(f"batch {arm}/{batch} {status} rc={rc} records={len(recs)}/{len(samples)} "
            f"failures={chk['failures']} wall={wall_s}s errors={chk['errors'][:3]}")
        batches_summary.append(bs)
        if status != "completed":
            write_sequence(stage, stage_name, "failed", batches_summary, {"arm": arm})
            raise SystemExit(f"batch failed: {arm}/{batch} rc={rc} errors={chk['errors'][:5]}")
    # arm index + stage summary
    C.write_arm_index(arm)
    stage_metrics = compute_stage_metrics(stage, arm, task_set)
    batches_wall = round(sum(float(b.get("wall_s") or 0) for b in batches_summary), 3)
    stage_summary = {
        "schema": "full_regression_14199_3_stage/1",
        "stage": stage, "name": stage_name, "arm": arm, "mode": C.ARM_META[arm]["mode"],
        "task_set": task_set, "generated_at": ts(),
        "wall_s": round(time.time() - stage_started, 3),
        "batches_wall_s": batches_wall,
        "new_sessions": sum(b.get("records", 0) for b in batches_summary),
        "batches": batches_summary,
        "comparison_metrics": stage_metrics,
    }
    C.jwrite(EXP / "analysis" / f"stage{stage}_{stage_name}.json", stage_summary)
    write_sequence(stage, stage_name, "completed", batches_summary, {"arm": arm})
    log(f"stage {stage} {stage_name} completed new_sessions={stage_summary['new_sessions']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", type=int, choices=(1, 2, 3, 4), required=True)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    run_stage(args.stage, force=args.force)


if __name__ == "__main__":
    main()
