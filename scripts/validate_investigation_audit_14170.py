#!/usr/bin/env python3
"""Offline consistency checks for §14.170 read-only audit outputs."""
from __future__ import annotations

import collections
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "sft_data/investigation_audit_14170_20261222"

SET_SPECS = {
    "D1_60": {
        "records": ROOT / "sft_data/final_validation_budget_14169_20261222/stage3_60/D1/batch*/records.json",
        "samples": ROOT / "sft_data/final_validation_budget_14169_20261222/samples_60.json",
    },
    "A_200": {
        "records": ROOT / "sft_data/inference_acceleration_14166_20261221/A/batch*/records.json",
        "samples": ROOT / "sft_data/inference_acceleration_14166_20261221/samples_200.json",
    },
    "supplement_14155": {
        "records": OUT / "supplement_14155/records_8.json",
        "samples": OUT / "supplement_14155/samples_8.json",
    },
}


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main() -> int:
    import glob
    report = {"schema": "investigation_audit_14170_validation/1", "sets": {}}
    for name, spec in SET_SPECS.items():
        rp = spec["records"]
        if isinstance(rp, Path) and "*" in str(rp):
            record_files = [Path(p) for p in sorted(glob.glob(str(rp)))]
            records = []
            for p in record_files:
                records.extend(json.load(open(p, encoding="utf-8")))
        else:
            record_files = [rp]
            records = json.load(open(rp, encoding="utf-8"))
        samples = json.load(open(spec["samples"], encoding="utf-8"))
        samples = samples["samples"] if isinstance(samples, dict) else samples
        truth_ids = {s["sample_id"] for s in samples}
        audit_by_id = {}
        with open(OUT / name / "audit_records.jsonl", encoding="utf-8") as f:
            for line in f:
                item = json.loads(line)
                audit_by_id[item["sample_id"]] = item
        traces = {}
        for r in records:
            trace_path = r["trace_path"]
            if name != "supplement_14155":
                # Original record path is relative to repository root.
                path = ROOT / trace_path if not Path(trace_path).is_absolute() else Path(trace_path)
            else:
                path = Path(trace_path)
                if not path.is_absolute():
                    path = ROOT / path
            with open(path, encoding="utf-8") as f:
                traces[r["sample_id"]] = json.load(f)
        checks = collections.Counter()
        bad_cases = collections.defaultdict(list)
        notes = 0
        recomputed_audit = 0
        pim_reliability_invented = 0
        sufficiency_unknown_missing = 0
        for r in records:
            sid = r["sample_id"]
            if sid not in truth_ids:
                checks["truth_alignment_missing"] += 1
                bad_cases["truth_alignment_missing"].append(sid)
                continue
            a = audit_by_id[sid]["audit"]
            t = traces[sid]
            events = a["investigation_events"]
            measurements = [e for e in events if e["kind"] == "expert_measurement"]
            reqs = [e for e in events if e["kind"] == "expert_request"]
            model_turns = [e for e in events if e["kind"] == "model_turn"]
            if r.get("expert_calls") is not None and len(measurements) != r.get("expert_calls"):
                checks["expert_calls_mismatch"] += 1
                bad_cases["expert_calls_mismatch"].append(sid)
            if r.get("model_turns") is not None and len(model_turns) != r.get("model_turns"):
                checks["model_turns_mismatch"] += 1
                bad_cases["model_turns_mismatch"].append(sid)
            tools = [str(m.get("tool")) for m in measurements]
            if r.get("executed_order") and tools != [str(x) for x in r["executed_order"]]:
                checks["executed_order_mismatch"] += 1
                bad_cases["executed_order_mismatch"].append(sid)
            if r.get("first_tool") and tools and tools[0] != r["first_tool"]:
                checks["first_tool_mismatch"] += 1
                bad_cases["first_tool_mismatch"].append(sid)
            fv = t.get("final_verdict") if isinstance(t.get("final_verdict"), dict) else {}
            if fv.get("verdict") != r.get("verdict"):
                checks["final_verdict_mismatch"] += 1
                bad_cases["final_verdict_mismatch"].append(sid)
            if fv.get("local_manipulation") != r.get("local_manipulation"):
                checks["final_local_mismatch"] += 1
                bad_cases["final_local_mismatch"].append(sid)
            if a.get("audit_notes"):
                notes += len(a["audit_notes"])
            conversation_text = json.dumps(t.get("conversations"), ensure_ascii=False)
            if any(k in conversation_text for k in (
                    "investigation_audit", "spatial_evidence_audit",
                    "abstention_reasons")):
                checks["audit_fields_in_conversation"] += 1
                bad_cases["audit_fields_in_conversation"].append(sid)
            if a.get("mode") != "audit_only":
                checks["audit_mode_not_read_only"] += 1
            targets = a.get("investigation_targets") or {}
            for dim in ("overall_truth", "local_editing"):
                tgt = targets.get(dim) or {}
                if tgt.get("evidence_sufficiency") != "unknown":
                    sufficiency_unknown_missing += 1
            ea = a.get("evidence_audit") or {}
            for c in ea.get("candidates") or []:
                pim = ((c.get("per_source") or {}).get("pim") or {})
                if "pim" in (c.get("sources") or []) and "reliability" in pim and pim.get("reliability") is not None:
                    pim_reliability_invented += 1
            recomputed_audit += 1
        set_report = {
            "n_records": len(records),
            "n_samples_truth": len(samples),
            "truth_alignment_missing": checks.get("truth_alignment_missing", 0),
            "record_files": [
                {"path": str(p.relative_to(ROOT) if str(p).startswith(str(ROOT)) else p),
                 "sha256": _sha(p), "bytes": p.stat().st_size}
                for p in record_files],
            "checks": dict(checks),
            "bad_cases": {k: v[:10] for k, v in bad_cases.items()},
            "audit_notes_total": notes,
            "audits_replayed": recomputed_audit,
            "audit_fields_in_conversation_n": checks.get("audit_fields_in_conversation", 0),
            "pim_reliability_invented_n": pim_reliability_invented,
            "evidence_sufficiency_unknown_missing_n": sufficiency_unknown_missing,
            "offline_audit_s_total": round(sum(
                item["offline_audit_s"] for item in audit_by_id.values()), 3),
            "audit_size_bytes_mean": round(sum(
                item["audit_size_bytes"] for item in audit_by_id.values()) / max(1, len(audit_by_id)), 1),
            "record_size_bytes_mean": round(sum(
                item["record_size_bytes"] for item in audit_by_id.values()) / max(1, len(audit_by_id)), 1),
        }
        report["sets"][name] = set_report
    out_path = OUT / "validation_checks.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2)[:2500])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
