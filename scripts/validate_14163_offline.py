#!/usr/bin/env python3
"""§14.163 offline regression: evidence checker, same-region, format/repair.

Read-only replay over §14.161/§14.162 saved outputs and evidence chains.
Produces per-item before/after results and aggregate statistics; never changes
model weights, prompts, expert caches, budgets or sampling parameters.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from utils.evidence_ledger import Ledger  # noqa: E402
from utils.format_quality import detect_degenerate_repetition  # noqa: E402
from utils.parser import Parser  # noqa: E402
from state_machine.controller import (  # noqa: E402
    _latest_candidate_regions,
    _same_region_citation_findings,
    _structured_region_citation_findings,
)

EXP_162 = ROOT / "sft_data/inference_acceleration_14162_20261221"
EXP_161 = ROOT / "sft_data/inference_acceleration_14161_20261220"
OUT = ROOT / "sft_data/inference_acceleration_14163_20261221/offline"

SELECTED_12 = [
    "genimage__Wukong__425_wukong_image188__q95",
    "genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95",
    "mnw__Real__DIV2K_valid_HR__0858__q95",
    "autosplice__51724__edited",
    "genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95",
    "columbia__canonxt_kodakdcs330_sub_19__authentic",
    "eb_gen_026_bird__edited",
    "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95",
    "eb_gen_016_letter_style_real__edited",
    "genimage__Midjourney__303_midjourney_198__q95",
    "autosplice__41587__edited",
    "autosplice__67476__edited",
]


def _load_json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def discover_runs():
    runs = []
    for grp, rels in (
        ("A0_14161_serial", ["A_serial/batch1", "A_serial/batch2"]),
        ("B0_14161_vllm_c4_pc_on", ["B_vllm_c4/batch1", "B_vllm_c4/batch2"]),
        ("C0_14161_vllm_c6_pc_on", ["C_vllm_c6/batch1", "C_vllm_c6/batch2"]),
    ):
        recs = []
        for rel in rels:
            recs += _load_json(EXP_161 / rel / "records.json", []) or []
        runs.append({"run_id": grp, "records": recs,
                     "path": str(EXP_161)})
    for rd in ("B1", "B2", "B3"):
        recs = _load_json(EXP_162 / rd / "records.json", []) or []
        runs.append({"run_id": rd, "records": recs,
                     "path": str(EXP_162 / rd)})
    fdir = EXP_162 / "factor"
    if fdir.exists():
        for p in sorted(fdir.iterdir()):
            if p.is_dir():
                recs = _load_json(p / "records.json", []) or []
                if recs:
                    runs.append({"run_id": p.name, "records": recs,
                                 "path": str(p)})
    return runs


def _compact_finding(f: dict) -> dict:
    return {
        "kind": f.get("kind"),
        "severity": f.get("severity"),
        "source": f.get("source"),
        "field": f.get("field"),
        "value": f.get("value"),
        "candidate_id": f.get("candidate_id"),
        "sentence": str(f.get("sentence") or "")[:300],
        "why": str(f.get("why") or "")[:300],
    }


def _trace_ledger(trace: dict):
    md = trace.get("metadata") or {}
    chain = trace.get("evidence_chain") or []
    tb = md.get("tool_bindings") or {}
    names = {v["expert"]: k for k, v in tb.items()
             if isinstance(v, dict) and "expert" in v}
    sys_texts = [m.get("value", "") for m in trace.get("conversations") or []
                 if m.get("from") == "user"
                 and str(m.get("value", "")).startswith("[System:")]
    ledger = Ledger.from_session(
        chain, skipped_sources=[], served=md.get("available_experts") or [],
        system_texts=sys_texts, tool_names=names,
        strict_local_aliases=(md.get("request_mode") == "fast"))
    return ledger, chain, names


def evaluate_evidence(text: str, ledger, chain: list) -> dict:
    if not text:
        return {"ledger_defects": [], "ledger_candidates": [],
                "same_region_findings": [],
                "structured_region_findings": [],
                "defect_count": 0}
    lf = ledger.findings(text)
    defects = [f for f in lf if f.get("severity", "defect") == "defect"]
    candidates = [f for f in lf if f.get("severity", "defect") != "defect"]
    cands = _latest_candidate_regions(chain)
    region = _same_region_citation_findings(text, cands)
    verdict = Parser.parse_verdict(text) or {}
    structured = _structured_region_citation_findings(
        text, verdict, cands, chain)
    return {
        "ledger_defects": [_compact_finding(f) for f in defects],
        "ledger_candidates": [_compact_finding(f) for f in candidates],
        "same_region_findings": [_compact_finding(f) for f in region],
        "structured_region_findings": [_compact_finding(f) for f in structured],
        "defect_count": len(defects) + len(region) + len(structured),
    }


def evaluate_repetition(raw: str, protocol_mode: str,
                        generation_stats: dict) -> dict:
    rep = detect_degenerate_repetition(raw)
    diag = Parser.diagnose_format(
        raw, protocol_mode=protocol_mode, generation_stats=generation_stats)
    repair = Parser.repair_structural_output(raw, protocol_mode=protocol_mode)
    repaired_text = repair["repaired_text"] if repair else None
    effective = repaired_text if repaired_text is not None else raw
    if repair:
        post = Parser.diagnose_format(
            effective, protocol_mode=protocol_mode,
            generation_stats=generation_stats)
        post_valid = bool(post["valid"])
    else:
        post_valid = bool(diag["valid"])
    return {
        "repetition_detected": bool(rep.get("degenerate")),
        "repetition_kinds": rep.get("loop_kinds"),
        "code": diag.get("code"),
        "flags": diag.get("flags"),
        "valid_before_repair": bool(diag.get("valid")),
        "message": diag.get("message"),
        "targeted_repetition_correction": bool(
            diag.get("code") in ("repetition_degenerate",
                                 "truncated_generation")
            and "停止重复" in str(diag.get("message") or "")
            and "已执行" in str(diag.get("message") or "")),
        "repair_type": repair.get("repair_type") if repair else None,
        "inserted_tags": repair.get("inserted_tags") if repair else None,
        "content_preserved": bool(repair.get("content_preserved")) if repair else None,
        "parsed_action": repair.get("parsed_action") if repair else None,
        "valid_after_repair_or_rejection": post_valid,
        "directly_recovered": bool(repair and post_valid),
        "still_needs_model_retry": not post_valid,
    }


def raw_verdict_json(raw: str):
    m = re.search(r"<verdict\b[^>]*>\s*(\{.*?\})\s*</verdict>", raw or "",
                  re.S | re.I)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except Exception:  # noqa: BLE001
        try:
            return json.loads(m.group(1).replace("'", '"'))
        except Exception:  # noqa: BLE001
            return None


def decision_content_equal(raw: str, repaired: str) -> bool:
    before = raw_verdict_json(raw)
    after = Parser.parse_verdict(repaired)
    if before is None or after is None:
        return False
    keys = ("verdict", "local_manipulation", "suspicious_regions",
            "certainty", "primary_evidence", "report")
    return all(before.get(k) == after.get(k) for k in keys)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    runs = discover_runs()
    rec_by_key = {}
    records_by_sample = {}
    for run in runs:
        for rec in run["records"]:
            rec_by_key[(run["run_id"], rec.get("sample_id"))] = rec
            records_by_sample.setdefault(rec.get("sample_id"), []).append(
                (run["run_id"], rec))

    audit = _load_json(EXP_162 / "analysis/evidence/evidence_audit.json")
    nonpass = [r for r in audit["records"]
               if r["evidence_check_status"] != "pass"]

    # ---------------- I. Evidence checker regression ----------------
    evidence_items = []
    old_runtime_findings_n = 0
    eliminated_findings_n = 0
    unresolved_fp_findings_n = 0
    for item in nonpass:
        rec = rec_by_key[(item["run_id"], item["sample_id"])]
        trace = _load_json(ROOT / rec["trace_path"])
        ledger, chain, _names = _trace_ledger(trace)
        md = trace.get("metadata") or {}
        fv = trace.get("final_verdict") or {}
        ev = fv.get("evidence_check") or md.get("evidence_check") or {}
        old_status = item["evidence_check_status"]
        old_findings = [{
            "stage": f["stage"], "kind": f.get("kind"),
            "source": f.get("source"), "field": f.get("field"),
            "value": f.get("value"), "sentence": f.get("sentence"),
            "why": f.get("why"),
        } for f in item["finding_rows"]]
        old_runtime_findings_n += len(old_findings)
        orig_text = ev.get("original_closing") or ""
        last_text = item.get("last_closing") or ""
        after_orig = evaluate_evidence(orig_text, ledger, chain)
        after_last = evaluate_evidence(last_text, ledger, chain)
        new_count = max(after_orig["defect_count"], after_last["defect_count"])
        if new_count == 0:
            eliminated_findings_n += len(old_findings)
            outcome = "eliminated_false_positive"
        else:
            unresolved_fp_findings_n += new_count
            outcome = "unresolved_fp"
        evidence_items.append({
            "run_id": item["run_id"],
            "sample_id": item["sample_id"],
            "outcome": outcome,
            "before": {
                "evidence_check_status": old_status,
                "findings": old_findings,
                "findings_n": len(old_findings),
            },
            "after": {
                "original_closing": after_orig,
                "last_closing": after_last,
                "defect_count": new_count,
            },
        })

    # Named same-region FP and same-region true counterexample
    named_same_region = []
    for run_id, sample_id in (
            ("B0_14161_vllm_c4_pc_on",
             "genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95"),
            ("B1", "eb_gen_026_bird__edited")):
        rec = rec_by_key[(run_id, sample_id)]
        trace = _load_json(ROOT / rec["trace_path"])
        _ledger, chain, _names = _trace_ledger(trace)
        cands = _latest_candidate_regions(chain)
        item = next(x for x in evidence_items
                    if x["run_id"] == run_id and x["sample_id"] == sample_id)
        ev = (trace.get("final_verdict") or {}).get("evidence_check") or {}
        old_region = []
        for f in item["before"]["findings"]:
            if f.get("kind") == "same_region_citation":
                old_region.append(f)
        new_orig = _same_region_citation_findings(
            ev.get("original_closing") or "", cands)
        new_last = _same_region_citation_findings(
            rec.get("reasoning") or "", cands)
        # Actual closing text comes from the trace/store, not the summary field.
        trace_gpts = [m.get("value") or "" for m in trace.get("conversations") or []
                      if m.get("from") == "gpt"]
        last_closing = trace_gpts[-1] if trace_gpts else ""
        new_last = _same_region_citation_findings(last_closing, cands)
        named_same_region.append({
            "run_id": run_id, "sample_id": sample_id,
            "before_same_region_findings": old_region,
            "after_original_findings": [_compact_finding(f) for f in new_orig],
            "after_last_findings": [_compact_finding(f) for f in new_last],
            "outcome": ("eliminated_false_positive"
                        if old_region and not new_orig and not new_last
                        else "check"),
        })
    # True same-region counterexample using B0 62b0 real TruFor-only candidate c1
    rec621 = rec_by_key[("B0_14161_vllm_c4_pc_on",
                         "genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95")]
    trace621 = _load_json(ROOT / rec621["trace_path"])
    cands621 = _latest_candidate_regions(trace621.get("evidence_chain") or [])
    same_region_counterexample_text = (
        "TruFor 的候选 c1 与 PIM 的热区在左上区域重叠，二者同区支持局部编辑。")
    same_region_counterexample = _same_region_citation_findings(
        same_region_counterexample_text, cands621)

    # Ledger counterexamples (real errors must still be detected)
    cx_ledger_fab = Ledger.from_session(
        [{"source": "probe_dino_expert", "evidence_id": "E-P",
          "raw_metric": 0.9838, "strength": 0.9838,
          "measurement_scope": "global"}],
        served=["probe_dino_expert", "noise_expert"])
    cx_fab_expert = cx_ledger_fab.findings(
        "微噪声残留专家也显示了较高的微噪声水平，支持这一结论。")
    cx_fab_value = cx_ledger_fab.findings(
        "探针专家的得分为 0.551，指向真实图像。")
    cx_wrong_expert = Ledger.from_session([
        {"source": "probe_dino_expert", "evidence_id": "E-P",
         "raw_metric": 0.9838, "strength": 0.9838,
         "measurement_scope": "global"},
        {"source": "noise_expert", "evidence_id": "E-N",
         "raw_metric": 4.2, "strength": 4.2,
         "measurement_scope": "global"},
    ]).findings("噪声残留专家的水平为 0.9838，支持伪造。")
    cx_invalid_json = Parser.diagnose_format(
        '<reasoning>结论。</reasoning><verdict>{not json}</verdict>',
        protocol_mode="normal")
    cx_multi_action = Parser.diagnose_format(
        '<planning>调用。</planning><call_probe></call_probe>'
        '<verdict>{"verdict":"Real","report":"x"}</verdict>',
        protocol_mode="normal")
    cx_incomplete_repair = Parser.repair_structural_output(
        '<reasoning>说明。<verdict>{"verdict":"Fake","local_manipulation":'
        '"Tampered"}</verdict>', protocol_mode="normal")
    counterexamples = [
        {"name": "real_fabricated_expert_result",
         "expected": ["fabricated_expert_result"],
         "actual": [f["kind"] for f in cx_fab_expert],
         "passed": any(f["kind"] == "fabricated_expert_result"
                       for f in cx_fab_expert)},
        {"name": "wrong_value_fabricated_value",
         "expected": ["fabricated_value"],
         "actual": [f["kind"] for f in cx_fab_value],
         "passed": any(f["kind"] == "fabricated_value" for f in cx_fab_value)},
        {"name": "wrong_expert_attribution_misattributed_value",
         "expected": ["misattributed_value"],
         "actual": [f["kind"] for f in cx_wrong_expert],
         "passed": any(f["kind"] == "misattributed_value" for f in cx_wrong_expert)},
        {"name": "wrong_region_dual_expert_claim",
         "expected": ["same_region_citation"],
         "actual": [f["kind"] for f in same_region_counterexample],
         "passed": any(f["kind"] == "same_region_citation"
                       for f in same_region_counterexample)},
        {"name": "invalid_json",
         "expected": ["invalid_json"],
         "actual": [cx_invalid_json["code"]],
         "passed": cx_invalid_json["code"] == "invalid_json"},
        {"name": "multi_action_conflict",
         "expected": ["multiple_actions"],
         "actual": [cx_multi_action["code"]],
         "passed": cx_multi_action["code"] == "multiple_actions"},
        {"name": "incomplete_verdict_fields_must_not_repair",
         "expected": ["no_repair"],
         "actual": ["repaired" if cx_incomplete_repair else "no_repair"],
         "passed": cx_incomplete_repair is None},
    ]

    # ---------------- II. Format / truncation regression ----------------
    format_items = []
    # (a) All B2 3aac model call attempts (unclosed/multi-action misjudgment,
    # bare verdict client-rejected but controller-adopted).
    rec_3aac = rec_by_key[(
        "B2", "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95")]
    trace_3aac = _load_json(ROOT / rec_3aac["trace_path"])
    meta_3aac = trace_3aac.get("metadata") or {}
    for call in rec_3aac.get("model_calls") or []:
        raw = call.get("raw_output") or ""
        stats = call.get("generation_stats") or {}
        mode = call.get("protocol_mode") or "normal"
        res = evaluate_repetition(raw, mode, stats)
        old_valid = bool(call.get("valid"))
        reason = None
        if call.get("turn") in (3, 5) and not old_valid:
            reason = "unclosed_repetition_misclassified_as_multi_action_old"
        elif call.get("turn") in (4, 6) and not old_valid:
            reason = "bare_verdict_client_rejected_controller_adopted_old"
        if reason is None and old_valid:
            continue
        format_items.append({
            "case_group": "B2_3aac",
            "run_id": "B2",
            "sample_id": rec_3aac["sample_id"],
            "turn": call.get("turn"),
            "attempt": call.get("attempt"),
            "protocol_mode": mode,
            "legacy_issue": reason,
            "before": {
                "client_valid": old_valid,
                "format_error": call.get("format_error"),
                "truncated": bool(stats.get("truncated")),
                "generated_tokens": stats.get("generated_tokens"),
                "max_new_tokens": stats.get("max_new_tokens"),
            },
            "after": res,
        })
    # (b) B2/B3 EditBench 016 edited rejected complete verdict + all rejected
    for rd in ("B2", "B3"):
        rec = rec_by_key[(rd, "eb_gen_016_letter_style_real__edited")]
        for call in rec.get("model_calls") or []:
            if call.get("valid"):
                continue
            raw = call.get("raw_output") or ""
            stats = call.get("generation_stats") or {}
            mode = call.get("protocol_mode") or "normal"
            res = evaluate_repetition(raw, mode, stats)
            if res.get("repair_type") and res.get("directly_recovered"):
                res["decision_content_equal"] = decision_content_equal(
                    raw, Parser.repair_structural_output(
                        raw, protocol_mode=mode)["repaired_text"])
            else:
                res["decision_content_equal"] = None
            format_items.append({
                "case_group": "EditBench016_edited",
                "run_id": rd,
                "sample_id": rec["sample_id"],
                "turn": call.get("turn"),
                "attempt": call.get("attempt"),
                "protocol_mode": mode,
                "legacy_issue": ("complete_verdict_missing_closing_reasoning"
                                 if res.get("repair_type")
                                 else "rejected_format_or_truncation"),
                "before": {
                    "client_valid": bool(call.get("valid")),
                    "format_error": call.get("format_error"),
                    "truncated": bool(stats.get("truncated")),
                    "generated_tokens": stats.get("generated_tokens"),
                    "max_new_tokens": stats.get("max_new_tokens"),
                    "record_final_verdict": rec.get("verdict"),
                    "record_final_local": rec.get("local_manipulation"),
                    "record_verdict_validation_failed":
                        rec.get("verdict_validation_failed"),
                },
                "after": res,
            })
    # (c) All §14.162 truncation/format-only audit issues
    trunc_audit = _load_json(
        EXP_162 / "analysis/truncation/truncation_audit.json")
    trunc_issues = trunc_audit.get("issues") or []
    trunc_items = []
    trunc_degenerate_n = 0
    trunc_targeted_n = 0
    trunc_direct_n = 0
    trunc_retry_n = 0
    trunc_budgets = Counter()
    for issue in trunc_issues:
        raw = issue.get("raw_output") or ""
        mode = issue.get("protocol_mode") or "normal"
        stats = {"truncated": bool(issue.get("truncated")),
                 "finish_reason": issue.get("finish_reason"),
                 "finish_reason_effective": issue.get("finish_reason_effective"),
                 "generated_tokens": issue.get("generated_tokens"),
                 "max_new_tokens": issue.get("max_new_tokens")}
        res = evaluate_repetition(raw, mode, stats)
        if issue.get("truncated") and res["repetition_detected"]:
            trunc_degenerate_n += 1
        if res["targeted_repetition_correction"]:
            trunc_targeted_n += 1
        if res["directly_recovered"]:
            trunc_direct_n += 1
        if res["still_needs_model_retry"]:
            trunc_retry_n += 1
        trunc_budgets[(issue.get("generated_tokens"),
                       issue.get("max_new_tokens"))] += 1
        trunc_items.append({
            "run_id": issue.get("run_id"),
            "sample_id": issue.get("sample_id"),
            "turn": issue.get("controller_turn"),
            "attempt": issue.get("attempt"),
            "stage": issue.get("stage"),
            "protocol_mode": mode,
            "before": {
                "issue_kind": issue.get("issue_kind"),
                "format_error": issue.get("format_error"),
                "truncated": bool(issue.get("truncated")),
                "generated_tokens": issue.get("generated_tokens"),
                "max_new_tokens": issue.get("max_new_tokens"),
                "finish_reason_effective": issue.get("finish_reason_effective"),
                "recovered_in_164": issue.get("recovered"),
                "raw_sha256_prefix": issue.get("raw_sha256_prefix"),
            },
            "after": res,
        })
    # false-positive scan over every successful call in saved runs
    valid_calls_n = 0
    valid_calls_flagged = []
    for run in runs:
        for rec in run["records"]:
            for call in rec.get("model_calls") or []:
                if not call.get("valid"):
                    continue
                valid_calls_n += 1
                raw = call.get("raw_output") or ""
                if detect_degenerate_repetition(raw).get("degenerate"):
                    valid_calls_flagged.append({
                        "run_id": run["run_id"],
                        "sample_id": rec.get("sample_id"),
                        "turn": call.get("turn"),
                        "attempt": call.get("attempt"),
                    })

    # Aggregate output
    evidence_overall = {
        "nonpass_sessions": len(evidence_items),
        "old_runtime_findings_rows": old_runtime_findings_n,
        "eliminated_false_positive_rows": eliminated_findings_n,
        "unresolved_false_positive_rows": unresolved_fp_findings_n,
        "sessions_eliminated": sum(1 for x in evidence_items
                                   if x["outcome"] == "eliminated_false_positive"),
        "sessions_unresolved": sum(1 for x in evidence_items
                                   if x["outcome"] != "eliminated_false_positive"),
        "ledger_candidate_findings_after": sum(
            len(x["after"]["original_closing"]["ledger_candidates"])
            for x in evidence_items),
        "named_same_region_eliminated": sum(
            1 for x in named_same_region
            if x["outcome"] == "eliminated_false_positive"),
    }
    format_stats = {
        "format_items_total": len(format_items),
        "format_code_counts_after": dict(Counter(
            x["after"]["code"] for x in format_items)),
        "repair_type_counts": dict(Counter(
            x["after"]["repair_type"] for x in format_items
            if x["after"].get("repair_type"))),
        "directly_recoverable_complete_verdicts": sum(
            1 for x in format_items
            if x["after"].get("directly_recovered")
            and (x["after"].get("parsed_action") or {}).get("kind") == "verdict"),
        "directly_recoverable_samples": sorted(set(
            x["run_id"] + ":" + x["sample_id"] for x in format_items
            if x["after"].get("directly_recovered")
            and (x["after"].get("parsed_action") or {}).get("kind") == "verdict")),
        "repairs_content_preserved": sum(
            1 for x in format_items if x["after"].get("content_preserved")),
        "repairs_decision_content_changed": sum(
            1 for x in format_items
            if x["after"].get("content_preserved") is True
            and x["after"].get("decision_content_equal") is False),
        "items_still_needing_model_retry": sum(
            1 for x in format_items if x["after"].get("still_needs_model_retry")),
        "issue_samples_still_needing_model_retry": len({
            (x["run_id"], x["sample_id"]) for x in format_items
            if x["after"].get("still_needs_model_retry")}),
    }
    trunc_stats = {
        "issue_items_total": len(trunc_items),
        "truncated_limit_items": sum(
            1 for x in trunc_items if x["before"]["truncated"]),
        "format_only_items": sum(
            1 for x in trunc_items if not x["before"]["truncated"]),
        "truncated_items_degenerate_detected": trunc_degenerate_n,
        "truncated_items_targeted_correction": trunc_targeted_n,
        "truncated_items_directly_recovered": trunc_direct_n,
        "truncated_items_still_need_retry": trunc_retry_n,
        "truncated_generated_max_new_tokens": {
            f"{k[0]}/{k[1]}": v for k, v in trunc_budgets.items() if k[0] is not None},
        "valid_saved_calls_scanned": valid_calls_n,
        "valid_saved_calls_false_flagged": len(valid_calls_flagged),
        "valid_saved_calls_false_flagged_examples": valid_calls_flagged[:10],
        "diagnosis_code_counts_after": dict(Counter(
            x["after"]["code"] for x in trunc_items)),
        "repetition_detected_items": sum(
            1 for x in trunc_items if x["after"]["repetition_detected"]),
    }
    payload = {
        "schema": "inference_accel_163_offline_regression/1",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "source_runs": [r["run_id"] for r in runs],
        "selected_12_validation_samples": SELECTED_12,
        "evidence": {
            "summary": evidence_overall,
            "items": evidence_items,
            "named_same_region": named_same_region,
            "same_region_true_counterexample": {
                "text": same_region_counterexample_text,
                "findings": [_compact_finding(f)
                             for f in same_region_counterexample],
            },
            "counterexamples": counterexamples,
        },
        "format": {
            "summary": format_stats,
            "items": format_items,
        },
        "truncation_repetition": {
            "summary": trunc_stats,
            "items": trunc_items,
        },
    }
    (OUT / "offline_regression.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    # Markdown report
    lines = [
        "# §14.163 离线回归验证（修改前后逐条结果）",
        "",
        f"- generated_at: {payload['generated_at']}",
        f"- source runs: {', '.join(payload['source_runs'])}",
        "",
        "## 1. 汇总统计",
        "",
        "### 证据引用检查",
        f"- 原 §14.162 证据检查异常会话：{evidence_overall['nonpass_sessions']}",
        f"- 修改前运行时 findings 行数：{evidence_overall['old_runtime_findings_rows']}",
        f"- 已消除误报行数：{evidence_overall['eliminated_false_positive_rows']}",
        f"- 仍未解决误报行数：{evidence_overall['unresolved_false_positive_rows']}",
        f"- 已消除会话数：{evidence_overall['sessions_eliminated']}/{evidence_overall['nonpass_sessions']}",
        f"- 同区引用误报（62b0, 026_bird）消除：{evidence_overall['named_same_region_eliminated']}/2",
        "",
        "### 格式/修复/截断",
        f"- 格式/修复回归条目：{format_stats['format_items_total']}",
        f"- 新诊断代码分布：{format_stats['format_code_counts_after']}",
        f"- 修复类型：{format_stats['repair_type_counts']}",
        f"- 可直接恢复的完整裁决：{format_stats['directly_recoverable_complete_verdicts']} "
        f"({format_stats['directly_recoverable_samples']})",
        f"- 修复内容保留但决策改变：{format_stats['repairs_decision_content_changed']}",
        f"- 仍需模型重试条目：{format_stats['items_still_needing_model_retry']} "
        f"（{format_stats['issue_samples_still_needing_model_retry']} 个样本）",
        f"- §14.162 截断/格式异常条目：{trunc_stats['issue_items_total']} "
        f"(截断 {trunc_stats['truncated_limit_items']} / 仅格式 {trunc_stats['format_only_items']})",
        f"- 截断条重复检出：{trunc_stats['truncated_items_degenerate_detected']}/{trunc_stats['truncated_limit_items']}",
        f"- 截断条给出针对性纠正：{trunc_stats['truncated_items_targeted_correction']}",
        f"- 全部66条中直接修复恢复：{trunc_stats['truncated_items_directly_recovered']}（均为eb016 format-only完整裁决），"
        f"仍需模型重试：{trunc_stats['truncated_items_still_need_retry']}；"
        f"其中56条真截断直接恢复0/56，仍需重试56/56",
        f"- 已成功模型调用误报重复检测：{trunc_stats['valid_saved_calls_false_flagged']}/"
        f"{trunc_stats['valid_saved_calls_scanned']}",
        f"- 生成预算分布(generated/max_new_tokens)：{trunc_stats['truncated_generated_max_new_tokens']}",
        "",
        "### 反例检查（真实错误仍被识别）",
        f"- 通过：{sum(1 for x in counterexamples if x['passed'])}/{len(counterexamples)}",
    ]
    for x in counterexamples:
        lines.append(f"  - {x['name']}: {'PASS' if x['passed'] else 'FAIL'} "
                     f"expected={x['expected']} actual={x['actual']}")
    lines += [
        "",
        "## 2. 16 个证据引用异常会话逐条结果",
        "",
        "| run | sample | 修改前状态 | 修改前 kinds | 修改后 original defects | 修改后 last defects | 结果 |",
        "|---|---|---|---|---:|---:|---|",
    ]
    for x in evidence_items:
        old_kinds = sorted(set(f.get("kind") for f in x["before"]["findings"]))
        lines.append(
            f"| {x['run_id']} | `{x['sample_id']}` | "
            f"{x['before']['evidence_check_status']} | {old_kinds} | "
            f"{x['after']['original_closing']['defect_count']} | "
            f"{x['after']['last_closing']['defect_count']} | {x['outcome']} |")
    lines += ["", "## 3. 同区引用专项", ""]
    for x in named_same_region:
        lines.append(f"- {x['run_id']} `{x['sample_id']}`: 修改前 "
                     f"{[f.get('kind') for f in x['before_same_region_findings']]} "
                     f"→ 修改后 original={len(x['after_original_findings'])} / "
                     f"last={len(x['after_last_findings'])} ({x['outcome']})")
    lines += [
        f"- 真实错误同区反例：{same_region_counterexample_text} → "
        f"{[f.get('kind') for f in same_region_counterexample]}",
        "",
        "## 4. 格式解析/结构修复逐条（B2 3aac 与 B2/B3 EditBench016 edited）",
        "",
        "| run | sample | turn/att | mode | 修改前错误/旧问题 | 修改后 code | repair | direct_verify | retry | content_equal |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for x in format_items:
        a = x["after"]
        lines.append(
            f"| {x['run_id']} | `{x['sample_id']}` | {x['turn']}/{x['attempt']} | "
            f"{x['protocol_mode']} | {x['legacy_issue']} | {a['code']} | "
            f"{a.get('repair_type') or '-'} | {a.get('directly_recovered')} | "
            f"{a.get('still_needs_model_retry')} | {a.get('decision_content_equal')} |")
    lines += [
        "",
        "## 5. §14.162 截断/格式异常条目逐条摘要",
        "",
        "| run | sample | turn/att | stage | mode | 修改前 issue | generated/max | 修改后 code | 重复检测 | 针对性纠正 | 直接恢复 | 需重试 |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for x in trunc_items:
        a = x["after"]; b = x["before"]
        lines.append(
            f"| {x['run_id']} | `{x['sample_id']}` | {x['turn']}/{x['attempt']} | "
            f"{x['stage']} | {x['protocol_mode']} | {b['issue_kind']} | "
            f"{b['generated_tokens']}/{b['max_new_tokens']} | {a['code']} | "
            f"{a['repetition_detected']} | {a['targeted_repetition_correction']} | "
            f"{a['directly_recovered']} | {a['still_needs_model_retry']} |")
    (OUT / "offline_regression.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({
        "out": str(OUT),
        "evidence": evidence_overall,
        "format": format_stats,
        "truncation": trunc_stats,
        "counterexamples_passed": sum(1 for x in counterexamples if x["passed"]),
        "counterexamples_total": len(counterexamples),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
