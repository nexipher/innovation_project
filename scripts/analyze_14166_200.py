#!/usr/bin/env python3
"""§14.166 analysis: H1(§14.112), H2(§14.142 G_auto_deep), current A/C/D on the
locked 200-image manifest; five-group deep comparison, historical seven-group
extension, paired statistics (McNemar exact + paired bootstrap), expert/adoption
analysis, performance/resources, per-image CSV/JSON, cases and final report."""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from eval200_14142_common import mask_data, regions_iou  # noqa: E402
from analyze_accel_14158 import normalize_tool  # noqa: E402
from analyze_validation_14163 import _format_summary, _evidence_summary  # noqa: E402

EXP = ROOT / "sft_data/inference_acceleration_14166_20261221"
OUT = EXP / "analysis"
REF = ROOT / "sft_data/base200_full_comparison_14142_20261216"
DATASETS = ("GenImage", "MNW", "AutoSplice", "Columbia", "EditBench")
CATEGORIES = (
    ("real_unedited", "真实未编辑"),
    ("whole_image_generated", "纯AI生成"),
    ("real_base_edited", "真实底图篡改"),
    ("generated_base_edited", "AI生成底图篡改"),
)
GROUP_ORDER = ("H1", "H2", "A", "C", "D")
H2_SUMMARY_GROUPS = ("A_probe", "B_trufor", "C_pim", "D_fixed_dual",
                     "E_fixed_triple", "F_fast", "G_auto_deep")
SEED = 20261221
BOOT_N = 10000


def now_iso():
    return datetime.now().isoformat(timespec="seconds")


def rnd(x, nd=4):
    if x is None:
        return None
    try:
        return round(float(x), nd)
    except Exception:  # noqa: BLE001
        return x


def load_json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def category_of(sample: dict) -> str:
    if sample.get("local_manipulation") == "Tampered":
        return ("generated_base_edited"
                if sample.get("whole_image_generation") == "AI-generated"
                else "real_base_edited")
    if sample.get("label") == "Real":
        return "real_unedited"
    return "whole_image_generated"


def clean_local(v):
    if v is None:
        return "Uncertain"
    v = str(v)
    if v in ("Tampered", "Not tampered", "Uncertain"):
        return v
    if v.lower() in ("tampered",):
        return "Tampered"
    if v.lower() in ("not tampered", "not_tampered"):
        return "Not tampered"
    return v if v == "Uncertain" else "Uncertain"


def clean_verdict(v):
    if v is None:
        return None
    v = str(v)
    if v in ("Real", "Fake", "Uncertain"):
        return v
    if v.lower() == "real":
        return "Real"
    if v.lower() == "fake":
        return "Fake"
    return "Uncertain"


def overall_status(rec, sample):
    v = rec.get("verdict")
    if v in ("Real", "Fake"):
        return "correct" if v == sample["label"] else "error"
    return "abstain"


def local_status(rec, sample):
    lv = rec.get("local")
    tl = sample["local_manipulation"]
    if lv in ("Tampered", "Not tampered"):
        return "correct" if lv == tl else "error"
    return "abstain"


def load_a_c_d(group: str, samples_by_id: dict, require_complete=True):
    exp_dir = EXP / group
    recs = {}
    per_batch = {}
    for b in (1, 2, 3, 4):
        out = exp_dir / f"batch{b}"
        rs = load_json(out / "records.json", []) or []
        if rs:
            per_batch[b] = len(rs)
        for r in rs:
            recs[r.get("sample_id")] = r
    missing = [sid for sid in samples_by_id if sid not in recs]
    if missing and require_complete:
        raise RuntimeError(f"{group} incomplete: {len(recs)}/200 missing={missing[:3]}")
    # temporal gpu/server logs from batches handled separately
    normalized = {}
    for sid, r in recs.items():
        if sid not in samples_by_id:
            continue
        trace_path = r.get("trace_path")
        trace_full = None
        if trace_path:
            p = Path(trace_path)
            if not p.is_absolute():
                p = ROOT / p
            if p.exists():
                trace_full = load_json(p, {}) or {}
        fs = _format_summary(r, trace_full or {}) if trace_full else {}
        es = _evidence_summary(r, trace_full or {}) if trace_full else {}
        adoption = r.get("candidate_adoption_audit_summary") or {}
        # stronger audit from trace for same-region support
        two_same = False
        same_region_cands = []
        if trace_full:
            fv = trace_full.get("final_verdict") or {}
            aud = fv.get("candidate_adoption_audit") or {}
            for c in aud.get("candidates") or []:
                if c.get("two_local_experts_same_region_support") is True:
                    two_same = True
                    same_region_cands.append({"candidate_id": c.get("candidate_id"),
                                              "adopted": c.get("adopted_as_tampered"),
                                              "final_local": c.get("final_local_manipulation")})
        local_measure = any(t in ("trufor", "pim")
                            for t in [normalize_tool(x) for x in (r.get("executed_order") or [])])
        normalized[sid] = {
            "sample_id": sid,
            "verdict": clean_verdict(r.get("verdict")),
            "local": clean_local(r.get("local_manipulation")),
            "local_raw": r.get("local_manipulation"),
            "suspicious_regions": r.get("suspicious_regions") or [],
            "executed_order": [normalize_tool(x) for x in (r.get("executed_order") or [])],
            "first_tool": normalize_tool(r.get("first_tool") or ""),
            "expert_calls": int(r.get("expert_calls") or len(r.get("executed_order") or [])),
            "model_turns": int(r.get("model_turns") or 0),
            "elapsed_s": float(r.get("elapsed_s") or 0.0),
            "halting_reason": r.get("halting_reason"),
            "evidence_check_status": r.get("evidence_check_status"),
            "evidence_finding_kinds": (fs.get("evidence_finding_kind_counts") or
                                       es.get("evidence_finding_kind_counts") or {}),
            "evidence_rows": es.get("runtime_findings_rows") if es else None,
            "format_retries": int(r.get("format_retries") or 0),
            "truncated_calls": int(r.get("truncated_calls") or 0),
            "repetition_degenerate_calls": int(fs.get("format_diagnoses_client", {}).get("repetition_degenerate", 0)) if fs else None,
            "structure_repairs_n": (int(fs.get("controller_repairs_n") or 0) + int(fs.get("client_repairs_n") or 0)) if fs else None,
            "protocol_violations": int(r.get("protocol_violations") or 0),
            "verdict_validation_failed": bool(r.get("verdict_validation_failed")),
            "synthesis_status": r.get("synthesis_status"),
            "synthesis_elapsed_s": r.get("synthesis_elapsed_s"),
            "synthesis_generated_tokens": r.get("synthesis_generated_tokens"),
            "synthesis_truncated": r.get("synthesis_truncated"),
            "input_tokens": r.get("input_tokens"),
            "generated_tokens": r.get("generated_tokens"),
            "model_call_attempts": r.get("model_call_attempts"),
            "last_check_checks": r.get("last_check_checks") or [],
            "last_check_unresolved": r.get("last_check_unresolved"),
            "adoption_summary": adoption,
            "two_local_same_region_support": two_same,
            "same_region_candidates": same_region_cands,
            "local_measured": local_measure,
            "report": r.get("report"),
            "reasoning": r.get("reasoning"),
            "synthesis_text": r.get("synthesis_output_text") or r.get("synthesis"),
            "trace_path": str(trace_path) if trace_path else None,
            "trace_loaded": trace_full is not None,
            "raw_record": r,
        }
    return normalized, {"per_batch_records": per_batch, "n": len(normalized)}


def load_historical(require_complete=True):
    samples = (load_json(EXP / "samples_200.json") or {})["samples"]
    samples_by_id = {s["sample_id"]: s for s in samples}
    h1_ref = {x["sample_id"]: x for x in load_json(REF / "reference_14112/per_image.json", []) or []}
    h2_pi = {x["sample_id"]: x for x in load_json(REF / "per_image.json", []) or []}
    h1_behavior = load_json(EXP / "history/H1_behavior.json", {}) or {}
    h2_behavior = load_json(EXP / "history/H2_behavior.json", {}) or {}
    if require_complete and (len(h1_ref) != 200 or len(h2_pi) != 200):
        raise RuntimeError("historical per-image missing")
    H1 = {}
    H2 = {}
    for sid, s in samples_by_id.items():
        r = h1_ref.get(sid)
        if r:
            b = h1_behavior.get(sid) or {}
            pbox = r.get("auto_deep_pred_bbox")
            regions = [{"bbox": pbox}] if isinstance(pbox, list) and len(pbox) == 4 else []
            local_raw = r.get("auto_deep_local")
            order = [str(x) for x in (r.get("auto_deep_order") or [])]
            local_measure = any(t in ("trufor", "pim") for t in order)
            H1[sid] = {
                "sample_id": sid,
                "verdict": clean_verdict(r.get("auto_deep_verdict")),
                "local": clean_local(local_raw),
                "local_raw": local_raw,
                "suspicious_regions": regions,
                "executed_order": order,
                "first_tool": r.get("auto_deep_first_tool"),
                "expert_calls": int(r.get("auto_deep_calls") or 0),
                "model_turns": int(r.get("auto_deep_turns") or 0),
                "elapsed_s": float(r.get("auto_deep_elapsed") or 0.0),
                "halting_reason": b.get("halting_reason"),
                "evidence_check_status": b.get("evidence_check_status"),
                "evidence_finding_kinds": {k: sum(1 for f in (b.get("evidence_check_findings") or [])
                                                  if f.get("kind") == k)
                                           for k in sorted({f.get("kind") for f in (b.get("evidence_check_findings") or []) if f.get("kind")})},
                "evidence_rows": b.get("evidence_check_findings"),
                "format_retries": b.get("format_retries"),
                "truncated_calls": b.get("truncated_calls"),
                "repetition_degenerate_calls": None,
                "structure_repairs_n": (int(b.get("controller_repairs_n") or 0) + int(b.get("client_repairs_n") or 0))
                    if b.get("controller_repairs_n") is not None or b.get("client_repairs_n") is not None else None,
                "protocol_violations": b.get("protocol_violations"),
                "verdict_validation_failed": b.get("verdict_validation_failed"),
                "synthesis_status": None,  # H1 has no independent natural_report_v3 synthesis
                "synthesis_elapsed_s": None,
                "synthesis_generated_tokens": None,
                "synthesis_truncated": None,
                "input_tokens": b.get("input_tokens"),
                "generated_tokens": b.get("generated_tokens"),
                "model_call_attempts": b.get("model_call_attempts"),
                "last_check_checks": [],  # filled below counts only? keep summary
                "last_check_checks_n": b.get("last_check_checks_n"),
                "last_check_unresolved": b.get("last_check_unresolved"),
                "last_check_called_n": b.get("last_check_called_n"),
                "adoption_summary": None,
                "two_local_same_region_support": None,
                "same_region_candidates": [],
                "local_measured": local_measure,
                "report": r.get("auto_deep_report"),
                "reasoning": b.get("reasoning"),
                "synthesis_text": None,
                "trace_path": r.get("auto_deep_trace"),
                "trace_loaded": False,
                "raw_record": r,
                "historical_iou_bbox": r.get("auto_deep_iou_bbox"),
                "historical_iou_mask": r.get("auto_deep_iou_mask"),
                "historical_localized": r.get("auto_deep_localized"),
                "historical_pred_bbox": r.get("auto_deep_pred_bbox"),
            }
        r2 = h2_pi.get(sid)
        if r2:
            g = (r2.get("groups") or {}).get("G_auto_deep") or {}
            b = h2_behavior.get(sid) or {}
            order = [normalize_tool(x) for x in (g.get("executed_order") or [])]
            local_raw = g.get("local")
            if local_raw is None:
                local_raw = g.get("local_manipulation")
            local_measure = any(t in ("trufor", "pim") for t in order)
            H2[sid] = {
                "sample_id": sid,
                "verdict": clean_verdict(g.get("verdict")),
                "local": clean_local(local_raw),
                "local_raw": local_raw,
                "suspicious_regions": g.get("suspicious_regions") or [],
                "executed_order": order,
                "first_tool": normalize_tool(g.get("first_tool") or ""),
                "expert_calls": int(g.get("expert_calls") or len(order)),
                "model_turns": int(g.get("model_turns") or 0),
                "elapsed_s": float(g.get("elapsed_s") or 0.0),
                "halting_reason": g.get("halting_reason"),
                "evidence_check_status": g.get("evidence_check_status"),
                "evidence_finding_kinds": {k: sum(1 for f in (b.get("evidence_check_findings") or [])
                                                  if f.get("kind") == k)
                                           for k in sorted({f.get("kind") for f in (b.get("evidence_check_findings") or []) if f.get("kind")})},
                "evidence_rows": b.get("evidence_check_findings"),
                "format_retries": int(g.get("format_retries") or 0),
                "truncated_calls": int(g.get("truncated_calls") or 0),
                "repetition_degenerate_calls": None,
                "structure_repairs_n": None,
                "protocol_violations": int(g.get("protocol_violations") or 0),
                "verdict_validation_failed": bool(g.get("verdict_validation_failed")),
                "synthesis_status": g.get("synthesis_status") if b.get("synthesis_independent_present") else None,
                "synthesis_elapsed_s": g.get("synthesis_elapsed_s"),
                "synthesis_generated_tokens": g.get("synthesis_generated_tokens"),
                "synthesis_truncated": g.get("synthesis_truncated"),
                "input_tokens": g.get("input_tokens"),
                "generated_tokens": g.get("generated_tokens"),
                "model_call_attempts": g.get("model_call_attempts"),
                "last_check_checks": g.get("last_check_checks") or [],
                "last_check_unresolved": g.get("last_check_unresolved"),
                "adoption_summary": g.get("candidate_adoption_audit_summary") or {},
                "two_local_same_region_support": b.get("two_local_same_region_support"),
                "same_region_candidates": [c for c in (b.get("candidate_adoption_audit_candidates") or [])
                                           if c.get("two_local_experts_same_region_support") is True],
                "local_measured": local_measure,
                "report": b.get("report"),
                "reasoning": b.get("reasoning"),
                "synthesis_text": b.get("synthesis"),
                "trace_path": g.get("trace_path"),
                "trace_loaded": False,
                "raw_record": g,
                "historical_iou_bbox": g.get("region_iou_bbox"),
                "historical_iou_mask": g.get("region_iou_mask"),
                "historical_localized": g.get("region_hit"),
                "historical_pred_bbox": g.get("region_pred_bbox"),
            }
    return H1, H2


def _precision_recall_f1(tp, fp, fn):
    p = tp / (tp + fp) if (tp + fp) else None
    r = tp / (tp + fn) if (tp + fn) else None
    f1 = (2 * p * r / (p + r)) if (p is not None and r is not None and (p + r) > 0) else (0.0 if (p is not None and r is not None) else None)
    return p, r, f1


def spatial_for(rec, sample, mask_cache):
    """Return {iou_bbox,iou_mask,hit,has_region,regions_n} for truth edited; None otherwise."""
    if sample.get("local_manipulation") != "Tampered":
        return None
    sid = sample["sample_id"]
    mask = mask_cache.get(sid)
    if mask is None:
        mask = mask_data(sample)
        mask_cache[sid] = mask
    regs = rec.get("suspicious_regions") or []
    if not regs or mask is None:
        return {"iou_bbox": 0.0, "iou_mask": 0.0, "hit": False,
                "has_region": bool(regs), "regions_n": len(regs)}
    ri = regions_iou(regs, mask)
    return {"iou_bbox": float(ri.get("iou_bbox") or 0.0),
            "iou_mask": float(ri.get("iou_mask") or 0.0),
            "hit": bool(ri.get("hit")), "has_region": True,
            "regions_n": len(regs)}


def compute_metrics(group: str, recs: dict, samples_by_id: dict, samples: list,
                    mask_cache: dict):
    n = len(samples)
    outcomes = Counter()
    real_n = fake_n = 0
    real_correct = real_fp = real_abstain = 0
    fake_detected = fake_missed_real = fake_abstain = 0
    l_correct = l_error = l_abstain = 0
    edited_n = unedited_n = 0
    tp = fp = tn = fn = 0
    ed_abstain = uned_abstain = 0
    both_correct = 0
    joint_matrix = Counter()
    measured_n = local_correct_measured = 0
    overall_measured_correct = None
    measured_overall_n = measured_overall_correct = 0
    # spatial
    all_bbox = all_mask = all_hit = 0.0
    tam_bbox = tam_mask = tam_hit = 0.0
    tam_n = 0
    unc_n = unc_with_region = 0
    unc_bbox = unc_mask = 0.0
    unedited_unc_with_region = 0
    per_edited_spatial = {}
    for s in samples:
        sid = s["sample_id"]
        r = recs[sid]
        oc = overall_status(r, s)
        lc = local_status(r, s)
        outcomes[oc] += 1
        is_real = s["label"] == "Real"
        if is_real:
            real_n += 1
            if oc == "correct":
                real_correct += 1
            elif oc == "error":
                real_fp += 1
            elif oc == "abstain":
                real_abstain += 1
        else:
            fake_n += 1
            if oc == "correct":
                fake_detected += 1
            elif oc == "error":
                fake_missed_real += 1
            elif oc == "abstain":
                fake_abstain += 1
        if lc == "correct":
            l_correct += 1
        elif lc == "error":
            l_error += 1
        else:
            l_abstain += 1
        if s["local_manipulation"] == "Tampered":
            edited_n += 1
            if r["local"] == "Tampered":
                tp += 1
            elif r["local"] == "Uncertain":
                ed_abstain += 1
            if lc == "correct":
                pass
        else:
            unedited_n += 1
            if r["local"] == "Tampered":
                fp += 1
            elif r["local"] == "Uncertain":
                uned_abstain += 1
        if oc == "correct" and lc == "correct":
            both_correct += 1
        joint_matrix[(oc, lc)] += 1
        if r.get("local_measured"):
            measured_n += 1
            if lc == "correct":
                local_correct_measured += 1
            measured_overall_n += 1
            if oc == "correct":
                measured_overall_correct += 1
        sp = spatial_for(r, s, mask_cache)
        r["_spatial"] = sp
        if sp is not None:
            all_bbox += sp["iou_bbox"]; all_mask += sp["iou_mask"]; all_hit += int(sp["hit"])
            if r["local"] == "Tampered":
                tam_bbox += sp["iou_bbox"]; tam_mask += sp["iou_mask"]; tam_hit += int(sp["hit"]); tam_n += 1
            elif r["local"] == "Uncertain":
                unc_n += 1
                if sp["has_region"]:
                    unc_with_region += 1
                unc_bbox += sp["iou_bbox"]; unc_mask += sp["iou_mask"]
        elif s["local_manipulation"] != "Tampered" and r["local"] == "Uncertain" and r.get("suspicious_regions"):
            unedited_unc_with_region += 1
        if s["local_manipulation"] == "Tampered":
            per_edited_spatial[sid] = {"local": r["local"], **(sp or {})}
    # metrics
    acc = outcomes["correct"] / n if n else None
    error_rate = outcomes["error"] / n if n else None
    abstain_rate = outcomes["abstain"] / n if n else None
    det_n = outcomes["correct"] + outcomes["error"]
    determined_acc = outcomes["correct"] / det_n if det_n else None
    o_tp = fake_detected
    o_fp = real_fp
    o_fn = fake_n - fake_detected
    prec, rec, f1 = _precision_recall_f1(o_tp, o_fp, o_fn)
    ba = None
    if real_n and fake_n:
        ba = ((o_tp / fake_n) + (real_correct / real_n)) / 2.0
    # local TP/FP/FN (FN denominator includes edited abstain/wrong to match §14.142/§14.165 PRF)
    local_fn_total = edited_n - tp
    overall = {
        "n": n, "correct": outcomes["correct"], "error": outcomes["error"],
        "abstain": outcomes["abstain"],
        "accuracy": rnd(acc), "error_rate": rnd(error_rate),
        "abstain_rate": rnd(abstain_rate),
        "non_abstain_n": det_n, "non_abstain_accuracy": rnd(determined_acc),
        "real_n": real_n, "real_correct": real_correct, "real_false_positive": real_fp,
        "real_false_positive_rate": rnd(real_fp / real_n) if real_n else None,
        "real_abstain": real_abstain,
        "fake_n": fake_n, "fake_detected": fake_detected,
        "fake_missed_to_real": fake_missed_real,
        "fake_missed_rate": rnd(fake_missed_real / fake_n) if fake_n else None,
        "fake_abstain": fake_abstain,
        "precision": rnd(prec), "recall": rnd(rec), "f1": rnd(f1),
        "balanced_accuracy": rnd(ba),
        "tpr": rnd(o_tp / fake_n) if fake_n else None,
        "tnr": rnd(real_correct / real_n) if real_n else None,
    }
    lprec, lrec, lf1 = _precision_recall_f1(tp, fp, local_fn_total)
    local = {
        "n": n, "correct": l_correct, "error": l_error, "abstain": l_abstain,
        "accuracy": rnd(l_correct / n) if n else None,
        "error_rate": rnd(l_error / n) if n else None,
        "abstain_rate": rnd(l_abstain / n) if n else None,
        "edited_n": edited_n, "unedited_n": unedited_n,
        "local_tp": tp, "local_fn": local_fn_total, "local_fp": fp, "local_tn": tn,
        "edited_detected": tp,
        "edited_detection_rate": rnd(tp / edited_n) if edited_n else None,
        "local_false_positive": fp,
        "local_false_positive_rate": rnd(fp / unedited_n) if unedited_n else None,
        "edited_abstain": ed_abstain,
        "edited_abstain_rate": rnd(ed_abstain / edited_n) if edited_n else None,
        "unedited_abstain": uned_abstain,
        "unedited_abstain_rate": rnd(uned_abstain / unedited_n) if unedited_n else None,
        "precision": rnd(lprec), "recall": rnd(lrec), "f1": rnd(lf1),
        "balanced_accuracy": rnd(((tp / edited_n) + ((unedited_n - uned_abstain - fp) / unedited_n)) / 2.0) if edited_n and unedited_n else None,
        "local_measure_coverage_n": measured_n,
        "local_measure_coverage": rnd(measured_n / n) if n else None,
        "local_correct_among_measured": local_correct_measured,
        "local_accuracy_among_measured": rnd(local_correct_measured / measured_n) if measured_n else None,
    }
    joint = {
        "both_correct": both_correct,
        "both_correct_rate": rnd(both_correct / n) if n else None,
        "overall_correct_local_not_correct": sum(v for k, v in joint_matrix.items()
                                                 if k[0] == "correct" and k[1] != "correct"),
        "overall_not_correct_local_correct": sum(v for k, v in joint_matrix.items()
                                                 if k[0] != "correct" and k[1] == "correct"),
        "both_not_correct": sum(v for k, v in joint_matrix.items()
                                if k[0] != "correct" and k[1] != "correct"),
        "both_abstain": joint_matrix.get(("abstain", "abstain"), 0),
        "overall_abstain_local_correct": joint_matrix.get(("abstain", "correct"), 0),
        "overall_correct_local_abstain": joint_matrix.get(("correct", "abstain"), 0),
        "overall_abstain_local_error": joint_matrix.get(("abstain", "error"), 0),
        "overall_error_local_abstain": joint_matrix.get(("error", "abstain"), 0),
        "overall_abstain_local_not_correct": sum(v for k, v in joint_matrix.items()
                                                  if k[0] == "abstain" and k[1] != "correct"),
        "local_abstain_total": joint_matrix.get(("correct", "abstain"), 0)
                               + joint_matrix.get(("error", "abstain"), 0)
                               + joint_matrix.get(("abstain", "abstain"), 0),
        "overall_abstain_total": sum(v for k, v in joint_matrix.items() if k[0] == "abstain"),
        "matrix": {f"overall_{k[0]}__local_{k[1]}": v for k, v in sorted(joint_matrix.items())},
    }
    spatial = {
        "edited_n": edited_n,
        "all_edited_iou_bbox": rnd(all_bbox / edited_n) if edited_n else None,
        "all_edited_iou_mask": rnd(all_mask / edited_n) if edited_n else None,
        "all_edited_bbox_hit_rate": rnd(all_hit / edited_n) if edited_n else None,
        "true_tampered_n": tam_n,
        "true_tampered_iou_bbox": rnd(tam_bbox / tam_n) if tam_n else None,
        "true_tampered_iou_mask": rnd(tam_mask / tam_n) if tam_n else None,
        "true_tampered_bbox_hit_rate": rnd(tam_hit / tam_n) if tam_n else None,
        "uncertain_retained_edited_n": unc_n,
        "uncertain_retained_with_region_n": unc_with_region,
        "uncertain_retained_iou_bbox": rnd(unc_bbox / unc_n) if unc_n else None,
        "uncertain_retained_iou_mask": rnd(unc_mask / unc_n) if unc_n else None,
        "unedited_uncertain_with_retained_regions_n": unedited_unc_with_region,
        "per_edited_sample": per_edited_spatial,
    }

    def subset(ids):
        sub = [s for s in samples if s["sample_id"] in ids]
        if not sub:
            return None
        cnt = Counter()
        rt = ft = rtp = rfp = red = runed = 0
        for s in sub:
            r = recs[s["sample_id"]]
            oc = overall_status(r, s); lc = local_status(r, s)
            cnt[(oc, lc)] += 1
            rt += int(oc == "correct"); ft += int(lc == "correct")
            if s["local_manipulation"] == "Tampered":
                red += 1; rtp += int(r["local"] == "Tampered")
            else:
                runed += 1; rfp += int(r["local"] == "Tampered")
        # spatial subset on edited within subset
        ed_sids = [s["sample_id"] for s in sub if s["local_manipulation"] == "Tampered"]
        bb = [recs[sid]["_spatial"]["iou_bbox"] for sid in ed_sids if recs[sid].get("_spatial")]
        mm = [recs[sid]["_spatial"]["iou_mask"] for sid in ed_sids if recs[sid].get("_spatial")]
        hh = [recs[sid]["_spatial"]["hit"] for sid in ed_sids if recs[sid].get("_spatial")]
        return {
            "n": len(sub),
            "overall_correct": rt, "overall_accuracy": rnd(rt / len(sub)),
            "overall_abstain": sum(v for k, v in cnt.items() if k[0] == "abstain"),
            "local_correct": ft, "local_accuracy": rnd(ft / len(sub)),
            "joint_correct": sum(v for k, v in cnt.items() if k == ("correct", "correct")),
            "local_tp": rtp, "edited_n": red,
            "local_detection_rate": rnd(rtp / red) if red else None,
            "local_fp": rfp, "unedited_n": runed,
            "local_fp_rate": rnd(rfp / runed) if runed else None,
            "local_abstain": sum(v for k, v in cnt.items() if k[1] == "abstain"),
            "edited_abstain": sum(1 for s in sub if s["local_manipulation"] == "Tampered" and recs[s["sample_id"]]["local"] == "Uncertain"),
            "unedited_abstain": sum(1 for s in sub if s["local_manipulation"] != "Tampered" and recs[s["sample_id"]]["local"] == "Uncertain"),
            "iou_bbox": rnd(sum(bb) / len(bb)) if bb else None,
            "iou_mask": rnd(sum(mm) / len(mm)) if mm else None,
            "bbox_hit_rate": rnd(sum(hh) / len(hh)) if hh else None,
        }
    subsets = {}
    for ds in DATASETS:
        ids = {s["sample_id"] for s in samples if s.get("dataset") == ds}
        subsets[ds] = subset(ids)
    for cat, label in CATEGORIES:
        ids = {s["sample_id"] for s in samples if category_of(s) == cat}
        subsets[cat] = subset(ids)
    return {"group": group, "n": n, "overall": overall, "local": local,
            "joint": joint, "spatial": spatial, "subsets": subsets}


def behavior_metrics(group: str, recs: dict, samples_by_id: dict, samples: list,
                     h2_pi: dict | None = None):
    n = len(samples)
    tool_counts = Counter()
    first_counts = Counter()
    exact_calls = Counter()
    distinct_experts = Counter()
    order_patterns = Counter()
    turns_dist = Counter()
    turns = []
    calls = []
    elapsed = []
    pim_first = 0
    pim_total = 0
    pim_after_other = 0
    pim_after_trufor = 0
    pim_positions = Counter()
    lc_samples = lc_checks = lc_called_checks = 0
    lc_kind_counts = Counter()
    lc_after_counts = Counter()
    lc_called_tools = Counter()
    lc_followup_samples = 0
    lc_called_records = 0
    lc_unresolved = 0
    fmt_retry_samples = 0; fmt_retry_total = 0
    trunc_samples = 0; trunc_total = 0
    rep_samples = 0; rep_total = 0
    repair_samples = 0; repair_total = 0
    evidence_counts = Counter()
    evidence_kinds = Counter()
    evidence_rows_total = 0
    vvf_n = 0
    halting_counts = Counter()
    budget_exhausted_n = 0
    synthesis_counts = Counter()
    synthesis_completed_n = 0
    synthesis_generated_tokens = []
    synthesis_elapsed = []
    synthesis_truncated_n = 0
    adoption = {
        "available": False,
        "all_samples_strong_candidate_count": 0,
        "all_samples_strong_adopted_as_tampered": 0,
        "all_samples_strong_not_adopted": 0,
        "truth_tampered_n": 60,
        "truth_tampered_local_measured_n": 0,
        "truth_tampered_adopted_tampered_n": 0,
        "truth_tampered_measured_not_adopted_n": 0,
        "truth_tampered_strong_present_n": 0,
        "truth_tampered_strong_not_adopted_n": 0,
        "truth_tampered_strong_not_adopted_samples": [],
        "truth_tampered_measured_not_adopted_samples": [],
        "truth_tampered_measured_not_adopted_no_strong_samples": [],
        "two_local_same_region_support_samples": [],
        "strong_not_adopted_total_candidates_all": 0,
        "strong_not_adopted_not_discussed_total": 0,
        "strong_not_adopted_exclusion_basis_only_total": 0,
        "strong_not_adopted_specific_rule_hit_total": 0,
        "strong_not_adopted_other_reference_total": 0,
    }
    call_outcomes = {}
    pim_called_ids = []
    pim_not_called_ids = []
    pim_review_after_other_true = 0
    pim_pre_to_post_verdict_changed = 0
    pim_pre_to_post_local_changed = 0
    pim_pre_to_post_local_changed_samples = []
    total_expert_calls = 0
    local_measure_samples = 0
    for s in samples:
        sid = s["sample_id"]
        r = recs[sid]
        order = list(r.get("executed_order") or [])
        for t in order:
            tool_counts[t] += 1
        first_counts[r.get("first_tool") or (order[0] if order else "none")] += 1
        exact_calls[len(order)] += 1
        distinct_experts[len(set(order))] += 1
        order_patterns["→".join(order) or "none"] += 1
        mc = int(r.get("expert_calls") or len(order))
        total_expert_calls += mc
        calls.append(mc)
        mt = int(r.get("model_turns") or 0)
        turns.append(mt); turns_dist[mt] += 1
        elapsed.append(float(r.get("elapsed_s") or 0.0))
        if "trufor" in order or "pim" in order:
            local_measure_samples += 1
        if "pim" in order:
            pim_total += 1; pim_called_ids.append(sid)
            pos = order.index("pim") + 1
            pim_positions[pos] += 1
            if pos == 1:
                pim_first += 1
            else:
                pim_after_other += 1
            if "trufor" in order[:order.index("pim")]:
                pim_after_trufor += 1
        else:
            pim_not_called_ids.append(sid)
        # last check
        checks = r.get("last_check_checks")
        if group == "H1":
            lcn = int(r.get("last_check_checks_n") or 0)
            lc_called_n = int(r.get("last_check_called_n") or 0)
            if lcn:
                lc_samples += 1; lc_checks += lcn
            lc_called_checks += lc_called_n
            lc_called_records += lc_called_n
            if lcn and lc_called_n:
                lc_followup_samples += 1
            lc_unresolved += int(r.get("last_check_unresolved") is True)
        else:
            checks = checks or []
            if checks:
                lc_samples += 1
                lc_checks += len(checks)
                sample_has_follow = False
                for ch in checks:
                    lc_after_counts[str(ch.get("after_check"))] += 1
                    lc_kind_counts[str(ch.get("kind"))] += 1
                    ct = ch.get("called_tool")
                    if ct:
                        lc_called_tools[str(ct)] += 1
                        lc_called_records += 1
                        sample_has_follow = True
                    if str(ch.get("after_check")) == "called":
                        lc_called_checks += 1
                        sample_has_follow = True
                if sample_has_follow:
                    lc_followup_samples += 1
            if r.get("last_check_unresolved") is True:
                lc_unresolved += 1
        # format
        fr = r.get("format_retries")
        if fr is not None:
            fmt_retry_total += int(fr); fmt_retry_samples += int(int(fr) > 0)
        tc = r.get("truncated_calls")
        if tc is not None:
            trunc_total += int(tc); trunc_samples += int(int(tc) > 0)
        rp = r.get("repetition_degenerate_calls")
        if rp is not None:
            rep_total += int(rp); rep_samples += int(int(rp) > 0)
        sr = r.get("structure_repairs_n")
        if sr is not None:
            repair_total += int(sr); repair_samples += int(int(sr) > 0)
        evidence_counts[str(r.get("evidence_check_status"))] += 1
        if r.get("evidence_check_status") != "pass":
            evidence_rows_total += len(r.get("evidence_rows") or []) if isinstance(r.get("evidence_rows"), list) else 0
        for k, v in (r.get("evidence_finding_kinds") or {}).items():
            evidence_kinds[str(k)] += int(v)
        if r.get("verdict_validation_failed") is True:
            vvf_n += 1
        halting_counts[str(r.get("halting_reason"))] += 1
        if r.get("halting_reason") == "budget_exhausted":
            budget_exhausted_n += 1
        ss = r.get("synthesis_status")
        synthesis_counts[str(ss)] += 1
        if ss == "completed":
            synthesis_completed_n += 1
        if r.get("synthesis_generated_tokens") is not None:
            synthesis_generated_tokens.append(int(r["synthesis_generated_tokens"]))
        if r.get("synthesis_elapsed_s") is not None:
            synthesis_elapsed.append(float(r["synthesis_elapsed_s"]))
        if r.get("synthesis_truncated") is True:
            synthesis_truncated_n += 1
        # adoption
        ad = r.get("adoption_summary") or {}
        if ad:
            adoption["available"] = True
            adoption["all_samples_strong_candidate_count"] += int(ad.get("strong_candidate_count") or 0)
            adoption["all_samples_strong_adopted_as_tampered"] += int(ad.get("strong_candidates_adopted_as_tampered") or 0)
            adoption["all_samples_strong_not_adopted"] += int(ad.get("strong_candidates_not_adopted") or 0)
            adoption["strong_not_adopted_not_discussed_total"] += int(ad.get("strong_not_adopted_not_discussed") or 0)
            adoption["strong_not_adopted_exclusion_basis_only_total"] += int(ad.get("strong_not_adopted_exclusion_basis_only") or 0)
            adoption["strong_not_adopted_specific_rule_hit_total"] += int(ad.get("strong_not_adopted_specific_rule_hit") or 0)
            adoption["strong_not_adopted_other_reference_total"] += int(ad.get("strong_not_adopted_other_reference") or 0)
        if s["local_manipulation"] == "Tampered":
            measured = bool(r.get("local_measured")) or bool(ad.get("local_capability_measured"))
            adopted = r.get("local") == "Tampered"
            if measured:
                adoption["truth_tampered_local_measured_n"] += 1
                if adopted:
                    adoption["truth_tampered_adopted_tampered_n"] += 1
                else:
                    adoption["truth_tampered_measured_not_adopted_n"] += 1
                    adoption["truth_tampered_measured_not_adopted_samples"].append(sid)
                    if ad and int(ad.get("strong_candidate_count") or 0) == 0:
                        adoption["truth_tampered_measured_not_adopted_no_strong_samples"].append(sid)
            if ad and int(ad.get("strong_candidate_count") or 0) > 0:
                adoption["truth_tampered_strong_present_n"] += 1
                if int(ad.get("strong_candidates_not_adopted") or 0) > 0:
                    adoption["truth_tampered_strong_not_adopted_n"] += 1
                    adoption["truth_tampered_strong_not_adopted_samples"].append(sid)
        if r.get("two_local_same_region_support") is True:
            adoption["two_local_same_region_support_samples"].append(sid)
        if group == "H2":
            raw = r.get("raw_record") or {}
            if raw.get("pim_review_after_other") is True:
                pim_review_after_other_true += 1
            if raw.get("pim_pre_to_post_verdict_changed") is True:
                pim_pre_to_post_verdict_changed += 1
            if raw.get("pim_pre_to_post_local_changed") is True:
                pim_pre_to_post_local_changed += 1
                pim_pre_to_post_local_changed_samples.append(sid)
        call_outcomes.setdefault(len(order), {
            "n": 0, "overall_correct": 0, "local_correct": 0,
            "both_correct": 0, "overall_abstain": 0, "truth_edited_n": 0,
            "edited_detected": 0, "truth_unedited_n": 0, "unedited_fp": 0,
            "elapsed_sum_s": 0.0,
        })
        co = call_outcomes[len(order)]
        co["n"] += 1
        oc = overall_status(r, s); lc = local_status(r, s)
        co["overall_correct"] += int(oc == "correct")
        co["local_correct"] += int(lc == "correct")
        co["both_correct"] += int(oc == "correct" and lc == "correct")
        co["overall_abstain"] += int(oc == "abstain")
        co["elapsed_sum_s"] += float(r.get("elapsed_s") or 0.0)
        if s["local_manipulation"] == "Tampered":
            co["truth_edited_n"] += 1
            co["edited_detected"] += int(r["local"] == "Tampered")
        else:
            co["truth_unedited_n"] += 1
            co["unedited_fp"] += int(r["local"] == "Tampered")
    for k, co in call_outcomes.items():
        co["overall_accuracy"] = rnd(co["overall_correct"] / co["n"]) if co["n"] else None
        co["local_accuracy"] = rnd(co["local_correct"] / co["n"]) if co["n"] else None
        co["both_correct_rate"] = rnd(co["both_correct"] / co["n"]) if co["n"] else None
        co["edited_detection_rate"] = rnd(co["edited_detected"] / co["truth_edited_n"]) if co["truth_edited_n"] else None
        co["unedited_fp_rate"] = rnd(co["unedited_fp"] / co["truth_unedited_n"]) if co["truth_unedited_n"] else None
        co["elapsed_mean_s"] = rnd(co["elapsed_sum_s"] / co["n"]) if co["n"] else None

    def subset_outcomes(ids):
        if not ids:
            return {"n": 0}
        out = Counter()
        return out

    def pim_subset(ids):
        oc = Counter(); lc = Counter(); truth_ed = truth_un = det = fp = 0
        for sid in ids:
            s = samples_by_id[sid]; r = recs[sid]
            o = overall_status(r, s); l = local_status(r, s)
            oc[o] += 1; lc[l] += 1
            if s["local_manipulation"] == "Tampered":
                truth_ed += 1; det += int(r["local"] == "Tampered")
            else:
                truth_un += 1; fp += int(r["local"] == "Tampered")
        return {"n": len(ids), "overall_correct": oc["correct"],
                "overall_accuracy": rnd(oc["correct"] / len(ids)) if ids else None,
                "overall_abstain": oc["abstain"],
                "local_correct": lc["correct"],
                "local_accuracy": rnd(lc["correct"] / len(ids)) if ids else None,
                "truth_edited_n": truth_ed, "edited_detected": det,
                "edited_detection_rate": rnd(det / truth_ed) if truth_ed else None,
                "truth_unedited_n": truth_un, "unedited_fp": fp,
                "unedited_fp_rate": rnd(fp / truth_un) if truth_un else None}

    if not adoption["available"]:
        for k in ("all_samples_strong_candidate_count", "all_samples_strong_adopted_as_tampered",
                  "all_samples_strong_not_adopted", "truth_tampered_strong_present_n",
                  "truth_tampered_strong_not_adopted_n",
                  "strong_not_adopted_not_discussed_total",
                  "strong_not_adopted_exclusion_basis_only_total",
                  "strong_not_adopted_specific_rule_hit_total",
                  "strong_not_adopted_other_reference_total"):
            adoption[k] = None
        adoption["truth_tampered_strong_not_adopted_samples"] = None
        adoption["truth_tampered_measured_not_adopted_no_strong_samples"] = None
        adoption["strong_note"] = "H1 §14.112 导出无 candidate_adoption_audit 强候选字段(N/A)"
    else:
        adoption["strong_note"] = None
    # evidence kinds from rows list fallback
    if not any(evidence_kinds.values()):
        for s in samples:
            r = recs[s["sample_id"]]
            rows = r.get("evidence_rows")
            if isinstance(rows, list):
                for row in rows:
                    if isinstance(row, dict) and row.get("kind"):
                        evidence_kinds[str(row["kind"])] += 1
    post_feedback_calls = lc_called_records
    proactive_calls = max(0, total_expert_calls - post_feedback_calls)
    return {
        "group": group, "n": n,
        "tool_calls": dict(tool_counts),
        "total_expert_calls": total_expert_calls,
        "mean_expert_calls": rnd(total_expert_calls / n) if n else None,
        "first_tool_counts": dict(first_counts),
        "call_count_distribution": {str(k): v for k, v in sorted(exact_calls.items())},
        "distinct_expert_count_distribution": {str(k): v for k, v in sorted(distinct_experts.items())},
        "order_patterns": dict(order_patterns.most_common()),
        "model_turns_total": sum(turns),
        "model_turns_mean": rnd(sum(turns) / n) if n else None,
        "model_turns_p50": statistics.median(turns) if turns else None,
        "model_turns_p95": sorted(turns)[min(len(turns) - 1, int(0.95 * (len(turns) - 1)))] if turns else None,
        "model_turns_max": max(turns) if turns else None,
        "model_turns_distribution": {str(k): v for k, v in sorted(turns_dist.items())},
        "elapsed_mean_s": rnd(sum(elapsed) / n) if n else None,
        "elapsed_sum_s": rnd(sum(elapsed)),
        "local_measure_samples_n": local_measure_samples,
        "local_measure_coverage": rnd(local_measure_samples / n) if n else None,
        "pim": {
            "total_calls": pim_total, "first_n": pim_first,
            "after_other_n": pim_after_other,
            "after_trufor_n": pim_after_trufor,
            "position_counts": {str(k): v for k, v in sorted(pim_positions.items())},
            "called_samples": pim_subset(pim_called_ids),
            "not_called_samples": pim_subset(pim_not_called_ids),
            "review_after_other_h2_field_n": pim_review_after_other_true if group == "H2" else None,
            "pre_to_post_verdict_changed_h2_field_n": pim_pre_to_post_verdict_changed if group == "H2" else None,
            "pre_to_post_local_changed_h2_field_n": pim_pre_to_post_local_changed if group == "H2" else None,
            "pre_to_post_local_changed_samples": pim_pre_to_post_local_changed_samples if group == "H2" else None,
        },
        "last_check": {
            "triggered_samples_n": lc_samples if group != "H1" else lc_samples,
            "total_checks": lc_checks,
            "called_checks_n": lc_called_checks,
            "after_check_counts": dict(lc_after_counts),
            "kind_counts": dict(lc_kind_counts),
            "called_tool_counts": dict(lc_called_tools),
            "followup_samples_n": lc_followup_samples,
            "post_feedback_calls_n": post_feedback_calls,
            "proactive_calls_n": proactive_calls,
            "post_feedback_call_share": rnd(post_feedback_calls / total_expert_calls) if total_expert_calls else None,
            "proactive_call_share": rnd(proactive_calls / total_expert_calls) if total_expert_calls else None,
            "unresolved_n": lc_unresolved,
            "note": "H1 old schema only exposes last_check counts (checks_n/called_n); tools/after_check distribution N/A for H1." if group == "H1" else None,
        },
        "format": {
            "format_retry_samples": fmt_retry_samples, "format_retry_total": fmt_retry_total,
            "truncated_samples": trunc_samples, "truncated_calls_total": trunc_total,
            "repetition_degenerate_samples": rep_samples,
            "repetition_degenerate_calls_total": rep_total if any(r.get("repetition_degenerate_calls") is not None for r in recs.values()) else None,
            "structure_repairs_total": repair_total if any(r.get("structure_repairs_n") is not None for r in recs.values()) else None,
            "structure_repair_samples": repair_samples,
            "note": "H2 per-image export lacks repetition/structure-repair breakdown (N/A); H1 old export lacks independent synthesis/format diagnosis breakdown where None.",
        },
        "evidence_check": {
            "status_counts": dict(evidence_counts),
            "failed_sessions": sum(v for k, v in evidence_counts.items() if k in ("failed", "fail")),
            "nonpass_sessions": sum(v for k, v in evidence_counts.items() if k != "pass"),
            "finding_kind_counts": dict(evidence_kinds),
            "label_report_conflict_n": int(evidence_kinds.get("label_report_conflict", 0)),
            "finding_rows_nonpass_n": evidence_rows_total,
        },
        "verdict_validation_failed_n": vvf_n,
        "halting_reason_counts": dict(halting_counts),
        "budget_exhausted_n": budget_exhausted_n,
        "synthesis": {
            "available": group != "H1",
            "status_counts": dict(synthesis_counts) if group != "H1" else None,
            "completed_n": synthesis_completed_n if group != "H1" else None,
            "completed_rate": rnd(synthesis_completed_n / n) if group != "H1" and n else None,
            "generated_tokens_mean": rnd(sum(synthesis_generated_tokens) / len(synthesis_generated_tokens)) if synthesis_generated_tokens else None,
            "generated_tokens_sum": sum(synthesis_generated_tokens) if synthesis_generated_tokens else None,
            "elapsed_total_s": rnd(sum(synthesis_elapsed)) if synthesis_elapsed else None,
            "truncated_n": synthesis_truncated_n if group != "H1" else None,
        },
        "adoption": adoption,
        "call_count_outcomes": {str(k): v for k, v in sorted(call_outcomes.items())},
    }


def mcnemar_exact(b: int, c: int):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(0, k + 1)) / (2 ** n)
    return min(1.0, 2.0 * tail)


def paired_bootstrap(old_vec, new_vec, n_boot=BOOT_N, seed=SEED):
    n = len(old_vec)
    if n == 0:
        return None
    rng = random.Random(seed)
    diffs = []
    for _ in range(n_boot):
        s_old = s_new = 0
        for _j in range(n):
            idx = rng.randrange(n)
            s_old += old_vec[idx]
            s_new += new_vec[idx]
        diffs.append((s_new - s_old) / n)
    diffs.sort()
    lo = diffs[max(0, int(0.025 * len(diffs)))]
    hi = diffs[min(len(diffs) - 1, int(0.975 * len(diffs)))]
    return {"delta": rnd(sum(new_vec) / n - sum(old_vec) / n),
            "ci95_low": rnd(lo), "ci95_high": rnd(hi), "n_boot": n_boot,
            "resampling": "paired sample-level bootstrap, seed 20261221"}


def _bboxes_sig(rec):
    return tuple(tuple(b.get("bbox") if isinstance(b, dict) else b)
                 for b in (rec.get("suspicious_regions") or []))


def _correct_vec(recs, samples, dim):
    out = []
    for s in samples:
        r = recs[s["sample_id"]]
        if dim == "overall":
            out.append(1 if overall_status(r, s) == "correct" else 0)
        elif dim == "local":
            out.append(1 if local_status(r, s) == "correct" else 0)
        else:
            out.append(1 if (overall_status(r, s) == "correct" and
                             local_status(r, s) == "correct") else 0)
    return out


def paired_analysis(old_name, new_name, old_recs, new_recs, samples, samples_by_id,
                    mask_cache):
    res = {"pair": f"{old_name}_vs_{new_name}", "old": old_name, "new": new_name,
           "n": len(samples), "dimensions": {}}
    for dim in ("overall", "local", "joint"):
        ov = _correct_vec(old_recs, samples, dim)
        nv = _correct_vec(new_recs, samples, dim)
        b = sum(1 for o, n in zip(ov, nv) if o == 1 and n == 0)
        c = sum(1 for o, n in zip(ov, nv) if o == 0 and n == 1)
        res["dimensions"][dim] = {
            "old_correct": sum(ov), "new_correct": sum(nv),
            "old_accuracy": rnd(sum(ov) / len(ov)),
            "new_accuracy": rnd(sum(nv) / len(nv)),
            "delta": rnd((sum(nv) - sum(ov)) / len(ov)),
            "both_correct": sum(1 for o, n in zip(ov, nv) if o and n),
            "both_not_correct": sum(1 for o, n in zip(ov, nv) if not o and not n),
            "old_correct_new_not_correct": b,
            "old_not_correct_new_correct": c,
            "mcnemar_exact_p": rnd(mcnemar_exact(b, c), 6),
            "bootstrap": paired_bootstrap(ov, nv),
        }
    # overall 3x3 and local 3x3 transition matrices
    trans = {}
    for dim in ("overall", "local"):
        mat = Counter()
        for s in samples:
            sid = s["sample_id"]
            fo = overall_status if dim == "overall" else local_status
            so = fo(old_recs[sid], s); sn = fo(new_recs[sid], s)
            mat[(so, sn)] += 1
        trans[dim] = {f"{a}->{b}": v for (a, b), v in sorted(mat.items())}
    res["transition_matrices"] = trans
    # label/bbox/local/overall changed
    ov_trans = trans["overall"]; lv_trans = trans["local"]
    label_changed = []
    local_changed = []
    bbox_changed = []
    for s in samples:
        sid = s["sample_id"]
        ro, rn = old_recs[sid], new_recs[sid]
        if ro.get("verdict") != rn.get("verdict"):
            label_changed.append(sid)
        if ro.get("local") != rn.get("local"):
            local_changed.append(sid)
        if _bboxes_sig(ro) != _bboxes_sig(rn):
            bbox_changed.append(sid)
    # spatial paired summary on edited
    old_bb = []; new_bb = []; old_hit = []; new_hit = []
    for s in samples:
        if s["local_manipulation"] != "Tampered":
            continue
        sid = s["sample_id"]
        spo = spatial_for(old_recs[sid], s, mask_cache)
        spn = spatial_for(new_recs[sid], s, mask_cache)
        old_bb.append(spo["iou_bbox"] if spo else 0.0)
        new_bb.append(spn["iou_bbox"] if spn else 0.0)
        old_hit.append(1 if spo and spo["hit"] else 0)
        new_hit.append(1 if spn and spn["hit"] else 0)
    res["changed_counts"] = {
        "overall_label_changed_n": len(label_changed),
        "local_label_changed_n": len(local_changed),
        "bbox_changed_n": len(bbox_changed),
        "overall_correct_to_error": ov_trans.get("correct->error", 0),
        "overall_correct_to_abstain": ov_trans.get("correct->abstain", 0),
        "overall_error_to_correct": ov_trans.get("error->correct", 0),
        "overall_error_to_abstain": ov_trans.get("error->abstain", 0),
        "overall_abstain_to_correct": ov_trans.get("abstain->correct", 0),
        "overall_abstain_to_error": ov_trans.get("abstain->error", 0),
        "local_correct_to_error": lv_trans.get("correct->error", 0),
        "local_correct_to_abstain": lv_trans.get("correct->abstain", 0),
        "local_error_to_correct": lv_trans.get("error->correct", 0),
        "local_error_to_abstain": lv_trans.get("error->abstain", 0),
        "local_abstain_to_correct": lv_trans.get("abstain->correct", 0),
        "local_abstain_to_error": lv_trans.get("abstain->error", 0),
    }
    res["spatial_edited60"] = {
        "old_iou_bbox": rnd(sum(old_bb) / 60), "new_iou_bbox": rnd(sum(new_bb) / 60),
        "bbox_iou_bootstrap": paired_bootstrap(old_bb, new_bb, 2000, SEED),
        "old_hit_rate": rnd(sum(old_hit) / 60), "new_hit_rate": rnd(sum(new_hit) / 60),
        "hit_delta": rnd((sum(new_hit) - sum(old_hit)) / 60),
        "hit_mcnemar_p": rnd(mcnemar_exact(sum(1 for o, n in zip(old_hit, new_hit) if o and not n),
                                          sum(1 for o, n in zip(old_hit, new_hit) if not o and n)), 6),
    }
    # sample-level change classification list (all samples with any change or correctness status change)
    samples_changes = []
    for s in samples:
        sid = s["sample_id"]
        ro, rn = old_recs[sid], new_recs[sid]
        oo, no = overall_status(ro, s), overall_status(rn, s)
        ol, nl = local_status(ro, s), local_status(rn, s)
        if (oo, no, ol, nl) == ("correct", "correct", "correct", "correct") and not (
                ro.get("verdict") != rn.get("verdict") or
                ro.get("local") != rn.get("local") or
                _bboxes_sig(ro) != _bboxes_sig(rn)):
            continue
        # paired change class
        if oo == "correct" and no == "error":
            oc_cls = "correct_to_error"
        elif oo == "correct" and no == "abstain":
            oc_cls = "correct_to_abstain"
        elif oo == "error" and no == "correct":
            oc_cls = "error_to_correct"
        elif oo == "abstain" and no == "correct":
            oc_cls = "abstain_to_correct"
        elif oo == "error" and no == "abstain":
            oc_cls = "error_to_abstain"
        elif oo == "abstain" and no == "error":
            oc_cls = "abstain_to_error"
        elif oo == no:
            oc_cls = "unchanged_" + oo
        else:
            oc_cls = f"{oo}_to_{no}"
        if ol == "correct" and nl == "error":
            lc_cls = "correct_to_error"
        elif ol == "correct" and nl == "abstain":
            lc_cls = "correct_to_abstain"
        elif ol == "error" and nl == "correct":
            lc_cls = "error_to_correct"
        elif ol == "abstain" and nl == "correct":
            lc_cls = "abstain_to_correct"
        elif ol == "error" and nl == "abstain":
            lc_cls = "error_to_abstain"
        elif ol == "abstain" and nl == "error":
            lc_cls = "abstain_to_error"
        elif ol == nl:
            lc_cls = "unchanged_" + ol
        else:
            lc_cls = f"{ol}_to_{nl}"
        spo = spatial_for(ro, s, mask_cache)
        spn = spatial_for(rn, s, mask_cache)
        samples_changes.append({
            "sample_id": sid, "dataset": s.get("dataset"),
            "category": category_of(s), "truth_overall": s.get("label"),
            "truth_local": s.get("local_manipulation"),
            "old_verdict": ro.get("verdict"), "new_verdict": rn.get("verdict"),
            "old_local": ro.get("local"), "new_local": rn.get("local"),
            "old_overall_status": oo, "new_overall_status": no,
            "old_local_status": ol, "new_local_status": nl,
            "overall_change_class": oc_cls, "local_change_class": lc_cls,
            "old_order": ro.get("executed_order"), "new_order": rn.get("executed_order"),
            "old_bboxes": [list(b) for b in _bboxes_sig(ro)],
            "new_bboxes": [list(b) for b in _bboxes_sig(rn)],
            "old_iou_bbox": spo["iou_bbox"] if spo else None,
            "new_iou_bbox": spn["iou_bbox"] if spn else None,
            "old_elapsed_s": ro.get("elapsed_s"), "new_elapsed_s": rn.get("elapsed_s"),
            "old_report": (ro.get("report") or "")[:500],
            "new_report": (rn.get("report") or "")[:500],
        })
    res["sample_changes_n"] = len(samples_changes)
    res["sample_changes"] = samples_changes
    res["change_class_counts"] = {
        "overall": dict(Counter(x["overall_change_class"] for x in samples_changes).most_common()),
        "local": dict(Counter(x["local_change_class"] for x in samples_changes).most_common()),
    }
    return res


def _delta_metrics(start_obj, end_obj, keys):
    if not start_obj or not end_obj:
        return {}
    sr = (start_obj.get("raw") or {}) if isinstance(start_obj, dict) else {}
    er = (end_obj.get("raw") or {}) if isinstance(end_obj, dict) else {}
    out = {}
    for k in keys:
        if k in sr or k in er:
            out[k] = float(er.get(k, 0.0)) - float(sr.get(k, 0.0))
    return out


SERVER_KEYS = [
    "vllm:prompt_tokens_total", "vllm:generation_tokens_total",
    "vllm:request_success_total", "vllm:request_prefill_time_seconds_sum",
    "vllm:request_decode_time_seconds_sum", "vllm:request_queue_time_seconds_sum",
    "vllm:time_to_first_token_seconds_sum", "vllm:e2e_request_latency_seconds_sum",
    "vllm:prefix_cache_queries_total", "vllm:prefix_cache_hits_total",
    "vllm:mm_cache_queries_total", "vllm:mm_cache_hits_total",
    "vllm:num_preemptions_total",
]


def performance_metrics(group, recs, samples_by_id, samples):
    gm = load_json(EXP / group / "group_meta.json", {}) or {}
    rec_list = [recs[s["sample_id"]] for s in samples]
    raw_elapsed = [float(r.get("elapsed_s") or 0.0) for r in rec_list]
    adjusted = list(raw_elapsed)
    model_load_s = gm.get("model_load_s")
    if group == "A" and model_load_s:
        # model load charged to the first session of batch1 only
        adjusted[0] = max(0.0, adjusted[0] - float(model_load_s))
    # perf_calls
    events = []
    for b in (1, 2, 3, 4):
        p = EXP / group / f"batch{b}" / "perf_calls.jsonl"
        if p.exists():
            for line in p.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    try:
                        events.append(json.loads(line))
                    except Exception:  # noqa: BLE001
                        pass
    calls_ev = [e for e in events if e.get("schema") == "perf_call_14156/1"]
    inv_ev = [e for e in calls_ev if e.get("kind") == "investigation"]
    syn_ev = [e for e in calls_ev if e.get("kind") == "synthesis"]
    ttfts = [float(e.get("ttft_s")) for e in calls_ev if e.get("ttft_s") is not None]
    decode_rates = [float(e.get("decode_tokens_per_s")) for e in calls_ev
                    if e.get("decode_tokens_per_s") is not None]
    decode_s_sum = sum(float(e.get("decode_s") or 0.0) for e in calls_ev)
    total_in = sum(int(e.get("input_tokens") or 0) for e in calls_ev)
    total_out = sum(int(e.get("generated_tokens") or 0) for e in calls_ev)
    cached_tokens = sum(int(e.get("vllm_cached_prompt_tokens") or 0) for e in calls_ev)
    # A baseline has no vllm cached; client cache zero
    synth_elapsed_sum = sum(float(r.get("synthesis_elapsed_s") or 0.0) for r in rec_list
                            if r.get("synthesis_elapsed_s") is not None) or sum(
        float(e.get("generate_s") or 0.0) for e in syn_ev)
    inv_elapsed_sum = sum(float(r.get("investigation_elapsed_s") or 0.0) for r in rec_list
                          if r.get("investigation_elapsed_s") is not None) or sum(
        float(e.get("elapsed_total_s") or 0.0) for e in inv_ev)
    total_wall = gm.get("total_wall_s")
    batch_wall = gm.get("batch_wall_s")
    cold_start = gm.get("cold_start_s")
    n = len(samples)
    def pct(vals, q):
        if not vals:
            return None
        sv = sorted(vals)
        return round(sv[min(len(sv) - 1, int(q * (len(sv) - 1)))], 4)
    raw_sorted = sorted(raw_elapsed)
    adj_sorted = sorted(adjusted)
    server_delta = _delta_metrics(gm.get("server_metrics_group_start"),
                                  gm.get("server_metrics_group_end"), SERVER_KEYS)
    server_agg = None
    prefix = None
    sched = None
    kv = None
    if group in ("C", "D"):
        pt = server_delta.get("vllm:prompt_tokens_total", 0.0)
        gt = server_delta.get("vllm:generation_tokens_total", 0.0)
        pf = server_delta.get("vllm:request_prefill_time_seconds_sum", 0.0)
        dc = server_delta.get("vllm:request_decode_time_seconds_sum", 0.0)
        qs = server_delta.get("vllm:request_queue_time_seconds_sum", 0.0)
        sn = server_delta.get("vllm:request_success_total", 0.0)
        tt = server_delta.get("vllm:time_to_first_token_seconds_sum", 0.0)
        ee = server_delta.get("vllm:e2e_request_latency_seconds_sum", 0.0)
        server_agg = {
            "prompt_tokens_total": rnd(pt, 1), "generation_tokens_total": rnd(gt, 1),
            "request_success_total": rnd(sn, 1),
            "prefill_time_sum_s": rnd(pf, 3), "decode_time_sum_s": rnd(dc, 3),
            "queue_time_sum_s": rnd(qs, 4), "ttft_sum_s": rnd(tt, 3),
            "e2e_latency_sum_s": rnd(ee, 3),
            "prefill_tokens_per_s": rnd(pt / pf, 2) if pf else None,
            "decode_tokens_per_s": rnd(gt / dc, 2) if dc else None,
            "queue_time_mean_s": rnd(qs / sn, 4) if sn else None,
            "ttft_mean_s_server": rnd(tt / sn, 4) if sn else None,
            "e2e_latency_mean_s_server": rnd(ee / sn, 4) if sn else None,
            "generation_tokens_per_wall_s": rnd(gt / total_wall, 2) if total_wall else None,
            "generation_tokens_per_batch_wall_s": rnd(gt / batch_wall, 2) if batch_wall else None,
        }
        q = server_delta.get("vllm:prefix_cache_queries_total", 0.0)
        h = server_delta.get("vllm:prefix_cache_hits_total", 0.0)
        prefix = {
            "server_hit_ratio": rnd(h / q) if q else None,
            "client_hit_ratio": rnd(cached_tokens / total_in) if total_in else None,
            "queries_tokens": rnd(q, 1), "hit_tokens": rnd(h, 1),
            "client_cached_tokens": cached_tokens,
            "mm_cache_queries": server_delta.get("vllm:mm_cache_queries_total"),
            "mm_cache_hits": server_delta.get("vllm:mm_cache_hits_total"),
            "preemptions_delta": server_delta.get("vllm:num_preemptions_total", 0.0),
        }
        # kv cache + running/waiting samples across batches
        kvs = []
        for b in (1, 2, 3, 4):
            p = EXP / group / f"batch{b}" / "server_metrics_samples.jsonl"
            if p.exists():
                for line in p.read_text(encoding="utf-8").splitlines():
                    if line.strip():
                        try:
                            kvs.append(json.loads(line))
                        except Exception:  # noqa: BLE001
                            pass
        kv_vals = [float(x.get("vllm:kv_cache_usage_perc") or 0.0) for x in kvs]
        kv = {
            "samples_n": len(kvs),
            "kv_cache_usage_perc_mean": rnd(sum(kv_vals) / len(kv_vals)) if kv_vals else None,
            "kv_cache_usage_perc_max": rnd(max(kv_vals)) if kv_vals else None,
            "num_requests_running_mean": rnd(sum(float(x.get("vllm:num_requests_running") or 0.0) for x in kvs) / len(kvs)) if kvs else None,
            "num_requests_running_max": max((float(x.get("vllm:num_requests_running") or 0.0) for x in kvs), default=None),
            "num_requests_waiting_mean": rnd(sum(float(x.get("vllm:num_requests_waiting") or 0.0) for x in kvs) / len(kvs)) if kvs else None,
            "num_requests_waiting_max": max((float(x.get("vllm:num_requests_waiting") or 0.0) for x in kvs), default=None),
        }
        # scheduler concurrency from logged request_submit + perf_call interval
        submit = [e for e in events if e.get("schema") == "perf_vllm_submit_14162/1"]
        intervals = []
        for e in calls_ev:
            st = e.get("t_submit") or e.get("start_t")
            en = e.get("end_t")
            if st is not None and en is not None:
                intervals.append((float(st), float(en), e.get("session_id")))
        if intervals:
            points = []
            for st, en, sid in intervals:
                points.append((st, 1)); points.append((en, -1))
            points.sort(key=lambda x: (x[0], -x[1]))
            cur = mx = 0
            for _, d in points:
                cur += d; mx = max(mx, cur)
            # time-weighted mean active calls
            active = 0; last_t = points[0][0]; area = 0.0
            for t, d in points:
                area += active * (t - last_t)
                active += d; last_t = t
            span = points[-1][0] - points[0][0]
            # sessions simultaneous via file durations from perf_session events
            sess_ev = [e for e in events if e.get("schema") == "perf_session_14156/1"]
            ss = {}; se = {}
            for e in sess_ev:
                if e.get("event") == "session_start":
                    ss[e.get("session_id")] = float(e.get("t"))
                elif e.get("event") == "session_end":
                    se[e.get("session_id")] = float(e.get("t"))
            sints = [(ss[k], se[k]) for k in ss if k in se]
            if sints:
                pts = []
                for st, en in sints:
                    pts.append((st, 1)); pts.append((en, -1))
                pts.sort(key=lambda x: (x[0], -x[1]))
                c = m = 0
                for _, d in pts:
                    c += d; m = max(m, c)
                max_sessions = m
            else:
                max_sessions = None
            sched = {
                "available": True, "requests_with_interval_n": len(intervals),
                "max_concurrent_requests": mx,
                "max_concurrent_sessions": max_sessions,
                "time_weighted_mean_requests": rnd(area / span) if span > 0 else None,
                "active_span_s": rnd(span, 3),
                "submit_events_n": len(submit),
            }
    gpu = gm.get("gpu_summary_full_group") or {}
    n_calls = len(calls_ev)
    return {
        "group": group,
        "total_wall_s": rnd(total_wall, 3),
        "cold_start_s": rnd(cold_start, 3) if cold_start is not None else None,
        "model_load_s": rnd(model_load_s, 3) if model_load_s is not None else None,
        "pipeline_build_s": gm.get("pipeline_build_s"),
        "batch_wall_s": rnd(batch_wall, 3),
        "images_per_hour_total_wall": rnd(n * 3600.0 / total_wall, 2) if total_wall else None,
        "images_per_hour_batch_wall": rnd(n * 3600.0 / batch_wall, 2) if batch_wall else None,
        "amortized_total_wall_s_per_image": rnd(total_wall / n, 3) if total_wall else None,
        "amortized_batch_wall_s_per_image": rnd(batch_wall / n, 3) if batch_wall else None,
        "session_latency_raw_mean_s": rnd(sum(raw_elapsed) / n, 3) if n else None,
        "session_latency_raw_p50_s": rnd(statistics.median(raw_sorted), 3) if raw_sorted else None,
        "session_latency_raw_p95_s": pct(raw_elapsed, 0.95),
        "session_latency_raw_max_s": rnd(max(raw_elapsed), 3) if raw_elapsed else None,
        "session_latency_adjusted_mean_s": rnd(sum(adjusted) / n, 3) if n else None,
        "session_latency_adjusted_p50_s": rnd(statistics.median(adj_sorted), 3) if adj_sorted else None,
        "session_latency_adjusted_p95_s": pct(adjusted, 0.95),
        "session_latency_adjusted_max_s": rnd(max(adjusted), 3) if adjusted else None,
        "perf_calls_n": n_calls,
        "investigation_calls_n": len(inv_ev),
        "synthesis_calls_n": len(syn_ev),
        "total_input_tokens": total_in,
        "total_output_tokens": total_out,
        "mean_input_tokens_per_call": rnd(total_in / n_calls, 1) if n_calls else None,
        "mean_output_tokens_per_call": rnd(total_out / n_calls, 1) if n_calls else None,
        "ttft_mean_s": rnd(sum(ttfts) / len(ttfts), 4) if ttfts else None,
        "ttft_p50_s": pct(ttfts, 0.5),
        "ttft_p95_s": pct(ttfts, 0.95),
        "decode_tokens_per_s_mean_call": rnd(sum(decode_rates) / len(decode_rates), 3) if decode_rates else None,
        "decode_tokens_per_s_median_call": pct(decode_rates, 0.5),
        "aggregate_decode_tokens_per_s_request_time": rnd(total_out / decode_s_sum, 3) if decode_s_sum else None,
        "aggregate_prefill_tokens_per_s_client_approx": rnd(total_in / sum(ttfts), 2) if ttfts and sum(ttfts) else None,
        "prefix_cache": prefix,
        "server_aggregate": server_agg,
        "scheduler": sched,
        "kv_cache": kv,
        "gpu_summary": gpu,
        "gpu_util_mean": gpu.get("gpu_util_mean"),
        "gpu_util_max": gpu.get("gpu_util_max"),
        "gpu_mem_used_mb_max": gpu.get("mem_used_mb_max"),
        "synthesis_elapsed_total_s": rnd(synth_elapsed_sum),
        "synthesis_elapsed_mean_s": rnd(synth_elapsed_sum / n, 3) if n else None,
        "investigation_elapsed_total_s": rnd(inv_elapsed_sum),
        "long_tail_top5": sorted(
            [{"sample_id": s["sample_id"], "elapsed_s": rnd(float(recs[s["sample_id"]].get("elapsed_s") or 0.0)),
              "verdict": recs[s["sample_id"]].get("verdict"),
              "local": recs[s["sample_id"]].get("local", recs[s["sample_id"]].get("local_manipulation")),
              "order": recs[s["sample_id"]].get("executed_order")} for s in samples],
            key=lambda x: x["elapsed_s"] or 0, reverse=True)[:5],
        "estimate_1000_cached_s": (
            rnd((float(cold_start or model_load_s or 0.0)
                 + 1000.0 * ((float(batch_wall) - float(model_load_s or 0.0) if group == "A" else float(batch_wall)) / n)), 1)
            if batch_wall else None),
        "estimate_1000_cached_hours": (
            rnd((float(cold_start or model_load_s or 0.0)
                 + 1000.0 * ((float(batch_wall) - float(model_load_s or 0.0) if group == "A" else float(batch_wall)) / n)) / 3600.0, 3)
            if batch_wall else None),
        "estimate_1000_totalwall_linear_hours": rnd((float(total_wall) / n * 1000.0) / 3600.0, 3) if total_wall else None,
    }


def measurement_set_outcomes(expert_by_sid, recs_by_group, samples, samples_by_id):
    sets = {}
    def mk(name, ids, note):
        ids = [sid for sid in ids if sid in samples_by_id]
        pos = {s["sample_id"]: s for s in samples}
        out = {"name": name, "n": len(ids), "sample_ids": ids[:50],
               "note": note, "groups": {}}
        truth_edited = sum(1 for sid in ids if samples_by_id[sid]["local_manipulation"] == "Tampered")
        truth_unedited = len(ids) - truth_edited
        out["truth_edited_n"] = truth_edited
        out["truth_unedited_n"] = truth_unedited
        for g, recs in recs_by_group.items():
            lv = Counter(); vv = Counter(); oc = Counter()
            ed_t = ed_not = un_fp = un_nt = 0
            for sid in ids:
                r = recs[sid]; s = samples_by_id[sid]
                lv[r["local"]] += 1
                vv[r["verdict"]] += 1
                oc[overall_status(r, s)] += 1
                if s["local_manipulation"] == "Tampered":
                    ed_t += int(r["local"] == "Tampered")
                    ed_not += int(r["local"] != "Tampered")
                else:
                    un_fp += int(r["local"] == "Tampered")
                    un_nt += int(r["local"] != "Tampered")
            out["groups"][g] = {
                "local_counts": dict(lv), "verdict_counts": dict(vv),
                "overall_outcome_counts": dict(oc),
                "final_tampered_n": lv.get("Tampered", 0),
                "final_tampered_rate": rnd(lv.get("Tampered", 0) / len(ids)) if ids else None,
                "final_not_tampered_n": lv.get("Not tampered", 0),
                "final_uncertain_n": lv.get("Uncertain", 0),
                "truth_edited_detected_tampered": ed_t,
                "truth_edited_detected_rate": rnd(ed_t / truth_edited) if truth_edited else None,
                "truth_edited_not_tampered_or_uncertain": ed_not,
                "truth_unedited_fp": un_fp,
                "truth_unedited_fp_rate": rnd(un_fp / truth_unedited) if truth_unedited else None,
                "truth_unedited_not_tampered_or_uncertain": un_nt,
            }
        return out
    if expert_by_sid:
        trufor_high_rel = [sid for sid, e in expert_by_sid.items()
                           if e.get("trufor_high_response") is True and
                           (e.get("trufor_high_response_reliability") or 0.0) >= 0.6]
        trufor_pim_same_region = [sid for sid, e in expert_by_sid.items()
                                  if e.get("trufor_pim_high_same_region") is True]
        pim_high = [sid for sid, e in expert_by_sid.items()
                    if e.get("pim_high_response") is True]
        sets["trufor_high_response_high_reliability"] = mk(
            "trufor_high_response_high_reliability", trufor_high_rel,
            "TruFor区域响应真值(high_response=true)且同区可靠性>=0.60（来自共享专家测量/H2 expert字段）")
        sets["trufor_pim_high_same_region"] = mk(
            "trufor_pim_high_same_region", trufor_pim_same_region,
            "TruFor与PIM高响应区域同区（共享专家测量/H2 expert trufor_pim_high_same_region=true）")
        sets["pim_high_response"] = mk(
            "pim_high_response", pim_high,
            "PIM高响应（共享专家测量/H2 expert pim_high_response=true）")
    return sets


def _fmt_val(v, nd=4):
    if v is None:
        return "N/A"
    if isinstance(v, float):
        return f"{v:.{nd}f}"
    return str(v)


def md_table(headers, rows):
    lines = ["| " + " | ".join(str(h) for h in headers) + " |",
             "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(_fmt_val(x) if not isinstance(x, str) else x for x in row) + " |")
    return "\n".join(lines)


def write_csv(path, rows):
    if not rows:
        Path(path).write_text("", encoding="utf-8")
        return
    keys = []
    for r in rows:
        for k in r.keys():
            if k not in keys:
                keys.append(k)
    with Path(path).open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v)
                        for k, v in r.items()})


def main():
    global EXP, OUT
    ap = argparse.ArgumentParser()
    ap.add_argument("--allow-incomplete", action="store_true")
    ap.add_argument("--exp-dir", default=str(EXP))
    args = ap.parse_args()
    EXP = Path(args.exp_dir).resolve()
    OUT = EXP / "analysis"
    OUT.mkdir(parents=True, exist_ok=True)
    samples_payload = load_json(EXP / "samples_200.json")
    samples = samples_payload["samples"]
    samples_by_id = {s["sample_id"]: s for s in samples}
    mask_cache = {}
    # Historical structures
    H1, H2 = load_historical(require_complete=True)
    recs_by_group = {"H1": H1, "H2": H2}
    for g in ("A", "C", "D"):
        try:
            recs, meta = load_a_c_d(g, samples_by_id, require_complete=not args.allow_incomplete)
            if len(recs) == 200:
                recs_by_group[g] = recs
            else:
                print(f"[warn] {g} incomplete {len(recs)}/200; skipped", flush=True)
        except Exception as exc:  # noqa: BLE001
            if args.allow_incomplete:
                print(f"[warn] {g} skipped: {exc}", flush=True)
            else:
                raise
    groups = [g for g in GROUP_ORDER if g in recs_by_group]
    print(f"[analyze] groups={groups}", flush=True)

    # Metrics + spatial (also fills _spatial on recs)
    metrics = {g: compute_metrics(g, recs_by_group[g], samples_by_id, samples, mask_cache) for g in groups}
    behavior = {g: behavior_metrics(g, recs_by_group[g], samples_by_id, samples) for g in groups}
    # H2 per-image expert fields for shared measurement sets
    h2_pi_list = load_json(REF / "per_image.json", []) or []
    expert_by_sid = {x["sample_id"]: x.get("expert") or {} for x in h2_pi_list}
    measurement_sets = measurement_set_outcomes(expert_by_sid, recs_by_group, samples, samples_by_id)
    # performance
    performance = {}
    for g in ("A", "C", "D"):
        if g in recs_by_group:
            performance[g] = performance_metrics(g, recs_by_group[g], samples_by_id, samples)
    # historical summary metrics H1/H2 for seven-group extension
    h2_summary = load_json(REF / "summary.json", {}) or {}
    h1_ref_summary = load_json(REF / "reference_14112/summary.json", {}) or {}

    # paired stats
    pair_defs = [("H1", "H2"), ("H2", "A"), ("A", "C"), ("A", "D"), ("C", "D"),
                 ("H1", "A"), ("H2", "D")]
    pairs = {}
    for a, b in pair_defs:
        if a in recs_by_group and b in recs_by_group:
            pairs[f"{a}_vs_{b}"] = paired_analysis(
                a, b, recs_by_group[a], recs_by_group[b], samples, samples_by_id, mask_cache)
    print(f"[analyze] pairs={list(pairs)}", flush=True)

    # per-image flatten
    sample_groups = {}
    per_rows = []
    for s in samples:
        sid = s["sample_id"]
        row = {
            "sample_id": sid, "dataset": s.get("dataset"), "dataset_group": s.get("group"),
            "batch": s.get("batch"), "order": s.get("order"),
            "truth_overall": s.get("label"), "truth_local": s.get("local_manipulation"),
            "truth_whole": s.get("whole_image_generation"), "category": category_of(s),
            "mask_path": s.get("mask_path"), "mask_fraction": s.get("mask_fraction"),
        }
        for g in groups:
            r = recs_by_group[g][sid]
            sp = r.get("_spatial") or spatial_for(r, s, mask_cache)
            row.update({
                f"{g}_verdict": r.get("verdict"), f"{g}_local": r.get("local"),
                f"{g}_overall_correct": int(overall_status(r, s) == "correct"),
                f"{g}_local_correct": int(local_status(r, s) == "correct"),
                f"{g}_both_correct": int(overall_status(r, s) == "correct" and local_status(r, s) == "correct"),
                f"{g}_order": "→".join(r.get("executed_order") or []),
                f"{g}_first_tool": r.get("first_tool"),
                f"{g}_expert_calls": r.get("expert_calls"),
                f"{g}_model_turns": r.get("model_turns"),
                f"{g}_elapsed_s": r.get("elapsed_s"),
                f"{g}_bboxes": json.dumps([list(b.get("bbox") if isinstance(b, dict) else b)
                                           for b in (r.get("suspicious_regions") or [])], ensure_ascii=False),
                f"{g}_iou_bbox": (sp or {}).get("iou_bbox"),
                f"{g}_iou_mask": (sp or {}).get("iou_mask"),
                f"{g}_hit": (sp or {}).get("hit"),
                f"{g}_evidence_check_status": r.get("evidence_check_status"),
                f"{g}_format_retries": r.get("format_retries"),
                f"{g}_truncated_calls": r.get("truncated_calls"),
                f"{g}_repetition_degenerate_calls": r.get("repetition_degenerate_calls"),
                f"{g}_structure_repairs_n": r.get("structure_repairs_n"),
                f"{g}_verdict_validation_failed": r.get("verdict_validation_failed"),
                f"{g}_synthesis_status": r.get("synthesis_status"),
                f"{g}_input_tokens": r.get("input_tokens"),
                f"{g}_generated_tokens": r.get("generated_tokens"),
                f"{g}_two_local_same_region_support": r.get("two_local_same_region_support"),
                f"{g}_strong_candidate_count": (r.get("adoption_summary") or {}).get("strong_candidate_count"),
                f"{g}_strong_not_adopted": (r.get("adoption_summary") or {}).get("strong_candidates_not_adopted"),
                f"{g}_local_measured": r.get("local_measured"),
                f"{g}_report": r.get("report"),
            })
        per_rows.append(row)
    write_csv(OUT / "per_image.csv", per_rows)
    (OUT / "per_image.json").write_text(json.dumps(per_rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    # ---------- five-group comparison md/json ----------
    five = {"groups": groups, "metrics": metrics, "measurement_sets": measurement_sets,
            "note": "H1=§14.112 historical auto deep; H2=§14.142 G_auto_deep; A/C/D=current §14.166. All same 200 locked manifest/truth. H1 lacks independent synthesis; H1 local None record treated as Uncertain abstain; H1/H2 timing hardware/config differ."}
    (OUT / "five_group_comparison.json").write_text(json.dumps(five, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    # CSV summary rows
    f_rows = []
    for g in groups:
        m = metrics[g]
        f_rows.append({
            "group": g, "n": m["n"],
            **{f"overall_{k}": v for k, v in m["overall"].items() if k != "n"},
            **{f"local_{k}": v for k, v in m["local"].items() if k != "n"},
            **{f"joint_{k}": v for k, v in m["joint"].items() if k not in ("matrix", "per_edited_sample")},
            **{f"spatial_{k}": v for k, v in m["spatial"].items() if k != "per_edited_sample"},
        })
    write_csv(OUT / "five_group_comparison.csv", f_rows)
    fmd = ["# §14.166 H1/H2/A/C/D 五组深判横向对照", "",
           "> 固定 §14.142 原200图清单、同顺序/同真值（sha256 1801031b…）。H1=§14.112 历史自主深判（reference_14112）；H2=§14.142 正式 main 自主深判 G_auto_deep；A/C/D=本轮。弃权（Uncertain/非Real-Fake）计入总分母并在表内单列。H1 1条 local=None 按 Uncertain 弃权处理；H1 无独立 natural_report_v3 synthesis。", ""]
    fmd.append("## 1. 总体真假判断")
    fmd.append("")
    hdr = ["组", "n", "正确", "Accuracy", "BalAcc", "Precision", "Recall", "F1", "真图FP/80", "假→真/120", "真图弃权", "假图弃权", "总体弃权率", "非弃权正确率"]
    rows = []
    for g in groups:
        o = metrics[g]["overall"]
        rows.append([g, o["n"], o["correct"], o["accuracy"], o["balanced_accuracy"], o["precision"], o["recall"], o["f1"],
                     f"{o['real_false_positive']}/{o['real_n']} ({o['real_false_positive_rate']})",
                     f"{o['fake_missed_to_real']}/{o['fake_n']} ({o['fake_missed_rate']})",
                     o["real_abstain"], o["fake_abstain"], o["abstain_rate"], o["non_abstain_accuracy"]])
    fmd.append(md_table(hdr, rows)); fmd.append("")
    fmd.append("## 2. 局部编辑判断")
    fmd.append("")
    hdr = ["组", "local正确", "localAcc", "Precision", "Recall", "F1", "编辑Tampered/60", "未编辑FP/140", "编辑弃权率", "未编辑弃权率", "局部测量覆盖", "已测局部正确率"]
    rows = []
    for g in groups:
        l = metrics[g]["local"]
        rows.append([g, l["correct"], l["accuracy"], l["precision"], l["recall"], l["f1"],
                     f"{l["edited_detected"]}/{l["edited_n"]} ({l["edited_detection_rate"]})",
                     f"{l["local_false_positive"]}/{l["unedited_n"]} ({l["local_false_positive_rate"]})",
                     l["edited_abstain_rate"], l["unedited_abstain_rate"],
                     f"{l["local_measure_coverage"]} ({l["local_measure_coverage_n"]}/200)",
                     f"{l["local_accuracy_among_measured"]} ({l["local_correct_among_measured"]}/{l["local_measure_coverage_n"]})"])
    fmd.append(md_table(hdr, rows)); fmd.append("")
    fmd.append("## 3. 联合判断")
    fmd.append("")
    hdr = ["组", "总体&局部同时正确", "同时正确率", "总体正确局部错误/弃权", "总体错误/弃权局部正确", "两者均未判对", "均Uncertain", "总体Uncertain(总)", "局部Uncertain(总)", "总体正确局部弃权", "总体弃权局部正确"]
    rows = []
    for g in groups:
        j = metrics[g]["joint"]
        rows.append([g, j["both_correct"], j["both_correct_rate"],
                     j["overall_correct_local_not_correct"],
                     j["overall_not_correct_local_correct"],
                     j["both_not_correct"], j["both_abstain"],
                     j["overall_abstain_total"], j["local_abstain_total"],
                     j["overall_correct_local_abstain"], j["overall_abstain_local_correct"]])
    fmd.append(md_table(hdr, rows)); fmd.append("")
    fmd.append("3×3 联合矩阵（行 overall，列 local）:")
    fmd.append("")
    fmd.append(md_table(["组", "overall_correct__local_correct", "overall_correct__local_error", "overall_correct__local_abstain", "overall_error__local_correct", "overall_error__local_error", "overall_error__local_abstain", "overall_abstain__local_correct", "overall_abstain__local_error", "overall_abstain__local_abstain"],
                        [[g, *[metrics[g]["joint"]["matrix"].get(f"overall_{a}__local_{b}", 0)
                               for a in ("correct", "error", "abstain") for b in ("correct", "error", "abstain")]]
                         for g in groups]))
    fmd.append("")
    fmd.append("## 4. 空间定位")
    fmd.append("")
    hdr = ["组", "全部编辑bbox IoU", "全部编辑mask IoU", "全部编辑hit率", "预测Tampered n", "Tampered定位bbox IoU", "Tampered定位mask IoU", "Tampered定位hit率", "Uncertain保留框 n/有框n", "Uncertain保留bbox/mask", "未编辑Uncertain保留框样本数"]
    rows = []
    for g in groups:
        sp = metrics[g]["spatial"]
        rows.append([g, sp["all_edited_iou_bbox"], sp["all_edited_iou_mask"], sp["all_edited_bbox_hit_rate"],
                     sp["true_tampered_n"], sp["true_tampered_iou_bbox"], sp["true_tampered_iou_mask"],
                     sp["true_tampered_bbox_hit_rate"],
                     f"{sp["uncertain_retained_edited_n"]}/{sp["uncertain_retained_with_region_n"]}",
                     f"{sp["uncertain_retained_iou_bbox"]}/{sp["uncertain_retained_iou_mask"]}",
                     sp["unedited_uncertain_with_retained_regions_n"]])
    fmd.append(md_table(hdr, rows)); fmd.append("")
    fmd.append("## 5. 分数据集与四类图片类型")
    fmd.append("")
    hdr = ["组", "子集", "n", "总体正确/率", "总体弃权", "局部正确/率", "联合正确", "局部TP/编辑", "局部FP/未编辑", "局部弃权(编辑/未编辑)", "bbox IoU", "mask IoU", "hit率"]
    rows = []
    for g in groups:
        for key in list(DATASETS) + [c for c, _ in CATEGORIES]:
            x = metrics[g]["subsets"].get(key)
            if not x:
                continue
            rows.append([g, key, x["n"], f"{x['overall_correct']}/{x['overall_accuracy']}",
                         x["overall_abstain"], f"{x['local_correct']}/{x['local_accuracy']}",
                         x["joint_correct"], f"{x['local_tp']}/{x['edited_n']}",
                         f"{x['local_fp']}/{x['unedited_n']}",
                         f"{x['edited_abstain']}/{x['unedited_abstain']}",
                         x["iou_bbox"], x["iou_mask"], x["bbox_hit_rate"]])
    fmd.append(md_table(hdr, rows)); fmd.append("")
    (OUT / "five_group_comparison.md").write_text("\n".join(fmd) + "\n", encoding="utf-8")

    # ---------- behavior/adoption md/json ----------
    (OUT / "behavior_adoption.json").write_text(json.dumps({"groups": behavior, "measurement_sets": measurement_sets}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    bmd = ["# §14.166 专家自主调用、证据采纳与裁决过程分析", ""]
    bmd.append("## 1. 专家调用与路径")
    bmd.append("")
    hdr = ["组", "PROBE", "TruFor", "PIM", "总调用", "均调用", "首调(P/T/P)", "单/双/三调用", "平均轮次", "完整路径Top5"]
    rows = []
    for g in groups:
        b = behavior[g]; tc = b["tool_calls"]; fc = b["first_tool_counts"]
        patterns = "; ".join(f"{k}:{v}" for k, v in list(b["order_patterns"].items())[:5])
        rows.append([g, tc.get("probe", 0), tc.get("trufor", 0), tc.get("pim", 0), b["total_expert_calls"],
                     b["mean_expert_calls"], f"{fc.get("probe", 0)}/{fc.get("trufor", 0)}/{fc.get("pim", 0)}",
                     "/".join(str(b["call_count_distribution"].get(str(k), 0)) for k in (1, 2, 3)),
                     b["model_turns_mean"], patterns])
    bmd.append(md_table(hdr, rows)); bmd.append("")
    bmd.append("## 2. LAST CHECK、格式/证据/结案")
    bmd.append("")
    hdr = ["组", "LAST CHECK触发样本", "次数", "补测样本", "反馈后调用/主动调用(占比)", "格式重试/截断/重复/结构修复", "证据失败/非pass会话", "最终标签冲突finding", "证据finding kinds", "vvf", "预算耗尽", "独立synthesis完成"]
    rows = []
    for g in groups:
        b = behavior[g]; lc = b["last_check"]; f = b["format"]; ev = b["evidence_check"]; syn = b["synthesis"]
        rows.append([g, lc["triggered_samples_n"], lc["total_checks"], lc["followup_samples_n"],
                     f"{lc['post_feedback_calls_n']}/{lc['proactive_calls_n']} ({lc['post_feedback_call_share']}/{lc['proactive_call_share']})",
                     f"{f['format_retry_total']}/{f['truncated_calls_total']}/{f['repetition_degenerate_calls_total']}/{f['structure_repairs_total']}",
                     f"{ev.get('failed_sessions',0)}/{ev['nonpass_sessions']}", ev.get("label_report_conflict_n",0),
                     ev["finding_kind_counts"],
                     b["verdict_validation_failed_n"], b["budget_exhausted_n"],
                     f"{syn['completed_n']}/{syn['completed_rate']}" if syn["available"] else "N/A(H1无独立synthesis)"])
    bmd.append(md_table(hdr, rows)); bmd.append("")
    bmd.append("## 3. 局部证据采纳审计（真值Tampered 60）")
    bmd.append("")
    hdr = ["组", "局部已测", "采纳Tampered", "已测未采纳", "强候选样本", "强候选未采纳样本", "强候选总数/采纳/未采纳(全200)", "双专家同区支持样本", "强未采纳样本(前15)"]
    rows = []
    for g in groups:
        ad = behavior[g]["adoption"]
        rows.append([g, ad["truth_tampered_local_measured_n"], ad["truth_tampered_adopted_tampered_n"],
                     ad["truth_tampered_measured_not_adopted_n"], ad["truth_tampered_strong_present_n"],
                     ad["truth_tampered_strong_not_adopted_n"],
                     f"{ad['all_samples_strong_candidate_count']}/{ad['all_samples_strong_adopted_as_tampered']}/{ad['all_samples_strong_not_adopted']}",
                     len(ad["two_local_same_region_support_samples"]),
                     ", ".join((ad["truth_tampered_strong_not_adopted_samples"] or [])[:15]) or ("N/A(历史导出无审计字段)" if ad["truth_tampered_strong_not_adopted_samples"] is None else "无")])
    bmd.append(md_table(hdr, rows)); bmd.append("")
    bmd.append("## 4. TruFor高响应高可靠性 / 同区双专家 / PIM高响应测量子集上的最终裁决（共享测量）")
    bmd.append("")
    for key, ms in measurement_sets.items():
        bmd.append(f"### {key}（n={ms['n']}，真编辑/未编辑={ms['truth_edited_n']}/{ms['truth_unedited_n']}）")
        bmd.append("")
        bmd.append(f"- 说明：{ms['note']}")
        hdr = ["组", "最终Tampered/率", "最终Not tampered", "最终Uncertain", "真编辑检出Tampered/率", "未编辑FP/率"]
        rows = []
        for g in groups:
            x = ms["groups"].get(g)
            if not x:
                continue
            rows.append([g, f"{x['final_tampered_n']}/{x['final_tampered_rate']}",
                         x["final_not_tampered_n"], x["final_uncertain_n"],
                         f"{x['truth_edited_detected_tampered']}/{x['truth_edited_detected_rate']}",
                         f"{x['truth_unedited_fp']}/{x['truth_unedited_fp_rate']}"])
        bmd.append(md_table(hdr, rows)); bmd.append("")
    bmd.append("## 5. PIM复核与额外调用收益")
    bmd.append("")
    hdr = ["组", "调用PIM样本n", "PIM样本：编辑检出率/未编辑FP率", "未调用PIM样本n", "未调用：编辑检出率/未编辑FP率", "H2字段：PIM复核样本/verdict改变/局部改变"]
    rows = []
    for g in groups:
        p = behavior[g]["pim"]
        a = p["called_samples"]; b = p["not_called_samples"]
        rows.append([g, a["n"],
                     f"{(a.get('edited_detection_rate'))}/{(a.get('unedited_fp_rate'))}",
                     b["n"], f"{(b.get('edited_detection_rate'))}/{(b.get('unedited_fp_rate'))}",
                     f"{p['review_after_other_h2_field_n']}/{p['pre_to_post_verdict_changed_h2_field_n']}/{p['pre_to_post_local_changed_h2_field_n']}"
                     if g == "H2" else "N/A(当前组未导出pre/post字段)"])
    bmd.append(md_table(hdr, rows)); bmd.append("")
    bmd.append("按实际调用专家数分层的正确率与成本:")
    bmd.append("")
    hdr = ["组", "调用数", "n", "总体正确/率", "局部正确/率", "联合正确", "真编辑检出/编辑", "未编辑FP/未编辑", "均值耗时s"]
    rows = []
    for g in groups:
        for k in ("1", "2", "3"):
            co = behavior[g]["call_count_outcomes"].get(k)
            if not co:
                continue
            rows.append([g, k, co["n"], f"{co['overall_correct']}/{co['overall_accuracy']}",
                         f"{co['local_correct']}/{co['local_accuracy']}", co["both_correct"],
                         f"{co['edited_detected']}/{co['truth_edited_n']}",
                         f"{co['unedited_fp']}/{co['truth_unedited_n']}", co["elapsed_mean_s"]])
    bmd.append(md_table(hdr, rows)); bmd.append("")
    (OUT / "behavior_adoption.md").write_text("\n".join(bmd) + "\n", encoding="utf-8")

    # ---------- seven-group extension ----------
    seven_rows = []
    def hist_row(group_key, source_label, overall_applicable, overall, local_applicable, local,
                 calls_total, calls_mean, turns_mean, elapsed_total, elapsed_mean,
                 first_tool_counts, tokens_in=None, tokens_out=None, notes=""):
        return {
            "group": group_key, "source": source_label,
            "overall_applicable": overall_applicable,
            "overall_correct": overall.get("correct") if overall_applicable else None,
            "overall_accuracy": overall.get("accuracy_with_abstain_denominator") if overall_applicable else None,
            "overall_abstain": overall.get("abstain") if overall_applicable else None,
            "overall_balanced_accuracy": overall.get("balanced_accuracy") if overall_applicable else None,
            "overall_precision": overall.get("precision") if overall_applicable else None,
            "overall_recall": overall.get("recall") if overall_applicable else None,
            "overall_f1": overall.get("f1") if overall_applicable else None,
            "local_applicable": local_applicable,
            "local_correct": (local.get("correct") if local_applicable else None),
            "local_accuracy": (
                (local.get("accuracy_with_abstain_denominator") if local.get("accuracy_with_abstain_denominator") is not None
                 else (local.get("accuracy") if local.get("accuracy") is not None
                       else (rnd(local.get("correct") / local.get("n", 200)) if local.get("correct") is not None else None)))
                if local_applicable else None),
            "local_protocol_failure": local.get("protocol_failure") if local_applicable else None,
            "local_tp": local.get("tp", local.get("edited_detected")) if local_applicable else None,
            "local_fp": local.get("fp", local.get("local_false_positive")) if local_applicable else None,
            "local_abstain_edited": local.get("local_abstain_edited") if local_applicable else None,
            "local_precision": local.get("precision") if local_applicable else None,
            "local_recall": local.get("recall") if local_applicable else None,
            "local_f1": local.get("f1") if local_applicable else None,
            "calls_total": calls_total, "calls_mean": calls_mean,
            "model_turns_mean": turns_mean,
            "elapsed_total_s": elapsed_total, "elapsed_mean_s": elapsed_mean,
            "first_tool_counts": first_tool_counts,
            "total_input_tokens": tokens_in, "total_output_tokens": tokens_out,
            "notes": notes,
        }
    # historical 7 groups from §14.142 summary
    for g in H2_SUMMARY_GROUPS:
        om = (h2_summary.get("metrics", {}).get(g) or {})
        o = om.get("overall") or {}
        l = om.get("local") or {}
        au = (h2_summary.get("autonomy", {}) or {}).get(g) or {}
        co = (h2_summary.get("cost", {}) or {}).get(g) or {}
        elapsed_total = co.get("agent_full_cached_s", {}).get("total") if isinstance(co.get("agent_full_cached_s"), dict) else None
        elapsed_mean = co.get("agent_full_cached_s", {}).get("mean") if isinstance(co.get("agent_full_cached_s"), dict) else None
        if elapsed_total is None:
            el = co.get("elapsed_s") or {}
            if isinstance(el, dict):
                elapsed_total = el.get("total"); elapsed_mean = el.get("mean")
        if elapsed_total is None and isinstance(co.get("single_expert_inference_s"), dict):
            elapsed_total = co["single_expert_inference_s"].get("total")
            elapsed_mean = co["single_expert_inference_s"].get("mean")
        tok = co.get("tokens") or {}
        tin = (tok.get("total_input") or {}).get("total") if isinstance(tok.get("total_input"), dict) else None
        tout = (tok.get("total_generated") or {}).get("total") if isinstance(tok.get("total_generated"), dict) else None
        seven_rows.append(hist_row(
            f"§14.142_{g}" + (" (H2)" if g == "G_auto_deep" else ""),
            "§14.142 formal main 7 groups", bool(o.get("applicable")), o,
            bool(l.get("applicable")), l,
            au.get("calls_total"), au.get("calls_mean"), au.get("model_turns_mean", (co.get("model_turns") or {}).get("mean") if isinstance(co.get("model_turns"), dict) else None),
            elapsed_total, elapsed_mean, au.get("first_tool_counts"),
            tin, tout,
            notes=("H2 formal main autonomous deep; 3 tools + independent synthesis" if g == "G_auto_deep" else
                   ("单专家无局部/总体裁决；elapsed为单专家实际推理耗时" if g in ("A_probe", "C_pim") else
                    ("TruFor仅图级异常分数>=0.5局部口径，无总体裁决" if g == "B_trufor" else
                     ("固定双专家深判" if g == "D_fixed_dual" else
                      ("固定三专家深判；overall/local另有protocol_failure=3" if g == "E_fixed_triple" else "自主快判无局部裁决")))))))
    # H1 historical summary
    if h1_ref_summary:
        m1 = h1_ref_summary.get("metrics", {}).get("auto_deep", {})
        overall = {"applicable": True, "correct": m1.get("correct"),
                   "accuracy_with_abstain_denominator": m1.get("accuracy_with_abstain_denominator"),
                   "abstain": m1.get("abstain"), "balanced_accuracy": None,
                   "precision": None, "recall": None, "f1": None}
        # compute PRF/BA from our comparable metrics for H1 (same truth)
        if "H1" in metrics:
            ho = metrics["H1"]["overall"]
            overall = {"applicable": True, "correct": ho["correct"], "accuracy_with_abstain_denominator": ho["accuracy"],
                       "abstain": ho["abstain"], "balanced_accuracy": ho["balanced_accuracy"],
                       "precision": ho["precision"], "recall": ho["recall"], "f1": ho["f1"]}
            hl = metrics["H1"]["local"]
            local = {"applicable": True, "correct": hl["correct"], "accuracy": hl["accuracy"],
                     "tp": hl["local_tp"], "fp": hl["local_fp"], "local_abstain_edited": hl["edited_abstain"],
                     "precision": hl["precision"], "recall": hl["recall"], "f1": hl["f1"]}
        else:
            local = {"applicable": True, "correct": 125, "accuracy": 0.625,
                     "tp": m1.get("local_tampered"), "fp": m1.get("local_false_positive"),
                     "local_abstain_edited": m1.get("local_abstain"), "precision": None,
                     "recall": None, "f1": None}
        seven_rows.append(hist_row(
            "§14.112_auto_deep (H1)", "§14.112 historical auto deep (reference_14112)",
            True, overall, True, local,
            m1.get("calls_total"), m1.get("calls_mean"), m1.get("model_turns_mean"),
            m1.get("elapsed_s_total"), m1.get("elapsed_s_mean"), m1.get("first_tool_counts"),
            None, None, notes="旧版 deep prompt40758/1024、无独立synthesis；H1 metrics局部/总体按统一真值口径复算与历史summary一致；H1无独立synthesis/诊断字段"))
    # current A/C/D
    for g in ("A", "C", "D"):
        if g not in recs_by_group:
            continue
        m = metrics[g]; b = behavior[g]; p = performance[g]
        overall = {"applicable": True, "correct": m["overall"]["correct"],
                   "accuracy_with_abstain_denominator": m["overall"]["accuracy"],
                   "abstain": m["overall"]["abstain"],
                   "balanced_accuracy": m["overall"]["balanced_accuracy"],
                   "precision": m["overall"]["precision"], "recall": m["overall"]["recall"],
                   "f1": m["overall"]["f1"]}
        l = m["local"]
        local = {"applicable": True, "correct": l["correct"], "accuracy": l["accuracy"],
                 "tp": l["local_tp"], "fp": l["local_fp"],
                 "local_abstain_edited": l["edited_abstain"],
                 "precision": l["precision"], "recall": l["recall"], "f1": l["f1"]}
        seven_rows.append(hist_row(
            f"§14.166_{g}", "current §14.166 (RTX4090, shared 200 cache)",
            True, overall, True, local,
            b["total_expert_calls"], b["mean_expert_calls"], b["model_turns_mean"],
            p["total_wall_s"], p["session_latency_adjusted_mean_s"],
            b["first_tool_counts"], p["total_input_tokens"], p["total_output_tokens"],
            notes=f"current {g}; runtime={'Transformers baseline serial' if g=='A' else 'vLLM0.35 c4 BI ' + ('on' if g=='D' else 'off')}; elapsed_total_s=group total wall; mean session adjusted for A; tokens from perf_calls"))
    (OUT / "seven_group_extended.json").write_text(json.dumps(seven_rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    write_csv(OUT / "seven_group_extended.csv", seven_rows)
    hdr = ["组", "来源", "总体正确/率", "总体弃权", "总体P/R/F1", "BalAcc", "局部正确/率", "局部TP/FP", "局部编辑弃权", "局部P/R/F1", "调用总数/均", "均轮次", "耗时总/均s"]
    rows = []
    for r in seven_rows:
        o = f"{r['overall_correct']}/{r['overall_accuracy']}" if r["overall_applicable"] else "N/A"
        op = f"{r['overall_precision']}/{r['overall_recall']}/{r['overall_f1']}" if r["overall_applicable"] else "N/A"
        l = f"{r['local_correct']}/{r['local_accuracy']}" if r["local_applicable"] else "N/A"
        lp = f"{r['local_precision']}/{r['local_recall']}/{r['local_f1']}" if r["local_applicable"] else "N/A"
        rows.append([r["group"], r["source"], o, r["overall_abstain"] if r["overall_applicable"] else "N/A", op,
                     r["overall_balanced_accuracy"] if r["overall_applicable"] else "N/A",
                     l, f"{r['local_tp']}/{r['local_fp']}" if r["local_applicable"] else "N/A",
                     r["local_abstain_edited"] if r["local_applicable"] else "N/A", lp,
                     f"{r['calls_total']}/{r['calls_mean']}" if r["calls_total"] is not None else "N/A",
                     r["model_turns_mean"], f"{r['elapsed_total_s']}/{r['elapsed_mean_s']}"])
    sevend = ["# §14.166 历史七组 + H1 + 本轮 A/C/D 扩展横向对照", "",
              "> 历史§14.142七组（A_probe/B_trufor/C_pim/D_fixed_dual/E_fixed_triple/F_fast/G_auto_deep）复用其summary.json（v2.1统计）；H1复用§14.112 reference_14112；本轮A/C/D按统一真值口径计算。单专家不适用字段标N/A。历史GPU/缓存/后端/耗时与本轮RTX4090分开说明，耗时不可直接等同。", "",
              md_table(hdr, rows), ""]
    sevend.append("说明：§14.142历史七组中B_trufor的local为图级异常分数>=0.5的局部检测口径（非Agent local_manipulation裁决）；C_pim无图级分数/无正式local裁决；A_probe仅整图分数；F_fast无局部分项；A/C/D与本轮H2的局部均为模型最终local_manipulation。历史耗时来自§14.142 cost（agent_full_cached_s）与H1旧summary elapsed_s_total，本轮耗时来自group_meta实测真实墙钟/会话均值，GPU/版本/缓存不同不可直接相减比较。")
    (OUT / "seven_group_extended.md").write_text("\n".join(sevend) + "\n", encoding="utf-8")

    # ---------- paired stats md/json ----------
    (OUT / "paired_stats.json").write_text(json.dumps(pairs, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    pmd = ["# §14.166 配对差异与统计检验", "",
           "> 每对按sample_id配对；正确率差异使用McNemar精确检验（双侧，精确二项）与配对样本级bootstrap 10,000次（seed 20261221）。H1/H2/A/C/D共用同一200图/sample_id/真值。H1与H2配置版本/GPU/提示不同；C为单次BI off运行，其运行波动参考§14.162–§14.165重复性数据，不直接归因固定退化。", ""]
    for name, p in pairs.items():
        pmd.append(f"## {name}")
        pmd.append("")
        hdr = ["维度", "old正确/新正确", "oldAcc", "newAcc", "delta", "both正确", "both未对", "old对→new错", "old错→new对", "McNemar p", "bootstrap 95%CI"]
        rows = []
        for dim in ("overall", "local", "joint"):
            d = p["dimensions"][dim]
            bs = d.get("bootstrap") or {}
            rows.append([dim, f"{d['old_correct']}/{d['new_correct']}", d["old_accuracy"], d["new_accuracy"],
                         d["delta"], d["both_correct"], d["both_not_correct"],
                         d["old_correct_new_not_correct"], d["old_not_correct_new_correct"],
                         d["mcnemar_exact_p"], f"[{bs.get('ci95_low')}, {bs.get('ci95_high')}]"])
        pmd.append(md_table(hdr, rows)); pmd.append("")
        pmd.append(f"- 标签变化: {json.dumps(p['changed_counts'], ensure_ascii=False)}; 总体转换: {json.dumps(p['transition_matrices']['overall'], ensure_ascii=False)}; 局部转换: {json.dumps(p['transition_matrices']['local'], ensure_ascii=False)}")
        sp = p["spatial_edited60"]
        pmd.append(f"- 编辑60定位: old/new bbox IoU {sp['old_iou_bbox']}→{sp['new_iou_bbox']} (Δ={sp['bbox_iou_bootstrap'].get('delta')}, CI {sp['bbox_iou_bootstrap'].get('ci95_low')}..{sp['bbox_iou_bootstrap'].get('ci95_high')}); hit {sp['old_hit_rate']}→{sp['new_hit_rate']}, McNemar p={sp['hit_mcnemar_p']}")
        pmd.append(f"- 变化归类: {json.dumps(p['change_class_counts'], ensure_ascii=False)}")
        pmd.append("")
    (OUT / "paired_stats.md").write_text("\n".join(pmd) + "\n", encoding="utf-8")
    change_rows = []
    for name, p in pairs.items():
        for c in p["sample_changes"]:
            change_rows.append({"pair": name, "sample_id": c["sample_id"], "dataset": c["dataset"],
                                "category": c["category"], "truth_overall": c["truth_overall"],
                                "truth_local": c["truth_local"],
                                "old_verdict": c["old_verdict"], "new_verdict": c["new_verdict"],
                                "old_local": c["old_local"], "new_local": c["new_local"],
                                "old_overall_status": c["old_overall_status"],
                                "new_overall_status": c["new_overall_status"],
                                "old_local_status": c["old_local_status"],
                                "new_local_status": c["new_local_status"],
                                "overall_change_class": c["overall_change_class"],
                                "local_change_class": c["local_change_class"],
                                "old_order": "→".join(c["old_order"] or []),
                                "new_order": "→".join(c["new_order"] or []),
                                "old_iou_bbox": c["old_iou_bbox"], "new_iou_bbox": c["new_iou_bbox"]})
    write_csv(OUT / "paired_changes_by_sample.csv", change_rows)

    # ---------- performance md/json ----------
    hist_perf = {}
    if h2_summary:
        for g in ("F_fast", "G_auto_deep", "D_fixed_dual", "E_fixed_triple", "A_probe", "B_trufor", "C_pim"):
            co = (h2_summary.get("cost", {}) or {}).get(g) or {}
            def _tot(k):
                v = co.get(k)
                return v.get("total") if isinstance(v, dict) else None
            def _mean(k):
                v = co.get(k)
                return v.get("mean") if isinstance(v, dict) else None
            hist_perf[g] = {
                "agent_full_cached_s_total": _tot("agent_full_cached_s"),
                "agent_full_cached_s_mean": _mean("agent_full_cached_s"),
                "synthesis_s_total": _tot("synthesis_s"),
                "single_expert_inference_s_total": _tot("single_expert_inference_s"),
                "expert_inference_s_total": _tot("expert_inference_s"),
                "estimated_no_cache_end_to_end_s_total": _tot("estimated_no_cache_end_to_end_s"),
                "note": "§14.142 historical on RTX4080 SUPER 32GB with fresh cache; not directly comparable to current RTX4090 run.",
            }
    if h1_ref_summary:
        m1 = h1_ref_summary.get("metrics", {}).get("auto_deep", {})
        hist_perf["H1_auto_deep_14112"] = {
            "elapsed_s_total": m1.get("elapsed_s_total"), "elapsed_s_mean": m1.get("elapsed_s_mean"),
            "calls_total": m1.get("calls_total"), "expert_inference_s_total": m1.get("expert_inference_s_total"),
            "note": "§14.112 historical RTX4090, old Base 176b0368/prompt/1024, final_verdict synthesis, no independent synthesis.",
        }
    # fresh expert stage from H2 per_image expert elapsed
    fresh_expert = {}
    if h2_pi_list:
        ex = [x.get("expert") or {} for x in h2_pi_list]
        fresh_expert = {
            "n_images": len(ex),
            "probe_elapsed_s_total": rnd(sum(float(e.get("probe_elapsed_s") or 0.0) for e in ex), 3),
            "trufor_elapsed_s_total": rnd(sum(float(e.get("trufor_elapsed_s") or 0.0) for e in ex), 3),
            "pim_elapsed_s_total": rnd(sum(float(e.get("pim_elapsed_s") or 0.0) for e in ex), 3),
            "total_s": rnd(sum(float(e.get(k) or 0.0) for e in ex for k in ("probe_elapsed_s", "trufor_elapsed_s", "pim_elapsed_s")), 3),
            "per_image_s": rnd(sum(float(e.get(k) or 0.0) for e in ex for k in ("probe_elapsed_s", "trufor_elapsed_s", "pim_elapsed_s")) / len(ex), 3),
            "note": "来源 §14.142 per_image expert 冷测量耗时（200图 PROBE/TruFor/PIM 各一次）；本轮A/C/D共用缓存，agent内expert_inference为缓存读取。",
        }
    # online expert cost estimate: per-group actual distinct samples measuring each expert × historical cold measurement mean
    expert_online_est = {}
    if h2_pi_list:
        tool_mean_s = {}
        for tool in ("probe", "trufor", "pim"):
            vals = [float((x.get("expert") or {}).get(f"{tool}_elapsed_s") or 0.0) for x in h2_pi_list]
            tool_mean_s[tool] = rnd(sum(vals) / len(vals), 3) if vals else None
        for g, grecs in recs_by_group.items():
            if g not in ("A", "C", "D"):
                continue
            used = {t: sum(1 for r in grecs.values() if t in (r.get("executed_order") or []))
                    for t in ("probe", "trufor", "pim")}
            extra = sum(float(used[t]) * float(tool_mean_s.get(t) or 0.0) for t in used)
            p = performance.get(g) or {}
            cached_h = p.get("estimate_1000_cached_hours")
            expert_online_est[g] = {
                "measured_samples_by_tool_in_group": used,
                "historical_cold_mean_s_per_tool": tool_mean_s,
                "online_expert_extra_200_s": rnd(extra, 1),
                "online_expert_extra_per_image_s": rnd(extra / 200.0, 3),
                "estimate_1000_cached_plus_online_expert_hours": rnd((float(cached_h) + 5.0 * extra / 3600.0), 3) if cached_h else None,
                "note": "按本组实际测过的专家子集（每图每工具至多一次）× §14.142 冷测量均值估算；不含专家并发/缓存复用/硬件差异，仅作新图在线部署量级参考。",
            }
    perf_obj = {"current": performance, "historical": hist_perf, "fresh_expert_stage_14142": fresh_expert,
                "online_expert_estimate_by_group": expert_online_est,
                "estimates_note": "1000图缓存测量口径=启动开销+1000×每图稳态(总墙钟/批墙钟实测)；真实在线专家口径另加新图专家冷测量耗时（参见fresh_expert_stage_14142，200图全三专家冷测量~29.2min，1000图线性~2.43h；按各组实际调用的专家子集见online_expert_estimate_by_group）。"}
    (OUT / "performance_resources.json").write_text(json.dumps(perf_obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    pmd = ["# §14.166 推理速度与资源报告", ""]
    pmd.append("## 1. 本轮 A/C/D 实测（同一RTX4090 48GB，原200图，共享专家测量缓存）")
    pmd.append("")
    hdr = ["组", "总墙钟s", "冷启动s", "模型加载s", "批墙钟s", "图/h总/批", "单图摊销总/批s", "会话延迟均值/P50/P95/max(调整)s", "输入/输出tokens", "TTFT mean/P50/P95s", "prefill tok/s(客户端近似)", "decode tok/s(agg/单调用均值)", "Prefix命中(server/client)", "GPU util mean/max%", "峰值显存MB", "KV max%", "最大并发请求/会话", "队列等待均值s", "抢占delta", "synthesis耗时s", "相对A总/批加速"]
    rows = []
    a_tw = (performance.get("A") or {}).get("total_wall_s")
    a_bw = (performance.get("A") or {}).get("batch_wall_s")
    for g in ("A", "C", "D"):
        if g not in performance:
            continue
        p = performance[g]
        pref = p.get("prefix_cache") or {}
        sa = p.get("server_aggregate") or {}
        kv = p.get("kv_cache") or {}
        sc = p.get("scheduler") or {}
        spdup_t = rnd(a_tw / p["total_wall_s"]) if a_tw and p.get("total_wall_s") else None
        spdup_b = rnd(a_bw / p["batch_wall_s"]) if a_bw and p.get("batch_wall_s") else None
        rows.append([g, p["total_wall_s"], p["cold_start_s"], p["model_load_s"], p["batch_wall_s"],
                     f"{p['images_per_hour_total_wall']}/{p['images_per_hour_batch_wall']}",
                     f"{p['amortized_total_wall_s_per_image']}/{p['amortized_batch_wall_s_per_image']}",
                     f"{p['session_latency_adjusted_mean_s']}/{p['session_latency_adjusted_p50_s']}/{p['session_latency_adjusted_p95_s']}/{p['session_latency_adjusted_max_s']}",
                     f"{p['total_input_tokens']}/{p['total_output_tokens']}",
                     f"{p['ttft_mean_s']}/{p['ttft_p50_s']}/{p['ttft_p95_s']}",
                     p["aggregate_prefill_tokens_per_s_client_approx"],
                     f"{p['aggregate_decode_tokens_per_s_request_time']}/{p['decode_tokens_per_s_mean_call']}",
                     f"{pref.get('server_hit_ratio')}/{pref.get('client_hit_ratio')}",
                     f"{p['gpu_util_mean']}/{p['gpu_util_max']}", p["gpu_mem_used_mb_max"],
                     kv.get("kv_cache_usage_perc_max"),
                     f"{sc.get('max_concurrent_requests')}/{sc.get('max_concurrent_sessions')}",
                     sa.get("queue_time_mean_s") if sa else None,
                     pref.get("preemptions_delta"),
                     p["synthesis_elapsed_total_s"], f"{spdup_t}/{spdup_b}"])
    pmd.append(md_table(hdr, rows)); pmd.append("")
    pmd.append("注：A的会话adjusted延迟仅对首样本扣除一次性模型加载；C/D原始会话elapsed包含vLLM排队/批处理；A为Transformers serial c1，无Prefix Cache；C/D为vLLM0.35 c4 FLASH_ATTN Prefix Cache开，C=BI off/D=BI on。")
    pmd.append("")
    pmd.append("## 2. 资源与调度详情")
    pmd.append("")
    for g in ("A", "C", "D"):
        if g not in performance:
            continue
        p = performance[g]
        pmd.append(f"- **{g}**: GPU均值/最大利用率={p['gpu_util_mean']}/{p['gpu_util_max']}%, 峰值显存={p['gpu_mem_used_mb_max']}MB, KV采样={json.dumps(p.get('kv_cache'), ensure_ascii=False)}, 调度={json.dumps(p.get('scheduler'), ensure_ascii=False)}, server聚合={json.dumps(p.get('server_aggregate'), ensure_ascii=False)}, 长尾Top5={json.dumps(p.get('long_tail_top5'), ensure_ascii=False)}")
    pmd.append("")
    pmd.append("## 3. 1000图估算（缓存测量口径 vs 真实在线专家口径）")
    pmd.append("")
    hdr = ["组", "200图实测总墙钟s", "1000图稳态外推h(缓存测量)", "1000图总墙钟线性外推h", "单图实测s"]
    rows = []
    for g in ("A", "C", "D"):
        if g in performance:
            p = performance[g]
            rows.append([g, p["total_wall_s"], p["estimate_1000_cached_hours"],
                         p["estimate_1000_totalwall_linear_hours"],
                         p["amortized_total_wall_s_per_image"]])
    pmd.append(md_table(hdr, rows)); pmd.append("")
    pmd.append(f"- 共享专家缓存口径：以上估算默认每1000图的PROBE/TruFor/PIM测量已预热缓存（本轮A/C/D共享§14.142/§14.112原有200图测量缓存，agent内expert_inference仅为缓存读取）。")
    if expert_online_est:
        hdr2 = ["组", "实际测过样本数(P/T/P)", "在线专家额外200图s", "在线专家额外单图s", "1000图缓存+在线专家h", "说明"]
        rows2 = []
        for g in ("A", "C", "D"):
            if g not in expert_online_est:
                continue
            e = expert_online_est[g]; u = e["measured_samples_by_tool_in_group"]
            rows2.append([g, f"{u.get('probe',0)}/{u.get('trufor',0)}/{u.get('pim',0)}",
                          e["online_expert_extra_200_s"], e["online_expert_extra_per_image_s"],
                          e["estimate_1000_cached_plus_online_expert_hours"], e["note"]])
        pmd.append("")
        pmd.append("按实际调用子集的真实在线专家冷测量估算（粗估，工具单次冷测量均值来自§14.142）：")
        pmd.append("")
        pmd.append(md_table(hdr2, rows2))
    if fresh_expert:
        pmd.append(f"- 真实在线专家口径（新图需先跑专家）：§14.142 per_image记录的200图全三专家冷测量总耗时 {fresh_expert['total_s']}s（PROBE {fresh_expert['probe_elapsed_s_total']}s + TruFor {fresh_expert['trufor_elapsed_s_total']}s + PIM {fresh_expert['pim_elapsed_s_total']}s；均值{fresh_expert['per_image_s']}s/图），线性外推1000图约 {rnd(fresh_expert['total_s']*5/3600.0,3)} h（若每图都测三专家且缓存不可复用）；若只对实际调用专家在线测量，需乘以各组实际调用工具次数/200并按对应工具均值估算。此专家冷测量成本独立于agent生成耗时，应在正式部署上线/新数据集时单列。")
    pmd.append("")
    pmd.append("## 4. 历史耗时（仅背景参照，硬件/缓存/版本不同）")
    pmd.append("")
    pmd.append(f"`{json.dumps(hist_perf, ensure_ascii=False)}`")
    pmd.append("")
    (OUT / "performance_resources.md").write_text("\n".join(pmd) + "\n", encoding="utf-8")

    # ---------- cases.md ----------
    def load_trace(group, rec):
        tp = rec.get("trace_path")
        if not tp:
            return None
        if group in ("A", "C", "D"):
            p = Path(tp)
            if not p.is_absolute():
                p = ROOT / p
            if p.exists():
                return load_json(p, {}) or {}
            return None
        if group == "H1":
            try:
                return json.loads(subprocess.check_output(
                    ["git", "show", "exp/base200-baseline-20261208:" + tp], cwd=str(ROOT), text=True))
            except Exception:  # noqa: BLE001
                return None
        if group == "H2":
            try:
                return json.loads(subprocess.check_output(
                    ["git", "show", "fc30a6d8:" + tp], cwd=str(ROOT), text=True))
            except Exception:  # noqa: BLE001
                return None
        return None

    trace_cache = {}
    def first_diff_info(group_old, group_new, sid):
        key = (group_old, group_new, sid)
        if key in trace_cache:
            return trace_cache[key]
        result = None
        try:
            r_o = recs_by_group[group_old][sid]; r_n = recs_by_group[group_new][sid]
            tp_o = r_o.get("trace_path"); tp_n = r_n.get("trace_path")
            ck = ("trace", group_old, tp_o)
            if ck not in trace_cache:
                trace_cache[ck] = load_trace(group_old, r_o)
            ck2 = ("trace", group_new, tp_n)
            if ck2 not in trace_cache:
                trace_cache[ck2] = load_trace(group_new, r_n)
            to = trace_cache[ck]; tn = trace_cache[ck2]
            mo = ((to or {}).get("metadata") or {}).get("model_calls") or []
            mn = ((tn or {}).get("metadata") or {}).get("model_calls") or []
            out = {"available": bool(mo and mn), "old_calls_n": len(mo), "new_calls_n": len(mn),
                   "first_diff_call_index": None, "old_turn": None, "new_turn": None,
                   "old_raw_len": None, "new_raw_len": None, "first_diff_char": None,
                   "classification": None}
            for i in range(max(len(mo), len(mn))):
                x = mo[i] if i < len(mo) else {}
                y = mn[i] if i < len(mn) else {}
                ra = str(x.get("raw_output") or ""); rb = str(y.get("raw_output") or "")
                if ra == rb:
                    continue
                pos = None
                for j in range(min(len(ra), len(rb))):
                    if ra[j] != rb[j]:
                        pos = j; break
                if pos is None and len(ra) != len(rb):
                    pos = min(len(ra), len(rb))
                out.update({"first_diff_call_index": i,
                            "old_turn": x.get("turn"), "new_turn": y.get("turn"),
                            "old_raw_len": len(ra), "new_raw_len": len(rb),
                            "first_diff_char": pos,
                            "prompt_sha_equal": (x.get("prompt_sha256") == y.get("prompt_sha256"))
                            if x.get("prompt_sha256") and y.get("prompt_sha256") else None,
                            "classification": "first_call_output_divergence_with_equal_prompt" if i == 0 and x.get("prompt_sha256") == y.get("prompt_sha256")
                            else (f"output_divergence_at_call_{i}" if i > 0 else "first_call_prompt_or_output_divergence")})
                break
            if out["first_diff_call_index"] is None and out["available"]:
                out["classification"] = "raw_outputs_equal_on_compared_prefix"
            result = out
        except Exception as exc:  # noqa: BLE001
            result = {"available": False, "error": str(exc)[:200]}
        trace_cache[key] = result
        return result

    CL = ["# §14.166 代表性改判与关键差异案例", "",
          "> 以下为按sample_id配对的关键退化/改善样本；完整逐图变化见 `paired_stats.json`、`per_image.csv/json`。第一次分歧来自实际trace model_calls原始输出对比（A/C/D本地trace；H1/H2历史trace从git分支只读提取）；H1/H2版本/提示/GPU/配置不同，不能把H1-H2差异全归因模型。", ""]
    for name, p in pairs.items():
        CL.append(f"## {name}")
        CL.append("")
        CL.append(f"- 总体正确 {p['dimensions']['overall']['old_correct']}→{p['dimensions']['overall']['new_correct']} (McNemar p={p['dimensions']['overall']['mcnemar_exact_p']}, Δ={p['dimensions']['overall']['delta']}); 局部正确 {p['dimensions']['local']['old_correct']}→{p['dimensions']['local']['new_correct']} (p={p['dimensions']['local']['mcnemar_exact_p']}); 联合正确 {p['dimensions']['joint']['old_correct']}→{p['dimensions']['joint']['new_correct']} (p={p['dimensions']['joint']['mcnemar_exact_p']})")
        CL.append(f"- 变化归类: {json.dumps(p['change_class_counts'], ensure_ascii=False)}")
        CL.append("")
        changes = p["sample_changes"]
        deg = [c for c in changes if c["old_overall_status"] == "correct" and c["new_overall_status"] != "correct"]
        imp = [c for c in changes if c["old_overall_status"] != "correct" and c["new_overall_status"] == "correct"]
        # prioritize local changes too
        deg_all = deg + [c for c in changes if c not in deg and c["old_local_status"] == "correct" and c["new_local_status"] != "correct"]
        imp_all = imp + [c for c in changes if c not in imp and c["old_local_status"] != "correct" and c["new_local_status"] == "correct"]
        g_old, g_new = name.split("_vs_")
        for title, lst in (("退化/丢失（旧正确→新错误/弃权或局部退化）", deg_all[:10]),
                           ("改善/挽回（旧错误/弃权→新正确或局部改善）", imp_all[:10])):
            CL.append(f"### {title}")
            CL.append("")
            if not lst:
                CL.append("（无）"); CL.append(""); continue
            for c in lst:
                sid = c["sample_id"]
                fd = first_diff_info(g_old, g_new, sid)
                CL.append(f"- `{sid}` [{c['dataset']}/{c['category']} 真值 {c['truth_overall']}/{c['truth_local']}]")
                CL.append(f"  - {g_old}: {c['old_verdict']}/{c['old_local']} (overall={c['old_overall_status']}, local={c['old_local_status']}, order={c['old_order']}, bbox={c['old_bboxes']}, iou={c['old_iou_bbox']})")
                CL.append(f"  - {g_new}: {c['new_verdict']}/{c['new_local']} (overall={c['new_overall_status']}, local={c['new_local_status']}, order={c['new_order']}, bbox={c['new_bboxes']}, iou={c['new_iou_bbox']})")
                CL.append(f"  - 归因类: overall={c['overall_change_class']}, local={c['local_change_class']}; first_diff={json.dumps(fd, ensure_ascii=False)}")
                CL.append(f"  - {g_old} report: {str(c['old_report'] or '')[:240]}")
                CL.append(f"  - {g_new} report: {str(c['new_report'] or '')[:240]}")
            CL.append("")
        CL.append("")
    CL.append("## 强证据未采纳/模型否决证据案例")
    CL.append("")
    for g in groups:
        ad = behavior[g]["adoption"]
        ids = ad["truth_tampered_strong_not_adopted_samples"] or []
        CL.append(f"### {g}: strong-not-adopted n={len(ids) if ad['truth_tampered_strong_not_adopted_samples'] is not None else 'N/A(历史导出无审计字段)'}")
        CL.append("")
        for sid in ids[:12]:
            r = recs_by_group[g][sid]
            CL.append(f"- `{sid}`: final={r['verdict']}/{r['local']}, order={r['executed_order']}, strong_audit={json.dumps(r.get('adoption_summary') or {}, ensure_ascii=False)[:500]}; report={str(r.get('report') or '')[:320]}")
        CL.append("")
    (OUT / "cases.md").write_text("\n".join(CL) + "\n", encoding="utf-8")

    # Save summary json
    summary = {
        "schema": "inference_accel_166_analysis/1", "generated_at": now_iso(),
        "groups": groups, "metrics": metrics, "behavior": behavior, "performance": performance,
        "pairs": pairs, "measurement_sets": measurement_sets,
        "historical_performance": hist_perf, "fresh_expert_stage_14142": fresh_expert,
    }
    (OUT / "analysis_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("[analyze] wrote core analysis files", flush=True)

    # ---------- EXPERIMENT_REPORT.md ----------
    # Prepare compact values for nine answers
    def mt(g):
        return metrics[g]
    def ot(g):
        return metrics[g]["overall"]
    def lt(g):
        return metrics[g]["local"]
    def jt(g):
        return metrics[g]["joint"]
    def st(g):
        return metrics[g]["spatial"]
    L = []
    A = L.append
    A("# §14.166 AD-1修复后原200图 A/C/D 深判三组完整对照实验报告")
    A("")
    A(f"- 生成时间：{now_iso()}")
    A(f"- 分支：`codex/deep-inference-acceleration`（基线 `4a0d211f`；AD-1修复提交 `bb01f818`；本轮最终文档提交见 claude_operation_log.md）；未合并 main。")
    A("- 固定清单：`sft_data/base200_full_comparison_14142_20261216/samples_200.json` 字节一致副本（sha256 `1801031b…`），原200图原顺序，4批×50（A1–A4→C1–C4→D1–D4），共600次完整深判会话。")
    A("- 环境/模型：A=正式 Transformers Python3.12.3/torch2.5.1+cu124/transformers5.14.0；C/D=独立 `/root/autodl-tmp/vllm_env_14164` vLLM0.35.0/torch2.14.0+cu130/transformers5.25.1；Qwen3-VL-8B-Instruct `0c351dd0` 原权重 BF16 greedy temperature0 non-thinking，调查2048/synthesis1024，提示词/工具协议/阈值/专家/FIRST LOOK/LAST CHECK/§14.163修复/AD-1修复/JPEG-q95/匿名路径不变；未迁入§14.145–§14.155策略，未做新200图/SFT。")
    A("")
    A("## 1. AD-1修复与验证")
    A("")
    A("- `utils/evidence_ledger.py` 修复：①显式点名专家子句（即使该子句不是结果断言，如“局部编辑证据明确（TruFor 响应0.765…）”“局部工具 trufor 已测量，其返回…”）正确更新后续逗号子句专家主语；②候选ID列表 `c1、c2、c3` 不再被顿号/逗号拆散，候选范围完整绑定；③括号内解释性候选（如“同区可靠性均低于0.3（c1为0.111…”）不把比较子句候选范围错误缩窄为c1；④合法强候选阈值比较（“响应未达0.75或可靠性未达0.60”、“响应高于0.75的候选”，含未达/未及/不满足等否定比较）识别为规则阈值而非测量值/错误候选字段。")
    A("- 新增 `tests/test_engineering_fixes_14166.py`：覆盖§14.164 C1 eb016报告/区域原因原句、§14.165 C1 SD15括号主语句、C1 MNW0814候选列表+强候选阈值句，并保留真实虚构数值、错误专家归属、错误候选、非法阈值反例。")
    A("- 回归结果：`scripts/validate_14163_offline.py` §14.163离线回归 **30/30 FP消除、16/16会话、0 unresolved、ledger candidates 0**；`tests/test_engineering_fixes_14166.py` + §14.163相关 + evidence ledger + deep review相关 **105 passed**；全量 `pytest -q` **1998 passed, 6 skipped, 2 warnings in 72.61s**。")
    A("")
    A("## 2. 历史200图与对照基线核对")
    A("")
    A("- **H1 §14.112**：`sft_data/base200_full_comparison_14142_20261216/reference_14112/{per_image.json,summary.json}`。实际为原锁定200图（同 `samples_200.json` 200/200 sample_id/顺序/真值一致，非另一套200图）；旧 Base `176b0368`、RTX4090、deep prompt 40,758 chars/1024、无§14.141独立 natural_report_v3 synthesis；原始统计156/200、弃权17、真图误报9/80、局部Tampered28/60、局部弃权16/60、局部FP12/140、bbox IoU .3196、调用532、均调用2.66、轮次5.44、elapsed总16,045.8s；原始结果保留（`reference_14112/summary.json`、`per_image.json`）。本轮按与H2/A/C/D统一口径重算H1局部correct=125/200、overall156/200、局部Uncertain总47（1条local=None按Uncertain弃权计入，已在表注说明），与历史报告总体/局部关键数一致。")
    A("- **H2 §14.142**：`sft_data/base200_full_comparison_14142_20261216/{per_image.json,summary.json}` 的 `G_auto_deep`（正式main Base `5d8e603a`、RTX4080 SUPER 32GB、3工具deep prompt 44,569 chars/2048 + 独立 synthesis natural_report_v3 1024、v2.1修正统计）：overall150/200、局部125/200、联合109/200、bbox IoU .3833/hit .5167、原summary本地Tampered33/60、FP11/140、局部弃权edited14；历史summary/per_image保留不重跑。")
    A("- H1/H2/A/C/D均同200 sample_id/真值；H1/H2配对可逐图比较（但配置/版本/GPU差异需注明）。H1/H2原始traces仅从历史git分支只读提取（不重跑模型）；摘取行为数据见 `history/H1_behavior.json`、`history/H2_behavior.json`。")
    A("- 专家缓存：main缺失的40 MNW+40 Columbia输入图及20 Columbia masks已从历史commit `fc30a6d8`原样恢复（100文件、39MB）；PROBE缓存合并§14.142 batch1–4 probes 200/200且与H2 per_image probe_score 200/200精确一致（sha `9ad7f029…`）；TruFor/PIM复用 `sft_data/five_dataset_200_20261208/cache`（详见 `expert_cache/verification.json`）200/200缓存key命中、TruFor权重sha `ac1d90e3…`/recipe `trufor-v1/trufor_ph3/0.5`、PIM权重sha `ee57e86d…`/`pim-v1`；A/C/D共享完全相同测量（TruFor npz持久值与H2 per_image最大差异3.2e-4、PIM高响应面积最大差异3.1e-5，属于数值/uint8量化差；同缓存内A/C/D完全一致）。模型只在主动调用专家时读取对应证据。")
    A("")
    A("## 3. 五组深判横向对照（H1、H2、A、C、D）")
    A("")
    A("### 3.1 总体真假判断")
    A("")
    A(md_table(["组", "n", "正确", "Accuracy", "BalAcc", "Precision", "Recall", "F1", "真图FP/80", "假→真/120", "真图弃权", "假图弃权", "总体弃权率", "非弃权准确率"],
               [[g, ot(g)["n"], ot(g)["correct"], ot(g)["accuracy"], ot(g)["balanced_accuracy"],
                 ot(g)["precision"], ot(g)["recall"], ot(g)["f1"],
                 f"{ot(g)['real_false_positive']}/{ot(g)['real_n']} ({ot(g)['real_false_positive_rate']})",
                 f"{ot(g)['fake_missed_to_real']}/{ot(g)['fake_n']} ({ot(g)['fake_missed_rate']})",
                 ot(g)["real_abstain"], ot(g)["fake_abstain"], ot(g)["abstain_rate"], ot(g)["non_abstain_accuracy"]]
                for g in groups]))
    A("")
    A("### 3.2 局部编辑判断")
    A("")
    A(md_table(["组", "局部正确", "localAcc", "Precision", "Recall", "F1", "编辑Tampered/60", "未编辑FP/140", "编辑局部弃权率", "未编辑局部弃权率", "局部测量覆盖", "已测局部正确率"],
               [[g, lt(g)["correct"], lt(g)["accuracy"], lt(g)["precision"], lt(g)["recall"], lt(g)["f1"],
                 f"{lt(g)['edited_detected']}/{lt(g)['edited_n']} ({lt(g)['edited_detection_rate']})",
                 f"{lt(g)['local_false_positive']}/{lt(g)['unedited_n']} ({lt(g)['local_false_positive_rate']})",
                 lt(g)["edited_abstain_rate"], lt(g)["unedited_abstain_rate"],
                 f"{lt(g)['local_measure_coverage']} ({lt(g)['local_measure_coverage_n']}/200)",
                 f"{lt(g)['local_accuracy_among_measured']} ({lt(g)['local_correct_among_measured']}/{lt(g)['local_measure_coverage_n']})"]
                for g in groups]))
    A("")
    A("### 3.3 联合判断与Uncertain组合")
    A("")
    A(md_table(["组", "同时正确", "同时正确率", "总体正确局部未对", "总体未对局部正确", "两者均未对", "均Uncertain", "总体Uncertain(总)", "局部Uncertain(总)", "总体正确局部弃权", "总体弃权局部正确"],
               [[g, jt(g)["both_correct"], jt(g)["both_correct_rate"],
                 jt(g)["overall_correct_local_not_correct"], jt(g)["overall_not_correct_local_correct"],
                 jt(g)["both_not_correct"], jt(g)["both_abstain"],
                 jt(g)["overall_abstain_total"], jt(g)["local_abstain_total"],
                 jt(g)["overall_correct_local_abstain"], jt(g)["overall_abstain_local_correct"]]
                for g in groups]))
    A("")
    A("3×3组合矩阵（overall状态×local状态，含error与abstain细分）见 `five_group_comparison.md` §3及 `five_group_comparison.json`。")
    A("")
    A("### 3.4 空间定位")
    A("")
    A(md_table(["组", "全部编辑bbox/mask/hit", "判Tampered n/bbox/mask/hit", "Uncertain保留框 n/有框n/bbox/mask", "未编辑Uncertain保留框样本数"],
               [[g, f"{st(g)['all_edited_iou_bbox']}/{st(g)['all_edited_iou_mask']}/{st(g)['all_edited_bbox_hit_rate']}",
                 f"{st(g)['true_tampered_n']}/{st(g)['true_tampered_iou_bbox']}/{st(g)['true_tampered_iou_mask']}/{st(g)['true_tampered_bbox_hit_rate']}",
                 f"{st(g)['uncertain_retained_edited_n']}/{st(g)['uncertain_retained_with_region_n']}/{st(g)['uncertain_retained_iou_bbox']}/{st(g)['uncertain_retained_iou_mask']}",
                 st(g)["unedited_uncertain_with_retained_regions_n"]]
                for g in groups]))
    A("")
    A("口径：本200图含60张真编辑图（40真实底图编辑+20 AI生成底图编辑），全部编辑图zero-imputed分母60；无有效区域/未输出框记0；命中=best bbox IoU≥0.1；mask-pixel IoU=预测bbox栅格化mask与真值mask的IoU；Uncertain保留候选框按模型最终Uncertain时仍输出的suspicious_regions统计。")
    A("")
    A("### 3.5 分数据集与四类图片类型")
    A("")
    A("完整分项表见 `five_group_comparison.md` §5（每组的GenImage/MNW/AutoSplice/Columbia/EditBench与真实未编辑/纯AI生成/真实底图篡改/AI生成底图篡改）。")
    A("")
    A("## 4. 逐图配对差异与统计检验")
    A("")
    A("| pair | 总体旧→新/Δ/p | 局部旧→新/Δ/p | 联合旧→新/Δ/p | 总体变化大类 | 局部变化大类 | 标签变化/bbox变化 |")
    A("|---|---|---|---|---|---|---|")
    for name, p in pairs.items():
        d = p["dimensions"]
        def cell(dim):
            x = d[dim]; bs = x["bootstrap"]
            return f"{x['old_correct']}→{x['new_correct']} Δ{x['delta']} p={x['mcnemar_exact_p']} CI[{bs['ci95_low']},{bs['ci95_high']}]"
        A(f"| {name} | {cell('overall')} | {cell('local')} | {cell('joint')} | {json.dumps(p['change_class_counts']['overall'], ensure_ascii=False)} | {json.dumps(p['change_class_counts']['local'], ensure_ascii=False)} | {p['changed_counts']['overall_label_changed_n']}/{p['changed_counts']['bbox_changed_n']} |")
    A("")
    A("- McNemar为双侧精确二项检验；bootstrap为配对样本级10,000次(seed 20261221)，置信区间为Δ(new−old)的2.5%–95%分位；H1 vs H2不能完全归因模型（版本/提示/GPU/配置不同）；C组只跑一次，其运行波动性参考§14.162–§14.165历史重复性数据，不能将C单次与A差异直接归因为固定退化。")
    A("- 关键退化/改善样本、first divergence（实际trace model_calls原始输出首次不同调用/轮次/字符位置）、报告片段与强证据未采纳案例见 `cases.md` 与 `paired_stats.json`。")
    A("")
    att_path = OUT / "case_attribution_stats.json"
    if att_path.exists():
        att = load_json(att_path, {}) or {}
        A("### 4.1 首次分歧与变化归因统计")
        A("")
        A(md_table(["pair", "变化/状态变化样本", "总体标签变", "局部标签变", "bbox变", "首调同prompt且call0分歧", "首调prompt不同或call>0分歧", "同工具路径局部标签变", "任一证据非pass", "format_retry不同", "order不同"],
                   [[k, v["n_changed_or_status"], v["changed_overall_label"], v["changed_local_label"], v["changed_bbox"],
                     v["first_diff_equal_prompt_at_call0"], v["first_diff_prompt_diff_or_call>0"],
                     v["same_order_same_tools_local_changed"], v["evidence_nonpass_either"],
                     v["format_retry_diff_either"], v["order_diff"]]
                    for k, v in att.items()]))
        A("")
        A("- 归因口径：first diff取自实际trace `metadata.model_calls[].raw_output`。A vs D：113/115个变化样本首调prompt一致且call0原始输出即分歧，结合§14.164/§14.165 BI on固定请求/Agent 12/12确定性，属于**后端固定输出偏移**而非随机波动。A vs C：105/106同样首调prompt一致、call0即分歧，但C为单次BI off运行，结合§14.165 C1/C2重复（总体标签一致49/60、raw/token 0/60）及§14.164固定请求BI off token一致27/150=18%，差异是**vLLM共享运行时偏移+BI off运行非确定性**的混合（且C与D在21个样本上输出相同而与A不同），不能直接归因为固定退化。C vs D：同环境同prompt仅BI开关，110/113变化样本首调prompt一致、call0即分歧，属于BI off/on数值路径差异。H2 vs A：106/115变化样本首调prompt一致即输出分歧，反映工程版本/运行环境（RTX4080→4090/后端/基础提交）差异；H1 vs H2、H1 vs A首调prompt本身不同（0个same），主要来自旧Base/prompt/无独立synthesis。")
        A("- 同工具路径（order相同）仍发生局部标签改变：A vs D 51例、A vs C 45例、C vs D 58例、H2 vs A 49例、H1 vs H2 30例，说明大量差异不是工具调用顺序/专家测量不同，而是**模型证据采纳/裁决融合**对同一测量在不同token轨迹下的不同解读；含controller修正/格式重试不同者A-D 21例、A-C 21例、C-D 14例。")
        A("")
        A("### 4.2 代表性个案与归因（对话/工具证据/最终报告对照，完整列表见 `cases.md`）")
        A("")
        A("- **后端固定输出偏移（A vs D/C，同证据不同裁决）**：`mnw__DIV2K_valid_HR__0896__q95`（真值Real/Not tampered）— H1/H2/A均Real/Not tampered正确；C与D均Fake/Tampered并输出bbox `[192,799,933,1000]`，A→D首次分歧在turn1/call0字符106（prompt SHA相同）；相同PROBE低分0.0269、TruFor 0.5019与相同c1证据下，A报告称响应区域“与原图内容吻合”判Not tampered，C/D将c1视为强响应判Tampered，导致未编辑真图FP。`columbia__canong3_canonxt_sub_25__edited`（真值Fake/Tampered）— H1/H2/A/C均Fake/Tampered且bbox `[0,0,1000,490]`与真值高IoU(~0.997)；D为Real/Uncertain、bbox空，报告称“无具体结构可解释其位置和形状”并触发强候选未采纳（strong_candidates_not_adopted=1）。`autosplice__60340__authentic`（真值Real/Not tampered）— H1/H2/A/C正确Real/Not tampered；D为Uncertain/Not tampered，报告称“未建立真实确证”，属D固定偏移导致的correct→abstain（同prompt call0字符95分歧），无tool差异或证据检查失败。")
        A("- **证据采纳/融合差异（强证据被肉眼/原图自然外观否决）**：`autosplice__71618__edited`（真值Fake/Tampered）— H1/H2正确Fake/Tampered且bbox `[289,0,703,296]`；A为Real/Uncertain（保留同bbox）、C/D为Real/Uncertain或Real/Not tampered，三组均strong_candidates_not_adopted=1；A调用probe+trufor+pim，报告承认TruFor/PIM在鱼头部高响应但称“原图内容自然，无具体结构能解释热区，无法确认”，属**模型证据融合/否决强证据**而非专家未测。`eb_gen_111_sawfish__edited`（真值Fake/Tampered）— H1 Uncertain/Not tampered、H2 Uncertain/Uncertain、A Uncertain/Uncertain（均未采纳强候选；A报告称TruFor/PIM右下角水印区域强响应“可被水印结构解释”），C/D为Real/Not tampered（直接否决），展示同一共享强测量下不同后端的采纳/弃权差异。`eb_gen_043_letter_style_painting__edited`（真值Fake/Tampered）— H2正确Fake/Tampered bbox `[915,864,1000,993]`；A/C/D均Fake/Not tampered且强候选未采纳（A strong=2且strong_not_adopted_not_discussed=2，C/D strong=1），报告把右下角水印视为非内容结构；属强证据/排除规则与融合策略问题。`columbia__nikond70_canonxt_sub_07__edited`（真值Fake/Tampered）— H1/A/C错判Real/Not tampered（A/C报告称书脊模糊可解释，strong未采纳=1），H2/D正确Fake/Tampered bbox `[778,0,1000,682]`；A→D call0字符78分歧、相同prompt/证据，说明采纳差异可跨后端摆动。")
        A("- **专家误判/定位偏差与工具限制**：`genimage__Real__83014981-96c4-4799-a074-22552aff84e3__q95`（真值Real/Not tampered）A误判Fake/Tampered bbox `[534,926,833,1000]`（TruFor异常图高响应高可靠性被采纳），D正确Real/Not tampered（称原图可解释）；`columbia__nikond70_canonxt_sub_07__edited`的bbox `[778,0,1000,682]`与真值高IoU说明部分失败是采纳/否决而非定位错误；`autosplice__71618__edited` A保留相同bbox `[289,0,703,296]`但结论为Real/Uncertain，属结论/采纳而非定位。")
        A("- **运行非确定性 vs 固定偏移（C组）**：C单次运行相对A/D出现26个A==D但C不同的样本（如`autosplice__64375__edited` A/D正确Fake/Tampered而C Fake/Uncertain；`columbia__canonxt_kodakdcs330_sub_18__authentic` A/D正确Real/Not tampered而C Uncertain/Not tampered；`mnw__Google_Imagen4__Google_Imagen4_71976a05222e4b96a8961153e__q95` A/D Fake/Uncertain而C误判Fake/Tampered），与§14.165 C1/C2逐样本标签/原文变化一致，支持BI off不确定性；同时C与D在21个样本上相同而A不同，说明vLLM后端共享偏移也贡献C-A差异，不能把C单次所有差异归为随机。D单次本实验不直接证明自身重复，但§14.165 D1/D2逆序12/12一致、§14.164 BI on 12图4轮固定一致提供跨会话重复性证据；本轮未再重复D全200图。")
        A("- **格式/证据检查/控制器干预**：600次会话0推理失败；A/C/D证据非pass分别6/6/4次（failed 4/4/3，pass_after_correction 2/2/1），finding kinds以`unsupported_rule_threshold`、`fabricated_value`（合法强档阈值措辞）、`misattributed_value`（四舍五入/字段口径）为主，另有`structured_region_citation`/`fabricated_expert_result`；大部分为检查器启发式残留误报（如“接近阈值（0.580）”“未达到强档（0.75）”“低于阈值（0.4109）”），未改变最终标签但触发控制器纠错回合；详见§5及KNOWN_ISSUES。真正由工具/专家误差或证据采纳导致的差异需与这些控制器修正区分。")
    A("")
    A("## 5. 专家自主调用与裁决过程")
    A("")
    A(md_table(["组", "PROBE/TruFor/PIM", "总调用/均", "首调(P/T/P)", "单/双/三调用", "均轮次", "PIM首调/复核/总(after_trufor)", "LAST CHECK触发样本/次数/补测", "格式重试/截断/重复/结构修复", "证据失败/非pass", "最终标签冲突finding", "证据finding kinds", "vvf", "预算耗尽", "独立synthesis完成"],
               [[g, f"{behavior[g]['tool_calls'].get('probe',0)}/{behavior[g]['tool_calls'].get('trufor',0)}/{behavior[g]['tool_calls'].get('pim',0)}",
                 f"{behavior[g]['total_expert_calls']}/{behavior[g]['mean_expert_calls']}",
                 f"{behavior[g]['first_tool_counts'].get('probe',0)}/{behavior[g]['first_tool_counts'].get('trufor',0)}/{behavior[g]['first_tool_counts'].get('pim',0)}",
                 "/".join(str(behavior[g]['call_count_distribution'].get(str(k),0)) for k in (1,2,3)),
                 behavior[g]["model_turns_mean"],
                 f"{behavior[g]['pim']['first_n']}/{behavior[g]['pim']['after_other_n']}/{behavior[g]['pim']['total_calls']} (after_trufor={behavior[g]['pim']['after_trufor_n']})",
                 f"{behavior[g]['last_check']['triggered_samples_n']}/{behavior[g]['last_check']['total_checks']}/{behavior[g]['last_check']['followup_samples_n']}",
                 f"{behavior[g]['format']['format_retry_total']}/{behavior[g]['format']['truncated_calls_total']}/{behavior[g]['format']['repetition_degenerate_calls_total']}/{behavior[g]['format']['structure_repairs_total']}",
                 f"{behavior[g]['evidence_check'].get('failed_sessions',0)}/{behavior[g]['evidence_check']['nonpass_sessions']}",
                 behavior[g]["evidence_check"].get("label_report_conflict_n",0),
                 str(behavior[g]["evidence_check"]["finding_kind_counts"])[:80],
                 behavior[g]["verdict_validation_failed_n"], behavior[g]["budget_exhausted_n"],
                 f"{behavior[g]['synthesis']['completed_n']}/{behavior[g]['synthesis']['completed_rate']}" if behavior[g]["synthesis"]["available"] else "N/A"]
                for g in groups]))
    A("")
    A("局部证据采纳审计（真值Tampered 60张；强候选按审计字段）：")
    A("")
    A(md_table(["组", "局部已测", "采纳Tampered", "已测未采纳", "强候选样本", "强候选未采纳样本", "强未采纳样本列表(前12)"],
               [[g, behavior[g]["adoption"]["truth_tampered_local_measured_n"],
                 behavior[g]["adoption"]["truth_tampered_adopted_tampered_n"],
                 behavior[g]["adoption"]["truth_tampered_measured_not_adopted_n"],
                 behavior[g]["adoption"]["truth_tampered_strong_present_n"],
                 behavior[g]["adoption"]["truth_tampered_strong_not_adopted_n"],
                 ", ".join((behavior[g]["adoption"]["truth_tampered_strong_not_adopted_samples"] or [])[:12]) or ("N/A" if behavior[g]["adoption"]["truth_tampered_strong_not_adopted_samples"] is None else "无")]
                for g in groups]))
    A("")
    A("共享专家测量子集上的最终裁决（TruFor响应高且同区可靠性≥0.60 n=57；TruFor&PIM同区双专家高响应n=109；PIM高响应）：")
    A("")
    for key, label in [("trufor_high_response_high_reliability", "TruFor高响应+高可靠性(>=0.60)"),
                       ("trufor_pim_high_same_region", "TruFor&PIM同区双专家高响应"),
                       ("pim_high_response", "PIM高响应")]:
        ms = measurement_sets.get(key)
        if not ms:
            continue
        A(f"**{label}（n={ms['n']}，真编辑/未编辑={ms['truth_edited_n']}/{ms['truth_unedited_n']}）**")
        A("")
        A(md_table(["组", "最终Tampered/率", "Not tampered", "Uncertain", "真编辑检出/率", "未编辑FP/率"],
                   [[g, f"{ms['groups'][g]['final_tampered_n']}/{ms['groups'][g]['final_tampered_rate']}",
                     ms['groups'][g]["final_not_tampered_n"], ms['groups'][g]["final_uncertain_n"],
                     f"{ms['groups'][g]['truth_edited_detected_tampered']}/{ms['groups'][g]['truth_edited_detected_rate']}",
                     f"{ms['groups'][g]['truth_unedited_fp']}/{ms['groups'][g]['truth_unedited_fp_rate']}"]
                    for g in groups if g in ms["groups"]]))
        A("")
    A("重点问题回答（基于上表及 `behavior_adoption.md`，数值为200图实测）：")
    A("")
    A("1. **不同推理后端是否影响模型自主选择专家**：会轻微影响但总体路径高度一致。总调用A/C/D=411/410/412（均值2.055/2.050/2.060），H2=417(2.085)、H1=532(2.660)；首调PROBE/TruFor/PIM：A 189/11/0、C 193/7/0、D 194/6/0（H2 193/7/0、H1 198/2/0）；单/双/三专家样本：A 11/167/22、C 7/176/17、D 6/176/18；PIM全部为第三位、100%在TruFor之后（A/C/D 22/17/18样本，H2 24，H1 134），无PIM首调。A/C/D与D/H2差异主要体现在少数样本是否调用PIM或跳过PROBE先调TruFor；配对order变化A→D 30例、A→C 29例、C→D 25例、H2→A 32例，说明后端token轨迹影响少量补测/复核路径。")
    A("2. **TruFor高响应、高可靠性证据采纳**：共享子集TruFor high_response且同区reliability>=0.60共n=57（真编辑31/未编辑26）。最终判Tampered/真编辑检出/未编辑FP：A 28 (49.1%) / 24/31 (77.4%) / 4/26 (15.4%)；D 26 (45.6%) / 23/31 (74.2%) / 3/26 (11.5%)；C 25 (43.9%) / 21/31 (67.7%) / 4/26；H2 26 (45.6%) / 22/31 (71.0%) / 4/26；H1 24 (42.1%) / 20/31 (64.5%) / 4/26。即使该高响应高可靠子集仍有约9-12例Uncertain及20-22例Not tampered（A为20 Not tampered+9 Uncertain=29/57未判Tampered），真编辑中7-11例未采纳为Tampered，说明瓶颈在模型采纳/融合而非专家未测；A在该子集真编辑检出最高(77.4%)但仍不充分，强候选未采纳审计见§5采纳表与§4.2。")
    A("3. **两位局部专家同区响应如何裁决**：共享测量TruFor&PIM高响应同区n=109（真编辑50/未编辑59）。最终Tampered/真编辑检出/未编辑FP：A 38 (34.9%) / 33/50 (66.0%) / 5/59 (8.5%)；C 35 (32.1%) / 28/50 (56.0%) / 7/59 (11.9%)；D 32 (29.4%) / 28/50 (56.0%) / 4/59 (6.8%)；H2 39 (35.8%) / 31/50 (62.0%) / 8/59 (13.6%)；H1 34 (31.2%) / 27/50 (54.0%) / 7/59 (11.9%)。candidate_adoption_audit中two_local_same_region_support样本数H2/A/C/D=7/8/5/3，但并非全部被采纳（如`autosplice__71618__edited` A/C/D均未采纳，`eb_gen_111_sawfish__edited` A/C/D不同）；双专家同区强响应仍有17-22/50真编辑未判Tampered，且部分未编辑被判Tampered，说明同区双证据并未稳定转化为Tampered裁决。")
    A("4. **PIM复核是否挽回漏检或减少误报**：PIM在所有组均为TruFor/Probe之后的第三位复核，调用样本A22/C17/D18/H2 24/H1 134。PIM调用子集整体正确率明显偏低（A 12/22=54.5%、C 8/17=47.1%、D 13/18=72.2%、H2 9/24=37.5%），主要为困难/模糊样本；PIM调用子集真编辑检出A 2/6(33.3%)、C 2/3(66.7%)、D 0/2(0%)、H2 0/2(0%)，未调用子集真编辑检出A 33/54(61.1%)、C 27/57(47.4%)、D 30/58(51.7%)、H2 33/58(56.9%)；A PIM调用子集未编辑FP 0/16、D 1/16(6.25%)，C 2/14(14.3%)。H2历史pre/post字段仅24次复核中0例verdict改变、2例局部改变（`columbia__canonxt_kodakdcs330_sub_05__authentic`与`columbia__canong3_nikond70_sub_07__authentic`，均为Real/Not tampered真实未编辑最终），未观察到新增Tampered挽回或总体改变；A/C/D无pre/post字段。结论：PIM复核收益有限，主要用于困难/矛盾复核，不能依赖其系统性挽回漏检或降FP。")
    A("5. **模型是否因肉眼观察不到编辑而否决强证据**：是，且是核心瓶颈。真编辑60中强候选存在样本A30/C32/D31/H2 31，强候选未采纳样本A6/C9/D8/H2 7（H1无审计字段）；未采纳归因含specific_rule_hit/exclusion_basis_only/other_reference/not_discussed。报告原文反复以“原图内容自然”“无具体结构能解释热区”“水印结构可解释/非内容结构”“无明显可见编辑痕迹”为由保留Not tampered或Uncertain（如`autosplice__71618__edited`：TruFor+PIM在鱼头部高响应，A仍Real/Uncertain、C Real/Uncertain、D Real/Not tampered；`eb_gen_111_sawfish__edited`、`eb_gen_018_letter_style_real__edited`、`eb_gen_043_letter_style_painting__edited`等），其中部分水印/自然结构理由可能符合既有排除规则，但当真实Tampered被肉眼/自然外观否决即造成漏检；需区分合理排除规则与过度肉眼否决，策略优化应聚焦强证据采纳与融合（§4.2）。")
    A("6. **额外调用专家的收益与成本**：按最终调用数分层：1专家样本（A11、C7、D6、H2 7）总体正确率均100%（多为容易真/生成样本）；2专家样本总体正确率A 139/167=83.2%、C 141/176=80.1%、D 141/176=80.1%、H2 134/169=79.3%；3专家（含PIM）样本总体正确率A 12/22=54.5%、C 8/17=47.1%、D 13/18=72.2%、H2 9/24=37.5%（H1 101/134=75.4%），且耗时显著更高（A均值77.8→106.4s，C71.5→89.5s，D147.2→174.6s）。3专家子集正确率低主要是选择偏差（模型只在困难/不确定处补测PIM），不能据此做因果推断；额外PIM调用在当前并未证明平均增益，而对已高响应强候选样本继续调用PIM也未改善采纳（强未采纳分别6/9/8）。成本上相对固定三专家E（600调用/均3）自主A/C/D均约410-412调用（节省约31%调用）且FP 10/13/8远低于E 38/140；但相对固定双专家D_fixed_dual（400调用/均2）无调用节省（A/C/D均约2.05，PIM仅覆盖9-11%样本），且A局部正确130低于固定双150（因未编辑局部弃权35 vs 12）；固定三TP43/60高于A35但FP38且总体153低于A162。故额外调用收益取决于是否把有限补测用于带来采纳改变的样本，单纯增加调用不等于增益。")
    A("")
    A("## 6. 历史七组扩展横向对照")
    A("")
    A(md_table(["组", "总体正确/率", "总体弃权", "总体P/R/F1", "BalAcc", "局部正确/率", "局部TP/FP", "局部编辑弃权", "局部P/R/F1", "调用总数/均", "均轮次", "耗时总/均s"],
               [[r["group"], f"{r['overall_correct']}/{r['overall_accuracy']}" if r["overall_applicable"] else "N/A",
                 r["overall_abstain"] if r["overall_applicable"] else "N/A",
                 f"{r['overall_precision']}/{r['overall_recall']}/{r['overall_f1']}" if r["overall_applicable"] else "N/A",
                 r["overall_balanced_accuracy"] if r["overall_applicable"] else "N/A",
                 f"{r['local_correct']}/{r['local_accuracy']}" if r["local_applicable"] else "N/A",
                 f"{r['local_tp']}/{r['local_fp']}" if r["local_applicable"] else "N/A",
                 r["local_abstain_edited"] if r["local_applicable"] else "N/A",
                 f"{r['local_precision']}/{r['local_recall']}/{r['local_f1']}" if r["local_applicable"] else "N/A",
                 f"{r['calls_total']}/{r['calls_mean']}" if r["calls_total"] is not None else "N/A",
                 r["model_turns_mean"], f"{r['elapsed_total_s']}/{r['elapsed_mean_s']}"]
                for r in seven_rows]))
    A("")
    A("- 单专家按实际任务能力：A_probe只有总体真假（147/200，Acc .735，BalAcc .7625），局部N/A；B_trufor只有图级异常分数>=0.5的局部检测口径（local correct163/200，Acc .815，TP39/60=Recall .65，FP16/140=.114，P/R/F1 .709/.650/.678；总体N/A）；C_pim无图级分数/无正式local裁决，局部/总体N/A；F_fast无局部分项/bbox/独立synthesis（overall160/200，Acc .80，BalAcc .802；历史快判summary口径）；历史与当前耗时因GPU/缓存/后端/提示/版本不同分开报告，不可直接相减。")
    A("- **当前深判 vs 单专家**：总体A162/200高于A_probe147/200 +15例(+7.5pp)，H1 156、H2 150、C156、D160也均高于单PROBE，但H2仅+3例；局部上B_trufor阈值规则163/200高于所有深判（A130、H1/H2 125、C128、D127），且Recall .65高于A .583（A TP35 vs B39）但B FP16/140高于A10/140；深判局部F1 A .6667略低于B .6783，D .6122/C .5686/H2 .6346更低。深判加入TRUFOR+PIM权威融合、局部/总体联合裁决、bbox定位、证据链/独立synthesis和拒答能力，但**并非在所有单一指标上强于单专家**；相对PROBE总体提升，相对TruFor局部检出不如阈值规则。")
    A("- **vs 固定双/三专家与调用成本**：D_fixed_dual（probe+trufor固定，调用400/均2）总体161/200、局部正确150/200（TP34/FP12；未编辑局部弃权12/140）——与A总体162相近(+1)，局部正确比A130高20例（主要来自未编辑样本弃权35 vs 12），但固定双无PIM自动补测/自主性（固定工具池probe+trufor），且其局部正确优势主要来自未编辑样本更少弃权。E_fixed_triple（三工具固定，调用600/均3）总体153、局部TP43/60但FP38/140，召回高而误报大。自主深判A/C/D总体162/156/160、局部130/128/127、调用均2.05（相对固定三节省约31%，相对固定双无节省），未编辑FP10/13/8低于固定三38、D_fixed_dual12（A与D与固定双接近）。结论：自主深判不支配固定双专家（总体持平、局部正确较低、调用相同），相对固定三专家以更低FP/更少调用换较低编辑召回；其实际价值在自主选择补测(仅9-11%样本PIM)、总体/局部联合裁决、bbox/解释/独立synthesis，但受强证据未采纳、未编辑局部高弃权与定位瓶颈限制。")
    A("- **深判 vs 快判F_fast**：F_fast总体160/200、无局部分项/bbox/解释；深判A162仅+2例、D160持平、C/H1 156、H2 150低于快判，说明深判当前总体真假增益有限；主要增益是局部编辑判断、bbox/mask定位、工具证据链、调查/结案流程、可拒答/解释与独立synthesis。代价是调用/轮次/耗时增加（本轮A/C/D总墙钟相对快判历史仅背景参照，GPU/后端不同不可直接比较）。")
    A("- **当前工程修复是否改善历史正式深判**：H2→A总体150→162 (+12/+6pp, McNemar p=.029, CI[+1,+11]pp) 是唯一达到统计显著的主要配对增益；局部125→130(p=.609)、联合109→115(p=.497)未显著，bbox IoU .383→.360、hit .517→.500略低；A总体/局部/联合点估计均高于H2，且总体弃权25→16、局部编辑弃权14→6。该改善混合了§14.163/AD-1工程修复、运行环境（RTX4090 vs RTX4080 SUPER 32GB）与base/配置差异，不能全部归因工程修复。")
    A("")
    A("## 7. 推理速度、资源与1000图估算")
    A("")
    if performance:
        A(md_table(["组", "总墙钟s", "冷启动s", "模型加载s", "批墙钟s", "图/h总/批", "单图摊销总s", "会话均值/P50/P95/max(调整)s", "输入/输出tokens", "TTFT均值s", "Prefix命中server", "GPU util均值/max%", "峰值显存MB", "KV max%", "synthesis总s", "相对A总/批加速"],
                   [[g, performance[g]["total_wall_s"], performance[g]["cold_start_s"], performance[g]["model_load_s"],
                     performance[g]["batch_wall_s"],
                     f"{performance[g]['images_per_hour_total_wall']}/{performance[g]['images_per_hour_batch_wall']}",
                     performance[g]["amortized_total_wall_s_per_image"],
                     f"{performance[g]['session_latency_adjusted_mean_s']}/{performance[g]['session_latency_adjusted_p50_s']}/{performance[g]['session_latency_adjusted_p95_s']}/{performance[g]['session_latency_adjusted_max_s']}",
                     f"{performance[g]['total_input_tokens']}/{performance[g]['total_output_tokens']}",
                     performance[g]["ttft_mean_s"],
                     (performance[g].get("prefix_cache") or {}).get("server_hit_ratio"),
                     f"{performance[g]['gpu_util_mean']}/{performance[g]['gpu_util_max']}",
                     performance[g]["gpu_mem_used_mb_max"],
                     (performance[g].get("kv_cache") or {}).get("kv_cache_usage_perc_max"),
                     performance[g]["synthesis_elapsed_total_s"],
                     (f"{rnd((performance.get('A') or {}).get('total_wall_s',0)/performance[g]['total_wall_s']) if 'A' in performance else None}/"
                      f"{rnd((performance.get('A') or {}).get('batch_wall_s',0)/performance[g]['batch_wall_s']) if 'A' in performance else None}")]
                    for g in ("A", "C", "D") if g in performance]))
        A("")
        A("资源/调度/长尾/Prefix/KV/server聚合见 `performance_resources.md` 与 `performance_resources.json`。")
        A("")
        A("1000图估算（缓存测量口径；真实在线专家另加专家冷测量成本）:")
        A("")
        A(md_table(["组", "200图实测总墙钟s", "1000图稳态外推h(缓存测量)", "1000图总墙钟线性外推h"],
                   [[g, performance[g]["total_wall_s"], performance[g]["estimate_1000_cached_hours"],
                     performance[g]["estimate_1000_totalwall_linear_hours"]] for g in ("A","C","D") if g in performance]))
        A("")
        if fresh_expert:
            A(f"- 真实在线专家口径：§14.142记录200图全三专家冷测量总耗时{fresh_expert['total_s']}s（PROBE {fresh_expert['probe_elapsed_s_total']}s/TruFor {fresh_expert['trufor_elapsed_s_total']}s/PIM {fresh_expert['pim_elapsed_s_total']}s，均{fresh_expert['per_image_s']}s/图），1000图线性约{rnd(fresh_expert['total_s']*5/3600.0,3)}h；本轮A/C/D共享已有200图缓存，agent内expert_inference仅为缓存读取（约毫秒级）。若部署到新图，必须把新图专家测量（或仅实际调用子集）与agent推理成本相加。")
        if expert_online_est:
            A("")
            A("按各组实际调用专家子集估算在线专家冷测量附加成本（粗估，单工具均值取自§14.142冷测量）：")
            A("")
            A(md_table(["组", "实际测过样本P/T/P", "额外200图s", "额外单图s", "1000图缓存+在线专家h"],
                       [[g, "/".join(str(expert_online_est[g]["measured_samples_by_tool_in_group"].get(t,0)) for t in ("probe","trufor","pim")),
                         expert_online_est[g]["online_expert_extra_200_s"],
                         expert_online_est[g]["online_expert_extra_per_image_s"],
                         expert_online_est[g]["estimate_1000_cached_plus_online_expert_hours"]]
                        for g in ("A","C","D") if g in expert_online_est]))
    A("")
    A("历史耗时（H1 §14.112 RTX4090旧Base；H2 §14.142 RTX4080 SUPER 32GB fresh cache；与当前RTX4090/缓存/后端/提示不同，仅背景参照）：")
    A("")
    A(f"```json\n{json.dumps(hist_perf, ensure_ascii=False, indent=1)}\n```")
    A("")
    A("## 8. 九个问题回答")
    A("")
    A("1. **当前工程修复后的A组相比两次历史深判结果有何变化？** A相对H1(§14.112)：总体156→162（+6，Δ=+0.030，McNemar p=0.286，bootstrap 95%CI[-0.015,+0.080]），局部125→130（Δ=+0.025，p=0.625，CI[-0.055,+0.105]），联合111→115（Δ=+0.020，p=0.699）；方向改善但均未达显著（n=200）。A相对H2(§14.142 G_auto_deep)：总体150→162（+12，Δ=+0.060，p=0.029，CI[+0.010,+0.110]，统计显著），局部125→130（Δ=+0.025，p=0.609，CI[-0.05,+0.10]），联合109→115（Δ=+0.030，p=0.497）；全部编辑bbox IoU .3833→.3600（Δ-.0233，CI[-.0915,+.0405]），hit .5167→.5000（p=1.0），空间定位未显著改善/略低；但总体弃权25→16、编辑局部弃权14→6。即当前A相对H2在总体真假上有6pp统计显著提升，局部/联合/定位无显著变化；变化包含§14.163+AD-1工程修复、RTX4090 vs RTX4080 SUPER硬件/运行时及base/配置差异（H1还差旧Base/prompt/无独立synthesis），不能全部归因工程修复。逐图见§4、`cases.md`。")
    A("2. **§14.165中A组的准确率优势能否在200图上保持？** 方向在点估计上保持但统计上不显著。§14.165 60图：A53/60 vs C1 50/C2 48/D1 48。本轮200图：总体A162(0.810) > D160(0.800) > C156(0.780)；局部A130(0.650) > C128(0.640) > D127(0.635)；联合A115 > C114 > D113；全部编辑bbox IoU A .360 > C .3355/D .332，hit A .500 > D .450/C .433。配对检验：A→C总体Δ-3pp(p=.210,CI[-7,+1]pp)、局部Δ-1pp(p=.883)、联合p=1.0；A→D总体Δ-1pp(p=.824,CI[-5.5,+3.5]pp)、局部Δ-1.5pp(p=.804)、联合p=.894；均不显著。D的总体/局部点估计已逼近A，C单次且不可复现。结论：200图上A仍是总体/局部/联合/定位的点估计最高组，但相较C/D的优势幅度缩小且未通过统计显著检验；不能宣称A显著优于C/D，只能作为正式权威基线首选（详见Q3-Q5）。")
    A("3. **D组固定输出偏移是否造成具有统计及实际意义的性能下降？** 200图上未观察到统计显著下降。A→D：总体162→160（Δ-1pp，McNemar p=.824，CI[-5.5,+3.5]pp）；局部130→127（Δ-1.5pp，p=.804，CI[-9.5,+6.5]pp）；联合115→113（Δ-1pp，p=.894）；全部编辑bbox IoU .360→.332（Δ-2.8pp，CI[-9.7,+3.6]pp），mask .323→.291，hit .50→.45（p=.549）；D真实图FP7 vs A8，假→真18 vs14，编辑检出30 vs35，未编辑FP8 vs10。逐图有27个总体标签、74个局部标签、26个bbox改变（同prompt call0固定偏移确定性差异），个案双方向存在（D改善如`columbia__nikond70_canonxt_sub_07__edited`由A错判Real/Not tampered变正确Fake/Tampered；D退化如`columbia__canong3_canonxt_sub_25__edited`由A正确Fake/Tampered变Real/Uncertain、`autosplice__60340__authentic`由A正确Real变Uncertain），净效应接近零/点估计略负。实际意义：固定偏移真实且可复现（§14.164 12图4轮与§14.165 D1/D2 12/12一致；本轮D单次不能自身重复证明），聚合定位略低；但CI上限仍可容纳约5.5pp总体/9.5pp局部的真实下降，200图不足以证明等价，正式科研若要求与A逐样本可比或保守不能把差异视为零。")
    A("4. **C组的速度优势是否值得承担不可复现性？** 本轮C总墙钟3772.975s vs A15836.123s（4.197×总墙钟，4.240×批墙钟；C 190.8图/h vs A 45.5图/h）；D 7695.762s（相对A 2.058×总/2.072×批）。1000图缓存测量外推C 5.20h、D 10.63h、A 21.98h；按实际测过专家子集加在线专家冷测量粗估C 7.53h、D 12.97h、A 24.32h。C的代价/收益：C总体156 vs A162（A−C +6pp, p=.210）、局部128 vs130，点估计略低但非显著；但其不可复现性已在多次历史实验反复观察：§14.165 C1/C2 60图总体标签一致仅49/60、局部43/60、联合38/60、原始文本/生成token 0/60；§14.162旧vLLM0.13三轮40图标签全一致15/40=37.5%；§14.164固定请求BI off两两token一致27/150=18%、全条件token一致0/10；本轮C单次相对A/D有26个A=D≠C样本且与D共享21个C=D≠A样本，说明vLLM共享偏移+BI off数值非确定性混合。故C的速度优势只值得用于日常开发批量探索/筛选，不值得作为正式科研评测权威后端；若需加速且要求可复现必须用D（BI on）并接受其相对A固定偏移。")
    A("5. **三组中哪一种最适合正式科研评测，哪一种适合日常开发？** 正式科研评测：首选A（Transformers原始串行，最贴近现有正式基线、完全自洽可审计，本轮总体162/局部130/联合115均为最高点估计，且无固定后端偏移）；如果后续确认需要vLLM 2×加速且团队接受“D与A不是逐样本等价、仅作为声明的加速后端变体”，可选择D（BI on，历史重复性100%，本轮相对A总墙钟2.06×，200图总体-1pp/局部-1.5pp不显著）作为唯一可复现vLLM正式候选；不建议C作为正式权威（不可复现）。日常开发：C最快（4.20×A）适合探索性筛选/原型；需要确定性回归/对照/可复现实验时用A或D；本轮不合main、不切正式默认配置。")
    A("6. **当前Agent相对单专家及固定调用是否体现实际价值？** 部分体现但非全面支配。相对单PROBE，自主深判总体A162/H1156/H2150/C156/D160均高于A_probe147；相对单TruFor局部阈值口径，深判局部准确率/召回并不更高（A130/200 TP35/60 Recall .583 vs B_trufor163/200 TP39/60 Recall .65；A local F1 .6667略低于B .6783），但深判未编辑FP更低(A10 vs B16)、有总体/joint/bbox/解释。相对固定双D_fixed_dual（overall161，local150，调用2固定，无自主PIM补测），A总体+1、局部130低于150（主要因未编辑局部弃权35 vs12），平均调用2.055 vs2无成本优势；相对固定三E（overall153，TP43/60但FP38/140，调用3），自主A/C/D节省约31%调用且FP8-13远低于38，但编辑召回35/29/30低于43。相对快判F_fast（overall160，无local/bbox/解释），A overall+2、D持平、C/H1/H2更低，深判主要带来局部/定位/证据链/独立synthesis与拒答能力。因此Agent实用价值在灵活证据选择(仅9-11%样本触发PIM)、联合总体/局部裁决、定位与解释/拒答；但当前强证据未采纳、未编辑高弃权、定位有限使其在局部检测/准确率上未超过固定双/单TruFor，需要配合§14.145–155策略优化。")
    strong_str = "/".join(str(behavior[g]["adoption"]["truth_tampered_strong_not_adopted_n"]) for g in ("H2", "A", "C", "D") if g in groups)
    A(f"7. **目前最主要的鉴伪能力瓶颈是什么？** ①**局部强证据采纳/否决**：真实Tampered 60中强候选未采纳H2/A/C/D={strong_str}；TruFor高响应高可靠子集(n57)真编辑31仅检出A24/D23/C21/H222；同区双专家子集(n109)真编辑50仅检出A33/D28/C28/H231；报告常以“原图内容自然/无具体结构解释/水印非内容/无明显可见编辑”否决强证据。②**局部正确率与弃权校准**：A/C/D局部准确率仅.650/.640/.635，编辑召回.583/.483/.500，未编辑局部弃权率.250/.200/.250（28-35/140），而历史固定双仅12/140且local acc .75；局部已测正确率同值，覆盖100%。③**空间定位**：全部编辑bbox IoU .332-.360、mask .291-.323、hit .433-.500；未编辑/不确定保留框几乎不保留（0-1/14-17）；generated_base_edited local acc仅.25-.35、bbox .114-.170、hit .15-.25，EditBench/AutoSplice也弱。④**总体与难例**：Real FP 7-10/80，Fake→Real 14-18/120，总体弃权15-17/200；EditBench overall .575-.65、AutoSplice .65-.75、generated_base_edited .55-.70。⑤**PIM复核增益有限**（调用困难样本，H2仅2例局部改变、0 verdict改变；A/C/D调用子集未证明挽回）；**检查器残余误报**16/600证据非pass（阈值/字段措辞类为主，触发纠错回合）及独立synthesis语义未自动核查。")
    A("8. **§14.163工程修复和vLLM加速后端分别是否值得合并main？** (a) §14.163工程修复+本轮AD-1修复：**值得合并main（建议带已知问题说明合并）**——正式代码改动仅`utils/evidence_ledger.py`（不改提示/策略/权重/控制器规则），AD-1离线回归30/30、新增5项及全量1998 tests通过；本轮600会话0推理失败/0服务异常，格式/重试/证据检查路径稳定；H2→A总体显著+6pp（p=.029，但混有环境/硬件差异），AD-1历史eb016/MNW0814/SD15误报消除。但本轮A/C/D仍出现16/600证据非pass，主要是新的阈值措辞/字段口径启发式误报（如“接近阈值（0.580）”“未达到强档（0.75）”“低于阈值（0.4109）”“0.0001 PROBE”），虽多数未改最终标签，说明检查器仍未零FP；合并前应把该残留与回归测试记录清楚，或按main零FP要求先补一轮边界豁免修复。其余工程稳定性修复（格式解析/重复退化/CSV映射等）建议纳入。(b) vLLM加速后端：**不建议把C合并为正式默认**（BI off不可复现，仅可作开发实验选项）；D（BI on）历史可复现且本轮2.06×加速，相对A 200图总体-1pp(p=.824)/局部-1.5pp(p=.804)不显著，但存在确定性固定输出偏移（27/74/26样本标签/局部/bbox改变）及定位略低，CI仍含潜在下降；如要合并，建议仅作为**可选、默认关闭的实验后端**（强制BI on，保留A为正式默认），不要直接替换正式默认；C最多保留为开发脚本选项。本轮已按指示不合并main、不切换正式默认。")
    A("9. **后续结合§14.145–§14.155，哪些深判策略值得优先优化？** 按本轮瓶颈优先级：①**局部强证据采纳/融合**（TruFor高响应+可靠性≥.60、TruFor&PIM同区高响应的裁决规则；避免用肉眼自然外观/水印解释轻率否决真实Tampered；目标提升编辑召回35→43+/60并降低强候选未采纳6-9例，同时控制未编辑FP）；②**未编辑局部弃权校准**（A/C/D未编辑局部Uncertain 28-35/140 vs 固定双12/140；区分证据不足与真实未编辑，降低过度Uncertain以改善局部准确率/联合正确率）；③**定位/区域质量**（bbox/mask IoU .33-.36、generated_base_edited .11-.17与hit .15-.25；改善候选区域引用、bbox/掩码定位及Uncertain保留框）；④**PIM复核触发与价值**（当前仅9-11%样本调用但多为困难样本且未证明挽回；研究高强度证据冲突时的复核门控/成本阈值，减少无收益调用或提升采纳率）；⑤**难例数据集校准**（generated_base_edited、EditBench、AutoSplice的局部/总体混淆；Real FP/Fake漏判/弃权平衡）；⑥**独立synthesis与报告证据一致性/语义核查**（防证据引用不一致与模板化错误）、并继续监控证据检查器残余阈值措辞FP与格式边界；⑦保留工程回归测试/稳定修复。")
    A("")
    A("## 9. 产物与可复现")
    A("")
    A("- 实验目录：`sft_data/inference_acceleration_14166_20261221/`；本报告 `analysis/EXPERIMENT_REPORT.md`；横向表 `five_group_comparison.{md,json,csv}`、`seven_group_extended.{md,json,csv}`；逐图 `per_image.{csv,json}`；配对 `paired_stats.{md,json}`；行为 `behavior_adoption.{md,json}`；性能 `performance_resources.{md,json}`；案例 `cases.md`/`case_attribution_stats.json`；摘要 `analysis_summary.json`。")
    A("- 历史资产：`history/H1_behavior.json`、`history/H2_behavior.json`、`expert_cache/verification.json`；原始200图/4批清单、A/C/D records/traces/perf/logs、progress.md/stage_stats、run_config.json。")
    A("- 未做：合并main、切换正式默认、新200图评测、§14.145–§14.155策略迁移、SFT；等待用户复核。")
    A("")
    (OUT / "EXPERIMENT_REPORT.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("[analyze] done", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
