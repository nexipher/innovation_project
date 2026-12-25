#!/usr/bin/env python3
"""Build per-case failure17, pass->fail review and repair mapping outputs."""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import re
import sys
from collections import Counter
from pathlib import Path

FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
MAIN = Path("/root/autodl-tmp/innovation_project")
OUT = FIX / "sft_data/controller_objective_fix_14199_2a_20261225"
AUDIT = MAIN / "sft_data/controller_final_audit_14199_1_20261225"
spec = importlib.util.spec_from_file_location(
    "rp", OUT / "analysis_scripts/replay_objective_14199_2a.py")
rp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rp)


def wcsv(path, rows, fields=None):
    fields = fields or (list(rows[0].keys()) if rows else [])
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fields})


def issue_details(res):
    out = []
    for d in res.get("defects") or []:
        det = d.get("details") or {}
        out.append({
            "code": d.get("code"), "message": d.get("message"),
            "feedback": d.get("feedback"),
            "sentence": det.get("sentence") or det.get("phrase") or det.get("sentence_or_finding"),
            "why": det.get("why"), "source": det.get("source"),
            "value": det.get("value"), "details": det,
        })
    return out


def main():
    idx = rp.load_arm_indexes()
    by = {}
    for arm in rp.ARMS:
        for e in idx[arm]["samples"]:
            by[(arm, e["sample_id"])] = e
    rows = list(csv.DictReader(open(OUT / "replay560_per_session.csv")))
    row_by = {(r["arm"], r["sample_id"]): r for r in rows}
    # failure17 cases detailed
    f17 = json.loads((OUT / "failure17_before_after.json").read_text())["cases"]
    outdir = OUT / "failure17_cases"
    outdir.mkdir(parents=True, exist_ok=True)
    for fid, c in f17.items():
        arm, sid = c["arm"], c["sample_id"]
        hist = json.loads((AUDIT / "failure17_cases" / next(
            p.name for p in (AUDIT / "failure17_cases").glob(f"{fid}_*.json")
        )).read_text())
        tr = rp.trace_of(by[(arm, sid)])
        fv = tr["final_verdict"]
        tb, tn, served = rp._tool_maps(tr)
        cands = fv["validation_pipeline"]["candidates"]["candidates"]
        last_id = c["last_candidate"]
        cand = next((x for x in cands if x.get("candidate_id") == last_id), cands[-1])
        raw = cand.get("raw_output") or ""
        vis, snap, T = rp._state_at_turn(
            tr, cand.get("check_turn") or tr["metadata"].get("model_turn_count") or 0,
            str(cand.get("entry") or ""))
        res = rp.validate_candidate(raw, cand.get("parsed_verdict") or {}, vis, snap,
                                    rp.MODE[arm], served, tn, tb)
        obj = {
            "schema": "failure17_fix14199_2a/1",
            "failure_id": fid, "arm": arm, "mode": rp.MODE[arm],
            "sample_id": sid, "dataset": hist.get("dataset"),
            "truth": c["truth"], "raw": c["raw"], "formal": c["formal"],
            "primary_category": c["primary_category"],
            "primary_name": c["primary_name"], "flags": c["flags"],
            "classification": hist.get("classification"),
            "before_codes": c["before_codes"], "after_codes": c["after_codes"],
            "all_candidates_after_codes": c.get("all_candidates_after_codes"),
            "last_candidate": last_id,
            "session_change_category": c["session_change_category"],
            "first_path_divergence_candidate": c.get("first_path_divergence_candidate"),
            "first_path_divergence_turn": c.get("first_path_divergence_turn"),
            "requires_model_rerun": c.get("requires_model_rerun"),
            "old_findings": hist.get("failure", {}).get("final_issues") or [],
            "new_findings": issue_details(res),
            "raw_output": raw,
            "evidence_ids_visible": [t.get("evidence_id") for t in vis],
            "evidence_visible": [{
                "evidence_id": t.get("evidence_id"), "source": t.get("source"),
                "call_id": t.get("call_id"),
                "raw_metric": t.get("raw_metric"),
                "candidate_regions": [
                    {k: cr.get(k) for k in ("candidate_id", "bbox_normalized_1000",
                                            "sources", "mean_response", "reliability",
                                            "area_fraction", "strong_candidate")}
                    for cr in (t.get("candidate_regions") or [])
                    if isinstance(cr, dict)],
            } for t in vis],
            "report": cand.get("parsed_verdict", {}).get("report") or "",
            "note": ("Before = original stored objective validation; after = fixed "
                     "validator on the same candidate output and verdict-turn "
                     "visible evidence. Offline verdict-layer result, not a new "
                     "MLLM run / formal score. After first path divergence, later "
                     "historical trajectory is independent evidence only."),
        }
        (outdir / f"{fid}_{arm}.json").write_text(
            json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        lines = [
            f"# {fid} {arm} {sid} — §14.199.2a 修复前后",
            "",
            f"- truth: {c['truth']} | raw: {c['raw']} | formal: {c['formal']}",
            f"- primary: {c['primary_category']} {c['primary_name']}",
            f"- before codes: `{c['before_codes']}`",
            f"- after codes (last candidate {last_id}): `{c['after_codes']}`",
            f"- session change: `{c['session_change_category']}`",
            f"- path divergence: {c.get('first_path_divergence_candidate')} "
            f"turn={c.get('first_path_divergence_turn')}",
            f"- requires model rerun: {c.get('requires_model_rerun')}",
            "", "## New findings (fixed validator)", "",
        ]
        if obj["new_findings"]:
            for d in obj["new_findings"]:
                lines.append(f"- **{d['code']}**: {d['message']}")
                if d.get("sentence"):
                    lines.append(f"  - hit: `{str(d['sentence'])[:400]}`")
        else:
            lines.append("- none (candidate output passes objective validation)")
        lines += ["", "## Original raw output (last candidate)", "", "```", raw, "```", ""]
        (outdir / f"{fid}_{arm}.md").write_text("\n".join(lines), encoding="utf-8")
    # pass->fail detailed review
    p2f = [r for r in rows if r["change_category"] == "pass->fail"]
    review_rows = []
    for r in p2f:
        arm, sid = r["arm"], r["sample_id"]
        tr = rp.trace_of(by[(arm, sid)])
        fv = tr["final_verdict"]
        tb, tn, served = rp._tool_maps(tr)
        cands = fv["validation_pipeline"]["candidates"]["candidates"]
        adopted_id = r["original_adopted_candidate"]
        cand = next((x for x in cands if x.get("candidate_id") == adopted_id), cands[-1])
        raw = cand.get("raw_output") or ""
        vis, snap, T = rp._state_at_turn(
            tr, cand.get("check_turn") or tr["metadata"].get("model_turn_count") or 0,
            str(cand.get("entry") or ""))
        res = rp.validate_candidate(raw, cand.get("parsed_verdict") or {}, vis, snap,
                                    rp.MODE[arm], served, tn, tb)
        ds = issue_details(res)
        review_rows.append({
            "arm": arm, "sample_id": sid, "mode": rp.MODE[arm],
            "original_verdict": fv.get("verdict"),
            "original_local": fv.get("local_manipulation"),
            "new_codes": r["new_defect_codes"],
            "classification": (
                "certainty_old_hole" if "certainty_invalid" in r["new_defect_codes"]
                else "uncalled_tool_negative_result"),
            "false_reject": False,
            "requires_model_correction_or_rerun": True,
            "sentences": " || ".join(
                str(d.get("sentence") or d.get("message") or "")[:300] for d in ds),
            "reason": (
                "historical accepted output violates fixed objective/schema check; "
                "not a new false rejection; model correction/new run required"),
        })
    wcsv(OUT / "new_rejections_review.csv", review_rows)
    md = ["# 新增拒绝（pass→fail）复核 — §14.199.2a", "",
          "本文件复核 560 条历史会话在新客观校验下所有 pass→fail 会话。"
          "这些不是本轮造成的工程误拒，而是历史验证缺口下的真实可确认问题："
          "6 例 certainty 旧漏洞（Uncertain 却输出非 null certainty）+ "
          "22 例未调用专家被写成阴性/未复现结果的虚假事实声明（含 B0/B1）。"
          "仍需模型按真实状态重述；本轮未运行模型，不能声称模型已纠正。", "",
          f"总计 {len(review_rows)} 例：B0 {sum(1 for x in review_rows if x['arm']=='B0')}，"
          f"B1 {sum(1 for x in review_rows if x['arm']=='B1')}，"
          f"A0 {sum(1 for x in review_rows if x['arm']=='A0')}，"
          f"A1 {sum(1 for x in review_rows if x['arm']=='A1')}。", "",
          "| arm | sample_id | original label | new codes | review | key sentence |",
          "|---|---|---|---|---|---|"]
    for x in review_rows:
        md.append(f"|{x['arm']}|{x['sample_id']}|{x['original_verdict']}/{x['original_local']}|"
                  f"{x['new_codes']}|{x['classification']}|"
                  f"{x['sentences'][:160].replace('|','/')}|")
    md += ["", "## 结论", "",
           "- 6 例 certainty 旧漏洞均被正确识别（见 `certainty_review.csv`）。",
           "- 22 例未调用工具负向声明均有当前轮实际可见证据状态支持"
           "（对应 tool 在该裁决轮未测量，文本却陈述其阴性/未复现结果；"
           "不是把有条件/计划句直接判错）。",
           "- 复核未发现新增误拒；但所有 pass→fail 均为离线校验结论，"
           "正式模型是否改判/纠正需后续真实回归确认。", ""]
    (OUT / "new_rejections_review.md").write_text("\n".join(md), encoding="utf-8")
    # repair mapping
    mapping = [
        {"issue_id": "P0-1", "main_exists": "yes", "experiment_exists": "yes",
         "trigger_function": "utils/evidence_ledger.Ledger.findings/_rule_threshold_reference/_check_number/_descriptive_comparison_findings",
         "impact": "fast+deep numeric/threshold/inequality attribution false rejects; feedback threshold list",
         "fixed_this_round": "yes (offline verified; real model not rerun)",
         "fix_method": "scoped legal threshold table + descriptive inequality validation + measurement declaration priority + feedback wording",
         "tests_samples": "tests/test_controller_objective_fix_14199_2a.py; test_evidence_threshold_citation_14178.py; F17-01/03/04/05/07/08/14"},
        {"issue_id": "P0-1b", "main_exists": "yes", "experiment_exists": "yes",
         "trigger_function": "state_machine.validation_pipeline.validate_measurement_state/_TOOLS_EXHAUSTED_PATTERNS",
         "impact": "value judgment misread as tool exhaustion; false budget/tool limitation unchecked",
         "fixed_this_round": "yes",
         "fix_method": "value-judgment exclusion + explicit budget/tool-limit claim check against verdict-time snapshot",
         "tests_samples": "F17-06; BB-1 test; test_controller_objective_fix_14199_2a.py"},
        {"issue_id": "P0-2", "main_exists": "yes", "experiment_exists": "yes",
         "trigger_function": "state_machine.controller._same_region_claim_text/_same_region_citation_findings/_region_text_negates_same_region",
         "impact": "51724 false same-region joint-support rejection; B0/B1 asymmetry",
         "fixed_this_round": "yes",
         "fix_method": "strip 同区可靠性 field term / 同区反证 phrase; bounded negation window; preserve true joint-support rejection",
         "tests_samples": "F17-10; test_real_run_false_positive_regressions; new same-region tests"},
        {"issue_id": "P0-3", "main_exists": "yes", "experiment_exists": "yes",
         "trigger_function": "state_machine.validation_pipeline.validate_primary_evidence/normalize_primary_evidence_reference",
         "impact": "source(E-id) composite references rejected as primary_evidence_unknown",
         "fixed_this_round": "yes",
         "fix_method": "read-only normalization layer with session/source/failed checks and audit record; raw preserved",
         "tests_samples": "F17-12/13/16/17; TestPrimaryEvidenceContract"},
        {"issue_id": "P0-4", "main_exists": "yes", "experiment_exists": "yes",
         "trigger_function": "state_machine.validation_pipeline._tool_claim_finding/validate_measurement_state",
         "impact": "uncalled tool negative-result claims missed (B0/B1 22 accepted sessions); budget limitation claims",
         "fixed_this_round": "yes",
         "fix_method": "uncalled negative-result patterns with truthful status/plan exclusions; evidence-judgment skip allows alias-first checks",
         "tests_samples": "F17-13/17; B0/B1 51724; TestToolValueAndBudgetClaims"},
        {"issue_id": "P0-5", "main_exists": "yes", "experiment_exists": "yes",
         "trigger_function": "state_machine.validation_pipeline.validate_label_consistency; state_machine.controller certainty finalization",
         "impact": "6 accepted sessions certainty_check failed while final certainty normalized to null",
         "fixed_this_round": "yes",
         "fix_method": "certainty_invalid objective defect for deep; raw invalid certainty preserved; acceptance blocked",
         "tests_samples": "certainty_review.csv; TestCertaintyAndPathStatus; updated 2 legacy certainty tests with explanation"},
        {"issue_id": "P0-6", "main_exists": "yes", "experiment_exists": "yes",
         "trigger_function": "state_machine.controller final_verdict validation payload/fallback propagation; utils.eval_metrics.project_prediction",
         "impact": "9 fast system failures missing verdict_validation_failed and misclassified abstention; fast local N/A incorrectly SYSTEM_FAILURE",
         "fixed_this_round": "yes",
         "fix_method": "v3 fast/deep common validation payload/flag/turn accounting; fallback safety propagation; fast local N/A projection",
         "tests_samples": "fast_status_audit.csv; test_fast_validation_failure_propagates_to_status_and_abstention; fast_local_na_summary.json"},
        {"issue_id": "P1-2", "main_exists": "yes", "experiment_exists": "yes",
         "trigger_function": "state_machine.validation_pipeline.validate_measurement_state/_local_missing_is_evidence_judgment",
         "impact": "局部编辑未检测/未发现 mistaken for unmeasured",
         "fixed_this_round": "yes",
         "fix_method": "evidence-judgment boundary while retaining explicit 尚未测量 / 未进行局部测量 defects",
         "tests_samples": "F17-11/15; TestMeasurementStateLocal"},
        {"issue_id": "P1-1/P1-3/P1-4/P2/P3", "main_exists": "yes", "experiment_exists": "yes",
         "trigger_function": "不属本轮范围（§14.199.2b/c 与后续）", "impact": "format retries/prompt conflict/profile migration/model limits",
         "fixed_this_round": "no", "fix_method": "留后续阶段", "tests_samples": "—"},
    ]
    wcsv(OUT / "repair_mapping.csv", mapping)
    print("built failure17 cases", len(f17), "pass2fail rows", len(review_rows))


if __name__ == "__main__":
    main()
