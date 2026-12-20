#!/usr/bin/env python3
"""§14.158: analyze the 60-image fast serial (A) vs optimized c6 (B) comparison.

Supports two modes:
  --phase A1|A2|B1|B2 : write/print phase statistics after one 30-image batch.
  (default)            : aggregate all four batches, compute accuracy/call-path/
                         performance/behavior/change-attribution metrics, write
                         per-image CSV/JSON, summary.json and changed-case dumps.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXP158 = ROOT / "sft_data/inference_acceleration_14158_20261220"
OUT = EXP158 / "analysis"

PHASES = ("A1", "A2", "B1", "B2")
PHASE_DIRS = {
    "A1": ("A_serial", "batch1"),
    "A2": ("A_serial", "batch2"),
    "B1": ("B_c6", "batch1"),
    "B2": ("B_c6", "batch2"),
}
GROUP_PHASES = {"A": ("A1", "A2"), "B": ("B1", "B2")}


def load_json(path: Path, default=None):
    if not Path(path).exists():
        return default
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_jsonl(path: Path):
    if not Path(path).exists():
        return []
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return rows


def pct(vals, q):
    xs = sorted(float(v) for v in vals if v is not None)
    if not xs:
        return None
    if len(xs) == 1:
        return xs[0]
    pos = q * (len(xs) - 1)
    lo, hi = int(math.floor(pos)), int(math.ceil(pos))
    if lo == hi:
        return xs[lo]
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


def mean(vals):
    xs = [float(v) for v in vals if v is not None]
    return round(sum(xs) / len(xs), 4) if xs else None


def rnd(v, nd=3):
    if v is None:
        return None
    if isinstance(v, bool):
        return v
    if isinstance(v, int):
        return v
    return round(float(v), nd)


def fmt(v, nd=2):
    if v is None:
        return "N/A"
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, int):
        return str(v)
    return f"{float(v):.{nd}f}"


def md_table(headers, rows):
    out = ["| " + " | ".join(str(x) for x in headers) + " |",
           "|" + "|".join("---" for _ in headers) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x).replace("|", "\\|") for x in r) + " |")
    return "\n".join(out)


def batch_dir(exp: Path, phase: str) -> Path:
    sub, name = PHASE_DIRS[phase]
    return exp / sub / name


def sample_set(exp: Path):
    return load_json(exp / "samples_60.json", {}).get("samples", [])


def category_of(sample: dict) -> str:
    whole = sample.get("whole_image_generation")
    local = sample.get("local_manipulation")
    if whole == "Real" and local != "Tampered":
        return "real_unedited"
    if whole == "AI-generated" and local != "Tampered":
        return "whole_image_generated"
    if whole == "Real" and local == "Tampered":
        return "real_base_edited"
    if whole == "AI-generated" and local == "Tampered":
        return "generated_base_edited"
    return "other"


def normalize_tool(value) -> str:
    s = str(value or "")
    if s in ("probe", "probe_dino_expert"):
        return "probe"
    if s in ("trufor", "trufor_expert"):
        return "trufor"
    if s in ("pim", "pim_expert"):
        return "pim"
    return s


def classify_change(base, opt, truth):
    if base == opt:
        return None
    a_abs = base not in ("Real", "Fake")
    b_abs = opt not in ("Real", "Fake")
    a_ok = (not a_abs) and base == truth
    b_ok = (not b_abs) and opt == truth
    if a_abs and b_abs:
        return "abstain_to_abstain_change"
    if a_abs:
        return "abstain_to_correct" if b_ok else "abstain_to_error"
    if b_abs:
        return "correct_to_abstain" if a_ok else "error_to_abstain"
    if a_ok and not b_ok:
        return "correct_to_error"
    if not a_ok and b_ok:
        return "error_to_correct"
    return "wrong_to_wrong_label_change"


def requested_group(change_class):
    if change_class == "error_to_correct":
        return "corrected"
    if change_class == "correct_to_error":
        return "made_wrong"
    if change_class in ("correct_to_abstain", "error_to_abstain"):
        return "to_abstain"
    if change_class in ("abstain_to_correct", "abstain_to_error"):
        return "from_abstain"
    return "other"


def overall_metrics(records, samples):
    byid = {r["sample_id"]: r for r in records}
    n = len(samples)
    counts = Counter()
    tp = fp = fn = tn = 0
    real_n = fake_n = 0
    correct = abstain = error = 0
    real_correct = real_fp = fake_detected = fake_missed = fake_abstain = 0
    abstain_sids = []
    for s in samples:
        sid = s["sample_id"]
        r = byid.get(sid)
        truth = s.get("label")
        v = r.get("verdict") if r else None
        if r is None:
            counts["runtime_failure"] += 1
            abstain += 1
            abstain_sids.append(sid)
            if truth == "Real":
                real_n += 1
            else:
                fake_n += 1
                fn += 1
            continue
        if v == truth:
            counts["correct"] += 1
            correct += 1
        elif v in ("Real", "Fake"):
            counts["error"] += 1
            error += 1
        else:
            counts["active_abstain"] += 1
            abstain += 1
            abstain_sids.append(sid)
        if truth == "Real":
            real_n += 1
            if v == "Real":
                real_correct += 1
                tn += 1
            elif v == "Fake":
                real_fp += 1
                fp += 1
            else:
                pass
        else:
            fake_n += 1
            if v == "Fake":
                fake_detected += 1
                tp += 1
            else:
                fn += 1
                if v == "Real":
                    fake_missed += 1
                else:
                    fake_abstain += 1
    precision = tp / (tp + fp) if (tp + fp) else None
    recall = tp / fake_n if fake_n else None
    f1 = (2 * precision * recall / (precision + recall)
          if precision is not None and recall is not None and (precision + recall) > 0 else None)
    tnr = real_correct / real_n if real_n else None
    ba = (recall + tnr) / 2 if recall is not None and tnr is not None else None
    return {
        "n": n,
        "correct": correct,
        "accuracy_with_abstain_denominator": rnd(correct / n, 4) if n else None,
        "error": error,
        "abstain": abstain,
        "abstain_rate": rnd(abstain / n, 4) if n else None,
        "abstain_sample_ids": abstain_sids,
        "outcome_counts": dict(counts),
        "real_n": real_n, "real_correct": real_correct, "real_false_positive": real_fp,
        "fake_n": fake_n, "fake_detected": fake_detected,
        "fake_missed_to_real": fake_missed, "fake_abstain": fake_abstain,
        "prf_inputs": {
            "TP": tp, "FP": fp, "FN": fn, "TN": tn,
            "precision_denominator": tp + fp,
            "recall_denominator": fake_n,
            "tnr_denominator": real_n,
            "definition": "TP=Fake真值预测Fake；FP=Real真值预测Fake；Recall=TP/全部Fake真值；TNR=Real预测Real/全部Real真值；弃权/失败留分母；Precision分母为有效预测正例TP+FP",
        },
        "precision": rnd(precision, 4),
        "recall": rnd(recall, 4),
        "f1": rnd(f1, 4),
        "balanced_accuracy": rnd(ba, 4),
        "balanced_accuracy_tpr": rnd(recall, 4),
        "balanced_accuracy_tnr": rnd(tnr, 4),
        "determined_accuracy": rnd(correct / max(1, correct + error), 4) if (correct + error) else None,
    }


def subset_metrics(records, samples, predicate):
    subset = [s for s in samples if predicate(s)]
    return overall_metrics(records, subset)


def call_path_metrics(records, samples, failures):
    byid = {r["sample_id"]: r for r in records}
    tool_counts = Counter()
    first_counts = Counter()
    order_counter = Counter()
    call_counts_per_sample = []
    turns_per_sample = []
    retries_total = trunc_total = proto_total = attempts_total = 0
    busy_models = 0
    halting = Counter()
    budget_n = 0
    single_call = single_distinct = 0
    both_tool_calls = Counter()
    turn_dist = Counter()
    call_dist = Counter()
    cached_timing_n = fresh_timing_n = 0
    expert_timing_s = 0.0
    tool_timing = defaultdict(list)
    pim_fast_timing_n = 0
    for s in samples:
        sid = s["sample_id"]
        r = byid.get(sid)
        if r is None:
            continue
        order = [normalize_tool(x) for x in (r.get("executed_order") or [])]
        order_counter[tuple(order)] += 1
        for t in order:
            tool_counts[t] += 1
        if order:
            first_counts[order[0]] += 1
        elif r.get("first_tool"):
            first_counts[normalize_tool(r["first_tool"])] += 1
        k = len(order)
        call_counts_per_sample.append(k)
        call_dist[str(k)] += 1
        if k == 1:
            single_call += 1
        if len(set(order)) == 1 and k >= 1:
            single_distinct += 1
        turns = int(r.get("model_turns") or 0)
        turns_per_sample.append(turns)
        turn_dist[str(turns)] += 1
        retries_total += int(r.get("format_retries") or 0)
        trunc_total += int(r.get("truncated_calls") or 0)
        proto_total += int(r.get("protocol_violations") or 0)
        attempts_total += int(r.get("model_call_attempts") or 0)
        hr = str(r.get("halting_reason") or "")
        halting[hr] += 1
        if "budget" in hr.lower():
            budget_n += 1
        for x in r.get("expert_timings") or []:
            tool = normalize_tool(x.get("tool"))
            elapsed = float(x.get("elapsed_s") or 0)
            tool_timing[tool].append({"elapsed_s": elapsed, "cached": bool(x.get("cached"))})
            if x.get("cached"):
                cached_timing_n += 1
            else:
                fresh_timing_n += 1
            if tool == "pim" and elapsed < 0.5:
                pim_fast_timing_n += 1
            expert_timing_s += elapsed
    n = len(samples)
    return {
        "n": n,
        "tool_calls": {t: tool_counts.get(t, 0) for t in ("probe", "trufor", "pim")},
        "tool_calls_other": {k: v for k, v in tool_counts.items() if k not in ("probe", "trufor", "pim")},
        "total_expert_calls": sum(tool_counts.values()),
        "mean_expert_calls_per_sample": rnd(mean(call_counts_per_sample), 4),
        "first_tool_counts": {t: first_counts.get(t, 0) for t in ("probe", "trufor", "pim")},
        "first_tool_counts_all": dict(first_counts),
        "single_expert_call_n": single_call,
        "single_expert_call_rate": rnd(single_call / n, 4) if n else None,
        "single_distinct_expert_n": single_distinct,
        "single_distinct_expert_rate": rnd(single_distinct / n, 4) if n else None,
        "call_count_distribution": dict(sorted(call_dist.items(), key=lambda kv: int(kv[0]))),
        "order_patterns": {" -> ".join(k) if k else "(none)": v for k, v in order_counter.most_common()},
        "model_turns_total": sum(turns_per_sample),
        "model_turns_mean": rnd(mean(turns_per_sample), 4),
        "model_turns_p50": rnd(pct(turns_per_sample, .5), 3),
        "model_turns_p95": rnd(pct(turns_per_sample, .95), 3),
        "model_turns_distribution": dict(sorted(turn_dist.items(), key=lambda kv: int(kv[0]))),
        "model_call_attempts_total": attempts_total,
        "format_retries_total": retries_total,
        "format_retry_samples_n": sum(int(r.get("format_retries") or 0) > 0 for r in records),
        "truncated_calls_total": trunc_total,
        "truncated_samples_n": sum(int(r.get("truncated_calls") or 0) > 0 for r in records),
        "protocol_violations_total": proto_total,
        "budget_exhausted_n": budget_n,
        "halting_reason_counts": dict(halting),
        "inference_failures_n": len(failures),
        "failure_details": failures,
        "expert_timing_entries": cached_timing_n + fresh_timing_n,
        "expert_timing_cached_n": cached_timing_n,
        "expert_timing_fresh_n": fresh_timing_n,
        "expert_timing_s_sum": rnd(expert_timing_s, 4),
        "pim_fast_cache_lookup_timing_n": pim_fast_timing_n,
        "expert_tool_timing": {
            tool: {
                "n": len(xs),
                "cached_flag_true_n": sum(x["cached"] for x in xs),
                "elapsed_min_s": round(min(x["elapsed_s"] for x in xs), 6) if xs else None,
                "elapsed_median_s": round(statistics.median(x["elapsed_s"] for x in xs), 6) if xs else None,
                "elapsed_max_s": round(max(x["elapsed_s"] for x in xs), 6) if xs else None,
            } for tool, xs in sorted(tool_timing.items())
        },
    }


def load_batch(exp: Path, phase: str):
    rd = batch_dir(exp, phase)
    meta = load_json(rd / "run_meta.json", {}) or {}
    records = load_json(rd / "records.json", []) or []
    failures = load_json(rd / "failures.json", []) or []
    events = load_jsonl(rd / "perf_calls.jsonl")
    calls = [e for e in events if e.get("schema") == "perf_call_14156/1"]
    batches = [e for e in events if e.get("schema") == "perf_batch_14156/1"]
    selections = [e for e in events if e.get("schema") == "perf_selection_14157/1"]
    gpu_summary = load_json(rd / "gpu_summary.json", {}) or meta.get("gpu_summary") or {}
    gpu_samples = load_jsonl(rd / "gpu_samples.jsonl")
    backend_stats = ((meta.get("runtime_meta") or {}).get("backend_stats") or {})
    load_s = ((meta.get("runtime_meta") or {}).get("model_load_s"))
    if load_s is None:
        for r in records:
            load_s = (r.get("runtime_meta") or {}).get("model_load_s")
            if load_s is not None:
                break
    return {
        "phase": phase, "dir": rd, "meta": meta, "records": records,
        "failures": failures, "calls": calls, "batches": batches,
        "selections": selections, "gpu_summary": gpu_summary,
        "gpu_samples": gpu_samples, "backend_stats": backend_stats,
        "model_load_s": load_s,
    }


def batch_performance_from_parts(parts, samples):
    """Aggregate performance across one or more batch parts (lists)."""
    wall = sum(float(p["meta"].get("wall_elapsed_s") or 0) for p in parts)
    load_s = sum(float(p["model_load_s"] or 0) for p in parts)
    n_records = sum(len(p["records"]) for p in parts)
    failures = [f for p in parts for f in p["failures"]]
    raw_elapsed = []
    adjusted_elapsed = []
    for p in parts:
        recs = p["records"]
        is_base = p["meta"].get("runtime") == "baseline"
        load = float(p["model_load_s"] or 0)
        for i, r in enumerate(recs):
            e = float(r.get("elapsed_s") or 0)
            raw_elapsed.append(e)
            if is_base and i == 0 and load > 0:
                adjusted_elapsed.append(max(0.0, e - load))
            else:
                adjusted_elapsed.append(e)
    calls = [c for p in parts for c in p["calls"]]
    batches = [b for p in parts for b in p["batches"]]
    selections = [s for p in parts for s in p["selections"]]
    gen_tokens_calls = sum(int(c.get("generated_tokens") or 0) for c in calls)
    in_tokens_calls = sum(int(c.get("input_tokens") or 0) for c in calls)
    gen_tokens_records = sum(int(r.get("generated_tokens") or 0) for r in
                             [r for p in parts for r in p["records"]])
    in_tokens_records = sum(int(r.get("input_tokens") or 0) for r in
                            [r for p in parts for r in p["records"]])
    if batches:
        gen_s = sum(float(b.get("generate_s") or 0) for b in batches)
        ttft_s = sum(float(b.get("ttft_s") or 0) for b in batches if b.get("ttft_s") is not None)
        vision_s = sum(float(b.get("vision_encoder_s") or 0) for b in batches if b.get("vision_encoder_s") is not None)
        h2d_s = sum(float(b.get("h2d_s") or 0) for b in batches)
        decode_text_s = sum(float(b.get("decode_text_s") or 0) for b in batches)
        gen_tokens = sum(int(x) for b in batches for x in (b.get("generated_tokens") or []))
    else:
        gen_s = sum(float(c.get("generate_s") or 0) for c in calls)
        ttft_s = sum(float(c.get("ttft_s") or 0) for c in calls if c.get("ttft_s") is not None)
        vision_s = sum(float(c.get("vision_encoder_s") or 0) for c in calls if c.get("vision_encoder_s") is not None)
        h2d_s = sum(float(c.get("h2d_s") or 0) for c in calls)
        decode_text_s = sum(float(c.get("decode_text_s") or 0) for c in calls)
        gen_tokens = gen_tokens_calls
    decode_window = max(0.0, gen_s - ttft_s)
    ttfts = [float(c.get("ttft_s")) for c in calls if c.get("ttft_s") is not None]
    queue_wait = [float(c.get("queue_wait_s") or 0) for c in calls]
    # GPU samples combined across batches (weighted by actual sample count).
    gpu = [g for p in parts for g in (p.get("gpu_samples") or [])]
    util_active = [float(g.get("gpu_util_pct") or 0) for g in gpu]
    mem_used = [float(g.get("mem_used_mb") or 0) for g in gpu]
    gpu_util_mean = round(statistics.mean(util_active), 2) if util_active else None
    gpu_mem_max = round(max(mem_used), 1) if mem_used else None
    peak_call = max((float(c.get("call_peak_vram_gb") or 0) for c in calls), default=0.0)
    peak_global = max((float(c.get("global_peak_vram_gb") or 0) for c in calls), default=0.0)
    # Expert timings from records
    all_records = [r for p in parts for r in p["records"]]
    expert_timings = [x for r in all_records for x in (r.get("expert_timings") or [])]
    expert_by_tool = {}
    for tool in ("probe", "trufor", "pim"):
        xs = [x for x in expert_timings if normalize_tool(x.get("tool")) == tool]
        expert_by_tool[tool] = {
            "n": len(xs),
            "elapsed_sum_s": rnd(sum(float(x.get("elapsed_s") or 0) for x in xs), 4),
            "walk_wait_sum_s": rnd(sum(float(x.get("wait_s") or 0) for x in xs), 4),
            "cached_n": sum(bool(x.get("cached")) for x in xs),
        }
    # Batch decisions
    sel_rejections = Counter()
    sel_attempt_fail = Counter()
    sel_reasons = Counter()
    for ev in selections:
        sel_reasons[str(ev.get("selection_reason") or "unknown")] += 1
        for d in ev.get("deferred") or []:
            sel_rejections[str(d.get("reason") or "unknown")] += 1
        for a in ev.get("attempts") or []:
            if not a.get("fits", True):
                sel_attempt_fail[str(a.get("reason") or "unknown")] += 1
    batch_size_counts = Counter()
    pad_ratios = []
    pad_tokens = []
    errs = []
    ests = []
    meas = []
    batch_details = []
    for b in batches:
        bs = int(b.get("batch_size") or 1)
        batch_size_counts[str(bs)] += 1
        pad_ratios.append(float(b.get("padding_ratio") or 0))
        pad_tokens.append(int(b.get("padding_tokens") or 0))
        if b.get("incremental_peak_gb") is not None:
            errs.append(float(b.get("estimate_error_gb") or 0))
            ests.append(float((b.get("memory_estimate") or {}).get("incremental_gb") or 0))
            meas.append(float(b.get("incremental_peak_gb") or 0))
        batch_details.append({
            "batch_id": b.get("batch_id"), "batch_size": bs,
            "input_tokens": b.get("input_tokens"),
            "min_input_tokens": b.get("min_input_tokens"),
            "max_input_tokens": b.get("max_input_tokens"),
            "padding_tokens": b.get("padding_tokens"),
            "padding_ratio": b.get("padding_ratio"),
            "limit": b.get("limit"),
            "sessions": b.get("sessions"),
            "memory_estimate_gb": (b.get("memory_estimate") or {}).get("incremental_gb"),
            "measured_incremental_gb": b.get("incremental_peak_gb"),
            "estimate_error_gb": b.get("estimate_error_gb"),
            "fit_detail": b.get("fit_detail"),
            "selection_reason": b.get("selection_reason"),
            "deferred": b.get("deferred"),
            "queue_wait_s": b.get("queue_wait_s"),
            "generate_s": b.get("generate_s"), "ttft_s": b.get("ttft_s"),
            "generated_tokens": b.get("generated_tokens"),
        })
    bs = [p.get("backend_stats") or {} for p in parts]
    def _sum_bs(key):
        return sum(int(x.get(key) or 0) for x in bs)
    n = len(all_records) or len(samples)
    steady = max(0.0, wall - load_s)
    perf = {
        "n_records": n_records, "n_expected": n,
        "n_failures": len(failures), "failure_details": failures,
        "wall_elapsed_s": rnd(wall, 3),
        "model_load_s_total": rnd(load_s, 3),
        "steady_wall_excl_load_s": rnd(steady, 3),
        "images_per_hour_total_wall": rnd(n / (wall / 3600), 3) if wall > 0 else None,
        "images_per_hour_steady_wall": rnd(n / (steady / 3600), 3) if steady > 0 else None,
        "amortized_wall_s_per_image": rnd(wall / n, 3) if n else None,
        "session_total_s_sum": rnd(sum(raw_elapsed), 3),
        "session_elapsed_mean_s": rnd(mean(adjusted_elapsed), 4),
        "session_elapsed_p50_s": rnd(pct(adjusted_elapsed, .5), 3),
        "session_elapsed_p95_s": rnd(pct(adjusted_elapsed, .95), 3),
        "session_elapsed_max_s": rnd(max(adjusted_elapsed), 3) if adjusted_elapsed else None,
        "session_elapsed_raw_mean_s": rnd(mean(raw_elapsed), 4),
        "session_elapsed_raw_p50_s": rnd(pct(raw_elapsed, .5), 3),
        "session_elapsed_raw_p95_s": rnd(pct(raw_elapsed, .95), 3),
        "session_latency_note": "baseline first session per batch minus one-time model_load_s; optimized sessions already exclude model load",
        "total_input_tokens": in_tokens_calls,
        "total_generated_tokens": gen_tokens_calls,
        "total_input_tokens_records": in_tokens_records,
        "total_generated_tokens_records": gen_tokens_records,
        "token_sum_matches_records": (in_tokens_calls == in_tokens_records and gen_tokens_calls == gen_tokens_records),
        "mean_input_tokens_per_call": rnd(mean([c.get("input_tokens") for c in calls]), 3),
        "mean_generated_tokens_per_call": rnd(mean([c.get("generated_tokens") for c in calls]), 3),
        "max_generated_tokens_per_call": max((int(c.get("generated_tokens") or 0) for c in calls), default=None),
        "gpu_generate_s_sum": rnd(gen_s, 4),
        "gpu_ttft_s_sum": rnd(ttft_s, 4),
        "gpu_decode_window_s": rnd(decode_window, 4),
        "gpu_decode_tokens_per_s": rnd(gen_tokens / decode_window, 3) if decode_window > 0 else None,
        "gpu_prefill_tokens_per_s_approx": rnd(in_tokens_calls / ttft_s, 1) if ttft_s > 0 else None,
        "gpu_vision_encoder_s_sum": rnd(vision_s, 4),
        "gpu_h2d_s_sum": rnd(h2d_s, 4),
        "gpu_decode_text_s_sum": rnd(decode_text_s, 4),
        "ttft_mean_s": rnd(mean(ttfts), 4),
        "ttft_p50_s": rnd(pct(ttfts, .5), 4),
        "ttft_p95_s": rnd(pct(ttfts, .95), 4),
        "processor_s_sum": rnd(sum(float(c.get("processor_s") or 0) for c in calls), 4),
        "message_build_s_sum": rnd(sum(float(c.get("message_build_s") or 0) for c in calls), 4),
        "gpu_util_mean": gpu_util_mean,
        "gpu_util_n": len(gpu),
        "gpu_mem_used_mb_max": gpu_mem_max,
        "peak_call_vram_gb": rnd(peak_call, 3),
        "peak_global_vram_gb": rnd(peak_global, 3),
        "gpu_summary_per_batch": [p.get("gpu_summary") for p in parts],
        "n_model_calls_perf": len(calls),
        "n_batch_events": len(batches),
        "queue_wait_s_sum": rnd(sum(queue_wait), 4),
        "queue_wait_s_mean": rnd(mean(queue_wait), 4),
        "queue_wait_s_p50": rnd(pct(queue_wait, .5), 4),
        "queue_wait_s_p95": rnd(pct(queue_wait, .95), 4),
        "queue_wait_s_max": rnd(max(queue_wait), 4) if queue_wait else None,
        "batch_size_counts": dict(sorted(batch_size_counts.items(), key=lambda kv: int(kv[0]))),
        "batch_size_mean_per_batch_event": rnd(
            sum(int(k) * v for k, v in batch_size_counts.items()) / max(1, len(batches)), 3),
        "padding_tokens_mean": rnd(mean(pad_tokens), 2),
        "padding_tokens_max": max(pad_tokens) if pad_tokens else None,
        "padding_ratio_mean": rnd(mean(pad_ratios), 4),
        "selection_decisions": len(selections),
        "selection_reasons": dict(sel_reasons),
        "selection_rejections": dict(sel_rejections),
        "attempt_rejections": dict(sel_attempt_fail),
        "memory_reduced_batches": _sum_bs("memory_reduced_batches"),
        "single_fallbacks": _sum_bs("single_fallbacks"),
        "backend_errors": _sum_bs("errors"),
        "preprocess_cache_hits": _sum_bs("preprocess_cache_hits"),
        "preprocess_cache_misses": _sum_bs("preprocess_cache_misses"),
        "memory_estimate_accuracy": ({
            "n_batches": len(errs),
            "mean_estimate_gb": rnd(mean(ests), 3),
            "mean_measured_incremental_gb": rnd(mean(meas), 3),
            "mean_error_gb": rnd(mean(errs), 3),
            "mean_abs_error_gb": rnd(mean([abs(e) for e in errs]), 3),
            "max_abs_error_gb": rnd(max(abs(e) for e in errs), 3) if errs else None,
        } if errs else None),
        "expert_by_tool": expert_by_tool,
        "expert_timing_s_sum": rnd(sum(float(x.get("elapsed_s") or 0) for x in expert_timings), 4),
        "expert_wait_s_sum": rnd(sum(float(x.get("wait_s") or 0) for x in expert_timings), 4),
        "expert_cached_n": sum(bool(x.get("cached")) for x in expert_timings),
        "expert_timing_n": len(expert_timings),
        "batch_details": batch_details,
    }
    return perf


def trace_for(rec):
    if not rec:
        return None
    tp = rec.get("trace_path")
    if not tp:
        return None
    p = Path(tp)
    if not p.is_absolute():
        p = ROOT / p
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None


def model_calls_of(trace):
    if not trace:
        return []
    mc = ((trace.get("metadata") or {}).get("model_calls"))
    if isinstance(mc, list):
        return mc
    return []


def evidence_of_trace(trace):
    out = defaultdict(list)
    for e in (trace or {}).get("evidence_chain") or []:
        tool = normalize_tool(e.get("call_id") or e.get("source"))
        raw = e.get("raw_metric")
        out[tool].append({
            "evidence_id": e.get("evidence_id"),
            "raw_metric": raw,
            "support": e.get("support"),
            "strength": e.get("strength"),
            "source": e.get("source"),
            "phenomenon": (str(e.get("phenomenon") or "")[:300]),
        })
    return dict(out)


def first_char_diff(a, b):
    if a == b:
        return None
    na, nb = len(a or ""), len(b or "")
    n = min(na, nb)
    i = 0
    while i < n and (a or "")[i] == (b or "")[i]:
        i += 1
    return i


def call_diff_summary(a_trace, b_trace):
    ac = model_calls_of(a_trace)
    bc = model_calls_of(b_trace)
    entries = []
    first_raw_diff = None
    first_any_diff = None
    for i in range(max(len(ac), len(bc))):
        ca = ac[i] if i < len(ac) else None
        cb = bc[i] if i < len(bc) else None
        ra = (ca or {}).get("raw_output") or ""
        rb = (cb or {}).get("raw_output") or ""
        pa = (ca or {}).get("prompt_sha256")
        pb = (cb or {}).get("prompt_sha256")
        same_raw = (ca is not None and cb is not None and ra == rb)
        if first_any_diff is None and (ca is None or cb is None or not same_raw):
            first_any_diff = i
        if first_raw_diff is None and not same_raw:
            first_raw_diff = {
                "call_index": i,
                "a_present": ca is not None, "b_present": cb is not None,
                "a_turn": (ca or {}).get("turn"), "b_turn": (cb or {}).get("turn"),
                "a_attempt": (ca or {}).get("attempt"), "b_attempt": (cb or {}).get("attempt"),
                "a_protocol_mode": (ca or {}).get("protocol_mode"),
                "b_protocol_mode": (cb or {}).get("protocol_mode"),
                "a_valid": (ca or {}).get("valid"), "b_valid": (cb or {}).get("valid"),
                "a_format_error": (ca or {}).get("format_error"),
                "b_format_error": (cb or {}).get("format_error"),
                "prompt_sha_equal": pa == pb,
                "a_prompt_sha256": pa, "b_prompt_sha256": pb,
                "a_prompt_chars": len((ca or {}).get("prompt_text") or ""),
                "b_prompt_chars": len((cb or {}).get("prompt_text") or ""),
                "first_char_offset": first_char_diff(ra, rb),
                "a_raw_chars": len(ra), "b_raw_chars": len(rb),
                "a_generated_tokens": ((ca or {}).get("generation_stats") or {}).get("generated_tokens"),
                "b_generated_tokens": ((cb or {}).get("generation_stats") or {}).get("generated_tokens"),
                "a_input_tokens": ((ca or {}).get("input_stats") or {}).get("input_tokens"),
                "b_input_tokens": ((cb or {}).get("input_stats") or {}).get("input_tokens"),
                "a_truncated": ((ca or {}).get("generation_stats") or {}).get("truncated"),
                "b_truncated": ((cb or {}).get("generation_stats") or {}).get("truncated"),
                "a_snippet": ra[max(0, i0 - 80):i0 + 160] if (i0 := first_char_diff(ra, rb)) is not None else ra[:200],
                "b_snippet": rb[max(0, i0 - 80):i0 + 160] if i0 is not None else rb[:200],
            }
            # Explicitly rebuild snippets to avoid walrus scoping surprises.
            off = first_char_diff(ra, rb) or 0
            first_raw_diff["a_snippet"] = ra[max(0, off - 100):off + 200]
            first_raw_diff["b_snippet"] = rb[max(0, off - 100):off + 200]
        entries.append({
            "call_index": i,
            "a_present": ca is not None, "b_present": cb is not None,
            "a_turn": (ca or {}).get("turn"), "b_turn": (cb or {}).get("turn"),
            "a_attempt": (ca or {}).get("attempt"), "b_attempt": (cb or {}).get("attempt"),
            "a_valid": (ca or {}).get("valid"), "b_valid": (cb or {}).get("valid"),
            "raw_equal": same_raw,
            "prompt_sha_equal": pa == pb,
            "a_chars": len(ra), "b_chars": len(rb),
            "a_tokens": ((ca or {}).get("generation_stats") or {}).get("generated_tokens"),
            "b_tokens": ((cb or {}).get("generation_stats") or {}).get("generated_tokens"),
        })
    # prompts identical before divergence?
    pre_equal = True
    if first_any_diff is not None:
        for i in range(first_any_diff + 1):
            ca = ac[i] if i < len(ac) else {}
            cb = bc[i] if i < len(bc) else {}
            if ca.get("prompt_sha256") != cb.get("prompt_sha256"):
                pre_equal = False
                break
    return {
        "n_model_calls_a": len(ac), "n_model_calls_b": len(bc),
        "first_any_diff_call_index": first_any_diff,
        "first_raw_diff": first_raw_diff,
        "preceding_prompt_shas_equal_through_diff": pre_equal,
        "calls": entries,
    }


def trace_evidence_consistency(a_trace, b_trace):
    ea = evidence_of_trace(a_trace)
    eb = evidence_of_trace(b_trace)
    common = sorted(set(ea) & set(eb))
    mismatches = []
    compared = 0
    for tool in common:
        sa = sorted(((x.get("support"), x.get("raw_metric")) for x in ea[tool]), key=lambda z: (str(z[0]), str(z[1])))
        sb = sorted(((x.get("support"), x.get("raw_metric")) for x in eb[tool]), key=lambda z: (str(z[0]), str(z[1])))
        # align by sorted values; metric differences are reported explicitly
        if len(sa) != len(sb):
            mismatches.append({"tool": tool, "reason": "count_diff", "a_n": len(sa), "b_n": len(sb)})
            continue
        for i, (xa, xb) in enumerate(zip(sa, sb)):
            compared += 1
            ra, rb = xa[1], xb[1]
            diff = None
            if isinstance(ra, (int, float)) and isinstance(rb, (int, float)):
                diff = abs(float(ra) - float(rb))
            if xa[0] != xb[0] or (diff is not None and diff > 1e-6):
                mismatches.append({"tool": tool, "index": i, "a": xa, "b": xb, "abs_diff": diff})
    return {
        "common_tools": common,
        "only_a": sorted(set(ea) - set(eb)),
        "only_b": sorted(set(eb) - set(ea)),
        "compared_evidence_tokens": compared,
        "mismatches": mismatches,
        "consistent": len(mismatches) == 0,
    }


def conversation_diff(a_trace, b_trace):
    ca = (a_trace or {}).get("conversations") or []
    cb = (b_trace or {}).get("conversations") or []
    first = None
    for i in range(max(len(ca), len(cb))):
        xa = ca[i] if i < len(ca) else None
        xb = cb[i] if i < len(cb) else None
        va = (xa or {}).get("value")
        vb = (xb or {}).get("value")
        fa = (xa or {}).get("from")
        fb = (xb or {}).get("from")
        if xa is None or xb is None or va != vb or fa != fb:
            off = first_char_diff(str(va or ""), str(vb or ""))
            first = {
                "message_index": i,
                "a_from": fa, "b_from": fb,
                "a_chars": len(str(va or "")), "b_chars": len(str(vb or "")),
                "first_char_offset": off,
                "a_snippet": str(va or "")[max(0, (off or 0) - 100):(off or 0) + 250],
                "b_snippet": str(vb or "")[max(0, (off or 0) - 100):(off or 0) + 250],
            }
            break
    return {"n_messages_a": len(ca), "n_messages_b": len(cb), "first_diff": first}


def phase_stats_payload(ev, phase):
    samples = sample_set(ev)
    parts = [load_batch(ev, phase)]
    p = parts[0]
    recs = p["records"]
    fails = p["failures"]
    perf = batch_performance_from_parts(parts, samples)
    # For phase stats, evaluate only this batch's samples (30); use full truth map.
    # Determine batch sample ids from records/run_meta.
    batch_sids = [r.get("sample_id") for r in recs]
    byid = {s["sample_id"]: s for s in samples}
    batch_samples = [byid[sid] for sid in batch_sids if sid in byid]
    om = overall_metrics(recs, batch_samples)
    cm = call_path_metrics(recs, batch_samples, fails)
    payload = {
        "schema": "inference_accel_phase_stats_14158/1",
        "phase": phase,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "runtime": p["meta"].get("runtime"),
        "concurrency": p["meta"].get("concurrency"),
        "n_records": len(recs), "n_failures": len(fails),
        "overall": om, "calls": cm, "performance": perf,
    }
    return payload


def write_phase_stats(ev, phase):
    payload = phase_stats_payload(ev, phase)
    out = ev / "analysis"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"phase_{phase}_stats.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # Update aggregate phase stats
    agg_path = out / "phase_stats.json"
    agg = load_json(agg_path, {}) or {"schema": "inference_accel_phase_stats_all_14158/1", "phases": {}}
    agg["phases"][phase] = {
        "generated_at": payload["generated_at"],
        "n_records": payload["n_records"], "n_failures": payload["n_failures"],
        "overall": payload["overall"], "calls": payload["calls"],
        "performance": {k: payload["performance"].get(k) for k in (
            "wall_elapsed_s", "images_per_hour_total_wall", "amortized_wall_s_per_image",
            "session_elapsed_mean_s", "session_elapsed_p50_s", "session_elapsed_p95_s",
            "total_input_tokens", "total_generated_tokens", "gpu_decode_tokens_per_s",
            "gpu_util_mean", "peak_call_vram_gb", "n_batch_events",
            "batch_size_counts", "queue_wait_s_sum", "memory_reduced_batches",
            "selection_rejections", "attempt_rejections")},
    }
    agg_path.write_text(json.dumps(agg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # concise markdown/text summary printed by orchestrator
    o = payload["overall"]
    c = payload["calls"]
    pf = payload["performance"]
    lines = [
        f"## phase {phase} | runtime={payload['runtime']} concurrency={payload['concurrency']}",
        f"- records={payload['n_records']}/30 failures={payload['n_failures']} "
        f"wall={fmt(pf['wall_elapsed_s'])}s img/h={fmt(pf['images_per_hour_total_wall'])} "
        f"amortized={fmt(pf['amortized_wall_s_per_image'])}s/img "
        f"session P50/P95={fmt(pf['session_elapsed_p50_s'])}/{fmt(pf['session_elapsed_p95_s'])}s",
        f"- accuracy={o['correct']}/{o['n']} ({fmt(o['accuracy_with_abstain_denominator'], 4)}) "
        f"BA={fmt(o['balanced_accuracy'], 4)} P/R/F1={fmt(o['precision'], 4)}/{fmt(o['recall'], 4)}/{fmt(o['f1'], 4)} "
        f"real_fp={o['real_false_positive']}/{o['real_n']} fake_missed={o['fake_missed_to_real']} "
        f"fake_abstain={o['fake_abstain']} abstain={o['abstain']}",
        f"- calls={c['tool_calls']} total={c['total_expert_calls']} mean={fmt(c['mean_expert_calls_per_sample'])} "
        f"first={c['first_tool_counts']} single={c['single_expert_call_n']}/{c['n']} "
        f"turns={c['model_turns_total']} mean={fmt(c['model_turns_mean'])} "
        f"retries={c['format_retries_total']} truncated={c['truncated_calls_total']} "
        f"budget={c['budget_exhausted_n']}",
        f"- tokens in/out={pf['total_input_tokens']}/{pf['total_generated_tokens']} "
        f"decode={fmt(pf['gpu_decode_tokens_per_s'])} tok/s util={fmt(pf['gpu_util_mean'])}% "
        f"peak={fmt(pf['peak_call_vram_gb'])}GB",
        f"- batch_sizes={pf['batch_size_counts']} batches={pf['n_batch_events']} "
        f"queue_wait_sum={fmt(pf['queue_wait_s_sum'])}s reduced={pf['memory_reduced_batches']} "
        f"selection_rejections={pf['selection_rejections']} attempt_rejections={pf['attempt_rejections']}",
    ]
    text = "\n".join(lines) + "\n"
    (out / f"phase_{phase}_stats.md").write_text(text, encoding="utf-8")
    print(text, end="")
    return payload


def build_full(ev: Path):
    samples = sample_set(ev)
    byid = {s["sample_id"]: s for s in samples}
    parts = {ph: [load_batch(ev, ph)] for ph in PHASES}
    all_parts = {g: [p for ph in phs for p in parts[ph]] for g, phs in GROUP_PHASES.items()}
    recs_a = [r for p in all_parts["A"] for r in p["records"]]
    recs_b = [r for p in all_parts["B"] for r in p["records"]]
    fails_a = [f for p in all_parts["A"] for f in p["failures"]]
    fails_b = [f for p in all_parts["B"] for f in p["failures"]]
    records_by = {"A": {r["sample_id"]: r for r in recs_a},
                  "B": {r["sample_id"]: r for r in recs_b}}
    trace_by = {"A": {}, "B": {}}
    for g in ("A", "B"):
        for sid, r in records_by[g].items():
            trace_by[g][sid] = trace_for(r)
    metrics = {}
    for g, recs, fails in (("A", recs_a, fails_a), ("B", recs_b, fails_b)):
        om = overall_metrics(recs, samples)
        datasets = {}
        for ds in ("GenImage", "MNW", "AutoSplice", "Columbia", "EditBench"):
            datasets[ds] = subset_metrics(recs, samples, lambda s, ds=ds: s.get("dataset") == ds)
        cats = {}
        for cat in ("real_unedited", "whole_image_generated", "real_base_edited", "generated_base_edited"):
            cm = subset_metrics(recs, samples, lambda s, cat=cat: category_of(s) == cat)
            cats[cat] = cm
        calls = call_path_metrics(recs, samples, fails)
        perf = batch_performance_from_parts(all_parts[g], samples)
        perf["per_batch"] = {
            ph: {k: batch_performance_from_parts(parts[ph], samples).get(k) for k in (
                "wall_elapsed_s", "images_per_hour_total_wall", "amortized_wall_s_per_image",
                "session_elapsed_mean_s", "session_elapsed_p50_s", "session_elapsed_p95_s",
                "total_input_tokens", "total_generated_tokens", "gpu_decode_tokens_per_s",
                "gpu_util_mean", "peak_call_vram_gb", "n_batch_events", "batch_size_counts",
                "queue_wait_s_sum", "memory_reduced_batches", "selection_rejections")}
            for ph in GROUP_PHASES[g]}
        metrics[g] = {"n": len(samples), "overall": om, "per_dataset": datasets,
                      "per_category": cats, "calls": calls, "performance": perf}

    # Comparisons
    perf_a, perf_b = metrics["A"]["performance"], metrics["B"]["performance"]
    speed_wall = (perf_a["wall_elapsed_s"] / perf_b["wall_elapsed_s"]
                  if perf_b["wall_elapsed_s"] else None)
    speed_steady = (perf_a["steady_wall_excl_load_s"] / perf_b["steady_wall_excl_load_s"]
                    if perf_b["steady_wall_excl_load_s"] else None)
    decode_speed_ratio = (
        perf_b["gpu_decode_tokens_per_s"] / perf_a["gpu_decode_tokens_per_s"]
        if perf_a["gpu_decode_tokens_per_s"] and perf_b["gpu_decode_tokens_per_s"] else None)
    token_ratio = (perf_b["total_generated_tokens"] / perf_a["total_generated_tokens"]
                   if perf_a["total_generated_tokens"] else None)
    input_token_ratio = (perf_b["total_input_tokens"] / perf_a["total_input_tokens"]
                         if perf_a["total_input_tokens"] else None)
    session_ratio = (
        perf_b["session_elapsed_mean_s"] / perf_a["session_elapsed_mean_s"]
        if perf_a["session_elapsed_mean_s"] and perf_b["session_elapsed_mean_s"] else None)
    session_p50_ratio = (
        perf_b["session_elapsed_p50_s"] / perf_a["session_elapsed_p50_s"]
        if perf_a["session_elapsed_p50_s"] and perf_b["session_elapsed_p50_s"] else None)

    # Per-image comparison and changes
    per_image = []
    transitions = Counter()
    grouped_transitions = Counter()
    changed_overall = []
    behavior_changes = Counter()
    changed_behavior_samples = []
    for s in samples:
        sid = s["sample_id"]
        ra = records_by["A"].get(sid) or {}
        rb = records_by["B"].get(sid) or {}
        va, vb = ra.get("verdict"), rb.get("verdict")
        order_a = [normalize_tool(x) for x in (ra.get("executed_order") or [])]
        order_b = [normalize_tool(x) for x in (rb.get("executed_order") or [])]
        ta, tb = trace_by["A"].get(sid), trace_by["B"].get(sid)
        da, db = model_calls_of(ta), model_calls_of(tb)
        # first raw output diff for every sample (optional)
        fraw = None
        for i in range(min(len(da), len(db))):
            xa, xb = da[i].get("raw_output") or "", db[i].get("raw_output") or ""
            if xa != xb:
                off = first_char_diff(xa, xb)
                fraw = {"call_index": i, "turn": da[i].get("turn"), "char_offset": off}
                break
        row = {
            "sample_id": sid, "dataset": s.get("dataset"), "class": s.get("class"),
            "whole_image_generation": s.get("whole_image_generation"),
            "truth_local": s.get("local_manipulation"),
            "four_category": category_of(s),
            "truth_label": s.get("label"),
            "a_verdict": va, "b_verdict": vb,
            "a_correct": va == s.get("label"), "b_correct": vb == s.get("label"),
            "a_abstain": va not in ("Real", "Fake"), "b_abstain": vb not in ("Real", "Fake"),
            "a_first_tool": order_a[0] if order_a else ra.get("first_tool"),
            "b_first_tool": order_b[0] if order_b else rb.get("first_tool"),
            "a_order": ",".join(order_a), "b_order": ",".join(order_b),
            "a_call_count": len(order_a), "b_call_count": len(order_b),
            "a_model_turns": ra.get("model_turns"), "b_model_turns": rb.get("model_turns"),
            "a_format_retries": ra.get("format_retries"), "b_format_retries": rb.get("format_retries"),
            "a_truncated_calls": ra.get("truncated_calls"), "b_truncated_calls": rb.get("truncated_calls"),
            "a_halting_reason": ra.get("halting_reason"), "b_halting_reason": rb.get("halting_reason"),
            "a_elapsed_s": ra.get("elapsed_s"), "b_elapsed_s": rb.get("elapsed_s"),
            "a_input_tokens": ra.get("input_tokens"), "b_input_tokens": rb.get("input_tokens"),
            "a_generated_tokens": ra.get("generated_tokens"), "b_generated_tokens": rb.get("generated_tokens"),
            "a_probe_score": ra.get("probe_score"), "b_probe_score": rb.get("probe_score"),
            "a_trufor_score": ra.get("trufor_score"), "b_trufor_score": rb.get("trufor_score"),
            "overall_changed": va != vb,
            "order_changed": order_a != order_b,
            "call_count_changed": len(order_a) != len(order_b),
            "turns_changed": ra.get("model_turns") != rb.get("model_turns"),
            "first_tool_changed": (order_a[0] if order_a else None) != (order_b[0] if order_b else None),
            "first_raw_diff_call": fraw.get("call_index") if fraw else None,
            "first_raw_diff_offset": fraw.get("char_offset") if fraw else None,
        }
        row["change_class"] = (classify_change(va, vb, s.get("label")) if va != vb else None)
        row["requested_group"] = (requested_group(row["change_class"])
                                  if row["change_class"] else None)
        per_image.append(row)
        if va != vb:
            ch = row["change_class"]
            transitions[ch] += 1
            grouped_transitions[requested_group(ch)] += 1
            cd = call_diff_summary(ta, tb)
            evdiff = trace_evidence_consistency(ta, tb)
            conv = conversation_diff(ta, tb)
            detail = {
                "sample_id": sid,
                "dataset": s.get("dataset"), "four_category": category_of(s),
                "truth_label": s.get("label"),
                "a_verdict": va, "b_verdict": vb,
                "change_class": ch, "requested_group": requested_group(ch),
                "a_order": order_a, "b_order": order_b,
                "a_model_turns": ra.get("model_turns"), "b_model_turns": rb.get("model_turns"),
                "a_report": ra.get("report"), "b_report": rb.get("report"),
                "a_reasoning": ra.get("reasoning"), "b_reasoning": rb.get("reasoning"),
                "a_first_tool": order_a[0] if order_a else None,
                "b_first_tool": order_b[0] if order_b else None,
                "call_diff": cd,
                "evidence_diff": evdiff,
                "conversation_diff": conv,
                "evidence_a": evidence_of_trace(ta),
                "evidence_b": evidence_of_trace(tb),
                "sample": s,
            }
            changed_overall.append(detail)
        # all behavior change categories
        diffs = {}
        if va != vb:
            diffs["overall_label"] = {"a": va, "b": vb, "truth": s.get("label"),
                                       "change_class": row["change_class"]}
            behavior_changes["overall_label"] += 1
        if order_a != order_b:
            diffs["expert_order"] = {"a": order_a, "b": order_b}
            behavior_changes["expert_order"] += 1
        if len(order_a) != len(order_b):
            diffs["expert_count"] = {"a": len(order_a), "b": len(order_b)}
            behavior_changes["expert_count"] += 1
        if ra.get("model_turns") != rb.get("model_turns"):
            diffs["model_turns"] = {"a": ra.get("model_turns"), "b": rb.get("model_turns")}
            behavior_changes["model_turns"] += 1
        if (order_a[0] if order_a else None) != (order_b[0] if order_b else None):
            diffs["first_tool"] = {"a": order_a[0] if order_a else None,
                                   "b": order_b[0] if order_b else None}
            behavior_changes["first_tool"] += 1
        if diffs:
            changed_behavior_samples.append({"sample_id": sid, "diffs": diffs,
                                             "a_verdict": va, "b_verdict": vb,
                                             "truth": s.get("label")})

    # Evidence consistency across all 60 samples
    evidence_consistency = {
        "n_samples_checkable": 0,
        "n_samples_with_common_tools": 0,
        "first_prompt_sha_equal_n": 0,
        "same_tool_evidence_consistent_n": 0,
        "no_common_tools_samples": [],
        "evidence_mismatch_samples": [],
        "first_prompt_sha_mismatch_samples": [],
        "compared_evidence_tokens": 0,
    }
    for s in samples:
        sid = s["sample_id"]
        ta, tb = trace_by["A"].get(sid), trace_by["B"].get(sid)
        ca, cb = model_calls_of(ta), model_calls_of(tb)
        if ca and cb:
            evidence_consistency["n_samples_checkable"] += 1
            if ca[0].get("prompt_sha256") == cb[0].get("prompt_sha256") and \
                    (ca[0].get("prompt_text") == cb[0].get("prompt_text")):
                evidence_consistency["first_prompt_sha_equal_n"] += 1
            else:
                evidence_consistency["first_prompt_sha_mismatch_samples"].append(sid)
        ec = trace_evidence_consistency(ta, tb)
        evidence_consistency["compared_evidence_tokens"] += ec["compared_evidence_tokens"]
        if ec["common_tools"]:
            evidence_consistency["n_samples_with_common_tools"] += 1
            if ec["consistent"]:
                evidence_consistency["same_tool_evidence_consistent_n"] += 1
            else:
                evidence_consistency["evidence_mismatch_samples"].append({"sample_id": sid, **ec})
        else:
            evidence_consistency["no_common_tools_samples"].append(
                {"sample_id": sid, "only_a": ec["only_a"], "only_b": ec["only_b"]})

    # Model / call / token changes summary
    call_diffs = {
        "a_total_expert_calls": metrics["A"]["calls"]["total_expert_calls"],
        "b_total_expert_calls": metrics["B"]["calls"]["total_expert_calls"],
        "a_turns_total": metrics["A"]["calls"]["model_turns_total"],
        "b_turns_total": metrics["B"]["calls"]["model_turns_total"],
        "any_behavior_changed_n": len(changed_behavior_samples),
        "category_counts": dict(behavior_changes),
    }
    # Prompt identity from the first trace (system prompt hash vs formal fast prompt)
    first_sid = samples[0]["sample_id"] if samples else None
    first_trace = trace_by["A"].get(first_sid) if first_sid else None
    sp_obj = ((first_trace or {}).get("metadata") or {}).get("system_prompt") or {}
    sp_text = sp_obj.get("text") if isinstance(sp_obj, dict) else str(sp_obj)
    sp_sha = hashlib.sha256((sp_text or "").encode("utf-8")).hexdigest() if sp_text else None
    prompt_identity = {
        "system_prompt_chars": len(sp_text or ""),
        "system_prompt_sha256": sp_sha,
        "system_prompt_sha16": sp_sha[:16] if sp_sha else None,
        "expected_formal_fast_prompt_chars": 27754,
        "expected_formal_fast_prompt_sha16": "7d4bfa117fab7a84",
        "matches_formal_fast_prompt": (len(sp_text or "") == 27754 and sp_sha is not None and sp_sha[:16] == "7d4bfa117fab7a84"),
    }
    summary = {
        "schema": "inference_accel_analysis_14158/1",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "sample_manifest": str((ev / "samples_60.json").resolve()),
        "prompt_identity": prompt_identity,
        "n_samples": len(samples),
        "metrics": metrics,
        "comparison": {
            "speedup_wall_total": rnd(speed_wall, 3),
            "speedup_steady_wall_excl_load": rnd(speed_steady, 3),
            "images_per_hour_ratio": rnd(speed_wall, 3),
            "session_mean_latency_ratio_b_over_a": rnd(session_ratio, 3),
            "session_p50_ratio_b_over_a": rnd(session_p50_ratio, 3),
            "gpu_decode_tokens_per_s_ratio_b_over_a": rnd(decode_speed_ratio, 3),
            "output_token_ratio_b_over_a": rnd(token_ratio, 3),
            "input_token_ratio_b_over_a": rnd(input_token_ratio, 3),
            "wall_speedup_decomposition_note": "wall speedup vs decode throughput ratio, output token ratio and amortized/session latency shifts",
            "accuracy_delta_b_minus_a": rnd(
                (metrics["B"]["overall"]["accuracy_with_abstain_denominator"] or 0) -
                (metrics["A"]["overall"]["accuracy_with_abstain_denominator"] or 0), 4),
            "overall_changed_n": sum(transitions.values()),
            "overall_change_classes": dict(transitions),
            "overall_requested_groups": dict(grouped_transitions),
        },
        "call_path_changes": call_diffs,
        "changed_overall_cases": changed_overall,
        "changed_behavior_samples": changed_behavior_samples,
        "per_image": per_image,
        "evidence_consistency": evidence_consistency,
        "phase_progress": load_json(ev / "logs/run_progress_14158.json", {}),
        "expert_cache_prepare": load_json(ev / "expert_cache/expert_cache_prepare.json", {}),
    }
    return summary


def write_outputs(ev: Path, summary):
    out = ev / "analysis"
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # Per-image CSV/JSON
    rows = summary["per_image"]
    (out / "per_image.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    fields = []
    for r in rows:
        for k in r:
            if k not in fields:
                fields.append(k)
    with (out / "per_image.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)
    # Changed cases: full JSON plus readable per-sample markdown files
    c = summary["changed_overall_cases"]
    (out / "changed_cases.json").write_text(
        json.dumps(c, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "changed_behavior_samples.json").write_text(
        json.dumps(summary["changed_behavior_samples"], ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    cdir = out / "changed_cases"
    cdir.mkdir(exist_ok=True)
    for x in c:
        sid = x["sample_id"]
        cd = x["call_diff"]
        fr = cd.get("first_raw_diff") or {}
        lines = [
            f"# {sid}",
            f"- truth: {x['truth_label']} | dataset: {x['dataset']} | category: {x['four_category']}",
            f"- A verdict={x['a_verdict']} order={x['a_order']} turns={x['a_model_turns']} first_tool={x['a_first_tool']}",
            f"- B verdict={x['b_verdict']} order={x['b_order']} turns={x['b_model_turns']} first_tool={x['b_first_tool']}",
            f"- change_class={x['change_class']} requested_group={x['requested_group']}",
            f"- model_calls A={cd['n_model_calls_a']} B={cd['n_model_calls_b']} first_any_diff={cd['first_any_diff_call_index']}",
            f"- first_raw_diff: {json.dumps(fr, ensure_ascii=False)}",
            f"- preceding_prompt_shas_equal_through_diff={cd['preceding_prompt_shas_equal_through_diff']}",
            f"- conversation first diff: {json.dumps(x['conversation_diff'], ensure_ascii=False)}",
            f"- evidence consistency: {json.dumps(x['evidence_diff'], ensure_ascii=False)}",
            f"- A report: {x.get('a_report')}",
            f"- B report: {x.get('b_report')}",
            "",
            "## Call sequence",
            md_table(["idx", "A turn/att", "B turn/att", "A valid", "B valid", "prompt_sha_eq", "A chars", "B chars", "A tok", "B tok"],
                     [[e["call_index"], f"{e['a_turn']}/{e['a_attempt']}", f"{e['b_turn']}/{e['b_attempt']}",
                       e["a_valid"], e["b_valid"], e["prompt_sha_equal"], e["a_chars"], e["b_chars"],
                       e["a_tokens"], e["b_tokens"]] for e in cd["calls"]]),
            "",
            "## Evidence A",
            json.dumps(x["evidence_a"], ensure_ascii=False, indent=2)[:12000],
            "",
            "## Evidence B",
            json.dumps(x["evidence_b"], ensure_ascii=False, indent=2)[:12000],
        ]
        (cdir / f"{sid}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--exp", type=Path, default=EXP158)
    parser.add_argument("--phase", choices=PHASES, default=None)
    args = parser.parse_args()
    ev = args.exp.resolve()
    if args.phase:
        write_phase_stats(ev, args.phase)
        return 0
    summary = build_full(ev)
    write_outputs(ev, summary)
    print(f"wrote {ev / 'analysis/summary.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
