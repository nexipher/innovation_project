#!/usr/bin/env python3
"""§14.162 truncation / format-failure audit for §14.161 (all 60 A/B/C) and repeats.

Offline audit only: reads existing records/traces and writes JSON/CSV/Markdown.
For each rejected investigation call attempt it records the stage, prompt flags,
budget, token count, finish_reason/last token, parser rejection, repetition
metrics, the recovered valid attempt and downstream LAST CHECK / final outcome.
It also audits the independent synthesis call (1024-token budget).
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

EXP = ROOT / "sft_data/inference_acceleration_14162_20261221"
BASE_14161 = ROOT / "sft_data/inference_acceleration_14161_20261220"

_CALL_RE = re.compile(r"<call_([a-zA-Z0-9_]+)>")
_VERDICT_CLOSED_RE = re.compile(r"<verdict>\s*(\{.*?\})\s*</verdict>", re.S)


def _load_records(path: Path):
    if not path.exists():
        return []
    if path.suffix == ".jsonl":
        return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    return json.loads(path.read_text(encoding="utf-8"))


def _verdict_from_raw(raw: str):
    m = _VERDICT_CLOSED_RE.search(raw or "")
    if not m:
        return None
    try:
        d = json.loads(m.group(1))
    except Exception:  # noqa: BLE001
        return {"_parse_error": True}
    return {
        "verdict": d.get("verdict"),
        "local_manipulation": d.get("local_manipulation"),
        "suspicious_regions_n": len(d.get("suspicious_regions") or []),
        "certainty": d.get("certainty"),
        "report_chars": len(str(d.get("report") or "")),
    }


def _stage_of(mc: dict) -> str:
    prompt = mc.get("prompt_text") or ""
    if mc.get("protocol_mode") == "final" or "结案输出格式" in prompt:
        return "final_verdict_rewrite"
    if "LAST CHECK" in prompt:
        return "LAST_CHECK_response"
    if int(mc.get("turn") or 0) <= 1:
        return "initial_investigation"
    return "post_tool_analysis"


def _repeat_metrics(raw: str):
    """Cheap repetition diagnostics for degenerate 2048-token loops."""
    tail = (raw or "")[-900:]
    # Repeated adjacent unit length 6..120: find the unit giving largest cover.
    best = {"unit_len": None, "repeats": 1, "cover_chars": 0, "unit": None}
    L = len(tail)
    for unit_len in range(6, 121):
        # only test suffixes aligned at end of tail
        unit = tail[-unit_len:]
        if len(unit) < unit_len:
            continue
        count = 0
        pos = L
        while pos - unit_len >= 0 and tail[pos - unit_len:pos] == unit:
            count += 1
            pos -= unit_len
            if count > 60:
                break
        cover = count * unit_len
        if count >= 2 and cover > best["cover_chars"]:
            best = {"unit_len": unit_len, "repeats": count,
                    "cover_chars": cover, "unit": unit[:80]}
    # Duplicated sentence fragments
    segs = [s.strip() for s in re.split(r"[。！？\n]", tail) if len(s.strip()) >= 8]
    counts = Counter(segs)
    dup_segs = sum(c - 1 for c in counts.values() if c > 1)
    seg_chars = sum(len(s) for s in segs) or 1
    dup_seg_chars = sum(len(s) * (c - 1) for s, c in counts.items() if c > 1)
    # Duplicated paragraphs (long reasoning loops often repeat a full paragraph)
    paras = [x.strip() for x in re.split(r"\n{2,}", raw or "") if len(x.strip()) >= 20]
    pcounts = Counter(paras)
    dup_paras = sum(c - 1 for c in pcounts.values() if c > 1)
    max_para_repeat = max(pcounts.values()) if pcounts else 1
    para_chars = sum(len(x) for x in paras) or 1
    dup_para_chars = sum(len(x) * (c - 1) for x, c in pcounts.items() if c > 1)
    periodic_repeats = best["repeats"] if best["unit_len"] else 0
    degenerate = bool(periodic_repeats >= 3 or dup_paras >= 2
                      or (dup_segs >= 4 and dup_seg_chars / seg_chars >= 0.25))
    return {
        "tail_chars": len(tail),
        "max_periodic_unit_len": best["unit_len"],
        "max_periodic_repeats": periodic_repeats,
        "max_periodic_cover_chars": best["cover_chars"],
        "max_periodic_cover_ratio": round(best["cover_chars"] / max(1, len(tail)), 4),
        "periodic_unit_preview": best["unit"],
        "duplicate_tail_segments": dup_segs,
        "tail_segment_count": len(segs),
        "duplicate_tail_segment_chars": dup_seg_chars,
        "duplicate_tail_segment_ratio": round(dup_seg_chars / seg_chars, 4),
        "paragraphs_n": len(paras),
        "duplicate_paragraphs": dup_paras,
        "max_paragraph_repeat": max_para_repeat,
        "duplicate_paragraph_ratio": round(dup_para_chars / para_chars, 4),
        "degenerate_loop_evidence": degenerate,
    }


def _common_prefix_ratio(a: str, b: str) -> float:
    n = min(len(a), len(b))
    if n == 0:
        return 0.0
    i = 0
    while i < n and a[i] == b[i]:
        i += 1
    return round(i / max(1, max(len(a), len(b))), 4)


def _classify_issue(mc: dict):
    gs = mc.get("generation_stats") or {}
    truncated = bool(gs.get("truncated"))
    no_action = not bool(mc.get("valid"))
    if truncated:
        return "truncated_limit"
    if no_action:
        return "format_only_no_truncation"
    return "ok"


def audit_record(rec: dict, run_id: str, group: str, source: str):
    trace_path = Path(rec.get("trace_path") or "")
    if not trace_path.is_absolute():
        trace_path = ROOT / trace_path
    trace = json.loads(trace_path.read_text(encoding="utf-8"))
    md = trace.get("metadata") or {}
    fv = trace.get("final_verdict") or {}
    mcs = md.get("model_calls") or []
    by_turn = defaultdict(list)
    for mc in mcs:
        by_turn[int(mc.get("turn") or 0)].append(mc)

    lc_checks = md.get("last_check_checks") or []
    lc_by_turn = defaultdict(list)
    for c in lc_checks:
        lc_by_turn[int(c.get("turn") or 0)].append(c)

    issues = []
    for turn, arr in sorted(by_turn.items()):
        arr = sorted(arr, key=lambda x: int(x.get("attempt") or 0))
        bad = [mc for mc in arr if _classify_issue(mc) != "ok"]
        if not bad:
            continue
        valid_after = [mc for mc in arr if mc.get("valid")]
        recovered = valid_after[-1] if valid_after else None
        recovered_action = None
        if recovered is not None:
            raw = recovered.get("raw_output") or ""
            calls = _CALL_RE.findall(raw)
            v = _verdict_from_raw(raw)
            if v:
                recovered_action = {"kind": "verdict", **v, "calls": calls}
            elif calls:
                recovered_action = {"kind": "call", "calls": calls,
                                    "verdict": None, "local_manipulation": None}
            else:
                recovered_action = {"kind": "other", "calls": calls}
        # Did a LAST CHECK at this controller turn reject the recovered verdict?
        checks_this_turn = []
        for c in lc_by_turn.get(turn, []):
            checks_this_turn.append({
                "kind": c.get("kind"),
                "candidate_verdict": c.get("candidate_verdict"),
                "issues": c.get("issues") or [],
                "after_check": c.get("after_check"),
                "called_tool": c.get("called_tool"),
                "action_permission": c.get("action_permission"),
            })
        first_bad = bad[0]
        first_raw = first_bad.get("raw_output") or ""
        # whether a parser-valid verdict was already present before rejection
        closed_verdict = _verdict_from_raw(first_raw)
        rep = _repeat_metrics(first_raw)
        for idx, mc in enumerate(bad):
            gs = mc.get("generation_stats") or {}
            raw = mc.get("raw_output") or ""
            issues.append({
                "schema": "inference_accel_162_truncation_issue/1",
                "run_id": run_id, "group": group, "source": source,
                "sample_id": rec.get("sample_id"),
                "dataset": rec.get("dataset"), "label": rec.get("label"),
                "trace_path": str(trace_path),
                "sample_final": {
                    "verdict": rec.get("verdict"),
                    "local_manipulation": rec.get("local_manipulation"),
                    "executed_order": rec.get("executed_order"),
                    "model_turns": rec.get("model_turns"),
                    "format_retries": rec.get("format_retries"),
                    "truncated_calls": rec.get("truncated_calls"),
                    "evidence_check_status": rec.get("evidence_check_status"),
                    "verdict_validation_failed": rec.get("verdict_validation_failed"),
                    "synthesis_status": rec.get("synthesis_status"),
                    "halting_reason": rec.get("halting_reason"),
                },
                "controller_turn": turn,
                "attempt": int(mc.get("attempt") or 0),
                "attempts_in_turn": len(arr),
                "failed_attempts_in_turn": len(bad),
                "attempt_index_among_failed": idx + 1,
                "protocol_mode": mc.get("protocol_mode"),
                "stage": _stage_of(mc),
                "issue_kind": _classify_issue(mc),
                "valid": bool(mc.get("valid")),
                "format_error": mc.get("format_error"),
                "generated_tokens": gs.get("generated_tokens"),
                "max_new_tokens": gs.get("max_new_tokens"),
                "truncated": bool(gs.get("truncated")),
                "finish_reason": gs.get("finish_reason"),
                "finish_reason_effective": (
                    gs.get("finish_reason")
                    or ("max_new_tokens_without_eos" if gs.get("truncated") else
                        ("eos_stop" if gs.get("last_token") in set(gs.get("eos") or []) else "stop"))),
                "last_token": gs.get("last_token"),
                "eos_token_ids": gs.get("eos"),
                "raw_chars": len(raw),
                "raw_sha256_prefix": (mc.get("prompt_sha256") or ""),
                "closed_verdict_present_before_rejection": bool(closed_verdict),
                "closed_verdict_before_rejection": closed_verdict,
                "calls_tagged_in_truncated_raw": _CALL_RE.findall(raw),
                "raw_output": raw,
                "raw_head": raw[:160],
                "raw_tail": raw[-220:],
                "repetition": rep if gs.get("truncated") else None,
                "recovered": {
                    "valid_after": recovered is not None,
                    "action": recovered_action,
                    "valid_attempt": int(recovered.get("attempt") or 0) if recovered else None,
                    "valid_generated_tokens": ((recovered or {}).get("generation_stats") or {}).get("generated_tokens"),
                    "valid_raw_output": ((recovered or {}).get("raw_output") or "") if recovered else None,
                    "valid_raw_head": ((recovered or {}).get("raw_output") or "")[:160] if recovered else None,
                    "common_prefix_ratio_with_first_failed": (
                        _common_prefix_ratio(first_raw, (recovered or {}).get("raw_output") or "")
                        if recovered else None),
                },
                "last_check_checks_this_turn": checks_this_turn,
                "last_check_rejected_recovered_verdict": any(
                    bool(c.get("issues")) and (c.get("after_check") in
                        ("called", "concluded_without_new_measurement"))
                    for c in checks_this_turn),
            })
    # Synthesis audit (single 1024-token call, no parser retry loop by design)
    ind = fv.get("independent_synthesis") or {}
    syn = {
        "status": ind.get("status") or rec.get("synthesis_status"),
        "max_new_tokens": ind.get("max_new_tokens"),
        "generated_tokens": ((ind.get("generation_stats") or {}).get("generated_tokens")
                             if ind.get("generation_stats") else rec.get("synthesis_generated_tokens")),
        "truncated": ind.get("truncated"),
        "finish_reason": (ind.get("generation_stats") or {}).get("finish_reason"),
        "retry_count": ind.get("retry_count"),
        "call_attempts": ind.get("call_attempts"),
        "failure_reason": ind.get("failure_reason") or rec.get("synthesis_failure_reason"),
        "skipped_reason": ind.get("skipped_reason"),
    }
    syn_bad = bool(syn["truncated"] or syn["retry_count"] or syn["status"] != "completed")
    return issues, syn if syn_bad else None, syn


def discover_runs(exp: Path, base14161: Path, include_factor=True):
    runs = []
    for grp, rels in (
        ("A_14161_serial", ["A_serial/batch1", "A_serial/batch2"]),
        ("B0_14161_vllm_c4_pc_on", ["B_vllm_c4/batch1", "B_vllm_c4/batch2"]),
        ("C0_14161_vllm_c6_pc_on", ["C_vllm_c6/batch1", "C_vllm_c6/batch2"]),
    ):
        recs = []
        for rel in rels:
            recs += _load_records(base14161 / rel / "records.json")
        runs.append({"run_id": grp, "group": grp.split("_")[0],
                     "source": "14161", "path": str(base14161), "records": recs})
    for rd in ("B1", "B2", "B3"):
        p = exp / rd
        recs = _load_records(p / "records.json")
        if recs:
            runs.append({"run_id": rd, "group": "B_vllm_c4_pc_on",
                         "source": "14162_repeat", "path": str(p), "records": recs})
    if include_factor:
        fdir = exp / "factor"
        if fdir.exists():
            for p in sorted(fdir.iterdir()):
                if p.is_dir() and (p / "records.json").exists():
                    recs = _load_records(p / "records.json")
                    if recs:
                        runs.append({"run_id": p.name,
                                     "group": p.name.split("_")[0],
                                     "source": "14162_factor",
                                     "path": str(p), "records": recs})
    return runs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", type=Path, default=EXP)
    ap.add_argument("--base-14161", type=Path, default=BASE_14161)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    exp = args.exp.resolve()
    outdir = (args.out or (exp / "analysis/truncation")).resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    manifest_n = None
    try:
        manifest_n = len(json.loads((exp / "diagnostic_manifest.json").read_text())["samples"])
    except Exception:  # noqa: BLE001
        pass

    runs = discover_runs(exp, args.base_14161.resolve())
    all_issues = []
    per_run = []
    syn_records = {}
    diag_sets = {}
    try:
        diag_sets = {s["sample_id"] for s in json.loads(
            (exp / "diagnostic_manifest.json").read_text())["samples"]}
    except Exception:  # noqa: BLE001
        pass
    for run in runs:
        run_issues = []
        run_syn_bad = []
        run_syn_all = []
        for rec in run["records"]:
            issues, syn_bad, syn = audit_record(
                rec, run["run_id"], run["group"], run["source"])
            run_issues.extend(issues)
            run_syn_all.append({"sample_id": rec.get("sample_id"), **syn})
            if syn_bad:
                run_syn_bad.append({"sample_id": rec.get("sample_id"), **syn})
        all_issues.extend(run_issues)
        # Aggregate per run (full and diagnostic subset)
        diag_issues = [x for x in run_issues if x["sample_id"] in diag_sets] if diag_sets else []
        n_diag = sum(1 for r in run["records"] if r.get("sample_id") in diag_sets) if diag_sets else 0
        per_run.append({
            "run_id": run["run_id"], "group": run["group"], "source": run["source"],
            "path": run["path"], "samples_n": len(run["records"]),
            "diag_samples_n": n_diag,
            "rejected_attempts_n": len(run_issues),
            "truncated_attempts_n": sum(1 for x in run_issues if x["truncated"]),
            "format_only_attempts_n": sum(1 for x in run_issues if not x["truncated"]),
            "truncated_samples_n": len({x["sample_id"] for x in run_issues if x["truncated"]}),
            "retry_samples_n": len({x["sample_id"] for x in run_issues}),
            "multi_retry_turns_n": len({(x["sample_id"], x["controller_turn"]) for x in run_issues
                                        if x["failed_attempts_in_turn"] > 1}),
            "diag_rejected_attempts_n": len(diag_issues),
            "diag_truncated_attempts_n": sum(1 for x in diag_issues if x["truncated"]),
            "diag_truncated_samples_n": len({x["sample_id"] for x in diag_issues if x["truncated"]}),
            "stage_counts": dict(Counter(x["stage"] for x in run_issues)),
            "finish_reason_effective_counts": dict(Counter(x["finish_reason_effective"] for x in run_issues)),
            "issue_kind_counts": dict(Counter(x["issue_kind"] for x in run_issues)),
            "finish_reason_counts": dict(Counter(str(x["finish_reason"]) for x in run_issues)),
            "max_new_tokens_counts": dict(Counter(str(x["max_new_tokens"]) for x in run_issues)),
            "rejected_tokens_sum": sum(int(x["generated_tokens"] or 0) for x in run_issues),
            "truncated_rejected_tokens_sum": sum(int(x["generated_tokens"] or 0) for x in run_issues if x["truncated"]),
            "recovered_action_kinds": dict(Counter(
                (x["recovered"].get("action") or {}).get("kind") or "none" for x in run_issues)),
            "recovered_verdict_count": sum(1 for x in run_issues
                if (x["recovered"].get("action") or {}).get("kind") == "verdict"),
            "last_check_rejected_recovered_verdict_n": sum(
                1 for x in run_issues if x["last_check_rejected_recovered_verdict"]),
            "closed_verdict_before_rejection_n": sum(
                1 for x in run_issues if x["closed_verdict_present_before_rejection"]),
            "periodic_loop_attempts_n": sum(
                1 for x in run_issues if (x.get("repetition") or {}).get("degenerate_loop_evidence")),
            "periodic_loop_samples": sorted({x["sample_id"] for x in run_issues
                if (x.get("repetition") or {}).get("degenerate_loop_evidence")}),
            "synthesis_checked_n": len(run_syn_all),
            "synthesis_bad_n": len(run_syn_bad),
            "synthesis_truncated_n": sum(1 for x in run_syn_all if x["truncated"]),
            "synthesis_finish_reason_counts": dict(Counter(str(x.get("finish_reason")) for x in run_syn_all)),
            "synthesis_status_counts": dict(Counter(str(x.get("status")) for x in run_syn_all)),
            "synthesis_bad_examples": run_syn_bad[:10],
        })
    # Synthesis across all runs dedupe by run/sample handled per run
    payload = {
        "schema": "inference_accel_162_truncation_audit/1",
        "upstream_14161": str(args.base_14161.resolve()),
        "diagnostic_manifest_n": manifest_n,
        "per_run": per_run,
        "issues": all_issues,
    }
    (outdir / "truncation_audit.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    csv_fields = [
        "run_id", "group", "sample_id", "dataset", "label",
        "controller_turn", "attempt", "attempts_in_turn", "stage",
        "issue_kind", "protocol_mode", "generated_tokens", "max_new_tokens",
        "truncated", "finish_reason", "last_token", "format_error",
        "closed_verdict_present_before_rejection",
        "calls_tagged_in_truncated_raw", "recovered_valid_after",
        "recovered_action_kind", "recovered_verdict", "recovered_local",
        "recovered_calls", "recovered_valid_tokens",
        "last_check_rejected_recovered_verdict",
        "periodic_repeats", "periodic_cover_ratio", "duplicate_tail_segments",
        "duplicate_tail_segment_ratio", "duplicate_paragraphs", "duplicate_paragraph_ratio",
        "degenerate_loop_evidence",
        "sample_final_verdict", "sample_final_local", "sample_order",
        "sample_turns", "sample_retries", "sample_truncated_calls",
        "evidence_check_status", "verdict_validation_failed", "synthesis_status",
    ]
    with (outdir / "truncation_attempts.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=csv_fields)
        w.writeheader()
        for x in all_issues:
            recov = x["recovered"].get("action") or {}
            rep = x.get("repetition") or {}
            sf = x["sample_final"]
            w.writerow({
                "run_id": x["run_id"], "group": x["group"],
                "sample_id": x["sample_id"], "dataset": x["dataset"], "label": x["label"],
                "controller_turn": x["controller_turn"], "attempt": x["attempt"],
                "attempts_in_turn": x["attempts_in_turn"], "stage": x["stage"],
                "issue_kind": x["issue_kind"], "protocol_mode": x["protocol_mode"],
                "generated_tokens": x["generated_tokens"],
                "max_new_tokens": x["max_new_tokens"], "truncated": x["truncated"],
                "finish_reason": x["finish_reason"], "last_token": x["last_token"],
                "format_error": x["format_error"],
                "closed_verdict_present_before_rejection": x["closed_verdict_present_before_rejection"],
                "calls_tagged_in_truncated_raw": "|".join(x["calls_tagged_in_truncated_raw"]),
                "recovered_valid_after": x["recovered"].get("valid_after"),
                "recovered_action_kind": recov.get("kind"),
                "recovered_verdict": recov.get("verdict"),
                "recovered_local": recov.get("local_manipulation"),
                "recovered_calls": "|".join(recov.get("calls") or []),
                "recovered_valid_tokens": x["recovered"].get("valid_generated_tokens"),
                "last_check_rejected_recovered_verdict": x["last_check_rejected_recovered_verdict"],
                "periodic_repeats": rep.get("max_periodic_repeats"),
                "periodic_cover_ratio": rep.get("max_periodic_cover_ratio"),
                "duplicate_tail_segments": rep.get("duplicate_tail_segments"),
                "duplicate_tail_segment_ratio": rep.get("duplicate_tail_segment_ratio"),
                "duplicate_paragraphs": rep.get("duplicate_paragraphs"),
                "duplicate_paragraph_ratio": rep.get("duplicate_paragraph_ratio"),
                "degenerate_loop_evidence": rep.get("degenerate_loop_evidence"),
                "sample_final_verdict": sf.get("verdict"),
                "sample_final_local": sf.get("local_manipulation"),
                "sample_order": "|".join(sf.get("executed_order") or []),
                "sample_turns": sf.get("model_turns"),
                "sample_retries": sf.get("format_retries"),
                "sample_truncated_calls": sf.get("truncated_calls"),
                "evidence_check_status": sf.get("evidence_check_status"),
                "verdict_validation_failed": sf.get("verdict_validation_failed"),
                "synthesis_status": sf.get("synthesis_status"),
            })
    # Markdown tables
    lines = ["# §14.162 截断与格式失败审计", "",
             "范围：§14.161 A/B/C 全部 60 图 + §14.162 B1–B3 重复（若已完成）及因子实验轮次（若存在）。", "",
             "## 1. 分轮汇总", "",
             "| run | group | samples | rejected attempts | truncated attempts | format-only | truncated samples | retry samples | multi-retry turns | rejected tokens | recovered verdict | LAST CHECK rejected recovered |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in per_run:
        lines.append(
            f"| {r['run_id']} | {r['group']} | {r['samples_n']} | {r['rejected_attempts_n']} | "
            f"{r['truncated_attempts_n']} | {r['format_only_attempts_n']} | "
            f"{r['truncated_samples_n']} | {r['retry_samples_n']} | {r['multi_retry_turns_n']} | "
            f"{r['rejected_tokens_sum']} | {r['recovered_verdict_count']} | "
            f"{r['last_check_rejected_recovered_verdict_n']} |")
    lines += ["", "## 2. 阶段、finish_reason、预算与 synthesis", "",
              "| run | stages | issue kinds | finish_reason | max_new_tokens | periodic-loop attempts | synthesis bad/checked | synthesis finish_reason |",
              "|---|---|---|---|---|---:|---|---|"]
    for r in per_run:
        lines.append(
            f"| {r['run_id']} | {r['stage_counts']} | {r['issue_kind_counts']} | "
            f"{r['finish_reason_counts']} | {r['max_new_tokens_counts']} | "
            f"{r['periodic_loop_attempts_n']} | {r['synthesis_bad_n']}/{r['synthesis_checked_n']} | "
            f"{r['synthesis_finish_reason_counts']} |")
    lines += ["", "## 3. 逐条问题尝试", "",
              "| run | sample_id | turn/att | stage | kind | tokens | finish_reason | format_error | recovered action | LAST CHECK after |",
              "|---|---|---|---|---|---:|---|---|---|---|"]
    for x in all_issues:
        recov = x["recovered"].get("action") or {}
        ra = recov.get("kind")
        if recov.get("verdict"):
            ra += f" {recov.get('verdict')}/{recov.get('local_manipulation')}"
        if recov.get("calls"):
            ra += " calls=" + "|".join(recov.get("calls"))
        lc = "; ".join(
            f"{c.get('issues')}→{c.get('after_check')}/{c.get('called_tool')}"
            for c in x["last_check_checks_this_turn"]) or "-"
        lines.append(
            f"| {x['run_id']} | `{x['sample_id']}` | {x['controller_turn']}/{x['attempt']} | "
            f"{x['stage']} | {x['issue_kind']} | {x['generated_tokens']}/{x['max_new_tokens']} | "
            f"{x['finish_reason']} | {str(x['format_error'])[:42]} | {ra} | {lc} |")
    # Recovered action distribution & periodic loop list
    lines += ["", "## 4. 复试行恢复动作分布", ""]
    for r in per_run:
        lines.append(f"- {r['run_id']}: {r['recovered_action_kinds']}; "
                     f"periodic loops: {len(r['periodic_loop_samples'])} samples "
                     f"{', '.join('`'+s+'`' for s in r['periodic_loop_samples'][:8])}")
    (outdir / "truncation_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"outdir": str(outdir), "runs": len(per_run),
                      "issues": len(all_issues)}, ensure_ascii=False))


if __name__ == "__main__":
    raise SystemExit(main())
