#!/usr/bin/env python3
"""Read-only helpers for §14.199.1 controller final audit (no runtime changes).

Reads historical §14.198 records/traces/manifests through the frozen §14.198
helpers; never writes to historical files or runs MLLM/experts/GPU.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import full_regression_14198_common as C  # noqa: E402

EXP14198 = C.EXP
AUDIT = ROOT / "sft_data/controller_final_audit_14199_1_20261225"
SYSTEM_FAILURE = "SYSTEM_FAILURE"
ARMS = ("A0", "A1", "B0", "B1")
MODE_BY_ARM = {"A0": "fast", "A1": "fast", "B0": "deep", "B1": "deep"}


def jload(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def write_json(path, obj):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def write_csv(path, rows, fields=None):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        p.write_text("", encoding="utf-8")
        return
    if fields is None:
        fields = list(rows[0].keys())
    with open(p, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for row in rows:
            w.writerow({k: ("" if row.get(k) is None else row.get(k)) for k in fields})


def sha16(text: str) -> str:
    return hashlib.sha256(str(text).encode("utf-8")).hexdigest()[:16]


def rel_to_review(path) -> str:
    """Path relative to review/ (used by the local workbench)."""
    p = Path(path)
    if not p.is_absolute():
        p = ROOT / p
    try:
        return str(p.relative_to(AUDIT / "review"))
    except ValueError:
        try:
            rel = p.relative_to(ROOT)
            return "../../../" + str(rel)
        except ValueError:
            return str(p)


def rel_to_project(path) -> str:
    p = Path(path)
    if not p.is_absolute():
        p = ROOT / p
    try:
        return str(p.relative_to(ROOT))
    except ValueError:
        return str(p)


def load_all():
    arms = C.load_all_arm_records()
    truth = C.load_truth_samples()
    return arms, truth


def project_from_trace(trace: dict) -> dict:
    """Independent raw/formal projection directly from trace final_status."""
    fv = trace.get("final_verdict") if isinstance(trace.get("final_verdict"), dict) else {}
    fs = fv.get("final_status") if isinstance(fv.get("final_status"), dict) else {}
    accepted = bool(fs.get("verdict_accepted"))
    submitted = bool(fs.get("model_submitted") and fs.get("model_verdict_legal"))
    ro = fv.get("verdict")
    rl = fv.get("local_manipulation")
    raw_o = ro if submitted and ro in ("Real", "Fake", "Uncertain") else SYSTEM_FAILURE
    raw_l = rl if submitted and rl in ("Tampered", "Not tampered", "Uncertain") else SYSTEM_FAILURE
    val_o = ro if accepted and ro in ("Real", "Fake", "Uncertain") else SYSTEM_FAILURE
    val_l = rl if accepted and rl in ("Tampered", "Not tampered", "Uncertain") else SYSTEM_FAILURE
    regions = fv.get("suspicious_regions")
    if not isinstance(regions, list):
        regions = []
    return {
        "final_status": fs,
        "accepted": accepted,
        "raw_overall": raw_o,
        "raw_local": raw_l,
        "formal_overall": val_o,
        "formal_local": val_l,
        "raw_regions": regions if submitted else [],
        "valid_regions": regions if accepted else [],
        "recorded_overall": ro,
        "recorded_local": rl,
    }


def speech_turns(trace: dict) -> list:
    """Compact conversation timeline (full model/feedback text, evidence summarized)."""
    out = []
    conv = trace.get("conversations") or []
    for idx, msg in enumerate(conv):
        if not isinstance(msg, dict):
            continue
        role = msg.get("from")
        val = msg.get("value") or ""
        item = {
            "index": idx, "from": role, "chars": len(val),
            "images": len(msg.get("image_paths") or []),
        }
        if role == "gpt":
            item["kind"] = "model_output"
            item["text"] = val
        elif val.startswith("[System:"):
            item["kind"] = system_kind(val)
            item["text"] = val
        elif val.lstrip().startswith("{"):
            item["kind"] = "evidence_or_token_json"
            item["text_excerpt"] = val[:900]
            item["text_chars"] = len(val)
        else:
            item["kind"] = "initial_user_or_evidence"
            item["text"] = val[:2000]
        out.append(item)
    return out


def system_kind(text: str) -> str:
    if "快判 Real 复核" in text:
        return "feedback:fast_real_review"
    if "LAST CHECK" in text:
        return "feedback:last_check"
    if "结案前检查" in text:
        return "feedback:closing_gap_fast"
    if "客观事实校验" in text:
        return "feedback:objective_validation"
    if "结案输出格式" in text:
        return "feedback:final_format_contract"
    if "你的结论引用了本会话不存在的证据" in text:
        return "feedback:evidence_correction"
    if "同区证据引用核对" in text:
        return "feedback:same_region_correction"
    if "本会话状态" in text:
        return "state_note"
    if "局部证据复核提示" in text:
        return "hint:local_second_expert"
    if "快判局部证据提示" in text:
        return "hint:fast_local_evidence"
    if "深判局部证据提示" in text:
        return "hint:deep_local_evidence"
    if "输出格式错误" in text:
        return "format_correction_injected"
    if "协议要求每轮只有一个动作" in text:
        return "protocol_violation_feedback"
    if "本轮复核只允许重写裁决" in text:
        return "permission_refusal_feedback"
    if "最终裁决一致性校验" in text:
        return "label_conflict_feedback"
    if "结论字段检查" in text:
        return "feedback:certainty"
    if "工具" in text and "已在本会话" in text:
        return "feedback:duplicate_tool"
    if "不提供" in text and "可用工具" in text:
        return "feedback:unavailable_tool"
    if "执行失败" in text:
        return "feedback:tool_failure"
    return "feedback:other_system"


def candidate_table(trace: dict) -> list:
    fv = trace.get("final_verdict") if isinstance(trace.get("final_verdict"), dict) else {}
    out = []
    for tok in trace.get("evidence_chain") or []:
        if not isinstance(tok, dict):
            continue
        own = []
        for c in tok.get("candidate_regions") or []:
            if not isinstance(c, dict):
                continue
            own.append({
                "candidate_id": c.get("candidate_id"),
                "bbox_normalized_1000": c.get("bbox_normalized_1000"),
                "sources": c.get("sources"),
                "mean_response": c.get("mean_response"),
                "reliability": c.get("reliability"),
                "area_fraction": c.get("area_fraction"),
                "strong_candidate": c.get("strong_candidate"),
                "strength_basis": c.get("strength_basis"),
                "per_source": c.get("per_source"),
                "overlap": c.get("overlap"),
            })
        out.append({
            "evidence_id": tok.get("evidence_id"),
            "source": tok.get("source"),
            "call_id": tok.get("call_id"),
            "capability": tok.get("capability"),
            "status": tok.get("status", "measured"),
            "raw_metric": tok.get("raw_metric"),
            "threshold": tok.get("threshold"),
            "phenomenon": tok.get("phenomenon"),
            "candidates": own,
            "pim_region_check": tok.get("pim_region_check"),
        })
    return out


def model_call_summary(record: dict, full_last: int = 2) -> list:
    mcs = record.get("model_calls") or []
    out = []
    for i, mc in enumerate(mcs):
        if not isinstance(mc, dict):
            continue
        raw = mc.get("raw_output") or ""
        eff = mc.get("effective_output") or raw
        item = {
            "index": i,
            "turn": mc.get("turn"),
            "attempt": mc.get("attempt"),
            "valid": mc.get("valid"),
            "format_error_code": mc.get("format_error_code"),
            "format_error": mc.get("format_error"),
            "protocol_mode": mc.get("protocol_mode"),
            "repetition_detected": mc.get("repetition_detected"),
            "repair_type": mc.get("repair_type"),
            "raw_chars": len(raw),
            "raw_sha16": sha16(raw),
            "effective_chars": len(eff),
            "prompt_sha16": mc.get("prompt_sha256"),
            "input_tokens": (mc.get("input_stats") or {}).get("input_tokens"),
            "image_tokens": (mc.get("input_stats") or {}).get("image_tokens"),
            "generated_tokens": (mc.get("generation_stats") or {}).get("generated_tokens"),
            "truncated": (mc.get("generation_stats") or {}).get("truncated"),
            "correction_from_previous_attempt": mc.get("correction_from_previous_attempt"),
        }
        if i >= len(mcs) - full_last or not mc.get("valid"):
            item["raw_output"] = raw
            item["effective_output"] = eff
        else:
            item["output_excerpt"] = eff[:500]
        out.append(item)
    return out


def trace_permissions(trace: dict) -> list:
    meta = trace.get("metadata") if isinstance(trace.get("metadata"), dict) else {}
    rows = []
    for snap in meta.get("investigation_state_snapshots") or []:
        if not isinstance(snap, dict):
            continue
        s = snap.get("snapshot") if isinstance(snap.get("snapshot"), dict) else {}
        ec = s.get("execution_context") if isinstance(s.get("execution_context"), dict) else {}
        rows.append({
            "label": snap.get("label"),
            "turn": snap.get("turn"),
            "phase": snap.get("phase"),
            "tools_allowed": ec.get("tools_allowed"),
            "allowed_tools": ec.get("allowed_tools"),
            "expert_calls_used": ec.get("expert_calls_used"),
            "expert_calls_remaining": ec.get("expert_calls_remaining"),
            "model_turns_used": ec.get("model_turns_used"),
            "model_turns_remaining": ec.get("model_turns_remaining"),
            "budget_exhausted": ec.get("budget_exhausted"),
            "restriction_reason": ec.get("restriction_reason"),
            "forcing_reason": ec.get("forcing_reason"),
        })
    return rows


def trace_events(record: dict) -> list:
    out = []
    for ev in record.get("investigation_events") or []:
        if not isinstance(ev, dict):
            continue
        slim = {k: ev.get(k) for k in (
            "seq", "kind", "turn", "model_turn", "action", "tool", "source",
            "requested_bbox", "verdict", "local_manipulation", "label_conflict",
            "calls", "trigger", "reason", "trigger_feedback_kinds",
            "evidence_ids_before", "status")}
        if ev.get("planning_excerpt"):
            slim["planning_excerpt"] = str(ev.get("planning_excerpt"))[:400]
        out.append(slim)
    return out
