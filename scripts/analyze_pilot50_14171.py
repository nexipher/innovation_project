#!/usr/bin/env python3
"""§14.171 pilot50 offline evaluation (offline truth/masks only).

Produces unified per-image CSV, overall/local/localization/dataset/cost metrics,
error attribution, special dataset analyses, §14.170 audit summaries for
Agent D/E traces, and a summary JSON for the final report/workbench.
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import math
import statistics
import sys
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from eval200_14142_common import (  # noqa: E402
    HIGH, bbox_iou, mask_data, regions_iou,
)
from state_machine.investigation_audit import audit_from_trace  # noqa: E402

EXP = ROOT / "sft_data/pilot50_cross_domain_14171_20261222"
TRUTH_PATH = EXP / "manifests/truth_50.json"
INPUTS_PATH = EXP / "manifests/inputs_anon.json"
PILOT_IMG_ROOT = ROOT / "dataset/pilot50"
IMAGE_REL_ROOT = Path("dataset/pilot50")
_inputs_by_global: dict = {}


# ---------------------------------------------------------------------------
# IO helpers
# ---------------------------------------------------------------------------

def _read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    tmp.replace(path)


def _write_csv(path: Path, rows: list[dict], fields: list[str] | None = None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(rows[0].keys()) if rows else []
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for row in rows:
            w.writerow({k: (json.dumps(v, ensure_ascii=False)
                            if isinstance(v, (dict, list)) else v)
                        for k, v in row.items()})


def _rate(n, d, digits=4):
    return round(n / d, digits) if d else None


def _load_group(group: str) -> dict[str, dict]:
    out = {}
    for batch in ("batch1", "batch2"):
        p = EXP / group / batch / "records.json"
        if not p.exists():
            continue
        for rec in _read_json(p):
            if rec.get("sample_id"):
                out[rec["sample_id"]] = rec
    return out


def _load_trace_group(group: str) -> dict[str, dict]:
    out = {}
    for batch in ("batch1", "batch2"):
        tdir = EXP / group / batch / "traces"
        if not tdir.exists():
            continue
        for p in sorted(tdir.glob("*.json")):
            try:
                trace = _read_json(p)
            except Exception:  # noqa: BLE001
                continue
            # Map by matching session_id/sample id? run_perf session uses sid as
            # logger session_id? Trace metadata may not store sample_id; match
            # via record trace_path below instead.
            out[str(p)] = trace
    return out


def _trace_for_record(rec: dict) -> dict | None:
    tp = rec.get("trace_path")
    if not tp:
        return None
    p = Path(tp)
    if not p.is_absolute():
        p = ROOT / p
    if not p.exists():
        return None
    try:
        return _read_json(p)
    except Exception:  # noqa: BLE001
        return None


# ---------------------------------------------------------------------------
# Basics
# ---------------------------------------------------------------------------

def _safe_sample(truth: dict, inputs_by: dict) -> dict:
    image_rel = inputs_by[truth["sample_id"]]["image"]
    sample = dict(truth)
    sample["path"] = str(PILOT_IMG_ROOT / image_rel)
    sample["mask_path"] = (str(PILOT_IMG_ROOT / truth["mask"])
                           if truth.get("mask") else None)
    return sample


def _mask_data_cached(sample: dict, cache: dict):
    sid = sample["sample_id"]
    if sid not in cache:
        cache[sid] = mask_data(sample)
    return cache[sid]


def _bbox_mask_coverage(bbox_norm, mask) -> float | None:
    """Fraction of truth-mask pixels covered by normalized bbox [y0,x0,y1,x1]."""
    if not mask or not bbox_norm or len(bbox_norm) != 4:
        return None
    width, height, mask_pixels, _tb = mask
    try:
        y0, x0, y1, x1 = (float(v) for v in bbox_norm)
    except Exception:  # noqa: BLE001
        return None
    py0 = max(0, min(height - 1, int(round(y0 / 1000 * height))))
    px0 = max(0, min(width - 1, int(round(x0 / 1000 * width))))
    py1 = max(py0 + 1, min(height, int(round(y1 / 1000 * height))))
    px1 = max(px0 + 1, min(width, int(round(x1 / 1000 * width))))
    box = np.zeros((height, width), bool)
    box[py0:py1, px0:px1] = True
    area = int(mask_pixels.sum())
    return float((box & mask_pixels).sum() / area) if area else None


def _map_bbox_metrics(map_array, image_h, image_w, mask, threshold=HIGH):
    """Existing §14.112 map criterion + mask coverage."""
    if map_array is None:
        return {"has_high": False, "high_fraction": None,
                "pred_bbox_1000": None, "iou_bbox": None,
                "iou_mask": None, "high_fraction_in_mask": None,
                "peak": None, "hit": False, "mask_coverage": None}
    arr = np.asarray(map_array, dtype=np.float64)
    if arr.shape[:2] != (image_h, image_w):
        arr = cv2.resize(arr, (image_w, image_h),
                         interpolation=cv2.INTER_LINEAR)
    high = arr >= threshold
    out = {
        "has_high": bool(high.any()), "high_fraction": float(high.mean()),
        "high_pixels": int(high.sum()),
        "pred_bbox_1000": None, "iou_bbox": None, "iou_mask": None,
        "high_fraction_in_mask": None, "peak": float(arr.max()) if arr.size else None,
        "hit": False, "mask_coverage": None,
    }
    if not high.any():
        return out
    ys, xs = np.where(high)
    pred = [int(ys.min()), int(xs.min()), int(ys.max()) + 1, int(xs.max()) + 1]
    bbox_norm = [
        int(round(pred[0] / max(1, image_h) * 1000)),
        int(round(pred[1] / max(1, image_w) * 1000)),
        int(round(pred[2] / max(1, image_h) * 1000)),
        int(round(pred[3] / max(1, image_w) * 1000)),
    ]
    out["pred_bbox_1000"] = bbox_norm
    out["mask_coverage"] = _bbox_mask_coverage(bbox_norm, mask)
    if mask:
        width, height, mask_pixels, truth_bbox = mask
        out["iou_bbox"] = bbox_iou(pred, truth_bbox)
        pred_mask = np.zeros((height, width), bool)
        pred_mask[pred[0]:pred[2], pred[1]:pred[3]] = True
        inter = int((pred_mask & mask_pixels).sum())
        union = int((pred_mask | mask_pixels).sum())
        out["iou_mask"] = inter / union if union else 0.0
        out["high_fraction_in_mask"] = (
            float((high & mask_pixels).sum() / max(1, high.sum())))
        out["hit"] = bool(out["iou_bbox"] >= 0.1)
    return out


def _regions_localization(regions, mask) -> dict:
    if not mask or not regions:
        return {"has_region": bool(regions), "bbox_1000": None,
                "iou_bbox": 0.0, "iou_mask": 0.0, "hit": False,
                "mask_coverage": None}
    ri = regions_iou(regions, mask)
    bbox = ri.get("bbox")
    return {
        "has_region": True,
        "bbox_1000": bbox,
        "iou_bbox": float(ri.get("iou_bbox") or 0.0),
        "iou_mask": float(ri.get("iou_mask") or 0.0),
        "hit": bool(ri.get("hit")),
        "mask_coverage": _bbox_mask_coverage(bbox, mask) if bbox else None,
    }


def _prf_metrics(truth_positive: list[bool], pred_pos: list[bool], abstain: list[bool],
                 error: list[bool]) -> dict:
    """Existing project convention: recall denom all positive truth; TNR all
    negative truth; precision denom decisive predicted positives; abstain and
    failures stay in accuracy/recall/TNR denominators."""
    tp = sum(1 for t, p, a, e in zip(truth_positive, pred_pos, abstain, error)
             if t and p and not a and not e)
    fp = sum(1 for t, p, a, e in zip(truth_positive, pred_pos, abstain, error)
             if (not t) and p and not a and not e)
    fn_truth = sum(1 for t in truth_positive if t)
    tn_truth = sum(1 for t in truth_positive if not t)
    tn = sum(1 for t, p, a, e in zip(truth_positive, pred_pos, abstain, error)
             if (not t) and (not p) and not a and not e)
    recall = tp / fn_truth if fn_truth else None
    tnr = tn / tn_truth if tn_truth else None
    precision = tp / (tp + fp) if (tp + fp) else None
    f1 = (2 * precision * recall / (precision + recall)
          if precision is not None and recall is not None
          and (precision + recall) > 0 else None)
    ba = ((recall or 0.0) + (tnr or 0.0)) / 2 if (
        recall is not None and tnr is not None) else None
    return {
        "tp": tp, "fp": fp, "fn": fn_truth - tp, "tn": tn,
        "positive_n": fn_truth, "negative_n": tn_truth,
        "precision": round(precision, 4) if precision is not None else None,
        "recall": round(recall, 4) if recall is not None else None,
        "f1": round(f1, 4) if f1 is not None else None,
        "tnr": round(tnr, 4) if tnr is not None else None,
        "balanced_accuracy": round(ba, 4) if ba is not None else None,
    }


def _outcome(label: str | None, truth: str, *, audit_dim: dict | None = None,
             valid_labels=("Real", "Fake") if False else None,
             verdict_status: str | None = None) -> str:
    if label in ("Uncertain",):
        if audit_dim and audit_dim.get("system_execution_failure"):
            return "system_failure"
        return "active_abstain"
    if label == truth:
        return "correct"
    if label in ("Real", "Fake", "Tampered", "Not tampered"):
        return "error"
    return "protocol_failure"


# ---------------------------------------------------------------------------
# Per-image table
# ---------------------------------------------------------------------------

def build_per_image(truth_list, inputs_by, groups, audits):
    rows = []
    for t in truth_list:
        sid = t["sample_id"]
        # context without truth for audit eval
        row = {
            "sample_id": sid,
            "image_path": str(IMAGE_REL_ROOT / inputs_by[sid]["image"]),
            "path": str(PILOT_IMG_ROOT / inputs_by[sid]["image"]),
            "mask_path": (str(IMAGE_REL_ROOT / t["mask"])
                          if t.get("mask") else None),
            "dataset": t["dataset"],
            "source_id": t["source_id"],
            "group": t["group"],
            "label": t["label"],
            "local": t["local"],
            "score_primary": t["score_primary"],
            "mask": t.get("mask"),
            "mask_kind": t.get("mask_kind"),
            "mask_ratio": t.get("mask_ratio"),
            "notes": t.get("notes"),
            "width": t.get("width"),
            "height": t.get("height"),
        }
        # A probe
        a = groups["A"].get(sid, {}).get("probe")
        if a:
            row["A_probe_score"] = a.get("raw_score")
            row["A_probe_decision"] = a.get("decision")
            row["A_probe_band"] = a.get("band")
            row["A_probe_elapsed_s"] = a.get("elapsed_s")
            row["A_probe_overall_outcome"] = _outcome(
                a.get("decision"), t["label"]) if t["score_primary"] else None
        # B trufor
        b = groups["B"].get(sid, {}).get("trufor")
        if b:
            row["B_trufor_score"] = b.get("score")
            row["B_trufor_local_decision"] = b.get("local_decision")
            row["B_trufor_strong_candidate"] = b.get("strong_candidate")
            row["B_trufor_candidate_count"] = len(b.get("candidates") or [])
            row["B_trufor_local_outcome"] = _outcome(
                b.get("local_decision"), t["local"]) if t["score_primary"] else None
            row["B_trufor_elapsed_s"] = b.get("per_image_mean_s")
        # C pim (no local classification)
        c = groups["C"].get(sid, {}).get("pim")
        if c:
            row["C_pim_peak"] = (c.get("stats") or {}).get("anomaly_peak")
            row["C_pim_high_fraction"] = (c.get("stats") or {}).get(
                "high_response_fraction")
            row["C_pim_has_high_0.5"] = (c.get("threshold_diagnostics") or {}).get(
                "0.5", {}).get("has_high")
            row["C_pim_has_high_0.75"] = (c.get("threshold_diagnostics") or {}).get(
                "0.75", {}).get("has_high")
            row["C_pim_has_high_0.9"] = (c.get("threshold_diagnostics") or {}).get(
                "0.9", {}).get("has_high")
            row["C_pim_strong_candidate"] = c.get("strong_candidate")
            row["C_pim_candidate_count"] = len(c.get("candidates") or [])
            row["C_pim_elapsed_s"] = c.get("elapsed_s")
        # D/E agent
        for group_key, prefix in (("D", "D_fast"), ("E", "E_deep")):
            rec = groups[group_key].get(sid)
            if not rec:
                continue
            audit = audits.get(group_key, {}).get(sid)
            ab_o = ((audit or {}).get("abstention_reasons") or {}).get("overall") or {}
            ab_l = ((audit or {}).get("abstention_reasons") or {}).get("local") or {}
            verdict = rec.get("verdict")
            local = rec.get("local_manipulation")
            row[f"{prefix}_verdict"] = verdict
            row[f"{prefix}_local"] = local
            row[f"{prefix}_verdict_status"] = rec.get("verdict_status")
            row[f"{prefix}_overall_outcome"] = (_outcome(
                verdict, t["label"], audit_dim=ab_o) if t["score_primary"] else None)
            row[f"{prefix}_local_outcome"] = (
                _outcome(local, t["local"], audit_dim=ab_l)
                if t["score_primary"] and local is not None else None)
            row[f"{prefix}_first_tool"] = rec.get("first_tool")
            row[f"{prefix}_executed_order"] = "|".join(
                str(x) for x in (rec.get("executed_order") or []))
            row[f"{prefix}_expert_calls"] = rec.get("expert_calls")
            row[f"{prefix}_model_turns"] = rec.get("model_turns")
            row[f"{prefix}_halting_reason"] = rec.get("halting_reason")
            row[f"{prefix}_pim_called"] = rec.get("pim_called")
            row[f"{prefix}_format_retries"] = rec.get("format_retries")
            row[f"{prefix}_verdict_validation_failed"] = rec.get(
                "verdict_validation_failed")
            row[f"{prefix}_synthesis_status"] = rec.get("synthesis_status")
            row[f"{prefix}_elapsed_s"] = rec.get("elapsed_s")
            row[f"{prefix}_suspicious_regions_n"] = len(
                rec.get("suspicious_regions") or [])
            if audit:
                tl = ((audit.get("investigation_state") or {}).get(
                    "timeline_summary") or {})
                row[f"{prefix}_overall_active_abstain"] = bool(
                    ab_o.get("model_active_abstention"))
                row[f"{prefix}_local_active_abstain"] = bool(
                    ab_l.get("model_active_abstention"))
                row[f"{prefix}_system_failure"] = bool(
                    ab_o.get("system_execution_failure")
                    or ab_l.get("system_execution_failure"))
                row[f"{prefix}_overall_primary_reason"] = ab_o.get("primary_reason")
                row[f"{prefix}_local_primary_reason"] = ab_l.get("primary_reason")
                row[f"{prefix}_local_upper_category"] = ab_l.get("upper_category")
                row[f"{prefix}_local_subreasons"] = "|".join(
                    x.get("code") for x in ab_l.get("subreasons") or [])
                row[f"{prefix}_local_conservative"] = bool(
                    ab_l.get("conservative_suspected") if "conservative_suspected" in ab_l
                    else False)
                row[f"{prefix}_local_conflation"] = bool(
                    ab_l.get("conflation_suspected") if "conflation_suspected" in ab_l
                    else False)
                row[f"{prefix}_request_trigger_counts"] = tl.get(
                    "request_trigger_counts")
                row[f"{prefix}_requests_last_check_retest"] = tl.get(
                    "requests_last_check_retest")
                row[f"{prefix}_requests_autonomous_total"] = tl.get(
                    "requests_autonomous_total")
                row[f"{prefix}_requests_executed"] = tl.get("expert_requests_executed")
                row[f"{prefix}_requests_failed"] = tl.get("expert_requests_failed")
                row[f"{prefix}_requests_unexecuted"] = tl.get(
                    "expert_requests_unexecuted")
                row[f"{prefix}_spatial_findings"] = "|".join(
                    f.get("code") for f in
                    ((audit.get("spatial_evidence_audit") or {}).get("findings") or [])
                    if isinstance(f, dict))
        rows.append(row)
    return rows


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------

def overall_metrics(rows, groups_available, subset=None):
    rows = [r for r in rows if r.get("score_primary")] if subset is None else subset
    out = {}
    specs = [("A_probe", "A_probe_decision"),
             ("D_fast", "D_fast_verdict"),
             ("E_deep", "E_deep_verdict")]
    for group, field in specs:
        if group == "A_probe":
            recs = []
            for r in rows:
                pred = r.get(field)
                if pred is None:
                    continue
                recs.append((pred, r["label"], r.get("A_probe_overall_outcome")))
        else:
            recs = []
            for r in rows:
                pred = r.get(field)
                if pred is None:
                    continue
                recs.append((pred, r["label"], r.get(f"{group}_overall_outcome")))
        if not recs:
            continue
        truth_positive = [t == "Fake" for _p, t, _o in recs]
        pred_pos = [p == "Fake" for p, _t, _o in recs]
        abstain = [o == "active_abstain" for _p, _t, o in recs]
        error = [o == "error" for _p, _t, o in recs]
        pf = [o in ("protocol_failure", "system_failure") for _p, _t, o in recs]
        correct = sum(1 for o in (o for _p, _t, o in recs) if o == "correct")
        n = len(recs)
        prf = _prf_metrics(truth_positive, pred_pos, abstain, pf)
        # correct/error counts from outcomes
        active = sum(abstain)
        err = sum(error)
        sysf = sum(pf)
        det = correct + err
        out[group] = {
            "n": n,
            "correct": correct, "error": err, "active_abstain": active,
            "system_failure": sysf,
            "accuracy": round(correct / n, 4) if n else None,
            "non_abstain_accuracy": round(correct / det, 4) if det else None,
            "coverage": round(det / n, 4) if n else None,
            "real_fp": sum(1 for p, t in zip((p for p, _t, _o in recs),
                                             (t for _p, t, _o in recs))
                           if t == "Real" and p == "Fake"),
            "fake_detected": sum(1 for p, t in zip((p for p, _t, _o in recs),
                                                   (t for _p, t, _o in recs))
                                 if t == "Fake" and p == "Fake"),
            "real_n": sum(1 for _p, t, _o in recs if t == "Real"),
            "fake_n": sum(1 for _p, t, _o in recs if t == "Fake"),
            **prf,
        }
    # always-Fake baseline
    fake_n = sum(1 for r in rows if r["label"] == "Fake")
    real_n = sum(1 for r in rows if r["label"] == "Real")
    n = len(rows)
    out["always_fake_baseline"] = {
        "n": n, "correct": fake_n,
        "accuracy": round(fake_n / n, 4) if n else None,
        "real_fp": real_n, "fake_detected": fake_n,
        "precision": round(fake_n / n, 4) if n else None,
        "recall": 1.0 if fake_n else None,
        "f1": round(2 * (fake_n / n) / ((fake_n / n) + 1), 4)
        if n and fake_n else None,
        "balanced_accuracy": 0.5 if real_n and fake_n else None,
    }
    return out


def local_metrics(rows, groups=(("B_trufor", "B_trufor_local_decision"),
                                 ("D_fast", "D_fast_local"),
                                 ("E_deep", "E_deep_local"))):
    rows = [r for r in rows if r.get("score_primary")]
    out = {}
    for group, field in groups:
        recs = []
        for r in rows:
            pred = r.get(field)
            if pred is None:
                continue
            if group == "B_trufor":
                outcome = r.get("B_trufor_local_outcome")
            elif group == "D_fast":
                outcome = r.get("D_fast_local_outcome")
            else:
                outcome = r.get("E_deep_local_outcome")
            recs.append((pred, r["local"], outcome, r))
        if not recs:
            continue
        truth_pos = [t == "Tampered" for _p, t, _o, _r in recs]
        pred_pos = [p == "Tampered" for p, _t, _o, _r in recs]
        abstain = [o == "active_abstain" for _p, _t, o, _r in recs]
        error = [o == "error" for _p, _t, o, _r in recs]
        pf = [o in ("protocol_failure", "system_failure") for _p, _t, o, _r in recs]
        correct = sum(1 for _p, _t, o, _r in recs if o == "correct")
        n = len(recs)
        prf = _prf_metrics(truth_pos, pred_pos, abstain, pf)
        det = correct + sum(error)
        edited = [x for x in recs if x[1] == "Tampered"]
        unedited = [x for x in recs if x[1] == "Not tampered"]
        out[group] = {
            "n": n, "decision_kind": (
                "deterministic score>=0.5" if group == "B_trufor"
                else "agent local_manipulation"),
            "correct": correct, "error": sum(error),
            "active_abstain": sum(abstain), "system_failure": sum(pf),
            "accuracy": round(correct / n, 4) if n else None,
            "non_abstain_accuracy": round(correct / det, 4) if det else None,
            "coverage": round(det / n, 4) if n else None,
            "edited_n": len(edited), "unedited_n": len(unedited),
            "edited_detected": sum(1 for p, t, o, _r in edited
                                   if p == "Tampered" and o == "correct"),
            "unedited_fp": sum(1 for p, t, o, _r in unedited
                               if p == "Tampered" and o == "error"),
            "unedited_correct_not": sum(1 for p, t, o, _r in unedited
                                        if o == "correct"),
            "edited_abstain": sum(1 for p, t, o, _r in edited
                                  if o == "active_abstain"),
            "unedited_abstain": sum(1 for p, t, o, _r in unedited
                                    if o == "active_abstain"),
            "edited_system_failure": sum(1 for p, t, o, _r in edited
                                         if o in ("system_failure", "protocol_failure")),
            "unedited_system_failure": sum(1 for p, t, o, _r in unedited
                                           if o in ("system_failure", "protocol_failure")),
            "both_overall_and_local_correct": (
                sum(1 for p, t, o, r in recs
                    if o == "correct" and r.get(
                        ("D_fast" if group == "D_fast" else "E_deep")
                        + "_overall_outcome") == "correct")
                if group != "B_trufor" else None),
            **prf,
        }
    # different edit / mask kinds (primary 46 only; unedited rows use kind None)
    by_kind = {}
    for kind in sorted({r.get("mask_kind") or "none" for r in rows}):
        sub = [r for r in rows if (r.get("mask_kind") or "none") == kind]
        entry = {"n": len(sub)}
        for group, field, outcome_key in (
                ("B_trufor", "B_trufor_local_decision", "B_trufor_local_outcome"),
                ("E_deep", "E_deep_local", "E_deep_local_outcome"),
                ("D_fast", "D_fast_local", "D_fast_local_outcome")):
            vals = [r for r in sub if r.get(field) is not None]
            if not vals:
                continue
            entry[group] = {
                "n": len(vals),
                "correct": sum(r.get(outcome_key) == "correct" for r in vals),
                "accuracy": _rate(sum(r.get(outcome_key) == "correct" for r in vals), len(vals)),
                "active_abstain": sum(r.get(outcome_key) == "active_abstain" for r in vals),
                "error": sum(r.get(outcome_key) == "error" for r in vals),
                "truth_tampered_n": sum(r.get("local") == "Tampered" for r in vals),
                "truth_not_tampered_n": sum(r.get("local") == "Not tampered" for r in vals),
            }
        by_kind[kind] = entry
    out["by_mask_kind"] = by_kind
    return out


# ---------------------------------------------------------------------------
# Localization
# ---------------------------------------------------------------------------

def _edited_rows(rows):
    return [r for r in rows if r.get("score_primary")
            and r.get("local") == "Tampered" and r.get("mask")]


def _load_maps_for_row(row, groups, inputs_by, truth_by, mask_cache):
    sid = row["sample_id"]
    sample = _safe_sample(truth_by[sid], inputs_by)
    image_path = sample["path"]
    image = cv2.imread(str(image_path))
    if image is None:
        return None, None
    h, w = image.shape[:2]
    mask = _mask_data_cached(sample, mask_cache)
    out = {}
    # B TruFor raw map from shared cache file (re-used, no model)
    b = groups["B"].get(sid, {}).get("trufor") or {}
    b_path = b.get("map_cache_path")
    b_map = None
    if b_path and Path(b_path).exists():
        try:
            arr = np.load(b_path, allow_pickle=True)
            b_map = arr["map"] if "map" in arr.files else None
        except Exception:  # noqa: BLE001
            b_map = None
    out["B"] = _map_bbox_metrics(b_map, h, w, mask)
    # C PIM map
    c = groups["C"].get(sid, {}).get("pim") or {}
    c_path = c.get("map_cache_path")
    c_map = None
    if c_path and Path(c_path).exists():
        try:
            arr = np.load(c_path, allow_pickle=True)
            key = "map_uint8" if "map_uint8" in arr.files else (
                "map" if "map" in arr.files else None)
            if key:
                c_map = np.asarray(arr[key], dtype=np.float64)
                if key == "map_uint8":
                    c_map = c_map / 255.0
        except Exception:  # noqa: BLE001
            c_map = None
    out["C"] = _map_bbox_metrics(c_map, h, w, mask)
    # threshold sensitivity for C (diagnostic)
    out["C_thresholds"] = {}
    if c_map is not None:
        for th in (0.5, 0.75, 0.9):
            out["C_thresholds"][str(th)] = _map_bbox_metrics(
                c_map, h, w, mask, threshold=th)
    # E deep final suspicious regions from records/trace final_verdict
    e_rec = groups["E"].get(sid, {})
    e_regs = e_rec.get("suspicious_regions") or []
    out["E"] = _regions_localization(e_regs, mask)
    # D fast supplementary
    d_rec = groups["D"].get(sid, {})
    out["D"] = _regions_localization(d_rec.get("suspicious_regions") or [], mask)
    return out, mask


def localization_metrics(rows, groups, inputs_by, truth_by, mask_cache):
    edited = _edited_rows(rows)
    det = {}
    for r in edited:
        sid = r["sample_id"]
        loc, mask = _load_maps_for_row(r, groups, inputs_by, truth_by, mask_cache)
        if loc is None:
            continue
        det[sid] = {"sample": r, "loc": loc, "mask": mask}
    def summarize(subset, method):
        vals = []
        nonempty_vals = []
        for sid, item in det.items():
            if subset and not subset(item["sample"]):
                continue
            m = item["loc"][method]
            vals.append(m)
            has = (m.get("has_high") if method in ("B", "C") else m.get("has_region"))
            if has:
                nonempty_vals.append(m)
        n = len(vals)
        def mean_metric(key, xs):
            xs = [float(x[key]) for x in xs if isinstance(x.get(key), (int, float))]
            return round(sum(xs) / len(xs), 4) if xs else None
        return {
            "n": n,
            "nonempty_n": len(nonempty_vals),
            "nonempty_rate": _rate(len(nonempty_vals), n),
            "hit_n": sum(1 for x in vals if x.get("hit")),
            "hit_rate": _rate(sum(1 for x in vals if x.get("hit")), n),
            "iou_bbox_mean_all": mean_metric("iou_bbox", vals),
            "iou_mask_mean_all": mean_metric("iou_mask", vals),
            "iou_bbox_mean_nonempty": mean_metric("iou_bbox", nonempty_vals),
            "iou_mask_mean_nonempty": mean_metric("iou_mask", nonempty_vals),
            "mask_coverage_mean_nonempty": mean_metric("mask_coverage", nonempty_vals),
            "high_fraction_in_mask_mean_nonempty": mean_metric(
                "high_fraction_in_mask", nonempty_vals),
        }
    out = {}
    methods = [("B", "B_trufor"), ("C", "C_pim"), ("E", "E_deep"), ("D", "D_fast")]
    for method, label in methods:
        out[label] = {
            "all_edited": summarize(None, method),
            "by_mask_kind": {
                kind: summarize(lambda r, k=kind: r.get("mask_kind") == k, method)
                for kind in sorted({r.get("mask_kind") for r in edited
                                    if r.get("mask_kind")})
            },
            "by_dataset": {
                ds: summarize(lambda r, d=ds: r.get("dataset") == d, method)
                for ds in sorted({r.get("dataset") for r in edited})
            },
            "by_type": {
                g: summarize(lambda r, gg=g: r.get("group") == gg, method)
                for g in sorted({r.get("group") for r in edited})
            },
        }
    # threshold sensitivity for C
    for th in ("0.5", "0.75", "0.9"):
        n = 0; hits = 0; ious = []
        for sid, item in det.items():
            m = item["loc"]["C_thresholds"].get(th) or {}
            n += 1
            hits += int(bool(m.get("hit")))
            ious.append(float(m.get("iou_bbox") or 0.0))
        out[f"C_pim_threshold_{th}"] = {
            "n": n, "hit_n": hits, "hit_rate": _rate(hits, n),
            "iou_bbox_mean_all": round(sum(ious) / len(ious), 4) if ious else None,
        }
    # C response on unedited (threshold diagnostics) + B false positive map response
    unedited = [r for r in rows if r.get("score_primary") and r.get("local") == "Not tampered"]
    c_vals = []
    for r in unedited:
        c = groups["C"].get(r["sample_id"], {}).get("pim") or {}
        c_vals.append({
            "has_0.5": bool((c.get("threshold_diagnostics") or {}).get("0.5", {}).get("has_high")),
            "has_0.75": bool((c.get("threshold_diagnostics") or {}).get("0.75", {}).get("has_high")),
            "has_0.9": bool((c.get("threshold_diagnostics") or {}).get("0.9", {}).get("has_high")),
            "peak": (c.get("stats") or {}).get("anomaly_peak"),
            "high_fraction": (c.get("stats") or {}).get("high_response_fraction"),
        })
    out["C_pim_unedited_response"] = {
        "n": len(c_vals),
        "has_high_0.5_n": sum(x["has_0.5"] for x in c_vals),
        "has_high_0.75_n": sum(x["has_0.75"] for x in c_vals),
        "has_high_0.9_n": sum(x["has_0.9"] for x in c_vals),
        "peak_mean": round(statistics.mean(x["peak"] for x in c_vals), 4) if c_vals else None,
        "high_fraction_mean": round(statistics.mean(x["high_fraction"] for x in c_vals), 6) if c_vals else None,
    }
    return out, det


# ---------------------------------------------------------------------------
# Dataset / group breakdowns
# ---------------------------------------------------------------------------

def dataset_breakdowns(rows):
    out = {}
    rows_scored = [r for r in rows if r.get("score_primary")]
    for ds in sorted({r["dataset"] for r in rows_scored}):
        sub = [r for r in rows_scored if r["dataset"] == ds]
        entry = {"n": len(sub)}
        for group, prefix in (("A_probe", "A_probe"), ("D_fast", "D_fast"),
                              ("E_deep", "E_deep")):
            if group == "A_probe":
                field = "A_probe_decision"; outcome = "A_probe_overall_outcome"
            else:
                field = f"{prefix}_verdict"; outcome = f"{prefix}_overall_outcome"
            vals = [r for r in sub if r.get(field) is not None]
            if vals:
                entry[f"{group}_overall"] = {
                    "n": len(vals),
                    "correct": sum(r.get(outcome) == "correct" for r in vals),
                    "accuracy": _rate(sum(r.get(outcome) == "correct" for r in vals), len(vals)),
                    "active_abstain": sum(r.get(outcome) == "active_abstain" for r in vals),
                    "error": sum(r.get(outcome) == "error" for r in vals),
                }
        for group, field, outcome in (("B_trufor", "B_trufor_local_decision", "B_trufor_local_outcome"),
                                      ("D_fast", "D_fast_local", "D_fast_local_outcome"),
                                      ("E_deep", "E_deep_local", "E_deep_local_outcome")):
            vals = [r for r in sub if r.get(field) is not None]
            if vals:
                entry[f"{group}_local"] = {
                    "n": len(vals),
                    "correct": sum(r.get(outcome) == "correct" for r in vals),
                    "accuracy": _rate(sum(r.get(outcome) == "correct" for r in vals), len(vals)),
                    "edited_n": sum(r.get("local") == "Tampered" for r in vals),
                    "edited_detected": sum(r.get("local") == "Tampered" and r.get(outcome) == "correct" for r in vals),
                    "unedited_n": sum(r.get("local") == "Not tampered" for r in vals),
                    "unedited_fp": sum(r.get("local") == "Not tampered" and r.get(outcome) == "error" for r in vals),
                    "active_abstain": sum(r.get(outcome) == "active_abstain" for r in vals),
                }
        out[ds] = entry
    # group R/G/T/E
    entry = {}
    for grp in ("R", "G", "T", "E"):
        sub = [r for r in rows_scored if r.get("group") == grp]
        e = {"n": len(sub)}
        for group, field, outcome in (
                ("A_probe", "A_probe_decision", "A_probe_overall_outcome"),
                ("D_fast", "D_fast_verdict", "D_fast_overall_outcome"),
                ("E_deep", "E_deep_verdict", "E_deep_overall_outcome")):
            vals = [r for r in sub if r.get(field) is not None]
            if vals:
                e[f"{group}_overall"] = {
                    "n": len(vals),
                    "correct": sum(r.get(outcome) == "correct" for r in vals),
                    "accuracy": _rate(sum(r.get(outcome) == "correct" for r in vals), len(vals)),
                    "active_abstain": sum(r.get(outcome) == "active_abstain" for r in vals),
                    "error": sum(r.get(outcome) == "error" for r in vals),
                }
        for group, field, outcome in (
                ("B_trufor", "B_trufor_local_decision", "B_trufor_local_outcome"),
                ("D_fast", "D_fast_local", "D_fast_local_outcome"),
                ("E_deep", "E_deep_local", "E_deep_local_outcome")):
            vals = [r for r in sub if r.get(field) is not None]
            if vals:
                e[f"{group}_local"] = {
                    "n": len(vals),
                    "correct": sum(r.get(outcome) == "correct" for r in vals),
                    "accuracy": _rate(sum(r.get(outcome) == "correct" for r in vals), len(vals)),
                    "active_abstain": sum(r.get(outcome) == "active_abstain" for r in vals),
                    "error": sum(r.get(outcome) == "error" for r in vals),
                }
        entry[grp] = e
    out["by_group_RGTE"] = entry
    return out


# ---------------------------------------------------------------------------
# Cost / runtime
# ---------------------------------------------------------------------------

def _percentile(vals, q):
    if not vals:
        return None
    xs = sorted(float(v) for v in vals)
    if len(xs) == 1:
        return xs[0]
    pos = (len(xs) - 1) * q
    lo = int(math.floor(pos)); hi = int(math.ceil(pos))
    if lo == hi:
        return xs[lo]
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


def _batch_run_meta(group: str) -> list[dict]:
    metas = []
    for batch in ("batch1", "batch2"):
        p = EXP / group / batch / "run_meta.json"
        if p.exists():
            metas.append({"batch": batch, **_read_json(p)})
    return metas


def cost_metrics(rows, groups, audits):
    out = {}
    # A/B/C independent measurement costs
    for group, name in (("A_probe", "A_probe"), ("B_trufor", "B_trufor"),
                        ("C_pim", "C_pim")):
        metas = _batch_run_meta(group)
        recs = groups[{"A_probe": "A", "B_trufor": "B", "C_pim": "C"}[name]]
        elapsed_s = round(sum(float(m.get("elapsed_s") or 0) for m in metas), 3)
        peaks = [((m.get("gpu_summary") or {}).get("peak_used_mb"))
                 for m in metas]
        per_img = []
        for rec in recs.values():
            if name == "A_probe":
                per_img.append((rec.get("probe") or {}).get("elapsed_s"))
            elif name == "B_trufor":
                per_img.append((rec.get("trufor") or {}).get("per_image_mean_s"))
            else:
                per_img.append((rec.get("pim") or {}).get("elapsed_s"))
        per_img = [float(x) for x in per_img if isinstance(x, (int, float))]
        out[name] = {
            "n": len(recs),
            "total_wall_s": elapsed_s,
            "per_image_wall_s": round(elapsed_s / len(recs), 3) if recs else None,
            "per_image_mean_wall_s": round(elapsed_s / len(recs), 3) if recs else None,
            "per_image_sum_elapsed_s": round(sum(per_img), 3) if per_img else None,
            "per_image_p50_s": round(_percentile(per_img, 0.5), 4) if per_img else None,
            "per_image_p95_s": round(_percentile(per_img, 0.95), 4) if per_img else None,
            "elapsed_p50_s": round(_percentile(per_img, 0.5), 4) if per_img else None,
            "elapsed_p95_s": round(_percentile(per_img, 0.95), 4) if per_img else None,
            "throughput_images_per_hour": round(3600 * len(recs) / elapsed_s, 2)
            if elapsed_s else None,
            "peak_vram_mb": max([p for p in peaks if p is not None], default=None),
            "batches": [
                {"batch": m.get("batch"), "elapsed_s": m.get("elapsed_s"),
                 "gpu_summary": m.get("gpu_summary"),
                 "cold_start_s": ((m.get("timings") or {}).get("model_load_s")
                                  if name == "A_probe" else
                                  (m.get("timings") or {}).get("batch_elapsed_s")
                                  if name == "B_trufor" else None)}
                for m in metas],
        }
    # D/E Agent costs
    for group, name in (("D_fast", "D_fast"), ("E_deep", "E_deep")):
        metas = _batch_run_meta(group)
        recs = groups["D" if group == "D_fast" else "E"]
        # Prefer the wrapper's end-to-end batch elapsed (includes vLLM server
        # startup for E); run_meta wall_total_including_server_startup_s is
        # the fallback and service-only wall_elapsed_s is reported separately.
        wrapper_batch_elapsed = {}
        prog = EXP / group / "progress.jsonl"
        if prog.exists():
            for line in prog.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    try:
                        x = json.loads(line)
                        if x.get("batch") and x.get("elapsed_s") is not None:
                            wrapper_batch_elapsed[x["batch"]] = float(x["elapsed_s"])
                    except Exception:  # noqa: BLE001
                        pass
        wall_parts = []
        service_parts = []
        startup_parts = []
        for m in metas:
            b = m.get("batch")
            if b in wrapper_batch_elapsed:
                wall_parts.append(wrapper_batch_elapsed[b])
            else:
                wall_parts.append(float(m.get("wall_total_including_server_startup_s")
                                       or m.get("wall_elapsed_s") or 0))
            service_parts.append(float(m.get("wall_elapsed_s") or 0))
            if isinstance(m.get("server_startup_s"), (int, float)):
                startup_parts.append(float(m["server_startup_s"]))
        wall_total = round(sum(wall_parts), 3)
        service_wall_total = round(sum(service_parts), 3)
        server_startup_total = round(sum(startup_parts), 3) if startup_parts else None
        elapsed_vals = [float(r.get("elapsed_s") or 0) for r in recs.values()]
        n = len(recs)
        first_tool = collections.Counter(str(r.get("first_tool")) for r in recs.values())
        order_dist = collections.Counter(
            len(r.get("executed_order") or []) for r in recs.values())
        call_tools = collections.Counter()
        expert_calls_total = 0
        expert_inference_s = 0.0
        pim_called = 0
        format_retries = 0
        vvf = 0
        synth_status = collections.Counter()
        synth_done = 0
        trigger_counts = collections.Counter()
        status_counts = collections.Counter()
        model_turns = []
        first_verdict_n = 0
        changed_verdict_n = 0
        changed_local_n = 0
        lc_retests = 0
        autonomous = 0
        failed_req = 0
        unexec = 0
        for sid, rec in recs.items():
            a = audits.get("D" if group == "D_fast" else "E", {}).get(sid) or {}
            evs = a.get("investigation_events") or []
            for ev in evs:
                if ev.get("kind") == "expert_measurement":
                    call_tools[str(ev.get("tool"))] += 1
            expert_calls_total += int(rec.get("expert_calls") or 0)
            expert_inference_s += float(rec.get("expert_inference_s") or 0)
            pim_called += int(bool(rec.get("pim_called")))
            format_retries += int(rec.get("format_retries") or 0)
            vvf += int(bool(rec.get("verdict_validation_failed")))
            synth_status[str(rec.get("synthesis_status"))] += 1
            synth_done += int(rec.get("synthesis_status") == "completed")
            tl = ((a.get("investigation_state") or {}).get("timeline_summary") or {})
            trigger_counts.update(tl.get("request_trigger_counts") or {})
            status_counts.update(tl.get("request_status_counts") or {})
            if isinstance(rec.get("model_turns"), (int, float)):
                model_turns.append(float(rec["model_turns"]))
            elif isinstance(rec.get("model_turn_count"), (int, float)):
                model_turns.append(float(rec["model_turn_count"]))
            fva = a.get("first_verdict_attempt")
            if fva:
                first_verdict_n += 1
                if fva.get("verdict") and rec.get("verdict") != fva.get("verdict"):
                    changed_verdict_n += 1
                if (fva.get("local_manipulation") and
                        rec.get("local_manipulation") != fva.get("local_manipulation")):
                    changed_local_n += 1
            lc_retests += int(tl.get("requests_last_check_retest") or 0)
            autonomous += int(tl.get("requests_autonomous_total") or 0)
            failed_req += int(tl.get("expert_requests_failed") or 0)
            unexec += int(tl.get("expert_requests_unexecuted") or 0)
        gpu_peaks = []
        gpu_utils = []
        gpu_mem_means = []
        for m in metas:
            gs = m.get("gpu_summary") or {}
            for key in ("max_memory_used_mb", "peak_used_mb", "max_used_mb",
                        "peak_gb", "max_memory_gb", "mem_used_mb_max"):
                v = gs.get(key)
                if isinstance(v, (int, float)):
                    gpu_peaks.append(v * 1024 if "gb" in key else v)
            if isinstance(gs.get("gpu_util_mean"), (int, float)):
                gpu_utils.append(float(gs["gpu_util_mean"]))
            if isinstance(gs.get("mem_used_mb_mean"), (int, float)):
                gpu_mem_means.append(float(gs["mem_used_mb_mean"]))
        # also gpu_samples.jsonl max memory.used if present
        max_gpu_mb = None
        for batch in ("batch1", "batch2"):
            gp = EXP / group / batch / "gpu_samples.jsonl"
            if gp.exists():
                for line in gp.read_text(encoding="utf-8").splitlines():
                    try:
                        x = json.loads(line)
                    except Exception:  # noqa: BLE001
                        continue
                    for k in ("memory_used_mb", "used_mb", "mem_used_mb",
                              "memory_used_gb", "gpu_memory_used_mb"):
                        v = x.get(k)
                        if isinstance(v, (int, float)):
                            v_mb = v * 1024 if "gb" in k else v
                            max_gpu_mb = max(max_gpu_mb or 0, v_mb)
        out[name] = {
            "n": n,
            "total_wall_s": wall_total,
            "service_wall_s": service_wall_total,
            "server_startup_s": server_startup_total,
            "per_image_wall_s": round(wall_total / n, 3) if n else None,
            "throughput_images_per_hour": round(3600 * n / wall_total, 2)
            if wall_total else None,
            "elapsed_p50_s": round(_percentile(elapsed_vals, 0.5), 3) if elapsed_vals else None,
            "elapsed_p95_s": round(_percentile(elapsed_vals, 0.95), 3) if elapsed_vals else None,
            "elapsed_mean_s": round(statistics.mean(elapsed_vals), 3) if elapsed_vals else None,
            "model_turns_mean": round(statistics.mean(model_turns), 2) if model_turns else None,
            "model_turns_p50": round(_percentile(model_turns, 0.5), 2) if model_turns else None,
            "model_turns_p95": round(_percentile(model_turns, 0.95), 2) if model_turns else None,
            "first_verdict_present_n": first_verdict_n,
            "verdict_changed_after_first_n": changed_verdict_n,
            "local_changed_after_first_n": changed_local_n,
            "peak_vram_mb": max_gpu_mb if max_gpu_mb is not None else (
                max(gpu_peaks) if gpu_peaks else None),
            "gpu_mem_mean_mb": round(statistics.mean(gpu_mem_means), 1)
            if gpu_mem_means else None,
            "gpu_util_mean_pct": round(statistics.mean(gpu_utils), 2)
            if gpu_utils else None,
            "first_tool": dict(first_tool),
            "expert_call_count_distribution": {str(k): v for k, v in sorted(order_dist.items())},
            "expert_tool_executions": dict(call_tools),
            "expert_calls_total": expert_calls_total,
            "expert_calls_per_image": round(expert_calls_total / n, 3) if n else None,
            "expert_inference_s_total": round(expert_inference_s, 3),
            "pim_called_n": pim_called,
            "format_retries_total": format_retries,
            "verdict_validation_failed_n": vvf,
            "synthesis_completed_n": synth_done,
            "synthesis_status_counts": dict(synth_status),
            "request_trigger_counts": dict(trigger_counts),
            "request_status_counts": dict(status_counts),
            "last_check_retest_n": lc_retests,
            "autonomous_addition_n": autonomous,
            "expert_requests_failed_n": failed_req,
            "expert_requests_unexecuted_n": unexec,
            "batches": [
                {"batch": m.get("batch"), "wall_elapsed_s": m.get("wall_elapsed_s"),
                 "n_records": m.get("n_records"),
                 "n_failures": m.get("n_failures"),
                 "gpu_summary": m.get("gpu_summary")}
                for m in metas],
        }
    return out


# ---------------------------------------------------------------------------
# Special dataset analyses
# ---------------------------------------------------------------------------

def _report_text_for(rec, trace):
    if not rec:
        return ""
    parts = [rec.get("report"), rec.get("reasoning"), rec.get("synthesis")]
    if trace:
        fv = trace.get("final_verdict") or {}
        parts.extend([fv.get("report"), fv.get("synthesis"),
                      (fv.get("independent_synthesis") or {}).get("output_text")])
    return " ".join(str(x or "") for x in parts)


def _parse_fakeflickr_notes(notes: str):
    if not notes:
        return None, None
    if notes == "real":
        return "real", None
    if " / " in notes:
        base, editor = notes.split(" / ", 1)
        return base, editor
    return notes, None


def special_fakeflickr(rows, groups, audits, det):
    sub = [r for r in rows if r["dataset"] == "FakeFlickr"]
    out_rows = []
    for r in sub:
        sid = r["sample_id"]
        base, editor = _parse_fakeflickr_notes(r.get("notes") or "")
        d = det.get(sid, {})
        row = {
            **r, "ff_base": base, "ff_editor": editor,
            "B_trufor_hit": (d.get("loc", {}).get("B") or {}).get("hit"),
            "C_pim_hit": (d.get("loc", {}).get("C") or {}).get("hit"),
            "E_deep_hit": (d.get("loc", {}).get("E") or {}).get("hit"),
            "C_pim_has_high": (d.get("loc", {}).get("C") or {}).get("has_high"),
        }
        out_rows.append(row)
    def summarize(filter_fn):
        rs = [r for r in out_rows if filter_fn(r)]
        if not rs:
            return None
        def mean(key):
            xs = [float(r[key]) for r in rs if isinstance(r.get(key), (int, float))]
            return round(sum(xs) / len(xs), 4) if xs else None
        return {
            "n": len(rs),
            "A_probe": {
                "score_mean": mean("A_probe_score"),
                "fake_decision_n": sum(r.get("A_probe_decision") == "Fake" for r in rs),
                "overall_correct": sum(r.get("A_probe_overall_outcome") == "correct" for r in rs),
            },
            "B_trufor": {
                "score_mean": mean("B_trufor_score"),
                "tampered_decision_n": sum(r.get("B_trufor_local_decision") == "Tampered" for r in rs),
                "strong_candidate_n": sum(bool(r.get("B_trufor_strong_candidate")) for r in rs),
                "local_correct": sum(r.get("B_trufor_local_outcome") == "correct" for r in rs),
                "hit_n": sum(bool(r.get("B_trufor_hit")) for r in rs),
            },
            "C_pim": {
                "high_fraction_mean": mean("C_pim_high_fraction"),
                "peak_mean": mean("C_pim_peak"),
                "has_high_n": sum(bool(r.get("C_pim_has_high_0.5")) for r in rs),
                "hit_n": sum(bool(r.get("C_pim_hit")) for r in rs),
            },
            "D_fast": {
                "overall_correct": sum(r.get("D_fast_overall_outcome") == "correct" for r in rs),
                "local_correct": sum(r.get("D_fast_local_outcome") == "correct" for r in rs),
                "active_abstain_overall": sum(r.get("D_fast_overall_outcome") == "active_abstain" for r in rs),
                "active_abstain_local": sum(r.get("D_fast_local_outcome") == "active_abstain" for r in rs),
            },
            "E_deep": {
                "overall_correct": sum(r.get("E_deep_overall_outcome") == "correct" for r in rs),
                "local_correct": sum(r.get("E_deep_local_outcome") == "correct" for r in rs),
                "active_abstain_overall": sum(r.get("E_deep_overall_outcome") == "active_abstain" for r in rs),
                "active_abstain_local": sum(r.get("E_deep_local_outcome") == "active_abstain" for r in rs),
                "hit_n": sum(bool(r.get("E_deep_hit")) for r in rs),
            },
        }
    return {
        "rows": out_rows,
        "by_group": {g: summarize(lambda r, gg=g: r["group"] == gg)
                     for g in ("R", "G", "T", "E")},
        "by_group_base": {
            f"{g}/{b}": summarize(lambda r, gg=g, bb=b: r["group"] == gg and r.get("ff_base") == bb)
            for g, b in sorted({(r["group"], r.get("ff_base")) for r in out_rows})
        },
        "by_group_base_editor": {
            f"{g}/{b}/{e}": summarize(lambda r, gg=g, bb=b, ee=e: r["group"] == gg
                                      and r.get("ff_base") == bb and r.get("ff_editor") == ee)
            for g, b, e in sorted({(r["group"], r.get("ff_base"), r.get("ff_editor"))
                                   for r in out_rows})
        },
    }


def _load_tif_mask(path: Path, width: int, height: int):
    if not path.exists():
        return None
    try:
        with Image.open(path) as im:
            arr = np.asarray(im.convert("L"))
        if arr.shape[:2] != (height, width):
            arr = cv2.resize(arr, (width, height), interpolation=cv2.INTER_NEAREST)
        return arr > 0
    except Exception:  # noqa: BLE001
        return None


def special_coverage(rows, groups, audits, det):
    sub = [r for r in rows if r["dataset"] == "COVERAGE"]
    out_rows = []
    for r in sub:
        sid = r["sample_id"]
        d = det.get(sid, {})
        item = dict(r)
        item["B_hit"] = (d.get("loc", {}).get("B") or {}).get("hit")
        item["C_hit"] = (d.get("loc", {}).get("C") or {}).get("hit")
        item["E_hit"] = (d.get("loc", {}).get("E") or {}).get("hit")
        item["D_hit"] = (d.get("loc", {}).get("D") or {}).get("hit")
        if r.get("group") == "T":
            src = str(r.get("source_id"))
            base = ROOT / "dataset/COVERAGE/mask"
            w, h = int(r.get("width") or 0), int(r.get("height") or 0)
            masks = {}
            for name in ("copy", "paste", "forged"):
                masks[name] = _load_tif_mask(base / f"{src}{name}.tif", w, h)
            # Compute response distribution for B/C maps on copy/paste/forged/outside
            image = cv2.imread(str(PILOT_IMG_ROOT / _inputs_by_global[sid]["image"]))
            for method, rec_path in (
                    ("B", (groups["B"].get(sid, {}).get("trufor") or {}).get("map_cache_path")),
                    ("C", (groups["C"].get(sid, {}).get("pim") or {}).get("map_cache_path"))):
                if not rec_path or not Path(rec_path).exists() or image is None:
                    continue
                arr = np.load(rec_path, allow_pickle=True)
                if method == "B":
                    m = arr["map"] if "map" in arr.files else None
                    if m is not None:
                        m = np.asarray(m, dtype=np.float64)
                        if m.shape[:2] != (h, w):
                            m = cv2.resize(m, (w, h), interpolation=cv2.INTER_LINEAR)
                else:
                    key = "map_uint8" if "map_uint8" in arr.files else "map"
                    m = np.asarray(arr[key], dtype=np.float64)
                    if key == "map_uint8":
                        m = m / 255.0
                    if m.shape[:2] != (h, w):
                        m = cv2.resize(m, (w, h), interpolation=cv2.INTER_LINEAR)
                if m is None:
                    continue
                high = m >= 0.5
                total_high = int(high.sum())
                for name in ("copy", "paste", "forged"):
                    mk = masks.get(name)
                    item[f"{method}_high_frac_in_{name}"] = (
                        round(float((high & mk).sum() / max(1, total_high)), 4)
                        if mk is not None and total_high else None)
                    item[f"{method}_mean_response_in_{name}"] = (
                        round(float(m[mk].mean()), 4) if mk is not None and mk.any() else None)
                if masks.get("forged") is not None:
                    any_forged = masks["forged"]
                    other = ~any_forged
                    item[f"{method}_high_frac_outside_forged"] = (
                        round(float((high & other).sum() / max(1, total_high)), 4)
                        if total_high else None)
        out_rows.append(item)
    return {"rows": out_rows}


def special_openforensics(rows, groups, audits, det):
    sub = [r for r in rows if r["dataset"] == "OpenForensics"]
    # Load Val_poly for fake/real face bbox rectangles per source image.
    poly_path = ROOT / "dataset/OpenForensics/Val_poly.json"
    faces_by_image = {}
    try:
        poly = _read_json(poly_path)
        img_by_id = {i["id"]: i for i in poly.get("images") or []}
        for ann in poly.get("annotations") or []:
            im = img_by_id.get(ann.get("image_id")) or {}
            name = Path(str(im.get("file_name") or "")).name
            if not name:
                continue
            faces_by_image.setdefault(name, []).append({
                "category": int(ann.get("category_id") or 0),
                "bbox": ann.get("bbox"),  # xywh pixels
                "area": ann.get("area"),
            })
    except Exception:  # noqa: BLE001
        poly = None
    out_rows = []
    for r in sub:
        sid = r["sample_id"]
        d = det.get(sid, {})
        item = dict(r)
        item["B_hit"] = (d.get("loc", {}).get("B") or {}).get("hit")
        item["C_hit"] = (d.get("loc", {}).get("C") or {}).get("hit")
        item["E_hit"] = (d.get("loc", {}).get("E") or {}).get("hit")
        item["D_hit"] = (d.get("loc", {}).get("D") or {}).get("hit")
        # face annotation overlap for B/C high bbox and E final region
        img_name = Path(str(r.get("source_id") or "")).name
        faces = faces_by_image.get(img_name, [])
        item["face_annotations_n"] = len(faces)
        item["fake_faces_n"] = sum(f["category"] == 1 for f in faces)
        item["real_faces_n"] = sum(f["category"] == 0 for f in faces)
        w, h = int(r.get("width") or 0), int(r.get("height") or 0)
        item["face_bboxes"] = faces
        # response fraction inside fake/real face rectangles for B/C
        for method, rec_path in (
                ("B", (groups["B"].get(sid, {}).get("trufor") or {}).get("map_cache_path")),
                ("C", (groups["C"].get(sid, {}).get("pim") or {}).get("map_cache_path"))):
            if not rec_path or not Path(rec_path).exists() or not faces:
                continue
            arr = np.load(rec_path, allow_pickle=True)
            if method == "B":
                m = arr["map"] if "map" in arr.files else None
                if m is not None:
                    m = np.asarray(m, dtype=np.float64)
                    if m.shape[:2] != (h, w):
                        m = cv2.resize(m, (w, h), interpolation=cv2.INTER_LINEAR)
            else:
                key = "map_uint8" if "map_uint8" in arr.files else "map"
                m = np.asarray(arr[key], dtype=np.float64)
                if key == "map_uint8":
                    m = m / 255.0
                if m.shape[:2] != (h, w):
                    m = cv2.resize(m, (w, h), interpolation=cv2.INTER_LINEAR)
            if m is None:
                continue
            high = m >= 0.5
            total_high = int(high.sum())
            for cat, label in ((1, "fake_face"), (0, "real_face")):
                boxes = [f["bbox"] for f in faces if f["category"] == cat
                         and isinstance(f.get("bbox"), list) and len(f["bbox"]) == 4]
                if not boxes:
                    item[f"{method}_high_frac_in_{label}"] = None
                    item[f"{method}_peak_in_{label}"] = None
                    continue
                union = np.zeros((h, w), bool)
                for x, y, bw, bh in boxes:
                    x0 = max(0, int(round(x))); y0 = max(0, int(round(y)))
                    x1 = min(w, int(round(x + bw))); y1 = min(h, int(round(y + bh)))
                    if x1 > x0 and y1 > y0:
                        union[y0:y1, x0:x1] = True
                item[f"{method}_high_frac_in_{label}"] = (
                    round(float((high & union).sum() / max(1, total_high)), 4)
                    if total_high else None)
                item[f"{method}_peak_in_{label}"] = (
                    round(float(m[union].max()), 4) if union.any() else None)
        out_rows.append(item)
    return {"rows": out_rows}


def special_doctamper(rows, groups, audits, det, groups_traces):
    sub = [r for r in rows if r["dataset"] == "DocTamper"]
    out_rows = []
    for r in sub:
        sid = r["sample_id"]
        d = det.get(sid, {})
        item = dict(r)
        item["B_hit"] = (d.get("loc", {}).get("B") or {}).get("hit")
        item["C_hit"] = (d.get("loc", {}).get("C") or {}).get("hit")
        item["E_hit"] = (d.get("loc", {}).get("E") or {}).get("hit")
        item["D_hit"] = (d.get("loc", {}).get("D") or {}).get("hit")
        item["B_iou_bbox"] = (d.get("loc", {}).get("B") or {}).get("iou_bbox")
        item["C_iou_bbox"] = (d.get("loc", {}).get("C") or {}).get("iou_bbox")
        item["E_iou_bbox"] = (d.get("loc", {}).get("E") or {}).get("iou_bbox")
        e_rec = groups["E"].get(sid) or {}
        tr = groups_traces.get("E", {}).get(sid)
        text = _report_text_for(e_rec, tr)
        item["E_mentions_text_or_number"] = any(
            k in text for k in ("文字", "数字", "字体", "排版", "文本", "字母"))
        item["E_mentions_document"] = any(
            k in text for k in ("文档", "票据", "表格", "印章", "印刷"))
        out_rows.append(item)
    return {"rows": out_rows}


_CORD_VISIBLE_REDACTION_NOTES = {
    "cord_099": "票据照片顶部商户抬头区与底部部分信息呈明显模糊/低清晰度遮挡，中部明细清晰。",
    "cord_013": "票据顶部商户名/抬头区域呈粉色/白色条状打码模糊，纸面与下半部金额清晰。",
    "cord_033": "票据上半部（抬头与明细）大面积明显模糊/像素化遮挡，下半部菜品行与总额较清晰。",
    "cord_082": "票据顶部商户名/地址行明显模糊打码，中部消费明细清晰，底部找零/签字区存在遮挡。",
}


def special_cord(rows, groups, audits, groups_traces):
    sub = [r for r in rows if r["dataset"] == "CORD"]
    terms = ("打码", "遮挡", "马赛克", "模糊", "隐私", "脱敏", "隐去",
             "redact", "blur", "mask", "privacy")
    out_rows = []
    for r in sub:
        sid = r["sample_id"]
        row = {"sample_id": sid, "source_id": r["source_id"],
               "path": r.get("image_path"), "width": r.get("width"),
               "height": r.get("height"),
               "visible_redaction_observation": _CORD_VISIBLE_REDACTION_NOTES.get(
                   str(r.get("source_id")), "无人工标注；仅审核员观察")}
        for prefix in ("A_probe", "B_trufor", "C_pim", "D_fast", "E_deep"):
            row[f"{prefix}_verdict"] = r.get(f"{prefix}_verdict") if prefix in ("D_fast", "E_deep") else None
        row.update({k: v for k, v in r.items() if k.startswith(
            ("A_probe_", "B_trufor_", "C_pim_", "D_fast_", "E_deep_"))})
        b = groups["B"].get(sid, {}).get("trufor") or {}
        c = groups["C"].get(sid, {}).get("pim") or {}
        row["B_trufor_peak_region_bbox"] = (b.get("region_summary") or {}).get(
            "high_response_bbox_normalized_1000")
        row["C_pim_peak_region_bbox"] = (c.get("region_summary") or {}).get(
            "pim_high_response_bbox_normalized_1000")
        for group in ("E", "D"):
            rec = groups[group].get(sid) or {}
            tr = groups_traces.get(group, {}).get(sid)
            text = _report_text_for(rec, tr)
            row[f"{group}_mentions_privacy"] = any(
                t.lower() in text.lower() for t in terms)
            row[f"{group}_report_excerpt"] = text[:500]
            fv = (tr or {}).get("final_verdict") if tr else None
            row[f"{group}_synthesis_excerpt"] = str(
                (rec.get("synthesis") or (fv or {}).get("synthesis")
                 or (fv or {}).get("independent_synthesis")
                 or ""))[:500]
            row[f"{group}_regions"] = rec.get("suspicious_regions") or []
        out_rows.append(row)
    return {"rows": out_rows}


# ---------------------------------------------------------------------------
# Error attribution & audit summaries
# ---------------------------------------------------------------------------

def _agent_evidence_sets(trace):
    tools = set()
    if not trace:
        return tools, []
    for tok in trace.get("evidence_chain") or []:
        if not isinstance(tok, dict):
            continue
        cid = str(tok.get("call_id") or "").lower()
        src = str(tok.get("source") or "").lower()
        if tok.get("status") == "failed":
            continue
        for name in ("probe", "trufor", "pim"):
            if cid == name or name in src:
                tools.add(name)
    return tools, list(trace.get("evidence_chain") or [])


def _candidate_hit_mask(cands, mask):
    hits = []
    for cand in cands or []:
        bbox = cand.get("bbox_normalized_1000")
        if not bbox or not mask:
            continue
        ri = regions_iou([{"bbox": bbox}], mask)
        if ri.get("hit"):
            hits.append(cand)
    return hits


def error_attribution(rows, groups, audits, det, groups_traces):
    primary = [r for r in rows if r.get("score_primary")]
    per_image = []
    counts = collections.Counter()
    for r in primary:
        sid = r["sample_id"]
        item = {"sample_id": sid, "dataset": r["dataset"], "group": r["group"],
                "label": r["label"], "local": r["local"],
                "mask_kind": r.get("mask_kind")}
        # outcomes
        for k in ("A_probe_overall_outcome", "B_trufor_local_outcome",
                  "D_fast_overall_outcome", "D_fast_local_outcome",
                  "E_deep_overall_outcome", "E_deep_local_outcome"):
            item[k] = r.get(k)
        # agent recovered/introduced vs single expert
        for ag, single, dim in (
                ("E_deep", "A_probe", "overall"),
                ("D_fast", "A_probe", "overall"),
                ("E_deep", "B_trufor", "local"),
                ("D_fast", "B_trufor", "local")):
            ag_out = r.get(f"{ag}_{dim}_outcome")
            single_out = r.get(f"{single}_{'overall' if dim == 'overall' else 'local'}_outcome")
            item[f"{ag}_vs_{single}_{dim}"] = (
                "recovered" if single_out == "error" and ag_out == "correct" else
                "introduced_error" if single_out == "correct" and ag_out == "error" else
                "both_correct" if single_out == "correct" and ag_out == "correct" else
                "both_error" if single_out == "error" and ag_out == "error" else
                "other")
            if item[f"{ag}_vs_{single}_{dim}"] in ("recovered", "introduced_error"):
                counts[f"{ag}_vs_{single}_{dim}_{item[f'{ag}_vs_{single}_{dim}']}"] += 1
        # localization context
        loc = det.get(sid, {}).get("loc") or {}
        b_loc = loc.get("B") or {}
        c_loc = loc.get("C") or {}
        e_loc = loc.get("E") or {}
        b_hit = bool(b_loc.get("hit"))
        c_hit = bool(c_loc.get("hit"))
        e_hit = bool(e_loc.get("hit"))
        item.update({
            "B_loc_hit": b_hit, "C_loc_hit": c_hit, "E_loc_hit": e_hit,
            "B_has_high": bool(b_loc.get("has_high")),
            "C_has_high": bool(c_loc.get("has_high")),
            "E_has_region": bool(e_loc.get("has_region")),
        })
        # expert / agent calls
        e_trace = groups_traces.get("E", {}).get(sid)
        d_trace = groups_traces.get("D", {}).get(sid)
        e_tools, e_chain = _agent_evidence_sets(e_trace)
        d_tools, d_chain = _agent_evidence_sets(d_trace)
        item["E_called_tools"] = "|".join(sorted(e_tools))
        item["D_called_tools"] = "|".join(sorted(d_tools))
        # expert missed actual edit / wrong localization
        if r.get("local") == "Tampered":
            if not b_hit and not c_hit:
                if b_loc.get("has_high") or c_loc.get("has_high"):
                    item["expert_issue"] = "high_response_but_localization_wrong"
                    counts["expert_issue:high_response_but_localization_wrong"] += 1
                else:
                    item["expert_issue"] = "no_expert_detection"
                    counts["expert_issue:no_expert_detection"] += 1
            else:
                item["expert_issue"] = "hit"
                counts["expert_issue:hit"] += 1
            # uncalled expert would hit (independent test)
            if b_hit and "trufor" not in e_tools:
                item["E_uncalled_trufor_would_hit"] = True
                counts["E_uncalled_trufor_would_hit"] += 1
            if c_hit and "pim" not in e_tools:
                item["E_uncalled_pim_would_hit"] = True
                counts["E_uncalled_pim_would_hit"] += 1
            if b_hit and "trufor" not in d_tools:
                item["D_uncalled_trufor_would_hit"] = True
                counts["D_uncalled_trufor_would_hit"] += 1
            if c_hit and "pim" not in d_tools:
                item["D_uncalled_pim_would_hit"] = True
                counts["D_uncalled_pim_would_hit"] += 1
        # strong candidate hit & adoption by E/D
        mask = det.get(sid, {}).get("mask")
        b_rec = groups["B"].get(sid, {}).get("trufor") or {}
        c_rec = groups["C"].get(sid, {}).get("pim") or {}
        b_strong_hits = _candidate_hit_mask(
            [c for c in (b_rec.get("candidates") or [] ) if c.get("strong_candidate")],
            mask)
        c_strong_hits = _candidate_hit_mask(
            [c for c in (c_rec.get("candidates") or [] ) if c.get("strong_candidate")],
            mask)
        item["B_strong_hit_candidates"] = len(b_strong_hits)
        item["C_strong_hit_candidates"] = len(c_strong_hits)
        if b_strong_hits or c_strong_hits:
            item["strong_hit_evidence_present"] = True
            counts["strong_hit_evidence_present"] += 1
            if r.get("E_deep_local") != "Tampered" or not e_hit:
                item["strong_hit_not_adopted_E"] = True
                counts["strong_hit_not_adopted_E"] += 1
            if r.get("D_fast_local") != "Tampered":
                item["strong_hit_not_adopted_D"] = True
                counts["strong_hit_not_adopted_D"] += 1
        # visual conflicts / abstention/audit flags
        for ag, key in (("E_deep", "E"), ("D_fast", "D")):
            a = audits.get(key, {}).get(sid) or {}
            ab_l = ((a.get("abstention_reasons") or {}).get("local") or {})
            ab_o = ((a.get("abstention_reasons") or {}).get("overall") or {})
            subs = {x.get("code") for x in ab_l.get("subreasons") or []}
            item[f"{ag}_local_visual_conflict"] = bool(
                subs & {"local_expert_visual_conflict", "probe_visual_conflict"})
            item[f"{ag}_local_tags"] = {
                "assessment": r.get(f"{ag}_local_assessment"),
                "conflation": bool(r.get(f"{ag}_local_conflation")),
                "conservative": bool(r.get(f"{ag}_local_conservative")),
            }
            item[f"{ag}_local_assessment"] = r.get(f"{ag}_local_assessment")
            item[f"{ag}_local_conflation"] = bool(r.get(f"{ag}_local_conflation"))
            item[f"{ag}_local_conservative"] = bool(
                r.get(f"{ag}_local_conservative"))
            if item[f"{ag}_local_visual_conflict"]:
                counts[f"{ag}_local_visual_conflict"] += 1
            if bool(r.get(f"{ag}_local_conservative")):
                counts[f"{ag}_local_conservative"] += 1
            # premature / investigation
            tl = ((a.get("investigation_state") or {}).get("timeline_summary") or {})
            fva = a.get("first_verdict_attempt") or {}
            if fva:
                rem = fva.get("remaining_available_tools") or {}
                ls = (fva.get("local_investigation") or {}).get("status")
                if ls != "Measured" and (rem.get("local") or []):
                    item[f"{ag}_first_verdict_before_local_measure"] = True
                    counts[f"{ag}_first_verdict_before_local_measure"] += 1
            if int(tl.get("requests_last_check_retest") or 0) > 0:
                counts[f"{ag}_has_last_check_retest"] += 1
            if int(tl.get("expert_requests_unexecuted") or 0) > 0:
                counts[f"{ag}_unexecuted_request"] += 1
        per_image.append(item)
    # Delivered-evidence strong candidate presence/adoption and candidate hit/adoption stats
    delivered_strong = collections.Counter()
    delivered_adoption = collections.Counter()
    for r in primary:
        sid = r["sample_id"]
        rec = groups.get("E", {}).get(sid) or {}
        audit = audits.get("E", {}).get(sid) or {}
        ea = audit.get("evidence_audit") or {}
        strong_present = bool(ea.get("strong_local_candidate_present"))
        st_trufor = bool(ea.get("strong_trufor_candidate_present"))
        st_pim = bool(ea.get("strong_pim_candidate_present"))
        dual = bool(ea.get("dual_same_region_present"))
        if strong_present:
            delivered_strong["E_strong_present"] += 1
        if st_trufor:
            delivered_strong["E_strong_trufor_present"] += 1
        if st_pim:
            delivered_strong["E_strong_pim_present"] += 1
        if dual:
            delivered_strong["E_dual_same_region_present"] += 1
        if strong_present:
            # adopted if final is Tampered and a strong delivered candidate bbox
            # intersects a final suspicious region (or final local is Tampered)
            cands = [c for c in (ea.get("candidates") or [])
                     if c.get("strong_candidate")]
            adopted = False
            if rec.get("local_manipulation") == "Tampered":
                regs = rec.get("suspicious_regions") or []
                if not cands:
                    adopted = True
                for c in cands:
                    cb = c.get("bbox_normalized_1000")
                    for rg in regs:
                        rb = rg.get("bbox") if isinstance(rg, dict) else None
                        if cb and rb:
                            rel_ok = False
                            try:
                                y0 = max(cb[0], rb[0]); x0 = max(cb[1], rb[1])
                                y1 = min(cb[2], rb[2]); x1 = min(cb[3], rb[3])
                                if y1 > y0 and x1 > x0:
                                    rel_ok = True
                            except Exception:  # noqa: BLE001
                                rel_ok = False
                            if rel_ok:
                                adopted = True
            if adopted:
                delivered_adoption["E_strong_adopted"] += 1
            else:
                delivered_adoption["E_strong_not_adopted"] += 1
        # B/C candidate-level hit counts (independent expert evidence; offline mask)
        mask = det.get(sid, {}).get("mask")
        for name, recs in (("B", groups["B"].get(sid, {}).get("trufor") or {}),
                           ("C", groups["C"].get(sid, {}).get("pim") or {})):
            cands = recs.get("candidates") or []
            for c in cands:
                hit = bool(_candidate_hit_mask([c], mask))
                delivered_strong[f"{name}_candidates_total"] += 1
                if hit:
                    delivered_strong[f"{name}_candidates_hit_mask"] += 1
                    if rec.get("local_manipulation") == "Tampered":
                        delivered_strong[f"{name}_candidate_hit_adopted_local_Tampered"] += 1
    # Delivered-vs-candidate adoption (distinguish what was actually shown to
    # the Agent from shared-cache measurements that were never requested).
    def _bbox_overlap(a, b):
        try:
            return (min(a[2], b[2]) > max(a[0], b[0]) and
                    min(a[3], b[3]) > max(a[1], b[1]))
        except Exception:  # noqa: BLE001
            return False

    def _regions_overlap_regions(regs, bbox):
        if not bbox:
            return False
        for rg in regs or []:
            rb = rg.get("bbox") if isinstance(rg, dict) else None
            if rb and _bbox_overlap(rb, bbox):
                return True
        return False

    delivered_candidates = collections.Counter()
    delivered_details = {}
    for r in primary:
        sid = r["sample_id"]
        mask = det.get(sid, {}).get("mask")
        e_rec = groups.get("E", {}).get(sid) or {}
        em = e_rec.get("local_manipulation")
        e_regs = e_rec.get("suspicious_regions") or []
        e_audit = audits.get("E", {}).get(sid) or {}
        d_rec = groups.get("D", {}).get(sid) or {}
        d_fake = d_rec.get("verdict") == "Fake"
        e_any_hit = False
        e_any_hit_adopted = False
        e_trufor_hit = False
        e_pim_hit = False
        # Actual delivered candidates are those present in the visible evidence
        # tokens captured by the read-only audit (the model sees a subset of
        # all cached expert candidates).
        for group_label, audit in (("E", e_audit), ("D", audits.get("D", {}).get(sid) or {})):
            ea = audit.get("evidence_audit") or {}
            seen = set()
            for cnd in ea.get("candidates") or []:
                bbox = cnd.get("bbox_normalized_1000")
                sources = tuple(sorted(cnd.get("sources") or []))
                key = (tuple(bbox) if bbox else None, sources)
                if key in seen:
                    continue
                seen.add(key)
                src_set = set(sources)
                hit = bool(_candidate_hit_mask([cnd], mask))
                strong = bool(cnd.get("strong_candidate"))
                if group_label == "E":
                    adopted = bool(em == "Tampered" and _regions_overlap_regions(e_regs, bbox))
                    verdict_ok = None
                else:
                    adopted = bool(d_fake and bbox)
                    verdict_ok = d_fake
                for src in ("trufor", "pim"):
                    if src not in src_set:
                        continue
                    ex = "B" if src == "trufor" else "C"
                    delivered_candidates[f"{group_label}_{ex}_candidates_delivered"] += 1
                    if hit:
                        delivered_candidates[f"{group_label}_{ex}_candidate_hit"] += 1
                        if group_label == "E":
                            e_any_hit = True
                            if adopted:
                                e_any_hit_adopted = True
                            if src == "trufor":
                                e_trufor_hit = True
                            else:
                                e_pim_hit = True
                            delivered_candidates[
                                f"E_{ex}_candidate_hit_adopted" if adopted
                                else f"E_{ex}_candidate_hit_not_adopted"] += 1
                        else:
                            delivered_candidates[
                                f"D_{ex}_candidate_hit_overall_Fake" if adopted
                                else f"D_{ex}_candidate_hit_not_overall_Fake"] += 1
                    if strong:
                        delivered_candidates[f"{group_label}_strong_{ex}_candidates_delivered"] += 1
                        if group_label == "E":
                            delivered_candidates[
                                f"E_strong_{ex}_hit_adopted" if (hit and adopted)
                                else f"E_strong_{ex}_hit_not_adopted" if hit
                                else f"E_strong_{ex}_present_not_hit"] += 1
                        else:
                            delivered_candidates[
                                f"D_strong_{ex}_hit_overall_Fake" if (hit and adopted)
                                else f"D_strong_{ex}_hit_not_overall_Fake" if hit
                                else f"D_strong_{ex}_present_not_hit"] += 1
        if e_any_hit and not e_any_hit_adopted:
            counts["E_delivered_expert_hit_not_adopted"] += 1
        if e_trufor_hit:
            counts["E_delivered_trufor_hit_images"] += 1
        if e_pim_hit:
            counts["E_delivered_pim_hit_images"] += 1
        # Delivered strong adoption summary
        ea = e_audit.get("evidence_audit") or {}
        if ea.get("strong_trufor_candidate_present") or ea.get("strong_pim_candidate_present"):
            adopted_any = False
            if em == "Tampered":
                for cnd in ea.get("candidates") or []:
                    if not cnd.get("strong_candidate"):
                        continue
                    bbox = cnd.get("bbox_normalized_1000")
                    if _regions_overlap_regions(e_regs, bbox):
                        adopted_any = True
                        break
            counts["E_delivered_strong_trufor_or_pim_present"] += 1
            if adopted_any:
                counts["E_delivered_strong_adopted"] += 1
            else:
                counts["E_delivered_strong_not_adopted"] += 1
        if ea.get("dual_same_region_present"):
            counts["E_dual_same_region_present"] += 1
            if em == "Tampered":
                counts["E_dual_same_region_adopted_local_Tampered"] += 1
    delivered_candidates.update(delivered_details)
    # PIM actual vs uncalled potential
    pim_summary = {}
    for prefix in ("D_fast", "E_deep"):
        sub = [x for x in _pim_evidence_rows(
            [r for r in rows if r.get("score_primary")], groups, audits, det)
            if x["group"] == prefix]
        edited = [x for x in sub if x["truth_local"] == "Tampered"]
        called = [x for x in sub if x["pim_called"]]
        called_ed = [x for x in edited if x["pim_called"]]
        uncalled_ed = [x for x in edited if not x["pim_called"]]
        pim_summary[prefix] = {
            "n": len(sub), "called_n": len(called),
            "delivered_n": sum(1 for x in called if x.get("pim_delivered")),
            "delivered_hit_mask_n": sum(1 for x in called if x.get("pim_evidence_hit_mask")),
            "called_edited_n": len(called_ed),
            "called_edited_hit_mask_n": sum(1 for x in called_ed if x.get("pim_evidence_hit_mask")),
            "uncalled_edited_n": len(uncalled_ed),
            "uncalled_edited_potential_hit_n": sum(
                1 for x in uncalled_ed if x.get("pim_uncalled_map_hit_mask")),
            "uncalled_edited_potential_hit_rate": _rate(
                sum(1 for x in uncalled_ed if x.get("pim_uncalled_map_hit_mask")),
                len(uncalled_ed)),
            "trigger_counts": dict(collections.Counter(
                x.get("pim_trigger") for x in called if x.get("pim_trigger"))),
            "role_counts": dict(collections.Counter(
                x.get("pim_call_role") for x in called if x.get("pim_call_role"))),
        }
    # spatial findings from E/D audits
    spatial_counts = collections.Counter()
    spatial_rows = []
    for key in ("E", "D"):
        for sid, a in audits.get(key, {}).items():
            sp = (a.get("spatial_evidence_audit") or {})
            for f in sp.get("findings") or []:
                if not isinstance(f, dict):
                    continue
                code = f.get("code") or f.get("finding_code")
                spatial_counts[f"{key}:{code}"] += 1
                spatial_rows.append({
                    "group": key, "sample_id": sid, "code": code,
                    "status": f.get("audit_status"), "bbox": f.get("bbox"),
                    "why": f.get("why"),
                    "excerpt": str(f.get("model_exclusion_excerpt") or "")[:500],
                })
    return {"per_image": per_image, "counts": dict(counts),
            "delivered_strong": dict(delivered_strong),
            "delivered_adoption": dict(delivered_adoption),
            "delivered_candidates": dict(delivered_candidates),
            "pim_summary": pim_summary,
            "spatial_counts": dict(spatial_counts),
            "spatial_rows": spatial_rows}


def abstention_summary(rows, audits):
    out = {"overall": {}, "local": {}, "cases": []}
    for dim, field in (("overall", "overall"), ("local", "local")):
        reasons = collections.Counter()
        subs = collections.Counter()
        upper = collections.Counter()
        assessments = collections.Counter()
        active = 0; system = 0; total_abstain = 0
        cases = []
        for group_key, prefix in (("D", "D_fast"), ("E", "E_deep")):
            for r in rows:
                if not r.get("score_primary"):
                    continue
                label = r.get(f"{prefix}_verdict") if dim == "overall" else r.get(f"{prefix}_local")
                if label != "Uncertain":
                    continue
                total_abstain += 1
                a = audits.get(group_key, {}).get(r["sample_id"]) or {}
                ab = ((a.get("abstention_reasons") or {}).get(dim) or {})
                if ab.get("system_execution_failure"):
                    system += 1
                else:
                    active += 1
                pr = ab.get("primary_reason")
                if pr:
                    reasons[pr] += 1
                for rr in ab.get("reasons") or []:
                    pass
                for sr in ab.get("subreasons") or []:
                    subs[sr.get("code")] += 1
                if ab.get("upper_category"):
                    upper[ab["upper_category"]] += 1
                assess = r.get(f"{prefix}_{dim}_assessment") if dim in ("overall", "local") else None
                if assess:
                    assessments[assess] += 1
                cases.append({
                    "group": prefix, "sample_id": r["sample_id"],
                    "dataset": r["dataset"], "truth_local": r.get("local"),
                    "truth_overall": r.get("label"),
                    "local": r.get(f"{prefix}_local"),
                    "verdict": r.get(f"{prefix}_verdict"),
                    "primary_reason": pr,
                    "upper_category": ab.get("upper_category"),
                    "subreasons": [x.get("code") for x in ab.get("subreasons") or []],
                    "assessment": assess,
                    "conflation": r.get(f"{prefix}_{dim}_conflation"),
                    "conservative": r.get(f"{prefix}_{dim}_conservative"),
                    "raw_excerpt": str(ab.get("raw_text_excerpt") or "")[:400],
                })
        out[dim] = {
            "total_abstain": total_abstain,
            "active_abstain": active,
            "system_failure": system,
            "primary_reason_counts": dict(reasons),
            "subreason_counts": dict(subs),
            "upper_category_counts": dict(upper),
            "assessment_counts": dict(assessments),
            "cases": cases,
        }
    return out


def _annotate_assessments(rows, groups, audits):
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        import analyze_investigation_audit_14170 as aa
    except Exception:  # noqa: BLE001
        aa = None
    if aa is None:
        return
    for r in rows:
        for group_key, prefix in (("D", "D_fast"), ("E", "E_deep")):
            rec = groups[group_key].get(r["sample_id"])
            audit = audits.get(group_key, {}).get(r["sample_id"])
            if not rec or not audit:
                continue
            for dim in ("overall", "local"):
                try:
                    assess, confl, cons = aa._assessment_for(
                        audit, rec, dim, str(r.get("label") or ""),
                        str(r.get("local") or ""))
                except Exception:  # noqa: BLE001
                    assess, confl, cons = "unknown", False, False
                r[f"{prefix}_{dim}_assessment"] = assess
                r[f"{prefix}_{dim}_conflation"] = bool(confl)
                r[f"{prefix}_{dim}_conservative"] = bool(cons)


def _pim_evidence_rows(rows, groups, audits, det):
    out = []
    for r in rows:
        sid = r["sample_id"]
        c = groups["C"].get(sid, {}).get("pim") or {}
        c_hit = bool((det.get(sid, {}).get("loc", {}).get("C") or {}).get("hit"))
        for group_key, prefix in (("D", "D_fast"), ("E", "E_deep")):
            rec = groups[group_key].get(sid) or {}
            audit = audits.get(group_key, {}).get(sid) or {}
            evs = audit.get("investigation_events") or []
            pim_reqs = [e for e in evs if e.get("kind") == "expert_request"
                        and str(e.get("tool")) == "pim"]
            pim_meas = [e for e in evs if e.get("kind") == "expert_measurement"
                        and str(e.get("tool")) == "pim"]
            called = bool(pim_reqs or pim_meas)
            # delivered PIM token candidates / truth hit if available
            trace = None
            tp = rec.get("trace_path")
            if tp:
                p = Path(tp) if Path(tp).is_absolute() else ROOT / tp
                if p.exists():
                    try:
                        trace = _read_json(p)
                    except Exception:  # noqa: BLE001
                        trace = None
            pim_token = None
            for tok in ((trace or {}).get("evidence_chain") or []):
                if isinstance(tok, dict) and (
                        str(tok.get("call_id") or "").lower() == "pim"
                        or "pim" in str(tok.get("source") or "").lower()):
                    pim_token = tok
            pim_evidence_hit = None
            if pim_token:
                mask = det.get(sid, {}).get("mask")
                pim_evidence_hit = bool(_candidate_hit_mask(
                    pim_token.get("candidate_regions") or [], mask))
            trigger = pim_reqs[-1].get("trigger") if pim_reqs else None
            role = pim_reqs[-1].get("pim_call_role") if pim_reqs else None
            final_local = rec.get("local_manipulation")
            out.append({
                "group": prefix,
                "sample_id": sid,
                "dataset": r["dataset"],
                "group_rgte": r["group"],
                "truth_local": r.get("local"),
                "local": final_local,
                "pim_uncalled_map_hit_mask": bool(c_hit) if not called else None,
                "pim_called": called,
                "pim_call_count": len(pim_meas),
                "pim_trigger": trigger,
                "pim_call_role": role,
                "pim_evidence_hit_mask": pim_evidence_hit,
                "pim_evidence_id": (pim_token or {}).get("evidence_id"),
                "pim_delivered": bool(pim_token),
            })
    return out


def main() -> int:
    global EXP, TRUTH_PATH, INPUTS_PATH, PILOT_IMG_ROOT, IMAGE_REL_ROOT
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--exp-dir", type=Path, default=None)
    ap.add_argument("--truth-path", type=Path, default=None)
    ap.add_argument("--inputs-path", type=Path, default=None)
    ap.add_argument("--image-root", type=Path, default=None)
    ap.add_argument("--image-rel-root", type=Path, default=None)
    ap.add_argument("--schema", default="pilot50_analysis_14171/1")
    args = ap.parse_args()
    if args.exp_dir is not None:
        EXP = args.exp_dir.resolve()
    if args.truth_path is not None:
        TRUTH_PATH = args.truth_path.resolve()
    else:
        TRUTH_PATH = EXP / "manifests/truth_50.json"
    if args.inputs_path is not None:
        INPUTS_PATH = args.inputs_path.resolve()
    else:
        INPUTS_PATH = EXP / "manifests/inputs_anon.json"
    if args.image_root is not None:
        PILOT_IMG_ROOT = args.image_root.resolve()
    if args.image_rel_root is not None:
        IMAGE_REL_ROOT = args.image_rel_root
    out_dir = args.out if args.out is not None else EXP / "analysis"
    out_dir.mkdir(parents=True, exist_ok=True)
    truth_list = _read_json(TRUTH_PATH)
    truth_by = {t["sample_id"]: t for t in truth_list}
    inputs_list = _read_json(INPUTS_PATH)
    inputs_by = {x["sample_id"]: x for x in inputs_list}
    global _inputs_by_global
    _inputs_by_global = inputs_by
    groups = {k: _load_group(v) for k, v in (
        ("A", "A_probe"), ("B", "B_trufor"), ("C", "C_pim"),
        ("D", "D_fast"), ("E", "E_deep"))}
    # Audits for Agent D/E (read-only replay from traces)
    audits = {}
    groups_traces = {}
    for key in ("D", "E"):
        audits[key] = {}
        groups_traces[key] = {}
        for sid, rec in groups[key].items():
            trace = _trace_for_record(rec)
            if trace is None:
                continue
            groups_traces[key][sid] = trace
            try:
                audits[key][sid] = audit_from_trace(trace, rec)
            except Exception as exc:  # noqa: BLE001
                audits[key][sid] = {"error": f"{type(exc).__name__}: {exc}"}
    rows = build_per_image(truth_list, inputs_by, groups, audits)
    _annotate_assessments(rows, groups, audits)
    # localization + detection map
    mask_cache = {}
    loc_metrics, det = localization_metrics(rows, groups, inputs_by, truth_by, mask_cache)
    # metrics
    overall = overall_metrics(rows, groups)
    local = local_metrics(rows)
    datasets = dataset_breakdowns(rows)
    costs = cost_metrics(rows, groups, audits)
    special = {}
    special["FakeFlickr"] = special_fakeflickr(rows, groups, audits, det)
    special["COVERAGE"] = special_coverage(rows, groups, audits, det)
    special["OpenForensics"] = special_openforensics(rows, groups, audits, det)
    special["DocTamper"] = special_doctamper(
        rows, groups, audits, det, groups_traces)
    special["CORD"] = special_cord(rows, groups, audits, groups_traces)
    errors = error_attribution(rows, groups, audits, det, groups_traces)
    abst = abstention_summary(rows, audits)
    pim_rows = _pim_evidence_rows(rows, groups, audits, det)
    # Write per-image audit JSONL for D/E
    for key, prefix in (("D", "D_fast"), ("E", "E_deep")):
        with (out_dir / f"audit_{prefix}.jsonl").open("w", encoding="utf-8") as fh:
            for sid, audit in sorted(audits[key].items()):
                fh.write(json.dumps({
                    "sample_id": sid, "group": prefix, "audit": audit,
                }, ensure_ascii=False) + "\n")
    # Unified per-image CSV (join error attribution flags too)
    err_by = {x["sample_id"]: x for x in errors["per_image"]}
    out_rows = []
    for r in rows:
        merged = dict(r)
        for k, v in (err_by.get(r["sample_id"]) or {}).items():
            if k not in merged:
                merged[k] = v
        out_rows.append(merged)
    _write_csv(out_dir / "per_image.csv", out_rows)
    summary = {
        "schema": args.schema,
        "primary_n": sum(1 for r in rows if r.get("score_primary")),
        "cord_observation_n": sum(1 for r in rows if not r.get("score_primary")),
        "truth_counts": {
            "overall": dict(collections.Counter(r["label"] for r in rows
                                                if r.get("score_primary"))),
            "local": dict(collections.Counter(r["local"] for r in rows
                                              if r.get("score_primary"))),
            "group": dict(collections.Counter(r["group"] for r in rows
                                              if r.get("score_primary"))),
            "dataset": dict(collections.Counter(r["dataset"] for r in rows)),
        },
        "overall": overall,
        "local": local,
        "localization": loc_metrics,
        "datasets": datasets,
        "cost": costs,
        "special": special,
        "error_attribution": {
            "counts": errors["counts"],
            "delivered_strong": errors.get("delivered_strong"),
            "delivered_adoption": errors.get("delivered_adoption"),
            "delivered_candidates": errors.get("delivered_candidates"),
            "pim_summary": errors.get("pim_summary"),
            "spatial_counts": errors["spatial_counts"],
            "per_image": errors["per_image"],
        },
        "abstention": abst,
        "pim_evidence": pim_rows,
    }
    _write_json(out_dir / "summary.json", summary)
    for name, payload in (
            ("overall_metrics.json", overall),
            ("local_metrics.json", local),
            ("localization_metrics.json", loc_metrics),
            ("dataset_metrics.json", datasets),
            ("cost_metrics.json", costs),
            ("error_attribution.json", errors),
            ("abstention_summary.json", abst),
            ("special_fakeflickr.json", special["FakeFlickr"]),
            ("special_coverage.json", special["COVERAGE"]),
            ("special_openforensics.json", special["OpenForensics"]),
            ("special_doctamper.json", special["DocTamper"]),
            ("special_cord.json", special["CORD"])):
        _write_json(out_dir / name, payload)
    _write_csv(out_dir / "pim_evidence.csv", pim_rows)
    _write_csv(out_dir / "spatial_citation_audit.csv", errors["spatial_rows"])
    # abstention cases CSV
    ab_rows = []
    for dim in ("overall", "local"):
        for c in abst[dim]["cases"]:
            ab_rows.append({"dimension": dim, **c})
    _write_csv(out_dir / "abstention_cases.csv", ab_rows)
    # CSV of overall/local metrics for quick reference
    metric_rows = []
    for g, m in overall.items():
        if isinstance(m, dict):
            metric_rows.append({"kind": "overall", "group": g, **m})
    for g, m in local.items():
        metric_rows.append({"kind": "local", "group": g, **m})
    _write_csv(out_dir / "metrics_overview.csv", metric_rows)
    print(json.dumps({
        "overall": {k: {kk: v.get(kk) for kk in
                        ("n", "correct", "active_abstain", "error",
                         "accuracy", "balanced_accuracy", "precision",
                         "recall", "f1")}
                    for k, v in overall.items() if isinstance(v, dict)},
        "local": {k: {kk: v.get(kk) for kk in
                      ("n", "correct", "active_abstain", "error",
                       "accuracy", "precision", "recall", "f1")}
                  for k, v in local.items() if isinstance(v, dict) and k != "by_mask_kind"},
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
