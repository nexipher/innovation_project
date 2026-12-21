#!/usr/bin/env python3
"""§14.163 representative 12-image validation analysis.

Compares repaired A (Transformers serial) and B (vLLM c4 + Prefix Cache on)
against §14.161 A0/B0 and §14.162 B1–B3 reference results for the same images.
"""
from __future__ import annotations

import csv
import json
import statistics
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from analyze_accel_14157 import score_accuracy  # noqa: E402
from analyze_accel_14161 import normalize_tool  # noqa: E402

EXP_163 = ROOT / "sft_data/inference_acceleration_14163_20261221"
EXP_162 = ROOT / "sft_data/inference_acceleration_14162_20261221"
EXP_161 = ROOT / "sft_data/inference_acceleration_14161_20261220"
OUT = EXP_163 / "analysis"
HISTORICAL_RUN_KEYS = {
    "A0": "A0_14161",
    "B0": "B0_14161",
    "B1": "B1_14162",
    "B2": "B2_14162",
    "B3": "B3_14162",
}


def load_json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def rnd(v, n=3):
    if v is None:
        return None
    return round(float(v), n)


def load_refs(sample_ids):
    runs = {}
    a = []
    for rel in ("A_serial/batch1", "A_serial/batch2"):
        a += load_json(EXP_161 / rel / "records.json", []) or []
    b = []
    for rel in ("B_vllm_c4/batch1", "B_vllm_c4/batch2"):
        b += load_json(EXP_161 / rel / "records.json", []) or []
    runs["A0_14161"] = [r for r in a if r.get("sample_id") in sample_ids]
    runs["B0_14161"] = [r for r in b if r.get("sample_id") in sample_ids]
    for rd in ("B1", "B2", "B3"):
        recs = load_json(EXP_162 / rd / "records.json", []) or []
        runs[f"{rd}_14162"] = [r for r in recs if r.get("sample_id") in sample_ids]
    runs["A_14163"] = load_json(EXP_163 / "A_serial/records.json", []) or []
    runs["B_14163"] = load_json(
        EXP_163 / "B_vllm_c4_pc_on/records.json", []) or []
    return runs


def _trace(rec):
    p = Path(rec.get("trace_path") or "")
    if not p.is_absolute():
        p = ROOT / p
    if not p.exists():
        return {}
    return load_json(p, {}) or {}


def _bboxes(rec):
    out = []
    for x in rec.get("suspicious_regions") or []:
        if isinstance(x, dict) and isinstance(x.get("bbox"), list):
            out.append(tuple(x["bbox"]))
    return tuple(sorted(out))


def _order(rec):
    return tuple(normalize_tool(x) for x in rec.get("executed_order") or [])


def _evidence_summary(rec, trace):
    ev = ((trace.get("final_verdict") or {}).get("evidence_check")
          or (trace.get("metadata") or {}).get("evidence_check") or {})
    findings = ev.get("findings") or []
    after = ev.get("after_correction") or []
    rows = []
    for stage, arr in (("initial", findings), ("after_correction", after)):
        for f in arr:
            rows.append({
                "stage": stage, "kind": f.get("kind"),
                "source": f.get("source"), "field": f.get("field"),
                "value": f.get("value"),
                "sentence": str(f.get("sentence") or "")[:240],
                "why": str(f.get("why") or "")[:240],
            })
    return {
        "status": rec.get("evidence_check_status") or ev.get("status"),
        "initial_findings_n": len(findings),
        "after_correction_findings_n": len(after),
        "runtime_findings_rows": rows,
    }


def _format_summary(rec, trace):
    md = trace.get("metadata") or {}
    calls = rec.get("model_calls") or md.get("model_calls") or []
    diags = md.get("format_diagnoses") or []
    repairs = md.get("controller_format_repairs") or []
    client_diag_codes = Counter()
    client_repairs = []
    client_rep_n = 0
    max_new_tokens_inv = Counter()
    for c in calls:
        fd = c.get("format_diagnosis") or {}
        if fd:
            client_diag_codes[str(fd.get("code"))] += 1
        elif c.get("format_error_code"):
            client_diag_codes[str(c.get("format_error_code"))] += 1
        if c.get("repair_type") or c.get("repair"):
            client_rep_n += 1
            client_repairs.append({
                "turn": c.get("turn"), "attempt": c.get("attempt"),
                "repair_type": c.get("repair_type"),
                "content_preserved": (c.get("repair") or {}).get(
                    "content_preserved"),
                "parsed_verdict": (c.get("parsed_verdict") or {}).get("verdict")
                if isinstance(c.get("parsed_verdict"), dict) else None,
                "parsed_local": (c.get("parsed_verdict") or {}).get(
                    "local_manipulation")
                if isinstance(c.get("parsed_verdict"), dict) else None,
            })
        if c.get("protocol_mode") != "synthesis":
            gs = c.get("generation_stats") or {}
            if gs.get("max_new_tokens") is not None:
                max_new_tokens_inv[gs.get("max_new_tokens")] += 1
    syn = (trace.get("final_verdict") or {}).get("independent_synthesis") or {}
    syn_mnt = syn.get("max_new_tokens")
    return {
        "format_retries": rec.get("format_retries"),
        "truncated_calls": rec.get("truncated_calls"),
        "model_call_attempts": rec.get("model_call_attempts"),
        "model_turns": rec.get("model_turns"),
        "protocol_violations": rec.get("protocol_violations"),
        "halting_reason": rec.get("halting_reason"),
        "budget_exhausted": rec.get("halting_reason") == "budget_exhausted",
        "verdict_validation_failed": bool(rec.get("verdict_validation_failed")),
        "synthesis_status": rec.get("synthesis_status"),
        "synthesis_truncated": bool(rec.get("synthesis_truncated")),
        "format_diagnoses_controller": dict(Counter(
            str(x.get("code")) for x in diags)),
        "format_diagnoses_client": dict(client_diag_codes),
        "controller_repairs_n": len(repairs),
        "client_repairs_n": client_rep_n,
        "client_repairs": client_repairs,
        "investigation_max_new_tokens": dict(max_new_tokens_inv),
        "synthesis_max_new_tokens": syn_mnt,
    }


def _timing_summary(rec):
    return {
        "elapsed_s": rnd(rec.get("elapsed_s")),
        "investigation_elapsed_s": rnd(rec.get("investigation_elapsed_s")),
        "synthesis_elapsed_s": rnd(rec.get("synthesis_elapsed_s")),
        "total_elapsed_s": rnd(rec.get("total_elapsed_s") or rec.get("elapsed_s")),
        "generated_tokens": rec.get("generated_tokens"),
        "input_tokens": rec.get("input_tokens"),
    }


def run_metrics(records, samples):
    acc = score_accuracy(records, samples)
    ev_status = Counter()
    ev_rows = 0
    ev_nonpass = 0
    for r in records:
        tr = _trace(r)
        e = _evidence_summary(r, tr)
        ev_status[str(e["status"])] += 1
        ev_rows += len(e["runtime_findings_rows"])
        if e["status"] != "pass":
            ev_nonpass += 1
    elapsed = [float(r.get("elapsed_s") or 0) for r in records]
    inv = [float(r.get("investigation_elapsed_s") or 0) for r in records]
    syn = [float(r.get("synthesis_elapsed_s") or 0) for r in records]
    fmt = {
        "format_retries_sum": sum(int(r.get("format_retries") or 0) for r in records),
        "truncated_calls_sum": sum(int(r.get("truncated_calls") or 0) for r in records),
        "protocol_violations_sum": sum(int(r.get("protocol_violations") or 0) for r in records),
        "model_call_attempts_sum": sum(int(r.get("model_call_attempts") or 0) for r in records),
        "model_turns_sum": sum(int(r.get("model_turns") or 0) for r in records),
        "samples_with_format_retry": sum(1 for r in records
                                         if int(r.get("format_retries") or 0) > 0),
        "samples_with_truncation": sum(1 for r in records
                                       if int(r.get("truncated_calls") or 0) > 0),
        "budget_exhausted_n": sum(1 for r in records
                                  if r.get("halting_reason") == "budget_exhausted"),
        "verdict_validation_failed_n": sum(
            1 for r in records if r.get("verdict_validation_failed")),
        "synthesis_status_counts": dict(Counter(
            str(r.get("synthesis_status")) for r in records)),
        "synthesis_truncated_n": sum(1 for r in records
                                     if r.get("synthesis_truncated")),
        "halting_reason_counts": dict(Counter(
            str(r.get("halting_reason")) for r in records)),
    }
    if records:
        # Collect controller/client format diagnostics when present (new runs).
        diag_n = Counter()
        client_diag_n = Counter()
        repairs_n = 0
        content_changed = 0
        inv_budget = Counter()
        syn_budget = Counter()
        for r in records:
            tr = _trace(r)
            fs = _format_summary(r, tr)
            diag_n.update(fs["format_diagnoses_controller"])
            client_diag_n.update(fs["format_diagnoses_client"])
            repairs_n += fs["controller_repairs_n"] + fs["client_repairs_n"]
            for rep in fs["client_repairs"]:
                if rep.get("content_preserved") is False:
                    content_changed += 1
            inv_budget.update(fs["investigation_max_new_tokens"])
            if fs["synthesis_max_new_tokens"] is not None:
                syn_budget[int(fs["synthesis_max_new_tokens"])] += 1
        fmt.update({
            "format_diagnoses_controller": dict(diag_n),
            "format_diagnoses_client": dict(client_diag_n),
            "repairs_n": repairs_n,
            "repair_content_changed_n": content_changed,
            "investigation_max_new_tokens_counts": dict(inv_budget),
            "synthesis_max_new_tokens_counts": dict(syn_budget),
        })
    return {
        "n": len(records),
        "accuracy": {k: acc.get(k) for k in (
            "overall_correct", "overall_correct_rate", "overall_abstain",
            "overall_invalid", "local_correct", "local_correct_rate",
            "local_abstain", "local_invalid", "both_correct",
            "edited_n", "local_detection_tp", "local_detection_fn",
            "unedited_n", "local_false_positive_fp", "local_tn",
            "iou_bbox_mean_zero_imputed", "iou_mask_mean_zero_imputed",
            "iou_bbox_hit_rate")},
        "evidence": {
            "status_counts": dict(ev_status),
            "nonpass_sessions": ev_nonpass,
            "runtime_findings_rows": ev_rows,
        },
        "format": fmt,
        "timing": {
            "elapsed_sum_s": rnd(sum(elapsed)),
            "elapsed_mean_s": rnd(statistics.mean(elapsed)) if elapsed else None,
            "elapsed_median_s": rnd(statistics.median(elapsed)) if elapsed else None,
            "investigation_sum_s": rnd(sum(inv)),
            "synthesis_sum_s": rnd(sum(syn)),
            "elapsed_per_sample": {r.get("sample_id"): rnd(r.get("elapsed_s"))
                                   for r in records},
        },
        "expert_calls": {
            "call_count_sum": sum(int(r.get("expert_calls") or 0) for r in records),
            "call_count_mean": rnd(statistics.mean(
                [int(r.get("expert_calls") or 0) for r in records])) if records else None,
            "order_counts": dict(Counter(
                "→".join(_order(r)) for r in records)),
        },
    }


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = load_json(EXP_163 / "validation_manifest.json")
    samples = manifest["samples"]
    sample_ids = [s["sample_id"] for s in samples]
    runs = load_refs(set(sample_ids))
    # Per-sample comparison rows
    by_sample = {}
    for rid, recs in runs.items():
        for r in recs:
            by_sample.setdefault(r.get("sample_id"), {})[rid] = r
    rows = []
    for s in samples:
        sid = s["sample_id"]
        refs = by_sample.get(sid, {})
        row = {
            "sample_id": sid, "category": s.get("validation_category"),
            "truth_overall": s.get("label"),
            "truth_local": s.get("local_manipulation"),
            "old": {}, "new": {},
        }
        for rid in ("A0_14161", "B0_14161", "B1_14162", "B2_14162", "B3_14162"):
            r = refs.get(rid) or {}
            tr = _trace(r) if r else {}
            ev = _evidence_summary(r, tr) if r else {}
            row["old"][rid] = {
                "verdict": r.get("verdict"),
                "local_manipulation": r.get("local_manipulation"),
                "executed_order": list(_order(r)),
                "bboxes": [list(b) for b in _bboxes(r)],
                "evidence_check_status": ev.get("status"),
                "evidence_findings_rows": len(ev.get("runtime_findings_rows") or []),
                "format_retries": r.get("format_retries"),
                "truncated_calls": r.get("truncated_calls"),
                "verdict_validation_failed": bool(r.get("verdict_validation_failed")),
                "halting_reason": r.get("halting_reason"),
                "synthesis_status": r.get("synthesis_status"),
                "elapsed_s": rnd(r.get("elapsed_s")),
            }
        for rid, label in (("A_14163", "A_repaired_serial"),
                           ("B_14163", "B_repaired_vllm_c4_pc_on")):
            r = refs.get(rid) or {}
            tr = _trace(r) if r else {}
            ev = _evidence_summary(r, tr) if r else {}
            fmt = _format_summary(r, tr) if r else {}
            row["new"][label] = {
                "verdict": r.get("verdict"),
                "local_manipulation": r.get("local_manipulation"),
                "executed_order": list(_order(r)),
                "bboxes": [list(b) for b in _bboxes(r)],
                "evidence_check": ev,
                "format": fmt,
                "timing": _timing_summary(r) if r else {},
                "report": r.get("report"),
                "synthesis": r.get("synthesis"),
            }
        rows.append(row)

    metrics = {rid: run_metrics(recs, samples) for rid, recs in runs.items()}
    # New A vs B consistency and comparisons to prior same backend
    newa = {r["sample_id"]: r for r in runs["A_14163"]}
    newb = {r["sample_id"]: r for r in runs["B_14163"]}
    a_vs_b = {
        "both_present": len(set(newa) & set(newb)),
        "verdict_equal": sum(1 for sid in newa if sid in newb
                             and newa[sid].get("verdict") == newb[sid].get("verdict")),
        "local_equal": sum(1 for sid in newa if sid in newb
                           and newa[sid].get("local_manipulation")
                           == newb[sid].get("local_manipulation")),
        "joint_equal": sum(
            1 for sid in newa if sid in newb
            and newa[sid].get("verdict") == newb[sid].get("verdict")
            and newa[sid].get("local_manipulation")
            == newb[sid].get("local_manipulation")),
        "order_equal": sum(1 for sid in newa if sid in newb
                           and _order(newa[sid]) == _order(newb[sid])),
        "bbox_equal": sum(1 for sid in newa if sid in newb
                          and _bboxes(newa[sid]) == _bboxes(newb[sid])),
    }
    ref_compare = {}
    for new_id, old_ids in (("A_14163", ["A0_14161"]),
                            ("B_14163", ["B0_14161", "B1_14162", "B2_14162",
                                         "B3_14162"])):
        new_map = {r["sample_id"]: r for r in runs[new_id]}
        ref_compare[new_id] = {}
        for oid in old_ids:
            omap = {r["sample_id"]: r for r in runs[oid]}
            common = [s for s in sample_ids if s in new_map and s in omap]
            ref_compare[new_id][oid] = {
                "n": len(common),
                "verdict_equal": sum(1 for s in common
                                     if new_map[s].get("verdict")
                                     == omap[s].get("verdict")),
                "local_equal": sum(1 for s in common
                                   if new_map[s].get("local_manipulation")
                                   == omap[s].get("local_manipulation")),
                "joint_equal": sum(
                    1 for s in common
                    if new_map[s].get("verdict") == omap[s].get("verdict")
                    and new_map[s].get("local_manipulation")
                    == omap[s].get("local_manipulation")),
                "order_equal": sum(1 for s in common
                                   if _order(new_map[s]) == _order(omap[s])),
                "bbox_equal": sum(1 for s in common
                                  if _bboxes(new_map[s]) == _bboxes(omap[s])),
                "elapsed_mean_old_s": rnd(statistics.mean(
                    [float(omap[s].get("elapsed_s") or 0) for s in common]))
                if common else None,
                "elapsed_mean_new_s": rnd(statistics.mean(
                    [float(new_map[s].get("elapsed_s") or 0) for s in common]))
                if common else None,
            }
    progress = load_json(EXP_163 / "logs/run_progress_14163.json", {}) or {}
    group_b = load_json(EXP_163 / "B_vllm_c4_pc_on/group_meta.json", {}) or {}
    payload = {
        "schema": "inference_accel_163_validation_analysis/1",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "manifest_n": len(samples),
        "runs_present": {rid: len(recs) for rid, recs in runs.items()},
        "metrics": metrics,
        "a_vs_b_consistency": a_vs_b,
        "new_vs_old": ref_compare,
        "wall_timing": {
            "progress": progress.get("stages"),
            "B_group_meta": {
                k: group_b.get(k) for k in (
                    "started_at", "finished_at", "cold_start_s",
                    "service_wall_s", "total_wall_s", "seed", "concurrency",
                    "enable_prefix_caching", "max_new_tokens_investigation",
                    "max_new_tokens_synthesis")
            } if group_b else None,
        },
        "samples": rows,
    }
    (OUT / "validation_comparison.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    with (OUT / "validation_per_sample.csv").open(
            "w", newline="", encoding="utf-8") as fh:
        fields = ["sample_id", "category", "truth_overall", "truth_local",
                  "A0_verdict", "A0_local", "B0_verdict", "B0_local",
                  "B1_verdict", "B1_local", "B2_verdict", "B2_local",
                  "B3_verdict", "B3_local",
                  "new_A_verdict", "new_A_local", "new_B_verdict",
                  "new_B_local", "new_A_evidence", "new_B_evidence",
                  "new_A_format_retries", "new_A_truncated",
                  "new_B_format_retries", "new_B_truncated",
                  "new_A_elapsed_s", "new_B_elapsed_s",
                  "new_A_synthesis", "new_B_synthesis"]
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for row in rows:
            o = row["old"]; na = row["new"]["A_repaired_serial"]
            nb = row["new"]["B_repaired_vllm_c4_pc_on"]
            w.writerow({
                "sample_id": row["sample_id"],
                "category": row["category"],
                "truth_overall": row["truth_overall"],
                "truth_local": row["truth_local"],
                **{f"{col}_verdict": o.get(HISTORICAL_RUN_KEYS[col], {}).get("verdict")
                   for col in ("A0", "B0", "B1", "B2", "B3")},
                **{f"{col}_local": o.get(HISTORICAL_RUN_KEYS[col], {}).get("local_manipulation")
                   for col in ("A0", "B0", "B1", "B2", "B3")},
                "new_A_verdict": na.get("verdict"),
                "new_A_local": na.get("local_manipulation"),
                "new_B_verdict": nb.get("verdict"),
                "new_B_local": nb.get("local_manipulation"),
                "new_A_evidence": (na.get("evidence_check") or {}).get("status"),
                "new_B_evidence": (nb.get("evidence_check") or {}).get("status"),
                "new_A_format_retries": (na.get("format") or {}).get("format_retries"),
                "new_A_truncated": (na.get("format") or {}).get("truncated_calls"),
                "new_B_format_retries": (nb.get("format") or {}).get("format_retries"),
                "new_B_truncated": (nb.get("format") or {}).get("truncated_calls"),
                "new_A_elapsed_s": (na.get("timing") or {}).get("elapsed_s"),
                "new_B_elapsed_s": (nb.get("timing") or {}).get("elapsed_s"),
                "new_A_synthesis": (na.get("format") or {}).get("synthesis_status"),
                "new_B_synthesis": (nb.get("format") or {}).get("synthesis_status"),
            })
    # Markdown report
    L = [
        "# §14.163 真实推理验证对照报告（12 张代表样本）", "",
        f"- generated_at: {payload['generated_at']}",
        f"- runs_present: {payload['runs_present']}",
        "",
        "## 1. 分轮汇总指标", "",
        "| run | n | overall正确 | local正确 | both | bbox IoU(mean/hit) | evidence非pass/行数 | format_retries | truncated | protocol_viol | verdict_val_fail | budget_exhausted | synthesis完成 | elapsed mean/sum | expert calls mean |",
        "|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---:|---:|",
    ]
    for rid in ("A0_14161", "B0_14161", "B1_14162", "B2_14162", "B3_14162",
                "A_14163", "B_14163"):
        if rid not in metrics or not metrics[rid]["n"]:
            continue
        m = metrics[rid]
        a = m["accuracy"]; e = m["evidence"]; f = m["format"]; t = m["timing"]
        syn_ok = (f["synthesis_status_counts"].get("completed", 0))
        L.append(
            f"| {rid} | {m['n']} | {a['overall_correct']}/{m['n']} | "
            f"{a['local_correct']}/{m['n']} | {a['both_correct']}/{m['n']} | "
            f"{a['iou_bbox_mean_zero_imputed']}/{a['iou_bbox_hit_rate']} | "
            f"{e['nonpass_sessions']}/{e['runtime_findings_rows']} | "
            f"{f['format_retries_sum']} | {f['truncated_calls_sum']} | "
            f"{f['protocol_violations_sum']} | {f['verdict_validation_failed_n']} | "
            f"{f['budget_exhausted_n']} | {syn_ok}/{m['n']} | "
            f"{t['elapsed_mean_s']}/{t['elapsed_sum_s']} | "
            f"{m['expert_calls']['call_count_mean']} |")
    L += ["", "## 2. 新 A/B 格式诊断/修复与预算", ""]
    for rid in ("A_14163", "B_14163"):
        if rid in metrics and metrics[rid]["n"]:
            f = metrics[rid]["format"]
            L.append(f"- {rid}: controller_diag={f.get('format_diagnoses_controller')}, "
                     f"client_diag={f.get('format_diagnoses_client')}, "
                     f"repairs={f.get('repairs_n')}, content_changed={f.get('repair_content_changed_n')}, "
                     f"inv_budget={f.get('investigation_max_new_tokens_counts')}, "
                     f"syn_budget={f.get('synthesis_max_new_tokens_counts')}")
    L += ["", "## 3. 新旧一致性", "",
          f"- 新 A vs 新 B: {a_vs_b}"]
    for nid, mp in ref_compare.items():
        for oid, vals in mp.items():
            L.append(f"- {nid} vs {oid}: {vals}")
    L += ["", "## 4. 逐样本新 A/B 与旧结果", "",
          "| sample | 类别 | 真值 | A0 | B0 | B1 | B2 | B3 | 新A | 新B | 新A evidence/格式/耗时 | 新B evidence/格式/耗时 |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for row in rows:
        o = row["old"]; na = row["new"]["A_repaired_serial"]
        nb = row["new"]["B_repaired_vllm_c4_pc_on"]
        def lab(x):
            return f"{x.get('verdict')}/{x.get('local_manipulation')}"
        L.append(
            f"| `{row['sample_id']}` | {row['category']} | "
            f"{row['truth_overall']}/{row['truth_local']} | "
            f"{lab(o.get('A0_14161', {}))} | {lab(o.get('B0_14161', {}))} | "
            f"{lab(o.get('B1_14162', {}))} | {lab(o.get('B2_14162', {}))} | "
            f"{lab(o.get('B3_14162', {}))} | {lab(na)} | {lab(nb)} | "
            f"{(na.get('evidence_check') or {}).get('status')}/"
            f"rt{(na.get('format') or {}).get('format_retries')}/"
            f"tr{(na.get('format') or {}).get('truncated_calls')}/"
            f"{(na.get('timing') or {}).get('elapsed_s')}s | "
            f"{(nb.get('evidence_check') or {}).get('status')}/"
            f"rt{(nb.get('format') or {}).get('format_retries')}/"
            f"tr{(nb.get('format') or {}).get('truncated_calls')}/"
            f"{(nb.get('timing') or {}).get('elapsed_s')}s |")
    L += ["", "## 5. 新验证异常明细与判定", ""]
    new_issue_rows = []
    for row in rows:
        for label in ("A_repaired_serial", "B_repaired_vllm_c4_pc_on"):
            info = row["new"][label]
            ev = info.get("evidence_check") or {}
            fmt = info.get("format") or {}
            if ev.get("status") != "pass" or fmt.get("budget_exhausted") or (
                    int(fmt.get("format_retries") or 0) > 0):
                new_issue_rows.append((row["sample_id"], label, ev, fmt))
    for sid, label, ev, fmt in new_issue_rows:
        L.append(f"### {label} · `{sid}`")
        L.append(f"- evidence_check: {ev.get('status')} "
                 f"(initial {ev.get('initial_findings_n')} / after "
                 f"{ev.get('after_correction_findings_n')})")
        for f in ev.get("runtime_findings_rows") or []:
            L.append(f"  - {f.get('stage')} {f.get('kind')}: {f.get('sentence')} "
                     f"— {f.get('why')}")
        L.append(f"- format: retries={fmt.get('format_retries')}, "
                 f"truncated={fmt.get('truncated_calls')}, "
                 f"diagnoses_client={fmt.get('format_diagnoses_client')}, "
                 f"repairs={fmt.get('client_repairs_n')}+{fmt.get('controller_repairs_n')}, "
                 f"verdict_validation_failed={fmt.get('verdict_validation_failed')}, "
                 f"halting_reason={fmt.get('halting_reason')}, "
                 f"synthesis={fmt.get('synthesis_status')}")
    L += ["", "## 6. 墙钟与缓存指标", ""]
    L.append(f"- progress: {payload['wall_timing']['progress']}")
    L.append(f"- B group_meta: {payload['wall_timing']['B_group_meta']}")
    gm = group_b or {}
    try:
        ms = (gm.get("server_metrics_group_start") or {}).get("metrics") or {}
        me = (gm.get("server_metrics_group_end") or {}).get("metrics") or {}
        q0 = float(ms.get("vllm:prefix_cache_queries_total", 0))
        q1 = float(me.get("vllm:prefix_cache_queries_total", 0))
        h0 = float(ms.get("vllm:prefix_cache_hits_total", 0))
        h1 = float(me.get("vllm:prefix_cache_hits_total", 0))
        if q1 > q0:
            L.append(f"- Prefix Cache hit ratio (server counters): "
                     f"{round((h1-h0)/(q1-q0),4)} ({(h1-h0):.0f}/{(q1-q0):.0f})")
    except Exception:  # noqa: BLE001
        pass
    (OUT / "validation_comparison.md").write_text(
        "\n".join(L) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(OUT),
                      "runs_present": payload["runs_present"],
                      "a_vs_b": a_vs_b}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
