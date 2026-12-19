#!/usr/bin/env python3
"""§14.149 remaining-44 deep evaluation + full-60 analysis vs §14.141 main.

Reuses §14.147 16-sample C results unchanged, merges with the new remaining-44
runs (batch1+batch2) into the complete 60-image set, compares against the
§14.141 formal-main full60 baseline, and reports stratified metrics for
original 16 / remaining 44 / full 60, autonomy/stopping behavior, PIM rates,
costs, and per-image changes.

Read-only over existing results: truth comes from samples_60.json (records.json
local_manipulation is the model prediction, not truth).
"""
from __future__ import annotations

import csv
import importlib.util
import json
import re
import statistics
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

_spec = importlib.util.spec_from_file_location(
    "analyze_deep_phased_14146",
    ROOT / "scripts" / "analyze_deep_phased_14146.py")
base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base)  # type: ignore[union-attr]

from state_machine.candidate_policy import candidate_strength_assessment  # noqa: E402

EXP = ROOT / "sft_data" / "deep_dual_investigation_14149_20261219"
EXP16 = ROOT / "sft_data" / "deep_dual_investigation_14147_20261218"
BASE60 = ROOT / "sft_data" / "deep_review_independent_synthesis_14141_20261215" / "full60"
S60 = ROOT / "sft_data" / "deep_review_delivery_14138_20261215" / "samples_60.json"
S16 = EXP16 / "samples_16.json"
OUT = EXP / "analysis"
COMBINED = EXP / "combined_60"

EXPECTED_PROMPT_SHA = {
    "before_deep_prompt": "8270f418371e3fea",
    "investigation_system_prompt": "141d23d8da350928",
    "formal_verdict_system_prompt": "2ceea5e43b445c2e",
    "phase_switch_formal_template": "a6eaafc2484b7648",
    "last_check_return_template": "a04bceeb22bd0362",
    "verdict_schema_line": "57f93864bcf8f928",
}
USER_REQUEST_AFTER_SHA = "88c5a93948f0fa6f"


def load_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha16(text: str) -> str:
    import hashlib
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()[:16]


def mean(vals) -> Optional[float]:
    v = [float(x) for x in vals if x is not None]
    return round(statistics.mean(v), 4) if v else None


def median(vals) -> Optional[float]:
    v = [float(x) for x in vals if x is not None]
    return round(statistics.median(v), 4) if v else None


def p95(vals) -> Optional[float]:
    import numpy as np
    v = [float(x) for x in vals if x is not None]
    return round(float(np.percentile(v, 95)), 4) if v else None


# ---------------------------------------------------------------------------
# Trace extraction: candidate signals + prompt request
# ---------------------------------------------------------------------------

def _extract_user_request_text(trace: dict) -> Optional[str]:
    for call in ((trace.get("metadata") or {}).get("model_calls") or []):
        text = call.get("prompt_text") or ""
        m = re.search(r"<\|im_start\|>user\n(.*?)<\|im_end\|>", text, re.S)
        if m:
            val = m.group(1)
            val = re.sub(r"<\|vision_start\|>.*?<\|vision_end\|>", "", val, flags=re.S)
            return val.strip()
    return None


def extract_trace_signals(trace: dict) -> dict:
    """Extract TruFor candidate strengths and PIM region info from a trace."""
    trufor_cands = []
    probe_score = None
    trufor_score = None
    pim_info = None
    for e in trace.get("evidence_chain") or []:
        src = e.get("source")
        if src == "probe_dino_expert":
            probe_score = e.get("raw_metric")
        elif src == "trufor_expert":
            trufor_score = e.get("raw_metric")
            for c in e.get("candidate_regions") or []:
                ps = (c.get("per_source") or {}).get("trufor") or {}
                cand = {
                    "candidate_id": c.get("candidate_id"),
                    "bbox": c.get("bbox_normalized_1000"),
                    "sources": c.get("sources"),
                    "mean_response": ps.get("mean_response", c.get("mean_response")),
                    "reliability": ps.get("reliability", c.get("reliability")),
                    "area_fraction": c.get("area_fraction"),
                    "policy": candidate_strength_assessment(c),
                }
                trufor_cands.append(cand)
        elif src == "pim_expert":
            pr = e.get("pim_region_check") or {}
            pim_info = {
                "evidence_id": e.get("evidence_id"),
                "raw_metric": e.get("raw_metric"),
                "map_stats": e.get("map_stats"),
                "requested_region": pr.get("requested_region"),
                "prior_candidate_regions": pr.get("prior_candidate_regions") or [],
                "independent_candidates": pr.get("independent_candidates") or [],
                "independent_details": pr.get("independent_candidate_details") or [],
                "actual_high_response": pr.get("actual_high_response"),
                "candidate_regions": e.get("candidate_regions") or [],
            }
    own_tr = [c for c in trufor_cands if "trufor" in (c.get("sources") or [])]
    strong = [c for c in own_tr if (c.get("policy") or {}).get("strong_candidate")]
    high_resp = [c for c in own_tr if (c.get("mean_response") or 0) >= 0.75]
    hr_lr = [c for c in own_tr if (c.get("mean_response") or 0) >= 0.75
             and (c.get("reliability") is None or c.get("reliability") < 0.60)]
    max_mean = max((c.get("mean_response") or 0 for c in own_tr), default=None)
    max_rel = max((c.get("reliability") or 0 for c in own_tr), default=None)
    return {
        "probe_score_trace": probe_score,
        "trufor_score_trace": trufor_score,
        "trufor_candidates": own_tr,
        "trufor_candidate_count": len(own_tr),
        "trufor_strong_count": len(strong),
        "trufor_high_resp_count": len(high_resp),
        "trufor_high_resp_low_rel_count": len(hr_lr),
        "trufor_max_mean_response": round(max_mean, 4) if max_mean is not None else None,
        "trufor_max_reliability": round(max_rel, 4) if max_rel is not None else None,
        "pim": pim_info,
    }


# ---------------------------------------------------------------------------
# Row enrichment
# ---------------------------------------------------------------------------

def _override_verdict_validation(row: dict, rec: dict) -> None:
    flag = bool(rec.get("verdict_validation_failed")) or (
        rec.get("verdict_status") == "verdict_validation_failed")
    if flag:
        row["verdict_status"] = "verdict_validation_failed"
        row["verdict_validation_failed_flag"] = True
    else:
        row["verdict_validation_failed_flag"] = bool(
            row.get("verdict_status") == "verdict_validation_failed")


def _first_finish_info(row: dict) -> dict:
    fins = row.get("finish_reasons") or []
    if not fins:
        return {
            "initial_finish_turn": None,
            "initial_finish_measured_tools_count": None,
            "initial_finish_measured_tools": [],
            "initial_finish_reason": None,
            "initial_finish_had_global": None,
            "initial_finish_had_local": None,
            "initial_finish_all_three": None,
        }
    f = fins[0]
    mt = f.get("measured_tools") or {}
    g = list(mt.get("global") or [])
    l = list(mt.get("local") or [])
    allt = list(dict.fromkeys(g + l))
    return {
        "initial_finish_turn": f.get("turn"),
        "initial_finish_measured_tools_count": len(allt),
        "initial_finish_measured_tools": allt,
        "initial_finish_reason": f.get("reason"),
        "initial_finish_had_global": bool(g),
        "initial_finish_had_local": bool(l),
        "initial_finish_all_three": len(allt) >= 3,
    }


def enrich_dual_row(rec: dict, sample: dict, source_group: str) -> dict:
    row = base.enrich_b(rec, sample)
    _override_verdict_validation(row, rec)
    trace_path = rec.get("trace_path")
    trace = base.load_trace(rec) if trace_path else {}
    sig = extract_trace_signals(trace)
    # Verify prompt user request hash (first model call)
    ureq = _extract_user_request_text(trace)
    row.update({
        "source_group": source_group,
        "record_arm": rec.get("arm"),
        "probe_score": (rec.get("probe_score") if rec.get("probe_score") is not None
                        else sig["probe_score_trace"]),
        "trufor_score": (rec.get("trufor_score") if rec.get("trufor_score") is not None
                         else sig["trufor_score_trace"]),
        "trace_prompt_request_sha16": sha16(ureq) if ureq is not None else None,
        "trace_prompt_request_matches_14147": (
            sha16(ureq) == USER_REQUEST_AFTER_SHA if ureq is not None else None),
        "trace_probe_score": sig["probe_score_trace"],
        "trace_trufor_score": sig["trufor_score_trace"],
        "trufor_candidates": sig["trufor_candidates"],
        "trufor_candidate_count": sig["trufor_candidate_count"],
        "trufor_strong_count": sig["trufor_strong_count"],
        "trufor_high_resp_count": sig["trufor_high_resp_count"],
        "trufor_high_resp_low_rel_count": sig["trufor_high_resp_low_rel_count"],
        "trufor_max_mean_response": sig["trufor_max_mean_response"],
        "trufor_max_reliability": sig["trufor_max_reliability"],
        "pim_trace_info": sig["pim"],
        "format_retries_raw": rec.get("format_retries"),
        "truncated_calls_raw": rec.get("truncated_calls"),
        "protocol_violations_raw": rec.get("protocol_violations"),
        "synthesis_status_raw": rec.get("synthesis_status"),
        "synthesis_failure_reason_raw": rec.get("synthesis_failure_reason"),
        "frozen_fields_preserved_raw": rec.get("synthesis_frozen_fields_preserved"),
        "evidence_chain_preserved_raw": rec.get("synthesis_evidence_chain_preserved"),
        "verdict_validation_failed_raw": rec.get("verdict_validation_failed"),
        "peak_vram_gb_raw": rec.get("peak_vram_gb"),
        "halting_reason_raw": rec.get("halting_reason"),
        "counters_budget_exhausted": bool(
            (rec.get("counters") or {}).get("budget_exhausted")
            or (rec.get("counters") or {}).get("budget_exhausted_flag")),
    })
    row.update(_first_finish_info(row))
    # first formal verdict expert coverage (from enrich_b fields)
    g_tools = row.get("first_verdict_global_measured_tools") or []
    l_tools = row.get("first_verdict_local_measured_tools") or []
    all_first = list(dict.fromkeys(list(g_tools) + list(l_tools)))
    row["first_formal_measured_tools"] = all_first
    row["first_formal_measured_tools_count"] = len(all_first)
    row["first_formal_all_three"] = len(all_first) >= 3
    return row


def enrich_main_row(rec: dict, sample: dict, source_group: str) -> dict:
    row = base.enrich_common(rec, sample)
    _override_verdict_validation(row, rec)
    trace_path = rec.get("trace_path")
    trace = base.load_trace(rec) if trace_path else {}
    sig = extract_trace_signals(trace)
    checks = rec.get("last_check_checks") or []
    lc_called = [c for c in checks if isinstance(c, dict)
                 and (c.get("after_check") == "called" or c.get("called_tool"))]
    row.update({
        "source_group": source_group,
        "record_arm": rec.get("arm"),
        "probe_score": (rec.get("probe_score") if rec.get("probe_score") is not None
                        else sig["probe_score_trace"]),
        "trufor_score": (rec.get("trufor_score") if rec.get("trufor_score") is not None
                         else sig["trufor_score_trace"]),
        "trace_probe_score": sig["probe_score_trace"],
        "trace_trufor_score": sig["trufor_score_trace"],
        "trufor_candidates": sig["trufor_candidates"],
        "trufor_candidate_count": sig["trufor_candidate_count"],
        "trufor_strong_count": sig["trufor_strong_count"],
        "trufor_high_resp_count": sig["trufor_high_resp_count"],
        "trufor_high_resp_low_rel_count": sig["trufor_high_resp_low_rel_count"],
        "trufor_max_mean_response": sig["trufor_max_mean_response"],
        "trufor_max_reliability": sig["trufor_max_reliability"],
        "pim_trace_info": sig["pim"],
        "last_check_checks_count": len(checks),
        "last_check_checks_kinds": [c.get("kind") for c in checks
                                    if isinstance(c, dict)],
        "last_check_after_check_called_n": len(lc_called),
        "last_check_called_tools": [c.get("called_tool") for c in lc_called],
        "format_retries": rec.get("format_retries"),
        "truncated_calls": rec.get("truncated_calls"),
        "protocol_violations": rec.get("protocol_violations"),
        "verdict_validation_failed_raw": rec.get("verdict_validation_failed"),
        "synthesis_status": rec.get("synthesis_status"),
        "frozen_fields_preserved": rec.get("synthesis_frozen_fields_preserved"),
        "evidence_chain_preserved": rec.get("synthesis_evidence_chain_preserved"),
        "input_tokens": rec.get("input_tokens"),
        "generated_tokens": rec.get("generated_tokens"),
        "investigation_elapsed_s": rec.get("investigation_elapsed_s"),
        "synthesis_elapsed_s": rec.get("synthesis_elapsed_s"),
        "end_to_end_elapsed_s": rec.get("end_to_end_elapsed_s"),
        "elapsed_s": rec.get("elapsed_s"),
        "peak_vram_gb": rec.get("peak_vram_gb"),
        "halting_reason": rec.get("halting_reason"),
    })
    return row


# ---------------------------------------------------------------------------
# Aggregation
# ---------------------------------------------------------------------------

def balanced_accuracy(rows: List[dict]) -> dict:
    fake = [r for r in rows if r["label"] == "Fake"]
    real = [r for r in rows if r["label"] == "Real"]
    tpr = (sum(1 for r in fake if r["verdict"] == "Fake") / len(fake)) if fake else None
    tnr = (sum(1 for r in real if r["verdict"] == "Real") / len(real)) if real else None
    ba = ((tpr or 0) + (tnr or 0)) / 2 if (tpr is not None and tnr is not None) else None
    edited = [r for r in rows if r["edited"]]
    unedited = [r for r in rows if not r["edited"]]
    ltpr = (sum(1 for r in edited if r["local_manipulation"] == "Tampered") / len(edited)) if edited else None
    ltnr = (sum(1 for r in unedited if r["local_manipulation"] == "Not tampered") / len(unedited)) if unedited else None
    lba = ((ltpr or 0) + (ltnr or 0)) / 2 if (ltpr is not None and ltnr is not None) else None
    return {
        "overall_tpr_fake": round(tpr, 4) if tpr is not None else None,
        "overall_tnr_real": round(tnr, 4) if tnr is not None else None,
        "overall_balanced_accuracy": round(ba, 4) if ba is not None else None,
        "local_tpr_tampered": round(ltpr, 4) if ltpr is not None else None,
        "local_tnr_not_tampered": round(ltnr, 4) if ltnr is not None else None,
        "local_balanced_accuracy": round(lba, 4) if lba is not None else None,
    }


def expert_count(row: dict) -> int:
    return len(row.get("executed_order") or [])


def common_behavior_metrics(rows: List[dict]) -> dict:
    n = len(rows)
    first_tools = Counter(r.get("first_tool") for r in rows)
    order_counts = Counter(tuple(r.get("executed_order") or []) for r in rows)
    ec = Counter(expert_count(r) for r in rows)
    pim = sum(1 for r in rows if r.get("pim_called") or "pim" in (r.get("executed_order") or []))
    return {
        "first_tool_distribution": {str(k): first_tools.get(k, 0)
                                    for k in ("probe", "trufor", "pim", None) if first_tools.get(k, 0) or k in ("probe", "trufor", "pim")},
        "first_tool_counts_all": dict(first_tools),
        "order_counts": {" > ".join(k) if k else "none": v for k, v in order_counts.items()},
        "expert_count_distribution": {str(k): v for k, v in sorted(ec.items(), key=lambda x: (x[0] is None, x[0]))},
        "single_expert_n": ec.get(1, 0),
        "double_expert_n": ec.get(2, 0),
        "triple_expert_n": ec.get(3, 0),
        "single_expert_rate": round(ec.get(1, 0) / n, 4) if n else None,
        "double_expert_rate": round(ec.get(2, 0) / n, 4) if n else None,
        "triple_expert_rate": round(ec.get(3, 0) / n, 4) if n else None,
        "pim_called_n": pim,
        "pim_call_rate": round(pim / n, 4) if n else None,
        "last_check_trigger_samples_n": sum(
            1 for r in rows if r.get("last_check_checks_count") or r.get("last_check_checks")),
        "last_check_trigger_events_total": sum(
            int(r.get("last_check_checks_count") or len(r.get("last_check_checks") or []))
            for r in rows),
        "last_check_check_kinds": dict(Counter(
            k for r in rows for k in (r.get("last_check_checks_kinds") or [])
            if k)),
        "last_check_after_check_called_n": sum(
            int(r.get("last_check_after_check_called_n") or 0) for r in rows)
        if any("last_check_after_check_called_n" in r for r in rows) else None,
    }


def _simple_bucket(row: dict) -> str:
    """Evidence-based simple/hard proxies for stopping analysis (C rows)."""
    probe = row.get("probe_score")
    tf = row.get("trufor_score")
    strong = int(row.get("trufor_strong_count") or 0)
    hr_lr = int(row.get("trufor_high_resp_low_rel_count") or 0)
    max_mean = row.get("trufor_max_mean_response")
    max_rel = row.get("trufor_max_reliability")
    if probe is not None and tf is not None:
        if strong > 0:
            return "A_strong_trufor_candidate"
        if tf < 0.3 and (max_mean is None or max_mean < 0.75) and hr_lr == 0:
            if probe < 0.2:
                return "B_clear_real_low_trufor_no_high_candidate"
            if probe >= 0.8:
                return "C_clear_fake_high_probe_low_trufor_no_high_candidate"
            return "D_intermediate_probe_low_trufor_no_high_candidate"
        if hr_lr > 0:
            return "E_high_response_low_reliability_candidate"
        return "F_other_ambiguous_evidence"
    return "G_missing_scores"


def dual_metrics(rows: List[dict], arm: str) -> dict:
    jm = base.judgment_metrics(rows)
    ba = balanced_accuracy(rows)
    am = base.autonomy_metrics(rows, arm)
    cm = base.cost_metrics(rows, arm)
    bm = common_behavior_metrics(rows)
    n = len(rows)
    # request-specific headline fields
    out = {
        "arm": arm,
        "n": n,
        "overall_accuracy": jm["overall_accuracy_denominator_n"],
        "balanced_accuracy": ba["overall_balanced_accuracy"],
        "real_fp": jm["real_fp"],
        "overall_abstain": jm["overall_abstain"],
        "overall_correct": jm["overall_correct"],
        "local_tampered_detected": jm["local_tampered_detected_edited"],
        "edited_n": jm["edited_n"],
        "local_fp_unedited": jm["local_fp_unedited"],
        "unedited_n": jm["unedited_n"],
        "local_edited_abstain": jm["local_edited_abstain"],
        "local_unedited_abstain": jm["local_unedited_abstain"],
        "local_correct": jm["local_correct"],
        "both_correct": jm["both_correct"],
        "iou_bbox_mean_edited": jm["iou_bbox_mean_edited"],
        "iou_pixel_mean_edited": jm["iou_pixel_mean_edited"],
        "local_balanced_accuracy": ba["local_balanced_accuracy"],
        "judgment": {**jm, **ba, "verdict_validation_failed_flag": sum(
            bool(r.get("verdict_validation_failed_flag")) for r in rows)},
        "behavior": bm,
        "autonomy": am,
        "cost": cm,
        "expert_calls_mean": cm["expert_calls_mean"],
        "model_turns_mean": cm["model_turns_mean"],
        "format_retries_total": cm["format_retries_total"],
        "truncated_calls_total": cm["truncated_calls_total"],
        "protocol_violations_total": cm["protocol_violations_total"],
        "budget_exhausted_samples": cm["budget_exhausted_samples"],
        "verdict_validation_failed_samples": [
            r["sample_id"] for r in rows
            if r.get("verdict_validation_failed_flag")],
        "verdict_validation_failed_n": sum(
            bool(r.get("verdict_validation_failed_flag")) for r in rows),
        "synthesis_completed_n": cm["synthesis_completed"],
        "synthesis_status_distribution": dict(Counter(
            r.get("synthesis_status") for r in rows)),
        "frozen_fields_preserved_n": cm["frozen_fields_preserved"],
        "evidence_chain_preserved_n": cm["evidence_chain_preserved"],
        "investigation_elapsed_s_mean": cm.get("investigation_elapsed_s_mean"),
        "investigation_elapsed_s_p95": cm.get("investigation_elapsed_s_p95"),
        "end_to_end_elapsed_s_mean": cm.get("end_to_end_elapsed_s_mean"),
        "end_to_end_elapsed_s_p95": cm.get("end_to_end_elapsed_s_p95"),
        "synthesis_elapsed_s_mean": cm.get("synthesis_elapsed_s_mean"),
        "input_tokens_total": cm["input_tokens_total"],
        "generated_tokens_total": cm["generated_tokens_total"],
        "peak_vram_gb_max": cm["peak_vram_gb_max"],
        "state_consistency_consistent_n": cm["state_consistency_consistent"],
        "snapshot_nodes_total": cm["snapshot_nodes_total"],
    }
    # extra stop/autonomy info
    out["proactive_retests_total"] = am["investigation_stage_autonomous_retests_total"]
    out["proactive_retest_samples"] = am["investigation_stage_autonomous_retests_samples"]
    out["post_last_check_retests_total"] = am["post_last_check_retests_total"]
    out["post_last_check_retest_samples"] = am["post_last_check_retests_samples"]
    out["first_verdict_local_measured"] = am["first_verdict_local_measured"]
    out["first_verdict_both_measured"] = am["first_verdict_both_measured"]
    out["first_verdict_ge2_experts"] = am["first_verdict_ge2_experts"]
    out["finish_investigation_total"] = am["finish_investigation_total"]
    out["last_check_returns_to_investigation_total"] = am[
        "last_check_returns_to_investigation_total"]
    out["last_check_rewrite_only_total"] = am["last_check_rewrite_only_total"]
    out["pure_verdict_rewrites_total"] = am["pure_verdict_rewrites_total"]
    out["last_check_checks_samples"] = am["last_check_checks_samples"]
    out["last_check_checks_total"] = am["last_check_checks_total"]
    out["pim_pre_verdict_calls_total"] = am["pim_pre_verdict_calls_total"]
    out["pim_post_last_check_calls_total"] = am["pim_post_last_check_calls_total"]
    # pair of targets coverage etc
    out["initial_finish_distribution"] = am.get(
        "initial_finish_measured_tool_count_distribution")
    out["finish_measured_tool_count_distribution"] = am.get(
        "finish_measured_tool_count_distribution")
    out["first_formal_measured_tools_distribution"] = dict(Counter(
        int(r.get("first_formal_measured_tools_count") or 0) for r in rows))
    out["first_formal_all_three_n"] = sum(
        1 for r in rows if r.get("first_formal_all_three"))
    out["first_formal_all_three_rate"] = round(
        sum(1 for r in rows if r.get("first_formal_all_three")) / n, 4) if n else None
    out["simple_buckets"] = _bucket_metrics(rows)
    for k in ("first_tool_distribution", "order_counts", "expert_count_distribution",
              "single_expert_n", "double_expert_n", "triple_expert_n",
              "single_expert_rate", "double_expert_rate", "triple_expert_rate",
              "pim_called_n", "pim_call_rate", "last_check_trigger_samples_n",
              "last_check_trigger_events_total", "last_check_check_kinds"):
        out[k] = bm.get(k)
    return out


def _bucket_metrics(rows: List[dict]) -> dict:
    buckets = {}
    for b in sorted({_simple_bucket(r) for r in rows}):
        rs = [r for r in rows if _simple_bucket(r) == b]
        ec = Counter(expert_count(r) for r in rs)
        buckets[b] = {
            "n": len(rs),
            "expert_calls_distribution": {str(k): v for k, v in sorted(ec.items())},
            "single_n": ec.get(1, 0),
            "double_n": ec.get(2, 0),
            "triple_n": ec.get(3, 0),
            "pim_called_n": sum(1 for r in rs if r.get("pim_called")),
            "overall_correct_n": sum(1 for r in rs if r.get("overall_correct")),
            "local_correct_n": sum(1 for r in rs if r.get("local_correct")),
            "initial_finish_tool_count_dist": dict(Counter(
                r.get("initial_finish_measured_tools_count") for r in rs)),
            "first_formal_all_three_n": sum(
                1 for r in rs if r.get("first_formal_all_three")),
            "sample_ids": [r["sample_id"] for r in rs],
        }
    return buckets


def main_metrics(rows: List[dict], arm: str) -> dict:
    jm = base.judgment_metrics(rows)
    ba = balanced_accuracy(rows)
    bm = common_behavior_metrics(rows)
    n = len(rows)
    def cost_simple():
        el_keys = ("elapsed_s", "investigation_elapsed_s", "synthesis_elapsed_s",
                   "end_to_end_elapsed_s")
        out = {
            "expert_calls_total": sum(int(r.get("expert_calls") or 0) for r in rows),
            "expert_calls_mean": round(sum(int(r.get("expert_calls") or 0) for r in rows) / n, 3) if n else None,
            "expert_calls_distribution": dict(Counter(int(r.get("expert_calls") or 0) for r in rows)),
            "model_turns_total": sum(int(r.get("model_turns") or 0) for r in rows),
            "model_turns_mean": round(sum(int(r.get("model_turns") or 0) for r in rows) / n, 3) if n else None,
            "format_retries_total": sum(int(r.get("format_retries") or 0) for r in rows),
            "format_retries_samples": [
                r["sample_id"] for r in rows if int(r.get("format_retries") or 0)],
            "truncated_calls_total": sum(int(r.get("truncated_calls") or 0) for r in rows),
            "protocol_violations_total": sum(int(r.get("protocol_violations") or 0) for r in rows),
            "budget_exhausted_samples": [
                r["sample_id"] for r in rows if r.get("halting_reason") == "budget_exhausted"],
            "verdict_validation_failed_n": sum(
                bool(r.get("verdict_validation_failed_flag")) for r in rows),
            "verdict_validation_failed_samples": [
                r["sample_id"] for r in rows if r.get("verdict_validation_failed_flag")],
            "synthesis_completed_n": sum(
                1 for r in rows if r.get("synthesis_status") == "completed"),
            "synthesis_status_distribution": dict(Counter(
                r.get("synthesis_status") for r in rows)),
            "frozen_fields_preserved_n": sum(
                bool(r.get("frozen_fields_preserved")) for r in rows),
            "evidence_chain_preserved_n": sum(
                bool(r.get("evidence_chain_preserved")) for r in rows),
            "input_tokens_total": sum(int(r.get("input_tokens") or 0) for r in rows),
            "generated_tokens_total": sum(int(r.get("generated_tokens") or 0) for r in rows),
            "peak_vram_gb_max": max(
                (float(r.get("peak_vram_gb") or 0) for r in rows), default=0.0),
        }
        for k in el_keys:
            out[f"{k}_sum"] = round(sum(float(r.get(k) or 0) for r in rows), 2)
            out[f"{k}_mean"] = mean(r.get(k) for r in rows)
            out[f"{k}_median"] = median(r.get(k) for r in rows)
            out[f"{k}_p95"] = p95(r.get(k) for r in rows)
        return out
    cm = cost_simple()
    out = {
        "arm": arm,
        "n": n,
        "overall_accuracy": jm["overall_accuracy_denominator_n"],
        "balanced_accuracy": ba["overall_balanced_accuracy"],
        "real_fp": jm["real_fp"],
        "overall_abstain": jm["overall_abstain"],
        "overall_correct": jm["overall_correct"],
        "local_tampered_detected": jm["local_tampered_detected_edited"],
        "edited_n": jm["edited_n"],
        "local_fp_unedited": jm["local_fp_unedited"],
        "unedited_n": jm["unedited_n"],
        "local_edited_abstain": jm["local_edited_abstain"],
        "local_unedited_abstain": jm["local_unedited_abstain"],
        "local_correct": jm["local_correct"],
        "both_correct": jm["both_correct"],
        "iou_bbox_mean_edited": jm["iou_bbox_mean_edited"],
        "iou_pixel_mean_edited": jm["iou_pixel_mean_edited"],
        "local_balanced_accuracy": ba["local_balanced_accuracy"],
        "judgment": {**jm, **ba},
        "behavior": bm,
        "cost": cm,
        "expert_calls_mean": cm["expert_calls_mean"],
        "model_turns_mean": cm["model_turns_mean"],
        "format_retries_total": cm["format_retries_total"],
        "truncated_calls_total": cm["truncated_calls_total"],
        "protocol_violations_total": cm["protocol_violations_total"],
        "budget_exhausted_samples": cm["budget_exhausted_samples"],
        "verdict_validation_failed_samples": cm["verdict_validation_failed_samples"],
        "verdict_validation_failed_n": cm["verdict_validation_failed_n"],
        "synthesis_completed_n": cm["synthesis_completed_n"],
        "synthesis_status_distribution": cm["synthesis_status_distribution"],
        "frozen_fields_preserved_n": cm["frozen_fields_preserved_n"],
        "evidence_chain_preserved_n": cm["evidence_chain_preserved_n"],
        "investigation_elapsed_s_mean": cm.get("investigation_elapsed_s_mean"),
        "investigation_elapsed_s_p95": cm.get("investigation_elapsed_s_p95"),
        "end_to_end_elapsed_s_mean": cm.get("end_to_end_elapsed_s_mean"),
        "end_to_end_elapsed_s_p95": cm.get("end_to_end_elapsed_s_p95"),
        "synthesis_elapsed_s_mean": cm.get("synthesis_elapsed_s_mean"),
        "input_tokens_total": cm["input_tokens_total"],
        "generated_tokens_total": cm["generated_tokens_total"],
        "peak_vram_gb_max": cm["peak_vram_gb_max"],
    }
    for k in ("first_tool_distribution", "order_counts", "expert_count_distribution",
              "single_expert_n", "double_expert_n", "triple_expert_n",
              "single_expert_rate", "double_expert_rate", "triple_expert_rate",
              "pim_called_n", "pim_call_rate", "last_check_trigger_samples_n",
              "last_check_trigger_events_total", "last_check_check_kinds"):
        out[k] = bm.get(k)
    return out


# ---------------------------------------------------------------------------
# Paired comparisons & questions
# ---------------------------------------------------------------------------

def _mcnemar_exact(b: int, c: int):
    if b + c == 0:
        return {"b_main_only": b, "c_dual_only": c, "p": 1.0}
    try:
        from scipy.stats import binomtest
        p = binomtest(c, b + c, 0.5).pvalue
    except Exception:
        import math
        n = b + c
        p = min(1.0, 2 * sum(math.comb(n, k) for k in range(0, min(b, c) + 1)) / (2 ** n))
    return {"b_main_only": b, "c_dual_only": c, "p": round(float(p), 5)}


def paired_comparison(main_rows: Dict[str, dict], dual_rows: Dict[str, dict], ids: List[str]) -> dict:
    common = [i for i in ids if i in main_rows and i in dual_rows]
    diffs = {}
    for key, fn in [
        ("overall_correct", lambda r: bool(r.get("overall_correct"))),
        ("local_correct", lambda r: bool(r.get("local_correct"))),
        ("both_correct", lambda r: bool(r.get("both_correct"))),
    ]:
        b = sum(1 for i in common if fn(main_rows[i]) and not fn(dual_rows[i]))
        c = sum(1 for i in common if not fn(main_rows[i]) and fn(dual_rows[i]))
        diffs[key] = _mcnemar_exact(b, c)
        diffs[key].update({
            "main_correct_n": sum(1 for i in common if fn(main_rows[i])),
            "dual_correct_n": sum(1 for i in common if fn(dual_rows[i])),
        })
    # verdict/local change lists
    def changed(i):
        m, d = main_rows[i], dual_rows[i]
        return {
            "sample_id": i,
            "dataset": d.get("dataset"),
            "label": d.get("label"),
            "local_truth": d.get("local_truth"),
            "main": f"{m.get('verdict')}/{m.get('local_manipulation')}",
            "dual": f"{d.get('verdict')}/{d.get('local_manipulation')}",
            "overall_changed": m.get("verdict") != d.get("verdict"),
            "local_changed": m.get("local_manipulation") != d.get("local_manipulation"),
            "main_overall_correct": bool(m.get("overall_correct")),
            "dual_overall_correct": bool(d.get("overall_correct")),
            "main_local_correct": bool(m.get("local_correct")),
            "dual_local_correct": bool(d.get("local_correct")),
            "iou_bbox_delta": round(
                (d.get("iou_bbox") or 0) - (m.get("iou_bbox") or 0), 4)
            if d.get("edited") else None,
            "iou_pixel_delta": round(
                (d.get("iou_pixel") or 0) - (m.get("iou_pixel") or 0), 4)
            if d.get("edited") else None,
        }
    ch = [changed(i) for i in common]
    improved = [i for i in common if (
        (not main_rows[i].get("overall_correct") and dual_rows[i].get("overall_correct"))
        or (not main_rows[i].get("local_correct") and dual_rows[i].get("local_correct")))]
    regressed = [i for i in common if (
        (main_rows[i].get("overall_correct") and not dual_rows[i].get("overall_correct"))
        or (main_rows[i].get("local_correct") and not dual_rows[i].get("local_correct")))]
    iou_m = [main_rows[i].get("iou_pixel") or 0 for i in common if dual_rows[i].get("edited")]
    iou_d = [dual_rows[i].get("iou_pixel") or 0 for i in common if dual_rows[i].get("edited")]
    return {
        "n_common": len(common),
        "tests": diffs,
        "overall_changed_n": sum(1 for x in ch if x["overall_changed"]),
        "local_changed_n": sum(1 for x in ch if x["local_changed"]),
        "overall_changed_samples": [x for x in ch if x["overall_changed"]],
        "local_changed_samples": [x for x in ch if x["local_changed"]],
        "improved_samples": improved,
        "regressed_samples": regressed,
        "iou_pixel_mean_main_edited": mean(iou_m),
        "iou_pixel_mean_dual_edited": mean(iou_d),
        "iou_pixel_mean_delta": round((mean(iou_d) or 0) - (mean(iou_m) or 0), 4)
        if iou_m else None,
    }


def pim_difficulty_analysis(dual_rows: List[dict], main_rows: List[dict]) -> dict:
    def by_stratum(rows, name):
        out = {}
        for key, fn in [
            ("edited", lambda r: bool(r.get("edited"))),
            ("unedited", lambda r: not r.get("edited")),
            ("strong_trufor", lambda r: int(r.get("trufor_strong_count") or 0) > 0),
            ("no_strong_trufor", lambda r: int(r.get("trufor_strong_count") or 0) == 0),
            ("hr_lr_candidate", lambda r: int(r.get("trufor_high_resp_low_rel_count") or 0) > 0),
            ("probe_lt_0.2", lambda r: (r.get("probe_score") is not None and r["probe_score"] < 0.2)),
            ("probe_ge_0.8", lambda r: (r.get("probe_score") is not None and r["probe_score"] >= 0.8)),
            ("probe_mid", lambda r: (r.get("probe_score") is not None and 0.2 <= r["probe_score"] < 0.8)),
            ("trufor_lt_0.3", lambda r: (r.get("trufor_score") is not None and r["trufor_score"] < 0.3)),
            ("trufor_ge_0.5", lambda r: (r.get("trufor_score") is not None and r["trufor_score"] >= 0.5)),
        ]:
            rs = [r for r in rows if fn(r)]
            if rs:
                out[key] = {
                    "n": len(rs),
                    "pim_called_n": sum(1 for r in rs if r.get("pim_called")),
                    "pim_rate": round(sum(1 for r in rs if r.get("pim_called")) / len(rs), 4),
                    "triple_n": sum(1 for r in rs if expert_count(r) >= 3),
                    "triple_rate": round(sum(1 for r in rs if expert_count(r) >= 3) / len(rs), 4),
                    "single_n": sum(1 for r in rs if expert_count(r) == 1),
                    "double_n": sum(1 for r in rs if expert_count(r) == 2),
                }
        return out
    return {
        "dual_full60_by_stratum": by_stratum(dual_rows, "dual"),
        "dual_old16_by_stratum": by_stratum([r for r in dual_rows if r.get("source_group") == "old16_14147"], "old16"),
        "dual_rest44_by_stratum": by_stratum([r for r in dual_rows if r.get("source_group") == "rest44_14149"], "rest44"),
        "main_full60_by_stratum": by_stratum(main_rows, "main"),
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def load_all():
    samples60_doc = load_json(S60)
    samples60 = samples60_doc["samples"]
    smap = {x["sample_id"]: x for x in samples60}
    old16_ids = {x["sample_id"] for x in load_json(S16)["samples"]}
    old16_recs = load_json(EXP16 / "records.json")
    old_map = {r["sample_id"]: r for r in old16_recs}
    new_recs = []
    for b in (1, 2):
        p = EXP / "runs" / f"batch{b}" / "records.json"
        if p.exists():
            new_recs.extend(load_json(p))
    if not new_recs and (EXP / "records_44.json").exists():
        new_recs = load_json(EXP / "records_44.json")
    new_map = {r["sample_id"]: r for r in new_recs}
    new_batch_map = {}
    for b in (1, 2):
        bp = EXP / "runs" / f"batch{b}" / "records.json"
        if bp.exists():
            for r in load_json(bp):
                new_batch_map[r["sample_id"]] = f"batch{b}"
    missing_old = sorted(old16_ids - set(old_map))
    missing_new = sorted(set(smap) - old16_ids - set(new_map))
    extra_new = sorted(set(new_map) - (set(smap) - old16_ids))
    expected_old = [x["sample_id"] for x in samples60 if x["sample_id"] in old16_ids]
    expected_new = [x["sample_id"] for x in samples60 if x["sample_id"] not in old16_ids]
    # combined 60 records in manifest order; keep source metadata through traces
    combined = []
    for i in expected_old:
        if i in old_map:
            combined.append(old_map[i])
    for i in expected_new:
        if i in new_map:
            combined.append(new_map[i])
    # baseline §14.141 full60
    base_recs = (load_json(BASE60 / "batch1" / "records.json")
                 + load_json(BASE60 / "batch2" / "records.json"))
    base_map = {r["sample_id"]: r for r in base_recs}
    return {
        "samples60": samples60, "smap": smap,
        "old16_ids": old16_ids, "expected_old": expected_old,
        "expected_new": expected_new,
        "old_map": old_map, "new_map": new_map, "new_batch_map": new_batch_map,
        "combined": combined, "base_map": base_map,
        "coverage": {
            "n_samples60": len(samples60),
            "n_old16": len(old16_ids),
            "n_new_records": len(new_map),
            "n_expected_new": len(expected_new),
            "missing_old": missing_old,
            "missing_new": missing_new,
            "extra_new": extra_new,
            "n_combined": len(combined),
            "n_base": len(base_map),
            "missing_base": sorted(set(smap) - set(base_map)),
        },
    }


def build_rows(data):
    smap = data["smap"]
    old16_ids = data["old16_ids"]
    dual_rows = []
    for r in data["combined"]:
        sid = r["sample_id"]
        group = "old16_14147" if sid in old16_ids else "rest44_14149"
        dual_rows.append(enrich_dual_row(r, smap[sid], group))
    main_rows = []
    for sid in [x["sample_id"] for x in data["samples60"]]:
        if sid in data["base_map"]:
            main_rows.append(enrich_main_row(data["base_map"][sid], smap[sid], "main_14141"))
    return dual_rows, main_rows


def verify_provenance(data):
    out = {
        "prompt_hashes_expected_14147": EXPECTED_PROMPT_SHA,
        "batches": {},
        "request_sha16": USER_REQUEST_AFTER_SHA,
        "warnings": [],
    }
    for b in (1, 2):
        rdir = EXP / "runs" / f"batch{b}"
        pc_path = rdir / "prompt_comparison.json"
        rm_path = rdir / "run_meta.json"
        item = {"dir": str(rdir.relative_to(ROOT))}
        if pc_path.exists():
            pc = load_json(pc_path)
            got = {k: (v.get("sha16"), v.get("chars"), v.get("tokens"))
                   for k, v in (pc.get("items") or {}).items()}
            item["prompt_comparison"] = got
            mism = []
            for k, exp in EXPECTED_PROMPT_SHA.items():
                if k not in got or got[k][0] != exp:
                    mism.append({"key": k, "expected": exp, "got": got.get(k)})
            item["prompt_mismatches"] = mism
            if mism:
                out["warnings"].append(f"batch{b} prompt mismatch: {mism}")
        if rm_path.exists():
            rm = load_json(rm_path)
            item["run_meta"] = {
                k: rm.get(k) for k in (
                    "started_at", "finished_at", "n", "failed", "arm",
                    "model", "model_revision", "cache_dir", "separated_phases",
                    "last_check", "candidate_exclusion", "turn_budget",
                    "max_new_tokens", "decoding", "inference_mode", "dtype",
                    "environment") if k in rm}
        out["batches"][f"batch{b}"] = item
    root_meta_path = EXP / "run_meta.json"
    if root_meta_path.exists():
        rm = load_json(root_meta_path)
        out["wrapper_run_meta"] = {
            k: rm.get(k) for k in ("schema", "started_at", "finished_at", "status",
                                   "n_records_44", "failures_total",
                                   "environment_start", "environment_end")
            if k in rm}
    out["trace_request_verification"] = {
        "checked_n": 0, "matched_n": 0, "mismatch_samples": []}
    return out


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    COMBINED.mkdir(parents=True, exist_ok=True)
    data = load_all()
    cov = data["coverage"]
    if cov["missing_old"] or cov["missing_new"] or cov["extra_new"]:
        print("COVERAGE ERROR", json.dumps(cov, ensure_ascii=False, indent=2))
        return 2
    dual_rows, main_rows = build_rows(data)
    dual_map = {r["sample_id"]: r for r in dual_rows}
    main_map = {r["sample_id"]: r for r in main_rows}
    ids_old = data["expected_old"]
    ids_rest = data["expected_new"]
    ids_all = ids_old + ids_rest
    # provenance verification including trace request hashes
    prov = verify_provenance(data)
    mismatch_req = [r["sample_id"] for r in dual_rows
                    if r.get("trace_prompt_request_matches_14147") is not True]
    prov["trace_request_verification"] = {
        "checked_n": len(dual_rows),
        "matched_n": sum(1 for r in dual_rows if r.get("trace_prompt_request_matches_14147") is True),
        "mismatch_samples": mismatch_req,
    }
    if mismatch_req:
        prov["warnings"].append(f"user request mismatch samples: {mismatch_req[:5]}")
    # write combined records/manifests
    (COMBINED / "records_60.json").write_text(
        json.dumps(data["combined"], ensure_ascii=False, indent=2), encoding="utf-8")
    (COMBINED / "records_60.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in data["combined"]) + "\n",
        encoding="utf-8")
    (COMBINED / "samples_60.json").write_text(
        json.dumps(load_json(S60), ensure_ascii=False, indent=2), encoding="utf-8")
    trace_index = [{
        "sample_id": r["sample_id"],
        "new_group": ("old16_14147" if r["sample_id"] in data["old16_ids"]
                      else "rest44_14149"),
        "batch": ("old16_14147" if r["sample_id"] in data["old16_ids"]
                  else data.get("new_batch_map", {}).get(r["sample_id"])),
        "trace_path": r.get("trace_path"),
        "exists": bool((ROOT / r.get("trace_path", "")).exists()),
    } for r in data["combined"]]
    (COMBINED / "trace_index.json").write_text(
        json.dumps(trace_index, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "run_provenance.json").write_text(
        json.dumps(prov, ensure_ascii=False, indent=2), encoding="utf-8")

    summary = {
        "schema": "deep_dual_14149_full60_summary/1",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "coverage": cov,
        "provenance": prov,
        "arms": {
            "dual_old16_14147": dual_metrics([dual_map[i] for i in ids_old], "dual_old16_14147"),
            "dual_rest44_14149": dual_metrics([dual_map[i] for i in ids_rest], "dual_rest44_14149"),
            "dual_full60_14149": dual_metrics([dual_map[i] for i in ids_all], "dual_full60_14149"),
            "main_old16_14141": main_metrics([main_map[i] for i in ids_old], "main_old16_14141"),
            "main_rest44_14141": main_metrics([main_map[i] for i in ids_rest], "main_rest44_14141"),
            "main_full60_14141": main_metrics([main_map[i] for i in ids_all], "main_full60_14141"),
        },
        "paired_main_vs_dual_full60": paired_comparison(main_map, dual_map, ids_all),
        "paired_main_vs_dual_old16": paired_comparison(main_map, dual_map, ids_old),
        "paired_main_vs_dual_rest44": paired_comparison(main_map, dual_map, ids_rest),
        "pim_difficulty": pim_difficulty_analysis(dual_rows, main_rows),
        "dual_simple_bucket_full60": _bucket_metrics(dual_rows),
        "dual_simple_bucket_old16": _bucket_metrics([dual_map[i] for i in ids_old]),
        "dual_simple_bucket_rest44": _bucket_metrics([dual_map[i] for i in ids_rest]),
    }
    # per-image rows and CSV
    per_image = []
    for sid in ids_all:
        d = dual_map[sid]
        m = main_map[sid]
        sample = data["smap"][sid]
        per_image.append({
            "sample_id": sid,
            "dataset": sample.get("dataset"),
            "group": sample.get("group"),
            "class": sample.get("class"),
            "label": sample.get("label"),
            "local_truth": "Tampered" if sample.get("mask_path") else "Not tampered",
            "edited": bool(sample.get("mask_path")),
            "new_group": "old16_14147" if sid in data["old16_ids"] else "rest44_14149",
            "batch": ("old16_14147" if sid in data["old16_ids"]
                      else data.get("new_batch_map", {}).get(sid)),
            "main_verdict": m.get("verdict"),
            "main_local": m.get("local_manipulation"),
            "dual_verdict": d.get("verdict"),
            "dual_local": d.get("local_manipulation"),
            "main_overall_correct": bool(m.get("overall_correct")),
            "dual_overall_correct": bool(d.get("overall_correct")),
            "main_local_correct": bool(m.get("local_correct")),
            "dual_local_correct": bool(d.get("local_correct")),
            "main_both_correct": bool(m.get("both_correct")),
            "dual_both_correct": bool(d.get("both_correct")),
            "overall_changed": m.get("verdict") != d.get("verdict"),
            "local_changed": m.get("local_manipulation") != d.get("local_manipulation"),
            "main_iou_bbox": m.get("iou_bbox"),
            "main_iou_pixel": m.get("iou_pixel"),
            "dual_iou_bbox": d.get("iou_bbox"),
            "dual_iou_pixel": d.get("iou_pixel"),
            "iou_bbox_delta": round((d.get("iou_bbox") or 0) - (m.get("iou_bbox") or 0), 4)
            if sample.get("mask_path") else None,
            "iou_pixel_delta": round((d.get("iou_pixel") or 0) - (m.get("iou_pixel") or 0), 4)
            if sample.get("mask_path") else None,
            "probe_score": d.get("probe_score"),
            "trufor_score": d.get("trufor_score"),
            "main_first_tool": m.get("first_tool"),
            "main_order": " > ".join(m.get("executed_order") or []),
            "main_expert_calls": m.get("expert_calls"),
            "main_model_turns": m.get("model_turns"),
            "main_pim_called": m.get("pim_called"),
            "main_last_check_checks": m.get("last_check_checks_count"),
            "main_format_retries": m.get("format_retries"),
            "main_truncated_calls": m.get("truncated_calls"),
            "main_synthesis_status": m.get("synthesis_status"),
            "main_end_to_end_elapsed_s": m.get("end_to_end_elapsed_s"),
            "dual_first_tool": d.get("first_tool"),
            "dual_order": " > ".join(d.get("executed_order") or []),
            "dual_expert_calls": d.get("expert_calls"),
            "dual_model_turns": d.get("model_turns"),
            "dual_pim_called": d.get("pim_called"),
            "dual_last_check_checks": d.get("last_check_checks_count"),
            "dual_last_check_returns": d.get("last_check_returns_to_investigation"),
            "dual_last_check_rewrite_only": d.get("last_check_rewrite_only"),
            "dual_proactive_retests": d.get("investigation_stage_autonomous_retests"),
            "dual_post_last_check_retests": d.get("post_last_check_retests"),
            "dual_finish_count": d.get("finish_count"),
            "dual_initial_finish_tools": d.get("initial_finish_measured_tools"),
            "dual_initial_finish_tool_count": d.get("initial_finish_measured_tools_count"),
            "dual_first_formal_measured_tools": d.get("first_formal_measured_tools"),
            "dual_first_formal_all_three": d.get("first_formal_all_three"),
            "dual_first_verdict_overall": d.get("first_verdict_overall"),
            "dual_first_verdict_local": d.get("first_verdict_local"),
            "dual_first_verdict_turn": d.get("first_verdict_turn"),
            "dual_trufor_strong_count": d.get("trufor_strong_count"),
            "dual_trufor_high_resp_low_rel_count": d.get("trufor_high_resp_low_rel_count"),
            "dual_trufor_max_mean_response": d.get("trufor_max_mean_response"),
            "dual_trufor_max_reliability": d.get("trufor_max_reliability"),
            "dual_simple_bucket": _simple_bucket(d),
            "dual_suspicious_regions": d.get("suspicious_regions"),
            "dual_synthesis_status": d.get("synthesis_status"),
            "dual_frozen_fields_preserved": d.get("frozen_fields_preserved"),
            "dual_evidence_chain_preserved": d.get("evidence_chain_preserved"),
            "dual_verdict_validation_failed": d.get("verdict_validation_failed_flag"),
            "dual_format_retries": d.get("format_retries"),
            "dual_truncated_calls": d.get("truncated_calls"),
            "dual_input_tokens": d.get("input_tokens"),
            "dual_generated_tokens": d.get("generated_tokens"),
            "dual_investigation_elapsed_s": d.get("investigation_elapsed_s"),
            "dual_synthesis_elapsed_s": d.get("synthesis_elapsed_s"),
            "dual_end_to_end_elapsed_s": d.get("end_to_end_elapsed_s"),
            "dual_peak_vram_gb": d.get("peak_vram_gb"),
            "dual_trace_path": d.get("trace_path"),
            "main_trace_path": m.get("trace_path"),
        })
    (OUT / "per_image_60_comparison.json").write_text(
        json.dumps(per_image, ensure_ascii=False, indent=2), encoding="utf-8")
    with open(OUT / "per_image_60_comparison.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(per_image[0].keys()))
        w.writeheader()
        for r in per_image:
            w.writerow({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v)
                        for k, v in r.items()})
    summary["per_image_count"] = len(per_image)
    # Full rows for JSON (drop bulky candidate list? keep summary fields; candidate details are in trace)
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "rows_dual.json").write_text(
        json.dumps([{k: v for k, v in r.items() if k not in ("trufor_candidates", "pim_trace_info")}
                    for r in dual_rows], ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "rows_main.json").write_text(
        json.dumps([{k: v for k, v in r.items() if k not in ("trufor_candidates", "pim_trace_info")}
                    for r in main_rows], ensure_ascii=False, indent=2), encoding="utf-8")
    # report/cases renderer imported lazily from companion module
    try:
        import analyze_deep_dual_14149_report as rep
        rep.render_all(data, dual_rows, main_rows, summary, per_image, prov)
    except ImportError:
        pass
    print("analysis summary written to", OUT / "summary.json")
    print(json.dumps({
        "coverage": cov,
        "dual_full60": {k: summary["arms"]["dual_full60_14149"][k] for k in
                        ["overall_accuracy", "balanced_accuracy", "real_fp", "overall_abstain",
                         "local_tampered_detected", "local_fp_unedited", "local_correct",
                         "both_correct", "iou_bbox_mean_edited", "iou_pixel_mean_edited",
                         "pim_call_rate", "triple_expert_rate"]},
        "main_full60": {k: summary["arms"]["main_full60_14141"][k] for k in
                        ["overall_accuracy", "balanced_accuracy", "real_fp", "overall_abstain",
                         "local_tampered_detected", "local_fp_unedited", "local_correct",
                         "both_correct", "iou_bbox_mean_edited", "iou_pixel_mean_edited",
                         "pim_call_rate", "triple_expert_rate"]},
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
