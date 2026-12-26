#!/usr/bin/env python3
"""§14.199.10 analysis of the 40 real regression sessions (8 deep + 16 fast
+ 16 deep) vs §14.199.7 historical runs.

Uses the §14.199.8 corrected confusion-matrix module.  Read-only on raw
traces/records; writes only under the EXP10 analysis directory.
"""
from __future__ import annotations

import collections
import csv
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
EXP7 = ROOT / "sft_data/eval260_version_selection_14199_7"
EXP10 = ROOT / "sft_data/final_base_freeze_14199_10_20261226"
OUT = EXP10 / "analysis"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import analyze_eval260_vs_14199_7 as A7  # noqa: E402
import eval_metrics_confusion_14199_8 as M  # noqa: E402

STAGE1_IDS = [
    "e2928dc7d2111dc478cd", "67b90ce369425e70dd01",
    "6536ada654766bb961b3", "cd2cc0a2ca486160ad87",
    "3f2d77518d747525baf6", "aa47004b12ee417c71d1",
    "b82d43efc82e42278891", "310b6dc725250979af48",
]
STAGE2_IDS = [
    "60feddb8a8951dce484b", "a0f2c3291742ec7002bc",
    "9cf7935fef27d9d33044", "4749ec355dfd54067600",
    "379ce782c88dfbff9b1d", "3ba701d5c397cbe18696",
    "f64a15ab491e51e076f9", "f87b47b12359394a27e3",
    "bd726a6f5323fdb28f2e", "48296871a54e549f5c08",
    "05a66868a8c2ef3f261f", "57961eda3adda28d0c48",
    "9eb07ddcb1b4935de3f0", "f68a82ddc1f68abc8490",
    "8e9b87df00b439e563f7", "40d2f44ac7c8b8528ebd",
]


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def hash16(text):
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()[:16]


def jload(p, default=None):
    p = Path(p)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def jwrite(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n",
                 encoding="utf-8")


def wcsv(p, rows, fields=None):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    fields = fields or (list(rows[0].keys()) if rows else [])
    with p.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({
                k: ("" if r.get(k) is None else
                    json.dumps(r.get(k), ensure_ascii=False)
                    if isinstance(r.get(k), (dict, list)) else r.get(k))
                for k in fields})


def _records_from_dir(out_dir):
    p = Path(out_dir) / "records.json"
    if p.exists():
        d = jload(p, [])
        rows = d if isinstance(d, list) else d.get("records", [])
    else:
        p2 = Path(out_dir) / "records.jsonl"
        rows = ([json.loads(x) for x in p2.read_text(encoding="utf-8").splitlines()
                 if x.strip()] if p2.exists() else [])
    out = {}
    for r in rows:
        if isinstance(r, dict) and r.get("sample_id"):
            r = dict(r)
            r["_batch_dir"] = str(out_dir)
            out[str(r["sample_id"])] = r
    return out


def _features(canon, records, smap, mask_cache, pim_stage1):
    out = {}
    for sid, rec in records.items():
        if sid not in smap:
            continue
        f, notes = A7.extract_features(
            canon, sid, rec, smap[sid], mask_cache, pim_stage1=pim_stage1)
        f["_feature_notes"] = notes
        out[sid] = f
    return out


def _summary_block(rows, mode):
    labels = [r for r in rows if r.get("truth_overall") in ("Real", "Fake")]
    out = {
        "n": len(rows),
        "mode": mode,
        "formal": M.overall_class_metrics(
            labels, "formal_overall", "truth_overall"),
        "raw": M.overall_class_metrics(
            labels, "raw_overall", "truth_overall"),
        "verdict_counts": dict(collections.Counter(
            str(r.get("formal_overall")) for r in rows)),
        "raw_verdict_counts": dict(collections.Counter(
            str(r.get("raw_overall")) for r in rows)),
        "verdict_accepted_n": sum(1 for r in rows if r.get("verdict_accepted")),
        "system_failure_n": sum(1 for r in rows if r.get("system_failure")),
        "active_abstain_n": sum(
            1 for r in rows if r.get("formal_overall") == "Uncertain"
            and r.get("verdict_accepted")),
        "overall_state_counts": dict(collections.Counter(
            r.get("overall_state") for r in rows)),
        "local_state_counts": dict(collections.Counter(
            r.get("local_state") for r in rows)),
    }
    if mode == "deep":
        local_rows = [r for r in rows
                      if r.get("truth_local") in ("Tampered", "Not tampered")]
        out["local_formal"] = M.local_detection_metrics(
            local_rows, "formal_local", "truth_local")
        out["local_raw"] = M.local_detection_metrics(
            local_rows, "raw_local", "truth_local")
        edited = [r for r in local_rows if r.get("truth_local") == "Tampered"]
        loc_scope = [r for r in edited if r.get("mask_available")]
        ib = [r.get("iou_bbox_valid") for r in loc_scope]
        im = [r.get("iou_mask_valid") for r in loc_scope]
        ib0 = [float(x) if isinstance(x, (int, float)) else 0.0 for x in ib]
        im0 = [float(x) if isinstance(x, (int, float)) else 0.0 for x in im]
        out["localization"] = {
            "denominator_n": len(loc_scope),
            "iou_available_n": sum(1 for x in ib if isinstance(x, (int, float))),
            "iou_bbox_mean": round(sum(ib0) / len(ib0), 4) if ib0 else None,
            "iou_mask_mean": round(sum(im0) / len(im0), 4) if im0 else None,
            "hit_n": sum(1 for r in loc_scope if r.get("loc_hit_valid")),
            "hit_rate": (round(sum(1 for r in loc_scope
                                  if r.get("loc_hit_valid")) / len(loc_scope), 4)
                         if loc_scope else None),
        }
    else:
        out["local_formal"] = None
        out["local_raw"] = None
        out["localization"] = None
    # cost/engineering
    def sumf(key):
        return round(sum(float(r.get(key) or 0) for r in rows
                         if isinstance(r.get(key), (int, float))), 3)
    out["engineering"] = {
        "expert_calls_total": sum(int(r.get("expert_calls") or 0) for r in rows),
        "expert_calls_mean": (round(sum(int(r.get("expert_calls") or 0)
                                        for r in rows) / len(rows), 3)
                              if rows else None),
        "trufor_called_n": sum(1 for r in rows if r.get("trufor_called")),
        "pim_called_n": sum(1 for r in rows if r.get("pim_called")),
        "pim_call_count_total": sum(int(r.get("pim_call_count") or 0)
                                    for r in rows),
        "pim_strong_candidate_n": sum(
            1 for r in rows if r.get("pim_strong_candidate")),
        "first_tool_counts": dict(collections.Counter(
            str(r.get("first_tool")) for r in rows)),
        "last_check_triggered_n": sum(
            1 for r in rows if r.get("last_check_triggered")),
        "last_check_checks_total": sum(int(r.get("last_check_checks_n") or 0)
                                       for r in rows),
        "trigger_last_check_retest": sum(
            int(r.get("trigger_last_check_retest") or 0) for r in rows),
        "correction_events": sum(int(r.get("correction_events") or 0)
                                 for r in rows),
        "correction_attempted_n": sum(
            1 for r in rows if r.get("correction_attempted")),
        "correction_adopted_n": sum(
            1 for r in rows if r.get("correction_adopted")),
        "format_retries": sum(int(r.get("format_retries") or 0)
                              for r in rows),
        "format_retry_sessions": sum(
            1 for r in rows if int(r.get("format_retries") or 0) > 0),
        "truncated_calls": sum(int(r.get("truncated_calls") or 0)
                               for r in rows),
        "protocol_violations": sum(int(r.get("protocol_violations") or 0)
                                   for r in rows),
        "verdict_validation_failed_n": sum(
            1 for r in rows if r.get("verdict_validation_failed")),
        "forced_conclusion_turns": sum(
            int(r.get("forced_conclusion_turns") or 0) for r in rows),
        "budget_exhausted_n": sum(
            1 for r in rows if r.get("budget_exhausted")),
        "extra_final_only_used_n": sum(
            1 for r in rows if r.get("extra_final_only_used")),
        "input_tokens": sum(int(r.get("input_tokens") or 0) for r in rows),
        "generated_tokens": sum(int(r.get("generated_tokens") or 0)
                                for r in rows),
        "elapsed_sum_s": sumf("elapsed_s"),
        "end_to_end_sum_s": sumf("end_to_end_elapsed_s"),
        "peak_vram_gb_max": max(
            (float(r.get("peak_vram_gb") or 0) for r in rows), default=0.0),
        "synthesis_completed_n": sum(
            1 for r in rows if r.get("synthesis_status") == "completed"),
        "synthesis_failed_n": sum(
            1 for r in rows if r.get("synthesis_status") == "failed"),
        "bg01_stale_notes": sum(int(r.get("bg01_stale_notes") or 0)
                                for r in rows),
        "expert_calls_cached": sum(int(r.get("expert_calls_cached") or 0)
                                   for r in rows),
        "expert_calls_uncached": sum(int(r.get("expert_calls_uncached") or 0)
                                     for r in rows),
        "pim_cache_hits_verified_telemetry_false": sum(
            int(r.get("pim_cache_hits_verified_telemetry_false") or 0)
            for r in rows),
    }
    return out


def _validate_run(out_dir, expected_ids, mode, expected_prompt_hash,
                  expected_initial):
    out = Path(out_dir)
    recs = _records_from_dir(out)
    meta = jload(out / "run_meta.json", {}) or {}
    errors = []
    if len(recs) != len(expected_ids):
        errors.append(f"records={len(recs)} expected={len(expected_ids)}")
    if set(recs) != set(expected_ids):
        errors.append("sample_id_mismatch")
    # failures files
    failures = []
    for name in ("failures.json", "failures.jsonl"):
        p = out / name
        if p.exists():
            try:
                d = jload(p, [])
                failures += d if isinstance(d, list) else [d]
            except Exception:
                if p.suffix == ".jsonl":
                    failures += [json.loads(x) for x in p.read_text(
                        encoding="utf-8").splitlines() if x.strip()]
    if failures:
        errors.append(f"failures={len(failures)}")
    checks = {"records": len(recs), "failures": len(failures),
              "run_meta": {}, "config_checks": {},
              "traces": {}, "errors": errors}
    expected_meta = {
        "deep": {
            "runtime": "vllm_http", "mode": "deep", "concurrency": 4,
            "vllm_version": "0.35.0",
            "model_id": "Qwen/Qwen3-VL-8B-Instruct",
            "model_revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
            "enable_prefix_caching": True, "batch_invariant": True,
            "attention_backend": "FLASH_ATTN", "max_model_len": 65536,
            "gpu_memory_utilization": 0.78, "max_num_seqs": 4,
            "max_num_batched_tokens": 8192, "limit_images": 16,
            "mm_processor_cache_gb": 4.0, "seed": 0,
            "served_model_name": "qwen3-vl-8b", "real_experts": False,
            "cache_dir": str(EXP7 / "expert_cache"),
            "probe_cache": str(EXP7 / "expert_measurements/probe_cache.json"),
            "n_failures": 0,
        },
        "fast": {
            "runtime": "shared_batch", "mode": "fast",
            "profile": "fast_batch_c6", "concurrency": 6, "max_batch": 6,
            "batch_window_ms": 500.0, "memory_profile": "auto",
            "length_similarity_ratio": 2.0, "image_cache": True,
            "preprocess_cache": True, "release_mode": "none",
            "real_experts": False,
            "cache_dir": str(EXP7 / "expert_cache"),
            "probe_cache": str(EXP7 / "expert_measurements/probe_cache.json"),
            "n_failures": 0,
        },
    }[mode]
    for k in ("runtime", "mode", "profile", "concurrency", "max_batch",
              "batch_window_ms", "memory_profile", "length_similarity_ratio",
              "image_cache", "preprocess_cache", "release_mode",
              "vllm_version", "model_id", "model_revision",
              "enable_prefix_caching", "batch_invariant",
              "attention_backend", "max_model_len",
              "gpu_memory_utilization", "max_num_seqs",
              "max_num_batched_tokens", "limit_images",
              "mm_processor_cache_gb", "seed", "cache_dir", "probe_cache",
              "served_model_name", "real_experts", "n_failures"):
        if k in meta:
            checks["run_meta"][k] = meta.get(k)
    for k, want in expected_meta.items():
        got = meta.get(k)
        checks["config_checks"][k] = (got == want)
        if got != want:
            errors.append(f"config_mismatch:{k}:got={got!r}:want={want!r}")
    prompt_ok = init_ok = trace_ok = final_ok = model_identity_ok = 0
    for sid, rec in recs.items():
        tp = A7.resolve_trace_path(rec)
        if not tp or not tp.exists():
            errors.append(f"missing_trace:{sid}")
            continue
        tr = jload(tp, {})
        trace_ok += 1
        md = tr.get("metadata") or {}
        sp = ((md.get("system_prompt") or {}).get("text")
              if isinstance(md.get("system_prompt"), dict) else "")
        if hash16(sp) == expected_prompt_hash:
            prompt_ok += 1
        else:
            errors.append(f"prompt_hash:{sid}:{hash16(sp)}")
        conv = tr.get("conversations") or []
        first = conv[0].get("value") if conv and isinstance(conv[0], dict) else None
        if first == expected_initial:
            init_ok += 1
        else:
            errors.append(f"initial_user:{sid}")
        fv = tr.get("final_verdict")
        if isinstance(fv, dict) and fv.get("verdict"):
            final_ok += 1
        else:
            errors.append(f"missing_final_verdict:{sid}")
        # trace model envelope if present
        ident = md.get("model_identity") or (
            (md.get("model_calls") or [{}])[0].get("model_identity")
            if md.get("model_calls") else None)
        if ident:
            model_identity_ok += 1
    checks["traces"] = {
        "traces_n": trace_ok, "prompt_hash_ok": prompt_ok,
        "initial_user_ok": init_ok, "final_verdict_ok": final_ok,
        "model_identity_records": model_identity_ok,
        "expected_prompt_hash": expected_prompt_hash,
    }
    checks["ok"] = not errors and prompt_ok == len(expected_ids) \
        and init_ok == len(expected_ids) and final_ok == len(expected_ids)
    return checks


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    smap = A7.load_sample_map()
    mask_cache = {sid: (A7.mask_data(s) if s.get("mask_path") else None)
                  for sid, s in smap.items()}
    try:
        pim_stage1 = A7._load_expert_records("C_pim")
    except Exception:
        pim_stage1 = {}
    env = jload(EXP10 / "environment_audit_14199_10.json", {})
    expected_hash = {"fast": env.get("prompt_hashes", {}).get(
        "expected_14199_7", {}).get("A3_system"),
        "deep": env.get("prompt_hashes", {}).get(
            "expected_14199_7", {}).get("B0B2_system")}
    expected_initial = {
        "fast": env.get("prompt_hashes", {}).get(
            "initial_message", {}).get("A3"),
        "deep": env.get("prompt_hashes", {}).get(
            "initial_message", {}).get("B0B2"),
    }
    # Load new runs.
    new_dirs = {
        "stage1_deep8": EXP10 / "stage1/deep8",
        "stage2_fast16": EXP10 / "stage2/fast16",
        "stage2_deep16": EXP10 / "stage2/deep16",
    }
    new_records = {k: _records_from_dir(v) for k, v in new_dirs.items()}
    # Validation of each run.
    validation = {
        "stage1_deep8": _validate_run(
            new_dirs["stage1_deep8"], STAGE1_IDS, "deep",
            expected_hash["deep"], expected_initial["deep"]),
        "stage2_fast16": _validate_run(
            new_dirs["stage2_fast16"], STAGE2_IDS, "fast",
            expected_hash["fast"], expected_initial["fast"]),
        "stage2_deep16": _validate_run(
            new_dirs["stage2_deep16"], STAGE2_IDS, "deep",
            expected_hash["deep"], expected_initial["deep"]),
    }
    # Extract features.
    new_features = {
        "stage1_deep8": _features("B0B2", new_records["stage1_deep8"],
                                  smap, mask_cache, pim_stage1),
        "stage2_fast16": _features("A3", new_records["stage2_fast16"],
                                   smap, mask_cache, pim_stage1),
        "stage2_deep16": _features("B0B2", new_records["stage2_deep16"],
                                   smap, mask_cache, pim_stage1),
    }
    # Historical records from §14.199.7.
    old_a3 = A7.load_group_records("A3")
    old_b0 = A7.load_group_records("B0B2")
    old_features = {
        "stage1_deep8": _features(
            "B0B2", {s: old_b0[s] for s in STAGE1_IDS if s in old_b0},
            smap, mask_cache, pim_stage1),
        "stage2_fast16": _features(
            "A3", {s: old_a3[s] for s in STAGE2_IDS if s in old_a3},
            smap, mask_cache, pim_stage1),
        "stage2_deep16": _features(
            "B0B2", {s: old_b0[s] for s in STAGE2_IDS if s in old_b0},
            smap, mask_cache, pim_stage1),
    }
    hist_wide = {x["sample_id"]: x for x in jload(
        EXP7 / "analysis/per_image_wide.json", [])}
    # Per-image comparison rows (40 new rows, with historical counterparts).
    per_image = []
    for set_name, ids in (("stage1_deep8", STAGE1_IDS),
                          ("stage2_fast16", STAGE2_IDS),
                          ("stage2_deep16", STAGE2_IDS)):
        mode = "fast" if "fast" in set_name else "deep"
        for sid in ids:
            nf = new_features[set_name].get(sid) or {}
            of = old_features[set_name].get(sid) or {}
            row = {
                "set": set_name, "sample_id": sid, "mode": mode,
                "truth_overall": nf.get("truth_overall"),
                "truth_local": nf.get("truth_local"),
                "dataset": nf.get("dataset"), "group": nf.get("group"),
                "content_class": nf.get("content_class"),
                "content": nf.get("content"),
                "historical_formal_overall": of.get("formal_overall"),
                "historical_formal_local": of.get("formal_local"),
                "historical_raw_overall": of.get("raw_overall"),
                "historical_raw_local": of.get("raw_local"),
                "historical_verdict_accepted": of.get("verdict_accepted"),
                "historical_system_failure": of.get("system_failure"),
                "historical_failure_reason": of.get("failure_reason"),
                "historical_overall_state": of.get("overall_state"),
                "historical_local_state": of.get("local_state"),
                "historical_expert_calls": of.get("expert_calls"),
                "historical_executed_order": of.get("executed_order_str"),
                "historical_pim_called": of.get("pim_called"),
                "historical_correction_events": of.get("correction_events"),
                "historical_elapsed_s": of.get("elapsed_s"),
                "new_formal_overall": nf.get("formal_overall"),
                "new_formal_local": nf.get("formal_local"),
                "new_raw_overall": nf.get("raw_overall"),
                "new_raw_local": nf.get("raw_local"),
                "new_verdict_accepted": nf.get("verdict_accepted"),
                "new_system_failure": nf.get("system_failure"),
                "new_failure_reason": nf.get("failure_reason"),
                "new_overall_state": nf.get("overall_state"),
                "new_local_state": nf.get("local_state"),
                "new_expert_calls": nf.get("expert_calls"),
                "new_executed_order": nf.get("executed_order_str"),
                "new_pim_called": nf.get("pim_called"),
                "new_first_tool": nf.get("first_tool"),
                "new_last_check_triggered": nf.get("last_check_triggered"),
                "new_last_check_checks_n": nf.get("last_check_checks_n"),
                "new_correction_events": nf.get("correction_events"),
                "new_correction_attempted": nf.get("correction_attempted"),
                "new_correction_adopted": nf.get("correction_adopted"),
                "new_format_retries": nf.get("format_retries"),
                "new_truncated_calls": nf.get("truncated_calls"),
                "new_forced_conclusion_turns": nf.get("forced_conclusion_turns"),
                "new_budget_exhausted": nf.get("budget_exhausted"),
                "new_input_tokens": nf.get("input_tokens"),
                "new_generated_tokens": nf.get("generated_tokens"),
                "new_elapsed_s": nf.get("elapsed_s"),
                "new_peak_vram_gb": nf.get("peak_vram_gb"),
                "new_synthesis_status": nf.get("synthesis_status"),
                "new_bg01_stale_notes": nf.get("bg01_stale_notes"),
                "new_probe_score": nf.get("probe_score"),
                "new_trufor_score": nf.get("trufor_score"),
                "new_report": nf.get("report"),
                "historical_batch_peak_vram_gb": (
                    hist_wide.get(sid, {}).get("B0_batch_peak_vram_gb")
                    if mode == "deep" else
                    hist_wide.get(sid, {}).get("A3_batch_peak_vram_gb")),
                "historical_batch_wall_s": (
                    hist_wide.get(sid, {}).get("B0_batch_wall_s")
                    if mode == "deep" else
                    hist_wide.get(sid, {}).get("A3_batch_wall_s")),
            }
            per_image.append(row)
    wcsv(OUT / "per_image_14199_10.csv", per_image)
    jwrite(OUT / "per_image_14199_10.json", per_image)

    metrics = {
        "schema": "metrics_14199_10/1",
        "created_at": now(),
        "module": "eval_metrics_confusion_14199_8 (corrected confusion-matrix metrics)",
        "sets": {
            "stage1_deep8_new": _summary_block(
                list(new_features["stage1_deep8"].values()), "deep"),
            "stage1_deep8_historical_14199_7": _summary_block(
                list(old_features["stage1_deep8"].values()), "deep"),
            "stage2_fast16_new": _summary_block(
                list(new_features["stage2_fast16"].values()), "fast"),
            "stage2_fast16_historical_14199_7": _summary_block(
                list(old_features["stage2_fast16"].values()), "fast"),
            "stage2_deep16_new": _summary_block(
                list(new_features["stage2_deep16"].values()), "deep"),
            "stage2_deep16_historical_14199_7": _summary_block(
                list(old_features["stage2_deep16"].values()), "deep"),
        },
    }
    # delta summaries for stage2
    def compare(new_key, old_key):
        n = metrics["sets"][new_key]["formal"]
        o = metrics["sets"][old_key]["formal"]
        return {
            "formal_correct_delta": n["correct"] - o["correct"],
            "formal_system_failure_delta": (
                n["system_failure"] - o["system_failure"]),
            "formal_abstain_delta": n["abstain"] - o["abstain"],
            "real_precision_delta": (
                None if n["real_precision"] is None
                or o["real_precision"] is None
                else round(n["real_precision"] - o["real_precision"], 4)),
            "fake_precision_delta": (
                None if n["fake_precision"] is None
                or o["fake_precision"] is None
                else round(n["fake_precision"] - o["fake_precision"], 4)),
        }
    run_meta_map = {
        "stage1_deep8_new": new_dirs["stage1_deep8"],
        "stage2_fast16_new": new_dirs["stage2_fast16"],
        "stage2_deep16_new": new_dirs["stage2_deep16"],
    }
    batch_peaks = {}
    for set_key, out_dir in run_meta_map.items():
        meta = jload(Path(out_dir) / "run_meta.json", {}) or {}
        gs = meta.get("gpu_summary") if isinstance(meta.get("gpu_summary"), dict) else {}
        peak_mb = (gs.get("mem_used_mb_max") or gs.get("peak_used_mb")
                   or gs.get("max_used_mb") or 0) if gs else 0
        peak_gb = round(float(peak_mb) / 1024.0, 3) if gs else None
        batch_peaks[set_key.replace("_new", "")] = peak_gb
        metrics["sets"][set_key]["run_meta_summary"] = {
            "runtime": meta.get("runtime"), "mode": meta.get("mode"),
            "profile": meta.get("profile"),
            "concurrency": meta.get("concurrency"),
            "arm": meta.get("arm"),
            "started_at": meta.get("started_at"),
            "finished_at": meta.get("finished_at"),
            "wall_elapsed_s": meta.get("wall_elapsed_s"),
            "server_startup_s": meta.get("server_startup_s"),
            "wall_total_including_server_startup_s": meta.get(
                "wall_total_including_server_startup_s"),
            "gpu_summary": gs,
            "batch_peak_vram_gb": peak_gb,
            "vllm_version": meta.get("vllm_version"),
            "model_id": meta.get("model_id"),
            "model_revision": meta.get("model_revision"),
            "enable_prefix_caching": meta.get("enable_prefix_caching"),
            "batch_invariant": meta.get("batch_invariant"),
            "cache_dir": meta.get("cache_dir"),
            "probe_cache": meta.get("probe_cache"),
            "n_records": meta.get("n_records"),
            "n_failures": meta.get("n_failures"),
        }
        metrics["sets"][set_key]["engineering"]["batch_peak_vram_gb"] = peak_gb
        metrics["sets"][set_key]["engineering"]["batch_wall_s"] = meta.get(
            "wall_elapsed_s")
        metrics["sets"][set_key]["engineering"]["server_startup_s"] = meta.get(
            "server_startup_s")
    for row in per_image:
        row["new_batch_peak_vram_gb"] = batch_peaks.get(row["set"])
    wcsv(OUT / "per_image_14199_10.csv", per_image)
    jwrite(OUT / "per_image_14199_10.json", per_image)
    metrics["stage2_fast16_delta_new_minus_historical"] = compare(
        "stage2_fast16_new", "stage2_fast16_historical_14199_7")
    metrics["stage2_deep16_delta_new_minus_historical"] = compare(
        "stage2_deep16_new", "stage2_deep16_historical_14199_7")
    # local delta for deep16
    nlf = metrics["sets"]["stage2_deep16_new"]["local_formal"]
    olf = metrics["sets"]["stage2_deep16_historical_14199_7"]["local_formal"]
    metrics["stage2_deep16_local_delta_new_minus_historical"] = {
        k: (None if nlf.get(k) is None or olf.get(k) is None
            else nlf[k] - olf[k])
        for k in ("tp", "fp", "fn", "tn", "precision", "recall", "f1",
                  "abstain", "system_failure")}
    jwrite(OUT / "metrics_14199_10.json", metrics)

    # Change review rows: every sample with any material change.
    changes = []
    for r in per_image:
        keys = ["new_formal_overall", "historical_formal_overall",
                "new_formal_local", "historical_formal_local",
                "new_verdict_accepted", "historical_verdict_accepted",
                "new_system_failure", "historical_system_failure",
                "new_expert_calls", "historical_expert_calls",
                "new_executed_order", "historical_executed_order",
                "new_pim_called", "historical_pim_called",
                "new_correction_events", "historical_correction_events",
                "new_elapsed_s", "historical_elapsed_s"]
        changed = any(r.get(k) != r.get(k.replace("new_", "historical_"))
                      for k in keys if k.startswith("new_"))
        if changed or r["new_system_failure"]:
            changes.append({k: r.get(k) for k in (
                "set", "sample_id", "mode", "truth_overall", "truth_local",
                "dataset", "group", "content_class",
                "historical_formal_overall", "new_formal_overall",
                "historical_formal_local", "new_formal_local",
                "historical_verdict_accepted", "new_verdict_accepted",
                "historical_system_failure", "new_system_failure",
                "historical_failure_reason", "new_failure_reason",
                "historical_expert_calls", "new_expert_calls",
                "historical_executed_order", "new_executed_order",
                "historical_pim_called", "new_pim_called",
                "historical_correction_events", "new_correction_events",
                "new_correction_adopted", "new_last_check_triggered",
                "new_last_check_checks_n", "new_format_retries",
                "new_truncated_calls", "new_forced_conclusion_turns",
                "new_budget_exhausted", "historical_elapsed_s",
                "new_elapsed_s", "new_input_tokens", "new_generated_tokens",
                "new_peak_vram_gb", "new_batch_peak_vram_gb",
                "new_synthesis_status")})
    wcsv(OUT / "changes_14199_10.csv", changes)
    jwrite(OUT / "changes_14199_10.json", changes)
    jwrite(OUT / "run_validation_14199_10.json", validation)
    print(json.dumps({
        "validation_ok": {k: v.get("ok") for k, v in validation.items()},
        "validation_errors": {k: v.get("errors") for k, v in validation.items()},
        "metrics_sets": {
            k: {
                "n": v["n"],
                "formal_correct": v["formal"]["correct"],
                "formal_abstain": v["formal"]["abstain"],
                "formal_sf": v["formal"]["system_failure"],
                "local_tp": (v.get("local_formal") or {}).get("tp"),
                "local_fp": (v.get("local_formal") or {}).get("fp"),
                "local_fn": (v.get("local_formal") or {}).get("fn"),
                "local_tn": (v.get("local_formal") or {}).get("tn"),
            } for k, v in metrics["sets"].items()},
        "changes_n": len(changes),
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
