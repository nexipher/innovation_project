#!/usr/bin/env python3
"""Read-only §14.199.2a offline replay: original stored validation vs fixed validator.

Uses §14.198 historical records/traces from the protected main worktree; never
writes historical files.  No model/expert/GPU execution.
"""
from __future__ import annotations

import copy
import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

FIX_ROOT = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
MAIN_ROOT = Path("/root/autodl-tmp/innovation_project")
EXP = MAIN_ROOT / "sft_data/trufor_full_regression_14198_20261224"
AUDIT = MAIN_ROOT / "sft_data/controller_final_audit_14199_1_20261225"
OUT = FIX_ROOT / "sft_data/controller_objective_fix_14199_2a_20261225"
sys.path.insert(0, str(FIX_ROOT))

from experts.capabilities import load_registry  # noqa: E402
from state_machine.controller import (  # noqa: E402
    _latest_candidate_regions,
    _same_region_citation_findings,
    _structured_region_citation_findings,
)
from state_machine.final_status import derive_final_status  # noqa: E402
from state_machine.validation_pipeline import evaluate_objective_facts  # noqa: E402
from utils.evidence_ledger import Ledger  # noqa: E402
from utils.eval_metrics import project_prediction  # noqa: E402

REGISTRY = load_registry()
ARMS = ("A0", "A1", "B0", "B1")
MODE = {"A0": "fast", "A1": "fast", "B0": "deep", "B1": "deep"}
VERSION = {"A0": "§14.196 baseline fast", "A1": "§14.197 new fast",
           "B0": "§14.196 baseline deep", "B1": "§14.197 new deep"}


def jwrite(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def wcsv(path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fields = fields or list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fields})


def load_arm_indexes():
    out = {}
    for arm in ARMS:
        p = EXP / ("fast" if arm[0] == "A" else "deep") / arm / "index.json"
        d = json.loads(p.read_text(encoding="utf-8"))
        samples = []
        for s in (d.get("reused_samples") or []) + (d.get("new_samples") or []):
            samples.append(s)
        out[arm] = {"index": d, "samples": samples}
    return out


def trace_of(entry):
    return json.loads(Path(entry["trace_path"]).read_text(encoding="utf-8"))


def _tool_maps(trace):
    tb = (trace.get("metadata") or {}).get("tool_bindings") or {}
    tool_names = {}
    for call, info in tb.items():
        if isinstance(info, dict) and info.get("expert"):
            tool_names[info["expert"]] = call
    served = [v["expert"] for v in tb.values() if isinstance(v, dict) and v.get("expert")]
    return tb, tool_names, served


def _measurement_turns(trace):
    meta = trace.get("metadata") or {}
    turns = {}
    for ev in meta.get("investigation_events") or []:
        if not isinstance(ev, dict):
            continue
        if ev.get("kind") == "expert_measurement" and ev.get("evidence_id"):
            turns[str(ev["evidence_id"])] = int(ev.get("turn") or ev.get("model_turn") or 0)
    snap = meta.get("investigation_state") or {}
    for dim_key in ("global_investigation", "local_investigation"):
        for m in (snap.get(dim_key) or {}).get("measurements") or []:
            if isinstance(m, dict) and m.get("evidence_id"):
                turns.setdefault(str(m["evidence_id"]), int(m.get("turn") or 0))
    return turns


def _state_at_turn(trace, turn, entry_hint=""):
    """Best-effort reconstruction of evidence state visible at a verdict turn."""
    meta = trace.get("metadata") or {}
    chain = list(trace.get("evidence_chain") or [])
    turns = _measurement_turns(trace)
    T = int(turn or 0)
    if T <= 0:
        T = max(turns.values()) if turns else 0
    visible = [tok for tok in chain if turns.get(str(tok.get("evidence_id")), 0) <= T]
    # Build snapshot based on the final frozen snapshot but filter measurements
    # to those already executed at this verdict turn.
    final_snap = meta.get("investigation_state") or {}
    snap = copy.deepcopy(final_snap)
    for dim_key in ("global_investigation", "local_investigation"):
        dim = snap.get(dim_key) or {}
        meas = [m for m in (dim.get("measurements") or [])
                if isinstance(m, dict) and int(m.get("turn") or 0) <= T]
        dim["measurements"] = meas
        dim["measured_tools"] = [m.get("tool") for m in meas if m.get("tool")]
        dim["measured_experts"] = [m.get("expert") for m in meas if m.get("expert")]
        dim["status"] = "Measured" if meas else "Unmeasured"
        dim["status_detail"] = "measured" if meas else "unmeasured"
        dim["failed_tools"] = []
        dim["failures"] = []
    tb, _, served = _tool_maps(trace)
    measured_sources = {}
    for m in (snap.get("global_investigation", {}).get("measurements", [])
              + snap.get("local_investigation", {}).get("measurements", [])):
        if m.get("expert"):
            measured_sources[m["expert"]] = m.get("evidence_id")
    for dim_key in ("global_investigation", "local_investigation"):
        dim = snap.get(dim_key) or {}
        if dim_key == "global_investigation":
            unused = [s for s in served if "probe" in s and s not in measured_sources]
        else:
            unused = [s for s in served if any(x in s for x in ("trufor", "pim"))
                      and s not in measured_sources]
        dim["served_experts"] = served
        dim["available_experts"] = unused
        dim["unused_experts"] = unused
    tools_allowed = not (entry_hint in ("evidence_correction", "extra_final_only",
                                        "closing_turn", "forced_closing"))
    snap["execution_context"] = {
        "phase": "investigation" if tools_allowed else "formal_verdict",
        "tools_allowed": tools_allowed,
        "allowed_tools": sorted(tb) if tools_allowed else [],
        "budget_exhausted": False,
        "model_turns_used": T,
        "expert_calls_used": len(measured_sources),
    }
    snap["budget"] = {"exhausted": False}
    return visible, snap, T


def _issue_code(obj):
    if not isinstance(obj, dict):
        return str(obj)
    return str(obj.get("code") or obj.get("kind") or obj.get("category") or "issue")


def _before_codes(cand):
    out = []
    for key in ("objective_issues", "issues"):
        for item in cand.get(key) or []:
            out.append(_issue_code(item))
    return sorted(set(out))


def validate_candidate(raw, parsed, visible, snap, mode, served, tool_names, tool_bindings):
    sysmsgs = []
    led = Ledger.from_session(
        visible, skipped_sources=set(), served=served,
        tool_names=tool_names, strict_local_aliases=(mode == "fast"))
    ledger_findings = led.findings(raw or "")
    regions = _latest_candidate_regions(visible)
    region_findings = _same_region_citation_findings(raw or "", regions)
    structured = _structured_region_citation_findings(
        raw or "", parsed or {}, regions, visible)
    res = evaluate_objective_facts(
        raw or "", parsed or {}, snap, visible,
        capabilities=REGISTRY, tool_names=tool_names, served_sources=served,
        request_mode=mode, has_local_capability=(mode == "deep"),
        ledger=led, ledger_findings=ledger_findings,
        region_findings=region_findings,
        structured_region_findings=structured)
    return res


def main():
    indexes = load_arm_indexes()
    manifest_rows, session_rows, verdict_rows = [], [], []
    changed_rows = []
    summary_counter = Counter()
    by_arm = defaultdict(Counter)
    pass_to_fail = []
    fail_to_pass = []
    failure17_before_after = {}
    all_sessions = {}
    for arm in ARMS:
        mode = MODE[arm]
        for entry in indexes[arm]["samples"]:
            sid = entry["sample_id"]
            tr = trace_of(entry)
            meta = tr.get("metadata") or {}
            fv = tr.get("final_verdict") or {}
            fs = fv.get("final_status") or {}
            old_accepted = bool(fs.get("verdict_accepted"))
            old_failed = bool(fs.get("validation_failed"))
            # subset labels from §14.198 per_image reference (read-only map)
            rec = {
                "sample_id": sid, "arm": arm, "mode": mode,
                "subset": entry.get("source_label") or "",
                "truth_image": tr.get("ground_truth") or {},
            }
            all_sessions[(arm, sid)] = {
                "trace": tr, "record": entry, "accepted": old_accepted,
                "failed": old_failed, "final_status": fs}
            trace_ok = bool(tr.get("evidence_chain") is not None and fv)
            manifest_rows.append({
                "sample_id": sid, "arm": arm, "mode": mode,
                "runtime_version": VERSION[arm],
                "original_runtime_commit": indexes[arm]["index"].get("target_runtime_commit"),
                "replay_validator": "controller_objective_fix_14199_2a",
                "source_label": entry.get("source_label") or "",
                "source_dir": entry.get("source_dir") or "",
                "trace_path": entry.get("trace_path") or "",
                "trace_sha16": hashlib.sha256(
                    Path(entry["trace_path"]).read_bytes()).hexdigest()[:16],
                "original_model_output_complete": bool(
                    tr.get("conversation") or fv.get("report")),
                "evidence_chain_complete": bool(tr.get("evidence_chain") is not None),
                "state_recoverable": bool(meta.get("investigation_state_snapshots")
                                          or meta.get("investigation_state")),
                "budget_recoverable": bool(meta.get("investigation_state")
                                           or meta.get("model_turn_count") is not None),
                "full_replay_supported": bool(trace_ok),
                "limitation": ("verdict-turn snapshot reconstructed from "
                               "historical measurement turns; full controller/"
                               "policy replay is not performed (no new model call)"),
            })
            if not trace_ok:
                summary_counter["unreplayable"] += 1
                by_arm[arm]["unreplayable"] += 1
                continue
            tb, tool_names, served = _tool_maps(tr)
            _craw = (fv.get("validation_pipeline") or {}).get("candidates")
            if isinstance(_craw, dict):
                _craw = _craw.get("candidates")
            if isinstance(_craw, dict):
                _craw = list(_craw.values())
            cands = list(_craw or []) if isinstance(_craw, (list, tuple)) else []
            cands = [
                (c if isinstance(c, dict)
                 else {"candidate_id": f"v{i+1}", "entry": "legacy_string",
                       "raw_output": str(c), "parsed_verdict": {}})
                for i, c in enumerate(cands)]
            if not cands:
                # Older/simplified log: project the final verdict as one candidate.
                cands = [{
                    "candidate_id": "v1", "entry": "final_verdict", "raw_output": "",
                    "parsed_verdict": {k: fv.get(k) for k in (
                        "verdict", "local_manipulation", "suspicious_regions",
                        "certainty", "primary_evidence", "report")},
                    "objective_status": ("failed" if old_failed else "pass"),
                    "objective_issues": (fv.get("evidence_check") or {}).get("findings") or [],
                    "check_turn": meta.get("model_turn_count") or 0,
                    "adopted": old_accepted,
                }]
            cand_results = []
            first_div = None
            # For a synthetic candidate with empty raw_output, reuse report/reasoning
            for idx, cand in enumerate(cands):
                raw = cand.get("raw_output") or ""
                parsed = cand.get("parsed_verdict") or {}
                if not raw and parsed:
                    raw = "<verdict>" + json.dumps(parsed, ensure_ascii=False) + "</verdict>"
                turn = int(cand.get("check_turn") or 0)
                if turn <= 0:
                    turn = int(meta.get("model_turn_count") or 0)
                visible, snap, T = _state_at_turn(tr, turn, str(cand.get("entry") or ""))
                res = validate_candidate(raw, parsed, visible, snap, mode,
                                         served, tool_names, tb)
                new_codes = [_issue_code(i) for i in res.get("defects") or []]
                before = _before_codes(cand)
                new_pass = not new_codes
                old_pass = not before
                if new_pass and not old_pass and first_div is None:
                    first_div = {"candidate_id": cand.get("candidate_id"),
                                 "turn": T, "entry": cand.get("entry"),
                                 "note": "here first path divergence; later historical trajectory cannot represent fixed-model behavior"}
                cand_results.append({
                    "candidate_id": cand.get("candidate_id"), "entry": cand.get("entry"),
                    "turn": T, "old_pass": old_pass, "new_pass": new_pass,
                    "before_codes": before, "after_codes": sorted(set(new_codes)),
                    "state_tokens": len(visible),
                    "raw_chars": len(raw),
                    "old_adopted": bool(cand.get("adopted")),
                })
                verdict_rows.append({
                    "arm": arm, "mode": mode, "sample_id": sid,
                    "candidate_id": cand.get("candidate_id"), "entry": cand.get("entry"),
                    "turn": T, "old_objective_status": cand.get("objective_status"),
                    "before_codes": before, "new_pass": new_pass,
                    "after_codes": sorted(set(new_codes)),
                    "visible_evidence_ids": [t.get("evidence_id") for t in visible],
                    "first_path_divergence": bool(first_div and first_div["candidate_id"] == cand.get("candidate_id")),
                    "raw_output_sha16": hashlib.sha256(raw.encode()).hexdigest()[:16],
                    "raw_output_chars": len(raw),
                })
            # Session-level matrix.  Accepted sessions are judged on their
            # actually adopted candidate(s); failed sessions on the last
            # originally failing candidate.  Earlier superseded candidates are
            # diagnostic only, not the session's formal output.
            failing = [c for c in cand_results if not c["old_pass"]]
            adopted = [c for c in cand_results if c["old_adopted"]] or cand_results[-1:]
            if old_failed:
                last_failing = failing[-1] if failing else (cand_results[-1] if cand_results else None)
                resolved = bool(last_failing and last_failing["new_pass"])
                category = "fail->pass" if resolved else "fail->fail"
                session_focus = ([last_failing] if last_failing else [])
            elif old_accepted:
                if adopted and all(c["new_pass"] for c in adopted):
                    category = "pass->pass"
                else:
                    category = "pass->fail"
                session_focus = adopted
            else:
                category = "unreplayable"
                session_focus = []
            raw_o = fv.get("verdict")
            formal_o = raw_o if old_accepted else "SYSTEM_FAILURE"
            new_codes_session = sorted({code for c in session_focus
                                        for code in c["after_codes"]})
            row = {
                "arm": arm, "mode": mode, "sample_id": sid,
                "source_label": entry.get("source_label") or "",
                "original_formal_status": (
                    "accepted" if old_accepted else "system_failure" if old_failed else "other"),
                "original_verdict": raw_o,
                "original_formal_verdict": formal_o,
                "original_adopted_candidate": next(
                    (c["candidate_id"] for c in cand_results if c["old_adopted"]), ""),
                "n_candidates": len(cand_results),
                "n_old_failing_candidates": len(failing),
                "n_new_failing_candidates": sum(1 for c in cand_results if not c["new_pass"]),
                "new_verdict_layer_result": (
                    "pass" if session_focus and all(c["new_pass"] for c in session_focus)
                    else "fail" if session_focus else "unreplayable"),
                "change_category": category,
                "new_defect_codes": ";".join(new_codes_session),
                "first_path_divergence_candidate": first_div["candidate_id"] if first_div else "",
                "first_path_divergence_turn": first_div["turn"] if first_div else "",
                "replay_note": (
                    "verdict-layer offline replay with verdict-turn visible evidence; "
                    "no new MLLM call; not a formal re-evaluation score"),
            }
            session_rows.append(row)
            summary_counter[category] += 1
            by_arm[arm][category] += 1
            if category == "pass->fail":
                pass_to_fail.append((arm, sid, cand_results, row))
                changed_rows.append(row)
            elif category == "fail->pass":
                fail_to_pass.append((arm, sid, cand_results, row))
                changed_rows.append(row)
            elif category == "fail->fail" and old_failed:
                changed_rows.append(row)
            if first_div:
                changed_rows.append({**row, "change_category": "path_divergence:" + category})
    # All statistics are derived from per-session rows and checked for
    # total/arm/category/subset consistency.
    cat_from_sessions = Counter(r["change_category"] for r in session_rows)
    arm_cat = defaultdict(Counter)
    for r in session_rows:
        arm_cat[r["arm"]][r["change_category"]] += 1
    subset_cat = defaultdict(Counter)
    subset_group = {}
    for r in session_rows:
        label = r["source_label"] or ""
        grp = ("orig60" if ("orig" in label or "remaining44" in label) else
               "cross80" if any(k in label for k in
                                ("cross", "eval30", "pilot50", "A1Fix60 cross80"))
               else "other")
        subset_group[r["sample_id"]] = grp
        subset_cat[grp][r["change_category"]] += 1
    arm_totals = Counter(r["arm"] for r in session_rows)
    total = len(session_rows)
    consistency = {
        "total_sessions": total,
        "total_expected": 560,
        "total_ok": total == 560,
        "arm_totals": dict(sorted(arm_totals.items())),
        "arm_totals_ok": all(arm_totals.get(a, 0) == 140 for a in ARMS),
        "category_sum": sum(cat_from_sessions.values()),
        "category_sum_ok": sum(cat_from_sessions.values()) == total,
        "by_arm_category_sums": {
            a: sum(arm_cat[a].values()) for a in ARMS},
        "by_arm_category_sums_ok": all(
            sum(arm_cat[a].values()) == arm_totals.get(a, 0) for a in ARMS),
        "subset_totals": {k: sum(v.values()) for k, v in subset_cat.items()},
        "subset_sum_ok": sum(
            sum(v.values()) for v in subset_cat.values()) == total,
        "by_subset_category": {
            k: dict(sorted(v.items())) for k, v in sorted(subset_cat.items())},
    }
    assert consistency["total_ok"] and consistency["arm_totals_ok"]
    assert consistency["category_sum_ok"] and consistency["by_arm_category_sums_ok"]
    assert consistency["subset_sum_ok"]
    # write 560 outputs
    wcsv(OUT / "replay560_manifest.csv", manifest_rows)
    wcsv(OUT / "replay560_per_session.csv", session_rows)
    with open(OUT / "replay560_per_verdict.jsonl", "w", encoding="utf-8") as fh:
        for r in verdict_rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    wcsv(OUT / "changed_validation_cases.csv", changed_rows)
    jwrite(OUT / "replay560_summary.json", {
        "schema": "replay560_summary/1",
        "replay_kind": "verdict-layer objective validation offline replay; no controller/model rerun",
        "n_sessions": total,
        "n_verdicts": len(verdict_rows),
        "categories": dict(sorted(cat_from_sessions.items())),
        "by_arm": {arm: dict(sorted(arm_cat[arm].items())) for arm in ARMS},
        "arm_totals": dict(sorted(arm_totals.items())),
        "by_subset_group": {
            k: dict(sorted(v.items())) for k, v in sorted(subset_cat.items())},
        "consistency_checks": consistency,
        "note": ("pass->pass/fail->pass/fail->fail/pass->fail are defined at the "
                 "verdict layer using the historical candidate outputs and the "
                 "verdict-turn visible evidence state; they are not formal model "
                 "rerun scores. All counts are derived from replay560_per_session.csv."),
    })
    # failure17 before/after derived from failure case metadata + replay rows
    attr = json.loads((AUDIT / "analysis/failure17_primary_attribution.json").read_text())
    summary17 = json.loads((AUDIT / "failure17_summary.json").read_text())
    by_key = {(r["arm"], r["sample_id"]): r for r in session_rows}
    f17_rows = []
    for case in summary17["cases"]:
        arm, sid = case["arm"], case["sample_id"]
        r = by_key.get((arm, sid), {})
        verdicts = [v for v in verdict_rows if v["arm"] == arm and v["sample_id"] == sid]
        orig_before = []
        # last candidate's new result (closest proxy for original formal failure)
        last = verdicts[-1] if verdicts else {}
        orig_before = list(last.get("before_codes") or [])
        after = list(last.get("after_codes") or [])
        all_after = sorted({c for v in verdicts for c in v["after_codes"]})
        flags = copy.deepcopy(case["flags"])
        if case["failure_id"] == "F17-04":
            flags.update({
                "false_reject_confirmed": False,
                "true_model_error_in_rejected_output": True,
                "manual_review_needed": True,
                "v2_review_note": (
                    "V1将近似界值列为控制器误拒；V2描述性不等式仍拒绝"
                    "‘c1/c2响应>0.9’，因c2=0.898512不满足严格>0.9。"
                    "拒绝依据为真实数值不精确，边界是否可接受近似仍需人工确认。"),
            })
        elif case["failure_id"] == "F17-07":
            flags.update({
                "false_reject_confirmed": False,
                "true_model_error_in_rejected_output": True,
                "manual_review_needed": False,
                "v2_review_note": (
                    "V1把可靠性<0.2误识别为规则阈值；V2字段角色修复后可靠性<0.2"
                    "与mean_response>0.77均通过，仅剩面积分数<0.002错误"
                    "（area_fraction: c1=0.002334, c2=0.000565, c3=0.00026），"
                    "拒绝合理；feedback已指出正确字段、候选和实际值。"),
            })
        elif case["failure_id"] == "F17-13":
            flags.update({
                "false_reject_confirmed": True,
                "true_model_error_in_rejected_output": False,
                "manual_review_needed": False,
                "v2_review_note": (
                    "primary_evidence组合引用规范化通过；PIM句为‘PIM尚未测量，"
                    "但根据共享规则，PIM未在原请求区域复现异常，不能直接否定"
                    "TruFor的独立证据’，属明确条件规则复述（非既成测量声明），"
                    "V2按完整上下文放行；report未出现PIM句。"),
            })
        f17 = {
            "failure_id": case["failure_id"], "arm": arm, "sample_id": sid,
            "truth": case["truth"], "raw": case["raw"], "formal": case["formal"],
            "primary_category": case["primary_category"], "primary_name": case["primary_name"],
            "flags": flags,
            "before_codes": sorted(set(orig_before)),
            "after_codes": after,
            "all_candidates_after_codes": all_after,
            "last_candidate": last.get("candidate_id"),
            "last_candidate_before_codes": last.get("before_codes"),
            "last_candidate_after_codes": last.get("after_codes"),
            "last_candidate_new_pass": last.get("new_pass"),
            "session_change_category": r.get("change_category"),
            "first_path_divergence_candidate": r.get("first_path_divergence_candidate"),
            "first_path_divergence_turn": r.get("first_path_divergence_turn"),
            "raw_overall_correct": case["raw"].get("overall_correct"),
            "raw_local_correct": case["raw"].get("local_correct"),
            "requires_model_rerun": bool(
                (flags.get("manual_review_needed") or
                 flags.get("true_model_error_in_rejected_output")
                 or not last.get("new_pass"))),
            "note": ("verdict-layer before/after using verdict-turn visible evidence; "
                     "after first divergence later trajectory is historical only"),
        }
        failure17_before_after[case["failure_id"]] = f17
        f17_rows.append(f17)
    jwrite(OUT / "failure17_before_after.json", {
        "schema": "failure17_before_after/1",
        "cases": failure17_before_after,
        "summary": {
            "n": len(f17_rows),
            "last_candidate_now_pass": sum(1 for r in f17_rows if r["last_candidate_new_pass"]),
            "last_candidate_still_fail": sum(1 for r in f17_rows if not r["last_candidate_new_pass"]),
        },
    })
    f_fields = ["failure_id", "arm", "sample_id", "primary_category", "primary_name",
                "before_codes", "after_codes", "last_candidate", "last_candidate_before_codes",
                "last_candidate_after_codes", "last_candidate_new_pass",
                "session_change_category", "first_path_divergence_candidate",
                "first_path_divergence_turn", "raw_overall_correct", "raw_local_correct",
                "requires_model_rerun"]
    wcsv(OUT / "failure17_before_after.csv", f17_rows, f_fields)
    # certainty review: six historical accepted failed certainty check + one per case
    cert_rows = []
    for (arm, sid), info in all_sessions.items():
        fv = info["trace"].get("final_verdict") or {}
        cert = fv.get("certainty_check") or {}
        if cert.get("status") == "failed" or (info["accepted"] and cert.get("remaining_issues")):
            sess = by_key.get((arm, sid), {})
            cert_rows.append({
                "arm": arm, "sample_id": sid,
                "original_accepted": info["accepted"],
                "original_certainty_check_status": cert.get("status"),
                "original_remaining_issues": json.dumps(cert.get("remaining_issues") or [], ensure_ascii=False),
                "original_final_certainty": fv.get("certainty"),
                "original_model_certainty": ((fv.get("model_candidate") or {}) if isinstance(fv.get("model_candidate"), dict) else {}) and None or None,
                "new_verdict_layer_result": sess.get("new_verdict_layer_result"),
                "new_defect_codes": sess.get("new_defect_codes"),
                "change_category": sess.get("change_category"),
                "recognized_under_fixed_validator": "certainty_invalid" in (sess.get("new_defect_codes") or ""),
            })
    wcsv(OUT / "certainty_review.csv", cert_rows)
    # fast status audit: 9 original fast validation failures + offline projection
    fast_rows = []
    for arm in ("A0", "A1"):
        for entry in indexes[arm]["samples"]:
            sid = entry["sample_id"]
            info = all_sessions.get((arm, sid))
            if not info or not info["failed"]:
                continue
            fv = info["trace"].get("final_verdict") or {}
            fs = info["final_status"]
            meta = info["trace"].get("metadata") or {}
            ab = (meta.get("abstention_reasons") or {}).get("overall") or {}
            projected = copy.deepcopy(fv)
            projected["verdict_validation_failed"] = True
            pfs = derive_final_status(projected)
            # classify_abstention_reasons with fixed field (best-effort call)
            try:
                from state_machine.abstention_reasons import classify_abstention_reasons
                fixed_ab = classify_abstention_reasons(
                    overall_label=fv.get("verdict"), local_label=fv.get("local_manipulation"),
                    investigation_state=meta.get("investigation_state") or {},
                    verdict_status=fv.get("verdict_status"),
                    verdict_validation_failed=True,
                    halting_reason=meta.get("halting_reason") or None,
                    budget_exhausted=bool(fs.get("budget_exhausted")),
                    format_failure=False,
                    model_reasoning="", model_report=fv.get("report") or "",
                )
                fab = fixed_ab.get("overall") or {}
            except Exception as exc:  # noqa: BLE001
                fab = {"abstention_kind": "error:" + str(exc)[:80]}
            fast_rows.append({
                "arm": arm, "sample_id": sid,
                "original_verdict": fv.get("verdict"),
                "original_final_status_validation_failed": fs.get("validation_failed"),
                "original_verdict_validation_failed_field": fv.get("verdict_validation_failed"),
                "original_abstention_kind": ab.get("abstention_kind"),
                "original_system_execution_failure": ab.get("system_execution_failure"),
                "projected_final_status_validation_failed": pfs.get("validation_failed"),
                "projected_final_status_accepted": pfs.get("verdict_accepted"),
                "fixed_abstention_kind": fab.get("abstention_kind"),
                "fixed_system_execution_failure": fab.get("system_execution_failure"),
                "new_verdict_layer_result": by_key.get((arm, sid), {}).get("new_verdict_layer_result"),
                "new_defect_codes": by_key.get((arm, sid), {}).get("new_defect_codes"),
            })
    wcsv(OUT / "fast_status_audit.csv", fast_rows)
    # baseline reproduction: counted outcomes and failure17 list from stored records
    old_sf = [r for r in session_rows if r["original_formal_status"] == "system_failure"]
    baseline = {
        "schema": "baseline_reproduction_14199_2a/1",
        "source": "§14.198 stored final_status/validation_pipeline records (original code provenance)",
        "sessions": len(session_rows),
        "original_accepted": sum(1 for r in session_rows if r["original_formal_status"] == "accepted"),
        "original_system_failure": len(old_sf),
        "original_system_failure_by_arm": dict(Counter(r["arm"] for r in old_sf)),
        "failure17_expected": {"A0": 3, "A1": 6, "B0": 0, "B1": 8},
        "failure17_reproduced": dict(Counter(r["arm"] for r in old_sf)),
        "reproduced_17": len(old_sf) == 17,
        "note": ("original validation outcomes are read from the frozen traces; "
                 "the new fixed validator is applied read-only in replay560_per_session.csv"),
    }
    jwrite(OUT / "baseline_reproduction.json", baseline)
    # fast local N/A projection summary across 560
    fast_local_na = 0
    fast_rows_total = 0
    for (arm, sid), info in all_sessions.items():
        if info["trace"].get("final_verdict", {}).get("request_mode") == "fast":
            fast_rows_total += 1
            pr = project_prediction({}, info["trace"])
            if pr.get("raw_local") is None and pr.get("local_applicable") is False:
                fast_local_na += 1
    jwrite(OUT / "fast_local_na_summary.json", {
        "fast_sessions": fast_rows_total, "raw_local_na": fast_local_na,
        "note": "fast has no local formal field; projection now returns N/A null, not local system failure",
    })
    print(json.dumps({"categories": dict(summary_counter), "by_arm": {a: dict(by_arm[a]) for a in ARMS},
                      "verdicts": len(verdict_rows), "f17_pass": sum(1 for r in f17_rows if r["last_candidate_new_pass"]),
                      "pass_to_fail": len(pass_to_fail), "fail_to_pass": len(fail_to_pass),
                      "cert_rows": len(cert_rows), "fast_failures": len(fast_rows)}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
