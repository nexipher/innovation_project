#!/usr/bin/env python3
"""Extract all 17 formal failure arm-samples into traceable cases (read-only)."""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_common as A  # noqa: E402

ARMS, TRUTH = A.load_all()
CLASS = A.jload(A.AUDIT / "analysis/failure17_primary_attribution.json", {})
OUT = A.AUDIT / "failure17_cases"
OUT.mkdir(parents=True, exist_ok=True)

RULE_LOCATIONS = {
    "unsupported_rule_threshold": [
        "utils/evidence_ledger.py:_rule_threshold_reference/_threshold_word_before/_allowed_rule_thresholds_scoped",
        "utils/evidence_ledger.py:_rule_threshold_findings"],
    "fabricated_value": [
        "utils/evidence_ledger.py:_check_number (return fabricated_value)",
        "utils/evidence_ledger.py:_generic_measurement_findings"],
    "misattributed_value": [
        "utils/evidence_ledger.py:_numbers_in/_check_number (nearest-source & candidate scope)"],
    "misattributed_field": [
        "utils/evidence_ledger.py:_numbers_in/_check_number (role & candidate field match)"],
    "primary_evidence_unknown": [
        "state_machine/validation_pipeline.py:714-810 validate_primary_evidence"],
    "local_measured_claimed_unmeasured": [
        "state_machine/validation_pipeline.py:478-711 validate_measurement_state",
        "state_machine/validation_pipeline.py:_LOCAL_MISSING_PATTERNS"],
    "available_tools_claimed_exhausted": [
        "state_machine/validation_pipeline.py:478-711 validate_measurement_state",
        "state_machine/validation_pipeline.py:_TOOLS_EXHAUSTED_PATTERNS"],
    "region_citation": [
        "state_machine/controller.py:2021-2094 _candidate_scoped_windows",
        "state_machine/controller.py:2097-2114 _same_region_claim_text",
        "state_machine/controller.py:2208-2323 _same_region_citation_findings"],
    "same_region_citation": [
        "state_machine/controller.py:1805-1835 _SAME_REGION_CLAIM/_NEGATED_SAME_REGION",
        "state_machine/controller.py:2208-2323 _same_region_citation_findings"],
}

HARD_REF = {
    "unsupported_rule_threshold": "utils/evidence_ledger.py:875-946 _rule_threshold_reference; 545-594 _allowed_rule_thresholds/_is_legal_threshold_comparison",
    "misattributed_value": "utils/evidence_ledger.py:1929-2070 _numbers_in; 2072-2273 _check_number",
    "misattributed_field": "utils/evidence_ledger.py:1929-2070 _numbers_in; 2072-2273 _check_number",
    "primary_evidence_unknown": "state_machine/validation_pipeline.py:714-810 validate_primary_evidence",
    "local_measured_claimed_unmeasured": "state_machine/validation_pipeline.py:478-711 validate_measurement_state",
    "available_tools_claimed_exhausted": "state_machine/validation_pipeline.py:478-711 validate_measurement_state",
    "region_citation": "state_machine/controller.py:2021-2323 _candidate_scoped_windows/_same_region_claim_text/_same_region_citation_findings",
    "same_region_citation": "state_machine/controller.py:2021-2323 _candidate_scoped_windows/_same_region_claim_text/_same_region_citation_findings",
}


def issue_brief(issue):
    d = issue.get("details") if isinstance(issue.get("details"), dict) else {}
    f = d.get("finding") if isinstance(d.get("finding"), dict) else {}
    return {
        "layer": issue.get("layer"), "category": issue.get("category"),
        "code": issue.get("code"), "severity": issue.get("severity"),
        "message": issue.get("message"), "feedback": issue.get("feedback"),
        "details": d,
        "finding": f or None,
        "code_ref": HARD_REF.get(issue.get("code") or f.get("kind") or "",
                                 "utils/evidence_ledger.py or system_machine/validation_pipeline.py"),
    }


def failure_code_summary(fv):
    vp = fv.get("validation_pipeline") if isinstance(fv.get("validation_pipeline"), dict) else {}
    latest = ((vp.get("objective_facts") or {}).get("latest") or {})
    issues = [issue_brief(i) for i in latest.get("issues") or [] if isinstance(i, dict)]
    evc = fv.get("evidence_check") if isinstance(fv.get("evidence_check"), dict) else {}
    return {
        "objective_latest_status": latest.get("status"),
        "objective_by_category": latest.get("by_category"),
        "final_issues": issues,
        "evidence_check_status": evc.get("status"),
        "correction_incomplete": evc.get("correction_incomplete"),
        "evidence_check_findings": [issue_brief(i) if i.get("layer") else {
            "kind": i.get("kind"), "severity": i.get("severity"),
            "why": i.get("why"), "sentence": i.get("sentence"),
            "value": i.get("value"), "source": i.get("source"), "field": i.get("field"),
            "code_ref": HARD_REF.get(i.get("kind") or "", "utils/evidence_ledger.py or controller.py"),
        } for i in evc.get("findings") or [] if isinstance(i, dict)],
        "evidence_check_after_correction": [issue_brief(i) if i.get("layer") else {
            "kind": i.get("kind"), "severity": i.get("severity"),
            "why": i.get("why"), "sentence": i.get("sentence"),
            "value": i.get("value"), "source": i.get("source"), "field": i.get("field"),
            "code_ref": HARD_REF.get(i.get("kind") or "", "utils/evidence_ledger.py or controller.py"),
        } for i in evc.get("after_correction") or [] if isinstance(i, dict)],
    }


def candidate_chain(fv):
    vp = fv.get("validation_pipeline") if isinstance(fv.get("validation_pipeline"), dict) else {}
    c = vp.get("candidates") if isinstance(vp.get("candidates"), dict) else {}
    out = []
    for item in c.get("candidates") or []:
        if not isinstance(item, dict):
            continue
        pv = item.get("parsed_verdict") if isinstance(item.get("parsed_verdict"), dict) else {}
        out.append({
            "candidate_id": item.get("candidate_id"),
            "parent_id": item.get("parent_id"),
            "entry": item.get("entry"),
            "source": item.get("source"),
            "raw_output": item.get("raw_output"),
            "parsed_verdict": pv,
            "protocol_valid": item.get("protocol_valid"),
            "legal_verdict": item.get("legal_verdict"),
            "has_report": item.get("has_report"),
            "objective_status": item.get("objective_status"),
            "adopted": item.get("adopted"),
            "rejected_reason": item.get("rejected_reason"),
            "issues": [issue_brief(i) for i in item.get("objective_issues") or [] if isinstance(i, dict)],
        })
    return {"candidates": out, "final_adopted": c.get("final_adopted"),
            "failure_reason": c.get("failure_reason")}


def collect_case(arm, sid, ent, sample):
    rec = ent["record"]
    tr = A.C.trace_of(rec)
    fv = tr.get("final_verdict") if isinstance(tr.get("final_verdict"), dict) else {}
    proj = A.project_from_trace(tr)
    fs = proj["final_status"]
    key = f"{arm}|{sid}"
    cls = CLASS[key]
    truth_o, truth_l = sample.get("truth_overall"), sample.get("truth_local")
    raw_o, raw_l = proj["raw_overall"], proj["raw_local"]
    raw_oc = bool(raw_o == truth_o and raw_o != A.SYSTEM_FAILURE) if truth_o else None
    if A.MODE_BY_ARM[arm] == "deep":
        raw_lc = bool(raw_l == truth_l and raw_l != A.SYSTEM_FAILURE) if truth_l else None
        raw_bc = bool(raw_oc and raw_lc)
    else:
        raw_lc = "N/A (fast无局部正式标签)"
        raw_bc = "N/A (fast无局部正式标签)"
    conv = tr.get("conversations") or []
    feedbacks = []
    pending_feedback = None
    for idx, msg in enumerate(conv):
        if not isinstance(msg, dict):
            continue
        val = msg.get("value") or ""
        if msg.get("from") == "user" and val.startswith("[System:"):
            kind = A.system_kind(val)
            if kind.startswith("feedback:") or kind in ("state_note", "hint:fast_local_evidence", "hint:deep_local_evidence"):
                pending_feedback = {"index": idx, "kind": kind, "text": val}
                if kind.startswith("feedback:"):
                    feedbacks.append(pending_feedback)
        elif msg.get("from") == "gpt" and pending_feedback is not None:
            pending_feedback["next_model_output_index"] = idx
            pending_feedback["next_model_output"] = val
            if pending_feedback["kind"].startswith("feedback:"):
                pass
            pending_feedback = None
    fcs = failure_code_summary(fv)
    fv_vp = fv.get("validation_pipeline") if isinstance(fv.get("validation_pipeline"), dict) else {}
    checks = ((fv.get("verdict_validation") or {}).get("checks")
              if isinstance(fv.get("verdict_validation"), dict) else []) or []
    # first candidate issue codes and final codes
    cchain = candidate_chain(fv)
    first_issue_codes = []
    for cand in cchain["candidates"]:
        if cand["issues"]:
            first_issue_codes = [i.get("code") or i.get("finding", {}).get("kind")
                                 for i in cand["issues"]]
            first_candidate_id = cand["candidate_id"]
            first_entry = cand["entry"]
            break
    else:
        first_candidate_id = first_entry = None
    final_issue_codes = [i.get("code") or i.get("finding", {}).get("kind")
                         for i in fcs["final_issues"]]
    if not final_issue_codes:
        final_issue_codes = [i.get("code") or i.get("finding", {}).get("kind")
                             for i in fcs["evidence_check_after_correction"]]
    first_failure_snippet = ""
    if fcs["evidence_check_findings"]:
        first_failure_snippet = fcs["evidence_check_findings"][0].get("sentence") or fcs["evidence_check_findings"][0].get("why") or ""
    # permission/context
    fin_state = rec.get("investigation_state") if isinstance(rec.get("investigation_state"), dict) else {}
    budget = fin_state.get("budget") or {}
    ec_ctx = fin_state.get("execution_context") or {}
    turn_accounting = {}
    if isinstance(fv.get("turn_accounting"), dict):
        turn_accounting = fv["turn_accounting"]
    elif isinstance((fv.get("verdict_validation") or {}).get("turn_accounting"), dict):
        turn_accounting = fv["verdict_validation"]["turn_accounting"]
    # trace links
    trace_path = A.C.resolve_trace_path(rec)
    trace_project = A.rel_to_project(trace_path) if trace_path else None
    record_dir = Path(ent["source_dir"])
    record_file = record_dir / "records.json"
    if not record_file.exists():
        record_file = record_dir / "records.jsonl"
    rec_project = A.rel_to_project(record_file)
    case = {
        "schema": "failure17_case/1",
        "failure_id": cls["failure_id"],
        "key": key,
        "arm": arm,
        "mode": A.MODE_BY_ARM[arm],
        "version": A.C.ARM_META[arm]["version"],
        "sample_id": sid,
        "dataset": sample.get("dataset"),
        "task_set": sample.get("task_set"),
        "set_group": sample.get("set_group"),
        "score_primary": bool(sample.get("score_primary")),
        "truth": {"overall": truth_o, "local": truth_l},
        "raw": {"overall": raw_o, "local": raw_l, "overall_correct": raw_oc,
                "local_correct": raw_lc, "both_correct": raw_bc},
        "formal": {"overall": proj["formal_overall"], "local": proj["formal_local"],
                   "accepted": proj["accepted"], "overall_system_failure": proj["formal_overall"] == A.SYSTEM_FAILURE,
                   "local_system_failure": bool(A.MODE_BY_ARM[arm] == "deep" and proj["formal_local"] == A.SYSTEM_FAILURE)},
        "final_status": fs,
        "failure": {
            "first_candidate_id": first_candidate_id,
            "first_entry": first_entry,
            "first_issue_codes": first_issue_codes,
            "final_issue_codes": final_issue_codes,
            "objective_latest": fcs["objective_latest_status"],
            "evidence_check_status": fcs["evidence_check_status"],
            "correction_incomplete": fcs["correction_incomplete"],
            "final_issues": fcs["final_issues"],
            "evidence_check_findings": fcs["evidence_check_findings"],
            "evidence_check_after_correction": fcs["evidence_check_after_correction"],
            "first_failure_snippet": first_failure_snippet,
            "verdict_validation_checks": checks,
            "rule_locations": sorted({ref for code in (first_issue_codes + final_issue_codes)
                                      for ref in RULE_LOCATIONS.get(code or "", [])}),
        },
        "classification": cls,
        "source": {
            "path": sample.get("path"),
            "sha256": sample.get("sha256_expected"),
            "source_kind": ent.get("source_kind"),
            "source_label": ent.get("source_label"),
            "source_dir": ent.get("source_dir"),
            "record_file": rec_project,
            "record_file_href": A.rel_to_review(A.ROOT / rec_project),
            "trace_file": trace_project,
            "trace_file_href": A.rel_to_review(A.ROOT / trace_project) if trace_project else "",
            "case_file": f"failure17_cases/{cls['failure_id']}_{arm}_{sid}.json",
        },
        "inputs": {
            "image_path": tr.get("image_path") or rec.get("path"),
            "ground_truth_offline": tr.get("ground_truth"),
            "system_prompt_hash16": A.sha16(((tr.get("metadata") or {}).get("system_prompt") or {}).get("text", ""))
            if isinstance((tr.get("metadata") or {}).get("system_prompt"), dict) else None,
            "initial_user_message": (conv[0].get("value") if conv and isinstance(conv[0], dict) else None),
            "context_audit_summary": (tr.get("metadata") or {}).get("context_audit_summary"),
        },
        "tools": {
            "executed_order": rec.get("executed_order") or [],
            "expert_calls": rec.get("expert_calls"),
            "first_tool": rec.get("first_tool"),
            "pim_called": bool(rec.get("pim_called")),
            "failed_tool_calls": rec.get("failed_tool_calls") or [],
            "unavailable_tool_calls": rec.get("unavailable_tool_calls") or [],
            "events": A.trace_events(rec),
            "evidence_tokens": A.candidate_table(tr),
        },
        "budget": {
            "model_turns": rec.get("model_turns"),
            "model_call_attempts": rec.get("model_call_attempts"),
            "format_retries": rec.get("format_retries"),
            "truncated_calls": rec.get("truncated_calls"),
            "expert_calls": rec.get("expert_calls"),
            "domain_expert_limit": 5,
            "model_turn_limit": 6,
            "budget_exhausted_flag": fs.get("budget_exhausted"),
            "tracker_budget": budget,
            "final_execution_context": ec_ctx,
            "turn_accounting": turn_accounting,
            "permissions_timeline": A.trace_permissions(tr),
            "halting_reason": rec.get("halting_reason"),
        },
        "model_calls": A.model_call_summary(rec, full_last=4),
        "conversation": A.speech_turns(tr),
        "feedback_events": feedbacks,
        "candidate_chain": cchain,
        "report": rec.get("report"),
        "reasoning": rec.get("reasoning"),
        "synthesis": {
            "status": rec.get("synthesis_status"),
            "failure_reason": rec.get("synthesis_failure_reason"),
            "text": rec.get("synthesis"),
            "check": fv.get("synthesis_check"),
        },
        "report_check": fv.get("report_check"),
        "final_verdict_core": {k: fv.get(k) for k in (
            "verdict", "verdict_status", "request_mode", "report", "report_check",
            "model_candidate", "conclusion", "final_status", "evidence_check") if k in fv},
        "evaluation_counting": {
            "included_in_formal_denominator": bool(sample.get("score_primary")),
            "counted_as": "system_failure" if proj["formal_overall"] == A.SYSTEM_FAILURE else "valid",
            "raw_overall_correct": raw_oc,
            "formal_overall_correct": bool(proj["formal_overall"] == truth_o and proj["formal_overall"] != A.SYSTEM_FAILURE) if truth_o else None,
            "note": "系统失败保留在正式分母，计为未正确；raw仅审计，不得计入正式正确。",
        },
    }
    case_file = OUT / f"{cls['failure_id']}_{arm}_{sid}.json"
    A.write_json(case_file, case)
    return case


def md_escape(text):
    return str(text or "").replace("|", "\\|").replace("\n", " ")


def write_case_md(case):
    c = case["classification"]
    f = case["failure"]
    lines = [
        f"# {case['failure_id']} — {case['arm']} `{case['sample_id']}`",
        "",
        f"- 模式/版本：{case['mode']} / {case['version']}",
        f"- 真值（仅离线）：总体 `{case['truth']['overall']}`，局部 `{case['truth']['local']}`",
        f"- raw：`{case['raw']['overall']}` / `{case['raw']['local']}`（总体正确={case['raw']['overall_correct']}，局部正确={case['raw']['local_correct']}）",
        f"- formal：`{case['formal']['overall']}` / `{case['formal']['local']}`（accepted={case['formal']['accepted']}）",
        f"- 最终状态：`{case['final_status'].get('failure_reason')}` / `{case['final_status'].get('failure_category')}`；修复机会：{c['model_had_repair_opportunity']}",
        f"- 工具顺序：`{case['tools']['executed_order']}`；calls={case['tools']['expert_calls']}；turns={case['budget']['model_turns']}；attempts={case['budget']['model_call_attempts']}；retries={case['budget']['format_retries']}；truncated={case['budget']['truncated_calls']}",
        f"- 主类：**{c['primary_category']} {c['primary_name']}**；次要：{', '.join(c['secondary_categories']) or '—'}",
        f"- 明确误拒={c['false_reject_confirmed']}；被拒文本确证模型错误={c['true_model_error_in_rejected_output']}；协议/预算={c['protocol_or_budget_issue']}；需人工复核={c['manual_review_needed']}；可恢复性={c['recoverability']}",
        f"- 版本影响：{c['versions']}",
        f"- 对 A1+B0 影响：{c['affects_A1_B0']}",
        "",
        "## 首次/最终失败点",
        "",
        f"- 首次失败候选：`{f.get('first_candidate_id')}` (`{f.get('first_entry')}`) → `{f.get('first_issue_codes')}`",
        f"- 最终失败码：`{f.get('final_issue_codes')}`；objective_latest={f.get('objective_latest')}；evidence_check={f.get('evidence_check_status')}；correction_incomplete={f.get('correction_incomplete')}",
        f"- 命中/规则位置：{'; '.join(case['failure']['rule_locations']) or '—'}",
        f"- 首次命中片段：{md_escape(f.get('first_failure_snippet'))}",
        "",
        "## 逐项校验失败文本（最终候选）",
        "",
    ]
    for i, issue in enumerate(f.get("final_issues") or [], 1):
        lines.append(f"{i}. [{issue.get('layer')}/{issue.get('category')}] `{issue.get('code')}`: {md_escape(issue.get('message'))}")
        d = issue.get("details") or {}
        if d.get("sentence"):
            lines.append(f"   - 原文：`{md_escape(d.get('sentence'))}`")
        if d.get("cited"):
            lines.append(f"   - cited={d.get('cited')} actual_state={d.get('actual_state')}")
        if issue.get("finding"):
            ff = issue["finding"]
            lines.append(f"   - finding: kind={ff.get('kind')} value={ff.get('value')} why={md_escape(ff.get('why'))}")
        lines.append(f"   - 反馈：{md_escape(issue.get('feedback'))}")
    lines += ["", "## 模型原始正式回答（最终候选）", ""]
    for cand in case["candidate_chain"]["candidates"][-2:]:
        lines.append(f"### 候选 {cand['candidate_id']} ({cand['entry']}; status={cand['objective_status']}; adopted={cand['adopted']}; rejected={cand['rejected_reason']})")
        lines.append("")
        lines.append("```text")
        lines.append(str(cand.get("raw_output") or "")[:6000])
        lines.append("```")
        lines.append("")
    lines += ["## 控制器反馈与模型纠正", ""]
    for fb in case["feedback_events"]:
        if fb["kind"].startswith("feedback:"):
            lines.append(f"### {fb['kind']} (conversation #{fb['index']})")
            lines.append("")
            lines.append("```text")
            lines.append(str(fb.get("text") or "")[:3000])
            lines.append("```")
            if fb.get("next_model_output"):
                lines.append("模型下一输出：")
                lines.append("```text")
                lines.append(str(fb["next_model_output"])[:4000])
                lines.append("```")
            lines.append("")
    lines += ["## 审计七问（本案例）", ""]
    for label, key in [
        ("初始模型是否出错？", "initial_model_error"),
        ("控制器是否发现问题？", "controller_correctly_detected"),
        ("问题是否值得阻止最终裁决？", "worth_blocking"),
        ("反馈是否准确可执行？", "feedback_accurate_actionable"),
        ("模型是否有实际修复机会？", "model_had_repair_opportunity"),
        ("最终失败直接原因？", "direct_failure_cause"),
        ("是否属于冻结前必须修复工程问题？", "must_fix_before_freeze"),
        ("建议修复/处理？", "recommended_fix"),
        ("raw/form差异与恢复性？", "raw_wrong_note"),
    ]:
        lines.append(f"- **{label}** {c.get(key)}")
    lines.append("")
    lines.append(f"原始记录：`{case['source']['record_file']}`；轨迹：`{case['source']['trace_file']}`")
    md_path = OUT / (Path(case["source"]["case_file"]).stem + ".md")
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    cases = []
    for arm in A.ARMS:
        for sid, ent in ARMS[arm].items():
            rec = ent["record"]
            tr = A.C.trace_of(rec)
            fv = tr.get("final_verdict") if isinstance(tr.get("final_verdict"), dict) else {}
            fs = fv.get("final_status") if isinstance(fv.get("final_status"), dict) else {}
            if not fs.get("validation_failed"):
                continue
            key = f"{arm}|{sid}"
            if key not in CLASS:
                raise SystemExit(f"missing classification for {key}")
            case = collect_case(arm, sid, ent, TRUTH[sid])
            write_case_md(case)
            cases.append(case)
    if len(cases) != 17:
        raise SystemExit(f"expected 17 failures, got {len(cases)}")
    summary_rows = []
    counts = Counter()
    for c in sorted(cases, key=lambda x: x["failure_id"]):
        cl = c["classification"]
        counts[cl["primary_category"]] += 1
        row = {
            "failure_id": c["failure_id"], "arm": c["arm"], "mode": c["mode"],
            "sample_id": c["sample_id"], "dataset": c["dataset"], "task_set": c["task_set"],
            "truth_overall": c["truth"]["overall"], "truth_local": c["truth"]["local"],
            "raw_overall": c["raw"]["overall"], "raw_local": c["raw"]["local"],
            "formal_overall": c["formal"]["overall"], "formal_local": c["formal"]["local"],
            "raw_overall_correct": c["raw"]["overall_correct"],
            "raw_local_correct": c["raw"]["local_correct"],
            "raw_both_correct": c["raw"]["both_correct"],
            "formal_accepted": c["formal"]["accepted"],
            "failure_reason": c["final_status"].get("failure_reason"),
            "failure_category": c["final_status"].get("failure_category"),
            "first_issue_codes": ";".join(c["failure"]["first_issue_codes"]),
            "final_issue_codes": ";".join(c["failure"]["final_issue_codes"]),
            "executed_order": ";".join(c["tools"]["executed_order"]),
            "expert_calls": c["tools"]["expert_calls"],
            "model_turns": c["budget"]["model_turns"],
            "model_call_attempts": c["budget"]["model_call_attempts"],
            "format_retries": c["budget"]["format_retries"],
            "truncated_calls": c["budget"]["truncated_calls"],
            "pim_called": c["tools"]["pim_called"],
            "budget_exhausted": c["final_status"].get("budget_exhausted"),
            "correction_attempted": c["final_status"].get("correction_attempted"),
            "correction_adopted": c["final_status"].get("correction_adopted"),
            "extra_final_only_used": bool((((c["final_verdict_core"].get("evidence_check") or {}))).get("adoption_reason") == "extra_final_only_passed_validation") or bool(c["budget"].get("turn_accounting", {}).get("extra_final_validation_turns")),
            "synthesis_status": c["synthesis"]["status"],
            "primary_category": cl["primary_category"], "primary_name": cl["primary_name"],
            "secondary_categories": ";".join(cl["secondary_categories"]),
            "false_reject_confirmed": cl["false_reject_confirmed"],
            "true_model_error_in_rejected_output": cl["true_model_error_in_rejected_output"],
            "protocol_or_budget_issue": cl["protocol_or_budget_issue"],
            "manual_review_needed": cl["manual_review_needed"],
            "recoverability": cl["recoverability"],
            "must_fix_before_freeze": cl["must_fix_before_freeze"],
            "affects_A1_B0": cl["affects_A1_B0"],
            "model_had_repair_opportunity": cl["model_had_repair_opportunity"],
            "record_file": c["source"]["record_file"], "trace_file": c["source"]["trace_file"],
            "trace_href": c["source"]["trace_file_href"],
            "case_file": c["source"]["case_file"],
        }
        summary_rows.append(row)
    A.write_csv(A.AUDIT / "failure17_summary.csv", summary_rows)
    payload = {
        "schema": "failure17_summary/1",
        "count": len(cases),
        "by_arm": dict(Counter(c["arm"] for c in cases)),
        "primary_category_counts": dict(counts),
        "false_reject_confirmed": sum(1 for c in cases if c["classification"]["false_reject_confirmed"]),
        "true_model_error_in_rejected_output": sum(1 for c in cases if c["classification"]["true_model_error_in_rejected_output"]),
        "protocol_or_budget_issue": sum(1 for c in cases if c["classification"]["protocol_or_budget_issue"]),
        "manual_review_needed": sum(1 for c in cases if c["classification"]["manual_review_needed"]),
        "raw_overall_correct": {
            "A0": 0, "A1": 4, "B0": 0, "B1": 4,
            "detail": {c["failure_id"]: bool(c["raw"]["overall_correct"]) for c in cases}},
        "cases": [{
            "failure_id": c["failure_id"], "arm": c["arm"], "sample_id": c["sample_id"],
            "failure_id_key": c["key"],
            "truth": c["truth"], "raw": c["raw"], "formal": c["formal"],
            "final_status": c["final_status"], "failure_codes": c["failure"]["final_issue_codes"],
            "first_codes": c["failure"]["first_issue_codes"],
            "primary_category": c["classification"]["primary_category"],
            "primary_name": c["classification"]["primary_name"],
            "secondary_categories": c["classification"]["secondary_categories"],
            "flags": {k: c["classification"][k] for k in (
                "false_reject_confirmed", "true_model_error_in_rejected_output",
                "protocol_or_budget_issue", "manual_review_needed",
                "recoverability", "must_fix_before_freeze")},
            "answers": {k: c["classification"][k] for k in (
                "initial_model_error", "controller_correctly_detected", "worth_blocking",
                "feedback_accurate_actionable", "model_had_repair_opportunity",
                "direct_failure_cause", "must_fix_before_freeze", "recommended_fix",
                "raw_wrong_note", "versions", "affects_A1_B0")},
            "case_file": c["source"]["case_file"],
            "trace_file": c["source"]["trace_file"],
        } for c in sorted(cases, key=lambda x: x["failure_id"])],
    }
    A.write_json(A.AUDIT / "failure17_summary.json", payload)
    print("wrote", len(cases), "cases; primary", dict(counts))


if __name__ == "__main__":
    main()
