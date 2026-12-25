"""Unified dual evaluation metrics (§14.191).

Two definitions are intentionally separate:

* ``raw``: the model's submitted conclusion (verdict/local/regions), kept for
  historical comparability even when objective validation later rejected it.
  A non-parseable conclusion is a system failure, not a model abstention.
* ``valid``: the system formally accepted result.  Only accepted labels can be
  correct; active Uncertain stays in the denominator as abstention; validation,
  format and runtime failures stay in the denominator as system failure.

Both definitions use identical denominators.  Localization IoU/hit denominators
are all edited images; missing/failed localization contributes 0, never dropped.
"""
from __future__ import annotations

from collections import Counter
from typing import Any, Callable, Dict, Iterable, List, Optional

from state_machine.final_status import (
    LEGAL_OVERALL,
    derive_final_status,
)

SYSTEM_FAILURE = "SYSTEM_FAILURE"
LEGAL_LOCAL = ("Tampered", "Not tampered", "Uncertain")


def _dict(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def final_status_from_record(record: Optional[dict],
                             trace: Optional[dict] = None) -> Dict[str, Any]:
    """Resolve unified status from a trace, record, or already-derived block."""
    rec = _dict(record)
    tr = _dict(trace)
    explicit = rec.get("final_status")
    if isinstance(explicit, dict) and explicit.get("schema", "").startswith(
            "final_status_"):
        return explicit
    fv = None
    if isinstance(tr.get("final_verdict"), dict):
        fv = dict(tr["final_verdict"])
        if isinstance(fv.get("final_status"), dict):
            return fv["final_status"]
    elif isinstance(rec.get("final_verdict"), dict):
        fv = dict(rec["final_verdict"])
    if fv is None:
        fv = {
            "verdict": rec.get("verdict"),
            "local_manipulation": rec.get("local_manipulation"),
            "verdict_status": rec.get("verdict_status"),
            "verdict_validation_failed": rec.get("verdict_validation_failed"),
            "verdict_validation": rec.get("verdict_validation"),
            "verdict_validation_failure_reason": rec.get(
                "verdict_validation_failure_reason"),
            "evidence_check": rec.get("evidence_check") if isinstance(
                rec.get("evidence_check"), dict) else {
                    "status": rec.get("evidence_check_status"),
                    "correction_incomplete": rec.get("correction_incomplete"),
                },
            "validation_pipeline": rec.get("validation_pipeline"),
            "turn_accounting": rec.get("turn_accounting"),
            "model_candidate": rec.get("model_candidate"),
        }
        if rec.get("synthesis_status") is not None and (
                "independent_synthesis" not in rec):
            fv["independent_synthesis"] = {
                "status": rec.get("synthesis_status"),
                "failure_reason": rec.get("synthesis_failure_reason"),
            }
        if isinstance(rec.get("synthesis_check"), dict):
            fv["synthesis_check"] = rec["synthesis_check"]
    elif rec.get("synthesis_status") is not None and (
            "independent_synthesis" not in fv):
        fv["independent_synthesis"] = {
            "status": rec.get("synthesis_status"),
            "failure_reason": rec.get("synthesis_failure_reason"),
        }
    if rec.get("evidence_check_status") is not None and (
            "evidence_check" not in fv or not isinstance(
                fv.get("evidence_check"), dict)):
        fv["evidence_check"] = {
            "status": rec.get("evidence_check_status"),
            "correction_incomplete": rec.get("correction_incomplete"),
        }
    return derive_final_status(fv)


def project_prediction(record: Optional[dict],
                       trace: Optional[dict] = None) -> Dict[str, Any]:
    """Project one session into raw and formally-valid prediction labels."""
    rec = _dict(record)
    tr = _dict(trace)
    status = final_status_from_record(rec, tr)
    fv = _dict(tr.get("final_verdict")) if isinstance(
        tr.get("final_verdict"), dict) else _dict(rec.get("final_verdict"))
    if not fv:
        fv = rec
    recorded_overall = fv.get("verdict", rec.get("verdict"))
    recorded_local = fv.get("local_manipulation", rec.get("local_manipulation"))
    recorded_regions = fv.get("suspicious_regions", rec.get("suspicious_regions"))
    raw_submitted = bool(
        status.get("model_submitted") and status.get("model_verdict_legal"))
    if raw_submitted and recorded_overall in LEGAL_OVERALL:
        raw_overall = recorded_overall
    else:
        raw_overall = SYSTEM_FAILURE
    mode = str(
        rec.get("mode") or fv.get("request_mode")
        or _dict(tr.get("metadata")).get("request_mode") or "").strip().lower()
    fast_without_local = mode == "fast" and recorded_local is None
    if fast_without_local:
        # Fast mode has no local formal field by design: N/A, not a local
        # system failure.
        raw_local = None
    elif raw_submitted and recorded_local in LEGAL_LOCAL:
        raw_local = recorded_local
    else:
        raw_local = SYSTEM_FAILURE
    raw_regions = recorded_regions if raw_submitted else []

    accepted = bool(status.get("verdict_accepted"))
    if accepted and recorded_overall in LEGAL_OVERALL:
        valid_overall = recorded_overall
    else:
        valid_overall = SYSTEM_FAILURE
    if fast_without_local:
        valid_local = None
    elif accepted and recorded_local in LEGAL_LOCAL:
        valid_local = recorded_local
    else:
        valid_local = SYSTEM_FAILURE
    valid_regions = recorded_regions if accepted else []

    return {
        "final_status": status,
        "recorded_overall": recorded_overall,
        "recorded_local": recorded_local,
        "raw_overall": raw_overall,
        "raw_local": raw_local,
        "raw_regions": raw_regions,
        "local_applicable": not fast_without_local,
        "valid_overall": valid_overall,
        "valid_local": valid_local,
        "valid_regions": valid_regions,
        "report_generation_failed": bool(
            status.get("report_generation_failed")),
        "model_active_uncertain": bool(
            status.get("model_active_uncertain")),
        "failure_category": status.get("failure_category"),
    }


def _rate(n: int, d: int) -> Optional[float]:
    return round(n / d, 4) if d else None


def _mean(values: Iterable[float]) -> Optional[float]:
    vals = [float(v) for v in values if isinstance(v, (int, float))]
    return round(sum(vals) / len(vals), 4) if vals else None


def compute_metrics(
        rows: List[dict], *,
        source: str,
        iou_calculator: Optional[Callable[[List[dict], dict],
                                           Optional[dict]]] = None) -> Dict[str, Any]:
    """Compute overall/local metrics for ``source`` in {'raw','valid'}."""
    if source not in ("raw", "valid"):
        raise ValueError("source must be 'raw' or 'valid'")
    label_key_o = f"{source}_overall"
    label_key_l = f"{source}_local"
    region_key = f"{source}_regions"

    n = len(rows)
    overall_correct = overall_error = overall_abstain = 0
    overall_system_failure = 0
    real_n = real_correct = real_fp = real_abstain = real_system_failure = 0
    edited_n = unedited_n = 0
    tp = fp = fn = tn = 0
    local_correct = local_uncertain = local_system_failure = 0
    edited_abstain = unedited_abstain = 0
    edited_system_failure = unedited_system_failure = 0
    both_correct = both_system_failure = 0
    loc_hit = 0
    loc_bbox: List[float] = []
    loc_mask: List[float] = []
    loc_available = 0

    for row in rows:
        truth_o = row.get("truth_overall")
        truth_l = row.get("truth_local")
        po = row.get(label_key_o)
        pl = row.get(label_key_l)
        # Overall
        if po == SYSTEM_FAILURE:
            overall_system_failure += 1
        elif po == truth_o:
            overall_correct += 1
        elif po == "Uncertain":
            overall_abstain += 1
        else:
            overall_error += 1
        if truth_o == "Real":
            real_n += 1
            if po == SYSTEM_FAILURE:
                real_system_failure += 1
            elif po == "Fake":
                real_fp += 1
            elif po == "Uncertain":
                real_abstain += 1
            elif po == "Real":
                real_correct += 1
        # Local
        edited = truth_l == "Tampered"
        if edited:
            edited_n += 1
        else:
            unedited_n += 1
        if pl == SYSTEM_FAILURE:
            local_system_failure += 1
            if edited:
                edited_system_failure += 1
            else:
                unedited_system_failure += 1
        elif pl == "Uncertain":
            local_uncertain += 1
            if edited:
                edited_abstain += 1
            else:
                unedited_abstain += 1
        elif pl == truth_l:
            local_correct += 1
        if edited:
            if pl == "Tampered":
                tp += 1
            else:
                # FN = every edited image not detected Tampered (explicit
                # wrong label, active Uncertain, or system failure).  The
                # latter two remain separately counted below; recall/F1 use
                # edited_n as denominator so failures never drop out.
                fn += 1
        else:
            if pl == "Tampered":
                fp += 1
            elif pl == "Not tampered":
                tn += 1
        if po == truth_o and pl == truth_l:
            both_correct += 1
        if po == SYSTEM_FAILURE or pl == SYSTEM_FAILURE:
            both_system_failure += 1
        # Localization on every edited image (missing/failure -> 0).
        if edited:
            iou = None
            if iou_calculator is not None:
                try:
                    iou = iou_calculator(
                        list(row.get(region_key) or []),
                        row.get("sample") or {})
                except Exception:  # noqa: BLE001
                    iou = None
            iou = _dict(iou)
            b = iou.get("iou_bbox")
            m = iou.get("iou_mask")
            b_val = float(b) if isinstance(b, (int, float)) else 0.0
            m_val = float(m) if isinstance(m, (int, float)) else 0.0
            if isinstance(b, (int, float)) or isinstance(m, (int, float)):
                loc_available += 1
            loc_bbox.append(b_val)
            loc_mask.append(m_val)
            # Historical localization hit definition (regions_iou): bbox
            # IoU >= 0.1; keep the same definition for raw and formal metrics.
            if b_val >= 0.1:
                loc_hit += 1

    # Recall includes abstain/failure as not detected; precision uses predicted
    # Tampered only.  F1 therefore keeps system failures in the denominator.
    precision = _rate(tp, tp + fp)
    recall = _rate(tp, edited_n)
    tp_for_f1_den = (tp + fp)
    f1 = None
    if precision is not None and recall is not None:
        denom = precision + recall
        f1 = round(2 * precision * recall / denom, 4) if denom else 0.0
    return {
        "source": source,
        "n": n,
        "overall_correct": overall_correct,
        "overall_accuracy": _rate(overall_correct, n),
        "overall_error": overall_error,
        "overall_abstain": overall_abstain,
        "overall_abstain_rate": _rate(overall_abstain, n),
        "overall_system_failure": overall_system_failure,
        "overall_system_failure_rate": _rate(overall_system_failure, n),
        "real_n": real_n,
        "real_correct": real_correct,
        "real_fp": real_fp,
        "real_abstain": real_abstain,
        "real_system_failure": real_system_failure,
        "local_correct": local_correct,
        "local_accuracy": _rate(local_correct, n),
        "local_precision": precision,
        "local_recall": recall,
        "local_f1": f1,
        "local_tp": tp,
        "local_fp": fp,
        "local_fn": fn,
        "local_explicit_wrong_n": max(0, fn - local_uncertain - local_system_failure),
        "local_tn": tn,
        "local_uncertain": local_uncertain,
        "local_abstain_rate": _rate(local_uncertain, n),
        "local_system_failure": local_system_failure,
        "local_system_failure_rate": _rate(local_system_failure, n),
        "edited_n": edited_n,
        "unedited_n": unedited_n,
        "edited_detection_rate": _rate(tp, edited_n),
        "unedited_fp_rate": _rate(fp, unedited_n),
        "edited_abstain": edited_abstain,
        "unedited_abstain": unedited_abstain,
        "edited_system_failure": edited_system_failure,
        "unedited_system_failure": unedited_system_failure,
        "loc_hit_n": loc_hit,
        "loc_hit_rate": _rate(loc_hit, edited_n),
        "loc_bbox_iou_mean": _mean(loc_bbox),
        "loc_mask_iou_mean": _mean(loc_mask),
        "loc_iou_denominator_n": edited_n,
        "loc_iou_available_n": loc_available,
        "both_correct": both_correct,
        "both_system_failure": both_system_failure,
    }


def dual_metrics(rows: List[dict], *,
                 iou_calculator: Optional[Callable] = None) -> Dict[str, Any]:
    raw = compute_metrics(rows, source="raw", iou_calculator=iou_calculator)
    valid = compute_metrics(rows, source="valid", iou_calculator=iou_calculator)
    status_counts = Counter()
    failure_counts = Counter()
    validation_status_counts = Counter()
    synthesis_status_counts = Counter()
    for row in rows:
        st = _dict(row.get("final_status"))
        if not st:
            st = project_prediction(row)["final_status"]
        status_counts["accepted"] += int(bool(st.get("verdict_accepted")))
        status_counts["not_accepted"] += int(not st.get("verdict_accepted"))
        status_counts["model_submitted"] += int(bool(st.get("model_submitted")))
        status_counts["model_active_uncertain"] += int(
            bool(st.get("model_active_uncertain")))
        status_counts["report_generation_failed"] += int(
            bool(st.get("report_generation_failed")))
        failure_counts[str(st.get("failure_category") or "none")] += 1
        validation_status_counts[str(st.get("validation_status"))] += 1
        synthesis_status_counts[str(st.get("synthesis_status"))] += 1
    return {
        "schema": "dual_metrics_14191/1",
        "raw_model_verdict": raw,
        "system_formally_valid": valid,
        "status_counts": {
            "n": len(rows),
            "accepted": status_counts["accepted"],
            "not_accepted": status_counts["not_accepted"],
            "model_submitted": status_counts["model_submitted"],
            "model_active_uncertain": status_counts["model_active_uncertain"],
            "report_generation_failed": status_counts[
                "report_generation_failed"],
            "failure_categories": dict(failure_counts),
            "validation_statuses": dict(validation_status_counts),
            "synthesis_statuses": dict(synthesis_status_counts),
        },
        "definitions": {
            "denominator": "all sessions in the evaluated set",
            "raw": "model-submitted parseable labels; validation-failed "
                   "verdicts stay visible under raw only",
            "valid": "only system-accepted verdicts can be correct; active "
                     "Uncertain is abstention; rejected/format/runtime are "
                     "system failures in the denominator",
            "localization": "edited images denominator; missing/failed "
                            "localization contributes zero IoU and no hit; "
                            "loc_hit = bbox IoU >= 0.1 (existing metric)",
            "report_failure": "accepted verdict with synthesis failure keeps "
                              "detection metrics and is counted separately",
        },
    }


def rows_from_records(
        records: Iterable[dict], sample_map: Dict[str, dict],
        *, trace_loader: Optional[Callable[[dict], Optional[dict]]] = None
) -> List[dict]:
    """Build metric rows from records (and optional traces) + truth manifest."""
    rows: List[dict] = []
    for rec in records:
        if not isinstance(rec, dict):
            continue
        sid = rec.get("sample_id")
        sample = _dict(sample_map.get(sid))
        trace = None
        if trace_loader is not None:
            try:
                trace = trace_loader(rec)
            except Exception:  # noqa: BLE001
                trace = None
        proj = project_prediction(rec, trace)
        rows.append({
            "sample_id": sid,
            "truth_overall": sample.get("label"),
            "truth_local": sample.get("local_manipulation"),
            "sample": sample,
            "final_status": proj["final_status"],
            "raw_overall": proj["raw_overall"],
            "raw_local": proj["raw_local"],
            "raw_regions": proj["raw_regions"],
            "valid_overall": proj["valid_overall"],
            "valid_local": proj["valid_local"],
            "valid_regions": proj["valid_regions"],
            "recorded_overall": proj["recorded_overall"],
            "recorded_local": proj["recorded_local"],
            "report_generation_failed": proj["report_generation_failed"],
            "failure_category": proj["failure_category"],
        })
    return rows


def dual_metrics_from_records(
        records: Iterable[dict], sample_map: Dict[str, dict],
        *, trace_loader: Optional[Callable[[dict], Optional[dict]]] = None,
        iou_calculator: Optional[Callable[[List[dict], dict],
                                           Optional[dict]]] = None
) -> Dict[str, Any]:
    rows = rows_from_records(records, sample_map, trace_loader=trace_loader)
    return dual_metrics(rows, iou_calculator=iou_calculator)
