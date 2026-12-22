#!/usr/bin/env python3
"""§14.170 offline read-only audit analysis.

Reads existing §14.169 D1-60 and §14.166 A-200 records/traces (plus eight
historical §14.155 focus traces from the preserved branch) and produces
per-image audit records and CSV summaries.  Ground truth and masks are used
only *after* the read-only audit has been reconstructed, for evaluation.
No GPU, no model inference, and no writes to the source records.
"""
from __future__ import annotations

import argparse
import collections
import csv
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from eval200_14142_common import mask_data, regions_iou  # noqa: E402
from state_machine.candidate_policy import candidate_strength_assessment  # noqa: E402
from state_machine.investigation_audit import audit_from_trace  # noqa: E402
from state_machine.spatial_evidence_audit import _bbox_relation  # noqa: E402

D1_RECORDS = "sft_data/final_validation_budget_14169_20261222/stage3_60/D1/batch*/records.json"
D1_SAMPLES = "sft_data/final_validation_budget_14169_20261222/samples_60.json"
A_RECORDS = "sft_data/inference_acceleration_14166_20261221/A/batch*/records.json"
A_SAMPLES = "sft_data/inference_acceleration_14166_20261221/samples_200.json"
D1_CACHE = Path("/root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache")
A_CACHE = ROOT / "sft_data/five_dataset_200_20261208/cache"

HIST_COMMIT = "8c09384f"
HIST_RECORDS = "sft_data/deep_dual_investigation_14155_20261219/combined_60/records_60.json"
HIST_SAMPLES = "sft_data/deep_dual_investigation_14155_20261219/combined_60/samples_60.json"
FOCUS_KEYS = ("67476", "9e373e39", "62b0de4a", "eb_gen_026_bird",
              "836_sdv5_00039", "GLIDE_1000_200_06_600")

TRUFOR_WEIGHTS_SHA = "ac1d90e329a72e0d66e8665e123a19e94bfae3209c3ef8a4f9ca3b91578c7844"
PIM_WEIGHTS = Path("/root/autodl-tmp/third_party/pim/weights/ckpt.pth")
PIM_WEIGHTS_SHA_CACHED = "ee57e86d542f85552f628207c5a3ebc6c723aba30d693d68551ac7bf0a5b6882"

REASON_CODES = ("unmeasured", "measurement_failure", "tool_unavailable",
                "low_reliability", "conflicting_evidence", "ambiguous_response",
                "insufficient_coverage", "budget_exhausted", "format_failure",
                "other")
UPPER_CATEGORIES = ("unfinished_investigation", "insufficient_evidence",
                    "conflicting_evidence", "system_execution_failure", "unknown")
ASSESSMENTS = ("reasonable_abstention", "worth_further_investigation",
               "strong_evidence_not_adopted", "engineering_issue", "unknown")

NEG_ABSENCE_RE = re.compile(
    r"(?:无法|不能|难以)(?:确认|证明|判断|排除|断定).{0,8}"
    r"(?:不存在|没有|不是编辑|未篡改|非编辑|未被篡改)|"
    r"无法排除.{0,6}(?:编辑|篡改|局部)")
# Text cue for conflating "cannot confirm an edit exists" with "cannot
# confirm no edit exists" after a complete measurement: model acknowledges
# weak/absent local response or missing explanation yet still outputs Uncertain.
CONFLATION_TEXT_RE = re.compile(
    r"(?:无|没有|未发现).{0,14}(?:强|明显|有效)?(?:局部)?(?:响应|候选|编辑|篡改|异常)"
    r".{0,60}(?:Uncertain|不确定|无法确认|仍为)|"
    r"无具体.{0,20}(?:结构|物体|边界|文字|水印).{0,30}(?:解释|说明)"
    r".{0,90}(?:Uncertain|不确定)|"
    r"(?:无法|不能|难以)(?:确认|判断|确定).{0,10}是否存在|"
    r"(?:未测量|尚未测量|未调用|没有调用).{0,14}(?:pim|PIM)"
    r".{0,90}(?:Uncertain|不确定|无法确认|排除|不足以)|"
    r"(?:无|没有|未见|未发现).{0,16}(?:明确|可见|具体)?(?:编辑|篡改)"
    r"(?:证据|痕迹).{0,90}(?:Uncertain|不确定)", re.I)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def _cache_keys(record: dict, pim_sha: str) -> tuple[str, str]:
    img = cv2.imread(str(record["path"]))
    if img is None:
        return "", ""
    raw = np.ascontiguousarray(img).tobytes()
    d = hashlib.sha256()
    d.update(raw); d.update(b"|"); d.update(TRUFOR_WEIGHTS_SHA.encode())
    d.update(b"|trufor-v1|trufor_ph3|0.5")
    tr = d.hexdigest()[:24]
    d = hashlib.sha256()
    d.update(raw); d.update(b"|"); d.update(pim_sha.encode())
    d.update(b"|pim-v1|0.5")
    pi = d.hexdigest()[:24]
    return tr, pi


def _load_json(path: str):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def _load_records(patterns: str) -> list[dict]:
    out = []
    for path in sorted(glob.glob(patterns)):
        out.extend(_load_json(path))
    return out


def _short(text, n=600):
    value = str(text or "")
    return value if len(value) <= n else value[:n] + "…"


def _bbox_hit_mask(bbox_norm, mask) -> tuple[bool, float]:
    if not mask or not isinstance(bbox_norm, (list, tuple)) or len(bbox_norm) != 4:
        return False, 0.0
    ri = regions_iou([{"bbox": bbox_norm}], mask)
    return bool(ri.get("hit")), float(ri.get("iou_bbox") or 0.0)


def _regions_hit_mask(regions, mask) -> tuple[bool, float]:
    if not mask or not regions:
        return False, 0.0
    ri = regions_iou(regions, mask)
    return bool(ri.get("hit")), float(ri.get("iou_bbox") or 0.0)


def _overlap_fraction(a, b) -> float:
    rel = _bbox_relation(a, b) or {}
    return float(rel.get("iou") or 0.0)


def _final_local_regions(record: dict, trace: dict) -> list[dict]:
    fv = trace.get("final_verdict") if isinstance(trace.get("final_verdict"), dict) else {}
    regs = fv.get("suspicious_regions")
    if regs is None:
        regs = record.get("suspicious_regions") or []
    return regs if isinstance(regs, list) else []


def _positive_watermark(text: str) -> bool:
    value = str(text or "")
    pattern = re.compile(
        r"(?:带有|包含|存在|出现|清晰可见|可见|为|是|位于|属于|与|和|"
        r"重合|解释为|可解释为|排除为|作为).{0,16}"
        r"(?:水印|watermark|logo|ImagenSR|Imagen)|"
        r"(?:水印|watermark|logo|ImagenSR|Imagen).{0,12}"
        r"(?:位置|处|区域|重合)|"
        r"(?:水印|watermark|logo)[“\"']", re.I)
    for match in pattern.finditer(value):
        window = value[max(0, match.start() - 16):match.end() + 4]
        if re.search(r"无|没有|未见|未发现|不存在|非内容|不是|不含", window):
            continue
        return True
    return False

def _rationale_primary(text: str) -> str:
    """Coarse primary rationale category for report tables (heuristic)."""
    value = str(text or "")
    if _positive_watermark(value):
        return "watermark"
    if re.search(r"生成过程|生成纹理|AI生成|卡通|合成纹理", value, re.I):
        return "generative_texture"
    natural_pattern = re.compile(
        r"自然(?:结构|纹理|图像|背景|模糊|岩石|口鼻|边缘|存在)|"
        r"自然模糊|模糊|压缩|岩石|毛发|羽毛|书脊|反光|反射|阴影|"
        r"衣物|珊瑚|抗议人群|真实拍摄|自然")
    for match in natural_pattern.finditer(value):
        window = value[max(0, match.start() - 12):match.end() + 4]
        if re.search(r"无|没有|未见|未发现|非|不存在|缺少", window):
            continue
        return "natural_structure"
    if re.search(r"无其他局部工具|无其他.{0,12}支持|不重叠|无同区|未复现|"
                 r"不能否定|未被.{0,12}解释|未达到强候选|无具体结构|"
                 r"无具体.*可解释|无具体结构", value):
        return "unexplained_or_vague_exclusion"
    if re.search(r"风格|绘画|生成", value, re.I):
        return "generative_texture"
    return "other_non_target"


def _local_fp_source_primary(row: dict, text: str) -> str:
    if _positive_watermark(text):
        return "watermark"
    whole = str(row.get("truth_whole_image_generation") or "")
    if whole == "AI-generated":
        return "generative_texture"
    if re.search(r"自然|反光|反射|边缘|模糊|压缩|阴影|高光|真实拍摄|人物|面部", text):
        return "natural_structure"
    return "other_non_target"


def _reason_categories_from_text(text: str) -> str:
    value = str(text or "").lower()
    buckets = []
    if re.search(r"水印|watermark|logo|标志|文字|文本|timestamp", value):
        buckets.append("watermark")
    if re.search(r"语义扩展|语义范围|同一物体|完整物体|整个物体|扩展到|完整轮廓|"
                 r"semantic expansion|same object|whole object", value):
        buckets.append("semantic_expansion")
    if re.search(r"生成纹理|扩散|扩散模型|生成器|ai生成.{0,8}纹理|合成纹理|"
                 r"generative texture|gan|diffusion", value):
        buckets.append("generative_texture")
    if re.search(r"自然结构|自然纹理|树叶|叶片|枝条|草丛|背景|阴影|反光|高光|"
                 r"压缩|模糊|噪声|边缘|重复纹理|纹理|光照|水面|sky|tree|leaf|"
                 r"compression|blur|natural structure|texture", value):
        buckets.append("natural_structure")
    if re.search(r"低可靠|可靠性|不可靠|置信度|low reliability|unreliable", value):
        buckets.append("low_reliability")
    if not buckets:
        return "other_non_target"
    return "+".join(buckets)


def _find_feedback_events(audit: dict) -> list[dict]:
    return [e for e in audit.get("investigation_events") or []
            if e.get("kind") == "feedback"]


def _pim_token(evidence_chain: list[dict]) -> dict | None:
    for token in evidence_chain or []:
        if not isinstance(token, dict):
            continue
        if (str(token.get("call_id") or "").lower() == "pim"
                or "pim" in str(token.get("source") or "").lower()):
            return token
    return None


def _trufor_token(evidence_chain: list[dict]) -> dict | None:
    for token in evidence_chain or []:
        if not isinstance(token, dict):
            continue
        if (str(token.get("call_id") or "").lower() == "trufor"
                or "trufor" in str(token.get("source") or "").lower()):
            return token
    return None


def _probe_score(record: dict) -> float | None:
    val = record.get("probe_score")
    return float(val) if isinstance(val, (int, float)) else None


def _cache_map_metrics(record: dict, cache_dir: Path, keys: tuple[str, str],
                       mask, pim_sha: str) -> dict:
    tr_key, pi_key = keys
    tr_path = cache_dir / "trufor_raw" / tr_key / "result.npz"
    pi_path = cache_dir / "pim_raw" / pi_key / "map.npz"
    out = {
        "cache_trufor_available": bool(tr_path.exists()),
        "cache_pim_available": bool(pi_path.exists()),
        "cache_pim_high_fraction": None,
        "cache_pim_peak": None,
        "cache_pim_high_bbox_1000": None,
        "cache_pim_hits_true_mask": None,
        "cache_pim_high_in_mask_fraction": None,
        "cache_pim_potential_value": "unknown_no_cache",
    }
    if not pi_path.exists():
        return out
    try:
        arr = np.load(pi_path)["map_uint8"].astype(np.float32) / 255.0
    except Exception:  # noqa: BLE001
        return out
    # Resize to original image size when available so mask comparison is aligned.
    try:
        img = cv2.imread(str(record["path"]))
        if img is not None and arr.shape[:2] != img.shape[:2]:
            arr = cv2.resize(arr, (img.shape[1], img.shape[0]),
                             interpolation=cv2.INTER_LINEAR)
    except Exception:  # noqa: BLE001
        pass
    high = arr >= 0.5
    out["cache_pim_high_fraction"] = round(float(high.mean()), 6)
    out["cache_pim_peak"] = round(float(arr.max()), 6) if arr.size else None
    if high.any():
        ys, xs = np.where(high)
        h, w = arr.shape[:2]
        bb = [int(round(ys.min() / max(1, h) * 1000)),
              int(round(xs.min() / max(1, w) * 1000)),
              int(round(ys.max() / max(1, h) * 1000)),
              int(round(xs.max() / max(1, w) * 1000))]
        out["cache_pim_high_bbox_1000"] = bb
        if mask:
            width, height, mask_pixels, truth_bbox = mask
            if arr.shape[:2] == (height, width):
                inside = float((high & mask_pixels).sum() / max(1, high.sum()))
                out["cache_pim_high_in_mask_fraction"] = round(inside, 6)
                hit = bool(inside >= 0.1 or _bbox_hit_mask(bb, mask)[0])
                out["cache_pim_hits_true_mask"] = hit
    else:
        if mask:
            out["cache_pim_hits_true_mask"] = False
    # Potential category relative to truth/mask, computed offline from map only.
    hit = out.get("cache_pim_hits_true_mask")
    high_resp = (out["cache_pim_high_fraction"] or 0.0) > 0.0
    if not high_resp:
        out["cache_pim_potential_value"] = "no_high_response"
    elif hit:
        out["cache_pim_potential_value"] = "cache_true_edit_hit"
    elif mask is not None:
        out["cache_pim_potential_value"] = "cache_high_response_not_on_true_edit"
    else:
        out["cache_pim_potential_value"] = "cache_high_response_no_mask"
    return out


def _label_truth(sample: dict) -> tuple[str, str, bool]:
    truth_overall = sample.get("label")
    truth_local = sample.get("local_manipulation") or (
        "Tampered" if sample.get("mask_path") else "Not tampered")
    edited = truth_local == "Tampered"
    return str(truth_overall), str(truth_local), edited


def _dim_status(audit: dict, dimension: str) -> tuple[str, str]:
    targets = audit.get("investigation_targets") or {}
    key = "overall_truth" if dimension == "overall" else "local_editing"
    t = targets.get(key) or {}
    return str(t.get("status") or "unknown"), str(t.get("status_detail") or "unknown")


def _assessment_for(audit: dict, record: dict, dimension: str,
                    truth_overall: str, truth_local: str) -> tuple[str, bool, bool]:
    ab = (audit.get("abstention_reasons") or {}).get(dimension) or {}
    if not ab.get("label_uncertain"):
        return "not_abstained", False, False
    if ab.get("system_execution_failure"):
        return "engineering_issue", False, False
    status, detail = _dim_status(audit, dimension)
    ea = audit.get("evidence_audit") or {}
    spatial = audit.get("spatial_evidence_audit") or {}
    summary = spatial.get("summary") or {}
    raw = str(ab.get("raw_text_excerpt") or "")
    if dimension == "local":
        strong = bool(ea.get("strong_local_candidate_present"))
        truth_negative = truth_local != "Tampered"
        reason_codes = {r.get("code") for r in ab.get("reasons") or []}
        has_strong_not_adopted = bool(summary.get("strong_candidate_not_adopted_n"))
        conflation = bool(
            status == "Measured" and not strong
            and (CONFLATION_TEXT_RE.search(raw) or NEG_ABSENCE_RE.search(raw)))
        if strong and (has_strong_not_adopted or ab.get("final_label") != "Tampered"):
            return "strong_evidence_not_adopted", conflation, False
        conservative = bool(
            status == "Measured" and not strong and truth_negative
            and (conflation or ((reason_codes & {"ambiguous_response", "other",
                                                 "insufficient_coverage"})
                                and not (reason_codes & {"low_reliability",
                                                         "conflicting_evidence"}))))
        if status == "Measured":
            if truth_negative:
                return "reasonable_abstention", conflation, conservative
            return "worth_further_investigation", conflation, False
        if status == "Unmeasured":
            return "worth_further_investigation", conflation, False
        if status == "Unavailable":
            return "reasonable_abstention", conflation, False
        return "unknown", conflation, False
    else:
        # Overall dimension.
        conflation = bool(
            status == "Measured"
            and (CONFLATION_TEXT_RE.search(raw) or NEG_ABSENCE_RE.search(raw)))
        if status == "Measured":
            if truth_overall == "Fake":
                return "worth_further_investigation", conflation, False
            return "reasonable_abstention", conflation, False
        if status == "Unmeasured":
            return "worth_further_investigation", conflation, False
        if status == "Unavailable":
            return "reasonable_abstention", conflation, False
        return "unknown", conflation, False


def build_image_row(audit: dict, record: dict, sample: dict, audit_set: str,
                    mask, cache_info: dict, offline_s: float,
                    record_size: int, audit_size: int) -> dict:
    truth_overall, truth_local, edited = _label_truth(sample)
    verdict = record.get("verdict")
    local = record.get("local_manipulation") or "Uncertain"
    ev = _find_feedback_events(audit)
    events = audit.get("investigation_events") or []
    requests = [e for e in events if e.get("kind") == "expert_request"]
    measurements = [e for e in events if e.get("kind") == "expert_measurement"]
    failures = [e for e in events if e.get("kind") == "expert_failure"]
    triggers = collections.Counter(str(e.get("trigger") or "unknown") for e in requests)
    feedback_kinds = collections.Counter(str(e.get("feedback_kind") or "unknown")
                                         for e in ev)
    tl = ((audit.get("investigation_state") or {}).get("timeline_summary") or {})
    request_trigger_counts = collections.Counter({
        str(k): int(v) for k, v in (tl.get("request_trigger_counts") or {}).items()})
    request_status_counts = collections.Counter({
        str(k): int(v) for k, v in (tl.get("request_status_counts") or {}).items()})
    fva = audit.get("first_verdict_attempt") or {}
    fva_local_status = ((fva.get("local_investigation") or {}).get("status")
                        if fva else None)
    fva_global_status = ((fva.get("global_investigation") or {}).get("status")
                         if fva else None)
    fva_remaining = fva.get("remaining_available_tools") or {}
    fva_available_local = fva_remaining.get("local") or []
    fva_available_global = fva_remaining.get("global") or []
    first_premature = bool(
        fva and ((fva_global_status != "Measured" and fva_available_global)
                 or (fva_local_status != "Measured" and fva_available_local)))
    final_ga_status, final_ga_detail = _dim_status(audit, "overall")
    final_la_status, final_la_detail = _dim_status(audit, "local")
    ea = audit.get("evidence_audit") or {}
    spatial = audit.get("spatial_evidence_audit") or {}
    ssum = spatial.get("summary") or {}
    findings = spatial.get("findings") or []
    finding_codes = [f.get("code") for f in findings if isinstance(f, dict)]
    ab = audit.get("abstention_reasons") or {}
    abs_overall = ab.get("overall") or {}
    abs_local = ab.get("local") or {}
    assess_overall, confl_o, cons_o = _assessment_for(
        audit, record, "overall", truth_overall, truth_local)
    assess_local, confl_l, cons_l = _assessment_for(
        audit, record, "local", truth_overall, truth_local)
    overall_correct = ("correct" if verdict == truth_overall else
                       "abstain" if verdict not in ("Real", "Fake", "Uncertain") or
                       verdict == "Uncertain" else "error")
    local_correct = ("correct" if local == truth_local else
                     "abstain" if local == "Uncertain" else "error")
    # first -> final changes/gains
    fv_verdict = fva.get("verdict")
    fv_local = fva.get("local_manipulation")
    overall_changed = bool(fva and fv_verdict != verdict)
    local_changed = bool(fva and fv_local != local)
    def _gain(first, final, truth):
        def status(x):
            if x == truth:
                return "correct"
            if x == "Uncertain":
                return "abstain"
            return "error"
        return status(first) != status(final) and status(final) == "correct"
    overall_gain = _gain(fv_verdict, verdict, truth_overall) if fva else False
    local_gain = _gain(fv_local, local, truth_local) if fva else False
    pim_called = bool(record.get("pim_called")) or any(
        str(m.get("tool") or "").lower() == "pim" for m in measurements)
    call_tools = [str(m.get("tool") or "").lower() for m in measurements]
    trufor_called = "trufor" in call_tools
    call_after_first = [m for m in measurements
                        if fva and int(m.get("turn") or 0) > int(fva.get("turn") or 0)]
    calls_after_both_measured = 0
    calls_when_local_already_measured = 0
    for req in requests:
        sb = req.get("state_before") or {}
        gs = (sb.get("global_investigation") or {}).get("status")
        ls = (sb.get("local_investigation") or {}).get("status")
        if gs == "Measured" and ls == "Measured":
            calls_after_both_measured += 1
        if ls == "Measured":
            calls_when_local_already_measured += 1
    redundant_calls = sum(1 for e in events
                          if e.get("kind") in ("duplicate_call_skipped",))
    # Over-investigation proxy: an extra call after both dimensions have a
    # valid measurement, or a duplicate skipped call.
    over_investigation = bool(calls_after_both_measured > 0 or redundant_calls > 0)
    remaining_final = {
        "overall": ((audit.get("investigation_targets") or {}).get(
            "overall_truth") or {}).get("remaining_available_experts"),
        "local": ((audit.get("investigation_targets") or {}).get(
            "local_editing") or {}).get("remaining_available_experts"),
    }
    reasons_o = ";".join(r.get("code") for r in abs_overall.get("reasons") or [])
    reasons_l = ";".join(r.get("code") for r in abs_local.get("reasons") or [])
    subs_o = ";".join(r.get("code") for r in abs_overall.get("subreasons") or [])
    subs_l = ";".join(r.get("code") for r in abs_local.get("subreasons") or [])
    row = {
        "audit_set": audit_set,
        "sample_id": record.get("sample_id"),
        "dataset": sample.get("dataset"),
        "group": sample.get("group"),
        "variant": sample.get("variant"),
        "truth_label": truth_overall,
        "truth_whole_image_generation": sample.get("whole_image_generation"),
        "truth_local": truth_local,
        "truth_edited": edited,
        "verdict": verdict,
        "local_manipulation": local,
        "overall_outcome": overall_correct,
        "local_outcome": local_correct,
        "overall_correct": overall_correct == "correct",
        "local_correct": local_correct == "correct",
        "first_tool": record.get("first_tool") or next(
            (e.get("tool") for e in requests if e.get("trigger") == "first_call"),
            None),
        "executed_order": "|".join(str(x) for x in (record.get("executed_order") or [])),
        "executed_order_json": json.dumps(record.get("executed_order") or [],
                                          ensure_ascii=False),
        "expert_calls": record.get("expert_calls"),
        "model_turns": record.get("model_turns"),
        "halting_reason": record.get("halting_reason"),
        "verdict_status": record.get("verdict_status"),
        "format_retries": record.get("format_retries"),
        "verdict_validation_failed": bool(record.get("verdict_validation_failed")),
        "evidence_check_status": record.get("evidence_check_status"),
        "probe_score": record.get("probe_score"),
        "trufor_score": record.get("trufor_score"),
        "suspicious_regions_count": len(record.get("suspicious_regions") or []),
        "synthesis_status": record.get("synthesis_status"),
        "global_status": final_ga_status,
        "global_status_detail": final_ga_detail,
        "local_status": final_la_status,
        "local_status_detail": final_la_detail,
        "global_measured": final_ga_status == "Measured",
        "local_measured": final_la_status == "Measured",
        "evidence_sufficiency": "unknown",
        "first_verdict_present": bool(fva),
        "first_verdict_turn": fva.get("turn"),
        "first_verdict_verdict": fv_verdict,
        "first_verdict_local": fv_local,
        "first_verdict_global_status": fva_global_status,
        "first_verdict_local_status": fva_local_status,
        "first_verdict_evidence_count": fva.get("evidence_count"),
        "first_verdict_remaining_local_tools": "|".join(fva_available_local),
        "first_verdict_remaining_global_tools": "|".join(fva_available_global),
        "first_verdict_premature_with_tools_remaining": first_premature,
        "final_unfinished_with_tools_remaining": bool(
            (verdict == "Uncertain" and final_ga_status != "Measured"
             and remaining_final.get("overall"))
            or (local == "Uncertain" and final_la_status != "Measured"
                and remaining_final.get("local"))),
        "requests_first_call_n": triggers.get("first_call", 0),
        "requests_proactive_n": triggers.get("proactive_investigation", 0),
        "requests_proactive_pre_verdict_n": triggers.get(
            "proactive_investigation", 0),
        "requests_post_verdict_autonomous_n": triggers.get(
            "post_verdict_autonomous", 0),
        "requests_autonomous_total_n": (
            triggers.get("proactive_investigation", 0)
            + triggers.get("post_verdict_autonomous", 0)),
        "requests_passive_review_n": (
            triggers.get("last_check_retest", 0)
            + triggers.get("correction_retest", 0)),
        "requests_last_check_retest_n": triggers.get("last_check_retest", 0),
        "requests_correction_retest_n": triggers.get("correction_retest", 0),
        "requests_fast_real_review_retest_n": triggers.get(
            "fast_real_review_retest", 0),
        "requests_unknown_attribution_n": triggers.get("unknown_attribution", 0),
        "requests_post_feedback_n": triggers.get("unknown_attribution", 0),
        "requests_last_check_triggered_n": triggers.get("last_check_retest", 0),
        "requests_executed_n": request_status_counts.get("executed", 0),
        "requests_failed_n": request_status_counts.get("failed", 0),
        "requests_unexecuted_n": request_status_counts.get("unexecuted", 0),
        "unavailable_tool_requests_n": sum(
            1 for e in events if e.get("kind") == "unavailable_tool_request"),
        "request_trigger_counts_json": json.dumps(
            dict(request_trigger_counts), ensure_ascii=False),
        "request_status_counts_json": json.dumps(
            dict(request_status_counts), ensure_ascii=False),
        "measurements_n": len(measurements),
        "failures_n": len(failures),
        "duplicate_calls_skipped_n": redundant_calls,
        "calls_after_first_verdict_n": len(call_after_first),
        "calls_after_both_dimensions_measured_n": calls_after_both_measured,
        "calls_when_local_already_measured_n": calls_when_local_already_measured,
        "first_verdict_unmeasured_but_definite": bool(
            fva and fva_local_status != "Measured"
            and fv_local in ("Tampered", "Not tampered")),
        "over_investigation_proxy": over_investigation,
        "feedback_events_n": len(ev),
        "feedback_last_check_n": sum(v for k, v in feedback_kinds.items()
                                      if k.startswith("last_check")),
        "feedback_validation_n": feedback_kinds.get("validation_feedback", 0),
        "feedback_format_n": feedback_kinds.get("format_correction_feedback", 0),
        "feedback_closing_gap_n": feedback_kinds.get("closing_gap_feedback", 0),
        "feedback_tool_failure_n": feedback_kinds.get("tool_failure_feedback", 0),
        "feedback_evidence_check_n": feedback_kinds.get("evidence_check_feedback", 0),
        "feedback_investigation_state_n": feedback_kinds.get(
            "investigation_state_note", 0),
        "feedback_evidence_interpretation_n": feedback_kinds.get(
            "evidence_interpretation_hint", 0),
        "feedback_unavailable_tool_n": feedback_kinds.get(
            "unavailable_tool_feedback", 0),
        "feedback_duplicate_call_n": feedback_kinds.get(
            "duplicate_call_feedback", 0),
        "feedback_fast_real_review_n": feedback_kinds.get(
            "fast_real_review_feedback", 0),
        "feedback_other_n": sum(
            v for k, v in feedback_kinds.items()
            if k not in (
                "validation_feedback", "format_correction_feedback",
                "closing_gap_feedback", "tool_failure_feedback",
                "evidence_check_feedback", "investigation_state_note",
                "evidence_interpretation_hint", "unavailable_tool_feedback",
                "duplicate_call_feedback", "fast_real_review_feedback")
            and not k.startswith("last_check")),
        "feedback_kinds_json": json.dumps(dict(feedback_kinds), ensure_ascii=False),
        "overall_changed_first_to_final": overall_changed,
        "local_changed_first_to_final": local_changed,
        "overall_gain_first_to_final": overall_gain,
        "local_gain_first_to_final": local_gain,
        "overall_abstain": verdict == "Uncertain",
        "local_abstain": local == "Uncertain",
        "overall_active_abstention": bool(abs_overall.get("model_active_abstention")),
        "local_active_abstention": bool(abs_local.get("model_active_abstention")),
        "overall_system_failure": bool(abs_overall.get("system_execution_failure")),
        "local_system_failure": bool(abs_local.get("system_execution_failure")),
        "system_execution_occurred": bool(
            abs_overall.get("system_execution_occurred")
            or abs_local.get("system_execution_occurred")),
        "system_execution_caused_abstention": bool(
            abs_overall.get("system_execution_caused_abstention")
            or abs_local.get("system_execution_caused_abstention")),
        "overall_primary_reason": abs_overall.get("primary_reason"),
        "local_primary_reason": abs_local.get("primary_reason"),
        "overall_upper_category": abs_overall.get("upper_category"),
        "local_upper_category": abs_local.get("upper_category"),
        "overall_reasons": reasons_o,
        "local_reasons": reasons_l,
        "overall_subreasons": subs_o,
        "local_subreasons": subs_l,
        "overall_forced_by_budget": bool(abs_overall.get("forced_by_budget")),
        "local_forced_by_budget": bool(abs_local.get("forced_by_budget")),
        "overall_assessment": assess_overall,
        "local_assessment": assess_local,
        "overall_conflation_suspected": confl_o,
        "local_conflation_suspected": confl_l,
        "overall_conservative_suspected": cons_o,
        "local_conservative_suspected": cons_l,
        "overall_remaining_tools": "|".join(remaining_final.get("overall") or []),
        "local_remaining_tools": "|".join(remaining_final.get("local") or []),
        "strong_local_candidate_present": bool(ea.get("strong_local_candidate_present")),
        "strong_trufor_candidate_present": bool(ea.get("strong_trufor_candidate_present")),
        "strong_pim_candidate_present": bool(ea.get("strong_pim_candidate_present")),
        "dual_same_region_present": bool(ea.get("dual_same_region_present")),
        "high_response_low_reliability_present": bool(
            ea.get("high_response_low_reliability_present")),
        "low_response_present": bool(ea.get("low_response_present")),
        "local_experts_conflict": bool(ea.get("local_experts_conflict")),
        "trufor_measured": bool(ea.get("trufor_measured")),
        "pim_measured": bool(ea.get("pim_measured")),
        "probe_measured": bool(ea.get("probe_measured")),
        "actual_trufor_called": trufor_called,
        "actual_pim_called": pim_called,
        "actual_dual_local_experts_called": bool(trufor_called and pim_called),
        "cache_trufor_available": cache_info.get("cache_trufor_available"),
        "cache_pim_available": cache_info.get("cache_pim_available"),
        "shared_cache_both_experts_measured": bool(
            cache_info.get("cache_trufor_available")
            and cache_info.get("cache_pim_available")),
        "spatial_finding_codes": "|".join(sorted(set(finding_codes))),
        "spatial_n_findings": len(findings),
        "spatial_n_defect": ssum.get("n_defect", 0),
        "spatial_n_suspect": ssum.get("n_suspect", 0),
        "spatial_n_explained": ssum.get("n_explained", 0),
        "spatial_n_fact": ssum.get("n_fact", 0),
        "spatial_strong_candidate_not_adopted_n": ssum.get(
            "strong_candidate_not_adopted_n", 0),
        "spatial_requested_region_low_n": ssum.get("requested_region_low_n", 0),
        "spatial_semantic_expansion_explained_n": ssum.get(
            "semantic_expansion_explained_n", 0),
        "spatial_dual_non_strong_same_region_adopted_n": ssum.get(
            "dual_non_strong_same_region_adopted_n", 0),
        "audit_notes_n": len(audit.get("audit_notes") or []),
        "audit_notes": "|".join(str(x) for x in (audit.get("audit_notes") or [])),
        "record_size_bytes": record_size,
        "audit_size_bytes": audit_size,
        "offline_audit_s": round(offline_s, 6),
    }
    return row


def build_spatial_rows(audit: dict, row_base: dict) -> list[dict]:
    spatial = audit.get("spatial_evidence_audit") or {}
    out = []
    for f in spatial.get("findings") or []:
        if not isinstance(f, dict):
            continue
        rel = f.get("relation") or {}
        if not isinstance(rel, dict):
            rel = {}
        row = {
            "audit_set": row_base["audit_set"],
            "sample_id": row_base["sample_id"],
            "dataset": row_base["dataset"],
            "truth_label": row_base["truth_label"],
            "truth_local": row_base["truth_local"],
            "verdict": row_base["verdict"],
            "local_manipulation": row_base["local_manipulation"],
            "finding_code": f.get("code") or f.get("finding_code"),
            "audit_status": f.get("audit_status") or f.get("status"),
            "severity": f.get("severity"),
            "citation_issue_type": f.get("citation_issue_type"),
            "candidate_id": f.get("candidate_id"),
            "evidence_id": f.get("evidence_id") or ",".join(
                str(x) for x in (f.get("evidence_ids") or []) if x),
            "bbox": json.dumps(f.get("bbox") or f.get("bbox_normalized_1000")
                               or f.get("requested_bbox"), ensure_ascii=False),
            "candidate_bbox": json.dumps(f.get("candidate_bbox"), ensure_ascii=False),
            "relation_iou": rel.get("iou"),
            "relation_intersection_area": rel.get("intersection_area"),
            "relation_candidate_inside_fraction": rel.get("candidate_inside_fraction"),
            "relation_region_inside_fraction": rel.get("region_inside_fraction"),
            "why": f.get("why"),
            "model_exclusion_excerpt": _short(
                f.get("model_exclusion_excerpt"), 800),
            "rationale_primary": (
                _rationale_primary(str(f.get("model_exclusion_excerpt") or ""))
                if (f.get("code") or f.get("finding_code")) ==
                "strong_candidate_not_adopted" else None),
            "detail_json": json.dumps(f, ensure_ascii=False),
        }
        out.append(row)
    return out


def build_evidence_adoption_rows(audit: dict, record: dict, sample: dict,
                                 row_base: dict, mask) -> tuple[dict, list[dict]]:
    spatial = audit.get("spatial_evidence_audit") or {}
    candidates = spatial.get("candidates") or []
    findings = spatial.get("findings") or []
    ea = audit.get("evidence_audit") or {}
    final_regions = _final_local_regions(record, {"final_verdict": record})
    # Final regions in normalized 1000 format as expected by regions_iou.
    def _region_list(regs):
        out = []
        for item in regs or []:
            if isinstance(item, dict) and isinstance(item.get("bbox"), (list, tuple)):
                out.append({"bbox": item.get("bbox")})
        return out
    final_region_hit, final_iou = _regions_hit_mask(_region_list(final_regions), mask)
    text_all = " ".join(str(x or "") for x in (
        record.get("report"), record.get("reasoning"),
        (record.get("final_verdict") or {}).get("report")
        if isinstance(record.get("final_verdict"), dict) else ""))
    candidate_rows = []
    strong_cands = []
    trufor_hit = pim_hit = False
    best_expert_iou = 0.0
    for cand in candidates:
        if not isinstance(cand, dict):
            continue
        bbox = cand.get("bbox_normalized_1000") or cand.get("bbox")
        strength = candidate_strength_assessment(cand)
        strong = bool(cand.get("strong_candidate", strength.get("strong_candidate")))
        per = cand.get("per_source") or {}
        sources = [str(s) for s in (cand.get("sources") or [])]
        adopted = False
        overlap_final = 0.0
        for reg in final_regions or []:
            if isinstance(reg, dict) and reg.get("bbox"):
                ov = _overlap_fraction(bbox, reg.get("bbox"))
                overlap_final = max(overlap_final, ov)
                if ov > 0 or (rel_intersects(bbox, reg.get("bbox"))):
                    adopted = True
        hit, iou = _bbox_hit_mask(bbox, mask)
        if hit:
            if "trufor" in sources or "trufor" in per:
                trufor_hit = True
            if "pim" in sources or "pim" in per:
                pim_hit = True
        best_expert_iou = max(best_expert_iou, iou)
        if strong:
            strong_cands.append(cand)
        excl = _exclusion_for_candidate(cand, findings, text_all)
        candidate_rows.append({
            "audit_set": row_base["audit_set"],
            "sample_id": row_base["sample_id"],
            "dataset": row_base["dataset"],
            "truth_label": row_base["truth_label"],
            "truth_local": row_base["truth_local"],
            "verdict": row_base["verdict"],
            "local_manipulation": row_base["local_manipulation"],
            "candidate_id": cand.get("candidate_id"),
            "bbox_normalized_1000": json.dumps(bbox, ensure_ascii=False),
            "sources": "|".join(sources),
            "mean_response": cand.get("mean_response"),
            "reliability": cand.get("reliability"),
            "strong_candidate": strong,
            "strong_trufor": bool((strength.get("per_source") or {}).get(
                "trufor", {}).get("strong_candidate")),
            "strong_pim": bool((strength.get("per_source") or {}).get(
                "pim", {}).get("strong_candidate")),
            "dual_source": bool(len(set(sources)) > 1),
            "adopted_in_final_regions": adopted,
            "final_region_overlap_iou": round(overlap_final, 6),
            "expert_localization_hit_mask": hit,
            "expert_localization_iou_bbox": round(iou, 6),
            "exclusion_rationale_category": (
                _reason_categories_from_text(excl) if excl else None),
            "exclusion_excerpt": _short(excl, 600) if excl else None,
        })
    strong_present = bool(strong_cands)
    strong_trufor = any(bool(((candidate_strength_assessment(c).get("per_source") or {})
                              .get("trufor") or {}).get("strong_candidate"))
                        for c in strong_cands)
    strong_pim = any(bool(((candidate_strength_assessment(c).get("per_source") or {})
                           .get("pim") or {}).get("strong_candidate"))
                     for c in strong_cands)
    adopted_strong = bool(strong_cands and any(
        bool(r["adopted_in_final_regions"]) for r in candidate_rows
        if r.get("strong_candidate")))
    strong_trufor_adopted = bool(strong_trufor and any(
        r.get("strong_trufor") and r.get("adopted_in_final_regions")
        for r in candidate_rows))
    strong_pim_adopted = bool(strong_pim and any(
        r.get("strong_pim") and r.get("adopted_in_final_regions")
        for r in candidate_rows))
    dual = bool(ea.get("dual_same_region_present"))
    dual_adopted = bool(dual and row_base["local_manipulation"] == "Tampered")
    strong_not_adopted_findings = [
        f for f in findings if isinstance(f, dict)
        and f.get("code") == "strong_candidate_not_adopted"]
    exclusion_excerpt = ""
    if strong_not_adopted_findings:
        exclusion_excerpt = str(strong_not_adopted_findings[0].get(
            "model_exclusion_excerpt") or "")
    if not exclusion_excerpt and strong_present and not adopted_strong:
        exclusion_excerpt = _short(text_all, 600)
    exclusion_cat = _reason_categories_from_text(exclusion_excerpt) if exclusion_excerpt else None
    expert_any_hit = bool(trufor_hit or pim_hit)
    local_pred = row_base["local_manipulation"]
    truth_local = row_base["truth_local"]
    expert_hit_not_adopted = bool(
        expert_any_hit and (local_pred != "Tampered" or not final_region_hit))
    local_fp = bool(truth_local != "Tampered" and local_pred == "Tampered")
    fp_source = _reason_categories_from_text(text_all) if local_fp else None
    fp_primary = _local_fp_source_primary(row_base, text_all) if local_fp else None
    exclusion_primary = (_rationale_primary(exclusion_excerpt)
                         if exclusion_excerpt else None)
    if truth_local == "Tampered":
        if expert_any_hit and (local_pred == "Tampered" and final_region_hit):
            local_outcome_basis = "expert_hit_model_adopted"
        elif expert_any_hit:
            local_outcome_basis = "expert_hit_model_not_adopted_or_mislocalized"
        elif local_pred == "Tampered":
            local_outcome_basis = "expert_miss_model_tampered"
        else:
            local_outcome_basis = "expert_miss_model_not_tampered_or_uncertain"
    else:
        local_outcome_basis = "not_applicable_not_tampered_truth"
    row = {
        "audit_set": row_base["audit_set"],
        "sample_id": row_base["sample_id"],
        "dataset": row_base["dataset"],
        "truth_label": row_base["truth_label"],
        "truth_local": truth_local,
        "verdict": row_base["verdict"],
        "local_manipulation": local_pred,
        "candidate_count": len(candidates),
        "strong_candidate_count": len(strong_cands),
        "strong_local_candidate_present": strong_present,
        "strong_trufor_candidate_present": strong_trufor,
        "strong_pim_candidate_present": strong_pim,
        "strong_candidate_adopted": adopted_strong,
        "strong_trufor_adopted": strong_trufor_adopted,
        "strong_pim_adopted": strong_pim_adopted,
        "dual_same_region_present": dual,
        "dual_same_region_adopted": dual_adopted,
        "high_response_low_reliability_present": bool(
            ea.get("high_response_low_reliability_present")),
        "low_response_present": bool(ea.get("low_response_present")),
        "local_experts_conflict": bool(ea.get("local_experts_conflict")),
        "strong_candidate_not_adopted_n": len(strong_not_adopted_findings),
        "exclusion_rationale_present": bool(exclusion_excerpt),
        "exclusion_rationale_category": exclusion_cat,
        "exclusion_rationale_primary": exclusion_primary,
        "exclusion_excerpt": _short(exclusion_excerpt, 800) if exclusion_excerpt else None,
        "trufor_candidate_hits_true_mask": bool(trufor_hit),
        "pim_candidate_hits_true_mask": bool(pim_hit),
        "expert_candidate_hits_true_mask": expert_any_hit,
        "best_expert_iou_bbox": round(best_expert_iou, 6),
        "final_localization_hits_true_mask": bool(final_region_hit),
        "final_localization_iou_bbox": round(final_iou, 6),
        "expert_hit_model_not_adopted": expert_hit_not_adopted,
        "local_outcome_basis": local_outcome_basis,
        "local_fp": local_fp,
        "local_fp_source_category": fp_source,
        "local_fp_source_primary": fp_primary,
        "model_text_excerpt": _short(text_all, 1000),
    }
    return row, candidate_rows


def rel_intersects(a, b) -> bool:
    rel = _bbox_relation(a, b)
    return bool(rel and rel.get("intersects"))


def _exclusion_for_candidate(cand: dict, findings: list[dict], text: str) -> str:
    cid = cand.get("candidate_id")
    for f in findings:
        if not isinstance(f, dict):
            continue
        if f.get("code") == "strong_candidate_not_adopted" and f.get("candidate_id") == cid:
            return str(f.get("model_exclusion_excerpt") or "")
    if cand.get("strong_candidate"):
        return ""
    return ""


def build_pim_row(audit: dict, record: dict, sample: dict, row_base: dict,
                  mask, cache_info: dict, trace: dict) -> dict:
    events = audit.get("investigation_events") or []
    pim_requests = [e for e in events if e.get("kind") == "expert_request"
                    and str(e.get("tool") or "").lower() == "pim"]
    pim_measurements = [e for e in events if e.get("kind") == "expert_measurement"
                        and str(e.get("tool") or "").lower() == "pim"]
    pim_called = bool(pim_requests or pim_measurements)
    token = _pim_token(trace.get("evidence_chain") or [])
    trufor = _trufor_token(trace.get("evidence_chain") or [])
    pim_cands = [c for c in (token or {}).get("candidate_regions") or []
                 if isinstance(c, dict)] if token else []
    trufor_cands = [c for c in (trufor or {}).get("candidate_regions") or []
                    if isinstance(c, dict)] if trufor else []
    def _hit(cands):
        best = False
        best_iou = 0.0
        for c in cands:
            hit, iou = _bbox_hit_mask(c.get("bbox_normalized_1000"), mask)
            best = best or hit
            best_iou = max(best_iou, iou)
        return best, best_iou
    pim_hit, pim_iou = _hit(pim_cands)
    trufor_hit, trufor_iou = _hit(trufor_cands)
    # Does PIM overlap a TruFor candidate region (duplicate/new evidence)?
    overlap_trufor = 0.0
    for pc in pim_cands:
        for tc in trufor_cands:
            overlap_trufor = max(overlap_trufor, _overlap_fraction(
                pc.get("bbox_normalized_1000"), tc.get("bbox_normalized_1000")))
    repeated = bool(pim_cands and trufor_cands and overlap_trufor >= 0.3)
    first_verdict = audit.get("first_verdict_attempt") or {}
    pre_local = first_verdict.get("local_manipulation")
    final_local = row_base["local_manipulation"]
    final_regions = record.get("suspicious_regions") or []
    pim_region_adopted = False
    for pc in pim_cands:
        for reg in final_regions:
            if isinstance(reg, dict) and reg.get("bbox") and (
                    _overlap_fraction(pc.get("bbox_normalized_1000"), reg.get("bbox")) > 0
                    or rel_intersects(pc.get("bbox_normalized_1000"), reg.get("bbox"))):
                pim_region_adopted = True
    truth_local = row_base["truth_local"]
    # Heuristic contribution classification; report explicitly labels this
    # correlational (no counterfactual rollout).
    category = "not_called"
    reason = ""
    if pim_called:
        if truth_local == "Tampered":
            if final_local == "Uncertain":
                category = "still_unresolved"
                reason = "final local Uncertain after PIM call"
            elif final_local == "Tampered":
                if pim_hit:
                    if not trufor_hit and pim_region_adopted:
                        category = "corrected_trufor_localization_error"
                        reason = "true mask hit by PIM only and final region overlaps PIM candidate"
                    else:
                        category = "found_true_edit_region"
                        reason = "PIM candidate hits true edit mask"
                elif repeated:
                    category = "repeated_existing_evidence"
                    reason = "final Tampered but PIM candidate overlaps existing TruFor candidate"
                else:
                    category = "undetermined"
                    reason = "final Tampered but PIM candidate did not hit true mask"
            else:
                category = "still_unresolved"
                reason = "truth Tampered but final local Not tampered after PIM call"
        else:  # truth Not tampered
            if final_local == "Tampered":
                if pre_local != "Tampered" and pim_cands:
                    category = "introduced_new_fp"
                    reason = "local changed to Tampered after PIM call"
                else:
                    category = "undetermined"
                    reason = "local already Tampered before PIM call; cannot attribute FP to PIM"
            elif final_local == "Uncertain":
                category = "still_unresolved"
                reason = "final local Uncertain after PIM call"
            else:
                if repeated:
                    category = "repeated_existing_evidence"
                    reason = "PIM candidate overlaps existing TruFor candidate"
                else:
                    category = "effectively_excluded_local_doubt"
                    reason = "final local Not tampered after PIM measurement (correlational)"
    pim_role = pim_requests[-1].get("pim_call_role") if pim_requests else None
    pim_trigger = pim_requests[-1].get("trigger") if pim_requests else None
    pim_request_status = (pim_requests[-1].get("request_status")
                          if pim_requests else None)
    pim_call_attribution = (pim_requests[-1].get("call_attribution")
                            if pim_requests else None)
    req_bbox = None
    for r in pim_requests:
        if r.get("requested_bbox"):
            req_bbox = r.get("requested_bbox")
            break
    row = {
        "audit_set": row_base["audit_set"],
        "sample_id": row_base["sample_id"],
        "dataset": row_base["dataset"],
        "truth_label": row_base["truth_label"],
        "truth_local": truth_local,
        "verdict": row_base["verdict"],
        "local_manipulation": final_local,
        "local_before_pim_or_first_verdict": pre_local,
        "pim_called": pim_called,
        "pim_measurement_events": len(pim_measurements),
        "pim_call_role": pim_role,
        "pim_trigger": pim_trigger,
        "pim_call_attribution": pim_call_attribution,
        "pim_request_status": pim_request_status,
        "pim_requested_bbox": json.dumps(req_bbox, ensure_ascii=False) if req_bbox else None,
        "pim_evidence_id": (token or {}).get("evidence_id") if token else None,
        "pim_evidence_delivered": bool(token),
        "shared_cache_trufor_available": cache_info.get("cache_trufor_available"),
        "shared_cache_pim_available": cache_info.get("cache_pim_available"),
        "shared_cache_both_experts_measured": bool(
            cache_info.get("cache_trufor_available")
            and cache_info.get("cache_pim_available")),
        "actual_trufor_called": bool(trufor),
        "actual_pim_called": pim_called,
        "actual_dual_local_experts_called": bool(trufor and pim_called),
        "pim_candidate_count": len(pim_cands),
        "pim_high_response": bool(pim_cands),
        "trufor_candidate_count": len(trufor_cands),
        "pim_candidate_hits_true_mask": pim_hit if token else None,
        "pim_candidate_iou_bbox": round(pim_iou, 6) if token else None,
        "trufor_candidate_hits_true_mask": trufor_hit if trufor else None,
        "pim_overlap_trufor_iou": round(overlap_trufor, 6),
        "pim_repeated_existing_evidence": repeated,
        "pim_region_adopted_in_final_regions": pim_region_adopted,
        "pim_contribution_category": category,
        "pim_contribution_note": reason,
        "causal_attribution": "correlational_only_no_counterfactual",
        "cache_pim_high_fraction": cache_info.get("cache_pim_high_fraction"),
        "cache_pim_peak": cache_info.get("cache_pim_peak"),
        "cache_pim_hits_true_mask": cache_info.get("cache_pim_hits_true_mask"),
        "cache_pim_high_in_mask_fraction": cache_info.get(
            "cache_pim_high_in_mask_fraction"),
        "cache_pim_potential_value": cache_info.get("cache_pim_potential_value"),
    }
    return row


def summarize(rows: list[dict], abstention_flat: list[dict],
              spatial_rows: list[dict], adoption_rows: list[dict],
              candidate_rows: list[dict], pim_rows: list[dict],
              name: str) -> dict:
    summary = {"set": name, "n": len(rows)}
    def rate(n, d):
        return round(n / d, 4) if d else None
    for outcome_field in ("overall_outcome", "local_outcome"):
        c = collections.Counter(r[outcome_field] for r in rows)
        summary[outcome_field] = dict(c)
        summary[outcome_field + "_rates"] = {
            k: rate(v, len(rows)) for k, v in c.items()}
    summary["first_tool"] = dict(collections.Counter(r["first_tool"] for r in rows))
    summary["halting_reason"] = dict(collections.Counter(r["halting_reason"] for r in rows))
    summary["global_status_detail"] = dict(collections.Counter(
        r["global_status_detail"] for r in rows))
    summary["local_status_detail"] = dict(collections.Counter(
        r["local_status_detail"] for r in rows))
    summary["first_verdict_attempts"] = sum(r["first_verdict_present"] for r in rows)
    summary["first_verdict_premature_with_tools_remaining"] = sum(
        r["first_verdict_premature_with_tools_remaining"] for r in rows)
    summary["final_unfinished_with_tools_remaining"] = sum(
        r["final_unfinished_with_tools_remaining"] for r in rows)
    summary["requests_last_check_triggered"] = sum(
        r["requests_last_check_triggered_n"] for r in rows)
    summary["requests_last_check_retest"] = sum(
        r["requests_last_check_retest_n"] for r in rows)
    summary["requests_passive_review"] = sum(
        r["requests_passive_review_n"] for r in rows)
    summary["requests_proactive"] = sum(r["requests_proactive_n"] for r in rows)
    summary["requests_proactive_pre_verdict"] = sum(
        r["requests_proactive_pre_verdict_n"] for r in rows)
    summary["requests_post_verdict_autonomous"] = sum(
        r["requests_post_verdict_autonomous_n"] for r in rows)
    summary["requests_autonomous_total"] = sum(
        r["requests_autonomous_total_n"] for r in rows)
    summary["requests_correction_retest"] = sum(
        r["requests_correction_retest_n"] for r in rows)
    summary["requests_unknown_attribution"] = sum(
        r["requests_unknown_attribution_n"] for r in rows)
    summary["requests_fast_real_review_retest"] = sum(
        r["requests_fast_real_review_retest_n"] for r in rows)
    summary["requests_executed"] = sum(r["requests_executed_n"] for r in rows)
    summary["requests_failed"] = sum(r["requests_failed_n"] for r in rows)
    summary["requests_unexecuted"] = sum(
        r["requests_unexecuted_n"] for r in rows)
    summary["unavailable_tool_requests"] = sum(
        r["unavailable_tool_requests_n"] for r in rows)
    summary["duplicate_calls_skipped_events"] = sum(
        r["duplicate_calls_skipped_n"] for r in rows)
    summary["requests_first_call"] = sum(r["requests_first_call_n"] for r in rows)
    summary["overall_changed_first_to_final"] = sum(
        r["overall_changed_first_to_final"] for r in rows)
    summary["local_changed_first_to_final"] = sum(
        r["local_changed_first_to_final"] for r in rows)
    summary["overall_gain_first_to_final"] = sum(
        r["overall_gain_first_to_final"] for r in rows)
    summary["local_gain_first_to_final"] = sum(
        r["local_gain_first_to_final"] for r in rows)
    summary["over_investigation_proxy"] = sum(
        r["over_investigation_proxy"] for r in rows)
    summary["calls_after_both_dimensions_measured_total"] = sum(
        r["calls_after_both_dimensions_measured_n"] for r in rows)
    summary["calls_when_local_already_measured_total"] = sum(
        r["calls_when_local_already_measured_n"] for r in rows)
    summary["first_verdict_unmeasured_but_definite_n"] = sum(
        r["first_verdict_unmeasured_but_definite"] for r in rows)
    summary["first_verdict_before_local_measurement_n"] = sum(
        1 for r in rows if r["first_verdict_local_status"] != "Measured"
        and r["first_verdict_present"])
    summary["system_execution_occurred_n"] = sum(
        r["system_execution_occurred"] for r in rows)
    summary["system_execution_caused_abstention_n"] = sum(
        r["system_execution_caused_abstention"] for r in rows)
    summary["overall_abstain_n"] = sum(r["overall_abstain"] for r in rows)
    summary["local_abstain_n"] = sum(r["local_abstain"] for r in rows)
    summary["overall_active_abstain_n"] = sum(
        r["overall_active_abstention"] for r in rows)
    summary["local_active_abstain_n"] = sum(
        r["local_active_abstention"] for r in rows)
    summary["overall_assessment"] = dict(collections.Counter(
        r["overall_assessment"] for r in rows))
    summary["local_assessment"] = dict(collections.Counter(
        r["local_assessment"] for r in rows))
    summary["overall_conflation_suspected_n"] = sum(
        r["overall_conflation_suspected"] for r in rows)
    summary["local_conflation_suspected_n"] = sum(
        r["local_conflation_suspected"] for r in rows)
    summary["overall_conservative_suspected_n"] = sum(
        r["overall_conservative_suspected"] for r in rows)
    summary["local_conservative_suspected_n"] = sum(
        r["local_conservative_suspected"] for r in rows)
    summary["actual_trufor_called_n"] = sum(r["actual_trufor_called"] for r in rows)
    summary["actual_pim_called_n"] = sum(r["actual_pim_called"] for r in rows)
    summary["actual_dual_local_experts_called_n"] = sum(
        r["actual_dual_local_experts_called"] for r in rows)
    summary["shared_cache_both_experts_measured_n"] = sum(
        r["shared_cache_both_experts_measured"] for r in rows)
    summary["strong_local_candidate_present_n"] = sum(
        r["strong_local_candidate_present"] for r in rows)
    summary["strong_candidate_adopted_n"] = sum(
        r["strong_candidate_adopted"] for r in adoption_rows)
    summary["strong_candidate_not_adopted_n"] = sum(
        r["strong_candidate_not_adopted_n"] for r in adoption_rows)
    summary["strong_trufor_present_n"] = sum(
        r["strong_trufor_candidate_present"] for r in adoption_rows)
    summary["strong_trufor_adopted_n"] = sum(
        r["strong_trufor_adopted"] for r in adoption_rows)
    summary["strong_pim_present_n"] = sum(
        r["strong_pim_candidate_present"] for r in adoption_rows)
    summary["strong_pim_adopted_n"] = sum(
        r["strong_pim_adopted"] for r in adoption_rows)
    summary["dual_same_region_present_n"] = sum(
        r["dual_same_region_present"] for r in adoption_rows)
    summary["dual_same_region_adopted_n"] = sum(
        r["dual_same_region_adopted"] for r in adoption_rows)
    summary["expert_hit_true_mask_n"] = sum(
        r["expert_candidate_hits_true_mask"] for r in adoption_rows)
    summary["expert_hit_model_not_adopted_n"] = sum(
        r["expert_hit_model_not_adopted"] for r in adoption_rows)
    summary["local_fp_n"] = sum(r["local_fp"] for r in adoption_rows)
    summary["local_fp_source_categories"] = dict(collections.Counter(
        r["local_fp_source_category"] for r in adoption_rows if r["local_fp"]))
    summary["local_fp_source_primary"] = dict(collections.Counter(
        r["local_fp_source_primary"] for r in adoption_rows if r["local_fp"]))
    summary["exclusion_rationale_categories"] = dict(collections.Counter(
        r["exclusion_rationale_category"] for r in adoption_rows
        if r["exclusion_rationale_present"]))
    summary["exclusion_rationale_primary"] = dict(collections.Counter(
        r["exclusion_rationale_primary"] for r in adoption_rows
        if r["exclusion_rationale_present"]))
    summary["local_tp_n"] = sum(
        1 for r in rows if r["truth_local"] == "Tampered"
        and r["local_manipulation"] == "Tampered")
    summary["local_fp_n"] = sum(
        1 for r in rows if r["truth_local"] == "Not tampered"
        and r["local_manipulation"] == "Tampered")
    summary["local_fn_n"] = sum(
        1 for r in rows if r["truth_local"] == "Tampered"
        and r["local_manipulation"] == "Not tampered")
    summary["local_tn_n"] = sum(
        1 for r in rows if r["truth_local"] == "Not tampered"
        and r["local_manipulation"] == "Not tampered")
    summary["overall_tp_n"] = sum(
        1 for r in rows if r["truth_label"] == "Fake" and r["verdict"] == "Fake")
    summary["overall_fp_n"] = sum(
        1 for r in rows if r["truth_label"] == "Real" and r["verdict"] == "Fake")
    summary["overall_fn_n"] = sum(
        1 for r in rows if r["truth_label"] == "Fake" and r["verdict"] == "Real")
    summary["overall_tn_n"] = sum(
        1 for r in rows if r["truth_label"] == "Real" and r["verdict"] == "Real")
    summary["truth_label_counts"] = dict(collections.Counter(
        r["truth_label"] for r in rows))
    summary["truth_local_counts"] = dict(collections.Counter(
        r["truth_local"] for r in rows))
    summary["edited_n"] = sum(r["truth_edited"] for r in rows)
    summary["dataset_counts"] = dict(collections.Counter(
        r["dataset"] for r in rows))
    summary["requests_total"] = sum(
        r["requests_first_call_n"] + r["requests_proactive_n"]
        + r["requests_passive_review_n"]
        + r["requests_post_verdict_autonomous_n"]
        + r["requests_unknown_attribution_n"]
        for r in rows)
    summary["feedback_last_check_total"] = sum(
        r["feedback_last_check_n"] for r in rows)
    summary["feedback_validation_total"] = sum(
        r["feedback_validation_n"] for r in rows)
    summary["feedback_format_total"] = sum(r["feedback_format_n"] for r in rows)
    summary["feedback_closing_gap_total"] = sum(
        r["feedback_closing_gap_n"] for r in rows)
    summary["feedback_tool_failure_total"] = sum(
        r["feedback_tool_failure_n"] for r in rows)
    summary["feedback_evidence_check_total"] = sum(
        r["feedback_evidence_check_n"] for r in rows)
    summary["feedback_investigation_state_total"] = sum(
        r["feedback_investigation_state_n"] for r in rows)
    summary["feedback_evidence_interpretation_total"] = sum(
        r["feedback_evidence_interpretation_n"] for r in rows)
    summary["feedback_unavailable_tool_total"] = sum(
        r["feedback_unavailable_tool_n"] for r in rows)
    summary["feedback_duplicate_call_total"] = sum(
        r["feedback_duplicate_call_n"] for r in rows)
    summary["feedback_fast_real_review_total"] = sum(
        r["feedback_fast_real_review_n"] for r in rows)
    summary["feedback_other_total"] = sum(
        r["feedback_other_n"] for r in rows)
    summary["first_verdict_global_measured_n"] = sum(
        1 for r in rows if r["first_verdict_present"]
        and r["first_verdict_global_status"] == "Measured")
    summary["first_verdict_local_measured_n"] = sum(
        1 for r in rows if r["first_verdict_present"]
        and r["first_verdict_local_status"] == "Measured")
    summary["first_verdict_local_uncertain_n"] = sum(
        1 for r in rows if r["first_verdict_present"]
        and r["first_verdict_local"] == "Uncertain")
    summary["overall_first_final_transitions"] = dict(collections.Counter(
        f"{r['first_verdict_verdict']}->{r['verdict']}" for r in rows
        if r["first_verdict_present"]))
    summary["local_first_final_transitions"] = dict(collections.Counter(
        f"{r['first_verdict_local']}->{r['local_manipulation']}" for r in rows
        if r["first_verdict_present"]))
    summary["first_verdict_global_unmeasured_n"] = sum(
        1 for r in rows if r["first_verdict_present"]
        and r["first_verdict_global_status"] != "Measured")
    summary["abstention_reasonableness_local"] = dict(collections.Counter(
        r["local_assessment"] for r in rows if r["local_abstain"]))
    summary["abstention_reasonableness_overall"] = dict(collections.Counter(
        r["overall_assessment"] for r in rows if r["overall_abstain"]))
    summary["spatial_finding_codes"] = dict(collections.Counter(
        r["finding_code"] for r in spatial_rows))
    summary["spatial_audit_status"] = dict(collections.Counter(
        r["audit_status"] for r in spatial_rows))
    summary["spatial_n_findings"] = len(spatial_rows)
    summary["spatial_images_with_findings"] = len({
        (r["audit_set"], r["sample_id"]) for r in spatial_rows})
    summary["pim_contribution_categories"] = dict(collections.Counter(
        r["pim_contribution_category"] for r in pim_rows))
    summary["pim_called_n"] = sum(r["pim_called"] for r in pim_rows)
    summary["pim_uncalled_cache_potential"] = dict(collections.Counter(
        r["cache_pim_potential_value"] for r in pim_rows if not r["pim_called"]))
    summary["pim_called_cache_potential"] = dict(collections.Counter(
        r["cache_pim_potential_value"] for r in pim_rows if r["pim_called"]))
    summary["pim_called_roles"] = dict(collections.Counter(
        str(r["pim_call_role"]) for r in pim_rows if r["pim_called"]))
    summary["pim_requested_bbox_n"] = sum(
        bool(r["pim_requested_bbox"]) for r in pim_rows if r["pim_called"])
    summary["audit_notes_n"] = sum(r["audit_notes_n"] for r in rows)
    summary["record_size_bytes_total"] = sum(r["record_size_bytes"] for r in rows)
    summary["audit_size_bytes_total"] = sum(r["audit_size_bytes"] for r in rows)
    summary["record_size_bytes_mean"] = (
        round(summary["record_size_bytes_total"] / len(rows), 1) if rows else None)
    summary["audit_size_bytes_mean"] = (
        round(summary["audit_size_bytes_total"] / len(rows), 1) if rows else None)
    summary["audit_size_ratio_mean"] = (
        round(summary["audit_size_bytes_total"]
              / max(1, summary["record_size_bytes_total"]), 4) if rows else None)
    summary["offline_audit_s_total"] = round(
        sum(r["offline_audit_s"] for r in rows), 3)
    summary["offline_audit_s_mean"] = round(
        sum(r["offline_audit_s"] for r in rows) / len(rows), 6) if rows else None
    return summary


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: (json.dumps(v, ensure_ascii=False)
                                 if isinstance(v, (list, dict)) else v)
                             for k, v in row.items()})


def _abstention_flat_rows(rows: list[dict], audits: dict[str, dict]) -> list[dict]:
    out = []
    for r in rows:
        a = audits[r["sample_id"]]
        for dim in ("overall", "local"):
            ab = ((a.get("abstention_reasons") or {}).get(dim) or {})
            if not ab.get("label_uncertain"):
                continue
            base = {
                "audit_set": r["audit_set"],
                "sample_id": r["sample_id"],
                "dataset": r["dataset"],
                "truth_label": r["truth_label"],
                "truth_local": r["truth_local"],
                "verdict": r["verdict"],
                "local_manipulation": r["local_manipulation"],
                "dimension": dim,
                "upper_category": ab.get("upper_category"),
                "abstention_kind": ab.get("abstention_kind"),
                "primary_reason": ab.get("primary_reason"),
                "secondary_reasons": "|".join(ab.get("secondary_reasons") or []),
                "forced_by_budget": bool(ab.get("forced_by_budget")),
                "investigation_status": (ab.get("objective") or {}).get(
                    "investigation_status"),
                "status_detail": (ab.get("objective") or {}).get("status_detail"),
                "evidence_sufficiency": (ab.get("objective") or {}).get(
                    "evidence_sufficiency"),
                "remaining_available_tools": "|".join(
                    (ab.get("objective") or {}).get("available_tools") or []),
                "served_tools": "|".join(
                    (ab.get("objective") or {}).get("served_tools") or []),
                "system_execution_occurred": bool(ab.get("system_execution_occurred")),
                "system_execution_caused_abstention": bool(
                    ab.get("system_execution_caused_abstention")),
                "subreasons": "|".join(
                    x.get("code") for x in ab.get("subreasons") or []),
                "assessment": (r["overall_assessment"] if dim == "overall"
                               else r["local_assessment"]),
                "conflation_suspected": bool(
                    r["overall_conflation_suspected"] if dim == "overall"
                    else r["local_conflation_suspected"]),
                "conservative_suspected": bool(
                    r["overall_conservative_suspected"] if dim == "overall"
                    else r["local_conservative_suspected"]),
                "evidence_ids": "|".join(ab.get("evidence_ids") or []),
                "raw_text_excerpt": _short(ab.get("raw_text_excerpt"), 1200),
            }
            reasons = ab.get("reasons") or []
            subreasons = ab.get("subreasons") or []
            if not reasons:
                out.append({**base, "record_type": "abstention",
                            "reason_code": None, "reason_source": None,
                            "is_primary": None, "reason_snippets": None})
            for reason in reasons:
                out.append({
                    **base,
                    "record_type": "primary_reason" if reason.get("code") == ab.get(
                        "primary_reason") else "secondary_reason",
                    "reason_code": reason.get("code"),
                    "reason_source": reason.get("source"),
                    "is_primary": reason.get("code") == ab.get("primary_reason"),
                    "reason_snippets": " | ".join(
                        str(s) for s in (reason.get("snippets") or []))[:1200],
                })
            for sub in subreasons:
                out.append({
                    **base,
                    "record_type": "subreason",
                    "reason_code": sub.get("code"),
                    "reason_source": sub.get("source"),
                    "is_primary": False,
                    "reason_snippets": " | ".join(
                        str(s) for s in (sub.get("snippets") or []))[:1200],
                })
    return out


def build_abstention_summary_rows(rows: list[dict], name: str) -> list[dict]:
    out = []
    group_specs = [
        ("ALL", lambda r: "ALL"),
        ("dataset", lambda r: r["dataset"]),
        ("truth_label", lambda r: r["truth_label"]),
        ("truth_local", lambda r: r["truth_local"]),
        ("edited", lambda r: str(r["truth_edited"])),
        ("global_status_detail", lambda r: r["global_status_detail"]),
        ("local_status_detail", lambda r: r["local_status_detail"]),
    ]
    for dim in ("overall", "local"):
        for grouping, fn in group_specs:
            values = sorted({str(fn(r)) for r in rows})
            for value in values:
                group = [r for r in rows if str(fn(r)) == value]
                n = len(group)
                abstain_key = f"{dim}_abstain"
                active_key = f"{dim}_active_abstention"
                sys_key = f"{dim}_system_failure"
                abst = [r for r in group if r[abstain_key]]
                active = [r for r in group if r[active_key]]
                sysf = [r for r in group if r[sys_key]]
                reason_counts = collections.Counter()
                sub_counts = collections.Counter()
                upper_counts = collections.Counter()
                for r in abst:
                    for code in str(r.get(f"{dim}_reasons") or "").split(";"):
                        if code:
                            reason_counts[code] += 1
                    for code in str(r.get(f"{dim}_subreasons") or "").split(";"):
                        if code:
                            sub_counts[code] += 1
                    if r.get(f"{dim}_upper_category"):
                        upper_counts[r[f"{dim}_upper_category"]] += 1
                assessment = collections.Counter(r[f"{dim}_assessment"] for r in group)
                status_values = (
                    "Measured", "Unmeasured", "Unavailable")
                status_counts = collections.Counter(
                    r["global_status_detail" if dim == "overall"
                      else "local_status_detail"] for r in abst)
                row = {
                    "audit_set": name,
                    "dimension": dim,
                    "grouping": grouping,
                    "group_value": value,
                    "n_total": n,
                    "n_abstain": len(abst),
                    "abstain_rate": round(len(abst) / n, 4) if n else None,
                    "n_active_abstention": len(active),
                    "n_system_failure": len(sysf),
                    "n_system_occurred_not_causal": sum(
                        1 for r in group if r["system_execution_occurred"]
                        and not r["system_execution_caused_abstention"]),
                    "n_forced_by_budget": sum(
                        bool(r[f"{dim}_forced_by_budget"]) for r in abst),
                    "n_remaining_tools_available": sum(
                        bool(r[f"{dim}_remaining_tools"]) for r in group),
                    "n_conflation_suspected": sum(
                        bool(r[f"{dim}_conflation_suspected"]) for r in abst),
                    "n_conservative_suspected": sum(
                        bool(r[f"{dim}_conservative_suspected"]) for r in abst),
                    "assessment_counts_json": json.dumps(
                        dict(assessment), ensure_ascii=False),
                    "upper_category_counts_json": json.dumps(
                        dict(upper_counts), ensure_ascii=False),
                    "reason_counts_json": json.dumps(
                        dict(reason_counts), ensure_ascii=False),
                    "subreason_counts_json": json.dumps(
                        dict(sub_counts), ensure_ascii=False),
                    "abstain_status_counts_json": json.dumps(
                        dict(status_counts), ensure_ascii=False),
                }
                for code in REASON_CODES:
                    row[f"reason_{code}"] = reason_counts.get(code, 0)
                for code in UPPER_CATEGORIES:
                    row[f"upper_{code}"] = upper_counts.get(code, 0)
                for code in ASSESSMENTS:
                    row[f"assess_{code}"] = assessment.get(code, 0)
                out.append(row)
    return out


def process_set(name: str, records: list[dict], samples: list[dict],
                out_dir: Path, cache_dir: Path, pim_sha: str,
                trace_loader=None, extra_meta=None) -> dict:
    sample_by_id = {s["sample_id"]: s for s in samples}
    rows = []; spatial_rows = []; adoption_rows = []; candidate_rows = []
    pim_rows = []; audit_records = []
    audits_by_id = {}
    for record in records:
        sid = record.get("sample_id")
        sample = sample_by_id.get(sid)
        if sample is None:
            continue
        if trace_loader is not None:
            trace = trace_loader(record)
        else:
            trace = _load_json(record["trace_path"])
        t0 = time.perf_counter()
        audit = audit_from_trace(trace, record)
        elapsed = time.perf_counter() - t0
        audit_size = len(json.dumps(audit, ensure_ascii=False).encode("utf-8"))
        record_size = len(json.dumps(record, ensure_ascii=False).encode("utf-8"))
        truth_overall, truth_local, edited = _label_truth(sample)
        mask = mask_data(sample)
        keys = _cache_keys(record, pim_sha)
        cache_info = _cache_map_metrics(record, cache_dir, keys, mask, pim_sha)
        base = {
            "audit_set": name, "sample_id": sid,
            "dataset": sample.get("dataset"),
            "truth_label": truth_overall, "truth_local": truth_local,
            "truth_whole_image_generation": sample.get("whole_image_generation"),
            "verdict": record.get("verdict"),
            "local_manipulation": record.get("local_manipulation") or "Uncertain",
        }
        row = build_image_row(audit, record, sample, name, mask, cache_info,
                              elapsed, record_size, audit_size)
        rows.append(row)
        audits_by_id[sid] = audit
        spatial_rows.extend(build_spatial_rows(audit, row))
        ad_row, cand_rows = build_evidence_adoption_rows(
            audit, record, sample, row, mask)
        adoption_rows.append(ad_row)
        candidate_rows.extend(cand_rows)
        pim_rows.append(build_pim_row(audit, record, sample, row, mask,
                                      cache_info, trace))
        audit_records.append({
            "audit_set": name,
            "sample_id": sid,
            "dataset": sample.get("dataset"),
            "truth": {
                "label": truth_overall,
                "whole_image_generation": sample.get("whole_image_generation"),
                "local_manipulation": truth_local,
                "edited": edited,
            },
            "prediction": {
                "verdict": record.get("verdict"),
                "local_manipulation": record.get("local_manipulation"),
                "verdict_status": record.get("verdict_status"),
                "first_tool": record.get("first_tool"),
                "executed_order": record.get("executed_order"),
                "pim_called": record.get("pim_called"),
                "expert_calls": record.get("expert_calls"),
                "model_turns": record.get("model_turns"),
                "halting_reason": record.get("halting_reason"),
            },
            "trace_path": record.get("trace_path"),
            "source_trace_path": record.get("source_trace_path"),
            "shared_cache": cache_info,
            "offline_audit_s": round(elapsed, 6),
            "record_size_bytes": record_size,
            "audit_size_bytes": audit_size,
            "audit": audit,
        })
    abstention_flat = _abstention_flat_rows(rows, audits_by_id)
    abstention_summary = build_abstention_summary_rows(rows, name)
    summary = summarize(rows, abstention_flat, spatial_rows, adoption_rows,
                        candidate_rows, pim_rows, name)
    if extra_meta:
        summary.update(extra_meta)
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "audit_records.jsonl", "w", encoding="utf-8") as handle:
        for item in audit_records:
            handle.write(json.dumps(item, ensure_ascii=False) + "\n")
    fields_image = list(rows[0].keys()) if rows else []
    write_csv(out_dir / "investigation_per_image.csv", rows, fields_image)
    write_csv(out_dir / "abstention_reasons.csv", abstention_flat,
              list(abstention_flat[0].keys()) if abstention_flat else fields_image)
    write_csv(out_dir / "abstention_summary.csv", abstention_summary,
              list(abstention_summary[0].keys()) if abstention_summary else [])
    spatial_fields = list(spatial_rows[0].keys()) if spatial_rows else [
        "audit_set", "sample_id", "finding_code", "audit_status"]
    write_csv(out_dir / "spatial_citation_audit.csv", spatial_rows, spatial_fields)
    adoption_fields = list(adoption_rows[0].keys()) if adoption_rows else []
    write_csv(out_dir / "evidence_adoption.csv", adoption_rows, adoption_fields)
    write_csv(out_dir / "evidence_adoption_candidates.csv", candidate_rows,
              list(candidate_rows[0].keys()) if candidate_rows else [])
    pim_fields = list(pim_rows[0].keys()) if pim_rows else []
    write_csv(out_dir / "pim_contribution.csv", pim_rows, pim_fields)
    with open(out_dir / "summary.json", "w", encoding="utf-8") as handle:
        json.dump(summary, handle, ensure_ascii=False, indent=2)
    return {
        "summary": summary, "rows": rows,
        "spatial_rows": spatial_rows, "adoption_rows": adoption_rows,
        "candidate_rows": candidate_rows, "pim_rows": pim_rows,
        "abstention_flat": abstention_flat,
        "abstention_summary": abstention_summary,
    }


def extract_historical_focus(out_root: Path) -> tuple[list[dict], dict]:
    """Extract eight focus traces from preserved branch into supplement dir."""
    hist_dir = out_root / "supplement_14155"
    traces_dir = hist_dir / "traces"
    traces_dir.mkdir(parents=True, exist_ok=True)
    records_raw = subprocess.check_output(
        ["git", "show", f"{HIST_COMMIT}:{HIST_RECORDS}"])
    records_all = json.loads(records_raw)
    samples_raw = subprocess.check_output(
        ["git", "show", f"{HIST_COMMIT}:{HIST_SAMPLES}"])
    samples_all = json.loads(samples_raw)["samples"]
    selected = [r for r in records_all
                if any(k in r["sample_id"] for k in FOCUS_KEYS)]
    out_records = []
    trace_map = {}
    for r in selected:
        src = r["trace_path"]
        raw = subprocess.check_output(["git", "show", f"{HIST_COMMIT}:{src}"])
        trace = json.loads(raw)
        local_path = traces_dir / Path(src).name
        with open(local_path, "w", encoding="utf-8") as handle:
            handle.write(raw.decode("utf-8"))
        rec = dict(r)
        rec["source_trace_path"] = src
        rec["trace_path"] = str(local_path.relative_to(ROOT)) if local_path.is_relative_to(ROOT) else str(local_path)
        out_records.append(rec)
        trace_map[rec["sample_id"]] = trace
    with open(hist_dir / "records_8.json", "w", encoding="utf-8") as handle:
        json.dump(out_records, handle, ensure_ascii=False, indent=2)
    selected_ids = {r["sample_id"] for r in out_records}
    out_samples = [s for s in samples_all if s["sample_id"] in selected_ids]
    with open(hist_dir / "samples_8.json", "w", encoding="utf-8") as handle:
        json.dump(out_samples, handle, ensure_ascii=False, indent=2)
    return out_records, {"samples": out_samples, "trace_map": trace_map,
                         "origin": f"git {HIST_COMMIT}:{HIST_RECORDS}"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path,
                        default=ROOT / "sft_data/investigation_audit_14170_20261222")
    args = parser.parse_args()
    out_root = args.out
    out_root.mkdir(parents=True, exist_ok=True)
    pim_sha = (PIM_WEIGHTS_SHA_CACHED
               if not PIM_WEIGHTS.exists() or True else _sha256_file(PIM_WEIGHTS))
    # Recompute PIM weights hash once when available (for a verifiable provenance).
    if PIM_WEIGHTS.exists():
        computed = _sha256_file(PIM_WEIGHTS)
        if computed != PIM_WEIGHTS_SHA_CACHED:
            print(f"WARNING: PIM weights sha differs from cached constant: {computed}",
                  flush=True)
        pim_sha = computed

    d1_records = _load_records(str(ROOT / D1_RECORDS))
    d1_samples = _load_json(str(ROOT / D1_SAMPLES))["samples"]
    a_records = _load_records(str(ROOT / A_RECORDS))
    a_samples = _load_json(str(ROOT / A_SAMPLES))["samples"]

    results = {}
    results["D1_60"] = process_set(
        "D1_60", d1_records, d1_samples, out_root / "D1_60", D1_CACHE, pim_sha,
        extra_meta={"source": D1_RECORDS, "cache_dir": str(D1_CACHE)})
    results["A_200"] = process_set(
        "A_200", a_records, a_samples, out_root / "A_200", A_CACHE, pim_sha,
        extra_meta={"source": A_RECORDS, "cache_dir": str(A_CACHE)})

    hist_records, hist_bundle = extract_historical_focus(out_root)
    results["supplement_14155"] = process_set(
        "supplement_14155", hist_records, hist_bundle["samples"],
        out_root / "supplement_14155", D1_CACHE, pim_sha,
        trace_loader=lambda r: hist_bundle["trace_map"][r["sample_id"]],
        extra_meta={"source": hist_bundle["origin"]})

    # Combined D1+A CSVs at experiment root.
    combined = {
        "investigation_per_image.csv": results["D1_60"]["rows"] + results["A_200"]["rows"],
        "abstention_reasons.csv": results["D1_60"]["abstention_flat"] + results["A_200"]["abstention_flat"],
        "abstention_summary.csv": results["D1_60"]["abstention_summary"] + results["A_200"]["abstention_summary"],
        "spatial_citation_audit.csv": results["D1_60"]["spatial_rows"] + results["A_200"]["spatial_rows"],
        "evidence_adoption.csv": results["D1_60"]["adoption_rows"] + results["A_200"]["adoption_rows"],
        "evidence_adoption_candidates.csv": results["D1_60"]["candidate_rows"] + results["A_200"]["candidate_rows"],
        "pim_contribution.csv": results["D1_60"]["pim_rows"] + results["A_200"]["pim_rows"],
    }
    for filename, rows in combined.items():
        fields = list(rows[0].keys()) if rows else []
        write_csv(out_root / filename, rows, fields)
    combined_rows = combined["investigation_per_image.csv"]
    combined_abst_flat = combined["abstention_reasons.csv"]
    combined_summary = summarize(
        combined_rows, combined_abst_flat,
        combined["spatial_citation_audit.csv"], combined["evidence_adoption.csv"],
        combined["evidence_adoption_candidates.csv"], combined["pim_contribution.csv"],
        "D1_60+A_200")
    with open(out_root / "combined_summary.json", "w", encoding="utf-8") as handle:
        json.dump(combined_summary, handle, ensure_ascii=False, indent=2)
    with open(out_root / "combined_abstention_summary.csv", "w", encoding="utf-8-sig",
              newline="") as handle:
        summary_rows = results["D1_60"]["abstention_summary"] + results["A_200"]["abstention_summary"]
        if summary_rows:
            writer = csv.DictWriter(handle, fieldnames=list(summary_rows[0].keys()))
            writer.writeheader()
            for row in summary_rows:
                writer.writerow(row)
    with open(out_root / "run_meta.json", "w", encoding="utf-8") as handle:
        json.dump({
            "schema": "investigation_audit_14170_offline/1",
            "status": "complete",
            "sets": {k: {"n": v["summary"]["n"], "summary": v["summary"]}
                     for k, v in results.items()},
            "combined": combined_summary,
            "historical_origin": hist_bundle["origin"],
            "pim_weights_sha256": pim_sha,
        }, handle, ensure_ascii=False, indent=2)
    for name, result in results.items():
        print(name, json.dumps(result["summary"], ensure_ascii=False)[:600])
    print("COMBINED", json.dumps(combined_summary, ensure_ascii=False)[:600])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
