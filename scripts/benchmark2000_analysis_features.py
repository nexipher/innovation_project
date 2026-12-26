#!/usr/bin/env python3
"""Read-only feature extraction for frozen benchmark2000 seven-group analysis.

Loads truth offline by sample_id, expert records/caches and agent records/traces.
Handles partial data (batches present so far) so the same code powers batch001
validation previews, stage reports and the final 2000-image analysis.
"""
from __future__ import annotations
import collections, hashlib, json, math, statistics
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
import sys
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import benchmark2000_common as C
from eval200_14142_common import map_metrics, mask_data, regions_iou, bbox_iou
from utils.eval_metrics import project_prediction

SYSTEM_FAILURE = "SYSTEM_FAILURE"
GROUPS = list(C.GROUP_ORDER)
AGENT_GROUPS = ["F_fast", "G_auto_deep", "D_fixed_dual", "E_fixed_triple"]
DEEP_GROUPS = ["G_auto_deep", "D_fixed_dual", "E_fixed_triple"]
OVERALL_GROUPS = ["A_probe", "F_fast", "G_auto_deep", "D_fixed_dual", "E_fixed_triple"]
LOCAL_GROUPS = ["B_trufor", "G_auto_deep", "D_fixed_dual", "E_fixed_triple"]
LOC_HOST_GROUPS = ["B_trufor", "C_pim", "G_auto_deep", "D_fixed_dual", "E_fixed_triple", "F_fast"]
CONTENT_ORDER = ["人物", "文档", "自然", "建筑", "商品", "活动"]
DST = C.DATA


def jload(p, default=None):
    p = Path(p)
    if not p.exists():
        return default
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def load_jsonl(p):
    rows = []
    if Path(p).exists():
        for line in Path(p).read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    rows.append(json.loads(line))
                except Exception:
                    pass
    return rows


def load_truth():
    return jload(C.MANIFESTS / "offline_truth_benchmark2000.json")["truth"]


def load_samples():
    payload = jload(C.MANIFESTS / "samples_2000_anonymous.json")
    return payload["samples"]


def load_group_records(group: str):
    """Return {sid: record} with _batch_dir attached; includes failure stubs."""
    base = C.group_out_dir(group)
    out = {}
    failures = []
    for batch in range(1, 101):
        d = base / f"batch{batch:03d}"
        rows = jload(d / "records.json", None)
        if not isinstance(rows, list):
            rows = None
        if rows is None:
            rows = load_jsonl(d / "records.jsonl")
        seen = set()
        for r in rows:
            if isinstance(r, dict) and r.get("sample_id"):
                sid = str(r["sample_id"])
                if sid in seen:
                    continue
                seen.add(sid)
                row = dict(r)
                row["_batch_dir"] = str(d)
                row["_batch"] = batch
                out[sid] = row
        for f in (jload(d / "failures.json", []) or []):
            if not isinstance(f, dict):
                continue
            sid = str(f.get("sample_id") or "")
            if sid and sid not in out and sid not in seen:
                out[sid] = {"sample_id": sid, "group": group, "batch": batch,
                            "order": f.get("order"), "_batch_dir": str(d),
                            "_batch": batch, "_failure_stub": f}
                failures.append({**f, "_batch": batch})
    return out, failures


def mask_cache_for(truth, sids=None):
    out = {}
    for sid, t in truth.items():
        if sids is not None and sid not in sids:
            continue
        if t.get("mask_rel"):
            sample = {"path": str(ROOT / t["image"]), "mask_path": str(DST / t["mask_rel"])}
            md = mask_data(sample)
            out[sid] = md
    return out


def raster_box_iou(md, bbox_1000):
    if md is None or not bbox_1000 or len(bbox_1000) != 4:
        return {"iou_bbox": 0.0, "iou_mask": 0.0, "hit": False}
    return regions_iou([{"bbox": bbox_1000}], md)


def map_pixel_metrics(mp, md):
    """Pixel-level map>=0.5 mask IoU + high-pixel bbox IoU."""
    if mp is None or md is None:
        return {"has_high": False, "iou_bbox": 0.0, "iou_mask": 0.0,
                "map_pixel_iou": 0.0, "hit": False, "high_fraction": None, "peak": None}
    width, height, mask_pixels, truth_bbox = md
    arr = np.asarray(mp, dtype=np.float32)
    if arr.ndim == 3:
        arr = arr[..., 0]
    if arr.shape[:2] != (height, width):
        import cv2
        arr = cv2.resize(arr, (width, height), interpolation=cv2.INTER_LINEAR)
    mm = map_metrics(arr, height, width, md)
    high = arr >= 0.5
    inter = int((high & mask_pixels).sum())
    union = int((high | mask_pixels).sum())
    mm["map_pixel_iou"] = inter / union if union else 0.0
    mm["pred_bbox_1000"] = mm.get("pred_bbox_1000")
    mm["high_fraction"] = float(high.mean())
    mm["peak"] = float(np.nanmax(arr)) if arr.size else None
    return mm


def _candidate_summary_list(cands, md):
    out = []
    for i, c in enumerate(cands or []):
        if not isinstance(c, dict):
            continue
        bbox = c.get("bbox_normalized_1000") or c.get("bbox") or c.get("bbox_norm") or None
        if isinstance(bbox, dict):
            bbox = [bbox.get(k) for k in ("y0", "x0", "y1", "x1")]
        ri = raster_box_iou(md, bbox) if md is not None else {"iou_bbox": None, "iou_mask": None, "hit": False}
        out.append({
            "rank": i + 1, "candidate_id": c.get("candidate_id"),
            "bbox_normalized_1000": bbox,
            "mean_response": c.get("mean_response"),
            "strength": c.get("strength"),
            "strong_candidate": bool(c.get("strong_candidate")),
            "strength_basis": c.get("strength_basis") or c.get("strong_basis"),
            "sources": c.get("sources"),
            "gt_hit": bool(ri.get("hit")) if md is not None else None,
            "iou_bbox": float(ri.get("iou_bbox") or 0.0) if md is not None else None,
            "iou_mask": float(ri.get("iou_mask") or 0.0) if md is not None else None,
        })
    return out


def _evidence_profile(record):
    order = record.get("executed_order")
    if not isinstance(order, list):
        order = []
    ev_audit = record.get("evidence_audit") if isinstance(record.get("evidence_audit"), dict) else {}
    spat = record.get("spatial_evidence_audit") if isinstance(record.get("spatial_evidence_audit"), dict) else {}
    ev_ids = ev_audit.get("evidence_ids") or []
    cands = ev_audit.get("candidates") or []
    rels = ev_audit.get("cross_expert_spatial_relations") or []
    rel_types = collections.Counter()
    for r in rels:
        if isinstance(r, dict):
            rel_types[str(r.get("relation_type") or r.get("spatial_relation") or "unknown")] += 1
    return {
        "order": order,
        "calls": len(order),
        "distinct_tools": len(set(str(x) for x in order)),
        "first_tool": record.get("first_tool") or (order[0] if order else None),
        "trufor_called": "trufor" in order,
        "pim_called": bool(record.get("pim_called") or "pim" in order),
        "probe_called": "probe" in order,
        "evidence_ids": ev_ids,
        "n_evidence": len(ev_ids),
        "candidate_count": len(cands),
        "strong_candidate_count": sum(1 for c in cands if isinstance(c, dict) and c.get("strong_candidate")),
        "dual_same_region_present": bool(ev_audit.get("dual_same_region_present")),
        "high_response_low_reliability_present": bool(ev_audit.get("high_response_low_reliability_present")),
        "low_response_present": bool(ev_audit.get("low_response_present")),
        "local_experts_conflict": bool(ev_audit.get("local_experts_conflict")),
        "spatial_relation_counts": dict(rel_types),
        "spatial_relation_present": bool(ev_audit.get("spatial_relation_present")),
        "spatial_n_defect": (spat.get("summary") or {}).get("n_defect"),
        "spatial_n_findings": (spat.get("summary") or {}).get("n_findings"),
        "candidate_adoption_audit_summary": record.get("candidate_adoption_audit_summary") if isinstance(record.get("candidate_adoption_audit_summary"), dict) else {},
    }


def _abstention_profile(record):
    ab = record.get("abstention_reasons") if isinstance(record.get("abstention_reasons"), dict) else {}
    out = {}
    for dim in ("overall", "local"):
        d = ab.get(dim) if isinstance(ab.get(dim), dict) else {}
        if not d:
            out[dim] = {}
            continue
        sem = d.get("semantic_audit") if isinstance(d.get("semantic_audit"), dict) else {}
        matched = sem.get("matched") if isinstance(sem.get("matched"), dict) else {}
        out[dim] = {
            "abstention_kind": d.get("abstention_kind"),
            "cause_kind": d.get("cause_kind"),
            "cause_group": d.get("cause_group"),
            "upper_category": d.get("upper_category"),
            "primary_reason": d.get("primary_reason"),
            "secondary_reasons": d.get("secondary_reasons") or [],
            "model_active_abstention": bool(d.get("model_active_abstention")),
            "system_execution_failure": bool(d.get("system_execution_failure")),
            "forced_by_budget": bool(d.get("forced_by_budget")),
            "semantic_matched_codes": sorted(matched.keys()),
            "semantic_matched": {k: len(v) if isinstance(v, list) else bool(v) for k, v in matched.items()},
            "evidence_ids": d.get("evidence_ids") or [],
        }
    return out


def _behavior_profile(record, trace, proj):
    md = (trace.get("metadata") or {}) if isinstance(trace, dict) else {}
    mcs = record.get("model_calls") or md.get("model_calls") or []
    invalid_attempts = [mc for mc in mcs if isinstance(mc, dict) and not bool(mc.get("valid", True))]
    fmt_cats = collections.Counter()
    for mc in invalid_attempts:
        raw = str(mc.get("raw_output") or "")
        code = str(mc.get("format_error_code") or "")
        low = raw.lower()
        if mc.get("repetition_detected") or "repetition" in code:
            cat = "repetition_degenerate"
        elif "truncated" in code or (mc.get("generation_stats") or {}).get("truncated"):
            cat = "truncated_generation"
        elif "missing_required_block" in code:
            cat = "missing_required_block"
        else:
            cat = code or "other"
        fmt_cats[cat] += 1
    events = md.get("investigation_events") or record.get("investigation_events") or []
    triggers = collections.Counter()
    trigger_by_tool = collections.defaultdict(collections.Counter)
    retest_events = []
    last_check_retests = 0
    pim_review_calls = 0
    for e in events:
        if not isinstance(e, dict):
            continue
        kind = str(e.get("kind") or "")
        if kind == "expert_request":
            status = e.get("request_status", "executed")
            executed = e.get("executed", True) is not False and status == "executed"
            if not executed:
                continue
            tool = str(e.get("tool") or "")
            trig = str(e.get("trigger") or "unknown")
            triggers[trig] += 1
            trigger_by_tool[tool][trig] += 1
            if "last_check" in trig or "recheck" in trig:
                last_check_retests += 1
            if tool == "pim" and any(k in trig for k in ("review", "retest", "last_check")):
                pim_review_calls += 1
            if any(k in trig for k in ("retest", "review", "last_check", "recheck")):
                retest_events.append({"tool": tool, "trigger": trig,
                                      "turn": e.get("turn")})
    lc = record.get("last_check_checks")
    if not isinstance(lc, list):
        lc = md.get("last_check_checks") or []
    lc_unresolved = record.get("last_check_unresolved")
    if lc_unresolved is None:
        lc_unresolved = md.get("last_check_unresolved")
    fv = trace.get("final_verdict") if isinstance(trace, dict) else None
    if not isinstance(fv, dict):
        fv = record.get("final_verdict") if isinstance(record.get("final_verdict"), dict) else {}
    vv = fv.get("verdict_validation") if isinstance(fv.get("verdict_validation"), dict) else (record.get("verdict_validation") or {})
    ta = vv.get("turn_accounting") if isinstance(vv.get("turn_accounting"), dict) else (fv.get("turn_accounting") or record.get("turn_accounting") or {})
    ef = vv.get("extra_final_only") if isinstance(vv.get("extra_final_only"), dict) else {}
    fva = record.get("first_verdict_attempt") or md.get("first_verdict_attempt") or {}
    first_verdict = fva.get("verdict") if isinstance(fva, dict) else None
    first_local = fva.get("local_manipulation") if isinstance(fva, dict) else None
    sys_fail = bool(proj.get("valid_overall") == SYSTEM_FAILURE or proj.get("valid_local") == SYSTEM_FAILURE)
    status = proj.get("final_status") or {}
    forced = record.get("forced_calls") if isinstance(record.get("forced_calls"), list) else []
    return {
        "halting_reason": record.get("halting_reason") or md.get("halting_reason"),
        "verdict_status": record.get("verdict_status") or status.get("verdict_status"),
        "verdict_validation_status": vv.get("status") if isinstance(vv, dict) else None,
        "verdict_validation_failed": bool(record.get("verdict_validation_failed")),
        "evidence_check_status": record.get("evidence_check_status") or md.get("evidence_check_status"),
        "protocol_violations": int(record.get("protocol_violations") or 0),
        "format_retries": int(record.get("format_retries") or 0),
        "model_call_attempts": int(record.get("model_call_attempts") or len(mcs) or 0),
        "model_calls_n": len(mcs),
        "invalid_model_calls_n": len(invalid_attempts),
        "format_invalid_categories": dict(fmt_cats),
        "truncated_calls": int(record.get("truncated_calls") or 0),
        "extra_final_only_used": bool((isinstance(ef, dict) and ef.get("used")) or (isinstance(record.get("extra_final_only"), dict) and record["extra_final_only"].get("used")) or int(ta.get("extra_final_validation_turns") or 0)),
        "forced_conclusion_turns": int(ta.get("forced_conclusion_turns") or 0),
        "turn_accounting": ta,
        "first_verdict_attempt": fva if isinstance(fva, dict) else {},
        "first_verdict_attempt_verdict": first_verdict,
        "first_verdict_attempt_local": first_local,
        "error_corrected": bool(first_verdict and record.get("verdict") and first_verdict != record.get("verdict")),
        "local_error_corrected": bool(first_local and record.get("local_manipulation") and first_local != record.get("local_manipulation")),
        "corrected_calls_requested": (vv.get("corrected_calls_requested") if isinstance(vv, dict) else None) or [],
        "corrected_calls_executed": bool(vv.get("corrected_calls_executed") if isinstance(vv, dict) else False),
        "format_retry_present": bool(record.get("format_retries") or invalid_attempts),
        "model_turns": int(record.get("model_turns") or md.get("model_turn_count") or 0),
        "input_tokens": int(record.get("input_tokens") or 0),
        "generated_tokens": int(record.get("generated_tokens") or 0),
        "synthesis_status": record.get("synthesis_status") or ((fv.get("independent_synthesis") or {}).get("status") if isinstance(fv, dict) and isinstance(fv.get("independent_synthesis"), dict) else None),
        "synthesis_failure_reason": record.get("synthesis_failure_reason"),
        "synthesis_elapsed_s": record.get("synthesis_elapsed_s"),
        "synthesis_input_tokens": record.get("synthesis_input_tokens"),
        "synthesis_generated_tokens": record.get("synthesis_generated_tokens"),
        "synthesis_truncated": bool(record.get("synthesis_truncated")),
        "synthesis_output_text": record.get("synthesis_output_text") or record.get("synthesis"),
        "has_synthesis": bool(record.get("synthesis") or record.get("synthesis_output_text")),
        "report_present": bool(str(record.get("report") or "").strip()),
        "evidence_cited_in_final": bool(record.get("evidence_check_status") == "pass"),
        "investigation_triggers": dict(triggers),
        "investigation_triggers_by_tool": {k: dict(v) for k, v in trigger_by_tool.items()},
        "retest_events": retest_events,
        "last_check_retests": last_check_retests,
        "pim_review_calls": pim_review_calls,
        "last_check_checks_n": len(lc),
        "last_check_unresolved": lc_unresolved,
        "budget_exhausted": bool(status.get("budget_exhausted") or record.get("halting_reason") == "budget_exhausted"),
        "system_failure": sys_fail,
        "failure_category": proj.get("failure_category"),
        "failure_reason": status.get("failure_reason"),
        "forced_calls_n": len(forced),
        "forced_call_sequence": [e.get("call") for e in forced if isinstance(e, dict)],
        "fixed_calls_requested": record.get("fixed_calls_requested") or [],
        "fixed_calls_verified": record.get("fixed_calls_verified"),
        "stage_timing": record.get("stage_timing") if isinstance(record.get("stage_timing"), dict) else {},
        "elapsed_s": record.get("elapsed_s"),
        "investigation_elapsed_s": record.get("investigation_elapsed_s") or (record.get("stage_timing") or {}).get("investigation_elapsed_s") if isinstance(record.get("stage_timing"), dict) else record.get("investigation_elapsed_s"),
        "total_elapsed_s": record.get("total_elapsed_s") or (record.get("stage_timing") or {}).get("total_elapsed_s") if isinstance(record.get("stage_timing"), dict) else record.get("total_elapsed_s"),
        "end_to_end_elapsed_s": record.get("end_to_end_elapsed_s") or (record.get("stage_timing") or {}).get("end_to_end_elapsed_s") if isinstance(record.get("stage_timing"), dict) else record.get("end_to_end_elapsed_s"),
        "peak_vram_gb": record.get("peak_vram_gb"),
        "synthesis_calls": (md.get("independent_synthesis_calls") if isinstance(md, dict) else None),
    }


def _localization_from_regions(regions, md):
    if md is None:
        return {"regions_n": 0, "top1_iou_bbox": None, "top1_iou_mask": None,
                "top1_hit": False, "any_iou_bbox": None, "any_iou_mask": None,
                "any_hit": False, "top1_bbox": None}
    regs = []
    for rr in regions or []:
        if not isinstance(rr, dict):
            continue
        bbox = rr.get("bbox_normalized_1000") or rr.get("bbox")
        if isinstance(bbox, list) and len(bbox) == 4:
            regs.append({"bbox": bbox})
    if not regs:
        return {"regions_n": 0, "top1_iou_bbox": 0.0, "top1_iou_mask": 0.0,
                "top1_hit": False, "any_iou_bbox": 0.0, "any_iou_mask": 0.0,
                "any_hit": False, "top1_bbox": None}
    top1 = raster_box_iou(md, regs[0]["bbox"])
    anyr = regions_iou(regs, md)
    return {"regions_n": len(regs), "top1_iou_bbox": float(top1.get("iou_bbox") or 0.0),
            "top1_iou_mask": float(top1.get("iou_mask") or 0.0),
            "top1_hit": bool(top1.get("hit")),
            "any_iou_bbox": float(anyr.get("iou_bbox") or 0.0),
            "any_iou_mask": float(anyr.get("iou_mask") or 0.0),
            "any_hit": bool(anyr.get("hit")),
            "top1_bbox": regs[0]["bbox"]}


def _trace_for_record(record):
    tp = record.get("trace_path")
    if not tp:
        return {}
    p = Path(tp) if Path(tp).is_absolute() else ROOT / tp
    return jload(p, {}) or {}


def build_features(truth=None, sids=None, include_traces=True, verbose=False):
    """Return (truth, mask_cache, records_by_group, features[group][sid])."""
    truth = truth or load_truth()
    samples = load_samples()
    if sids is not None:
        sids = set(sids)
        samples = [s for s in samples if s["sample_id"] in sids]
    sample_by_sid = {s["sample_id"]: s for s in samples}
    mask_cache = mask_cache_for(truth, sids=sids)
    records_by_group = {}
    failures_by_group = {}
    features = {}
    for group in GROUPS:
        recs, fails = load_group_records(group)
        if sids is not None:
            recs = {k: v for k, v in recs.items() if k in sids}
        records_by_group[group] = recs
        failures_by_group[group] = fails
    for group in GROUPS:
        recs = records_by_group[group]
        features[group] = {}
        for s in samples:
            sid = s["sample_id"]
            t = truth.get(sid) or {}
            r = recs.get(sid)
            base = _base_feature(sid, t, s, group)
            if r is None:
                upd = {"record_missing": True, "failure_stub": True,
                       "system_failure": True,
                       "system_failure_source": "missing_record_or_failure_entry"}
                if group in OVERALL_GROUPS:
                    upd["formal_overall"] = SYSTEM_FAILURE
                    upd["raw_overall"] = SYSTEM_FAILURE
                if group in LOCAL_GROUPS:
                    upd["formal_local"] = SYSTEM_FAILURE
                    upd["raw_local"] = SYSTEM_FAILURE
                    upd["local_applicable"] = True
                base.update(upd)
                features[group][sid] = base
                continue
            base["record_missing"] = False
            if group == "A_probe":
                p = r.get("probe") or {}
                score = p.get("raw_score")
                decision = p.get("decision") or ("Fake" if isinstance(score, (int, float)) and score >= 0.5 else "Real")
                base.update({
                    "score_probe": score, "threshold_probe": p.get("threshold", 0.5),
                    "probe_support": p.get("support"), "probe_strength": p.get("strength"),
                    "formal_overall": decision, "raw_overall": decision,
                    "formal_local": None, "raw_local": None, "local_applicable": False,
                    "system_failure": False, "verdict_accepted": True,
                    "expert_elapsed_s": p.get("elapsed_s"),
                    "elapsed_s": p.get("elapsed_s"),
                    "total_elapsed_s": p.get("elapsed_s"),
                    "end_to_end_elapsed_s": p.get("elapsed_s"),
                    "expert_calls": 1,
                })
            elif group == "B_trufor":
                tf = r.get("trufor") or {}
                score = tf.get("score")
                ldec = tf.get("local_decision") or ("Tampered" if isinstance(score, (int, float)) and score >= 0.5 else "Not tampered")
                base.update({
                    "score_trufor": score, "threshold_trufor": tf.get("threshold", 0.5),
                    "trufor_support": tf.get("support"),
                    "trufor_strong_candidate": bool(tf.get("strong_candidate")),
                    "trufor_strong_basis": tf.get("strong_basis"),
                    "trufor_candidates": _candidate_summary_list(tf.get("candidates"), mask_cache.get(sid)),
                    "formal_overall": None, "raw_overall": None,
                    "formal_local": ldec, "raw_local": ldec, "local_applicable": True,
                    "system_failure": False, "verdict_accepted": True,
                    "expert_elapsed_s": tf.get("per_image_mean_s"),
                    "elapsed_s": tf.get("per_image_mean_s"),
                    "total_elapsed_s": tf.get("per_image_mean_s"),
                    "end_to_end_elapsed_s": tf.get("per_image_mean_s"),
                    "expert_calls": 1,
                    "expert_timings": [],
                    "_trufor_record": tf,
                })
            elif group == "C_pim":
                pm = r.get("pim") or {}
                base.update({
                    "score_probe": None, "score_trufor": None,
                    "pim_has_high_response": bool(pm.get("has_high_response")),
                    "pim_strong_candidate": bool(pm.get("strong_candidate")),
                    "pim_candidates": _candidate_summary_list(pm.get("candidates"), mask_cache.get(sid)),
                    "pim_has_image_level_score": bool(pm.get("has_image_level_score")),
                    "pim_raw_metric": pm.get("raw_metric"),
                    "formal_overall": None, "raw_overall": None,
                    "formal_local": None, "raw_local": None, "local_applicable": False,
                    "system_failure": False, "verdict_accepted": True,
                    "expert_elapsed_s": pm.get("elapsed_s"),
                    "elapsed_s": pm.get("elapsed_s"),
                    "total_elapsed_s": pm.get("elapsed_s"),
                    "end_to_end_elapsed_s": pm.get("elapsed_s"),
                    "expert_calls": 1,
                    "expert_timings": [],
                    "_pim_record": pm,
                })
            else:
                trace = _trace_for_record(r) if include_traces else {}
                proj = project_prediction(r, trace)
                status = proj.get("final_status") or {}
                md_meta = (trace.get("metadata") or {}) if isinstance(trace, dict) else {}
                ev = _evidence_profile(r)
                # overwrite candidate lists with GT-aware bbox IoU
                cands_gt = _candidate_summary_list(
                    ((r.get("evidence_audit") or {}).get("candidates") if isinstance(r.get("evidence_audit"), dict) else []),
                    mask_cache.get(sid))
                base.update({
                    "formal_overall": proj.get("valid_overall"),
                    "raw_overall": proj.get("raw_overall"),
                    "formal_local": proj.get("valid_local"),
                    "raw_local": proj.get("raw_local"),
                    "local_applicable": bool(proj.get("local_applicable")),
                    "verdict_accepted": bool(status.get("verdict_accepted")),
                    "system_failure": bool(proj.get("valid_overall") == SYSTEM_FAILURE or (proj.get("local_applicable") and proj.get("valid_local") == SYSTEM_FAILURE)),
                    "system_failure_overall": proj.get("valid_overall") == SYSTEM_FAILURE,
                    "system_failure_local": bool(proj.get("local_applicable") and proj.get("valid_local") == SYSTEM_FAILURE),
                    "model_active_uncertain": bool(proj.get("model_active_uncertain")),
                    "failure_category": proj.get("failure_category"),
                    "failure_reason": status.get("failure_reason"),
                    "verdict_validation_failed": bool(proj.get("verdict_validation_failed")),
                    "objective_validation_failed": bool(proj.get("objective_validation_failed")),
                    "verdict": r.get("verdict"),
                    "local_manipulation": r.get("local_manipulation"),
                    "score_probe": r.get("probe_score"),
                    "score_trufor": r.get("trufor_score"),
                    "certainty": r.get("certainty"),
                    "report_text": r.get("report"),
                    "reasoning_text": r.get("reasoning"),
                    "synthesis_text": r.get("synthesis"),
                    "suspicious_regions": r.get("suspicious_regions") or [],
                    "valid_regions": proj.get("valid_regions") or [],
                    "raw_regions": proj.get("raw_regions") or [],
                    "trace_path": r.get("trace_path"),
                    "trace_metadata_summary": {
                        "request_mode": md_meta.get("request_mode"),
                        "available_tools": md_meta.get("available_tools"),
                        "last_check": md_meta.get("last_check"),
                        "fast_real_guard": md_meta.get("fast_real_guard"),
                        "system_prompt_sha16": (md_meta.get("system_prompt") or {}).get("sha256") if isinstance(md_meta.get("system_prompt"), dict) else None,
                        "model_label": md_meta.get("model_label"),
                        "evidence_check_status": md_meta.get("evidence_check_status"),
                        "spatial_evidence_audit_summary": (md_meta.get("spatial_evidence_audit") or {}).get("summary") if isinstance(md_meta.get("spatial_evidence_audit"), dict) else None,
                        "candidate_adoption_audit": md_meta.get("candidate_adoption_audit"),
                    },
                    "evidence_profile": ev,
                    "evidence_candidates_gt": cands_gt,
                    "abstention": _abstention_profile(r),
                    "behavior": _behavior_profile(r, trace, proj),
                    "expert_timings": r.get("expert_timings") or [],
                    "expert_calls": int(r.get("expert_calls") or len(ev.get("order") or []) or 0),
                    "peak_vram_gb": r.get("peak_vram_gb"),
                    "input_tokens": int(r.get("input_tokens") or 0),
                    "generated_tokens": int(r.get("generated_tokens") or 0),
                    "model_turns": int(r.get("model_turns") or 0),
                    "format_retries": int(r.get("format_retries") or 0),
                    "group_config": r.get("group_config") or {},
                    "evidence_audit": r.get("evidence_audit") if isinstance(r.get("evidence_audit"), dict) else {},
                    "evidence_check_status": r.get("evidence_check_status") or md_meta.get("evidence_check_status"),
                    "executed_order": ev.get("order") or [],
                    "heuristic_verdict_accepted": bool(status.get("accepted")),
                })
                c_pim_rec = (records_by_group.get("C_pim") or {}).get(sid) or {}
                pm0 = c_pim_rec.get("pim") or {}
                base["_pim_record"] = {"cache_key": pm0.get("cache_key"),
                                       "map_cache_path": pm0.get("map_cache_path"),
                                       "has_high_response": pm0.get("has_high_response"),
                                       "strong_candidate": pm0.get("strong_candidate")}
                if not base.get("evidence_check_status"):
                    base["evidence_check_status"] = md_meta.get("evidence_check_status")
                # trace evidence chain & conversation audit for workbench/feature use
                if include_traces and isinstance(trace, dict):
                    ev_chain = []
                    for e in trace.get("evidence_chain") or []:
                        if isinstance(e, dict):
                            ev_chain.append({k: e.get(k) for k in (
                                "evidence_id", "evidence_name", "call_id", "source",
                                "raw_metric", "strength", "support", "region",
                                "region_normalized_1000", "measurement_scope",
                                "phenomenon", "reasoning")})
                    base["evidence_chain"] = ev_chain
                    base["trace_conversations_n"] = len(trace.get("conversations") or [])
                    base["trace_ground_truth_none"] = trace.get("ground_truth") is None
                if isinstance(r.get("evidence_audit"), dict) and not base.get("evidence_profile"):
                    base["evidence_profile"] = {}
            # localization metrics
            base.update(_compute_group_localization(group, sid, r, truth, mask_cache, base))
            features[group][sid] = base
    return truth, mask_cache, records_by_group, features


def _base_feature(sid, t, sample, group):
    return {
        "sample_id": sid, "group": group, "batch": t.get("batch", sample.get("batch")),
        "order": t.get("order", sample.get("order")), "path": sample.get("path") or str(ROOT / str(t.get("image"))),
        "truth_overall": t.get("truth_overall"), "truth_local": t.get("truth_local"),
        "truth_group": t.get("truth_group"), "module": t.get("module"),
        "dataset": t.get("dataset"), "subsource": t.get("subsource"),
        "content_class": t.get("content_class"), "content_label": t.get("content_label"),
        "edit_method": t.get("edit_method"), "edit_detail": t.get("edit_detail"),
        "generator": t.get("generator"), "era_bin": t.get("era_bin"),
        "era_year": t.get("era_year"), "mask_kind": t.get("mask_kind"),
        "mask_rel": t.get("mask_rel"), "mask_area_ratio": t.get("mask_area_ratio"),
        "mask_subsets": t.get("mask_subsets") or [],
        "localization_scope": t.get("localization_scope"),
        "bbox_iou_applicable": bool(t.get("bbox_iou_applicable")),
        "mask_iou_applicable": bool(t.get("mask_iou_applicable")),
        "localization_primary_metric_eligible": bool(t.get("localization_primary_metric_eligible")),
        "imd2020_localization_ambiguous": bool(t.get("imd2020_localization_ambiguous")),
        "history_unseen_dataset": bool(t.get("history_unseen_dataset")),
        "source_id": t.get("source_id"), "base_group": t.get("base_group"),
        "donor_group": t.get("donor_group"), "candidate_id": t.get("candidate_id"),
        "formal_overall": None, "raw_overall": None, "formal_local": None,
        "raw_local": None, "local_applicable": False, "system_failure": False,
        "score_probe": None, "score_trufor": None,
    }


def _compute_group_localization(group, sid, r, truth, mask_cache, feat):
    t = truth.get(sid) or {}
    md = mask_cache.get(sid)
    edited = t.get("truth_local") == "Tampered"
    loc = {
        "edited": edited, "has_mask": md is not None,
        "primary_eligible": bool(t.get("localization_primary_metric_eligible")),
        "bbox_iou_applicable": bool(t.get("bbox_iou_applicable")),
        "mask_iou_applicable": bool(t.get("mask_iou_applicable")),
        "mask_subsets": t.get("mask_subsets") or [],
        "mask_kind": t.get("mask_kind"),
    }
    if not edited or md is None:
        loc["not_applicable_reason"] = "unedited_or_no_mask"
        return {"localization": loc}
    if group == "B_trufor":
        tf = r.get("trufor") or {}
        cpath = Path(str(tf.get("map_cache_path") or ""))
        if cpath.exists():
            z = np.load(cpath, allow_pickle=True)
            arr = z["map"] if "map" in z.files else None
            conf = z["conf"] if "conf" in z.files else None
            mm = map_pixel_metrics(arr, md)
            loc["raw_map"] = {"has_high": mm.get("has_high"), "iou_bbox": mm.get("iou_bbox"),
                              "iou_mask": mm.get("iou_mask"), "map_pixel_iou": mm.get("map_pixel_iou"),
                              "hit": mm.get("hit"), "high_fraction": mm.get("high_fraction"),
                              "peak": mm.get("peak")}
            if conf is not None:
                c = np.asarray(conf, dtype=np.float32)
                loc["raw_map"]["reliability_mean"] = float(np.mean(c))
                loc["raw_map"]["reliability_p10"] = float(np.percentile(c, 10))
                loc["raw_map"]["reliability_peak_pixel"] = float(np.max(c))
            cs = _candidate_summary_list(tf.get("candidates"), md)
            loc["candidates"] = cs
            loc["candidate_top1"] = cs[0] if cs else None
            anyi = regions_iou([{"bbox": c["bbox_normalized_1000"]} for c in cs
                                if c.get("bbox_normalized_1000")], md) if cs else {"iou_bbox": 0.0, "iou_mask": 0.0, "hit": False}
            loc["candidate_any"] = {"iou_bbox": float(anyi.get("iou_bbox") or 0.0),
                                    "iou_mask": float(anyi.get("iou_mask") or 0.0),
                                    "hit": bool(anyi.get("hit"))}
            z.close()
    elif group == "C_pim":
        pm = r.get("pim") or {}
        cpath = Path(str(pm.get("map_cache_path") or ""))
        if cpath.exists():
            z = np.load(cpath, allow_pickle=True)
            arr = (z["map_uint8"].astype(np.float32) / 255.0) if "map_uint8" in z.files else np.asarray(z["map"], dtype=np.float32)
            mm = map_pixel_metrics(arr, md)
            loc["raw_map"] = {"has_high": mm.get("has_high"), "iou_bbox": mm.get("iou_bbox"),
                              "iou_mask": mm.get("iou_mask"), "map_pixel_iou": mm.get("map_pixel_iou"),
                              "hit": mm.get("hit"), "high_fraction": mm.get("high_fraction"),
                              "peak": mm.get("peak")}
            cs = _candidate_summary_list(pm.get("candidates"), md)
            loc["candidates"] = cs
            loc["candidate_top1"] = cs[0] if cs else None
            anyi = regions_iou([{"bbox": c["bbox_normalized_1000"]} for c in cs
                                if c.get("bbox_normalized_1000")], md) if cs else {"iou_bbox": 0.0, "iou_mask": 0.0, "hit": False}
            loc["candidate_any"] = {"iou_bbox": float(anyi.get("iou_bbox") or 0.0),
                                    "iou_mask": float(anyi.get("iou_mask") or 0.0),
                                    "hit": bool(anyi.get("hit"))}
            z.close()
    elif group in ("G_auto_deep", "D_fixed_dual", "E_fixed_triple", "F_fast"):
        valid_regions = feat.get("valid_regions") or []
        raw_regions = feat.get("raw_regions") or []
        loc["final_valid"] = _localization_from_regions(valid_regions, md)
        loc["final_raw"] = _localization_from_regions(raw_regions, md)
        # candidate regions from evidence_audit (GT-aware)
        cs = feat.get("evidence_candidates_gt") or []
        loc["candidates"] = cs
        loc["candidate_top1"] = cs[0] if cs else None
        anyi = regions_iou([{"bbox": c["bbox_normalized_1000"]} for c in cs
                            if c.get("bbox_normalized_1000")], md) if cs else {"iou_bbox": 0.0, "iou_mask": 0.0, "hit": False}
        loc["candidate_any"] = {"iou_bbox": float(anyi.get("iou_bbox") or 0.0),
                                "iou_mask": float(anyi.get("iou_mask") or 0.0),
                                "hit": bool(anyi.get("hit"))}
    return {"localization": loc}
