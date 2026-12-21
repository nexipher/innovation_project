#!/usr/bin/env python3
"""§14.162 stability analysis for the fixed 40-image diagnostic manifest.

Inputs: §14.161 A/B/C records+traces (reference A0/B0/C0), §14.162 B1/B2/B3
fresh-server repeats, and (if present) factor runs under factor/.  Outputs:
per-round metrics (mean/range across B1-B3), per-image stability CSV/JSON,
first-divergence analysis, request-submission/scheduling summaries, input and
evidence consistency, 4-class stability classification, and volatile-sample
ranking.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from analyze_accel_14157 import score_accuracy  # noqa: E402
from analyze_accel_14158 import overall_metrics  # noqa: E402
from analyze_accel_14161 import _first_divergence, normalize_tool  # noqa: E402

EXP = ROOT / "sft_data/inference_acceleration_14162_20261221"
BASE_14161 = ROOT / "sft_data/inference_acceleration_14161_20261220"
OUT = EXP / "analysis/stability"

RUNS = [
    ("A0", "A", "14161_reference", ["A_serial/batch1", "A_serial/batch2"]),
    ("B0", "B", "14161_reference", ["B_vllm_c4/batch1", "B_vllm_c4/batch2"]),
    ("C0", "C", "14161_reference", ["C_vllm_c6/batch1", "C_vllm_c6/batch2"]),
    ("B1", "B", "14162_repeat", ["B1"]),
    ("B2", "B", "14162_repeat", ["B2"]),
    ("B3", "B", "14162_repeat", ["B3"]),
]


def _now():
    return datetime.now().isoformat(timespec="seconds")


def load_json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def load_jsonl(path):
    p = Path(path)
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


def rnd(v, nd=4):
    if v is None or isinstance(v, bool):
        return v
    if isinstance(v, int):
        return v
    return round(float(v), nd)


def _trace_path(rec):
    p = Path(rec.get("trace_path") or "")
    if p.is_absolute():
        return p
    return ROOT / p


def _trace(rec):
    if not rec:
        return {}
    p = _trace_path(rec)
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def _bbox_tuple(rec):
    out = []
    for x in (rec or {}).get("suspicious_regions") or []:
        if isinstance(x, dict) and isinstance(x.get("bbox"), list):
            out.append(tuple(x["bbox"]))
    return tuple(out)


def _order(rec):
    return tuple(normalize_tool(x) for x in (rec or {}).get("executed_order") or [])


def _record_signature(rec, trace):
    md = (trace or {}).get("metadata") or {}
    fv = (trace or {}).get("final_verdict") or {}
    lc = md.get("last_check_checks") or []
    return {
        "verdict": rec.get("verdict"),
        "local": rec.get("local_manipulation"),
        "order": list(_order(rec)),
        "first_tool": normalize_tool(rec.get("first_tool") or ""),
        "bboxes": [list(x) for x in _bbox_tuple(rec)],
        "expert_calls": rec.get("expert_calls"),
        "model_turns": rec.get("model_turns"),
        "model_call_attempts": rec.get("model_call_attempts"),
        "format_retries": rec.get("format_retries"),
        "truncated_calls": rec.get("truncated_calls"),
        "protocol_violations": rec.get("protocol_violations"),
        "halting_reason": rec.get("halting_reason"),
        "verdict_validation_failed": bool(rec.get("verdict_validation_failed")),
        "verdict_status": rec.get("verdict_status"),
        "evidence_check_status": rec.get("evidence_check_status"),
        "synthesis_status": rec.get("synthesis_status"),
        "synthesis_truncated": rec.get("synthesis_truncated"),
        "pim_called": "pim" in _order(rec),
        "pim_position": (list(_order(rec)).index("pim") + 1
                         if "pim" in _order(rec) else None),
        "last_check": bool(md.get("last_check")),
        "last_check_items": len(lc),
        "last_check_called_n": sum(1 for x in lc if x.get("after_check") == "called"),
        "last_check_unresolved_n": (
            len(rec.get("last_check_unresolved"))
            if isinstance(rec.get("last_check_unresolved"), list)
            else int(rec.get("last_check_unresolved") or 0)),
        "last_check_issues": sorted({str(i) for x in lc for i in (x.get("issues") or [])}),
        "elapsed_s": rnd(rec.get("elapsed_s"), 3),
        "input_tokens": rec.get("input_tokens"),
        "generated_tokens": rec.get("generated_tokens"),
        "synthesis_elapsed_s": rnd(rec.get("synthesis_elapsed_s"), 3),
        "synthesis_generated_tokens": rec.get("synthesis_generated_tokens"),
        "suspicious_regions": rec.get("suspicious_regions"),
        "report": rec.get("report"),
        "synthesis": rec.get("synthesis"),
    }


def _first_call_info(trace):
    md = (trace or {}).get("metadata") or {}
    mcs = md.get("model_calls") or []
    if not mcs:
        return None
    mc = mcs[0]
    return {
        "prompt_sha256": mc.get("prompt_sha256"),
        "input_stats": mc.get("input_stats") or {},
        "protocol_mode": mc.get("protocol_mode"),
        "prompt_sha_head": (mc.get("prompt_text") or "")[:80],
    }


def _evidence_signature(trace):
    """Numeric evidence values that should be identical across backends/runs."""
    out = {}
    for e in (trace or {}).get("evidence_chain") or []:
        src = e.get("source")
        if not src:
            continue
        cands = []
        for c in e.get("candidate_regions") or []:
            if not isinstance(c, dict):
                continue
            cands.append({
                "cid": c.get("candidate_id"),
                "bbox": c.get("bbox_normalized_1000"),
                "mean_response": c.get("mean_response"),
                "reliability": c.get("reliability"),
                "area_fraction": c.get("area_fraction"),
                "sources": sorted((c.get("per_source") or {}).keys()),
            })
        out[src] = {
            "evidence_id": e.get("evidence_id"),
            "raw_metric": e.get("raw_metric"),
            "support": e.get("support"),
            "threshold": e.get("threshold"),
            "candidates": cands,
            "anomaly_peak": e.get("anomaly_peak"),
            "high_response_fraction": e.get("high_response_fraction"),
            "region_summary": e.get("region_summary"),
        }
    return out


def _compare_evidences(a, b):
    """Compare same-tool evidence values only; presence diffs are tool-path.

    Returns (common_value_diffs, extra_sources_in_b, missing_sources_in_b).
    """
    diffs = []
    extra = sorted(set(b) - set(a))
    missing = sorted(set(a) - set(b))
    for src in sorted(set(a) & set(b)):
        x, y = a[src], b[src]
        for k in ("raw_metric", "support", "threshold", "anomaly_peak",
                  "high_response_fraction", "region_summary", "candidates"):
            if x.get(k) != y.get(k):
                diffs.append(f"{src}.{k}")
    return diffs, extra, missing


def _call_outputs(trace):
    mcs = ((trace or {}).get("metadata") or {}).get("model_calls") or []
    return [(m.get("raw_output") or "", bool(m.get("valid")), m.get("format_error"))
            for m in mcs]


def _outputs_equal(a, b):
    return _call_outputs(a) == _call_outputs(b)


def _pair_first_divergence(ta, tb):
    d = _first_divergence(ta, tb)
    # enrich with prompt/input/params of the first differing call and nearby text
    ma = ((ta or {}).get("metadata") or {}).get("model_calls") or []
    mb = ((tb or {}).get("metadata") or {}).get("model_calls") or []
    i = d.get("first_diff_call_index")
    if i is not None and i < len(ma):
        x = ma[i]
        gs = x.get("generation_stats") or {}
        d["a_generation_stats"] = {k: gs.get(k) for k in
                                   ("generated_tokens", "max_new_tokens", "truncated",
                                    "finish_reason", "last_token")}
        d["a_raw_len"] = len(x.get("raw_output") or "")
    if i is not None and i < len(mb):
        y = mb[i]
        gs = y.get("generation_stats") or {}
        d["b_generation_stats"] = {k: gs.get(k) for k in
                                   ("generated_tokens", "max_new_tokens", "truncated",
                                    "finish_reason", "last_token")}
        d["b_raw_len"] = len(y.get("raw_output") or "")
    if i is not None and i < len(ma) and i < len(mb):
        ra = ma[i].get("raw_output") or ""
        rb = mb[i].get("raw_output") or ""
        pos = d.get("first_diff_char")
        if pos is not None:
            lo = max(0, pos - 80)
            d["a_context_around_diff"] = ra[lo:pos + 120]
            d["b_context_around_diff"] = rb[lo:pos + 120]
    return d


def _parse_server_log(log_path: Path):
    """Parse vLLM engine stats lines for scheduling/KV/prefix information."""
    if not log_path.exists():
        return {"available": False, "stats_lines_n": 0}
    text = log_path.read_text(encoding="utf-8", errors="replace")
    pat = re.compile(
        r"Avg prompt throughput:\s*([0-9.]+)\s*tokens/s,\s*"
        r"Avg generation throughput:\s*([0-9.]+)\s*tokens/s,\s*"
        r"Running:\s*(\d+)\s*reqs,\s*Waiting:\s*(\d+)\s*reqs,\s*"
        r"GPU KV cache usage:\s*([0-9.]+)%,\s*Prefix cache hit rate:\s*([0-9.]+)%")
    rows = []
    for line in text.splitlines():
        m = pat.search(line)
        if m:
            rows.append({
                "prompt_tps": float(m.group(1)),
                "gen_tps": float(m.group(2)),
                "running": int(m.group(3)),
                "waiting": int(m.group(4)),
                "kv_pct": float(m.group(5)),
                "prefix_hit_rate_pct": float(m.group(6)),
            })
    errors = [ln for ln in text.splitlines() if re.search(
        r"\bERROR\b|Traceback|CUDA out of memory|OOM", ln)]
    preempt = [ln for ln in text.splitlines() if "preempt" in ln.lower()]
    return {
        "available": True,
        "stats_lines_n": len(rows),
        "running_max": max((x["running"] for x in rows), default=None),
        "running_mean": rnd(statistics.mean([x["running"] for x in rows]), 3) if rows else None,
        "waiting_max": max((x["waiting"] for x in rows), default=None),
        "waiting_mean": rnd(statistics.mean([x["waiting"] for x in rows]), 3) if rows else None,
        "kv_pct_max": max((x["kv_pct"] for x in rows), default=None),
        "kv_pct_mean": rnd(statistics.mean([x["kv_pct"] for x in rows]), 3) if rows else None,
        "prefix_hit_rate_last_pct": rows[-1]["prefix_hit_rate_pct"] if rows else None,
        "prefix_hit_rate_mean_pct": rnd(statistics.mean(
            [x["prefix_hit_rate_pct"] for x in rows]), 3) if rows else None,
        "prompt_tps_mean": rnd(statistics.mean([x["prompt_tps"] for x in rows]), 2) if rows else None,
        "gen_tps_mean": rnd(statistics.mean([x["gen_tps"] for x in rows]), 2) if rows else None,
        "error_lines_n": len(errors),
        "error_examples": errors[:3],
        "preemption_lines_n": len(preempt),
    }


def _prefix_stats(calls, group_meta):
    enabled = bool((group_meta or {}).get("enable_prefix_caching"))
    prompt_all = sum(int(c.get("input_tokens") or 0) for c in calls)
    reused_all = sum(int(c.get("vllm_cached_prompt_tokens") or 0) for c in calls)
    first = [c for c in calls if c.get("kind") == "investigation"
             and int(c.get("call_index") or 0) == 1 and int(c.get("attempt") or 0) == 0]
    nonfirst = [c for c in calls if c not in first]
    def agg(xs):
        p = sum(int(c.get("input_tokens") or 0) for c in xs)
        r = sum(int(c.get("vllm_cached_prompt_tokens") or 0) for c in xs)
        return {"calls_n": len(xs), "prompt_tokens": p, "cached_tokens": r,
                "hit_ratio": rnd(r / p, 6) if p else None}
    # Server counter delta from group_meta scrapes (before server ready, after batch)
    def metric_delta(meta, substr):
        vals = []
        for key in ("server_metrics_before", "server_metrics_after"):
            obj = (meta or {}).get(key) or {}
            metrics = obj.get("metrics") if isinstance(obj, dict) else None
            if not isinstance(metrics, dict):
                vals.append(None)
                continue
            hit = {k: v for k, v in metrics.items() if substr in k}
            vals.append(hit)
        if not vals[0] or not vals[1]:
            return None
        before, after = vals
        out = {}
        for k in sorted(set(before) | set(after)):
            b = before.get(k, 0.0)
            a = after.get(k, 0.0)
            out[k] = rnd(a - b, 3)
        return out
    return {
        "enabled": enabled,
        "all": agg(calls),
        "first_call": agg(first),
        "non_first_call": agg(nonfirst),
        "server_prefix_queries_delta": metric_delta(group_meta, "prefix_cache_queries_total"),
        "server_prefix_hits_delta": metric_delta(group_meta, "prefix_cache_hits_total"),
        "server_request_success_delta": metric_delta(group_meta, "request_success_total"),
        "server_preemption_delta": metric_delta(group_meta, "num_preemptions"),
    }


def _scheduler_summary(run_dir: Path, group_meta):
    events = load_jsonl(run_dir / "perf_calls.jsonl")
    submits = [e for e in events if e.get("schema") == "perf_vllm_submit_14162/1"]
    calls = [e for e in events if e.get("schema") == "perf_call_14156/1"]
    sess_events = [e for e in events if e.get("schema") == "perf_session_14156/1"]
    # Match calls (start/end) to submit events by session/kind/call_index/attempt
    by_key = {}
    for c in calls:
        key = (c.get("session_id"), c.get("kind"), int(c.get("call_index") or 0),
               int(c.get("attempt") or 0))
        by_key[key] = c
    seq = []
    unmatched = 0
    # interval overlap uses matched call [t_submit, end_t]
    intervals = []
    for c in calls:
        try:
            ts = float(c.get("t_submit") if c.get("t_submit") is not None else c.get("start_t"))
            te = float(c.get("end_t"))
        except Exception:  # noqa: BLE001
            continue
        intervals.append({"session_id": c.get("session_id"), "kind": c.get("kind"),
                          "call_index": c.get("call_index"), "attempt": c.get("attempt"),
                          "ts": ts, "te": te, "call": c})
    # active helpers
    def active_at(t, exclude_key=None):
        out = []
        for iv in intervals:
            k = (iv["session_id"], iv["kind"], int(iv["call_index"] or 0), int(iv["attempt"] or 0))
            if exclude_key is not None and k == exclude_key:
                continue
            if iv["ts"] <= t < iv["te"]:
                out.append(iv["session_id"])
        return sorted(set(out))
    for s in sorted(submits, key=lambda x: float(x.get("t_submit") or 0)):
        key = (s.get("session_id"), s.get("kind"), int(s.get("call_index") or 0),
               int(s.get("attempt") or 0))
        c = by_key.get(key)
        if c is None:
            unmatched += 1
        ts = float(s.get("t_submit") or 0)
        active = active_at(ts, exclude_key=key)
        seq.append({
            "session_id": s.get("session_id"), "kind": s.get("kind"),
            "call_index": s.get("call_index"), "attempt": s.get("attempt"),
            "protocol_mode": s.get("protocol_mode"),
            "t_submit": ts, "input_tokens": s.get("input_tokens"),
            "image_tokens": s.get("image_tokens"),
            "images_attached": s.get("images_attached"),
            "max_tokens": s.get("max_tokens"),
            "thread": s.get("thread"),
            "matched_call": c is not None,
            "cached_prompt_tokens": (c or {}).get("vllm_cached_prompt_tokens"),
            "cache_hit_ratio": (rnd(((c or {}).get("vllm_cached_prompt_tokens") or 0) /
                                     max(1, (c or {}).get("input_tokens") or 1), 4)
                                if c is not None else None),
            "ttft_s": rnd((c or {}).get("ttft_s"), 3),
            "call_elapsed_s": rnd((c or {}).get("elapsed_total_s"), 3),
            "request_start_t": rnd((c or {}).get("start_t"), 6),
            "request_end_t": rnd((c or {}).get("end_t"), 6),
            "generated_tokens": (c or {}).get("generated_tokens"),
            "finish_reason": (c or {}).get("vllm_finish_reason"),
            "active_sessions_at_submit": active,
            "active_n_at_submit": len(active),
        })
    # Add submission sequence numbers and relative time
    if seq:
        t0 = min(x["t_submit"] for x in seq)
        for i, x in enumerate(seq, 1):
            x["submit_seq"] = i
            x["t_rel_s"] = rnd(x["t_submit"] - t0, 3)
    # Sweep intervals for active request/session concurrency
    points = []
    for iv in intervals:
        points.append((iv["ts"], 1, iv["session_id"]))
        points.append((iv["te"], -1, iv["session_id"]))
    points.sort(key=lambda x: (x[0], x[1]))
    active_req = 0
    active_sessions = Counter()
    max_req = 0
    max_sess = 0
    hist_req = Counter()
    hist_sess = Counter()
    last_t = None
    area_req = 0.0
    area_sess = 0.0
    span = 0.0
    # time-weighted stats (measure only while at least one session/request active)
    for t, delta, sid in points:
        if last_t is not None and t > last_t:
            dt = t - last_t
            if active_req > 0 or sum(active_sessions.values()) > 0:
                area_req += active_req * dt
                area_sess += len(active_sessions) * dt
                span += dt
                hist_req[active_req] += dt
                hist_sess[len(active_sessions)] += dt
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
    # Session-level starts/ends and first-submit wave
    s_starts = sorted([e for e in sess_events if e.get("event") == "session_start"],
                      key=lambda x: x.get("t") or 0)
    s_ends = {e.get("session_id"): e for e in sess_events if e.get("event") == "session_end"}
    initial_wave = [x["session_id"] for x in s_starts[:4]]
    first_submits = sorted([x for x in seq if x["kind"] == "investigation"
                            and int(x["call_index"] or 0) == 1 and int(x["attempt"] or 0) == 0],
                           key=lambda x: x["t_submit"])
    wave_spread = (rnd(first_submits[min(3, len(first_submits)-1)]["t_submit"] - first_submits[0]["t_submit"], 3)
                   if len(first_submits) >= 2 else None)
    # Per-session request sequence summary
    per_session = defaultdict(list)
    for x in seq:
        per_session[x["session_id"]].append(x)
    sess_summary = []
    for sid, xs in sorted(per_session.items()):
        xs_sorted = sorted(xs, key=lambda x: x["t_submit"])
        sess_summary.append({
            "session_id": sid, "requests_n": len(xs_sorted),
            "first_submit_rel": xs_sorted[0]["t_rel_s"],
            "last_finish_rel": (rnd(max((x["request_end_t"] or 0) for x in xs_sorted
                                        if x["request_end_t"] is not None) - t0, 3)
                                if xs_sorted and t0 is not None else None),
            "calls": [f"{x['kind']}:{x['call_index']}.{x['attempt']}" for x in xs_sorted],
            "active_n_at_submit": [x["active_n_at_submit"] for x in xs_sorted],
        })
    return {
        "available": bool(seq),
        "submissions_n": len(seq),
        "calls_n": len(calls),
        "submit_events_unmatched_to_calls_n": unmatched,
        "matched_call_submit_t_mismatch_n": sum(
            1 for x in seq if x["matched_call"] and x["request_start_t"] is not None
            and False),  # t_submit is POST send; perf_call stores exact t_submit separately
        "max_concurrent_requests": max_req,
        "max_concurrent_sessions": max_sess,
        "time_weighted_mean_requests": rnd(area_req / span, 4) if span else None,
        "time_weighted_mean_sessions": rnd(area_sess / span, 4) if span else None,
        "active_requests_time_hist_s": {str(k): rnd(v, 2) for k, v in sorted(hist_req.items())},
        "active_sessions_time_hist_s": {str(k): rnd(v, 2) for k, v in sorted(hist_sess.items())},
        "requests_with_overlap_n": sum(1 for x in seq if x["active_n_at_submit"] > 0),
        "initial_wave_sessions": initial_wave,
        "first_investigation_submit_spread_top4_s": wave_spread,
        "per_session": sess_summary,
        "submission_sequence": seq,
    }


def round_metrics(records, samples):
    sa = score_accuracy(records, samples)
    om = overall_metrics(records, samples)
    n = len(samples)
    byid = {r["sample_id"]: r for r in records}
    # local P/R/F1 (recall used in §14.161 = TP/edited_n)
    tp = sa.get("local_detection_tp") or 0
    fp = sa.get("local_false_positive_fp") or 0
    edited_n = sa.get("edited_n") or 0
    prec = tp / (tp + fp) if (tp + fp) else None
    rec = tp / edited_n if edited_n else None
    f1 = (2 * prec * rec / (prec + rec)) if (prec is not None and rec is not None and (prec + rec) > 0) else None
    measured = sum(1 for s in samples
                   if set(_order(byid.get(s["sample_id"]) or {})) & {"trufor", "pim"})
    # call/behaviour metrics
    calls_total = sum(len(_order(r)) for r in records)
    pim_n = sum(1 for r in records if "pim" in _order(r))
    orders = Counter(tuple(_order(r)) for r in records)
    turns = [int(r.get("model_turns") or 0) for r in records]
    retries = sum(int(r.get("format_retries") or 0) for r in records)
    truncs = sum(int(r.get("truncated_calls") or 0) for r in records)
    retry_samples = sum(1 for r in records if (r.get("format_retries") or 0) > 0)
    trunc_samples = sum(1 for r in records if (r.get("truncated_calls") or 0) > 0)
    ev_counts = Counter(str(r.get("evidence_check_status")) for r in records)
    syn_counts = Counter(str(r.get("synthesis_status")) for r in records)
    vv = sum(1 for r in records if r.get("verdict_validation_failed"))
    budgets = sum(1 for r in records if "budget" in str(r.get("halting_reason") or "").lower())
    proto = sum(int(r.get("protocol_violations") or 0) for r in records)
    lc_samples = 0
    lc_checks = 0
    lc_called = 0
    for r in records:
        t = _trace(r)
        md = (t or {}).get("metadata") or {}
        c = md.get("last_check_checks") or []
        if md.get("last_check"):
            lc_samples += 1
        lc_checks += len(c)
        lc_called += sum(1 for x in c if x.get("after_check") == "called")
    elapsed = [float(r.get("elapsed_s") or 0) for r in records]
    gen_tok = sum(int(r.get("generated_tokens") or 0) for r in records)
    in_tok = sum(int(r.get("input_tokens") or 0) for r in records)
    syn_tok = sum(int(r.get("synthesis_generated_tokens") or 0) for r in records)
    syn_elapsed = [float(r.get("synthesis_elapsed_s") or 0) for r in records]
    return {
        "n": n,
        "overall_correct": sa.get("overall_correct"),
        "overall_accuracy": sa.get("overall_correct_rate"),
        "overall_abstain": sa.get("overall_abstain"),
        "overall_bal_acc": om.get("balanced_accuracy"),
        "overall_precision": om.get("precision"),
        "overall_recall": om.get("recall"),
        "overall_f1": om.get("f1"),
        "real_fp": om.get("real_false_positive"),
        "fake_missed_to_real": om.get("fake_missed_to_real"),
        "fake_abstain": om.get("fake_abstain"),
        "real_n": om.get("real_n"), "fake_n": om.get("fake_n"),
        "local_correct": sa.get("local_correct"),
        "local_accuracy": sa.get("local_correct_rate"),
        "local_precision": rnd(prec, 4),
        "local_recall_tp_over_edited": rnd(rec, 4),
        "local_f1": rnd(f1, 4),
        "edited_n": edited_n,
        "local_edited_tp": tp,
        "local_edited_fn_nottampered": sa.get("local_detection_fn"),
        "local_edited_uncertain": sa.get("local_abstain_edited"),
        "local_edited_fp": fp,
        "local_unedited_n": sa.get("unedited_n"),
        "local_unedited_uncertain": sa.get("local_abstain_unedited"),
        "local_both_correct": sa.get("both_correct"),
        "local_both_correct_rate": rnd(sa.get("both_correct") / n, 4) if n else None,
        "local_measure_coverage": rnd(measured / n, 4) if n else None,
        "local_accuracy_among_measured": rnd(
            sum(1 for s in samples if ((byid.get(s["sample_id"]) or {}).get("local_manipulation")
                                      == s.get("local_manipulation")))
            / measured, 4) if measured else None,
        "iou_bbox_zero_imputed": sa.get("iou_bbox_mean_zero_imputed"),
        "iou_mask_zero_imputed": sa.get("iou_mask_mean_zero_imputed"),
        "bbox_hit_rate": sa.get("iou_bbox_hit_rate"),
        "calls_total": calls_total,
        "calls_mean": rnd(calls_total / n, 4) if n else None,
        "pim_samples": pim_n,
        "order_counts": {"|".join(k) or "(none)": v for k, v in orders.items()},
        "turns_total": sum(turns),
        "turns_mean": rnd(statistics.mean(turns), 3) if turns else None,
        "last_check_samples": lc_samples,
        "last_check_items": lc_checks,
        "last_check_called": lc_called,
        "format_retries": retries,
        "format_retry_samples": retry_samples,
        "truncated_calls": truncs,
        "truncated_samples": trunc_samples,
        "verdict_validation_failed_samples": vv,
        "budget_exhausted_samples": budgets,
        "protocol_violations": proto,
        "evidence_check_counts": dict(ev_counts),
        "synthesis_status_counts": dict(syn_counts),
        "synthesis_completed_n": syn_counts.get("completed", 0),
        "elapsed_s_sum": rnd(sum(elapsed), 3),
        "elapsed_s_mean": rnd(statistics.mean(elapsed), 3) if elapsed else None,
        "elapsed_s_p50": rnd(statistics.median(elapsed), 3) if elapsed else None,
        "elapsed_s_max": rnd(max(elapsed), 3) if elapsed else None,
        "generated_tokens_sum": gen_tok,
        "input_tokens_sum": in_tok,
        "synthesis_tokens_sum": syn_tok,
        "synthesis_elapsed_s_sum": rnd(sum(syn_elapsed), 3),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", type=Path, default=EXP)
    ap.add_argument("--base-14161", type=Path, default=BASE_14161)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    exp = args.exp.resolve()
    outdir = args.out.resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "submissions").mkdir(exist_ok=True)
    manifest = load_json(exp / "diagnostic_manifest.json", {})
    samples = manifest["samples"]
    diag_ids = [s["sample_id"] for s in samples]
    diag_set = set(diag_ids)
    by_sample = {s["sample_id"]: s for s in samples}

    # ---- load every run ----
    runs = {}
    for rid, group, source, rels in RUNS:
        base = exp if source == "14162_repeat" else args.base_14161.resolve()
        recs = []
        dirs = []
        for rel in rels:
            d = base / rel
            if not d.exists():
                continue
            r = load_json(d / "records.json", []) or []
            if r:
                recs.extend(r)
                dirs.append(d)
        # factor runs if present (labels like V1P1 etc)
        filtered = [r for r in recs if r.get("sample_id") in diag_set]
        traces = {r["sample_id"]: _trace(r) for r in filtered}
        dir_first = dirs[0] if dirs else None
        group_meta = None
        run_meta = None
        if dir_first:
            if source == "14161_reference":
                # reference group meta in parent group dir
                group_meta = load_json(dir_first.parent / "group_meta.json", {})
                run_meta = load_json(dir_first / "run_meta.json", {})
            else:
                group_meta = load_json(dir_first / "group_meta.json", {})
                run_meta = load_json(dir_first / "run_meta.json", {})
        runs[rid] = {
            "run_id": rid, "group": group, "source": source,
            "dirs": dirs, "records_all_n": len(recs),
            "records": filtered, "by_id": {r["sample_id"]: r for r in filtered},
            "traces": traces, "group_meta": group_meta, "run_meta": run_meta,
            "present": bool(filtered),
        }
    # Also discover factor runs in exp/factor (for later report; ignored in B stability)
    factor_runs = []
    fdir = exp / "factor"
    if fdir.exists():
        for p in sorted(fdir.iterdir()):
            if p.is_dir() and (p / "records.json").exists():
                recs = [r for r in (load_json(p / "records.json", []) or []) if r.get("sample_id") in diag_set]
                if recs:
                    factor_runs.append({"name": p.name, "dir": p, "records": recs})

    # ---- round metrics ----
    rm = {}
    for rid, run in runs.items():
        if not run["present"]:
            rm[rid] = None
            continue
        order_ok = [r["sample_id"] for r in run["records"]] == diag_ids
        rmeta = round_metrics(run["records"], samples)
        rmeta.update({
            "run_id": rid, "group": run["group"], "source": run["source"],
            "records_order_matches_manifest": order_ok,
        })
        # timing/server/prefix/scheduler
        gm = run["group_meta"] or {}
        meta = run["run_meta"] or {}
        rmeta["config"] = {
            "concurrency": meta.get("concurrency") or gm.get("concurrency"),
            "seed": meta.get("seed", gm.get("seed")),
            "enable_prefix_caching": meta.get("enable_prefix_caching", gm.get("enable_prefix_caching")),
            "max_model_len": meta.get("max_model_len", gm.get("max_model_len")),
            "max_num_batched_tokens": meta.get("max_num_batched_tokens", gm.get("max_num_batched_tokens")),
            "max_num_seqs": meta.get("max_num_seqs", gm.get("max_num_seqs")),
            "mm_processor_cache_gb": meta.get("mm_processor_cache_gb", gm.get("mm_processor_cache_gb")),
            "gpu_memory_utilization": meta.get("gpu_memory_utilization", gm.get("gpu_memory_utilization")),
        }
        cold = gm.get("cold_start_s") or meta.get("server_startup_s")
        rmeta["timing"] = {
            "cold_start_s": cold,
            "service_wall_s": gm.get("service_wall_s"),
            "total_wall_s": gm.get("total_wall_s"),
            "batch_elapsed_s": gm.get("batch_elapsed_s") or meta.get("wall_elapsed_s"),
            "run_wall_s": meta.get("wall_elapsed_s"),
        }
        # load perf calls / submissions for B1-3 (or any dir with perf_calls)
        all_calls = []
        for d in run["dirs"]:
            evs = load_jsonl(d / "perf_calls.jsonl")
            all_calls.extend([e for e in evs if e.get("schema") == "perf_call_14156/1"])
        rmeta["perf"] = {
            "calls_n": len(all_calls),
            "generated_tokens_sum": sum(int(c.get("generated_tokens") or 0) for c in all_calls),
            "input_tokens_sum": sum(int(c.get("input_tokens") or 0) for c in all_calls),
            "ttft_s_mean": rnd(statistics.mean([float(c.get("ttft_s") or 0) for c in all_calls]), 3) if all_calls else None,
            "prompt_tokens_match_local_false_n": sum(
                1 for c in all_calls if c.get("prompt_tokens_match_local") is False),
        }
        if run["source"] in ("14162_repeat",) or (run["dirs"] and (run["dirs"][0] / "perf_calls.jsonl").exists()):
            d0 = run["dirs"][0] if run["dirs"] else None
            if d0:
                sched = _scheduler_summary(d0, gm)
                # write submissions CSV for B repeats
                if rid in ("B1", "B2", "B3") and sched.get("submission_sequence"):
                    with (outdir / "submissions" / f"{rid}_submissions.csv").open(
                            "w", newline="", encoding="utf-8") as fh:
                        fields = ["submit_seq", "t_rel_s", "session_id", "kind",
                                  "call_index", "attempt", "protocol_mode",
                                  "input_tokens", "image_tokens", "images_attached",
                                  "max_tokens", "matched_call", "cached_prompt_tokens",
                                  "cache_hit_ratio", "ttft_s", "call_elapsed_s",
                                  "generated_tokens", "finish_reason",
                                  "active_n_at_submit", "active_sessions_at_submit"]
                        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
                        w.writeheader()
                        for row in sched["submission_sequence"]:
                            rr = dict(row)
                            rr["active_sessions_at_submit"] = "|".join(
                                rr.get("active_sessions_at_submit") or [])
                            w.writerow(rr)
                    sched_out = {k: v for k, v in sched.items() if k != "submission_sequence"}
                    sched_out["submission_csv"] = str(
                        outdir / "submissions" / f"{rid}_submissions.csv").replace(str(ROOT) + "/", "")
                    rmeta["scheduler"] = sched_out
                else:
                    rmeta["scheduler"] = {k: v for k, v in sched.items()
                                          if k != "submission_sequence"}
                rmeta["prefix_cache"] = _prefix_stats(all_calls, gm)
                rmeta["server_log"] = _parse_server_log(
                    d0 / "vllm_server.log") if (d0 / "vllm_server.log").exists() else {}
        rm[rid] = rmeta

    # ---- cross-round consistency + per-image rows ----
    b_ids = [x for x in ("B1", "B2", "B3") if runs.get(x, {}).get("present")]
    b_all_ids = [x for x in ("B0", "B1", "B2", "B3") if runs.get(x, {}).get("present")]
    per_image = []
    for s in samples:
        sid = s["sample_id"]
        row = {
            "sample_id": sid, "dataset": s.get("dataset"),
            "label": s.get("label"),
            "local_truth": s.get("local_manipulation"),
            "diagnostic_reasons": "|".join(s.get("diagnostic_reasons") or []),
        }
        sigs = {}
        rec_presence = {}
        for rid in ("A0", "B0", "C0", "B1", "B2", "B3"):
            run = runs.get(rid) or {}
            rec = run.get("by_id", {}).get(sid)
            trace = run.get("traces", {}).get(sid)
            rec_presence[rid] = rec is not None
            if rec is None:
                row[f"{rid}_present"] = False
                continue
            sig = _record_signature(rec, trace)
            sigs[rid] = sig
            row[f"{rid}_present"] = True
            row[f"{rid}_verdict"] = sig["verdict"]
            row[f"{rid}_local"] = sig["local"]
            row[f"{rid}_order"] = ",".join(sig["order"])
            row[f"{rid}_bboxes"] = json.dumps(sig["bboxes"], ensure_ascii=False)
            row[f"{rid}_turns"] = sig["model_turns"]
            row[f"{rid}_retries"] = sig["format_retries"]
            row[f"{rid}_trunc"] = sig["truncated_calls"]
            row[f"{rid}_pim"] = sig["pim_called"]
            row[f"{rid}_evidence_check"] = sig["evidence_check_status"]
            row[f"{rid}_synthesis"] = sig["synthesis_status"]
            row[f"{rid}_elapsed_s"] = sig["elapsed_s"]
            row[f"{rid}_last_check_items"] = sig["last_check_items"]
        # correct flags
        truth_v, truth_l = s.get("label"), s.get("local_manipulation")
        for rid, sig in sigs.items():
            row[f"{rid}_overall_ok"] = sig["verdict"] == truth_v
            row[f"{rid}_local_ok"] = sig["local"] == truth_l
            row[f"{rid}_joint_ok"] = bool(sig["verdict"] == truth_v and sig["local"] == truth_l)
        # cross-B primary stats
        def uniq(field, ids):
            vals = [tuple(sigs[x][field]) if isinstance(sigs[x][field], list) else sigs[x][field]
                    for x in ids if x in sigs]
            return len(set(json.dumps(v, ensure_ascii=False, sort_keys=True)
                           if isinstance(v, list) else v for v in vals))
        def vals_of(field, ids):
            return [sigs[x][field] for x in ids if x in sigs]
        for label_ids, name in ((b_ids, "B13"), (b_all_ids, "B03")):
            if not label_ids:
                continue
            row[f"{name}_n"] = len(label_ids)
            row[f"{name}_verdict_distinct"] = uniq("verdict", label_ids)
            row[f"{name}_local_distinct"] = uniq("local", label_ids)
            row[f"{name}_label_distinct"] = len({
                (sigs[x]["verdict"], sigs[x]["local"]) for x in label_ids if x in sigs})
            row[f"{name}_order_distinct"] = uniq("order", label_ids)
            row[f"{name}_bbox_distinct"] = len({
                json.dumps(sigs[x]["bboxes"]) for x in label_ids if x in sigs})
            row[f"{name}_label_consistent"] = row[f"{name}_label_distinct"] == 1
            row[f"{name}_order_consistent"] = row[f"{name}_order_distinct"] == 1
            row[f"{name}_bbox_consistent"] = row[f"{name}_bbox_distinct"] == 1
            row[f"{name}_pim_distinct"] = len({sigs[x]["pim_called"] for x in label_ids if x in sigs})
            row[f"{name}_turns_values"] = "|".join(str(sigs[x]["model_turns"]) for x in label_ids if x in sigs)
            row[f"{name}_retries_values"] = "|".join(str(sigs[x]["format_retries"]) for x in label_ids if x in sigs)
            row[f"{name}_trunc_values"] = "|".join(str(sigs[x]["truncated_calls"]) for x in label_ids if x in sigs)
            row[f"{name}_evidence_values"] = "|".join(str(sigs[x]["evidence_check_status"]) for x in label_ids if x in sigs)
            row[f"{name}_synthesis_values"] = "|".join(str(sigs[x]["synthesis_status"]) for x in label_ids if x in sigs)
            row[f"{name}_orders"] = " ; ".join(">".join(sigs[x]["order"]) for x in label_ids if x in sigs)
            row[f"{name}_bboxes_values"] = " ; ".join(
                json.dumps(sigs[x]["bboxes"]) for x in label_ids if x in sigs)
            # labels if all correct / differs A
            if all(x in sigs for x in label_ids):
                pair = {(sigs[x]["verdict"], sigs[x]["local"]) for x in label_ids}
                row[f"{name}_stable_pair"] = list(next(iter(pair))) if len(pair) == 1 else None
                row[f"{name}_stable_overall_ok"] = all(sigs[x]["verdict"] == truth_v for x in label_ids)
                row[f"{name}_stable_local_ok"] = all(sigs[x]["local"] == truth_l for x in label_ids)
                row[f"{name}_stable_joint_ok"] = all(
                    sigs[x]["verdict"] == truth_v and sigs[x]["local"] == truth_l for x in label_ids)
                a = sigs.get("A0")
                if a is not None:
                    row[f"{name}_labels_differ_A0"] = any(
                        (sigs[x]["verdict"], sigs[x]["local"]) != (a["verdict"], a["local"])
                        for x in label_ids)
                    row[f"{name}_order_differs_A0"] = any(
                        sigs[x]["order"] != a["order"] for x in label_ids)
                    row[f"{name}_bbox_differs_A0"] = any(
                        sigs[x]["bboxes"] != a["bboxes"] for x in label_ids)
        # raw output equality/divergence across B
        raw_pairs = {}
        for pair in (("B0", "B1"), ("B1", "B2"), ("B1", "B3"), ("B2", "B3"),
                     ("A0", "B1"), ("A0", "C0"), ("B1", "C0")):
            ra, rb = runs.get(pair[0], {}).get("traces", {}).get(sid), runs.get(pair[1], {}).get("traces", {}).get(sid)
            if ra is not None and rb is not None and ra and rb:
                raw_pairs[f"{pair[0]}_vs_{pair[1]}"] = _pair_first_divergence(ra, rb)
        row["raw_pairs"] = raw_pairs
        # engineering events in B1-B3
        eng = []
        if b_ids:
            for rid in b_ids:
                sig = sigs.get(rid)
                if not sig:
                    eng.append(f"{rid}:missing_record")
                    continue
                if sig["truncated_calls"]:
                    eng.append(f"{rid}:truncated_calls={sig['truncated_calls']}")
                if sig["format_retries"]:
                    eng.append(f"{rid}:format_retries={sig['format_retries']}")
                if sig["verdict_validation_failed"]:
                    eng.append(f"{rid}:verdict_validation_failed")
                if sig["evidence_check_status"] not in ("pass", None):
                    eng.append(f"{rid}:evidence_check={sig['evidence_check_status']}")
                if sig["synthesis_status"] != "completed":
                    eng.append(f"{rid}:synthesis={sig['synthesis_status']}")
                if sig["protocol_violations"]:
                    eng.append(f"{rid}:protocol_violations={sig['protocol_violations']}")
                if "budget" in str(sig["halting_reason"] or "").lower():
                    eng.append(f"{rid}:budget_exhausted")
        row["B13_engineering_events"] = eng
        row["B13_engineering_event_n"] = len(eng)
        # volatility dimensions across B1-B3
        if b_ids and all(x in sigs for x in b_ids):
            vol = []
            if len({sigs[x]["verdict"] for x in b_ids}) > 1:
                vol.append("verdict")
            if len({sigs[x]["local"] for x in b_ids}) > 1:
                vol.append("local")
            if len({tuple(sigs[x]["order"]) for x in b_ids}) > 1:
                vol.append("order")
            if len({tuple(tuple(b) for b in sigs[x]["bboxes"]) for x in b_ids}) > 1:
                vol.append("bbox")
            if len({sigs[x]["model_turns"] for x in b_ids}) > 1:
                vol.append("turns")
            if len({sigs[x]["pim_called"] for x in b_ids}) > 1:
                vol.append("pim")
            if len({sigs[x]["format_retries"] for x in b_ids}) > 1:
                vol.append("format_retries")
            if len({sigs[x]["truncated_calls"] for x in b_ids}) > 1:
                vol.append("truncated_calls")
            if len({sigs[x]["evidence_check_status"] for x in b_ids}) > 1:
                vol.append("evidence_check")
            row["B13_volatility_dimensions"] = vol
            labels_stable = len({(sigs[x]["verdict"], sigs[x]["local"]) for x in b_ids}) == 1
            order_stable = len({tuple(sigs[x]["order"]) for x in b_ids}) == 1
            bbox_stable = len({tuple(tuple(b) for b in sigs[x]["bboxes"]) for x in b_ids}) == 1
            differs_a = bool(row.get("B13_labels_differ_A0"))
            joint_ok = bool(row.get("B13_stable_joint_ok"))
            if eng:
                cls = "engineering_anomaly"
            elif not labels_stable or not order_stable or not bbox_stable:
                cls = "volatile_between_runs"
            elif differs_a:
                cls = "stable_fixed_deviation_from_A"
            elif joint_ok:
                cls = "stable_correct"
            else:
                cls = "stable_wrong_same_as_A"
            row["stability_class"] = cls
            # separate pure label-outcome class for transparency
            if not labels_stable:
                row["label_outcome_class"] = "volatile_labels"
            elif joint_ok:
                row["label_outcome_class"] = "stable_correct"
            elif differs_a:
                row["label_outcome_class"] = "stable_fixed_deviation_from_A"
            else:
                row["label_outcome_class"] = "stable_wrong_same_as_A"
            # volatility score for selecting factor subset
            score = 0
            score += 12 if "verdict" in vol else 0
            score += 10 if "local" in vol else 0
            score += 6 if "order" in vol else 0
            score += 4 if "bbox" in vol else 0
            score += 4 if "pim" in vol else 0
            score += 3 if "turns" in vol else 0
            score += 3 if ("truncated_calls" in vol or "format_retries" in vol) else 0
            score += 3 if "evidence_check" in vol else 0
            score += 2 * len(eng)
            # include B0 historical disagreement as evidence of run-to-run instability
            if "B0" in sigs:
                score += 6 if sigs["B0"]["verdict"] != sigs[b_ids[0]]["verdict"] else 0
                score += 5 if sigs["B0"]["local"] != sigs[b_ids[0]]["local"] else 0
                score += 2 if sigs["B0"]["order"] != sigs[b_ids[0]]["order"] else 0
            row["volatility_score"] = score
        per_image.append(row)

    # ---- round summary mean/range across B1-B3 ----
    def flatten_metrics(rid):
        m = rm.get(rid)
        if not m:
            return {}
        out = {}
        for k, v in m.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                out[k] = v
        return out
    metric_keys = [
        "overall_correct", "overall_accuracy", "overall_abstain", "overall_bal_acc",
        "overall_precision", "overall_recall", "overall_f1", "real_fp",
        "fake_missed_to_real", "fake_abstain", "local_correct", "local_accuracy",
        "local_precision", "local_recall_tp_over_edited", "local_f1",
        "local_edited_tp", "local_edited_fn_nottampered", "local_edited_uncertain",
        "local_edited_fp", "local_unedited_uncertain", "local_both_correct",
        "local_both_correct_rate", "local_measure_coverage", "iou_bbox_zero_imputed",
        "iou_mask_zero_imputed", "bbox_hit_rate", "calls_total", "calls_mean",
        "pim_samples", "turns_total", "turns_mean", "last_check_samples",
        "last_check_items", "last_check_called", "format_retries",
        "format_retry_samples", "truncated_calls", "truncated_samples",
        "verdict_validation_failed_samples", "synthesis_completed_n",
        "elapsed_s_sum", "elapsed_s_mean", "elapsed_s_p50", "elapsed_s_max",
        "generated_tokens_sum", "input_tokens_sum", "synthesis_tokens_sum",
        "synthesis_elapsed_s_sum",
    ]
    metric_summary = {}
    for k in metric_keys:
        vals = [rm[x][k] for x in b_ids if rm.get(x) and rm[x].get(k) is not None]
        if vals:
            metric_summary[k] = {
                "rounds": [rnd(v, 4) for v in vals],
                "mean": rnd(statistics.mean(vals), 4),
                "min": rnd(min(vals), 4),
                "max": rnd(max(vals), 4),
                "range": rnd(max(vals) - min(vals), 4),
            }
        else:
            metric_summary[k] = None

    # ---- summary consistency ----
    class_counts = Counter(r.get("stability_class") for r in per_image)
    label_outcome_counts = Counter(r.get("label_outcome_class") for r in per_image)
    def rate(field, denom=None):
        xs = [r.get(field) for r in per_image if r.get(field) is not None]
        if not xs:
            return None
        return {"n": len(xs), "true_n": sum(1 for x in xs if x),
                "rate": rnd(sum(1 for x in xs if x) / len(xs), 4)}
    consistency = {
        "B13_label_consistent": rate("B13_label_consistent"),
        "B13_order_consistent": rate("B13_order_consistent"),
        "B13_bbox_consistent": rate("B13_bbox_consistent"),
        "B03_label_consistent": rate("B03_label_consistent"),
        "B03_order_consistent": rate("B03_order_consistent"),
        "B03_bbox_consistent": rate("B03_bbox_consistent"),
        "class_counts": dict(class_counts),
        "label_outcome_counts": dict(label_outcome_counts),
        "engineering_event_samples": sum(1 for r in per_image if r.get("B13_engineering_events")),
        "volatile_label_samples": sorted([r["sample_id"] for r in per_image
                                          if r.get("label_outcome_class") == "volatile_labels"]),
        "volatile_any_dimension_samples": sorted([r["sample_id"] for r in per_image
                                                  if r.get("B13_volatility_dimensions")]),
    }
    # --- raw output divergence summary ---
    pair_keys = sorted({k for r in per_image for k in (r.get("raw_pairs") or {})})
    pair_summary = {}
    for pk in pair_keys:
        items = [(r["sample_id"], r["raw_pairs"][pk]) for r in per_image
                 if pk in (r.get("raw_pairs") or {})]
        if not items:
            continue
        first_call_hist = Counter()
        equal_n = 0
        prompt_eq = Counter()
        for sid, d in items:
            fi = d.get("first_diff_call_index")
            if fi is None and d.get("all_raw_equal"):
                equal_n += 1
            else:
                first_call_hist[str(fi)] += 1
            if d.get("prompt_sha_equal") is not None:
                prompt_eq[str(d.get("prompt_sha_equal"))] += 1
        call0 = sum(v for k, v in first_call_hist.items() if k == "0")
        pair_summary[pk] = {
            "samples_n": len(items), "all_raw_equal_n": equal_n,
            "differ_n": len(items) - equal_n,
            "first_diff_call_hist": dict(first_call_hist),
            "first_diff_call0_n": call0,
            "prompt_sha_equal_counts": dict(prompt_eq),
        }
    # --- input & evidence consistency ---
    # First-call perf input hashes (input_ids/pixel/grid/mm token types)
    first_hashes = {}
    for rid in ("B0", "C0", "B1", "B2", "B3"):
        dlist = (runs.get(rid) or {}).get("dirs") or []
        if not dlist:
            continue
        for line in [x for d in dlist for x in load_jsonl(d / "perf_calls.jsonl")]:
            if (line.get("schema") == "perf_call_14156/1"
                    and line.get("kind") == "investigation"
                    and int(line.get("call_index") or 0) == 1
                    and int(line.get("attempt") or 0) == 0
                    and line.get("input_hashes")):
                first_hashes.setdefault(rid, {})[line.get("session_id")] = {
                    "input_tokens": line.get("input_tokens"),
                    "image_tokens": line.get("image_tokens"),
                    "images_attached": line.get("images_attached"),
                    "input_hashes": line.get("input_hashes"),
                }
    input_rows = []
    for s in samples:
        sid = s["sample_id"]
        a = _first_call_info(runs.get("A0", {}).get("traces", {}).get(sid))
        rec = {"sample_id": sid, "A0_present": a is not None}
        h0 = (first_hashes.get("B0") or {}).get(sid)
        rec["B0_first_call_hashes_present"] = h0 is not None
        for rid in ("C0", "B1", "B2", "B3"):
            hr = (first_hashes.get(rid) or {}).get(sid)
            if h0 is not None and hr is not None:
                rec[f"{rid}_first_call_input_hashes_equal_B0"] = (
                    hr.get("input_hashes") == h0.get("input_hashes")
                    and hr.get("input_tokens") == h0.get("input_tokens"))
                rec[f"{rid}_first_call_input_hashes_diff_fields"] = [
                    k for k in ("prompt_sha16", "input_ids_sha16",
                                "pixel_values_sha16", "image_grid_thw_sha16",
                                "mm_token_type_ids_sha16")
                    if (hr.get("input_hashes") or {}).get(k)
                    != (h0.get("input_hashes") or {}).get(k)]
        for rid in ("B0", "C0", "B1", "B2", "B3"):
            t = runs.get(rid, {}).get("traces", {}).get(sid)
            info = _first_call_info(t)
            rec[f"{rid}_present"] = info is not None
            if info is None or a is None:
                continue
            rec[f"{rid}_prompt_equal_A0"] = info["prompt_sha256"] == a["prompt_sha256"]
            rec[f"{rid}_input_stats_equal_A0"] = info["input_stats"] == a["input_stats"]
            rec[f"{rid}_input_tokens"] = info["input_stats"].get("input_tokens")
            rec[f"{rid}_image_tokens"] = info["input_stats"].get("image_tokens")
            rec[f"{rid}_images_attached"] = info["input_stats"].get("pil_images_attached")
        # evidence signatures vs A0
        ta = runs.get("A0", {}).get("traces", {}).get(sid)
        ea = _evidence_signature(ta)
        for rid in ("B0", "C0", "B1", "B2", "B3"):
            tb = runs.get(rid, {}).get("traces", {}).get(sid)
            if ta is None or tb is None or not ea:
                continue
            eb = _evidence_signature(tb)
            # compare same-tool numeric evidence; tool presence differences
            # are path differences, not measurement/cache errors.
            diffs, extra, missing = _compare_evidences(ea, eb)
            rec[f"{rid}_evidence_common_value_diffs"] = diffs
            rec[f"{rid}_evidence_extra_sources"] = extra
            rec[f"{rid}_evidence_missing_sources"] = missing
            rec[f"{rid}_evidence_equal_common"] = len(diffs) == 0
            rec[f"{rid}_tool_set_same"] = not extra and not missing
        input_rows.append(rec)
    input_summary = {}
    for rid in ("B0", "C0", "B1", "B2", "B3"):
        p = [x for x in input_rows if x.get(f"{rid}_prompt_equal_A0") is not None]
        input_summary[rid] = {
            "n_compared": len(p),
            "prompt_equal_A0_n": sum(1 for x in p if x.get(f"{rid}_prompt_equal_A0")),
            "input_stats_equal_A0_n": sum(1 for x in p if x.get(f"{rid}_input_stats_equal_A0")),
            "evidence_equal_common_n": sum(1 for x in input_rows if x.get(f"{rid}_evidence_equal_common")),
            "evidence_compared_n": sum(1 for x in input_rows if x.get(f"{rid}_evidence_equal_common") is not None),
            "tool_set_same_n": sum(1 for x in input_rows if x.get(f"{rid}_tool_set_same")),
            "tool_set_diff_n": sum(1 for x in input_rows if x.get(f"{rid}_tool_set_same") is False),
            "first_call_input_hashes_equal_B0_n": (
                sum(1 for x in input_rows if x.get(f"{rid}_first_call_input_hashes_equal_B0"))
                if rid in ("C0", "B1", "B2", "B3") else None),
            "first_call_input_hashes_compared_n": (
                sum(1 for x in input_rows if x.get(f"{rid}_first_call_input_hashes_equal_B0") is not None)
                if rid in ("C0", "B1", "B2", "B3") else None),
        }
    # --- volatile ranking ---
    ranked = sorted(per_image, key=lambda r: (-(r.get("volatility_score") or 0),
                                              diag_ids.index(r["sample_id"])))
    volatile = {
        "schema": "inference_accel_162_volatile_ranking/1",
        "note": "score prioritizes B1-B3 label/order/bbox/PIM/turn/engineering volatility; "
                "B0 historical disagreement adds weight; ties keep manifest order.",
        "ranking": [{
            "rank": i + 1, "sample_id": r["sample_id"], "dataset": r["dataset"],
            "label": r["label"], "local_truth": r["local_truth"],
            "diagnostic_reasons": r["diagnostic_reasons"],
            "volatility_score": r.get("volatility_score"),
            "stability_class": r.get("stability_class"),
            "label_outcome_class": r.get("label_outcome_class"),
            "volatility_dimensions": r.get("B13_volatility_dimensions"),
            "engineering_events": r.get("B13_engineering_events"),
            "B_values": {k: {"verdict": r.get(f"{k}_verdict"),
                             "local": r.get(f"{k}_local"),
                             "order": r.get(f"{k}_order"),
                             "bboxes": r.get(f"{k}_bboxes"),
                             "turns": r.get(f"{k}_turns"),
                             "retries": r.get(f"{k}_retries"),
                             "trunc": r.get(f"{k}_trunc")}
                         for k in ("A0", "B0", "B1", "B2", "B3") if r.get(f"{k}_present")},
        } for i, r in enumerate(ranked)],
    }
    # ---- write outputs ----
    summary = {
        "schema": "inference_accel_162_stability_analysis/1",
        "generated_at": _now(),
        "manifest_n": len(samples),
        "rounds_present": {rid: {"present": runs[rid]["present"],
                                  "records_n": len(runs[rid]["records"]),
                                  "records_all_n": runs[rid]["records_all_n"],
                                  "dirs": [str(d) for d in runs[rid]["dirs"]]}
                           for rid in runs},
        "round_metrics": rm,
        "metric_summary_B1_B3": metric_summary,
        "consistency": consistency,
        "pair_first_divergence": pair_summary,
        "input_consistency": {"per_sample": input_rows, "summary": input_summary},
        "factor_runs_present": [x["name"] for x in factor_runs],
    }
    (outdir / "stability_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (outdir / "per_image_stability.json").write_text(
        json.dumps(per_image, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (outdir / "first_divergence.json").write_text(
        json.dumps({"pair_summary": pair_summary,
                    "per_sample": [{"sample_id": r["sample_id"],
                                    "raw_pairs": r.get("raw_pairs")}
                                   for r in per_image]},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (outdir / "volatile_samples.json").write_text(
        json.dumps(volatile, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # CSV stable columns
    csv_cols = [
        "sample_id", "dataset", "label", "local_truth", "diagnostic_reasons",
        "stability_class", "label_outcome_class", "volatility_score",
        "B13_engineering_events", "B13_volatility_dimensions",
    ]
    for rid in ("A0", "B0", "C0", "B1", "B2", "B3"):
        csv_cols += [f"{rid}_verdict", f"{rid}_local", f"{rid}_order",
                     f"{rid}_bboxes", f"{rid}_turns", f"{rid}_retries",
                     f"{rid}_trunc", f"{rid}_evidence_check", f"{rid}_synthesis"]
    for rid in ("A0", "B0", "C0", "B1", "B2", "B3"):
        csv_cols += [f"{rid}_overall_ok", f"{rid}_local_ok", f"{rid}_joint_ok"]
    with (outdir / "per_image_stability.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=csv_cols, extrasaction="ignore")
        w.writeheader()
        for r in per_image:
            rr = dict(r)
            rr["B13_engineering_events"] = ";".join(r.get("B13_engineering_events") or [])
            rr["B13_volatility_dimensions"] = ";".join(r.get("B13_volatility_dimensions") or [])
            w.writerow(rr)
    # Markdown mini report
    lines = ["# §14.162 稳定性分析（诊断40图）", "",
             f"生成时间：{_now()}；B1–B3轮次：{b_ids}；历史B0含§14.161全60图过滤到诊断40。", "",
             "## 1. 各轮指标", "",
             "| run | overall correct/acc | local correct/acc | local P/R/F1 | TP/18 | FP/42 | bboxIoU hit | calls | PIM | turns | retries/trunc | evidence_check | synthesis |",
             "|---|---|---|---|---|---|---|---:|---:|---:|---|---|---|"]
    for rid in ("A0", "B0", "C0", "B1", "B2", "B3"):
        m = rm.get(rid)
        if not m:
            lines.append(f"| {rid} | missing | | | | | | | | | | | |")
            continue
        lines.append(
            f"| {rid} | {m['overall_correct']}/{m['overall_accuracy']} | "
            f"{m['local_correct']}/{m['local_accuracy']} | "
            f"{m['local_precision']}/{m['local_recall_tp_over_edited']}/{m['local_f1']} | "
            f"{m['local_edited_tp']}/18 | {m['local_edited_fp']}/42 | "
            f"{m['iou_bbox_zero_imputed']}/{m['bbox_hit_rate']} | {m['calls_total']} | "
            f"{m['pim_samples']} | {m['turns_total']} | "
            f"{m['format_retries']}/{m['truncated_calls']} | {m['evidence_check_counts']} | "
            f"{m['synthesis_status_counts']} |")
    lines += ["", "## 2. B1–B3 均值/范围（min–max）", "",
              "| metric | rounds | mean | min | max | range |", "|---|---|---:|---:|---:|---:|"]
    for k in metric_keys:
        x = metric_summary.get(k)
        if not x:
            continue
        lines.append(f"| {k} | {x['rounds']} | {x['mean']} | {x['min']} | {x['max']} | {x['range']} |")
    lines += ["", "## 3. 一致率与四类", "",
              f"- B1–B3 标签一致：{consistency['B13_label_consistent']}；顺序一致：{consistency['B13_order_consistent']}；bbox一致：{consistency['B13_bbox_consistent']}",
              f"- B0–B3（4轮）标签一致：{consistency['B03_label_consistent']}；顺序一致：{consistency['B03_order_consistent']}；bbox一致：{consistency['B03_bbox_consistent']}",
              f"- 四类：{consistency['class_counts']}",
              f"- 纯标签结果类：{consistency['label_outcome_counts']}",
              f"- 工程事件样本数：{consistency['engineering_event_samples']}；标签波动样本：{consistency['volatile_label_samples']}",
              "", "## 4. 首次输出分歧（成对）", "",
              "| pair | samples | all_raw_equal | differ | first_diff_call_hist | prompt_sha_equal_counts |",
              "|---|---:|---:|---:|---|---|"]
    for pk, v in pair_summary.items():
        lines.append(f"| {pk} | {v['samples_n']} | {v['all_raw_equal_n']} | {v['differ_n']} | "
                     f"{v['first_diff_call_hist']} | {v['prompt_sha_equal_counts']} |")
    lines += ["", "## 5. 输入/证据一致性 vs A0", "",
              "| run | compared | prompt_sha equal | input_stats equal | evidence equal(common experts) | tool set same |",
              "|---|---:|---:|---:|---:|---:|"]
    for rid, v in input_summary.items():
        lines.append(f"| {rid} | {v['n_compared']} | {v['prompt_equal_A0_n']} | "
                     f"{v['input_stats_equal_A0_n']} | {v['evidence_equal_common_n']}/{v['evidence_compared_n']} | {v['tool_set_same_n']} |")
    lines += ["", "## 6. 波动样本排序（前10）", "",
              "| rank | sample_id | score | class | dimensions | engineering | B1/B2/B3 labels |",
              "|---:|---|---:|---|---|---|---|"]
    for x in volatile["ranking"][:10]:
        b = x["B_values"]
        lbl = "/".join(f"{b.get(k, {}).get('verdict', '-')}/{b.get(k, {}).get('local', '-')}"
                       for k in ("B1", "B2", "B3"))
        lines.append(f"| {x['rank']} | `{x['sample_id']}` | {x['volatility_score']} | "
                     f"{x['stability_class']} | {x['volatility_dimensions']} | "
                     f"{x['engineering_events']} | {lbl} |")
    (outdir / "stability_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"outdir": str(outdir), "B_rounds": b_ids,
                      "class_counts": consistency["class_counts"]}, ensure_ascii=False))


if __name__ == "__main__":
    raise SystemExit(main())
