#!/usr/bin/env python3
"""§14.157: analyze 48GB baseline/optimized 12-image runs, compare with 32GB,
behavior categories, accuracy/localization, batch decisions, memory estimates,
input consistency and reproducibility."""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from eval200_14142_common import mask_data, regions_iou  # noqa: E402

EXP157 = ROOT / "sft_data/inference_acceleration_14157_20261220"
EXP156 = ROOT / "sft_data/inference_acceleration_14156_20261220"
OUT = EXP157 / "analysis"


def load_json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path):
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


def pct(vals, q):
    if not vals:
        return None
    xs = sorted(float(v) for v in vals)
    if len(xs) == 1:
        return xs[0]
    pos = q * (len(xs) - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return xs[lo]
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


def mean(vals):
    vals = [float(v) for v in vals if v is not None]
    return round(statistics.mean(vals), 4) if vals else None


def median(vals):
    vals = [float(v) for v in vals if v is not None]
    return round(statistics.median(vals), 4) if vals else None


def _sum(vals):
    return round(sum(float(v or 0) for v in vals), 4)


def stage_from_record(rec):
    st = rec.get("stage_timing") or {}
    inv = rec.get("investigation_elapsed_s")
    syn = rec.get("synthesis_elapsed_s")
    if inv is None:
        inv = st.get("investigation_elapsed_s")
    if syn is None:
        syn = st.get("synthesis_elapsed_s")
    if inv is None and syn is None:
        inv = rec.get("elapsed_s")
        syn = 0.0
    if inv is None:
        inv = max(0.0, float(rec.get("elapsed_s") or 0) - float(syn or 0))
    if syn is None:
        syn = 0.0
    return inv, syn


def classify_change(base, opt, truth):
    if base == opt:
        return None
    abstain_vals = {"Uncertain", None}
    b_abs = base in abstain_vals
    o_abs = opt in abstain_vals
    b_ok = (not b_abs) and base == truth
    o_ok = (not o_abs) and opt == truth
    if not b_abs and not o_abs:
        if b_ok and not o_ok:
            return "correct_to_error"
        if not b_ok and o_ok:
            return "error_to_correct"
        return "wrong_to_wrong_label_change"
    if b_abs and not o_abs:
        return "abstain_to_correct" if o_ok else "abstain_to_error"
    if not b_abs and o_abs:
        return "correct_to_abstain" if b_ok else "error_to_abstain"
    return "abstain_to_abstain_change"


def score_accuracy(records, samples):
    byid = {r["sample_id"]: r for r in records}
    truth_by = {s["sample_id"]: s for s in samples}
    local_applicable = any(r.get("local_manipulation") is not None for r in records)
    overall_correct = overall_abstain = overall_invalid = 0
    local_correct = local_abstain = local_invalid = 0
    both_correct = 0
    edited_n = 0
    local_tp = local_fn = 0
    local_abstain_edited = 0
    unedited_n = 0
    local_fp = local_tn = 0
    local_abstain_unedited = 0
    iou_bbox = []
    iou_mask = []
    iou_hit = 0
    per_sample = {}
    for sid, sample in truth_by.items():
        rec = byid.get(sid) or {}
        truth = sample.get("label")
        ltruth = sample.get("local_manipulation")
        verdict = rec.get("verdict")
        local = rec.get("local_manipulation")
        o_ok = verdict == truth
        o_abs = verdict == "Uncertain"
        o_inv = verdict not in ("Real", "Fake", "Uncertain")
        overall_correct += int(o_ok)
        overall_abstain += int(o_abs)
        overall_invalid += int(o_inv)
        l_ok = None
        l_abs = None
        l_inv = None
        iou_info = None
        if local_applicable:
            l_ok = local == ltruth
            l_abs = local == "Uncertain"
            l_inv = local not in ("Tampered", "Not tampered", "Uncertain")
            local_correct += int(l_ok)
            local_abstain += int(l_abs)
            local_invalid += int(l_inv)
            both_correct += int(o_ok and l_ok)
            if ltruth == "Tampered":
                edited_n += 1
                local_tp += int(local == "Tampered")
                local_fn += int(local == "Not tampered")
                local_abstain_edited += int(local == "Uncertain" or l_inv)
                mask = mask_data(sample)
                if mask is not None:
                    ri = regions_iou(rec.get("suspicious_regions"), mask)
                    iou_info = {
                        "iou_bbox": ri.get("iou_bbox"),
                        "iou_mask": ri.get("iou_mask"),
                        "hit": bool(ri.get("hit")),
                        "has_region": bool(rec.get("suspicious_regions")),
                    }
                    if rec.get("suspicious_regions") and ri.get("iou_bbox") is not None:
                        iou_bbox.append(float(ri["iou_bbox"]))
                        iou_mask.append(float(ri["iou_mask"]))
                    else:
                        iou_bbox.append(0.0)
                        iou_mask.append(0.0)
                    iou_hit += int(iou_info["hit"])
            else:
                unedited_n += 1
                local_fp += int(local == "Tampered")
                local_tn += int(local == "Not tampered")
                local_abstain_unedited += int(local == "Uncertain" or l_inv)
        per_sample[sid] = {
            "truth_overall": truth, "truth_local": ltruth,
            "verdict": verdict, "local": local,
            "overall_correct": bool(o_ok),
            "local_correct": None if not local_applicable else bool(l_ok),
            "both_correct": None if not local_applicable else bool(o_ok and l_ok),
            "overall_abstain": bool(o_abs),
            "local_abstain": None if not local_applicable else bool(l_abs),
            "iou": iou_info,
        }
    return {
        "n": len(truth_by),
        "local_applicable": local_applicable,
        "overall_correct": overall_correct,
        "overall_correct_rate": round(overall_correct / max(1, len(truth_by)), 4),
        "overall_abstain": overall_abstain, "overall_invalid": overall_invalid,
        "local_correct": local_correct if local_applicable else None,
        "local_correct_rate": (round(local_correct / max(1, len(truth_by)), 4) if local_applicable else None),
        "local_abstain": local_abstain if local_applicable else None,
        "local_invalid": local_invalid if local_applicable else None,
        "both_correct": both_correct if local_applicable else None,
        "edited_n": edited_n if local_applicable else None,
        "local_detection_tp": local_tp if local_applicable else None,
        "local_detection_fn": local_fn if local_applicable else None,
        "local_abstain_edited": local_abstain_edited if local_applicable else None,
        "unedited_n": unedited_n if local_applicable else None,
        "local_false_positive_fp": local_fp if local_applicable else None,
        "local_tn": local_tn if local_applicable else None,
        "local_abstain_unedited": local_abstain_unedited if local_applicable else None,
        "iou_bbox_mean_zero_imputed": round(statistics.mean(iou_bbox), 4) if iou_bbox else None,
        "iou_mask_mean_zero_imputed": round(statistics.mean(iou_mask), 4) if iou_mask else None,
        "iou_bbox_hit_rate": round(iou_hit / max(1, edited_n), 4) if local_applicable else None,
        "per_sample": per_sample,
    }


def analyze_run(rd: Path):
    meta = load_json(rd / "run_meta.json", {}) or {}
    records = load_json(rd / "records.json", []) or []
    events = load_jsonl(rd / "perf_calls.jsonl")
    calls = [e for e in events if e.get("schema") == "perf_call_14156/1"]
    batches = [e for e in events if e.get("schema") == "perf_batch_14156/1"]
    selections = [e for e in events if e.get("schema") == "perf_selection_14157/1"]
    failures = load_json(rd / "failures.json", []) or []
    gpu_summary = load_json(rd / "gpu_summary.json", {}) or meta.get("gpu_summary") or {}
    model_load_s = (meta.get("runtime_meta") or {}).get("model_load_s")
    if model_load_s is None:
        for r in records:
            ml = (r.get("runtime_meta") or {}).get("model_load_s")
            if ml is not None:
                model_load_s = ml
                break
    session_elapsed = [float(r.get("elapsed_s") or 0) for r in records]
    adjusted_elapsed = list(session_elapsed)
    if records and model_load_s and meta.get("runtime") == "baseline":
        adjusted_elapsed[0] = max(0.0, adjusted_elapsed[0] - float(model_load_s))
    inv_calls = [c for c in calls if c.get("kind") == "investigation"]
    syn_calls = [c for c in calls if c.get("kind") == "synthesis"]
    gen_tokens = sum(int(c.get("generated_tokens") or 0) for c in calls)
    in_tokens = sum(int(c.get("input_tokens") or 0) for c in calls)
    if batches:
        gpu_gen_s = sum(float(b.get("generate_s") or 0) for b in batches)
        gpu_ttft_s = sum(float(b.get("ttft_s") or 0) for b in batches if b.get("ttft_s") is not None)
        gpu_vision_s = sum(float(b.get("vision_encoder_s") or 0) for b in batches if b.get("vision_encoder_s") is not None)
        gpu_h2d_s = sum(float(b.get("h2d_s") or 0) for b in batches)
        gpu_decode_text_s = sum(float(b.get("decode_text_s") or 0) for b in batches)
        batch_sizes = Counter(int(b.get("batch_size") or 1) for b in batches)
        ss = (meta.get("runtime_meta") or {}).get("backend_stats") or {}
    else:
        gpu_gen_s = sum(float(c.get("generate_s") or 0) for c in calls)
        gpu_ttft_s = sum(float(c.get("ttft_s") or 0) for c in calls if c.get("ttft_s") is not None)
        gpu_vision_s = sum(float(c.get("vision_encoder_s") or 0) for c in calls if c.get("vision_encoder_s") is not None)
        gpu_h2d_s = sum(float(c.get("h2d_s") or 0) for c in calls)
        gpu_decode_text_s = sum(float(c.get("decode_text_s") or 0) for c in calls)
        batch_sizes = Counter({1: len(calls)})
        ss = {}
    gpu_decode_window = max(0.0, gpu_gen_s - gpu_ttft_s)
    ttfts = [float(c.get("ttft_s")) for c in calls if c.get("ttft_s") is not None]
    dec_rates = [float(c.get("decode_tokens_per_s")) for c in calls if c.get("decode_tokens_per_s") is not None]
    queue_wait = [float(c.get("queue_wait_s") or 0) for c in calls]
    repeat_tokens = sum(int(c.get("prefix_repeat_tokens_est") or 0) for c in calls)
    system_tokens = [int(c.get("system_prompt_tokens") or 0) for c in calls if c.get("system_prompt_tokens") is not None]
    images_attached = [int(c.get("images_attached") or 0) for c in calls]
    peak_call_gb = max((float(c.get("call_peak_vram_gb") or 0) for c in calls), default=0.0)
    peak_global_gb = max((float(c.get("global_peak_vram_gb") or 0) for c in calls), default=0.0)
    inv_elapsed_sum = sum(float(stage_from_record(r)[0] or 0) for r in records)
    syn_elapsed_sum = sum(float(stage_from_record(r)[1] or 0) for r in records)
    expert_timings = [x for r in records for x in (r.get("expert_timings") or [])]
    expert_timing_s = sum(float(x.get("elapsed_s") or 0) for x in expert_timings)
    expert_wait_s = sum(float(x.get("wait_s") or 0) for x in expert_timings)
    expert_total_wall_s = sum(float(x.get("total_wall_s") or x.get("elapsed_s") or 0) for x in expert_timings)
    expert_cached_n = sum(bool(x.get("cached")) for x in expert_timings)
    expert_by_tool = {}
    for tool in ("probe", "trufor", "pim"):
        xs = [x for x in expert_timings if x.get("tool") == tool]
        expert_by_tool[tool] = {
            "n": len(xs), "elapsed_sum_s": _sum(x.get("elapsed_s") for x in xs),
            "wait_sum_s": _sum(x.get("wait_s") for x in xs),
            "wait_max_s": max((float(x.get("wait_s") or 0) for x in xs), default=0.0),
            "cached_n": sum(bool(x.get("cached")) for x in xs),
        }
    inv_call_elapsed_sum = sum(float(c.get("elapsed_total_s") or 0) for c in inv_calls)
    syn_call_elapsed_sum = sum(float(c.get("elapsed_total_s") or 0) for c in syn_calls)
    first_inv_el = [float(c.get("elapsed_total_s") or 0) for c in inv_calls
                    if c.get("call_index") == 1 and c.get("attempt") == 0]
    controller_residual = inv_elapsed_sum - inv_call_elapsed_sum - expert_total_wall_s
    wall = float(meta.get("wall_elapsed_s") or 0)
    n = len(records)
    steady_wall = max(0.0, wall - float(model_load_s or 0)) if wall else 0.0
    # batch decision/rejection/memory details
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
    batch_details = []
    for b in batches:
        batch_details.append({
            "batch_id": b.get("batch_id"), "batch_size": b.get("batch_size"),
            "input_tokens": b.get("input_tokens"),
            "max_input_tokens": b.get("max_input_tokens"),
            "min_input_tokens": b.get("min_input_tokens"),
            "padding_tokens": b.get("padding_tokens"),
            "padding_ratio": b.get("padding_ratio"),
            "limit": b.get("limit"),
            "sessions": b.get("sessions"),
            "memory_profile": b.get("memory_profile"),
            "memory_estimate_gb": (b.get("memory_estimate") or {}).get("incremental_gb"),
            "measured_incremental_gb": b.get("incremental_peak_gb"),
            "allocated_before_gb": b.get("allocated_before_gb"),
            "peak_vram_gb": b.get("peak_vram_gb"),
            "estimate_error_gb": b.get("estimate_error_gb"),
            "estimate_error_ratio": b.get("estimate_error_ratio"),
            "fit_detail": b.get("fit_detail"),
            "selection_reason": b.get("selection_reason"),
            "pending_count": b.get("pending_count"),
            "deferred": b.get("deferred"),
            "generate_s": b.get("generate_s"), "ttft_s": b.get("ttft_s"),
            "generated_tokens": b.get("generated_tokens"),
            "queue_wait_s": b.get("queue_wait_s"),
        })
    mem_est_pairs = [(float(b.get("estimate_error_gb") or 0),
                      float((b.get("memory_estimate") or {}).get("incremental_gb") or 0),
                      float(b.get("incremental_peak_gb") or 0))
                     for b in batches if b.get("incremental_peak_gb") is not None]
    mem_accuracy = None
    if mem_est_pairs:
        errs = [x[0] for x in mem_est_pairs]
        ests = [x[1] for x in mem_est_pairs]
        meas = [x[2] for x in mem_est_pairs]
        mem_accuracy = {
            "n": len(mem_est_pairs),
            "mean_estimate_gb": mean(ests), "mean_measured_incremental_gb": mean(meas),
            "mean_error_gb": mean(errs),
            "mean_abs_error_gb": mean([abs(e) for e in errs]),
            "max_abs_error_gb": round(max(abs(e) for e in errs), 3),
            "mean_error_ratio": mean([e / max(0.001, s) for e, s, _ in mem_est_pairs]),
            "max_error_ratio": round(max(e / max(0.001, s) for e, s, _ in mem_est_pairs), 3),
        }
        by_bs = defaultdict(list)
        for b in batches:
            if b.get("incremental_peak_gb") is not None:
                by_bs[str(b.get("batch_size"))].append(float(b.get("estimate_error_gb") or 0))
        mem_accuracy["by_batch_size_error_gb"] = {
            k: {"n": len(v), "mean": mean(v), "mean_abs": mean([abs(x) for x in v])}
            for k, v in sorted(by_bs.items(), key=lambda kv: int(kv[0]))
        }
    padding_tokens = [int(b.get("padding_tokens") or 0) for b in batches]
    padding_ratios = [float(b.get("padding_ratio") or 0) for b in batches]
    out = {
        "run_dir": str(rd.relative_to(ROOT)) if rd.is_relative_to(ROOT) else str(rd),
        "runtime": meta.get("runtime"), "mode": meta.get("mode"),
        "concurrency": meta.get("concurrency"),
        "memory_profile": (
            ss.get("memory_profile") or meta.get("memory_profile") or "n/a"),
        "memory_profile_requested": (
            ss.get("memory_profile_requested") or meta.get("memory_profile") or "n/a"),
        "real_experts": bool(meta.get("real_experts")),
        "preprocess_cache": bool(ss.get("preprocess_cache") or meta.get("preprocess_cache")),
        "arm": meta.get("arm"), "n_records": n, "n_failures": len(failures),
        "wall_elapsed_s": round(wall, 3),
        "wall_per_image_s": round(wall / n, 3) if n else None,
        "model_load_s": model_load_s,
        "steady_wall_s_excl_model_load": round(steady_wall, 3),
        "images_per_hour_total_wall": round(n / (wall / 3600.0), 3) if wall > 0 else None,
        "images_per_hour_steady_wall": (
            round(n / (steady_wall / 3600.0), 3) if steady_wall > 0 and n else None),
        "sessions_elapsed_sum_s": round(sum(session_elapsed), 3),
        "sessions_elapsed_sum_adjusted_s": round(sum(adjusted_elapsed), 3),
        "per_image_elapsed_mean_s": mean(adjusted_elapsed),
        "per_image_elapsed_median_s": median(adjusted_elapsed),
        "per_image_elapsed_p50_s": round(pct(adjusted_elapsed, .5), 3) if adjusted_elapsed else None,
        "per_image_elapsed_p95_s": round(pct(adjusted_elapsed, .95), 3) if adjusted_elapsed else None,
        "per_image_elapsed_max_s": round(max(adjusted_elapsed), 3) if adjusted_elapsed else None,
        "n_model_calls": len(calls), "n_investigation_calls": len(inv_calls),
        "n_synthesis_calls": len(syn_calls),
        "first_investigation_call_elapsed_mean_s": mean(first_inv_el),
        "first_investigation_call_n": len(first_inv_el),
        "investigation_call_elapsed_mean_s": mean([c.get("elapsed_total_s") for c in inv_calls]),
        "total_input_tokens": in_tokens, "total_generated_tokens": gen_tokens,
        "mean_input_tokens_per_call": mean([c.get("input_tokens") for c in calls]),
        "max_input_tokens_per_call": max((int(c.get("input_tokens") or 0) for c in calls), default=None),
        "mean_generated_tokens_per_call": mean([c.get("generated_tokens") for c in calls]),
        "max_generated_tokens_per_call": max((int(c.get("generated_tokens") or 0) for c in calls), default=None),
        "mean_images_attached_per_call": mean(images_attached),
        "max_images_attached": max(images_attached) if images_attached else None,
        "mean_system_prompt_tokens": mean(system_tokens),
        "prefix_repeat_tokens_sum": repeat_tokens,
        "prefix_repeat_ratio_weighted": round(repeat_tokens / max(1, in_tokens), 4) if in_tokens else None,
        "prefix_prefill_linear_saving_est_s": (
            round(gpu_ttft_s * (repeat_tokens / max(1, in_tokens)), 2) if in_tokens else None),
        "max_prompt_kv_est_gb": (
            round(max((int(c.get("input_tokens") or 0) for c in calls), default=0)
                  * int(ss.get("kv_bytes_per_token") or 147456) / 1e9, 3)),
        "system_prompt_shared_kv_est_gb": (
            round((system_tokens[0] if system_tokens else 0)
                  * int(ss.get("kv_bytes_per_token") or 147456) / 1e9, 3)),
        "ttft_mean_s": mean(ttfts), "ttft_p50_s": round(pct(ttfts, .5), 4) if ttfts else None,
        "ttft_p95_s": round(pct(ttfts, .95), 4) if ttfts else None,
        "decode_tokens_per_s_mean_call": mean(dec_rates),
        "gpu_generate_s_sum": round(gpu_gen_s, 4), "gpu_ttft_s_sum": round(gpu_ttft_s, 4),
        "gpu_decode_window_s": round(gpu_decode_window, 4),
        "gpu_vision_encoder_s_sum": round(gpu_vision_s, 4),
        "gpu_h2d_s_sum": round(gpu_h2d_s, 4), "gpu_decode_text_s_sum": round(gpu_decode_text_s, 4),
        "gpu_decode_tokens_per_s": round(gen_tokens / gpu_decode_window, 3) if gpu_decode_window > 0 else None,
        "gpu_prefill_tokens_per_s_approx": round(in_tokens / gpu_ttft_s, 1) if gpu_ttft_s > 0 else None,
        "processor_s_sum": _sum(c.get("processor_s") for c in calls),
        "message_build_s_sum": _sum(c.get("message_build_s") for c in calls),
        "chat_template_s_sum": _sum(c.get("chat_template_s") for c in calls),
        "index_cache_stats": ss.get("preprocess_cache_hits") and {
            "hits": ss.get("preprocess_cache_hits"), "misses": ss.get("preprocess_cache_misses")} or None,
        "preprocess_cache_hits": ss.get("preprocess_cache_hits"),
        "preprocess_cache_misses": ss.get("preprocess_cache_misses"),
        "queue_wait_s_sum": round(sum(queue_wait), 4),
        "queue_wait_s_mean": mean(queue_wait),
        "batch_size_counts": dict(batch_sizes),
        "batch_size_mean": round(sum(k * v for k, v in batch_sizes.items()) / max(1, sum(batch_sizes.values())), 3),
        "n_batch_events": len(batches),
        "padding_tokens_mean": mean(padding_tokens), "padding_tokens_max": max(padding_tokens) if padding_tokens else None,
        "padding_ratio_mean": mean(padding_ratios),
        "selection_decisions": len(selections),
        "selection_reasons": dict(sel_reasons),
        "selection_rejections": dict(sel_rejections),
        "attempt_rejections": dict(sel_attempt_fail),
        "memory_reduced_batches": ss.get("memory_reduced_batches"),
        "single_fallbacks": ss.get("single_fallbacks"),
        "backend_errors": ss.get("errors"),
        "memory_estimate_accuracy": mem_accuracy,
        "peak_call_vram_gb": round(peak_call_gb, 3),
        "peak_global_vram_gb": round(peak_global_gb, 3),
        "gpu_summary": gpu_summary,
        "investigation_elapsed_sum_s": round(inv_elapsed_sum, 3),
        "synthesis_elapsed_sum_s": round(syn_elapsed_sum, 3),
        "mllm_investigation_call_elapsed_sum_s": round(inv_call_elapsed_sum, 3),
        "mllm_synthesis_call_elapsed_sum_s": round(syn_call_elapsed_sum, 3),
        "expert_timing_s_sum": round(expert_timing_s, 4),
        "expert_wait_s_sum": round(expert_wait_s, 4),
        "expert_total_wall_s_sum": round(expert_total_wall_s, 4),
        "expert_calls_timing_n": len(expert_timings),
        "expert_cached_n": expert_cached_n,
        "expert_by_tool": expert_by_tool,
        "controller_evidence_residual_s_estimate": round(controller_residual, 3),
        "format_retries_total": sum(int(r.get("format_retries") or 0) for r in records),
        "truncated_calls_total": sum(int(r.get("truncated_calls") or 0) for r in records),
        "protocol_violations_total": sum(int(r.get("protocol_violations") or 0) for r in records),
        "synthesis_completed_n": sum(r.get("synthesis_status") == "completed" for r in records),
        "expert_calls_total": sum(int(r.get("expert_calls") or 0) for r in records),
        "model_turns_total": sum(int(r.get("model_turns") or 0) for r in records),
        "oom_failures_n": sum("outofmemory" in str(f.get("error") or "").lower() for f in failures),
        "failure_details": failures,
        "verdicts": {r["sample_id"]: {
            "verdict": r.get("verdict"), "local": r.get("local_manipulation"),
            "suspicious_regions": r.get("suspicious_regions"),
            "order": r.get("executed_order"), "expert_calls": r.get("expert_calls"),
            "model_turns": r.get("model_turns"), "first_tool": r.get("first_tool"),
            "synthesis_status": r.get("synthesis_status"),
            "format_retries": r.get("format_retries"),
            "truncated_calls": r.get("truncated_calls"),
            "protocol_violations": r.get("protocol_violations"),
        } for r in records},
    }
    out["_batch_details"] = batch_details
    return out


def compare_behavior(base_recs, opt_recs, samples):
    byid = {s["sample_id"]: s for s in samples}
    base = {r["sample_id"]: r for r in base_recs}
    opt = {r["sample_id"]: r for r in opt_recs}
    out = {
        "n_base": len(base), "n_opt": len(opt),
        "category_counts": {k: 0 for k in (
            "overall_label", "local_label", "bbox", "expert_order",
            "expert_count", "model_turns", "first_tool", "synthesis_status")},
        "n_any_behavior_field_changed": 0,
        "n_exact_raw_equal": 0, "n_raw_text_diff": 0,
        "overall_label_changes": [], "local_label_changes": [],
        "bbox_changes": [], "expert_order_changes": [],
        "expert_count_changes": [], "model_turns_changes": [],
        "first_tool_changes": [], "synthesis_status_changes": [],
        "first_raw_diffs": [], "changed_samples": [],
        "exact_raw_equal_samples": [],
    }
    for sid, b in base.items():
        o = opt.get(sid)
        if o is None:
            out["changed_samples"].append({"sample_id": sid, "reason": "missing_in_opt"})
            continue
        sample = byid.get(sid, {})
        truth_o = sample.get("label")
        truth_l = sample.get("local_manipulation")
        diffs = {}

        def add(cat, bv, ov, extra=None):
            diffs[cat] = {"base": bv, "opt": ov}
            out["category_counts"][cat] += 1
            if extra:
                diffs[cat].update(extra)

        if b.get("verdict") != o.get("verdict"):
            cls = classify_change(b.get("verdict"), o.get("verdict"), truth_o)
            add("overall_label", b.get("verdict"), o.get("verdict"),
                {"truth": truth_o, "change_class": cls})
            out["overall_label_changes"].append({
                "sample_id": sid, "truth": truth_o,
                "base": b.get("verdict"), "opt": o.get("verdict"),
                "change_class": cls})
        if b.get("local_manipulation") != o.get("local_manipulation"):
            cls = classify_change(b.get("local_manipulation"), o.get("local_manipulation"), truth_l)
            add("local_label", b.get("local_manipulation"), o.get("local_manipulation"),
                {"truth": truth_l, "change_class": cls})
            out["local_label_changes"].append({
                "sample_id": sid, "truth": truth_l,
                "base": b.get("local_manipulation"), "opt": o.get("local_manipulation"),
                "change_class": cls})
        bb = [x.get("bbox") if isinstance(x, dict) else None for x in (b.get("suspicious_regions") or [])]
        ob = [x.get("bbox") if isinstance(x, dict) else None for x in (o.get("suspicious_regions") or [])]
        if bb != ob:
            add("bbox", bb, ob)
            out["bbox_changes"].append({"sample_id": sid, "base": bb, "opt": ob})
        if (b.get("executed_order") or []) != (o.get("executed_order") or []):
            add("expert_order", b.get("executed_order"), o.get("executed_order"))
            out["expert_order_changes"].append({
                "sample_id": sid, "base": b.get("executed_order"), "opt": o.get("executed_order")})
        if b.get("expert_calls") != o.get("expert_calls"):
            add("expert_count", b.get("expert_calls"), o.get("expert_calls"))
            out["expert_count_changes"].append({
                "sample_id": sid, "base": b.get("expert_calls"), "opt": o.get("expert_calls")})
        if b.get("model_turns") != o.get("model_turns"):
            add("model_turns", b.get("model_turns"), o.get("model_turns"))
            out["model_turns_changes"].append({
                "sample_id": sid, "base": b.get("model_turns"), "opt": o.get("model_turns")})
        if b.get("first_tool") != o.get("first_tool"):
            add("first_tool", b.get("first_tool"), o.get("first_tool"))
            out["first_tool_changes"].append({
                "sample_id": sid, "base": b.get("first_tool"), "opt": o.get("first_tool")})
        if b.get("synthesis_status") != o.get("synthesis_status"):
            add("synthesis_status", b.get("synthesis_status"), o.get("synthesis_status"))
            out["synthesis_status_changes"].append({
                "sample_id": sid, "base": b.get("synthesis_status"), "opt": o.get("synthesis_status")})
        b_calls = b.get("model_calls") or []
        o_calls = o.get("model_calls") or []
        first_diff = None
        for i in range(max(len(b_calls), len(o_calls))):
            bc = b_calls[i] if i < len(b_calls) else {}
            oc = o_calls[i] if i < len(o_calls) else {}
            if (bc.get("raw_output") != oc.get("raw_output")
                    or bc.get("attempt") != oc.get("attempt")
                    or bc.get("protocol_mode") != oc.get("protocol_mode")):
                btxt = str(bc.get("raw_output") or "")
                otxt = str(oc.get("raw_output") or "")
                ncmp = min(len(btxt), len(otxt))
                char_off = next((j for j in range(ncmp) if btxt[j] != otxt[j]), None)
                if char_off is None and len(btxt) != len(otxt):
                    char_off = ncmp
                first_diff = {
                    "where": "model_call", "call_index": i,
                    "turn": bc.get("turn") or oc.get("turn"),
                    "attempt": bc.get("attempt"), "protocol_mode": bc.get("protocol_mode") or oc.get("protocol_mode"),
                    "first_char_offset": char_off,
                    "base_generated_tokens": (bc.get("generation_stats") or {}).get("generated_tokens"),
                    "opt_generated_tokens": (oc.get("generation_stats") or {}).get("generated_tokens"),
                    "base_around_diff": btxt[max(0, (char_off or 0) - 60):(char_off or 0) + 120],
                    "opt_around_diff": otxt[max(0, (char_off or 0) - 60):(char_off or 0) + 120],
                }
                break
        if ((b.get("synthesis_output_text") or "") != (o.get("synthesis_output_text") or "")
                and first_diff is None):
            first_diff = {"where": "synthesis",
                          "base_excerpt": str(b.get("synthesis_output_text") or "")[:300],
                          "opt_excerpt": str(o.get("synthesis_output_text") or "")[:300]}
        if first_diff is None:
            out["n_exact_raw_equal"] += 1
            out["exact_raw_equal_samples"].append(sid)
        else:
            out["n_raw_text_diff"] += 1
            out["first_raw_diffs"].append({"sample_id": sid, **first_diff})
        if diffs:
            out["n_any_behavior_field_changed"] += 1
            out["changed_samples"].append({
                "sample_id": sid, "diffs": diffs, "first_raw_diff": first_diff})
    return out


def _calls_by_key(rd: Path):
    out = defaultdict(dict)
    for ev in load_jsonl(rd / "perf_calls.jsonl"):
        if ev.get("schema") != "perf_call_14156/1":
            continue
        key = (ev.get("session_id"), ev.get("kind"), int(ev.get("call_index") or 0),
               int(ev.get("attempt") or 0))
        out[ev.get("session_id")][key] = ev
    return out


def input_consistency(base_dir: Path, opt_dir: Path, samples):
    base_recs = {r["sample_id"]: r for r in (load_json(base_dir / "records.json", []) or [])}
    opt_recs = {r["sample_id"]: r for r in (load_json(opt_dir / "records.json", []) or [])}
    base_calls = _calls_by_key(base_dir)
    opt_calls = _calls_by_key(opt_dir)
    first_prompt_match = first_tokens_match = first_image_tokens_match = 0
    first_pixel_present = first_pixel_unique = 0
    cross_collisions = []
    path_mismatches = []
    common_call_match = common_call_mismatch = 0
    hash_mismatch_examples = []
    pixel_hashes = defaultdict(list)
    for sample in samples:
        sid = sample["sample_id"]
        b = base_recs.get(sid)
        o = opt_recs.get(sid)
        if not b or not o:
            continue
        bmc = b.get("model_calls") or []
        omc = o.get("model_calls") or []
        if bmc and omc:
            if bmc[0].get("prompt_sha256") and bmc[0].get("prompt_sha256") == omc[0].get("prompt_sha256"):
                first_prompt_match += 1
            if (bmc[0].get("input_stats") or {}).get("input_tokens") == (omc[0].get("input_stats") or {}).get("input_tokens"):
                first_tokens_match += 1
            if (bmc[0].get("input_stats") or {}).get("image_tokens") == (omc[0].get("input_stats") or {}).get("image_tokens"):
                first_image_tokens_match += 1
        oc = opt_calls.get(sid)
        if oc:
            for key, ev in oc.items():
                if ev.get("call_index") == 1 and ev.get("attempt") == 0 and ev.get("kind") == "investigation":
                    ih = ev.get("input_hashes") or {}
                    if ih.get("pixel_values_sha16"):
                        first_pixel_present += 1
                        pixel_hashes[ih["pixel_values_sha16"]].append(sid)
                    fps = ev.get("image_fingerprints") or []
                    expected = str((ROOT / sample["path"]).resolve())
                    if not fps or not fps[0] or fps[0].get("path") != expected:
                        path_mismatches.append({"session_id": sid, "fps": fps, "expected": expected})
                    break
        # compare calls with matching prompt_sha between base and opt
        bmap = {}
        for mc in bmc:
            bmap[(int(mc.get("turn") or 0), int(mc.get("attempt") or 0),
                  mc.get("protocol_mode"))] = mc
        for mc in omc:
            key3 = (int(mc.get("turn") or 0), int(mc.get("attempt") or 0), mc.get("protocol_mode"))
            bmc0 = bmap.get(key3)
            if bmc0 and bmc0.get("prompt_sha256") and bmc0.get("prompt_sha256") == mc.get("prompt_sha256"):
                common_call_match += 1
                bi = (bmc0.get("input_stats") or {}).get("input_tokens")
                oi = (mc.get("input_stats") or {}).get("input_tokens")
                if bi != oi:
                    common_call_mismatch += 1
                    if len(hash_mismatch_examples) < 10:
                        hash_mismatch_examples.append(
                            {"session_id": sid, "turn": key3[0], "attempt": key3[1],
                             "base_tokens": bi, "opt_tokens": oi})
            elif bmc0 and bmc0.get("prompt_sha256") != mc.get("prompt_sha256"):
                pass
    for h, sids in pixel_hashes.items():
        uniq = sorted(set(sids))
        if len(uniq) > 1:
            cross_collisions.append({"pixel_sha16": h, "sessions": uniq})
    first_pixel_unique = sum(1 for _h, sids in pixel_hashes.items() if len(set(sids)) == 1)
    return {
        "n_samples": len(samples),
        "first_call_prompt_sha_match": first_prompt_match,
        "first_call_input_tokens_match": first_tokens_match,
        "first_call_image_tokens_match": first_image_tokens_match,
        "first_call_pixel_hash_present": first_pixel_present,
        "first_call_pixel_hash_unique_samples": first_pixel_unique,
        "cross_sample_first_call_pixel_hash_collisions": cross_collisions,
        "first_call_image_path_mismatches": path_mismatches,
        "common_prompt_sha_calls_matched": common_call_match,
        "common_prompt_sha_calls_token_mismatch": common_call_mismatch,
        "token_mismatch_examples": hash_mismatch_examples,
    }


def reproducibility_check(main_dir: Path, repeat_dir: Path, samples, baseline_dir: Path):
    main_recs = load_json(main_dir / "records.json", []) or []
    rep_recs = load_json(repeat_dir / "records.json", []) or []
    beh = compare_behavior(main_recs, rep_recs, samples)
    # batch grouping comparison per sample
    def grouping(rd):
        by = defaultdict(list)
        for ev in load_jsonl(rd / "perf_calls.jsonl"):
            if ev.get("schema") != "perf_call_14156/1":
                continue
            by[ev.get("session_id")].append({
                "call_index": ev.get("call_index"), "attempt": ev.get("attempt"),
                "kind": ev.get("kind"), "batch_size": ev.get("batch_size"),
                "batch_partners": sorted(ev.get("batch_partners") or []),
                "batch_id": ev.get("batch_id"),
                "input_hashes": ev.get("input_hashes"),
            })
        return by
    g1, g2 = grouping(main_dir), grouping(repeat_dir)
    grouping_changed = []
    hash_compared = hash_matched = 0
    for sid in sorted(set(g1) | set(g2)):
        def sig(rows):
            return [(r["call_index"], r["attempt"], r["kind"], r["batch_size"],
                     tuple(r["batch_partners"])) for r in rows]
        if sig(g1.get(sid, [])) != sig(g2.get(sid, [])):
            grouping_changed.append({
                "sample_id": sid, "main": sig(g1.get(sid, [])), "repeat": sig(g2.get(sid, []))})
        # compare input hashes per call index/attempt/kind when both have
        m1 = {(r["call_index"], r["attempt"], r["kind"]): r for r in g1.get(sid, [])}
        m2 = {(r["call_index"], r["attempt"], r["kind"]): r for r in g2.get(sid, [])}
        for k in set(m1) & set(m2):
            h1, h2 = m1[k].get("input_hashes"), m2[k].get("input_hashes")
            if h1 and h2:
                hash_compared += 1
                if h1 == h2:
                    hash_matched += 1
    return {
        "behavior": beh,
        "batch_grouping_changed_samples": [x["sample_id"] for x in grouping_changed],
        "batch_grouping_changed_n": len(grouping_changed),
        "batch_grouping_changes": grouping_changed[:12],
        "paired_call_input_hash_compared": hash_compared,
        "paired_call_input_hash_matched": hash_matched,
        "input_consistency_vs_baseline": input_consistency(baseline_dir, repeat_dir, samples),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--exp", type=Path, default=EXP157)
    parser.add_argument("--old-exp", type=Path, default=EXP156)
    args = parser.parse_args()
    exp = args.exp.resolve()
    old_exp = args.old_exp.resolve()
    OUT.mkdir(parents=True, exist_ok=True)
    samples = load_json(exp / "samples_12.json", {}).get("samples", [])
    if not samples:
        samples = load_json(old_exp / "samples_12.json", {}).get("samples", [])
    runs = {}
    run_dirs = {}
    # 32GB baseline/optimized from old summary for comparison
    old_summary = load_json(old_exp / "analysis/summary.json", {}) or {}
    old_runs = old_summary.get("runs") or {}
    # new 48GB runs
    scan = []
    for sub in ("baseline48", "optimized", "repro"):
        root = exp / sub
        if not root.exists():
            continue
        if sub == "baseline48":
            for d in sorted(root.iterdir()):
                if d.is_dir() and (d / "records.json").exists():
                    scan.append((f"48baseline_{d.name}", d))
        else:
            for d in sorted(root.iterdir()):
                if d.is_dir() and (d / "records.json").exists():
                    scan.append((f"{sub}_{d.name}", d))
    for name, rd in scan:
        info = analyze_run(rd)
        run_dirs[name] = rd
        runs[name] = info
    # baseline key aliases
    if "48baseline_fast" in runs:
        runs["48baseline_fast"]["baseline_for"] = "fast"
    if "48baseline_deep" in runs:
        runs["48baseline_deep"]["baseline_for"] = "deep"
    # comparisons: new opt/repro vs 48 baseline, and 48 baseline vs 32 baseline
    comparisons = {}
    baseline_by_mode = {}
    for name, r in runs.items():
        if name.startswith("48baseline_"):
            baseline_by_mode[r.get("mode")] = name
    for name, r in runs.items():
        if name.startswith("48baseline_"):
            continue
        base_key = baseline_by_mode.get(r.get("mode"))
        if not base_key:
            continue
        b = runs[base_key]
        bd = run_dirs[base_key]
        od = run_dirs[name]
        brecs = load_json(bd / "records.json", []) or []
        orecs = load_json(od / "records.json", []) or []
        beh = compare_behavior(brecs, orecs, samples)
        comparisons[name] = {
            "base": base_key, "mode": r.get("mode"),
            "concurrency": r.get("concurrency"),
            "real_experts": r.get("real_experts"),
            "memory_profile": r.get("memory_profile"),
            "speedup_wall_total": round(b["wall_elapsed_s"] / r["wall_elapsed_s"], 3) if r.get("wall_elapsed_s") else None,
            "speedup_steady_wall_excl_load": (
                round(b["steady_wall_s_excl_model_load"] / r["steady_wall_s_excl_model_load"], 3)
                if r.get("steady_wall_s_excl_model_load") and b.get("steady_wall_s_excl_model_load") else None),
            "images_per_hour_speedup": (
                round(r["images_per_hour_total_wall"] / b["images_per_hour_total_wall"], 3)
                if r.get("images_per_hour_total_wall") and b.get("images_per_hour_total_wall") else None),
            "gpu_decode_tokens_per_s_speedup": (
                round(r["gpu_decode_tokens_per_s"] / b["gpu_decode_tokens_per_s"], 3)
                if r.get("gpu_decode_tokens_per_s") and b.get("gpu_decode_tokens_per_s") else None),
            "peak_vs_base_gb": (
                round((r.get("peak_call_vram_gb") or 0) - (b.get("peak_call_vram_gb") or 0), 3)
                if r.get("peak_call_vram_gb") and b.get("peak_call_vram_gb") else None),
            "behavior": beh,
            "input_consistency": input_consistency(bd, od, samples),
        }
    # 48 baseline vs 32 baseline behavior/input comparison
    baseline_48_vs_32 = {}
    for mode in ("fast", "deep"):
        b48 = runs.get(f"48baseline_{mode}")
        old_name = f"baseline_{mode}"
        old_r = old_runs.get(old_name)
        if b48 and old_r:
            old_dir = old_exp / "baseline" / mode
            new_dir = run_dirs.get(f"48baseline_{mode}")
            if old_dir.exists() and new_dir:
                beh = compare_behavior(load_json(old_dir / "records.json", []) or [],
                                       load_json(new_dir / "records.json", []) or [], samples)
                baseline_48_vs_32[mode] = {
                    "speedup_48_vs_32_wall": round(old_r["wall_elapsed_s"] / b48["wall_elapsed_s"], 3) if b48.get("wall_elapsed_s") else None,
                    "speedup_48_vs_32_decode": (
                        round(b48["gpu_decode_tokens_per_s"] / old_r["gpu_decode_tokens_per_s"], 3)
                        if b48.get("gpu_decode_tokens_per_s") and old_r.get("gpu_decode_tokens_per_s") else None),
                    "behavior": beh,
                }
    # accuracy per run
    for name, r in runs.items():
        rd = run_dirs[name]
        recs = load_json(rd / "records.json", []) or []
        r["accuracy"] = score_accuracy(recs, samples)
    # reproducibility pairs: repro dirs named e.g. fast_c4_r2 match optimized/fast_c4
    reproduc = {}
    for name, rd in run_dirs.items():
        if not name.startswith("repro_"):
            continue
        base_name = "optimized_" + name[len("repro_"):].replace("_r2", "")
        if base_name in run_dirs:
            reproduc[name] = reproducibility_check(run_dirs[base_name], rd, samples,
                                                   run_dirs.get(baseline_by_mode.get(runs[base_name].get("mode")), EXP157 / "baseline48" / runs[base_name].get("mode", "fast")))
    # cross-run first-call pixel/input hash consistency among optimized runs
    first_hash_by_sample = defaultdict(dict)
    for name, rd in run_dirs.items():
        if name.startswith("48baseline_") or name.startswith("repro_"):
            continue
        for ev in load_jsonl(rd / "perf_calls.jsonl"):
            if ev.get("schema") != "perf_call_14156/1":
                continue
            if ev.get("kind") == "investigation" and ev.get("call_index") == 1 and ev.get("attempt") == 0:
                ih = ev.get("input_hashes") or {}
                if ih:
                    first_hash_by_sample[ev.get("session_id")][name] = ih
    cross_run_hash = {
        "n_samples": len(first_hash_by_sample),
        "pixel_values_sha16_consistent_samples": 0,
        "input_ids_sha16_consistent_samples": 0,
        "mm_token_type_ids_sha16_consistent_samples": 0,
        "image_grid_thw_sha16_consistent_samples": 0,
        "variants": [],
    }
    for sid, per_run in first_hash_by_sample.items():
        for key, outkey in (
                ("pixel_values_sha16", "pixel_values_sha16_consistent_samples"),
                ("input_ids_sha16", "input_ids_sha16_consistent_samples"),
                ("mm_token_type_ids_sha16", "mm_token_type_ids_sha16_consistent_samples"),
                ("image_grid_thw_sha16", "image_grid_thw_sha16_consistent_samples")):
            vals = {h.get(key) for h in per_run.values() if h.get(key)}
            if len(vals) == 1:
                cross_run_hash[outkey] += 1
            elif len(vals) > 1:
                cross_run_hash["variants"].append({"session_id": sid, "key": key, "values": sorted(vals)})
    # cross-run input consistency among all 48 optimized runs & baseline
    input_consistency_all = {}
    for name, rd in run_dirs.items():
        if name.startswith("48baseline_"):
            continue
        mode = runs[name].get("mode")
        bkey = baseline_by_mode.get(mode)
        if bkey:
            input_consistency_all[name] = input_consistency(run_dirs[bkey], rd, samples)
    # batch details all runs
    all_batch_details = []
    for name, r in runs.items():
        for b in r.pop("_batch_details", []) or []:
            all_batch_details.append({"run": name, "mode": r.get("mode"), **b})
    (OUT / "batch_details.json").write_text(
        json.dumps(all_batch_details, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # fresh 48GB expert measurements summary (if present)
    expert = load_json(exp / "expert_measurements/expert_timings.json", {}) or {}
    expert_summary = {}
    for key in ("probe", "trufor_real", "pim_real",
                "trufor_cache_lookup", "pim_cache_lookup"):
        entries = [v for v in (expert.get(key) or {}).values() if isinstance(v, dict)]
        vals = [v["elapsed_s"] for v in entries if v.get("elapsed_s") is not None]
        if not vals:
            continue
        item = {
            "n": len(vals), "sum_s": round(sum(vals), 4),
            "mean_s": round(sum(vals) / len(vals), 4),
            "median_s": sorted(vals)[len(vals) // 2],
            "min_s": min(vals), "max_s": max(vals), "first_elapsed_s": vals[0],
        }
        if len(vals) > 1:
            warm = vals[1:]
            item["mean_excl_first_s"] = round(sum(warm) / len(warm), 4)
            item["sum_excl_first_s"] = round(sum(warm), 4)
        expert_summary[key] = item
    if expert.get("model_load_s"):
        expert_summary["model_load_s"] = expert.get("model_load_s")
    for pk in ("probe_peak_vram_gb", "trufor_real_peak_vram_gb", "pim_real_peak_vram_gb"):
        if expert.get(pk) is not None:
            expert_summary[pk] = expert.get(pk)
    summary = {
        "schema": "inference_accel_analysis_14157/1",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "n_samples": len(samples),
        "runs": runs,
        "run_dirs": {k: (str(v.relative_to(ROOT)) if v.is_relative_to(ROOT) else str(v))
                     for k, v in run_dirs.items()},
        "comparisons": comparisons,
        "baseline_48_vs_32": baseline_48_vs_32,
        "reproducibility": reproduc,
        "input_consistency_all_vs_48baseline": input_consistency_all,
        "cross_run_first_call_hash_consistency": cross_run_hash,
        "expert_measurements": expert_summary,
        "old_32gb_runs": old_runs,
        "old_32gb_comparisons": old_summary.get("comparisons") or {},
    }
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # per image comparison across all runs
    per_image = []
    for s in samples:
        sid = s["sample_id"]
        row = {"sample_id": sid, "dataset": s.get("dataset"),
               "label": s.get("label"), "local_truth": s.get("local_manipulation"),
               "path": s.get("path")}
        for name, r in runs.items():
            v = (r.get("verdicts") or {}).get(sid) or {}
            if not v:
                continue
            row[f"{name}_verdict"] = v.get("verdict")
            row[f"{name}_local"] = v.get("local")
            row[f"{name}_order"] = ",".join(v.get("order") or [])
            row[f"{name}_expert_calls"] = v.get("expert_calls")
            row[f"{name}_turns"] = v.get("model_turns")
            row[f"{name}_bboxes"] = v.get("suspicious_regions")
            row[f"{name}_synthesis"] = v.get("synthesis_status")
        per_image.append(row)
    (OUT / "per_image_comparison.json").write_text(
        json.dumps(per_image, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    fields = []
    for row in per_image:
        for k in row:
            if k not in fields:
                fields.append(k)
    with (OUT / "per_image_comparison.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for row in per_image:
            w.writerow({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v)
                        for k, v in row.items()})
    # flat runs summary csv
    run_fields = [
        "run", "mode", "runtime", "concurrency", "memory_profile", "real_experts",
        "n_records", "n_failures", "wall_elapsed_s", "wall_per_image_s",
        "model_load_s", "images_per_hour_total_wall", "per_image_elapsed_mean_s",
        "per_image_elapsed_p50_s", "per_image_elapsed_p95_s", "total_generated_tokens",
        "total_input_tokens", "gpu_decode_tokens_per_s", "ttft_mean_s",
        "gpu_generate_s_sum", "gpu_ttft_s_sum", "gpu_decode_window_s",
        "gpu_vision_encoder_s_sum", "processor_s_sum", "expert_timing_s_sum",
        "expert_wait_s_sum", "peak_call_vram_gb", "gpu_util_mean",
        "gpu_mem_used_mb_max", "batch_size_mean", "batch_size_counts",
        "selection_decisions", "selection_rejections", "attempt_rejections",
        "memory_reduced_batches", "single_fallbacks", "backend_errors",
        "format_retries_total", "truncated_calls_total", "protocol_violations_total",
        "synthesis_completed_n", "speedup_wall_total", "speedup_steady_wall_excl_load",
        "gpu_decode_tokens_per_s_speedup", "behavior_any_field_changed_n",
        "overall_label_changes_n", "local_label_changes_n", "bbox_changes_n",
        "expert_order_changes_n", "expert_count_changes_n", "exact_raw_equal_n",
        "overall_correct", "local_correct", "both_correct",
        "local_detection_tp", "local_false_positive_fp",
        "overall_abstain", "local_abstain",
        "iou_bbox_mean_zero_imputed", "iou_mask_mean_zero_imputed",
    ]
    with (OUT / "runs_summary.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=run_fields)
        w.writeheader()
        for name, r in runs.items():
            comp = comparisons.get(name) or {}
            beh = comp.get("behavior") or {}
            cats = beh.get("category_counts") or {}
            gs = r.get("gpu_summary") or {}
            acc = r.get("accuracy") or {}
            w.writerow({
                "run": name, "mode": r.get("mode"), "runtime": r.get("runtime"),
                "concurrency": r.get("concurrency"), "memory_profile": r.get("memory_profile"),
                "real_experts": r.get("real_experts"),
                "n_records": r.get("n_records"), "n_failures": r.get("n_failures"),
                "wall_elapsed_s": r.get("wall_elapsed_s"),
                "wall_per_image_s": r.get("wall_per_image_s"),
                "model_load_s": r.get("model_load_s"),
                "images_per_hour_total_wall": r.get("images_per_hour_total_wall"),
                "per_image_elapsed_mean_s": r.get("per_image_elapsed_mean_s"),
                "per_image_elapsed_p50_s": r.get("per_image_elapsed_p50_s"),
                "per_image_elapsed_p95_s": r.get("per_image_elapsed_p95_s"),
                "total_generated_tokens": r.get("total_generated_tokens"),
                "total_input_tokens": r.get("total_input_tokens"),
                "gpu_decode_tokens_per_s": r.get("gpu_decode_tokens_per_s"),
                "ttft_mean_s": r.get("ttft_mean_s"),
                "gpu_generate_s_sum": r.get("gpu_generate_s_sum"),
                "gpu_ttft_s_sum": r.get("gpu_ttft_s_sum"),
                "gpu_decode_window_s": r.get("gpu_decode_window_s"),
                "gpu_vision_encoder_s_sum": r.get("gpu_vision_encoder_s_sum"),
                "processor_s_sum": r.get("processor_s_sum"),
                "expert_timing_s_sum": r.get("expert_timing_s_sum"),
                "expert_wait_s_sum": r.get("expert_wait_s_sum"),
                "peak_call_vram_gb": r.get("peak_call_vram_gb"),
                "gpu_util_mean": gs.get("gpu_util_mean"),
                "gpu_mem_used_mb_max": gs.get("mem_used_mb_max"),
                "batch_size_mean": r.get("batch_size_mean"),
                "batch_size_counts": json.dumps(r.get("batch_size_counts") or {}, ensure_ascii=False),
                "selection_decisions": r.get("selection_decisions"),
                "selection_rejections": json.dumps(r.get("selection_rejections") or {}, ensure_ascii=False),
                "attempt_rejections": json.dumps(r.get("attempt_rejections") or {}, ensure_ascii=False),
                "memory_reduced_batches": r.get("memory_reduced_batches"),
                "single_fallbacks": r.get("single_fallbacks"),
                "backend_errors": r.get("backend_errors"),
                "format_retries_total": r.get("format_retries_total"),
                "truncated_calls_total": r.get("truncated_calls_total"),
                "protocol_violations_total": r.get("protocol_violations_total"),
                "synthesis_completed_n": r.get("synthesis_completed_n"),
                "speedup_wall_total": comp.get("speedup_wall_total"),
                "speedup_steady_wall_excl_load": comp.get("speedup_steady_wall_excl_load"),
                "gpu_decode_tokens_per_s_speedup": comp.get("gpu_decode_tokens_per_s_speedup"),
                "behavior_any_field_changed_n": beh.get("n_any_behavior_field_changed"),
                "overall_label_changes_n": cats.get("overall_label"),
                "local_label_changes_n": cats.get("local_label"),
                "bbox_changes_n": cats.get("bbox"),
                "expert_order_changes_n": cats.get("expert_order"),
                "expert_count_changes_n": cats.get("expert_count"),
                "exact_raw_equal_n": beh.get("n_exact_raw_equal"),
                "overall_correct": acc.get("overall_correct"),
                "local_correct": acc.get("local_correct"),
                "both_correct": acc.get("both_correct"),
                "local_detection_tp": acc.get("local_detection_tp"),
                "local_false_positive_fp": acc.get("local_false_positive_fp"),
                "overall_abstain": acc.get("overall_abstain"),
                "local_abstain": acc.get("local_abstain"),
                "iou_bbox_mean_zero_imputed": acc.get("iou_bbox_mean_zero_imputed"),
                "iou_mask_mean_zero_imputed": acc.get("iou_mask_mean_zero_imputed"),
            })
    # concise stdout
    print(json.dumps({
        "runs": {k: {kk: v.get(kk) for kk in (
            "mode", "concurrency", "memory_profile", "real_experts",
            "wall_elapsed_s", "images_per_hour_total_wall", "gpu_decode_tokens_per_s",
            "peak_call_vram_gb", "batch_size_mean", "batch_size_counts", "n_failures")}
            for k, v in runs.items()},
        "comparisons": {k: {kk: v.get(kk) for kk in (
            "speedup_wall_total", "gpu_decode_tokens_per_s_speedup")} |
            {"behavior_changed": v["behavior"]["n_any_behavior_field_changed"],
             "overall_label_changes": v["behavior"]["category_counts"]["overall_label"],
             "local_label_changes": v["behavior"]["category_counts"]["local_label"],
             "bbox_changes": v["behavior"]["category_counts"]["bbox"],
             "exact_raw_equal": v["behavior"]["n_exact_raw_equal"]}
            for k, v in comparisons.items()},
        "reproducibility": {k: {"batch_grouping_changed_n": v["batch_grouping_changed_n"],
                                "exact_raw_equal": v["behavior"]["n_exact_raw_equal"],
                                "overall_label_changes": v["behavior"]["category_counts"]["overall_label"],
                                "local_label_changes": v["behavior"]["category_counts"]["local_label"]}
                            for k, v in reproduc.items()},
        "written": str(OUT),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
