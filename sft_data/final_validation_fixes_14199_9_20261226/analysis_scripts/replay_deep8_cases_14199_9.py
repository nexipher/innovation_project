#!/usr/bin/env python3
"""§14.199.9 round-by-round replay of the 8 original §14.199.8 deep failures.

Reuses stored model outputs, the evidence visible at each verdict turn, real
tool status and budget snapshots reconstructed by replay_validation_pipeline.
Compares baseline 627c9e2a vs current working tree.  No model/expert/GPU calls.
"""
from __future__ import annotations

import collections
import csv
import glob
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
EXP7 = FIX / "sft_data/eval260_version_selection_14199_7"
EXP9 = FIX / "sft_data/final_validation_fixes_14199_9_20261226"
OUT = EXP9 / "analysis"
BASELINE_REF = "627c9e2a"
sys.path.insert(0, str(FIX))

import scripts.replay_validation_pipeline_14189 as replay  # noqa: E402
from state_machine.validation_pipeline import format_objective_feedback  # noqa: E402
from mllm.output_protocol import normal_review_contract_cn  # noqa: E402

SIDS = ["e2928dc7d2111dc478cd", "67b90ce369425e70dd01",
        "6536ada654766bb961b3", "cd2cc0a2ca486160ad87",
        "3f2d77518d747525baf6", "aa47004b12ee417c71d1",
        "b82d43efc82e42278891", "310b6dc725250979af48"]


def _load_git_module(rel_path: str, module_name: str):
    src = subprocess.check_output(
        ["git", "show", f"{BASELINE_REF}:{rel_path}"], cwd=str(FIX),
        text=True)
    tmp = tempfile.mktemp(suffix=f"_{module_name}.py")
    Path(tmp).write_text(src, encoding="utf-8")
    spec = importlib.util.spec_from_file_location(module_name, tmp)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


OLD_LEDGER_MOD = _load_git_module(
    "utils/evidence_ledger.py", "old_evidence_ledger_deep8_9")
OLD_PIPELINE_MOD = _load_git_module(
    "state_machine/validation_pipeline.py",
    "old_validation_pipeline_deep8_9")
OLD_LEDGER = OLD_LEDGER_MOD.Ledger
OLD_EVAL = OLD_PIPELINE_MOD.evaluate_objective_facts
NEW_LEDGER = replay.Ledger
NEW_EVAL = replay.evaluate_objective_facts


def jwrite(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8")


def wcsv(path, rows, fields=None):
    fields = fields or (list(rows[0].keys()) if rows else [])
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({
                k: ("" if row.get(k) is None else row.get(k))
                for k in fields})


def _run_side(trace, path, ledger_mod, eval_func):
    captured = []

    def spy(*args, **kwargs):
        result = eval_func(*args, **kwargs)
        captured.append({
            "result": result,
            "snapshot": args[2] if len(args) > 2 else kwargs.get("snapshot"),
            "raw_output": args[0] if args else kwargs.get("raw_output"),
            "parsed": args[1] if len(args) > 1 else kwargs.get(
                "candidate_verdict"),
        })
        return result

    replay.Ledger = ledger_mod
    replay.evaluate_objective_facts = spy
    result = replay.analyze_trace(
        trace, set_name="deep8_14199_7", path=path)
    return result, captured


def _defect_view(issue):
    details = issue.get("details") or {}
    finding = details.get("finding") or {}
    return {
        "category": issue.get("category"),
        "code": issue.get("code"),
        "message": issue.get("message"),
        "feedback": issue.get("feedback"),
        "field": details.get("field") or details.get("location"),
        "sentence": details.get("source_sentence") or details.get("sentence")
        or finding.get("sentence"),
        "clause": details.get("sentence"),
        "phrase": details.get("phrase"),
        "actual_state": details.get("actual_state"),
        "actual_evidence_ids": details.get("actual_evidence_ids"),
        "finding_kind": finding.get("kind"),
        "finding_field": finding.get("field"),
        "finding_value": finding.get("value"),
        "finding_source": finding.get("source"),
        "finding_why": finding.get("why"),
    }


def _snapshot_summary(snap):
    snap = snap if isinstance(snap, dict) else {}
    budget = snap.get("budget") or {}
    exec_ctx = snap.get("execution_context") or {}
    gi = snap.get("global_investigation") or {}
    li = snap.get("local_investigation") or {}
    return {
        "global_status": gi.get("status"),
        "global_measured_tools": gi.get("measured_tools"),
        "local_status": li.get("status"),
        "local_measured_tools": li.get("measured_tools"),
        "local_callable_tools": li.get("callable_tools"),
        "local_failed_tools": li.get("failed_tools"),
        "budget_exhausted": bool(
            budget.get("exhausted") or exec_ctx.get("budget_exhausted")),
        "tools_allowed": exec_ctx.get("tools_allowed"),
        "phase": exec_ctx.get("phase"),
        "restriction_reason": exec_ctx.get("restriction_reason"),
        "forced_closure": exec_ctx.get("forced_closure"),
    }


def _stored_feedback_by_turn(trace):
    """Map assistant_turn -> system feedback notes immediately before it."""
    pending = []
    by_turn = collections.defaultdict(list)
    assistant_turn = 0
    for index, msg in enumerate(trace.get("conversations") or []):
        if not isinstance(msg, dict):
            continue
        role = msg.get("from")
        value = str(msg.get("value") or "")
        if role == "user":
            if value.startswith("[System:") and any(
                    key in value for key in (
                        "LAST CHECK", "客观事实校验", "结论字段检查",
                        "结案输出格式", "你的结论引用了",
                        "最终裁决一致性校验", "协议要求")):
                pending.append({
                    "conversation_index": index,
                    "text": value,
                })
            continue
        if role not in ("gpt", "assistant"):
            continue
        if not ("<verdict" in value or '"verdict"' in value):
            pending = []
            continue
        assistant_turn += 1
        by_turn[assistant_turn] = list(pending)
        pending = []
    return dict(by_turn)


def _has_action_contradiction(text: str) -> bool:
    rewrite = any(p in text for p in (
        "不要调用任何工具", "不要再调用工具", "仅重写裁决轮：只输出"))
    normal = any(p in text for p in (
        "本轮按普通调查/裁决协议执行", "继续调查：", "仅可使用当前仍可调用的工具"))
    return bool(rewrite and normal)


def _current_feedback(new_defects, *, allow_retest, allowed_tools):
    if not new_defects:
        return "", None
    body = format_objective_feedback(
        new_defects, extra_final_only=False,
        allow_retest=allow_retest, allowed_tools=allowed_tools,
        request_mode="deep", include_contract=False)
    if allow_retest and allowed_tools:
        footer = normal_review_contract_cn("deep", allowed_tools=allowed_tools)
    else:
        from mllm.output_protocol import closing_contract_cn
        footer = closing_contract_cn(
            "deep", stage="objective_correction", mention_call_tag=False)
    return body + "\n" + footer, {
        "allow_retest": bool(allow_retest and allowed_tools),
        "allowed_tools": list(allowed_tools or []),
        "contract": ("normal_retest_or_rewrite" if allow_retest and allowed_tools
                     else "objective_correction_rewrite_only"),
    }


def _stored_candidate_map(trace):
    fv = trace.get("final_verdict") or {}
    vp = fv.get("validation_pipeline") or {}
    checks = (vp.get("objective_facts") or {}).get("checks") or []
    by_turn = collections.defaultdict(list)
    for chk in checks:
        by_turn[chk.get("turn")].append({
            "candidate_id": chk.get("candidate_id"),
            "entry": chk.get("entry"),
            "stored_status": chk.get("status"),
            "stored_adopted": chk.get("adopted"),
            "stored_rejection_reason": chk.get("rejection_reason"),
        })
    candidates = (vp.get("candidates") or {}).get("candidates") or []
    return {
        "checks_by_turn": dict(by_turn),
        "candidates": [{
            "candidate_id": c.get("candidate_id"),
            "parent_id": c.get("parent_id"),
            "entry": c.get("entry"),
            "source": c.get("source"),
            "objective_status": c.get("objective_status"),
            "adopted": c.get("adopted"),
            "adoption_reason": c.get("adoption_reason"),
            "rejected_reason": c.get("rejected_reason"),
            "objective_issue_codes": [
                i.get("code") for i in (c.get("objective_issues") or [])],
        } for c in candidates],
    }


def _review_audit(trace):
    fv = trace.get("final_verdict") or {}
    audit = fv.get("review_action_permission_audit") or {}
    rounds = []
    for r in audit.get("rounds") or []:
        perm = r.get("permission") or {}
        feedback = str(r.get("feedback_text") or "")
        rounds.append({
            "feedback_turn": r.get("feedback_turn"),
            "review_types": r.get("review_types"),
            "protocol_mode": perm.get("protocol_mode"),
            "allowed_actions": perm.get("allowed_actions"),
            "allowed_tools": perm.get("allowed_tools"),
            "retest_allowed": perm.get("retest_allowed"),
            "reason": perm.get("reason"),
            "model_protocol_mode": r.get("model_protocol_mode"),
            "model_action": r.get("model_action"),
            "allowed_retest": r.get("allowed_retest"),
            "feedback_text": feedback,
            "feedback_action_contradiction": _has_action_contradiction(feedback),
        })
    checks = []
    for c in fv.get("last_check_checks") or []:
        checks.append({
            "kind": c.get("kind"),
            "allows_retest": c.get("allows_retest"),
            "action_permission": c.get("action_permission"),
            "retest_permission_reason": c.get("retest_permission_reason"),
            "applicable_tools": c.get("applicable_tools"),
        })
    return {
        "rounds": rounds,
        "last_check_checks": checks,
        "feedback_contradictions_n": sum(
            1 for r in rounds if r["feedback_action_contradiction"]),
    }


def _expected_check(sid, round_views, stored):
    old_statuses = [r["old_status"] for r in round_views]
    new_statuses = [r["new_status"] for r in round_views]
    old_defs = [d for r in round_views for d in r["old_defects"]]
    new_defs = [d for r in round_views for d in r["new_defects"]]
    new_final = new_statuses[-1] if new_statuses else None
    old_new_codes = [
        (r["old_issue_codes"], r["new_issue_codes"]) for r in round_views]
    check = {
        "sample_id": sid,
        "old_statuses": old_statuses,
        "new_statuses": new_statuses,
        "offline_final_candidate_pass": new_final == "pass",
        "historical_stored_final_status": (
            (stored.get("final_status") or {}).get("validation_status")),
        "historical_stored_failure_reason": (
            (stored.get("final_status") or {}).get("failure_reason")),
        "formal_metric_claim": "offline validation replay only; no model "
                               "regeneration, not a formal metric improvement",
    }
    if sid == "e2928dc7d2111dc478cd":
        check.update({
            "target": "01 availability false positive removed; 05 action "
                      "permission feedback unified",
            "old_fabricated_rounds": sum(
                1 for r in old_defs if r["code"] == "fabricated_expert_result"),
            "new_fabricated_rounds": sum(
                1 for r in new_defs if r["code"] == "fabricated_expert_result"),
            "passed": bool(
                any(r["code"] == "fabricated_expert_result" for r in old_defs)
                and not any(r["code"] == "fabricated_expert_result"
                            for r in new_defs)
                and new_final == "pass"),
        })
    elif sid in ("67b90ce369425e70dd01", "3f2d77518d747525baf6",
                 "b82d43efc82e42278891"):
        check.update({
            "target": "01 conditional/capability false positives removed",
            "old_fabricated_rounds": sum(
                1 for r in old_defs if r["code"] == "fabricated_expert_result"),
            "new_defects_total": len(new_defs),
            "passed": bool(
                any(r["code"] == "fabricated_expert_result" for r in old_defs)
                and not new_defs and new_final == "pass"),
        })
    elif sid == "cd2cc0a2ca486160ad87":
        check.update({
            "target": "02 area/reliability field binding; final candidate pass",
            "old_misattributed_field_rounds": sum(
                1 for r in old_defs if r["code"] == "misattributed_field"),
            "new_defects_total": len(new_defs),
            "passed": bool(
                any(r["code"] == "misattributed_field" for r in old_defs)
                and not new_defs and new_final == "pass"),
        })
    elif sid == "310b6dc725250979af48":
        first_new = round_views[0]["new_defects"] if round_views else []
        check.update({
            "target": "03 area percentage binding; true <0.57 error kept; "
                      "correct final candidate passes",
            "old_fabricated_value_rounds": sum(
                1 for r in old_defs if r["code"] == "fabricated_value"),
            "new_fabricated_value_rounds": sum(
                1 for r in new_defs if r["code"] == "fabricated_value"),
            "initial_true_error_retained": any(
                d["code"] == "comparison_inequality_mismatch"
                and d.get("finding_value") == 0.57
                for d in first_new),
            "final_round_pass": new_final == "pass",
            "passed": bool(
                any(r["code"] == "fabricated_value" for r in old_defs)
                and not any(r["code"] == "fabricated_value"
                            for r in new_defs)
                and any(d["code"] == "comparison_inequality_mismatch"
                        and d.get("finding_value") == 0.57
                        for d in first_new)
                and new_final == "pass"),
        })
    elif sid in ("6536ada654766bb961b3", "aa47004b12ee417c71d1"):
        loc_ok = all(
            r["new_defects"]
            and all(d.get("field") for d in r["new_defects"])
            and all(d.get("sentence") for d in r["new_defects"])
            for r in round_views if r["new_status"] == "issues")
        reason_only_clean = all(
            all(d.get("field") == "reasoning" for d in r["new_defects"])
            for r in round_views[2:] if r["new_defects"])
        check.update({
            "target": "04 true reasoning contradiction still detected with "
                      "located feedback; report-clean rounds acknowledge report",
            "old_contradiction_rounds": sum(
                1 for r in old_defs
                if r["code"] == "local_measured_claimed_unmeasured"),
            "new_contradiction_rounds": sum(
                1 for r in new_defs
                if r["code"] == "local_measured_claimed_unmeasured"),
            "new_all_located": loc_ok,
            "new_after_first_round_reasoning_only": reason_only_clean,
            "final_candidate_still_issues": new_final == "issues",
            "passed": bool(
                any(r["code"] == "local_measured_claimed_unmeasured"
                    for r in old_defs)
                and any(r["code"] == "local_measured_claimed_unmeasured"
                        for r in new_defs)
                and loc_ok and new_final == "issues"),
        })
    elif sid == "67b9_unused":
        pass
    return check


def main():
    trace_paths = {}
    for sid in SIDS:
        trace_paths[sid] = glob.glob(
            str(EXP7 / f"deep/B0B2/*/traces/*_{sid}.json"))[0]
    cases = []
    round_rows = []
    summary_counts = collections.Counter()
    all_expected = True
    for sid in SIDS:
        path = trace_paths[sid]
        trace = json.load(open(path, encoding="utf-8"))
        old, old_cap = _run_side(trace, path, OLD_LEDGER, OLD_EVAL)
        new, new_cap = _run_side(trace, path, NEW_LEDGER, NEW_EVAL)
        stored_feedback = _stored_feedback_by_turn(trace)
        candidate_map = _stored_candidate_map(trace)
        review_audit = _review_audit(trace)
        fv = trace.get("final_verdict") or {}
        trace_audit_permission_normal_tools = []
        for rr in review_audit["rounds"]:
            if (rr.get("protocol_mode") == "normal"
                    and rr.get("allowed_tools")):
                trace_audit_permission_normal_tools.extend(
                    rr.get("allowed_tools") or [])
        trace_audit_permission_normal_tools = list(dict.fromkeys(
            trace_audit_permission_normal_tools))
        rounds = []
        for index, (oround, nround) in enumerate(
                zip(old.get("rounds") or [], new.get("rounds") or [])):
            ocap = old_cap[index] if index < len(old_cap) else {}
            ncap = new_cap[index] if index < len(new_cap) else {}
            ores = ocap.get("result") or {}
            nres = ncap.get("result") or {}
            old_defs = [_defect_view(i) for i in (ores.get("defects") or [])]
            new_defs_raw = list(nres.get("defects") or [])
            new_defs = [_defect_view(i) for i in new_defs_raw]
            assistant_turn = oround.get("assistant_turn")
            stored_msgs = stored_feedback.get(assistant_turn) or []
            stored_contradictory = any(
                _has_action_contradiction(m.get("text") or "")
                for m in stored_msgs)
            # Map stale-time permission for current feedback construction.
            # For rounds whose defects remain after §14.199.9:
            #   6536/aa470 and 310b are evidence-correction/extra-final
            #   (rewrite-only); e292 round0 is a normal LAST CHECK review
            #   (certainty-only) and is formatted with normal permission.
            allow_retest = False
            allowed_tools = []
            feedback_basis = "objective_correction_rewrite_only"
            if (sid == "e2928dc7d2111dc478cd"
                    and new_defs
                    and all(d["code"] == "certainty_invalid"
                            for d in new_defs)
                    and trace_audit_permission_normal_tools):
                allow_retest = True
                allowed_tools = trace_audit_permission_normal_tools
                feedback_basis = "normal_last_check_permission_from_trace"
            cur_feedback, cur_contract = _current_feedback(
                new_defs_raw, allow_retest=allow_retest,
                allowed_tools=allowed_tools)
            cur_contradictory = _has_action_contradiction(cur_feedback)
            stored_checks = candidate_map["checks_by_turn"].get(
                assistant_turn) or []
            change = "unchanged"
            if oround.get("objective_status") == "pass" and \
                    nround.get("objective_status") == "issues":
                change = "pass->issues"
            elif oround.get("objective_status") == "issues" and \
                    nround.get("objective_status") == "pass":
                change = "issues->pass"
            elif (oround.get("objective_issue_codes") or []) != \
                    (nround.get("objective_issue_codes") or []):
                change = "changed_same_status"
            # Manual classification of every changed round.
            classification = "unchanged"
            if change == "issues->pass":
                old_kinds = {d["finding_kind"] for d in old_defs}
                if sid in ("e2928dc7d2111dc478cd", "67b90ce369425e70dd01",
                           "3f2d77518d747525baf6",
                           "b82d43efc82e42278891"):
                    classification = "removed_false_positive_meta_conditional"
                elif sid == "cd2cc0a2ca486160ad87":
                    classification = "removed_false_positive_area_field_binding"
                elif sid == "310b6dc725250979af48":
                    classification = "removed_false_positive_area_percent_binding"
                else:
                    classification = "removed_false_positive_other"
            elif change == "changed_same_status":
                classification = "true_error_remains_extra_false_positive_removed"
            elif change == "pass->issues":
                classification = "new_reject_needs_manual_review"
            elif new_defs and stored_msgs:
                classification = "true_error_retained_location_improved"
            summary_counts[classification] += 1
            round_obj = {
                "sample_id": sid,
                "trace_path": str(Path(path).relative_to(FIX)),
                "round_index": index,
                "assistant_turn": assistant_turn,
                "verdict": nround.get("verdict"),
                "local_manipulation": nround.get("local_manipulation"),
                "visible_evidence_ids": nround.get("visible_evidence_ids"),
                "measured_sources": nround.get("measured_sources"),
                "failed_sources": nround.get("failed_sources"),
                "served_sources": nround.get("served"),
                "snapshot_tool_budget_state": _snapshot_summary(
                    ncap.get("snapshot")),
                "old_status": oround.get("objective_status"),
                "new_status": nround.get("objective_status"),
                "old_issue_codes": oround.get("objective_issue_codes"),
                "new_issue_codes": nround.get("objective_issue_codes"),
                "old_defects": old_defs,
                "new_defects": new_defs,
                "change": change,
                "manual_classification": classification,
                "stored_feedback_before": [{
                    "conversation_index": m.get("conversation_index"),
                    "text_excerpt": (m.get("text") or "")[:4000],
                    "action_contradiction": _has_action_contradiction(
                        m.get("text") or ""),
                } for m in stored_msgs],
                "stored_feedback_has_action_contradiction":
                    stored_contradictory,
                "current_feedback_offline": cur_feedback[:5000],
                "current_feedback_contract": cur_contract,
                "current_feedback_basis": feedback_basis,
                "current_feedback_action_contradiction": cur_contradictory,
                "current_feedback_has_field_location": bool(
                    new_defs) and all(
                    (d.get("field") or d.get("message"))
                    for d in new_defs),
                "current_feedback_has_source_sentence": bool(
                    new_defs) and all(d.get("sentence") for d in new_defs),
                "stored_candidate_status_for_turn": stored_checks,
                "offline_new_candidate_validation": {
                    "status": nround.get("objective_status"),
                    "defect_count": len(new_defs),
                    "would_be_eligible_for_adoption": (
                        nround.get("objective_status") == "pass"),
                    "note": "offline replay of stored model output; the "
                            "controller/model was not rerun",
                },
            }
            rounds.append(round_obj)
            round_rows.append({
                "sample_id": sid,
                "round_index": index,
                "assistant_turn": assistant_turn,
                "verdict": round_obj["verdict"],
                "local_manipulation": round_obj["local_manipulation"],
                "old_status": round_obj["old_status"],
                "new_status": round_obj["new_status"],
                "old_issue_codes": ";".join(
                    round_obj["old_issue_codes"] or []),
                "new_issue_codes": ";".join(
                    round_obj["new_issue_codes"] or []),
                "change": change,
                "manual_classification": classification,
                "new_fields": ";".join(
                    sorted({str(d.get("field")) for d in new_defs if d.get("field")})),
                "stored_feedback_contradiction": stored_contradictory,
                "current_feedback_contradiction": cur_contradictory,
                "current_feedback_basis": feedback_basis,
                "current_feedback_excerpt": cur_feedback[:1500],
                "stored_candidate_ids": ";".join(
                    str(x.get("candidate_id")) for x in stored_checks),
                "stored_candidate_statuses": ";".join(
                    str(x.get("stored_status")) for x in stored_checks),
                "stored_candidate_adopted": ";".join(
                    str(x.get("stored_adopted")) for x in stored_checks),
                "offline_new_status": nround.get("objective_status"),
            })
        final_status = fv.get("final_status") or {}
        check = _expected_check(sid, rounds, fv)
        all_expected = all_expected and bool(check.get("passed"))
        cases.append({
            "sample_id": sid,
            "trace_path": str(Path(path).relative_to(FIX)),
            "ground_truth": trace.get("ground_truth"),
            "historical_final_verdict": fv.get("verdict"),
            "historical_final_local": fv.get("local_manipulation"),
            "historical_final_report": fv.get("report"),
            "historical_final_status": final_status,
            "historical_failure_reason": final_status.get("failure_reason"),
            "historical_candidate_map": candidate_map,
            "historical_review_permission_audit": review_audit,
            "rounds_total": len(rounds),
            "rounds_changed": sum(
                1 for r in rounds if r["change"] != "unchanged"),
            "rounds": rounds,
            "expected_check": check,
            "offline_vs_formal_distinction": (
                "Offline replay reuses stored model outputs and visible "
                "evidence; it does not regenerate verdicts, change historical "
                "records, or count as formal metric improvement."),
        })
    result = {
        "schema": "replay_deep8_cases_14199_9/1",
        "baseline_ref": BASELINE_REF,
        "new_modules": "working tree §14.199.9",
        "model_or_expert_execution": False,
        "cases_total": len(cases),
        "rounds_total": len(round_rows),
        "round_classification_counts": dict(summary_counts),
        "all_expected_checks_passed": bool(all_expected),
        "cases": cases,
    }
    jwrite(OUT / "deep8_rounds_before_after_14199_9.json", result)
    wcsv(OUT / "deep8_rounds_before_after_14199_9.csv", round_rows)
    # Compact summary for report tables.
    summary = {
        "schema": "replay_deep8_cases_summary_14199_9/1",
        "all_expected_checks_passed": bool(all_expected),
        "cases": [{
            "sample_id": c["sample_id"],
            "historical_final_verdict": c["historical_final_verdict"],
            "historical_final_local": c["historical_final_local"],
            "historical_stored_status": (
                c["historical_final_status"].get("validation_status")),
            "historical_failure_reason": c["historical_failure_reason"],
            "rounds": [
                {
                    "assistant_turn": r["assistant_turn"],
                    "verdict": r["verdict"],
                    "old_status": r["old_status"],
                    "new_status": r["new_status"],
                    "old_codes": r["old_issue_codes"],
                    "new_codes": r["new_issue_codes"],
                    "new_fields": sorted({
                        d.get("field") for d in r["new_defects"]
                        if d.get("field")}),
                    "classification": r["manual_classification"],
                } for r in c["rounds"]],
            "expected_check": c["expected_check"],
        } for c in cases],
    }
    jwrite(OUT / "deep8_rounds_before_after_summary_14199_9.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
