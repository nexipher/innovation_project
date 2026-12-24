#!/usr/bin/env python3
"""§14.193 B0(main fbe1c65b) vs B1(A1-Fix) cross-domain80 analysis."""
from __future__ import annotations

import argparse
import collections
import csv
import json
import math
import statistics
import sys
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from eval200_14142_common import mask_data, regions_iou  # noqa: E402
from utils.eval_metrics import (  # noqa: E402
    dual_metrics,
    project_prediction,
)

EXP = ROOT / "sft_data/deep_a1_validation_fix_14191_20261224"
OUT_ROOT = EXP / "cross_domain80"
PILOT = ROOT / "sft_data/pilot50_cross_domain_14171_20261222"
EVAL30 = ROOT / "sft_data/eval30_standardized_14173_20261222"
CATNET_PILOT = ROOT / "sft_data/catnet_pilot50_14172_20261222"
TRUTH50 = PILOT / "manifests/truth_50.json"
TRUTH30 = EVAL30 / "manifests/truth_30.json"

DATASET_CLASS = {
    "FakeFlickr": "natural", "COVERAGE": "natural", "CORD": "natural",
    "OpenForensics": "face", "FFHQ-FM-GAN": "face",
    "FFHQ-FM-Diffusion": "face",
    "DocTamper": "document", "AIForge-Doc-v2": "document",
}


def _json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _load_records_dir(paths) -> dict[str, dict]:
    out = {}
    for p in paths:
        p = Path(p)
        if p.suffix == ".jsonl":
            if not p.exists():
                continue
            rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()
                    if x.strip()]
        else:
            if not p.exists():
                continue
            data = _json(p, [])
            rows = data if isinstance(data, list) else data.get("records", [])
        for r in rows:
            if isinstance(r, dict) and r.get("sample_id"):
                out[str(r["sample_id"])] = r
    return out


def load_truth() -> dict[str, dict]:
    out = {}
    for rows, base in ((_json(TRUTH50, []), "dataset/pilot50"),
                       (_json(TRUTH30, []), "dataset/eval30_standardized")):
        for t in rows:
            s = dict(t)
            s["local_manipulation"] = t.get("local")
            s["path"] = str(Path(base) / "images" / f"{t['sample_id']}.jpg")
            s["mask_path"] = (str(Path(base) / t["mask"])
                              if t.get("mask") else None)
            s["dataset_class"] = DATASET_CLASS.get(str(t.get("dataset")), "other")
            s["content_class"] = (
                "document" if s["dataset_class"] == "document" else
                "face" if s["dataset_class"] == "face" else "natural")
            out[str(t["sample_id"])] = s
    return out


def _trace_for(rec: dict) -> dict:
    tp = rec.get("trace_path")
    if not tp:
        return {}
    p = Path(tp)
    if not p.is_absolute():
        p = ROOT / p
    return _json(p, {}) or {}


def load_arm(arm: str) -> dict[str, dict]:
    paths = []
    for ds in ("pilot50", "eval30_standardized"):
        for batch in ("batch1", "batch2"):
            base = OUT_ROOT / arm / ds / batch
            paths += [base / "records.json", base / "records.jsonl"]
    return _load_records_dir(paths)


def load_experts() -> dict[str, dict]:
    def group(base: Path, subdirs):
        out = {}
        for sub in subdirs:
            for b in ("batch1", "batch2"):
                p = base / sub / b / "records.json"
                out.update(_load_records_dir([p]))
        return out
    pilot_probe = group(PILOT, ["A_probe"])
    pilot_tru = group(PILOT, ["B_trufor"])
    pilot_pim = group(PILOT, ["C_pim"])
    eval_probe = group(EVAL30, ["A_probe"])
    eval_tru = group(EVAL30, ["B_trufor"])
    eval_pim = group(EVAL30, ["C_pim"])
    pilot_cat = group(CATNET_PILOT, ["CAT_net"])
    eval_cat = group(EVAL30, ["CAT_net"])
    return {
        "probe": {**pilot_probe, **eval_probe},
        "trufor": {**pilot_tru, **eval_tru},
        "pim": {**pilot_pim, **eval_pim},
        "catnet": {**pilot_cat, **eval_cat},
    }


def _iou_calc(regions, sample):
    mask = mask_data(sample)
    return regions_iou(regions or [], mask) if mask else {}


def _metrics_rows(records: dict, truth: dict, ids) -> list[dict]:
    rows = []
    for sid in ids:
        rec = records.get(sid)
        if not rec:
            continue
        s = truth[sid]
        proj = project_prediction(rec, _trace_for(rec))
        rows.append({
            "sample_id": sid, "sample": s,
            "truth_overall": s.get("label"),
            "truth_local": s.get("local_manipulation"),
            "final_status": proj["final_status"],
            "raw_overall": proj["raw_overall"], "raw_local": proj["raw_local"],
            "raw_regions": proj["raw_regions"],
            "valid_overall": proj["valid_overall"],
            "valid_local": proj["valid_local"],
            "valid_regions": proj["valid_regions"],
        })
    return rows


def _subset(truth, predicate):
    return [sid for sid, s in truth.items() if predicate(s)]


def _rec_region_hit(regions, sample):
    mask = mask_data(sample)
    if not mask:
        return {"iou_bbox": None, "iou_mask": None, "hit": False}
    return regions_iou(regions or [], mask)


def _expert_hit(cands, sample) -> bool:
    mask = mask_data(sample)
    if not mask:
        return False
    for c in cands or []:
        bbox = c.get("bbox_normalized_1000") if isinstance(c, dict) else None
        if not bbox:
            continue
        if regions_iou([{"bbox": bbox}], mask).get("hit"):
            return True
    return False


def _map_bbox_hit(record: dict, sample) -> bool:
    """Existing §14.112/§14.171 map criterion: high-response bbox IoU>=0.1."""
    mask = mask_data(sample)
    if not mask:
        return False
    region = record.get("region_summary") or {}
    bbox = (record.get("high_response_bbox_normalized_1000")
            or region.get("high_response_bbox_normalized_1000")
            or record.get("pim_high_response_bbox_normalized_1000")
            or region.get("pim_high_response_bbox_normalized_1000"))
    if not bbox:
        return False
    return bool(regions_iou([{"bbox": bbox}], mask).get("hit"))


def _expert_flags(sid, sample, experts) -> dict:
    tr = (experts["trufor"].get(sid) or {}).get("trufor") or {}
    pim = (experts["pim"].get(sid) or {}).get("pim") or {}
    cat = (experts["catnet"].get(sid) or {}).get("catnet") or {}
    tr_hit = _map_bbox_hit(tr, sample)
    pim_hit = _map_bbox_hit(pim, sample)
    cat_hit = _map_bbox_hit(cat, sample)
    tr_high = bool((tr.get("region_summary") or {}).get(
        "has_significant_high_response")) or bool(
        (tr.get("stats") or {}).get("high_response_fraction"))
    pim_high = bool(pim.get("has_high_response"))
    cat_high = bool(cat.get("has_high_response"))
    return {
        "trufor_hit": tr_hit, "pim_hit": pim_hit,
        "existing_hit": tr_hit or pim_hit,
        "expert_high": tr_high or pim_high,
        "trufor_high": tr_high, "pim_high": pim_high,
        "catnet_hit": cat_hit, "catnet_high": cat_high,
        "any_three_hit": tr_hit or pim_hit or cat_hit,
        "trufor_strong_hit": _expert_hit(
            [c for c in tr.get("candidates") or [] if c.get("strong_candidate")],
            sample),
        "pim_strong_hit": _expert_hit(
            [c for c in pim.get("candidates") or [] if c.get("strong_candidate")],
            sample),
    }


def attribution_rows(arm_records, truth, experts) -> list[dict]:
    rows = []
    for sid, s in truth.items():
        if not s.get("score_primary", True):
            continue
        rec = arm_records.get(sid) or {}
        if not rec:
            continue
        proj = project_prediction(rec, _trace_for(rec))
        accepted = bool(proj["final_status"].get("verdict_accepted"))
        valid_local = proj["valid_local"]
        valid_overall = proj["valid_overall"]
        flags = _expert_flags(sid, s, experts)
        mask = mask_data(s)
        loc = regions_iou(proj["valid_regions"] or [], mask) if mask else {
            "iou_bbox": None, "iou_mask": None, "hit": False}
        truth_local = s.get("local_manipulation")
        local_correct = accepted and valid_local == truth_local
        if truth_local == "Tampered":
            if flags["existing_hit"]:
                if local_correct:
                    cat = ("expert_localized_adopted_correct"
                           if loc.get("hit") else
                           "expert_localized_label_right_location_miss")
                else:
                    cat = "expert_localized_not_adopted"
            elif flags["expert_high"]:
                cat = ("expert_high_mislocalized_model_correct"
                       if local_correct else
                       "expert_high_mislocalized_model_miss")
            else:
                cat = ("expert_no_detection_model_correct"
                       if local_correct else
                       "expert_no_detection_model_miss")
        else:
            if accepted and valid_local == "Not tampered":
                cat = ("correct_rejection_expert_hotspot"
                       if (flags["expert_high"] or flags["existing_hit"])
                       else "correct_rejection_no_expert_hotspot")
            elif accepted and valid_local == "Tampered":
                cat = "false_positive_tampered"
            else:
                cat = "abstention_or_system_failure"
        rows.append({
            "sample_id": sid, "dataset": s.get("dataset"),
            "content_class": s.get("content_class"),
            "truth_overall": s.get("label"),
            "truth_local": truth_local,
            "valid_overall": valid_overall, "valid_local": valid_local,
            "accepted": accepted,
            "failure_category": proj["final_status"].get("failure_category"),
            "raw_overall": proj["raw_overall"],
            "raw_local": proj["raw_local"],
            "loc_iou_bbox": loc.get("iou_bbox"),
            "loc_iou_mask": loc.get("iou_mask"),
            "loc_hit": bool(loc.get("hit")),
            **flags,
            "attribution_category": cat,
        })
    return rows


def _quantile(xs, q):
    vals = sorted(float(x) for x in xs if isinstance(x, (int, float)))
    if not vals:
        return None
    idx = min(len(vals) - 1, max(0, int(math.ceil(q * len(vals))) - 1))
    return round(vals[idx], 4)


def _cost_stats(records: dict, ids) -> dict:
    rows = [records[sid] for sid in ids if sid in records]
    def vals(k):
        return [r.get(k) for r in rows if isinstance(r.get(k), (int, float))]
    elapsed = vals("elapsed_s")
    return {
        "n": len(rows),
        "expert_calls_total": sum(int(r.get("expert_calls") or 0) for r in rows),
        "expert_calls_mean": round(statistics.mean(vals("expert_calls")), 4)
        if vals("expert_calls") else None,
        "model_turns_total": sum(int(r.get("model_turns") or 0) for r in rows),
        "model_turns_mean": round(statistics.mean(vals("model_turns")), 4)
        if vals("model_turns") else None,
        "model_call_attempts_total": sum(
            int(r.get("model_call_attempts") or 0) for r in rows),
        "format_retries_total": sum(
            int(r.get("format_retries") or 0) for r in rows),
        "truncated_calls_total": sum(
            int(r.get("truncated_calls") or 0) for r in rows),
        "input_tokens_total": sum(int(r.get("input_tokens") or 0) for r in rows),
        "generated_tokens_total": sum(
            int(r.get("generated_tokens") or 0) for r in rows),
        "synthesis_input_tokens_total": sum(
            int(r.get("synthesis_input_tokens") or 0) for r in rows),
        "synthesis_generated_tokens_total": sum(
            int(r.get("synthesis_generated_tokens") or 0) for r in rows),
        "elapsed_s_total": round(sum(elapsed), 3) if elapsed else None,
        "elapsed_s_mean": round(statistics.mean(elapsed), 4) if elapsed else None,
        "elapsed_s_median": round(statistics.median(elapsed), 4) if elapsed else None,
        "elapsed_s_p90": _quantile(elapsed, 0.9),
        "peak_vram_gb_max": max(vals("peak_vram_gb"), default=None),
    }


def _category_breakdown(attr: list[dict], key: str) -> dict:
    out = {}
    for name in sorted({str(r.get(key)) for r in attr}):
        sub = [r for r in attr if str(r.get(key)) == name]
        cats = collections.Counter(r["attribution_category"] for r in sub)
        out[name] = {"n": len(sub), "attribution": dict(cats),
                     "expert_hit_n": sum(r["existing_hit"] for r in sub),
                     "catnet_hit_n": sum(r["catnet_hit"] for r in sub)}
    return out


def _behaviour(records: dict, ids) -> dict:
    rows = [records[sid] for sid in ids if sid in records]
    first_tools = collections.Counter(str(r.get("first_tool")) for r in rows)
    orders = collections.Counter(str(r.get("executed_order")) for r in rows)
    agg = collections.Counter()
    lc_fb_kinds = collections.Counter()
    pim_triggers = collections.Counter()
    for sid in ids:
        rec = records.get(sid)
        if not rec:
            continue
        trace = _trace_for(rec)
        meta = trace.get("metadata") or {}
        fv = trace.get("final_verdict") or {}
        events = rec.get("investigation_events") or []
        fv_event = next((e for e in events
                         if isinstance(e, dict)
                         and e.get("kind") == "first_verdict_attempt"), None)
        fv_seq = fv_event.get("seq") if fv_event else None
        fv_turn = (fv_event or {}).get("turn") or (
            rec.get("first_verdict_attempt") or {}).get("turn")

        def before_fv(e):
            seq = e.get("seq") if isinstance(e, dict) else None
            if fv_seq is not None and seq is not None:
                return seq < fv_seq
            return bool(fv_turn is not None and isinstance(e, dict)
                        and e.get("turn") is not None
                        and e.get("turn") < fv_turn)
        reqs = [e for e in events if isinstance(e, dict)
                and e.get("kind") == "expert_request"]
        executed = [e for e in reqs
                    if e.get("request_status", "executed") == "executed"
                    and e.get("executed", True) is not False]
        pre = [e for e in executed if before_fv(e)]
        pre_tools = [str(e.get("tool")) for e in pre if e.get("tool")]
        measured = [e for e in events if isinstance(e, dict)
                    and e.get("kind") == "expert_measurement"]
        local_pre = [e for e in measured
                     if str(e.get("tool")) in ("trufor", "pim")
                     and before_fv(e)]
        used_trace_fv = False
        if fv_event is None and not rec.get("first_verdict_attempt"):
            # B0 main fbe1c65b records may lack investigation_events; parse
            # visible packs/conversation up to first formal verdict.
            used_trace_fv = True
            sources_seen = set()
            saw_fv = False
            for msg in trace.get("conversations") or []:
                if not isinstance(msg, dict):
                    continue
                role = msg.get("from")
                val = str(msg.get("value") or "")
                if role == "user" and val.lstrip().startswith("{"):
                    try:
                        pack = json.loads(val)
                    except Exception:  # noqa: BLE001
                        pack = None
                    if isinstance(pack, dict) and pack.get("evidence_id"):
                        src = str(pack.get("expert") or pack.get("source")
                                  or "").lower()
                        if "trufor" in src:
                            sources_seen.add("trufor")
                        elif "pim" in src:
                            sources_seen.add("pim")
                        elif "probe" in src:
                            sources_seen.add("probe")
                elif role in ("gpt", "assistant") and not saw_fv and (
                        "<verdict" in val or '"verdict"' in val):
                    saw_fv = True
                    has_local = bool(sources_seen & {"trufor", "pim"})
                    local_pre_trace = bool(has_local)
                    if has_local:
                        agg["local_measured_before_first_verdict"] += 1
                    else:
                        agg["first_verdict_before_local"] += 1
                        if "probe" in sources_seen:
                            agg["first_verdict_only_probe"] += 1
                            try:
                                from utils.parser import Parser as _P
                                pv = _P.parse_verdict(val) or {}
                                fvl = str(pv.get("local_manipulation") or "")
                            except Exception:  # noqa: BLE001
                                fvl = ""
                            if fvl == "Uncertain":
                                agg["first_verdict_only_probe_uncertain"] += 1
                            elif fvl == "Not tampered":
                                agg["first_verdict_only_probe_not_tampered"] += 1
                    if not local_pre_trace and pre_tools == ["probe"]:
                        pass
                    break
        if not used_trace_fv:
            if local_pre:
                agg["local_measured_before_first_verdict"] += 1
            else:
                agg["first_verdict_before_local"] += 1
            if pre_tools == ["probe"] and not local_pre:
                agg["first_verdict_only_probe"] += 1
                fv_local = str((fv_event or {}).get(
                    "local_manipulation",
                    (rec.get("first_verdict_attempt") or {}).get(
                        "local_manipulation")) or "")
                if fv_local == "Uncertain":
                    agg["first_verdict_only_probe_uncertain"] += 1
                elif fv_local == "Not tampered":
                    agg["first_verdict_only_probe_not_tampered"] += 1
        proactive_pre = [e for e in executed
                         if e.get("trigger") == "proactive_investigation"
                         and before_fv(e)]
        post_auto = [e for e in executed
                     if e.get("trigger") == "post_verdict_autonomous"
                     or (e.get("trigger") == "proactive_investigation"
                         and not before_fv(e))]
        lc_req = [e for e in executed
                  if e.get("trigger") == "last_check_retest"]
        lc_checks = (rec.get("last_check_checks")
                     or fv.get("last_check_checks")
                     or meta.get("last_check_checks") or [])
        agg["pre_verdict_proactive_calls"] += len(proactive_pre)
        agg["pre_verdict_proactive_samples"] += int(bool(proactive_pre))
        agg["post_verdict_autonomous_calls"] += len(post_auto)
        agg["post_verdict_autonomous_samples"] += int(bool(post_auto))
        agg["autonomous_calls_total"] += len(proactive_pre) + len(post_auto)
        agg["last_check_retest_calls"] += len(lc_req)
        agg["last_check_retest_samples"] += int(bool(lc_req))
        agg["last_check_checks_total"] += len(lc_checks)
        fb_events = [e for e in events if isinstance(e, dict)
                     and e.get("kind") == "feedback"]
        lc_fb = [e for e in fb_events
                 if str(e.get("feedback_kind") or "").startswith("last_check")]
        agg["last_check_feedback_events"] += len(lc_fb)
        agg["last_check_feedback_samples"] += int(bool(lc_fb))
        for e in lc_fb:
            lc_fb_kinds[str(e.get("feedback_kind"))] += 1
        # conversation feedback and PIM attribution
        for msg in trace.get("conversations") or []:
            if isinstance(msg, dict) and msg.get("from") == "user":
                val = str(msg.get("value") or "")
                if val.startswith("[System:") and any(
                        m in val for m in ("LAST CHECK", "客观事实校验",
                                           "最终裁决一致性校验", "证据引用错误",
                                           "结案前检查")):
                    agg["feedback_turns_total"] += 1
        pim_req = [e for e in executed
                   if str(e.get("tool")) == "pim"]
        if pim_req:
            agg["pim_calls_samples"] += 1
        for e in pim_req:
            pim_triggers[str(e.get("trigger"))] += 1
        if any(str(e.get("tool")) == "pim" for e in executed) and any(
                str(e.get("tool")) == "trufor" for e in executed):
            agg["double_local_samples"] += 1
        if pim_req and any(str(e.get("tool")) == "trufor" for e in executed):
            tseq = min((e.get("seq", 0) for e in executed
                        if str(e.get("tool")) == "trufor"), default=0)
            pseq = min((e.get("seq", 0) for e in pim_req), default=0)
            if pseq < tseq:
                agg["pim_before_trufor"] += 1
    out = {
        "n": len(rows),
        "first_tools": dict(first_tools),
        "executed_order_counts": dict(orders),
        "pim_trigger_counts": dict(pim_triggers),
        "last_check_feedback_kind_counts": dict(lc_fb_kinds),
        **{k: int(v) for k, v in agg.items()},
    }
    return out


def _paired_effects(rec0: dict, rec1: dict, truth: dict, ids) -> dict:
    added = removed = 0
    added_detail = []
    pim_changes = []
    for sid in ids:
        r0, r1 = rec0.get(sid), rec1.get(sid)
        if not r0 or not r1:
            continue
        def tools(r):
            return set(str(x) for x in (r.get("executed_order") or []))
        t0, t1 = tools(r0), tools(r1)
        if t1 - t0:
            added += 1
        if t0 - t1:
            removed += 1
        if t1 != t0:
            p0 = project_prediction(r0, _trace_for(r0))
            p1 = project_prediction(r1, _trace_for(r1))
            s = truth.get(sid, {})
            added_detail.append({
                "sample_id": sid, "dataset": s.get("dataset"),
                "added_tools": sorted(t1 - t0),
                "removed_tools": sorted(t0 - t1),
                "overall_before": p0["valid_overall"],
                "overall_after": p1["valid_overall"],
                "local_before": p0["valid_local"],
                "local_after": p1["valid_local"],
                "local_improved": bool(p0["valid_local"] != s.get(
                    "local_manipulation") and p1["valid_local"] == s.get(
                    "local_manipulation")),
                "local_degraded": bool(p0["valid_local"] == s.get(
                    "local_manipulation") and p1["valid_local"] != s.get(
                    "local_manipulation")),
            })
        if ("pim" in tools(r0)) != ("pim" in tools(r1)):
            p0 = project_prediction(r0, _trace_for(r0))
            p1 = project_prediction(r1, _trace_for(r1))
            s = truth.get(sid, {})
            pim_changes.append({
                "sample_id": sid, "dataset": s.get("dataset"),
                "pim_before": "pim" in tools(r0), "pim_after": "pim" in tools(r1),
                "overall_before": p0["valid_overall"],
                "overall_after": p1["valid_overall"],
                "local_before": p0["valid_local"],
                "local_after": p1["valid_local"],
                "truth_overall": s.get("label"),
                "truth_local": s.get("local_manipulation"),
            })
    return {
        "samples_with_added_tools_n": added,
        "samples_with_removed_tools_n": removed,
        "tool_change_details": added_detail,
        "pim_call_changes_n": len(pim_changes),
        "pim_call_changes": pim_changes,
    }


def _catnet_complement(truth, experts, attr_by_arm) -> dict:
    edited = [sid for sid, s in truth.items()
              if s.get("score_primary", True)
              and s.get("local_manipulation") == "Tampered"]
    flags = {sid: _expert_flags(sid, truth[sid], experts) for sid in edited}
    both_miss = [sid for sid in edited if not flags[sid]["existing_hit"]]
    cat_hit = [sid for sid in edited if flags[sid]["catnet_hit"]]
    both_miss_cat = [sid for sid in edited
                     if not flags[sid]["existing_hit"] and flags[sid]["catnet_hit"]]
    local_correct_by_arm = {}
    for arm, rows in attr_by_arm.items():
        local_correct_by_arm[arm] = {
            sid: bool(next((r["attribution_category"] in (
                "expert_localized_adopted_correct",
                "expert_high_mislocalized_model_correct",
                "expert_no_detection_model_correct")
                for r in rows if r["sample_id"] == sid), False))
            for sid in edited}
    return {
        "edited_n": len(edited),
        "existing_union_hit_n": len(edited) - len(both_miss),
        "both_expert_miss_n": len(both_miss),
        "catnet_hit_n": len(cat_hit),
        "both_expert_miss_catnet_hit_n": len(both_miss_cat),
        "both_expert_miss_catnet_hit_ids": both_miss_cat,
        "existing_hit_catnet_miss_n": len([
            sid for sid in edited if flags[sid]["existing_hit"]
            and not flags[sid]["catnet_hit"]]),
        "all_three_hit_n": len([
            sid for sid in edited if flags[sid]["trufor_hit"]
            and flags[sid]["pim_hit"] and flags[sid]["catnet_hit"]]),
        "all_three_miss_n": len([
            sid for sid in edited if not flags[sid]["any_three_hit"]]),
        "by_dataset": {
            ds: {
                "edited_n": len([sid for sid in edited
                                 if truth[sid].get("dataset") == ds]),
                "existing_hit_n": len([
                    sid for sid in edited if truth[sid].get("dataset") == ds
                    and flags[sid]["existing_hit"]]),
                "catnet_hit_n": len([
                    sid for sid in edited if truth[sid].get("dataset") == ds
                    and flags[sid]["catnet_hit"]]),
                "both_miss_catnet_hit_n": len([
                    sid for sid in edited if truth[sid].get("dataset") == ds
                    and not flags[sid]["existing_hit"]
                    and flags[sid]["catnet_hit"]]),
            } for ds in sorted({truth[sid].get("dataset") for sid in edited})},
        "catnet_local_correct_if_adopted_by_arm": {
            arm: len([sid for sid in edited if flags[sid]["catnet_hit"]
                      and not flags[sid]["existing_hit"]
                      and correct.get(sid)])
            for arm, correct in local_correct_by_arm.items()},
        "dtd_advice": (
            "CAT-Net 基于真实 JPEG DCT/量化表，只提供局部热图/候选，无图级分；"
            "在80图编辑46中命中数有限且与既有TruFor/PIM高度重叠；"
            "对双专家均漏的编辑仅补充少量案例，不适合默认接入Agent，"
            "可作为文档/复制粘贴/人脸特定区域门控复核的离线补充。"),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT_ROOT / "analysis"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    truth = load_truth()
    experts = load_experts()
    ids_all = sorted(truth)
    ids_primary = [sid for sid in ids_all if truth[sid].get("score_primary", True)]
    ids_pilot = [sid for sid in ids_primary if sid in
                 {str(x["sample_id"]) for x in _json(TRUTH50, [])}]
    ids_eval = [sid for sid in ids_primary if sid in
                {str(x["sample_id"]) for x in _json(TRUTH30, [])}]
    arm_records = {arm: load_arm(arm) for arm in ("B0_main", "B1_A1Fix")}
    summary = {
        "schema": "cross_domain80_analysis_14193/1",
        "composition": _json(OUT_ROOT / "composition.json", {}),
        "n_truth": len(ids_all),
        "n_primary": len(ids_primary),
        "arm_record_counts": {k: len(v) for k, v in arm_records.items()},
        "metrics": {},
        "datasets": {},
        "content_classes": {},
        "attribution": {},
        "behaviour": {},
        "cost": {},
        "catnet_complementarity": {},
        "resized_effect": {},
    }
    for arm, recs in arm_records.items():
        rows = _metrics_rows(recs, truth, ids_all)
        primary_rows = [r for r in rows if r["sample_id"] in set(ids_primary)]
        summary["metrics"][arm] = {
            "all80": dual_metrics(rows, iou_calculator=_iou_calc),
            "primary76": dual_metrics(primary_rows, iou_calculator=_iou_calc),
            "pilot50": dual_metrics(
                [r for r in rows if r["sample_id"] in set(ids_pilot)],
                iou_calculator=_iou_calc),
            "eval30_standardized": dual_metrics(
                [r for r in rows if r["sample_id"] in set(ids_eval)],
                iou_calculator=_iou_calc),
        }
        attr = attribution_rows(recs, truth, experts)
        edge = []
        for sid in ids_all:
            s = truth[sid]
            rec = recs.get(sid)
            if rec and not s.get("score_primary", True):
                edge.append({
                    "sample_id": sid,
                    "valid_overall": project_prediction(rec, _trace_for(rec))[
                        "valid_overall"],
                    "valid_local": project_prediction(rec, _trace_for(rec))[
                        "valid_local"],
                    "recorded_overall": rec.get("verdict"),
                    "recorded_local": rec.get("local_manipulation"),
                })
        summary["attribution"][arm] = {
            "edited_category_counts": dict(collections.Counter(
                r["attribution_category"] for r in attr
                if r["truth_local"] == "Tampered")),
            "unedited_category_counts": dict(collections.Counter(
                r["attribution_category"] for r in attr
                if r["truth_local"] == "Not tampered")),
            "by_dataset": _category_breakdown(attr, "dataset"),
            "by_content_class": _category_breakdown(attr, "content_class"),
            "per_image": attr,
            "cord_observation": edge,
        }
        summary["behaviour"][arm] = _behaviour(recs, ids_primary)
        summary["cost"][arm] = {
            "primary76": _cost_stats(recs, ids_primary),
            "all80": _cost_stats(recs, ids_all),
            "pilot50": _cost_stats(recs, ids_pilot),
            "eval30": _cost_stats(recs, ids_eval),
        }
        summary["resized_effect"][arm] = {}
        for label, pred in (
                ("resized", lambda s: bool(s.get("resized"))),
                ("unchanged", lambda s: s.get("standardized_input") is not None
                 and not bool(s.get("resized")))):
            ids = [sid for sid in ids_eval if pred(truth[sid])]
            if not ids:
                continue
            rows_sub = [r for r in rows if r["sample_id"] in set(ids)]
            summary["resized_effect"][arm][label] = {
                "n": len(ids),
                "metrics": dual_metrics(rows_sub, iou_calculator=_iou_calc),
                "expert_hit_n": sum(
                    _expert_flags(sid, truth[sid], experts)["existing_hit"]
                    for sid in ids),
                "catnet_hit_n": sum(
                    _expert_flags(sid, truth[sid], experts)["catnet_hit"]
                    for sid in ids),
            }
    summary["paired_effects"] = _paired_effects(
        arm_records["B0_main"], arm_records["B1_A1Fix"], truth, ids_primary)
    # dataset/content breakdown
    for ds in sorted({truth[s].get("dataset") for s in ids_primary}):
        ids = [sid for sid in ids_primary if truth[sid].get("dataset") == ds]
        summary["datasets"][ds] = {"n": len(ids)}
        for arm, recs in arm_records.items():
            # Use precomputed rows subset
            all_rows = _metrics_rows(recs, truth, ids)
            summary["datasets"][ds][arm] = dual_metrics(
                all_rows, iou_calculator=_iou_calc)
    for cc in ("natural", "face", "document"):
        ids = [sid for sid in ids_primary
               if truth[sid].get("content_class") == cc]
        summary["content_classes"][cc] = {"n": len(ids)}
        for arm, recs in arm_records.items():
            summary["content_classes"][cc][arm] = dual_metrics(
                _metrics_rows(recs, truth, ids), iou_calculator=_iou_calc)
    attr_arms = {arm: summary["attribution"][arm]["per_image"]
                 for arm in arm_records}
    summary["catnet_complementarity"] = _catnet_complement(
        truth, experts, attr_arms)
    # face cases and special source cases (21781, 41624 etc)
    face_cases = []
    for sid, s in truth.items():
        if s.get("dataset") in ("FFHQ-FM-Diffusion", "FFHQ-FM-GAN") or \
                "21781" in str(s.get("source_id")) or \
                "41624" in str(s.get("source_id")):
            item = {"sample_id": sid, "dataset": s.get("dataset"),
                    "source_id": s.get("source_id"), "truth": [
                        s.get("label"), s.get("local_manipulation")],
                    "resized": bool(s.get("resized")),
                    "expert_flags": _expert_flags(sid, s, experts)}
            for arm, recs in arm_records.items():
                rec = recs.get(sid) or {}
                proj = project_prediction(rec, _trace_for(rec))
                item[arm] = {
                    "valid_overall": proj["valid_overall"],
                    "valid_local": proj["valid_local"],
                    "recorded_overall": proj["recorded_overall"],
                    "recorded_local": proj["recorded_local"],
                    "failure_category": proj["final_status"].get(
                        "failure_category"),
                }
            face_cases.append(item)
    summary["face_cases"] = face_cases
    doc_cases = []
    for sid, s in truth.items():
        if s.get("dataset") in ("DocTamper", "AIForge-Doc-v2"):
            item = {"sample_id": sid, "dataset": s.get("dataset"),
                    "source_id": s.get("source_id"),
                    "truth": [s.get("label"), s.get("local_manipulation")],
                    "resized": bool(s.get("resized")),
                    "expert_flags": _expert_flags(sid, s, experts)}
            for arm, recs in arm_records.items():
                rec = recs.get(sid) or {}
                proj = project_prediction(rec, _trace_for(rec))
                item[arm] = {
                    "valid_overall": proj["valid_overall"],
                    "valid_local": proj["valid_local"],
                    "failure_category": proj["final_status"].get(
                        "failure_category"),
                }
            doc_cases.append(item)
    summary["document_cases"] = doc_cases
    # Write summary without huge per_image? keep per_image separately
    per_images = {arm: summary["attribution"][arm].pop("per_image")
                  for arm in list(summary["attribution"])}
    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    for arm, rows in per_images.items():
        with (out / f"attribution_{arm}.csv").open(
                "w", encoding="utf-8", newline="") as fh:
            if rows:
                keys = []
                for r in rows:
                    for k in r:
                        if k not in keys:
                            keys.append(k)
                w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
                w.writeheader()
                for r in rows:
                    w.writerow({k: (json.dumps(v, ensure_ascii=False)
                                    if isinstance(v, (dict, list)) else v)
                                for k, v in r.items()})
    print(json.dumps({
        "arm_counts": summary["arm_record_counts"],
        "B0_primary76": {
            k: summary["metrics"]["B0_main"]["primary76"][
                "system_formally_valid"].get(k)
            for k in ("overall_correct", "local_correct", "local_tp",
                      "local_fp", "local_precision", "local_recall",
                      "local_f1", "loc_hit_n")},
        "B1_primary76": {
            k: summary["metrics"]["B1_A1Fix"]["primary76"][
                "system_formally_valid"].get(k)
            for k in ("overall_correct", "local_correct", "local_tp",
                      "local_fp", "local_precision", "local_recall",
                      "local_f1", "loc_hit_n")},
        "B0_raw76": {
            k: summary["metrics"]["B0_main"]["primary76"][
                "raw_model_verdict"].get(k)
            for k in ("overall_correct", "local_correct", "local_tp",
                      "local_fp", "local_precision", "local_recall",
                      "local_f1", "loc_hit_n")},
        "B1_raw76": {
            k: summary["metrics"]["B1_A1Fix"]["primary76"][
                "raw_model_verdict"].get(k)
            for k in ("overall_correct", "local_correct", "local_tp",
                      "local_fp", "local_precision", "local_recall",
                      "local_f1", "loc_hit_n")},
        "catnet": {k: summary["catnet_complementarity"].get(k)
                   for k in ("edited_n", "existing_union_hit_n",
                             "both_expert_miss_n", "catnet_hit_n",
                             "both_expert_miss_catnet_hit_n")},
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
