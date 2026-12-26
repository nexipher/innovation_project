#!/usr/bin/env python3
"""§14.199.3 feature extraction and per-arm metric helpers (read-only; adapted from §14.198)."""
from __future__ import annotations

import collections
import csv
import json
import math
import re
import statistics
import sys
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
sys.path.insert(0, str(FIX))
sys.path.insert(0, str(FIX / "scripts"))
sys.path.insert(0, str(ROOT / "scripts"))

from eval200_14142_common import mask_data, regions_iou  # noqa: E402
from utils.eval_metrics import SYSTEM_FAILURE, dual_metrics, project_prediction  # noqa: E402
import full_regression_14199_3_common as C  # noqa: E402

BASE14195 = ROOT / "sft_data/expert_evidence_calibration_14195_20261224"

LAYER_DEFS = {
    1: "图级分数>=0.8，区域高响应、高可靠性",
    2: "图级分数>=0.8，区域高响应、可靠性不足",
    3: "图级分数>=0.8，无明确强候选",
    4: "图级分数0.5–0.8，存在异常区域",
    5: "图级分数较低，但存在强局部候选",
    6: "图级分数和局部响应均较弱",
    7: "TruFor和PIM同区支持",
    8: "TruFor和PIM不同区或证据冲突",
    9: "未调用TruFor",
}
LAYER_SHORT = {
    1: "score>=0.8_high_resp_high_rel",
    2: "score>=0.8_high_resp_lower_rel",
    3: "score>=0.8_no_strong",
    4: "score_0.5-0.8_with_anomaly",
    5: "low_score_strong_local",
    6: "score_local_both_weak",
    7: "trufor_pim_same_region",
    8: "trufor_pim_different_or_conflict",
    9: "trufor_not_called",
}

TRUTH_SOURCE = ROOT / "sft_data/expert_evidence_calibration_14195_20261224/data_manifest.json"
PIM_METRICS = BASE14195 / "pim_image_metrics.csv"
TRU_METRICS = BASE14195 / "trufor_image_metrics.csv"

VISUAL_REJECT_RE = re.compile(
    r"画面自然|看起来自然|视觉上?.{0,8}自然|纹理自然|光照自然|光影自然|"
    r"无明显.{0,8}(?:编辑|拼接|篡改|痕迹|异常)|未见明显.{0,8}(?:痕迹|异常|编辑)|"
    r"自然的|自然结构|符合.{0,8}逻辑|正常人脸|自然场景")
TOOL_UNAVAIL_RE = re.compile(
    r"(?:预算|budget)\s*(?:不足|已?耗尽|用完|不够|受限|不允许|无法|不能|限制)|"
    r"(?:无法|不能|不允许)\s*(?:调用|请求|使用)\s*(?:工具|专家|pim|trufor|probe)|"
    r"(?:工具|专家)\s*(?:不可用|不可调用|无法调用|无法使用|受限)", re.I)
JARGON_RE = re.compile(r"E-[0-9a-f]{6,}|strong_candidate|candidate_id|bbox|"
                       r"region_response|evidence_id|mean_response|reliability|"
                       r"per_source|spatial_relation", re.I)


def jload(p, default=None):
    return C.jload(p, default)


def _f(v):
    try:
        if v is None or v == "":
            return None
        return float(v)
    except Exception:
        return None


def _b(v):
    if isinstance(v, bool):
        return v
    return str(v).strip().lower() == "true"


def _num(v):
    return v if isinstance(v, (int, float)) and not (isinstance(v, float) and math.isnan(v)) else None


def _lst(v):
    return v if isinstance(v, list) else []


def _count(v):
    if isinstance(v, list):
        return len(v)
    if isinstance(v, dict):
        return len(v)
    try:
        return int(v or 0)
    except Exception:
        return 0


def p90(vals):
    vals = [float(v) for v in vals if isinstance(v, (int, float))]
    if not vals:
        return None
    s = sorted(vals)
    k = 0.9 * (len(s) - 1)
    lo = int(math.floor(k)); hi = int(math.ceil(k))
    if lo == hi:
        return round(s[lo], 4)
    return round(s[lo] + (s[hi] - s[lo]) * (k - lo), 4)


def load_aux_maps():
    dm = {r["sample_id"]: r for r in jload(TRUTH_SOURCE, {}).get("samples", [])}
    def load_csv(path):
        out = {}
        with open(path, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                out[r["sample_id"]] = r
        return out
    pim = load_csv(PIM_METRICS)
    tru = load_csv(TRU_METRICS)
    return {"dm": dm, "pim": pim, "tru": tru}


def load_truth():
    payload = jload(C.EXP / "manifests/samples_140.json", {})
    return {s["sample_id"]: s for s in payload.get("samples", [])}


def load_provenance_rows():
    out = {}
    for arm in C.ARMS:
        for sid, ent in C.load_arm_entries(arm).items():
            out[(arm, sid)] = {
                "arm": arm, "sample_id": sid,
                "source_dir": ent.get("source_dir"),
                "source_kind": ent.get("source_kind"),
                "source_label": ent.get("source_label"),
                "historical_record_path": None,
                "historical_trace_path": str(ent.get("trace_path") or ""),
            }
    return out


def mask_cache_for_truth(truth):
    out = {}
    for sid, s in truth.items():
        out[sid] = mask_data(s) if s.get("mask_path") else None
    return out


def _defects(findings):
    out = []
    for f in findings or []:
        if not isinstance(f, dict):
            continue
        if f.get("severity", "defect") == "defect":
            kind = f.get("kind") or f.get("code") or f.get("category")
            msg = f.get("sentence") or f.get("message") or f.get("why") or f.get("feedback")
            out.append({
                "kind": kind, "severity": f.get("severity"),
                "value": f.get("value"), "source": f.get("source"),
                "field": f.get("field"), "why": f.get("why") or f.get("feedback"),
                "sentence": str(msg or "")[:400],
                "candidate_id": f.get("candidate_id"),
            })
    return out


def _collect_objective_categories(trace, rec):
    cats = []
    fv = trace.get("final_verdict") if isinstance(trace.get("final_verdict"), dict) else {}
    if not fv:
        fv = rec.get("final_verdict") if isinstance(rec.get("final_verdict"), dict) else {}
    vp = (fv.get("validation_pipeline") if isinstance(fv, dict) else None) or {}
    obj = vp.get("objective_facts") if isinstance(vp, dict) else {}
    if not isinstance(obj, dict):
        return []
    candidates = []
    if isinstance(obj.get("latest"), dict):
        candidates.append(obj.get("latest"))
    candidates += [x for x in _lst(obj.get("checks")) if isinstance(x, dict)]
    for c in candidates:
        for k in (c.get("by_category") or {}).keys():
            cats.append(str(k))
        for it in _lst(c.get("issues")):
            if isinstance(it, dict):
                for k in ("category", "kind", "code"):
                    if it.get(k):
                        cats.append(str(it[k]))
            elif isinstance(it, str):
                cats.append(it)
                for token in re.findall(r"[a-z_]{4,}", it):
                    cats.append(token)
    # de-duplicate deterministic
    return sorted(set(cats))


def classify_pim_roles(rec, trace):
    events = _lst((trace.get("metadata") or {}).get("investigation_events"))
    reqs = [e for e in events if isinstance(e, dict) and e.get("kind") == "expert_request"]
    executed = [e for e in reqs if e.get("request_status", "executed") == "executed"
                and e.get("executed", True) is not False]
    pim = [e for e in executed if str(e.get("tool")) == "pim"]
    roles = []
    for e in pim:
        trig = str(e.get("trigger") or "")
        phase = str(e.get("phase") or "")
        if trig == "last_check_retest":
            roles.append("last_check")
        elif trig == "post_verdict_autonomous":
            roles.append("post_auto")
        elif trig == "proactive_investigation":
            roles.append("proactive_first" if len(executed) == 1 or e is executed[0] else "proactive_after_tool")
        elif trig == "fast_real_review_retest":
            roles.append("fast_real_review")
        elif trig == "first_call":
            roles.append("first_call")
        elif phase:
            roles.append(phase)
        else:
            roles.append(trig or "other")
    if not roles and ("pim" in (rec.get("executed_order") or []) or rec.get("pim_called")):
        roles = ["unspecified"]
    return roles


def _token_pim_info(tokens, sample, md):
    pim_tokens = [t for t in tokens if isinstance(t, dict)
                  and (t.get("call_id") == "pim" or t.get("source") == "pim_expert")]
    own = []
    rels = []
    for tok in pim_tokens:
        for r in _lst(tok.get("candidate_spatial_relations")):
            if isinstance(r, dict):
                rels.append(r)
        for c in _lst(tok.get("candidate_regions")):
            if not isinstance(c, dict):
                continue
            per = c.get("per_source") or {}
            srcs = c.get("sources") or c.get("expert_sources") or list(per.keys())
            if "pim" not in srcs and "pim" not in per:
                continue
            pdata = per.get("pim") or {}
            mean = _num(pdata.get("mean_response", c.get("mean_response")))
            bbox = c.get("bbox_normalized_1000")
            hit = False
            if md is not None and isinstance(bbox, list) and len(bbox) == 4:
                hit = bool(regions_iou([{"bbox": bbox}], md).get("hit"))
            own.append({"bbox": bbox, "mean_response": mean, "gt_hit": hit,
                        "candidate_id": c.get("candidate_id")})
    same_region = any(str(r.get("spatial_relation") or r.get("relation_type")) not in
                      ("disjoint", "", "none", "None") for r in rels)
    disjoint_any = any(str(r.get("spatial_relation") or r.get("relation_type")) == "disjoint"
                       for r in rels)
    return {
        "pim_tokens": len(pim_tokens),
        "pim_own_candidates": own,
        "pim_own_candidate_count": len(own),
        "pim_own_has_response": any(x["mean_response"] is not None for x in own),
        "pim_own_gt_hit": any(x["gt_hit"] for x in own),
        "pim_same_region_relations": same_region,
        "pim_disjoint_relations": disjoint_any,
        "pim_relation_count": len(rels),
    }


def extract_features(arm, sid, entry, trace, sample, md, aux):
    rec = entry["record"]
    mode = C.ARM_META[arm]["mode"]
    proj = project_prediction(rec, trace)
    status = proj["final_status"]
    fv = trace.get("final_verdict") or {}
    meta = trace.get("metadata") or {}
    order = list(rec.get("executed_order") or [])
    mcs = rec.get("model_calls") or []
    report = str(rec.get("report") or fv.get("report") or "")
    reasoning = str(rec.get("reasoning") or "")
    synthesis = str(rec.get("synthesis") or "")
    vv = rec.get("verdict_validation") if isinstance(rec.get("verdict_validation"), dict) else {}
    final_output = str(vv.get("final_output") or "")
    fulltext = "\n".join([reasoning, report, synthesis, final_output])
    tokens = [t for t in _lst(trace.get("evidence_chain")) if isinstance(t, dict)]
    tru_tokens = [t for t in tokens if t.get("call_id") == "trufor" or t.get("source") == "trufor_expert"]
    pim_tokens = [t for t in tokens if t.get("call_id") == "pim" or t.get("source") == "pim_expert"]
    trufor_score = _num(rec.get("trufor_score"))
    if trufor_score is None:
        vals = [_num(t.get("raw_metric")) for t in tru_tokens]
        vals = [x for x in vals if x is not None]
        if vals:
            trufor_score = vals[-1]
    probe_score = _num(rec.get("probe_score"))
    if probe_score is None:
        vals = [_num(t.get("raw_metric")) for t in tokens
                if t.get("call_id") == "probe" or t.get("source") == "probe_dino_expert"]
        vals = [x for x in vals if x is not None]
        if vals:
            probe_score = vals[-1]

    # evidence-check / validation audit fields
    evc = fv.get("evidence_check") if isinstance(fv.get("evidence_check"), dict) else {}
    findings_raw = evc.get("findings") or []
    defects = _defects(findings_raw)
    defect_kinds = sorted({str(d.get("kind")) for d in defects})
    same_region_defects = [d for d in defects if d.get("kind") == "same_region_citation"]
    evc_status = rec.get("evidence_check_status") or evc.get("status")
    obj_cats = _collect_objective_categories(trace, rec)
    report_check = fv.get("report_check") if isinstance(fv.get("report_check"), dict) else {}
    synthesis_check = fv.get("synthesis_check") if isinstance(fv.get("synthesis_check"), dict) else {}
    coverage_check = fv.get("coverage_check") if isinstance(fv.get("coverage_check"), dict) else {}
    certainty_check = fv.get("certainty_check") if isinstance(fv.get("certainty_check"), dict) else {}
    vv_checks = vv.get("checks") if isinstance(vv.get("checks"), list) else []
    vv_fail_reasons = sorted({str(x.get("reason")) for x in vv_checks
                              if isinstance(x, dict) and x.get("reason")})
    extra_final_only = vv.get("extra_final_only") if isinstance(vv.get("extra_final_only"), dict) else {}
    turn_accounting = fv.get("turn_accounting") if isinstance(fv.get("turn_accounting"), dict) else {}

    # tokens + candidate adoption audit
    audit = fv.get("candidate_adoption_audit") or meta.get("candidate_adoption_audit")
    if not isinstance(audit, dict):
        audit = {}
    audit_cands = [c for c in _lst(audit.get("candidates")) if isinstance(c, dict)]
    candidate_rows = []
    for c in audit_cands:
        bbox = c.get("bbox_normalized_1000")
        gt_hit = False; bbox_iou = None; mask_iou = None
        if md is not None and isinstance(bbox, list) and len(bbox) == 4:
            ir = regions_iou([{"bbox": bbox}], md)
            gt_hit = bool(ir.get("hit"))
            bbox_iou = ir.get("iou_bbox"); mask_iou = ir.get("iou_mask")
        per_src = c.get("per_source_strength") or {}
        tr_s = per_src.get("trufor") or {}
        pim_s = per_src.get("pim") or {}
        sources = [str(x) for x in (c.get("expert_sources") or c.get("sources") or [])]
        mean = _num(c.get("trufor_region_response"))
        if mean is None:
            mean = _num(tr_s.get("mean_response"))
        if mean is None:
            mean = _num(c.get("overall_mean_response"))
        rel = _num(c.get("trufor_region_reliability"))
        if rel is None:
            rel = _num(tr_s.get("reliability"))
        if rel is None:
            rel = _num(c.get("overall_reliability"))
        pim_resp = _num(c.get("pim_region_response"))
        if pim_resp is None:
            pim_resp = _num(pim_s.get("mean_response"))
        strong = bool(c.get("is_strong_candidate"))
        if not strong and "trufor" in sources and mean is not None and rel is not None:
            strong = bool(mean >= 0.75 and rel >= 0.60)
        adopted = bool(c.get("adopted_as_tampered"))
        cited = bool(c.get("cited_in_final_suspicious_regions"))
        referenced = bool(c.get("referenced_in_final_text"))
        if adopted and gt_hit:
            outcome = "correct_adoption"
        elif adopted and not gt_hit:
            outcome = "wrong_adoption"
        elif (not adopted) and gt_hit and strong:
            outcome = "strong_hit_rejected"
        elif (not adopted) and gt_hit:
            outcome = "nonstrong_hit_rejected"
        else:
            outcome = "not_adopted"
        high_low = bool(mean is not None and mean >= 0.75
                        and (rel is None or rel < 0.60))
        lower_rel = bool(rel is not None and rel < 0.60)
        candidate_rows.append({
            "arm": arm, "sample_id": sid, "set_group": sample.get("set_group"),
            "task_set": sample.get("task_set"), "dataset": sample.get("dataset"),
            "truth_overall": sample.get("truth_overall"),
            "truth_local": sample.get("truth_local"),
            "score_primary": bool(sample.get("score_primary")),
            "trufor_image_score": trufor_score,
            "candidate_id": c.get("candidate_id"),
            "sources": "+".join(sources), "source_list": sources,
            "bbox": bbox, "mean_response": mean, "reliability": rel,
            "pim_region_response": pim_resp,
            "response_band": c.get("response_band"),
            "reliability_band": c.get("reliability_band"),
            "is_strong_candidate": strong,
            "strength_basis": c.get("strength_basis"),
            "gt_hit_bbox_ge_0.1": gt_hit,
            "gt_bbox_iou": bbox_iou, "gt_mask_iou": mask_iou,
            "high_response_lower_reliability": high_low,
            "lower_reliability": lower_rel,
            "adopted_as_tampered": adopted,
            "cited_in_regions": cited, "referenced_in_text": referenced,
            "outcome_class": outcome,
            "audit_outcome_class": c.get("outcome_class"),
            "two_local_experts_same_region_support": bool(
                c.get("two_local_experts_same_region_support")),
            "generic_visual_terms_found_heuristic": c.get("generic_visual_terms_found_heuristic") or [],
        })
    tru_stats = []
    for cr in candidate_rows:
        if "trufor" in cr["source_list"] and cr["mean_response"] is not None and cr["reliability"] is not None:
            tru_stats.append({"mean": cr["mean_response"], "rel": cr["reliability"],
                              "strong": cr["is_strong_candidate"],
                              "gt_hit": cr["gt_hit_bbox_ge_0.1"]})
    # fallback token candidates for fast (no candidate audit)
    if not tru_stats:
        for tok in tru_tokens:
            for c in _lst(tok.get("candidate_regions")):
                if not isinstance(c, dict):
                    continue
                per = (c.get("per_source") or {}).get("trufor") or {}
                if not per and "trufor" not in (c.get("sources") or []):
                    continue
                mean = _num(per.get("mean_response", c.get("mean_response")))
                rel = _num(per.get("reliability", c.get("reliability")))
                if mean is None or rel is None:
                    continue
                bbox = c.get("bbox_normalized_1000")
                hit = bool(md is not None and isinstance(bbox, list)
                           and regions_iou([{"bbox": bbox}], md).get("hit"))
                tru_stats.append({"mean": mean, "rel": rel,
                                  "strong": bool(mean >= 0.75 and rel >= 0.60),
                                  "gt_hit": hit})

    trufor_called = bool("trufor" in order or tru_tokens)
    pim_called = bool("pim" in order or rec.get("pim_called"))
    pim_tok = _token_pim_info(tokens, sample, md)
    same_region = bool(any(cr["two_local_experts_same_region_support"] for cr in candidate_rows)
                       or pim_tok["pim_same_region_relations"])
    pim_diff_region = bool(pim_called and not same_region)
    pim_own_cands = [cr for cr in candidate_rows
                     if "pim" in cr["source_list"] or cr["pim_region_response"] is not None]
    pim_own_hit = bool(pim_tok["pim_own_gt_hit"]
                       or any(cr["gt_hit_bbox_ge_0.1"] for cr in pim_own_cands))
    pim_own_best_resp = max([cr["pim_region_response"] for cr in pim_own_cands
                             if cr["pim_region_response"] is not None] or
                            [x["mean_response"] for x in pim_tok["pim_own_candidates"]
                             if x["mean_response"] is not None] or [None],
                            key=lambda v: -1 if v is None else v)
    if pim_own_best_resp == -1:
        pim_own_best_resp = None
    pim_has_own_response = bool(pim_tok["pim_own_has_response"]
                               or any(cr["pim_region_response"] is not None for cr in pim_own_cands))
    # layer classification
    high_resp = [x for x in tru_stats if x["mean"] >= 0.75]
    strong_tru = [x for x in tru_stats if x["strong"]]
    flags = []
    if not trufor_called:
        flags = [9]
    else:
        sc = trufor_score
        if sc is not None:
            if sc >= 0.8:
                if any(x["mean"] >= 0.75 and x["rel"] >= 0.60 for x in tru_stats):
                    flags.append(1)
                elif high_resp:
                    flags.append(2)
                else:
                    flags.append(3)
            elif sc >= 0.5:
                if any(x["mean"] >= 0.5 for x in tru_stats):
                    flags.append(4)
                else:
                    flags.append(6)
            else:
                if strong_tru:
                    flags.append(5)
                else:
                    flags.append(6)
        else:
            flags.append(6)
        if pim_called:
            flags.append(7 if same_region else 8)
        if not flags:
            flags = [6]
    primary_layer = flags[0] if len(flags) == 1 else (7 if pim_called and same_region else
                                                     8 if pim_called else flags[0])
    # if PIM called and same/diff, the dual layer becomes primary partition
    if trufor_called and pim_called:
        primary_layer = 7 if same_region else 8
    elif not trufor_called:
        primary_layer = 9
    elif flags:
        primary_layer = next((x for x in flags if x in range(1, 7)), flags[0])

    # assign layers to candidate rows
    for cr in candidate_rows:
        cr["layer_primary_id"] = primary_layer
        cr["layer_primary_label"] = LAYER_SHORT[primary_layer]
        cr["layer_membership_ids"] = "|".join(str(x) for x in flags)

    # natural visual rejection
    natural_reject = bool(VISUAL_REJECT_RE.search(fulltext)
                          or any(cr["generic_visual_terms_found_heuristic"] for cr in candidate_rows))

    # PIM roles/events
    events = [e for e in _lst(meta.get("investigation_events")) if isinstance(e, dict)]
    reqs = [e for e in events if e.get("kind") == "expert_request"]
    executed_reqs = [e for e in reqs if e.get("request_status", "executed") == "executed"
                     and e.get("executed", True) is not False]
    pim_events = [e for e in executed_reqs if str(e.get("tool")) == "pim"]
    pim_roles = classify_pim_roles(rec, trace)
    pim_event_details = [{"trigger": e.get("trigger"), "turn": e.get("turn"),
                          "bbox": e.get("requested_bbox"), "phase": e.get("phase"),
                          "reason": e.get("trigger_reason") or e.get("reason")}
                         for e in pim_events]
    first_attempt = rec.get("first_verdict_attempt")
    if not isinstance(first_attempt, dict):
        first_attempt = meta.get("first_verdict_attempt")
    if not isinstance(first_attempt, dict):
        first_attempt = {}
    fva_turn = first_attempt.get("turn")
    pim_after_first = None
    if pim_events and isinstance(fva_turn, (int, float)):
        pim_after_first = any(isinstance(e.get("turn"), (int, float)) and e["turn"] > fva_turn
                              for e in pim_events)
    no_change_after_pim = None
    if pim_after_first is True and first_attempt:
        no_change_after_pim = (first_attempt.get("verdict") == rec.get("verdict")
                               and first_attempt.get("local_manipulation") == rec.get("local_manipulation"))
    prior_tools_before_pim = []
    for e in executed_reqs:
        if str(e.get("tool")) == "pim":
            break
        prior_tools_before_pim.append(str(e.get("tool")))
    trufor_sufficient_before_pim = bool(
        ("trufor" in prior_tools_before_pim)
        and any(x["strong"] and x["gt_hit"] for x in tru_stats))
    no_clear_suspicion = bool(
        not trufor_called
        or (not any(x["mean"] >= 0.6 for x in tru_stats)
            and (trufor_score is None or trufor_score < 0.5)))
    pim_no_clear_suspicion = bool(pim_called and no_clear_suspicion)
    pim_after_sufficient_trufor = bool(pim_called and trufor_sufficient_before_pim)
    pim_new_correct_candidate = bool(
        pim_called and pim_own_hit and not any(x["gt_hit"] for x in tru_stats))
    pim_valid_negative = bool(
        pim_called and sample.get("truth_local") == "Not tampered"
        and proj["valid_local"] == "Not tampered")
    # first verdict local measurement
    local_before_first_verdict = None
    if first_attempt:
        li = first_attempt.get("local_investigation") or {}
        measured = li.get("measured_tools") or []
        local_before_first_verdict = bool(
            "trufor" in measured or "pim" in measured
            or str(li.get("status")) == "Measured")
    # last check
    last_checks = rec.get("last_check_checks")
    if not isinstance(last_checks, list):
        last_checks = meta.get("last_check_checks") or []
    # metadata issue counters
    repeated_turns = _count(meta.get("repeated_action_turns") or rec.get("repeated_action_turns"))
    invalid_turns = _count(meta.get("invalid_action_turns") or rec.get("invalid_action_turns"))
    unavailable_calls = _count(meta.get("unavailable_tool_calls") or rec.get("unavailable_tool_calls"))
    failed_calls = _count(meta.get("failed_tool_calls") or rec.get("failed_tool_calls"))
    skipped_dupes = _count(meta.get("skipped_duplicate_calls") or rec.get("skipped_duplicate_calls"))
    suppressed_dupes = _count(meta.get("suppressed_duplicate_count") or rec.get("suppressed_duplicate_count"))
    protocol_violations = _count(rec.get("protocol_violations") or meta.get("protocol_violations"))
    # token usage
    input_tokens = rec.get("input_tokens")
    if not isinstance(input_tokens, (int, float)):
        input_tokens = sum(int((mc.get("input_stats") or {}).get("input_tokens") or 0) for mc in mcs)
    generated_tokens = rec.get("generated_tokens")
    if not isinstance(generated_tokens, (int, float)):
        generated_tokens = sum(int((mc.get("generation_stats") or {}).get("generated_tokens") or 0) for mc in mcs)
    visual_tokens = sum(int((mc.get("input_stats") or {}).get("image_tokens") or 0) for mc in mcs)
    elapsed_s = rec.get("elapsed_s")
    if not isinstance(elapsed_s, (int, float)):
        elapsed_s = rec.get("total_elapsed_s") or 0.0
    # localization on valid/raw regions (edited only meaningful)
    def iou_for_regions(regions):
        if md is None:
            return None, None, False
        ir = regions_iou(_lst(regions), md)
        return ir.get("iou_bbox"), ir.get("iou_mask"), bool(ir.get("hit"))
    val_bbox, val_mask, val_hit = iou_for_regions(proj["valid_regions"])
    raw_bbox, raw_mask, raw_hit = iou_for_regions(proj["raw_regions"])
    # delivery candidate hit flags
    delivered_any_hit = any(cr["gt_hit_bbox_ge_0.1"] for cr in candidate_rows)
    delivered_first_hit = bool(candidate_rows[0]["gt_hit_bbox_ge_0.1"]) if candidate_rows else False
    # report quality heuristics
    ev_defect_n = len(defects)
    fact_reference_error = bool(evc_status not in (None, "pass", "pass_after_correction")
                                or ev_defect_n > 0 or defects)
    measured_claimed_unmeasured = any(
        any(k in cat for k in ("claimed_unmeasured", "measurement_state", "unmeasured"))
        for cat in obj_cats)
    uncalled_cited = any(
        any(k in cat for k in ("uncalled", "unavailable", "fabricated_expert", "negative_claim",
                               "measurement_state"))
        for cat in obj_cats)
    available_claimed_unavailable = bool(TOOL_UNAVAIL_RE.search(fulltext))
    report_issue = bool(report_check and (report_check.get("status") not in (None, "present")
                                          or report_check.get("fallback_generated")
                                          or report_check.get("verbatim_preserved") is False))
    jargon_leak = bool(JARGON_RE.search(report) or JARGON_RE.search(synthesis))
    # offline expert metrics
    pim_aux = aux["pim"].get(sid, {})
    tru_aux = aux["tru"].get(sid, {})
    offline_pim_hit = _b(pim_aux.get("any_component_hit_gt"))
    offline_pim_top1_hit = _b(pim_aux.get("top1_rank_hit_gt"))
    offline_pim_strong = _b(pim_aux.get("has_strong_candidate"))
    offline_tru_hit = _b(tru_aux.get("any_component_hit_gt"))
    offline_tru_top1_hit = _b(tru_aux.get("top1_rank_hit_gt"))
    offline_tru_strong = _b(tru_aux.get("has_strong_candidate"))
    # label correctness
    truth_o = sample.get("truth_overall"); truth_l = sample.get("truth_local")
    valid_o = proj["valid_overall"]; valid_l = proj["valid_local"]
    raw_o = proj["raw_overall"]; raw_l = proj["raw_local"]
    labeled = bool(truth_o and truth_l)
    overall_correct = bool(labeled and valid_o == truth_o and valid_o != SYSTEM_FAILURE)
    local_correct = bool(labeled and valid_l == truth_l and valid_l != SYSTEM_FAILURE)
    overall_system_failure = bool(valid_o == SYSTEM_FAILURE)
    local_system_failure = bool(mode == "deep" and valid_l == SYSTEM_FAILURE)
    # strong-on-GT adoption image-level flags
    strong_on_gt = [cr for cr in candidate_rows if cr["is_strong_candidate"] and cr["gt_hit_bbox_ge_0.1"]]
    any_strong_on_gt_adopted = any(cr["adopted_as_tampered"] for cr in strong_on_gt)
    any_wrong_strong_adopted = any(cr["is_strong_candidate"] and not cr["gt_hit_bbox_ge_0.1"]
                                   and cr["adopted_as_tampered"] for cr in candidate_rows)
    any_correct_adoption = any(cr["outcome_class"] == "correct_adoption" for cr in candidate_rows)
    any_wrong_adoption = any(cr["outcome_class"] == "wrong_adoption" for cr in candidate_rows)
    strong_hit_rejected = any(cr["outcome_class"] == "strong_hit_rejected" for cr in candidate_rows)
    high_low_adopted = any(cr["high_response_lower_reliability"] and cr["adopted_as_tampered"]
                           for cr in candidate_rows)
    high_low_correct_adopted = any(cr["high_response_lower_reliability"] and
                                   cr["outcome_class"] == "correct_adoption" for cr in candidate_rows)
    nonstrong_on_gt_adopted = any((not cr["is_strong_candidate"]) and cr["gt_hit_bbox_ge_0.1"]
                                  and cr["adopted_as_tampered"] for cr in candidate_rows)
    # attribution categories heuristic (multi-label)
    attribution = []
    if local_system_failure or overall_system_failure:
        cat = status.get("failure_category")
        if cat in ("format_or_unparseable", "runtime_error", "timeout") or rec.get("truncated_calls"):
            attribution.append("I")
        else:
            attribution.append("H")
    if same_region_defects:
        attribution.append("H")
    if labeled and truth_l == "Tampered" and valid_l != "Tampered":
        if any_correct_adoption or delivered_any_hit:
            attribution.append("C")
        if _b(tru_aux.get("any_component_hit_gt")) and not delivered_any_hit:
            attribution.append("B")
        if not offline_tru_hit and not offline_pim_hit:
            attribution.append("A")
        if (not trufor_called or not any(t == "trufor" or t == "pim" for t in order)) and not delivered_any_hit:
            attribution.append("E")
        if strong_hit_rejected and natural_reject:
            attribution.append("F")
        if valid_l == "Uncertain" and not strong_on_gt:
            attribution.append("J")
    if labeled and truth_l == "Not tampered" and valid_l == "Tampered":
        attribution.append("D")
        if truth_o == "Fake" and valid_o == "Fake":
            attribution.append("G")
    if labeled and truth_o == "Fake" and truth_l == "Not tampered" and valid_l == "Tampered":
        attribution.append("G")
    if strong_hit_rejected and natural_reject:
        attribution.append("F")
    primary_attr = attribution[0] if attribution else None
    # prioritized primary attribution for error rows later; store raw categories
    f = {
        "sample_id": sid, "arm": arm, "mode": mode,
        "task_set": sample.get("task_set"), "set_group": sample.get("set_group"),
        "dataset": sample.get("dataset"), "score_primary": bool(sample.get("score_primary")),
        "truth_overall": truth_o, "truth_local": truth_l,
        "base_type": aux["dm"].get(sid, {}).get("base_type"),
        "content_class": aux["dm"].get(sid, {}).get("content_class"),
        "mask_ratio": sample.get("mask_ratio"), "resized": sample.get("resized"),
        "path": sample.get("path"), "sha256": sample.get("sha256"),
        "source_kind": entry.get("source_kind"), "source_label": entry.get("source_label"),
        "source_dir": entry.get("source_dir"),
        "raw_overall": raw_o, "raw_local": raw_l,
        "formal_overall": valid_o, "formal_local": valid_l,
        "recorded_overall": proj["recorded_overall"], "recorded_local": proj["recorded_local"],
        "final_status": status,
        "overall_correct": overall_correct, "local_correct": local_correct,
        "overall_system_failure": overall_system_failure,
        "local_system_failure": local_system_failure,
        "valid_regions": proj["valid_regions"], "raw_regions": proj["raw_regions"],
        "val_iou_bbox": val_bbox, "val_iou_mask": val_mask, "val_loc_hit": bool(val_hit),
        "raw_iou_bbox": raw_bbox, "raw_iou_mask": raw_mask, "raw_loc_hit": bool(raw_hit),
        "executed_order": order, "first_tool": rec.get("first_tool"),
        "expert_calls": int(rec.get("expert_calls") or len(order)),
        "model_turns": int(rec.get("model_turns") or 0),
        "model_call_attempts": int(rec.get("model_call_attempts") or len(mcs)),
        "format_retries": int(rec.get("format_retries") or 0),
        "truncated_calls": int(rec.get("truncated_calls") or 0),
        "protocol_violations": int(protocol_violations),
        "input_tokens": int(input_tokens or 0),
        "generated_tokens": int(generated_tokens or 0),
        "visual_tokens": int(visual_tokens or 0),
        "synthesis_status": rec.get("synthesis_status") or status.get("synthesis_status"),
        "synthesis_input_tokens": int(rec.get("synthesis_input_tokens") or 0),
        "synthesis_generated_tokens": int(rec.get("synthesis_generated_tokens") or 0),
        "synthesis_truncated": bool(rec.get("synthesis_truncated")),
        "elapsed_s": float(elapsed_s or 0.0),
        "probe_score": probe_score, "trufor_score": trufor_score,
        "trufor_called": trufor_called, "pim_called": pim_called,
        "pim_call_count": len(pim_events) or (1 if pim_called else 0),
        "pim_roles": pim_roles,
        "pim_triggers": [str(e.get("trigger")) for e in pim_events],
        "pim_event_details": pim_event_details,
        "pim_after_first_verdict": pim_after_first,
        "no_change_after_pim": no_change_after_pim,
        "pim_no_clear_suspicion": pim_no_clear_suspicion,
        "pim_after_sufficient_trufor": pim_after_sufficient_trufor,
        "pim_own_candidates": pim_own_cands,
        "pim_own_candidate_count": pim_tok["pim_own_candidate_count"],
        "pim_has_own_response": pim_has_own_response,
        "pim_own_best_response": pim_own_best_resp,
        "pim_own_gt_hit": pim_own_hit,
        "pim_new_correct_candidate": pim_new_correct_candidate,
        "pim_same_region": same_region,
        "pim_diff_region": pim_diff_region,
        "pim_valid_negative": pim_valid_negative,
        "pim_relation_count": pim_tok["pim_relation_count"],
        "trufor_stats": tru_stats,
        "trufor_strong_on_gt_present": bool(any(x["strong"] and x["gt_hit"] for x in tru_stats)),
        "trufor_any_gt_hit": bool(any(x["gt_hit"] for x in tru_stats)),
        "candidates": candidate_rows,
        "candidate_count": len(candidate_rows),
        "delivered_any_hit": delivered_any_hit,
        "delivered_first_hit": delivered_first_hit,
        "strong_on_gt_adopted_image": any_strong_on_gt_adopted,
        "strong_on_gt_image": bool(strong_on_gt),
        "wrong_strong_adopted_image": any_wrong_strong_adopted,
        "any_correct_adoption": any_correct_adoption,
        "any_wrong_adoption": any_wrong_adoption,
        "strong_hit_rejected_image": strong_hit_rejected,
        "high_low_adopted_image": high_low_adopted,
        "high_low_correct_adopted_image": high_low_correct_adopted,
        "nonstrong_on_gt_adopted_image": nonstrong_on_gt_adopted,
        "layer_primary_id": primary_layer,
        "layer_primary_label": LAYER_SHORT[primary_layer],
        "layer_definition": LAYER_DEFS[primary_layer],
        "layer_membership_ids": flags,
        "natural_visual_rejection": natural_reject,
        "first_verdict_attempt": first_attempt,
        "first_verdict_turn": fva_turn,
        "local_before_first_verdict": local_before_first_verdict,
        "last_check_checks": last_checks,
        "last_check_check_n": len(last_checks),
        "last_check_retest_calls": sum(1 for e in executed_reqs
                                       if e.get("trigger") == "last_check_retest"),
        "pre_verdict_proactive_calls": sum(
            1 for e in executed_reqs
            if e.get("trigger") == "proactive_investigation"
            and (not isinstance(fva_turn, (int, float)) or
                 (isinstance(e.get("turn"), (int, float)) and e["turn"] <= fva_turn))),
        "post_verdict_autonomous_calls": sum(
            1 for e in executed_reqs if e.get("trigger") == "post_verdict_autonomous"),
        "repeated_action_turns": repeated_turns,
        "invalid_action_turns": invalid_turns,
        "unavailable_tool_calls": unavailable_calls,
        "failed_tool_calls": failed_calls,
        "skipped_duplicate_calls": skipped_dupes,
        "suppressed_duplicate_count": suppressed_dupes,
        "budget_exhausted": bool(status.get("budget_exhausted")),
        "extra_final_only_used": bool(extra_final_only.get("used")
                                      or turn_accounting.get("extra_final_validation_turns")),
        "evidence_check_status": evc_status,
        "evidence_defects": defects,
        "evidence_defect_kinds": defect_kinds,
        "same_region_defects": same_region_defects,
        "objective_categories": obj_cats,
        "fact_reference_error": fact_reference_error,
        "measured_claimed_unmeasured": measured_claimed_unmeasured,
        "uncalled_cited": uncalled_cited,
        "available_claimed_unavailable_heuristic": available_claimed_unavailable,
        "report_issue": report_issue,
        "report_check": report_check,
        "synthesis_check": synthesis_check,
        "coverage_check": coverage_check,
        "certainty_check": certainty_check,
        "vv_status": vv.get("status"),
        "vv_fail_reasons": vv_fail_reasons,
        "jargon_leak_heuristic": jargon_leak,
        "offline_pim_hit": offline_pim_hit,
        "offline_pim_top1_hit": offline_pim_top1_hit,
        "offline_pim_strong": offline_pim_strong,
        "offline_pim_max_response": _f(pim_aux.get("max_component_mean_response")),
        "offline_tru_hit": offline_tru_hit,
        "offline_tru_top1_hit": offline_tru_top1_hit,
        "offline_tru_strong": offline_tru_strong,
        "attribution_categories": sorted(set(attribution)),
        "report": report, "reasoning": reasoning, "synthesis": synthesis,
        "trace_path": str(C.resolve_trace_path(rec) or ""),
    }
    f["reused"] = entry.get("source_kind") == "reused"
    return f


def extract_all(truth, entries):
    aux = load_aux_maps()
    mds = mask_cache_for_truth(truth)
    out = {}
    missing = {}
    for arm in C.ARMS:
        out[arm] = {}
        for sid, sample in truth.items():
            ent = entries.get(arm, {}).get(sid)
            if not ent:
                missing.setdefault(arm, []).append(sid)
                continue
            tr = C.trace_of(ent["record"])
            out[arm][sid] = extract_features(arm, sid, ent, tr, sample,
                                             mds.get(sid), aux)
    return out, missing, aux


def iou_row_calc_factory(truth):
    md_cache = mask_cache_for_truth(truth)
    def calc(regions, sample):
        sid = sample.get("sample_id")
        md = md_cache.get(sid)
        if md is None:
            return {"iou_bbox": None, "iou_mask": None, "hit": False}
        return regions_iou(regions or [], md)
    return calc


def build_dual_rows(feats_subset, truth):
    rows = []
    for sid, f in feats_subset.items():
        s = truth[sid]
        rows.append({
            "sample_id": sid, "truth_overall": f["truth_overall"],
            "truth_local": f["truth_local"], "sample": s,
            "final_status": f["final_status"],
            "raw_overall": f["raw_overall"], "raw_local": f["raw_local"],
            "raw_regions": f["raw_regions"],
            "valid_overall": f["formal_overall"], "valid_local": f["formal_local"],
            "valid_regions": f["valid_regions"],
            "recorded_overall": f["recorded_overall"],
            "recorded_local": f["recorded_local"],
            "report_generation_failed": f["final_status"].get("report_generation_failed"),
            "failure_category": f["final_status"].get("failure_category"),
        })
    return rows


def fast_arm_metrics(feats_subset):
    """Formal fast metrics on labeled rows (unknown/CORD excluded by caller or flagged)."""
    rows = list(feats_subset.values())
    rows = [f for f in rows if f["truth_overall"] and f["truth_local"]]
    n = len(rows)
    c = collections.Counter()
    first = collections.Counter()
    details = []
    for f in rows:
        truth = f["truth_overall"]
        pred = f["formal_overall"]
        raw = f["raw_overall"]
        order = f["executed_order"]
        correct = (pred == truth and pred != SYSTEM_FAILURE)
        c["n"] += 1
        if pred == SYSTEM_FAILURE:
            pass
        elif pred == "Uncertain":
            c["abstain"] += 1
        elif correct:
            c["correct"] += 1
        else:
            c["wrong"] += 1
        c["raw_correct"] += int(raw == truth and raw != SYSTEM_FAILURE)
        if truth == "Real":
            c["real_n"] += 1
            if pred == SYSTEM_FAILURE: c["real_system_failure"] += 1
            elif pred == "Fake": c["real_fp"] += 1
            elif pred == "Uncertain": c["real_abstain"] += 1
            elif pred == "Real": c["real_correct"] += 1
        else:
            c["fake_n"] += 1
            if pred == SYSTEM_FAILURE: c["fake_system_failure"] += 1
            elif pred == "Real": c["fake_miss_real"] += 1
            elif pred == "Uncertain": c["fake_abstain"] += 1
            elif pred == "Fake": c["fake_detect"] += 1
            if pred != "Fake": c["fake_not_detected"] += 1
        c["pred_tp"] += int(truth == "Fake" and pred == "Fake")
        c["pred_fp"] += int(truth == "Real" and pred == "Fake")
        c["pred_fn"] += int(truth == "Fake" and pred != "Fake")
        first[f["first_tool"] or "none"] += 1
        c["calls_total"] += len(order)
        for t in ("probe", "trufor", "pim"):
            c[f"calls_{t}"] += int(t in order)
        c["first_probe"] += int((f["first_tool"] or "") == "probe")
        c["first_trufor"] += int((f["first_tool"] or "") == "trufor")
        c["first_pim"] += int((f["first_tool"] or "") == "pim")
        c["first_probe_high"] += int((f["first_tool"] or "") == "probe"
                                     and isinstance(f["probe_score"], (int, float))
                                     and f["probe_score"] >= 0.5)
        hpd = ((f["first_tool"] or "") == "probe"
               and isinstance(f["probe_score"], (int, float)) and f["probe_score"] >= 0.5)
        hpc = hpd and len(order) > 1
        c["high_probe_direct"] += int(hpd and len(order) == 1)
        c["high_probe_continue"] += int(hpc)
        if hpd and len(order) == 1:
            c["high_probe_direct_correct"] += int(correct)
        low_pd = ((f["first_tool"] or "") == "probe"
                  and isinstance(f["probe_score"], (int, float))
                  and f["probe_score"] < 0.5)
        if low_pd:
            c["low_probe_n"] += 1
            if any(t in order for t in ("trufor", "pim")):
                c["low_probe_continue_local"] += 1
            else:
                c["low_probe_direct"] += 1
                if correct: c["low_probe_direct_correct"] += 1
                elif pred == "Uncertain": c["low_probe_direct_abstain"] += 1
                elif pred == SYSTEM_FAILURE: c["low_probe_direct_system_failure"] += 1
                else: c["low_probe_direct_wrong"] += 1
                if truth == "Real" and pred == "Real": c["low_probe_direct_real_correct"] += 1
                if truth == "Real" and pred == "Fake": c["low_probe_direct_real_fp"] += 1
                if truth == "Fake" and pred == "Real": c["low_probe_direct_fake_miss"] += 1
        c["single_expert"] += int(len(order) == 1)
        c["dual_expert"] += int(len(order) == 2)
        c["triple_expert"] += int(len(order) >= 3)
        c["single_expert_correct"] += int(len(order) == 1 and correct)
        c["single_trufor"] += int(order == ["trufor"])
        c["single_trufor_correct"] += int(order == ["trufor"] and correct)
        c["trufor_called"] += int(f["trufor_called"])
        c["trufor_score_high"] += int(f["trufor_called"]
                                      and isinstance(f["trufor_score"], (int, float))
                                      and f["trufor_score"] >= 0.8)
        c["trufor_high_direct_correct"] += int(
            f["trufor_called"] and isinstance(f["trufor_score"], (int, float))
            and f["trufor_score"] >= 0.8 and order and order[-1] == "trufor"
            and correct and pred != "Uncertain")
        c["pim_called"] += int(f["pim_called"])
        c["pim_called_correct"] += int(f["pim_called"] and correct)
        c["format_retries"] += f["format_retries"]
        c["truncated"] += f["truncated_calls"]
        c["protocol_violations"] += f["protocol_violations"]
        c["system_failure"] += int(pred == SYSTEM_FAILURE)
        c["budget_exhausted"] += int(f["budget_exhausted"])
        c["last_check_feedback_samples"] += int(f["last_check_check_n"] > 0)
        c["last_check_checks_total"] += f["last_check_check_n"]
        c["last_check_retest_calls"] += f["last_check_retest_calls"]
        c["repeated_action_turns"] += f["repeated_action_turns"]
        c["invalid_action_turns"] += f["invalid_action_turns"]
        c["unavailable_tool_calls"] += f["unavailable_tool_calls"]
        c["failed_tool_calls"] += f["failed_tool_calls"]
        c["input_tokens"] += f["input_tokens"]
        c["generated_tokens"] += f["generated_tokens"]
        c["visual_tokens"] += f["visual_tokens"]
        c["elapsed_s_total"] += f["elapsed_s"]
        details.append({
            "sample_id": f["sample_id"], "truth": truth, "formal": pred, "raw": raw,
            "correct": correct, "abstain": pred == "Uncertain",
            "system_failure": pred == SYSTEM_FAILURE,
            "first_tool": f["first_tool"], "order": order,
            "high_probe": hpd, "high_probe_continue": hpc,
            "low_probe": low_pd,
        })
    def rate(a, b): return round(a / b, 4) if b else None
    precision = rate(c["pred_tp"], c["pred_tp"] + c["pred_fp"])
    recall = rate(c["pred_tp"], c["pred_tp"] + c["pred_fn"])
    f1 = None
    if precision is not None and recall is not None:
        den = precision + recall
        f1 = round(2 * precision * recall / den, 4) if den else 0.0
    decided = c["correct"] + c["wrong"]
    out = {
        "n": n,
        "overall_correct": c["correct"], "overall_accuracy": rate(c["correct"], n),
        "overall_wrong": c["wrong"],
        "overall_abstain": c["abstain"], "overall_abstain_rate": rate(c["abstain"], n),
        "overall_system_failure": c["system_failure"],
        "overall_system_failure_rate": rate(c["system_failure"], n),
        "raw_overall_correct": c["raw_correct"],
        "raw_overall_accuracy": rate(c["raw_correct"], n),
        "real_n": c["real_n"], "real_correct": c["real_correct"],
        "real_fp": c["real_fp"], "real_fp_rate": rate(c["real_fp"], c["real_n"]),
        "real_abstain": c["real_abstain"], "real_abstain_rate": rate(c["real_abstain"], c["real_n"]),
        "real_system_failure": c["real_system_failure"],
        "fake_n": c["fake_n"], "fake_detect": c["fake_detect"],
        "fake_detection_rate": rate(c["fake_detect"], c["fake_n"]),
        "fake_miss_real": c["fake_miss_real"],
        "fake_miss_real_rate": rate(c["fake_miss_real"], c["fake_n"]),
        "fake_abstain": c["fake_abstain"],
        "fake_abstain_rate": rate(c["fake_abstain"], c["fake_n"]),
        "fake_system_failure": c["fake_system_failure"],
        "fake_not_detected": c["fake_not_detected"],
        "precision_fake": precision, "recall_fake": recall, "f1_fake": f1,
        "deterministic_coverage": rate(decided, n),
        "decided_accuracy": rate(c["correct"], decided),
        "confusion": {
            "Real": {"Real": c["real_correct"], "Fake": c["real_fp"],
                     "Uncertain": c["real_abstain"], "SYSTEM_FAILURE": c["real_system_failure"]},
            "Fake": {"Real": c["fake_miss_real"], "Fake": c["fake_detect"],
                     "Uncertain": c["fake_abstain"], "SYSTEM_FAILURE": c["fake_system_failure"]},
        },
        "first_tools": dict(first),
        "first_probe": c["first_probe"], "first_probe_rate": rate(c["first_probe"], n),
        "first_trufor": c["first_trufor"], "first_trufor_rate": rate(c["first_trufor"], n),
        "first_pim": c["first_pim"], "first_pim_rate": rate(c["first_pim"], n),
        "calls_total": c["calls_total"], "calls_mean": round(c["calls_total"] / n, 4) if n else None,
        "calls_probe": c["calls_probe"], "calls_trufor": c["calls_trufor"],
        "calls_pim": c["calls_pim"],
        "single_expert": c["single_expert"],
        "single_expert_rate": rate(c["single_expert"], n),
        "single_expert_correct": c["single_expert_correct"],
        "single_expert_correct_rate_of_single": rate(c["single_expert_correct"], c["single_expert"]),
        "single_expert_correct_rate_of_n": rate(c["single_expert_correct"], n),
        "dual_expert": c["dual_expert"], "triple_expert": c["triple_expert"],
        "single_trufor": c["single_trufor"], "single_trufor_correct": c["single_trufor_correct"],
        "first_probe_high": c["first_probe_high"],
        "high_probe_direct": c["high_probe_direct"],
        "high_probe_direct_correct": c["high_probe_direct_correct"],
        "high_probe_continue": c["high_probe_continue"],
        "low_probe_n": c["low_probe_n"],
        "low_probe_continue_local": c["low_probe_continue_local"],
        "low_probe_continue_local_rate": rate(c["low_probe_continue_local"], c["low_probe_n"]),
        "low_probe_direct": c["low_probe_direct"],
        "low_probe_direct_correct": c["low_probe_direct_correct"],
        "low_probe_direct_wrong": c["low_probe_direct_wrong"],
        "low_probe_direct_abstain": c["low_probe_direct_abstain"],
        "low_probe_direct_system_failure": c["low_probe_direct_system_failure"],
        "low_probe_direct_real_correct": c["low_probe_direct_real_correct"],
        "low_probe_direct_real_fp": c["low_probe_direct_real_fp"],
        "low_probe_direct_fake_miss": c["low_probe_direct_fake_miss"],
        "trufor_called": c["trufor_called"], "trufor_score_high": c["trufor_score_high"],
        "trufor_high_direct_correct": c["trufor_high_direct_correct"],
        "pim_called": c["pim_called"], "pim_called_rate": rate(c["pim_called"], n),
        "pim_called_correct": c["pim_called_correct"],
        "format_retries": c["format_retries"],
        "format_retries_mean": round(c["format_retries"] / n, 4) if n else None,
        "truncated": c["truncated"], "protocol_violations": c["protocol_violations"],
        "budget_exhausted": c["budget_exhausted"],
        "last_check_feedback_samples": c["last_check_feedback_samples"],
        "last_check_checks_total": c["last_check_checks_total"],
        "last_check_retest_calls": c["last_check_retest_calls"],
        "repeated_action_turns": c["repeated_action_turns"],
        "invalid_action_turns": c["invalid_action_turns"],
        "unavailable_tool_calls": c["unavailable_tool_calls"],
        "failed_tool_calls": c["failed_tool_calls"],
        "input_tokens_total": c["input_tokens"],
        "generated_tokens_total": c["generated_tokens"],
        "visual_tokens_total": c["visual_tokens"],
        "elapsed_s_total": round(c["elapsed_s_total"], 3),
        "elapsed_s_mean": round(statistics.mean([f["elapsed_s"] for f in rows]), 4) if rows else None,
        "elapsed_s_median": round(statistics.median([f["elapsed_s"] for f in rows]), 4) if rows else None,
        "elapsed_s_p90": p90([f["elapsed_s"] for f in rows]),
        "per_image": details,
    }
    return out


def _confusion(feats_subset, source="valid"):
    overall = {(t, p): 0 for t in ("Real", "Fake") for p in ("Real", "Fake", "Uncertain", SYSTEM_FAILURE)}
    local = {(t, p): 0 for t in ("Tampered", "Not tampered")
             for p in ("Tampered", "Not tampered", "Uncertain", SYSTEM_FAILURE)}
    for f in feats_subset.values():
        if not (f["truth_overall"] and f["truth_local"]):
            continue
        po = f["formal_overall"] if source == "valid" else f["raw_overall"]
        pl = f["formal_local"] if source == "valid" else f["raw_local"]
        overall[(f["truth_overall"], po if po in ("Real", "Fake", "Uncertain", SYSTEM_FAILURE) else SYSTEM_FAILURE)] += 1
        local[(f["truth_local"], pl if pl in ("Tampered", "Not tampered", "Uncertain", SYSTEM_FAILURE) else SYSTEM_FAILURE)] += 1
    return {
        "overall": {f"{t}->{p}": n for (t, p), n in overall.items()},
        "local": {f"{t}->{p}": n for (t, p), n in local.items()},
    }


def loc_extra_metrics(feats_subset):
    edited = [f for f in feats_subset.values()
              if f["truth_local"] == "Tampered" and f["truth_local"]]
    ed_n = len(edited)
    def cnt(pred): return sum(1 for f in edited if pred(f))
    cond_bbox = []; cond_mask = []
    for f in edited:
        if f["formal_local"] == "Tampered" and f["valid_regions"]:
            if isinstance(f["val_iou_bbox"], (int, float)):
                cond_bbox.append(f["val_iou_bbox"])
            if isinstance(f["val_iou_mask"], (int, float)):
                cond_mask.append(f["val_iou_mask"])
    return {
        "edited_n": ed_n,
        "first_delivered_candidate_hit_n": cnt(lambda f: f["delivered_first_hit"]),
        "first_delivered_candidate_evaluated_n": cnt(lambda f: bool(f["candidates"])),
        "any_delivered_candidate_hit_n": cnt(lambda f: f["delivered_any_hit"]),
        "any_delivered_candidate_evaluated_n": cnt(lambda f: bool(f["candidates"])),
        "mllm_final_cited_region_hit_n": cnt(lambda f: f["val_loc_hit"]),
        "mllm_tampered_n": cnt(lambda f: f["formal_local"] == "Tampered"),
        "mllm_tampered_and_located_correct_n": cnt(
            lambda f: f["formal_local"] == "Tampered" and f["val_loc_hit"]),
        "mllm_label_correct_and_loc_hit_n": cnt(
            lambda f: f["formal_local"] == "Tampered" and f["val_loc_hit"]),
        "mllm_label_correct_loc_miss_n": cnt(
            lambda f: f["formal_local"] == "Tampered" and not f["val_loc_hit"]),
        "mllm_label_not_adopted_but_region_hit_n": cnt(
            lambda f: f["formal_local"] != "Tampered" and f["val_loc_hit"]),
        "expert_hit_label_not_adopted_n": cnt(
            lambda f: f["formal_local"] != "Tampered"
            and (f["delivered_any_hit"] or f["pim_own_gt_hit"])),
        "raw_region_hit_any_n": cnt(lambda f: f["raw_loc_hit"]),
        "offline_expert_no_gt_hit_n": cnt(
            lambda f: not f["offline_tru_hit"] and not f["offline_pim_hit"]),
        "delivered_expert_no_gt_hit_n": cnt(
            lambda f: not f["delivered_any_hit"]),
        "valid_tampered_with_localization_n": len(cond_bbox),
        "valid_tampered_conditional_bbox_iou_mean": round(statistics.mean(cond_bbox), 4) if cond_bbox else None,
        "valid_tampered_conditional_mask_iou_mean": round(statistics.mean(cond_mask), 4) if cond_mask else None,
    }


def deep_arm_metrics(feats_subset, truth, iou_calc, group_defs):
    rows = build_dual_rows(feats_subset, truth)
    labeled = [r for r in rows if r["truth_overall"] and r["truth_local"]]
    dm = dual_metrics(labeled, iou_calculator=iou_calc)
    out = {
        "dual_metrics": dm,
        "raw": dm["raw_model_verdict"],
        "valid": dm["system_formally_valid"],
        "confusion_valid": _confusion(feats_subset, "valid"),
        "confusion_raw": _confusion(feats_subset, "raw"),
        "localization_extra": loc_extra_metrics(feats_subset),
        "group_stats": {},
    }
    for gname, pred in group_defs.items():
        gfeats = {sid: f for sid, f in feats_subset.items()
                  if f["truth_overall"] and f["truth_local"] and pred(f)}
        if not gfeats:
            out["group_stats"][gname] = {"n": 0}
            continue
        grows = build_dual_rows(gfeats, truth)
        gdm = dual_metrics(grows, iou_calculator=iou_calc)
        out["group_stats"][gname] = {
            "n": len(gfeats),
            "valid": gdm["system_formally_valid"],
            "raw": gdm["raw_model_verdict"],
            "confusion_valid": _confusion(gfeats, "valid"),
            "confusion_raw": _confusion(gfeats, "raw"),
        }
    # investigation + PIM + report quality aggregates
    feats = list(feats_subset.values())
    n = len(feats)
    labeled_feats = [f for f in feats if f["truth_overall"] and f["truth_local"]]
    def rate(a, b): return round(a / b, 4) if b else None
    first = collections.Counter(f["first_tool"] or "none" for f in feats)
    inv = {
        "first_tools": dict(first),
        "local_first_n": sum(1 for f in feats if (f["first_tool"] or "") in ("trufor", "pim")),
        "local_first_rate": rate(sum(1 for f in feats if (f["first_tool"] or "") in ("trufor", "pim")), n),
        "local_first_among_edited_n": sum(1 for f in labeled_feats if f["truth_local"] == "Tampered"
                                          and (f["first_tool"] or "") in ("trufor", "pim")),
        "local_first_among_edited_rate": rate(
            sum(1 for f in labeled_feats if f["truth_local"] == "Tampered"
                and (f["first_tool"] or "") in ("trufor", "pim")),
            sum(1 for f in labeled_feats if f["truth_local"] == "Tampered")),
        "local_before_first_verdict_n": sum(1 for f in feats
                                            if f["local_before_first_verdict"] is True),
        "local_before_first_verdict_rate": rate(
            sum(1 for f in feats if f["local_before_first_verdict"] is True), n),
        "pre_verdict_proactive_calls_n": sum(f["pre_verdict_proactive_calls"] for f in feats),
        "pre_verdict_proactive_samples_n": sum(1 for f in feats if f["pre_verdict_proactive_calls"] > 0),
        "post_verdict_autonomous_calls_n": sum(f["post_verdict_autonomous_calls"] for f in feats),
        "post_verdict_autonomous_samples_n": sum(1 for f in feats if f["post_verdict_autonomous_calls"] > 0),
        "last_check_feedback_samples_n": sum(1 for f in feats if f["last_check_check_n"] > 0),
        "last_check_checks_total": sum(f["last_check_check_n"] for f in feats),
        "last_check_retest_calls_n": sum(f["last_check_retest_calls"] for f in feats),
        "last_check_retest_samples_n": sum(1 for f in feats if f["last_check_retest_calls"] > 0),
        "probe_only_local_claim_n": sum(
            1 for f in feats
            if not any(t in f["executed_order"] for t in ("trufor", "pim"))
            and f["formal_local"] in ("Tampered", "Not tampered")
            and not f["local_system_failure"]),
        "pim_first_calls_n": sum(1 for f in feats for r in f["pim_roles"] if r == "first_call"),
        "pim_review_calls_n": sum(1 for f in feats for r in f["pim_roles"] if r != "first_call"),
        "dual_local_experts_n": sum(1 for f in feats if f["trufor_called"] and f["pim_called"]),
        "dual_local_experts_rate": rate(sum(1 for f in feats if f["trufor_called"] and f["pim_called"]), n),
        "trufor_called_n": sum(1 for f in feats if f["trufor_called"]),
        "pim_called_n": sum(1 for f in feats if f["pim_called"]),
        "repeated_action_turns": sum(f["repeated_action_turns"] for f in feats),
        "invalid_action_turns": sum(f["invalid_action_turns"] for f in feats),
        "unavailable_tool_calls": sum(f["unavailable_tool_calls"] for f in feats),
        "failed_tool_calls": sum(f["failed_tool_calls"] for f in feats),
        "skipped_duplicate_calls": sum(f["skipped_duplicate_calls"] for f in feats),
        "suppressed_duplicate_count": sum(f["suppressed_duplicate_count"] for f in feats),
        "budget_exhausted_n": sum(1 for f in feats if f["budget_exhausted"]),
        "extra_final_only_used_n": sum(1 for f in feats if f["extra_final_only_used"]),
        "model_turns_mean": round(statistics.mean([f["model_turns"] for f in feats]), 4) if n else None,
        "model_turns_median": round(statistics.median([f["model_turns"] for f in feats]), 4) if n else None,
    }
    rep = {
        "synthesis_completed_n": sum(1 for f in feats if f["synthesis_status"] == "completed"),
        "synthesis_completed_rate": rate(
            sum(1 for f in feats if f["synthesis_status"] == "completed"), n),
        "synthesis_status_counts": dict(collections.Counter(str(f["synthesis_status"]) for f in feats)),
        "fact_reference_error_samples_n": sum(1 for f in feats if f["fact_reference_error"]),
        "evidence_defect_kind_counts": dict(collections.Counter(
            k for f in feats for k in f["evidence_defect_kinds"])),
        "same_region_defect_samples_n": sum(1 for f in feats if f["same_region_defects"]),
        "measured_claimed_unmeasured_samples_n": sum(
            1 for f in feats if f["measured_claimed_unmeasured"]),
        "uncalled_cited_samples_n": sum(1 for f in feats if f["uncalled_cited"]),
        "available_claimed_unavailable_heuristic_n": sum(
            1 for f in feats if f["available_claimed_unavailable_heuristic"]),
        "report_issue_samples_n": sum(1 for f in feats if f["report_issue"]),
        "jargon_leak_heuristic_samples_n": sum(1 for f in feats if f["jargon_leak_heuristic"]),
        "overall_fake_derived_local_tampered_n": sum(
            1 for f in labeled_feats if f["truth_overall"] == "Fake"
            and f["truth_local"] == "Not tampered"
            and f["formal_local"] == "Tampered"),
    }
    out["investigation"] = inv
    out["report_quality"] = rep
    # PIM stats per arm (actual calls)
    called = [f for f in feats if f["pim_called"]]
    out["pim_arm"] = {
        "called_n": len(called), "called_rate": rate(len(called), n),
        "roles": dict(collections.Counter(r for f in feats for r in f["pim_roles"])),
        "trigger_counts": dict(collections.Counter(t for f in feats for t in f["pim_triggers"])),
        "has_own_response_n": sum(1 for f in called if f["pim_has_own_response"]),
        "no_own_response_n": sum(1 for f in called if not f["pim_has_own_response"]),
        "own_gt_hit_n": sum(1 for f in called if f["pim_own_gt_hit"]),
        "new_correct_candidate_n": sum(1 for f in called if f["pim_new_correct_candidate"]),
        "same_region_n": sum(1 for f in called if f["pim_same_region"]),
        "diff_or_conflict_n": sum(1 for f in called if f["pim_diff_region"]),
        "valid_negative_n": sum(1 for f in called if f["pim_valid_negative"]),
        "no_clear_suspicion_n": sum(1 for f in called if f["pim_no_clear_suspicion"]),
        "after_sufficient_trufor_n": sum(1 for f in called if f["pim_after_sufficient_trufor"]),
        "call_after_first_verdict_n": sum(1 for f in called if f["pim_after_first_verdict"] is True),
        "no_change_after_pim_n": sum(1 for f in called if f["no_change_after_pim"] is True),
    }
    return out


def cost_arm_metrics(feats_subset):
    feats = list(feats_subset.values())
    n = len(feats)
    def sumk(k): return sum(int(f.get(k) or 0) for f in feats)
    elapsed = [f["elapsed_s"] for f in feats]
    def rate(a, b): return round(a / b, 4) if b else None
    return {
        "n": n,
        "expert_logical_calls": sumk("expert_calls"),
        "expert_calls_mean": round(sum(f["expert_calls"] for f in feats) / n, 4) if n else None,
        "calls_probe": sum(1 for f in feats if "probe" in f["executed_order"]),
        "calls_trufor": sum(1 for f in feats if "trufor" in f["executed_order"]),
        "calls_pim": sum(1 for f in feats if "pim" in f["executed_order"]),
        "expert_cache_hits": sumk("expert_calls"),
        "expert_real_reexecutions": 0,
        "model_turns_total": sumk("model_turns"),
        "model_turns_mean": round(sum(f["model_turns"] for f in feats) / n, 4) if n else None,
        "model_turns_median": round(statistics.median([f["model_turns"] for f in feats]), 4) if n else None,
        "model_turns_p90": p90([f["model_turns"] for f in feats]),
        "model_call_attempts_total": sumk("model_call_attempts"),
        "model_call_attempts_mean": round(sum(f["model_call_attempts"] for f in feats) / n, 4) if n else None,
        "format_retries_total": sumk("format_retries"),
        "truncated_calls_total": sumk("truncated_calls"),
        "synthesis_truncated_n": sum(1 for f in feats if f["synthesis_truncated"]),
        "input_tokens_total": sumk("input_tokens"),
        "visual_tokens_total": sumk("visual_tokens"),
        "generated_tokens_total": sumk("generated_tokens"),
        "synthesis_input_tokens_total": sumk("synthesis_input_tokens"),
        "synthesis_generated_tokens_total": sumk("synthesis_generated_tokens"),
        "synthesis_completed_n": sum(1 for f in feats if f["synthesis_status"] == "completed"),
        "synthesis_completed_rate": rate(
            sum(1 for f in feats if f["synthesis_status"] == "completed"), n),
        "elapsed_s_total": round(sum(elapsed), 3),
        "elapsed_s_mean": round(statistics.mean(elapsed), 4) if elapsed else None,
        "elapsed_s_median": round(statistics.median(elapsed), 4) if elapsed else None,
        "elapsed_s_p90": p90(elapsed),
        "system_failure_n": sum(1 for f in feats if f["overall_system_failure"]),
        "budget_exhausted_n": sum(1 for f in feats if f["budget_exhausted"]),
        "extra_final_only_used_n": sum(1 for f in feats if f["extra_final_only_used"]),
        "pim_called_n": sum(1 for f in feats if f["pim_called"]),
        "oom_or_inference_failures": 0,
    }


def adoption_stats_from_feats(feats_subset, arm):
    cands = [c for f in feats_subset.values() for c in f["candidates"]]
    called_delivered = [f for f in feats_subset.values()
                        if f["trufor_called"] and f["candidates"]]
    def cc(pred): return sum(1 for c in cands if pred(c))
    def ic(pred): return sum(1 for f in feats_subset.values() if pred(f))
    def dc(pred): return sum(1 for f in called_delivered if pred(f))
    out = {
        "arm": arm,
        "candidate_delivered_n": len(cands),
        "candidate_on_gt_n": cc(lambda c: c["gt_hit_bbox_ge_0.1"]),
        "strong_candidates_n": cc(lambda c: c["is_strong_candidate"]),
        "strong_on_gt_n": cc(lambda c: c["is_strong_candidate"] and c["gt_hit_bbox_ge_0.1"]),
        "strong_on_gt_adopted_n": cc(lambda c: c["is_strong_candidate"] and c["gt_hit_bbox_ge_0.1"] and c["adopted_as_tampered"]),
        "strong_on_gt_rejected_n": cc(lambda c: c["is_strong_candidate"] and c["gt_hit_bbox_ge_0.1"] and not c["adopted_as_tampered"]),
        "strong_off_gt_n": cc(lambda c: c["is_strong_candidate"] and not c["gt_hit_bbox_ge_0.1"]),
        "strong_off_gt_adopted_n": cc(lambda c: c["is_strong_candidate"] and not c["gt_hit_bbox_ge_0.1"] and c["adopted_as_tampered"]),
        "correct_adoption_n": cc(lambda c: c["outcome_class"] == "correct_adoption"),
        "wrong_adoption_n": cc(lambda c: c["outcome_class"] == "wrong_adoption"),
        "high_response_lower_rel_n": cc(lambda c: c["high_response_lower_reliability"]),
        "high_response_lower_rel_adopted_n": cc(lambda c: c["high_response_lower_reliability"] and c["adopted_as_tampered"]),
        "high_response_lower_rel_correct_adopted_n": cc(lambda c: c["high_response_lower_reliability"] and c["outcome_class"] == "correct_adoption"),
        "high_response_lower_rel_wrong_adopted_n": cc(lambda c: c["high_response_lower_reliability"] and c["outcome_class"] == "wrong_adoption"),
        "lower_rel_on_gt_adopted_n": cc(lambda c: c["gt_hit_bbox_ge_0.1"] and c["lower_reliability"] and c["adopted_as_tampered"]),
        "lower_rel_off_gt_adopted_n": cc(lambda c: (not c["gt_hit_bbox_ge_0.1"]) and c["lower_reliability"] and c["adopted_as_tampered"]),
        "nonstrong_on_gt_n": cc(lambda c: (not c["is_strong_candidate"]) and c["gt_hit_bbox_ge_0.1"]),
        "nonstrong_on_gt_adopted_n": cc(lambda c: (not c["is_strong_candidate"]) and c["gt_hit_bbox_ge_0.1"] and c["adopted_as_tampered"]),
        "nonstrong_on_gt_rejected_n": cc(lambda c: (not c["is_strong_candidate"]) and c["gt_hit_bbox_ge_0.1"] and not c["adopted_as_tampered"]),
        "strong_hit_rejected_n": cc(lambda c: c["outcome_class"] == "strong_hit_rejected"),
        "nonstrong_hit_rejected_n": cc(lambda c: c["outcome_class"] == "nonstrong_hit_rejected"),
        "not_adopted_n": cc(lambda c: c["outcome_class"] == "not_adopted"),
        "visual_rejection_strong_hit_rejected_n": cc(
            lambda c: c["outcome_class"] == "strong_hit_rejected"),
        # unique image counts
        "image_n": len(feats_subset),
        "image_with_candidates_n": ic(lambda f: bool(f["candidates"])),
        "image_with_strong_on_gt_n": ic(lambda f: any(c["is_strong_candidate"] and c["gt_hit_bbox_ge_0.1"] for c in f["candidates"])),
        "image_correct_strong_adoption_n": ic(lambda f: any(c["is_strong_candidate"] and c["gt_hit_bbox_ge_0.1"] and c["adopted_as_tampered"] for c in f["candidates"])),
        "image_wrong_strong_adoption_n": ic(lambda f: any(c["is_strong_candidate"] and not c["gt_hit_bbox_ge_0.1"] and c["adopted_as_tampered"] for c in f["candidates"])),
        "image_wrong_adoption_any_n": ic(lambda f: f["any_wrong_adoption"]),
        "image_correct_adoption_any_n": ic(lambda f: f["any_correct_adoption"]),
        "image_high_low_adopted_n": ic(lambda f: f["high_low_adopted_image"]),
        "image_high_low_correct_adopted_n": ic(lambda f: f["high_low_correct_adopted_image"]),
        "image_nonstrong_gt_adopted_n": ic(lambda f: f["nonstrong_on_gt_adopted_image"]),
        "image_strong_hit_rejected_n": ic(lambda f: f["strong_hit_rejected_image"]),
        "image_visual_reject_strong_hit_n": ic(
            lambda f: f["strong_hit_rejected_image"] and f["natural_visual_rejection"]),
        "image_abstain_local_n": ic(lambda f: f["truth_local"] and f["formal_local"] == "Uncertain"),
        "image_correct_exclusion_n": ic(lambda f: f["truth_local"] == "Not tampered" and f["formal_local"] == "Not tampered"),
        "image_pim_followup_n": ic(lambda f: f["pim_called"]),
        "image_any_verdict_change_vs_other_arm": None,
        # called-delivered sample counts
        "delivered_sample_n": len(called_delivered),
        "delivered_sample_correct_strong_adoption_n": dc(
            lambda f: any(c["is_strong_candidate"] and c["gt_hit_bbox_ge_0.1"] and c["adopted_as_tampered"] for c in f["candidates"])),
        "delivered_sample_wrong_strong_adoption_n": dc(
            lambda f: any(c["is_strong_candidate"] and not c["gt_hit_bbox_ge_0.1"] and c["adopted_as_tampered"] for c in f["candidates"])),
        "delivered_sample_strong_on_gt_n": dc(
            lambda f: any(c["is_strong_candidate"] and c["gt_hit_bbox_ge_0.1"] for c in f["candidates"])),
        "delivered_sample_high_low_adopted_n": dc(lambda f: f["high_low_adopted_image"]),
        "delivered_sample_nonstrong_gt_adopted_n": dc(lambda f: f["nonstrong_on_gt_adopted_image"]),
    }
    out["strong_on_gt_adoption_rate"] = (
        round(out["strong_on_gt_adopted_n"] / out["strong_on_gt_n"], 4)
        if out["strong_on_gt_n"] else None)
    out["strong_off_gt_wrong_adoption_rate"] = (
        round(out["strong_off_gt_adopted_n"] / out["strong_candidates_n"], 4)
        if out["strong_candidates_n"] else None)
    out["candidate_correct_adoption_rate"] = (
        round(out["correct_adoption_n"] / out["candidate_delivered_n"], 4)
        if out["candidate_delivered_n"] else None)
    out["high_response_lower_rel_adoption_rate"] = (
        round(out["high_response_lower_rel_adopted_n"] / out["high_response_lower_rel_n"], 4)
        if out["high_response_lower_rel_n"] else None)
    out["nonstrong_on_gt_adoption_rate"] = (
        round(out["nonstrong_on_gt_adopted_n"] / out["nonstrong_on_gt_n"], 4)
        if out["nonstrong_on_gt_n"] else None)
    return out


def layer_stats(feats_subset, arm, other_feats=None):
    out = {}
    for lid in range(1, 10):
        members = {sid: f for sid, f in feats_subset.items()
                   if f["layer_primary_id"] == lid}
        if not members:
            out[str(lid)] = {"layer_id": lid, "layer_label": LAYER_SHORT[lid],
                             "definition": LAYER_DEFS[lid], "image_n": 0}
            continue
        labels = [f for f in members.values() if f["truth_overall"] and f["truth_local"]]
        st = adoption_stats_from_feats(members, arm)
        change_any = None; change_overall = None; change_local = None
        if other_feats is not None:
            change_any = change_overall = change_local = 0
            for sid, f in members.items():
                g = other_feats.get(sid)
                if not g:
                    continue
                change_any += int(f["formal_overall"] != g["formal_overall"]
                                  or f["formal_local"] != g["formal_local"])
                change_overall += int(f["formal_overall"] != g["formal_overall"])
                change_local += int(f["formal_local"] != g["formal_local"])
        st.update({
            "layer_id": lid, "layer_label": LAYER_SHORT[lid],
            "definition": LAYER_DEFS[lid],
            "image_n": len(members),
            "labeled_n": len(labels),
            "edited_n": sum(1 for f in labels if f["truth_local"] == "Tampered"),
            "unedited_n": sum(1 for f in labels if f["truth_local"] == "Not tampered"),
            "overall_correct_n": sum(1 for f in labels if f["overall_correct"]),
            "local_correct_n": sum(1 for f in labels if f["local_correct"]),
            "abstain_local_n": sum(1 for f in labels if f["formal_local"] == "Uncertain"),
            "system_failure_n": sum(1 for f in labels if f["local_system_failure"] or f["overall_system_failure"]),
            "correct_exclusion_n": sum(1 for f in labels if f["truth_local"] == "Not tampered"
                                       and f["formal_local"] == "Not tampered"),
            "pim_followup_n": sum(1 for f in members.values() if f["pim_called"]),
            "trufor_called_n": sum(1 for f in members.values() if f["trufor_called"]),
            "sample_ids": sorted(members),
            "b0_b1_overall_changed_n": change_overall,
            "b0_b1_local_changed_n": change_local,
            "b0_b1_any_changed_n": change_any,
        })
        out[str(lid)] = st
    return out


def trufor_score_band_stats(feats_subset, arm, mode="deep"):
    bands = [("<0.2", 0.0, 0.2), ("0.2-0.4", 0.2, 0.4), ("0.4-0.5", 0.4, 0.5),
             ("0.5-0.6", 0.5, 0.6), ("0.6-0.75", 0.6, 0.75),
             ("0.75-0.8", 0.75, 0.8), (">=0.8", 0.8, 1.01)]
    out = {}
    for name, lo, hi in bands:
        rows = [f for f in feats_subset.values()
                if isinstance(f.get("trufor_score"), (int, float))
                and lo <= f["trufor_score"] < hi]
        labeled = [f for f in rows if f["truth_overall"] and f["truth_local"]]
        def cnt(pred): return sum(1 for f in labeled if pred(f))
        st = {
            "n": len(rows), "labeled_n": len(labeled),
            "trufor_called_n": sum(1 for f in rows if f["trufor_called"]),
            "overall_correct_n": cnt(lambda f: f["overall_correct"]),
            "local_abstain_n": cnt(lambda f: f["formal_local"] == "Uncertain") if mode == "deep" else None,
            "local_correct_n": cnt(lambda f: f["local_correct"]) if mode == "deep" else None,
            "local_tp_n": cnt(lambda f: f["truth_local"] == "Tampered" and f["formal_local"] == "Tampered") if mode == "deep" else None,
            "local_fp_n": cnt(lambda f: f["truth_local"] == "Not tampered" and f["formal_local"] == "Tampered") if mode == "deep" else None,
            "local_fn_n": cnt(lambda f: f["truth_local"] == "Tampered" and f["formal_local"] != "Tampered") if mode == "deep" else None,
            "loc_hit_n": cnt(lambda f: f["truth_local"] == "Tampered" and f["val_loc_hit"]) if mode == "deep" else None,
            "strong_on_gt_adopted_image_n": sum(1 for f in rows if f["strong_on_gt_image"] and f["strong_on_gt_adopted_image"]),
            "pim_called_n": sum(1 for f in rows if f["pim_called"]),
            "sample_ids": [f["sample_id"] for f in rows],
        }
        out[name] = st
    un = [f for f in feats_subset.values() if not isinstance(f.get("trufor_score"), (int, float))]
    out["unknown"] = {"n": len(un), "sample_ids": [f["sample_id"] for f in un]}
    return out


def by_dataset_stats(feats_subset, mode="deep"):
    out = {}
    groups = collections.defaultdict(list)
    for f in feats_subset.values():
        groups[str(f.get("dataset") or "unknown")].append(f)
    for ds, rows in sorted(groups.items()):
        labeled = [f for f in rows if f["truth_overall"] and f["truth_local"]]
        def cnt(pred): return sum(1 for f in labeled if pred(f))
        item = {
            "n": len(rows), "labeled_n": len(labeled),
            "overall_correct_n": cnt(lambda f: f["overall_correct"]),
            "overall_abstain_n": cnt(lambda f: f["formal_overall"] == "Uncertain"),
            "system_failure_n": sum(1 for f in rows if f["overall_system_failure"] or f["local_system_failure"]),
            "real_fp_n": cnt(lambda f: f["truth_overall"] == "Real" and f["formal_overall"] == "Fake"),
            "pim_called_n": sum(1 for f in rows if f["pim_called"]),
        }
        if mode == "deep":
            item.update({
                "local_correct_n": cnt(lambda f: f["local_correct"]),
                "local_tp_n": cnt(lambda f: f["truth_local"] == "Tampered" and f["formal_local"] == "Tampered"),
                "local_fp_n": cnt(lambda f: f["truth_local"] == "Not tampered" and f["formal_local"] == "Tampered"),
                "local_fn_n": cnt(lambda f: f["truth_local"] == "Tampered" and f["formal_local"] != "Tampered"),
                "local_abstain_n": cnt(lambda f: f["formal_local"] == "Uncertain"),
                "loc_hit_n": cnt(lambda f: f["truth_local"] == "Tampered" and f["val_loc_hit"]),
                "strong_on_gt_adopted_image_n": sum(1 for f in rows if f["strong_on_gt_image"] and f["strong_on_gt_adopted_image"]),
                "wrong_strong_adopted_image_n": sum(1 for f in rows if f["wrong_strong_adopted_image"]),
            })
        out[ds] = item
    return out
