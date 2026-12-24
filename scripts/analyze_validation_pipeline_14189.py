#!/usr/bin/env python3
"""§14.189 real 16-image A0 vs A1 analysis (CPU-only offline).

Reads A0 (main fbe1c65b) / A1 (§14.188+§14.189 branch) records, traces,
perf/gpu logs and writes per-image comparison, closing/validation behaviour,
state consistency, synthesis and cost summaries.  Never modifies traces.
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import json
import math
import re
import statistics
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from eval200_14142_common import mask_data, regions_iou  # noqa: E402
from experts.capabilities import load_registry  # noqa: E402
from state_machine.controller import (  # noqa: E402
    _latest_candidate_regions,
    _same_region_citation_findings,
    _structured_region_citation_findings,
)
from state_machine.investigation_state import (  # noqa: E402
    InvestigationTracker,
    derive_tool_views,
)
from state_machine.validation_pipeline import (  # noqa: E402
    evaluate_objective_facts,
    validate_measurement_state,
)
from utils.eval_metrics import (  # noqa: E402
    dual_metrics_from_records,
    project_prediction,
)
from utils.evidence_ledger import Ledger  # noqa: E402
from utils.parser import Parser  # noqa: E402

REGISTRY = load_registry()
DEFAULT_EXP = ROOT / "sft_data/validation_pipeline_14189_20261223"
REAL_REL = "real_compare"
SAMPLE_MANIFEST = ROOT / "sft_data/original_image_context_14185_20261223/manifests/samples_16_original.json"

FEEDBACK_MARKERS = (
    "LAST CHECK", "客观事实校验", "最终裁决一致性校验", "结案前检查",
    "证据覆盖检查", "证据引用错误", "你的结论引用了", "快判 Real 复核",
    "请按最新工具状态重写", "同一份结案", "请重新选择：",
    "请只使用已执行的专家返回过的数值", "本轮只重写正式裁决",
)

_HINT_PREFIXES = (
    "[System: 本会话状态", "[System: 局部证据复核提示",
    "[System: 深判局部证据提示", "[System: 快判局部证据提示",
    "[System: 复核后候选核对提示", "[System: 结案输出格式",
)


def _load_json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def _write_csv(path: Path, rows: List[dict], keys=None):
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    if keys is None:
        keys = []
        for row in rows:
            for key in row:
                if key not in keys:
                    keys.append(key)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({
                k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list))
                    else v) for k, v in row.items() if k in keys})


def _mean(xs):
    vals = [float(x) for x in xs if isinstance(x, (int, float))
            and not (isinstance(x, float) and math.isnan(x))]
    return round(sum(vals) / len(vals), 4) if vals else None


def _sum(xs):
    vals = [float(x) for x in xs if isinstance(x, (int, float))]
    return round(sum(vals), 4) if vals else 0


def _rate(n, d):
    return round(n / d, 4) if d else None


def _served_from_meta(meta: dict):
    source_to_call = {}
    for call_id, record in (meta.get("tool_bindings") or {}).items():
        if isinstance(record, dict) and record.get("expert"):
            source_to_call[str(record["expert"])] = str(call_id)
    served = [str(s) for s in (meta.get("available_experts") or [])]
    for source in list(served):
        if source not in source_to_call:
            binding = REGISTRY.binding_for_source(source)
            source_to_call[source] = binding.call_id if binding else source
    return served, source_to_call


def _build_final_snapshot(trace: dict):
    meta = trace.get("metadata") or {}
    served, source_to_call = _served_from_meta(meta)
    served_map = {
        call: source for source, call in source_to_call.items()
        if REGISTRY.binding(call) is not None}
    tracker = InvestigationTracker(REGISTRY, served_map, turn=0)
    for token in trace.get("evidence_chain") or []:
        if not isinstance(token, dict):
            continue
        source = token.get("source")
        if not source:
            continue
        binding = (REGISTRY.binding(str(token.get("call_id") or ""))
                   or REGISTRY.binding_for_source(str(source)))
        if binding is None:
            continue
        try:
            if str(token.get("status") or "measured") == "failed":
                tracker.record_failure(
                    binding.call_id,
                    reason=str(token.get("reason") or token.get("error") or "failed"),
                    expert=str(source))
            else:
                tracker.record_measurement(
                    binding.call_id,
                    evidence_id=str(token.get("evidence_id") or ""),
                    expert=str(source), token=token)
        except Exception:  # noqa: BLE001
            pass
    return tracker.snapshot(
        turn=int(meta.get("model_turn_count") or 0),
        evidence_chain=trace.get("evidence_chain") or [],
        include_history=False)


def _visible_analysis(trace: dict):
    tokens_by_id = {
        str(t.get("evidence_id")): t
        for t in trace.get("evidence_chain") or []
        if isinstance(t, dict) and t.get("evidence_id")}
    visible = []
    seen = set()
    feedbacks = []
    formal_outputs = []
    first_verdict = None
    expecting_response = False
    feedback_response_turns = 0
    last_feedback_kind = None
    for turn_index, msg in enumerate(trace.get("conversations") or []):
        if not isinstance(msg, dict):
            continue
        role = msg.get("from")
        value = str(msg.get("value") or "")
        if role == "user":
            stripped = value.lstrip()
            if stripped.startswith("{"):
                try:
                    pack = json.loads(stripped)
                except Exception:  # noqa: BLE001
                    pack = None
                if isinstance(pack, dict) and pack.get("evidence_id"):
                    eid = str(pack.get("evidence_id"))
                    if eid not in seen:
                        seen.add(eid)
                        visible.append(tokens_by_id.get(eid) or pack)
                        if eid not in tokens_by_id:
                            tokens_by_id[eid] = pack
                    continue
            if value.startswith("[System:"):
                is_hint = any(value.startswith(p) for p in _HINT_PREFIXES)
                if not is_hint and any(m in value for m in FEEDBACK_MARKERS):
                    kinds = []
                    if "最终裁决一致性校验" in value:
                        kinds.append("label_conflict")
                    if "客观事实校验" in value:
                        kinds.append("objective_facts")
                    if ("LAST CHECK" in value or "结案前检查" in value
                            or "证据覆盖检查" in value):
                        kinds.append("last_check")
                    if ("你的结论引用了" in value
                            or "证据引用错误" in value):
                        kinds.append("evidence_correction")
                    if not kinds:
                        kinds.append("other_feedback")
                    if ("同一份结案" in value or "合并，只发送一次" in value
                            or ("LAST CHECK" in value and "客观事实校验" in value)
                            or "其他结案问题" in value):
                        kinds.append("merged")
                    ev_key = tuple(sorted(seen))
                    feedbacks.append({
                        "turn_index": turn_index,
                        "kinds": kinds,
                        "merged": "merged" in kinds,
                        "text": value,
                        "evidence_count": len(seen),
                        "evidence_key_hash": hashlib.sha256(
                            json.dumps(list(ev_key)).encode()).hexdigest()[:16],
                        "text_sha16": hashlib.sha256(
                            value.encode("utf-8")).hexdigest()[:16],
                    })
                    expecting_response = True
                    last_feedback_kind = kinds
            continue
        if role not in ("gpt", "assistant"):
            continue
        if expecting_response:
            feedback_response_turns += 1
            expecting_response = False
        if "<verdict" not in value and '"verdict"' not in value:
            continue
        parsed = Parser.parse_verdict(value)
        if not isinstance(parsed, dict) or not parsed.get("verdict"):
            continue
        sources = [
            str(t.get("source") or t.get("expert") or "")
            for t in visible if isinstance(t, dict)]
        local_measured = any(("trufor" in s.lower() or "pim" in s.lower())
                             for s in sources)
        probe_measured = any("probe" in s.lower() for s in sources)
        entry = {
            "turn_index": turn_index,
            "verdict": parsed.get("verdict"),
            "local_manipulation": parsed.get("local_manipulation"),
            "report": parsed.get("report") or "",
            "raw_output": value,
            "visible_evidence_count": len(visible),
            "local_measured_before": local_measured,
            "probe_measured_before": probe_measured,
            "probe_only_before": bool(probe_measured and not local_measured),
            "after_feedback": bool(last_feedback_kind),
        }
        formal_outputs.append(entry)
        if first_verdict is None:
            first_verdict = entry
        last_feedback_kind = None
    # Feedback repetition metrics (same evidence state and same kind signature).
    by_ev = collections.Counter(f["evidence_key_hash"] for f in feedbacks)
    repeated_any = sum(max(0, n - 1) for n in by_ev.values())
    by_sig = collections.Counter(
        (f["evidence_key_hash"], tuple(sorted(set(f["kinds"]))))
        for f in feedbacks)
    repeated_same_kind = sum(
        max(0, n - 1) for n in by_sig.values())
    return {
        "feedbacks": feedbacks,
        "formal_outputs": formal_outputs,
        "first_verdict": first_verdict,
        "feedback_response_turns": feedback_response_turns,
        "repeated_feedback_same_evidence": repeated_any,
        "repeated_feedback_same_evidence_kind": repeated_same_kind,
        "visible_token_count": len(seen),
    }


def _adopted_output(trace: dict, visible_analysis: dict):
    fv = trace.get("final_verdict") or {}
    stored_report = str(fv.get("report") or "")
    stored_label = fv.get("verdict")
    stored_local = fv.get("local_manipulation")
    pipeline = fv.get("validation_pipeline") if isinstance(
        fv.get("validation_pipeline"), dict) else {}
    candidates = ((pipeline.get("candidates") or {}).get("candidates")
                  if isinstance(pipeline.get("candidates"), dict) else [])
    for cand in reversed(candidates or []):
        if isinstance(cand, dict) and cand.get("adopted"):
            raw = str(cand.get("raw_output") or "")
            parsed = Parser.parse_verdict(raw) or {}
            return raw, parsed, f"candidate:{cand.get('candidate_id')}"
    # If validation failed and no candidate is marked adopted, the stored
    # final verdict is the prior model output.  Locate the formal output that
    # matches the stored report/labels without confusing it with a rejected
    # extra correction.
    outputs = visible_analysis.get("formal_outputs") or []
    for out in reversed(outputs):
        parsed = Parser.parse_verdict(out["raw_output"]) or {}
        report = str(parsed.get("report") or "")
        if report == stored_report and (
                parsed.get("verdict") == stored_label
                and parsed.get("local_manipulation") == stored_local):
            return out["raw_output"], parsed, "matched_stored_final_output"
    ek = fv.get("evidence_check") if isinstance(fv.get("evidence_check"), dict) else {}
    if isinstance(ek.get("corrected_output"), str) and (
            ek.get("adopted") is True
            or ek.get("status") == "pass_after_correction"):
        raw = ek["corrected_output"]
        return raw, Parser.parse_verdict(raw) or {}, "evidence_correction"
    if outputs:
        raw = outputs[-1]["raw_output"]
        return raw, Parser.parse_verdict(raw) or {}, "last_formal_output"
    return "", {}, "none"


def _offline_objective(trace: dict, raw_output: str, parsed: dict):
    chain = trace.get("evidence_chain") or []
    meta = trace.get("metadata") or {}
    served, source_to_call = _served_from_meta(meta)
    tool_names = {source: call for source, call in source_to_call.items()}
    snapshot = _build_final_snapshot(trace)
    system_texts = [
        str(m.get("value") or "") for m in trace.get("conversations") or []
        if isinstance(m, dict) and m.get("from") == "user"
        and str(m.get("value") or "").startswith("[System:")]
    ledger = Ledger.from_session(
        chain, served=served, system_texts=system_texts,
        tool_names=tool_names,
        strict_local_aliases=(meta.get("request_mode") == "fast"))
    ledger_findings = ledger.findings(raw_output)
    region_candidates = _latest_candidate_regions(chain)
    region_findings = _same_region_citation_findings(
        raw_output, region_candidates)
    structured = _structured_region_citation_findings(
        raw_output, parsed, region_candidates, chain)
    result = evaluate_objective_facts(
        raw_output, parsed, snapshot, chain,
        capabilities=REGISTRY, tool_names=tool_names,
        served_sources=served, request_mode=meta.get("request_mode") or "deep",
        has_local_capability=any(
            REGISTRY.binding_for_source(s) is not None
            and REGISTRY.binding_for_source(s).capability == "local_manipulation"
            for s in served),
        ledger=ledger, ledger_findings=ledger_findings,
        region_findings=region_findings,
        structured_region_findings=structured)
    return result, snapshot, ledger


def _objective_measure(trace: dict, raw_output: str, parsed: dict):
    report_text = str(parsed.get("report") or "")
    result, snapshot, _ledger = _offline_objective(
        trace, raw_output, parsed)
    # Report-field-only measurement contradiction count.
    report_checks = validate_measurement_state(
        report_text, parsed, snapshot, capabilities=REGISTRY,
        tool_names={source: call for source, call in
                    _served_from_meta(trace.get("metadata") or {})[1].items()},
        served_sources=_served_from_meta(trace.get("metadata") or {})[0],
        request_mode=(trace.get("metadata") or {}).get("request_mode") or "deep")
    return result, report_checks


def _synthesis_info(trace: dict, rec: dict):
    fv = trace.get("final_verdict") or {}
    ind = fv.get("independent_synthesis") if isinstance(
        fv.get("independent_synthesis"), dict) else {}
    record_status = rec.get("synthesis_status") or ind.get("status")
    frozen = ind.get("frozen_fields") if isinstance(
        ind.get("frozen_fields"), dict) else {}
    consistent = None
    if frozen:
        consistent = bool(
            frozen.get("verdict") == fv.get("verdict")
            and frozen.get("local_manipulation") == fv.get("local_manipulation"))
    return {
        "status": record_status,
        "failure_reason": rec.get("synthesis_failure_reason") or ind.get(
            "failure_reason") or ind.get("skipped_reason"),
        "frozen_fields_preserved": ind.get("frozen_fields_preserved"),
        "evidence_chain_preserved": ind.get("evidence_chain_preserved"),
        "consistent_with_final_verdict": consistent,
        "check_status": (fv.get("synthesis_check") or {}).get("status"),
        "synthesis_present": bool(fv.get("synthesis")),
    }


def _cost_info(out_dir: Path, rec: dict):
    perf_calls = []
    p = out_dir / "perf_calls.jsonl"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                ev = json.loads(line)
            except Exception:  # noqa: BLE001
                continue
            if (ev.get("schema") == "perf_call_14156/1"
                    and ev.get("session_id") == rec.get("sample_id")):
                perf_calls.append(ev)
    inv = [e for e in perf_calls if e.get("kind") == "investigation"]
    syn = [e for e in perf_calls if e.get("kind") == "synthesis"]
    all_e = perf_calls
    def tokens(events):
        prompt = sum(int(e.get("vllm_prompt_tokens") or e.get("input_tokens") or 0)
                     for e in events)
        gen = sum(int(e.get("generated_tokens") or 0) for e in events)
        cached = sum(int(e.get("vllm_cached_prompt_tokens") or 0)
                     for e in events)
        image = sum(int(e.get("image_tokens") or 0) for e in events)
        return {
            "calls": len(events),
            "prompt_tokens": prompt,
            "cached_prompt_tokens": cached,
            "generated_tokens": gen,
            "image_tokens": image,
            "format_retries": sum(1 for e in events
                                  if int(e.get("attempt") or 0) > 0),
            "truncated_calls": sum(1 for e in events if e.get("truncated")),
        }
    inv_t = tokens(inv)
    syn_t = tokens(syn)
    all_t = tokens(all_e)
    return {
        "expert_calls": rec.get("expert_call_count", rec.get("expert_calls")),
        "model_turns": rec.get("model_turn_count", rec.get("model_turns")),
        "model_call_attempts_record": rec.get("model_call_attempts"),
        "records_format_retries": rec.get("format_retries"),
        "records_truncated_calls": rec.get("truncated_calls"),
        "investigation_perf_calls": inv_t["calls"],
        "synthesis_perf_calls": syn_t["calls"],
        "all_perf_calls": all_t["calls"],
        "investigation_prompt_tokens": inv_t["prompt_tokens"],
        "investigation_cached_prompt_tokens": inv_t["cached_prompt_tokens"],
        "investigation_image_tokens": inv_t["image_tokens"],
        "investigation_generated_tokens": inv_t["generated_tokens"],
        "investigation_format_retries": inv_t["format_retries"],
        "investigation_truncated_calls": inv_t["truncated_calls"],
        "synthesis_prompt_tokens": syn_t["prompt_tokens"],
        "synthesis_generated_tokens": syn_t["generated_tokens"],
        "all_prompt_tokens": all_t["prompt_tokens"],
        "all_cached_prompt_tokens": all_t["cached_prompt_tokens"],
        "all_generated_tokens": all_t["generated_tokens"],
        "input_tokens_record": rec.get("input_tokens"),
        "generated_tokens_record": rec.get("generated_tokens"),
        "elapsed_s": rec.get("elapsed_s"),
        "investigation_elapsed_s": rec.get("investigation_elapsed_s"),
        "synthesis_elapsed_s": rec.get("synthesis_elapsed_s"),
        "peak_vram_gb": rec.get("peak_vram_gb"),
    }


def _detection_metrics(records: List[dict], sample_map: dict):
    n = len(records)
    overall_correct = overall_abstain = overall_wrong = 0
    real_fp = real_abstain = real_correct = 0
    local_correct = tp = fp = fn = unc = 0
    both_correct = 0
    edited_n = unedited_n = 0
    loc_bbox_iou = []
    loc_mask_iou = []
    for rec in records:
        sample = sample_map[rec["sample_id"]]
        truth_o = sample["label"]
        truth_l = sample["local_manipulation"]
        po = rec.get("verdict")
        pl = rec.get("local_manipulation")
        if po == truth_o:
            overall_correct += 1
        if po == "Uncertain":
            overall_abstain += 1
        elif po != truth_o:
            overall_wrong += 1
        if truth_o == "Real":
            if po == "Fake":
                real_fp += 1
            elif po == "Uncertain":
                real_abstain += 1
            elif po == "Real":
                real_correct += 1
        if pl == truth_l:
            local_correct += 1
        edited = truth_l == "Tampered"
        if edited:
            edited_n += 1
            if pl == "Tampered":
                tp += 1
            else:
                fn += 1
        else:
            unedited_n += 1
            if pl == "Tampered":
                fp += 1
        if pl == "Uncertain":
            unc += 1
        if po == truth_o and pl == truth_l:
            both_correct += 1
        if edited:
            mask = mask_data(sample)
            loc = regions_iou(rec.get("suspicious_regions") or [], mask)
            if isinstance(loc.get("iou_bbox"), (int, float)):
                loc_bbox_iou.append(float(loc["iou_bbox"]))
            if isinstance(loc.get("iou_mask"), (int, float)):
                loc_mask_iou.append(float(loc["iou_mask"]))
    precision = _rate(tp, tp + fp)
    recall = _rate(tp, tp + fn)
    f1 = (round(2 * precision * recall / (precision + recall), 4)
          if precision and recall else 0.0)
    return {
        "n": n,
        "overall_correct": overall_correct,
        "overall_accuracy": _rate(overall_correct, n),
        "overall_error": overall_wrong,
        "overall_abstain": overall_abstain,
        "overall_abstain_rate": _rate(overall_abstain, n),
        "real_n": sum(1 for r in records if sample_map[r["sample_id"]]["label"] == "Real"),
        "real_correct": real_correct,
        "real_fp": real_fp,
        "real_abstain": real_abstain,
        "local_correct": local_correct,
        "local_accuracy": _rate(local_correct, n),
        "local_tp": tp,
        "local_fp": fp,
        "local_fn": fn,
        "local_uncertain": unc,
        "edited_n": edited_n,
        "unedited_n": unedited_n,
        "local_precision": precision,
        "local_recall": recall,
        "local_f1": f1,
        "loc_hit_n": sum(1 for x in loc_bbox_iou if x >= 0.5),
        "loc_bbox_iou_mean": _mean(loc_bbox_iou),
        "loc_mask_iou_mean": _mean(loc_mask_iou),
        "both_correct": both_correct,
    }


def _dual_detection_metrics(records: List[dict], sample_map: dict):
    """§14.191 raw model-verdict vs formally-valid metrics."""
    def trace_loader(rec):
        tp = rec.get("trace_path")
        if not tp:
            return {}
        path = Path(tp)
        if not path.is_absolute():
            path = ROOT / path
        return _load_json(path, {}) or {}

    def iou_fn(regions, sample):
        mask = mask_data(sample)
        return regions_iou(regions or [], mask) if mask else {}

    return dual_metrics_from_records(
        records, sample_map, trace_loader=trace_loader,
        iou_calculator=iou_fn)


def _state_metrics(trace: dict, visible_analysis: dict, offline_obj: dict,
                   report_checks: list, rec: dict):
    meta = trace.get("metadata") or {}
    chain = trace.get("evidence_chain") or []
    served, source_to_call = _served_from_meta(meta)
    state = meta.get("investigation_state") if isinstance(
        meta.get("investigation_state"), dict) else {}
    views = derive_tool_views(state) if state else {}
    measured_sources = set()
    failed_sources = set()
    for token in chain:
        if not isinstance(token, dict) or not token.get("source"):
            continue
        src = str(token["source"])
        if str(token.get("status") or "measured") == "failed":
            failed_sources.add(src)
        else:
            measured_sources.add(src)
    # Derive actual status by dimension from evidence + metadata tools.
    dim_actual = {}
    status_correct = 0
    status_total = 0
    confusion = collections.Counter()
    for dim, capability in (("global", "whole_image_origin"),
                            ("local", "local_manipulation")):
        dim_served = [
            s for s in served
            if REGISTRY.binding_for_source(s) is not None
            and REGISTRY.binding_for_source(s).capability == capability]
        measured_dim = [s for s in dim_served if s in measured_sources]
        failed_dim = [s for s in dim_served if s in failed_sources
                      and s not in measured_sources]
        if measured_dim:
            expected = "Measured"
        elif dim_served and len(failed_dim) == len(dim_served):
            expected = "Unavailable"
        else:
            expected = "Unmeasured"
        actual = ((state.get(f"{dim}_investigation") or {}).get("status")
                  if state else None)
        if actual is None:
            actual = ("Measured" if measured_dim else
                      "Unavailable" if dim_served and len(failed_dim) == len(dim_served)
                      else "Unmeasured")
        dim_actual[dim] = {
            "expected_from_evidence": expected,
            "tracked_status": actual,
            "match": actual == expected,
            "served": dim_served,
            "measured": measured_dim,
            "failed": failed_dim,
        }
        status_total += 1
        if actual == expected:
            status_correct += 1
        confusion[f"{expected}->{actual}"] += 1
    # tool_status consistency with evidence chain (final_verdict.tool_status)
    fv = trace.get("final_verdict") or {}
    tool_status = fv.get("tool_status") if isinstance(fv.get("tool_status"), dict) else {}
    ts_measured = {
        str(item.get("source")) for item in tool_status.get("measured") or []
        if isinstance(item, dict)}
    ts_failed = {
        str(item.get("source")) for item in tool_status.get("failed") or []
        if isinstance(item, dict)}
    tool_status_matches = None
    if tool_status:
        tool_status_matches = bool(
            ts_measured == measured_sources and ts_failed == failed_sources)
    first = visible_analysis.get("first_verdict") or {}
    abst = ((meta.get("abstention_reasons") or {}).get("summary")
            if isinstance(meta.get("abstention_reasons"), dict) else {}) or {}
    objective_codes = [i.get("code") for i in offline_obj.get("defects") or []]
    measurement_codes = [i.get("code") for i in offline_obj.get("defects") or []
                         if i.get("category") == "measurement_state"]
    stored_report = str(fv.get("report") or "")
    return {
        "first_verdict_before_local_measurement": bool(
            first and not first.get("local_measured_before")),
        "first_verdict_probe_only": bool(
            first and first.get("probe_only_before")),
        "first_verdict_verdict": first.get("verdict"),
        "first_verdict_visible_evidence_count": first.get("visible_evidence_count"),
        "dimension_state": dim_actual,
        "tracked_state_accuracy": _rate(status_correct, status_total),
        "tracked_state_confusion": dict(confusion),
        "tool_status_matches_evidence": tool_status_matches,
        "measured_but_claims_unmeasured_n": sum(
            1 for c in measurement_codes if "claimed_unmeasured" in str(c)),
        "measurement_state_issues_n": len(measurement_codes),
        "report_measurement_issues_n": len(report_checks),
        "report_vs_tool_status_contradiction": bool(report_checks),
        "objective_offline_status": offline_obj.get("status"),
        "objective_offline_codes": objective_codes,
        "stored_report_has_controller_prefix": "工具状态：" in stored_report,
        "uncertain_causes_overall": {
            "primary_reason": abst.get("overall_primary_reason"),
            "upper_category": abst.get("overall_upper_category"),
            "reasons": abst.get("overall_reasons") or abst.get("overall_secondary_reasons") or [],
        },
        "uncertain_causes_local": {
            "primary_reason": abst.get("local_primary_reason"),
            "upper_category": abst.get("local_upper_category"),
            "reasons": abst.get("local_reasons") or abst.get("local_secondary_reasons") or [],
        },
        "uncertain_reasons_all": (abst.get("overall_reasons") or []) + (
            abst.get("local_reasons") or []),
    }


def _closing_metrics(trace: dict, visible_analysis: dict, offline_obj: dict,
                     adopted_source: str, stored_report: str,
                     model_report: str, stored_label: str,
                     stored_local: str, model_label: str,
                     model_local: str):
    meta = trace.get("metadata") or {}
    fv = trace.get("final_verdict") or {}
    feedbacks = visible_analysis.get("feedbacks") or []
    kinds = collections.Counter(
        kind for f in feedbacks for kind in f["kinds"])
    last_check_checks = fv.get("last_check_checks") or meta.get(
        "last_check_checks") or []
    lc_kinds = collections.Counter(
        str(c.get("kind")) for c in last_check_checks if isinstance(c, dict))
    audit = fv.get("review_action_permission_audit") or meta.get(
        "review_action_permission_audit") or {}
    rounds = audit.get("rounds") or []
    permission_reasons = collections.Counter(
        ((r.get("permission") or {}).get("reason")
         if isinstance(r.get("permission"), dict) else None) for r in rounds)
    model_actions = collections.Counter(str(r.get("model_action")) for r in rounds)
    retest_tools = []
    for r in rounds:
        if r.get("model_action") == "retest":
            retest_tools.extend(r.get("called_tools") or [])
    validation = fv.get("verdict_validation") if isinstance(
        fv.get("verdict_validation"), dict) else {}
    vchecks = validation.get("checks") or []
    trigger_reasons = collections.Counter(
        str(c.get("trigger_reason") or c.get("reason"))
        for c in vchecks if isinstance(c, dict) and c.get("reason"))
    extra = validation.get("extra_final_only") if isinstance(
        validation.get("extra_final_only"), dict) else {}
    ek = fv.get("evidence_check") if isinstance(fv.get("evidence_check"), dict) else {}
    pipeline = fv.get("validation_pipeline") if isinstance(
        fv.get("validation_pipeline"), dict) else {}
    objective_facts = pipeline.get("objective_facts") if isinstance(
        pipeline.get("objective_facts"), dict) else {}
    candidates = ((pipeline.get("candidates") or {}).get("candidates")
                  if isinstance(pipeline.get("candidates"), dict) else [])
    adopted_n = sum(1 for c in candidates if isinstance(c, dict) and c.get("adopted"))
    rejected_n = sum(1 for c in candidates
                     if isinstance(c, dict) and c.get("rejected_reason"))
    check_issues_codes = collections.Counter()
    for chk in objective_facts.get("checks") or []:
        if not isinstance(chk, dict):
            continue
        for issue in chk.get("issues") or []:
            if isinstance(issue, dict):
                check_issues_codes[issue.get("code")] += 1
    label_conflict = bool(
        "local_tampered_overall_not_fake" in check_issues_codes
        or "local_tampered_overall_not_fake" in [
            i.get("code") for i in (objective_facts.get("latest") or {}).get(
                "issues") or [] if isinstance(i, dict)]
        or validation.get("trigger_reason") == "formal_verdict_label_conflict")
    downgrade = validation.get("local_downgrade")
    report_check = fv.get("report_check") if isinstance(
        fv.get("report_check"), dict) else {}
    # Report rewrite detection: compare stored report with adopted model report.
    stripped_stored = stored_report
    had_prefix = False
    if stored_report.startswith("工具状态："):
        had_prefix = True
        # Old controller normalized report too; remove leading status sentence
        # up to first "。 " if present only for comparing whether content was
        # changed beyond prefix.
        idx = stored_report.find("。 ")
        stripped_stored = stored_report[idx + 2:] if idx >= 0 else stored_report
    silent_report_rewrite = bool(
        model_report is not None and stored_report != model_report)
    label_rewrite = bool(
        model_label is not None and (
            stored_label != model_label or stored_local != model_local))
    return {
        "feedback_turns": len(feedbacks),
        "feedback_kind_counts": dict(kinds),
        "feedback_response_turns": visible_analysis.get(
            "feedback_response_turns"),
        "merged_feedback_turns": kinds.get("merged", 0),
        "repeated_feedback_same_evidence": visible_analysis.get(
            "repeated_feedback_same_evidence"),
        "repeated_feedback_same_evidence_kind": visible_analysis.get(
            "repeated_feedback_same_evidence_kind"),
        "last_check_checks_total": len(last_check_checks),
        "last_check_check_kinds": dict(lc_kinds),
        "review_rounds_n": len(rounds),
        "review_permission_reasons": dict(permission_reasons),
        "review_model_actions": dict(model_actions),
        "proactive_retest_rounds": int(model_actions.get("retest", 0)),
        "review_retest_tools": retest_tools,
        "objective_runtime_present": bool(pipeline),
        "objective_runtime_status": objective_facts.get("status"),
        "objective_runtime_checks_n": len(objective_facts.get("checks") or []),
        "objective_runtime_issue_codes": dict(check_issues_codes),
        "objective_runtime_failure_reason": objective_facts.get("failure_reason"),
        "offline_objective_status": offline_obj.get("status"),
        "offline_objective_codes": [
            i.get("code") for i in offline_obj.get("defects") or []],
        "correction_attempted": bool(
            ek.get("correction_note") or ek.get("corrected_output")
            or any(kind in ("evidence_correction",) for f in feedbacks
                   for kind in f["kinds"])),
        "correction_status": ek.get("status"),
        "correction_adopted": ek.get("adopted"),
        "correction_incomplete": ek.get("correction_incomplete"),
        "candidate_adopted_n": adopted_n,
        "candidate_rejected_n": rejected_n,
        "validation_status": validation.get("status"),
        "verdict_validation_failed": fv.get("verdict_validation_failed"),
        "validation_failure_reason": validation.get("failure_reason") or fv.get(
            "verdict_validation_failure_reason"),
        "label_conflict_triggered": label_conflict,
        "local_downgrade": downgrade,
        "local_downgrade_audit_classification": (
            (validation.get("local_downgrade_audit") or {}).get("classification")
            if isinstance(validation.get("local_downgrade_audit"), dict) else None),
        "validation_trigger_reasons": dict(trigger_reasons),
        "budget_forced_closure": bool(
            meta.get("halting_reason") in ("budget_exhausted", "loop_protection",
                                           "format_failure")
            or (fv.get("turn_accounting") or {}).get(
                "forced_conclusion_turns", 0) > 0),
        "halting_reason": meta.get("halting_reason"),
        "forced_conclusion_turns": (fv.get("turn_accounting") or {}).get(
            "forced_conclusion_turns", 0),
        "extra_final_only_used": bool(extra.get("used")),
        "extra_final_only_status": extra.get("status") or extra.get("adopted"),
        "extra_final_only_trigger": extra.get("trigger_reason"),
        "extra_final_only_failure_reason": extra.get("failure_reason"),
        "adopted_output_source": adopted_source,
        "stored_report_has_controller_prefix": had_prefix,
        "silent_report_rewrite": silent_report_rewrite,
        "label_rewrite": label_rewrite,
        "report_check": report_check,
        "turn_accounting": fv.get("turn_accounting"),
        "conclusion_source": (fv.get("conclusion") or {}).get("source"),
    }


def analyze_arm(arm: str, out_dir: Path, sample_map: dict):
    records = _load_json(out_dir / "records.json", []) or []
    by_id = {r["sample_id"]: r for r in records}
    rows = []
    for sample in SAMPLE_MANIFEST_SAMPLES:
        sid = sample["sample_id"]
        rec = by_id.get(sid)
        if rec is None:
            continue
        trace = _load_json(Path(rec.get("trace_path")), {}) or {}
        visible = _visible_analysis(trace)
        raw, parsed, adopted_source = _adopted_output(trace, visible)
        fv = trace.get("final_verdict") or {}
        stored_report = str(fv.get("report") or rec.get("report") or "")
        model_report = parsed.get("report") if parsed else None
        stored_label = fv.get("verdict") or rec.get("verdict")
        stored_local = fv.get("local_manipulation") or rec.get(
            "local_manipulation")
        offline_obj, report_checks = _objective_measure(trace, raw, parsed)
        state = _state_metrics(trace, visible, offline_obj, report_checks, rec)
        closing = _closing_metrics(
            trace, visible, offline_obj, adopted_source, stored_report,
            model_report, stored_label, stored_local,
            parsed.get("verdict"), parsed.get("local_manipulation"))
        if model_report is None:
            # If no adopted raw parse, report rewrite cannot be compared; use
            # stored report vs last formal output as fallback.
            outputs = visible.get("formal_outputs") or []
            if outputs:
                fallback_report = outputs[-1].get("report")
                closing["silent_report_rewrite"] = bool(
                    fallback_report and stored_report != fallback_report
                    and not (stored_report.startswith("工具状态：")
                             and fallback_report in stored_report))
        synthesis = _synthesis_info(trace, rec)
        cost = _cost_info(out_dir, rec)
        quality = _detection_metrics([rec], sample_map)
        projection = project_prediction(rec, trace)
        row = {
            "sample_id": sid,
            "arm": arm,
            "dataset": sample.get("dataset"),
            "group": sample.get("group"),
            "class": sample.get("class"),
            "truth_overall": sample["label"],
            "truth_local": sample["local_manipulation"],
            "pred_overall": stored_label,
            "pred_local": stored_local,
            "raw_overall": projection["raw_overall"],
            "raw_local": projection["raw_local"],
            "valid_overall": projection["valid_overall"],
            "valid_local": projection["valid_local"],
            "final_status": projection["final_status"],
            "overall_correct": stored_label == sample["label"],
            "overall_abstain": stored_label == "Uncertain",
            "local_correct": stored_local == sample["local_manipulation"],
            "local_uncertain": stored_local == "Uncertain",
            "both_correct": bool(
                stored_label == sample["label"]
                and stored_local == sample["local_manipulation"]),
            "loc_bbox_iou": quality.get("loc_bbox_iou_mean"),
            "loc_mask_iou": quality.get("loc_mask_iou_mean"),
            "loc_hit": bool((quality.get("loc_hit_n") or 0) > 0),
            "stored_report": stored_report,
            "model_report_adopted": model_report,
            "stored_reasoning": (Parser.parse_reasoning(raw) or ""),
            "adopted_output_source": adopted_source,
            "trace_path": rec.get("trace_path"),
            "rec": {k: rec.get(k) for k in (
                "verdict", "local_manipulation", "certainty", "report",
                "elapsed_s", "investigation_elapsed_s", "synthesis_elapsed_s",
                "expert_calls", "model_turns", "model_call_attempts",
                "format_retries", "truncated_calls", "input_tokens",
                "generated_tokens", "peak_vram_gb", "halting_reason",
                "synthesis_status", "verdict_validation",
                "verdict_validation_failed", "evidence_check_status",
                "last_check_checks", "last_check_unresolved",
                "candidate_adoption_audit_summary", "abstention_reasons")},
            "state": state,
            "closing": closing,
            "synthesis": synthesis,
            "cost": cost,
            "visible": {
                "feedback_turns": len(visible.get("feedbacks") or []),
                "feedback_kinds": [f["kinds"] for f in visible.get("feedbacks") or []],
                "feedback_texts": [f["text"] for f in visible.get("feedbacks") or []],
                "formal_outputs_count": len(visible.get("formal_outputs") or []),
                "first_verdict": visible.get("first_verdict"),
                "raw_formal_outputs": [
                    {"turn_index": o["turn_index"], "verdict": o["verdict"],
                     "local_manipulation": o["local_manipulation"],
                     "visible_evidence_count": o["visible_evidence_count"],
                     "after_feedback": o["after_feedback"],
                     "raw_output": o["raw_output"]}
                    for o in visible.get("formal_outputs") or []],
            },
        }
        rows.append(row)
    # Arm summary.
    summary = {
        "arm": arm,
        "n": len(rows),
        "detection": _detection_metrics(records, sample_map),
        "detection_dual": _dual_detection_metrics(records, sample_map),
        "cost": {
            "expert_calls_total": _sum(r["cost"].get("expert_calls") for r in rows),
            "expert_calls_mean": _mean([r["cost"].get("expert_calls") for r in rows]),
            "model_turns_total": _sum(r["cost"].get("model_turns") for r in rows),
            "model_turns_mean": _mean([r["cost"].get("model_turns") for r in rows]),
            "actual_inference_calls_investigation": _sum(
                r["cost"].get("investigation_perf_calls") for r in rows),
            "actual_inference_calls_synthesis": _sum(
                r["cost"].get("synthesis_perf_calls") for r in rows),
            "actual_inference_calls_all": _sum(
                r["cost"].get("all_perf_calls") for r in rows),
            "format_retries": _sum(
                r["cost"].get("investigation_format_retries") for r in rows),
            "truncated_calls": _sum(
                r["cost"].get("investigation_truncated_calls") for r in rows),
            "investigation_input_tokens_total": _sum(
                r["cost"].get("investigation_prompt_tokens") for r in rows),
            "investigation_cached_prompt_tokens_total": _sum(
                r["cost"].get("investigation_cached_prompt_tokens") for r in rows),
            "investigation_image_tokens_total": _sum(
                r["cost"].get("investigation_image_tokens") for r in rows),
            "investigation_generated_tokens_total": _sum(
                r["cost"].get("investigation_generated_tokens") for r in rows),
            "synthesis_input_tokens_total": _sum(
                r["cost"].get("synthesis_prompt_tokens") for r in rows),
            "synthesis_generated_tokens_total": _sum(
                r["cost"].get("synthesis_generated_tokens") for r in rows),
            "all_input_tokens_total": _sum(
                r["cost"].get("all_prompt_tokens") for r in rows),
            "all_generated_tokens_total": _sum(
                r["cost"].get("all_generated_tokens") for r in rows),
            "elapsed_s_total": _sum(r["cost"].get("elapsed_s") for r in rows),
            "elapsed_s_mean": _mean([r["cost"].get("elapsed_s") for r in rows]),
            "elapsed_s_max": max(
                [r["cost"]["elapsed_s"] for r in rows
                 if isinstance(r["cost"].get("elapsed_s"), (int, float))],
                default=None),
            "peak_vram_gb_max": max(
                [r["cost"]["peak_vram_gb"] for r in rows
                 if isinstance(r["cost"].get("peak_vram_gb"), (int, float))],
                default=None),
        },
        "state_consistency": {
            "first_verdict_before_local_measurement_n": sum(
                1 for r in rows if r["state"][
                    "first_verdict_before_local_measurement"]),
            "first_verdict_probe_only_n": sum(
                1 for r in rows if r["state"]["first_verdict_probe_only"]),
            "tracked_state_accuracy_mean": _mean(
                [r["state"].get("tracked_state_accuracy") for r in rows]),
            "tracked_state_confusion": dict(sum(
                [collections.Counter(r["state"].get("tracked_state_confusion") or {})
                 for r in rows], collections.Counter())),
            "measured_but_claims_unmeasured_sessions_n": sum(
                1 for r in rows if r["state"][
                    "measured_but_claims_unmeasured_n"] > 0),
            "measured_but_claims_unmeasured_findings_n": sum(
                r["state"]["measured_but_claims_unmeasured_n"] for r in rows),
            "measurement_state_issue_sessions_n": sum(
                1 for r in rows if r["state"]["measurement_state_issues_n"] > 0),
            "report_vs_tool_status_contradiction_sessions_n": sum(
                1 for r in rows if r["state"][
                    "report_vs_tool_status_contradiction"]),
            "tool_status_matches_evidence_all": all(
                r["state"].get("tool_status_matches_evidence") is not False
                for r in rows),
            "objective_offline_issue_sessions_n": sum(
                1 for r in rows
                if r["state"].get("objective_offline_status") == "issues"),
        },
        "closing_validation": {
            "feedback_turns_total": _sum(
                r["closing"].get("feedback_turns") for r in rows),
            "feedback_kind_counts": dict(sum(
                [collections.Counter(r["closing"].get("feedback_kind_counts") or {})
                 for r in rows], collections.Counter())),
            "feedback_response_turns_total": _sum(
                r["closing"].get("feedback_response_turns") for r in rows),
            "merged_feedback_turns_total": _sum(
                r["closing"].get("merged_feedback_turns") for r in rows),
            "repeated_feedback_same_evidence_total": _sum(
                r["closing"].get("repeated_feedback_same_evidence") for r in rows),
            "repeated_feedback_same_evidence_kind_total": _sum(
                r["closing"].get("repeated_feedback_same_evidence_kind")
                for r in rows),
            "last_check_checks_total": _sum(
                r["closing"].get("last_check_checks_total") for r in rows),
            "last_check_check_kind_counts": dict(sum(
                [collections.Counter(r["closing"].get("last_check_check_kinds") or {})
                 for r in rows], collections.Counter())),
            "last_check_sessions_n": sum(
                1 for r in rows if r["closing"].get("last_check_checks_total")),
            "review_rounds_total": _sum(
                r["closing"].get("review_rounds_n") for r in rows),
            "proactive_retest_rounds_total": _sum(
                r["closing"].get("proactive_retest_rounds") for r in rows),
            "review_retest_tools": sorted({
                tool for r in rows for tool in
                (r["closing"].get("review_retest_tools") or [])}),
            "objective_runtime_sessions_n": sum(
                1 for r in rows if r["closing"].get("objective_runtime_present")),
            "objective_runtime_issue_codes": dict(sum(
                [collections.Counter(
                    r["closing"].get("objective_runtime_issue_codes") or {})
                 for r in rows], collections.Counter())),
            "objective_runtime_failure_reason_counts": dict(collections.Counter(
                str(r["closing"].get("objective_runtime_failure_reason"))
                for r in rows
                if r["closing"].get("objective_runtime_failure_reason"))),
            "offline_objective_issue_codes": dict(sum(
                [collections.Counter(
                    r["closing"].get("offline_objective_codes") or [])
                 for r in rows], collections.Counter())),
            "correction_attempted_sessions_n": sum(
                1 for r in rows if r["closing"].get("correction_attempted")),
            "correction_adopted_sessions_n": sum(
                1 for r in rows if r["closing"].get("correction_adopted") is True),
            "correction_failed_sessions_n": sum(
                1 for r in rows if r["closing"].get("correction_status") == "failed"),
            "candidate_adopted_total": _sum(
                r["closing"].get("candidate_adopted_n") for r in rows),
            "candidate_rejected_total": _sum(
                r["closing"].get("candidate_rejected_n") for r in rows),
            "validation_failed_sessions_n": sum(
                1 for r in rows if r["closing"].get("verdict_validation_failed")),
            "label_conflict_triggered_sessions_n": sum(
                1 for r in rows if r["closing"].get("label_conflict_triggered")),
            "local_downgrade_sessions_n": sum(
                1 for r in rows if r["closing"].get("local_downgrade")),
            "budget_forced_closure_sessions_n": sum(
                1 for r in rows if r["closing"].get("budget_forced_closure")),
            "extra_final_only_used_sessions_n": sum(
                1 for r in rows if r["closing"].get("extra_final_only_used")),
            "silent_report_rewrite_sessions_n": sum(
                1 for r in rows if r["closing"].get("silent_report_rewrite")),
            "label_rewrite_sessions_n": sum(
                1 for r in rows if r["closing"].get("label_rewrite")),
            "stored_report_controller_prefix_sessions_n": sum(
                1 for r in rows if r["closing"].get(
                    "stored_report_has_controller_prefix")),
        },
        "synthesis": {
            "status_counts": dict(collections.Counter(
                str(r["synthesis"].get("status")) for r in rows)),
            "completed_n": sum(
                1 for r in rows if r["synthesis"].get("status") == "completed"),
            "failed_n": sum(
                1 for r in rows if r["synthesis"].get("status") == "failed"),
            "skipped_n": sum(
                1 for r in rows if str(r["synthesis"].get("status") or "").startswith("skipped")),
            "consistent_with_final_verdict_n": sum(
                1 for r in rows
                if r["synthesis"].get("consistent_with_final_verdict") is True),
            "frozen_fields_preserved_n": sum(
                1 for r in rows
                if r["synthesis"].get("frozen_fields_preserved") is True),
            "evidence_chain_preserved_n": sum(
                1 for r in rows
                if r["synthesis"].get("evidence_chain_preserved") is True),
        },
    }
    c = summary["cost"]
    c["investigation_cache_hit_ratio"] = (
        round(c["investigation_cached_prompt_tokens_total"]
              / c["investigation_input_tokens_total"], 4)
        if c["investigation_input_tokens_total"] else None)
    # Uncertain cause distribution (overall and local) and dimension-state
    # accuracy by class.
    unc_overall = collections.Counter()
    unc_local = collections.Counter()
    for r in rows:
        po = r.get("pred_overall")
        pl = r.get("pred_local")
        if po == "Uncertain":
            c_ = r["state"]["uncertain_causes_overall"]
            key = str(c_.get("primary_reason") or c_.get("upper_category")
                      or "unknown")
            unc_overall[key] += 1
            if c_.get("upper_category"):
                unc_overall[f"upper:{c_.get('upper_category')}"] += 1
        if pl == "Uncertain":
            c_ = r["state"]["uncertain_causes_local"]
            key = str(c_.get("primary_reason") or c_.get("upper_category")
                      or "unknown")
            unc_local[key] += 1
            if c_.get("upper_category"):
                unc_local[f"upper:{c_.get('upper_category')}"] += 1
    summary["state_consistency"]["uncertain_causes_overall"] = dict(unc_overall)
    summary["state_consistency"]["uncertain_causes_local"] = dict(unc_local)
    dim_acc = {}
    for dim in ("global", "local"):
        by_expected = collections.defaultdict(lambda: {"total": 0, "match": 0})
        for r in rows:
            item = r["state"]["dimension_state"].get(dim) or {}
            exp = item.get("expected_from_evidence")
            if not exp:
                continue
            by_expected[exp]["total"] += 1
            if item.get("match"):
                by_expected[exp]["match"] += 1
        dim_acc[dim] = {
            key: {"total": val["total"], "match": val["match"],
                  "accuracy": _rate(val["match"], val["total"])}
            for key, val in sorted(by_expected.items())}
    summary["state_consistency"]["dimension_state_accuracy"] = dim_acc
    meta = _load_json(out_dir / "run_meta.json", {}) or {}
    gpu = meta.get("gpu_summary") or {}
    summary["batch"] = {
        "wall_elapsed_s": meta.get("wall_elapsed_s"),
        "throughput_samples_per_s": (round(16 / float(meta["wall_elapsed_s"]), 5)
                                     if meta.get("wall_elapsed_s") else None),
        "server_startup_s": meta.get("server_startup_s"),
        "gpu_summary": gpu,
        "wall_total_including_server_startup_s": meta.get(
            "wall_total_including_server_startup_s"),
        "n_records": meta.get("n_records"),
        "n_failures": meta.get("n_failures"),
        "model_id": meta.get("model_id"),
        "model_revision": meta.get("model_revision"),
        "vllm_version": meta.get("vllm_version"),
        "batch_invariant": meta.get("batch_invariant"),
        "enable_prefix_caching": meta.get("enable_prefix_caching"),
        "concurrency": meta.get("concurrency"),
    }
    return rows, summary


def _case_detail(row: dict):
    return {
        "sample_id": row["sample_id"],
        "truth": [row["truth_overall"], row["truth_local"]],
        "a0": {"verdict": row.get("a0_verdict"),
               "local_manipulation": row.get("a0_local"),
               "report": row.get("a0_report"),
               "turns": row.get("a0_turns"),
               "expert_calls": row.get("a0_expert_calls")},
        "a1": {"verdict": row.get("verdict"),
               "local_manipulation": row.get("local_manipulation"),
               "report": row.get("stored_report"),
               "model_report_adopted": row.get("model_report_adopted"),
               "turns": row.get("cost", {}).get("model_turns"),
               "expert_calls": row.get("cost", {}).get("expert_calls"),
               "adopted_output_source": row.get("adopted_output_source"),
               "closing": row.get("closing"),
               "synthesis": row.get("synthesis")},
        "a1_feedback_texts": row.get("visible", {}).get("feedback_texts") or [],
        "a1_formal_outputs": row.get("visible", {}).get("raw_formal_outputs") or [],
        "a1_validation_pipeline": None,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--exp", default=str(DEFAULT_EXP))
    args = parser.parse_args()
    exp = Path(args.exp)
    real = exp / REAL_REL
    manifest = _load_json(SAMPLE_MANIFEST)
    global SAMPLE_MANIFEST_SAMPLES
    SAMPLE_MANIFEST_SAMPLES = manifest["samples"]
    sample_map = {s["sample_id"]: s for s in SAMPLE_MANIFEST_SAMPLES}
    a0_rows, a0_summary = analyze_arm("A0", real / "A0_16", sample_map)
    a1_rows, a1_summary = analyze_arm("A1", real / "A1_16", sample_map)
    a0_map = {r["sample_id"]: r for r in a0_rows}
    a1_map = {r["sample_id"]: r for r in a1_rows}
    common = [sid for sid in sample_map if sid in a0_map and sid in a1_map]
    per_image = []
    changes = []
    for sid in common:
        a0 = a0_map[sid]
        a1 = a1_map[sid]
        row = {
            "sample_id": sid,
            "dataset": a1["dataset"],
            "group": a1["group"],
            "class": a1["class"],
            "truth_overall": a1["truth_overall"],
            "truth_local": a1["truth_local"],
            "a0_verdict": a0["pred_overall"],
            "a1_verdict": a1["pred_overall"],
            "a0_local": a0["pred_local"],
            "a1_local": a1["pred_local"],
            "verdict_changed": a0["pred_overall"] != a1["pred_overall"],
            "local_changed": a0["pred_local"] != a1["pred_local"],
            "overall_correct_a0": a0["overall_correct"],
            "overall_correct_a1": a1["overall_correct"],
            "local_correct_a0": a0["local_correct"],
            "local_correct_a1": a1["local_correct"],
            "both_correct_a0": a0["both_correct"],
            "both_correct_a1": a1["both_correct"],
            "loc_bbox_iou_a0": a0.get("loc_bbox_iou"),
            "loc_bbox_iou_a1": a1.get("loc_bbox_iou"),
            "loc_mask_iou_a0": a0.get("loc_mask_iou"),
            "loc_mask_iou_a1": a1.get("loc_mask_iou"),
            "loc_hit_a0": a0.get("loc_hit"),
            "loc_hit_a1": a1.get("loc_hit"),
            "first_verdict_before_local_a0": a0["state"][
                "first_verdict_before_local_measurement"],
            "first_verdict_before_local_a1": a1["state"][
                "first_verdict_before_local_measurement"],
            "first_verdict_probe_only_a0": a0["state"]["first_verdict_probe_only"],
            "first_verdict_probe_only_a1": a1["state"]["first_verdict_probe_only"],
            "measured_claims_unmeasured_a0": a0["state"][
                "measured_but_claims_unmeasured_n"],
            "measured_claims_unmeasured_a1": a1["state"][
                "measured_but_claims_unmeasured_n"],
            "feedback_turns_a0": a0["closing"]["feedback_turns"],
            "feedback_turns_a1": a1["closing"]["feedback_turns"],
            "objective_runtime_issues_a1": a1["closing"][
                "objective_runtime_issue_codes"],
            "offline_objective_codes_a0": a0["closing"][
                "offline_objective_codes"],
            "offline_objective_codes_a1": a1["closing"][
                "offline_objective_codes"],
            "correction_status_a0": a0["closing"]["correction_status"],
            "correction_status_a1": a1["closing"]["correction_status"],
            "correction_adopted_a0": a0["closing"]["correction_adopted"],
            "correction_adopted_a1": a1["closing"]["correction_adopted"],
            "validation_failed_a0": a0["closing"]["verdict_validation_failed"],
            "validation_failed_a1": a1["closing"]["verdict_validation_failed"],
            "silent_report_rewrite_a0": a0["closing"]["silent_report_rewrite"],
            "silent_report_rewrite_a1": a1["closing"]["silent_report_rewrite"],
            "synthesis_status_a0": a0["synthesis"]["status"],
            "synthesis_status_a1": a1["synthesis"]["status"],
            "turns_a0": a0["cost"]["model_turns"],
            "turns_a1": a1["cost"]["model_turns"],
            "expert_calls_a0": a0["cost"]["expert_calls"],
            "expert_calls_a1": a1["cost"]["expert_calls"],
            "input_tokens_a0": a0["cost"]["all_prompt_tokens"],
            "input_tokens_a1": a1["cost"]["all_prompt_tokens"],
            "generated_tokens_a0": a0["cost"]["all_generated_tokens"],
            "generated_tokens_a1": a1["cost"]["all_generated_tokens"],
            "elapsed_s_a0": a0["cost"]["elapsed_s"],
            "elapsed_s_a1": a1["cost"]["elapsed_s"],
            "a1_report": a1["stored_report"],
            "a0_report": a0["stored_report"],
        }
        per_image.append(row)
        if (row["verdict_changed"] or row["local_changed"]
                or row["feedback_turns_a1"] != row["feedback_turns_a0"]
                or row["correction_status_a1"] == "failed"
                or row["validation_failed_a1"]
                or row["turns_a0"] != row["turns_a1"]):
            detail = {
                "sample_id": sid,
                "reason": {
                    "verdict_changed": row["verdict_changed"],
                    "local_changed": row["local_changed"],
                    "feedback_turns_a0": row["feedback_turns_a0"],
                    "feedback_turns_a1": row["feedback_turns_a1"],
                    "correction_status_a1": row["correction_status_a1"],
                    "validation_failed_a1": row["validation_failed_a1"],
                    "turns_a0": row["turns_a0"],
                    "turns_a1": row["turns_a1"],
                },
                "truth": [row["truth_overall"], row["truth_local"]],
                "a0": {
                    "verdict": a0["pred_overall"], "local": a0["pred_local"],
                    "report": a0["stored_report"],
                    "adopted_output_source": a0["adopted_output_source"],
                    "formal_outputs": a0["visible"]["raw_formal_outputs"],
                    "feedback_texts": a0["visible"]["feedback_texts"],
                    "closing": a0["closing"],
                },
                "a1": {
                    "verdict": a1["pred_overall"], "local": a1["pred_local"],
                    "report": a1["stored_report"],
                    "model_report_adopted": a1["model_report_adopted"],
                    "adopted_output_source": a1["adopted_output_source"],
                    "formal_outputs": a1["visible"]["raw_formal_outputs"],
                    "feedback_texts": a1["visible"]["feedback_texts"],
                    "closing": a1["closing"],
                    "synthesis": a1["synthesis"],
                },
            }
            changes.append(detail)
    paired_summary = {
        "common_n": len(common),
        "verdict_changed_n": sum(1 for r in per_image if r["verdict_changed"]),
        "local_changed_n": sum(1 for r in per_image if r["local_changed"]),
        "verdict_changed_ids": [
            r["sample_id"] for r in per_image if r["verdict_changed"]],
        "local_changed_ids": [
            r["sample_id"] for r in per_image if r["local_changed"]],
        "both_correct_a0": sum(1 for r in per_image if r["both_correct_a0"]),
        "both_correct_a1": sum(1 for r in per_image if r["both_correct_a1"]),
        "overall_correct_a0": sum(1 for r in per_image if r["overall_correct_a0"]),
        "overall_correct_a1": sum(1 for r in per_image if r["overall_correct_a1"]),
        "local_correct_a0": sum(1 for r in per_image if r["local_correct_a0"]),
        "local_correct_a1": sum(1 for r in per_image if r["local_correct_a1"]),
        "turns_total_a0": _sum(r["turns_a0"] for r in per_image),
        "turns_total_a1": _sum(r["turns_a1"] for r in per_image),
        "expert_calls_total_a0": _sum(r["expert_calls_a0"] for r in per_image),
        "expert_calls_total_a1": _sum(r["expert_calls_a1"] for r in per_image),
        "input_tokens_total_a0": _sum(r["input_tokens_a0"] for r in per_image),
        "input_tokens_total_a1": _sum(r["input_tokens_a1"] for r in per_image),
        "generated_tokens_total_a0": _sum(r["generated_tokens_a0"] for r in per_image),
        "generated_tokens_total_a1": _sum(r["generated_tokens_a1"] for r in per_image),
        "elapsed_s_total_a0": _sum(r["elapsed_s_a0"] for r in per_image),
        "elapsed_s_total_a1": _sum(r["elapsed_s_a1"] for r in per_image),
        "silent_report_rewrite_a0": sum(
            1 for r in per_image if r["silent_report_rewrite_a0"]),
        "silent_report_rewrite_a1": sum(
            1 for r in per_image if r["silent_report_rewrite_a1"]),
        "validation_failed_a0": sum(
            1 for r in per_image if r["validation_failed_a0"]),
        "validation_failed_a1": sum(
            1 for r in per_image if r["validation_failed_a1"]),
        "synthesis_completed_a0": sum(
            1 for r in per_image if r["synthesis_status_a0"] == "completed"),
        "synthesis_completed_a1": sum(
            1 for r in per_image if r["synthesis_status_a1"] == "completed"),
    }
    config = {
        "schema": "validation_pipeline_real_compare_14189/1",
        "experiment_dir": str(exp.relative_to(ROOT)),
        "a0_reference_commit": "fbe1c65ba26f208be31cffab584a06a8a3d3bb09",
        "a0_worktree": "/root/autodl-tmp/innovation_project_a0_14189",
        "a1_branch": "codex/unified-investigation-state",
        "a1_code_commit": "d1d347cf",
        "manifest": str(SAMPLE_MANIFEST.relative_to(ROOT)),
        "model": {
            "model_id": "Qwen/Qwen3-VL-8B-Instruct",
            "model_revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
            "vllm_version": "0.35.0",
            "dtype": "bfloat16",
            "backend": "vllm_http",
            "concurrency": 4,
            "enable_prefix_caching": True,
            "batch_invariant": True,
            "attention_backend": "FLASH_ATTN",
            "max_model_len": 65536,
            "gpu_memory_utilization": 0.78,
            "max_num_seqs": 4,
            "max_num_batched_tokens": 8192,
            "limit_images": 16,
            "mm_processor_cache_gb": 4.0,
            "seed": 0,
            "cache_dir": "/root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache",
            "probe_cache": "/root/autodl-tmp/innovation_project/sft_data/inference_acceleration_14165_20261221/expert_cache/probe_cache.json",
        },
        "arms": {"A0": a0_summary["batch"], "A1": a1_summary["batch"]},
    }
    _write_json(exp / "real_compare_config.json", config)
    _write_json(exp / "real_compare_summary.json", {
        "schema": "validation_pipeline_real_compare_summary_14189/1",
        "A0": a0_summary,
        "A1": a1_summary,
        "paired": paired_summary,
        "cases_n": len(changes),
    })
    _write_json(exp / "per_image_14189.json", {
        "schema": "per_image_validation_pipeline_14189/1",
        "rows": per_image, "A0": a0_rows, "A1": a1_rows})
    _write_csv(exp / "per_image_14189.csv", per_image)
    _write_json(exp / "cases_14189.json", changes)
    print(json.dumps({
        "A0": a0_summary["detection"],
        "A1": a1_summary["detection"],
        "paired": paired_summary,
        "A0_closing": a0_summary["closing_validation"],
        "A1_closing": a1_summary["closing_validation"],
        "A0_cost": a0_summary["cost"],
        "A1_cost": a1_summary["cost"],
        "cases_n": len(changes),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
