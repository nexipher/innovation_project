#!/usr/bin/env python3
"""§14.147 deep dual investigation targets — 16-image A/B/C analysis.

A = §14.141 Base (reused baseline_16.json)
B = §14.146 separated investigation/formal phases (reused records)
C = §14.147 dual-target user request + investigation prompt + unified LAST CHECK

Produces combined C records, prompt before/after originals with chars/tokens,
per-image three-group table/CSV/JSON, focus cases with raw MLLM outputs and
LAST CHECK feedback originals, summary.json and report.md.
"""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Reuse validated helpers from the §14.146 analyzer without changing it.
_SPEC = importlib.util.spec_from_file_location(
    "analyze_deep_phased_14146",
    ROOT / "scripts" / "analyze_deep_phased_14146.py")
base = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(base)  # type: ignore[union-attr]

EXP_B = ROOT / "sft_data/deep_phased_investigation_14146_20261218"
EXP_C = ROOT / "sft_data/deep_dual_investigation_14147_20261218"
RUN_DIRS = [EXP_C / "runs" / "pilot3", EXP_C / "runs" / "rest13"]
OUT = EXP_C / "analysis"
SAMPLES_PATH = EXP_C / "samples_16.json"
BASELINE_PATH = EXP_B / "baseline_16.json"

load_json = base.load_json
sha16 = base.sha16
mean = base.mean
median = base.median
p95 = base.p95
prompt_item = base.prompt_item
judgment_metrics = base.judgment_metrics
autonomy_metrics = base.autonomy_metrics
cost_metrics = base.cost_metrics
load_trace = base.load_trace
evidence_summary = base.evidence_summary

FOCUS_IDS = [
    "autosplice__44747__edited",
    "autosplice__67476__edited",
    "autosplice__55762__edited",
    "eb_gen_024_cat__original",
    "eb_gen_024_cat__edited",
    "eb_gen_026_bird__original",
    "eb_gen_026_bird__edited",
    "eb_gen_110_gecko__edited",
    "mnw__Real__DIV2K_valid_HR__0824__q95",
    "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95",
    "autosplice__51724__authentic",
    "columbia__canonxt_kodakdcs330_sub_19__edited",
]
FOCUS_REASONS = {
    "autosplice__44747__edited": "AutoSplice：是否仍以总体 Fake 跳过局部调查",
    "autosplice__67476__edited": "AutoSplice：是否仍以总体 Fake 跳过局部调查/定位",
    "autosplice__55762__edited": "AutoSplice：是否仍以总体 Fake 跳过局部调查",
    "eb_gen_024_cat__original": "EditBench 024：局部主动调查是否改善局部判断",
    "eb_gen_024_cat__edited": "EditBench 024 edited：是否改善或退化局部检出/定位",
    "eb_gen_026_bird__original": "EditBench 026：局部主动调查是否改善局部判断",
    "eb_gen_026_bird__edited": "EditBench 026 edited：局部检出/定位是否改善",
    "eb_gen_110_gecko__edited": "EditBench 110：主动调查是否改善局部检出/定位",
    "mnw__Real__DIV2K_valid_HR__0824__q95": "MNW 0824 真图：新增局部调查是否引入误报",
    "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95": "GenImage 3aac 真图：新增局部调查是否引入误报",
    "autosplice__51724__authentic": "AutoSplice 51724 authentic 真图：是否引入局部误报",
    "columbia__canonxt_kodakdcs330_sub_19__edited": "Columbia sub19 edited：是否保留合理单 TruFor 结案",
}


# ---------------------------------------------------------------------------
# Trace/prompt helpers
# ---------------------------------------------------------------------------

def _model_calls(trace: dict) -> List[dict]:
    return ((trace.get("metadata") or {}).get("model_calls") or [])


def _turn_raw(trace: dict, turn: Any) -> Optional[str]:
    """Raw final output for a model turn (prefer valid attempt)."""
    candidates = [c for c in _model_calls(trace) if c.get("turn") == turn]
    if not candidates:
        return None
    valid = [c for c in candidates if c.get("valid")]
    chosen = valid[-1] if valid else candidates[-1]
    return chosen.get("raw_output")


def _raw_turns_with_actions(trace: dict, turn_records: List[dict]) -> List[dict]:
    by_turn = {tr.get("turn"): tr for tr in turn_records or []}
    out, seen = [], set()
    for call in _model_calls(trace):
        turn = call.get("turn")
        if turn in seen:
            continue
        seen.add(turn)
        rec = by_turn.get(turn) or {}
        out.append({
            "turn": turn,
            "protocol_mode": call.get("protocol_mode"),
            "valid": call.get("valid"),
            "format_error": call.get("format_error"),
            "phase": rec.get("phase"),
            "context": rec.get("context"),
            "action_type": rec.get("action_type"),
            "tool": rec.get("tool"),
            "call_outcome": rec.get("call_outcome"),
            "finish": rec.get("finish"),
            "verdict": rec.get("verdict"),
            "raw_output": _turn_raw(trace, turn),
            "input_tokens": (call.get("input_stats") or {}).get("input_tokens"),
            "generated_tokens": (call.get("generation_stats") or {}).get(
                "generated_tokens"),
        })
    return out


def _extract_user_request(trace: dict) -> Optional[str]:
    for call in _model_calls(trace):
        text = call.get("prompt_text") or ""
        m = re.search(r"<\|im_start\|>user\n(.*?)<\|im_end\|>", text, re.S)
        if not m:
            continue
        val = m.group(1)
        val = re.sub(r"<\|vision_start\|>.*?<\|vision_end\|>", "", val, flags=re.S)
        return val.strip()
    return None


def _extract_finish_blocks(prompt: str) -> str:
    """Extract the finish_investigation structure / explanation / rule 11."""
    structure = ""
    start = prompt.find("Structure B —")
    if start >= 0:
        end = prompt.find("DEEP TASK:", start)
        if end < 0:
            end = prompt.find("HOW TO READ AN EVIDENCE TOKEN:", start)
        if end < 0:
            end = min(len(prompt), start + 2500)
        structure = prompt[start:end].strip()
    parts = [structure]
    for pattern in (
            r"INVESTIGATION PHASE EXPLANATION:.*?(?=\n\n)",
            r"11\. INVESTIGATION PHASE:.*?(?=\n\n)"):
        m = re.search(pattern, prompt, re.S)
        if m:
            parts.append(m.group(0).strip())
    return "\n\n".join(p for p in parts if p)


def _feedback_from_records(recs: List[dict], arm: str) -> dict:
    """Audit delivered LAST CHECK feedback texts by action mode."""
    normal, rewrite = [], []
    for rec in recs:
        pp = rec.get("phase_protocol") or {}
        for msg in pp.get("prompt_messages") or []:
            kind = msg.get("kind")
            text = msg.get("text") or ""
            item = {
                "sample_id": rec.get("sample_id"),
                "turn": msg.get("turn"),
                "kind": kind,
                "text": text,
            }
            if kind == "last_check_feedback":
                normal.append(item)
            elif kind == "last_check_feedback_rewrite_only":
                rewrite.append(item)
        # Fallback for records without prompt_messages.
        if not pp.get("prompt_messages"):
            for snap in rec.get("investigation_snapshots") or []:
                if snap.get("node") != "last_check_feedback":
                    continue
                perm = snap.get("permission") or {}
                item = {
                    "sample_id": rec.get("sample_id"),
                    "turn": snap.get("model_turn"),
                    "kind": ("last_check_feedback"
                             if perm.get("protocol_mode") == "normal"
                             else "last_check_feedback_rewrite_only"),
                    "text": snap.get("feedback_text") or "",
                }
                (normal if item["kind"] == "last_check_feedback"
                 else rewrite).append(item)

    positive_verdict_re = re.compile(
        r"(?:重新输出|重新提交|提交或重写|提交合法|提交一个合法)\s*<verdict>"
        r"|(?:请|并)?[^。\n]{0,30}重新输出\s*<verdict>")
    normal_conflicts = [
        x for x in normal
        if positive_verdict_re.search(x["text"])
        or "<finish_investigation>" not in x["text"]]
    rewrite_call_re = re.compile(
        r"<call_[^>]+>|只输出一个|请调用|若需要补测|若需补测|如需补测")
    rewrite_conflicts = [
        x for x in rewrite if rewrite_call_re.search(x["text"])]
    return {
        "arm": arm,
        "normal_total": len(normal),
        "normal_conflict_total": len(normal_conflicts),
        "normal_conflict_samples": [
            {"sample_id": x["sample_id"], "turn": x["turn"],
             "text": x["text"]}
            for x in normal_conflicts],
        "normal_missing_finish_total": sum(
            "<finish_investigation>" not in x["text"] for x in normal),
        "normal_has_two_targets_total": sum(
            "总体" in x["text"] and "局部" in x["text"] for x in normal),
        "rewrite_only_total": len(rewrite),
        "rewrite_conflict_total": len(rewrite_conflicts),
        "rewrite_conflict_samples": [
            {"sample_id": x["sample_id"], "turn": x["turn"],
             "text": x["text"]}
            for x in rewrite_conflicts],
        "normal_examples": normal[:3],
        "rewrite_examples": rewrite[:3],
    }


def build_prompt_comparison(b_recs: List[dict], c_recs: List[dict],
                            b_traces: List[dict], c_traces: List[dict]) -> dict:
    tokenizer = base.tokenizer_for_counts()
    b_arts = (b_recs[0].get("phase_protocol") or {}).get(
        "prompt_artifacts") or {} if b_recs else {}
    c_arts = (c_recs[0].get("phase_protocol") or {}).get(
        "prompt_artifacts") or {} if c_recs else {}
    before_inv = (b_arts.get("investigation_system_prompt") or {}).get("text") or ""
    after_inv = (c_arts.get("investigation_system_prompt") or {}).get("text") or ""
    before_formal = (b_arts.get("formal_verdict_system_prompt") or {}).get(
        "text") or ""
    after_formal = (c_arts.get("formal_verdict_system_prompt") or {}).get(
        "text") or ""
    before_user = _extract_user_request(b_traces[0]) if b_traces else None
    after_user = _extract_user_request(c_traces[0]) if c_traces else None
    if before_user is None:
        before_user = (b_arts.get("deep_user_request_before") or {}).get(
            "text") or ""
    if after_user is None:
        after_user = (c_arts.get("deep_user_request_after") or {}).get(
            "text") or ""
    before_finish = _extract_finish_blocks(before_inv)
    after_finish = _extract_finish_blocks(after_inv)
    items = {
        "user_request_before": prompt_item(tokenizer, before_user or ""),
        "user_request_after": prompt_item(tokenizer, after_user or ""),
        "investigation_system_prompt_before": prompt_item(tokenizer, before_inv),
        "investigation_system_prompt_after": prompt_item(tokenizer, after_inv),
        "formal_verdict_system_prompt_before": prompt_item(
            tokenizer, before_formal),
        "formal_verdict_system_prompt_after": prompt_item(
            tokenizer, after_formal),
        "finish_investigation_before": prompt_item(tokenizer, before_finish),
        "finish_investigation_after": prompt_item(tokenizer, after_finish),
        "last_check_return_template_before": prompt_item(
            tokenizer, (b_arts.get("last_check_return_template") or {}).get(
                "text") or ""),
        "last_check_return_template_after": prompt_item(
            tokenizer, (c_arts.get("last_check_return_template") or {}).get(
                "text") or ""),
        "phase_switch_formal_template_before": prompt_item(
            tokenizer, (b_arts.get("phase_switch_formal_template") or {}).get(
                "text") or ""),
        "phase_switch_formal_template_after": prompt_item(
            tokenizer, (c_arts.get("phase_switch_formal_template") or {}).get(
                "text") or ""),
        "verdict_schema_line_before": prompt_item(
            tokenizer, (b_arts.get("verdict_schema_line") or {}).get(
                "text") or ""),
        "verdict_schema_line_after": prompt_item(
            tokenizer, (c_arts.get("verdict_schema_line") or {}).get(
                "text") or ""),
    }
    pairs = [
        ("user_request", "user_request_before", "user_request_after"),
        ("investigation_system_prompt", "investigation_system_prompt_before",
         "investigation_system_prompt_after"),
        ("formal_verdict_system_prompt", "formal_verdict_system_prompt_before",
         "formal_verdict_system_prompt_after"),
        ("finish_investigation", "finish_investigation_before",
         "finish_investigation_after"),
        ("last_check_return_template", "last_check_return_template_before",
         "last_check_return_template_after"),
        ("phase_switch_formal_template",
         "phase_switch_formal_template_before",
         "phase_switch_formal_template_after"),
        ("verdict_schema_line", "verdict_schema_line_before",
         "verdict_schema_line_after"),
    ]
    deltas = {}
    for name, bk, ak in pairs:
        b, a = items[bk], items[ak]
        deltas[name] = {
            "chars_delta": a["chars"] - b["chars"],
            "tokens_delta": (a["tokens"] - b["tokens"]
                             if isinstance(a["tokens"], int)
                             and isinstance(b["tokens"], int) else None),
            "chars_before": b["chars"], "chars_after": a["chars"],
            "tokens_before": b["tokens"], "tokens_after": a["tokens"],
            "sha16_before": b["sha16"], "sha16_after": a["sha16"],
            "changed": b["sha16"] != a["sha16"],
        }
    fb_b = _feedback_from_records(b_recs, "B")
    fb_c = _feedback_from_records(c_recs, "C")
    examples = {}
    for side, fb in (("before", fb_b), ("after", fb_c)):
        norm = fb["normal_examples"][0] if fb["normal_examples"] else None
        rew = fb["rewrite_examples"][0] if fb["rewrite_examples"] else None
        if norm:
            examples[f"last_check_feedback_{side}_normal"] = {
                "sample_id": norm["sample_id"], "turn": norm["turn"],
                **prompt_item(tokenizer, norm["text"])}
        if rew:
            examples[f"last_check_feedback_{side}_rewrite"] = {
                "sample_id": rew["sample_id"], "turn": rew["turn"],
                **prompt_item(tokenizer, rew["text"])}
    return {
        "schema": "deep_dual_14147_prompt_comparison/1",
        "token_count_method": (
            "Qwen3-VL-8B-Instruct processor.tokenizer(text, add_special_tokens=False) "
            "input_ids length; actual conversation input_stats recorded per model call"),
        "actual_user_request_before_from_trace": before_user or "",
        "actual_user_request_after_from_trace": after_user or "",
        "items": items,
        "deltas": deltas,
        "feedback_examples": examples,
        "feedback_action_audit": {"B": fb_b, "C": fb_c},
    }


# ---------------------------------------------------------------------------
# Per-image augmentation
# ---------------------------------------------------------------------------

def _phase_rounds(rec: dict) -> List[dict]:
    rounds = []
    for snap in rec.get("investigation_snapshots") or []:
        if snap.get("node") != "last_check_feedback":
            continue
        perm = snap.get("permission") or {}
        rounds.append({
            "round_id": snap.get("review_round_id"),
            "turn": snap.get("model_turn"),
            "phase": snap.get("phase"),
            "review_types": list(snap.get("review_types") or []),
            "permission_mode": perm.get("protocol_mode"),
            "permission_reason": perm.get("reason"),
            "allowed_tools": list(perm.get("allowed_tools") or []),
            "feedback_text": snap.get("feedback_text") or "",
        })
    if rounds:
        return rounds
    # Fallback if snapshots lack feedback: use review_returns and checks.
    pp = rec.get("phase_protocol") or {}
    for i, item in enumerate(pp.get("review_returns") or []):
        rounds.append({
            "round_id": item.get("review_round_id", i),
            "turn": item.get("turn"),
            "phase": "verdict",
            "review_types": list(item.get("review_types") or []),
            "permission_mode": "normal",
            "permission_reason": item.get("reason"),
            "allowed_tools": list(item.get("allowed_tools") or []),
            "feedback_text": item.get("feedback_text") or "",
        })
    return rounds


def _last_check_summary(rounds: List[dict]) -> str:
    if not rounds:
        return "—"
    parts = []
    for r in rounds:
        mode = ("返回调查" if r.get("permission_mode") == "normal"
                else "纯重写")
        types = "+".join(r.get("review_types") or []) or "review"
        parts.append(f"R{int(r.get('round_id') or 0) + 1}@t{r.get('turn')} "
                     f"{mode}({types})")
    return "；".join(parts)


def augment_phase_row(rec: dict, row: dict, arm: str) -> dict:
    pp = rec.get("phase_protocol") or {}
    trs = rec.get("phase_turn_records") or pp.get("turn_records") or []
    snaps = rec.get("investigation_snapshots") or []
    finishes = rec.get("finish_investigation") or pp.get(
        "finish_investigation_reasons") or []
    first_finish = finishes[0] if finishes else None
    first_finish_turn = first_finish.get("turn") if first_finish else None
    measured_calls = [
        tr for tr in trs
        if tr.get("action_type") == "expert_call"
        and tr.get("call_outcome") == "measured"]
    pre_calls = [
        tr for tr in measured_calls
        if first_finish_turn is not None
        and tr.get("turn") is not None
        and int(tr["turn"]) < int(first_finish_turn)]
    pre_tools = [tr.get("tool") for tr in pre_calls if tr.get("tool")]
    rounds = _phase_rounds(rec)
    if arm == "A":
        kinds = row.get("last_check_checks_kinds") or []
        if kinds:
            c = Counter(kinds)
            lc_summary = "; ".join(f"{k}×{v}" for k, v in c.items())
        else:
            lc_summary = "—"
    else:
        lc_summary = _last_check_summary(rounds)
    first_formal = row.get("first_formal_verdict_snapshot") or {}
    if not first_formal:
        formal_turn_records = [
            tr for tr in trs
            if tr.get("phase") == "verdict"
            and tr.get("action_type") in ("formal_verdict", "closing_verdict")]
        if formal_turn_records:
            first_formal = {
                "model_turn": formal_turn_records[0].get("turn"),
                "candidate_verdict": formal_turn_records[0].get("verdict"),
            }
    # PIM timing relative to LAST CHECK return.
    return_snaps = [s for s in snaps
                    if s.get("node") == "last_check_return_to_investigation"]
    first_return_turn = min(
        (int(s.get("model_turn")) for s in return_snaps
         if s.get("model_turn") is not None), default=None)
    pim_turns = [
        tr for tr in measured_calls if tr.get("tool") == "pim"]
    pim_after_return = [
        tr for tr in pim_turns
        if first_return_turn is not None and tr.get("turn") is not None
        and int(tr["turn"]) > first_return_turn]
    # Were both capabilities already covered by the first two experts, yet a
    # third expert was still called?
    ordered_calls = []
    for tr in measured_calls:
        if tr.get("tool"):
            ordered_calls.append(tr)
    two_cov_then_third = None
    if len(ordered_calls) >= 3:
        first_two = [ordered_calls[0].get("tool"),
                     ordered_calls[1].get("tool")]
        covers_both = ("probe" in first_two
                       and any(t in ("trufor", "pim") for t in first_two))
        if covers_both:
            third = ordered_calls[2]
            two_cov_then_third = {
                "first_two": first_two,
                "third_tool": third.get("tool"),
                "third_turn": third.get("turn"),
                "third_context": third.get("context"),
                "third_phase": third.get("phase"),
                "calls_order": [c.get("tool") for c in ordered_calls],
                "call_contexts": [c.get("context") for c in ordered_calls],
            }
    validation = rec.get("verdict_validation") or {}
    verdict_validation_failed = bool(
        rec.get("verdict_validation_failed")
        or validation.get("status") == "failed"
        or (rec.get("final_verdict") or {}).get("verdict_validation_failed"))
    row.update({
        "verdict_validation_failed_flag": verdict_validation_failed,
        "verdict_validation_failed_reason": (
            validation.get("checks", [{}])[-1].get("reason")
            if validation.get("checks") else None),
        "synthesis_status_raw": rec.get("synthesis_status"),
        "first_finish_turn": first_finish_turn,
        "first_finish_pre_order": pre_tools,
        "first_finish_pre_call_count": len(pre_tools),
        "first_finish_immediate_after_one_expert": bool(
            first_finish is not None and len(pre_tools) == 1),
        "first_finish_reason": (first_finish or {}).get("reason"),
        "first_finish_measured_tools": (first_finish or {}).get("measured_tools"),
        "first_finish_global_status": (first_finish or {}).get("global_status"),
        "first_finish_local_status": (first_finish or {}).get("local_status"),
        "last_check_rounds": rounds,
        "last_check_round_count": len(rounds),
        "last_check_summary": lc_summary,
        "last_check_feedback_modes": dict(Counter(
            r.get("permission_mode") for r in rounds)),
        "pim_after_lc_return_calls": len(pim_after_return),
        "pim_in_review_investigation_context_calls": sum(
            1 for tr in pim_turns
            if tr.get("context") == "review_investigation"),
        "two_experts_covered_both_then_third": two_cov_then_third,
        "first_formal_verdict_turn": (
            first_formal.get("model_turn") or row.get("first_verdict_turn")),
    })
    return row


def derive_trajectory(row: dict, arm: str) -> dict:
    first_formal = (
        f"{row.get('first_verdict_overall')}/{row.get('first_verdict_local')} "
        f"(g={row.get('first_verdict_global_status')},"
        f"l={row.get('first_verdict_local_status')},"
        f"t={row.get('first_verdict_turn')})")
    final = f"{row.get('verdict')}/{row.get('local_manipulation')}"
    if arm == "A":
        pre = "—（A无独立调查阶段）"
        reason = "—（A无 finish_investigation）"
    else:
        pre = "→".join(row.get("first_finish_pre_order") or []) or "（无调用）"
        reason = row.get("first_finish_reason") or "—"
    return {
        "first_tool": row.get("first_tool") or "—",
        "first_finish_pre_order": pre,
        "first_finish_reason": reason,
        "first_finish_reason_full": row.get("first_finish_reason"),
        "first_formal_verdict": first_formal,
        "last_check": row.get("last_check_summary") or "—",
        "final_order": "→".join(row.get("executed_order") or []) or "—",
        "final_verdict": final,
    }


# ---------------------------------------------------------------------------
# Extra aggregates / cases
# ---------------------------------------------------------------------------

def extra_autonomy_metrics(rows: List[dict], arm: str) -> dict:
    immediate = [r for r in rows if r.get("first_finish_immediate_after_one_expert")]
    return {
        "arm": arm,
        "first_expert_then_immediate_finish_count": len(immediate),
        "first_expert_then_immediate_finish_samples": [
            r["sample_id"] for r in immediate],
        "first_finish_pre_call_count_distribution": dict(Counter(
            r.get("first_finish_pre_call_count") for r in rows
            if r.get("first_finish_pre_call_count") is not None)),
        "first_finish_pre_order": {
            r["sample_id"]: r.get("first_finish_pre_order") for r in rows},
        "last_check_rounds_total": sum(
            int(r.get("last_check_round_count") or 0) for r in rows),
        "last_check_rounds_samples": sum(
            bool(r.get("last_check_round_count")) for r in rows),
        "last_check_feedback_modes": dict(Counter(
            m for r in rows
            for m, n in (r.get("last_check_feedback_modes") or {}).items()
            for _ in range(int(n)))),
        "last_check_returns_samples": sum(
            bool(r.get("last_check_returns_to_investigation")) for r in rows),
        "post_last_check_retests_samples": sum(
            bool(r.get("post_last_check_retests")) for r in rows),
        "investigation_stage_autonomous_retests_samples": sum(
            bool(r.get("investigation_stage_autonomous_retests")) for r in rows),
        "pim_after_lc_return_calls_total": sum(
            int(r.get("pim_after_lc_return_calls") or 0) for r in rows),
        "pim_in_review_investigation_context_calls_total": sum(
            int(r.get("pim_in_review_investigation_context_calls") or 0)
            for r in rows),
        "two_experts_covered_both_then_third": [
            {"sample_id": r["sample_id"],
             **r["two_experts_covered_both_then_third"]}
            for r in rows if r.get("two_experts_covered_both_then_third")],
        "two_experts_covered_both_then_third_count": sum(
            bool(r.get("two_experts_covered_both_then_third")) for r in rows),
        "first_finish_pre_state_overall": {
            r["sample_id"]: {
                "global": r.get("first_finish_global_status"),
                "local": r.get("first_finish_local_status"),
                "measured_tools": r.get("first_finish_measured_tools"),
                "pre_order": r.get("first_finish_pre_order"),
            } for r in rows},
    }


def case_payload(sample: dict, recs: Dict[str, dict], rows: Dict[str, dict],
                 reason: str, include_raw: bool = True) -> dict:
    sid = sample["sample_id"]
    out = {
        "sample_id": sid,
        "dataset": sample.get("dataset"),
        "label": sample.get("label"),
        "local_truth": rows["A"]["local_truth"] if rows.get("A") else None,
        "mask_path": sample.get("mask_path"),
        "edited": bool(sample.get("mask_path")),
        "reason": reason,
    }
    for arm in ("A", "B", "C"):
        rec = recs.get(arm) or {}
        row = rows.get(arm) or {}
        trace = load_trace(rec) if rec else {}
        trs = (rec.get("phase_turn_records")
               or (rec.get("phase_protocol") or {}).get("turn_records") or [])
        raw_turns = _raw_turns_with_actions(trace, trs)
        first_finish_raw = None
        if arm in ("B", "C") and row.get("first_finish_turn") is not None:
            first_finish_raw = _turn_raw(trace, row.get("first_finish_turn"))
        call_rationales = []
        for t in raw_turns:
            if t.get("action_type") == "expert_call":
                call_rationales.append({
                    "turn": t.get("turn"),
                    "tool": t.get("tool"),
                    "context": t.get("context"),
                    "phase": t.get("phase"),
                    "call_outcome": t.get("call_outcome"),
                    "raw_output": t.get("raw_output"),
                })
        # LAST CHECK feedback originals: C/B snapshots; fallback trace user msgs.
        feedbacks = []
        for snap in rec.get("investigation_snapshots") or []:
            if snap.get("node") == "last_check_feedback":
                perm = snap.get("permission") or {}
                feedbacks.append({
                    "round_id": snap.get("review_round_id"),
                    "turn": snap.get("model_turn"),
                    "phase": snap.get("phase"),
                    "review_types": snap.get("review_types"),
                    "permission_mode": perm.get("protocol_mode"),
                    "permission_reason": perm.get("reason"),
                    "allowed_tools": perm.get("allowed_tools"),
                    "feedback_text": snap.get("feedback_text") or "",
                })
        if not feedbacks:
            for turn in (trace.get("conversations") or []):
                val = turn.get("value") or ""
                if turn.get("from") == "user" and "LAST CHECK" in val:
                    feedbacks.append({"turn": None,
                                      "feedback_text": val})
        out[f"arm_{arm}"] = {
            "verdict": row.get("verdict"),
            "local_manipulation": row.get("local_manipulation"),
            "overall_correct": row.get("overall_correct"),
            "local_correct": row.get("local_correct"),
            "both_correct": row.get("both_correct"),
            "first_tool": row.get("first_tool"),
            "executed_order": row.get("executed_order"),
            "first_finish_pre_order": row.get("first_finish_pre_order"),
            "first_finish_turn": row.get("first_finish_turn"),
            "first_finish_reason": row.get("first_finish_reason"),
            "first_finish_raw_output": first_finish_raw,
            "first_formal_verdict": {
                "overall": row.get("first_verdict_overall"),
                "local": row.get("first_verdict_local"),
                "turn": row.get("first_verdict_turn"),
                "global_status": row.get("first_verdict_global_status"),
                "local_status": row.get("first_verdict_local_status"),
                "global_measured_tools": row.get(
                    "first_verdict_global_measured_tools"),
                "local_measured_tools": row.get(
                    "first_verdict_local_measured_tools"),
            },
            "last_check_rounds": row.get("last_check_rounds") or [],
            "last_check_summary": row.get("last_check_summary"),
            "last_check_feedback_originals": feedbacks,
            "executed_order_and_contexts": [
                {"turn": tr.get("turn"), "tool": tr.get("tool"),
                 "context": tr.get("context"), "phase": tr.get("phase"),
                 "call_outcome": tr.get("call_outcome")}
                for tr in trs
                if tr.get("action_type") == "expert_call"],
            "call_rationales": call_rationales if include_raw else [],
            "raw_turns": raw_turns if include_raw else [],
            "evidence": evidence_summary(trace) if trace else [],
            "counts": {
                "expert_calls": row.get("expert_calls"),
                "model_turns": row.get("model_turns"),
                "finish_count": row.get("finish_count"),
                "investigation_stage_calls": row.get(
                    "investigation_stage_calls"),
                "investigation_stage_autonomous_retests": row.get(
                    "investigation_stage_autonomous_retests"),
                "post_last_check_retests": row.get("post_last_check_retests"),
                "last_check_returns_to_investigation": row.get(
                    "last_check_returns_to_investigation"),
                "last_check_rewrite_only": row.get("last_check_rewrite_only"),
                "formal_verdict_count": row.get("formal_verdict_count"),
                "pure_verdict_rewrites": row.get("pure_verdict_rewrites"),
            },
            "final_report": row.get("report"),
            "final_reasoning": row.get("reasoning"),
            "trace_path": row.get("trace_path"),
        }
    return out


# ---------------------------------------------------------------------------
# Report / main
# ---------------------------------------------------------------------------

def _metric_delta(a, b, digits=4):
    if a is None or b is None:
        return None
    if isinstance(a, bool) or isinstance(b, bool):
        return int(b) - int(a)
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        d = b - a
        return round(d, digits) if isinstance(d, float) else d
    return None


def _fmt(v):
    if v is None:
        return "—"
    if isinstance(v, float):
        return f"{v:g}"
    return str(v)


def _fmt_delta(v):
    if v is None:
        return "—"
    if isinstance(v, float):
        return f"{v:+g}"
    return f"{v:+d}" if isinstance(v, int) else str(v)


def _json_safe_for_csv(v):
    if v is None:
        return ""
    if isinstance(v, (dict, list)):
        return json.dumps(v, ensure_ascii=False)
    return v


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    samples_payload = load_json(SAMPLES_PATH)
    samples = samples_payload["samples"]
    sample_by_id = {s["sample_id"]: s for s in samples}
    order = [s["sample_id"] for s in samples]
    baseline_by_id = {
        r["sample_id"]: r for r in load_json(BASELINE_PATH)["records"]}
    replay = {
        r["sample_id"]: r for r in load_json(
            ROOT / "sft_data/investigation_state_14145_20261218"
            / "analysis" / "per_sample_14141.json")}

    # Load C pilot3 + rest13.
    run_metas, c_by_id, c_source = [], {}, {}
    for rd in RUN_DIRS:
        meta_p, rec_p = rd / "run_meta.json", rd / "records.json"
        if not meta_p.exists() or not rec_p.exists():
            raise SystemExit(f"missing run artifacts: {rd}")
        meta = load_json(meta_p)
        run_metas.append({"dir": str(rd.relative_to(EXP_C)), "meta": meta})
        for rec in load_json(rec_p):
            sid = rec["sample_id"]
            if sid in c_by_id:
                raise SystemExit(f"duplicate sample across C runs: {sid}")
            c_by_id[sid] = rec
            c_source[sid] = str(rd.relative_to(EXP_C))
    missing = [sid for sid in order if sid not in c_by_id]
    if missing:
        raise SystemExit(f"missing C records: {missing}")
    b_records = {r["sample_id"]: r for r in load_json(
        EXP_B / "records.json")}
    c_recs = [c_by_id[sid] for sid in order]
    b_recs = [b_records[sid] for sid in order]
    a_recs = [baseline_by_id[sid] for sid in order]

    # Combined C records/failures/run meta.
    (EXP_C / "records.json").write_text(
        json.dumps(c_recs, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    with (EXP_C / "records.jsonl").open("w", encoding="utf-8") as fh:
        for rec in c_recs:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    failures = []
    for item in run_metas:
        failures.extend(item["meta"].get("failures") or [])
    (EXP_C / "failures.json").write_text(
        json.dumps(failures, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    # Traces for actual request / raw outputs.
    b_traces = [load_trace(r) for r in b_recs]
    c_traces = [load_trace(r) for r in c_recs]

    # Rows.
    rows_a, rows_b, rows_c = [], [], []
    for sid, a_rec, b_rec, c_rec in zip(order, a_recs, b_recs, c_recs):
        sample = sample_by_id[sid]
        ra = base.enrich_a(a_rec, sample, replay.get(sid) or {})
        ra = augment_phase_row(a_rec, ra, "A")
        rb = base.enrich_b(b_rec, sample)
        rb = augment_phase_row(b_rec, rb, "B")
        rc = base.enrich_b(c_rec, sample)
        rc = augment_phase_row(c_rec, rc, "C")
        rows_a.append(ra)
        rows_b.append(rb)
        rows_c.append(rc)
    by_a = {r["sample_id"]: r for r in rows_a}
    by_b = {r["sample_id"]: r for r in rows_b}
    by_c = {r["sample_id"]: r for r in rows_c}
    recs_by_arm = {"A": {r["sample_id"]: r for r in a_recs},
                   "B": b_records,
                   "C": c_by_id}

    # Per-image JSON + CSV.
    per_image = []
    for sid in order:
        a, b, c = by_a[sid], by_b[sid], by_c[sid]
        merged = {
            "sample_id": sid,
            "dataset": a["dataset"],
            "label": a["label"],
            "local_truth": a["local_truth"],
            "edited": a["edited"],
            "mask_path": a["mask_path"],
            "focus": sid in FOCUS_IDS,
            "focus_reason": FOCUS_REASONS.get(sid),
            "A": a, "B": b, "C": c,
            "trajectory": {
                "A": derive_trajectory(a, "A"),
                "B": derive_trajectory(b, "B"),
                "C": derive_trajectory(c, "C"),
            },
            "changes": {
                "A_to_B": {
                    "overall": f"{a['verdict']} -> {b['verdict']}",
                    "local": f"{a['local_manipulation']} -> "
                             f"{b['local_manipulation']}",
                    "overall_correct": f"{a['overall_correct']} -> "
                                       f"{b['overall_correct']}",
                    "local_correct": f"{a['local_correct']} -> "
                                     f"{b['local_correct']}",
                },
                "B_to_C": {
                    "overall": f"{b['verdict']} -> {c['verdict']}",
                    "local": f"{b['local_manipulation']} -> "
                             f"{c['local_manipulation']}",
                    "overall_correct": f"{b['overall_correct']} -> "
                                       f"{c['overall_correct']}",
                    "local_correct": f"{b['local_correct']} -> "
                                     f"{c['local_correct']}",
                    "both_correct": f"{b['both_correct']} -> "
                                    f"{c['both_correct']}",
                    "iou_bbox": f"{b['iou_bbox']} -> {c['iou_bbox']}",
                    "iou_pixel": f"{b['iou_pixel']} -> {c['iou_pixel']}",
                    "expert_calls": f"{b['expert_calls']} -> {c['expert_calls']}",
                    "model_turns": f"{b['model_turns']} -> {c['model_turns']}",
                },
                "A_to_C": {
                    "overall": f"{a['verdict']} -> {c['verdict']}",
                    "local": f"{a['local_manipulation']} -> "
                             f"{c['local_manipulation']}",
                    "overall_correct": f"{a['overall_correct']} -> "
                                       f"{c['overall_correct']}",
                    "local_correct": f"{a['local_correct']} -> "
                                     f"{c['local_correct']}",
                    "both_correct": f"{a['both_correct']} -> "
                                    f"{c['both_correct']}",
                    "iou_bbox": f"{a['iou_bbox']} -> {c['iou_bbox']}",
                    "iou_pixel": f"{a['iou_pixel']} -> {c['iou_pixel']}",
                },
            },
        }
        per_image.append(merged)
    (OUT / "per_image_16.json").write_text(
        json.dumps(per_image, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    csv_fields = [
        "sample_id", "dataset", "label", "local_truth", "edited",
        "focus", "focus_reason",
    ]
    for arm in ("A", "B", "C"):
        for key in ("first_tool", "first_finish_pre_order",
                    "first_finish_reason", "first_formal_verdict",
                    "last_check", "final_order", "final_verdict"):
            csv_fields.append(f"{arm}_{key}")
    for arm in ("A", "B", "C"):
        for key in ("verdict", "local_manipulation", "overall_correct",
                    "local_correct", "both_correct", "expert_calls",
                    "model_turns", "iou_bbox", "iou_pixel",
                    "finish_count", "first_finish_pre_order",
                    "first_finish_reason", "last_check_summary",
                    "formal_verdict_count", "post_last_check_retests",
                    "last_check_returns_to_investigation",
                    "last_check_rewrite_only", "pure_verdict_rewrites",
                    "investigation_stage_autonomous_retests",
                    "pim_pre_verdict_calls", "pim_after_lc_return_calls"):
            if key not in ("first_finish_pre_order", "first_finish_reason",
                           "last_check_summary"):
                csv_fields.append(f"{arm}_{key}")
    with (OUT / "per_image_16.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=csv_fields, extrasaction="ignore")
        w.writeheader()
        for item in per_image:
            row = {k: _json_safe_for_csv(item.get(k))
                   for k in ("sample_id", "dataset", "label", "local_truth",
                             "edited", "focus", "focus_reason")}
            for arm in ("A", "B", "C"):
                traj = item["trajectory"][arm]
                for key in ("first_tool", "first_finish_pre_order",
                            "first_finish_reason", "first_formal_verdict",
                            "last_check", "final_order", "final_verdict"):
                    row[f"{arm}_{key}"] = _json_safe_for_csv(
                        traj.get(key))
                raw = item[arm]
                for key in ("verdict", "local_manipulation", "overall_correct",
                            "local_correct", "both_correct", "expert_calls",
                            "model_turns", "iou_bbox", "iou_pixel",
                            "finish_count", "formal_verdict_count",
                            "post_last_check_retests",
                            "last_check_returns_to_investigation",
                            "last_check_rewrite_only", "pure_verdict_rewrites",
                            "investigation_stage_autonomous_retests",
                            "pim_pre_verdict_calls",
                            "pim_after_lc_return_calls"):
                    row[f"{arm}_{key}"] = _json_safe_for_csv(raw.get(key))
            w.writerow(row)

    # Prompt comparison + saved originals.
    prompt_comp = build_prompt_comparison(b_recs, c_recs, b_traces, c_traces)
    # Add actual request matches checks without importing hidden constants.
    from user_requests import (
        DEEP_DUAL_INVESTIGATION_USER_REQUEST,
        LEGACY_FORENSIC_USER_REQUEST,
    )
    prompt_comp["actual_user_request_before_matches_legacy"] = (
        prompt_comp["actual_user_request_before_from_trace"]
        == LEGACY_FORENSIC_USER_REQUEST)
    prompt_comp["actual_user_request_after_matches_new"] = (
        prompt_comp["actual_user_request_after_from_trace"]
        == DEEP_DUAL_INVESTIGATION_USER_REQUEST)
    (OUT / "prompt_comparison.json").write_text(
        json.dumps(prompt_comp, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    prompt_dir = OUT / "prompts"
    prompt_dir.mkdir(exist_ok=True)
    items = prompt_comp["items"]
    for key in (
            "user_request_before", "user_request_after",
            "investigation_system_prompt_before",
            "investigation_system_prompt_after",
            "formal_verdict_system_prompt_before",
            "formal_verdict_system_prompt_after",
            "finish_investigation_before", "finish_investigation_after",
            "last_check_return_template_before",
            "last_check_return_template_after",
            "phase_switch_formal_template_before",
            "phase_switch_formal_template_after",
            "verdict_schema_line_before", "verdict_schema_line_after"):
        (prompt_dir / f"{key}.txt").write_text(
            items[key].get("text") or "", encoding="utf-8")
    for key, item in prompt_comp["feedback_examples"].items():
        (prompt_dir / f"{key}.txt").write_text(
            item.get("text") or "", encoding="utf-8")
    for arm, label in ((b_recs, "before"), (c_recs, "after")):
        fb = _feedback_from_records(arm, label)
        for idx, x in enumerate(fb["normal_examples"], 1):
            (prompt_dir / f"example_last_check_feedback_{label}_normal_{idx}.txt"
             ).write_text(x["text"], encoding="utf-8")
        for idx, x in enumerate(fb["rewrite_examples"], 1):
            (prompt_dir / f"example_last_check_feedback_{label}_rewrite_{idx}.txt"
             ).write_text(x["text"], encoding="utf-8")
    # Save C prompt artifacts from first record (full originals).
    c_arts = ((c_recs[0].get("phase_protocol") or {}).get(
        "prompt_artifacts") or {})
    for key in (
            "deep_user_request_before", "deep_user_request_after",
            "fast_user_request", "before_deep_prompt",
            "investigation_system_prompt", "formal_verdict_system_prompt",
            "phase_switch_formal_template", "last_check_return_template",
            "verdict_schema_line", "finish_investigation_structure",
            "finish_investigation_guidance"):
        if key in c_arts:
            text = (c_arts[key] or {}).get("text") or ""
            (prompt_dir / f"c_{key}.txt").write_text(text, encoding="utf-8")

    # Combined C run_meta.
    combined_meta = {
        "schema": "deep_dual_investigation_14147_combined/1",
        "arm": "deep_dual_14147",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "n": len(c_recs),
        "failed": len(failures),
        "records": order,
        "runs": [{
            "dir": item["dir"],
            "arm": item["meta"].get("arm"),
            "started_at": item["meta"].get("started_at"),
            "finished_at": item["meta"].get("finished_at"),
            "n": item["meta"].get("n"),
            "failed": item["meta"].get("failed"),
            "sample_slice": item["meta"].get("sample_slice"),
            "environment": item["meta"].get("environment"),
        } for item in run_metas],
        "model": "Qwen3-VL-8B-Instruct",
        "model_revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
        "model_identity": (run_metas[-1]["meta"].get("model_identity")
                           if run_metas else {}),
        "request_mode": "deep",
        "tools": ["probe", "trufor", "pim"],
        "decoding": "greedy",
        "inference_mode": "non-thinking",
        "dtype": "bfloat16",
        "max_new_tokens": 2048,
        "expert_call_budget": 5,
        "turn_budget": {"original": 6, "adjusted": 9, "delta": 3},
        "first_look": False,
        "last_check": True,
        "candidate_exclusion": True,
        "separated_phases": True,
        "switch_env": "FORENSIC_DEEP_SEPARATED_PHASES=1",
        "cache_dir": (run_metas[-1]["meta"].get("cache_dir")
                      if run_metas else None),
        "prompt_comparison": prompt_comp,
        "environment_pilot3": (run_metas[0]["meta"].get("environment")
                               if run_metas else {}),
        "environment_rest13": (run_metas[-1]["meta"].get("environment")
                               if run_metas else {}),
        "baseline_reference": {
            "A": "sft_data/deep_review_independent_synthesis_14141_20261215/full60",
            "B": "sft_data/deep_phased_investigation_14146_20261218",
        },
        "actual_user_request_verified": {
            "before_legacy": prompt_comp[
                "actual_user_request_before_matches_legacy"],
            "after_new": prompt_comp[
                "actual_user_request_after_matches_new"],
        },
    }
    (EXP_C / "run_meta.json").write_text(
        json.dumps(combined_meta, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    # Aggregates.
    metrics = {
        "A": judgment_metrics(rows_a),
        "B": judgment_metrics(rows_b),
        "C": judgment_metrics(rows_c),
    }
    autonomy = {
        "A": autonomy_metrics(rows_a, "A"),
        "B": autonomy_metrics(rows_b, "B"),
        "C": autonomy_metrics(rows_c, "C"),
    }
    extra_auto = {
        "A": extra_autonomy_metrics(rows_a, "A"),
        "B": extra_autonomy_metrics(rows_b, "B"),
        "C": extra_autonomy_metrics(rows_c, "C"),
    }
    costs = {
        "A": cost_metrics(rows_a, "A"),
        "B": cost_metrics(rows_b, "B"),
        "C": cost_metrics(rows_c, "C"),
    }
    # State/snapshot / protocol audit for C.
    c_snaps_total = Counter()
    for rec in c_recs:
        for s in rec.get("investigation_snapshots") or []:
            c_snaps_total[s.get("node")] += 1
    protocol_audit = {
        "C_n": len(c_recs),
        "C_failed": len(failures),
        "state_consistent": sum(
            bool((rec.get("investigation_state") or {}).get(
                "consistency", {}).get("consistent")) for rec in c_recs),
        "protocol_violations_total": sum(
            int(rec.get("protocol_violations") or 0) for rec in c_recs),
        "early_verdict_protocol_violations": sum(
            int((rec.get("phase_protocol") or {}).get(
                "early_verdict_protocol_violations") or 0) for rec in c_recs),
        "verdict_phase_call_refusals": sum(
            int((rec.get("phase_protocol") or {}).get(
                "verdict_phase_call_refusals") or 0) for rec in c_recs),
        "verdict_phase_finish_refusals": sum(
            int((rec.get("phase_protocol") or {}).get(
                "verdict_phase_finish_refusals") or 0) for rec in c_recs),
        "budget_exhausted_samples": [
            r["sample_id"] for r in rows_c
            if r.get("halting_reason") == "budget_exhausted"
            or int(r.get("forced_conclusion_count") or 0) > 0],
        "protocol_failure_samples": [
            r["sample_id"] for r in rows_c
            if r.get("verdict_status") in (
                "no_parseable_conclusion", "verdict_validation_failed")],
        "verdict_validation_failed_samples": [
            r["sample_id"] for r in rows_c
            if r.get("verdict_validation_failed_flag")],
        "verdict_validation_failed_count": sum(
            bool(r.get("verdict_validation_failed_flag")) for r in rows_c),
        "synthesis_status_distribution": dict(Counter(
            r.get("synthesis_status") for r in rows_c)),
        "synthesis_completed": sum(
            r.get("synthesis_status") == "completed" for r in rows_c),
        "frozen_fields_preserved": sum(
            bool(r.get("frozen_fields_preserved")) for r in rows_c),
        "evidence_chain_preserved": sum(
            bool(r.get("evidence_chain_preserved")) for r in rows_c),
        "snapshot_node_counts": dict(c_snaps_total),
        "expert_call_action_turns": sum(
            sum(1 for t in (rec.get("phase_turn_records") or [])
                if t.get("action_type") == "expert_call")
            for rec in c_recs),
        "duplicate_skipped_call_requests": sum(
            sum(1 for t in (rec.get("phase_turn_records") or [])
                if t.get("call_outcome") == "duplicate_skipped")
            for rec in c_recs),
        "duplicate_skipped_samples": [
            rec["sample_id"] for rec in c_recs
            if any(t.get("call_outcome") == "duplicate_skipped"
                   for t in (rec.get("phase_turn_records") or []))],
        "c_observations": json.loads(json.dumps(
            [{
                "sample_id": r["sample_id"],
                "verdict": r["verdict"],
                "local_manipulation": r["local_manipulation"],
                "overall_correct": r["overall_correct"],
                "local_correct": r["local_correct"],
                "both_correct": r["both_correct"],
                "first_tool": r["first_tool"],
                "first_finish_pre_order": r["first_finish_pre_order"],
                "first_finish_immediate_after_one_expert": r[
                    "first_finish_immediate_after_one_expert"],
                "first_finish_reason": r["first_finish_reason"],
                "first_verdict_global_status": r[
                    "first_verdict_global_status"],
                "first_verdict_local_status": r[
                    "first_verdict_local_status"],
                "first_verdict_global_measured_tools": r[
                    "first_verdict_global_measured_tools"],
                "first_verdict_local_measured_tools": r[
                    "first_verdict_local_measured_tools"],
                "first_verdict_ge2_experts": r[
                    "first_verdict_ge2_experts"],
                "last_check_summary": r["last_check_summary"],
                "last_check_rounds": r["last_check_rounds"],
                "pim_pre_verdict_calls": r["pim_pre_verdict_calls"],
                "pim_after_lc_return_calls": r[
                    "pim_after_lc_return_calls"],
                "two_experts_covered_both_then_third": r[
                    "two_experts_covered_both_then_third"],
                "expert_calls": r["expert_calls"],
                "model_turns": r["model_turns"],
                "finish_count": r["finish_count"],
                "investigation_stage_autonomous_retests": r[
                    "investigation_stage_autonomous_retests"],
                "post_last_check_retests": r["post_last_check_retests"],
                "last_check_returns_to_investigation": r[
                    "last_check_returns_to_investigation"],
                "last_check_rewrite_only": r["last_check_rewrite_only"],
                "pure_verdict_rewrites": r["pure_verdict_rewrites"],
                "formal_verdict_count": r["formal_verdict_count"],
                "format_retries": r["format_retries"],
                "truncated_calls": r["truncated_calls"],
                "input_tokens": r["input_tokens"],
                "generated_tokens": r["generated_tokens"],
                "investigation_elapsed_s": r["investigation_elapsed_s"],
                "synthesis_elapsed_s": r["synthesis_elapsed_s"],
                "end_to_end_elapsed_s": r["end_to_end_elapsed_s"],
                "trace_path": r["trace_path"],
            } for r in rows_c])),
    }
    # Per-metric deltas B->C and A->C.
    key_judgment = (
        "overall_correct", "overall_abstain", "real_fp", "fake_detected",
        "local_correct", "local_tampered_detected_edited", "local_fp_unedited",
        "local_edited_abstain", "local_unedited_abstain",
        "local_unedited_not_correct", "local_abstain_total", "both_correct",
        "iou_bbox_mean_edited", "iou_pixel_mean_edited",
        "iou_bbox_hit_01_edited", "iou_pixel_hit_01_edited")
    key_auto = (
        "first_verdict_global_measured", "first_verdict_local_measured",
        "first_verdict_both_measured", "first_verdict_ge2_experts",
        "first_verdict_definite_overall_without_global",
        "first_verdict_definite_local_without_local",
        "investigation_stage_autonomous_retests_total",
        "post_last_check_retests_total",
        "last_check_returns_to_investigation_total",
        "last_check_rewrite_only_total", "pure_verdict_rewrites_total",
        "finish_investigation_total",
        "pim_called", "pim_pre_verdict_calls_total",
        "pim_post_last_check_calls_total")
    key_cost = (
        "expert_calls_total", "model_turns_total", "format_retries_total",
        "truncated_calls_total", "protocol_violations_total",
        "input_tokens_total", "generated_tokens_total",
        "end_to_end_elapsed_s_mean", "end_to_end_elapsed_s_p95",
        "investigation_elapsed_s_mean", "synthesis_elapsed_s_mean",
        "peak_vram_gb_max")
    deltas = {"B_to_C": {}, "A_to_C": {}}
    for label, left, right in (("B_to_C", "B", "C"), ("A_to_C", "A", "C")):
        for k in key_judgment:
            deltas[label][f"judgment.{k}"] = _metric_delta(
                metrics[left].get(k), metrics[right].get(k))
        for k in key_auto:
            deltas[label][f"autonomy.{k}"] = _metric_delta(
                autonomy[left].get(k), autonomy[right].get(k))
        for k in key_cost:
            deltas[label][f"cost.{k}"] = _metric_delta(
                costs[left].get(k), costs[right].get(k))
        for k in (
                "first_expert_then_immediate_finish_count",
                "last_check_returns_samples", "post_last_check_retests_samples",
                "investigation_stage_autonomous_retests_samples",
                "pim_after_lc_return_calls_total",
                "two_experts_covered_both_then_third_count"):
            deltas[label][f"autonomy.{k}"] = _metric_delta(
                extra_auto[left].get(k), extra_auto[right].get(k))

    # Cases: focus samples + notable changes.
    cases = []
    focus_set = set(FOCUS_IDS)
    for sid in FOCUS_IDS:
        sample = sample_by_id[sid]
        cases.append(case_payload(
            sample, {a: recs_by_arm[a].get(sid) for a in ("A", "B", "C")},
            {"A": by_a[sid], "B": by_b[sid], "C": by_c[sid]},
            FOCUS_REASONS.get(sid, "focus"), include_raw=True))
    b_to_c_changed = [
        sid for sid in order if sid not in focus_set and (
            (by_b[sid]["verdict"], by_b[sid]["local_manipulation"])
            != (by_c[sid]["verdict"], by_c[sid]["local_manipulation"])
            or by_b[sid]["overall_correct"] != by_c[sid]["overall_correct"]
            or by_b[sid]["local_correct"] != by_c[sid]["local_correct"])]
    for sid in b_to_c_changed:
        sample = sample_by_id[sid]
        cases.append(case_payload(
            sample, {a: recs_by_arm[a].get(sid) for a in ("A", "B", "C")},
            {"A": by_a[sid], "B": by_b[sid], "C": by_c[sid]},
            "B→C 标签/正确性变化（非重点复查清单）", include_raw=True))
    (OUT / "cases.json").write_text(
        json.dumps(cases, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    # Q&A generated from results.
    def _pct(n, d):
        return f"{n}/{d}" + (f"（{n / d * 100:.1f}%）" if d else "")

    c_auto, b_auto, a_auto = autonomy["C"], autonomy["B"], autonomy["A"]
    c_ex, b_ex, a_ex = extra_auto["C"], extra_auto["B"], extra_auto["A"]
    c_met, b_met, a_met = metrics["C"], metrics["B"], metrics["A"]
    c_cost, b_cost, a_cost = costs["C"], costs["B"], costs["A"]

    q1 = (
        f"B→C：首位专家后立即 finish 由 "
        f"{b_ex['first_expert_then_immediate_finish_count']}/16 变为 "
        f"{c_ex['first_expert_then_immediate_finish_count']}/16；首正式裁决前"
        f"局部已测 {b_auto['first_verdict_local_measured']}/16→"
        f"{c_auto['first_verdict_local_measured']}/16、两维均已测 "
        f"{b_auto['first_verdict_both_measured']}/16→"
        f"{c_auto['first_verdict_both_measured']}/16、已测≥2专家 "
        f"{b_auto['first_verdict_ge2_experts']}/16→"
        f"{c_auto['first_verdict_ge2_experts']}/16；调查阶段主动补测 "
        f"{b_auto['investigation_stage_autonomous_retests_total']}→"
        f"{c_auto['investigation_stage_autonomous_retests_total']} 次。"
        f"首裁前自主调查 {'增加' if (c_auto['first_verdict_local_measured'] > b_auto['first_verdict_local_measured'] or c_auto['first_verdict_both_measured'] > b_auto['first_verdict_both_measured'] or c_auto['first_verdict_ge2_experts'] > b_auto['first_verdict_ge2_experts']) else ('减少' if (c_auto['first_verdict_local_measured'] < b_auto['first_verdict_local_measured'] and c_auto['first_verdict_both_measured'] <= b_auto['first_verdict_both_measured'] and c_auto['first_verdict_ge2_experts'] <= b_auto['first_verdict_ge2_experts']) else '基本持平/未增加')}。")
    q2 = (
        f"B→C：LAST CHECK 后补测由 {b_auto['post_last_check_retests_total']} 次"
        f"（{b_ex['post_last_check_retests_samples']} 样本）变为 "
        f"{c_auto['post_last_check_retests_total']} 次"
        f"（{c_ex['post_last_check_retests_samples']} 样本）；返回调查 "
        f"{b_auto['last_check_returns_to_investigation_total']}→"
        f"{c_auto['last_check_returns_to_investigation_total']} 次"
        f"（{b_ex['last_check_returns_samples']}→"
        f"{c_ex['last_check_returns_samples']} 样本），纯裁决重写 "
        f"{b_auto['last_check_rewrite_only_total']}→"
        f"{c_auto['last_check_rewrite_only_total']} 次；LAST CHECK 复核轮次 "
        f"{b_ex['last_check_rounds_total']}→{c_ex['last_check_rounds_total']}。"
        f"被动 LAST CHECK 推动调查的样本比例 "
        f"{_pct(b_ex['last_check_returns_samples'], 16)}→"
        f"{_pct(c_ex['last_check_returns_samples'], 16)}。")
    c_single_double = (len(c_auto['single_expert_samples'])
                       + len(c_auto['double_expert_samples']))
    b_single_double = (len(b_auto['single_expert_samples'])
                       + len(b_auto['double_expert_samples']))
    q3 = (
        f"最终单/双/三专家结案：A="
        f"{len(a_auto['single_expert_samples'])}/"
        f"{len(a_auto['double_expert_samples'])}/"
        f"{len(a_auto['triple_expert_samples'])}，B="
        f"{len(b_auto['single_expert_samples'])}/"
        f"{len(b_auto['double_expert_samples'])}/"
        f"{len(b_auto['triple_expert_samples'])}，C="
        f"{len(c_auto['single_expert_samples'])}/"
        f"{len(c_auto['double_expert_samples'])}/"
        f"{len(c_auto['triple_expert_samples'])}；C 单专家样本 "
        f"{c_auto['single_expert_samples']}，双专家样本 "
        f"{c_auto['double_expert_samples']}。"
        f"合理单/双专家结案"
        f"{'未保留（C 单+双=0，全部结案均调用三位；B 单+双='
           + str(b_single_double) + '）' if c_single_double == 0 and b_single_double > 0 else ('保留 ' + str(c_single_double) + '/16' if c_single_double > 0 else 'A/B/C 均无单双专家')}。"
        f"前两位专家已覆盖整图+局部两维却仍调用第三位的样本："
        f"B {b_ex['two_experts_covered_both_then_third_count']}/16，C "
        f"{c_ex['two_experts_covered_both_then_third_count']}/16"
        + (f"（C: {[x['sample_id'] for x in c_ex['two_experts_covered_both_then_third']]}）"
           if c_ex["two_experts_covered_both_then_third"] else "") + "。"
        "说明 C 将“两目标独立”部分执行成了固定三位调用；未满足“证据足够可自主结束/不设固定调用数量”的要求。")
    q4 = (
        f"B→C：总体判对 {b_met['overall_correct']}→{c_met['overall_correct']}/16"
        f"、总体弃权 {b_met['overall_abstain']}→{c_met['overall_abstain']}、"
        f"真图 FP {b_met['real_fp']}→{c_met['real_fp']}/4、Fake 检出 "
        f"{b_met['fake_detected']}→{c_met['fake_detected']}/12；局部 Tampered "
        f"{b_met['local_tampered_detected_edited']}→"
        f"{c_met['local_tampered_detected_edited']}/8、未编辑局部 FP "
        f"{b_met['local_fp_unedited']}→{c_met['local_fp_unedited']}/8、"
        f"编辑局部弃权 {b_met['local_edited_abstain']}→"
        f"{c_met['local_edited_abstain']}/8、both "
        f"{b_met['both_correct']}→{c_met['both_correct']}/16；mask-bbox IoU "
        f"{b_met['iou_bbox_mean_edited']}→{c_met['iou_bbox_mean_edited']}、"
        f"mask-pixel IoU {b_met['iou_pixel_mean_edited']}→"
        f"{c_met['iou_pixel_mean_edited']}。A→C：总体 {a_met['overall_correct']}"
        f"→{c_met['overall_correct']}、局部T {a_met['local_tampered_detected_edited']}"
        f"→{c_met['local_tampered_detected_edited']}、both "
        f"{a_met['both_correct']}→{c_met['both_correct']}、真图FP "
        f"{a_met['real_fp']}→{c_met['real_fp']}、局部FP "
        f"{a_met['local_fp_unedited']}→{c_met['local_fp_unedited']}。")
    q5 = (
        f"B→C：专家调用 {b_cost['expert_calls_total']}→"
        f"{c_cost['expert_calls_total']}（均值 {b_cost['expert_calls_mean']}→"
        f"{c_cost['expert_calls_mean']}），模型轮次 "
        f"{b_cost['model_turns_total']}→{c_cost['model_turns_total']}"
        f"（均值 {b_cost['model_turns_mean']}→{c_cost['model_turns_mean']}）；"
        f"阶段轮次 investigation "
        f"{b_cost['phase_turns_total']['investigation']}→"
        f"{c_cost['phase_turns_total']['investigation']}、verdict "
        f"{b_cost['phase_turns_total']['verdict']}→"
        f"{c_cost['phase_turns_total']['verdict']}、review "
        f"{b_cost['phase_turns_total']['review']}→"
        f"{c_cost['phase_turns_total']['review']}"
        f"（review_investigation {b_cost['phase_turns_total']['review_investigation']}"
        f"→{c_cost['phase_turns_total']['review_investigation']}，"
        f"review_verdict {b_cost['phase_turns_total']['review_verdict']}→"
        f"{c_cost['phase_turns_total']['review_verdict']}）；finish 次数 "
        f"{b_auto['finish_investigation_total']}→"
        f"{c_auto['finish_investigation_total']}，纯裁决重写 "
        f"{b_auto['pure_verdict_rewrites_total']}→"
        f"{c_auto['pure_verdict_rewrites_total']}；输入 token "
        f"{b_cost['input_tokens_total']}→{c_cost['input_tokens_total']}、"
        f"输出 token {b_cost['generated_tokens_total']}→"
        f"{c_cost['generated_tokens_total']}；端到端均值 "
        f"{b_cost['end_to_end_elapsed_s_mean']}→"
        f"{c_cost['end_to_end_elapsed_s_mean']}s（P95 "
        f"{b_cost['end_to_end_elapsed_s_p95']}→"
        f"{c_cost['end_to_end_elapsed_s_p95']}s），调查均值 "
        f"{b_cost['investigation_elapsed_s_mean']}→"
        f"{c_cost['investigation_elapsed_s_mean']}s，synthesis 均值 "
        f"{b_cost['synthesis_elapsed_s_mean']}→"
        f"{c_cost['synthesis_elapsed_s_mean']}s；格式重试 "
        f"{b_cost['format_retries_total']}→{c_cost['format_retries_total']}，"
        f"截断 {b_cost['truncated_calls_total']}→"
        f"{c_cost['truncated_calls_total']}，协议违规 "
        f"{b_cost['protocol_violations_total']}→"
        f"{c_cost['protocol_violations_total']}，verdict 校验失败 "
        f"{protocol_audit['verdict_validation_failed_count']}/16"
        + (f"（{protocol_audit['verdict_validation_failed_samples']}）"
           if protocol_audit["verdict_validation_failed_samples"] else "")
        + f"，预算耗尽 {len(c_cost['budget_exhausted_samples'])}/16，"
        f"synthesis 完成 {protocol_audit['synthesis_completed']}/16"
        + (f"（未完成：{protocol_audit['synthesis_status_distribution']}）"
           if protocol_audit["synthesis_completed"] < 16 else "") + "。")
    cost_improved = (
        c_cost["end_to_end_elapsed_s_mean"] is not None
        and b_cost["end_to_end_elapsed_s_mean"] is not None
        and c_cost["end_to_end_elapsed_s_mean"] < b_cost["end_to_end_elapsed_s_mean"]
        and c_cost["model_turns_total"] < b_cost["model_turns_total"])
    serious_blockers = []
    if c_single_double == 0:
        serious_blockers.append("无单/双专家结案（16/16 最终三专家）")
    if c_ex["two_experts_covered_both_then_third_count"] > b_ex[
            "two_experts_covered_both_then_third_count"]:
        serious_blockers.append(
            "两维已覆盖仍机械调第三位（"
            + f"{b_ex['two_experts_covered_both_then_third_count']}→"
            + f"{c_ex['two_experts_covered_both_then_third_count']}/16）")
    if c_met["both_correct"] < b_met["both_correct"]:
        serious_blockers.append(
            f"both 正确 {b_met['both_correct']}→{c_met['both_correct']}")
    if (c_met["iou_bbox_mean_edited"] or 0) < (
            b_met["iou_bbox_mean_edited"] or 0):
        serious_blockers.append(
            f"bbox IoU {b_met['iou_bbox_mean_edited']}→"
            f"{c_met['iou_bbox_mean_edited']}")
    if (c_met["iou_pixel_mean_edited"] or 0) < (
            b_met["iou_pixel_mean_edited"] or 0):
        serious_blockers.append(
            f"pixel IoU {b_met['iou_pixel_mean_edited']}→"
            f"{c_met['iou_pixel_mean_edited']}")
    if protocol_audit["verdict_validation_failed_count"] > 0:
        serious_blockers.append(
            f"verdict 校验失败 {protocol_audit['verdict_validation_failed_count']}/16")
    worthwhile_60 = (
        c_auto["first_verdict_ge2_experts"] > b_auto["first_verdict_ge2_experts"]
        and c_ex["first_expert_then_immediate_finish_count"]
        < b_ex["first_expert_then_immediate_finish_count"]
        and c_met["overall_correct"] >= b_met["overall_correct"]
        and c_met["both_correct"] >= b_met["both_correct"]
        and c_met["local_tampered_detected_edited"]
        >= b_met["local_tampered_detected_edited"]
        and c_met["real_fp"] <= b_met["real_fp"]
        and c_met["local_fp_unedited"] <= b_met["local_fp_unedited"]
        and (c_met["iou_bbox_mean_edited"] or 0)
        >= (b_met["iou_bbox_mean_edited"] or 0)
        and (c_met["iou_pixel_mean_edited"] or 0)
        >= (b_met["iou_pixel_mean_edited"] or 0)
        and c_single_double > 0
        and not serious_blockers)
    q6 = (
        f"{'可考虑扩60' if worthwhile_60 else '暂不建议直接扩原60图完整回归'}。"
        f"正向变化（B→C）：首裁前≥2专家 {b_auto['first_verdict_ge2_experts']}→"
        f"{c_auto['first_verdict_ge2_experts']}、首位专家后立即 finish "
        f"{b_ex['first_expert_then_immediate_finish_count']}→"
        f"{c_ex['first_expert_then_immediate_finish_count']}、"
        f"LAST CHECK 返回 {b_auto['last_check_returns_to_investigation_total']}→"
        f"{c_auto['last_check_returns_to_investigation_total']}、"
        f"LAST CHECK 后补测 {b_auto['post_last_check_retests_total']}→"
        f"{c_auto['post_last_check_retests_total']}、总体判对 "
        f"{b_met['overall_correct']}→{c_met['overall_correct']}、局部T "
        f"{b_met['local_tampered_detected_edited']}→"
        f"{c_met['local_tampered_detected_edited']}、真图FP "
        f"{b_met['real_fp']}→{c_met['real_fp']}、局部FP "
        f"{b_met['local_fp_unedited']}→{c_met['local_fp_unedited']}、"
        f"端到端均值 {b_cost['end_to_end_elapsed_s_mean']}→"
        f"{c_cost['end_to_end_elapsed_s_mean']}s"
        f"（{'下降' if cost_improved else '未下降或上升'}）。"
        f"阻碍扩60的关键问题："
        + ("；".join(serious_blockers) if serious_blockers else "无")
        + "。建议先校准停止条件/避免机械三位与 IoU/验证问题，再评估60图。")
    six_answers = {
        "q1_autonomy_increased": q1,
        "q2_passive_last_check_reduced": q2,
        "q3_single_double_triple_preserved": q3,
        "q4_detection_local_localization": q4,
        "q5_rounds_and_cost": q5,
        "q6_expand_to_60": q6,
    }

    summary = {
        "schema": "deep_dual_investigation_14147_summary/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "n": 16,
        "arms": {
            "A": "§14.141 Base (reused baseline_16)",
            "B": "§14.146 phased (reused records)",
            "C": "§14.147 dual-target + prompt + unified LAST CHECK (new run)",
        },
        "judgment": metrics,
        "autonomy": autonomy,
        "autonomy_extra": extra_auto,
        "cost": costs,
        "deltas": deltas,
        "protocol_audit_C": protocol_audit,
        "prompt_comparison": prompt_comp,
        "six_questions": six_answers,
        "focus_ids": FOCUS_IDS,
        "focus_outcomes": [{
            "sample_id": sid,
            "dataset": sample_by_id[sid].get("dataset"),
            "label": sample_by_id[sid].get("label"),
            "local_truth": by_a[sid]["local_truth"],
            "focus_reason": FOCUS_REASONS.get(sid),
            "A_verdict": f"{by_a[sid]['verdict']}/"
                         f"{by_a[sid]['local_manipulation']}",
            "B_verdict": f"{by_b[sid]['verdict']}/"
                         f"{by_b[sid]['local_manipulation']}",
            "C_verdict": f"{by_c[sid]['verdict']}/"
                         f"{by_c[sid]['local_manipulation']}",
            "B_first_finish_pre_order": by_b[sid]["first_finish_pre_order"],
            "C_first_finish_pre_order": by_c[sid]["first_finish_pre_order"],
            "B_order": by_b[sid]["executed_order"],
            "C_order": by_c[sid]["executed_order"],
            "B_last_check": by_b[sid]["last_check_summary"],
            "C_last_check": by_c[sid]["last_check_summary"],
            "B_iou_bbox": by_b[sid]["iou_bbox"],
            "C_iou_bbox": by_c[sid]["iou_bbox"],
            "B_iou_pixel": by_b[sid]["iou_pixel"],
            "C_iou_pixel": by_c[sid]["iou_pixel"],
        } for sid in FOCUS_IDS],
    }
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    # Render report.
    report = render_report(
        summary, per_image, cases, prompt_comp, combined_meta, run_metas,
        sample_by_id, six_answers)
    (OUT / "report.md").write_text(report, encoding="utf-8")
    print(f"done: {OUT / 'report.md'}")
    return 0


def _cell(s: Any, max_chars: Optional[int] = None) -> str:
    text = "" if s is None else str(s)
    text = text.replace("|", "\\|").replace("\n", " ")
    if max_chars and len(text) > max_chars:
        text = text[:max_chars - 1] + "…"
    return text


def render_report(summary: dict, per_image: List[dict], cases: List[dict],
                  prompt_comp: dict, combined_meta: dict, run_metas: List[dict],
                  sample_by_id: Dict[str, dict],
                  six_answers: Dict[str, str]) -> str:
    L = []
    L.append("# §14.147 深判双调查目标与结束调查策略实验（16图 A/B/C）\n")
    L.append(f"- 生成时间：{summary['created_at']}\n")
    L.append("- A = §14.141 Base（复用 baseline_16）；B = §14.146（复用 records）；"
             "C = §14.147 新运行（pilot3 + rest13，均纳入统计）。\n")
    L.append("- C 运行元信息：\n")
    for item in run_metas:
        meta = item["meta"]
        L.append(f"  - `{item['dir']}`：{meta.get('started_at')} → "
                 f"{meta.get('finished_at')}，n={meta.get('n')}，"
                 f"failed={meta.get('failed')}，slice={meta.get('sample_slice')}\n")
    env = combined_meta.get("environment_rest13") or {}
    L.append(f"- 环境：GPU `{_cell(env.get('gpu'))}`；torch `{env.get('torch')}`，"
             f"CUDA `{env.get('cuda')}`，transformers `{env.get('transformers')}`；"
             f"model=Qwen3-VL-8B-Instruct @ "
             f"`{combined_meta.get('model_revision')}`，BF16/greedy/non-thinking，"
             f"max_new_tokens=2048，专家预算5，轮次预算9（6+3），"
             f"LAST CHECK=true，candidate_exclusion=true，separated_phases=true。\n")
    L.append("- 用户请求实际进入模型输入验证："
             f"B 实际首轮用户请求==旧请求？"
             f"{prompt_comp.get('actual_user_request_before_matches_legacy')}；"
             f"C 实际首轮用户请求==新版双目标请求？"
             f"{prompt_comp.get('actual_user_request_after_matches_new')}。\n\n")

    # 1. Prompt comparison
    L.append("## 1. 修改前后提示与 LAST CHECK 反馈原文（chars/tokens）\n")
    L.append("| 项目 | 修改前 chars/tokens/sha16 | 修改后 chars/tokens/sha16 | Δchars | Δtokens |\n")
    L.append("|---|---|---|---:|---:|\n")
    for name, d in prompt_comp["deltas"].items():
        L.append(f"| `{name}` | {d['chars_before']}/{d['tokens_before']}/"
                 f"`{d['sha16_before']}` | {d['chars_after']}/{d['tokens_after']}/"
                 f"`{d['sha16_after']}` | {d['chars_delta']:+d} | "
                 f"{_fmt_delta(d['tokens_delta'])} |\n")
    L.append("\n### 实际首轮用户请求原文\n")
    L.append("**修改前（B 实际 trace prompt_text 提取，old）**\n```text\n")
    L.append(prompt_comp.get("actual_user_request_before_from_trace") or "")
    L.append("\n```\n\n**修改后（C 实际 trace prompt_text 提取，new）**\n```text\n")
    L.append(prompt_comp.get("actual_user_request_after_from_trace") or "")
    L.append("\n```\n")
    L.append("\n完整 before/after 原文保存在 `analysis/prompts/`："
             "`user_request_*`, `investigation_system_prompt_*`, "
             "`formal_verdict_system_prompt_*`, `finish_investigation_*`, "
             "`last_check_return_template_*`, `last_check_feedback_*`。\n\n")
    audit = prompt_comp["feedback_action_audit"]
    L.append("### LAST CHECK 动作一致性审计\n")
    L.append("| 组 | normal 反馈条数 | normal 要求重新提交 verdict/缺 finish | "
             "rewrite-only 条数 | rewrite-only 出现工具调用指令 |\n")
    L.append("|---|---:|---:|---:|---:|\n")
    for arm in ("B", "C"):
        a = audit[arm]
        L.append(f"| {arm} | {a['normal_total']} | {a['normal_conflict_total']} | "
                 f"{a['rewrite_only_total']} | {a['rewrite_conflict_total']} |\n")
    L.append("\n- normal 反馈定义：允许补测并返回调查阶段，只允许调用当前允许专家"
             "或输出 `<finish_investigation>`，不应要求重新提交 verdict。\n"
             "- rewrite-only 反馈定义：留在正式裁决阶段纯重写，只要求依据已有证据"
             "重新提交合法 `<verdict>`，不应出现 `<call_...>`/只输出调用等指令。\n")
    for side in ("before", "after"):
        for kind in ("normal", "rewrite"):
            key = f"last_check_feedback_{side}_{kind}"
            if key in prompt_comp["feedback_examples"]:
                ex = prompt_comp["feedback_examples"][key]
                L.append(f"\n**{key}**（{ex.get('sample_id')} turn={ex.get('turn')}，"
                         f"{ex['chars']} chars/{ex['tokens']} tokens，"
                         f"sha16 `{ex['sha16']}`）\n```text\n")
                L.append(ex.get("text") or "")
                L.append("\n```\n")
    L.append("\n")

    # 2. Judgment metrics
    L.append("## 2. 判断效果（A/B/C）\n")
    L.append("| 指标 | A §14.141 | B §14.146 | C §14.147 | B→C | A→C |\n")
    L.append("|---|---:|---:|---:|---:|---:|\n")
    jkeys = [
        ("overall_correct", "总体判对/16"),
        ("overall_abstain", "总体弃权/16"),
        ("real_fp", "真图 FP/4"),
        ("fake_detected", "Fake 检出/12"),
        ("real_abstain", "真图弃权/4"),
        ("fake_abstain", "Fake 弃权/12"),
        ("local_correct", "局部正确/16"),
        ("local_tampered_detected_edited", "编辑图局部 Tampered/8"),
        ("local_fp_unedited", "未编辑局部 FP/8"),
        ("local_edited_abstain", "编辑局部弃权/8"),
        ("local_unedited_abstain", "未编辑局部弃权/8"),
        ("local_unedited_not_correct", "未编辑局部正确 Not tampered/8"),
        ("local_abstain_total", "局部弃权合计/16"),
        ("both_correct", "总体+局部同时正确/16"),
        ("iou_bbox_mean_edited", "mask-bbox IoU（编辑8）"),
        ("iou_pixel_mean_edited", "mask-pixel IoU（编辑8）"),
        ("iou_bbox_hit_01_edited", "bbox IoU≥0.1/8"),
        ("iou_pixel_hit_01_edited", "pixel IoU≥0.1/8"),
        ("iou_bbox_mean_detected", "检出 Tampered 子集 bbox IoU"),
        ("iou_pixel_mean_detected", "检出 Tampered 子集 pixel IoU"),
    ]
    for key, label in jkeys:
        vals = [summary["judgment"][a].get(key) for a in ("A", "B", "C")]
        L.append(f"| {label} | {_fmt(vals[0])} | {_fmt(vals[1])} | "
                 f"{_fmt(vals[2])} | "
                 f"{_fmt_delta(_metric_delta(vals[1], vals[2]))} | "
                 f"{_fmt_delta(_metric_delta(vals[0], vals[2]))} |\n")
    L.append("\n")

    # 3. Autonomy
    L.append("## 3. 自主调查能力（A/B/C）\n")
    L.append("| 指标 | A | B | C | B→C |\n|---|---:|---:|---:|---:|\n")
    def _row(label, a, b, c, delta=None):
        L.append(f"| {label} | {_fmt(a)} | {_fmt(b)} | {_fmt(c)} | "
                 f"{_fmt_delta(delta)} |\n")
    for arm in ("A", "B", "C"):
        pass
    a_auto, b_auto, c_auto = (summary["autonomy"][x] for x in ("A", "B", "C"))
    a_ex, b_ex, c_ex = (summary["autonomy_extra"][x] for x in ("A", "B", "C"))
    for key, label in (
            ("first_verdict_global_measured", "首正式裁决前 global 已测/16"),
            ("first_verdict_local_measured", "首正式裁决前 local 已测/16"),
            ("first_verdict_both_measured", "首正式裁决前两维均已测/16"),
            ("first_verdict_ge2_experts", "首正式裁决前已测≥2专家/16"),
            ("first_verdict_definite_overall_without_global",
             "首裁总体确定但 global 未测"),
            ("first_verdict_definite_local_without_local",
             "首裁局部确定但 local 未测"),
            ("investigation_stage_autonomous_retests_total",
             "调查阶段主动补测次数"),
            ("post_last_check_retests_total", "LAST CHECK 后补测次数"),
            ("last_check_returns_to_investigation_total",
             "LAST CHECK 返回调查次数"),
            ("last_check_rewrite_only_total", "LAST CHECK 纯重写次数"),
            ("pure_verdict_rewrites_total", "纯裁决重写次数"),
            ("finish_investigation_total", "finish_investigation 次数"),
            ("pim_called", "PIM 调用样本数"),
            ("pim_pre_verdict_calls_total", "PIM 首裁前调用次数"),
            ("pim_post_last_check_calls_total", "PIM 首裁后/LAST CHECK 后调用次数"),
    ):
        vals = [summary["autonomy"][x].get(key) for x in ("A", "B", "C")]
        _row(label, vals[0], vals[1], vals[2],
             _metric_delta(vals[1], vals[2]))
    _row("首位专家返回后立即 finish 样本",
         "—", b_ex["first_expert_then_immediate_finish_count"],
         c_ex["first_expert_then_immediate_finish_count"],
         _metric_delta(b_ex["first_expert_then_immediate_finish_count"],
                       c_ex["first_expert_then_immediate_finish_count"]))
    _row("LAST CHECK 返回调查样本",
         "—", b_ex["last_check_returns_samples"],
         c_ex["last_check_returns_samples"],
         _metric_delta(b_ex["last_check_returns_samples"],
                       c_ex["last_check_returns_samples"]))
    _row("LAST CHECK 后补测样本",
         "—", b_ex["post_last_check_retests_samples"],
         c_ex["post_last_check_retests_samples"],
         _metric_delta(b_ex["post_last_check_retests_samples"],
                       c_ex["post_last_check_retests_samples"]))
    _row("PIM 复核返回后调用次数（pim_after_lc_return）",
         "—", b_ex["pim_after_lc_return_calls_total"],
         c_ex["pim_after_lc_return_calls_total"],
         _metric_delta(b_ex["pim_after_lc_return_calls_total"],
                       c_ex["pim_after_lc_return_calls_total"]))
    _row("两位专家已覆盖两维仍调第三位样本",
         "—", b_ex["two_experts_covered_both_then_third_count"],
         c_ex["two_experts_covered_both_then_third_count"],
         _metric_delta(b_ex["two_experts_covered_both_then_third_count"],
                       c_ex["two_experts_covered_both_then_third_count"]))
    for key, label in (
            ("single_expert_samples", "最终单专家样本数"),
            ("double_expert_samples", "最终双专家样本数"),
            ("triple_expert_samples", "最终三专家样本数")):
        vals = [len(summary["autonomy"][x].get(key) or [])
                for x in ("A", "B", "C")]
        _row(label, vals[0], vals[1], vals[2], vals[2] - vals[1])
    L.append("\n- 首调分布：A="
             f"{a_auto['first_tool_distribution']}，B="
             f"{b_auto['first_tool_distribution']}，C="
             f"{c_auto['first_tool_distribution']}。\n")
    L.append("- 首次 finish 时已测专家数分布：B="
             f"{b_auto['initial_finish_measured_tool_count_distribution']}，C="
             f"{c_auto['initial_finish_measured_tool_count_distribution']}；"
             "后续 finish 分布：B="
             f"{b_auto['later_finish_measured_tool_count_distribution']}，C="
             f"{c_auto['later_finish_measured_tool_count_distribution']}。\n")
    L.append("- 首裁前已测局部样本：A="
             f"{a_auto['first_verdict_local_measured']}/16，B="
             f"{b_auto['first_verdict_local_measured']}/16，C="
             f"{c_auto['first_verdict_local_measured']}/16；C 样本="
             f"{[r['sample_id'] for r in per_image if r['C']['first_verdict_local_status'] == 'Measured']}。\n")
    L.append("- 首裁前已测≥2专家：B 样本="
             f"{b_auto['first_verdict_ge2_experts_samples']}；C 样本="
             f"{c_auto['first_verdict_ge2_experts_samples']}。\n")
    L.append("- 首裁局部确定但 local 未测：A="
             f"{a_auto['first_verdict_definite_local_without_local_samples']}；"
             "B="
             f"{b_auto['first_verdict_definite_local_without_local_samples']}；"
             "C="
             f"{c_auto['first_verdict_definite_local_without_local_samples']}。\n")
    L.append("- C 局部标签分布/未测确定分类："
             f"{c_auto['first_verdict_unmeasured_definite_classes']}；"
             "样本明细：\n")
    for x in c_auto["first_verdict_unmeasured_definite_samples"]:
        L.append(f"  - `{x['sample_id']}`：{x['class']} "
                 f"(overall={x['overall']}, local={x['local']}, "
                 f"g={x['global_status']}, l={x['local_status']}, "
                 f"first={x['first_tool']})\n")
    L.append("- C 两位专家已覆盖两维仍调第三位样本："
             f"{c_ex['two_experts_covered_both_then_third']}\n\n")

    # 4. Cost
    L.append("## 4. 成本与稳定性（A/B/C）\n")
    L.append("| 指标 | A | B | C | B→C |\n|---|---:|---:|---:|---:|\n")
    a_cost, b_cost, c_cost = (summary["cost"][x] for x in ("A", "B", "C"))
    for key, label in (
            ("expert_calls_total", "专家调用总数"),
            ("expert_calls_mean", "专家调用均值"),
            ("model_turns_total", "模型轮次总数"),
            ("model_turns_mean", "模型轮次均值"),
            ("format_retries_total", "格式重试"),
            ("truncated_calls_total", "截断调用"),
            ("protocol_violations_total", "协议违规"),
            ("input_tokens_total", "输入 token 合计"),
            ("generated_tokens_total", "输出 token 合计"),
            ("end_to_end_elapsed_s_mean", "端到端耗时均值(s)"),
            ("end_to_end_elapsed_s_p95", "端到端 P95(s)"),
            ("investigation_elapsed_s_mean", "调查耗时均值(s)"),
            ("synthesis_elapsed_s_mean", "synthesis 耗时均值(s)"),
            ("peak_vram_gb_max", "峰值显存(GB)"),
            ("synthesis_completed", "synthesis 完成/16"),
            ("frozen_fields_preserved", "synthesis 冻结字段保持/16"),
            ("evidence_chain_preserved", "证据链保持/16"),
    ):
        vals = [summary["cost"][x].get(key) for x in ("A", "B", "C")]
        _row(label, vals[0], vals[1], vals[2],
             _metric_delta(vals[1], vals[2]))
    for key, label in (
            ("budget_exhausted_samples", "预算耗尽/强制结案样本"),
            ("protocol_failure_samples", "协议失败样本")):
        vals = [len(summary["cost"][x].get(key) or [])
                for x in ("A", "B", "C")]
        _row(label, vals[0], vals[1], vals[2], vals[2] - vals[1])
    L.append(f"| verdict 校验失败（C flag） | 0 | 0 | "
             f"{summary['protocol_audit_C']['verdict_validation_failed_count']} | "
             f"{_fmt_delta(summary['protocol_audit_C']['verdict_validation_failed_count'])} |\n")
    L.append(f"| synthesis 未完成样本 | 0 | 0 | "
             f"{16 - summary['protocol_audit_C']['synthesis_completed']} | "
             f"{_fmt_delta(16 - summary['protocol_audit_C']['synthesis_completed'])} |\n")
    L.append("\n- 阶段轮次：B="
             f"{b_cost['phase_turns_total']}；C={c_cost['phase_turns_total']}。\n")
    L.append("- 阶段输入/输出 token：\n")
    L.append(f"  - B：`{json.dumps(b_cost['phase_model_tokens'], ensure_ascii=False)}`\n")
    L.append(f"  - C：`{json.dumps(c_cost['phase_model_tokens'], ensure_ascii=False)}`\n")
    L.append("\n- C 状态/快照：状态一致 "
             f"{summary['protocol_audit_C']['state_consistent']}/16；协议违规 "
             f"{summary['protocol_audit_C']['protocol_violations_total']}；"
             f"提前 verdict {summary['protocol_audit_C']['early_verdict_protocol_violations']}；"
             f"正式阶段调用/重复 finish 拒绝 "
             f"{summary['protocol_audit_C']['verdict_phase_call_refusals']}/"
             f"{summary['protocol_audit_C']['verdict_phase_finish_refusals']}；"
             f"verdict 校验失败样本 "
             f"{summary['protocol_audit_C']['verdict_validation_failed_samples']}；"
             f"重复调用跳过请求 "
             f"{summary['protocol_audit_C']['duplicate_skipped_call_requests']}"
             f"（{summary['protocol_audit_C']['duplicate_skipped_samples']}）；"
             f"synthesis 状态 {summary['protocol_audit_C']['synthesis_status_distribution']}；"
             f"快照节点 {json.dumps(summary['protocol_audit_C']['snapshot_node_counts'], ensure_ascii=False)}。\n\n")

    # 5. Per-image three-group tables.
    L.append("## 5. 16张逐图三组表\n")
    L.append("说明：表格中首次 finish 理由截断至 140 字符，完整原文见 "
             "`per_image_16.json`、`cases.json`；A 无独立 finish_investigation "
             "阶段。\n")
    for arm in ("A", "B", "C"):
        L.append(f"\n### {arm} 组\n")
        L.append("| 样本 | GT | 首调专家 | 首次 finish 前调用顺序 | "
                 "首次 finish 理由 | 首次正式裁决 | LAST CHECK | 最终调用顺序 | 最终裁决 |\n")
        L.append("|---|---|---|---|---|---|---|---|---|\n")
        for item in per_image:
            sid = item["sample_id"]
            row = item[arm]
            traj = item["trajectory"][arm]
            gt = f"{item['label']}/{item['local_truth']}"
            L.append(
                f"| `{sid}` | {gt} | {_cell(traj['first_tool'])} | "
                f"{_cell(traj['first_finish_pre_order'], 120)} | "
                f"{_cell(traj['first_finish_reason'], 140)} | "
                f"{_cell(traj['first_formal_verdict'])} | "
                f"{_cell(traj['last_check'], 220)} | "
                f"{_cell(traj['final_order'])} | "
                f"{_cell(traj['final_verdict'])} |\n")

    # 6. Focus sample review + excerpts.
    L.append("\n## 6. 重点复查样本与代表原文\n")
    L.append("| 样本 | 重点原因 | A | B | C | B 首次 finish 前 | C 首次 finish 前 | "
             "B 最终顺序 | C 最终顺序 | B 局部 IoU | C 局部 IoU |\n")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|\n")
    for f in summary["focus_outcomes"]:
        L.append(
            f"| `{f['sample_id']}` | {_cell(f['focus_reason'])} | "
            f"{f['A_verdict']} | {f['B_verdict']} | {f['C_verdict']} | "
            f"{_cell('→'.join(f['B_first_finish_pre_order'] or []))} | "
            f"{_cell('→'.join(f['C_first_finish_pre_order'] or []))} | "
            f"{_cell('→'.join(f['B_order']))} | "
            f"{_cell('→'.join(f['C_order']))} | "
            f"{_fmt(f['B_iou_bbox'])}/{_fmt(f['B_iou_pixel'])} | "
            f"{_fmt(f['C_iou_bbox'])}/{_fmt(f['C_iou_pixel'])} |\n")
    L.append("\n### 重点样本简评（A/B/C 轨迹与质量）\n")
    focus_rows = {r["sample_id"]: r for r in per_image}
    for f in summary["focus_outcomes"]:
        sid = f["sample_id"]
        a, b, c = (focus_rows[sid][arm] for arm in ("A", "B", "C"))
        def _ok(x):
            return ("总体✓" if x["overall_correct"] else "总体✗") + "/" + (
                "局部✓" if x["local_correct"] else "局部✗")
        obs = (f"- `{sid}`（{f['label']}/{f['local_truth']}）：A `{f['A_verdict']}`[{_ok(a)}] → "
               f"B `{f['B_verdict']}`[{_ok(b)}] → C `{f['C_verdict']}`[{_ok(c)}]；"
               f"首次 finish 前 B `{'→'.join(f['B_first_finish_pre_order'] or []) or '—'}` → "
               f"C `{'→'.join(f['C_first_finish_pre_order'] or []) or '—'}`；"
               f"LAST CHECK B `{_cell(f['B_last_check'])}` → C `{_cell(f['C_last_check'])}`；"
               f"IoU(bbox/pixel) B {_fmt(f['B_iou_bbox'])}/{_fmt(f['B_iou_pixel'])} → "
               f"C {_fmt(f['C_iou_bbox'])}/{_fmt(f['C_iou_pixel'])}。")
        L.append(obs + "\n")
    L.append("\n")
    # Full excerpts for focus cases (first finish raw + call rationale + feedback).
    for case in cases:
        sid = case["sample_id"]
        if sid not in FOCUS_IDS:
            continue
        L.append(f"\n### 重点样本 `{sid}`\n")
        L.append(f"- 重点原因：{case.get('reason')}\n")
        for arm in ("A", "B", "C"):
            a = case[f"arm_{arm}"]
            L.append(f"- **{arm}**：裁决 `{a.get('verdict')}/"
                     f"{a.get('local_manipulation')}`（overall_correct="
                     f"{a.get('overall_correct')}, local_correct="
                     f"{a.get('local_correct')}）；顺序 "
                     f"`{'→'.join(a.get('executed_order') or []) or '—'}`；"
                     f"调用/轮次 {a['counts'].get('expert_calls')}/"
                     f"{a['counts'].get('model_turns')}；首次 finish 前 "
                     f"`{'→'.join(a.get('first_finish_pre_order') or []) or '—'}`；"
                     f"首次正式裁决 "
                     f"{a['first_formal_verdict'].get('overall')}/"
                     f"{a['first_formal_verdict'].get('local')} "
                     f"(g={a['first_formal_verdict'].get('global_status')}, "
                     f"l={a['first_formal_verdict'].get('local_status')})；"
                     f"LAST CHECK：`{_cell(a.get('last_check_summary') or '—')}`。\n")
        c = case["arm_C"]
        L.append("\n**C 组实际 MLLM 首次 finish 原文**\n```text\n")
        L.append(c.get("first_finish_raw_output") or "（无）")
        L.append("\n```\n")
        L.append("\n**C 组专家调用依据（各 expert_call 轮原始输出）**\n")
        for cr in c.get("call_rationales") or []:
            L.append(f"\n- turn {cr.get('turn')} tool=`{cr.get('tool')}` "
                     f"context={cr.get('context')} phase={cr.get('phase')}\n"
                     "```text\n")
            L.append(cr.get("raw_output") or "")
            L.append("\n```\n")
        L.append("\n**C 组 LAST CHECK 反馈原文**\n")
        for fb in c.get("last_check_feedback_originals") or []:
            L.append(f"\n- round {fb.get('round_id')} turn {fb.get('turn')} "
                     f"mode={fb.get('permission_mode')} "
                     f"types={fb.get('review_types')} "
                     f"allowed_tools={fb.get('allowed_tools')}\n```text\n")
            L.append(fb.get("feedback_text") or "")
            L.append("\n```\n")
        L.append("\n**C 组及 B 组主要证据摘要**\n")
        for arm in ("B", "C"):
            L.append(f"\n- {arm}：`{json.dumps(case[f'arm_{arm}'].get('evidence'), ensure_ascii=False)}`\n")

    # 7. Q&A.
    L.append("\n## 7. 六个问题的数据回答\n")
    q_labels = [
        ("q1_autonomy_increased", "明确两个调查目标后，是否增加首正式裁决前的自主调查？"),
        ("q2_passive_last_check_reduced", "是否降低 LAST CHECK 被动推动调查的比例？"),
        ("q3_single_double_triple_preserved", "是否保留合理的单/双专家结案？"),
        ("q4_detection_local_localization", "新增调查是否改善检测、局部检出与定位？"),
        ("q5_rounds_and_cost", "是否减少 §14.146 额外轮次和推理成本？"),
        ("q6_expand_to_60", "是否值得扩原60图完整回归？"),
    ]
    for i, (key, label) in enumerate(q_labels, 1):
        L.append(f"\n{i}. **{label}**：{six_answers[key]}\n")
    L.append("\n\n## 8. 产物清单\n")
    L.append("- `records.json/jsonl`、`failures.json`、`run_meta.json`、"
             "`samples_16.json`\n- `runs/pilot3/`、`runs/rest13/`（records/run_meta/"
             "traces/run.log）\n- `analysis/report.md`、`summary.json`、"
             "`per_image_16.csv/json`、`cases.json`、`prompt_comparison.json`、"
             "`prompts/`\n")
    return "".join(L)


if __name__ == "__main__":
    raise SystemExit(main())
