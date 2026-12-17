#!/usr/bin/env python3
"""§14.143 deep-abstention diagnosis (offline; no runtime changes, no inference).

Selects the 33 images where fixed dual-expert D is correct on both overall and
local while autonomous deep G ends local=Uncertain, compares their existing
records/traces/expert evidence, classifies causes and writes the diagnosis
report and 33-image per-image comparison artifacts.

Reads final v2.1 baseline metadata from ``main`` and raw records/traces from
the preserved raw-data worktree on the experiment branch.  No model or expert
is invoked.
"""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from utils.parser import Parser  # noqa: E402

DEFAULT_RAW_ROOT = Path("/root/autodl-tmp/innovation_project_base200_raw_14142")
DEFAULT_BASELINE_REL = Path("sft_data/base200_full_comparison_14142_20261216")
DEFAULT_OUT_REL = Path("sft_data/deep_abstention_diagnosis_14143_20261217")
KNOWN_TOOLS = ("probe", "trufor", "pim")
RAW_BRANCH = "codex/base200-full-comparison"
RAW_DATA_COMMIT = "4a99d8f4"
MAIN_BASELINE_COMMIT = "5b32d5cd"

CAUSE_META = {
    "A1": {
        "label": "TruFor 无高响应候选（低分/0 候选），模型仍以低分不排除编辑/局部未测量/PIM 未测保留 Uncertain",
        "short": "A1 无TruFor高响应候选仍Uncertain",
        "desc": (
            "TruFor 图级分数低于阈值且没有自有高响应候选（候选数=0）。"
            "模型没有按共享规则把“低分且无高响应区域”落为 Not tampered，"
            "而是以“低分不构成未编辑证明 / 局部工具未测量 / PIM 尚未测量”等理由保留 Uncertain。"
        ),
    },
    "A2": {
        "label": "TruFor 有高响应候选但均未达强候选（中等响应/可靠性不足），模型认为不足以 Tampered 也不足以 Not tampered，保留 Uncertain",
        "short": "A2 非强候选两不靠仍Uncertain",
        "desc": (
            "TruFor 有 1–3 个自有候选，但没有任何 strong_candidate（响应<0.75 或同区可靠性<0.60）；"
            "模型承认候选不足以支持 Tampered，却没有落为 Not tampered，"
            "以“无法排除局部编辑 / 未达到强候选 / 缺少能解释热区的具体结构 / 证据不足”保留 Uncertain。"
            "其中 PIM 路径 10 例全部 unedited：PIM 无自有候选 3 例、PIM 自有非强候选 5 例、PIM 自有强候选 2 例。"
        ),
    },
    "A3": {
        "label": "TruFor 已有强候选（响应≥0.75 且同区可靠性≥0.60），模型仍以画面自然/无可见编辑痕迹/可能生成纹理否定并保留 Uncertain",
        "short": "A3 强候选被画面自然否定",
        "desc": (
            "5 张编辑图中有 3 张 TruFor 返回 strong_candidate=true 的强候选；"
            "共享提示明确强响应+高可靠性且无具体同区反证可独立支持 Tampered、无需肉眼看出修改，"
            "但 G 以“原图内容自然/无可见编辑痕迹/可能源于生成纹理”为由拒绝采纳，最终保留 Uncertain（#15/#33 总体还判 Real）。"
        ),
    },
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> Optional[str]:
    try:
        return sha256_bytes(path.read_bytes())
    except OSError:
        return None


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def parse_verdict_safe(raw_out: str) -> Optional[dict]:
    vd = Parser.parse_verdict(raw_out)
    if vd:
        return vd
    # Fallback only for display/analysis of malformed outputs; valid baseline
    # sessions parse through Parser above.
    m = re.search(r"<verdict>\s*(.*?)\s*</verdict>", raw_out or "", re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except Exception:
        return None


def parse_calls_raw(raw_out: str) -> List[str]:
    try:
        calls, _verdicts, _unclosed, _stripped = Parser._scan_top_level(
            raw_out or "", known_tools=KNOWN_TOOLS)
        return [str(name) for name, _bbox in calls]
    except Exception:
        return []


def parse_output(raw_out: str) -> dict:
    calls = parse_calls_raw(raw_out)
    verdict = parse_verdict_safe(raw_out)
    reasoning = Parser.parse_reasoning(raw_out) or ""
    planning = Parser.parse_planning(raw_out) or ""
    if calls:
        action = "call:" + ",".join(calls)
        kind = "call"
    elif verdict is not None and (verdict.get("verdict") or verdict.get("local_manipulation")):
        action = "verdict"
        kind = "verdict"
    else:
        action = "other"
        kind = "other"
    return {
        "kind": kind,
        "action": action,
        "calls": calls,
        "verdict": verdict,
        "reasoning": reasoning,
        "planning": planning,
        "effective_body": reasoning or planning,
    }


def classify_system_message(text: str) -> Tuple[str, List[str]]:
    if text.startswith("{") or text.startswith("<image>"):
        return "not_system", []
    if text.startswith("[System: 本会话状态"):
        return "state", []
    if text.startswith("[System: LAST CHECK"):
        kinds = []
        for key, needle in (
            ("closing_consistency", "深判结案一致性复核"),
            ("coverage_review", "深判证据覆盖复核"),
            ("local_closing", "深判局部结案复核"),
            ("candidate_exclusion", "深判 Not tampered 候选复核"),
            ("closing_gap", "结案补测复核"),
        ):
            if needle in text:
                kinds.append(key)
        return "last_check", kinds
    if text.startswith("[System: 局部证据复核提示"):
        return "local_followup_hint", []
    if text.startswith("[System: 深判局部证据提示"):
        return "deep_local_hint", []
    if text.startswith("[System: 结案输出格式"):
        return "format_rewrite", []
    if text.startswith("[System: 结论字段检查"):
        return "certainty_check", []
    if text.startswith("[System: 你的结论引用了"):
        return "evidence_citation_check", []
    if text.startswith("[System:"):
        return "other_system", []
    return "user_other", []


def resolve_trace(raw_root: Path, trace_path: str) -> Path:
    p = Path(trace_path)
    candidates = [p] if p.is_absolute() else [raw_root / p]
    for cand in candidates:
        if cand.exists():
            return cand
    raise FileNotFoundError(
        f"trace not found: {trace_path!r} under raw root {raw_root}; "
        "create the raw-data worktree described in DATA_SOURCES.md"
    )


def resolve_evidence_image(path: str, evidence_root: Path, raw_root: Path) -> Optional[Path]:
    p = Path(path)
    if p.is_absolute():
        return p if p.exists() else None
    for base in (evidence_root, raw_root):
        cand = base / p
        if cand.exists():
            return cand
    return None


def compress_candidate(cand: dict) -> dict:
    if not isinstance(cand, dict):
        return {}
    out = {
        "candidate_id": cand.get("candidate_id"),
        "bbox_normalized_1000": cand.get("bbox_normalized_1000"),
        "sources": cand.get("sources"),
        "own_evidence": cand.get("own_evidence"),
        "other_expert_only": cand.get("other_expert_only"),
        "mean_response": cand.get("mean_response"),
        "reliability": cand.get("reliability"),
        "reliability_source": cand.get("reliability_source"),
        "strong_candidate": cand.get("strong_candidate"),
        "strength_basis": cand.get("strength_basis"),
        "area_fraction": cand.get("area_fraction"),
        "response_band": cand.get("response_band"),
        "reliability_band": cand.get("reliability_band"),
        "cross_expert_overlap_iou": cand.get("cross_expert_overlap_iou"),
    }
    per_source = cand.get("per_source") or {}
    if per_source:
        out["per_source"] = {}
        for src, src_obj in per_source.items():
            if not isinstance(src_obj, dict):
                continue
            out["per_source"][src] = {
                "bbox_normalized_1000": src_obj.get("bbox_normalized_1000"),
                "mean_response": src_obj.get("mean_response"),
                "reliability": src_obj.get("reliability"),
                "strong_candidate": src_obj.get("strong_candidate"),
                "strength_basis": src_obj.get("strength_basis"),
                "response_band": src_obj.get("response_band"),
                "reliability_band": src_obj.get("reliability_band"),
            }
    return out


def summarize_trufor(ev: dict, per_image_row: dict) -> dict:
    cands = [c for c in (ev.get("candidate_regions") or []) if isinstance(c, dict)]
    any_strong = any(bool(c.get("strong_candidate")) for c in cands)
    top = cands[0] if cands else None
    score = ev.get("score") or {}
    expert = per_image_row.get("expert") or {}
    return {
        "score": score.get("value"),
        "threshold": score.get("threshold"),
        "band_note": score.get("band_note"),
        "raw_band": score.get("raw_band"),
        "direction_for_this_value": score.get("direction_for_this_value"),
        "candidate_count": len(cands),
        "any_strong_candidate": any_strong,
        "top_candidate": compress_candidate(top) if top else None,
        "candidate_regions": [compress_candidate(c) for c in cands],
        "candidate_status": ev.get("candidate_status"),
        "candidate_followup_hint": ev.get("candidate_followup_hint"),
        "map_metrics": expert.get("trufor_map_metrics"),
        "region_summary": expert.get("trufor_region_summary"),
        "visual_artifacts": ev.get("visual_artifacts"),
        "evidence_id": ev.get("evidence_id"),
    }


def summarize_pim(ev: Optional[dict], per_image_row: dict) -> Optional[dict]:
    if not ev:
        return None
    cands = [c for c in (ev.get("candidate_regions") or []) if isinstance(c, dict)]
    own = [c for c in cands if c.get("own_evidence")]
    other = [c for c in cands if not c.get("own_evidence")]
    own_strong = any(bool(c.get("strong_candidate")) for c in own)
    merged_same_region = [
        c for c in cands
        if isinstance(c.get("per_source"), dict)
        and "trufor" in c["per_source"] and "pim" in c["per_source"]
    ]
    if not own:
        pim_own_category = "no_own_candidate"
    elif own_strong:
        pim_own_category = "own_strong_candidate"
    else:
        pim_own_category = "own_nonstrong_candidate"
    score = ev.get("score") or {}
    expert = per_image_row.get("expert") or {}
    return {
        "score_available": score.get("score_available"),
        "score_value": score.get("value"),
        "own_candidate_count": len(own),
        "other_candidate_count": len(other),
        "own_strong_candidate": own_strong,
        "own_category": pim_own_category,
        "own_candidates": [compress_candidate(c) for c in own],
        "other_candidates": [compress_candidate(c) for c in other],
        "merged_same_region_candidates": [compress_candidate(c) for c in merged_same_region],
        "pim_region_check": ev.get("pim_region_check"),
        "candidate_status": ev.get("candidate_status"),
        "candidate_followup_hint": ev.get("candidate_followup_hint"),
        "map_metrics": expert.get("pim_map_metrics"),
        "region_summary": expert.get("pim_region_summary"),
        "visual_artifacts": ev.get("visual_artifacts"),
        "evidence_id": ev.get("evidence_id"),
    }


def extract_evidence(rec: dict) -> Tuple[List[dict], Dict[str, dict]]:
    """Return ordered evidence messages and first dict per expert."""
    ordered = []
    by_expert: Dict[str, dict] = {}
    for idx, c in enumerate(rec.get("conversations") or []):
        if c.get("from") != "user":
            continue
        value = str(c.get("value") or "")
        if not value.startswith("{"):
            continue
        try:
            obj = json.loads(value)
        except Exception:
            continue
        entry = {
            "message_index": idx,
            "obj": obj,
            "image_paths": list(c.get("image_paths") or []),
        }
        ordered.append(entry)
        expert = obj.get("expert")
        if expert and expert not in by_expert:
            by_expert[expert] = entry
    return ordered, by_expert


def evidence_base_for_compare(obj: dict) -> dict:
    base = copy.deepcopy(obj)
    base.pop("candidate_followup_hint", None)
    return base


def extract_model_calls(rec: dict, group: str) -> dict:
    metadata = rec.get("metadata") or {}
    calls = []
    valid_verdict_rounds = []
    action_sequence = []
    for mc in metadata.get("model_calls") or []:
        raw_out = str(mc.get("raw_output") or "")
        parsed = parse_output(raw_out)
        record = {
            "turn": mc.get("turn"),
            "attempt": mc.get("attempt"),
            "valid": bool(mc.get("valid")),
            "format_error": mc.get("format_error"),
            "protocol_mode": mc.get("protocol_mode"),
            "images_attached": mc.get("images_attached"),
            "messages_len": mc.get("messages_len"),
            "prompt_sha256": mc.get("prompt_sha256"),
            "input_stats": mc.get("input_stats"),
            "generation_stats": mc.get("generation_stats"),
            "raw_output": raw_out,
            "kind": parsed["kind"],
            "action": parsed["action"],
            "calls": parsed["calls"],
            "verdict_obj": parsed["verdict"],
            "reasoning": parsed["reasoning"],
            "planning": parsed["planning"],
            "effective_body": parsed["effective_body"],
        }
        if parsed["verdict"] is not None and record["kind"] == "verdict":
            record["overall"] = parsed["verdict"].get("verdict")
            record["local_manipulation"] = parsed["verdict"].get("local_manipulation")
            record["certainty"] = parsed["verdict"].get("certainty")
            record["report"] = parsed["verdict"].get("report")
            record["primary_evidence"] = parsed["verdict"].get("primary_evidence")
            record["suspicious_regions"] = parsed["verdict"].get("suspicious_regions")
            if record["overall"] or record["local_manipulation"]:
                valid_verdict_rounds.append(len(calls))
        calls.append(record)
        action_sequence.append(record["action"])
    forced = []
    if group == "D_fixed_dual":
        for fc in metadata.get("forced_calls") or []:
            forced.append({
                "turn": fc.get("turn"),
                "call": fc.get("call"),
                "raw_output": fc.get("raw_output"),
                "forced": True,
            })
    return {
        "model_calls": calls,
        "valid_verdict_round_indices": valid_verdict_rounds,
        "verdict_rounds": [calls[i] for i in valid_verdict_rounds],
        "action_sequence": action_sequence,
        "forced_calls": forced,
        "forced_call_sequence": metadata.get("forced_call_sequence") or [],
        "forced_call_count": metadata.get("forced_call_count", len(forced)),
        "model_call_count": len(calls),
        "model_call_attempts": len(calls),
        "valid_model_calls": sum(1 for c in calls if c["valid"]),
    }


def extract_controller_messages(rec: dict) -> dict:
    messages = []
    counts = Counter()
    samples = []
    for idx, c in enumerate(rec.get("conversations") or []):
        if c.get("from") != "user":
            continue
        value = str(c.get("value") or "")
        kind, subtypes = classify_system_message(value)
        if kind in ("not_system", "user_other"):
            continue
        msg = {
            "message_index": idx,
            "kind": kind,
            "subtypes": subtypes,
            "text": value,
        }
        messages.append(msg)
        counts[kind] += 1
        if kind == "last_check":
            for st in subtypes:
                counts["last_check." + st] += 1
    return {"messages": messages, "counts": dict(counts)}


def summarize_last_check_checks(metadata: dict) -> List[dict]:
    out = []
    for ch in metadata.get("last_check_checks") or []:
        if not isinstance(ch, dict):
            continue
        out.append({
            "turn": ch.get("turn"),
            "mode": ch.get("mode"),
            "kind": ch.get("kind"),
            "candidate_verdict": ch.get("candidate_verdict"),
            "uncertain_dimensions": ch.get("uncertain_dimensions"),
            "cited_experts": ch.get("cited_experts"),
            "cited_tools": ch.get("cited_tools"),
            "called_tool": ch.get("called_tool"),
            "issues": ch.get("issues"),
            "candidate_ids": ch.get("candidate_ids"),
            "candidate_bboxes": ch.get("candidate_bboxes"),
            "candidate_sources": ch.get("candidate_sources"),
            "candidate_reliabilities": ch.get("candidate_reliabilities"),
            "policy_reasons": ch.get("policy_reasons"),
            "tools": ch.get("tools"),
            "evidence_ids": ch.get("evidence_ids"),
            "evidence": ch.get("evidence"),
            "after_check": ch.get("after_check"),
            "allows_retest": ch.get("allows_retest"),
            "applicable_tools": ch.get("applicable_tools"),
            "retest_permission_reason": ch.get("retest_permission_reason"),
            "action_permission": ch.get("action_permission"),
        })
    return out


def summarize_audit_rounds(metadata: dict) -> List[dict]:
    audit = metadata.get("review_action_permission_audit") or {}
    rounds = []
    for rd in audit.get("rounds") or []:
        entries = []
        for entry in rd.get("review_entries") or []:
            entries.append({
                "kind": entry.get("kind"),
                "issues": entry.get("issues"),
                "candidate_ids": entry.get("candidate_ids"),
                "substantive": entry.get("substantive"),
                "applicable_tools": entry.get("applicable_tools"),
                "allows_retest": entry.get("allows_retest"),
                "retest_permission_reason": entry.get("retest_permission_reason"),
                "check_turn": entry.get("check_turn"),
                "check_after": entry.get("check_after"),
            })
        rounds.append({
            "review_round_id": rd.get("review_round_id"),
            "feedback_turn": rd.get("feedback_turn"),
            "source_verdict_round_index": rd.get("source_verdict_round_index"),
            "source_verdict": rd.get("source_verdict"),
            "review_types": rd.get("review_types"),
            "review_entries": entries,
            "permission": rd.get("permission"),
            "feedback_text": rd.get("feedback_text"),
            "model_action": rd.get("model_action"),
            "resolved_turn": rd.get("resolved_turn"),
            "model_response_turn": rd.get("model_response_turn"),
            "model_protocol_mode": rd.get("model_protocol_mode"),
            "allowed_retest": rd.get("allowed_retest"),
            "retest_allowed": rd.get("retest_allowed"),
            "model_verdict": rd.get("model_verdict"),
            "model_local_manipulation": rd.get("model_local_manipulation"),
            "model_report": rd.get("model_report"),
            "model_reasoning": rd.get("model_reasoning"),
            "model_planning": rd.get("model_planning"),
            "model_calls_requested": rd.get("model_calls_requested"),
            "called_tools": rd.get("called_tools"),
            "next_verdict": rd.get("next_verdict"),
            "next_local_manipulation": rd.get("next_local_manipulation"),
            "new_evidence_added_after_review": rd.get("new_evidence_added_after_review"),
            "new_tools_after_review": rd.get("new_tools_after_review"),
            "judgment_after_review": rd.get("judgment_after_review"),
            "local_downgraded_after_review": rd.get("local_downgraded_after_review"),
            "downgraded_without_new_evidence": rd.get("downgraded_without_new_evidence"),
            "candidate_strength_review": rd.get("candidate_strength_review"),
            "candidate_exclusion_review": rd.get("candidate_exclusion_review"),
        })
    return rounds


def image_hash_compare(paths_d: List[str], paths_g: List[str], evidence_root: Path, raw_root: Path) -> dict:
    def hashes(paths: List[str]) -> List[Optional[str]]:
        out = []
        for p in paths:
            fp = resolve_evidence_image(p, evidence_root, raw_root)
            out.append(sha256_file(fp) if fp else None)
        return out

    hd = hashes(paths_d)
    hg = hashes(paths_g)
    all_present = all(x is not None for x in hd + hg)
    return {
        "D_image_paths": paths_d,
        "G_image_paths": paths_g,
        "D_image_sha256": hd,
        "G_image_sha256": hg,
        "files_present": all_present,
        "identical": bool(all_present and hd == hg and len(hd) == len(hg)),
        "path_lists_identical": paths_d == paths_g,
        "count_D": len(paths_d),
        "count_G": len(paths_g),
    }


def sentence_has_pim_unmeasured(text: str) -> bool:
    for seg in re.split(r"[。；;\n]", text or ""):
        if not re.search(r"PIM|pim", seg):
            continue
        if re.search(r"(已测量|已测|均已测|测量完成)", seg):
            continue
        if re.search(r"(尚未测量|尚未调用|未测量|未调用)", seg):
            return True
    return False


def reasoning_flags(text: str) -> dict:
    text = text or ""
    return {
        "unmeasured_or_uncalled_mentioned": bool(re.search(r"尚未测量|未测量|未调用|尚未调用|未检测", text)),
        "pim_unmeasured_mentioned": sentence_has_pim_unmeasured(text),
        "cannot_exclude_mentioned": bool(re.search(r"无法排除|不能排除|不排除|无法确认|不能确认|无法确定|不能确定", text)),
        "evidence_insufficient_mentioned": bool(re.search(r"证据不足|不足以|不够|未达强|未达到强|未达强档|未达到强档|未达强候选|未达到强候选|不构成强", text)),
        "not_tampered_insufficient": bool(re.search(
            r"不足以支持.{0,12}Not tampered|不支持.{0,12}Not tampered|"
            r"不能.{0,12}Not tampered|无法.{0,12}Not tampered|"
            r"不足以证明.{0,12}(局部)?未(被)?编辑|不能证明.{0,12}(局部)?未(被)?编辑", text)),
        "strong_threshold_mentioned": bool(re.search(r"strong_candidate|强候选|强档", text)),
        "natural_or_no_visible_edit_mentioned": bool(re.search(
            r"自然|无可见.{0,8}(编辑|痕迹)|无明显.{0,8}(编辑|痕迹|异常)|"
            r"无.{0,6}编辑痕迹|可能源于生成|生成过程", text)),
        "says_local_unmeasured_after_measurement": bool(re.search(
            r"局部(?:编辑|工具|篡改)?[^。；;\n]{0,8}(?:尚未测量|未测量|未调用|尚未调用)", text)),
    }


def find_sentences(text: str, pattern: str) -> List[str]:
    out = []
    for seg in re.split(r"[。；;\n]", text or ""):
        if re.search(pattern, seg):
            out.append(seg.strip())
    return [s for s in out if s]


def build_per_image_record(
    idx: int,
    row: dict,
    D_rec: dict,
    G_rec: dict,
    baseline_row: dict,
    evidence_root: Path,
    raw_root: Path,
) -> dict:
    sample_id = row["sample_id"]
    truth = row["truth"]
    truth_local = row["truth_local"]
    D_meta = D_rec.get("metadata") or {}
    G_meta = G_rec.get("metadata") or {}
    D_final_trace = D_rec.get("final_verdict") or {}
    G_final_trace = G_rec.get("final_verdict") or {}

    D_ev_ordered, D_ev = extract_evidence(D_rec)
    G_ev_ordered, G_ev = extract_evidence(G_rec)

    probe_D = D_ev.get("probe", {}).get("obj")
    probe_G = G_ev.get("probe", {}).get("obj")
    trufor_D = D_ev.get("trufor", {}).get("obj")
    trufor_G = G_ev.get("trufor", {}).get("obj")
    pim_G = G_ev.get("pim", {}).get("obj")

    probe_base_equal = bool(probe_D is not None and probe_G is not None and evidence_base_for_compare(probe_D) == evidence_base_for_compare(probe_G))
    trufor_base_equal = bool(trufor_D is not None and trufor_G is not None and evidence_base_for_compare(trufor_D) == evidence_base_for_compare(trufor_G))
    trufor_hint_only_diff = None
    if trufor_D is not None and trufor_G is not None:
        diff_keys = sorted(k for k in set(trufor_D) | set(trufor_G) if trufor_D.get(k) != trufor_G.get(k))
        trufor_hint_only_diff = diff_keys
    probe_img_cmp = image_hash_compare(
        D_ev.get("probe", {}).get("image_paths") or [],
        G_ev.get("probe", {}).get("image_paths") or [],
        evidence_root, raw_root,
    )
    trufor_img_cmp = image_hash_compare(
        D_ev.get("trufor", {}).get("image_paths") or [],
        G_ev.get("trufor", {}).get("image_paths") or [],
        evidence_root, raw_root,
    )
    pim_img_paths = G_ev.get("pim", {}).get("image_paths") or []
    pim_img_hashes = []
    for p in pim_img_paths:
        fp = resolve_evidence_image(p, evidence_root, raw_root)
        pim_img_hashes.append({"path": p, "sha256": sha256_file(fp) if fp else None})

    D_calls = extract_model_calls(D_rec, "D_fixed_dual")
    G_calls = extract_model_calls(G_rec, "G_auto_deep")
    D_msgs = extract_controller_messages(D_rec)
    G_msgs = extract_controller_messages(G_rec)
    D_checks = summarize_last_check_checks(D_meta)
    G_checks = summarize_last_check_checks(G_meta)
    D_audit = summarize_audit_rounds(D_meta)
    G_audit = summarize_audit_rounds(G_meta)

    D_verdicts = D_calls["verdict_rounds"]
    G_verdicts = G_calls["verdict_rounds"]
    if not G_verdicts:
        raise RuntimeError(f"no verdict parsed for G {sample_id}")
    if not D_verdicts:
        raise RuntimeError(f"no verdict parsed for D {sample_id}")
    # Verify parsed final labels against corrected per_image row.
    g_raw_overall = row["groups"]["G_auto_deep"].get("raw_verdict")
    g_raw_local = row["groups"]["G_auto_deep"].get("raw_local")
    d_raw_overall = row["groups"]["D_fixed_dual"].get("raw_verdict")
    d_raw_local = row["groups"]["D_fixed_dual"].get("raw_local")
    assert G_verdicts[-1]["overall"] == g_raw_overall, (sample_id, G_verdicts[-1]["overall"], g_raw_overall)
    assert G_verdicts[-1]["local_manipulation"] == g_raw_local, (sample_id, G_verdicts[-1]["local_manipulation"], g_raw_local)
    assert D_verdicts[-1]["overall"] == d_raw_overall, (sample_id, D_verdicts[-1]["overall"], d_raw_overall)
    assert D_verdicts[-1]["local_manipulation"] == d_raw_local, (sample_id, D_verdicts[-1]["local_manipulation"], d_raw_local)

    G_first = G_verdicts[0]
    G_final = G_verdicts[-1]
    D_first = D_verdicts[0]
    D_final = D_verdicts[-1]

    # Calls executed before first verdict in G (actions, not planning prose).
    first_verdict_index = G_calls["valid_verdict_round_indices"][0]
    calls_before_g_first = []
    for mc in G_calls["model_calls"][:first_verdict_index]:
        calls_before_g_first.extend(mc.get("calls") or [])
    D_first_index = D_calls["valid_verdict_round_indices"][0]
    calls_before_d_first = []
    for mc in D_calls["model_calls"][:D_first_index]:
        calls_before_d_first.extend(mc.get("calls") or [])
    # D forced calls are part of execution before its first real verdict.
    d_executed_order = list(row["groups"]["D_fixed_dual"].get("executed_order") or [])
    g_executed_order = list(row["groups"]["G_auto_deep"].get("executed_order") or [])
    if d_executed_order:
        calls_before_d_first = d_executed_order[: len([x for x in calls_before_d_first])] if False else d_executed_order[:2]
    # G calls executed before first verdict should be prefix of executed order.
    g_local_calls_before_first = [c for c in calls_before_g_first if c in ("trufor", "pim")]

    trufor_summary = summarize_trufor(trufor_G, baseline_row)
    trufor_D_summary = summarize_trufor(trufor_D, baseline_row)
    probe_score = (probe_G.get("score") or {}).get("value") if probe_G else None
    probe_D_score = (probe_D.get("score") or {}).get("value") if probe_D else None
    pim_summary = summarize_pim(pim_G, baseline_row)

    G_final_body = G_final.get("effective_body") or ""
    G_final_text = " ".join([G_final_body, str(G_final.get("report") or "")])
    G_first_body = G_first.get("effective_body") or ""
    G_first_text = " ".join([G_first_body, str(G_first.get("report") or "")])
    D_final_body = D_final.get("effective_body") or ""
    D_final_text = " ".join([D_final_body, str(D_final.get("report") or "")])
    D_first_body = D_first.get("effective_body") or ""
    D_first_text = " ".join([D_first_body, str(D_first.get("report") or "")])

    flags_final = reasoning_flags(G_final_text)
    flags_first = reasoning_flags(G_first_text)
    flags_D_final = reasoning_flags(D_final_text)

    # Root cause (mutually exclusive primary category).
    tf_cands = trufor_summary["candidate_regions"]
    tf_any_strong = trufor_summary["any_strong_candidate"]
    if truth_local == "Tampered" and tf_any_strong:
        primary_cause = "A3"
    elif len(tf_cands) == 0:
        primary_cause = "A1"
    else:
        primary_cause = "A2"

    path_group = "different_path_pim" if g_executed_order != d_executed_order else "same_path"
    if path_group == "same_path":
        assert g_executed_order == ["probe", "trufor"], (sample_id, d_executed_order, g_executed_order)
    else:
        assert g_executed_order == ["probe", "trufor", "pim"], (sample_id, d_executed_order, g_executed_order)

    # Trajectories.
    D_trajectory = [f"{v['overall']}/{v['local_manipulation']}" for v in D_verdicts]
    G_trajectory = [f"{v['overall']}/{v['local_manipulation']}" for v in G_verdicts]
    G_action_trajectory = []
    for mc in G_calls["model_calls"]:
        if mc["kind"] == "call":
            G_action_trajectory.append(f"t{mc['turn']}:CALL({','.join(mc['calls'])})")
        elif mc["kind"] == "verdict":
            G_action_trajectory.append(f"t{mc['turn']}:V({mc['overall']}/{mc['local_manipulation']})")
        else:
            G_action_trajectory.append(f"t{mc['turn']}:OTHER(invalid={not mc['valid']})")
    D_action_trajectory = []
    for fc in D_calls["forced_calls"]:
        D_action_trajectory.append(f"forced{fc['turn']}:CALL({fc['call']})")
    for mc in D_calls["model_calls"]:
        if mc["kind"] == "call":
            D_action_trajectory.append(f"t{mc['turn']}:CALL({','.join(mc['calls'])})")
        elif mc["kind"] == "verdict":
            D_action_trajectory.append(f"t{mc['turn']}:V({mc['overall']}/{mc['local_manipulation']})")
        else:
            D_action_trajectory.append(f"t{mc['turn']}:OTHER")

    # G first-verdict stage: before local evidence (verified from action sequence and executed order).
    G_local_calls_before_first = [
        c for mc in G_calls["model_calls"][:first_verdict_index]
        for c in (mc.get("calls") or []) if c in ("trufor", "pim")
    ]

    D_final_target = {
        "first_overall": D_first["overall"],
        "first_local": D_first["local_manipulation"],
        "final_overall": D_final["overall"],
        "final_local": D_final["local_manipulation"],
        "first_turn": D_first.get("turn"),
        "final_turn": D_final.get("turn"),
        "first_report": D_first.get("report"),
        "first_effective_body": D_first_body,
        "final_report": D_final.get("report"),
        "final_effective_body": D_final_body,
        "trajectory": D_trajectory,
        "label_changed": D_trajectory[0] != D_trajectory[-1],
        "review_rounds": len(D_audit),
        "review_types": [t for rd in D_audit for t in (rd.get("review_types") or [])],
        "first_verdict_calls_before": d_executed_order[:2],
        "model_call_count": D_calls["model_call_count"],
        "action_trajectory": D_action_trajectory,
    }
    G_final_target = {
        "first_overall": G_first["overall"],
        "first_local": G_first["local_manipulation"],
        "final_overall": G_final["overall"],
        "final_local": G_final["local_manipulation"],
        "first_turn": G_first.get("turn"),
        "final_turn": G_final.get("turn"),
        "first_report": G_first.get("report"),
        "first_effective_body": G_first_body,
        "final_report": G_final.get("report"),
        "final_effective_body": G_final_body,
        "trajectory": G_trajectory,
        "label_changed": G_trajectory[0] != G_trajectory[-1],
        "ready_to_abstain_at_first_verdict": bool(G_first["local_manipulation"] == "Uncertain"),
        "calls_before_first_verdict": calls_before_g_first,
        "local_calls_before_first_verdict": G_local_calls_before_first,
        "first_verdict_images_attached": G_first.get("images_attached"),
        "review_rounds": len(G_audit),
        "review_types": [t for rd in G_audit for t in (rd.get("review_types") or [])],
        "model_call_count": G_calls["model_call_count"],
        "action_trajectory": G_action_trajectory,
        "overall_outcome": row["groups"]["G_auto_deep"].get("overall_outcome"),
        "local_outcome": row["groups"]["G_auto_deep"].get("local_outcome"),
        "correct_to_uncertain_transition": False,
    }
    if G_trajectory[0].endswith("/Tampered") or G_trajectory[0].endswith("/Not tampered"):
        first_local = G_first["local_manipulation"]
        if first_local == truth_local and G_final["local_manipulation"] == "Uncertain":
            G_final_target["correct_to_uncertain_transition"] = True

    # Subcategory labels for reporting.
    if primary_cause == "A1":
        if path_group == "same_path":
            cause_sub = "A1a 无候选+同路径未调PIM"
        else:
            cause_sub = "A1b 无候选+PIM路径(PIM中等候选)"
    elif primary_cause == "A2":
        if truth_local == "Tampered":
            cause_sub = "A2c 编辑图非强候选"
        elif path_group == "same_path":
            cause_sub = "A2a 未编辑+同路径非强候选"
        else:
            pc = pim_summary["own_category"] if pim_summary else "no_pim"
            cause_sub = "A2b 未编辑+PIM路径非强候选/" + {
                "no_own_candidate": "PIM无自有候选",
                "own_nonstrong_candidate": "PIM自有非强候选",
                "own_strong_candidate": "PIM自有强候选",
            }.get(pc, pc)
    else:
        cause_sub = "A3 编辑图强候选被否定"

    return {
        "index": idx,
        "order": row["order"],
        "sample_id": sample_id,
        "dataset": row["dataset"],
        "dataset_group": row.get("dataset_group"),
        "batch": row["batch"],
        "truth": truth,
        "truth_whole": row["truth_whole"],
        "truth_local": truth_local,
        "mask_ok": row.get("mask_ok"),
        "path_group": path_group,
        "D_trace_path": row["groups"]["D_fixed_dual"]["trace_path"],
        "G_trace_path": row["groups"]["G_auto_deep"]["trace_path"],
        "D_executed_order": d_executed_order,
        "G_executed_order": g_executed_order,
        "D_outcome": {
            "overall_outcome": row["groups"]["D_fixed_dual"].get("overall_outcome"),
            "local_outcome": row["groups"]["D_fixed_dual"].get("local_outcome"),
            "raw_overall": d_raw_overall,
            "raw_local": d_raw_local,
            "final_local": D_final["local_manipulation"],
        },
        "G_outcome": {
            "overall_outcome": row["groups"]["G_auto_deep"].get("overall_outcome"),
            "local_outcome": row["groups"]["G_auto_deep"].get("local_outcome"),
            "raw_overall": g_raw_overall,
            "raw_local": g_raw_local,
            "final_local": G_final["local_manipulation"],
        },
        "primary_cause": primary_cause,
        "primary_cause_label": CAUSE_META[primary_cause]["label"],
        "primary_cause_short": CAUSE_META[primary_cause]["short"],
        "cause_subcategory": cause_sub,
        "expert_evidence": {
            "probe": {
                "score_D": probe_D_score,
                "score_G": probe_score,
                "equal": probe_D_score == probe_score,
                "raw_band": ((probe_G or {}).get("score") or {}).get("raw_band"),
                "evidence_id": (probe_G or {}).get("evidence_id"),
                "evidence_json_base_equal": probe_base_equal,
                "images": probe_img_cmp,
            },
            "trufor": {
                **trufor_summary,
                "score_D": trufor_D_summary.get("score"),
                "evidence_id": trufor_summary.get("evidence_id"),
                "evidence_json_base_equal": trufor_base_equal,
                "json_diff_keys_D_vs_G": trufor_hint_only_diff,
                "images": trufor_img_cmp,
            },
            "pim": {
                **(pim_summary or {}),
                "called": pim_summary is not None,
                "image_paths": pim_img_paths,
                "image_sha256": pim_img_hashes,
            },
            "probe_trufor_identical_excluding_hint": bool(probe_base_equal and trufor_base_equal),
            "probe_trufor_images_identical": bool(probe_img_cmp["identical"] and trufor_img_cmp["identical"]),
            "trufor_candidate_hint_present_D": bool(trufor_D and trufor_D.get("candidate_followup_hint")),
            "trufor_candidate_hint_present_G": bool(trufor_G and trufor_G.get("candidate_followup_hint")),
            "pim_candidate_hint_present_G": bool(pim_G and pim_G.get("candidate_followup_hint")),
        },
        "context": {
            "D_system_prompt_chars": len(str((D_meta.get("system_prompt") or {}).get("text") or "")),
            "G_system_prompt_chars": len(str((G_meta.get("system_prompt") or {}).get("text") or "")),
            "D_system_prompt_sha256": (D_meta.get("system_prompt") or {}).get("sha256"),
            "G_system_prompt_sha256": (G_meta.get("system_prompt") or {}).get("sha256"),
            "D_available_tools": D_meta.get("available_tools"),
            "G_available_tools": G_meta.get("available_tools"),
            "D_state_message_count": D_msgs["counts"].get("state", 0),
            "G_state_message_count": G_msgs["counts"].get("state", 0),
            "G_local_followup_hint_count": G_msgs["counts"].get("local_followup_hint", 0),
            "D_local_followup_hint_count": D_msgs["counts"].get("local_followup_hint", 0),
            "G_deep_local_hint_count": G_msgs["counts"].get("deep_local_hint", 0),
            "D_deep_local_hint_count": D_msgs["counts"].get("deep_local_hint", 0),
            "G_candidate_followup_hints": G_meta.get("candidate_followup_hints") or [],
            "D_candidate_followup_hints": D_meta.get("candidate_followup_hints") or [],
            "G_images_attached_sequence": [mc.get("images_attached") for mc in G_calls["model_calls"]],
            "D_images_attached_sequence": [mc.get("images_attached") for mc in D_calls["model_calls"]],
        },
        "D": D_final_target,
        "G": G_final_target,
        "G_first_reasoning_flags": flags_first,
        "G_final_reasoning_flags": flags_final,
        "D_final_reasoning_flags": flags_D_final,
        "D_audit_rounds": D_audit,
        "G_audit_rounds": G_audit,
        "D_last_check_checks": D_checks,
        "G_last_check_checks": G_checks,
        "controller_messages_D": D_msgs["messages"],
        "controller_messages_G": G_msgs["messages"],
        "evidence_ordered_D_summary": [
            {"message_index": e["message_index"], "expert": e["obj"].get("expert"), "evidence_id": e["obj"].get("evidence_id"),
             "image_paths": e["image_paths"]}
            for e in D_ev_ordered
        ],
        "evidence_ordered_G_summary": [
            {"message_index": e["message_index"], "expert": e["obj"].get("expert"), "evidence_id": e["obj"].get("evidence_id"),
             "image_paths": e["image_paths"]}
            for e in G_ev_ordered
        ],
        "D_model_calls_full": D_calls["model_calls"],
        "G_model_calls_full": G_calls["model_calls"],
        "D_forced_calls": D_calls["forced_calls"],
    }


def excerpt(text: str, limit: int = 500) -> str:
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(text) <= limit:
        return text
    return text[:limit].rstrip() + "…"


def md_escape(text: Any) -> str:
    return str(text if text is not None else "").replace("|", "\\|").replace("\n", " ")


def build_statistics(records: List[dict], baseline_rows: List[dict]) -> dict:
    n = len(records)
    truth_local_counts = Counter(r["truth_local"] for r in records)
    path_counts = Counter(r["path_group"] for r in records)
    path_truth = Counter((r["path_group"], r["truth_local"]) for r in records)
    dataset_counts = Counter(r["dataset"] for r in records)
    overall_outcomes = Counter(r["G_outcome"]["overall_outcome"] for r in records)
    local_outcomes = Counter(r["G_outcome"]["local_outcome"] for r in records)
    G_overall_labels = Counter(r["G_outcome"]["raw_overall"] for r in records)
    G_first_labels = Counter((r["G"]["first_overall"], r["G"]["first_local"]) for r in records)
    G_final_labels = Counter((r["G"]["final_overall"], r["G"]["final_local"]) for r in records)
    D_first_labels = Counter((r["D"]["first_overall"], r["D"]["first_local"]) for r in records)
    D_final_labels = Counter((r["D"]["final_overall"], r["D"]["final_local"]) for r in records)

    # Evidence identity aggregates.
    probe_eq = sum(1 for r in records if r["expert_evidence"]["probe"]["evidence_json_base_equal"])
    trufor_eq = sum(1 for r in records if r["expert_evidence"]["trufor"]["evidence_json_base_equal"])
    probe_score_eq = sum(1 for r in records if r["expert_evidence"]["probe"]["equal"])
    trufor_score_eq = sum(1 for r in records if r["expert_evidence"]["trufor"].get("score") == r["expert_evidence"]["trufor"].get("score_D"))
    probe_img_eq = sum(1 for r in records if r["expert_evidence"]["probe"]["images"]["identical"])
    trufor_img_eq = sum(1 for r in records if r["expert_evidence"]["trufor"]["images"]["identical"])
    trufor_hint_G = sum(1 for r in records if r["expert_evidence"]["trufor_candidate_hint_present_G"])
    pim_called = sum(1 for r in records if r["expert_evidence"]["pim"]["called"])
    pim_hint_G = sum(1 for r in records if r["expert_evidence"]["pim_candidate_hint_present_G"])
    pim_own_cat = Counter(
        r["expert_evidence"]["pim"]["own_category"] for r in records if r["expert_evidence"]["pim"]["called"]
    )
    pim_merged_same = sum(
        1 for r in records if r["expert_evidence"]["pim"].get("called")
        and r["expert_evidence"]["pim"].get("merged_same_region_candidates")
    )

    # Root causes.
    primary_groups = defaultdict(list)
    for r in records:
        primary_groups[r["primary_cause"]].append(r)
    primary_summary = []
    for cause in ("A1", "A2", "A3"):
        items = primary_groups.get(cause, [])
        sub = Counter(r["cause_subcategory"] for r in items)
        primary_summary.append({
            "code": cause,
            "label": CAUSE_META[cause]["label"],
            "short": CAUSE_META[cause]["short"],
            "description": CAUSE_META[cause]["desc"],
            "count": len(items),
            "unedited_count": sum(1 for r in items if r["truth_local"] == "Not tampered"),
            "edited_count": sum(1 for r in items if r["truth_local"] == "Tampered"),
            "same_path_count": sum(1 for r in items if r["path_group"] == "same_path"),
            "pim_path_count": sum(1 for r in items if r["path_group"] == "different_path_pim"),
            "sample_ids": [r["sample_id"] for r in items],
            "indexes": [r["index"] for r in items],
            "subcategories": dict(sub),
        })

    # Keyword/reasoning flags.
    flag_keys = [
        "unmeasured_or_uncalled_mentioned",
        "pim_unmeasured_mentioned",
        "cannot_exclude_mentioned",
        "evidence_insufficient_mentioned",
        "not_tampered_insufficient",
        "strong_threshold_mentioned",
        "natural_or_no_visible_edit_mentioned",
        "says_local_unmeasured_after_measurement",
    ]
    reasoning_flag_counts = {}
    for key in flag_keys:
        final_idx = [r["index"] for r in records if r["G_final_reasoning_flags"].get(key)]
        first_idx = [r["index"] for r in records if r["G_first_reasoning_flags"].get(key)]
        unedited_idx = [r["index"] for r in records if r["truth_local"] == "Not tampered" and r["G_final_reasoning_flags"].get(key)]
        edited_idx = [r["index"] for r in records if r["truth_local"] == "Tampered" and r["G_final_reasoning_flags"].get(key)]
        reasoning_flag_counts[key] = {
            "final_count": len(final_idx),
            "final_indexes": final_idx,
            "first_count": len(first_idx),
            "first_indexes": first_idx,
            "final_unedited_count": len(unedited_idx),
            "final_edited_count": len(edited_idx),
            "final_unedited_indexes": unedited_idx,
            "final_edited_indexes": edited_idx,
        }
    d_flag_counts = {
        key: {
            "count": sum(1 for r in records if r["D_final_reasoning_flags"].get(key)),
            "indexes": [r["index"] for r in records if r["D_final_reasoning_flags"].get(key)],
        }
        for key in flag_keys
    }

    # Expert stats.
    trufor_cand_counts = Counter(r["expert_evidence"]["trufor"]["candidate_count"] for r in records)
    trufor_strong_idxs = [r["index"] for r in records if r["expert_evidence"]["trufor"]["any_strong_candidate"]]
    trufor_no_cand_idxs = [r["index"] for r in records if r["expert_evidence"]["trufor"]["candidate_count"] == 0]
    unedited = [r for r in records if r["truth_local"] == "Not tampered"]
    edited = [r for r in records if r["truth_local"] == "Tampered"]
    unedited_tf_cand_counts = Counter(r["expert_evidence"]["trufor"]["candidate_count"] for r in unedited)
    unedited_tf_score_values = [r["expert_evidence"]["trufor"]["score"] for r in unedited if isinstance(r["expert_evidence"]["trufor"]["score"], (int, float))]
    unedited_tf_score_ge_05 = [r["index"] for r in unedited if isinstance(r["expert_evidence"]["trufor"]["score"], (int, float)) and r["expert_evidence"]["trufor"]["score"] >= 0.5]
    unedited_pim = [r for r in unedited if r["expert_evidence"]["pim"]["called"]]
    edited_rows = []
    for r in edited:
        tf = r["expert_evidence"]["trufor"]
        top = tf.get("top_candidate") or {}
        pim = r["expert_evidence"]["pim"]
        edited_rows.append({
            "index": r["index"],
            "sample_id": r["sample_id"],
            "truth": f"{r['truth']}/{r['truth_local']}",
            "path_group": r["path_group"],
            "trufor_score": tf.get("score"),
            "trufor_top_bbox": top.get("bbox_normalized_1000"),
            "trufor_top_mean_response": top.get("mean_response"),
            "trufor_top_reliability": top.get("reliability"),
            "trufor_strong_candidate": top.get("strong_candidate"),
            "G_first": f"{r['G']['first_overall']}/{r['G']['first_local']}",
            "G_final": f"{r['G']['final_overall']}/{r['G']['final_local']}",
            "G_overall_outcome": r["G_outcome"]["overall_outcome"],
            "D_final": f"{r['D']['final_overall']}/{r['D']['final_local']}",
            "cause": r["primary_cause"],
        })

    # Labels / trajectories.
    G_label_change_samples = [r["index"] for r in records if r["G"]["label_changed"]]
    D_label_change_samples = [r["index"] for r in records if r["D"]["label_changed"]]
    correct_to_uncertain = [r["index"] for r in records if r["G"]["correct_to_uncertain_transition"]]
    first_uncertain_before_local = [
        r["index"] for r in records
        if r["G"]["local_calls_before_first_verdict"] == [] and r["G"]["first_local"] == "Uncertain"
    ]
    first_verdict_local_counts = Counter(r["G"]["first_local"] for r in records)
    first_verdict_overall_counts = Counter(r["G"]["first_overall"] for r in records)
    first_verdict_all_before_local = sum(
        1 for r in records if r["G"]["local_calls_before_first_verdict"] == []
    )
    first_verdict_calls_before = Counter(tuple(r["G"]["calls_before_first_verdict"]) for r in records)
    G_overall_error_samples = [r["index"] for r in records if r["G_outcome"]["overall_outcome"] == "error"]
    G_overall_abstain_samples = [r["index"] for r in records if r["G_outcome"]["overall_outcome"] == "active_abstain"]

    # Reviews.
    def aggregate_reviews(records_list: List[dict], prefix: str) -> dict:
        check_kinds = Counter()
        check_samples = defaultdict(set)
        msg_kinds = Counter()
        msg_samples = defaultdict(set)
        audit_rounds = 0
        samples_with_audit = 0
        audit_actions = Counter()
        audit_types = Counter()
        audit_rewrites = []
        audit_retests = []
        for r in records_list:
            checks = r[f"{prefix}_last_check_checks"]
            for ch in checks:
                kind = ch.get("kind")
                check_kinds[kind] += 1
                check_samples[kind].add(r["index"])
            for msg in r[f"controller_messages_{prefix}"]:
                key = msg["kind"]
                if key == "last_check":
                    key = "last_check:" + "+".join(msg["subtypes"])
                msg_kinds[key] += 1
                msg_samples[key].add(r["index"])
            rds = r[f"{prefix}_audit_rounds"]
            if rds:
                samples_with_audit += 1
            audit_rounds += len(rds)
            for rd in rds:
                audit_actions[(tuple(rd.get("review_types") or []), rd.get("model_action"), bool(rd.get("allowed_retest")))] += 1
                audit_types[tuple(rd.get("review_types") or [])] += 1
                if rd.get("model_action") == "rewrite_verdict":
                    audit_rewrites.append(r["index"])
                if rd.get("model_action") == "retest":
                    audit_retests.append(r["index"])
        return {
            "checks_total": sum(check_kinds.values()),
            "check_kinds": dict(check_kinds),
            "check_samples_by_kind": {k: sorted(v) for k, v in check_samples.items()},
            "check_sample_counts": {k: len(v) for k, v in check_samples.items()},
            "message_kinds": dict(msg_kinds),
            "message_sample_counts": {k: len(v) for k, v in msg_samples.items()},
            "message_samples_by_kind": {k: sorted(v) for k, v in msg_samples.items()},
            "audit_rounds": audit_rounds,
            "samples_with_audit_rounds": samples_with_audit,
            "audit_actions": [
                {"review_types": list(k[0]), "model_action": k[1], "allowed_retest": k[2], "count": v}
                for k, v in sorted(audit_actions.items(), key=lambda kv: (-kv[1], str(kv[0])))
            ],
            "audit_review_type_combos": [
                {"review_types": list(k), "count": v} for k, v in sorted(audit_types.items(), key=lambda kv: (-kv[1], str(kv[0])))
            ],
            "rewrite_round_indexes": audit_rewrites,
            "retest_round_indexes": audit_retests,
        }

    G_review_agg = aggregate_reviews(records, "G")
    D_review_agg = aggregate_reviews(records, "D")

    # PIM breakdown.
    pim_breakdown = {
        "called_count": pim_called,
        "own_category_counts": dict(pim_own_cat),
        "own_category_samples": {
            cat: [r["index"] for r in records if r["expert_evidence"]["pim"]["called"] and r["expert_evidence"]["pim"]["own_category"] == cat]
            for cat in ("no_own_candidate", "own_nonstrong_candidate", "own_strong_candidate")
        },
        "merged_same_region_samples": [
            r["index"] for r in records if r["expert_evidence"]["pim"]["called"]
            and r["expert_evidence"]["pim"].get("merged_same_region_candidates")
        ],
        "strong_own_samples": [
            r["index"] for r in records if r["expert_evidence"]["pim"]["called"]
            and r["expert_evidence"]["pim"]["own_strong_candidate"]
        ],
        "pim_candidate_hint_samples": [
            r["index"] for r in records if r["expert_evidence"]["pim_candidate_hint_present_G"]
        ],
    }

    return {
        "n": n,
        "selection": {
            "truth_local_counts": dict(truth_local_counts),
            "unedited": truth_local_counts.get("Not tampered", 0),
            "edited": truth_local_counts.get("Tampered", 0),
            "path_counts": dict(path_counts),
            "path_truth_counts": {f"{k[0]}|{k[1]}": v for k, v in path_truth.items()},
            "same_path_unedited": path_truth.get(("same_path", "Not tampered"), 0),
            "same_path_edited": path_truth.get(("same_path", "Tampered"), 0),
            "different_path_unedited": path_truth.get(("different_path_pim", "Not tampered"), 0),
            "different_path_edited": path_truth.get(("different_path_pim", "Tampered"), 0),
            "dataset_counts": dict(dataset_counts),
        },
        "D_labels": {
            "first": {f"{k[0]}/{k[1]}": v for k, v in D_first_labels.items()},
            "final": {f"{k[0]}/{k[1]}": v for k, v in D_final_labels.items()},
            "label_changes": len(D_label_change_samples),
            "label_change_indexes": D_label_change_samples,
            "all_first_and_final_correct": all(
                r["D"]["first_overall"] == r["truth"] and r["D"]["first_local"] == r["truth_local"]
                and r["D"]["final_overall"] == r["truth"] and r["D"]["final_local"] == r["truth_local"]
                for r in records
            ),
        },
        "G_labels": {
            "first": {f"{k[0]}/{k[1]}": v for k, v in G_first_labels.items()},
            "final": {f"{k[0]}/{k[1]}": v for k, v in G_final_labels.items()},
            "overall_outcomes": dict(overall_outcomes),
            "local_outcomes": dict(local_outcomes),
            "overall_label_counts": dict(G_overall_labels),
            "overall_error_indexes": G_overall_error_samples,
            "overall_abstain_indexes": G_overall_abstain_samples,
            "label_change_indexes": G_label_change_samples,
            "label_change_trajectories": [
                {"index": r["index"], "sample_id": r["sample_id"], "trajectory": r["G"]["trajectory"]}
                for r in records if r["G"]["label_changed"]
            ],
            "correct_to_uncertain_after_review_indexes": correct_to_uncertain,
            "correct_to_uncertain_count": len(correct_to_uncertain),
            "first_verdict_local_counts": dict(first_verdict_local_counts),
            "first_verdict_overall_counts": dict(first_verdict_overall_counts),
            "first_verdict_all_before_local_count": first_verdict_all_before_local,
            "first_verdict_calls_before_counts": {str(k): v for k, v in first_verdict_calls_before.items()},
            "first_verdict_uncertain_before_local_indexes": first_uncertain_before_local,
            "first_verdict_uncertain_before_local_count": len(first_uncertain_before_local),
            "first_verdict_images_attached_counts": dict(Counter(r["G"]["first_verdict_images_attached"] for r in records)),
        },
        "evidence_comparison": {
            "probe_evidence_json_equal_count": probe_eq,
            "trufor_evidence_base_json_equal_excluding_candidate_hint_count": trufor_eq,
            "probe_score_equal_count": probe_score_eq,
            "trufor_score_equal_count": trufor_score_eq,
            "probe_images_hash_identical_count": probe_img_eq,
            "trufor_images_hash_identical_count": trufor_img_eq,
            "trufor_candidate_hint_present_G_count": trufor_hint_G,
            "trufor_candidate_hint_absent_G_indexes": [r["index"] for r in records if not r["expert_evidence"]["trufor_candidate_hint_present_G"]],
            "pim_called_count": pim_called,
            "pim_candidate_hint_present_G_count": pim_hint_G,
            "pim_merged_same_region_count": pim_merged_same,
            "trufor_score_ge_05_edited_indexes": [
                r["index"] for r in edited if isinstance(r["expert_evidence"]["trufor"]["score"], (int, float)) and r["expert_evidence"]["trufor"]["score"] >= 0.5
            ],
            "trufor_score_ge_05_unedited_indexes": unedited_tf_score_ge_05,
            "trufor_candidate_count_distribution_all": dict(trufor_cand_counts),
            "trufor_candidate_count_distribution_unedited": dict(unedited_tf_cand_counts),
            "trufor_strong_indexes": trufor_strong_idxs,
            "trufor_no_candidate_indexes": trufor_no_cand_idxs,
            "unedited_trufor_score_min": min(unedited_tf_score_values) if unedited_tf_score_values else None,
            "unedited_trufor_score_max": max(unedited_tf_score_values) if unedited_tf_score_values else None,
            "unedited_trufor_score_mean": round(sum(unedited_tf_score_values) / len(unedited_tf_score_values), 6) if unedited_tf_score_values else None,
        },
        "context_differences": {
            "D_prompt_chars": records[0]["context"]["D_system_prompt_chars"],
            "G_prompt_chars": records[0]["context"]["G_system_prompt_chars"],
            "D_prompt_sha256": records[0]["context"]["D_system_prompt_sha256"],
            "G_prompt_sha256": records[0]["context"]["G_system_prompt_sha256"],
            "prompt_chars_delta": records[0]["context"]["G_system_prompt_chars"] - records[0]["context"]["D_system_prompt_chars"],
            "D_available_tools": records[0]["context"]["D_available_tools"],
            "G_available_tools": records[0]["context"]["G_available_tools"],
            "G_local_followup_hint_samples": sum(1 for r in records if r["context"]["G_local_followup_hint_count"] > 0),
            "D_local_followup_hint_samples": sum(1 for r in records if r["context"]["D_local_followup_hint_count"] > 0),
            "G_deep_local_hint_messages": sum(r["context"]["G_deep_local_hint_count"] for r in records),
            "D_deep_local_hint_messages": sum(r["context"]["D_deep_local_hint_count"] for r in records),
            "G_candidate_hint_samples": sum(1 for r in records if r["context"]["G_candidate_followup_hints"]),
            "D_candidate_hint_samples": sum(1 for r in records if r["context"]["D_candidate_followup_hints"]),
        },
        "first_verdict": {
            "all_G_first_verdict_before_local_count": first_verdict_all_before_local,
            "G_first_local_counts": dict(first_verdict_local_counts),
            "G_first_overall_counts": dict(first_verdict_overall_counts),
            "unedited_first_local_Uncertain": sum(1 for r in unedited if r["G"]["first_local"] == "Uncertain"),
            "edited_first_local_Uncertain": sum(1 for r in edited if r["G"]["first_local"] == "Uncertain"),
            "first_local_Not_tampered_indexes": [r["index"] for r in records if r["G"]["first_local"] == "Not tampered"],
            "first_verdict_flags": {
                key: {
                    "count": sum(1 for r in records if r["G_first_reasoning_flags"].get(key)),
                    "indexes": [r["index"] for r in records if r["G_first_reasoning_flags"].get(key)],
                }
                for key in flag_keys
            },
        },
        "review_audit": {"G": G_review_agg, "D": D_review_agg},
        "root_causes": {"primary": primary_summary},
        "reasoning_flags_G_final": reasoning_flag_counts,
        "reasoning_flags_D_final": d_flag_counts,
        "pim_breakdown": pim_breakdown,
        "unedited_analysis": {
            "n": len(unedited),
            "trufor_candidate_count_distribution": dict(unedited_tf_cand_counts),
            "trufor_score_ge_05_indexes": unedited_tf_score_ge_05,
            "pim_called_count": len(unedited_pim),
            "pim_called_indexes": [r["index"] for r in unedited_pim],
            "pim_own_category_counts": dict(Counter(r["expert_evidence"]["pim"]["own_category"] for r in unedited_pim)),
            "pim_own_category_samples": {
                cat: [r["index"] for r in unedited_pim if r["expert_evidence"]["pim"]["own_category"] == cat]
                for cat in ("no_own_candidate", "own_nonstrong_candidate", "own_strong_candidate")
            },
            "D_final_Not_tampered_count": sum(1 for r in unedited if r["D"]["final_local"] == "Not tampered"),
            "G_final_Not_tampered_count": sum(1 for r in unedited if r["G"]["final_local"] == "Not tampered"),
        },
        "edited_analysis": {
            "n": len(edited),
            "samples": edited_rows,
            "strong_trufor_count": sum(1 for r in edited if r["expert_evidence"]["trufor"]["any_strong_candidate"]),
            "nonstrong_trufor_count": sum(1 for r in edited if not r["expert_evidence"]["trufor"]["any_strong_candidate"]),
            "G_final_local_Uncertain": sum(1 for r in edited if r["G"]["final_local"] == "Uncertain"),
            "D_final_local_Tampered": sum(1 for r in edited if r["D"]["final_local"] == "Tampered"),
            "G_overall_error_indexes": [r["index"] for r in edited if r["G_outcome"]["overall_outcome"] == "error"],
        },
    }


def build_summary(
    records: List[dict],
    stats: dict,
    baseline_rows: List[dict],
    evidence_root: Path,
    raw_root: Path,
    baseline_dir: Path,
) -> dict:
    manifest = baseline_dir / "samples_200.json"
    return {
        "schema": "deep_abstention_diagnosis_14143/1",
        "plan_section": "§14.143",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "scope": "offline diagnosis only; no runtime/prompt/controller/expert change and no new inference",
        "provenance": {
            "baseline_branch": "main",
            "baseline_merge_commit": MAIN_BASELINE_COMMIT,
            "raw_branch": RAW_BRANCH,
            "raw_data_commit": RAW_DATA_COMMIT,
            "raw_root_used": str(raw_root),
            "baseline_dir": str(baseline_dir),
            "manifest": str(manifest),
            "manifest_sha256": sha256_file(manifest),
            "evidence_image_root": str(evidence_root),
        },
        "selection_criteria": (
            "per_image.json (v2.1 corrected baseline): D_fixed_dual overall_outcome=correct and "
            "local_outcome=correct, G_auto_deep raw_local=Uncertain; sorted by order"
        ),
        "selection": stats["selection"],
        "stats": stats,
        "records_index": [
            {
                "index": r["index"],
                "order": r["order"],
                "sample_id": r["sample_id"],
                "truth": r["truth"],
                "truth_local": r["truth_local"],
                "path_group": r["path_group"],
                "G_final": f"{r['G']['final_overall']}/{r['G']['final_local']}",
                "D_final": f"{r['D']['final_overall']}/{r['D']['final_local']}",
                "primary_cause": r["primary_cause"],
                "cause_subcategory": r["cause_subcategory"],
            }
            for r in records
        ],
    }


CSV_COLUMNS = [
    "index", "order", "sample_id", "dataset", "batch", "truth", "truth_local", "path_group",
    "D_executed_order", "G_executed_order",
    "D_first_overall", "D_first_local", "D_final_overall", "D_final_local",
    "G_first_overall", "G_first_local", "G_final_overall", "G_final_local",
    "G_overall_outcome", "G_local_outcome", "G_label_trajectory", "D_label_trajectory",
    "G_first_local_calls_before_verdict", "G_first_verdict_images_attached",
    "G_first_alone_uncertain", "correct_to_uncertain_transition",
    "probe_score", "probe_score_equal_D_G",
    "trufor_score", "trufor_score_equal_D_G", "trufor_candidate_count",
    "trufor_any_strong_candidate", "trufor_top_candidate_id", "trufor_top_bbox",
    "trufor_top_mean_response", "trufor_top_reliability",
    "trufor_top_strong_candidate", "trufor_top_strength_basis",
    "trufor_map_has_high", "trufor_map_peak", "trufor_map_high_fraction",
    "trufor_evidence_base_equal_D_G", "trufor_json_diff_keys_D_vs_G",
    "probe_images_identical_D_G", "trufor_images_identical_D_G",
    "trufor_candidate_followup_hint_G",
    "pim_called", "pim_own_category", "pim_own_candidate_count",
    "pim_own_strong_candidate", "pim_top_own_mean_response", "pim_own_bbox",
    "pim_merged_same_region_count", "pim_candidate_followup_hint_G",
    "G_local_followup_hint_count", "G_deep_local_hint_count",
    "G_review_rounds", "G_review_types", "G_review_actions",
    "D_review_rounds", "D_review_types", "D_review_actions",
    "G_model_call_count", "G_images_attached_sequence", "D_model_call_count", "D_images_attached_sequence",
    "primary_cause", "cause_subcategory", "primary_cause_label",
    "G_final_reasoning_flags", "G_first_reasoning_flags", "D_final_reasoning_flags",
    "G_first_report", "G_final_report", "D_first_report", "D_final_report",
    "G_first_reasoning_excerpt", "G_final_reasoning_excerpt", "D_final_reasoning_excerpt",
]


def csv_row(r: dict) -> dict:
    tf = r["expert_evidence"]["trufor"]
    top = tf.get("top_candidate") or {}
    pim = r["expert_evidence"]["pim"]
    pim_cands = pim.get("own_candidates") or []
    pim_top = pim_cands[0] if pim_cands else {}
    mapm = tf.get("map_metrics") or {}
    G_actions = [
        f"{rd.get('review_types')}:{rd.get('model_action')}:{rd.get('called_tools')}"
        for rd in r["G_audit_rounds"]
    ]
    D_actions = [
        f"{rd.get('review_types')}:{rd.get('model_action')}:{rd.get('model_action')}"
        for rd in r["D_audit_rounds"]
    ]
    return {
        "index": r["index"],
        "order": r["order"],
        "sample_id": r["sample_id"],
        "dataset": r["dataset"],
        "batch": r["batch"],
        "truth": r["truth"],
        "truth_local": r["truth_local"],
        "path_group": r["path_group"],
        "D_executed_order": ">".join(r["D_executed_order"]),
        "G_executed_order": ">".join(r["G_executed_order"]),
        "D_first_overall": r["D"]["first_overall"],
        "D_first_local": r["D"]["first_local"],
        "D_final_overall": r["D"]["final_overall"],
        "D_final_local": r["D"]["final_local"],
        "G_first_overall": r["G"]["first_overall"],
        "G_first_local": r["G"]["first_local"],
        "G_final_overall": r["G"]["final_overall"],
        "G_final_local": r["G"]["final_local"],
        "G_overall_outcome": r["G_outcome"]["overall_outcome"],
        "G_local_outcome": r["G_outcome"]["local_outcome"],
        "G_label_trajectory": " -> ".join(r["G"]["trajectory"]),
        "D_label_trajectory": " -> ".join(r["D"]["trajectory"]),
        "G_first_local_calls_before_verdict": ",".join(r["G"]["local_calls_before_first_verdict"]) or "none",
        "G_first_verdict_images_attached": r["G"]["first_verdict_images_attached"],
        "G_first_alone_uncertain": r["G"]["ready_to_abstain_at_first_verdict"],
        "correct_to_uncertain_transition": r["G"]["correct_to_uncertain_transition"],
        "probe_score": r["expert_evidence"]["probe"]["score_G"],
        "probe_score_equal_D_G": r["expert_evidence"]["probe"]["equal"],
        "trufor_score": tf.get("score"),
        "trufor_score_equal_D_G": tf.get("score") == tf.get("score_D"),
        "trufor_candidate_count": tf.get("candidate_count"),
        "trufor_any_strong_candidate": tf.get("any_strong_candidate"),
        "trufor_top_candidate_id": top.get("candidate_id"),
        "trufor_top_bbox": top.get("bbox_normalized_1000"),
        "trufor_top_mean_response": top.get("mean_response"),
        "trufor_top_reliability": top.get("reliability"),
        "trufor_top_strong_candidate": top.get("strong_candidate"),
        "trufor_top_strength_basis": top.get("strength_basis"),
        "trufor_map_has_high": mapm.get("has_high") if isinstance(mapm, dict) else None,
        "trufor_map_peak": mapm.get("peak") if isinstance(mapm, dict) else None,
        "trufor_map_high_fraction": mapm.get("high_fraction") if isinstance(mapm, dict) else None,
        "trufor_evidence_base_equal_D_G": tf.get("evidence_json_base_equal"),
        "trufor_json_diff_keys_D_vs_G": ",".join(tf.get("json_diff_keys_D_vs_G") or []) or "none",
        "probe_images_identical_D_G": r["expert_evidence"]["probe"]["images"]["identical"],
        "trufor_images_identical_D_G": tf["images"]["identical"],
        "trufor_candidate_followup_hint_G": r["expert_evidence"]["trufor_candidate_hint_present_G"],
        "pim_called": pim.get("called"),
        "pim_own_category": pim.get("own_category") if pim.get("called") else "",
        "pim_own_candidate_count": pim.get("own_candidate_count") if pim.get("called") else 0,
        "pim_own_strong_candidate": pim.get("own_strong_candidate") if pim.get("called") else None,
        "pim_top_own_mean_response": pim_top.get("mean_response"),
        "pim_own_bbox": pim_top.get("bbox_normalized_1000"),
        "pim_merged_same_region_count": len(pim.get("merged_same_region_candidates") or []) if pim.get("called") else 0,
        "pim_candidate_followup_hint_G": r["expert_evidence"]["pim_candidate_hint_present_G"],
        "G_local_followup_hint_count": r["context"]["G_local_followup_hint_count"],
        "G_deep_local_hint_count": r["context"]["G_deep_local_hint_count"],
        "G_review_rounds": len(r["G_audit_rounds"]),
        "G_review_types": ",".join(sorted({t for rd in r["G_audit_rounds"] for t in (rd.get("review_types") or [])})),
        "G_review_actions": " | ".join(G_actions),
        "D_review_rounds": len(r["D_audit_rounds"]),
        "D_review_types": ",".join(sorted({t for rd in r["D_audit_rounds"] for t in (rd.get("review_types") or [])})),
        "D_review_actions": " | ".join(D_actions),
        "G_model_call_count": r["G"]["model_call_count"],
        "G_images_attached_sequence": ",".join(str(x) for x in r["context"]["G_images_attached_sequence"]),
        "D_model_call_count": r["D"]["model_call_count"],
        "D_images_attached_sequence": ",".join(str(x) for x in r["context"]["D_images_attached_sequence"]),
        "primary_cause": r["primary_cause"],
        "cause_subcategory": r["cause_subcategory"],
        "primary_cause_label": r["primary_cause_label"],
        "G_final_reasoning_flags": ",".join(k for k, v in r["G_final_reasoning_flags"].items() if v),
        "G_first_reasoning_flags": ",".join(k for k, v in r["G_first_reasoning_flags"].items() if v),
        "D_final_reasoning_flags": ",".join(k for k, v in r["D_final_reasoning_flags"].items() if v),
        "G_first_report": r["G"]["first_report"],
        "G_final_report": r["G"]["final_report"],
        "D_first_report": r["D"]["first_report"],
        "D_final_report": r["D"]["final_report"],
        "G_first_reasoning_excerpt": excerpt(r["G"]["first_effective_body"], 400),
        "G_final_reasoning_excerpt": excerpt(r["G"]["final_effective_body"], 400),
        "D_final_reasoning_excerpt": excerpt(r["D"]["final_effective_body"], 400),
    }


def write_csv(path: Path, records: List[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for r in records:
            row = csv_row(r)
            writer.writerow({k: row.get(k) for k in CSV_COLUMNS})


def fmt_score(value: Any, digits: int = 4) -> str:
    if isinstance(value, (int, float)):
        return f"{value:.{digits}f}"
    return "N/A"


def fmt_bbox(bbox: Any) -> str:
    if isinstance(bbox, list) and len(bbox) == 4:
        return "[" + ",".join(str(x) for x in bbox) + "]"
    return "-"


def tool_state_summary(record: dict) -> dict:
    """Extract the two/three state notes for display (only key lines)."""
    def parse_state(text: str) -> dict:
        remaining = ""
        rows = []
        for line in text.splitlines():
            if "尚可调用（尚未尝试）" in line:
                remaining = line.strip()
            s = line.strip()
            if s.startswith("- trufor：") or s.startswith("- pim：") or s.startswith("- probe："):
                rows.append(s)
        return {"status_lines": rows, "remaining_line": remaining}

    D_states = [parse_state(m["text"]) for m in record["controller_messages_D"] if m["kind"] == "state"]
    G_states = [parse_state(m["text"]) for m in record["controller_messages_G"] if m["kind"] == "state"]
    return {"D": D_states, "G": G_states}


def build_per_image_markdown(records: List[dict], stats: dict) -> str:
    lines: List[str] = []
    add = lines.append
    add("# §14.143 深判弃权专项诊断 — 33 张逐图对照表")
    add("")
    add("本表对应 33 张图片：D 固定双专家总体+局部同时判对，G 自主深判局部终裁为 `Uncertain`。"
        "样本顺序按 §14.142 锁定 manifest 的 `order` 排列（#01–#33）。所有内容来自已有 records/traces 与专家证据，"
        "未修改运行时、未重新推理。")
    add("")
    add(f"- 未编辑 {stats['selection']['unedited']} 张（局部真值 Not tampered）；编辑 {stats['selection']['edited']} 张（局部真值 Tampered）")
    add(f"- 同调用路径（D/G 均 probe→trufor）{stats['selection']['path_counts'].get('same_path', 0)} 张 = "
        f"未编辑 {stats['selection']['same_path_unedited']} + 编辑 {stats['selection']['same_path_edited']}；"
        f"不同路径（G 额外调用 pim）{stats['selection']['path_counts'].get('different_path_pim', 0)} 张 = "
        f"未编辑 {stats['selection']['different_path_unedited']} + 编辑 {stats['selection']['different_path_edited']}")
    add("- 逐图完整原文（全部 model_calls/forced_calls/控制器 system 消息/审计轮次）见 `per_image_comparison.json`；"
        "紧凑数值见 `per_image_comparison.csv`。下面为总览表与逐图关键原文对照。")
    add("")
    add("## 1. 33 张总览表")
    add("")
    add("| # | 样本 ID | 真值（总体/局部） | 路径 | D 终裁（总/局） | G 首裁（总/局） | G 终裁（总/局） | G 总体结果 | TruFor 候选数/最高强候选 | 最高候选响应/可靠性 | PIM | 主因 |")
    add("|---:|---|---|---|---|---|---|---|---|---|---|---|")
    for r in records:
        tf = r["expert_evidence"]["trufor"]
        top = tf.get("top_candidate") or {}
        pim = r["expert_evidence"]["pim"]
        pim_txt = "未调用"
        if pim.get("called"):
            pim_txt = f"{pim.get('own_category')} (own={pim.get('own_candidate_count')}, strong={pim.get('own_strong_candidate')})"
        path_txt = "同路径" if r["path_group"] == "same_path" else "G+PIM"
        top_txt = "-"
        if top:
            top_txt = f"{top.get('candidate_id')} {fmt_score(top.get('mean_response'),3)}/{fmt_score(top.get('reliability'),3)} strong={top.get('strong_candidate')}"
        add(
            f"| {r['index']:02d} | `{md_escape(r['sample_id'])}` | {r['truth']}/{r['truth_local']} | {path_txt} | "
            f"{r['D']['final_overall']}/{r['D']['final_local']} | {r['G']['first_overall']}/{r['G']['first_local']} | "
            f"{r['G']['final_overall']}/{r['G']['final_local']} | {r['G_outcome']['overall_outcome']} | "
            f"{tf.get('candidate_count')}/{tf.get('any_strong_candidate')} | {md_escape(top_txt)} | {md_escape(pim_txt)} | "
            f"{r['primary_cause']} |"
        )
    add("")
    add("## 2. 逐图原文对照")
    add("")
    for r in records:
        tf = r["expert_evidence"]["trufor"]
        top = tf.get("top_candidate") or {}
        pim = r["expert_evidence"]["pim"]
        add(f"### {r['index']:02d}. `{r['sample_id']}`")
        add("")
        add(f"- order={r['order']}；batch={r['batch']}；dataset={r['dataset']}；真值：总体 `{r['truth']}` / 局部 `{r['truth_local']}`")
        add(f"- 路径：D `{'→'.join(r['D_executed_order'])}`；G `{'→'.join(r['G_executed_order'])}`（{r['path_group']}）")
        add(f"- 终裁结果：D `{r['D']['final_overall']}/{r['D']['final_local']}`（首裁 `{r['D']['first_overall']}/{r['D']['first_local']}`，D 各轮 `{' -> '.join(r['D']['trajectory'])}`）")
        add(f"- G 首裁 `{r['G']['first_overall']}/{r['G']['first_local']}`；G 各轮 `{' -> '.join(r['G']['trajectory'])}`；"
            f"G 总体结果 `{r['G_outcome']['overall_outcome']}` / 局部 `{r['G_outcome']['local_outcome']}`")
        add(f"- 首裁前 G 已执行调用：`{', '.join(r['G']['calls_before_first_verdict']) or '无'}`；首裁前局部调用：`{', '.join(r['G']['local_calls_before_first_verdict']) or '无'}`；"
            f"首裁时投递图片数（trace `images_attached`）={r['G']['first_verdict_images_attached']}；"
            f"G 各轮 images_attached={r['context']['G_images_attached_sequence']}；D 各轮={r['context']['D_images_attached_sequence']}")
        add(f"- 专家证据：PROBE D/G `{fmt_score(r['expert_evidence']['probe']['score_D'],6)}` / `{fmt_score(r['expert_evidence']['probe']['score_G'],6)}`（相等={r['expert_evidence']['probe']['equal']}，证据 JSON base 相等={r['expert_evidence']['probe']['evidence_json_base_equal']}，图片 hash 相同={r['expert_evidence']['probe']['images']['identical']}）；"
            f"TruFor 图级分数 D/G `{fmt_score(tf.get('score_D'),6)}` / `{fmt_score(tf.get('score'),6)}`，"
            f"候选数={tf.get('candidate_count')}，any_strong={tf.get('any_strong_candidate')}，"
            f"证据 JSON 去 hint 后相等={tf.get('evidence_json_base_equal')}，差异键={tf.get('json_diff_keys_D_vs_G')}，"
            f"图片 hash 相同={tf['images']['identical']}")
        if top:
            add(f"  - TruFor 主要候选：`{top.get('candidate_id')}` bbox={fmt_bbox(top.get('bbox_normalized_1000'))} "
                f"响应={fmt_score(top.get('mean_response'),6)}，可靠性={fmt_score(top.get('reliability'),6)}，"
                f"strong_candidate={top.get('strong_candidate')}（{top.get('strength_basis')}），"
                f"area={top.get('area_fraction')}")
        else:
            add("  - TruFor 无高响应候选（candidate_regions=[]）。")
        add(f"  - TruFor map_metrics：has_high={tf.get('map_metrics', {}).get('has_high') if isinstance(tf.get('map_metrics'), dict) else None}，"
            f"peak={fmt_score(tf.get('map_metrics', {}).get('peak') if isinstance(tf.get('map_metrics'), dict) else None,4)}，"
            f"high_fraction={tf.get('map_metrics', {}).get('high_fraction') if isinstance(tf.get('map_metrics'), dict) else None}")
        add(f"  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：{r['expert_evidence']['trufor_candidate_hint_present_G']}；"
            f"D 是否含：{r['expert_evidence']['trufor_candidate_hint_present_D']}；"
            f"G PIM 调用：{pim.get('called')}（类别={pim.get('own_category') if pim.get('called') else 'N/A'}，"
            f"own候选数={pim.get('own_candidate_count') if pim.get('called') else 0}，"
            f"strong={pim.get('own_strong_candidate') if pim.get('called') else None}，"
            f"merged same-region={len(pim.get('merged_same_region_candidates') or []) if pim.get('called') else 0}，"
            f"PIM候选hint={r['expert_evidence']['pim_candidate_hint_present_G']}）")
        if pim.get("called"):
            own_c = pim.get("own_candidates") or []
            add("  - PIM 自有候选摘要：" + ("；".join(
                f"{c.get('candidate_id')} bbox={fmt_bbox(c.get('bbox_normalized_1000'))} 响应={fmt_score(c.get('mean_response'),4)} "
                f"strong={c.get('strong_candidate')}" for c in own_c) or "无自有候选"))
        add(f"- 根因主类：**{r['primary_cause']} — {r['primary_cause_short']}**（子类：{r['cause_subcategory']}）")
        add(f"- G 终裁推理标记：{', '.join(k for k, v in r['G_final_reasoning_flags'].items() if v) or '无'}")
        add(f"- D 终裁推理标记：{', '.join(k for k, v in r['D_final_reasoning_flags'].items() if v) or '无'}")
        add("")
        add("**D 首裁 MLLM 输出（原文）**")
        add("")
        add("```text")
        first_d_mc = next((mc for mc in r["D_model_calls_full"]
                           if mc.get("kind") == "verdict"), None)
        add((first_d_mc or {}).get("raw_output") or "")
        add("```")
        add("")
        add("**D 首裁 report**：" + md_escape(r["D"]["first_report"]))
        add("")
        add(f"**G 首裁 MLLM 输出（原文，首裁前已执行 {', '.join(r['G']['calls_before_first_verdict']) or '无'}）**")
        add("")
        add("```text")
        first_g_mc = next((mc for mc in r["G_model_calls_full"]
                           if mc.get("kind") == "verdict"), None)
        add((first_g_mc or {}).get("raw_output") or "")
        add("```")
        add("")
        add("**G 终裁 MLLM 输出（原文）**")
        add("")
        add("```text")
        last_g_mc = next((mc for mc in reversed(r["G_model_calls_full"]) if mc.get("kind") == "verdict"), None)
        add((last_g_mc or {}).get("raw_output") or "")
        add("```")
        add("")
        add("**D 终裁 MLLM 输出（原文）**")
        add("")
        add("```text")
        last_d_mc = next((mc for mc in reversed(r["D_model_calls_full"]) if mc.get("kind") == "verdict"), None)
        add((last_d_mc or {}).get("raw_output") or "")
        add("```")
        add("")
        # Controller feedback original texts: all LAST CHECK messages + local/deep hints? Include key originals.
        add("**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**")
        add("")
        fb_count = 0
        for msg in r["controller_messages_G"]:
            if msg["kind"] in ("state",):
                continue
            if msg["kind"] in ("last_check", "local_followup_hint", "deep_local_hint", "format_rewrite", "certainty_check", "evidence_citation_check"):
                label = msg["kind"] + ((":" + "+".join(msg["subtypes"])) if msg["subtypes"] else "")
                add(f"- `{label}`（msg#{msg['message_index']}）：")
                add("")
                add("```text")
                add(msg["text"])
                add("```")
                fb_count += 1
        if fb_count == 0:
            add("- 无系统复核反馈。")
        add("")
        if r["expert_evidence"]["trufor_candidate_hint_present_G"]:
            hint = tf.get("candidate_followup_hint") or {}
            add("**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**："
                f"reason={hint.get('reason')}，candidate_ids={hint.get('candidate_ids')}，"
                f"last_check_kinds={hint.get('last_check_kinds')}（完整 instruction 见 JSON 与报告代码定位）")
            add("")
        if r["expert_evidence"]["pim_candidate_hint_present_G"]:
            hint = pim.get("candidate_followup_hint") or {}
            add("**G 的 PIM 证据包内嵌 `candidate_followup_hint` 摘要**："
                f"reason={hint.get('reason')}，candidate_ids={hint.get('candidate_ids')}，"
                f"last_check_kinds={hint.get('last_check_kinds')}")
            add("")
        add("**D 控制器复核反馈/更正（LAST CHECK 等原文）**")
        add("")
        d_fb = [msg for msg in r["controller_messages_D"] if msg["kind"] not in ("state",)]
        if not d_fb:
            add("- 无。")
        for msg in d_fb:
            label = msg["kind"] + ((":" + "+".join(msg["subtypes"])) if msg["subtypes"] else "")
            add(f"- `{label}`（msg#{msg['message_index']}）：")
            add("")
            add("```text")
            add(msg["text"])
            add("```")
        add("")
        add("**D/G 复核轮次与动作（审计元数据摘要）**")
        add("")
        if r["D_audit_rounds"]:
            for rd in r["D_audit_rounds"]:
                add(f"- D round {rd.get('review_round_id')}: types={rd.get('review_types')} source={rd.get('source_verdict')} "
                    f"action={rd.get('model_action')} allowed_retest={rd.get('allowed_retest')} next={rd.get('next_verdict')}/{rd.get('next_local_manipulation')}")
        else:
            add("- D：无复核轮次。")
        if r["G_audit_rounds"]:
            for rd in r["G_audit_rounds"]:
                add(f"- G round {rd.get('review_round_id')}: types={rd.get('review_types')} source={rd.get('source_verdict')} "
                    f"action={rd.get('model_action')} called={rd.get('called_tools')} next={rd.get('next_verdict')}/{rd.get('next_local_manipulation')}")
        else:
            add("- G：无复核轮次。")
        add("")
        add("---")
        add("")
    return "\n".join(lines)


def build_report_markdown(records: List[dict], stats: dict, summary: dict) -> str:
    lines: List[str] = []
    add = lines.append
    sel = stats["selection"]
    ev = stats["evidence_comparison"]
    ctx = stats["context_differences"]
    gl = stats["G_labels"]
    dl = stats["D_labels"]
    rev_g = stats["review_audit"]["G"]
    rev_d = stats["review_audit"]["D"]
    primary = {p["code"]: p for p in stats["root_causes"]["primary"]}
    flags = stats["reasoning_flags_G_final"]
    unedited = stats["unedited_analysis"]
    edited = stats["edited_analysis"]
    pim_b = stats["pim_breakdown"]
    fv = stats["first_verdict"]

    add("# §14.143 深判过度弃权专项诊断报告")
    add("")
    add(f"生成时间：{summary['generated_at']}；分支：`codex/deep-abstention-diagnosis`；"
        f"诊断基线：main `{MAIN_BASELINE_COMMIT}`（§14.142 v2.1 正式 Base 200 图开发评测基线）；"
        f"原始数据：`{RAW_BRANCH}` commit `{RAW_DATA_COMMIT}`（worktree `{summary['provenance']['raw_root_used']}`）。")
    add("")
    add("> **停在诊断阶段**：本轮仅离线读取已有 200 图 records/traces/专家证据，未修改 `main.py`/`state_machine/`/`mllm/`/专家/阈值/提示词/控制器，"
        "未重新推理、未做新评测、未做 SFT、未做千图测试。建议等待确认后再实施修复。")
    add("")
    add("## 0. 核心结论（先看）")
    add("")
    add(f"- **样本**：33 张 = 未编辑 {sel['unedited']} + 编辑 {sel['edited']}；同路径（D/G 均 `probe→trufor`）{sel['path_counts'].get('same_path',0)} 张"
        f"（未编辑 {sel['same_path_unedited']} + 编辑 {sel['same_path_edited']}），不同路径（G 额外 `pim`）{sel['path_counts'].get('different_path_pim',0)} 张（全未编辑）。")
    add(f"- **专家证据没有 D/G 差异**：PROBE 证据 JSON {ev['probe_evidence_json_equal_count']}/33 相等，TruFor 证据 JSON 去掉 G 独有 `candidate_followup_hint` 后 {ev['trufor_evidence_base_json_equal_excluding_candidate_hint_count']}/33 相等，"
        f"PROBE/TruFor 投递图片内容 hash 各 {ev['probe_images_hash_identical_count']}/33、{ev['trufor_images_hash_identical_count']}/33 相同；"
        f"D 无 PIM（工具池只有 probe/trufor），G 在 12 张调用 PIM 是不可比的新增证据。**证据质量与测量数值不是 33 张差异的来源。**")
    add(f"- **弃权从第一次裁决就开始**：G 的 33/33 首次 verdict 都发生在**仅执行 probe、尚无任何局部测量**之后"
        f"（首裁前局部调用=0）；首裁局部 `Uncertain` {fv['unedited_first_local_Uncertain'] + fv['edited_first_local_Uncertain']}/33"
        f"（未编辑 {fv['unedited_first_local_Uncertain']}/28 全部 Uncertain；编辑 {fv['edited_first_local_Uncertain']}/5 Uncertain + 1 例错误 Not tampered）。"
        f"**0/33 是“原本局部判对、复核后退化为 Uncertain”**：G 首裁没有任何样本局部标签正确；D 首裁和终裁均 33/33 正确且复核未改标签。")
    add(f"- **互斥主因分类**：A1 无 TruFor 高响应候选仍 Uncertain = {primary['A1']['count']}；"
        f"A2 TruFor 有候选但均非强候选、两不靠 Uncertain = {primary['A2']['count']}；"
        f"A3 TruFor 强候选被“画面自然/无可见编辑”否定 = {primary['A3']['count']}（均为编辑图）。")
    add(f"- **G 终裁结果**：总体 correct {gl['overall_outcomes'].get('correct',0)} / active_abstain {gl['overall_outcomes'].get('active_abstain',0)} / error {gl['overall_outcomes'].get('error',0)}；"
        f"局部 33/33 终裁 `Uncertain`（28 未编辑本应 Not tampered + 5 编辑本应 Tampered）。"
        f"总体标签 33/33 各轮不变；局部标签 32/33 各轮不变，仅 #33 从错误 `Not tampered` 变为 `Uncertain`（且变化由新 TruFor 证据后的下一轮产生，不是复核改判）。")
    add(f"- **最优先修的问题**：共享提示与 G 上下文让模型把“证据不足/非强候选/无法排除编辑”直接映射成局部 Uncertain，"
        f"D 在同证据下能落为 Not tampered（{unedited['D_final_Not_tampered_count']}/28）而 G 落为 Uncertain（{unedited['G_final_Not_tampered_count']}/28）；"
        f"同时 G 对 3 例已满足强候选阈值的编辑图仍以“画面自然/无可见编辑痕迹”拒绝 Tampered。"
        f"应优先做**决策规则与上下文/提示一致性修复**，再做针对强候选采纳、弱候选 Not tampered 与证据不足边界的 **SFT**；不建议直接加长调查或简单强制 PIM→Tampered。")
    add("")
    add("## 1. 范围、筛选与数据来源")
    add("")
    add("- **筛选条件**：`per_image.json`（v2.1 修正版）中 `D_fixed_dual.overall_outcome=correct` 且 `local_outcome=correct`，同时 `G_auto_deep.raw_local=Uncertain`；按 manifest `order` 排序，共 33 张。")
    add("- **锁定数据**：与 §14.142 同一 200 图 manifest（sha256 `1801031be2e1adbec25791d515ab97c206bcb782e7aed012ee197b34eb25c284`）；真值/掩码仅离线核对，诊断不读取/不改写模型输入。")
    add(f"- **原始数据**：分支 `{RAW_BRANCH}` commit `{RAW_DATA_COMMIT}`；本报告读取其 worktree 中 `batch*/D_fixed_dual|G_auto_deep/{{records*,traces}}` 与 `experts/` 测量结果；`per_image.json` 来自 main 的 v2.1 正式基线。main 中 `DATA_SOURCES.md` 记录原始路径。")
    add("- **代码版本**：运行时/提示词/控制器代码与 main 合并基线一致（§14.142 评测时未改）；本诊断仅新增离线分析脚本与文档。")
    add("")
    add("## 2. 33 张总体结果与标签轨迹")
    add("")
    add("| 指标 | 结果 |")
    add("|---|---|")
    add(f"| 样本数 | {sel['unedited']} 未编辑 + {sel['edited']} 编辑 = 33 |")
    add(f"| 调用路径 | 同路径 {sel['path_counts'].get('same_path',0)}（未编辑 {sel['same_path_unedited']}+编辑 {sel['same_path_edited']}）；"
        f"G 多调 PIM {sel['path_counts'].get('different_path_pim',0)}（全未编辑） |")
    add(f"| D 最终（总体/局部） | 总体：Fake/Not tampered 15 + Fake/Tampered 5 + Real/Not tampered 13；局部：28 Not tampered + 5 Tampered；33/33 正确 |")
    add(f"| D 首裁 | {dl['first']}；首裁=终裁，标签变化 {dl['label_changes']}/33；复核轮次全部 rewrite 无改标签 |")
    add(f"| G 首裁（总体/局部） | {gl['first']} |")
    add(f"| G 终裁（总体/局部） | {gl['final']} |")
    add(f"| G 总体 outcome | {gl['overall_outcomes']}；error 样本：{gl['overall_error_indexes']}（#15/#33 总体判 Real，局部 Uncertain） |")
    add(f"| G 局部 outcome | {gl['local_outcomes']} |")
    add(f"| G 各轮标签变化 | 变化 {len(gl['label_change_indexes'])}/33：{gl['label_change_trajectories']} |")
    add(f"| 正确→Uncertain 退化 | **{gl['correct_to_uncertain_count']}/33**（无） |")
    add(f"| 首裁前局部调用 | 0（33/33 首裁在仅 probe 后；G 首裁 images_attached 计数分布 {gl['first_verdict_images_attached_counts']}） |")
    add("")
    add("**首裁时间点**：G 首裁前已执行调用均为 `probe`（33/33 无局部调用）；D 首裁前固定程序已强制 `probe→trufor`（2 次调用），D 首个真实模型 verdict 已经看到两位专家证据。")
    add("")
    add("## 3. 逐项对照结果")
    add("")
    add("### 3.1 专家调用顺序、测量分数、区域响应、可靠性与候选区域")
    add("")
    add(f"- **调用顺序**：D 固定 `probe→trufor`（`FixedDualMLLM.generate` 强制前 2 回合，`mllm/fixed_dual.py:37-90`），G 首调 probe（33/33），"
        f"经控制器复核后调用 trufor（33/33）；G 在 12 张再调用 pim（路径 `probe→trufor→pim`），其余 21 张未调用 pim。")
    add(f"- **测量分数**：PROBE D/G 相等 {ev['probe_score_eq'] if 'probe_score_eq' in ev else ev['probe_score_equal_count']}/33；"
        f"TruFor D/G 相等 {ev['trufor_score_equal_count']}/33；TruFor 证据 JSON 仅 `candidate_followup_hint` 键不同（{ev['trufor_evidence_base_json_equal_excluding_candidate_hint_count']}/33 去 hint 后完全相等）。")
    add(f"- **区域响应/可靠性/候选区域**：TruFor 所有候选的 bbox、mean_response、reliability、strong_candidate、strength_basis、area、per_source 等均与 D 相同；"
        f"33 张中 TruFor 候选数分布 {ev['trufor_candidate_count_distribution_all']}；TruFor 强候选仅 {ev['trufor_strong_indexes']}（3 张编辑图）。")
    add(f"- **投递图片**：D 与 G 的 probe/trufor 证据消息 `image_paths` 仅 session 目录不同，文件内容 SHA-256 相同 "
        f"（probe {ev['probe_images_hash_identical_count']}/33；trufor 3 张图 {ev['trufor_images_hash_identical_count']}/33）。"
        f"D 每次真实模型调用 `images_attached=4`；G 首裁时 `images_attached=1`（无局部图），首次局部返回后为 4，PIM 后为 6（12 张）。"
        f"即**同证据点投递图片内容一致**；差异是 G 首裁时尚未拿到局部图，以及 G 额外拿到 PIM 图（2 张）。")
    add(f"- **G 独有证据包/提示**：G 的 TruFor 证据（29/33，absent={ev['trufor_candidate_hint_absent_G_indexes']}）内嵌 `candidate_followup_hint`（reason=`local_candidate_after_last_check`），"
        f"含候选列表 + 完整 `CANDIDATE_EVIDENCE_POLICY_CN` + “证据不足时可继续调用可用工具或保留 Uncertain”（`state_machine/controller.py:828-895, 3589-3595`；`state_machine/evidence_tokenizer.py:835-842`）；D 0/33。"
        f"G 的 PIM 证据（{ev['pim_candidate_hint_present_G_count']}/12 张有 PIM 自有候选者）也内嵌同类 hint。")
    add(f"- **PIM 结果（仅 G）**：调用 {pim_b['called_count']}/33（全部未编辑）；own 类别计数 {pim_b['own_category_counts']}；"
        f"PIM 自有强候选 {pim_b['strong_own_samples']}（#20/#26，真值未编辑）；同区合并候选 {pim_b['merged_same_region_samples']}。"
        f"PIM 在这些生成图上出现中/强响应，是 G 额外获得的不确定源之一，但 D 无 PIM 对照，不能与 D 直接比较“相同证据”。")
    add("")
    add("### 3.2 系统提示、工具状态、证据包、调查历史与结案反馈差异")
    add("")
    add("| 维度 | D 固定双专家 | G 自主深判 | 代码定位/说明 |")
    add("|---|---|---|---|")
    add(f"| 系统提示 | {ctx['D_prompt_chars']} chars，sha256 `{ctx['D_prompt_sha256']}`；工具池 {ctx['D_available_tools']} | "
        f"{ctx['G_prompt_chars']} chars，sha256 `{ctx['G_prompt_sha256']}`；工具池 {ctx['G_available_tools']} | 差异仅 PIM 工具说明+DEEP_PIM_GUIDANCE/RULE（+{ctx['prompt_chars_delta']} chars），共享基础规则相同；`mllm/message_builder.py:739-864` |")
    add("| 工具状态消息 | probe 后 `尚可调用：trufor`；trufor 后 `尚可调用：（无）`；2 条/样本 | probe 后 `尚可调用：trufor、pim`；trufor 后 `尚可调用：pim`；PIM 后无；2–3 条/样本 | `_state_note` `state_machine/controller.py:6364-6490`；G 始终显示 PIM 未测 |")
    add(f"| 局部复核提示 | 0/33 | **33/33** 收到 `局部证据复核提示：…可以调用另一位局部专家复核：pim`（仅在另一位未测局部专家可调用时发出） | `state_machine/controller.py:3749-3785` |")
    add(f"| 深判局部证据提示 | {ctx['D_deep_local_hint_messages']} 条（33 样本各 1 次 trufor 后） | {ctx['G_deep_local_hint_messages']} 条（trufor 后 33 + PIM 后 12） | `_deep_local_evidence_note` `state_machine/controller.py:5680-6006` |")
    add(f"| 证据包内候选 hint | 0/33（D 无 LAST CHECK retest 前证据 attach） | TruFor {ev['trufor_candidate_hint_present_G_count']}/33 + PIM {ev['pim_candidate_hint_present_G_count']}/12 | 见 3.1；G 的 hint 包含“证据不足时可…保留 Uncertain” |")
    add(f"| 调查历史 | 模型首个真实 verdict 前只有强制 probe/trufor 调用与证据，无先前 verdict/复核反馈；后续复核仅 rewrite（{rev_d['audit_rounds']} 轮/24 样本） | 模型首裁在 probe 后（局部 Uncertain）；历史包含首裁 Uncertain + 覆盖复核反馈；后续 {rev_g['audit_rounds']} 轮/33 样本（含 PIM retest 与 rewrite） | trace 对话与 `review_action_permission_audit` |")
    add(f"| 结案反馈/复核 | {rev_d['checks_total']} 个 LAST CHECK 检查（{rev_d['check_kinds']}），全部 rewrite-only、`allowed_retest=false`、标签变化 0/28 | {rev_g['checks_total']} 个 LAST CHECK 检查（{rev_g['check_kinds']}），{rev_g['audit_rounds']} 轮；retest {sum(1 for a in rev_g['audit_actions'] if a['model_action']=='retest') and sum(a['count'] for a in rev_g['audit_actions'] if a['model_action']=='retest')} 轮、rewrite {sum(a['count'] for a in rev_g['audit_actions'] if a['model_action']=='rewrite_verdict')} 轮 | 详见 3.4；D 无第二个局部工具可用，candidate_exclusion 为 final permission 改写；G 有 PIM 可调用 |")
    add("")
    add("**提示/上下文关键差异解读**：")
    add("")
    add("1. **共享规则本身已包含正确低分路径**：`mllm/message_builder.py:682` 的 RULE 5 明确“A valid local score below its decision threshold, with no high-response region, does support Not tampered; do not choose Uncertain merely because the score cannot prove absence”；D 与 G 提示都有该条。")
    add("2. **但候选政策与 G 证据 hint 允许/暗示 Uncertain**：`state_machine/candidate_policy.py:75-104` 写明“可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain”且“只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered”；G 的 `_CANDIDATE_FOLLOWUP_INSTRUCTION`（`state_machine/controller.py:828-834`）进一步追加“证据不足时可继续调用可用工具或保留 Uncertain”。D 虽然系统提示也包含相同 EN 候选政策，但 D 的证据包没有该 G 独有的内嵌 hint，且 D 工具池无 PIM；D 的结果是 Not tampered（28/28 未编辑）。")
    add("3. **G 的 PIM 存在性/提示是持续不确定源**：G 系统提示额外有 `DEEP_PIM_GUIDANCE`（`mllm/message_builder.py:453-486`），要求 PIM 未测且可能影响局部时必须决定调用或说明为何不调用；G 的 trufor 后状态始终显示 `pim：尚未测量`，并收到 `局部证据复核提示：…可以调用另一位局部专家复核：pim`（33/33）。21 张同路径样本没有调用 PIM，但 5/33 最终文本直接提到 PIM 尚未测量，其他样本也没有因为 PIM 未测而落为 Not tampered；D 从不看到 PIM。")
    add("4. **首裁历史锚定/过早结案**：G 首裁在零局部测量时就以 `Uncertain`（32/33）或错误 `Not tampered`（#33）结案；33/33 首裁后控制器用 coverage/closing review 让模型补调 trufor。补测后的 verdict 多数重复首裁局部标签（32/33 全轮 Uncertain），未见 D 那种“看到全部局部证据后直接 Not tampered”的路径。")
    add("")
    add("### 3.3 第一次提交 verdict 的标签与理由")
    add("")
    add(f"- G 首裁前已执行调用：全部仅 `probe`（33/33；`first_verdict_calls_before_counts={gl['first_verdict_calls_before_counts']}`）；"
        f"首裁前局部调用=0 的样本 {gl['first_verdict_all_before_local_count']}/33。")
    add(f"- 首裁局部标签：`Uncertain` {sum(1 for r in records if r['G']['first_local']=='Uncertain')}/33"
        f"（其中未编辑 28/28，编辑 4/5）；`Not tampered` {len(fv['first_local_Not_tampered_indexes'])}/33（#33，编辑图，真值 Tampered，首裁错误）；`Tampered` 0/33。")
    add(f"- 首裁总体标签：{gl['first_verdict_overall_counts']}；首裁文本关键词样本：未测量/未调用类 {stats['first_verdict']['first_verdict_flags']['unmeasured_or_uncalled_mentioned']['count']}/33；"
        f"“无法排除/无法确认” {stats['first_verdict']['first_verdict_flags']['cannot_exclude_mentioned']['count']}/33；"
        f"提到 PIM 未测量 {stats['first_verdict']['first_verdict_flags']['pim_unmeasured_mentioned']['count']}/33；"
        f"“证据不足/不足以” {stats['first_verdict']['first_verdict_flags']['evidence_insufficient_mentioned']['count']}/33。")
    add(f"- 首裁理由模式：未编辑样本首裁 28/28 以“局部工具/局部证据未测量，无法确认是否存在局部编辑”为不确定性；"
        f"#33 首裁因 PROBE 0.0022 低档直接判 Real/Not tampered，未调用局部工具（后被 coverage_review 要求补测 trufor，改为 Real/Uncertain）。")
    add("")
    add("### 3.4 LAST CHECK 与其它复核机制")
    add("")
    add("**G 复核轮次（元数据 `last_check_checks` / `review_action_permission_audit`）**：")
    add(f"- 共 {rev_g['checks_total']} 个检查，分布在 {rev_g['audit_rounds']} 个反馈轮次、33/33 样本；按检查类型：{rev_g['check_kinds']}；按样本数：{rev_g['check_sample_counts']}。")
    add(f"- 动作结果：{rev_g['audit_actions']}。")
    add(f"- 逐类型触发与后续：")
    add("  - `coverage_review`（33 次/33 样本）：全部发生在首裁后（首裁局部 Uncertain/Not tampered 但无任何局部测量，issue=`local_uncertain_without_trufor` 或 #33 `local_manipulation_without_trufor`）；反馈原文由 `utils/coverage.py:620-687` 生成（首轮含“调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered”）；后续动作全部 `called`（33/33 调用 trufor）。")
    add("  - `closing_consistency`（23 次/19 样本）：首裁或补测文本把未调用局部工具说成当前未定缺口/可影响结论；反馈原文“你的结案文本把 … 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用……调用仍由你选择”（`state_machine/controller.py:4048-4096`）；后续动作全部 `called`（trufor 或 pim）。")
    add("  - `closing_gap`（12 次/8 样本）：以整体/局部 Uncertain 主要归因于未测工具；反馈“你的结案以“…尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用……”（`state_machine/controller.py:4278-4350`）；全部后接局部调用（trufor 或 pim）。")
    add("  - `local_closing`（10 次/7 样本）：测量后结案文本仍写“局部编辑未测量/局部工具未测量”（`measured_tool_reported_missing`，或强候选下 Tampered；本组 G 只有措辞问题），反馈原文要求删除与 tool_status 冲突表述并写明 evidence_id（`state_machine/controller.py:4117-4200`）；后续 4 次 `called`（与 PIM 补测合并）、6 次 `rewrite_verdict` 无新测量，标签不变。")
    add("  - 其它控制器消息：`local_followup_hint` 33 条（33 样本，仅 G；D 0）；`deep_local_hint` G 45 条（trufor 后 33 + PIM 后 12）/D 33 条；`format_rewrite` G 2/D 3；`certainty_check` G 2；`evidence_citation_check` G 2/D 3。")
    add("")
    add("**D 复核轮次**：")
    add(f"- {rev_d['checks_total']} 个检查、{rev_d['audit_rounds']} 轮、24/33 样本：{rev_d['check_kinds']}；动作全部 `rewrite_verdict`，`allowed_retest=false`，标签变化 0/28：" +
        f"`candidate_exclusion`（26 次/22 样本）在 D 判 Not tampered 但候选未排除时触发，因 D 工具池无第二个局部工具，`_review_permission_decision` 给 final 权限“仅重写裁决”，D 重写后仍 Not tampered；"
        f"`local_closing` 2 次（#05/#24 编辑图 Tampered 引用非强候选，反馈要求解释，D 仍 Tampered）；`coverage_review` 1 次（#29 cross_task wording）。")
    add("")
    add("**代表性反馈原文摘录**（33 张每张全部 LAST CHECK/提示原文见 `per_image_comparison.md` 与 JSON）：")
    add("")
    add("- G 首裁后 coverage_review（33/33 共有，节选）：")
    add("")
    add("```text")
    add("[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个对应的 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。")
    add("- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。")
    add("]")
    add("```")
    add("")
    add("- G 的 TruFor 证据内嵌 candidate_followup_hint（29/33 有；全文见 JSON/`state_machine/controller.py:828-834`）：")
    add("")
    add("```text")
    add("...（CANDIDATE_EVIDENCE_POLICY_CN 全文）...证据充分性：… 可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。…只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。… 这些是复核后局部专家返回的新增或更新候选；候选只是证据引用，不是标签。证据不足时可继续调用可用工具或保留 Uncertain。")
    add("```")
    add("")
    add("- G 局部证据复核提示（33/33 每条样本一次，原文）：")
    add("")
    add("```text")
    add("[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]")
    add("```")
    add("")
    add("- D candidate_exclusion 示例（#02，full）与 G PIM/closing_gap 示例原文见逐图表；完整原文全部保存在 `per_image_comparison.json` 的 `controller_messages_D/G`、`G_audit_rounds/D_audit_rounds`。")
    add("")
    add("### 3.5 各轮标签变化：弃权从何时开始")
    add("")
    add("- **D**：33/33 首裁已正确（28 `Not tampered`，5 `Tampered`），各复核轮次仅 rewrite，标签变化 0/33。")
    add("- **G**：首裁（仅 probe 后）：32/33 局部 `Uncertain`（28 未编辑全部 Uncertain；4/5 编辑 Uncertain），1/33（#33）局部 `Not tampered`（错误）；"
        "没有任何样本首裁局部正确。补调 trufor 后 32/33 仍保持 Uncertain；#33 变为 `Real/Uncertain`（错误→弃权，不是正确→弃权）。"
        "后续 PIM 补测（12 张）与复核 rewrite（6 轮）均未改变任何局部/总体标签。")
    add("- **弃权阶段结论**：33/33 的局部弃权在**第一次提交 verdict（无局部测量）时已成立**；控制器 coverage/closing review 只能把模型推去补调局部工具，补调后模型仍以“非强候选未解决/证据不足”维持 Uncertain。"
        "因此本组不是“原本判对、复核后变差”；而是“首裁过早弃权 + 补测后不收敛”；D 的固定程序在首裁前就补齐局部证据，并因无 PIM/无候选 hint 最终给出确定答案。")
    add("")
    add("### 3.6 未编辑图：为什么证据不足以判 Not tampered？是否要求过高？")
    add("")
    add(f"- 28 张未编辑图特征：TruFor 候选数分布 {unedited['trufor_candidate_count_distribution']}；TruFor 分数>=0.5 的仅有 {unedited['trufor_score_ge_05_indexes']}；"
        f"TruFor 无强候选（0/28）；D 终裁 `Not tampered` {unedited['D_final_Not_tampered_count']}/28；G 终裁 `Not tampered` {unedited['G_final_Not_tampered_count']}/28。")
    add(f"- **A1（4 张：无 TruFor 高响应候选）**：{primary['A1']['indexes']} —— TruFor 低分且无候选，共享 RULE 5 明确“below threshold + no high-response region supports Not tampered”；"
        f"G 仍 Uncertain：2 张同路径（#1/#16）以“低分不构成未编辑证明 / 局部工具未测量不能写 Not tampered / PIM 尚未测量”为由（#16 原话“此处 TruFor 低分且无高响应，支持 Not tampered，但因局部工具未测量时不能写 Not tampered，故仍为 Uncertain”）；"
        f"2 张 PIM 路径（#11/#25）补调 PIM 后出现中等响应 PIM 自有候选（#11 0.689、#25 0.627，均未达 PIM 强档 0.90，且无可靠性图），模型仍以“不能排除局部编辑”保留 Uncertain。")
    a2_unedited_sub = {k: v for k, v in primary["A2"]["subcategories"].items() if not k.startswith("A2c")}
    add(f"- **A2 未编辑（24 张）**：TruFor 有候选但均非强候选（响应<0.75 或可靠性<0.60）。"
        f"按路径拆分：同路径 14 张；PIM 路径 10 张；A2 未编辑子类计数：{a2_unedited_sub}；A2 编辑图非强候选另计 2 张（#05/#24）。"
        f"全部 33 张终裁文本重叠计数（见 3.8.2）：{flags['evidence_insufficient_mentioned']['final_count']}/33 说证据不足/不足以/未达强；"
        f"{flags['cannot_exclude_mentioned']['final_count']}/33 说无法排除/不能排除/无法确认；"
        f"{flags['not_tampered_insufficient']['final_count']}/33 明确“不足以支持 Not tampered/不能证明未编辑”；"
        f"{flags['natural_or_no_visible_edit_mentioned']['final_count']}/33 说画面自然/无可见编辑痕迹；"
        f"{flags['strong_threshold_mentioned']['final_count']}/33 引用强候选/强档阈值。")
    a2_pim = [r for r in records if r["primary_cause"] == "A2" and r["path_group"] == "different_path_pim"]
    a2_pim_no = [r["index"] for r in a2_pim if r["expert_evidence"]["pim"]["own_category"] == "no_own_candidate"]
    a2_pim_nonstrong = [r["index"] for r in a2_pim if r["expert_evidence"]["pim"]["own_category"] == "own_nonstrong_candidate"]
    a2_pim_strong = [r["index"] for r in a2_pim if r["expert_evidence"]["pim"]["own_category"] == "own_strong_candidate"]
    add(f"  - PIM 路径 10 张细分（A2）：PIM 无自有候选 {len(a2_pim_no)} 例（{a2_pim_no}，#8/#14/#18：PIM 未在 TruFor 区域提供佐证，仍保留 Uncertain）；"
        f"PIM 自有非强候选 {len(a2_pim_nonstrong)} 例（{a2_pim_nonstrong}）；"
        f"PIM 自有强候选 {len(a2_pim_strong)} 例（{a2_pim_strong}，#20/#26：PIM 响应 0.915/0.956≥0.90 strong=True，模型仍以“自然皮肤/毛发、无具体结构解释”拒绝 Tampered，同时又不判 Not tampered，保持 Uncertain）。")
    add(f"- **模型是否对 Not tampered 提出过高要求？是，证据支持这一判断**：")
    add("  1. **把“没有足够证据支持 Tampered”改写成“不能证明未编辑”**：例如 #2：“trufor 的测量结果不支持局部 Tampered，但也不足以证明局部未被编辑，故局部编辑状态为 Uncertain”；#22 同类（“不足以支持 Not tampered，故局部仍为 Uncertain”）；#10 TruFor 图级分数 0.6547>0.5、候选 .788/.508 非强，模型承认“现有证据不足以支持局部 Tampered”，却直接推出“局部结论应为 Uncertain”而不是按 Not tampered 定义“未发现足够支持局部篡改的证据”落 Not tampered。")
    add("  2. **把非强候选当作必须逐一排除的疑点**：共享 `CANDIDATE_EVIDENCE_POLICY_CN` 要求“所有 material 候选都被解释或没有候选支持编辑时 Not tampered”，并允许“证据不足/疑点未解决保留 Uncertain”；G 在 16/33 明确引用强候选阈值，认为非强候选既不支持 Tampered 也不足以清除疑点；模型要求原图给出能解释热区位置/形状的具体结构，否则 Uncertain。对低/中等可靠性候选，这实际上把 Not tampered 的门槛提高到“证明未编辑/排除所有热点”，高于提示 RULE 5 与 Not tampered 的定义（发现证据不足以支持局部篡改，而非证明无编辑）。")
    add("  3. **D 的同证据反证**：同样 33 张、同样 TruFor 数值/候选/图片，D 28/28 未编辑都判 Not tampered（D 终裁 16/28 也使用“证据不足/不足以”措辞，但把“不足以支持 Tampered”落成 Not tampered；D 16 次出现该模式），说明不是证据本身迫使 Uncertain，而是 G 的上下文/规则解释与决策习惯把阈值抬高了。")
    add("  4. **编辑图同样显示对强证据的过高怀疑**：3 张 TruFor strong=True 编辑图（#15/#31/#33）被 G 以“原图内容自然/无可见编辑痕迹/可能生成纹理”拒绝，见 3.7。")
    add("")
    add("### 3.7 编辑图 5 例：强候选与非强候选")
    add("")
    add("| # | 样本 | TruFor 分数 | 主要候选 响应/可靠性/strong | G 首裁 | G 终裁 | D 终裁 | G 总体 result | 说明 |")
    add("|---:|---|---:|---|---|---|---|---|---|---|")
    for row in edited["samples"]:
        add(f"| {row['index']:02d} | `{md_escape(row['sample_id'])}` | {fmt_score(row['trufor_score'],4)} | "
            f"{fmt_score(row['trufor_top_mean_response'],3)}/{fmt_score(row['trufor_top_reliability'],3)}/{row['trufor_strong_candidate']} | "
            f"{row['G_first']} | {row['G_final']} | {row['D_final']} | {row['G_overall_outcome']} | {row['cause']} |")
    add("")
    add("- **#15/#31/#33（强候选，A3）**：#31 c1 响应 0.935/可靠性 0.619 strong=True；#33 0.995/0.986 strong=True；#15 0.820/0.724 strong=True。D 依据共享规则判 Tampered 且整体 Fake；"
        "G 却以“原图内容自然/无可见编辑痕迹/可能源于生成纹理或光影模拟/缺乏可解释结构”为由拒绝采纳强候选，终裁 Uncertain；#15/#33 总体还判 Real（错误），#33 首裁还是 Real/Not tampered。"
        "这违反共享提示“TruFor 强响应且同区可靠性高、没有具体同区反证时可独立支持 Tampered，无需先肉眼看出改了什么”。")
    add("- **#05/#24（非强候选，A2c）**：TruFor 候选 .752/.471 与 .696/.496，均未达 strong（响应略低或可靠性<0.60）；D 反而接受为 Tampered（D 对 #05/#24 还收到 local_closing 要求解释非强候选，D 仍保留 Tampered）；G 认为“不足以支持 Tampered、原图无结构解释”判 Uncertain。"
        "两例真值均为编辑图，说明 G 对非强但中等响应的编辑证据也偏保守；但仅 2 例，不能据此把“非强候选一律 Tampered”作为通用规则（会伤假阳性，见 PIM #20/#26 未编辑强候选）。")
    add("")
    add("### 3.8 根因分类、统计与代码定位")
    add("")
    add("#### 3.8.1 互斥主因分类（33 张）")
    add("")
    add("| 主因 | 说明 | 总数 | 未编辑 | 编辑 | 同路径 | PIM路径 | 样本序号 |")
    add("|---|---|---:|---:|---:|---:|---:|---|")
    for p in stats["root_causes"]["primary"]:
        add(f"| {p['code']} | {p['short']} | {p['count']} | {p['unedited_count']} | {p['edited_count']} | {p['same_path_count']} | {p['pim_path_count']} | {p['indexes']} |")
    add("")
    add("主因说明：")
    for p in stats["root_causes"]["primary"]:
        add(f"- **{p['code']}**：{p['description']} 子类计数：{p['subcategories']}")
    add("")
    add("#### 3.8.2 重叠特征计数（终裁文本/证据状态，可重叠）")
    add("")
    add("| 特征 | 计数/33 | 序号 |")
    add("|---|---:|---|")
    add(f"| G 终裁提到 PIM 未测量（句子级排除已测/未测出） | {flags['pim_unmeasured_mentioned']['final_count']} | {flags['pim_unmeasured_mentioned']['final_indexes']} |")
    add(f"| G 终裁“无法排除/不能排除/无法确认/不能确认” | {flags['cannot_exclude_mentioned']['final_count']} | {flags['cannot_exclude_mentioned']['final_indexes']} |")
    add(f"| G 终裁“证据不足/不足以/未达强候选/未达强档” | {flags['evidence_insufficient_mentioned']['final_count']} | {flags['evidence_insufficient_mentioned']['final_indexes']} |")
    add(f"| G 终裁“不足以支持 Not tampered/不能证明未编辑” | {flags['not_tampered_insufficient']['final_count']} | {flags['not_tampered_insufficient']['final_indexes']} |")
    add(f"| G 终裁引用强候选/强档阈值 | {flags['strong_threshold_mentioned']['final_count']} | {flags['strong_threshold_mentioned']['final_indexes']} |")
    add(f"| G 终裁提画面自然/无可见编辑痕迹/生成纹理 | {flags['natural_or_no_visible_edit_mentioned']['final_count']} | {flags['natural_or_no_visible_edit_mentioned']['final_indexes']} |")
    add(f"| G 终裁仍写“局部编辑/工具未测量”（已测后矛盾） | {flags['says_local_unmeasured_after_measurement']['final_count']} | {flags['says_local_unmeasured_after_measurement']['final_indexes']} |")
    add(f"| D 终裁提到“证据不足/不足以”（全部样本；其中未编辑 16/28 仍落 Not tampered） | {stats['reasoning_flags_D_final']['evidence_insufficient_mentioned']['count']} | {stats['reasoning_flags_D_final']['evidence_insufficient_mentioned']['indexes']} |")
    add("")
    add("#### 3.8.3 因素归因（区分：固定/自主上下文、控制器、提示词、专家证据、模型判断）")
    add("")
    add("| 因素 | 结论 | 证据/代码位置 |")
    add("|---|---|---|")
    add("| 固定 vs 自主上下文 | **主因之一**。D 的 `FixedDualMLLM.generate` 在模型真正发言前强制 probe→trufor（`mllm/fixed_dual.py:37-90`；`scripts/run_base200_14142.py:192-200` 配置 `--fixed-calls probe,trufor`）；G 首裁仅 probe 后即可结案（33/33 实际如此），首裁已写局部 Uncertain，补测后多数维持原标签。 | 3.3/3.5；trace `G.action_trajectory`、`D.forced_calls` |")
    add("| 控制器干预/反馈 | **有影响但非唯一**。G 首裁 coverage_review 33/33 推动补调 trufor；PIM 路径 12 张因 closing_gap/closing_consistency/local_closing 再补调 PIM；但补调后 0 张转为 Not tampered/Tampered。G 还独有 `local_followup_hint` 33/33、证据内候选 hint 29/33+9/12；D 无上述 hint、candidate_exclusion 26 次均 final rewrite-only（无第二局部工具可调）。 | 3.4；`controller.py:3749-3785, 4048-4530, 828-895, 3589-3595`；`utils/coverage.py:620-687` |")
    add("| 提示词要求 | **结构性冲突/许可 Uncertain**。共享 RULE 5 支持低分无高响应→Not tampered；但 `CANDIDATE_EVIDENCE_POLICY_CN` 说“只有所有 material 候选都被解释，或没有候选支持编辑时 Not tampered”“可靠性低、证据不足或疑点未解决可 Uncertain”；G hint 又加“证据不足时可继续调用可用工具或保留 Uncertain”；G 提示额外 PIM 规则且状态持续显示 pim 未测。G 在 3 张强候选编辑图仍违反强候选规则，属模型未遵循提示。 | `mllm/message_builder.py:453-486,522-560,682`；`state_machine/candidate_policy.py:75-104`；`controller.py:828-834`；`state_machine/controller.py:6450`（“尚未测量时不要写成 Not tampered”） |")
    add("| 专家证据质量 | **非 D/G 差异来源，但触发 Uncertain 的上游条件**。PROBE/TruFor JSON 数值/候选/可靠性/图片内容 33/33 相同；28 未编辑中 TruFor 无候选 4、非强候选 24、强候选 0；5 编辑中强候选 3、非强 2；G PIM 12 张出现中/强响应（2 强）但均为生成图未编辑假响应。 | 3.1/3.6/3.7；`expert_evidence` 明细 |")
    add(f"| 模型自身判断 | **核心直接原因**。同证据下 D 28/28 Not tampered（D 未编辑 16/28 同样说“证据不足/不足以”但落 Not tampered），G 28/28 Uncertain；G 将“无法排除/非强候选/未达强候选”保留为 Uncertain（{flags['cannot_exclude_mentioned']['final_count']}/33 无法排除、{flags['evidence_insufficient_mentioned']['final_count']}/33 证据不足/未达强、{flags['not_tampered_insufficient']['final_count']}/33 明确不足以 Not tampered、{flags['strong_threshold_mentioned']['final_count']}/33 强阈值表述）；3 张强候选编辑图被“画面自然/无可见编辑”拒绝（#15/#31/#33）。 | 3.6/3.7；终裁原文与 flags |")
    add("")
    add("## 4. 代表案例")
    add("")
    # representative cases dynamically pick records
    by_idx = {r["index"]: r for r in records}
    reps = [1, 2, 10, 16, 20, 31, 33]
    for idx in reps:
        r = by_idx.get(idx)
        if not r:
            continue
        tf = r["expert_evidence"]["trufor"]
        top = tf.get("top_candidate") or {}
        add(f"### 案例 #{idx:02d} `{r['sample_id']}`（{r['truth']}/{r['truth_local']}，{r['primary_cause']}）")
        add("")
        add(f"- 路径 D `{'→'.join(r['D_executed_order'])}` / G `{'→'.join(r['G_executed_order'])}`；D 首→终 `{r['D']['first_overall']}/{r['D']['first_local']} → {r['D']['final_overall']}/{r['D']['final_local']}`；"
            f"G 轨迹 `{' -> '.join(r['G']['trajectory'])}`；总体 outcome `{r['G_outcome']['overall_outcome']}`")
        add(f"- TruFor 分数 `{fmt_score(tf.get('score'),6)}`，候选数={tf.get('candidate_count')}，any_strong={tf.get('any_strong_candidate')}"
            + (f"，主要候选 `{top.get('candidate_id')}` bbox={fmt_bbox(top.get('bbox_normalized_1000'))} 响应={fmt_score(top.get('mean_response'),4)} 可靠性={fmt_score(top.get('reliability'),4)} strong={top.get('strong_candidate')}" if top else "")
            + f"；PIM called={r['expert_evidence']['pim'].get('called')}（{r['expert_evidence']['pim'].get('own_category') if r['expert_evidence']['pim'].get('called') else 'N/A'}）")
        add(f"- G 首裁原文摘要：{md_escape(excerpt(r['G']['first_effective_body'], 360))}")
        add(f"- G 终裁原文摘要：{md_escape(excerpt(r['G']['final_effective_body'], 500))}")
        add(f"- D 终裁原文摘要：{md_escape(excerpt(r['D']['final_effective_body'], 500))}")
        add(f"- 交付的控制器反馈：G 首轮复核类型={r['G_audit_rounds'][0].get('review_types') if r['G_audit_rounds'] else []}；"
            f"G 总复核轮次={len(r['G_audit_rounds'])}；D 总复核轮次={len(r['D_audit_rounds'])}；"
            f"完整原文见 `per_image_comparison.md` 与 JSON。")
        add("")
    add("## 5. 可行处理建议（分层面，先不实施）")
    add("")
    add("**优先级 P0（规则/上下文一致性，先做；不需重训）**")
    add("")
    add("- **控制器/编排层（P0-1）**：区分“固定基线 D”与“自主 G”的上下文差异，避免把 D 与 G 直接当成单纯自主性对照；在诊断/后续评测中记录并控制 `candidate_followup_hint`、`local_followup_hint` 与 PIM 可见性等非自主性差异（D 有一致工具结果但无这些 hint）。若要保留 G 自主性，评估（离线/小样本先）是否在 `build_forensic_prompt`/`_state_note` 中明确“一位局部工具有效测量已覆盖局部问题，另一位可用工具未测本身不阻止 Not tampered；只有具体疑点需要复核时才补测”，并审视 `controller.py:6450` 的“尚未测量时不要写成 Not tampered”是否被模型误读为“任一局部工具未测就不能 Not tampered”。代码锚点：`state_machine/controller.py:3749-3785, 6364-6490`；`mllm/message_builder.py:739-864`。")
    add("- **控制器/反馈层（P0-2）**：把“复核后低分/无高响应→Not tampered”的正面指令与候选政策/证据 hint 的“证据不足可保留 Uncertain”统一成可判定的优先级/决策表，避免同一份证据同时被鼓励 Uncertain 和 Not tampered；G 的 candidate_followup_hint 不应在证据包内再追加“证据不足可保留 Uncertain”这类偏置（`state_machine/controller.py:828-834`、`state_machine/candidate_policy.py:75-104`、`utils/coverage.py:620-687`）。同时修正 `local_closing` 漏检“局部工具未测量”措辞（`_LOCAL_MISSING_GENERIC` 负向前瞻 `(?!工具)`；G #02/#11 被拦截但 #16/#25 等最终文本仍自相矛盾，`state_machine/controller.py:691,918`）。")
    add("- **证据投递/提示词层（P0-3）**：对低分无高响应/非强候选明确单列决策规则：低于阈值且无高响应候选→Not tampered（按 RULE 5）；有候选但非强：若模型无法给出具体支持编辑依据，允许 Not tampered 而不是默认 Uncertain；要求 Uncertain 时写明“具体缺什么证据/为什么不能排除”而不是泛化“无法排除”。将 PIM 强响应（≥0.90）在无编辑生成图上的假响应风险写入规则/列证据（PIM 路径 12 张中 #20/#26 显示 PIM 强响应 0.915/0.956 但真值未编辑），避免简单强制 PIM→Tampered 造成 FP。")
    add("")
    add("**优先级 P1（SFT 重点；需要训练数据/离线设计，另开阶段）**")
    add("")
    add("- **SFT-1 强候选采纳一致性**：针对 A3（3/33 编辑图）示范：TruFor strong_candidate=true（响应≥0.75 且同区可靠性≥0.60）且无具体同区结构反证时，应落局部 Tampered、总体 Fake，不得以“画面自然/肉眼看不出修改/可能生成纹理”否定；覆盖 #15/#31/#33 类强候选；同时保留“可见水印/logo 等具体非内容结构”例外（需按候选逐项说明）。")
    add("- **SFT-2 非强候选与未编辑边界校准**：针对 A2 未编辑 24 例与 A1 4 例，训练模型区分“没有足够证据支持 Tampered”与“必须证明未编辑”：非强候选（响应<0.75 或可靠性<0.60）且无其他有效编辑证据时，按 Not tampered 定义落定，不把“无法排除”当默认 Uncertain；对真实编辑的非强候选（#05/#24 及类似）若要保留 Tampered 需说明其他有效证据，避免一刀切。")
    add("- **SFT-3 工具状态与复核遵循**：训练模型正确引用已测工具（不得在 TruFor/PIM 已测后写“局部编辑未测量”）、正确区分“已测但证据有限”和“未调用”；遵守“不要只写未调用而不说明为何不改变结论”；对 PIM 未测但在低分/无候选中不构成缺口的情况，按 Not tampered 结案，不再出现 21 张同路径样本的“无需/尚未 PIM”与 Uncertain 混用。")
    add("- **SFT-4 PIM 假响应/强响应校准**：PIM 在未编辑生成图（#20/#26）也可给 ≥0.90 强响应；训练/校准需结合原图内容、空间分布与 TruFor 同区证据，避免把 PIM 强响应机械映射 Tampered（否则会把当前 2 例未编辑变 FP），也避免像当前这样既不采纳 Tampered 又不落 Not tampered 的中间态。")
    add("")
    add("**优先级 P2（后续评测/诊断；不改本轮结论）**")
    add("")
    add("- 小样本专项回归（另开任务、需用户确认）：按 A1/A2/A3 分层构造/复用固定对照，比较“提示/上下文统一”和 SFT 后变化；先离线检查 D/G 对照实验需控制 `candidate_followup_hint`/`local_followup_hint`/PIM 可见性，否则仍混入固定/自主上下文差异。")
    add("- 不建议优先做：继续加长深判调查、增加调用轮次、直接强制 PIM→Tampered 或强制所有非强候选→Not tampered（会引入漏检/误报，需评估混淆矩阵）；本轮停在诊断阶段，不实施上述改动。")
    add("")
    add("## 6. 限制与验证")
    add("")
    add("- **离线/无新推理**：本报告全部来自已有 33 张 D/G traces、records、专家证据与 per_image v2.1；未改运行时/提示/控制器/专家阈值，未新评测/SFT/千图；因此结论是诊断性相关而非反事实因果实验。")
    add("- **样本选择性**：33 张是“D 正确而 G 局部 Uncertain”的选择样本，不是随机 200 图；根因计数仅描述这 33 张，不外推到全部 140 未编辑/60 编辑。")
    add("- **证据一致性验证**：PROBE/TruFor base JSON 与图片 SHA-256 已脚本校验 33/33 相等；PIM 只 G 有，不可与 D 同证据比较；图片 hash 来自当前工作区保留的 `traces/evidence/session_*`（原始运行忽略未入库，缺失时脚本在 JSON 标记 files_present=false）。")
    add("- **文本分类**：主因按证据状态+模型输出/标签规则互斥分类；重叠关键词计数为辅助，已人工抽查代表样本并保留全文供复核。")
    add(f"- **脚本**：`scripts/analyze_deep_abstention_14143.py`（离线可重跑；默认读取 raw worktree `{summary['provenance']['raw_root_used']}` 与 main v2.1 per_image.json）。")
    add("")
    add("## 7. 产物与复现")
    add("")
    add("- 本报告：`diagnosis_report.md`")
    add("- 33 张逐图对照：`per_image_comparison.md`（总览表+逐图关键 MLLM/控制器原文）、`per_image_comparison.csv`（紧凑字段）、`per_image_comparison.json`（完整原始输出/控制器消息/审计明细）")
    add("- 统计汇总：`summary.json`")
    add("- 复现：先按 `sft_data/base200_full_comparison_14142_20261216/DATA_SOURCES.md` 准备 raw worktree（或保留本机已有 `/root/autodl-tmp/innovation_project_base200_raw_14142`），运行 `python scripts/analyze_deep_abstention_14143.py`；离线读取，不加载模型。")
    add("")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raw-root", type=Path, default=DEFAULT_RAW_ROOT)
    ap.add_argument("--baseline-dir", type=Path, default=ROOT / DEFAULT_BASELINE_REL)
    ap.add_argument("--evidence-root", type=Path, default=ROOT)
    ap.add_argument("--out-dir", type=Path, default=ROOT / DEFAULT_OUT_REL)
    args = ap.parse_args()

    baseline_dir = args.baseline_dir.resolve()
    raw_root = args.raw_root.resolve()
    evidence_root = args.evidence_root.resolve()
    out_dir = args.out_dir.resolve()

    rows = json.loads((baseline_dir / "per_image.json").read_text(encoding="utf-8"))
    selected = [
        r for r in rows
        if r["groups"]["D_fixed_dual"].get("overall_outcome") == "correct"
        and r["groups"]["D_fixed_dual"].get("local_outcome") == "correct"
        and r["groups"]["G_auto_deep"].get("raw_local") == "Uncertain"
    ]
    selected = sorted(selected, key=lambda r: r["order"])
    if len(selected) != 33:
        raise RuntimeError(f"expected 33 selected samples, got {len(selected)}")

    records: List[dict] = []
    for idx, row in enumerate(selected, 1):
        D_path = resolve_trace(raw_root, row["groups"]["D_fixed_dual"]["trace_path"])
        G_path = resolve_trace(raw_root, row["groups"]["G_auto_deep"]["trace_path"])
        D_rec = json.loads(D_path.read_text(encoding="utf-8"))
        G_rec = json.loads(G_path.read_text(encoding="utf-8"))
        rec = build_per_image_record(idx, row, D_rec, G_rec, row, evidence_root, raw_root)
        records.append(rec)
    # Sanity selection counts.
    assert sum(1 for r in records if r["truth_local"] == "Not tampered") == 28
    assert sum(1 for r in records if r["truth_local"] == "Tampered") == 5
    assert sum(1 for r in records if r["path_group"] == "same_path") == 21
    assert sum(1 for r in records if r["path_group"] == "different_path_pim") == 12
    assert sum(1 for r in records if r["path_group"] == "same_path" and r["truth_local"] == "Tampered") == 5
    assert sum(1 for r in records if r["path_group"] == "same_path" and r["truth_local"] == "Not tampered") == 16

    stats = build_statistics(records, rows)
    summary = build_summary(records, stats, rows, evidence_root, raw_root, baseline_dir)

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "per_image_comparison.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    write_csv(out_dir / "per_image_comparison.csv", records)
    (out_dir / "diagnosis_report.md").write_text(build_report_markdown(records, stats, summary), encoding="utf-8")
    (out_dir / "per_image_comparison.md").write_text(build_per_image_markdown(records, stats), encoding="utf-8")
    (out_dir / "README.md").write_text(
        "# §14.143 Deep-abstention diagnosis (33 matched samples)\n\n"
        "- `diagnosis_report.md` — dedicated diagnosis report\n"
        "- `per_image_comparison.md` — 33-image comparison table with key MLLM outputs and controller feedback originals\n"
        "- `per_image_comparison.csv` — compact 33-row matrix\n"
        "- `per_image_comparison.json` — full per-image outputs/feedback/audit payload\n"
        "- `summary.json` — machine-readable counts and provenance\n\n"
        "Offline only: no runtime change and no new inference. Reproduce with "
        "`python scripts/analyze_deep_abstention_14143.py`; raw traces are read from the worktree "
        "of branch `codex/base200-full-comparison` commit `4a99d8f4` (see DATA_SOURCES.md).\n",
        encoding="utf-8",
    )
    print(f"wrote {out_dir}")
    print(json.dumps({
        "n": stats["n"],
        "selection": stats["selection"],
        "G_overall_outcomes": stats["G_labels"]["overall_outcomes"],
        "primary": {p["code"]: p["count"] for p in stats["root_causes"]["primary"]},
        "G_review": {"rounds": stats["review_audit"]["G"]["audit_rounds"], "checks": stats["review_audit"]["G"]["check_kinds"]},
        "D_review": {"rounds": stats["review_audit"]["D"]["audit_rounds"], "checks": stats["review_audit"]["D"]["check_kinds"]},
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
