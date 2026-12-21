#!/usr/bin/env python3
"""Extract compact per-sample H1/H2 historical behavior/assets from git objects
(read-only; no model rerun) for §14.166 five-group analysis."""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from analyze_validation_14163 import _format_summary  # noqa: E402

EXP = ROOT / "sft_data/inference_acceleration_14166_20261221"
OUT = EXP / "history"
REF = ROOT / "sft_data/base200_full_comparison_14142_20261216"


def now_iso():
    return datetime.now().isoformat(timespec="seconds")


def git_show(rev_path: str) -> bytes:
    return subprocess.check_output(["git", "show", rev_path], cwd=str(ROOT))


def extract_from_trace(trace: dict, rec: dict, group: str):
    fv = trace.get("final_verdict") or {}
    md = trace.get("metadata") or {}
    ev = fv.get("evidence_check") or {}
    findings = []
    for stage, arr in (("initial", ev.get("findings") or []),
                       ("after_correction", ev.get("after_correction") or [])):
        for f in arr or []:
            findings.append({"stage": stage, "kind": f.get("kind"),
                             "source": f.get("source"), "field": f.get("field"),
                             "value": f.get("value"),
                             "sentence": str(f.get("sentence") or "")[:300],
                             "why": str(f.get("why") or "")[:300]})
    checks = fv.get("last_check_checks") or md.get("last_check_checks") or []
    called_checks = []
    for ch in checks:
        if ch.get("called_tool") or ch.get("after_check") == "called":
            called_checks.append({"turn": ch.get("turn"), "kind": ch.get("kind"),
                                  "called_tool": ch.get("called_tool") or ch.get("called_expert"),
                                  "after_check": ch.get("after_check")})
    fs = _format_summary(rec, trace)
    calls = md.get("model_calls") or []
    input_tokens = 0
    generated_tokens = 0
    truncated = 0
    attempts = len(calls)
    saw_gen_stats = False
    for c in calls:
        ins = c.get("input_stats") or {}
        gen = c.get("generation_stats") or {}
        if gen:
            saw_gen_stats = True
        input_tokens += int(ins.get("input_tokens") or 0)
        generated_tokens += int(gen.get("generated_tokens") or 0)
        truncated += int(bool(gen.get("truncated")))
    retries_from_attempts = sum(1 for c in calls if int(c.get("attempt") or 0) > 0)
    indep = fv.get("independent_synthesis") or {}
    audit = fv.get("candidate_adoption_audit") or {}
    audit_cands = []
    for c in audit.get("candidates") or []:
        if isinstance(c, dict):
            audit_cands.append({
                "candidate_id": c.get("candidate_id"),
                "adopted_as_tampered": c.get("adopted_as_tampered"),
                "final_local_manipulation": c.get("final_local_manipulation"),
                "two_local_experts_same_region_support": c.get("two_local_experts_same_region_support"),
                "is_strong_candidate": c.get("is_strong_candidate"),
                "strong_present_final_not_tampered": c.get("strong_present_final_not_tampered"),
            })
    return {
        "group": group,
        "trace_keys": list(trace.keys()),
        "evidence_check_status": (fv.get("evidence_check") or {}).get("status")
            if group == "H1" else rec.get("evidence_check_status"),
        "evidence_check_findings": findings,
        "evidence_check_finding_kinds": sorted({f["kind"] for f in findings if f.get("kind")}),
        "last_check_checks_n": len(checks),
        "last_check_called_n": len(called_checks),
        "last_check_called_details": called_checks[:20],
        "last_check_called_tools": sorted({str(x.get("called_tool")) for x in called_checks if x.get("called_tool")}),
        "last_check_unresolved": fv.get("last_check_unresolved"),
        "format_diagnoses_client": fs.get("format_diagnoses_client"),
        "format_diagnoses_controller": fs.get("format_diagnoses_controller"),
        "controller_repairs_n": fs.get("controller_repairs_n"),
        "client_repairs_n": fs.get("client_repairs_n"),
        "repair_types": fs.get("repair_types"),
        "format_retries": (int(rec.get("format_retries")) if rec.get("format_retries") is not None
                           else retries_from_attempts),
        "truncated_calls": (int(rec.get("truncated_calls")) if rec.get("truncated_calls") is not None
                            else (truncated if saw_gen_stats else None)),
        "protocol_violations": int(rec.get("protocol_violations") or md.get("protocol_violations") or 0),
        "model_call_attempts": attempts,
        "input_tokens": input_tokens,
        "generated_tokens": generated_tokens if saw_gen_stats else None,
        "halting_reason": rec.get("halting_reason") or fv.get("policy_reason"),
        "verdict_validation_failed": bool(fv.get("verdict_validation_failed") or rec.get("verdict_validation_failed")),
        "synthesis_status": rec.get("synthesis_status") or (indep.get("status") if indep else None),
        "synthesis_independent_present": bool(indep),
        "synthesis": fv.get("synthesis"),
        "independent_synthesis": indep,
        "report": fv.get("report") or rec.get("report"),
        "reasoning": fv.get("reasoning") or rec.get("reasoning"),
        "trace_path": rec.get("trace_path"),
        "model_calls_count": len(calls),
        "candidate_adoption_audit_candidates": audit_cands,
        "two_local_same_region_support": (any(c.get("two_local_experts_same_region_support") is True for c in audit_cands)
                                          if audit_cands else None),
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    samples = json.loads((EXP / "samples_200.json").read_text(encoding="utf-8"))["samples"]
    # H1 ref per-image has trace paths; raw record files per batch from exp branch
    ref = {x["sample_id"]: x for x in json.loads((REF / "reference_14112/per_image.json").read_text(encoding="utf-8"))}
    h2_pi = {x["sample_id"]: x for x in json.loads((REF / "per_image.json").read_text(encoding="utf-8"))}
    out_h1 = {}
    out_h2 = {}
    t0 = datetime.now().isoformat(timespec="seconds")
    for i, s in enumerate(samples, 1):
        sid = s["sample_id"]
        # H1 trace
        h1 = ref[sid]
        tp = h1.get("auto_deep_trace")
        if tp and not tp.startswith("sft_data/five_dataset_200_20261208/"):
            tp = str(tp)
        trace_h1 = json.loads(git_show("exp/base200-baseline-20261208:" + tp))
        rec_h1 = {
            "sample_id": sid, "trace_path": tp,
            "synthesis_status": None,
            "evidence_check_status": None,
            "format_retries": None, "truncated_calls": None,
            "protocol_violations": None,
        }
        b1 = extract_from_trace(trace_h1, rec_h1, "H1")
        b1["trace_path"] = tp
        b1["report"] = h1.get("auto_deep_report") or b1.get("report")
        out_h1[sid] = b1
        # H2 trace
        g2 = h2_pi[sid]["groups"]["G_auto_deep"]
        tp2 = g2.get("trace_path")
        trace_h2 = json.loads(git_show("fc30a6d8:" + tp2))
        rec_h2 = {
            "sample_id": sid, "trace_path": tp2,
            "synthesis_status": g2.get("synthesis_status"),
            "evidence_check_status": g2.get("evidence_check_status"),
            "format_retries": g2.get("format_retries"),
            "truncated_calls": g2.get("truncated_calls"),
            "protocol_violations": g2.get("protocol_violations"),
            "halting_reason": g2.get("halting_reason"),
            "verdict_validation_failed": g2.get("verdict_validation_failed"),
        }
        b2 = extract_from_trace(trace_h2, rec_h2, "H2")
        b2["report"] = b2.get("report")
        out_h2[sid] = b2
        if i % 25 == 0:
            print(f"[extract] {i}/200", flush=True)
    (OUT / "H1_behavior.json").write_text(json.dumps(out_h1, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (OUT / "H2_behavior.json").write_text(json.dumps(out_h2, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    summary = {
        "schema": "inference_accel_166_history_extraction/1",
        "generated_at": now_iso(), "started_at": t0, "n": len(samples),
        "sources": {
            "H1": "sft_data/base200_full_comparison_14142_20261216/reference_14112/per_image.json + git exp/base200-baseline-20261208 traces (commit fc30a6d8 range/§14.112 branch reference; read-only; H1 traces commit branch exp/base200-baseline-20261208)",
            "H2": "sft_data/base200_full_comparison_14142_20261216/per_image.json + git fc30a6d8 traces",
        },
        "note": "Model not rerun; historical per_image statistics retained. H1 lacks independent natural_report_v3 synthesis; H1 evidence_check/format fields from old trace metadata; H1 old synthesis is legacy non-independent field and marked N/A for independent synthesis comparison.",
    }
    (OUT / "extraction_meta.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("done", OUT, flush=True)


if __name__ == "__main__":
    main()
