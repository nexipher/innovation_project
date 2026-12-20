#!/usr/bin/env python3
"""§14.160: analyze deep 12-image acceleration groups (A serial reference,
B Transformers c4 reference, C Transformers prefix-cache single stream, and any
new vLLM HTTP groups under the §14.160 experiment directory)."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np
import torch
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from analyze_accel_14157 import (  # noqa: E402
    classify_change, compare_behavior, load_json, load_jsonl, mean, pct,
    score_accuracy,
)
from analyze_accel_14158 import overall_metrics  # noqa: E402

EXP160 = ROOT / "sft_data/inference_acceleration_14160_20261220"
EXP157 = ROOT / "sft_data/inference_acceleration_14157_20261220"
A_DIR = EXP157 / "baseline48/deep"
B_DIR = EXP157 / "optimized/deep_c4"
OUT = EXP160 / "analysis"
MODEL_ID = "Qwen/Qwen3-VL-8B-Instruct"
REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"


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


def _sha16_tensor(t: torch.Tensor) -> str:
    b = t.detach().cpu().contiguous()
    if b.dtype in (torch.bfloat16, torch.float16):
        b = b.view(torch.uint16)
    return hashlib.sha256(np.ascontiguousarray(b.numpy()).tobytes()).hexdigest()[:16]


def _trace(rec):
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


def _trace_evidence(trace):
    out = defaultdict(list)
    for e in (trace or {}).get("evidence_chain") or []:
        tool = str(e.get("call_id") or e.get("source") or "")
        if tool == "probe_dino_expert":
            tool = "probe"
        elif tool == "trufor_expert":
            tool = "trufor"
        elif tool == "pim_expert":
            tool = "pim"
        out[tool].append((e.get("support"), e.get("raw_metric")))
    return dict(out)


def _evidence_compare(a_trace, b_trace):
    ea = _trace_evidence(a_trace)
    eb = _trace_evidence(b_trace)
    common = sorted(set(ea) & set(eb))
    mismatches = []
    compared = 0
    for tool in common:
        sa = sorted(ea[tool], key=lambda z: (str(z[0]), str(z[1])))
        sb = sorted(eb[tool], key=lambda z: (str(z[0]), str(z[1])))
        if len(sa) != len(sb):
            mismatches.append({"tool": tool, "reason": "count_diff",
                               "a_n": len(sa), "b_n": len(sb)})
            continue
        for i, (xa, xb) in enumerate(zip(sa, sb)):
            compared += 1
            ra, rb = xa[1], xb[1]
            diff = None
            if isinstance(ra, (int, float)) and isinstance(rb, (int, float)):
                diff = abs(float(ra) - float(rb))
            if xa[0] != xb[0] or (diff is not None and diff > 1e-6):
                mismatches.append({"tool": tool, "index": i, "a": xa, "b": xb,
                                   "abs_diff": diff})
    return {
        "common_tools": common,
        "only_a": sorted(set(ea) - set(eb)),
        "only_b": sorted(set(eb) - set(ea)),
        "compared_tokens": compared,
        "mismatches": mismatches,
        "consistent_common": len(mismatches) == 0,
    }


def _first_hashes_from_trace(rec, processor, cache):
    """Reconstruct exact first-call input hashes from trace prompt text + original image."""
    sid = rec["sample_id"]
    if sid in cache:
        return cache[sid]
    trace = _trace(rec)
    mcs = (trace or {}).get("metadata", {}).get("model_calls") or []
    if not mcs:
        cache[sid] = None
        return None
    prompt = mcs[0].get("prompt_text") or ""
    img_path = Path(rec["path"])
    if not img_path.is_absolute():
        img_path = ROOT / img_path
    try:
        img = Image.open(img_path).convert("RGB")
        inp = processor(text=[prompt], images=[img], return_tensors="pt")
    except Exception as exc:  # noqa: BLE001
        cache[sid] = {"error": str(exc)}
        return cache[sid]
    out = {
        "prompt_sha16": hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:16],
        "input_tokens": int(inp["input_ids"].shape[1]),
        "image_tokens": int((inp["input_ids"] == 151655).sum()),
        "input_ids_sha16": _sha16_tensor(inp["input_ids"]),
        "pixel_values_sha16": (_sha16_tensor(inp["pixel_values"])
                               if inp.get("pixel_values") is not None else None),
        "image_grid_thw_sha16": (_sha16_tensor(inp["image_grid_thw"])
                                 if inp.get("image_grid_thw") is not None else None),
        "mm_token_type_ids_sha16": (_sha16_tensor(inp["mm_token_type_ids"])
                                    if inp.get("mm_token_type_ids") is not None else None),
    }
    cache[sid] = out
    return out


def _first_call_event(perf_calls, sid):
    for ev in perf_calls:
        if (ev.get("schema") == "perf_call_14156/1"
                and ev.get("session_id") == sid
                and ev.get("kind") == "investigation"
                and int(ev.get("call_index") or 0) == 1
                and int(ev.get("attempt") or 0) == 0):
            return ev
    return None


def _parse_vllm_log_stats(rd: Path):
    """Parse periodic vLLM engine log lines (KV occupancy/queue/cache hit)."""
    log_path = rd / "vllm_server.log"
    if not log_path.exists():
        return None
    kv, run, wait, hit = [], [], [], []
    try:
        for line in log_path.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.search(r"Running:\s*(\d+)\s*reqs,\s*Waiting:\s*(\d+)\s*reqs,\s*"
                          r"GPU KV cache usage:\s*([0-9.]+)%,\s*Prefix cache hit rate:\s*([0-9.]+)%",
                          line)
            if m:
                run.append(int(m.group(1)))
                wait.append(int(m.group(2)))
                kv.append(float(m.group(3)))
                hit.append(float(m.group(4)))
    except Exception:  # noqa: BLE001
        return None
    if not kv:
        return {"n_periodic_lines": 0}
    return {
        "n_periodic_lines": len(kv),
        "kv_cache_usage_pct_max": max(kv),
        "kv_cache_usage_pct_mean": round(sum(kv) / len(kv), 3),
        "running_max": max(run),
        "running_mean_logged": round(sum(run) / len(run), 3),
        "waiting_max": max(wait),
        "prefix_cache_hit_rate_pct_last": hit[-1],
        "prefix_cache_hit_rate_pct_mean": round(sum(hit) / len(hit), 3),
    }


def _metric_delta(before, after, needle):
    if not before or not after:
        return {"available": False}
    mb = before.get("metrics") or {}
    ma = after.get("metrics") or {}
    keys = sorted(set(
        k for k in list(mb) + list(ma)
        if needle in k and not k.endswith("_created") and not k.endswith("_bucket")))
    out = {}
    for k in keys:
        vb = mb.get(k, 0.0)
        va = ma.get(k, 0.0)
        out[k] = {"before": vb, "after": va, "delta": round(va - vb, 4)}
    return out


def analyze_group(rd: Path, name: str, samples, processor=None, a_hash_cache=None):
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
    backend = meta.get("backend") or ("vllm_http" if meta.get("runtime") == "vllm_http"
                                      else meta.get("runtime"))
    runtime = meta.get("runtime")
    is_vllm = backend == "vllm_http" or runtime == "vllm_http"
    model_load_s = (meta.get("runtime_meta") or {}).get("model_load_s")
    if model_load_s is None:
        for r in records:
            ml = (r.get("runtime_meta") or {}).get("model_load_s")
            if ml is not None:
                model_load_s = ml
                break
    wall = float(meta.get("wall_elapsed_s") or 0)
    server_startup_s = float(meta.get("server_startup_s") or 0) if is_vllm else 0.0
    wall_total = wall + server_startup_s if is_vllm else wall
    n = len(samples)
    # session latencies: strip one-time model load from first baseline session
    raw_elapsed = [float(r.get("elapsed_s") or 0) for r in records]
    adjusted = list(raw_elapsed)
    load_adjust = 0.0
    if runtime == "baseline" and not is_vllm and records and model_load_s:
        adjusted[0] = max(0.0, adjusted[0] - float(model_load_s))
        load_adjust = float(model_load_s)
    # tokens / timings
    gen_tokens = sum(int(c.get("generated_tokens") or 0) for c in calls)
    in_tokens = sum(int(c.get("input_tokens") or 0) for c in calls)
    if batches:
        decode_window = sum(max(0.0, float(b.get("generate_s") or 0) -
                               float(b.get("ttft_s") or 0)) for b in batches)
        gen_for_decode = sum(int(x) for b in batches for x in (b.get("generated_tokens") or []))
        gpu_gen_s = sum(float(b.get("generate_s") or 0) for b in batches)
        gpu_ttft_s = sum(float(b.get("ttft_s") or 0) for b in batches if b.get("ttft_s") is not None)
        vision_s = sum(float(b.get("vision_encoder_s") or 0) for b in batches
                       if b.get("vision_encoder_s") is not None)
    else:
        decode_window = sum(float(c.get("decode_s") or 0) for c in calls
                            if c.get("decode_s") is not None)
        gen_for_decode = gen_tokens
        gpu_gen_s = sum(float(c.get("generate_s") or 0) for c in calls)
        gpu_ttft_s = sum(float(c.get("ttft_s") or 0) for c in calls if c.get("ttft_s") is not None)
        vision_s = sum(float(c.get("vision_encoder_s") or 0) for c in calls
                       if c.get("vision_encoder_s") is not None)
    ttfts = [float(c.get("ttft_s")) for c in calls if c.get("ttft_s") is not None]
    dec_rates = [float(c.get("decode_tokens_per_s")) for c in calls
                 if c.get("decode_tokens_per_s") is not None]
    processor_s = sum(float(c.get("processor_s") or 0) for c in calls)
    image_attachments = sum(int(c.get("images_attached") or 0) for c in calls)
    image_tokens_total = sum(int(c.get("image_tokens") or 0) for c in calls)
    vision_calls_vals = [c.get("vision_encoder_calls") for c in calls
                         if c.get("vision_encoder_calls") is not None]
    vision_calls = sum(vision_calls_vals) if vision_calls_vals else None
    # expert timings
    expert_timings = [x for r in records for x in (r.get("expert_timings") or [])]
    expert_by_tool = {}
    for tool in ("probe", "trufor", "pim"):
        xs = [x for x in expert_timings
              if str(x.get("tool") or "") == tool
              or str(x.get("source") or "") == f"{tool}_expert"]
        expert_by_tool[tool] = {
            "n": len(xs),
            "elapsed_sum_s": rnd(sum(float(x.get("elapsed_s") or 0) for x in xs), 4),
            "wait_sum_s": rnd(sum(float(x.get("wait_s") or 0) for x in xs), 4),
            "cached_n": sum(bool(x.get("cached")) for x in xs),
        }
    # prefix cache from calls (Transformers C)
    pc_calls = [c for c in calls if c.get("prefix_cache_enabled")]
    prefix_stats = None
    if pc_calls:
        reused = sum(int(c.get("prefix_cache_reused_tokens") or 0) for c in pc_calls)
        recomputed = sum(int(c.get("prefix_cache_recomputed_tokens") or 0) for c in pc_calls)
        tot = reused + recomputed
        prefix_stats = {
            "backend": "transformers_prefix_cache",
            "n_calls": len(pc_calls),
            "reused_tokens": reused,
            "recomputed_tokens": recomputed,
            "prompt_tokens_total": tot,
            "hit_ratio": round(reused / max(1, tot), 4),
            "hit_ratio_non_first": round(
                sum(int(c.get("prefix_cache_reused_tokens") or 0)
                    for c in pc_calls
                    if not (c.get("kind") == "investigation"
                            and int(c.get("call_index") or 0) == 1
                            and int(c.get("attempt") or 0) == 0))
                / max(1, sum(int(c.get("input_tokens") or 0)
                             for c in pc_calls
                             if not (c.get("kind") == "investigation"
                                     and int(c.get("call_index") or 0) == 1
                                     and int(c.get("attempt") or 0) == 0))), 4),
            "new_image_blocks_encoded": sum(int(c.get("prefix_cache_new_image_blocks") or 0)
                                            for c in pc_calls),
            "cache_seq_len_max": max((int(c.get("prefix_cache_cache_seq_after") or 0)
                                      for c in pc_calls), default=0),
            "kv_est_gb_max": max((float(c.get("prefix_cache_kv_est_gb") or 0)
                                  for c in pc_calls), default=None),
            "cropped_tokens": sum(int(c.get("prefix_cache_cropped_tokens") or 0) for c in pc_calls),
            "per_call": [{
                "session_id": c.get("session_id"), "kind": c.get("kind"),
                "call_index": c.get("call_index"), "attempt": c.get("attempt"),
                "input_tokens": c.get("input_tokens"),
                "reused_tokens": c.get("prefix_cache_reused_tokens"),
                "recomputed_tokens": c.get("prefix_cache_recomputed_tokens"),
                "hit_ratio": c.get("prefix_cache_hit_ratio"),
                "cache_seq_after": c.get("prefix_cache_cache_seq_after"),
                "new_image_blocks": c.get("prefix_cache_new_image_blocks"),
                "kv_est_gb": c.get("prefix_cache_kv_est_gb"),
                "ttft_s": c.get("ttft_s"),
            } for c in pc_calls],
        }
    # vLLM server metrics / prefix cache
    server_metrics = None
    if is_vllm:
        before = meta.get("server_metrics_before") or {}
        after = meta.get("server_metrics_after") or {}
        pq = _metric_delta(before, after, "prefix_cache")
        vllm_prompt_matches = [c.get("prompt_tokens_match_local") for c in calls]
        cached_tok = [c.get("vllm_cached_prompt_tokens") for c in calls
                      if c.get("vllm_cached_prompt_tokens") is not None]
        pq_delta = {k: v.get("delta") for k, v in pq.items()}
        queries_tok = pq_delta.get("vllm:prefix_cache_queries_total")
        hits_tok = pq_delta.get("vllm:prefix_cache_hits_total")
        prefix_cache_summary = {
            "queries_tokens": queries_tok,
            "hit_tokens": hits_tok,
            "recomputed_tokens_approx": (queries_tok - hits_tok
                                         if queries_tok is not None and hits_tok is not None
                                         else None),
            "hit_ratio_server": (round(hits_tok / queries_tok, 4)
                                 if queries_tok and hits_tok is not None else None),
        }
        mmq = _metric_delta(before, after, "mm_cache").get("vllm:mm_cache_queries_total", {}).get("delta")
        mmh = _metric_delta(before, after, "mm_cache").get("vllm:mm_cache_hits_total", {}).get("delta")
        preempt = _metric_delta(before, after, "num_preemptions").get("vllm:num_preemptions_total", {}).get("delta")
        all_delta = _metric_delta(before, after, "")
        dmap = {k: v.get("delta") for k, v in all_delta.items()}
        def _d(name):
            return dmap.get(name)
        prompt_tok_srv = _d("vllm:prompt_tokens_total")
        gen_tok_srv = _d("vllm:generation_tokens_total")
        prefill_sum = _d("vllm:request_prefill_time_seconds_sum")
        decode_sum = _d("vllm:request_decode_time_seconds_sum")
        queue_sum = _d("vllm:request_queue_time_seconds_sum")
        succ_n = _d("vllm:request_success_total")
        ttft_sum_srv = _d("vllm:time_to_first_token_seconds_sum")
        e2e_sum = _d("vllm:e2e_request_latency_seconds_sum")
        server_agg = {
            "prompt_tokens_total": prompt_tok_srv,
            "generation_tokens_total": gen_tok_srv,
            "request_success_total": succ_n,
            "request_prefill_time_sum_s": prefill_sum,
            "request_decode_time_sum_s": decode_sum,
            "request_queue_time_sum_s": queue_sum,
            "time_to_first_token_sum_s": ttft_sum_srv,
            "e2e_request_latency_sum_s": e2e_sum,
            "prefill_tokens_per_s_from_prefill_sum": (
                rnd(prompt_tok_srv / prefill_sum, 2)
                if prompt_tok_srv and prefill_sum else None),
            "decode_tokens_per_s_from_decode_sum": (
                rnd(gen_tok_srv / decode_sum, 2)
                if gen_tok_srv and decode_sum else None),
            "queue_time_mean_s": (rnd(queue_sum / succ_n, 4)
                                  if queue_sum is not None and succ_n else None),
            "ttft_mean_s_server": (rnd(ttft_sum_srv / succ_n, 4)
                                   if ttft_sum_srv is not None and succ_n else None),
            "e2e_latency_mean_s_server": (rnd(e2e_sum / succ_n, 4)
                                          if e2e_sum is not None and succ_n else None),
            "prompt_tokens_per_wall_s": (rnd(prompt_tok_srv / wall, 2)
                                         if prompt_tok_srv and wall > 0 else None),
            "generation_tokens_per_wall_s": (rnd(gen_tok_srv / wall, 2)
                                             if gen_tok_srv and wall > 0 else None),
        }
        server_metrics = {
            "prefix_cache_metrics": pq,
            "prefix_cache_summary": prefix_cache_summary,
            "mm_cache_queries_delta": mmq,
            "mm_cache_hits_delta": mmh,
            "num_preemptions_delta": preempt,
            "server_aggregate": server_agg,
            "prompt_tokens_match_local_true": sum(x is True for x in vllm_prompt_matches),
            "prompt_tokens_match_local_false": sum(x is False for x in vllm_prompt_matches),
            "prompt_tokens_match_local_unknown": sum(x is None for x in vllm_prompt_matches),
            "vllm_cached_prompt_tokens_reported_n": len(cached_tok),
            "vllm_cached_prompt_tokens_sum": sum(int(x) for x in cached_tok) if cached_tok else None,
            "vllm_usage_cached_tokens_present": bool(cached_tok),
            "finish_reason_counts": dict(Counter(str(c.get("vllm_finish_reason")) for c in calls)),
            "server_metrics_wall": meta.get("server_metrics_wall"),
        }
        if not prefix_stats and meta.get("enable_prefix_caching"):
            reused_all = sum(int(c.get("vllm_cached_prompt_tokens") or 0) for c in calls)
            prompt_all = sum(int(c.get("input_tokens") or 0) for c in calls)
            first_reused = sum(
                int(c.get("vllm_cached_prompt_tokens") or 0) for c in calls
                if c.get("kind") == "investigation"
                and int(c.get("call_index") or 0) == 1
                and int(c.get("attempt") or 0) == 0)
            prefix_stats = {
                "backend": "vllm_usage_prompt_tokens_details",
                "reused_tokens": reused_all,
                "recomputed_tokens": prompt_all - reused_all,
                "prompt_tokens_total": prompt_all,
                "hit_ratio": round(reused_all / max(1, prompt_all), 4),
                "first_call_reused_tokens_total": first_reused,
                "nonfirst_reused_tokens": (
                    reused_all - first_reused),
                "nonfirst_prompt_tokens_total": (
                    prompt_all - sum(
                        int(c.get("input_tokens") or 0) for c in calls
                        if c.get("kind") == "investigation"
                        and int(c.get("call_index") or 0) == 1
                        and int(c.get("attempt") or 0) == 0)),
                "hit_ratio_non_first": None,
            }
            if prefix_stats["nonfirst_prompt_tokens_total"]:
                prefix_stats["hit_ratio_non_first"] = round(
                    prefix_stats["nonfirst_reused_tokens"]
                    / prefix_stats["nonfirst_prompt_tokens_total"], 4)
            # Note: per vLLM request usage, cached_tokens is omitted when 0,
            # so missing values are counted as zero for the aggregate ratio.

    # batch/queue info
    batch_size_counts = Counter()
    queue_wait = 0.0
    sel_rej = Counter()
    for b in batches:
        batch_size_counts[str(int(b.get("batch_size") or 1))] += 1
        queue_wait += sum(float(x or 0) for x in (b.get("queue_wait_s") or []))
    for c in calls:
        if not batches:
            queue_wait += float(c.get("queue_wait_s") or 0)
    for s in selections:
        for d in s.get("deferred") or []:
            sel_rej[str(d.get("reason") or "unknown")] += 1
    # gpu combine
    util = [float(g.get("gpu_util_pct") or 0) for g in gpu_samples if g.get("gpu_util_pct") is not None]
    mem = [float(g.get("mem_used_mb") or 0) for g in gpu_samples if g.get("mem_used_mb") is not None]
    peak_call = max((float(c.get("call_peak_vram_gb") or 0) for c in calls), default=0.0)
    invest_calls = [c for c in calls if c.get("kind") == "investigation"]
    synth_calls = [c for c in calls if c.get("kind") == "synthesis"]
    synth_ttfts = [float(c.get("ttft_s")) for c in synth_calls if c.get("ttft_s") is not None]
    synth_dec_rates = [float(c.get("decode_tokens_per_s")) for c in synth_calls
                       if c.get("decode_tokens_per_s") is not None]
    kind_stats = {
        "investigation_calls_n": len(invest_calls),
        "investigation_input_tokens_total": sum(int(c.get("input_tokens") or 0) for c in invest_calls),
        "investigation_generated_tokens_total": sum(int(c.get("generated_tokens") or 0) for c in invest_calls),
        "investigation_elapsed_total_s_sum": rnd(sum(float(c.get("elapsed_total_s") or 0) for c in invest_calls), 3),
        "investigation_decode_s_sum": rnd(sum(float(c.get("decode_s") or 0) for c in invest_calls), 3),
        "investigation_ttft_s_sum": rnd(sum(float(c.get("ttft_s") or 0) for c in invest_calls), 3),
        "synthesis_calls_n": len(synth_calls),
        "synthesis_input_tokens_total": sum(int(c.get("input_tokens") or 0) for c in synth_calls),
        "synthesis_generated_tokens_total": sum(int(c.get("generated_tokens") or 0) for c in synth_calls),
        "synthesis_elapsed_total_s_sum": rnd(sum(float(c.get("elapsed_total_s") or 0) for c in synth_calls), 3),
        "synthesis_elapsed_mean_s": rnd(mean([float(c.get("elapsed_total_s") or 0) for c in synth_calls]), 3) if synth_calls else None,
        "synthesis_decode_s_sum": rnd(sum(float(c.get("decode_s") or 0) for c in synth_calls), 3),
        "synthesis_ttft_s_sum": rnd(sum(float(c.get("ttft_s") or 0) for c in synth_calls), 3),
        "synthesis_ttft_mean_s": rnd(mean(synth_ttfts), 4) if synth_ttfts else None,
        "synthesis_decode_tokens_per_s_mean_call": rnd(mean(synth_dec_rates), 3) if synth_dec_rates else None,
        "synthesis_processor_s_sum": rnd(sum(float(c.get("processor_s") or 0) for c in synth_calls), 4),
    }
    perf = {
        "n_records": len(records), "n_expected": n, "n_failures": len(failures),
        "wall_service_s": rnd(wall, 3),
        "server_startup_s": rnd(server_startup_s, 3) if is_vllm else 0.0,
        "wall_total_s": rnd(wall_total, 3),
        "model_load_s": model_load_s,
        "steady_wall_excl_load_s": rnd(max(0.0, wall - float(model_load_s or 0)), 3),
        "images_per_hour_total_wall": rnd(n / (wall_total / 3600.0), 3) if wall_total > 0 else None,
        "images_per_hour_service_wall": rnd(n / (wall / 3600.0), 3) if wall > 0 else None,
        "amortized_wall_s_per_image": rnd(wall_total / n, 3) if n else None,
        "session_elapsed_mean_s": rnd(mean(adjusted), 4),
        "session_elapsed_p50_s": rnd(pct(adjusted, .5), 3),
        "session_elapsed_p95_s": rnd(pct(adjusted, .95), 3),
        "session_elapsed_max_s": rnd(max(adjusted), 3) if adjusted else None,
        "session_elapsed_raw_mean_s": rnd(mean(raw_elapsed), 4),
        "session_latency_note": "baseline first session minus one-time model_load_s; optimized sessions include queue wait",
        "total_input_tokens": in_tokens,
        "total_output_tokens": gen_tokens,
        "mean_input_tokens_per_call": rnd(mean([c.get("input_tokens") for c in calls]), 3),
        "mean_output_tokens_per_call": rnd(mean([c.get("generated_tokens") for c in calls]), 3),
        "max_input_tokens_per_call": max((int(c.get("input_tokens") or 0) for c in calls), default=None),
        "max_output_tokens_per_call": max((int(c.get("generated_tokens") or 0) for c in calls), default=None),
        "gpu_generate_s_sum": rnd(gpu_gen_s, 3),
        "gpu_ttft_s_sum": rnd(gpu_ttft_s, 3),
        "gpu_decode_window_s": rnd(decode_window, 3),
        "gpu_decode_tokens_per_s": rnd(gen_for_decode / decode_window, 3) if decode_window > 0 else None,
        "gpu_prefill_tokens_per_s_approx": rnd(in_tokens / gpu_ttft_s, 1) if gpu_ttft_s > 0 else None,
        "ttft_mean_s": rnd(mean(ttfts), 4),
        "ttft_p50_s": rnd(pct(ttfts, .5), 4),
        "ttft_p95_s": rnd(pct(ttfts, .95), 4),
        "decode_tokens_per_s_mean_call": rnd(mean(dec_rates), 3),
        **kind_stats,
        "vision_encoder_s_sum": rnd(vision_s, 4),
        "vision_encoder_calls_sum": vision_calls,
        "processor_s_sum": rnd(processor_s, 4),
        "image_attachments_total": image_attachments,
        "image_tokens_total": image_tokens_total,
        "queue_wait_s_sum": rnd(queue_wait, 4),
        "n_batch_events": len(batches),
        "batch_size_counts": {k: v for k, v in sorted(batch_size_counts.items(),
                                                       key=lambda kv: int(kv[0]))},
        "selection_rejections": dict(sel_rej),
        "memory_reduced_batches": sum(int((p.get("backend_stats") or {}).get("memory_reduced_batches") or 0)
                                      for p in [{"backend_stats": backend_stats}]) if backend_stats else None,
        "expert_timing_s_sum": rnd(sum(float(x.get("elapsed_s") or 0) for x in expert_timings), 4),
        "expert_wait_s_sum": rnd(sum(float(x.get("wait_s") or 0) for x in expert_timings), 4),
        "expert_by_tool": expert_by_tool,
        "gpu_util_mean": rnd(statistics.mean(util), 2) if util else None,
        "gpu_mem_used_mb_max": rnd(max(mem), 1) if mem else None,
        "peak_call_vram_gb": rnd(peak_call, 3) if peak_call else None,
        "gpu_summary": gpu_summary,
        "prefix_cache": prefix_stats,
        "vllm_server_metrics": server_metrics,
        "vllm_server_log_stats": _parse_vllm_log_stats(rd) if is_vllm else None,
        "batch_details": [{
            "batch_id": b.get("batch_id"), "batch_size": b.get("batch_size"),
            "input_tokens": b.get("input_tokens"), "padding_ratio": b.get("padding_ratio"),
            "peak_vram_gb": b.get("peak_vram_gb"), "estimate_error_gb": b.get("estimate_error_gb"),
            "selection_reason": b.get("selection_reason"),
        } for b in batches],
    }
    # accuracy/localization
    acc = score_accuracy(records, samples)
    om = overall_metrics(records, samples)
    acc["overall_accuracy_with_abstain_denominator"] = om["accuracy_with_abstain_denominator"]
    acc["overall_precision"] = om["precision"]
    acc["overall_recall"] = om["recall"]
    acc["overall_f1"] = om["f1"]
    acc["overall_balanced_accuracy"] = om["balanced_accuracy"]
    acc["overall_real_false_positive"] = om["real_false_positive"]
    acc["overall_fake_missed_to_real"] = om["fake_missed_to_real"]
    acc["overall_fake_abstain"] = om["fake_abstain"]
    acc["overall_abstain"] = om["abstain"]
    acc["overall_abstain_rate"] = om["abstain_rate"]
    # calls / turns / failures / synthesis
    tool_counts = Counter()
    first_counts = Counter()
    order_counter = Counter()
    call_counts = []
    turns = []
    retries = trunc = proto = attempts = 0
    halting = Counter()
    budget_n = 0
    synth_completed = 0
    frozen_ok = evidence_ok = synth_status_count = 0
    synth_truncated = 0
    verdict_validation_failed = 0
    evidence_check_counts = Counter()
    synthesis_check_counts = Counter()
    for r in records:
        order = r.get("executed_order") or []
        order_counter[tuple(order)] += 1
        for t in order:
            tool_counts[t] += 1
        if order:
            first_counts[order[0]] += 1
        elif r.get("first_tool"):
            first_counts[r["first_tool"]] += 1
        call_counts.append(len(order))
        turns.append(int(r.get("model_turns") or 0))
        retries += int(r.get("format_retries") or 0)
        trunc += int(r.get("truncated_calls") or 0)
        proto += int(r.get("protocol_violations") or 0)
        attempts += int(r.get("model_call_attempts") or 0)
        hr = str(r.get("halting_reason") or "")
        halting[hr] += 1
        if "budget" in hr.lower():
            budget_n += 1
        if r.get("synthesis_status") == "completed":
            synth_completed += 1
        if r.get("synthesis_truncated"):
            synth_truncated += 1
        if r.get("verdict_validation_failed"):
            verdict_validation_failed += 1
        evidence_check_counts[str(r.get("evidence_check_status"))] += 1
        tr = _trace(r)
        fv = (tr or {}).get("final_verdict") or {}
        sp = fv.get("independent_synthesis") or {}
        if sp.get("status"):
            synth_status_count += 1
        if sp.get("frozen_fields_preserved") is True:
            frozen_ok += 1
        if sp.get("evidence_chain_preserved") is True:
            evidence_ok += 1
        sc = fv.get("synthesis_check")
        if isinstance(sc, dict):
            synthesis_check_counts[str(sc.get("status") or sc.get("ok") or "present")] += 1
        elif sc is not None:
            synthesis_check_counts[str(sc)] += 1
    calls_info = {
        "tool_calls": {t: tool_counts.get(t, 0) for t in ("probe", "trufor", "pim")},
        "tool_calls_other": {k: v for k, v in tool_counts.items()
                             if k not in ("probe", "trufor", "pim")},
        "total_expert_calls": sum(tool_counts.values()),
        "mean_expert_calls_per_sample": rnd(mean(call_counts), 4),
        "first_tool_counts": {t: first_counts.get(t, 0) for t in ("probe", "trufor", "pim")},
        "first_tool_counts_all": dict(first_counts),
        "single_expert_call_n": sum(k == 1 for k in call_counts),
        "single_expert_call_rate": rnd(sum(k == 1 for k in call_counts) / max(1, len(records)), 4),
        "call_count_distribution": {str(k): v for k, v in sorted(Counter(call_counts).items())},
        "order_patterns": {" -> ".join(k) if k else "(none)": v
                           for k, v in order_counter.most_common()},
        "model_turns_total": sum(turns),
        "model_turns_mean": rnd(mean(turns), 4),
        "model_turns_p50": rnd(pct(turns, .5), 3),
        "model_turns_p95": rnd(pct(turns, .95), 3),
        "model_call_attempts_total": attempts,
        "format_retries_total": retries,
        "format_retry_samples_n": sum(int(r.get("format_retries") or 0) > 0 for r in records),
        "truncated_calls_total": trunc,
        "truncated_samples_n": sum(int(r.get("truncated_calls") or 0) > 0 for r in records),
        "protocol_violations_total": proto,
        "budget_exhausted_n": budget_n,
        "halting_reason_counts": dict(halting),
        "inference_failures_n": len(failures),
        "failure_details": failures,
        "synthesis_completed_n": synth_completed,
        "synthesis_completion_rate": rnd(synth_completed / max(1, len(records)), 4),
        "synthesis_truncated_n": synth_truncated,
        "synthesis_status_counts": dict(Counter(str(r.get("synthesis_status")) for r in records)),
        "synthesis_frozen_fields_preserved_n": frozen_ok,
        "synthesis_evidence_chain_preserved_n": evidence_ok,
        "synthesis_check_counts": dict(synthesis_check_counts),
        "verdict_validation_failed_n": verdict_validation_failed,
        "evidence_check_status_counts": dict(evidence_check_counts),
    }
    return {
        "name": name, "run_dir": str(rd.relative_to(ROOT)) if rd.is_relative_to(ROOT) else str(rd),
        "runtime": runtime, "backend": backend, "mode": meta.get("mode"),
        "server_config": ({k: meta.get(k) for k in (
            "vllm_version", "enable_prefix_caching", "max_model_len",
            "gpu_memory_utilization", "max_num_seqs", "max_num_batched_tokens",
            "limit_images", "mm_processor_cache_gb", "kv_cache_dtype",
            "enforce_eager", "server_url", "server_startup_s", "server_cmd",
            "server_log_info", "resolved_model_path")}
            if is_vllm else None),
        "concurrency": meta.get("concurrency"),
        "real_experts": bool(meta.get("real_experts")),
        "prefix_cache_enabled_flag": bool(meta.get("prefix_cache")) if not is_vllm else bool(meta.get("enable_prefix_caching")),
        "server_startup_s": rnd(server_startup_s, 3) if is_vllm else None,
        "model_load_s": model_load_s,
        "performance": perf, "accuracy": acc,
        "accuracy_column": {
            k: acc[k] for k in (
                "overall_correct", "overall_correct_rate", "overall_abstain",
                "local_correct", "local_correct_rate", "local_abstain",
                "both_correct", "edited_n", "local_detection_tp",
                "local_detection_fn", "local_abstain_edited", "unedited_n",
                "local_false_positive_fp", "local_tn", "local_abstain_unedited",
                "iou_bbox_mean_zero_imputed", "iou_mask_mean_zero_imputed",
                "iou_bbox_hit_rate",
                "overall_accuracy_with_abstain_denominator", "overall_precision",
                "overall_recall", "overall_f1", "overall_balanced_accuracy",
                "overall_real_false_positive", "overall_fake_missed_to_real",
                "overall_fake_abstain",
            ) if k in acc
        },
        "calls": calls_info,
        "records": records, "perf_calls": calls, "traces_loaded": True,
    }


def build_input_consistency(groups, samples):
    """Compare first investigation call prompt/token/visual hashes across groups vs A."""
    from transformers import Qwen3VLProcessor
    processor = Qwen3VLProcessor.from_pretrained(
        MODEL_ID, revision=REVISION, local_files_only=True)
    a_cache = {}
    a_recs = {r["sample_id"]: r for r in groups["A_transformers_serial"]["records"]}
    a_hashes = {}
    for s in samples:
        sid = s["sample_id"]
        rec = a_recs.get(sid)
        if rec:
            a_hashes[sid] = _first_hashes_from_trace(rec, processor, a_cache)
    out = {}
    for gname, g in groups.items():
        if gname.startswith("A_"):
            continue
        recs = {r["sample_id"]: r for r in g["records"]}
        perf = g["perf_calls"]
        counts = Counter()
        mismatches = []
        evidence_stats = {"samples_with_common_tools": 0, "consistent": 0,
                          "mismatches": [], "only_a": [], "only_b": [],
                          "tool_set_differences": []}
        a_traces = {r["sample_id"]: _trace(r) for r in groups["A_transformers_serial"]["records"]}
        b_traces = {r["sample_id"]: _trace(r) for r in g["records"]}
        for s in samples:
            sid = s["sample_id"]
            ar = a_recs.get(sid)
            br = recs.get(sid)
            if not ar or not br:
                continue
            ah = a_hashes.get(sid) or {}
            at = _trace(ar)
            bt = _trace(br)
            amc = ((at or {}).get("metadata") or {}).get("model_calls") or []
            bmc = ((bt or {}).get("metadata") or {}).get("model_calls") or []
            if amc and bmc:
                if amc[0].get("prompt_sha256") == bmc[0].get("prompt_sha256"):
                    counts["first_prompt_sha_equal"] += 1
                else:
                    mismatches.append({"sample_id": sid, "field": "prompt_sha256",
                                       "a": amc[0].get("prompt_sha256"),
                                       "b": bmc[0].get("prompt_sha256")})
                ai = amc[0].get("input_stats") or {}
                bi = bmc[0].get("input_stats") or {}
                for key in ("input_tokens", "image_tokens", "pil_images_attached"):
                    if ai.get(key) == bi.get(key):
                        counts[f"first_{key}_equal"] += 1
                    else:
                        mismatches.append({"sample_id": sid, "field": key,
                                           "a": ai.get(key), "b": bi.get(key)})
            ev = _first_call_event(perf, sid)
            if ev:
                ih = ev.get("input_hashes") or {}
                for key in ("input_ids_sha16", "pixel_values_sha16",
                            "image_grid_thw_sha16", "mm_token_type_ids_sha16"):
                    if ih.get(key) and ah.get(key):
                        if ih[key] == ah[key]:
                            counts[f"first_{key}_equal"] += 1
                        else:
                            mismatches.append({"sample_id": sid, "field": key,
                                               "a": ah.get(key), "b": ih.get(key)})
                if ev.get("prompt_tokens_match_local") is False:
                    mismatches.append({"sample_id": sid, "field": "vllm_prompt_tokens",
                                       "local": ev.get("input_tokens"),
                                       "server": ev.get("vllm_prompt_tokens")})
            # evidence consistency
            ec = _evidence_compare(at, bt)
            if ec["only_a"] or ec["only_b"]:
                evidence_stats["tool_set_differences"].append({
                    "sample_id": sid, "only_a": ec["only_a"],
                    "only_b": ec["only_b"]})
            if ec["common_tools"]:
                evidence_stats["samples_with_common_tools"] += 1
                if ec["consistent_common"]:
                    evidence_stats["consistent"] += 1
                else:
                    evidence_stats["mismatches"].append({"sample_id": sid, **ec})
            else:
                evidence_stats["only_a"].append({"sample_id": sid, "only_a": ec["only_a"]})
                evidence_stats["only_b"].append({"sample_id": sid, "only_b": ec["only_b"]})
        # vllm per-call local-vs-server prompt token match
        pcs = [c for c in perf if c.get("schema") == "perf_call_14156/1"]
        vllm_matches = [c.get("prompt_tokens_match_local") for c in pcs]
        out[gname] = {
            "first_call_checks": dict(counts),
            "mismatches": mismatches,
            "evidence_consistency": evidence_stats,
            "vllm_prompt_tokens_match_local_true": sum(x is True for x in vllm_matches),
            "vllm_prompt_tokens_match_local_false": sum(x is False for x in vllm_matches),
            "vllm_prompt_tokens_match_local_unknown": sum(x is None for x in vllm_matches),
        }
    return out, a_hashes


def build_vllm_variability(groups):
    """Measure run-to-run / concurrency-path variation across final D groups.

    All vLLM groups use greedy decoding; any differences across concurrent
    configurations for the same input reveal backend numeric/scheduling path
    sensitivity rather than prompt/evidence differences.
    """
    d_names = [n for n in groups if n.startswith("D_")]
    if len(d_names) < 2:
        return None
    rec_maps = {n: {r["sample_id"]: r for r in (groups[n].get("records") or [])}
                for n in d_names}
    all_sids = sorted(set().union(*[set(m) for m in rec_maps.values()]))
    fields = {
        "verdict": lambda r: r.get("verdict"),
        "local": lambda r: r.get("local_manipulation"),
        "order": lambda r: tuple(r.get("executed_order") or []),
        "turns": lambda r: r.get("model_turns"),
        "calls": lambda r: r.get("expert_calls"),
        "bboxes": lambda r: json.dumps(r.get("suspicious_regions") or [],
                                       sort_keys=True, ensure_ascii=False),
        "truncated": lambda r: r.get("truncated_calls"),
    }
    field_variation = Counter()
    details = []
    for sid in all_sids:
        vals = {f: {} for f in fields}
        for n in d_names:
            r = rec_maps[n].get(sid)
            if not r:
                continue
            for f, fn in fields.items():
                vals[f][n] = fn(r)
        varied = {}
        for f, fm in vals.items():
            distinct = []
            for v in fm.values():
                if v not in distinct:
                    distinct.append(v)
            if len(distinct) > 1:
                field_variation[f] += 1
                if f == "bboxes":
                    varied[f] = {n: (json.loads(v) if isinstance(v, str) else v)
                                 for n, v in fm.items()}
                elif f == "order":
                    varied[f] = {n: list(v) for n, v in fm.items()}
                else:
                    varied[f] = fm
        if varied:
            details.append({"sample_id": sid, "varied_fields": varied})
    return {
        "n_vllm_groups": len(d_names),
        "groups": d_names,
        "fields_checked": list(fields),
        "samples_with_any_variation": len(details),
        "sample_counts_varied": dict(field_variation),
        "details": details,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--exp", type=Path, default=EXP160)
    args = parser.parse_args()
    exp = args.exp.resolve()
    out_dir = exp / "analysis"
    out_dir.mkdir(parents=True, exist_ok=True)
    samples = load_json(exp / "samples_12.json", {}).get("samples", [])
    if not samples:
        samples = load_json(EXP157 / "samples_12.json", {}).get("samples", [])
    group_dirs = [
        ("A_transformers_serial", A_DIR),
        ("B_transformers_c4", B_DIR),
    ]
    for d in sorted(exp.iterdir()):
        if not d.is_dir() or d.name in ("analysis", "logs", "traces"):
            continue
        if (d / "run_meta.json").exists() and (d / "records.json").exists():
            group_dirs.append((d.name, d))
    groups = {}
    for name, rd in group_dirs:
        if not rd.exists():
            continue
        print(f"analyze {name} <- {rd}", flush=True)
        g = analyze_group(rd, name, samples)
        # behavior vs A is computed after A loaded
        groups[name] = g
    a_recs = groups["A_transformers_serial"]["records"]
    a_traces = {r["sample_id"]: _trace(r) for r in a_recs}
    for name, g in groups.items():
        if name == "A_transformers_serial":
            continue
        g["behavior_vs_A"] = compare_behavior(a_recs, g["records"], samples)
        # bbox IoU comparison etc already in accuracy; add first call hash/evidence later
    input_checks, a_hashes = build_input_consistency(groups, samples)
    vllm_variability = build_vllm_variability(groups)
    for name, g in groups.items():
        if name != "A_transformers_serial":
            g["input_consistency_vs_A"] = input_checks.get(name)
        g.pop("records", None)
        g.pop("perf_calls", None)
    # strip bulky record fields for summary? keep behavior per-sample etc
    summary = {
        "schema": "inference_accel_analysis_14160/1",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "samples_n": len(samples),
        "sample_manifest": str((exp / "samples_12.json").relative_to(ROOT)),
        "groups": groups,
        "group_order": [n for n, _ in group_dirs if n in groups],
        "vllm_greedy_variability": vllm_variability,
        "prefix_analysis_file": str((out_dir / "prefix_analysis_14160.json").relative_to(ROOT))
        if (out_dir / "prefix_analysis_14160.json").exists() else None,
    }
    (out_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # reload records for per-image table (not retained in summary)
    group_records = {}
    for name, rd in group_dirs:
        if name in groups:
            group_records[name] = {r["sample_id"]: r for r in (load_json(rd / "records.json", []) or [])}
    # build per-image rows
    rows2 = []
    for s in samples:
        sid = s["sample_id"]
        row = {"sample_id": sid, "dataset": s.get("dataset"), "class": s.get("class"),
               "truth_label": s.get("label"),
               "truth_local": s.get("local_manipulation")}
        base = group_records.get("A_transformers_serial", {}).get(sid) or {}
        bv, bl = base.get("verdict"), base.get("local_manipulation")
        for gname in groups:
            r = group_records.get(gname, {}).get(sid) or {}
            v = r.get("verdict")
            row[f"{gname}_verdict"] = v
            row[f"{gname}_local"] = r.get("local_manipulation")
            row[f"{gname}_order"] = ",".join(r.get("executed_order") or [])
            row[f"{gname}_calls"] = r.get("expert_calls")
            row[f"{gname}_turns"] = r.get("model_turns")
            row[f"{gname}_retries"] = r.get("format_retries")
            row[f"{gname}_truncated"] = r.get("truncated_calls")
            row[f"{gname}_synthesis"] = r.get("synthesis_status")
            row[f"{gname}_elapsed_s"] = r.get("elapsed_s")
            row[f"{gname}_input_tokens"] = r.get("input_tokens")
            row[f"{gname}_generated_tokens"] = r.get("generated_tokens")
            row[f"{gname}_bboxes"] = r.get("suspicious_regions")
            if gname != "A_transformers_serial":
                row[f"{gname}_overall_changed"] = v != bv
                row[f"{gname}_overall_change_class"] = (
                    classify_change(v, bv, row["truth_label"]) if v != bv else None)
                row[f"{gname}_local_changed"] = r.get("local_manipulation") != bl
                tr_r = _trace(r) or {}
                tr_b = _trace(base) or {}
                mc_r = (tr_r.get("metadata") or {}).get("model_calls") or [{}]
                mc_b = (tr_b.get("metadata") or {}).get("model_calls") or [{}]
                row[f"{gname}_first_call_prompt_equal"] = (
                    mc_r[0].get("prompt_sha256") == mc_b[0].get("prompt_sha256"))
        rows2.append(row)
    (out_dir / "per_image.json").write_text(
        json.dumps(rows2, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    fields = []
    for r in rows2:
        for k in r:
            if k not in fields:
                fields.append(k)
    with (out_dir / "per_image.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows2:
            w.writerow({k: (json.dumps(v, ensure_ascii=False)
                            if isinstance(v, (list, dict)) else v) for k, v in r.items()})
    print(f"wrote {out_dir / 'summary.json'}, per_image.json/csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
