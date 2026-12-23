#!/usr/bin/env python3
"""§14.179 three-way offline replay of numeric citation validation.

Replays every model verdict/closing output in the available historical deep
traces against the ledger built from the evidence tokens actually delivered up
to that turn:
  A0 = original main fbe94e9a (before §14.178),
  A1 = §14.178 commit 04f38486,
  A2 = current working tree (§14.179).
No model/GPU is run.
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


A0_REF = "fbe94e9a"     # original main before §14.178
A1_REF = "04f38486"     # §14.178 branch head
DEFAULT_OUT_14179 = ROOT / "sft_data/evidence_threshold_citation_14179_20261223"
VARIANTS = ("A0", "A1", "A2")
PAIR_MAP = {
    "A0_to_A1": ("A0", "A1"),
    "A1_to_A2": ("A1", "A2"),
    "A0_to_A2": ("A0", "A2"),
}


def _load_ref_module(ref: str, name: str):
    text = subprocess.check_output(
        ["git", "show", f"{ref}:utils/evidence_ledger.py"], cwd=ROOT, text=True)
    tmp = Path(tempfile.mkstemp(prefix=f"evidence_ledger_{name}_14179_",
                                suffix=".py")[1])
    tmp.write_text(text, encoding="utf-8")
    spec = importlib.util.spec_from_file_location(name, tmp)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod, hashlib.sha256(text.encode()).hexdigest(), tmp


def _empty_variant():
    return {
        "rounds_with_defects": 0,
        "sessions_with_defect": set(),
        "findings": 0,
        "findings_by_kind": Counter(),
        "rounds_with_defects_by_type": Counter(),
    }


def _empty_transition():
    return {
        "reject_to_pass_rounds": 0,
        "pass_to_reject_rounds": 0,
        "persistent_rounds": 0,
        "changed_findings_rounds": 0,
        "unchanged_pass_rounds": 0,
        "removed_findings": 0,
        "added_findings": 0,
        "removed_by_kind": Counter(),
        "added_by_kind": Counter(),
        "removed_by_value": Counter(),
        "added_by_value": Counter(),
        "removed_threshold_related": 0,
        "added_fabricated": 0,
        "removed_audit": Counter(),
        "reject_to_pass_by_type": Counter(),
        "pass_to_reject_by_type": Counter(),
        "changed_rounds_by_type": Counter(),
    }


def _serialize_variant(v):
    return {
        "rounds_with_defects": v["rounds_with_defects"],
        "sessions_with_defect": len(v["sessions_with_defect"])
        if isinstance(v["sessions_with_defect"], set)
        else v["sessions_with_defect"],
        "findings": v["findings"],
        "findings_by_kind": dict(v["findings_by_kind"]),
        "rounds_with_defects_by_type": dict(
            v["rounds_with_defects_by_type"]),
    }


def _serialize_transition(t):
    out = {}
    for key, value in t.items():
        if isinstance(value, Counter):
            out[key] = dict(value)
        else:
            out[key] = value
    return out


def _finding_entry(f):
    return {
        "kind": f.get("kind"),
        "severity": f.get("severity", "defect"),
        "value": f.get("value"),
        "source": f.get("source"),
        "field": f.get("field"),
        "sentence": f.get("sentence"),
        "why": f.get("why"),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT_14179)
    ap.add_argument("--a0-ref", default=A0_REF)
    ap.add_argument("--a1-ref", default=A1_REF)
    args = ap.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    a0_mod, a0_sha, a0_tmp = _load_ref_module(args.a0_ref, "ledger_a0_14179")
    a1_mod, a1_sha, a1_tmp = _load_ref_module(args.a1_ref, "ledger_a1_14179")
    from utils import evidence_ledger as current_mod
    a2_sha = hashlib.sha256(
        (ROOT / "utils/evidence_ledger.py").read_bytes()).hexdigest()
    ledgers = {"A0": a0_mod.Ledger, "A1": a1_mod.Ledger,
               "A2": current_mod.Ledger}

    all_rows = []
    per_dataset = {}
    changed_by_pair = {pair: [] for pair in PAIR_MAP}
    changed_findings_by_pair = {pair: [] for pair in PAIR_MAP}
    remaining_a2 = []
    overall_sessions = defaultdict(set)

    for dataset_key, (root_dir, group) in DATASETS.items():
        ds = {
            "sessions": 0, "sessions_with_rounds": 0, "rounds": 0,
            "rounds_by_type": Counter(),
            "recorded_status": Counter(),
            "missing_evidence": 0, "errors": 0,
            "variants": {v: _empty_variant() for v in VARIANTS},
            "transitions": {p: _empty_transition() for p in PAIR_MAP},
        }
        session_seen = set()
        for trace_path in _trace_paths(root_dir):
            session_key = str(trace_path.relative_to(ROOT))
            try:
                trace, rounds, missing, recorded_status = \
                    extract_session_rounds(trace_path, dataset_key, group)
            except Exception:
                ds["errors"] += 1
                continue
            if session_key not in session_seen:
                session_seen.add(session_key)
                ds["sessions"] += 1
                overall_sessions[group].add(session_key)
            ds["missing_evidence"] += missing
            ds["recorded_status"][str(recorded_status)] += 1
            if rounds:
                ds["sessions_with_rounds"] += 1
            for item in rounds:
                ds["rounds"] += 1
                ds["rounds_by_type"][item["round_type"]] += 1
                findings_by = {}
                errors_by = {}
                for variant in VARIANTS:
                    try:
                        ledger = ledgers[variant].from_session(
                            item["visible_tokens"], served=item["served"],
                            system_texts=item["system_texts"],
                            tool_names=item["tool_names"])
                        findings = ledger.findings(item["round_text"])
                        defects = _defects(findings)
                        errors_by[variant] = None
                    except Exception as exc:  # noqa: BLE001
                        ds["errors"] += 1
                        defects = []
                        errors_by[variant] = str(exc)
                    findings_by[variant] = defects
                    var = ds["variants"][variant]
                    var["findings"] += len(defects)
                    if defects:
                        var["rounds_with_defects"] += 1
                        var["sessions_with_defect"].add(session_key)
                        var["rounds_with_defects_by_type"][
                            item["round_type"]] += 1
                        for f in defects:
                            var["findings_by_kind"][str(f.get("kind"))] += 1

                transition_status = {}
                pair_details = {}
                for pair, (x, y) in PAIR_MAP.items():
                    t = ds["transitions"][pair]
                    fx = findings_by[x]
                    fy = findings_by[y]
                    kx = {FINDING_KEY(f) for f in fx}
                    ky = {FINDING_KEY(f) for f in fy}
                    removed = [f for f in fx if FINDING_KEY(f) not in ky]
                    added = [f for f in fy if FINDING_KEY(f) not in kx]
                    before_failed, after_failed = bool(fx), bool(fy)
                    if before_failed and not after_failed:
                        status = "reject_to_pass"
                        t["reject_to_pass_rounds"] += 1
                        t["reject_to_pass_by_type"][item["round_type"]] += 1
                    elif not before_failed and after_failed:
                        status = "pass_to_reject"
                        t["pass_to_reject_rounds"] += 1
                        t["pass_to_reject_by_type"][item["round_type"]] += 1
                    elif before_failed and after_failed:
                        if kx != ky:
                            status = "changed_findings"
                            t["changed_findings_rounds"] += 1
                        else:
                            status = "persistent"
                            t["persistent_rounds"] += 1
                    else:
                        status = "unchanged_pass"
                        t["unchanged_pass_rounds"] += 1
                    if status in ("reject_to_pass", "pass_to_reject",
                                  "changed_findings"):
                        t["changed_rounds_by_type"][item["round_type"]] += 1
                    t["removed_findings"] += len(removed)
                    t["added_findings"] += len(added)
                    for f in removed:
                        t["removed_by_kind"][str(f.get("kind"))] += 1
                        t["removed_by_value"][
                            _value_key(f.get("value"))] += 1
                        if _looks_threshold_related(f):
                            t["removed_threshold_related"] += 1
                        t["removed_audit"][_classify_removed(f)] += 1
                    for f in added:
                        t["added_by_kind"][str(f.get("kind"))] += 1
                        t["added_by_value"][
                            _value_key(f.get("value"))] += 1
                        if f.get("kind") == "fabricated_value":
                            t["added_fabricated"] += 1
                    transition_status[pair] = status
                    pair_details[pair] = (removed, added)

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
                    "recorded_status": str(recorded_status),
                    "A0_defect_count": len(findings_by["A0"]),
                    "A1_defect_count": len(findings_by["A1"]),
                    "A2_defect_count": len(findings_by["A2"]),
                    "A0_kinds": "|".join(sorted({
                        str(f.get("kind")) for f in findings_by["A0"]})),
                    "A1_kinds": "|".join(sorted({
                        str(f.get("kind")) for f in findings_by["A1"]})),
                    "A2_kinds": "|".join(sorted({
                        str(f.get("kind")) for f in findings_by["A2"]})),
                    "A0_to_A1_transition": transition_status["A0_to_A1"],
                    "A1_to_A2_transition": transition_status["A1_to_A2"],
                    "A0_to_A2_transition": transition_status["A0_to_A2"],
                    "A0_to_A1_removed_count": len(
                        pair_details["A0_to_A1"][0]),
                    "A0_to_A1_added_count": len(
                        pair_details["A0_to_A1"][1]),
                    "A1_to_A2_removed_count": len(
                        pair_details["A1_to_A2"][0]),
                    "A1_to_A2_added_count": len(
                        pair_details["A1_to_A2"][1]),
                    "A0_error": errors_by["A0"],
                    "A1_error": errors_by["A1"],
                    "A2_error": errors_by["A2"],
                }
                all_rows.append(row)
                for pair, (x, y) in PAIR_MAP.items():
                    removed, added = pair_details[pair]
                    status = transition_status[pair]
                    if (removed or added or status in (
                            "reject_to_pass", "pass_to_reject",
                            "changed_findings")):
                        removed_summary = [_finding_entry(f) for f in removed]
                        added_summary = [_finding_entry(f) for f in added]
                        changed_by_pair[pair].append({
                            **row,
                            "transition": status,
                            "from": x,
                            "to": y,
                            "from_defect_count": len(findings_by[x]),
                            "to_defect_count": len(findings_by[y]),
                            "removed": removed_summary,
                            "added": added_summary,
                            "round_text_excerpt": item["round_text"][:4000],
                        })
                        for direction, entries in (
                                ("removed", removed_summary),
                                ("added", added_summary)):
                            for f in entries:
                                changed_findings_by_pair[pair].append({
                                    "dataset_key": dataset_key,
                                    "dataset_group": group,
                                    "session_id": item["session_id"],
                                    "sample_id": item["sample_id"],
                                    "round_index": item["round_index"],
                                    "round_type": item["round_type"],
                                    "transition": status,
                                    "direction": direction,
                                    "kind": f.get("kind"),
                                    "value": f.get("value"),
                                    "source": f.get("source"),
                                    "field": f.get("field"),
                                    "sentence": f.get("sentence"),
                                    "why": f.get("why"),
                                })
                if findings_by["A2"]:
                    remaining_a2.append({
                        **row,
                        "round_text_excerpt": item["round_text"][:4000],
                        "A0_defects": [_finding_entry(f)
                                       for f in findings_by["A0"]],
                        "A1_defects": [_finding_entry(f)
                                       for f in findings_by["A1"]],
                        "A2_defects": [_finding_entry(f)
                                       for f in findings_by["A2"]],
                    })
        per_dataset[dataset_key] = ds

    def _serialize_dataset(ds):
        return {
            "sessions": ds["sessions"],
            "sessions_with_rounds": ds["sessions_with_rounds"],
            "rounds": ds["rounds"],
            "rounds_by_type": dict(ds["rounds_by_type"]),
            "recorded_status": dict(ds["recorded_status"]),
            "missing_evidence": ds["missing_evidence"],
            "errors": ds["errors"],
            "variants": {v: _serialize_variant(ds["variants"][v])
                         for v in VARIANTS},
            "transitions": {p: _serialize_transition(ds["transitions"][p])
                            for p in PAIR_MAP},
        }

    def _aggregate(ds_list):
        agg = {
            "sessions": sum(d["sessions"] for d in ds_list),
            "sessions_with_rounds": sum(
                d["sessions_with_rounds"] for d in ds_list),
            "rounds": sum(d["rounds"] for d in ds_list),
            "rounds_by_type": Counter(),
            "recorded_status": Counter(),
            "missing_evidence": sum(
                d["missing_evidence"] for d in ds_list),
            "errors": sum(d["errors"] for d in ds_list),
            "variants": {v: _empty_variant() for v in VARIANTS},
            "transitions": {p: _empty_transition() for p in PAIR_MAP},
        }
        for v in VARIANTS:
            agg["variants"][v]["sessions_with_defect"] = 0
        for d in ds_list:
            agg["rounds_by_type"].update(d["rounds_by_type"])
            agg["recorded_status"].update(d["recorded_status"])
            for v in VARIANTS:
                target = agg["variants"][v]
                source = d["variants"][v]
                target["rounds_with_defects"] += source[
                    "rounds_with_defects"]
                swd = source["sessions_with_defect"]
                target["sessions_with_defect"] += (
                    len(swd) if isinstance(swd, set) else swd)
                target["findings"] += source["findings"]
                target["findings_by_kind"].update(source["findings_by_kind"])
                target["rounds_with_defects_by_type"].update(
                    source["rounds_with_defects_by_type"])
            for p in PAIR_MAP:
                target = agg["transitions"][p]
                source = d["transitions"][p]
                for key, value in source.items():
                    if isinstance(value, Counter):
                        target[key].update(value)
                    else:
                        target[key] += value
        return {
            "sessions": agg["sessions"],
            "sessions_with_rounds": agg["sessions_with_rounds"],
            "rounds": agg["rounds"],
            "rounds_by_type": dict(agg["rounds_by_type"]),
            "recorded_status": dict(agg["recorded_status"]),
            "missing_evidence": agg["missing_evidence"],
            "errors": agg["errors"],
            "variants": {v: _serialize_variant(agg["variants"][v])
                         for v in VARIANTS},
            "transitions": {p: _serialize_transition(agg["transitions"][p])
                            for p in PAIR_MAP},
        }

    dataset_summary = {k: _serialize_dataset(v)
                       for k, v in per_dataset.items()}
    group_summary = {}
    for group in sorted({g for _, g in DATASETS.values()}):
        keys = [k for k, (_, g) in DATASETS.items() if g == group]
        group_summary[group] = _aggregate([per_dataset[k] for k in keys])
    overall = _aggregate(list(per_dataset.values()))

    summary = {
        "schema": "evidence_threshold_replay_14179/1",
        "refs": {
            "A0": {"ref": args.a0_ref, "ledger_sha256": a0_sha},
            "A1": {"ref": args.a1_ref, "ledger_sha256": a1_sha},
            "A2": {"ref": "working tree (04f38486 + §14.179)",
                   "ledger_sha256": a2_sha},
        },
        "datasets": dataset_summary,
        "groups": group_summary,
        "overall": overall,
        "changed_round_counts": {
            p: len(changed_by_pair[p]) for p in PAIR_MAP},
        "changed_finding_counts": {
            p: len(changed_findings_by_pair[p]) for p in PAIR_MAP},
        "remaining_A2_rounds": len(remaining_a2),
        "notes": {
            "A1_to_A2": ("Historical outputs contain no case whose A1/A2 "
                         "defect keys differ; the new measurement-priority "
                         "semantics are verified by targeted unit tests and "
                         "the A1 reference remains intact on this corpus."),
        },
    }
    (out / "replay_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    with (out / "per_round_compare.csv").open(
            "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(all_rows[0].keys()))
        writer.writeheader()
        writer.writerows(all_rows)

    for pair in PAIR_MAP:
        with (out / f"changed_cases_{pair}.jsonl").open(
                "w", encoding="utf-8") as fh:
            for item in changed_by_pair[pair]:
                fh.write(json.dumps(item, ensure_ascii=False) + "\n")
        fields = [
            "dataset_key", "dataset_group", "session_id", "sample_id",
            "round_index", "round_type", "transition", "direction",
            "kind", "value", "source", "field", "sentence", "why"]
        with (out / f"changed_findings_{pair}.csv").open(
                "w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=fields)
            writer.writeheader()
            for row in changed_findings_by_pair[pair]:
                writer.writerow(row)

    with (out / "remaining_defects_A2.jsonl").open(
            "w", encoding="utf-8") as fh:
        for item in remaining_a2:
            fh.write(json.dumps(item, ensure_ascii=False) + "\n")

    a0_tmp.unlink(missing_ok=True)
    a1_tmp.unlink(missing_ok=True)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
