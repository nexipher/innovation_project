#!/usr/bin/env python3
"""§14.155 four-arm (A/B/C/D) analysis on the original 60-image set.

A = §14.141 formal main; B = §14.149 dual target; C = §14.152 first-call +
local-evidence fusion; D = §14.155 investigation-end semantics + spatial
citation consistency + §14.154 validation/budget.  Read-only over existing
records/traces; D reuses representative-32 results and remaining-28 batches.
"""
from __future__ import annotations

import argparse
import copy
import csv
import importlib.util
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

EXP = ROOT / "sft_data" / "deep_dual_investigation_14155_20261219"
OUT = EXP / "analysis"
COMBINED = EXP / "combined_60"
S152 = ROOT / "sft_data" / "deep_dual_investigation_14152_20261219"
S60 = S152 / "combined_60" / "samples_60.json"
OFFLINE153 = ROOT / "sft_data" / "offline_analysis_14153_20261219"
NECESSITY_FIRSTCALL = (ROOT / "sft_data/offline_analysis_14148_20261218/"
                       "analysis/first_call_analysis.json")
D_RUN_DIRS = [EXP / "runs" / "representative", EXP / "runs" / "batch1",
              EXP / "runs" / "batch2"]
EXPECTED_D_PROMPTS = {
    "before_deep_prompt": "eb2ffa1a5ff4169e",
    "investigation_system_prompt": "f97df71b6efa5d2d",
    "formal_verdict_system_prompt": "e8a1db02d24f8b73",
    "phase_switch_formal_template": "a6eaafc2484b7648",
    "last_check_return_template": "38c3cab14ecafb5b",
    "verdict_schema_line": "57f93864bcf8f928",
}
EXPECTED_D_ARTIFACTS = {
    **EXPECTED_D_PROMPTS,
    "deep_user_request_before": "0b467349a8676bec",
    "deep_user_request_after": "1beb437b0d5975e9",
    "fast_user_request": "0b467349a8676bec",
    "finish_investigation_structure": "c89d4ee97b3e1289",
    "finish_investigation_guidance": "305e15c9098df384",
}


def _load_module(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


a52 = _load_module("analyze_deep_dual_14152_for_155",
                   "scripts/analyze_deep_dual_14152.py")
import state_machine.controller as ctrl  # noqa: E402


def load_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def write_csv(path: Path, rows: list[dict]):
    if not rows:
        return
    fields = []
    seen = set()
    for row in rows:
        for key in row:
            if key not in seen:
                seen.add(key)
                fields.append(key)
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for row in rows:
            w.writerow({k: (json.dumps(v, ensure_ascii=False)
                            if isinstance(v, (list, dict)) else v)
                        for k, v in row.items()})


def rate(n: int, d: int) -> Optional[float]:
    return round(n / d, 4) if d else None


def _trace(rec: dict) -> dict:
    tp = rec.get("trace_path") or ""
    p = Path(tp) if str(tp).startswith("/") else ROOT / str(tp)
    return load_json(p) if tp and p.exists() else {}


def load_data():
    samples60 = load_json(S60)["samples"]
    smap = {x["sample_id"]: x for x in samples60}
    ids60 = [x["sample_id"] for x in samples60]
    base = a52.load_all()
    a_map, b_map, c_map = base["a_map"], base["b_map"], base["c_map"]
    d_records = []
    for rd in D_RUN_DIRS:
        rp = rd / "records.json"
        if rp.exists():
            d_records.extend(load_json(rp))
    d_map = {r["sample_id"]: r for r in d_records}
    missing_d = sorted(set(ids60) - set(d_map))
    extra_d = sorted(set(d_map) - set(smap))
    return {
        "samples60": samples60, "smap": smap, "ids60": ids60,
        "a_map": a_map, "b_map": b_map, "c_map": c_map, "d_map": d_map,
        "coverage": {
            "n_samples60": len(samples60),
            "n_a": len(a_map), "n_b": len(b_map), "n_c": len(c_map),
            "n_d": len(d_map),
            "missing_a": sorted(set(ids60) - set(a_map)),
            "missing_b": sorted(set(ids60) - set(b_map)),
            "missing_c": sorted(set(ids60) - set(c_map)),
            "missing_d": missing_d, "extra_d": extra_d,
        },
        "d_records": [d_map[sid] for sid in ids60 if sid in d_map],
        "base": base,
    }


def _phase_token_breakdown(rec: dict) -> dict:
    pms = rec.get("phase_model_stats") or {}
    buckets = {
        "investigation": {"input_tokens": 0, "generated_tokens": 0},
        "verdict_formal": {"input_tokens": 0, "generated_tokens": 0},
        "verdict_review": {"input_tokens": 0, "generated_tokens": 0},
        "verdict_extra_validation": {
            "input_tokens": 0, "generated_tokens": 0},
        "verdict_other": {"input_tokens": 0, "generated_tokens": 0},
    }
    for key, stats in pms.items():
        if not isinstance(stats, dict):
            continue
        phase, _, context = str(key).partition(":")
        if phase == "investigation":
            target = buckets["investigation"]
        elif context == "formal_verdict":
            target = buckets["verdict_formal"]
        elif context in ("review_verdict", "review_investigation"):
            target = buckets["verdict_review"]
        elif context == "extra_final_validation":
            target = buckets["verdict_extra_validation"]
        else:
            target = buckets["verdict_other"]
        target["input_tokens"] += int(stats.get("input_tokens") or 0)
        target["generated_tokens"] += int(stats.get("generated_tokens") or 0)
    out = {}
    for name, values in buckets.items():
        out[f"phase_{name}_input_tokens"] = values["input_tokens"]
        out[f"phase_{name}_generated_tokens"] = values["generated_tokens"]
    out["phase_stats_available"] = bool(pms)
    return out


def _first_finish_semantics(reason: str, local_status: str) -> dict:
    reason = str(reason or "")
    mentions_overall = bool(re.search(
        r"(overall|总体|整体|整图|全局|global)", reason, re.I))
    mentions_local = bool(re.search(r"(local|局部)", reason, re.I))
    sufficient = bool(re.search(
        r"(sufficient|充分|已测.{0,8}证据|有效证据支持)", reason, re.I))
    ambiguous = bool(re.search(
        r"(ambiguous|歧义|仍有.{0,6}不确定|不确定|仍存疑|证据不足|conflict)", reason, re.I))
    unmeasured = bool(re.search(
        r"(unmeasured|未测|尚未测量|未测量|无有效.{0,4}测量|缺少.{0,4}测量|未调用)", reason, re.I))
    unavailable = bool(re.search(
        r"(unavailable|不可用|失败|failed)", reason, re.I))
    forbidden = bool(
        str(local_status) != "Measured" and re.search(
            r"(未发现局部编辑|无可见局部编辑|没有局部编辑|局部未发现|无局部异常|"
            r"无局部编辑痕迹|local.{0,12}(?:no|not).{0,6}(?:edit|tamper))",
            reason, re.I))
    return {
        "mentions_overall": mentions_overall,
        "mentions_local": mentions_local,
        "mentions_both_targets": mentions_overall and mentions_local,
        "mentions_sufficient": sufficient,
        "mentions_ambiguous": ambiguous,
        "mentions_unmeasured": unmeasured,
        "mentions_unavailable": unavailable,
        "forbidden_unmeasured_local_as_no_edit": forbidden,
    }


def _stop_fields(rec: dict, sample: dict) -> dict:
    trs = (rec.get("phase_turn_records")
           or (rec.get("phase_protocol") or {}).get("turn_records") or [])
    if not trs:
        return {"phase_protocol_available": False}
    expert_turns = [t for t in trs if t.get("action_type") == "expert_call"]
    effective_calls = [t for t in expert_turns
                       if t.get("call_outcome", "measured") != "duplicate_skipped"]
    finishes = [t for t in trs if t.get("action_type") == "finish_investigation"]
    formal = [t for t in trs if t.get("action_type") == "formal_verdict"]
    first_fin_turn = finishes[0].get("turn") if finishes else None
    first_fv_turn = formal[0].get("turn") if formal else None
    pre_fin = [t for t in effective_calls
               if first_fin_turn is not None and t.get("turn") is not None
               and int(t["turn"]) < int(first_fin_turn)]
    pre_fv = [t for t in effective_calls
              if first_fv_turn is not None and t.get("turn") is not None
              and int(t["turn"]) < int(first_fv_turn)]
    finishes_full = rec.get("finish_investigation") or []
    fin0 = finishes_full[0] if finishes_full else {}
    f_status = fin0.get("global_status")
    l_status = fin0.get("local_status")
    measured = fin0.get("measured_tools") or {}
    g_measured = len(measured.get("global") or []) > 0 or f_status == "Measured"
    l_measured = len(measured.get("local") or []) > 0 or l_status == "Measured"
    unmeasured = []
    if not g_measured:
        unmeasured.append("global")
    if not l_measured:
        unmeasured.append("local")
    snaps = [x for x in (rec.get("investigation_snapshots") or [])
             if x.get("node") == "formal_verdict"]
    fv0 = snaps[0] if snaps else (rec.get("first_formal_verdict_snapshot") or {})
    first_overall = fv0.get("candidate_verdict")
    first_local = fv0.get("candidate_local_manipulation")
    first_g_status = (fv0.get("global_investigation") or {}).get("status")
    first_l_status = (fv0.get("local_investigation") or {}).get("status")
    first_o = a52._outcome_for_label(first_overall, sample["label"],
                                     {"Real", "Fake", "Uncertain"})
    first_l = a52._outcome_for_label(first_local,
                                     sample.get("local_manipulation", ""),
                                     {"Tampered", "Not tampered", "Uncertain"})
    final_o = a52._outcome_for_label(rec.get("verdict"), sample["label"],
                                     {"Real", "Fake", "Uncertain"})
    final_l = a52._outcome_for_label(
        rec.get("local_manipulation"),
        sample.get("local_manipulation", ""),
        {"Tampered", "Not tampered", "Uncertain"})
    ret_turns = [t.get("turn") for t in (rec.get("phase_transitions") or [])
                 if t.get("kind") == "last_check_return_to_investigation"]
    first_ret = min((x for x in ret_turns if x is not None), default=None)
    post_calls = [t for t in effective_calls
                  if first_ret is not None and t.get("turn") is not None
                  and int(t["turn"]) > int(first_ret)]
    pre_fin_tools = [t.get("tool") for t in pre_fin]
    pre_fv_tools = [t.get("tool") for t in pre_fv]
    sem = _first_finish_semantics(fin0.get("reason"), l_status)
    first_finish_only_global = bool(g_measured and not l_measured)
    first_finish_only_local = bool(l_measured and not g_measured)
    first_finish_both = bool(g_measured and l_measured)
    first_finish_neither = bool(not g_measured and not l_measured)
    active_retests = max(0, len(pre_fv) - 1)
    probe_first = rec.get("first_tool") == "probe"
    probe_first_proactive_local = bool(
        probe_first and any(tool in ("trufor", "pim")
                            for tool in pre_fv_tools))
    local_first_direct = bool(
        rec.get("first_tool") in ("trufor", "pim")
        and len(rec.get("executed_order") or []) == 1
        and len(finishes_full) >= 1)
    last_fin = finishes_full[-1] if finishes_full else {}
    last_reason = str(last_fin.get("reason") or "")
    last_measured_local = bool(
        ((last_fin.get("measured_tools") or {}).get("local"))
        or last_fin.get("local_status") == "Measured")
    local_seg = ""
    m_local = re.search(
        r"(?:\(b\)|b\)|local (?:content editing |editing )?target|"
        r"local target|局部(?:内容)?编辑(?:目标)?|局部目标)",
        last_reason, re.I)
    if m_local:
        rest = last_reason[m_local.start():]
        m_next = re.search(
            r"(?:\(c\)|c\)|concrete unresolved|remaining (?:expert|tools)|"
            r"未解决|剩余(?:专家|工具)|结论|why ending)", rest[10:], re.I)
        local_seg = rest[:10 + m_next.start()] if m_next else rest[:600]
    stale_unmeasured_local = bool(
        int(rec.get("phase_last_check_returns_to_investigation") or 0) > 0
        and len(finishes_full) > 1
        and last_measured_local and local_seg and re.search(
            r"(unmeasured|未测量|尚未测量|no valid measurement|"
            r"no local tool|no local (?:expert|measurement)|"
            r"未调用.{0,8}(?:局部|trufor|pim)|"
            r"无任何工具.{0,12}(?:局部|测量)|局部.{0,8}未测)",
            local_seg, re.I))
    finish_reason_identical_after_lc = bool(
        len(finishes_full) > 1
        and re.sub(r"\s+", "", str(finishes_full[-1].get("reason") or ""))
        == re.sub(r"\s+", "", str(finishes_full[0].get("reason") or "")))
    return {
        "phase_protocol_available": True,
        "first_finish_turn": first_fin_turn,
        "first_finish_pre_call_count": len(pre_fin),
        "first_finish_pre_tools": pre_fin_tools,
        "first_finish_after_1_call": len(pre_fin) == 1,
        "first_finish_after_2_calls": len(pre_fin) == 2,
        "first_finish_after_3plus_calls": len(pre_fin) >= 3,
        "first_finish_global_status": f_status,
        "first_finish_local_status": l_status,
        "first_finish_measured_only_global": first_finish_only_global,
        "first_finish_measured_only_local": first_finish_only_local,
        "first_finish_measured_both": first_finish_both,
        "first_finish_measured_neither": first_finish_neither,
        "first_finish_unmeasured_targets": unmeasured,
        "first_finish_reason_excerpt": str(fin0.get("reason") or "")[:700],
        **{f"first_finish_{k}": v for k, v in sem.items()},
        "first_formal_turn": first_fv_turn,
        "first_formal_overall": first_overall,
        "first_formal_local": first_local,
        "first_formal_global_status": first_g_status,
        "first_formal_local_status": first_l_status,
        "first_formal_pre_call_count": len(pre_fv),
        "first_formal_pre_tools": pre_fv_tools,
        "first_formal_definite_overall_without_global": bool(
            first_overall in ("Real", "Fake")
            and first_g_status != "Measured"),
        "first_formal_definite_local_without_local": bool(
            first_local in ("Tampered", "Not tampered")
            and first_l_status != "Measured"),
        "active_calls_before_first_formal": len(pre_fv),
        "active_retests_before_first_formal": active_retests,
        "probe_first_proactive_local": probe_first_proactive_local,
        "local_first_direct_finish": local_first_direct,
        "post_lc_finish_stale_unmeasured_local": stale_unmeasured_local,
        "finish_reason_identical_after_lc": finish_reason_identical_after_lc,
        "last_check_returns_count": int(
            rec.get("phase_last_check_returns_to_investigation") or 0),
        "last_check_rewrite_only_count": int(
            rec.get("phase_last_check_rewrite_only") or 0),
        "post_lc_retest_calls": len(post_calls),
        "post_lc_retest_tools": [t.get("tool") for t in post_calls],
        "first_o_outcome": first_o,
        "first_l_outcome": first_l,
        "final_o_outcome": final_o,
        "final_l_outcome": final_l,
        "overall_delta_first_to_final": _delta(first_o, final_o),
        "local_delta_first_to_final": _delta(first_l, final_l),
    }


def _delta(first: str, final: str) -> str:
    if first == final:
        return "unchanged"
    if first != "correct" and final == "correct":
        return "improved"
    if first == "correct" and final != "correct":
        return "worsened"
    return "changed_noncorrect"


def _spatial_fields(rec: dict, trace: dict, row: dict) -> dict:
    ev = trace.get("evidence_chain") or []
    candidates = ctrl._latest_candidate_regions(ev)
    snapshots = ctrl._candidate_snapshots(ev)
    trs = (rec.get("phase_turn_records")
           or (rec.get("phase_protocol") or {}).get("turn_records") or [])
    raw_final = a52._final_raw_output(trace, trs, rec)
    final_struct = ctrl._structured_region_citation_findings(
        raw_final, rec, candidates, ev)
    final_same = ctrl._same_region_citation_findings(raw_final, candidates)
    final_codes = sorted({
        str(f.get("code") or f.get("kind") or "spatial")
        for f in final_struct + final_same})
    lc_spatial = [c for c in (rec.get("last_check_checks") or [])
                  if isinstance(c, dict) and c.get("kind") == "spatial_citation"]
    lc_codes = sorted({
        str(code) for c in lc_spatial for code in (c.get("codes") or [])})
    ec = rec.get("evidence_check") or {}
    sr = ec.get("structured_region_check") or rec.get(
        "structured_region_check") or {}
    srr = ec.get("same_region_check") or {}
    final_unresolved = bool(
        final_struct or final_same
        or sr.get("status") == "failed" or srr.get("status") == "failed"
        or (sr.get("after_correction") or [])
        or (srr.get("after_correction") or []))
    triggered = bool(lc_spatial or lc_codes)
    corrected = bool(
        triggered and not final_unresolved
        and str(ec.get("status")) in ("pass", "pass_after_correction"))
    region_classes = []
    requested_low_disjoint = False
    disjoint_cited = False
    semantic_expansion = False
    for region in (rec.get("suspicious_regions") or []):
        if not isinstance(region, dict):
            continue
        bbox = region.get("bbox")
        if not ctrl._valid_bbox(bbox):
            continue
        if (ctrl._bbox_norm_area(bbox) >= 980000.0
                or region.get("scope") == "global_range"):
            continue
        cand, match_error, _ = ctrl._match_region_candidate(region, snapshots)
        matched = cand is not None
        anchors = ctrl._semantic_expansion_anchors(bbox, snapshots)
        explained = ctrl._semantic_expansion_explained(
            region, raw_final, anchors)
        req_facts = ctrl._requested_region_measurements(ev, bbox)
        req_low = any(bool(x.get("low_response")) for x in req_facts)
        cited_ids = [str(x) for x in (region.get("evidence") or [])
                     if isinstance(x, str)]
        owners = []
        for eid in cited_ids:
            owners.extend(ctrl._evidence_candidate_entries(eid, snapshots))
        owner_bboxes = [o.get("bbox_normalized_1000") for o in owners
                        if ctrl._valid_bbox(o.get("bbox_normalized_1000"))]
        sep = bool(owner_bboxes) and all(
            not ctrl._bbox_relation(bbox, ob)["intersects"]
            for ob in owner_bboxes)
        is_expansion = bool(anchors and explained and not matched)
        if matched:
            cls = "matched_candidate"
        elif is_expansion:
            cls = "semantic_expansion_explained"
        elif req_low and sep:
            cls = "requested_low_response_disjoint_from_cited"
        elif sep:
            cls = "disjoint_from_cited_candidates"
        elif anchors and not explained:
            cls = "semantic_expansion_unexplained"
        else:
            cls = "unmatched_or_other"
        region_classes.append(cls)
        requested_low_disjoint = requested_low_disjoint or bool(req_low)
        disjoint_cited = disjoint_cited or sep
        semantic_expansion = semantic_expansion or is_expansion
    return {
        "spatial_review_triggered": triggered,
        "spatial_review_last_check_codes": lc_codes,
        "spatial_review_last_check_checks_n": len(lc_spatial),
        "spatial_final_findings_codes": final_codes,
        "spatial_final_findings_n": len(final_struct) + len(final_same),
        "spatial_final_unresolved": final_unresolved,
        "spatial_review_corrected": corrected,
        "spatial_region_classes": region_classes,
        "spatial_requested_low_response_present": requested_low_disjoint,
        "spatial_final_region_disjoint_from_cited": disjoint_cited,
        "spatial_semantic_expansion_explained": semantic_expansion,
        "spatial_evidence_check_status": ec.get("status"),
        "spatial_structured_check_status": sr.get("status"),
    }


def enrich_d_row(rec: dict, row: dict, sample: dict) -> dict:
    trace = _trace(rec)
    row = dict(row)
    row["arm_14152"] = "D"
    row["arm_155"] = "D"
    row["source_group_14152"] = row.get("source_group_14152", "")
    vv = rec.get("verdict_validation") or {}
    extra = vv.get("extra_final_only") or {}
    ta = rec.get("turn_accounting") or vv.get("turn_accounting") or {}
    audit = vv.get("local_downgrade_audit") or {}
    row.update({
        "d_validation_status": vv.get("status"),
        "d_validation_failed": bool(rec.get("verdict_validation_failed")),
        "d_validation_trigger_reason": vv.get("trigger_reason"),
        "d_extra_final_only_used": bool(extra.get("used")),
        "d_extra_final_only_turn_count": int(extra.get("turn_count") or 0),
        "d_extra_final_only_trigger_reason": extra.get("trigger_reason"),
        "d_extra_final_only_status": extra.get("status"),
        "d_extra_final_only_failure_reason": extra.get("failure_reason"),
        "d_normal_model_turns": ta.get("normal_model_turns"),
        "d_extra_final_validation_turns": ta.get(
            "extra_final_validation_turns", 0),
        "d_total_model_turns": ta.get("total_model_turns"),
        "d_local_downgrade": bool(vv.get("local_downgrade")),
        "d_local_downgrade_classification": audit.get("classification"),
        "d_synthesis_status": rec.get("synthesis_status"),
        "d_finish_count": rec.get("phase_finish_count"),
        "d_formal_verdict_count": rec.get("phase_formal_verdict_count"),
        "d_pure_verdict_rewrites": rec.get("phase_pure_verdict_rewrites"),
        "d_last_check_returns": rec.get(
            "phase_last_check_returns_to_investigation"),
        "d_post_lc_retests": rec.get("phase_post_last_check_retests"),
        "d_probe_measured": bool(row.get("probe_score") is not None),
        "d_trufor_measured": bool(row.get("trufor_score") is not None),
        "d_pim_measured": bool(row.get("record_pim_called_14152")),
        "d_phase_tokens": _phase_token_breakdown(rec),
    })
    row.update(_stop_fields(rec, sample))
    row.update(_spatial_fields(rec, trace, row))
    # PIM after strong TruFor (low-value-review proxy)
    order = list(row.get("executed_order") or [])
    strong_tf = bool(row.get("has_strong_trufor_candidate_14152"))
    pim_after_strong = bool(
        strong_tf and "pim" in order and "trufor" in order
        and order.index("trufor") < order.index("pim"))
    row["d_pim_after_strong_trufor"] = pim_after_strong
    return row


def build_rows(data: dict):
    rating_map = {}
    if NECESSITY_FIRSTCALL.exists():
        for row in load_json(NECESSITY_FIRSTCALL).get("rows") or []:
            rating_map[row["sample_id"]] = row.get("triage")
    ids60 = data["ids60"]
    smap = data["smap"]
    old16 = set(load_json(S152 / "combined_60/samples_60.json")["samples"][0:0])
    s16 = {x["sample_id"] for x in load_json(
        ROOT / "sft_data/deep_dual_investigation_14151_20261219/samples_16.json")["samples"]}
    maps = {"A": data["a_map"], "B": data["b_map"], "C": data["c_map"],
            "D": data["d_map"]}
    rows = {arm: [] for arm in "ABCD"}
    for sid in ids60:
        sample = smap[sid]
        stratum = "old16" if sid in s16 else "rest44"
        for arm in "ABCD":
            rec = maps[arm].get(sid)
            if rec is None:
                continue
            call_arm = "C" if arm == "D" else arm
            row = a52.enrich_row_14152(
                rec, sample, call_arm,
                stratum + "_" + ("155" if arm == "D" else arm.lower()),
                f"{arm}_{'rep' if arm == 'D' else 'std'}")
            row["synthesis_input_tokens_155"] = rec.get("synthesis_input_tokens")
            row["synthesis_generated_tokens_155"] = rec.get(
                "synthesis_generated_tokens")
            row["synthesis_elapsed_s_155"] = rec.get("synthesis_elapsed_s")
            if arm in ("B", "C", "D"):
                row.update(_stop_fields(rec, sample))
                row["d_phase_tokens"] = _phase_token_breakdown(rec)
            if arm == "D":
                row = enrich_d_row(rec, row, sample)
            row["first_call_rating_14152"] = rating_map.get(sid)
            row["first_call_rating_14148"] = rating_map.get(sid)
            row["arm_155"] = arm
            rows[arm].append(row)
    return rows


def _rows_by_id(rows):
    return {r["sample_id"]: r for r in rows}


def _aggregate_stop(rows):
    avail = [r for r in rows if r.get("phase_protocol_available")]
    n = len(avail)
    out = {"available_n": n, "n": len(rows)}
    if not avail:
        return out
    fc = Counter(r.get("first_finish_pre_call_count") for r in avail)
    out.update({
        "first_finish_pre_call_distribution": {str(k): v for k, v in sorted(
            fc.items(), key=lambda kv: (kv[0] is None, kv[0]))},
        "first_finish_after_1_call_n": sum(bool(r.get("first_finish_after_1_call")) for r in avail),
        "first_finish_after_2_calls_n": sum(bool(r.get("first_finish_after_2_calls")) for r in avail),
        "first_finish_after_3plus_calls_n": sum(bool(r.get("first_finish_after_3plus_calls")) for r in avail),
        "first_finish_only_global_n": sum(bool(r.get("first_finish_measured_only_global")) for r in avail),
        "first_finish_only_local_n": sum(bool(r.get("first_finish_measured_only_local")) for r in avail),
        "first_finish_both_n": sum(bool(r.get("first_finish_measured_both")) for r in avail),
        "first_finish_neither_n": sum(bool(r.get("first_finish_measured_neither")) for r in avail),
        "first_finish_unmeasured_any_n": sum(bool(r.get("first_finish_unmeasured_targets")) for r in avail),
        "first_finish_unmeasured_global_n": sum("global" in (r.get("first_finish_unmeasured_targets") or []) for r in avail),
        "first_finish_unmeasured_local_n": sum("local" in (r.get("first_finish_unmeasured_targets") or []) for r in avail),
        "first_finish_mentions_both_targets_n": sum(bool(r.get("first_finish_mentions_both_targets")) for r in avail),
        "first_finish_mentions_sufficient_n": sum(bool(r.get("first_finish_mentions_sufficient")) for r in avail),
        "first_finish_mentions_ambiguous_n": sum(bool(r.get("first_finish_mentions_ambiguous")) for r in avail),
        "first_finish_mentions_unmeasured_n": sum(bool(r.get("first_finish_mentions_unmeasured")) for r in avail),
        "first_finish_mentions_unavailable_n": sum(bool(r.get("first_finish_mentions_unavailable")) for r in avail),
        "first_finish_forbidden_unmeasured_local_n": sum(bool(r.get("first_finish_forbidden_unmeasured_local_as_no_edit")) for r in avail),
        "first_finish_forbidden_unmeasured_local_samples": [r["sample_id"] for r in avail if r.get("first_finish_forbidden_unmeasured_local_as_no_edit")],
        "probe_first_n": sum(r.get("first_tool") == "probe" for r in avail),
        "probe_first_proactive_local_n": sum(bool(r.get("probe_first_proactive_local")) for r in avail),
        "probe_first_proactive_local_rate": rate(sum(bool(r.get("probe_first_proactive_local")) for r in avail), sum(r.get("first_tool") == "probe" for r in avail)),
        "probe_only_first_finish_samples_n": sum(
            (r.get("first_finish_pre_tools") or []) == ["probe"]
            for r in avail),
        "probe_only_first_finish_samples": [
            r["sample_id"] for r in avail
            if (r.get("first_finish_pre_tools") or []) == ["probe"]],
        "probe_only_first_finish_lc_return_samples_n": sum(
            (r.get("first_finish_pre_tools") or []) == ["probe"]
            and int(r.get("last_check_returns_count") or 0) > 0
            for r in avail),
        "probe_only_first_finish_lc_return_samples": [
            r["sample_id"] for r in avail
            if (r.get("first_finish_pre_tools") or []) == ["probe"]
            and int(r.get("last_check_returns_count") or 0) > 0],
        "probe_only_first_finish_lc_return_rate": rate(
            sum((r.get("first_finish_pre_tools") or []) == ["probe"]
                and int(r.get("last_check_returns_count") or 0) > 0
                for r in avail),
            sum((r.get("first_finish_pre_tools") or []) == ["probe"]
                for r in avail)),
        "first_finish_no_local_lc_return_samples_n": sum(
            "local" in (r.get("first_finish_unmeasured_targets") or [])
            and int(r.get("last_check_returns_count") or 0) > 0
            for r in avail),
        "local_first_direct_finish_n": sum(bool(r.get("local_first_direct_finish")) for r in avail),
        "local_first_direct_finish_samples": [r["sample_id"] for r in avail if r.get("local_first_direct_finish")],
        "active_before_first_formal_samples_n": sum(int(r.get("active_retests_before_first_formal") or 0) > 0 for r in avail),
        "active_before_first_formal_calls_total": sum(int(r.get("active_retests_before_first_formal") or 0) for r in avail),
        "pre_first_formal_calls_total": sum(int(r.get("active_calls_before_first_formal") or 0) for r in avail),
        "pre_first_formal_ge2_samples_n": sum(int(r.get("active_calls_before_first_formal") or 0) >= 2 for r in avail),
        "last_check_returns_samples_n": sum(int(r.get("last_check_returns_count") or 0) > 0 for r in avail),
        "last_check_returns_total": sum(int(r.get("last_check_returns_count") or 0) for r in avail),
        "post_lc_retest_samples_n": sum(int(r.get("post_lc_retest_calls") or 0) > 0 for r in avail),
        "post_lc_retest_calls_total": sum(int(r.get("post_lc_retest_calls") or 0) for r in avail),
        "post_lc_retest_tools": dict(Counter(
            tool for r in avail for tool in (r.get("post_lc_retest_tools") or []))),
        "last_check_return_no_retest_samples": [r["sample_id"] for r in avail if int(r.get("last_check_returns_count") or 0) > 0 and int(r.get("post_lc_retest_calls") or 0) == 0],
        "post_lc_finish_stale_unmeasured_local_n": sum(
            bool(r.get("post_lc_finish_stale_unmeasured_local"))
            for r in avail),
        "post_lc_finish_stale_unmeasured_local_samples": [
            r["sample_id"] for r in avail
            if r.get("post_lc_finish_stale_unmeasured_local")],
        "finish_reason_identical_after_lc_n": sum(
            bool(r.get("finish_reason_identical_after_lc")) for r in avail),
        "finish_reason_identical_after_lc_samples": [
            r["sample_id"] for r in avail
            if r.get("finish_reason_identical_after_lc")],
        "first_formal_definite_overall_without_global_n": sum(bool(r.get("first_formal_definite_overall_without_global")) for r in avail),
        "first_formal_definite_local_without_local_n": sum(bool(r.get("first_formal_definite_local_without_local")) for r in avail),
    })
    ret = [r for r in avail if int(r.get("post_lc_retest_calls") or 0) > 0]
    out["passive_retest_delta"] = {
        "samples_n": len(ret),
        "overall": dict(Counter(r.get("overall_delta_first_to_final") for r in ret)),
        "local": dict(Counter(r.get("local_delta_first_to_final") for r in ret)),
        "improved_overall_samples": [r["sample_id"] for r in ret if r.get("overall_delta_first_to_final") == "improved"],
        "worsened_overall_samples": [r["sample_id"] for r in ret if r.get("overall_delta_first_to_final") == "worsened"],
        "improved_local_samples": [r["sample_id"] for r in ret if r.get("local_delta_first_to_final") == "improved"],
        "worsened_local_samples": [r["sample_id"] for r in ret if r.get("local_delta_first_to_final") == "worsened"],
    }
    act = [r for r in avail if int(r.get("active_retests_before_first_formal") or 0) > 0]
    out["active_retest_outcome"] = {
        "samples_n": len(act),
        "calls_total": sum(int(r.get("active_retests_before_first_formal") or 0) for r in act),
        "final_overall_correct_n": sum(bool(r.get("overall_correct")) for r in act),
        "final_local_correct_n": sum(bool(r.get("local_correct")) for r in act),
        "final_both_correct_n": sum(bool(r.get("both_correct")) for r in act),
        "no_active_final_overall_correct_n": sum(bool(r.get("overall_correct")) for r in avail if int(r.get("active_retests_before_first_formal") or 0) == 0),
        "no_active_n": sum(int(r.get("active_retests_before_first_formal") or 0) == 0 for r in avail),
        "note": ("Active retests happen before the first formal verdict, so no pre-retest formal label exists; no counterfactual accuracy is fabricated. This block reports active-retest sample/call counts and final outcomes; passive retest deltas compare first->final formal verdict."),
    }
    return out


def _aggregate_spatial(rows):
    avail = rows
    n = len(avail)
    trig = [r for r in avail if r.get("spatial_review_triggered")]
    return {
        "n": n,
        "spatial_review_triggered_samples_n": len(trig),
        "spatial_review_triggered_samples": [r["sample_id"] for r in trig],
        "spatial_review_last_check_checks_total": sum(int(r.get("spatial_review_last_check_checks_n") or 0) for r in avail),
        "spatial_review_trigger_codes": dict(Counter(
            code for r in avail for code in (r.get("spatial_review_last_check_codes") or []))),
        "spatial_review_corrected_samples_n": sum(bool(r.get("spatial_review_corrected")) for r in avail),
        "spatial_review_corrected_samples": [r["sample_id"] for r in avail if r.get("spatial_review_corrected")],
        "spatial_final_unresolved_samples_n": sum(bool(r.get("spatial_final_unresolved")) for r in avail),
        "spatial_final_unresolved_samples": [r["sample_id"] for r in avail if r.get("spatial_final_unresolved")],
        "spatial_final_finding_codes": dict(Counter(
            code for r in avail for code in (r.get("spatial_final_findings_codes") or []))),
        "spatial_region_class_counts": dict(Counter(
            cls for r in avail for cls in (r.get("spatial_region_classes") or []))),
        "spatial_requested_low_response_samples_n": sum(bool(r.get("spatial_requested_low_response_present")) for r in avail),
        "spatial_requested_low_response_samples": [r["sample_id"] for r in avail if r.get("spatial_requested_low_response_present")],
        "spatial_final_region_disjoint_from_cited_samples_n": sum(bool(r.get("spatial_final_region_disjoint_from_cited")) for r in avail),
        "spatial_final_region_disjoint_from_cited_samples": [r["sample_id"] for r in avail if r.get("spatial_final_region_disjoint_from_cited")],
        "spatial_semantic_expansion_explained_samples_n": sum(bool(r.get("spatial_semantic_expansion_explained")) for r in avail),
        "spatial_semantic_expansion_explained_samples": [r["sample_id"] for r in avail if r.get("spatial_semantic_expansion_explained")],
        "pim_after_strong_trufor_samples_n": sum(bool(r.get("d_pim_after_strong_trufor")) for r in avail),
        "pim_after_strong_trufor_samples": [r["sample_id"] for r in avail if r.get("d_pim_after_strong_trufor")],
    }


def _aggregate_phase_cost(rows):
    avail = [r for r in rows if (r.get("d_phase_tokens") or {}).get(
        "phase_stats_available")]
    keys = [
        "phase_investigation_input_tokens", "phase_investigation_generated_tokens",
        "phase_verdict_formal_input_tokens", "phase_verdict_formal_generated_tokens",
        "phase_verdict_review_input_tokens", "phase_verdict_review_generated_tokens",
        "phase_verdict_extra_validation_input_tokens",
        "phase_verdict_extra_validation_generated_tokens",
        "phase_verdict_other_input_tokens", "phase_verdict_other_generated_tokens",
    ]
    out = {"available_n": len(avail)}
    for key in keys:
        if not avail:
            out[f"{key}_sum"] = None
            out[f"{key}_mean"] = None
            continue
        vals = [int((r.get("d_phase_tokens") or {}).get(key) or 0)
                for r in avail]
        out[f"{key}_sum"] = sum(vals)
        out[f"{key}_mean"] = round(statistics.mean(vals), 4) if vals else None
    synth_in = [int(r.get("synthesis_input_tokens_155") or 0)
                for r in rows if r.get("synthesis_input_tokens_155") is not None]
    synth_gen = [int(r.get("synthesis_generated_tokens_155") or 0)
                 for r in rows if r.get("synthesis_generated_tokens_155") is not None]
    synth_el = [float(r.get("synthesis_elapsed_s_155") or 0)
                for r in rows if r.get("synthesis_elapsed_s_155") is not None]
    out.update({
        "synthesis_available_n": len(synth_in),
        "synthesis_input_tokens_sum": sum(synth_in) if synth_in else None,
        "synthesis_input_tokens_mean": round(statistics.mean(synth_in), 4) if synth_in else None,
        "synthesis_generated_tokens_sum": sum(synth_gen) if synth_gen else None,
        "synthesis_generated_tokens_mean": round(statistics.mean(synth_gen), 4) if synth_gen else None,
        "synthesis_elapsed_s_sum": round(sum(synth_el), 4) if synth_el else None,
        "synthesis_elapsed_s_mean": round(statistics.mean(synth_el), 4) if synth_el else None,
    })
    out["note"] = ("Per-phase model token counts come from phase_model_stats "
                   "(A main history has no phase_model_stats: N/A); synthesis "
                   "tokens are separate (synthesis_input_tokens / "
                   "synthesis_generated_tokens), available for A/B/C/D. "
                   "investigation_elapsed_s is the combined pre-synthesis "
                   "duration (investigation + formal verdict + review), "
                   "synthesis_elapsed_s is separate; separate formal/review "
                   "elapsed_s are not recorded in the trace format (N/A).")
    return out

def evidence_adoption_155(rows: list[dict]) -> dict:
    """Additional strong-PIM and medium/low-reliability adoption/FP view."""
    strong_pim_total = strong_pim_adopted = 0
    cand_total = strong_any_total = strong_any_adopted = 0
    weak_total = weak_adopted = 0
    weak_adopted_edited_correct = weak_adopted_edited_miss = 0
    weak_adopted_unedited_fp = 0
    weak_adopted_unedited_fp_samples = []
    strong_any_adopted_unedited_fp = 0
    tampered_samples = []
    tampered_without_strong_tf = []
    unedited_fp = []
    unedited_fp_no_strong_tf = []
    for row in rows:
        cands = ((row.get("adoption_14152") or {}).get("candidate_records")
                 or [])
        for cand in cands:
            ps = cand.get("per_source_strength") or {}
            cand_total += 1
            is_strong_any = bool(cand.get("is_strong_candidate"))
            adopted = bool(cand.get("adopted_refined_15151"))
            if is_strong_any:
                strong_any_total += 1
                if adopted:
                    strong_any_adopted += 1
            else:
                weak_total += 1
                if adopted:
                    weak_adopted += 1
                    if row.get("edited"):
                        if row.get("local_manipulation") == "Tampered":
                            weak_adopted_edited_correct += 1
                        else:
                            weak_adopted_edited_miss += 1
                    elif row.get("local_manipulation") == "Tampered":
                        weak_adopted_unedited_fp += 1
                        weak_adopted_unedited_fp_samples.append(
                            row["sample_id"])
            if (is_strong_any and adopted and not row.get("edited")
                    and row.get("local_manipulation") == "Tampered"):
                strong_any_adopted_unedited_fp += 1
            pim_strong = bool(((ps.get("pim") or {}).get(
                "strong_candidate")))
            if pim_strong:
                strong_pim_total += 1
                if adopted:
                    strong_pim_adopted += 1
        strong_tf_adopted = bool(row.get(
            "strong_trufor_adopted_samples_14152"))
        if row.get("local_manipulation") == "Tampered":
            tampered_samples.append(row["sample_id"])
            if not strong_tf_adopted:
                tampered_without_strong_tf.append(row["sample_id"])
        if (not row.get("edited")
                and row.get("local_manipulation") == "Tampered"):
            unedited_fp.append(row["sample_id"])
            if not strong_tf_adopted:
                unedited_fp_no_strong_tf.append(row["sample_id"])
    return {
        "candidate_records_total": cand_total,
        "strong_any_candidates_total": strong_any_total,
        "strong_any_candidates_adopted": strong_any_adopted,
        "strong_any_adoption_rate": rate(strong_any_adopted, strong_any_total),
        "strong_any_adopted_unedited_local_fp_candidates": (
            strong_any_adopted_unedited_fp),
        "weak_non_strong_candidates_total": weak_total,
        "weak_non_strong_candidates_adopted": weak_adopted,
        "weak_non_strong_adoption_rate": rate(weak_adopted, weak_total),
        "weak_non_strong_adopted_edited_correct_candidates": (
            weak_adopted_edited_correct),
        "weak_non_strong_adopted_edited_miss_candidates": (
            weak_adopted_edited_miss),
        "weak_non_strong_adopted_unedited_fp_candidates": (
            weak_adopted_unedited_fp),
        "weak_non_strong_adopted_unedited_fp_samples": sorted(set(
            weak_adopted_unedited_fp_samples)),
        "strong_pim_candidates_total": strong_pim_total,
        "strong_pim_candidates_adopted": strong_pim_adopted,
        "strong_pim_adoption_rate": rate(strong_pim_adopted, strong_pim_total),
        "strong_pim_adopted_samples_n": sum(
            1 for row in rows
            if any(bool((((c.get("per_source_strength") or {}).get("pim") or {}).get("strong_candidate")))
                   and c.get("adopted_refined_15151")
                   for c in ((row.get("adoption_14152") or {}).get(
                       "candidate_records") or []))),
        "tampered_samples_n": len(tampered_samples),
        "tampered_without_strong_trufor_adopted_samples_n": len(
            tampered_without_strong_tf),
        "tampered_without_strong_trufor_adopted_samples": tampered_without_strong_tf,
        "unedited_local_fp_samples_n": len(unedited_fp),
        "unedited_local_fp_without_strong_trufor_adopted_samples_n": len(
            unedited_fp_no_strong_tf),
        "unedited_local_fp_without_strong_trufor_adopted_samples": (
            unedited_fp_no_strong_tf),
        "note": ("Weak/non-strong candidates are those with "
                 "is_strong_candidate=false (medium/low reliability or "
                 "sub-threshold response) that are still spatially cited by "
                 "a final local Tampered conclusion; counts are candidate-level "
                 "and samples lists deduplicated sample_ids. Additional "
                 "Tampered/unedited-FP views without adopted strong TruFor "
                 "remain above."),
    }


def _aggregate_anomalies(rows: list[dict]) -> dict:
    def items(key):
        out = []
        for r in rows:
            v = int(r.get(key) or 0)
            if v > 0:
                out.append({"sample_id": r["sample_id"], "count": v})
        return out
    return {
        "format_retry_samples": items("record_format_retries_14152"),
        "truncated_samples": items("record_truncated_calls_14152"),
        "protocol_violation_samples": items("record_protocol_violations_14152"),
        "duplicate_skipped_samples": items("duplicate_skipped_call_requests_14152"),
        "budget_exhausted_samples": [
            r["sample_id"] for r in rows
            if bool(r.get("session_budget_exhausted_14152"))],
        "forced_conclusion_samples": [
            r["sample_id"] for r in rows
            if int(r.get("forced_conclusion_count_14152") or 0) > 0],
    }


def _aggregate_validation_budget(rows: list[dict]) -> dict:
    avail = [r for r in rows if r.get("d_validation_status") is not None
             or r.get("d_normal_model_turns") is not None]
    normals = [int(r.get("d_normal_model_turns") or 0) for r in avail]
    extras = [int(r.get("d_extra_final_validation_turns") or 0) for r in avail]
    totals = [int(r.get("d_total_model_turns") or 0) for r in avail]
    extra_used = [r for r in avail if r.get("d_extra_final_only_used")]
    downgrade = [r for r in avail if r.get("d_local_downgrade")]
    return {
        "available_n": len(avail),
        "validation_status_counts": dict(Counter(
            str(r.get("d_validation_status")) for r in avail)),
        "validation_corrected_success_n": sum(
            str(r.get("d_validation_status")) == "pass_after_correction"
            for r in avail),
        "validation_failed_n": sum(
            bool(r.get("d_validation_failed")) for r in avail),
        "validation_failed_samples": [
            r["sample_id"] for r in avail if r.get("d_validation_failed")],
        "final_label_conflict_n": sum(
            bool(r.get("final_label_conflict_14152")) for r in avail),
        "validation_trigger_reason_counts": dict(Counter(
            str(r.get("d_validation_trigger_reason")) for r in avail
            if r.get("d_validation_trigger_reason"))),
        "normal_model_turns_total": sum(normals),
        "normal_model_turns_mean": round(statistics.mean(normals), 4) if normals else None,
        "extra_final_validation_turns_total": sum(extras),
        "extra_final_validation_turns_samples_n": sum(x > 0 for x in extras),
        "total_model_turns_total": sum(totals),
        "total_model_turns_mean": round(statistics.mean(totals), 4) if totals else None,
        "extra_final_only_used_n": len(extra_used),
        "extra_final_only_samples": [r["sample_id"] for r in extra_used],
        "extra_final_only_status_counts": dict(Counter(
            str(r.get("d_extra_final_only_status")) for r in extra_used)),
        "extra_final_only_trigger_reason_counts": dict(Counter(
            str(r.get("d_extra_final_only_trigger_reason")) for r in extra_used)),
        "extra_final_only_failure_reason_counts": dict(Counter(
            str(r.get("d_extra_final_only_failure_reason")) for r in extra_used
            if r.get("d_extra_final_only_failure_reason"))),
        "local_downgrade_n": len(downgrade),
        "local_downgrade_samples": [r["sample_id"] for r in downgrade],
        "local_downgrade_classification_counts": dict(Counter(
            str(r.get("d_local_downgrade_classification")) for r in downgrade)),
        "local_downgrade_audit": [
            {"sample_id": r["sample_id"],
             "classification": r.get("d_local_downgrade_classification"),
             "verdict": r.get("verdict"),
             "local_manipulation": r.get("local_manipulation")}
            for r in downgrade],
    }


def expert_call_breakdown(rows: list[dict]) -> dict:
    n = len(rows)
    out = {"n": n}
    total = 0
    for tool in ("probe", "trufor", "pim"):
        calls = sum(int((r.get("executed_order") or []).count(tool))
                    for r in rows)
        samples = sum(tool in (r.get("executed_order") or []) for r in rows)
        total += calls
        out[f"{tool}_calls_total"] = calls
        out[f"{tool}_samples_n"] = samples
        out[f"{tool}_call_rate"] = rate(samples, n)
        out[f"{tool}_calls_mean_per_sample"] = rate(calls, n)
        out[f"{tool}_calls_mean_per_called_sample"] = rate(calls, samples)
    out["all_expert_calls_total"] = total
    out["all_expert_calls_mean"] = rate(total, n)
    return out


def abstention_breakdown(rows: list[dict], expected_ids: list[str]) -> dict:
    """Distinguish active model abstention, validation failure and run failure."""
    by_id = {r["sample_id"]: r for r in rows}
    missing = [sid for sid in expected_ids if sid not in by_id]
    out = {"expected_n": len(expected_ids), "records_n": len(rows),
           "run_failed_samples": missing, "run_failed_n": len(missing)}
    for dim, label_key, kind_key in (
            ("overall", "verdict", "abstention_kind_overall_14152"),
            ("local", "local_manipulation", "abstention_kind_local_14152")):
        uncertain = [r for r in rows if r.get(label_key) == "Uncertain"]
        val_failed = [r for r in uncertain
                      if r.get("verdict_validation_failed_flag_14152")]
        active = [r for r in uncertain
                  if not r.get("verdict_validation_failed_flag_14152")
                  and r.get(kind_key) == "model_active_abstention"]
        system_failed = [r for r in uncertain
                         if not r.get("verdict_validation_failed_flag_14152")
                         and r.get(kind_key) == "system_execution_failure"]
        classified = ({r["sample_id"] for r in val_failed}
                      | {r["sample_id"] for r in active}
                      | {r["sample_id"] for r in system_failed})
        other = [r for r in uncertain
                 if r["sample_id"] not in classified]
        out[dim] = {
            "abstain_total": len(uncertain),
            "abstain_denominator_n": len(expected_ids),
            "abstain_rate_all_expected": rate(len(uncertain), len(expected_ids)),
            "active_model_abstention_n": len(active),
            "active_model_abstention_samples": [r["sample_id"] for r in active],
            "validation_failure_abstention_n": len(val_failed),
            "validation_failure_abstention_samples": [
                r["sample_id"] for r in val_failed],
            "system_execution_failure_abstention_n": len(system_failed),
            "system_execution_failure_abstention_samples": [
                r["sample_id"] for r in system_failed],
            "other_abstention_n": len(other),
            "run_failed_n_not_in_records": len(missing),
            "abstention_kind_distribution": dict(Counter(
                str(r.get(kind_key)) for r in uncertain)),
            "abstention_reason_distribution": dict(Counter(
                str(r.get(f"abstention_reason_{dim}_14152")) for r in uncertain)),
        }
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--allow-partial", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    COMBINED.mkdir(parents=True, exist_ok=True)
    data = load_data()
    cov = data["coverage"]
    if not args.allow_partial and (
            cov["n_d"] != 60 or cov["missing_d"] or cov["extra_d"]):
        print("COVERAGE ERROR", cov)
        return 2
    rows = build_rows(data)
    ids60 = data["ids60"]
    s16 = {x["sample_id"] for x in load_json(
        ROOT / "sft_data/deep_dual_investigation_14151_20261219/samples_16.json")["samples"]}
    old16_ids = [sid for sid in ids60 if sid in s16]
    rest44_ids = [sid for sid in ids60 if sid not in s16]
    rep_manifest_path = EXP / "samples_representative.json"
    rep_ids = ([x["sample_id"] for x in load_json(rep_manifest_path)["samples"]]
               if rep_manifest_path.exists() else [])
    rep_ids = [sid for sid in ids60 if sid in set(rep_ids)]
    rem28_ids = [sid for sid in ids60 if sid not in set(rep_ids)]
    strata = {"full60": ids60, "representative32": rep_ids,
              "remaining28": rem28_ids, "old16": old16_ids,
              "rest44": rest44_ids}
    maps = {arm: _rows_by_id(rows[arm]) for arm in "ABCD"}
    # Provenance (D prompt/artifacts + runs)
    d_art_mismatch = []
    for rec in data["d_records"]:
        arts = ((rec.get("phase_protocol") or {}).get("prompt_artifacts") or {})
        for key, exp in EXPECTED_D_ARTIFACTS.items():
            got = (arts.get(key) or {}).get("sha16")
            if got != exp:
                d_art_mismatch.append({"sample_id": rec.get("sample_id"),
                                       "key": key, "expected": exp, "got": got})
    d_run_summaries = {}
    for rd in D_RUN_DIRS:
        sp = rd / "run_summary.json"
        if sp.exists():
            key = (str(rd.relative_to(ROOT))
                   if str(rd).startswith(str(ROOT)) else str(rd))
            d_run_summaries[key] = load_json(sp)
    provenance = {
        "git_commit_after_analysis": a52.sha16("") if False else None,
        "coverage": cov,
        "d_expected_prompt_artifacts": EXPECTED_D_ARTIFACTS,
        "d_artifact_mismatch_n": len(d_art_mismatch),
        "d_artifact_mismatches": d_art_mismatch[:20],
        "d_run_summaries": d_run_summaries,
        "d_records_60": [
            str(rd.relative_to(ROOT)) if str(rd).startswith(str(ROOT)) else str(rd)
            for rd in D_RUN_DIRS],
    }
    # Summary metrics per arm and stratum
    summary = {arm: {} for arm in "ABCD"}
    detail_arm = {arm: {} for arm in "ABCD"}
    for arm in "ABCD":
        for stratum, sids in strata.items():
            sub = [maps[arm][sid] for sid in sids if sid in maps[arm]]
            if not sub:
                continue
            dm = a52.detection_metrics(sub)
            bm = a52.basic_behavior_metrics(sub)
            am = a52.autonomy_metrics_14152(sub, "A" if arm == "A" else "C")
            cm = a52.stability_cost_metrics(sub, arm)
            adp = a52.adoption_summary(sub, arm)
            adp_view = {k: v for k, v in adp.items() if k != "details"}
            summary[arm][stratum] = {
                "n": len(sub), "detection": dm, "basic_behavior": bm,
                "autonomy": am, "stability_cost": cm,
                "adoption": adp_view,
                "abstention_breakdown": abstention_breakdown(sub, sids),
                "expert_breakdown": expert_call_breakdown(sub),
                "anomalies": _aggregate_anomalies(sub),
            }
            if arm in ("B", "C", "D"):
                summary[arm][stratum]["stop_semantics"] = _aggregate_stop(sub)
            summary[arm][stratum]["evidence_adoption_155"] = (
                evidence_adoption_155(sub))
            summary[arm][stratum]["phase_cost"] = _aggregate_phase_cost(sub)
            if arm == "D":
                summary[arm][stratum]["spatial"] = _aggregate_spatial(sub)
                summary[arm][stratum]["validation_budget"] = (
                    _aggregate_validation_budget(sub))
    # Group breakdown
    by_dataset = {}
    for arm in "ABCD":
        by_dataset[arm] = {}
        for ds in sorted({s.get("dataset") for s in data["samples60"]}):
            sub = [r for r in rows[arm] if r.get("dataset") == ds]
            if sub:
                by_dataset[arm][ds] = {
                    "n": len(sub), "detection": a52.detection_metrics(sub)}
    by_label = {}
    by_local = {}
    for arm in "ABCD":
        by_label[arm] = {}
        by_local[arm] = {}
        for lab in ("Real", "Fake"):
            sub = [r for r in rows[arm] if r.get("label") == lab]
            by_label[arm][lab] = {"n": len(sub),
                                  "detection": a52.detection_metrics(sub)}
        for lt in ("Tampered", "Not tampered"):
            sub = [r for r in rows[arm] if r.get("local_truth") == lt]
            by_local[arm][lt] = {"n": len(sub),
                                 "detection": a52.detection_metrics(sub)}
    # Transitions/pairs
    transitions = {}
    paired = {}
    for label, la in (("A_to_D", "A"), ("B_to_D", "B"), ("C_to_D", "C")):
        transitions[label] = {}
        paired[label] = {}
        for stratum, sids in strata.items():
            sids_common = [sid for sid in sids
                           if sid in maps[la] and sid in maps["D"]]
            transitions[label][stratum] = a52.transition_summary(
                maps[la], maps["D"], sids_common)
            paired[label][stratum] = a52.mcnemar_pair(
                maps[la], maps["D"], sids_common)
    # Adopt strong/low reliability metrics from summary already.
    # FP8 changes
    fp8_ids = []
    fp8_cards = {}
    fp8_path = OFFLINE153 / "fp8_analysis.json"
    if fp8_path.exists():
        fp8_cards = load_json(fp8_path)
        fp8_ids = list(fp8_cards.keys())
    fp8_changes = []
    for sid in fp8_ids:
        sample = data["smap"][sid]
        item = {"sample_id": sid, "dataset": sample.get("dataset"),
                "group": sample.get("group"), "label": sample.get("label"),
                "local_truth": sample.get("local_manipulation")}
        for arm in "ABCD":
            r = maps[arm].get(sid)
            item[f"{arm}_verdict"] = r.get("verdict") if r else None
            item[f"{arm}_local"] = r.get("local_manipulation") if r else None
            item[f"{arm}_overall_correct"] = r.get("overall_correct") if r else None
            item[f"{arm}_local_correct"] = r.get("local_correct") if r else None
        item["C_to_D_local_change"] = (
            f"{item['C_verdict']}/{item['C_local']}->"
            f"{item['D_verdict']}/{item['D_local']}")
        fp8_changes.append(item)
    # New FP / new misses relative C and truth
    d_ids_present = set(maps["D"])
    d_fp = [r["sample_id"] for r in rows["D"]
            if not r.get("edited") and r.get("local_manipulation") == "Tampered"]
    c_fp = [r["sample_id"] for r in rows["C"]
            if r["sample_id"] in d_ids_present
            and not r.get("edited") and r.get("local_manipulation") == "Tampered"]
    d_fn = [r["sample_id"] for r in rows["D"]
            if r.get("edited") and r.get("local_manipulation") == "Not tampered"]
    c_fn = [r["sample_id"] for r in rows["C"]
            if r["sample_id"] in d_ids_present
            and r.get("edited") and r.get("local_manipulation") == "Not tampered"]
    d_unc = [r["sample_id"] for r in rows["D"]
             if r.get("edited") and r.get("local_manipulation") == "Uncertain"]
    c_unc = [r["sample_id"] for r in rows["C"]
             if r["sample_id"] in d_ids_present
             and r.get("edited") and r.get("local_manipulation") == "Uncertain"]
    d_not_detected = [r["sample_id"] for r in rows["D"]
                      if r.get("edited") and r.get("local_manipulation") != "Tampered"]
    c_not_detected = [r["sample_id"] for r in rows["C"]
                      if r["sample_id"] in d_ids_present
                      and r.get("edited") and r.get("local_manipulation") != "Tampered"]
    fp_change = {
        "C_local_fp_samples": c_fp, "D_local_fp_samples": d_fp,
        "resolved_C_fp": sorted(set(c_fp) - set(d_fp)),
        "new_D_fp": sorted(set(d_fp) - set(c_fp)),
        "C_edited_not_tampered_samples": c_fn,
        "D_edited_not_tampered_samples": d_fn,
        "resolved_C_miss": sorted(set(c_fn) - set(d_fn)),
        "new_D_miss": sorted(set(d_fn) - set(c_fn)),
        "C_edited_abstain_samples": c_unc,
        "D_edited_abstain_samples": d_unc,
        "resolved_C_abstain_to_tampered": sorted(set(c_unc) - set(d_unc)),
        "new_D_abstain_from_tampered": sorted(set(d_unc) - set(c_unc)),
        "C_edited_not_detected_incl_abstain_samples": c_not_detected,
        "D_edited_not_detected_incl_abstain_samples": d_not_detected,
    }
    # Three-image §14.154 comparison
    exp154 = ROOT / "sft_data/deep_dual_investigation_14154_20261219/runs/three/records.json"
    three_ids = [
        "columbia__canong3_kodakdcs330_sub_13__edited",
        "columbia__canong3_kodakdcs330_sub_18__edited",
        "eb_gen_016_letter_style_real__edited",
    ]
    three_cmp = {}
    if exp154.exists():
        r154 = {r["sample_id"]: r for r in load_json(exp154)}
        for sid in three_ids:
            r = r154.get(sid)
            d = data["d_map"].get(sid)
            if not r or not d:
                continue
            three_cmp[sid] = {
                "154": {"verdict": r.get("verdict"),
                        "local": r.get("local_manipulation"),
                        "turns": r.get("model_turns"),
                        "experts": r.get("expert_calls"),
                        "order": r.get("executed_order"),
                        "validation_status": (r.get("verdict_validation") or {}).get("status"),
                        "synthesis_status": r.get("synthesis_status"),
                        "first_tool": r.get("first_tool"),
                        "last_check_returns": r.get("phase_last_check_returns_to_investigation"),
                        "post_lc_retests": r.get("phase_post_last_check_retests"),
                        "spatial_review_codes": [],
                        "first_finish_reason_excerpt": ((r.get("finish_investigation") or [{}])[0].get("reason") or "")[:400]},
                "155": {"verdict": d.get("verdict"),
                        "local": d.get("local_manipulation"),
                        "turns": d.get("model_turns"),
                        "experts": d.get("expert_calls"),
                        "order": d.get("executed_order"),
                        "validation_status": (d.get("verdict_validation") or {}).get("status"),
                        "synthesis_status": d.get("synthesis_status"),
                        "first_tool": d.get("first_tool"),
                        "last_check_returns": d.get("phase_last_check_returns_to_investigation"),
                        "post_lc_retests": d.get("phase_post_last_check_retests"),
                        "spatial_review_codes": [c.get("codes") for c in (d.get("last_check_checks") or []) if c.get("kind") == "spatial_citation"],
                        "first_finish_reason_excerpt": ((d.get("finish_investigation") or [{}])[0].get("reason") or "")[:400]},
            }
    # Key cases
    key_ids = list(dict.fromkeys([
        "genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95",
        "genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95",
        "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95",
        "mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95",
        "eb_gen_081_ostrich__original", "eb_gen_026_bird__original",
        "eb_gen_016_letter_style_real__original",
        "eb_gen_026_bird__edited", "eb_gen_016_letter_style_real__edited",
        "autosplice__44747__edited", "autosplice__41587__edited",
        "autosplice__67476__edited", "autosplice__63067__edited",
        "columbia__canong3_kodakdcs330_sub_04__edited",
        "columbia__canonxt_kodakdcs330_sub_11__edited",
        "columbia__canong3_kodakdcs330_sub_13__edited",
        "columbia__canong3_kodakdcs330_sub_18__edited",
        "mnw__Real__DIV2K_valid_HR__0824__q95",
        "genimage__Midjourney__303_midjourney_198__q95",
        "genimage__Wukong__425_wukong_image188__q95",
        "genimage__ADM__161_adm_85__q95", "autosplice__44747__authentic",
    ]))
    key_cases = {}
    for sid in key_ids:
        if sid not in maps["D"]:
            continue
        sample = data["smap"][sid]
        item = {"sample_id": sid, "dataset": sample.get("dataset"),
                "group": sample.get("group"), "label": sample.get("label"),
                "local_truth": sample.get("local_manipulation")}
        for arm in "ABCD":
            r = maps[arm].get(sid)
            if r:
                item[arm] = {
                    "verdict": r.get("verdict"),
                    "local": r.get("local_manipulation"),
                    "turns": r.get("model_turns"),
                    "experts": r.get("expert_calls"),
                    "order": r.get("executed_order"),
                    "first_tool": r.get("first_tool"),
                    "iou_bbox": r.get("iou_bbox"),
                    "iou_pixel": r.get("iou_pixel"),
                    "overall_correct": r.get("overall_correct"),
                    "local_correct": r.get("local_correct"),
                }
        d = maps["D"][sid]
        item["D_detail"] = {
            "first_finish_reason": d.get("first_finish_reason_excerpt"),
            "first_finish_pre_calls": d.get("first_finish_pre_call_count"),
            "first_finish_global_status": d.get("first_finish_global_status"),
            "first_finish_local_status": d.get("first_finish_local_status"),
            "first_finish_both_targets": d.get("first_finish_mentions_both_targets"),
            "last_check_returns": d.get("last_check_returns_count"),
            "post_lc_retests": d.get("post_lc_retest_calls"),
            "spatial_triggered": d.get("spatial_review_triggered"),
            "spatial_trigger_codes": d.get("spatial_review_last_check_codes"),
            "spatial_corrected": d.get("spatial_review_corrected"),
            "spatial_final_codes": d.get("spatial_final_findings_codes"),
            "spatial_region_classes": d.get("spatial_region_classes"),
            "validation_status": d.get("d_validation_status"),
            "synthesis_status": d.get("d_synthesis_status"),
        }
        key_cases[sid] = item
    # Write files
    write_json(OUT / "summary.json", {
        "schema": "deep_dual_analysis_155/1",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "provenance": provenance,
        "summary": summary,
        "detail_arm": detail_arm,
        "by_dataset": by_dataset,
        "by_label": by_label,
        "by_local": by_local,
        "transitions": transitions,
        "paired_tests": paired,
        "fp8_changes": fp8_changes,
        "fp_change": fp_change,
        "three_image_154_vs_155": three_cmp,
        "key_cases": key_cases,
    })
    # combined 60 records
    write_json(COMBINED / "records_60.json", data["d_records"])
    (COMBINED / "records_60.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False)
                  for r in data["d_records"]) + "\n", encoding="utf-8")
    (COMBINED / "samples_60.json").write_text(
        json.dumps(load_json(S60), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    rep_manifest = EXP / "samples_representative.json"
    rep_ids = ({x["sample_id"] for x in load_json(rep_manifest)["samples"]}
               if rep_manifest.exists() else set())
    trace_index = [{
        "sample_id": sid,
        "source": ("representative" if sid in rep_ids else "remaining"),
        "trace_path": data["d_map"][sid].get("trace_path"),
        "exists": _trace(data["d_map"][sid]).get("id") is not None,
    } for sid in ids60 if sid in data["d_map"]]
    write_json(COMBINED / "trace_index.json", trace_index)
    # per-image 60 four-arm
    per_image = []
    for sid in ids60:
        sample = data["smap"][sid]
        item = {"sample_id": sid, "dataset": sample.get("dataset"),
                "group": sample.get("group"), "class": sample.get("class"),
                "label": sample.get("label"),
                "local_truth": sample.get("local_manipulation")}
        for arm in "ABCD":
            r = maps[arm].get(sid)
            if not r:
                continue
            item[f"{arm}_verdict"] = r.get("verdict")
            item[f"{arm}_local"] = r.get("local_manipulation")
            item[f"{arm}_overall_correct"] = r.get("overall_correct")
            item[f"{arm}_local_correct"] = r.get("local_correct")
            item[f"{arm}_both_correct"] = r.get("both_correct")
            item[f"{arm}_iou_bbox"] = r.get("iou_bbox")
            item[f"{arm}_iou_pixel"] = r.get("iou_pixel")
            item[f"{arm}_first_tool"] = r.get("first_tool")
            item[f"{arm}_expert_calls"] = r.get("expert_calls")
            item[f"{arm}_model_turns"] = r.get("model_turns")
            if arm == "D":
                item["D_spatial_triggered"] = r.get("spatial_review_triggered")
                item["D_spatial_codes"] = r.get("spatial_review_last_check_codes")
                item["D_spatial_corrected"] = r.get("spatial_review_corrected")
                item["D_spatial_region_classes"] = r.get("spatial_region_classes")
                item["D_first_finish_both_targets"] = r.get("first_finish_mentions_both_targets")
                item["D_first_finish_local_status"] = r.get("first_finish_local_status")
                item["D_validation_status"] = r.get("d_validation_status")
                item["D_synthesis_status"] = r.get("d_synthesis_status")
        per_image.append(item)
    write_json(OUT / "per_image_60_four_arm.json", per_image)
    write_csv(OUT / "per_image_60_four_arm.csv", per_image)
    # spatial rows CSV
    spatial_rows = []
    for r in rows["D"]:
        spatial_rows.append({
            "sample_id": r["sample_id"], "dataset": r.get("dataset"),
            "label": r.get("label"), "local_truth": r.get("local_truth"),
            "verdict": r.get("verdict"),
            "local_manipulation": r.get("local_manipulation"),
            "first_tool": r.get("first_tool"),
            "executed_order": r.get("executed_order"),
            "spatial_review_triggered": r.get("spatial_review_triggered"),
            "spatial_review_last_check_codes": r.get("spatial_review_last_check_codes"),
            "spatial_review_corrected": r.get("spatial_review_corrected"),
            "spatial_final_unresolved": r.get("spatial_final_unresolved"),
            "spatial_final_findings_codes": r.get("spatial_final_findings_codes"),
            "spatial_region_classes": r.get("spatial_region_classes"),
            "spatial_requested_low_response_present": r.get("spatial_requested_low_response_present"),
            "spatial_final_region_disjoint_from_cited": r.get("spatial_final_region_disjoint_from_cited"),
            "spatial_semantic_expansion_explained": r.get("spatial_semantic_expansion_explained"),
            "spatial_evidence_check_status": r.get("spatial_evidence_check_status"),
            "spatial_structured_check_status": r.get("spatial_structured_check_status"),
        })
    write_json(OUT / "spatial_citations.json", spatial_rows)
    write_csv(OUT / "spatial_citations.csv", spatial_rows)
    # finish semantics rows CSV
    finish_rows = []
    for arm in "BCD":
        for r in rows[arm]:
            if not r.get("phase_protocol_available"):
                continue
            finish_rows.append({
                "arm": arm, "sample_id": r["sample_id"],
                "dataset": r.get("dataset"), "label": r.get("label"),
                "local_truth": r.get("local_truth"),
                "first_tool": r.get("first_tool"),
                "verdict": r.get("verdict"),
                "local_manipulation": r.get("local_manipulation"),
                "first_finish_pre_call_count": r.get("first_finish_pre_call_count"),
                "first_finish_pre_tools": r.get("first_finish_pre_tools"),
                "first_finish_global_status": r.get("first_finish_global_status"),
                "first_finish_local_status": r.get("first_finish_local_status"),
                "first_finish_measured_only_global": r.get("first_finish_measured_only_global"),
                "first_finish_measured_only_local": r.get("first_finish_measured_only_local"),
                "first_finish_measured_both": r.get("first_finish_measured_both"),
                "first_finish_mentions_both_targets": r.get("first_finish_mentions_both_targets"),
                "first_finish_mentions_sufficient": r.get("first_finish_mentions_sufficient"),
                "first_finish_mentions_ambiguous": r.get("first_finish_mentions_ambiguous"),
                "first_finish_mentions_unmeasured": r.get("first_finish_mentions_unmeasured"),
                "first_finish_mentions_unavailable": r.get("first_finish_mentions_unavailable"),
                "first_finish_forbidden_unmeasured_local": r.get("first_finish_forbidden_unmeasured_local_as_no_edit"),
                "probe_first_proactive_local": r.get("probe_first_proactive_local"),
                "local_first_direct_finish": r.get("local_first_direct_finish"),
                "active_retests_before_first_formal": r.get("active_retests_before_first_formal"),
                "last_check_returns": r.get("last_check_returns_count"),
                "post_lc_retest_calls": r.get("post_lc_retest_calls"),
                "first_o_outcome": r.get("first_o_outcome"),
                "final_o_outcome": r.get("final_o_outcome"),
                "first_l_outcome": r.get("first_l_outcome"),
                "final_l_outcome": r.get("final_l_outcome"),
                "first_finish_reason_excerpt": r.get("first_finish_reason_excerpt"),
            })
    write_csv(OUT / "finish_semantics.csv", finish_rows)
    write_json(OUT / "fp8_changes.json", {
        "fp8_changes": fp8_changes, "fp_change": fp_change})
    write_csv(OUT / "fp8_changes.csv", fp8_changes)
    write_json(OUT / "key_cases.json", key_cases)
    write_json(OUT / "three_image_154_vs_155.json", three_cmp)
    write_json(OUT / "provenance.json", provenance)
    print(json.dumps({
        "coverage": cov,
        "full60": {arm: {
            "overall_correct": summary[arm]["full60"]["detection"]["overall_correct"],
            "local_correct": summary[arm]["full60"]["detection"]["local_correct"],
            "both_correct": summary[arm]["full60"]["detection"]["both_correct"],
            "overall_abstain": summary[arm]["full60"]["detection"]["overall_abstain"],
            "edited_tampered": summary[arm]["full60"]["detection"]["edited_tampered_detected"],
            "unedited_fp": summary[arm]["full60"]["detection"]["unedited_local_fp"],
            "local_abstain": summary[arm]["full60"]["detection"]["local_abstain"],
            "iou_bbox": summary[arm]["full60"]["detection"]["iou_bbox_mean_edited"],
            "iou_pixel": summary[arm]["full60"]["detection"]["iou_pixel_mean_edited"],
            "synthesis_completed": summary[arm]["full60"]["detection"]["synthesis_completed_n"],
            "validation_failed": summary[arm]["full60"]["detection"]["verdict_validation_failed_n"],
        } for arm in "ABCD"},
        "D_stop": summary["D"]["full60"].get("stop_semantics"),
        "D_spatial": summary["D"]["full60"].get("spatial"),
        "fp_change": fp_change,
        "written": str(OUT),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
