#!/usr/bin/env python3
"""§14.199.7 Stage 6: full analysis of A1/A3/B0B2 on standardized eval260.

Reads local records/traces/Maps from the completed runs and writes compact
analysis JSON/CSV tables under sft_data/eval260_version_selection_14199_7/analysis.
No model/expert/GPU execution; no strategy/threshold changes.
"""
from __future__ import annotations

import collections
import csv
import glob
import hashlib
import json
import math
import os
import random
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image

FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
DATA = Path("/root/autodl-tmp/innovation_project/dataset/eval260_standardized")
EXP = FIX / "sft_data/eval260_version_selection_14199_7"
OUT = EXP / "analysis"
sys.path.insert(0, str(FIX))
sys.path.insert(0, str(FIX / "scripts"))
from eval200_14142_common import mask_data, regions_iou, map_metrics, bbox_iou  # noqa: E402
from utils.eval_metrics import (  # noqa: E402
    SYSTEM_FAILURE, project_prediction, final_status_from_record,
)

CANON_GROUPS = ("A1", "A3", "B0B2")
DISPLAY_GROUPS = ("A1", "A3", "B0", "B2")
ALIAS = {"A1": "A1", "A3": "A3", "B0": "B0B2", "B2": "B0B2"}
GROUP_DIR = {"A1": "fast/A1", "A3": "fast/A3", "B0B2": "deep/B0B2"}
GROUP_MODE = {"A1": "fast", "A3": "fast", "B0B2": "deep"}
GROUP_PROMPT = {"A1": "eca8554513fb3487", "A3": "de043e128315ba4f",
                "B0B2": "21814714f746a70f"}
CONTENT_CLASS = {
    "GenImage": "natural", "MNW": "natural", "AutoSplice": "natural",
    "Columbia": "natural", "EditBench": "natural", "FakeFlickr": "natural",
    "COVERAGE": "natural", "CORD": "document", "OpenForensics": "face",
    "FFHQ-FM-GAN": "face", "FFHQ-FM-Diffusion": "face",
    "DocTamper": "document", "AIForge-Doc-v2": "document",
}


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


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


def wcsv(path, rows, fields=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(rows[0].keys()) if rows else []
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fields})


def r4(v):
    return round(float(v), 4) if isinstance(v, (int, float)) else None


def rate(a, b):
    return round(a / b, 4) if b else None


def _int(v):
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, (int, float)):
        return int(v)
    if isinstance(v, (list, dict)):
        return len(v)
    return 0


def pct(vals, q):
    vals = sorted(float(v) for v in vals if isinstance(v, (int, float)))
    if not vals:
        return None
    k = q * (len(vals) - 1)
    lo, hi = int(math.floor(k)), int(math.ceil(k))
    if lo == hi:
        return round(vals[lo], 3)
    return round(vals[lo] + (vals[hi] - vals[lo]) * (k - lo), 3)


def mean(vals):
    vals = [float(v) for v in vals if isinstance(v, (int, float))]
    return round(sum(vals) / len(vals), 3) if vals else None


def mask_category(mask_kind):
    if not mask_kind:
        return None
    if mask_kind == "request":
        return "request_region"
    if mask_kind == "edit_rectangle":
        return "rectangle"
    return "true_edit_mask"


def derive_methods(t):
    ds = str(t.get("dataset") or "")
    g = t.get("group")
    notes = str(t.get("notes") or "")
    gen, edit = "unknown", "none"
    if g == "R":
        gen = "real"
    elif ds == "GenImage":
        gen = notes or "unknown"
    elif ds == "MNW":
        gen = notes or "unknown"
    elif ds == "FakeFlickr":
        if g == "G":
            gen = notes or "unknown"
        elif g == "E":
            parts = [x.strip() for x in notes.split("/")]
            gen = parts[0] if parts else "unknown"
            edit = parts[1] if len(parts) > 1 else "unknown"
        elif g == "T":
            parts = [x.strip() for x in notes.split("/")]
            gen = "real"
            edit = parts[-1] if parts else "unknown"
    elif ds == "EditBench":
        if g == "G":
            gen = "EditBench_generated"
        elif g == "E":
            gen = "EditBench_generated_base"
            edit = "EditBench_request_edit"
        else:
            gen = "real"
    elif g == "T":
        gen = "real"
        edit = {
            "AIForge-Doc-v2": "document_edit",
            "AutoSplice": "splicing",
            "COVERAGE": f"copy_move{(':' + notes) if notes else ''}",
            "Columbia": "splicing_camera2",
            "DocTamper": "document_text_tamper",
            "FFHQ-FM-GAN": "face_attribute_edit",
            "FFHQ-FM-Diffusion": "face_diffusion_edit",
            "OpenForensics": "face_forgery",
        }.get(ds, "edit_unknown")
    elif g == "G":
        if ds == "EditBench":
            gen = "EditBench_generated"
        elif ds == "FakeFlickr":
            gen = notes or "unknown"
    return gen, edit


def load_sample_map():
    payload = jload(EXP / "manifests/offline_truth_14199_7.json")
    truth = payload["truth"]
    smap = {}
    for sid, t in truth.items():
        mask_rel = t.get("mask")
        sample = {
            **t,
            "sample_id": sid,
            "path": t.get("image_path") or str(DATA / "images" / f"{sid}.jpg"),
            "mask_path": str(DATA / mask_rel) if mask_rel else None,
            "label": t.get("label"),
            "local_manipulation": t.get("local"),
            "truth_overall": t.get("label"),
            "truth_local": t.get("local"),
            "content_class": CONTENT_CLASS.get(str(t.get("dataset")), "unknown"),
            "mask_category": mask_category(t.get("mask_kind")),
            "generation_method": derive_methods(t)[0],
            "edit_method": derive_methods(t)[1],
        }
        sample["score_primary_bool"] = sample.get("score_primary") is True
        smap[sid] = sample
    return smap


def load_group_records(group: str) -> dict:
    out = {}
    for b in range(1, 14):
        d = EXP / GROUP_DIR[group] / f"eval260_batch{b:02d}"
        p = d / "records.json"
        if not p.exists():
            # fallback jsonl if partial
            p2 = d / "records.jsonl"
            if p2.exists():
                rows = [json.loads(x) for x in p2.read_text(
                    encoding="utf-8").splitlines() if x.strip()]
            else:
                rows = []
        else:
            data = jload(p, [])
            rows = data if isinstance(data, list) else data.get("records", [])
        for r in rows:
            if isinstance(r, dict) and r.get("sample_id"):
                r = dict(r)
                r["_batch_dir"] = str(d)
                out[str(r["sample_id"])] = r
    return out


def resolve_trace_path(rec):
    tp = str(rec.get("trace_path") or "")
    if not tp:
        return None
    p = Path(tp)
    if not p.is_absolute():
        p = FIX / p
    return p


def _bg01_check(trace, sample_id, group):
    conv = trace.get("conversations") or []
    model_turns = expert_calls = 0
    notes = []
    import re
    rx = re.compile(
        r"剩余预算：专家调用 (\d+)/(\d+)，模型轮次 (\d+)/(\d+)"
        r"（预算(未耗尽|已耗尽)）；动作权限：([^。]+)。")
    for idx, turn in enumerate(conv):
        if not isinstance(turn, dict):
            continue
        if turn.get("from") in ("gpt", "assistant"):
            model_turns += 1
            continue
        if turn.get("from") != "user":
            continue
        val = str(turn.get("value") or "")
        parsed = None
        if val.lstrip().startswith("{"):
            try:
                parsed = json.loads(val)
            except Exception:  # noqa: BLE001
                parsed = None
        if (isinstance(parsed, dict) and parsed.get("evidence_id")
                and parsed.get("expert")):
            expert_calls += 1
            continue
        if "当前阶段/权限" not in val or "剩余预算：" not in val:
            continue
        m = rx.search(val)
        if not m:
            continue
        vis_exp_rem, vis_exp_lim, vis_turn_rem, vis_turn_lim = (
            int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)))
        vis_budget, vis_action = m.group(5), m.group(6)
        actual_exp_rem = max(0, 5 - expert_calls)
        actual_turn_rem = max(0, 6 - model_turns)
        actual_budget = "已耗尽" if (actual_exp_rem <= 0 or actual_turn_rem <= 0) else "未耗尽"
        stale = []
        if vis_exp_rem != actual_exp_rem:
            stale.append("expert_calls_remaining")
        if vis_turn_rem != actual_turn_rem:
            stale.append("model_turns_remaining")
        if vis_budget != actual_budget:
            stale.append("budget_label")
        if actual_budget == "已耗尽" and "不可调用工具" not in vis_action:
            stale.append("exhausted_action")
        notes.append({
            "sample_id": sample_id, "group": group,
            "conversation_index": idx, "model_turns": model_turns,
            "expert_calls": expert_calls,
            "visible": [vis_exp_rem, vis_exp_lim, vis_turn_rem,
                        vis_turn_lim, vis_budget, vis_action],
            "actual": [actual_exp_rem, 5, actual_turn_rem, 6,
                       actual_budget, None],
            "stale_fields": ";".join(stale), "stale": bool(stale),
        })
    return notes


def extract_features(canon: str, sid: str, rec: dict, sample: dict,
                     mask_cache: dict, pim_stage1: dict | None = None) -> tuple[dict, list]:
    mode = GROUP_MODE[canon]
    trace_path = resolve_trace_path(rec)
    trace = jload(trace_path, {}) if trace_path and trace_path.exists() else {}
    meta = trace.get("metadata") or {}
    proj = project_prediction(rec, trace)
    st = proj.get("final_status") or {}
    fv = trace.get("final_verdict") if isinstance(trace.get("final_verdict"), dict) else {}
    if not fv:
        fv = rec.get("final_verdict") if isinstance(rec.get("final_verdict"), dict) else {}
    vv = fv.get("verdict_validation") if isinstance(
        fv.get("verdict_validation"), dict) else rec.get("verdict_validation") or {}
    ta = (vv.get("turn_accounting") if isinstance(vv.get("turn_accounting"), dict)
          else fv.get("turn_accounting") or rec.get("turn_accounting") or {})
    ef = vv.get("extra_final_only") if isinstance(vv.get("extra_final_only"), dict) else {}
    events = meta.get("investigation_events") or rec.get("investigation_events") or []
    req_events = [e for e in events if isinstance(e, dict)
                  and e.get("kind") == "expert_request"]
    executed = [e for e in req_events
                if e.get("request_status", "executed") == "executed"
                and e.get("executed", True) is not False]
    triggers = collections.Counter(str(e.get("trigger") or "unknown")
                                   for e in executed)
    trig_by_tool = collections.defaultdict(collections.Counter)
    tools_actual = []
    for e in executed:
        tool = str(e.get("tool") or "")
        tools_actual.append(tool)
        trig_by_tool[tool][str(e.get("trigger") or "unknown")] += 1
    fva = meta.get("first_verdict_attempt") or rec.get("first_verdict_attempt") or {}
    fva_turn = fva.get("turn") if isinstance(fva, dict) else None
    proactive_pre = [e for e in executed
                     if str(e.get("trigger")) == "proactive_investigation"
                     and (not isinstance(fva_turn, (int, float))
                          or (isinstance(e.get("turn"), (int, float))
                              and e["turn"] <= fva_turn))]
    last_checks = rec.get("last_check_checks")
    if not isinstance(last_checks, list):
        last_checks = meta.get("last_check_checks") or []
    # Feedback kinds
    fb_kinds = collections.Counter()
    fb_roles = collections.Counter()
    correction_kinds = collections.Counter()
    for e in events:
        if isinstance(e, dict) and e.get("kind") == "feedback":
            k = str(e.get("feedback_kind") or e.get("kind"))
            fb_kinds[k] += 1
            role = str(e.get("feedback_role") or "")
            if role:
                fb_roles[role] += 1
            if role == "correction" or k in (
                    "evidence_check_feedback", "validation_feedback",
                    "format_correction_feedback"):
                correction_kinds[k] += 1
    correction_events = sum(correction_kinds.values())
    # Evidence / candidates / PIM / strong evidence
    ev_audit = rec.get("evidence_audit")
    if not isinstance(ev_audit, dict):
        ev_audit = meta.get("evidence_audit") or {}
    cands = ev_audit.get("candidates") if isinstance(ev_audit, dict) else []
    if not isinstance(cands, list):
        cands = []
    mask_obj = mask_cache.get(sid)
    strong_rows = []
    for c in cands:
        if not isinstance(c, dict):
            continue
        bbox = c.get("bbox_normalized_1000") or c.get("bbox") or []
        if isinstance(bbox, list) and len(bbox) == 4:
            reg = [{"bbox": bbox}]
            iou = regions_iou(reg, mask_obj) if mask_obj is not None else {
                "iou_bbox": 0.0, "iou_mask": 0.0, "hit": False}
            hit = bool(iou.get("hit"))
            ib, im = iou.get("iou_bbox"), iou.get("iou_mask")
        else:
            hit, ib, im = False, 0.0, 0.0
        strong = bool(c.get("strong_candidate"))
        srcs = c.get("sources") or []
        pim_only = bool("pim" in srcs and "trufor" not in srcs)
        if strong:
            strong_rows.append({
                "candidate_id": c.get("candidate_id"), "bbox": bbox,
                "sources": srcs, "strong": True,
                "mean_response": c.get("mean_response"),
                "reliability": c.get("reliability"),
                "strength_basis": c.get("strength_basis"),
                "gt_hit": hit, "iou_bbox": ib, "iou_mask": im,
                "pim_only": pim_only,
            })
    # session-level adoption decision
    accepted = bool(st.get("verdict_accepted"))
    sys_fail = bool(not accepted)
    valid_overall = proj.get("valid_overall")
    valid_local = proj.get("valid_local")
    if mode == "deep":
        if not accepted:
            adopt = "system_failure"
        elif valid_local == "Tampered":
            adopt = "adopted"
        elif valid_overall == "Uncertain" or valid_local == "Uncertain":
            adopt = "abstain"
        else:
            adopt = "rejected"
    else:
        if not accepted:
            adopt = "system_failure"
        elif valid_overall == "Fake":
            adopt = "adopted"
        elif valid_overall == "Uncertain":
            adopt = "abstain"
        else:
            adopt = "rejected"
    strong_on_gt = [x for x in strong_rows if x["gt_hit"]]
    strong_off_gt = [x for x in strong_rows if not x["gt_hit"]]
    # PIM stage1 record / evidence
    pim_stage = (pim_stage1 or {}).get(sid) or {}
    pim_info = pim_stage.get("pim") or {}
    pim_executed_events = [e for e in executed if str(e.get("tool")) == "pim"]
    pim_roles = collections.Counter(
        str(e.get("trigger") or "unknown") for e in pim_executed_events)
    rels = ev_audit.get("cross_expert_spatial_relations") or []
    same_region = bool(ev_audit.get("dual_same_region_present"))
    rel_types = collections.Counter()
    for r in rels:
        if isinstance(r, dict):
            rel_types[str(r.get("relation_type") or r.get("spatial_relation")
                          or "unknown")] += 1
    pim_new_cands = sum(1 for c in cands if isinstance(c, dict)
                        and "pim" in (c.get("sources") or [])
                        and "trufor" not in (c.get("sources") or []))
    pim_called = bool(pim_executed_events or "pim" in (rec.get("executed_order") or []))
    pim_high = pim_info.get("has_high_response")
    pim_strong = pim_info.get("strong_candidate")
    # Localization IoU (deep only; fast local N/A)
    iou_v = iou_r = None
    loc_hit_v = loc_hit_r = False
    if mode == "deep":
        regions_v = proj.get("valid_regions") or []
        regions_r = proj.get("raw_regions") or []
        if mask_obj is not None:
            iou_v = regions_iou(regions_v, mask_obj)
            iou_r = regions_iou(regions_r, mask_obj)
            loc_hit_v = bool(iou_v.get("hit"))
            loc_hit_r = bool(iou_r.get("hit"))
        else:
            iou_v = {"iou_bbox": None, "iou_mask": None, "hit": False}
            iou_r = {"iou_bbox": None, "iou_mask": None, "hit": False}
    # BG01 note check
    bg01_notes = _bg01_check(trace, sid, canon)
    stale_bg01 = [n for n in bg01_notes if n["stale"]]
    # model calls/protocol
    mcs = meta.get("model_calls") or rec.get("model_calls") or []
    invalid_attempts = [mc for mc in mcs if not bool(mc.get("valid"))]
    fmt_invalid = 0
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
            has_prose = "<reasoning" in low or "<planning" in low
            if not has_prose and "<verdict" in raw:
                cat = "bare_verdict"
            elif not has_prose and "<call_" in raw:
                cat = "bare_call"
            else:
                cat = "other_missing_required_block"
        else:
            cat = code or "other"
        fmt_cats[cat] += 1
        if not cat.startswith("repetition") and not cat.startswith("truncated"):
            fmt_invalid += 1
    # Evidence check / spatial audit
    evc_status = rec.get("evidence_check_status") or meta.get("evidence_check_status")
    spatial_summary = ((rec.get("spatial_evidence_audit") or {}).get("summary")
                       if isinstance(rec.get("spatial_evidence_audit"), dict)
                       else (meta.get("spatial_evidence_audit") or {}).get("summary") or {})
    synthesis_status = rec.get("synthesis_status")
    if synthesis_status is None:
        synthesis_status = (fv.get("independent_synthesis") or {}).get("status")
    # order
    order = rec.get("executed_order")
    if not isinstance(order, list):
        order = tools_actual
    # state helpers
    truth_o = sample.get("truth_overall")
    truth_l = sample.get("truth_local")
    def overall_state(valid_o):
        if truth_o not in ("Real", "Fake"):
            return "unlabeled"
        if valid_o == SYSTEM_FAILURE:
            return "system_failure"
        if valid_o == "Uncertain":
            return "abstain"
        return "correct" if valid_o == truth_o else "wrong"
    def local_state(valid_l):
        if mode == "fast":
            return "not_applicable"
        if truth_l not in ("Tampered", "Not tampered"):
            return "unlabeled"
        if valid_l == SYSTEM_FAILURE:
            return "system_failure"
        if valid_l == "Uncertain":
            return "abstain"
        return "correct" if valid_l == truth_l else "wrong"
    exc = rec.get("extra_final_only")
    exc_used = bool((isinstance(exc, dict) and exc.get("used"))
                    or (isinstance(ef, dict) and ef.get("used"))
                    or _int(ta.get("extra_final_validation_turns")))
    extra_turns = _int((ef.get("turn_count") if isinstance(ef, dict) else 0)) \
        or _int(ta.get("extra_final_validation_turns"))
    forced_turns = _int(ta.get("forced_conclusion_turns"))
    budget_exhausted = bool(st.get("budget_exhausted")
                            or rec.get("halting_reason") == "budget_exhausted"
                            or (isinstance(fv.get("conclusion"), dict)
                                and fv["conclusion"].get("source") == "closing_turn"))
    f = {
        "sample_id": sid, "canonical_group": canon, "mode": mode,
        "batch": sample.get("batch"), "order": sample.get("order"),
        "score_primary": sample.get("score_primary_bool"),
        "in_full250": sample.get("score_primary_bool") is True,
        "in_isolated237": bool(sample.get("in_isolated237")),
        "in_cord10": bool(sample.get("in_cord10")),
        "sft_overlap": bool(sample.get("sft_split_v2_train_source_overlap")),
        "history200_near": bool(sample.get("history200_near_duplicate")),
        "truth_overall": truth_o, "truth_local": truth_l,
        "dataset": sample.get("dataset"), "group": sample.get("group"),
        "content": sample.get("content"),
        "content_class": sample.get("content_class"),
        "notes": sample.get("notes"),
        "source_id": sample.get("source_id"),
        "origin": sample.get("origin"),
        "width": sample.get("width"), "height": sample.get("height"),
        "mask_kind": sample.get("mask_kind"),
        "mask_category": sample.get("mask_category"),
        "mask_ratio": sample.get("mask_ratio"),
        "resized": sample.get("resized"),
        "generation_method": sample.get("generation_method"),
        "edit_method": sample.get("edit_method"),
        # verdicts
        "raw_overall": proj.get("raw_overall"),
        "formal_overall": valid_overall,
        "recorded_overall": proj.get("recorded_overall"),
        "raw_local": proj.get("raw_local"),
        "formal_local": valid_local,
        "recorded_local": proj.get("recorded_local"),
        "verdict_accepted": accepted,
        "raw_submitted": bool(proj.get("final_status", {}).get("model_submitted")),
        "model_active_uncertain": bool(
            proj.get("final_status", {}).get("model_active_uncertain")),
        "system_failure": sys_fail,
        "failure_category": proj.get("failure_category"),
        "failure_reason": st.get("failure_reason"),
        "validation_failed": bool(st.get("validation_failed")),
        "objective_validation_failed": bool(
            st.get("validation_failed")
            or rec.get("verdict_validation_failed")
            or (evc_status not in (None, "pass"))
            or (isinstance(vv, dict) and vv.get("status") not in (None, "pass"))),
        "vv_status": vv.get("status") if isinstance(vv, dict) else None,
        "vv_failure_reason": vv.get("failure_reason") if isinstance(vv, dict) else None,
        "objective_failure_reason": (vv.get("objective_failure_reason")
                                     if isinstance(vv, dict) else None),
        "overall_state": overall_state(valid_overall),
        "local_state": local_state(valid_local),
        "evidence_check_status": evc_status,
        "evidence_check_defects": _int((rec.get("evidence_audit") or {}).get(
            "defect_count")) if isinstance(rec.get("evidence_audit"), dict) else 0,
        "spatial_n_defect": _int(spatial_summary.get("n_defect")),
        "spatial_n_findings": _int(spatial_summary.get("n_findings")),
        "report_generation_failed": bool(st.get("report_generation_failed")),
        # content
        "verdict": rec.get("verdict"),
        "local_manipulation_pred": rec.get("local_manipulation"),
        "certainty": rec.get("certainty"),
        "report": rec.get("report"),
        "reasoning": rec.get("reasoning"),
        "synthesis": rec.get("synthesis"),
        "synthesis_status": synthesis_status,
        "synthesis_failure_reason": rec.get("synthesis_failure_reason"),
        "synthesis_elapsed_s": rec.get("synthesis_elapsed_s"),
        "synthesis_input_tokens": rec.get("synthesis_input_tokens"),
        "synthesis_generated_tokens": rec.get("synthesis_generated_tokens"),
        "synthesis_truncated": rec.get("synthesis_truncated"),
        # scores/calls
        "probe_score": rec.get("probe_score"),
        "trufor_score": rec.get("trufor_score"),
        "trufor_called": "trufor" in order,
        "pim_called": pim_called,
        "first_tool": rec.get("first_tool") or (order[0] if order else None),
        "executed_order": order,
        "executed_order_str": ">".join(str(x) for x in order),
        "expert_calls": int(rec.get("expert_calls") or len(order) or 0),
        "distinct_experts": len(set(str(x) for x in order)),
        "model_turns": rec.get("model_turns"),
        "model_call_attempts": rec.get("model_call_attempts") or len(mcs),
        "input_tokens": rec.get("input_tokens"),
        "generated_tokens": rec.get("generated_tokens"),
        "format_retries": _int(rec.get("format_retries")),
        "format_retry_invalid_attempts": len(invalid_attempts),
        "format_invalid_non_rep_n": fmt_invalid,
        "format_invalid_categories": dict(fmt_cats),
        "truncated_calls": _int(rec.get("truncated_calls")),
        "protocol_violations": _int(rec.get("protocol_violations")),
        "verdict_validation_failed": bool(rec.get("verdict_validation_failed")),
        "extra_final_only_used": exc_used,
        "extra_final_only_turns": extra_turns,
        "forced_conclusion_turns": forced_turns,
        "budget_exhausted": budget_exhausted,
        "halting_reason": rec.get("halting_reason"),
        "elapsed_s": rec.get("elapsed_s"),
        "investigation_elapsed_s": rec.get("investigation_elapsed_s")
        or ((rec.get("stage_timing") or {}).get("investigation_elapsed_s")
            if isinstance(rec.get("stage_timing"), dict) else None),
        "total_elapsed_s": rec.get("total_elapsed_s")
        or ((rec.get("stage_timing") or {}).get("total_elapsed_s")
            if isinstance(rec.get("stage_timing"), dict) else None),
        "end_to_end_elapsed_s": rec.get("end_to_end_elapsed_s")
        or ((rec.get("stage_timing") or {}).get("end_to_end_elapsed_s")
            if isinstance(rec.get("stage_timing"), dict) else None),
        "peak_vram_gb": rec.get("peak_vram_gb"),
        "expert_timings": rec.get("expert_timings") or [],
        "expert_calls_cached": (
            sum(1 for x in (rec.get("expert_timings") or [])
                if isinstance(x, dict) and x.get("cached") is True)
            + sum(1 for x in (rec.get("expert_timings") or [])
                  if isinstance(x, dict) and x.get("cached") is not True
                  and (str(x.get("tool")) == "pim" or str(x.get("source")) == "pim_expert")
                  and (((pim_stage1 or {}).get(sid) or {}).get("pim") or {}).get("map_cache_path")
                  and Path(str((((pim_stage1 or {}).get(sid) or {}).get("pim") or {}).get("map_cache_path"))).exists())),
        "expert_calls_cached_telemetry": sum(
            1 for x in (rec.get("expert_timings") or [])
            if isinstance(x, dict) and x.get("cached") is True),
        "pim_cache_hits_verified_telemetry_false": sum(
            1 for x in (rec.get("expert_timings") or [])
            if isinstance(x, dict) and x.get("cached") is not True
            and (str(x.get("tool")) == "pim" or str(x.get("source")) == "pim_expert")
            and (((pim_stage1 or {}).get(sid) or {}).get("pim") or {}).get("map_cache_path")
            and Path(str((((pim_stage1 or {}).get(sid) or {}).get("pim") or {}).get("map_cache_path"))).exists()),
        "expert_calls_uncached": sum(
            1 for x in (rec.get("expert_timings") or [])
            if isinstance(x, dict) and x.get("cached") is not True
            and not (str(x.get("tool")) == "pim" or str(x.get("source")) == "pim_expert")),
        # autonomy/events
        "first_verdict_turn": fva_turn,
        "first_verdict_verdict": fva.get("verdict") if isinstance(fva, dict) else None,
        "trigger_first_call": triggers.get("first_call", 0),
        "trigger_proactive": triggers.get("proactive_investigation", 0),
        "trigger_last_check_retest": triggers.get("last_check_retest", 0),
        "trigger_fast_real_review": triggers.get("fast_real_review_retest", 0),
        "trigger_post_verdict_auto": triggers.get("post_verdict_autonomous", 0),
        "trigger_other": sum(v for k, v in triggers.items()
                             if k not in ("first_call", "proactive_investigation",
                                          "last_check_retest",
                                          "fast_real_review_retest",
                                          "post_verdict_autonomous")),
        "proactive_pre_verdict_calls": len(proactive_pre),
        "last_check_triggered": bool(last_checks),
        "last_check_checks_n": len(last_checks),
        "skipped_duplicate_calls": _int(meta.get("skipped_duplicate_calls")),
        "suppressed_duplicate_count": _int(meta.get("suppressed_duplicate_count")),
        "repeated_action_turns": _int(meta.get("repeated_action_turns")),
        "invalid_action_turns": _int(meta.get("invalid_action_turns")),
        "unavailable_tool_calls": _int(meta.get("unavailable_tool_calls")),
        "failed_tool_calls": _int(meta.get("failed_tool_calls")),
        "feedback_kinds": dict(fb_kinds),
        "feedback_roles": dict(fb_roles),
        "correction_feedback_kinds": dict(correction_kinds),
        "correction_events": correction_events,
        "correction_attempted": bool(st.get("correction_attempted")
                                     or correction_events),
        "correction_adopted": bool(st.get("correction_adopted")),
        # PIM
        "pim_roles": dict(pim_roles),
        "pim_call_count": len(pim_executed_events),
        "pim_first_call_n": pim_roles.get("first_call", 0),
        "pim_review_calls": sum(v for k, v in pim_roles.items()
                                if k != "first_call"),
        "pim_same_region": same_region,
        "pim_relation_types": dict(rel_types),
        "pim_new_candidates_n": pim_new_cands,
        "pim_has_high_response": pim_high,
        "pim_strong_candidate": pim_strong,
        "pim_negative_evidence": bool(pim_called and pim_high is False),
        # strong evidence
        "candidate_count": len(cands),
        "strong_candidates_n": len(strong_rows),
        "strong_on_gt_n": len(strong_on_gt),
        "strong_off_gt_n": len(strong_off_gt),
        "strong_adoption_outcome": adopt,
        "strong_adopted": bool(strong_rows) and adopt == "adopted",
        "strong_rejected": bool(strong_rows) and adopt == "rejected",
        "strong_abstained": bool(strong_rows) and adopt == "abstain",
        "strong_system_failure": bool(strong_rows) and adopt == "system_failure",
        "strong_on_gt_adopted": bool(strong_on_gt) and adopt == "adopted",
        "strong_on_gt_not_adopted": bool(strong_on_gt) and adopt != "adopted",
        "strong_off_gt_adopted": bool(strong_off_gt) and adopt == "adopted",
        "strong_candidate_rows": strong_rows,
        "high_trufor_08": bool(isinstance(rec.get("trufor_score"), (int, float))
                               and rec["trufor_score"] >= 0.8),
        # localization (deep)
        "iou_bbox_valid": iou_v.get("iou_bbox") if isinstance(iou_v, dict) else None,
        "iou_mask_valid": iou_v.get("iou_mask") if isinstance(iou_v, dict) else None,
        "loc_hit_valid": bool(loc_hit_v),
        "iou_bbox_raw": iou_r.get("iou_bbox") if isinstance(iou_r, dict) else None,
        "iou_mask_raw": iou_r.get("iou_mask") if isinstance(iou_r, dict) else None,
        "loc_hit_raw": bool(loc_hit_r),
        "mask_available": bool(mask_obj is not None),
        # BG-01
        "bg01_state_notes": len(bg01_notes),
        "bg01_stale_notes": len(stale_bg01),
        "bg01_mismatches": stale_bg01[:20],
        "trace_path": str(trace_path) if trace_path else None,
        "record_dir": rec.get("_batch_dir"),
    }
    return f, bg01_notes


# ----------------------------- metrics -----------------------------

def _class_metrics(rows, key, truth_key):
    # binary Real/Fake and overall counts using predictions key (raw/valid)
    n = len(rows)
    correct = wrong = abstain = sf = 0
    real_n = real_fp = real_correct = real_abstain = real_sf = 0
    fake_n = fake_miss = fake_correct = fake_wrong = fake_abstain = fake_sf = 0
    pred_real = pred_fake = 0
    for r in rows:
        t = r.get(truth_key)
        p = r.get(key)
        if t == "Real":
            real_n += 1
            if p == "Real":
                correct += 1; real_correct += 1; pred_real += 1
            elif p == "Fake":
                wrong += 1; real_fp += 1; pred_fake += 1
            elif p == "Uncertain":
                abstain += 1; real_abstain += 1
            else:
                sf += 1; real_sf += 1
        elif t == "Fake":
            fake_n += 1
            if p == "Fake":
                correct += 1; fake_correct += 1; pred_fake += 1
            elif p == "Real":
                wrong += 1; fake_wrong += 1; fake_miss += 1; pred_real += 1
            elif p == "Uncertain":
                abstain += 1; fake_abstain += 1; fake_miss += 1
            else:
                sf += 1; fake_sf += 1; fake_miss += 1
    n_lab = real_n + fake_n
    # precision/recall with all truth class samples in recall denominator
    real_tp = real_correct
    fake_tp = fake_correct
    real_prec = rate(real_tp, real_tp + real_fp)
    real_rec = rate(real_tp, real_n)
    fake_prec = rate(fake_tp, fake_tp + fake_wrong)
    fake_rec = rate(fake_tp, fake_n)
    def f1(p, r):
        if p is None or r is None or (p + r) == 0:
            return None
        return round(2 * p * r / (p + r), 4)
    return {
        "n": n_lab, "correct": correct, "wrong": wrong, "abstain": abstain,
        "system_failure": sf,
        "accuracy": rate(correct, n_lab),
        "wrong_rate": rate(wrong, n_lab),
        "abstain_rate": rate(abstain, n_lab),
        "system_failure_rate": rate(sf, n_lab),
        "valid_answer_accuracy": rate(correct, correct + wrong),
        "real_n": real_n, "real_correct": real_correct, "real_fp": real_fp,
        "real_fp_rate": rate(real_fp, real_n),
        "real_abstain": real_abstain, "real_system_failure": real_sf,
        "real_precision": real_prec, "real_recall": real_rec,
        "real_f1": f1(real_prec, real_rec),
        "fake_n": fake_n, "fake_correct": fake_correct,
        "fake_wrong": fake_wrong, "fake_miss": fake_miss,
        "fake_miss_rate": rate(fake_miss, fake_n),
        "fake_wrong_rate": rate(fake_wrong, fake_n),
        "fake_abstain": fake_abstain, "fake_system_failure": fake_sf,
        "fake_precision": fake_prec, "fake_recall": fake_rec,
        "fake_f1": f1(fake_prec, fake_rec),
    }


def compute_block(rows, scope_name, canon):
    """Rows are features for one group; all rows in rows are scope members."""
    n = len(rows)
    labels = {r.get("truth_overall") for r in rows}
    out = {"scope": scope_name, "group": canon, "n": n}
    if labels & {"Real", "Fake"}:
        out["formal"] = _class_metrics(rows, "formal_overall", "truth_overall")
        out["raw"] = _class_metrics(rows, "raw_overall", "truth_overall")
    else:
        out["formal"] = None
        out["raw"] = None
        out["formal_verdict_counts"] = dict(collections.Counter(
            str(r.get("formal_overall")) for r in rows))
        out["raw_verdict_counts"] = dict(collections.Counter(
            str(r.get("raw_overall")) for r in rows))
        out["accepted_n"] = sum(1 for r in rows if r.get("verdict_accepted"))
        out["system_failure_n"] = sum(1 for r in rows if r.get("system_failure"))
        out["active_abstain_n"] = sum(
            1 for r in rows if r.get("formal_overall") == "Uncertain"
            and r.get("verdict_accepted"))
    if canon == "B0B2":
        # Deep local metrics
        local_rows = [r for r in rows if r.get("truth_local") in
                      ("Tampered", "Not tampered")]
        # Local metrics must be over all rows (including CORD? no labels there)
        base = local_rows
        edited = [r for r in base if r["truth_local"] == "Tampered"]
        unedited = [r for r in base if r["truth_local"] == "Not tampered"]
        def local_stats(key):
            tp = sum(1 for r in edited if r.get(key) == "Tampered")
            fp = sum(1 for r in unedited if r.get(key) == "Tampered")
            tn = sum(1 for r in unedited if r.get(key) == "Not tampered")
            uncertain = sum(1 for r in base if r.get(key) == "Uncertain")
            sf = sum(1 for r in base if r.get(key) == SYSTEM_FAILURE)
            fn = len(edited) - tp
            prec = rate(tp, tp + fp); rec = rate(tp, len(edited))
            f1 = (round(2 * prec * rec / (prec + rec), 4)
                  if prec is not None and rec is not None and (prec + rec) else None)
            return {
                "n": len(base), "edited_n": len(edited), "unedited_n": len(unedited),
                "tp": tp, "fp": fp, "fn": fn, "tn": tn,
                "precision": prec, "recall": rec, "f1": f1,
                "accuracy": rate(tp + tn, len(base)),
                "abstain": uncertain, "abstain_rate": rate(uncertain, len(base)),
                "system_failure": sf, "system_failure_rate": rate(sf, len(base)),
                "edited_abstain": sum(1 for r in edited if r.get(key) == "Uncertain"),
                "unedited_abstain": sum(1 for r in unedited if r.get(key) == "Uncertain"),
                "edited_system_failure": sum(1 for r in edited if r.get(key) == SYSTEM_FAILURE),
                "unedited_system_failure": sum(1 for r in unedited if r.get(key) == SYSTEM_FAILURE),
                "both_correct": sum(
                    1 for r in base if r.get("formal_overall") == r["truth_overall"]
                    and r.get(key) == r["truth_local"]) if key == "formal_local" else None,
            }
        out["local_formal"] = local_stats("formal_local")
        out["local_raw"] = local_stats("raw_local")
        # localization iou: denominator = edited images with mask (in this scope)
        loc_scope = [r for r in edited if r.get("mask_available")]
        def loc_stats(prefix):
            def val(r, field):
                v = r.get(field)
                return float(v) if isinstance(v, (int, float)) else 0.0
            ib = [val(r, f"iou_bbox_{prefix}") for r in loc_scope]
            im = [val(r, f"iou_mask_{prefix}") for r in loc_scope]
            hits = sum(1 for r in loc_scope if r.get(f"loc_hit_{prefix}"))
            avail = sum(1 for r in loc_scope
                        if isinstance(r.get(f"iou_bbox_{prefix}"), (int, float))
                        or isinstance(r.get(f"iou_mask_{prefix}"), (int, float)))
            return {
                "denominator_n": len(loc_scope),
                "iou_available_n": avail,
                "iou_bbox_mean": r4(mean(ib)), "iou_mask_mean": r4(mean(im)),
                "hit_n": hits, "hit_rate": rate(hits, len(loc_scope)),
            }
        out["localization_formal"] = loc_stats("valid")
        out["localization_raw"] = loc_stats("raw")
        # coverage
        out["local_coverage"] = {
            "n": len(rows),
            "any_local_tool_called_n": sum(
                1 for r in rows if r.get("trufor_called") or r.get("pim_called")),
            "any_local_tool_called_rate": rate(
                sum(1 for r in rows if r.get("trufor_called") or r.get("pim_called")),
                len(rows)),
            "pim_called_n": sum(1 for r in rows if r.get("pim_called")),
            "trufor_called_n": sum(1 for r in rows if r.get("trufor_called")),
            "local_measured_local_n": sum(
                1 for r in base if r.get("formal_local") not in (None, SYSTEM_FAILURE)),
            "edited_with_mask_n": len(loc_scope),
        }
    else:
        out["local_formal"] = None
        out["local_raw"] = None
        out["localization_formal"] = None
        out["localization_raw"] = None
        out["local_coverage"] = None
    ev_pass = sum(1 for r in rows if r.get("evidence_check_status") == "pass")
    ev_fail = sum(1 for r in rows if r.get("evidence_check_status") not in (None, "pass"))
    out["report_consistency"] = {
        "n": len(rows),
        "evidence_check_pass_n": ev_pass,
        "evidence_check_fail_n": ev_fail,
        "evidence_check_pass_rate": rate(ev_pass, len(rows)),
        "spatial_audit_defect_sessions_n": sum(
            1 for r in rows if _int(r.get("spatial_n_defect")) > 0),
        "report_nonempty_n": sum(1 for r in rows if str(r.get("report") or "").strip()),
        "synthesis_completed_n": sum(
            1 for r in rows if r.get("synthesis_status") == "completed"),
    }
    return out


def flatten_block(prefix, block, rows_out):
    base = {"group": block["group"], "scope": block["scope"], "n": block["n"]}
    for src in ("formal", "raw"):
        if block.get(src):
            for k, v in block[src].items():
                rows_out.append({**base, "section": src, "metric": k, "value": v})
    for src in ("local_formal", "local_raw", "localization_formal",
                "localization_raw"):
        if block.get(src):
            for k, v in block[src].items():
                rows_out.append({**base, "section": src, "metric": k, "value": v})
    if block.get("local_coverage"):
        for k, v in block["local_coverage"].items():
            rows_out.append({**base, "section": "local_coverage", "metric": k, "value": v})


# ----------------------------- aggregation helpers -----------------------------

def scope_membership(smap, scope):
    if scope == "full250":
        return [sid for sid, t in smap.items() if t.get("score_primary_bool") is True]
    if scope == "isolated237":
        return [sid for sid, t in smap.items() if t.get("in_isolated237")]
    if scope == "cord10":
        return [sid for sid, t in smap.items() if t.get("in_cord10")]
    raise ValueError(scope)


def selected_rows(features, ids):
    return [features[sid] for sid in ids if sid in features]


def compact_table_row(dimension, stratum, block):
    f = block.get("formal") or {}
    r = block.get("raw") or {}
    lf = block.get("local_formal") or {}
    lr = block.get("local_raw") or {}
    locf = block.get("localization_formal") or {}
    return {
        "dimension": dimension, "stratum": stratum,
        "group": block["group"], "scope": block["scope"],
        "n": block["n"],
        "formal_correct": f.get("correct"), "formal_accuracy": f.get("accuracy"),
        "formal_wrong": f.get("wrong"), "formal_abstain": f.get("abstain"),
        "formal_sf": f.get("system_failure"),
        "formal_abstain_rate": f.get("abstain_rate"),
        "formal_sf_rate": f.get("system_failure_rate"),
        "formal_valid_answer_acc": f.get("valid_answer_accuracy"),
        "real_n": f.get("real_n"), "real_correct": f.get("real_correct"),
        "real_fp": f.get("real_fp"), "real_fp_rate": f.get("real_fp_rate"),
        "real_precision": f.get("real_precision"), "real_recall": f.get("real_recall"),
        "real_f1": f.get("real_f1"),
        "fake_n": f.get("fake_n"), "fake_correct": f.get("fake_correct"),
        "fake_miss": f.get("fake_miss"), "fake_miss_rate": f.get("fake_miss_rate"),
        "fake_precision": f.get("fake_precision"), "fake_recall": f.get("fake_recall"),
        "fake_f1": f.get("fake_f1"),
        "raw_correct": r.get("correct"), "raw_accuracy": r.get("accuracy"),
        "raw_wrong": r.get("wrong"), "raw_abstain": r.get("abstain"),
        "raw_sf": r.get("system_failure"),
        "local_n": lf.get("n"), "local_correct": None,
        "local_tp": lf.get("tp"), "local_fp": lf.get("fp"),
        "local_fn": lf.get("fn"), "local_tn": lf.get("tn"),
        "local_precision": lf.get("precision"), "local_recall": lf.get("recall"),
        "local_f1": lf.get("f1"), "local_accuracy": lf.get("accuracy"),
        "local_abstain": lf.get("abstain"), "local_sf": lf.get("system_failure"),
        "both_correct": lf.get("both_correct"),
        "loc_denominator": locf.get("denominator_n"),
        "loc_hit_n": locf.get("hit_n"), "loc_hit_rate": locf.get("hit_rate"),
        "loc_bbox_iou_mean": locf.get("iou_bbox_mean"),
        "loc_mask_iou_mean": locf.get("iou_mask_mean"),
        "local_covered_n": (block.get("local_coverage") or {}).get("any_local_tool_called_n"),
        "local_coverage_rate": (block.get("local_coverage") or {}).get("any_local_tool_called_rate"),
    }


def agent_autonomy_block(rows, scope_name, canon):
    n = len(rows)
    first = collections.Counter(str(r.get("first_tool") or "none") for r in rows)
    executed_calls = sum(_int(r.get("expert_calls")) for r in rows)
    distinct = collections.Counter(r.get("distinct_experts") for r in rows)
    calls_by_tool = collections.Counter()
    for r in rows:
        for t in r.get("executed_order") or []:
            calls_by_tool[str(t)] += 1
    acc = [r for r in rows if r.get("verdict_accepted")]
    def cnt(pred):
        return sum(1 for r in rows if pred(r))
    def cnt_acc(pred):
        return sum(1 for r in acc if pred(r))
    pim_roles = collections.Counter()
    trig_counts = collections.Counter()
    for r in rows:
        pim_roles.update(r.get("pim_roles") or {})
        for k in ("trigger_first_call", "trigger_proactive",
                  "trigger_last_check_retest", "trigger_fast_real_review",
                  "trigger_post_verdict_auto", "trigger_other"):
            trig_counts[k] += _int(r.get(k))
    autonomous_calls = (trig_counts["trigger_first_call"]
                        + trig_counts["trigger_proactive"]
                        + trig_counts["trigger_post_verdict_auto"])
    controller_calls = (trig_counts["trigger_last_check_retest"]
                        + trig_counts["trigger_fast_real_review"]
                        + trig_counts["trigger_other"])
    skipped_calls = sum(_int(r.get("skipped_duplicate_calls")) for r in rows)
    skipped_sessions = sum(1 for r in rows if _int(r.get("skipped_duplicate_calls")) > 0)
    return {
        "scope": scope_name, "group": canon, "n": n,
        "accepted_n": len(acc),
        "first_tool_counts": dict(first),
        "first_tool_rates": {k: rate(v, n) for k, v in first.items()},
        "first_probe_n": first.get("probe", 0), "first_trufor_n": first.get("trufor", 0),
        "first_pim_n": first.get("pim", 0), "first_none_n": first.get("none", 0),
        "expert_calls_total": executed_calls,
        "calls_by_tool": dict(calls_by_tool),
        "distinct_experts_counts": {str(k): v for k, v in sorted(distinct.items(),
                                                                 key=lambda x: str(x[0]))},
        "single_expert_sessions": distinct.get(1, 0),
        "dual_expert_sessions": distinct.get(2, 0),
        "triple_expert_sessions": distinct.get(3, 0),
        "zero_expert_sessions": distinct.get(0, 0),
        "single_expert_rate": rate(distinct.get(1, 0), n),
        "dual_expert_rate": rate(distinct.get(2, 0), n),
        "triple_expert_rate": rate(distinct.get(3, 0), n),
        "accepted_single_expert_sessions": cnt_acc(lambda r: r.get("distinct_experts") == 1),
        "accepted_dual_expert_sessions": cnt_acc(lambda r: r.get("distinct_experts") == 2),
        "accepted_triple_expert_sessions": cnt_acc(lambda r: r.get("distinct_experts") == 3),
        "trigger_counts": dict(trig_counts),
        "autonomous_calls_n": autonomous_calls,
        "controller_feedback_calls_n": controller_calls,
        "proactive_pre_verdict_calls_n": sum(
            _int(r.get("proactive_pre_verdict_calls")) for r in rows),
        "proactive_pre_verdict_samples_n": cnt(
            lambda r: _int(r.get("proactive_pre_verdict_calls")) > 0),
        "last_check_triggered_n": cnt(lambda r: r.get("last_check_triggered")),
        "last_check_triggered_rate": rate(cnt(lambda r: r.get("last_check_triggered")), n),
        "last_check_checks_total": sum(_int(r.get("last_check_checks_n")) for r in rows),
        "last_check_retest_calls_n": trig_counts["trigger_last_check_retest"],
        "last_check_retest_samples_n": cnt(
            lambda r: _int(r.get("trigger_last_check_retest")) > 0),
        "fast_real_review_calls_n": trig_counts["trigger_fast_real_review"],
        "fast_real_review_samples_n": cnt(
            lambda r: _int(r.get("trigger_fast_real_review")) > 0),
        "pim_called_sessions_n": cnt(lambda r: r.get("pim_called")),
        "pim_called_rate": rate(cnt(lambda r: r.get("pim_called")), n),
        "pim_calls_total": sum(_int(r.get("pim_call_count")) for r in rows),
        "pim_first_call_sessions_n": cnt(lambda r: _int(r.get("pim_first_call_n")) > 0),
        "pim_review_calls_n": sum(_int(r.get("pim_review_calls")) for r in rows),
        "pim_review_sessions_n": cnt(lambda r: _int(r.get("pim_review_calls")) > 0),
        "pim_role_counts": dict(pim_roles),
        "pim_same_region_sessions_n": cnt(lambda r: bool(r.get("pim_same_region"))),
        "pim_new_candidate_sessions_n": cnt(lambda r: _int(r.get("pim_new_candidates_n")) > 0),
        "pim_new_candidates_total": sum(_int(r.get("pim_new_candidates_n")) for r in rows),
        "pim_negative_evidence_sessions_n": cnt(lambda r: bool(r.get("pim_negative_evidence"))),
        "pim_high_response_sessions_n": cnt(lambda r: r.get("pim_has_high_response") is True),
        "pim_strong_sessions_n": cnt(lambda r: r.get("pim_strong_candidate") is True),
        "strong_present_sessions_n": cnt(lambda r: _int(r.get("strong_candidates_n")) > 0),
        "strong_present_rate": rate(cnt(lambda r: _int(r.get("strong_candidates_n")) > 0), n),
        "strong_on_gt_sessions_n": cnt(lambda r: _int(r.get("strong_on_gt_n")) > 0),
        "strong_adopted_sessions_n": cnt(lambda r: r.get("strong_adopted")),
        "strong_rejected_sessions_n": cnt(lambda r: r.get("strong_rejected")),
        "strong_abstained_sessions_n": cnt(lambda r: r.get("strong_abstained")),
        "strong_system_failure_sessions_n": cnt(lambda r: r.get("strong_system_failure")),
        "strong_on_gt_adopted_sessions_n": cnt(lambda r: r.get("strong_on_gt_adopted")),
        "strong_on_gt_not_adopted_sessions_n": cnt(lambda r: r.get("strong_on_gt_not_adopted")),
        "strong_off_gt_adopted_sessions_n": cnt(lambda r: r.get("strong_off_gt_adopted")),
        "high_trufor08_sessions_n": cnt(lambda r: r.get("high_trufor_08")),
        "high_trufor08_adopted_n": cnt(lambda r: r.get("high_trufor_08") and r.get("strong_adoption_outcome") == "adopted"),
        "high_trufor08_rejected_n": cnt(lambda r: r.get("high_trufor_08") and r.get("strong_adoption_outcome") == "rejected"),
        "high_trufor08_abstained_n": cnt(lambda r: r.get("high_trufor_08") and r.get("strong_adoption_outcome") == "abstain"),
        "high_trufor08_sf_n": cnt(lambda r: r.get("high_trufor_08") and r.get("strong_adoption_outcome") == "system_failure"),
        "skipped_duplicate_calls_n": skipped_calls,
        "skipped_duplicate_sessions_n": skipped_sessions,
        "suppressed_duplicate_count_n": sum(_int(r.get("suppressed_duplicate_count")) for r in rows),
        "unavailable_tool_calls_n": sum(_int(r.get("unavailable_tool_calls")) for r in rows),
        "failed_tool_calls_n": sum(_int(r.get("failed_tool_calls")) for r in rows),
        "repeated_action_turns_n": sum(_int(r.get("repeated_action_turns")) for r in rows),
        "invalid_action_turns_n": sum(_int(r.get("invalid_action_turns")) for r in rows),
        "pim_review_cases_n": cnt(lambda r: _int(r.get("pim_review_calls")) > 0),
        "pim_review_correct_helpers_n": cnt(
            lambda r: _int(r.get("pim_review_calls")) > 0
            and r.get("formal_overall") == r.get("truth_overall")),
    }


def engineering_cost_block(rows, scope_name, canon):
    n = len(rows)
    et = [r.get("elapsed_s") for r in rows if isinstance(r.get("elapsed_s"), (int, float))]
    total_el = [r.get("total_elapsed_s") for r in rows
                if isinstance(r.get("total_elapsed_s"), (int, float))]
    inv_el = [r.get("investigation_elapsed_s") for r in rows
              if isinstance(r.get("investigation_elapsed_s"), (int, float))]
    syn_el = [r.get("synthesis_elapsed_s") for r in rows
              if isinstance(r.get("synthesis_elapsed_s"), (int, float))]
    def total(field):
        return sum(_int(r.get(field)) for r in rows)
    cached = total("expert_calls_cached")
    uncached = total("expert_calls_uncached")
    syn_done = sum(1 for r in rows if r.get("synthesis_status") == "completed")
    syn_fail = sum(1 for r in rows if r.get("synthesis_status") not in (None, "completed"))
    correction_attempts = sum(1 for r in rows if r.get("correction_attempted"))
    correction_adopted = sum(1 for r in rows if r.get("correction_adopted"))
    correction_accepted = sum(
        1 for r in rows if r.get("correction_attempted") and r.get("verdict_accepted"))
    val_failed = sum(1 for r in rows if r.get("validation_failed"))
    return {
        "scope": scope_name, "group": canon, "n": n,
        "model_turns_total": total("model_turns"),
        "model_turns_mean": r4(total("model_turns") / n) if n else None,
        "model_turns_p50": pct([r.get("model_turns") for r in rows], 0.5),
        "model_turns_p95": pct([r.get("model_turns") for r in rows], 0.95),
        "model_call_attempts_total": total("model_call_attempts"),
        "model_call_attempts_mean": r4(total("model_call_attempts") / n) if n else None,
        "input_tokens_total": total("input_tokens"),
        "input_tokens_mean": r4(total("input_tokens") / n) if n else None,
        "generated_tokens_total": total("generated_tokens"),
        "generated_tokens_mean": r4(total("generated_tokens") / n) if n else None,
        "format_retries_total": total("format_retries"),
        "format_retry_sessions_n": sum(1 for r in rows if _int(r.get("format_retries")) > 0),
        "format_invalid_attempts_total": total("format_retry_invalid_attempts"),
        "truncated_calls_total": total("truncated_calls"),
        "truncated_sessions_n": sum(1 for r in rows if _int(r.get("truncated_calls")) > 0),
        "protocol_violations_total": total("protocol_violations"),
        "validation_failed_sessions_n": val_failed,
        "validation_failed_rate": rate(val_failed, n),
        "objective_validation_failed_sessions_n": sum(
            1 for r in rows if r.get("objective_validation_failed")),
        "objective_validation_failure_rate": rate(
            sum(1 for r in rows if r.get("objective_validation_failed")), n),
        "evidence_check_failed_sessions_n": sum(
            1 for r in rows if r.get("evidence_check_status") not in (None, "pass")),
        "evidence_check_pass_sessions_n": sum(
            1 for r in rows if r.get("evidence_check_status") == "pass"),
        "spatial_audit_defect_sessions_n": sum(
            1 for r in rows if _int(r.get("spatial_n_defect")) > 0),
        "correction_attempted_sessions_n": correction_attempts,
        "correction_adopted_sessions_n": correction_adopted,
        "correction_accepted_sessions_n": correction_accepted,
        "correction_success_rate": rate(correction_accepted, correction_attempts),
        "correction_events_total": total("correction_events"),
        "extra_final_only_sessions_n": sum(1 for r in rows if r.get("extra_final_only_used")),
        "extra_final_only_turns_total": total("extra_final_only_turns"),
        "forced_conclusion_sessions_n": sum(
            1 for r in rows if _int(r.get("forced_conclusion_turns")) > 0),
        "forced_conclusion_turns_total": total("forced_conclusion_turns"),
        "budget_exhausted_sessions_n": sum(1 for r in rows if r.get("budget_exhausted")),
        "budget_exhausted_rate": rate(sum(1 for r in rows if r.get("budget_exhausted")), n),
        "synthesis_completed_n": syn_done,
        "synthesis_failed_n": syn_fail,
        "synthesis_completed_rate": rate(syn_done, n),
        "synthesis_elapsed_mean_s": r4(mean(syn_el)),
        "synthesis_elapsed_p50_s": pct(syn_el, 0.5),
        "synthesis_elapsed_p95_s": pct(syn_el, 0.95),
        "synthesis_input_tokens_total": total("synthesis_input_tokens"),
        "synthesis_generated_tokens_total": total("synthesis_generated_tokens"),
        "elapsed_s_mean": r4(mean(et)),
        "elapsed_s_p50": pct(et, 0.5),
        "elapsed_s_p95": pct(et, 0.95),
        "elapsed_s_sum": round(sum(et), 3) if et else None,
        "total_elapsed_s_mean": r4(mean(total_el)),
        "investigation_elapsed_s_mean": r4(mean(inv_el)),
        "expert_calls_total": total("expert_calls"),
        "expert_cache_calls_cached": cached,
        "expert_cache_calls_uncached": uncached,
        "expert_cache_hit_rate": rate(cached, cached + uncached),
        "peak_vram_gb_record_max": max(
            [float(r.get("peak_vram_gb") or 0) for r in rows] or [0.0]),
        "batch_peak_vram_gb_max": max(
            [float(r.get("batch_peak_vram_gb") or 0) for r in rows] or [0.0]),
        "throughput_images_per_hour_batch_wall": (
            round(n / (sum([float(r.get("batch_wall_s") or 0)
                            for b in sorted({r.get("batch") for r in rows})
                            for r in [next((x for x in rows if x.get("batch") == b), {})]]) / 3600.0), 2)
            if rows and any(r.get("batch_wall_s") is not None for r in rows)
            and sum([float(r.get("batch_wall_s") or 0)
                     for b in sorted({r.get("batch") for r in rows})
                     for r in [next((x for x in rows if x.get("batch") == b), {})]]) > 0 else None),
        "batch_wall_s_sum": r4(sum(
            [float(r.get("batch_wall_s") or 0)
             for b in sorted({r.get("batch") for r in rows})
             for r in [next((x for x in rows if x.get("batch") == b), {})]]
        )) if rows and any(r.get("batch_wall_s") is not None for r in rows) else None,
        "server_startup_s_sum": r4(sum(
            [float(r.get("batch_server_startup_s") or 0)
             for b in sorted({r.get("batch") for r in rows})
             for r in [next((x for x in rows if x.get("batch") == b), {})]]
        )) if rows and any(r.get("batch_server_startup_s") is not None for r in rows) else None,
    }


def single_expert_tables(ids, smap, probe_recs, trufor_recs, pim_recs, mask_cache):
    """Single-expert baselines over ``ids`` (labeled primary rows only)."""
    rows_probe, rows_tf, rows_pim = [], [], []
    for sid in ids:
        t = smap.get(sid) or {}
        label = t.get("truth_overall")
        local = t.get("truth_local")
        pr = probe_recs.get(sid) or {}
        tf = trufor_recs.get(sid) or {}
        pm = pim_recs.get(sid) or {}
        p_score = ((pr.get("probe") or {}).get("raw_score"))
        tf_score = ((tf.get("trufor") or {}).get("score"))
        if label in ("Real", "Fake"):
            pred = "Fake" if isinstance(p_score, (int, float)) and p_score >= 0.5 else "Real"
            rows_probe.append({"truth_overall": label, "formal_overall": pred,
                               "raw_overall": pred, "score": p_score})
        if local in ("Tampered", "Not tampered"):
            tf_pred = ("Tampered" if isinstance(tf_score, (int, float))
                       and tf_score >= 0.5 else "Not tampered")
            tf_strong = bool((tf.get("trufor") or {}).get("strong_candidate"))
            pim_has = bool((pm.get("pim") or {}).get("has_high_response"))
            pim_strong = bool((pm.get("pim") or {}).get("strong_candidate"))
            rows_tf.append({
                "truth_local": local, "truth_overall": label,
                "formal_local": tf_pred, "score": tf_score,
                "strong": tf_strong, "formal_overall": tf_pred,
                "raw_overall": tf_pred,
            })
            rows_pim.append({
                "truth_local": local, "truth_overall": label,
                "formal_local": "Tampered" if pim_has else "Not tampered",
                "raw_local": "Tampered" if pim_has else "Not tampered",
                "has_high_response": pim_has, "strong_candidate": pim_strong,
                "score": None, "formal_overall": "Fake" if pim_has else "Real",
            })
    # PROBE overall
    probe_formal = _class_metrics(rows_probe, "formal_overall", "truth_overall") if rows_probe else {}
    probe_raw = _class_metrics(rows_probe, "raw_overall", "truth_overall") if rows_probe else {}
    probe_out = {
        "formal": probe_formal,
        "raw": probe_raw,
        "definition": "PROBE raw score >= 0.5 -> Fake, else Real (existing threshold; no abstain)",
    }
    # TruFor local detection (formal; none abstain)
    tf_formal = compute_local_metrics_from_rows(rows_tf, "formal_local", "truth_local")
    tf_formal["definition"] = "TruFor image-level score >= 0.5 -> Tampered else Not tampered (existing threshold; no abstain)"
    # PIM diagnostic (map>=0.5 high response / strong candidate; NOT a formal label)
    pim_diag = {}
    for field, name in (("has_high_response", "map>=0.5_high_response"),
                        ("strong_candidate", "strong_candidate(mean>=0.90)")):
        edited = [r for r in rows_pim if r["truth_local"] == "Tampered"]
        unedited = [r for r in rows_pim if r["truth_local"] == "Not tampered"]
        tp = sum(1 for r in edited if r[field])
        fp = sum(1 for r in unedited if r[field])
        tn = len(unedited) - fp
        fn = len(edited) - tp
        p_prec = rate(tp, tp + fp)
        p_rec = rate(tp, len(edited))
        p_f1 = (round(2 * p_prec * p_rec / (p_prec + p_rec), 4)
                if p_prec is not None and p_rec is not None and (p_prec + p_rec) else None)
        pim_diag[name] = {
            "n": len(rows_pim), "edited_n": len(edited), "unedited_n": len(unedited),
            "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "tampered_detection_rate": rate(tp, len(edited)),
            "untampered_fp_rate": rate(fp, len(unedited)),
            "precision": p_prec, "recall": p_rec, "f1": p_f1,
            "definition": "PIM diagnostic only (no formal image-level score/local label); map>=0.5 / strong candidate rates against truth local.",
        }
    pim_diag["strong_candidate_sessions_n"] = sum(
        1 for r in rows_pim if r["strong_candidate"])
    pim_diag["map_high_sessions_n"] = sum(
        1 for r in rows_pim if r["has_high_response"])
    return {"probe": probe_out, "trufor_local": tf_formal, "pim_diagnostic": pim_diag}


def compute_local_metrics_from_rows(rows, pred_key, truth_key):
    edited = [r for r in rows if r.get(truth_key) == "Tampered"]
    unedited = [r for r in rows if r.get(truth_key) == "Not tampered"]
    tp = sum(1 for r in edited if r.get(pred_key) == "Tampered")
    fp = sum(1 for r in unedited if r.get(pred_key) == "Tampered")
    tn = sum(1 for r in unedited if r.get(pred_key) == "Not tampered")
    fn = len(edited) - tp
    prec = rate(tp, tp + fp); rec = rate(tp, len(edited))
    return {
        "n": len(rows), "edited_n": len(edited), "unedited_n": len(unedited),
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "precision": prec, "recall": rec,
        "f1": round(2 * prec * rec / (prec + rec), 4)
        if prec is not None and rec is not None and (prec + rec) else None,
        "accuracy": rate(tp + tn, len(rows)),
        "tampered_detection_rate": rate(tp, len(edited)),
        "untampered_fp_rate": rate(fp, len(unedited)),
    }


def localization_single_tables(ids, smap, trufor_recs, pim_recs, mask_cache):
    """Map/candidate localization for TruFor/PIM over edited masks in ``ids``."""
    out = {"trufor": [], "pim": []}
    for sid in ids:
        t = smap.get(sid) or {}
        if t.get("truth_local") != "Tampered":
            continue
        md = mask_cache.get(sid)
        if md is None:
            continue
        width, height, mask_pixels, truth_bbox = md
        row = {"sample_id": sid, "dataset": t.get("dataset"),
               "content_class": t.get("content_class"),
               "mask_kind": t.get("mask_kind"),
               "mask_category": t.get("mask_category")}
        tf = trufor_recs.get(sid) or {}
        tf_obj = tf.get("trufor") or {}
        tf_path = Path(str(tf_obj.get("map_cache_path") or ""))
        if tf_path.exists():
            z = np.load(tf_path, allow_pickle=True)
            mp = np.asarray(z["map"], dtype=np.float32)
            mm = map_metrics(mp, height, width, md)
            arr = np.asarray(z.get("conf") if "conf" in z.files else None)
            cs = tf_obj.get("candidates") or []
            cand = max(cs, key=lambda c: (float(c.get("mean_response") or 0),),
                       default=None) if cs else None
            if cand and cand.get("bbox_normalized_1000"):
                ci = regions_iou([{"bbox": cand["bbox_normalized_1000"]}], md)
            else:
                ci = {"iou_bbox": 0.0, "iou_mask": 0.0, "hit": False}
            if tf_obj.get("cache_key"):
                pass
            row["trufor_map"] = {
                "high_response": bool(mm.get("has_high")),
                "iou_bbox": float(mm.get("iou_bbox") or 0.0),
                "iou_mask": float(mm.get("iou_mask") or 0.0),
                "hit": bool(mm.get("hit")),
                "candidate_top1_iou_bbox": float(ci.get("iou_bbox") or 0.0),
                "candidate_top1_iou_mask": float(ci.get("iou_mask") or 0.0),
                "candidate_top1_hit": bool(ci.get("hit")),
            }
        else:
            row["trufor_map"] = {"high_response": False, "iou_bbox": 0.0,
                                 "iou_mask": 0.0, "hit": False,
                                 "candidate_top1_iou_bbox": 0.0,
                                 "candidate_top1_iou_mask": 0.0,
                                 "candidate_top1_hit": False}
        pm = pim_recs.get(sid) or {}
        pm_obj = pm.get("pim") or {}
        pm_path = Path(str(pm_obj.get("map_cache_path") or ""))
        if pm_path.exists():
            z = np.load(pm_path, allow_pickle=True)
            if "map_uint8" in z.files:
                mp = z["map_uint8"].astype(np.float32) / 255.0
            else:
                mp = np.asarray(z["map"], dtype=np.float32)
            mm = map_metrics(mp, height, width, md)
            cs = pm_obj.get("candidates") or []
            cand = max(cs, key=lambda c: (float(c.get("mean_response") or 0),),
                       default=None) if cs else None
            if cand and cand.get("bbox_normalized_1000"):
                ci = regions_iou([{"bbox": cand["bbox_normalized_1000"]}], md)
            else:
                ci = {"iou_bbox": 0.0, "iou_mask": 0.0, "hit": False}
            row["pim_map"] = {
                "high_response": bool(mm.get("has_high")),
                "iou_bbox": float(mm.get("iou_bbox") or 0.0),
                "iou_mask": float(mm.get("iou_mask") or 0.0),
                "hit": bool(mm.get("hit")),
                "candidate_top1_iou_bbox": float(ci.get("iou_bbox") or 0.0),
                "candidate_top1_iou_mask": float(ci.get("iou_mask") or 0.0),
                "candidate_top1_hit": bool(ci.get("hit")),
            }
        else:
            row["pim_map"] = {"high_response": False, "iou_bbox": 0.0,
                              "iou_mask": 0.0, "hit": False,
                              "candidate_top1_iou_bbox": 0.0,
                              "candidate_top1_iou_mask": 0.0,
                              "candidate_top1_hit": False}
        out["trufor"].append(row)
        out["pim"].append(row)
    return out


def aggregate_localization(rows, key):
    if not rows:
        return {"denominator_n": 0, "hit_n": 0, "hit_rate": None,
                "iou_bbox_mean": None, "iou_mask_mean": None,
                "candidate_top1_hit_n": 0, "candidate_top1_hit_rate": None,
                "candidate_top1_iou_bbox_mean": None,
                "candidate_top1_iou_mask_mean": None}
    vals = [r[key] for r in rows]
    hits = sum(1 for v in vals if v.get("hit"))
    chits = sum(1 for v in vals if v.get("candidate_top1_hit"))
    return {
        "denominator_n": len(vals), "hit_n": hits,
        "hit_rate": rate(hits, len(vals)),
        "iou_bbox_mean": r4(mean([v.get("iou_bbox") for v in vals])),
        "iou_mask_mean": r4(mean([v.get("iou_mask") for v in vals])),
        "candidate_top1_hit_n": chits,
        "candidate_top1_hit_rate": rate(chits, len(vals)),
        "candidate_top1_iou_bbox_mean": r4(mean([v.get("candidate_top1_iou_bbox") for v in vals])),
        "candidate_top1_iou_mask_mean": r4(mean([v.get("candidate_top1_iou_mask") for v in vals])),
    }


def pair_stats_block(fa, fb, ids, smap, label_a="A", label_b="B",
                     dim="overall", equivalent_shared=False):
    ids = [sid for sid in ids if sid in fa and sid in fb
           and smap.get(sid, {}).get("truth_overall") in ("Real", "Fake")]
    truth_key = "truth_overall" if dim == "overall" else "truth_local"
    if dim == "local" and label_a in ("A1", "A3"):
        return {"pair": f"{label_a}->{label_b}", "dimension": dim, "n": len(ids),
                "note": "fast local not applicable"}
    def state(f, sid):
        if dim == "overall":
            return f[sid].get("overall_state")
        return f[sid].get("local_state")
    if dim == "local" and not ids:
        pass
    trans = collections.Counter()
    for sid in ids:
        trans[f"{state(fa, sid)}->{state(fb, sid)}"] += 1
    def is_correct(st):
        return st == "correct"
    discordant_a = sum(1 for sid in ids if is_correct(state(fa, sid))
                       and not is_correct(state(fb, sid)))
    discordant_b = sum(1 for sid in ids if not is_correct(state(fa, sid))
                       and is_correct(state(fb, sid)))
    n_disc = discordant_a + discordant_b
    if n_disc == 0:
        p = 1.0
    else:
        k = min(discordant_a, discordant_b)
        p = round(min(1.0, 2.0 * sum(math.comb(n_disc, i)
                                     for i in range(k + 1)) * (0.5 ** n_disc)), 6)
    ca = sum(1 for sid in ids if is_correct(state(fa, sid)))
    cb = sum(1 for sid in ids if is_correct(state(fb, sid)))
    diffs = []
    if ids:
        rng = random.Random(0)
        for _ in range(2000):
            samp = [rng.choice(ids) for _ in ids]
            sa = sum(1 for sid in samp if is_correct(state(fa, sid)))
            sb = sum(1 for sid in samp if is_correct(state(fb, sid)))
            diffs.append((sb - sa) / len(ids))
        diffs.sort()
    return {
        "pair": f"{label_a}->{label_b}", "dimension": dim,
        "equivalent_shared": bool(equivalent_shared),
        "n": len(ids),
        "transitions": dict(sorted(trans.items())),
        "correct_a": ca, "accuracy_a": rate(ca, len(ids)),
        "correct_b": cb, "accuracy_b": rate(cb, len(ids)),
        "delta_pp": round((cb - ca) / len(ids) * 100, 2) if ids else None,
        "fixed_n": discordant_b, "broke_n": discordant_a,
        "mcnemar_exact_p": p,
        "bootstrap_ci95_pp": ([round(diffs[int(0.025 * len(diffs))] * 100, 2),
                               round(diffs[int(0.975 * len(diffs))] * 100, 2)]
                              if diffs else None),
    }


def agent_vs_single_block(features, ids, smap, probe_pred, trufor_pred=None):
    out = {"probe_overall": {}, "trufor_local": {}}
    rows = [features[sid] for sid in ids if sid in features
            and smap.get(sid, {}).get("truth_overall") in ("Real", "Fake")]
    def compare(get_agent_correct, get_single_correct, subset):
        n = len(subset)
        both_c = agent_only = single_only = both_w = 0
        rescued_ids, introduced_ids = [], []
        for sid in subset:
            a = bool(get_agent_correct(sid))
            s = bool(get_single_correct(sid))
            if a and s:
                both_c += 1
            elif a and not s:
                agent_only += 1; rescued_ids.append(sid)
            elif s and not a:
                single_only += 1; introduced_ids.append(sid)
            else:
                both_w += 1
        return {
            "n": n, "both_correct": both_c, "agent_correct_probe_wrong_rescued": agent_only,
            "agent_wrong_single_correct_introduced": single_only, "both_wrong": both_w,
            "rescued_ids": rescued_ids, "introduced_ids": introduced_ids,
            "rescued_rate": rate(agent_only, n), "introduced_rate": rate(single_only, n),
        }
    def probe_correct(sid):
        p = probe_pred.get(sid)
        r = features.get(sid) or {}
        t = (smap.get(sid) or {}).get("truth_overall")
        return p == t
    def agent_correct(sid):
        r = features.get(sid) or {}
        t = (smap.get(sid) or {}).get("truth_overall")
        return bool(r.get("verdict_accepted") and r.get("formal_overall") == t)
    ids_lab = [sid for sid in ids if sid in features
               and smap.get(sid, {}).get("truth_overall") in ("Real", "Fake")]
    out["probe_overall"] = compare(agent_correct, probe_correct, ids_lab)
    if trufor_pred is not None:
        def local_ids_agent_correct(sid):
            r = features.get(sid) or {}
            t = (smap.get(sid) or {}).get("truth_local")
            return bool(r.get("verdict_accepted") and r.get("formal_local") == t)
        def local_probe_correct(sid):
            t = (smap.get(sid) or {}).get("truth_local")
            return trufor_pred.get(sid) == t
        ids_local = [sid for sid in ids if sid in features
                     and smap.get(sid, {}).get("truth_local") in
                     ("Tampered", "Not tampered")]
        out["trufor_local"] = compare(local_ids_agent_correct,
                                      local_probe_correct, ids_local)
    return out


def _flat_row(row):
    out = {}
    for k, v in row.items():
        if isinstance(v, (dict, list)):
            out[k] = json.dumps(v, ensure_ascii=False)
        else:
            out[k] = v
    return out


def _load_expert_records(which: str):
    p = EXP / "expert_measurements" / which / "records.jsonl"
    out = {}
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            out[str(r["sample_id"])] = r
    return out


def _prior_140_reference():
    out = {}
    p4 = FIX / "sft_data/fast_evidence_adoption_14199_4_20261225/analysis/summary_merged_valid136.json"
    d4 = jload(p4, {}) or {}
    for arm in ("A0", "A1", "A2", "A3"):
        a = ((d4.get("arms") or {}).get(arm) or {})
        v = a.get("system_formally_valid") or {}
        r = a.get("raw_model_verdict") or {}
        if v:
            out[f"140_{arm}"] = {
                "n": v.get("n"), "formal_correct": v.get("overall_correct"),
                "formal_accuracy": v.get("overall_accuracy"),
                "raw_correct": r.get("overall_correct"),
                "raw_accuracy": r.get("overall_accuracy"),
                "abstain": v.get("overall_abstain"),
                "system_failure": v.get("overall_system_failure"),
                "real_fp": v.get("real_fp"),
                "fake_correct": 0 if v.get("real_n") is None else None,
            }
    p3 = FIX / "sft_data/full_regression_14199_3_20261225/analysis/summary_merged_valid136.json"
    d3 = jload(p3, {}) or {}
    arms3 = ((d3.get("metrics") or {}).get("arms") or {})
    for arm in ("A0", "A1", "A2", "B0", "B1", "B2"):
        a = arms3.get(arm) or {}
        v = a.get("system_formally_valid") or {}
        r = a.get("raw_model_verdict") or {}
        if v:
            out[f"140_{arm}"] = {
                "n": v.get("n"), "formal_correct": v.get("overall_correct"),
                "formal_accuracy": v.get("overall_accuracy"),
                "raw_correct": r.get("overall_correct"),
                "raw_accuracy": r.get("overall_accuracy"),
                "abstain": v.get("overall_abstain"),
                "system_failure": v.get("overall_system_failure"),
                "real_fp": v.get("real_fp"),
                "local_correct": v.get("local_correct"),
                "local_accuracy": v.get("local_accuracy"),
                "local_precision": v.get("local_precision"),
                "local_recall": v.get("local_recall"),
                "local_f1": v.get("local_f1"),
                "local_tp": v.get("local_tp"), "local_fp": v.get("local_fp"),
                "local_fn": v.get("local_fn"), "local_tn": v.get("local_tn"),
                "local_abstain_rate": v.get("local_abstain_rate"),
                "loc_hit_n": v.get("loc_hit_n"),
                "loc_hit_rate": v.get("loc_hit_rate"),
                "loc_bbox_iou_mean": v.get("loc_bbox_iou_mean"),
                "loc_mask_iou_mean": v.get("loc_mask_iou_mean"),
                "both_correct": v.get("both_correct"),
            }
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    smap = load_sample_map()
    print(f"truth: {len(smap)} samples; primary250="
          f"{sum(1 for v in smap.values() if v.get('score_primary_bool'))}", flush=True)
    mask_cache = {sid: (mask_data(s) if s.get("mask_path") else None)
                  for sid, s in smap.items()}
    probe_recs = _load_expert_records("A_probe")
    trufor_recs = _load_expert_records("B_trufor")
    pim_recs = _load_expert_records("C_pim")
    pim_stage1 = pim_recs
    # ---- features ----
    features = {}
    bg01_notes_all = []
    batch_meta_cache = {}
    run_validation = {}
    for canon in CANON_GROUPS:
        recs = load_group_records(canon)
        missing = sorted(set(smap) - set(recs))
        if missing:
            raise SystemExit(f"missing records for {canon}: {len(missing)} e.g. {missing[:5]}")
        features[canon] = {}
        for sid, sample in sorted(smap.items(), key=lambda kv: kv[1].get("order") or 0):
            rec = recs[sid]
            f, notes = extract_features(canon, sid, rec, sample, mask_cache,
                                        pim_stage1=pim_stage1)
            rdir = rec.get("_batch_dir")
            if rdir and rdir not in batch_meta_cache:
                batch_meta_cache[rdir] = jload(Path(rdir) / "run_meta.json", {}) or {}
            rm = batch_meta_cache.get(rdir) or {}
            f["batch_wall_s"] = rm.get("wall_elapsed_s")
            f["batch_server_startup_s"] = rm.get("server_startup_s")
            gs = rm.get("gpu_summary") if isinstance(rm.get("gpu_summary"), dict) else {}
            peak_mb = (gs.get("peak_used_mb") or gs.get("mem_used_mb_max")
                       or gs.get("max_used_mb") or 0) if gs else 0
            f["batch_peak_vram_gb"] = (round(float(peak_mb) / 1024.0, 3)
                                       if gs else None)
            features[canon][sid] = f
            bg01_notes_all.extend(notes)
        run_validation[canon] = {
            "records": len(features[canon]),
            "unique_sample_ids": len({r["sample_id"] for r in recs.values()}),
            "prompt_hash": GROUP_PROMPT[canon],
            "mode": GROUP_MODE[canon],
        }
        print(f"features {canon}: {len(features[canon])}", flush=True)
    # batch validation summary
    for canon in CANON_GROUPS:
        vals = []
        for b in range(1, 14):
            d = EXP / GROUP_DIR[canon] / f"eval260_batch{b:02d}"
            v = jload(d / "validation.json")
            if v is None and (d / "records.json").exists():
                v = {"ok": True, "note": "validation missing"}
            vals.append(v or {"ok": False})
        run_validation[canon]["batches_ok"] = sum(1 for v in vals if v.get("ok"))
        run_validation[canon]["batches_total"] = len(vals)
        run_validation[canon]["prompt_ok"] = sum(int(v.get("prompt_ok") or 0) for v in vals)
        run_validation[canon]["initial_ok"] = sum(int(v.get("initial_ok") or 0) for v in vals)
        run_validation[canon]["final_ok"] = sum(int(v.get("final_ok") or 0) for v in vals)
        run_validation[canon]["expert_calls_cached"] = sum(
            int(v.get("expert_calls_cached") or 0) for v in vals)
        run_validation[canon]["expert_calls_uncached"] = sum(
            int(v.get("expert_calls_uncached") or 0) for v in vals)
        stage_folder = {"A1": "stage2", "A3": "stage3", "B0B2": "stage4"}[canon]
        run_validation[canon]["stage_status"] = jload(
            EXP / stage_folder / "stage_status.json", {}).get("status")
    jwrite(OUT / "run_validation_14199_7.json", run_validation)
    print("run validation", json.dumps(run_validation, ensure_ascii=False), flush=True)

    scopes = {s: scope_membership(smap, s)
              for s in ("full250", "isolated237", "cord10")}
    scope_sets = {k: set(v) for k, v in scopes.items()}

    # ---- per-image wide/long ----
    wide_rows = []
    long_rows = []
    for sid, sample in sorted(smap.items(), key=lambda kv: kv[1].get("order") or 0):
        base = {
            "sample_id": sid, "batch": sample.get("batch"),
            "order": sample.get("order"), "dataset": sample.get("dataset"),
            "group": sample.get("group"), "content": sample.get("content"),
            "content_class": sample.get("content_class"),
            "mask_kind": sample.get("mask_kind"),
            "mask_category": sample.get("mask_category"),
            "generation_method": sample.get("generation_method"),
            "edit_method": sample.get("edit_method"),
            "notes": sample.get("notes"),
            "truth_overall": sample.get("truth_overall"),
            "truth_local": sample.get("truth_local"),
            "score_primary": sample.get("score_primary_bool"),
            "in_isolated237": sample.get("in_isolated237"),
            "in_cord10": sample.get("in_cord10"),
            "sft_overlap": sample.get("sft_split_v2_train_source_overlap"),
            "history200_near": sample.get("history200_near_duplicate"),
        }
        w = dict(base)
        for disp in DISPLAY_GROUPS:
            canon = ALIAS[disp]
            f = features[canon][sid]
            # long row per display group
            lr = {**base, "display_group": disp, "canonical_group": canon,
                  **{k: v for k, v in f.items()
                     if k not in ("batch", "order", "truth_overall", "truth_local",
                                  "dataset", "group", "content", "content_class",
                                  "mask_kind", "mask_category", "notes",
                                  "generation_method", "edit_method")}}
            long_rows.append(_flat_row(lr))
            for k, v in f.items():
                if k in ("sample_id", "batch", "order", "truth_overall", "truth_local",
                         "dataset", "group", "content", "content_class", "mask_kind",
                         "mask_category", "notes", "generation_method", "edit_method",
                         "strong_candidate_rows", "bg01_mismatches",
                         "feedback_kinds", "feedback_roles", "correction_feedback_kinds",
                         "pim_roles", "pim_relation_types", "format_invalid_categories",
                         "expert_timings", "mode", "canonical_group"):
                    continue
                w[f"{disp}_{k}"] = v
            if disp in ("A1", "A3"):
                w[f"{disp}_report"] = f.get("report")
                w[f"{disp}_synthesis"] = f.get("synthesis")
            elif disp == "B0":
                w["B0_report"] = f.get("report")
                w["B0_synthesis"] = f.get("synthesis")
            elif disp == "B2":
                w["B2_report"] = f.get("report")
                w["B2_synthesis"] = f.get("synthesis")
        # change flags A1 vs A3
        a1 = features["A1"][sid]
        a3 = features["A3"][sid]
        w["A1_vs_A3_formal_changed"] = a1.get("formal_overall") != a3.get("formal_overall")
        w["A1_vs_A3_state_changed"] = a1.get("overall_state") != a3.get("overall_state")
        w["A1_vs_A3_gain"] = (a3.get("overall_state") == "correct"
                              and a1.get("overall_state") != "correct")
        w["A1_vs_A3_regression"] = (a1.get("overall_state") == "correct"
                                    and a3.get("overall_state") != "correct")
        w["B0_vs_B2_equivalent"] = True
        wide_rows.append(w)
    jwrite(OUT / "per_image_wide.json", wide_rows)
    wcsv(OUT / "per_image_wide.csv", [_flat_row(r) for r in wide_rows])
    jwrite(OUT / "per_image_long.json", long_rows)
    wcsv(OUT / "per_image_long.csv", long_rows)
    print(f"per_image written {len(wide_rows)} wide / {len(long_rows)} long", flush=True)

    # ---- scope summary + blocks ----
    scope_blocks = {}
    scope_csv = []
    for canon in CANON_GROUPS:
        scope_blocks[canon] = {}
        for scope, ids in scopes.items():
            block = compute_block(selected_rows(features[canon], ids), scope, canon)
            scope_blocks[canon][scope] = block
            row = compact_table_row("scope", scope, block)
            row["canonical_group"] = canon
            scope_csv.append(row)
    # CSV with display groups (B0/B2 reuse canonical B0B2)
    disp_scope_rows = []
    for disp in DISPLAY_GROUPS:
        canon = ALIAS[disp]
        for scope in ("full250", "isolated237", "cord10"):
            row = compact_table_row("scope", scope, scope_blocks[canon][scope])
            row["group"] = disp
            disp_scope_rows.append(row)
    wcsv(OUT / "scope_summary_250_237_cord.csv", disp_scope_rows)

    # ---- breakdowns ----
    dim_fns = {
        "dataset": lambda r: str(r.get("dataset") or "none"),
        "domain": lambda r: str(r.get("content_class") or "none"),
        "group_RGTE": lambda r: str(r.get("group") or "CORD"),
        "content": lambda r: str(r.get("content") or "none"),
        "mask_category": lambda r: str(r.get("mask_category") or "none"),
        "mask_kind": lambda r: str(r.get("mask_kind") or "none"),
        "generation_method": lambda r: str(r.get("generation_method") or "none"),
        "edit_method": lambda r: str(r.get("edit_method") or "none"),
    }
    breakdowns = {}
    breakdown_jsons = {}
    full_ids = scopes["full250"]
    for dim, fn in dim_fns.items():
        rows_all = []
        dim_json = {}
        strata = sorted({fn(features["A1"][sid]) for sid in full_ids})
        for canon in CANON_GROUPS:
            dim_json[canon] = {}
            for stratum in strata:
                ids = [sid for sid in full_ids if fn(features[canon][sid]) == stratum]
                if not ids:
                    continue
                block = compute_block(selected_rows(features[canon], ids),
                                      f"{dim}:{stratum}", canon)
                dim_json[canon][stratum] = block
                for disp in DISPLAY_GROUPS:
                    if ALIAS[disp] != canon:
                        continue
                    r = compact_table_row(dim, stratum, block)
                    r["group"] = disp
                    rows_all.append(r)
        breakdowns[dim] = dim_json
        breakdown_jsons[dim] = dim_json
        wcsv(OUT / f"{dim}_summary.csv", rows_all)
    jwrite(OUT / "breakdowns_14199_7.json", breakdown_jsons)

    # ---- agent autonomy / engineering / cost ----
    agent_json = {}
    eng_json = {}
    agent_rows, eng_rows = [], []
    for canon in CANON_GROUPS:
        agent_json[canon] = {}
        eng_json[canon] = {}
        for scope, ids in scopes.items():
            rows = selected_rows(features[canon], ids)
            ab = agent_autonomy_block(rows, scope, canon)
            eb = engineering_cost_block(rows, scope, canon)
            agent_json[canon][scope] = ab
            eng_json[canon][scope] = eb
            for disp in DISPLAY_GROUPS:
                if ALIAS[disp] == canon:
                    ar = {**ab, "group": disp}; ar.pop("scope", None)
                    agent_rows.append(_flat_row({"scope": scope, **ar}))
                    er = {**eb, "group": disp}; er.pop("scope", None)
                    eng_rows.append(_flat_row({"scope": scope, **er}))
    jwrite(OUT / "agent_autonomy_14199_7.json", agent_json)
    jwrite(OUT / "engineering_cost_14199_7.json", eng_json)
    wcsv(OUT / "agent_autonomy.csv", agent_rows)
    wcsv(OUT / "engineering_cost.csv", eng_rows)

    # ---- BG01 real-run check ----
    bg_rows = []
    for n in bg01_notes_all:
        bg_rows.append({
            "group": n["group"], "sample_id": n["sample_id"],
            "conversation_index": n["conversation_index"],
            "model_turns": n["model_turns"], "expert_calls": n["expert_calls"],
            "visible_expert_remaining": n["visible"][0],
            "visible_expert_limit": n["visible"][1],
            "visible_model_remaining": n["visible"][2],
            "visible_model_limit": n["visible"][3],
            "visible_budget": n["visible"][4],
            "visible_action": n["visible"][5],
            "actual_expert_remaining": n["actual"][0],
            "actual_model_remaining": n["actual"][2],
            "actual_budget": n["actual"][4],
            "stale_fields": n["stale_fields"], "stale": n["stale"],
        })
    wcsv(OUT / "bg01_real_run_notes.csv", bg_rows)
    wcsv(OUT / "bg01_real_run_stale.csv",
         [r for r in bg_rows if r["stale"]])
    by_group_bg = {}
    for canon in CANON_GROUPS:
        sub = [n for n in bg01_notes_all if n["group"] == canon]
        by_group_bg[canon] = {
            "n_notes": len(sub),
            "stale_notes": sum(1 for x in sub if x["stale"]),
            "expert_budget_stale": sum(1 for x in sub
                                       if "expert_calls_remaining" in x["stale_fields"]),
            "model_budget_stale": sum(1 for x in sub
                                     if "model_turns_remaining" in x["stale_fields"]),
            "budget_label_stale": sum(1 for x in sub
                                      if "budget_label" in x["stale_fields"]),
            "exhausted_action_stale": sum(1 for x in sub
                                          if "exhausted_action" in x["stale_fields"]),
            "sessions_checked": len({x["sample_id"] for x in sub}),
            "sessions_with_stale": len({x["sample_id"] for x in sub if x["stale"]}),
        }
    bg_summary = {
        "schema": "bg01_real_run_check_14199_7/1",
        "generated_at": now(),
        "scope": "all real 260x3=780 sessions; every state note delivered to model",
        "state_notes_checked": len(bg01_notes_all),
        "stale_notes": sum(1 for x in bg01_notes_all if x["stale"]),
        "expert_budget_stale": sum(1 for x in bg01_notes_all
                                   if "expert_calls_remaining" in x["stale_fields"]),
        "model_budget_stale": sum(1 for x in bg01_notes_all
                                  if "model_turns_remaining" in x["stale_fields"]),
        "budget_label_stale": sum(1 for x in bg01_notes_all
                                  if "budget_label" in x["stale_fields"]),
        "exhausted_action_stale": sum(1 for x in bg01_notes_all
                                      if "exhausted_action" in x["stale_fields"]),
        "by_group": by_group_bg,
        "definition": "Traverse delivered conversation: assistant turns and executed expert evidence tokens; compare each visible state-note budget line (experts remaining = max(0,5-executed), model turns remaining = max(0,6-model turns)).",
        "stale_examples": [x for x in bg01_notes_all if x["stale"]][:20],
    }
    jwrite(OUT / "bg01_real_run_check.json", bg_summary)
    print("BG01 real run", json.dumps({k: bg_summary[k] for k in (
        "state_notes_checked", "stale_notes", "expert_budget_stale",
        "model_budget_stale", "budget_label_stale", "exhausted_action_stale")},
        ensure_ascii=False), flush=True)

    # ---- single expert + localization + Agent vs single ----
    probe_pred = {}
    for sid, rec in probe_recs.items():
        p = (rec.get("probe") or {}).get("raw_score")
        probe_pred[sid] = "Fake" if isinstance(p, (int, float)) and p >= 0.5 else "Real"
    trufor_pred = {}
    for sid, rec in trufor_recs.items():
        s = (rec.get("trufor") or {}).get("score")
        trufor_pred[sid] = "Tampered" if isinstance(s, (int, float)) and s >= 0.5 else "Not tampered"
    single_summary = {}
    single_csv = []
    single_loc_rows = []
    single_loc_json = {}
    for scope in ("full250", "isolated237"):
        ids = scopes[scope]
        st = single_expert_tables(ids, smap, probe_recs, trufor_recs, pim_recs, mask_cache)
        loc = localization_single_tables(ids, smap, trufor_recs, pim_recs, mask_cache)
        single_summary[scope] = st
        for expert_key, expert_name in (("probe", "probe_overall"),
                                        ("trufor_local", "trufor_local"),
                                        ("pim_diagnostic", "pim_diagnostic")):
            m = st[expert_key]
            if expert_name == "pim_diagnostic":
                for nm in ("map>=0.5_high_response", "strong_candidate(mean>=0.90)"):
                    mm = m.get(nm) or {}
                    single_csv.append({
                        "expert": "pim", "metric_variant": nm,
                        "dimension": "scope", "stratum": scope, "scope": scope,
                        "n": mm.get("n"), "tp": mm.get("tp"), "fp": mm.get("fp"),
                        "fn": mm.get("fn"), "tn": mm.get("tn"),
                        "precision": mm.get("precision"), "recall": mm.get("recall"),
                        "f1": mm.get("f1"), "accuracy": mm.get("accuracy"),
                        "real_fp": mm.get("fp"), "real_fp_rate": mm.get("untampered_fp_rate"),
                        "fake_miss_rate": None,
                    })
            else:
                f = m.get("formal") if expert_key == "probe" else m
                if expert_key == "probe":
                    fm = m.get("formal") or {}
                    single_csv.append({
                        "expert": "probe", "metric_variant": "overall_score>=0.5",
                        "dimension": "scope", "stratum": scope, "scope": scope,
                        "n": fm.get("n"), "tp": fm.get("real_correct"),
                        "fp": fm.get("real_fp"), "fn": fm.get("fake_miss"),
                        "tn": fm.get("fake_n", 0) - fm.get("fake_miss", 0),
                        "precision": fm.get("fake_precision"),
                        "recall": fm.get("fake_recall"), "f1": fm.get("fake_f1"),
                        "accuracy": fm.get("accuracy"),
                        "real_fp": fm.get("real_fp"),
                        "real_fp_rate": fm.get("real_fp_rate"),
                        "fake_miss_rate": fm.get("fake_miss_rate"),
                        "real_precision": fm.get("real_precision"),
                        "real_recall": fm.get("real_recall"),
                        "real_f1": fm.get("real_f1"),
                        "fake_precision": fm.get("fake_precision"),
                        "fake_recall": fm.get("fake_recall"),
                        "fake_f1": fm.get("fake_f1"),
                        "definition": m.get("definition"),
                    })
                else:
                    single_csv.append({
                        "expert": "trufor", "metric_variant": "image_score>=0.5",
                        "dimension": "scope", "stratum": scope, "scope": scope,
                        **{k: f.get(k) for k in (
                            "n", "edited_n", "unedited_n", "tp", "fp", "fn", "tn",
                            "precision", "recall", "f1", "accuracy",
                            "tampered_detection_rate", "untampered_fp_rate")},
                        "definition": m.get("definition"),
                    })
        single_loc_json[scope] = {
            "trufor": aggregate_localization(loc["trufor"], "trufor_map"),
            "pim": aggregate_localization(loc["pim"], "pim_map"),
        }
    # single expert breakdown by dataset/domain/mask category/mask kind on full250
    loc_all = localization_single_tables(full_ids, smap, trufor_recs, pim_recs, mask_cache)
    loc_by_sid = {"trufor": {r["sample_id"]: r for r in loc_all["trufor"]},
                  "pim": {r["sample_id"]: r for r in loc_all["pim"]}}
    for dim, fn in (("dataset", lambda r: str(r.get("dataset") or "none")),
                    ("domain", lambda r: str(r.get("content_class") or "none")),
                    ("mask_category", lambda r: str(r.get("mask_category") or "none")),
                    ("mask_kind", lambda r: str(r.get("mask_kind") or "none"))):
        strata = sorted({fn(smap[sid]) for sid in full_ids})
        for stratum in strata:
            ids = [sid for sid in full_ids if fn(smap[sid]) == stratum]
            if not ids:
                continue
            st = single_expert_tables(ids, smap, probe_recs, trufor_recs, pim_recs, mask_cache)
            loc = {
                "trufor": [loc_by_sid["trufor"][sid] for sid in ids
                           if sid in loc_by_sid["trufor"]],
                "pim": [loc_by_sid["pim"][sid] for sid in ids
                        if sid in loc_by_sid["pim"]],
            }
            fm = (st.get("probe") or {}).get("formal") or {}
            if fm:
                single_csv.append({
                    "expert": "probe", "metric_variant": "overall_score>=0.5",
                    "dimension": dim, "stratum": stratum, "scope": "full250",
                    "n": fm.get("n"), "precision": fm.get("fake_precision"),
                    "recall": fm.get("fake_recall"), "f1": fm.get("fake_f1"),
                    "accuracy": fm.get("accuracy"), "real_fp": fm.get("real_fp"),
                    "real_fp_rate": fm.get("real_fp_rate"),
                    "fake_miss_rate": fm.get("fake_miss_rate"),
                    "real_precision": fm.get("real_precision"),
                    "real_recall": fm.get("real_recall"),
                    "real_f1": fm.get("real_f1"),
                    "fake_precision": fm.get("fake_precision"),
                    "fake_recall": fm.get("fake_recall"),
                    "fake_f1": fm.get("fake_f1"),
                })
            tfm = st.get("trufor_local") or {}
            if tfm and tfm.get("n"):
                single_csv.append({
                    "expert": "trufor", "metric_variant": "image_score>=0.5",
                    "dimension": dim, "stratum": stratum, "scope": "full250",
                    **{k: tfm.get(k) for k in (
                        "n", "edited_n", "unedited_n", "tp", "fp", "fn", "tn",
                        "precision", "recall", "f1", "accuracy",
                        "tampered_detection_rate", "untampered_fp_rate")},
                })
            pm = st.get("pim_diagnostic") or {}
            for nm in ("map>=0.5_high_response", "strong_candidate(mean>=0.90)"):
                mm = pm.get(nm) or {}
                single_csv.append({
                    "expert": "pim", "metric_variant": nm,
                    "dimension": dim, "stratum": stratum, "scope": "full250",
                    "n": mm.get("n"), "tp": mm.get("tp"), "fp": mm.get("fp"),
                    "fn": mm.get("fn"), "tn": mm.get("tn"),
                    "precision": mm.get("precision"), "recall": mm.get("recall"),
                    "f1": mm.get("f1"),
                    "real_fp": mm.get("fp"),
                    "real_fp_rate": mm.get("untampered_fp_rate"),
                })
            for exp_name, loc_key, map_key in (
                    ("trufor", "trufor", "trufor_map"),
                    ("pim", "pim", "pim_map")):
                agg = aggregate_localization(loc[loc_key], map_key)
                single_loc_rows.append({
                    "expert": exp_name, "dimension": dim, "stratum": stratum,
                    "scope": "full250", **agg,
                })
    for scope, d in single_loc_json.items():
        for exp in ("trufor", "pim"):
            single_loc_rows.append({
                "expert": exp, "dimension": "scope", "stratum": scope,
                "scope": scope, **d[exp],
            })
    jwrite(OUT / "single_expert_summary.json", {
        "schema": "eval260_single_expert_14199_7/1",
        "generated_at": now(),
        "definitions": {
            "probe": "raw score >= 0.5 -> Fake, else Real; existing threshold; no abstain",
            "trufor_local": "image-level score >= 0.5 -> Tampered, else Not tampered; existing threshold; no abstain",
            "pim": "map-only diagnostic: map>=0.5 high response and strong_candidate(mean>=0.90); no formal image-level score/local label; NOT a formal classifier",
            "localization": "edited images with truth mask; map>=0.5 bbox IoU / mask IoU and candidate top1 bbox IoU; missing/failed contributes 0; denominators reported separately",
        },
        "scopes": single_summary,
        "localization": single_loc_json,
    })
    wcsv(OUT / "single_expert_summary.csv", single_csv)
    jwrite(OUT / "single_expert_localization.json", single_loc_rows)
    wcsv(OUT / "single_expert_localization.csv", single_loc_rows)
    print("single expert done", flush=True)

    # Agent vs single expert
    agent_vs = {}
    rescue_rows = []
    for canon in CANON_GROUPS:
        agent_vs[canon] = {}
        for scope in ("full250", "isolated237"):
            ids = scopes[scope]
            cmp = agent_vs_single_block(
                features[canon], ids, smap, probe_pred,
                trufor_pred if canon == "B0B2" else None)
            agent_vs[canon][scope] = cmp
            for dimkey, single_key, predmap in (
                    ("probe_overall", "probe", probe_pred),
                    ("trufor_local", "trufor", trufor_pred)):
                if dimkey not in cmp:
                    continue
                for kind in ("rescued_ids", "introduced_ids"):
                    for sid in cmp[dimkey].get(kind, []):
                        f = features[canon][sid]
                        s = smap[sid]
                        rescue_rows.append({
                            "group": canon, "scope": scope,
                            "comparison": f"agent_vs_{single_key}_{dimkey.split('_')[0]}",
                            "kind": "rescued" if kind == "rescued_ids" else "introduced",
                            "sample_id": sid, "dataset": s.get("dataset"),
                            "content_class": s.get("content_class"),
                            "truth_overall": s.get("truth_overall"),
                            "truth_local": s.get("truth_local"),
                            "agent_formal_overall": f.get("formal_overall"),
                            "agent_formal_local": f.get("formal_local"),
                            "agent_verdict_accepted": f.get("verdict_accepted"),
                            "probe_score": f.get("probe_score"),
                            "trufor_score": f.get("trufor_score"),
                            "single_pred": (predmap.get(sid)
                                            if single_key == "probe"
                                            else (trufor_pred.get(sid)
                                                  if single_key == "trufor" else None)),
                            "verdict": f.get("verdict"),
                            "executed_order": f.get("executed_order_str"),
                            "report": (f.get("report") or "")[:500],
                        })
    jwrite(OUT / "agent_vs_single_expert.json", agent_vs)
    wcsv(OUT / "agent_rescue_introduced_cases.csv", rescue_rows)
    print("agent vs single done", flush=True)

    # PIM review sessions & strong evidence cases
    pim_sessions = []
    strong_sessions = []
    for canon in CANON_GROUPS:
        for scope in ("full250", "isolated237"):
            for sid in scopes[scope]:
                f = features[canon][sid]
                s = smap[sid]
                if f.get("pim_called"):
                    pim_sessions.append({
                        "group": canon, "scope": scope, "sample_id": sid,
                        "dataset": s.get("dataset"),
                        "content_class": s.get("content_class"),
                        "truth_overall": s.get("truth_overall"),
                        "truth_local": s.get("truth_local"),
                        "formal_overall": f.get("formal_overall"),
                        "formal_local": f.get("formal_local"),
                        "verdict_accepted": f.get("verdict_accepted"),
                        "pim_call_count": f.get("pim_call_count"),
                        "pim_roles": f.get("pim_roles"),
                        "pim_same_region": f.get("pim_same_region"),
                        "pim_new_candidates_n": f.get("pim_new_candidates_n"),
                        "pim_has_high_response": f.get("pim_has_high_response"),
                        "pim_strong_candidate": f.get("pim_strong_candidate"),
                        "pim_negative_evidence": f.get("pim_negative_evidence"),
                        "probe_score": f.get("probe_score"),
                        "trufor_score": f.get("trufor_score"),
                        "report": (f.get("report") or "")[:500],
                    })
                if _int(f.get("strong_candidates_n")) > 0 or f.get("high_trufor_08"):
                    strong_sessions.append({
                        "group": canon, "scope": scope, "sample_id": sid,
                        "dataset": s.get("dataset"),
                        "content_class": s.get("content_class"),
                        "truth_overall": s.get("truth_overall"),
                        "truth_local": s.get("truth_local"),
                        "formal_overall": f.get("formal_overall"),
                        "formal_local": f.get("formal_local"),
                        "verdict_accepted": f.get("verdict_accepted"),
                        "strong_candidates_n": f.get("strong_candidates_n"),
                        "strong_on_gt_n": f.get("strong_on_gt_n"),
                        "strong_off_gt_n": f.get("strong_off_gt_n"),
                        "strong_adoption_outcome": f.get("strong_adoption_outcome"),
                        "strong_on_gt_adopted": f.get("strong_on_gt_adopted"),
                        "strong_on_gt_not_adopted": f.get("strong_on_gt_not_adopted"),
                        "strong_off_gt_adopted": f.get("strong_off_gt_adopted"),
                        "high_trufor_08": f.get("high_trufor_08"),
                        "trufor_score": f.get("trufor_score"),
                        "executed_order": f.get("executed_order_str"),
                        "report": (f.get("report") or "")[:1000],
                        "strong_rows": f.get("strong_candidate_rows"),
                    })
    jwrite(OUT / "pim_review_sessions.json", pim_sessions)
    wcsv(OUT / "pim_review_sessions.csv", [
        _flat_row({k: v for k, v in r.items() if k not in ("pim_roles",)})
        for r in pim_sessions])
    jwrite(OUT / "strong_evidence_sessions.json", strong_sessions)
    wcsv(OUT / "strong_evidence_sessions.csv", [
        _flat_row({k: v for k, v in r.items() if k != "strong_rows"})
        for r in strong_sessions])
    not_adopted = [r for r in strong_sessions if r.get("strong_on_gt_not_adopted")]
    jwrite(OUT / "strong_evidence_not_adopted_cases.json", not_adopted)
    wcsv(OUT / "strong_evidence_not_adopted_cases.csv", [
        _flat_row({k: v for k, v in r.items() if k != "strong_rows"})
        for r in not_adopted])
    print(f"PIM sessions {len(pim_sessions)}, strong sessions {len(strong_sessions)}, "
          f"not_adopted {len(not_adopted)}", flush=True)

    # ---- paired comparisons ----
    paired = {}
    paired_rows = []
    def collect_changed(canon_a, canon_b, ids, pair_label, scope_name,
                        dims=("overall",)):
        out = []
        for sid in ids:
            fa = features[canon_a][sid]
            fb = features[canon_b][sid]
            changed = False
            if fa.get("formal_overall") != fb.get("formal_overall") or \
                    fa.get("raw_overall") != fb.get("raw_overall") or \
                    fa.get("overall_state") != fb.get("overall_state"):
                changed = True
            if dims and "local" in dims and (
                    fa.get("formal_local") != fb.get("formal_local")
                    or fa.get("local_state") != fb.get("local_state")):
                changed = True
            if not changed:
                continue
            s = smap[sid]
            def _class(fa, fb):
                if fb.get("overall_state") == "correct" and fa.get("overall_state") != "correct":
                    return "fixed"
                if fa.get("overall_state") == "correct" and fb.get("overall_state") != "correct":
                    return "broke"
                if fa.get("formal_overall") != fb.get("formal_overall"):
                    return "verdict_change"
                return "state_change"
            out.append({
                "pair": pair_label, "scope": scope_name, "sample_id": sid,
                "dataset": s.get("dataset"),
                "content_class": s.get("content_class"),
                "group": s.get("group"),
                "truth_overall": s.get("truth_overall"),
                "truth_local": s.get("truth_local"),
                "change_class": _class(fa, fb),
                "A_formal_overall": fa.get("formal_overall"),
                "B_formal_overall": fb.get("formal_overall"),
                "A_raw_overall": fa.get("raw_overall"),
                "B_raw_overall": fb.get("raw_overall"),
                "A_overall_state": fa.get("overall_state"),
                "B_overall_state": fb.get("overall_state"),
                "A_formal_local": fa.get("formal_local"),
                "B_formal_local": fb.get("formal_local"),
                "A_local_state": fa.get("local_state"),
                "B_local_state": fb.get("local_state"),
                "A_verdict_accepted": fa.get("verdict_accepted"),
                "B_verdict_accepted": fb.get("verdict_accepted"),
                "A_executed_order": fa.get("executed_order_str"),
                "B_executed_order": fb.get("executed_order_str"),
                "A_probe_score": fa.get("probe_score"),
                "B_probe_score": fb.get("probe_score"),
                "A_trufor_score": fa.get("trufor_score"),
                "B_trufor_score": fb.get("trufor_score"),
                "A_report": (fa.get("report") or "")[:800],
                "B_report": (fb.get("report") or "")[:800],
                "A_failure_reason": fa.get("failure_reason"),
                "B_failure_reason": fb.get("failure_reason"),
            })
        return out
    for pair_label, ca, cb, dims in (
            ("A1_vs_A3", "A1", "A3", ("overall",)),
            ("B0_vs_B2", "B0B2", "B0B2", ("overall", "local")),
            ("A1_vs_B0B2", "A1", "B0B2", ("overall",)),
            ("A3_vs_B0B2", "A3", "B0B2", ("overall",))):
        paired[pair_label] = {}
        for scope in ("full250", "isolated237"):
            ids = scopes[scope]
            blk_ov = pair_stats_block(
                features[ca], features[cb], ids, smap, ca, cb,
                dim="overall", equivalent_shared=(pair_label == "B0_vs_B2"))
            paired[pair_label][scope] = {"overall": blk_ov}
            if "local" in dims:
                paired[pair_label][scope]["local"] = pair_stats_block(
                    features[ca], features[cb], ids, smap, ca, cb,
                    dim="local", equivalent_shared=True)
            if pair_label == "A1_vs_A3":
                ch = collect_changed(ca, cb, ids, pair_label, scope)
                paired[pair_label][scope]["changed_n"] = len(ch)
                paired[pair_label][scope]["changed_rows"] = ch
                if scope == "full250":
                    paired_rows.extend(ch)
            if pair_label == "B0_vs_B2":
                paired[pair_label][scope]["changed_n"] = 0
                paired[pair_label][scope]["changed_rows"] = []
        sealed = {k: v for k, v in paired[pair_label].items()
                  if k in ("full250", "isolated237")}
        # avoid circular huge; keep changed rows only in separate files
        if pair_label == "A1_vs_A3":
            for scope in ("full250", "isolated237"):
                ch = paired[pair_label][scope].pop("changed_rows", [])
                jwrite(OUT / f"paired_changes_A1_A3_{scope}.json", ch)
            wcsv(OUT / "paired_changes_A1_A3_full250.csv", paired_rows)
        else:
            for scope in ("full250", "isolated237"):
                paired[pair_label][scope].pop("changed_rows", None)
    # CORD observation paired A1 vs A3 (no truth labels -> verdict distributions)
    cord_ids = scopes["cord10"]
    cord_cmp = []
    for sid in cord_ids:
        fa = features["A1"][sid]; fb = features["A3"][sid]
        cord_cmp.append({
            "sample_id": sid, "dataset": smap[sid].get("dataset"),
            "A1_formal_overall": fa.get("formal_overall"),
            "A3_formal_overall": fb.get("formal_overall"),
            "A1_raw_overall": fa.get("raw_overall"),
            "A3_raw_overall": fb.get("raw_overall"),
            "A1_verdict_accepted": fa.get("verdict_accepted"),
            "A3_verdict_accepted": fb.get("verdict_accepted"),
            "A1_executed_order": fa.get("executed_order_str"),
            "A3_executed_order": fb.get("executed_order_str"),
            "A1_report": fa.get("report"),
            "A3_report": fb.get("report"),
        })
    paired["A1_vs_A3"]["cord10_observation"] = cord_cmp
    jwrite(OUT / "paired_summary_14199_7.json", paired)
    # B0 vs B2 equivalence companion
    jwrite(OUT / "paired_B0_vs_B2.json", {
        "schema": "eval260_paired_B0_vs_B2_14199_7/1",
        "generated_at": now(),
        "equivalent_shared": True,
        "canonical_group": "B0B2",
        "proof": str(EXP / "stage0/proof/B0_B2_equivalence.json"),
        "result": paired["B0_vs_B2"],
        "note": "B0 and B2 are identical under unified engineering; paired differences are exactly zero; B0B2 run is shared.",
    })
    wcsv(OUT / "paired_changes_A1_A3_cord10.csv", cord_cmp)
    print("paired done", flush=True)

    # ---- summary ----
    summary = {
        "schema": "eval260_version_selection_summary_14199_7/1",
        "generated_at": now(),
        "branch": "codex/controller-objective-validation-fix",
        "base_commit": "82ac0207",
        "data": {
            "standardized_dir": str(DATA), "n": 260,
            "scopes": {k: len(v) for k, v in scopes.items()},
            "isolated237_excluded": {
                "sft_overlap_12": jload(EXP / "manifests/offline_truth_14199_7.json").get("sft_overlap_12"),
                "history200_near_duplicate_1": jload(EXP / "manifests/offline_truth_14199_7.json").get("history200_near_duplicate_1"),
            },
            "group_counts_primary250": dict(collections.Counter(
                smap[s]["group"] for s in scopes["full250"])),
        },
        "merged_groups": {"B0": "B0B2", "B2": "B0B2"},
        "run_validation": run_validation,
        "definitions": {
            "formal": "system accepted verdict only; active Uncertain is abstention; validation/format/runtime failure is system failure; all are in denominator",
            "raw": "model submitted legal label regardless of later validation; non-parseable/missing label is system failure",
            "scope_full250": "score_primary=true 250 (R70/G50/T80/E50)",
            "scope_isolated237": "full250 minus 12 SFT same-source GenImage + 1 history200 near duplicate",
            "scope_cord10": "score_primary=false CORD 10 observation, labels unavailable; not in main accuracy",
            "domain": "dataset mapping: GenImage/MNW/AutoSplice/Columbia/EditBench/FakeFlickr/COVERAGE=natural; CORD/DocTamper/AIForge-Doc-v2=document; OpenForensics/FFHQ-FM-GAN/FFHQ-FM-Diffusion=face",
            "mask_category": "request_region=mask_kind request; rectangle=edit_rectangle; true_edit_mask=edit_mask/forged/camera2/text/face_edit_region/face_region (exact mask_kind also reported)",
            "localization": "edited images with truth mask; IoU/hit computed from valid/raw suspicious_regions against truth mask; missing contributes 0; denominator reported; separate map/candidate single-expert tables",
            "local_deep_only": "deep B0B2 local metrics; fast A1/A3 local N/A",
        },
        "groups": {
            disp: {
                "canonical_group": ALIAS[disp],
                "scopes": {
                    scope: scope_blocks[ALIAS[disp]][scope]
                    for scope in ("full250", "isolated237", "cord10")
                },
            } for disp in DISPLAY_GROUPS
        },
        "breakdowns": breakdowns,
        "agent_autonomy": agent_json,
        "engineering_cost": eng_json,
        "bg01_real_run_check": bg_summary,
        "single_expert": single_summary,
        "single_expert_localization": single_loc_json,
        "agent_vs_single_expert": agent_vs,
        "paired": paired,
        "prior_140_reference": _prior_140_reference(),
        "files": {},
    }
    # self-reference listing compact outputs
    summary["files"] = sorted(p.name for p in OUT.glob("*"))
    jwrite(OUT / "summary_14199_7.json", summary)
    print("SUMMARY WRITTEN", flush=True)
    # console digest
    for disp in DISPLAY_GROUPS:
        blk = scope_blocks[ALIAS[disp]]
        print(disp, "full250",
              (blk["full250"].get("formal") or {}).get("correct"), "/",
              blk["full250"].get("n"),
              "acc", (blk["full250"].get("formal") or {}).get("accuracy"),
              "raw", (blk["full250"].get("raw") or {}).get("correct"),
              "abst", (blk["full250"].get("formal") or {}).get("abstain"),
              "sf", (blk["full250"].get("formal") or {}).get("system_failure"),
              "local_f1", (blk["full250"].get("local_formal") or {}).get("f1"),
              "iso237",
              (blk["isolated237"].get("formal") or {}).get("correct"),
              flush=True)
    print("paired A1_vs_A3 full250", json.dumps(
        paired["A1_vs_A3"]["full250"]["overall"], ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
