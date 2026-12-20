#!/usr/bin/env python3
"""§14.156: analyze baseline and optimized 12-image performance + behavior."""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "sft_data/inference_acceleration_14156_20261220"
OUT = EXP / "analysis"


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


def stage_from_record(rec):
    st = rec.get("stage_timing") or {}
    inv = rec.get("investigation_elapsed_s")
    syn = rec.get("synthesis_elapsed_s")
    if inv is None:
        inv = st.get("investigation_elapsed_s")
    if syn is None:
        syn = st.get("synthesis_elapsed_s")
    if inv is None and syn is None:
        # fast records have no separate stage_timing: elapsed_s is the whole
        # investigation/session duration and synthesis is not run in fast.
        inv = rec.get("elapsed_s")
        syn = 0.0
    if inv is None:
        inv = max(0.0, float(rec.get("elapsed_s") or 0) - float(syn or 0))
    if syn is None:
        syn = 0.0
    return inv, syn


def analyze_run(rd: Path) -> dict:
    meta = load_json(rd / "run_meta.json", {}) or {}
    records = load_json(rd / "records.json", []) or []
    events = load_jsonl(rd / "perf_calls.jsonl")
    calls = [e for e in events if e.get("schema") == "perf_call_14156/1"]
    batches = [e for e in events if e.get("schema") == "perf_batch_14156/1"]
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
    # Baseline's first session contains lazy model loading; remove it for pure
    # per-image latency while keeping cold total in wall/session_raw fields.
    adjusted_elapsed = list(session_elapsed)
    if records and model_load_s and meta.get("runtime") == "baseline":
        adjusted_elapsed[0] = max(0.0, adjusted_elapsed[0] - float(model_load_s))
    inv_calls = [c for c in calls if c.get("kind") == "investigation"]
    syn_calls = [c for c in calls if c.get("kind") == "synthesis"]
    gen_tokens = sum(int(c.get("generated_tokens") or 0) for c in calls)
    in_tokens = sum(int(c.get("input_tokens") or 0) for c in calls)
    # GPU-level generation spans: batch events when present, else per-call.
    if batches:
        gpu_gen_s = sum(float(b.get("generate_s") or 0) for b in batches)
        gpu_ttft_s = sum(float(b.get("ttft_s") or 0) for b in batches
                         if b.get("ttft_s") is not None)
        gpu_vision_s = sum(float(b.get("vision_encoder_s") or 0) for b in batches
                           if b.get("vision_encoder_s") is not None)
        gpu_h2d_s = sum(float(b.get("h2d_s") or 0) for b in batches)
        gpu_decode_text_s = sum(float(b.get("decode_text_s") or 0) for b in batches)
        batch_sizes = Counter(int(b.get("batch_size") or 1) for b in batches)
        ss = (meta.get("runtime_meta") or {}).get("backend_stats") or {}
    else:
        gpu_gen_s = sum(float(c.get("generate_s") or 0) for c in calls)
        gpu_ttft_s = sum(float(c.get("ttft_s") or 0) for c in calls
                         if c.get("ttft_s") is not None)
        gpu_vision_s = sum(float(c.get("vision_encoder_s") or 0) for c in calls
                           if c.get("vision_encoder_s") is not None)
        gpu_h2d_s = sum(float(c.get("h2d_s") or 0) for c in calls)
        gpu_decode_text_s = sum(float(c.get("decode_text_s") or 0) for c in calls)
        batch_sizes = Counter(1 for _ in calls)
        ss = {}
    ttfts = [float(c.get("ttft_s")) for c in calls if c.get("ttft_s") is not None]
    inv_call_el = [float(c.get("elapsed_total_s") or 0) for c in inv_calls]
    syn_call_el = [float(c.get("elapsed_total_s") or 0) for c in syn_calls]
    first_inv_calls = [c for c in inv_calls
                       if c.get("call_index") == 1 and c.get("attempt") == 0]
    first_inv_el = [float(c.get("elapsed_total_s") or 0) for c in first_inv_calls]
    batch_events = batches if batches else []
    dec_rates = [float(c.get("decode_tokens_per_s")) for c in calls
                 if c.get("decode_tokens_per_s") is not None]
    message_build_s = sum(float(c.get("message_build_s") or 0) for c in calls)
    processor_s = sum(float(c.get("processor_s") or 0) for c in calls)
    chat_tpl_s = sum(float(c.get("chat_template_s") or 0) for c in calls)
    image_collect_s = sum(float(c.get("image_collect_s") or 0) for c in calls)
    decode_text_s = sum(float(c.get("decode_text_s") or 0) for c in calls)
    queue_wait = [float(c.get("queue_wait_s") or 0) for c in calls]
    repeat_tokens = sum(int(c.get("prefix_repeat_tokens_est") or 0) for c in calls)
    system_tokens = [int(c.get("system_prompt_tokens") or 0) for c in calls
                     if c.get("system_prompt_tokens") is not None]
    images_attached = [int(c.get("images_attached") or 0) for c in calls]
    image_tokens = sum(int(c.get("image_tokens") or 0) for c in calls)
    peak_call_gb = max((float(c.get("call_peak_vram_gb") or 0) for c in calls),
                       default=0.0)
    peak_global_gb = max((float(c.get("global_peak_vram_gb") or 0) for c in calls),
                         default=0.0)
    # Stage/session totals
    inv_elapsed_sum = sum(float(stage_from_record(r)[0] or 0) for r in records)
    syn_elapsed_sum = sum(float(stage_from_record(r)[1] or 0) for r in records)
    expert_timing_s = sum(
        float(x.get("elapsed_s") or 0)
        for r in records for x in (r.get("expert_timings") or []))
    expert_cached_n = sum(
        bool(x.get("cached"))
        for r in records for x in (r.get("expert_timings") or []))
    expert_n = sum(len(r.get("expert_timings") or []) for r in records)
    inv_call_elapsed_sum = sum(float(c.get("elapsed_total_s") or 0) for c in inv_calls)
    syn_call_elapsed_sum = sum(float(c.get("elapsed_total_s") or 0) for c in syn_calls)
    controller_residual = (inv_elapsed_sum - inv_call_elapsed_sum - expert_timing_s)
    wall = float(meta.get("wall_elapsed_s") or 0)
    n = len(records)
    steady_sum = sum(session_elapsed)
    raw_sum = sum(session_elapsed)
    throughput_total = round(n / (wall / 3600.0), 3) if wall > 0 else None
    throughput_steady = round(n / (sum(adjusted_elapsed) / 3600.0), 3) if adjusted_elapsed else None
    gpu_decode_window = max(0.0, gpu_gen_s - gpu_ttft_s)
    out = {
        "run_dir": str(rd.relative_to(ROOT)) if rd.is_relative_to(ROOT) else str(rd),
        "runtime": meta.get("runtime"),
        "mode": meta.get("mode"),
        "concurrency": meta.get("concurrency"),
        "real_experts": bool(meta.get("real_experts")),
        "memory_safe": meta.get("memory_safe"),
        "batch_window_ms": meta.get("batch_window_ms"),
        "image_cache": meta.get("image_cache"),
        "release_mode": meta.get("release_mode"),
        "n_records": n,
        "n_failures": len(failures),
        "wall_elapsed_s": round(wall, 3),
        "wall_per_image_s": round(wall / n, 3) if n else None,
        "steady_wall_s_excl_model_load": (
            round(max(0.0, wall - float(model_load_s or 0)), 3) if wall else None),
        "images_per_hour_steady_wall": (
            round(n / (max(1e-9, wall - float(model_load_s or 0)) / 3600.0), 3)
            if wall and n and wall > float(model_load_s or 0) else None),
        "model_load_s": model_load_s,
        "sessions_elapsed_sum_s": round(raw_sum, 3),
        "sessions_elapsed_sum_adjusted_s": round(sum(adjusted_elapsed), 3),
        "per_image_elapsed_mean_s": mean(adjusted_elapsed),
        "per_image_elapsed_median_s": median(adjusted_elapsed),
        "per_image_elapsed_p50_s": round(pct(adjusted_elapsed, 0.50), 3) if adjusted_elapsed else None,
        "per_image_elapsed_p95_s": round(pct(adjusted_elapsed, 0.95), 3) if adjusted_elapsed else None,
        "per_image_elapsed_max_s": round(max(adjusted_elapsed), 3) if adjusted_elapsed else None,
        "images_per_hour_total_wall": throughput_total,
        "images_per_hour_adjusted_sessions": throughput_steady,
        "n_model_calls": len(calls),
        "n_investigation_calls": len(inv_calls),
        "n_synthesis_calls": len(syn_calls),
        "total_input_tokens": in_tokens,
        "total_generated_tokens": gen_tokens,
        "mean_input_tokens_per_call": mean([c.get("input_tokens") for c in calls]),
        "max_input_tokens_per_call": max((int(c.get("input_tokens") or 0) for c in calls), default=None),
        "mean_generated_tokens_per_call": mean([c.get("generated_tokens") for c in calls]),
        "max_generated_tokens_per_call": max((int(c.get("generated_tokens") or 0) for c in calls), default=None),
        "mean_images_attached_per_call": mean(images_attached),
        "max_images_attached": max(images_attached) if images_attached else None,
        "mean_messages_per_call": mean([c.get("n_messages") for c in calls if c.get("n_messages") is not None]),
        "max_messages_per_call": max((int(c.get("n_messages") or 0) for c in calls), default=None),
        "mean_history_text_chars_per_call": mean(
            [c.get("history_text_chars") for c in calls if c.get("history_text_chars") is not None]),
        "total_image_tokens": image_tokens,
        "mean_system_prompt_tokens": mean(system_tokens),
        "prefix_repeat_tokens_sum": repeat_tokens,
        "prefix_repeat_ratio_weighted": (round(repeat_tokens / max(1, in_tokens), 4)
                                         if in_tokens else None),
        "investigation_call_elapsed_mean_s": mean(inv_call_el),
        "investigation_call_elapsed_p50_s": (round(pct(inv_call_el, 0.50), 3)
                                             if inv_call_el else None),
        "investigation_call_elapsed_p95_s": (round(pct(inv_call_el, 0.95), 3)
                                             if inv_call_el else None),
        "synthesis_call_elapsed_mean_s": mean(syn_call_el),
        "first_investigation_call_elapsed_mean_s": mean(first_inv_el),
        "first_investigation_call_n": len(first_inv_el),
        "n_batch_events": len(batch_events),
        "ttft_mean_s": mean(ttfts),
        "ttft_p50_s": round(pct(ttfts, 0.50), 4) if ttfts else None,
        "ttft_p95_s": round(pct(ttfts, 0.95), 4) if ttfts else None,
        "decode_tokens_per_s_mean_call": mean(dec_rates),
        "gpu_generate_s_sum": round(gpu_gen_s, 4),
        "gpu_ttft_s_sum": round(gpu_ttft_s, 4),
        "gpu_decode_window_s": round(gpu_decode_window, 4),
        "gpu_vision_encoder_s_sum": round(gpu_vision_s, 4),
        "gpu_h2d_s_sum": round(gpu_h2d_s, 4),
        "gpu_decode_text_s_sum": round(gpu_decode_text_s, 4),
        "gpu_decode_tokens_per_s": (
            round(gen_tokens / gpu_decode_window, 3) if gpu_decode_window > 0 else None),
        "gpu_prefill_tokens_per_s_approx": (
            round(in_tokens / gpu_ttft_s, 1) if gpu_ttft_s > 0 else None),
        "message_build_s_sum": round(message_build_s, 4),
        "processor_s_sum": round(processor_s, 4),
        "chat_template_s_sum": round(chat_tpl_s, 4),
        "image_collect_s_sum": round(image_collect_s, 4),
        "decode_text_s_sum": round(decode_text_s, 4),
        "processor_input_tokens_per_s": (
            round(in_tokens / processor_s, 1) if processor_s > 0 else None),
        "images_attached_total": sum(images_attached),
        "queue_wait_s_sum": round(sum(queue_wait), 4),
        "queue_wait_s_mean": mean(queue_wait),
        "batch_size_counts": dict(batch_sizes),
        "batch_size_mean": round(
            sum(k * v for k, v in batch_sizes.items()) / max(1, sum(batch_sizes.values())), 3),
        "memory_reduced_batches": ss.get("memory_reduced_batches"),
        "single_fallbacks": ss.get("single_fallbacks"),
        "backend_errors": ss.get("errors"),
        "peak_call_vram_gb": round(peak_call_gb, 3),
        "peak_global_vram_gb": round(peak_global_gb, 3),
        "gpu_summary": gpu_summary,
        "investigation_elapsed_sum_s": round(inv_elapsed_sum, 3),
        "synthesis_elapsed_sum_s": round(syn_elapsed_sum, 3),
        "mllm_investigation_call_elapsed_sum_s": round(inv_call_elapsed_sum, 3),
        "mllm_synthesis_call_elapsed_sum_s": round(syn_call_elapsed_sum, 3),
        "expert_timing_s_sum": round(expert_timing_s, 4),
        "expert_calls_timing_n": expert_n,
        "expert_cached_n": expert_cached_n,
        "controller_evidence_residual_s_estimate": round(controller_residual, 3),
        "format_retries_total": sum(int(r.get("format_retries") or 0) for r in records),
        "truncated_calls_total": sum(int(r.get("truncated_calls") or 0) for r in records),
        "protocol_violations_total": sum(int(r.get("protocol_violations") or 0) for r in records),
        "synthesis_completed_n": sum(
            r.get("synthesis_status") == "completed" for r in records),
        "verdicts": {r["sample_id"]: {
            "verdict": r.get("verdict"),
            "local": r.get("local_manipulation"),
            "suspicious_regions": r.get("suspicious_regions"),
            "order": r.get("executed_order"),
            "expert_calls": r.get("expert_calls"),
            "model_turns": r.get("model_turns"),
            "first_tool": r.get("first_tool"),
            "synthesis_status": r.get("synthesis_status"),
            "format_retries": r.get("format_retries"),
            "truncated_calls": r.get("truncated_calls"),
            "protocol_violations": r.get("protocol_violations"),
        } for r in records},
    }
    out["stage_share"] = {
        "gpu_generate_fraction_of_wall": (round(gpu_gen_s / wall, 4) if wall else None),
        "gpu_decode_fraction_of_generate": (
            round(gpu_decode_window / gpu_gen_s, 4) if gpu_gen_s else None),
        "gpu_ttft_fraction_of_generate": (round(gpu_ttft_s / gpu_gen_s, 4) if gpu_gen_s else None),
        "synthesis_fraction_of_wall": (round(syn_elapsed_sum / wall, 4) if wall else None),
        "expert_fraction_of_wall": (round(expert_timing_s / wall, 4) if wall else None),
        "processor_fraction_of_wall": (round(processor_s / wall, 4) if wall else None),
    }
    return out


def compare_behavior(base_dir: Path, opt_dir: Path) -> dict:
    base_recs = {r["sample_id"]: r for r in (load_json(base_dir / "records.json", []) or [])}
    opt_recs = {r["sample_id"]: r for r in (load_json(opt_dir / "records.json", []) or [])}
    changed = []
    first_diffs = []
    exact_raw_equal = []
    for sid, b in base_recs.items():
        o = opt_recs.get(sid)
        if o is None:
            changed.append({"sample_id": sid, "reason": "missing_in_optimized"})
            continue
        keys = ["verdict", "local_manipulation", "executed_order", "expert_calls",
                "model_turns", "first_tool", "synthesis_status"]
        diffs = {k: {"base": b.get(k), "opt": o.get(k)}
                 for k in keys if b.get(k) != o.get(k)}
        # compare suspicious regions bbox lists
        bb = [(x.get("bbox") if isinstance(x, dict) else None)
              for x in (b.get("suspicious_regions") or [])]
        ob = [(x.get("bbox") if isinstance(x, dict) else None)
              for x in (o.get("suspicious_regions") or [])]
        if bb != ob:
            diffs["suspicious_bboxes"] = {"base": bb, "opt": ob}
        b_calls = b.get("model_calls") or []
        o_calls = o.get("model_calls") or []
        first_diff = None
        for i in range(max(len(b_calls), len(o_calls))):
            bc = b_calls[i] if i < len(b_calls) else {}
            oc = o_calls[i] if i < len(o_calls) else {}
            if (bc.get("raw_output") != oc.get("raw_output")
                    or bc.get("attempt") != oc.get("attempt")
                    or bc.get("protocol_mode") != oc.get("protocol_mode")):
                first_diff = {
                    "call_index": i,
                    "turn": bc.get("turn") or oc.get("turn"),
                    "attempt": bc.get("attempt"),
                    "protocol_mode": bc.get("protocol_mode") or oc.get("protocol_mode"),
                    "base_raw_excerpt": str(bc.get("raw_output") or "")[:600],
                    "opt_raw_excerpt": str(oc.get("raw_output") or "")[:600],
                    "base_generated_tokens": (bc.get("generation_stats") or {}).get("generated_tokens"),
                    "opt_generated_tokens": (oc.get("generation_stats") or {}).get("generated_tokens"),
                }
                btxt = str(bc.get("raw_output") or "")
                otxt = str(oc.get("raw_output") or "")
                ncmp = min(len(btxt), len(otxt))
                char_off = next((j for j in range(ncmp) if btxt[j] != otxt[j]), None)
                if char_off is None and len(btxt) != len(otxt):
                    char_off = ncmp
                if char_off is not None:
                    first_diff["first_char_offset"] = char_off
                    first_diff["base_around_diff"] = btxt[max(0, char_off - 60):char_off + 120]
                    first_diff["opt_around_diff"] = otxt[max(0, char_off - 60):char_off + 120]
                break
        # synthesis output
        if (b.get("synthesis_output_text") or "") != (o.get("synthesis_output_text") or ""):
            syn_diff = {"where": "synthesis",
                        "base_excerpt": str(b.get("synthesis_output_text") or "")[:600],
                        "opt_excerpt": str(o.get("synthesis_output_text") or "")[:600]}
            if first_diff is None:
                first_diff = syn_diff
        if first_diff is None:
            exact_raw_equal.append(sid)
        else:
            first_diffs.append({"sample_id": sid, **first_diff})
        if diffs:
            changed.append({"sample_id": sid, "diffs": diffs,
                            "first_raw_diff": first_diff})
    return {
        "n_base": len(base_recs), "n_opt": len(opt_recs),
        "n_behavior_changed": len(changed),
        "n_exact_raw_equal": len(exact_raw_equal),
        "exact_raw_equal_samples": exact_raw_equal,
        "changed_samples": changed,
        "first_raw_diffs": first_diffs,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--exp", type=Path, default=EXP)
    args = parser.parse_args()
    exp = args.exp.resolve()
    OUT.mkdir(parents=True, exist_ok=True)
    samples = load_json(exp / "samples_12.json", {}).get("samples", [])
    runs = {}
    for mode in ("fast", "deep"):
        p = exp / "baseline" / mode
        if (p / "records.json").exists():
            runs[f"baseline_{mode}"] = analyze_run(p)
    opt_root = exp / "optimized"
    if opt_root.exists():
        for d in sorted(opt_root.iterdir()):
            if d.is_dir() and (d / "records.json").exists():
                name = d.name
                runs[f"opt_{name}"] = analyze_run(d)
    # comparisons vs baseline per mode
    comparisons = {}
    for name, run in runs.items():
        if not name.startswith("opt_"):
            continue
        mode = run.get("mode")
        base_key = f"baseline_{mode}"
        if base_key not in runs:
            continue
        b = runs[base_key]
        behavior = compare_behavior(exp / "baseline" / mode,
                                    opt_root / name[4:])
        comparisons[name] = {
            "base": base_key,
            "mode": mode,
            "concurrency": run.get("concurrency"),
            "real_experts": run.get("real_experts"),
            "speedup_wall_total": (round(b["wall_elapsed_s"] / run["wall_elapsed_s"], 3)
                                   if run.get("wall_elapsed_s") else None),
            "speedup_steady_wall_excl_load": (
                round(b["steady_wall_s_excl_model_load"] / run["steady_wall_s_excl_model_load"], 3)
                if run.get("steady_wall_s_excl_model_load") and b.get("steady_wall_s_excl_model_load") else None),
            "speedup_adjusted_sessions": (
                round(b["sessions_elapsed_sum_adjusted_s"] / run["sessions_elapsed_sum_adjusted_s"], 3)
                if run.get("sessions_elapsed_sum_adjusted_s") else None),
            "speedup_per_image_mean": (
                round(b["per_image_elapsed_mean_s"] / run["per_image_elapsed_mean_s"], 3)
                if run.get("per_image_elapsed_mean_s") else None),
            "images_per_hour_speedup": (
                round(run["images_per_hour_total_wall"] / b["images_per_hour_total_wall"], 3)
                if run.get("images_per_hour_total_wall") and b.get("images_per_hour_total_wall") else None),
            "gpu_decode_tokens_per_s_speedup": (
                round(run["gpu_decode_tokens_per_s"] / b["gpu_decode_tokens_per_s"], 3)
                if run.get("gpu_decode_tokens_per_s") and b.get("gpu_decode_tokens_per_s") else None),
            "peak_call_vram_gb": run.get("peak_call_vram_gb"),
            "peak_vs_base_gb": (round(run.get("peak_call_vram_gb", 0) - b.get("peak_call_vram_gb", 0), 3)
                                if run.get("peak_call_vram_gb") and b.get("peak_call_vram_gb") else None),
            "behavior": behavior,
        }
    # Expert measurements + online combination
    expert = load_json(exp / "expert_measurements/expert_timings.json", {}) or {}
    expert_summary = {}
    for key in ("probe", "trufor_real", "pim_real",
                "trufor_cache_lookup", "pim_cache_lookup"):
        entries = list((expert.get(key) or {}).values())
        vals = [v["elapsed_s"] for v in entries]
        expert_summary[key] = {
            "n": len(vals), "sum_s": round(sum(vals), 4) if vals else None,
            "mean_s": mean(vals), "median_s": median(vals),
            "min_s": min(vals) if vals else None, "max_s": max(vals) if vals else None}
        if len(vals) > 1:
            warm = vals[1:]
            expert_summary[key]["mean_excl_first_s"] = mean(warm)
            expert_summary[key]["sum_excl_first_s"] = round(sum(warm), 4)
        if vals:
            expert_summary[key]["first_elapsed_s"] = vals[0]
    expert_summary["model_load_s"] = expert.get("model_load_s")
    # Real online combination per sample for baseline and best optimized runs
    online = {}
    real_map = {
        "probe": expert.get("probe") or {},
        "trufor": expert.get("trufor_real") or {},
        "pim": expert.get("pim_real") or {},
    }
    cache_map = {
        "probe": {},
        "trufor": expert.get("trufor_cache_lookup") or {},
        "pim": expert.get("pim_cache_lookup") or {},
    }
    for key, run_info in runs.items():
        rd = None
        if run_info.get("run_dir"):
            cand = Path(run_info["run_dir"])
            cand = cand if cand.is_absolute() else (ROOT / cand)
            if (cand / "records.json").exists():
                rd = cand
        if rd is None and key.startswith("baseline_"):
            rd = exp / ("baseline/" + key.split("_", 1)[1])
        elif rd is None and key.startswith("opt_"):
            rd = exp / "optimized" / key[4:]
        recs = load_json(rd / "records.json", []) or []
        rows = []
        total_real = 0.0
        for r in recs:
            sid = r["sample_id"]
            order = r.get("executed_order") or []
            real_s = 0.0
            lookup_s = 0.0
            for tool in order:
                if tool in real_map and sid in real_map[tool]:
                    real_s += float(real_map[tool][sid]["elapsed_s"])
                if tool in cache_map and sid in cache_map[tool]:
                    lookup_s += float(cache_map[tool][sid]["elapsed_s"])
            total_real += real_s
            rows.append({"sample_id": sid, "order": order,
                         "cached_agent_elapsed_s": r.get("elapsed_s"),
                         "real_expert_sum_s": round(real_s, 3),
                         "cache_lookup_sum_s": round(lookup_s, 4),
                         "combined_online_estimate_s": round(
                             float(r.get("elapsed_s") or 0) + real_s - lookup_s, 3)})
        actual_expert_timing_sum = sum(
            float(t.get("elapsed_s") or 0)
            for r in recs for t in (r.get("expert_timings") or []))
        online[key] = {
            "mode": run_info.get("mode"),
            "concurrency": run_info.get("concurrency"),
            "runtime": run_info.get("runtime"),
            "samples": rows,
            "cached_agent_sum_s": round(sum(float(x["cached_agent_elapsed_s"] or 0) for x in rows), 2),
            "real_expert_sum_s": round(total_real, 2),
            "measured_expert_timing_sum_s": round(actual_expert_timing_sum, 4),
            "combined_online_estimate_sum_s": round(sum(x["combined_online_estimate_s"] for x in rows), 2),
            "real_experts_online_measured": bool(run_info.get("real_experts")),
            "wall_elapsed_s": run_info.get("wall_elapsed_s"),
            "note": ("REAL-EXPERTS ONLINE RUN: experts executed online under fresh cache; session elapsed includes real expert execution."
                     if run_info.get("real_experts") else
                     "Combines measured cached-agent session time with isolated fresh real expert timings for executed experts; expert model loading is included in measured timings (see expert_measurements); concurrency overlap/GPU contention not modeled.")
        }
    # Per-image comparison table across baseline + optimized
    per_image = []
    for s in samples:
        sid = s["sample_id"]
        row = {"sample_id": sid, "dataset": s.get("dataset"),
               "label": s.get("label"), "local_truth": s.get("local_manipulation")}
        for key, run in runs.items():
            v = run["verdicts"].get(sid)
            if not v:
                continue
            row[f"{key}_verdict"] = v.get("verdict")
            row[f"{key}_local"] = v.get("local")
            row[f"{key}_order"] = ",".join(v.get("order") or [])
            row[f"{key}_expert_calls"] = v.get("expert_calls")
            row[f"{key}_turns"] = v.get("model_turns")
            row[f"{key}_synthesis"] = v.get("synthesis_status")
            row[f"{key}_bboxes"] = v.get("suspicious_regions")
        # first raw divergence vs baseline for each optimized run
        for cname, comp in comparisons.items():
            if comp.get("mode") and comp["mode"] == ("fast" if "fast" in cname else "deep"):
                diffs = {d["sample_id"]: d for d in comp["behavior"]["first_raw_diffs"]}
                d = diffs.get(sid)
                row[f"{cname}_first_raw_diff"] = (
                    f"call#{d.get('call_index')} turn={d.get('turn')} "
                    f"{d.get('protocol_mode')}"
                    if d else ("exact" if comp["behavior"]["n_exact_raw_equal"] else None))
        per_image.append(row)
    summary = {
        "schema": "inference_accel_analysis_14156/1",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "n_samples": len(samples),
        "runs": runs,
        "comparisons": comparisons,
        "expert_measurements": expert_summary,
        "online_cached_vs_real": online,
    }
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # compact flat performance summary table for easy review
    run_fields = [
        "run", "runtime", "mode", "concurrency", "real_experts", "n_records",
        "n_failures", "wall_elapsed_s", "wall_per_image_s", "model_load_s",
        "per_image_elapsed_mean_s", "per_image_elapsed_p50_s",
        "per_image_elapsed_p95_s", "images_per_hour_total_wall",
        "images_per_hour_steady_wall", "n_model_calls", "total_input_tokens",
        "total_generated_tokens", "ttft_mean_s", "decode_tokens_per_s_mean_call",
        "gpu_decode_tokens_per_s", "gpu_prefill_tokens_per_s_approx",
        "gpu_generate_s_sum", "gpu_ttft_s_sum", "gpu_decode_window_s",
        "gpu_vision_encoder_s_sum", "processor_s_sum", "message_build_s_sum",
        "expert_timing_s_sum", "controller_evidence_residual_s_estimate",
        "synthesis_elapsed_sum_s", "batch_size_mean", "queue_wait_s_sum",
        "peak_call_vram_gb", "gpu_util_mean", "gpu_mem_used_mb_max",
        "format_retries_total", "truncated_calls_total", "protocol_violations_total",
        "synthesis_completed_n", "speedup_wall_total",
        "speedup_steady_wall_excl_load", "speedup_adjusted_sessions",
        "behavior_changed_n", "exact_raw_equal_n",
    ]
    with (OUT / "runs_summary.csv").open("w", encoding="utf-8-sig",
                                         newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=run_fields)
        w.writeheader()
        for key, r in runs.items():
            comp = comparisons.get(key) or {}
            b = comp.get("behavior") or {}
            gs = r.get("gpu_summary") or {}
            w.writerow({
                "run": key, "runtime": r.get("runtime"), "mode": r.get("mode"),
                "concurrency": r.get("concurrency"),
                "real_experts": r.get("real_experts"),
                "n_records": r.get("n_records"), "n_failures": r.get("n_failures"),
                "wall_elapsed_s": r.get("wall_elapsed_s"),
                "wall_per_image_s": r.get("wall_per_image_s"),
                "model_load_s": r.get("model_load_s"),
                "per_image_elapsed_mean_s": r.get("per_image_elapsed_mean_s"),
                "per_image_elapsed_p50_s": r.get("per_image_elapsed_p50_s"),
                "per_image_elapsed_p95_s": r.get("per_image_elapsed_p95_s"),
                "images_per_hour_total_wall": r.get("images_per_hour_total_wall"),
                "images_per_hour_steady_wall": r.get("images_per_hour_steady_wall"),
                "n_model_calls": r.get("n_model_calls"),
                "total_input_tokens": r.get("total_input_tokens"),
                "total_generated_tokens": r.get("total_generated_tokens"),
                "ttft_mean_s": r.get("ttft_mean_s"),
                "decode_tokens_per_s_mean_call": r.get("decode_tokens_per_s_mean_call"),
                "gpu_decode_tokens_per_s": r.get("gpu_decode_tokens_per_s"),
                "gpu_prefill_tokens_per_s_approx": r.get("gpu_prefill_tokens_per_s_approx"),
                "gpu_generate_s_sum": r.get("gpu_generate_s_sum"),
                "gpu_ttft_s_sum": r.get("gpu_ttft_s_sum"),
                "gpu_decode_window_s": r.get("gpu_decode_window_s"),
                "gpu_vision_encoder_s_sum": r.get("gpu_vision_encoder_s_sum"),
                "processor_s_sum": r.get("processor_s_sum"),
                "message_build_s_sum": r.get("message_build_s_sum"),
                "expert_timing_s_sum": r.get("expert_timing_s_sum"),
                "controller_evidence_residual_s_estimate": r.get("controller_evidence_residual_s_estimate"),
                "synthesis_elapsed_sum_s": r.get("synthesis_elapsed_sum_s"),
                "batch_size_mean": r.get("batch_size_mean"),
                "queue_wait_s_sum": r.get("queue_wait_s_sum"),
                "peak_call_vram_gb": r.get("peak_call_vram_gb"),
                "gpu_util_mean": gs.get("gpu_util_mean"),
                "gpu_mem_used_mb_max": gs.get("mem_used_mb_max"),
                "format_retries_total": r.get("format_retries_total"),
                "truncated_calls_total": r.get("truncated_calls_total"),
                "protocol_violations_total": r.get("protocol_violations_total"),
                "synthesis_completed_n": r.get("synthesis_completed_n"),
                "speedup_wall_total": comp.get("speedup_wall_total"),
                "speedup_steady_wall_excl_load": comp.get("speedup_steady_wall_excl_load"),
                "speedup_adjusted_sessions": comp.get("speedup_adjusted_sessions"),
                "behavior_changed_n": b.get("n_behavior_changed"),
                "exact_raw_equal_n": b.get("n_exact_raw_equal"),
            })
    (OUT / "per_image_comparison.json").write_text(
        json.dumps(per_image, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if per_image:
        fields = []
        for row in per_image:
            for k in row:
                if k not in fields:
                    fields.append(k)
        with (OUT / "per_image_comparison.csv").open("w", encoding="utf-8-sig",
                                                     newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            for row in per_image:
                w.writerow({k: (json.dumps(v, ensure_ascii=False)
                                if isinstance(v, (list, dict)) else v)
                            for k, v in row.items()})
    # concise stdout table
    print(json.dumps({
        "runs": {k: {kk: v.get(kk) for kk in (
            "wall_elapsed_s", "per_image_elapsed_mean_s", "per_image_elapsed_p95_s",
            "images_per_hour_total_wall", "gpu_decode_tokens_per_s",
            "peak_call_vram_gb", "gpu_summary", "n_failures")}
            for k, v in runs.items()},
        "comparisons": {k: {kk: v.get(kk) for kk in (
            "speedup_wall_total", "speedup_adjusted_sessions",
            "images_per_hour_speedup", "gpu_decode_tokens_per_s_speedup",
            "peak_call_vram_gb")} | {"behavior_changed":
            v["behavior"]["n_behavior_changed"],
            "exact_raw_equal": v["behavior"]["n_exact_raw_equal"]}
            for k, v in comparisons.items()},
        "expert_measurements": expert_summary,
        "written": str(OUT),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
