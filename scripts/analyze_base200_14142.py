#!/usr/bin/env python3
"""§14.142 200-image seven-group statistics — corrected offline pass (v2).

This script performs an OFFLINE re-analysis of the existing records, traces
and expert measurements.  It does not run any model or expert.

Corrections relative to v1 (archived in scripts/analyze_base200_14142_v1.py and
in the experiment's legacy_v1_14142/ directory):

1. Invalid verdicts / no-parseable conclusions / runtime failures are scored
   as protocol/runtime failures: kept in the total denominator, never counted
   correct, never counted model active abstention, and listed separately.
2. Per-dataset tables are regenerated independently with explicit numerator
   and denominator, and N/A where not applicable.
3. Single-expert metrics separated: PROBE overall truth + whole-image
   AI-generated-source detection; TruFor image-level anomaly score decision
   vs anomaly-map localization; PIM map>=0.5 reported as "存在高响应区域"
   (never as a formal tampering verdict or overall truth score).
4. Unified localization evaluation: primary denominator is all 60 edited
   images, missing/invalid predicted region -> IoU 0; expert raw heatmap,
   called-expert heatmap, Agent output region hit, final Tampered+hit, all-
   edited IoU, non-empty IoU and final-Tampered-subset IoU are separate.
5. Autonomy audit rebuilt from controller events/conversation metadata:
   autonomous first/follow-up, controller review suggestion + model-chosen
   call, controller explicit correction action, fixed program calls,
   duplicate/skipped requests and actual executions are separated; requests
   that cannot be reliably attributed are marked separately.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from scripts.eval200_14142_common import (  # noqa: E402
    DATASETS, EXPERIMENT_DIR, GROUPS, HIGH, bbox_iou, mask_data, now_iso,
    regions_iou,
)
from scripts import analyze_base200_14142_v1 as legacy  # noqa: E402
from utils.parser import Parser  # noqa: E402

EXP_GROUPS = list(GROUPS)
OVERALL_GROUPS = ["A_probe", "D_fixed_dual", "E_fixed_triple", "F_fast",
                  "G_auto_deep"]
LOCAL_DECISION_GROUPS = ["B_trufor", "D_fixed_dual", "E_fixed_triple",
                         "G_auto_deep"]
LOCAL_GROUPS_ALL = ["B_trufor", "C_pim", "D_fixed_dual", "E_fixed_triple",
                    "G_auto_deep"]
AGENT_GROUPS = ["D_fixed_dual", "E_fixed_triple", "F_fast", "G_auto_deep"]
GROUP_LABELS = {
    "A_probe": "A PROBE 单专家",
    "B_trufor": "B TruFor 单专家",
    "C_pim": "C PIM 单专家",
    "D_fixed_dual": "D 固定双专家深判",
    "E_fixed_triple": "E 固定三专家深判",
    "F_fast": "F 自主快判",
    "G_auto_deep": "G 自主深判",
}
OUTCOME_KEYS = ("correct", "error", "active_abstain", "protocol_failure",
                "runtime_failure")
OUTCOME_LABELS = {
    "correct": "正确",
    "error": "有效错误",
    "active_abstain": "模型主动弃权",
    "protocol_failure": "协议校验/无可解析失败",
    "runtime_failure": "运行失败",
}
LOCAL_BUCKETS = ("Tampered", "Not tampered", "Uncertain", "ProtocolFailure",
                 "RuntimeFailure", "N/A")


def _read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _read_jsonl(path: Path) -> list[dict]:
    out = []
    if Path(path).exists():
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    return out


def _f(x, d=4):
    if x is None:
        return "N/A"
    if isinstance(x, bool):
        return str(x)
    if isinstance(x, float):
        return f"{x:.{d}f}"
    return str(x)


def _frac(num, den, digits=3, with_rate=True):
    if den in (None, 0):
        return "N/A"
    if with_rate:
        return f"{num}/{den} ({num / den:.{digits}f})"
    return f"{num}/{den}"


def _stats(values):
    return legacy._stats(values)


def _prf_inputs(tp, fp, fn, tn):
    precision = tp / (tp + fp) if (tp + fp) else None
    recall = tp / (tp + fn) if (tp + fn) else None
    f1 = (2 * precision * recall / (precision + recall)
          if precision is not None and recall is not None
          and (precision + recall) > 0 else None)
    tpr = recall
    tnr = tn / (tn + fp) if (tn + fp) else None
    ba = ((tpr or 0.0) + (tnr or 0.0)) / 2 if (
        tpr is not None and tnr is not None) else None
    return {
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "precision": round(precision, 4) if precision is not None else None,
        "recall": round(recall, 4) if recall is not None else None,
        "f1": round(f1, 4) if f1 is not None else None,
        "balanced_accuracy": round(ba, 4) if ba is not None else None,
    }


# ---------------------------------------------------------------------------
# Corrected row construction
# ---------------------------------------------------------------------------

def protocol_failure_info(rec: dict) -> tuple[list[str], dict]:
    """Return (reasons, details) for invalid/no-parseable agent verdicts.

    Runtime failures are handled separately by the caller (missing record /
    failure file).  `no_parseable_conclusion` and `verdict_validation_failed`
    are protocol failures, never active abstentions and never correct.
    """
    reasons: list[str] = []
    details: dict = {}
    status = rec.get("verdict_status")
    vv = rec.get("verdict_validation")
    vv = vv if isinstance(vv, dict) else {}
    if status == "no_parseable_conclusion":
        reasons.append("no_parseable_conclusion")
        details["verdict_status"] = status
    failed_checks = []
    all_checks = []
    if (rec.get("verdict_validation_failed") is True
            or vv.get("status") == "failed"):
        reasons.append("verdict_validation_failed")
        for check in vv.get("checks") or []:
            if not isinstance(check, dict):
                continue
            entry = {
                "turn": check.get("turn"),
                "status": check.get("status"),
                "candidate_verdict": check.get("candidate_verdict"),
                "candidate_local": check.get("candidate_local"),
                "reason": check.get("reason"),
            }
            all_checks.append(entry)
            if check.get("status") == "failed":
                failed_checks.append(entry)
        details["verdict_validation"] = {
            "status": vv.get("status"),
            "failed_checks": failed_checks,
            "all_checks": all_checks,
            "original_verdict": vv.get("original_verdict"),
            "original_local": vv.get("original_local"),
            "final_verdict": vv.get("final_verdict"),
            "final_local": vv.get("final_local"),
        }
    verdict = rec.get("verdict")
    if verdict is not None and verdict not in ("Real", "Fake", "Uncertain") \
            and not reasons:
        reasons.append("invalid_overall_label")
    if verdict is None and not reasons:
        reasons.append("no_parseable_conclusion")
    return reasons, details


def _load_records_by_group(exp_dir: Path, through_batch: int) -> dict:
    out = {g: {} for g in EXP_GROUPS}
    for g in AGENT_GROUPS:
        for b in range(1, through_batch + 1):
            p = exp_dir / f"batch{b}" / g / "records.jsonl"
            recs = _read_jsonl(p)
            if not recs:
                jp = exp_dir / f"batch{b}" / g / "records.json"
                if jp.exists():
                    payload = _read_json(jp)
                    recs = payload if isinstance(payload, list) else []
            for rec in recs:
                if rec.get("sample_id"):
                    out[g][rec["sample_id"]] = rec
    return out


def _local_bucket(e: dict, group: str) -> str:
    if group == "F_fast" or group == "A_probe":
        return "N/A"
    if group == "C_pim":
        return "N/A"
    oc = e.get("local_outcome")
    if oc == "protocol_failure":
        return "ProtocolFailure"
    if oc == "runtime_failure":
        return "RuntimeFailure"
    if oc == "active_abstain":
        return "Uncertain"
    lp = e.get("local_pred")
    if lp == "Tampered":
        return "Tampered"
    if lp == "Not tampered":
        return "Not tampered"
    if oc == "N/A":
        return "N/A"
    return "N/A"


def build_corrected_rows(exp_dir: Path, samples: list[dict], through_batch: int,
                         trace_cache: dict):
    """Build v1 rows and then apply the corrected scoring audit offline."""
    rows, failures_map = legacy._build_rows(exp_dir, samples, through_batch,
                                            trace_cache)
    records = _load_records_by_group(exp_dir, through_batch)

    for row in rows:
        sid = row["sample_id"]
        truth = row["truth"]
        truth_local = row["truth_local"]

        # A PROBE deterministic image-level score>=0.5 decision.
        ea = row["groups"].get("A_probe") or {}
        if ea.get("available"):
            raw_v = ea.get("verdict")
            oc = ("correct" if raw_v == truth else
                  "error" if raw_v in ("Real", "Fake") else
                  "protocol_failure")
            ea.update({
                "raw_verdict": raw_v,
                "raw_local": None,
                "overall_outcome": oc,
                "overall_pred": raw_v if oc in ("correct", "error") else None,
                "overall_correct": oc == "correct",
                "overall_error": oc == "error",
                "overall_active_abstain": False,
                "overall_protocol_failure": oc == "protocol_failure",
                "overall_runtime_failure": False,
                "overall_failure_reason": None if oc != "protocol_failure"
                else "invalid_score",
                "abstain": False,
                "local_outcome": "N/A",
                "local_failure_reason": None,
            })
        else:
            ea.update({
                "raw_verdict": None, "raw_local": None,
                "overall_outcome": "runtime_failure",
                "overall_pred": None, "overall_correct": False,
                "overall_error": False, "overall_active_abstain": False,
                "overall_protocol_failure": False,
                "overall_runtime_failure": True,
                "overall_failure_reason": "missing_expert_record",
                "abstain": False,
                "local_outcome": "N/A",
                "local_failure_reason": None,
            })
        row["groups"]["A_probe"] = ea

        # B TruFor: image-level anomaly score>=0.5 decision (separate from map
        # localization in summary/localization).
        eb = row["groups"].get("B_trufor") or {}
        if eb.get("available"):
            lp = eb.get("local_pred")
            loc_ok = lp == truth_local
            eb.update({
                "raw_verdict": None, "raw_local": lp,
                "overall_outcome": "N/A",
                "local_outcome": "correct" if loc_ok else "error",
                "local_error": not loc_ok,
                "local_correct": loc_ok,
                "local_active_abstain": False,
                "local_protocol_failure": False,
                "local_runtime_failure": False,
                "local_failure_reason": None,
                "local_abstain": False,
                "decision_kind": "trufor_image_score_ge_0.5",
            })
        else:
            eb.update({
                "raw_verdict": None, "raw_local": None,
                "overall_outcome": "N/A",
                "local_outcome": "runtime_failure",
                "local_error": False, "local_correct": False,
                "local_active_abstain": False,
                "local_protocol_failure": False,
                "local_runtime_failure": True,
                "local_failure_reason": "missing_expert_record",
                "local_abstain": False,
                "decision_kind": "trufor_image_score_ge_0.5",
            })
        row["groups"]["B_trufor"] = eb

        # C PIM: no formal local tampering decision and no native image score.
        ec = row["groups"].get("C_pim") or {}
        if ec.get("available"):
            has_hi = bool(ec.get("map_has_high"))
            ec.update({
                "raw_verdict": None, "raw_local": None,
                "overall_outcome": "N/A",
                "local_outcome": "N/A",
                "local_error": False, "local_correct": False,
                "local_active_abstain": False,
                "local_protocol_failure": False,
                "local_runtime_failure": False,
                "local_failure_reason": None,
                "local_abstain": False,
                "local_applicable": False,
                "local_expert_covered": False,
                "high_response_exists": has_hi,
                "high_response_label": "存在高响应区域" if has_hi
                else "无高响应区域",
                "legacy_local_pred": ec.get("local_pred"),
                "local_pred": None,
                "local": None,
                "decision_kind": "pim_map_ge_0.5_high_response_NOT_verdict",
            })
        else:
            ec.update({
                "raw_verdict": None, "raw_local": None,
                "overall_outcome": "N/A",
                "local_outcome": "runtime_failure",
                "local_error": False, "local_correct": False,
                "local_active_abstain": False,
                "local_protocol_failure": False,
                "local_runtime_failure": True,
                "local_failure_reason": "missing_expert_record",
                "local_abstain": False,
                "local_applicable": False,
                "local_expert_covered": False,
                "high_response_exists": False,
                "high_response_label": "运行失败",
                "local_pred": None, "local": None,
                "decision_kind": "pim_map_ge_0.5_high_response_NOT_verdict",
            })
        row["groups"]["C_pim"] = ec

        # D/E/F/G Agent groups.
        for g in AGENT_GROUPS:
            e = row["groups"].get(g) or {}
            rec = records.get(g, {}).get(sid)
            if not e.get("available") or rec is None:
                e.update({
                    "available": False,
                    "raw_verdict": None, "raw_local": None,
                    "overall_outcome": "runtime_failure",
                    "overall_pred": None, "overall_correct": False,
                    "overall_error": False, "overall_active_abstain": False,
                    "overall_protocol_failure": False,
                    "overall_runtime_failure": True,
                    "overall_failure_reason": "missing_record_or_failure",
                    "abstain": False,
                    "local_outcome": "N/A" if g == "F_fast"
                    else "runtime_failure",
                    "local_pred": None, "local": None,
                    "local_correct": False, "local_error": False,
                    "local_abstain": False, "local_active_abstain": False,
                    "local_protocol_failure": False,
                    "local_runtime_failure": g != "F_fast",
                    "local_failure_reason": None if g == "F_fast"
                    else "missing_record_or_failure",
                    "valid_output": False,
                    "valid_suspicious_region_count": 0,
                    "both_correct": None,
                })
                row["groups"][g] = e
                continue
            raw_v = rec.get("verdict")
            raw_l = rec.get("local_manipulation")
            reasons, details = protocol_failure_info(rec)
            runtime_fail = bool(row.get("failures"))
            if runtime_fail and not reasons:
                overall_oc = "runtime_failure"
                reason = "runtime_failure"
            elif reasons:
                overall_oc = "protocol_failure"
                reason = "+".join(reasons)
            elif raw_v == "Uncertain":
                overall_oc = "active_abstain"
                reason = None
            elif raw_v == truth:
                overall_oc = "correct"
                reason = None
            elif raw_v in ("Real", "Fake"):
                overall_oc = "error"
                reason = None
            else:
                overall_oc = "protocol_failure"
                reason = "invalid_overall_label"
            e["raw_verdict"] = raw_v
            e["raw_local"] = raw_l
            e["overall_outcome"] = overall_oc
            e["overall_error"] = overall_oc == "error"
            e["overall_correct"] = overall_oc == "correct"
            e["overall_active_abstain"] = overall_oc == "active_abstain"
            e["overall_protocol_failure"] = overall_oc == "protocol_failure"
            e["overall_runtime_failure"] = overall_oc == "runtime_failure"
            e["abstain"] = overall_oc == "active_abstain"
            e["overall_failure_reason"] = reason
            e["protocol_failure_detail"] = details
            e["overall_pred"] = raw_v if overall_oc in (
                "correct", "error", "active_abstain") else None
            e["verdict"] = raw_v if overall_oc in (
                "correct", "error", "active_abstain") else None

            if g == "F_fast":
                e.update({
                    "local_outcome": "N/A",
                    "local_pred": None, "local": None,
                    "local_correct": False, "local_error": False,
                    "local_abstain": False, "local_active_abstain": False,
                    "local_protocol_failure": False,
                    "local_runtime_failure": False,
                    "local_failure_reason": None,
                    "local_applicable": False,
                    "local_expert_covered": False,
                    "valid_output": overall_oc not in (
                        "protocol_failure", "runtime_failure"),
                    "valid_suspicious_region_count": 0,
                    "both_correct": None,
                    "decision_kind": "fast_overall_only_verdict_report",
                })
            else:
                if overall_oc in ("protocol_failure", "runtime_failure"):
                    local_oc = overall_oc
                    local_reason = reason
                    local_pred = None
                else:
                    if raw_l == "Uncertain":
                        local_oc = "active_abstain"
                        local_reason = None
                        local_pred = "Uncertain"
                    elif raw_l in ("Tampered", "Not tampered"):
                        local_oc = ("correct" if raw_l == truth_local
                                    else "error")
                        local_reason = None
                        local_pred = raw_l
                    elif raw_l is None:
                        local_oc = "protocol_failure"
                        local_reason = "no_parseable_conclusion_local"
                        local_pred = None
                    else:
                        local_oc = "protocol_failure"
                        local_reason = "invalid_local_label"
                        local_pred = None
                e["local_outcome"] = local_oc
                e["local_error"] = local_oc == "error"
                e["local_correct"] = local_oc == "correct"
                e["local_active_abstain"] = local_oc == "active_abstain"
                e["local_abstain"] = local_oc == "active_abstain"
                e["local_protocol_failure"] = local_oc == "protocol_failure"
                e["local_runtime_failure"] = local_oc == "runtime_failure"
                e["local_failure_reason"] = local_reason
                e["local_pred"] = local_pred
                e["local"] = local_pred
                e["local_applicable"] = True
                valid_output = local_oc not in (
                    "protocol_failure", "runtime_failure")
                e["valid_output"] = valid_output
                e["valid_suspicious_region_count"] = (
                    len(rec.get("suspicious_regions") or [])
                    if valid_output else 0)
                e["raw_region_iou_bbox"] = e.get("region_iou_bbox")
                e["raw_region_iou_mask"] = e.get("region_iou_mask")
                e["raw_region_hit"] = e.get("region_hit")
                if not valid_output:
                    e["region_iou_bbox"] = None
                    e["region_iou_mask"] = None
                    e["region_hit"] = False
                    e["region_pred_bbox"] = None
                e["both_correct"] = bool(
                    e["overall_correct"] and e["local_correct"])
                e["decision_kind"] = "agent_final_local_manipulation"
            row["groups"][g] = e

    return rows, failures_map


# ---------------------------------------------------------------------------
# Outcome audit / metrics
# ---------------------------------------------------------------------------

def outcome_audit(rows: list[dict]) -> dict:
    overall = {}
    local = {}
    details = []
    for g in EXP_GROUPS:
        if g in OVERALL_GROUPS:
            c = Counter()
            for r in rows:
                e = r["groups"].get(g) or {}
                c[e.get("overall_outcome", "runtime_failure")] += 1
            overall[g] = {
                "applicable": True, "n": len(rows),
                "counts": {k: c.get(k, 0) for k in OUTCOME_KEYS},
                "reason_counts": {},
            }
            reasons = Counter()
            for r in rows:
                e = r["groups"].get(g) or {}
                if e.get("overall_outcome") == "protocol_failure":
                    reasons[str(e.get("overall_failure_reason"))] += 1
                    det = e.get("protocol_failure_detail") or {}
                    details.append({
                        "scope": "overall", "group": g,
                        "sample_id": r["sample_id"],
                        "dataset": r["dataset"],
                        "truth": r["truth"],
                        "truth_local": r["truth_local"],
                        "raw_verdict": e.get("raw_verdict"),
                        "raw_local": e.get("raw_local"),
                        "reason": e.get("overall_failure_reason"),
                        "detail": det,
                    })
                elif e.get("overall_outcome") == "runtime_failure":
                    reasons["runtime_failure"] += 1
            overall[g]["reason_counts"] = dict(reasons)
        else:
            overall[g] = {
                "applicable": False, "status": "N/A",
                "reason": "B/C 无总体真伪裁决（单专家局部/异常响应口径）",
            }
        if g in LOCAL_DECISION_GROUPS:
            c = Counter()
            for r in rows:
                e = r["groups"].get(g) or {}
                c[e.get("local_outcome", "runtime_failure")] += 1
            local[g] = {
                "applicable": True, "n": len(rows),
                "decision_kind": (
                    "trufor_image_score_ge_0.5" if g == "B_trufor"
                    else "agent_final_local_manipulation"),
                "counts": {k: c.get(k, 0) for k in OUTCOME_KEYS},
                "reason_counts": {},
            }
            reasons = Counter()
            for r in rows:
                e = r["groups"].get(g) or {}
                if e.get("local_outcome") == "protocol_failure":
                    reasons[str(e.get("local_failure_reason"))] += 1
                    det = e.get("protocol_failure_detail") or {}
                    # Avoid duplicate overall detail entries for the same record.
                    if not any(d["scope"] == "overall"
                               and d["group"] == g
                               and d["sample_id"] == r["sample_id"]
                               for d in details):
                        details.append({
                            "scope": "local", "group": g,
                            "sample_id": r["sample_id"],
                            "dataset": r["dataset"],
                            "truth": r["truth"],
                            "truth_local": r["truth_local"],
                            "raw_verdict": e.get("raw_verdict"),
                            "raw_local": e.get("raw_local"),
                            "reason": e.get("local_failure_reason"),
                            "detail": det,
                        })
                elif e.get("local_outcome") == "runtime_failure":
                    reasons["runtime_failure"] += 1
            local[g]["reason_counts"] = dict(reasons)
        else:
            reason = ("C PIM 无原生图级分数/无正式局部篡改裁决；map>=0.5 单列为存在高响应区域"
                      if g == "C_pim" else
                      "该组无局部裁决 schema（A/F）")
            local[g] = {"applicable": False, "status": "N/A",
                        "reason": reason}
    return {"overall": overall, "local": local,
            "protocol_failure_details": details,
            "runtime_failure_details": []}


def whole_image_source_metrics(rows: list[dict]) -> dict:
    """PROBE score>=0.5 evaluated against whole_image_generation truth."""
    pairs = []
    for r in rows:
        e = r["groups"].get("A_probe") or {}
        score = e.get("score")
        if isinstance(score, (int, float)):
            pairs.append((r, float(score)))
    if not pairs:
        return {"status": "not_run"}
    tp = fp = fn = tn = 0
    cats = {
        "pure_generated": [0, 0, 0],
        "generated_base_edited": [0, 0, 0],
        "real_base_edited": [0, 0, 0],
        "real_original": [0, 0, 0],
    }
    for r, score in pairs:
        truth_ai = r["truth_whole"] == "AI-generated"
        pred_ai = score >= HIGH
        if truth_ai and pred_ai:
            tp += 1
        elif not truth_ai and pred_ai:
            fp += 1
        elif truth_ai and not pred_ai:
            fn += 1
        else:
            tn += 1
        if r["truth_whole"] == "AI-generated" and r["truth_local"] != "Tampered":
            key = "pure_generated"
        elif r["truth_whole"] == "AI-generated":
            key = "generated_base_edited"
        elif r["truth_local"] == "Tampered":
            key = "real_base_edited"
        else:
            key = "real_original"
        cats[key][0] += 1
        cats[key][1] += int(pred_ai)
        cats[key][2] += int((truth_ai and pred_ai) or (not truth_ai and not pred_ai))
    prf = _prf_inputs(tp, fp, fn, tn)
    labels = [r["truth_whole"] == "AI-generated" for r, _ in pairs]
    scores = [s for _, s in pairs]
    return {
        "status": "ok",
        "definition": "真值为 whole_image_generation=AI-generated (80: 纯生成60+生成底图再编辑20) vs Real (120: 原真图80+真实底图编辑40)；PROBE raw score>=0.5 判 AI-generated",
        "threshold": HIGH,
        "n": len(pairs), "positive_n": tp + fn, "negative_n": tn + fp,
        "truth_ai_generated_n": sum(1 for r, _ in pairs
                                    if r["truth_whole"] == "AI-generated"),
        "truth_real_n": sum(1 for r, _ in pairs
                            if r["truth_whole"] != "AI-generated"),
        **prf,
        "balanced_accuracy": round(((tp / (tp + fn) if (tp + fn) else 0.0) + (tn / (tn + fp) if (tn + fp) else 0.0)) / 2, 4),
        "accuracy": round((tp + tn) / len(pairs), 4),
        "auroc_ai_generated": legacy._auroc(labels, scores),
        "ap_ai_generated": legacy._average_precision(labels, scores),
        "category_breakdown": {
            k: {"n": v[0], "predicted_ai_generated": v[1],
                "correct": v[2],
                "accuracy": round(v[2] / v[0], 4) if v[0] else None}
            for k, v in cats.items()},
        "score_distribution_ai_generated": legacy._score_distribution(
            [s for (r, s) in pairs
             if r["truth_whole"] == "AI-generated"]),
        "score_distribution_real": legacy._score_distribution(
            [s for (r, s) in pairs if r["truth_whole"] != "AI-generated"]),
    }


def overall_metrics(rows: list[dict], group: str) -> dict:
    base = {"applicable": group in OVERALL_GROUPS,
            "n_scope": len(rows), "n": len(rows)}
    if group not in OVERALL_GROUPS:
        base.update({"status": "N/A", "applicable": False,
                     "reason": "B/C 无总体真伪裁决（单专家局部/异常响应口径）"})
        return base
    counts = Counter()
    real_n = fake_n = 0
    real_correct = real_fp = fake_detected = 0
    cats = {"pure_generated": [0, 0], "real_base_edited": [0, 0],
            "generated_base_edited": [0, 0]}
    for r in rows:
        e = r["groups"].get(group) or {}
        oc = e.get("overall_outcome", "runtime_failure")
        counts[oc] += 1
        truth = r["truth"]
        if truth == "Real":
            real_n += 1
            if oc == "correct":
                real_correct += 1
            elif oc == "error" and e.get("overall_pred") == "Fake":
                real_fp += 1
        else:
            fake_n += 1
            if oc == "correct":
                fake_detected += 1
        if r["truth_whole"] == "AI-generated" and r["truth_local"] != "Tampered":
            cat = "pure_generated"
        elif r["truth_whole"] == "Real" and r["truth_local"] == "Tampered":
            cat = "real_base_edited"
        elif r["truth_whole"] == "AI-generated" and r["truth_local"] == "Tampered":
            cat = "generated_base_edited"
        else:
            cat = None
        if cat:
            cats[cat][1] += 1
            if oc == "correct":
                cats[cat][0] += 1
    n = len(rows)
    correct = counts["correct"]
    error = counts["error"]
    active = counts["active_abstain"]
    proto = counts["protocol_failure"]
    runtime = counts["runtime_failure"]
    determined = correct + error
    prf = _prf_inputs(fake_detected, real_fp,
                      fake_n - fake_detected, real_correct)
    tpr_all = fake_detected / fake_n if fake_n else None
    tnr_all = real_correct / real_n if real_n else None
    ba_all = (round((tpr_all + tnr_all) / 2, 4)
              if tpr_all is not None and tnr_all is not None else None)
    out = {
        "status": "ok",
        "outcome_counts": {k: counts.get(k, 0) for k in OUTCOME_KEYS},
        "correct": correct, "error": error,
        "active_abstain": active, "abstain": active,
        "protocol_failure": proto, "runtime_failure": runtime,
        "accuracy_with_abstain_denominator": round(correct / n, 4)
        if n else None,
        "error_rate": round(error / n, 4) if n else None,
        "active_abstain_rate": round(active / n, 4) if n else None,
        "protocol_failure_rate": round(proto / n, 4) if n else None,
        "runtime_failure_rate": round(runtime / n, 4) if n else None,
        "determined_n": determined,
        "determined_accuracy": round(correct / determined, 4)
        if determined else None,
        "coverage": round(determined / n, 4) if n else None,
        "real_n": real_n, "real_correct": real_correct,
        "real_false_positive": real_fp,
        "fake_n": fake_n, "fake_detected": fake_detected,
        **prf,
        "balanced_accuracy": ba_all,
        "balanced_accuracy_tpr": round(tpr_all, 4) if tpr_all is not None else None,
        "balanced_accuracy_tnr": round(tnr_all, 4) if tnr_all is not None else None,
        "prf_inputs": {
            "TP": fake_detected, "FP": real_fp,
            "FN": fake_n - fake_detected, "TN": real_correct,
            "recall_denominator": fake_n,
            "tnr_denominator": real_n,
            "tpr_denominator": fake_n,
            "tnr_definition": "负类召回率TNR=real_correct/全部真图真值(real_n=80)，主动弃权/协议失败/运行失败留在分母",
            "tpr_definition": "正类召回率TPR=fake_detected/全部Fake真值(fake_n=120)，主动弃权/协议失败/运行失败留在分母",
        },
        "pure_generated_n": cats["pure_generated"][1],
        "pure_generated_fake": cats["pure_generated"][0],
        "real_base_edited_n": cats["real_base_edited"][1],
        "real_base_edited_fake": cats["real_base_edited"][0],
        "generated_base_edited_n": cats["generated_base_edited"][1],
        "generated_base_edited_fake": cats["generated_base_edited"][0],
    }
    if group == "A_probe":
        labels = [r["truth"] == "Fake" for r in rows]
        scores = [(r["groups"].get("A_probe") or {}).get("score")
                  for r in rows]
        out["score_distribution"] = legacy._score_distribution(scores)
        out["auroc_fake"] = legacy._auroc(labels, scores)
        out["ap_fake"] = legacy._average_precision(labels, scores)
        out["score_distribution_real"] = legacy._score_distribution(
            [s for r, s in zip(rows, scores) if r["truth"] == "Real"])
        out["score_distribution_fake"] = legacy._score_distribution(
            [s for r, s in zip(rows, scores) if r["truth"] == "Fake"])
        out["whole_image_source"] = whole_image_source_metrics(rows)
    base.update(out)
    return base


def local_metrics(rows: list[dict], group: str) -> dict:
    base = {"applicable": group in LOCAL_DECISION_GROUPS,
            "n_scope": len(rows), "n": len(rows)}
    if group not in LOCAL_DECISION_GROUPS:
        reason = ("PIM 无原生图级分数/无正式局部篡改裁决；map>=0.5 见 pim_high_response"
                  if group == "C_pim" else
                  "该组无局部裁决输出（A PROBE 仅整图分数；F 快判 schema 无局部分项）")
        base.update({"status": "N/A", "applicable": False, "reason": reason})
        return base
    counts = Counter()
    edited_n = unedited_n = 0
    tp = fp = tn = 0
    real_base_n = gen_base_n = 0
    real_base_t = gen_base_t = 0
    abstain_edited = 0
    proto_edited = 0
    runtime_edited = 0
    error_edited = 0
    coverage_n = 0
    uncertain_retained = 0
    for r in rows:
        e = r["groups"].get(group) or {}
        oc = e.get("local_outcome", "runtime_failure")
        counts[oc] += 1
        bucket = _local_bucket(e, group)
        if r["truth_local"] == "Tampered":
            edited_n += 1
            if bucket == "Tampered" and oc == "correct":
                tp += 1
            elif oc == "active_abstain":
                abstain_edited += 1
            elif oc == "protocol_failure":
                proto_edited += 1
            elif oc == "runtime_failure":
                runtime_edited += 1
            elif oc == "error":
                error_edited += 1
            if r["truth_whole"] == "Real":
                real_base_n += 1
                if oc == "correct":
                    real_base_t += 1
            else:
                gen_base_n += 1
                if oc == "correct":
                    gen_base_t += 1
            if oc == "active_abstain" and e.get("suspicious_region_count", 0) > 0:
                uncertain_retained += 1
        else:
            unedited_n += 1
            if bucket == "Tampered" and oc == "error":
                fp += 1
            elif bucket == "Not tampered" and oc == "correct":
                tn += 1
        if e.get("local_expert_covered"):
            coverage_n += 1
    n = len(rows)
    correct = counts["correct"]
    error = counts["error"]
    active = counts["active_abstain"]
    proto = counts["protocol_failure"]
    runtime = counts["runtime_failure"]
    fn = edited_n - tp
    # TN for the standard confusion table = valid Not-tampered unedited.
    # For balanced-accuracy TNR we preserve the v1 definition (valid unedited
    # non-FP decisions: Not tampered + active Uncertain; protocol/runtime
    # failures excluded rather than counted as negative).
    tn_valid_not_tampered = tn
    prf = _prf_inputs(tp, fp, fn, tn_valid_not_tampered)
    tpr = tp / edited_n if edited_n else None
    tnr = tn_valid_not_tampered / unedited_n if unedited_n else None
    ba = (round(((tpr or 0.0) + tnr) / 2, 4)
          if tpr is not None and tnr is not None else None)
    base.update({
        "status": "ok",
        "decision_kind": ("trufor_image_score_ge_0.5"
                          if group == "B_trufor"
                          else "agent_final_local_manipulation"),
        "decision_kind_label": (
            "TruFor 图级异常分数>=0.5 判定" if group == "B_trufor"
            else "Agent 最终 local_manipulation"),
        "outcome_counts": {k: counts.get(k, 0) for k in OUTCOME_KEYS},
        "correct": correct, "error": error,
        "active_abstain": active, "protocol_failure": proto,
        "runtime_failure": runtime,
        "edited_n": edited_n, "unedited_n": unedited_n,
        "edited_detected": tp, "local_false_positive": fp,
        "unedited_local_correct": tn,
        "local_abstain_edited": abstain_edited,
        "local_abstain_all": active,
        "local_abstain_rate_edited": round(abstain_edited / edited_n, 4)
        if edited_n else None,
        "local_abstain_rate_all": round(active / n, 4) if n else None,
        "local_protocol_failure_edited": proto_edited,
        "local_protocol_failure_all": proto,
        "local_runtime_failure_edited": runtime_edited,
        "local_runtime_failure_all": runtime,
        "local_error_edited": error_edited,
        **prf,
        "balanced_accuracy": ba,
        "balanced_accuracy_tpr": round(tpr, 4) if tpr is not None else None,
        "balanced_accuracy_tnr": round(tnr, 4) if tnr is not None else None,
        "prf_inputs": {
            "TP": tp, "FP": fp, "FN": fn, "TN": tn_valid_not_tampered,
            "recall_denominator": edited_n,
            "tnr_denominator": unedited_n,
            "tpr_denominator": edited_n,
            "fn_definition": "edited_n - TP (主动弃权/协议失败/运行失败/有效Not tampered均未检出)",
            "tn_definition": "TN=有效Not tampered；负类召回率TNR=TN/全部未编辑真值(unedited_n=140)，局部主动弃权/协议失败/运行失败留在分母；精度/召回/F1不受TN影响",
            "tpr_definition": "正类召回率TPR=TP/全部编辑真值(edited_n=60)，局部主动弃权/协议失败/运行失败留在分母",
        },
        "local_expert_coverage_n": coverage_n,
        "local_expert_coverage": round(coverage_n / n, 4) if n else None,
        "local_expert_coverage_edited_n": sum(
            1 for r in rows if r["truth_local"] == "Tampered"
            and (r["groups"].get(group) or {}).get("local_expert_covered")),
        "local_expert_coverage_edited": round(
            sum(1 for r in rows if r["truth_local"] == "Tampered"
                and (r["groups"].get(group) or {}).get("local_expert_covered"))
            / edited_n, 4) if edited_n else None,
        "real_base_edited_n": real_base_n,
        "real_base_edited_detected": real_base_t,
        "generated_base_edited_n": gen_base_n,
        "generated_base_edited_detected": gen_base_t,
        "uncertain_with_retained_regions": uncertain_retained,
    })
    return base


def pim_high_response_metrics(rows: list[dict]) -> dict:
    entries = [(r, r["groups"].get("C_pim") or {}) for r in rows]
    if not entries:
        return {"status": "not_run"}
    edited = [(r, e) for r, e in entries
              if r["truth_local"] == "Tampered"]
    unedited = [(r, e) for r, e in entries
                if r["truth_local"] != "Tampered"]
    ed_n, un_n = len(edited), len(unedited)
    ed_hi = sum(1 for _, e in edited if e.get("map_has_high"))
    un_hi = sum(1 for _, e in unedited if e.get("map_has_high"))

    def vals(items, key):
        out = []
        for _, e in items:
            v = e.get(key)
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                out.append(float(v))
        return out

    def zero_imputed_iou(items, key):
        out = []
        for _, e in items:
            v = e.get(key)
            if e.get("map_has_high") and isinstance(v, (int, float)):
                out.append(float(v))
            else:
                out.append(0.0)
        return out

    nonempty = [(r, e) for r, e in edited if e.get("map_has_high")]
    loc_hits = sum(1 for _, e in edited if e.get("map_hit"))
    return {
        "status": "ok",
        "metric_name": "存在高响应区域（PIM map>=0.5）",
        "not_a_tampered_verdict": True,
        "note": "PIM 无原生图级分数、无正式局部篡改裁决；以下仅为异常图 map>=0.5 高响应统计与定位，不与 MLLM 最终裁决或总体真伪混同",
        "n": len(entries),
        "edited_n": ed_n, "unedited_n": un_n,
        "high_response_edited_n": ed_hi,
        "high_response_edited_coverage": round(ed_hi / ed_n, 4)
        if ed_n else None,
        "high_response_unedited_n": un_hi,
        "high_response_unedited_proportion": round(un_hi / un_n, 4)
        if un_n else None,
        "high_response_area_fraction_edited": _stats(vals(edited, "high_fraction")),
        "high_response_area_fraction_unedited": _stats(vals(unedited, "high_fraction")),
        "peak_edited": _stats(vals(edited, "peak")),
        "peak_unedited": _stats(vals(unedited, "peak")),
        "high_fraction_in_mask_edited": _stats(
            vals(edited, "high_fraction_in_mask")),
        "localization_hit_edited": loc_hits,
        "localization_hit_rate_edited": round(loc_hits / ed_n, 4)
        if ed_n else None,
        "localization_hit": {
            "numerator": loc_hits, "denominator": ed_n,
            "rate": round(loc_hits / ed_n, 4) if ed_n else None},
        "all_edited_iou_bbox_zero_imputed": _stats(
            zero_imputed_iou(edited, "region_iou_bbox")),
        "all_edited_iou_mask_zero_imputed": _stats(
            zero_imputed_iou(edited, "region_iou_mask")),
        "nonempty_region_iou_bbox": _stats(
            [float(e.get("region_iou_bbox")) for _, e in nonempty
             if isinstance(e.get("region_iou_bbox"), (int, float))]),
        "nonempty_region_iou_mask": _stats(
            [float(e.get("region_iou_mask")) for _, e in nonempty
             if isinstance(e.get("region_iou_mask"), (int, float))]),
        "nonempty_region_n": len(nonempty),
    }


def trufor_map_stats(rows: list[dict]) -> dict:
    entries = [(r, r["groups"].get("B_trufor") or {}) for r in rows]
    if not entries:
        return {"status": "not_run"}
    edited = [(r, e) for r, e in entries
              if r["truth_local"] == "Tampered"]
    unedited = [(r, e) for r, e in entries
                if r["truth_local"] != "Tampered"]

    def vals(items, key):
        out = []
        for _, e in items:
            v = e.get(key)
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                out.append(float(v))
        return out

    def rel(items):
        out = []
        for _, e in items:
            v = (e.get("region_summary") or {}).get(
                "high_response_confidence_mean")
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                out.append(float(v))
        return out

    return {
        "status": "ok",
        "metric_name": "TruFor 异常图 map>=0.5 定位/响应（与图级分数判定分开）",
        "edited_n": len(edited), "unedited_n": len(unedited),
        "map_has_high_edited": sum(1 for _, e in edited
                                   if e.get("map_high_metrics", {}).get("has_high")
                                   or e.get("map_has_high")),
        "map_has_high_unedited": sum(1 for _, e in unedited
                                     if e.get("map_has_high")),
        "significant_high_response_edited_n": sum(
            1 for _, e in edited
            if (e.get("region_summary") or {}).get(
                "has_significant_high_response")),
        "significant_high_response_unedited_n": sum(
            1 for _, e in unedited
            if (e.get("region_summary") or {}).get(
                "has_significant_high_response")),
        "high_fraction_edited": _stats(vals(edited, "high_fraction")),
        "high_fraction_unedited": _stats(vals(unedited, "high_fraction")),
        "peak_edited": _stats(vals(edited, "peak")),
        "peak_unedited": _stats(vals(unedited, "peak")),
        "high_response_reliability_edited": _stats(rel(edited)),
        "high_response_reliability_unedited": _stats(rel(unedited)),
        "localization_hit_edited": sum(1 for _, e in edited
                                       if e.get("map_hit")),
        "all_edited_iou_bbox_zero_imputed": _stats([
            float(e.get("region_iou_bbox"))
            if e.get("map_has_high") and isinstance(e.get("region_iou_bbox"), (int, float))
            else 0.0 for _, e in edited]),
        "all_edited_iou_mask_zero_imputed": _stats([
            float(e.get("region_iou_mask"))
            if e.get("map_has_high") and isinstance(e.get("region_iou_mask"), (int, float))
            else 0.0 for _, e in edited]),
        "nonempty_region_n": sum(1 for _, e in edited if e.get("map_has_high")),
        "nonempty_region_iou_bbox": _stats([
            float(e.get("region_iou_bbox")) for _, e in edited
            if e.get("map_has_high")
            and isinstance(e.get("region_iou_bbox"), (int, float))]),
        "nonempty_region_iou_mask": _stats([
            float(e.get("region_iou_mask")) for _, e in edited
            if e.get("map_has_high")
            and isinstance(e.get("region_iou_mask"), (int, float))]),
    }


def localization_metrics(rows: list[dict]) -> dict:
    edited = [r for r in rows if r["truth_local"] == "Tampered"]
    ed_n = len(edited)
    out = {"edited_n": ed_n, "denominator_note": "全部编辑图分母；无有效预测区域IoU计0；命中阈值bbox IoU>=0.1"}
    if ed_n == 0:
        out.update({"status": "N/A", "reason": "该子集无编辑图"})
        return out
    trufor_hits = sum(1 for r in edited
                      if r["expert"].get("trufor_map_hit"))
    pim_hits = sum(1 for r in edited
                   if r["expert"].get("pim_map_hit"))
    union_hits = sum(1 for r in edited
                     if r["expert"].get("expert_any_map_hit"))
    out["expert_raw_heatmap"] = {
        "trufor_hits": trufor_hits,
        "pim_hits": pim_hits,
        "union_hits": union_hits,
        "denominator": ed_n,
        "trufor_rate": round(trufor_hits / ed_n, 4) if ed_n else None,
        "pim_rate": round(pim_hits / ed_n, 4) if ed_n else None,
        "union_rate": round(union_hits / ed_n, 4) if ed_n else None,
    }
    groups_out = {}
    for g in ("B_trufor", "C_pim", "D_fixed_dual", "E_fixed_triple",
              "G_auto_deep"):
        info = {
            "edited_n": ed_n,
            "expert_raw_heatmap": out["expert_raw_heatmap"],
        }
        if g == "B_trufor":
            called = [r for r in edited
                      if (r["groups"].get(g) or {}).get("map_hit")]
            info["called_expert_heatmap"] = {
                "status": "N/A",
                "reason": "单专家基线无Agent实际调用专家；其自身热图命中见expert_raw_heatmap(trufor_hits)",
                "single_expert_hits": len(called),
                "denominator": ed_n,
            }
            info["agent_final_output_region_hit"] = "N/A"
            info["final_tampered_and_localization_correct"] = "N/A"
            bvals_bbox, bvals_mask = [], []
            nonempty_bbox, nonempty_mask = [], []
            for r in edited:
                e = r["groups"].get(g) or {}
                has_region = bool(e.get("map_has_high"))
                bb = e.get("region_iou_bbox")
                mm = e.get("region_iou_mask")
                bvals_bbox.append(float(bb) if has_region and isinstance(bb, (int, float)) else 0.0)
                bvals_mask.append(float(mm) if has_region and isinstance(mm, (int, float)) else 0.0)
                if has_region and isinstance(bb, (int, float)):
                    nonempty_bbox.append(float(bb))
                if has_region and isinstance(mm, (int, float)):
                    nonempty_mask.append(float(mm))
            info["all_edited_iou_bbox"] = _stats(bvals_bbox)
            info["all_edited_iou_mask"] = _stats(bvals_mask)
            info["nonempty_region_n"] = len(nonempty_bbox)
            info["nonempty_region_iou_bbox"] = _stats(nonempty_bbox)
            info["nonempty_region_iou_mask"] = _stats(nonempty_mask)
            # B separate image-score-positive subset; not labeled final Tampered.
            score_pos = [(r, r["groups"].get(g) or {}) for r in edited
                         if (r["groups"].get(g) or {}).get("local_pred") == "Tampered"]
            info["image_score_positive_subset_n"] = len(score_pos)
            info["image_score_positive_subset_iou_bbox"] = _stats(
                [float(e.get("region_iou_bbox")) if isinstance(e.get("region_iou_bbox"), (int, float)) else 0.0
                 for _, e in score_pos])
            info["image_score_positive_subset_iou_mask"] = _stats(
                [float(e.get("region_iou_mask")) if isinstance(e.get("region_iou_mask"), (int, float)) else 0.0
                 for _, e in score_pos])
            info["final_tampered_subset"] = "N/A (B无正式局部Tampered裁决; see image_score_positive_subset)"
            info["uncertain_with_retained_regions"] = 0
        elif g == "C_pim":
            called = [r for r in edited
                      if (r["groups"].get(g) or {}).get("map_hit")]
            info["called_expert_heatmap"] = {
                "status": "N/A",
                "reason": "单专家基线无Agent实际调用专家；其自身热图命中见expert_raw_heatmap(pim_hits)",
                "single_expert_hits": len(called),
                "denominator": ed_n,
            }
            info["agent_final_output_region_hit"] = "N/A"
            info["final_tampered_and_localization_correct"] = "N/A"
            bvals_bbox, bvals_mask = [], []
            nonempty_bbox, nonempty_mask = [], []
            for r in edited:
                e = r["groups"].get(g) or {}
                has_region = bool(e.get("map_has_high"))
                bb = e.get("region_iou_bbox")
                mm = e.get("region_iou_mask")
                bvals_bbox.append(float(bb) if has_region and isinstance(bb, (int, float)) else 0.0)
                bvals_mask.append(float(mm) if has_region and isinstance(mm, (int, float)) else 0.0)
                if has_region and isinstance(bb, (int, float)):
                    nonempty_bbox.append(float(bb))
                if has_region and isinstance(mm, (int, float)):
                    nonempty_mask.append(float(mm))
            info["all_edited_iou_bbox"] = _stats(bvals_bbox)
            info["all_edited_iou_mask"] = _stats(bvals_mask)
            info["nonempty_region_n"] = len(nonempty_bbox)
            info["nonempty_region_iou_bbox"] = _stats(nonempty_bbox)
            info["nonempty_region_iou_mask"] = _stats(nonempty_mask)
            info["final_tampered_subset"] = "N/A (PIM 无正式局部Tampered裁决)"
            info["uncertain_with_retained_regions"] = 0
        else:
            # Agent groups D/E/G.
            called_hits = 0
            called_tool_hits = Counter()
            all_bbox, all_mask = [], []
            nonempty_bbox, nonempty_mask = [], []
            agent_region_hits = 0
            final_tampered_hit = 0
            final_subset_bbox, final_subset_mask = [], []
            uncertain_retained = 0
            uncertain_hit = 0
            for r in edited:
                e = r["groups"].get(g) or {}
                order = e.get("executed_order") or []
                t_hit = bool(r["expert"].get("trufor_map_hit"))
                p_hit = bool(r["expert"].get("pim_map_hit"))
                if "trufor" in order and t_hit:
                    called_tool_hits["trufor"] += 1
                if "pim" in order and p_hit:
                    called_tool_hits["pim"] += 1
                if (("trufor" in order and t_hit)
                        or ("pim" in order and p_hit)):
                    called_hits += 1
                valid = bool(e.get("valid_output"))
                bb = e.get("region_iou_bbox")
                mm = e.get("region_iou_mask")
                has_region = valid and e.get("suspicious_region_count", 0) > 0
                all_bbox.append(float(bb) if valid and isinstance(bb, (int, float)) else 0.0)
                all_mask.append(float(mm) if valid and isinstance(mm, (int, float)) else 0.0)
                if has_region:
                    if isinstance(bb, (int, float)):
                        nonempty_bbox.append(float(bb))
                    if isinstance(mm, (int, float)):
                        nonempty_mask.append(float(mm))
                if valid and e.get("region_hit"):
                    agent_region_hits += 1
                bucket = _local_bucket(e, g)
                is_final_tampered = (bucket == "Tampered")
                if is_final_tampered:
                    if e.get("region_hit"):
                        final_tampered_hit += 1
                    final_subset_bbox.append(
                        float(bb) if isinstance(bb, (int, float)) else 0.0)
                    final_subset_mask.append(
                        float(mm) if isinstance(mm, (int, float)) else 0.0)
                if (valid and bucket == "Uncertain"
                        and e.get("suspicious_region_count", 0) > 0):
                    uncertain_retained += 1
                    if e.get("region_hit"):
                        uncertain_hit += 1
            info["called_expert_heatmap"] = {
                "hits": called_hits, "denominator": ed_n,
                "rate": round(called_hits / ed_n, 4),
                "by_tool": {k: v for k, v in called_tool_hits.items()},
            }
            info["agent_final_output_region_hit"] = {
                "hits": agent_region_hits, "denominator": ed_n,
                "rate": round(agent_region_hits / ed_n, 4),
                "includes_uncertain_retained_regions": True,
            }
            info["final_tampered_and_localization_correct"] = {
                "hits": final_tampered_hit, "denominator": ed_n,
                "rate": round(final_tampered_hit / ed_n, 4),
            }
            info["all_edited_iou_bbox"] = _stats(all_bbox)
            info["all_edited_iou_mask"] = _stats(all_mask)
            info["nonempty_region_n"] = len(nonempty_bbox)
            info["nonempty_region_iou_bbox"] = _stats(nonempty_bbox)
            info["nonempty_region_iou_mask"] = _stats(nonempty_mask)
            info["final_tampered_subset_n"] = len(final_subset_bbox)
            info["final_tampered_subset_iou_bbox"] = _stats(final_subset_bbox)
            info["final_tampered_subset_iou_mask"] = _stats(final_subset_mask)
            info["uncertain_with_retained_regions"] = uncertain_retained
            info["uncertain_retained_region_hits"] = uncertain_hit
            info["uncertain_scoring_note"] = (
                "Uncertain 保留的可疑候选框计入 Agent最终输出区域定位命中/全部编辑IoU/非空IoU，"
                "但不计入最终Tampered子集、最终Tampered+定位正确、以及最终Tampered决策")
        info["iou_pixel_definition"] = (
            "pixel IoU = mask IoU: pred bbox rasterized pixel mask vs truth mask; "
            "全部编辑图zero-imputed分母60；非空/最终Tampered子集按其子集n")
        if isinstance(info.get("all_edited_iou_mask"), dict):
            info["all_edited_pixel_iou"] = info["all_edited_iou_mask"]
        if isinstance(info.get("nonempty_region_iou_mask"), dict):
            info["nonempty_region_pixel_iou"] = info["nonempty_region_iou_mask"]
        if isinstance(info.get("final_tampered_subset_iou_mask"), dict):
            info["final_tampered_subset_pixel_iou"] = info["final_tampered_subset_iou_mask"]
        if isinstance(info.get("image_score_positive_subset_iou_mask"), dict):
            info["image_score_positive_subset_pixel_iou"] = info["image_score_positive_subset_iou_mask"]
        groups_out[g] = info
    out["groups"] = groups_out
    out["pixel_iou_definition"] = "pixel IoU 即 mask IoU（pred bbox像素掩码 vs truth mask），与bbox IoU并列报告"
    return out


# ---------------------------------------------------------------------------
# Autonomy event audit
# ---------------------------------------------------------------------------

def _msg_kind(v: str) -> str:
    v = str(v or "")
    if v.startswith("{"):
        return "evidence_json"
    if v.startswith("<image>"):
        return "initial_prompt"
    if v.startswith("[System: 本会话状态"):
        return "session_state"
    if v.startswith("[System: 局部证据复核提示"):
        return "local_review_hint"
    if v.startswith("[System: 快判 Real 复核"):
        return "fast_real_review"
    if v.startswith("[System: 快判局部证据提示"):
        return "fast_local_note"
    if v.startswith("[System: 深判局部证据提示"):
        return "deep_local_note"
    if v.startswith("[System: LAST CHECK") or v.startswith("[System: 结案前检查"):
        return "last_check"
    if v.startswith("[System: 输出格式错误") or v.startswith("[System: 协议要求每轮只有一个动作"):
        return "format_protocol"
    if v.startswith("[System: 工具") and "跳过执行" in v:
        return "duplicate_notice"
    if v.startswith("[System: 本次会话不提供"):
        return "unavailable_notice"
    if v.startswith("[System: 工具 `") and "执行失败" in v:
        return "failed_notice"
    if (v.startswith("[System: 本轮复核只允许重写")
            or v.startswith("[System: 最终裁决一致性校验轮只接受")):
        return "rewrite_only_refusal_notice"
    if (v.startswith("[System: 你的结论引用")
            or v.startswith("[System: 同区证据")
            or v.startswith("[System: 结构化候选")
            or v.startswith("[System: 结论字段")
            or v.startswith("[System: 最终裁决")):
        return "verdict_rewrite_feedback"
    if v.startswith("[System: 取证预算已耗尽"):
        return "budget_notice"
    if v.startswith("[System: 结案输出格式"):
        return "close_format_instruction"
    return "other_system"


def _last_check_subtypes(msgs: list[str]) -> list[str]:
    out = []
    for v in msgs:
        s = str(v or "")
        if s.startswith("[System: 结案前检查"):
            out.append("preclose_closing_gap")
        if "LAST CHECK（深判结案一致性复核）" in s:
            out.append("closing_consistency")
        if "LAST CHECK（深判局部结案复核）" in s:
            out.append("local_closing")
        if "LAST CHECK（深判证据覆盖复核）" in s:
            out.append("coverage_review")
        if "LAST CHECK（深判 Not tampered 候选复核）" in s:
            out.append("candidate_exclusion")
        if "LAST CHECK（深判结案补测复核）" in s:
            out.append("closing_gap")
    return sorted(set(out))


def _trace_call_events(entry: dict) -> tuple[list[dict], list[dict], dict]:
    """Return (events, malformed_turns, diagnostics) for one sample."""
    p = entry.get("trace_path")
    if not p:
        return [], [], {"error": "no_trace_path"}
    pp = Path(p)
    if not pp.is_absolute():
        pp = ROOT / pp
    if not pp.exists():
        return [], [], {"error": "trace_missing"}
    tr = _read_json(pp)
    conv = tr.get("conversations") or []
    meta = tr.get("metadata") or {}
    tools = tuple(meta.get("available_tools") or
                  (entry.get("group_config") or {}).get("tools") or [])
    forced = list(entry.get("forced_calls") or [])
    forced_idx = 0
    events: list[dict] = []
    malformed: list[dict] = []
    gpt_indices = [i for i, c in enumerate(conv) if c.get("from") == "gpt"]
    first_model_call_seen = False
    prev_gpt = -1
    for idx in gpt_indices:
        raw = str(conv[idx].get("value") or "")
        pre_msgs = []
        j = idx - 1
        while j > prev_gpt:
            if conv[j].get("from") == "user":
                pre_msgs.append(str(conv[j].get("value") or ""))
            j -= 1
        pre_msgs.reverse()
        pre_kinds = [_msg_kind(v) for v in pre_msgs]
        post_msgs = []
        j = idx + 1
        while j < len(conv) and conv[j].get("from") != "gpt":
            if conv[j].get("from") == "user":
                post_msgs.append(str(conv[j].get("value") or ""))
            j += 1
        post_kinds = [_msg_kind(v) for v in post_msgs]
        action = Parser.protocol_action(raw, known_tools=tools)
        calls = action.get("calls") or []
        violation = action.get("violation")
        is_forced = False
        forced_call_name = None
        if (forced_idx < len(forced)
                and raw == forced[forced_idx].get("raw_output")):
            is_forced = True
            forced_call_name = forced[forced_idx].get("call")
            forced_idx += 1
        if violation and not calls:
            malformed.append({
                "turn": idx, "violation": violation,
                "pre_kinds": pre_kinds,
                "raw_excerpt": raw[:160].replace("\n", " "),
            })
            prev_gpt = idx
            continue
        if not calls:
            prev_gpt = idx
            continue
        # Determine outcome.
        if is_forced:
            outcome = "executed"
        elif violation:
            outcome = "protocol_rejected"
        elif any(k == "evidence_json" for k in post_kinds):
            outcome = "executed"
        elif "duplicate_notice" in post_kinds:
            outcome = "duplicate_skipped"
        elif "unavailable_notice" in post_kinds:
            outcome = "unavailable"
        elif "failed_notice" in post_kinds:
            outcome = "failed"
        elif "rewrite_only_refusal_notice" in post_kinds:
            outcome = "refused_rewrite_only"
        else:
            outcome = "indeterminate"
        # Determine origin and detail.
        detail = ""
        if is_forced:
            origin = "fixed_program_arranged"
            detail = "fixed_force_" + str(forced_call_name or calls[0][0])
        elif outcome == "protocol_rejected":
            origin = "indeterminate"
            detail = "protocol_rejected_" + str(violation)
        else:
            has_explicit = "format_protocol" in pre_kinds
            has_review = any(k in ("last_check", "local_review_hint",
                                   "fast_real_review") for k in pre_kinds)
            if has_explicit and has_review:
                origin = "indeterminate"
                detail = "mixed_explicit_and_review_feedback"
            elif has_explicit:
                origin = "controller_explicit_correction_action"
                detail = "protocol_or_format_recovery"
            elif has_review:
                origin = "controller_review_suggestion_model_chosen"
                if "fast_real_review" in pre_kinds:
                    detail = "fast_real_review"
                elif "local_review_hint" in pre_kinds:
                    subs = set()
                    if "last_check" in pre_kinds:
                        subs.update(_last_check_subtypes(pre_msgs))
                    detail = ("local_review_hint"
                              + ("+" + "+".join(sorted(subs)) if subs else ""))
                elif "last_check" in pre_kinds:
                    subs = _last_check_subtypes(pre_msgs)
                    detail = "last_check:" + ("+".join(subs) if subs else "unknown")
                else:
                    detail = "review_suggestion_unspecified"
            elif ("initial_prompt" in pre_kinds
                  and len(set(pre_kinds) - {"initial_prompt"}) == 0
                  and not first_model_call_seen):
                origin = "model_autonomous_initial"
                detail = "initial_prompt_first_call"
            elif any(k in ("evidence_json", "session_state", "deep_local_note",
                           "fast_local_note", "verdict_rewrite_feedback",
                           "close_format_instruction") for k in pre_kinds):
                origin = "model_autonomous_followup"
                detail = "evidence_state_or_evidence_note"
            else:
                origin = "indeterminate"
                detail = "unrecognized_pre_messages:" + ",".join(pre_kinds)
        for call in calls:
            tool = str(call[0]) if isinstance(call, (list, tuple)) else str(call)
            events.append({
                "turn": idx, "tool": tool,
                "origin": origin, "detail": detail,
                "outcome": outcome, "forced": is_forced,
                "pre_kinds": pre_kinds, "post_kinds": post_kinds,
                "violation": violation,
            })
        if origin in ("model_autonomous_initial", "model_autonomous_followup",
                      "controller_review_suggestion_model_chosen",
                      "controller_explicit_correction_action"):
            first_model_call_seen = True
        prev_gpt = idx
    return events, malformed, {
        "forced_entries_requested": len(forced),
        "forced_entries_matched": forced_idx,
        "executed_order": list(entry.get("executed_order") or []),
        "available_tools": list(tools),
    }


def _autonomy_metrics_v2(rows: list[dict], group: str) -> dict:
    base = {"applicable": group in AGENT_GROUPS, "n_scope": len(rows),
            "n": len(rows)}
    if group not in AGENT_GROUPS:
        base.update({"status": "N/A", "applicable": False,
                     "reason": "单专家组无 Agent 自主调用流程"})
        return base
    entries = [(r, r["groups"].get(group) or {}) for r in rows]
    origin_names = [
        "model_autonomous_initial",
        "model_autonomous_followup",
        "controller_review_suggestion_model_chosen",
        "controller_explicit_correction_action",
        "fixed_program_arranged",
        "indeterminate",
    ]
    by_origin = {o: {
        "requests": 0, "executed": 0, "duplicate_skipped": 0,
        "unavailable": 0, "failed": 0, "protocol_rejected": 0,
        "refused_rewrite_only": 0, "indeterminate": 0,
        "by_tool_requests": Counter(), "by_tool_executed": Counter(),
    } for o in origin_names}
    details = defaultdict(lambda: {"requests": 0, "executed": 0,
                                   "duplicate_skipped": 0})
    malformed_all = []
    indeterminate_events = []
    duplicate_events = []
    failed_match = []
    first_tool_counts = Counter()
    tool_totals = Counter()
    path_stats = defaultdict(lambda: {"n": 0, "correct": 0, "error": 0,
                                      "active_abstain": 0,
                                      "protocol_failure": 0,
                                      "runtime_failure": 0, "elapsed": []})
    calls_list = []
    turns_list = []
    single_correct = 0
    per_sample_events = []
    for r, e in entries:
        events, malformed, diag = _trace_call_events(e)
        malformed_all.extend([{**m, "sample_id": r["sample_id"]}
                              for m in malformed])
        executed_names = list(e.get("executed_order") or [])
        executed_from_events = [ev["tool"] for ev in events
                                if ev["outcome"] == "executed"]
        if executed_names != executed_from_events:
            failed_match.append({
                "sample_id": r["sample_id"],
                "record_executed_order": executed_names,
                "event_executed_order": executed_from_events,
                "diagnostics": diag,
            })
        for ev in events:
            o = by_origin[ev["origin"]]
            o["requests"] += 1
            o["by_tool_requests"][ev["tool"]] += 1
            if ev["outcome"] == "executed":
                o["executed"] += 1
                o["by_tool_executed"][ev["tool"]] += 1
            elif ev["outcome"] == "duplicate_skipped":
                o["duplicate_skipped"] += 1
                duplicate_events.append({
                    "sample_id": r["sample_id"], "turn": ev["turn"],
                    "tool": ev["tool"], "origin": ev["origin"],
                    "detail": ev["detail"],
                })
            elif ev["outcome"] == "unavailable":
                o["unavailable"] += 1
            elif ev["outcome"] == "failed":
                o["failed"] += 1
            elif ev["outcome"] == "protocol_rejected":
                o["protocol_rejected"] += 1
            elif ev["outcome"] == "refused_rewrite_only":
                o["refused_rewrite_only"] += 1
            else:
                o["indeterminate"] += 1
            d = details[(ev["origin"], ev["detail"])]
            d["requests"] += 1
            if ev["outcome"] == "executed":
                d["executed"] += 1
            if ev["outcome"] == "duplicate_skipped":
                d["duplicate_skipped"] += 1
            if ev["origin"] == "indeterminate" or ev["outcome"] == "indeterminate":
                indeterminate_events.append({
                    "sample_id": r["sample_id"], **ev})
        for tool in executed_names:
            tool_totals[tool] += 1
        if executed_names:
            first_tool_counts[executed_names[0]] += 1
        path = ">".join(executed_names) if executed_names else "(none)"
        ps = path_stats[path]
        ps["n"] += 1
        oc = e.get("overall_outcome", "runtime_failure")
        if oc in ps:
            ps[oc] += 1
        ps["elapsed"].append(e.get("elapsed_s") or 0.0)
        calls_list.append(len(executed_names))
        turns_list.append(int(e.get("model_turns") or 0))
        if len(executed_names) == 1 and e.get("overall_correct"):
            single_correct += 1
        per_sample_events.append({
            "sample_id": r["sample_id"],
            "first_event_origin": (events[0]["origin"] if events else None),
            "origin_detail_counts": dict(Counter(
                (ev["origin"] + ":" + ev["detail"])
                for ev in events if ev["outcome"] == "executed")),
            "events": events,
        })
    total_requests = sum(o["requests"] for o in by_origin.values())
    total_executed = sum(o["executed"] for o in by_origin.values())
    outcome_totals = {
        "requests": total_requests,
        "executed": sum(o["executed"] for o in by_origin.values()),
        "duplicate_skipped": sum(o["duplicate_skipped"] for o in by_origin.values()),
        "unavailable": sum(o["unavailable"] for o in by_origin.values()),
        "failed": sum(o["failed"] for o in by_origin.values()),
        "protocol_rejected": sum(o["protocol_rejected"] for o in by_origin.values()),
        "refused_rewrite_only": sum(o["refused_rewrite_only"] for o in by_origin.values()),
        "indeterminate": sum(o["indeterminate"] for o in by_origin.values()),
    }
    path_summary = {}
    for path, st in sorted(path_stats.items()):
        n = st["n"]
        path_summary[path] = {
            "samples": n,
            "correct": st["correct"],
            "accuracy": round(st["correct"] / n, 4) if n else None,
            "error": st["error"],
            "active_abstain": st["active_abstain"],
            "abstain": st["active_abstain"],
            "abstain_rate": round(st["active_abstain"] / n, 4) if n else None,
            "protocol_failure": st["protocol_failure"],
            "runtime_failure": st["runtime_failure"],
            "elapsed_s": _stats(st["elapsed"]),
        }
    origin_out = {}
    for o in origin_names:
        x = by_origin[o]
        origin_out[o] = {
            "requests": x["requests"], "executed": x["executed"],
            "duplicate_skipped": x["duplicate_skipped"],
            "unavailable": x["unavailable"], "failed": x["failed"],
            "protocol_rejected": x["protocol_rejected"],
            "refused_rewrite_only": x["refused_rewrite_only"],
            "indeterminate": x["indeterminate"],
            "by_tool_requests": dict(x["by_tool_requests"]),
            "by_tool_executed": dict(x["by_tool_executed"]),
        }
    exec_counts = []
    for r, e in entries:
        order = e.get("executed_order") or []
        pim = "pim" in order
        exec_counts.append((r, e, pim))
    pim_entries = [(r, e) for r, e, pim in exec_counts if pim]
    pim_same_region = sum(
        1 for r, e in pim_entries
        if r["expert"].get("trufor_pim_high_same_region"))
    pim_independent = sum(
        1 for r, e in pim_entries
        if (e.get("trace_summary") or {}).get("pim_independent_candidates", 0) > 0)
    pim_verdict_changes = sum(
        1 for r, e in pim_entries
        if e.get("pim_pre_to_post_verdict_changed") is True)
    pim_local_changes = sum(
        1 for r, e in pim_entries
        if e.get("pim_pre_to_post_local_changed") is True)
    lc_triggered = sum(
        1 for r, e in entries
        if (e.get("trace_summary") or {}).get("last_check_triggers", 0) > 0)
    lc_triggers_total = sum(
        int((e.get("trace_summary") or {}).get("last_check_triggers") or 0)
        for r, e in entries)
    lc_post_followups = sum(
        int((e.get("trace_summary") or {}).get("last_check_post_followups") or 0)
        for r, e in entries)
    lc_changed = sum(
        1 for r, e in entries
        if (e.get("trace_summary") or {}).get("last_check_conclusion_changed") is True)
    lc_changed_checked = sum(
        1 for r, e in entries
        if (e.get("trace_summary") or {}).get("last_check_conclusion_changed") is not None)
    base.update({
        "status": "ok",
        "call_origin_categories": origin_names,
        "origin_definition": {
            "model_autonomous_initial": "模型自主选择的首调（非固定组；首回合无控制器复核/纠错事件）",
            "model_autonomous_followup": "模型自主选择的补测（证据/状态/证据提示之后自行调用，无控制器复核建议或纠错要求）",
            "controller_review_suggestion_model_chosen": "控制器提出复核/补测建议或条件化重选后，模型自主选择调用（LAST CHECK、局部证据复核提示、快判Real复核、结案前检查等）",
            "controller_explicit_correction_action": "控制器明确要求纠正协议/格式错误后模型输出的动作（控制器明确要求合法动作，但未指定具体专家）",
            "fixed_program_arranged": "固定组由 FixedDualMLLM 程序安排的调用（D=probe→trufor，E=probe→trufor→pim）",
            "indeterminate": "无法从trace/控制器事件可靠区分来源的调用（本轮单独标记）",
        },
        "controller_explicit_tool_required_events": 0,
        "controller_explicit_tool_required_note": "本轮未出现控制器明确指定某一专家调用的事件；显式纠错仅要求输出合法动作，模型仍自主选择工具；固定组调用单列为程序安排",
        "call_events_by_origin": origin_out,
        "call_event_details": {
            f"{o}|{d}": v for (o, d), v in sorted(details.items())},
        "call_outcome_totals": outcome_totals,
        "duplicate_skipped_events": duplicate_events,
        "indeterminate_events": indeterminate_events,
        "malformed_protocol_turns": malformed_all,
        "malformed_protocol_turn_count": len(malformed_all),
        "event_execution_mismatches": failed_match,
        "first_tool_counts": dict(first_tool_counts),
        "tool_call_counts": dict(tool_totals),
        "tool_call_ratios": {
            k: round(v / total_executed, 4) if total_executed else None
            for k, v in tool_totals.items()},
        "calls_total": total_executed,
        "calls_mean": round(statistics.mean(calls_list), 4)
        if calls_list else None,
        "single_expert_call_samples": sum(1 for c in calls_list if c == 1),
        "double_expert_call_samples": sum(1 for c in calls_list if c == 2),
        "triple_expert_call_samples": sum(1 for c in calls_list if c >= 3),
        "one_call_correct": single_correct,
        "average_expert_calls": round(statistics.mean(calls_list), 4)
        if calls_list else None,
        "call_path_distribution": path_summary,
        "accuracy_abstain_time_by_call_path": path_summary,
        "model_turns": _stats(turns_list),
        "pim_first_call_samples": first_tool_counts.get("pim", 0),
        "pim_total_calls": len(pim_entries),
        "pim_proactive_review_samples": sum(
            1 for r, e in pim_entries if e.get("first_tool") != "pim"),
        "pim_same_region_support_samples": pim_same_region,
        "pim_independent_findings_samples": pim_independent,
        "pim_pre_to_post_verdict_changes": pim_verdict_changes,
        "pim_pre_to_post_local_changes": pim_local_changes,
        "last_check_triggered_samples": lc_triggered,
        "last_check_triggers_total": lc_triggers_total,
        "last_check_post_followups": lc_post_followups,
        "last_check_conclusion_changes": lc_changed,
        "last_check_conclusion_checked_samples": lc_changed_checked,
        "last_check_check_kinds": dict(sum(
            (Counter((e.get("trace_summary") or {}).get(
                "last_check_check_kinds") or {}) for r, e in entries),
            Counter())),
    })
    return base


def _adoption_summary_entry(items):
    n = len(items)
    c = Counter(_local_bucket(e, "D_fixed_dual") for _, e in items)
    return {
        "n": n,
        "final_tampered": c.get("Tampered", 0),
        "final_tampered_rate": round(c.get("Tampered", 0) / n, 4) if n else None,
        "final_not_tampered": c.get("Not tampered", 0),
        "final_uncertain_active_abstain": c.get("Uncertain", 0),
        "protocol_failure": c.get("ProtocolFailure", 0),
        "runtime_failure": c.get("RuntimeFailure", 0),
        "verdict_counts": dict(c),
    }


def adoption_metrics_v2(rows: list[dict], group: str) -> dict:
    entries = [(r, r["groups"].get(group) or {}) for r in rows]
    base = {"applicable": group in AGENT_GROUPS, "n": len(entries)}
    if group not in AGENT_GROUPS:
        base.update({"status": "N/A"})
        return base

    def band(score):
        if not isinstance(score, (int, float)):
            return "missing"
        if score < 0.4:
            return "low"
        if score < 0.6:
            return "middle"
        return "high"

    probe_verdict = defaultdict(Counter)
    for r, e in entries:
        b = band(r["expert"].get("probe_score"))
        oc = e.get("overall_outcome", "runtime_failure")
        if oc == "protocol_failure":
            label = "ProtocolFailure"
        elif oc == "runtime_failure":
            label = "RuntimeFailure"
        elif oc == "active_abstain":
            label = "Uncertain"
        else:
            label = e.get("raw_verdict")
        probe_verdict[b][str(label)] += 1

    def trufor_cases(reliability_high: bool):
        subset = []
        for r, e in entries:
            ex = r["expert"]
            if not ex.get("trufor_high_response"):
                continue
            rel = ex.get("trufor_high_response_reliability")
            if not isinstance(rel, (int, float)):
                continue
            if reliability_high and rel < 0.6:
                continue
            if not reliability_high and rel >= 0.6:
                continue
            subset.append((r, e))
        called = [(r, e) for r, e in subset
                  if "trufor" in (e.get("executed_order") or [])]
        return {"all_matching": _adoption_summary_entry(subset),
                "trufor_called": _adoption_summary_entry(called)}

    same_subset = [(r, e) for r, e in entries
                   if "pim" in (e.get("executed_order") or [])
                   and r["expert"].get("trufor_pim_high_same_region")]
    edited = [(r, e) for r, e in entries
              if r["truth_local"] == "Tampered"]
    unedited = [(r, e) for r, e in entries
                if r["truth_local"] != "Tampered"]

    def is_tampered(e):
        return _local_bucket(e, group) == "Tampered"

    hit_edited = [(r, e) for r, e in edited
                  if r["expert"].get("expert_any_map_hit")]
    hit_not_tampered = [(r, e) for r, e in hit_edited
                        if _local_bucket(e, group) in ("Not tampered", "Uncertain")]
    hit_not_tampered_called = [
        (r, e) for r, e in hit_not_tampered
        if e.get("local_expert_covered")]
    hit_not_tampered_uncalled = [
        (r, e) for r, e in hit_not_tampered
        if not e.get("local_expert_covered")]
    hit_protocol_failure = [
        (r, e) for r, e in hit_edited
        if _local_bucket(e, group) == "ProtocolFailure"]
    false_resp = [(r, e) for r, e in unedited
                  if r["expert"].get("trufor_map_metrics", {}).get("has_high")
                  or r["expert"].get("pim_map_metrics", {}).get("has_high")]
    filtered_not_tampered = [
        (r, e) for r, e in false_resp
        if _local_bucket(e, group) == "Not tampered"]
    filtered_non_tampered = [
        (r, e) for r, e in false_resp
        if _local_bucket(e, group) in ("Not tampered", "Uncertain")]
    still_tampered_fp = [
        (r, e) for r, e in false_resp
        if _local_bucket(e, group) == "Tampered"]
    false_resp_protocol = [
        (r, e) for r, e in false_resp
        if _local_bucket(e, group) == "ProtocolFailure"]
    expert_missed_edited = [
        (r, e) for r, e in edited
        if not r["expert"].get("expert_any_map_hit")]
    local_tp = [(r, e) for r, e in edited if is_tampered(e)]
    protocol_edited = [(r, e) for r, e in edited
                       if _local_bucket(e, group) == "ProtocolFailure"]
    valid_miss = [(r, e) for r, e in edited
                  if _local_bucket(e, group) in ("Not tampered", "Uncertain")]
    uncalled_valid_miss = [
        (r, e) for r, e in valid_miss
        if not e.get("local_expert_covered")
        and r["expert"].get("expert_any_map_hit")]
    called_unadopted_miss = [
        (r, e) for r, e in valid_miss
        if e.get("local_expert_covered")
        and r["expert"].get("expert_any_map_hit")]
    expert_miss_valid = [
        (r, e) for r, e in valid_miss
        if not r["expert"].get("expert_any_map_hit")]
    base.update({
        "status": "ok",
        "verdict_distribution_by_probe_band": {
            k: dict(v) for k, v in probe_verdict.items()},
        "probe_band_definition": "low:<0.4, middle:[0.4,0.6), high:>=0.6; invalid verdict listed as ProtocolFailure",
    })
    if group == "F_fast":
        na = {"status": "N/A",
              "reason": "F 快判 schema 只输出总体 verdict/report，无 local_manipulation 与 suspicious_regions，局部证据采纳指标不适用"}
        base.update({
            "trufor_high_response_high_reliability": na,
            "trufor_high_response_mid_low_reliability": na,
            "pim_same_region_with_trufor": na,
            "edited_expert_hit_but_not_tampered": na,
            "unedited_expert_false_response_filtered": na,
            "expert_itself_missed_true_edit": {
                "expert_missed_edited_n": len(expert_missed_edited),
                "note": "expert-only diagnostic; F has no local final decision"},
            "edited_local_miss_breakdown": na,
        })
        return base
    base.update({
        "trufor_high_response_high_reliability": trufor_cases(True),
        "trufor_high_response_mid_low_reliability": trufor_cases(False),
        "pim_same_region_with_trufor": _adoption_summary_entry(same_subset),
        "edited_expert_hit_but_not_tampered": {
            "edited_expert_hits_n": len(hit_edited),
            "tampered_n": len(hit_edited) - len(hit_not_tampered)
            - len(hit_protocol_failure),
            "not_tampered_n": len(hit_not_tampered),
            "not_tampered_local_expert_called_n": len(hit_not_tampered_called),
            "not_tampered_local_expert_uncalled_n": len(hit_not_tampered_uncalled),
            "protocol_failure_n": len(hit_protocol_failure),
            "sample_ids": [r["sample_id"] for r, _ in hit_not_tampered],
        },
        "unedited_expert_false_response_filtered": {
            "unedited_expert_has_high_n": len(false_resp),
            "filtered_to_not_tampered_n": len(filtered_not_tampered),
            "filtered_non_tampered_n": len(filtered_non_tampered),
            "still_tampered_fp_n": len(still_tampered_fp),
            "protocol_failure_n": len(false_resp_protocol),
            "still_tampered_fp_sample_ids": [
                r["sample_id"] for r, _ in still_tampered_fp],
        },
        "expert_itself_missed_true_edit": {
            "expert_missed_edited_n": len(expert_missed_edited),
            "agent_also_missed_n": sum(
                1 for r, e in expert_missed_edited
                if _local_bucket(e, group) != "Tampered"),
            "agent_tampered_despite_expert_miss_n": sum(
                1 for r, e in expert_missed_edited
                if _local_bucket(e, group) == "Tampered"),
            "sample_ids": [r["sample_id"] for r, _ in expert_missed_edited],
            "note": "expert miss = neither TruFor nor PIM map>=0.5 bbox IoU>=0.1; masks offline only"},
        "edited_local_miss_breakdown": {
            "edited_n": len(edited),
            "tp_valid_tampered_n": len(local_tp),
            "protocol_failure_edited_n": len(protocol_edited),
            "total_valid_miss_n": len(valid_miss),
            "total_miss_including_protocol_n": len(edited) - len(local_tp),
            "local_expert_uncalled_with_expert_hit_n": len(uncalled_valid_miss),
            "called_with_expert_hit_unadopted_n": len(called_unadopted_miss),
            "expert_itself_missed_n": len(expert_miss_valid),
            "sample_ids_valid_miss": [r["sample_id"] for r, _ in valid_miss],
            "note": "valid miss = active Uncertain + valid Not tampered errors; protocol failure listed separately",
        },
    })
    return base


# ---------------------------------------------------------------------------
# Paired tests / historical / diff / per-dataset aggregation
# ---------------------------------------------------------------------------

def paired_tests_v2(rows: list[dict]) -> list[dict]:
    tests = []
    pairs = [
        ("overall", OVERALL_GROUPS),
        ("local", LOCAL_DECISION_GROUPS),
    ]
    for metric, groups in pairs:
        for i, g1 in enumerate(groups):
            for g2 in groups[i + 1:]:
                both = []
                for r in rows:
                    e1 = r["groups"].get(g1) or {}
                    e2 = r["groups"].get(g2) or {}
                    if metric == "overall":
                        c1 = e1.get("overall_outcome") == "correct"
                        c2 = e2.get("overall_outcome") == "correct"
                    else:
                        c1 = e1.get("local_outcome") == "correct"
                        c2 = e2.get("local_outcome") == "correct"
                    both.append((bool(c1), bool(c2)))
                b = sum(1 for c1, c2 in both if c1 and not c2)
                c = sum(1 for c1, c2 in both if not c1 and c2)
                tests.append({
                    "comparison": f"{g1} vs {g2}",
                    "metric": metric,
                    "n": len(both),
                    "first_correct_second_wrong": b,
                    "first_wrong_second_correct": c,
                    "net_wins_first_minus_second": b - c,
                    "mcnemar_exact_p_two_sided": legacy._mcnemar_exact(b, c),
                    "first_correct": sum(c1 for c1, _ in both),
                    "second_correct": sum(c2 for _, c2 in both),
                })
    return tests


def historical_comparison_v2(exp_dir: Path, rows: list[dict]) -> dict:
    ref_dir = exp_dir / "reference_14112"
    summary_path = ref_dir / "summary.json"
    per_image_path = ref_dir / "per_image.json"
    if not summary_path.exists():
        return {"available": False}
    hist_summary = _read_json(summary_path)
    hist_rows = _read_json(per_image_path) if per_image_path.exists() else []
    hb = {r["sample_id"]: r for r in hist_rows}
    mapping = {"F_fast": "fast", "G_auto_deep": "auto_deep",
               "E_fixed_triple": "fixed_deep"}
    changes = {}
    new_by = {r["sample_id"]: r for r in rows}
    for new_group, old_arm in mapping.items():
        items = []
        counts = Counter()
        for sid, r in new_by.items():
            e = r["groups"].get(new_group) or {}
            h = hb.get(sid)
            if not e.get("available") or not h:
                continue
            oc = e.get("overall_outcome")
            raw_nv = e.get("raw_verdict")
            nv_display = (
                "ProtocolFailure" if oc == "protocol_failure" else
                "RuntimeFailure" if oc == "runtime_failure" else raw_nv)
            ls = e.get("local_outcome")
            nl = e.get("local_pred") if new_group != "F_fast" else None
            if new_group != "F_fast" and ls == "protocol_failure":
                nl_display = "ProtocolFailure"
            elif new_group != "F_fast" and ls == "runtime_failure":
                nl_display = "RuntimeFailure"
            else:
                nl_display = nl
            hl = h.get(f"{old_arm}_local") if old_arm != "fast" else None
            nh = h.get(f"{old_arm}_verdict")
            n_ok = oc == "correct"
            h_ok = nh == r["truth"]
            item = {
                "sample_id": sid, "dataset": r["dataset"],
                "truth": r["truth"], "truth_local": r["truth_local"],
                "new_verdict": nv_display, "new_raw_verdict": raw_nv,
                "new_overall_outcome": oc,
                "hist_verdict": nh,
                "new_local": nl_display, "new_raw_local": e.get("raw_local"),
                "new_local_outcome": ls,
                "hist_local": hl,
                "new_correct": n_ok, "hist_correct": h_ok,
                "new_abstain": oc == "active_abstain",
                "hist_abstain": nh in ("Uncertain", None),
                "new_real_fp": (r["truth"] == "Real" and oc == "error"
                                and e.get("overall_pred") == "Fake"),
                "hist_real_fp": r["truth"] == "Real" and nh == "Fake",
                "new_protocol_failure": oc == "protocol_failure",
                "new_runtime_failure": oc == "runtime_failure",
            }
            if old_arm != "fast":
                new_tampered = (ls in ("correct", "error")
                                and e.get("local_pred") == "Tampered")
                item["new_local_tampered"] = new_tampered
                item["hist_local_tampered"] = hl == "Tampered"
                item["new_local_fp"] = (
                    r["truth_local"] != "Tampered" and new_tampered)
                item["hist_local_fp"] = (
                    r["truth_local"] != "Tampered" and hl == "Tampered")
                if r["truth_local"] == "Tampered":
                    if new_tampered and hl != "Tampered":
                        counts["local_new_correct"] += 1
                    if hl == "Tampered" and not new_tampered:
                        counts["local_lost_correct"] += 1
                else:
                    if new_tampered and hl != "Tampered":
                        counts["local_new_fp"] += 1
                    if hl == "Tampered" and not new_tampered:
                        counts["local_removed_fp"] += 1
                if ls == "protocol_failure":
                    counts["new_local_protocol_failure"] += 1
            if n_ok and not h_ok:
                counts["overall_new_correct"] += 1
            if h_ok and not n_ok:
                counts["overall_lost_correct"] += 1
            if item["new_real_fp"] and not item["hist_real_fp"]:
                counts["new_real_fp"] += 1
            if item["hist_real_fp"] and not item["new_real_fp"]:
                counts["removed_real_fp"] += 1
            if item["new_abstain"] and not item["hist_abstain"]:
                counts["new_abstain"] += 1
            if item["hist_abstain"] and not item["new_abstain"]:
                counts["removed_abstain"] += 1
            if oc == "protocol_failure":
                counts["new_overall_protocol_failure"] += 1
            items.append(item)
        changes[new_group] = {
            "historical_arm": old_arm, "n": len(items),
            "counts": dict(counts), "items": items}
    hist_config = {
        "source_branch": "exp/base200-baseline-20261208",
        "source_commit": "3d684271",
        "historical_base_commit": "176b03689b7269a1c3c2bc51d95110fa92577dd6",
        "new_base_commit": "5d8e603a23bda7f2b9aa0c39aad294e8a32513cd",
        "historical_gpu": "NVIDIA GeForce RTX 4090 49,140 MiB (run_config)",
        "new_gpu": "NVIDIA GeForce RTX 4080 SUPER, 32,760 MiB (actual environment)",
        "historical_fast_prompt": {"chars": 27754, "sha256_prefix16": "7d4bfa117fab7a84"},
        "historical_deep_prompt": {"chars": 40758, "sha256_prefix16": "58355f92451b7248"},
        "new_formal_deep_prompt_3tool": {"chars": 44569, "sha256_prefix16": "8270f418371e3fea"},
        "historical_synthesis": "无 §14.141 独立 natural_report_v3 synthesis；报告来自结案字段",
        "new_deep_synthesis": "冻结裁决后独立 synthesis natural_report_v3，max_new_tokens=1024",
        "historical_deep_max_new_tokens": 1024,
        "new_deep_investigation_max_new_tokens": 2048,
        "historical_fixed_deep_wrapper": "run_deep_eval7.FixedThenQwen(allow_followup=False, 末尾附加固定工具序列完成提示)",
        "new_fixed_wrapper": "mllm.fixed_dual.FixedDualMLLM（无末尾附加提示；D 仅两工具池，E 三工具池）",
        "controller_policy_base": "当前 main 正式 Base 5d8e603a vs 历史 176b0368；提示词/证据包/LAST CHECK/标签一致性/报告层均有后续演化，比较需按同口径注明差异",
        "historical_evidence_paths": "同一锁定 samples_200.json（sha256 1801031b…）：样本 path 字段均为 dataset/...jpg；trace image_path 为绝对 dataset 路径，证据条目使用匿名 image_map/evidence_id；专家缓存位于 sft_data/five_dataset_200_20261208/cache",
        "new_evidence_paths": "复用同一 samples_200.json 与样本/掩码/匿名证据路径；本轮专家缓存为全新 sft_data/base200_full_comparison_14142_20261216/cache（未复用历史缓存）；deep 证据包/报告层使用当前 Base 5d8e603a（3 工具提示 44,569 chars；D 固定双专家为 2 工具 40,808 chars）",
        "historical_metric_differences": "历史 §14.112：fast/auto_deep/fixed_deep；无 D 固定双专家臂、无冻结裁决后的独立 natural_report_v3 synthesis；历史 fixed_deep 为三专家固定；历史记录缺少本轮扩展的自主性细分/采纳审计/stage_timing/token/格式重试等字段，指标口径按本轮七组扩展（D/E/F/G 自主性、采纳归因、McNemar、synthesis 审计），数值不可直接等同于同口径增益",
        "historical_metrics": hist_summary.get("metrics", {}),
        "historical_experts": hist_summary.get("experts", {}),
        "historical_summary_overall": {"n": hist_summary.get("n"),
                                       "metrics": hist_summary.get("metrics", {})},
    }
    return {"available": True, "config_differences": hist_config,
            "paired_changes": changes}


def build_summary(exp_dir: Path, samples: list[dict], through_batch: int,
                  rows: list[dict], failures_map: dict) -> dict:
    experts_by_sid = {}
    for batch in range(1, through_batch + 1):
        experts_by_sid.update(legacy._load_records(
            exp_dir / f"batch{batch}" / "experts" / "expert_records.json"))
    audit = outcome_audit(rows)
    metrics = {}
    for g in EXP_GROUPS:
        metrics[g] = {
            "overall": overall_metrics(rows, g),
            "local": local_metrics(rows, g),
        }
    per_dataset = {}
    for ds in DATASETS:
        sub = [r for r in rows if r["dataset"] == ds]
        if not sub:
            continue
        both = {}
        for g in ("D_fixed_dual", "E_fixed_triple", "G_auto_deep"):
            n = len(sub)
            both_n = sum(1 for r in sub
                         if (r["groups"].get(g) or {}).get("overall_outcome")
                         == "correct"
                         and (r["groups"].get(g) or {}).get("local_outcome")
                         == "correct")
            both[g] = {"numerator": both_n, "denominator": n,
                       "rate": round(both_n / n, 4) if n else None}
        per_dataset[ds] = {
            "n": len(sub),
            "truth_counts": {
                "label": dict(Counter(r["truth"] for r in sub)),
                "truth_whole": dict(Counter(r["truth_whole"] for r in sub)),
                "truth_local": dict(Counter(r["truth_local"] for r in sub)),
            },
            "overall": {g: overall_metrics(sub, g) for g in OVERALL_GROUPS},
            "local": {g: local_metrics(sub, g) for g in LOCAL_DECISION_GROUPS},
            "pim_high_response": pim_high_response_metrics(sub),
            "trufor_map": trufor_map_stats(sub),
            "localization": localization_metrics(sub),
            "both_correct": both,
        }
    global_both = {}
    for g in ("D_fixed_dual", "E_fixed_triple", "G_auto_deep"):
        n = len(rows)
        both_n = sum(1 for r in rows
                     if (r["groups"].get(g) or {}).get("overall_outcome") == "correct"
                     and (r["groups"].get(g) or {}).get("local_outcome") == "correct")
        global_both[g] = {"numerator": both_n, "denominator": n,
                          "rate": round(both_n / n, 4) if n else None}

    env = {}
    for batch in range(1, through_batch + 1):
        for rel in (f"batch{batch}/experts/run_meta.json",
                    f"batch{batch}/G_auto_deep/run_meta.json"):
            p = exp_dir / rel
            if p.exists():
                env = _read_json(p).get("environment") or {}
                if env:
                    break
        if env:
            break
    summary = {
        "schema": "base200_seven_group_14142_v2_1_ba_fixed/1",
        "stats_version": "v2.1_corrected_ba",
        "supersedes": "legacy_v1_14142/summary.json",
        "generated_at": now_iso(),
        "through_batch": through_batch,
        "n_scope": len(rows), "n_manifest": len(samples),
        "offline_no_rerun": True,
        "raw_data_untouched": True,
        "environment": env,
        "failures": list(failures_map.values()) if isinstance(failures_map, dict)
        else list(failures_map or []),
        "runtime_failures_note": "原始 records 全部存在，失败队列为空；运行时失败计数按 outcome=runtime_failure 独立统计",
        "scoring_rules": {
            "outcome_partition": "每个适用组200张总分母划分为 correct/error/active_abstain/protocol_failure/runtime_failure",
            "invalid_verdict": "verdict_validation_failed、no_parseable_conclusion、无效标签计 protocol_failure：保留原始输出、计入总分母、不计正确、不计主动弃权",
            "runtime_failure": "记录缺失/运行异常/失败队列计 runtime_failure，与协议失败分开",
            "active_abstain": "仅有效裁决中的 Uncertain 计主动弃权",
            "pim_high_response": "PIM map>=0.5 命名为存在高响应区域，不作正式篡改裁决或总体真伪分数；C的局部正式裁决指标N/A",
            "localization": "全部60张编辑图为主分母；无有效预测区域/无效裁决预测区域IoU计0；bbox IoU>=0.1命中；Uncertain保留候选框计入Agent输出区域命中/全部与非空IoU，不计入最终Tampered子集/最终Tampered+定位正确",
            "prf": "总体/局部 precision=TP/(TP+FP)；TPR=TP/对应真值全部样本(总体Fake120/局部编辑60，弃权/协议失败留分母)；TNR=TN/对应负类真值全部样本(总体Real80/局部未编辑140，弃权/协议失败/运行失败留分母)；BA=(TPR+TNR)/2；F1=2PR/(P+R)；全部分子/分母见各metric.prf_inputs",
            "autonomy": "按控制器事件与trace区分自主首调/自主补测/控制器复核建议后模型自选/控制器明确纠错要求后动作/固定程序安排/无法可靠区分；同时区分请求、重复跳过、不可用、失败、协议拒绝与实际执行",
        },
        "outcome_audit": audit,
        "metrics": metrics,
        "pim_high_response": {
            "global": pim_high_response_metrics(rows),
            "per_dataset": {ds: d["pim_high_response"]
                            for ds, d in per_dataset.items()},
        },
        "trufor_split": {
            "global": {
                "image_level_score_decision": metrics["B_trufor"]["local"],
                "anomaly_map_localization": trufor_map_stats(rows),
            },
            "per_dataset": {ds: d["trufor_map"]
                            for ds, d in per_dataset.items()},
        },
        "localization": {
            "global": localization_metrics(rows),
            "per_dataset": {ds: d["localization"]
                            for ds, d in per_dataset.items()},
        },
        "per_dataset": per_dataset,
        "both_correct": {"global": global_both,
                         "per_dataset": {ds: d["both_correct"]
                                         for ds, d in per_dataset.items()}},
        "autonomy": {g: _autonomy_metrics_v2(rows, g) for g in AGENT_GROUPS},
        "adoption": {g: adoption_metrics_v2(rows, g) for g in AGENT_GROUPS},
        "cost": {g: legacy._cost_metrics(rows, g, experts_by_sid)
                 for g in EXP_GROUPS},
        "paired_tests": paired_tests_v2(rows),
        "historical_comparison": historical_comparison_v2(exp_dir, rows),
        "expert_single_metrics": {
            "B_trufor_image_level_decision": metrics["B_trufor"]["local"],
            "B_trufor_anomaly_map_localization": trufor_map_stats(rows),
        },
    }
    return summary


# ---------------------------------------------------------------------------
# Diff v1 -> v2
# ---------------------------------------------------------------------------

def _get(d, *keys):
    cur = d
    for k in keys:
        if not isinstance(cur, dict) or k not in cur:
            return None
        cur = cur[k]
    return cur


def build_v1_v2_diff(exp_dir: Path, summary: dict) -> dict:
    old_path = exp_dir / "legacy_v1_14142" / "summary.json"
    if not old_path.exists():
        return {"available": False}
    old = _read_json(old_path)
    rows = []
    def add(group, scope, metric, oldv, newv, note):
        changed = oldv != newv
        rows.append({
            "group": group, "scope": scope, "metric": metric,
            "v1": oldv, "v2": newv, "changed": changed, "note": note,
        })

    for g in ("A_probe", "D_fixed_dual", "E_fixed_triple", "F_fast",
              "G_auto_deep"):
        o = _get(old, "metrics", g, "overall") or {}
        nn = _get(summary, "metrics", g, "overall") or {}
        for key in ("correct", "abstain",
                    "accuracy_with_abstain_denominator",
                    "determined_accuracy", "coverage", "precision", "recall",
                    "f1", "balanced_accuracy", "real_false_positive",
                    "fake_detected"):
            add(g, "overall", key, o.get(key), nn.get(key),
                "无效裁决/协议失败/主动弃权拆分" if g == "E_fixed_triple"
                else "同口径复核")
        # v1 未显式存 error/protocol/runtime；error 可由 n-correct-abstain 还原
        old_err = (o.get("n", 200) - o.get("correct", 0) - o.get("abstain", 0)
                   if o.get("n") is not None else None)
        add(g, "overall", "error", old_err, nn.get("error"),
            "v1隐含error=n-correct-abstain（未单列协议失败）")
        if (nn.get("protocol_failure") or 0) > 0 or g == "E_fixed_triple":
            add(g, "overall", "protocol_failure", "未单列(0)", nn.get("protocol_failure"),
                "新增协议校验/无可解析/运行失败独立分类")
        add(g, "overall", "runtime_failure", 0, nn.get("runtime_failure"),
            "本轮0运行失败")
    for g in ("B_trufor", "D_fixed_dual", "E_fixed_triple", "G_auto_deep"):
        o = _get(old, "metrics", g, "local") or {}
        nn = _get(summary, "metrics", g, "local") or {}
        for key in ("edited_detected", "local_false_positive",
                    "unedited_local_correct", "local_abstain_edited",
                    "local_abstain_all", "precision", "recall", "f1",
                    "balanced_accuracy"):
            add(g, "local", key, o.get(key), nn.get(key),
                "无效裁决/协议失败/主动弃权拆分" if g == "E_fixed_triple"
                else "同口径复核")
        old_lcorrect = ((o.get("edited_detected") or 0)
                        + (o.get("unedited_local_correct") or 0))
        add(g, "local", "correct", old_lcorrect, nn.get("correct"),
            "v1正确=局部TP+未编辑Not tampered；不扣协议失败")
        old_lerror = (o.get("n", 200) - old_lcorrect
                      - (o.get("local_abstain_all") or 0))
        add(g, "local", "error", old_lerror, nn.get("error"),
            "v1隐含error=n-正确-局部弃权（未单列协议失败）")
        if (nn.get("protocol_failure") or 0) > 0 or g == "E_fixed_triple":
            add(g, "local", "protocol_failure", "未单列(0)", nn.get("protocol_failure"),
                "新增协议校验/无可解析/运行失败独立分类")
        add(g, "local", "runtime_failure", 0, nn.get("runtime_failure"),
            "本轮0运行失败")
    # Localization changes (E invalid; C zero-imputed primary; semantic columns).
    for g in ("B_trufor", "C_pim", "D_fixed_dual", "E_fixed_triple",
              "G_auto_deep"):
        o = _get(old, "metrics", g, "local") or {}
        if g == "C_pim":
            old_primary_bbox = o.get("all_edited_iou_bbox_mean")
            old_primary_mask = o.get("all_edited_iou_mask_mean")
            newp = _get(summary, "localization", "global", "groups", g) or {}
            add(g, "localization", "all_edited_iou_bbox_primary",
                old_primary_bbox,
                _get(newp, "all_edited_iou_bbox", "mean"),
                "C主口径改为全60编辑图zero-imputed；非空预测区域另列")
            add(g, "localization", "all_edited_iou_mask_primary",
                old_primary_mask,
                _get(newp, "all_edited_iou_mask", "mean"),
                "C主口径改为全60编辑图zero-imputed；非空预测区域另列")
            continue
        ng = _get(summary, "localization", "global", "groups", g) or {}
        if g == "B_trufor":
            add(g, "localization", "edited_localization_hit",
                o.get("edited_localization_hit"),
                _get(ng, "expert_raw_heatmap", "trufor_hits"), "B单专家热图命中")
            add(g, "localization", "all_edited_iou_bbox_mean",
                o.get("all_edited_iou_bbox_mean"),
                _get(ng, "all_edited_iou_bbox", "mean"), "全60zero-imputed")
            add(g, "localization", "all_edited_iou_mask_mean",
                o.get("all_edited_iou_mask_mean"),
                _get(ng, "all_edited_iou_mask", "mean"), "全60zero-imputed")
            add(g, "localization", "final_tampered_subset_n",
                o.get("final_tampered_subset_n"),
                _get(ng, "image_score_positive_subset_n"),
                "B改名图级异常分数阳性子集（非正式局部Tampered）")
            continue
        add(g, "localization", "edited_localization_hit",
            o.get("edited_localization_hit"),
            _get(ng, "agent_final_output_region_hit", "hits"),
            "有效裁决输出区域命中；E invalid排除" if g == "E_fixed_triple"
            else "同口径复核")
        add(g, "localization", "final_tampered_and_localization_correct",
            o.get("final_tampered_and_localization_correct"),
            _get(ng, "final_tampered_and_localization_correct", "hits"),
            "无效裁决不计入" if g == "E_fixed_triple" else "同口径复核")
        add(g, "localization", "all_edited_iou_bbox_mean",
            o.get("all_edited_iou_bbox_mean"),
            _get(ng, "all_edited_iou_bbox", "mean"),
            "无效预测区域IoU计0" if g == "E_fixed_triple" else "同口径复核")
        add(g, "localization", "all_edited_iou_mask_mean",
            o.get("all_edited_iou_mask_mean"),
            _get(ng, "all_edited_iou_mask", "mean"),
            "无效预测区域IoU计0" if g == "E_fixed_triple" else "同口径复核")
        add(g, "localization", "final_tampered_subset_iou_bbox_mean",
            o.get("final_tampered_subset_iou_bbox_mean"),
            _get(ng, "final_tampered_subset_iou_bbox", "mean"),
            "无效裁决排除" if g == "E_fixed_triple" else "同口径复核")
        add(g, "localization", "final_tampered_subset_iou_mask_mean",
            o.get("final_tampered_subset_iou_mask_mean"),
            _get(ng, "final_tampered_subset_iou_mask", "mean"),
            "无效裁决排除" if g == "E_fixed_triple" else "同口径复核")
        add(g, "localization", "final_tampered_subset_n",
            o.get("final_tampered_subset_n"),
            _get(ng, "final_tampered_subset_n"),
            "无效裁决排除" if g == "E_fixed_triple" else "同口径复核")
    # Paired test changes.
    old_pt = {(t["comparison"], t["metric"]): t
              for t in old.get("paired_tests") or []}
    new_pt = {(t["comparison"], t["metric"]): t
              for t in summary.get("paired_tests") or []}
    for key in sorted(set(old_pt) & set(new_pt)):
        if old_pt[key].get("first_correct_second_wrong") != new_pt[key].get("first_correct_second_wrong") \
                or old_pt[key].get("first_wrong_second_correct") != new_pt[key].get("first_wrong_second_correct") \
                or old_pt[key].get("mcnemar_exact_p_two_sided") != new_pt[key].get("mcnemar_exact_p_two_sided"):
            add(key[0], "paired_" + key[1], "b/c and p",
                f"{old_pt[key].get('first_correct_second_wrong')}/{old_pt[key].get('first_wrong_second_correct')} p={old_pt[key].get('mcnemar_exact_p_two_sided')}",
                f"{new_pt[key].get('first_correct_second_wrong')}/{new_pt[key].get('first_wrong_second_correct')} p={new_pt[key].get('mcnemar_exact_p_two_sided')}",
                "无效裁决不再计正确")
    # Historical paired changes.
    for g in ("F_fast", "G_auto_deep", "E_fixed_triple"):
        oc = _get(old, "historical_comparison", "paired_changes", g, "counts") or {}
        nc = _get(summary, "historical_comparison", "paired_changes", g, "counts") or {}
        for k in sorted(set(oc) | set(nc)):
            oldv = oc.get(k)
            if k in ("new_overall_protocol_failure", "new_local_protocol_failure") and oldv is None:
                oldv = 0
            if oldv != nc.get(k):
                add(g, "historical_paired", k, oldv, nc.get(k),
                    "无效裁决/新口径重算逐图得失")
    changed = [x for x in rows if x["changed"]]
    return {
        "available": True,
        "legacy_summary": "legacy_v1_14142/summary.json",
        "rows_all": rows,
        "rows_changed": changed,
        "changed_count": len(changed),
        "conclusion_impact": {},  # filled by report/analysis narrative
    }


# ---------------------------------------------------------------------------
# Report builders (corrected / v2)
# ---------------------------------------------------------------------------

def _table1_per_dataset_overall(summary: dict) -> list[str]:
    lines = [
        "### 3.1 表1：五数据集各组总体统计（独立重算；全部标实际分子/分母）",
        "",
        "| 数据集 | 组 | n | 总体正确 | 准确率 | Fake检出 | Real判对 | 真图误报 | 主动弃权 | 协议校验失败 | 运行失败 |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for ds, d in summary["per_dataset"].items():
        tc = d["truth_counts"]
        fake_n = tc["label"].get("Fake", 0)
        real_n = tc["label"].get("Real", 0)
        for g in EXP_GROUPS:
            if g not in OVERALL_GROUPS:
                lines.append(
                    f"| {ds} | {GROUP_LABELS[g]} | {d['n']} | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |")
                continue
            x = d["overall"][g]
            oc = x["outcome_counts"]
            acc = f"{x['correct']}/{x['n']} ({x['accuracy_with_abstain_denominator']:.4f})" if x["n"] else "N/A"
            fake = _frac(x["fake_detected"], fake_n) if fake_n else "N/A"
            real_ok = _frac(x["real_correct"], real_n) if real_n else "N/A"
            real_fp = _frac(x["real_false_positive"], real_n) if real_n else "N/A"
            lines.append(
                f"| {ds} | {GROUP_LABELS[g]} | {x['n']} | "
                f"{x['correct']}/{x['n']} | {acc} | {fake} | {real_ok} | "
                f"{real_fp} | {oc['active_abstain']}/{x['n']} | "
                f"{oc['protocol_failure']}/{x['n']} | "
                f"{oc['runtime_failure']}/{x['n']} |")
    lines += ["", "注：B/C 无总体真伪裁决，总体列 N/A；主动弃权仅计有效 Uncertain；协议校验失败含 verdict_validation_failed/no_parseable_conclusion；运行失败计缺失/异常记录。", ""]
    return lines


def _table2_per_dataset_local(summary: dict) -> list[str]:
    lines = [
        "### 3.2 表2：五数据集各组局部检测、未编辑局部FP、局部弃权与局部F1",
        "",
        "| 数据集 | 组 | 局部决策类型 | 编辑n | 未编辑n | 局部检出/阳性 | 未编辑局部FP | 局部弃权(编辑) | 局部弃权(全部) | 局部F1 (TP/FP/FN) |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for ds, d in summary["per_dataset"].items():
        tc = d["truth_counts"]
        ed_n = tc["truth_local"].get("Tampered", 0)
        un_n = tc["truth_local"].get("Not tampered", 0)
        for g in EXP_GROUPS:
            if g not in LOCAL_DECISION_GROUPS:
                reason = ("N/A（PIM 高响应非正式裁决，见2.3/高响应表）"
                          if g == "C_pim" else "N/A（无局部裁决）")
                lines.append(
                    f"| {ds} | {GROUP_LABELS[g]} | {reason} | {ed_n} | {un_n} | N/A | N/A | N/A | N/A | N/A |")
                continue
            x = d["local"][g]
            tp, fp, fn = x["prf_inputs"]["TP"], x["prf_inputs"]["FP"], x["prf_inputs"]["FN"]
            f1 = f"{x['f1']:.4f} ({tp}/{fp}/{fn})" if x['f1'] is not None else "N/A"
            lines.append(
                f"| {ds} | {GROUP_LABELS[g]} | {x['decision_kind_label']} | "
                f"{ed_n} | {un_n} | {_frac(x['edited_detected'], x['edited_n'])} | "
                f"{_frac(x['local_false_positive'], x['unedited_n'])} | "
                f"{_frac(x['local_abstain_edited'], x['edited_n'])} | "
                f"{_frac(x['local_abstain_all'], x['n'])} | {f1} |")
    lines += ["", "注：局部F1按局部有效二分类计算：TP=编辑图有效Tampered，FP=未编辑图有效Tampered，FN=编辑n−TP（主动弃权/协议失败留分母），TN仅有效Not tampered；各数据集的编辑/未编辑分母来自锁定清单。GenImage/MNW编辑n=0故编辑列N/A；C PIM无正式局部篡改裁决，局部F1为N/A，其map>=0.5高响应指标见2.3节。B为TruFor图级异常分数>=0.5判定，D/E/G为Agent最终local_manipulation。", ""]
    return lines


def _table3_both(summary: dict) -> list[str]:
    lines = [
        "### 3.3 表3：总体与局部同时判对（D/E/G）",
        "",
        "| 数据集 | n | D 固定双专家 | E 固定三专家 | G 自主深判 |",
        "|---|---:|---:|---:|---:|",
    ]
    for ds, d in summary["per_dataset"].items():
        b = d["both_correct"]
        lines.append(
            f"| {ds} | {d['n']} | "
            + " | ".join(_frac(b[g]["numerator"], b[g]["denominator"])
                         for g in ("D_fixed_dual", "E_fixed_triple", "G_auto_deep"))
            + " |")
    b = summary["both_correct"]["global"]
    lines.append(
        f"| **全部** | {summary['n_scope']} | "
        + " | ".join(_frac(b[g]["numerator"], b[g]["denominator"])
                     for g in ("D_fixed_dual", "E_fixed_triple", "G_auto_deep"))
        + " |")
    lines += ["", "注：同时判对=总体 outcome=correct 且局部 outcome=correct；无效裁决不计正确；A/F无局部裁决、B/C无总体裁决，N/A。", ""]
    return lines


def _table4_per_dataset_localization(summary: dict) -> list[str]:
    lines = [
        "### 3.4 表4：五数据集各组定位命中与IoU（分母=该数据集全部编辑图）",
        "",
        "| 数据集 | 组 | 编辑n | 专家原始热图命中(TruFor/PIM/任一；B/C仅自身) | Agent已调专家热图命中 | Agent输出区域定位命中 | 最终Tampered+定位正确 | 全部编辑bbox/pixel IoU (n=编辑n) | 非空区域bbox/pixel IoU (n) | 最终Tampered子集bbox/pixel IoU (n) |",
        "|---|---|---:|---|---:|---:|---:|---|---|---|",
    ]
    for ds, d in summary["per_dataset"].items():
        loc = d["localization"]
        ed_n = loc.get("edited_n", 0)
        for g in ("B_trufor", "C_pim", "D_fixed_dual", "E_fixed_triple",
                  "G_auto_deep"):
            if ed_n == 0:
                lines.append(
                    f"| {ds} | {GROUP_LABELS[g]} | 0 | N/A | N/A | N/A | N/A | N/A | N/A | N/A |")
                continue
            gi = (loc.get("groups") or {}).get(g) or {}
            er = gi.get("expert_raw_heatmap") or {}
            if g == "B_trufor":
                raw_hit = f"TruFor={er.get('trufor_hits',0)}/{ed_n} (PIM/任一 N/A)"
            elif g == "C_pim":
                raw_hit = f"PIM={er.get('pim_hits',0)}/{ed_n} (TruFor/任一 N/A)"
            else:
                raw_hit = f"{er.get('trufor_hits', 0)}/{er.get('pim_hits', 0)}/{er.get('union_hits', 0)} (n={ed_n})"
            called = gi.get("called_expert_heatmap")
            if isinstance(called, dict) and "hits" in called:
                called_s = _frac(called["hits"], called["denominator"])
            else:
                called_s = "N/A"
            af = gi.get("agent_final_output_region_hit")
            af_s = (_frac(af["hits"], af["denominator"])
                    if isinstance(af, dict) and "hits" in af else "N/A")
            ft = gi.get("final_tampered_and_localization_correct")
            ft_s = (_frac(ft["hits"], ft["denominator"])
                    if isinstance(ft, dict) and "hits" in ft else "N/A")
            allb = gi.get("all_edited_iou_bbox") or {}
            allm = gi.get("all_edited_iou_mask") or {}
            iou_all = f"{_f(allb.get('mean'))}/{_f(allm.get('mean'))} (n={ed_n})"
            nb = gi.get("nonempty_region_iou_bbox") or {}
            nm = gi.get("nonempty_region_iou_mask") or {}
            nn = gi.get("nonempty_region_n", 0)
            iou_non = f"{_f(nb.get('mean'))}/{_f(nm.get('mean'))} (n={nn})" if nn else "N/A (n=0)"
            if g in ("D_fixed_dual", "E_fixed_triple", "G_auto_deep"):
                fb = gi.get("final_tampered_subset_iou_bbox") or {}
                fm = gi.get("final_tampered_subset_iou_mask") or {}
                fs = gi.get("final_tampered_subset_n", 0)
                iou_fin = f"{_f(fb.get('mean'))}/{_f(fm.get('mean'))} (n={fs})" if fs else "N/A (n=0)"
            else:
                iou_fin = "N/A"
            lines.append(
                f"| {ds} | {GROUP_LABELS[g]} | {ed_n} | {raw_hit} | {called_s} | "
                f"{af_s} | {ft_s} | {iou_all} | {iou_non} | {iou_fin} |")
    lines += ["", "注：GenImage/MNW无编辑图，全部局部定位/IoU为N/A；B/C experts/Agent 区分见4节；阈值bbox IoU>=0.1；missing/invalid region IoU=0；Uncertain保留候选计入Agent输出区域命中与全部/非空IoU，不计入最终Tampered+定位正确或最终Tampered子集。", ""]
    return lines


def _localization_global_lines(summary: dict) -> list[str]:
    loc = summary["localization"]["global"]
    ed_n = loc["edited_n"]
    lines = [
        "## 4. 统一定位评价（主分母=全部60张编辑图；阈值bbox IoU>=0.1）",
        "",
        "| 组 | 编辑n | 专家原始热图命中 TruFor/PIM/任一（B/C仅自身） | Agent实际调用专家热图命中 | Agent最终输出区域定位命中 | 最终Tampered+定位正确 | 全部编辑bbox/pixel IoU (zero-imputed,n=60) | 非空预测区域bbox/pixel IoU (n) | 最终Tampered子集bbox/pixel IoU (n) | Uncertain保留候选计数/命中 |",
        "|---|---:|---|---:|---:|---:|---|---|---|---|",
    ]
    for g in ("B_trufor", "C_pim", "D_fixed_dual", "E_fixed_triple",
              "G_auto_deep"):
        gi = loc["groups"][g]
        er = gi["expert_raw_heatmap"]
        if g == "B_trufor":
            raw = f"TruFor={er['trufor_hits']}/{ed_n} (单专家)"
        elif g == "C_pim":
            raw = f"PIM={er['pim_hits']}/{ed_n} (单专家)"
        else:
            raw = f"{er['trufor_hits']}/{er['pim_hits']}/{er['union_hits']} (n={ed_n})"
        called = gi.get("called_expert_heatmap")
        called_s = (_frac(called["hits"], called["denominator"])
                    if isinstance(called, dict) and "hits" in called else "N/A")
        af = gi.get("agent_final_output_region_hit")
        af_s = (_frac(af["hits"], af["denominator"])
                if isinstance(af, dict) and "hits" in af else "N/A")
        ft = gi.get("final_tampered_and_localization_correct")
        ft_s = (_frac(ft["hits"], ft["denominator"])
                if isinstance(ft, dict) and "hits" in ft else "N/A")
        allb, allm = gi["all_edited_iou_bbox"], gi["all_edited_iou_mask"]
        iou_all = f"{_f(allb['mean'])}/{_f(allm['mean'])} (n={ed_n})"
        nb, nm = gi["nonempty_region_iou_bbox"], gi["nonempty_region_iou_mask"]
        nn = gi["nonempty_region_n"]
        iou_non = f"{_f(nb['mean'])}/{_f(nm['mean'])} (n={nn})" if nn else "N/A (n=0)"
        if g in ("D_fixed_dual", "E_fixed_triple", "G_auto_deep"):
            fb, fm = gi["final_tampered_subset_iou_bbox"], gi["final_tampered_subset_iou_mask"]
            fs = gi["final_tampered_subset_n"]
            iou_fin = f"{_f(fb['mean'])}/{_f(fm['mean'])} (n={fs})" if fs else "N/A (n=0)"
        else:
            iou_fin = "N/A（B/C无正式局部Tampered裁决）"
        if g in ("D_fixed_dual", "E_fixed_triple", "G_auto_deep"):
            unc = f"{gi.get('uncertain_with_retained_regions',0)}/{gi.get('uncertain_retained_region_hits',0)}"
        else:
            unc = "N/A"
        lines.append(
            f"| {GROUP_LABELS[g]} | {ed_n} | {raw} | {called_s} | {af_s} | {ft_s} | "
            f"{iou_all} | {iou_non} | {iou_fin} | {unc} |")
    lines += ["", "定位口径说明：",
              "- pixel IoU 即 mask IoU：预测 bbox 栅格化为像素掩码后与真值 mask 的 IoU；与bbox IoU并列报告。",
              "- 主分母固定为全部60张编辑图；没有有效预测区域（空区域、map<0.5或无效裁决）时bbox/pixel IoU计0。",
              "- 专家原始热图命中：TruFor/PIM map>=0.5 候选框bbox与真值mask bbox IoU>=0.1（B/C为其单专家，D/E/G同时列TruFor/PIM/任一，均为原始专家测量，不要求被Agent调用）。",
              "- Agent实际调用专家热图命中：仅当该样本实际执行的专家序列含对应专家且该专家热图命中。B/C为单专家基线列其自身命中；Agent最终输出区域定位命中/最终Tampered+定位正确仅D/E/G适用，B/C为N/A。",
              "- 全部编辑IoU使用全60编辑图zero-imputed均值（B/C map候选或D/E/G有效suspicious_regions；缺失/无效=0）；非空预测区域IoU只在该组有效非空预测区域子集统计并标n；最终Tampered子集IoU仅D/E/G有效最终Tampered子集，B的图级异常分数>=0.5子集另在2.2表列示，C无正式Tampered子集（N/A）。",
              "- B/C专家原始命中与定位统计属于单专家异常图能力，不是MLLM最终裁决；C map>=0.5只称“存在高响应区域”。",
              "- Uncertain保留候选框：G等有效Uncertain带suspicious_regions时，计入Agent最终输出区域定位命中、全部编辑IoU、非空预测区域IoU；但不计入最终Tampered子集、最终Tampered+定位正确及最终Tampered决策。G中另1例有效Not tampered输出仍保留可疑候选且区域命中（`eb_gen_018_letter_style_real__edited`, 真值编辑图），同样计入Agent输出区域命中/全部与非空IoU，但不计入最终Tampered+定位正确；这解释G Agent输出区域命中31/60 vs 最终Tampered+定位正确30/60；该例Uncertain保留候选1例未命中（区域IoU<0.1）。",
              "- 无效裁决（协议校验失败/无可解析/运行失败）的原始输出保留在records/traces中的raw字段，但不作为有效预测区域计入定位指标（IoU计0/命中False），并单列协议失败。",
              ""]
    return lines


def _autonomy_lines(summary: dict) -> list[str]:
    lines = [
        "## 5. Agent自主调用复核（基于控制器事件与trace，不只看上一条System消息）",
        "",
        "### 5.1 调用来源分类（请求数/实际执行数）",
        "",
        "| 组 | 模型自主首调 | 模型自主补测 | 控制器复核建议后模型自选 | 控制器明确纠错要求后动作 | 固定程序安排 | 无法可靠区分 | 请求总数 | 实际执行 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for g in AGENT_GROUPS:
        a = summary["autonomy"][g]
        o = a["call_events_by_origin"]
        def req_exec(k):
            x = o[k]
            return f"{x['requests']}/{x['executed']}"
        lines.append(
            f"| {GROUP_LABELS[g]} | {req_exec('model_autonomous_initial')} | "
            f"{req_exec('model_autonomous_followup')} | "
            f"{req_exec('controller_review_suggestion_model_chosen')} | "
            f"{req_exec('controller_explicit_correction_action')} | "
            f"{req_exec('fixed_program_arranged')} | "
            f"{req_exec('indeterminate')} | {a['call_outcome_totals']['requests']} | "
            f"{a['call_outcome_totals']['executed']} |")
    lines += ["", "### 5.2 调用请求与实际执行结果拆解", "",
              "| 组 | 请求总数 | 实际执行 | 重复请求/跳过 | 工具不可用 | 执行失败 | 协议/格式拒绝 | 复核只写拒绝调用 | 无法可靠区分 | malformed/未闭合协议轮 | 事件执行不匹配 |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for g in AGENT_GROUPS:
        a = summary["autonomy"][g]
        t = a["call_outcome_totals"]
        lines.append(
            f"| {GROUP_LABELS[g]} | {t['requests']} | {t['executed']} | "
            f"{t['duplicate_skipped']} | {t['unavailable']} | {t['failed']} | "
            f"{t['protocol_rejected']} | {t['refused_rewrite_only']} | "
            f"{t['indeterminate']} | {a['malformed_protocol_turn_count']} | "
            f"{len(a.get('event_execution_mismatches') or [])} |")
    lines += ["", "### 5.3 控制器复核/纠错来源细项（请求数/执行数）", "",
              "| 组 | 来源细项 | 请求 | 执行 | 重复跳过 |",
              "|---|---|---:|---:|---:|"]
    for g in AGENT_GROUPS:
        a = summary["autonomy"][g]
        for k, v in sorted((a.get("call_event_details") or {}).items()):
            origin, detail = k.split("|", 1)
            lines.append(f"| {GROUP_LABELS[g]} | {origin}:{detail} | "
                         f"{v['requests']} | {v['executed']} | {v.get('duplicate_skipped',0)} |")
    lines += ["", "### 5.4 首调分布、调用路径与PIM/LAST CHECK", "",
              "| 组 | 首调工具分布 | 执行调用总数/均次 | 单/双/三专家调用 | 一次调用判对 | PIM首调/总调用 | PIM主动复核/同区/独立 | PIM调用前后verdict/local变化 | LAST CHECK触发样本/检查/后追调/结论变化 |",
              "|---|---|---:|---|---:|---|---|---|---|"]
    for g in AGENT_GROUPS:
        a = summary["autonomy"][g]
        lines.append(
            f"| {GROUP_LABELS[g]} | {a['first_tool_counts']} | "
            f"{a['calls_total']}/{_f(a['calls_mean'],3)} | "
            f"{a['single_expert_call_samples']}/{a['double_expert_call_samples']}/{a['triple_expert_call_samples']} | "
            f"{a['one_call_correct']} | {a['pim_first_call_samples']}/{a['pim_total_calls']} | "
            f"{a['pim_proactive_review_samples']}/{a['pim_same_region_support_samples']}/{a['pim_independent_findings_samples']} | "
            f"{a['pim_pre_to_post_verdict_changes']}/{a['pim_pre_to_post_local_changes']} | "
            f"{a['last_check_triggered_samples']}/{a['last_check_triggers_total']}/{a['last_check_post_followups']}/{a['last_check_conclusion_changes']} |")
        for path, ps in a["call_path_distribution"].items():
            lines.append(
                f"| ↳ {path} | n={ps['samples']} 正确={ps['correct']} 准确={_f(ps['accuracy'],3)} "
                f"主动弃权={ps['active_abstain']} 协议失败={ps['protocol_failure']} "
                f"均值耗时={_f((ps['elapsed_s'] or {}).get('mean'),1)}s | | | | | | | | |")
    lines += ["",
              "- 分类规则：先按固定组 `forced_calls`（程序安排）标记；非固定调用根据该模型回合之前**自上一个gpt回合之后注入的全部用户/系统消息**及控制器元数据判断，而非仅看最后一条是否含 `[System:`。",
              "- `model_autonomous_initial`：模型首回合自行首调（无控制器复核/纠错事件）；`model_autonomous_followup`：普通证据/会话状态或证据提示后的自行补测；`controller_review_suggestion_model_chosen`：控制器发出复核/补测建议（LAST CHECK各类、局部证据复核提示、快判Real复核、结案前检查）后模型自主决定并选择工具；`controller_explicit_correction_action`：控制器协议/格式纠错明确要求输出合法动作后的动作（未指定具体专家）；`fixed_program_arranged`：D/E固定程序安排；`indeterminate`：规则无法可靠归属者单独标记。",
              "- 本轮控制器明确指定某一专家必须执行的调用事件数为 0（`controller_explicit_tool_required_events=0`）；固定组之外的所有实际执行调用均由模型选择工具，即使触发来自控制器复核建议或协议/格式纠错。",
              "- malformed/未闭合协议轮为离线Parser解析计数（含最终预算后未闭合输出轮；不等同于成本表原始protocol/format重试计数），不当作可执行调用请求；E的1次显式纠错后probe请求被重复检测跳过，记为重复请求/跳过，不计实际执行。",
              "- 判读：F自主快判首调200次全为模型自主选择（probe186/trufor12/pim2），自主补测3次，控制器复核建议后模型选择120次；G自主深判首调200、自主补测2次、控制器复核建议后模型选择214次、显式协议纠错后1次；D/E固定程序安排分别400/600次（E另有1次重复请求跳过）。重复请求合计1、工具不可用0、执行失败0、无法可靠区分0，事件序列与实际执行顺序逐样本核对一致。",
              ""]
    return lines


def _cost_lines(summary: dict) -> list[str]:
    lines = [
        "## 7. 工程与成本（沿用原始运行实测，未重新推理）",
        "",
        "| 组 | 模型轮次 mean/median/P95 | 输入/输出 token 均值(调查+合成) | 格式重试/截断/预算耗尽 | 标签一致性失败/证据检查失败 | 单专家实测或专家缓存读取 mean/median/P95(s) | 冷专家路径和 mean/median/P95(s) | 缓存调查 mean/median/P95(s) | 独立 synthesis mean/median/P95(s) | Agent缓存全流程 mean/median/P95(s) | 无缓存估算 mean/median/P95(s) | 峰值显存GB max/mean |",
        "|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    cost = summary["cost"]
    for g in EXP_GROUPS:
        x = cost[g]
        if x.get("status") != "ok":
            lines.append(f"| {GROUP_LABELS[g]} | — | — | — | — | — | — | — | — | — | — | — |")
            continue
        def st3(d):
            if not isinstance(d, dict) or d.get("status") == "N/A" or d.get("n", 0) == 0:
                return "—"
            return f"{_f(d.get('mean'),2)}/{_f(d.get('median'),2)}/{_f(d.get('p95'),2)}"
        if x.get("group_type") == "single_expert":
            lines.append(
                f"| {GROUP_LABELS[g]} | N/A | N/A | N/A | N/A | {st3(x['single_expert_inference_s'])} | — | N/A | N/A | N/A | {st3(x['estimated_no_cache_end_to_end_s'])} | N/A |")
        else:
            tok = x["tokens"]
            lines.append(
                f"| {GROUP_LABELS[g]} | {st3(x['model_turns'])} | "
                f"{_f(tok['total_input'].get('mean'),0)}/{_f(tok['total_generated'].get('mean'),0)} | "
                f"{x['format_retries']['total']}/{x['truncation']['total_calls']}/{x['budget_exhaustion']} | "
                f"{x['label_consistency_failures']}/{x['evidence_check_failures']} | "
                f"{st3(x['expert_inference_s'])} | {st3(x.get('cold_expert_estimate_s'))} | "
                f"{st3(x['cached_investigation_s'])} | {st3(x['synthesis_s'])} | "
                f"{st3(x['agent_full_cached_s'])} | {st3(x['estimated_no_cache_end_to_end_s'])} | "
                f"{_f(x.get('peak_vram_gb_max'),2)}/{_f(x.get('peak_vram_gb_mean'),2)} |")
    lines += ["",
              "- 实测/估算分列：A/B/C为fresh cache实际冷推理耗时；D/E/F/G专家缓存读取与冷专家路径和分列；Agent缓存全流程为真实墙钟，无缓存估算=缓存全流程实测-缓存专家读取+实际调用专家本轮冷推理耗时之和。",
              "- 单专家耗时含每批首样本冷加载尖峰（PROBE 4个约28s，其余中位0.22s）；均值/中位/P95分列。",
              "",
              "### 7.1 独立synthesis质量（D/E/G，完成分母）",
              "",
              "| 组 | 完成/失败/跳过(总200) | 冻结字段保持(完成) | 证据链保持(完成) | 证据引用准确率 | 术语/内部泄漏样本 | 语义问题样本 | 缺陷/警告 | 平均中文字符(完成) | 跳过原因 |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for g in ("D_fixed_dual", "E_fixed_triple", "G_auto_deep"):
        s = cost[g].get("synthesis") or {}
        if s.get("status") != "ok":
            lines.append(f"| {GROUP_LABELS[g]} | — | — | — | — | — | — | — | — | — |")
            continue
        completed = s.get("completed", 0)
        cf = s.get("completed_frozen_fields_preserved") or 0
        ce = s.get("completed_evidence_chain_preserved") or 0
        lines.append(
            f"| {GROUP_LABELS[g]} | {s['completed']}/{s['failed']}/{s['skipped_invalid_verdict']} | "
            f"{cf}/{completed} | {ce}/{completed} | {_f(s.get('evidence_citation_accuracy'),4)} | "
            f"{s['jargon_leakage_sample_count']} | {s['semantic_issue_sample_count']} | "
            f"{s['defect_total']}/{s['warning_total']} | {_f(s.get('avg_cjk_chars'),1)} | {s.get('skipped_reasons') or '—'} |")
    lines += ["",
              "- 运行时/记录失败：0；协议校验失败/无可解析裁决共3例均在E组（2 verdict_validation_failed + 1 no_parseable_conclusion），保留原始输出并计入总分母与协议失败统计，不计正确、不计主动弃权；独立synthesis跳过3例与这些无效裁决对应。",
              "- 原始运行工程计数（格式重试/截断/预算耗尽/标签一致性/证据检查/显存等）保持不变，仅统计口径修正；E的3例无效裁决在overall/local outcome与synthesis跳过分列。",
              ""]
    return lines


def _diff_lines(summary: dict, diff: dict) -> list[str]:
    lines = [
        "## 10. 修正前后（v1→v2）指标差异表",
        "",
        "旧版统计完整保留于 `legacy_v1_14142/`；原始 records、traces、专家测量均未改动，本轮仅离线重新统计。下表列出发生数值/语义变化的项（以及解释）。",
        "",
        "| 组 | 范围 | 指标 | v1旧值 | v2修正值 | 说明 |",
        "|---|---|---|---|---|---|",
    ]
    if not diff.get("available"):
        lines.append("| — | — | — | — | — | 旧版统计文件不可用 |")
        return lines + [""]
    for x in diff.get("rows_changed", []):
        lines.append(
            f"| {x['group']} | {x['scope']} | {x['metric']} | "
            f"{x['v1'] if x['v1'] is not None else 'N/A'} | "
            f"{x['v2'] if x['v2'] is not None else 'N/A'} | {x['note']} |")
    lines += ["",
              "**结构/语义修正（不改变原始数值但改变解释）**：",
              "- 修正无效裁决：E组 `genimage__Real__c1fd7045...`（Real/Tampered冲突）与 `eb_gen_057_ostrich__edited`（Real/Tampered冲突）由v1按原始标签计入总体/局部正确或错误，改为协议校验失败（不计正确/不计主动弃权）；`eb_gen_048_cat__original`（no_parseable_conclusion, Uncertain/None）由v1总体主动弃权/局部弃权改为协议校验失败。结果E总体正确154→153、主动弃权3→2、协议失败0→3、有效错误43→42；E局部TP44→43、FP39→38、主动弃权全部17→16、协议失败0→3、局部正确133→132；E定位/最终Tampered+定位正确40→39，相关IoU变化；其余六组正式裁决/局部计数原始数值不变（C PIM定位主口径按全60 zero-imputed重述为.5054/.4405）。",
              "- 报告结构修正：原report中“总/局”等列名与实际统计不一致，现拆为独立总体表/局部表/同时判对表/定位表；D/E/G总体表不再混放局部检出/FP。",
              "- PIM语义修正：原C PIM local_pred曾将 map>=0.5 写作Tampered/Not tampered并纳入局部检测/误报/F1；v2明确改名为“存在高响应区域”，C的正式局部裁决/F1/最终Tampered子集标为N/A，单列编辑高响应覆盖、未编辑比例、高响应面积、峰值与定位；数字同旧高响应统计，解释不再与正式篡改裁决混同。",
              "- TruFor拆分：B的图级异常分数>=0.5判定与map>=0.5异常图定位分表；B原有指标数值不变；map候选IoU全60zero-imputed（B无缺失仍同值），非空区域另列。",
              "- 定位主口径统一：全部60张编辑图为主分母，C全部编辑IoU由v1非空口径0.514/0.448改为全60 zero-imputed 0.5054/0.4405（B及D/G数值不变，E因无效裁决排除而变化）；非空区域IoU保留并标n。",
              "- 自主调用复核：旧版仅按上一条消息是否含System判定autonomous/feedback；v2按控制器事件/元数据细分为模型自主首调/补测、控制器复核建议后模型自选、控制器协议纠错后动作、固定程序安排、重复跳过/未执行/不可靠；旧版F feedback120与G feedback215中，F的120实为120次复核建议后自选，G的215=214次复核建议后自选+1次协议/格式显式纠错要求后动作（E另有1次同类请求因重复测量被跳过），不是“控制器强制指定工具”。",
              "- 结论影响：**原有核心结论不变**：D/F总体最高（161/153/160等修正后E153），E仍高召回伴随高假阳性（TP43/FP38、真图FP28、协议失败3），G弃权/耗时最高、局部弱于TruFor/PIM专家热图，PIM互补定位存在但净收益被假阳性/采纳抵消，主要瓶颈仍是证据采纳与最终裁决校准，F快判成本最低、深判相对快判成本收益不划算。仅E相关精确数值及配对检验/E-vs历史逐图计数微调、C PIM全编辑IoU主口径改为全60 zero-imputed（.5054/.4405）、以及Balanced Accuracy统一为“TPR/TNR均以对应真值全部样本为分母（弃权/协议失败/运行失败留分母）”：总体BA A .7625、D .8198→.8042、E .7500→.7437、F .8292→.8021、G .8224→.7417；局部BA B .7679、D .7405→.6976、E .7274→.6762、G .7357→.6036。PIM/TruFor/定位/自主统计语义/结构修正不改变核心定性结论；详见analysis.md§6。",
              ""]
    return lines


def _research_questions_lines(summary: dict, heading: str | None = "## 11. 研究问题回答（修正版 v2）") -> list[str]:
    m = summary["metrics"]
    def pt(g1, g2, metric):
        for t in summary["paired_tests"]:
            if t["metric"] == metric and t["comparison"] == f"{g1} vs {g2}":
                return t
        return None
    lines = [heading, ""] if heading else []
    a = m["A_probe"]["overall"]
    d = m["D_fixed_dual"]["overall"]
    e = m["E_fixed_triple"]["overall"]
    f = m["F_fast"]["overall"]
    g = m["G_auto_deep"]["overall"]
    lines += [
        "### Q1. Agent 能否提升单专家总体或局部能力？",
        f"- 总体：D {d['correct']}/{d['n']}（弃权{d['active_abstain']}、协议失败{d['protocol_failure']}、真图FP{d['real_false_positive']}） vs A {a['correct']}/{a['n']}；F {f['correct']}/{f['n']}（弃权{f['active_abstain']}、真图FP{f['real_false_positive']}）；E {e['correct']}/{e['n']}（弃权{e['active_abstain']}、协议失败{e['protocol_failure']}、真图FP{e['real_false_positive']}）；G {g['correct']}/{g['n']}（弃权{g['active_abstain']}、真图FP{g['real_false_positive']}）。A overall误报8、Fake检出75/120。",
        f"- 局部：D TP {m['D_fixed_dual']['local']['edited_detected']}/60、FP {m['D_fixed_dual']['local']['local_false_positive']}/140；E TP {m['E_fixed_triple']['local']['edited_detected']}/60、FP {m['E_fixed_triple']['local']['local_false_positive']}/140；G TP {m['G_auto_deep']['local']['edited_detected']}/60、FP {m['G_auto_deep']['local']['local_false_positive']}/140；B图级异常分数>=0.5 TP39/FP16、C高响应覆盖59/60/未编辑高响应121/140。",
        "- 结论：相对PROBE，D（+14，p=0.0288）与F（+13，p=0.0241）显著提升总体；E修正后+6不显著（p见第8节），G+3且弃权25。局部上Agent精确率/FP优于PIM高响应，但召回低于PIM/TruFor热图；Agent最终Tampered子集IoU高于单专家全编辑IoU，说明Agent判Tampered时定位更准但更保守。",
        "",
        "### Q2. 自主调用能否在保持/提升准确率的同时减少调用与耗时？",
        f"- F：自主首调{summary['autonomy']['F_fast']['call_events_by_origin']['model_autonomous_initial']['executed']}次、自主补测{summary['autonomy']['F_fast']['call_events_by_origin']['model_autonomous_followup']['executed']}次、复核建议后自选{summary['autonomy']['F_fast']['call_events_by_origin']['controller_review_suggestion_model_chosen']['executed']}次；实际执行{summary['autonomy']['F_fast']['calls_total']}（均{_f(summary['autonomy']['F_fast']['calls_mean'],3)}），缓存全流程均值{_f(summary['cost']['F_fast']['agent_full_cached_s']['mean'],1)}s，总体160/200。",
        f"- G：自主首调{summary['autonomy']['G_auto_deep']['call_events_by_origin']['model_autonomous_initial']['executed']}次、自主补测{summary['autonomy']['G_auto_deep']['call_events_by_origin']['model_autonomous_followup']['executed']}次、复核建议后自选{summary['autonomy']['G_auto_deep']['call_events_by_origin']['controller_review_suggestion_model_chosen']['executed']}次、协议纠错后动作{summary['autonomy']['G_auto_deep']['call_events_by_origin']['controller_explicit_correction_action']['executed']}次；实际执行{summary['autonomy']['G_auto_deep']['calls_total']}（均{_f(summary['autonomy']['G_auto_deep']['calls_mean'],3)}），均值{_f(summary['cost']['G_auto_deep']['agent_full_cached_s']['mean'],1)}s，总体150/200、弃权25。",
        "- 结论：F快判用更少调用/时间达到与D基本持平的总体（160 vs 161，配对p=1.0）；G自主深判调用比E少但LAST CHECK复核/后追调带来214次复核建议后自选调用，耗时高于E（110.4s vs 91.8s），未同时实现省调用与保准确。自主“省调用/省时”只在快判路径成立。",
        "",
        "### Q3. 第三专家PIM是否有互补价值？",
        "- 定位互补：TruFor/PIM专家原始热图在60编辑图上 both46、仅TruFor8、仅PIM3、并集57、共同漏检3；PIM高响应覆盖59/60、未编辑高响应121/140，峰值在未编辑接近饱和（均值0.813），不能当总体真伪分数。",
        f"- D vs E：总体161 vs {e['correct']}（协议失败{e['protocol_failure']}），局部TP34 vs {m['E_fixed_triple']['local']['edited_detected']}，局部FP12 vs {m['E_fixed_triple']['local']['local_false_positive']}，真图FP13 vs {e['real_false_positive']}；调用400 vs600，耗时57.8s vs91.8s。E的PIM同区采纳{summary['adoption']['E_fixed_triple']['pim_same_region_with_trufor'].get('final_tampered',0)}/{summary['adoption']['E_fixed_triple']['pim_same_region_with_trufor'].get('n',0)}、PIM独立发现{summary['autonomy']['E_fixed_triple'].get('pim_independent_findings_samples',0)}，未编辑高响应过滤Not tampered {summary['adoption']['E_fixed_triple']['unedited_expert_false_response_filtered'].get('filtered_to_not_tampered_n',0)}/{summary['adoption']['E_fixed_triple']['unedited_expert_false_response_filtered'].get('unedited_expert_has_high_n',0)}，仍局部FP{m['E_fixed_triple']['local']['local_false_positive']}/{m['E_fixed_triple']['local']['unedited_n']}。",
        "- 结论：PIM提供真实互补定位信息并把E局部召回从34提高到43（修正后），但局部FP12→38、真图FP13→28、总体161→153（非显著），净收益被假阳性和证据采纳校准抵消；PIM的价值需依赖更严格的采纳/排除规则，而非简单固定三专家调用。",
        "",
        "### Q4. 自主深判相对快判多花成本买到了什么？",
        f"- F 160/200、弃权16、耗时均值30.7s；G 150/200、弃权25、耗时110.4s（3.60x），多了局部Tampered/定位与独立synthesis；G局部TP33/60、FP11/140、编辑局部弃权14；F vs G配对本轮F净胜+10（p=0.121）。",
        "- 结论：当前深判额外成本未换回总体提升，且弃权从16升至25；换回的是局部能力、suspicious_regions与结构化报告/独立synthesis。若未来仅需总体真伪且重视成本，快判性价比更高；深判应先修证据采纳/结案校准而非继续加长调查。",
        "",
        "### Q5. 主要瓶颈：专家能力、工具选择、证据采纳还是最终裁决？",
        "- D/E/G编辑漏判（有效漏判，不含协议失败）：D 26 = 专家自身漏检3+未调用可命中0+已调用命中未采纳23；E 16 = 3+0+13（另协议失败编辑1）；G 27 = 3+0+24。专家自身仅漏检3/60、未调用可命中0；漏判主体是已调用专家命中但最终未采纳。",
        "- E证实行采样/假阳性仍是问题：E未编辑高响应仍局部FP38/140、真图FP28/80；G高弃权25/200、局部弃权14/60且同区PIM样本0/11最终Tampered；说明最终裁决的证据权衡/拒答校准是主要瓶颈。",
        "",
        "### Q6. SFT重点建议",
        "- 优先训练“已调用专家命中但最终未判Tampered/局部Uncertain”的证据采纳与结案校准；区分同区强可靠性TruFor、PIM高响应与自然结构/水印反例，降低未编辑图假阳性。",
        "- 校准主动性/弃权阈值：G过保守（25/200弃权/25.5%局部弃权）而E过激进（真图FP28/80、局部FP38/140）；SFT目标应是保持高召回的同时减少FP并缩小过度弃权。",
        "- 对LAST CHECK/协议纠错触发的追调与报告层：保留既有独立synthesis与一致性约束，同时优化工具选择效率；快判保持低成本高确定准确率；200张不入训练集，SFT前先评审本轮基线。",
        "",
    ]
    return lines


def _analysis_md(summary: dict, diff: dict) -> str:
    m = summary["metrics"]
    lines = [
        "# §14.142 七组横向评测分析（统计修正版 v2.1 · BA统一口径）",
        "",
        f"- 生成时间：{summary['generated_at']}；范围 batch 1..{summary['through_batch']}，scope {summary['n_scope']} 张；统计版本 `{summary['stats_version']}`；原始records/traces/专家测量未改、无重新推理。",
        "- 旧版统计保留：`legacy_v1_14142/`（含v1 summary/report/analysis/cases/per_image/PROGRESS与旧脚本副本）。",
        "",
        "## 1. 本轮统计修正口径",
        "- 决策结果按总分母200拆分：correct（正确）/error（有效错误）/active_abstain（仅有效Uncertain主动弃权）/protocol_failure（verdict_validation_failed、no_parseable_conclusion、无效标签）/runtime_failure（记录缺失或运行失败）；无效裁决保留原始输出、不扣出分母、不计正确、不计主动弃权。",
        "- 总体P/R/F1与局部P/R/F1的TP/FP/FN/TN、实际分子分母均记录于summary各metric的prf_inputs；**Balanced Accuracy统一口径**：TPR（正类召回）与TNR（负类召回）均以对应真值的全部样本为分母，弃权/协议失败/运行失败保留在分母中——总体TPR=TP/全部Fake(120)、TNR=真图正确/全部Real(80)；局部TPR=TP/全部编辑(60)、TNR=有效Not tampered/全部未编辑(140)；precision分母仍为有效预测正例(TP+FP)，F1由precision/recall按标准式获得。",
        "- PROBE保留图级score>=0.5总体真假评测；另以 whole_image_generation=AI-generated(80) vs Real(120) 计算整图AI生成来源检测，不把两类编辑/生成子类混同。",
        "- TruFor分开图级异常分数>=0.5判定（对local_manipulation真值）与异常图map>=0.5定位/响应；PIM无原生图级分数，map>=0.5统一称“存在高响应区域”，仅作高响应覆盖/未编辑比例/面积/峰值/定位，不称Tampered裁决；C的正式局部F1与最终Tampered子集N/A。",
        "- 定位主分母=全部60张编辑图，缺失/无效预测区域IoU=0；bbox IoU>=0.1命中；专家原始热图命中、Agent实际调用专家热图命中、Agent最终输出区域命中、最终Tampered+定位正确、全部编辑IoU、非空区域IoU、最终Tampered子集IoU分列。Uncertain保留候选框计入Agent输出区域命中/全部及非空IoU，不计入最终Tampered子集或最终Tampered+定位正确。",
        "- 自主调用按控制器事件+trace全量重分类（非仅上一条System消息）：模型自主首调、模型自主补测、控制器复核建议后模型自选、控制器协议/格式纠错后要求的动作（未指定专家）、固定程序安排、重复请求/跳过/不可用/失败/协议拒绝与实际执行；无法可靠区分单列（本轮0）。",
        "",
        "## 2. 修正后的七组结果要点",
    ]
    for g in EXP_GROUPS:
        o = m[g]["overall"]
        l = m[g]["local"]
        if o.get("status") == "ok":
            lines.append(
                f"- **{GROUP_LABELS[g]} 总体**：正确 {o['correct']}/200（错误{o['error']}、主动弃权{o['active_abstain']}、协议失败{o['protocol_failure']}、运行失败{o['runtime_failure']}）；真图FP {o['real_false_positive']}/{o['real_n']}；Fake检出 {o['fake_detected']}/{o['fake_n']}；P/R/F1 {_f(o['precision'],3)}/{_f(o['recall'],3)}/{_f(o['f1'],3)}；BA {_f(o['balanced_accuracy'],3)}；确定准确率/覆盖率 {_f(o['determined_accuracy'],3)}/{_f(o['coverage'],3)}。")
        if l.get("status") == "ok":
            lines.append(
                f"- **{GROUP_LABELS[g]} 局部**（{l['decision_kind_label']}）：TP {l['edited_detected']}/{l['edited_n']}、未编辑FP {l['local_false_positive']}/{l['unedited_n']}、未编辑Not tampered {l['unedited_local_correct']}/{l['unedited_n']}、编辑主动弃权 {l['local_abstain_edited']}、协议失败/全部 {l['protocol_failure']}/200；P/R/F1 {_f(l['precision'],3)}/{_f(l['recall'],3)}/{_f(l['f1'],3)}；正确/错误/主动弃权/协议失败 = {l['correct']}/{l['error']}/{l['active_abstain']}/{l['protocol_failure']}。")
    lines += [
        "- **A PROBE整图AI生成来源检测**：" +
        f"TP {m['A_probe']['overall']['whole_image_source']['tp']}/80 AI-generated，FP {m['A_probe']['overall']['whole_image_source']['fp']}/120 Real，准确率 {_f(m['A_probe']['overall']['whole_image_source']['accuracy'],3)}，P/R/F1 {_f(m['A_probe']['overall']['whole_image_source']['precision'],3)}/{_f(m['A_probe']['overall']['whole_image_source']['recall'],3)}/{_f(m['A_probe']['overall']['whole_image_source']['f1'],3)}，AUROC/AP {_f(m['A_probe']['overall']['whole_image_source']['auroc_ai_generated'],4)}/{_f(m['A_probe']['overall']['whole_image_source']['ap_ai_generated'],4)}。",
        f"- **C PIM存在高响应区域**：编辑图高响应覆盖 {summary['pim_high_response']['global']['high_response_edited_n']}/60，未编辑高响应比例 {summary['pim_high_response']['global']['high_response_unedited_n']}/140，编辑/未编辑高响应面积均值 {_f(summary['pim_high_response']['global']['high_response_area_fraction_edited']['mean'],4)}/{_f(summary['pim_high_response']['global']['high_response_area_fraction_unedited']['mean'],4)}，峰值均值 {_f(summary['pim_high_response']['global']['peak_edited']['mean'],3)}/{_f(summary['pim_high_response']['global']['peak_unedited']['mean'],3)}，定位命中 {summary['pim_high_response']['global']['localization_hit_edited']}/60；不作正式篡改裁决。",
        f"- **定位（主分母60）**：B专家热图命中54/60；C PIM热图49/60；D专家原始57/已调54/Agent区域33/最终Tampered+定位33；E专家57/已调57/Agent区域39/最终Tampered+定位39；G专家57/已调54/Agent区域31/最终Tampered+定位30。全部编辑IoU B .5037/.4445、C .5054/.4405、D .3861/.3447、E .4880/.4336、G .3833/.3446；最终Tampered子集IoU B/C N/A、D .6814/.6082、E .6809/.6050、G .6717/.6039。",
        "- **单专家对照**：PROBE总体147/200（Fake75/120、真图FP8/80、AUROC .8142），整图AI生成来源检测单列；TruFor图级异常分数判定TP39/FP16/FN21/TN124（正确163/200），异常图定位命中54/60；PIM高响应覆盖59/60、未编辑121/140、定位49/60，无总体裁决。",
        "",
        "## 3. 五数据集对照",
        "- 独立总体表见 `report.md` §3.1（每项分子/分母、N/A）、局部表§3.2、同时判对表§3.3、定位表§3.4。",
    ]
    for ds, d in summary["per_dataset"].items():
        tc = d["truth_counts"]
        o_d = d["overall"]["D_fixed_dual"]["correct"]
        o_e = d["overall"]["E_fixed_triple"]["correct"]
        o_f = d["overall"]["F_fast"]["correct"]
        o_g = d["overall"]["G_auto_deep"]["correct"]
        lines.append(f"- {ds}（n={d['n']}；{tc['label']}；{tc['truth_local']}）：总体正确 D {o_d}/40、E {o_e}/40、F {o_f}/40、G {o_g}/40；编辑局部D/E/G检出 {d['local']['D_fixed_dual']['edited_detected']}/{d['local']['D_fixed_dual']['edited_n']}、{d['local']['E_fixed_triple']['edited_detected']}/{d['local']['E_fixed_triple']['edited_n']}、{d['local']['G_auto_deep']['edited_detected']}/{d['local']['G_auto_deep']['edited_n']}；未编辑局部FP {d['local']['D_fixed_dual']['local_false_positive']}/{d['local']['D_fixed_dual']['unedited_n']}、{d['local']['E_fixed_triple']['local_false_positive']}/{d['local']['E_fixed_triple']['unedited_n']}、{d['local']['G_auto_deep']['local_false_positive']}/{d['local']['G_auto_deep']['unedited_n']}。")
    lines += ["", "## 4. 研究问题回答与结论", ""]
    lines += _research_questions_lines(summary, heading=None)
    lines += ["## 5. 与§14.112历史对照", ""]
    hc = summary["historical_comparison"]
    if hc.get("available"):
        for ng, info in hc["paired_changes"].items():
            c = info["counts"]
            lines.append(
                f"- {ng} ↔ {info['historical_arm']}（n={info['n']}）："
                f"总体新挽回 {c.get('overall_new_correct',0)}/新丢失 {c.get('overall_lost_correct',0)}、"
                f"新真图FP {c.get('new_real_fp',0)}/移除 {c.get('removed_real_fp',0)}、"
                f"新主动弃权 {c.get('new_abstain',0)}/移除 {c.get('removed_abstain',0)}、"
                f"新协议失败 {c.get('new_overall_protocol_failure',0)}；"
                f"局部新挽回 {c.get('local_new_correct',0)}/丢失 {c.get('local_lost_correct',0)}、"
                f"新局部FP {c.get('local_new_fp',0)}/移除 {c.get('local_removed_fp',0)}、"
                f"新局部协议失败 {c.get('new_local_protocol_failure',0)}。")
        cfg = hc["config_differences"]
        lines.append(f"- 历史配置/提示/证据路径/口径差异：base {cfg['historical_base_commit'][:8]} vs {cfg['new_base_commit'][:8]}；GPU {cfg['historical_gpu']} vs {cfg['new_gpu']}；fast prompt {cfg['historical_fast_prompt']['chars']} vs 当前; deep prompt {cfg['historical_deep_prompt']['chars']}/1024 vs {cfg['new_formal_deep_prompt_3tool']['chars']}/2048 + 独立synthesis；{cfg['historical_metric_differences']}。")
    lines += ["", "## 6. 修正前后差异与结论影响", ""]
    if diff.get("available"):
        lines.append(f"- v1→v2共 {diff['changed_count']} 项数值差异，完整表见 `report.md` §10 与 `v1_v2_diff.md`/`v1_v2_diff.json`。")
        for x in diff["rows_changed"]:
            lines.append(f"  - {x['group']} {x['scope']}.{x['metric']}: {x['v1']} → {x['v2']}（{x['note']}）")
    lines += ["- **结论是否改变**：核心结论不变——D/F总体最高；E高召回但高假阳性且新增协议校验失败计数；G弃权/耗时最高；PIM互补存在但净收益被假阳性/采纳抵消；主要瓶颈为证据采纳与裁决校准；快判成本最低、深判相对快判成本收益不划算。E总体正确154→153、主动弃权3→2、协议失败0→3、错误43→42；E局部TP44→43、FP39→38、局部正确133→132、协议失败0→3；BA统一为全部真值分母后，总体BA A .7625、D .8042、E .7437、F .8021、G .7417，局部BA B .7679、D .6976、E .6762、G .6036（较v1变化见v1_v2_diff）；其余六组正式裁决/局部计数原始数值不变（C PIM定位主口径按全60 zero-imputed重述为.5054/.4405），PIM/TruFor/定位/自主统计的语义与表格结构修正不改变核心实验结论。",
        "", "## 7. 交付与文件索引", "",
        "- `summary.json`（v2 corrected）、`per_image.csv/json`（修正后逐图结果+raw字段+outcome）、`report.md`、`analysis.md`、`cases.md`、`v1_v2_diff.md/json`；旧版：`legacy_v1_14142/`。",
        "- 脚本：`scripts/analyze_base200_14142.py`（修正版v2）；旧版脚本保留 `scripts/analyze_base200_14142_v1.py` 与 `legacy_v1_14142/analyze_base200_14142_v1.py`。",
        ""]
    return "\n".join(lines) + "\n"


def _cases_md(rows: list[dict], summary: dict) -> str:
    lines = [
        "# §14.142 典型与逐图案例（统计修正版 v2）",
        "",
        f"- 生成时间：{summary['generated_at']}；原始 records/traces 未改，旧版对照见 `legacy_v1_14142/cases.md`。",
        "- 本文件逐图说明协议失败/无效裁决、历史对照新挽回/丢失/FP、未采纳证据、定位与单专家FP/漏检、逐图弃权/错误/局部漏报清单。",
        "",
        "## 1. 无效裁决 / 协议校验失败 / 运行失败明细",
        "",
        "| 组 | 样本ID | 数据集 | 真值(总体/局部) | 原始verdict/local（保留） | 协议失败原因 | 详情 | v1处理→v2处理 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    audit = summary["outcome_audit"]
    for d in audit.get("protocol_failure_details", []):
        det = d.get("detail") or {}
        vv = det.get("verdict_validation") or {}
        reason = d.get("reason")
        detail_txt = ""
        if vv.get("all_checks"):
            detail_txt = "; ".join(
                f"turn={c.get('turn')}:{c.get('status')}:{c.get('reason')}({c.get('candidate_verdict')}/{c.get('candidate_local')})"
                for c in vv["all_checks"])
        elif vv.get("failed_checks"):
            detail_txt = "; ".join(
                f"turn={c.get('turn')}:{c.get('reason')}({c.get('candidate_verdict')}/{c.get('candidate_local')})"
                for c in vv["failed_checks"])
        elif det.get("verdict_status"):
            detail_txt = f"verdict_status={det.get('verdict_status')}"
        if d["sample_id"] == "genimage__Real__c1fd7045-df08-401c-826d-0d3705a2bec6__q95":
            v1_to_v2 = "v1: 总体Real计正确、局部Tampered计局部FP；v2: 总体+局部均protocol_failure，不计正确/错误/主动弃权"
        elif d["sample_id"] == "eb_gen_057_ostrich__edited":
            v1_to_v2 = "v1: 局部Tampered+定位命中计正确；v2: 总体+局部protocol_failure，不计局部TP/定位命中/最终Tampered"
        else:
            v1_to_v2 = "v1: 总体Uncertain/局部None计主动弃权；v2: protocol_failure(no_parseable_conclusion)，不计主动弃权/正确"
        lines.append(
            f"| {d['group']} | `{d['sample_id']}` | {d['dataset']} | "
            f"{d['truth']}/{d['truth_local']} | {d.get('raw_verdict')}/{d.get('raw_local')} | "
            f"{reason} | {detail_txt or '—'} | {v1_to_v2} |")
    lines += ["", "注：无效裁决的原始模型输出完整保留在原始 records/traces 中（未改写）；运行失败记录数0。", ""]
    # historical paired items
    lines += ["## 2. 与§14.112历史同映射臂逐图得失（修正后）", ""]
    hc = summary.get("historical_comparison") or {}
    for ng, info in (hc.get("paired_changes") or {}).items():
        counts = info.get("counts") or {}
        lines += [f"### {GROUP_LABELS[ng]} ↔ 历史 {info.get('historical_arm')}", "",
                  f"- 总体新挽回{counts.get('overall_new_correct',0)}/新丢失{counts.get('overall_lost_correct',0)}；"
                  f"新真图FP{counts.get('new_real_fp',0)}/移除{counts.get('removed_real_fp',0)}；"
                  f"新主动弃权{counts.get('new_abstain',0)}/移除{counts.get('removed_abstain',0)}；"
                  f"新总体协议失败{counts.get('new_overall_protocol_failure',0)}；"
                  f"局部新挽回{counts.get('local_new_correct',0)}/丢失{counts.get('local_lost_correct',0)}；"
                  f"新局部FP{counts.get('local_new_fp',0)}/移除{counts.get('local_removed_fp',0)}；"
                  f"新局部协议失败{counts.get('new_local_protocol_failure',0)}。", ""]
        interesting = []
        for it in info.get("items") or []:
            if (it["new_correct"] != it["hist_correct"]
                    or it.get("new_local_tampered") != it.get("hist_local_tampered")
                    or it.get("new_real_fp") != it.get("hist_real_fp")
                    or it.get("new_abstain") != it.get("hist_abstain")
                    or it.get("new_protocol_failure")
                    or it.get("new_local_outcome") == "protocol_failure"):
                interesting.append(it)
        for it in interesting[:80]:
            lines.append(
                f"- `{it['sample_id']}` [{it['dataset']}] truth={it['truth']}/{it['truth_local']}: "
                f"新={it['new_verdict']}/{it['new_local']}（outcome={it['new_overall_outcome']}/{it['new_local_outcome']}） "
                f"历史={it['hist_verdict']}/{it['hist_local']}")
        if len(interesting) > 80:
            lines.append(f"- …其余{len(interesting)-80}条见per_image.json")
        lines.append("")
    # E changed cases v1->v2
    lines += ["## 3. 本次修正直接影响样本（v1→v2）", ""]
    for sid in (
            "genimage__Real__c1fd7045-df08-401c-826d-0d3705a2bec6__q95",
            "eb_gen_057_ostrich__edited",
            "eb_gen_048_cat__original"):
        r = next((x for x in rows if x["sample_id"] == sid), None)
        if not r:
            continue
        e = r["groups"].get("E_fixed_triple") or {}
        lines.append(
            f"- `{sid}` [{r['dataset']}] truth={r['truth']}/{r['truth_local']}；"
            f"raw verdict/local={e.get('raw_verdict')}/{e.get('raw_local')}；"
            f"v2 overall/local outcome={e.get('overall_outcome')}/{e.get('local_outcome')} "
            f"reason={e.get('overall_failure_reason')}/{e.get('local_failure_reason')}；"
            f"raw suspicious_regions={len(e.get('suspicious_regions') or [])}，"
            f"raw_region_hit={e.get('raw_region_hit')} raw_iou={_f(e.get('raw_region_iou_bbox'))}/{_f(e.get('raw_region_iou_mask'))}")
    lines += ["", "## 4. 证据采纳、专家互补与定位案例", ""]
    for r in rows:
        if r["truth_local"] != "Tampered":
            continue
        ex = r["expert"]
        if not ex.get("expert_any_map_hit"):
            continue
        for g in ("D_fixed_dual", "E_fixed_triple", "G_auto_deep"):
            e = r["groups"].get(g) or {}
            if e.get("local_outcome") in ("error", "active_abstain"):
                lines.append(
                    f"- 专家命中但{g}最终非Tampered（{e.get('local_outcome')}）：`{r['sample_id']}` "
                    f"[{r['dataset']}] 专家hit(TruFor={ex.get('trufor_map_hit')},PIM={ex.get('pim_map_hit')}) "
                    f"Agent={e.get('local_pred')} 调用={e.get('executed_order')}")
    lines += ["", "### 定位命中/失败（全部60编辑图口径）", ""]
    for g in ("B_trufor", "C_pim", "D_fixed_dual", "E_fixed_triple", "G_auto_deep"):
        edited = [r for r in rows if r["truth_local"] == "Tampered"]
        hits = [r["sample_id"] for r in edited
                if r["expert"].get("expert_any_map_hit")]
        misses = [r["sample_id"] for r in edited
                  if not r["expert"].get("expert_any_map_hit")]
        lines.append(f"- {g} 专家原始热图命中 {len(hits)}/60；共同漏检 {len(misses)}/60："
                     + ("，".join(misses) if misses else "无"))
        if g in ("D_fixed_dual", "E_fixed_triple", "G_auto_deep"):
            ag_hit = [r["sample_id"] for r in edited
                      if (r["groups"].get(g) or {}).get("valid_output")
                      and (r["groups"].get(g) or {}).get("region_hit")]
            ft = [r["sample_id"] for r in edited
                  if _local_bucket(r["groups"].get(g) or {}, g) == "Tampered"
                  and (r["groups"].get(g) or {}).get("region_hit")]
            unc = [r["sample_id"] for r in edited
                   if _local_bucket(r["groups"].get(g) or {}, g) == "Uncertain"
                   and (r["groups"].get(g) or {}).get("suspicious_region_count", 0) > 0]
            lines.append(f"- {g} Agent输出区域命中 {len(ag_hit)}/60、最终Tampered+定位正确 {len(ft)}/60；Uncertain保留候选 {len(unc)} 例：{unc or '无'}")
            lines.append(f"  - Agent区域命中样本：{', '.join(ag_hit[:80])}")
    lines += ["", "## 5. 逐图错误、弃权、协议失败、FP/漏检清单（修正后）", ""]
    for g in OVERALL_GROUPS:
        rows_g = []
        for r in rows:
            e = r["groups"].get(g) or {}
            oc = e.get("overall_outcome")
            if oc in ("error", "active_abstain", "protocol_failure",
                      "runtime_failure"):
                rows_g.append((oc, r["sample_id"], r["truth"], r["dataset"],
                               e.get("raw_verdict")))
        for oc in OUTCOME_KEYS:
            items = [x for x in rows_g if x[0] == oc]
            if items:
                lines.append(
                    f"- {GROUP_LABELS[g]} 总体{OUTCOME_LABELS[oc]}（{len(items)}）："
                    + "，".join(f"{x[1]}[{x[3]}|truth={x[2]}|raw={x[4]}]" for x in items[:80])
                    + (" …" if len(items) > 80 else ""))
    for g in LOCAL_DECISION_GROUPS:
        for oc in ("error", "active_abstain", "protocol_failure",
                   "runtime_failure"):
            items = []
            for r in rows:
                e = r["groups"].get(g) or {}
                if e.get("local_outcome") == oc:
                    items.append((r, e))
            if not items:
                continue
            if oc == "error":
                fp = [r["sample_id"] for r, e in items
                      if r["truth_local"] != "Tampered"]
                fn = [r["sample_id"] for r, e in items
                      if r["truth_local"] == "Tampered"]
                lines.append(
                    f"- {GROUP_LABELS[g]} 局部有效错误（{len(items)}）：未编辑局部FP={len(fp)}（"
                    + "，".join(fp[:60]) + "）；编辑Not tampered漏判=" + str(len(fn))
                    + "（" + "，".join(fn[:60]) + "）")
            else:
                lines.append(
                    f"- {GROUP_LABELS[g]} 局部{OUTCOME_LABELS[oc]}（{len(items)}）："
                    + "，".join(r["sample_id"] for r, _ in items[:80])
                    + (" …" if len(items) > 80 else ""))
    lines += ["", "## 6. 单专家分数与PIM高响应案例", ""]
    a_fp = [r["sample_id"] for r in rows
            if r["truth"] == "Real"
            and (r["groups"].get("A_probe") or {}).get("overall_pred") == "Fake"]
    a_fn = [r["sample_id"] for r in rows
            if r["truth"] == "Fake"
            and (r["groups"].get("A_probe") or {}).get("overall_pred") == "Real"]
    a_proto = [r["sample_id"] for r in rows
               if (r["groups"].get("A_probe") or {}).get("overall_outcome") != "correct"
               and (r["groups"].get("A_probe") or {}).get("overall_outcome") != "error"]
    lines.append(f"- PROBE 总体真图FP（{len(a_fp)}）：" + "，".join(a_fp))
    lines.append(f"- PROBE 总体Fake漏检（{len(a_fn)}）：" + "，".join(a_fn))
    lines.append(f"- PROBE 总体非正确/非有效错误（协议/运行，{len(a_proto)}）：" + ("，".join(a_proto) or "无"))
    missed = [r["sample_id"] for r in rows
              if r["truth_local"] == "Tampered"
              and not r["expert"].get("expert_any_map_hit")]
    lines.append(f"- TruFor/PIM专家均未定位命中的编辑图（{len(missed)}）：" + "，".join(missed))
    pim_edited_hi = [r["sample_id"] for r in rows
                     if r["truth_local"] == "Tampered"
                     and (r["groups"].get("C_pim") or {}).get("map_has_high")]
    pim_un_hi = [r["sample_id"] for r in rows
                 if r["truth_local"] != "Tampered"
                 and (r["groups"].get("C_pim") or {}).get("map_has_high")]
    lines.append(f"- PIM存在高响应区域：编辑 {len(pim_edited_hi)}/60，未编辑 {len(pim_un_hi)}/140（未编辑非正式裁定，仅高响应统计）。")
    lines.append("")
    return "\n".join(lines) + "\n"


def _diff_md(diff: dict) -> str:
    lines = ["# §14.142 统计修正前后差异（v1→v2）", "",
             "旧版：`legacy_v1_14142/summary.json` 与同目录旧报告；新版：根目录 v2 文件。仅离线重算，无重新推理。", "",
             "| 组 | 范围 | 指标 | v1旧值 | v2修正值 | 说明 |",
             "|---|---|---|---|---|---|"]
    if not diff.get("available"):
        lines.append("| — | — | — | — | — | 旧版统计不可用 |")
        return "\n".join(lines) + "\n"
    for x in diff.get("rows_changed", []):
        lines.append(
            f"| {x['group']} | {x['scope']} | {x['metric']} | "
            f"{x['v1'] if x['v1'] is not None else 'N/A'} | "
            f"{x['v2'] if x['v2'] is not None else 'N/A'} | {x['note']} |")
    lines += ["", "完整变动（含未变化项）见 `v1_v2_diff.json` `rows_all`。结构/语义修正与结论影响见 `report.md` §10 与 `analysis.md` §6。"]
    return "\n".join(lines) + "\n"


def _write_progress_v2(exp_dir: Path, summary: dict) -> None:
    lines = [
        "# §14.142 200图七组横向评测进度（统计修正版 v2）",
        f"- 最后更新：{summary['generated_at']}",
        f"- 范围：batch 1..{summary['through_batch']}，n={summary['n_scope']}/200；统计版本：`{summary['stats_version']}`",
        "- 状态：原始200图七组运行已完成（0 runtime failures）；本轮仅离线重算统计，旧版统计保留 `legacy_v1_14142/`。",
        "",
        "| 组 | 总体正确 | 总体错误 | 主动弃权 | 协议失败 | 运行失败 | 局部TP/60 | 局部FP/140 | 局部协议失败 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for g in EXP_GROUPS:
        o = summary["metrics"][g]["overall"]
        l = summary["metrics"][g]["local"]
        lines.append(
            f"| {GROUP_LABELS[g]} | "
            f"{o.get('correct','N/A') if o.get('status')=='ok' else 'N/A'} | "
            f"{o.get('error','N/A') if o.get('status')=='ok' else 'N/A'} | "
            f"{o.get('active_abstain','N/A') if o.get('status')=='ok' else 'N/A'} | "
            f"{o.get('protocol_failure','N/A') if o.get('status')=='ok' else 'N/A'} | "
            f"{o.get('runtime_failure','N/A') if o.get('status')=='ok' else 'N/A'} | "
            f"{l.get('edited_detected','N/A') if l.get('status')=='ok' else 'N/A'} | "
            f"{l.get('local_false_positive','N/A') if l.get('status')=='ok' else 'N/A'} | "
            f"{l.get('protocol_failure','N/A') if l.get('status')=='ok' else 'N/A'} |")
    lines += ["", "最终报告：`report.md`、`analysis.md`、`cases.md`、`summary.json`、`per_image.csv`、`v1_v2_diff.md`；旧版：`legacy_v1_14142/`。", ""]
    p = exp_dir / "PROGRESS.md"
    tmp = p.with_suffix(".md.tmp")
    tmp.write_text("\n".join(lines), encoding="utf-8")
    tmp.replace(p)


def _build_report_v2(summary: dict, diff: dict) -> str:
    m = summary["metrics"]
    audit = summary["outcome_audit"]
    lines = [
        "# §14.142 正式 Base 200 图七组横向评测报告（统计修正版 v2.1 · BA统一口径）",
        "",
        f"- 生成时间：{summary['generated_at']}",
        f"- 范围：batch 1..{summary['through_batch']}，scope={summary['n_scope']}/200；统计版本：`{summary['stats_version']}`；**离线重算，未重新推理**；原始 records/traces/专家测量未改动。",
        "- 旧版统计：`legacy_v1_14142/`；原始运行：2026-12-16 13:09:22 CST 启动，2026-12-17 08:44:50 CST 断点续跑，11:05:54 CST 全部200×7完成，0记录失败。",
        f"- 环境：{summary['environment'].get('gpu')}",
        f"- 运行时/记录失败：{len(summary['failures'])}；协议校验失败/无可解析裁决：{len(audit['protocol_failure_details'])} 例（E组3例，详见§1.3）；主动弃权仅计有效Uncertain。",
        "- 口径核心修正：①无效裁决/无可解析/运行失败三分独立，无效裁决计总分母、不计正确/不计主动弃权；②五数据集独立表含实际分子分母与N/A；③PROBE总体真假+整图AI生成来源分列；TruFor图级异常分数判定与异常图定位分离；PIM map>=0.5仅称“存在高响应区域”、无正式局部裁决；④统一定位主分母=全部60编辑图，missing/invalid IoU=0；⑤自主调用按控制器事件+trace事件重分类，区分模型自主/复核建议后自选/显式纠错要求/固定程序/重复跳过/实际执行/不可靠区分；⑥Balanced Accuracy统一口径：正负类召回率均以对应真值全部样本为分母（总体TPR/120、TNR/80；局部TPR/60、TNR/140），主动弃权/协议失败/运行失败保留在分母中，确定答案准确率与覆盖率继续单列。",
        "",
        "## 1. 无效裁决/协议校验失败与决策结果拆解",
        "",
        "### 1.1 总体决策结果拆解（总分母200）",
        "",
        "| 组 | n | 正确 | 总体错误 | 主动弃权 | 协议校验失败 | 运行失败 | 准确率(正确/n) | 确定准确率(正确/(正确+错误)) | 有效覆盖率((正确+错误)/n) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for g in EXP_GROUPS:
        a = audit["overall"][g]
        if not a.get("applicable"):
            lines.append(f"| {GROUP_LABELS[g]} | — | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |")
            continue
        c = a["counts"]
        o = m[g]["overall"]
        lines.append(
            f"| {GROUP_LABELS[g]} | 200 | {c['correct']} | {c['error']} | "
            f"{c['active_abstain']} | {c['protocol_failure']} | {c['runtime_failure']} | "
            f"{_f(o['accuracy_with_abstain_denominator'],4)} | "
            f"{_f(o['determined_accuracy'],4)} | {_f(o['coverage'],4)} |")
    lines += ["",
              "### 1.2 局部决策结果拆解（总分母200）",
              "",
              "| 组 | 局部决策类型 | n | 局部正确 | 局部错误 | 主动弃权 | 协议校验失败 | 运行失败 | 局部准确率(正确/n) | 确定准确率/覆盖率 |",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for g in EXP_GROUPS:
        a = audit["local"][g]
        if not a.get("applicable"):
            reason = ("PIM高响应非正式裁决(N/A)" if g == "C_pim"
                      else "N/A")
            lines.append(f"| {GROUP_LABELS[g]} | {reason} | — | N/A | N/A | N/A | N/A | N/A | N/A | N/A |")
            continue
        c = a["counts"]
        l = m[g]["local"]
        lines.append(
            f"| {GROUP_LABELS[g]} | {l['decision_kind_label']} | 200 | "
            f"{c['correct']} | {c['error']} | {c['active_abstain']} | "
            f"{c['protocol_failure']} | {c['runtime_failure']} | "
            f"{_f(l['correct']/l['n'],4)} | "
            f"{_f(l['correct']/(l['correct']+l['error']),4) if (l['correct']+l['error']) else 'N/A'}/"
            f"{_f((l['correct']+l['error'])/l['n'],4)} |")
    lines += ["", "### 1.3 协议校验失败/无可解析/运行失败明细（原始输出保留）", "",
              "| 组 | 样本ID | 数据集 | 真值(总体/局部) | 原始verdict | 原始local | 失败原因 | 详情 | 计分处理 |",
              "|---|---|---|---|---|---|---|---|---|"]
    for d in audit.get("protocol_failure_details", []):
        det = d.get("detail") or {}
        vv = det.get("verdict_validation") or {}
        detail_txt = ""
        if vv.get("all_checks"):
            detail_txt = "; ".join(
                f"turn={c.get('turn')} status={c.get('status')} reason={c.get('reason')} candidate={c.get('candidate_verdict')}/{c.get('candidate_local')}"
                for c in vv["all_checks"])
        elif vv.get("failed_checks"):
            detail_txt = "; ".join(
                f"check turn={c.get('turn')}, reason={c.get('reason')}, candidate={c.get('candidate_verdict')}/{c.get('candidate_local')}"
                for c in vv["failed_checks"])
        else:
            detail_txt = str(det.get("verdict_status") or "")
        lines.append(
            f"| {GROUP_LABELS[d['group']]} | `{d['sample_id']}` | {d['dataset']} | "
            f"{d['truth']}/{d['truth_local']} | {d.get('raw_verdict')} | "
            f"{d.get('raw_local')} | {d.get('reason')} | {detail_txt} | "
            f"计入200分母；不计正确/不计有效错误/不计主动弃权，计协议校验失败 |")
    lines += ["", "运行失败：0 例；上表3例均为E组无效裁决（2 verdict_validation_failed + 1 no_parseable_conclusion），原始输出与raw suspicious_regions保留于records/traces；无效裁决不计正确也不计模型主动弃权。另：G组 `eb_gen_073_dog__edited` 虽 halting_reason=budget_exhausted，但 verdict_status=model_concluded、verdict_validation=pass、model_abstained=True，为有效 Uncertain，按主动弃权计（计入G总体/局部主动弃权，不计协议失败）。", "",
              "### 1.4 总体 P/R/F1/BA（有效裁决口径，分母明细）", "",
              "| 组 | TP(Fake正确) | FP(真图误报) | FN(真Fake未检出) | TN(真图有效正确) | 精度 | 召回 | F1 | BA | 分母说明 |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for g in OVERALL_GROUPS:
        o = m[g]["overall"]
        pi = o["prf_inputs"]
        lines.append(
            f"| {GROUP_LABELS[g]} | {pi['TP']} | {pi['FP']} | {pi['FN']} | {pi['TN']} | "
            f"{_f(o['precision'],4)} | {_f(o['recall'],4)} | {_f(o['f1'],4)} | "
            f"{_f(o['balanced_accuracy'],4)} | 精度TP/(TP+FP)；TPR=TP/{pi['tpr_denominator']}(全部Fake真值)；TNR=TN/{pi['tnr_denominator']}(全部Real真值；主动弃权/协议失败/运行失败留分母) |")
    lines += ["", "### 1.5 局部 P/R/F1/BA（有效局部裁决口径，分母明细）", "",
              "| 组 | 局部决策类型 | TP | FP | FN | TN | 精度 | 召回 | F1 | BA | 分母说明 |",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for g in LOCAL_DECISION_GROUPS:
        l = m[g]["local"]
        pi = l["prf_inputs"]
        lines.append(
            f"| {GROUP_LABELS[g]} | {l['decision_kind_label']} | {pi['TP']} | {pi['FP']} | {pi['FN']} | {pi['TN']} | "
            f"{_f(l['precision'],4)} | {_f(l['recall'],4)} | {_f(l['f1'],4)} | {_f(l['balanced_accuracy'],4)} | "
            f"精度TP/(TP+FP)；TPR=TP/{pi['tpr_denominator']}(全部编辑真值；主动弃权/协议失败/运行失败留分母)；TNR=TN/{pi['tnr_denominator']}(全部未编辑真值；主动弃权/协议失败/运行失败留分母)；TN=有效Not tampered |")
    lines += ["", "> C PIM无正式局部篡改裁决，局部F1/最终Tampered指标均为N/A；其map>=0.5仅称“存在高响应区域”，见§2.3。", ""]

    # Section 2 single experts / PIM
    a = m["A_probe"]["overall"]
    wis = a["whole_image_source"]
    lines += ["## 2. 单专家与PIM修正口径", "",
              "### 2.1 A PROBE：图级总体真假 vs 整图AI生成来源检测（分列）", "",
              "| 评价目标 | 真值定义 | n_pos/n_neg | TP | FP | FN | TN | 准确率 | 精度 | 召回 | F1 | BA | AUROC/AP |",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
              f"| 总体真假（原任务口径） | Fake(120)/Real(80) | 120/80 | {a['prf_inputs']['TP']} | {a['prf_inputs']['FP']} | {a['prf_inputs']['FN']} | {a['prf_inputs']['TN']} | "
              f"{_f(a['accuracy_with_abstain_denominator'],4)} | {_f(a['precision'],4)} | {_f(a['recall'],4)} | {_f(a['f1'],4)} | {_f(a['balanced_accuracy'],4)} | {_f(a['auroc_fake'],4)}/{_f(a['ap_fake'],4)} |",
              f"| 整图AI生成来源检测（单列） | whole_image_generation AI-generated(80)/Real(120) | {wis['positive_n']}/{wis['negative_n']} | {wis['tp']} | {wis['fp']} | {wis['fn']} | {wis['tn']} | "
              f"{_f(wis['accuracy'],4)} | {_f(wis['precision'],4)} | {_f(wis['recall'],4)} | {_f(wis['f1'],4)} | {_f(wis['balanced_accuracy'],4)} | {_f(wis['auroc_ai_generated'],4)}/{_f(wis['ap_ai_generated'],4)} |",
              "",
              "| 来源子类（whole_image_generation/局部） | n | 预测AI-generated | 判对 | 准确率 |",
              "|---|---:|---:|---:|---:|"]
    for k, v in wis["category_breakdown"].items():
        lines.append(f"| {k} | {v['n']} | {v['predicted_ai_generated']} | {v['correct']} | {_f(v['accuracy'],4)} |")
    lines += ["",
              f"- PROBE分数分布（全部）：均值{_f(a['score_distribution']['mean'],4)}、中位{_f(a['score_distribution']['median'],4)}、P10/P25/P75/P90={_f(a['score_distribution']['p10'],4)}/{_f(a['score_distribution']['p25'],4)}/{_f(a['score_distribution']['p75'],4)}/{_f(a['score_distribution']['p90'],4)}；Fake分布均值{_f(a['score_distribution_fake']['mean'],4)}，Real分布均值{_f(a['score_distribution_real']['mean'],4)}。",
              "- 说明：总体真假口径把40张真实底图编辑(real-base edited)记作Fake；整图AI生成来源仅把60纯生成+20生成底图再编辑记作AI-generated(80)，把80原真图+40真实底图编辑记作Real(120)。两表分开，避免混同。",
              "",
              "### 2.2 B TruFor：图级异常分数判定 vs 异常图定位（分开统计）", "",
              "| 部分 | 评价 | 数值/分母 | 说明 |",
              "|---|---|---|---|"]
    b = m["B_trufor"]["local"]
    bmap = summary["trufor_split"]["global"]["anomaly_map_localization"]
    lines += [
        f"| 图级异常分数判定 | 对local_manipulation真值(score>=0.5判阳性) | TP={b['edited_detected']}/60, FP={b['local_false_positive']}/140, FN={b['prf_inputs']['FN']}/60, TN={b['unedited_local_correct']}/140, 准确率={b['correct']}/200 ({_f(b['correct']/200,4)}), P/R/F1={_f(b['precision'],3)}/{_f(b['recall'],3)}/{_f(b['f1'],3)}, BA={_f(b['balanced_accuracy'],3)} | 有效错误={b['error']}/200，主动弃权N/A(确定性分数阈值)，协议失败/运行失败0 |",
        f"| 异常图定位能力 | map>=0.5候选框bbox IoU>=0.1 | 命中={bmap['localization_hit_edited']}/60；编辑图map高响应={bmap['map_has_high_edited']}/60，未编辑={bmap['map_has_high_unedited']}/140 | 全60编辑图IoU bbox/mask={_f(bmap['all_edited_iou_bbox_zero_imputed']['mean'],4)}/{_f(bmap['all_edited_iou_mask_zero_imputed']['mean'],4)} (n=60)；非空区域n={bmap['nonempty_region_n']} IoU={_f(bmap['nonempty_region_iou_bbox']['mean'],4)}/{_f(bmap['nonempty_region_iou_mask']['mean'],4)} |",
        "",
        "**B TruFor按数据集响应强度/可靠性/定位**",
        "",
        "| 数据集 | 编辑n/未编辑n | 编辑/未编辑显著高响应样本数 | 编辑/未编辑map高响应数 | 编辑/未编辑高响应面积fraction均值 | 编辑/未编辑峰值均值 | 编辑/未编辑高响应可靠性均值 | 定位命中/编辑n |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for ds, d in summary["per_dataset"].items():
        tm = d["trufor_map"]
        lines.append(
            f"| {ds} | {tm.get('edited_n',0)}/{tm.get('unedited_n',0)} | {tm.get('significant_high_response_edited_n',0)}/{tm.get('significant_high_response_unedited_n',0)} | "
            f"{tm.get('map_has_high_edited',0)}/{tm.get('map_has_high_unedited',0)} | "
            f"{_f(tm.get('high_fraction_edited',{}).get('mean'),4)}/{_f(tm.get('high_fraction_unedited',{}).get('mean'),4)} | "
            f"{_f(tm.get('peak_edited',{}).get('mean'),3)}/{_f(tm.get('peak_unedited',{}).get('mean'),3)} | "
            f"{_f(tm.get('high_response_reliability_edited',{}).get('mean'),4)}/{_f(tm.get('high_response_reliability_unedited',{}).get('mean'),4)} | "
            f"{tm.get('localization_hit_edited',0)}/{tm.get('edited_n',0)} |")
    lines += ["", "注：B图级异常分数判定与异常图定位不是同一指标；异常图高响应/可靠性数字仅按§14.112专家响应/可靠性定义展示，不替代人工裁决。", "",
              "### 2.3 C PIM：存在高响应区域（map>=0.5，非正式篡改裁决，非总体真伪分数）", "",
              "| 范围 | 编辑n | 编辑高响应覆盖 | 未编辑n | 未编辑高响应比例 | 高响应面积fraction均值(编辑/未编辑) | 峰值均值(编辑/未编辑) | 定位命中/编辑n | 全部编辑IoU bbox/mask (zero,n=60) | 非空区域IoU bbox/mask (n) |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---|---|"]
    pim = summary["pim_high_response"]["global"]
    def pim_row(label, x, ed_n, un_n):
        nb = x.get("nonempty_region_iou_bbox") or {}
        nm = x.get("nonempty_region_iou_mask") or {}
        nn = x.get("nonempty_region_n", 0)
        return (
            f"| {label} | {ed_n} | {_frac(x['high_response_edited_n'], ed_n)} | "
            f"{un_n} | {_frac(x['high_response_unedited_n'], un_n)} | "
            f"{_f(x['high_response_area_fraction_edited'].get('mean'),4)}/{_f(x['high_response_area_fraction_unedited'].get('mean'),4)} | "
            f"{_f(x['peak_edited'].get('mean'),3)}/{_f(x['peak_unedited'].get('mean'),3)} | "
            f"{_frac(x['localization_hit_edited'], ed_n)} | "
            f"{_f(x['all_edited_iou_bbox_zero_imputed'].get('mean'),4)}/{_f(x['all_edited_iou_mask_zero_imputed'].get('mean'),4)} | "
            f"{_f(nb.get('mean'),4)}/{_f(nm.get('mean'),4)} (n={nn}) |")
    lines.append(pim_row("全部200", pim, 60, 140))
    for ds, d in summary["per_dataset"].items():
        x = d["pim_high_response"]
        lines.append(pim_row(ds, x, x.get("edited_n", 0), x.get("unedited_n", 0)))
    lines += ["", "注：PIM无原生图级分数，不把异常图峰值当作总体真实性分数；map>=0.5只命名为“存在高响应区域”，不解释为正式局部Tampered裁决、不参与C的局部F1/最终Tampered子集。编辑/未编辑高响应覆盖仅是异常响应统计；高响应面积指map>=0.5像素占全图比例fraction；定位命中=map>=0.5候选框bbox IoU>=0.1。GenImage/MNW编辑n=0，编辑列N/A。", ""]

    # Section 3 per dataset tables
    lines += ["## 3. 五数据集独立统计表（全部标分子/分母，不适用标N/A）", ""]
    lines += _table1_per_dataset_overall(summary)
    lines += _table2_per_dataset_local(summary)
    lines += _table3_both(summary)
    lines += _table4_per_dataset_localization(summary)

    # Section 4 localization global
    lines += _localization_global_lines(summary)

    # Section 5 autonomy
    lines += _autonomy_lines(summary)

    # Section 6 adoption
    lines += ["## 6. 专家证据采纳（修正后局部有效裁决口径）", "",
              "| 组 | PROBE低/中/高区间 verdict 分布 | TruFor高响应+高可靠(采纳Tampered率) | TruFor中低可靠(T/U/N/PF) | PIM与TruFor同区采纳(T/U/N/PF) | 专家命中但未判Tampered(有效) | 未编辑假响应被过滤(Not/含Unc/仍FP/协议失败) | 专家自身漏检 |",
              "|---|---|---|---|---|---:|---|---:|"]
    for g in AGENT_GROUPS:
        a = summary["adoption"][g]
        if a.get("status") != "ok":
            lines.append(f"| {GROUP_LABELS[g]} | — | — | — | — | — | — | — |")
            continue
        if g == "F_fast":
            lines.append(
                f"| {GROUP_LABELS[g]} | {a['verdict_distribution_by_probe_band']} | N/A | N/A | N/A | N/A | N/A | "
                f"{a['expert_itself_missed_true_edit']['expert_missed_edited_n']} |")
            continue
        hh = a["trufor_high_response_high_reliability"]["trufor_called"]
        ml = a["trufor_high_response_mid_low_reliability"]["trufor_called"]
        ss = a["pim_same_region_with_trufor"]
        hit = a["edited_expert_hit_but_not_tampered"]
        filt = a["unedited_expert_false_response_filtered"]
        def adopt_s(x):
            return (f"T={x.get('final_tampered',0)}/U={x.get('final_uncertain_active_abstain',0)}/"
                    f"N={x.get('final_not_tampered',0)}/PF={x.get('protocol_failure',0)} (n={x.get('n',0)})")
        lines.append(
            f"| {GROUP_LABELS[g]} | {a['verdict_distribution_by_probe_band']} | "
            f"{hh.get('final_tampered',0)}/{hh.get('n',0)} ({_f(hh.get('final_tampered_rate'))}) | "
            f"{adopt_s(ml)} | {adopt_s(ss)} | "
            f"{hit['not_tampered_n']}/{hit['edited_expert_hits_n']} (PF={hit.get('protocol_failure_n',0)}) | "
            f"{filt['filtered_to_not_tampered_n']}/{filt['filtered_non_tampered_n']}/{filt['still_tampered_fp_n']}/{filt.get('protocol_failure_n',0)} (n={filt['unedited_expert_has_high_n']}) | "
            f"{a['expert_itself_missed_true_edit']['expert_missed_edited_n']} |")
    lines += ["", "- PROBE三档：低<0.4、中[0.4,0.6)、高>=0.6；无效裁决在总体verdict分布中单列ProtocolFailure，不计有效Uncertain/Tampered。",
              "- TruFor高响应=region_summary.has_significant_high_response；高可靠=high_response_confidence_mean>=0.6；中低可靠<0.6。PIM同区=高响应bbox IoU>=0.1；未编辑高响应过滤四列依次为：有效Not tampered数 / 有效非Tampered(Not tampered+Uncertain)数 / 仍判Tampered的真图FP数 / 协议失败数；total=未编辑高响应样本139。",
              "- 编辑局部漏判归因（有效漏判，不含协议失败；协议失败单列）："]
    for g in ("D_fixed_dual", "E_fixed_triple", "G_auto_deep"):
        mb = summary["adoption"][g]["edited_local_miss_breakdown"]
        lines.append(
            f"  - {GROUP_LABELS[g]}：有效漏判 {mb['total_valid_miss_n']} = "
            f"未调用可命中 {mb['local_expert_uncalled_with_expert_hit_n']} + "
            f"已调用命中未采纳 {mb['called_with_expert_hit_unadopted_n']} + "
            f"专家自身漏检 {mb['expert_itself_missed_n']}；有效TP {mb['tp_valid_tampered_n']}/60；"
            f"另协议失败编辑 {mb['protocol_failure_edited_n']}（不计有效漏判）。")
    lines += ["", "## 6.1 总体/局部同时判对（全局）", ""]
    for g in ("D_fixed_dual", "E_fixed_triple", "G_auto_deep"):
        b = summary["both_correct"]["global"][g]
        lines.append(f"- {GROUP_LABELS[g]}：{b['numerator']}/{b['denominator']} ({_f(b['rate'],4)})；A/F无局部、B/C无总体为N/A。")
    lines += [""]

    # Section 7 cost
    lines += _cost_lines(summary)

    # Section 8 paired
    lines += ["## 8. 配对显著性与McNemar精确检验（修正后正确性：无效裁决不计正确）", "",
              "| 比较 | 指标 | n | 前者对后者错 | 前者错后者对 | 净胜 | 双侧精确p |",
              "|---|---|---:|---:|---:|---:|---:|"]
    for t in summary["paired_tests"]:
        p = t["mcnemar_exact_p_two_sided"]
        pstr = f"{p:.3g}" if isinstance(p, (int, float)) else str(p)
        lines.append(
            f"| {t['comparison']} | {t['metric']} | {t['n']} | "
            f"{t['first_correct_second_wrong']} | {t['first_wrong_second_correct']} | "
            f"{t['net_wins_first_minus_second']} | {pstr} |")
    lines += ["", "注：总体比较组=A/D/E/F/G；局部二元比较组=B/D/E/G（C无正式局部裁决，不参与）。E的3例协议失败按非正确计分。", ""]

    # Section 9 historical
    hc = summary["historical_comparison"]
    lines += ["## 9. 与§14.112历史200图对照（修正后新口径）", ""]
    if hc.get("available"):
        cfg = hc["config_differences"]
        lines += [
            f"- 历史来源：`{cfg['source_branch']}` commit `{cfg['source_commit']}`，Base `{cfg['historical_base_commit'][:8]}`；本轮Base `{cfg['new_base_commit'][:8]}`。",
            f"- 硬件：历史{cfg['historical_gpu']}；本轮{cfg['new_gpu']}。",
            f"- 提示词：历史fast {cfg['historical_fast_prompt']['chars']}（{cfg['historical_fast_prompt']['sha256_prefix16']}）、deep {cfg['historical_deep_prompt']['chars']}（{cfg['historical_deep_prompt']['sha256_prefix16']}）；本轮3工具deep {cfg['new_formal_deep_prompt_3tool']['chars']}/`{cfg['new_formal_deep_prompt_3tool']['sha256_prefix16']}`；D固定双专家2工具deep 40,808/`4822441f6425df4f`；F fast同历史。",
            f"- 独立synthesis：历史{cfg['historical_synthesis']}；本轮{cfg['new_deep_synthesis']}。max_new_tokens 历史deep 1024 vs 本轮调查2048。",
            f"- 固定组包装：历史 {cfg['historical_fixed_deep_wrapper']}；本轮 {cfg['new_fixed_wrapper']}。",
            f"- 控制器差异：{cfg['controller_policy_base']}。",
            f"- 证据路径：历史 {cfg['historical_evidence_paths']}；本轮 {cfg['new_evidence_paths']}。",
            f"- 口径差异：{cfg['historical_metric_differences']}；另本轮v2无效裁决/协议失败与PIM/TruFor/定位口径修正，历史§14.112仅有fast/auto_deep/fixed_deep三臂且无v2对应字段，比较只能作参考。",
            "",
            "| 新组↔历史臂 | n | 总体新挽回 | 总体新丢失 | 新真图FP | 移除真图FP | 新主动弃权 | 移除主动弃权 | 新总体协议失败 | 局部新挽回 | 局部丢失 | 新局部FP | 移除局部FP | 新局部协议失败 |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for ng, info in hc["paired_changes"].items():
            c = info["counts"]
            lines.append(
                f"| {GROUP_LABELS[ng]}↔{info['historical_arm']} | {info['n']} | "
                f"{c.get('overall_new_correct',0)} | {c.get('overall_lost_correct',0)} | "
                f"{c.get('new_real_fp',0)} | {c.get('removed_real_fp',0)} | "
                f"{c.get('new_abstain',0)} | {c.get('removed_abstain',0)} | "
                f"{c.get('new_overall_protocol_failure',0)} | "
                f"{c.get('local_new_correct',0)} | {c.get('local_lost_correct',0)} | "
                f"{c.get('new_local_fp',0)} | {c.get('local_removed_fp',0)} | "
                f"{c.get('new_local_protocol_failure',0)} |")
    else:
        lines.append("- 历史对照不可用。")
    lines += [""]

    # Section 10 diff
    lines += _diff_lines(summary, diff)

    # Section 11 research questions
    lines += _research_questions_lines(summary)

    lines += ["## 12. 交付与索引", "",
              "- 修正版（v2.1 BA统一口径）：`summary.json`、`per_image.csv`、`per_image.json`、`report.md`、`analysis.md`、`cases.md`、`v1_v2_diff.md`、`v1_v2_diff.json`；旧版统计：`legacy_v1_14142/`（v1原始）与`legacy_v2_pre_ba_14142/`（V2未统一BA前）。",
              "- 逐图修正语义见`per_image.csv`新增列（overall_outcome/local_outcome/failure_reason/raw_verdict/raw_local/valid_output等）；原始records/traces/专家测量不变。",
              ""]
    return "\n".join(lines) + "\n"



# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--exp-dir", type=Path, default=EXPERIMENT_DIR)
    parser.add_argument("--through-batch", type=int, default=None)
    parser.add_argument("--stage-group", default=None)
    parser.add_argument("--snapshot-name", default=None)
    args = parser.parse_args()
    exp_dir = args.exp_dir.resolve()
    manifest = exp_dir / "samples_200.json"
    samples = _read_json(manifest)["samples"]
    if args.through_batch is None:
        present = [b for b in (1, 2, 3, 4) if (exp_dir / f"batch{b}").exists()]
        through = max(present) if present else 4
    else:
        through = args.through_batch
    through = max(1, min(4, through))
    rows, failures_map = build_corrected_rows(exp_dir, samples, through, {})
    summary = build_summary(exp_dir, samples, through, rows, failures_map)
    diff = build_v1_v2_diff(exp_dir, summary)
    summary["stat_corrections"] = {
        "stats_version": "v2.1_corrected_ba",
        "legacy_dir": "legacy_v1_14142/",
        "diff_file": "v1_v2_diff.md",
        "changed_count": diff.get("changed_count"),
        "changed_rows": diff.get("rows_changed", []),
        "conclusion_impact": (
            "核心结论不变：D/F总体最高；E高召回但高假阳性且协议失败单列；"
            "G弃权/耗时最高；PIM互补存在但净收益被假阳性/采纳抵消；"
            "主要瓶颈为证据采纳与最终裁决校准；F快判成本最低、深判相对快判成本收益不划算。"
            "E总体正确154→153、主动弃权3→2、协议失败0→3、错误43→42；"
            "E局部TP44→43、FP39→38、主动弃权全部17→16、协议失败0→3；"
            "其余组原始数值不变，PIM/TruFor/定位/自主统计主要为语义与结构修正。"),
    }
    report = _build_report_v2(summary, diff)
    analysis = _analysis_md(summary, diff)
    cases = _cases_md(rows, summary)
    diff_md = _diff_md(diff)
    # Write outputs.
    out_dirs = [exp_dir]
    snap = args.snapshot_name or "final_corrected"
    out_dirs.append(exp_dir / "analysis" / snap)
    if snap != "final":
        out_dirs.append(exp_dir / "analysis" / "final")

    def write_outputs(out_dir: Path):
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "summary.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
        (out_dir / "report.md").write_text(report, encoding="utf-8")
        (out_dir / "analysis.md").write_text(analysis, encoding="utf-8")
        (out_dir / "cases.md").write_text(cases, encoding="utf-8")
        (out_dir / "v1_v2_diff.md").write_text(diff_md, encoding="utf-8")
        (out_dir / "v1_v2_diff.json").write_text(
            json.dumps(diff, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
        # per-image corrected CSV & JSON.
        fields = [
            "sample_id", "dataset", "batch", "order", "truth", "truth_whole",
            "truth_local", "mask_ok",
            "probe_score", "trufor_score", "trufor_map_hit", "pim_map_hit",
            "expert_any_map_hit",
        ]
        for g in EXP_GROUPS:
            fields += [
                f"{g}_overall_raw", f"{g}_overall_outcome",
                f"{g}_overall_failure_reason", f"{g}_local_raw",
                f"{g}_local_outcome", f"{g}_local_failure_reason",
                f"{g}_executed_order", f"{g}_region_hit",
                f"{g}_region_iou_bbox", f"{g}_region_iou_mask",
                f"{g}_raw_region_hit",
                f"{g}_raw_region_iou_bbox", f"{g}_raw_region_iou_mask",
                f"{g}_valid_output", f"{g}_high_response_exists",
                f"{g}_elapsed_s",
            ]
        with (out_dir / "per_image.csv").open("w", newline="",
                                              encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
            w.writeheader()
            for r in rows:
                flat = {
                    "sample_id": r["sample_id"], "dataset": r["dataset"],
                    "batch": r["batch"], "order": r.get("order"),
                    "truth": r["truth"], "truth_whole": r["truth_whole"],
                    "truth_local": r["truth_local"], "mask_ok": r["mask_ok"],
                    "probe_score": r["expert"].get("probe_score"),
                    "trufor_score": r["expert"].get("trufor_score"),
                    "trufor_map_hit": r["expert"].get("trufor_map_hit"),
                    "pim_map_hit": r["expert"].get("pim_map_hit"),
                    "expert_any_map_hit": r["expert"].get("expert_any_map_hit"),
                }
                for g in EXP_GROUPS:
                    e = r["groups"].get(g) or {}
                    flat[f"{g}_overall_raw"] = e.get("raw_verdict")
                    flat[f"{g}_overall_outcome"] = e.get("overall_outcome") or "N/A"
                    flat[f"{g}_overall_failure_reason"] = e.get("overall_failure_reason")
                    flat[f"{g}_local_raw"] = e.get("raw_local")
                    flat[f"{g}_local_outcome"] = e.get("local_outcome") or "N/A"
                    flat[f"{g}_local_failure_reason"] = e.get("local_failure_reason")
                    flat[f"{g}_executed_order"] = ">".join(e.get("executed_order") or []) if g in AGENT_GROUPS else ""
                    flat[f"{g}_region_hit"] = e.get("region_hit")
                    flat[f"{g}_region_iou_bbox"] = e.get("region_iou_bbox")
                    flat[f"{g}_region_iou_mask"] = e.get("region_iou_mask")
                    flat[f"{g}_raw_region_hit"] = e.get("raw_region_hit", e.get("region_hit"))
                    flat[f"{g}_raw_region_iou_bbox"] = e.get("raw_region_iou_bbox", e.get("region_iou_bbox"))
                    flat[f"{g}_raw_region_iou_mask"] = e.get("raw_region_iou_mask", e.get("region_iou_mask"))
                    flat[f"{g}_valid_output"] = e.get("valid_output")
                    flat[f"{g}_high_response_exists"] = e.get("high_response_exists")
                    flat[f"{g}_elapsed_s"] = e.get("elapsed_s")
                w.writerow(flat)
        # Corrected per-image JSON: drop bulky raw model text but keep semantic fields.
        slim_rows = []
        for r in rows:
            out = {
                "sample_id": r["sample_id"], "dataset": r["dataset"],
                "dataset_group": r.get("dataset_group"), "batch": r["batch"],
                "order": r.get("order"), "truth": r["truth"],
                "truth_whole": r["truth_whole"],
                "truth_local": r["truth_local"],
                "mask_ok": r["mask_ok"], "expert": r["expert"],
                "groups": {},
            }
            for g in EXP_GROUPS:
                e = dict(r["groups"].get(g) or {})
                # Drop very bulky fields while retaining scoring/audit rows.
                for k in ("report", "synthesis", "synthesis_raw_output",
                          "evidence_check", "trace_summary",
                          "verdict_validation", "protocol_failure_detail"):
                    if k in e and k not in ("protocol_failure_detail",):
                        e.pop(k, None)
                out["groups"][g] = e
            slim_rows.append(out)
        (out_dir / "per_image.json").write_text(
            json.dumps(slim_rows, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")

    for out_dir in out_dirs:
        write_outputs(out_dir)
    # Batch comparison snapshots with corrected metrics.
    for b in range(1, through + 1):
        sub = [r for r in rows if r["batch"] == b]
        if not sub:
            continue
        bsum = {
            "schema": "base200_seven_group_batch_14142_v2_1_ba_fixed/1",
            "generated_at": now_iso(), "batch": b, "n": len(sub),
            "metrics": {g: {"overall": overall_metrics(sub, g),
                            "local": local_metrics(sub, g)}
                        for g in EXP_GROUPS},
            "pim_high_response": pim_high_response_metrics(sub),
            "localization": localization_metrics(sub),
            "autonomy": {g: _autonomy_metrics_v2(sub, g)
                         for g in AGENT_GROUPS},
            "paired_tests": paired_tests_v2(sub),
        }
        bdir = exp_dir / f"batch{b}" / "comparison"
        bdir.mkdir(parents=True, exist_ok=True)
        (bdir / "summary.json").write_text(
            json.dumps(bsum, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
        (bdir / "report.md").write_text(
            f"# Batch {b} §14.142 七组对照（v2统计修正）\n\n"
            "正确性口径：无效裁决计协议失败，不计正确/主动弃权；详情见根report.md。\n\n```json\n"
            + json.dumps({g: {"overall": bsum["metrics"][g]["overall"],
                              "local": bsum["metrics"][g]["local"]}
                          for g in EXP_GROUPS}, ensure_ascii=False, indent=2)
            + "\n```\n", encoding="utf-8")
    _write_progress_v2(exp_dir, summary)
    print(json.dumps({
        "exp_dir": str(exp_dir), "through_batch": through,
        "n_scope": len(rows), "failures": len(failures_map),
        "stats_version": summary["stats_version"],
        "snapshot": str(exp_dir / "analysis" / snap),
        "changed_v1_v2": diff.get("changed_count"),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
