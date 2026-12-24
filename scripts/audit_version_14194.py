#!/usr/bin/env python3
"""§14.194 fixed-version audit: provenance, hotfix offline replay, 1002 replacement."""
from __future__ import annotations

import argparse
import collections
import json
import os
import subprocess
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from experts.capabilities import load_registry  # noqa: E402
from utils.evidence_ledger import Ledger as NewLedger  # noqa: E402

REGISTRY = load_registry()
EXP = ROOT / "sft_data/deep_a1_validation_fix_14191_20261224"
OUT = ROOT / "sft_data/deep_validation_review_14194_20261224"


def _git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=str(ROOT), text=True)


def load_old_ledger_class(rev: str = "7fc5e05b^"):
    src = _git("show", f"{rev}:utils/evidence_ledger.py")
    mod = types.ModuleType("old_evidence_ledger_14194")
    mod.__file__ = f"<git:{rev}:utils/evidence_ledger.py>"
    sys.modules[mod.__name__] = mod
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    return mod.Ledger


def _served_from_meta(meta: dict):
    source_to_call = {}
    for call_id, rec in (meta.get("tool_bindings") or {}).items():
        if isinstance(rec, dict) and rec.get("expert"):
            source_to_call[str(rec["expert"])] = str(call_id)
    served = [str(x) for x in (meta.get("available_experts") or [])]
    for source in list(served):
        if source not in source_to_call:
            binding = REGISTRY.binding_for_source(source)
            source_to_call[source] = binding.call_id if binding else source
    return served, {source: call for source, call in source_to_call.items()}


def _findings_for(ledger_cls, trace: dict, text: str):
    meta = trace.get("metadata") or {}
    fv = trace.get("final_verdict") or {}
    served, tool_names = _served_from_meta(meta)
    mode = meta.get("request_mode") or fv.get("request_mode") or "deep"
    ledger = ledger_cls.from_session(
        trace.get("evidence_chain") or [], served=served,
        tool_names=tool_names, strict_local_aliases=(mode == "fast"))
    return ledger.findings(text or "")


def _sig(findings):
    out = []
    for f in findings or []:
        out.append({
            "kind": f.get("kind"), "severity": f.get("severity"),
            "value": f.get("value"), "source": f.get("source"),
            "field": f.get("field"), "why": f.get("why"),
            "sentence": (f.get("sentence") or "")[:240],
        })
    return out


def _defect_sig(findings):
    return sorted((str(x.get("kind")), str(x.get("value")), str(x.get("source")),
                   str(x.get("field"))) for x in findings
                  if x.get("severity") == "defect")


def choose_closing(trace: dict):
    fv = trace.get("final_verdict") or {}
    ec = fv.get("evidence_check") or {}
    vv = fv.get("verdict_validation") or {}
    orig = ec.get("original_closing")
    final = vv.get("final_output")
    if isinstance(orig, str) and orig.strip():
        return "evidence_check.original_closing", orig
    if isinstance(final, str) and final.strip() and final.strip() != "None":
        return "verdict_validation.final_output", final
    rep = fv.get("report")
    if isinstance(rep, str) and rep.strip():
        return "final_verdict.report", rep
    return "none", ""


def inspect_trace(old_cls, new_cls, path: Path):
    trace = json.loads(path.read_text(encoding="utf-8"))
    src, text = choose_closing(trace)
    old_f = _findings_for(old_cls, trace, text)
    new_f = _findings_for(new_cls, trace, text)
    fv = trace.get("final_verdict") or {}
    ec = fv.get("evidence_check") or {}
    vv = fv.get("verdict_validation") or {}
    fs = fv.get("final_status") or {}
    item = {
        "trace_path": str(path.relative_to(ROOT)),
        "sample_id": str(trace.get("id") or "").split("_")[-1],
        "closing_source": src,
        "stored_evidence_status": ec.get("status"),
        "stored_evidence_findings": _sig(ec.get("findings") or []),
        "stored_final_validation_status": vv.get("status"),
        "stored_final_status": {
            k: fs.get(k) for k in ("validation_status", "verdict_accepted",
                                    "failure_reason", "failure_category")},
        "old_closing_defects": _sig(old_f),
        "new_closing_defects": _sig(new_f),
        "changed": _defect_sig(old_f) != _defect_sig(new_f),
        "old_matches_stored_defects": (
            _defect_sig(old_f) == _defect_sig(ec.get("findings") or [])
            if src == "evidence_check.original_closing" else None),
    }
    # also compare the post-correction final output if distinct and present
    if isinstance(vv.get("final_output"), str) and vv["final_output"].strip() and vv["final_output"].strip() != "None":
        fo = vv["final_output"]
        of = _findings_for(old_cls, trace, fo)
        nf = _findings_for(new_cls, trace, fo)
        item["final_output_changed"] = _defect_sig(of) != _defect_sig(nf)
        item["final_output_old_defects"] = _sig(of)
        item["final_output_new_defects"] = _sig(nf)
    return item


def collect_sets():
    sets = {}
    # pre-hotfix B1 pilot50: batch1 25 + batch2 pre-hotfix traces (exclude new rerun 115853, whose record replaced 1002)
    b1_pilot = []
    b1_pilot += sorted((EXP / "cross_domain80/B1_A1Fix/pilot50/batch1/traces").glob("*.json"))
    for p in sorted((EXP / "cross_domain80/B1_A1Fix/pilot50/batch2/traces").glob("*.json")):
        if "115853_1002b0012ba52394e29a" in p.name:
            continue  # post-hotfix rerun; evaluated in B1_eval30-style check separately below
        b1_pilot.append(p)
    sets["B1_pilot50_prehotfix"] = b1_pilot
    sets["B1_pilot50_hotfix_rerun1002"] = sorted((EXP / "cross_domain80/B1_A1Fix/pilot50/rerun_1002_hotfix/traces").glob("*.json"))
    sets["B1_eval30_standardized"] = sorted((EXP / "cross_domain80/B1_A1Fix/eval30_standardized").glob("batch*/traces/*.json"))
    sets["A1Fix60_prehotfix"] = sorted((EXP / "A1Fix_60").glob("**/traces/*.json"))
    sets["B0_main80"] = sorted((EXP / "cross_domain80/B0_main").glob("**/traces/*.json"))
    return sets


def audit_1002():
    b2 = EXP / "cross_domain80/B1_A1Fix/pilot50/batch2"
    recs_jsonl = [json.loads(x) for x in (b2 / "records.jsonl").read_text().splitlines() if x.strip()]
    recs_json = json.loads((b2 / "records.json").read_text())
    if isinstance(recs_json, dict):
        recs_json = recs_json.get("records", [])
    r_old = json.loads((EXP / "cross_domain80/B1_A1Fix/pilot50/archive_pre_hotfix_1002/record_old_failed_validation.json").read_text())
    old_trace = json.loads((EXP / "cross_domain80/B1_A1Fix/pilot50/archive_pre_hotfix_1002/forensic_sft_session_20261224_114022_1002b0012ba52394e29a.json").read_text())
    new_trace_path = b2 / "traces/forensic_sft_session_20261224_115853_1002b0012ba52394e29a.json"
    new_trace = json.loads(new_trace_path.read_text())
    new_rec = next(r for r in recs_jsonl if r.get("sample_id") == "1002b0012ba52394e29a")
    import importlib.util
    spec = importlib.util.spec_from_file_location("analyze_cd80_14194", ROOT / "scripts/analyze_cross_domain80_14193.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    arms = {a: mod.load_arm(a) for a in ("B0_main", "B1_A1Fix")}
    return {
        "batch2_records_jsonl_n": len(recs_jsonl),
        "batch2_records_json_n": len(recs_json),
        "batch2_unique_sample_ids_n": len({r["sample_id"] for r in recs_jsonl}),
        "old_1002_record_status": {
            "verdict": r_old.get("verdict"), "local": r_old.get("local_manipulation"),
            "evidence_check_status": r_old.get("evidence_check_status"),
            "final_status": (old_trace.get("final_verdict") or {}).get("final_status"),
        },
        "new_1002_record": {
            "trace_path": new_rec.get("trace_path"),
            "verdict": new_rec.get("verdict"), "local": new_rec.get("local_manipulation"),
            "evidence_check_status": new_rec.get("evidence_check_status"),
            "final_status": (new_trace.get("final_verdict") or {}).get("final_status"),
            "report": new_rec.get("report"),
        },
        "new_trace_exists": new_trace_path.exists(),
        "old_failed_trace_still_in_batch2_traces": (b2 / "traces/forensic_sft_session_20261224_114022_1002b0012ba52394e29a.json").exists(),
        "archive_old_trace_exists": (EXP / "cross_domain80/B1_A1Fix/pilot50/archive_pre_hotfix_1002").exists(),
        "loaded_arm_n": {a: len(v) for a, v in arms.items()},
        "loaded_1002_trace_path": {a: v["1002b0012ba52394e29a"].get("trace_path") for a, v in arms.items()},
        "summary_B1_accepted_n": json.loads((EXP / "cross_domain80/analysis/summary.json").read_text())["metrics"]["B1_A1Fix"]["primary76"]["status_counts"]["accepted"],
        "summary_B1_n": json.loads((EXP / "cross_domain80/analysis/summary.json").read_text())["metrics"]["B1_A1Fix"]["all80"]["raw_model_verdict"]["n"],
        "note": "analysis loader deduplicates records by sample_id from records.json/jsonl (25 in batch2), so old failed trace in batch2/traces is not loaded; summary uses rerun accepted trace.",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT / "analysis/version_hotfix_consistency.json"))
    args = ap.parse_args()
    old_cls = load_old_ledger_class("7fc5e05b^")
    sets = collect_sets()
    all_res = {}
    for name, paths in sets.items():
        items = [inspect_trace(old_cls, NewLedger, p) for p in paths]
        changed = [x for x in items if x["changed"]]
        changed_fo = [x for x in items if x.get("final_output_changed")]
        all_res[name] = {
            "n_traces": len(items),
            "changed_closing_n": len(changed),
            "changed_final_output_n": len(changed_fo),
            "changed_samples": changed,
            "changed_final_output_samples": changed_fo,
            "stored_evidence_status_counts": dict(collections.Counter(
                str(x["stored_evidence_status"]) for x in items)),
            "stored_evidence_finding_kinds": dict(collections.Counter(
                str(f.get("kind")) for x in items for f in x["stored_evidence_findings"])),
        }
    provenance = {
        "main_worktree": {
            "path": "/root/autodl-tmp/innovation_project_a0_14189",
            "head": _git("-C", "/root/autodl-tmp/innovation_project_a0_14189", "rev-parse", "HEAD").strip(),
            "used_for": "B0_main cross-domain80 all four batches (pilot50/eval30)",
            "source_equivalent_to": "main fbe1c65b; runtime code equals merged context baseline 546b18d2 (diff state_machine/utils/mllm = 0)",
        },
        "A1Fix60": {
            "runtime_commit": "9b9f8227",
            "note": "A1Fix_60 16 + remaining44 batch1/batch2 ran 2026-12-24T10:03:30-10:42 before hotfix2; runtime source = 9b9f8227 (later commit bb35bc9e changed only analysis/eval_metrics.py + artifacts/docs)",
        },
        "B1_pilot50": {
            "batch1": "9b9f8227 runtime (ran 11:05:09-11:20; commit a907d1c7 records artifacts, runtime diff vs 9b9f8227 only analysis utils/eval_metrics.py)",
            "batch2": "9b9f8227 runtime (ran 11:39:32-11:57; only utils/eval_metrics.py analysis diff; 1002 old failed validation due pre-hotfix ledger)",
            "1002_rerun": "7fc5e05b runtime (ran 11:58:02-12:00:17; accepted)",
        },
        "B1_eval30": {
            "batch1": "7fc5e05b runtime (ran 12:11:10-12:20)",
            "batch2": "7fc5e05b runtime (ran 12:59:04-13:11)",
            "note": "pair3/pair4 commits a332a062/e980f7e3 changed no runtime source (diff state_machine/utils/mllm against 7fc5e05b = 0)",
        },
        "original60_reference_used_in_14192_14193": {
            "label": "A0 main reference (formal main 60 reference from §14.186 A1)",
            "runtime_commit": "546b18d2 (merged into main by fbe1c65b)",
            "artifact_paths": [
                "sft_data/original_image_context_14185_20261223/A1_16",
                "sft_data/original_image_context_14185_20261223/A1_remaining44",
            ],
            "note": "view60/A0_16 and A0_remaining44 symlink to these A1_186 directories; §14.186 A0 (old main 7a353523) was 49/60 overall & 37 local and is not the §14.192 A0 reference.",
        },
        "pilot50_independent_experts": "sft_data/pilot50_cross_domain_14171_20261222 (run 2026-12-22, frozen independent A_probe/B_trufor/C_pim, reused read-only; not Agent runtime)",
        "eval30_independent_experts": "sft_data/eval30_standardized_14173_20261222 (run 2026-12-22, frozen independent A_probe/B_trufor/C_pim/CAT_net, reused read-only)",
        "hotfix_commit": "7fc5e05b",
        "branch_head_at_audit": _git("rev-parse", "HEAD").strip(),
    }
    out = {
        "schema": "version_hotfix_consistency_14194/1",
        "provenance": provenance,
        "hotfix_replay": all_res,
        "replacement_1002": audit_1002(),
        "conclusion": {
            "changed_samples": sorted({x["sample_id"] for k, v in all_res.items() for x in v["changed_samples"]}),
            "other_changed_samples_needing_rerun": [
                x for k, v in all_res.items() if k != "B1_pilot50_hotfix_rerun1002"
                for x in v["changed_samples"] if x["sample_id"] != "1002b0012ba52394e29a"
            ],
        },
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "sets": {k: {"n": v["n_traces"], "changed_closing": v["changed_closing_n"],
                     "changed_final_output": v["changed_final_output_n"],
                     "changed_ids": [x["sample_id"] for x in v["changed_samples"]]}
                 for k, v in all_res.items()},
        "1002": {k: out["replacement_1002"][k] for k in ["batch2_unique_sample_ids_n", "loaded_arm_n", "summary_B1_accepted_n", "summary_B1_n", "old_failed_trace_still_in_batch2_traces"]},
        "other_changed": out["conclusion"]["other_changed_samples_needing_rerun"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
