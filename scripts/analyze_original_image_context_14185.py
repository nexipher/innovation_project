#!/usr/bin/env python3
"""§14.185 A0/A1 original-image context analysis (CPU-only offline).

Reads the A0 (main 7a353523) / A1 (fix branch) records/traces from the §14.185
experiment directory and produces:
  * per-phase, per-arm summary JSON/CSV (input correctness, quality, behavior,
    cost);
  * turn-level model-input audit CSV (A1 context_audit + A0 prompt-derived);
  * per-image CSV/JSON;
  * focused cases' actual inputs/answers for manual review;
  * A0->A1 change tables.
No model or GPU inference is run here; historical records/traces are read-only.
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
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from eval200_14142_common import mask_data, regions_iou  # noqa: E402
from utils.eval_metrics import dual_metrics_from_records  # noqa: E402
from mllm.initial_context import DEEP_INITIAL_TASK  # noqa: E402

EXP_DEFAULT = ROOT / "sft_data/original_image_context_14185_20261223"
PHASES = (
    ("16", "samples_16_original.json", ("A0_16", "A1_16")),
    ("remaining44", "samples_remaining44_abs.json",
     ("A0_remaining44", "A1_remaining44")),
    ("60", "samples_60_original.json", None),
)
FOCUS_IDS = [
    "autosplice__44747__edited",
    "autosplice__55762__edited",
    "autosplice__67476__edited",
    "mnw__Real__DIV2K_valid_HR__0824__q95",
    "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95",
    "columbia__canonxt_kodakdcs330_sub_19__edited",
    "columbia__canonxt_kodakdcs330_sub_11__edited",
    "eb_gen_026_bird__original",
    "eb_gen_026_bird__edited",
    "autosplice__51724__authentic",
    "autosplice__51724__edited",
    "eb_gen_024_cat__edited",
    "eb_gen_110_gecko__edited",
    "genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95",
    "autosplice__51724__edited",
]
_ROLE_SEQ = re.compile(r"<\|im_start\|>(system|user|assistant)\n")
_TASK = DEEP_INITIAL_TASK


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def _load_records(path: Path) -> List[dict]:
    if (path / "records.json").exists():
        data = _read_json(path / "records.json")
        return list(data or [])
    if (path / "records.jsonl").exists():
        return [json.loads(line) for line in
                (path / "records.jsonl").read_text(encoding="utf-8").splitlines()
                if line.strip()]
    return []


def _records_map(phase: str, arm: str, exp: Path) -> Dict[str, dict]:
    if phase == "16":
        dirs = [exp / f"{arm}_16"]
    elif phase == "remaining44":
        dirs = [exp / f"{arm}_remaining44"]
    else:
        dirs = [exp / f"{arm}_16", exp / f"{arm}_remaining44"]
    out = {}
    for directory in dirs:
        for rec in _load_records(directory):
            if rec.get("sample_id"):
                out[str(rec["sample_id"])] = rec
    return out


def _load_meta(exp: Path, arm: str) -> dict:
    meta = {}
    for suffix in ("16", "remaining44"):
        p = exp / f"{arm}_{suffix}" / "run_meta.json"
        if p.exists():
            meta[suffix] = _read_json(p)
    return meta


def _phase_dirs(exp: Path, arm: str, phase: str) -> List[Path]:
    if phase == "16":
        return [exp / f"{arm}_16"]
    if phase == "remaining44":
        return [exp / f"{arm}_remaining44"]
    return [exp / f"{arm}_16", exp / f"{arm}_remaining44"]


def _collect_config(exp: Path) -> dict:
    arms = {}
    for arm in ("A0", "A1"):
        meta = _load_meta(exp, arm)
        if not meta:
            continue
        arms[arm] = {}
        for segment, m in meta.items():
            arms[arm][segment] = {
                "arm": m.get("arm"),
                "runtime": m.get("runtime"),
                "backend": m.get("backend"),
                "mode": m.get("mode"),
                "concurrency": m.get("concurrency"),
                "model_id": m.get("model_id"),
                "model_revision": m.get("model_revision"),
                "served_model_name": m.get("served_model_name"),
                "vllm_version": m.get("vllm_version"),
                "server_cmd": m.get("server_cmd"),
                "enable_prefix_caching": m.get("enable_prefix_caching"),
                "batch_invariant": m.get("batch_invariant"),
                "attention_backend": m.get("attention_backend"),
                "max_model_len": m.get("max_model_len"),
                "gpu_memory_utilization": m.get("gpu_memory_utilization"),
                "max_num_seqs": m.get("max_num_seqs"),
                "max_num_batched_tokens": m.get("max_num_batched_tokens"),
                "limit_images": m.get("limit_images"),
                "mm_processor_cache_gb": m.get("mm_processor_cache_gb"),
                "seed": m.get("seed"),
                "cache_dir": m.get("cache_dir"),
                "probe_cache": m.get("probe_cache"),
                "wall_elapsed_s": m.get("wall_elapsed_s"),
                "n_records": m.get("n_records"),
                "n_failures": m.get("n_failures"),
                "started_at": m.get("started_at"),
                "finished_at": m.get("finished_at"),
                "gpu_summary": m.get("gpu_summary"),
            }
    return {
        "schema": "original_image_context_14185_config/1",
        "a0_reference_commit": "7a353523173334f8d6a9fc28de59469dc3add750",
        "a1_branch": "codex/fix-original-image-context",
        "a1_code_commit": "546b18d2",
        "arms": arms,
    }


def _perf_cost_stats(exp: Path, arm: str, phase: str) -> dict:
    buckets = {
        "investigation": {"calls": 0, "cached": 0, "prompt": 0, "gen": 0},
        "synthesis": {"calls": 0, "cached": 0, "prompt": 0, "gen": 0},
        "all": {"calls": 0, "cached": 0, "prompt": 0, "gen": 0},
    }
    elapsed = []
    ttfts = []
    generates = []
    peak_vrams = []
    for directory in _phase_dirs(exp, arm, phase):
        p = directory / "perf_calls.jsonl"
        if not p.exists():
            continue
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                ev = json.loads(line)
            except Exception:  # noqa: BLE001
                continue
            if ev.get("schema") != "perf_call_14156/1":
                continue
            kind = str(ev.get("kind") or "unknown")
            targets = [buckets["all"]]
            if kind in buckets:
                targets.append(buckets[kind])
            usage = ev.get("vllm_usage") or {}
            c = ev.get("vllm_cached_prompt_tokens")
            if c is None:
                c = (usage.get("prompt_tokens_details") or {}).get("cached_tokens")
            pt = ev.get("vllm_prompt_tokens", ev.get("input_tokens"))
            gt = ev.get("generated_tokens")
            for b in targets:
                b["calls"] += 1
                if isinstance(c, (int, float)):
                    b["cached"] += int(c)
                if isinstance(pt, (int, float)):
                    b["prompt"] += int(pt)
                if isinstance(gt, (int, float)):
                    b["gen"] += int(gt)
            if isinstance(ev.get("elapsed_total_s"), (int, float)):
                elapsed.append(float(ev["elapsed_total_s"]))
            if isinstance(ev.get("ttft_s"), (int, float)):
                ttfts.append(float(ev["ttft_s"]))
            if isinstance(ev.get("generate_s"), (int, float)):
                generates.append(float(ev["generate_s"]))
            for key in ("call_peak_vram_gb", "global_peak_vram_gb"):
                if isinstance(ev.get(key), (int, float)):
                    peak_vrams.append(float(ev[key]))
    inv = buckets["investigation"]
    syn = buckets["synthesis"]
    allb = buckets["all"]

    def _ratio(b):
        return round(b["cached"] / b["prompt"], 4) if b["prompt"] else None

    return {
        "perf_investigation_calls": inv["calls"],
        "vllm_cached_prompt_tokens_total": inv["cached"],
        "vllm_prompt_tokens_total": inv["prompt"],
        "vllm_cache_hit_ratio": _ratio(inv),
        "perf_generated_tokens_total": inv["gen"],
        "perf_synthesis_calls": syn["calls"],
        "vllm_synthesis_cached_prompt_tokens_total": syn["cached"],
        "vllm_synthesis_prompt_tokens_total": syn["prompt"],
        "vllm_synthesis_cache_hit_ratio": _ratio(syn),
        "perf_synthesis_generated_tokens_total": syn["gen"],
        "perf_all_calls": allb["calls"],
        "vllm_all_cached_prompt_tokens_total": allb["cached"],
        "vllm_all_prompt_tokens_total": allb["prompt"],
        "vllm_all_cache_hit_ratio": _ratio(allb),
        "perf_all_generated_tokens_total": allb["gen"],
        "perf_call_elapsed_total_s": round(sum(elapsed), 3) if elapsed else None,
        "perf_call_elapsed_mean_s": _mean(elapsed),
        "perf_ttft_mean_s": _mean(ttfts),
        "perf_generate_mean_s": _mean(generates),
        "perf_peak_vram_gb_max": max(peak_vrams) if peak_vrams else None,
    }


def _mean(xs: Iterable[Optional[float]]) -> Optional[float]:
    vals = [float(x) for x in xs if isinstance(x, (int, float))]
    return round(sum(vals) / len(vals), 4) if vals else None


def _median(xs: Iterable[Optional[float]]) -> Optional[float]:
    vals = [float(x) for x in xs if isinstance(x, (int, float))]
    return round(statistics.median(vals), 4) if vals else None


def _rate(n: int, d: int) -> Optional[float]:
    return round(n / d, 4) if d else None


def _call_input_audit(call: dict) -> dict:
    """Uniform input audit for A1 (context_audit) and A0 (prompt-derived)."""
    ca = call.get("context_audit")
    input_stats = call.get("input_stats") or {}
    if isinstance(ca, dict) and ca:
        return {
            "audit_source": "context_audit",
            "request_mode": ca.get("request_mode"),
            "model_turn": ca.get("model_turn", call.get("turn")),
            "attempt": ca.get("attempt", call.get("attempt")),
            "protocol_mode": ca.get("protocol_mode", call.get("protocol_mode")),
            "initial_task_present": bool(ca.get("initial_task_present")),
            "initial_task_matches_mode": bool(ca.get("initial_task_matches_mode")),
            "original_loaded": bool(ca.get("original_loaded")),
            "original_count": int(ca.get("original_count") or 0),
            "original_occurrences": int(ca.get("original_occurrences") or 0),
            "expert_attachment_count": int(ca.get("expert_attachment_count") or 0),
            "images_total": int(ca.get("images_total") or 0),
            "load_failures": ca.get("load_failures") or [],
            "temporary_feedback_count": int(ca.get("temporary_feedback_count") or 0),
            "message_roles": ca.get("message_roles") or [],
            "image_roles": ca.get("image_roles") or {},
            "expert_attachments": ca.get("expert_attachments") or [],
            "input_tokens": ca.get("input_tokens", input_stats.get("input_tokens")),
            "image_tokens": ca.get("image_tokens", input_stats.get("image_tokens")),
            "pil_images_attached": ca.get("pil_images_attached",
                                          input_stats.get("pil_images_attached")),
            "prompt_sha256": ca.get("prompt_sha256") or call.get("prompt_sha256"),
            "prompt_chars": ca.get("prompt_chars", len(str(call.get("prompt_text") or ""))),
        }
    # A0 main has no context_audit.  Derive from the actual prompt text and
    # images_attached exactly as the old build_messages behaved: task only on
    # first call; original image only for the first user turn; follow-up calls
    # start with assistant and carry only evidence images.
    prompt = str(call.get("prompt_text") or "")
    initial_task = _TASK in prompt
    roles = _ROLE_SEQ.findall(prompt)
    first_history_role = roles[1] if len(roles) > 1 else None
    images = int(call.get("images_attached") or 0)
    original_count = 1 if (initial_task and images >= 1 and first_history_role == "user") else 0
    return {
        "audit_source": "prompt_text_derived",
        "request_mode": "deep",
        "model_turn": call.get("turn"),
        "attempt": call.get("attempt"),
        "protocol_mode": call.get("protocol_mode"),
        "initial_task_present": bool(initial_task),
        "initial_task_matches_mode": bool(initial_task),
        "original_loaded": original_count > 0,
        "original_count": original_count,
        "original_occurrences": original_count,
        "expert_attachment_count": max(0, images - original_count),
        "images_total": images,
        "load_failures": [],
        "temporary_feedback_count": 1 if call.get("attempt") else 0,
        "message_roles": roles,
        "image_roles": {"original": original_count},
        "expert_attachments": [],
        "input_tokens": input_stats.get("input_tokens"),
        "image_tokens": input_stats.get("image_tokens"),
        "pil_images_attached": input_stats.get("pil_images_attached", images),
        "prompt_sha256": call.get("prompt_sha256"),
        "prompt_chars": len(prompt),
        "first_history_role": first_history_role,
    }


def _record_events(rec: dict) -> List[dict]:
    ev = rec.get("investigation_events")
    return ev if isinstance(ev, list) else []


def _behavior_fields(rec: dict) -> dict:
    events = _record_events(rec)
    requests = [e for e in events if e.get("kind") == "expert_request"]
    executed = [e for e in requests if e.get("request_status", "executed") == "executed"]
    # Some older events may not carry request_status; executed tools are more
    # reliably present in executed_order.
    if not executed and requests:
        executed = requests
    fv_event = next((e for e in events if e.get("kind") == "first_verdict_attempt"), None)
    fva = rec.get("first_verdict_attempt") or {}
    fv_turn = (fv_event or {}).get("turn", fva.get("turn"))
    fv_seq = (fv_event or {}).get("seq")
    # Before the first verdict: compare turn/seq where available.
    def _before_fv(ev):
        seq = ev.get("seq")
        if fv_seq is not None and seq is not None:
            return seq < fv_seq
        return (fv_turn is not None and ev.get("turn") is not None
                and ev.get("turn") < fv_turn)
    before_reqs = [e for e in executed if _before_fv(e)]
    measured = [e for e in events if e.get("kind") == "expert_measurement"]
    local_before = [e for e in measured
                    if str(e.get("tool")) in ("trufor", "pim") and _before_fv(e)]
    calls_before_fv = len(before_reqs)
    tools_before_fv = [str(e.get("tool")) for e in before_reqs if e.get("tool")]
    local_measured_before_fv = bool(local_before)
    proactive_pre = [e for e in executed
                     if e.get("trigger") == "proactive_investigation"]
    post_verdict = [e for e in executed
                    if e.get("trigger") == "post_verdict_autonomous"]
    lc_retest = [e for e in executed if e.get("trigger") == "last_check_retest"]
    correction_retest = [e for e in executed if e.get("trigger") == "correction_retest"]
    lc_checks = rec.get("last_check_checks") or []
    pim_requests = [e for e in executed if str(e.get("tool")).lower() == "pim"]
    pim_samples = bool(pim_requests) or bool(rec.get("pim_called"))
    trufor_samples = bool(rec.get("trufor_score") is not None) or any(
        str(e.get("tool")) == "trufor" for e in executed)
    order = [str(x) for x in (rec.get("executed_order") or [])]
    return {
        "first_tool": rec.get("first_tool") or (order[0] if order else None),
        "executed_order": ">".join(order),
        "executed_order_list": order,
        "first_verdict_turn": fv_turn,
        "first_verdict_label": (fv_event or {}).get("verdict", fva.get("verdict")),
        "first_verdict_local": (fv_event or {}).get(
            "local_manipulation", fva.get("local_manipulation")),
        "first_verdict_only_probe": tools_before_fv == ["probe"],
        "first_verdict_only_probe_not_tampered": (
            tools_before_fv == ["probe"]
            and str((fv_event or {}).get("local_manipulation",
                                         fva.get("local_manipulation")) or "")
            == "Not tampered"),
        "first_verdict_only_probe_uncertain": (
            tools_before_fv == ["probe"]
            and str((fv_event or {}).get("local_manipulation",
                                         fva.get("local_manipulation")) or "")
            == "Uncertain"),
        "calls_before_first_verdict": calls_before_fv,
        "tools_before_first_verdict": "|".join(tools_before_fv),
        "local_measured_before_first_verdict": local_measured_before_fv,
        "early_verdict_before_local": bool(fv_event is not None
                                           and not local_measured_before_fv),
        "proactive_pre_calls": len(proactive_pre),
        "post_verdict_autonomous_calls": len(post_verdict),
        "autonomous_calls": len(proactive_pre) + len(post_verdict),
        "last_check_retest_calls": len(lc_retest),
        "correction_retest_calls": len(correction_retest),
        "last_check_checks": len(lc_checks),
        "last_check_feedback_samples": bool(lc_checks),
        "pim_samples": pim_samples,
        "trufor_samples": trufor_samples,
        "double_local_samples": bool(trufor_samples and pim_samples),
        "duplicate_call_skips": sum(1 for e in events
                                    if e.get("kind") == "duplicate_call_skipped"),
    }


def _dual_metrics_for_present(present, rec_map):
    """§14.191 raw vs formally-valid detection metrics for this arm."""
    sample_map = {s["sample_id"]: s for s in present}
    records = [rec_map[s["sample_id"]] for s in present
               if s["sample_id"] in rec_map]

    def iou_fn(regions, sample):
        mask = mask_data(sample)
        return regions_iou(regions or [], mask) if mask else {}

    return dual_metrics_from_records(
        records, sample_map, iou_calculator=iou_fn)


def _quality_fields(rec: dict, sample: dict) -> dict:
    truth_overall = str(sample.get("label") or "")
    truth_local = str(sample.get("local_manipulation") or "")
    pred_overall = str(rec.get("verdict") or "")
    pred_local = str(rec.get("local_manipulation") or "")
    # Before final correction the runner record's top-level fields are the
    # final adopted values; local_downgrade/audit keep originals elsewhere.
    overall_correct = pred_overall == truth_overall
    overall_abstain = pred_overall == "Uncertain"
    real_fp = truth_overall == "Real" and pred_overall == "Fake"
    real_abstain = truth_overall == "Real" and pred_overall == "Uncertain"
    local_correct = pred_local == truth_local
    edited = truth_local == "Tampered"
    unedited = truth_local == "Not tampered"
    local_tp = edited and pred_local == "Tampered"
    local_fp = unedited and pred_local == "Tampered"
    local_fn = edited and pred_local != "Tampered"
    local_uncertain = pred_local == "Uncertain"
    local_uncertain_edited = edited and local_uncertain
    local_uncertain_unedited = unedited and local_uncertain
    mask = mask_data(sample) if edited else None
    loc = regions_iou(rec.get("suspicious_regions") or [], mask) if mask else {
        "iou_bbox": None, "iou_mask": None, "hit": False}
    return {
        "truth_overall": truth_overall,
        "truth_local": truth_local,
        "pred_overall": pred_overall,
        "pred_local": pred_local,
        "overall_correct": overall_correct,
        "overall_abstain": overall_abstain,
        "overall_error": (pred_overall not in ("Real", "Fake", "Uncertain")),
        "real_fp": real_fp,
        "real_abstain": real_abstain,
        "local_correct": local_correct,
        "local_tp": local_tp,
        "local_fp": local_fp,
        "local_fn": local_fn,
        "local_uncertain": local_uncertain,
        "local_uncertain_edited": local_uncertain_edited,
        "local_uncertain_unedited": local_uncertain_unedited,
        "both_correct": overall_correct and local_correct,
        "iou_bbox": loc.get("iou_bbox") if mask else None,
        "iou_mask": loc.get("iou_mask") if mask else None,
        "loc_hit": bool(loc.get("hit")) if mask else False,
        "edited": edited,
    }


def _input_record(rec: dict) -> dict:
    calls = rec.get("model_calls") or []
    audits = [_call_input_audit(c) for c in calls]
    turns = [c.get("turn") for c in calls if c.get("turn") is not None]
    first_task_loss = next((c.get("turn") for c, a in zip(calls, audits)
                            if not a["initial_task_present"] and c.get("turn") != 1),
                           None)
    first_orig_loss = next((c.get("turn") for c, a in zip(calls, audits)
                            if not a["original_loaded"] and c.get("turn") != 1),
                           None)
    # More precise: first call index (1-based) where loss occurs.
    first_task_loss_idx = next((i + 1 for i, a in enumerate(audits)
                                if not a["initial_task_present"]), None)
    first_orig_loss_idx = next((i + 1 for i, a in enumerate(audits)
                                if not a["original_loaded"]), None)
    att_source_roles = Counter()
    att_sources = Counter()
    for a in audits:
        for item in a.get("expert_attachments") or []:
            att_source_roles[(str(item.get("source")), str(item.get("role")))] += 1
            att_sources[str(item.get("source"))] += 1
    return {
        "model_call_attempts": len(calls),
        "model_turns_unique": len(set(turns)),
        "initial_task_calls": sum(1 for a in audits if a["initial_task_present"]),
        "initial_task_matches_mode_calls": sum(
            1 for a in audits if a["initial_task_matches_mode"]),
        "original_loaded_calls": sum(1 for a in audits if a["original_loaded"]),
        "original_occurrences_total": sum(a["original_count"] for a in audits),
        "original_duplicate_calls": sum(
            1 for a in audits if int(a["original_count"] or 0) > 1),
        "expert_attachment_total": sum(
            int(a["expert_attachment_count"] or 0) for a in audits),
        "expert_source_roles": {
            f"{src}:{role}": n for (src, role), n in sorted(att_source_roles.items())},
        "expert_sources": dict(sorted(att_sources.items())),
        "load_failures_total": sum(len(a.get("load_failures") or []) for a in audits),
        "temporary_feedback_total": sum(
            int(a.get("temporary_feedback_count") or 0) for a in audits),
        "first_task_loss_call_index": first_task_loss_idx,
        "first_task_loss_turn": first_task_loss,
        "first_original_loss_call_index": first_orig_loss_idx,
        "first_original_loss_turn": first_orig_loss,
        "first_call_prompt_chars": audits[0]["prompt_chars"] if audits else None,
        "last_call_prompt_chars": audits[-1]["prompt_chars"] if audits else None,
        "mean_prompt_chars": _mean(a["prompt_chars"] for a in audits),
        "calls": audits,
    }


def _summarize_phase(phase: str, samples: List[dict], arms: List[str],
                     maps: Dict[str, Dict[str, dict]], exp: Path) -> dict:
    out = {"phase": phase, "n": len(samples), "arms": {}}
    for arm in arms:
        rec_map = maps.get(arm) or {}
        present = [s for s in samples if s["sample_id"] in rec_map]
        if not present:
            continue
        rows = []
        turn_rows = []
        for sample in present:
            rec = rec_map[sample["sample_id"]]
            inp = _input_record(rec)
            qual = _quality_fields(rec, sample)
            beh = _behavior_fields(rec)
            for idx, (call, audit) in enumerate(zip(rec.get("model_calls") or [],
                                                     inp["calls"]), 1):
                turn_rows.append({
                    "sample_id": sample["sample_id"],
                    "arm": arm,
                    "call_index": idx,
                    "turn": call.get("turn"),
                    "attempt": call.get("attempt"),
                    "protocol_mode": call.get("protocol_mode"),
                    **{k: audit.get(k) for k in (
                        "audit_source", "initial_task_present",
                        "initial_task_matches_mode", "original_loaded",
                        "original_count", "original_occurrences",
                        "expert_attachment_count", "images_total",
                        "temporary_feedback_count", "input_tokens",
                        "image_tokens", "prompt_sha256",
                        "first_history_role")},
                    "load_failure_count": len(audit.get("load_failures") or []),
                    "expert_attachments": json.dumps(
                        audit.get("expert_attachments") or [],
                        ensure_ascii=False),
                })
            rows.append({
                "sample_id": sample["sample_id"],
                "dataset": sample.get("dataset"),
                "truth_overall": qual["truth_overall"],
                "truth_local": qual["truth_local"],
                "record": rec,
                "input": inp,
                "quality": qual,
                "behavior": beh,
            })
        calls = [a for row in rows for a in row["input"]["calls"]]
        n_calls = len(calls)
        n_records = len(rows)
        # Quality counts
        qcounts = Counter()
        for row in rows:
            q = row["quality"]
            for key in ("overall_correct", "overall_abstain", "overall_error",
                        "real_fp", "real_abstain", "local_correct",
                        "local_tp", "local_fp", "local_fn", "local_uncertain",
                        "local_uncertain_edited", "local_uncertain_unedited",
                        "both_correct", "loc_hit"):
                if q.get(key):
                    qcounts[key] += 1
        edited_n = sum(1 for s in present
                       if str(s.get("local_manipulation")) == "Tampered")
        unedited_n = sum(1 for s in present
                         if str(s.get("local_manipulation")) == "Not tampered")
        tp, fp = qcounts["local_tp"], qcounts["local_fp"]
        precision = tp / (tp + fp) if (tp + fp) else None
        recall = tp / edited_n if edited_n else None
        f1 = (2 * precision * recall / (precision + recall)
              if precision is not None and recall is not None
              and (precision + recall) else None)
        iou_bbox = [row["quality"]["iou_bbox"] for row in rows
                    if isinstance(row["quality"]["iou_bbox"], (int, float))]
        iou_mask = [row["quality"]["iou_mask"] for row in rows
                    if isinstance(row["quality"]["iou_mask"], (int, float))]
        # Input correctness
        input_summary = {
            "records": n_records,
            "model_call_attempts": n_calls,
            "model_turns_unique": sum(row["input"]["model_turns_unique"]
                                      for row in rows),
            "initial_task_calls": sum(1 for a in calls
                                      if a["initial_task_present"]),
            "initial_task_matches_mode_calls": sum(
                1 for a in calls if a["initial_task_matches_mode"]),
            "initial_task_present_rate": _rate(
                sum(1 for a in calls if a["initial_task_present"]), n_calls),
            "initial_task_matches_mode_rate": _rate(
                sum(1 for a in calls if a["initial_task_matches_mode"]), n_calls),
            "followup_calls": sum(
                max(0, row["input"]["model_call_attempts"] - 1) for row in rows),
            "followup_initial_task_present": sum(
                sum(1 for a in row["input"]["calls"][1:]
                    if a["initial_task_present"]) for row in rows),
            "original_loaded_calls": sum(1 for a in calls
                                         if a["original_loaded"]),
            "original_loaded_rate": _rate(
                sum(1 for a in calls if a["original_loaded"]), n_calls),
            "original_occurrences_total": sum(
                int(a["original_count"] or 0) for a in calls),
            "original_duplicate_calls": sum(
                1 for a in calls if int(a["original_count"] or 0) > 1),
            "calls_with_gt_one_original": sum(
                1 for a in calls if int(a["original_count"] or 0) > 1),
            "all_calls_original_loaded": all(
                bool(a["original_loaded"]) for a in calls),
            "all_calls_initial_task_present": all(
                bool(a["initial_task_present"]) for a in calls),
            "expert_attachment_total": sum(
                int(a["expert_attachment_count"] or 0) for a in calls),
            "expert_attachment_mean_per_call": _mean(
                a["expert_attachment_count"] for a in calls),
            "load_failures_total": sum(
                len(a.get("load_failures") or []) for a in calls),
            "load_failure_samples": sum(
                1 for row in rows if row["input"]["load_failures_total"] > 0),
            "samples_with_duplicate_original": sum(
                1 for row in rows if row["input"]["original_duplicate_calls"] > 0),
            "samples_with_task_loss": sum(
                1 for row in rows
                if row["input"]["initial_task_calls"]
                < row["input"]["model_call_attempts"]),
            "samples_with_original_loss": sum(
                1 for row in rows
                if row["input"]["original_loaded_calls"]
                < row["input"]["model_call_attempts"]),
            "first_task_loss_call_index_counts": dict(Counter(
                str(row["input"]["first_task_loss_call_index"]) for row in rows)),
            "first_original_loss_call_index_counts": dict(Counter(
                str(row["input"]["first_original_loss_call_index"])
                for row in rows)),
            "temporary_feedback_total": sum(
                int(a.get("temporary_feedback_count") or 0) for a in calls),
            "mean_prompt_chars_first_call": _mean(
                row["input"]["first_call_prompt_chars"] for row in rows),
            "mean_prompt_chars_all_calls": _mean(
                a["prompt_chars"] for a in calls),
        }
        # Behavior
        beh_counts = Counter()
        for row in rows:
            b = row["behavior"]
            for key in ("first_verdict_only_probe",
                        "first_verdict_only_probe_not_tampered",
                        "first_verdict_only_probe_uncertain",
                        "local_measured_before_first_verdict",
                        "early_verdict_before_local",
                        "last_check_feedback_samples", "pim_samples",
                        "trufor_samples", "double_local_samples"):
                if b.get(key):
                    beh_counts[key] += 1
        # Strong-candidate adoption / review audit bundled in records
        adoption = Counter()
        for row in rows:
            a = row["record"].get("candidate_adoption_audit_summary") or {}
            if not isinstance(a, dict):
                continue
            if a.get("candidate_count"):
                adoption["samples_with_candidates"] += 1
            if a.get("has_strong_candidate"):
                adoption["samples_with_strong_candidate"] += 1
            for src, dst in (
                ("candidate_count", "candidates_total"),
                ("strong_candidate_count", "strong_candidates_total"),
                ("strong_candidates_adopted_as_tampered",
                 "strong_candidates_adopted_as_tampered"),
                ("strong_candidates_not_adopted",
                 "strong_candidates_not_adopted"),
                ("strong_not_adopted_not_discussed",
                 "strong_not_adopted_not_discussed"),
                ("strong_not_adopted_specific_rule_hit",
                 "strong_not_adopted_specific_rule_hit"),
                ("strong_not_adopted_exclusion_basis_only",
                 "strong_not_adopted_exclusion_basis_only"),
                ("strong_not_adopted_other_reference",
                 "strong_not_adopted_other_reference"),
                ("tampered_downgraded_after_review",
                 "tampered_downgraded_after_review"),
                ("tampered_downgraded_after_review_without_new_evidence",
                 "tampered_downgraded_after_review_without_new_evidence"),
                ("review_rounds_total", "review_rounds_total"),
                ("review_rounds_with_model_retest",
                 "review_rounds_with_model_retest"),
            ):
                v = a.get(src)
                if isinstance(v, int):
                    adoption[dst] += v
            if a.get("final_local_tampered"):
                adoption["samples_final_local_tampered"] += 1
        adoption_summary = {
            "samples_with_candidates": adoption["samples_with_candidates"],
            "samples_with_strong_candidate": adoption[
                "samples_with_strong_candidate"],
            "candidates_total": adoption["candidates_total"],
            "strong_candidates_total": adoption["strong_candidates_total"],
            "strong_candidates_adopted_as_tampered": adoption[
                "strong_candidates_adopted_as_tampered"],
            "strong_candidates_not_adopted": adoption[
                "strong_candidates_not_adopted"],
            "strong_not_adopted_not_discussed": adoption[
                "strong_not_adopted_not_discussed"],
            "strong_not_adopted_specific_rule_hit": adoption[
                "strong_not_adopted_specific_rule_hit"],
            "strong_not_adopted_exclusion_basis_only": adoption[
                "strong_not_adopted_exclusion_basis_only"],
            "strong_not_adopted_other_reference": adoption[
                "strong_not_adopted_other_reference"],
            "tampered_downgraded_after_review": adoption[
                "tampered_downgraded_after_review"],
            "tampered_downgraded_after_review_without_new_evidence": adoption[
                "tampered_downgraded_after_review_without_new_evidence"],
            "review_rounds_total": adoption["review_rounds_total"],
            "review_rounds_with_model_retest": adoption[
                "review_rounds_with_model_retest"],
            "samples_final_local_tampered": adoption[
                "samples_final_local_tampered"],
        }
        first_tools = Counter(str(row["behavior"].get("first_tool") or "none")
                              for row in rows)
        order_counts = Counter(str(row["behavior"].get("executed_order") or "none")
                               for row in rows)
        # GPU sampling summary recorded by the vLLM runner (run_meta.json)
        run_gpu = {}
        for directory in _phase_dirs(exp, arm, phase):
            mp = directory / "run_meta.json"
            if mp.exists():
                try:
                    gm = _read_json(mp).get("gpu_summary")
                except Exception:  # noqa: BLE001
                    gm = None
                if gm:
                    run_gpu[directory.name] = gm
        gpu_peak_mb = max(
            (float(g.get("mem_used_mb_max"))
             for g in run_gpu.values()
             if isinstance(g.get("mem_used_mb_max"), (int, float))),
            default=None)
        gpu_total_mb = max(
            (float(g.get("mem_total_mb"))
             for g in run_gpu.values()
             if isinstance(g.get("mem_total_mb"), (int, float))),
            default=None)
        # Cost
        input_tokens = [rec.get("input_tokens") for rec in
                        (rec_map[s["sample_id"]] for s in present)]
        visual_tokens = []
        generated_tokens = [rec.get("generated_tokens") for rec in
                            (rec_map[s["sample_id"]] for s in present)]
        for row in rows:
            rec = row["record"]
            for call in rec.get("model_calls") or []:
                stats = call.get("input_stats") or {}
                if stats.get("image_tokens") is not None:
                    visual_tokens.append(stats["image_tokens"])
        elapsed = [rec.get("elapsed_s") for rec in
                   (rec_map[s["sample_id"]] for s in present)]
        expert_calls = [rec.get("expert_calls") for rec in
                        (rec_map[s["sample_id"]] for s in present)]
        model_turns = [rec.get("model_turns") for rec in
                       (rec_map[s["sample_id"]] for s in present)]
        peak_vram = [rec.get("peak_vram_gb") for rec in
                     (rec_map[s["sample_id"]] for s in present)]
        summary = {
            "arm": arm,
            "records": n_records,
            "quality": {
                "overall_correct": qcounts["overall_correct"],
                "overall_accuracy": _rate(qcounts["overall_correct"], n_records),
                "overall_abstain": qcounts["overall_abstain"],
                "overall_error": qcounts["overall_error"],
                "real_fp": qcounts["real_fp"],
                "real_abstain": qcounts["real_abstain"],
                "local_correct": qcounts["local_correct"],
                "local_accuracy": _rate(qcounts["local_correct"], n_records),
                "local_tp": tp,
                "local_fp": fp,
                "local_fn": qcounts["local_fn"],
                "local_uncertain": qcounts["local_uncertain"],
                "local_uncertain_edited": qcounts["local_uncertain_edited"],
                "local_uncertain_unedited": qcounts["local_uncertain_unedited"],
                "local_precision": round(precision, 4) if precision is not None else None,
                "local_recall": round(recall, 4) if recall is not None else None,
                "local_f1": round(f1, 4) if f1 is not None else None,
                "edited_n": edited_n,
                "unedited_n": unedited_n,
                "both_correct": qcounts["both_correct"],
                "iou_bbox_mean": _mean(iou_bbox),
                "iou_mask_mean": _mean(iou_mask),
                "loc_hit": qcounts["loc_hit"],
                "dual_metrics": _dual_metrics_for_present(present, rec_map),
            },
            "behavior": {
                "first_tools": dict(sorted(first_tools.items())),
                "executed_order_counts": dict(sorted(order_counts.items())),
                "first_tool_local_rate": _rate(
                    sum(1 for row in rows if str(row["behavior"].get("first_tool"))
                        in ("trufor", "pim")), n_records),
                "first_verdict_only_probe": beh_counts["first_verdict_only_probe"],
                "first_verdict_only_probe_not_tampered": beh_counts[
                    "first_verdict_only_probe_not_tampered"],
                "first_verdict_only_probe_uncertain": beh_counts[
                    "first_verdict_only_probe_uncertain"],
                "local_measured_before_first_verdict": beh_counts[
                    "local_measured_before_first_verdict"],
                "early_verdict_before_local": beh_counts[
                    "early_verdict_before_local"],
                "autonomous_calls": sum(row["behavior"]["autonomous_calls"]
                                        for row in rows),
                "proactive_pre_calls": sum(row["behavior"]["proactive_pre_calls"]
                                           for row in rows),
                "post_verdict_autonomous_calls": sum(
                    row["behavior"]["post_verdict_autonomous_calls"] for row in rows),
                "autonomous_samples": sum(
                    1 for row in rows if row["behavior"]["autonomous_calls"] > 0),
                "last_check_retest_calls": sum(
                    row["behavior"]["last_check_retest_calls"] for row in rows),
                "last_check_retest_samples": sum(
                    1 for row in rows
                    if row["behavior"]["last_check_retest_calls"] > 0),
                "correction_retest_calls": sum(
                    row["behavior"]["correction_retest_calls"] for row in rows),
                "last_check_checks": sum(
                    row["behavior"]["last_check_checks"] for row in rows),
                "last_check_feedback_samples": beh_counts[
                    "last_check_feedback_samples"],
                "pim_samples": beh_counts["pim_samples"],
                "trufor_samples": beh_counts["trufor_samples"],
                "double_local_samples": beh_counts["double_local_samples"],
                "duplicate_call_skips": sum(
                    row["behavior"]["duplicate_call_skips"] for row in rows),
            },
            "adoption": adoption_summary,
            "cost": {
                "input_tokens_total": sum(
                    int(v) for v in input_tokens if isinstance(v, (int, float))),
                "input_tokens_mean": _mean(input_tokens),
                "visual_tokens_total": sum(
                    int(v) for v in visual_tokens if isinstance(v, (int, float))),
                "visual_tokens_mean_per_call": _mean(visual_tokens),
                "visual_tokens_calls_available": len(visual_tokens),
                "generated_tokens_total": sum(
                    int(v) for v in generated_tokens if isinstance(v, (int, float))),
                "generated_tokens_mean": _mean(generated_tokens),
                "elapsed_total_s": round(sum(float(v) for v in elapsed
                                             if isinstance(v, (int, float))), 3),
                "elapsed_mean_s": _mean(elapsed),
                "elapsed_median_s": _median(elapsed),
                "expert_calls_total": sum(
                    int(v) for v in expert_calls if isinstance(v, (int, float))),
                "expert_calls_mean": _mean(expert_calls),
                "model_turns_mean": _mean(model_turns),
                "peak_vram_gb_max": max(
                    (float(v) for v in peak_vram if isinstance(v, (int, float))),
                    default=None),
                "gpu_mem_used_mb_max": gpu_peak_mb,
                "gpu_mem_total_mb": gpu_total_mb,
                "run_gpu_summary": run_gpu,
                "format_retries": sum(
                    int(rec.get("format_retries") or 0)
                    for rec in (rec_map[s["sample_id"]] for s in present)),
                "truncated_calls": sum(
                    int(rec.get("truncated_calls") or 0)
                    for rec in (rec_map[s["sample_id"]] for s in present)),
                "protocol_violations": sum(
                    int(rec.get("protocol_violations") or 0)
                    for rec in (rec_map[s["sample_id"]] for s in present)),
                "verdict_validation_failed": sum(
                    1 for rec in (rec_map[s["sample_id"]] for s in present)
                    if rec.get("verdict_validation_failed")),
                "budget_exhausted": sum(
                    1 for rec in (rec_map[s["sample_id"]] for s in present)
                    if "budget_exhausted" in str(rec.get("halting_reason") or "")),
                "evidence_check_failed": sum(
                    1 for rec in (rec_map[s["sample_id"]] for s in present)
                    if str(rec.get("evidence_check_status") or "") == "failed"),
                "synthesis_completed": sum(
                    1 for rec in (rec_map[s["sample_id"]] for s in present)
                    if str(rec.get("synthesis_status") or "") == "completed"),
                "synthesis_input_tokens_total": sum(
                    int(rec.get("synthesis_input_tokens") or 0)
                    for rec in (rec_map[s["sample_id"]] for s in present)),
                "synthesis_generated_tokens_total": sum(
                    int(rec.get("synthesis_generated_tokens") or 0)
                    for rec in (rec_map[s["sample_id"]] for s in present)),
                **(_perf_cost_stats(exp, arm, phase)),
            },
            "input": input_summary,
        }
        out["arms"][arm] = summary
        out.setdefault("_rows", {})[arm] = rows
        out.setdefault("_turn_rows", {})[arm] = turn_rows
        out["_records"] = rec_map
    # run metadata (wall, model config, prefix cache)
    for arm in arms:
        meta = _load_meta(exp, arm)
        if meta:
            out.setdefault("run_meta", {})[arm] = meta
    # A0/A1 paired differences (when both present)
    if "A0" in maps and "A1" in maps:
        paired = []
        for sample in samples:
            sid = sample["sample_id"]
            r0 = (maps["A0"] or {}).get(sid)
            r1 = (maps["A1"] or {}).get(sid)
            if not r0 or not r1:
                continue
            c0 = r0.get("model_calls") or []
            c1 = r1.get("model_calls") or []
            first_input_diff = None
            first_output_diff = None
            for i in range(max(len(c0), len(c1))):
                p0 = (c0[i].get("prompt_text") if i < len(c0) else None)
                p1 = (c1[i].get("prompt_text") if i < len(c1) else None)
                if first_input_diff is None and p0 != p1:
                    first_input_diff = i + 1
                o0 = (c0[i].get("effective_output") if i < len(c0) else None)
                o1 = (c1[i].get("effective_output") if i < len(c1) else None)
                if first_output_diff is None and o0 != o1:
                    first_output_diff = i + 1
            a0 = _call_input_audit(c0[0]) if c0 else {}
            a1 = _call_input_audit(c1[0]) if c1 else {}
            q0 = _quality_fields(r0, sample)
            q1 = _quality_fields(r1, sample)
            paired.append({
                "sample_id": sid,
                "truth_overall": q0["truth_overall"],
                "truth_local": q0["truth_local"],
                "a0_verdict": r0.get("verdict"),
                "a0_local": r0.get("local_manipulation"),
                "a1_verdict": r1.get("verdict"),
                "a1_local": r1.get("local_manipulation"),
                "a0_overall_correct": q0["overall_correct"],
                "a1_overall_correct": q1["overall_correct"],
                "a0_local_correct": q0["local_correct"],
                "a1_local_correct": q1["local_correct"],
                "a0_real_fp": q0["real_fp"],
                "a1_real_fp": q1["real_fp"],
                "overall_changed": (
                    (r0.get("verdict"), r0.get("local_manipulation"))
                    != (r1.get("verdict"), r1.get("local_manipulation"))),
                "a0_order": r0.get("executed_order"),
                "a1_order": r1.get("executed_order"),
                "a0_model_turns": r0.get("model_turns"),
                "a1_model_turns": r1.get("model_turns"),
                "a0_expert_calls": r0.get("expert_calls"),
                "a1_expert_calls": r1.get("expert_calls"),
                "a0_elapsed_s": r0.get("elapsed_s"),
                "a1_elapsed_s": r1.get("elapsed_s"),
                "a0_calls": len(c0),
                "a1_calls": len(c1),
                "first_prompt_identical": bool(c0 and c1 and c0[0].get("prompt_text") == c1[0].get("prompt_text")),
                "first_output_identical": bool(c0 and c1 and c0[0].get("effective_output") == c1[0].get("effective_output")),
                "first_input_diff_call_index": first_input_diff,
                "first_output_diff_call_index": first_output_diff,
                "a0_first_task_present": a0.get("initial_task_present"),
                "a1_first_task_present": a1.get("initial_task_present"),
                "a0_first_original_count": a0.get("original_count"),
                "a1_first_original_count": a1.get("original_count"),
            })
        out["paired"] = paired
    return out


def _flatten_row(row: dict, phase: str, arm: str) -> dict:
    rec = row["record"]
    q = row["quality"]
    b = row["behavior"]
    i = row["input"]
    return {
        "phase": phase,
        "arm": arm,
        "sample_id": row["sample_id"],
        "dataset": row["dataset"],
        "truth_overall": q["truth_overall"],
        "truth_local": q["truth_local"],
        "pred_overall": q["pred_overall"],
        "pred_local": q["pred_local"],
        "overall_correct": q["overall_correct"],
        "overall_abstain": q["overall_abstain"],
        "real_fp": q["real_fp"],
        "local_correct": q["local_correct"],
        "local_tp": q["local_tp"],
        "local_fp": q["local_fp"],
        "local_fn": q["local_fn"],
        "local_uncertain": q["local_uncertain"],
        "both_correct": q["both_correct"],
        "iou_bbox": q["iou_bbox"],
        "iou_mask": q["iou_mask"],
        "loc_hit": q["loc_hit"],
        "first_tool": b["first_tool"],
        "executed_order": b["executed_order"],
        "model_turns": rec.get("model_turns"),
        "expert_calls": rec.get("expert_calls"),
        "model_call_attempts": i["model_call_attempts"],
        "initial_task_calls": i["initial_task_calls"],
        "original_loaded_calls": i["original_loaded_calls"],
        "original_occurrences_total": i["original_occurrences_total"],
        "expert_attachment_total": i["expert_attachment_total"],
        "load_failures_total": i["load_failures_total"],
        "first_task_loss_call_index": i["first_task_loss_call_index"],
        "first_original_loss_call_index": i["first_original_loss_call_index"],
        "last_check_checks": b["last_check_checks"],
        "last_check_retest_calls": b["last_check_retest_calls"],
        "autonomous_calls": b["autonomous_calls"],
        "pim_samples": b["pim_samples"],
        "format_retries": rec.get("format_retries"),
        "truncated_calls": rec.get("truncated_calls"),
        "protocol_violations": rec.get("protocol_violations"),
        "verdict_validation_failed": rec.get("verdict_validation_failed"),
        "halting_reason": rec.get("halting_reason"),
        "synthesis_status": rec.get("synthesis_status"),
        "input_tokens": rec.get("input_tokens"),
        "generated_tokens": rec.get("generated_tokens"),
        "elapsed_s": rec.get("elapsed_s"),
        "peak_vram_gb": rec.get("peak_vram_gb"),
        "first_verdict_turn": b.get("first_verdict_turn"),
        "first_verdict_label": b.get("first_verdict_label"),
        "first_verdict_local": b.get("first_verdict_local"),
        "local_measured_before_first_verdict": b.get(
            "local_measured_before_first_verdict"),
        "early_verdict_before_local": b.get("early_verdict_before_local"),
        "first_verdict_only_probe": b.get("first_verdict_only_probe"),
        "trace_path": rec.get("trace_path"),
    }


def _trace_for_record(rec: dict) -> dict:
    raw = rec.get("trace_path")
    if not raw:
        return {}
    p = Path(str(raw))
    if not p.is_absolute():
        p = ROOT / p
    if not p.exists():
        return {}
    try:
        return _read_json(p)
    except Exception:  # noqa: BLE001
        return {}


def _evidence_brief(trace: dict) -> List[dict]:
    out = []
    for token in trace.get("evidence_chain") or []:
        if not isinstance(token, dict):
            continue
        candidates = []
        for cand in token.get("candidate_regions") or []:
            if not isinstance(cand, dict):
                continue
            candidates.append({
                "candidate_id": cand.get("candidate_id"),
                "bbox_normalized_1000": cand.get("bbox_normalized_1000"),
                "sources": cand.get("sources"),
                "mean_response": cand.get("mean_response"),
                "reliability": cand.get("reliability"),
                "strong_candidate": cand.get("strong_candidate"),
                "area_fraction": cand.get("area_fraction"),
            })
        out.append({
            "evidence_id": token.get("evidence_id"),
            "source": token.get("source"),
            "call_id": token.get("call_id"),
            "capability": token.get("capability"),
            "status": token.get("status"),
            "raw_metric": token.get("raw_metric"),
            "strength": token.get("strength"),
            "reliability": token.get("reliability"),
            "threshold": token.get("threshold"),
            "region_normalized_1000": token.get("region_normalized_1000"),
            "candidates": candidates,
            "candidate_spatial_relations": token.get(
                "candidate_spatial_relations"),
            "pim_region_check": token.get("pim_region_check"),
            "failure_kind": token.get("failure_kind"),
            "reason": token.get("reason"),
        })
    return out


def _case_payload(rec: dict, sample: dict, arm: str) -> dict:
    if not rec:
        return None
    inp = _input_record(rec)
    calls = rec.get("model_calls") or []
    trace = _trace_for_record(rec)
    final = trace.get("final_verdict") or {}
    return {
        "arm": arm,
        "sample_id": sample.get("sample_id"),
        "label": sample.get("label"),
        "local_manipulation_truth": sample.get("local_manipulation"),
        "verdict": rec.get("verdict"),
        "verdict_status": rec.get("verdict_status"),
        "local_manipulation_pred": rec.get("local_manipulation"),
        "certainty": rec.get("certainty"),
        "executed_order": rec.get("executed_order"),
        "first_tool": rec.get("first_tool"),
        "model_turns": rec.get("model_turns"),
        "expert_calls": rec.get("expert_calls"),
        "report": rec.get("report"),
        "reasoning": rec.get("reasoning"),
        "synthesis": rec.get("synthesis"),
        "synthesis_status": rec.get("synthesis_status"),
        "suspicious_regions": rec.get("suspicious_regions"),
        "trace_path": rec.get("trace_path"),
        "input_summary": {k: v for k, v in inp.items() if k != "calls"},
        "calls_context": [
            {
                "turn": c.get("turn"),
                "attempt": c.get("attempt"),
                "protocol_mode": c.get("protocol_mode"),
                "prompt_sha256": c.get("prompt_sha256"),
                "images_attached": c.get("images_attached"),
                "context_audit": c.get("context_audit"),
                "raw_output": c.get("raw_output"),
                "effective_output": c.get("effective_output"),
            }
            for c in calls
        ],
        "first_call_prompt_excerpt": {
            "initial_task_present": inp["calls"][0]["initial_task_present"]
            if inp["calls"] else None,
            "message_roles": inp["calls"][0].get("message_roles")
            if inp["calls"] else None,
            "first_user_task": DEEP_INITIAL_TASK,
            "prompt_chars": inp["calls"][0].get("prompt_chars")
            if inp["calls"] else None,
        },
        "trace_context": {
            "evidence_chain": _evidence_brief(trace),
            "last_check_checks": final.get("last_check_checks"),
            "last_check_unresolved": final.get("last_check_unresolved"),
            "first_verdict_attempt": rec.get("first_verdict_attempt"),
            "review_action_permission_audit": final.get(
                "review_action_permission_audit"),
            "abstention_reasons": rec.get("abstention_reasons"),
            "conversation_turns": [
                {
                    "index": i,
                    "from": turn.get("from"),
                    "value_excerpt": str(turn.get("value") or "")[:1200],
                    "has_image_paths": bool(turn.get("image_paths")),
                    "image_paths_count": len(turn.get("image_paths") or []),
                    "image_meta": turn.get("image_meta"),
                }
                for i, turn in enumerate(trace.get("conversations") or [])
            ],
        },
    }


def _validate_a1_integrity(phase: str, samples: List[dict],
                           rec_map: Dict[str, dict], exp: Path) -> dict:
    """Strict consistency checks for A1 records/traces (offline)."""
    violations: List[dict] = []
    counts = Counter()
    checked_calls = 0
    checked_traces = 0
    expected_initial = "<image>\n" + DEEP_INITIAL_TASK

    def _bad(sid: str, where: str, code: str, detail: Any = None):
        violations.append({
            "sample_id": sid, "where": where, "code": code,
            "detail": detail,
        })

    for sample in samples:
        sid = str(sample["sample_id"])
        rec = rec_map.get(sid)
        if not rec:
            continue
        calls = rec.get("model_calls") or []
        trace = _trace_for_record(rec)
        conv = trace.get("conversations") or []
        if not trace:
            _bad(sid, "trace", "missing_trace")
        else:
            checked_traces += 1
            if not conv:
                _bad(sid, "trace.conversations", "empty_conversations")
            else:
                first = conv[0]
                if str(first.get("from") or "").lower() != "user":
                    _bad(sid, "trace.conversations[0]", "first_not_user",
                         first.get("from"))
                if first.get("value") != expected_initial:
                    _bad(sid, "trace.conversations[0]", "initial_value_mismatch")
                for i, turn in enumerate(conv):
                    if str(turn.get("from") or "").lower() != "user":
                        if turn.get("image_paths") or turn.get("image_meta"):
                            _bad(sid, f"trace.conversations[{i}]",
                                 "image_on_non_user_turn", turn.get("from"))
                    else:
                        if len(turn.get("image_paths") or []) > 4:
                            _bad(sid, f"trace.conversations[{i}]",
                                 "user_turn_images_gt4",
                                 len(turn.get("image_paths") or []))
        if not calls:
            _bad(sid, "record.model_calls", "no_model_calls")
        if trace:
            tmeta = trace.get("metadata") or {}
            tmc = tmeta.get("model_calls") or []
            if tmc != calls:
                _bad(sid, "trace.metadata.model_calls",
                     "trace_record_model_calls_mismatch",
                     [len(tmc), len(calls)])
            tsum = tmeta.get("context_audit_summary") or {}
            if not isinstance(tsum, dict) or not tsum:
                _bad(sid, "trace.metadata.context_audit_summary", "missing")
            else:
                if tsum.get("calls") != len(calls):
                    _bad(sid, "trace.metadata.context_audit_summary",
                         "calls_count_mismatch",
                         [tsum.get("calls"), len(calls)])
                for flag in (
                        "all_calls_initial_task_present",
                        "all_calls_initial_task_matches_mode",
                        "all_calls_original_loaded",
                        "all_calls_original_count_one",
                        "all_calls_no_load_failures"):
                    if tsum.get(flag) is not True:
                        _bad(sid, "trace.metadata.context_audit_summary",
                             f"{flag}_not_true", tsum.get(flag))
                ca_list = [c.get("context_audit") or {} for c in calls]
                if tsum.get("original_counts") != [
                        (ca.get("original_count") or 0) for ca in ca_list]:
                    _bad(sid, "trace.metadata.context_audit_summary",
                         "original_counts_mismatch")
                if tsum.get("expert_attachment_counts") != [
                        (ca.get("expert_attachment_count") or 0)
                        for ca in ca_list]:
                    _bad(sid, "trace.metadata.context_audit_summary",
                         "expert_attachment_counts_mismatch")
                if tsum.get("images_total") != [
                        (ca.get("images_total") or 0) for ca in ca_list]:
                    _bad(sid, "trace.metadata.context_audit_summary",
                         "images_total_mismatch")
        for idx, call in enumerate(calls, 1):
            checked_calls += 1
            where = f"call[{idx}]"
            ca = call.get("context_audit")
            if not isinstance(ca, dict) or not ca:
                _bad(sid, where, "missing_context_audit")
                continue
            counts["calls_with_context_audit"] += 1
            if ca.get("request_mode") != "deep":
                _bad(sid, where, "request_mode", ca.get("request_mode"))
            if not ca.get("initial_task_present"):
                _bad(sid, where, "initial_task_missing")
            if not ca.get("initial_task_matches_mode"):
                _bad(sid, where, "initial_task_not_exact",
                     ca.get("first_user_message_chars"))
            orig = ca.get("original_image") or {}
            if not (ca.get("original_loaded") and orig.get("loaded")):
                _bad(sid, where, "original_not_loaded", orig)
            if ca.get("original_count") != 1 or orig.get("count") != 1:
                _bad(sid, where, "original_count_not_one",
                     [ca.get("original_count"), orig.get("count")])
            if ca.get("original_occurrences") != 1:
                _bad(sid, where, "original_occurrences_not_one",
                     ca.get("original_occurrences"))
            if orig.get("expected") is not True or orig.get("error"):
                _bad(sid, where, "original_expected_or_error", orig)
            attachments = ca.get("expert_attachments") or []
            if ca.get("expert_attachment_count") != len(attachments):
                _bad(sid, where, "attachment_count_mismatch",
                     [ca.get("expert_attachment_count"), len(attachments)])
            order = ca.get("image_order") or []
            if len(order) != ca.get("images_total"):
                _bad(sid, where, "image_order_len_mismatch",
                     [len(order), ca.get("images_total")])
            if ca.get("images_total") != ca.get("images_in_messages"):
                _bad(sid, where, "images_total_vs_messages",
                     [ca.get("images_total"), ca.get("images_in_messages")])
            if ca.get("images_total") != (
                    int(ca.get("original_count") or 0)
                    + len(attachments)):
                _bad(sid, where, "images_total_vs_parts")
            if ca.get("load_failures"):
                _bad(sid, where, "load_failures", ca.get("load_failures"))
            roles = ca.get("message_roles") or []
            if ca.get("messages_len") != len(roles):
                _bad(sid, where, "messages_len_mismatch")
            if len(roles) < 2 or roles[0] != "system" or roles[1] != "user":
                _bad(sid, where, "message_role_prefix", roles[:3])
            if not order:
                _bad(sid, where, "no_images_in_audit")
            else:
                first_img = order[0]
                if first_img.get("role") != "original":
                    _bad(sid, where, "first_image_not_original",
                         first_img.get("role"))
                if first_img.get("message_index") != 1:
                    _bad(sid, where, "original_message_index",
                         first_img.get("message_index"))
                if sum(1 for im in order if im.get("role") == "original") != 1:
                    _bad(sid, where, "duplicate_original_in_order")
                seen_pairs = set()
                for im in order:
                    mi = im.get("message_index")
                    if not isinstance(mi, int) or mi < 0 or mi >= len(roles):
                        _bad(sid, where, "image_message_index_invalid", mi)
                    elif roles[mi] != "user":
                        _bad(sid, where, "image_on_non_user_message",
                             [mi, roles[mi]])
                    pair = (mi, im.get("visible_path"), im.get("role"))
                    if pair in seen_pairs:
                        _bad(sid, where, "duplicate_image_in_message", pair)
                    seen_pairs.add(pair)
                    vp = str(im.get("visible_path") or "")
                    if vp.startswith("/") or "/root/" in vp or ".." in vp:
                        _bad(sid, where, "unsafe_visible_path", vp)
                    if im.get("role") != "original" and not vp.startswith(
                            "evidence/"):
                        _bad(sid, where, "non_anonymous_evidence_path", vp)
            # The rendered prompt must contain the mode task and every call's
            # audit hash must match the prompt text.
            prompt = str(call.get("prompt_text") or "")
            if DEEP_INITIAL_TASK not in prompt:
                _bad(sid, where, "task_not_in_rendered_prompt")
            if prompt.count(DEEP_INITIAL_TASK) != 1:
                _bad(sid, where, "task_occurrences_not_one",
                     prompt.count(DEEP_INITIAL_TASK))
            if prompt.count("<|vision_start|>") != int(
                    ca.get("images_total") or 0):
                _bad(sid, where, "vision_placeholders_vs_images",
                     [prompt.count("<|vision_start|>"), ca.get("images_total")])
            if "/root/" in prompt or "/autodl-tmp/" in prompt:
                _bad(sid, where, "real_path_in_prompt")
            if ca.get("prompt_sha256") and call.get("prompt_sha256"):
                if ca.get("prompt_sha256") != call.get("prompt_sha256"):
                    # hashes may differ in truncation length; compare prefixes
                    h1 = str(ca.get("prompt_sha256"))
                    h2 = str(call.get("prompt_sha256"))
                    if not (h1.startswith(h2) or h2.startswith(h1)):
                        _bad(sid, where, "prompt_hash_mismatch", [h1, h2])
            if int(ca.get("temporary_feedback_count") or 0) != len(
                    ca.get("temporary_feedback") or []):
                _bad(sid, where, "temporary_feedback_count_mismatch")
            st = call.get("input_stats") or {}
            for ck, sk in (("input_tokens", "input_tokens"),
                           ("image_tokens", "image_tokens"),
                           ("pil_images_attached", "pil_images_attached")):
                if ca.get(ck) is not None and st.get(sk) is not None and \
                        ca.get(ck) != st.get(sk):
                    _bad(sid, where, f"audit_vs_input_stats_{ck}",
                         [ca.get(ck), st.get(sk)])
            if call.get("images_attached") is not None and \
                    int(call.get("images_attached") or 0) != int(
                        ca.get("images_total") or 0):
                _bad(sid, where, "images_attached_vs_audit",
                     [call.get("images_attached"), ca.get("images_total")])
    return {
        "schema": "original_image_context_integrity_14185/1",
        "phase": phase,
        "arm": "A1",
        "records": len(rec_map),
        "calls": checked_calls,
        "traces_checked": checked_traces,
        "violations_count": len(violations),
        "violations": violations[:200],
        "ok": not violations,
        "checks": dict(counts),
    }


def _validate_prompt_render(phase: str, rec_map: Dict[str, dict]) -> dict:
    """Verify rendered prompt roles/image placement against context_audit."""
    viol: List[dict] = []
    calls = 0
    att = 0
    bad_att = 0
    for sid, r in sorted(rec_map.items()):
        trace = _trace_for_record(r)
        ev_ids = {
            e.get("evidence_id") for e in (trace.get("evidence_chain") or [])
            if isinstance(e, dict)
        }
        for ci, call in enumerate(r.get("model_calls") or [], 1):
            calls += 1
            ca = call.get("context_audit") or {}
            p = str(call.get("prompt_text") or "")
            segs = re.split(r"<\|im_start\|>", p)[1:]
            roles = []
            vcounts = []
            for seg in segs:
                roles.append(seg.split("\n", 1)[0].strip())
                vcounts.append(seg.count("<|vision_start|>"))
            msgs = list(zip(roles, vcounts))
            if segs and roles and roles[-1] == "assistant":
                tail = segs[-1].split("\n", 1)[1] if "\n" in segs[-1] else ""
                if tail.strip() == "":
                    msgs = msgs[:-1]
            if [x[0] for x in msgs] != ca.get("message_roles"):
                viol.append({"sample_id": sid, "call": ci,
                             "code": "roles_render_vs_audit",
                             "detail": [[x[0] for x in msgs],
                                        ca.get("message_roles")]})
            if sum(vcounts) != int(ca.get("images_total") or 0):
                viol.append({"sample_id": sid, "call": ci,
                             "code": "vision_count",
                             "detail": [sum(vcounts), ca.get("images_total")]})
            if not msgs or msgs[0] != ("system", 0):
                viol.append({"sample_id": sid, "call": ci,
                             "code": "system_images"})
            user_segs = [x for x in msgs if x[0] == "user"]
            if not user_segs or user_segs[0][1] != 1:
                viol.append({"sample_id": sid, "call": ci,
                             "code": "first_user_images",
                             "detail": user_segs[:1]})
            if any(vc != 0 for ro, vc in msgs if ro == "assistant"):
                viol.append({"sample_id": sid, "call": ci,
                             "code": "assistant_images"})
            if p.count(DEEP_INITIAL_TASK) != 1:
                viol.append({"sample_id": sid, "call": ci,
                             "code": "task_count",
                             "detail": p.count(DEEP_INITIAL_TASK)})
            for at in ca.get("expert_attachments") or []:
                att += 1
                eid = at.get("evidence_id")
                vp = str(at.get("visible_path") or "")
                if eid and eid not in ev_ids:
                    bad_att += 1
                    viol.append({"sample_id": sid, "call": ci,
                                 "code": "attachment_eid_not_in_chain",
                                 "detail": [eid, vp]})
                if eid and vp.startswith("evidence/") and not vp.startswith(
                        f"evidence/{eid}/"):
                    bad_att += 1
                    viol.append({"sample_id": sid, "call": ci,
                                 "code": "attachment_path_eid_mismatch",
                                 "detail": [eid, vp]})
    return {
        "schema": "prompt_render_validation_14185/1",
        "phase": phase,
        "arm": "A1",
        "calls": calls,
        "attachments": att,
        "bad_attachments": bad_att,
        "violations_count": len(viol),
        "violations": viol[:100],
        "ok": not viol,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--exp", type=Path, default=EXP_DEFAULT)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    exp = args.exp.resolve()
    out_dir = args.out or (exp / "analysis")
    out_dir.mkdir(parents=True, exist_ok=True)
    all_summary = {}
    all_flat = []
    for phase, manifest_name, arms_override in PHASES:
        manifest = exp / "manifests" / manifest_name
        if not manifest.exists():
            continue
        samples = _read_json(manifest)["samples"]
        arms = ("A0", "A1")
        maps = {arm: _records_map(phase, arm, exp) for arm in arms}
        # Only include phases with at least one arm for each present record.
        if not any(maps[a] for a in arms):
            continue
        if phase == "60":
            sample_ids = {str(s["sample_id"]) for s in samples}
            if any(set(maps[a]) != sample_ids for a in arms):
                print(f"[{phase}] skipped: incomplete full60 "
                      f"({ {a: len(maps[a]) for a in arms} })")
                continue
        # Skip incomplete phase in summary output if one arm missing, but still
        # write what is available for progress visibility.
        summary = _summarize_phase(phase, samples, list(arms), maps, exp)
        # Remove private keys before saving summary.
        public = {k: v for k, v in summary.items() if not k.startswith("_")}
        all_summary[phase] = public
        _write_json(out_dir / f"summary_{phase}.json", public)
        if maps.get("A1"):
            integrity = _validate_a1_integrity(
                phase, samples, maps["A1"], exp)
            _write_json(out_dir / f"validation_integrity_A1_{phase}.json",
                        integrity)
            render_check = _validate_prompt_render(phase, maps["A1"])
            _write_json(
                out_dir / f"validation_prompt_render_A1_{phase}.json",
                render_check)
        # Flatten per-image.
        flat_rows = []
        turn_rows = []
        for arm in arms:
            rows = summary.get("_rows", {}).get(arm, [])
            turn_rows.extend(summary.get("_turn_rows", {}).get(arm, []))
            for row in rows:
                flat_rows.append(_flatten_row(row, phase, arm))
        all_flat.extend(flat_rows)
        if flat_rows:
            keys = list(flat_rows[0].keys())
            with (out_dir / f"per_image_{phase}.csv").open(
                    "w", encoding="utf-8", newline="") as fh:
                writer = csv.DictWriter(fh, fieldnames=keys)
                writer.writeheader()
                writer.writerows(flat_rows)
            _write_json(out_dir / f"per_image_{phase}.json", flat_rows)
        if turn_rows:
            keys = list(turn_rows[0].keys())
            with (out_dir / f"turn_input_stats_{phase}.csv").open(
                    "w", encoding="utf-8", newline="") as fh:
                writer = csv.DictWriter(fh, fieldnames=keys)
                writer.writeheader()
                writer.writerows(turn_rows)
            _write_json(out_dir / f"turn_input_stats_{phase}.json", turn_rows)
        # Paired A0/A1 changes.
        if summary.get("paired"):
            _write_json(out_dir / f"paired_A0_to_A1_{phase}.json",
                        summary["paired"])
            changed = []
            for pr in summary["paired"]:
                if not pr["first_prompt_identical"] or not pr["first_output_identical"]:
                    changed.append(pr)
            _write_json(out_dir / f"paired_changed_{phase}.json", changed)
            quality_changed = [
                pr for pr in summary["paired"]
                if pr.get("overall_changed")
                or pr.get("a0_overall_correct") != pr.get("a1_overall_correct")
                or pr.get("a0_local_correct") != pr.get("a1_local_correct")
                or pr.get("a0_real_fp") != pr.get("a1_real_fp")
            ]
            _write_json(out_dir / f"paired_quality_changed_{phase}.json",
                        quality_changed)
        # Cases for focus IDs (all arms available in this phase).
        cases = {}
        for sid in FOCUS_IDS:
            sample = next((s for s in samples if s["sample_id"] == sid), None)
            if not sample:
                continue
            cases[sid] = {
                arm: _case_payload((maps.get(arm) or {}).get(sid), sample, arm)
                for arm in arms if (maps.get(arm) or {}).get(sid)
            }
        if cases:
            _write_json(out_dir / f"cases_{phase}.json", cases)
        print(f"[{phase}] arms={list(public.get('arms', {}))} "
              f"records={len(flat_rows)}")
    # Combined flat rows across phases (60 included; 16/remaining overlap
    # intentionally only in flat rows labelled by phase).
    if all_flat and len(all_summary) > 1:
        keys = list(all_flat[0].keys())
        with (out_dir / "per_image_all_phases.csv").open(
                "w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=keys)
            writer.writeheader()
            writer.writerows(all_flat)
    if len(all_summary) > 1:
        _write_json(out_dir / "summary_all_phases.json", all_summary)
    _write_json(out_dir / "config_14185.json", _collect_config(exp))
    print(f"analysis written to {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
