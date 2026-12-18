#!/usr/bin/env python3
"""§14.146 deep investigation / formal verdict separation — 16-image analysis.

Combines the pilot3 + rest13 real runs (same configuration, Qwen3-VL-8B Base)
and the extracted §14.141 baseline records for the original 16 representative
samples.  Produces per-image CSV/JSON, summary.json, prompt comparison, case
notes and report.md under sft_data/deep_phased_investigation_14146_20261218/.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

EXP = ROOT / "sft_data/deep_phased_investigation_14146_20261218"
RUN_DIRS = [EXP / "runs" / "pilot3", EXP / "runs" / "rest13"]
OUT = EXP / "analysis"
SAMPLES_PATH = EXP / "samples_16.json"
BASELINE_PATH = EXP / "baseline_16.json"
REPLAY_14145 = (ROOT / "sft_data" / "investigation_state_14145_20261218" /
                "analysis" / "per_sample_14141.json")


def load_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha16(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()[:16]


# ---------------------------------------------------------------------------
# Geometry / truth metrics (same conventions as §14.129 / §14.142)
# ---------------------------------------------------------------------------

def resolve_mask(path: Optional[str]) -> Optional[Path]:
    if not path:
        return None
    p = Path(path)
    if p.is_absolute():
        return p if p.exists() else None
    for base in (ROOT, Path("/root/autodl-tmp/innovation_project_baseline60")):
        q = base / p
        if q.exists():
            return q
    return None


def mask_bbox(path: Optional[str]):
    p = resolve_mask(path)
    if p is None:
        return None
    m = cv2.imread(str(p), cv2.IMREAD_GRAYSCALE)
    if m is None:
        return None
    ys, xs = np.where(m > 0)
    if not len(ys):
        return None
    h, w = m.shape[:2]
    return [ys.min() / h * 1000, xs.min() / w * 1000,
            (ys.max() + 1) / h * 1000, (xs.max() + 1) / w * 1000]


def bbox_iou(a, b) -> float:
    if not a or not b or len(a) != 4 or len(b) != 4:
        return 0.0
    ay0, ax0, ay1, ax1 = [float(x) for x in a]
    by0, bx0, by1, bx1 = [float(x) for x in b]
    inter = max(0.0, min(ay1, by1) - max(ay0, by0)) * max(
        0.0, min(ax1, bx1) - max(ax0, bx0))
    union = ((ay1 - ay0) * (ax1 - ax0)
             + (by1 - by0) * (bx1 - bx0) - inter)
    return inter / union if union > 0 else 0.0


def raster_bbox_iou(bbox, mask_path: Optional[str]) -> float:
    p = resolve_mask(mask_path)
    if p is None or not bbox or len(bbox) != 4:
        return 0.0
    mask = cv2.imread(str(p), cv2.IMREAD_GRAYSCALE)
    if mask is None:
        return 0.0
    h, w = mask.shape[:2]
    y0, x0, y1, x1 = [float(v) for v in bbox]
    pred = np.zeros((h, w), np.uint8)
    ys = max(0, min(h, int(round(y0 / 1000 * h))))
    ye = max(0, min(h, int(round(y1 / 1000 * h))))
    xs = max(0, min(w, int(round(x0 / 1000 * w))))
    xe = max(0, min(w, int(round(x1 / 1000 * w))))
    pred[ys:ye, xs:xe] = 1
    truth = mask > 0
    inter = np.logical_and(pred > 0, truth).sum()
    union = np.logical_or(pred > 0, truth).sum()
    return float(inter / union) if union else 0.0


def mean(vals: Iterable[float]) -> Optional[float]:
    vals = [float(v) for v in vals if v is not None]
    return round(float(np.mean(vals)), 4) if vals else None


def median(vals: Iterable[float]) -> Optional[float]:
    vals = [float(v) for v in vals if v is not None]
    return round(float(np.median(vals)), 4) if vals else None


def p95(vals: Iterable[float]) -> Optional[float]:
    vals = [float(v) for v in vals if v is not None]
    return round(float(np.percentile(vals, 95)), 4) if vals else None


# ---------------------------------------------------------------------------
# Prompt comparison
# ---------------------------------------------------------------------------

def tokenizer_for_counts():
    try:
        from transformers import AutoProcessor
        proc = AutoProcessor.from_pretrained(
            "Qwen/Qwen3-VL-8B-Instruct",
            revision="0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
            local_files_only=True)
        return getattr(proc, "tokenizer", None)
    except Exception:  # noqa: BLE001
        return None


def count_tokens(tokenizer, text: str):
    if tokenizer is None:
        return None
    try:
        encoded = tokenizer(text, add_special_tokens=False)
        ids = (encoded.get("input_ids")
               if hasattr(encoded, "get") else encoded)
        if isinstance(ids, list) and ids and isinstance(ids[0], list):
            ids = ids[0]
        return len(ids)
    except Exception:  # noqa: BLE001
        return None


def prompt_item(tokenizer, text: str) -> dict:
    return {"chars": len(text or ""), "tokens": count_tokens(tokenizer, text),
            "sha16": sha16(text or ""), "text": text or ""}


def build_prompt_comparison(records: List[dict]) -> dict:
    tokenizer = tokenizer_for_counts()
    pp = records[0].get("phase_protocol") or {}
    arts = pp.get("prompt_artifacts") or {}
    items = {}
    for key in ("before_deep_prompt", "investigation_system_prompt",
                "formal_verdict_system_prompt",
                "phase_switch_formal_template",
                "last_check_return_template", "verdict_schema_line"):
        items[key] = prompt_item(tokenizer, (arts.get(key) or {}).get("text") or "")
    deltas = {}
    base = items["before_deep_prompt"]
    for key in ("investigation_system_prompt", "formal_verdict_system_prompt"):
        item = items[key]
        deltas[key] = {
            "chars_delta": item["chars"] - base["chars"],
            "token_delta": (item["tokens"] - base["tokens"]
                            if isinstance(item["tokens"], int)
                            and isinstance(base["tokens"], int) else None),
        }
    examples = {"state_notes": [], "state_note_failure": [],
                "phase_switch": [], "last_check_return": [],
                "early_verdict_refusal": [],
                "verdict_phase_call_refusal": []}
    wanted = {
        "state_note_after_measurement": "state_notes",
        "state_note_after_failure": "state_note_failure",
        "phase_switch_to_formal": "phase_switch",
        "last_check_return_to_investigation": "last_check_return",
        "early_verdict_refusal": "early_verdict_refusal",
        "verdict_phase_call_refusal": "verdict_phase_call_refusal",
    }
    for rec in records:
        for msg in (rec.get("phase_protocol") or {}).get("prompt_messages") or []:
            bucket = wanted.get(msg.get("kind"))
            if not bucket:
                continue
            if len(examples[bucket]) >= 3:
                continue
            examples[bucket].append({
                "sample_id": rec["sample_id"],
                "turn": msg.get("turn"),
                **prompt_item(tokenizer, msg.get("text") or "")})
    return {
        "schema": "deep_phased_14146_prompt_comparison/1",
        "token_count_method": (
            "Qwen3-VL-8B-Instruct processor.tokenizer(text, "
            "add_special_tokens=False) input_ids length; actual conversation "
            "input_stats are recorded per model call separately"),
        "items": items,
        "deltas": deltas,
        "examples": examples,
    }


# ---------------------------------------------------------------------------
# Per-image enrichment
# ---------------------------------------------------------------------------

def classify_unmeasured_definite(verdict: Optional[str], local: Optional[str],
                                 global_status: str, local_status: str,
                                 global_measured: List[str],
                                 local_measured: List[str]) -> Optional[str]:
    """Classify a definite label submitted before a dimension was measured."""
    if verdict in ("Real", "Fake") and global_status != "Measured":
        if (verdict == "Fake" and local_status == "Measured"
                and bool(local_measured) and local == "Tampered"):
            return "local_tampered_supports_fake"
        return "other_unmeasured_global_definite"
    if (local in ("Tampered", "Not tampered")
            and local_status != "Measured"):
        return f"local_{str(local).lower().replace(' ', '_')}_without_local_measurement"
    return None


def enrich_common(rec: dict, sample: dict) -> dict:
    mask_path = sample.get("mask_path")
    edited = bool(mask_path)
    local_truth = "Tampered" if edited else "Not tampered"
    verdict = rec.get("verdict")
    local = rec.get("local_manipulation") or "Uncertain"
    regions = rec.get("suspicious_regions") or []
    pred_bbox = (regions[0].get("bbox")
                 if local == "Tampered" and regions else None)
    mb = mask_bbox(mask_path) if edited else None
    iou_bbox = round(bbox_iou(pred_bbox, mb), 4) if edited else None
    iou_pixel = (round(raster_bbox_iou(pred_bbox, mask_path), 4)
                 if edited else None)
    order = list(rec.get("executed_order") or [])
    first = rec.get("first_tool") or (order[0] if order else None)
    overall_correct = bool(verdict == sample.get("label"))
    local_correct = bool(local == local_truth)
    return {
        "sample_id": sample["sample_id"],
        "dataset": sample.get("dataset"),
        "group": sample.get("group"),
        "class": sample.get("class"),
        "label": sample.get("label"),
        "whole_image_generation_truth": sample.get("whole_image_generation"),
        "local_truth": local_truth,
        "edited": edited,
        "mask_path": mask_path,
        "verdict": verdict,
        "local_manipulation": local,
        "overall_correct": overall_correct,
        "overall_abstain": verdict == "Uncertain",
        "local_correct": local_correct,
        "both_correct": bool(overall_correct and local_correct),
        "real_fp": bool(sample.get("label") == "Real" and verdict == "Fake"),
        "local_tampered_edited": bool(edited and local == "Tampered"),
        "local_fp_unedited": bool(not edited and local == "Tampered"),
        "local_abstain_edited": bool(edited and local == "Uncertain"),
        "local_abstain_unedited": bool(not edited and local == "Uncertain"),
        "local_not_correct_unedited": bool(not edited and local == "Not tampered"),
        "pred_bbox": pred_bbox,
        "mask_bbox": [round(v, 2) for v in mb] if mb else None,
        "iou_bbox": iou_bbox,
        "iou_pixel": iou_pixel,
        "first_tool": first,
        "executed_order": order,
        "expert_calls": int(rec.get("expert_calls") or len(order)),
        "model_turns": int(rec.get("model_turns") or rec.get("model_turn_count") or 0),
        "pim_called": bool(rec.get("pim_called") or "pim" in order),
        "halting_reason": rec.get("halting_reason"),
        "verdict_status": (rec.get("verdict_status")
                           or (rec.get("counters") or {}).get("verdict_status")),
        "report": rec.get("report") or "",
        "reasoning": rec.get("reasoning") or "",
        "certainty": rec.get("certainty"),
        "suspicious_regions": regions,
        "trace_path": rec.get("trace_path"),
    }


def enrich_a(rec: dict, sample: dict, replay: dict) -> dict:
    row = enrich_common(rec, sample)
    fv = replay.get("first_verdict") or {}
    g_status = fv.get("global_status")
    l_status = fv.get("local_status")
    g_tools = list(fv.get("global_measured_tools") or [])
    l_tools = list(fv.get("local_measured_tools") or [])
    all_tools = list(dict.fromkeys(g_tools + l_tools))
    overall = fv.get("overall")
    local = fv.get("local")
    unmeasured_class = classify_unmeasured_definite(
        overall, local, g_status, l_status, g_tools, l_tools)
    events = replay.get("call_events") or []
    pim_events = [e for e in events if e.get("tool") == "pim" and e.get("executed")]
    calls = replay.get("category_executed") or {}
    retest = {
        "first_calls": int(replay.get("first_calls") or 0),
        "post_last_check_retest_calls": int(
            replay.get("post_last_check_retest_calls") or 0),
        "autonomous_followup_before_verdict_calls": int(
            replay.get("autonomous_followup_before_verdict_calls") or 0),
        "autonomous_retest_after_verdict_calls": int(
            replay.get("autonomous_retest_after_verdict_calls") or 0),
        "call_categories": calls,
        "pim_calls": len(pim_events),
        "pim_post_last_check_calls": sum(
            1 for e in pim_events
            if e.get("category") == "post_last_check_retest"),
        "pim_pre_verdict_calls": sum(
            1 for e in pim_events
            if e.get("category") == "first" or e.get("prior_verdicts") == 0),
        "pim_other_post_verdict_calls": sum(
            1 for e in pim_events
            if e.get("category") not in (
                "first", "post_last_check_retest")
            and int(e.get("prior_verdicts") or 0) > 0),
        "pim_events": pim_events,
    }
    row.update({
        "first_verdict_turn": fv.get("turn_index"),
        "first_verdict_overall": overall,
        "first_verdict_local": local,
        "first_verdict_global_status": g_status,
        "first_verdict_local_status": l_status,
        "first_verdict_global_measured_tools": g_tools,
        "first_verdict_local_measured_tools": l_tools,
        "first_verdict_both_measured": bool(
            g_status == "Measured" and l_status == "Measured"),
        "first_verdict_distinct_measured_experts": len(all_tools),
        "first_verdict_ge2_experts": len(all_tools) >= 2,
        "first_verdict_unmeasured_definite_class": unmeasured_class,
        "first_verdict_definite_overall_without_global": bool(
            overall in ("Real", "Fake") and g_status != "Measured"),
        "first_verdict_definite_local_without_local": bool(
            local in ("Tampered", "Not tampered") and l_status != "Measured"),
        "finish_count": 0,
        "finish_reasons": [],
        "formal_verdict_count": len(replay.get("verdict_history") or []),
        "investigation_stage_calls": int(replay.get("first_calls") or 0) + int(
            replay.get("autonomous_followup_before_verdict_calls") or 0),
        "investigation_stage_autonomous_retests": int(
            replay.get("autonomous_followup_before_verdict_calls") or 0),
        "post_last_check_retests": int(
            replay.get("post_last_check_retest_calls") or 0),
        "last_check_returns_to_investigation": None,
        "last_check_rewrite_only": None,
        "pure_verdict_rewrites": 0,
        "early_verdict_protocol_violations": 0,
        "verdict_phase_call_refusals": 0,
        "verdict_phase_finish_refusals": 0,
        "forced_conclusion_count": 0,
        "turn_counts": {"model_turn_count_final": int(
            rec.get("model_turns") or 0)},
        "phase_transitions": [],
        "pim_calls": len(pim_events),
        "pim_pre_verdict_calls": retest["pim_pre_verdict_calls"],
        "pim_post_last_check_calls": retest["pim_post_last_check_calls"],
        "pim_other_post_verdict_calls": retest[
            "pim_other_post_verdict_calls"],
        "pim_events": pim_events,
        "retests": retest,
        "last_check_checks_count": len(rec.get("last_check_checks") or []),
        "last_check_checks_kinds": [
            c.get("kind") for c in (rec.get("last_check_checks") or [])],
        "review_summary": rec.get("review_action_permission_audit_summary") or {},
        "format_retries": rec.get("format_retries"),
        "truncated_calls": rec.get("truncated_calls"),
        "protocol_violations": rec.get("protocol_violations"),
        "input_tokens": rec.get("input_tokens"),
        "generated_tokens": rec.get("generated_tokens"),
        "investigation_elapsed_s": rec.get("investigation_elapsed_s"),
        "synthesis_elapsed_s": rec.get("synthesis_elapsed_s"),
        "end_to_end_elapsed_s": rec.get("end_to_end_elapsed_s"),
        "elapsed_s": rec.get("elapsed_s"),
        "synthesis_status": rec.get("synthesis_status"),
        "frozen_fields_preserved": rec.get("synthesis_frozen_fields_preserved"),
        "evidence_chain_preserved": rec.get("synthesis_evidence_chain_preserved"),
        "peak_vram_gb": rec.get("peak_vram_gb"),
        "suffix_evidence_ids": [
            t.get("evidence_id") for t in (rec.get("tool_status") or {}).get(
                "measured", []) if t.get("evidence_id")],
    })
    return row


def enrich_b(rec: dict, sample: dict) -> dict:
    row = enrich_common(rec, sample)
    pp = rec.get("phase_protocol") or {}
    snaps = rec.get("investigation_snapshots") or []
    finish_events = rec.get("finish_investigation") or []
    formal_snaps = [s for s in snaps if s.get("node") == "formal_verdict"]
    first_formal = formal_snaps[0] if formal_snaps else None
    if first_formal:
        fg = first_formal.get("global_investigation") or {}
        fl = first_formal.get("local_investigation") or {}
        g_status = fg.get("status")
        l_status = fl.get("status")
        g_tools = list(fg.get("measured_tools") or [])
        l_tools = list(fl.get("measured_tools") or [])
        all_tools = list(dict.fromkeys(g_tools + l_tools))
        overall = first_formal.get("candidate_verdict")
        local = first_formal.get("candidate_local_manipulation")
        f_turn = first_formal.get("model_turn")
        unmeasured_class = classify_unmeasured_definite(
            overall, local, g_status, l_status, g_tools, l_tools)
    else:
        g_status = l_status = None
        g_tools, l_tools = [], []
        all_tools = []
        overall = local = f_turn = None
        unmeasured_class = None
    turn_records = rec.get("phase_turn_records") or pp.get("turn_records") or []
    pim_calls = [
        tr for tr in turn_records
        if tr.get("action_type") == "expert_call" and tr.get("tool") == "pim"
        and tr.get("call_outcome", "measured") == "measured"]
    pim_events = [{
        "turn": tr.get("turn"), "phase": tr.get("phase"),
        "context": tr.get("context"), "tool": tr.get("tool"),
        "call_outcome": tr.get("call_outcome"),
    } for tr in pim_calls]
    pim_before_first = [
        e for e in pim_events
        if f_turn is not None and e["turn"] is not None
        and int(e["turn"]) < int(f_turn)]
    pim_post_last_check = [
        e for e in pim_events
        if f_turn is not None and e["turn"] is not None
        and int(e["turn"]) > int(f_turn)]
    # PIM adoption: called + final reasoning/report mentions PIM + final local.
    text_final = f"{rec.get('reasoning') or ''} {rec.get('report') or ''}"
    pim_mentioned = bool(pim_events) and ("pim" in text_final.lower())
    retest = {
        "first_calls": pp.get("investigation_stage_first_calls", 0),
        "investigation_stage_calls": pp.get("investigation_stage_calls", 0),
        "investigation_stage_autonomous_retests": pp.get(
            "investigation_stage_autonomous_retests", 0),
        "post_last_check_retests": pp.get("post_last_check_retests", 0),
        "last_check_returns_to_investigation": pp.get(
            "last_check_returns_to_investigation", 0),
        "last_check_rewrite_only": pp.get("last_check_rewrite_only", 0),
        "pure_verdict_rewrites": pp.get("pure_verdict_rewrites", 0),
        "formal_verdict_count": pp.get("formal_verdict_count", 0),
        "early_verdict_protocol_violations": pp.get(
            "early_verdict_protocol_violations", 0),
        "verdict_phase_call_refusals": pp.get(
            "verdict_phase_call_refusals", 0),
        "verdict_phase_finish_refusals": pp.get(
            "verdict_phase_finish_refusals", 0),
        "forced_conclusion_count": pp.get("forced_conclusion_count", 0),
        "pim_calls": len(pim_events),
        "pim_before_first_formal_verdict": len(pim_before_first),
        "pim_post_last_check_calls": len(pim_post_last_check),
    }
    row.update({
        "first_verdict_turn": f_turn,
        "first_verdict_overall": overall,
        "first_verdict_local": local,
        "first_verdict_global_status": g_status,
        "first_verdict_local_status": l_status,
        "first_verdict_global_measured_tools": g_tools,
        "first_verdict_local_measured_tools": l_tools,
        "first_verdict_both_measured": bool(
            g_status == "Measured" and l_status == "Measured"),
        "first_verdict_distinct_measured_experts": len(all_tools),
        "first_verdict_ge2_experts": len(all_tools) >= 2,
        "first_verdict_unmeasured_definite_class": unmeasured_class,
        "first_verdict_definite_overall_without_global": bool(
            overall in ("Real", "Fake") and g_status != "Measured"),
        "first_verdict_definite_local_without_local": bool(
            local in ("Tampered", "Not tampered") and l_status != "Measured"),
        "first_formal_verdict_snapshot": first_formal,
        "finish_count": len(finish_events),
        "finish_reasons": [{
            "turn": f.get("turn"), "reason": f.get("reason"),
            "global_status": f.get("global_status"),
            "local_status": f.get("local_status"),
            "evidence_count": f.get("evidence_count"),
            "measured_tools": f.get("measured_tools"),
            "had_pending_review": f.get("had_pending_review"),
        } for f in finish_events],
        "formal_verdict_count": pp.get("formal_verdict_count", 0),
        "investigation_stage_calls": pp.get("investigation_stage_calls", 0),
        "investigation_stage_autonomous_retests": pp.get(
            "investigation_stage_autonomous_retests", 0),
        "post_last_check_retests": pp.get("post_last_check_retests", 0),
        "last_check_returns_to_investigation": pp.get(
            "last_check_returns_to_investigation", 0),
        "last_check_rewrite_only": pp.get("last_check_rewrite_only", 0),
        "pure_verdict_rewrites": pp.get("pure_verdict_rewrites", 0),
        "early_verdict_protocol_violations": pp.get(
            "early_verdict_protocol_violations", 0),
        "verdict_phase_call_refusals": pp.get(
            "verdict_phase_call_refusals", 0),
        "verdict_phase_finish_refusals": pp.get(
            "verdict_phase_finish_refusals", 0),
        "forced_conclusion_count": pp.get("forced_conclusion_count", 0),
        "turn_counts": pp.get("turn_counts") or {},
        "phase_transitions": pp.get("phase_transitions") or [],
        "phase_turn_records": turn_records,
        "phase_model_stats": rec.get("phase_model_stats") or {},
        "pim_calls": len(pim_events),
        "pim_pre_verdict_calls": len(pim_before_first),
        "pim_post_last_check_calls": len(pim_post_last_check),
        "pim_events": pim_events,
        "pim_mentioned_final": pim_mentioned,
        "pim_adoption": {
            "called": bool(pim_events),
            "timing_pre_first_formal": len(pim_before_first),
            "timing_post_last_check": len(pim_post_last_check),
            "first_formal_overall": overall,
            "first_formal_local": local,
            "final_overall": row["verdict"],
            "final_local": row["local_manipulation"],
            "first_to_final_changed": bool(
                f_turn is not None and (
                    overall != row["verdict"]
                    or local != row["local_manipulation"])),
            "mentioned_in_final_text": pim_mentioned,
        },
        "pim_adoption_note": (
            f"called={len(pim_events)}, pre_first={len(pim_before_first)}, "
            f"post_lc={len(pim_post_last_check)}, first_local={local}, "
            f"final_local={row['local_manipulation']}, "
            f"mentioned_final={pim_mentioned}"),
        "retests": retest,
        "last_check_checks_count": len(rec.get("last_check_checks") or []),
        "last_check_checks_kinds": [
            c.get("kind") for c in (rec.get("last_check_checks") or [])],
        "review_summary": rec.get("review_action_permission_audit_summary") or {},
        "format_retries": rec.get("format_retries"),
        "truncated_calls": rec.get("truncated_calls"),
        "protocol_violations": rec.get("protocol_violations"),
        "input_tokens": rec.get("input_tokens"),
        "generated_tokens": rec.get("generated_tokens"),
        "investigation_elapsed_s": rec.get("investigation_elapsed_s"),
        "synthesis_elapsed_s": rec.get("synthesis_elapsed_s"),
        "end_to_end_elapsed_s": rec.get("end_to_end_elapsed_s"),
        "elapsed_s": rec.get("elapsed_s"),
        "synthesis_status": rec.get("synthesis_status"),
        "frozen_fields_preserved": rec.get("synthesis_frozen_fields_preserved"),
        "evidence_chain_preserved": rec.get("synthesis_evidence_chain_preserved"),
        "peak_vram_gb": rec.get("peak_vram_gb"),
        "state_consistency": (rec.get("investigation_state") or {}).get(
            "consistency"),
        "snapshot_node_counts": dict(Counter(
            s.get("node") for s in snaps)),
        "snapshot_total": len(snaps),
        "final_state_summary": pp.get("final_state_summary"),
        "prompt_artifact_hashes": {
            k: {"chars": (v or {}).get("chars"),
                "sha16": (v or {}).get("sha16")}
            for k, v in (pp.get("prompt_artifacts") or {}).items()
            if isinstance(v, dict)},
    })
    return row


# ---------------------------------------------------------------------------
# Aggregates
# ---------------------------------------------------------------------------

def judgment_metrics(rows: List[dict]) -> dict:
    n = len(rows)
    edited = [r for r in rows if r["edited"]]
    unedited = [r for r in rows if not r["edited"]]
    return {
        "n": n,
        "edited_n": len(edited),
        "unedited_n": len(unedited),
        "overall_correct": sum(r["overall_correct"] for r in rows),
        "overall_accuracy_denominator_n": round(
            sum(r["overall_correct"] for r in rows) / n, 4) if n else None,
        "overall_abstain": sum(r["overall_abstain"] for r in rows),
        "real_n": sum(r["label"] == "Real" for r in rows),
        "real_correct": sum(r["label"] == "Real" and r["verdict"] == "Real"
                            for r in rows),
        "real_fp": sum(r["real_fp"] for r in rows),
        "real_abstain": sum(r["label"] == "Real" and r["verdict"] == "Uncertain"
                            for r in rows),
        "fake_n": sum(r["label"] == "Fake" for r in rows),
        "fake_detected": sum(r["label"] == "Fake" and r["verdict"] == "Fake"
                             for r in rows),
        "fake_abstain": sum(r["label"] == "Fake" and r["verdict"] == "Uncertain"
                            for r in rows),
        "local_correct": sum(r["local_correct"] for r in rows),
        "local_tampered_detected_edited": sum(
            r["local_tampered_edited"] for r in edited),
        "local_edited_abstain": sum(r["local_abstain_edited"] for r in edited),
        "local_edited_fn_not_tampered": sum(
            r["edited"] and r["local_manipulation"] == "Not tampered"
            for r in rows),
        "local_fp_unedited": sum(r["local_fp_unedited"] for r in unedited),
        "local_unedited_abstain": sum(
            r["local_abstain_unedited"] for r in unedited),
        "local_unedited_not_correct": sum(
            r["local_not_correct_unedited"] for r in unedited),
        "local_abstain_total": sum(
            r["local_abstain_edited"] or r["local_abstain_unedited"]
            for r in rows),
        "both_correct": sum(r["both_correct"] for r in rows),
        "iou_bbox_mean_edited": mean(
            [r["iou_bbox"] if r["iou_bbox"] is not None else 0.0
             for r in edited]),
        "iou_pixel_mean_edited": mean(
            [r["iou_pixel"] if r["iou_pixel"] is not None else 0.0
             for r in edited]),
        "iou_bbox_hit_01_edited": sum(
            (r["iou_bbox"] or 0) >= 0.1 for r in edited),
        "iou_pixel_hit_01_edited": sum(
            (r["iou_pixel"] or 0) >= 0.1 for r in edited),
        "iou_bbox_mean_detected": mean(
            [r["iou_bbox"] for r in edited
             if r["local_manipulation"] == "Tampered"]),
        "iou_pixel_mean_detected": mean(
            [r["iou_pixel"] for r in edited
             if r["local_manipulation"] == "Tampered"]),
        "protocol_failures": sum(
            r.get("verdict_status") in (
                "no_parseable_conclusion", "verdict_validation_failed")
            for r in rows),
        "verdict_validation_failed": sum(
            bool(r.get("verdict_status") == "verdict_validation_failed")
            for r in rows),
    }


def autonomy_metrics(rows: List[dict], arm: str) -> dict:
    first_tools = Counter(r["first_tool"] for r in rows)
    return {
        "first_tool_distribution": {
            k: first_tools.get(k, 0) for k in ("probe", "trufor", "pim", None)},
        "first_verdict_global_measured": sum(
            r["first_verdict_global_status"] == "Measured" for r in rows),
        "first_verdict_local_measured": sum(
            r["first_verdict_local_status"] == "Measured" for r in rows),
        "first_verdict_both_measured": sum(
            r["first_verdict_both_measured"] for r in rows),
        "first_verdict_both_measured_samples": [
            r["sample_id"] for r in rows if r["first_verdict_both_measured"]],
        "first_verdict_ge2_experts": sum(
            r["first_verdict_ge2_experts"] for r in rows),
        "first_verdict_ge2_experts_samples": [
            r["sample_id"] for r in rows if r["first_verdict_ge2_experts"]],
        "first_verdict_definite_overall_without_global": sum(
            r["first_verdict_definite_overall_without_global"] for r in rows),
        "first_verdict_definite_overall_without_global_samples": [
            r["sample_id"] for r in rows
            if r["first_verdict_definite_overall_without_global"]],
        "first_verdict_definite_local_without_local": sum(
            r["first_verdict_definite_local_without_local"] for r in rows),
        "first_verdict_definite_local_without_local_samples": [
            r["sample_id"] for r in rows
            if r["first_verdict_definite_local_without_local"]],
        "first_verdict_unmeasured_definite_classes": dict(Counter(
            r["first_verdict_unmeasured_definite_class"] for r in rows
            if r["first_verdict_unmeasured_definite_class"])),
        "first_verdict_unmeasured_definite_samples": [
            {"sample_id": r["sample_id"],
             "class": r["first_verdict_unmeasured_definite_class"],
             "overall": r["first_verdict_overall"],
             "local": r["first_verdict_local"],
             "global_status": r["first_verdict_global_status"],
             "local_status": r["first_verdict_local_status"],
             "first_tool": r["first_tool"],
             "trace_path": r["trace_path"]}
            for r in rows if r["first_verdict_unmeasured_definite_class"]],
        "investigation_stage_autonomous_retests_total": sum(
            int(r.get("investigation_stage_autonomous_retests") or 0)
            for r in rows),
        "investigation_stage_autonomous_retests_samples": [
            {"sample_id": r["sample_id"],
             "count": r.get("investigation_stage_autonomous_retests")}
            for r in rows if (r.get("investigation_stage_autonomous_retests") or 0)],
        "post_last_check_retests_total": sum(
            int(r.get("post_last_check_retests") or 0) for r in rows),
        "post_last_check_retests_samples": [
            {"sample_id": r["sample_id"],
             "count": r.get("post_last_check_retests")}
            for r in rows if (r.get("post_last_check_retests") or 0)],
        "formal_verdict_count_total": sum(
            int(r.get("formal_verdict_count") or 0) for r in rows),
        "pure_verdict_rewrites_total": sum(
            int(r.get("pure_verdict_rewrites") or 0) for r in rows),
        "last_check_returns_to_investigation_total": sum(
            int(r.get("last_check_returns_to_investigation") or 0)
            for r in rows if r.get("last_check_returns_to_investigation") is not None),
        "last_check_rewrite_only_total": sum(
            int(r.get("last_check_rewrite_only") or 0) for r in rows
            if r.get("last_check_rewrite_only") is not None),
        "last_check_checks_samples": sum(
            bool(r.get("last_check_checks_count")) for r in rows),
        "last_check_checks_total": sum(
            int(r.get("last_check_checks_count") or 0) for r in rows),
        "last_check_check_kinds": dict(Counter(
            k for r in rows for k in (r.get("last_check_checks_kinds") or []))),
        "finish_investigation_total": sum(
            int(r.get("finish_count") or 0) for r in rows),
        "finish_investigation_samples": sum(
            bool(r.get("finish_count")) for r in rows),
        "finish_measured_tool_count_distribution": dict(Counter(
            len((f.get("measured_tools") or {}).get("global") or []) +
            len((f.get("measured_tools") or {}).get("local") or [])
            for r in rows for f in (r.get("finish_reasons") or []))),
        "initial_finish_measured_tool_count_distribution": dict(Counter(
            len((f.get("measured_tools") or {}).get("global") or []) +
            len((f.get("measured_tools") or {}).get("local") or [])
            for r in rows if (r.get("finish_reasons") or [])
            for f in [r["finish_reasons"][0]])),
        "later_finish_measured_tool_count_distribution": dict(Counter(
            len((f.get("measured_tools") or {}).get("global") or []) +
            len((f.get("measured_tools") or {}).get("local") or [])
            for r in rows for f in (r.get("finish_reasons") or [])[1:])),
        "expert_count_distribution": dict(Counter(
            len(r["executed_order"]) for r in rows)),
        "single_expert_samples": [r["sample_id"] for r in rows
                                  if len(r["executed_order"]) == 1],
        "double_expert_samples": [r["sample_id"] for r in rows
                                  if len(r["executed_order"]) == 2],
        "triple_expert_samples": [r["sample_id"] for r in rows
                                  if len(r["executed_order"]) == 3],
        "pim_called": sum(r["pim_called"] for r in rows),
        "pim_pre_verdict_calls_total": sum(
            int(r.get("pim_pre_verdict_calls") or 0) for r in rows),
        "pim_post_last_check_calls_total": sum(
            int(r.get("pim_post_last_check_calls") or 0) for r in rows),
        "pim_other_post_verdict_calls_total": sum(
            int(r.get("pim_other_post_verdict_calls") or 0) for r in rows),
        "pim_samples": [r["sample_id"] for r in rows if r["pim_called"]],
        "early_verdict_protocol_violations": sum(
            int(r.get("early_verdict_protocol_violations") or 0) for r in rows),
        "verdict_phase_call_refusals": sum(
            int(r.get("verdict_phase_call_refusals") or 0) for r in rows),
        "verdict_phase_finish_refusals": sum(
            int(r.get("verdict_phase_finish_refusals") or 0) for r in rows),
        "forced_conclusion_count": sum(
            int(r.get("forced_conclusion_count") or 0) for r in rows),
    }


def cost_metrics(rows: List[dict], arm: str) -> dict:
    phase_turns = {"investigation": 0, "verdict": 0, "review": 0,
                   "review_verdict": 0, "review_investigation": 0,
                   "formal_verdict_context": 0, "forced_conclusion": 0}
    phase_tokens: Dict[str, dict] = {}
    for r in rows:
        tc = r.get("turn_counts") or {}
        phase_turns["investigation"] += int(tc.get("investigation_turns") or 0)
        phase_turns["verdict"] += int(tc.get("formal_verdict_turns") or 0)
        phase_turns["review"] += int(tc.get("review_turns") or 0)
        phase_turns["review_verdict"] += int(tc.get("review_verdict_turns") or 0)
        phase_turns["review_investigation"] += int(
            tc.get("review_investigation_turns") or 0)
        phase_turns["formal_verdict_context"] += int(
            tc.get("formal_verdict_context_turns") or 0)
        phase_turns["forced_conclusion"] += int(
            tc.get("forced_conclusion_turns") or 0)
        for key, val in (r.get("phase_model_stats") or {}).items():
            bucket = phase_tokens.setdefault(key, {
                "calls": 0, "input_tokens": 0, "generated_tokens": 0,
                "retries": 0, "truncated": 0})
            for field in bucket:
                bucket[field] += int(val.get(field) or 0)
    elapsed_keys = ("elapsed_s", "investigation_elapsed_s", "synthesis_elapsed_s",
                    "end_to_end_elapsed_s")
    out = {
        "expert_calls_total": sum(r["expert_calls"] for r in rows),
        "expert_calls_mean": round(
            sum(r["expert_calls"] for r in rows) / len(rows), 3) if rows else None,
        "expert_calls_distribution": dict(Counter(
            r["expert_calls"] for r in rows)),
        "model_turns_total": sum(r["model_turns"] for r in rows),
        "model_turns_mean": round(
            sum(r["model_turns"] for r in rows) / len(rows), 3) if rows else None,
        "model_turns_distribution": dict(Counter(
            r["model_turns"] for r in rows)),
        "phase_turns_total": phase_turns,
        "phase_turns_mean": {
            k: round(v / len(rows), 3) if rows else None
            for k, v in phase_turns.items()},
        "phase_model_tokens": phase_tokens,
        "format_retries_total": sum(
            int(r.get("format_retries") or 0) for r in rows),
        "format_retries_samples": [
            {"sample_id": r["sample_id"], "count": r.get("format_retries")}
            for r in rows if int(r.get("format_retries") or 0)],
        "truncated_calls_total": sum(
            int(r.get("truncated_calls") or 0) for r in rows),
        "protocol_violations_total": sum(
            int(r.get("protocol_violations") or 0) for r in rows),
        "budget_exhausted_samples": [
            r["sample_id"] for r in rows
            if r.get("halting_reason") == "budget_exhausted"
            or int(r.get("forced_conclusion_count") or 0) > 0],
        "protocol_failure_samples": [
            r["sample_id"] for r in rows
            if r.get("verdict_status") in (
                "no_parseable_conclusion", "verdict_validation_failed")],
        "input_tokens_total": sum(
            int(r.get("input_tokens") or 0) for r in rows),
        "input_tokens_mean": round(
            sum(int(r.get("input_tokens") or 0) for r in rows) / len(rows), 1)
            if rows else None,
        "generated_tokens_total": sum(
            int(r.get("generated_tokens") or 0) for r in rows),
        "generated_tokens_mean": round(
            sum(int(r.get("generated_tokens") or 0) for r in rows) / len(rows), 1)
            if rows else None,
        "peak_vram_gb_max": max(
            (float(r.get("peak_vram_gb") or 0) for r in rows), default=0.0),
        "state_consistency_consistent": sum(
            bool((r.get("state_consistency") or {}).get("consistent"))
            for r in rows),
        "snapshot_nodes_total": {
            k: sum(int((r.get("snapshot_node_counts") or {}).get(k, 0))
                   for r in rows)
            for k in ("initial", "expert_call_before", "expert_call_after",
                      "finish_investigation",
                      "finish_investigation_phase_switch",
                      "formal_verdict", "last_check_feedback",
                      "last_check_return_to_investigation",
                      "forced_conclusion_phase_switch", "final_closure")},
        "synthesis_completed": sum(
            r.get("synthesis_status") == "completed" for r in rows),
        "frozen_fields_preserved": sum(
            bool(r.get("frozen_fields_preserved")) for r in rows),
        "evidence_chain_preserved": sum(
            bool(r.get("evidence_chain_preserved")) for r in rows),
    }
    for key in elapsed_keys:
        vals = [float(r.get(key) or 0) for r in rows]
        out[f"{key}_sum"] = round(sum(vals), 2)
        out[f"{key}_mean"] = mean(vals)
        out[f"{key}_median"] = median(vals)
        out[f"{key}_p95"] = p95(vals)
    return out


# ---------------------------------------------------------------------------
# Case extraction
# ---------------------------------------------------------------------------

def load_trace(rec: dict) -> dict:
    p = rec.get("trace_path")
    if not p:
        return {}
    pp = Path(p)
    if not pp.is_absolute():
        pp = ROOT / pp
    return load_json(pp) if pp.exists() else {}


def raw_model_turns(trace: dict) -> List[dict]:
    calls = ((trace.get("metadata") or {}).get("model_calls") or [])
    out = []
    seen = set()
    for c in calls:
        turn = c.get("turn")
        if turn in seen:
            continue
        seen.add(turn)
        out.append({
            "turn": turn,
            "protocol_mode": c.get("protocol_mode"),
            "valid": c.get("valid"),
            "format_error": c.get("format_error"),
            "raw_output": c.get("raw_output"),
            "input_tokens": (c.get("input_stats") or {}).get("input_tokens"),
            "generated_tokens": (c.get("generation_stats") or {}).get(
                "generated_tokens"),
        })
    return out


def evidence_summary(trace: dict) -> List[dict]:
    out = []
    for token in trace.get("evidence_chain") or []:
        if token.get("status") == "failed":
            out.append({
                "evidence_id": token.get("evidence_id"),
                "source": token.get("source"),
                "tool": token.get("call_id"),
                "status": "failed",
                "failure_kind": token.get("failure_kind"),
            })
            continue
        cands = token.get("candidate_regions") or []
        top = []
        for c in cands[:2]:
            if not isinstance(c, dict):
                continue
            top.append({
                "candidate_id": c.get("candidate_id"),
                "bbox": c.get("bbox_normalized_1000"),
                "sources": c.get("sources"),
                "mean_response": c.get("mean_response"),
                "reliability": c.get("reliability"),
                "area_fraction": c.get("area_fraction"),
                "strong_candidate": c.get("strong_candidate"),
                "strength_basis": c.get("strength_basis"),
            })
        out.append({
            "evidence_id": token.get("evidence_id"),
            "source": token.get("source"),
            "tool": token.get("call_id"),
            "status": token.get("status", "measured"),
            "raw_metric": token.get("raw_metric"),
            "strength": token.get("strength"),
            "support": token.get("support"),
            "map_stats": token.get("map_stats"),
            "top_candidates": top,
        })
    return out


def case_record(sample: dict, a_row: dict, b_row: dict,
                a_rec: dict, b_rec: dict, reason: str) -> dict:
    a_trace = load_trace(a_rec)
    b_trace = load_trace(b_rec)
    return {
        "sample_id": sample["sample_id"],
        "dataset": sample.get("dataset"),
        "label": sample.get("label"),
        "local_truth": a_row["local_truth"],
        "reason": reason,
        "arm_A": {
            "verdict": a_row["verdict"],
            "local_manipulation": a_row["local_manipulation"],
            "overall_correct": a_row["overall_correct"],
            "local_correct": a_row["local_correct"],
            "both_correct": a_row["both_correct"],
            "executed_order": a_row["executed_order"],
            "first_tool": a_row["first_tool"],
            "first_verdict_state": {
                "overall": a_row["first_verdict_overall"],
                "local": a_row["first_verdict_local"],
                "global_status": a_row["first_verdict_global_status"],
                "local_status": a_row["first_verdict_local_status"],
                "global_measured_tools": a_row[
                    "first_verdict_global_measured_tools"],
                "local_measured_tools": a_row[
                    "first_verdict_local_measured_tools"],
            },
            "last_check_checks": a_row.get("last_check_checks_kinds"),
            "post_last_check_retests": a_row["post_last_check_retests"],
            "model_turns": a_row["model_turns"],
            "raw_turns": raw_model_turns(a_trace),
            "evidence": evidence_summary(a_trace),
            "final_report": a_row["report"],
            "final_reasoning": a_row["reasoning"],
            "trace_path": a_row["trace_path"],
        },
        "arm_B": {
            "verdict": b_row["verdict"],
            "local_manipulation": b_row["local_manipulation"],
            "overall_correct": b_row["overall_correct"],
            "local_correct": b_row["local_correct"],
            "both_correct": b_row["both_correct"],
            "executed_order": b_row["executed_order"],
            "first_tool": b_row["first_tool"],
            "finish_reasons": b_row["finish_reasons"],
            "first_formal_verdict_state": {
                "overall": b_row["first_verdict_overall"],
                "local": b_row["first_verdict_local"],
                "global_status": b_row["first_verdict_global_status"],
                "local_status": b_row["first_verdict_local_status"],
                "global_measured_tools": b_row[
                    "first_verdict_global_measured_tools"],
                "local_measured_tools": b_row[
                    "first_verdict_local_measured_tools"],
                "turn": b_row["first_verdict_turn"],
            },
            "phase_transitions": b_row["phase_transitions"],
            "last_check_checks": b_row.get("last_check_checks_kinds"),
            "phase_turn_records": b_row.get("phase_turn_records"),
            "counts": {
                "investigation_stage_autonomous_retests": b_row[
                    "investigation_stage_autonomous_retests"],
                "post_last_check_retests": b_row["post_last_check_retests"],
                "last_check_returns_to_investigation": b_row[
                    "last_check_returns_to_investigation"],
                "last_check_rewrite_only": b_row["last_check_rewrite_only"],
                "pure_verdict_rewrites": b_row["pure_verdict_rewrites"],
                "formal_verdict_count": b_row["formal_verdict_count"],
            },
            "model_turns": b_row["model_turns"],
            "raw_turns": raw_model_turns(b_trace),
            "evidence": evidence_summary(b_trace),
            "final_report": b_row["report"],
            "final_reasoning": b_row["reasoning"],
            "trace_path": b_row["trace_path"],
        },
    }


# ---------------------------------------------------------------------------
# Report helpers
# ---------------------------------------------------------------------------

def fmt_num(v):
    if v is None:
        return "—"
    if isinstance(v, float):
        return f"{v:g}"
    return str(v)


def fmt_delta(a, b, kind="num"):
    if a is None or b is None:
        return "—"
    d = b - a
    return f"{d:+g}" if isinstance(d, float) else f"{d:+d}"


def state_short(row: dict, arm: str) -> str:
    if arm == "A":
        return (f"g={row['first_verdict_global_status']}("
                f"{'+'.join(row['first_verdict_global_measured_tools']) or 'none'}); "
                f"l={row['first_verdict_local_status']}("
                f"{'+'.join(row['first_verdict_local_measured_tools']) or 'none'})")
    return (f"g={row['first_verdict_global_status']}("
            f"{'+'.join(row['first_verdict_global_measured_tools']) or 'none'}); "
            f"l={row['first_verdict_local_status']}("
            f"{'+'.join(row['first_verdict_local_measured_tools']) or 'none'})")


def no_measure_wrap(s: str) -> str:
    return s.replace("|", "\\|").replace("\n", " ")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    samples_payload = load_json(SAMPLES_PATH)
    samples = samples_payload["samples"]
    sample_by_id = {s["sample_id"]: s for s in samples}
    order = [s["sample_id"] for s in samples]
    baseline_payload = load_json(BASELINE_PATH)
    baseline_by_id = {r["sample_id"]: r for r in baseline_payload["records"]}

    run_metas = []
    rec_by_id = {}
    rec_source = {}
    for rd in RUN_DIRS:
        meta_p = rd / "run_meta.json"
        rec_p = rd / "records.json"
        if not meta_p.exists() or not rec_p.exists():
            raise SystemExit(f"missing run artifacts: {rd}")
        meta = load_json(meta_p)
        run_metas.append({"dir": str(rd.relative_to(EXP)),
                          "meta": meta})
        for rec in load_json(rec_p):
            sid = rec["sample_id"]
            if sid in rec_by_id:
                raise SystemExit(f"duplicate sample across runs: {sid}")
            rec_by_id[sid] = rec
            rec_source[sid] = str(rd.relative_to(EXP))
    missing = [sid for sid in order if sid not in rec_by_id]
    if missing:
        raise SystemExit(f"missing phased records: {missing}")
    b_recs = [rec_by_id[sid] for sid in order]
    a_recs = [baseline_by_id[sid] for sid in order]

    # Combined records / failures / run meta.
    (EXP / "records.json").write_text(
        json.dumps(b_recs, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    with (EXP / "records.jsonl").open("w", encoding="utf-8") as fh:
        for rec in b_recs:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    failures = []
    for meta_item in run_metas:
        failures.extend(meta_item["meta"].get("failures") or [])
    (EXP / "failures.json").write_text(
        json.dumps(failures, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    prompt_comp = build_prompt_comparison(b_recs)
    (OUT / "prompt_comparison.json").write_text(
        json.dumps(prompt_comp, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    prompt_dir = OUT / "prompts"
    prompt_dir.mkdir(exist_ok=True)
    for key, item in prompt_comp["items"].items():
        (prompt_dir / f"{key}.txt").write_text(
            item.get("text") or "", encoding="utf-8")
    for kind, rows in prompt_comp["examples"].items():
        for idx, row in enumerate(rows, 1):
            (prompt_dir / f"example_{kind}_{idx}.txt").write_text(
                row.get("text") or "", encoding="utf-8")
    combined_meta = {
        "schema": "deep_phased_investigation_14146_combined/1",
        "arm": "deep_phased_14146",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "n": len(b_recs),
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
            "prompt_comparison_note": (
                "pilot3 初次运行时 tokenizer 计数函数把 BatchEncoding 的键数 2 "
                "误当 token 数；已在 rest13 前修复，本文件与 analysis/"
                "prompt_comparison.json 为同一 prompt 原文的离线纠正计数。"
                if "pilot" in item["dir"] else "ok"),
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
        "turn_budget": {
            "original": 6, "adjusted": 9, "delta": 3,
            "reason": ("为新增 finish_investigation 动作、正式裁决提交及 "
                       "LAST CHECK 返回调查/复核预留模型轮次；单次生成预算 "
                       "2048 与专家调用预算 5 不变")},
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
            "path": "sft_data/deep_review_independent_synthesis_14141_20261215/full60",
            "run_config": "sft_data/deep_review_independent_synthesis_14141_20261215/full60/run_config.json",
            "batch1_run_meta": "sft_data/deep_review_independent_synthesis_14141_20261215/full60/batch1/run_meta.json",
        },
    }
    (EXP / "run_meta.json").write_text(
        json.dumps(combined_meta, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    # Load §14.145 replay state for A first-verdict states.
    replay = {r["sample_id"]: r for r in load_json(REPLAY_14145)}
    rows_a, rows_b = [], []
    for sid in order:
        sample = sample_by_id[sid]
        rows_a.append(enrich_a(baseline_by_id[sid], sample, replay.get(sid) or {}))
        rows_b.append(enrich_b(rec_by_id[sid], sample))
    by_a = {r["sample_id"]: r for r in rows_a}
    by_b = {r["sample_id"]: r for r in rows_b}

    # Combine per-image rows.
    per_image = []
    for sid in order:
        a, b = by_a[sid], by_b[sid]
        merged = {
            "sample_id": sid,
            "dataset": a["dataset"], "label": a["label"],
            "local_truth": a["local_truth"], "edited": a["edited"],
            "mask_path": a["mask_path"],
            "A": a, "B": b,
            "changes": {
                "overall": f"{a['verdict']} -> {b['verdict']}",
                "local": f"{a['local_manipulation']} -> {b['local_manipulation']}",
                "overall_correct": f"{a['overall_correct']} -> {b['overall_correct']}",
                "local_correct": f"{a['local_correct']} -> {b['local_correct']}",
                "both_correct": f"{a['both_correct']} -> {b['both_correct']}",
                "expert_calls": f"{a['expert_calls']} -> {b['expert_calls']}",
                "model_turns": f"{a['model_turns']} -> {b['model_turns']}",
            },
        }
        per_image.append(merged)

    # Cases: improvements / degradations / stable interesting.
    improved, degraded, changed = [], [], []
    for sid in order:
        a, b = by_a[sid], by_b[sid]
        if (not a["overall_correct"] and b["overall_correct"]) or (
                not a["local_correct"] and b["local_correct"]) or (
                not a["both_correct"] and b["both_correct"]):
            improved.append(sid)
        if (a["overall_correct"] and not b["overall_correct"]) or (
                a["local_correct"] and not b["local_correct"]) or (
                a["both_correct"] and not b["both_correct"]):
            degraded.append(sid)
        if (a["verdict"], a["local_manipulation"]) != (
                b["verdict"], b["local_manipulation"]):
            changed.append(sid)
    case_ids = []
    for sid, reason in (
            [(x, "improvement") for x in improved[:2]] +
            [(x, "degradation") for x in degraded[:2]] +
            [(x, "changed") for x in changed if x not in improved[:2]
             and x not in degraded[:2]][:2]):
        if sid not in [c[0] for c in case_ids]:
            case_ids.append((sid, reason))
    # Add a stable single-expert finish / PIM case if fewer than 4 cases.
    if len(case_ids) < 4:
        for sid in order:
            if sid in [c[0] for c in case_ids]:
                continue
            if by_b[sid]["finish_count"] and (
                    len(by_b[sid]["executed_order"]) == 1 or
                    by_b[sid]["pim_calls"]):
                case_ids.append((sid, "representative_single_expert_or_pim"))
                if len(case_ids) >= 4:
                    break
    cases = []
    for sid, reason in case_ids:
        sample = sample_by_id[sid]
        cases.append(case_record(
            sample, by_a[sid], by_b[sid], baseline_by_id[sid],
            rec_by_id[sid], reason))

    # Aggregates.
    metrics_a = judgment_metrics(rows_a)
    metrics_b = judgment_metrics(rows_b)
    autonomy_a = autonomy_metrics(rows_a, "A")
    autonomy_b = autonomy_metrics(rows_b, "B")
    cost_a = cost_metrics(rows_a, "A")
    cost_b = cost_metrics(rows_b, "B")

    delta_metrics = {}
    for key in ("overall_correct", "overall_abstain", "real_fp",
                "fake_detected", "local_tampered_detected_edited",
                "local_fp_unedited", "local_edited_abstain",
                "local_unedited_abstain", "both_correct",
                "iou_bbox_mean_edited", "iou_pixel_mean_edited"):
        va, vb = metrics_a.get(key), metrics_b.get(key)
        delta_metrics[key] = (
            round(vb - va, 4) if isinstance(va, (int, float))
            and isinstance(vb, (int, float)) else None)

    baseline_run_meta = load_json(
        ROOT / "sft_data/deep_review_independent_synthesis_14141_20261215" /
        "full60" / "batch1" / "run_meta.json")
    baseline_env = baseline_run_meta.get("environment") or {}
    combined_meta["environment_baseline_14141"] = baseline_env
    (EXP / "run_meta.json").write_text(
        json.dumps(combined_meta, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    summary = {
        "schema": "deep_phased_14146_analysis_summary/1",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "n": len(order),
        "data": {
            "n": len(order),
            "edited_n": sum(1 for s in samples if s.get("mask_path")),
            "unedited_n": sum(1 for s in samples if not s.get("mask_path")),
            "real_n": sum(1 for s in samples if s.get("label") == "Real"),
            "fake_n": sum(1 for s in samples if s.get("label") == "Fake"),
            "selection": samples_payload.get("source"),
            "baseline_source": baseline_payload.get("source"),
            "arm_b_runs": [m["dir"] for m in run_metas],
            "failures": len(failures),
        },
        "config": {
            "model": combined_meta["model"],
            "revision": combined_meta["model_revision"],
            "max_new_tokens": 2048,
            "expert_call_budget": 5,
            "turn_budget": combined_meta["turn_budget"],
            "last_check": True,
            "candidate_exclusion": True,
            "first_look": False,
            "switch_env": combined_meta["switch_env"],
            "prompt_hashes": {
                k: {kk: vv for kk, vv in v.items() if kk != "text"}
                for k, v in prompt_comp["items"].items()},
            "prompt_deltas": prompt_comp["deltas"],
            "environment_baseline_14141": baseline_env,
            "environment_pilot3": combined_meta["environment_pilot3"],
            "environment_rest13": combined_meta["environment_rest13"],
        },
        "metrics": {
            "A": metrics_a, "B": metrics_b, "delta_B_minus_A": delta_metrics,
        },
        "autonomy": {"A": autonomy_a, "B": autonomy_b},
        "cost": {"A": cost_a, "B": cost_b},
        "changes": {
            "improved_samples": improved,
            "degraded_samples": degraded,
            "label_changed_samples": changed,
        },
        "cases": [{"sample_id": c["sample_id"], "reason": c["reason"]}
                  for c in cases],
        "per_image": per_image,
    }
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (OUT / "per_image_16.json").write_text(
        json.dumps(per_image, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (OUT / "cases.json").write_text(
        json.dumps(cases, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    # CSV wide table.
    csv_fields = [
        "sample_id", "dataset", "label", "local_truth", "edited",
        "A_verdict", "A_local", "A_overall_correct", "A_local_correct",
        "A_both_correct", "A_iou_bbox", "A_iou_pixel", "A_first_tool",
        "A_order", "A_expert_calls", "A_model_turns", "A_first_global_status",
        "A_first_local_status", "A_first_verdict_overall", "A_first_verdict_local",
        "A_first_both_measured", "A_first_ge2_experts",
        "A_first_unmeasured_definite_class", "A_post_last_check_retests",
        "A_autonomous_retests", "A_pim_calls",
        "B_verdict", "B_local", "B_overall_correct", "B_local_correct",
        "B_both_correct", "B_iou_bbox", "B_iou_pixel", "B_first_tool",
        "B_order", "B_expert_calls", "B_model_turns", "B_finish_count",
        "B_first_global_status", "B_first_local_status",
        "B_first_verdict_overall", "B_first_verdict_local",
        "B_first_both_measured", "B_first_ge2_experts",
        "B_first_unmeasured_definite_class", "B_finish_measured_tool_count_dist",
        "B_investigation_stage_autonomous_retests", "B_post_last_check_retests",
        "B_last_check_returns", "B_last_check_rewrite_only",
        "B_pure_verdict_rewrites", "B_important_note",
    ]
    with (OUT / "per_image_16.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=csv_fields)
        w.writeheader()
        for merged in per_image:
            a, b = merged["A"], merged["B"]
            w.writerow({
                "sample_id": merged["sample_id"],
                "dataset": merged["dataset"], "label": merged["label"],
                "local_truth": merged["local_truth"],
                "edited": int(merged["edited"]),
                "A_verdict": a["verdict"], "A_local": a["local_manipulation"],
                "A_overall_correct": int(a["overall_correct"]),
                "A_local_correct": int(a["local_correct"]),
                "A_both_correct": int(a["both_correct"]),
                "A_iou_bbox": a["iou_bbox"], "A_iou_pixel": a["iou_pixel"],
                "A_first_tool": a["first_tool"],
                "A_order": ">".join(a["executed_order"]),
                "A_expert_calls": a["expert_calls"],
                "A_model_turns": a["model_turns"],
                "A_first_global_status": a["first_verdict_global_status"],
                "A_first_local_status": a["first_verdict_local_status"],
                "A_first_verdict_overall": a["first_verdict_overall"],
                "A_first_verdict_local": a["first_verdict_local"],
                "A_first_both_measured": int(a["first_verdict_both_measured"]),
                "A_first_ge2_experts": int(a["first_verdict_ge2_experts"]),
                "A_first_unmeasured_definite_class": (
                    a["first_verdict_unmeasured_definite_class"] or ""),
                "A_post_last_check_retests": a["post_last_check_retests"],
                "A_autonomous_retests": a["investigation_stage_autonomous_retests"],
                "A_pim_calls": a["pim_calls"],
                "B_verdict": b["verdict"], "B_local": b["local_manipulation"],
                "B_overall_correct": int(b["overall_correct"]),
                "B_local_correct": int(b["local_correct"]),
                "B_both_correct": int(b["both_correct"]),
                "B_iou_bbox": b["iou_bbox"], "B_iou_pixel": b["iou_pixel"],
                "B_first_tool": b["first_tool"],
                "B_order": ">".join(b["executed_order"]),
                "B_expert_calls": b["expert_calls"],
                "B_model_turns": b["model_turns"],
                "B_finish_count": b["finish_count"],
                "B_first_global_status": b["first_verdict_global_status"],
                "B_first_local_status": b["first_verdict_local_status"],
                "B_first_verdict_overall": b["first_verdict_overall"],
                "B_first_verdict_local": b["first_verdict_local"],
                "B_first_both_measured": int(b["first_verdict_both_measured"]),
                "B_first_ge2_experts": int(b["first_verdict_ge2_experts"]),
                "B_first_unmeasured_definite_class": (
                    b["first_verdict_unmeasured_definite_class"] or ""),
                "B_finish_measured_tool_count_dist": ";".join(
                    f"{len((f.get('measured_tools') or {}).get('global') or []) + len((f.get('measured_tools') or {}).get('local') or [])}"
                    for f in (b.get("finish_reasons") or [])),
                "B_investigation_stage_autonomous_retests": b[
                    "investigation_stage_autonomous_retests"],
                "B_post_last_check_retests": b["post_last_check_retests"],
                "B_last_check_returns": b["last_check_returns_to_investigation"],
                "B_last_check_rewrite_only": b["last_check_rewrite_only"],
                "B_pure_verdict_rewrites": b["pure_verdict_rewrites"],
                "B_important_note": (
                    f"finish={b['finish_count']}; "
                    f"review_returns={b['last_check_returns_to_investigation']}; "
                    f"rewrite_only={b['last_check_rewrite_only']}"),
            })

    # Detailed results report is generated in a second step by render_report.
    render_report(summary, per_image, cases, prompt_comp, combined_meta,
                  samples, a_recs, b_recs, baseline_by_id, rec_by_id)
    print(f"wrote analysis to {OUT}")
    print(json.dumps({
        "A": {k: metrics_a[k] for k in (
            "overall_correct", "overall_abstain", "real_fp",
            "fake_detected", "local_tampered_detected_edited",
            "local_fp_unedited", "local_edited_abstain",
            "local_unedited_abstain", "both_correct",
            "iou_bbox_mean_edited", "iou_pixel_mean_edited")},
        "B": {k: metrics_b[k] for k in (
            "overall_correct", "overall_abstain", "real_fp",
            "fake_detected", "local_tampered_detected_edited",
            "local_fp_unedited", "local_edited_abstain",
            "local_unedited_abstain", "both_correct",
            "iou_bbox_mean_edited", "iou_pixel_mean_edited")},
    }, ensure_ascii=False, indent=2))
    return 0


def render_report(summary, per_image, cases, prompt_comp, combined_meta,
                  samples, a_recs, b_recs, baseline_by_id, rec_by_id) -> None:
    a = summary["metrics"]["A"]
    b = summary["metrics"]["B"]
    d = summary["metrics"]["delta_B_minus_A"]
    aut_a = summary["autonomy"]["A"]
    aut_b = summary["autonomy"]["B"]
    ca = summary["cost"]["A"]
    cb = summary["cost"]["B"]
    env_base = combined_meta.get("environment_baseline_14141") or {}
    env_p = combined_meta.get("environment_pilot3") or {}
    env_r = combined_meta.get("environment_rest13") or {}
    lines = []
    add = lines.append
    add("# §14.146 深判调查与裁决分离实验报告（原16张代表样本 A/B 对照）")
    add("")
    add(f"- 生成时间：{summary['generated_at']}")
    add("- 实验分支：`codex/deep-investigation-state`；当前代码提交：`"
        + str(env_r.get("git_commit") or env_p.get("git_commit") or "")[:8] + "`"
        + "；基线 §14.141 运行提交：`"
        + str(env_base.get("git_commit") or "")[:8] + "`")
    add("- A 组：§14.141 正式深判 Base（原16张对应记录，未重跑）；"
        "B 组：§14.146 调查/正式裁决分离（`FORENSIC_DEEP_SEPARATED_PHASES=1`，"
        "pilot3 + rest13 两次连续运行，均纳入正式统计）")
    add("- 样本：原 §14.114/§14.115/§14.124 代表16张；4 Real / 12 Fake；"
        "8 编辑(Tampered) / 8 未编辑(Not tampered)")
    add("- 模型/输入/专家：Qwen3-VL-8B-Instruct Base `0c351dd0`，BF16，greedy，"
        "non-thinking，JPEG-q95，PROBE/TruFor/PIM，baseline60 专家缓存；"
        "单次生成 max_new_tokens=2048、专家调用预算=5 不变；仅模型轮次预算 "
        "6→9（+3，为 finish/正式裁决/LAST CHECK 返回预留空间）。")
    add("- 运行环境：A §14.141 GPU=`" + str(env_base.get("gpu")) + "`，torch="
        + str(env_base.get("torch")) + "；B pilot3 GPU=`"
        + str(env_p.get("gpu")) + "`；B rest13 GPU=`" + str(env_r.get("gpu"))
        + "`；B torch=" + str(env_r.get("torch")) + "，transformers="
        + str(env_r.get("transformers")) + "。")
    add("- 失败/协议：B 组 16/16 完成、0 failures；状态与证据对账一致 "
        f"{cb['state_consistency_consistent']}/16；synthesis 完成 "
        f"{cb['synthesis_completed']}/16，冻结字段保持 {cb['frozen_fields_preserved']}/16，"
        f"证据链保持 {cb['evidence_chain_preserved']}/16；"
        f"格式重试 {cb['format_retries_total']}，截断 {cb['truncated_calls_total']}，"
        f"协议违规 {cb['protocol_violations_total']}，预算/强制结案 "
        f"{len(cb['budget_exhausted_samples'])}。")
    add(f"- 快照节点计数：`{json.dumps(cb['snapshot_nodes_total'], ensure_ascii=False)}`。")
    add("")
    add("## 1. 提示词与阶段投递变化")
    add("")
    add("| 项目 | chars | tokens | sha16 | Δchars vs Base | Δtokens vs Base |")
    add("|---|---:|---:|---|---:|---:|")
    labels = {
        "before_deep_prompt": "修改前深判 system（§14.141 Base）",
        "investigation_system_prompt": "调查阶段 system",
        "formal_verdict_system_prompt": "正式裁决阶段 system",
        "phase_switch_formal_template": "阶段切换提示模板",
        "last_check_return_template": "LAST CHECK 返回调查模板",
        "verdict_schema_line": "正式裁决 schema 行",
    }
    base_item = prompt_comp["items"]["before_deep_prompt"]
    for key, label in labels.items():
        item = prompt_comp["items"][key]
        is_system = key in ("before_deep_prompt",
                            "investigation_system_prompt",
                            "formal_verdict_system_prompt")
        dc = item["chars"] - base_item["chars"] if is_system else None
        dt = ((item["tokens"] - base_item["tokens"])
              if is_system and isinstance(item["tokens"], int)
              and isinstance(base_item["tokens"], int) else None)
        delta_cells = (
            f"{dc:+d} | {dt:+d} |" if dt is not None else
            (f"{dc:+d} | — |" if dc is not None else "— | — |"))
        add(f"| {label} | {item['chars']} | {fmt_num(item['tokens'])} | "
            f"`{item['sha16']}` | {delta_cells}")
    add("")
    add("- token 计数方法：" + prompt_comp["token_count_method"] + "。")
    add("- 原文保存在 `analysis/prompts/`（含修改前深判 system、调查/正式裁决 system、"
        "阶段切换模板、LAST CHECK 返回模板，以及实际投递的 state note / phase switch / "
        "LAST CHECK return 例子）。")
    add("- 调查状态提示只客观列出 status/measured/remaining/unused/当前阶段/当前允许动作/预算，"
        "并注明 Measured 不代表证据充分或支持标签；B 组实际投递例子：")
    for ex in prompt_comp["examples"].get("state_notes", [])[:2]:
        add(f"  - `{ex['sample_id']}` turn {ex['turn']}：{ex['chars']} chars / "
            f"{fmt_num(ex['tokens'])} tokens")
        add("```text")
        add(ex["text"][:1200])
        add("```")
    add("")
    # Metrics table
    add("## 2. 判断能力对照（16张）")
    add("")
    add("| 指标 | A（§14.141 Base） | B（§14.146 分离） | Δ(B−A) |")
    add("|---|---:|---:|---:|")
    metric_rows = [
        ("总体判对 /16", "overall_correct"),
        ("总体弃权 /16", "overall_abstain"),
        ("真图误报 /4", "real_fp"),
        ("Fake 检出 /12", "fake_detected"),
        ("局部 Tampered 检出 /8", "local_tampered_detected_edited"),
        ("未编辑局部误报 /8", "local_fp_unedited"),
        ("编辑局部弃权 /8", "local_edited_abstain"),
        ("未编辑局部弃权 /8", "local_unedited_abstain"),
        ("局部弃权合计 /16", "local_abstain_total"),
        ("总体+局部同时判对 /16", "both_correct"),
        ("mask-bbox IoU（编辑8张，缺失=0）", "iou_bbox_mean_edited"),
        ("mask-pixel IoU（编辑8张，缺失=0）", "iou_pixel_mean_edited"),
        ("bbox IoU≥0.1 /8", "iou_bbox_hit_01_edited"),
        ("pixel IoU≥0.1 /8", "iou_pixel_hit_01_edited"),
        ("协议失败", "protocol_failures"),
    ]
    for label, key in metric_rows:
        va, vb = a.get(key), b.get(key)
        delta = (round(vb - va, 4) if isinstance(va, (int, float))
                 and isinstance(vb, (int, float)) else None)
        add(f"| {label} | {fmt_num(va)} | {fmt_num(vb)} | {fmt_num(delta)} |")
    add("")
    add("注：overall accuracy 以 16 张为分母（弃权/失败保留分母）；Real 4 张、"
        "Fake 12 张；编辑 8 张、未编辑 8 张；IoU 主分母为全部 8 张编辑图，"
        "无 Tampered 预测或缺失区域记 0，预测框取 `suspicious_regions[0].bbox`，"
        "mask-bbox 为真值 mask 外接框；同时给出仅检出局部 Tampered 子集的均值"
        f"（A bbox {fmt_num(a.get('iou_bbox_mean_detected'))} / pixel "
        f"{fmt_num(a.get('iou_pixel_mean_detected'))}；B bbox "
        f"{fmt_num(b.get('iou_bbox_mean_detected'))} / pixel "
        f"{fmt_num(b.get('iou_pixel_mean_detected'))}）。")
    add("")
    # Autonomy
    add("## 3. 自主调查能力对照")
    add("")
    add("| 指标 | A | B |")
    add("|---|---:|---:|")
    add(f"| 首调 PROBE / TruFor / PIM | {aut_a['first_tool_distribution']} | "
        f"{aut_b['first_tool_distribution']} |")
    add(f"| 首次正式裁决前 global 已测量 | {aut_a['first_verdict_global_measured']}/16 | "
        f"{aut_b['first_verdict_global_measured']}/16 |")
    add(f"| 首次正式裁决前 local 已测量 | {aut_a['first_verdict_local_measured']}/16 | "
        f"{aut_b['first_verdict_local_measured']}/16 |")
    add(f"| 首次正式裁决前 global+local 均已测 | "
        f"{aut_a['first_verdict_both_measured']}/16 | "
        f"{aut_b['first_verdict_both_measured']}/16 |")
    add(f"| 首次正式裁决前已测≥2位专家 | {aut_a['first_verdict_ge2_experts']}/16 | "
        f"{aut_b['first_verdict_ge2_experts']}/16 |")
    add(f"| 首裁总体确定但 global 未测 | "
        f"{aut_a['first_verdict_definite_overall_without_global']} | "
        f"{aut_b['first_verdict_definite_overall_without_global']} |")
    add(f"| 首裁局部确定但 local 未测 | "
        f"{aut_a['first_verdict_definite_local_without_local']} | "
        f"{aut_b['first_verdict_definite_local_without_local']} |")
    add(f"| 首裁前未测确定的分类 | {aut_a['first_verdict_unmeasured_definite_classes']} | "
        f"{aut_b['first_verdict_unmeasured_definite_classes']} |")
    add(f"| 调查阶段主动补测次数（样本） | "
        f"{aut_a['investigation_stage_autonomous_retests_total']} "
        f"({len(aut_a['investigation_stage_autonomous_retests_samples'])}) | "
        f"{aut_b['investigation_stage_autonomous_retests_total']} "
        f"({len(aut_b['investigation_stage_autonomous_retests_samples'])}) |")
    add(f"| LAST CHECK 后补测次数（样本） | "
        f"{aut_a['post_last_check_retests_total']} "
        f"({len(aut_a['post_last_check_retests_samples'])}) | "
        f"{aut_b['post_last_check_retests_total']} "
        f"({len(aut_b['post_last_check_retests_samples'])}) |")
    add(f"| LAST CHECK 返回调查次数 | — | "
        f"{aut_b['last_check_returns_to_investigation_total']} |")
    add(f"| 纯裁决重写（rewrite-only/pure） | — | "
        f"rewrite_only={aut_b['last_check_rewrite_only_total']}，"
        f"pure={aut_b['pure_verdict_rewrites_total']} |")
    add(f"| 正式 verdict 提交次数 | — | {aut_b['formal_verdict_count_total']} |")
    add(f"| finish_investigation 总次数（样本） | — | "
        f"{aut_b['finish_investigation_total']} ({aut_b['finish_investigation_samples']}) |")
    pim_a_total = sum(int(row["A"].get("pim_calls") or 0)
                      for row in summary["per_image"])
    pim_b_total = sum(int(row["B"].get("pim_calls") or 0)
                      for row in summary["per_image"])
    add(f"| PIM 调用样本/总次数 | {aut_a['pim_called']} / {pim_a_total} | "
        f"{aut_b['pim_called']} / {pim_b_total} |")
    add(f"| PIM 首裁前调用总次数 | {aut_a['pim_pre_verdict_calls_total']} | "
        f"{aut_b['pim_pre_verdict_calls_total']} |")
    add(f"| PIM LAST CHECK 后调用总次数 | "
        f"{aut_a['pim_post_last_check_calls_total']} | "
        f"{aut_b['pim_post_last_check_calls_total']} |")
    add(f"| PIM 首裁后其他自主调用总次数 | "
        f"{aut_a['pim_other_post_verdict_calls_total']} | "
        f"{aut_b['pim_other_post_verdict_calls_total']} |")
    add(f"| 单/双/三专家结案分布 | {aut_a['expert_count_distribution']} | "
        f"{aut_b['expert_count_distribution']} |")
    add(f"| finish 时已测专家数分布（全部 finish） | — | "
        f"{aut_b['finish_measured_tool_count_distribution']} |")
    add(f"| 首次 finish 时已测专家数分布 | — | "
        f"{aut_b['initial_finish_measured_tool_count_distribution']} |")
    add(f"| 后续 finish 时已测专家数分布 | — | "
        f"{aut_b['later_finish_measured_tool_count_distribution']} |")
    add(f"| LAST CHECK 样本/检查次数 | {aut_a['last_check_checks_samples']} / "
        f"{aut_a['last_check_checks_total']} | {aut_b['last_check_checks_samples']} / "
        f"{aut_b['last_check_checks_total']} |")
    add(f"| LAST CHECK 检查类型 | {aut_a['last_check_check_kinds']} | "
        f"{aut_b['last_check_check_kinds']} |")
    add(f"| 提前 verdict 协议违规 | 0 | "
        f"{aut_b['early_verdict_protocol_violations']} |")
    add(f"| 正式裁决阶段工具/重复 finish 拒绝 | — | "
        f"{aut_b['verdict_phase_call_refusals']}/{aut_b['verdict_phase_finish_refusals']} |")
    add(f"| 预算/强制结案次数 | {len(ca['budget_exhausted_samples'])} | "
        f"{aut_b['forced_conclusion_count']} |")
    add("")
    # Detailed unmeasured samples
    if aut_b["first_verdict_unmeasured_definite_samples"]:
        add("B 组首次正式裁决前“未测却确定标签”样本及分类：")
        for item in aut_b["first_verdict_unmeasured_definite_samples"]:
            add(f"- `{item['sample_id']}`：class=`{item['class']}`，总体="
                f"{item['overall']}，局部={item['local']}，"
                f"global={item['global_status']}，local={item['local_status']}，"
                f"首调={item['first_tool']}")
        add("")
    add("A 组首次正式裁决前“未测却确定标签”样本：")
    for item in aut_a["first_verdict_unmeasured_definite_samples"]:
        add(f"- `{item['sample_id']}`：class=`{item['class']}`，总体="
            f"{item['overall']}，局部={item['local']}，"
            f"global={item['global_status']}，local={item['local_status']}，"
            f"首调={item['first_tool']}")
    add("")
    add("B 组 finish 理由（逐条原文见 `per_image_16.json` / `records.json`）：")
    for row in summary["per_image"]:
        br = row["B"]
        if br.get("finish_reasons"):
            for idx, fr in enumerate(br["finish_reasons"], 1):
                reason = no_measure_wrap(str(fr.get("reason") or ""))
                add(f"- `{row['sample_id']}` finish#{idx} (turn {fr.get('turn')}, "
                    f"g={fr.get('global_status')}, l={fr.get('local_status')}, "
                    f"measured={fr.get('measured_tools')}): {reason[:500]}")
    add("")
    # Cost
    add("## 4. 运行成本与稳定性对照")
    add("")
    add("| 指标 | A | B |")
    add("|---|---:|---:|")
    cost_rows = [
        ("专家实际调用总数 / 均值", "expert_calls_total", "expert_calls_mean"),
        ("模型轮次总数 / 均值", "model_turns_total", "model_turns_mean"),
        ("格式重试总数", "format_retries_total", None),
        ("截断调用总数", "truncated_calls_total", None),
        ("协议违规总数", "protocol_violations_total", None),
        ("输入 token 总数 / 均值", "input_tokens_total", "input_tokens_mean"),
        ("输出 token 总数 / 均值", "generated_tokens_total", "generated_tokens_mean"),
        ("调查耗时均值 s", "investigation_elapsed_s_mean", None),
        ("独立 synthesis 耗时均值 s", "synthesis_elapsed_s_mean", None),
        ("端到端耗时均值 s", "end_to_end_elapsed_s_mean", None),
        ("端到端耗时 P95 s", "end_to_end_elapsed_s_p95", None),
        ("端到端耗时合计 s", "end_to_end_elapsed_s_sum", None),
        ("峰值显存 max GB", "peak_vram_gb_max", None),
    ]
    for label, k, k2 in cost_rows:
        va = ca.get(k)
        vb = cb.get(k)
        if k2:
            add(f"| {label} | {fmt_num(va)} / {fmt_num(ca.get(k2))} | "
                f"{fmt_num(vb)} / {fmt_num(cb.get(k2))} |")
        else:
            add(f"| {label} | {fmt_num(va)} | {fmt_num(vb)} |")
    add("")
    add(f"- A 轮次/调用分布：expert {ca['expert_calls_distribution']}，"
        f"model_turns {ca['model_turns_distribution']}")
    add(f"- B 轮次/调用分布：expert {cb['expert_calls_distribution']}，"
        f"model_turns {cb['model_turns_distribution']}")
    add(f"- B 阶段模型轮次总计：{cb['phase_turns_total']}")
    add(f"- B 阶段模型 token 分解：`{json.dumps(cb['phase_model_tokens'], ensure_ascii=False)}`")
    add(f"- B 阶段 token/调用说明：按 controller turn_records 将 model_call 分入 "
        "phase:context；`forced_conclusion` 为强制结案轮，`review_*` 为复核反馈轮。")
    add("")
    # Per-image table
    add("## 5. 16 张逐图对照表")
    add("")
    add("A：§14.141 Base；B：§14.146 分离。状态记法 `g=...(...)`为首次正式裁决前 "
        "global_investigation 状态（已测工具），`l=...(...)` 为 local。")
    add("")
    add("| # | 样本（真值/局部） | A：首调→后续顺序；首裁状态；LAST CHECK；终裁 | "
        "B：首调→顺序；finish/首正式裁状态；LAST CHECK/返回；终裁 |")
    add("|---:|---|---|---|")
    for idx, row in enumerate(summary["per_image"], 1):
        sid = row["sample_id"]
        a_rec = row["A"]
        b_rec = row["B"]
        truth = f"{row['label']}/{row['local_truth']}"
        a_lc = f"LC checks={a_rec['last_check_checks_count']} " \
               f"{a_rec['last_check_checks_kinds']}, post-LC retest=" \
               f"{a_rec['post_last_check_retests']}"
        a_txt = (f"`{a_rec['first_tool']}`→{'→'.join(a_rec['executed_order'])}；"
                 f"{state_short(a_rec,'A')}；{a_lc}；终裁 "
                 f"{a_rec['verdict']}/{a_rec['local_manipulation']}；"
                 f"calls={a_rec['expert_calls']}, turns={a_rec['model_turns']}")
        b_lc = (f"returns={b_rec['last_check_returns_to_investigation']}, "
                f"rewrite_only={b_rec['last_check_rewrite_only']}, "
                f"LC checks={b_rec['last_check_checks_count']} "
                f"{b_rec['last_check_checks_kinds']}, post-LC retest="
                f"{b_rec['post_last_check_retests']}, pure rewrite="
                f"{b_rec['pure_verdict_rewrites']}")
        finishes = "; ".join(
            f"turn{f.get('turn')}:{f.get('global_status')}/{f.get('local_status')}"
            for f in (b_rec.get("finish_reasons") or [])) or "—"
        b_txt = (f"`{b_rec['first_tool']}`→{'→'.join(b_rec['executed_order'])}；"
                 f"finishes=[{finishes}]，首正式裁 {state_short(b_rec,'B')} "
                 f"(turn {b_rec['first_verdict_turn']})；{b_lc}；终裁 "
                 f"{b_rec['verdict']}/{b_rec['local_manipulation']}；"
                 f"calls={b_rec['expert_calls']}, turns={b_rec['model_turns']}")
        add(f"| {idx} | `{sid}` ({truth}) | {no_measure_wrap(a_txt)} | "
            f"{no_measure_wrap(b_txt)} |")
    add("")
    add("详细逐图字段（含 IoU、首裁状态、finish 理由、PIM/LAST CHECK 计数）见 "
        "`analysis/per_image_16.csv` 与 `analysis/per_image_16.json`。")
    add("")
    # Cases
    add("## 6. 变化与代表性案例")
    add("")
    add(f"- 判对/判错变化：改善样本 {summary['changes']['improved_samples']}；"
        f"退化样本 {summary['changes']['degraded_samples']}；"
        f"标签变化样本 {summary['changes']['label_changed_samples']}。")
    add("")
    for idx, case in enumerate(cases, 1):
        add(f"### 案例 {idx}：`{case['sample_id']}`（{case['reason']}）")
        add(f"- 真值：总体 `{case['label']}`，局部 `{case['local_truth']}`")
        aa, bb = case["arm_A"], case["arm_B"]
        add(f"- A：终裁 `{aa['verdict']}/{aa['local_manipulation']}`"
            f"（overall_correct={aa['overall_correct']}, local_correct={aa['local_correct']}）；"
            f"顺序 {'→'.join(aa['executed_order'])}；首裁状态 "
            f"{aa['first_verdict_state']}；LAST CHECK {aa['last_check_checks']}；"
            f"模型轮次 {aa['model_turns']}")
        add(f"- B：终裁 `{bb['verdict']}/{bb['local_manipulation']}`"
            f"（overall_correct={bb['overall_correct']}, local_correct={bb['local_correct']}）；"
            f"顺序 {'→'.join(bb['executed_order'])}；finish={bb['finish_reasons']}；"
            f"首正式裁状态 {bb['first_formal_verdict_state']}；计数 {bb['counts']}；"
            f"模型轮次 {bb['model_turns']}")
        add("- A 原始模型输出（最后两轮）：")
        for turn in aa["raw_turns"][-2:]:
            raw = str(turn.get("raw_output") or "")
            add(f"  - turn {turn.get('turn')} valid={turn.get('valid')}:")
            add("```text")
            add(raw[:1800])
            add("```")
        add("- B 原始模型输出（按模型轮次）：")
        for turn in bb["raw_turns"]:
            raw = str(turn.get("raw_output") or "")
            add(f"  - turn {turn.get('turn')} mode={turn.get('protocol_mode')} "
                f"valid={turn.get('valid')}:")
            add("```text")
            add(raw[:2500])
            add("```")
        add("- B 实际工具证据（摘要）：")
        for ev in bb["evidence"]:
            add(f"  - `{ev.get('evidence_id')}` {ev.get('tool')}/{ev.get('source')} "
                f"status={ev.get('status')} raw_metric={ev.get('raw_metric')} "
                f"support={ev.get('support')} cands={ev.get('top_candidates')}")
        add("- B 阶段转换记录：")
        add("```json")
        add(json.dumps(bb["phase_transitions"], ensure_ascii=False, indent=2)[:5000])
        add("```")
        add("- A 最终报告：" + no_measure_wrap(str(aa.get("final_report") or ""))[:800])
        add("- B 最终报告：" + no_measure_wrap(str(bb.get("final_report") or ""))[:800])
        add("")
    # Analysis Q&A
    add("## 7. 重点问题分析")
    add("")
    add("### 7.1 模型是否真正学会在首次正式裁决前主动补测，还是仍在首个专家返回后立即结束调查？")
    add("")
    initial_dist = aut_b["initial_finish_measured_tool_count_distribution"]
    later_dist = aut_b["later_finish_measured_tool_count_distribution"]
    add(f"- B 组 16 个会话共 finish_investigation {aut_b['finish_investigation_total']} 次"
        f"（初始 finish 分布 {initial_dist}，后续 finish 分布 {later_dist}）；"
        f"初始 finish 后有 {sum(v for k, v in initial_dist.items() if int(k) < 2)}/16 "
        "仍在只测 1 位专家后结束调查，只有 "
        f"{sum(v for k, v in initial_dist.items() if int(k) >= 2)}/16 在首次 finish 前"
        "自主测了≥2位专家。")
    add(f"- 首正式裁决前已测≥2位专家的样本：B {aut_b['first_verdict_ge2_experts']}/16"
        f"（{aut_b['first_verdict_ge2_experts_samples']}），A "
        f"{aut_a['first_verdict_ge2_experts']}/16；B 首正式裁决前两维均已测 "
        f"{aut_b['first_verdict_both_measured']}/16"
        f"（{aut_b['first_verdict_both_measured_samples']}），A "
        f"{aut_a['first_verdict_both_measured']}/16。")
    add(f"- 调查阶段主动补测：B {aut_b['investigation_stage_autonomous_retests_total']} 次"
        f"（{aut_b['investigation_stage_autonomous_retests_samples']}），"
        f"A {aut_a['investigation_stage_autonomous_retests_total']} 次；"
        f"但 B 初始 finish 中绝大多数仍只测 1 位专家（14/16），说明本轮模型在"
        "首次正式裁决前自主连续补测的习惯尚未形成；仅 2 张真实图（0824、3aac）"
        "在首次 finish 前主动调用到 3 位专家，且两者后续均出现局部过度采纳/多次重写。")
    add(f"- PIM 首裁前主动调用 B {aut_b['pim_pre_verdict_calls_total']} 次 vs A "
        f"{aut_a['pim_pre_verdict_calls_total']} 次；PIM 是否真的在正式裁决前完成复核，"
        "仍需结合 LAST CHECK 返回后的补测比例（下节）。")
    add("")
    add("### 7.2 是否减少被动补测，同时保留自主单专家结案能力？")
    add("")
    add(f"- LAST CHECK 后补测：B {aut_b['post_last_check_retests_total']} 次"
        f"（{len(aut_b['post_last_check_retests_samples'])} 样本），A "
        f"{aut_a['post_last_check_retests_total']} 次"
        f"（{len(aut_a['post_last_check_retests_samples'])} 样本）——B 反而增加 "
        f"{aut_b['post_last_check_retests_total'] - aut_a['post_last_check_retests_total']} 次；"
        f"B LAST CHECK 返回调查 {aut_b['last_check_returns_to_investigation_total']} 次、"
        f"rewrite-only {aut_b['last_check_rewrite_only_total']} 次、"
        f"纯裁决重写 {aut_b['pure_verdict_rewrites_total']} 次。")
    add(f"- 说明“调查阶段结束后再经 LAST CHECK 推动补测”的路径没有减少：B 在初始 "
        "finish 只测 1 位专家后，仍主要靠 LAST CHECK 返回调查完成剩余局部/整图测量"
        f"（B 最终三专家调用 {len(aut_b['triple_expert_samples'])}/16，A "
        f"{len(aut_a['triple_expert_samples'])}/16）。")
    add(f"- 单专家结案：B {len(aut_b['single_expert_samples'])}/16"
        f"（{aut_b['single_expert_samples']}），A "
        f"{len(aut_a['single_expert_samples'])}/16（{aut_a['single_expert_samples']}）；"
        "单专家结案能力保留，但并非通过更早自主判断实现，而是该样本强 TruFor 证据"
        "直接支撑了最终结论。")
    add("")
    add("### 7.3 强局部证据是否得到更合理采纳？")
    add("")
    add(f"- 局部 Tampered 检出 B {b['local_tampered_detected_edited']}/8 vs A "
        f"{a['local_tampered_detected_edited']}/8；局部 FP B "
        f"{b['local_fp_unedited']}/8 vs A {a['local_fp_unedited']}/8；"
        f"编辑局部弃权 B {b['local_edited_abstain']}/8 vs A "
        f"{a['local_edited_abstain']}/8；未编辑局部弃权 B "
        f"{b['local_unedited_abstain']}/8 vs A {a['local_unedited_abstain']}/8；"
        f"局部正确 B {b['local_correct']}/16 vs A {a['local_correct']}/16；"
        f"总体+局部同时判对 B {b['both_correct']}/16 vs A {a['both_correct']}/16。")
    add(f"- IoU：B mask-bbox {fmt_num(b['iou_bbox_mean_edited'])} vs A "
        f"{fmt_num(a['iou_bbox_mean_edited'])}（Δ "
        f"{fmt_num(round(b['iou_bbox_mean_edited'] - a['iou_bbox_mean_edited'], 4))}），"
        f"mask-pixel {fmt_num(b['iou_pixel_mean_edited'])} vs A "
        f"{fmt_num(a['iou_pixel_mean_edited'])}（Δ "
        f"{fmt_num(round(b['iou_pixel_mean_edited'] - a['iou_pixel_mean_edited'], 4))}）；"
        "命中≥0.1 均为 4/8。IoU 提升主要来自已检出的框更贴合（如 67476、026 bird "
        "edited），不是新增局部 Tampered 检出。")
    add("- 采纳并未全面改善：B 在 2 张真实图上出现局部 FP 并拖累总体（0824 "
        "Real/Not→Fake/Tampered；51724 authentic Uncertain/Uncertain→Fake/Tampered），"
        "同时 024 cat edited 由正确 Tampered 退化为 Uncertain；改善样本主要是 A "
        "局部 Uncertain 的样本（024 original、026 bird edited）和 3aac 总体/局部"
        "经多轮重写回到正确。详见第6节案例。")
    add("")
    add("### 7.4 PIM 自主复核是否增加，新增调用是否改善判断？")
    add("")
    add(f"- PIM 调用样本/总次数：A {aut_a['pim_called']} 样本 / "
        f"{aut_a['pim_called']} 次 vs B {aut_b['pim_called']} 样本 / "
        f"{aut_b['pim_called']} 次。")
    add(f"- PIM 时序：A 首裁前 {aut_a['pim_pre_verdict_calls_total']} 次、LAST CHECK 后 "
        f"{aut_a['pim_post_last_check_calls_total']} 次、首裁后其他自主 "
        f"{aut_a['pim_other_post_verdict_calls_total']} 次；B 首正式裁前 "
        f"{aut_b['pim_pre_verdict_calls_total']} 次、LAST CHECK 后 "
        f"{aut_b['pim_post_last_check_calls_total']} 次、其他 "
        f"{aut_b['pim_other_post_verdict_calls_total']} 次。B 的 PIM 调用显著增加，"
        "但绝大多数仍发生在首次正式裁决之后/LAST CHECK 返回调查阶段，未变成首裁前"
        "主动复核。")
    add("- B 组 PIM 调用时序与最终采纳摘要（逐样本字段见 per_image_16.json）：")
    for row in summary["per_image"]:
        br = row["B"]
        if not br.get("pim_calls"):
            continue
        ad = br.get("pim_adoption") or {}
        add(f"  - `{row['sample_id']}`：pre_first={ad.get('timing_pre_first_formal')}, "
            f"post_lc={ad.get('timing_post_last_check')}, 首正式局部="
            f"{ad.get('first_formal_local')}→终裁局部={ad.get('final_local')}, "
            f"终裁={br['verdict']}, 首正式→终裁改变="
            f"{ad.get('first_to_final_changed')}, 终裁文本提及PIM="
            f"{ad.get('mentioned_in_final_text')}")
    add("- 逐样本看，PIM 新调用有的与 TruFor/首裁形成补充（如 026 bird edited "
        "最终采为 Tampered、IoU 0.5702），也有未改变结论或与错误局部采纳同时出现；"
        "PIM 调用量增加本身不等同于判断改善。")
    add("")
    add("### 7.5 是否出现为了结束调查而机械调用全部专家？")
    add("")
    add(f"- B 最终调用 3 位专家 {len(aut_b['triple_expert_samples'])}/16、2 位 "
        f"{len(aut_b['double_expert_samples'])}/16、1 位 "
        f"{len(aut_b['single_expert_samples'])}/16；A 为 3 位 "
        f"{len(aut_a['triple_expert_samples'])}/16、2 位 "
        f"{len(aut_a['double_expert_samples'])}/16、1 位 "
        f"{len(aut_a['single_expert_samples'])}/16。")
    add(f"- 结合初始 finish 分布 {initial_dist}：模型没有在调查阶段一开始就机械"
        "调用全部专家；但最终三专家比例升至 14/16，新增调用主要发生在 LAST CHECK "
        "返回调查后，属于复核/覆盖驱动的补齐，而非调查阶段主动全调。")
    add("")
    add("### 7.6 相比原 Base，判断质量和调查成本发生了什么变化？")
    add("")
    add(f"- 判断质量：总体判对 {a['overall_correct']}→{b['overall_correct']}（"
        f"{a['overall_accuracy_denominator_n']:.4f}→{b['overall_accuracy_denominator_n']:.4f}），"
        f"弃权 {a['overall_abstain']}→{b['overall_abstain']}，真图 FP "
        f"{a['real_fp']}→{b['real_fp']}，Fake 检出 {a['fake_detected']}→"
        f"{b['fake_detected']}；局部 T {a['local_tampered_detected_edited']}→"
        f"{b['local_tampered_detected_edited']}，局部 FP {a['local_fp_unedited']}→"
        f"{b['local_fp_unedited']}，局部正确 {a['local_correct']}→"
        f"{b['local_correct']}，both {a['both_correct']}→{b['both_correct']}，"
        f"IoU bbox {fmt_num(a['iou_bbox_mean_edited'])}→"
        f"{fmt_num(b['iou_bbox_mean_edited'])}，pixel "
        f"{fmt_num(a['iou_pixel_mean_edited'])}→{fmt_num(b['iou_pixel_mean_edited'])}。")
    add(f"- 成本：专家调用 {ca['expert_calls_total']}→{cb['expert_calls_total']}"
        f"（均值 {ca['expert_calls_mean']}→{cb['expert_calls_mean']}），"
        f"模型轮次 {ca['model_turns_total']}→{cb['model_turns_total']}"
        f"（均值 {ca['model_turns_mean']}→{cb['model_turns_mean']}），"
        f"输入 token {ca['input_tokens_total']}→{cb['input_tokens_total']}，"
        f"输出 token {ca['generated_tokens_total']}→{cb['generated_tokens_total']}，"
        f"端到端均值 {fmt_num(ca['end_to_end_elapsed_s_mean'])}→"
        f"{fmt_num(cb['end_to_end_elapsed_s_mean'])} s，"
        f"调查耗时均值 {fmt_num(ca['investigation_elapsed_s_mean'])}→"
        f"{fmt_num(cb['investigation_elapsed_s_mean'])} s；格式重试 "
        f"{ca['format_retries_total']}→{cb['format_retries_total']}，截断 "
        f"{ca['truncated_calls_total']}→{cb['truncated_calls_total']}，协议失败 "
        f"{a['protocol_failures']}→{b['protocol_failures']}，预算/强制结案 "
        f"{len(ca['budget_exhausted_samples'])}→{len(cb['budget_exhausted_samples'])}。")
    add("")
    add("## 8. 结论与限制")
    add("")
    add("- 本实验只覆盖原16张代表样本，不扩60图、不跑200图、不做 SFT、不合并 main。")
    add("- A 组为 §14.141 历史记录（不同日期运行），B 组 2026-12-18 连续运行；"
        "GPU 设备名称/环境差异已记录于 run_meta：A 历史 run 记录 `"
        + str(env_base.get("gpu")) + "`，B pilot3 `" + str(env_p.get("gpu"))
        + "` / rest13 `" + str(env_r.get("gpu")) + "`；"
        "模型/精度/解码/缓存/提示语义保持一致。")
    add("- 本轮16图对照结论：阶段切换/协议/快照/权限同步工程实现全部正常"
        "（16/16完成、0 failures、0协议违规、0预算耗尽、synthesis冻结保持16/16；"
        "调查阶段 system +1457 chars/+170 tokens，正式阶段 -395 chars/-167 tokens），"
        "但模型行为上初始 finish 仍多在 1 位专家后发生（14/16），LAST CHECK 后补测"
        "由18升至25次、三专家调用升至14/16，调查阶段主动补测仅4次（2张真实图），"
        "没有减少被动补测；质量上总体14→13、真图FP0→2、局部FP1→2、both8→8，"
        "IoU略升，但代价是调用/轮次/token/时延显著增加（端到端均值133→234s，"
        "+75.7%）。")
    add("- 建议：暂不扩大到完整60图、不合并 main；下一步应针对“模型在首专家后"
        "过早 finish”与“PIM/TruFor 对真实图的局部过度采纳”做受控提示/决策校准"
        "（另开实验验证），并继续观察 LAST CHECK 返回调查是否可被真正的前置自主"
        "复核替代。本轮按边界停止，不实施 SFT/200图/千图。")
    add("- 提示词/状态提示仅提供客观测量事实，不直接给标签建议；语义原因/采纳判断"
        "需结合原始输出核验，不能从标签自动推断意图。")
    add("- 原始记录："
        "`sft_data/deep_phased_investigation_14146_20261218/records.json`、"
        "`runs/pilot3/`、`runs/rest13/`；基线：`baseline_16.json`；"
        "复现：`python scripts/analyze_deep_phased_14146.py`。")
    add("")
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
