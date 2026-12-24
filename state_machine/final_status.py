"""Unified derived closing status for final verdicts (§14.191).

This module never changes the model's verdict/local/reason/report.  It projects
existing provenance fields into one explicit distinction:
  model submitted a parseable legal verdict?
  did it pass objective/protocol validation?
  did the system formally accept it?
  did independent synthesis complete?
Legacy records without ``final_status`` can be projected by calling
``derive_final_status(final_verdict_or_record)``.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

LEGAL_OVERALL = ("Real", "Fake", "Uncertain")


def _dict(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def derive_final_status(final_verdict: Optional[dict]) -> Dict[str, Any]:
    fv = _dict(final_verdict)
    # Accept either a final_verdict dict or a full trace/record root.
    if "final_verdict" in fv and isinstance(fv.get("final_verdict"), dict):
        fv = fv["final_verdict"]

    overall = fv.get("verdict")
    verdict_status = fv.get("verdict_status")
    model_candidate = fv.get("model_candidate")
    legal_label = overall in LEGAL_OVERALL
    model_candidate_legal = model_candidate in LEGAL_OVERALL
    model_verdict_legal = bool(
        (verdict_status == "model_concluded" and legal_label)
        or (verdict_status in (None, "policy_label") and legal_label))
    model_submitted = bool(
        model_candidate_legal or model_verdict_legal
        or (model_candidate is not None and model_candidate != ""))

    pipeline = _dict(fv.get("validation_pipeline"))
    objective = _dict(pipeline.get("objective_facts"))
    candidates = _dict(pipeline.get("candidates"))
    validation = _dict(fv.get("verdict_validation"))
    evidence_check = _dict(fv.get("evidence_check"))
    checkpoint = _dict(fv.get("validation_pipeline"))
    failure_reason = (
        fv.get("verdict_validation_failure_reason")
        or validation.get("failure_reason")
        or pipeline.get("failure_reason")
        or objective.get("failure_reason")
        or candidates.get("failure_reason")
        or evidence_check.get("correction_incomplete")
    )
    candidates_tracked = bool(candidates and (
        "final_adopted" in candidates
        or candidates.get("candidates")
        or candidates.get("failure_reason")))
    candidate_not_adopted = bool(
        candidates_tracked and not candidates.get("final_adopted"))
    validation_failed = bool(
        fv.get("verdict_validation_failed")
        or objective.get("status") in ("failed", "issues")
        or validation.get("status") == "failed"
        or candidate_not_adopted)
    # A plain legal verdict with no validation pipeline fields is a legacy
    # accepted record unless an explicit failure flag says otherwise.
    extra_meta = (validation.get("extra_final_only")
                  if isinstance(validation.get("extra_final_only"), dict)
                  else {})
    raw_correction_incomplete = evidence_check.get("correction_incomplete")
    correction_incomplete = bool(
        (raw_correction_incomplete
         and "correct" in str(raw_correction_incomplete).lower())
        or (isinstance(failure_reason, str)
            and "correction" in failure_reason.lower()))
    correction_attempted = bool(
        extra_meta.get("used")
        or evidence_check.get("correction_note")
        or evidence_check.get("corrected_output")
        or evidence_check.get("status") == "pass_after_correction"
        or (validation.get("corrected_calls_requested") or [])
        or correction_incomplete
        or (isinstance(validation, dict)
            and any("extra_final" in str(c.get("reason") or "").lower()
                    or c.get("status") == "pending_extra_final_only"
                    or c.get("entry") == "evidence_correction"
                    for c in validation.get("checks") or []
                    if isinstance(c, dict))))
    correction_adopted = bool(
        evidence_check.get("status") == "pass_after_correction"
        or (evidence_check.get("adopted") is True and correction_attempted)
        or (isinstance(validation, dict)
            and any(c.get("status") == "pass_after_correction"
                    for c in validation.get("checks") or []
                    if isinstance(c, dict))))

    # validation_status is the validation outcome, independent of whether
    # synthesis later succeeds.
    if not model_verdict_legal:
        validation_status = "not_validated"
    elif validation_failed:
        validation_status = "failed"
    elif correction_adopted or evidence_check.get("status") == "pass_after_correction":
        validation_status = "pass_after_correction"
    else:
        validation_status = "pass"

    # System formal acceptance: a legal model verdict that passed all required
    # validation and was adopted.  An unaccepted original label is kept for
    # raw/audit metrics and never counted as a formally valid result.
    verdict_accepted = bool(
        model_verdict_legal
        and not validation_failed
        and validation_status in ("pass", "pass_after_correction")
        and legal_label)
    if verdict_accepted and candidates and candidates.get("final_adopted") is None:
        # Defensive: if candidates were tracked, acceptance requires one.
        verdict_accepted = False

    model_active_uncertain = bool(
        model_verdict_legal and overall == "Uncertain" and verdict_accepted)

    turn_accounting = _dict(fv.get("turn_accounting")) or _dict(
        validation.get("turn_accounting"))
    turn_text = " ".join(str(turn_accounting.get(k) or "") for k in (
        "trigger_reason", "extra_trigger_reason"))
    budget_hint = " ".join([
        str(extra_meta.get("trigger_reason") or ""), turn_text,
        str(failure_reason or ""),
    ]).lower()
    budget_exhausted = bool(
        not verdict_accepted and (
            (turn_accounting.get("forced_conclusion_turns", 0) or 0) > 0
            or "budget" in budget_hint))
    if verdict_accepted:
        failure_category = "none"
    elif not model_verdict_legal:
        if budget_exhausted:
            failure_category = "budget_exhausted_no_legal_verdict"
        else:
            failure_category = "format_or_unparseable"
    elif correction_incomplete or (correction_attempted and not correction_adopted):
        failure_category = "correction_failed"
    elif budget_exhausted:
        failure_category = "budget_exhausted_no_legal_verdict"
    elif validation_failed:
        failure_category = "objective_validation_failed"
    else:
        failure_category = "verdict_not_accepted_other"

    synthesis = _dict(fv.get("independent_synthesis"))
    synthesis_check = _dict(fv.get("synthesis_check"))
    synthesis_status = (
        synthesis.get("status")
        or synthesis_check.get("status")
        or "not_run")
    synthesis_completed = synthesis_status == "completed"
    report_generation_failed = bool(
        verdict_accepted and synthesis_status not in (
            "completed", "not_run", None, "pass"))

    return {
        "schema": "final_status_14191/1",
        "model_submitted": bool(model_submitted),
        "model_verdict_legal": bool(model_verdict_legal),
        "model_active_uncertain": bool(model_active_uncertain),
        "validation_status": validation_status,
        "validation_failed": bool(validation_failed),
        "verdict_accepted": bool(verdict_accepted),
        "failure_reason": failure_reason if not verdict_accepted else None,
        "failure_category": failure_category,
        "correction_attempted": bool(correction_attempted),
        "correction_adopted": bool(correction_adopted),
        "budget_exhausted": bool(budget_exhausted),
        "synthesis_status": synthesis_status,
        "synthesis_completed": bool(synthesis_completed),
        "report_generation_failed": bool(report_generation_failed),
    }


def raw_and_valid_labels(final_verdict_or_record: Optional[dict]):
    """Return (raw_label, raw_local, valid_label, valid_local) projections.

    Raw labels are the model's recorded final labels regardless of validation
    (for diagnostic historical comparison).  Valid labels are returned only
    when the system formally accepted the verdict; unaccepted samples yield
    ('SYSTEM_FAILURE','SYSTEM_FAILURE') so they stay in the denominator and
    are never counted as valid correct decisions.
    """
    status = derive_final_status(final_verdict_or_record)
    fv = _dict(final_verdict_or_record)
    if "final_verdict" in fv and isinstance(fv.get("final_verdict"), dict):
        fv = fv["final_verdict"]
    raw_overall = fv.get("verdict")
    raw_local = fv.get("local_manipulation")
    if status["verdict_accepted"]:
        return raw_overall, raw_local, raw_overall, raw_local
    return raw_overall, raw_local, "SYSTEM_FAILURE", "SYSTEM_FAILURE"
