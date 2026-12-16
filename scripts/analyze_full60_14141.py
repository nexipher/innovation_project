#!/usr/bin/env python3
"""§14.141 report-layer fix + full 60-image deep regression analysis.

Primary comparison: §14.138 C full 60.  Also includes §14.139 focus8
(8-sample citation validation) and §14.130 F60 historical baseline in the
unified table, with explicit scope labels.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import scripts.analyze_14_129 as a129  # noqa: E402
import scripts.analyze_14_138 as a138  # noqa: E402
from analyze_14141_synthesis import _findings_for_synthesis  # noqa: E402
from analyze_14141_synthesis import _severity_counts  # noqa: E402
from compare_synthesis_v2_14141 import _natural_jargon  # noqa: E402
from compare_synthesis_v3_14141 import _semantic_checks  # noqa: E402

BASE = ROOT / "sft_data/deep_review_independent_synthesis_14141_20261215"
FULL = BASE / "full60"
C138 = ROOT / "sft_data/deep_review_delivery_14138_20261215"
C139 = ROOT / "sft_data/deep_review_evidence_citation_14139_20261215"
A130 = ROOT / "sft_data/deep_base_14130_20261214"
OUT = FULL / "analysis"
TRUTH = C138 / "samples_60.json"
FOCUS8 = C139 / "samples_focus8.json"


def load_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_batches(directory: Path):
    rows = []
    for batch in ("batch1", "batch2"):
        p = directory / batch / "records.json"
        if p.exists():
            rows.extend(load_json(p))
        else:
            pj = directory / batch / "records.jsonl"
            if pj.exists():
                rows.extend(json.loads(line) for line in pj.read_text(
                    encoding="utf-8").splitlines() if line.strip())
    return rows


def load_failures(directory: Path):
    out = []
    for batch in ("batch1", "batch2"):
        p = directory / batch / "failures.json"
        if p.exists():
            out.extend(load_json(p) or [])
    return out


def trace_for(rec: dict) -> dict:
    p = rec.get("trace_path")
    if not p:
        return {}
    pp = Path(p)
    if not pp.is_absolute():
        pp = ROOT / pp
    return load_json(pp) if pp.exists() else {}


def truth_map():
    data = load_json(TRUTH)["samples"]
    return {s["sample_id"]: s for s in data}


def apply_truth(rows, tmap):
    out = []
    for r in rows:
        r = dict(r)
        sid = r.get("sample_id")
        t = tmap.get(sid) or {}
        r["label"] = t.get("label", r.get("label"))
        r["local_manipulation_truth"] = t.get("local_manipulation")
        r["mask_path_truth"] = t.get("mask_path")
        r["dataset_truth"] = t.get("dataset")
        # truth_local in a129 uses mask_path; ensure truth-based mask path.
        if t:
            r["mask_path"] = t.get("mask_path")
            if t.get("dataset"):
                r["dataset"] = t.get("dataset")
        out.append(r)
    return out


def placeholder_failure(f: dict, tmap: dict):
    sid = f.get("sample_id")
    t = tmap.get(sid) or {}
    return {
        "sample_id": sid, "dataset": t.get("dataset"), "label": t.get("label"),
        "mask_path": t.get("mask_path"), "path": t.get("path"),
        "verdict": None, "local_manipulation": None,
        "executed_order": [], "first_tool": None, "expert_calls": 0,
        "model_turns": 0, "generated_tokens": 0, "elapsed_s": f.get("elapsed_s") or 0,
        "investigation_elapsed_s": f.get("elapsed_s") or 0,
        "synthesis_status": "not_run", "trial_failure": f.get("error"),
    }


def enrich(rows):
    cache = {}
    enriched = a129.enrich_rows(rows, "E", cache)
    for r in enriched:
        r["local_correct"] = bool(r.get("local") == r.get("truth_local"))
        r["overall_correct"] = bool(r.get("verdict") == r.get("label"))
        r["both_correct"] = bool(r["overall_correct"] and r["local_correct"])
    return enriched


def aggregate_metrics(rows, failures=0):
    m = a138.extended_metrics(rows, "new", {}) if False else None
    m = a129.metrics(rows)
    m["failures_total"] = int(failures)
    m["n_with_failures"] = m["n"]
    # pim / turns / LAST CHECK added separately
    return m


def per_dataset(rows):
    return a129.per_dataset(rows)


def pim_audit(records, traces, tmap):
    rows = []
    for rec in records:
        sid = rec["sample_id"]
        if "pim" not in (rec.get("executed_order") or []):
            continue
        trace = traces.get(sid) or {}
        calls = (trace.get("metadata") or {}).get("model_calls") or []
        pim_idx = None
        for i, call in enumerate(calls):
            if "<call_pim" in (call.get("raw_output") or ""):
                pim_idx = i
                break

        def verdict_at(raw):
            mm = list(re.finditer(r"<verdict>\s*(\{.*?\})\s*</verdict>",
                                  raw or "", re.S))
            if not mm:
                return None
            try:
                return json.loads(mm[-1].group(1))
            except Exception:
                return None

        pre = post = None
        if pim_idx is not None:
            for call in reversed(calls[:pim_idx]):
                v = verdict_at(call.get("raw_output"))
                if v:
                    pre = v
                    break
            for call in calls[pim_idx + 1:]:
                v = verdict_at(call.get("raw_output"))
                if v:
                    post = v
                    break
        tok = next((t for t in trace.get("evidence_chain") or []
                    if t.get("source") == "pim_expert"), None)
        check = (tok or {}).get("pim_region_check") or {}
        req = check.get("requested_region")
        t = tmap.get(sid) or {}
        pre_l, post_l = (pre or {}).get("local_manipulation"), (
            post or {}).get("local_manipulation")
        pre_v, post_v = (pre or {}).get("verdict"), (post or {}).get("verdict")
        rows.append({
            "sample_id": sid, "dataset": rec.get("dataset"),
            "truth_local": t.get("local_manipulation"),
            "truth_label": t.get("label"),
            "pre_pim_verdict": pre_v, "post_pim_verdict": post_v,
            "pre_pim_local": pre_l, "post_pim_local": post_l,
            "final_verdict": rec.get("verdict"),
            "final_local": rec.get("local_manipulation"),
            "local_changed": pre_l != post_l,
            "verdict_changed": pre_v != post_v,
            "final_local_correct": rec.get("local_manipulation") == t.get(
                "local_manipulation"),
            "final_overall_correct": rec.get("verdict") == t.get("label"),
            "requested_region": bool(isinstance(req, dict)),
            "requested_same_region_support": bool(
                isinstance(req, dict) and req.get("same_region_support")),
            "independent_candidates": len(
                check.get("independent_candidates") or []),
            "pim_first": rec.get("first_tool") == "pim",
        })
    return rows, {
        "pim_calls": len(rows),
        "pim_first": sum(r["pim_first"] for r in rows),
        "pim_review_after_other_tools": sum(not r["pim_first"] for r in rows),
        "requested_region_calls": sum(r["requested_region"] for r in rows),
        "requested_same_region_support_true": sum(
            r["requested_same_region_support"] for r in rows),
        "with_independent_candidates": sum(
            bool(r["independent_candidates"]) for r in rows),
        "pre_to_post_local_changed": sum(r["local_changed"] for r in rows),
        "pre_to_post_verdict_changed": sum(r["verdict_changed"] for r in rows),
        "final_local_correct_among_pim": sum(
            r["final_local_correct"] for r in rows),
        "final_overall_correct_among_pim": sum(
            r["final_overall_correct"] for r in rows),
    }


def last_check_audit(records, traces):
    rows = []
    for rec in records:
        sid = rec["sample_id"]
        trace = traces.get(sid) or {}
        conv = trace.get("conversations") or []
        triggers = 0
        retests = 0
        called_tools = Counter()
        checks = (trace.get("final_verdict") or {}).get(
            "last_check_checks") or rec.get("last_check_checks") or []
        for i, turn in enumerate(conv):
            if turn.get("from") != "user":
                continue
            val = turn.get("value") or ""
            if "LAST CHECK" not in val:
                continue
            triggers += 1
            nxt = next((conv[j].get("value") or "" for j in range(i + 1, len(conv))
                        if conv[j].get("from") == "gpt"), "")
            for tool in ("probe", "trufor", "pim"):
                if f"<call_{tool}" in nxt or f"<call_{tool}>" in nxt:
                    retests += 1
                    called_tools[tool] += 1
        rows.append({
            "sample_id": sid,
            "last_check_triggers": triggers,
            "last_check_retest_actions": retests,
            "last_check_retest_tools": dict(called_tools),
            "last_check_checks_total": len(checks),
            "last_check_after_check_called": sum(
                (c.get("after_check") == "called") for c in checks),
            "last_check_check_kinds": dict(Counter(
                c.get("kind") for c in checks)),
        })
    return rows, {
        "samples_with_last_check": sum(r["last_check_triggers"] > 0 for r in rows),
        "last_check_triggers_total": sum(r["last_check_triggers"] for r in rows),
        "samples_with_retest_after_last_check": sum(
            r["last_check_retest_actions"] > 0 for r in rows),
        "retest_actions_total": sum(r["last_check_retest_actions"] for r in rows),
        "retest_tool_counts": dict(sum((Counter(r["last_check_retest_tools"])
                                        for r in rows), Counter())),
        "last_check_checks_total": sum(r["last_check_checks_total"] for r in rows),
        "last_check_after_check_called": sum(
            r["last_check_after_check_called"] for r in rows),
        "last_check_check_kinds": dict(sum(
            (Counter(r["last_check_check_kinds"]) for r in rows), Counter())),
    }


def lc_metrics(rows):
    m = a129.metrics(rows)
    m["mean_turns"] = round(
        sum(int(r.get("model_turns") or 0) for r in rows) / max(1, len(rows)), 3)
    m["turns"] = sum(int(r.get("model_turns") or 0) for r in rows)
    return m


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tmap = truth_map()
    new_raw = load_batches(FULL)
    failures = load_failures(FULL)
    new_raw = apply_truth(new_raw, tmap)
    if failures:
        have = {r.get("sample_id") for r in new_raw}
        for f in failures:
            if f.get("sample_id") not in have:
                new_raw.append(apply_truth([placeholder_failure(f, tmap)], tmap)[0])
    new_rows = enrich(new_raw)
    traces = {r["sample_id"]: trace_for(r) for r in new_raw}
    def add_engineering(rows, metrics):
        metrics = dict(metrics)
        metrics["pim_calls"] = sum("pim" in (r.get("order") or []) for r in rows)
        metrics["local_coverage"] = sum(
            any(tool in ("trufor", "pim") for tool in (r.get("order") or []))
            or bool(r.get("trufor_score")) or bool(r.get("pim_called"))
            for r in rows)
        metrics["coverage_edited"] = sum(
            bool(r.get("mask_path")) and (
                any(tool in ("trufor", "pim") for tool in (r.get("order") or []))
                or bool(r.get("trufor_score")) or bool(r.get("pim_called")))
            for r in rows)
        metrics["coverage_unedited"] = sum(
            not r.get("mask_path") and (
                any(tool in ("trufor", "pim") for tool in (r.get("order") or []))
                or bool(r.get("trufor_score")) or bool(r.get("pim_called")))
            for r in rows)
        metrics["protocol_violations"] = sum(
            int(r.get("protocol_violations") or 0) for r in rows)
        metrics["verdict_validation_failed"] = sum(
            bool(r.get("verdict_validation_failed")) for r in rows)
        metrics["evidence_check_failed"] = sum(
            r.get("evidence_check_status") == "failed" for r in rows)
        metrics["format_exhausted"] = sum(
            r.get("halting_reason") not in (None, "model_concluded")
            for r in rows)
        return metrics

    new_metrics = add_engineering(new_rows, lc_metrics(new_rows))
    new_metrics["expert_calls"] = new_metrics.pop("calls", 0)
    new_metrics["mean_expert_calls"] = new_metrics.pop("mean_calls", None)
    new_metrics["failures"] = len(failures)

    # Synthesis / engineering stats and quality.
    synth_status = Counter(r.get("synthesis_status") for r in new_raw)
    frozen_ok = sum(bool(r.get("synthesis_frozen_fields_preserved"))
                    for r in new_raw)
    evidence_ok = sum(bool(r.get("synthesis_evidence_chain_preserved"))
                      for r in new_raw)
    synth_findings = Counter()
    synth_warn = 0
    synth_defect = 0
    synth_jargon_samples = []
    synth_semantic_issues = {}
    synth_lengths = []
    for r in new_raw:
        sid = r.get("sample_id")
        text = r.get("synthesis") or ""
        cjk = len(re.findall(r"[一-鿿]", text))
        synth_lengths.append(cjk)
        trace = traces.get(sid) or {}
        try:
            findings = _findings_for_synthesis(
                text, label="full60", record=r, trace=trace,
                frozen_regions=r.get("suspicious_regions") or [],
                report=r.get("report") or "",
                reasoning=r.get("reasoning") or "")
            for f in findings:
                if f.get("kind") != "summary_signal":
                    synth_findings[f.get("kind")] += 1
            sc = _severity_counts(findings)
            synth_defect += sc.get("defect", 0)
            synth_warn += sc.get("warning", 0)
        except Exception as exc:
            synth_findings["check_error:" + type(exc).__name__] += 1
        try:
            sem = _semantic_checks(text, r, trace)
        except Exception:
            sem = {}
        if sem:
            synth_semantic_issues[sid] = sem
        jarg = _natural_jargon(text)
        if jarg:
            synth_jargon_samples.append({"sample_id": sid, "hits": jarg})
    synth_summary = {
        "status_counts": dict(synth_status),
        "completed": synth_status.get("completed", 0),
        "failed": synth_status.get("failed", 0),
        "skipped_invalid_verdict": synth_status.get("skipped_invalid_verdict", 0),
        "frozen_fields_preserved": frozen_ok,
        "evidence_chain_preserved": evidence_ok,
        "context_versions": dict(Counter(r.get("synthesis_context_version")
                                         for r in new_raw)),
        "avg_cjk_chars": round(sum(synth_lengths) / max(1, len(synth_lengths)), 1),
        "min_cjk_chars": min(synth_lengths) if synth_lengths else None,
        "max_cjk_chars": max(synth_lengths) if synth_lengths else None,
        "findings_counts": dict(synth_findings),
        "defect_total": synth_defect,
        "warning_total": synth_warn,
        "jargon_samples": synth_jargon_samples,
        "semantic_issue_samples": synth_semantic_issues,
        "synthesis_elapsed_s": round(sum(
            float(r.get("synthesis_elapsed_s") or 0) for r in new_raw), 2),
        "synthesis_generated_tokens": sum(
            int(r.get("synthesis_generated_tokens") or 0) for r in new_raw),
        "synthesis_input_tokens": sum(
            int(r.get("synthesis_input_tokens") or 0) for r in new_raw),
        "investigation_elapsed_s": round(sum(
            float(r.get("investigation_elapsed_s") or 0) for r in new_raw), 2),
        "total_elapsed_s": round(sum(
            float(r.get("total_elapsed_s") or 0) for r in new_raw), 2),
        "investigation_generated_tokens": sum(
            int(r.get("investigation_generated_tokens") or 0) for r in new_raw),
        "investigation_input_tokens": sum(
            int(r.get("investigation_input_tokens") or 0) for r in new_raw),
    }
    synth_summary["total_generated_tokens"] = (
        synth_summary["investigation_generated_tokens"]
        + synth_summary["synthesis_generated_tokens"])
    synth_summary["total_input_tokens"] = (
        synth_summary["investigation_input_tokens"]
        + synth_summary["synthesis_input_tokens"])
    new_metrics["investigation_elapsed_s"] = synth_summary["investigation_elapsed_s"]
    new_metrics["synthesis_elapsed_s"] = synth_summary["synthesis_elapsed_s"]
    new_metrics["end_to_end_elapsed_s"] = synth_summary["total_elapsed_s"]

    # LAST CHECK / PIM
    lc_rows, lc_summary = last_check_audit(new_raw, traces)
    pim_rows, pim_summary = pim_audit(new_raw, traces, tmap)

    # Historical arms.
    c138_raw = apply_truth(load_batches(C138), tmap)
    c138_rows = enrich(c138_raw)
    c138_traces = {r["sample_id"]: trace_for(r) for r in c138_raw}
    c138_metrics = lc_metrics(c138_rows)
    c138_metrics["expert_calls"] = c138_metrics.pop("calls", 0)
    c138_metrics["mean_expert_calls"] = c138_metrics.pop("mean_calls", None)

    a130_raw = apply_truth(load_batches(A130 / "F60"), tmap)
    a130_rows = enrich(a130_raw)
    a130_metrics = lc_metrics(a130_rows)
    a130_metrics["expert_calls"] = a130_metrics.pop("calls", 0)
    a130_metrics["mean_expert_calls"] = a130_metrics.pop("mean_calls", None)

    # §14.139 focus8 + same 8 subset of new full60.
    focus_payload = load_json(FOCUS8)["samples"]
    focus_ids = [s["sample_id"] for s in focus_payload]
    c139_raw = apply_truth(load_json(C139 / "focus8/records.json"), tmap)
    c139_rows = enrich(c139_raw)
    c139_metrics = lc_metrics(c139_rows)
    c139_metrics["expert_calls"] = c139_metrics.pop("calls", 0)
    c139_metrics["mean_expert_calls"] = c139_metrics.pop("mean_calls", None)
    new_focus_rows = [r for r in new_rows if r["sample_id"] in set(focus_ids)]
    new_focus_metrics = lc_metrics(new_focus_rows)
    new_focus_metrics["expert_calls"] = new_focus_metrics.pop("calls", 0)
    new_focus_metrics["mean_expert_calls"] = new_focus_metrics.pop("mean_calls", None)
    c138_focus_rows = [r for r in c138_rows
                       if r["sample_id"] in set(focus_ids)]
    c138_focus_metrics = lc_metrics(c138_focus_rows)
    c138_focus_metrics["expert_calls"] = c138_focus_metrics.pop("calls", 0)
    c138_focus_metrics["mean_expert_calls"] = c138_focus_metrics.pop(
        "mean_calls", None)

    # Per-image comparison new full60 vs §14.138 full60.
    old_by = {r["sample_id"]: r for r in c138_rows}
    new_by = {r["sample_id"]: r for r in new_rows}
    changes = []
    summary_changes = {
        "overall_new_correct": [], "overall_lost_correct": [],
        "overall_changed": [], "local_new_tampered": [],
        "local_lost_tampered": [], "local_new_fp": [],
        "local_fp_removed": [], "path_changed": [],
        "both_new_correct": [], "both_lost_correct": [],
    }
    for sid, r in new_by.items():
        o = old_by.get(sid)
        if not o:
            continue
        item = {
            "sample_id": sid, "dataset": r.get("dataset"),
            "truth": r.get("label"),
            "truth_local": r.get("local_manipulation_truth"),
            "old": {k: o.get(k) for k in (
                "verdict", "local", "overall_correct", "local_correct",
                "both_correct", "iou_bbox", "iou_pixel", "calls", "first",
                "order", "report")},
            "new": {k: r.get(k) for k in (
                "verdict", "local", "overall_correct", "local_correct",
                "both_correct", "iou_bbox", "iou_pixel", "calls", "first",
                "order", "report")},
            "label_changed": (o.get("verdict") != r.get("verdict")
                              or o.get("local") != r.get("local")),
            "path_changed": (list(o.get("order") or [])
                             != list(r.get("order") or [])),
            "synthesis_semantic_checks": synth_semantic_issues.get(sid) or {},
        }
        item["overall_changed"] = o.get("verdict") != r.get("verdict")
        item["local_changed"] = o.get("local") != r.get("local")
        item["iou_bbox_delta"] = (
            (r.get("iou_bbox") or 0) - (o.get("iou_bbox") or 0))
        item["iou_pixel_delta"] = (
            (r.get("iou_pixel") or 0) - (o.get("iou_pixel") or 0))
        changes.append(item)
        if r["overall_correct"] and not o["overall_correct"]:
            summary_changes["overall_new_correct"].append(sid)
        if o["overall_correct"] and not r["overall_correct"]:
            summary_changes["overall_lost_correct"].append(sid)
        if item["overall_changed"]:
            summary_changes["overall_changed"].append(sid)
        if r.get("truth_local") == "Tampered":
            if r["local"] == "Tampered" and o["local"] != "Tampered":
                summary_changes["local_new_tampered"].append(sid)
            if o["local"] == "Tampered" and r["local"] != "Tampered":
                summary_changes["local_lost_tampered"].append(sid)
        else:
            if r["local"] == "Tampered" and o["local"] != "Tampered":
                summary_changes["local_new_fp"].append(sid)
            if o["local"] == "Tampered" and r["local"] != "Tampered":
                summary_changes["local_fp_removed"].append(sid)
        if item["path_changed"]:
            summary_changes["path_changed"].append(sid)
        if r["both_correct"] and not o["both_correct"]:
            summary_changes["both_new_correct"].append(sid)
        if o["both_correct"] and not r["both_correct"]:
            summary_changes["both_lost_correct"].append(sid)

    # Per-image synthetic summary CSV + comparison JSON.
    out_summary = {
        "schema": "deep_review_independent_synthesis_14141_full60/1",
        "scope": {"new_full60": len(new_rows), "c138_full60": len(c138_rows),
                  "a130_full60": len(a130_rows), "c139_focus8": len(c139_rows),
                  "new_focus8_subset": len(new_focus_rows)},
        "new_full60": new_metrics,
        "new_full60_per_dataset": per_dataset(new_rows),
        "c138_full60": c138_metrics,
        "c138_full60_per_dataset": per_dataset(c138_rows),
        "a130_full60": a130_metrics,
        "a130_full60_per_dataset": per_dataset(a130_rows),
        "c139_focus8": c139_metrics,
        "c138_focus8_subset": c138_focus_metrics,
        "new_focus8_subset": new_focus_metrics,
        "synthesis": synth_summary,
        "last_check": lc_summary,
        "pim": pim_summary,
        "pim_rows": pim_rows,
        "last_check_rows": lc_rows,
        "changes_vs_c138": {k: sorted(v) for k, v in summary_changes.items()},
        "failures": failures,
    }
    (OUT / "summary.json").write_text(
        json.dumps(out_summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (OUT / "per_image_changes.json").write_text(
        json.dumps(changes, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    with (OUT / "per_image.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow([
            "sample_id", "dataset", "truth", "truth_local",
            "c138_verdict", "c138_local", "new_verdict", "new_local",
            "overall_changed", "local_changed", "path_changed",
            "c138_both", "new_both", "c138_iou_bbox", "new_iou_bbox",
            "c138_iou_pixel", "new_iou_pixel",
            "c138_order", "new_order", "new_synthesis_status",
            "new_synthesis_cjk", "new_synthesis_semantic_checks",
        ])
        for sid, r in sorted(new_by.items()):
            o = old_by.get(sid, {})
            ch = next((c for c in changes if c["sample_id"] == sid), {})
            txt = r.get("synthesis") or ""
            w.writerow([
                sid, r.get("dataset"), r.get("label"),
                r.get("local_manipulation_truth"),
                o.get("verdict"), o.get("local"),
                r.get("verdict"), r.get("local"),
                ch.get("overall_changed"), ch.get("local_changed"),
                ch.get("path_changed"),
                ch.get("old", {}).get("both_correct"),
                ch.get("new", {}).get("both_correct"),
                ch.get("old", {}).get("iou_bbox"),
                ch.get("new", {}).get("iou_bbox"),
                ch.get("old", {}).get("iou_pixel"),
                ch.get("new", {}).get("iou_pixel"),
                ">".join(ch.get("old", {}).get("order") or []),
                ">".join(ch.get("new", {}).get("order") or []),
                r.get("synthesis_status"),
                len(re.findall(r"[一-鿿]", txt)),
                json.dumps(ch.get("synthesis_semantic_checks") or {},
                           ensure_ascii=False),
            ])
    (OUT / "pim_audit.json").write_text(
        json.dumps(pim_rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "last_check_audit.json").write_text(
        json.dumps(lc_rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Markdown report.
    def fmt_metric(x):
        if x is None:
            return "—"
        return f"{x:.4f}" if isinstance(x, float) else str(x)

    def arm_row(name, m):
        n = m["n"]
        return (f"| {name} | {m['correct']}/{n} | {m['abstain']} | "
                f"{m['real_fp']}/{m['real_n']} | {m['fake_detected']}/{m['fake_n']} | "
                f"{m['local_tampered']}/{m['edited_n']} | "
                f"{m['local_fp']}/{n - m['edited_n']} | "
                f"{m['unedited_local_correct']}/{n - m['edited_n']} | "
                f"{m['both_correct']}/{n} | {fmt_metric(m['iou_bbox'])} | "
                f"{fmt_metric(m['iou_pixel'])} | {m.get('expert_calls', m.get('calls', 0))} | "
                f"{m.get('investigation_elapsed_s', m.get('elapsed_s', ''))} |")

    lines = [
        "# §14.141 报告层修复 + 完整 60 图深判回归对照",
        "",
        "## 1. 运行范围与配置",
        f"- 新完整深判：{BASE}/full60/batch1+2，样本范围 60 张 JPEG-q95（原 §14.138 samples_60.json；真值按 sample_id）。",
        "- 配置：Qwen3-VL-8B-Instruct Base（0c351dd0）、无 LoRA、BF16、greedy、non-thinking、"
        "FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true、PROBE/TruFor/PIM、匿名证据路径、"
        "调查 max_new_tokens=2048、独立 synthesis max_new_tokens=1024、baseline60 缓存。",
        f"- 对照范围：§14.138 C 完整 60；§14.130 F60 历史基线完整 60；§14.139 focus8 仅 8 张子集"
        f"（同时列出新完整运行同 8 张子集与 §14.138 同 8 张子集，避免把不同范围混为一谈）。",
        f"- 运行失败：{len(failures)}；弃权与失败计入总分母。",
        "",
        "## 2. 统一比较表（总体与局部）",
        "",
        "| 版本/范围 | 总体正确 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | 未编辑局部对 | 同时判对 | bbox IoU | pixel IoU | 专家调用 | 调查耗时s |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        arm_row("§14.130 F60（60）", a130_metrics),
        arm_row("§14.138 C60（60）", c138_metrics),
        arm_row("§14.139 focus8（8）", c139_metrics),
        arm_row("§14.138 同8子集（8）", c138_focus_metrics),
        arm_row("本轮 V3 完整60（60）", new_metrics),
        arm_row("本轮 V3 同8子集（8）", new_focus_metrics),
        "",
        "> 本轮 V3 的专家调用/调查耗时仅统计调查阶段；独立 synthesis 单列见下。",
        "",
        "### 2.1 本轮五数据集",
        "| 数据集 | n | 总体正确 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | 同时判对 | bbox IoU | pixel IoU |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for ds, m in sorted(per_dataset(new_rows).items()):
        lines.append(
            f"| {ds} | {m['n']} | {m['correct']}/{m['n']} | {m['abstain']} | "
            f"{m['real_fp']}/{m['real_n']} | {m['fake_detected']}/{m['fake_n']} | "
            f"{m['local_tampered']}/{m['edited_n']} | {m['local_fp']}/{m['n'] - m['edited_n']} | "
            f"{m['both_correct']}/{m['n']} | {fmt_metric(m['iou_bbox'])} | {fmt_metric(m['iou_pixel'])} |")
    lines += [
        "",
        "## 3. 自主调用、LAST CHECK 与 PIM",
        f"- 首调：{new_metrics['first_tool_counts']}；单/双/三专家：{new_metrics['single']}/{new_metrics['double']}/{new_metrics['triple']}；"
        f"专家总调用 {new_metrics.get('expert_calls', new_metrics.get('calls', 0))}（均值 {new_metrics.get('mean_expert_calls', new_metrics.get('mean_calls'))}）；模型轮次 {new_metrics['turns']}（均值 {new_metrics.get('mean_turns')}）。",
        f"- PIM：调用样本 {pim_summary['pim_calls']}，首调 {pim_summary['pim_first']}，非首调复核 {pim_summary['pim_review_after_other_tools']}，"
        f"指定复核区域 {pim_summary['requested_region_calls']}，其中同区支持为真 {pim_summary['requested_same_region_support_true']}，"
        f"独立候选 {pim_summary['with_independent_candidates']}；PIM 调用前后局部改变 {pim_summary['pre_to_post_local_changed']}、"
        f"总体改变 {pim_summary['pre_to_post_verdict_changed']}；PIM 样本最终局部正确 {pim_summary['final_local_correct_among_pim']}/"
        f"{pim_summary['pim_calls']}、总体正确 {pim_summary['final_overall_correct_among_pim']}/{pim_summary['pim_calls']}。",
        f"- LAST CHECK：触发样本 {lc_summary['samples_with_last_check']}，触发 {lc_summary['last_check_triggers_total']} 次；"
        f"触发后补测动作 {lc_summary['retest_actions_total']}（工具 {lc_summary['retest_tool_counts']}）；"
        f"检查记录 {lc_summary['last_check_checks_total']}（种类 {lc_summary['last_check_check_kinds']}）。",
        f"- 本地测量覆盖：{new_metrics['local_coverage']}/{new_metrics['n']}；编辑图覆盖 {new_metrics['coverage_edited']}/{new_metrics['edited_n']}；未编辑覆盖 {new_metrics['coverage_unedited']}/{new_metrics['n'] - new_metrics['edited_n']}。",
        "",
        "## 4. 工程稳定性与独立 synthesis",
        f"- 调查阶段：截断 {new_metrics['truncated_calls']}、格式重试 {new_metrics['format_retries']}、protocol violations "
        f"{new_metrics.get('protocol_violations', 0)}、verdict_validation_failed "
        f"{sum(1 for r in new_rows if r.get('verdict_validation_failed'))}、"
        f"evidence_check failed {sum(1 for r in new_rows if r.get('evidence_check_status') == 'failed')}、"
        f"files {new_metrics.get('failures', 0)}；halting_reason {dict(Counter(r.get('halting_reason') for r in new_raw))}。",
        f"- 独立 synthesis：{dict(synth_status)}；冻结字段保持 {frozen_ok}/60、证据链保持 {evidence_ok}/60；"
        f"平均 {synth_summary['avg_cjk_chars']} 中文字符（{synth_summary['min_cjk_chars']}–{synth_summary['max_cjk_chars']}）；"
        f"自动检查 defect {synth_defect}/warning {synth_warn} {dict(synth_findings)}；"
        f"术语泄漏 {len(synth_jargon_samples)} 张；语义检查命中 {len(synth_semantic_issues)} 张 {list(synth_semantic_issues)[:8]}。",
        f"- 耗时/token（60 张调查阶段）：调查 {synth_summary['investigation_elapsed_s']}s + 独立 synthesis "
        f"{synth_summary['synthesis_elapsed_s']}s = {synth_summary['total_elapsed_s']}s；"
        f"调查 generated/input {synth_summary['investigation_generated_tokens']}/"
        f"{synth_summary['investigation_input_tokens']}；synthesis generated/input "
        f"{synth_summary['synthesis_generated_tokens']}/{synth_summary['synthesis_input_tokens']}；"
        f"总 generated/input {synth_summary['total_generated_tokens']}/{synth_summary['total_input_tokens']}。",
        "",
        "## 5. 与 §14.138 C60 的逐图变化",
        f"- 总体新增判对 {len(summary_changes['overall_new_correct'])}：{summary_changes['overall_new_correct']}",
        f"- 总体丢失判对 {len(summary_changes['overall_lost_correct'])}：{summary_changes['overall_lost_correct']}",
        f"- 局部新增 Tampered {len(summary_changes['local_new_tampered'])}：{summary_changes['local_new_tampered']}",
        f"- 局部丢失 Tampered {len(summary_changes['local_lost_tampered'])}：{summary_changes['local_lost_tampered']}",
        f"- 局部新增 FP {len(summary_changes['local_new_fp'])}：{summary_changes['local_new_fp']}",
        f"- 局部移除 FP {len(summary_changes['local_fp_removed'])}：{summary_changes['local_fp_removed']}",
        f"- 调用路径变化 {len(summary_changes['path_changed'])}：{summary_changes['path_changed']}",
        "",
        "| # | sample | 真值 | §14.138 总体/局部 | 本轮 总体/局部 | 变化 | 路径（旧→新） | 局部IoU旧→新 | synthesis语义提示 |",
        "|---:|---|---|---|---|---|---|---|---|",
    ]
    for i, ch in enumerate(sorted(changes, key=lambda x: x["sample_id"]), 1):
        o, r = ch["old"], ch["new"]
        flags = []
        if ch["overall_changed"]:
            flags.append("总体")
        if ch["local_changed"]:
            flags.append("局部")
        if ch["path_changed"]:
            flags.append("路径")
        sem = json.dumps(ch["synthesis_semantic_checks"],
                         ensure_ascii=False) if ch["synthesis_semantic_checks"] else ""
        lines.append(
            f"| {i} | `{ch['sample_id']}` | {ch['truth']}/{ch['truth_local']} | "
            f"{o.get('verdict')}/{o.get('local')} | {r.get('verdict')}/{r.get('local')} | "
            f"{'、'.join(flags) or '—'} | {'>'.join(o.get('order') or [])}→"
            f"{'>'.join(r.get('order') or [])} | {o.get('iou_bbox')}→{r.get('iou_bbox')} | {sem} |")
    lines += ["", "## 6. Focus 8 明细（§14.139 对照 + 本轮同 8 张）", ""]
    new_focus_by = {r["sample_id"]: r for r in new_focus_rows}
    c139_by = {r["sample_id"]: r for r in c139_rows}
    c138_by = {r["sample_id"]: r for r in c138_rows}
    for sid in focus_ids:
        rn = new_focus_by.get(sid, {})
        r9 = c139_by.get(sid, {})
        r8 = c138_by.get(sid, {})
        lines.append(
            f"- `{sid}`：真值 {rn.get('label')}/{rn.get('local_manipulation_truth')}；"
            f"§14.138 {r8.get('verdict')}/{r8.get('local')}；§14.139 {r9.get('verdict')}/{r9.get('local')}；"
            f"本轮 {rn.get('verdict')}/{rn.get('local')}；路径 {r8.get('order')} / {r9.get('order')} / {rn.get('order')}")
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {OUT/'summary.json'}, {OUT/'report.md'}, {OUT/'per_image.csv'}")
    print(json.dumps({
        "new": {k: new_metrics[k] for k in (
            "n", "correct", "abstain", "real_fp", "fake_detected",
            "local_tampered", "local_fp", "unedited_local_correct",
            "both_correct", "iou_bbox", "iou_pixel", "expert_calls")},
        "c138": {k: c138_metrics[k] for k in (
            "n", "correct", "abstain", "real_fp", "fake_detected",
            "local_tampered", "local_fp", "unedited_local_correct",
            "both_correct", "iou_bbox", "iou_pixel", "expert_calls")},
        "a130": {k: a130_metrics[k] for k in (
            "n", "correct", "abstain", "real_fp", "fake_detected",
            "local_tampered", "local_fp", "unedited_local_correct",
            "both_correct", "iou_bbox", "iou_pixel", "expert_calls")},
        "synthesis": {k: synth_summary[k] for k in (
            "completed", "failed", "frozen_fields_preserved",
            "evidence_chain_preserved", "avg_cjk_chars", "defect_total",
            "warning_total", "investigation_elapsed_s", "synthesis_elapsed_s",
            "total_elapsed_s")},
        "changes": {k: len(v) for k, v in summary_changes.items()},
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
