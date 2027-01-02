#!/usr/bin/env python3
"""§15.1 cost/storage model for 500..5000 valid B2 trajectories.

Measured baselines come from existing frozen benchmark2000 formal G_auto_deep
and expert_measurements batches; all extrapolations are clearly labelled.
No model/expert/GPU execution is performed.
"""
from __future__ import annotations

import collections
import datetime
import glob
import json
import math
import os
import shutil
import statistics
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sft_data" / "phase15_data_inventory_20270102"
GDIR = ROOT / "sft_data" / "benchmark2000_formal_14200" / "deep" / "G_auto_deep"
EMDIR = ROOT / "sft_data" / "benchmark2000_formal_14200" / "expert_measurements"


def dir_size(path: Path):
    total = 0; files = 0
    for dp, _, fs in os.walk(path):
        for f in fs:
            try:
                total += os.path.getsize(os.path.join(dp, f)); files += 1
            except OSError:
                pass
    return total, files


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    # ---- measured G formal throughput / call profile ----
    n_rec = 0; sids = set(); orders = collections.Counter(); tool_calls = collections.Counter()
    tool_cached = collections.Counter(); syn = collections.Counter(); verdict = collections.Counter()
    local = collections.Counter(); vfail = 0; label_nonnull = 0
    sum_end = 0.0; sum_elapsed = 0.0; sum_syn = 0.0; max_end = 0.0
    for p in sorted(GDIR.glob("batch*/records.jsonl")):
        for line in open(p):
            if not line.strip():
                continue
            r = json.loads(line); n_rec += 1; sids.add(r["sample_id"])
            eo = tuple(r.get("executed_order") or []); orders[eo] += 1
            for t in eo: tool_calls[t] += 1
            for e in r.get("expert_timings") or []:
                tool_cached[(e.get("tool"), bool(e.get("cached")))] += 1
            syn[r.get("synthesis_status")] += 1
            verdict[r.get("verdict")] += 1
            local[r.get("local_manipulation")] += 1
            if r.get("verdict_validation_failed"): vfail += 1
            if r.get("label") is not None: label_nonnull += 1
            sum_end += float(r.get("end_to_end_elapsed_s") or 0)
            sum_elapsed += float(r.get("elapsed_s") or 0)
            sum_syn += float(r.get("synthesis_elapsed_s") or 0)
            max_end = max(max_end, float(r.get("end_to_end_elapsed_s") or 0))
    batch_walls = []; starts = []; finishes = []; gpu_max = []; gpu_mean_max = []
    for p in sorted(GDIR.glob("batch*/run_meta.json")):
        m = json.load(open(p))
        if m.get("wall_elapsed_s"): batch_walls.append(m["wall_elapsed_s"])
        if m.get("started_at"): starts.append(m["started_at"])
        if m.get("finished_at"): finishes.append(m["finished_at"])
    for p in sorted(GDIR.glob("batch*/gpu_summary.json")):
        g = json.load(open(p))
        if g.get("mem_used_mb_max"): gpu_max.append(g["mem_used_mb_max"])
    sum_batch_wall = sum(batch_walls)
    span_s = (datetime.datetime.fromisoformat(max(finishes)) - datetime.datetime.fromisoformat(min(starts))).total_seconds()
    effective_s_per_sample = sum_batch_wall / n_rec
    valid_rate = syn["completed"] / n_rec
    # measured expert compute from A/B/C measurement batches
    expert_meas = {}
    for g in ("A_probe", "B_trufor", "C_pim"):
        elapsed = 0.0; nnew = 0; nrec = 0
        for p in sorted((EMDIR / g).glob("batch*/run_meta.json")):
            m = json.load(open(p))
            elapsed += float(m.get("elapsed_s") or 0)
            nnew += int(m.get("n_new_inferred") or 0)
            nrec += int(m.get("n_records") or 0)
        expert_meas[g] = {"sum_elapsed_s": round(elapsed, 2), "n_records": nrec,
                          "s_per_image_including_batch_overhead": round(elapsed / max(1, nrec), 4)}
    expert_cold_s = {
        "probe": expert_meas["A_probe"]["s_per_image_including_batch_overhead"],
        "trufor": expert_meas["B_trufor"]["s_per_image_including_batch_overhead"],
        "pim": expert_meas["C_pim"]["s_per_image_including_batch_overhead"],
    }
    call_rate = {t: tool_calls[t] / n_rec for t in ("probe", "trufor", "pim")}
    cold_expert_s_per_attempt = sum(call_rate[t] * expert_cold_s[t] for t in call_rate)
    # ---- measured storage ----
    deep_bytes, deep_files = dir_size(GDIR)
    # evidence dirs matched by sid suffix
    ev_root = ROOT / "traces" / "evidence"
    by_suffix = {}
    if ev_root.exists():
        want = {s.rsplit("_", 1)[-1] for s in []}
        # build set of sids from trace paths quickly
        sids_set = set()
        for p in sorted(GDIR.glob("batch*/records.jsonl")):
            for line in open(p):
                if not line.strip(): continue
                import re
                m = re.search(r'"trace_path"\s*:\s*"([^"]+)"', line)
                if m:
                    sids_set.add(os.path.basename(m.group(1)).rsplit("_", 1)[-1].replace(".json", ""))
        for d in os.listdir(ev_root):
            suf = d.rsplit("_", 1)[-1]
            if suf in sids_set:
                by_suffix[suf] = d
    ev_bytes = 0; ev_n = 0; ev_max = 0; ev_sizes = []
    for suf, d in by_suffix.items():
        b, _ = dir_size(ev_root / d)
        ev_bytes += b; ev_sizes.append(b); ev_max = max(ev_max, b); ev_n += 1
    expert_bytes = {}
    for g in ("A_probe", "B_trufor", "C_pim"):
        b, _ = dir_size(EMDIR / g)
        expert_bytes[g] = b
    # training JSON compact size from examples
    ex_path = OUT / "anonymized_input_examples.json"
    train_bytes_per_sample = 12000
    if ex_path.exists():
        ex = json.load(open(ex_path))["examples"]
        sizes = [len(json.dumps(e["input"], ensure_ascii=False, separators=(",", ":")).encode()) for e in ex]
        train_bytes_per_sample = int(round(sum(sizes) / len(sizes)))
    disk = shutil.disk_usage(str(ROOT))
    # ---- table ----
    rows = []
    for N in (500, 1000, 2000, 3000, 5000):
        attempts = math.ceil(N / valid_rate)
        b2_gpu_h = attempts * effective_s_per_sample / 3600.0
        exp_gpu_h = attempts * cold_expert_s_per_attempt / 3600.0
        total_gpu_h_cold = b2_gpu_h + exp_gpu_h
        # cache-hit sensitivity: all expert calls served by verified cache => expert 0
        total_gpu_h_all_hit = b2_gpu_h
        # 260 historical eval260 samples upper bound if verified (not guaranteed)
        reuse_upper = min(N, 260)
        reuse_saving_h = reuse_upper * cold_expert_s_per_attempt / 3600.0
        expert_cache_bytes = attempts * (
            (expert_bytes["A_probe"] / n_rec) * call_rate["probe"] +
            (expert_bytes["B_trufor"] / n_rec) * call_rate["trufor"] +
            (expert_bytes["C_pim"] / n_rec) * call_rate["pim"])
        b2_art_bytes = attempts * (deep_bytes / n_rec)
        ev_bytes_est = attempts * ((ev_bytes / max(1, ev_n)) if ev_n else 0)
        train_bytes = attempts * train_bytes_per_sample
        total_bytes = b2_art_bytes + ev_bytes_est + expert_cache_bytes + train_bytes
        # small LLM preliminary estimate: 5-fold CV, 3 epochs, 1536 tokens/sample, 1000-2000 tok/s
        tokens = 12 * N * 1536
        llm_h_lo = tokens / 2000.0 / 3600.0
        llm_h_hi = tokens / 1000.0 / 3600.0
        rows.append({
            "target_valid_trajectories": N,
            "attempts_with_measured_9815pct_success": attempts,
            "expected_abstain_pct_measured": round((verdict.get("Uncertain", 0) / n_rec) * 100, 2),
            "b2_gpu_hours_cold": round(b2_gpu_h, 2),
            "expert_gpu_hours_cold": round(exp_gpu_h, 2),
            "total_gpu_hours_cold_serialized": round(total_gpu_h_cold, 2),
            "total_gpu_hours_if_all_expert_cache_hit": round(total_gpu_h_all_hit, 2),
            "potential_cache_hit_saving_upper260_h": round(reuse_saving_h, 3),
            "continuous_wall_1gpu_h_cold": round(total_gpu_h_cold, 2),
            "wall_with_measured_pause_multiplier_h": round(total_gpu_h_cold * (span_s / sum_batch_wall), 2),
            "peak_vram_gib_b2_measured": round(max(gpu_max) / 1024.0, 2) if gpu_max else None,
            "expert_requests_probe": int(round(attempts * call_rate["probe"])),
            "expert_requests_trufor": int(round(attempts * call_rate["trufor"])),
            "expert_requests_pim": int(round(attempts * call_rate["pim"])),
            "b2_deep_artifacts_gb": round(b2_art_bytes / 1e9, 2),
            "b2_evidence_images_gb": round(ev_bytes_est / 1e9, 2),
            "expert_cache_gb": round(expert_cache_bytes / 1e9, 2),
            "training_json_gb": round(train_bytes / 1e9, 3),
            "total_trace_cache_training_gb": round(total_bytes / 1e9, 2),
            "small_llm_lora_cv_gpu_h_est_range": [round(llm_h_lo, 1), round(llm_h_hi, 1)],
            "small_llm_lora_vram_gib_est_range": [8, 16],
            "low_cost_sklearn_xgb_cpu_hours_est": "<0.5",
        })
    measured = {
        "schema": "phase15_g_cost_measurement/1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "n_records": n_rec, "unique_sids": len(sids), "label_nonnull": label_nonnull,
        "valid_synthesis": syn, "valid_rate": valid_rate,
        "verdicts": dict(verdict), "local": dict(local), "verdict_validation_failed_n": vfail,
        "orders": { "+".join(k): v for k, v in orders.items() },
        "tool_calls": dict(tool_calls), "call_rate_per_sample": call_rate,
        "tool_timings_cached": {f"{k[0]}|cached={k[1]}": v for k, v in tool_cached.items()},
        "batch_wall_sum_s": round(sum_batch_wall, 2),
        "batch_wall_sum_h": round(sum_batch_wall / 3600.0, 2),
        "first_start": min(starts), "last_finish": max(finishes), "span_h": round(span_s / 3600.0, 2),
        "pause_multiplier_span_over_batch_wall": round(span_s / sum_batch_wall, 3),
        "effective_s_per_attempt": round(effective_s_per_sample, 3),
        "per_record_end_to_end_mean_s": round(sum_end / n_rec, 2),
        "per_record_end_to_end_median_s": round(statistics.median([0]), 2) if False else None,
        "synthesis_mean_s": round(sum_syn / n_rec, 2),
        "throughput_images_per_hour_batch_wall": round(n_rec / (sum_batch_wall / 3600.0), 2),
        "gpu_peak_used_mib_max": max(gpu_max) if gpu_max else None,
        "gpu_peak_used_gib_max": round(max(gpu_max) / 1024.0, 2) if gpu_max else None,
        "gpu_device_total_mib": 49140,
        "gpu_headroom_mib_at_peak": (49140 - max(gpu_max)) if gpu_max else None,
        "gpu_mean_of_batch_max_mib": round(statistics.mean(gpu_max), 1) if gpu_max else None,
        "expert_cold_compute_measured_A_B_C": expert_meas,
        "expert_cold_s_per_attempt_weighted": round(cold_expert_s_per_attempt, 4),
        "storage": {
            "g_deep_artifacts_bytes": deep_bytes, "g_deep_artifacts_mb_per_sample": round(deep_bytes / n_rec / 1e6, 3),
            "g_evidence_bytes_matched": ev_bytes, "g_evidence_dirs_n": ev_n,
            "g_evidence_mb_per_sample": round(ev_bytes / max(1, ev_n) / 1e6, 3),
            "g_evidence_mb_max": round(ev_max / 1e6, 2),
            "expert_measurement_bytes": expert_bytes,
            "training_json_bytes_per_sample_from_examples": train_bytes_per_sample,
        },
        "disk": {"total_bytes": disk.total, "used_bytes": disk.used, "free_bytes": disk.free,
                 "free_gib": round(disk.free / 1024**3, 1), "used_pct": round(disk.used / disk.total * 100, 1)},
        "assumptions": {
            "linear_scaling": "GPU-hours use measured frozen-G batch wall per attempted sample and measured A/B/C expert compute; no concurrency overlap between MLLM and experts in cold scenario (serialized). Cache-hit scenario assumes verified expert caches supply requested expert results, reducing expert GPU to 0 while B2 MLLM remains.",
            "cache_reuse_for_dev": "Frozen formal2000 expert caches are test-only and unavailable to training; new raw development images have 0 verified reusable caches until standardized and selected. Historical eval260 cache has 260 samples (A/B/C records) as a strict upper-bound sensitivity only; byte/recipe equality must be verified before reuse.",
            "disk": "Per-sample B2 deep artifacts measured from G_auto_deep (records/traces/logs/metrics), evidence images measured from matched traces/evidence session dirs, expert cache measured from A/B/C measurement dirs scaled by G call rates, training JSON from anonymized examples (compact). Does not include small-LLM checkpoints/working copies (~5-30 GB) or code/image inputs.",
            "small_llm": "Preliminary planning estimate only (not run): Qwen3-1.7B LoRA bf16, 5-fold CV, 3 epochs, 1536-token average compact input, 1000-2000 tok/s; validate in §15.5/§15.6. Full fine-tune 1.7B estimated 24-36GiB VRAM; 4B full fine-tune likely exceeds 48GB (LoRA 14-24GiB).",
        },
    }
    (OUT / "g_cost_baseline_measured.json").write_text(json.dumps(measured, ensure_ascii=False, indent=2), encoding="utf-8")
    import csv
    with open(OUT / "cost_estimates_500_5000.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    (OUT / "cost_estimates_500_5000.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"rows": rows, "measured": {"n": n_rec, "valid_rate": round(valid_rate, 4),
                      "batch_wall_h": round(sum_batch_wall / 3600, 2), "span_h": round(span_s / 3600, 2),
                      "effective_s": round(effective_s_per_sample, 3),
                      "gpu_peak_gib": round(max(gpu_max) / 1024, 2) if gpu_max else None,
                      "disk_free_gib": round(disk.free / 1024**3, 1),
                      "deep_bytes": deep_bytes, "ev_bytes": ev_bytes,
                      "expert_bytes": expert_bytes}}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
