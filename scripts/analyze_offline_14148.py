#!/usr/bin/env python3
"""§14.148 自主调查与 PIM 调用必要性离线分析。

只读取已有代码、§14.147 16 张 C 组 records/traces/专家证据、§14.146 B 组
records、§14.141 A 组 baseline 16 / full60、§14.142 200 图结果与样本清单；
不修改运行时代码/提示词/控制器，不重新运行模型。

关键数据口径：
- §14.147 C 组 records.json 的 ``local_manipulation`` 已被最终预测覆盖，
  不能作真值；§14.141 records.json 的 ``local_manipulation`` 同样可能是
  预测覆盖。所有真值只从 samples_16.json / samples_60.json /
  samples_200.json（及 mask_path）读取。
- 项目内部 ``bbox_normalized_1000`` 顺序为 [y0, x0, y1, x1]（与
  scripts/analyze_deep_phased_14146.py 的 mask_bbox/raster_bbox_iou
  约定一致）；本脚本沿用该约定，保证与 §14.146/§14.147 数值可比。
"""
from __future__ import annotations

import csv
import json
import re
import statistics
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

import numpy as np
from PIL import Image

try:
    from scipy import stats as _scipy_stats
except Exception:  # pragma: no cover - optional for exploratory tests
    _scipy_stats = None

ROOT = Path(__file__).resolve().parent.parent
import sys
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
C_DIR = ROOT / "sft_data" / "deep_dual_investigation_14147_20261218"
B_DIR = ROOT / "sft_data" / "deep_phased_investigation_14146_20261218"
A60_DIR = ROOT / "sft_data" / "deep_review_independent_synthesis_14141_20261215" / "full60"
S60_PATH = ROOT / "sft_data" / "deep_review_delivery_14138_20261215" / "samples_60.json"
D200_DIR = ROOT / "sft_data" / "base200_full_comparison_14142_20261216"
OUT = ROOT / "sft_data" / "offline_analysis_14148_20261218"
ANA = OUT / "analysis"

# ---------------------------------------------------------------------------
# Truth manifests
# ---------------------------------------------------------------------------

def _load_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


SAMPLES_16 = {x["sample_id"]: x for x in _load_json(C_DIR / "samples_16.json")["samples"]}
SAMPLES_60_LIST = _load_json(S60_PATH)["samples"]
SAMPLES_60 = {x["sample_id"]: x for x in SAMPLES_60_LIST}
SAMPLES_200_DOC = _load_json(D200_DIR / "samples_200.json")
SAMPLES_200 = {x["sample_id"]: x for x in SAMPLES_200_DOC["samples"]}
PER_IMAGE_200 = _load_json(D200_DIR / "per_image.json")
SUMMARY_200 = _load_json(D200_DIR / "summary.json")

SHORT = {
    "mnw__Real__DIV2K_valid_HR__0858__q95": "0858",
    "autosplice__51724__authentic": "51724 authentic",
    "columbia__canonxt_kodakdcs330_sub_19__edited": "columbia sub19 edited",
    "autosplice__44747__edited": "44747 edited",
    "autosplice__67476__edited": "67476 edited",
    "autosplice__55762__edited": "55762 edited",
    "eb_gen_024_cat__original": "024 original",
    "eb_gen_024_cat__edited": "024 edited",
    "eb_gen_026_bird__original": "026 original",
    "eb_gen_026_bird__edited": "026 edited",
    "mnw__Real__DIV2K_valid_HR__0824__q95": "0824",
    "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95": "3aac Real",
    "genimage__SD15__836_sdv5_00039__q95": "SD15 836",
    "eb_gen_110_gecko__edited": "110 gecko",
    "genimage__Midjourney__303_midjourney_198__q95": "Midjourney 303",
    "autosplice__51724__edited": "51724 edited",
}

# ---------------------------------------------------------------------------
# Geometry helpers (project convention bbox=[y0,x0,y1,x1], 0..1000)
# ---------------------------------------------------------------------------

def load_mask(path: Optional[str]) -> Optional[np.ndarray]:
    if not path:
        return None
    p = Path(path)
    if not p.exists():
        return None
    arr = np.array(Image.open(p).convert("L"))
    if arr.size == 0:
        return None
    return arr > 0 if arr.max() <= 1 else arr > 127


def mask_bbox_1000(path: Optional[str]) -> Optional[List[float]]:
    m = load_mask(path)
    if m is None:
        return None
    ys, xs = np.where(m)
    if not len(ys):
        return None
    h, w = m.shape[:2]
    return [ys.min() / h * 1000, xs.min() / w * 1000,
            (ys.max() + 1) / h * 1000, (xs.max() + 1) / w * 1000]


def bbox_iou_yx(a, b) -> float:
    if not a or not b or len(a) != 4 or len(b) != 4:
        return 0.0
    ay0, ax0, ay1, ax1 = [float(v) for v in a]
    by0, bx0, by1, bx1 = [float(v) for v in b]
    inter = max(0.0, min(ay1, by1) - max(ay0, by0)) * max(
        0.0, min(ax1, bx1) - max(ax0, bx0))
    union = ((ay1 - ay0) * (ax1 - ax0)
             + (by1 - by0) * (bx1 - bx0) - inter)
    return float(inter / union) if union > 0 else 0.0


def raster_bbox_iou(bbox, mask_path: Optional[str]) -> float:
    m = load_mask(mask_path)
    if m is None or not bbox or len(bbox) != 4:
        return 0.0
    h, w = m.shape[:2]
    y0, x0, y1, x1 = [float(v) for v in bbox]
    pred = np.zeros((h, w), bool)
    ys = max(0, min(h, int(round(y0 / 1000 * h))))
    ye = max(0, min(h, int(round(y1 / 1000 * h))))
    xs = max(0, min(w, int(round(x0 / 1000 * w))))
    xe = max(0, min(w, int(round(x1 / 1000 * w))))
    pred[ys:ye, xs:xe] = True
    inter = np.logical_and(pred, m).sum()
    union = np.logical_or(pred, m).sum()
    return float(inter / union) if union else 0.0


def mask_rect_coverage(bbox, mask_path: Optional[str]) -> Optional[float]:
    """Fraction of true mask pixels inside rectangle bbox."""
    m = load_mask(mask_path)
    if m is None or not bbox or len(bbox) != 4:
        return None
    h, w = m.shape[:2]
    y0, x0, y1, x1 = [float(v) for v in bbox]
    ys = max(0, min(h, int(round(y0 / 1000 * h))))
    ye = max(0, min(h, int(round(y1 / 1000 * h))))
    xs = max(0, min(w, int(round(x0 / 1000 * w))))
    xe = max(0, min(w, int(round(x1 / 1000 * w))))
    rect = np.zeros((h, w), bool)
    rect[ys:ye, xs:xe] = True
    total = int(m.sum())
    return float(np.logical_and(rect, m).sum() / total) if total else None


def mean(vals: Iterable[Any]) -> Optional[float]:
    v = [float(x) for x in vals if x is not None]
    return round(float(np.mean(v)), 4) if v else None


def median(vals: Iterable[Any]) -> Optional[float]:
    v = [float(x) for x in vals if x is not None]
    return round(float(np.median(v)), 4) if v else None


# ---------------------------------------------------------------------------
# Candidate policy helper (reuse project single source of truth)
# ---------------------------------------------------------------------------

from state_machine.candidate_policy import candidate_strength_assessment  # noqa: E402


# ---------------------------------------------------------------------------
# C trace extraction
# ---------------------------------------------------------------------------

def parse_verdict_payload(raw: str) -> Optional[dict]:
    m = re.search(r"<verdict>\s*(\{.*?\})\s*</verdict>", raw or "", re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except Exception:
        return None


def parse_planning_fields(raw: str) -> Dict[str, str]:
    out = {}
    for key, label in [
        ("suspected_region", "Suspected Region:"),
        ("visual_observation", "Visual Observation:"),
        ("suspected_anomalies", "Suspected Anomalies:"),
        ("tool_target_hypothesis", "Tool Target & Hypothesis:"),
    ]:
        i = (raw or "").find(label)
        if i < 0:
            out[key] = ""
            continue
        i += len(label)
        end = len(raw)
        for other in ["Suspected Region:", "Visual Observation:",
                      "Suspected Anomalies:", "Tool Target & Hypothesis:",
                      "</planning>", "</reasoning>"]:
            j = raw.find(other, i)
            if j >= 0:
                end = min(end, j)
        out[key] = raw[i:end].strip()
    return out


def extract_reasoning(raw: str) -> str:
    m = re.search(r"<reasoning>(.*?)</reasoning>", raw or "", re.S)
    if m:
        return m.group(1).strip()
    return ""


def action_tags(raw: str) -> List[str]:
    tags = re.findall(r"<(call_probe|call_trufor|call_pim|finish_investigation|verdict)(?:>[^<]*</(?:call_probe|call_trufor|call_pim|finish_investigation|verdict)>)?", raw or "")
    return list(dict.fromkeys(tags))


def first_bbox_from_regions(regions) -> Optional[List[float]]:
    for reg in regions or []:
        b = reg.get("bbox") if isinstance(reg, dict) else reg
        if b and len(b) == 4:
            return [float(v) for v in b]
    return None


def get_c_evidence_summary(trace: dict) -> Dict[str, Any]:
    out = {"probe": None, "trufor": None, "pim": None}
    for e in trace.get("evidence_chain") or []:
        src = e.get("source")
        if src == "probe_dino_expert":
            out["probe"] = {
                "evidence_id": e.get("evidence_id"),
                "raw_metric": e.get("raw_metric"),
                "support": e.get("support"),
                "strength": e.get("strength"),
                "region_normalized_1000": e.get("region_normalized_1000"),
            }
        elif src == "trufor_expert":
            cands = []
            for c in e.get("candidate_regions") or []:
                ps = (c.get("per_source") or {}).get("trufor") or {}
                item = {
                    "candidate_id": c.get("candidate_id"),
                    "bbox_normalized_1000": c.get("bbox_normalized_1000"),
                    "sources": c.get("sources"),
                    "mean_response": c.get("mean_response"),
                    "reliability": c.get("reliability"),
                    "area_fraction": c.get("area_fraction"),
                    "high_response_pixels": c.get("high_response_pixels"),
                    "per_source": c.get("per_source"),
                    "policy": candidate_strength_assessment(c),
                }
                cands.append(item)
            out["trufor"] = {
                "evidence_id": e.get("evidence_id"),
                "raw_metric": e.get("raw_metric"),
                "strength": e.get("strength"),
                "support": e.get("support"),
                "map_stats": e.get("map_stats"),
                "candidate_regions": cands,
            }
        elif src == "pim_expert":
            cands = []
            for c in e.get("candidate_regions") or []:
                cands.append({
                    "candidate_id": c.get("candidate_id"),
                    "bbox_normalized_1000": c.get("bbox_normalized_1000"),
                    "sources": c.get("sources"),
                    "mean_response": c.get("mean_response"),
                    "reliability": c.get("reliability"),
                    "area_fraction": c.get("area_fraction"),
                    "high_response_pixels": c.get("high_response_pixels"),
                    "per_source": c.get("per_source"),
                    "policy": candidate_strength_assessment(c),
                })
            out["pim"] = {
                "evidence_id": e.get("evidence_id"),
                "raw_metric": e.get("raw_metric"),
                "strength": e.get("strength"),
                "support": e.get("support"),
                "map_stats": e.get("map_stats"),
                "high_response_bbox_1000": e.get("high_response_bbox_1000"),
                "high_response_source": e.get("high_response_source"),
                "candidate_regions": cands,
                "pim_region_check": e.get("pim_region_check"),
            }
    return out


def summarize_last_check(trace: dict) -> Dict[str, Any]:
    m = trace.get("metadata") or {}
    pp = m.get("phase_protocol") or {}
    returns = pp.get("review_returns") or []
    transitions = pp.get("phase_transitions") or []
    rewrites = [t for t in transitions if t.get("kind") == "last_check_rewrite_only"]
    checks = m.get("last_check_checks") or []
    return {
        "triggered": bool(checks or returns or rewrites),
        "check_events": len(checks),
        "check_kinds": [c.get("kind") for c in checks if isinstance(c, dict)],
        "returns_to_investigation": len(returns),
        "return_samples": len(returns) > 0,
        "return_details": returns,
        "rewrite_only_events": len(rewrites),
        "rewrite_only_details": [
            {k: t.get(k) for k in ["turn", "reason", "review_types", "phase"]}
            for t in rewrites],
        "return_tools_after": [],
    }


def build_c_timeline(sid: str, rec: dict, trace: dict) -> Dict[str, Any]:
    m = trace.get("metadata") or {}
    pp = m.get("phase_protocol") or {}
    model_calls = m.get("model_calls") or []
    turn_records = pp.get("turn_records") or []

    # Group model calls by turn
    by_turn: Dict[int, List[dict]] = {}
    for mc in model_calls:
        by_turn.setdefault(int(mc.get("turn") or 0), []).append(mc)

    # Evidence linked in measured-call order per tool
    ev_by_tool: Dict[str, List[dict]] = {"probe": [], "trufor": [], "pim": []}
    for e in trace.get("evidence_chain") or []:
        src = e.get("source")
        if src == "probe_dino_expert":
            ev_by_tool["probe"].append(e)
        elif src == "trufor_expert":
            ev_by_tool["trufor"].append(e)
        elif src == "pim_expert":
            ev_by_tool["pim"].append(e)
    ev_idx = {"probe": 0, "trufor": 0, "pim": 0}

    events = []
    for tr in turn_records:
        turn = int(tr.get("turn") or 0)
        mcs = by_turn.get(turn, [])
        valid = [mc for mc in mcs if mc.get("valid")]
        invalid = [mc for mc in mcs if not mc.get("valid")]
        raw = (valid[-1].get("raw_output") if valid else
               (invalid[-1].get("raw_output") if invalid else "")) or ""
        planning = parse_planning_fields(raw) if tr.get("action_type") in (
            "expert_call", "finish_investigation") else {}
        vp = parse_verdict_payload(raw) if "<verdict>" in raw else None
        ev_id = None
        tool = tr.get("tool")
        if (tr.get("action_type") == "expert_call"
                and tr.get("call_outcome") == "measured"
                and tool in ev_by_tool):
            lst = ev_by_tool[tool]
            if ev_idx[tool] < len(lst):
                ev_id = lst[ev_idx[tool]].get("evidence_id")
                ev_idx[tool] += 1
        ev = {
            "turn": turn,
            "phase": tr.get("phase"),
            "context": tr.get("context"),
            "active_review": tr.get("active_review"),
            "action_type": tr.get("action_type"),
            "tool": tool,
            "call_outcome": tr.get("call_outcome"),
            "verdict": tr.get("verdict") if tr.get("verdict") else (
                vp.get("verdict") if vp else None),
            "local": vp.get("local_manipulation") if vp else None,
            "local_pred": (vp.get("local_manipulation") if vp else None),
            "bboxes": ([r.get("bbox") for r in (vp.get("suspicious_regions") or [])
                        if isinstance(r, dict)] if vp else None),
            "certainty": vp.get("certainty") if vp else None,
            "evidence_id": ev_id,
            "format_retries": len(invalid),
            "format_errors": [mc.get("format_error") for mc in invalid],
            "raw_output": raw,
            "planning": planning,
            "reasoning": extract_reasoning(raw),
            "verdict_payload": vp,
        }
        events.append(ev)

    # Formal verdict sequence (valid final protocol calls)
    verdicts = []
    for ev in events:
        if ev["verdict_payload"] is not None:
            verdicts.append({
                "turn": ev["turn"], "context": ev["context"],
                "verdict": ev["verdict_payload"].get("verdict"),
                "local": ev["verdict_payload"].get("local_manipulation"),
                "certainty": ev["verdict_payload"].get("certainty"),
                "bboxes": ev["bboxes"],
            })
    first_verdict = verdicts[0] if verdicts else None
    first_formal_turn = first_verdict["turn"] if first_verdict else None
    finish_reasons = pp.get("finish_investigation_reasons") or []
    first_finish_turn = finish_reasons[0].get("turn") if finish_reasons else None

    # Classify expert calls
    expert_calls = []
    for ev in events:
        if ev["action_type"] != "expert_call":
            continue
        timing = "proactive_before_first_verdict"
        if first_formal_turn is not None and ev["turn"] > first_formal_turn:
            timing = "post_first_verdict_after_last_check"
        elif ev["turn"] == first_formal_turn:
            timing = "same_turn_as_verdict"
        rationale = (ev["planning"].get("tool_target_hypothesis")
                     or extract_reasoning(ev["raw_output"]))
        expert_calls.append({
            "turn": ev["turn"], "tool": ev["tool"],
            "outcome": ev["call_outcome"], "evidence_id": ev["evidence_id"],
            "context": ev["context"], "timing": timing,
            "format_retries": ev["format_retries"],
            "suspected_region": ev["planning"].get("suspected_region"),
            "hypothesis": ev["planning"].get("tool_target_hypothesis"),
            "rationale": rationale,
            "raw_output": ev["raw_output"],
        })

    # All actual measured calls (turns may share? no)
    measured_order = [c["tool"] for c in expert_calls
                      if c["outcome"] == "measured"]
    dup_skipped = [c for c in expert_calls if c["outcome"] == "duplicate_skipped"]

    # Finish events
    finishes = []
    for f in finish_reasons:
        finishes.append({
            "turn": f.get("turn"), "reason": f.get("reason"),
            "phase_before": f.get("phase_before"),
            "phase_after": f.get("phase_after"),
            "measured_tools": f.get("measured_tools"),
            "evidence_ids": f.get("evidence_ids"),
        })

    # LAST CHECK
    lc = summarize_last_check(trace)
    # Tools called after each return
    for rr in lc["return_details"]:
        rturn = rr.get("turn")
        after = [c["tool"] for c in expert_calls
                 if rturn is not None and c["turn"] > rturn]
        rr["tools_called_later"] = after

    # Evidence summary
    evsum = get_c_evidence_summary(trace)

    # PIM call information
    pim_call = next((c for c in expert_calls if c["tool"] == "pim"), None)
    pim_evidence = evsum.get("pim")
    pim_pre_calls = []
    if pim_call:
        for c in expert_calls:
            if c["turn"] < pim_call["turn"] and c["outcome"] == "measured":
                pim_pre_calls.append({"turn": c["turn"], "tool": c["tool"],
                                       "evidence_id": c["evidence_id"]})
    trufor_ev = evsum.get("trufor")
    trufor_cands = (trufor_ev or {}).get("candidate_regions") or []
    strong_cands = [c for c in trufor_cands
                    if (c.get("policy") or {}).get("strong_candidate")]
    hr_lr_cands = []
    for c in trufor_cands:
        m_resp = c.get("mean_response")
        rel = c.get("reliability")
        if m_resp is not None and m_resp >= 0.75 and (
                rel is None or rel < 0.60):
            hr_lr_cands.append(c)
    high_resp_cands = [c for c in trufor_cands
                       if c.get("mean_response") is not None
                       and c.get("mean_response") >= 0.75]

    # PIM request / response summary
    pim_check = (pim_evidence or {}).get("pim_region_check") or {}
    merged_with_pim = [c for c in ((pim_evidence or {}).get("candidate_regions") or [])
                       if "pim" in (c.get("sources") or [])]
    pim_own_cands = [c for c in ((pim_evidence or {}).get("candidate_regions") or [])
                     if (c.get("sources") or []) == ["pim"]]

    return {
        "sample_id": sid,
        "events": events,
        "verdict_sequence": verdicts,
        "first_formal_verdict": first_verdict,
        "first_finish_turn": first_finish_turn,
        "finishes": finishes,
        "expert_calls": expert_calls,
        "pim_call": pim_call,
        "pim_pre_calls": pim_pre_calls,
        "measured_order": measured_order,
        "duplicate_skipped": dup_skipped,
        "format_retry_attempts": sum(1 for mc in model_calls if not mc.get("valid")),
        "last_check": lc,
        "evidence": evsum,
        "trufor_candidates": trufor_cands,
        "trufor_strong_candidates": strong_cands,
        "trufor_high_resp_low_rel_candidates": hr_lr_cands,
        "trufor_high_resp_candidates": high_resp_cands,
        "pim_check": pim_check,
        "pim_merged_candidates": merged_with_pim,
        "pim_own_candidates": pim_own_cands,
        "final_record": {
            "verdict": rec.get("verdict"),
            "local_manipulation_pred": rec.get("local_manipulation"),
            "local_manipulation_field_note": "records.json local_manipulation is prediction, not truth",
            "suspicious_regions": rec.get("suspicious_regions"),
            "verdict_status": rec.get("verdict_status"),
            "verdict_validation_failed": rec.get("verdict_validation_failed"),
            "first_tool": rec.get("first_tool"),
            "executed_order": rec.get("executed_order"),
            "expert_calls": rec.get("expert_calls"),
            "model_turns": rec.get("model_turns"),
        },
    }


def _record_prediction(rec: dict) -> Dict[str, Any]:
    return {
        "verdict": rec.get("verdict"),
        "local": rec.get("local_manipulation"),
        "first_tool": rec.get("first_tool"),
        "order": rec.get("executed_order") or [],
        "expert_calls": rec.get("expert_calls"),
        "model_turns": rec.get("model_turns"),
        "pim_called": bool(rec.get("pim_called")
                           or "pim" in (rec.get("executed_order") or [])),
        "suspicious_regions": rec.get("suspicious_regions"),
        "trace_path": rec.get("trace_path"),
    }


# ---------------------------------------------------------------------------
# A/B/C per-sample joined table
# ---------------------------------------------------------------------------

def build_c_rows() -> (List[dict], Dict[str, dict]):
    c_records = _load_json(C_DIR / "records.json")
    a_records = {r["sample_id"]: r for r in _load_json(C_DIR / "baseline_16.json")["records"]}
    b_records = {r["sample_id"]: r for r in _load_json(B_DIR / "records.json")}
    rows = []
    details = {}
    for rec in c_records:
        sid = rec["sample_id"]
        s = SAMPLES_16[sid]
        trace = _load_json(ROOT / rec["trace_path"])
        t = build_c_timeline(sid, rec, trace)
        details[sid] = t
        edited = bool(s.get("mask_path"))
        mask_path = s.get("mask_path")
        mask_bbox = mask_bbox_1000(mask_path) if edited else None
        mask = load_mask(mask_path) if edited else None
        mask_fraction = float(mask.mean()) if mask is not None else None

        # C final bbox / localization
        c_local = rec.get("local_manipulation")
        c_verdict = rec.get("verdict")
        c_pred_bbox = first_bbox_from_regions(rec.get("suspicious_regions"))
        def metric_for(rec_arm: dict):
            pb = first_bbox_from_regions(rec_arm.get("suspicious_regions"))
            local_pred = rec_arm.get("local_manipulation")
            # Match §14.147 summary convention: final localization counted only for Tampered
            scored_bbox = pb if local_pred == "Tampered" else None
            return {
                "verdict": rec_arm.get("verdict"),
                "local": local_pred,
                "pred_bbox": pb,
                "iou_bbox": round(bbox_iou_yx(scored_bbox, mask_bbox), 4)
                if (edited and scored_bbox and mask_bbox) else (0.0 if edited else None),
                "iou_pixel": round(raster_bbox_iou(scored_bbox, mask_path), 4)
                if (edited and scored_bbox) else (0.0 if edited else None),
                "retained_region_iou_bbox": round(bbox_iou_yx(pb, mask_bbox), 4)
                if (edited and pb and mask_bbox) else None,
                "retained_region_iou_pixel": round(raster_bbox_iou(pb, mask_path), 4)
                if (edited and pb) else None,
            }
        a_metric = metric_for(a_records[sid])
        b_metric = metric_for(b_records[sid])
        c_metric = metric_for(rec)

        # TruFor top candidate localization
        tf_top = None
        if t["trufor_candidates"]:
            tf_top = max(t["trufor_candidates"],
                         key=lambda c: c.get("mean_response") or 0)
        tf_top_iou = None
        if edited and tf_top and tf_top.get("bbox_normalized_1000") and mask_path:
            tf_top_iou = {
                "iou_bbox": round(bbox_iou_yx(tf_top["bbox_normalized_1000"], mask_bbox), 4),
                "iou_pixel": round(raster_bbox_iou(tf_top["bbox_normalized_1000"], mask_path), 4),
            }
        # PIM merged candidate best localization
        pim_merged_iou = []
        for c in t["pim_merged_candidates"]:
            bb = c.get("bbox_normalized_1000")
            if edited and bb and mask_path:
                pim_merged_iou.append({
                    "candidate_id": c.get("candidate_id"),
                    "bbox": bb, "mean": c.get("mean_response"),
                    "reliability": c.get("reliability"),
                    "iou_bbox": round(bbox_iou_yx(bb, mask_bbox), 4),
                    "iou_pixel": round(raster_bbox_iou(bb, mask_path), 4),
                    "mask_coverage": round(mask_rect_coverage(bb, mask_path) or 0.0, 4),
                })
        pim_ev = t["evidence"].get("pim") or {}
        pim_actual_high = ((t["pim_check"] or {}).get("actual_high_response") or {})
        pim_actual_metrics = None
        if edited and pim_actual_high.get("bbox_normalized_1000") and mask_path:
            ab = pim_actual_high["bbox_normalized_1000"]
            pim_actual_metrics = {
                "bbox": ab,
                "iou_bbox": round(bbox_iou_yx(ab, mask_bbox), 4),
                "iou_pixel": round(raster_bbox_iou(ab, mask_path), 4),
                "mask_coverage_by_bbox": round(mask_rect_coverage(ab, mask_path) or 0.0, 4),
            }

        # PIM request region summary
        req = (t["pim_check"] or {}).get("requested_region")
        prior = (t["pim_check"] or {}).get("prior_candidate_regions") or []
        indep = (t["pim_check"] or {}).get("independent_candidates") or []
        same_region_any = bool((req or {}).get("same_region_support")
                               or any(p.get("same_region_support") for p in prior))
        req_support = (req or {}).get("same_region_support")
        # If no model bbox, prior candidate responses may show PIM response at old candidates
        prior_summary = [{
            "candidate_id": p.get("candidate_id"),
            "bbox": p.get("bbox"),
            "mean_response": p.get("mean_response"),
            "peak_response": p.get("peak_response"),
            "high_response_fraction": p.get("high_response_fraction"),
            "same_region_support": p.get("same_region_support"),
        } for p in prior]

        # LAST CHECK impact summary: did any tool run after a return, etc.
        lc = t["last_check"]
        returns = lc["return_details"]
        after_lc_tools = []
        for rr in returns:
            after_lc_tools.extend(rr.get("tools_called_later") or [])
        # First formal verdict vs final verdict
        ffv = t["first_formal_verdict"]
        final_verdict = {"verdict": c_verdict, "local": c_local}

        # Truth correctness
        truth_local = s.get("local_manipulation")
        truth_label = s.get("label")

        def acc(pred):
            v = pred.get("verdict")
            l = pred.get("local")
            return {
                "overall_correct": v == truth_label,
                "local_correct": l == truth_local,
                "both_correct": (v == truth_label and l == truth_local),
                "overall_abstain": v == "Uncertain",
                "local_abstain": l == "Uncertain",
                "local_fp": (truth_local == "Not tampered" and l == "Tampered"),
                "local_tp": (truth_local == "Tampered" and l == "Tampered"),
            }
        for arm, metric in [("A", a_metric), ("B", b_metric), ("C", c_metric)]:
            metric.update(acc(metric))

        row = {
            "sample_id": sid,
            "short": SHORT.get(sid, sid),
            "dataset": s.get("dataset"),
            "group": s.get("group"),
            "class": s.get("class"),
            "label": truth_label,
            "truth_local": truth_local,
            "edited": edited,
            "mask_fraction": round(mask_fraction, 4) if mask_fraction is not None else None,
            "mask_bbox": [round(v, 2) for v in mask_bbox] if mask_bbox else None,
            "A": a_metric,
            "B": b_metric,
            "C": c_metric,
            "A_order": a_records[sid].get("executed_order") or [],
            "B_order": b_records[sid].get("executed_order") or [],
            "C_first_formal_verdict": ffv,
            "C_final": final_verdict,
            "C_expert_order_measured": t["measured_order"],
            "C_first_tool": (t["expert_calls"][0]["tool"] if t["expert_calls"] else None),
            "C_pim_call_turn": (t["pim_call"]["turn"] if t["pim_call"] else None),
            "C_pim_timing": (t["pim_call"]["timing"] if t["pim_call"] else None),
            "C_pim_rationale": ((t["pim_call"].get("rationale")
                                 or t["pim_call"].get("hypothesis"))
                                if t["pim_call"] else None),
            "C_pim_raw_output": (t["pim_call"]["raw_output"] if t["pim_call"] else None),
            "C_pim_pre_calls": t["pim_pre_calls"],
            "C_last_check": {
                "triggered": lc["triggered"],
                "check_events": lc["check_events"],
                "check_kinds": lc["check_kinds"],
                "returns_to_investigation": lc["returns_to_investigation"],
                "rewrite_only_events": lc["rewrite_only_events"],
                "tools_after_return": sorted(set(after_lc_tools)),
                "return_turns": [r.get("turn") for r in returns],
                "rewrite_turns": [r.get("turn") for r in lc["rewrite_only_details"]],
            },
            "C_format_retries": t["format_retry_attempts"],
            "C_duplicate_skipped": len(t["duplicate_skipped"]),
            "C_proactive_pim": bool(t["pim_call"]
                                    and t["pim_call"]["timing"]
                                    == "proactive_before_first_verdict"),
            "C_post_lc_pim": bool(t["pim_call"]
                                  and t["pim_call"]["timing"]
                                  == "post_first_verdict_after_last_check"),
            "expert_signals": {
                "probe_score": (t["evidence"].get("probe") or {}).get("raw_metric"),
                "trufor_score": (t["evidence"].get("trufor") or {}).get("raw_metric"),
                "trufor_candidates": [{
                    "candidate_id": c.get("candidate_id"),
                    "bbox": c.get("bbox_normalized_1000"),
                    "mean_response": c.get("mean_response"),
                    "reliability": c.get("reliability"),
                    "area_fraction": c.get("area_fraction"),
                    "sources": c.get("sources"),
                    "strong_candidate": (c.get("policy") or {}).get("strong_candidate"),
                    "strength_basis": (c.get("policy") or {}).get("strength_basis"),
                } for c in t["trufor_candidates"]],
                "trufor_strong_count": len(t["trufor_strong_candidates"]),
                "trufor_high_resp_low_rel_count": len(t["trufor_high_resp_low_rel_candidates"]),
                "trufor_high_resp_count": len(t["trufor_high_resp_candidates"]),
                "trufor_top_candidate": {
                    "candidate_id": tf_top.get("candidate_id"),
                    "bbox": tf_top.get("bbox_normalized_1000"),
                    "mean_response": tf_top.get("mean_response"),
                    "reliability": tf_top.get("reliability"),
                } if tf_top else None,
                "trufor_top_candidate_iou": tf_top_iou,
                "trufor_map_stats": (t["evidence"].get("trufor") or {}).get("map_stats"),
                "pim_map_stats": pim_ev.get("map_stats"),
                "pim_high_response_bbox": pim_ev.get("high_response_bbox_1000"),
                "pim_requested_region": req,
                "pim_prior_candidate_regions": prior_summary,
                "pim_independent_candidates": indep,
                "pim_independent_details": (t["pim_check"] or {}).get("independent_candidate_details") or [],
                "pim_actual_high_response": pim_actual_high,
                "pim_actual_high_metrics": pim_actual_metrics,
                "pim_merged_candidates": [{
                    "candidate_id": c.get("candidate_id"),
                    "bbox": c.get("bbox_normalized_1000"),
                    "sources": c.get("sources"),
                    "mean_response": c.get("mean_response"),
                    "reliability": c.get("reliability"),
                    "per_source": c.get("per_source"),
                } for c in t["pim_merged_candidates"]],
                "pim_merged_localization": pim_merged_iou,
                "pim_same_region_any": same_region_any,
                "pim_request_same_region_support": req_support,
                "pim_prior_same_region_count": sum(1 for p in prior if p.get("same_region_support")),
                "pim_own_candidate_count": len(t["pim_own_candidates"]),
            },
        }
        rows.append(row)
    return rows, details


# ---------------------------------------------------------------------------
# Difficulty comparison helpers
# ---------------------------------------------------------------------------

def _band_probe(x: Optional[float]) -> str:
    if x is None:
        return "na"
    if x < 0.2:
        return "[0,.2)"
    if x < 0.4:
        return "[.2,.4)"
    if x < 0.6:
        return "[.4,.6)"
    if x < 0.8:
        return "[.6,.8)"
    return "[.8,1]"


def _truth_from_samples(sample: dict) -> dict:
    return {
        "dataset": sample.get("dataset"),
        "label": sample.get("label"),
        "truth_local": sample.get("local_manipulation"),
        "edited": bool(sample.get("mask_path")),
        "mask_fraction": sample.get("mask_fraction"),
        "group": sample.get("group"),
        "class": sample.get("class"),
    }


def _extract_full60_rows() -> List[dict]:
    recs = (_load_json(A60_DIR / "batch1" / "records.json")
            + _load_json(A60_DIR / "batch2" / "records.json"))
    s16ids = set(SAMPLES_16.keys())
    rows = []
    for rec in recs:
        sid = rec["sample_id"]
        ss = SAMPLES_60[sid]
        trace = _load_json(ROOT / rec["trace_path"])
        m = trace.get("metadata") or {}
        ev = get_c_evidence_summary(trace)
        tf = ev.get("trufor") or {}
        cands = tf.get("candidate_regions") or []
        own = [c for c in cands if "trufor" in (c.get("sources") or [])]
        # top by mean response
        top = max(own, key=lambda c: c.get("mean_response") or 0) if own else None
        mask_path = ss.get("mask_path")
        edited = bool(mask_path)
        mb = mask_bbox_1000(mask_path) if edited else None
        top_iou = None
        if edited and top and top.get("bbox_normalized_1000"):
            top_iou = {
                "iou_bbox": round(bbox_iou_yx(top["bbox_normalized_1000"], mb), 4),
                "iou_pixel": round(raster_bbox_iou(top["bbox_normalized_1000"], mask_path), 4),
            }
        pim_check = rec.get("pim_region_check") or {}
        req = pim_check.get("requested_region") if isinstance(pim_check, dict) else None
        prior = (pim_check.get("prior_candidate_regions") or []) if isinstance(pim_check, dict) else []
        pim_same = bool((req or {}).get("same_region_support")
                        or any(p.get("same_region_support") for p in prior))
        pim_indep = len(pim_check.get("independent_candidates") or []) if isinstance(pim_check, dict) else 0
        pim_called = bool(rec.get("pim_called")
                          or "pim" in (rec.get("executed_order") or []))
        pb = first_bbox_from_regions(rec.get("suspicious_regions"))
        pred_local = rec.get("local_manipulation")
        scored_bbox = pb if pred_local == "Tampered" else None
        iou_b = (round(bbox_iou_yx(scored_bbox, mb), 4)
                 if (edited and scored_bbox and mb) else (0.0 if edited else None))
        iou_p = (round(raster_bbox_iou(scored_bbox, mask_path), 4)
                 if (edited and scored_bbox) else (0.0 if edited else None))
        last_checks = rec.get("last_check_checks") or []
        rows.append({
            "sample_id": sid,
            "in16": sid in s16ids,
            "short": SHORT.get(sid, sid),
            "dataset": ss.get("dataset"),
            "label": ss.get("label"),
            "truth_local": ss.get("local_manipulation"),
            "edited": edited,
            "mask_fraction": ss.get("mask_fraction"),
            "probe_score": rec.get("probe_score"),
            "trufor_score": rec.get("trufor_score"),
            "trufor_map_stats": tf.get("map_stats"),
            "trufor_candidates": [{
                "candidate_id": c.get("candidate_id"),
                "bbox": c.get("bbox_normalized_1000"),
                "mean_response": c.get("mean_response"),
                "reliability": c.get("reliability"),
                "sources": c.get("sources"),
                "policy": c.get("policy"),
                "strong_candidate": (c.get("policy") or {}).get("strong_candidate"),
            } for c in cands],
            "trufor_own_count": len(own),
            "trufor_top": {
                "mean_response": top.get("mean_response"),
                "reliability": top.get("reliability"),
                "bbox": top.get("bbox_normalized_1000"),
            } if top else None,
            "trufor_top_iou": top_iou,
            "trufor_map_hit": (top_iou.get("iou_pixel") >= 0.1) if top_iou else False,
            "first_tool": rec.get("first_tool"),
            "order": rec.get("executed_order") or [],
            "expert_calls": rec.get("expert_calls"),
            "model_turns": rec.get("model_turns"),
            "pim_called": pim_called,
            "pim_region_check": pim_check,
            "pim_same_region": pim_same,
            "pim_independent_candidates": pim_indep,
            "last_check_n": len(last_checks),
            "last_check_kinds": [c.get("kind") for c in last_checks if isinstance(c, dict)],
            "pred_overall": rec.get("verdict"),
            "pred_local": pred_local,
            "overall_correct": rec.get("verdict") == ss.get("label"),
            "local_correct": pred_local == ss.get("local_manipulation"),
            "both_correct": (rec.get("verdict") == ss.get("label")
                             and pred_local == ss.get("local_manipulation")),
            "iou_bbox": iou_b,
            "iou_pixel": iou_p,
            "pred_bbox": pb,
            "trace_path": rec["trace_path"],
        })
    return rows


def _stats_block(rows: List[dict], label: str = "") -> Dict[str, Any]:
    n = len(rows)
    edited = [r for r in rows if r["edited"]]
    unedited = [r for r in rows if not r["edited"]]
    tampered = [r for r in rows if r["truth_local"] == "Tampered"]
    not_tamp = [r for r in rows if r["truth_local"] == "Not tampered"]
    probes = [r["probe_score"] for r in rows if r.get("probe_score") is not None]
    trufors = [r["trufor_score"] for r in rows if r.get("trufor_score") is not None]

    # candidate-level TruFor stats (own TruFor source only)
    own_cands = []
    for r in rows:
        for c in r.get("trufor_candidates") or []:
            if "trufor" in (c.get("sources") or []):
                own_cands.append(c)

    def c_resp(c):
        return c.get("mean_response")

    def c_rel(c):
        return c.get("reliability")

    high_cands = [c for c in own_cands if (c_resp(c) or 0) >= 0.75]
    strong_cands = [c for c in own_cands if (c.get("policy") or {}).get("strong_candidate")]
    hr_lr_cands = [c for c in own_cands if (c_resp(c) or 0) >= 0.75
                   and (c_rel(c) is None or c_rel(c) < 0.60)]

    def sample_has(pred):
        return sum(1 for r in rows if any(pred(c) for c in (r.get("trufor_candidates") or [])
                                          if "trufor" in (c.get("sources") or [])))
    # Map stats
    ms_list = [r["trufor_map_stats"] for r in rows if r.get("trufor_map_stats")]
    # Expert local prediction (TruFor image score >= 0.5)
    tf_tp = sum(1 for r in tampered if (r.get("trufor_score") or 0) >= 0.5)
    tf_fp = sum(1 for r in not_tamp if (r.get("trufor_score") or 0) >= 0.5)
    tf_fn = sum(1 for r in tampered if (r.get("trufor_score") or 0) < 0.5)
    tf_tn = sum(1 for r in not_tamp if (r.get("trufor_score") or 0) < 0.5)
    top_ious = [r["trufor_top_iou"]["iou_pixel"] for r in edited
                if r.get("trufor_top_iou")]
    pim_called_rows = [r for r in rows if r.get("pim_called")]
    pim_same_rows = [r for r in pim_called_rows if r.get("pim_same_region")]

    block = {
        "label": label,
        "n": n,
        "edited_n": len(edited),
        "unedited_n": len(unedited),
        "fake_n": sum(1 for r in rows if r["label"] == "Fake"),
        "real_n": sum(1 for r in rows if r["label"] == "Real"),
        "tampered_n": len(tampered),
        "not_tampered_n": len(not_tamp),
        "dataset_counts": dict(Counter(r["dataset"] for r in rows)),
        "class_counts": dict(Counter(r.get("class") for r in rows)),
        "probe_bands": dict(Counter(_band_probe(x) for x in probes)),
        "probe_borderline_0.4_0.6_n": sum(1 for x in probes if 0.4 <= x < 0.6),
        "probe_borderline_0.4_0.6_rate": round(sum(1 for x in probes if 0.4 <= x < 0.6) / len(probes), 4) if probes else None,
        "probe_mean": mean(probes),
        "probe_median": median(probes),
        "trufor_score_mean": mean(trufors),
        "trufor_score_median": median(trufors),
        "trufor_score_ge_0.5_n": sum(1 for x in trufors if x >= 0.5),
        "trufor_score_ge_0.4_n": sum(1 for x in trufors if x >= 0.4),
        "trufor_candidate_count": len(own_cands),
        "trufor_candidates_per_sample": round(len(own_cands) / n, 2) if n else None,
        "trufor_multi_candidate_samples": sum(1 for r in rows if len([c for c in (r.get("trufor_candidates") or [])
                                                                     if "trufor" in (c.get("sources") or [])]) > 1),
        "trufor_multi_candidate_rate": round(sum(1 for r in rows if len([c for c in (r.get("trufor_candidates") or [])
                                                                         if "trufor" in (c.get("sources") or [])]) > 1) / n, 4) if n else None,
        "trufor_cand_response_mean": mean(c_resp(c) for c in own_cands),
        "trufor_cand_response_median": median(c_resp(c) for c in own_cands),
        "trufor_cand_reliability_mean": mean(c_rel(c) for c in own_cands),
        "trufor_cand_reliability_median": median(c_rel(c) for c in own_cands),
        "trufor_cand_response_ge_0.75_n": len(high_cands),
        "trufor_cand_response_ge_0.75_rate": round(len(high_cands) / len(own_cands), 4) if own_cands else None,
        "trufor_strong_candidates_n": len(strong_cands),
        "trufor_strong_samples_n": sample_has(lambda c: (c.get("policy") or {}).get("strong_candidate")),
        "trufor_strong_samples_rate": round(sample_has(lambda c: (c.get("policy") or {}).get("strong_candidate")) / n, 4) if n else None,
        "trufor_high_resp_low_rel_candidates_n": len(hr_lr_cands),
        "trufor_high_resp_low_rel_candidate_rate": round(len(hr_lr_cands) / len(own_cands), 4) if own_cands else None,
        "trufor_high_resp_low_rel_samples_n": sample_has(lambda c: (c_resp(c) or 0) >= 0.75 and (c_rel(c) is None or c_rel(c) < 0.60)),
        "trufor_high_resp_low_rel_samples_rate": round(sample_has(lambda c: (c_resp(c) or 0) >= 0.75 and (c_rel(c) is None or c_rel(c) < 0.60)) / n, 4) if n else None,
        "trufor_map_peak_mean": mean(x.get("anomaly_peak") for x in ms_list),
        "trufor_map_high_fraction_mean": mean(x.get("high_response_fraction") for x in ms_list),
        "trufor_map_confidence_mean": mean(x.get("confidence_mean") for x in ms_list),
        "trufor_map_low_confidence_fraction_mean": mean(x.get("low_confidence_fraction") for x in ms_list),
        "trufor_local_expert_error": {
            "tp": tf_tp, "fp": tf_fp, "fn": tf_fn, "tn": tf_tn,
            "error_n": tf_fp + tf_fn,
            "error_rate": round((tf_fp + tf_fn) / n, 4) if n else None,
            "edited_miss_rate": round(tf_fn / len(tampered), 4) if tampered else None,
            "unedited_fp_rate": round(tf_fp / len(not_tamp), 4) if not_tamp else None,
        },
        "trufor_top_candidate_loc_edited": {
            "n": len(top_ious),
            "iou_pixel_mean": round(float(np.mean(top_ious)), 4) if top_ious else None,
            "iou_pixel_median": round(float(np.median(top_ious)), 4) if top_ious else None,
            "hit_iou_ge_0.1_n": sum(1 for v in top_ious if v >= 0.1),
            "hit_iou_ge_0.1_rate": round(sum(1 for v in top_ious if v >= 0.1) / len(top_ious), 4) if top_ious else None,
            "miss_iou_lt_0.1_rate": round(sum(1 for v in top_ious if v < 0.1) / len(top_ious), 4) if top_ious else None,
        },
        "pim_called_n": len(pim_called_rows),
        "pim_called_rate": round(len(pim_called_rows) / n, 4) if n else None,
        "pim_same_region_n": len(pim_same_rows),
        "pim_same_region_rate_among_called": round(len(pim_same_rows) / len(pim_called_rows), 4) if pim_called_rows else None,
        "pim_independent_candidates_total": sum(r.get("pim_independent_candidates") or 0 for r in rows),
        "first_tool_counts": dict(Counter(r.get("first_tool") for r in rows)),
        "expert_call_count_dist": dict(Counter(r.get("expert_calls") for r in rows)),
        "three_expert_n": sum(1 for r in rows if (r.get("expert_calls") or 0) >= 3),
        "three_expert_rate": round(sum(1 for r in rows if (r.get("expert_calls") or 0) >= 3) / n, 4) if n else None,
        "single_expert_n": sum(1 for r in rows if (r.get("expert_calls") or 0) == 1),
        "mean_model_turns": mean(r.get("model_turns") for r in rows),
        "last_check_samples_n": sum(1 for r in rows if (r.get("last_check_n") or 0) > 0),
        "last_check_events_total": sum(r.get("last_check_n") or 0 for r in rows),
        "last_check_kinds": dict(Counter(k for r in rows for k in (r.get("last_check_kinds") or []))),
        "overall_correct_n": sum(1 for r in rows if r.get("overall_correct")),
        "overall_correct_rate": round(sum(1 for r in rows if r.get("overall_correct")) / n, 4) if n else None,
        "overall_abstain_n": sum(1 for r in rows if r.get("pred_overall") == "Uncertain"),
        "real_fp_n": sum(1 for r in rows if r["label"] == "Real" and r.get("pred_overall") == "Fake"),
        "fake_detected_n": sum(1 for r in rows if r["label"] == "Fake" and r.get("pred_overall") == "Fake"),
        "local_correct_n": sum(1 for r in rows if r.get("local_correct")),
        "local_correct_rate": round(sum(1 for r in rows if r.get("local_correct")) / n, 4) if n else None,
        "local_tampered_edited_n": sum(1 for r in tampered if r.get("pred_local") == "Tampered"),
        "local_edited_detection_rate": round(sum(1 for r in tampered if r.get("pred_local") == "Tampered") / len(tampered), 4) if tampered else None,
        "local_fp_unedited_n": sum(1 for r in not_tamp if r.get("pred_local") == "Tampered"),
        "local_fp_unedited_rate": round(sum(1 for r in not_tamp if r.get("pred_local") == "Tampered") / len(not_tamp), 4) if not_tamp else None,
        "local_abstain_edited_n": sum(1 for r in tampered if r.get("pred_local") == "Uncertain"),
        "local_abstain_unedited_n": sum(1 for r in not_tamp if r.get("pred_local") == "Uncertain"),
        "both_correct_n": sum(1 for r in rows if r.get("both_correct")),
        "both_correct_rate": round(sum(1 for r in rows if r.get("both_correct")) / n, 4) if n else None,
        "iou_bbox_mean_edited": mean(r.get("iou_bbox") for r in edited),
        "iou_pixel_mean_edited": mean(r.get("iou_pixel") for r in edited),
        "iou_bbox_hit_0.1_edited_n": sum(1 for r in edited if (r.get("iou_bbox") or 0) >= 0.1),
        "iou_pixel_hit_0.1_edited_n": sum(1 for r in edited if (r.get("iou_pixel") or 0) >= 0.1),
    }
    # per truth stratum for 200-like analysis where rows have no candidate lists
    block["by_dataset"] = {}
    for ds in sorted(set(r["dataset"] for r in rows)):
        rs = [r for r in rows if r["dataset"] == ds]
        block["by_dataset"][ds] = {
            "n": len(rs),
            "edited_n": sum(1 for r in rs if r["edited"]),
            "probe_mean": mean(r.get("probe_score") for r in rs),
            "trufor_score_mean": mean(r.get("trufor_score") for r in rs),
        }
    return block


def _c_run_rows() -> List[dict]:
    recs = _load_json(C_DIR / "records.json")
    rows = []
    for rec in recs:
        sid = rec["sample_id"]
        s = SAMPLES_16[sid]
        edited = bool(s.get("mask_path"))
        mask_path = s.get("mask_path")
        mb = mask_bbox_1000(mask_path) if edited else None
        pb = first_bbox_from_regions(rec.get("suspicious_regions"))
        lp = rec.get("local_manipulation")
        scored = pb if lp == "Tampered" else None
        rows.append({
            "sample_id": sid, "dataset": s.get("dataset"), "label": s.get("label"),
            "truth_local": s.get("local_manipulation"), "edited": edited,
            "probe_score": rec.get("probe_score"), "trufor_score": rec.get("trufor_score"),
            "first_tool": rec.get("first_tool"), "order": rec.get("executed_order") or [],
            "expert_calls": rec.get("expert_calls"), "model_turns": rec.get("model_turns"),
            "pim_called": bool(rec.get("pim_called") or "pim" in (rec.get("executed_order") or [])),
            "pred_overall": rec.get("verdict"), "pred_local": lp,
            "overall_correct": rec.get("verdict") == s.get("label"),
            "local_correct": lp == s.get("local_manipulation"),
            "both_correct": (rec.get("verdict") == s.get("label") and lp == s.get("local_manipulation")),
            "iou_bbox": (round(bbox_iou_yx(scored, mb), 4) if (edited and scored and mb) else (0.0 if edited else None)),
            "iou_pixel": (round(raster_bbox_iou(scored, mask_path), 4) if (edited and scored) else (0.0 if edited else None)),
            "last_check_n": len([c for c in (json.load(open(ROOT / rec["trace_path"]))["metadata"].get("last_check_checks") or [])]),
            "last_check_kinds": [c.get("kind") for c in (json.load(open(ROOT / rec["trace_path"]))["metadata"].get("last_check_checks") or []) if isinstance(c, dict)],
        })
    return rows


def _d200_rows() -> List[dict]:
    rows = []
    for x in PER_IMAGE_200:
        rows.append({
            "sample_id": x["sample_id"],
            "dataset": x["dataset"],
            "label": x["truth"],
            "truth_local": x["truth_local"],
            "edited": x["truth_local"] == "Tampered",
            "mask_fraction": x.get("mask_fraction"),
            "probe_score": x["expert"].get("probe_score"),
            "trufor_score": x["expert"].get("trufor_score"),
            "trufor_high_response": x["expert"].get("trufor_high_response"),
            "trufor_high_response_reliability": x["expert"].get("trufor_high_response_reliability"),
            "trufor_map_metrics": x["expert"].get("trufor_map_metrics"),
            "trufor_region_summary": x["expert"].get("trufor_region_summary"),
            "pim_map_metrics": x["expert"].get("pim_map_metrics"),
            "pim_region_summary": x["expert"].get("pim_region_summary"),
            "pim_high_response": x["expert"].get("pim_high_response"),
            "trufor_pim_high_same_region": x["expert"].get("trufor_pim_high_same_region"),
            "trufor_pim_same_region_iou": x["expert"].get("trufor_pim_same_region_iou"),
            "groups": x.get("groups") or {},
        })
    return rows


def _d200_summary_block(rows: List[dict], label: str) -> Dict[str, Any]:
    n = len(rows)
    ex = [r for r in rows]
    probes = [r["probe_score"] for r in ex if r.get("probe_score") is not None]
    trufors = [r["trufor_score"] for r in ex if r.get("trufor_score") is not None]
    hr_rows = [r for r in ex if r.get("trufor_high_response")]
    hr_rel = [r.get("trufor_high_response_reliability") for r in hr_rows
              if r.get("trufor_high_response_reliability") is not None]
    hr_low = sum(1 for v in hr_rel if v < 0.60)
    hr_high = sum(1 for v in hr_rel if v >= 0.60)
    def _mean_key(key):
        v = [r["trufor_region_summary"].get(key) for r in ex
             if isinstance(r.get("trufor_region_summary"), dict)
             and r["trufor_region_summary"].get(key) is not None]
        return mean(v)
    def _mean_map(key):
        v = [r["trufor_map_metrics"].get(key) for r in ex
             if isinstance(r.get("trufor_map_metrics"), dict)
             and r["trufor_map_metrics"].get(key) is not None]
        return mean(v)
    block = {
        "label": label,
        "n": n,
        "dataset_counts": dict(Counter(r["dataset"] for r in rows)),
        "fake_n": sum(1 for r in rows if r["label"] == "Fake"),
        "real_n": sum(1 for r in rows if r["label"] == "Real"),
        "edited_n": sum(1 for r in rows if r["edited"]),
        "unedited_n": sum(1 for r in rows if not r["edited"]),
        "probe_bands": dict(Counter(_band_probe(x) for x in probes)),
        "probe_borderline_0.4_0.6_n": sum(1 for x in probes if 0.4 <= x < 0.6),
        "probe_borderline_0.4_0.6_rate": round(sum(1 for x in probes if 0.4 <= x < 0.6) / len(probes), 4) if probes else None,
        "probe_mean": mean(probes), "probe_median": median(probes),
        "trufor_score_mean": mean(trufors), "trufor_score_median": median(trufors),
        "trufor_score_ge_0.5_n": sum(1 for x in trufors if x >= 0.5),
        "trufor_score_ge_0.4_n": sum(1 for x in trufors if x >= 0.4),
        "trufor_high_response_n": len(hr_rows),
        "trufor_high_response_rate": round(len(hr_rows) / n, 4) if n else None,
        "trufor_high_response_low_reliability_n": hr_low,
        "trufor_high_response_low_reliability_rate": round(hr_low / n, 4) if n else None,
        "trufor_high_response_high_reliability_n": hr_high,
        "trufor_high_response_reliability_mean": mean(hr_rel),
        "trufor_map_high_fraction_mean": _mean_map("high_fraction"),
        "trufor_map_peak_mean": _mean_map("peak"),
        "trufor_high_response_confidence_mean": _mean_key("high_response_confidence_mean"),
        "trufor_confidence_mean": _mean_key("confidence_mean"),
        "trufor_low_confidence_fraction_mean": _mean_key("low_confidence_fraction"),
        "trufor_pim_high_same_region_n": sum(1 for r in ex if r.get("trufor_pim_high_same_region")),
        "trufor_pim_high_same_region_rate": round(sum(1 for r in ex if r.get("trufor_pim_high_same_region")) / n, 4) if n else None,
        "pim_high_response_n": sum(1 for r in ex if r.get("pim_high_response")),
        "pim_high_response_rate": round(sum(1 for r in ex if r.get("pim_high_response")) / n, 4) if n else None,
        "groups": {},
    }
    for g in ["D_fixed_dual", "E_fixed_triple", "G_auto_deep"]:
        vals = [r["groups"].get(g) for r in rows if (r["groups"].get(g) or {}).get("available")]
        if not vals:
            continue
        nn = len(vals)
        gb = {
            "n": nn,
            "overall_correct_n": sum(1 for v in vals if v.get("overall_correct")),
            "overall_correct_rate": round(sum(1 for v in vals if v.get("overall_correct")) / nn, 4),
            "overall_outcomes": dict(Counter(v.get("overall_outcome") for v in vals)),
            "local_correct_n": sum(1 for v in vals if v.get("local_correct")),
            "local_correct_rate": round(sum(1 for v in vals if v.get("local_correct")) / nn, 4),
            "local_outcomes": dict(Counter(v.get("local_outcome") for v in vals)),
            "both_correct_n": sum(1 for v in vals if v.get("both_correct")),
            "iou_bbox_mean": mean(v.get("region_iou_bbox") for v in vals),
            "iou_pixel_mean": mean(v.get("region_iou_mask") for v in vals),
            "first_tool_counts": dict(Counter(v.get("first_tool") for v in vals)),
            "order_counts": {" > ".join(k): v
                             for k, v in Counter(tuple(x.get("executed_order") or []) for x in vals).items()},
            "expert_calls_dist": {str(k): c for k, c in Counter(v.get("expert_calls") for v in vals).items()},
            "pim_called_n": sum(1 for v in vals if v.get("pim_called")),
            "pim_called_rate": round(sum(1 for v in vals if v.get("pim_called")) / nn, 4),
            "three_expert_n": sum(1 for v in vals if (v.get("expert_calls") or 0) >= 3),
            "last_check_samples_n": sum(1 for v in vals if v.get("last_check_checks")),
            "last_check_events_total": sum(len(v.get("last_check_checks") or []) for v in vals),
            "mean_model_turns": mean(v.get("model_turns") for v in vals),
        }
        if g == "G_auto_deep":
            # truth-specific outcome details
            for truth_local in ["Tampered", "Not tampered"]:
                sub = [(r, r["groups"][g]) for r in rows
                       if (r["groups"].get(g) or {}).get("available")
                       and r["truth_local"] == truth_local]
                if sub:
                    gb[f"truth_{truth_local.replace(' ', '_')}"] = {
                        "n": len(sub),
                        "overall_correct_n": sum(1 for _, v in sub if v.get("overall_correct")),
                        "local_correct_n": sum(1 for _, v in sub if v.get("local_correct")),
                        "local_outcomes": dict(Counter(v.get("local_outcome") for _, v in sub)),
                        "overall_outcomes": dict(Counter(v.get("overall_outcome") for _, v in sub)),
                        "iou_bbox_mean": mean(v.get("region_iou_bbox") for _, v in sub),
                        "iou_pixel_mean": mean(v.get("region_iou_mask") for _, v in sub),
                    }
        block["groups"][g] = gb
    return block


def build_difficulty() -> Dict[str, Any]:
    full60 = _extract_full60_rows()
    rows16 = [r for r in full60 if r["in16"]]
    rows44 = [r for r in full60 if not r["in16"]]
    c16 = _c_run_rows()
    d200 = _d200_rows()
    res = {
        "schema": "offline_analysis_14148_difficulty/1",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "sources": {
            "16_vs_44": "§14.141 full60 records/traces + samples_60 truth; split by samples_16 IDs",
            "16_14147_C": "§14.147 C records + samples_16 truth",
            "200": "§14.142 per_image.json/summary.json + samples_200 truth",
            "truth_note": "§14.141/§14.147 records.local_manipulation is prediction-overwritten; all truth read from sample manifests",
        },
        "groups": {
            "g16_14141_A": _stats_block(rows16, "16 subset (§14.141 Base/A)"),
            "g44_14141_A": _stats_block(rows44, "remaining 44 (§14.141 Base/A)"),
            "g60_14141_A": _stats_block(full60, "full60 (§14.141 Base/A)"),
        },
        "g16_14147_C": _c_run_rows_stats(c16),
        "g200_14142_overall": _d200_summary_block(d200, "200 overall (§14.142)"),
        "g200_14142_by_dataset": {},
        "g200_14142_by_truth_local": {},
        "notes": [],
    }
    for ds in sorted(set(r["dataset"] for r in d200)):
        res["g200_14142_by_dataset"][ds] = _d200_summary_block(
            [r for r in d200 if r["dataset"] == ds], f"200 {ds}")
    for tl in ["Tampered", "Not tampered"]:
        res["g200_14142_by_truth_local"][tl] = _d200_summary_block(
            [r for r in d200 if r["truth_local"] == tl], f"200 truth_local {tl}")

    # Exploratory 16 vs 44 tests
    tests = {}
    if _scipy_stats is not None:
        def mw(key, getter=None):
            if getter is None:
                getter = lambda r, _k=key: r.get(_k)
            a = [getter(r) for r in rows16 if getter(r) is not None]
            b = [getter(r) for r in rows44 if getter(r) is not None]
            if len(a) < 2 or len(b) < 2:
                return None
            try:
                stat, p = _scipy_stats.mannwhitneyu(a, b, alternative="two-sided")
                return {"n16": len(a), "n44": len(b),
                        "mean16": round(float(np.mean(a)), 4),
                        "mean44": round(float(np.mean(b)), 4),
                        "mann_whitney_p": round(float(p), 5)}
            except Exception:
                return None
        tests["probe_score"] = mw("probe_score")
        tests["trufor_score"] = mw("trufor_score")
        tests["trufor_cand_response"] = mw(
            "trufor_candidates",
            lambda r: (np.mean([c["mean_response"] for c in r["trufor_candidates"]
                                if "trufor" in (c.get("sources") or [])])
                       if r.get("trufor_candidates") else None))
        tests["trufor_cand_reliability"] = mw(
            "trufor_candidates",
            lambda r: (np.mean([c["reliability"] for c in r["trufor_candidates"]
                                if "trufor" in (c.get("sources") or [])
                                and c.get("reliability") is not None])
                       if r.get("trufor_candidates") else None))
        tests["trufor_map_high_fraction"] = mw(
            "trufor_map_stats",
            lambda r: (r.get("trufor_map_stats") or {}).get("high_response_fraction"))
        tests["trufor_map_low_confidence_fraction"] = mw(
            "trufor_map_stats",
            lambda r: (r.get("trufor_map_stats") or {}).get("low_confidence_fraction"))
        def fisher(a_c, a_n, b_c, b_n):
            try:
                _, p = _scipy_stats.fisher_exact([[a_c, a_n - a_c], [b_c, b_n - b_c]])
                return {"n16": a_n, "n44": b_n,
                        "k16": a_c, "k44": b_c,
                        "rate16": round(a_c / a_n, 4) if a_n else None,
                        "rate44": round(b_c / b_n, 4) if b_n else None,
                        "fisher_p": round(float(p), 5)}
            except Exception:
                return None
        s16 = res["groups"]["g16_14141_A"]
        s44 = res["groups"]["g44_14141_A"]
        tests["fisher_edited_share"] = fisher(s16["edited_n"], s16["n"], s44["edited_n"], s44["n"])
        tests["fisher_multi_candidate"] = fisher(s16["trufor_multi_candidate_samples"], s16["n"],
                                                 s44["trufor_multi_candidate_samples"], s44["n"])
        tests["fisher_any_strong_sample"] = fisher(s16["trufor_strong_samples_n"], s16["n"],
                                                   s44["trufor_strong_samples_n"], s44["n"])
        tests["fisher_any_high_resp_low_rel_sample"] = fisher(
            s16["trufor_high_resp_low_rel_samples_n"], s16["n"],
            s44["trufor_high_resp_low_rel_samples_n"], s44["n"])
        tests["fisher_trufor_local_error"] = fisher(
            s16["trufor_local_expert_error"]["error_n"], s16["n"],
            s44["trufor_local_expert_error"]["error_n"], s44["n"])
        tests["fisher_base_local_correct"] = fisher(
            s16["local_correct_n"], s16["n"], s44["local_correct_n"], s44["n"])
        tests["fisher_base_local_abstain"] = fisher(
            s16["local_abstain_edited_n"] + s16["local_abstain_unedited_n"], s16["n"],
            s44["local_abstain_edited_n"] + s44["local_abstain_unedited_n"], s44["n"])
        tests["fisher_base_pim_called"] = fisher(
            s16["pim_called_n"], s16["n"], s44["pim_called_n"], s44["n"])
    res["tests_16_vs_44_exploratory"] = tests
    res["notes"] = [
        "Candidate-level TruFor response/reliability and strong-candidate metrics are available for §14.141 16/44 because full traces exist; §14.147 C 16 uses the same expert cache so its expert signals match, while agent behavior differs.",
        "§14.142 200 per_image stores map/region summaries, not per-candidate lists; for 200 use trufor_high_response, trufor_high_response_reliability and map metrics as candidate-level proxies and note non-equivalence.",
        "§14.142 G_auto_deep is the 200-image Base auto deep agent (different runtime/prompt version from §14.141/§14.147); D_fixed_dual/E_fixed_triple are fixed programs and included as reference.",
        "Uncertain retained regions are not counted as final localization in IoU metrics (matching §14.147 summary convention); retained-region IoU is recorded separately in per_image_16.json.",
    ]
    return res


def _c_run_rows_stats(rows: List[dict]) -> Dict[str, Any]:
    """Compact stats for §14.147 C 16 run comparable to _stats_block fields."""
    n = len(rows)
    edited = [r for r in rows if r["edited"]]
    tampered = [r for r in rows if r["truth_local"] == "Tampered"]
    not_tamp = [r for r in rows if r["truth_local"] == "Not tampered"]
    probes = [r["probe_score"] for r in rows if r.get("probe_score") is not None]
    trufors = [r["trufor_score"] for r in rows if r.get("trufor_score") is not None]
    return {
        "label": "16 C (§14.147 dual-target)",
        "n": n,
        "edited_n": len(edited),
        "unedited_n": n - len(edited),
        "fake_n": sum(1 for r in rows if r["label"] == "Fake"),
        "real_n": sum(1 for r in rows if r["label"] == "Real"),
        "tampered_n": len(tampered),
        "not_tampered_n": len(not_tamp),
        "probe_bands": dict(Counter(_band_probe(x) for x in probes)),
        "probe_borderline_0.4_0.6_n": sum(1 for x in probes if 0.4 <= x < 0.6),
        "probe_mean": mean(probes), "probe_median": median(probes),
        "trufor_score_mean": mean(trufors), "trufor_score_median": median(trufors),
        "trufor_score_ge_0.5_n": sum(1 for x in trufors if x >= 0.5),
        "first_tool_counts": dict(Counter(r.get("first_tool") for r in rows)),
        "expert_call_count_dist": dict(Counter(r.get("expert_calls") for r in rows)),
        "three_expert_n": sum(1 for r in rows if (r.get("expert_calls") or 0) >= 3),
        "three_expert_rate": round(sum(1 for r in rows if (r.get("expert_calls") or 0) >= 3) / n, 4),
        "pim_called_n": sum(1 for r in rows if r.get("pim_called")),
        "pim_called_rate": round(sum(1 for r in rows if r.get("pim_called")) / n, 4),
        "mean_model_turns": mean(r.get("model_turns") for r in rows),
        "last_check_samples_n": sum(1 for r in rows if (r.get("last_check_n") or 0) > 0),
        "last_check_events_total": sum(r.get("last_check_n") or 0 for r in rows),
        "last_check_kinds": dict(Counter(k for r in rows for k in (r.get("last_check_kinds") or []))),
        "overall_correct_n": sum(1 for r in rows if r.get("overall_correct")),
        "overall_correct_rate": round(sum(1 for r in rows if r.get("overall_correct")) / n, 4),
        "overall_abstain_n": sum(1 for r in rows if r.get("pred_overall") == "Uncertain"),
        "real_fp_n": sum(1 for r in rows if r["label"] == "Real" and r.get("pred_overall") == "Fake"),
        "fake_detected_n": sum(1 for r in rows if r["label"] == "Fake" and r.get("pred_overall") == "Fake"),
        "local_correct_n": sum(1 for r in rows if r.get("local_correct")),
        "local_correct_rate": round(sum(1 for r in rows if r.get("local_correct")) / n, 4),
        "local_tampered_edited_n": sum(1 for r in tampered if r.get("pred_local") == "Tampered"),
        "local_fp_unedited_n": sum(1 for r in not_tamp if r.get("pred_local") == "Tampered"),
        "local_abstain_edited_n": sum(1 for r in tampered if r.get("pred_local") == "Uncertain"),
        "local_abstain_unedited_n": sum(1 for r in not_tamp if r.get("pred_local") == "Uncertain"),
        "both_correct_n": sum(1 for r in rows if r.get("both_correct")),
        "both_correct_rate": round(sum(1 for r in rows if r.get("both_correct")) / n, 4),
        "iou_bbox_mean_edited": mean(r.get("iou_bbox") for r in edited),
        "iou_pixel_mean_edited": mean(r.get("iou_pixel") for r in edited),
        "iou_bbox_hit_0.1_edited_n": sum(1 for r in edited if (r.get("iou_bbox") or 0) >= 0.1),
        "iou_pixel_hit_0.1_edited_n": sum(1 for r in edited if (r.get("iou_pixel") or 0) >= 0.1),
    }


# ---------------------------------------------------------------------------
# Persistence helper for development / inspection
# ---------------------------------------------------------------------------

def main_basic():
    ANA.mkdir(parents=True, exist_ok=True)
    rows, details = build_c_rows()
    difficulty = build_difficulty()
    _dump = {
        "rows": rows,
        "difficulty": difficulty,
    }
    (ANA / "_raw_probe_14148.json").write_text(
        json.dumps(_dump, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote", ANA / "_raw_probe_14148.json", "rows", len(rows))
    for r in rows:
        print(r["short"], r["label"], r["truth_local"],
              "A", r["A"]["verdict"], r["A"]["local"],
              "B", r["B"]["verdict"], r["B"]["local"],
              "C", r["C"]["verdict"], r["C"]["local"],
              "order", r["C_expert_order_measured"],
              "pim_timing", r["C_pim_timing"],
              "LC", r["C_last_check"]["check_events"], r["C_last_check"]["check_kinds"])
    for k in ["g16_14141_A", "g44_14141_A"]:
        g = difficulty["groups"][k]
        print("\nDIS", k, {kk: g[kk] for kk in [
            "n", "edited_n", "probe_mean", "trufor_score_mean",
            "trufor_cand_response_mean", "trufor_cand_reliability_mean",
            "trufor_strong_samples_n", "trufor_high_resp_low_rel_samples_n",
            "overall_correct_n", "local_correct_n", "local_tampered_edited_n",
            "local_fp_unedited_n", "local_abstain_edited_n", "local_abstain_unedited_n",
            "iou_bbox_mean_edited", "iou_pixel_mean_edited", "pim_called_n",
            "three_expert_n", "last_check_samples_n"]})
    print("\nC stats", difficulty["g16_14147_C"])
    print("\ntests", json.dumps(difficulty["tests_16_vs_44_exploratory"], ensure_ascii=False, indent=1))


if __name__ == "__main__":
    import offline_14148_docs
    offline_14148_docs.run_full()
