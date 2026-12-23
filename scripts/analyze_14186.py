#!/usr/bin/env python3
"""§14.186 full60 offline analysis (CPU only).

Reads only A0/A1 records/traces/manifests (never modifies traces/records) and
produces full60/16/remaining44 metrics, dataset/category breakdown, candidate-
level adoption audit with GT mask attribution, localization/adoption, dual-local
fusion, active investigation, context integrity, cost decomposition and label
change tables.  Candidate-level adoption here is strict: a candidate is counted
as adopted only when final local=Tampered and the candidate is directly cited in
final suspicious_regions (candidate_id match or bbox IoU>=0.5), avoiding the old
audit's shared-evidence-ID overcount.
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

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import analyze_original_image_context_14185 as base  # noqa: E402
from eval200_14142_common import bbox_iou, mask_data, regions_iou  # noqa: E402
from mllm.initial_context import DEEP_INITIAL_TASK  # noqa: E402

EXP_DEFAULT = ROOT / "sft_data/original_image_context_14185_20261223"
PHASES = ("16", "remaining44", "60")
ARMS = ("A0", "A1")

_DATASETS = ("GenImage", "MNW", "AutoSplice", "Columbia", "EditBench")
_CATEGORIES = (
    "real_unedited",
    "whole_image_generated",
    "real_base_local_edit",
    "generated_base_local_edit",
)
_MASK_CACHE: Dict[str, Any] = {}
_TRACE_CACHE: Dict[str, dict] = {}


def _now():
    from datetime import datetime
    return datetime.now().isoformat(timespec="seconds")


def _write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def _write_csv(path: Path, rows: List[dict], keys: Optional[List[str]] = None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    if keys is None:
        seen = []
        for r in rows:
            for k in r:
                if k not in seen:
                    seen.append(k)
        keys = seen
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: _csv_val(r.get(k)) for k in keys})


def _csv_val(v):
    if isinstance(v, (dict, list)):
        return json.dumps(v, ensure_ascii=False)
    return v


def _mean(xs):
    vals = [float(x) for x in xs if isinstance(x, (int, float)) and not math.isnan(float(x))]
    return round(sum(vals) / len(vals), 4) if vals else None


def _median(xs):
    vals = [float(x) for x in xs if isinstance(x, (int, float)) and not math.isnan(float(x))]
    return round(statistics.median(vals), 4) if vals else None


def _p90(xs):
    vals = sorted(float(x) for x in xs
                  if isinstance(x, (int, float)) and not math.isnan(float(x)))
    if not vals:
        return None
    idx = min(len(vals) - 1, max(0, int(math.ceil(0.9 * len(vals))) - 1))
    return round(vals[idx], 4)


def _rate(n, d):
    return round(n / d, 4) if d else None


def load_samples(exp: Path):
    s60 = json.loads((exp / "manifests/samples_60_original.json").read_text())["samples"]
    s16 = json.loads((exp / "manifests/samples_16_original.json").read_text())["samples"]
    s44 = json.loads((exp / "manifests/samples_remaining44_abs.json").read_text())["samples"]
    return s60, s16, s44


def sample_category(s: dict) -> str:
    truth_o = str(s.get("label") or "")
    truth_l = str(s.get("local_manipulation") or "")
    if truth_l == "Tampered":
        if str(s.get("whole_image_generation") or "") == "AI-generated":
            return "generated_base_local_edit"
        return "real_base_local_edit"
    if truth_o == "Fake":
        return "whole_image_generated"
    return "real_unedited"


def category_detail(s: dict) -> str:
    cat = sample_category(s)
    if cat == "whole_image_generated":
        return ("generated_whole_image" if s.get("class") == "generated"
                else "generated_base_unedited")
    return cat


def get_mask(s: dict, exp: Path):
    sid = s["sample_id"]
    if sid in _MASK_CACHE:
        return _MASK_CACHE[sid]
    if s.get("local_manipulation") != "Tampered":
        _MASK_CACHE[sid] = None
        return None
    # manifest paths may be relative to main repo or absolute; mask_data handles
    # Path(ROOT / abs) == abs in pathlib, and relative to ROOT.
    md = mask_data(s)
    _MASK_CACHE[sid] = md
    return md


def get_trace(rec: dict) -> dict:
    tp = rec.get("trace_path")
    if not tp:
        return {}
    key = str(tp)
    if key in _TRACE_CACHE:
        return _TRACE_CACHE[key]
    p = Path(key)
    if not p.is_absolute():
        p = ROOT / p
    try:
        t = json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        t = {}
    _TRACE_CACHE[key] = t
    return t


def record_phase_map(exp: Path, phase: str, arm: str):
    if phase == "16":
        return {r["sample_id"]: r for r in base._load_records(exp / f"{arm}_16")
                if r.get("sample_id")}
    if phase == "remaining44":
        return {r["sample_id"]: r for r in base._load_records(exp / f"{arm}_remaining44")
                if r.get("sample_id")}
    out = {}
    out.update({r["sample_id"]: r for r in base._load_records(exp / f"{arm}_16")
                if r.get("sample_id")})
    out.update({r["sample_id"]: r for r in base._load_records(exp / f"{arm}_remaining44")
                if r.get("sample_id")})
    return out


# ---------------------------------------------------------------------------
# Per-sample quality/localization/cost/context
# ---------------------------------------------------------------------------

def quality_metrics(rec: dict, sample: dict, exp: Path) -> dict:
    truth_o = str(sample.get("label") or "")
    truth_l = str(sample.get("local_manipulation") or "")
    po = str(rec.get("verdict") or "")
    pl = str(rec.get("local_manipulation") or "")
    overall_correct = po == truth_o
    overall_abstain = po == "Uncertain"
    overall_wrong = (not overall_correct) and (not overall_abstain)
    real_correct = truth_o == "Real" and po == "Real"
    real_fp = truth_o == "Real" and po == "Fake"
    real_abstain = truth_o == "Real" and po == "Uncertain"
    fake_detected = truth_o == "Fake" and po == "Fake"
    fake_missed = truth_o == "Fake" and po == "Real"
    fake_abstain = truth_o == "Fake" and po == "Uncertain"
    local_correct = pl == truth_l
    edited = truth_l == "Tampered"
    unedited = truth_l == "Not tampered"
    tp = edited and pl == "Tampered"
    fp = unedited and pl == "Tampered"
    fn = edited and pl != "Tampered"
    uncertain = pl == "Uncertain"
    uncertain_edited = edited and uncertain
    uncertain_unedited = unedited and uncertain
    mask = get_mask(sample, exp) if edited else None
    regs = rec.get("suspicious_regions") or []
    loc = regions_iou(regs, mask) if mask else {
        "iou_bbox": None, "iou_mask": None, "hit": False, "bbox": None}
    loc_hit = bool(loc.get("hit")) if mask else False
    label_correct_loc_correct = bool(tp and loc_hit)
    label_correct_loc_wrong = bool(tp and not loc_hit)
    return {
        "truth_overall": truth_o,
        "truth_local": truth_l,
        "pred_overall": po,
        "pred_local": pl,
        "overall_correct": overall_correct,
        "overall_wrong": overall_wrong,
        "overall_abstain": overall_abstain,
        "real_correct": real_correct,
        "real_fp": real_fp,
        "real_abstain": real_abstain,
        "fake_detected": fake_detected,
        "fake_missed": fake_missed,
        "fake_abstain": fake_abstain,
        "local_correct": local_correct,
        "local_tp": tp,
        "local_fp": fp,
        "local_fn": fn,
        "local_uncertain": uncertain,
        "local_uncertain_edited": uncertain_edited,
        "local_uncertain_unedited": uncertain_unedited,
        "both_correct": bool(overall_correct and local_correct),
        "iou_bbox": loc.get("iou_bbox") if mask else None,
        "iou_mask": loc.get("iou_mask") if mask else None,
        "loc_hit": loc_hit,
        "label_correct_loc_correct": label_correct_loc_correct,
        "label_correct_loc_wrong": label_correct_loc_wrong,
        "suspicious_regions_count": len(regs),
        "suspicious_regions": regs,
        "has_mask": bool(mask),
    }


def cost_fields(rec: dict) -> dict:
    calls = rec.get("model_calls") or []
    inp = vis = gen = cached = 0
    for c in calls:
        st = c.get("input_stats") or {}
        gs = c.get("generation_stats") or {}
        inp += int(st.get("input_tokens") or 0)
        vis += int(st.get("image_tokens") or 0)
        gen += int(gs.get("generated_tokens") or 0)
        usage = gs.get("usage") or {}
        cdet = (usage.get("prompt_tokens_details") or {}) if isinstance(usage, dict) else {}
        cached += int(cdet.get("cached_tokens") or 0)
    return {
        "model_call_attempts": len(calls),
        "input_tokens": inp,
        "visual_tokens": vis,
        "generated_tokens": gen,
        "cached_prompt_tokens_local": cached,
        "record_input_tokens": rec.get("input_tokens"),
        "record_generated_tokens": rec.get("generated_tokens"),
        "synthesis_input_tokens": rec.get("synthesis_input_tokens"),
        "synthesis_generated_tokens": rec.get("synthesis_generated_tokens"),
        "elapsed_s": rec.get("elapsed_s"),
        "investigation_elapsed_s": rec.get("investigation_elapsed_s"),
        "synthesis_elapsed_s": rec.get("synthesis_elapsed_s"),
        "expert_inference_s": rec.get("expert_inference_s"),
        "model_turns": rec.get("model_turns"),
        "expert_calls": rec.get("expert_calls"),
        "format_retries": rec.get("format_retries"),
        "truncated_calls": rec.get("truncated_calls"),
        "protocol_violations": rec.get("protocol_violations"),
        "evidence_check_status": rec.get("evidence_check_status"),
        "synthesis_status": rec.get("synthesis_status"),
        "halting_reason": rec.get("halting_reason"),
    }


# ---------------------------------------------------------------------------
# Candidate-level audit with GT mask attribution
# ---------------------------------------------------------------------------

def _region_direct_match(cand: dict, regions: List[dict]):
    cb = cand.get("bbox_normalized_1000")
    for idx, reg in enumerate(regions or []):
        if not isinstance(reg, dict):
            continue
        if reg.get("candidate_id") not in (None, "") and \
                str(reg.get("candidate_id")) == str(cand.get("candidate_id")):
            return True, idx
        b = reg.get("bbox")
        if isinstance(b, list) and len(b) == 4 and isinstance(cb, list) and len(cb) == 4:
            try:
                if bbox_iou(b, cb) >= 0.5:
                    return True, idx
            except Exception:  # noqa: BLE001
                pass
    return False, None


_POS_RE = re.compile(
    r"(支持(?:局部)?(?:编辑|Tampered)|应(?:被)?采纳|支持该候选|应视为局部编辑|"
    r"候选应支持|足以支持|支持局部|采纳为|视为局部编辑的候选|应视为局部编辑的候选)",
    re.I)
_NEG_RE = re.compile(
    r"(不支持|不足以.{0,6}支持|无法.{0,6}支持|不能.{0,6}支持|排除|可解释|水印|自然结构|"
    r"不属于|不是编辑|未采纳|不应采纳|无法确认|不构成|仍需|未必|尚不足以|不能确认|伪影|压缩|"
    r"反光|阴影|边缘拼接自然|自然纹理|结构性解释|非内容结构)", re.I)


def _positive_text_support(cand: dict) -> bool:
    segs = cand.get("discussion_segments_raw") or []
    for seg in segs:
        if not seg:
            continue
        if _POS_RE.search(seg) and not _NEG_RE.search(seg):
            return True
    return False


def _candidate_gt_metrics(cand: dict, mask) -> dict:
    out = {
        "gt_mask_fraction": None,
        "bbox_iou_gt_bbox": None,
        "bbox_mask_iou": None,
        "cand_bbox_in_gt_mask_frac": None,
        "gt_mask_covered_by_cand_frac": None,
        "localizes_gt": None,
        "any_gt_mask_overlap": None,
    }
    if not mask:
        return out
    w, h, mp, tb = mask
    bbox = cand.get("bbox_normalized_1000")
    if not (isinstance(bbox, list) and len(bbox) == 4):
        return out
    try:
        y0, x0, y1, x1 = (float(v) for v in bbox)
    except Exception:  # noqa: BLE001
        return out
    py0 = max(0, min(h - 1, int(round(y0 / 1000 * h))))
    px0 = max(0, min(w - 1, int(round(x0 / 1000 * w))))
    py1 = max(py0 + 1, min(h, int(round(y1 / 1000 * h))))
    px1 = max(px0 + 1, min(w, int(round(x1 / 1000 * w))))
    import numpy as np
    pred = np.zeros((h, w), bool)
    pred[py0:py1, px0:px1] = True
    inter = int((pred & mp).sum())
    union = int((pred | mp).sum())
    bbox_mask_iou = inter / union if union else 0.0
    in_frac = inter / max(1, int(pred.sum()))
    gt_cov = inter / max(1, int(mp.sum()))
    bi = bbox_iou([py0, px0, py1, px1], tb)
    out.update({
        "gt_mask_fraction": round(float(mp.mean()), 4),
        "bbox_iou_gt_bbox": round(bi, 4),
        "bbox_mask_iou": round(bbox_mask_iou, 4),
        "cand_bbox_in_gt_mask_frac": round(in_frac, 4),
        "gt_mask_covered_by_cand_frac": round(gt_cov, 4),
        "localizes_gt": bool(bi >= 0.1 or bbox_mask_iou >= 0.1),
        "any_gt_mask_overlap": bool(inter > 0),
    })
    return out


def candidate_audit(sample: dict, rec: dict, arm: str, phase: str,
                    exp: Path) -> List[dict]:
    trace = get_trace(rec)
    ca = (trace.get("metadata") or {}).get("candidate_adoption_audit") or {}
    cands = ca.get("candidates") or []
    regs = rec.get("suspicious_regions") or []
    final_local = str(rec.get("local_manipulation") or "")
    mask = get_mask(sample, exp)
    edited = sample.get("local_manipulation") == "Tampered"
    rows = []
    for c in cands:
        if not isinstance(c, dict):
            continue
        direct, reg_idx = _region_direct_match(c, regs)
        text_support = _positive_text_support(c)
        strict_adopted = bool(final_local == "Tampered" and direct)
        old_adopted = bool(c.get("adopted_as_tampered"))
        tr = c.get("trufor_region_response")
        tr_rel = c.get("trufor_region_reliability")
        pim_r = c.get("pim_region_response")
        overall_m = c.get("overall_mean_response")
        overall_rel = c.get("overall_reliability")
        strong = bool(c.get("is_strong_candidate"))
        high_resp_midlow = bool(
            isinstance(tr, (int, float)) and tr >= 0.75 and
            isinstance(tr_rel, (int, float)) and tr_rel < 0.60)
        pim_high = bool(isinstance(pim_r, (int, float)) and pim_r >= 0.75)
        gt = _candidate_gt_metrics(c, mask) if edited else _candidate_gt_metrics(c, None)
        if edited:
            region_class = (
                "on_gt_edit_region" if gt.get("localizes_gt")
                else "edited_off_target")
        else:
            region_class = "unedited_no_edit_region"
        rows.append({
            "phase": phase,
            "arm": arm,
            "sample_id": sample["sample_id"],
            "dataset": sample.get("dataset"),
            "category": sample_category(sample),
            "truth_overall": sample.get("label"),
            "truth_local": sample.get("local_manipulation"),
            "final_overall": rec.get("verdict"),
            "final_local": final_local,
            "candidate_id": c.get("candidate_id"),
            "bbox_normalized_1000": c.get("bbox_normalized_1000"),
            "area_fraction": c.get("area_fraction"),
            "expert_sources": c.get("expert_sources"),
            "evidence_ids": c.get("evidence_ids"),
            "trufor_region_response": tr,
            "trufor_region_reliability": tr_rel,
            "pim_region_response": pim_r,
            "overall_mean_response": overall_m,
            "overall_reliability": overall_rel,
            "is_strong_candidate": strong,
            "high_response_midlow_reliability": high_resp_midlow,
            "pim_high_response": pim_high,
            "two_local_experts_same_region_support": bool(
                c.get("two_local_experts_same_region_support")),
            "overlap": c.get("overlap"),
            **gt,
            "region_class": region_class,
            "direct_cited_suspicious_region": direct,
            "direct_region_index": reg_idx,
            "referenced_in_final_text": bool(c.get("referenced_in_final_text")),
            "positive_text_support": text_support,
            "adopted_as_tampered_strict": strict_adopted,
            "adopted_as_tampered_old_audit": old_adopted,
            "old_audit_overcount": bool(old_adopted and not strict_adopted),
            "discussed_by_model": bool(c.get("discussed_by_model")),
            "existing_exclusion_basis_rule_hit": bool(
                c.get("existing_exclusion_basis_rule_hit")),
            "existing_specific_exclusion_rule_hit": bool(
                c.get("existing_specific_exclusion_rule_hit")),
            "specific_structure_terms_found_heuristic": c.get(
                "specific_structure_terms_found_heuristic"),
            "generic_visual_terms_found_heuristic": c.get(
                "generic_visual_terms_found_heuristic"),
            "discussion_segments_raw": c.get("discussion_segments_raw"),
        })
    return rows


def aggregate_candidate_rows(rows: List[dict]) -> dict:
    strong = [r for r in rows if r["is_strong_candidate"]]
    midlow = [r for r in rows if r["high_response_midlow_reliability"]]
    adopted = [r for r in rows if r["adopted_as_tampered_strict"]]
    strong_adopted = [r for r in strong if r["adopted_as_tampered_strict"]]
    strong_not = [r for r in strong if not r["adopted_as_tampered_strict"]]
    on_gt = [r for r in strong if r["region_class"] == "on_gt_edit_region"]
    on_gt_ad = [r for r in on_gt if r["adopted_as_tampered_strict"]]
    non_edit = [r for r in strong if r["region_class"] in (
        "unedited_no_edit_region", "edited_off_target")]
    non_edit_ad = [r for r in non_edit if r["adopted_as_tampered_strict"]]
    off_edited = [r for r in strong if r["region_class"] == "edited_off_target"]
    off_edited_ad = [r for r in off_edited if r["adopted_as_tampered_strict"]]
    unedited_strong = [r for r in strong if r["region_class"] == "unedited_no_edit_region"]
    unedited_ad = [r for r in unedited_strong if r["adopted_as_tampered_strict"]]
    strong_samples = {r["sample_id"] for r in strong}
    strong_ad_samples = {r["sample_id"] for r in strong_adopted}
    all_strong_rejected_samples = {
        r["sample_id"] for r in strong_not
        if not any(x["sample_id"] == r["sample_id"] and x["adopted_as_tampered_strict"]
                   for x in strong)}
    midlow_on_gt = [r for r in midlow if r["region_class"] == "on_gt_edit_region"]
    midlow_ad = [r for r in midlow if r["adopted_as_tampered_strict"]]
    midlow_off = [r for r in midlow if r["region_class"] in (
        "unedited_no_edit_region", "edited_off_target")]
    midlow_off_ad = [r for r in midlow_off if r["adopted_as_tampered_strict"]]
    return {
        "candidates_total": len(rows),
        "candidates_adopted_strict": len(adopted),
        "candidates_old_audit_adopted": sum(1 for r in rows if r["adopted_as_tampered_old_audit"]),
        "old_audit_overcount": sum(1 for r in rows if r["old_audit_overcount"]),
        "strong_candidate_level": len(strong),
        "strong_sample_level": len(strong_samples),
        "strong_adopted_candidate_level": len(strong_adopted),
        "strong_adopted_sample_level": len(strong_ad_samples),
        "strong_not_adopted_candidate_level": len(strong_not),
        "strong_all_rejected_sample_level": len(all_strong_rejected_samples),
        "strong_on_gt_edit_region": len(on_gt),
        "strong_on_gt_edit_region_adopted": len(on_gt_ad),
        "strong_on_gt_adoption_rate": _rate(len(on_gt_ad), len(on_gt)),
        "strong_non_edit_region": len(non_edit),
        "strong_non_edit_region_adopted": len(non_edit_ad),
        "strong_non_edit_misadoption_rate": _rate(len(non_edit_ad), len(non_edit)),
        "strong_edited_off_target": len(off_edited),
        "strong_edited_off_target_adopted": len(off_edited_ad),
        "strong_edited_off_target_misadoption_rate": _rate(len(off_edited_ad), len(off_edited)),
        "strong_unedited_region": len(unedited_strong),
        "strong_unedited_region_adopted": len(unedited_ad),
        "strong_unedited_misadoption_rate": _rate(len(unedited_ad), len(unedited_strong)),
        "strong_not_adopted_specific_exclusion": sum(
            1 for r in strong_not if r["existing_specific_exclusion_rule_hit"]),
        "strong_not_adopted_exclusion_basis": sum(
            1 for r in strong_not if r["existing_exclusion_basis_rule_hit"]),
        "strong_not_adopted_positive_text_support": sum(
            1 for r in strong_not if r["positive_text_support"]),
        "high_response_midlow_reliability_total": len(midlow),
        "high_response_midlow_samples": len({r["sample_id"] for r in midlow}),
        "high_response_midlow_adopted": len(midlow_ad),
        "high_response_midlow_on_gt": len(midlow_on_gt),
        "high_response_midlow_on_gt_adopted": sum(
            1 for r in midlow_on_gt if r["adopted_as_tampered_strict"]),
        "high_response_midlow_off_gt_or_unedited": len(midlow_off),
        "high_response_midlow_off_gt_or_unedited_adopted": len(midlow_off_ad),
        "pim_high_response_candidates": sum(1 for r in rows if r["pim_high_response"]),
        "pim_high_response_adopted": sum(
            1 for r in rows if r["pim_high_response"] and r["adopted_as_tampered_strict"]),
    }


# ---------------------------------------------------------------------------
# Active investigation / LAST CHECK / PIM
# ---------------------------------------------------------------------------

def active_fields(rec: dict, b: dict, trace: dict) -> dict:
    events = rec.get("investigation_events") or []
    fv_event = next((e for e in events if e.get("kind") == "first_verdict_attempt"), None)
    fv_seq = fv_event.get("seq") if fv_event else None
    fv_turn = fv_event.get("turn") if fv_event else (rec.get("first_verdict_attempt") or {}).get("turn")

    def _before_fv(e):
        seq = e.get("seq")
        if fv_seq is not None and seq is not None:
            return seq < fv_seq
        return bool(fv_turn is not None and e.get("turn") is not None and e.get("turn") < fv_turn)

    requests = [e for e in events if e.get("kind") == "expert_request"]
    executed = [e for e in requests
                if e.get("request_status", "executed") == "executed"
                and e.get("executed", True) is not False]
    pre_exec = [e for e in executed if _before_fv(e)]
    pre_tools = [str(e.get("tool")) for e in pre_exec if e.get("tool")]
    fv_only_probe = bool(pre_tools == ["probe"] and not any(
        str(e.get("tool")) in ("trufor", "pim")
        for e in (x for x in events if x.get("kind") == "expert_measurement")
        if _before_fv(e)))
    fv_obj = fv_event or rec.get("first_verdict_attempt") or {}
    fv_local = str(fv_obj.get("local_manipulation") or "")
    proactive_pre = [e for e in executed
                     if e.get("trigger") == "proactive_investigation" and _before_fv(e)]
    post_autonomous = [e for e in executed
                       if e.get("trigger") in ("post_verdict_autonomous",)
                       or (e.get("trigger") == "proactive_investigation" and not _before_fv(e))]
    lc_requests = [e for e in executed if e.get("trigger") == "last_check_retest"]
    feedbacks = [e for e in events if e.get("kind") == "feedback"]
    lc_fb = [e for e in feedbacks
             if str(e.get("feedback_kind") or "").startswith("last_check")]
    lc_actionable = [e for e in lc_fb if e.get("actionable_feedback")]
    lc_retest_after_fb = []
    for req in lc_requests:
        if any(f.get("seq") is not None and req.get("seq") is not None
               and req.get("seq") > f.get("seq") for f in lc_fb):
            lc_retest_after_fb.append(req)
    pim_reqs = [e for e in executed if e.get("tool") == "pim"]
    trufor_reqs = [e for e in executed if e.get("tool") == "trufor"]
    pim_measurements = [e for e in events
                        if e.get("kind") == "expert_measurement" and e.get("tool") == "pim"]
    trufor_measurements = [e for e in events
                           if e.get("kind") == "expert_measurement" and e.get("tool") == "trufor"]
    trigger_counts = Counter(str(e.get("trigger")) for e in requests if e.get("tool") == "pim")
    attribution_counts = Counter(str(e.get("call_attribution")) for e in requests if e.get("tool") == "pim")
    dup_skips = sum(1 for e in events if e.get("kind") == "duplicate_call_skipped")
    fmt_retry_events = sum(1 for e in events if e.get("kind") == "format_retry_attempt")
    halting = str(rec.get("halting_reason") or "")
    tmeta = trace.get("metadata") or {}
    def _len_meta(key):
        v = tmeta.get(key)
        if isinstance(v, (list, dict)):
            return len(v)
        if isinstance(v, (int, float)):
            return int(v)
        return 0
    return {
        "first_tool": ", ".join(pre_tools[:1]) if pre_tools else (rec.get("first_tool") or ""),
        "executed_order": ",".join(rec.get("executed_order") or []),
        "executed_order_list": list(rec.get("executed_order") or []),
        "first_verdict_turn": fv_turn,
        "first_verdict_local": fv_local,
        "calls_before_first_verdict": len(pre_exec),
        "tools_before_first_verdict": "|".join(pre_tools),
        "local_measured_before_first_verdict": bool(
            any(str(e.get("tool")) in ("trufor", "pim")
                for e in (x for x in events if x.get("kind") == "expert_measurement")
                if _before_fv(e))),
        "first_verdict_only_probe": fv_only_probe,
        "first_verdict_only_probe_uncertain": bool(
            fv_only_probe and fv_local == "Uncertain"),
        "first_verdict_only_probe_not_tampered": bool(
            fv_only_probe and fv_local == "Not tampered"),
        "early_verdict_before_local": bool(fv_event is not None and not any(
            str(e.get("tool")) in ("trufor", "pim")
            for e in (x for x in events if x.get("kind") == "expert_measurement")
            if _before_fv(e))),
        "pre_verdict_proactive_calls": len(proactive_pre),
        "pre_verdict_proactive_samples": bool(proactive_pre),
        "post_verdict_autonomous_calls": len(post_autonomous),
        "post_verdict_autonomous_samples": bool(post_autonomous),
        "autonomous_calls_total": len(proactive_pre) + len(post_autonomous),
        "last_check_feedback_events": len(lc_fb),
        "last_check_actionable_feedback_events": len(lc_actionable),
        "last_check_feedback_samples": bool(lc_fb),
        "last_check_feedback_kinds": sorted({str(e.get("feedback_kind")) for e in lc_fb}),
        "last_check_checks": len(rec.get("last_check_checks") or []),
        "last_check_retest_calls": len(lc_requests),
        "last_check_retest_samples": bool(lc_requests),
        "last_check_retest_tools": sorted({str(e.get("tool")) for e in lc_requests}),
        "last_check_retest_after_feedback_calls": len(lc_retest_after_fb),
        "trufor_requests": len(trufor_reqs),
        "trufor_measurements": len(trufor_measurements),
        "pim_requests": len(pim_reqs),
        "pim_measurements": len(pim_measurements),
        "pim_samples": bool(pim_reqs or rec.get("pim_called")),
        "pim_trigger_counts": dict(trigger_counts),
        "pim_call_attribution_counts": dict(attribution_counts),
        "pim_triggered_by_review": any(
            e.get("trigger") == "last_check_retest" or
            e.get("call_attribution") == "review_triggered" for e in pim_reqs),
        "pim_autonomous": any(
            e.get("call_attribution") == "model_autonomous" or
            e.get("trigger") in ("proactive_investigation", "post_verdict_autonomous")
            for e in pim_reqs),
        "dual_local_samples": bool(trufor_reqs and pim_reqs),
        "pim_before_trufor": bool(pim_reqs and trufor_reqs and
                                  pim_reqs[0].get("seq", 0) < trufor_reqs[0].get("seq", 0)),
        "duplicate_call_skips": dup_skips,
        "skipped_duplicate_calls_meta": _len_meta("skipped_duplicate_calls"),
        "suppressed_duplicate_count_meta": int(tmeta.get("suppressed_duplicate_count") or 0),
        "invalid_action_turns_meta": _len_meta("invalid_action_turns"),
        "repeated_action_turns_meta": _len_meta("repeated_action_turns"),
        "unavailable_tool_calls_meta": _len_meta("unavailable_tool_calls"),
        "conclusion_calls_unexecuted_meta": _len_meta("conclusion_calls_unexecuted"),
        "format_retry_events": fmt_retry_events,
        "format_retries": rec.get("format_retries"),
        "truncated_calls": rec.get("truncated_calls"),
        "protocol_violations": rec.get("protocol_violations"),
        "budget_exhausted": bool("budget" in halting.lower() or "forced" in halting.lower()
                                 or "hard" in halting.lower() or rec.get("budget_exhausted")),
        "halting_reason": halting,
        "verdict_validation_failed": rec.get("verdict_validation_failed"),
        "evidence_check_status": rec.get("evidence_check_status"),
        "synthesis_status": rec.get("synthesis_status"),
        # inherited base behavior fields for cross-reference
        "early_verdict_before_local_base": b.get("early_verdict_before_local"),
        "last_check_retest_calls_base": b.get("last_check_retest_calls"),
        "autonomous_calls_base": b.get("autonomous_calls"),
        "pim_samples_base": b.get("pim_samples"),
    }


def aggregate_active(rows: List[dict]) -> dict:
    n = len(rows)
    def _cnt(key):
        return sum(1 for r in rows if r.get(key))
    def _sum(key):
        return sum(int(r.get(key) or 0) for r in rows)
    tools = Counter()
    orders = Counter()
    triggers = Counter()
    attrib = Counter()
    lc_kinds = Counter()
    for r in rows:
        if r.get("first_tool"):
            tools[str(r["first_tool"])] += 1
        orders[str(r.get("executed_order") or "none")] += 1
        for k, v in (r.get("pim_trigger_counts") or {}).items():
            triggers[k] += v
        for k, v in (r.get("pim_call_attribution_counts") or {}).items():
            attrib[k] += v
        for k in r.get("last_check_feedback_kinds") or []:
            lc_kinds[k] += 1
    return {
        "samples": n,
        "first_tools": dict(sorted(tools.items())),
        "executed_orders": dict(sorted(orders.items())),
        "local_measured_before_first_verdict_samples": _cnt("local_measured_before_first_verdict"),
        "first_verdict_only_probe_samples": _cnt("first_verdict_only_probe"),
        "first_verdict_only_probe_uncertain_samples": _cnt("first_verdict_only_probe_uncertain"),
        "first_verdict_only_probe_not_tampered_samples": _cnt("first_verdict_only_probe_not_tampered"),
        "early_verdict_before_local_samples": _cnt("early_verdict_before_local"),
        "pre_verdict_proactive_calls": _sum("pre_verdict_proactive_calls"),
        "pre_verdict_proactive_samples": _cnt("pre_verdict_proactive_samples"),
        "post_verdict_autonomous_calls": _sum("post_verdict_autonomous_calls"),
        "post_verdict_autonomous_samples": _cnt("post_verdict_autonomous_samples"),
        "autonomous_calls_total": _sum("autonomous_calls_total"),
        "last_check_feedback_events": _sum("last_check_feedback_events"),
        "last_check_actionable_feedback_events": _sum("last_check_actionable_feedback_events"),
        "last_check_feedback_samples": _cnt("last_check_feedback_samples"),
        "last_check_checks": _sum("last_check_checks"),
        "last_check_retest_calls": _sum("last_check_retest_calls"),
        "last_check_retest_samples": _cnt("last_check_retest_samples"),
        "last_check_retest_after_feedback_calls": _sum("last_check_retest_after_feedback_calls"),
        "last_check_feedback_kinds": dict(sorted(lc_kinds.items())),
        "trufor_requests": _sum("trufor_requests"),
        "trufor_measurements": _sum("trufor_measurements"),
        "trufor_samples": sum(1 for r in rows if r.get("trufor_requests")),
        "pim_requests": _sum("pim_requests"),
        "pim_measurements": _sum("pim_measurements"),
        "pim_samples": _cnt("pim_samples"),
        "pim_trigger_counts": dict(sorted(triggers.items())),
        "pim_call_attribution_counts": dict(sorted(attrib.items())),
        "pim_review_triggered_samples": _cnt("pim_triggered_by_review"),
        "pim_autonomous_samples": _cnt("pim_autonomous"),
        "dual_local_samples": _cnt("dual_local_samples"),
        "pim_before_trufor_samples": _cnt("pim_before_trufor"),
        "duplicate_call_skips": _sum("duplicate_call_skips"),
        "skipped_duplicate_calls_meta": _sum("skipped_duplicate_calls_meta"),
        "suppressed_duplicate_count_meta": _sum("suppressed_duplicate_count_meta"),
        "invalid_action_turns_meta": _sum("invalid_action_turns_meta"),
        "repeated_action_turns_meta": _sum("repeated_action_turns_meta"),
        "unavailable_tool_calls_meta": _sum("unavailable_tool_calls_meta"),
        "conclusion_calls_unexecuted_meta": _sum("conclusion_calls_unexecuted_meta"),
        "format_retry_events": _sum("format_retry_events"),
        "format_retries": _sum("format_retries"),
        "truncated_calls": _sum("truncated_calls"),
        "protocol_violations": _sum("protocol_violations"),
        "budget_or_forced_samples": _cnt("budget_exhausted"),
        "verdict_validation_failed_samples": _cnt("verdict_validation_failed"),
        "evidence_check_nonpass_samples": sum(
            1 for r in rows if str(r.get("evidence_check_status") or "") not in
            ("pass", "pass_after_correction", "")),
        "synthesis_completed_samples": sum(
            1 for r in rows if r.get("synthesis_status") == "completed"),
    }


# ---------------------------------------------------------------------------
# Aggregation helpers
# ---------------------------------------------------------------------------

def aggregate_quality(rows: List[dict], arm: str) -> dict:
    n = len(rows)
    def c(key):
        return sum(1 for r in rows if r[f"{arm}_{key}"])
    def vals(key):
        return [r[f"{arm}_{key}"] for r in rows
                if isinstance(r.get(f"{arm}_{key}"), (int, float))]
    truth_real = sum(1 for r in rows if r["truth_overall"] == "Real")
    truth_fake = sum(1 for r in rows if r["truth_overall"] == "Fake")
    edited = sum(1 for r in rows if r["truth_local"] == "Tampered")
    unedited = sum(1 for r in rows if r["truth_local"] == "Not tampered")
    tp = c("local_tp"); fp = c("local_fp")
    precision = tp / (tp + fp) if (tp + fp) else None
    recall = tp / edited if edited else None
    f1 = (2 * precision * recall / (precision + recall)
          if precision is not None and recall is not None and
          (precision + recall) else None)
    return {
        "n": n,
        "overall_correct": c("overall_correct"),
        "overall_wrong": c("overall_wrong"),
        "overall_abstain": c("overall_abstain"),
        "overall_accuracy": _rate(c("overall_correct"), n),
        "truth_real_n": truth_real,
        "real_correct": c("real_correct"),
        "real_fp": c("real_fp"),
        "real_abstain": c("real_abstain"),
        "truth_fake_n": truth_fake,
        "fake_detected": c("fake_detected"),
        "fake_missed": c("fake_missed"),
        "fake_abstain": c("fake_abstain"),
        "local_correct": c("local_correct"),
        "local_accuracy": _rate(c("local_correct"), n),
        "local_tp": tp,
        "local_fp": fp,
        "local_fn": c("local_fn"),
        "local_uncertain": c("local_uncertain"),
        "edited_n": edited,
        "unedited_n": unedited,
        "edited_abstain": c("local_uncertain_edited"),
        "unedited_abstain": c("local_uncertain_unedited"),
        "local_precision": round(precision, 4) if precision is not None else None,
        "local_recall": round(recall, 4) if recall is not None else None,
        "local_f1": round(f1, 4) if f1 is not None else None,
        "iou_bbox_mean": _mean(vals("iou_bbox")),
        "iou_mask_mean": _mean(vals("iou_mask")),
        "loc_hit": c("loc_hit"),
        "both_correct": c("both_correct"),
        "label_correct_loc_correct": c("label_correct_loc_correct"),
        "label_correct_loc_wrong": c("label_correct_loc_wrong"),
    }


def subset_breakdown(rows: List[dict]) -> dict:
    out = {}
    for arm in ARMS:
        ds = {}
        for d in _DATASETS:
            sub = [r for r in rows if r["dataset"] == d]
            if sub:
                ds[d] = aggregate_quality(sub, arm)
        cats = {}
        for cat in _CATEGORIES:
            sub = [r for r in rows if r["category"] == cat]
            if sub:
                cats[cat] = aggregate_quality(sub, arm)
        ds_cat = {}
        for d in _DATASETS:
            for cat in _CATEGORIES:
                sub = [r for r in rows if r["dataset"] == d and r["category"] == cat]
                if sub:
                    ds_cat[f"{d}::{cat}"] = aggregate_quality(sub, arm)
        out[arm] = {"datasets": ds, "categories": cats, "dataset_categories": ds_cat}
    return out


def _load_perf(exp: Path, arm: str, phase: str):
    """Load perf_call events for phase/arm keyed by session_id."""
    dirs = []
    if phase == "16":
        dirs = [exp / f"{arm}_16"]
    elif phase == "remaining44":
        dirs = [exp / f"{arm}_remaining44"]
    else:
        dirs = [exp / f"{arm}_16", exp / f"{arm}_remaining44"]
    events = []
    for d in dirs:
        p = d / "perf_calls.jsonl"
        if not p.exists():
            continue
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                e = json.loads(line)
            except Exception:  # noqa: BLE001
                continue
            if e.get("schema") == "perf_call_14156/1":
                events.append(e)
    return events


def cost_and_cache(exp: Path, phase: str, arm: str, rows: List[dict]) -> dict:
    costs = []
    for r in rows:
        rec = r[f"{arm}_record"]
        cf = cost_fields(rec)
        costs.append(cf)
    perf = _load_perf(exp, arm, phase)
    by_sid = defaultdict(list)
    for e in perf:
        by_sid[str(e.get("session_id"))].append(e)
    inv_prompt = inv_cached = inv_gen = syn_prompt = syn_cached = syn_gen = 0
    ttft = []; call_elapsed = []; gen_time = []; image_tokens_perf = []
    for e in perf:
        kind = str(e.get("kind") or "")
        usage = e.get("vllm_usage") or {}
        c = e.get("vllm_cached_prompt_tokens")
        if c is None:
            c = (usage.get("prompt_tokens_details") or {}).get("cached_tokens") if isinstance(usage, dict) else None
        pt = e.get("vllm_prompt_tokens", e.get("input_tokens"))
        gt = e.get("generated_tokens")
        if kind == "investigation":
            inv_prompt += int(pt or 0); inv_cached += int(c or 0); inv_gen += int(gt or 0)
            if isinstance(e.get("image_tokens"), (int, float)): image_tokens_perf.append(e["image_tokens"])
        elif kind == "synthesis":
            syn_prompt += int(pt or 0); syn_cached += int(c or 0); syn_gen += int(gt or 0)
        if isinstance(e.get("ttft_s"), (int, float)): ttft.append(e["ttft_s"])
        if isinstance(e.get("elapsed_total_s"), (int, float)): call_elapsed.append(e["elapsed_total_s"])
        if isinstance(e.get("generate_s"), (int, float)): gen_time.append(e["generate_s"])
    elapsed = [r["elapsed_s"] for r in rows if isinstance(r.get("elapsed_s"), (int, float))]
    elapsed = [r[f"{arm}_cost"]["elapsed_s"] for r in rows
               if isinstance(r[f"{arm}_cost"].get("elapsed_s"), (int, float))]
    wall = None; gpu = None; batch_walls = []
    meta = base._load_meta(exp, arm)
    if phase == "16":
        m = meta.get("16") or {}
        wall = m.get("wall_elapsed_s"); gpu = m.get("gpu_summary")
        if wall is not None: batch_walls.append({"batch": "16", "wall_s": wall})
    elif phase == "remaining44":
        m = meta.get("remaining44") or {}
        wall = m.get("wall_elapsed_s"); gpu = m.get("gpu_summary")
        for b in (m.get("combined_from_batches") or []):
            batch_walls.append({"batch": b.get("batch"), "wall_s": b.get("wall_elapsed_s")})
        if not batch_walls and wall is not None:
            batch_walls.append({"batch": "remaining44", "wall_s": wall})
    else:
        m16 = meta.get("16") or {}
        m44 = meta.get("remaining44") or {}
        walls = []
        if m16.get("wall_elapsed_s") is not None:
            walls.append(float(m16["wall_elapsed_s"]))
            batch_walls.append({"batch": "16", "wall_s": m16["wall_elapsed_s"]})
        if m44.get("wall_elapsed_s") is not None:
            walls.append(float(m44["wall_elapsed_s"]))
            for b in (m44.get("combined_from_batches") or []):
                batch_walls.append({"batch": b.get("batch"), "wall_s": b.get("wall_elapsed_s")})
        wall = round(sum(walls), 3) if walls else None
        gs = [m16.get("gpu_summary"), m44.get("gpu_summary")]
        gs = [g for g in gs if g]
        if gs:
            ntot = sum(g.get("n", 0) for g in gs)
            gpu = {
                "n": ntot,
                "interval_s": gs[0].get("interval_s"),
                "gpu_util_mean": round(sum(g.get("gpu_util_mean", 0) * g.get("n", 0) for g in gs) / ntot, 2) if ntot else None,
                "gpu_util_max": max(g.get("gpu_util_max") or 0 for g in gs),
                "mem_used_mb_mean": round(sum(g.get("mem_used_mb_mean", 0) * g.get("n", 0) for g in gs) / ntot, 1) if ntot else None,
                "mem_used_mb_max": max(g.get("mem_used_mb_max") or 0 for g in gs),
                "mem_total_mb": max(g.get("mem_total_mb") or 0 for g in gs),
                "note": "weighted mean/pooled max across 16 and remaining44",
            }
    n = len(rows)
    return {
        "samples": n,
        "input_tokens_total": sum(c["input_tokens"] for c in costs),
        "input_tokens_mean": _mean([c["input_tokens"] for c in costs]),
        "visual_tokens_total": sum(c["visual_tokens"] for c in costs),
        "visual_tokens_mean": _mean([c["visual_tokens"] for c in costs]),
        "generated_tokens_total": sum(c["generated_tokens"] for c in costs),
        "generated_tokens_mean": _mean([c["generated_tokens"] for c in costs]),
        "synthesis_input_tokens_total": sum(int(c.get("synthesis_input_tokens") or 0) for c in costs),
        "synthesis_generated_tokens_total": sum(int(c.get("synthesis_generated_tokens") or 0) for c in costs),
        "model_call_attempts_total": sum(c["model_call_attempts"] for c in costs),
        "model_call_attempts_mean": _mean([c["model_call_attempts"] for c in costs]),
        "model_turns_mean": _mean([c.get("model_turns") for c in costs]),
        "expert_calls_total": sum(int(c.get("expert_calls") or 0) for c in costs),
        "expert_calls_mean": _mean([c["expert_calls"] for c in costs]),
        "format_retries_total": sum(int(c.get("format_retries") or 0) for c in costs),
        "truncated_calls_total": sum(int(c.get("truncated_calls") or 0) for c in costs),
        "elapsed_total_s": round(sum(elapsed), 3),
        "elapsed_mean_s": _mean(elapsed),
        "elapsed_median_s": _median(elapsed),
        "elapsed_p90_s": _p90(elapsed),
        "wall_elapsed_s": wall,
        "throughput_records_per_hour": round(n / wall * 3600, 2) if wall else None,
        "throughput_elapsed_s_per_hour": round(sum(elapsed) / 3600, 3) if elapsed else None,
        "batch_walls": batch_walls,
        "gpu_summary": gpu,
        "perf": {
            "investigation_prompt_tokens": inv_prompt,
            "investigation_cached_tokens": inv_cached,
            "investigation_cache_hit_ratio": _rate(inv_cached, inv_prompt),
            "investigation_generated_tokens": inv_gen,
            "synthesis_prompt_tokens": syn_prompt,
            "synthesis_cached_tokens": syn_cached,
            "synthesis_cache_hit_ratio": _rate(syn_cached, syn_prompt),
            "synthesis_generated_tokens": syn_gen,
            "all_cache_hit_ratio": _rate(inv_cached + syn_cached, inv_prompt + syn_prompt),
            "ttft_mean_s": _mean(ttft),
            "ttft_p90_s": _p90(ttft),
            "call_elapsed_mean_s": _mean(call_elapsed),
            "generate_mean_s": _mean(gen_time),
            "call_count": len(perf),
        },
    }


# ---------------------------------------------------------------------------
# PIM / dual local / changed-case helpers
# ---------------------------------------------------------------------------

def _pim_events_for(rec: dict) -> List[dict]:
    ev = rec.get("investigation_events") or []
    reqs = {e.get("seq"): e for e in ev
            if e.get("kind") == "expert_request" and e.get("tool") == "pim"}
    out = []
    for e in ev:
        if e.get("kind") == "expert_measurement" and e.get("tool") == "pim":
            # attach the preceding request (latest request seq < measurement seq)
            prev = [q for q in reqs.values() if q.get("seq", 0) < e.get("seq", 0)]
            req = max(prev, key=lambda q: q.get("seq", 0)) if prev else {}
            out.append({
                "request": {k: req.get(k) for k in (
                    "seq", "turn", "model_turn", "tool", "source", "requested_bbox",
                    "planning_excerpt", "trigger_feedback_kinds", "trigger",
                    "call_attribution", "pim_call_role", "request_status",
                    "executed")},
                "measurement": {k: e.get(k) for k in (
                    "seq", "turn", "evidence_id", "raw_metric", "support",
                    "strength", "candidate_count", "candidate_strong_flags",
                    "candidate_ids", "candidate_bboxes", "requested_region",
                    "candidate_spatial_relation_types", "pim_region_check_summary")},
            })
    return out


def _pim_trace_summary(rec: dict) -> dict:
    trace = get_trace(rec)
    ca = (trace.get("metadata") or {}).get("candidate_adoption_audit") or {}
    c_rows = []
    for c in ca.get("candidates") or []:
        c_rows.append({
            "candidate_id": c.get("candidate_id"),
            "bbox_normalized_1000": c.get("bbox_normalized_1000"),
            "expert_sources": c.get("expert_sources"),
            "trufor_region_response": c.get("trufor_region_response"),
            "trufor_region_reliability": c.get("trufor_region_reliability"),
            "pim_region_response": c.get("pim_region_response"),
            "is_strong_candidate": c.get("is_strong_candidate"),
            "two_local_experts_same_region_support": c.get(
                "two_local_experts_same_region_support"),
            "overlap": c.get("overlap"),
        })
    return {
        "candidate_adoption_audit_candidates": c_rows,
        "verdict_rounds": ca.get("verdict_rounds") or [],
        "review_rounds": ca.get("review_rounds") or [],
        "downgrade_events_after_review": ca.get("downgrade_events_after_review") or [],
        "downgrade_events_after_final_validation": ca.get(
            "downgrade_events_after_final_validation") or [],
    }


def build_pim_rows(sample: dict, rec0: dict, rec1: dict, exp: Path) -> dict:
    out = {"sample_id": sample["sample_id"], "dataset": sample.get("dataset"),
           "truth_overall": sample.get("label"),
           "truth_local": sample.get("local_manipulation"),
           "arms": {}}
    for arm, rec in (("A0", rec0), ("A1", rec1)):
        if not rec:
            continue
        pe = _pim_events_for(rec)
        ts = _pim_trace_summary(rec)
        final_v, final_l = rec.get("verdict"), rec.get("local_manipulation")
        fva = rec.get("first_verdict_attempt") or {}
        out["arms"][arm] = {
            "verdict": final_v, "local_manipulation": final_l,
            "executed_order": rec.get("executed_order"),
            "model_turns": rec.get("model_turns"),
            "pim_called": bool(pe or rec.get("pim_called")),
            "pim_event_count": len(pe),
            "pim_events": pe,
            "first_verdict": {"verdict": fva.get("verdict"),
                              "local_manipulation": fva.get("local_manipulation"),
                              "turn": fva.get("turn")},
            "final_changed_from_first_verdict": (
                (fva.get("verdict"), fva.get("local_manipulation"))
                != (final_v, final_l)),
            "candidate_summary": ts,
        }
    return out


# ---------------------------------------------------------------------------
# Per-image row builder / summary
# ---------------------------------------------------------------------------

def build_rows(phase: str, samples: List[dict], maps: dict, exp: Path):
    rows = []
    for s in samples:
        sid = s["sample_id"]
        r0 = maps["A0"].get(sid)
        r1 = maps["A1"].get(sid)
        if not r0 and not r1:
            continue
        row = {
            "sample_id": sid,
            "dataset": s.get("dataset"),
            "category": sample_category(s),
            "category_detail": category_detail(s),
            "class": s.get("class"),
            "group": s.get("group"),
            "variant": s.get("variant"),
            "truth_overall": s.get("label"),
            "truth_local": s.get("local_manipulation"),
            "mask_fraction": s.get("mask_fraction"),
            "mask_path": s.get("mask_path"),
            "whole_image_generation": s.get("whole_image_generation"),
        }
        traces = {}
        for arm, rec in (("A0", r0), ("A1", r1)):
            if not rec:
                continue
            q = quality_metrics(rec, s, exp)
            cf = cost_fields(rec)
            b = base._behavior_fields(rec)
            tr = get_trace(rec)
            af = active_fields(rec, b, tr)
            crows = candidate_audit(s, rec, arm, phase, exp)
            inp = base._input_record(rec)
            row[f"{arm}_record"] = rec
            row[f"{arm}_quality"] = q
            row[f"{arm}_cost"] = cf
            row[f"{arm}_active"] = af
            row[f"{arm}_candidates"] = crows
            row[f"{arm}_input"] = inp
            row[f"{arm}_trace_meta"] = (tr.get("metadata") or {})
            for k, v in q.items():
                if k not in ("suspicious_regions",):
                    row[f"{arm}_{k}"] = v
            for k, v in cf.items():
                row[f"{arm}_{k}"] = v
            traces[arm] = tr
        if r0 and r1:
            c0 = r0.get("model_calls") or []
            c1 = r1.get("model_calls") or []
            first_in_diff = next(
                (i + 1 for i in range(max(len(c0), len(c1)))
                 if (c0[i].get("prompt_text") if i < len(c0) else None)
                 != (c1[i].get("prompt_text") if i < len(c1) else None)), None)
            first_out_diff = next(
                (i + 1 for i in range(max(len(c0), len(c1)))
                 if (c0[i].get("effective_output") if i < len(c0) else None)
                 != (c1[i].get("effective_output") if i < len(c1) else None)), None)
            p0 = row["A0_quality"]
            p1 = row["A1_quality"]
            np0 = row["A0_input"]
            np1 = row["A1_input"]
            row.update({
                "first_prompt_identical": bool(c0 and c1 and
                    c0[0].get("prompt_text") == c1[0].get("prompt_text")),
                "first_output_identical": bool(c0 and c1 and
                    c0[0].get("effective_output") == c1[0].get("effective_output")),
                "first_input_diff_call_index": first_in_diff,
                "first_output_diff_call_index": first_out_diff,
                "a0_model_call_attempts": len(c0),
                "a1_model_call_attempts": len(c1),
                "a0_task_calls": np0.get("initial_task_calls"),
                "a1_task_calls": np1.get("initial_task_calls"),
                "a0_original_loaded_calls": np0.get("original_loaded_calls"),
                "a1_original_loaded_calls": np1.get("original_loaded_calls"),
                "a0_original_duplicate_calls": np0.get("original_duplicate_calls"),
                "a1_original_duplicate_calls": np1.get("original_duplicate_calls"),
                "a0_load_failures_total": np0.get("load_failures_total"),
                "a1_load_failures_total": np1.get("load_failures_total"),
                "verdict_changed": r0.get("verdict") != r1.get("verdict"),
                "local_changed": r0.get("local_manipulation") != r1.get("local_manipulation"),
                "overall_correct_changed": p0["overall_correct"] != p1["overall_correct"],
                "local_correct_changed": p0["local_correct"] != p1["local_correct"],
                "loc_hit_changed": p0["loc_hit"] != p1["loc_hit"],
                "iou_bbox_delta": (round((p1["iou_bbox"] or 0) - (p0["iou_bbox"] or 0), 4)
                                   if p0["iou_bbox"] is not None and p1["iou_bbox"] is not None else None),
                "iou_mask_delta": (round((p1["iou_mask"] or 0) - (p0["iou_mask"] or 0), 4)
                                   if p0["iou_mask"] is not None and p1["iou_mask"] is not None else None),
                "order_changed": r0.get("executed_order") != r1.get("executed_order"),
                "pim_changed": (row["A0_active"]["pim_samples"] != row["A1_active"]["pim_samples"]
                                or row["A0_active"]["pim_requests"] != row["A1_active"]["pim_requests"]
                                or row["A0_active"]["pim_trigger_counts"] != row["A1_active"]["pim_trigger_counts"]),
                "turns_changed": r0.get("model_turns") != r1.get("model_turns"),
            })
            row["_traces"] = traces
        rows.append(row)
    return rows


def flatten_row(row: dict) -> dict:
    flat = {}
    for k, v in row.items():
        if k.startswith("_") or k.endswith("_record") or k.endswith("_quality") or \
                k.endswith("_cost") or k.endswith("_active") or k.endswith("_candidates") or \
                k.endswith("_input") or k.endswith("_trace_meta"):
            continue
        if k in ("suspicious_regions",):
            flat[k] = json.dumps(v, ensure_ascii=False)
        elif isinstance(v, (dict, list)):
            flat[k] = json.dumps(v, ensure_ascii=False)
        else:
            flat[k] = v
    return flat


def build_changed_label_rows(rows: List[dict], exp: Path) -> List[dict]:
    out = []
    for r in rows:
        r0 = r.get("A0_record"); r1 = r.get("A1_record")
        if not r0 or not r1:
            continue
        v0, l0 = r0.get("verdict"), r0.get("local_manipulation")
        v1, l1 = r1.get("verdict"), r1.get("local_manipulation")
        if v0 == v1 and l0 == l1:
            continue
        c0 = r.get("A0_candidates") or []
        c1 = r.get("A1_candidates") or []
        item = {
            "sample_id": r["sample_id"], "dataset": r["dataset"],
            "category": r["category"], "truth_overall": r["truth_overall"],
            "truth_local": r["truth_local"],
            "a0_verdict": v0, "a0_local": l0,
            "a1_verdict": v1, "a1_local": l1,
            "a0_overall_correct": r["A0_overall_correct"],
            "a1_overall_correct": r["A1_overall_correct"],
            "a0_local_correct": r["A0_local_correct"],
            "a1_local_correct": r["A1_local_correct"],
            "a0_order": r0.get("executed_order"),
            "a1_order": r1.get("executed_order"),
            "a0_turns": r0.get("model_turns"),
            "a1_turns": r1.get("model_turns"),
            "a0_elapsed_s": r0.get("elapsed_s"),
            "a1_elapsed_s": r1.get("elapsed_s"),
            "a0_pim": r["A0_active"]["pim_samples"],
            "a1_pim": r["A1_active"]["pim_samples"],
            "a0_pim_triggers": r["A0_active"]["pim_trigger_counts"],
            "a1_pim_triggers": r["A1_active"]["pim_trigger_counts"],
            "a0_iou_bbox": r["A0_iou_bbox"], "a1_iou_bbox": r["A1_iou_bbox"],
            "a0_iou_mask": r["A0_iou_mask"], "a1_iou_mask": r["A1_iou_mask"],
            "a0_loc_hit": r["A0_loc_hit"], "a1_loc_hit": r["A1_loc_hit"],
            "a0_first_verdict": r0.get("first_verdict_attempt"),
            "a1_first_verdict": r1.get("first_verdict_attempt"),
            "a0_report": r0.get("report"), "a1_report": r1.get("report"),
            "a0_reasoning": r0.get("reasoning"), "a1_reasoning": r1.get("reasoning"),
            "a0_suspicious_regions": r0.get("suspicious_regions"),
            "a1_suspicious_regions": r1.get("suspicious_regions"),
            "a0_candidates": [{
                k: c.get(k) for k in (
                    "candidate_id", "bbox_normalized_1000", "expert_sources",
                    "is_strong_candidate", "trufor_region_response",
                    "trufor_region_reliability", "pim_region_response",
                    "region_class", "bbox_iou_gt_bbox", "bbox_mask_iou",
                    "adopted_as_tampered_strict", "direct_cited_suspicious_region",
                    "positive_text_support", "existing_specific_exclusion_rule_hit",
                )} for c in c0],
            "a1_candidates": [{
                k: c.get(k) for k in (
                    "candidate_id", "bbox_normalized_1000", "expert_sources",
                    "is_strong_candidate", "trufor_region_response",
                    "trufor_region_reliability", "pim_region_response",
                    "region_class", "bbox_iou_gt_bbox", "bbox_mask_iou",
                    "adopted_as_tampered_strict", "direct_cited_suspicious_region",
                    "positive_text_support", "existing_specific_exclusion_rule_hit",
                )} for c in c1],
            "change_type": (
                "both" if (v0 != v1 and l0 != l1)
                else ("overall_only" if v0 != v1 else "local_only")),
        }
        out.append(item)
    return out


def build_localization_rows(rows: List[dict]) -> List[dict]:
    out = []
    for r in rows:
        if r.get("truth_local") != "Tampered":
            continue
        for arm in ARMS:
            rec = r.get(f"{arm}_record")
            if not rec:
                continue
            cands = r.get(f"{arm}_candidates") or []
            any_on = any(c.get("region_class") == "on_gt_edit_region" for c in cands)
            adopted = [c for c in cands if c.get("adopted_as_tampered_strict")]
            adopted_on = any(c.get("region_class") == "on_gt_edit_region" for c in adopted)
            out.append({
                "sample_id": r["sample_id"], "arm": arm,
                "dataset": r["dataset"], "category": r["category"],
                "truth_local": r["truth_local"],
                "pred_local": rec.get("local_manipulation"),
                "local_correct": r[f"{arm}_local_correct"],
                "bbox_iou": r[f"{arm}_iou_bbox"],
                "mask_iou": r[f"{arm}_iou_mask"],
                "loc_hit": r[f"{arm}_loc_hit"],
                "label_correct_loc_correct": r[f"{arm}_label_correct_loc_correct"],
                "label_correct_loc_wrong": r[f"{arm}_label_correct_loc_wrong"],
                "any_expert_candidate_on_gt": any_on,
                "adopted_candidate_on_gt": adopted_on,
                "expert_localized_not_adopted": bool(any_on and not adopted_on),
                "adopted_candidate_off_gt": bool(adopted and not adopted_on),
                "expert_missed_gt": not any_on,
                "candidate_count": len(cands),
                "strong_candidate_count": sum(1 for c in cands if c.get("is_strong_candidate")),
                "suspicious_regions": rec.get("suspicious_regions"),
            })
    return out


def build_dual_local_rows(rows: List[dict]) -> List[dict]:
    out = []
    for r in rows:
        for arm in ARMS:
            rec = r.get(f"{arm}_record")
            if not rec:
                continue
            act = r.get(f"{arm}_active")
            if not act.get("dual_local_samples"):
                continue
            cands = r.get(f"{arm}_candidates") or []
            c_summary = [{
                "candidate_id": c.get("candidate_id"),
                "bbox": c.get("bbox_normalized_1000"),
                "sources": c.get("expert_sources"),
                "trufor_response": c.get("trufor_region_response"),
                "trufor_reliability": c.get("trufor_region_reliability"),
                "pim_response": c.get("pim_region_response"),
                "strong": c.get("is_strong_candidate"),
                "same_region_support": c.get("two_local_experts_same_region_support"),
                "overlap": c.get("overlap"),
                "adopted_strict": c.get("adopted_as_tampered_strict"),
                "region_class": c.get("region_class"),
                "gt_bbox_iou": c.get("bbox_iou_gt_bbox"),
                "gt_mask_iou": c.get("bbox_mask_iou"),
            } for c in cands]
            out.append({
                "sample_id": r["sample_id"], "arm": arm,
                "dataset": r["dataset"], "category": r["category"],
                "truth_overall": r["truth_overall"], "truth_local": r["truth_local"],
                "pred_verdict": rec.get("verdict"),
                "pred_local": rec.get("local_manipulation"),
                "order": rec.get("executed_order"),
                "turns": rec.get("model_turns"),
                "pim_trigger_counts": act.get("pim_trigger_counts"),
                "pim_attribution": act.get("pim_call_attribution_counts"),
                "pim_events": _pim_events_for(rec),
                "candidates": c_summary,
            })
    return out


def build_pim_changes(rows: List[dict]) -> List[dict]:
    out = []
    for r in rows:
        if not (r.get("A0_record") and r.get("A1_record")):
            continue
        a0 = r["A0_active"]; a1 = r["A1_active"]
        if (a0.get("pim_samples") == a1.get("pim_samples")
                and a0.get("pim_requests") == a1.get("pim_requests")
                and a0.get("pim_trigger_counts") == a1.get("pim_trigger_counts")):
            continue
        out.append({
            "sample_id": r["sample_id"], "dataset": r["dataset"],
            "truth_overall": r["truth_overall"], "truth_local": r["truth_local"],
            "a0_verdict": r["A0_record"].get("verdict"),
            "a1_verdict": r["A1_record"].get("verdict"),
            "a0_local": r["A0_record"].get("local_manipulation"),
            "a1_local": r["A1_record"].get("local_manipulation"),
            "a0_local_correct": r["A0_local_correct"],
            "a1_local_correct": r["A1_local_correct"],
            "a0_overall_correct": r["A0_overall_correct"],
            "a1_overall_correct": r["A1_overall_correct"],
            "a0_pim_called": a0.get("pim_samples"),
            "a1_pim_called": a1.get("pim_samples"),
            "a0_pim_requests": a0.get("pim_requests"),
            "a1_pim_requests": a1.get("pim_requests"),
            "a0_triggers": a0.get("pim_trigger_counts"),
            "a1_triggers": a1.get("pim_trigger_counts"),
            "pim_change": ("added" if not a0.get("pim_samples") and a1.get("pim_samples")
                           else ("removed" if a0.get("pim_samples") and not a1.get("pim_samples")
                                 else "count_or_trigger_changed")),
            "a0_pim_events": _pim_events_for(r["A0_record"]),
            "a1_pim_events": _pim_events_for(r["A1_record"]),
            "a0_report": r["A0_record"].get("report"),
            "a1_report": r["A1_record"].get("report"),
            "a0_reasoning": r["A0_record"].get("reasoning"),
            "a1_reasoning": r["A1_record"].get("reasoning"),
            "a0_candidates": [{k: c.get(k) for k in (
                "candidate_id", "bbox_normalized_1000", "expert_sources",
                "trufor_region_response", "trufor_region_reliability",
                "pim_region_response", "is_strong_candidate", "region_class",
                "adopted_as_tampered_strict", "direct_cited_suspicious_region")}
                for c in r.get("A0_candidates") or []],
            "a1_candidates": [{k: c.get(k) for k in (
                "candidate_id", "bbox_normalized_1000", "expert_sources",
                "trufor_region_response", "trufor_region_reliability",
                "pim_region_response", "is_strong_candidate", "region_class",
                "adopted_as_tampered_strict", "direct_cited_suspicious_region")}
                for c in r.get("A1_candidates") or []],
        })
    return out


def build_candidate_explanation_rows(rows: List[dict]) -> List[dict]:
    """Strong not adopted and high-response mid-low candidates for review."""
    out = []
    for r in rows:
        for arm in ARMS:
            for c in r.get(f"{arm}_candidates") or []:
                strong_not = c.get("is_strong_candidate") and not c.get("adopted_as_tampered_strict")
                midlow = c.get("high_response_midlow_reliability")
                if not (strong_not or midlow):
                    continue
                rec = r.get(f"{arm}_record") or {}
                out.append({
                    "sample_id": r["sample_id"], "arm": arm,
                    "dataset": r["dataset"], "category": r["category"],
                    "truth_overall": r["truth_overall"],
                    "truth_local": r["truth_local"],
                    "pred_overall": rec.get("verdict"),
                    "pred_local": rec.get("local_manipulation"),
                    "candidate_id": c.get("candidate_id"),
                    "bbox": c.get("bbox_normalized_1000"),
                    "sources": c.get("expert_sources"),
                    "trufor_response": c.get("trufor_region_response"),
                    "trufor_reliability": c.get("trufor_region_reliability"),
                    "pim_response": c.get("pim_region_response"),
                    "is_strong_candidate": c.get("is_strong_candidate"),
                    "high_response_midlow_reliability": midlow,
                    "region_class": c.get("region_class"),
                    "bbox_iou_gt_bbox": c.get("bbox_iou_gt_bbox"),
                    "bbox_mask_iou": c.get("bbox_mask_iou"),
                    "cand_bbox_in_gt_mask_frac": c.get("cand_bbox_in_gt_mask_frac"),
                    "adopted_strict": c.get("adopted_as_tampered_strict"),
                    "positive_text_support": c.get("positive_text_support"),
                    "specific_exclusion_rule_hit": c.get(
                        "existing_specific_exclusion_rule_hit"),
                    "exclusion_basis_rule_hit": c.get(
                        "existing_exclusion_basis_rule_hit"),
                    "discussion_segments": "\n---\n".join(
                        c.get("discussion_segments_raw") or []),
                    "report": rec.get("report"),
                    "reasoning": rec.get("reasoning"),
                })
    return out


# ---------------------------------------------------------------------------
# Context integrity / paired consistency / cost decomposition
# ---------------------------------------------------------------------------

def build_context_summary(exp: Path, phase: str, samples: List[dict],
                          maps: dict) -> dict:
    rec_all0 = maps["A0"]; rec_all1 = maps["A1"]
    a1_recs = {s["sample_id"]: rec_all1[s["sample_id"]]
               for s in samples if s["sample_id"] in rec_all1}
    a0_recs = {s["sample_id"]: rec_all0[s["sample_id"]]
               for s in samples if s["sample_id"] in rec_all0}
    out = {
        "schema": "original_image_context_14186_context/1",
        "phase": phase,
        "updated_at": _now(),
        "samples": len(samples),
        "a1_records": len(a1_recs), "a0_records": len(a0_recs),
    }
    if a1_recs:
        out["a1_integrity"] = base._validate_a1_integrity(
            phase, samples, a1_recs, exp)
        out["a1_prompt_render"] = base._validate_prompt_render(phase, a1_recs)
    if a0_recs:
        # A0 input derived via prompt text (old main behavior)
        inps = [base._input_record(r) for r in a0_recs.values()]
        out["a0_input"] = {
            "attempts": sum(x["model_call_attempts"] for x in inps),
            "task_calls": sum(x["initial_task_calls"] for x in inps),
            "original_loaded_calls": sum(x["original_loaded_calls"] for x in inps),
            "followup_calls": sum(max(0, x["model_call_attempts"] - 1) for x in inps),
            "followup_task_present": sum(
                sum(1 for c in x["calls"][1:] if c["initial_task_present"])
                for x in inps),
            "followup_original_loaded": sum(
                sum(1 for c in x["calls"][1:] if c["original_loaded"])
                for x in inps),
            "load_failures_total": sum(x["load_failures_total"] for x in inps),
        }
    # paired first turn / first diff
    paired = []
    for s in samples:
        sid = s["sample_id"]
        if sid not in a0_recs or sid not in a1_recs:
            continue
        c0 = a0_recs[sid].get("model_calls") or []
        c1 = a1_recs[sid].get("model_calls") or []
        first_in = next((i + 1 for i in range(max(len(c0), len(c1)))
                         if (c0[i].get("prompt_text") if i < len(c0) else None)
                         != (c1[i].get("prompt_text") if i < len(c1) else None)), None)
        first_out = next((i + 1 for i in range(max(len(c0), len(c1)))
                          if (c0[i].get("effective_output") if i < len(c0) else None)
                          != (c1[i].get("effective_output") if i < len(c1) else None)), None)
        paired.append({
            "sample_id": sid,
            "first_prompt_identical": bool(c0 and c1 and
                c0[0].get("prompt_text") == c1[0].get("prompt_text")),
            "first_output_identical": bool(c0 and c1 and
                c0[0].get("effective_output") == c1[0].get("effective_output")),
            "first_input_diff_call_index": first_in,
            "first_output_diff_call_index": first_out,
            "a0_first_prompt_chars": len(str(c0[0].get("prompt_text") or "")) if c0 else None,
            "a1_first_prompt_chars": len(str(c1[0].get("prompt_text") or "")) if c1 else None,
            "a0_first_input_tokens": (c0[0].get("input_stats") or {}).get("input_tokens") if c0 else None,
            "a1_first_input_tokens": (c1[0].get("input_stats") or {}).get("input_tokens") if c1 else None,
            "a0_first_image_tokens": (c0[0].get("input_stats") or {}).get("image_tokens") if c0 else None,
            "a1_first_image_tokens": (c1[0].get("input_stats") or {}).get("image_tokens") if c1 else None,
        })
    out["paired"] = paired
    n = len(paired)
    out["paired_summary"] = {
        "common_samples": n,
        "first_prompt_identical": sum(1 for p in paired if p["first_prompt_identical"]),
        "first_output_identical": sum(1 for p in paired if p["first_output_identical"]),
        "first_input_diff_call_index_counts": dict(Counter(
            str(p["first_input_diff_call_index"]) for p in paired)),
        "first_output_diff_call_index_counts": dict(Counter(
            str(p["first_output_diff_call_index"]) for p in paired)),
        "first_input_tokens_equal": sum(
            1 for p in paired if p["a0_first_input_tokens"] == p["a1_first_input_tokens"]),
        "first_image_tokens_equal": sum(
            1 for p in paired if p["a0_first_image_tokens"] == p["a1_first_image_tokens"]),
    }
    return out


def cost_decomposition(exp: Path, phase: str, rows: List[dict]) -> dict:
    """Compare A0/A1 cost overall and on identical order+turns samples."""
    paired = [r for r in rows if r.get("A0_record") and r.get("A1_record")]
    same_order_turns = [
        r for r in paired
        if r["A0_record"].get("executed_order") == r["A1_record"].get("executed_order")
        and r["A0_record"].get("model_turns") == r["A1_record"].get("model_turns")]
    same_order_turns_attempts = [
        r for r in same_order_turns
        if len(r["A0_record"].get("model_calls") or []) ==
        len(r["A1_record"].get("model_calls") or [])]
    def _delta_stats(subset):
        def sums(key):
            a0 = sum(int(r["A0_cost"].get(key) or 0) for r in subset)
            a1 = sum(int(r["A1_cost"].get(key) or 0) for r in subset)
            return a0, a1, a1 - a0
        def nums(key):
            a0 = [r["A0_cost"].get(key) for r in subset if isinstance(r["A0_cost"].get(key), (int, float))]
            a1 = [r["A1_cost"].get(key) for r in subset if isinstance(r["A1_cost"].get(key), (int, float))]
            return a0, a1
        out = {"samples": len(subset)}
        for key in ("input_tokens", "visual_tokens", "generated_tokens",
                    "synthesis_input_tokens", "synthesis_generated_tokens"):
            a0, a1, d = sums(key)
            out[f"{key}_a0"] = a0; out[f"{key}_a1"] = a1; out[f"{key}_delta"] = d
            out[f"{key}_delta_pct"] = round(d / a0 * 100, 2) if a0 else None
        for key in ("elapsed_s",):
            a0, a1 = nums(key)
            out[f"{key}_a0_sum"] = round(sum(a0), 3); out[f"{key}_a1_sum"] = round(sum(a1), 3)
            out[f"{key}_delta_sum"] = round(sum(a1) - sum(a0), 3)
            out[f"{key}_a0_mean"] = _mean(a0); out[f"{key}_a1_mean"] = _mean(a1)
            out[f"{key}_a0_median"] = _median(a0); out[f"{key}_a1_median"] = _median(a1)
            out[f"{key}_a0_p90"] = _p90(a0); out[f"{key}_a1_p90"] = _p90(a1)
        return out
    # predicted direct original-image visual overhead: original image tokens
    # (first call has only original image) carried on every later A1 attempt.
    predicted_visual = 0
    actual_visual_delta = 0
    actual_input_delta = 0
    for r in paired:
        c0 = r["A0_record"].get("model_calls") or []
        c1 = r["A1_record"].get("model_calls") or []
        orig_tokens = int((c0[0].get("input_stats") or {}).get("image_tokens") or 0) if c0 else 0
        predicted_visual += orig_tokens * max(0, len(c1) - 1)
        actual_visual_delta += r["A1_cost"]["visual_tokens"] - r["A0_cost"]["visual_tokens"]
        actual_input_delta += r["A1_cost"]["input_tokens"] - r["A0_cost"]["input_tokens"]
    a0_vis = sum(r["A0_cost"]["visual_tokens"] for r in paired)
    a1_vis = sum(r["A1_cost"]["visual_tokens"] for r in paired)
    return {
        "phase": phase,
        "all_paired": _delta_stats(paired),
        "same_executed_order_and_model_turns": _delta_stats(same_order_turns),
        "same_executed_order_model_turns_and_attempts": _delta_stats(same_order_turns_attempts),
        "direct_visual_overhead": {
            "predicted_extra_original_visual_tokens": predicted_visual,
            "actual_visual_tokens_a0": a0_vis,
            "actual_visual_tokens_a1": a1_vis,
            "actual_visual_delta": actual_visual_delta,
            "visual_delta_minus_predicted_direct": actual_visual_delta - predicted_visual,
            "actual_input_delta": actual_input_delta,
            "input_delta_minus_actual_visual_delta": actual_input_delta - actual_visual_delta,
            "note": ("predicted = per-sample first-call original image tokens * "
                     "(A1 attempts - 1); residual visual/input delta comes from "
                     "call-path/evidence/retry differences and text changes"),
        },
    }


def aggregate_localization(rows: List[dict]) -> dict:
    lrows = build_localization_rows(rows)
    out = {}
    for arm in ARMS:
        sub = [r for r in lrows if r["arm"] == arm]
        out[arm] = {
            "edited_samples": len(sub),
            "label_correct_loc_correct": sum(1 for r in sub if r["label_correct_loc_correct"]),
            "label_correct_loc_wrong": sum(1 for r in sub if r["label_correct_loc_wrong"]),
            "local_tp": sum(1 for r in sub if r["local_correct"] and r["pred_local"] == "Tampered"),
            "any_expert_candidate_on_gt": sum(1 for r in sub if r["any_expert_candidate_on_gt"]),
            "expert_localized_not_adopted": sum(1 for r in sub if r["expert_localized_not_adopted"]),
            "adopted_candidate_off_gt": sum(1 for r in sub if r["adopted_candidate_off_gt"]),
            "expert_missed_gt": sum(1 for r in sub if r["expert_missed_gt"]),
            "sample_ids_expert_localized_not_adopted": [
                r["sample_id"] for r in sub if r["expert_localized_not_adopted"]],
            "sample_ids_adopted_candidate_off_gt": [
                r["sample_id"] for r in sub if r["adopted_candidate_off_gt"]],
            "sample_ids_expert_missed_gt": [
                r["sample_id"] for r in sub if r["expert_missed_gt"]],
        }
    return out


def aggregate_dual_local(rows: List[dict]) -> dict:
    drows = build_dual_local_rows(rows)
    out = {}
    for arm in ARMS:
        sub = [r for r in drows if r["arm"] == arm]
        same_support_samples = 0
        same_support_adopted = 0
        disjoint_only_samples = 0
        for r in sub:
            cands = r.get("candidates") or []
            same = [c for c in cands if c.get("same_region_support")]
            if same:
                same_support_samples += 1
                if any(c.get("adopted_strict") for c in same):
                    same_support_adopted += 1
            elif cands:
                disjoint_only_samples += 1
        out[arm] = {
            "dual_local_samples": len(sub),
            "same_region_support_samples": same_support_samples,
            "same_region_support_adopted_samples": same_support_adopted,
            "no_same_region_support_samples": disjoint_only_samples,
            "final_local_counts": dict(Counter(
                str(r.get("pred_local")) for r in sub)),
            "final_verdict_counts": dict(Counter(
                str(r.get("pred_verdict")) for r in sub)),
            "pim_trigger_counts": dict(Counter(
                k for r in sub for k, v in (r.get("pim_trigger_counts") or {}).items()
                for _ in range(int(v)))),
        }
    return out


def build_summary(exp: Path, phase: str, samples: List[dict], maps: dict,
                  rows: List[dict], out_dir: Path):
    arms_summary = {}
    all_cand_rows = []
    for arm in ARMS:
        q = aggregate_quality(rows, arm)
        cand_rows = [c for r in rows for c in (r.get(f"{arm}_candidates") or [])]
        all_cand_rows.extend(cand_rows)
        active_rows = [r[f"{arm}_active"] for r in rows]
        arms_summary[arm] = {
            "quality": q,
            "candidate_adoption": aggregate_candidate_rows(cand_rows),
            "active_investigation": aggregate_active(active_rows),
            "cost": cost_and_cache(exp, phase, arm, rows),
        }
    summary = {
        "schema": "original_image_context_14186_summary/1",
        "phase": phase,
        "updated_at": _now(),
        "samples": len(samples),
        "arms": arms_summary,
        "breakdown": subset_breakdown(rows),
        "localization": aggregate_localization(rows),
        "dual_local": aggregate_dual_local(rows),
        "context": build_context_summary(exp, phase, samples, maps),
        "cost_decomposition": cost_decomposition(exp, phase, rows),
        "paired_changes": {
            "verdict_changed": [r["sample_id"] for r in rows if r.get("verdict_changed")],
            "local_changed": [r["sample_id"] for r in rows if r.get("local_changed")],
            "both_changed": [r["sample_id"] for r in rows if r.get("verdict_changed") and r.get("local_changed")],
            "pim_changed": [r["sample_id"] for r in rows if r.get("pim_changed")],
            "order_changed": [r["sample_id"] for r in rows if r.get("order_changed")],
            "overall_correct_changed": [r["sample_id"] for r in rows if r.get("overall_correct_changed")],
            "local_correct_changed": [r["sample_id"] for r in rows if r.get("local_correct_changed")],
        },
    }
    return summary, all_cand_rows


def write_breakdown_csv(path: Path, breakdown: dict):
    rows = []
    for arm in ARMS:
        for scope in ("datasets", "categories", "dataset_categories"):
            for name, m in (breakdown.get(arm, {}).get(scope) or {}).items():
                r = {"arm": arm, "scope": scope, "name": name}
                r.update(m)
                rows.append(r)
    _write_csv(path, rows)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", type=Path, default=EXP_DEFAULT)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--phases", default="16,remaining44,60")
    args = ap.parse_args(argv)
    exp = args.exp.resolve()
    out = (args.out or (exp / "analysis")).resolve()
    out.mkdir(parents=True, exist_ok=True)
    s60, s16, s44 = load_samples(exp)
    sample_lists = {"16": s16, "remaining44": s44, "60": s60}
    requested = [p.strip() for p in args.phases.split(",") if p.strip()]
    summaries = {}
    all_changed = []
    all_localization = []
    all_dual = []
    all_pim_changes = []
    all_cand_explain = []
    all_candidate_rows = []
    full_rows_out = None
    for phase in requested:
        samples = sample_lists[phase]
        maps = {arm: record_phase_map(exp, phase, arm) for arm in ARMS}
        # require complete phase for 60; for 16/remaining44 allow if present
        if phase == "60":
            ids = {s["sample_id"] for s in samples}
            if any(set(maps[a]) != ids for a in ARMS):
                print(f"[{phase}] skip incomplete: { {a: len(maps[a]) for a in ARMS} }")
                continue
        elif phase == "remaining44":
            if not maps["A0"] and not maps["A1"]:
                print(f"[{phase}] skip missing")
                continue
        rows = build_rows(phase, samples, maps, exp)
        summary, cand_rows = build_summary(exp, phase, samples, maps, rows, out)
        summaries[phase] = summary
        phase_flat = [flatten_row(r) for r in rows]
        _write_json(out / f"full{phase}_per_image.json", phase_flat)
        if phase_flat:
            _write_csv(out / f"full{phase}_per_image.csv", phase_flat)
        _write_json(out / f"full{phase}_summary.json", summary)
        write_breakdown_csv(out / f"full{phase}_breakdown.csv",
                            summary["breakdown"])
        _write_json(out / f"full{phase}_breakdown.json",
                    summary["breakdown"])
        _write_json(out / f"full{phase}_context_integrity.json",
                    summary["context"])
        # candidate rows (all phases written; full60 accumulates)
        if phase == "60":
            all_candidate_rows = cand_rows
            full_rows_out = rows
            all_changed = build_changed_label_rows(rows, exp)
            all_localization = build_localization_rows(rows)
            all_dual = build_dual_local_rows(rows)
            all_pim_changes = build_pim_changes(rows)
            all_cand_explain = build_candidate_explanation_rows(rows)
        print(f"[{phase}] samples={len(rows)} "
              f"A0={summary['arms'].get('A0',{}).get('quality',{}).get('overall_correct')} "
              f"A1={summary['arms'].get('A1',{}).get('quality',{}).get('overall_correct')}")
    if "60" in summaries:
        _write_csv(out / "candidate_adoption_full60.csv", all_candidate_rows)
        _write_json(out / "candidate_adoption_full60.json", all_candidate_rows)
        _write_json(out / "label_changes_60.json", all_changed)
        _write_csv(out / "label_changes_60.csv", [{
            k: v for k, v in x.items()
            if k not in ("a0_reasoning", "a1_reasoning", "a0_report", "a1_report",
                         "a0_candidates", "a1_candidates", "a0_suspicious_regions",
                         "a1_suspicious_regions", "a0_first_verdict", "a1_first_verdict")
        } for x in all_changed])
        _write_csv(out / "localization_adoption_full60.csv", all_localization)
        _write_json(out / "localization_adoption_full60.json", all_localization)
        _write_csv(out / "dual_local_fusion_full60.csv", [{
            k: v for k, v in x.items() if k not in ("pim_events", "candidates")
        } for x in all_dual])
        _write_json(out / "dual_local_fusion_full60.json", all_dual)
        _write_json(out / "pim_changes_60.json", all_pim_changes)
        _write_csv(out / "pim_changes_60.csv", [{
            k: v for k, v in x.items()
            if k not in ("a0_pim_events", "a1_pim_events", "a0_report", "a1_report",
                         "a0_reasoning", "a1_reasoning", "a0_candidates", "a1_candidates")
        } for x in all_pim_changes])
        _write_csv(out / "candidate_explanation_review_60.csv", all_cand_explain)
        _write_json(out / "candidate_explanation_review_60.json", all_cand_explain)
        # active investigation rows per sample/arm
        active_out = []
        for r in full_rows_out:
            for arm in ARMS:
                rec = r.get(f"{arm}_record")
                if not rec:
                    continue
                a = dict(r[f"{arm}_active"])
                a.update({"sample_id": r["sample_id"], "arm": arm,
                          "dataset": r["dataset"], "category": r["category"],
                          "truth_overall": r["truth_overall"],
                          "truth_local": r["truth_local"],
                          "verdict": rec.get("verdict"),
                          "local_manipulation": rec.get("local_manipulation")})
                active_out.append(a)
        _write_csv(out / "active_investigation_full60.csv", active_out)
        _write_json(out / "active_investigation_full60.json", active_out)
        # cost per sample rows
        cost_out = []
        for r in full_rows_out:
            for arm in ARMS:
                if not r.get(f"{arm}_record"):
                    continue
                c = {"sample_id": r["sample_id"], "arm": arm,
                     "dataset": r["dataset"], "category": r["category"],
                     "executed_order": ",".join(r[f"{arm}_record"].get("executed_order") or []),
                     "model_turns": r[f"{arm}_record"].get("model_turns")}
                c.update(r[f"{arm}_cost"])
                cost_out.append(c)
        _write_csv(out / "cost_full60.csv", cost_out)
        _write_json(out / "cost_full60.json", cost_out)
    _write_json(out / f"all_phases_summary_14186_{'_'.join(requested)}.json",
                summaries)
    print(f"§14.186 analysis written to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
