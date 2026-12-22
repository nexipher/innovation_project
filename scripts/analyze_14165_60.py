#!/usr/bin/env python3
"""§14.165 analysis: 60-image A(Transformers serial) / C1,C2(vLLM0.35 BI off)
/ D1(vLLM0.35 BI on) plus D2(12-image reversed D order).

Outputs under analysis/: summary.json, report.md, core_table1_attack.json/csv/md,
core_table2_stability.*, core_table3_performance.*, per_image.csv/json,
pair_differences.json, changed_cases.md/json, ad1_check.json, performance_details.json,
accuracy_details.json, historical_reference.json.
"""
from __future__ import annotations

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
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from transformers import Qwen3VLProcessor  # noqa: E402

from analyze_accel_14157 import classify_change, score_accuracy  # noqa: E402
from analyze_accel_14158 import (  # noqa: E402
    call_path_metrics, category_of, normalize_tool, overall_metrics,
)
from analyze_accel_14161 import (  # noqa: E402
    _classify_local_change, _coord_boxes, _first_divergence,
    _group_pair_changes, _local_info, _trace_evidence,
    call_behavior_metrics, local_metrics, spatial_metrics,
)
from analyze_validation_14163 import (  # noqa: E402
    _evidence_summary, _format_summary,
)
from eval200_14142_common import mask_data, regions_iou  # noqa: E402

EXP = ROOT / "sft_data/inference_acceleration_14165_20261221"
OUT = EXP / "analysis"
OLD_14161 = ROOT / "sft_data/inference_acceleration_14161_20261220"
OLD_14162 = ROOT / "sft_data/inference_acceleration_14162_20261221"
MODEL_ID = "Qwen/Qwen3-VL-8B-Instruct"
REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"

GROUPS = {
    "A": {"dir": "A_serial", "kind": "baseline", "bi": None,
          "batches": [("batch1", "samples_batch1.json"),
                      ("batch2", "samples_batch2.json")],
          "samples_file": "samples_60.json"},
    "C1": {"dir": "C1", "kind": "vllm", "bi": False,
           "batches": [("batch1", "samples_batch1.json"),
                       ("batch2", "samples_batch2.json")],
           "samples_file": "samples_60.json"},
    "C2": {"dir": "C2", "kind": "vllm", "bi": False,
           "batches": [("batch1", "samples_batch1.json"),
                       ("batch2", "samples_batch2.json")],
           "samples_file": "samples_60.json"},
    "D1": {"dir": "D1", "kind": "vllm", "bi": True,
           "batches": [("batch1", "samples_batch1.json"),
                       ("batch2", "samples_batch2.json")],
           "samples_file": "samples_60.json"},
    "D2": {"dir": "D2", "kind": "vllm", "bi": True,
           "batches": [("batch1", "d2_manifest.json")],
           "samples_file": "d2_manifest.json"},
}
DATASETS = ["GenImage", "MNW", "AutoSplice", "Columbia", "EditBench"]
CATEGORIES = [
    ("real_unedited", "真实未编辑"),
    ("whole_image_generated", "纯AI生成/整图生成"),
    ("real_base_edited", "真实底图编辑"),
    ("generated_base_edited", "AI生成底图编辑"),
]
SPECIAL_14164 = [
    "autosplice__41587__edited", "autosplice__67476__edited",
    "autosplice__51724__edited",
    "genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95",
    "genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95",
]


def load_json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def load_jsonl(path):
    p = Path(path)
    out = []
    if not p.exists():
        return out
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


def rnd(v, nd=4):
    if v is None:
        return None
    if isinstance(v, bool):
        return v
    if isinstance(v, int):
        return v
    return round(float(v), nd)


def mean(xs):
    vals = [float(x) for x in xs if x is not None]
    return round(sum(vals) / len(vals), 4) if vals else None


def pct(vals, q):
    xs = sorted(float(x) for x in vals if x is not None)
    if not xs:
        return None
    if len(xs) == 1:
        return xs[0]
    pos = q * (len(xs) - 1)
    lo, hi = int(math.floor(pos)), int(math.ceil(pos))
    if lo == hi:
        return xs[lo]
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


def _trace(rec):
    p = Path(rec.get("trace_path") or "")
    if not p.is_absolute():
        p = ROOT / p
    if not p.exists():
        return {}
    return load_json(p, {}) or {}


def load_group(name: str):
    conf = GROUPS[name]
    gdir = EXP / conf["dir"]
    meta = load_json(gdir / "group_meta.json", {}) or {}
    samples_manifest = load_json(EXP / conf["samples_file"], {}) or {}
    manifest_samples = samples_manifest.get("samples") or []
    batch_records = {}
    ordered_records = []
    failures = []
    metas = []
    events = []
    batch_dirs = []
    for batch_name, mf in conf["batches"]:
        bo = gdir / batch_name
        batch_dirs.append((batch_name, bo))
        recs = load_json(bo / "records.json", []) or []
        expected = [s["sample_id"] for s in load_json(EXP / mf, {})["samples"]]
        byid = {r["sample_id"]: r for r in recs}
        ordered = [byid[x] for x in expected if x in byid]
        batch_records[batch_name] = ordered
        ordered_records.extend(ordered)
        failures.extend(load_json(bo / "failures.json", []) or [])
        metas.append(load_json(bo / "run_meta.json", {}) or {})
        events.extend(load_jsonl(bo / "perf_calls.jsonl"))
    byid = {r["sample_id"]: r for r in ordered_records}
    # final ordering follows group's manifest file
    samples = manifest_samples
    records = [byid[s["sample_id"]] for s in samples if s["sample_id"] in byid]
    traces = {r["sample_id"]: _trace(r) for r in records}
    return {
        "group": name, "conf": conf, "dir": gdir, "meta": meta,
        "samples": samples, "samples_by_id": {s["sample_id"]: s for s in samples},
        "records": records, "records_by_id": byid, "traces": traces,
        "failures": failures, "metas": metas, "events": events,
        "batch_dirs": batch_dirs, "batch_records": batch_records,
    }


def _server_delta(start_obj, end_obj):
    if not isinstance(start_obj, dict) or not isinstance(end_obj, dict):
        return {}
    m0 = start_obj.get("metrics") or {}
    m1 = end_obj.get("metrics") or {}
    keys = set(m0) | set(m1)
    out = {}
    for k in sorted(keys):
        if k.endswith("_created") or k.endswith("_bucket"):
            continue
        try:
            out[k] = float(m1.get(k, 0.0)) - float(m0.get(k, 0.0))
        except Exception:  # noqa: BLE001
            pass
    return out


def _scheduler_summary(events):
    calls = [e for e in events if e.get("schema") == "perf_call_14156/1"]
    submits = [e for e in events if e.get("schema") == "perf_vllm_submit_14162/1"]
    sess_events = [e for e in events if e.get("schema") == "perf_session_14156/1"]
    intervals = []
    for c in calls:
        try:
            ts = float(c.get("t_submit") if c.get("t_submit") is not None else c.get("start_t"))
            te = float(c.get("end_t"))
        except Exception:  # noqa: BLE001
            continue
        if te < ts:
            continue
        intervals.append((ts, te, c.get("session_id"),
                          (c.get("session_id"), c.get("kind"),
                           int(c.get("call_index") or 0), int(c.get("attempt") or 0))))
    points = []
    for ts, te, sid, key in intervals:
        points.append((ts, 1, sid, key))
        points.append((te, -1, sid, key))
    points.sort(key=lambda x: (x[0], x[1]))
    active_req = 0
    active_sessions = Counter()
    max_req = max_sess = 0
    area_req = area_sess = span = 0.0
    last_t = None
    for t, delta, sid, key in points:
        if last_t is not None and t > last_t:
            dt = t - last_t
            if active_req > 0 or sum(active_sessions.values()) > 0:
                area_req += active_req * dt
                area_sess += len(active_sessions) * dt
                span += dt
        if delta == 1:
            active_req += 1
            active_sessions[sid] += 1
        else:
            active_req -= 1
            active_sessions[sid] -= 1
            if active_sessions[sid] <= 0:
                del active_sessions[sid]
        max_req = max(max_req, active_req)
        max_sess = max(max_sess, len(active_sessions))
        last_t = t
    overlap_n = 0
    for ts, te, sid, key in intervals:
        if any(ts <= ts2 < te or ts <= te2 < te or ts2 <= ts < te2
               for ts2, te2, sid2, key2 in intervals
               if key2 != key):
            overlap_n += 1
    first_submits = sorted([float(x.get("t_submit") or 0) for x in submits],
                           key=float)
    return {
        "available": bool(intervals),
        "submissions_n": len(submits),
        "calls_n": len(calls),
        "intervals_n": len(intervals),
        "max_concurrent_requests": max_req,
        "max_concurrent_sessions": max_sess,
        "time_weighted_mean_requests": rnd(area_req / span) if span > 0 else None,
        "time_weighted_mean_sessions": rnd(area_sess / span) if span > 0 else None,
        "active_span_s": rnd(span, 3),
        "requests_with_overlap_n": overlap_n,
        "max_concurrent_sessions_observed": max_sess,
        "first_submit_spread_s": rnd(first_submits[-1] - first_submits[0], 3)
        if len(first_submits) > 1 else None,
        "session_events_n": len([e for e in sess_events
                                 if e.get("event") == "session_start"]),
    }


def _kv_cache_samples(batch_dirs):
    vals_kv, vals_run, vals_wait = [], [], []
    for _bn, bo in batch_dirs:
        for rec in load_jsonl(bo / "server_metrics_samples.jsonl"):
            for k in ("vllm:kv_cache_usage_perc", "kv_cache_usage_perc"):
                if rec.get(k) is not None:
                    vals_kv.append(float(rec[k]))
            for k in ("vllm:num_requests_running", "num_requests_running"):
                if rec.get(k) is not None:
                    vals_run.append(float(rec[k]))
            for k in ("vllm:num_requests_waiting", "num_requests_waiting"):
                if rec.get(k) is not None:
                    vals_wait.append(float(rec[k]))
    return {
        "samples_n": max(len(vals_kv), len(vals_run), len(vals_wait)),
        "kv_cache_usage_perc_mean": rnd(mean(vals_kv)) if vals_kv else None,
        "kv_cache_usage_perc_max": rnd(max(vals_kv)) if vals_kv else None,
        "num_requests_running_mean": rnd(mean(vals_run)) if vals_run else None,
        "num_requests_running_max": max(vals_run) if vals_run else None,
        "num_requests_waiting_mean": rnd(mean(vals_wait)) if vals_wait else None,
        "num_requests_waiting_max": max(vals_wait) if vals_wait else None,
    }


def _performance(data, group_key):
    meta = data["meta"]
    records = data["records"]
    events = data["events"]
    metas = data["metas"]
    conf = data["conf"]
    kind = conf["kind"]
    samples = data["samples"]
    n = len(samples)
    calls = [e for e in events if e.get("schema") == "perf_call_14156/1"]
    inv = [c for c in calls if c.get("kind") == "investigation"]
    syn = [c for c in calls if c.get("kind") == "synthesis"]
    raw_elapsed = [float(r.get("elapsed_s") or 0) for r in records]
    adjusted = list(raw_elapsed)
    if kind == "baseline":
        # subtract per-batch one-time model load from first session of each batch
        batch_ml = []
        for bname, _bo in data["batch_dirs"]:
            recs = data["batch_records"].get(bname) or []
            ml = None
            for r in recs:
                v = (r.get("runtime_meta") or {}).get("model_load_s")
                if v is not None:
                    ml = float(v)
                    break
            if ml is None:
                for m in metas:
                    if m.get("samples") and recs and m["samples"][0] == recs[0]["sample_id"]:
                        ml = float((m.get("runtime_meta") or {}).get("model_load_s") or 0.0)
                        break
            batch_ml.append({"batch": bname, "model_load_s": ml})
            if recs and ml:
                sid = recs[0]["sample_id"]
                for i, r in enumerate(records):
                    if r.get("sample_id") == sid:
                        adjusted[i] = max(0.0, adjusted[i] - ml)
                        break
        cold_start = None
        total_wall = meta.get("total_wall_s")
        batch_wall = meta.get("batch_wall_s")
        model_load_s = batch_ml
    else:
        cold_start = meta.get("cold_start_s")
        total_wall = meta.get("total_wall_s")
        batch_wall = meta.get("batch_wall_s")
        model_load_s = None
    if total_wall is None:
        ws = [float(m.get("wall_elapsed_s") or 0) for m in metas]
        total_wall = sum(ws) + float(cold_start or 0)
    if batch_wall is None:
        batch_wall = sum(float(m.get("wall_elapsed_s") or 0) for m in metas)
    input_tokens_total = sum(int(c.get("input_tokens") or 0) for c in calls)
    output_tokens_total = sum(int(c.get("generated_tokens") or 0) for c in calls)
    ttfts = [float(c.get("ttft_s")) for c in calls if c.get("ttft_s") is not None]
    dec_rates = [float(c.get("decode_tokens_per_s"))
                 for c in calls if c.get("decode_tokens_per_s") is not None]
    decode_s_sum = sum(float(c.get("decode_s") or 0) for c in calls)
    ttft_sum = sum(ttfts)
    synth_elapsed_rec = [float(r.get("synthesis_elapsed_s"))
                         for r in records if r.get("synthesis_elapsed_s") is not None]
    inv_elapsed_rec = [float(r.get("investigation_elapsed_s"))
                       for r in records if r.get("investigation_elapsed_s") is not None]
    # server aggregate for vllm
    server_delta = {}
    prefix = None
    if kind == "vllm":
        server_delta = _server_delta(meta.get("server_metrics_group_start"),
                                     meta.get("server_metrics_group_end"))
        q = server_delta.get("vllm:prefix_cache_queries_total")
        h = server_delta.get("vllm:prefix_cache_hits_total")
        prefix = {
            "enabled": bool(meta.get("enable_prefix_caching")),
            "queries_tokens": q, "hit_tokens": h,
            "server_hit_ratio": rnd(h / q) if q else None,
            "mm_cache_queries_delta": server_delta.get("vllm:mm_cache_queries_total"),
            "mm_cache_hits_delta": server_delta.get("vllm:mm_cache_hits_total"),
            "preemptions_delta": server_delta.get("vllm:num_preemptions_total"),
        }
    # client cache stats
    prompt_all = sum(int(c.get("input_tokens") or 0) for c in calls)
    cached_all = sum(int(c.get("vllm_cached_prompt_tokens") or 0) for c in calls)
    first_calls = [c for c in calls if c.get("kind") == "investigation"
                   and int(c.get("call_index") or 0) == 1
                   and int(c.get("attempt") or 0) == 0]
    nonfirst = [c for c in calls if c not in first_calls]
    def _cagg(xs):
        p = sum(int(c.get("input_tokens") or 0) for c in xs)
        r = sum(int(c.get("vllm_cached_prompt_tokens") or 0) for c in xs)
        return {"calls_n": len(xs), "prompt_tokens": p, "cached_tokens": r,
                "hit_ratio": rnd(r / p, 6) if p else None}
    client_prefix = {
        "all": _cagg(calls), "first_call": _cagg(first_calls),
        "non_first_call": _cagg(nonfirst),
        "hit_ratio_all": rnd(cached_all / prompt_all) if prompt_all else None,
    }
    # server aggregate fields
    def sd(k):
        return server_delta.get(k)
    pt = sd("vllm:prompt_tokens_total")
    gt = sd("vllm:generation_tokens_total")
    pf = sd("vllm:request_prefill_time_seconds_sum")
    dc = sd("vllm:request_decode_time_seconds_sum")
    qs = sd("vllm:request_queue_time_seconds_sum")
    sn = sd("vllm:request_success_total")
    tt = sd("vllm:time_to_first_token_seconds_sum")
    ee = sd("vllm:e2e_request_latency_seconds_sum")
    server_agg = {
        "prompt_tokens_total": pt, "generation_tokens_total": gt,
        "request_success_total": sn,
        "request_prefill_time_sum_s": rnd(pf, 4),
        "request_decode_time_sum_s": rnd(dc, 4),
        "request_queue_time_sum_s": rnd(qs, 4),
        "time_to_first_token_sum_s": rnd(tt, 4),
        "e2e_request_latency_sum_s": rnd(ee, 4),
        "prefill_tokens_per_s": rnd(pt / pf, 2) if pt and pf else None,
        "decode_tokens_per_s": rnd(gt / dc, 2) if gt and dc else None,
        "queue_time_mean_s": rnd(qs / sn, 4) if qs is not None and sn else None,
        "ttft_mean_s_server": rnd(tt / sn, 4) if tt is not None and sn else None,
        "e2e_latency_mean_s_server": rnd(ee / sn, 4) if ee is not None and sn else None,
        "prompt_tokens_per_wall_s": rnd(pt / total_wall, 2) if pt and total_wall else None,
        "generation_tokens_per_wall_s": rnd(gt / total_wall, 2) if gt and total_wall else None,
    } if kind == "vllm" else None
    gpu = meta.get("gpu_summary_full_group") or {}
    sched = _scheduler_summary(events) if kind == "vllm" else {
        "available": False, "reason": "Transformers serial baseline (concurrency=1)",
    }
    kv = _kv_cache_samples(data["batch_dirs"]) if kind == "vllm" else None
    # prefix cache ratio from server
    if prefix is not None:
        prefix["client"] = client_prefix
    out = {
        "group": group_key, "kind": kind, "bi_enabled": conf["bi"],
        "runtime": "baseline" if kind == "baseline" else "vllm_http",
        "concurrency": 1 if kind == "baseline" else 4,
        "n_images": n, "n_records": len(records),
        "n_failures": len(data["failures"]),
        "cold_start_s": rnd(cold_start, 3) if cold_start is not None else None,
        "model_load_s_per_batch": model_load_s,
        "model_load_s_sum": rnd(sum(x["model_load_s"] or 0 for x in model_load_s), 3)
        if model_load_s else None,
        "total_wall_s": rnd(total_wall, 3),
        "batch_wall_s": rnd(batch_wall, 3),
        "inter_batch_gap_s": meta.get("inter_batch_gap_s"),
        "batch_entries": [
            {k: b.get(k) for k in (
                "batch", "samples_n", "records_n", "failures_n", "returncode",
                "subprocess_wall_s", "batch_wall_s", "run_wall_s", "ok",
                "started_at", "finished_at")}
            for b in (meta.get("batches") or [])
        ],
        "images_per_hour_total_wall": rnd(3600 * n / total_wall, 3) if total_wall else None,
        "images_per_hour_batch_wall": rnd(3600 * n / batch_wall, 3) if batch_wall else None,
        "amortized_total_wall_s_per_image": rnd(total_wall / n, 3) if total_wall and n else None,
        "amortized_batch_wall_s_per_image": rnd(batch_wall / n, 3) if batch_wall and n else None,
        "session_latency_raw_mean_s": mean(raw_elapsed),
        "session_latency_raw_p50_s": rnd(pct(raw_elapsed, .5), 3),
        "session_latency_raw_p95_s": rnd(pct(raw_elapsed, .95), 3),
        "session_latency_raw_max_s": rnd(max(raw_elapsed), 3) if raw_elapsed else None,
        "session_latency_adjusted_mean_s": mean(adjusted),
        "session_latency_adjusted_p50_s": rnd(pct(adjusted, .5), 3),
        "session_latency_adjusted_p95_s": rnd(pct(adjusted, .95), 3),
        "session_latency_adjusted_max_s": rnd(max(adjusted), 3) if adjusted else None,
        "session_latency_note": (
            "A adjusted subtracts per-batch one-time model_load_s from first session of "
            "each batch; raw values also stored. C/D raw session elapsed includes vLLM "
            "queue/batching and local processor; no subtraction."),
        "total_input_tokens": input_tokens_total,
        "total_output_tokens": output_tokens_total,
        "calls_total": len(calls),
        "investigation_calls_n": len(inv),
        "investigation_input_tokens_total": sum(int(c.get("input_tokens") or 0) for c in inv),
        "investigation_generated_tokens_total": sum(int(c.get("generated_tokens") or 0) for c in inv),
        "synthesis_calls_n": len(syn),
        "synthesis_input_tokens_total": sum(int(c.get("input_tokens") or 0) for c in syn),
        "synthesis_generated_tokens_total": sum(int(c.get("generated_tokens") or 0) for c in syn),
        "synthesis_elapsed_total_s_sum": rnd(sum(synth_elapsed_rec), 3) if synth_elapsed_rec else None,
        "synthesis_elapsed_mean_s": mean(synth_elapsed_rec),
        "investigation_elapsed_total_s_sum": rnd(sum(inv_elapsed_rec), 3) if inv_elapsed_rec else None,
        "mean_input_tokens_per_call": mean([c.get("input_tokens") for c in calls]),
        "mean_output_tokens_per_call": mean([c.get("generated_tokens") for c in calls]),
        "max_input_tokens_per_call": max((int(c.get("input_tokens") or 0) for c in calls), default=None),
        "max_output_tokens_per_call": max((int(c.get("generated_tokens") or 0) for c in calls), default=None),
        "ttft_mean_s": mean(ttfts),
        "ttft_p50_s": rnd(pct(ttfts, .5), 4),
        "ttft_p95_s": rnd(pct(ttfts, .95), 4),
        "decode_tokens_per_s_mean_call": mean(dec_rates),
        "decode_tokens_per_s_median_call": rnd(pct(dec_rates, .5), 3),
        "aggregate_decode_tokens_per_s": rnd(output_tokens_total / decode_s_sum, 3)
        if decode_s_sum else None,
        "aggregate_prefill_tokens_per_s_approx": rnd(input_tokens_total / ttft_sum, 2)
        if ttft_sum else None,
        "gpu_util_mean": gpu.get("gpu_util_mean"),
        "gpu_util_p95": gpu.get("gpu_util_p95"),
        "gpu_util_max": gpu.get("gpu_util_max"),
        "gpu_mem_used_mb_mean": gpu.get("mem_used_mb_mean"),
        "gpu_mem_used_mb_max": gpu.get("mem_used_mb_max"),
        "gpu_summary_full_group": gpu,
        "prefix_cache": prefix,
        "client_prefix_cache": client_prefix,
        "server_metrics_delta": server_delta,
        "server_aggregate": server_agg,
        "scheduler": sched,
        "kv_cache_usage": kv,
        "server_metrics_batch_samples": {
            bn: _kv_cache_samples([(bn, bo)]) for bn, bo in data["batch_dirs"]
        } if kind == "vllm" else None,
        "server_config": {
            k: meta.get(k) for k in (
                "cold_start_s", "enable_prefix_caching", "attention_backend_requested",
                "gpu_memory_utilization", "max_model_len", "max_num_seqs",
                "max_num_batched_tokens", "limit_images", "mm_processor_cache_gb",
                "max_new_tokens_investigation", "max_new_tokens_synthesis",
                "seed", "vllm_version", "server_cmd", "server_log_info",
                "engine_core_env", "order_changed")
        },
    }
    return out


def _avg2(a, b):
    if isinstance(a, (int, float)) and not isinstance(a, bool) and isinstance(b, (int, float)) and not isinstance(b, bool):
        return rnd((float(a) + float(b)) / 2.0, 4)
    return None


def _metric(data, name):
    return data["metrics"][name] if data and data.get("metrics") else None


def build_group_metrics(name: str, data: dict):
    samples = data["samples"]
    records = data["records"]
    traces = data["traces"]
    failures = data["failures"]
    acc = score_accuracy(records, samples)
    om = overall_metrics(records, samples)
    per_local = _local_info(records, samples, traces)
    lm = local_metrics(per_local, [s["sample_id"] for s in samples])
    spatial = spatial_metrics(records, samples, per_local)
    subsets = {}
    for ds in DATASETS:
        sub = [s for s in samples if s.get("dataset") == ds]
        if not sub:
            continue
        sids = [s["sample_id"] for s in sub]
        so = overall_metrics(records, sub)
        sl = local_metrics(per_local, sids)
        subsets[ds] = {
            "n": len(sub),
            "overall_correct": so.get("correct"),
            "overall_accuracy": so.get("accuracy_with_abstain_denominator"),
            "overall_balanced_accuracy": so.get("balanced_accuracy"),
            "overall_precision": so.get("precision"),
            "overall_recall": so.get("recall"),
            "overall_f1": so.get("f1"),
            "overall_abstain": so.get("abstain"),
            "local_correct": sl.get("local_correct"),
            "local_accuracy": sl.get("local_accuracy"),
            "local_precision": sl.get("local_precision"),
            "local_recall": sl.get("local_recall"),
            "local_f1": sl.get("local_f1"),
            "both_correct": sl.get("both_correct"),
            "both_correct_rate": sl.get("both_correct_rate"),
            "local_tp": sl.get("local_tp"), "local_fn": sl.get("local_fn"),
            "local_fp": sl.get("local_fp"), "local_tn": sl.get("local_tn"),
            "local_edited_abstain_rate": sl.get("local_edited_abstain_rate"),
            "local_unedited_abstain_rate": sl.get("local_unedited_abstain_rate"),
            "local_measure_coverage": sl.get("local_measure_coverage"),
            "local_accuracy_among_measured": sl.get("local_accuracy_among_measured"),
        }
    for cat, _label in CATEGORIES:
        sub = [s for s in samples if category_of(s) == cat]
        if not sub:
            continue
        sids = [s["sample_id"] for s in sub]
        so = overall_metrics(records, sub)
        sl = local_metrics(per_local, sids)
        subsets[cat] = {
            "n": len(sub),
            "overall_correct": so.get("correct"),
            "overall_accuracy": so.get("accuracy_with_abstain_denominator"),
            "overall_balanced_accuracy": so.get("balanced_accuracy"),
            "overall_precision": so.get("precision"),
            "overall_recall": so.get("recall"),
            "overall_f1": so.get("f1"),
            "overall_abstain": so.get("abstain"),
            "local_correct": sl.get("local_correct"),
            "local_accuracy": sl.get("local_accuracy"),
            "local_precision": sl.get("local_precision"),
            "local_recall": sl.get("local_recall"),
            "local_f1": sl.get("local_f1"),
            "both_correct": sl.get("both_correct"),
            "both_correct_rate": sl.get("both_correct_rate"),
            "local_tp": sl.get("local_tp"), "local_fn": sl.get("local_fn"),
            "local_fp": sl.get("local_fp"), "local_tn": sl.get("local_tn"),
            "local_edited_abstain_rate": sl.get("local_edited_abstain_rate"),
            "local_unedited_abstain_rate": sl.get("local_unedited_abstain_rate"),
            "local_measure_coverage": sl.get("local_measure_coverage"),
            "local_accuracy_among_measured": sl.get("local_accuracy_among_measured"),
        }
    cb = call_behavior_metrics(records, samples, traces, failures)
    n = len(samples)
    # fix distinct_expert rates for D2 (helper divides by 60)
    for k in (1, 2, 3):
        cb[f"distinct_expert_{k}_rate"] = rnd(cb.get(f"distinct_expert_{k}_n", 0) / n, 4) if n else None
    call_dist = cb.get("call_count_exact_distribution") or {}
    for k in (1, 2, 3):
        cb[f"exact_call_count_{k}_n"] = int(call_dist.get(str(k), 0))
        cb[f"exact_call_count_{k}_rate"] = rnd(int(call_dist.get(str(k), 0)) / n, 4) if n else None
    # format/evidence/repetition/audit detail
    diag_client = Counter()
    diag_controller = Counter()
    repair_types = Counter()
    repairs_n = 0
    repair_content_changed = 0
    inv_budget = Counter()
    syn_budget = Counter()
    ev_status = Counter()
    ev_rows = 0
    ev_kind = Counter()
    ev_sources = Counter()
    ev_details = []
    ad1_like = []
    all_misattributed = []
    for r in records:
        sid = r["sample_id"]
        tr = traces.get(sid) or {}
        fs = _format_summary(r, tr)
        diag_client.update(fs.get("format_diagnoses_client") or {})
        diag_controller.update(fs.get("format_diagnoses_controller") or {})
        repairs_n += int(fs.get("controller_repairs_n") or 0) + int(fs.get("client_repairs_n") or 0)
        for rep in fs.get("client_repairs") or []:
            if rep.get("content_preserved") is False:
                repair_content_changed += 1
            repair_types[str(rep.get("repair_type"))] += 1
        inv_budget.update(fs.get("investigation_max_new_tokens") or {})
        if fs.get("synthesis_max_new_tokens") is not None:
            syn_budget[int(fs["synthesis_max_new_tokens"])] += 1
        es = _evidence_summary(r, tr)
        ev_status[str(es["status"])] += 1
        ev_rows += len(es["runtime_findings_rows"])
        for row in es["runtime_findings_rows"]:
            ev_kind[str(row.get("kind"))] += 1
            ev_sources[str(row.get("source"))] += 1
        if es["status"] != "pass":
            ev_details.append({"sample_id": sid, "status": es["status"],
                               "rows": es["runtime_findings_rows"]})
        # also collect findings from raw trace for AD-1 exact signature
        fv = tr.get("final_verdict") or {}
        ev_obj = fv.get("evidence_check") or {}
        for stage, arr in (("initial", ev_obj.get("findings") or []),
                           ("after_correction", ev_obj.get("after_correction") or [])):
            for f in arr:
                if str(f.get("kind")) == "misattributed_value":
                    item = {
                        "group": name, "sample_id": sid, "stage": stage,
                        "kind": f.get("kind"), "source": f.get("source"),
                        "field": f.get("field"), "value": f.get("value"),
                        "sentence": str(f.get("sentence") or "")[:240],
                        "why": str(f.get("why") or "")[:240],
                        "status": es.get("status"),
                    }
                    all_misattributed.append(item)
                    sent = item["sentence"]
                    if ("且图级异常分数" in sent) or ("高于 0.75" in sent):
                        ad1_like.append(item)
    behavior = dict(cb)
    behavior.update({
        "distinct_expert_1_rate": cb.get("distinct_expert_1_rate"),
        "distinct_expert_2_rate": cb.get("distinct_expert_2_rate"),
        "distinct_expert_3_rate": cb.get("distinct_expert_3_rate"),
        "format_diagnoses_client": dict(diag_client),
        "format_diagnoses_controller": dict(diag_controller),
        "repetition_degenerate_calls": int(diag_client.get("repetition_degenerate", 0)),
        "repairs_n": repairs_n,
        "repair_types": dict(repair_types),
        "repair_content_changed_n": repair_content_changed,
        "investigation_max_new_tokens_counts": {str(k): v for k, v in inv_budget.items()},
        "synthesis_max_new_tokens_counts": {str(k): v for k, v in syn_budget.items()},
        "evidence_check_status_counts": dict(ev_status),
        "evidence_nonpass_sessions": sum(v for k, v in ev_status.items() if k != "pass"),
        "evidence_findings_rows": ev_rows,
        "evidence_finding_kind_counts": dict(ev_kind),
        "evidence_finding_source_counts": dict(ev_sources),
        "evidence_nonpass_details": ev_details,
        "ad1_like_misattributed_findings": ad1_like,
        "all_misattributed_value_findings_n": len(all_misattributed),
        "all_misattributed_value_findings": all_misattributed,
        "synthesis_completed_rate": rnd(cb.get("synthesis_completed_n", 0) / n, 4) if n else None,
        "budget_exhausted_n": sum(1 for r in records
                                  if r.get("halting_reason") == "budget_exhausted"),
        "halting_reason_counts": dict(Counter(str(r.get("halting_reason")) for r in records)),
    })
    # local evidence adoption audit over ground-truth Tampered samples
    adoption_rows = []
    for s in samples:
        if s.get("local_manipulation") != "Tampered":
            continue
        sid = s["sample_id"]
        r = data["records_by_id"].get(sid)
        if not r:
            continue
        ad = _local_adoption(r, s, traces.get(sid) or {})
        if ad:
            adoption_rows.append({"sample_id": sid, **ad})
    adoption_summary = {
        "truth_tampered_n": len(adoption_rows),
        "local_expert_measured_n": sum(1 for x in adoption_rows if x["local_expert_measured"]),
        "local_adopted_tampered_n": sum(1 for x in adoption_rows if x["local_adopted"]),
        "measured_but_not_adopted_n": sum(1 for x in adoption_rows if x["measured_but_not_adopted"]),
        "sufficient_but_not_adopted_n": sum(1 for x in adoption_rows if x["sufficient_but_not_adopted"]),
        "strong_candidate_present_n": sum(1 for x in adoption_rows if x["strong_candidate_n"] > 0),
        "two_local_experts_same_region_n": sum(
            1 for x in adoption_rows if x["two_local_experts_same_region_support"]),
        "measured_not_adopted_samples": [
            {"sample_id": x["sample_id"], "model_local": x["model_local"],
             "measured_local_tools": x["measured_local_tools"],
             "strong_candidate_n": x["strong_candidate_n"],
             "two_local_experts_same_region_support": x["two_local_experts_same_region_support"]}
            for x in adoption_rows if x["measured_but_not_adopted"]],
        "sufficient_not_adopted_samples": [
            {"sample_id": x["sample_id"], "model_local": x["model_local"],
             "strong_candidate_n": x["strong_candidate_n"],
             "two_local_experts_same_region_support": x["two_local_experts_same_region_support"]}
            for x in adoption_rows if x["sufficient_but_not_adopted"]],
    }
    behavior["local_adoption_audit"] = adoption_summary
    perf = _performance(data, name)
    accuracy = dict(acc)
    accuracy.update({
        "overall": om,
        "local": lm,
        "spatial": spatial,
        "subsets": subsets,
        "per_local": per_local,
    })
    return {
        "group": name, "kind": data["conf"]["kind"],
        "bi_enabled": data["conf"]["bi"],
        "concurrency": 1 if data["conf"]["kind"] == "baseline" else 4,
        "n_records": len(records), "n_samples": len(samples),
        "failed_records_n": len(failures),
        "accuracy": accuracy,
        "behavior": behavior,
        "performance": perf,
        "group_meta": data["meta"],
        "batch_dirs": [(bn, str(bo.relative_to(ROOT))) for bn, bo in data["batch_dirs"]],
    }


def _tokenizer():
    return Qwen3VLProcessor.from_pretrained(
        MODEL_ID, revision=REVISION, local_files_only=True).tokenizer


def trace_sig(rec, trace, tokenizer):
    md = (trace or {}).get("metadata") or {}
    fv = (trace or {}).get("final_verdict") or {}
    calls = md.get("model_calls") or []
    syn = fv.get("independent_synthesis") or {}
    raws = [str(c.get("raw_output") or "") for c in calls]
    syn_raw = str(syn.get("raw_output") or "")
    token_lists = []
    for t in raws:
        try:
            token_lists.append(tuple(tokenizer(t, add_special_tokens=False).input_ids))
        except Exception:  # noqa: BLE001
            token_lists.append(tuple(t.encode("utf-8")))
    return {
        "verdict": rec.get("verdict"),
        "local": rec.get("local_manipulation"),
        "joint": (rec.get("verdict"), rec.get("local_manipulation")),
        "first_tool": normalize_tool(rec.get("first_tool") or ""),
        "order": tuple(normalize_tool(x) for x in (rec.get("executed_order") or [])),
        "model_turns": rec.get("model_turns"),
        "bboxes": tuple(tuple(b) for b in _coord_boxes(rec)),
        "raw_texts": tuple(raws),
        "raw_text_hash": hashlib.sha256(
            json.dumps(raws, ensure_ascii=False).encode("utf-8")).hexdigest()[:16],
        "token_lists": tuple(token_lists),
        "synthesis_content": syn_raw,
        "synthesis_status": rec.get("synthesis_status"),
        "synthesis_text": rec.get("synthesis"),
        "evidence_check_status": rec.get("evidence_check_status"),
        "halting_reason": rec.get("halting_reason"),
        "expert_calls": rec.get("expert_calls"),
        "format_retries": rec.get("format_retries"),
        "truncated_calls": rec.get("truncated_calls"),
        "protocol_violations": rec.get("protocol_violations"),
        "verdict_validation_failed": bool(rec.get("verdict_validation_failed")),
        "elapsed_s": rnd(rec.get("elapsed_s")),
        "generated_tokens": rec.get("generated_tokens"),
    }


def _first_div_token_detail(ta, tb, tokenizer):
    ma = ((ta or {}).get("metadata") or {}).get("model_calls") or []
    mb = ((tb or {}).get("metadata") or {}).get("model_calls") or []
    out = {
        "a_calls_n": len(ma), "b_calls_n": len(mb),
        "first_diff_call_index": None, "a_turn": None, "b_turn": None,
        "a_attempt": None, "b_attempt": None,
        "a_raw_len": None, "b_raw_len": None, "first_diff_char": None,
        "first_diff_token": None,
        "prompt_sha_equal": None, "input_stats_equal": None,
        "classification": None,
    }
    for i in range(max(len(ma), len(mb))):
        x = ma[i] if i < len(ma) else {}
        y = mb[i] if i < len(mb) else {}
        ra = str(x.get("raw_output") or "")
        rb = str(y.get("raw_output") or "")
        if (ra == rb and x.get("valid") == y.get("valid")
                and x.get("format_error") == y.get("format_error")):
            continue
        diff_pos = None
        for j in range(min(len(ra), len(rb))):
            if ra[j] != rb[j]:
                diff_pos = j
                break
        if diff_pos is None and len(ra) != len(rb):
            diff_pos = min(len(ra), len(rb))
        tok_a = tokenizer(ra, add_special_tokens=False).input_ids
        tok_b = tokenizer(rb, add_special_tokens=False).input_ids
        k = 0
        while k < min(len(tok_a), len(tok_b)) and tok_a[k] == tok_b[k]:
            k += 1
        out.update({
            "first_diff_call_index": i,
            "a_turn": x.get("turn"), "b_turn": y.get("turn"),
            "a_attempt": x.get("attempt"), "b_attempt": y.get("attempt"),
            "a_raw_len": len(ra), "b_raw_len": len(rb),
            "first_diff_char": diff_pos,
            "first_diff_token": k if tok_a != tok_b else None,
            "prompt_sha_equal": (x.get("prompt_sha256") == y.get("prompt_sha256"))
            if x.get("prompt_sha256") and y.get("prompt_sha256") else None,
            "input_stats_equal": (x.get("input_stats") == y.get("input_stats"))
            if x.get("input_stats") and y.get("input_stats") else None,
        })
        if out["prompt_sha_equal"] is False or out["input_stats_equal"] is False:
            out["classification"] = "first_call_prompt_or_input_stats_different"
        elif i == 0:
            out["classification"] = "first_call_output_divergence_with_equal_first_prompt"
        else:
            out["classification"] = f"output_divergence_at_call_{i}"
        break
    if out["first_diff_call_index"] is None:
        out["classification"] = "raw_outputs_equal_but_behavior_diff_elsewhere"
    return out


def stability_pair(name, data_a, data_b, sample_ids_filter=None, tokenizer=None):
    ra = data_a["records_by_id"]
    rb = data_b["records_by_id"]
    ta = data_a["traces"]
    tb = data_b["traces"]
    ids = sample_ids_filter or [s["sample_id"] for s in data_a["samples"]]
    rows = []
    for sid in ids:
        if sid not in ra or sid not in rb:
            continue
        sa = trace_sig(ra[sid], ta.get(sid) or {}, tokenizer)
        sb = trace_sig(rb[sid], tb.get(sid) or {}, tokenizer)
        checks = {
            "overall_label_equal": sa["verdict"] == sb["verdict"],
            "local_label_equal": sa["local"] == sb["local"],
            "joint_label_equal": sa["joint"] == sb["joint"],
            "first_expert_equal": sa["first_tool"] == sb["first_tool"],
            "full_call_path_equal": sa["order"] == sb["order"],
            "model_turns_equal": sa["model_turns"] == sb["model_turns"],
            "bbox_equal": sa["bboxes"] == sb["bboxes"],
            "raw_text_equal": sa["raw_texts"] == sb["raw_texts"],
            "generated_token_equal": sa["token_lists"] == sb["token_lists"],
            "synthesis_content_equal": sa["synthesis_content"] == sb["synthesis_content"],
            "synthesis_status_equal": sa["synthesis_status"] == sb["synthesis_status"],
            "evidence_check_status_equal": sa["evidence_check_status"] == sb["evidence_check_status"],
            "halting_reason_equal": sa["halting_reason"] == sb["halting_reason"],
        }
        changed_dims = [k for k, v in checks.items() if not v]
        item = {"sample_id": sid, **checks, "changed_dimensions": changed_dims,
                "a_values": {k: sa[k] for k in ("verdict", "local", "order",
                                               "model_turns", "bboxes", "raw_text_hash",
                                               "synthesis_status", "evidence_check_status")},
                "b_values": {k: sb[k] for k in ("verdict", "local", "order",
                                               "model_turns", "bboxes", "raw_text_hash",
                                               "synthesis_status", "evidence_check_status")}}
        if not checks["raw_text_equal"] or not checks["generated_token_equal"]:
            item["first_divergence"] = _first_div_token_detail(
                ta.get(sid) or {}, tb.get(sid) or {}, tokenizer)
        rows.append(item)
    n = len(rows)
    keys = ["overall_label_equal", "local_label_equal", "joint_label_equal",
            "first_expert_equal", "full_call_path_equal", "model_turns_equal",
            "bbox_equal", "raw_text_equal", "generated_token_equal",
            "synthesis_content_equal", "synthesis_status_equal",
            "evidence_check_status_equal", "halting_reason_equal"]
    summary = {"pair": name, "n": n}
    for k in keys:
        c = sum(1 for r in rows if r[k])
        summary[k] = c
        summary[k + "_rate"] = rnd(c / n) if n else None
    summary["samples_with_any_difference_n"] = sum(
        1 for r in rows if r["changed_dimensions"])
    summary["first_divergence_turn_counts"] = dict(Counter(
        str((r.get("first_divergence") or {}).get("a_turn"))
        for r in rows if r.get("first_divergence")))
    summary["first_divergence_call_index_counts"] = dict(Counter(
        str((r.get("first_divergence") or {}).get("first_diff_call_index"))
        for r in rows if r.get("first_divergence")))
    summary["sensitive_samples"] = sorted(
        [{"sample_id": r["sample_id"],
          "changed_dimensions": len(r["changed_dimensions"]),
          "dimensions": r["changed_dimensions"],
          "first_divergence": r.get("first_divergence")}
         for r in rows if r["changed_dimensions"]],
        key=lambda x: (-x["changed_dimensions"], x["sample_id"]))
    return {"summary": summary, "per_sample": rows}


def _bbox_iou_for(rec, sample):
    if sample.get("local_manipulation") != "Tampered":
        return None
    mask = mask_data(sample)
    if mask is None:
        return None
    regions = (rec or {}).get("suspicious_regions") or []
    if not regions:
        return {"iou_bbox": 0.0, "iou_mask": 0.0, "hit": False,
                "has_region": False, "bbox_count": 0}
    ri = regions_iou(regions, mask)
    return {"iou_bbox": rnd(ri.get("iou_bbox") or 0.0),
            "iou_mask": rnd(ri.get("iou_mask") or 0.0),
            "hit": bool(ri.get("hit")), "has_region": True,
            "bbox_count": len(regions)}


def _local_adoption(rec, sample, trace):
    """Assess measured/sufficient local evidence vs model adoption."""
    truth = sample.get("local_manipulation")
    if truth != "Tampered":
        return None
    order = [normalize_tool(x) for x in (rec.get("executed_order") or [])]
    measured_tools = [t for t in order if t in ("trufor", "pim")]
    fv = (trace or {}).get("final_verdict") or {}
    audit = fv.get("candidate_adoption_audit") or {}
    cands = audit.get("candidates") or []
    strong_n = sum(1 for c in cands if c.get("is_strong_candidate") is True)
    two_same = any(c.get("two_local_experts_same_region_support") is True
                   for c in cands)
    any_local = bool(measured_tools)
    adopted = rec.get("local_manipulation") == "Tampered"
    return {
        "truth_local": truth,
        "model_local": rec.get("local_manipulation"),
        "local_expert_measured": any_local,
        "measured_local_tools": measured_tools,
        "candidates_n": len(cands),
        "strong_candidate_n": strong_n,
        "two_local_experts_same_region_support": two_same,
        "local_adopted": adopted,
        "measured_but_not_adopted": bool(any_local and not adopted),
        "sufficient_but_not_adopted": bool((strong_n > 0 or two_same) and not adopted),
    }


def _pair_summary(label_a, label_b, data_a, data_b, samples, tokenizer):
    recs_a = data_a["records"]
    recs_b = data_b["records"]
    traces_a = data_a["traces"]
    traces_b = data_b["traces"]
    changes, summary = _group_pair_changes(
        recs_a, recs_b, samples, traces_a, traces_b, f"{label_a}/{label_b}")
    byid_a = {r["sample_id"]: r for r in recs_a}
    byid_b = {r["sample_id"]: r for r in recs_b}
    samples_by_id = {s["sample_id"]: s for s in samples}
    extra = {
        "overall_change_classes": Counter(),
        "local_change_classes": Counter(),
        "measured_not_adopted_b": [],
        "sufficient_not_adopted_b": [],
        "new_unedited_fp_b": [],
        "bbox_shift_or_loss_b": [],
        "expert_path_change_with_label_change": [],
        "evidence_or_format_or_verdict_issue_cases": [],
        "cause_tag_counts": Counter(),
    }
    for s in samples:
        sid = s["sample_id"]
        ra, rb = byid_a.get(sid), byid_b.get(sid)
        if not ra or not rb:
            continue
        va, vb = ra.get("verdict"), rb.get("verdict")
        la, lb = ra.get("local_manipulation"), rb.get("local_manipulation")
        truth = s.get("label")
        ltruth = s.get("local_manipulation")
        if va != vb:
            extra["overall_change_classes"][str(classify_change(va, vb, truth))] += 1
        if la != lb:
            extra["local_change_classes"][str(_classify_local_change(la, lb, ltruth))] += 1
        oa = [normalize_tool(x) for x in (ra.get("executed_order") or [])]
        ob = [normalize_tool(x) for x in (rb.get("executed_order") or [])]
        adopt_b = _local_adoption(rb, s, traces_b.get(sid) or {})
        if adopt_b and adopt_b.get("measured_but_not_adopted"):
            extra["measured_not_adopted_b"].append({
                "sample_id": sid, "truth": ltruth, "a_local": la, "b_local": lb,
                "a_order": oa, "b_order": ob, "adoption": adopt_b})
        if adopt_b and adopt_b.get("sufficient_but_not_adopted"):
            extra["sufficient_not_adopted_b"].append({
                "sample_id": sid, "truth": ltruth, "a_local": la, "b_local": lb,
                "adoption": adopt_b})
        if ltruth != "Tampered" and la != "Tampered" and lb == "Tampered":
            extra["new_unedited_fp_b"].append({"sample_id": sid, "truth": ltruth,
                                               "a_local": la, "b_local": lb})
        iou_a = _bbox_iou_for(ra, s)
        iou_b = _bbox_iou_for(rb, s)
        if iou_a is not None and iou_b is not None:
            changed_boxes = _coord_boxes(ra) != _coord_boxes(rb)
            lost_or_shifted = ((iou_a["hit"] and not iou_b["hit"])
                               or (iou_b["iou_bbox"] is not None
                                   and iou_a["iou_bbox"] is not None
                                   and iou_b["iou_bbox"] < iou_a["iou_bbox"] - 0.2)
                               or changed_boxes)
            if lost_or_shifted:
                extra["bbox_shift_or_loss_b"].append({
                    "sample_id": sid, "a_iou": iou_a, "b_iou": iou_b,
                    "a_boxes": [list(b) for b in _coord_boxes(ra)],
                    "b_boxes": [list(b) for b in _coord_boxes(rb)]})
        if oa != ob and (va != vb or la != lb):
            extra["expert_path_change_with_label_change"].append({
                "sample_id": sid, "a_order": oa, "b_order": ob,
                "a_verdict": va, "b_verdict": vb, "a_local": la, "b_local": lb})
        # issues in either group
        issues = []
        for tag, r, tr in (("A", ra, traces_a.get(sid) or {}), ("B", rb, traces_b.get(sid) or {})):
            ev = _evidence_summary(r, tr)
            if ev.get("status") != "pass":
                issues.append(f"{tag}:evidence={ev.get('status')}")
            if int(r.get("format_retries") or 0) or int(r.get("truncated_calls") or 0):
                issues.append(f"{tag}:fmt_rt={r.get('format_retries')},tr={r.get('truncated_calls')}")
            if int(r.get("protocol_violations") or 0):
                issues.append(f"{tag}:protocol_violation={r.get('protocol_violations')}")
            if r.get("verdict_validation_failed"):
                issues.append(f"{tag}:vvf")
            if r.get("halting_reason") == "budget_exhausted":
                issues.append(f"{tag}:budget_exhausted")
        if issues and (va != vb or la != lb or oa != ob or _coord_boxes(ra) != _coord_boxes(rb)):
            extra["evidence_or_format_or_verdict_issue_cases"].append({
                "sample_id": sid, "issues": issues,
                "a_label": f"{va}/{la}", "b_label": f"{vb}/{lb}"})
        # attribution tags
        tags = []
        if adopt_b and adopt_b.get("sufficient_but_not_adopted"):
            tags.append("model_judgment")
        if issues:
            tags.append("engineering_anomaly_or_issue")
        if label_a == "C1" and label_b == "C2":
            if va != vb or la != lb or oa != ob:
                tags.append("run_volatility")
        elif label_b.startswith("C") or label_b == "D1":
            if va != vb or la != lb or oa != ob or _coord_boxes(ra) != _coord_boxes(rb):
                tags.append("backend_fixed_or_prompt_following_offset")
        if not tags and (va != vb or la != lb or oa != ob or _coord_boxes(ra) != _coord_boxes(rb)):
            tags.append("model_judgment_or_other")
        for t in tags:
            extra["cause_tag_counts"][t] += 1
    # json serializable
    extra.update({
        "overall_change_classes": dict(extra["overall_change_classes"]),
        "local_change_classes": dict(extra["local_change_classes"]),
        "cause_tag_counts": dict(extra["cause_tag_counts"]),
    })
    return {"pair": f"{label_a}/{label_b}", "summary": summary,
            "extra_summary": {k: (len(v) if isinstance(v, list) else v)
                              for k, v in extra.items()},
            "extra": extra, "changes": changes}


def _input_evidence_consistency(datasets, tokenizer):
    names = [n for n in ("A", "C1", "C2", "D1") if n in datasets]
    if "D2" in datasets:
        pass
    common_ids = None
    for n in names:
        ids = {s["sample_id"] for s in datasets[n]["samples"]}
        common_ids = ids if common_ids is None else common_ids & ids
    common_ids = sorted(common_ids or [])
    prompt_equal = input_equal = evidence_equal = bbox_equal = 0
    mismatches = []
    for sid in common_ids:
        prompt_vals, input_vals, ev_vals, bbox_vals = [], [], [], []
        for n in names:
            rec = datasets[n]["records_by_id"].get(sid)
            tr = datasets[n]["traces"].get(sid) or {}
            mcs = ((tr.get("metadata") or {}).get("model_calls") or [])
            if mcs:
                prompt_vals.append(mcs[0].get("prompt_sha256"))
                input_vals.append(json.dumps(mcs[0].get("input_stats") or {},
                                             sort_keys=True, ensure_ascii=False))
            else:
                prompt_vals.append(None); input_vals.append(None)
            # evidence chain canonical numeric/candidate summary
            evs = []
            for t in tr.get("evidence_chain") or []:
                evs.append({
                    "source": t.get("source"), "call_id": t.get("call_id"),
                    "raw_metric": t.get("raw_metric"), "strength": t.get("strength"),
                    "support": t.get("support"),
                    "candidates": [
                        {k: c.get(k) for k in (
                            "candidate_id", "bbox_normalized_1000",
                            "mean_response", "reliability", "area_fraction",
                            "high_response_pixels")}
                        for c in (t.get("candidate_regions") or [])
                    ],
                })
            ev_vals.append(json.dumps(evs, ensure_ascii=False, sort_keys=True))
            bbox_vals.append(tuple(tuple(b) for b in
                                   _coord_boxes(rec)) if rec else None)
        if len(set(json.dumps(x, ensure_ascii=False) for x in prompt_vals)) == 1:
            prompt_equal += 1
        else:
            mismatches.append({"sample_id": sid, "field": "prompt_sha256",
                               "values": prompt_vals})
        if len(set(input_vals)) == 1:
            input_equal += 1
        else:
            mismatches.append({"sample_id": sid, "field": "input_stats",
                               "values": input_vals})
        if len(set(ev_vals)) == 1:
            evidence_equal += 1
        else:
            mismatches.append({"sample_id": sid, "field": "evidence_chain",
                               "values": [hashlib.sha256(x.encode()).hexdigest()[:12] for x in ev_vals]})
        # bbox is a model output, not an input; not part of input consistency
    # D1 vs D2 on D2's 12 samples
    d1d2 = None
    if "D1" in datasets and "D2" in datasets:
        d1d2 = {"n": 0, "prompt_equal": 0, "input_stats_equal": 0,
                "evidence_chain_equal": 0, "mismatches": []}
        for s in datasets["D2"]["samples"]:
            sid = s["sample_id"]
            rec1 = datasets["D1"]["records_by_id"].get(sid)
            rec2 = datasets["D2"]["records_by_id"].get(sid)
            if not rec1 or not rec2:
                continue
            tr1 = datasets["D1"]["traces"].get(sid) or {}
            tr2 = datasets["D2"]["traces"].get(sid) or {}
            m1 = ((tr1.get("metadata") or {}).get("model_calls") or [])
            m2 = ((tr2.get("metadata") or {}).get("model_calls") or [])
            d1d2["n"] += 1
            p1 = m1[0].get("prompt_sha256") if m1 else None
            p2 = m2[0].get("prompt_sha256") if m2 else None
            i1 = json.dumps(m1[0].get("input_stats") or {}, sort_keys=True) if m1 else None
            i2 = json.dumps(m2[0].get("input_stats") or {}, sort_keys=True) if m2 else None
            def _canon_ev(tr):
                evs = []
                for t in tr.get("evidence_chain") or []:
                    evs.append({
                        "source": t.get("source"), "call_id": t.get("call_id"),
                        "raw_metric": t.get("raw_metric"), "strength": t.get("strength"),
                        "support": t.get("support"),
                        "candidates": [
                            {k: c.get(k) for k in (
                                "candidate_id", "bbox_normalized_1000",
                                "mean_response", "reliability", "area_fraction",
                                "high_response_pixels")}
                            for c in (t.get("candidate_regions") or [])
                        ],
                    })
                return json.dumps(evs, ensure_ascii=False, sort_keys=True)
            e1 = _canon_ev(tr1)
            e2 = _canon_ev(tr2)
            d1d2["prompt_equal"] += int(p1 == p2)
            d1d2["input_stats_equal"] += int(i1 == i2)
            d1d2["evidence_chain_equal"] += int(e1 == e2)
            if p1 != p2 or i1 != i2 or e1 != e2:
                d1d2["mismatches"].append({"sample_id": sid,
                                           "prompt_equal": p1 == p2,
                                           "input_equal": i1 == i2,
                                           "evidence_equal": e1 == e2})
    return {
        "groups": names, "n": len(common_ids),
        "first_prompt_sha_equal": prompt_equal,
        "first_input_stats_equal": input_equal,
        "evidence_chain_equal": evidence_equal,
        "mismatches": mismatches[:50],
        "D1_vs_D2": d1d2,
    }


def _historical_reference():
    out = {}
    p161 = load_json(OLD_14161 / "analysis/summary.json")
    if p161:
        g = p161.get("groups") or {}
        out["14161"] = {
            "note": "§14.161 old engineering version vLLM 0.13.0; 60 images; single run per group A/B/C. Auxiliary only; differs in engineering version and sample scope from current C/D.",
            "A": {
                "overall_correct": g.get("A", {}).get("accuracy", {}).get("overall_correct"),
                "local_correct": g.get("A", {}).get("accuracy", {}).get("local_correct"),
                "both_correct": g.get("A", {}).get("accuracy", {}).get("both_correct"),
                "iou_bbox": g.get("A", {}).get("accuracy", {}).get("iou_bbox_mean_zero_imputed"),
                "iou_mask": g.get("A", {}).get("accuracy", {}).get("iou_mask_mean_zero_imputed"),
                "total_wall_s": g.get("A", {}).get("performance", {}).get("total_wall_s"),
            },
            "B_vllm013_c4": {
                "overall_correct": g.get("B", {}).get("accuracy", {}).get("overall_correct"),
                "local_correct": g.get("B", {}).get("accuracy", {}).get("local_correct"),
                "both_correct": g.get("B", {}).get("accuracy", {}).get("both_correct"),
                "iou_bbox": g.get("B", {}).get("accuracy", {}).get("iou_bbox_mean_zero_imputed"),
                "iou_mask": g.get("B", {}).get("accuracy", {}).get("iou_mask_mean_zero_imputed"),
                "total_wall_s": g.get("B", {}).get("performance", {}).get("total_wall_s"),
                "cold_start_s": g.get("B", {}).get("performance", {}).get("cold_start_s"),
            },
            "C_vllm013_c6": {
                "overall_correct": g.get("C", {}).get("accuracy", {}).get("overall_correct"),
                "local_correct": g.get("C", {}).get("accuracy", {}).get("local_correct"),
                "both_correct": g.get("C", {}).get("accuracy", {}).get("both_correct"),
                "total_wall_s": g.get("C", {}).get("performance", {}).get("total_wall_s"),
            },
        }
    p162 = load_json(OLD_14162 / "analysis/stability/stability_summary.json")
    if p162:
        out["14162"] = {
            "note": "§14.162 vLLM 0.13.0 c4+Prefix Cache repeats B1-B3 on 40-image diagnostic subset (3 fresh-server runs, old engineering version); auxiliary only.",
            "consistency": p162.get("consistency"),
            "round_metrics": p162.get("round_metrics"),
        }
    # Pairwise (2-run, same definition as current C1/C2) auxiliary reference from old §14.162 records
    old_recs = {}
    for rn in ("B1", "B2", "B3"):
        recs = load_json(OLD_14162 / rn / "records.json", []) or []
        if recs:
            old_recs[rn] = {r["sample_id"]: r for r in recs}
    old_pairwise = {}
    if len(old_recs) >= 2:
        common = sorted(set.intersection(*(set(x) for x in old_recs.values())))
        d2m = load_json(EXP / "d2_manifest.json", {}) or {}
        d2ids = {x["sample_id"] for x in (d2m.get("samples") or [])}
        def _eq(r1, r2, key):
            if key == "overall":
                return r1.get("verdict") == r2.get("verdict")
            if key == "local":
                return r1.get("local_manipulation") == r2.get("local_manipulation")
            if key == "joint":
                return ((r1.get("verdict"), r1.get("local_manipulation"))
                        == (r2.get("verdict"), r2.get("local_manipulation")))
            if key == "path":
                return ((r1.get("executed_order") or [])
                        == (r2.get("executed_order") or []))
            if key == "bbox":
                b1 = [x.get("bbox") for x in (r1.get("suspicious_regions") or [])]
                b2 = [x.get("bbox") for x in (r2.get("suspicious_regions") or [])]
                return b1 == b2
            if key == "raw_token":
                return None
            return None
        def _pair_stats(pair, ids):
            a, b = pair
            keys = ("overall", "local", "joint", "path", "bbox")
            stats = {"n": len(ids)}
            for k in keys:
                n_eq = sum(1 for sid in ids if _eq(old_recs[a][sid], old_recs[b][sid], k))
                stats[f"{k}_equal"] = n_eq
                stats[f"{k}_rate"] = rnd(n_eq / len(ids)) if ids else None
            return stats
        pairs = [("B1", "B2"), ("B1", "B3"), ("B2", "B3")]
        pairs_present = [p for p in pairs if p[0] in old_recs and p[1] in old_recs]
        overlap = [sid for sid in common if sid in d2ids]
        old_pairwise = {
            "note": "Auxiliary only: §14.162 vLLM 0.13.0 c4+Prefix Cache, old engineering version, 40-image diagnostic subset, 3 repeats; pairwise stats align with current C1/C2 pairwise definition. Raw text/token equality not recomputed for old rounds here.",
            "pairs": {f"{a}_vs_{b}": {
                "all40": _pair_stats((a, b), common),
                "overlap12_with_current_D2": _pair_stats((a, b), overlap),
            } for a, b in pairs_present},
            "overlap12_n": len(overlap),
        }
    out["14162_pairwise"] = old_pairwise
    return out


def _ad1_full(datasets):
    hits = []
    for gname in ("A", "C1", "C2", "D1", "D2"):
        if gname not in datasets:
            continue
        d = datasets[gname]
        for r in d["records"]:
            tr = d["traces"].get(r["sample_id"]) or {}
            ev = (tr.get("final_verdict") or {}).get("evidence_check") or {}
            for stage, arr in (("initial", ev.get("findings") or []),
                               ("after_correction", ev.get("after_correction") or [])):
                for f in arr:
                    if str(f.get("kind")) == "misattributed_value":
                        item = {"group": gname, "sample_id": r["sample_id"],
                                "stage": stage, "source": f.get("source"),
                                "field": f.get("field"), "value": f.get("value"),
                                "sentence": str(f.get("sentence") or "")[:240],
                                "why": str(f.get("why") or "")[:240],
                                "evidence_check_status": r.get("evidence_check_status")}
                        sent = item["sentence"]
                        item["ad1_exact_signature"] = bool(
                            "且图级异常分数" in sent or "高于 0.75" in sent)
                        hits.append(item)
    same_class_samples = sorted({(x["group"], x["sample_id"]) for x in hits})
    eb016_status = {}
    eb016_id = "eb_gen_016_letter_style_real__edited"
    for gname in ("A", "C1", "C2", "D1", "D2"):
        if gname in datasets and eb016_id in datasets[gname]["records_by_id"]:
            rec = datasets[gname]["records_by_id"][eb016_id]
            eb016_status[gname] = {
                "verdict": rec.get("verdict"),
                "local": rec.get("local_manipulation"),
                "evidence_check_status": rec.get("evidence_check_status"),
            }
    return {
        "misattributed_value_findings_total": len(hits),
        "ad1_exact_signature_findings": [x for x in hits if x["ad1_exact_signature"]],
        "ad1_exact_signature_n": sum(1 for x in hits if x["ad1_exact_signature"]),
        "same_class_unique_samples": [
            {"group": g, "sample_id": sid} for g, sid in same_class_samples],
        "same_class_unique_sample_n": len(same_class_samples),
        "eb016_edited_evidence_status_by_group": eb016_status,
        "findings": hits,
        "note": ("AD-1 from §14.164 was the eb016 report comma-clause misattributed_value FP "
                 "(sentences '且图级异常分数 0.7992' / '另有两个响应高于 0.75 的候选）'). "
                 "ad1_exact_signature requires those eb016 patterns; §14.165 has no exact-signature "
                 "recurrence, but the same misattributed_value checker FP class recurred in C1 "
                 "(SD15 pass_after_correction; mnw 0814 initial+after_correction failed). "
                 "Other findings kinds (misattributed_field/fabricated_value/structured_region_citation) "
                 "are reported separately and are not AD-1 exact-signature matches."),
    }


def _core_tables(datasets, metrics, stability, pair_diffs, tokenizer):
    # Table 1 rows A,C1,C2,C_mean,D1
    order = ["A", "C1", "C2", "C_mean", "D1"]
    def getm(g):
        return metrics[g]
    def mean_pair(keyfn):
        return _avg2(keyfn(metrics.get("C1", {})), keyfn(metrics.get("C2", {})))
    table1 = []
    for g in order:
        if g == "C_mean":
            m1, m2 = metrics.get("C1", {}), metrics.get("C2", {})
            def gv(path):
                v1 = _dig(m1, path); v2 = _dig(m2, path)
                return _avg2(v1, v2)
            row = {
                "group": "C_mean",
                "overall_correct": gv(["accuracy", "overall", "correct"]),
                "overall_accuracy": gv(["accuracy", "overall", "accuracy_with_abstain_denominator"]),
                "overall_balanced_accuracy": gv(["accuracy", "overall", "balanced_accuracy"]),
                "overall_precision": gv(["accuracy", "overall", "precision"]),
                "overall_recall": gv(["accuracy", "overall", "recall"]),
                "overall_f1": gv(["accuracy", "overall", "f1"]),
                "real_false_positive": gv(["accuracy", "overall", "real_false_positive"]),
                "fake_missed_to_real": gv(["accuracy", "overall", "fake_missed_to_real"]),
                "real_abstain": None,
                "fake_abstain": gv(["accuracy", "overall", "fake_abstain"]),
                "overall_abstain": gv(["accuracy", "overall", "abstain"]),
                "overall_abstain_rate": gv(["accuracy", "overall", "abstain_rate"]),
                "local_correct": gv(["accuracy", "local", "local_correct"]),
                "local_accuracy": gv(["accuracy", "local", "local_accuracy"]),
                "local_precision": gv(["accuracy", "local", "local_precision"]),
                "local_recall": gv(["accuracy", "local", "local_recall"]),
                "local_f1": gv(["accuracy", "local", "local_f1"]),
                "local_tp_tampered": gv(["accuracy", "local", "local_tp"]),
                "local_fp_unedited": gv(["accuracy", "local", "local_fp"]),
                "local_edited_abstain_rate": gv(["accuracy", "local", "local_edited_abstain_rate"]),
                "local_unedited_abstain_rate": gv(["accuracy", "local", "local_unedited_abstain_rate"]),
                "local_measure_coverage": gv(["accuracy", "local", "local_measure_coverage"]),
                "local_accuracy_among_measured": gv(["accuracy", "local", "local_accuracy_among_measured"]),
                "both_correct": gv(["accuracy", "local", "both_correct"]),
                "both_correct_rate": gv(["accuracy", "local", "both_correct_rate"]),
                "iou_bbox": gv(["accuracy", "iou_bbox_mean_zero_imputed"]),
                "iou_mask": gv(["accuracy", "iou_mask_mean_zero_imputed"]),
                "bbox_hit_rate": gv(["accuracy", "iou_bbox_hit_rate"]),
                "tampered_loc_bbox": gv(["accuracy", "spatial", "true_tampered_localization", "iou_bbox_mean_zero_imputed"]),
                "tampered_loc_mask": gv(["accuracy", "spatial", "true_tampered_localization", "iou_mask_mean_zero_imputed"]),
                "tampered_loc_hit": gv(["accuracy", "spatial", "true_tampered_localization", "bbox_hit_rate"]),
                "uncertain_retained_n": gv(["accuracy", "spatial", "uncertain_retained_edited", "n"]),
                "uncertain_retained_with_region_n": gv(["accuracy", "spatial", "uncertain_retained_edited", "with_region_n"]),
                "uncertain_retained_bbox": gv(["accuracy", "spatial", "uncertain_retained_edited", "iou_bbox_mean_zero_imputed"]),
            }
            # real abstain from outcome counts: real_n - real_correct - real_fp
            rn = _dig(m1, ["accuracy", "overall", "real_n"])
            rc = _dig(m1, ["accuracy", "overall", "real_correct"])
            rf = _dig(m1, ["accuracy", "overall", "real_false_positive"])
            rn2 = _dig(m2, ["accuracy", "overall", "real_n"])
            rc2 = _dig(m2, ["accuracy", "overall", "real_correct"])
            rf2 = _dig(m2, ["accuracy", "overall", "real_false_positive"])
            if None not in (rn, rc, rf, rn2, rc2, rf2):
                row["real_abstain"] = _avg2(rn - rc - rf, rn2 - rc2 - rf2)
            table1.append(row)
            continue
        if g not in metrics:
            continue
        m = metrics[g]; om = m["accuracy"]["overall"]; lm = m["accuracy"]["local"]
        sp = m["accuracy"]["spatial"]
        real_abs = None
        if None not in (om.get("real_n"), om.get("real_correct"), om.get("real_false_positive")):
            real_abs = om["real_n"] - om["real_correct"] - om["real_false_positive"]
        ut = sp.get("true_tampered_localization") or {}
        uu = sp.get("uncertain_retained_edited") or {}
        table1.append({
            "group": g,
            "overall_correct": om.get("correct"),
            "overall_accuracy": om.get("accuracy_with_abstain_denominator"),
            "overall_balanced_accuracy": om.get("balanced_accuracy"),
            "overall_precision": om.get("precision"),
            "overall_recall": om.get("recall"),
            "overall_f1": om.get("f1"),
            "real_false_positive": om.get("real_false_positive"),
            "fake_missed_to_real": om.get("fake_missed_to_real"),
            "real_abstain": real_abs,
            "fake_abstain": om.get("fake_abstain"),
            "overall_abstain": om.get("abstain"),
            "overall_abstain_rate": om.get("abstain_rate"),
            "local_correct": lm.get("local_correct"),
            "local_accuracy": lm.get("local_accuracy"),
            "local_precision": lm.get("local_precision"),
            "local_recall": lm.get("local_recall"),
            "local_f1": lm.get("local_f1"),
            "local_tp_tampered": lm.get("local_tp"),
            "local_fp_unedited": lm.get("local_fp"),
            "local_edited_abstain_rate": lm.get("local_edited_abstain_rate"),
            "local_unedited_abstain_rate": lm.get("local_unedited_abstain_rate"),
            "local_measure_coverage": lm.get("local_measure_coverage"),
            "local_accuracy_among_measured": lm.get("local_accuracy_among_measured"),
            "both_correct": lm.get("both_correct"),
            "both_correct_rate": lm.get("both_correct_rate"),
            "iou_bbox": m["accuracy"].get("iou_bbox_mean_zero_imputed"),
            "iou_mask": m["accuracy"].get("iou_mask_mean_zero_imputed"),
            "bbox_hit_rate": m["accuracy"].get("iou_bbox_hit_rate"),
            "tampered_loc_bbox": ut.get("iou_bbox_mean_zero_imputed"),
            "tampered_loc_mask": ut.get("iou_mask_mean_zero_imputed"),
            "tampered_loc_hit": ut.get("bbox_hit_rate"),
            "uncertain_retained_n": uu.get("n"),
            "uncertain_retained_with_region_n": uu.get("with_region_n"),
            "uncertain_retained_bbox": uu.get("iou_bbox_mean_zero_imputed"),
        })
    # Table 2 stability
    table2 = []
    for key in ("C1_vs_C2", "D1_vs_D2_reversed"):
        if key not in stability:
            continue
        s = stability[key]["summary"]
        table2.append({
            "pair": key, "n": s["n"],
            "overall_label_equal": s["overall_label_equal"],
            "local_label_equal": s["local_label_equal"],
            "joint_label_equal": s["joint_label_equal"],
            "first_expert_equal": s["first_expert_equal"],
            "full_call_path_equal": s["full_call_path_equal"],
            "model_turns_equal": s["model_turns_equal"],
            "bbox_equal": s["bbox_equal"],
            "raw_text_equal": s["raw_text_equal"],
            "generated_token_equal": s["generated_token_equal"],
            "synthesis_content_equal": s["synthesis_content_equal"],
            "synthesis_status_equal": s["synthesis_status_equal"],
            "evidence_check_status_equal": s.get("evidence_check_status_equal"),
            "halting_reason_equal": s.get("halting_reason_equal"),
            "all_equal_rate_verdict": s["overall_label_equal_rate"],
            "all_equal_rate_local": s["local_label_equal_rate"],
            "all_equal_rate_joint": s["joint_label_equal_rate"],
            "all_equal_rate_first": s["first_expert_equal_rate"],
            "all_equal_rate_path": s["full_call_path_equal_rate"],
            "all_equal_rate_turns": s["model_turns_equal_rate"],
            "all_equal_rate_bbox": s["bbox_equal_rate"],
            "all_equal_rate_raw": s["raw_text_equal_rate"],
            "all_equal_rate_tokens": s["generated_token_equal_rate"],
            "all_equal_rate_syn_content": s["synthesis_content_equal_rate"],
            "all_equal_rate_syn_status": s["synthesis_status_equal_rate"],
            "all_equal_rate_evidence": s.get("evidence_check_status_equal_rate"),
            "all_equal_rate_halting": s.get("halting_reason_equal_rate"),
            "sensitive_n": s["samples_with_any_difference_n"],
            "first_divergence_turn_counts": s["first_divergence_turn_counts"],
        })
    # Table 3 performance
    table3 = []
    for g in ("A", "C1", "C2", "C_mean", "D1"):
        if g == "C_mean":
            m1, m2 = metrics["C1"]["performance"], metrics["C2"]["performance"]
            def gv(path):
                return _avg2(_dig(m1, path), _dig(m2, path))
            perf = {
                "total_wall_s": gv(["total_wall_s"]),
                "cold_start_s": gv(["cold_start_s"]),
                "batch_wall_s": gv(["batch_wall_s"]),
                "images_per_hour_total_wall": gv(["images_per_hour_total_wall"]),
                "images_per_hour_batch_wall": gv(["images_per_hour_batch_wall"]),
                "amortized_total_wall_s_per_image": gv(["amortized_total_wall_s_per_image"]),
                "amortized_batch_wall_s_per_image": gv(["amortized_batch_wall_s_per_image"]),
                "session_latency_adjusted_mean_s": gv(["session_latency_adjusted_mean_s"]),
                "session_latency_adjusted_p50_s": gv(["session_latency_adjusted_p50_s"]),
                "session_latency_adjusted_p95_s": gv(["session_latency_adjusted_p95_s"]),
                "session_latency_adjusted_max_s": gv(["session_latency_adjusted_max_s"]),
                "session_latency_raw_mean_s": gv(["session_latency_raw_mean_s"]),
                "session_latency_raw_p50_s": gv(["session_latency_raw_p50_s"]),
                "session_latency_raw_p95_s": gv(["session_latency_raw_p95_s"]),
                "session_latency_raw_max_s": gv(["session_latency_raw_max_s"]),
                "total_input_tokens": gv(["total_input_tokens"]),
                "total_output_tokens": gv(["total_output_tokens"]),
                "ttft_mean_s": gv(["ttft_mean_s"]),
                "ttft_p50_s": gv(["ttft_p50_s"]),
                "ttft_p95_s": gv(["ttft_p95_s"]),
                "aggregate_decode_tokens_per_s": gv(["aggregate_decode_tokens_per_s"]),
                "aggregate_prefill_tokens_per_s_approx": gv(["aggregate_prefill_tokens_per_s_approx"]),
                "decode_tokens_per_s_mean_call": gv(["decode_tokens_per_s_mean_call"]),
                "prefix_cache_hit_ratio_server": gv(["prefix_cache", "server_hit_ratio"]),
                "prefix_cache_hit_ratio_client": gv(["client_prefix_cache", "hit_ratio_all"]),
                "gpu_util_mean": gv(["gpu_util_mean"]),
                "gpu_util_max": gv(["gpu_util_max"]),
                "gpu_mem_used_mb_max": gv(["gpu_mem_used_mb_max"]),
                "kv_cache_usage_perc_max": gv(["kv_cache_usage", "kv_cache_usage_perc_max"]),
                "scheduler_max_concurrent_requests": gv(["scheduler", "max_concurrent_requests"]),
                "scheduler_max_concurrent_sessions": gv(["scheduler", "max_concurrent_sessions"]),
                "scheduler_time_weighted_mean_requests": gv(["scheduler", "time_weighted_mean_requests"]),
                "server_queue_time_mean_s": gv(["server_aggregate", "queue_time_mean_s"]),
                "preemptions_delta": gv(["prefix_cache", "preemptions_delta"]),
                "synthesis_elapsed_total_s_sum": gv(["synthesis_elapsed_total_s_sum"]),
                "model_load_s_sum": gv(["model_load_s_sum"]),
            }
            table3.append({"group": "C_mean", **perf})
            continue
        if g not in metrics:
            continue
        pf = metrics[g]["performance"]
        table3.append({
            "group": g,
            "total_wall_s": pf.get("total_wall_s"),
            "cold_start_s": pf.get("cold_start_s"),
            "batch_wall_s": pf.get("batch_wall_s"),
            "images_per_hour_total_wall": pf.get("images_per_hour_total_wall"),
            "images_per_hour_batch_wall": pf.get("images_per_hour_batch_wall"),
            "amortized_total_wall_s_per_image": pf.get("amortized_total_wall_s_per_image"),
            "amortized_batch_wall_s_per_image": pf.get("amortized_batch_wall_s_per_image"),
            "session_latency_adjusted_mean_s": pf.get("session_latency_adjusted_mean_s"),
            "session_latency_adjusted_p50_s": pf.get("session_latency_adjusted_p50_s"),
            "session_latency_adjusted_p95_s": pf.get("session_latency_adjusted_p95_s"),
            "session_latency_adjusted_max_s": pf.get("session_latency_adjusted_max_s"),
            "session_latency_raw_mean_s": pf.get("session_latency_raw_mean_s"),
            "session_latency_raw_p50_s": pf.get("session_latency_raw_p50_s"),
            "session_latency_raw_p95_s": pf.get("session_latency_raw_p95_s"),
            "session_latency_raw_max_s": pf.get("session_latency_raw_max_s"),
            "total_input_tokens": pf.get("total_input_tokens"),
            "total_output_tokens": pf.get("total_output_tokens"),
            "ttft_mean_s": pf.get("ttft_mean_s"),
            "ttft_p50_s": pf.get("ttft_p50_s"),
            "ttft_p95_s": pf.get("ttft_p95_s"),
            "aggregate_decode_tokens_per_s": pf.get("aggregate_decode_tokens_per_s"),
            "aggregate_prefill_tokens_per_s_approx": pf.get("aggregate_prefill_tokens_per_s_approx"),
            "decode_tokens_per_s_mean_call": pf.get("decode_tokens_per_s_mean_call"),
            "prefix_cache_hit_ratio_server": (pf.get("prefix_cache") or {}).get("server_hit_ratio"),
            "prefix_cache_hit_ratio_client": (pf.get("client_prefix_cache") or {}).get("hit_ratio_all"),
            "gpu_util_mean": pf.get("gpu_util_mean"),
            "gpu_util_max": pf.get("gpu_util_max"),
            "gpu_mem_used_mb_max": pf.get("gpu_mem_used_mb_max"),
            "kv_cache_usage_perc_max": (pf.get("kv_cache_usage") or {}).get("kv_cache_usage_perc_max"),
            "scheduler_max_concurrent_requests": (pf.get("scheduler") or {}).get("max_concurrent_requests"),
            "scheduler_max_concurrent_sessions": (pf.get("scheduler") or {}).get("max_concurrent_sessions"),
            "scheduler_time_weighted_mean_requests": (pf.get("scheduler") or {}).get("time_weighted_mean_requests"),
            "server_queue_time_mean_s": (pf.get("server_aggregate") or {}).get("queue_time_mean_s"),
            "preemptions_delta": (pf.get("prefix_cache") or {}).get("preemptions_delta"),
            "synthesis_elapsed_total_s_sum": pf.get("synthesis_elapsed_total_s_sum"),
            "model_load_s_sum": pf.get("model_load_s_sum"),
        })
    # speedups and estimates
    a_perf = metrics.get("A", {}).get("performance", {})
    a_total = a_perf.get("total_wall_s")
    a_batch = a_perf.get("batch_wall_s")
    for row in table3:
        g = row["group"]
        if g == "C_mean":
            m1, m2 = metrics.get("C1", {}).get("performance", {}), metrics.get("C2", {}).get("performance", {})
            total = _avg2(m1.get("total_wall_s"), m2.get("total_wall_s"))
            batch = _avg2(m1.get("batch_wall_s"), m2.get("batch_wall_s"))
        else:
            p = metrics.get(g, {}).get("performance", {})
            total = p.get("total_wall_s"); batch = p.get("batch_wall_s")
        row["speedup_total_wall_vs_A"] = (rnd(a_total / total) if a_total and total else None)
        row["speedup_batch_wall_vs_A"] = (rnd(a_batch / batch) if a_batch and batch else None)
        row["est_200_images_minutes_total_wall"] = (
            rnd((total / 60.0) * 200 / 60.0, 2) if total else None)
        row["est_1000_images_minutes_total_wall"] = (
            rnd((total / 60.0) * 1000 / 60.0, 2) if total else None)
        row["est_200_images_hours_total_wall"] = (
            rnd((total / 60.0) * 200 / 3600.0, 3) if total else None)
        row["est_1000_images_hours_total_wall"] = (
            rnd((total / 60.0) * 1000 / 3600.0, 3) if total else None)
        # steady-state estimate: one cold start + batch-only per-image time
        if g == "C_mean":
            p1 = metrics.get("C1", {}).get("performance", {})
            p2 = metrics.get("C2", {}).get("performance", {})
            start = (_avg2(p1.get("cold_start_s"), p2.get("cold_start_s")) or 0.0)
            per_img = _avg2(p1.get("amortized_batch_wall_s_per_image"),
                            p2.get("amortized_batch_wall_s_per_image"))
        else:
            p = metrics.get(g, {}).get("performance", {})
            per_img = p.get("amortized_batch_wall_s_per_image")
            if g == "A":
                mls = p.get("model_load_s_per_batch") or []
                start = mls[0]["model_load_s"] if mls and mls[0].get("model_load_s") else 0.0
                load_sum = p.get("model_load_s_sum") or 0.0
                if per_img is not None:
                    per_img = rnd((p.get("batch_wall_s") - load_sum) / 60.0, 4)
            else:
                start = p.get("cold_start_s") or 0.0
        if per_img is not None:
            e200 = start + 200.0 * per_img
            e1000 = start + 1000.0 * per_img
            row["steady_per_image_s"] = per_img
            row["steady_start_s"] = rnd(start, 3)
            row["est_200_images_minutes_steady"] = rnd(e200 / 60.0, 2)
            row["est_1000_images_minutes_steady"] = rnd(e1000 / 60.0, 2)
            row["est_200_images_hours_steady"] = rnd(e200 / 3600.0, 3)
            row["est_1000_images_hours_steady"] = rnd(e1000 / 3600.0, 3)
    return table1, table2, table3


def _dig(obj, path):
    cur = obj
    for p in path:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(p)
    return cur


def _write_csv(path, rows):
    if not rows:
        return
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with Path(path).open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(v, ensure_ascii=False)
                            if isinstance(v, (dict, list)) else v)
                        for k, v in r.items()})


def _subset_metrics(datasets, sample_ids, tokenizer):
    """Compute accuracy/local/spatial metrics on a fixed sample_id subset per group."""
    ids = set(sample_ids)
    out = {}
    for g in ("A", "C1", "C2", "D1"):
        if g not in datasets:
            continue
        d = datasets[g]
        sub_samples = [s for s in d["samples"] if s["sample_id"] in ids]
        sub_records = [r for r in d["records"] if r["sample_id"] in ids]
        if not sub_samples or not sub_records:
            continue
        om = overall_metrics(sub_records, sub_samples)
        per_local = _local_info(sub_records, sub_samples, d["traces"])
        lm = local_metrics(per_local, [s["sample_id"] for s in sub_samples])
        sp = spatial_metrics(sub_records, sub_samples, per_local)
        ut = sp.get("true_tampered_localization") or {}
        out[g] = {
            "n": len(sub_samples),
            "overall_correct": om.get("correct"),
            "overall_accuracy": om.get("accuracy_with_abstain_denominator"),
            "overall_balanced_accuracy": om.get("balanced_accuracy"),
            "overall_precision": om.get("precision"),
            "overall_recall": om.get("recall"),
            "overall_f1": om.get("f1"),
            "local_correct": lm.get("local_correct"),
            "local_accuracy": lm.get("local_accuracy"),
            "both_correct": lm.get("both_correct"),
            "both_correct_rate": lm.get("both_correct_rate"),
            "iou_bbox": sp.get("unified_all_edited_iou_bbox_mean_zero_imputed"),
            "iou_mask": sp.get("unified_all_edited_iou_mask_mean_zero_imputed"),
            "bbox_hit_rate": sp.get("unified_all_edited_bbox_hit_rate"),
            "tampered_loc_bbox": ut.get("iou_bbox_mean_zero_imputed"),
            "tampered_loc_mask": ut.get("iou_mask_mean_zero_imputed"),
            "tampered_loc_hit": ut.get("bbox_hit_rate"),
            "local_measure_coverage": lm.get("local_measure_coverage"),
            "local_accuracy_among_measured": lm.get("local_accuracy_among_measured"),
        }
    return out


def _cross_14164_d1(datasets, tokenizer):
    """Compare §14.164 D1 12-image outputs with §14.165 D1 outputs (same sample_ids)."""
    if "D1" not in datasets:
        return {}
    old_path = ROOT / "sft_data/inference_acceleration_14164_20261221/D1/records.json"
    old_recs = load_json(old_path, []) or []
    if not old_recs:
        return {"available": False}
    keys = ["verdict", "local", "joint", "first_tool", "order", "model_turns",
            "bboxes", "raw_text_hash", "token_lists", "synthesis_content",
            "synthesis_status", "evidence_check_status", "halting_reason",
            "expert_calls", "generated_tokens"]
    counts = {k: 0 for k in keys}
    n = 0
    per_sample = []
    for r in old_recs:
        sid = r.get("sample_id")
        cur = datasets["D1"]["records_by_id"].get(sid)
        if not cur:
            continue
        tp = r.get("trace_path")
        if tp:
            tpath = Path(tp)
            if not tpath.is_absolute():
                tpath = ROOT / tpath
            if not tpath.exists():
                continue
            trace_old = load_json(tpath, {}) or {}
        else:
            continue
        trace_new = datasets["D1"]["traces"].get(sid) or {}
        sig_old = trace_sig(r, trace_old, tokenizer)
        sig_new = trace_sig(cur, trace_new, tokenizer)
        n += 1
        eq = {k: bool(sig_old.get(k) == sig_new.get(k)) for k in keys}
        for k, v in eq.items():
            counts[k] += int(v)
        per_sample.append({"sample_id": sid, **eq})
    return {
        "available": bool(n),
        "n": n,
        "note": ("§14.164 D1 (12-image deep-validation manifest, fresh server, BI on) vs "
                 "§14.165 D1 (60-image manifest, BI on). Same vLLM 0.35 env/config; "
                 "independent server run/batch grouping. Equal counts cover raw outputs/tokens."),
        "equal_counts": counts,
        "per_sample": per_sample,
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tokenizer = _tokenizer()
    datasets = {}
    for g in GROUPS:
        if all((EXP / GROUPS[g]["dir"] / b / "records.json").exists()
               for b, _ in GROUPS[g]["batches"]):
            datasets[g] = load_group(g)
        else:
            print(f"[warn] group {g} incomplete; skipped", flush=True)
    metrics = {g: build_group_metrics(g, d) for g, d in datasets.items()}
    # C mean core numeric derived metrics
    if "C1" in metrics and "C2" in metrics:
        pass  # computed in core tables
    # stability
    stability = {}
    if "C1" in datasets and "C2" in datasets:
        stability["C1_vs_C2"] = stability_pair(
            "C1_vs_C2", datasets["C1"], datasets["C2"], tokenizer=tokenizer)
    d2ids = None
    if "D1" in datasets and "D2" in datasets:
        d2ids = [s["sample_id"] for s in datasets["D2"]["samples"]]
        stability["D1_vs_D2_reversed"] = stability_pair(
            "D1_vs_D2_reversed", datasets["D1"], datasets["D2"],
            sample_ids_filter=d2ids, tokenizer=tokenizer)
    stability_overlap12 = {}
    if d2ids and "C1" in datasets and "C2" in datasets:
        stability_overlap12["C1_vs_C2_D2_12"] = stability_pair(
            "C1_vs_C2_D2_12", datasets["C1"], datasets["C2"],
            sample_ids_filter=d2ids, tokenizer=tokenizer)
    subset12_metrics = _subset_metrics(datasets, d2ids, tokenizer) if d2ids else {}
    cross14164 = _cross_14164_d1(datasets, tokenizer)
    # pair differences
    pairs = {}
    if "A" in datasets:
        for other in ("C1", "C2", "D1"):
            if other in datasets:
                pairs[f"A_vs_{other}"] = _pair_summary(
                    "A", other, datasets["A"], datasets[other],
                    datasets["A"]["samples"], tokenizer)
    if "C1" in datasets and "C2" in datasets:
        pairs["C1_vs_C2"] = _pair_summary(
            "C1", "C2", datasets["C1"], datasets["C2"],
            datasets["C1"]["samples"], tokenizer)
    if "C1" in datasets and "D1" in datasets:
        pairs["C1_vs_D1"] = _pair_summary(
            "C1", "D1", datasets["C1"], datasets["D1"],
            datasets["C1"]["samples"], tokenizer)
    if "C2" in datasets and "D1" in datasets:
        pairs["C2_vs_D1"] = _pair_summary(
            "C2", "D1", datasets["C2"], datasets["D1"],
            datasets["C2"]["samples"], tokenizer)
    input_consistency = _input_evidence_consistency(datasets, tokenizer)
    ad1 = _ad1_full(datasets)
    historical = _historical_reference()
    table1, table2, table3 = _core_tables(
        datasets, metrics, stability, pairs, tokenizer)
    # C/D BI performance decomposition
    overhead = {}
    if "C1" in metrics and "C2" in metrics and "D1" in metrics:
        c1p = metrics["C1"]["performance"]; c2p = metrics["C2"]["performance"]
        dp = metrics["D1"]["performance"]
        c1b = metrics["C1"]["behavior"]; c2b = metrics["C2"]["behavior"]
        db = metrics["D1"]["behavior"]
        def cget(key):
            return _avg2(_dig(c1p, key if isinstance(key, list) else [key]),
                         _dig(c2p, key if isinstance(key, list) else [key]))
        def bget(key):
            return _avg2(c1b.get(key), c2b.get(key))
        def ratio(x, y):
            if x is None or y in (None, 0):
                return None
            return rnd(float(x) / float(y), 4)
        def sget(pf, key):
            return _dig(pf, ["server_aggregate", key])
        overhead = {
            "definition": ("New vLLM 0.35 C (C1/C2 mean, BI off) vs D1 (BI on); same server "
                           "version/config, 60-image manifest, c4, Prefix Cache on. "
                           "Session latency adjusted only for A; C/D raw includes queue/batch."),
            "total_wall_ratio_D_over_C": ratio(dp.get("total_wall_s"), cget("total_wall_s")),
            "batch_wall_ratio_D_over_C": ratio(dp.get("batch_wall_s"), cget("batch_wall_s")),
            "output_tokens_ratio_D_over_C": ratio(dp.get("total_output_tokens"), cget("total_output_tokens")),
            "input_tokens_ratio_D_over_C": ratio(dp.get("total_input_tokens"), cget("total_input_tokens")),
            "mean_output_tokens_per_call_ratio_D_over_C": ratio(
                dp.get("mean_output_tokens_per_call"), cget("mean_output_tokens_per_call")),
            "mean_input_tokens_per_call_ratio_D_over_C": ratio(
                dp.get("mean_input_tokens_per_call"), cget("mean_input_tokens_per_call")),
            "calls_ratio_D_over_C": ratio(dp.get("calls_total"), cget("calls_total")),
            "model_turns_ratio_D_over_C": ratio(
                db.get("model_turns_total"), bget("model_turns_total")),
            "decode_tokens_per_s_C_over_D": ratio(
                cget("aggregate_decode_tokens_per_s"), dp.get("aggregate_decode_tokens_per_s")),
            "decode_tokens_per_s_mean_call_C_over_D": ratio(
                cget("decode_tokens_per_s_mean_call"), dp.get("decode_tokens_per_s_mean_call")),
            "server_decode_time_sum_ratio_D_over_C": ratio(
                sget(dp, "request_decode_time_sum_s"),
                _avg2(sget(c1p, "request_decode_time_sum_s"),
                      sget(c2p, "request_decode_time_sum_s"))),
            "server_prefill_time_sum_ratio_D_over_C": ratio(
                sget(dp, "request_prefill_time_sum_s"),
                _avg2(sget(c1p, "request_prefill_time_sum_s"), sget(c2p, "request_prefill_time_sum_s"))),
            "server_generation_tokens_per_wall_ratio_C_over_D": ratio(
                _avg2(sget(c1p, "generation_tokens_per_wall_s"), sget(c2p, "generation_tokens_per_wall_s")),
                sget(dp, "generation_tokens_per_wall_s")),
            "prefill_tokens_per_s_C_over_D": ratio(
                cget("aggregate_prefill_tokens_per_s_approx"),
                dp.get("aggregate_prefill_tokens_per_s_approx")),
            "server_prefill_tokens_per_s_C_over_D": ratio(
                _avg2(sget(c1p, "prefill_tokens_per_s"), sget(c2p, "prefill_tokens_per_s")),
                sget(dp, "prefill_tokens_per_s")),
            "ttft_ratio_D_over_C": ratio(dp.get("ttft_mean_s"), cget("ttft_mean_s")),
            "server_ttft_ratio_D_over_C": ratio(
                sget(dp, "ttft_mean_s_server"),
                _avg2(sget(c1p, "ttft_mean_s_server"), sget(c2p, "ttft_mean_s_server"))),
            "server_queue_time_mean_on_over_off": {
                "C1": sget(c1p, "queue_time_mean_s"),
                "C2": sget(c2p, "queue_time_mean_s"),
                "D1": sget(dp, "queue_time_mean_s"),
            },
            "prefix_cache_hit_ratio_on_over_off": {
                "C1": _dig(c1p, ["prefix_cache", "server_hit_ratio"]),
                "C2": _dig(c2p, ["prefix_cache", "server_hit_ratio"]),
                "D1": _dig(dp, ["prefix_cache", "server_hit_ratio"]),
            },
            "session_mean_ratio_D_over_C": ratio(
                dp.get("session_latency_adjusted_mean_s"),
                cget("session_latency_adjusted_mean_s")),
            "investigation_elapsed_ratio_D_over_C": ratio(
                dp.get("investigation_elapsed_total_s_sum"),
                cget("investigation_elapsed_total_s_sum")),
            "synthesis_elapsed_ratio_D_over_C": ratio(
                dp.get("synthesis_elapsed_total_s_sum"),
                cget("synthesis_elapsed_total_s_sum")),
            "synthesis_generated_tokens_ratio_D_over_C": ratio(
                dp.get("synthesis_generated_tokens_total"),
                cget("synthesis_generated_tokens_total")),
            "C_D_format_retries": {
                "C1": c1b.get("format_retries_total"),
                "C2": c2b.get("format_retries_total"),
                "D1": db.get("format_retries_total"),
            },
            "C_D_truncated_calls": {
                "C1": c1b.get("truncated_calls_total"),
                "C2": c2b.get("truncated_calls_total"),
                "D1": db.get("truncated_calls_total"),
            },
            "C_D_repetition_degenerate_calls": {
                "C1": c1b.get("repetition_degenerate_calls"),
                "C2": c2b.get("repetition_degenerate_calls"),
                "D1": db.get("repetition_degenerate_calls"),
            },
            "C_D_structure_repairs_n": {
                "C1": c1b.get("repairs_n"),
                "C2": c2b.get("repairs_n"),
                "D1": db.get("repairs_n"),
            },
            "C_D_pim_calls": {
                "C1": c1b.get("pim_total_calls"),
                "C2": c2b.get("pim_total_calls"),
                "D1": db.get("pim_total_calls"),
            },
            "C_D_model_turns_sum": {
                "C1": c1b.get("model_turns_total"),
                "C2": c2b.get("model_turns_total"),
                "D1": db.get("model_turns_total"),
            },
            "C_D_calls_total": {
                "C1": c1p.get("calls_total"),
                "C2": c2p.get("calls_total"),
                "D1": dp.get("calls_total"),
            },
            "C_D_output_tokens": {
                "C1": c1p.get("total_output_tokens"),
                "C2": c2p.get("total_output_tokens"),
                "D1": dp.get("total_output_tokens"),
            },
            "C_D_aggregate_decode_tokens_per_s": {
                "C1": c1p.get("aggregate_decode_tokens_per_s"),
                "C2": c2p.get("aggregate_decode_tokens_per_s"),
                "D1": dp.get("aggregate_decode_tokens_per_s"),
            },
            "C_D_server_generation_tokens_per_wall_s": {
                "C1": sget(c1p, "generation_tokens_per_wall_s"),
                "C2": sget(c2p, "generation_tokens_per_wall_s"),
                "D1": sget(dp, "generation_tokens_per_wall_s"),
            },
            "C_D_server_prefill_tokens_per_s": {
                "C1": sget(c1p, "prefill_tokens_per_s"),
                "C2": sget(c2p, "prefill_tokens_per_s"),
                "D1": sget(dp, "prefill_tokens_per_s"),
            },
            "interpretation": ("BI on adds ~2.16x total wall (~2.19x batch wall) vs BI off. "
                               "Input tokens ~-1.2%, output tokens ~+3.2%, calls/turns/PIM nearly "
                               "unchanged, format retries/truncated/repetition 6-8 per 60 not "
                               "material; prefill throughput/TTFT/prefix-cache/concurrency/queue/"
                               "preemptions are near parity. Decode is ~2.3x slower per call "
                               "(15.8 vs 36.4 tok/s) and server generation/wall ~2.1x lower; "
                               "synthesis elapsed ~2.0x. Thus the BI penalty is overwhelmingly "
                               "decode compute-kernel overhead, not longer output, extra expert "
                               "calls, repeated generations/retries, or scheduling."),
        }
    payload = {
        "schema": "inference_accel_165_analysis/1",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "groups_present": list(datasets.keys()),
        "metrics": metrics,
        "core_table1_attack": table1,
        "core_table2_stability": table2,
        "core_table3_performance": table3,
        "stability": stability,
        "stability_overlap12": stability_overlap12,
        "subset_12_metrics": subset12_metrics,
        "cross_14164_d1": cross14164,
        "pair_differences": pairs,
        "input_evidence_consistency": input_consistency,
        "ad1_check": ad1,
        "historical_reference": historical,
        "bi_performance_decomposition": overhead,
    }
    (OUT / "summary.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8")
    _write_csv(OUT / "core_table1_attack.csv", table1)
    _write_csv(OUT / "core_table2_stability.csv", table2)
    _write_csv(OUT / "core_table3_performance.csv", table3)
    for fname, obj in (
            ("core_table1_attack.json", table1),
            ("core_table2_stability.json", table2),
            ("core_table3_performance.json", table3),
            ("ad1_check.json", ad1),
            ("pair_differences.json", pairs),
            ("stability_details.json", stability),
            ("stability_overlap12.json", stability_overlap12),
            ("subset_12_metrics.json", subset12_metrics),
            ("cross_14164_d1.json", cross14164),
            ("performance_details.json", {g: metrics[g]["performance"] for g in metrics}),
            ("accuracy_details.json", {g: metrics[g]["accuracy"] for g in metrics}),
            ("historical_reference.json", historical)):
        (OUT / fname).write_text(
            json.dumps(obj, ensure_ascii=False, indent=2, default=str) + "\n",
            encoding="utf-8")
    # per-image CSV/JSON
    all_samples = load_json(EXP / "samples_60.json")["samples"]
    per_image = []
    for s in all_samples:
        sid = s["sample_id"]
        row = {
            "sample_id": sid, "dataset": s.get("dataset"),
            "class": s.get("class"), "category": category_of(s),
            "truth_overall": s.get("label"), "truth_local": s.get("local_manipulation"),
        }
        for g in ("A", "C1", "C2", "D1"):
            rec = datasets[g]["records_by_id"].get(sid) if g in datasets else None
            row[f"{g}_verdict"] = rec.get("verdict") if rec else None
            row[f"{g}_local"] = rec.get("local_manipulation") if rec else None
            row[f"{g}_order"] = "→".join(normalize_tool(x) for x in (rec.get("executed_order") or [])) if rec else None
            row[f"{g}_expert_calls"] = rec.get("expert_calls") if rec else None
            row[f"{g}_turns"] = rec.get("model_turns") if rec else None
            row[f"{g}_bboxes"] = json.dumps(_coord_boxes(rec), ensure_ascii=False) if rec else None
            row[f"{g}_evidence_check"] = rec.get("evidence_check_status") if rec else None
            row[f"{g}_format_retries"] = rec.get("format_retries") if rec else None
            row[f"{g}_truncated_calls"] = rec.get("truncated_calls") if rec else None
            row[f"{g}_verdict_validation_failed"] = rec.get("verdict_validation_failed") if rec else None
            row[f"{g}_halting_reason"] = rec.get("halting_reason") if rec else None
            row[f"{g}_synthesis_status"] = rec.get("synthesis_status") if rec else None
            row[f"{g}_elapsed_s"] = rec.get("elapsed_s") if rec else None
            iou = _bbox_iou_for(rec, s) if rec else None
            row[f"{g}_bbox_iou"] = iou["iou_bbox"] if iou else None
            row[f"{g}_mask_iou"] = iou["iou_mask"] if iou else None
            row[f"{g}_loc_hit"] = iou["hit"] if iou else None
            adopt = _local_adoption(rec, s, datasets[g]["traces"].get(sid) or {}) if rec and g in datasets else None
            row[f"{g}_local_expert_measured"] = adopt["local_expert_measured"] if adopt else None
            row[f"{g}_sufficient_not_adopted"] = adopt["sufficient_but_not_adopted"] if adopt else None
        # D2 status for D2 subset
        if "D2" in datasets and sid in datasets["D2"]["records_by_id"]:
            rec = datasets["D2"]["records_by_id"][sid]
            row["D2_verdict"] = rec.get("verdict")
            row["D2_local"] = rec.get("local_manipulation")
            row["D2_order"] = "→".join(normalize_tool(x) for x in (rec.get("executed_order") or []))
            row["D2_bboxes"] = json.dumps(_coord_boxes(rec), ensure_ascii=False)
            row["D2_synthesis_status"] = rec.get("synthesis_status")
        per_image.append(row)
    (OUT / "per_image.json").write_text(
        json.dumps(per_image, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8")
    _write_csv(OUT / "per_image.csv", per_image)
    # changed cases markdown + json focused on A-baseline and C/D
    changed_rows = []
    for pname, pdata in pairs.items():
        for c in pdata["changes"]:
            c2 = dict(c)
            c2["pair"] = pname
            changed_rows.append(c2)
    (OUT / "changed_cases.json").write_text(
        json.dumps(changed_rows, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8")
    # typical/full changed cases markdown
    CL = ["# §14.165 逐图差异与典型改判案例", "",
          "以下按对照对列出所有发生总体/局部/专家路径/bbox/证据异常的样本；详情见 changed_cases.json 与 summary.json。", ""]
    for pname, pdata in pairs.items():
        s = pdata["summary"]; ex = pdata["extra_summary"]
        CL.append(f"## {pname}")
        CL.append("")
        CL.append(f"- 变更摘要: {json.dumps(s, ensure_ascii=False)}")
        CL.append(f"- 专题摘要: {json.dumps(ex, ensure_ascii=False)}")
        CL.append("")
        CL.append("| sample | truth | a→b verdict/local | order change | bbox change | evidence/issues | first divergence call/turn |")
        CL.append("|---|---|---|---|---|---|---|")
        for c in pdata["changes"][:200]:
            fd = c.get("first_divergence") or {}
            issue = []
            if str(c.get("a_evidence_check")) != "pass" or str(c.get("b_evidence_check")) != "pass":
                issue.append(f"ev {c.get('a_evidence_check')}/{c.get('b_evidence_check')}")
            freq = []
            if int(c.get("a_turns") or 0) != int(c.get("b_turns") or 0):
                freq.append(f"turns {c.get('a_turns')}/{c.get('b_turns')}")
            CL.append(
                f"| `{c.get('sample_id')}` | {c.get('truth_overall')}/{c.get('truth_local')} | "
                f"{c.get('a_verdict')}/{c.get('a_local')} → {c.get('b_verdict')}/{c.get('b_local')} | "
                f"{'Y' if c.get('expert_order_changed') else 'N'} ({c.get('a_order')}→{c.get('b_order')}) | "
                f"{'Y' if c.get('bbox_changed') else 'N'} | {','.join(issue + freq) or '—'} | "
                f"{fd.get('first_diff_call_index')}/{fd.get('a_turn')} |")
        CL.append("")
    (OUT / "changed_cases.md").write_text("\n".join(CL) + "\n", encoding="utf-8")
    # report markdown
    L = []
    A = L.append
    A("# §14.165 新版 vLLM 深判60图三组对照报告")
    A("")
    A(f"- generated_at: {payload['generated_at']}")
    A(f"- groups present: {list(datasets.keys())}")
    A("- A=Transformers原始串行（30+30）；C1/C2=vLLM0.35 c4+Prefix Cache开 BI off 两次独立 fresh server 30+30；"
      "D1=vLLM0.35 c4+Prefix Cache开 BI on fresh server 30+30；D2=D1同配置固定12张代表样本逆序提交一次。")
    A("- 固定60图清单：§14.161 `samples_60.json`（5数据集各12；真实未编辑24、整图生成18、真实底图编辑12、AI生成底图编辑6；"
      "总体Real24/Fake36、局部Tampered18/Not tampered42）；D2清单 `d2_manifest.json`（12张，逆序，覆盖41587/67476/51724/62b0/Glide）。")
    A("- 环境：正式环境 Python3.12.3 torch2.5.1+cu124 transformers5.14.0（A）；"
      "独立 `/root/autodl-tmp/vllm_env_14164` vLLM0.35.0 torch2.14.0+cu130 transformers5.25.1（C/D）；"
      "模型 Qwen3-VL-8B-Instruct 0c351dd0 BF16 greedy temperature0 non-thinking，调查2048/synthesis1024；"
      "同一专家缓存 baseline60 cache + probe_cache sha `b539b2a223e695a6`；未处理AD-1、未迁入§14.145–155、未做200/SFT/不合main。")
    A("")
    A("## 1. 核心表1：鉴伪效果横向对照（A、C1、C2、C均值、D1）")
    A("")
    h1 = ["group", "overall正确", "Acc", "BalAcc", "Prec", "Recall", "F1", "真图误报", "假→真",
          "真图弃权", "假图弃权", "总体弃权率", "local正确", "localAcc", "localPrec", "localRecall",
          "localF1", "编辑检出/18", "未编辑局部FP/42", "编辑弃权率", "未编辑弃权率",
          "局部测量覆盖", "已测正确率", "joint正确", "bbox IoU", "mask IoU", "bbox hit",
          "Tampered定位bbox", "Tampered定位hit", "Uncertain保留框n/有框n/bbox"]
    A("| " + " | ".join(h1) + " |")
    A("|" + "---|" * len(h1))
    for r in table1:
        A("| " + " | ".join(str(r.get(k)) for k in [
            "group", "overall_correct", "overall_accuracy", "overall_balanced_accuracy",
            "overall_precision", "overall_recall", "overall_f1", "real_false_positive",
            "fake_missed_to_real", "real_abstain", "fake_abstain", "overall_abstain_rate",
            "local_correct", "local_accuracy", "local_precision", "local_recall",
            "local_f1", "local_tp_tampered", "local_fp_unedited",
            "local_edited_abstain_rate", "local_unedited_abstain_rate",
            "local_measure_coverage", "local_accuracy_among_measured",
            "both_correct", "iou_bbox", "iou_mask", "bbox_hit_rate",
            "tampered_loc_bbox", "tampered_loc_hit",
        ]) + f" | {r.get('uncertain_retained_n')}/{r.get('uncertain_retained_with_region_n')}/{r.get('uncertain_retained_bbox')} |")
    A("")
    A("### 1.2 数据集与四类真值分别表现")
    A("")
    for g in ("A", "C1", "C2", "C_mean", "D1"):
        if g == "C_mean":
            if not ("C1" in metrics and "C2" in metrics):
                continue
            subs1 = metrics["C1"]["accuracy"]["subsets"]
            subs2 = metrics["C2"]["accuracy"]["subsets"]
        elif g not in metrics:
            continue
        else:
            subs = metrics[g]["accuracy"]["subsets"]
        A(f"#### {g}")
        A("")
        A("| subset | n | overall正确/率 | local正确/率 | joint正确/率 | local TP/FN/FP/TN |")
        A("|---|---:|---|---|---|---|")
        for key in DATASETS + [c for c, _ in CATEGORIES]:
            if g == "C_mean":
                if key not in subs1 or key not in subs2:
                    continue
                x1, x2 = subs1[key], subs2[key]
                def av(k):
                    return _avg2(x1.get(k), x2.get(k))
                nval = x1.get("n")
                oc, oa = av("overall_correct"), av("overall_accuracy")
                lc, la = av("local_correct"), av("local_accuracy")
                bc, ba = av("both_correct"), av("both_correct_rate")
                tp, fn, fp, tn = av("local_tp"), av("local_fn"), av("local_fp"), av("local_tn")
            else:
                if key not in subs:
                    continue
                x = subs[key]
                nval = x.get("n")
                oc, oa = x.get("overall_correct"), x.get("overall_accuracy")
                lc, la = x.get("local_correct"), x.get("local_accuracy")
                bc, ba = x.get("both_correct"), x.get("both_correct_rate")
                tp, fn, fp, tn = x.get("local_tp"), x.get("local_fn"), x.get("local_fp"), x.get("local_tn")
            A(f"| {key} | {nval} | {oc}/{oa} | {lc}/{la} | {bc}/{ba} | "
              f"TP{tp}/FN{fn}/FP{fp}/TN{tn} |")
        A("")
    A("### 1.3 空间定位分开统计（沿用§14.161口径）")
    A("")
    A("| group | 所有编辑bbox IoU/mask/hit | 判Tampered定位bbox/mask/hit | 判Uncertain保留框：n/有框n/bbox/mask | 未编辑Uncertain保留框样本数 |")
    A("|---|---|---|---|---|")
    for g in ("A", "C1", "C2", "D1"):
        if g not in metrics:
            continue
        sp = metrics[g]["accuracy"]["spatial"]
        ut = sp.get("true_tampered_localization") or {}
        uu = sp.get("uncertain_retained_edited") or {}
        A(f"| {g} | {sp.get('unified_all_edited_iou_bbox_mean_zero_imputed')}/"
          f"{sp.get('unified_all_edited_iou_mask_mean_zero_imputed')}/"
          f"{sp.get('unified_all_edited_bbox_hit_rate')} | "
          f"{ut.get('iou_bbox_mean_zero_imputed')}/{ut.get('iou_mask_mean_zero_imputed')}/{ut.get('bbox_hit_rate')} | "
          f"{uu.get('n')}/{uu.get('with_region_n')}/{uu.get('iou_bbox_mean_zero_imputed')}/{uu.get('iou_mask_mean_zero_imputed')} | "
          f"{sp.get('unedited_uncertain_with_retained_regions_n')} |")
    A("")
    A("- 口径说明：Uncertain保留候选框在模型原始 verdict JSON 中均为 `suspicious_regions: []`（已抽查C2 Glide trace与逐记录校验，不是解析丢弃），因此各轮 Uncertain 保留框 n 与有框 n 均为0。")
    unmeasured_rows = []
    for g in ("A", "C1", "C2", "D1"):
        if g not in metrics:
            continue
        for sid, info in (metrics[g]["accuracy"].get("per_local") or {}).items():
            if not info.get("local_measured"):
                unmeasured_rows.append((g, sid, info.get("executed_order"), info.get("local")))
    A(f"- 局部测量覆盖例外: {json.dumps(unmeasured_rows, ensure_ascii=False) or '无'}（未测局部专家的样本仍按模型输出计入local正确率，因此同时单列已测正确率与覆盖率）。")
    vvf_rows = []
    for g in ("A", "C1", "C2", "D1", "D2"):
        if g not in metrics:
            continue
        for r in datasets[g]["records"]:
            if r.get("verdict_validation_failed") or r.get("synthesis_status") != "completed":
                vvf_rows.append({"group": g, "sample_id": r["sample_id"],
                                 "verdict": r.get("verdict"),
                                 "local": r.get("local_manipulation"),
                                 "verdict_validation_failed": r.get("verdict_validation_failed"),
                                 "synthesis_status": r.get("synthesis_status"),
                                 "failure_reason": r.get("synthesis_failure_reason")})
    A(f"- verdict/synthesis异常: {json.dumps(vvf_rows, ensure_ascii=False)}")
    A("")
    A("### 1.4 专家调用、LAST CHECK、格式/证据/结案行为")
    A("")
    A("| group | calls probe/trufor/pim | 首调(probe/trufor/pim) | 单/双/三专家集合比例 | exact调用数1/2/3比例 | PIM首调/复核(后TruFor)/总 | LAST CHECK样本/次数/补测样本 | 均轮次 | 格式重试/截断/重复/结构修复 | 证据非pass行 | evidence kinds | vvf/标签不一致/budget | synthesis完成/跳过 |")
    A("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for g in ("A", "C1", "C2", "D1", "D2"):
        if g not in metrics:
            continue
        b = metrics[g]["behavior"]; n = metrics[g]["n_samples"]
        tc = b.get("tool_calls") or {}
        fc = b.get("first_tool_counts") or {}
        A(f"| {g} | {tc.get('probe')}/{tc.get('trufor')}/{tc.get('pim')} | "
          f"{fc.get('probe')}/{fc.get('trufor')}/{fc.get('pim')} | "
          f"{b.get('distinct_expert_1_n')}/{b.get('distinct_expert_2_n')}/{b.get('distinct_expert_3_n')} | "
          f"{b.get('exact_call_count_1_n')}/{b.get('exact_call_count_2_n')}/{b.get('exact_call_count_3_n')} | "
          f"{b.get('pim_first_n')}/{b.get('pim_after_trufor_n')}/{b.get('pim_total_calls')} | "
          f"{b.get('last_check_samples_n')}/{b.get('last_check_total_checks')}/{b.get('last_check_followup_samples_n')} | "
          f"{b.get('model_turns_mean')} | "
          f"{b.get('format_retries_total')}/{b.get('truncated_calls_total')}/{b.get('repetition_degenerate_calls')}/{b.get('repairs_n')} | "
          f"{b.get('evidence_nonpass_sessions')}/{b.get('evidence_findings_rows')} | "
          f"{b.get('evidence_finding_kind_counts')} | "
          f"{b.get('verdict_validation_failed_n')}/{b.get('final_label_inconsistent_n')}/{b.get('budget_exhausted_n')} | "
          f"{b.get('synthesis_completed_n')}/{b.get('synthesis_status_counts')} |")
    A("")
    A("#### 1.4.1 局部证据采纳审计（仅局部真值Tampered 18张）")
    A("")
    A("| group | 已测局部专家 | 采纳Tampered | 已测未采纳 | 证据充分未采纳 | 有强候选 | 双专家同区 | 充分未采纳样本 |")
    A("|---|---:|---:|---:|---:|---:|---:|---|")
    for g in ("A", "C1", "C2", "D1"):
        if g not in metrics:
            continue
        ad = metrics[g]["behavior"].get("local_adoption_audit") or {}
        A(f"| {g} | {ad.get('local_expert_measured_n')} | {ad.get('local_adopted_tampered_n')} | "
          f"{ad.get('measured_but_not_adopted_n')} | {ad.get('sufficient_but_not_adopted_n')} | "
          f"{ad.get('strong_candidate_present_n')} | {ad.get('two_local_experts_same_region_n')} | "
          f"{json.dumps(ad.get('sufficient_not_adopted_samples'), ensure_ascii=False)} |")
    A("")
    A("## 2. 核心表2：推理稳定性对照")
    A("")
    A("| pair | n | 标签一致(总/局/联合) | 首调 | 完整路径 | 轮次 | bbox | 原始文本 | 生成token | synthesis内容 | synthesis状态 | 差异样本数 | 首分歧turn分布 |")
    A("|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    for r in table2:
        A(f"| {r['pair']} | {r['n']} | {r['overall_label_equal']}/{r['local_label_equal']}/{r['joint_label_equal']} | "
          f"{r['first_expert_equal']} | {r['full_call_path_equal']} | {r['model_turns_equal']} | "
          f"{r['bbox_equal']} | {r['raw_text_equal']} | {r['generated_token_equal']} | "
          f"{r['synthesis_content_equal']} | {r['synthesis_status_equal']} | {r['sensitive_n']} | "
          f"{r.get('first_divergence_turn_counts')} |")
    A("")
    A("### 2.1 C1/C2与D1/D2详细一致性")
    A("")
    for key, val in stability.items():
        s = val["summary"]
        A(f"- **{key}**: overall {s['overall_label_equal']}/{s['n']} ({s['overall_label_equal_rate']}), "
          f"local {s['local_label_equal']}/{s['n']} ({s['local_label_equal_rate']}), "
          f"joint {s['joint_label_equal']}/{s['n']} ({s['joint_label_equal_rate']}), "
          f"first {s['first_expert_equal']}/{s['n']}, path {s['full_call_path_equal']}/{s['n']}, "
          f"turns {s['model_turns_equal']}/{s['n']}, bbox {s['bbox_equal']}/{s['n']}, "
          f"raw {s['raw_text_equal']}/{s['n']}, tokens {s['generated_token_equal']}/{s['n']}, "
          f"synthesis content {s['synthesis_content_equal']}/{s['n']}, synthesis status {s['synthesis_status_equal']}/{s['n']}; "
          f"差异样本数 {s['samples_with_any_difference_n']}; 首分歧turn {s['first_divergence_turn_counts']}; "
          f"首分歧call {s['first_divergence_call_index_counts']}")
        A(f"  - evidence状态一致 {s.get('evidence_check_status_equal')}/{s['n']}, "
          f"halting一致 {s.get('halting_reason_equal')}/{s['n']}")
        if s.get("sensitive_samples"):
            A(f"  - 敏感样本前20: {json.dumps(s['sensitive_samples'][:20], ensure_ascii=False)}")
    for key, val in stability_overlap12.items():
        s = val["summary"]
        A(f"- **重叠12张({key})**: overall {s['overall_label_equal']}/{s['n']} ({s['overall_label_equal_rate']}), "
          f"local {s['local_label_equal']}/{s['n']} ({s['local_label_equal_rate']}), "
          f"joint {s['joint_label_equal']}/{s['n']} ({s['joint_label_equal_rate']}), "
          f"first {s['first_expert_equal']}/{s['n']}, path {s['full_call_path_equal']}/{s['n']}, "
          f"turns {s['model_turns_equal']}/{s['n']}, bbox {s['bbox_equal']}/{s['n']}, "
          f"raw {s['raw_text_equal']}/{s['n']}, tokens {s['generated_token_equal']}/{s['n']}, "
          f"syn_content {s['synthesis_content_equal']}/{s['n']}, syn_status {s['synthesis_status_equal']}/{s['n']}; "
          f"首分歧turn {s['first_divergence_turn_counts']}")
    if cross14164:
        A(f"- **跨§14.164 D1复现检查**: n={cross14164.get('n')}, equal_counts="
          f"{json.dumps(cross14164.get('equal_counts'), ensure_ascii=False)}")
        A(f"  - note: {cross14164.get('note')}")
    A("")
    A("## 3. 核心表3：速度、资源占用及200/1000图估算")
    A("")
    A("| group | 总墙钟s | 冷启动s | 批处理墙钟s | 图/h(总/批) | 单图摊销总/批s | 会话延迟均值/P50/P95/max(调整后)s | 输入/输出tokens | TTFT mean/P50/P95 s | prefill tok/s近似 | decode tok/s(agg/mean call) | Prefix命中(server/client) | GPU util mean/max | GPU峰值MB | KV cache max% | 最大并发请求/会话/均值 | 队列等待均值s | 抢占delta | synthesis耗时s | 相对A总墙钟/批墙钟加速 | 200图min/1000图min(总墙钟per-image外推) |")
    A("|---|---:|---:|---:|---|---:|---|---:|---|---:|---|---|---:|---:|---|---:|---:|---:|---:|---:|---|")
    for r in table3:
        A(f"| {r['group']} | {r.get('total_wall_s')} | {r.get('cold_start_s')} | {r.get('batch_wall_s')} | "
          f"{r.get('images_per_hour_total_wall')}/{r.get('images_per_hour_batch_wall')} | "
          f"{r.get('amortized_total_wall_s_per_image')}/{r.get('amortized_batch_wall_s_per_image')} | "
          f"{r.get('session_latency_adjusted_mean_s')}/{r.get('session_latency_adjusted_p50_s')}/"
          f"{r.get('session_latency_adjusted_p95_s')}/{r.get('session_latency_adjusted_max_s')} | "
          f"{r.get('total_input_tokens')}/{r.get('total_output_tokens')} | "
          f"{r.get('ttft_mean_s')}/{r.get('ttft_p50_s')}/{r.get('ttft_p95_s')} | "
          f"{r.get('aggregate_prefill_tokens_per_s_approx')} | "
          f"{r.get('aggregate_decode_tokens_per_s')}/{r.get('decode_tokens_per_s_mean_call')} | "
          f"{r.get('prefix_cache_hit_ratio_server')}/{r.get('prefix_cache_hit_ratio_client')} | "
          f"{r.get('gpu_util_mean')}/{r.get('gpu_util_max')} | {r.get('gpu_mem_used_mb_max')} | "
          f"{r.get('kv_cache_usage_perc_max')} | "
          f"{r.get('scheduler_max_concurrent_requests')}/{r.get('scheduler_max_concurrent_sessions')}/{r.get('scheduler_time_weighted_mean_requests')} | "
          f"{r.get('server_queue_time_mean_s')} | {r.get('preemptions_delta')} | "
          f"{r.get('synthesis_elapsed_total_s_sum')} | "
          f"{r.get('speedup_total_wall_vs_A')}/{r.get('speedup_batch_wall_vs_A')} | "
          f"{r.get('est_200_images_minutes_total_wall')}/{r.get('est_1000_images_minutes_total_wall')} |")
    A("")
    A("- 口径：adjusted会话延迟对A扣除每批一次性model_load_s（9.165s×2），raw值也保存在core_table3_performance.csv/json；C/D的elapsed包含vLLM排队/批处理，不做扣除。总墙钟含服务冷启动（A为两个子进程含模型加载）；批量墙钟不含冷启动。")
    A("")
    A("#### 3.1 稳态单次启动模型估算（与按60图总墙钟外推并列）")
    A("")
    A("| group | 单图稳态s | 启动开销s | 200图min | 1000图min | 200图h | 1000图h |")
    A("|---|---:|---:|---:|---:|---:|---:|")
    for r in table3:
        g = r["group"]
        if g == "C_mean":
            p1 = metrics["C1"]["performance"]; p2 = metrics["C2"]["performance"]
            start = _avg2(p1.get("cold_start_s"), p2.get("cold_start_s")) or 0.0
            per_img = _avg2(p1.get("amortized_batch_wall_s_per_image"),
                            p2.get("amortized_batch_wall_s_per_image"))
        else:
            pf = metrics[g]["performance"]
            per_img = pf.get("amortized_batch_wall_s_per_image")
            if g == "A":
                mls = pf.get("model_load_s_per_batch") or []
                load_one = mls[0]["model_load_s"] if mls and mls[0].get("model_load_s") else 0.0
                load_sum = pf.get("model_load_s_sum") or 0.0
                start = load_one
                if per_img is not None:
                    per_img = rnd((pf.get("batch_wall_s") - load_sum) / 60.0, 4)
            else:
                start = pf.get("cold_start_s") or 0.0
        if per_img is None:
            continue
        e200 = start + 200.0 * per_img
        e1000 = start + 1000.0 * per_img
        A(f"| {g} | {per_img} | {rnd(start,3)} | {rnd(e200/60.0,2)} | {rnd(e1000/60.0,2)} | "
          f"{rnd(e200/3600.0,3)} | {rnd(e1000/3600.0,3)} |")
    A("")
    A("- 估算说明：A按单进程模型加载一次9.165s + 200/1000×稳态单图（扣除本轮两批共18.33s加载）；C/D按单次服务冷启动均值 + N×批墙钟均摊单图；未计外部排队/失败重试/输出长度波动。")
    A("")
    A(f"- BI on相对C性能分解: `{json.dumps(overhead, ensure_ascii=False)}`")
    A("")
    A("## 4. 输入/证据一致性、AD-1复查与历史参照")
    A("")
    A(f"- 输入/证据一致性: first_prompt_sha_equal={input_consistency.get('first_prompt_sha_equal')}/{input_consistency.get('n')}, "
      f"first_input_stats_equal={input_consistency.get('first_input_stats_equal')}/{input_consistency.get('n')}, "
      f"evidence_chain_equal={input_consistency.get('evidence_chain_equal')}/{input_consistency.get('n')}; "
      f"D1_vs_D2={json.dumps(input_consistency.get('D1_vs_D2'), ensure_ascii=False)[:500]}; "
      f"证据链差异样本数={len(input_consistency.get('mismatches') or [])} (full list in summary.json)")
    A(f"- AD-1复查: misattributed_value finding总数={ad1['misattributed_value_findings_total']}, "
      f"AD-1 exact(eb016原签名) finding数={ad1['ad1_exact_signature_n']}; "
      f"同类misattributed_value唯一(组,样本)数={ad1.get('same_class_unique_sample_n')} "
      f"{json.dumps(ad1.get('same_class_unique_samples'), ensure_ascii=False)}; "
      f"eb016 edited证据检查状态={json.dumps(ad1.get('eb016_edited_evidence_status_by_group'), ensure_ascii=False)}; "
      f"findings={json.dumps(ad1.get('findings'), ensure_ascii=False)}")
    A(f"- AD-1结论: §14.164 eb016逗号分句误报原签名未复现；但同类misattributed_value检查器残留误报在C1出现2个样本"
      f"（SD15经修正pass_after_correction；mnw 0814初始+修正后均failed，最终标签Real/Not tampered未受影响、synthesis仍completed）。"
      f"其他类型证据检查发现与vvf/标签不一致也分别记录在1.4/1.4.1。")
    hist14161 = historical.get("14161") or {}
    hist14162 = historical.get("14162_pairwise") or {}
    A(f"- 历史§14.161参照(旧工程/0.13/c4+c6单轮，仅辅助): A={json.dumps(hist14161.get('A'), ensure_ascii=False)}, "
      f"B_vllm013_c4={json.dumps(hist14161.get('B_vllm013_c4'), ensure_ascii=False)}, "
      f"C_vllm013_c6={json.dumps(hist14161.get('C_vllm013_c6'), ensure_ascii=False)}")
    A(f"- 历史§14.162参照(旧工程/0.13/c4+PC/40图/B1-B3三轮，仅辅助): 三轮全一致率={json.dumps({k:v for k,v in (historical.get('14162') or {}).get('consistency',{}).items() if k.endswith('_label_consistent') or k.endswith('_order_consistent') or k.endswith('_bbox_consistent')}, ensure_ascii=False)}; "
      f"按当前两两口径重算旧B1-B3={json.dumps(hist14162, ensure_ascii=False)[:2500]}")
    A("")
    A("### 4.1 固定12张代表样本子集（D2清单，A/C1/C2/D1可比，另与§14.164同12张记录对照）")
    A("")
    A("| group | overall | local | joint | all-edited bbox/mask/hit | Tampered定位bbox/mask/hit |")
    A("|---|---:|---:|---:|---|---|")
    for g in ("A", "C1", "C2", "D1"):
        x = subset12_metrics.get(g)
        if not x:
            continue
        A(f"| {g} | {x['overall_correct']}/{x['n']} | {x['local_correct']}/{x['n']} | "
          f"{x['both_correct']}/{x['n']} | {x['iou_bbox']}/{x['iou_mask']}/{x['bbox_hit_rate']} | "
          f"{x['tampered_loc_bbox']}/{x['tampered_loc_mask']}/{x['tampered_loc_hit']} |")
    A("")
    A("- §14.164同12张旧轮参照：A_14163_serial overall 11/12, local 8/12, both 8/12, bbox/mask/hit 0.2743/0.255/0.6；"
      "D1-D4 overall 10/12, local 6/12, both 6/12, bbox/mask/hit 0.1423/0.1318/0.4（旧工程§14.163修复版本，与本次A/D1同12张结果逐项相同）。")
    A("")
    A("## 5. 逐对差异与归因")
    A("")
    A("- 归因说明：以下cause_tag_counts为启发式叠加标签（engineering/model/backend/run volatility），仅作线索，需结合逐图changed_cases.json与trace判断。")
    A("")
    for pname, pdata in pairs.items():
        s = pdata["summary"]
        ex = pdata["extra_summary"]
        extra = pdata.get("extra") or {}
        A(f"### {pname}")
        A(f"- 变更摘要: {json.dumps(s, ensure_ascii=False)}")
        A(f"- 归因/专题摘要: {json.dumps(ex, ensure_ascii=False)}")
        def ids(key):
            return [x.get("sample_id") for x in (extra.get(key) or [])]
        A(f"- 未编辑新增FP(B): {ids('new_unedited_fp_b')}")
        A(f"- 已测未采纳(B): {ids('measured_not_adopted_b')}; 证据充分未采纳(B): {ids('sufficient_not_adopted_b')}")
        A(f"- 定位框偏移/丢失(B): {[(x.get('sample_id'), x.get('a_iou',{}).get('iou_bbox'), x.get('b_iou',{}).get('iou_bbox')) for x in (extra.get('bbox_shift_or_loss_b') or [])]}")
        A(f"- 路径变化且标签变化: {[(x.get('sample_id'), x.get('a_order'), x.get('b_order'), x.get('a_verdict')+'/'+str(x.get('a_local')), x.get('b_verdict')+'/'+str(x.get('b_local'))) for x in (extra.get('expert_path_change_with_label_change') or [])]}")
        A(f"- 证据/格式/裁决异常关联样本: {[(x.get('sample_id'), x.get('issues')) for x in (extra.get('evidence_or_format_or_verdict_issue_cases') or [])]}")
        A("")
    A("## 6. 特别复查§14.164样本（41587/67476/51724/62b0/Glide）")
    A("")
    A("| sample | " + " | ".join(["A", "C1", "C2", "D1"] + (["D2"] if "D2" in datasets else [])) + " |")
    A("|---|" + "---|" * (4 + (1 if "D2" in datasets else 0)))
    for sid in SPECIAL_14164:
        s = next((x for x in all_samples if x["sample_id"] == sid), None)
        if not s:
            continue
        vals = []
        for g in ("A", "C1", "C2", "D1", "D2"):
            if g not in datasets or sid not in datasets[g]["records_by_id"]:
                if g != "D2":
                    vals.append("—")
                else:
                    vals.append("不在D2")
                continue
            rec = datasets[g]["records_by_id"][sid]
            vals.append(f"{rec.get('verdict')}/{rec.get('local_manipulation')} "
                        f"ev={rec.get('evidence_check_status')} "
                        f"rt={rec.get('format_retries')},tr={rec.get('truncated_calls')} "
                        f"syn={rec.get('synthesis_status')} order={'→'.join(normalize_tool(x) for x in (rec.get('executed_order') or []))}")
        A(f"| `{sid}` | " + " | ".join(vals) + " |")
    A("")
    A("## 7. 结论摘要与7问回答")
    A("")
    t1 = {r["group"]: r for r in table1}
    t3 = {r["group"]: r for r in table3}
    s_c12 = (stability.get("C1_vs_C2") or {}).get("summary", {})
    s_d12 = (stability.get("D1_vs_D2_reversed") or {}).get("summary", {})
    def fmt_row(r):
        return (f"overall {r.get('overall_correct')}/60 Acc={r.get('overall_accuracy')} "
                f"BalAcc={r.get('overall_balanced_accuracy')} P={r.get('overall_precision')} "
                f"R={r.get('overall_recall')} F1={r.get('overall_f1')}, "
                f"local {r.get('local_correct')}/60 Acc={r.get('local_accuracy')} "
                f"P={r.get('local_precision')} R={r.get('local_recall')} F1={r.get('local_f1')}, "
                f"both={r.get('both_correct')}, bbox/mask/hit={r.get('iou_bbox')}/{r.get('iou_mask')}/{r.get('bbox_hit_rate')}")
    A("1. **新版vLLM关闭BI是否兼顾加速与鉴伪效果？** 加速显著：C总墙钟相对A加速 "
      f"（C1 {t3['C1'].get('speedup_total_wall_vs_A')}×/C2 {t3['C2'].get('speedup_total_wall_vs_A')}×，"
      f"C均值 {t3['C_mean'].get('speedup_total_wall_vs_A')}×；批量墙钟 {t3['C_mean'].get('speedup_batch_wall_vs_A')}×）；"
      f"但鉴伪与可复现性未兼顾：A={fmt_row(t1['A'])}；C1={fmt_row(t1['C1'])}；C2={fmt_row(t1['C2'])}；"
      f"C均值={fmt_row(t1['C_mean'])}。C1/C2自身重复总体标签仅 {s_c12.get('overall_label_equal')}/60、局部 {s_c12.get('local_label_equal')}/60、联合 {s_c12.get('joint_label_equal')}/60，"
      f"原始文本/生成token {s_c12.get('raw_text_equal')}/60与{s_c12.get('generated_token_equal')}/60。结论：适合速度优先的开发试验，不足以作为正式科研评测配置。")
    A("2. **开启BI后§14.164完全可复现性是否保留？** 是。D1 vs D2逆序12/12在总体/局部/联合标签、首调、完整路径、轮次、bbox、原始文本、生成token、synthesis内容与状态、证据检查状态、halting上全部一致；"
      f"且§14.165 D1与本轮D1在相同12张上的raw/token/synthesis等 {cross14164.get('equal_counts',{}).get('raw_text_hash') if cross14164 else None}/12 一致（跨独立实验会话），确认BI on完全复现性保留。"
      "注：本轮按设计仅D2对12张重复逆序，未做D全60图第二次重复。")
    A("3. **BI后12图准确率下降/定位退化是否在60图持续？** 在60图上："
      f"D1 vs A overall {t1['D1'].get('overall_correct')} vs {t1['A'].get('overall_correct')}（仍下降8.3pp），"
      f"local {t1['D1'].get('local_correct')} vs {t1['A'].get('local_correct')}（持平，不持续退化），"
      f"joint {t1['D1'].get('both_correct')} vs {t1['A'].get('both_correct')}（下降），"
      f"全部编辑bbox/hit {t1['D1'].get('iou_bbox')}/{t1['D1'].get('bbox_hit_rate')} vs {t1['A'].get('iou_bbox')}/{t1['A'].get('bbox_hit_rate')}，"
      f"Tampered定位bbox/hit {t1['D1'].get('tampered_loc_bbox')}/{t1['D1'].get('tampered_loc_hit')} vs {t1['A'].get('tampered_loc_bbox')}/{t1['A'].get('tampered_loc_hit')}（定位退化仍在但幅度小于12张子集；12张子集指标与§14.164逐项复现：A overall/local/both=11/8/8, D1=10/6/6, bbox/hit 0.2743/0.6 vs 0.1423/0.4）。"
      "BI on在12张与60图上均存在相对A的固定输出偏移，且该偏移在D1/D2可完全复现。")
    A("4. **不同后端是否影响局部证据采纳/专家复核/报告质量？** 会改变模型输出轨迹与部分行为，但无证据显示后端损坏证据链或报告生成："
      "首prompt 60/60完全一致，输入/输出tokens量级相近（A/C1-D1输入约5.06-5.30M、输出约122-135k）；PIM调用 A/C1/C2/D1=4/5/7/7，单专家样本3/4/6/4，LAST CHECK样本56/57/57/57、次数122/129/130/122，证据检查非pass会话2/3/1/2，报告平均字数337.6/326.2/337.8/336.7；"
      "局部证据采纳审计（18张真编辑）：已测未采纳7/8/9/8，证据充分未采纳0/3/2/1（A无强证据漏采；C1/C2/D1各有强候选/双专家同区未采纳案例，如C1/D1 41587、C1 eb026、C2 columbia sub04）。"
      "Synthesis完成A59/60（Glide vvf）、C1/C2 60/60、D1 59/60（同一Glide vvf）；C2另有1张44747 authentic仅调用probe未测局部专家（局部测量覆盖率59/60），属模型结案行为而非解析丢失。")
    A("5. **哪种配置适合正式科研评测/日常开发批量实验？** 正式科研评测暂继续用A Transformers原始串行作为正式默认；vLLM BI on（D）是唯一具备完全可复现性的加速候选（1.76×总墙钟 / 1.79×批墙钟，200图约2.32-2.35h，1000图约11.55-11.76h），但存在相对A的固定输出偏移及总体/定位指标差异，需明确接受后再作为正式备选并锁定配置；C（BI off）虽达3.81×（200图约1.06-1.09h，1000图约5.3-5.4h），因运行间不稳定只适合日常开发/探索性批量筛选，不适合正式科研评测或需要逐结果复现的对照。"
      "本轮不切换正式默认配置。")
    A("6. **是否值得开展原200图扩大对照？** 有条件值得，但建议限定范围：优先做200图A与D（BI on）配对重复以量化固定偏移/统计不确定性（D可复现、单次只需约2.3h且可paired复算；A约4.1h）；C不必做全量多轮正式对照，最多保留小样本重复用于监测稳定性。若目标是尽快确定正式默认，仍需先决定是否接受D相对A的稳定偏移及处理AD-1同等证据检查残留；本轮不开展200图。")
    A("7. **当前加速实现及§14.163修复是否具备合并main条件（分别建议）？** "
      "(a) §14.163工程修复：具备带已知问题合并的条件——252次会话0推理失败/0服务异常，格式诊断/修复、重复退化、证据检查、解析去重等路径均运行并测试通过；但AD-1同类证据检查误报仍在C1复现（0814证据检查failed但标签未变），合并说明必须保留该已知问题并建议后续单独修复，若main要求零已知误报则先修复AD-1。"
      "(b) 加速实现（vLLM0.35独立环境、BI开关与运行脚本）：尚不具备替换正式默认并入main的条件；BI off不可复现，BI on存在固定后端偏移且比BI off慢2.16×，需更大样本/明确默认策略后再决定。本轮按指示不合main、不切换正式默认、不做200图/策略迁移/SFT，等待复核。")
    A("")
    (OUT / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    # compact core tables markdown
    with (OUT / "core_tables.md").open("w", encoding="utf-8") as fh:
        fh.write("# §14.165 三张核心汇总表\n\n## 表1 鉴伪效果\n\n")
        cols1 = ["group", "overall_correct", "overall_accuracy", "overall_balanced_accuracy",
                 "overall_precision", "overall_recall", "overall_f1", "real_false_positive",
                 "fake_missed_to_real", "real_abstain", "fake_abstain", "overall_abstain",
                 "overall_abstain_rate", "local_correct",
                 "local_accuracy", "local_precision", "local_recall", "local_f1",
                 "local_tp_tampered", "local_fp_unedited", "local_edited_abstain_rate",
                 "local_unedited_abstain_rate", "local_measure_coverage",
                 "local_accuracy_among_measured", "both_correct", "iou_bbox", "iou_mask",
                 "bbox_hit_rate", "tampered_loc_bbox", "tampered_loc_mask", "tampered_loc_hit",
                 "uncertain_retained_n", "uncertain_retained_with_region_n",
                 "uncertain_retained_bbox"]
        fh.write("| " + " | ".join(cols1) + " |\n|" + "---|" * len(cols1) + "\n")
        for r in table1:
            fh.write("| " + " | ".join(str(r.get(k)) for k in cols1) + " |\n")
        fh.write("\n## 表2 推理稳定性\n\n")
        cols2 = ["pair", "n", "overall_label_equal", "local_label_equal", "joint_label_equal",
                 "first_expert_equal", "full_call_path_equal", "model_turns_equal",
                 "bbox_equal", "raw_text_equal", "generated_token_equal",
                 "synthesis_content_equal", "synthesis_status_equal",
                 "evidence_check_status_equal", "halting_reason_equal"]
        fh.write("| " + " | ".join(cols2) + " |\n|" + "---|" * len(cols2) + "\n")
        for r in table2:
            fh.write("| " + " | ".join(str(r.get(k)) for k in cols2) + " |\n")
        fh.write("\n## 表3 速度、资源与200/1000图估算\n\n")
        cols3 = [k for k in table3[0].keys()]
        fh.write("| " + " | ".join(cols3) + " |\n|" + "---|" * len(cols3) + "\n")
        for r in table3:
            fh.write("| " + " | ".join(str(r.get(k)) for k in cols3) + " |\n")
    print(json.dumps({"out": str(OUT), "groups": list(datasets.keys()),
                      "table1_rows": len(table1), "table2_rows": len(table2),
                      "table3_rows": len(table3),
                      "ad1_misattributed_n": ad1["misattributed_value_findings_total"],
                      "ad1_exact_n": ad1["ad1_exact_signature_n"]},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
