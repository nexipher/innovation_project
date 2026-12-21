#!/usr/bin/env python3
"""§14.164 Stage 1: fixed-request vLLM 0.35 batch-invariance validation.

Starts two fresh servers (same configuration and checkpoint): BI off
(VLLM_BATCH_INVARIANT=0) and BI on (VLLM_BATCH_INVARIANT=1). Runs the same
fixed requests (exact saved messages/images/prompt tokens) under:
  single_cold, hot_cache, concurrent2, concurrent4, order_changed, mixed_length
and records full output token IDs/text, parsed actions/verdict/bbox, cache
counters, timing, GPU metrics and server/env evidence.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from mllm.perf_profile import GpuSampler  # noqa: E402
from vllm_14164_common import (  # noqa: E402
    EXP_ROOT, chat_completion, load_fixed_request, load_json, now_iso,
    reset_caches, scrape_metrics, start_server, stop_server,
    summarize_output, write_json,
)

OUT = EXP_ROOT / "fixed_requests_stage1"
FIXED = EXP_ROOT / "fixed_requests"


def _sha16_text(text):
    return hashlib.sha256(str(text or "").encode("utf-8")).hexdigest()[:16]


def _sha16_ids(ids):
    if ids is None:
        return None
    return hashlib.sha256(
        json.dumps([int(x) for x in ids]).encode("utf-8")).hexdigest()[:16]


def _reset_until_ok(base_url, attempts=8):
    history = []
    for i in range(attempts):
        res = reset_caches(base_url)
        history.append(res)
        ok = (res.get("reset_prefix_cache", {}).get("status_code") == 200
              and (res.get("reset_prefix_cache", {}).get("body") or {}).get("success") is True)
        if ok:
            return res, history
        time.sleep(0.5)
    return history[-1], history


class Recorder:
    def __init__(self, out_dir: Path, requests: dict):
        self.out_dir = out_dir
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.requests = requests
        self.runs_path = out_dir / "runs.jsonl"
        self.events_path = out_dir / "events.jsonl"
        self._lock = threading.Lock()
        self.runs_path.write_text("", encoding="utf-8")
        self.events_path.write_text("", encoding="utf-8")
        self.count = 0

    def _append(self, path: Path, obj):
        with self._lock:
            with path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(obj, ensure_ascii=False) + "\n")

    def event(self, event: dict):
        self._append(self.events_path, {"t_wall": time.time(), **event})

    def record(self, *, mode: str, condition: str, request_id: str,
               payload: dict, resp: dict, timing: dict, extra: dict):
        row = self.requests[request_id]
        req = row["request"]
        ch = (resp.get("choices") or [{}])[0]
        content = ((ch.get("message") or {}).get("content") or "")
        token_ids = ch.get("token_ids")
        prompt_ids = resp.get("prompt_token_ids")
        usage = resp.get("usage") or {}
        ptd = usage.get("prompt_tokens_details") or {}
        expected_ids = req["prompt_token_ids"]
        prompt_match = (prompt_ids == expected_ids)
        first_prompt_diff = None
        if not prompt_match and isinstance(prompt_ids, list):
            a, b = prompt_ids, expected_ids
            i = 0
            while i < min(len(a), len(b)) and a[i] == b[i]:
                i += 1
            first_prompt_diff = i
        summary = summarize_output(content)
        rec = {
            "schema": "inference_accel_164_fixed_run/1",
            "mode": mode, "condition": condition, "request_id": request_id,
            "category": row["manifest"]["category"],
            "sample_id": req["sample_id"],
            "sequence_index": extra.get("sequence_index"),
            "submission_order": extra.get("submission_order"),
            "pair_id": extra.get("pair_id"),
            "partner_request_id": extra.get("partner_request_id"),
            "partner_input_tokens": extra.get("partner_input_tokens"),
            "input_tokens_local": req["local_input_stats"]["input_tokens"],
            "images_attached": req["local_input_stats"]["pil_images_attached"],
            "max_new_tokens": req["max_new_tokens"],
            "raw_text": content,
            "raw_text_sha16": _sha16_text(content),
            "raw_text_len": len(content),
            "token_ids": token_ids,
            "token_ids_n": len(token_ids) if isinstance(token_ids, list) else None,
            "token_ids_sha16": _sha16_ids(token_ids),
            "finish_reason": ch.get("finish_reason"),
            "stop_reason": ch.get("stop_reason"),
            "prompt_tokens": usage.get("prompt_tokens"),
            "completion_tokens": usage.get("completion_tokens"),
            "cached_tokens": ptd.get("cached_tokens"),
            "created_cache_tokens": ptd.get("created_cache_tokens"),
            "multimodal_tokens": ptd.get("multimodal_tokens"),
            "server_prompt_token_ids_n": len(prompt_ids) if isinstance(prompt_ids, list) else None,
            "server_prompt_token_ids_sha16": _sha16_ids(prompt_ids),
            "server_prompt_matches_local": prompt_match,
            "server_prompt_first_diff_index": first_prompt_diff,
            "usage": usage,
            "response_metrics": resp.get("metrics"),
            "client_timing": timing,
            "parsed": summary,
            "response_id": resp.get("id"),
            "extra": extra,
            "recorded_at": now_iso(),
        }
        self._append(self.runs_path, rec)
        with self._lock:
            self.count += 1
        return rec


def run_one(recorder: Recorder, *, mode: str, condition: str, request_id: str,
            base_url: str, idx: int, extra: dict | None = None):
    row = recorder.requests[request_id]
    payload = row["payload"]
    extra = dict(extra or {})
    extra["sequence_index"] = idx
    recorder.event({"event": "submit", "mode": mode, "condition": condition,
                    "request_id": request_id, "sequence_index": idx,
                    "extra": extra})
    resp, timing = chat_completion(base_url, payload)
    recorder.event({"event": "response", "mode": mode, "condition": condition,
                    "request_id": request_id, "sequence_index": idx,
                    "t_response": timing["t_response"],
                    "elapsed_s": timing["client_wall_s"]})
    return recorder.record(mode=mode, condition=condition, request_id=request_id,
                           payload=payload, resp=resp, timing=timing, extra=extra)


def run_mode(mode: str, bi_enabled: bool, request_ids: list[str], requests: dict,
             *, attention_backend="FLASH_ATTN", enable_per_request_metrics=True,
             dev_mode=True):
    out_dir = OUT / mode
    out_dir.mkdir(parents=True, exist_ok=True)
    recorder = Recorder(out_dir, requests)
    sampler = GpuSampler(0.25)
    sampler.start()
    t_start = time.perf_counter()
    base_url, proc, meta, log_f = start_server(
        out_dir, bi_enabled=bi_enabled,
        enable_per_request_metrics=enable_per_request_metrics,
        dev_mode=dev_mode, attention_backend=attention_backend)
    meta_metrics_after_start = scrape_metrics(base_url, out_dir / "metrics_after_start.txt")
    condition_summaries = {}
    t_conditions0 = time.perf_counter()
    try:
        # 1) single_cold + hot_cache, per request with full cache reset before cold
        for cond in ("single_cold", "hot_cache"):
            condition_summaries[cond] = {"requests": len(request_ids)}
        cold_runs = []
        hot_runs = []
        for idx, rq_id in enumerate(request_ids):
            reset_res, reset_hist = _reset_until_ok(base_url)
            recorder.event({"event": "cache_reset", "mode": mode,
                            "condition": "single_cold", "request_id": rq_id,
                            "reset": reset_res})
            rec_cold = run_one(recorder, mode=mode, condition="single_cold",
                               request_id=rq_id, base_url=base_url, idx=idx,
                               extra={"cache_reset_before": reset_res})
            cold_runs.append(rec_cold)
            # immediate replay on warm caches, no reset
            rec_hot = run_one(recorder, mode=mode, condition="hot_cache",
                              request_id=rq_id, base_url=base_url, idx=idx,
                              extra={"same_request_cold_run_before": True})
            hot_runs.append(rec_hot)
        condition_summaries["single_cold"] = {
            "requests": len(cold_runs),
            "cached_tokens": [r["cached_tokens"] for r in cold_runs],
            "prompt_tokens": [r["prompt_tokens"] for r in cold_runs],
            "server_prompt_matches_local": all(r["server_prompt_matches_local"] for r in cold_runs),
        }
        condition_summaries["hot_cache"] = {
            "requests": len(hot_runs),
            "cached_tokens": [r["cached_tokens"] for r in hot_runs],
            "prompt_tokens": [r["prompt_tokens"] for r in hot_runs],
            "cache_hit_ratio_mean": round(sum(
                (r["cached_tokens"] or 0) / max(1, r["prompt_tokens"] or 1)
                for r in hot_runs) / max(1, len(hot_runs)), 4),
        }

        # 2) concurrent2
        for cond, workers, order in (
            ("concurrent2", 2, list(request_ids)),
            ("concurrent4", 4, list(request_ids)),
            ("order_changed", 4, list(reversed(request_ids))),
        ):
            gs = GpuSampler(0.25); gs.start()
            reset_res, _ = _reset_until_ok(base_url)
            recorder.event({"event": "cache_reset", "mode": mode,
                            "condition": cond, "reset": reset_res})
            ms = scrape_metrics(base_url, out_dir / f"metrics_{cond}_before.txt")
            t0 = time.perf_counter()
            out = [None] * len(order)
            with ThreadPoolExecutor(max_workers=workers) as pool:
                futs = {}
                for seq, rq_id in enumerate(order):
                    recorder.event({"event": "queued", "mode": mode,
                                    "condition": cond, "request_id": rq_id,
                                    "sequence_index": seq})
                    futs[pool.submit(
                        run_one, recorder, mode=mode, condition=cond,
                        request_id=rq_id, base_url=base_url, idx=seq,
                        extra={"submission_order": order, "worker_count": workers})] = (seq, rq_id)
                for fut in as_completed(futs):
                    seq, rq_id = futs[fut]
                    out[seq] = fut.result()
            elapsed = round(time.perf_counter() - t0, 3)
            gpu = gs.stop()
            time.sleep(0.5)
            me = scrape_metrics(base_url, out_dir / f"metrics_{cond}_after.txt")
            condition_summaries[cond] = {
                "requests": len(out), "workers": workers,
                "order": order, "elapsed_s": elapsed,
                "reset": reset_res,
                "metrics_before": ms.get("metrics"),
                "metrics_after": me.get("metrics"),
                "gpu": gpu,
                "server_prompt_matches_local": all(r["server_prompt_matches_local"] for r in out),
                "cached_tokens": [r["cached_tokens"] for r in out],
            }

        # 3) mixed_length: concurrent batches of 2 pairing shortest vs longest.
        gs = GpuSampler(0.25); gs.start()
        reset_res, _ = _reset_until_ok(base_url)
        recorder.event({"event": "cache_reset", "mode": mode,
                        "condition": "mixed_length", "reset": reset_res})
        ms = scrape_metrics(base_url, out_dir / "metrics_mixed_length_before.txt")
        by_len = sorted(request_ids,
                        key=lambda rid: requests[rid]["request"]["local_input_stats"]["input_tokens"])
        pairs = []
        n = len(by_len)
        for i in range(n // 2):
            short = by_len[i]; long_ = by_len[n - 1 - i]
            pairs.append((short, long_))
        if n % 2:
            pairs.append((by_len[n // 2], None))
        t0 = time.perf_counter()
        mixed_out = []
        for pair_idx, (a, b) in enumerate(pairs):
            pair = [x for x in (a, b) if x is not None]
            with ThreadPoolExecutor(max_workers=len(pair)) as pool:
                futs = {}
                for seq, rq_id in enumerate(pair):
                    partner = b if rq_id == a else a
                    partner_tokens = (requests[partner]["request"]["local_input_stats"]["input_tokens"]
                                      if partner else None)
                    futs[pool.submit(
                        run_one, recorder, mode=mode, condition="mixed_length",
                        request_id=rq_id, base_url=base_url, idx=seq,
                        extra={"pair_id": pair_idx, "partner_request_id": partner,
                               "partner_input_tokens": partner_tokens,
                               "submission_order": pair})] = rq_id
                for fut in as_completed(futs):
                    mixed_out.append(fut.result())
        elapsed = round(time.perf_counter() - t0, 3)
        gpu = gs.stop()
        time.sleep(0.5)
        me = scrape_metrics(base_url, out_dir / "metrics_mixed_length_after.txt")
        condition_summaries["mixed_length"] = {
            "requests": len(mixed_out), "pairs": [list(p) for p in pairs],
            "elapsed_s": elapsed, "reset": reset_res,
            "metrics_before": ms.get("metrics"),
            "metrics_after": me.get("metrics"),
            "gpu": gpu,
            "server_prompt_matches_local": all(r["server_prompt_matches_local"] for r in mixed_out),
            "cached_tokens": [r["cached_tokens"] for r in mixed_out],
        }
    finally:
        try:
            gpu_full = sampler.stop()
        except Exception:  # noqa: BLE001
            gpu_full = {}
        try:
            meta_metrics_end = scrape_metrics(base_url, out_dir / "metrics_after_all.txt")
        except Exception:  # noqa: BLE001
            meta_metrics_end = {}
        stop_server(proc, log_f)
    total_wall = round(time.perf_counter() - t_start, 3)
    conditions_wall = round(time.perf_counter() - t_conditions0, 3)
    summary = {
        "schema": "inference_accel_164_stage1_mode/1",
        "mode": mode, "bi_enabled": bi_enabled,
        "requests_n": len(request_ids),
        "condition_summaries": condition_summaries,
        "server_meta": meta,
        "metrics_after_start": meta_metrics_after_start.get("metrics"),
        "metrics_after_all": meta_metrics_end.get("metrics"),
        "gpu_full": gpu_full,
        "total_wall_s": total_wall,
        "conditions_wall_s": conditions_wall,
        "runs_recorded": recorder.count,
        "finished_at": now_iso(),
    }
    write_json(out_dir / "stage1_mode_summary.json", summary)
    print(f"[stage1] mode={mode} done runs={recorder.count} "
          f"conds_wall={conditions_wall}s total_wall={total_wall}s", flush=True)
    return summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--modes", default="off,on",
                    help="comma-separated: off,on")
    ap.add_argument("--request-ids", default="",
                    help="optional comma-separated subset for smoke/debug")
    ap.add_argument("--attention-backend", default="FLASH_ATTN")
    args = ap.parse_args()
    manifest = load_json(FIXED / "manifest.json")
    rows = manifest["requests"]
    if args.request_ids:
        want = set(args.request_ids.split(","))
        rows = [r for r in rows if r["request_id"] in want]
    request_ids = [r["request_id"] for r in rows]
    requests = {}
    for row in rows:
        req, payload = load_fixed_request(EXP_ROOT, row)
        requests[row["request_id"]] = {
            "manifest": row, "request": req, "payload": payload,
        }
    modes = [m.strip() for m in args.modes.split(",") if m.strip()]
    results = {}
    for mode in modes:
        if mode not in ("off", "on"):
            raise SystemExit(f"unknown mode: {mode}")
        results[mode] = run_mode(
            mode, mode == "on", request_ids, requests,
            attention_backend=args.attention_backend)
    write_json(OUT / "stage1_run_index.json", {
        "schema": "inference_accel_164_stage1_index/1",
        "generated_at": now_iso(),
        "modes": {k: {"total_wall_s": v["total_wall_s"],
                      "runs_recorded": v["runs_recorded"],
                      "summary": str((OUT / k / "stage1_mode_summary.json").relative_to(EXP_ROOT))}
                  for k, v in results.items()},
    })
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
