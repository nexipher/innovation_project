#!/usr/bin/env python3
"""§14.183 offline PIM review analysis for the 23 newly PIM-called images.

Reuses §14.180 A0/A1 and §14.182 A2 records/traces and existing expert caches.
No model/expert inference and no runtime/prompt/threshold edits.
"""
from __future__ import annotations

import csv
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from review_14183_common import (  # noqa: E402
    ASSETS, EXP, HTML_DIR, OUT, MapIndex, _load_trace_for_record, all_tokens,
    bbox_pixels, cand_match, clean_text, collect_candidates, compose_row,
    ensure_dirs, first_planning_fields, first_planning_text, get_font, load_arm,
    load_mask_for, load_per_image, load_rgb, load_samples, parse_planning_fields, rel_asset,
    render_overlay_panel, resize_map, write_json, with_title, COLORS, draw_box,
    box_to_xy,
)
from analyze_deep_state_visual_order_14181 import classify_suspected_region, parse_planning_fields  # noqa: E402
from eval200_14142_common import mask_data, regions_iou  # noqa: E402
from review_14183_pim_manual import MANUAL_PIM, CAUSE_DEFS, TEN  # noqa: E402


def result_group_and_transition(p0, p2):
    tr = f"{p0['local_pred']}→{p2['local_pred']}"
    if (p0["truth_local"] == "Not tampered" and p0["local_pred"] == "Not tampered"
            and p2["local_pred"] == "Uncertain"):
        return "ten_not_to_uncertain", "Not tampered→Uncertain (10张重点)"
    if p0["truth_local"] == "Tampered" and p0["local_pred"] == "Tampered" and p2["local_pred"] == "Uncertain":
        return "tampered_to_uncertain", "Tampered→Uncertain (漏检降级)"
    if not p0["local_correct"] and p2["local_correct"]:
        return "improved", f"局部纠正 {tr}"
    if p0["local_correct"] and not p2["local_correct"]:
        if p2["local_fp"]:
            return "new_fp", f"新增局部FP {tr}"
        return "downgraded", f"局部正确→错误/弃权 {tr}"
    if p2["local_fp"]:
        return "new_fp", f"局部FP {tr}"
    if p2["overall_correct"] == p0["overall_correct"] and p2["local_correct"] == p0["local_correct"]:
        if p0["verdict"] != p2["verdict"] or p0["local_pred"] != p2["local_pred"]:
            return "other_change", f"结果变化 {p0['verdict']}/{p0['local_pred']}→{p2['verdict']}/{p2['local_pred']}"
        return "unchanged", f"判定不变 {tr}"
    return "other_change", f"结果变化 {tr}"


def timeline(rec: dict) -> List[dict]:
    out = []
    for e in rec.get("investigation_events") or []:
        if e.get("kind") != "model_turn":
            continue
        calls = []
        for c in e.get("calls") or []:
            bb = c.get("bbox")
            calls.append({"tool": c.get("tool"), "bbox": bb})
        out.append({
            "turn": e.get("model_turn", e.get("turn")),
            "calls": calls,
            "verdict": e.get("verdict"),
            "local": e.get("local_manipulation"),
            "trigger_feedback_kinds": e.get("trigger_feedback_kinds") or [],
            "planning_excerpt": e.get("planning_excerpt") or "",
            "reasoning_excerpt": e.get("reasoning_excerpt") or "",
        })
    return out


def call_sig(calls):
    return [(c.get("tool"), tuple(c.get("bbox")) if c.get("bbox") else None) for c in calls or []]


def first_divergence(rec0: dict, rec2: dict, pim_turn) -> dict:
    m0, m2 = timeline(rec0), timeline(rec2)
    call_diff = None
    for i in range(max(len(m0), len(m2))):
        a = m0[i] if i < len(m0) else None
        b = m2[i] if i < len(m2) else None
        sa = call_sig(a["calls"]) if a else []
        sb = call_sig(b["calls"]) if b else []
        if sa != sb:
            turn = (b["turn"] if b and b["turn"] is not None
                    else (a["turn"] if a else None))
            call_diff = {
                "index": i, "turn": turn,
                "a0_turn": a["turn"] if a else None, "a2_turn": b["turn"] if b else None,
                "a0_calls": sa, "a2_calls": sb,
                "a0_verdict": (a.get("verdict"), a.get("local")) if a else None,
                "a2_verdict": (b.get("verdict"), b.get("local")) if b else None,
            }
            break
    v0 = [(x["turn"], x["verdict"], x["local"]) for x in m0 if x.get("verdict") is not None]
    v2 = [(x["turn"], x["verdict"], x["local"]) for x in m2 if x.get("verdict") is not None]
    verdict_diff = None
    for i in range(max(len(v0), len(v2))):
        a = v0[i] if i < len(v0) else None
        b = v2[i] if i < len(v2) else None
        if a is None or b is None or a[1:] != b[1:]:
            verdict_diff = {
                "index": i,
                "a0": {"turn": a[0], "verdict": a[1], "local": a[2]} if a else None,
                "a2": {"turn": b[0], "verdict": b[1], "local": b[2]} if b else None,
            }
            break
    pre_pim = bool(
        verdict_diff and verdict_diff.get("a2")
        and verdict_diff["a2"]["turn"] is not None
        and (pim_turn is None or verdict_diff["a2"]["turn"] < pim_turn))
    # earliest substantive divergence (use A2 turn when available)
    candidates = []
    if call_diff:
        candidates.append((call_diff["turn"], "call_plan", call_diff))
    if verdict_diff:
        vt = verdict_diff["a2"]["turn"] if verdict_diff.get("a2") else None
        if vt is None and verdict_diff.get("a0"):
            vt = verdict_diff["a0"]["turn"]
        candidates.append((vt, "verdict", verdict_diff))
    candidates = [x for x in candidates if x[0] is not None]
    earliest_turn, earliest_kind = (None, None)
    if candidates:
        # if same turn, verdict diff is the substantive judgment divergence
        candidates.sort(key=lambda x: (x[0], 0 if x[1] == "verdict" else 1))
        earliest_turn, earliest_kind = candidates[0][0], candidates[0][1]
    a2_calls = set(call_diff["a2_calls"]) if call_diff else set()
    a0_calls = set(call_diff["a0_calls"]) if call_diff else set()
    introduces_pim = any(x[0] == "pim" for x in a2_calls) and not any(x[0] == "pim" for x in a0_calls)
    if pre_pim:
        phase = "pre_pim_verdict_divergence"
    elif introduces_pim:
        phase = "pim_call_plan_divergence"
    elif verdict_diff:
        phase = "post_pim_verdict_divergence"
    elif call_diff:
        phase = "call_plan_divergence"
    else:
        phase = "no_label_divergence"
    return {
        "first_call_plan_diff": call_diff,
        "first_verdict_diff": verdict_diff,
        "earliest_turn": earliest_turn,
        "earliest_kind": earliest_kind,
        "pim_turn": pim_turn,
        "phase": phase,
        "pre_pim_first_verdict_diff": pre_pim,
        "a0_first_verdict_attempt": rec0.get("first_verdict_attempt"),
        "a2_first_verdict_attempt": rec2.get("first_verdict_attempt"),
    }

def pim_gpt_message(trace: dict):
    for c in trace.get("conversations") or []:
        if c.get("from") not in ("gpt", "assistant"):
            continue
        v = str(c.get("value") or "")
        if "call_pim" in v:
            pf = parse_planning_fields(v)
            m = re.search(r"<reasoning>(.*?)</reasoning>", v, re.S)
            return {
                "full_text": v,
                "planning_fields": pf,
                "reasoning_text": m.group(1) if m else "",
            }
    return {"full_text": "", "planning_fields": {}, "reasoning_text": ""}


def gpt_messages(trace: dict) -> List[str]:
    return [str(c.get("value") or "") for c in trace.get("conversations") or []
            if c.get("from") in ("gpt", "assistant")]


def extract_trufor(tr: dict) -> dict:
    tok = next((t for t in all_tokens(tr) if t.get("source") == "trufor_expert"), None)
    if not tok:
        return {"available": False}
    cands = []
    for c in tok.get("candidate_regions") or []:
        cands.append({
            "candidate_id": c.get("candidate_id"),
            "bbox": c.get("bbox_normalized_1000"),
            "sources": c.get("sources"),
            "mean_response": c.get("mean_response"),
            "reliability": c.get("reliability"),
            "reliability_source": c.get("reliability_source"),
            "area_fraction": c.get("area_fraction"),
            "high_response_pixels": c.get("high_response_pixels"),
        })
    return {
        "available": True,
        "evidence_id": tok.get("evidence_id"),
        "raw_metric_score": tok.get("raw_metric"),
        "map_stats": tok.get("map_stats"),
        "map_size": tok.get("map_size"),
        "region_normalized_1000": tok.get("region_normalized_1000"),
        "candidates": cands,
        "max_mean_response": max([float(c["mean_response"]) for c in cands if c.get("mean_response") is not None] or [None]) if cands else None,
        "max_reliability": max([float(c["reliability"]) for c in cands if c.get("reliability") is not None] or [None]) if cands else None,
    }


def extract_pim(tr: dict, rec: dict, sample: dict) -> dict:
    tok = next((t for t in all_tokens(tr) if t.get("source") == "pim_expert"), None)
    pim_req = next((e for e in rec.get("investigation_events") or []
                    if e.get("kind") == "expert_request" and e.get("tool") == "pim"), None)
    out = {
        "available": tok is not None,
        "request_bbox": pim_req.get("requested_bbox") if pim_req else None,
        "request_trigger": pim_req.get("trigger") if pim_req else None,
        "request_role": pim_req.get("pim_call_role") if pim_req else None,
        "request_turn": pim_req.get("model_turn", pim_req.get("turn")) if pim_req else None,
        "trigger_feedback_kinds": pim_req.get("trigger_feedback_kinds") if pim_req else None,
    }
    if not tok:
        return out
    pc = tok.get("pim_region_check") or {}
    cands = []
    for c in tok.get("candidate_regions") or []:
        srcs = c.get("sources") or []
        ps = c.get("per_source") or {}
        cands.append({
            "candidate_id": c.get("candidate_id"),
            "bbox": c.get("bbox_normalized_1000"),
            "sources": srcs,
            "is_pim": ("pim" in srcs) or ("pim" in ps),
            "is_trufor": ("trufor" in srcs) or ("trufor" in ps),
            "mean_response": c.get("mean_response"),
            "reliability": c.get("reliability"),
            "area_fraction": c.get("area_fraction"),
            "high_response_pixels": c.get("high_response_pixels"),
            "spatial_relations": c.get("spatial_relations"),
        })
    ind = []
    for x in pc.get("independent_candidate_details") or []:
        bb = x.get("bbox")
        # find matching candidate area
        area = None
        for c in cands:
            if c.get("bbox") == bb:
                area = c.get("area_fraction")
                break
        amr = x.get("actual_mask_response") or {}
        ind.append({
            "candidate_id": x.get("candidate_id"),
            "bbox": bb,
            "mean_response": x.get("mean_response"),
            "response_band": x.get("response_band"),
            "spatial_relation": x.get("spatial_relation"),
            "containment": x.get("containment"),
            "mask_iou": x.get("mask_iou"),
            "trufor_covered_by_pim": x.get("trufor_covered_by_pim"),
            "pim_covered_by_trufor": x.get("pim_covered_by_trufor"),
            "area_fraction": area,
            "actual_mask_mean_response": amr.get("mean_response"),
            "actual_mask_high_fraction": amr.get("high_response_fraction"),
            "actual_mask_peak": amr.get("peak_response"),
            "actual_mask_trufor_reliability_mean": amr.get("reliability_mean"),
        })
    prior = []
    for x in pc.get("prior_candidate_regions") or []:
        prior.append({
            "candidate_id": x.get("candidate_id"),
            "bbox": x.get("bbox"),
            "mean_response": x.get("mean_response"),
            "peak_response": x.get("peak_response"),
            "high_response_fraction": x.get("high_response_fraction"),
            "high_response_pixels": x.get("high_response_pixels"),
            "spatial_relation": x.get("spatial_relation"),
            "mask_iou": x.get("mask_iou"),
            "same_region_support": x.get("same_region_support"),
            "actual_mask_response": x.get("actual_mask_response"),
        })
    pim_cands = [c for c in cands if c["is_pim"]]
    out.update({
        "evidence_id": tok.get("evidence_id"),
        "region_normalized_1000": tok.get("region_normalized_1000"),
        "map_stats": tok.get("map_stats"),
        "map_size": tok.get("map_size"),
        "high_response_bbox_1000": tok.get("high_response_bbox_1000"),
        "high_response_bbox_xyxy": tok.get("high_response_bbox_xyxy"),
        "high_response_source": tok.get("high_response_source"),
        "requested_region": pc.get("requested_region"),
        "prior_candidate_regions": prior,
        "independent_candidates": pc.get("independent_candidates") or [],
        "independent_candidate_details": ind,
        "actual_high_response": pc.get("actual_high_response"),
        "pim_candidates_all": cands,
        "pim_own_candidates": pim_cands,
        "pim_region_check_note": clean_text(pc.get("note"), 600),
        "artifact_visual": tok.get("visual_artifacts"),
    })
    return out


def abstention_summary(rec: dict) -> dict:
    ab = (rec.get("abstention_reasons") or {}).get("local") or {}
    out = {
        "abstention_kind": ab.get("abstention_kind"),
        "upper_category": ab.get("upper_category"),
        "model_active_abstention": ab.get("model_active_abstention"),
        "primary_reason": ab.get("primary_reason"),
        "reasons": [x.get("code") for x in (ab.get("reasons") or []) if isinstance(x, dict)],
        "subreasons": [x.get("code") for x in (ab.get("subreasons") or []) if isinstance(x, dict)],
        "full": ab,
    }
    abo = (rec.get("abstention_reasons") or {}).get("overall") or {}
    out["overall"] = {
        "abstention_kind": abo.get("abstention_kind"),
        "upper_category": abo.get("upper_category"),
        "primary_reason": abo.get("primary_reason"),
    }
    return out


def arm_summary(arm, rec, per_row):
    fv = rec.get("first_verdict_attempt") or {}
    return {
        "arm": arm,
        "verdict": per_row["verdict"],
        "local_pred": per_row["local_pred"],
        "overall_correct": per_row["overall_correct"],
        "overall_abstain": per_row["overall_abstain"],
        "real_fp": per_row["real_fp"],
        "local_correct": per_row["local_correct"],
        "local_tp": per_row["local_tp"],
        "local_fp": per_row["local_fp"],
        "local_fn": per_row["local_fn"],
        "local_abstain": per_row["local_abstain"],
        "iou_bbox": per_row["iou_bbox"],
        "iou_mask": per_row["iou_mask"],
        "iou_hit": per_row["iou_hit"],
        "first_verdict": {"turn": fv.get("turn"), "verdict": fv.get("verdict"),
                          "local": fv.get("local_manipulation"),
                          "reasoning": clean_text(fv.get("reasoning_excerpt"), 1200)},
        "executed_order": rec.get("executed_order"),
        "pim_called": rec.get("pim_called"),
        "pim_call_count": per_row["pim_call_count"],
        "timeline": [{
            "turn": x["turn"], "calls": call_sig(x["calls"]),
            "verdict": x["verdict"], "local": x["local"],
        } for x in timeline(rec)],
        "reasoning": clean_text(rec.get("reasoning"), 2200),
        "report": clean_text(rec.get("report"), 900),
        "synthesis": clean_text(rec.get("synthesis"), 1200),
        "suspicious_regions": rec.get("suspicious_regions") or [],
        "abstention": abstention_summary(rec),
    }


def build_extraction():
    per = load_per_image()
    rows = json.loads((EXP / "analysis/per_image_60.json").read_text())
    ids = sorted({r["sample_id"] for r in rows})
    added = [s for s in ids if not per[("A0", s)]["pim_called"] and per[("A2", s)]["pim_called"]]
    removed = [s for s in ids if per[("A0", s)]["pim_called"] and not per[("A2", s)]["pim_called"]]
    both = [s for s in ids if per[("A0", s)]["pim_called"] and per[("A2", s)]["pim_called"]]
    neither = [s for s in ids if not per[("A0", s)]["pim_called"] and not per[("A2", s)]["pim_called"]]
    samples = load_samples()
    arms = {a: load_arm(a) for a in ("A0", "A1", "A2")}
    out = {"added": [], "removed": []}
    for s in added:
        sample = samples[s]
        recs = {a: arms[a][s] for a in ("A0", "A1", "A2")}
        trs = {a: _load_trace_for_record(recs[a]) for a in ("A0", "A1", "A2")}
        p0, p1, p2 = per[("A0", s)], per[("A1", s)], per[("A2", s)]
        group, trans = result_group_and_transition(p0, p2)
        tr2 = trs["A2"]
        pim_gpt = pim_gpt_message(tr2)
        pim_info = extract_pim(tr2, recs["A2"], sample)
        pim_turn = pim_info.get("request_turn")
        div = first_divergence(recs["A0"], recs["A2"], pim_turn)
        # trigger classification
        trig = pim_info.get("request_trigger")
        if trig == "last_check_retest":
            trig_class = "LAST CHECK直接触发重测（last_check_retest）"
        elif trig == "post_verdict_autonomous":
            # preceding local expert call trigger
            pim_seq = next((e.get("seq") for e in recs["A2"].get("investigation_events") or []
                            if e.get("kind") == "expert_request" and e.get("tool") == "pim"), None)
            prev_local = None
            for e in recs["A2"].get("investigation_events") or []:
                if e.get("seq", 0) < (pim_seq or 0) and e.get("kind") == "expert_request" and e.get("tool") in ("trufor", "pim"):
                    prev_local = e
            if prev_local and prev_local.get("trigger") == "last_check_retest":
                trig_class = "首裁后自主选择（LAST CHECK先退回TruFor，模型下轮自主补PIM）"
            else:
                trig_class = "首裁后自主选择（post_verdict_autonomous）"
        else:
            trig_class = f"其他/未知（{trig}）"
        planning2 = first_planning_fields(tr2, recs["A2"])
        reg2 = classify_suspected_region(planning2.get("Suspected Region"))
        trufor = extract_trufor(tr2)
        # GT candidate hit for edited samples
        md = mask_data(sample)
        cand_gt = []
        if md is not None:
            seen = set()
            all_c = list(trufor.get("candidates") or [])
            for c in pim_info.get("pim_candidates_all") or []:
                all_c.append(c)
            for c in all_c:
                bb = c.get("bbox")
                if not bb:
                    continue
                key = (str(c.get("candidate_id")), tuple(bb))
                if key in seen:
                    continue
                seen.add(key)
                rr = regions_iou([{"bbox": bb}], md)
                cand_gt.append({
                    "candidate_id": c.get("candidate_id"), "bbox": bb,
                    "sources": c.get("sources"),
                    "mean_response": c.get("mean_response"),
                    "iou_bbox": rr["iou_bbox"], "iou_mask": rr["iou_mask"],
                    "hit": rr["hit"],
                })
        row = {
            "sample_id": s, "dataset": p2["dataset"], "label": p2["label"],
            "truth_local": p2["truth_local"], "has_gt_mask": md is not None,
            "path": sample.get("path"), "mask_path": sample.get("mask_path"),
            "pim_group": "added_A0no_A2yes",
            "result_group": group, "result_transition": trans,
            "A0": arm_summary("A0", recs["A0"], p0),
            "A1": arm_summary("A1", recs["A1"], p1),
            "A2": arm_summary("A2", recs["A2"], p2),
            "A0_outcome": f"{p0['verdict']}/{p0['local_pred']}",
            "A1_outcome": f"{p1['verdict']}/{p1['local_pred']}",
            "A2_outcome": f"{p2['verdict']}/{p2['local_pred']}",
            "a2_first_planning_text": clean_text(first_planning_text(tr2, recs["A2"]), 1800),
            "a2_first_planning_fields": planning2,
            "a0_first_planning_fields": first_planning_fields(trs["A0"], recs["A0"]),
            "a2_first_region_kind": reg2.get("kind"),
            "a2_first_region_bbox": reg2.get("bbox"),
            "a2_first_region_raw": clean_text(planning2.get("Suspected Region"), 400),
            "pim_call_message": {
                "planning_fields": pim_gpt["planning_fields"],
                "reason": clean_text(pim_gpt["planning_fields"].get("Tool Target & Hypothesis") or pim_gpt["full_text"], 1600),
                "full_text": clean_text(pim_gpt["full_text"], 2600),
            },
            "trigger": trig, "trigger_class": trig_class,
            "request_bbox": pim_info.get("request_bbox"),
            "request_role": pim_info.get("request_role"),
            "pim": pim_info,
            "trufor": trufor,
            "candidate_gt_hits": cand_gt,
            "first_divergence": div,
            "pre_pim_per_image": {
                "pim_pre_call_reason": clean_text(p2.get("pim_pre_call_reason"), 1200),
                "pim_pre_call_region_kind": p2.get("pim_pre_call_region_kind"),
                "pim_pre_call_concrete_doubt": p2.get("pim_pre_call_concrete_doubt"),
                "pim_before_first_verdict": p2.get("pim_before_first_verdict"),
                "pim_after_strong_trufor": p2.get("pim_after_strong_trufor"),
                "pim_new_candidate_count": p2.get("pim_new_candidate_count"),
                "pim_same_region_support_count": p2.get("pim_same_region_support_count"),
                "pim_negative_evidence": p2.get("pim_negative_evidence"),
                "pim_requested_high_zero": p2.get("pim_requested_high_zero"),
                "pim_final_referenced": p2.get("pim_final_referenced"),
                "pim_local_changed": p2.get("pim_local_changed"),
                "pim_new_fp": p2.get("pim_new_fp"),
                "pim_downgrade": p2.get("pim_downgrade"),
                "pim_own_candidate_count": p2.get("pim_own_candidate_count"),
                "pim_prior_support_count": p2.get("pim_prior_support_count"),
            },
        }
        out["added"].append(row)
    for s in removed:
        sample = samples[s]
        recs = {a: arms[a][s] for a in ("A0", "A1", "A2")}
        trs = {a: _load_trace_for_record(recs[a]) for a in ("A0", "A1", "A2")}
        p0, p1, p2 = per[("A0", s)], per[("A1", s)], per[("A2", s)]
        pim0 = extract_pim(trs["A0"], recs["A0"], sample)
        out["removed"].append({
            "sample_id": s, "dataset": p2["dataset"], "label": p2["label"],
            "truth_local": p2["truth_local"],
            "A0_outcome": f"{p0['verdict']}/{p0['local_pred']}",
            "A1_outcome": f"{p1['verdict']}/{p1['local_pred']}",
            "A2_outcome": f"{p2['verdict']}/{p2['local_pred']}",
            "A0": arm_summary("A0", recs["A0"], p0),
            "A1": arm_summary("A1", recs["A1"], p1),
            "A2": arm_summary("A2", recs["A2"], p2),
            "A0_pim": {
                "trigger": pim0.get("request_trigger"), "role": pim0.get("request_role"),
                "request_bbox": pim0.get("request_bbox"),
                "map_stats": pim0.get("map_stats"),
                "prior": pim0.get("prior_candidate_regions"),
                "independent": pim0.get("independent_candidate_details"),
            },
            "A2_reasoning": clean_text(recs["A2"].get("reasoning"), 1200),
            "A2_report": clean_text(recs["A2"].get("report"), 700),
        })
    groups = {"added": added, "removed": removed, "both": both, "neither": neither}
    return out, groups, per, samples, arms


def group_stats(per, sids):
    def arm(arm):
        rs = [per[(arm, s)] for s in sids]
        n = len(rs)
        tp = sum(r["local_tp"] for r in rs); fp = sum(r["local_fp"] for r in rs); fn = sum(r["local_fn"] for r in rs)
        edited = [r for r in rs if r["truth_local"] == "Tampered"]
        return {
            "n": n,
            "overall_correct": sum(r["overall_correct"] for r in rs),
            "overall_abstain": sum(r["overall_abstain"] for r in rs),
            "real_fp": sum(r["real_fp"] for r in rs),
            "local_correct": sum(r["local_correct"] for r in rs),
            "local_tp": tp, "local_fp": fp, "local_fn": fn,
            "local_abstain": sum(r["local_abstain"] for r in rs),
            "local_abstain_unedited": sum(1 for r in rs if r["local_abstain"] and r["truth_local"] == "Not tampered"),
            "f1": round(2 * tp / max(1, 2 * tp + fp + fn), 4),
            "iou_bbox_mean_edited": round(statistics.mean([r["iou_bbox"] or 0 for r in edited]), 4) if edited else None,
            "iou_mask_mean_edited": round(statistics.mean([r["iou_mask"] or 0 for r in edited]), 4) if edited else None,
            "iou_hit_edited": sum(bool(r["iou_hit"]) for r in edited),
        }
    return {a: arm(a) for a in ("A0", "A1", "A2")}



def attach_manual(out):
    missing = []
    for row in out["added"]:
        m = MANUAL_PIM.get(row["sample_id"])
        if not m:
            missing.append(row["sample_id"])
            m = {}
        row["manual"] = m
        row["is_ten"] = row["sample_id"] in TEN
    if missing:
        raise RuntimeError(f"missing manual annotations: {missing}")


def heat_panel(rgb: Image.Image, arr: Optional[np.ndarray], boxes: List[dict],
               title: str, subtitle: str = "", target_w: int = 300,
               mask_arr: Optional[np.ndarray] = None) -> Image.Image:
    base = rgb.copy()
    if base.width > target_w:
        nh = int(round(base.height * target_w / base.width))
        base = base.resize((target_w, max(1, nh)), Image.LANCZOS)
    w, h = base.size
    if mask_arr is not None:
        mi = Image.fromarray((mask_arr.astype(np.uint8) * 255)).resize((w, h), Image.NEAREST)
        ma = np.asarray(mi, dtype=np.float32) / 255.0
        b = np.asarray(base, dtype=np.float32)
        a = (ma * 0.32)[..., None]
        base = Image.fromarray(np.clip(b * (1 - a) + np.array([240, 30, 30]) * a, 0, 255).astype(np.uint8))
    if arr is not None:
        m = resize_map(np.clip(arr, 0.0, 1.0), h, w)
        u8 = np.clip(m * 255.0, 0, 255).astype(np.uint8)
        bgr = cv2.applyColorMap(u8, cv2.COLORMAP_JET)
        mp = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32)
        b = np.asarray(base, dtype=np.float32)
        a = (0.48 * np.clip(m * 1.5, 0.0, 1.0))[..., None]
        base = Image.fromarray(np.clip(b * (1 - a) + mp * a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(base)
    for bx in boxes:
        if not bx.get("bbox"):
            continue
        draw_box(d, bx["bbox"], w, h, bx.get("color", (255, 255, 255)),
                 bx.get("label", ""), width=bx.get("width", 3))
    if arr is None and "unavailable" in title.lower():
        pass
    return with_title(base, title, subtitle, w)


def derive_panel_boxes(row: dict):
    boxes = []
    plan_bbox = row.get("a2_first_region_bbox")
    if plan_bbox:
        boxes.append({"bbox": plan_bbox, "label": "Plan", "color": COLORS["doubt"], "width": 3})
    req = row.get("request_bbox")
    if req:
        boxes.append({"bbox": req, "label": "Req", "color": COLORS["request"], "width": 3})
    seen = set()
    cands = []
    for c in (row.get("trufor") or {}).get("candidates") or []:
        cands.append(c)
    for c in (row.get("pim") or {}).get("pim_candidates_all") or []:
        cands.append(c)
    for c in cands:
        bb = c.get("bbox")
        if not bb:
            continue
        cid = str(c.get("candidate_id"))
        key = (cid, tuple(bb))
        if key in seen:
            continue
        seen.add(key)
        srcs = set(str(x).lower() for x in (c.get("sources") or []))
        if c.get("is_pim") and c.get("is_trufor"):
            lab, col = f"TP {cid}", COLORS["trufor"]
        elif c.get("is_pim") or "pim" in srcs:
            lab, col = f"P {cid}", COLORS["pim"]
        elif c.get("is_trufor") or "trufor" in srcs:
            lab, col = f"T {cid}", COLORS["trufor"]
        else:
            lab, col = cid, COLORS["white"]
        boxes.append({"bbox": bb, "label": lab, "color": col, "width": 3})
    return boxes


def render_pim_assets(rows, samples, idx):
    pd = HTML_DIR / "assets/pim"
    pd.mkdir(parents=True, exist_ok=True)
    miss = []
    for i, row in enumerate(rows, 1):
        sid = row["sample_id"]
        sample = samples[sid]
        rgb = load_rgb(sample, 310)
        # trace for map matching
        # reconstruct trace from record path via load_arm not needed: store tr? load from A2
        recs = load_arm_cached_A2()
        tr = _load_trace_for_record(recs[sid])
        tf = idx.trufor_for(tr)
        pm = idx.pim_for(tr)
        if tf is None:
            miss.append((sid, "trufor"))
        if pm is None:
            miss.append((sid, "pim"))
        boxes = derive_panel_boxes(row)
        # GT bbox normalized and mask
        md = mask_data(sample)
        gt_mask = None
        gt_b = None
        if md is not None:
            width, height, mask, truth_bbox = md
            gt_mask = mask
            py0, px0, py1, px1 = truth_bbox
            gt_b = [round(py0 / height * 1000), round(px0 / width * 1000),
                    round(py1 / height * 1000), round(px1 / width * 1000)]
        boxes_gt = boxes + ([{"bbox": gt_b, "label": "GT", "color": COLORS["gt"], "width": 3}] if gt_b else [])
        yh, xw = rgb.height, rgb.width
        tf_map = resize_map(tf["map"], rgb.height, rgb.width) if tf is not None else None
        tf_conf = resize_map(tf["conf"], rgb.height, rgb.width) if (tf is not None and tf.get("conf") is not None) else None
        pm_map = resize_map(pm["map"], rgb.height, rgb.width) if pm is not None else None
        # For mask overlay we need mask resized to rgb size, do inside panel with mask_arr resized
        mask_rgb = None
        if gt_mask is not None:
            # resize mask to rgb original panel aspect: use full original then resized by panel helper? use original image size
            with Image.open(ROOT / sample["path"]) as im0:
                W0, H0 = im0.size
            mask_rgb = np.asarray(Image.fromarray((gt_mask.astype(np.uint8) * 255)).resize((W0, H0), Image.NEAREST)) > 0
        # derive map summary
        tf_stats = (row.get("trufor") or {}).get("map_stats") or {}
        tf_sub = ""
        if tf_stats:
            tf_sub = f"peak {tf_stats.get('anomaly_peak'):.3f}  high-frac {tf_stats.get('high_response_fraction'):.3f}  conf-mean {tf_stats.get('confidence_mean',0):.3f}"
        pm_stats = (row.get("pim") or {}).get("map_stats") or {}
        pm_sub = ""
        if pm_stats:
            pm_sub = f"peak {pm_stats.get('anomaly_peak',0):.3f}  high-frac {pm_stats.get('high_response_fraction',0):.3f}  (no reliability map)"
        panels = [
            render_overlay_panel(rgb, boxes_gt, "Original · doubt / request / candidates",
                                 "plan=yellow req=cyan T=green P=purple GT=red", target_w=310),
            heat_panel(rgb, tf_map, boxes_gt, "TruFor anomaly map", tf_sub, target_w=310),
            heat_panel(rgb, tf_conf, boxes_gt, "TruFor reliability map (conf)",
                       ("red=high blue=low" if tf_conf is not None else "conf unavailable"),
                       target_w=310),
            heat_panel(rgb, pm_map, boxes_gt, "PIM response map", pm_sub, target_w=310),
            render_overlay_panel(rgb, ([{"bbox": gt_b, "label": "GT bbox", "color": COLORS["gt"], "width": 4}] if gt_b else []),
                                 "GT mask / bbox",
                                 ("red=GT mask" if gt_mask is not None else "No GT mask (truth local=Not tampered)"),
                                 mask_arr=mask_rgb, target_w=310),
        ]
        slug = re.sub(r"[^A-Za-z0-9]+", "_", sid)[:55]
        outp = pd / f"pim_{i:02d}_{slug}.jpg"
        compose_row(panels, outp, gap=6, quality=85)
        row["panel_path"] = rel_asset(outp)
    return miss


_A2_CACHE = {}
def load_arm_cached_A2():
    if "A2" not in _A2_CACHE:
        _A2_CACHE["A2"] = load_arm("A2")
    return _A2_CACHE["A2"]


def _fmt(v, nd=3):
    if v is None:
        return "—"
    if isinstance(v, bool):
        return "是" if v else "否"
    if isinstance(v, (int, float)):
        if abs(v - round(v)) < 1e-9 and abs(v) >= 1000:
            return str(int(round(v)))
        return f"{v:.{nd}f}" if abs(v) < 1000 else str(v)
    return str(v)


def build_stats(out, groups, per):
    added = out["added"]; removed = out["removed"]
    stats = {
        "pim_cross_tab": {
            "added_A0_no_A2_yes": len(groups["added"]),
            "removed_A0_yes_A2_no": len(groups["removed"]),
            "both": len(groups["both"]),
            "neither": len(groups["neither"]),
        },
        "group_quality": {
            "added23": group_stats(per, groups["added"]),
            "removed6": group_stats(per, groups["removed"]),
            "both1": group_stats(per, groups["both"]),
            "neither30": group_stats(per, groups["neither"]),
            "all60": group_stats(per, sorted({r["sample_id"] for r in per.values()})) if False else None,
        },
        "added23_result_groups": dict(Counter(r["result_group"] for r in added)),
        "added23_transitions_local": dict(Counter(f"{r['A0']['local_pred']}→{r['A2']['local_pred']}" for r in added)),
        "added23_transitions_overall": dict(Counter(f"{r['A0']['verdict']}→{r['A2']['verdict']}" for r in added)),
        "added23_changes": [{
            "sample_id": r["sample_id"], "dataset": r["dataset"], "label": r["label"],
            "truth_local": r["truth_local"], "A0": r["A0_outcome"], "A1": r["A1_outcome"],
            "A2": r["A2_outcome"], "result_group": r["result_group"],
            "result_transition": r["result_transition"],
        } for r in added],
        "pim_call_facts": {
            "n_calls_samples_added23": len(added),
            "triggers": dict(Counter(r["trigger"] for r in added)),
            "trigger_classes": dict(Counter(r["trigger_class"] for r in added)),
            "request_bbox_calls": sum(1 for r in added if r["request_bbox"]),
            "request_global_calls": sum(1 for r in added if not r["request_bbox"]),
            "pre_first_verdict_calls": sum(1 for r in added if r["pre_pim_per_image"].get("pim_before_first_verdict")),
            "pim_final_referenced": sum(1 for r in added if r["pre_pim_per_image"].get("pim_final_referenced")),
            "pim_local_changed_vs_first_verdict": sum(1 for r in added if r["pre_pim_per_image"].get("pim_local_changed")),
            "pim_new_fp": sum(1 for r in added if r["pre_pim_per_image"].get("pim_new_fp")),
            "pim_downgrade": sum(1 for r in added if r["pre_pim_per_image"].get("pim_downgrade")),
            "with_pim_new_candidates": sum(1 for r in added if (r["pre_pim_per_image"].get("pim_new_candidate_count") or 0) > 0),
            "with_same_region_support": sum(1 for r in added if (r["pre_pim_per_image"].get("pim_same_region_support_count") or 0) > 0),
            "pim_negative_evidence_flag": sum(1 for r in added if r["pre_pim_per_image"].get("pim_negative_evidence")),
        },
        "manual_value_counts": dict(Counter(r["manual"]["pim_value_category"] for r in added)),
        "manual_call_reasonable_counts": dict(Counter(r["manual"]["call_reasonable"] for r in added)),
        "manual_use_counts": dict(Counter(r["manual"]["use_after_return"] for r in added)),
        "manual_cause_primary_10": dict(Counter(r["manual"].get("cause_primary") for r in added if r["is_ten"])),
        "manual_cause_secondary_10": dict(Counter(c for r in added if r["is_ten"] for c in (r["manual"].get("cause_secondary") or []))),
        "ten_ids": TEN,
        "value_categories": [{
            "sample_id": r["sample_id"], "is_ten": r["is_ten"],
            "value": r["manual"].get("pim_value_category"),
            "call": r["manual"].get("call_reasonable"),
            "use": r["manual"].get("use_after_return"),
            "cause_primary": r["manual"].get("cause_primary"),
            "cause_secondary": r["manual"].get("cause_secondary"),
        } for r in added],
        "reverse_control_removed6": [{
            "sample_id": r["sample_id"], "dataset": r["dataset"],
            "label": r["label"], "truth_local": r["truth_local"],
            "A0": r["A0_outcome"], "A1": r["A1_outcome"], "A2": r["A2_outcome"],
            "A0_pim_trigger": r["A0_pim"].get("trigger"),
            "A0_pim_bbox": r["A0_pim"].get("request_bbox"),
            "A2_reasoning": clean_text(r.get("A2_reasoning"), 700),
        } for r in removed],
        "notes": [
            "PIM价值、调用合理性、返回后使用、10张A-H归因均为离线人工审阅判断，基于A0/A1/A2 trace/evidence与现有缓存map，不构成运行时修改。",
            "所有10张的10问答与数值/原话见pim_review_14183.json和pim_review_23.html逐图卡片。",
        ],
    }
    return stats


def write_csv(rows, path: Path):
    cols = [
        "sample_id", "dataset", "label", "truth_local", "result_group", "result_transition",
        "A0_outcome", "A1_outcome", "A2_outcome", "is_ten",
        "trigger", "trigger_class", "request_bbox",
        "pim_value_category", "call_reasonable", "use_after_return",
        "cause_primary", "cause_secondary", "cause_note",
        "trufor_max_mean", "trufor_max_rel", "pim_peak", "pim_high_fraction",
        "pim_high_bbox_1000", "pim_request_mean", "pim_request_peak", "pim_request_high_fraction",
        "prior_n", "prior_max_mean", "indep_n", "indep_max_mean",
        "pim_value_detail", "call_reason_detail", "use_detail", "suggestion",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            m = r.get("manual") or {}
            tf = r.get("trufor") or {}
            pm = r.get("pim") or {}
            req = pm.get("requested_region") or {}
            prior = pm.get("prior_candidate_regions") or []
            ind = pm.get("independent_candidate_details") or []
            flat = {k: r.get(k) for k in cols}
            flat["trufor_max_mean"] = tf.get("max_mean_response")
            flat["trufor_max_rel"] = tf.get("max_reliability")
            flat["pim_peak"] = (pm.get("map_stats") or {}).get("anomaly_peak")
            flat["pim_high_fraction"] = (pm.get("map_stats") or {}).get("high_response_fraction")
            flat["pim_high_bbox_1000"] = pm.get("high_response_bbox_1000")
            flat["pim_request_mean"] = req.get("mean_response")
            flat["pim_request_peak"] = req.get("peak_response")
            flat["pim_request_high_fraction"] = req.get("high_response_fraction")
            flat["prior_n"] = len(prior)
            flat["prior_max_mean"] = max([float(x.get("mean_response") or 0) for x in prior], default=None)
            flat["indep_n"] = len(ind)
            flat["indep_max_mean"] = max([float(x.get("mean_response") or 0) for x in ind], default=None)
            flat["request_bbox"] = str(r.get("request_bbox"))
            flat["cause_secondary"] = ";".join(m.get("cause_secondary") or [])
            flat["pim_value_category"] = m.get("pim_value_category")
            flat["call_reasonable"] = m.get("call_reasonable")
            flat["use_after_return"] = m.get("use_after_return")
            flat["cause_primary"] = m.get("cause_primary")
            flat["cause_note"] = m.get("cause_note")
            flat["pim_value_detail"] = m.get("pim_value_detail")
            flat["call_reason_detail"] = m.get("call_reason_detail")
            flat["use_detail"] = m.get("use_detail")
            flat["suggestion"] = m.get("suggestion")
            w.writerow(flat)


def render_html(out, stats, per):
    import html as _h
    added = sorted(out["added"], key=lambda r: (
        0 if r["is_ten"] else 1,
        {"improved": 1, "new_fp": 2, "tampered_to_uncertain": 3, "unchanged": 4}.get(r["result_group"], 5),
        TEN.index(r["sample_id"]) if r["sample_id"] in TEN else 99,
        r["sample_id"]))
    for i, r in enumerate(added, 1):
        r["card_index"] = i

    def esc(v):
        return _h.escape(str(v if v is not None else ""))

    def table_rows(rows_list, cols):
        out = []
        for x in rows_list:
            out.append("<tr>" + "".join(f"<td>{esc(c(x))}</td>" for c in cols) + "</tr>")
        return "\n".join(out)

    def card_html(r):
        sid = r["sample_id"]
        m = r["manual"]
        tf = r.get("trufor") or {}
        pm = r.get("pim") or {}
        req = pm.get("requested_region") or {}
        prior = pm.get("prior_candidate_regions") or []
        ind = pm.get("independent_candidate_details") or []
        # candidate GT map
        gt_hits = {(c["candidate_id"], tuple(c["bbox"])): c for c in r.get("candidate_gt_hits") or []}
        tf_rows = []
        for c in tf.get("candidates") or []:
            gh = gt_hits.get((c.get("candidate_id"), tuple(c.get("bbox") or [])))
            tf_rows.append(f"<tr><td>{esc(c.get('candidate_id'))}</td><td><code>{esc(c.get('bbox'))}</code></td>"
                           f"<td>{_fmt(c.get('mean_response'))}</td><td>{_fmt(c.get('reliability'))}</td>"
                           f"<td>{_fmt(c.get('area_fraction'))}</td>"
                           f"<td>{_fmt(gh.get('iou_mask')) if gh else '—'}</td></tr>")
        prior_rows = []
        for x in prior:
            prior_rows.append(f"<tr><td>{esc(x.get('candidate_id'))}</td><td><code>{esc(x.get('bbox'))}</code></td>"
                              f"<td>{_fmt(x.get('mean_response'))}</td><td>{_fmt(x.get('peak_response'))}</td>"
                              f"<td>{_fmt(x.get('high_response_fraction'))}</td>"
                              f"<td>{esc(x.get('spatial_relation'))}</td><td>{_fmt(x.get('mask_iou'))}</td>"
                              f"<td>{_fmt(x.get('same_region_support'))}</td></tr>")
        ind_rows = []
        for x in ind:
            ind_rows.append(f"<tr><td>{esc(x.get('candidate_id'))}</td><td><code>{esc(x.get('bbox'))}</code></td>"
                            f"<td>{_fmt(x.get('mean_response'))}</td><td>{esc(x.get('response_band'))}</td>"
                            f"<td>{esc(x.get('spatial_relation'))}</td><td>{_fmt(x.get('mask_iou'))}</td>"
                            f"<td>{_fmt(x.get('area_fraction'))}</td>"
                            f"<td>{_fmt(x.get('actual_mask_mean_response'))} / {_fmt(x.get('actual_mask_high_fraction'))}</td></tr>")
        val_badge = f"<span class='badge val'>{esc(m.get('pim_value_category'))}</span>"
        ten_badge = "<span class='badge ten'>10张重点 Not→Uncertain</span>" if r["is_ten"] else ""
        cause_badge = ""
        if m.get("cause_primary"):
            sec = "+".join(m.get("cause_secondary") or [])
            cause_badge = f"<span class='badge cause'>主因 {esc(m.get('cause_primary'))}" + (f" / 次因 {esc(sec)}" if sec else "") + "</span>"
        cause_attr = (m.get("cause_primary") or "") + "_" + ("_".join(m.get("cause_secondary") or []))
        div = r.get("first_divergence") or {}
        fv0 = r["A0"]["first_verdict"]
        fv2 = r["A2"]["first_verdict"]
        a0_tl = " → ".join(f"t{t['turn']}:{','.join(c[0] or '?' for c in t['calls']) or ('V:'+str(t['verdict'])+'/'+str(t['local']))}" for t in r["A0"]["timeline"])
        a2_tl = " → ".join(f"t{t['turn']}:{','.join(c[0] or '?' for c in t['calls']) or ('V:'+str(t['verdict'])+'/'+str(t['local']))}" for t in r["A2"]["timeline"])
        div_txt = ""
        if div.get("first_verdict_diff"):
            vd = div["first_verdict_diff"]
            div_txt += f"首次verdict差异: A0 {esc(vd.get('a0'))} vs A2 {esc(vd.get('a2'))}；"
        if div.get("first_call_plan_diff"):
            cd = div["first_call_plan_diff"]
            div_txt += f"首次call-plan差异: turn {cd.get('turn')} A0={esc(cd.get('a0_calls'))} vs A2={esc(cd.get('a2_calls'))}；"
        div_txt += f"阶段={esc(div.get('phase'))}，earliest_turn={esc(div.get('earliest_turn'))} ({esc(div.get('earliest_kind'))})"
        abst = r["A2"]["abstention"]
        q_block = ""
        if r["is_ten"] and m.get("ten_questions"):
            qs = m["ten_questions"]
            labels = [
                ("q1_original_doubt", "1) 原图/标签/疑点"),
                ("q2_results_first_verdict", "2) 三臂结果与首裁"),
                ("q3_pre_pim_tendency", "3) PIM前倾向/证据"),
                ("q4_trigger_source", "4) PIM触发来源/请求"),
                ("q5_pim_request_response", "5) PIM请求区/独立候选响应"),
                ("q6_pim_return_interpretation", "6) PIM返回后如何解释"),
                ("q7_final_output_abstention", "7) 最终输出/弃权原因"),
                ("q8_first_divergence_A0_A2", "8) A0与A2首次实质分歧"),
                ("q9_should_decide_and_cause", "9) 应如何裁决/主次归因"),
                ("q10_suggestion", "10) 可执行修改建议"),
            ]
            q_block = "<div class='tenqa'><h4>10问逐图回答</h4><ol>" + "".join(
                f"<li><b>{esc(lbl)}:</b> {esc(qs.get(k,''))}</li>" for k, lbl in labels) + "</ol></div>"
        return f"""
        <article class="card" id="card_{r['card_index']}"
          data-group="{esc(r['result_group'])}" data-dataset="{esc(r['dataset'])}"
          data-cause="{esc(cause_attr)}" data-value="{esc(m.get('pim_value_category'))}"
          data-call="{esc(m.get('call_reasonable'))}" data-use="{esc(m.get('use_after_return'))}"
          data-ten="{'yes' if r['is_ten'] else 'no'}">
          <div class="card-head">
            <div><b>#{r['card_index']:02d} {esc(sid)}</b>
              <span class="small">{esc(r['dataset'])} | label={esc(r['label'])} | truth_local={esc(r['truth_local'])} | GT mask={'有' if r['has_gt_mask'] else '无'}</span></div>
            <div>{ten_badge}{val_badge}{cause_badge}</div>
          </div>
          <div class="badges">
            <span class="badge">A0 {esc(r['A0_outcome'])} → A1 {esc(r['A1_outcome'])} → A2 {esc(r['A2_outcome'])}</span>
            <span class="badge">{esc(r['result_transition'])}</span>
            <span class="badge">trigger={esc(r['trigger'])}</span>
            <span class="badge">request={'bbox '+esc(r['request_bbox']) if r['request_bbox'] else '全局/无bbox'}</span>
          </div>
          <img class="panel" loading="lazy" src="{esc(r['panel_path'])}" alt="PIM evidence panel">
          <div class="sbs">
            <div class="box a0"><b>A0（无PIM）</b><br>最终 {esc(r['A0_outcome'])}；首裁 {esc(fv0.get('verdict'))}/{esc(fv0.get('local'))}@t{esc(fv0.get('turn'))}<br>
              <span class="small">调用序列: {esc(a0_tl)}</span><br>
              <span class="small"><b>reasoning:</b> {esc(clean_text(r['A0'].get('reasoning'), 900))}</span></div>
            <div class="box a2"><b>A2（新增PIM）</b><br>最终 {esc(r['A2_outcome'])}；首裁 {esc(fv2.get('verdict'))}/{esc(fv2.get('local'))}@t{esc(fv2.get('turn'))}<br>
              <span class="small">调用序列: {esc(a2_tl)}</span><br>
              <span class="small"><b>reasoning:</b> {esc(clean_text(r['A2'].get('reasoning'), 1100))}</span></div>
          </div>
          <div class="grid2">
            <div>
              <h4>疑点 / 调用前</h4>
              <p><b>A2首轮疑点/区域:</b> {esc(clean_text(r['a2_first_planning_fields'].get('Visual Observation'), 500))}<br>
              <b>Suspected Anomalies:</b> {esc(clean_text(r['a2_first_planning_fields'].get('Suspected Anomalies'), 500))}<br>
              <b>Suspected Region:</b> <code>{esc(r['a2_first_planning_fields'].get('Suspected Region'))}</code> {esc(clean_text(r['a2_first_planning_fields'].get('Tool Target & Hypothesis'), 500))}</p>
              <p><b>PIM调用理由(原话):</b> {esc(m.get('call_reason_detail'))}<br>
              <span class="small">planning摘录：{esc(clean_text(r['pim_call_message'].get('reason'), 1200))}</span></p>
              <p><b>触发分类:</b> {esc(r['trigger_class'])}；role={esc(r['request_role'])}；PIM前首裁={esc(fv2.get('verdict'))}/{esc(fv2.get('local'))}@{esc(fv2.get('turn'))}（per_image pim_before_first_verdict={esc(r['pre_pim_per_image'].get('pim_before_first_verdict'))}）</p>
              <p><b>首次实质分歧(A0→A2):</b> {esc(div_txt)}</p>
              <h4>TruFor证据</h4>
              <p class="small">token={esc(tf.get('evidence_id'))} score={_fmt(tf.get('raw_metric_score'))}；map peak={_fmt((tf.get('map_stats') or {}).get('anomaly_peak'))} high-frac={_fmt((tf.get('map_stats') or {}).get('high_response_fraction'))} conf-mean={_fmt((tf.get('map_stats') or {}).get('confidence_mean'))} low-conf-frac={_fmt((tf.get('map_stats') or {}).get('low_confidence_fraction'))}</p>
              <table class="tbl"><tr><th>cand</th><th>bbox(YX)</th><th>mean</th><th>rel</th><th>area</th><th>GT mask IoU</th></tr>{''.join(tf_rows) or '<tr><td colspan=6>无TruFor候选</td></tr>'}</table>
            </div>
            <div>
              <h4>PIM返回与空间关系</h4>
              <p class="small">token={esc(pm.get('evidence_id'))} region={esc(pm.get('region_normalized_1000'))} map peak={_fmt((pm.get('map_stats') or {}).get('anomaly_peak'))} high-frac={_fmt((pm.get('map_stats') or {}).get('high_response_fraction'))} high-bbox1000={esc(pm.get('high_response_bbox_1000'))} high-source={esc(pm.get('high_response_source'))}</p>
              <p><b>PIM请求区:</b> {('requested_region: '+esc(req.get('bbox'))+' mean '+_fmt(req.get('mean_response'))+' peak '+_fmt(req.get('peak_response'))+' high-frac '+_fmt(req.get('high_response_fraction'))+' pixels '+esc(req.get('high_response_pixels'))) if req else '无请求bbox（全局PIM；requested_region=null）'}</p>
              <p class="small">prior候选（TruFor候选区域上的PIM响应）：</p>
              <table class="tbl"><tr><th>cand</th><th>bbox</th><th>mean</th><th>peak</th><th>hf</th><th>rel</th><th>maskIoU</th><th>same</th></tr>{''.join(prior_rows) or '<tr><td colspan=8>无prior_candidate_regions</td></tr>'}</table>
              <p class="small">PIM独立候选（与TruFor空间关系）：</p>
              <table class="tbl"><tr><th>cand</th><th>bbox</th><th>mean</th><th>band</th><th>rel</th><th>maskIoU</th><th>area</th><th>actualMask mean/hf</th></tr>{''.join(ind_rows) or '<tr><td colspan=8>无独立候选</td></tr>'}</table>
              <h4>PIM返回后使用 / 最终输出</h4>
              <p><b>PIM返回后解释(最终reasoning摘要):</b> {esc(clean_text(r['A2'].get('reasoning'), 1500))}</p>
              <p class="small"><b>report:</b> {esc(clean_text(r['A2'].get('report'), 700))}<br><b>synthesis:</b> {esc(clean_text(r['A2'].get('synthesis'), 900))}</p>
              <p class="small"><b>abstention:</b> kind={esc(abst.get('abstention_kind'))} upper={esc(abst.get('upper_category'))} primary={esc(abst.get('primary_reason'))} reasons={esc(abst.get('reasons'))} subreasons={esc(abst.get('subreasons'))}；overall={esc(abst.get('overall'))}</p>
              <p class="small"><b>final suspicious_regions:</b> <code>{esc(r['A2'].get('suspicious_regions'))}</code></p>
            </div>
          </div>
          <div class="eval">
            <h4>价值 / 归因 / 建议（离线审阅）</h4>
            <div class="grid3">
              <div><b>PIM价值：{esc(m.get('pim_value_category'))}</b><br><span class="small">{esc(m.get('pim_value_detail'))}</span></div>
              <div><b>调用是否合理：{esc(m.get('call_reasonable'))}</b><br><span class="small">{esc(m.get('call_reason_detail'))}</span></div>
              <div><b>返回后使用：{esc(m.get('use_after_return'))}</b><br><span class="small">{esc(m.get('use_detail'))}</span></div>
            </div>
            {f"<p><b>原因分类：主因 {esc(m.get('cause_primary'))}（{esc(CAUSE_DEFS.get(m.get('cause_primary'),''))}）" + (f"；次因 {esc('+'.join(m.get('cause_secondary') or []))}（{esc('; '.join(CAUSE_DEFS.get(x,'') for x in (m.get('cause_secondary') or [])))}）" if m.get('cause_secondary') else '') + f"</b><br><span class='small'>{esc(m.get('cause_note'))}</span></p>" if m.get('cause_primary') else ""}
            <p><b>建议：</b>{esc(m.get('suggestion'))}</p>
            {q_block}
          </div>
        </article>"""

    cards = "\n".join(card_html(r) for r in added)
    gs = stats["group_quality"]
    def gs_row(label, key):
        g = gs[key]
        return (f"<tr><td>{label}</td><td>{g['A0']['n']}</td>"
                f"<td>{g['A0']['overall_correct']}/{g['A0']['local_correct']} (TP{g['A0']['local_tp']} FP{g['A0']['local_fp']} AB{g['A0']['local_abstain']}, F1 {g['A0']['f1']})</td>"
                f"<td>{g['A1']['overall_correct']}/{g['A1']['local_correct']} (TP{g['A1']['local_tp']} FP{g['A1']['local_fp']} AB{g['A1']['local_abstain']}, F1 {g['A1']['f1']})</td>"
                f"<td>{g['A2']['overall_correct']}/{g['A2']['local_correct']} (TP{g['A2']['local_tp']} FP{g['A2']['local_fp']} AB{g['A2']['local_abstain']}, F1 {g['A2']['f1']})</td>"
                f"<td>{_fmt(g['A0']['iou_mask_mean_edited'])} / {_fmt(g['A1']['iou_mask_mean_edited'])} / {_fmt(g['A2']['iou_mask_mean_edited'])}</td></tr>")
    gs_rows = "\n".join([
        gs_row("新增PIM：A0无→A2有", "added23"),
        gs_row("取消PIM：A0有→A2无", "removed6"),
        gs_row("两臂均有PIM", "both1"),
        gs_row("两臂均无PIM", "neither30"),
    ])
    removed_rows = ""
    for r in out["removed"]:
        p0 = r["A0_pim"]
        prior = p0.get("prior") or []
        ind = p0.get("independent") or []
        removed_rows += (f"<tr><td>{esc(r['sample_id'])}</td><td>{esc(r['dataset'])}/{esc(r['label'])}/{esc(r['truth_local'])}</td>"
                         f"<td>{esc(r['A0_outcome'])}</td><td>{esc(r['A1_outcome'])}</td><td>{esc(r['A2_outcome'])}</td>"
                         f"<td>{esc(p0.get('trigger'))} / {esc(p0.get('request_bbox'))}</td>"
                         f"<td>peak {_fmt((p0.get('map_stats') or {}).get('anomaly_peak'))} hf {_fmt((p0.get('map_stats') or {}).get('high_response_fraction'))}; prior{len(prior)} max {_fmt(max([float(x.get('mean_response') or 0) for x in prior], default=None))}; indep{len(ind)} max {_fmt(max([float(x.get('mean_response') or 0) for x in ind], default=None))}</td>"
                         f"<td class='small'>{esc(clean_text(r.get('A2_reasoning'), 420))}</td></tr>")
    value_rows = ""
    for cat, n in sorted(stats["manual_value_counts"].items(), key=lambda kv: -kv[1]):
        names = [r["sample_id"] for r in out["added"] if r["manual"].get("pim_value_category") == cat]
        value_rows += f"<tr><td>{esc(cat)}</td><td>{n}</td><td class='small'>{esc('; '.join(names))}</td></tr>"
    cause_rows = ""
    ten_rows = [r for r in out["added"] if r["is_ten"]]
    for c in ["A","B","C","D","E","F","G","H"]:
        prim = [r["sample_id"] for r in ten_rows if r["manual"].get("cause_primary") == c]
        sec = [r["sample_id"] for r in ten_rows if c in (r["manual"].get("cause_secondary") or [])]
        cause_rows += f"<tr><td>{c}</td><td>{esc(CAUSE_DEFS[c])}</td><td>{len(prim)}<br><span class='small'>{esc('; '.join(prim))}</span></td><td>{len(sec)}<br><span class='small'>{esc('; '.join(sec))}</span></td></tr>"
    fac = stats["pim_call_facts"]
    html_doc = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<title>§14.183 新增PIM 23图复核（重点10张Not→Uncertain）</title>
<style>
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Arial,sans-serif;margin:0;background:#f4f6f8;color:#1f242b;line-height:1.5}}
header{{background:#1b2430;color:#fff;padding:20px 26px}} header h1{{margin:0 0 6px;font-size:23px}} header p{{margin:3px 0;color:#cbd5e1}}
.wrap{{max-width:1720px;margin:0 auto;padding:16px 20px 70px}}
section{{background:#fff;border:1px solid #d9e0e8;border-radius:8px;padding:14px 18px;margin:14px 0}}
h2{{font-size:19px;border-left:4px solid #2563eb;padding-left:8px;margin:4px 0 10px}} h4{{margin:10px 0 4px;font-size:14px}}
table{{border-collapse:collapse;width:100%;font-size:12.5px}} th,td{{border:1px solid #d7dde5;padding:4px 6px;vertical-align:top;text-align:left}} th{{background:#eef2f7}}
code{{background:#f0f2f5;padding:1px 4px;border-radius:3px;font-size:11.5px}}
.small{{font-size:11.8px;color:#566170}}
.badge{{display:inline-block;font-size:11px;background:#e8eef7;color:#243b5a;border-radius:999px;padding:1px 7px;margin:1px 3px 1px 0}}
.badge.ten{{background:#ffd9a8;color:#7a3d00;font-weight:bold}} .badge.val{{background:#e4f4e8;color:#145c2d}} .badge.cause{{background:#ffe2df;color:#7a1d13}}
.card{{border:1px solid #cfd7e2;border-radius:8px;margin:12px 0;padding:9px 11px;background:#fff}}
.card-head{{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap}}
.panel{{display:block;width:100%;height:auto;margin:7px 0;border:1px solid #cbd3dd;border-radius:4px;background:#111}}
.sbs{{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:6px 0}} .box{{border-radius:6px;padding:7px 9px;font-size:12.5px}}
.box.a0{{background:#f3f5f8;border-left:4px solid #7b8794}} .box.a2{{background:#f1f7ff;border-left:4px solid #2563eb}}
.grid2{{display:grid;grid-template-columns:1fr 1fr;gap:12px}} .grid3{{display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px}}
.eval{{margin-top:8px;padding-top:6px;border-top:1px dashed #cfd6df}} .tbl th{{background:#f0f4f9}}
.tenqa{{background:#fffaf0;border:1px solid #f0d49a;border-radius:6px;padding:8px 12px;margin-top:8px}} .tenqa ol{{margin:4px 0 0 20px;padding:0}} .tenqa li{{margin:4px 0;font-size:12.5px}}
.controls{{position:sticky;top:0;z-index:10;background:#fff;border:1px solid #d9e0e8;border-radius:8px;padding:9px 11px;margin:10px 0;display:flex;gap:9px;flex-wrap:wrap;align-items:center}}
.controls select,.controls input{{padding:3px 5px;font-size:12.5px}}
.warn{{background:#fff7e3;border-left:4px solid #d89b00;padding:9px 11px;border-radius:4px}} .ok{{background:#edf8f1;border-left:4px solid #23924d;padding:9px 11px;border-radius:4px}}
@media(max-width:1100px){{.grid2,.sbs,.grid3{{grid-template-columns:1fr}}}}
</style></head><body>
<header><h1>§14.183 新增PIM调用 23 图逐图复核（优先10张 Not tampered→Uncertain）</h1>
<p>A0（无PIM） vs A1 vs A2（新增PIM）；离线复用 §14.180–§14.182 记录/证据链与专家缓存，不修改运行时/不重跑模型专家。</p>
<p>入口：pim_review_23.html ｜ 坐标审核页：<a href="coordinate_review_14183.html">coordinate_review_14183.html</a> ｜ 数据：../analysis/coordinate_pim_14183/pim_review_14183.json/.csv ｜ 报告：<a href="../REPORT_14183.md">../REPORT_14183.md</a></p></header>
<div class="wrap">
<section><h2>结论速览（先看）</h2>
<div class="grid3">
<div class="box"><b>23张新增PIM质量</b><br>A0→A2：总体判对 18→18，局部判对16→7，TP 1→2，局部FP1→1，局部弃权6→15；其中10张原正确Not tampered→Uncertain；另有3张改善（41587/67476 edited→正确Tampered，gecko original→正确Not tampered）、1张Tampered→Uncertain降级（55762 edited）、1张新增局部FP（Seedream dfe）、1张错误FP改Uncertain（51724auth Fake/Tampered→Uncertain/Uncertain）。</div>
<div class="box"><b>10张Not→Uncertain主因</b><br>{esc(stats['manual_cause_primary_10'])}；次因{esc(stats['manual_cause_secondary_10'])}。主因H=4（首裁前已Uncertain：55762auth、sub15auth、sub04auth、sub19auth）；B=3（Midjourney303、0808、Firefly150f，弱/中响应或可靠性不足/阴性未用）；C=2（67476auth、Midjourney_v7，PIM独立候选干扰）；F=1（9e37，结案旧文覆盖/丢弃已测证据）。</div>
<div class="box"><b>PIM价值</b><br>{esc(stats['manual_value_counts'])}；调用合理性{esc(stats['manual_call_reasonable_counts'])}；返回后使用{esc(stats['manual_use_counts'])}。PIM不是越多越好：2例有效阳性、4例有效阴性（2例用好/2例未用好）、3例有效空间复核、5例无效冗余、8例干扰误导、1例合理保留不确定。</div>
</div>
<p class="warn">优先方向：先修“证据状态与裁决阈值/状态机/结案重写”（特别是Uncertain棘轮、F类旧文覆盖、PIM阴性/阴性候选的显式处置），再决定PIM调用范围；否则减少PIM只能避免干扰，不能修复10张过度弃权。</p>
</section>

<section><h2>一、PIM调用变化分组与质量对照</h2>
<p>按sample_id对齐60图：A0无PIM→A2有PIM = <b>{stats['pim_cross_tab']['added_A0_no_A2_yes']}</b>；A0有→A2无 = <b>{stats['pim_cross_tab']['removed_A0_yes_A2_no']}</b>；两臂均有 = {stats['pim_cross_tab']['both']}；两臂均无 = {stats['pim_cross_tab']['neither']}。与任务预期一致。</p>
<table><tr><th>组</th><th>n</th><th>A0 总体/局部(TP FP AB, F1)</th><th>A1 总体/局部(TP FP AB, F1)</th><th>A2 总体/局部(TP FP AB, F1)</th><th>编辑样本IoU mask均值 A0/A1/A2</th></tr>{gs_rows}</table>
<h4>新增23张 A0→A2 局部结果转移</h4>
<p>{esc(stats['added23_transitions_local'])}</p>
<p>{esc(stats['added23_transitions_overall'])}</p>
<p class="small">关键变化：10张Not tampered→Uncertain（列表见下方卡片排序优先）；improved: autosplice__41587__edited、autosplice__67476__edited（→正确Tampered）；tampered_to_uncertain: autosplice__55762__edited；new_fp: ByteDance_Seedream_v4_dfe536...；其余unchanged。</p>
</section>

<section><h2>二、23张新增PIM调用事实</h2>
<table>
<tr><th>调用数（按图）</th><td>{fac['n_calls_samples_added23']}</td></tr>
<tr><th>触发来源</th><td>{esc(fac['triggers'])}；首裁前调用 {fac['pre_first_verdict_calls']}；分类：{esc(fac['trigger_classes'])}</td></tr>
<tr><th>请求bbox</th><td>带bbox {fac['request_bbox_calls']}（4/4均逐位复制TruFor c1：41587edited、51724auth、55762edited、9e37）；全局/无bbox {fac['request_global_calls']}</td></tr>
<tr><th>PIM返回特征</th><td>有新候选 {fac['with_pim_new_candidates']}；同区支持 {fac['with_same_region_support']}；negative flag {fac['pim_negative_evidence_flag']}；最终引用PIM {fac['pim_final_referenced']}；相对首裁改local {fac['pim_local_changed_vs_first_verdict']}；新FP {fac['pim_new_fp']}；降级 {fac['pim_downgrade']}</td></tr>
</table>
<h4>价值评估汇总</h4>
<table><tr><th>PIM价值类别</th><th>n</th><th>samples</th></tr>{value_rows}</table>
<h4>调用是否合理 / 返回后是否正确使用</h4>
<p>调用合理性：{esc(stats['manual_call_reasonable_counts'])}；返回后使用：{esc(stats['manual_use_counts'])}。</p>
<div class="ok"><b>回答优先级：先修返回后证据理解与裁决，再减少不必要PIM。</b> 证据：23张中明确不必要调用只有63067/Imagen4（planning自述无需补测仍调用）；而返回后使用错误/不足是10张Not→Uncertain（H/B/C/F类）与1张新FP（Seedream dfe）的主因；减少PIM会同时丢掉41587/67476edited 2个有效阳性、4个有效阴性及3个空间复核收益。应先建立证据状态、阴性利用、PIM非独立/低可靠降权与结案证据校验；在此基础上限制无具体疑点/无需补测的自主PIM调用。</div>
</section>

<section><h2>三、10张 Not tampered→Uncertain 归因（A–H，主/次）</h2>
<table><tr><th>码</th><th>类别</th><th>主因n及样本</th><th>次因n及样本</th></tr>{cause_rows}</table>
<p class="small">主因分布：H=4（PIM前首裁已Uncertain：55762auth、canonxt_sub15auth、kodakdcs330_sub04auth、canonxt_sub19auth）；B=3（Midjourney303、0808、Firefly_150f）；C=2（67476auth、Midjourney_v7）；F=1（9e37，结案重写退回未测量旧文）。详细10问逐图回答见卡片。</p>
</section>

<section><h2>四、取消PIM反向对照（A0有→A2无，6张）</h2>
<table><tr><th>sample</th><th>dataset/label/truth</th><th>A0</th><th>A1</th><th>A2</th><th>A0 PIM trigger/bbox</th><th>A0 PIM响应</th><th>A2 reasoning摘要</th></tr>{removed_rows}</table>
<p class="small">反向对照说明：取消PIM并非单向改善或恶化——local正确1→3、TP1→0、FP1→1、abstain4→0、overall正确5→4。44747edited A0 PIM同区支持+强TruFor(.903/.814)→正确Tampered，A2无PIM却拒绝强TruFor→错误Not tampered（模型忽视强TruFor亦是主因）；51724edited A0 Uncertain→A2 Not tampered错误；0824 A0 Uncertain→A2为局部FP（无PIM时过度接受TruFor .832/.519为Tampered）；sub13auth/Glide/Wukong取消PIM后局部改善（但Glide overall Fake正确→Uncertain）。结论：PIM调用/取消必须配合返回后证据使用规则，不能靠简单开关。</p>
</section>

<section><h2>五、逐图卡片（默认10张重点优先；可筛选）</h2>
<div class="controls">
<label>结果变化 <select id="fGroup"><option value="">全部</option>
<option value="ten_not_to_uncertain">10张 Not→Uncertain</option>
<option value="improved">改善(2)</option><option value="new_fp">新增局部FP(1)</option>
<option value="tampered_to_uncertain">Tampered→Uncertain(1)</option>
<option value="other_change">其他结果变化</option><option value="unchanged">判定不变</option></select></label>
<label>数据集 <select id="fDataset"><option value="">全部</option><option value="AutoSplice">AutoSplice</option><option value="Columbia">Columbia</option><option value="GenImage">GenImage</option><option value="MNW">MNW</option><option value="EditBench">EditBench</option></select></label>
<label>问题类别(A-H) <select id="fCause"><option value="">全部</option>
<option value="H">H PIM前已退化</option><option value="B">B 弱/中响应阴性未用</option><option value="C">C PIM独立候选干扰</option>
<option value="F">F 结案重写降级</option><option value="G">G 合理保留不确定</option><option value="A">A 无实质证据过度弃权</option>
<option value="D">D 非内容解释不充分</option><option value="E">E 请求/坐标偏差复核无效</option></select></label>
<label>PIM价值 <select id="fValue"><option value="">全部</option>
<option value="有效阳性">有效阳性</option><option value="有效阴性">有效阴性</option><option value="有效空间复核">有效空间复核</option>
<option value="无效/冗余">无效/冗余</option><option value="干扰/误导">干扰/误导</option><option value="合理保留不确定">合理保留不确定</option></select></label>
<label>调用合理性 <select id="fCall"><option value="">全部</option><option value="合理">合理</option><option value="部分合理">部分合理</option><option value="不合理/不必要">不合理/不必要</option></select></label>
<label>返回后使用 <select id="fUse"><option value="">全部</option><option value="正确">正确</option><option value="部分正确">部分正确</option><option value="错误/不足">错误/不足</option></select></label>
<label>搜索 <input id="fText" placeholder="sample_id / bbox / 备注"></label>
<span id="count" class="small"></span>
</div>
<div id="cards">{cards}</div>
</section>

<section><h2>六、下一轮修改建议（按优先级，离线建议不改运行时）</h2>
<ol>
<li><b>先修证据状态机/裁决（最高优先，解决H/B/A/F）：</b>区分“未测量”“已测无强证据”“已测阴性”“真实冲突”。PROBE低档/高档不应在无局部测量时强制把另一维锁成Uncertain；允许已测阴性/无强候选+自然解释回退Not tampered；修复overall/local联动（sub04auth首裁overall也Uncertain）。</li>
<li><b>结案验收与重写约束（F）：</b>最终verdict/reasoning必须引用于已测专家token；若executed_order含trufor/pim而reasoning出现“无局部编辑测量”或仅引用probe，则拒绝/重写（9e37）；避免控制器反馈或旧模板覆盖最新证据。</li>
<li><b>PIM返回后的结构化采纳（B/C）：</b>把prior候选明确分成confirmed/negative/unrelated；PIM对TruFor候选near-zero登记为阴性证据；PIM独立disjoint候选且<PIM强档(.90)、无可靠性图时不阻止Not tampered；PIM containment/overlap不重复计为独立阳性；PIM单独高响应（尤其人物上半身等）不能单独升级Tampered（Seedream dfe FP）。</li>
<li><b>调用前约束（减少不必要PIM）：</b>要求调用前必须给出具体未决疑点/候选；若planning已自述“无需补测/证据已足够支持Not tampered”，不得仍发call_pim（63067、Imagen4）；鼓励带bbox复核关键候选（仅4/23带bbox且均为复制c1；20/23全局调用降低可解释性）。保留PIM在TruFor边界候选/强候选待确认时的自主复核（41587、67476edited、SD14正例）。</li>
<li><b>保留§14.181动态状态提示与视觉顺序模板；融合§14.180设计：</b>保留动态local_note/深观察优先规划字段顺序，避免新增未审查规则；将§14.180已有的工具覆盖/未测提示与上述“已测阴性 vs 未测”区分融合；把§14.180中有效的强制补测覆盖保留在明确未决冲突，不用于程序性补测。</li>
<li><b>坐标协议（结合坐标页）：</b>自行视觉框存在XY倾向，但PIM请求/最终候选多为复制专家候选；下一轮统一坐标协议时保留专家YX→模型提示转换一次和copy标记，防止修正自行定位时破坏专家候选引用。</li>
<li><b>分层落地：</b>工程层（状态机/verdict校验/结构化PIM解析/坐标adapter/最终文本一致性检查）优先于提示层（证据状态说明/禁止无依据弃权/阴性规则）；采纳层与SFT层用本轮23例+60图重测验证，避免同时改多项难以归因。</li>
</ol>
</section>
</div>
<script>
const cards=[...document.querySelectorAll('.card')];
const ids=['fGroup','fDataset','fCause','fValue','fCall','fUse'];
const els={{}}; ids.forEach(id=>els[id]=document.getElementById(id)); els.text=document.getElementById('fText'); els.count=document.getElementById('count');
function apply(){{
  const g=els.fGroup.value,d=els.fDataset.value,c=els.fCause.value,v=els.fValue.value,ca=els.fCall.value,u=els.fUse.value,t=(els.text.value||'').toLowerCase();
  let n=0;
  for(const el of cards){{
    const causes=(el.dataset.cause||'').split('_');
    const okG=!g||el.dataset.group===g;
    const okD=!d||el.dataset.dataset===d;
    const okC=!c||causes.includes(c);
    const okV=!v||el.dataset.value===v;
    const okCa=!ca||el.dataset.call===ca;
    const okU=!u||el.dataset.use===u;
    const okT=!t||el.textContent.toLowerCase().includes(t);
    const show=okG&&okD&&okC&&okV&&okCa&&okU&&okT;
    el.style.display=show?'':'none'; if(show)n++;
  }}
  els.count.textContent='显示 '+n+' / '+cards.length+' 个卡片';
}}
ids.forEach(id=>document.getElementById(id).addEventListener('change',apply));
els.text.addEventListener('input',apply); apply();
</script>
</body></html>"""
    path = HTML_DIR / "pim_review_23.html"
    path.write_text(html_doc, encoding="utf-8")
    return path


def main():
    ensure_dirs()
    out, groups, per, samples, arms = build_extraction()
    attach_manual(out)
    stats = build_stats(out, groups, per)
    # reorder added for panels/cards: ten first + key changes first stable
    ordered = sorted(out["added"], key=lambda r: (
        0 if r["is_ten"] else 1,
        {"improved": 1, "new_fp": 2, "tampered_to_uncertain": 3, "unchanged": 4}.get(r["result_group"], 5),
        TEN.index(r["sample_id"]) if r["sample_id"] in TEN else 99,
        r["sample_id"]))
    out["added"] = ordered
    idx = MapIndex()
    misses = render_pim_assets(ordered, samples, idx)
    html_path = render_html(out, stats, per)
    write_csv(ordered, OUT / "pim_review_14183.csv")
    write_json(OUT / "pim_review_14183.json", {
        "schema": "pim_review_14183/1",
        "generated_for": "§14.183 offline analysis; added23/removed6; A0/A1/A2",
        "stats": stats,
        "added23": ordered,
        "removed6": out["removed"],
        "cause_definitions": CAUSE_DEFS,
        "map_match_misses": misses,
    })
    print("added", len(ordered), "removed", len(out["removed"]), "html", html_path)
    print("misses", misses)
    print("result groups", stats["added23_result_groups"])
    print("values", stats["manual_value_counts"])
    print("call", stats["manual_call_reasonable_counts"])
    print("use", stats["manual_use_counts"])
    print("cause10", stats["manual_cause_primary_10"], stats["manual_cause_secondary_10"])
    print("facts", stats["pim_call_facts"])


if __name__ == "__main__":
    main()
