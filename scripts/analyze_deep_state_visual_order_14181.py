#!/usr/bin/env python3
"""§14.181 A0/A1/A2 deep state-note and visual-order analysis.

Reads §14.180 A0/A1 records/traces and §14.181 A2 records/traces, producing
per-image, first-visual-localization, state-note consistency, active
investigation, PIM-review, quality, cost, prompt/hint artifacts and change
lists.  No model or GPU inference is run here.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from eval200_14142_common import mask_data, regions_iou  # noqa: E402
from state_machine.candidate_policy import candidate_strength_assessment  # noqa: E402
from utils.parser import Parser  # noqa: E402

EXP_DEFAULT = ROOT / "sft_data/deep_state_visual_order_14181_20261223"
REF_14180_DEFAULT = Path(
    "/root/autodl-tmp/innovation_project_14180/sft_data/"
    "deep_active_investigation_14180_20261223")
ARMS = ("A0", "A1", "A2")
CLEAR_LOCAL_4 = {
    "autosplice__51724__authentic",
    "columbia__canonxt_kodakdcs330_sub_19__edited",
    "eb_gen_024_cat__edited",
    "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95",
}
FOCUS_IDS = [
    "autosplice__44747__edited",
    "autosplice__67476__edited",
    "mnw__Real__DIV2K_valid_HR__0858__q95",
    "columbia__canonxt_kodakdcs330_sub_19__edited",
    "autosplice__51724__authentic",
    "autosplice__51724__edited",
    "eb_gen_024_cat__edited",
    "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95",
    "mnw__Real__DIV2K_valid_HR__0824__q95",
    "eb_gen_026_bird__original",
    "eb_gen_026_bird__edited",
]
# Historical reference metrics (DEEP_STRATEGY_REVIEW.md §4.2; different
# historical runtime and model context, used only as reference).
HISTORICAL_REFERENCE_60 = {
    "formal_main_14141_A": {
        "overall": "53/60", "overall_abstain": 4, "real_fp": "2/24",
        "local": "42/60", "local_tp": "12/18", "local_fp": "3/42",
        "local_abstain": "10 (1/9)", "f1": 0.7273, "both": 40,
        "iou_bbox": 0.4583, "iou_mask": 0.4079, "hit": 12,
        "first_tools": "55/5/0", "expert_calls_mean": 2.050,
        "pim_samples": 8, "turns": 4.867, "format_retries": 9,
        "truncated": 9, "verdict_validation_failed": 0,
        "synthesis": 60, "proactive_retest": "3/60 (historical口径)",
        "lc_retest": "其余约95.2% (历史口径)", "clear_local_4_local_first": "2/4",
    },
    "149_B": {
        "overall": "48/60", "overall_abstain": 7, "real_fp": "3/24",
        "local": "33/60", "local_tp": "11/18", "local_fp": "6/42",
        "local_abstain": "17 (3/14)", "f1": 0.6286, "both": 31,
        "iou_bbox": 0.4896, "iou_mask": 0.4294, "hit": 12,
        "first_tools": "59/1/0", "expert_calls_mean": 2.900,
        "pim_samples": 54, "turns": 6.833, "format_retries": 19,
        "truncated": 19, "verdict_validation_failed": 3,
        "synthesis": 57, "proactive_retest": "71", "lc_retest": "43",
        "clear_local_4_local_first": "1/4",
    },
    "152_C": {
        "overall": "50/60", "overall_abstain": 6, "real_fp": "3/24",
        "local": "38/60", "local_tp": "12/18", "local_fp": "8/42",
        "local_abstain": "12 (4/8)", "f1": 0.6316, "both": 35,
        "iou_bbox": 0.4874, "iou_mask": 0.4246, "hit": 12,
        "first_tools": "42/15/3", "expert_calls_mean": 2.567,
        "pim_samples": 46, "turns": 7.033, "format_retries": 6,
        "truncated": 4, "verdict_validation_failed": 1,
        "synthesis": 59, "proactive_retest": "33", "lc_retest": "61",
        "clear_local_4_local_first": "4/4",
        "specific_local_first_proxy": "17/22 (77.3%)",
    },
    "155_D": {
        "overall": "48/60", "overall_abstain": 10, "real_fp": "2/24",
        "local": "30/60", "local_tp": "10/18", "local_fp": "6/42",
        "local_abstain": "23 (7/16)", "f1": 0.5883, "both": 30,
        "iou_bbox": 0.4580, "iou_mask": 0.3901, "hit": 10,
        "first_tools": "40/20/0", "expert_calls_mean": 2.583,
        "pim_samples": 46, "turns": 7.083, "format_retries": 21,
        "truncated": 18, "verdict_validation_failed": 0,
        "synthesis": 60, "proactive_retest": "37", "lc_retest": "58",
        "clear_local_4_local_first": "4/4",
        "specific_local_first_proxy": "18/20 (90.0%)",
    },
    "note": ("Historical §14.141/§14.149/§14.152/§14.155 numbers are from "
             "DEEP_STRATEGY_REVIEW.md §4.2 under an older runtime/environment; "
             "primary conclusions use same-environment A0/A1."),
}
TOOLS = ("probe", "trufor", "pim")
_TOOL_ALT = {
    "probe": r"(?:probe|PROBE)",
    "trufor": r"(?:trufor|TruFor|TRUFOR)",
    "pim": r"(?:pim|PIM)",
}
_FIELD_RE = re.compile(
    r"(?im)^[\s>*`\-]*"
    r"(Visual\s+Observation|视觉观察|疑似异常|Suspected\s+Anomalies|"
    r"可疑区域|Suspected\s+Region|工具目标\s*(?:与|&|和)\s*假设|"
    r"工具目标|Tool\s+Target\s*(?:&|and|与)\s*Hypothesis)"
    r"[\s*`]*[:：]\s*")
_FIELD_CANON = {
    "visual observation": "Visual Observation",
    "视觉观察": "Visual Observation",
    "suspected anomalies": "Suspected Anomalies",
    "疑似异常": "Suspected Anomalies",
    "suspected region": "Suspected Region",
    "可疑区域": "Suspected Region",
    "tool target & hypothesis": "Tool Target & Hypothesis",
    "tool target and hypothesis": "Tool Target & Hypothesis",
    "tool target 与 hypothesis": "Tool Target & Hypothesis",
    "工具目标与假设": "Tool Target & Hypothesis",
    "工具目标": "Tool Target & Hypothesis",
}
_ANOM_CUE = re.compile(
    r"(异常|不自然|模糊|拼接|重复|缺失|添加|删除|替换|重绘|编辑|篡改|"
    r"融合不自然|不连续|不一致|可疑|伪造|畸变|生成感|疑似|错位|"
    r"断裂|突兀|异常区域|不协调|人工|后期|"
    r"unnatural|not\s+natural|inconsistent|not\s+consistent|implausible|"
    r"artificial|suspicious|tamper|manipulat|repaint|synthetic|composite|"
    r"duplicat|missing|seam|anomal|mismatch|distort|digital\s+placement|"
    r"possible\s+(?:digital|local)?\s*edit|sharp\s+and\s+clean|"
    r"staged|overly\s+smooth)", re.I)
_NEG_PREFIX = re.compile(
    r"^(?:但|不过|然而|而|且|同时|并且|另外|此外|but|however|yet|although|"
    r"though|still|also)[\s,，:：]*", re.I)
_NEG_CLAUSE = re.compile(
    r"(?i)^(?:none|无|没有|未见|未发现|不存在|未观察到|未呈现|无明显|没有明显|"
    r"未见明显|未发现明显|未观察到明显|未呈现明显|not\b|no\b|without\b|"
    r"nothing\b|n/?a\b|no\s+obvious|no\s+visible|no\s+clear)")
_NEG_ANY = re.compile(
    r"(无明显|没有明显|未见明显|未发现明显|无明显可见|无可见|no\s+(?:obvious|visible|clear|significant)"
    r"|not\s+(?:obvious|visible)|without\s+(?:any|obvious|visible))", re.I)
_EXAMPLE_START = re.compile(
    r"^(?:如|例如|比如|包括|such as|e\.g\.|for example|including)", re.I)


def parse_planning_fields(raw: str) -> dict:
    text = raw or ""
    matches = list(_FIELD_RE.finditer(text))
    if not matches:
        pat = re.compile(
            r"(Visual\s+Observation|视觉观察|Suspected\s+Anomalies|疑似异常|"
            r"Suspected\s+Region|可疑区域|Tool\s+Target\s*(?:&|and|与)\s*Hypothesis|"
            r"工具目标\s*(?:与|&|和)?\s*假设|工具目标)\s*[:：]\s*", re.I)
        matches = list(pat.finditer(text))
    fields: Dict[str, str] = {}
    for i, m in enumerate(matches):
        key_raw = re.sub(r"\s+", " ", m.group(1)).strip().lower()
        key = _FIELD_CANON.get(key_raw)
        if not key:
            if "visual" in key_raw or "视觉" in key_raw:
                key = "Visual Observation"
            elif "anomal" in key_raw or "异常" in key_raw:
                key = "Suspected Anomalies"
            elif "region" in key_raw or "区域" in key_raw:
                key = "Suspected Region"
            else:
                key = "Tool Target & Hypothesis"
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        val = text[m.end():end]
        if key == "Tool Target & Hypothesis":
            val = re.split(r"</planning>|</reasoning>|<\|", val, maxsplit=1)[0]
        else:
            val = re.split(r"</planning>|</reasoning>|<call_|</call_|<\|",
                           val, maxsplit=1)[0]
        fields.setdefault(key, val.strip())
    return fields


def classify_suspected_region(value: Optional[str]) -> dict:
    raw = value or ""
    v = re.sub(r"\s+", " ", raw).strip().strip("`*\"'。.;； ")
    if not v:
        return {"raw": raw, "kind": "missing", "bbox": None, "full_frame": False}
    low = v.lower()
    if (low.startswith("none") or re.fullmatch(
            r"(?:none|无|没有|无明显|无明确|不适用|n/?a)", low)):
        return {"raw": raw, "kind": "none", "bbox": None, "full_frame": False}
    bboxes = re.findall(
        r"\[\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)\s*\]", v)
    if bboxes:
        bbox = [int(x) for x in bboxes[0]]
        full = bbox == [0, 0, 1000, 1000] or (
            bbox[0] <= 0 and bbox[1] <= 0 and bbox[2] >= 1000 and bbox[3] >= 1000)
        return {"raw": raw, "kind": "bbox", "bbox": bbox, "full_frame": full}
    return {"raw": raw, "kind": "text", "bbox": None, "full_frame": False}


def classify_anomalies(value: Optional[str]) -> dict:
    raw = value or ""
    v = re.sub(r"\s+", " ", raw).strip().strip("`*\"'。.;； ")
    if not v:
        return {"raw": raw, "kind": "missing"}
    if v.lower() in ("none", "n/a", "无"):
        return {"raw": raw, "kind": "none"}
    clauses = [c.strip() for c in re.split(r"[，。；;,.!?！？]", v)
               if c.strip()]
    pos, neg = [], []
    prev_neg = False
    for c in clauses:
        stripped = _NEG_PREFIX.sub("", c).strip()
        is_neg = bool(_NEG_CLAUSE.search(stripped)
                      or _NEG_ANY.search(stripped))
        if prev_neg and _EXAMPLE_START.search(stripped):
            neg.append(c)
            prev_neg = True
            continue
        if is_neg:
            neg.append(c)
            prev_neg = True
        elif _ANOM_CUE.search(stripped):
            pos.append(c)
            prev_neg = False
        else:
            prev_neg = False
    if pos:
        return {"raw": raw, "kind": "concrete", "positive_clauses": pos}
    if neg or not _ANOM_CUE.search(v):
        return {"raw": raw, "kind": "none", "negative_clauses": neg}
    return {"raw": raw, "kind": "other"}


def region_consistency(region: dict, anomalies: dict) -> str:
    rk, ak = region.get("kind"), anomalies.get("kind")
    if ak == "concrete" and rk == "none":
        return "concrete_anomaly_with_region_none"
    if ak == "concrete" and rk == "bbox" and region.get("full_frame"):
        return "concrete_anomaly_with_full_frame_region"
    if ak == "concrete" and rk in ("bbox", "text"):
        return "concrete_anomaly_with_region"
    if ak == "none" and rk == "none":
        return "no_anomaly_region_none"
    if ak == "none" and rk in ("bbox", "text"):
        return "no_anomaly_with_region"
    if rk == "missing" or ak == "missing":
        return "missing_field"
    return "other"


def _tool_hits(text: str) -> List[str]:
    t = text or ""
    return [tool for tool in TOOLS
            if re.search(rf"(?i)(?<![a-z]){_TOOL_ALT[tool]}(?![a-z])", t)]


def _clean_text(v: Any, n: int = 800) -> str:
    s = re.sub(r"\s+", " ", str(v or "")).strip()
    return s if len(s) <= n else s[:n] + "…"


def _mean(values: Iterable[Optional[float]]) -> Optional[float]:
    xs = [float(v) for v in values if isinstance(v, (int, float))]
    return round(sum(xs) / len(xs), 4) if xs else None


def _median(values: Iterable[Optional[float]]) -> Optional[float]:
    xs = [float(v) for v in values if isinstance(v, (int, float))]
    return round(statistics.median(xs), 4) if xs else None


def _rate(num: int, den: int) -> Optional[float]:
    return round(num / den, 4) if den else None


def _load_records_from_dirs(dirs: List[Path]) -> Dict[str, dict]:
    out: Dict[str, dict] = {}
    missing_dirs = []
    for directory in dirs:
        if not directory.exists():
            missing_dirs.append(str(directory))
            continue
        p = directory / "records.json"
        data = None
        if p.exists():
            data = json.loads(p.read_text(encoding="utf-8"))
        else:
            pj = directory / "records.jsonl"
            if pj.exists():
                data = [json.loads(line) for line in pj.read_text(
                    encoding="utf-8").splitlines() if line.strip()]
        for rec in data or []:
            if isinstance(rec, dict) and rec.get("sample_id"):
                out[str(rec["sample_id"])] = rec
    if missing_dirs:
        print(f"[warn] missing dirs: {missing_dirs}", file=sys.stderr)
    return out


def _trace_path(record: dict) -> Optional[Path]:
    raw = record.get("trace_path")
    if not raw:
        return None
    p = Path(str(raw))
    if not p.is_absolute():
        p = ROOT / p
    if p.exists():
        return p
    # A0 worktree may have written a relative path to its own worktree; search
    # the current experiment output traces by sample suffix/name.
    alt = Path(str(raw))
    for candidate_dir in (Path(record.get("_exp_dir") or "") / "traces",):
        if candidate_dir.exists():
            hits = sorted(candidate_dir.glob(f"*{record.get('sample_id')}*.json"))
            if hits:
                return hits[0]
    return None


def _load_trace(record: dict) -> dict:
    p = record.get("_trace_abs")
    if p and Path(p).exists():
        return json.loads(Path(p).read_text(encoding="utf-8"))
    p = _trace_path(record)
    if p and p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {}


def _record_events(record: dict, trace: dict) -> List[dict]:
    ev = record.get("investigation_events")
    if isinstance(ev, list) and ev:
        return ev
    meta = trace.get("metadata") or {}
    ev = meta.get("investigation_events")
    return ev if isinstance(ev, list) else []


def _candidate_strong_trufor_before_pim(trace: dict) -> bool:
    chain = trace.get("evidence_chain") or []
    for token in chain:
        if token.get("source") != "trufor_expert":
            continue
        for cand in token.get("candidate_regions") or []:
            try:
                info = candidate_strength_assessment(cand)
            except Exception:  # noqa: BLE001
                continue
            per = info.get("per_source") or {}
            tr = per.get("trufor") or {}
            if tr.get("strong_candidate") or info.get("strong_candidate"):
                # Only a TruFor own strong candidate counts here.
                if tr.get("strong_candidate"):
                    return True
    return False


def _pim_extract(trace: dict) -> dict:
    chain = trace.get("evidence_chain") or []
    prior_ids = set()
    pim_tokens = []
    trufor_strong_seen = False
    for token in chain:
        source = token.get("source")
        if source == "trufor_expert":
            for cand in token.get("candidate_regions") or []:
                if cand.get("candidate_id"):
                    prior_ids.add(str(cand["candidate_id"]))
                try:
                    info = candidate_strength_assessment(cand)
                    tr = (info.get("per_source") or {}).get("trufor") or {}
                    if tr.get("strong_candidate"):
                        trufor_strong_seen = True
                except Exception:  # noqa: BLE001
                    pass
        elif source == "pim_expert":
            pim_tokens.append((token, trufor_strong_seen, set(prior_ids)))
    pim_token = pim_tokens[-1][0] if pim_tokens else None
    out = {
        "pim_token_present": pim_token is not None,
        "trufor_strong_seen": bool(trufor_strong_seen),
        "pim_after_strong_trufor": bool(pim_tokens and pim_tokens[0][1]),
        "pim_new_candidate_count": 0,
        "pim_new_candidate_ids": [],
        "pim_same_region_support_count": 0,
        "pim_own_candidate_count": 0,
        "pim_requested_high_zero": False,
        "pim_requested_mean": None,
        "pim_prior_support_count": 0,
        "pim_requested_region": None,
        "pim_candidate_ids": [],
        "pim_own_candidate_ids": [],
    }
    if pim_token is None:
        return out
    prior_ids_at_pim = pim_tokens[0][2]
    own_ids = []
    new_ids = []
    same_support = 0
    for cand in pim_token.get("candidate_regions") or []:
        cid = str(cand.get("candidate_id") or "")
        per = cand.get("per_source") or {}
        sources = set(str(x).lower() for x in (cand.get("sources") or []))
        if per.get("pim") is not None or "pim" in sources:
            own_ids.append(cid)
            if cid and cid not in prior_ids_at_pim:
                new_ids.append(cid)
        if per.get("pim") is not None and per.get("trufor") is not None:
            same_support += 1
        elif {"pim", "trufor"} <= sources:
            same_support += 1
    out.update({
        "pim_new_candidate_count": len(set(new_ids)),
        "pim_new_candidate_ids": sorted(set(new_ids)),
        "pim_same_region_support_count": same_support,
        "pim_own_candidate_count": len(set(own_ids)),
        "pim_candidate_ids": [str(c.get("candidate_id")) for c in
                              (pim_token.get("candidate_regions") or [])],
        "pim_own_candidate_ids": sorted(set(own_ids)),
    })
    check = pim_token.get("pim_region_check") or {}
    req = check.get("requested_region")
    out["pim_requested_region"] = req
    if isinstance(req, dict):
        hp = req.get("high_response_pixels")
        if hp == 0:
            out["pim_requested_high_zero"] = True
        out["pim_requested_mean"] = req.get("mean_response")
    prior_regs = check.get("prior_candidate_regions") or []
    out["pim_prior_support_count"] = sum(
        1 for item in prior_regs
        if isinstance(item, dict) and item.get("same_region_support"))
    out["pim_negative_evidence"] = bool(
        pim_tokens and (
            out["pim_requested_high_zero"]
            or (prior_regs and out["pim_prior_support_count"] == 0)))
    return out


def _first_turn_raw(record: dict, trace: dict) -> str:
    calls = record.get("model_calls") or []
    if calls and isinstance(calls[0], dict) and calls[0].get("raw_output"):
        return str(calls[0]["raw_output"])
    for turn in trace.get("conversations") or []:
        if turn.get("from") in ("gpt", "assistant"):
            return str(turn.get("value") or "")
    return ""


def _first_turn_tools(events: List[dict], record: dict) -> List[str]:
    for ev in events:
        if ev.get("kind") == "model_turn" and ev.get("calls"):
            return [str(c.get("tool")) for c in ev["calls"]
                    if isinstance(c, dict) and c.get("tool")]
    return [str(record.get("first_tool"))] if record.get("first_tool") else []


def _bbox_iou(a, b) -> float:
    if not (isinstance(a, list) and isinstance(b, list)
            and len(a) == 4 and len(b) == 4):
        return 0.0
    try:
        ay0, ax0, ay1, ax1 = (float(v) for v in a)
        by0, bx0, by1, bx1 = (float(v) for v in b)
    except (TypeError, ValueError):
        return 0.0
    iy0, ix0 = max(ay0, by0), max(ax0, bx0)
    iy1, ix1 = min(ay1, by1), min(ax1, bx1)
    inter = max(0.0, iy1 - iy0) * max(0.0, ix1 - ix0)
    area_a = max(0.0, ay1 - ay0) * max(0.0, ax1 - ax0)
    area_b = max(0.0, by1 - by0) * max(0.0, bx1 - bx0)
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


def _valid_bbox(bbox) -> bool:
    if not (isinstance(bbox, list) and len(bbox) == 4):
        return False
    try:
        y0, x0, y1, x1 = (int(v) for v in bbox)
    except (TypeError, ValueError):
        return False
    return (0 <= y0 < y1 <= 1000 and 0 <= x0 < x1 <= 1000)


def _region_relation(initial, target) -> tuple:
    """Return (relation, iou) between an initial visual bbox and a later bbox."""
    initial_valid = _valid_bbox(initial)
    target_valid = _valid_bbox(target)
    if initial_valid and target_valid:
        iou = round(_bbox_iou(initial, target), 4)
        if iou >= 0.99:
            return "same", iou
        if iou > 0:
            return "overlap", iou
        return "different", iou
    if initial_valid:
        return "only_initial", None
    if target_valid:
        return "only_target", None
    return "none", None


def _state_note_audit(trace: dict) -> dict:
    """Check each delivered state note against the actual local tool state."""
    meta = trace.get("metadata") or {}
    bindings = meta.get("tool_bindings") or {}
    local_tools = {
        str(tool) for tool, binding in bindings.items()
        if isinstance(binding, dict)
        and str(binding.get("capability") or "") == "local_manipulation"}
    expert_to_tool = {
        str(binding.get("expert")): str(tool)
        for tool, binding in bindings.items()
        if isinstance(binding, dict) and binding.get("expert")}
    if not local_tools:
        local_tools = {"trufor", "pim"}
    for tool in local_tools:
        expert_to_tool.setdefault(tool, tool)
        expert_to_tool.setdefault(f"{tool}_expert", tool)
    for tool in TOOLS:
        expert_to_tool.setdefault(tool, tool)
        expert_to_tool.setdefault(f"{tool}_expert", tool)
    measured_local = set()
    failed_local = set()
    total = 0
    inconsistent = 0
    old_phrase = 0
    no_local_total = 0
    no_local_conflict = 0
    probe_only_total = 0
    probe_only_conflict = 0
    last_measured_tool = None
    issues = []
    for index, turn in enumerate(trace.get("conversations") or []):
        if turn.get("from") != "user":
            continue
        value = str(turn.get("value") or "")
        if value.startswith('{"evidence_id"'):
            try:
                token = json.loads(value)
            except Exception:  # noqa: BLE001
                token = {}
            tool = expert_to_tool.get(str(token.get("expert") or ""))
            if tool in local_tools:
                if str(token.get("status") or "") == "failed":
                    failed_local.add(tool)
                elif str(token.get("status") or "measured") == "measured":
                    measured_local.add(tool)
            elif str(token.get("status") or "measured") == "measured":
                last_measured_tool = tool
            continue
        failure_match = re.match(r"\[System: 工具 `([^`]+)` 执行失败", value)
        if failure_match:
            tool = failure_match.group(1)
            if tool in local_tools:
                failed_local.add(tool)
            continue
        if not value.startswith("[System: 本会话状态"):
            continue
        total += 1
        note = value
        has_old = "已有一份局部证据" in note
        if has_old:
            old_phrase += 1
        if len(measured_local) == 0:
            no_local_total += 1
            if has_old or "当前尚未取得局部编辑测量" not in note:
                no_local_conflict += 1
            if last_measured_tool == "probe":
                probe_only_total += 1
                if has_old or "当前尚未取得局部编辑测量" not in note:
                    probe_only_conflict += 1
        expected_ok = False
        if len(measured_local) == 0:
            expected_ok = (
                "当前尚未取得局部编辑测量" in note
                and "当前已取得" not in note.split("当前尚未取得局部编辑测量")[0]
                and "当前可用的局部专家均已完成测量" not in note
                and not has_old)
        elif len(measured_local) < len(local_tools):
            match = re.search(r"当前已取得([^。]*?)的局部测量", note)
            names = set()
            if match:
                names = {x.strip() for x in match.group(1).split("、")
                         if x.strip()}
            expected_ok = (
                names == measured_local
                and "当前尚未取得局部编辑测量" not in note
                and "当前可用的局部专家均已完成测量" not in note
                and not has_old)
        else:
            expected_ok = (
                "当前可用的局部专家均已完成测量" in note
                and "当前尚未取得局部编辑测量" not in note
                and not has_old)
        if not expected_ok:
            inconsistent += 1
            if len(issues) < 3:
                issues.append({
                    "turn": index,
                    "measured_local": sorted(measured_local),
                    "failed_local": sorted(failed_local),
                    "excerpt": _clean_text(note, 320),
                })
    return {
        "state_note_count": total,
        "state_note_inconsistent_count": inconsistent,
        "state_note_old_conflict_count": old_phrase,
        "state_note_no_local_total": no_local_total,
        "state_note_no_local_conflict_total": no_local_conflict,
        "state_note_probe_only_total": probe_only_total,
        "state_note_probe_only_conflict_total": probe_only_conflict,
        "state_note_issues": issues,
    }


def _evidence_categories(trace: dict, sample: dict) -> dict:
    """Sample-level visible local evidence categories for §14.182 adoption stats."""
    chain = trace.get("evidence_chain") or []
    local_tokens = [
        tok for tok in chain
        if str(tok.get("capability") or "") == "local_manipulation"
        and str(tok.get("status") or "measured") != "failed"]
    trufor_tokens = [t for t in local_tokens
                     if t.get("source") == "trufor_expert"]
    pim_tokens = [t for t in local_tokens if t.get("source") == "pim_expert"]

    def own(cand: dict, expert: str):
        per = cand.get("per_source") or {}
        data = per.get(expert)
        if isinstance(data, dict):
            return data
        sources = [str(x).lower() for x in (cand.get("sources") or [])]
        if expert in sources and (expert != "pim"
                                  or cand.get("reliability") is None):
            return cand
        return None

    def cand_bbox(cand: dict, data: dict):
        bbox = (data.get("bbox_normalized_1000")
                or cand.get("bbox_normalized_1000"))
        return [int(v) for v in bbox] if _valid_bbox(bbox) else None

    trufor_entries = []
    pim_entries = []
    for tok in trufor_tokens:
        for cand in tok.get("candidate_regions") or []:
            data = own(cand, "trufor")
            if not isinstance(data, dict):
                continue
            mean = data.get("mean_response")
            rel = data.get("reliability")
            if not isinstance(mean, (int, float)):
                continue
            trufor_entries.append({
                "bbox": cand_bbox(cand, data),
                "mean": float(mean),
                "rel": float(rel) if isinstance(rel, (int, float)) else None,
            })
    for tok in pim_tokens:
        for cand in tok.get("candidate_regions") or []:
            data = own(cand, "pim")
            if not isinstance(data, dict):
                continue
            mean = data.get("mean_response")
            if not isinstance(mean, (int, float)):
                continue
            pim_entries.append({
                "bbox": cand_bbox(cand, data),
                "mean": float(mean),
                "rel": None,
            })
    trufor_strong = [
        e for e in trufor_entries
        if e["mean"] >= 0.75 and e["rel"] is not None and e["rel"] >= 0.60]
    trufor_high_midlow = [
        e for e in trufor_entries
        if e["mean"] >= 0.75
        and (e["rel"] is None or e["rel"] < 0.60)]
    pim_strong = [e for e in pim_entries if e["mean"] >= 0.90]
    relations = []
    for tok in local_tokens:
        for rel in tok.get("candidate_spatial_relations") or []:
            if isinstance(rel, dict):
                relations.append(rel)
        for cand in tok.get("candidate_regions") or []:
            for rel in cand.get("spatial_relations") or []:
                if isinstance(rel, dict):
                    relations.append(rel)
    dual_overlap = False
    dual_relation_types = set()
    dual_bboxes = []
    for rel in relations:
        rtype = " ".join(str(rel.get(k) or "") for k in (
            "spatial_relation", "relation_type", "containment")).lower()
        if not rtype or "disjoint" in rtype:
            continue
        if ("overlap" in rtype or "contain" in rtype
                or "包含" in rtype or "交叠" in rtype or "重叠" in rtype):
            dual_overlap = True
            dual_relation_types.add(rtype.strip())
            for key in ("trufor_bbox_normalized_1000",
                        "pim_bbox_normalized_1000"):
                bbox = rel.get(key)
                if _valid_bbox(bbox):
                    dual_bboxes.append([int(v) for v in bbox])
    both_no_clear = bool(
        trufor_tokens and pim_tokens
        and not any(e["mean"] >= 0.75 for e in trufor_entries)
        and not any(e["mean"] >= 0.75 for e in pim_entries))

    mask = None
    if str(sample.get("local_manipulation") or "") == "Tampered":
        mask = mask_data(sample)

    def gt_stats(entries):
        if mask is None:
            return None, None
        bboxes = [e["bbox"] for e in entries if e.get("bbox")]
        if not bboxes:
            return False, 0.0
        best_iou = 0.0
        hit = False
        for bbox in bboxes:
            res = regions_iou([{"bbox": bbox}], mask)
            if res.get("iou_bbox") is not None:
                best_iou = max(best_iou, float(res.get("iou_bbox") or 0.0))
            hit = hit or bool(res.get("hit"))
        return hit, round(best_iou, 4)

    def dual_gt():
        if mask is None:
            return None
        if not dual_bboxes:
            return None
        hit = False
        for bbox in dual_bboxes:
            res = regions_iou([{"bbox": bbox}], mask)
            hit = hit or bool(res.get("hit"))
        return hit

    ts_hit, ts_iou = gt_stats(trufor_strong)
    th_hit, th_iou = gt_stats(trufor_high_midlow)
    ps_hit, ps_iou = gt_stats(pim_strong)
    dg_hit = dual_gt()
    return {
        "evidence_trufor_strong_high_rel": bool(trufor_strong),
        "evidence_trufor_strong_high_rel_ongt": ts_hit,
        "evidence_trufor_strong_gt_iou": ts_iou,
        "evidence_trufor_high_midlow_rel": bool(trufor_high_midlow),
        "evidence_trufor_high_midlow_rel_ongt": th_hit,
        "evidence_trufor_high_midlow_gt_iou": th_iou,
        "evidence_pim_strong": bool(pim_strong),
        "evidence_pim_strong_ongt": ps_hit,
        "evidence_pim_strong_gt_iou": ps_iou,
        "evidence_dual_overlap_or_containment": bool(dual_overlap),
        "evidence_dual_overlap_or_containment_ongt": dg_hit,
        "evidence_dual_relation_types": "|".join(
            sorted(dual_relation_types)),
        "evidence_dual_both_no_clear_response": both_no_clear,
        "evidence_trufor_max_mean": (
            round(max((e["mean"] for e in trufor_entries), default=0.0), 4)
            if trufor_entries else None),
        "evidence_trufor_max_rel": (
            round(max((e["rel"] for e in trufor_entries
                       if e["rel"] is not None), default=0.0), 4)
            if any(e["rel"] is not None for e in trufor_entries) else None),
        "evidence_pim_max_mean": (
            round(max((e["mean"] for e in pim_entries), default=0.0), 4)
            if pim_entries else None),
        "evidence_local_tokens_n": len(local_tokens),
    }


def build_row(arm: str, sample: dict, record: dict, trace: dict) -> dict:
    sid = str(sample.get("sample_id"))
    truth_label = str(sample.get("label") or "").strip()
    truth_local = str(sample.get("local_manipulation") or "").strip()
    verdict = str(record.get("verdict") or "").strip()
    local_pred = str(record.get("local_manipulation") or "").strip()
    overall_correct = verdict == truth_label
    overall_abstain = verdict not in ("Real", "Fake")
    real_fp = truth_label == "Real" and verdict == "Fake"
    local_correct = local_pred == truth_local
    local_tp = truth_local == "Tampered" and local_pred == "Tampered"
    local_fp = truth_local == "Not tampered" and local_pred == "Tampered"
    local_fn = truth_local == "Tampered" and local_pred != "Tampered"
    local_abstain = local_pred not in ("Tampered", "Not tampered")
    both = overall_correct and local_correct

    # --- first turn / suspected region consistency ---
    raw_first = _first_turn_raw(record, trace)
    fields = parse_planning_fields(raw_first)
    anomalies = classify_anomalies(fields.get("Suspected Anomalies"))
    region = classify_suspected_region(fields.get("Suspected Region"))
    consistency = region_consistency(region, anomalies)
    first_tools = _first_turn_tools(_record_events(record, trace), record)
    first_tool = str(record.get("first_tool") or (first_tools[0] if first_tools else "")
                     or "").lower()
    hypothesis = fields.get("Tool Target & Hypothesis") or ""
    hyp_tools = _tool_hits(hypothesis)
    first_text_action_mismatch = bool(
        first_tool and hyp_tools and first_tool not in hyp_tools)
    if first_tool and re.search(r"(无需|不需要|不必|不调用|do not call|no need).{0,20}",
                                hypothesis, re.I):
        first_text_action_mismatch = True
    region_bbox = region.get("bbox")
    first_region_valid_bbox = (
        region.get("kind") == "bbox" and _valid_bbox(region_bbox))
    first_region_non_full_bbox = bool(
        first_region_valid_bbox and not region.get("full_frame"))
    top_level_calls = Parser.executable_calls(
        raw_first, known_tools=set(TOOLS))
    first_call_bbox = top_level_calls[0][1] if top_level_calls else None
    first_call_has_bbox = bool(
        isinstance(first_call_bbox, list) and _valid_bbox(first_call_bbox))
    first_call_region_iou = None
    if first_region_valid_bbox and first_call_has_bbox:
        first_call_region_iou = round(
            _bbox_iou(region_bbox, first_call_bbox), 4)
        if first_call_region_iou >= 0.99:
            first_call_region_relation = "same"
        elif first_call_region_iou > 0:
            first_call_region_relation = "overlap"
        else:
            first_call_region_relation = "different"
    elif first_region_valid_bbox:
        first_call_region_relation = "only_region"
    elif first_call_has_bbox:
        first_call_region_relation = "only_call"
    else:
        first_call_region_relation = "none"
    first_region_without_anomaly = consistency == "no_anomaly_with_region"
    first_visual_text = str(fields.get("Visual Observation") or "").strip()
    first_anomalies_text = str(fields.get("Suspected Anomalies") or "").strip()
    first_suspected_region_text = str(fields.get("Suspected Region") or "").strip()
    first_region_specific_local_bbox = (
        consistency == "concrete_anomaly_with_region")
    first_region_full_frame_concrete = (
        consistency == "concrete_anomaly_with_full_frame_region")

    # --- event-derived active investigation behavior ---
    events = _record_events(record, trace)
    req_events = [ev for ev in events if ev.get("kind") == "expert_request"]
    measured_events = [ev for ev in events if ev.get("kind") == "expert_measurement"]
    fv_event = next((ev for ev in events
                     if ev.get("kind") == "first_verdict_attempt"), None)
    if fv_event is None:
        fva = record.get("first_verdict_attempt")
        if isinstance(fva, dict):
            fv_event = {"turn": fva.get("turn"), "seq": 10**9,
                        "verdict": fva.get("verdict"),
                        "local_manipulation": fva.get("local_manipulation")}
    fv_turn = (fv_event or {}).get("turn")
    fv_seq = (fv_event or {}).get("seq")
    if fv_seq is None and fv_turn is not None:
        # fall back to the last event of the first-verdict turn before feedback
        fv_seq = max((ev.get("seq", 0) for ev in events
                      if ev.get("turn") == fv_turn
                      and ev.get("kind") in ("model_turn", "first_verdict_attempt")),
                     default=10**9)
    fv_local = ((fv_event or {}).get("local_manipulation")
                or (record.get("first_verdict_attempt") or {}).get("local_manipulation"))
    fv_label = ((fv_event or {}).get("verdict")
                or (record.get("first_verdict_attempt") or {}).get("verdict"))
    exec_reqs = [ev for ev in req_events if ev.get("request_status") == "executed"]
    before_fv = [ev for ev in exec_reqs
                 if fv_seq is None or ev.get("seq", 10**9) < fv_seq]
    calls_before_fv = len(before_fv)
    tools_before_fv = [str(ev.get("tool")) for ev in before_fv
                       if ev.get("tool")]
    local_before_fv = [ev for ev in measured_events
                       if ev.get("tool") in ("trufor", "pim")
                       and (fv_seq is None or ev.get("seq", 10**9) < fv_seq)]
    local_measured_before_fv = bool(local_before_fv)
    proactive_pre_calls = [ev for ev in exec_reqs
                           if ev.get("trigger") == "proactive_investigation"]
    post_verdict_calls = [ev for ev in exec_reqs
                          if ev.get("trigger") == "post_verdict_autonomous"]
    autonomous_calls = proactive_pre_calls + post_verdict_calls
    lc_retest_calls = [ev for ev in exec_reqs
                       if ev.get("trigger") == "last_check_retest"]
    correction_calls = [ev for ev in exec_reqs
                        if ev.get("trigger") == "correction_retest"]
    unknown_calls = [ev for ev in exec_reqs
                     if ev.get("trigger") in (None, "unknown_attribution",
                                              "fast_real_review_retest")]
    lc_checks = record.get("last_check_checks") or []
    lc_feedback_events = [ev for ev in events
                          if ev.get("kind") == "feedback"
                          and str(ev.get("feedback_kind") or "").startswith(
                              "last_check")]
    duplicate_skips = sum(1 for ev in events
                          if ev.get("kind") == "duplicate_call_skipped")
    early_verdict_before_local = bool(
        fv_event is not None and not local_measured_before_fv)
    early_verdict_concrete = bool(
        early_verdict_before_local and (
            sid in CLEAR_LOCAL_4 or anomalies.get("kind") == "concrete"))
    forced_conclusion = bool(
        str(record.get("halting_reason") or "") not in ("", "model_concluded")
        or record.get("verdict_status") not in (
            None, "model_concluded", "pass_after_correction"))
    only_probe_before_fv = bool(tools_before_fv == ["probe"])
    fv_local_norm = str(fv_local or "").strip()
    first_verdict_only_probe_not_tampered = bool(
        only_probe_before_fv and fv_local_norm == "Not tampered")
    first_verdict_only_probe_uncertain = bool(
        only_probe_before_fv and fv_local_norm == "Uncertain")
    call_tools_sequence = ">".join(
        str(ev.get("tool")) for ev in exec_reqs if ev.get("tool"))
    local_reqs = [ev for ev in exec_reqs
                  if str(ev.get("tool")).lower() in ("trufor", "pim")]
    first_local_req = local_reqs[0] if local_reqs else None
    first_local_tool = (
        str(first_local_req.get("tool")).lower() if first_local_req else "")
    first_local_bbox = (
        first_local_req.get("requested_bbox") if first_local_req else None)
    if not _valid_bbox(first_local_bbox):
        first_local_bbox = None
    first_local_has_bbox = bool(first_local_bbox)
    first_local_trigger = (
        str(first_local_req.get("trigger") or "") if first_local_req else "")
    first_local_turn = (
        first_local_req.get("turn") if first_local_req else None)
    first_local_region_relation, first_local_region_iou = _region_relation(
        region_bbox, first_local_bbox)
    local_call_bboxes = []
    for ev in local_reqs:
        bbox = ev.get("requested_bbox")
        if _valid_bbox(bbox):
            local_call_bboxes.append([int(v) for v in bbox])
    local_any_bbox = bool(local_call_bboxes)
    local_initial_same_any = any(
        _region_relation(region_bbox, b)[0] in ("same", "overlap")
        for b in local_call_bboxes)
    local_initial_same_any = bool(
        first_region_valid_bbox and local_initial_same_any)
    local_lost_initial = bool(
        first_region_valid_bbox and local_reqs and not local_any_bbox)
    final_regions = record.get("suspicious_regions") or []
    final_bboxes = []
    for item in final_regions:
        bbox = item.get("bbox") if isinstance(item, dict) else None
        if _valid_bbox(bbox):
            final_bboxes.append([int(v) for v in bbox])
    final_initial_rel, final_initial_iou = ("none", None)
    best_final_iou = -1.0
    for bbox in final_bboxes:
        rel, iou = _region_relation(region_bbox, bbox)
        if rel != "none":
            if iou is not None and iou > best_final_iou:
                best_final_iou = iou
                final_initial_rel, final_initial_iou = rel, iou
            elif final_initial_rel == "none":
                final_initial_rel = rel
    if first_local_bbox and final_bboxes:
        final_local_rel, final_local_iou = ("different", 0.0)
        best = -1.0
        for bbox in final_bboxes:
            rel, iou = _region_relation(first_local_bbox, bbox)
            if iou is not None and iou > best:
                best, final_local_rel, final_local_iou = iou, rel, iou
    else:
        final_local_rel, final_local_iou = (
            "only_initial" if first_local_bbox else
            ("only_target" if final_bboxes else "none"), None)
    local_tokens = [
        tok for tok in (trace.get("evidence_chain") or [])
        if str(tok.get("capability") or "") == "local_manipulation"
        and str(tok.get("status") or "measured") != "failed"]
    token_regions = [
        tok.get("region_normalized_1000") for tok in local_tokens]
    token_valid_regions = [r for r in token_regions if _valid_bbox(r)]
    requested_token_region_match = bool(
        first_local_bbox and token_valid_regions
        and _bbox_iou(first_local_bbox, token_valid_regions[0]) >= 0.99)
    scope_all_global = bool(
        local_tokens and all(
            str(tok.get("measurement_scope") or "") == "global"
            for tok in local_tokens))
    returned_bboxes = []
    for tok in local_tokens:
        for cand in tok.get("candidate_regions") or []:
            bbox = cand.get("bbox_normalized_1000")
            if _valid_bbox(bbox):
                bbox = [int(v) for v in bbox]
                if bbox not in returned_bboxes:
                    returned_bboxes.append(bbox)
    state_audit = _state_note_audit(trace)
    evidence = _evidence_categories(trace, sample)

    # --- PIM review metrics ---
    pim_reqs = [ev for ev in req_events if str(ev.get("tool")).lower() == "pim"]
    pim_exec = [ev for ev in exec_reqs if str(ev.get("tool")).lower() == "pim"]
    pim_roles = [str(ev.get("pim_call_role") or "unknown") for ev in pim_exec]
    pim_triggers = [str(ev.get("trigger") or "unknown") for ev in pim_exec]
    pim_pre = [ev for ev in pim_exec
               if fv_seq is None or ev.get("seq", 10**9) < fv_seq]
    pim_first = bool("first_call" in pim_roles)
    pim_proactive_roles = sum(
        1 for r in pim_roles if r in ("proactive_review", "post_verdict_review"))
    pim_lc = sum(1 for t in pim_triggers if t == "last_check_retest")
    pim_corr = sum(1 for t in pim_triggers if t == "correction_retest")
    pim_reason_event = pim_reqs[0] if pim_reqs else None
    pim_planning = str((pim_reason_event or {}).get("planning_excerpt") or "")
    pim_fields = parse_planning_fields(pim_planning)
    pim_reason = (pim_fields.get("Tool Target & Hypothesis")
                  or pim_planning or "")
    pim_reason_concrete = bool(
        re.search(r"(低可靠|可靠性不足|可靠性低|未覆盖|覆盖不足|定位不清|"
                  r"弥散|填补|重绘|替换|移除|冲突|具体疑点|具体区域|异常区域|"
                  r"\[[0-9 ,]+\]|bbox|同区|复核|独立)", pim_reason, re.I))
    pim_region = classify_suspected_region(pim_fields.get("Suspected Region"))
    pim_extract = _pim_extract(trace)
    pim_final_ref = False
    for r in record.get("suspicious_regions") or []:
        blob = json.dumps(r, ensure_ascii=False).lower()
        if "pim" in blob or any(
                str(x) in blob for x in pim_extract.get("pim_candidate_ids") or []):
            pim_final_ref = True
    pim_local_changed = bool(
        pim_exec and fv_local is not None and local_pred != fv_local)
    pim_new_fp = bool(pim_exec and local_fp)
    pim_downgrade = bool(
        pim_exec and truth_local == "Tampered"
        and fv_local == "Tampered" and local_pred != "Tampered")

    iou = {"iou_bbox": None, "iou_mask": None, "hit": False}
    first_region_iou = {"iou_bbox": None, "iou_mask": None, "hit": False}
    first_call_iou = {"iou_bbox": None, "iou_mask": None, "hit": False}
    mask = None
    if truth_local == "Tampered":
        mask = mask_data(sample)
        if mask is not None:
            iou = regions_iou(record.get("suspicious_regions") or [], mask)
            if first_region_valid_bbox:
                first_region_iou = regions_iou(
                    [{"bbox": region_bbox}], mask)
            else:
                first_region_iou = {
                    "iou_bbox": 0.0, "iou_mask": 0.0, "hit": False}
            if first_call_has_bbox:
                first_call_iou = regions_iou(
                    [{"bbox": first_call_bbox}], mask)
            else:
                first_call_iou = {
                    "iou_bbox": 0.0, "iou_mask": 0.0, "hit": False}
    row = {
        "arm": arm,
        "sample_id": sid,
        "dataset": sample.get("dataset"),
        "label": truth_label,
        "truth_local": truth_local,
        "verdict": verdict,
        "local_pred": local_pred,
        "overall_correct": overall_correct,
        "overall_abstain": overall_abstain,
        "real_fp": real_fp,
        "overall_wrong": (not overall_correct and not overall_abstain),
        "local_correct": local_correct,
        "local_tp": local_tp,
        "local_fp": local_fp,
        "local_fn": local_fn,
        "local_abstain": local_abstain,
        "both": both,
        "has_mask": bool(mask is not None),
        "iou_bbox": iou.get("iou_bbox"),
        "iou_mask": iou.get("iou_mask"),
        "iou_hit": bool(iou.get("hit")),
        "first_tool": first_tool,
        "first_call_local_priority": first_tool in ("trufor", "pim"),
        "clear_local_4": sid in CLEAR_LOCAL_4,
        "first_region_consistency": consistency,
        "first_specific_anomaly": anomalies.get("kind") == "concrete",
        "first_region_kind": region.get("kind"),
        "first_region_bbox": region_bbox,
        "first_region_valid_bbox": first_region_valid_bbox,
        "first_region_non_full_bbox": first_region_non_full_bbox,
        "first_region_without_anomaly": first_region_without_anomaly,
        "first_visual_present": bool(first_visual_text),
        "first_visual_chars": len(first_visual_text),
        "first_anomalies_present": bool(first_anomalies_text),
        "first_anomalies_kind": anomalies.get("kind"),
        "first_suspected_region_text": _clean_text(
            first_suspected_region_text, 200),
        "first_region_specific_local_bbox": first_region_specific_local_bbox,
        "first_region_full_frame_concrete": first_region_full_frame_concrete,
        "first_call_bbox": first_call_bbox,
        "first_call_has_bbox": first_call_has_bbox,
        "first_call_region_relation": first_call_region_relation,
        "first_call_region_iou": first_call_region_iou,
        "first_bbox_none_but_concrete": consistency == "concrete_anomaly_with_region_none",
        "first_region_iou_bbox": first_region_iou.get("iou_bbox"),
        "first_region_iou_mask": first_region_iou.get("iou_mask"),
        "first_region_hit": bool(first_region_iou.get("hit")),
        "first_call_iou_bbox": first_call_iou.get("iou_bbox"),
        "first_call_iou_mask": first_call_iou.get("iou_mask"),
        "first_call_hit": bool(first_call_iou.get("hit")),
        "first_local_tool": first_local_tool,
        "first_local_trigger": first_local_trigger,
        "first_local_turn": first_local_turn,
        "first_local_bbox": first_local_bbox,
        "first_local_has_bbox": first_local_has_bbox,
        "first_local_region_relation": first_local_region_relation,
        "first_local_region_iou": first_local_region_iou,
        "local_call_count": len(local_reqs),
        "local_call_bboxes": json.dumps(local_call_bboxes),
        "local_any_bbox": local_any_bbox,
        "local_initial_same_any": local_initial_same_any,
        "local_lost_initial": local_lost_initial,
        "token_regions": json.dumps(token_valid_regions),
        "requested_token_region_match": requested_token_region_match,
        "measurement_scope_all_global": scope_all_global,
        "returned_candidate_bboxes": json.dumps(returned_bboxes),
        "final_suspicious_bboxes": json.dumps(final_bboxes),
        "final_vs_initial_relation": final_initial_rel,
        "final_vs_initial_iou": final_initial_iou,
        "final_vs_first_local_relation": final_local_rel,
        "final_vs_first_local_iou": final_local_iou,
        "first_hypothesis_tools": "|".join(hyp_tools),
        "first_actual_call": "|".join(first_tools),
        "first_text_action_mismatch": first_text_action_mismatch,
        "first_planning_excerpt": _clean_text(raw_first, 1000),
        "first_verdict_turn": fv_turn,
        "first_verdict_label": fv_label,
        "first_verdict_local": fv_local,
        "calls_before_first_verdict": calls_before_fv,
        "tools_before_first_verdict": "|".join(tools_before_fv),
        "local_measured_before_first_verdict": local_measured_before_fv,
        "early_verdict_before_local": early_verdict_before_local,
        "early_verdict_with_concrete_doubt": early_verdict_concrete,
        "only_probe_before_first_verdict": only_probe_before_fv,
        "first_verdict_only_probe_not_tampered": first_verdict_only_probe_not_tampered,
        "first_verdict_only_probe_uncertain": first_verdict_only_probe_uncertain,
        "call_tools_sequence": call_tools_sequence,
        "state_note_count": state_audit["state_note_count"],
        "state_note_inconsistent_count": state_audit["state_note_inconsistent_count"],
        "state_note_old_conflict_count": state_audit["state_note_old_conflict_count"],
        "state_note_no_local_total": state_audit["state_note_no_local_total"],
        "state_note_no_local_conflict_total": state_audit[
            "state_note_no_local_conflict_total"],
        "state_note_probe_only_total": state_audit["state_note_probe_only_total"],
        "state_note_probe_only_conflict_total": state_audit[
            "state_note_probe_only_conflict_total"],
        "state_note_issues": state_audit["state_note_issues"],
        "proactive_pre_verdict_calls": len(proactive_pre_calls),
        "post_verdict_autonomous_calls": len(post_verdict_calls),
        "autonomous_retest_calls": len(autonomous_calls),
        "autonomous_retest_samples": bool(autonomous_calls),
        "last_check_checks_n": len(lc_checks),
        "last_check_feedback_n": len(lc_feedback_events),
        "last_check_retest_calls": len(lc_retest_calls),
        "last_check_retest_samples": bool(lc_retest_calls),
        "correction_retest_calls": len(correction_calls),
        "unknown_trigger_calls": len(unknown_calls),
        "forced_conclusion": forced_conclusion,
        "verdict_changed_after_first": bool(
            fv_label is not None and (fv_label != verdict or fv_local != local_pred)),
        "pim_called": bool(pim_exec),
        "pim_call_count": len(pim_exec),
        "pim_first": pim_first,
        "pim_proactive_calls": pim_proactive_roles,
        "pim_post_verdict_calls": sum(
            1 for r in pim_roles if r == "post_verdict_review"),
        "pim_last_check_calls": pim_lc,
        "pim_correction_calls": pim_corr,
        "pim_roles": "|".join(pim_roles),
        "pim_triggers": "|".join(pim_triggers),
        "trufor_strong_seen": pim_extract.get("trufor_strong_seen", False),
        "stopped_without_pim_after_strong_trufor": bool(
            pim_extract.get("trufor_strong_seen")
            and not pim_exec),
        "pim_before_first_verdict": len(pim_pre),
        "pim_after_last_check": pim_lc > 0,
        "pim_pre_call_reason": _clean_text(pim_reason, 700),
        "pim_pre_call_region_kind": pim_region.get("kind"),
        "pim_pre_call_concrete_doubt": pim_reason_concrete,
        "pim_after_strong_trufor": pim_extract["pim_after_strong_trufor"],
        "pim_new_candidate_count": pim_extract["pim_new_candidate_count"],
        "pim_new_candidate_ids": "|".join(
            pim_extract["pim_new_candidate_ids"]),
        "pim_same_region_support_count": pim_extract[
            "pim_same_region_support_count"],
        "pim_own_candidate_count": pim_extract["pim_own_candidate_count"],
        "pim_negative_evidence": bool(pim_extract.get("pim_negative_evidence")),
        "pim_requested_high_zero": pim_extract["pim_requested_high_zero"],
        "pim_prior_support_count": pim_extract["pim_prior_support_count"],
        "pim_final_referenced": pim_final_ref,
        "pim_local_changed": pim_local_changed,
        "pim_new_fp": pim_new_fp,
        "pim_downgrade": pim_downgrade,
        **evidence,
        "expert_calls": record.get("expert_calls"),
        "expert_requests_n": len(exec_reqs),
        "model_turns": record.get("model_turns"),
        "model_call_attempts": record.get("model_call_attempts"),
        "format_retries": record.get("format_retries"),
        "truncated_calls": record.get("truncated_calls"),
        "protocol_violations": record.get("protocol_violations"),
        "verdict_validation_failed": bool(record.get("verdict_validation_failed")),
        "synthesis_status": record.get("synthesis_status"),
        "input_tokens": record.get("input_tokens"),
        "generated_tokens": record.get("generated_tokens"),
        "synthesis_input_tokens": record.get("synthesis_input_tokens"),
        "synthesis_generated_tokens": record.get("synthesis_generated_tokens"),
        "elapsed_s": record.get("elapsed_s"),
        "end_to_end_elapsed_s": record.get("end_to_end_elapsed_s"),
        "investigation_elapsed_s": record.get("investigation_elapsed_s"),
        "synthesis_elapsed_s": record.get("synthesis_elapsed_s"),
        "peak_vram_gb": record.get("peak_vram_gb"),
        "halting_reason": record.get("halting_reason"),
        "verdict_status": record.get("verdict_status"),
        "duplicate_calls_skipped": duplicate_skips,
        "pim_reason_event_planning": _clean_text(pim_planning, 1000),
        "first_verdict_raw_excerpt": _clean_text(
            (record.get("first_verdict_attempt") or {}).get("raw_excerpt")
            if isinstance(record.get("first_verdict_attempt"), dict)
            else "", 1000),
        "report_excerpt": _clean_text(record.get("report"), 600),
        "reasoning_excerpt": _clean_text(record.get("reasoning"), 800),
    }
    return row


def _label_stats(rows: List[dict]) -> dict:
    n = len(rows)
    return {
        "n": n,
        "truth_tampered_n": sum(x["truth_local"] == "Tampered" for x in rows),
        "truth_not_tampered_n": sum(
            x["truth_local"] == "Not tampered" for x in rows),
        "pred_tampered_n": sum(x["local_pred"] == "Tampered" for x in rows),
        "pred_not_tampered_n": sum(
            x["local_pred"] == "Not tampered" for x in rows),
        "pred_uncertain_n": sum(
            x["local_pred"] not in ("Tampered", "Not tampered")
            for x in rows),
        "correct_adopt_n": sum(
            x["truth_local"] == "Tampered"
            and x["local_pred"] == "Tampered" for x in rows),
        "erroneous_adopt_n": sum(
            x["truth_local"] == "Not tampered"
            and x["local_pred"] == "Tampered" for x in rows),
        "correct_reject_n": sum(
            x["truth_local"] == "Not tampered"
            and x["local_pred"] == "Not tampered" for x in rows),
        "false_reject_n": sum(
            x["truth_local"] == "Tampered"
            and x["local_pred"] == "Not tampered" for x in rows),
        "abstain_edited_n": sum(
            x["truth_local"] == "Tampered"
            and x["local_pred"] not in ("Tampered", "Not tampered")
            for x in rows),
        "abstain_unedited_n": sum(
            x["truth_local"] == "Not tampered"
            and x["local_pred"] not in ("Tampered", "Not tampered")
            for x in rows),
    }


def _summarize_evidence_adoption(rows: List[dict]) -> dict:
    categories = [
        ("trufor_strong_high_rel",
         "evidence_trufor_strong_high_rel",
         "evidence_trufor_strong_high_rel_ongt"),
        ("trufor_high_midlow_rel",
         "evidence_trufor_high_midlow_rel",
         "evidence_trufor_high_midlow_rel_ongt"),
        ("pim_strong", "evidence_pim_strong", "evidence_pim_strong_ongt"),
        ("dual_overlap_or_containment",
         "evidence_dual_overlap_or_containment",
         "evidence_dual_overlap_or_containment_ongt"),
        ("dual_both_no_clear_response",
         "evidence_dual_both_no_clear_response", None),
    ]
    out = {}
    for name, flag, ongt in categories:
        selected = [x for x in rows if x.get(flag)]
        item = _label_stats(selected)
        if ongt:
            item["ongt_true"] = _label_stats(
                [x for x in selected if x.get(ongt) is True])
            item["ongt_false"] = _label_stats(
                [x for x in selected if x.get(ongt) is False])
            item["ongt_unavailable_n"] = sum(
                1 for x in selected if x.get(ongt) is None)
        out[name] = item
    return out


def summarize(rows: List[dict], samples: List[dict], arm: str) -> dict:
    n = len(samples)
    edited_n = sum(1 for s in samples if s.get("local_manipulation") == "Tampered")
    unedited_n = sum(1 for s in samples
                     if s.get("local_manipulation") == "Not tampered")
    real_n = sum(1 for s in samples if s.get("label") == "Real")
    r = [x for x in rows if x["arm"] == arm]
    by = {x["sample_id"]: x for x in r}
    quality = {
        "n": n,
        "overall_correct_n": sum(x["overall_correct"] for x in r),
        "overall_correct_rate": _rate(sum(x["overall_correct"] for x in r), n),
        "overall_abstain_n": sum(x["overall_abstain"] for x in r),
        "real_fp_n": sum(x["real_fp"] for x in r),
        "real_n": real_n,
        "overall_wrong_n": sum(x["overall_wrong"] for x in r),
        "local_correct_n": sum(x["local_correct"] for x in r),
        "local_correct_rate": _rate(sum(x["local_correct"] for x in r), n),
        "local_tp_n": sum(x["local_tp"] for x in r),
        "edited_n": edited_n,
        "local_fp_n": sum(x["local_fp"] for x in r),
        "unedited_n": unedited_n,
        "local_fn_n": sum(x["local_fn"] for x in r),
        "local_abstain_n": sum(x["local_abstain"] for x in r),
        "local_abstain_edited_n": sum(
            1 for x in r if x["local_abstain"]
            and x["truth_local"] == "Tampered"),
        "local_abstain_unedited_n": sum(
            1 for x in r if x["local_abstain"]
            and x["truth_local"] == "Not tampered"),
        "both_n": sum(x["both"] for x in r),
        "local_f1": (
            round(2 * sum(x["local_tp"] for x in r)
                  / max(1, 2 * sum(x["local_tp"] for x in r)
                        + sum(x["local_fp"] for x in r)
                        + sum(x["local_fn"] for x in r)), 4)),
        "iou_bbox_mean": _mean(x["iou_bbox"] for x in r
                               if x["truth_local"] == "Tampered"),
        "iou_mask_mean": _mean(x["iou_mask"] for x in r
                               if x["truth_local"] == "Tampered"),
        "iou_hit_n": sum(x["iou_hit"] for x in r
                         if x["truth_local"] == "Tampered"),
        "local_precision": _rate(
            sum(x["local_tp"] for x in r),
            sum(x["local_tp"] for x in r) + sum(x["local_fp"] for x in r)),
        "local_recall": _rate(
            sum(x["local_tp"] for x in r),
            sum(x["local_tp"] for x in r) + sum(x["local_fn"] for x in r)),
        "fake_truth_n": sum(1 for x in r if x["label"] == "Fake"),
        "fake_miss_n": sum(
            1 for x in r if x["label"] == "Fake" and x["verdict"] != "Fake"),
        "fake_wrong_real_n": sum(
            1 for x in r if x["label"] == "Fake" and x["verdict"] == "Real"),
    }
    first_tools = Counter(x["first_tool"] for x in r)
    clear_rows = [x for x in r if x["clear_local_4"]]
    specific_rows = [x for x in r if x["first_specific_anomaly"]]
    behavior = {
        "first_tool_counts": {
            "probe": first_tools.get("probe", 0),
            "trufor": first_tools.get("trufor", 0),
            "pim": first_tools.get("pim", 0),
            "other_or_missing": sum(v for k, v in first_tools.items()
                                    if k not in ("probe", "trufor", "pim")),
        },
        "first_local_priority_n": sum(x["first_call_local_priority"] for x in r),
        "first_local_priority_rate": _rate(
            sum(x["first_call_local_priority"] for x in r), n),
        "clear_local_4_n": len(clear_rows),
        "clear_local_4_local_first_n": sum(
            x["first_call_local_priority"] for x in clear_rows),
        "clear_local_4_local_first_rate": _rate(
            sum(x["first_call_local_priority"] for x in clear_rows),
            len(clear_rows)),
        "first_specific_anomaly_n": len(specific_rows),
        "specific_local_first_n": sum(
            x["first_call_local_priority"] for x in specific_rows),
        "specific_local_first_rate": _rate(
            sum(x["first_call_local_priority"] for x in specific_rows),
            len(specific_rows)),
        "first_region_consistency_counts": dict(Counter(
            x["first_region_consistency"] for x in r)),
        "first_bbox_none_but_concrete_n": sum(
            x["first_bbox_none_but_concrete"] for x in r),
        "first_text_action_mismatch_n": sum(
            x["first_text_action_mismatch"] for x in r),
        "first_text_action_mismatch_samples": [
            x["sample_id"] for x in r if x["first_text_action_mismatch"]],
        "calls_before_first_verdict_total": sum(
            x["calls_before_first_verdict"] for x in r),
        "calls_before_first_verdict_mean": _mean(
            x["calls_before_first_verdict"] for x in r),
        "local_measured_before_first_verdict_n": sum(
            x["local_measured_before_first_verdict"] for x in r),
        "local_measured_before_first_verdict_rate": _rate(
            sum(x["local_measured_before_first_verdict"] for x in r), n),
        "early_verdict_before_local_n": sum(
            x["early_verdict_before_local"] for x in r),
        "early_verdict_with_concrete_doubt_n": sum(
            x["early_verdict_with_concrete_doubt"] for x in r),
        "early_verdict_with_concrete_doubt_samples": [
            x["sample_id"] for x in r if x["early_verdict_with_concrete_doubt"]],
        "proactive_pre_verdict_calls_total": sum(
            x["proactive_pre_verdict_calls"] for x in r),
        "proactive_pre_verdict_samples_n": sum(
            1 for x in r if x["proactive_pre_verdict_calls"] > 0),
        "post_verdict_autonomous_calls_total": sum(
            x["post_verdict_autonomous_calls"] for x in r),
        "post_verdict_autonomous_samples_n": sum(
            1 for x in r if x["post_verdict_autonomous_calls"] > 0),
        "autonomous_retest_calls_total": sum(
            x["autonomous_retest_calls"] for x in r),
        "autonomous_retest_samples_n": sum(
            1 for x in r if x["autonomous_retest_samples"]),
        "last_check_checks_total": sum(x["last_check_checks_n"] for x in r),
        "last_check_feedback_total": sum(x["last_check_feedback_n"] for x in r),
        "last_check_samples_n": sum(
            1 for x in r if x["last_check_checks_n"] > 0
            or x["last_check_feedback_n"] > 0),
        "last_check_retest_calls_total": sum(
            x["last_check_retest_calls"] for x in r),
        "last_check_retest_samples_n": sum(
            1 for x in r if x["last_check_retest_samples"]),
        "correction_retest_calls_total": sum(
            x["correction_retest_calls"] for x in r),
        "unknown_trigger_calls_total": sum(
            x["unknown_trigger_calls"] for x in r),
        "forced_conclusion_samples_n": sum(
            1 for x in r if x["forced_conclusion"]),
        "verdict_changed_after_first_n": sum(
            x["verdict_changed_after_first"] for x in r),
    }
    behavior.update({
        "only_probe_before_first_verdict_n": sum(
            x["only_probe_before_first_verdict"] for x in r),
        "first_verdict_only_probe_not_tampered_n": sum(
            x["first_verdict_only_probe_not_tampered"] for x in r),
        "first_verdict_only_probe_uncertain_n": sum(
            x["first_verdict_only_probe_uncertain"] for x in r),
        "first_region_without_anomaly_n": sum(
            x["first_region_without_anomaly"] for x in r),
    })
    masked_rows = [x for x in r
                   if x["truth_local"] == "Tampered" and x["has_mask"]]
    masked_excl_full = [
        x for x in masked_rows
        if not (x["first_region_kind"] == "bbox"
                and x.get("first_region_bbox")
                and x.get("first_region_non_full_bbox") is False
                and x.get("first_region_valid_bbox") is True)]
    masked_nonfull = [x for x in masked_rows
                      if x["first_region_non_full_bbox"]]
    first_visual = {
        "visual_observation_present_n": sum(
            x["first_visual_present"] for x in r),
        "anomalies_present_n": sum(
            x["first_anomalies_present"] for x in r),
        "anomalies_kind_counts": dict(Counter(
            str(x.get("first_anomalies_kind") or "missing") for x in r)),
        "region_kind_counts": dict(Counter(
            str(x.get("first_region_kind") or "missing") for x in r)),
        "valid_bbox_n": sum(x["first_region_valid_bbox"] for x in r),
        "non_full_valid_bbox_n": sum(
            x["first_region_non_full_bbox"] for x in r),
        "full_frame_bbox_n": sum(
            1 for x in r if x["first_region_valid_bbox"]
            and not x["first_region_non_full_bbox"]),
        "none_n": sum(x["first_region_kind"] == "none" for x in r),
        "missing_n": sum(x["first_region_kind"] == "missing" for x in r),
        "specific_local_bbox_n": sum(
            x["first_region_specific_local_bbox"] for x in r),
        "full_frame_concrete_n": sum(
            x["first_region_full_frame_concrete"] for x in r),
        "concrete_anomaly_region_none_n": sum(
            x["first_bbox_none_but_concrete"] for x in r),
        "region_without_anomaly_n": sum(
            x["first_region_without_anomaly"] for x in r),
        "call_tag_has_bbox_n": sum(x["first_call_has_bbox"] for x in r),
        "call_region_relation_counts": dict(Counter(
            x["first_call_region_relation"] for x in r)),
        "masked_samples_n": len(masked_rows),
        "first_region_iou_bbox_mean": _mean(
            x["first_region_iou_bbox"] for x in masked_rows),
        "first_region_iou_mask_mean": _mean(
            x["first_region_iou_mask"] for x in masked_rows),
        "first_region_hit_n": sum(x["first_region_hit"] for x in masked_rows),
        "first_region_excl_full_n": len(masked_excl_full),
        "first_region_excl_full_iou_bbox_mean": _mean(
            x["first_region_iou_bbox"] for x in masked_excl_full),
        "first_region_excl_full_iou_mask_mean": _mean(
            x["first_region_iou_mask"] for x in masked_excl_full),
        "first_region_excl_full_hit_n": sum(
            x["first_region_hit"] for x in masked_excl_full),
        "first_region_nonfull_n": len(masked_nonfull),
        "first_region_nonfull_iou_bbox_mean": _mean(
            x["first_region_iou_bbox"] for x in masked_nonfull),
        "first_region_nonfull_iou_mask_mean": _mean(
            x["first_region_iou_mask"] for x in masked_nonfull),
        "first_region_nonfull_hit_n": sum(
            x["first_region_hit"] for x in masked_nonfull),
        "first_call_iou_bbox_mean": _mean(
            x["first_call_iou_bbox"] for x in masked_rows),
        "first_call_iou_mask_mean": _mean(
            x["first_call_iou_mask"] for x in masked_rows),
        "first_call_hit_n": sum(x["first_call_hit"] for x in masked_rows),
    }
    state_consistency = {
        "state_note_total": sum(x["state_note_count"] for x in r),
        "state_note_inconsistent_total": sum(
            x["state_note_inconsistent_count"] for x in r),
        "state_note_old_conflict_total": sum(
            x["state_note_old_conflict_count"] for x in r),
        "samples_with_inconsistent_state_note_n": sum(
            1 for x in r if x["state_note_inconsistent_count"] > 0),
        "samples_with_old_conflict_phrase_n": sum(
            1 for x in r if x["state_note_old_conflict_count"] > 0),
        "state_note_no_local_total": sum(
            x["state_note_no_local_total"] for x in r),
        "state_note_no_local_conflict_total": sum(
            x["state_note_no_local_conflict_total"] for x in r),
        "state_note_probe_only_total": sum(
            x["state_note_probe_only_total"] for x in r),
        "state_note_probe_only_conflict_total": sum(
            x["state_note_probe_only_conflict_total"] for x in r),
    }
    specific_rows = [
        x for x in r
        if x["first_region_non_full_bbox"]
        and not (x["first_region_kind"] == "bbox"
                 and not x["first_region_non_full_bbox"])]
    cross_round = {
        "first_local_bbox_n": sum(x["first_local_has_bbox"] for x in r),
        "first_local_region_relation_counts": dict(Counter(
            x["first_local_region_relation"] for x in r)),
        "first_local_trigger_counts": dict(Counter(
            str(x.get("first_local_trigger") or "") for x in r)),
        "first_call_has_bbox_n": sum(x["first_call_has_bbox"] for x in r),
        "first_call_probe_local_bbox_n": sum(
            1 for x in r if x["first_tool"] == "probe"
            and x["first_local_has_bbox"]),
        "first_call_local_bbox_n": sum(
            1 for x in r if x["first_tool"] in ("trufor", "pim")
            and x["first_local_has_bbox"]),
        "local_any_bbox_n": sum(x["local_any_bbox"] for x in r),
        "local_initial_same_any_n": sum(
            x["local_initial_same_any"] for x in r),
        "local_lost_initial_n": sum(
            x["local_lost_initial"] for x in r),
        "requested_token_region_match_n": sum(
            x["requested_token_region_match"] for x in r),
        "measurement_scope_all_global_n": sum(
            x["measurement_scope_all_global"] for x in r),
        "final_suspicious_region_present_n": sum(
            1 for x in r if json.loads(x["final_suspicious_bboxes"] or "[]")),
        "final_vs_initial_relation_counts": dict(Counter(
            x["final_vs_initial_relation"] for x in r)),
        "final_vs_first_local_relation_counts": dict(Counter(
            x["final_vs_first_local_relation"] for x in r)),
        "initial_specific_bbox_n": len(specific_rows),
        "initial_specific_first_local_bbox_n": sum(
            1 for x in specific_rows if x["first_local_has_bbox"]),
        "initial_specific_local_first_bbox_n": sum(
            1 for x in specific_rows if x["first_tool"] in ("trufor", "pim")
            and x["first_local_has_bbox"]),
        "initial_specific_probe_then_local_bbox_n": sum(
            1 for x in specific_rows if x["first_tool"] == "probe"
            and x["first_local_has_bbox"]),
        "initial_specific_local_same_n": sum(
            1 for x in specific_rows if x["local_initial_same_any"]),
        "initial_specific_local_lost_n": sum(
            1 for x in specific_rows if x["local_lost_initial"]),
    }
    evidence_adoption = _summarize_evidence_adoption(r)
    pim = {
        "pim_called_samples_n": sum(1 for x in r if x["pim_called"]),
        "pim_call_total": sum(x["pim_call_count"] for x in r),
        "pim_first_samples_n": sum(1 for x in r if x["pim_first"]),
        "pim_proactive_calls_total": sum(
            x["pim_proactive_calls"] for x in r),
        "pim_proactive_samples_n": sum(
            1 for x in r if x["pim_proactive_calls"] > 0),
        "pim_post_verdict_calls_total": sum(
            x.get("pim_post_verdict_calls", 0) for x in r),
        "pim_post_verdict_samples_n": sum(
            1 for x in r if x.get("pim_post_verdict_calls", 0) > 0),
        "pim_role_counts": dict(Counter(
            role for x in r for role in str(x.get("pim_roles") or "").split("|")
            if role)),
        "pim_trigger_counts": dict(Counter(
            trig for x in r for trig in str(x.get("pim_triggers") or "").split("|")
            if trig)),
        "trufor_strong_samples_n": sum(
            1 for x in r if x.get("trufor_strong_seen")),
        "pim_called_after_strong_trufor_n": sum(
            1 for x in r if x["pim_after_strong_trufor"]),
        "stopped_without_pim_after_strong_trufor_n": sum(
            1 for x in r if x.get("stopped_without_pim_after_strong_trufor")),
        "pim_last_check_calls_total": sum(
            x["pim_last_check_calls"] for x in r),
        "pim_last_check_samples_n": sum(
            1 for x in r if x["pim_last_check_calls"] > 0),
        "pim_correction_calls_total": sum(
            x["pim_correction_calls"] for x in r),
        "pim_before_first_verdict_samples_n": sum(
            1 for x in r if x["pim_before_first_verdict"] > 0),
        "pim_after_strong_trufor_samples_n": sum(
            1 for x in r if x["pim_after_strong_trufor"]),
        "pim_pre_call_concrete_doubt_n": sum(
            1 for x in r if x["pim_called"] and x["pim_pre_call_concrete_doubt"]),
        "pim_new_candidate_samples_n": sum(
            1 for x in r if x["pim_new_candidate_count"] > 0),
        "pim_new_candidate_total": sum(
            x["pim_new_candidate_count"] for x in r),
        "pim_same_region_support_samples_n": sum(
            1 for x in r if x["pim_same_region_support_count"] > 0),
        "pim_negative_evidence_samples_n": sum(
            1 for x in r if x["pim_negative_evidence"]),
        "pim_final_referenced_samples_n": sum(
            1 for x in r if x["pim_final_referenced"]),
        "pim_local_changed_samples_n": sum(
            1 for x in r if x["pim_local_changed"]),
        "pim_new_fp_samples_n": sum(1 for x in r if x["pim_new_fp"]),
        "pim_downgrade_samples_n": sum(1 for x in r if x["pim_downgrade"]),
        "duplicate_calls_skipped_total": sum(
            x["duplicate_calls_skipped"] for x in r),
    }
    cost = {
        "expert_calls_total": sum(int(x["expert_calls"] or 0) for x in r),
        "expert_calls_mean": _mean(x["expert_calls"] for x in r),
        "expert_requests_total": sum(x["expert_requests_n"] for x in r),
        "model_turns_mean": _mean(x["model_turns"] for x in r),
        "model_turns_median": _median(x["model_turns"] for x in r),
        "model_call_attempts_total": sum(
            int(x["model_call_attempts"] or 0) for x in r),
        "format_retries_total": sum(int(x["format_retries"] or 0) for x in r),
        "truncated_calls_total": sum(int(x["truncated_calls"] or 0) for x in r),
        "protocol_violations_total": sum(
            int(x["protocol_violations"] or 0) for x in r),
        "verdict_validation_failed_samples_n": sum(
            1 for x in r if x["verdict_validation_failed"]),
        "synthesis_status_counts": dict(Counter(
            str(x["synthesis_status"]) for x in r)),
        "input_tokens_total": sum(int(x["input_tokens"] or 0) for x in r),
        "input_tokens_mean": _mean(x["input_tokens"] for x in r),
        "generated_tokens_total": sum(
            int(x["generated_tokens"] or 0) for x in r),
        "generated_tokens_mean": _mean(x["generated_tokens"] for x in r),
        "synthesis_input_tokens_total": sum(
            int(x["synthesis_input_tokens"] or 0) for x in r),
        "synthesis_generated_tokens_total": sum(
            int(x["synthesis_generated_tokens"] or 0) for x in r),
        "elapsed_s_mean": _mean(x["elapsed_s"] for x in r),
        "elapsed_s_total": round(sum(float(x["elapsed_s"] or 0) for x in r), 3),
        "end_to_end_elapsed_s_mean": _mean(
            x["end_to_end_elapsed_s"] for x in r),
        "investigation_elapsed_s_mean": _mean(
            x["investigation_elapsed_s"] for x in r),
        "synthesis_elapsed_s_mean": _mean(
            x["synthesis_elapsed_s"] for x in r),
        "peak_vram_gb_max": max(
            (float(x["peak_vram_gb"] or 0) for x in r), default=0.0),
        "halting_reason_counts": dict(Counter(
            str(x["halting_reason"]) for x in r)),
        "verdict_status_counts": dict(Counter(
            str(x["verdict_status"]) for x in r)),
        "budget_exhausted_samples_n": sum(
            1 for x in r if str(x.get("halting_reason") or "") ==
            "budget_exhausted"),
    }
    return {"arm": arm, "n": len(r), "quality": quality,
            "first_visual": first_visual, "cross_round": cross_round,
            "state_note_consistency": state_consistency,
            "evidence_adoption": evidence_adoption,
            "behavior": behavior, "pim": pim, "cost": cost}


def _group_stats(rows: List[dict]) -> dict:
    n = len(rows)
    return {
        "n": n,
        "overall_correct_n": sum(x["overall_correct"] for x in rows),
        "overall_correct_rate": _rate(
            sum(x["overall_correct"] for x in rows), n),
        "overall_abstain_n": sum(x["overall_abstain"] for x in rows),
        "real_fp_n": sum(x["real_fp"] for x in rows),
        "local_correct_n": sum(x["local_correct"] for x in rows),
        "local_correct_rate": _rate(
            sum(x["local_correct"] for x in rows), n),
        "local_tp_n": sum(x["local_tp"] for x in rows),
        "local_fp_n": sum(x["local_fp"] for x in rows),
        "local_fn_n": sum(x["local_fn"] for x in rows),
        "local_abstain_n": sum(x["local_abstain"] for x in rows),
        "first_local_n": sum(x["first_call_local_priority"] for x in rows),
        "first_local_rate": _rate(
            sum(x["first_call_local_priority"] for x in rows), n),
        "proactive_pre_verdict_calls_total": sum(
            x["proactive_pre_verdict_calls"] for x in rows),
        "proactive_pre_verdict_samples_n": sum(
            1 for x in rows if x["proactive_pre_verdict_calls"] > 0),
        "proactive_pre_verdict_rate": _rate(
            sum(1 for x in rows if x["proactive_pre_verdict_calls"] > 0), n),
        "local_measured_before_first_verdict_n": sum(
            x["local_measured_before_first_verdict"] for x in rows),
        "local_measured_before_first_verdict_rate": _rate(
            sum(x["local_measured_before_first_verdict"] for x in rows), n),
        "post_verdict_autonomous_samples_n": sum(
            1 for x in rows if x["post_verdict_autonomous_calls"] > 0),
        "last_check_checks_total": sum(
            x["last_check_checks_n"] for x in rows),
        "last_check_retest_calls_total": sum(
            x["last_check_retest_calls"] for x in rows),
        "last_check_retest_samples_n": sum(
            1 for x in rows if x["last_check_retest_samples"]),
        "last_check_retest_sample_rate": _rate(
            sum(1 for x in rows if x["last_check_retest_samples"]), n),
        "state_note_inconsistent_total": sum(
            x["state_note_inconsistent_count"] for x in rows),
    }


def _first_region_category(row: dict) -> str:
    if row.get("first_region_non_full_bbox"):
        return "specific_local_bbox"
    if (row.get("first_region_valid_bbox")
            and not row.get("first_region_non_full_bbox")):
        return "full_frame_bbox"
    kind = row.get("first_region_kind")
    if kind == "none":
        return "none"
    if kind == "missing":
        return "missing"
    return "other_text"


def _path_class(left: str, right: str) -> str:
    left_seq = [x for x in str(left or "").split(">") if x]
    right_seq = [x for x in str(right or "").split(">") if x]
    if left_seq == right_seq:
        return "same_order"
    left_c = Counter(left_seq)
    right_c = Counter(right_seq)
    if left_c == right_c:
        return "same_set_diff_order"
    if (all(right_c[k] >= left_c[k] for k in right_c)
            and sum(right_c.values()) > sum(left_c.values())):
        return "added_calls"
    if (all(left_c[k] >= right_c[k] for k in left_c)
            and sum(left_c.values()) > sum(right_c.values())):
        return "reduced_calls"
    return "mixed_change"


def build_group_analysis(rows_by_arm: Dict[str, List[dict]],
                         samples: List[dict], mode: str) -> dict:
    by = {arm: {x["sample_id"]: x for x in rows_by_arm.get(arm, [])}
          for arm in ARMS}
    sids = [str(s["sample_id"]) for s in samples]
    out: Dict[str, dict] = {"schema": f"deep_state_visual_order_group_{mode}/1"}
    if mode == "60":
        s16_path = EXP_DEFAULT / "manifests/samples_16_original.json"
        s16_ids = set()
        if s16_path.exists():
            s16_ids = {str(x["sample_id"]) for x in json.loads(
                s16_path.read_text(encoding="utf-8"))["samples"]}
        out["segment"] = {}
        for arm in ARMS:
            out["segment"][arm] = {
                "16": _group_stats([
                    by[arm][sid] for sid in sids
                    if sid in s16_ids and sid in by[arm]]),
                "remaining44": _group_stats([
                    by[arm][sid] for sid in sids
                    if sid not in s16_ids and sid in by[arm]]),
            }
    out["first_region_filled"] = {}
    out["first_region_category"] = {}
    out["local_before_first_verdict"] = {}
    for arm in ARMS:
        avail = [by[arm][sid] for sid in sids if sid in by[arm]]
        out["first_region_filled"][arm] = {
            "filled": _group_stats(
                [x for x in avail if x["first_region_valid_bbox"]]),
            "not_filled": _group_stats(
                [x for x in avail if not x["first_region_valid_bbox"]]),
        }
        out["first_region_category"][arm] = {}
        for category in ("specific_local_bbox", "full_frame_bbox",
                         "none", "missing", "other_text"):
            members = [x for x in avail
                       if _first_region_category(x) == category]
            if members:
                out["first_region_category"][arm][category] = _group_stats(
                    members)
        out["local_before_first_verdict"][arm] = {
            "measured_before_first_verdict": _group_stats(
                [x for x in avail
                 if x["local_measured_before_first_verdict"]]),
            "not_measured_before_first_verdict": _group_stats(
                [x for x in avail
                 if not x["local_measured_before_first_verdict"]]),
        }
    if all(arm in by for arm in ("A0", "A2")):
        path_groups = {
            "same_order": [], "same_set_diff_order": [],
            "added_calls": [], "reduced_calls": [], "mixed_change": [],
        }
        for sid in sids:
            if sid not in by["A0"] or sid not in by["A2"]:
                continue
            cls = _path_class(
                by["A0"][sid]["call_tools_sequence"],
                by["A2"][sid]["call_tools_sequence"])
            path_groups[cls].append(sid)
        out["tool_path_A0_vs_A2"] = {
            cls: {
                arm: _group_stats([by[arm][sid] for sid in ids
                                   if sid in by[arm]])
                for arm in ARMS
            }
            for cls, ids in path_groups.items()
        }
        out["tool_path_A0_vs_A2_samples"] = path_groups
    return out

def change_rows(rows_a0: List[dict], rows_a1: List[dict]) -> List[dict]:
    a0 = {x["sample_id"]: x for x in rows_a0}
    a1 = {x["sample_id"]: x for x in rows_a1}
    out = []
    keys = [
        "verdict", "local_pred", "first_tool", "call_tools_sequence",
        "first_region_consistency", "first_region_bbox",
        "first_region_valid_bbox", "first_region_non_full_bbox",
        "first_bbox_none_but_concrete", "first_text_action_mismatch",
        "first_local_tool", "first_local_bbox", "first_local_has_bbox",
        "first_local_region_relation", "local_any_bbox",
        "local_initial_same_any", "local_lost_initial",
        "final_vs_initial_relation",
        "calls_before_first_verdict", "local_measured_before_first_verdict",
        "early_verdict_before_local", "early_verdict_with_concrete_doubt",
        "proactive_pre_verdict_calls", "post_verdict_autonomous_calls",
        "autonomous_retest_calls", "last_check_checks_n",
        "last_check_retest_calls", "correction_retest_calls",
        "pim_called", "pim_call_count", "pim_first", "pim_proactive_calls",
        "pim_last_check_calls", "pim_after_strong_trufor",
        "pim_pre_call_concrete_doubt",
        "pim_new_candidate_count", "pim_same_region_support_count",
        "pim_negative_evidence", "pim_local_changed", "pim_new_fp",
        "pim_downgrade", "state_note_inconsistent_count",
        "evidence_trufor_strong_high_rel", "evidence_trufor_high_midlow_rel",
        "evidence_pim_strong", "evidence_dual_overlap_or_containment",
        "evidence_dual_both_no_clear_response",
        "expert_calls", "model_turns", "format_retries",
        "truncated_calls", "verdict_validation_failed", "synthesis_status",
        "input_tokens", "generated_tokens", "elapsed_s",
    ]
    for sid in sorted(set(a0) | set(a1)):
        x0, x1 = a0.get(sid), a1.get(sid)
        if not x0 or not x1:
            out.append({"sample_id": sid, "status": "missing_arm"})
            continue
        diffs = {k: [x0.get(k), x1.get(k)]
                 for k in keys if x0.get(k) != x1.get(k)}
        if not diffs:
            continue
        # Quality direction (A0 -> A1).
        overall_good = (not x0["overall_correct"]) and x1["overall_correct"]
        overall_bad = x0["overall_correct"] and (not x1["overall_correct"])
        local_good = (not x0["local_correct"]) and x1["local_correct"]
        local_bad = x0["local_correct"] and (not x1["local_correct"])
        out.append({
            "sample_id": sid,
            "dataset": x1.get("dataset"),
            "label": x1.get("label"),
            "truth_local": x1.get("truth_local"),
            "diffs": diffs,
            "overall_good": overall_good,
            "overall_bad": overall_bad,
            "local_good": local_good,
            "local_bad": local_bad,
            "new_real_fp": (not x0["real_fp"]) and x1["real_fp"],
            "fixed_real_fp": x0["real_fp"] and (not x1["real_fp"]),
            "new_local_fp": (not x0["local_fp"]) and x1["local_fp"],
            "fixed_local_fp": x0["local_fp"] and (not x1["local_fp"]),
            "new_local_abstain": (
                (not x0["local_abstain"]) and x1["local_abstain"]),
            "fixed_local_abstain": (
                x0["local_abstain"] and (not x1["local_abstain"])),
            "left": {k: x0.get(k) for k in (
                "verdict", "local_pred", "first_tool", "call_tools_sequence",
                "expert_calls", "pim_call_count", "proactive_pre_verdict_calls",
                "last_check_retest_calls", "first_region_consistency",
                "first_region_bbox", "first_local_bbox",
                "first_text_action_mismatch", "iou_bbox", "iou_mask")},
            "right": {k: x1.get(k) for k in (
                "verdict", "local_pred", "first_tool", "call_tools_sequence",
                "expert_calls", "pim_call_count", "proactive_pre_verdict_calls",
                "last_check_retest_calls", "first_region_consistency",
                "first_region_bbox", "first_local_bbox",
                "first_text_action_mismatch", "iou_bbox", "iou_mask")},
            "left_first_planning_excerpt": x0.get("first_planning_excerpt"),
            "right_first_planning_excerpt": x1.get("first_planning_excerpt"),
            "left_report_excerpt": x0.get("report_excerpt"),
            "right_report_excerpt": x1.get("report_excerpt"),
        })
    return out


def _write_csv(path: Path, rows: List[dict], fields: Optional[List[str]] = None):
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    if fields is None:
        fields = list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _write_json(path: Path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def _collect_records(arm: str, mode: str, base: Path) -> Dict[str, dict]:
    dirs = []
    if mode in ("16", "60"):
        dirs.append(base / f"{arm}_16")
    if mode == "60":
        dirs.append(base / f"{arm}_remaining44")
    records = {}
    for d in dirs:
        part = _load_records_from_dirs([d])
        for sid, rec in part.items():
            rec = dict(rec)
            rec["_exp_dir"] = str(d)
            records[sid] = rec
    return records


def _load_trace_for_record(record: dict) -> dict:
    raw = record.get("trace_path")
    candidates = []
    if raw:
        p = Path(str(raw))
        if not p.is_absolute():
            p = ROOT / p
        candidates.append(p)
        # If trace_path came from another workspace (e.g. the §14.180
        # detached reference worktree), the basename still identifies the
        # copied trace under this record directory.
        if record.get("_exp_dir"):
            if not p.exists():
                candidates.append(Path(record["_exp_dir"]) / str(raw))
            candidates.append(
                Path(record["_exp_dir"]) / "traces" / Path(str(raw)).name)
    for p in candidates:
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))
    exp_dir = Path(record.get("_exp_dir") or "")
    for directory in (exp_dir,):
        if directory.exists():
            hits = sorted((directory / "traces").glob(
                f"*{record.get('sample_id')}*.json"))
            if hits:
                return json.loads(hits[0].read_text(encoding="utf-8"))
    return {}


def extract_prompt_and_hints(arm: str, records: Dict[str, dict],
                             out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    system_prompt = None
    user_request = None
    hints_by_kind: Dict[str, List[dict]] = defaultdict(list)
    hint_seen = Counter()
    for sid, rec in sorted(records.items()):
        trace = _load_trace_for_record(rec)
        meta = trace.get("metadata") or {}
        sp = meta.get("system_prompt")
        if system_prompt is None and isinstance(sp, dict):
            system_prompt = sp.get("text")
        elif system_prompt is None and isinstance(sp, str):
            system_prompt = sp
        conv = trace.get("conversations") or []
        if user_request is None and conv:
            first_user = next((t for t in conv if t.get("from") == "user"), None)
            if first_user:
                user_request = str(first_user.get("value") or "")
        for idx, turn in enumerate(conv):
            if turn.get("from") != "user":
                continue
            val = str(turn.get("value") or "")
            if not val.startswith("[System:"):
                continue
            kind = "system_note"
            if "本会话状态" in val:
                kind = "state_note"
            elif "局部证据复核提示" in val:
                kind = "local_followup_hint"
            elif "深判局部证据提示" in val:
                kind = "deep_local_evidence_hint"
            elif "LAST CHECK" in val:
                kind = "last_check_feedback"
            elif "最终裁决一致性" in val:
                kind = "validation_feedback"
            elif "输出格式错误" in val or "协议要求每轮只有一个动作" in val:
                kind = "format_feedback"
            hint_seen[kind] += 1
            # Retain first two examples per kind for review (traces contain all).
            if len(hints_by_kind[kind]) < 2:
                hints_by_kind[kind].append({
                    "sample_id": sid, "turn": idx, "kind": kind,
                    "text": val,
                })
    if system_prompt:
        (out_dir / f"{arm}_system_prompt.txt").write_text(
            system_prompt, encoding="utf-8")
    if user_request:
        (out_dir / f"{arm}_user_request.txt").write_text(
            user_request, encoding="utf-8")
    _write_json(out_dir / f"{arm}_tool_return_hints.json", {
        "arm": arm,
        "hint_counts": dict(hint_seen),
        "examples": dict(hints_by_kind),
    })
    sp_text = system_prompt or ""
    import hashlib
    return {
        "system_prompt_chars": len(sp_text),
        "system_prompt_sha16": (
            hashlib.sha256(sp_text.encode("utf-8")).hexdigest()[:16]
            if sp_text else None),
        "user_request_chars": len(user_request or ""),
        "user_request_sha16": (
            hashlib.sha256(user_request.encode("utf-8")).hexdigest()[:16]
            if user_request else None),
        "user_request_text": user_request,
        "hint_counts": dict(hint_seen),
    }


def _run_meta_brief(base: Path, arm: str, mode: str) -> dict:
    dirs = []
    if mode in ("16", "60"):
        dirs.append(base / f"{arm}_16")
    if mode == "60":
        dirs.append(base / f"{arm}_remaining44")
    out = []
    for d in dirs:
        p = d / "run_meta.json"
        if not p.exists():
            continue
        try:
            meta = json.loads(p.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        m = {k: meta.get(k) for k in (
            "schema", "runtime", "backend", "mode", "concurrency", "arm",
            "started_at", "finished_at", "wall_elapsed_s",
            "wall_total_including_server_startup_s", "n_records",
            "n_failures", "server_startup_s", "vllm_version",
            "served_model_name", "model_id", "model_revision",
            "enable_prefix_caching", "batch_invariant", "attention_backend",
            "max_model_len", "gpu_memory_utilization", "max_num_seqs",
            "max_num_batched_tokens", "seed", "cache_dir", "probe_cache",
            "server_log_info", "gpu_summary", "server_metrics_after")}
        m["dir"] = str(d)
        out.append(m)
    return {"runs": out}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp-dir", type=Path, default=EXP_DEFAULT)
    ap.add_argument("--reference-dir", type=Path, default=REF_14180_DEFAULT)
    ap.add_argument("--mode", choices=("16", "60", "all"), default="all")
    args = ap.parse_args()
    exp = args.exp_dir.resolve()
    ref = args.reference_dir.resolve()
    out = exp / "analysis"
    out.mkdir(parents=True, exist_ok=True)
    manifests = {
        "16": exp / "manifests/samples_16_original.json",
        "60": exp / "manifests/samples_60_original.json",
    }
    modes = ["16", "60"] if args.mode == "all" else [args.mode]
    for mode in modes:
        mp = manifests[mode]
        if not mp.exists():
            # fall back to main manifests if experiment copy not used
            mp = ROOT / ("sft_data/final_validation_budget_14169_20261222/"
                         f"samples_{mode}.json")
        samples = json.loads(mp.read_text(encoding="utf-8"))["samples"]
        arms = {}
        rows_by_arm = {}
        for arm in ARMS:
            base = ref if arm in ("A0", "A1") else exp
            records = _collect_records(arm, mode, base)
            arms[arm] = records
            rows = []
            for sample in samples:
                sid = str(sample["sample_id"])
                rec = records.get(sid)
                if rec is None:
                    continue
                trace = _load_trace_for_record(rec)
                rows.append(build_row(arm, sample, rec, trace))
            rows_by_arm[arm] = rows
        all_rows = sum((rows_by_arm[arm] for arm in ARMS), [])
        _write_json(out / f"per_image_{mode}.json", all_rows)
        _write_csv(out / f"per_image_{mode}.csv", all_rows)
        summary = {
            "schema": f"deep_state_visual_order_14181_summary_{mode}/1",
            "mode": mode,
            "arms": {},
            "available": {arm: len(arms[arm]) for arm in ARMS},
            "run_meta": {
                arm: _run_meta_brief(
                    ref if arm in ("A0", "A1") else exp, arm, mode)
                for arm in ARMS},
            "changes": {},
            "segments": {},
        }
        if mode == "60":
            summary["historical_reference_60"] = HISTORICAL_REFERENCE_60
        for arm in ARMS:
            summary["arms"][arm] = summarize(
                rows_by_arm[arm], samples, arm)
            records = {sid: rec for sid, rec in arms[arm].items()}
            # keep only records actually present in this manifest
            records = {s["sample_id"]: records[s["sample_id"]]
                       for s in samples if s["sample_id"] in records}
            summary["arms"][arm]["prompt"] = extract_prompt_and_hints(
                arm, records, out / "prompts")
        if all(len(arms[arm]) == len(samples) for arm in ARMS):
            for left, right in (("A0", "A2"), ("A1", "A2")):
                if len(arms[left]) != len(samples):
                    continue
                changes = change_rows(rows_by_arm[left], rows_by_arm[right])
                key = f"{left}_to_{right}"
                summary["changes"][key] = {
                    "changed_samples_n": len(changes),
                    "overall_good_n": sum(1 for c in changes if c.get("overall_good")),
                    "overall_bad_n": sum(1 for c in changes if c.get("overall_bad")),
                    "local_good_n": sum(1 for c in changes if c.get("local_good")),
                    "local_bad_n": sum(1 for c in changes if c.get("local_bad")),
                    "new_real_fp_n": sum(1 for c in changes if c.get("new_real_fp")),
                    "fixed_real_fp_n": sum(1 for c in changes if c.get("fixed_real_fp")),
                    "new_local_fp_n": sum(1 for c in changes if c.get("new_local_fp")),
                    "fixed_local_fp_n": sum(1 for c in changes if c.get("fixed_local_fp")),
                    "new_local_abstain_n": sum(
                        1 for c in changes if c.get("new_local_abstain")),
                    "fixed_local_abstain_n": sum(
                        1 for c in changes if c.get("fixed_local_abstain")),
                }
                _write_json(out / f"changed_{key}_{mode}.json", changes)
                _write_csv(out / f"changed_{key}_{mode}.csv", [
                    {"sample_id": c["sample_id"],
                     "dataset": c.get("dataset"),
                     "label": c.get("label"),
                     "truth_local": c.get("truth_local"),
                     "overall_good": c.get("overall_good"),
                     "overall_bad": c.get("overall_bad"),
                     "local_good": c.get("local_good"),
                     "local_bad": c.get("local_bad"),
                     "new_real_fp": c.get("new_real_fp"),
                     "fixed_real_fp": c.get("fixed_real_fp"),
                     "new_local_fp": c.get("new_local_fp"),
                     "fixed_local_fp": c.get("fixed_local_fp"),
                     "new_local_abstain": c.get("new_local_abstain"),
                     "fixed_local_abstain": c.get("fixed_local_abstain"),
                     "diffs": json.dumps(c.get("diffs"), ensure_ascii=False)}
                    for c in changes])
        # 16 vs remaining44 segments (reuse original 16 subset)
        s16_path = exp / "manifests/samples_16_original.json"
        s16_ids = set()
        if s16_path.exists():
            s16_ids = {str(x["sample_id"]) for x in json.loads(
                s16_path.read_text(encoding="utf-8"))["samples"]}
        if mode == "60" and s16_ids:
            seg_samples = {
                "16": [s for s in samples if str(s["sample_id"]) in s16_ids],
                "remaining44": [
                    s for s in samples if str(s["sample_id"]) not in s16_ids],
            }
            for arm in ARMS:
                summary["segments"][arm] = {}
                for seg_name, seg_s in seg_samples.items():
                    seg_rows = [
                        x for x in rows_by_arm[arm]
                        if x["sample_id"] in {
                            str(s["sample_id"]) for s in seg_s}]
                    if seg_rows:
                        summary["segments"][arm][seg_name] = summarize(
                            seg_rows, seg_s, arm)
        group_analysis = build_group_analysis(rows_by_arm, samples, mode)
        _write_json(out / f"group_analysis_{mode}.json", group_analysis)
        summary["group_analysis"] = group_analysis
        # Per-dataset summary (quality + cost; 16/remaining44/60 in segments)
        dataset_names = sorted({str(s.get("dataset")) for s in samples})
        summary["datasets"] = {}
        for arm in ARMS:
            summary["datasets"][arm] = {}
            for ds_name in dataset_names:
                ds_samples = [
                    s for s in samples if str(s.get("dataset")) == ds_name]
                ds_ids = {str(s["sample_id"]) for s in ds_samples}
                ds_rows = [
                    x for x in rows_by_arm[arm]
                    if x["sample_id"] in ds_ids]
                if ds_rows:
                    ds_full = summarize(ds_rows, ds_samples, arm)
                    summary["datasets"][arm][ds_name] = {
                        "n": ds_full["n"],
                        "quality": ds_full["quality"],
                        "cost": ds_full["cost"],
                    }
        # PIM call details
        pim_rows = []
        for arm in ARMS:
            for x in rows_by_arm[arm]:
                if x["pim_called"]:
                    pim_rows.append({
                        "arm": arm, "sample_id": x["sample_id"],
                        "label": x["label"], "truth_local": x["truth_local"],
                        "verdict": x["verdict"],
                        "local_pred": x["local_pred"],
                        "pim_call_count": x["pim_call_count"],
                        "pim_first": x["pim_first"],
                        "pim_proactive_calls": x["pim_proactive_calls"],
                        "pim_last_check_calls": x["pim_last_check_calls"],
                        "pim_before_first_verdict": x["pim_before_first_verdict"],
                        "pim_pre_call_concrete_doubt": x["pim_pre_call_concrete_doubt"],
                        "pim_pre_call_reason": x["pim_pre_call_reason"],
                        "pim_after_strong_trufor": x["pim_after_strong_trufor"],
                        "pim_new_candidate_count": x["pim_new_candidate_count"],
                        "pim_same_region_support_count": x["pim_same_region_support_count"],
                        "pim_negative_evidence": x["pim_negative_evidence"],
                        "pim_final_referenced": x["pim_final_referenced"],
                        "pim_local_changed": x["pim_local_changed"],
                        "pim_new_fp": x["pim_new_fp"],
                        "pim_downgrade": x["pim_downgrade"],
                    })
        _write_json(out / f"pim_calls_{mode}.json", pim_rows)
        _write_json(out / f"summary_{mode}.json", summary)
        print(json.dumps({
            "mode": mode,
            "available": summary["available"],
            **{arm: {
                "quality": summary["arms"].get(arm, {}).get("quality"),
                "first_visual": summary["arms"].get(arm, {}).get("first_visual"),
                "state_note_consistency": summary["arms"].get(arm, {}).get(
                    "state_note_consistency"),
                "cross_round": summary["arms"].get(arm, {}).get(
                    "cross_round"),
                "evidence_adoption": summary["arms"].get(arm, {}).get(
                    "evidence_adoption"),
            } for arm in ARMS},
            "changes": summary["changes"],
        }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
