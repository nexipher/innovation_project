#!/usr/bin/env python3
"""§14.151 local-evidence adoption/fusion analysis (16-image A/B/C/D).

A = §14.141 formal main baseline (reused baseline_16.json)
B = §14.147 dual-target historical records (reused)
C = §14.150 first-call/stopping/action-consistency records (reused)
D = §14.151 local-evidence adoption/fusion records (new pilot3 + rest13)

Read-only over existing model runs.  Produces combined D records, prompt
before/after originals + tokens + actual evidence-pack/hint examples, unified
five-category text-vs-action audit for B/C/D, per-image four-arm table/CSV/JSON,
candidate-level adoption/fusion metrics, focus cases with raw MLLM outputs,
summary.json and report.md.
"""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _load_module(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


# Reuse the §14.147 helper layer and the §14.150 per-row augmentation, whose
# text-action wrapper now delegates to the §14.151 unified offline audit.
old = _load_module("analyze_deep_dual_14147", "scripts/analyze_deep_dual_14147.py")
base = old.base
s150 = _load_module("analyze_deep_dual_14150", "scripts/analyze_deep_dual_14150.py")
_AUDIT = _load_module("text_action_audit_14151", "scripts/text_action_audit_14151.py")

A_BASELINE = ROOT / "sft_data/deep_phased_investigation_14146_20261218/baseline_16.json"
A_REPLAY_PATH = (ROOT / "sft_data/investigation_state_14145_20261218/"
                 "analysis/per_sample_14141.json")
B_DIR = ROOT / "sft_data/deep_dual_investigation_14147_20261218"
C_DIR = ROOT / "sft_data/deep_dual_investigation_14150_20261219"
D_DIR = ROOT / "sft_data/deep_dual_investigation_14151_20261219"
D_RUN_DIRS = [D_DIR / "runs" / "pilot3", D_DIR / "runs" / "rest13"]
OUT = D_DIR / "analysis"
SAMPLES_PATH = D_DIR / "samples_16.json"
NECESSITY_PATH = (ROOT / "sft_data/offline_analysis_14148_20261218/"
                  "analysis/pim_necessity.json")
FIRSTCALL_PATH = (ROOT / "sft_data/offline_analysis_14148_20261218/"
                  "analysis/first_call_analysis.json")
CONTRIB_PATH = (ROOT / "sft_data/offline_analysis_14148_20261218/"
                "analysis/pim_contribution.json")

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
    "eb_gen_024_cat__edited",
    "eb_gen_026_bird__edited",
    "eb_gen_026_bird__original",
    "genimage__SD15__836_sdv5_00039__q95",
    "autosplice__51724__authentic",
    "autosplice__51724__edited",
    "mnw__Real__DIV2K_valid_HR__0824__q95",
    "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95",
    "columbia__canonxt_kodakdcs330_sub_19__edited",
    "autosplice__55762__edited",
    "eb_gen_110_gecko__edited",
    "mnw__Real__DIV2K_valid_HR__0858__q95",
]
FOCUS_REASONS = {
    "autosplice__44747__edited": "TruFor 强候选+高可靠且 PIM 同区强响应，是否采纳并保留定位",
    "autosplice__67476__edited": "TruFor 响应高但可靠性不足 + PIM 更完整/更准确候选，是否融合采纳",
    "eb_gen_024_cat__edited": "PIM 独立候选+请求区域低响应，是否误判为否定 TruFor，是否排除水印候选",
    "eb_gen_026_bird__edited": "双专家同区高响应与水印候选区分，是否避免仅凭自然/水印否决",
    "eb_gen_026_bird__original": "未编辑图：水印候选与 PIM 独立弱候选是否被采纳导致局部 FP",
    "genimage__SD15__836_sdv5_00039__q95": "强 TruFor 候选：无可见编辑痕迹是否仍被否决/或误报",
    "autosplice__51724__authentic": "明确局部疑点首调/复核与 PIM 响应证据关系",
    "autosplice__51724__edited": "文字-动作一致性（历史“无需调用 PIM”却调用）与局部证据采纳",
    "mnw__Real__DIV2K_valid_HR__0824__q95": "局部证据弱/无强候选时是否保持 Not tampered，planning 动作一致性",
    "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95": "3aac：低 PROBE + 中等局部候选是否避免误报，finish 文字未完成审计",
    "columbia__canonxt_kodakdcs330_sub_19__edited": "单局部专家强证据 + 低 PROBE 是否采纳为 Fake/Tampered",
    "autosplice__55762__edited": "首调 TruFor 含整图 bbox + PIM 更准确定位与采纳",
    "eb_gen_110_gecko__edited": "TruFor 中等候选 + PIM 响应区域外峰值/定位关系",
    "mnw__Real__DIV2K_valid_HR__0858__q95": "低异常真图：无强候选/弱候选是否保持 Not tampered",
}
TOOLS = ("probe", "trufor", "pim")
TOOL_ALT = {"probe": r"(?:probe|PROBE)", "trufor": r"(?:trufor|TruFor|TRUFOR)",
            "pim": r"(?:pim|PIM)"}

_CONFLICT_WORD_RE = re.compile(
    r"(矛盾|冲突|相悖|不一致|相反|contradict|conflict|inconsistent|tension)", re.I)
_NEG_CONFLICT_PREFIX_RE = re.compile(
    r"(?:不|无|没有|没|并非|并不是|不是|并不|不存在|不能|不应|无关|"
    r"not\s+|no\s+|never\s+|without\s+)\s*$", re.I)
_NATURAL_RE = re.compile(
    r"(画面自然|看起来自然|整体自然|视觉(?:上)?自然|自然过渡|自然纹理|纹理自然|"
    r"未见明显.{0,10}(?:异常|编辑痕迹)|无明显.{0,10}(?:异常|编辑痕迹)|"
    r"没有明显.{0,10}(?:异常|编辑痕迹)|无明显.{0,12}(?:添加|删除|替换|编辑|篡改)"
    r"(?:的)?痕迹|无可见.{0,10}(?:编辑|痕迹|异常)|缺乏明显接缝|未见明显接缝|"
    r"没有明显接缝|无明显可见|无可见编辑|"
    r"无法(?:确定|描述|看出|辨认)|看不出|难以(?:看出|判断)|"
    r"没有足够(?:的)?视觉(?:证据|痕迹)|looks?\s+natural|no\s+obvious|"
    r"no\s+visible|natural\s+texture|no\s+visible\s+(?:edit|trace|seam))", re.I)
_CONCRETE_EXCLUSION_RE = re.compile(
    r"(?:水印|watermark|logo|时间戳|timestamp|边框|border|文字|text|倒影|反射|"
    r"reflection|自然阴影|自然边缘|物体边缘|object\s+edge|轮廓|outline)"
    r"[^。；;\n]{0,60}(?:解释|导致|位于|属于|对应|排除|可解释|覆盖|重合|恰为|"
    r"正好|吻合|exactly|located|matches?|explains?|caused?)"
    r"|(?:水印|watermark|logo|文字|text)[^。；;\n]{0,30}"
    r"(?:是|作为|属于|为)[^。；;\n]{0,24}(?:标识|标志|工具|生成器|AI\s*生成|"
    r"而非|不是|并非|not)[^。；;\n]{0,24}(?:编辑|证据|edit|evidence)?"
    r"|(?:水印|watermark|logo|文字|text)[^。；;\n]{0,30}"
    r"(?:不是|并非|而非|not)[^。；;\n]{0,16}(?:局部)?(?:编辑)?(?:的证据|证据|"
    r"局部编辑|edit|evidence)"
    r"|(?:位于|属于|为该|是|处于|恰为|正好是)"
    r"[^，。；;！？!?\n]{0,12}"
    r"(?:水印|watermark|logo|时间戳|timestamp|文字|text|倒影|反射|边框)"
    r"|(?:shows?|contains?|displays?|has|存在|可见|显示|呈现|出现)"
    r"[^，。；;！？!?\n]{0,24}"
    r"(?:水印|watermark|logo|时间戳|timestamp|文字|text|倒影|反射|边框)", re.I)
_NEG_EXCLUSION_PREFIX_RE = re.compile(
    r"(?:无|没有|未见|未发现|不存在|缺乏|无法|不能|并非|不是|排除|"
    r"no\s+|not\s+|without\s+|no\s+visible\s+|without\s+any\s+)"
    r"[^。；;\n]{0,20}$", re.I)
_SEGMENT_SPLIT_RE = re.compile(r"(?<=[。！？!?；;\n])|(?<=\.)\s+")


def _segments(text: str) -> List[str]:
    t = (text or "").replace("\\n", "\n").replace('\\"', '"')
    return [s.strip() for s in _SEGMENT_SPLIT_RE.split(t) if s.strip()]


def _positive_conflict_words(sentence: str) -> List[str]:
    out = []
    for m in _CONFLICT_WORD_RE.finditer(sentence or ""):
        before = (sentence or "")[max(0, m.start() - 16):m.start()]
        if _NEG_CONFLICT_PREFIX_RE.search(before) or re.search(
                r"(?:不|无|没有|没|并非|并不|不存在|不能|不应|"
                r"not|no|never|without)\s*$", before, re.I):
            continue
        out.append(m.group(0))
    return out


def _has_positive_concrete_exclusion(text: str) -> bool:
    t = text or ""
    for m in _CONCRETE_EXCLUSION_RE.finditer(t):
        before = t[max(0, m.start() - 28):m.start()]
        if _NEG_EXCLUSION_PREFIX_RE.search(before):
            continue
        if re.search(r"(?:无|没有|未见|未发现|不存在|缺乏|不能|无法|并非|不是)"
                     r"[^。；;\n]{0,24}$", before):
            continue
        return True
    return False


def _sentence_hits(text: str, pattern: re.Pattern) -> List[str]:
    return [s for s in _segments(text) if pattern.search(s)]


def _mask_iou_bbox(a, b) -> Optional[float]:
    try:
        return round(float(base.bbox_iou(a, b)), 4)
    except Exception:
        return None


def _raster_iou(bbox, mask_path: Optional[str]) -> Optional[float]:
    if not bbox or not mask_path:
        return None
    try:
        return round(float(base.raster_bbox_iou(bbox, mask_path)), 4)
    except Exception:
        return None


def _bbox_area(bbox) -> float:
    try:
        y0, x0, y1, x1 = [float(v) for v in bbox]
        return max(0.0, y1 - y0) * max(0.0, x1 - x0)
    except Exception:
        return 0.0


def _final_output_text(trace: dict, trs: List[dict], row: dict) -> str:
    raw_turns = old._raw_turns_with_actions(trace, trs)
    formals = [t for t in raw_turns
               if t.get("action_type") in ("formal_verdict", "verdict")]
    if formals:
        return formals[-1].get("raw_output") or ""
    return "\n".join(str(row.get(k) or "") for k in
                     ("verdict_validation_final_output", "report", "reasoning",
                      "synthesis"))


def _clean_output_text(raw: str, rec: Optional[dict] = None) -> str:
    """Extract human-readable reasoning/report from a raw verdict output."""
    text = raw or ""
    parts: List[str] = []
    for m in re.finditer(r"<reasoning>(.*?)</reasoning>", text, re.S):
        if m.group(1).strip():
            parts.append(m.group(1).strip())
    verdict_blocks = [m.group(1).strip() for m in
                      re.finditer(r"<verdict>(.*?)</verdict>", text, re.S)]
    if not verdict_blocks:
        stripped = text.strip()
        if stripped.startswith("{"):
            verdict_blocks = [stripped]
    for body in verdict_blocks:
        try:
            obj = json.loads(body)
        except Exception:
            if body and body not in parts:
                parts.append(body)
            continue
        if isinstance(obj, dict):
            for k in ("reasoning", "report", "synthesis"):
                v = obj.get(k)
                if isinstance(v, str) and v.strip() and v.strip() not in parts:
                    parts.append(v.strip())
    if parts:
        return "\n".join(parts)
    # Fallback: record fields when raw contains no parseable blocks.
    if rec:
        for k in ("report", "reasoning", "synthesis"):
            v = rec.get(k)
            if isinstance(v, str) and v.strip():
                parts.append(v.strip())
    return text or "\n".join(parts)


def _final_regions_from_record(rec: dict) -> List[dict]:
    regs = rec.get("suspicious_regions")
    if isinstance(regs, list):
        return [r for r in regs if isinstance(r, dict)]
    fv = rec.get("final_verdict")
    if isinstance(fv, dict) and isinstance(fv.get("suspicious_regions"), list):
        return [r for r in fv["suspicious_regions"] if isinstance(r, dict)]
    return []


def _candidate_cited_by_final_bbox(c: dict, final_regions: List[dict]) -> bool:
    cid = c.get("candidate_id")
    cbbox = c.get("bbox_normalized_1000")
    for reg in final_regions or []:
        if not isinstance(reg, dict):
            continue
        if cid not in (None, "") and str(reg.get("candidate_id")) == str(cid):
            return True
        rb = reg.get("bbox")
        if isinstance(cbbox, list) and isinstance(rb, list) and len(cbbox) == 4 \
                and len(rb) == 4:
            try:
                if float(base.bbox_iou(rb, cbbox)) >= 0.5:
                    return True
            except Exception:
                pass
    return False


def _candidate_excluded_by_structure(c: dict, clean_text: str) -> bool:
    """True when final text explicitly explains/excludes this candidate with
    a visible structure (e.g. Imagen watermark), not merely mentions it."""
    text = clean_text or ""
    seg_text = " ".join(
        x for x in (c.get("discussion_segments_raw") or [])
        if isinstance(x, str))
    joined = (text + " " + seg_text).strip()
    if not _has_positive_concrete_exclusion(joined):
        return False
    cid = c.get("candidate_id")
    if cid and re.search(rf"(?<![A-Za-z0-9]){re.escape(str(cid))}(?![A-Za-z0-9])",
                         joined):
        return True
    # Or the candidate bbox itself is quoted near an exclusion statement.
    bbox = c.get("bbox_normalized_1000")
    if isinstance(bbox, list) and len(bbox) == 4:
        pat = (r"\[\s*" + r"\s*,\s*".join(str(int(v)) for v in bbox) +
               r"\s*\]")
        if re.search(pat, joined):
            return True
    # Or the candidate's discussion segment itself contains the exclusion.
    if seg_text and _has_positive_concrete_exclusion(seg_text):
        return True
    return False


def _classify_strong_rejection(c: dict, final_text: str) -> str:
    """Offline classification of why a strong TruFor candidate was not adopted.

    Returns:
      adopted
      concrete_same_region_counterevidence
      natural_or_no_visible_trace_only
      other_or_unclear
    """
    if c.get("adopted_refined_15151") or (
            c.get("adopted_refined_15151") is None and c.get("adopted_as_tampered")):
        return "adopted"
    seg_text = " ".join(x for x in (c.get("discussion_segments_raw") or [])
                        if isinstance(x, str))
    if not seg_text and not c.get("referenced_in_final_text"):
        return "other_or_unclear"
    text = (seg_text + " " + (final_text or "")).strip()
    neg_concrete = re.search(
        r"(无|没有|未见|未发现|不存在|缺乏|不能|无法|并未)"
        r"[^。；;\n]{0,16}(?:具体)?(?:可见)?"
        r"(?:结构|水印|logo|文字|自然边缘|自然阴影|反射|解释)", text, re.I)
    if _has_positive_concrete_exclusion(text) or (
            c.get("existing_specific_exclusion_rule_hit")
            and not neg_concrete
            and not _NATURAL_RE.search(seg_text or final_text or "")):
        return "concrete_same_region_counterevidence"
    if _NATURAL_RE.search(seg_text) or _NATURAL_RE.search(final_text or "") or \
            (c.get("generic_visual_terms_found_heuristic") or []):
        return "natural_or_no_visible_trace_only"
    return "other_or_unclear"


def _pim_nonconfirmation_details(rec: dict, trace: dict, row: dict,
                                 strong_trufor_not_adopted: List[dict],
                                 final_text: str) -> List[dict]:
    out = []
    if not strong_trufor_not_adopted:
        return out
    chain = trace.get("evidence_chain") or []
    pim_tokens = [t for t in chain
                  if (t.get("call_id") or t.get("source")) in ("pim", "pim_expert")
                  or t.get("source") == "pim_expert"]
    if not pim_tokens:
        return out
    pim_tok = pim_tokens[-1]
    prc = pim_tok.get("pim_region_check") or rec.get("pim_region_check") or {}
    prior = prc.get("prior_candidate_regions") or []
    requested = prc.get("requested_region")
    # PIM own candidate record sources in final audit.
    pim_cids = {
        t.get("candidate_id") for tok in chain
        if (tok.get("call_id") == "pim" or
            tok.get("source") == "pim_expert")
        for t in (tok.get("candidate_regions") or [])
        if "pim" in (t.get("sources") or [])
    }
    audit = trace.get("metadata", {}).get("candidate_adoption_audit") or {}
    audit_cands = {c.get("candidate_id"): c for c in
                   (audit.get("candidates") or [])}
    pim_has_candidates = bool(pim_cids)
    sentences = [s for s in _segments(final_text) if "pim" in s.lower()]
    pim_negative = [s for s in sentences if re.search(
        r"(未|没有|无|不能|不支持|缺少|低|无法|不构成|并非|未提供|"
        r"not|no|without|fail|low).{0,24}(pim|佐证|确认|支持|响应)|"
        r"(pim).{0,24}(未|没有|无|不能|不支持|缺少|低|无法|未确认|未复现|"
        r"不足|不提供|不构成|not|no|without)", s, re.I)]
    for c in strong_trufor_not_adopted:
        cid = c.get("candidate_id")
        cbbox = c.get("bbox_normalized_1000")
        pim_support_prior = None
        for pr in prior:
            if pr.get("candidate_id") == cid or (
                    pr.get("bbox") and _mask_iou_bbox(pr.get("bbox"), cbbox) or 0) > 0.1:
                pim_support_prior = pr
                break
        if not pim_support_prior and isinstance(requested, dict):
            if requested.get("candidate_id") == cid or (
                    requested.get("bbox") and _mask_iou_bbox(
                        requested.get("bbox"), cbbox) or 0) > 0.1:
                pim_support_prior = requested
        same_support = None
        if pim_support_prior is not None:
            same_support = bool(pim_support_prior.get("same_region_support"))
        elif pim_has_candidates:
            # Check if any PIM candidate overlaps this strong TruFor candidate.
            overlaps = False
            for pcid in pim_cids:
                pc = audit_cands.get(pcid) or {}
                if pc.get("bbox_normalized_1000"):
                    iou = _mask_iou_bbox(
                        pc.get("bbox_normalized_1000"), cbbox) or 0
                    if iou > 0.1:
                        overlaps = True
                        break
            same_support = overlaps
        else:
            same_support = False
        # A strong TruFor candidate plus PIM measured but no same-region support
        # and final local not Tampered is a candidate for PIM-nonconfirmation
        # downgrade; include raw snippets for offline/manual confirmation.
        if same_support is False:
            out.append({
                "sample_id": rec.get("sample_id"),
                "candidate_id": cid,
                "final_local": c.get("final_local_manipulation"),
                "final_verdict": c.get("final_overall_verdict"),
                "pim_requested_region": requested,
                "pim_prior_candidate_region": pim_support_prior,
                "pim_has_candidates": pim_has_candidates,
                "pim_negative_mentions": pim_negative[:3],
                "outcome_class": c.get("outcome_class"),
                "discussion_segments": (c.get("discussion_segments_raw") or [])[:4],
                "final_text_excerpt": final_text[:1200],
            })
    return out


def _pim_candidate_events(rec: dict, trace: dict, row: dict, sample: dict,
                          audit_cands: List[dict], final_text: str) -> List[dict]:
    chain = trace.get("evidence_chain") or []
    introduced_by: Dict[str, str] = {}
    raw_cand: Dict[str, dict] = {}
    for tok in chain:
        call_id = tok.get("call_id") or (
            "pim" if tok.get("source") == "pim_expert" else
            "trufor" if tok.get("source") == "trufor_expert" else None)
        for c in tok.get("candidate_regions") or []:
            if not isinstance(c, dict):
                continue
            cid = c.get("candidate_id")
            if cid is None:
                continue
            if cid not in introduced_by and call_id:
                introduced_by[cid] = call_id
            raw_cand[cid] = c
    mask_path = sample.get("mask_path")
    events = []
    for ac in audit_cands:
        cid = ac.get("candidate_id")
        raw = raw_cand.get(cid) or {}
        ps = raw.get("per_source") if isinstance(raw.get("per_source"), dict) else {}
        sources = list(ac.get("expert_sources") or [])
        pim_ps = ps.get("pim") if isinstance(ps.get("pim"), dict) else {}
        tf_ps = ps.get("trufor") if isinstance(ps.get("trufor"), dict) else {}
        pim_bbox = pim_ps.get("bbox_normalized_1000")
        tf_bbox = tf_ps.get("bbox_normalized_1000")
        if not ("pim" in sources or pim_bbox):
            continue
        pim_only = ("pim" in sources and "trufor" not in sources) or (
            bool(pim_bbox) and not tf_bbox)
        between_iou = _mask_iou_bbox(pim_bbox, tf_bbox) if (pim_bbox and tf_bbox) else None
        area_ratio = None
        if pim_bbox and tf_bbox and _bbox_area(tf_bbox) > 0:
            area_ratio = round(_bbox_area(pim_bbox) / _bbox_area(tf_bbox), 3)
        notable = bool(
            pim_only or introduced_by.get(cid) == "pim" or
            (between_iou is not None and (
                between_iou < 0.85 or (area_ratio is not None and
                                       (area_ratio < 0.8 or area_ratio > 1.25)))))
        if not notable:
            continue
        pim_resp = ac.get("pim_region_response")
        tf_resp = ac.get("trufor_region_response")
        pim_gt_iou = _raster_iou(pim_bbox or ac.get("bbox_normalized_1000"), mask_path)
        tf_gt_iou = _raster_iou(tf_bbox, mask_path)
        improved = bool(
            pim_gt_iou is not None and tf_gt_iou is not None and
            pim_gt_iou > tf_gt_iou + 0.05)
        adopted = bool(ac.get("adopted_refined_15151",
                              ac.get("adopted_as_tampered")))
        events.append({
            "sample_id": rec.get("sample_id"),
            "candidate_id": cid,
            "introduced_by": introduced_by.get(cid),
            "expert_sources": sources,
            "pim_only": pim_only,
            "bbox_final_normalized_1000": ac.get("bbox_normalized_1000"),
            "pim_bbox_normalized_1000": pim_bbox,
            "trufor_bbox_normalized_1000": tf_bbox,
            "pim_trufor_bbox_iou": between_iou,
            "pim_to_trufor_area_ratio": area_ratio,
            "pim_response": pim_resp,
            "trufor_response": tf_resp,
            "trufor_reliability": ac.get("trufor_region_reliability"),
            "is_strong_candidate": ac.get("is_strong_candidate"),
            "final_overall_verdict": ac.get("final_overall_verdict"),
            "final_local_manipulation": ac.get("final_local_manipulation"),
            "adopted_as_tampered": adopted,
            "controller_audit_adopted_as_tampered": ac.get(
                "adopted_as_tampered"),
            "excluded_by_visible_structure": ac.get(
                "excluded_by_visible_structure_15151"),
            "cited_in_final_suspicious_regions": ac.get(
                "cited_in_final_suspicious_regions"),
            "referenced_in_final_text": ac.get("referenced_in_final_text"),
            "pim_bbox_gt_mask_iou": pim_gt_iou,
            "trufor_bbox_gt_mask_iou": tf_gt_iou,
            "localization_improved_vs_trufor": improved,
            "outcome_class": ac.get("outcome_class"),
            "discussion_segments": (ac.get("discussion_segments_raw") or [])[:3],
        })
    return events


def _misreference_checks(rec: dict, trace: dict, row: dict,
                         final_text: str, audit_cands: List[dict]) -> dict:
    """Offline suspects for figure-level/outside-region/multi-region misreference."""
    suspects = []
    chain = trace.get("evidence_chain") or []
    pim_tokens = [t for t in chain if (t.get("call_id") == "pim" or
                                      t.get("source") == "pim_expert")]
    for tok in pim_tokens:
        prc = tok.get("pim_region_check") or rec.get("pim_region_check") or {}
        req = prc.get("requested_region")
        actual = prc.get("actual_high_response") or {}
        if isinstance(req, dict) and req.get("same_region_support") is False and \
                isinstance(req.get("mean_response"), (int, float)) and \
                req["mean_response"] < 0.2 and (
                    actual.get("has_high_response") or
                    prc.get("independent_candidates")):
            for sent in _segments(final_text):
                if "pim" not in sent.lower():
                    continue
                neg = re.search(
                    r"(未|没有|无|不能|不支持|不构成|缺少|缺乏|并非|"
                    r"not|no|cannot|without)[^。；;\n]{0,24}"
                    r"(支持|佐证|确认|印证|同区|重叠|重合|响应高|高响应|强响应|"
                    r"peak|confirm|overlap)", sent, re.I)
                positive = re.search(
                    r"(?<!不)(?<!未)(?<!没)(?:峰值|peak|高响应|响应高|强响应|"
                    r"支持|佐证|确认|一致|印证|high|support|confirm)", sent, re.I)
                # High-confidence misreference only: the sentence explicitly
                # attributes positive PIM support to the requested region (or
                # requested candidate) even though structured pim_region_check
                # says that region has no same-region support / low mean.
                req_tokens = ["请求区域", "requested", "该请求", "请求框",
                              "requested region"]
                req_cid = req.get("candidate_id")
                mentions_req = any(tok in sent.lower() for tok in req_tokens) or (
                    req_cid and re.search(rf"\b{re.escape(str(req_cid))}\b",
                                          sent))
                claim = re.search(
                    r"(请求区域|requested|该请求|请求框).{0,32}"
                    r"(支持|佐证|确认|印证|高响应|峰值|peak|响应高|强响应|"
                    r"support|confirm|high)"
                    r"|(?:支持|佐证|确认|印证|高响应|峰值|peak|support|confirm)"
                    r".{0,24}(请求区域|requested|该请求|请求框)", sent, re.I)
                qualified = re.search(
                    r"(区域外|独立候选|平均响应.{0,8}(?:低|0\.)|未确认|"
                    r"没有.{0,6}同区|不支持|outside|low\b|不能|未在|"
                    r"不重叠|无重叠|不重合|未重合|不影响|不能将|不作为|"
                    r"不列为)", sent, re.I)
                if positive and mentions_req and claim and not neg and not qualified:
                    suspects.append({
                        "kind": "pim_requested_low_but_cited_positive",
                        "sentence": sent[:500],
                        "requested_mean": req.get("mean_response"),
                        "requested_peak": req.get("peak_response"),
                        "actual_high_bbox": actual.get("bbox_normalized_1000"),
                        "actual_high_peak": actual.get("peak_response"),
                        "independent_candidates": prc.get("independent_candidates"),
                    })
    # TruFor image-level score cited as regional response support.
    tf_tokens = [t for t in chain if t.get("call_id") == "trufor" or
                 t.get("source") == "trufor_expert"]
    for tok in tf_tokens:
        raw_score = tok.get("raw_metric")
        cands = tok.get("candidate_regions") or []
        means = [c.get("mean_response") for c in cands
                 if isinstance(c.get("mean_response"), (int, float))]
        if not isinstance(raw_score, (int, float)) or not means:
            continue
        max_mean = max(means)
        for sent in _segments(final_text):
            if "trufor" not in sent.lower():
                continue
            if re.search(
                    r"(?:图级|整图|global|image[- ]level)[^。；;\n]{0,12}"
                    r"(?:异常)?(?:分数|评分|score)", sent, re.I) and (
                re.search(r"(?:等于|即|就是|等同于|当作|视为|作为|equiv|same as)"
                          r"[^。；;\n]{0,16}(?:区域响应|候选响应|region response|"
                          r"candidate response)", sent, re.I) or
                re.search(r"(?:区域响应|候选响应|region response|candidate response)"
                          r"[^。；;\n]{0,16}(?:等于|即|就是|等同于|来自|取自|"
                          r"same as)", sent, re.I) or
                re.search(r"(?:图级|整图|global|image[- ]level)[^。；;\n]{0,12}"
                          r"(?:分数|评分|score)[^。；;\n]{0,30}"
                          r"(?:支持局部|证明局部|表明局部|support(?:s)? local|"
                          r"proves? local)", sent, re.I)):
                suspects.append({
                    "kind": "trufor_image_level_as_region_response",
                    "sentence": sent[:500],
                    "raw_image_score": raw_score,
                    "max_candidate_mean_response": max_mean,
                })
            # Unlabeled use of the raw image-level score as a local/region
            # response (e.g. "TruFor 返回 0.5006（接近阈值）" while its
            # candidate region responses are 0.76-0.80).
            sent_labeled = re.search(
                r"(?:图级|整图|global|image[- ]level)", sent, re.I)
            nums = [float(x) for x in re.findall(
                r"(?<![\d.])(0\.\d+)(?![\d])", sent)]
            tf_positions = [m.start() for m in re.finditer(
                r"trufor", sent, re.I)]
            num_positions = [(m.start(), float(m.group(1))) for m in re.finditer(
                r"(?<![\d.])(0\.\d+)(?![\d])", sent)]
            cites_raw = any(
                abs(n - float(raw_score)) < 0.003 and
                any(abs(pos - npos) <= 30 for pos in tf_positions)
                for npos, n in num_positions)
            cites_cmean = any(
                abs(n - float(m)) < 0.003 for n in nums for m in means)
            if not sent_labeled and cites_raw and not cites_cmean and \
                    abs(float(raw_score) - max_mean) > 0.05 and \
                    re.search(r"(响应|候选|接近阈值|局部|region|candidate|response)",
                              sent, re.I):
                suspects.append({
                    "kind": "trufor_image_level_cited_as_region_response",
                    "sentence": sent[:500],
                    "raw_image_score": raw_score,
                    "candidate_mean_responses": means,
                })
    # PIM map peak cited as a candidate/region mean response (without labeling
    # it as peak), or requested/outside peak transferred to a region response.
    pim_tokens = [t for t in chain if (t.get("call_id") == "pim" or
                                      t.get("source") == "pim_expert")]
    for tok in pim_tokens:
        prc = tok.get("pim_region_check") or rec.get("pim_region_check") or {}
        req = prc.get("requested_region") or {}
        act = prc.get("actual_high_response") or {}
        peaks = [x for x in (req.get("peak_response"),
                             act.get("peak_response"))
                 if isinstance(x, (int, float))]
        pim_means = []
        for c in tok.get("candidate_regions") or []:
            ps = (c.get("per_source") or {}).get("pim") or {}
            if isinstance(ps.get("mean_response"), (int, float)):
                pim_means.append(ps.get("mean_response"))
            elif "pim" in (c.get("sources") or []) and isinstance(
                    c.get("mean_response"), (int, float)):
                pim_means.append(c.get("mean_response"))
        if not peaks:
            continue
        for sent in _segments(final_text):
            if "pim" not in sent.lower():
                continue
            if re.search(r"(峰值|peak)", sent, re.I):
                continue
            nums = [float(x) for x in re.findall(
                r"(?<![\d.])(0\.\d+)(?![\d])", sent)]
            if not pim_means:
                continue
            cites_peak = any(abs(n - float(p)) < 0.002 for n in nums
                             for p in peaks)
            cites_pmean = any(abs(n - float(m)) < 0.002 for n in nums
                              for m in pim_means)
            if cites_peak and not cites_pmean and re.search(
                    r"(区域响应|响应|高响应|response)", sent, re.I):
                suspects.append({
                    "kind": "pim_peak_cited_as_region_response",
                    "sentence": sent[:500],
                    "pim_peak_values": peaks,
                    "pim_candidate_mean_responses": pim_means,
                })
    # Different-region expert responses described as same-region mutual support.
    dual_cands = [c for c in audit_cands
                  if c.get("two_local_experts_same_region_support")]
    if not dual_cands:
        # Look for sentences that merge PIM and TruFor same-region support when
        # no merged dual same-region candidate exists.
        rel_re = re.compile(
            r"(同区(?:响应|互证|支持|印证|佐证)|相互印证|相互支持|互相印证|"
            r"互相支持|可作为同区|same[- ]region\s+(?:support|response)|"
            r"mutual\s+support)", re.I)
        for sent in _segments(final_text):
            if not ("pim" in sent.lower() and "trufor" in sent.lower()):
                continue
            sm = rel_re.search(sent)
            if not sm:
                continue
            before_rel = sent[max(0, sm.start() - 28):sm.start()]
            if re.search(r"(不同区域|分别评价|不能|并非|不是|无|没有|未|不足以|"
                         r"不支持|无法|不构成|独立候选|separate|different region|"
                         r"no\s+|not\s+|without|unable|insufficient)", before_rel, re.I):
                continue
            if re.search(r"(不同区域|分别评价|不能|并非|不是|无重叠|不重叠|不重合|"
                         r"不构成|独立候选|separate|different region|no overlap|"
                         r"not.{0,8}(?:overlap|same))", sent, re.I):
                continue
                suspects.append({
                    "kind": "different_region_claimed_same_region",
                    "sentence": sent[:500],
                    "dual_same_region_candidate_count": 0,
                })
    return {"suspect_count": len(suspects), "suspects": suspects}


def _low_probe_checks(rec: dict, trace: dict, row: dict, final_text: str,
                      synthesis_text: str) -> dict:
    probe = row.get("probe_score")
    if not isinstance(probe, (int, float)):
        probe = rec.get("probe_score")
    if not isinstance(probe, (int, float)):
        for tok in ((trace or {}).get("evidence_chain") or []):
            if (tok.get("call_id") == "probe" or
                    tok.get("source") == "probe_dino_expert") and \
                    isinstance(tok.get("raw_metric"), (int, float)):
                probe = tok.get("raw_metric")
                break
    low = isinstance(probe, (int, float)) and probe < 0.2
    weak = isinstance(probe, (int, float)) and probe < 0.4
    text = (final_text or "") + "\n" + (synthesis_text or "")
    conflict_sents = []
    if isinstance(probe, (int, float)):
        for sent in _segments(text):
            if not re.search(r"probe", sent, re.I):
                continue
            probes = [m.start() for m in re.finditer(r"probe", sent, re.I)]
            conflict_pos = []
            for m in re.finditer(
                    r"(矛盾|冲突|相悖|不一致|相反|contradict|conflict|"
                    r"inconsistent|tension)", sent, re.I):
                before = sent[max(0, m.start() - 16):m.start()]
                if _NEG_CONFLICT_PREFIX_RE.search(before) or re.search(
                        r"(?:不|无|没有|没|并非|并不|不存在|不能|不应|"
                        r"not|no|never|without)\s*$", before, re.I):
                    continue
                conflict_pos.append(m.start())
            if not conflict_pos:
                continue
            close = any(abs(cp - pp) <= 90 for cp in conflict_pos
                        for pp in probes)
            local_ctx = re.search(
                r"(局部|tamper|编辑|伪造|local)", sent, re.I)
            if close and local_ctx:
                conflict_sents.append(sent[:500])
    return {
        "probe_score": probe,
        "probe_low_lt_0_2": low,
        "probe_weak_lt_0_4": weak,
        "final_local": row.get("local_manipulation"),
        "final_verdict": row.get("verdict"),
        "low_probe_with_local_tampered": bool(
            low and row.get("local_manipulation") == "Tampered"),
        "conflict_wording_sentences": conflict_sents[:5],
        "low_probe_conflict_wording": bool(low and conflict_sents),
        "low_probe_local_tampered_with_conflict_wording": bool(
            low and row.get("local_manipulation") == "Tampered"
            and conflict_sents),
    }


def augment_adoption_15151(rec: dict, row: dict, arm: str,
                           sample: dict) -> dict:
    trace = load_trace(rec) if rec else {}
    trs = (rec.get("phase_turn_records")
           or (rec.get("phase_protocol") or {}).get("turn_records") or [])
    final_text_raw = _final_output_text(trace, trs, row)
    final_text = _clean_output_text(final_text_raw, rec)
    synth = rec.get("synthesis") or row.get("synthesis") or ""
    meta = (trace or {}).get("metadata") or {}
    adopt = meta.get("candidate_adoption_audit") or {}
    cands = [c for c in (adopt.get("candidates") or []) if isinstance(c, dict)]
    audit_cands = list(cands)
    final_regions = _final_regions_from_record(rec)
    final_local = str(row.get("local_manipulation") or rec.get(
        "local_manipulation") or "")
    for c in audit_cands:
        cited_bbox = _candidate_cited_by_final_bbox(c, final_regions)
        excluded = _candidate_excluded_by_structure(c, final_text)
        c["cited_by_final_bbox_15151"] = cited_bbox
        c["excluded_by_visible_structure_15151"] = excluded
        c["adopted_refined_15151"] = bool(
            final_local == "Tampered" and cited_bbox and not excluded)
    strong_tf = [
        c for c in audit_cands
        if ((c.get("per_source_strength") or {}).get("trufor") or {}).get(
            "strong_candidate")
    ]
    strong_tf_adopted = [c for c in strong_tf if c.get("adopted_refined_15151")]
    strong_tf_not_adopted = [
        c for c in strong_tf
        if not c.get("adopted_refined_15151")
    ]
    for c in strong_tf_not_adopted:
        c["rejection_class"] = _classify_strong_rejection(c, final_text)
    dual = [
        c for c in audit_cands
        if c.get("two_local_experts_same_region_support")
        and c.get("trufor_region_response") is not None
        and c.get("pim_region_response") is not None
    ]
    pim_events = _pim_candidate_events(rec, trace, row, sample, audit_cands,
                                       final_text)
    pim_nonconfirm = _pim_nonconfirmation_details(
        rec, trace, row, strong_tf_not_adopted, final_text)
    misref = _misreference_checks(rec, trace, row, final_text, audit_cands)
    low_probe = _low_probe_checks(rec, trace, row, final_text, synth)
    # Rejection class counts for strong TruFor candidates not adopted.
    rejection_classes = Counter(
        c.get("rejection_class") for c in strong_tf_not_adopted)
    edited = bool(sample.get("mask_path")) if sample else bool(row.get("edited"))
    row.update({
        "final_output_text_15151": final_text_raw,
        "final_clean_output_text_15151": final_text,
        "candidate_records_15151": audit_cands,
        "strong_trufor_candidates_15151": strong_tf,
        "strong_trufor_adopted_candidates_15151": strong_tf_adopted,
        "strong_trufor_not_adopted_candidates_15151": strong_tf_not_adopted,
        "has_strong_trufor_candidate_15151": bool(strong_tf),
        "strong_trufor_adopted_count_15151": len(strong_tf_adopted),
        "strong_trufor_not_adopted_count_15151": len(strong_tf_not_adopted),
        "strong_trufor_sample_adopted_15151": bool(strong_tf_adopted),
        "strong_trufor_rejection_classes_15151": dict(rejection_classes),
        "dual_same_region_candidates_15151": dual,
        "dual_same_region_count_15151": len(dual),
        "dual_same_region_adopted_count_15151": sum(
            bool(c.get("adopted_refined_15151")) for c in dual),
        "pim_candidate_events_15151": pim_events,
        "pim_new_candidate_count_15151": len(pim_events),
        "pim_new_candidate_adopted_count_15151": sum(
            bool(e.get("adopted_as_tampered")) for e in pim_events),
        "pim_localization_improved_count_15151": sum(
            bool(e.get("localization_improved_vs_trufor")) for e in pim_events),
        "pim_new_not_adopted_count_15151": sum(
            not bool(e.get("adopted_as_tampered")) for e in pim_events),
        "pim_nonconfirmation_details_15151": pim_nonconfirm,
        "pim_nonconfirmation_downgrade_suspect_15151": bool(pim_nonconfirm),
        "misreference_15151": misref,
        "misreference_suspect_count_15151": misref.get("suspect_count", 0),
        "low_probe_15151": low_probe,
        "low_probe_conflict_wording_15151": low_probe.get(
            "low_probe_conflict_wording", False),
        "low_probe_local_tampered_conflict_15151": low_probe.get(
            "low_probe_local_tampered_with_conflict_wording", False),
        "edited_15151": edited,
    })
    return row


def _metric_delta(a, b, digits=4):
    return old._metric_delta(a, b, digits)


def load_14148_ratings() -> tuple:
    nec = load_json(NECESSITY_PATH)
    first = load_json(FIRSTCALL_PATH)
    contrib = load_json(CONTRIB_PATH)
    nec_by_id = {r["sample_id"]: r for r in nec["rows"]}
    first_by_id = {r["sample_id"]: r for r in first["rows"]}
    contrib_by_id = {r["sample_id"]: r for r in contrib["rows"]}
    return nec, first, contrib, nec_by_id, first_by_id, contrib_by_id


def _pct(n, d):
    return f"{n}/{d}" + (f"（{n / d * 100:.1f}%）" if d else "")


def _trunc(text: Optional[str], n=400) -> str:
    s = re.sub(r"\s+", " ", text or "").strip()
    return s if len(s) <= n else s[:n] + "…"


# ---------------------------------------------------------------------------
# Prompt / actual evidence-pack comparison (§14.150 C -> §14.151 D)
# ---------------------------------------------------------------------------

def _trace_evidence_packs(trace: dict) -> List[dict]:
    packs = []
    for turn, msg in enumerate(trace.get("conversations") or []):
        if msg.get("from") != "user":
            continue
        val = msg.get("value") or ""
        if not val.lstrip().startswith("{"):
            continue
        try:
            obj = json.loads(val)
        except Exception:
            continue
        if isinstance(obj, dict) and obj.get("evidence_id") and obj.get("expert"):
            packs.append({"turn": turn, "expert": obj.get("expert"),
                          "text": val, "parsed": obj})
    return packs


def _find_evidence_example(c_recs, d_recs, c_traces, d_traces,
                           order, expert: str) -> dict:
    """Choose the first sample where both arms have an actual pack for expert."""
    c_by = {r["sample_id"]: t for r, t in zip(c_recs, c_traces)}
    d_by = {r["sample_id"]: t for r, t in zip(d_recs, d_traces)}
    chosen = None
    best_score = -1
    for idx, sid in enumerate(order):
        cp = [p for p in _trace_evidence_packs(c_by.get(sid) or {})
              if p.get("expert") == expert]
        dp = [p for p in _trace_evidence_packs(d_by.get(sid) or {})
              if p.get("expert") == expert]
        if cp and dp:
            b, a = cp[0]["parsed"], dp[0]["parsed"]
            score = 0
            bc = b.get("candidate_regions") or []
            ac = a.get("candidate_regions") or []
            if len(bc) == len(ac):
                score += 2
            def _cand_sig(cs):
                return [(c.get("candidate_id"),
                         c.get("bbox_normalized_1000"),
                         c.get("sources")) for c in cs
                        if isinstance(c, dict)]
            if _cand_sig(bc) == _cand_sig(ac):
                score += 5
            if bool(b.get("candidate_followup_hint")) == bool(
                    a.get("candidate_followup_hint")):
                score += 3
            if b.get("pim_region_check") == a.get("pim_region_check"):
                score += 4
            # Prefer the same structural pack; break ties by manifest order.
            if score > best_score:
                best_score = score
                chosen = (sid, cp[0], dp[0])
    if chosen is None:
        c_pick = None
        for sid in order:
            cp = [p for p in _trace_evidence_packs(c_by.get(sid) or {})
                  if p.get("expert") == expert]
            if cp:
                c_pick = (sid, cp[0])
                break
        d_pick = None
        for sid in order:
            dp = [p for p in _trace_evidence_packs(d_by.get(sid) or {})
                  if p.get("expert") == expert]
            if dp:
                d_pick = (sid, dp[0])
                break
        if c_pick or d_pick:
            chosen = (
                c_pick[0] if c_pick and d_pick and c_pick[0] == d_pick[0]
                else (d_pick[0] if d_pick else c_pick[0]),
                c_pick[1] if c_pick else None,
                d_pick[1] if d_pick else None)
    if chosen is None:
        return {}
    sid, bp, ap = chosen
    tokenizer = base.tokenizer_for_counts()
    out = {"sample_id": sid, "expert": expert,
           "structural_match_score": best_score if best_score >= 0 else None}
    if bp:
        out["before_sample_id"] = sid if ap else sid
    if ap:
        out["after_sample_id"] = sid
    for side, pack in (("before", bp), ("after", ap)):
        if not pack:
            out[side] = {}
            continue
        item = prompt_item(tokenizer, pack["text"])
        parsed = pack["parsed"]
        out[side] = {
            "chars": item["chars"], "tokens": item["tokens"],
            "sha16": item["sha16"], "turn": pack["turn"],
            "reading": parsed.get("reading"),
            "candidate_regions_note": parsed.get("candidate_regions_note"),
            "artifact_meaning": parsed.get("artifact_meaning"),
            "pim_region_check": parsed.get("pim_region_check"),
            "candidate_regions": parsed.get("candidate_regions"),
            "text": pack["text"],
        }
    if out.get("before") and out.get("after"):
        out["delta"] = {
            "chars_delta": out["after"]["chars"] - out["before"]["chars"],
            "tokens_delta": (out["after"]["tokens"] - out["before"]["tokens"]
                             if isinstance(out["after"]["tokens"], int)
                             and isinstance(out["before"]["tokens"], int) else None),
            "reading_changed": out["before"]["reading"] != out["after"]["reading"],
            "candidate_regions_note_changed": (
                out["before"]["candidate_regions_note"] !=
                out["after"]["candidate_regions_note"]),
            "artifact_meaning_changed": (
                out["before"]["artifact_meaning"] !=
                out["after"]["artifact_meaning"]),
            "pim_region_check_changed": (
                out["before"]["pim_region_check"] !=
                out["after"]["pim_region_check"]),
        }
    return out


def _find_hint_example(c_recs, d_recs, c_traces, d_traces, order) -> dict:
    c_by = {r["sample_id"]: t for r, t in zip(c_recs, c_traces)}
    d_by = {r["sample_id"]: t for r, t in zip(d_recs, d_traces)}
    def notes(trace):
        return [h.get("note") for h in
                ((trace.get("metadata") or {}).get("deep_local_evidence_hints") or [])
                if isinstance(h, dict) and h.get("note")]
    chosen = None
    for sid in order:
        cn, dn = notes(c_by.get(sid) or {}), notes(d_by.get(sid) or {})
        if cn and dn:
            chosen = (sid, cn[0], dn[0])
            break
    if chosen is None:
        return {}
    sid, bn, an = chosen
    tokenizer = base.tokenizer_for_counts()
    b_item, a_item = prompt_item(tokenizer, bn), prompt_item(tokenizer, an)
    return {
        "sample_id": sid,
        "before": {"chars": b_item["chars"], "tokens": b_item["tokens"],
                   "sha16": b_item["sha16"], "text": bn},
        "after": {"chars": a_item["chars"], "tokens": a_item["tokens"],
                  "sha16": a_item["sha16"], "text": an},
        "delta": {
            "chars_delta": a_item["chars"] - b_item["chars"],
            "tokens_delta": (a_item["tokens"] - b_item["tokens"]
                             if isinstance(a_item["tokens"], int)
                             and isinstance(b_item["tokens"], int) else None),
            "changed": a_item["sha16"] != b_item["sha16"],
        },
    }


def build_prompt_comparison_15151(c_recs, d_recs, c_traces, d_traces,
                                  order) -> dict:
    tokenizer = base.tokenizer_for_counts()
    c_arts = ((c_recs[0].get("phase_protocol") or {}).get("prompt_artifacts")
              or {}) if c_recs else {}
    d_arts = ((d_recs[0].get("phase_protocol") or {}).get("prompt_artifacts")
              or {}) if d_recs else {}
    before_user = old._extract_user_request(c_traces[0]) if c_traces else None
    after_user = old._extract_user_request(d_traces[0]) if d_traces else None
    if before_user is None:
        before_user = (c_arts.get("deep_user_request_after") or {}).get("text") or ""
    if after_user is None:
        after_user = (d_arts.get("deep_user_request_after") or {}).get("text") or ""
    artifact_keys = [
        "before_deep_prompt", "investigation_system_prompt",
        "formal_verdict_system_prompt", "phase_switch_formal_template",
        "last_check_return_template", "verdict_schema_line",
        "deep_user_request_before", "deep_user_request_after",
        "fast_user_request", "finish_investigation_structure",
        "finish_investigation_guidance",
    ]
    items: Dict[str, dict] = {
        "user_request_before": prompt_item(tokenizer, before_user or ""),
        "user_request_after": prompt_item(tokenizer, after_user or ""),
    }
    deltas: Dict[str, dict] = {}
    for key in artifact_keys:
        bt = (c_arts.get(key) or {}).get("text") or ""
        at = (d_arts.get(key) or {}).get("text") or ""
        bi = prompt_item(tokenizer, bt)
        ai = prompt_item(tokenizer, at)
        items[f"{key}_before"] = bi
        items[f"{key}_after"] = ai
        deltas[key] = {
            "chars_before": bi["chars"], "chars_after": ai["chars"],
            "chars_delta": ai["chars"] - bi["chars"],
            "tokens_before": bi["tokens"], "tokens_after": ai["tokens"],
            "tokens_delta": (ai["tokens"] - bi["tokens"]
                             if isinstance(ai["tokens"], int)
                             and isinstance(bi["tokens"], int) else None),
            "sha16_before": bi["sha16"], "sha16_after": ai["sha16"],
            "changed": bi["sha16"] != ai["sha16"],
        }
    deltas["user_request"] = {
        "chars_before": items["user_request_before"]["chars"],
        "chars_after": items["user_request_after"]["chars"],
        "chars_delta": items["user_request_after"]["chars"] -
        items["user_request_before"]["chars"],
        "tokens_before": items["user_request_before"]["tokens"],
        "tokens_after": items["user_request_after"]["tokens"],
        "tokens_delta": (
            items["user_request_after"]["tokens"] -
            items["user_request_before"]["tokens"]
            if isinstance(items["user_request_after"]["tokens"], int)
            and isinstance(items["user_request_before"]["tokens"], int) else None),
        "sha16_before": items["user_request_before"]["sha16"],
        "sha16_after": items["user_request_after"]["sha16"],
        "changed": items["user_request_before"]["sha16"] !=
        items["user_request_after"]["sha16"],
    }
    fb_b = old._feedback_from_records(c_recs, "C")
    fb_d = old._feedback_from_records(d_recs, "D")
    feedback_examples = {}
    for side, fb in (("before", fb_b), ("after", fb_d)):
        norm = fb["normal_examples"][0] if fb["normal_examples"] else None
        rew = fb["rewrite_examples"][0] if fb["rewrite_examples"] else None
        if norm:
            feedback_examples[f"last_check_feedback_{side}_normal"] = {
                "sample_id": norm["sample_id"], "turn": norm["turn"],
                **prompt_item(tokenizer, norm["text"])}
        if rew:
            feedback_examples[f"last_check_feedback_{side}_rewrite"] = {
                "sample_id": rew["sample_id"], "turn": rew["turn"],
                **prompt_item(tokenizer, rew["text"])}
    evidence_trufor = _find_evidence_example(
        c_recs, d_recs, c_traces, d_traces, order, "trufor")
    evidence_pim = _find_evidence_example(
        c_recs, d_recs, c_traces, d_traces, order, "pim")
    hint_example = _find_hint_example(
        c_recs, d_recs, c_traces, d_traces, order)
    from user_requests import DEEP_DUAL_INVESTIGATION_USER_REQUEST
    return {
        "schema": "deep_dual_14151_prompt_comparison/1",
        "token_count_method": (
            "Qwen3-VL-8B-Instruct processor.tokenizer(text, add_special_tokens=False) "
            "input_ids length; actual conversation input_stats recorded per model call"),
        "actual_user_request_before_from_trace": before_user or "",
        "actual_user_request_after_from_trace": after_user or "",
        "actual_user_request_before_matches_new": (
            before_user == DEEP_DUAL_INVESTIGATION_USER_REQUEST),
        "actual_user_request_after_matches_new": (
            after_user == DEEP_DUAL_INVESTIGATION_USER_REQUEST),
        "items": items,
        "deltas": deltas,
        "feedback_examples": feedback_examples,
        "feedback_action_audit": {"C_before": fb_b, "D_after": fb_d},
        "evidence_pack_examples": {
            "trufor": evidence_trufor,
            "pim": evidence_pim,
            "deep_local_evidence_hint": hint_example,
        },
    }


def _evidence_pack_diff_summary(example: dict) -> dict:
    """Keep compact key-level diff (full text stays in saved example files)."""
    if not example or not example.get("before") or not example.get("after"):
        return example
    out = {k: v for k, v in example.items()
           if k not in ("before", "after")}
    for side in ("before", "after"):
        out[side] = {k: v for k, v in example[side].items()
                     if k not in ("text", "candidate_regions",
                                  "candidate_regions_note", "reading",
                                  "artifact_meaning", "pim_region_check")}
        out[side]["candidate_count"] = len(
            example[side].get("candidate_regions") or [])
        out[side]["reading_has_deep_reading"] = (
            "Deep reading:" in (example[side].get("reading") or ""))
        out[side]["candidate_note_has_deep_update"] = (
            "no visible edit trace is required" in
            (example[side].get("candidate_regions_note") or ""))
        out[side]["artifact_meaning_has_deep"] = (
            "Deep interpretation:" in
            (example[side].get("artifact_meaning") or ""))
    return out


def _case_payload_4(sample: dict, recs: Dict[str, dict], rows: Dict[str, dict],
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
    for arm in ("A", "B", "C", "D"):
        rec = recs.get(arm) or {}
        row = rows.get(arm) or {}
        trace = load_trace(rec) if rec else {}
        trs = (rec.get("phase_turn_records")
               or (rec.get("phase_protocol") or {}).get("turn_records") or [])
        raw_turns = old._raw_turns_with_actions(trace, trs)
        first_finish_raw = None
        if arm in ("B", "C", "D") and row.get("first_finish_turn") is not None:
            first_finish_raw = old._turn_raw(trace, row.get("first_finish_turn"))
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
                    feedbacks.append({"turn": None, "feedback_text": val})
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
            "final_output_text": row.get("final_output_text_15151"),
            "trace_path": row.get("trace_path"),
        }
    return out


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    samples_payload = load_json(SAMPLES_PATH)
    samples = samples_payload["samples"]
    sample_by_id = {s["sample_id"]: s for s in samples}
    order = [s["sample_id"] for s in samples]
    baseline_by_id = {r["sample_id"]: r for r in load_json(A_BASELINE)["records"]}
    replay = {r["sample_id"]: r for r in load_json(A_REPLAY_PATH)}
    b_records = {r["sample_id"]: r for r in load_json(B_DIR / "records.json")}
    c_records = {r["sample_id"]: r for r in load_json(C_DIR / "records.json")}

    # Load D pilot3 + rest13.
    run_metas, d_by_id = [], {}
    for rd in D_RUN_DIRS:
        meta_p, rec_p = rd / "run_meta.json", rd / "records.json"
        if not meta_p.exists() or not rec_p.exists():
            raise SystemExit(f"missing D run artifacts: {rd}")
        meta = load_json(meta_p)
        run_metas.append({"dir": str(rd.relative_to(D_DIR)), "meta": meta})
        for rec in load_json(rec_p):
            sid = rec["sample_id"]
            if sid in d_by_id:
                raise SystemExit(f"duplicate sample across D runs: {sid}")
            d_by_id[sid] = rec
    missing = [sid for sid in order if sid not in d_by_id]
    if missing:
        raise SystemExit(f"missing D records: {missing}")
    d_recs = [d_by_id[sid] for sid in order]
    c_recs = [c_records[sid] for sid in order]
    b_recs = [b_records[sid] for sid in order]
    a_recs = [baseline_by_id[sid] for sid in order]

    (D_DIR / "records.json").write_text(
        json.dumps(d_recs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (D_DIR / "records.jsonl").open("w", encoding="utf-8") as fh:
        for rec in d_recs:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    failures = []
    for item in run_metas:
        failures.extend(item["meta"].get("failures") or [])
    (D_DIR / "failures.json").write_text(
        json.dumps(failures, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    b_traces = [load_trace(r) for r in b_recs]
    c_traces = [load_trace(r) for r in c_recs]
    d_traces = [load_trace(r) for r in d_recs]

    rows_a, rows_b, rows_c, rows_d = [], [], [], []
    for sid, a_rec, b_rec, c_rec, d_rec in zip(
            order, a_recs, b_recs, c_recs, d_recs):
        sample = sample_by_id[sid]
        ra = old.augment_phase_row(
            a_rec, base.enrich_a(a_rec, sample, replay.get(sid) or {}), "A")
        rb = old.augment_phase_row(b_rec, base.enrich_b(b_rec, sample), "B")
        rc = old.augment_phase_row(c_rec, base.enrich_b(c_rec, sample), "C")
        rd = old.augment_phase_row(d_rec, base.enrich_b(d_rec, sample), "D")
        ra = s150.augment_15150(a_rec, ra, "A")
        rb = s150.augment_15150(b_rec, rb, "B")
        rc = s150.augment_15150(c_rec, rc, "C")
        rd = s150.augment_15150(d_rec, rd, "D")
        ra = augment_adoption_15151(a_rec, ra, "A", sample)
        rb = augment_adoption_15151(b_rec, rb, "B", sample)
        rc = augment_adoption_15151(c_rec, rc, "C", sample)
        rd = augment_adoption_15151(d_rec, rd, "D", sample)
        rows_a.append(ra); rows_b.append(rb); rows_c.append(rc); rows_d.append(rd)
    by_a = {r["sample_id"]: r for r in rows_a}
    by_b = {r["sample_id"]: r for r in rows_b}
    by_c = {r["sample_id"]: r for r in rows_c}
    by_d = {r["sample_id"]: r for r in rows_d}
    recs_by_arm = {
        "A": {r["sample_id"]: r for r in a_recs},
        "B": b_records, "C": c_records, "D": d_by_id,
    }
    recs_list_by_arm = {"A": a_recs, "B": b_recs, "C": c_recs, "D": d_recs}

    # Canonical unified five-category audit for B/C/D.
    unified_audit = {}
    for arm, recs_arm in (("B", b_recs), ("C", c_recs), ("D", d_recs)):
        trail = {"B": b_traces, "C": c_traces, "D": d_traces}[arm]
        unified_audit[arm] = _AUDIT.audit_records(recs_arm, trail)

    nec, first, contrib, nec_by_id, first_by_id, contrib_by_id = \
        load_14148_ratings()

    # Prompt comparison C (before) -> D (after), actual prompts + evidence packs.
    prompt_comp = build_prompt_comparison_15151(
        c_recs, d_recs, c_traces, d_traces, order)
    (OUT / "prompt_comparison.json").write_text(
        json.dumps(prompt_comp, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    prompt_dir = OUT / "prompts"
    prompt_dir.mkdir(exist_ok=True)
    for key, item in prompt_comp["items"].items():
        (prompt_dir / f"{key}.txt").write_text(
            item.get("text") or "", encoding="utf-8")
    for key, item in prompt_comp.get("feedback_examples", {}).items():
        (prompt_dir / f"{key}.txt").write_text(
            item.get("text") or "", encoding="utf-8")
    for arm_name, recs_arm in (("c", c_recs), ("d", d_recs)):
        arts = ((recs_arm[0].get("phase_protocol") or {}).get(
            "prompt_artifacts") or {})
        for key, val in arts.items():
            (prompt_dir / f"{arm_name}_{key}.txt").write_text(
                (val or {}).get("text") or "", encoding="utf-8")
    # Actual evidence pack / hint examples (full text in separate files).
    ev_examples = prompt_comp.get("evidence_pack_examples") or {}
    for key, ex in ev_examples.items():
        if not isinstance(ex, dict):
            continue
        for side in ("before", "after"):
            if isinstance(ex.get(side), dict) and ex[side].get("text"):
                (OUT / f"evidence_{key}_{side}.txt").write_text(
                    ex[side]["text"], encoding="utf-8")
    # Save compact summary with text removed for huge evidence JSON output.
    ev_compact = {k: _evidence_pack_diff_summary(v)
                  for k, v in ev_examples.items()}
    (OUT / "evidence_pack_comparison.json").write_text(
        json.dumps(ev_compact, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    # Per-image merged JSON + CSV.
    per_image = []
    for sid in order:
        a, b, c, d = by_a[sid], by_b[sid], by_c[sid], by_d[sid]
        sample = sample_by_id[sid]
        big_keys = {
            "final_output_text_15151", "final_clean_output_text_15151",
            "candidate_records_15151", "strong_trufor_candidates_15151",
            "strong_trufor_adopted_candidates_15151",
            "strong_trufor_not_adopted_candidates_15151",
            "dual_same_region_candidates_15151", "pim_candidate_events_15151",
            "pim_nonconfirmation_details_15151", "misreference_15151",
        }
        def _slim(row):
            return {k: v for k, v in row.items() if k not in big_keys}
        sa, sb, sc, sd = _slim(a), _slim(b), _slim(c), _slim(d)
        merged = {
            "sample_id": sid,
            "dataset": a["dataset"], "label": a["label"],
            "local_truth": a["local_truth"], "edited": a["edited"],
            "mask_path": a["mask_path"],
            "focus": sid in FOCUS_IDS,
            "focus_reason": FOCUS_REASONS.get(sid),
            "rating_14148": {
                "necessity": {k: nec_by_id.get(sid, {}).get(k)
                              for k in ("grade", "strategy", "trigger",
                                        "basis", "short")},
                "first_call": {k: first_by_id.get(sid, {}).get(k)
                               for k in ("triage", "ideal_first_tool",
                                         "judgment", "basis")},
                "contribution": {k: contrib_by_id.get(sid, {}).get(k)
                                 for k in ("grade", "pim_timing", "basis")},
            },
            "A": sa, "B": sb, "C": sc, "D": sd,
            "trajectory": {
                arm: old.derive_trajectory(row, arm)
                for arm, row in (("A", a), ("B", b), ("C", c), ("D", d))
            },
            "changes": {},
        }
        for left, right in (("A", "B"), ("B", "C"), ("C", "D"), ("B", "D"),
                            ("A", "D")):
            l, r = merged[left], merged[right]
            merged["changes"][f"{left}_to_{right}"] = {
                "verdict_overall": f"{l['verdict']} -> {r['verdict']}",
                "verdict_local": (
                    f"{l['local_manipulation']} -> {r['local_manipulation']}"),
                "overall_correct": (
                    f"{l['overall_correct']} -> {r['overall_correct']}"),
                "local_correct": (
                    f"{l['local_correct']} -> {r['local_correct']}"),
                "both_correct": (
                    f"{l['both_correct']} -> {r['both_correct']}"),
                "iou_bbox": f"{l['iou_bbox']} -> {r['iou_bbox']}",
                "iou_pixel": f"{l['iou_pixel']} -> {r['iou_pixel']}",
                "expert_calls": f"{l['expert_calls']} -> {r['expert_calls']}",
                "model_turns": f"{l['model_turns']} -> {r['model_turns']}",
                "first_tool": f"{l['first_tool']} -> {r['first_tool']}",
                "pim_called": f"{l['pim_called']} -> {r['pim_called']}",
            }
        per_image.append(merged)
    (OUT / "per_image_16.json").write_text(
        json.dumps(per_image, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    csv_fields = ["sample_id", "dataset", "label", "local_truth", "edited",
                  "focus", "focus_reason", "necessity_14148", "triage_14148"]
    for arm in ("A", "B", "C", "D"):
        for key in ("first_tool", "first_finish_pre_order", "first_finish_reason",
                    "first_formal_verdict", "last_check", "final_order",
                    "final_verdict"):
            csv_fields.append(f"{arm}_{key}")
        for key in ("verdict", "local_manipulation", "overall_correct",
                    "local_correct", "both_correct", "expert_calls",
                    "model_turns", "iou_bbox", "iou_pixel", "finish_count",
                    "formal_verdict_count", "post_last_check_retests",
                    "last_check_returns_to_investigation",
                    "last_check_rewrite_only", "pure_verdict_rewrites",
                    "investigation_stage_autonomous_retests", "pim_called",
                    "pim_pre_verdict_calls", "pim_after_lc_return_calls",
                    "has_strong_trufor_candidate_15151",
                    "strong_trufor_adopted_count_15151",
                    "strong_trufor_not_adopted_count_15151",
                    "dual_same_region_count_15151",
                    "dual_same_region_adopted_count_15151",
                    "pim_new_candidate_count_15151",
                    "pim_new_candidate_adopted_count_15151",
                    "pim_localization_improved_count_15151",
                    "pim_nonconfirmation_downgrade_suspect_15151",
                    "misreference_suspect_count_15151",
                    "low_probe_conflict_wording_15151"):
            csv_fields.append(f"{arm}_{key}")
    for key in ("first_reason_state", "first_call_reason_consistent",
                "suspected_region_kind", "suspected_region_consistency",
                "suspected_anomalies_kind", "pim_call_count",
                "pim_proactive_call_count", "pim_passive_call_count",
                "pim_first_call", "pim_necessity_called",
                "text_action_strict_contradictions",
                "text_action_planning_mismatches",
                "pre_first_formal_calls_count", "first_finish_after_1_call",
                "first_finish_after_2_calls", "final_label_conflict",
                "verdict_validation_failed_flag"):
        csv_fields.append(f"B_{key}")
        csv_fields.append(f"C_{key}")
        csv_fields.append(f"D_{key}")
    csv_fields.append("D_pim_reasons")
    csv_fields.append("D_finish_reasons")
    with (OUT / "per_image_16.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=csv_fields, extrasaction="ignore")
        w.writeheader()
        for item in per_image:
            row = {k: old._json_safe_for_csv(item.get(k))
                   for k in ("sample_id", "dataset", "label", "local_truth",
                             "edited", "focus", "focus_reason")}
            row["necessity_14148"] = item["rating_14148"]["necessity"].get("grade")
            row["triage_14148"] = item["rating_14148"]["first_call"].get("triage")
            for arm in ("A", "B", "C", "D"):
                traj = item["trajectory"][arm]
                for key in ("first_tool", "first_finish_pre_order",
                            "first_finish_reason", "first_formal_verdict",
                            "last_check", "final_order", "final_verdict"):
                    row[f"{arm}_{key}"] = old._json_safe_for_csv(traj.get(key))
                raw = item[arm]
                for key in ("verdict", "local_manipulation", "overall_correct",
                            "local_correct", "both_correct", "expert_calls",
                            "model_turns", "iou_bbox", "iou_pixel",
                            "finish_count", "formal_verdict_count",
                            "post_last_check_retests",
                            "last_check_returns_to_investigation",
                            "last_check_rewrite_only",
                            "pure_verdict_rewrites",
                            "investigation_stage_autonomous_retests",
                            "pim_called", "pim_pre_verdict_calls",
                            "pim_after_lc_return_calls",
                            "has_strong_trufor_candidate_15151",
                            "strong_trufor_adopted_count_15151",
                            "strong_trufor_not_adopted_count_15151",
                            "dual_same_region_count_15151",
                            "dual_same_region_adopted_count_15151",
                            "pim_new_candidate_count_15151",
                            "pim_new_candidate_adopted_count_15151",
                            "pim_localization_improved_count_15151",
                            "pim_nonconfirmation_downgrade_suspect_15151",
                            "misreference_suspect_count_15151",
                            "low_probe_conflict_wording_15151"):
                    row[f"{arm}_{key}"] = old._json_safe_for_csv(raw.get(key))
            for arm, raw in (("B", item["B"]), ("C", item["C"]),
                             ("D", item["D"])):
                for key in ("first_reason_state", "first_call_reason_consistent",
                            "suspected_region_consistency", "pim_call_count",
                            "pim_proactive_call_count",
                            "pim_passive_call_count", "pim_first_call",
                            "text_action_strict_contradictions",
                            "text_action_planning_mismatches",
                            "pre_first_formal_calls_count",
                            "first_finish_after_1_call",
                            "first_finish_after_2_calls",
                            "final_label_conflict",
                            "verdict_validation_failed_flag"):
                    row[f"{arm}_{key}"] = old._json_safe_for_csv(raw.get(key))
                row[f"{arm}_suspected_region_kind"] = \
                    raw["suspected_region_info"].get("kind")
                row[f"{arm}_suspected_anomalies_kind"] = \
                    raw["suspected_anomalies_info"].get("kind")
                row[f"{arm}_pim_necessity_called"] = old._json_safe_for_csv(
                    raw.get("pim_called"))
            row["D_pim_reasons"] = json.dumps(item["D"].get("pim_reasons") or [],
                                              ensure_ascii=False)
            row["D_finish_reasons"] = json.dumps(
                [{"turn": f.get("turn"),
                  "pre_call_count": f.get("pre_call_count"),
                  "context": f.get("context"), "reason": f.get("reason")}
                 for f in item["D"].get("finish_events_detail") or []],
                ensure_ascii=False)
            w.writerow(row)

    # Aggregates A/B/C/D.
    metrics = {a: judgment_metrics(rs) for a, rs in
               (("A", rows_a), ("B", rows_b), ("C", rows_c), ("D", rows_d))}
    autonomy = {a: autonomy_metrics(rs, a) for a, rs in
                (("A", rows_a), ("B", rows_b), ("C", rows_c), ("D", rows_d))}
    extra_auto = {a: old.extra_autonomy_metrics(rs, a) for a, rs in
                  (("A", rows_a), ("B", rows_b), ("C", rows_c), ("D", rows_d))}
    costs = {a: cost_metrics(rs, a) for a, rs in
             (("A", rows_a), ("B", rows_b), ("C", rows_c), ("D", rows_d))}

    def extended_arm(rows):
        def samples_where(pred):
            return [r["sample_id"] for r in rows if pred(r)]
        c_tools = Counter(r.get("first_tool") for r in rows)
        finish_dists = {}
        for r in rows:
            for fe in r.get("finish_events_detail") or []:
                k = fe.get("pre_call_count")
                finish_dists[k] = finish_dists.get(k, 0) + 1
        return {
            "first_tool_distribution": {k: c_tools.get(k, 0) for k in
                                        ("probe", "trufor", "pim", None)},
            "first_call_reason_state_distribution": dict(Counter(
                r.get("first_call_reason_state") for r in rows)),
            "first_call_reason_consistent_n": sum(
                bool(r.get("first_call_reason_consistent")) for r in rows),
            "first_call_reason_inconsistent_samples": samples_where(
                lambda x: not x.get("first_call_reason_consistent")),
            "suspected_region_consistency_distribution": dict(Counter(
                r.get("suspected_region_consistency") for r in rows)),
            "suspected_region_kind_distribution": dict(Counter(
                (r.get("suspected_region_info") or {}).get("kind")
                for r in rows)),
            "suspected_anomalies_kind_distribution": dict(Counter(
                (r.get("suspected_anomalies_info") or {}).get("kind")
                for r in rows)),
            "concrete_anomaly_region_none_samples": samples_where(
                lambda x: x.get("suspected_region_consistency") ==
                "concrete_anomaly_with_region_none"),
            "concrete_anomaly_with_region_samples": samples_where(
                lambda x: x.get("suspected_region_consistency") ==
                "concrete_anomaly_with_region"),
            "no_anomaly_region_none_samples": samples_where(
                lambda x: x.get("suspected_region_consistency") ==
                "no_anomaly_region_none"),
            "no_anomaly_with_region_samples": samples_where(
                lambda x: x.get("suspected_region_consistency") ==
                "no_anomaly_with_region"),
            "concrete_anomaly_full_frame_region_samples": samples_where(
                lambda x: x.get("suspected_region_consistency") ==
                "concrete_anomaly_with_full_frame_region"),
            "visual_region_consistency_distribution": dict(Counter(
                r.get("visual_region_consistency") for r in rows)),
            "visual_concrete_region_none_samples": samples_where(
                lambda x: x.get("visual_region_consistency") ==
                "concrete_anomaly_with_region_none"),
            "any_concrete_anomaly_region_none_samples": samples_where(
                lambda x: bool(x.get("any_concrete_anomaly_region_none"))),
            "pre_first_formal_calls_total": sum(
                int(r.get("pre_first_formal_calls_count") or 0) for r in rows),
            "pre_first_formal_ge2_calls_n": sum(
                bool(r.get("pre_first_formal_ge2_calls")) for r in rows),
            "pre_first_formal_ge2_calls_samples": samples_where(
                lambda x: x.get("pre_first_formal_ge2_calls")),
            "finish_events_pre_call_distribution": finish_dists,
            "first_finish_after_1_call_n": sum(
                bool(r.get("first_finish_after_1_call")) for r in rows),
            "first_finish_after_1_call_samples": samples_where(
                lambda x: x.get("first_finish_after_1_call")),
            "first_finish_after_2_calls_n": sum(
                bool(r.get("first_finish_after_2_calls")) for r in rows),
            "first_finish_after_2_calls_samples": samples_where(
                lambda x: x.get("first_finish_after_2_calls")),
            "finish_events_after_1_call_total": sum(
                sum(1 for e in (r.get("finish_events_detail") or [])
                    if e.get("pre_call_count") == 1) for r in rows),
            "finish_events_after_2_call_total": sum(
                sum(1 for e in (r.get("finish_events_detail") or [])
                    if e.get("pre_call_count") == 2) for r in rows),
            "pim_called_n": sum(bool(r.get("pim_called")) for r in rows),
            "pim_called_samples": samples_where(
                lambda x: bool(x.get("pim_called"))),
            "pim_proactive_samples": samples_where(
                lambda x: bool(x.get("pim_proactive_sample"))),
            "pim_proactive_calls_total": sum(
                int(r.get("pim_proactive_call_count") or 0) for r in rows),
            "pim_passive_samples": samples_where(
                lambda x: bool(x.get("pim_passive_sample"))),
            "pim_passive_calls_total": sum(
                int(r.get("pim_passive_call_count") or 0) for r in rows),
            "pim_first_call_samples": samples_where(
                lambda x: bool(x.get("pim_first_call"))),
            "pim_reasons_by_sample": {
                r["sample_id"]: r.get("pim_reasons") or [] for r in rows},
            "text_action_strict_contradictions_total": sum(
                int(r.get("text_action_strict_contradictions") or 0)
                for r in rows),
            "text_action_strict_contradiction_samples": samples_where(
                lambda x: int(x.get("text_action_strict_contradictions") or 0) > 0),
            "text_action_planning_mismatches_total": sum(
                int(r.get("text_action_planning_mismatches") or 0) for r in rows),
            "text_action_planning_mismatch_samples": samples_where(
                lambda x: int(x.get("text_action_planning_mismatches") or 0) > 0),
            "text_action_events_by_sample": {
                r["sample_id"]: r.get("text_action_audit") for r in rows
                if (r.get("text_action_audit") or {}).get(
                    "strict_contradiction_count")
                or (r.get("text_action_audit") or {}).get(
                    "planning_mismatch_count")},
            "final_label_conflicts_n": sum(
                bool(r.get("final_label_conflict")) for r in rows),
            "final_label_conflict_samples": samples_where(
                lambda x: bool(x.get("final_label_conflict"))),
            "verdict_validation_failed_samples": samples_where(
                lambda x: bool(x.get("verdict_validation_failed_flag"))),
            "verdict_validation_failed_n": sum(
                bool(r.get("verdict_validation_failed_flag")) for r in rows),
            # §14.151 adoption/fusion aggregate fields
            "strong_trufor_sample_count": sum(
                bool(r.get("has_strong_trufor_candidate_15151")) for r in rows),
            "strong_trufor_samples": samples_where(
                lambda x: bool(x.get("has_strong_trufor_candidate_15151"))),
            "strong_trufor_adopted_candidates": sum(
                int(r.get("strong_trufor_adopted_count_15151") or 0)
                for r in rows),
            "strong_trufor_not_adopted_candidates": sum(
                int(r.get("strong_trufor_not_adopted_count_15151") or 0)
                for r in rows),
            "strong_trufor_adopted_samples": samples_where(
                lambda x: bool(x.get("strong_trufor_sample_adopted_15151"))),
            "strong_trufor_not_adopted_samples": samples_where(
                lambda x: int(x.get("strong_trufor_not_adopted_count_15151") or 0)
                > 0),
            "dual_same_region_candidate_count": sum(
                int(r.get("dual_same_region_count_15151") or 0) for r in rows),
            "dual_same_region_adopted_candidate_count": sum(
                int(r.get("dual_same_region_adopted_count_15151") or 0)
                for r in rows),
            "dual_same_region_samples": samples_where(
                lambda x: int(x.get("dual_same_region_count_15151") or 0) > 0),
            "dual_same_region_adopted_samples": samples_where(
                lambda x: int(x.get("dual_same_region_adopted_count_15151") or 0)
                > 0),
            "pim_new_candidate_events": sum(
                int(r.get("pim_new_candidate_count_15151") or 0) for r in rows),
            "pim_new_candidate_adopted": sum(
                int(r.get("pim_new_candidate_adopted_count_15151") or 0)
                for r in rows),
            "pim_new_candidate_not_adopted": sum(
                int(r.get("pim_new_not_adopted_count_15151") or 0)
                for r in rows),
            "pim_localization_improved": sum(
                int(r.get("pim_localization_improved_count_15151") or 0)
                for r in rows),
            "pim_new_candidate_samples": samples_where(
                lambda x: int(x.get("pim_new_candidate_count_15151") or 0) > 0),
            "pim_localization_improved_samples": samples_where(
                lambda x: int(x.get("pim_localization_improved_count_15151") or 0)
                > 0),
            "pim_nonconfirmation_downgrade_suspect_samples": samples_where(
                lambda x: bool(x.get("pim_nonconfirmation_downgrade_suspect_15151"))),
            "misreference_suspect_samples": samples_where(
                lambda x: int(x.get("misreference_suspect_count_15151") or 0) > 0),
            "misreference_suspect_events": sum(
                int(r.get("misreference_suspect_count_15151") or 0)
                for r in rows),
            "low_probe_conflict_wording_samples": samples_where(
                lambda x: bool(x.get("low_probe_conflict_wording_15151"))),
            "low_probe_local_tampered_conflict_samples": samples_where(
                lambda x: bool(x.get("low_probe_local_tampered_conflict_15151"))),
        }
    ext = {a: extended_arm(rs) for a, rs in
           (("A", rows_a), ("B", rows_b), ("C", rows_c), ("D", rows_d))}

    # Strong TruFor candidate sample-level details per arm (B/C/D).
    strong_trufor_details = {}
    dual_details = {}
    pim_event_details = {}
    rejection_details = {}
    pim_nonconfirm_details = {}
    misreference_details = {}
    low_probe_details = {}
    for arm, rows_map in (("B", by_b), ("C", by_c), ("D", by_d)):
        strong_trufor_details[arm] = []
        dual_details[arm] = []
        pim_event_details[arm] = []
        rejection_details[arm] = []
        pim_nonconfirm_details[arm] = []
        misreference_details[arm] = []
        low_probe_details[arm] = []
        for sid in order:
            r = rows_map[sid]
            edited = bool(sample_by_id[sid].get("mask_path"))
            if r.get("has_strong_trufor_candidate_15151"):
                strong_trufor_details[arm].append({
                    "sample_id": sid, "edited": edited,
                    "edited_label": "edited" if edited else "unedited",
                    "local_truth": r.get("local_truth"),
                    "final_verdict": r.get("verdict"),
                    "final_local": r.get("local_manipulation"),
                    "candidates": [
                        {"candidate_id": c.get("candidate_id"),
                         "bbox": c.get("bbox_normalized_1000"),
                         "trufor_response": c.get("trufor_region_response"),
                         "trufor_reliability": c.get("trufor_region_reliability"),
                         "pim_response": c.get("pim_region_response"),
                         "adopted_as_tampered": c.get("adopted_refined_15151"),
                         "controller_audit_adopted": c.get("adopted_as_tampered"),
                         "excluded_by_visible_structure": c.get(
                             "excluded_by_visible_structure_15151"),
                         "cited": c.get("cited_in_final_suspicious_regions"),
                         "cited_by_final_bbox": c.get(
                             "cited_by_final_bbox_15151"),
                         "outcome_class": c.get("outcome_class"),
                         "rejection_class": c.get("rejection_class")}
                        for c in (r.get("strong_trufor_candidates_15151") or [])],
                })
            for c in (r.get("strong_trufor_not_adopted_candidates_15151") or []):
                rejection_details[arm].append({
                    "sample_id": sid, "edited": edited,
                    "local_truth": r.get("local_truth"),
                    "candidate_id": c.get("candidate_id"),
                    "bbox": c.get("bbox_normalized_1000"),
                    "trufor_response": c.get("trufor_region_response"),
                    "trufor_reliability": c.get("trufor_region_reliability"),
                    "pim_response": c.get("pim_region_response"),
                    "final_local": c.get("final_local_manipulation"),
                    "outcome_class": c.get("outcome_class"),
                    "rejection_class": c.get("rejection_class"),
                    "specific_exclusion_rule_hit": c.get(
                        "existing_specific_exclusion_rule_hit"),
                    "excluded_by_visible_structure": c.get(
                        "excluded_by_visible_structure_15151"),
                    "controller_audit_adopted": c.get("adopted_as_tampered"),
                    "cited_by_final_bbox": c.get(
                        "cited_by_final_bbox_15151"),
                    "generic_visual_terms": c.get(
                        "generic_visual_terms_found_heuristic"),
                    "specific_structure_terms": c.get(
                        "specific_structure_terms_found_heuristic"),
                    "discussion_segments": c.get("discussion_segments_raw") or [],
                })
            for c in (r.get("dual_same_region_candidates_15151") or []):
                dual_details[arm].append({
                    "sample_id": sid, "edited": edited,
                    "local_truth": r.get("local_truth"),
                    "candidate_id": c.get("candidate_id"),
                    "bbox": c.get("bbox_normalized_1000"),
                    "trufor_response": c.get("trufor_region_response"),
                    "trufor_reliability": c.get("trufor_region_reliability"),
                    "pim_response": c.get("pim_region_response"),
                    "overlap": c.get("overlap"),
                    "adopted_as_tampered": c.get("adopted_refined_15151"),
                    "controller_audit_adopted": c.get("adopted_as_tampered"),
                    "excluded_by_visible_structure": c.get(
                        "excluded_by_visible_structure_15151"),
                    "final_local": c.get("final_local_manipulation"),
                    "outcome_class": c.get("outcome_class"),
                })
            pim_event_details[arm].extend(
                r.get("pim_candidate_events_15151") or [])
            pim_nonconfirm_details[arm].extend(
                r.get("pim_nonconfirmation_details_15151") or [])
            if int(r.get("misreference_suspect_count_15151") or 0) > 0:
                misreference_details[arm].append({
                    "sample_id": sid, "final_local": r.get("local_manipulation"),
                    "final_verdict": r.get("verdict"),
                    **(r.get("misreference_15151") or {}),
                })
            if r.get("low_probe_15151", {}).get("conflict_wording_sentences") or \
                    (r.get("low_probe_15151") or {}).get(
                        "low_probe_with_local_tampered"):
                low_probe_details[arm].append({
                    "sample_id": sid, **(r.get("low_probe_15151") or {})})

    rows_by_sid = {"A": by_a, "B": by_b, "C": by_c, "D": by_d}
    adoption_metrics = {}
    for arm in ("A", "B", "C", "D"):
        rows = {"A": rows_a, "B": rows_b, "C": rows_c, "D": rows_d}[arm]
        def _breakdown(pred):
            ed = sum(1 for r in rows if r.get("edited_15151") and pred(r))
            un = sum(1 for r in rows if not r.get("edited_15151") and pred(r))
            return {"edited": ed, "unedited": un, "total": ed + un}
        rej_counts = Counter()
        for sid in order:
            for c in rows_by_sid[arm][sid].get(
                    "strong_trufor_not_adopted_candidates_15151") or []:
                rej_counts[c.get("rejection_class")] += 1
        adoption_metrics[arm] = {
            "strong_trufor_samples": _breakdown(
                lambda r: bool(r.get("has_strong_trufor_candidate_15151"))),
            "strong_trufor_adopted_samples": _breakdown(
                lambda r: bool(r.get("strong_trufor_sample_adopted_15151"))),
            "strong_trufor_not_adopted_samples": _breakdown(
                lambda r: int(r.get("strong_trufor_not_adopted_count_15151") or 0)
                > 0),
            "strong_trufor_rejection_class_counts": dict(rej_counts),
            "strong_trufor_candidates_total": sum(
                int(r.get("strong_trufor_adopted_count_15151") or 0) +
                int(r.get("strong_trufor_not_adopted_count_15151") or 0)
                for r in rows),
            "strong_trufor_candidates_adopted": sum(
                int(r.get("strong_trufor_adopted_count_15151") or 0)
                for r in rows),
            "strong_trufor_candidates_not_adopted": sum(
                int(r.get("strong_trufor_not_adopted_count_15151") or 0)
                for r in rows),
            "dual_same_region_candidates": sum(
                int(r.get("dual_same_region_count_15151") or 0) for r in rows),
            "dual_same_region_adopted": sum(
                int(r.get("dual_same_region_adopted_count_15151") or 0)
                for r in rows),
            "pim_new_candidate_events": sum(
                int(r.get("pim_new_candidate_count_15151") or 0) for r in rows),
            "pim_new_candidate_adopted": sum(
                int(r.get("pim_new_candidate_adopted_count_15151") or 0)
                for r in rows),
            "pim_new_candidate_not_adopted": sum(
                int(r.get("pim_new_not_adopted_count_15151") or 0)
                for r in rows),
            "pim_localization_improved": sum(
                int(r.get("pim_localization_improved_count_15151") or 0)
                for r in rows),
            "pim_nonconfirmation_downgrade_suspects": sum(
                1 for r in rows
                if r.get("pim_nonconfirmation_downgrade_suspect_15151")),
            "misreference_suspect_samples": sum(
                1 for r in rows
                if int(r.get("misreference_suspect_count_15151") or 0) > 0),
            "misreference_suspect_events": sum(
                int(r.get("misreference_suspect_count_15151") or 0)
                for r in rows),
            "low_probe_conflict_wording_samples": sum(
                bool(r.get("low_probe_conflict_wording_15151")) for r in rows),
            "low_probe_local_tampered_conflict_samples": sum(
                bool(r.get("low_probe_local_tampered_conflict_15151"))
                for r in rows),
        }

    # Candidate-region adoption table (one row per candidate per arm B/C/D).
    candidate_rows = []
    for arm in ("B", "C", "D"):
        for sid in order:
            r = rows_by_sid[arm][sid]
            pim_event_by_cid = {
                e.get("candidate_id"): e
                for e in (r.get("pim_candidate_events_15151") or [])}
            for c in (r.get("candidate_records_15151") or []):
                ps = c.get("per_source_strength") or {}
                tf_s = ps.get("trufor") or {}
                pim_s = ps.get("pim") or {}
                pe = pim_event_by_cid.get(c.get("candidate_id")) or {}
                candidate_rows.append({
                    "arm": arm, "sample_id": sid,
                    "edited": bool(sample_by_id[sid].get("mask_path")),
                    "local_truth": r.get("local_truth"),
                    "candidate_id": c.get("candidate_id"),
                    "bbox_normalized_1000": c.get("bbox_normalized_1000"),
                    "expert_sources": c.get("expert_sources"),
                    "trufor_response": c.get("trufor_region_response"),
                    "trufor_reliability": c.get("trufor_region_reliability"),
                    "pim_response": c.get("pim_region_response"),
                    "trufor_strong": tf_s.get("strong_candidate"),
                    "pim_strong": pim_s.get("strong_candidate"),
                    "is_strong_candidate": c.get("is_strong_candidate"),
                    "two_local_experts_same_region_support": c.get(
                        "two_local_experts_same_region_support"),
                    "overlap_mask_iou": (c.get("overlap") or {}).get(
                        "mask_iou") if isinstance(c.get("overlap"), dict) else None,
                    "final_overall_verdict": c.get("final_overall_verdict"),
                    "final_local_manipulation": c.get(
                        "final_local_manipulation"),
                    "adopted_as_tampered": c.get("adopted_refined_15151"),
                    "controller_audit_adopted_as_tampered": c.get(
                        "adopted_as_tampered"),
                    "cited_by_final_bbox": c.get(
                        "cited_by_final_bbox_15151"),
                    "excluded_by_visible_structure": c.get(
                        "excluded_by_visible_structure_15151"),
                    "cited_in_final_suspicious_regions": c.get(
                        "cited_in_final_suspicious_regions"),
                    "referenced_in_final_text": c.get(
                        "referenced_in_final_text"),
                    "outcome_class": c.get("outcome_class"),
                    "rejection_class_if_strong_trufor_not_adopted": c.get(
                        "rejection_class"),
                    "pim_event_introduced_by": pe.get("introduced_by"),
                    "pim_event_pim_only": pe.get("pim_only"),
                    "pim_event_pim_trufor_bbox_iou": pe.get(
                        "pim_trufor_bbox_iou"),
                    "pim_event_area_ratio": pe.get("pim_to_trufor_area_ratio"),
                    "pim_event_adopted": pe.get("adopted_as_tampered"),
                    "pim_event_localization_improved": pe.get(
                        "localization_improved_vs_trufor"),
                    "pim_event_pim_bbox_gt_mask_iou": pe.get(
                        "pim_bbox_gt_mask_iou"),
                    "pim_event_trufor_bbox_gt_mask_iou": pe.get(
                        "trufor_bbox_gt_mask_iou"),
                })
    (OUT / "candidate_adoption_table.json").write_text(
        json.dumps(candidate_rows, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    with (OUT / "candidate_adoption_table.csv").open(
            "w", newline="", encoding="utf-8") as fh:
        fields = list(candidate_rows[0].keys()) if candidate_rows else [
            "arm", "sample_id", "candidate_id"]
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for cr in candidate_rows:
            w.writerow({k: old._json_safe_for_csv(v) for k, v in cr.items()})

    adoption_cases = {
        "schema": "deep_dual_14151_adoption_cases/1",
        "strong_trufor_by_sample": strong_trufor_details,
        "strong_trufor_rejections": rejection_details,
        "dual_same_region": dual_details,
        "pim_new_or_relocalized_candidates": pim_event_details,
        "pim_nonconfirmation_downgrade_details": {
            arm: [dict(x) for x in rows]
            for arm, rows in pim_nonconfirm_details.items()},
        "misreference_suspects": misreference_details,
        "low_probe_details": low_probe_details,
        "adoption_metrics": adoption_metrics,
    }
    (OUT / "adoption_cases.json").write_text(
        json.dumps(adoption_cases, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    # Clear-local-suspicion four from §14.148.
    clear_ids = [r["sample_id"] for r in first["rows"]
                 if r.get("triage") == "clear_local_suspicion"]
    clear_rows = []
    for sid in clear_ids:
        entry = {"sample_id": sid, "short": first_by_id[sid].get("short"),
                 "triage": first_by_id[sid].get("triage"),
                 "ideal_first_tool": first_by_id[sid].get("ideal_first_tool"),
                 "judgment_14148": first_by_id[sid].get("judgment"),
                 "basis_14148": first_by_id[sid].get("basis")}
        for arm, r in (("B", by_b[sid]), ("C", by_c[sid]), ("D", by_d[sid])):
            entry[arm] = {
                "first_tool": r.get("first_tool"),
                "suspected_region": (
                    r.get("suspected_region_info") or {}).get("raw"),
                "suspected_region_kind": (
                    r.get("suspected_region_info") or {}).get("kind"),
                "anomalies": (r.get("suspected_anomalies_info") or {}).get("raw"),
                "anomalies_kind": (
                    r.get("suspected_anomalies_info") or {}).get("kind"),
                "consistency": r.get("suspected_region_consistency"),
                "first_reason_state": r.get("first_call_reason_state"),
                "first_call_reason_consistent": r.get(
                    "first_call_reason_consistent"),
                "hypothesis": r.get("first_call_hypothesis"),
            }
        clear_rows.append(entry)

    # PIM necessity A-D comparison (offline labels from §14.148).
    nec_classes = {"A": [], "B": [], "C": [], "D": []}
    for sid, r in nec_by_id.items():
        if r.get("grade") in nec_classes:
            nec_classes[r["grade"]].append(sid)
    pim_necessity_cmp = {"classes": {}, "by_arm": {}}
    for cls, ids in nec_classes.items():
        class_entry = {"n": len(ids), "samples": ids,
                       "grade_definition": nec["grades"].get(cls),
                       "by_sample": []}
        for sid in ids:
            entry_s = {
                "sample_id": sid, "short": nec_by_id[sid].get("short"),
                "strategy": nec_by_id[sid].get("strategy"),
                "trigger": nec_by_id[sid].get("trigger"),
                "basis": nec_by_id[sid].get("basis"),
            }
            for arm, rmap in (("B", by_b), ("C", by_c), ("D", by_d)):
                r = rmap[sid]
                entry_s[arm] = {
                    "pim_called": r["pim_called"],
                    "pim_call_count": r.get("pim_call_count"),
                    "pim_proactive": r.get("pim_proactive_call_count"),
                    "pim_passive": r.get("pim_passive_call_count"),
                    "pim_reasons": r.get("pim_reasons"),
                }
            class_entry["by_sample"].append(entry_s)
        for arm, rows_map in (("B", by_b), ("C", by_c), ("D", by_d)):
            called = [sid for sid in ids if rows_map[sid]["pim_called"]]
            class_entry[f"{arm}_pim_called_n"] = len(called)
            class_entry[f"{arm}_pim_called_samples"] = called
            class_entry[f"{arm}_pim_proactive_n"] = sum(
                bool(rows_map[sid].get("pim_proactive_sample")) for sid in ids)
            class_entry[f"{arm}_pim_passive_n"] = sum(
                bool(rows_map[sid].get("pim_passive_sample")) for sid in ids)
        pim_necessity_cmp["classes"][cls] = class_entry
    pim_necessity_cmp["changed_samples"] = [
        {"sample_id": sid, "short": nec_by_id[sid].get("short"),
         "grade": nec_by_id[sid].get("grade"),
         "B_pim_called": by_b[sid]["pim_called"],
         "C_pim_called": by_c[sid]["pim_called"],
         "D_pim_called": by_d[sid]["pim_called"],
         "B_pim_proactive": by_b[sid].get("pim_proactive_call_count"),
         "C_pim_proactive": by_c[sid].get("pim_proactive_call_count"),
         "D_pim_proactive": by_d[sid].get("pim_proactive_call_count"),
         "B_pim_passive": by_b[sid].get("pim_passive_call_count"),
         "C_pim_passive": by_c[sid].get("pim_passive_call_count"),
         "D_pim_passive": by_d[sid].get("pim_passive_call_count")}
        for sid in order if (
            by_b[sid]["pim_called"] != by_d[sid]["pim_called"]
            or by_c[sid]["pim_called"] != by_d[sid]["pim_called"]
            or by_b[sid].get("pim_proactive_call_count") !=
            by_d[sid].get("pim_proactive_call_count")
            or by_c[sid].get("pim_proactive_call_count") !=
            by_d[sid].get("pim_proactive_call_count")
            or by_b[sid].get("pim_passive_call_count") !=
            by_d[sid].get("pim_passive_call_count")
            or by_c[sid].get("pim_passive_call_count") !=
            by_d[sid].get("pim_passive_call_count"))]

    # Protocol audit D.
    d_snaps = Counter()
    for rec in d_recs:
        for s in rec.get("investigation_snapshots") or []:
            d_snaps[s.get("node")] += 1
    protocol_audit = {
        "D_n": len(d_recs), "D_failed": len(failures),
        "state_consistent": sum(bool((rec.get("investigation_state") or {}).get(
            "consistency", {}).get("consistent")) for rec in d_recs),
        "protocol_violations_total": sum(
            int(rec.get("protocol_violations") or 0) for rec in d_recs),
        "early_verdict_protocol_violations": sum(
            int((rec.get("phase_protocol") or {}).get(
                "early_verdict_protocol_violations") or 0) for rec in d_recs),
        "verdict_phase_call_refusals": sum(
            int((rec.get("phase_protocol") or {}).get(
                "verdict_phase_call_refusals") or 0) for rec in d_recs),
        "verdict_phase_finish_refusals": sum(
            int((rec.get("phase_protocol") or {}).get(
                "verdict_phase_finish_refusals") or 0) for rec in d_recs),
        "budget_exhausted_samples": [
            r["sample_id"] for r in rows_d if
            r.get("halting_reason") == "budget_exhausted"
            or int(r.get("forced_conclusion_count") or 0) > 0],
        "protocol_failure_samples": [
            r["sample_id"] for r in rows_d if
            r.get("verdict_status") in ("no_parseable_conclusion",
                                        "verdict_validation_failed")],
        "verdict_validation_failed_samples": [
            r["sample_id"] for r in rows_d
            if r.get("verdict_validation_failed_flag")],
        "verdict_validation_failed_count": sum(
            bool(r.get("verdict_validation_failed_flag")) for r in rows_d),
        "synthesis_status_distribution": dict(Counter(
            r.get("synthesis_status") for r in rows_d)),
        "synthesis_completed": sum(
            r.get("synthesis_status") == "completed" for r in rows_d),
        "frozen_fields_preserved": sum(
            bool(r.get("frozen_fields_preserved")) for r in rows_d),
        "evidence_chain_preserved": sum(
            bool(r.get("evidence_chain_preserved")) for r in rows_d),
        "snapshot_node_counts": dict(d_snaps),
        "duplicate_skipped_call_requests": sum(sum(
            1 for t in (rec.get("phase_turn_records") or [])
            if t.get("call_outcome") == "duplicate_skipped")
            for rec in d_recs),
        "duplicate_skipped_samples": [
            rec["sample_id"] for rec in d_recs if any(
                t.get("call_outcome") == "duplicate_skipped"
                for t in (rec.get("phase_turn_records") or []))],
    }

    # Deltas.
    key_judgment = (
        "overall_correct", "overall_abstain", "real_fp", "fake_detected",
        "local_correct", "local_tampered_detected_edited", "local_fp_unedited",
        "local_edited_abstain", "local_unedited_abstain", "both_correct",
        "iou_bbox_mean_edited", "iou_pixel_mean_edited")
    key_auto = (
        "first_verdict_global_measured", "first_verdict_local_measured",
        "first_verdict_both_measured", "first_verdict_ge2_experts",
        "investigation_stage_autonomous_retests_total",
        "post_last_check_retests_total",
        "last_check_returns_to_investigation_total",
        "last_check_rewrite_only_total", "pure_verdict_rewrites_total",
        "finish_investigation_total", "pim_called",
        "pim_pre_verdict_calls_total", "pim_post_last_check_calls_total")
    key_cost = (
        "expert_calls_total", "model_turns_total", "format_retries_total",
        "truncated_calls_total", "protocol_violations_total",
        "input_tokens_total", "generated_tokens_total",
        "end_to_end_elapsed_s_mean", "end_to_end_elapsed_s_p95",
        "investigation_elapsed_s_mean", "synthesis_elapsed_s_mean",
        "peak_vram_gb_max")
    key_ext = (
        "first_call_reason_consistent_n",
        "concrete_anomaly_region_none_samples",
        "pre_first_formal_ge2_calls_n", "first_finish_after_1_call_n",
        "first_finish_after_2_calls_n", "pim_proactive_samples",
        "pim_passive_samples", "text_action_strict_contradictions_total",
        "text_action_planning_mismatches_total",
        "strong_trufor_sample_count", "strong_trufor_adopted_candidates",
        "strong_trufor_not_adopted_candidates",
        "dual_same_region_candidate_count",
        "dual_same_region_adopted_candidate_count",
        "pim_new_candidate_events", "pim_new_candidate_adopted",
        "pim_localization_improved",
        "pim_nonconfirmation_downgrade_suspect_samples",
        "misreference_suspect_samples", "misreference_suspect_events",
        "low_probe_conflict_wording_samples",
        "low_probe_local_tampered_conflict_samples")
    deltas = {}
    for label, left, right in (("C_to_D", "C", "D"), ("B_to_D", "B", "D"),
                               ("A_to_D", "A", "D")):
        deltas[label] = {}
        for k in key_judgment:
            deltas[label][f"judgment.{k}"] = _metric_delta(
                metrics[left].get(k), metrics[right].get(k))
        for k in key_auto:
            deltas[label][f"autonomy.{k}"] = _metric_delta(
                autonomy[left].get(k), autonomy[right].get(k))
        for k in key_cost:
            deltas[label][f"cost.{k}"] = _metric_delta(
                costs[left].get(k), costs[right].get(k))
        for k in key_ext:
            lv, rv = ext[left].get(k), ext[right].get(k)
            if isinstance(lv, list):
                lv, rv = len(lv), len(rv)
            deltas[label][f"ext.{k}"] = _metric_delta(lv, rv)

    # Cases JSON: focus + all label/correctness/pim changes.
    cases = []
    focus_set = set(FOCUS_IDS)
    def _add_case(sid, reason):
        base_case = _case_payload_4(
            sample_by_id[sid],
            {a: recs_by_arm[a].get(sid) for a in ("A", "B", "C", "D")},
            {"A": by_a[sid], "B": by_b[sid], "C": by_c[sid], "D": by_d[sid]},
            reason, include_raw=True)
        base_case["rating_14148"] = {
            "necessity": {k: nec_by_id.get(sid, {}).get(k) for k in
                          ("grade", "strategy", "trigger", "basis")},
            "first_call": {k: first_by_id.get(sid, {}).get(k) for k in
                           ("triage", "ideal_first_tool", "judgment", "basis")},
            "contribution": {k: contrib_by_id.get(sid, {}).get(k) for k in
                             ("grade", "pim_timing", "basis")},
        }
        for arm, r in (("B", by_b[sid]), ("C", by_c[sid]), ("D", by_d[sid])):
            base_case[f"analysis_{arm}"] = {
                "first_planning_fields": r.get("first_planning_fields"),
                "suspected_region_info": r.get("suspected_region_info"),
                "suspected_anomalies_info": r.get("suspected_anomalies_info"),
                "suspected_region_consistency": r.get(
                    "suspected_region_consistency"),
                "first_call_hypothesis": r.get("first_call_hypothesis"),
                "first_call_reason_state": r.get("first_call_reason_state"),
                "first_call_reason_consistent": r.get(
                    "first_call_reason_consistent"),
                "finish_events_detail": r.get("finish_events_detail"),
                "pim_calls_detail": r.get("pim_calls_detail"),
                "pim_proactive_call_count": r.get(
                    "pim_proactive_call_count"),
                "pim_passive_call_count": r.get("pim_passive_call_count"),
                "text_action_audit": r.get("text_action_audit"),
                "pre_first_formal_calls_count": r.get(
                    "pre_first_formal_calls_count"),
                "final_label_conflict": r.get("final_label_conflict"),
                "adoption": {
                    "has_strong_trufor_candidate": r.get(
                        "has_strong_trufor_candidate_15151"),
                    "strong_trufor_adopted_count": r.get(
                        "strong_trufor_adopted_count_15151"),
                    "strong_trufor_not_adopted_count": r.get(
                        "strong_trufor_not_adopted_count_15151"),
                    "strong_trufor_rejection_classes": r.get(
                        "strong_trufor_rejection_classes_15151"),
                    "strong_trufor_not_adopted_candidates": [
                        {"candidate_id": c.get("candidate_id"),
                         "bbox": c.get("bbox_normalized_1000"),
                         "trufor_response": c.get("trufor_region_response"),
                         "trufor_reliability": c.get(
                             "trufor_region_reliability"),
                         "pim_response": c.get("pim_region_response"),
                         "outcome_class": c.get("outcome_class"),
                         "rejection_class": c.get("rejection_class"),
                         "discussion_segments": (
                             c.get("discussion_segments_raw") or [])[:4]}
                        for c in (
                            r.get("strong_trufor_not_adopted_candidates_15151")
                            or [])],
                    "dual_same_region_count": r.get(
                        "dual_same_region_count_15151"),
                    "dual_same_region_adopted_count": r.get(
                        "dual_same_region_adopted_count_15151"),
                    "pim_candidate_events": r.get(
                        "pim_candidate_events_15151"),
                    "pim_nonconfirmation_details": r.get(
                        "pim_nonconfirmation_details_15151"),
                    "misreference": r.get("misreference_15151"),
                    "low_probe": r.get("low_probe_15151"),
                },
            }
        cases.append(base_case)

    for sid in FOCUS_IDS:
        _add_case(sid, FOCUS_REASONS.get(sid, "focus"))
    for sid in order:
        if sid in focus_set:
            continue
        if (by_c[sid]["verdict"], by_c[sid]["local_manipulation"]) != (
                by_d[sid]["verdict"], by_d[sid]["local_manipulation"]) or \
                by_c[sid]["overall_correct"] != by_d[sid]["overall_correct"] or \
                by_c[sid]["local_correct"] != by_d[sid]["local_correct"] or \
                by_c[sid]["pim_called"] != by_d[sid]["pim_called"]:
            _add_case(sid, "C→D 标签/正确性/PIM调用变化（非重点清单）")
    (OUT / "cases.json").write_text(
        json.dumps(cases, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Combined run_meta.
    status_payload = (load_json(D_DIR / "run_status.json")
                      if (D_DIR / "run_status.json").exists() else {})
    status_env = {
        k: (v.get("environment_before") or {})
        for k, v in (status_payload.get("results") or {}).items()
        if isinstance(v, dict)}
    combined_meta = {
        "schema": "deep_dual_investigation_14151_combined/1",
        "arm": "deep_dual_14151",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "n": len(d_recs), "failed": len(failures), "records": order,
        "runs": [{
            "dir": item["dir"], "arm": item["meta"].get("arm"),
            "started_at": item["meta"].get("started_at"),
            "finished_at": item["meta"].get("finished_at"),
            "n": item["meta"].get("n"), "failed": item["meta"].get("failed"),
            "sample_slice": item["meta"].get("sample_slice"),
            "environment": item["meta"].get("environment"),
        } for item in run_metas],
        "model": "Qwen3-VL-8B-Instruct",
        "model_revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
        "model_identity": (run_metas[-1]["meta"].get("model_identity")
                           if run_metas else {}),
        "request_mode": "deep", "tools": list(TOOLS),
        "decoding": "greedy", "inference_mode": "non-thinking",
        "dtype": "bfloat16", "max_new_tokens": 2048,
        "expert_call_budget": 5,
        "turn_budget": {"original": 6, "adjusted": 9, "delta": 3},
        "first_look": False, "last_check": True, "candidate_exclusion": True,
        "separated_phases": True, "switch_env": "FORENSIC_DEEP_SEPARATED_PHASES=1",
        "cache_dir": (run_metas[-1]["meta"].get("cache_dir")
                      if run_metas else None),
        "prompt_comparison": prompt_comp,
        "environment_pilot3": (run_metas[0]["meta"].get("environment")
                               if run_metas else {}),
        "environment_rest13": (run_metas[-1]["meta"].get("environment")
                               if run_metas else {}),
        "scheduler_environment_pilot3": status_env.get("pilot3") or {},
        "scheduler_environment_rest13": status_env.get("rest13") or {},
        "baseline_reference": {
            "A": "sft_data/deep_phased_investigation_14146_20261218/baseline_16.json (§14.141 main)",
            "B": "sft_data/deep_dual_investigation_14147_20261218/records.json (§14.147 dual-target)",
            "C": "sft_data/deep_dual_investigation_14150_20261219/records.json (§14.150 first-call/stopping)",
            "D": "§14.151 new pilot3 + rest13 runs",
        },
        "actual_user_request_verified": {
            "before_matches": prompt_comp.get(
                "actual_user_request_before_matches_new"),
            "after_matches": prompt_comp.get(
                "actual_user_request_after_matches_new"),
        },
    }
    (D_DIR / "run_meta.json").write_text(
        json.dumps(combined_meta, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    # Render summary/report/cases markdown.
    _rep = _load_module("analyze_deep_dual_151_report",
                        "scripts/analyze_deep_dual_151_report.py")
    _rep.OUT = OUT
    summary = _rep.render_all({
        "samples": samples, "order": order, "sample_by_id": sample_by_id,
        "metrics": metrics, "autonomy": autonomy, "extra_auto": extra_auto,
        "costs": costs, "ext": ext, "deltas": deltas,
        "adoption_metrics": adoption_metrics,
        "adoption_cases": adoption_cases,
        "candidate_rows": candidate_rows,
        "unified_audit": unified_audit,
        "protocol_audit": protocol_audit, "prompt_comp": prompt_comp,
        "ev_compact": ev_compact,
        "combined_meta": combined_meta, "run_metas": run_metas,
        "per_image": per_image, "cases": cases,
        "clear_rows": clear_rows, "clear_ids": clear_ids,
        "pim_necessity_cmp": pim_necessity_cmp,
        "nec": nec, "first": first,
        "by_a": by_a, "by_b": by_b, "by_c": by_c, "by_d": by_d,
        "failures": failures, "nec_by_id": nec_by_id,
        "first_by_id": first_by_id, "contrib_by_id": contrib_by_id,
    })
    print(f"done: {OUT / 'report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
