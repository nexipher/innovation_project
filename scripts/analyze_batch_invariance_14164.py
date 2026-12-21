#!/usr/bin/env python3
"""§14.164 Stage 1 analysis: fixed-request batch invariance off vs on."""
from __future__ import annotations

import csv
import json
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

EXP = ROOT / "sft_data/inference_acceleration_14164_20261221"
STAGE1 = EXP / "fixed_requests_stage1"
OUT = EXP / "analysis"
CONDITIONS = ["single_cold", "hot_cache", "concurrent2", "concurrent4",
              "order_changed", "mixed_length"]
COND_LABEL = {
    "single_cold": "单请求独立推理（冷缓存）",
    "hot_cache": "相同请求热缓存重放",
    "concurrent2": "并发2",
    "concurrent4": "并发4",
    "order_changed": "并发4改变顺序（逆序）",
    "mixed_length": "不同长度上下文成对并发",
}


def load_json(p, default=None):
    p = Path(p)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def load_jsonl(p):
    out = []
    p = Path(p)
    if not p.exists():
        return out
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            out.append(json.loads(line))
    return out


def mean(xs):
    xs = [float(x) for x in xs if x is not None]
    return round(sum(xs) / len(xs), 4) if xs else None


def median(xs):
    xs = [float(x) for x in xs if x is not None]
    return round(statistics.median(xs), 4) if xs else None


def rnd(v, n=4):
    if v is None or isinstance(v, bool):
        return v
    if isinstance(v, int):
        return v
    return round(float(v), n)


def sig_action(r):
    p = r.get("parsed") or {}
    calls = p.get("calls") or []
    canon_calls = []
    for c in calls:
        if isinstance(c, list):
            canon_calls.append(json.dumps(c, ensure_ascii=False, sort_keys=True))
        else:
            canon_calls.append(json.dumps(c, ensure_ascii=False, sort_keys=True))
    return {
        "action_violation": p.get("action_violation"),
        "calls": tuple(canon_calls),
        "has_verdict": bool(p.get("has_verdict")),
        "verdict": p.get("verdict"),
        "local_manipulation": p.get("local_manipulation"),
        "bboxes": tuple(tuple(x) for x in (p.get("bboxes") or [])),
    }


def first_div(a, b):
    n = min(len(a), len(b))
    i = 0
    while i < n and a[i] == b[i]:
        i += 1
    return i


def run_timing_stats(run):
    rm = run.get("response_metrics") or {}
    ct = run.get("client_timing") or {}
    pt = run.get("prompt_tokens") or 0
    ctok = run.get("completion_tokens") or 0
    ttft_ms = rm.get("time_to_first_token_ms")
    gen_ms = rm.get("generation_time_ms")
    tps = rm.get("tokens_per_second")
    decode_ms = None
    decode_tps = None
    if ttft_ms is not None and gen_ms is not None:
        # generation_time_ms includes prefill+decode in vLLM per-request metrics
        decode_ms = max(1e-6, gen_ms - ttft_ms)
        if ctok and ctok > 1:
            decode_tps = round((ctok - 1) / (decode_ms / 1000.0), 4)
    prefill_tps = None
    if ttft_ms and ttft_ms > 0 and pt:
        prefill_tps = round(pt / (ttft_ms / 1000.0), 2)
    return {
        "client_wall_s": ct.get("client_wall_s"),
        "ttft_ms": ttft_ms,
        "generation_time_ms": gen_ms,
        "tokens_per_second_reported": tps,
        "mean_itl_ms": rm.get("mean_itl_ms"),
        "queue_time_ms": rm.get("queue_time_ms"),
        "decode_tokens_per_s_calc": decode_tps,
        "prefill_tokens_per_s_calc": prefill_tps,
        "prompt_tokens": pt,
        "completion_tokens": ctok,
        "cached_tokens": run.get("cached_tokens"),
        "created_cache_tokens": run.get("created_cache_tokens"),
    }


def pair_compare(a, b):
    ta = tuple(a.get("token_ids") or [])
    tb = tuple(b.get("token_ids") or [])
    sa, sb = sig_action(a), sig_action(b)
    return {
        "token_equal": ta == tb,
        "text_equal": (a.get("raw_text") or "") == (b.get("raw_text") or ""),
        "action_equal": sa == sb,
        "calls_equal": sa["calls"] == sb["calls"],
        "verdict_equal": sa["verdict"] == sb["verdict"],
        "local_equal": sa["local_manipulation"] == sb["local_manipulation"],
        "bbox_equal": sa["bboxes"] == sb["bboxes"],
        "first_divergence_token": None if ta == tb else first_div(ta, tb),
        "token_len_a": len(ta), "token_len_b": len(tb),
    }


def analyze_mode(mode):
    runs = load_jsonl(STAGE1 / mode / "runs.jsonl")
    summary = load_json(STAGE1 / mode / "stage1_mode_summary.json", {}) or {}
    meta = summary.get("server_meta") or load_json(
        STAGE1 / mode / "vllm_server_meta.json", {}) or {}
    if meta.get("log_path") and Path(meta["log_path"]).exists():
        try:
            from vllm_14164_common import parse_server_log_info
            meta["log_info"] = parse_server_log_info(Path(meta["log_path"]))
        except Exception:  # noqa: BLE001
            pass
    by_req = defaultdict(dict)
    by_req_cond = defaultdict(lambda: defaultdict(list))
    for r in runs:
        by_req[r["request_id"]][r["condition"]] = r
        by_req_cond[r["request_id"]][r["condition"]].append(r)
    req_ids = sorted(by_req)

    pair_rows = []
    per_req = []
    div_cases = []
    for rid in req_ids:
        cond_map = by_req[rid]
        avail = [c for c in CONDITIONS if c in cond_map]
        runs_list = [cond_map[c] for c in avail]
        pairs = []
        for i in range(len(runs_list)):
            for j in range(i + 1, len(runs_list)):
                pc = pair_compare(runs_list[i], runs_list[j])
                pc.update({"request_id": rid, "condition_a": avail[i],
                           "condition_b": avail[j]})
                pairs.append(pc)
                pair_rows.append(pc)
                if not pc["token_equal"]:
                    div_cases.append({
                        "request_id": rid, "condition_a": avail[i],
                        "condition_b": avail[j],
                        "first_divergence_token": pc["first_divergence_token"],
                        "token_len_a": pc["token_len_a"],
                        "token_len_b": pc["token_len_b"],
                    })
        base = cond_map.get("single_cold")
        vs_base = {}
        if base:
            for c in avail:
                if c == "single_cold":
                    continue
                vs_base[c] = pair_compare(base, cond_map[c])
        per_req.append({
            "request_id": rid,
            "category": (runs_list[0].get("category") if runs_list else None),
            "conditions_available": avail,
            "token_sequence_all_equal": all(p["token_equal"] for p in pairs),
            "text_all_equal": all(p["text_equal"] for p in pairs),
            "action_all_equal": all(p["action_equal"] for p in pairs),
            "distinct_token_sequences": len({tuple(r.get("token_ids") or []) for r in runs_list}),
            "distinct_texts": len({r.get("raw_text") or "" for r in runs_list}),
            "distinct_actions": len({json.dumps(sig_action(r), ensure_ascii=False, sort_keys=True)
                                     for r in runs_list}),
            "vs_single_cold": vs_base,
            "cold_vs_hot": (pair_compare(base, cond_map["hot_cache"])
                            if base and "hot_cache" in cond_map else None),
            "pairwise_pairs": len(pairs),
            "pairwise_token_equal_n": sum(p["token_equal"] for p in pairs),
            "pairwise_text_equal_n": sum(p["text_equal"] for p in pairs),
            "pairwise_action_equal_n": sum(p["action_equal"] for p in pairs),
            "token_lengths": {c: len(cond_map[c].get("token_ids") or []) for c in avail},
            "raw_text_lens": {c: len(cond_map[c].get("raw_text") or "") for c in avail},
            "cache": {
                "cold_cached_tokens": (base.get("cached_tokens") if base else None),
                "hot_cached_tokens": (cond_map["hot_cache"].get("cached_tokens")
                                      if "hot_cache" in cond_map else None),
                "cold_prompt_tokens": (base.get("prompt_tokens") if base else None),
                "hot_prompt_tokens": (cond_map["hot_cache"].get("prompt_tokens")
                                      if "hot_cache" in cond_map else None),
            },
        })

    n_pairs = len(pair_rows)
    agg = {
        "pairs_total": n_pairs,
        "token_equal_pairs": sum(p["token_equal"] for p in pair_rows),
        "token_equal_pair_rate": rnd(sum(p["token_equal"] for p in pair_rows) / n_pairs) if n_pairs else None,
        "text_equal_pairs": sum(p["text_equal"] for p in pair_rows),
        "text_equal_pair_rate": rnd(sum(p["text_equal"] for p in pair_rows) / n_pairs) if n_pairs else None,
        "action_equal_pairs": sum(p["action_equal"] for p in pair_rows),
        "action_equal_pair_rate": rnd(sum(p["action_equal"] for p in pair_rows) / n_pairs) if n_pairs else None,
        "calls_equal_pairs": sum(p["calls_equal"] for p in pair_rows),
        "verdict_equal_pairs": sum(p["verdict_equal"] for p in pair_rows),
        "local_equal_pairs": sum(p["local_equal"] for p in pair_rows),
        "bbox_equal_pairs": sum(p["bbox_equal"] for p in pair_rows),
        "requests_all_token_equal": sum(1 for r in per_req if r["token_sequence_all_equal"]),
        "requests_all_text_equal": sum(1 for r in per_req if r["text_all_equal"]),
        "requests_all_action_equal": sum(1 for r in per_req if r["action_all_equal"]),
        "requests_n": len(per_req),
        "requests_all_token_equal_rate": rnd(
            sum(1 for r in per_req if r["token_sequence_all_equal"]) / max(1, len(per_req))),
        "requests_all_text_equal_rate": rnd(
            sum(1 for r in per_req if r["text_all_equal"]) / max(1, len(per_req))),
        "requests_all_action_equal_rate": rnd(
            sum(1 for r in per_req if r["action_all_equal"]) / max(1, len(per_req))),
    }
    div_positions = [d["first_divergence_token"] for d in div_cases]
    agg["divergence_cases_n"] = len(div_cases)
    agg["divergence_first_token"] = {
        "min": min(div_positions) if div_positions else None,
        "median": median(div_positions),
        "max": max(div_positions) if div_positions else None,
        "histogram_le_10": sum(1 for x in div_positions if x <= 10),
        "histogram_le_100": sum(1 for x in div_positions if x <= 100),
    }

    # per-condition comparison to single_cold
    baseline_cond = {}
    for c in CONDITIONS:
        if c == "single_cold":
            continue
        items = [r["vs_single_cold"].get(c) for r in per_req
                 if r["vs_single_cold"].get(c)]
        if not items:
            continue
        baseline_cond[c] = {
            "n": len(items),
            "token_equal": sum(x["token_equal"] for x in items),
            "token_equal_rate": rnd(sum(x["token_equal"] for x in items) / len(items)),
            "text_equal": sum(x["text_equal"] for x in items),
            "action_equal": sum(x["action_equal"] for x in items),
            "calls_equal": sum(x["calls_equal"] for x in items),
            "verdict_equal": sum(x["verdict_equal"] for x in items),
            "bbox_equal": sum(x["bbox_equal"] for x in items),
            "first_divergence_tokens": [x["first_divergence_token"] for x in items
                                        if x["first_divergence_token"] is not None],
        }

    # timing/performance per condition
    cond_meta = (summary.get("condition_summaries") or {})
    timing = {}
    for c in CONDITIONS:
        rs = [r for r in runs if r["condition"] == c]
        if not rs:
            continue
        stats = [run_timing_stats(r) for r in rs]
        elapsed = cond_meta.get(c, {}).get("elapsed_s") if isinstance(cond_meta.get(c), dict) else None
        gen_sum = sum(int(s["completion_tokens"] or 0) for s in stats)
        prompt_sum = sum(int(s["prompt_tokens"] or 0) for s in stats)
        timing[c] = {
            "runs_n": len(rs),
            "client_wall_mean_s": mean(s["client_wall_s"] for s in stats),
            "client_wall_median_s": median(s["client_wall_s"] for s in stats),
            "client_wall_sum_s": rnd(sum(s["client_wall_s"] or 0 for s in stats)),
            "ttft_ms_mean": mean(s["ttft_ms"] for s in stats),
            "ttft_ms_median": median(s["ttft_ms"] for s in stats),
            "generation_time_ms_mean": mean(s["generation_time_ms"] for s in stats),
            "generation_time_ms_median": median(s["generation_time_ms"] for s in stats),
            "tokens_per_second_mean": mean(s["tokens_per_second_reported"] for s in stats),
            "decode_tokens_per_s_calc_mean": mean(s["decode_tokens_per_s_calc"] for s in stats),
            "prefill_tokens_per_s_calc_mean": mean(s["prefill_tokens_per_s_calc"] for s in stats),
            "mean_itl_ms_mean": mean(s["mean_itl_ms"] for s in stats),
            "queue_time_ms_mean": mean(s["queue_time_ms"] for s in stats),
            "completion_tokens_sum": gen_sum,
            "prompt_tokens_sum": prompt_sum,
            "cached_tokens_sum": sum(int(s["cached_tokens"] or 0) for s in stats),
            "condition_elapsed_s": elapsed,
            "condition_elapsed_s_effective": (
                elapsed if elapsed is not None
                else rnd(sum(s["client_wall_s"] or 0 for s in stats))),
            "aggregate_completion_tokens_per_s": (
                rnd(gen_sum / elapsed) if elapsed and elapsed > 0 else None),
            "aggregate_prompt_tokens_per_s": (
                rnd(prompt_sum / elapsed) if elapsed and elapsed > 0 else None),
            "gpu": (cond_meta.get(c, {}).get("gpu") if isinstance(cond_meta.get(c), dict) else None),
            "cached_tokens_list": [r.get("cached_tokens") for r in rs],
            "prompt_tokens_list": [r.get("prompt_tokens") for r in rs],
        }
    # server metrics prefix cache hit ratio per condition when both snapshots present
    for c in CONDITIONS:
        cm = cond_meta.get(c)
        if not isinstance(cm, dict):
            continue
        mb = cm.get("metrics_before") or {}
        ma = cm.get("metrics_after") or {}
        q0 = mb.get("vllm:prefix_cache_queries_total")
        q1 = ma.get("vllm:prefix_cache_queries_total")
        h0 = mb.get("vllm:prefix_cache_hits_total")
        h1 = ma.get("vllm:prefix_cache_hits_total")
        if q0 is not None and q1 is not None and q1 > q0:
            timing.setdefault(c, {})["server_prefix_cache_hit_ratio"] = rnd(
                ((h1 or 0) - (h0 or 0)) / (q1 - q0))
            timing[c]["server_prefix_cache_hits_delta"] = (h1 or 0) - (h0 or 0)
            timing[c]["server_prefix_cache_queries_delta"] = q1 - q0

    # cold/hot cache facts
    hot_cache = {
        "hot_cached_tokens_sum": sum(r.get("cached_tokens") or 0 for r in runs
                                     if r["condition"] == "hot_cache"),
        "hot_prompt_tokens_sum": sum(r.get("prompt_tokens") or 0 for r in runs
                                     if r["condition"] == "hot_cache"),
        "cold_cached_tokens_sum": sum(r.get("cached_tokens") or 0 for r in runs
                                      if r["condition"] == "single_cold"),
        "cold_prompt_tokens_sum": sum(r.get("prompt_tokens") or 0 for r in runs
                                      if r["condition"] == "single_cold"),
        "cold_vs_hot_equal_pairs": sum(
            1 for r in per_req if r.get("cold_vs_hot") and r["cold_vs_hot"]["token_equal"]),
        "n": len([r for r in per_req if r.get("cold_vs_hot")]),
    }
    hot_cache["hot_cache_hit_ratio"] = rnd(
        hot_cache["hot_cached_tokens_sum"] / max(1, hot_cache["hot_prompt_tokens_sum"]))

    meta_probes = {}
    for name in ("off", "on"):
        p = EXP / "environment" / f"bi_runtime_probe_{name}.json"
        if p.exists():
            d = load_json(p)
            meta_probes[name] = {
                "enabled": d.get("envs_flag_after"),
                "mode": d.get("batch_invariant_mode_after"),
                "device_capability": d.get("device_capability"),
                "arch_family": d.get("tuned_matmul_arch_family"),
                "linear_M1_vs_batch37_equal": (d.get("kernel_probe") or {}).get(
                    "linear_M1_vs_batch37_row0_equal"),
                "linear_max_abs_diff_batch37": (d.get("kernel_probe") or {}).get(
                    "linear_max_abs_diff_batch37"),
                "torch_flags": d.get("torch_flags"),
                "env_after": d.get("env_after"),
            }
    proc_envs = []
    for p in meta.get("process_tree") or []:
        if p.get("cmd") and any("EngineCore" in str(x) for x in p.get("cmd", [])):
            proc_envs.append({"pid": p.get("pid"), "env_selected": p.get("env_selected") or {}})
    bi_evidence = {
        "server_cmd_bi_env": (meta.get("env_selected") or {}).get("VLLM_BATCH_INVARIANT"),
        "engine_core_env": proc_envs,
        "server_log_info": meta.get("log_info"),
        "runtime_probes": meta_probes,
        "processor_prompt_match_all_runs": all(
            r.get("server_prompt_matches_local") for r in runs),
        "server_prompt_mismatch_n": sum(
            1 for r in runs if not r.get("server_prompt_matches_local")),
        "prompt_token_ids_unique_per_request": {},
    }
    # simpler prompt hash uniqueness across all runs per request
    for rid in req_ids:
        hs = {r.get("server_prompt_token_ids_sha16")
              for r in runs if r["request_id"] == rid}
        bi_evidence["prompt_token_ids_unique_per_request"][rid] = len(hs)

    return {
        "mode": mode,
        "summary": agg,
        "baseline_condition_consistency": baseline_cond,
        "per_request": per_req,
        "divergence_cases": div_cases,
        "timing": timing,
        "hot_cold_cache": hot_cache,
        "bi_evidence": bi_evidence,
        "runs_n": len(runs),
        "server_cold_start_s": meta.get("cold_start_s"),
        "conditions_wall_s": summary.get("conditions_wall_s"),
        "total_wall_s": summary.get("total_wall_s"),
        "gpu_full": summary.get("gpu_full"),
        "server_meta_path": str((STAGE1 / mode / "vllm_server_meta.json").relative_to(ROOT)),
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = load_json(EXP / "fixed_requests/manifest.json", {}) or {}
    modes = {}
    for mode in ("off", "on"):
        if ((STAGE1 / mode / "runs.jsonl").exists()
                and (STAGE1 / mode / "stage1_mode_summary.json").exists()):
            modes[mode] = analyze_mode(mode)
    # on vs off overhead summary
    overhead = {}
    if "off" in modes and "on" in modes:
        for c in CONDITIONS:
            o = modes["off"]["timing"].get(c) or {}
            n = modes["on"]["timing"].get(c) or {}
            def ratio(a, b):
                if a is None or b in (None, 0):
                    return None
                return round(float(a) / float(b), 3)
            overhead[c] = {
                "cold_prefill_ttft_ms_ratio_on_over_off": ratio(
                    n.get("ttft_ms_mean"), o.get("ttft_ms_mean")),
                "generation_time_ms_ratio_on_over_off": ratio(
                    n.get("generation_time_ms_mean"), o.get("generation_time_ms_mean")),
                "client_wall_mean_ratio_on_over_off": ratio(
                    n.get("client_wall_mean_s"), o.get("client_wall_mean_s")),
                "tokens_per_second_mean_off_over_on": ratio(
                    o.get("tokens_per_second_mean"), n.get("tokens_per_second_mean")),
                "condition_elapsed_s_ratio_on_over_off": ratio(
                    n.get("condition_elapsed_s_effective"),
                    o.get("condition_elapsed_s_effective")),
                "aggregate_completion_tokens_per_s_off_over_on": ratio(
                    o.get("aggregate_completion_tokens_per_s"),
                    n.get("aggregate_completion_tokens_per_s")),
            }
    payload = {
        "schema": "inference_accel_164_stage1_analysis/1",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "manifest_requests_n": len(manifest.get("requests") or []),
        "modes": modes,
        "on_over_off_overhead": overhead,
        "categories": manifest.get("category_counts"),
    }
    (OUT / "batch_invariance_stage1.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # CSV per request/condition consistency
    with (OUT / "batch_invariance_stage1_requests.csv").open(
            "w", newline="", encoding="utf-8") as fh:
        fields = ["mode", "request_id", "category", "conditions_available",
                  "token_sequence_all_equal", "text_all_equal", "action_all_equal",
                  "distinct_token_sequences", "distinct_texts", "distinct_actions",
                  "cold_cached_tokens", "hot_cached_tokens", "cold_prompt_tokens",
                  "hot_prompt_tokens", "token_lengths", "raw_text_lens",
                  "vs_single_cold_json"]
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for mode in ("off", "on"):
            for r in (modes.get(mode, {}).get("per_request") or []):
                w.writerow({
                    "mode": mode, "request_id": r["request_id"],
                    "category": r["category"],
                    "conditions_available": ",".join(r["conditions_available"]),
                    "token_sequence_all_equal": r["token_sequence_all_equal"],
                    "text_all_equal": r["text_all_equal"],
                    "action_all_equal": r["action_all_equal"],
                    "distinct_token_sequences": r["distinct_token_sequences"],
                    "distinct_texts": r["distinct_texts"],
                    "distinct_actions": r["distinct_actions"],
                    "cold_cached_tokens": r["cache"]["cold_cached_tokens"],
                    "hot_cached_tokens": r["cache"]["hot_cached_tokens"],
                    "cold_prompt_tokens": r["cache"]["cold_prompt_tokens"],
                    "hot_prompt_tokens": r["cache"]["hot_prompt_tokens"],
                    "token_lengths": json.dumps(r["token_lengths"], ensure_ascii=False),
                    "raw_text_lens": json.dumps(r["raw_text_lens"], ensure_ascii=False),
                    "vs_single_cold_json": json.dumps(r["vs_single_cold"], ensure_ascii=False),
                })
    # Markdown
    L = ["# §14.164 第一阶段：固定请求 Batch Invariance 验证", "",
         f"- generated_at: {payload['generated_at']}",
         f"- fixed requests: {len(manifest.get('requests') or [])} "
         f"({manifest.get('category_counts')})",
         "- vLLM 0.35.0, Qwen3-VL-8B-Instruct 0c351dd0 BF16, greedy temperature=0, "
         "investigation 2048 / synthesis 1024, FLASH_ATTN + chunked prefill + "
         "Prefix Cache on, fresh server per BI mode.", ""]
    L += ["## 1. 固定请求层面一致性", "",
          "| BI | runs | pairs | token seq 一致(pair) | text 一致(pair) | action 一致(pair) | calls | verdict | bbox | 全部条件token一致(request) | 全部条件text一致 | 首次分歧token(min/median/max) | 请求prompt token匹配本地 |",
          "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|"]
    for mode in ("off", "on"):
        if mode not in modes:
            continue
        m = modes[mode]; s = m["summary"]
        div = s["divergence_first_token"]
        L.append(
            f"| {mode} | {m['runs_n']} | {s['pairs_total']} | "
            f"{s['token_equal_pairs']}/{s['pairs_total']} ({s['token_equal_pair_rate']}) | "
            f"{s['text_equal_pairs']}/{s['pairs_total']} ({s['text_equal_pair_rate']}) | "
            f"{s['action_equal_pairs']}/{s['pairs_total']} ({s['action_equal_pair_rate']}) | "
            f"{s['calls_equal_pairs']}/{s['pairs_total']} | "
            f"{s['verdict_equal_pairs']}/{s['pairs_total']} | "
            f"{s['bbox_equal_pairs']}/{s['pairs_total']} | "
            f"{s['requests_all_token_equal']}/{s['requests_n']} ({s['requests_all_token_equal_rate']}) | "
            f"{s['requests_all_text_equal']}/{s['requests_n']} | "
            f"{div['min']}/{div['median']}/{div['max']} | "
            f"{m['bi_evidence']['server_prompt_mismatch_n']} mismatch |")
    L += ["", "## 2. 相对单请求冷缓存的逐条件一致性", "",
          "| BI | condition | n | token一致 | text一致 | action一致 | calls/verdict/bbox一致 | 首次分歧token列表 |",
          "|---|---|---:|---:|---:|---:|---|---|"]
    for mode in ("off", "on"):
        if mode not in modes:
            continue
        for c, st in modes[mode]["baseline_condition_consistency"].items():
            L.append(f"| {mode} | {c} | {st['n']} | {st['token_equal']}/{st['n']} | "
                     f"{st['text_equal']}/{st['n']} | {st['action_equal']}/{st['n']} | "
                     f"{st['calls_equal']}/{st['verdict_equal']}/{st['bbox_equal']} | "
                     f"{st['first_divergence_tokens'][:12]} |")
    L += ["", "## 3. 缓存冷/热与耗时/吞吐/GPU", ""]
    for mode in ("off", "on"):
        if mode not in modes:
            continue
        m = modes[mode]; hc = m["hot_cold_cache"]
        L.append(f"### BI {mode}")
        L.append(f"- server cold start: {m['server_cold_start_s']}s; "
                 f"conditions wall: {m['conditions_wall_s']}s; total wall: {m['total_wall_s']}s")
        L.append(f"- cold single cached_tokens sum={hc['cold_cached_tokens_sum']}/"
                 f"{hc['cold_prompt_tokens_sum']} (ratio "
                 f"{round(hc['cold_cached_tokens_sum']/max(1,hc['cold_prompt_tokens_sum']),4)}); "
                 f"hot_cache cached_tokens sum={hc['hot_cached_tokens_sum']}/"
                 f"{hc['hot_prompt_tokens_sum']} (ratio {hc['hot_cache_hit_ratio']}); "
                 f"cold-vs-hot equal {hc['cold_vs_hot_equal_pairs']}/{hc['n']}")
        L.append("")
        L.append("| condition | runs | wall mean/median/sum s | TTFT mean ms | gen time mean ms | tok/s reported mean | decode tok/s calc mean | prefill tok/s calc mean | cond elapsed s | agg completion tok/s | server prefix cache hit | gpu util mean/max | gpu mem max MB |")
        L.append("|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|")
        for c in CONDITIONS:
            if c not in m["timing"]:
                continue
            t = m["timing"][c]; g = t.get("gpu") or {}
            L.append(
                f"| {c} | {t['runs_n']} | {t['client_wall_mean_s']}/{t['client_wall_median_s']}/{t['client_wall_sum_s']} | "
                f"{t['ttft_ms_mean']} | {t['generation_time_ms_mean']} | "
                f"{t['tokens_per_second_mean']} | {t['decode_tokens_per_s_calc_mean']} | "
                f"{t['prefill_tokens_per_s_calc_mean']} | {t['condition_elapsed_s_effective']} | "
                f"{t['aggregate_completion_tokens_per_s']} | "
                f"{t.get('server_prefix_cache_hit_ratio')} | "
                f"{g.get('gpu_util_mean')}/{g.get('gpu_util_max')} | "
                f"{g.get('mem_used_mb_max')} |")
        L.append("")
    if overhead:
        L += ["## 4. BI on 相对 off 的性能代价", "",
              "| condition | TTFT 倍率 | generation time 倍率 | client wall 倍率 | 吞吐倍率(off/on) | 条件墙钟倍率 |",
              "|---|---:|---:|---:|---:|---:|"]
        for c, o in overhead.items():
            L.append(f"| {c} | {o['cold_prefill_ttft_ms_ratio_on_over_off']} | "
                     f"{o['generation_time_ms_ratio_on_over_off']} | "
                     f"{o['client_wall_mean_ratio_on_over_off']} | "
                     f"{o['tokens_per_second_mean_off_over_on']} | "
                     f"{o['condition_elapsed_s_ratio_on_over_off']} |")
        L.append("")
    L += ["## 5. BI 实际生效证据", ""]
    for mode in ("off", "on"):
        if mode not in modes:
            continue
        be = modes[mode]["bi_evidence"]
        L.append(f"### BI {mode}")
        L.append(f"- server command env VLLM_BATCH_INVARIANT={be['server_cmd_bi_env']}")
        L.append(f"- EngineCore env: {be['engine_core_env']}")
        L.append(f"- log info: attention={(be.get('server_log_info') or {}).get('attention_backend')}, "
                 f"flash_attn_version={(be.get('server_log_info') or {}).get('flash_attn_version')}, "
                 f"architecture={(be.get('server_log_info') or {}).get('resolved_architecture')}, "
                 f"batch_invariant_log_lines={(be.get('server_log_info') or {}).get('batch_invariant_log_lines')}")
        L.append(f"- runtime probe: {json.dumps(be['runtime_probes'].get(mode), ensure_ascii=False)}")
        L.append(f"- prompt token IDs match local processor all runs? "
                 f"{be['processor_prompt_match_all_runs']}, mismatches={be['server_prompt_mismatch_n']}, "
                 f"unique prompt hashes per request={be['prompt_token_ids_unique_per_request']}")
        L.append("")
    L += ["## 6. 逐请求一致性", "",
          "| BI | request | category | distinct token seq/text/action | token all equal | text all equal | action all equal | cold/hot cached tokens | token lengths |",
          "|---|---|---|---|---|---|---|---|---|"]
    for mode in ("off", "on"):
        if mode not in modes:
            continue
        for r in modes[mode]["per_request"]:
            L.append(f"| {mode} | `{r['request_id']}` | {r['category']} | "
                     f"{r['distinct_token_sequences']}/{r['distinct_texts']}/{r['distinct_actions']} | "
                     f"{r['token_sequence_all_equal']} | {r['text_all_equal']} | {r['action_all_equal']} | "
                     f"{r['cache']['cold_cached_tokens']}/{r['cache']['hot_cached_tokens']} | "
                     f"{r['token_lengths']} |")
    L += ["", "## 7. 分歧样本明细（前 80 条）", "",
          "| BI | request | condition A | condition B | first diff token | len A/B |",
          "|---|---|---|---|---:|---|"]
    for mode in ("off", "on"):
        if mode not in modes:
            continue
        for d in modes[mode]["divergence_cases"][:80]:
            L.append(f"| {mode} | `{d['request_id']}` | {d['condition_a']} | "
                     f"{d['condition_b']} | {d['first_divergence_token']} | "
                     f"{d['token_len_a']}/{d['token_len_b']} |")
    (OUT / "batch_invariance_stage1.md").write_text(
        "\n".join(L) + "\n", encoding="utf-8")
    print(json.dumps({
        "modes_present": list(modes),
        "off_summary": modes.get("off", {}).get("summary"),
        "on_summary": modes.get("on", {}).get("summary"),
        "overhead": overhead,
        "out": str(OUT),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
