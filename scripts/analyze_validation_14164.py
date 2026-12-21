#!/usr/bin/env python3
"""§14.164 Stage 2 analysis: 12-image Agent validation C/D vs A/B references.

Reports session-level reproducibility, accuracy, evidence/format/synthesis
metrics, timing/throughput/cache/GPU, and BI overhead (D vs C) / version effect
(C vs old B) / total speedup vs A serial.  Saved under analysis/.
"""
from __future__ import annotations

import csv
import hashlib
import json
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from transformers import Qwen3VLProcessor  # noqa: E402

from analyze_accel_14157 import score_accuracy  # noqa: E402
from analyze_accel_14161 import normalize_tool  # noqa: E402
from analyze_validation_14163 import (  # noqa: E402
    _bboxes, _evidence_summary, _format_summary, _order, _timing_summary, _trace,
    run_metrics,
)

EXP = ROOT / "sft_data/inference_acceleration_14164_20261221"
EXP_163 = ROOT / "sft_data/inference_acceleration_14163_20261221"
EXP_162 = ROOT / "sft_data/inference_acceleration_14162_20261221"
EXP_161 = ROOT / "sft_data/inference_acceleration_14161_20261220"
OUT = EXP / "analysis"
MODEL_ID = "Qwen/Qwen3-VL-8B-Instruct"
REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"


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
            out.append(json.loads(line))
    return out


def rnd(v, n=3):
    if v is None:
        return None
    if isinstance(v, bool):
        return v
    if isinstance(v, int):
        return v
    return round(float(v), n)


def mean(xs):
    xs = [float(x) for x in xs if x is not None]
    return round(sum(xs) / len(xs), 4) if xs else None


def median(xs):
    xs = [float(x) for x in xs if x is not None]
    return round(statistics.median(xs), 4) if xs else None


def _trace_sig(rec, trace, tokenizer):
    md = (trace or {}).get("metadata") or {}
    fv = (trace or {}).get("final_verdict") or {}
    calls = md.get("model_calls") or []
    syn = fv.get("independent_synthesis") or {}
    raws = [str(c.get("raw_output") or "") for c in calls]
    if syn:
        raws.append(str(syn.get("raw_output") or ""))
    # tokenize each raw output separately; compare list of token-id lists
    tokenized = []
    for t in raws:
        try:
            tokenized.append(tuple(tokenizer(t, add_special_tokens=False).input_ids))
        except Exception:  # noqa: BLE001
            tokenized.append(tuple(t.encode("utf-8")))
    order = tuple(_order(rec))
    return {
        "verdict": rec.get("verdict"),
        "local": rec.get("local_manipulation"),
        "joint": (rec.get("verdict"), rec.get("local_manipulation")),
        "first_tool": normalize_tool(rec.get("first_tool") or ""),
        "order": order,
        "model_turns": rec.get("model_turns"),
        "bboxes": tuple(tuple(b) for b in _bboxes(rec)),
        "raw_texts": tuple(raws),
        "raw_text_hash": hashlib.sha256(
            json.dumps(raws, ensure_ascii=False).encode("utf-8")).hexdigest()[:16],
        "token_lists": tuple(tokenized),
        "token_hash": hashlib.sha256(
            json.dumps([list(x) for x in tokenized]).encode("utf-8")).hexdigest()[:16],
        "synthesis_text": rec.get("synthesis"),
        "synthesis_status": rec.get("synthesis_status"),
        "synthesis_raw": str(syn.get("raw_output") or ""),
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


def _repeat_consistency(rounds_recs, tokenizer, sample_ids):
    """rounds_recs: list of {sid: rec}; returns consistency summary."""
    rows = []
    for sid in sample_ids:
        sigs = []
        for recmap in rounds_recs:
            rec = recmap.get(sid)
            if not rec:
                continue
            tr = _trace(rec)
            sigs.append(_trace_sig(rec, tr, tokenizer))
        if len(sigs) < 2:
            rows.append({"sample_id": sid, "repeats_n": len(sigs), "available": False})
            continue
        def all_eq(key):
            return len({json.dumps(s[key], ensure_ascii=False, sort_keys=True,
                                   default=str) for s in sigs}) == 1
        def pair_rate(key):
            vals = [json.dumps(s[key], ensure_ascii=False, sort_keys=True,
                               default=str) for s in sigs]
            pairs = [(vals[i] == vals[j]) for i in range(len(vals))
                     for j in range(i + 1, len(vals))]
            return sum(pairs), len(pairs)
        pr = {}
        for key in ("verdict", "local", "joint", "first_tool", "order",
                    "model_turns", "bboxes", "raw_texts", "token_lists",
                    "synthesis_status", "evidence_check_status", "halting_reason"):
            pr[key] = pair_rate(key)
        rows.append({
            "sample_id": sid, "repeats_n": len(sigs), "available": True,
            "verdict_consistent": all_eq("verdict"),
            "local_consistent": all_eq("local"),
            "joint_consistent": all_eq("joint"),
            "first_tool_consistent": all_eq("first_tool"),
            "order_consistent": all_eq("order"),
            "model_turns_consistent": all_eq("model_turns"),
            "bbox_consistent": all_eq("bboxes"),
            "raw_text_all_equal": all_eq("raw_texts"),
            "generated_token_all_equal": all_eq("token_lists"),
            "synthesis_status_consistent": all_eq("synthesis_status"),
            "evidence_check_status_consistent": all_eq("evidence_check_status"),
            "halting_reason_consistent": all_eq("halting_reason"),
            "pair_rates": {k: {"equal": v[0], "total": v[1]} for k, v in pr.items()},
            "values": {
                "verdicts": [s["verdict"] for s in sigs],
                "locals": [s["local"] for s in sigs],
                "orders": ["→".join(s["order"]) for s in sigs],
                "first_tools": [s["first_tool"] for s in sigs],
                "model_turns": [s["model_turns"] for s in sigs],
                "bboxes": [[list(b) for b in s["bboxes"]] for s in sigs],
                "raw_text_hashes": [s["raw_text_hash"] for s in sigs],
                "token_hashes": [s["token_hash"] for s in sigs],
                "elapsed_s": [s["elapsed_s"] for s in sigs],
                "generated_tokens": [s["generated_tokens"] for s in sigs],
                "synthesis_status": [s["synthesis_status"] for s in sigs],
                "evidence_check_status": [s["evidence_check_status"] for s in sigs],
                "halting_reason": [s["halting_reason"] for s in sigs],
            },
        })
    avail = [r for r in rows if r.get("available")]
    keys = ("verdict_consistent", "local_consistent", "joint_consistent",
            "first_tool_consistent", "order_consistent", "model_turns_consistent",
            "bbox_consistent", "raw_text_all_equal", "generated_token_all_equal",
            "synthesis_status_consistent", "evidence_check_status_consistent",
            "halting_reason_consistent")
    agg = {"n": len(avail), "repeats_n": (avail[0]["repeats_n"] if avail else 0)}
    for k in keys:
        n = sum(1 for r in avail if r[k])
        agg[k] = n
        agg[k + "_rate"] = rnd(n / max(1, len(avail)))
    # pair-level aggregates
    pair_agg = {}
    for pk in ("verdict", "local", "joint", "first_tool", "order",
               "model_turns", "bboxes", "raw_texts", "token_lists",
               "synthesis_status", "evidence_check_status"):
        eq = sum(r["pair_rates"][pk]["equal"] for r in avail)
        tot = sum(r["pair_rates"][pk]["total"] for r in avail)
        pair_agg[pk] = {"equal": eq, "total": tot,
                        "rate": rnd(eq / tot) if tot else None}
    agg["pairwise"] = pair_agg
    return {"summary": agg, "per_sample": rows}


def _prefix_cache_ratio(meta):
    if not meta:
        return None
    ms = meta.get("server_metrics_group_start") or {}
    me = meta.get("server_metrics_group_end") or {}
    m0 = ms.get("metrics") or {}
    m1 = me.get("metrics") or {}
    q0 = m0.get("vllm:prefix_cache_queries_total")
    q1 = m1.get("vllm:prefix_cache_queries_total")
    h0 = m0.get("vllm:prefix_cache_hits_total")
    h1 = m1.get("vllm:prefix_cache_hits_total")
    if q0 is None or q1 is None or q1 <= q0:
        return None
    return {
        "queries_delta": q1 - q0, "hits_delta": (h1 or 0) - (h0 or 0),
        "hit_ratio": rnd(((h1 or 0) - (h0 or 0)) / (q1 - q0)),
    }


def _perf_summary(out: Path, records):
    calls = [e for e in load_jsonl(out / "perf_calls.jsonl")
             if e.get("schema") == "perf_call_14156/1"]
    inv = [c for c in calls if c.get("kind") == "investigation"]
    syn = [c for c in calls if c.get("kind") == "synthesis"]
    gen = sum(int(c.get("generated_tokens") or 0) for c in calls)
    inp = sum(int(c.get("input_tokens") or 0) for c in calls)
    ttfts = [float(c.get("ttft_s")) for c in calls if c.get("ttft_s") is not None]
    dec_rates = [float(c.get("decode_tokens_per_s"))
                 for c in calls if c.get("decode_tokens_per_s") is not None]
    decode_s = sum(float(c.get("decode_s") or 0) for c in calls)
    prefill_s = sum(float(c.get("ttft_s") or 0) for c in calls)
    cached = sum(int(c.get("vllm_cached_prompt_tokens") or 0) for c in calls)
    vprompt = sum(int(c.get("vllm_prompt_tokens") or c.get("prompt_tokens") or 0)
                  for c in calls)
    return {
        "calls_n": len(calls), "investigation_calls_n": len(inv),
        "synthesis_calls_n": len(syn),
        "generated_tokens_sum": gen, "input_tokens_sum": inp,
        "ttft_s_mean": mean(ttfts), "ttft_s_median": median(ttfts),
        "decode_tokens_per_s_mean": mean(dec_rates),
        "decode_tokens_per_s_median": median(dec_rates),
        "aggregate_decode_tokens_per_s": (
            rnd(gen / decode_s) if decode_s > 0 else None),
        "aggregate_prefill_input_tokens_per_s_approx": (
            rnd(inp / prefill_s) if prefill_s > 0 else None),
        "queue_wait_s_mean": mean(c.get("queue_wait_s") for c in calls),
        "prompt_tokens_match_local_all": all(
            c.get("prompt_tokens_match_local") is not False for c in calls),
        "vllm_cached_prompt_tokens_sum": cached,
        "vllm_prompt_tokens_sum": vprompt,
        "client_cache_hit_ratio": rnd(cached / vprompt) if vprompt else None,
        "max_new_tokens_investigation_set": sorted({
            int((c.get("generation_stats") or {}).get("max_new_tokens") or 0)
            for c in inv if (c.get("generation_stats") or {}).get("max_new_tokens")}),
        "max_new_tokens_synthesis_set": sorted({
            int((c.get("generation_stats") or {}).get("max_new_tokens") or 0)
            for c in syn if (c.get("generation_stats") or {}).get("max_new_tokens")}),
        "truncated_calls": sum(1 for c in calls if c.get("truncated")),
    }


def _run_group_metrics(out: Path, records, samples, tokenizer):
    acc = score_accuracy(records, samples)
    acc_out = {k: acc.get(k) for k in (
        "overall_correct", "overall_correct_rate", "overall_abstain",
        "overall_invalid", "local_correct", "local_correct_rate",
        "local_abstain", "local_invalid", "both_correct", "edited_n",
        "local_detection_tp", "local_detection_fn", "unedited_n",
        "local_false_positive_fp", "local_tn",
        "iou_bbox_mean_zero_imputed", "iou_mask_mean_zero_imputed",
        "iou_bbox_hit_rate")}
    ev_status = Counter()
    ev_rows = 0
    ev_nonpass = 0
    ev_details = []
    for r in records:
        tr = _trace(r)
        e = _evidence_summary(r, tr)
        ev_status[str(e["status"])] += 1
        ev_rows += len(e["runtime_findings_rows"])
        if e["status"] != "pass":
            ev_nonpass += 1
            ev_details.append({"sample_id": r.get("sample_id"),
                               "status": e["status"],
                               "rows": e["runtime_findings_rows"]})
    elapsed = [float(r.get("elapsed_s") or 0) for r in records]
    inv = [float(r.get("investigation_elapsed_s") or 0) for r in records]
    syn = [float(r.get("synthesis_elapsed_s") or 0) for r in records]
    fmt = {
        "format_retries_sum": sum(int(r.get("format_retries") or 0) for r in records),
        "truncated_calls_sum": sum(int(r.get("truncated_calls") or 0) for r in records),
        "protocol_violations_sum": sum(int(r.get("protocol_violations") or 0) for r in records),
        "model_call_attempts_sum": sum(int(r.get("model_call_attempts") or 0) for r in records),
        "model_turns_sum": sum(int(r.get("model_turns") or 0) for r in records),
        "samples_with_format_retry": sum(1 for r in records
                                         if int(r.get("format_retries") or 0) > 0),
        "samples_with_truncation": sum(1 for r in records
                                       if int(r.get("truncated_calls") or 0) > 0),
        "budget_exhausted_n": sum(1 for r in records
                                  if r.get("halting_reason") == "budget_exhausted"),
        "verdict_validation_failed_n": sum(
            1 for r in records if r.get("verdict_validation_failed")),
        "synthesis_status_counts": dict(Counter(
            str(r.get("synthesis_status")) for r in records)),
        "synthesis_truncated_n": sum(1 for r in records
                                     if r.get("synthesis_truncated")),
        "halting_reason_counts": dict(Counter(
            str(r.get("halting_reason")) for r in records)),
        "format_diagnoses_controller": {},
        "format_diagnoses_client": {},
        "repairs_n": 0,
        "repair_content_changed_n": 0,
        "investigation_max_new_tokens_counts": {},
        "synthesis_max_new_tokens_counts": {},
    }
    diag_n, client_diag_n, inv_budget, syn_budget = Counter(), Counter(), Counter(), Counter()
    repairs_n = content_changed = 0
    for r in records:
        tr = _trace(r)
        fs = _format_summary(r, tr)
        diag_n.update(fs["format_diagnoses_controller"])
        client_diag_n.update(fs["format_diagnoses_client"])
        repairs_n += fs["controller_repairs_n"] + fs["client_repairs_n"]
        for rep in fs["client_repairs"]:
            if rep.get("content_preserved") is False:
                content_changed += 1
        inv_budget.update(fs["investigation_max_new_tokens"])
        if fs["synthesis_max_new_tokens"] is not None:
            syn_budget[int(fs["synthesis_max_new_tokens"])] += 1
    fmt.update({
        "format_diagnoses_controller": dict(diag_n),
        "format_diagnoses_client": dict(client_diag_n),
        "repairs_n": repairs_n,
        "repair_content_changed_n": content_changed,
        "investigation_max_new_tokens_counts": dict(inv_budget),
        "synthesis_max_new_tokens_counts": dict(syn_budget),
    })
    call_counts = [int(r.get("expert_calls") or 0) for r in records]
    order_counts = Counter("→".join(_order(r)) for r in records)
    pim_n = sum(1 for r in records if "pim" in _order(r))
    perf = _perf_summary(out, records)
    perf["max_new_tokens_investigation_set"] = sorted(
        int(k) for k in fmt["investigation_max_new_tokens_counts"])
    perf["max_new_tokens_synthesis_set"] = sorted(
        int(k) for k in fmt["synthesis_max_new_tokens_counts"])
    meta = load_json(out / "group_meta.json", {}) or {}
    run_meta = load_json(out / "run_meta.json", {}) or {}
    wall = {
        "cold_start_s": meta.get("cold_start_s"),
        "batch_elapsed_s": (meta.get("batch_elapsed_s") or meta.get("batch_wall_s")
                            or run_meta.get("wall_elapsed_s")),
        "total_wall_s": meta.get("total_wall_s") or meta.get("service_wall_s"),
        "batch_wall_s": meta.get("batch_wall_s"),
        "service_wall_s": meta.get("service_wall_s"),
        "wall_elapsed_s_run_meta": run_meta.get("wall_elapsed_s"),
        "images_n": len(records),
        "images_per_hour_total_wall": (
            rnd(3600 * len(records) / (meta.get("total_wall_s") or meta.get("service_wall_s")), 2)
            if (meta.get("total_wall_s") or meta.get("service_wall_s")) else None),
        "images_per_hour_batch_elapsed": (
            rnd(3600 * len(records) / (
                meta.get("batch_elapsed_s") or meta.get("batch_wall_s")
                or run_meta.get("wall_elapsed_s")), 2)
            if (meta.get("batch_elapsed_s") or meta.get("batch_wall_s")
                or run_meta.get("wall_elapsed_s")) else None),
        "session_elapsed_mean_s": mean(elapsed),
        "session_elapsed_median_s": median(elapsed),
        "session_elapsed_sum_s": rnd(sum(elapsed)),
        "session_elapsed_max_s": rnd(max(elapsed)) if elapsed else None,
        "investigation_sum_s": rnd(sum(inv)),
        "synthesis_sum_s": rnd(sum(syn)),
    }
    gpu = meta.get("gpu_summary_full_round") or load_json(out / "gpu_summary.json", {}) or {}
    cache_ratio = _prefix_cache_ratio(meta)
    return {
        "n": len(records),
        "accuracy": acc_out,
        "evidence": {"status_counts": dict(ev_status),
                     "nonpass_sessions": ev_nonpass,
                     "runtime_findings_rows": ev_rows,
                     "nonpass_details": ev_details},
        "format": fmt,
        "timing": {
            "elapsed_sum_s": rnd(sum(elapsed)),
            "elapsed_mean_s": mean(elapsed),
            "elapsed_median_s": median(elapsed),
            "investigation_sum_s": rnd(sum(inv)),
            "synthesis_sum_s": rnd(sum(syn)),
            "elapsed_per_sample": {r.get("sample_id"): rnd(r.get("elapsed_s"))
                                   for r in records},
        },
        "expert_calls": {
            "call_count_sum": sum(call_counts),
            "call_count_mean": rnd(statistics.mean(call_counts)) if call_counts else None,
            "order_counts": dict(order_counts),
            "pim_called_n": pim_n,
            "pim_called_rate": rnd(pim_n / max(1, len(records))),
        },
        "wall": wall,
        "perf": perf,
        "gpu": gpu,
        "prefix_cache": cache_ratio,
        "group_meta_summary": {
            "bi_enabled": meta.get("bi_enabled"),
            "group": meta.get("group"),
            "round": meta.get("round"),
            "order_changed": meta.get("order_changed"),
            "manifest_sha16": meta.get("manifest_sha16"),
            "vllm_version": meta.get("vllm_version"),
            "attention_backend_requested": meta.get("attention_backend_requested"),
            "server_log_info": meta.get("server_log_info") or run_meta.get("server_log_info"),
            "engine_core_env": meta.get("engine_core_env"),
            "server_cmd": meta.get("server_cmd"),
        },
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = load_json(EXP / "validation_manifest.json")
    samples = manifest["samples"]
    sample_ids = [s["sample_id"] for s in samples]
    tokenizer = Qwen3VLProcessor.from_pretrained(
        MODEL_ID, revision=REVISION, local_files_only=True).tokenizer

    # references
    a139 = load_json(EXP_163 / "A_serial/records.json", []) or []
    b139 = load_json(EXP_163 / "B_vllm_c4_pc_on/records.json", []) or []
    a0 = []
    for rel in ("A_serial/batch1", "A_serial/batch2"):
        a0 += load_json(EXP_161 / rel / "records.json", []) or []
    b0 = []
    for rel in ("B_vllm_c4/batch1", "B_vllm_c4/batch2"):
        b0 += load_json(EXP_161 / rel / "records.json", []) or []
    # filter refs to validation sample ids
    def filt(rs):
        return [r for r in rs if r.get("sample_id") in set(sample_ids)]
    a139 = filt(a139); b139 = filt(b139); a0 = filt(a0); b0 = filt(b0)
    b162 = {}
    for rd in ("B1", "B2", "B3"):
        b162[rd] = filt(load_json(EXP_162 / rd / "records.json", []) or [])

    runs = {}
    def add_run(name, records, out_dir):
        runs[name] = {
            "name": name, "records": records, "out_dir": out_dir,
            "metrics": _run_group_metrics(out_dir, records, samples, tokenizer),
        }
    # A/B historical references: need out dirs with perf_calls/group_meta where available
    # A_14163 records are in A_serial (contains perf_calls, but records directly there)
    add_run("A_14163_serial", a139, EXP_163 / "A_serial")
    add_run("B_14163_vllm013_c4_pc", b139, EXP_163 / "B_vllm_c4_pc_on")
    add_run("A0_14161_serial", a0, EXP_161 / "A_serial")
    add_run("B0_14161_vllm013_c4_pc", b0, EXP_161 / "B_vllm_c4")
    for rd in ("B1", "B2", "B3"):
        add_run(f"{rd}_14162_vllm013_c4_pc", b162[rd], EXP_162 / rd)
    # new C/D rounds
    c_rounds = [r for r in ("C1", "C2", "C3") if (EXP / r / "records.json").exists()]
    d_rounds = [r for r in ("D1", "D2", "D3", "D4") if (EXP / r / "records.json").exists()]
    for rd in c_rounds + d_rounds:
        recs = load_json(EXP / rd / "records.json", []) or []
        add_run(rd, recs, EXP / rd)

    # reproducibility summaries
    repro = {}
    def repeat_for(prefix_rounds, name):
        recmaps = []
        for rd in prefix_rounds:
            recs = load_json(EXP / rd / "records.json", []) or []
            recmaps.append({r["sample_id"]: r for r in recs})
        if recmaps:
            repro[name] = _repeat_consistency(recmaps, tokenizer, sample_ids)
    if c_rounds:
        repeat_for(c_rounds, "C_vllm035_bi_off_3repeats")
    if len(d_rounds) >= 1:
        repeat_for([r for r in d_rounds if r != "D4"], "D_vllm035_bi_on_same_order_3repeats")
        repeat_for(d_rounds, "D_vllm035_bi_on_including_D4_order_changed_4repeats")
        if "D4" in d_rounds:
            repeat_for(["D1", "D4"], "D1_vs_D4_order_changed_pair")
    # B1-B3 historical subset reproducibility
    b162_maps = [{r["sample_id"]: r for r in b162[rd]} for rd in ("B1", "B2", "B3")]
    if all(len(m) == len(sample_ids) for m in b162_maps):
        repro["B_14162_vllm013_c4_pc_3repeats"] = _repeat_consistency(
            b162_maps, tokenizer, sample_ids)

    # comparisons / timing / speedups
    a_wall = (load_json(EXP_163 / "run_config.json", {}) or {}).get(
        "execution", {}).get("validation", {}).get("A_serial", {}).get("wall_s")
    a_elapsed_sum = None
    if "A_14163_serial" in runs:
        a_elapsed_sum = runs["A_14163_serial"]["metrics"]["timing"]["elapsed_sum_s"]
    comparisons = {}
    for name, obj in runs.items():
        # Only same-manifest 12-image runs have comparable wall timings.
        # Historical B1-B3 are 40-image diagnostic-run directories and are
        # used for reproducibility/accuracy only, not 12-image wall speedups.
        if name in ("B_14163_vllm013_c4_pc",) or name.startswith(("C", "D")):
            w = obj["metrics"]["wall"]
            comparisons[name] = {
                "accuracy": obj["metrics"]["accuracy"],
                "wall_total_s": w.get("total_wall_s"),
                "batch_elapsed_s": w.get("batch_elapsed_s"),
                "speedup_total_wall_vs_A14163": (
                    rnd(a_wall / w["total_wall_s"])
                    if a_wall and w.get("total_wall_s") and w["total_wall_s"] > 0 else None),
                "speedup_batch_vs_A14163_elapsed_sum": (
                    rnd(a_elapsed_sum / w["batch_elapsed_s"])
                    if a_elapsed_sum and w.get("batch_elapsed_s") and w["batch_elapsed_s"] > 0 else None),
            }
    # Cross-backend per-sample agreement (same manifest, 12 samples).
    def recmap(records):
        return {r["sample_id"]: r for r in records}
    agreement_maps = {
        "A_14163_serial": recmap(a139),
        "B_14163_vllm013_c4_pc": recmap(b139),
    }
    for rd in c_rounds + d_rounds:
        agreement_maps[rd] = recmap(load_json(EXP / rd / "records.json", []) or [])
    cross_backend = {}
    agree_names = [n for n in ("A_14163_serial", "B_14163_vllm013_c4_pc")
                   + tuple(c_rounds) + tuple(d_rounds) if n in agreement_maps]
    for i, na in enumerate(agree_names):
        for nb in agree_names[i + 1:]:
            ma, mb = agreement_maps[na], agreement_maps[nb]
            common = [s for s in sample_ids if s in ma and s in mb]
            cross_backend[f"{na}__vs__{nb}"] = {
                "n": len(common),
                "verdict_equal": sum(ma[s].get("verdict") == mb[s].get("verdict")
                                     for s in common),
                "local_equal": sum(ma[s].get("local_manipulation")
                                   == mb[s].get("local_manipulation")
                                   for s in common),
                "joint_equal": sum(
                    ma[s].get("verdict") == mb[s].get("verdict")
                    and ma[s].get("local_manipulation")
                    == mb[s].get("local_manipulation") for s in common),
                "order_equal": sum(_order(ma[s]) == _order(mb[s]) for s in common),
                "bbox_equal": sum(_bboxes(ma[s]) == _bboxes(mb[s]) for s in common),
            }

    # C/D efficiency averages and overhead
    def avg_metric(names, path):
        vals = []
        for n in names:
            if n not in runs:
                continue
            cur = runs[n]["metrics"]
            for k in path:
                cur = (cur or {}).get(k) if isinstance(cur, dict) else None
            if cur is not None:
                vals.append(cur)
        return mean(vals) if vals else None
    group_avg = {}
    for label, names in (("C_bi_off", [r for r in c_rounds]),
                         ("D_bi_on_same_order", [r for r in d_rounds if r != "D4"]),
                         ("D_bi_on_all_including_D4", d_rounds)):
        if not names:
            continue
        group_avg[label] = {
            "rounds": names,
            "total_wall_s_mean": avg_metric(names, ["wall", "total_wall_s"]),
            "cold_start_s_mean": avg_metric(names, ["wall", "cold_start_s"]),
            "batch_elapsed_s_mean": avg_metric(names, ["wall", "batch_elapsed_s"]),
            "session_elapsed_mean_s": avg_metric(names, ["wall", "session_elapsed_mean_s"]),
            "images_per_hour_total_wall": avg_metric(names, ["wall", "images_per_hour_total_wall"]),
            "images_per_hour_batch_elapsed": avg_metric(names, ["wall", "images_per_hour_batch_elapsed"]),
            "ttft_s_mean": avg_metric(names, ["perf", "ttft_s_mean"]),
            "decode_tokens_per_s_mean": avg_metric(names, ["perf", "decode_tokens_per_s_mean"]),
            "aggregate_decode_tokens_per_s": avg_metric(names, ["perf", "aggregate_decode_tokens_per_s"]),
            "aggregate_prefill_input_tokens_per_s_approx": avg_metric(
                names, ["perf", "aggregate_prefill_input_tokens_per_s_approx"]),
            "client_cache_hit_ratio": avg_metric(names, ["perf", "client_cache_hit_ratio"]),
            "prefix_cache_hit_ratio": avg_metric(names, ["prefix_cache", "hit_ratio"]),
            "gpu_util_mean": avg_metric(names, ["gpu", "gpu_util_mean"]),
            "gpu_util_max": avg_metric(names, ["gpu", "gpu_util_max"]),
            "gpu_mem_used_max_mb": avg_metric(names, ["gpu", "mem_used_mb_max"]),
            "overall_correct_mean": avg_metric(names, ["accuracy", "overall_correct"]),
            "local_correct_mean": avg_metric(names, ["accuracy", "local_correct"]),
            "both_correct_mean": avg_metric(names, ["accuracy", "both_correct"]),
        }
    overhead = {}
    if group_avg.get("C_bi_off") and group_avg.get("D_bi_on_same_order"):
        c = group_avg["C_bi_off"]; d = group_avg["D_bi_on_same_order"]
        def ratio(x, y):
            if x is None or y in (None, 0):
                return None
            return rnd(float(x) / float(y))
        overhead = {
            "definition": "D (new vLLM 0.35, BI on, D1-D3 same order) vs C (new vLLM 0.35, BI off, C1-C3); same server/version/config",
            "total_wall_ratio_on_over_off": ratio(d["total_wall_s_mean"], c["total_wall_s_mean"]),
            "batch_elapsed_ratio_on_over_off": ratio(d["batch_elapsed_s_mean"], c["batch_elapsed_s_mean"]),
            "session_elapsed_mean_ratio_on_over_off": ratio(
                d["session_elapsed_mean_s"], c["session_elapsed_mean_s"]),
            "ttft_ratio_on_over_off": ratio(d["ttft_s_mean"], c["ttft_s_mean"]),
            "decode_tokens_per_s_off_over_on": ratio(
                c["decode_tokens_per_s_mean"], d["decode_tokens_per_s_mean"]),
            "aggregate_decode_tokens_per_s_off_over_on": ratio(
                c["aggregate_decode_tokens_per_s"], d["aggregate_decode_tokens_per_s"]),
            "images_per_hour_batch_off_over_on": ratio(
                c["images_per_hour_batch_elapsed"], d["images_per_hour_batch_elapsed"]),
        }

    # per-sample table rows for CSV/JSON
    per_sample = []
    all_run_names = ["A_14163_serial", "B_14163_vllm013_c4_pc"] + c_rounds + d_rounds
    for s in samples:
        sid = s["sample_id"]
        row = {"sample_id": sid, "dataset": s.get("dataset"),
               "label": s.get("label"),
               "local_manipulation": s.get("local_manipulation"),
               "runs": {}}
        for name in all_run_names:
            recs = runs.get(name, {}).get("records") or []
            rec = next((r for r in recs if r["sample_id"] == sid), None)
            if not rec:
                row["runs"][name] = None
                continue
            tr = _trace(rec)
            ev = _evidence_summary(rec, tr)
            fmt = _format_summary(rec, tr)
            sig = _trace_sig(rec, tr, tokenizer)
            row["runs"][name] = {
                "verdict": rec.get("verdict"),
                "local_manipulation": rec.get("local_manipulation"),
                "executed_order": list(_order(rec)),
                "first_tool": normalize_tool(rec.get("first_tool") or ""),
                "bboxes": [list(b) for b in _bboxes(rec)],
                "model_turns": rec.get("model_turns"),
                "expert_calls": rec.get("expert_calls"),
                "evidence_check_status": ev.get("status"),
                "evidence_findings_rows": len(ev.get("runtime_findings_rows") or []),
                "format_retries": rec.get("format_retries"),
                "truncated_calls": rec.get("truncated_calls"),
                "protocol_violations": rec.get("protocol_violations"),
                "verdict_validation_failed": bool(rec.get("verdict_validation_failed")),
                "halting_reason": rec.get("halting_reason"),
                "synthesis_status": rec.get("synthesis_status"),
                "synthesis_truncated": bool(rec.get("synthesis_truncated")),
                "elapsed_s": rnd(rec.get("elapsed_s")),
                "input_tokens": rec.get("input_tokens"),
                "generated_tokens": rec.get("generated_tokens"),
                "raw_text_hash": sig["raw_text_hash"],
                "token_hash": sig["token_hash"],
                "format_diagnoses_client": fmt.get("format_diagnoses_client"),
                "format_diagnoses_controller": fmt.get("format_diagnoses_controller"),
                "repairs_n": (fmt.get("controller_repairs_n") or 0) + (fmt.get("client_repairs_n") or 0),
                "client_repairs": fmt.get("client_repairs"),
                "evidence_runtime_findings": ev.get("runtime_findings_rows"),
            }
        per_sample.append(row)

    payload = {
        "schema": "inference_accel_164_validation_analysis/1",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "manifest_n": len(samples),
        "rounds_present": {"C": c_rounds, "D": d_rounds},
        "metrics": {name: obj["metrics"] for name, obj in runs.items()},
        "reproducibility": repro,
        "comparisons": comparisons,
        "cross_backend_agreement": cross_backend,
        "group_averages": group_avg,
        "bi_overhead_D_vs_C": overhead,
        "references": {
            "A_serial_wall_s_14163": a_wall,
            "A_serial_elapsed_sum_s_14163": a_elapsed_sum,
            "A_serial_ref": "§14.163 A_serial (repaired Transformers serial)",
            "B_vllm013_ref": "§14.163 B_vllm_c4_pc_on + §14.162 B1-B3 repeats",
        },
        "samples": per_sample,
    }
    (OUT / "validation_comparison_14164.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # per-sample CSV
    with (OUT / "validation_per_sample_14164.csv").open(
            "w", newline="", encoding="utf-8") as fh:
        run_cols = all_run_names
        fields = ["sample_id", "dataset", "label", "local_manipulation"]
        for rn in run_cols:
            tag = rn.split("_")[0].lower()
            fields += [f"{tag}_verdict", f"{tag}_local", f"{tag}_order",
                       f"{tag}_bboxes", f"{tag}_turns", f"{tag}_elapsed_s",
                       f"{tag}_evidence", f"{tag}_format_retries",
                       f"{tag}_truncated", f"{tag}_synthesis"]
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for row in per_sample:
            out_row = {k: row[k] for k in ("sample_id", "dataset", "label", "local_manipulation")}
            for rn in run_cols:
                tag = rn.split("_")[0].lower()
                v = row["runs"].get(rn)
                if not v:
                    out_row.update({f"{tag}_verdict": None})
                    continue
                out_row.update({
                    f"{tag}_verdict": v["verdict"],
                    f"{tag}_local": v["local_manipulation"],
                    f"{tag}_order": "→".join(v["executed_order"]),
                    f"{tag}_bboxes": json.dumps(v["bboxes"], ensure_ascii=False),
                    f"{tag}_turns": v["model_turns"],
                    f"{tag}_elapsed_s": v["elapsed_s"],
                    f"{tag}_evidence": v["evidence_check_status"],
                    f"{tag}_format_retries": v["format_retries"],
                    f"{tag}_truncated": v["truncated_calls"],
                    f"{tag}_synthesis": v["synthesis_status"],
                })
            w.writerow(out_row)

    # Markdown report
    L = ["# §14.164 第二阶段：12 张代表样本真实深判 C/D 对照", "",
         f"- generated_at: {payload['generated_at']}",
         f"- rounds present: C={c_rounds}, D={d_rounds}",
         "- model: Qwen3-VL-8B-Instruct 0c351dd0 BF16, greedy, non-thinking; "
         "investigation 2048 / synthesis 1024; same expert cache (probe_cache "
         "sha16 b539b2a223e695a6); same 12-image manifest as §14.163.",
         "- A = §14.163 repaired Transformers serial; B = §14.163 repaired "
         "vLLM 0.13 c4 + Prefix Cache on (plus §14.162 B1-B3 repeats); "
         "C = new vLLM 0.35 c4 + Prefix Cache on, BI off; D = same new vLLM "
         "0.35 c4 + Prefix Cache on, BI on (D4 reversed submission order).", ""]
    L += ["## 1. 逐轮汇总指标", "",
          "| run | n | overall正确 | local正确 | both | bbox IoU/hit | mask IoU | evidence非pass/行 | format重试 | trunc | protocol_viol | vvf | budget_exh | synthesis完成 | elapsed mean/sum s | expert calls mean | PIM率 |",
          "|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|"]
    order_names = ["A_14163_serial", "B_14163_vllm013_c4_pc"] + c_rounds + d_rounds
    for name in order_names:
        if name not in runs:
            continue
        m = runs[name]["metrics"]; a = m["accuracy"]; e = m["evidence"]
        f = m["format"]; t = m["timing"]; ex = m["expert_calls"]
        syn_ok = f["synthesis_status_counts"].get("completed", 0)
        L.append(
            f"| {name} | {m['n']} | {a['overall_correct']}/{m['n']} ({a['overall_correct_rate']}) | "
            f"{a['local_correct']}/{m['n']} ({a['local_correct_rate']}) | {a['both_correct']}/{m['n']} | "
            f"{a['iou_bbox_mean_zero_imputed']}/{a['iou_bbox_hit_rate']} | "
            f"{a['iou_mask_mean_zero_imputed']} | {e['nonpass_sessions']}/{e['runtime_findings_rows']} | "
            f"{f['format_retries_sum']} | {f['truncated_calls_sum']} | "
            f"{f['protocol_violations_sum']} | {f['verdict_validation_failed_n']} | "
            f"{f['budget_exhausted_n']} | {syn_ok}/{m['n']} | "
            f"{t['elapsed_mean_s']}/{t['elapsed_sum_s']} | {ex['call_count_mean']} | "
            f"{ex['pim_called_rate']} |")
    L += ["", "## 2. 会话层面可复现性（同一后端自身重复运行）", "",
          "| group | repeats | overall标签一致 | local标签一致 | 联合标签一致 | 首调一致 | 完整调用路径一致 | 模型轮次一致 | bbox一致 | 原始文本全同 | 生成token全同 | 合成状态一致 | 证据检查状态一致 |",
          "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for name, r in repro.items():
        s = r["summary"]
        L.append(
            f"| {name} | {s['repeats_n']} | {s['verdict_consistent']}/{s['n']} ({s['verdict_consistent_rate']}) | "
            f"{s['local_consistent']}/{s['n']} ({s['local_consistent_rate']}) | "
            f"{s['joint_consistent']}/{s['n']} ({s['joint_consistent_rate']}) | "
            f"{s['first_tool_consistent']}/{s['n']} ({s['first_tool_consistent_rate']}) | "
            f"{s['order_consistent']}/{s['n']} ({s['order_consistent_rate']}) | "
            f"{s['model_turns_consistent']}/{s['n']} ({s['model_turns_consistent_rate']}) | "
            f"{s['bbox_consistent']}/{s['n']} ({s['bbox_consistent_rate']}) | "
            f"{s['raw_text_all_equal']}/{s['n']} ({s['raw_text_all_equal_rate']}) | "
            f"{s['generated_token_all_equal']}/{s['n']} ({s['generated_token_all_equal_rate']}) | "
            f"{s['synthesis_status_consistent']}/{s['n']} | "
            f"{s['evidence_check_status_consistent']}/{s['n']} |")
    L += ["", "### 2.1 成对一致率（所有重复对聚合；含不同提交顺序的 D）", "",
          "| group | 标签 pair | 路径 pair | 轮次 pair | bbox pair | 文本 pair | token pair |",
          "|---|---:|---:|---:|---:|---:|---:|"]
    for name, r in repro.items():
        p = r["summary"]["pairwise"]
        def f(pk):
            x = p[pk]; return f"{x['equal']}/{x['total']} ({x['rate']})"
        L.append(f"| {name} | {f('joint')} | {f('order')} | {f('model_turns')} | {f('bboxes')} | {f('raw_texts')} | {f('token_lists')} |")
    L += ["", "## 3. 与 A/B 对照及性能（墙钟、吞吐、缓存、GPU）", "",
          "| run | total wall s | cold start s | batch elapsed s | images/h(total/batch) | elapsed mean s | TTFT mean s | decode tok/s mean | agg decode tok/s | agg prefill tok/s | prefix hit(server/client) | GPU util mean/max % | GPU mem max MB | 总墙钟加速 vs A | batch加速 vs A elapsed |",
          "|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|"]
    for name in order_names:
        if name not in runs:
            continue
        m = runs[name]["metrics"]; w = m["wall"]; pf = m["perf"]; gpu = m["gpu"] or {}
        pc = m.get("prefix_cache") or {}
        cmp = comparisons.get(name, {})
        L.append(
            f"| {name} | {w.get('total_wall_s')} | {w.get('cold_start_s')} | {w.get('batch_elapsed_s')} | "
            f"{w.get('images_per_hour_total_wall')}/{w.get('images_per_hour_batch_elapsed')} | "
            f"{w.get('session_elapsed_mean_s')} | {pf.get('ttft_s_mean')} | {pf.get('decode_tokens_per_s_mean')} | "
            f"{pf.get('aggregate_decode_tokens_per_s')} | {pf.get('aggregate_prefill_input_tokens_per_s_approx')} | "
            f"{pc.get('hit_ratio')}/{pf.get('client_cache_hit_ratio')} | "
            f"{gpu.get('gpu_util_mean')}/{gpu.get('gpu_util_max')} | {gpu.get('mem_used_mb_max')} | "
            f"{cmp.get('speedup_total_wall_vs_A14163')} | {cmp.get('speedup_batch_vs_A14163_elapsed_sum')} |")
    L += ["", "### 3.0 不同后端同图标签/路径一致数（12 张；仅对照，不要求逐字相同）", "",
          "| pair | n | verdict同 | local同 | joint同 | order同 | bbox同 |",
          "|---|---:|---:|---:|---:|---:|---:|"]
    for pair, v in cross_backend.items():
        L.append(f"| {pair} | {v['n']} | {v['verdict_equal']} | {v['local_equal']} | "
                 f"{v['joint_equal']} | {v['order_equal']} | {v['bbox_equal']} |")
    L += ["", "### 3.1 C/D 分组均值与 BI 开销", "",
          f"- group averages: `{json.dumps(group_avg, ensure_ascii=False)}`",
          f"- BI overhead D(same order) vs C: `{json.dumps(overhead, ensure_ascii=False)}`", ""]
    L += ["## 4. C/D 证据检查、格式/修复、预算与 synthesis", ""]
    for name in c_rounds + d_rounds:
        if name not in runs:
            continue
        m = runs[name]["metrics"]; e = m["evidence"]; f = m["format"]; gm = m["group_meta_summary"]
        L.append(f"### {name}")
        L.append(f"- server: BI={gm.get('bi_enabled')} version={gm.get('vllm_version')} "
                 f"attention={gm.get('attention_backend_requested')} "
                 f"log_attention={(gm.get('server_log_info') or {}).get('attention_backend')} "
                 f"log_fa_version={(gm.get('server_log_info') or {}).get('flash_attn_version')} "
                 f"engine_core_env={gm.get('engine_core_env')}")
        L.append(f"- evidence: {e['status_counts']} nonpass={e['nonpass_sessions']} rows={e['runtime_findings_rows']}")
        for d in e["nonpass_details"]:
            L.append(f"  - `{d['sample_id']}` {d['status']}: {json.dumps(d['rows'], ensure_ascii=False)[:800]}")
        L.append(f"- format: retries={f['format_retries_sum']}, trunc={f['truncated_calls_sum']}, "
                 f"protocol_violations={f['protocol_violations_sum']}, repairs={f['repairs_n']}, "
                 f"repair_content_changed={f['repair_content_changed_n']}, "
                 f"diag_client={f['format_diagnoses_client']}, diag_controller={f['format_diagnoses_controller']}, "
                 f"vvf={f['verdict_validation_failed_n']}, budget_exhausted={f['budget_exhausted_n']}, "
                 f"halting={f['halting_reason_counts']}, synthesis={f['synthesis_status_counts']}, "
                 f"inv_budget={f['investigation_max_new_tokens_counts']}, "
                 f"syn_budget={f['synthesis_max_new_tokens_counts']}")
        L.append(f"- expert calls: sum={m['expert_calls']['call_count_sum']} mean={m['expert_calls']['call_count_mean']} "
                 f"orders={m['expert_calls']['order_counts']} PIM={m['expert_calls']['pim_called_n']}/{m['n']}")
    L += ["", "## 5. 逐样本 C/D 结果", "",
          "| sample | truth | A14163 | B14163 | " + " | ".join(c_rounds + d_rounds) + " |",
          "|---|---|---|---|" + "---|" * len(c_rounds + d_rounds)]
    for row in per_sample:
        def lab(rn):
            v = row["runs"].get(rn)
            if not v:
                return "—"
            return f"{v['verdict']}/{v['local_manipulation']} [{v['evidence_check_status']}]"
        L.append(f"| `{row['sample_id']}` | {row['label']}/{row['local_manipulation']} | "
                 f"{lab('A_14163_serial')} | {lab('B_14163_vllm013_c4_pc')} | "
                 + " | ".join(lab(rn) for rn in c_rounds + d_rounds) + " |")
    (OUT / "validation_comparison_14164.md").write_text(
        "\n".join(L) + "\n", encoding="utf-8")
    print(json.dumps({
        "out": str(OUT),
        "rounds_present": {"C": c_rounds, "D": d_rounds},
        "repro_keys": list(repro),
        "group_avg_keys": list(group_avg),
        "overhead": overhead,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
