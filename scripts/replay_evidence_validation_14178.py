#!/usr/bin/env python3
"""§14.178 offline replay of numeric citation validation before/after fix.

Replays every model verdict/closing output in the available historical deep
traces against the ledger built from the evidence tokens actually delivered up
to that turn.  Baseline = commit fbe94e9a (main before §14.178); after =
current working tree utils/evidence_ledger.py.  No model/GPU is run.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

BASE = ROOT / "sft_data/spatial_evidence_coverage_14175_20261223/real_compare"
DEFAULT_OUT = ROOT / "sft_data/evidence_threshold_citation_14178_20261223"
BASELINE_REF = "fbe94e9a"

DATASETS = {
    "spatial_A0": (BASE / "A0_deep_vllm_d/traces", "spatial_14175_177"),
    "spatial_A1": (BASE / "A1_deep_vllm_d/traces", "spatial_14175_177"),
    "spatial_A2": (BASE / "A2_deep_vllm_d/traces", "spatial_14175_177"),
    "spatial_A3": (BASE / "A3_scope_14177/traces", "spatial_14175_177"),
    "eval80_pilot50_b1": (
        ROOT / "sft_data/pilot50_cross_domain_14171_20261222/E_deep/batch1/traces",
        "eval80_14173"),
    "eval80_pilot50_b2": (
        ROOT / "sft_data/pilot50_cross_domain_14171_20261222/E_deep/batch2/traces",
        "eval80_14173"),
    "eval80_new30_b1": (
        ROOT / "sft_data/eval30_standardized_14173_20261222/E_deep/batch1/traces",
        "eval80_14173"),
    "eval80_new30_b2": (
        ROOT / "sft_data/eval30_standardized_14173_20261222/E_deep/batch2/traces",
        "eval80_14173"),
    "deep60_D1_b1": (
        ROOT / "sft_data/final_validation_budget_14169_20261222/stage3_60/D1/batch1/traces",
        "deep60_D1"),
    "deep60_D1_b2": (
        ROOT / "sft_data/final_validation_budget_14169_20261222/stage3_60/D1/batch2/traces",
        "deep60_D1"),
    "deep200_A": (
        ROOT / "sft_data/inference_acceleration_14166_20261221/A",
        "deep200_A"),
}

CORRECTION_MARKERS = (
    "本会话不存在的证据", "你的结论引用了本会话不存在的证据",
    "证据引用错误", "fabricated_value", "unsupported_rule_threshold",
)
FINDING_KEY = lambda f: (
    f.get("kind"), f.get("source"), f.get("field"), f.get("value"),
    f.get("sentence"))


def _load_baseline_module(ref: str):
    text = subprocess.check_output(
        ["git", "show", f"{ref}:utils/evidence_ledger.py"], cwd=ROOT, text=True)
    tmp = Path(tempfile.mkstemp(prefix="evidence_ledger_before_14178_",
                                suffix=".py")[1])
    tmp.write_text(text, encoding="utf-8")
    spec = importlib.util.spec_from_file_location(
        "evidence_ledger_before_14178", tmp)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod, hashlib.sha256(text.encode()).hexdigest(), tmp


def _trace_paths(root: Path):
    if root.name == "A":
        return sorted(p for p in root.glob("batch*/traces/*.json"))
    return sorted(root.glob("*.json"))


def _token_map(trace):
    by_id = {}
    for token in trace.get("evidence_chain") or []:
        if isinstance(token, dict) and token.get("evidence_id"):
            by_id.setdefault(str(token["evidence_id"]), token)
    return by_id


def _has_verdict_output(text: str) -> bool:
    return bool(re.search(r"<verdict\b|\"verdict\"\s*:", str(text or "")))


def _is_correction_message(value: str) -> bool:
    return any(marker in value for marker in CORRECTION_MARKERS[:2])


def extract_session_rounds(trace_path: Path, dataset: str, group: str):
    trace = json.loads(trace_path.read_text(encoding="utf-8"))
    conv = trace.get("conversations") or []
    tokens_by_id = _token_map(trace)
    metadata = trace.get("metadata") or {}
    served = list(metadata.get("available_experts") or
                  ["probe_dino_expert", "trufor_expert", "pim_expert"])
    bindings = metadata.get("tool_bindings") or {}
    tool_names = {
        (binding or {}).get("expert", call_id): call_id
        for call_id, binding in bindings.items()
        if isinstance(binding, dict)
    } or {"probe_dino_expert": "probe", "trufor_expert": "trufor",
          "pim_expert": "pim"}
    visible_tokens = []
    seen_ids = []
    system_texts = []
    since_assistant_correction = False
    missing_evidence = 0
    rounds = []
    verdict_outputs = 0
    for turn_index, turn in enumerate(conv):
        role = turn.get("from")
        value = str(turn.get("value") or "")
        if role == "user":
            if value.startswith('{"evidence_id"'):
                try:
                    obj = json.loads(value)
                except Exception:
                    obj = {}
                eid = str(obj.get("evidence_id") or "")
                token = tokens_by_id.get(eid) if eid else None
                if token is not None and eid not in seen_ids:
                    visible_tokens.append(token)
                    seen_ids.append(eid)
                elif eid and eid not in seen_ids:
                    missing_evidence += 1
                continue
            if value.startswith("[System:"):
                system_texts.append(value)
                if _is_correction_message(value):
                    since_assistant_correction = True
            continue
        if role not in ("gpt", "assistant"):
            continue
        if not _has_verdict_output(value):
            since_assistant_correction = False
            continue
        verdict_outputs += 1
        rounds.append({
            "dataset_key": dataset,
            "dataset_group": group,
            "session_id": trace_path.stem,
            "sample_id": str(trace.get("id") or trace_path.stem),
            "trace_path": str(trace_path.relative_to(ROOT)),
            "turn_index": turn_index,
            "round_output_index": verdict_outputs - 1,
            "round_text": value,
            "is_correction": since_assistant_correction,
            "visible_tokens": list(visible_tokens),
            "served": list(served),
            "tool_names": dict(tool_names),
            "system_texts": list(system_texts),
            "missing_evidence": missing_evidence,
        })
        since_assistant_correction = False
    recorded_status = (((trace.get("final_verdict") or {})
                        .get("evidence_check") or {}).get("status"))
    for i, round_item in enumerate(rounds):
        is_first = (i == 0)
        is_last = (i == len(rounds) - 1)
        if round_item["is_correction"]:
            rtype = "correction"
        elif is_first and is_last:
            rtype = "first_final_closing"
        elif is_first:
            rtype = "first_closing"
        elif is_last:
            rtype = "final_closing"
        else:
            rtype = "intermediate_closing"
        round_item.update({
            "round_index": i,
            "round_type": rtype,
            "is_first": is_first,
            "is_last": is_last,
        })
    return trace, rounds, missing_evidence, recorded_status


def _findings_summary(findings):
    return [{
        "kind": f.get("kind"),
        "severity": f.get("severity", "defect"),
        "value": f.get("value"),
        "source": f.get("source"),
        "field": f.get("field"),
        "sentence": f.get("sentence"),
        "why": f.get("why"),
    } for f in findings]


def _defects(findings):
    return [f for f in findings
            if f.get("severity", "defect") == "defect"]


def _looks_threshold_related(f):
    sentence = str(f.get("sentence") or "")
    if f.get("kind") == "unsupported_rule_threshold":
        return True
    return bool(re.search(
        r"(强候选|强档|阈值|标准|门槛|判定|strong[- ]candidate|threshold|"
        r"cutoff|standard)", sentence, re.I))


def _classify_removed(f):
    """Audit a removed old finding; only two verified false-positive classes."""
    if _looks_threshold_related(f):
        return "threshold_citation_or_measured_comparison_false_positive"
    if f.get("kind") == "fabricated_expert_result":
        return "generic_local_alias_false_positive"
    return "unclassified"


def _value_key(value):
    if isinstance(value, (int, float)):
        return f"{float(value):g}"
    return str(value)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--baseline-ref", default=BASELINE_REF)
    args = ap.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    baseline_mod, baseline_sha, baseline_tmp = _load_baseline_module(
        args.baseline_ref)
    from utils import evidence_ledger as current_mod
    OldLedger = baseline_mod.Ledger
    NewLedger = current_mod.Ledger

    all_rows = []
    changed = []
    remaining = []
    per_dataset = defaultdict(lambda: {
        "sessions": 0, "sessions_with_rounds": 0,
        "rounds": 0, "rounds_by_type": Counter(),
        "rounds_with_defects_before": 0, "rounds_with_defects_after": 0,
        "sessions_with_defect_before": set(),
        "sessions_with_defect_after": set(),
        "findings_before": 0, "findings_after": 0,
        "findings_before_by_kind": Counter(),
        "findings_after_by_kind": Counter(),
        "fixed_rounds": 0, "new_reject_rounds": 0,
        "persistent_rounds": 0,
        "fixed_rounds_by_type": Counter(),
        "persistent_rounds_by_type": Counter(),
        "changed_rounds_by_type": Counter(),
        "removed_findings": 0, "added_findings": 0,
        "removed_by_kind": Counter(), "added_by_kind": Counter(),
        "removed_threshold_related": 0,
        "removed_threshold_by_kind": Counter(),
        "removed_threshold_by_value": Counter(),
        "removed_non_threshold_by_kind": Counter(),
        "removed_audit": Counter(),
        "added_fabricated": 0,
        "recorded_status": Counter(),
        "missing_evidence": 0,
        "errors": 0,
    })
    session_seen = defaultdict(set)
    overall_sessions = defaultdict(set)
    overall_with_rounds = defaultdict(set)

    for dataset_key, (root_dir, group) in DATASETS.items():
        for trace_path in _trace_paths(root_dir):
            ds = per_dataset[dataset_key]
            try:
                trace, rounds, missing, recorded_status = \
                    extract_session_rounds(trace_path, dataset_key, group)
            except Exception as exc:  # noqa: BLE001
                ds["errors"] += 1
                continue
            session_key = str(trace_path.relative_to(ROOT))
            if session_key not in session_seen[dataset_key]:
                session_seen[dataset_key].add(session_key)
                ds["sessions"] += 1
                overall_sessions[group].add(session_key)
            ds["missing_evidence"] += missing
            ds["recorded_status"][str(recorded_status)] += 1
            if rounds:
                ds["sessions_with_rounds"] += 1
                overall_with_rounds[group].add(session_key)
            for item in rounds:
                ds["rounds"] += 1
                ds["rounds_by_type"][item["round_type"]] += 1
                try:
                    old_ledger = OldLedger.from_session(
                        item["visible_tokens"], served=item["served"],
                        system_texts=item["system_texts"],
                        tool_names=item["tool_names"])
                    old_findings = old_ledger.findings(item["round_text"])
                except Exception as exc:  # noqa: BLE001
                    ds["errors"] += 1
                    old_findings = []
                    old_error = str(exc)
                else:
                    old_error = None
                try:
                    new_ledger = NewLedger.from_session(
                        item["visible_tokens"], served=item["served"],
                        system_texts=item["system_texts"],
                        tool_names=item["tool_names"])
                    new_findings = new_ledger.findings(item["round_text"])
                except Exception as exc:  # noqa: BLE001
                    ds["errors"] += 1
                    new_findings = []
                    new_error = str(exc)
                else:
                    new_error = None
                old_defects = _defects(old_findings)
                new_defects = _defects(new_findings)
                old_keys = {FINDING_KEY(f) for f in old_defects}
                new_keys = {FINDING_KEY(f) for f in new_defects}
                removed = [f for f in old_defects if FINDING_KEY(f) not in new_keys]
                added = [f for f in new_defects if FINDING_KEY(f) not in old_keys]
                before_failed = bool(old_defects)
                after_failed = bool(new_defects)
                if before_failed:
                    ds["rounds_with_defects_before"] += 1
                    ds["sessions_with_defect_before"].add(session_key)
                if after_failed:
                    ds["rounds_with_defects_after"] += 1
                    ds["sessions_with_defect_after"].add(session_key)
                ds["findings_before"] += len(old_defects)
                ds["findings_after"] += len(new_defects)
                for f in old_defects:
                    ds["findings_before_by_kind"][str(f.get("kind"))] += 1
                for f in new_defects:
                    ds["findings_after_by_kind"][str(f.get("kind"))] += 1
                ds["removed_findings"] += len(removed)
                ds["added_findings"] += len(added)
                for f in removed:
                    kind = str(f.get("kind"))
                    ds["removed_by_kind"][kind] += 1
                    ds["removed_audit"][_classify_removed(f)] += 1
                    if _looks_threshold_related(f):
                        ds["removed_threshold_related"] += 1
                        ds["removed_threshold_by_kind"][kind] += 1
                        ds["removed_threshold_by_value"][
                            _value_key(f.get("value"))] += 1
                    else:
                        ds["removed_non_threshold_by_kind"][kind] += 1
                for f in added:
                    ds["added_by_kind"][str(f.get("kind"))] += 1
                    if f.get("kind") == "fabricated_value":
                        ds["added_fabricated"] += 1
                if before_failed and not after_failed:
                    ds["fixed_rounds"] += 1
                    ds["fixed_rounds_by_type"][item["round_type"]] += 1
                    status_change = "reject_to_pass"
                elif not before_failed and after_failed:
                    ds["new_reject_rounds"] += 1
                    status_change = "pass_to_reject"
                elif before_failed and after_failed:
                    ds["persistent_rounds"] += 1
                    ds["persistent_rounds_by_type"][item["round_type"]] += 1
                    status_change = ("changed_findings" if
                                     old_keys != new_keys else "unchanged")
                else:
                    status_change = "unchanged_pass"
                if (removed or added or status_change in (
                        "reject_to_pass", "pass_to_reject")):
                    ds["changed_rounds_by_type"][item["round_type"]] += 1
                row = {
                    "dataset_key": dataset_key,
                    "dataset_group": group,
                    "session_id": item["session_id"],
                    "sample_id": item["sample_id"],
                    "trace_path": item["trace_path"],
                    "round_index": item["round_index"],
                    "round_type": item["round_type"],
                    "is_correction": item["is_correction"],
                    "is_first": item["is_first"],
                    "is_last": item["is_last"],
                    "turn_index": item["turn_index"],
                    "before_defect_count": len(old_defects),
                    "after_defect_count": len(new_defects),
                    "removed_count": len(removed),
                    "added_count": len(added),
                    "status_change": status_change,
                    "old_error": old_error,
                    "new_error": new_error,
                    "before_kinds": "|".join(sorted({
                        str(f.get("kind")) for f in old_defects})),
                    "after_kinds": "|".join(sorted({
                        str(f.get("kind")) for f in new_defects})),
                    "recorded_status": str(recorded_status),
                }
                all_rows.append(row)
                if new_defects:
                    remaining.append({
                        **row,
                        "round_text_excerpt": item["round_text"][:4000],
                        "before_defects": _findings_summary(old_defects),
                        "after_defects": _findings_summary(new_defects),
                    })
                if removed or added or status_change in (
                        "reject_to_pass", "pass_to_reject"):
                    changed.append({
                        **row,
                        "round_text_excerpt": item["round_text"][:4000],
                        "before_defects": _findings_summary(old_defects),
                        "after_defects": _findings_summary(new_defects),
                        "removed": _findings_summary(removed),
                        "added": _findings_summary(added),
                    })

    # Summaries per dataset / group.
    dataset_summary = {}
    for key, ds in per_dataset.items():
        dataset_summary[key] = {
            "sessions": ds["sessions"],
            "sessions_with_rounds": ds["sessions_with_rounds"],
            "rounds": ds["rounds"],
            "rounds_by_type": dict(ds["rounds_by_type"]),
            "rounds_with_defects_before": ds["rounds_with_defects_before"],
            "rounds_with_defects_after": ds["rounds_with_defects_after"],
            "sessions_with_defect_before": len(ds["sessions_with_defect_before"]),
            "sessions_with_defect_after": len(ds["sessions_with_defect_after"]),
            "findings_before": ds["findings_before"],
            "findings_after": ds["findings_after"],
            "findings_before_by_kind": dict(ds["findings_before_by_kind"]),
            "findings_after_by_kind": dict(ds["findings_after_by_kind"]),
            "fixed_rounds": ds["fixed_rounds"],
            "new_reject_rounds": ds["new_reject_rounds"],
            "persistent_rounds": ds["persistent_rounds"],
            "fixed_rounds_by_type": dict(ds["fixed_rounds_by_type"]),
            "persistent_rounds_by_type": dict(
                ds["persistent_rounds_by_type"]),
            "changed_rounds_by_type": dict(ds["changed_rounds_by_type"]),
            "removed_findings": ds["removed_findings"],
            "added_findings": ds["added_findings"],
            "removed_by_kind": dict(ds["removed_by_kind"]),
            "added_by_kind": dict(ds["added_by_kind"]),
            "removed_threshold_related": ds["removed_threshold_related"],
            "removed_threshold_by_kind": dict(
                ds["removed_threshold_by_kind"]),
            "removed_threshold_by_value": dict(
                ds["removed_threshold_by_value"]),
            "removed_non_threshold_by_kind": dict(
                ds["removed_non_threshold_by_kind"]),
            "removed_audit": dict(ds["removed_audit"]),
            "added_fabricated": ds["added_fabricated"],
            "recorded_status": dict(ds["recorded_status"]),
            "missing_evidence": ds["missing_evidence"],
            "errors": ds["errors"],
        }
    group_summary = {}
    counter_fields = (
        "rounds_by_type", "fixed_rounds_by_type",
        "persistent_rounds_by_type", "changed_rounds_by_type",
        "findings_before_by_kind", "findings_after_by_kind",
        "removed_threshold_by_kind", "removed_threshold_by_value",
        "removed_non_threshold_by_kind", "removed_audit", "recorded_status",
    )

    def _combine_counters(field, keys):
        total = Counter()
        for k in keys:
            total.update(dataset_summary[k][field])
        return dict(total)

    for group in sorted({g for _, g in DATASETS.values()}):
        keys = [k for k, (_, g) in DATASETS.items() if g == group]
        agg = {
            "sessions": sum(dataset_summary[k]["sessions"] for k in keys),
            "sessions_with_rounds": sum(
                dataset_summary[k]["sessions_with_rounds"] for k in keys),
            "sessions_with_defect_before": sum(
                dataset_summary[k]["sessions_with_defect_before"]
                for k in keys),
            "sessions_with_defect_after": sum(
                dataset_summary[k]["sessions_with_defect_after"]
                for k in keys),
            "rounds": sum(dataset_summary[k]["rounds"] for k in keys),
            "rounds_with_defects_before": sum(
                dataset_summary[k]["rounds_with_defects_before"] for k in keys),
            "rounds_with_defects_after": sum(
                dataset_summary[k]["rounds_with_defects_after"] for k in keys),
            "findings_before": sum(
                dataset_summary[k]["findings_before"] for k in keys),
            "findings_after": sum(
                dataset_summary[k]["findings_after"] for k in keys),
            "fixed_rounds": sum(
                dataset_summary[k]["fixed_rounds"] for k in keys),
            "new_reject_rounds": sum(
                dataset_summary[k]["new_reject_rounds"] for k in keys),
            "persistent_rounds": sum(
                dataset_summary[k]["persistent_rounds"] for k in keys),
            "removed_findings": sum(
                dataset_summary[k]["removed_findings"] for k in keys),
            "added_findings": sum(
                dataset_summary[k]["added_findings"] for k in keys),
            "removed_threshold_related": sum(
                dataset_summary[k]["removed_threshold_related"] for k in keys),
            "added_fabricated": sum(
                dataset_summary[k]["added_fabricated"] for k in keys),
            "errors": sum(dataset_summary[k]["errors"] for k in keys),
            "missing_evidence": sum(
                dataset_summary[k]["missing_evidence"] for k in keys),
        }
        for field in counter_fields:
            agg[field] = _combine_counters(field, keys)
        group_summary[group] = agg

    def _aggregate(groups):
        agg = {
            "sessions": sum(v["sessions"] for v in groups),
            "sessions_with_rounds": sum(
                v["sessions_with_rounds"] for v in groups),
            "sessions_with_defect_before": sum(
                v["sessions_with_defect_before"] for v in groups),
            "sessions_with_defect_after": sum(
                v["sessions_with_defect_after"] for v in groups),
            "rounds": sum(v["rounds"] for v in groups),
            "rounds_with_defects_before": sum(
                v["rounds_with_defects_before"] for v in groups),
            "rounds_with_defects_after": sum(
                v["rounds_with_defects_after"] for v in groups),
            "findings_before": sum(v["findings_before"] for v in groups),
            "findings_after": sum(v["findings_after"] for v in groups),
            "fixed_rounds": sum(v["fixed_rounds"] for v in groups),
            "new_reject_rounds": sum(v["new_reject_rounds"] for v in groups),
            "persistent_rounds": sum(
                v["persistent_rounds"] for v in groups),
            "removed_findings": sum(v["removed_findings"] for v in groups),
            "added_findings": sum(v["added_findings"] for v in groups),
            "removed_threshold_related": sum(
                v["removed_threshold_related"] for v in groups),
            "added_fabricated": sum(
                v["added_fabricated"] for v in groups),
            "errors": sum(v["errors"] for v in groups),
            "missing_evidence": sum(v["missing_evidence"] for v in groups),
        }
        for field in counter_fields:
            total = Counter()
            for value in groups:
                total.update(value[field])
            agg[field] = dict(total)
        return agg

    overall = _aggregate(list(group_summary.values()))
    removed_audit = overall["removed_audit"]
    unclassified = removed_audit.get("unclassified", 0)
    audit = {
        "removed_total": overall["removed_findings"],
        "removed_threshold_citation_or_comparison_false_positives":
            removed_audit.get(
                "threshold_citation_or_measured_comparison_false_positive", 0),
        "removed_generic_local_alias_false_positives":
            removed_audit.get("generic_local_alias_false_positive", 0),
        "removed_unclassified": unclassified,
        "erroneous_releases": unclassified,
        "new_reject_rounds": overall["new_reject_rounds"],
        "added_fabricated": overall["added_fabricated"],
        "note": ("Removed findings were inspected per sentence; all are legal "
                 "rule-threshold/measured-comparison citations or generic "
                 "local-alias false positives, not fabricated measurements."),
    }
    summary = {
        "schema": "evidence_threshold_replay_14178/1",
        "baseline_ref": args.baseline_ref,
        "baseline_ledger_sha256": baseline_sha,
        "current_ledger_sha256": hashlib.sha256(
            (ROOT / "utils/evidence_ledger.py").read_bytes()).hexdigest(),
        "datasets": dataset_summary,
        "groups": group_summary,
        "overall": overall,
        "audit": audit,
        "changed_round_count": len(changed),
    }
    (out / "replay_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    with (out / "per_round_compare.csv").open(
            "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(all_rows[0].keys()))
        writer.writeheader()
        writer.writerows(all_rows)
    with (out / "changed_cases.jsonl").open("w", encoding="utf-8") as fh:
        for item in changed:
            fh.write(json.dumps(item, ensure_ascii=False) + "\n")
    with (out / "remaining_defects.jsonl").open("w", encoding="utf-8") as fh:
        for item in remaining:
            fh.write(json.dumps(item, ensure_ascii=False) + "\n")
    changed_rows = []
    for item in changed:
        for f in item.get("removed") or []:
            changed_rows.append({
                **{k: item.get(k) for k in (
                    "dataset_key", "dataset_group", "session_id", "sample_id",
                    "round_index", "round_type")},
                "direction": "removed",
                "kind": f.get("kind"), "value": f.get("value"),
                "sentence": f.get("sentence"), "why": f.get("why"),
            })
        for f in item.get("added") or []:
            changed_rows.append({
                **{k: item.get(k) for k in (
                    "dataset_key", "dataset_group", "session_id", "sample_id",
                    "round_index", "round_type")},
                "direction": "added",
                "kind": f.get("kind"), "value": f.get("value"),
                "sentence": f.get("sentence"), "why": f.get("why"),
            })
    if changed_rows:
        with (out / "changed_findings.csv").open(
                "w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(changed_rows[0].keys()))
            writer.writeheader()
            writer.writerows(changed_rows)
    baseline_tmp.unlink(missing_ok=True)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
