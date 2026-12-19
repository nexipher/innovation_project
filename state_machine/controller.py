"""
Forensic State Machine Controller — the central orchestrator.

Implements the core active-exploration loop:
  MLLM generates → parse tags → execute experts → inject Evidence Tokens
  → repeat until verdict or halting criteria trigger.

Pure Python while-loop; no external agent framework dependency.
"""

import copy
import hashlib
import inspect
import json
import math
import os
import re
import time
from typing import Dict, List, Optional

import numpy as np

from config import (
    uses_reference_posterior,
    EVIDENCE_ARTIFACT_DIR,
    HALTING_POLICY,
    MAX_EXPERT_CALLS,
    MAX_MODEL_TURNS,
    PROJECT_ROOT,
    SYSTEM_PROMPT,
    TURN_COST_WEIGHT,
)
from experts.capabilities import CapabilityRegistry, load_registry
from utils.image_utils import ImageUtils
from utils.coordinate_transformer import CoordinateTransformer
from utils.evidence_consistency import EvidenceConsistencyChecker
from utils.parser import Parser
from utils.reliability import ReliabilityTable
from utils.logger import SessionLogger, log_operation
from state_machine.evidence_rectifier import EvidenceRectifier
from state_machine.candidate_regions import build_candidates
from state_machine.candidate_policy import (
    CANDIDATE_EVIDENCE_POLICY_CN,
    CANDIDATE_EVIDENCE_POLICY_CN_DEEP,
    candidate_strength_assessment,
)
from utils.evidence_ledger import Ledger as EvidenceLedger, correction_note
from utils.joint_verdict import (
    extract as extract_joint_verdict,
    extract_overall,
    finalise_overall_truth,
)
from utils.bbox_review import review_flags as review_region_flags
from utils.coverage import (
    actionable as actionable_coverage,
    coverage_issues,
    coverage_note,
    coverage_final_note,
)
from utils.certainty import (
    VERDICT_SCHEMA as CERTAINTY_VERDICT_SCHEMA,
    certainty_issues,
    certainty_note,
)
from state_machine.evidence_tokenizer import EvidenceTokenizer
from state_machine.synthesis_report import (
    SYNTHESIS_CONTEXT_VERSION,
    SYNTHESIS_MAX_NEW_TOKENS,
    SYNTHESIS_SCHEMA,
    prepare_independent_synthesis,
)
from state_machine.halting import HaltingChecker
from state_machine.halting_v2 import HaltingPolicyV2
from state_machine.halting_v3 import MODEL_CONFIDENCE_FALLBACK, HaltingPolicyV3
from state_machine.investigation_state import InvestigationTracker
from state_machine.abstention_reasons import classify_abstention_reasons

DEEP_SEPARATED_PHASES_ENV = "FORENSIC_DEEP_SEPARATED_PHASES"
DEEP_SEPARATED_TURN_BUDGET_EXTRA = 3


def _model_confidence(value) -> float:
    """
    The model's own confidence, as it wrote it.

    `value or 0.5` treats a legitimate 0.0 as missing — it did, and the
    repaired confidence was reported instead.  The check is on the field
    being absent, and the number is then bounded and checked for finiteness:
    a NaN, an infinity or a 7 from the model is a missing value, not a
    confidence, and is recorded as the documented fallback.
    """
    if value is None:
        return MODEL_CONFIDENCE_FALLBACK
    try:
        number = float(value)
    except (TypeError, ValueError):
        return MODEL_CONFIDENCE_FALLBACK
    if not math.isfinite(number) or not 0.0 <= number <= 1.0:
        return MODEL_CONFIDENCE_FALLBACK
    return round(number, 4)


def _state_line(token: dict, request_mode: str = "deep") -> str:
    """
    One expert, one line — and **only what the model actually received**.

    This line used to be unconditional: `P(Fake)=…（方向 …），raw_metric=…，适用 …`.
    That was right for full delivery (those fields were in the token the model
    got) and wrong the moment stage 4.3 started delivering the slim pack: it
    put the background fields straight back into the next turn and *contradicted*
    the pack — a probe score of 0.7478 read "方向 —" one line under a pack that
    says `direction_for_this_value: AI-generated`.

    So the line follows the token's own delivery stamp: slim restates the one
    score and the direction that travels with it; anything else (v2 replays,
    older batches) keeps the old wording, because those sessions did deliver
    those fields.
    """
    if token.get("model_delivered") == "slim":
        pack = EvidenceTokenizer.model_visible(token, request_mode=request_mode)
        score = pack.get("score") or {}
        if pack.get("status") == "failed":
            return (f"  - {pack.get('expert')}（{pack.get('evidence_id')}）："
                    "执行失败，**没有数值**（不是中性结果）")
        return (f"  - {pack.get('expert')}（{pack.get('evidence_id')}）："
                f"{score.get('name')}={score.get('value')}"
                f"（该值的方向：{score.get('direction_for_this_value') or score.get('direction')}）")
    likelihood = token.get("calibrated_likelihood") or {}
    p_fake = likelihood.get("Fake")
    direction = "—"
    if p_fake is not None:
        direction = "Fake" if float(p_fake) >= 0.5 else "Real"
    return (f"  - {token.get('source')}（{token.get('evidence_id')}）："
            f"P(Fake)={p_fake}（方向 {direction}），raw_metric={token.get('raw_metric')}，"
            f"适用 {token.get('applicability')}")


# Human-readable expert names used by the closing-gap check.  The model writes
# "PROBE"/"TruFor" far more often than the internal source names.
_EXPERT_LABELS = {
    "probe_dino_expert": "PROBE",
    "trufor_expert": "TruFor",
    "pim_expert": "PIM",
}
_EXPERT_ALIASES = {
    "probe_dino_expert": ("probe_dino_expert", "probe", "PROBE"),
    "trufor_expert": ("trufor_expert", "trufor", "TruFor"),
    "pim_expert": ("pim_expert", "pim", "PIM"),
}


def _expert_label(source: str, tool_names: Optional[Dict[str, str]] = None) -> str:
    return (tool_names or {}).get(source) or _EXPERT_LABELS.get(source, source)


def _cited_untried_experts(output: str, untried: List[str],
                           tool_names: Optional[Dict[str, str]] = None) -> List[str]:
    """
    Which still-callable experts does the closing text name as *not called*?

    This is deliberately narrow: it looks for a missing-call phrase around one
    of the expert's names, and skips mentions that themselves say the expert is
    unnecessary, unavailable, failed or unaffordable.  It is a review and
    feedback trigger, never a verdict rule.
    """
    if not output or not untried:
        return []
    called = (
        r"(?:调用|执行|使用|测量|评估|检测|"
        r"call(?:ed|ing)?|run|use[ds]?|measur(?:e|ed|ing)|"
        r"evaluat(?:e|ed|ing)|assess(?:ed|ing)?)")
    uncalled = (
        r"(?:未|没有|尚未|并未|未能|没能|not|never|without|"
        r"did\s+not|didn't|has\s+not|have\s+not|is\s+not|was\s+not)")
    justified = re.compile(
        r"(?:无需|无须|不必|不需要|不必要|没有必要|不适用|"
        r"no\s+need|not\s+necessary|not\s+applicable)", re.I)
    found: List[str] = []
    for source in untried:
        aliases = list(_EXPERT_ALIASES.get(source, (source,)))
        call_id = (tool_names or {}).get(source)
        if call_id and call_id not in aliases:
            aliases.append(call_id)
        alias = "(?:" + "|".join(re.escape(name) for name in aliases) + ")"
        patterns = (
            re.compile(rf"{uncalled}.{{0,24}}{called}.{{0,24}}{alias}", re.I),
            re.compile(rf"{alias}.{{0,24}}{uncalled}.{{0,12}}{called}", re.I),
            # "整图生成性未被 PROBE 评估": the negating word sits before the
            # expert name and the measurement verb after it.
            re.compile(rf"{uncalled}.{{0,24}}{alias}.{{0,12}}{called}", re.I),
            re.compile(rf"(?:缺少|缺乏|缺失|缺|missing|lack(?:s|ing)?).{{0,16}}{alias}",
                       re.I),
            # English "PROBE measurement is required ... but it has not been
            # called yet" puts the name and the missing-call phrase apart.
            re.compile(rf"{alias}.{{0,80}}{uncalled}\s+(?:been\s+)?{called}", re.I),
        )
        for pattern in patterns:
            for match in pattern.finditer(output):
                window = output[max(0, match.start() - 40):match.end() + 40]
                if justified.search(window):
                    continue
                found.append(source)
                break
            if source in found:
                break
    return found


def _closing_gap(output: str, candidate_verdict: Optional[dict], served,
                 measured_sources: Dict[str, str], failed_sources,
                 tool_names: Optional[Dict[str, str]] = None) -> Optional[dict]:
    """A legal Uncertain that names an untried, still-callable tool as the gap."""
    if (candidate_verdict or {}).get("verdict") != "Uncertain":
        return None
    untried = [source for source in (served or [])
               if source not in measured_sources and source not in failed_sources]
    cited = _cited_untried_experts(output, untried, tool_names)
    if not cited:
        return None
    return {
        "cited_experts": cited,
        "untried_experts": untried,
        # The model-facing record uses call IDs; the source lists above stay
        # for the audit and for old traces.
        "cited_tools": [_expert_label(source, tool_names) for source in cited],
        "untried_tools": [_expert_label(source, tool_names) for source in untried],
    }


_CONSISTENCY_SENTENCE_SPLIT = re.compile(r"[。；;\n]")
_CONSISTENCY_NEED_BEFORE = re.compile(
    r"(?<![不无未没])(?:需要|建议|应|可以|能|会|有助于|帮助|用于|补测|"
    r"复核|确认|解决|检查|影响|改变|评估|判断)\s*$", re.I)
_CONSISTENCY_ACTION = re.compile(
    r"(?:复核|补测|确认|解决|检查|影响|改变|评估|判断|覆盖)", re.I)
_CONSISTENCY_NEED_AFTER = re.compile(
    r"(?<![不无未没])(?:需要|建议|应|可以|能|会|有助于|帮助|用于|补测|"
    r"复核|确认|解决|检查|影响|改变|评估|判断)", re.I)
_CONSISTENCY_CONTEXT = re.compile(
    r"(?:疑点|缺口|覆盖|未覆盖|不确定|无法确认|分项|局部|区域|部位|"
    r"判断|结论|篡改|编辑|问题)", re.I)
_CONSISTENCY_JUSTIFIED = re.compile(
    r"(?:无需|无须|不必|不需要|不必要|不适用|不会改变|不会影响|"
    r"不会补|不能补|无法补|没有帮助|不能解决|无法解决|已足够|足够|"
    r"足以结案|现有证据足以|not\s+necessary|no\s+need|sufficient)", re.I)


def _closing_consistency_gap(output: str, candidate_verdict: Optional[dict],
                             untried: List[str],
                             capability_by_source: Dict[str, Optional[str]],
                             tool_names: Optional[Dict[str, str]] = None
                             ) -> Optional[dict]:
    """A verdict that says an untried tool can resolve a specific uncertainty.

    This is deliberately narrower than "the tool name and a modal verb occur
    near each other".  It requires a *single sentence* to contain both the
    tool and an explicit need/impact statement, plus a concrete suspicion or
    local conclusion for that statement to act on.  The two false positives
    from §14.46 are excluded:

    * "是否篡改需要结合原图判断。PIM 未调用，现有证据足以结案。" — the need
      and the tool are in different sentences, and the tool sentence says the
      evidence is sufficient.
    * "PIM 可以作为参考。当前疑点是自然边缘，可以结案。" — "can be used as a
      reference" is not a statement that PIM can resolve a specific suspicion.

    The 65749 positive remains: "这些硬边会影响是否后期合成的判断，需要 PIM
    复核。" is one sentence naming the suspicion, the impact and the tool.

    A bare mention, a justified skip ("无需 PIM", "已足够") or a local
    ``Uncertain`` with no such statement does not trigger.
    """
    verdict = candidate_verdict or {}
    uncertain_capabilities = set()
    if verdict.get("local_manipulation") == "Uncertain":
        uncertain_capabilities.add("local_manipulation")
    if verdict.get("whole_image_generation") == "Uncertain":
        uncertain_capabilities.add("whole_image_origin")
    if verdict.get("verdict") == "Uncertain":
        uncertain_capabilities.update(("local_manipulation", "whole_image_origin"))
    if not uncertain_capabilities:
        return None

    sentences = [part.strip() for part in
                 _CONSISTENCY_SENTENCE_SPLIT.split(output or "")
                 if part.strip()]
    cited: List[str] = []
    evidence: List[dict] = []
    for source in untried or []:
        capability = capability_by_source.get(source)
        if capability not in uncertain_capabilities:
            continue
        aliases = list(_EXPERT_ALIASES.get(source, (source,)))
        call_id = (tool_names or {}).get(source)
        if call_id and call_id not in aliases:
            aliases.append(call_id)
        alias_re = re.compile(
            r"(?:" + "|".join(re.escape(name) for name in aliases) + r")",
            re.I)
        for sentence in sentences:
            if not alias_re.search(sentence):
                continue
            if _CONSISTENCY_JUSTIFIED.search(sentence):
                continue
            matched = False
            for match in alias_re.finditer(sentence):
                before = sentence[max(0, match.start() - 60):match.start()]
                after = sentence[match.end():match.end() + 100]
                # "需要 PIM 复核": need before the tool, action after it.
                if (_CONSISTENCY_NEED_BEFORE.search(before)
                        and _CONSISTENCY_ACTION.search(after)):
                    matched = True
                # "PIM 会帮助确认未覆盖的疑点": tool, need/impact, then a
                # concrete suspicion/region/conclusion.
                elif (_CONSISTENCY_NEED_AFTER.search(after)
                      and _CONSISTENCY_ACTION.search(after)
                      and _CONSISTENCY_CONTEXT.search(after)):
                    matched = True
                if matched:
                    cited.append(source)
                    evidence.append({
                        "expert": source,
                        "tool": _expert_label(source, tool_names),
                        "capability": capability,
                        "phrase": sentence[:220],
                        "snippet": sentence,
                    })
                    break
            if source in cited:
                break
    if not cited:
        return None
    return {
        "cited_experts": cited,
        "cited_tools": [_expert_label(source, tool_names) for source in cited],
        "cited_capabilities": sorted(uncertain_capabilities),
        "evidence": evidence,
    }


def _local_tool_reported_missing(sentence: str,
                                 aliases: List[str]) -> bool:
    """Whether a sentence says this exact local tool was not measured.

    Unlike the broad closing-gap detector, the measured alias must be the
    direct object of the negation.  "未调用 PIM，因为 TruFor 已提供证据" must
    not be read as "TruFor was not called".
    """
    alias = "(?:" + "|".join(re.escape(value) for value in aliases) + ")"
    uncalled = r"(?:未|尚未|没有|并未|不曾)"
    called = r"(?:再)?(?:调用|测量|使用|测试|评估)"
    return bool(
        re.search(
            rf"{uncalled}{called}(?:过)?[，,、\s]{{0,4}}{alias}",
            sentence, re.I)
        or re.search(
            rf"{alias}\s*(?:[（(][^）)]{{0,40}}[）)])?\s*"
            rf"{uncalled}{called}",
            sentence, re.I))


def _bbox_iou(a, b) -> float:
    ay0, ax0, ay1, ax1 = [float(value) for value in a]
    by0, bx0, by1, bx1 = [float(value) for value in b]
    inter = (max(0.0, min(ay1, by1) - max(ay0, by0))
             * max(0.0, min(ax1, bx1) - max(ax0, bx0)))
    union = ((ay1 - ay0) * (ax1 - ax0)
             + (by1 - by0) * (bx1 - bx0) - inter)
    return inter / union if union > 0 else 0.0


def _cited_local_candidates(regions: List[dict],
                            candidates: List[dict]) -> List[dict]:
    """Candidates that the suspicious_regions actually cite, not every hotspot."""
    cited: List[dict] = []
    for region in regions or []:
        if not isinstance(region, dict):
            continue
        bbox = region.get("bbox")
        matched = []
        region_cid = region.get("candidate_id")
        if region_cid not in (None, ""):
            for candidate in candidates:
                if str(candidate.get("candidate_id")) == str(region_cid):
                    matched.append(candidate)
        if not matched and isinstance(bbox, list) and len(bbox) == 4:
            for candidate in candidates:
                candidate_bbox = candidate.get("bbox_normalized_1000")
                if (isinstance(candidate_bbox, list)
                        and len(candidate_bbox) == 4
                        and _bbox_iou(bbox, candidate_bbox) >= 0.5):
                    matched.append(candidate)
        if not matched:
            evidence_ids = {str(value)
                            for value in (region.get("evidence") or [])}
            for candidate in candidates:
                if evidence_ids & {
                        str(per_source.get("evidence_id"))
                        for per_source in (candidate.get("per_source") or {}).values()
                        if per_source.get("evidence_id")}:
                    matched.append(candidate)
        cited.extend(matched)
    return cited


def _candidate_is_strong(candidate: dict) -> bool:
    """The §14.113.1/§14.138 strong-own evidence flag (not a label).

    TruFor: own-region mean response >= 0.75 AND same-region reliability
    >= 0.60.  PIM: own-region mean response >= 0.90 (no reliability map).
    Shared with the model-visible candidate pack via candidate_policy.
    """
    return bool(candidate_strength_assessment(candidate or {}).get(
        "strong_candidate"))


def _pim_region_check(expert, requested_pixels, requested_norm,
                      prior_candidates, candidates, height, width) -> Optional[dict]:
    """§14.138 PIM requested-region response delivery (read-only view).

    Computes the PIM map statistics inside the exact bbox the model supplied
    to PIM (when one was supplied), maps it to any matching delivered
    candidate, and lists PIM's own independent candidates elsewhere.  When the
    model gave no bbox, no requested region is fabricated; instead the PIM map
    is summarised inside prior delivered TruFor candidate regions, explicitly
    labeled with their source.  Values come from the real PIM response map via
    PIMExpert.region_summary(); no new expert inference is run and candidate
    ranking is unchanged.
    """
    if expert is None or not callable(getattr(expert, "region_summary", None)):
        return None
    try:
        global_summary = expert.region_summary(
            None, None, "expert_high_response", (height, width)) or {}
    except Exception:  # noqa: BLE001
        global_summary = {}

    def _stats(summary):
        return {
            "mean_response": round(float(summary.get("pim_mean")), 6)
            if isinstance(summary.get("pim_mean"), (int, float)) else None,
            "peak_response": round(float(summary.get("pim_peak")), 6)
            if isinstance(summary.get("pim_peak"), (int, float)) else None,
            "high_response_fraction": round(float(summary.get("pim_high_fraction")), 6)
            if isinstance(summary.get("pim_high_fraction"), (int, float)) else None,
            "high_response_pixels": int(summary.get("high_response_pixels") or 0),
        }

    def _match(bbox):
        # Prefer the freshly built/merged candidate list over the pre-PIM
        # snapshot: a merged candidate can have a slightly wider union bbox
        # than the prior TruFor-only entry and carries the authoritative
        # same-region overlap information.
        for source_pool in (candidates or [], prior_candidates or []):
            pool = []
            for item in source_pool:
                if not isinstance(item, dict) or not item.get("candidate_id"):
                    continue
                cb = item.get("bbox_normalized_1000")
                if not (isinstance(cb, list) and len(cb) == 4):
                    continue
                iou = _bbox_iou(bbox, cb)
                if iou >= 0.5:
                    pool.append((iou, item))
            if pool:
                pool.sort(key=lambda pair: (-pair[0], str(pair[1].get("candidate_id"))))
                return pool[0][1]
        return None

    def _same_region_support(candidate):
        if not isinstance(candidate, dict):
            return False, "no matching delivered candidate"
        sources = set(candidate.get("sources") or [])
        if "trufor" in sources and "pim" in sources:
            overlap = candidate.get("overlap") or {}
            iou = overlap.get("mask_iou")
            if isinstance(iou, (int, float)):
                return True, f"same-region merged candidate (mask IoU={round(float(iou), 4)})"
            return True, "same-region merged candidate"
        return False, "no same-region TruFor/PIM mask overlap for this candidate"

    details = {
        "schema": "pim_region_check/1",
        "requested_region": None,
        "prior_candidate_regions": [],
        "independent_candidates": [],
        "independent_candidate_details": [],
        "actual_high_response": {
            "bbox_normalized_1000": (
                global_summary.get("pim_high_response_bbox_normalized_1000")
                if global_summary.get("has_significant_high_response") else None),
            "peak_response": (
                round(float(global_summary.get("pim_peak")), 6)
                if isinstance(global_summary.get("pim_peak"), (int, float)) else None),
            "high_response_pixels_global": int(
                global_summary.get("high_response_pixels") or 0)
            if global_summary.get("has_significant_high_response") else 0,
            "has_high_response": bool(
                global_summary.get("has_significant_high_response")),
        },
    }
    matched = None
    requested_bbox = None
    if requested_pixels is not None and requested_norm is not None:
        try:
            summary = expert.region_summary(
                requested_pixels, requested_norm, "model_bbox", (height, width)) or {}
        except Exception:  # noqa: BLE001
            summary = {}
        bbox = (summary.get("requested_region_normalized_1000")
                or [int(v) for v in requested_norm])
        requested_bbox = bbox
        matched = _match(bbox)
        same_support, basis = _same_region_support(matched)
        response_present = int(summary.get("high_response_pixels") or 0) > 0
        if not same_support and response_present:
            basis = ("PIM has high response inside the requested bbox, but no "
                     "same-region TruFor/PIM overlap is recorded for a merged candidate")
        elif not same_support and not response_present:
            basis = ("PIM high-response pixels inside the requested bbox = 0; "
                     "no same-region support for this requested region")
        details["requested_region"] = {
            "candidate_id": matched.get("candidate_id") if matched else None,
            "bbox": bbox,
            "source": "model_bbox",
            **_stats(summary),
            "same_region_support": bool(same_support),
            "same_region_support_basis": basis,
        }
    # Independent PIM candidates: PIM owns them and they are not the matched
    # requested candidate and not an overlap of a prior delivered candidate.
    prior_boxes = [item.get("bbox_normalized_1000")
                   for item in (prior_candidates or [])
                   if isinstance(item, dict)
                   and isinstance(item.get("bbox_normalized_1000"), list)]
    for item in candidates or []:
        if not isinstance(item, dict) or "pim" not in (item.get("sources") or []):
            continue
        cid = item.get("candidate_id")
        if matched is not None and cid == matched.get("candidate_id"):
            continue
        cb = item.get("bbox_normalized_1000")
        if (isinstance(cb, list) and requested_bbox is not None
                and _bbox_iou(cb, requested_bbox) >= 0.20):
            # Overlaps the requested review region: not an independent candidate.
            continue
        if isinstance(cb, list) and any(
                _bbox_iou(cb, pb) >= 0.20 for pb in prior_boxes if len(pb) == 4):
            # A PIM response over the prior candidate's own region is a
            # same-region response, not an independent candidate elsewhere.
            continue
        mean = item.get("mean_response")
        band = None
        try:
            from state_machine.evidence_tokenizer import local_response_band
            band = local_response_band(mean)
        except Exception:  # noqa: BLE001
            band = None
        details["independent_candidates"].append(cid)
        details["independent_candidate_details"].append({
            "candidate_id": cid,
            "bbox": cb,
            "mean_response": round(float(mean), 6)
            if isinstance(mean, (int, float)) else None,
            "response_band": band,
            "sources": list(item.get("sources") or []),
        })
    # No model-requested bbox was supplied: do not invent a requested region.
    # If PIM follows prior delivered candidates, report PIM's response inside
    # those candidate regions explicitly as a prior-candidate source.
    if details["requested_region"] is None:
        seen = set()
        for prior in prior_candidates or []:
            if not isinstance(prior, dict) or not prior.get("candidate_id"):
                continue
            cid = prior.get("candidate_id")
            if cid in seen:
                continue
            seen.add(cid)
            bbox = prior.get("bbox_normalized_1000")
            if not (isinstance(bbox, list) and len(bbox) == 4):
                continue
            try:
                transform = CoordinateTransformer.transform(bbox, width, height)
                summary = expert.region_summary(
                    transform["region_pixels"], bbox,
                    "prior_trufor_candidate", (height, width)) or {}
            except Exception:  # noqa: BLE001
                continue
            # Use the candidate from the post-merge list if it exists, so the
            # same-region flag reflects the actual merged candidate overlap;
            # otherwise fall back to the prior candidate record.
            current = next((item for item in (candidates or [])
                            if isinstance(item, dict)
                            and item.get("candidate_id") == cid), prior)
            same_support, basis = _same_region_support(current)
            stats = _stats(summary)
            if not same_support and stats["high_response_pixels"] > 0:
                basis = ("PIM responds inside this prior candidate region, but "
                         "no same-region merged candidate overlap is recorded")
            elif not same_support and stats["high_response_pixels"] == 0:
                basis = ("PIM high-response pixels inside this prior candidate "
                         "region = 0")
            details["prior_candidate_regions"].append({
                "candidate_id": cid,
                "bbox": bbox,
                "source": "prior_trufor_candidate",
                **stats,
                "same_region_support": bool(same_support),
                "same_region_support_basis": basis,
            })
            if len(details["prior_candidate_regions"]) >= 3:
                break
    details["region_roles"] = {
        "requested_region": (
            "the exact bbox supplied on this PIM call; absent/None when no bbox "
            "was supplied. It is the region you asked PIM to inspect, not a "
            "detected candidate."),
        "detected_candidates": (
            "regions where PIM actually found high response: `requested_region` "
            "if it matched a delivered candidate, `prior_candidate_regions` "
            "(labeled prior TruFor regions), `independent_candidates` and "
            "`actual_high_response`. These are the expert's real response "
            "locations."),
        "final_suspicious_region": (
            "the bbox you choose in verdict suspicious_regions; it must cite "
            "an actual detected/measured region for that area or explain a "
            "semantic expansion anchored on a detected candidate, and cannot "
            "silently treat a low-response requested region as an expert "
            "high-response confirmation."),
    }
    details["note"] = (
        "PIM has no image-level score and no reliability map; these values come "
        "from the real PIM response map already measured (not a new expert "
        "call). Keep requested region, detected candidate and final suspicious "
        "region distinct. `requested_region` reports the exact bbox supplied on "
        "the PIM call (absent/None when no bbox was supplied); "
        "`prior_candidate_regions` are labeled as prior TruFor candidate "
        "regions, not a model request. `independent_candidates` are PIM's own "
        "candidates elsewhere; different-region responses are evaluated "
        "separately and are not same-region corroboration. If the requested "
        "region response is low while a candidate elsewhere is high, state "
        "which region each result belongs to; you may shift focus to the "
        "detected candidate but should say why.")
    return details


def _local_tampered_overall_conflict(candidate: Optional[dict]) -> bool:
    """The project's hard consistency rule, used by the final gate."""
    candidate = candidate or {}
    return (str(candidate.get("local_manipulation") or "").strip().lower()
            == "tampered"
            and candidate.get("verdict") != "Fake")


def _strip_system_feedback_wrapper(text: Optional[str]) -> str:
    body = str(text or "").strip()
    if body.startswith("[System:"):
        body = body[len("[System:"):].strip()
    if body.endswith("]"):
        body = body[:-1].strip()
    return body


def _final_validation_feedback(overall: str, local: str, *,
                               extra_final_only: bool = False,
                               other_feedback: Optional[str] = None) -> str:
    """One rewrite request; it never changes the label or calls a tool.

    §14.154: the label conflict is checked before ordinary closing reviews,
    and its feedback states the four rules explicitly.  Any other closing
    issue from the same verdict is merged into this one feedback (conflict
    first) so the model spends one rewrite turn instead of several.
    """
    text = (
        "[System: 最终裁决一致性校验（优先）：当前正式裁决写 "
        f"local_manipulation={local}，但总体 verdict={overall}。"
        "项目规则要求：local_manipulation=Tampered 时，总体 verdict 必须为 Fake。"
        "请明确按以下四点判断："
        "（1）总体 Fake 表示整图生成或局部篡改任一成立即可，不要求两项同时成立；"
        "（2）PROBE 低分仅减弱整图 AI 生成嫌疑，不能否定已经成立的局部编辑；"
        "（3）即使底图是真实拍摄，只要局部 Tampered 成立，总体仍应为 Fake；"
        "（4）请保留已有且有证据支持的局部判断与定位（局部 bbox、evidence_id "
        "和候选依据），不得仅为满足标签一致性把局部 Tampered 降级为 Uncertain "
        "或 Not tampered。"
        "请基于已有证据重新输出正式裁决：若保留有证据支持的局部 Tampered，"
        "总体 verdict 必须改为 Fake；只有当你依据具体局部证据认为 Tampered "
        "不成立时，才可修改局部标签，并在 reasoning/report 中说明局部 "
        "evidence_id、候选区域、响应值/同区可靠性或具体结构依据。"
    )
    if extra_final_only:
        text += (
            "这是本会话唯一一次额外的 final-only 正式裁决纠正机会：本轮不重新"
            "开放调查、不调用专家、不执行普通 LAST CHECK，只依据已有证据重写 "
            "<reasoning>、report 和完整 <verdict>，不要输出 <call_x> 或 "
            "<finish_investigation>。"
        )
    else:
        text += (
            "本轮只重写正式裁决，不要输出 <call_x> 或 <finish_investigation>，"
            "不要调用新的专家。"
        )
    if other_feedback:
        text += (
            "\n同一份结案同时存在的其他结案问题（标签冲突优先；请在同一次"
            "重写中一并修正，不要拆成多轮）：\n"
            + _strip_system_feedback_wrapper(other_feedback)
        )
    text += "控制器不修改你的标签，最终标签由你依据已有证据重新输出。]"
    return text


def _validation_other_review_entries(entries, registry=None) -> List[dict]:
    """Review entries for merger with the label-conflict feedback.

    The label-conflict coverage issue is represented by the dedicated
    final-validation feedback itself, so it is removed here to avoid giving
    two conflicting instructions (especially a suggestion to downgrade the
    local label merely for consistency).  Copy the entries so the original
    review check records stay intact for audit.
    """
    out: List[dict] = []
    for entry in entries or []:
        if not isinstance(entry, dict):
            continue
        if entry.get("kind") == "coverage_review":
            details = [
                item for item in (entry.get("issue_details") or [])
                if isinstance(item, dict)
                and item.get("code") != "overall_not_fake_with_local_tampered"]
            issues = [
                str(item.get("code")) for item in details if item.get("code")]
            if not issues:
                issues = [
                    str(code) for code in (entry.get("issues") or [])
                    if code != "overall_not_fake_with_local_tampered"]
            if not details and not issues:
                continue
            clone = dict(entry)
            clone["issue_details"] = details
            clone["issues"] = issues
            if details:
                clone["note"] = coverage_note(details, registry)
                clone["final_note"] = coverage_final_note(details, registry)
            out.append(clone)
        else:
            out.append(entry)
    return out


def _build_turn_accounting(model_turn_count: int, turn_budget: int,
                           expert_call_count: int, extra_turns: int,
                           *, trigger_reason: Optional[str] = None,
                           extra_trigger_reason: Optional[str] = None,
                           validation_status: Optional[str] = None) -> dict:
    """Separate ordinary investigation/verdict turns from the one extra
    final-only validation correction turn (§14.154)."""
    extra_n = int(extra_turns or 0)
    total_n = int(model_turn_count or 0)
    return {
        "normal_model_turns": max(0, total_n - extra_n),
        "extra_final_validation_turns": extra_n,
        "total_model_turns": total_n,
        "normal_turn_budget": int(turn_budget),
        "expert_call_count": int(expert_call_count or 0),
        "trigger_reason": trigger_reason,
        "extra_trigger_reason": extra_trigger_reason,
        "verdict_validation_status": validation_status,
    }


def _local_evidence_snapshot(evidence_chain) -> dict:
    tokens = []
    for token in evidence_chain or []:
        if not isinstance(token, dict):
            continue
        if str(token.get("capability") or "") != "local_manipulation":
            continue
        tokens.append({
            "evidence_id": token.get("evidence_id"),
            "source": token.get("source"),
            "status": token.get("status", "measured"),
            "raw_metric": token.get("raw_metric"),
            "support": token.get("support"),
            "direction_for_this_value": token.get("direction_for_this_value"),
            "reliability": token.get("reliability"),
            "calibrated_likelihood": token.get("calibrated_likelihood"),
        })
    candidates = []
    for item in _latest_candidate_regions(evidence_chain):
        if not isinstance(item, dict):
            continue
        try:
            strong = bool(_candidate_is_strong(item))
        except Exception:  # noqa: BLE001
            strong = False
        candidates.append({
            "candidate_id": item.get("candidate_id"),
            "bbox_normalized_1000": item.get("bbox_normalized_1000"),
            "sources": list(item.get("sources") or []),
            "mean_response": item.get("mean_response"),
            "reliability": item.get("reliability"),
            "strong_candidate": strong,
        })
    return {
        "local_tokens": tokens,
        "candidate_regions": candidates,
    }


def _build_local_downgrade_audit(*, original_output: Optional[str],
                                 original_verdict: Optional[str],
                                 original_local: Optional[str],
                                 final_output: Optional[str],
                                 final_verdict: dict,
                                 final_local: Optional[str],
                                 evidence_chain) -> Optional[dict]:
    """Audit a Tampered -> non-Tampered correction (§14.154).

    The controller never edits labels.  When the MLLM resolves a label
    conflict by downgrading the local label, record before/after labels,
    reasoning/report, evidence and an explicit classification so a reasonable
    re-judgment can be told apart from a downgrade made merely to clear the
    consistency rule.
    """
    if str(original_local or "").strip().lower() != "tampered":
        return None
    final_canonical = str(final_local or "").strip()
    if final_canonical.lower() == "tampered":
        return None
    original_parsed = Parser.parse_verdict(original_output or "") or {}
    final_parsed = Parser.parse_verdict(final_output or "") or {}
    original_reasoning = Parser.parse_reasoning(original_output or "") or ""
    final_reasoning = Parser.parse_reasoning(final_output or "") or ""
    original_report = original_parsed.get("report") or ""
    final_report = (final_parsed.get("report")
                    or (final_verdict or {}).get("report") or "")
    after_text = "\n".join(
        part for part in (final_reasoning, final_report) if part)
    evidence = _local_evidence_snapshot(evidence_chain)
    known_ids = {
        str(token.get("evidence_id")) for token in (evidence_chain or [])
        if isinstance(token, dict) and token.get("evidence_id")}
    cited_ids = sorted(set(_EVIDENCE_ID.findall(after_text)))
    cited_measured = [eid for eid in cited_ids if eid in known_ids]
    grounding = {
        "complete_evidence_id_cited": bool(cited_measured),
        "candidate_reference": bool(re.search(
            r"(候选|candidate|c\d+|bbox|热区|位置|区域|"
            r"strong_candidate|strength_basis)", after_text, re.I)),
        "metric_or_reliability": bool(re.search(
            r"(响应|response|可靠|reliability|均值|mean|峰值|peak|"
            r"0\.\d+|非强|弱证据)", after_text, re.I)),
        "structure_or_evidence": bool(re.search(
            r"(证据|evidence|结构|水印|接缝|纹理|边缘|内容变化|"
            r"原图|画面)", after_text, re.I)),
        "explicit_local_reason": bool(re.search(
            r"(证据不足|不成立|无法支持|不再支持|误报|false\s+positive|"
            r"自然结构|解释|弱证据|可靠性低|不充分|非强候选)", after_text, re.I)),
    }
    conflict_framing = bool(re.search(
        r"(仅为.{0,10}(?:满足|消除|避免|符合)|为了.{0,10}(?:一致|满足|消除|避免)|"
        r"为避免.{0,12}(?:冲突|不一致|标签)|消除.{0,12}冲突|"
        r"一致性(?:要求|校验)|标签冲突|满足规则|按要求改为|"
        r"只是.{0,8}改为|只为.{0,10}(?:一致|冲突))", after_text, re.I))
    evidence_grounded = bool(
        grounding["complete_evidence_id_cited"]
        or sum(1 for key in (
            "candidate_reference", "metric_or_reliability",
            "structure_or_evidence", "explicit_local_reason")
               if grounding[key]) >= 2
        or (grounding["explicit_local_reason"]
            and (grounding["candidate_reference"]
                 or grounding["metric_or_reliability"])))
    if conflict_framing and not evidence_grounded:
        classification = "downgrade_merely_to_clear_conflict"
    elif evidence_grounded:
        classification = "reasonable_rejudgment"
    else:
        classification = "unclear"
    strong_candidates = [
        item for item in evidence["candidate_regions"]
        if item.get("strong_candidate")]
    return {
        "schema": "local_downgrade_audit/1",
        "classification": classification,
        "classification_basis": {
            **grounding,
            "conflict_framing_present": conflict_framing,
            "evidence_grounded": evidence_grounded,
        },
        "before": {
            "verdict": original_verdict,
            "local_manipulation": original_local,
            "suspicious_regions": original_parsed.get(
                "suspicious_regions") or [],
            "reasoning": original_reasoning,
            "report": original_report,
        },
        "after": {
            "verdict": (final_verdict or {}).get("verdict"),
            "local_manipulation": final_local,
            "suspicious_regions": (
                (final_verdict or {}).get("suspicious_regions")
                or final_parsed.get("suspicious_regions") or []),
            "reasoning": final_reasoning,
            "report": final_report,
        },
        "evidence": evidence,
        "original_evidence_support": {
            "local_measurement_present": bool(evidence["local_tokens"]),
            "local_evidence_ids": [
                item.get("evidence_id") for item in evidence["local_tokens"]
                if item.get("evidence_id")],
            "strong_local_candidate_present": bool(strong_candidates),
            "strong_candidate_ids": [
                item.get("candidate_id") for item in strong_candidates],
        },
        "reason": final_reasoning or final_report,
    }


def _local_closing_gap(output: str, candidate_verdict: Optional[dict],
                       measured_local_sources: List[str],
                       measured_sources: Dict[str, str],
                       tool_names: Optional[Dict[str, str]] = None,
                       candidates: Optional[List[dict]] = None,
                       ) -> Optional[dict]:
    """Measured local tools described as missing, or ungrounded Tampered.

    §14.113.2: the model may keep a stale pre-local paragraph after a local
    return (``eb_gen_026_bird__edited``) or put a full-image bbox in a
    ``local_manipulation=Tampered`` verdict.  This is a review trigger, not a
    label override: the model must reconcile the latest tool status and either
    ground the local label in a local candidate or change the label.
    """
    verdict = candidate_verdict or {}
    issues: List[str] = []
    evidence: List[dict] = []
    local_sources = [source for source in measured_local_sources
                     if source in measured_sources]
    if not local_sources:
        return None

    sentences = [part.strip() for part in
                 _CONSISTENCY_SENTENCE_SPLIT.split(output or "")
                 if part.strip()]
    for source in local_sources:
        aliases = list(_EXPERT_ALIASES.get(source, (source,)))
        call_id = (tool_names or {}).get(source)
        if call_id and call_id not in aliases:
            aliases.append(call_id)
        find_ids = [str(measured_sources[source])] if measured_sources.get(source) else []
        for sentence in sentences:
            if find_ids and any(evidence_id in sentence for evidence_id in find_ids):
                continue
            if not any(re.search(re.escape(alias), sentence, re.I)
                       for alias in aliases):
                continue
            if _local_tool_reported_missing(sentence, aliases):
                issues.append("measured_tool_reported_missing")
                evidence.append({
                    "tool": _expert_label(source, tool_names),
                    "evidence_id": measured_sources[source],
                    "phrase": sentence[:220],
                })
                break

    if local_sources:
        match = _LOCAL_MISSING_GENERIC.search(output or "")
        if match and "measured_tool_reported_missing" not in issues:
            issues.append("measured_tool_reported_missing")
            evidence.append({
                "tool": "local_manipulation",
                "evidence_id": ", ".join(
                    str(measured_sources[source]) for source in local_sources
                    if measured_sources.get(source)),
                "phrase": match.group(0)[:220],
            })

    regions = verdict.get("suspicious_regions") or []
    local_evidence_ids = {
        evidence_id for source, evidence_id in measured_sources.items()
        if source in local_sources and evidence_id}
    if verdict.get("local_manipulation") == "Tampered":
        grounded = False
        for region in regions:
            if not isinstance(region, dict):
                continue
            bbox = region.get("bbox")
            if not (isinstance(bbox, list) and len(bbox) == 4):
                continue
            try:
                y0, x0, y1, x1 = [float(value) for value in bbox]
            except (TypeError, ValueError):
                continue
            area = max(0.0, min(1000.0, y1) - max(0.0, y0)) * \
                max(0.0, min(1000.0, x1) - max(0.0, x0)) / 1_000_000.0
            if area >= 0.95 or region.get("scope") == "global_range":
                continue
            region_ids = {str(value) for value in (region.get("evidence") or [])}
            if local_evidence_ids & region_ids:
                grounded = True
                break
        if not grounded:
            issues.append("tampered_without_local_region")
        cited_candidates = _cited_local_candidates(
            regions, candidates or [])
        if candidates and not any(
                _candidate_is_strong(item) for item in cited_candidates):
            issues.append("tampered_without_strong_candidate")

    if not issues:
        return None
    return {
        "issues": sorted(set(issues)),
        "tools": [_expert_label(source, tool_names) for source in local_sources],
        "evidence_ids": [measured_sources[source] for source in local_sources],
        "evidence": evidence,
    }


_LOCAL_EXPLANATION_PATTERNS = {
    "location": re.compile(
        r"(位置|区域|部位|热区|响应|坐标|归一化|bbox|\[\s*\d+\s*,\s*\d+|"
        r"region|location|area|hotspot|response|bounding box)", re.I),
    "visible": re.compile(
        r"(原图|图像|画面|可见|内容|边缘|水印|纹理|背景|边界|物体|人物|"
        r"面部|文字|天空|地面|content|visible|edge|watermark|texture|"
        r"background|boundary|object|face|text|scene)", re.I),
    "effect": re.compile(
        r"(局部|判断|结论|支持|削弱|不足|不确定|篡改|tampered|uncertain|"
        r"local|judgment|conclusion|support|weaken|candidate|not tampered)", re.I),
    "reliability": re.compile(r"(可靠|置信|confidence|reliability)", re.I),
}


def _local_explanation_block(output: str) -> str:
    """The action block that follows a local-evidence return."""
    planning = Parser.parse_planning(output)
    reasoning = Parser.parse_reasoning(output)
    if re.search(r"(?is)<verdict\b", output):
        return reasoning or ""
    if re.search(r"(?is)<call_\w+", output):
        return planning or ""
    return planning if planning is not None else (reasoning or "")


def local_explanation_components(output: str,
                                 need_trufor: bool = False) -> Dict[str, bool]:
    """Broad natural-language coverage flags for the post-local explanation.

    This is an audit, not a gate: the prompt asks for one or two natural
    sentences, so there is deliberately no fixed heading or field requirement
    and no correction is sent when a flag is absent.  The model may phrase the
    explanation as ordinary Chinese/English prose.
    """
    block = _local_explanation_block(output or "")
    components = {
        key: bool(pattern.search(block))
        for key, pattern in _LOCAL_EXPLANATION_PATTERNS.items()
    }
    components["trufor_required"] = bool(need_trufor)
    return components


def local_explanation_observed(output: str,
                               need_trufor: bool = False) -> bool:
    components = local_explanation_components(output, need_trufor)
    required = ("location", "visible", "effect")
    if not all(components.get(key) for key in required):
        return False
    return bool(components.get("reliability")) if need_trufor else True


def _latest_candidate_regions(evidence_chain: List[dict]) -> List[dict]:
    for token in reversed(evidence_chain or []):
        candidates = token.get("candidate_regions")
        if isinstance(candidates, list):
            return [item for item in candidates if isinstance(item, dict)]
    return []


def _last_check_evidence_key(evidence_chain: List[dict]) -> tuple:
    """Identity of the valid evidence state, independent of model wording."""
    return tuple(sorted(
        str(token.get("evidence_id"))
        for token in evidence_chain or []
        if token.get("evidence_id")
        and token.get("status", "measured") != "failed"))


def _last_check_issue_key(kind: str, code: str, evidence_key: tuple,
                          detail=()) -> tuple:
    """Substantive issue identity used to avoid repeating the same feedback."""
    return (kind, code, evidence_key, tuple(detail or ()))


def _candidate_is_local(candidate: dict) -> bool:
    bbox = candidate.get("bbox_normalized_1000")
    if bbox == [0, 0, 1000, 1000]:
        return False
    area = candidate.get("area_fraction")
    return not (isinstance(area, (int, float)) and float(area) >= 0.98)


_CANDIDATE_FOLLOWUP_INSTRUCTION = (
    CANDIDATE_EVIDENCE_POLICY_CN
    + " 这些是复核后局部专家返回的新增或更新候选；候选只是证据引用，不是标签。"
    "证据不足时可继续调用可用工具或保留 Uncertain。"
)


def _candidate_changed(previous: dict, current: dict) -> bool:
    for key in ("bbox_normalized_1000", "sources", "mean_response",
                "area_fraction", "reliability"):
        left = previous.get(key)
        right = current.get(key)
        if key == "sources":
            left = sorted(left or [])
            right = sorted(right or [])
        if left != right:
            return True
    return False


def _candidate_followup_hint(candidates: List[dict],
                             previous: List[dict],
                             checks: List[dict]) -> Optional[dict]:
    """Candidates that appeared or changed after a LAST CHECK retest.

    This is an evidence-return hint, not another independent LAST CHECK: it is
    attached to the local expert's returned evidence and is not counted as a
    reviewer feedback.  Only material local candidates are eligible.
    """
    if not checks:
        return None
    previous_by_id = {
        item.get("candidate_id"): item
        for item in previous or []
        if isinstance(item, dict) and item.get("candidate_id")}
    changed = []
    for item in candidates or []:
        if not isinstance(item, dict) or not _candidate_is_local(item):
            continue
        candidate_id = item.get("candidate_id")
        if not candidate_id:
            continue
        old = previous_by_id.get(candidate_id)
        if old is not None and not _candidate_changed(old, item):
            continue
        changed.append({
            "candidate_id": candidate_id,
            "bbox_normalized_1000": item.get("bbox_normalized_1000"),
            "sources": item.get("sources"),
            "mean_response": item.get("mean_response"),
            "reliability": item.get("reliability"),
            "reliability_source": item.get("reliability_source"),
        })
    if not changed:
        return None
    return {
        "reason": "local_candidate_after_last_check",
        "candidate_ids": [item["candidate_id"] for item in changed],
        "candidates": changed,
        "last_check_kinds": [check.get("kind") for check in checks
                             if isinstance(check, dict) and check.get("kind")],
        "instruction": (
            CANDIDATE_EVIDENCE_POLICY_CN
            + " 这些是复核后局部专家返回的新增或更新候选；候选只是证据引用，"
              "不是标签。证据不足时可继续调用可用工具或保留 Uncertain。"),
    }


def _normalize_measured_tool_status(text: str,
                                    measured_tools: List[str]) -> tuple[str, int]:
    """Remove a status contradiction when a measured tool is called uncalled."""
    corrected = text or ""
    changes = 0
    display = {"pim": "PIM", "trufor": "TruFor", "probe": "PROBE"}
    for tool in measured_tools:
        escaped = re.escape(tool)
        pattern = re.compile(
            rf"(?i)(?:\b{escaped}\b\s*(?:工具)?\s*(?:未调用|未使用|未测量|未执行)"
            rf"|(?:未调用|未使用|未测量|未执行)\s*(?:的)?\s*(?:工具)?\s*\b{escaped}\b)")
        corrected, count = pattern.subn(
            f"{display.get(tool.lower(), tool)} 已测量", corrected)
        changes += count
    return corrected, changes


_COORDINATE_GROUP = re.compile(
    r"\[\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)\s*\]")
_EXCLUSION_BASIS = re.compile(
    r"(水印|自然边缘|自然纹理|自然过渡|压缩|块效应|噪点|阴影|光照|背景|"
    r"接缝|纹理|边缘|过渡|模糊|JPEG|logo|watermark|compression|"
    r"texture|edge|shadow|lighting|background|boundary|transition)", re.I)
# Generic stale-status wording, e.g. "局部编辑未测量" after TruFor/PIM have
# already been measured.  Tool-specific matches are handled separately.
_LOCAL_MISSING_GENERIC = re.compile(
    r"(局部(?!工具)(?:编辑|篡改|证据|判断)?[，,、\s]{0,4}"
    r"(?:尚未|未|没有|并未|不曾)(?:测量|验证|执行)|"
    r"(?:尚未|未|没有|并未|不曾)(?:测量|验证|执行)[，,、\s]{0,4}"
    r"局部(?:编辑|篡改|证据|判断))", re.I)


def _candidate_segment_has_reference(segment: str, candidate: dict) -> bool:
    cid = str(candidate.get("candidate_id") or "")
    if cid and re.search(r"\b" + re.escape(cid) + r"\b", segment, re.I):
        return True
    bbox = candidate.get("bbox_normalized_1000")
    if not (isinstance(bbox, list) and len(bbox) == 4):
        return False
    wanted = tuple(int(round(float(v))) for v in bbox)
    for match in _COORDINATE_GROUP.finditer(segment):
        if tuple(int(v) for v in match.groups()) == wanted:
            return True
    return False


def _candidate_explained(output: str, candidate: dict) -> bool:
    """Candidate ID or exact bbox plus a concrete exclusion basis in one sentence."""
    for segment in re.split(r"[。；;\n]", output or ""):
        if (_candidate_segment_has_reference(segment, candidate)
                and _EXCLUSION_BASIS.search(segment)):
            return True
    return False


_CANDIDATE_ASSESSMENT_TERMS = ("支持编辑", "可解释", "仍存疑")


def _candidate_assessment_audit(output: str,
                                candidates: List[dict]) -> dict:
    """Check that material candidates are assessed by ID and verdict term."""
    assessments = []
    cited = set()
    for segment in re.split(r"[。；;\n]", output or ""):
        for candidate in candidates or []:
            if not isinstance(candidate, dict) or not _candidate_is_local(candidate):
                continue
            cid = str(candidate.get("candidate_id") or "")
            if not cid or not re.search(r"\b" + re.escape(cid) + r"\b",
                                        segment, re.I):
                continue
            term = next((item for item in _CANDIDATE_ASSESSMENT_TERMS
                         if item in segment), None)
            if term:
                cited.add(cid)
                assessments.append({"candidate_id": cid, "assessment": term})
    material = [str(item.get("candidate_id"))
                for item in candidates or []
                if isinstance(item, dict) and _candidate_is_local(item)
                and item.get("candidate_id")]
    return {
        "status": "pass" if all(cid in cited for cid in material) else "partial",
        "cited_ids": sorted(cited),
        "unassessed_ids": [cid for cid in material if cid not in cited],
        "assessments": assessments,
        "terms": list(_CANDIDATE_ASSESSMENT_TERMS),
    }


def _candidate_exclusion_gap(output: str,
                             candidates: List[dict]) -> Optional[dict]:
    """The Not-tampered candidate hasn't addressed a material local hotspot."""
    material = [item for item in candidates
                if isinstance(item, dict) and _candidate_is_local(item)]
    unexplained = [item for item in material
                   if not _candidate_explained(output, item)]
    if not unexplained:
        return None
    return {
        "candidates": unexplained,
        "candidate_ids": [item.get("candidate_id") for item in unexplained],
        "bboxes": [item.get("bbox_normalized_1000") for item in unexplained],
        "sources": [item.get("sources") for item in unexplained],
        "reliabilities": [item.get("reliability") for item in unexplained],
    }


_SPECIFIC_EXCLUSION = re.compile(r"(水印|watermark|logo|接缝|seam)", re.I)
_NEGATED_SPECIFIC = re.compile(
    r"(无|没有|未见|未发现|不存在|not|no)\s*(?:明显|任何)?\s*$", re.I)


def _candidate_has_specific_exclusion(output: str, candidate: dict) -> bool:
    """A concrete watermark/seam, not a generic background/texture, explains it."""
    for segment in re.split(r"[。；;\n]", output or ""):
        if not _candidate_segment_has_reference(segment, candidate):
            continue
        for match in _SPECIFIC_EXCLUSION.finditer(segment):
            prefix = segment[max(0, match.start() - 12):match.start()]
            if not _NEGATED_SPECIFIC.search(prefix):
                return True
    return False


def _candidate_policy_gap(output: str, candidates: List[dict],
                          verdict: dict) -> Optional[dict]:
    """Policy trigger for the one Not-tampered candidate LAST CHECK.

    Strong same-region evidence (TruFor mean >= 0.5, reliability >= 0.7 and a
    real TruFor/PIM overlap) or low same-region reliability cannot be closed
    as Not tampered by a generic background/texture explanation.
    """
    if (verdict or {}).get("local_manipulation") != "Not tampered":
        return None
    flagged = []
    reasons = []
    for candidate in candidates or []:
        if not isinstance(candidate, dict) or not _candidate_is_local(candidate):
            continue
        if _candidate_has_specific_exclusion(output, candidate):
            continue
        per_source = candidate.get("per_source") or {}
        trufor = per_source.get("trufor") or {}
        mean = trufor.get("mean_response", candidate.get("mean_response"))
        reliability = trufor.get("reliability", candidate.get("reliability"))
        overlap = candidate.get("overlap") or {}
        strong = (
            isinstance(mean, (int, float)) and float(mean) >= 0.5
            and isinstance(reliability, (int, float))
            and float(reliability) >= 0.7
            and bool(overlap.get("high_response_pixels")))
        weak = (isinstance(reliability, (int, float))
                and float(reliability) < 0.5)
        if strong or weak:
            flagged.append(candidate)
            reasons.append({
                "candidate_id": candidate.get("candidate_id"),
                "reason": ("strong_same_region_evidence" if strong
                           else "low_reliability"),
            })
    if not flagged:
        return None
    return {
        "candidates": flagged,
        "candidate_ids": [item.get("candidate_id") for item in flagged],
        "bboxes": [item.get("bbox_normalized_1000") for item in flagged],
        "sources": [item.get("sources") for item in flagged],
        "reliabilities": [item.get("reliability") for item in flagged],
        "reasons": reasons,
    }


_TRUFOR_NAME = re.compile(r"\btru\s*for\b|trufor", re.I)
_PIM_NAME = re.compile(r"\bpim\b", re.I)
_PAIR_NAME = re.compile(r"两位(?:局部)?专家|两个专家|双专家")
_SAME_REGION_CLAIM = re.compile(
    r"(同区|同一区域|相同区域|同一处|同一部位|一致响应|响应重叠|热区重叠|"
    r"相互重叠|重叠|共同支持|相互支持|共同验证|"
    r"在.{0,10}区域.{0,16}(?:均|都)|在.{0,10}处.{0,16}(?:均|都))", re.I)
_NEGATED_SAME_REGION = re.compile(
    r"(不在同一|并非同区|不是同一|不同区域|不同热区|不重叠|无交集|无实际交集|"
    r"无重叠|没有重叠|无.{0,12}重叠|没有.{0,12}重叠|"
    r"无.{0,12}交集|没有.{0,12}交集|各自热区|分别位于|"
    r"无同区|没有同区|未.{0,8}同区|不.{0,8}同区|"
    r"无.{0,12}(?:同区交叠|同区重叠|同区支持|交叠|相互印证|互相印证)|"
    r"没有.{0,12}(?:同区交叠|同区重叠|同区支持|交叠|相互印证|互相印证)|"
    r"不足以.{0,16}(?:支持|成立|Tampered|编辑|篡改|印证)|"
    r"未.{0,12}支持|无法.{0,12}支持|"
    r"(?:无|没有|未见|缺乏).{0,12}证据.{0,6}支持|"
    r"不构成|不支持|"
    r"不能.{0,24}(?:同一|同区|一致|重叠|交叠|共同支持|相互印证|互相印证|支持))",
    re.I)
_SUPPORTS_TAMPERED = re.compile(
    r"(支持.{0,20}(?:Tampered|局部编辑|局部篡改|编辑|篡改)|"
    r"(?:Tampered|局部编辑|局部篡改).{0,20}支持|"
    r"判为\s*Tampered|local_manipulation\s*=\s*Tampered)", re.I)
_EVIDENCE_ID = re.compile(r"E-[0-9a-fA-F]{6,}")


def _candidate_reference_segments(text: str, candidate: dict) -> List[str]:
    """Segments that mention this candidate by stable ID or exact bbox."""
    segments = [s for s in re.split(r"[。；;\n]", text or "") if s.strip()]
    cid = str(candidate.get("candidate_id") or "")
    bbox = candidate.get("bbox_normalized_1000")
    wanted = (tuple(int(round(float(v))) for v in bbox)
              if isinstance(bbox, list) and len(bbox) == 4 else None)
    found = []
    for segment in segments:
        hit = bool(cid and re.search(r"\b" + re.escape(cid) + r"\b",
                                     segment, re.I))
        if not hit and wanted is not None:
            for match in _COORDINATE_GROUP.finditer(segment):
                if tuple(int(v) for v in match.groups()) == wanted:
                    hit = True
                    break
        if hit:
            found.append(segment)
    return found


def _find_pim_candidate(candidates: List[dict], cited_ids: set,
                        candidate: dict) -> Optional[dict]:
    pim_candidates = [
        item for item in candidates or []
        if isinstance(item, dict)
        and (item.get("per_source") or {}).get("pim")]
    if not pim_candidates:
        return None
    for item in pim_candidates:
        pim = (item.get("per_source") or {}).get("pim") or {}
        if pim.get("evidence_id") in cited_ids:
            return item
    # No PIM evidence id was cited: prefer the nearest PIM hotspot so the
    # correction names a real region instead of a generic "PIM elsewhere".
    bbox = candidate.get("bbox_normalized_1000")
    if isinstance(bbox, list) and len(bbox) == 4:
        def overlap_area(item):
            other = item.get("bbox_normalized_1000")
            if not (isinstance(other, list) and len(other) == 4):
                return 0
            inter = max(0, min(bbox[2], other[2]) - max(bbox[0], other[0])) * max(
                0, min(bbox[3], other[3]) - max(bbox[1], other[1]))
            return inter
        pim_candidates.sort(key=overlap_area, reverse=True)
    return pim_candidates[0]


_CANDIDATE_ID_MENTION = re.compile(
    r"(?<![A-Za-z0-9])(c\d+)(?![A-Za-z0-9])", re.I)
_ANAPHORIC_REGION = re.compile(
    r"(?:该|此|上述|这一|前述)(?:区域|候选|热区|位置|处|部位)|"
    r"两者|二者|该处", re.I)


def _candidate_mention_key(candidate: dict) -> str:
    cid = candidate.get("candidate_id")
    if cid not in (None, ""):
        return str(cid).lower()
    bbox = candidate.get("bbox_normalized_1000")
    if isinstance(bbox, (list, tuple)) and len(bbox) == 4:
        try:
            return "bbox:" + ",".join(str(int(round(float(v)))) for v in bbox)
        except (TypeError, ValueError):
            pass
    return "unknown"


def _candidate_mentioned_in_text(piece: str, candidate: dict) -> bool:
    """Whether one clause mentions this candidate by stable ID or exact bbox."""
    if not piece:
        return False
    cid = str(candidate.get("candidate_id") or "")
    if cid and re.search(
            r"(?<![A-Za-z0-9])" + re.escape(cid) + r"(?![A-Za-z0-9])",
            piece, re.I):
        return True
    bbox = candidate.get("bbox_normalized_1000")
    if isinstance(bbox, (list, tuple)) and len(bbox) == 4:
        try:
            wanted = tuple(int(round(float(v))) for v in bbox)
        except (TypeError, ValueError):
            wanted = None
        if wanted is not None:
            for match in _COORDINATE_GROUP.finditer(piece):
                if tuple(int(v) for v in match.groups()) == wanted:
                    return True
    return False


def _split_candidate_clauses(segment: str) -> List[str]:
    """Split one sentence at top-level commas, keeping bracketed bboxes intact."""
    pieces: List[str] = []
    buf: List[str] = []
    depth = 0
    for ch in segment or "":
        if ch in "[（(":
            depth += 1
        elif ch in "]）)":
            depth = max(0, depth - 1)
        if ch in "，," and depth == 0:
            text = "".join(buf).strip()
            if text:
                pieces.append(text)
            buf = []
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        pieces.append(tail)
    return pieces or ([segment.strip()] if segment and segment.strip() else [])


def _clause_candidate_keys(clause: str, candidates: List[dict]) -> set:
    keys = set()
    known_by_id = {}
    for candidate in candidates or []:
        if not isinstance(candidate, dict):
            continue
        key = _candidate_mention_key(candidate)
        known_by_id[key] = candidate
        if _candidate_mentioned_in_text(clause, candidate):
            keys.add(key)
    # A mentioned candidate ID that was not in the supplied list still marks
    # a boundary so clauses about that other candidate cannot be inherited.
    for match in _CANDIDATE_ID_MENTION.finditer(clause or ""):
        cid = match.group(1).lower()
        if cid not in known_by_id:
            keys.add(cid)
    return keys


def _sentence_links_to_candidate(sentence: str) -> bool:
    if _ANAPHORIC_REGION.search(sentence or ""):
        return True
    return bool(
        _SAME_REGION_CLAIM.search(sentence or "")
        and _SUPPORTS_TAMPERED.search(sentence or "")
        and ((_TRUFOR_NAME.search(sentence or "")
              and _PIM_NAME.search(sentence or ""))
             or _PAIR_NAME.search(sentence or "")))


def _candidate_scoped_windows(text: str, candidate: dict,
                              all_candidates: Optional[List[dict]] = None
                              ) -> List[str]:
    """Text windows whose expert/overlap/support claims belong to one candidate.

    Each sentence is split into clauses; clauses without an explicit candidate
    reference only inherit the candidate context within the same sentence.
    Clauses naming another candidate stop that inheritance, so adjacent
    candidate descriptions (e.g. TruFor c2 overlap then PIM independent c4)
    can never be combined into a joint-support claim about the wrong region.
    A following/preceding sentence without candidate references is attached
    only when it clearly refers back (anaphora) or makes a generic joint claim.
    """
    sentences = [part.strip() for part in re.split(
        r"[。；;\n]", text or "") if part.strip()]
    if not sentences:
        return []
    candidate_list = [item for item in (all_candidates or [])
                      if isinstance(item, dict)]
    target_key = _candidate_mention_key(candidate)
    if not any(_candidate_mention_key(item) == target_key
               for item in candidate_list):
        candidate_list.append(candidate)
    parsed = []
    for sentence in sentences:
        clauses = _split_candidate_clauses(sentence)
        explicit = [_clause_candidate_keys(clause, candidate_list)
                    for clause in clauses]
        first_nonempty = next((refs for refs in explicit if refs), set())
        assigned: List[set] = []
        last = set()
        for refs in explicit:
            if refs:
                last = set(refs)
                assigned.append(set(refs))
            elif last:
                assigned.append(set(last))
            elif first_nonempty:
                # Leading clauses such as a shared assertion before the first
                # candidate name belong to the candidate first named.
                assigned.append(set(first_nonempty))
            else:
                assigned.append(set())
        sentence_refs = set().union(*explicit) if explicit else set()
        target_clauses = [
            clauses[index] for index, refs in enumerate(assigned)
            if target_key in refs]
        parsed.append({
            "sentence": sentence,
            "sentence_refs": sentence_refs,
            "target_clauses": target_clauses,
        })
    windows: List[str] = []
    for index, info in enumerate(parsed):
        if not info["target_clauses"]:
            continue
        current = "，".join(info["target_clauses"]).strip()
        if not current:
            continue
        parts = [current]
        # Neighbor sentences may supply an anaphoric support/negation clause,
        # but only when they mention no candidate at all and this sentence
        # mentions only the target candidate.
        if info["sentence_refs"] and info["sentence_refs"] <= {target_key}:
            if (index > 0 and not parsed[index - 1]["sentence_refs"]
                    and _sentence_links_to_candidate(
                        parsed[index - 1]["sentence"])):
                parts.insert(0, parsed[index - 1]["sentence"])
            if (index + 1 < len(parsed)
                    and not parsed[index + 1]["sentence_refs"]
                    and _sentence_links_to_candidate(
                        parsed[index + 1]["sentence"])):
                parts.append(parsed[index + 1]["sentence"])
        windows.append("。".join(parts))
    return windows


def _same_region_claim_text(text: str, candidate: dict,
                            all_candidates: Optional[List[dict]] = None
                            ) -> str:
    """The candidate-scoped text that makes a same-region claim."""
    for window in _candidate_scoped_windows(
            text, candidate, all_candidates):
        if _NEGATED_SAME_REGION.search(window):
            continue
        if not (_SAME_REGION_CLAIM.search(window)
                and _SUPPORTS_TAMPERED.search(window)):
            continue
        if not ((_TRUFOR_NAME.search(window) and _PIM_NAME.search(window))
                or _PAIR_NAME.search(window)):
            continue
        return window
    return ""


def _same_region_citation_findings(output: str,
                                   candidates: List[dict]) -> List[dict]:
    """Check only an explicit same-region joint-support claim.

    A single expert may support a local label on its own; that is not flagged.
    The check fires only when both expert names (or "two local experts") and a
    same-region/joint-support phrase occur together with a candidate reference,
    and then it verifies the candidate's own per-source regions and actual
    mask overlap.  Two calls, two evidence ids, or a PIM response inside a
    requested bbox are not sufficient.
    """
    text = output or ""
    cited = set(_EVIDENCE_ID.findall(text))
    findings = []
    for candidate in candidates or []:
        if not isinstance(candidate, dict) or not _candidate_is_local(candidate):
            continue
        claim_text = _same_region_claim_text(text, candidate, candidates)
        if not claim_text:
            continue
        claim_cited = set(_EVIDENCE_ID.findall(claim_text))
        per_source = candidate.get("per_source") or {}
        trufor = per_source.get("trufor") or {}
        pim = per_source.get("pim") or {}
        pim_candidate = candidate if pim else _find_pim_candidate(
            candidates, claim_cited, candidate)
        pim_other = ((pim_candidate or {}).get("per_source") or {}).get("pim") or {}
        overlap = candidate.get("overlap") or {}
        cid = candidate.get("candidate_id")
        bbox = candidate.get("bbox_normalized_1000")
        why = ""
        if not trufor:
            why = (f"{cid} {bbox} 只有 PIM 来源；缺少 TruFor 的同区证据，"
                   f"不能写成两位专家同区共同支持。")
        elif not pim:
            extra = ""
            if pim_candidate and pim_other:
                extra = (f"PIM 的实际热区在 {pim_candidate.get('candidate_id')} "
                         f"{pim_other.get('bbox_normalized_1000')}"
                         f"（{pim_other.get('evidence_id') or '无证据 ID'}），")
            why = (f"{cid} {bbox} 只有 TruFor 来源"
                   f"（{trufor.get('evidence_id') or '无证据 ID'}）；"
                   f"{extra}当前候选证据未确认 {cid} 与 PIM 热区有足够的"
                   f"热区重叠（overlap 为空/0）。"
                   f"两位都已调用或 PIM 在请求框内有响应，不能代替热区交集。")
        elif not overlap.get("high_response_pixels"):
            why = (f"{cid} {bbox} 同时有 TruFor "
                   f"{trufor.get('bbox_normalized_1000')}"
                   f"（{trufor.get('evidence_id')}）和 PIM "
                   f"{pim.get('bbox_normalized_1000')}（{pim.get('evidence_id')}），"
                   f"但当前候选证据未确认足够的热区重叠"
                   f"（实际 mask 交集为空/0）；不能写成同区一致支持。")
        else:
            expected = {
                "TruFor": trufor.get("evidence_id"),
                "PIM": pim.get("evidence_id"),
            }
            wrong = [name for name, evidence_id in expected.items()
                     if claim_cited and evidence_id
                     and evidence_id not in claim_cited]
            if not wrong:
                continue
            why = (f"{cid} {bbox} 的候选证据是 TruFor "
                   f"{trufor.get('evidence_id')}、PIM {pim.get('evidence_id')}，"
                   f"结论引用的 {', '.join(wrong)} ID 与该候选不一致；"
                   f"不能把别处的专家结果借给该候选。")
        findings.append({
            "kind": "same_region_citation",
            "severity": "defect",
            "candidate_id": cid,
            "bbox": bbox,
            "sentence": claim_text[:300],
            "why": why,
            "cited_evidence_ids": sorted(claim_cited or cited),
            "trufor_bbox": trufor.get("bbox_normalized_1000"),
            "trufor_evidence_id": trufor.get("evidence_id"),
            "pim_bbox": (pim or pim_other).get("bbox_normalized_1000"),
            "pim_evidence_id": (pim or pim_other).get("evidence_id"),
            "overlap": overlap or None,
        })
    return findings


def _same_region_correction(findings: List[dict]) -> str:
    lines = [
        "[System: 同区证据引用核对：你的结论把两位局部专家写成同一区域的"
        "一致支持，但候选证据不支持这个引用。"
    ]
    for finding in findings:
        lines.append(f"- {finding.get('why')}")
    lines.append(
        "请分别说明 TruFor 和 PIM 各自在哪一区域测到了什么；只有实际热区"
        "交集才能写成同区一致支持。单专家证据仍可独立支持结案，不要把另一位"
        "专家的不同热区借给该候选。请输出简短的 <reasoning> 和完整的 "
        "<verdict>；也接受结构完整、可解析的裸 <verdict>。不要再调用专家；"
        "最终标签由你决定。]")
    return "\n".join(lines)


_REGION_EXPERT_LABELS = {"trufor": "TruFor", "pim": "PIM"}


def _token_local_expert(token: dict) -> Optional[str]:
    """Return 'trufor'/'pim' for a local expert token, else None."""
    if not isinstance(token, dict):
        return None
    call_id = str(token.get("call_id") or "").strip().lower()
    source = str(token.get("source") or "").strip().lower()
    if call_id in ("trufor", "pim"):
        return call_id
    if "trufor" in source:
        return "trufor"
    if source == "pim" or source.startswith("pim_"):
        return "pim"
    return None


def _candidate_snapshots(evidence_chain: List[dict]) -> List[dict]:
    """Latest delivered snapshot for each candidate ID (plus its token origin)."""
    by_key: Dict[tuple, dict] = {}
    order: List[tuple] = []
    for token_index, token in enumerate(evidence_chain or []):
        if not isinstance(token, dict):
            continue
        candidates = token.get("candidate_regions")
        if not isinstance(candidates, list):
            continue
        for candidate in candidates:
            if not isinstance(candidate, dict):
                continue
            cid = candidate.get("candidate_id")
            key = (("cid", str(cid)) if cid else
                   ("bbox", tuple(candidate.get("bbox_normalized_1000") or [])))
            if key not in by_key:
                order.append(key)
            snapshot = dict(candidate)
            snapshot["_token_index"] = token_index
            snapshot["_token_source"] = token.get("source")
            snapshot["_token_call_id"] = token.get("call_id")
            snapshot["_token_evidence_id"] = token.get("evidence_id")
            snapshot["_token_status"] = token.get("status", "measured")
            by_key[key] = snapshot
    return [by_key[key] for key in order]


def _valid_bbox(bbox) -> bool:
    return (isinstance(bbox, (list, tuple)) and len(bbox) == 4
            and all(isinstance(value, (int, float)) and not isinstance(value, bool)
                    for value in bbox))


def _region_bbox_iou(bbox, candidate_bbox) -> float:
    if not (_valid_bbox(bbox) and _valid_bbox(candidate_bbox)):
        return 0.0
    try:
        return _bbox_iou(bbox, candidate_bbox)
    except (TypeError, ValueError):
        return 0.0


def _match_region_candidate(region: dict, snapshots: List[dict]):
    """Match a suspicious region's bbox/candidate_id to delivered candidates.

    Returns (candidate_or_None, error_code_or_None, candidate_id_candidates).
    Latest snapshots are authoritative; a historical snapshot with the same
    stable candidate_id is already superseded here.
    """
    bbox = region.get("bbox")
    requested_cid = region.get("candidate_id")
    if requested_cid not in (None, ""):
        requested_cid = str(requested_cid)
        matching = [item for item in snapshots
                    if str(item.get("candidate_id")) == requested_cid]
        if not matching:
            return None, "candidate_id_not_found", []
        best = max(matching, key=lambda item: (
            _region_bbox_iou(bbox, item.get("bbox_normalized_1000")),
            item.get("_token_index", -1)))
        if _valid_bbox(bbox) and _region_bbox_iou(
                bbox, best.get("bbox_normalized_1000")) < 0.5:
            return best, "bbox_candidate_mismatch", matching
        return best, None, matching
    if not _valid_bbox(bbox):
        return None, None, []
    scored = []
    for item in snapshots:
        iou = _region_bbox_iou(bbox, item.get("bbox_normalized_1000"))
        if iou >= 0.5:
            scored.append((iou, item.get("_token_index", -1), item))
    if not scored:
        return None, None, []
    scored.sort(key=lambda row: (-row[0], -row[1]))
    return scored[0][2], None, []


def _actual_owner_description(local_key: str, token: Optional[dict],
                              snapshots: List[dict],
                              target_candidate: Optional[dict] = None) -> str:
    """Human-readable actual ownership of a cited expert's evidence."""
    parts: List[str] = []
    owner_items = []
    for item in snapshots:
        per_source = item.get("per_source") or {}
        if isinstance(per_source.get(local_key), dict):
            entry = per_source[local_key]
            owner_items.append(
                f"{item.get('candidate_id')} {item.get('bbox_normalized_1000')}"
                f"（per_source.{local_key} bbox={entry.get('bbox_normalized_1000')}"
                f", mean_response={entry.get('mean_response')}）")
    if owner_items:
        parts.append("实际投递候选中的归属：" + "；".join(owner_items[:4]))
    elif token is not None:
        parts.append(f"{_REGION_EXPERT_LABELS.get(local_key, local_key)} token "
                     f"{token.get('evidence_id')} 未在候选列表中产生该专家的 "
                     f"per_source 区域")
    if local_key == "pim" and isinstance(token, dict):
        check = token.get("pim_region_check") or {}
        requested = check.get("requested_region")
        if isinstance(requested, dict):
            parts.append(
                f"PIM 请求区域 {requested.get('candidate_id') or '—'} "
                f"{requested.get('bbox')} mean={requested.get('mean_response')}"
                f" peak={requested.get('peak_response')}"
                f" high_fraction={requested.get('high_response_fraction')}"
                f" same_region_support={requested.get('same_region_support')}")
        independent = check.get("independent_candidates") or []
        if independent:
            parts.append("PIM 独立候选：" + ", ".join(map(str, independent)))
        actual = check.get("actual_high_response")
        if isinstance(actual, dict) and actual.get("bbox_normalized_1000"):
            parts.append(
                f"PIM 实际高响应区域 {actual.get('bbox_normalized_1000')}"
                f" peak={actual.get('peak_response')}"
                f" high_pixels_global={actual.get('high_response_pixels_global')}")
    return "；".join(parts)


def _region_text_negates_same_region(text: str,
                                     candidate: dict,
                                     all_candidates: Optional[List[dict]] = None
                                     ) -> str:
    """Candidate-scoped text window that explicitly denies same-region support."""
    for window in _candidate_scoped_windows(
            text, candidate, all_candidates):
        if (not _NEGATED_SAME_REGION.search(window)
                or not _PIM_NAME.search(window)
                or not _TRUFOR_NAME.search(window)):
            continue
        return window
    return ""


_SPATIAL_EXPANSION_TERMS = re.compile(
    r"(完整|整体|扩展|扩大|包围|包含|涵盖|周围|周边|边缘|接触|遮挡|光照|"
    r"阴影|过渡|同一(?:个)?对象|同一编辑|same object|whole object|full object|"
    r"expand|expansion|extension|contain|surround|contact|boundary|edge|shadow|"
    r"lighting|object)", re.I)


def _bbox_norm_area(bbox) -> float:
    if not _valid_bbox(bbox):
        return 0.0
    y0, x0, y1, x1 = [max(0.0, min(1000.0, float(v))) for v in bbox]
    return max(0.0, y1 - y0) * max(0.0, x1 - x0)


def _bbox_relation(region_bbox, candidate_bbox) -> dict:
    if not (_valid_bbox(region_bbox) and _valid_bbox(candidate_bbox)):
        return {
            "intersects": False, "intersection_area": 0.0, "iou": 0.0,
            "region_area": _bbox_norm_area(region_bbox),
            "candidate_area": _bbox_norm_area(candidate_bbox),
            "candidate_inside_fraction": 0.0,
            "region_inside_fraction": 0.0,
        }
    ry0, rx0, ry1, rx1 = [float(v) for v in region_bbox]
    cy0, cx0, cy1, cx1 = [float(v) for v in candidate_bbox]
    inter_y = max(0.0, min(ry1, cy1) - max(ry0, cy0))
    inter_x = max(0.0, min(rx1, cx1) - max(rx0, cx0))
    inter = inter_y * inter_x
    r_area = _bbox_norm_area(region_bbox)
    c_area = _bbox_norm_area(candidate_bbox)
    union = r_area + c_area - inter
    return {
        "intersects": inter > 0,
        "intersection_area": round(inter, 4),
        "iou": round(inter / union, 4) if union > 0 else 0.0,
        "region_area": round(r_area, 4),
        "candidate_area": round(c_area, 4),
        "candidate_inside_fraction": (
            round(inter / c_area, 4) if c_area > 0 else 0.0),
        "region_inside_fraction": (
            round(inter / r_area, 4) if r_area > 0 else 0.0),
    }


def _semantic_expansion_anchors(region_bbox, snapshots: List[dict]) -> List[dict]:
    """Delivered candidates that a larger final region can plausibly expand.

    No fixed IoU threshold is used: a candidate that is mostly contained
    inside the final region (at least half of the candidate area) and whose
    response lies inside a final region not smaller than the candidate is an
    anchor for a semantic expansion to the full edited object/context.
    """
    anchors: List[dict] = []
    for snapshot in snapshots or []:
        if not isinstance(snapshot, dict):
            continue
        if not _candidate_is_local(snapshot):
            continue
        rel = _bbox_relation(region_bbox, snapshot.get("bbox_normalized_1000"))
        if (rel["intersects"]
                and rel["candidate_inside_fraction"] >= 0.5
                and rel["region_area"] >= rel["candidate_area"] * 0.9):
            anchors.append({
                "candidate": snapshot,
                "relation": rel,
            })
    anchors.sort(key=lambda item: (
        -item["relation"]["candidate_inside_fraction"],
        -item["relation"]["iou"],
        str((item["candidate"] or {}).get("candidate_id") or "")))
    return anchors


def _semantic_expansion_explained(region: dict, output: str,
                                  anchors: List[dict]) -> bool:
    if not anchors:
        return False
    reason = str((region or {}).get("reason") or "")
    text = reason + "\n" + str(output or "")
    return bool(_SPATIAL_EXPANSION_TERMS.search(text))


def _anchor_owns_evidence(candidate: dict, local_key: str,
                          evidence_id: str) -> bool:
    per_source = candidate.get("per_source") or {}
    entry = per_source.get(local_key)
    if isinstance(entry, dict):
        return str(entry.get("evidence_id") or "") == str(evidence_id)
    # Fallback for direct unit-test candidate lists without per_source entries.
    sources = candidate.get("sources") or []
    token_eid = candidate.get("_token_evidence_id") or candidate.get(
        "evidence_id")
    return (local_key in sources and str(token_eid or "") == str(evidence_id))


def _evidence_candidate_entries(evidence_id: str,
                                snapshots: List[dict]) -> List[dict]:
    """Where a cited local evidence_id actually detected its candidates."""
    entries: List[dict] = []
    seen = set()
    for snapshot in snapshots or []:
        if not isinstance(snapshot, dict):
            continue
        per_source = snapshot.get("per_source") or {}
        matched_any = False
        for expert, data in per_source.items():
            if not isinstance(data, dict):
                continue
            if str(data.get("evidence_id") or "") != str(evidence_id):
                continue
            matched_any = True
            bbox = data.get("bbox_normalized_1000") or snapshot.get(
                "bbox_normalized_1000")
            key = (snapshot.get("candidate_id"), expert, tuple(bbox or []))
            if key in seen:
                continue
            seen.add(key)
            entries.append({
                "candidate_id": snapshot.get("candidate_id"),
                "expert": expert,
                "evidence_id": evidence_id,
                "bbox_normalized_1000": bbox,
                "mean_response": data.get("mean_response"),
                "reliability": data.get("reliability"),
                "sources": list(snapshot.get("sources") or []),
            })
        if not matched_any:
            token_eid = snapshot.get("_token_evidence_id") or snapshot.get(
                "evidence_id")
            if str(token_eid or "") == str(evidence_id):
                sources = list(snapshot.get("sources") or [])
                expert = next((item for item in sources
                               if item in ("trufor", "pim")), "unknown")
                bbox = snapshot.get("bbox_normalized_1000")
                key = (snapshot.get("candidate_id"), expert, tuple(bbox or []))
                if key not in seen:
                    seen.add(key)
                    entries.append({
                        "candidate_id": snapshot.get("candidate_id"),
                        "expert": expert,
                        "evidence_id": evidence_id,
                        "bbox_normalized_1000": bbox,
                        "mean_response": snapshot.get("mean_response"),
                        "reliability": snapshot.get("reliability"),
                        "sources": sources,
                    })
    return entries


def _requested_region_measurements(evidence_chain: List[dict],
                                   region_bbox) -> List[dict]:
    """Measured response facts for the model's requested region, if it
    overlaps the final suspicious region or matches its requested bbox."""
    facts: List[dict] = []
    seen = set()
    for token in evidence_chain or []:
        if not isinstance(token, dict):
            continue
        tool = _token_local_expert(token)
        if tool is None:
            continue
        evidence_id = token.get("evidence_id")
        pim_check = token.get("pim_region_check")
        if isinstance(pim_check, dict):
            req = pim_check.get("requested_region")
            if isinstance(req, dict):
                req_bbox = req.get("bbox")
                rel = _bbox_relation(region_bbox, req_bbox)
                if _valid_bbox(req_bbox) and (
                        rel["iou"] >= 0.5
                        or (rel["intersection_area"] > 0
                            and rel["region_inside_fraction"] >= 0.5)):
                    key = ("pim_requested", evidence_id, tuple(req_bbox))
                    if key not in seen:
                        seen.add(key)
                        high_pixels = req.get("high_response_pixels")
                        high_fraction = req.get("high_response_fraction")
                        mean = req.get("mean_response")
                        low = (
                            (isinstance(high_pixels, (int, float))
                             and float(high_pixels) <= 0)
                            or (isinstance(high_fraction, (int, float))
                                and float(high_fraction) <= 0)
                            or (isinstance(mean, (int, float))
                                and float(mean) < 0.5))
                        facts.append({
                            "tool": "pim",
                            "evidence_id": evidence_id,
                            "role": "requested_region",
                            "bbox_normalized_1000": req_bbox,
                            "mean_response": mean,
                            "peak_response": req.get("peak_response"),
                            "high_response_fraction": high_fraction,
                            "high_response_pixels": high_pixels,
                            "same_region_support": req.get(
                                "same_region_support"),
                            "low_response": bool(low),
                        })
        summary = token.get("region_summary")
        if isinstance(summary, dict):
            req_bbox = summary.get("requested_region_normalized_1000")
            rel = _bbox_relation(region_bbox, req_bbox)
            if _valid_bbox(req_bbox) and (
                    rel["iou"] >= 0.5
                    or (rel["intersection_area"] > 0
                        and rel["region_inside_fraction"] >= 0.5)):
                mean = summary.get(
                    "pim_mean",
                    summary.get("anomaly_mean"))
                peak = summary.get(
                    "pim_peak", summary.get("anomaly_peak"))
                high_fraction = summary.get(
                    "pim_high_fraction",
                    summary.get("anomaly_high_fraction"))
                high_pixels = summary.get("high_response_pixels")
                key = ("region_summary", tool, evidence_id, tuple(req_bbox))
                if key not in seen:
                    seen.add(key)
                    low = bool(
                        summary.get("has_significant_high_response") is False
                        or (isinstance(high_pixels, (int, float))
                            and float(high_pixels) <= 0)
                        or (isinstance(high_fraction, (int, float))
                            and float(high_fraction) <= 0)
                        or (isinstance(mean, (int, float))
                            and float(mean) < 0.5))
                    facts.append({
                        "tool": tool,
                        "evidence_id": evidence_id,
                        "role": "requested_region",
                        "bbox_normalized_1000": req_bbox,
                        "mean_response": mean,
                        "peak_response": peak,
                        "high_response_fraction": high_fraction,
                        "high_response_pixels": high_pixels,
                        "confidence_mean": summary.get(
                            "confidence_mean"),
                        "same_region_support": summary.get(
                            "high_response_confidence_mean") is not None,
                        "low_response": low,
                    })
        # Even without a region summary, the call's requested bbox is known
        # from the token; record it so the feedback names it explicitly.
        token_req = token.get("region_normalized_1000")
        rel = _bbox_relation(region_bbox, token_req)
        if _valid_bbox(token_req) and (
                rel["iou"] >= 0.5
                or (rel["intersection_area"] > 0
                    and rel["region_inside_fraction"] >= 0.5)):
            if not any(item.get("tool") == tool for item in facts):
                facts.append({
                    "tool": tool,
                    "evidence_id": evidence_id,
                    "role": "requested_region_token_bbox",
                    "bbox_normalized_1000": token_req,
                    "mean_response": None,
                    "peak_response": None,
                    "high_response_fraction": None,
                    "high_response_pixels": None,
                    "same_region_support": None,
                    "low_response": None,
                })
    return facts


def _spatial_facts_text(region_bbox, cited_ids, snapshots,
                        evidence_chain) -> str:
    parts: List[str] = []
    requested = _requested_region_measurements(evidence_chain, region_bbox)
    for fact in requested:
        tool = _REGION_EXPERT_LABELS.get(fact.get("tool"),
                                          str(fact.get("tool")).upper())
        pieces = [f"{tool} 请求区域 {fact.get('bbox_normalized_1000')}"]
        if fact.get("mean_response") is not None:
            pieces.append(f"mean={fact.get('mean_response')}")
        if fact.get("peak_response") is not None:
            pieces.append(f"peak={fact.get('peak_response')}")
        if fact.get("high_response_fraction") is not None:
            pieces.append(
                f"high_fraction={fact.get('high_response_fraction')}")
        if fact.get("high_response_pixels") is not None:
            pieces.append(
                f"high_pixels={fact.get('high_response_pixels')}")
        if fact.get("same_region_support") is not None:
            pieces.append(
                f"same_region_support={str(bool(fact.get('same_region_support'))).lower()}")
        if fact.get("low_response"):
            pieces.append("实测为低响应/无高响应像素")
        parts.append(" ".join(pieces))
    for evidence_id in cited_ids or []:
        owners = _evidence_candidate_entries(evidence_id, snapshots)
        if owners:
            for item in owners[:4]:
                tool = _REGION_EXPERT_LABELS.get(
                    str(item.get("expert")),
                    str(item.get("expert")).upper())
                text = (f"引用 {tool} {evidence_id} 的实际检测候选 "
                        f"{item.get('candidate_id')} bbox "
                        f"{item.get('bbox_normalized_1000')}")
                if item.get("mean_response") is not None:
                    text += f" mean={item.get('mean_response')}"
                if item.get("reliability") is not None:
                    text += f" reliability={item.get('reliability')}"
                parts.append(text)
        else:
            owner_list = [
                f"{item.get('candidate_id')} "
                f"{item.get('bbox_normalized_1000')}"
                for item in snapshots or []
                if isinstance(item.get("per_source"), dict)
                and item.get("per_source")]
            parts.append(
                f"引用 {evidence_id} 未在候选 per_source 中匹配；实际候选："
                f"{'; '.join(owner_list[:4]) or '无'}")
    return "；".join(dict.fromkeys(part for part in parts if part))


def _structured_region_citation_findings(
        output: str, final_verdict: dict,
        candidates: Optional[List[dict]] = None,
        evidence_chain: Optional[List[dict]] = None) -> List[dict]:
    """Check structured suspicious_regions citations against delivered candidates.

    Textual same-region claims are checked separately by
    `_same_region_citation_findings`.  Here each suspicious_region is matched
    to a delivered candidate by stable ID/bbox, and every cited evidence_id is
    checked against that candidate's per_source ownership and, for dual-expert
    same-region citations, against actual overlap.  Different regions may cite
    their own experts independently; single-expert support remains legal.
    """
    if evidence_chain is None:
        # A direct-call fallback for unit tests that pass only candidates.
        evidence_chain = []
    snapshots = (_candidate_snapshots(evidence_chain)
                 if evidence_chain else
                 [dict(item) for item in (candidates or [])
                  if isinstance(item, dict)])
    tokens_by_id: Dict[str, dict] = {}
    for token in evidence_chain or []:
        if isinstance(token, dict) and token.get("evidence_id"):
            tokens_by_id[str(token["evidence_id"])] = token
    verdict = final_verdict if isinstance(final_verdict, dict) else {}
    regions = verdict.get("suspicious_regions") or []
    findings: List[dict] = []
    text = output or ""

    def add(region_index: int, code: str, why: str, *,
            candidate: Optional[dict] = None, bbox=None,
            cited_ids: Optional[List[str]] = None,
            wrong_id: Optional[str] = None,
            actual_source: Optional[str] = None,
            actual_candidates: Optional[List[str]] = None,
            text_window: str = "", reason: str = "",
            extra: Optional[dict] = None):
        finding = {
            "kind": "structured_region_citation",
            "code": code,
            "severity": "defect",
            "region_index": region_index,
            "candidate_id": (candidate or {}).get("candidate_id"),
            "bbox": bbox,
            "cited_evidence_ids": list(cited_ids or []),
            "wrong_evidence_id": wrong_id,
            "actual_source": actual_source,
            "actual_candidates": list(actual_candidates or []),
            "text_window": text_window[:300],
            "sentence": (reason or text_window or why)[:300],
            "why": why,
        }
        if extra:
            finding.update(extra)
        findings.append(finding)

    for region_index, region in enumerate(regions):
        if not isinstance(region, dict):
            continue
        bbox = region.get("bbox")
        if not _valid_bbox(bbox):
            continue
        area = ((max(0.0, min(1000.0, float(bbox[2])) - max(0.0, float(bbox[0])))
                 * max(0.0, min(1000.0, float(bbox[3])) - max(0.0, float(bbox[1]))))
                / 1_000_000.0)
        if area >= 0.98 or region.get("scope") == "global_range":
            # A global bbox is not a local candidate citation.
            continue
        cited_ids = [str(item) for item in (region.get("evidence") or [])
                     if isinstance(item, str) and item.strip()]
        reason = str(region.get("reason") or "")
        candidate, match_error, cid_matches = _match_region_candidate(
            region, snapshots)
        expansion_anchors = []
        expansion_explained = False
        if candidate is None and match_error is None and cited_ids:
            expansion_anchors = _semantic_expansion_anchors(bbox, snapshots)
            expansion_explained = _semantic_expansion_explained(
                region, text, expansion_anchors)
        if match_error == "candidate_id_not_found":
            known = [item.get("candidate_id") for item in snapshots
                     if item.get("candidate_id")]
            add(region_index, "candidate_id_not_found",
                f"region bbox {bbox} 的 candidate_id={region.get('candidate_id')} "
                f"不在已投递候选中（实际候选 ID：{', '.join(map(str, known))}）",
                bbox=bbox, cited_ids=cited_ids, reason=reason)
        elif match_error == "bbox_candidate_mismatch":
            actual = [f"{item.get('candidate_id')} {item.get('bbox_normalized_1000')}"
                      for item in cid_matches]
            add(region_index, "bbox_candidate_mismatch",
                f"region bbox {bbox} 与 candidate_id={region.get('candidate_id')} "
                f"的实际候选 bbox 不一致（{'; '.join(actual)}）",
                candidate=candidate, bbox=bbox, cited_ids=cited_ids,
                actual_candidates=actual, reason=reason)

        matched_local: Dict[str, str] = {}
        matched_expansion_anchors: Dict[str, dict] = {}
        structural_error = False
        cited_local_ids: List[str] = []
        for evidence_id in cited_ids:
            token = tokens_by_id.get(evidence_id)
            if token is None:
                add(region_index, "unknown_evidence_id",
                    f"region bbox {bbox} 引用了本会话未投递的 evidence_id "
                    f"{evidence_id}；不能作为已测量证据引用",
                    candidate=candidate, bbox=bbox, cited_ids=cited_ids,
                    wrong_id=evidence_id, reason=reason)
                structural_error = True
                continue
            status = str(token.get("status", "measured") or "measured").lower()
            if status == "failed":
                add(region_index, "unmeasured_evidence_id",
                    f"region bbox {bbox} 引用了失败/未测量的 token "
                    f"{evidence_id}（{_token_local_expert(token) or token.get('source')}）；"
                    "失败测量不能作为区域支持证据",
                    candidate=candidate, bbox=bbox, cited_ids=cited_ids,
                    wrong_id=evidence_id,
                    actual_source=str(token.get("source") or ""),
                    reason=reason)
                structural_error = True
                continue
            local_key = _token_local_expert(token)
            if local_key is None:
                add(region_index, "evidence_source_mismatch",
                    f"region bbox {bbox} 引用了非局部专家 token {evidence_id} "
                    f"（{token.get('source')}/{token.get('call_id')}）；整图/其他来源"
                    "不能作为局部 suspicious_region 的支持证据",
                    candidate=candidate, bbox=bbox, cited_ids=cited_ids,
                    wrong_id=evidence_id,
                    actual_source=str(token.get("source") or ""),
                    reason=reason)
                structural_error = True
                continue
            cited_local_ids.append(evidence_id)
            if candidate is None:
                actual = _actual_owner_description(local_key, token,
                                                   snapshots, None)
                owner_list = [f"{item.get('candidate_id')} "
                              f"{item.get('bbox_normalized_1000')}"
                              for item in snapshots
                              if isinstance((item.get("per_source") or {}).get(local_key),
                                            dict)]
                if expansion_anchors:
                    anchor_match = next(
                        (item for item in expansion_anchors
                         if _anchor_owns_evidence(
                             item["candidate"], local_key, evidence_id)),
                        None)
                    if expansion_explained and anchor_match is not None:
                        matched_local[local_key] = evidence_id
                        matched_expansion_anchors[local_key] = anchor_match[
                            "candidate"]
                        continue
                    if not expansion_explained:
                        anchor_text = "；".join(
                            f"{item['candidate'].get('candidate_id')} "
                            f"{item['candidate'].get('bbox_normalized_1000')} "
                            f"(候选被最终区域覆盖比例 "
                            f"{item['relation']['candidate_inside_fraction']})"
                            for item in expansion_anchors[:4])
                        facts = _spatial_facts_text(
                            bbox, cited_ids, snapshots, evidence_chain)
                        add(region_index, "bbox_candidate_mismatch",
                            f"region bbox {bbox} 大于/偏离已投递候选（{anchor_text}），"
                            f"但 reason/reasoning 未说明专家响应与最终区域的"
                            f"空间和内容关联；允许合理的完整对象语义扩展（不要求"
                            f"固定 IoU），但需解释包含/边缘/接触/对象关系；否则"
                            f"请改用实际候选区域。{facts}",
                            candidate=None, bbox=bbox, cited_ids=cited_ids,
                            wrong_id=evidence_id, actual_source=local_key,
                            actual_candidates=owner_list, reason=reason,
                            extra={
                                "spatial_relation": "semantic_expansion_unexplained",
                                "semantic_expansion_anchors": [
                                    {"candidate_id": item["candidate"].get(
                                        "candidate_id"),
                                     "bbox": item["candidate"].get(
                                         "bbox_normalized_1000"),
                                     "candidate_inside_fraction": item[
                                         "relation"]["candidate_inside_fraction"]}
                                    for item in expansion_anchors],
                            })
                        structural_error = True
                        break
                    anchor_list = "；".join(
                        f"{item['candidate'].get('candidate_id')} "
                        f"{item['candidate'].get('bbox_normalized_1000')} "
                        f"per_source={list((item['candidate'].get('per_source') or {}).keys())}"
                        for item in expansion_anchors[:4])
                    add(region_index, "evidence_candidate_mismatch",
                        f"region bbox {bbox} 的语义扩展锚点候选为 {anchor_list}，"
                        f"但 {_REGION_EXPERT_LABELS[local_key]} {evidence_id} "
                        f"不属于这些候选的 per_source 证据；{actual}",
                        candidate=None, bbox=bbox, cited_ids=cited_ids,
                        wrong_id=evidence_id, actual_source=local_key,
                        actual_candidates=owner_list, reason=reason,
                        extra={
                            "spatial_relation": "semantic_expansion_anchor_mismatch",
                            "semantic_expansion_anchors": [
                                item["candidate"].get("candidate_id")
                                for item in expansion_anchors],
                        })
                    structural_error = True
                    break
                facts = _spatial_facts_text(
                    bbox, cited_ids, snapshots, evidence_chain)
                requested_facts = _requested_region_measurements(
                    evidence_chain, bbox)
                cited_locations = []
                for cid in cited_ids:
                    for owner in _evidence_candidate_entries(cid, snapshots):
                        cited_locations.append(owner)
                cited_bboxes = [
                    item.get("bbox_normalized_1000")
                    for item in cited_locations
                    if _valid_bbox(item.get("bbox_normalized_1000"))]
                separated = bool(cited_bboxes) and all(
                    not _bbox_relation(bbox, cb)["intersects"]
                    for cb in cited_bboxes)
                low_requested = any(
                    bool(item.get("low_response"))
                    for item in requested_facts)
                relation_text = (
                    "最终编辑区域与所引用专家候选明显分离"
                    if separated else
                    "最终编辑区域未匹配引用候选")
                if low_requested:
                    relation_text += "，且请求区域实测为低响应/无高响应像素"
                relation_text += (
                    "；视觉观察不等于专家确认，不能把他区高响应登记为该区域"
                    "正向支持。若为合理完整对象语义扩展，请确保最终区域包含/"
                    "覆盖实际响应候选并在 reason 中说明空间与内容关联（不要求"
                    "固定 IoU）；否则请改用实际响应区域、明确区分视觉观察与"
                    "工具证据、补测或重新裁决。")
                add(region_index, "bbox_candidate_mismatch",
                    f"region bbox {bbox} 未匹配任何已投递候选（bbox IoU<0.5），"
                    f"却引用 {_REGION_EXPERT_LABELS[local_key]} {evidence_id}；"
                    f"{actual}；实际候选位置：{'; '.join(owner_list[:4]) or '无'}；"
                    f"{facts}。{relation_text}",
                    candidate=None, bbox=bbox, cited_ids=cited_ids,
                    wrong_id=evidence_id, actual_source=local_key,
                    actual_candidates=owner_list, reason=reason,
                    extra={
                        "spatial_relation": (
                            "disjoint_from_cited_candidates" if separated
                            else "no_candidate_match"),
                        "low_response_in_claimed_region": low_requested,
                        "requested_region_measurements": requested_facts,
                        "cited_candidate_locations": cited_locations,
                        "semantic_expansion_anchors": [],
                    })
                structural_error = True
                break
            per_source = candidate.get("per_source") or {}
            entry = per_source.get(local_key)
            if not isinstance(entry, dict):
                actual = _actual_owner_description(local_key, token,
                                                   snapshots, candidate)
                owner_list = [f"{item.get('candidate_id')} "
                              f"{item.get('bbox_normalized_1000')}"
                              for item in snapshots
                              if isinstance((item.get("per_source") or {}).get(local_key),
                                            dict)]
                add(region_index, "evidence_candidate_mismatch",
                    f"region bbox {bbox} 匹配候选 "
                    f"{candidate.get('candidate_id')}，但该候选 per_source 只有 "
                    f"{list(per_source)}，没有 {_REGION_EXPERT_LABELS[local_key]} "
                    f"来源；不能把 {_REGION_EXPERT_LABELS[local_key]} {evidence_id} "
                    f"登记为该区域的正向支持证据。{actual}",
                    candidate=candidate, bbox=bbox, cited_ids=cited_ids,
                    wrong_id=evidence_id, actual_source=local_key,
                    actual_candidates=owner_list, reason=reason)
                structural_error = True
                continue
            expected_id = entry.get("evidence_id")
            if expected_id and str(expected_id) != evidence_id:
                actual = _actual_owner_description(local_key, token,
                                                   snapshots, candidate)
                add(region_index, "evidence_candidate_mismatch",
                    f"region bbox {bbox} 候选 {candidate.get('candidate_id')} 的 "
                    f"{_REGION_EXPERT_LABELS[local_key]} 证据应为 {expected_id}，"
                    f"不是 {evidence_id}；{actual}",
                    candidate=candidate, bbox=bbox, cited_ids=cited_ids,
                    wrong_id=evidence_id, actual_source=local_key,
                    actual_candidates=[str(expected_id)], reason=reason)
                structural_error = True
                continue
            matched_local[local_key] = evidence_id

        if (candidate is None and not structural_error
                and expansion_anchors and expansion_explained
                and matched_local):
            cited_experts = set(matched_local)
            if {"trufor", "pim"}.issubset(cited_experts):
                trufor_anchor = matched_expansion_anchors.get("trufor") or {}
                pim_anchor = matched_expansion_anchors.get("pim") or {}
                same_anchor = bool(
                    trufor_anchor.get("candidate_id")
                    and trufor_anchor.get("candidate_id") == pim_anchor.get(
                        "candidate_id"))
                overlap_pixels = None
                if same_anchor:
                    overlap = trufor_anchor.get("overlap") or {}
                    overlap_pixels = (
                        overlap.get("high_response_pixels")
                        if isinstance(overlap, dict) else None)
                if not (isinstance(overlap_pixels, (int, float))
                        and overlap_pixels > 0):
                    tb = trufor_anchor.get("bbox_normalized_1000")
                    pb = pim_anchor.get("bbox_normalized_1000")
                    add(region_index,
                        "different_region_cited_as_same_region_support",
                        f"region bbox {bbox} 经语义扩展引用了 TruFor "
                        f"{matched_local.get('trufor')} 与 PIM "
                        f"{matched_local.get('pim')} 作为同一区域的专家证据，"
                        f"但实际检测候选分别为 TruFor "
                        f"{trufor_anchor.get('candidate_id')} {tb} 与 PIM "
                        f"{pim_anchor.get('candidate_id')} {pb}，二者没有实际"
                        f"同区热区交集（overlap 为空/0）；不同区域高响应不能"
                        f"直接叠加为同一区域强证据。请分别列出各自区域与"
                        f"evidence_id，或仅引用实际支持该位置的单一专家证据；"
                        f"若两者确实支持同一完整对象的同一编辑事件，请说明各自"
                        f"响应位置与编辑对象的内容/空间关联。",
                        candidate=None, bbox=bbox, cited_ids=cited_ids,
                        actual_source="trufor+pim", reason=reason,
                        extra={
                            "spatial_relation": (
                                "different_region_experts_in_expansion"),
                            "trufor_candidate": trufor_anchor.get(
                                "candidate_id"),
                            "trufor_bbox": tb,
                            "pim_candidate": pim_anchor.get("candidate_id"),
                            "pim_bbox": pb,
                        })
        if candidate is not None and not structural_error:
            cited_experts = set(matched_local)
            if {"trufor", "pim"}.issubset(cited_experts):
                # The region cites both local experts as positive support for
                # one candidate: require actual same-region overlap.
                overlap = candidate.get("overlap") or {}
                overlap_pixels = overlap.get("high_response_pixels") if isinstance(
                    overlap, dict) else None
                if not isinstance(overlap_pixels, (int, float)) or overlap_pixels <= 0:
                    add(region_index, "same_region_support_missing",
                        f"region bbox {bbox} 匹配候选 "
                        f"{candidate.get('candidate_id')}，同时引用 TruFor "
                        f"{matched_local.get('trufor')} 与 PIM "
                        f"{matched_local.get('pim')} 作为该区域支持，但该候选"
                        f"没有实际同区热区重叠（overlap 为空/0）；不同区域结果"
                        "不能登记为当前区域同区支持",
                        candidate=candidate, bbox=bbox, cited_ids=cited_ids,
                        actual_source="trufor+pim", reason=reason)
                else:
                    # Both per_source entries exist, but the model's own text
                    # may explicitly deny that PIM overlaps this region while
                    # still registering the PIM token id as positive support.
                    denial = _region_text_negates_same_region(
                        text, candidate, snapshots)
                    if denial:
                        actual = _actual_owner_description("pim",
                                                           tokens_by_id.get(
                                                               matched_local.get("pim")),
                                                           snapshots, candidate)
                        per_source = candidate.get("per_source") or {}
                        pim_entry = per_source.get("pim") or {}
                        trufor_entry = per_source.get("trufor") or {}
                        add(region_index,
                            "text_structured_same_region_conflict",
                            f"region bbox {bbox} 匹配候选 "
                            f"{candidate.get('candidate_id')}，evidence 同时列出 "
                            f"TruFor {matched_local.get('trufor')} 与 PIM "
                            f"{matched_local.get('pim')} 作为该区域正向支持，"
                            f"但结案文字明确说明两位专家响应不同区/不重叠："
                            f"“{denial[:180]}”。该候选 TruFor per_source="
                            f"{trufor_entry.get('bbox_normalized_1000')} "
                            f"mean={trufor_entry.get('mean_response')}，PIM "
                            f"per_source={pim_entry.get('bbox_normalized_1000')} "
                            f"mean={pim_entry.get('mean_response')}，overlap "
                            f"high_response_pixels={overlap_pixels} "
                            f"mask_iou={overlap.get('mask_iou')}。{actual}。"
                            "结构化引用与文字归属冲突：若要以 PIM 支持该候选，"
                            "必须在文字/理由中明确说明该同区 PIM 实测并保留该 ID；"
                            "若只依据 TruFor 支持该候选，请从该区域 evidence 移除 "
                            f"{matched_local.get('pim')}；若要把 PIM 的其他区域作为"
                            "独立发现，请单独列出其区域与证据，不得把它登记为当前"
                            "候选正向支持证据",
                            candidate=candidate, bbox=bbox, cited_ids=cited_ids,
                            wrong_id=matched_local.get("pim"),
                            actual_source="pim", text_window=denial, reason=reason)
    return findings


def _structured_region_correction(findings: List[dict]) -> str:
    lines = [
        "[System: 结构化候选/证据引用核对：你的 suspicious_regions 中存在"
        "与候选 per_source 归属或实际同区证据不一致的引用。"
    ]
    for finding in findings:
        prefix = f"region[{finding.get('region_index')}] bbox {finding.get('bbox')}"
        if finding.get("candidate_id"):
            prefix += f"（候选 {finding.get('candidate_id')}）"
        lines.append(f"- {prefix}：{finding.get('why')}")
    lines.append(
        "请逐一核对 suspicious_regions：区分 requested region（调用请求框）、"
        "detected candidate（专家实际检测高响应候选）与 final suspicious region"
        "（最终可疑区域）；每个区域的 bbox/candidate_id/evidence 必须与已投递"
        "候选及其 per_source 证据归属一致。只有实际热区交集、或确实支持同一"
        "内容/同一编辑事件的空间关联，才能把 TruFor 和 PIM 列为同一区域的正向"
        "支持；不同区域高响应不能直接叠加为同一区域强证据；两位专家分别发现不同"
        "异常区域时，请分别列出各自区域和各自 evidence_id；可以在文字中解释另一位"
        "专家的分歧、未复现或独立发现，但不得把他区证据列入当前区域 evidence 作为"
        "正向支持；单专家充分证据仍可独立支持局部 Tampered，不要求双专家确认。"
        "若某区域实测为低响应而引用候选在别处，视觉观察不等于专家确认，请改用实际"
        "响应区域或明确区分视觉与工具证据；若专家热区只覆盖较大编辑对象的边缘/接触"
        "面/局部纹理，允许结合完整对象、边界、遮挡、光照、阴影和接触关系做合理语义"
        "扩展并在 reason/reasoning 中说明专家响应与最终区域的空间/内容关联，最终框"
        "不要求与候选框一致，也不以固定 IoU 直接否决合理扩展。请保持原始证据归属，"
        "不要编造 evidence_id 或候选 bbox。本轮不要调用工具；请重新输出完整 "
        "<reasoning> 和 <verdict>（最终标签与区域由你决定）。")
    return "\n".join(lines)


_SPATIAL_REVIEW_GUIDANCE_CN = (
    "请自行核对：区分 requested region（调用请求框）、detected candidate"
    "（专家实际检测高响应候选）与 final suspicious region（最终定位）。"
    "每个局部判断只能引用与该区域实际对应的专家证据；不同区域高响应不能直接"
    "叠加为同一区域强证据；两位专家只有在空间上支持同一内容/同一编辑事件时才"
    "可作为相互印证；单专家充分证据可独立支持。若请求区域响应低而专家在其他"
    "位置高响应，请分别说明两区域及是否转移调查重点。若你观察到视觉异常但对应"
    "区域专家实测不支持，请明确区分视觉观察与工具证据，不能宣称专家确认。若专家"
    "热区只覆盖较大编辑对象的边缘/接触面/局部纹理，允许结合完整对象、边界、遮挡、"
    "光照、阴影和接触关系做合理语义扩展，并在 reason/reasoning 中说明专家响应与"
    "最终区域的空间/内容关联（最终框不要求与候选框一致，也不以固定 IoU 直接否决"
    "合理扩展）。控制器不修改你的标签或定位框。"
)

_REVIEW_SUBSTANTIVE_COVERAGE_CODES = frozenset({
    "whole_image_without_probe",
    "local_manipulation_without_trufor",
    "local_uncertain_without_trufor",
    "overall_real_with_unmeasured_whole",
    "overall_fake_without_support",
})


def _review_permission_decision(review_entries: List[dict], *,
                                budget_remaining: bool,
                                final_validation_pending: bool = False
                                ) -> dict:
    """Aggregate all review entries for one verdict into one permission.

    A substantive evidence/investigation item with an applicable callable
    expert and remaining budget allows normal mode (retest or reconclude);
    pure status/citation/label/wording corrections, no applicable tool, or
    exhausted budget use final mode (rewrite only).
    """
    for entry in review_entries:
        applicable = list(dict.fromkeys(
            str(tool) for tool in (entry.get("applicable_tools") or [])
            if tool))
        substantive = bool(entry.get("substantive"))
        if final_validation_pending:
            reason = "final_label_validation_rewrite_pending"
        elif not substantive:
            reason = "rewrite_only_correction"
        elif not applicable:
            reason = "no_applicable_callable_tool"
        elif not budget_remaining:
            reason = "budget_remaining_insufficient"
        else:
            reason = "substantive_evidence_review_with_callable_tool"
        allows = bool(reason == "substantive_evidence_review_with_callable_tool")
        entry["allows_retest"] = allows
        entry["retest_permission_reason"] = reason
        check = entry.get("check")
        if isinstance(check, dict):
            check["allows_retest"] = allows
            check["applicable_tools"] = applicable
            check["retest_permission_reason"] = reason
            check["action_permission"] = (
                "retest_or_rewrite" if allows else "rewrite_only")
    retest_tools: List[str] = []
    for entry in review_entries:
        if entry.get("allows_retest"):
            for tool in entry.get("applicable_tools") or []:
                if tool not in retest_tools:
                    retest_tools.append(tool)
    retest_allowed = bool(retest_tools)
    if final_validation_pending:
        reason = "final_label_validation_rewrite_pending"
    elif retest_allowed:
        reason = "substantive_evidence_review_with_callable_tool"
    elif any(entry.get("substantive") and not (entry.get("applicable_tools") or [])
             for entry in review_entries):
        reason = "no_applicable_callable_tool"
    elif not budget_remaining:
        reason = "budget_remaining_insufficient"
    else:
        reason = "rewrite_only_correction"
    return {
        "protocol_mode": "normal" if retest_allowed else "final",
        "allowed_actions": ([
            "call_one_untried_expert", "rewrite_verdict"]
            if retest_allowed else ["rewrite_verdict_only"]),
        "retest_allowed": retest_allowed,
        "allowed_tools": retest_tools,
        "budget_remaining": bool(budget_remaining),
        "final_validation_pending": bool(final_validation_pending),
        "reason": reason,
    }


def _review_entry_audit(entry: dict) -> dict:
    check = entry.get("check") if isinstance(entry.get("check"), dict) else {}
    return {
        "kind": entry.get("kind"),
        "issues": list(entry.get("issues") or []),
        "candidate_ids": list(entry.get("candidate_ids") or []),
        "substantive": bool(entry.get("substantive")),
        "applicable_tools": list(entry.get("applicable_tools") or []),
        "allows_retest": bool(entry.get("allows_retest")),
        "retest_permission_reason": entry.get("retest_permission_reason"),
        "check_turn": check.get("turn"),
        "check_after": check.get("after_check"),
    }


def _local_closing_retest_note(entry: dict) -> str:
    """Normal-permission local_closing feedback that retains every correction
    while allowing a retest; only used when the unified permission is normal.
    """
    sentences = "".join(entry.get("local_sentences") or [])
    avail = list(entry.get("available_tools") or [])
    avail_text = "、".join(f"`{tool}`" for tool in avail)
    avail_note = f"（当前仍可调用：{avail_text}）" if avail_text else ""
    return (
        "[System: LAST CHECK（深判局部结案复核）：" + sentences
        + " 请保留并修正上述全部问题：若需要补测，请从仍适用且可调用的局部"
        + f"工具中选择一个{avail_note}，只输出一个对应的 <call_x>，不要同时给"
        + " verdict；补测后依据最新证据重新判断。若直接结案，请先按最新工具"
        + "状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部"
        + " bbox 和局部 evidence_id，并说明候选的 strong_candidate/strength_basis"
        + " 以及除该候选外仍有哪些有效证据足以支持 Tampered；不能采纳则说明"
        + "原图中哪个具体结构能解释该候选，或将局部改为 Uncertain（证据不足/"
        + "疑点未解）或 Not tampered（已排除）。若直接结案而不调用仍可用的"
        + f"局部工具{avail_note}，请结合当前图像、已有证据和该工具能力说明为什么"
        + "它无法实质解决剩余疑点或补测为何不会改变结论；总体已经明确不能"
        + "单独作为跳过局部调查的理由。不得把已测工具写成未调用。"
        + "最终结论仍由你决定。]")


_PHASE_REVIEW_NORMAL_HEADER = (
    "[System: LAST CHECK（返回调查阶段）：以下复核问题尚未解决。当前只允许一个动作："
    "调用一个当前仍被允许且可用的专家（只输出一个 <call_x>，bbox 可选），"
    "或输出 <finish_investigation> 简要说明两个调查目标（总体真实性与局部编辑）"
    "的现有有效证据、是否仍有具体疑点及结束理由。本轮不要输出 <verdict>。"
    "补测后请重新评估两个目标，由你自主决定继续调用或再次输出 "
    "<finish_investigation>。\n"
)

_PHASE_REVIEW_REWRITE_HEADER = (
    "[System: LAST CHECK（正式裁决纯重写）：当前留在正式裁决阶段，只要求依据"
    "已有证据重新提交一个合法 <verdict>。请修正以下复核问题；不得编造未执行的"
    "测量。\n"
)

_PHASE_REVIEW_KIND_LABELS = {
    "closing_consistency": "结案一致性复核",
    "local_closing": "局部结案复核",
    "closing_gap": "结案补测复核",
    "coverage_review": "证据覆盖复核",
    "candidate_exclusion": "Not tampered 候选复核",
    "spatial_citation": "空间引用一致性复核",
}


def _phase_strip_note_wrapper(text: str) -> str:
    text = (text or "").strip()
    if text.startswith("[System:"):
        text = text[len("[System:"):].strip()
    if text.endswith("]"):
        text = text[:-1].strip()
    return text


def _phase_sanitize_review_text(text: str, action_mode: str) -> str:
    """Fallback cleanup for unseen review kinds: keep findings, fix actions."""
    body = _phase_strip_note_wrapper(text)
    if action_mode == "investigation":
        import re as _re
        body = _re.sub(
            r"(?:请|并)?[^。；\n]*(?:重新输出|重新提交|提交)\s*<verdict>[^。；\n]*[。；]?",
            "", body)
        body = _re.sub(r"(?:本轮)?不要输出\s*<verdict>[。；]?", "", body)
        body = body.replace(
            "若需要补测，只输出一个 <call_x>；",
            "若需补测，只输出一个当前允许的 <call_x>；若无需补测，输出 "
            "<finish_investigation> 说明理由；")
        body = body.replace("请按最新工具状态重写结案文本",
                            "请按最新工具状态重新评估两个调查目标")
        body = body.replace("请直接结案", "若无需补测，请输出 <finish_investigation>")
        return body.strip()
    import re as _re
    body = _re.sub(r"<call_[^>]*>", "", body)
    body = _re.sub(
        r"(?:若需要补测|如需补测|若确有尚未测量的能力工具[^。]*?|请先调用[^。]*?|"
        r"请调用[^。]*?)[^。；\n]*[。；]?", "", body)
    body = _re.sub(r"(?:本轮)?不要输出工具调用[。；]?", "", body)
    body = body.replace("重写结案文本", "重新提交合法 <verdict>")
    return body.strip()


def _phased_coverage_findings(issue_details, action_mode: str,
                              can_retest: bool = True) -> list:
    findings = []
    for issue in issue_details or []:
        issue = issue if isinstance(issue, dict) else {}
        code = str(issue.get("code") or "")
        value = issue.get("value")
        phrase = str(issue.get("phrase") or "")
        tools = issue.get("tools") or []
        tool_text = "、".join(f"`{t}`" for t in tools) if tools else ""
        normal = True if action_mode == "investigation" else False
        if code == "overall_not_fake_with_local_tampered":
            if normal:
                tail = ("请结合已有证据重新评估总体与局部的关系，或判断是否需要"
                        "补测。" if can_retest else
                        "请结合已有证据重新评估总体与局部关系并在结束调查理由中"
                        "说明；当前复核权限不允许为该问题补测。")
                body = ("- 正式裁决拟将局部判为 Tampered，但总体 verdict 不是 Fake；"
                        "项目规则要求局部确认 Tampered 时总体必须为 Fake。" + tail)
            else:
                body = ("- 局部拟判 Tampered 但总体 verdict 不是 Fake；请仅依据已有"
                        "证据重新提交合法 <verdict>：把总体改为 Fake，或说明该局部 "
                        "Tampered 不成立并相应降级局部。")
        elif code == "overall_real_with_whole_fake_evidence":
            if normal:
                tail = ("请核对整图证据与总体关系，必要时补测或说明个案反证。"
                        if can_retest else
                        "请核对整图证据与总体关系，并在结束调查理由中说明个案"
                        "反证；当前复核权限不允许为该问题补测。")
                body = ("- 拟判总体 Real，但整图工具的有效测量指向 Fake（如 PROBE "
                        "落在增强/大幅增强档）；PROBE 强档可支持总体 Fake，低档不"
                        "单独建立 Real 也不排除局部编辑。" + tail)
            else:
                body = ("- 总体 verdict=Real，但整图工具的有效测量指向 Fake（如 "
                        "PROBE 增强/大幅增强档）；请仅依据已有证据重新提交合法 "
                        "<verdict>：重新权衡总体并改为 Fake 或 Uncertain，或说明"
                        "该分数在本案不适用的具体反证。")
        elif code == "overall_fake_without_support":
            if normal:
                if can_retest:
                    body = ("- 拟判总体 Fake，但局部不是 Tampered 且没有整图工具的"
                            "有效测量指向 Fake；请判断是否能用当前允许的整图专家"
                            "补测支持总体 Fake 的证据；若结束调查，请在 "
                            "<finish_investigation> 说明总体目标的缺口，不要把"
                            "局部自然解释或未测整图来源当作 Fake 依据。")
                else:
                    body = ("- 拟判总体 Fake，但局部不是 Tampered 且没有整图工具的"
                            "有效测量指向 Fake；当前复核权限不允许为该问题补测。"
                            "若结束调查，请在 <finish_investigation> 说明总体目标"
                            "的缺口，不要把局部自然解释或未测整图来源当作 Fake "
                            "依据。")
            else:
                body = ("- 总体 verdict=Fake，但局部不是 Tampered 且没有整图工具的"
                        "有效测量指向 Fake；请仅依据已有证据重新提交合法 <verdict>："
                        "改判 Uncertain 并说明缺口，或明确说明已有支持 Fake 的依据；"
                        "不要编造测量。")
        elif code == "whole_image_without_probe":
            if normal:
                if can_retest:
                    body = ("- 本会话尚无整图来源能力的有效测量；局部工具高分不能"
                            "改写成整图生成结论，整图来源与局部编辑相互独立。若要"
                            "调查这个分项，可补测当前允许的整图专家；若结束调查，"
                            "请在 <finish_investigation> 简要说明整图来源证据的限制"
                            "及具体结束理由。")
                else:
                    body = ("- 本会话尚无整图来源能力的有效测量；当前复核权限不"
                            "允许为该问题补测整图工具。局部工具高分不能改写成整图"
                            "生成结论，整图来源与局部编辑相互独立；请在 "
                            "<finish_investigation> 说明整图来源证据的限制。")
            else:
                body = ("- whole_image_generation=" + str(value) + "，但本会话没有"
                        "整图来源能力的有效测量；请仅依据已有证据重新提交合法 "
                        "<verdict>：整图生成分项如实写 Uncertain，不要编造整图测量，"
                        "也不要把局部工具高分写成整图生成结论；局部仍按局部证据写 "
                        "Tampered、Not tampered 或 Uncertain。")
        elif code == "local_manipulation_without_trufor":
            if normal:
                if can_retest:
                    action = ("可补测当前允许的一位局部专家（一位有效局部测量即可，"
                              "不要求全部），也可在确有具体原因无需补测时结束调查；")
                else:
                    action = "当前复核权限不允许为该问题补测局部专家；"
                body = ("- local_manipulation=" + str(value) + "，但本会话尚无局部"
                        "编辑能力的有效测量。局部编辑是独立调查目标；即使总体 Fake "
                        "已成立，也不能仅凭总体结论、原图自然或肉眼无异常跳过局部"
                        "调查（局部编辑可能肉眼不可见）。" + action + "若结束调查，"
                        "请在 <finish_investigation> 简要说明局部目标为何仍未测、"
                        "现有证据如何受限及具体结束理由。")
            else:
                body = ("- local_manipulation=" + str(value) + "，但本会话没有局部"
                        "编辑能力的有效测量；请仅依据已有证据重新提交合法 <verdict>："
                        "局部只能如实写 Uncertain 并说明是缺乏局部测量/不可再补测，"
                        "不能写成已调查或 Not tampered，也不要使用“未测量”等非法 "
                        "local_manipulation 值。")
        elif code == "local_uncertain_without_trufor":
            if normal:
                if can_retest:
                    action = ("请判断是否需要当前允许的一位局部专家补测（不要求"
                              "全部），或在有具体原因时说明为何无需补测；")
                else:
                    action = ("当前复核权限不允许为该问题补测局部专家；请不要仅因"
                              "总体已 Fake 或肉眼无异常就跳过局部目标；")
                body = ("- 局部编辑问题尚无有效测量；" + action + "若结束调查，请在 "
                        "<finish_investigation> 简要说明局部目标仍未测的原因及证据限制。")
            else:
                body = ("- local_manipulation=Uncertain，但本会话没有局部编辑能力的"
                        "有效测量；请仅依据已有证据重新提交合法 <verdict>：局部可"
                        "保留合法值 Uncertain，并在文字中明确说明缺乏局部测量/未获得"
                        "有效局部证据，不得编造测量或把 Uncertain 写成已完成调查。")
        elif code == "local_not_applicable_removed":
            if normal:
                body = ("- local_manipulation=Not applicable 不是合法输出；整图生成与"
                        "局部编辑是两个独立问题，生成图也可能有后续局部编辑。请按"
                        "局部能力证据分别回答局部目标，后续正式裁决只使用 "
                        "Tampered、Not tampered 或 Uncertain。")
            else:
                body = ("- local_manipulation=Not applicable 不是合法输出；请仅依据"
                        "已有证据重新提交合法 <verdict>：只使用 Tampered、Not "
                        "tampered 或 Uncertain，并按局部证据说明；整图生成与局部"
                        "编辑独立。")
        elif code == "cross_task_mutual_validation":
            if normal:
                body = ("- “" + phrase + "”把整图来源能力与局部能力写成相互验证/"
                        "相互支持；两者测量不同问题，只能分别说明各自贡献（若同句"
                        "已否定该说法可保留）。请在结束调查或后续正式裁决时改述。")
            else:
                body = ("- “" + phrase + "”把整图来源能力与局部能力写成相互验证/"
                        "相互支持；请仅依据已有证据重新提交合法 <verdict>，使 "
                        "reasoning/报告分别说明两者贡献而不写成相互验证。")
        elif code == "edit_process_claim":
            if normal:
                body = ("- “" + phrase + "”从异常图断言了具体编辑过程；异常图只是"
                        "响应候选，不是编辑历史。请在结束调查或后续正式裁决时改为"
                        "描述响应位置、强度及其局限。")
            else:
                body = ("- “" + phrase + "”从异常图断言了具体编辑过程；请仅依据"
                        "已有证据重新提交合法 <verdict>，在 reasoning/报告中改为"
                        "描述响应位置、强度及其局限。")
        elif code == "overall_real_with_fake_dimension":
            if normal:
                body = ("- 拟判总体 Real，但整图生成分项为 AI-generated 或局部分项"
                        "为 Tampered；Real 要求本次检查没有足以支持目标局部篡改的"
                        "证据。请核对总体与分项的标签关系，必要时补测或修正依据。")
            else:
                body = ("- 总体 verdict=Real，但整图生成分项为 AI-generated 或"
                        "局部分项为 Tampered；请仅依据已有证据重新提交合法 "
                        "<verdict>，使总体与分项一致或明确说明证据冲突。")
        elif code == "overall_fake_without_fake_dimension":
            if normal:
                body = ("- 拟判总体 Fake，但两个分项都没有支持整图生成或局部篡改；"
                        "Fake 需要至少一个分项有证据支持。请核对分项与已有证据，"
                        "必要时补测，否则后续正式裁决应把总体改为 Uncertain 并"
                        "说明未决问题。")
            else:
                body = ("- 总体 verdict=Fake，但两个分项都没有支持整图生成或局部"
                        "篡改；请仅依据已有证据重新提交合法 <verdict>：修正分项"
                        "或把总体改为 Uncertain 并说明未决问题。")
        elif code == "overall_uncertain_with_fake_dimension":
            if normal:
                body = ("- 存在确定 Fake 分项（整图生成 AI-generated 或局部 "
                        "Tampered）时总体必须是 Fake；请核对总体与分项一致性，"
                        "或说明该分项证据为何应降为 Uncertain。")
            else:
                body = ("- 存在确定 Fake 分项（整图生成 AI-generated 或局部 "
                        "Tampered）时总体必须是 Fake；请仅依据已有证据重新提交"
                        "合法 <verdict>，使总体与分项一致，或先将不可靠分项改为 "
                        "Uncertain 并说明未决矛盾。")
        elif code == "overall_real_with_unmeasured_whole":
            if normal:
                if can_retest:
                    action = "请判断是否补测当前允许的整图专家；"
                else:
                    action = "当前复核权限不允许为该问题补测整图工具；"
                body = ("- 拟判总体 Real，但整图来源能力尚未测量；局部“未发现篡改”"
                        "只排除了一个方向，不能单独证明整图真实。" + action +
                        "若结束调查，请在 <finish_investigation> 简要说明已有的正向"
                        "真实证据、边界及无需补测的具体原因。")
            else:
                body = ("- 总体 verdict=Real，但整图来源能力没有有效测量；请仅依据"
                        "已有证据重新提交合法 <verdict>：改为 Uncertain 并说明缺口，"
                        "或明确说明已有正向真实证据及其边界，不能把局部未发现篡改"
                        "单独当作整图真实证明。")
        elif code == "local_tampered_candidate_only":
            if normal:
                if can_retest:
                    action = "请判断是否需要局部补测或重新评估局部目标；"
                else:
                    action = "当前复核权限不允许为该问题补测；请重新评估局部目标；"
                body = ("- “" + phrase + "”把局部证据当作“仅候选/非证明”，但局部"
                        "拟判 Tampered；Tampered 需要能说明被支持的内容变化和同"
                        "区域响应。" + action + "后续正式裁决若只有候选应写 "
                        "Uncertain。")
            else:
                body = ("- “" + phrase + "”把局部证据当作“仅候选/非证明”，但局部"
                        "写了 Tampered；请仅依据已有证据重新提交合法 <verdict>："
                        "若只有候选，把局部改为 Uncertain 并检查总体关系；若能说明"
                        "内容变化与同区响应，说明依据。")
        else:
            fallback = issue.get("message") or issue.get("note") or ""
            body = _phase_sanitize_review_text(str(fallback), action_mode)
            if body and not body.startswith("-"):
                body = "- " + body
        if body:
            findings.append(body)
    return findings


def _phased_review_finding(entry: dict, action_mode: str,
                           allowed_tools=None) -> str:
    """Build one action-consistent review body for the active phase mode."""
    kind = str(entry.get("kind") or "")
    check = entry.get("check") if isinstance(entry.get("check"), dict) else {}
    normal = action_mode == "investigation"
    allowed_set = set(allowed_tools or [])
    entry_allows = bool(entry.get("allows_retest"))
    entry_allowed = [
        tool for tool in (entry.get("applicable_tools") or [])
        if not allowed_set or tool in allowed_set]
    label = _PHASE_REVIEW_KIND_LABELS.get(kind, "复核")
    if kind == "closing_consistency":
        tools = check.get("cited_tools") or entry.get("cited_tools") or []
        labels = "、".join(f"`{name}`" for name in tools) or "相关专家工具"
        if normal:
            if entry_allows and (entry_allowed or not allowed_set):
                call_phrase = ("若该测量可能实质改变总体真实性或局部编辑判断/定位，"
                               "输出一个当前允许的对应 <call_x>；")
            else:
                call_phrase = ("当前复核权限不允许为该分项补测；")
            body = (f"结案文本把 {labels} 说成当前未定分项的缺口或能影响该分项的"
                    f"证据，但尚未调用它。请分别评估两个独立调查目标：{call_phrase}"
                    "若无需补测，请输出 <finish_investigation> 简要说明现有证据"
                    "如何回答相关目标，以及无需补测的具体原因。")
        else:
            body = (f"结案文本把 {labels} 说成当前未定分项的缺口或能影响该分项的"
                    "证据，但正式裁决阶段不能补测。请仅依据已有证据重新提交合法 "
                    "<verdict>，明确说明为什么现有证据足以带着这个不确定性结案，"
                    "以及该测量为何不会改变结论；不得把未测写成已测。")
        return f"{label}：{body}"
    if kind == "local_closing":
        sentences = "".join(entry.get("local_sentences") or [])
        avail = [
            tool for tool in (entry.get("available_tools") or [])
            if not allowed_set or tool in allowed_set]
        avail_text = "、".join(f"`{tool}`" for tool in avail)
        avail_note = f"（当前仍可调用：{avail_text}）" if avail_text else ""
        if normal:
            if entry_allows and avail:
                action_phrase = (
                    "若需要补测，请从当前仍被允许且可用的局部专家中选择一个"
                    f"{avail_note}，只输出一个对应的 <call_x>；")
            else:
                action_phrase = "当前复核权限不允许为该分项补测局部专家；"
            return (f"{label}：{sentences} 请按最新工具状态处理上述问题："
                    f"{action_phrase}若无需补测，"
                    "请输出 <finish_investigation>，并简要回答已投递的主要"
                    "局部候选：采纳则保留局部 bbox 和局部 evidence_id，并说明"
                    "候选的 strong_candidate/strength_basis 与支持局部编辑的有效"
                    "证据；不采纳则说明原图中哪个具体结构能解释该候选，或说明"
                    "证据不足/应排除的依据。若直接结束调查，简要说明剩余具体疑点"
                    "为何不需要继续补测；总体已明确不能单独作为跳过局部调查的"
                    "理由。不得把已测工具写成未调用。")
        return (f"{label}：{sentences} 当前为正式裁决纯重写轮，不能补测。请仅依据"
                "已有证据重新提交合法 <verdict>，按最新工具状态修正结案文本，"
                "并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 "
                "evidence_id，并说明候选的 strong_candidate/strength_basis 与除"
                "该候选外仍有哪些有效证据足以支持 Tampered；不采纳则说明原图中"
                "哪个具体结构能解释该候选，或将局部改为 Uncertain（证据不足/"
                "疑点未解）或 Not tampered（已排除）。不得把已测工具写成未调用，"
                "也不得编造未执行的测量。最终结论仍由你决定。")
    if kind == "closing_gap":
        tools = check.get("cited_tools") or entry.get("cited_tools") or []
        labels = "、".join(f"`{name}`" for name in tools) or "相关工具"
        if normal:
            if entry_allows and (entry_allowed or not allowed_set):
                call_phrase = ("请判断该测量是否能补足总体真实性或局部编辑目标"
                               "的缺口：若能，输出一个当前允许的对应 <call_x>；")
            else:
                call_phrase = ("当前复核权限不允许为该分项补测；")
            return (f"{label}：你的结案以“{labels} 尚未调用/未测量”作为 Uncertain "
                    f"的主要原因。{call_phrase}若认为不适用或不会实质改变任一"
                    "分项，请在 <finish_investigation> 明确说明理由。")
        return (f"{label}：你的结案以“{labels} 尚未调用/未测量”作为 Uncertain "
                "的主要原因，但当前不能补测。请仅依据已有证据重新提交合法 "
                "<verdict>，说明该测量为何不适用或不会实质改变结论，或为何现有"
                "证据足以结案；不得编造测量。")
    if kind == "coverage_review":
        details = entry.get("issue_details")
        if details:
            findings = _phased_coverage_findings(
                details, action_mode,
                can_retest=bool(entry_allows and (
                    entry_allowed or not allowed_set)))
            if findings:
                return f"{label}：\n" + "\n".join(findings)
        if normal:
            fallback = _phase_sanitize_review_text(
                entry.get("note") or "", action_mode)
        else:
            fallback = _phase_sanitize_review_text(
                entry.get("final_note") or entry.get("note") or "", action_mode)
        return f"{label}：{fallback}"
    if kind == "candidate_exclusion":
        parts = entry.get("candidate_parts")
        if not parts:
            ids = check.get("candidate_ids") or entry.get("candidate_ids") or []
            bboxes = check.get("candidate_bboxes") or []
            sources = check.get("candidate_sources") or []
            reliabilities = check.get("candidate_reliabilities") or []
            parts = []
            for i, cid in enumerate(ids):
                bbox = bboxes[i] if i < len(bboxes) else "未知"
                src = sources[i] if i < len(sources) else "未知"
                rel = reliabilities[i] if i < len(reliabilities) else None
                parts.append(
                    f"{cid}（bbox {bbox}，来源 {src or '未知'}，可靠性 "
                    f"{rel if rel is not None else '不可用'}）")
        detail = "；".join(parts)
        if normal:
            if entry_allows and (entry_allowed or not allowed_set):
                call_phrase = ("请判断是否需要补测：如需，输出一个当前允许的"
                               "局部 <call_x>；")
            else:
                call_phrase = "当前复核权限不允许为该分项补测局部专家；"
            return (f"{label}：你准备判定局部无编辑，但以下高响应候选没有得到"
                    f"同区域的排除依据：{detail}。" + CANDIDATE_EVIDENCE_POLICY_CN_DEEP
                    + " " + call_phrase + "如无需补测，请输出 "
                    "<finish_investigation> 并在其中逐项具体说明这些候选为何不"
                    "影响局部编辑判断，或原图中哪个具体结构能解释该热区。")
        return (f"{label}：你准备判定局部无编辑，但以下高响应候选没有得到同区域"
                f"的排除依据：{detail}。" + CANDIDATE_EVIDENCE_POLICY_CN_DEEP
                + " 当前为正式裁决纯重写轮，不能补测。请仅依据已有证据重新提交"
                "合法 <verdict>，逐项具体说明这些候选为何不影响局部结论或哪个"
                "具体结构能解释该热区；不得编造未执行的测量。")
    if kind == "spatial_citation":
        finding_lines = list(entry.get("finding_lines") or [])
        detail = "\n".join(f"- {line}" for line in finding_lines) or "- 见复核说明"
        if normal:
            if entry_allows and (entry_allowed or not allowed_set):
                action = ("若某个具体空间疑点仍需补测，请从当前允许的局部专家中"
                          "选择一个并只输出一个 <call_x>；")
            else:
                action = "当前复核权限不允许为该分项补测；"
            return (f"{label}：\n{detail}\n" + _SPATIAL_REVIEW_GUIDANCE_CN
                    + " " + action + "若无需补测，请输出 <finish_investigation> "
                    "按两目标要求简要说明修正后的引用/解释及结束理由，随后进入"
                    "正式裁决。")
        return (f"{label}：\n{detail}\n" + _SPATIAL_REVIEW_GUIDANCE_CN
                + " 当前为正式裁决纯重写轮，不能补测。请仅依据已有证据重新提交"
                "合法 <verdict>：自行修正引用、重新解释（含合理语义扩展的空间/"
                "内容关联）或重新裁决。")
    source = (entry.get("note") if normal
              else entry.get("final_note") or entry.get("note"))
    return (f"{label}："
            + _phase_sanitize_review_text(source or "", action_mode))


def _phased_review_feedback(entries, permission: dict) -> str:
    """Unified LAST CHECK feedback for phased mode.

    The returned text carries one action header that matches the permission:
    call-or-finish when returned to investigation, verdict-only when staying in
    formal verdict.  Multiple entries share that single action contract.
    """
    mode = ("investigation"
            if permission.get("protocol_mode") == "normal" else "verdict")
    header = (_PHASE_REVIEW_NORMAL_HEADER if mode == "investigation"
              else _PHASE_REVIEW_REWRITE_HEADER)
    allowed_tools = list(permission.get("allowed_tools") or [])
    findings = [
        _phased_review_finding(entry, mode, allowed_tools=allowed_tools)
        for entry in entries if isinstance(entry, dict)]
    return header + "\n".join(findings) + "\n]"


_AUDIT_GENERIC_VISUAL_TERMS = re.compile(
    r"(整体自然|画面自然|看起来自然|视觉上自然|未见明显异常|无明显异常|"
    r"没有明显异常|无明显编辑痕迹|未见明显编辑痕迹|缺乏明显接缝|"
    r"未见明显接缝|没有明显接缝|纹理自然|自然过渡|自然纹理|"
    r"looks?\s+natural|no\s+obvious|no\s+visible\s+abnorm|natural\s+texture)",
    re.I)
_AUDIT_SPECIFIC_STRUCTURE_TERMS = re.compile(
    r"(水印|watermark|logo|文字|text|边界|轮廓|倒影|反射|reflection|"
    r"阴影|shadow|压缩块|块效应|compression|接缝|seam|物体|object|"
    r"人脸|face|边缘|edge|纹理|texture|背景|background|光照|lighting)",
    re.I)
_AUDIT_STRONG_RULE = (
    "trufor mean_response>=0.75 and same-region reliability>=0.60; "
    "or pim-only mean_response>=0.90")


def _candidate_audit_record(candidate: dict, final_output: str,
                            final_verdict: dict) -> dict:
    """Read-only candidate-level audit; never changes inputs or labels."""
    per_source = candidate.get("per_source") or {}
    sources = list(candidate.get("sources") or [])
    trufor = per_source.get("trufor") or {}
    pim = per_source.get("pim") or {}
    trufor_mean = trufor.get("mean_response")
    trufor_reliability = trufor.get("reliability")
    if "trufor" in sources and not trufor:
        trufor_mean = candidate.get("mean_response")
        trufor_reliability = candidate.get("reliability")
    pim_mean = pim.get("mean_response")
    if pim_mean is None and "pim" in sources and "trufor" not in sources:
        pim_mean = candidate.get("mean_response")
    evidence_ids = sorted({
        str(value) for value in (
            trufor.get("evidence_id"), pim.get("evidence_id"),
            *[item.get("evidence_id")
              for item in (candidate.get("aligned_evidence") or [])
              if isinstance(item, dict)])
        if value})
    strength_info = candidate_strength_assessment(candidate)
    strong = bool(strength_info.get("strong_candidate"))
    same_region_support = bool(
        ("trufor" in per_source and "pim" in per_source)
        or ({"trufor", "pim"}.issubset(set(sources))))
    segments = _candidate_reference_segments(final_output or "", candidate)
    discussion_text = "。".join(segments)
    generic_terms = sorted(set(
        match.group(0) for match in
        _AUDIT_GENERIC_VISUAL_TERMS.finditer(discussion_text)))
    structure_terms = sorted(set(
        match.group(0) for match in
        _AUDIT_SPECIFIC_STRUCTURE_TERMS.finditer(discussion_text)))
    specific_rule_hit = bool(
        _candidate_has_specific_exclusion(final_output or "", candidate))
    explanation_basis_hit = bool(
        _candidate_explained(final_output or "", candidate))
    regions = final_verdict.get("suspicious_regions") or []
    cited_regions = _cited_local_candidates(regions, [candidate])
    cited_in_regions = bool(cited_regions)
    referenced_in_text = bool(segments)
    discussed = bool(referenced_in_text or cited_in_regions)
    final_local = str(final_verdict.get("local_manipulation") or "")
    final_overall = final_verdict.get("verdict")
    cited_evidence_ids = sorted(set(_EVIDENCE_ID.findall(final_output or "")))
    if strong:
        if final_local == "Tampered":
            outcome = ("strong_adopted_tampered" if cited_in_regions
                       else ("strong_candidate_tampered_text_reference_only"
                             if referenced_in_text
                             else "strong_candidate_tampered_uncited"))
        elif final_local in ("Uncertain", "Not tampered"):
            if not discussed:
                outcome = "strong_not_adopted_not_discussed"
            elif specific_rule_hit:
                outcome = "strong_not_adopted_specific_rule_hit"
            elif explanation_basis_hit:
                outcome = "strong_not_adopted_exclusion_basis_only"
            else:
                outcome = "strong_not_adopted_other_reference"
        else:
            outcome = "strong_other_final_local"
    else:
        if final_local == "Tampered":
            outcome = ("non_strong_tampered_cited"
                       if discussed else "non_strong_tampered_uncited")
        elif final_local == "Not tampered":
            outcome = "non_strong_not_tampered"
        elif final_local == "Uncertain":
            outcome = "non_strong_uncertain"
        else:
            outcome = "non_strong_other_final_local"
    return {
        "candidate_id": candidate.get("candidate_id"),
        "bbox_normalized_1000": candidate.get("bbox_normalized_1000"),
        "area_fraction": candidate.get("area_fraction"),
        "expert_sources": sources,
        "evidence_ids": evidence_ids,
        "per_source_evidence_ids": {
            "trufor": trufor.get("evidence_id"),
            "pim": pim.get("evidence_id"),
        },
        "trufor_region_response": trufor_mean,
        "trufor_region_reliability": trufor_reliability,
        "pim_region_response": pim_mean,
        "overall_mean_response": candidate.get("mean_response"),
        "overall_reliability": candidate.get("reliability"),
        "is_strong_candidate": strong,
        "strength_basis": strength_info.get("strength_basis"),
        "per_source_strength": strength_info.get("per_source"),
        "strong_rule": _AUDIT_STRONG_RULE,
        "two_local_experts_same_region_support": same_region_support,
        "overlap": candidate.get("overlap"),
        "final_overall_verdict": final_overall,
        "final_local_manipulation": final_local,
        "cited_in_final_suspicious_regions": cited_in_regions,
        "cited_region_bboxes": [
            item.get("bbox") for item in regions
            if isinstance(item, dict)
        ],
        "referenced_in_final_text": referenced_in_text,
        "discussed_by_model": discussed,
        "discussion_segments_raw": segments,
        "cited_evidence_ids_in_final_output": cited_evidence_ids,
        "existing_exclusion_basis_rule_hit": explanation_basis_hit,
        "existing_specific_exclusion_rule_hit": specific_rule_hit,
        "generic_visual_terms_found_heuristic": generic_terms,
        "specific_structure_terms_found_heuristic": structure_terms,
        "heuristic_note": (
            "关键词/既有规则字段只用于离线筛选；不判定自然结构解释是否成立"
            "或反证是否充分，原始片段与模型输出保留供人工/离线分析"),
        "outcome_class": outcome,
        "adopted_as_tampered": bool(
            final_local == "Tampered" and cited_in_regions),
        "strong_present_final_tampered": bool(
            strong and final_local == "Tampered"),
        "strong_present_final_not_tampered": bool(
            strong and final_local in ("Uncertain", "Not tampered")),
    }


def _candidate_audit_snapshot(candidates: List[dict]) -> List[dict]:
    out = []
    for candidate in candidates or []:
        if not isinstance(candidate, dict) or not _candidate_is_local(candidate):
            continue
        per_source = candidate.get("per_source") or {}
        trufor = per_source.get("trufor") or {}
        pim = per_source.get("pim") or {}
        out.append({
            "candidate_id": candidate.get("candidate_id"),
            "bbox_normalized_1000": candidate.get("bbox_normalized_1000"),
            "sources": list(candidate.get("sources") or []),
            "trufor_region_response": trufor.get("mean_response"),
            "trufor_region_reliability": trufor.get("reliability"),
            "pim_region_response": pim.get("mean_response"),
            "is_strong_candidate": bool(_candidate_is_strong(candidate)),
            "strong_candidate_per_source": {
                expert: bool(item.get("strong_candidate"))
                for expert, item in (
                    candidate_strength_assessment(candidate).get("per_source")
                    or {}).items()},
        })
    return out


def _build_candidate_adoption_audit(
        final_output: str, final_verdict: dict, evidence_chain: List[dict],
        candidates: List[dict], verdict_rounds: List[dict],
        review_rounds: List[dict], model_candidate: Optional[dict] = None,
        local_investigation: Optional[dict] = None) -> dict:
    """Build the independent candidate/review audit payload (read-only)."""
    rounds = [dict(round_data) for round_data in (verdict_rounds or [])]
    final_round_output = final_output or ""
    if (not rounds
            or rounds[-1].get("raw_output") != final_round_output):
        candidate_obj = model_candidate or {}
        rounds.append({
            "round_index": len(rounds),
            "turn": None,
            "source": "final_adopted_output",
            "verdict": final_verdict.get("verdict"),
            "local_manipulation": final_verdict.get("local_manipulation"),
            "suspicious_regions": final_verdict.get("suspicious_regions") or [],
            "primary_evidence": candidate_obj.get("primary_evidence") or [],
            "report": candidate_obj.get("report") or final_verdict.get("report"),
            "synthesis": (candidate_obj.get("synthesis")
                          or final_verdict.get("synthesis")),
            "reasoning": Parser.parse_reasoning(final_round_output) or "",
            "planning": Parser.parse_planning(final_round_output) or "",
            "raw_output": final_round_output,
            "evidence_ids": [
                token.get("evidence_id") for token in evidence_chain or []
                if token.get("evidence_id")],
            "evidence_count": len(evidence_chain or []),
            "tools_measured": [],
            "local_tools_measured": [],
            "local_measurement_present": False,
            "candidate_snapshot": _candidate_audit_snapshot(candidates),
            "received_review_round_id": None,
            "received_review_types": [],
            "reviews_triggered": [],
        })
    for index, round_data in enumerate(rounds):
        round_data["round_index"] = index
        round_data.setdefault("source", "model_verdict_round")
        ids = list(round_data.get("evidence_ids") or [])
        if index == 0:
            prev_ids: List[str] = []
            prev_tools: List[str] = []
        else:
            prev_ids = list(rounds[index - 1].get("evidence_ids") or [])
            prev_tools = list(rounds[index - 1].get("tools_measured") or [])
        new_ids = [eid for eid in ids if eid not in prev_ids]
        round_data["new_evidence_ids_since_previous_verdict"] = new_ids
        round_data["new_evidence_added_since_previous_verdict"] = bool(new_ids)
        tools_measured = list(round_data.get("tools_measured") or [])
        round_data["new_tools_since_previous_verdict"] = [
            tool for tool in tools_measured if tool not in prev_tools]
        round_data["local_measurement_present"] = bool(
            round_data.get("local_measurement_present"))
        prev_local = (rounds[index - 1].get("local_manipulation")
                      if index > 0 else None)
        prev_verdict = (rounds[index - 1].get("verdict")
                        if index > 0 else None)
        cur_local = round_data.get("local_manipulation")
        cur_verdict = round_data.get("verdict")
        round_data["local_changed_from_previous_verdict"] = bool(
            index > 0 and prev_local != cur_local)
        round_data["verdict_changed_from_previous_verdict"] = bool(
            index > 0 and prev_verdict != cur_verdict)
        round_data["local_downgraded_from_tampered"] = bool(
            prev_local == "Tampered"
            and cur_local in ("Uncertain", "Not tampered"))
        round_data["downgraded_without_new_evidence"] = bool(
            round_data["local_downgraded_from_tampered"] and not new_ids)
    round_by_index = {round_data["round_index"]: round_data for round_data in rounds}
    enriched_reviews = []
    for review in review_rounds or []:
        item = dict(review)
        source_index = item.get("source_verdict_round_index")
        source_round = round_by_index.get(source_index) if source_index is not None else None
        if source_round is not None:
            item.setdefault("source_verdict", {
                "verdict": source_round.get("verdict"),
                "local_manipulation": source_round.get("local_manipulation"),
            })
            source_ids = set(source_round.get("evidence_ids") or [])
            before_tools = list(source_round.get("tools_measured") or [])
        else:
            source_ids = set()
            before_tools = []
        item["tools_measured_before_review"] = before_tools
        next_round = None
        if source_index is not None:
            next_round = next(
                (round_data for round_data in rounds
                 if round_data["round_index"] > source_index), None)
        if next_round is not None:
            next_ids = set(next_round.get("evidence_ids") or [])
            new_ids = sorted(next_ids - source_ids)
            after_tools = list(next_round.get("tools_measured") or [])
            item["next_verdict_round_index"] = next_round["round_index"]
            item["next_verdict"] = next_round.get("verdict")
            item["next_local_manipulation"] = next_round.get(
                "local_manipulation")
            item["new_evidence_ids_after_review"] = new_ids
            item["new_evidence_added_after_review"] = bool(new_ids)
            item["tools_measured_after_review"] = after_tools
            item["new_tools_after_review"] = [
                tool for tool in after_tools if tool not in set(before_tools)]
            item["tools_called_during_review"] = list(
                item.get("called_tools") or [])
            before_local = (source_round or {}).get("local_manipulation")
            before_verdict = (source_round or {}).get("verdict")
            after_local = next_round.get("local_manipulation")
            after_verdict = next_round.get("verdict")
            if before_local == after_local and before_verdict == after_verdict:
                item["judgment_after_review"] = "maintained"
            else:
                item["judgment_after_review"] = "changed"
            item["local_downgraded_after_review"] = bool(
                before_local == "Tampered"
                and after_local in ("Uncertain", "Not tampered"))
            item["downgraded_without_new_evidence"] = bool(
                item["local_downgraded_after_review"] and not new_ids)
        else:
            item.setdefault("judgment_after_review", "no_subsequent_verdict")
            item.setdefault("new_evidence_ids_after_review", [])
            item.setdefault("new_evidence_added_after_review", False)
            item.setdefault("tools_measured_after_review", before_tools)
            item.setdefault("new_tools_after_review", [])
            item.setdefault("tools_called_during_review", list(
                item.get("called_tools") or []))
            item.setdefault("local_downgraded_after_review", False)
            item.setdefault("downgraded_without_new_evidence", False)
        items = item.get("review_entries") or []
        item["candidate_strength_review"] = bool(any(
            entry.get("kind") == "local_closing"
            and "tampered_without_strong_candidate" in (entry.get("issues") or [])
            for entry in items))
        item["candidate_exclusion_review"] = bool(any(
            entry.get("kind") == "candidate_exclusion" for entry in items))
        item["allowed_retest"] = bool(
            (item.get("permission") or {}).get("retest_allowed"))
        item["allowed_tools"] = list(
            (item.get("permission") or {}).get("allowed_tools") or [])
        item["protocol_mode_for_response"] = (
            (item.get("permission") or {}).get("protocol_mode"))
        enriched_reviews.append(item)
    for review in enriched_reviews:
        idx = review.get("source_verdict_round_index")
        if idx in round_by_index:
            round_by_index[idx].setdefault("reviews_triggered", []).append({
                "review_round_id": review.get("review_round_id"),
                "review_types": [
                    entry.get("kind") for entry in review.get("review_entries") or []],
                "allows_retest": review.get("allowed_retest"),
                "protocol_mode": review.get("protocol_mode_for_response"),
                "allowed_tools": review.get("allowed_tools"),
            })
    candidate_records = [
        _candidate_audit_record(candidate, final_round_output, final_verdict)
        for candidate in (candidates or [])
        if isinstance(candidate, dict) and _candidate_is_local(candidate)
    ]
    for record in candidate_records:
        cid = record.get("candidate_id")
        related = []
        for review in enriched_reviews:
            entries = review.get("review_entries") or []
            mentioned = any(
                cid in (entry.get("candidate_ids") or [])
                for entry in entries)
            strength = any(
                entry.get("kind") in ("candidate_exclusion", "local_closing")
                for entry in entries)
            if not (mentioned or strength):
                continue
            related.append({
                "review_round_id": review.get("review_round_id"),
                "review_types": [
                    entry.get("kind") for entry in entries],
                "candidate_ids_in_review": sorted({
                    item for entry in entries
                    for item in (entry.get("candidate_ids") or [])}),
                "permission": review.get("permission"),
                "allowed_actions": (review.get("permission") or {}).get(
                    "allowed_actions"),
                "allowed_tools": (review.get("permission") or {}).get(
                    "allowed_tools"),
                "model_action": review.get("model_action"),
                "model_protocol_mode": review.get("model_protocol_mode"),
                "model_verdict": review.get("model_verdict"),
                "model_local_manipulation": review.get("model_local_manipulation"),
                "judgment_after_review": review.get("judgment_after_review"),
                "new_evidence_added_after_review": review.get(
                    "new_evidence_added_after_review"),
                "new_tools_after_review": review.get("new_tools_after_review") or [],
                "downgraded_without_new_evidence": review.get(
                    "downgraded_without_new_evidence"),
            })
        record["related_review_rounds"] = related
    final_local = str(final_verdict.get("local_manipulation") or "")
    strong_records = [c for c in candidate_records if c["is_strong_candidate"]]
    strong_adopted = [c for c in strong_records if c["adopted_as_tampered"]]
    strong_not_adopted = [
        c for c in strong_records
        if final_local in ("Uncertain", "Not tampered")]
    downgrade_events = [
        {
            "verdict_round_index": r["round_index"],
            "received_review_round_id": r.get("received_review_round_id"),
            "received_review_types": r.get("received_review_types") or [],
            "from_local": rounds[r["round_index"] - 1].get("local_manipulation")
            if r["round_index"] > 0 else None,
            "to_local": r.get("local_manipulation"),
            "from_verdict": rounds[r["round_index"] - 1].get("verdict")
            if r["round_index"] > 0 else None,
            "to_verdict": r.get("verdict"),
            "new_evidence_added": r.get("new_evidence_added_since_previous_verdict"),
            "new_evidence_ids": r.get("new_evidence_ids_since_previous_verdict") or [],
            "new_tools": r.get("new_tools_since_previous_verdict") or [],
            "downgraded_without_new_evidence": r.get("downgraded_without_new_evidence"),
            "raw_output": r.get("raw_output"),
            "report": r.get("report"),
            "reasoning": r.get("reasoning"),
            "suspicious_regions": r.get("suspicious_regions") or [],
        }
        for r in rounds
        if r.get("local_downgraded_from_tampered")
        and r.get("received_review_round_id") is not None
    ]
    final_validation_downgrade_events = [
        {
            "verdict_round_index": r["round_index"],
            "received_final_validation_feedback": True,
            "from_local": rounds[r["round_index"] - 1].get("local_manipulation")
            if r["round_index"] > 0 else None,
            "to_local": r.get("local_manipulation"),
            "from_verdict": rounds[r["round_index"] - 1].get("verdict")
            if r["round_index"] > 0 else None,
            "to_verdict": r.get("verdict"),
            "new_evidence_added": r.get(
                "new_evidence_added_since_previous_verdict"),
            "new_evidence_ids": r.get(
                "new_evidence_ids_since_previous_verdict") or [],
            "new_tools": r.get("new_tools_since_previous_verdict") or [],
            "downgraded_without_new_evidence": r.get(
                "downgraded_without_new_evidence"),
            "raw_output": r.get("raw_output"),
            "report": r.get("report"),
            "reasoning": r.get("reasoning"),
            "suspicious_regions": r.get("suspicious_regions") or [],
        }
        for r in rounds
        if r.get("local_downgraded_from_tampered")
        and r.get("received_final_validation_feedback")
    ]
    loc = local_investigation or {}
    local_measured = loc.get("local_capability_measured")
    if local_measured is None:
        local_measured = any(
            token.get("capability") == "local_manipulation"
            and token.get("status", "measured") != "failed"
            for token in (evidence_chain or []))
    callable_local = list(loc.get("callable_local_tools_at_close") or [])
    unfinished = loc.get("unfinished_local_investigation_direct_close")
    if unfinished is None:
        unfinished = bool(
            not local_measured
            and final_local in ("Uncertain", "Not tampered", ""))
    reason_raw = loc.get("direct_close_reason_raw")
    if unfinished and not reason_raw:
        last = rounds[-1] if rounds else {}
        reason_raw = {
            "verdict": last.get("verdict"),
            "local_manipulation": last.get("local_manipulation"),
            "reasoning": last.get("reasoning"),
            "synthesis": last.get("synthesis"),
            "report": last.get("report"),
        }
    summary = {
        "final_overall_verdict": final_verdict.get("verdict"),
        "final_local_manipulation": final_local,
        "candidate_count": len(candidate_records),
        "strong_candidate_count": len(strong_records),
        "has_strong_candidate": bool(strong_records),
        "strong_candidates_adopted_as_tampered": len(strong_adopted),
        "strong_candidates_not_adopted": len(strong_not_adopted),
        "strong_not_adopted_not_discussed": sum(
            1 for c in strong_not_adopted
            if c["outcome_class"] == "strong_not_adopted_not_discussed"),
        "strong_not_adopted_specific_rule_hit": sum(
            1 for c in strong_not_adopted
            if c["outcome_class"] == "strong_not_adopted_specific_rule_hit"),
        "strong_not_adopted_exclusion_basis_only": sum(
            1 for c in strong_not_adopted
            if c["outcome_class"] == "strong_not_adopted_exclusion_basis_only"),
        "strong_not_adopted_other_reference": sum(
            1 for c in strong_not_adopted
            if c["outcome_class"] == "strong_not_adopted_other_reference"),
        "final_local_tampered": final_local == "Tampered",
        "no_strong_candidate_but_final_tampered": bool(
            final_local == "Tampered" and not strong_records),
        "final_tampered_without_cited_strong_candidate": bool(
            final_local == "Tampered"
            and not any(c["adopted_as_tampered"] for c in strong_records)),
        "local_capability_measured": bool(local_measured),
        "callable_local_tools_at_close": callable_local,
        "unfinished_local_investigation_direct_close": bool(unfinished),
        "unfinished_local_investigation_reason_raw": reason_raw,
        "tampered_downgraded_after_review": len(downgrade_events),
        "tampered_downgraded_after_review_without_new_evidence": sum(
            1 for event in downgrade_events
            if event.get("downgraded_without_new_evidence")),
        "tampered_downgraded_after_review_without_new_evidence_to_uncertain": sum(
            1 for event in downgrade_events
            if event.get("downgraded_without_new_evidence")
            and event.get("to_local") == "Uncertain"),
        "tampered_downgraded_after_review_without_new_evidence_to_not_tampered": sum(
            1 for event in downgrade_events
            if event.get("downgraded_without_new_evidence")
            and event.get("to_local") == "Not tampered"),
        "tampered_downgraded_any_round": sum(
            1 for r in rounds if r.get("local_downgraded_from_tampered")),
        "tampered_downgraded_after_final_validation": sum(
            1 for r in rounds
            if r.get("local_downgraded_from_tampered")
            and r.get("received_final_validation_feedback")),
        "review_rounds_total": len(enriched_reviews),
        "review_rounds_allowing_retest": sum(
            1 for review in enriched_reviews if review.get("allowed_retest")),
        "review_rounds_rewrite_only": sum(
            1 for review in enriched_reviews if not review.get("allowed_retest")),
        "review_rounds_with_model_retest": sum(
            1 for review in enriched_reviews
            if review.get("model_action") in ("retest", "call")),
        "candidate_strength_reviews": sum(
            1 for review in enriched_reviews
            if review.get("candidate_strength_review")),
        "candidate_strength_review_outcomes": {
            str(key): sum(
                1 for review in enriched_reviews
                if review.get("candidate_strength_review")
                and review.get("judgment_after_review") == key)
            for key in ("maintained", "changed", "no_subsequent_verdict")
        },
    }
    return {
        "schema": "deep_candidate_adoption_audit/1",
        "candidates": candidate_records,
        "verdict_rounds": rounds,
        "review_rounds": enriched_reviews,
        "downgrade_events_after_review": downgrade_events,
        "downgrade_events_after_final_validation": final_validation_downgrade_events,
        "summary": summary,
        "notes": [
            "独立内部分析字段，不改变模型输入、结案条件、工具权限或最终标签。",
            "explanation/outcome heuristic 字段仅用于离线筛选；原始模型片段保留，"
            "自然结构解释是否成立、反证是否充分需离线/人工语义判断。",
        ],
    }


class ForensicStateMachine:
    """
    Central state machine that orchestrates the MLLM-Expert interaction loop.

    Usage:
        fsm = ForensicStateMachine(mllm_client, experts, logger)
        result = fsm.run("path/to/image.jpg")
    """

    # Expert registry — maps MLLM call tag names to registry keys.
    # G2-e (plan.md §4.9): the runtime ships the v2 frequency expert, and
    # its source name is distinct from v1's, so calibration lookups reach the
    # v2 entry rather than v1's disabled:no-signal one.  v1 is never
    # registered; ELA stays out too (its G2-b skill is compression history).
    EXPERT_KEY_MAP = {
        # 阶段 4.4：默认工具箱只保留经 val 评测选定的三个（PROBE 主检测器、
        # NPR-A 作 PNG 条件补充、UnivFD 进小批对照）。freq/jpeg/noise 已退役，
        # 保留映射只为旧会话/旧 trace 的派发与解析，不再进入新提示词。
        "probe": "probe_dino_expert",
        "npr": "npr_expert",
        "univfd": "univfd_expert",
        "trufor": "trufor_expert",
        "pim": "pim_expert",
        # retired (replay only)
        "freq": "frequency_expert_v2",
        "noise": "noise_expert",
        "jpeg": "jpeg_expert",
    }

    # Expert registry — maps source_name to MLLM call tag
    EXPERT_SOURCE_MAP = {
        "probe_dino_expert": "probe",
        "npr_expert": "npr",
        "univfd_expert": "univfd",
        "trufor_expert": "trufor",
        "pim_expert": "pim",
        # retired (replay only)
        "frequency_expert_v2": "freq",
        "frequency_expert": "freq",      # deprecated v1 (old traces only)
        "noise_expert": "noise",
        "jpeg_expert": "jpeg",
    }

    # 当前默认工具池：快判和深判共用 PROBE + TruFor + PIM。显式 `tools=`
    # 仍可覆盖；历史评测/回放入口用 HISTORICAL_TOOL_TAGS 显式请求旧三专家。
    CURRENT_TOOL_TAGS = ("probe", "trufor", "pim")
    HISTORICAL_TOOL_TAGS = ("probe", "npr", "univfd")
    # 联合任务最小闭环：一个整图专家 + 一个局部专家；通过 main.build_pipeline
    # 的显式 tools 参数启用，不改变默认工具池。
    DUAL_TOOL_TAGS = ("probe", "trufor")

    def __init__(
        self,
        mllm_client,
        experts: dict,
        logger: Optional[SessionLogger] = None,
        evidence_injection: str = "text+image",
        allow_exploration: bool = True,
        condition: Optional[str] = None,
        request_mode: str = "deep",
        capability_registry: Optional[CapabilityRegistry] = None,
        fast_real_guard: bool = False,
        last_check: bool = False,
        candidate_exclusion: bool = True,
        first_look: bool = False,
        separated_phases: Optional[bool] = None,
    ):
        """
        Args:
            mllm_client: BaseMLLMClient instance (mock or real).
            experts: Dict mapping expert source_name → BaseExpert instance.
            logger: SessionLogger instance for SFT trace collection.
            evidence_injection: How executed evidence reaches the MLLM
                conversation (G2-d experiment axis):
                  - "text+image" (default, G2-c): Evidence Token JSON plus the
                    region crop and expert artifacts;
                  - "text" (G1 behaviour): Evidence Token JSON only;
                  - "image": region crop and artifacts, with the text replaced
                    by a neutral marker (no numbers are shown to the model);
                  - "none": nothing is surfaced (RGB baseline); calls are still
                    executed and recorded for audit.
            condition: The image's format cell ("png" / "jpeg_q95" / ...) when
                the caller knows it — the calibration table's per-format
                separations are then used as the token weights instead of the
                pooled value (G7 A2).  None keeps the pooled weight.
            allow_exploration: False when the session's protocol forbids tool
                calls (the no-tool baseline).  The halting policy then judges
                the model's own verdict instead of demanding evidence that
                cannot arrive — otherwise the arm spins to the turn budget and
                abstains on everything, which measures the policy rather than
                the model.
            capability_registry: call ID -> capability -> expert binding table.
                None loads the shipped registry.
            fast_real_guard: retained for replay compatibility.  Fast mode now
                always runs the fixed Real review when a Real candidate follows
                a low whole-image score and the local question is unmeasured;
                this flag no longer enables or disables that review.
            last_check: shared optional closing review.  In deep mode it is
                one evidence review before accepting a conclusion while a
                served expert is still untried.  In fast mode the Real review
                is fixed and independent of this switch; only the closing-gap
                audit uses `last_check`.  Off by default.  The mandatory
                ledger/format, duplicate and budget checks are unaffected.
            candidate_exclusion: deep LAST CHECK per-region review for a local
                Not-tampered conclusion with unexplained material candidates.
                On by default; the A/B experiment can disable it without
                changing the other LAST CHECK checks.
        """
        self._condition = condition
        if evidence_injection not in ("text+image", "text", "image", "none"):
            raise ValueError(f"unknown evidence_injection: {evidence_injection}")
        if request_mode not in ("fast", "deep"):
            raise ValueError(f"request_mode must be 'fast' or 'deep', got {request_mode!r}")
        self._request_mode = request_mode
        self._capabilities = capability_registry or load_registry()
        # Fast mode always runs the fixed Real review: a low whole-image score
        # is not evidence against local editing.  `fast_real_guard` is kept
        # only for replay/config compatibility; it no longer gates the flow.
        # `last_check` remains the deep-mode optional review switch, and in
        # fast mode only affects the closing-gap audit.
        self._fast_real_guard = bool(fast_real_guard)
        self._last_check = bool(last_check)
        self._candidate_exclusion = bool(candidate_exclusion)
        self._first_look = bool(first_look)
        env_flag = os.environ.get(
            DEEP_SEPARATED_PHASES_ENV, "0").strip().lower() in (
                "1", "true", "yes", "on")
        self._separated_phases_requested = bool(
            env_flag if separated_phases is None else separated_phases)
        # §14.146: independent switch; only deep mode under v3 is eligible.
        # Off keeps §14.145 behaviour and frozen prompt hashes unchanged.
        self._deep_phased = bool(
            self._separated_phases_requested
            and self._request_mode == "deep"
            and HALTING_POLICY == "v3")
        self._phase_turn_budget = (
            MAX_MODEL_TURNS + DEEP_SEPARATED_TURN_BUDGET_EXTRA
            if self._deep_phased else MAX_MODEL_TURNS)
        self._phase_prompts: Optional[dict] = None
        self._phase_runtime: Optional[dict] = None

        self._mllm = mllm_client
        self._experts = experts  # source_name -> BaseExpert instance
        self._logger = logger or SessionLogger()
        self._evidence_injection = evidence_injection
        self._allow_exploration = allow_exploration

        # 参考后验只属于 v1/v2 复算；v3 没有读者，就不加载校准表——"关闭"必须是
        # 真的不读。这里按**运行中的策略**求值（策略可在运行时切换），不是 import 时常量。
        self._uses_reference = uses_reference_posterior(HALTING_POLICY)
        self._reliability_table = (ReliabilityTable.load()
                                   if self._uses_reference else None)

        # Build reverse lookup for expert dispatch.  The capability registry
        # is the authority: a call ID is bound to a source_name there, and a
        # replacement expert is reached by changing that binding.  The legacy
        # map only fills in experts the registry does not mention (old custom
        # sessions), and never overrides a registry binding.
        self._expert_by_call: Dict[str, str] = {}
        self._call_by_source: Dict[str, str] = {}
        for binding in self._capabilities.tools:
            if binding.source_name in self._experts:
                self._expert_by_call[binding.call_id] = binding.source_name
                self._call_by_source[binding.source_name] = binding.call_id
        for call_name, source_name in self.EXPERT_KEY_MAP.items():
            if source_name not in self._experts:
                continue
            if source_name in self._call_by_source:
                continue
            if call_name in self._expert_by_call:
                continue
            self._expert_by_call[call_name] = source_name
            self._call_by_source[source_name] = call_name
        # Parser's whitelist is static for old sessions; add every call ID
        # this registry can serve.  Unknown tags remain unparsed, which is the
        # existing "this tag is not a tool" behaviour.
        self._known_parser_tools = set(Parser.CALLABLE_TOOLS) | set(
            self._expert_by_call) | set(self._capabilities.tool_ids())
        if self._deep_phased:
            from mllm.message_builder import build_deep_separated_phase_prompts
            served_tools = sorted(self._expert_by_call)
            self._phase_prompts = build_deep_separated_phase_prompts(
                served_tools, capability_registry=self._capabilities,
                first_look=self._first_look)

    # ------------------------------------------------------------------
    # Capability interface
    # ------------------------------------------------------------------

    def _tool_id(self, source_name: str) -> str:
        """The model-facing call ID for an expert source name."""
        return self._call_by_source.get(source_name, source_name)

    def _capability_key(self, source_name: str) -> Optional[str]:
        binding = self._capabilities.binding_for_source(source_name)
        return binding.capability if binding else None

    def _capability_tool_ids(self, capability: str) -> List[str]:
        return [binding.call_id for binding in self._capabilities.tools_for(capability)
                if binding.source_name in self._experts]

    def _local_tool_ids(self) -> List[str]:
        return self._capability_tool_ids("local_manipulation")

    def _whole_tool_ids(self) -> List[str]:
        return self._capability_tool_ids("whole_image_origin")

    def _has_local_capability(self) -> bool:
        return bool(self._local_tool_ids())

    def _measured_with_capability(self, evidence_chain: List[dict],
                                  capability: str) -> List[str]:
        """Source names with a valid measurement under a capability."""
        sources = set(self._capabilities.sources_for(capability))
        return [token.get("source") for token in evidence_chain
                if token.get("source") in sources
                and token.get("status", "measured") != "failed"]

    def _whole_measurement_low(self, evidence_chain: List[dict]) -> bool:
        """Whether a valid whole-image origin measurement points to Real.

        This is the condition the fast Real guard reacts to: a low whole-image
        score weakens whole-image generation suspicion, but says nothing about
        local editing.  Direction comes from the same model-visible pack the
        model received; raw threshold is only a fallback for old tokens.
        """
        for token in evidence_chain:
            if token.get("status") == "failed":
                continue
            if self._capability_key(token.get("source")) != "whole_image_origin":
                continue
            pack = EvidenceTokenizer.model_visible(
                token, request_mode=self._request_mode)
            score = pack.get("score") or {}
            if score.get("direction_for_this_value") == "Real":
                return True
            raw = token.get("raw_metric")
            threshold = token.get("threshold")
            if (isinstance(raw, (int, float))
                    and isinstance(threshold, (int, float))
                    and float(raw) < float(threshold)):
                return True
            if token.get("support") == "Real":
                return True
        return False

    # ------------------------------------------------------------------
    # §14.146 separated deep investigation / formal verdict phase helpers
    # ------------------------------------------------------------------

    def _phase_active(self) -> bool:
        return bool(self._deep_phased and self._phase_runtime is not None)

    def _set_mllm_system_prompt(self, text: str) -> None:
        """Switch the system prompt of the MLLM client for the active phase.

        Real Qwen clients expose a writable ``system_prompt`` property; test
        doubles without one simply keep their own behaviour and are unaffected.
        """
        if not text:
            return
        try:
            setattr(self._mllm, "system_prompt", text)
        except Exception:  # noqa: BLE001
            pass

    def _phase_set_system_prompt(self, phase: str) -> None:
        if not self._phase_prompts:
            return
        text = (self._phase_prompts["investigation_system_prompt"]
                if phase == "investigation"
                else self._phase_prompts["formal_verdict_system_prompt"])
        self._set_mllm_system_prompt(text)

    @staticmethod
    def _phase_prompt_record(text: str) -> dict:
        return {
            "chars": len(text or ""),
            "sha16": hashlib.sha256((text or "").encode("utf-8")).hexdigest()[:16],
            "text": text or "",
        }

    def _phase_add_prompt_message(self, kind: str, text: str,
                                  *, turn: Optional[int] = None) -> dict:
        rt = self._phase_runtime
        if rt is None:
            return {}
        rec = {
            "seq": len(rt["prompt_messages"]),
            "kind": kind,
            "turn": int(rt.get("model_turn_count", 0)
                        if turn is None else turn),
            "chars": len(text or ""),
            "sha16": hashlib.sha256((text or "").encode("utf-8")).hexdigest()[:16],
            "text": text or "",
        }
        rt["prompt_messages"].append(rec)
        return rec

    def _phase_event(self, kind: str, **details) -> dict:
        rt = self._phase_runtime
        if rt is None:
            return {}
        ev = {
            "seq": len(rt["events"]),
            "kind": kind,
            "turn": int(rt.get("model_turn_count", 0)),
            "phase": rt.get("phase"),
            **details,
        }
        rt["events"].append(ev)
        return ev

    def _phase_execution_context(
            self, *, phase: Optional[str] = None,
            review_pending: Optional[dict] = None,
            forced_closure: bool = False,
            budget_exhausted: bool = False,
            restriction_reason: Optional[str] = None) -> dict:
        rt = self._phase_runtime
        phase_now = phase or rt.get("phase", "investigation")
        used_turns = int(rt.get("model_turn_count", 0))
        limit_turns = int(rt.get("turn_budget", self._phase_turn_budget))
        used_exp = int(rt.get("expert_call_count", 0))
        exp_limit = MAX_EXPERT_CALLS
        remaining_exp = max(0, exp_limit - used_exp)
        remaining_turns = max(0, limit_turns - used_turns)
        tools_allowed = phase_now == "investigation"
        allowed_tools: Optional[List[str]] = None
        retest_allowed = False
        review_mode = None
        if review_pending:
            review_mode = review_pending.get("protocol_mode")
            retest_allowed = bool(
                review_pending.get("retest_allowed")
                or (review_pending.get("permission") or {}).get(
                    "retest_allowed"))
            if review_mode == "final" or not retest_allowed:
                tools_allowed = False
                allowed_tools = []
                restriction_reason = restriction_reason or "review_rewrite_only"
            else:
                tools_allowed = True
                allowed_tools = list(review_pending.get("allowed_tools") or [])
        if phase_now != "investigation":
            tools_allowed = False
            allowed_tools = []
            restriction_reason = restriction_reason or "formal_verdict_phase_no_tools"
        if forced_closure:
            tools_allowed = False
            allowed_tools = []
            restriction_reason = restriction_reason or "forced_closure"
        if budget_exhausted or remaining_exp <= 0 or remaining_turns <= 0:
            if phase_now == "investigation":
                restriction_reason = restriction_reason or (
                    "budget_exhausted" if budget_exhausted
                    else "expert_call_budget_exhausted" if remaining_exp <= 0
                    else "model_turn_budget_exhausted")
        if restriction_reason and review_mode == "final":
            restriction_reason = "review_rewrite_only"
        ctx = {
            "phase": phase_now,
            "tools_allowed": bool(tools_allowed),
            "allowed_tools": allowed_tools,
            "forced_closure": bool(forced_closure),
            "expert_calls_used": used_exp,
            "expert_calls_limit": exp_limit,
            "expert_calls_remaining": remaining_exp,
            "model_turns_used": used_turns,
            "model_turns_limit": limit_turns,
            "model_turns_remaining": remaining_turns,
            "budget_exhausted": bool(budget_exhausted),
            "retest_allowed": bool(retest_allowed),
            "review_protocol_mode": review_mode,
            "restriction_reason": restriction_reason,
        }
        rt["tracker"].update_execution_context(**ctx)
        return ctx

    def _phase_snapshot(
            self, node: str, action_type: str, *,
            tool: Optional[str] = None, reason: Optional[str] = None,
            phase: Optional[str] = None,
            review_pending: Optional[dict] = None,
            forced_closure: bool = False,
            budget_exhausted: bool = False,
            restriction_reason: Optional[str] = None,
            extra: Optional[dict] = None) -> Optional[dict]:
        if not self._phase_active():
            return None
        rt = self._phase_runtime
        phase_now = phase or rt.get("phase", "investigation")
        ctx = self._phase_execution_context(
            phase=phase_now, review_pending=review_pending,
            forced_closure=forced_closure,
            budget_exhausted=budget_exhausted,
            restriction_reason=restriction_reason)
        snap = rt["tracker"].snapshot(
            budget_exhausted=budget_exhausted,
            termination_reason=rt.get("termination_reason"),
            turn=int(rt.get("model_turn_count", 0)),
            include_history=False)
        g = snap["global_investigation"]
        loc = snap["local_investigation"]
        rec = {
            "seq": len(rt["snapshots"]),
            "node": node,
            "phase": phase_now,
            "model_turn": int(rt.get("model_turn_count", 0)),
            "action_type": action_type,
            "tool": tool,
            "reason": reason,
            "global_investigation": g,
            "local_investigation": loc,
            "served_tools": snap["served_tools"],
            "executed_experts": [
                expert for item in (
                    g.get("measured_experts") or []) + (
                    loc.get("measured_experts") or [])
                for expert in [item]],
            "used_tools": list(g.get("measured_tools") or []) + list(
                loc.get("measured_tools") or []),
            "valid_evidence_ids": [
                m.get("evidence_id") for m in (
                    (g.get("measurements") or []) +
                    (loc.get("measurements") or []))
                if isinstance(m, dict) and m.get("evidence_id")],
            "failed_tools": list(g.get("failed_tools") or []) + list(
                loc.get("failed_tools") or []),
            "budget": {
                "expert_calls_used": ctx["expert_calls_used"],
                "expert_calls_limit": ctx["expert_calls_limit"],
                "expert_calls_remaining": ctx["expert_calls_remaining"],
                "model_turns_used": ctx["model_turns_used"],
                "model_turns_limit": ctx["model_turns_limit"],
                "model_turns_remaining": ctx["model_turns_remaining"],
                "expert_budget_exhausted": ctx["expert_calls_remaining"] <= 0,
                "model_turn_budget_exhausted": ctx["model_turns_remaining"] <= 0,
                "budget_exhausted": ctx["budget_exhausted"],
            },
            "execution_context": ctx,
            "phase_permissions": {
                "tools_allowed": ctx["tools_allowed"],
                "allowed_tools": ctx["allowed_tools"],
                "retest_allowed": ctx["retest_allowed"],
                "review_protocol_mode": ctx["review_protocol_mode"],
                "restriction_reason": ctx["restriction_reason"],
                "forced_closure": ctx["forced_closure"],
            },
        }
        if extra:
            for key, value in extra.items():
                rec[key] = copy.deepcopy(value)
        rt["snapshots"].append(rec)
        return rec

    def _phase_allowed_actions(
            self, *, phase: Optional[str] = None,
            review_pending: Optional[dict] = None,
            forced_closure: bool = False,
            budget_exhausted: bool = False) -> tuple:
        rt = self._phase_runtime
        phase_now = phase or rt.get("phase", "investigation")
        ctx = self._phase_execution_context(
            phase=phase_now, review_pending=review_pending,
            forced_closure=forced_closure,
            budget_exhausted=budget_exhausted)
        snap = rt["tracker"].snapshot(
            budget_exhausted=budget_exhausted,
            termination_reason=rt.get("termination_reason"),
            include_history=False)
        callable_tools: List[str] = []
        for dim in ("global", "local"):
            for tool in snap[f"{dim}_investigation"].get("available_tools") or []:
                if tool not in callable_tools:
                    callable_tools.append(tool)
        if phase_now == "investigation":
            actions = [f"call_{tool}" for tool in callable_tools]
            actions.append("finish_investigation")
        else:
            if forced_closure or (
                    review_pending is not None
                    and review_pending.get("protocol_mode") == "final"):
                actions = ["rewrite_verdict_only"]
            else:
                actions = ["submit_verdict"]
        return actions, ctx, callable_tools

    def _phase_state_block(
            self, *, phase: Optional[str] = None,
            review_pending: Optional[dict] = None,
            forced_closure: bool = False,
            budget_exhausted: bool = False) -> tuple:
        rt = self._phase_runtime
        phase_now = phase or rt.get("phase", "investigation")
        actions, ctx, callable_tools = self._phase_allowed_actions(
            phase=phase_now, review_pending=review_pending,
            forced_closure=forced_closure,
            budget_exhausted=budget_exhausted)
        block = rt["tracker"].prompt_state_block(
            phase=phase_now, allowed_actions=actions,
            budget_context={
                "expert_calls_remaining": ctx["expert_calls_remaining"],
                "expert_calls_limit": ctx["expert_calls_limit"],
                "model_turns_remaining": ctx["model_turns_remaining"],
                "model_turns_limit": ctx["model_turns_limit"],
            })
        return block, actions, ctx

    def _phase_inject_state_note(self, kind: str, *, conversation=None,
                                 review_pending: Optional[dict] = None,
                                 phase: Optional[str] = None) -> Optional[str]:
        if not self._phase_active():
            return None
        rt = self._phase_runtime
        block, _actions, _ctx = self._phase_state_block(
            phase=phase, review_pending=review_pending)
        note = ("[System: 调查状态（客观记录；Measured 仅表示已获得有效测量，"
                "不代表证据充分或支持标签；请分别考虑总体与局部两个目标并区分"
                "已测量有充分证据/已测量但证据有歧义/尚未测量/工具不可用或失败；"
                "available_for_review 仅供参考，并非必须调用的任务，也不构成强制"
                "配额；结束调查须分别说明两目标证据与未决原因）\n" + block + "]")
        self._phase_add_prompt_message(kind, note)
        self._logger.add_system_message(note)
        if conversation is not None:
            conversation.append({"from": "user", "value": note})
        return note

    def _phase_switch_formal_message(self) -> str:
        rt = self._phase_runtime
        block, _actions, _ctx = self._phase_state_block(phase="verdict")
        msg = self._phase_prompts["phase_switch_formal_template"].replace(
            "{state_block}", block)
        return msg

    def _phase_return_investigation_message(
            self, return_reason: str,
            review_pending: Optional[dict] = None) -> str:
        rt = self._phase_runtime
        block, actions, _ctx = self._phase_state_block(
            phase="investigation", review_pending=review_pending)
        msg = self._phase_prompts["last_check_return_template"].replace(
            "{state_block}", block).replace(
                "{allowed_actions}", " / ".join(actions)).replace(
                    "{return_reason}", return_reason or "last_check_retest_allowed")
        return msg

    def _phase_forced_formal_message(self) -> str:
        block, _actions, _ctx = self._phase_state_block(phase="verdict")
        msg = ("[System: 已进入正式裁决阶段（调查在当前预算/协议条件下结束）。"
               "请仅依据完整会话中的原图、所有实际专家证据、候选区域和调查状态，"
               "按正式裁决 schema 输出一个 <verdict>；不得输出 <call_*> 或 "
               "<finish_investigation>；控制器不会执行专家调用。\n"
               "schema: " + self._phase_prompts["verdict_schema_line"] + "\n"
               + block + "]")
        return msg

    def _phase_init_runtime(self, tracker, *, evidence_chain, measured_sources,
                            failed_sources, conversation) -> None:
        if not self._deep_phased or not self._phase_prompts:
            self._phase_runtime = None
            return
        prompts = self._phase_prompts
        rt = {
            "phase": "investigation",
            "tracker": tracker,
            "snapshots": [],
            "events": [],
            "turn_records": [],
            "finish_events": [],
            "prompt_messages": [],
            "review_returns": [],
            "turn_budget": self._phase_turn_budget,
            "original_turn_budget": MAX_MODEL_TURNS,
            "model_turn_count": 0,
            "expert_call_count": 0,
            "evidence_chain": evidence_chain,
            "measured_sources": measured_sources,
            "failed_sources": failed_sources,
            "termination_reason": None,
            "in_post_last_check_investigation": False,
            "last_formal_verdict_evidence_count": None,
            "formal_verdict_count": 0,
            "finish_count": 0,
            "early_verdict_violations": 0,
            "verdict_phase_call_refusals": 0,
            "verdict_phase_finish_refusals": 0,
            "investigation_stage_calls": 0,
            "investigation_stage_first_calls": 0,
            "investigation_stage_autonomous_retests": 0,
            "post_last_check_retests": 0,
            "pure_verdict_rewrites": 0,
            "last_check_returns_to_investigation": 0,
            "last_check_rewrite_only": 0,
            "retest_permission_refusals": 0,
            "forced_conclusion_count": 0,
            "prompt_artifacts": {
                "before_deep_prompt": self._phase_prompt_record(
                    prompts["base_deep_prompt"]),
                "investigation_system_prompt": self._phase_prompt_record(
                    prompts["investigation_system_prompt"]),
                "formal_verdict_system_prompt": self._phase_prompt_record(
                    prompts["formal_verdict_system_prompt"]),
                "phase_switch_formal_template": self._phase_prompt_record(
                    prompts["phase_switch_formal_template"]),
                "last_check_return_template": self._phase_prompt_record(
                    prompts["last_check_return_template"]),
                "verdict_schema_line": self._phase_prompt_record(
                    prompts["verdict_schema_line"]),
                "deep_user_request_before": self._phase_prompt_record(
                    prompts.get("deep_user_request_before", "")),
                "deep_user_request_after": self._phase_prompt_record(
                    prompts.get("deep_user_request_after", "")),
                "fast_user_request": self._phase_prompt_record(
                    prompts.get("fast_user_request", "")),
                "finish_investigation_structure": self._phase_prompt_record(
                    prompts.get("finish_investigation_structure", "")),
                "finish_investigation_guidance": self._phase_prompt_record(
                    prompts.get("finish_investigation_guidance", "")),
            },
        }
        self._phase_runtime = rt
        self._phase_set_system_prompt("investigation")
        self._phase_execution_context(phase="investigation")
        self._phase_snapshot("initial", "init", reason="initial_investigation_state")

    def _phase_finalize_protocol(self, *, final_verdict: Optional[dict],
                                 model_turn_count: int) -> dict:
        rt = self._phase_runtime
        if rt is None:
            return {}
        rt["model_turn_count"] = int(model_turn_count)
        self._phase_execution_context(
            phase=rt.get("phase", "investigation"),
            review_pending=None,
            forced_closure=bool(
                (final_verdict or {}).get("verdict_validation_failed")
                or (final_verdict or {}).get("verdict_status")
                == "no_parseable_conclusion"))
        tracker = rt["tracker"]
        snap = tracker.snapshot(
            budget_exhausted=bool(rt.get("budget_exhausted")),
            termination_reason=rt.get("termination_reason"),
            turn=int(model_turn_count), include_history=False)
        phase_turns = {
            "investigation": 0,
            "verdict": 0,
        }
        context_counts: Dict[str, int] = {}
        for rec in rt["turn_records"]:
            ph = rec.get("phase")
            if ph in phase_turns:
                phase_turns[ph] += 1
            context = str(rec.get("context") or "unknown")
            context_counts[context] = context_counts.get(context, 0) + 1
        finish_count = len(rt["finish_events"])
        review_verdict_turns = context_counts.get("review_verdict", 0)
        review_investigation_turns = context_counts.get("review_investigation", 0)
        forced_turns = context_counts.get("forced_conclusion", 0)
        extra_validation_turns = sum(
            1 for rec in rt["turn_records"]
            if isinstance(rec, dict)
            and rec.get("verdict_validation_extra_turn"))
        ordinary_model_turns = max(
            0, int(model_turn_count) - extra_validation_turns)
        protocol = {
            "schema": "deep_separated_phases/1",
            "enabled": True,
            "flag": DEEP_SEPARATED_PHASES_ENV,
            "request_mode": self._request_mode,
            "halting_policy": HALTING_POLICY,
            "turn_budget": {
                "original": MAX_MODEL_TURNS,
                "adjusted": self._phase_turn_budget,
                "delta": self._phase_turn_budget - MAX_MODEL_TURNS,
                "reason": ("为新增 finish_investigation 动作、正式裁决提交及 "
                           "LAST CHECK 返回调查/复核预留模型轮次；单次生成预算 "
                           "和专家调用预算不变"),
                "max_new_tokens": getattr(self._mllm, "_max_new_tokens", None),
                "expert_calls_limit": MAX_EXPERT_CALLS,
            },
            "turn_counts": {
                "total_recorded_loop_turns": len(rt["turn_records"]),
                "by_phase": phase_turns,
                "by_context": context_counts,
                "investigation_turns": phase_turns["investigation"],
                "formal_verdict_turns": phase_turns["verdict"],
                "review_turns": (review_verdict_turns
                                 + review_investigation_turns),
                "review_verdict_turns": review_verdict_turns,
                "review_investigation_turns": review_investigation_turns,
                "formal_verdict_context_turns": context_counts.get(
                    "formal_verdict", 0),
                "forced_conclusion_turns": forced_turns,
                "extra_final_validation_turns": extra_validation_turns,
                "ordinary_model_turns": ordinary_model_turns,
                "model_turn_count_final": int(model_turn_count),
            },
            "verdict_validation_accounting": copy.deepcopy(
                (final_verdict or {}).get("turn_accounting") or {}),
            "finish_investigation_count": finish_count,
            "finish_investigation_reasons": list(rt["finish_events"]),
            "early_verdict_protocol_violations": rt["early_verdict_violations"],
            "verdict_phase_call_refusals": rt["verdict_phase_call_refusals"],
            "verdict_phase_finish_refusals": rt["verdict_phase_finish_refusals"],
            "investigation_stage_calls": rt["investigation_stage_calls"],
            "investigation_stage_first_calls": rt["investigation_stage_first_calls"],
            "investigation_stage_autonomous_retests": rt[
                "investigation_stage_autonomous_retests"],
            "post_last_check_retests": rt["post_last_check_retests"],
            "pure_verdict_rewrites": rt["pure_verdict_rewrites"],
            "formal_verdict_count": rt["formal_verdict_count"],
            "last_check_returns_to_investigation": rt[
                "last_check_returns_to_investigation"],
            "last_check_rewrite_only": rt["last_check_rewrite_only"],
            "retest_permission_refusals": rt["retest_permission_refusals"],
            "forced_conclusion_count": rt["forced_conclusion_count"],
            "turn_records": copy.deepcopy(rt["turn_records"]),
            "phase_transitions": copy.deepcopy(rt["events"]),
            "review_returns": copy.deepcopy(rt["review_returns"]),
            "prompt_artifacts": copy.deepcopy(rt["prompt_artifacts"]),
            "prompt_messages": copy.deepcopy(rt["prompt_messages"]),
            "snapshots": copy.deepcopy(rt["snapshots"]),
            "final_state_summary": {
                "phase": rt.get("phase"),
                "global_investigation": snap["global_investigation"],
                "local_investigation": snap["local_investigation"],
                "execution_context": copy.deepcopy(snap.get("execution_context")),
            },
        }
        return protocol

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def run(
        self,
        image_path: str,
        ground_truth: Optional[str] = None,
    ) -> dict:
        """
        Execute the full forensic analysis pipeline on a single image.

        Args:
            image_path: Absolute path to the image file.
            ground_truth: Optional label ("Real" or "Fake") for SFT metadata.

        Returns:
            Session result dict with keys:
              - session_id, image_path, ground_truth
              - final_verdict, total_steps, halting_reason
              - evidence_chain, conversation
              - sft_data_path
        """
        # 0. Reset MLLM state for new session
        self._mllm.reset()
        run_started = time.perf_counter()

        # 1. Load image
        img = ImageUtils.load_image(image_path)
        h, w = ImageUtils.get_dimensions(img)

        # 2. Initialise SFT session
        self._logger.init_sft_session(
            image_path=image_path,
            ground_truth=ground_truth,
            image_size=(h, w),
            mock_mode=getattr(self._mllm, "mode", ""),
            request_mode=self._request_mode,
        )

        # 3. Build initial conversation (system prompt guides SOP behaviour)
        conversation: List[Dict[str, str]] = []

        # 4. Main loop — observable counters (plan.md §4.8 G1)
        model_turn_count = 0
        expert_call_count = 0
        suppressed_duplicate_count = 0
        skipped_duplicate_calls = 0
        # 阶段 4.4：工具缺席与执行失败都要在 trace 里看得见，且分别计数。
        unavailable_tool_calls: List[str] = []
        failed_tool_calls: List[str] = []
        evidence_check: dict = {"status": "not_run", "findings": []}
        skipped_sources: List[str] = []
        measured_sources: Dict[str, str] = {}     # source_name → evidence_id
        seen_evidence_ids: set = set()
        evidence_chain: List[dict] = []
        final_verdict: Optional[dict] = None
        halting_reason: str = ""
        called_experts: set = set()
        policy_decision = None
        turns_without_new_evidence = 0
        # §4.17 R5 (v3): loop guards measured on actions, and the advisory
        # note the reference is allowed to send exactly once.
        previous_action = None
        repeated_action_turns = 0
        invalid_action_turns = 0
        format_failure_turns = 0
        advisory_sent = False
        # §4.17 R9: turns refused for carrying more than one action.
        protocol_violations = 0
        # Experts that were served but whose execution failed (not the same as
        # an expert that was never tried).  Kept separately so the state note
        # and the review counters can distinguish "still callable" from
        # "attempted and failed".
        failed_sources: set = set()
        # Closing-gap corrections; each substantive issue is fed back once per evidence state.
        preclose_checks: List[dict] = []
        # Fixed fast-mode Real review: a low whole-image score cannot answer
        # the local question.  At most one review per session; the model
        # decides whether to call a local expert or reaffirm Real.  The review
        # is independent of FIRST LOOK / LAST CHECK.
        real_guard_checks: List[dict] = []
        fast_real_review_sent = False
        fast_real_review_pending: Optional[dict] = None
        # All findings in this list come from the same closing candidate.
        # Legacy audit fields retain their own entries for existing readers.
        last_check_checks: List[dict] = []
        closing_consistency_checks: List[dict] = []
        # LAST CHECK may now run on every legal verdict, but the same
        # substantive issue is fed back only once for the same evidence state.
        last_check_seen_issues: set = set()
        last_check_unresolved: List[dict] = []
        # Final label consistency is independent of LAST CHECK and of its
        # feedback dedup set.  A conflict is fed back once while budget
        # remains; a remaining conflict is recorded, never silently changed.
        verdict_validation_checks: List[dict] = []
        verdict_validation_original_output: Optional[str] = None
        verdict_validation_original_verdict: Optional[str] = None
        verdict_validation_original_local: Optional[str] = None
        verdict_validation_feedback: Optional[str] = None
        verdict_validation_pending = False
        status_rewrite_pending = False
        verdict_validation_corrected = False
        verdict_validation_failed = False
        # §14.154 budget accounting and one-shot extra final-only correction.
        verdict_validation_trigger_reason: Optional[str] = None
        verdict_validation_extra_trigger_reason: Optional[str] = None
        verdict_validation_extra_turn_count = 0
        verdict_validation_merged_other_feedback: Optional[str] = None
        verdict_validation_merged_review_types: List[str] = []
        # §14.136 unified deep review permission + read-only audit.
        review_permission_pending: Optional[dict] = None
        review_protocol_rounds: List[dict] = []
        review_permission_refusals: List[dict] = []
        audit_verdict_rounds: List[dict] = []
        current_audit_verdict_round: Optional[dict] = None
        final_output = ""
        model_candidate: dict = {}
        # Candidate IDs are stable across local-expert returns in one session.
        candidate_history: List[dict] = []
        # Evidence-return hints: candidates that appeared or changed after a
        # LAST CHECK retest.  These are attached to the local evidence, not
        # added to `last_check_checks`.
        candidate_followup_hints: List[dict] = []
        # One TruFor-evidence follow-up hint per session.  It is independent
        # of FIRST LOOK / LAST CHECK and only surfaces another served local
        # tool; the model decides whether to call it.
        local_followup_hint_sent = False
        local_followup_hints: List[dict] = []
        fast_local_evidence_hints: List[dict] = []
        deep_local_evidence_hints: List[dict] = []
        untried_experts: List[str] = []
        failed_experts: List[str] = []
        abstention_cited_untried_expert: List[str] = []
        # Evidence-coverage corrections; each substantive issue is fed back once per evidence state, with both sides kept.
        coverage_check_sent = False
        coverage_original_output: Optional[str] = None
        coverage_feedback: Optional[str] = None
        coverage_original_issues: List[dict] = []
        coverage_corrected_output: Optional[str] = None
        coverage_check: Optional[dict] = None
        # One certainty-field correction per session, with both sides kept.
        certainty_check_sent = False
        certainty_original_output: Optional[str] = None
        certainty_feedback: Optional[str] = None
        certainty_original_issues: List[str] = []
        certainty_check: Optional[dict] = None
        # Deep local-evidence explanation: after every TruFor/PIM return the
        # prompt asks the next assistant turn for one or two natural sentences
        # about location, visible content, and local effect.  The controller
        # only audits broad coverage; it never rejects an action or sends a
        # correction for a missing heading/field.  Fast mode does not use it.
        pending_local_explanation: Optional[dict] = None
        local_explanation_checks: List[dict] = []

        # §14.145 independent investigation state (capability-registry driven;
        # internal maintenance and audit only by default; §14.146 phase mode
        # additionally feeds the objective state into prompts and snapshots).
        investigation_tracker = InvestigationTracker(
            self._capabilities, self._expert_by_call)
        current_phase = "investigation"
        turn_budget = (self._phase_turn_budget if self._deep_phased
                       else MAX_MODEL_TURNS)
        self._phase_runtime = None
        if self._deep_phased:
            self._phase_init_runtime(
                investigation_tracker,
                evidence_chain=evidence_chain,
                measured_sources=measured_sources,
                failed_sources=failed_sources,
                conversation=conversation)
            # Keep the first user turn empty so the real client attaches the
            # original image exactly as in the baseline (build_messages only
            # attaches it for an empty history).
            self._phase_runtime["prompt_messages"] = [
                rec for rec in self._phase_runtime["prompt_messages"]
                if rec.get("kind") != "initial_state_note"]
            # Initial state is recorded in snapshots/prompt_artifacts; do not
            # inject a user turn before the image-bearing first turn.

        # Outer safety net: the halting budget fires first; the +1 allows the
        # forced-conclusion turn that budget halting triggers.
        while model_turn_count < turn_budget + 1:
            # 4a. Get MLLM response.  Deep review permission is decided once
            # from all findings of the preceding verdict; fast mode preserves
            # its previous protocol selection exactly.
            active_review_permission = review_permission_pending
            if verdict_validation_pending:
                turn_protocol_mode = "final"
            elif (active_review_permission is not None
                  and self._request_mode == "deep"):
                turn_protocol_mode = active_review_permission.get(
                    "protocol_mode", "final")
            elif status_rewrite_pending:
                turn_protocol_mode = "final"
            else:
                turn_protocol_mode = "normal"
            phase_turn_meta = None
            if self._phase_active():
                rt = self._phase_runtime
                rt["model_turn_count"] = model_turn_count
                rt["expert_call_count"] = expert_call_count
                rt["phase"] = current_phase
                phase_at_turn_start = current_phase
                if phase_at_turn_start == "investigation":
                    turn_protocol_mode = "investigation"
                else:
                    turn_protocol_mode = "final"
                self._phase_set_system_prompt(phase_at_turn_start)
                if active_review_permission is not None:
                    turn_context_label = (
                        "review_investigation"
                        if phase_at_turn_start == "investigation"
                        else "review_verdict")
                elif verdict_validation_pending or status_rewrite_pending:
                    turn_context_label = "review_verdict"
                elif phase_at_turn_start == "investigation":
                    turn_context_label = "investigation"
                else:
                    turn_context_label = "formal_verdict"
                phase_turn_meta = {
                    "turn": model_turn_count + 1,
                    "phase": phase_at_turn_start,
                    "protocol_mode": turn_protocol_mode,
                    "context": turn_context_label,
                    "active_review": active_review_permission is not None,
                    "verdict_validation_pending": bool(
                        verdict_validation_pending),
                    "status_rewrite_pending": bool(status_rewrite_pending),
                    "action_type": "pending",
                    "tool": None,
                    "finish": False,
                    "verdict": None,
                }
            raw_output = self._generate_model(
                image_path, conversation, protocol_mode=turn_protocol_mode)
            status_rewrite_pending = False
            model_turn_count += 1
            if self._phase_active():
                rt = self._phase_runtime
                rt["model_turn_count"] = model_turn_count
                rt["expert_call_count"] = expert_call_count
                rt["phase"] = current_phase
                rt["turn_records"].append(phase_turn_meta)

            # Log the assistant turn
            self._logger.add_conversation_turn("gpt", raw_output)
            conversation.append({"from": "gpt", "value": raw_output})
            evidence_before_turn = len(evidence_chain)

            # 4b. A verdict tag is a *candidate*: v2 weighs it against the
            # posterior, v1 halts on it immediately (kept for replay).
            candidate_verdict = Parser.parse_verdict(raw_output)
            if candidate_verdict and "verdict" in candidate_verdict and HALTING_POLICY == "v1":
                # §4.17 R4: even the v1 shortcut is annotated by the ledger.
                # v1 is frozen for replay, so the check does not correct here
                # (a correction turn would change the protocol it records);
                # a v1 session that fabricates is marked failed and the
                # conversion gate refuses it.
                v1_ledger = EvidenceLedger.from_session(
                    evidence_chain, skipped_sources=skipped_sources,
                    served=list(self._experts),
                    system_texts=self._system_texts(conversation),
                    tool_names=self._call_by_source,
                    strict_local_aliases=(self._request_mode == "fast"),
                )
                v1_findings = v1_ledger.findings(raw_output)
                v1_defects = [f for f in v1_findings
                              if f.get("severity", "defect") == "defect"]
                candidate_verdict["evidence_check"] = {
                    "status": "pass" if not v1_defects else "failed",
                    "findings": v1_defects,
                    "candidates": [f for f in v1_findings if f not in v1_defects],
                    "entry": "v1_candidate",
                    "note": "v1 协议冻结：只标注不纠正",
                    "caveat": "未命中不等于已证明忠实：检查只覆盖已定义的模式",
                }
                candidate_verdict.setdefault("verdict_status", "model_concluded")
                candidate_verdict["conclusion"] = {
                    "source": "v1_candidate",
                    "calls": [name for name, _ in Parser.executable_calls(raw_output, self._known_parser_tools)],
                    "calls_executed": False,
                    "verdict_parse": "ok",
                }
                final_verdict = candidate_verdict
                halting_reason = HaltingChecker.VERDICT_OUTPUT
                break

            # 4c. Extract expert calls — one action per turn (§4.17 R9).
            # A turn that mixes a call with a conclusion, or asks for two
            # tools at once, is answered with a protocol correction and
            # **nothing is executed**: the executor never picks a half for
            # the model, and the trace records that the turn was refused.
            action = Parser.protocol_action(raw_output, self._known_parser_tools)
            # Fixed fast-mode Real review response.  The review asks for one
            # action: a legal local call, or a verdict (including a reaffirmed
            # Real).  Anything else is "no legal action": adopt the Real that
            # triggered the review, rather than spending another correction
            # turn.  This is the only review per session.
            if fast_real_review_pending is not None:
                pending = fast_real_review_pending
                fast_real_review_pending = None
                if self._fast_review_action_legal(
                        action, candidate_verdict,
                        measured_sources, failed_sources):
                    label = (candidate_verdict or {}).get("verdict")
                    if action["calls"]:
                        pending["check"]["review_action"] = "call"
                    else:
                        pending["check"]["review_action"] = "verdict"
                        pending["check"]["after_check"] = (
                            "model_reaffirmed_real" if label == "Real"
                            else f"model_concluded_{str(label).lower()}")
                else:
                    if action["violation"]:
                        protocol_violations += 1
                    pending["check"]["review_action"] = (
                        "multiple_actions" if action["violation"]
                        else "no_legal_action")
                    pending["check"]["after_check"] = (
                        "no_legal_action_pre_review_real")
                    pending["check"]["fallback"] = "pre_review_real"
                    raw_output = pending["raw_output"]
                    candidate_verdict = pending["candidate_verdict"]
                    action = {"calls": [], "verdict": True, "violation": None}
            if action["violation"]:
                protocol_violations += 1
                if self._phase_active():
                    protocol = (
                        "[System: 协议要求每轮只有一个动作 —— 要么一次工具调用"
                        "（一个 <call_x> 标签），要么一个调查结束动作（一个 "
                        "<finish_investigation> 标签），要么（仅正式裁决阶段）"
                        "一次 <verdict>。本轮同时出现了多个动作，因此都未执行。"
                        "请重新输出：只保留你要做的那个动作。]"
                    )
                else:
                    protocol = (
                        "[System: 协议要求每轮只有一个动作 —— 要么一次工具调用"
                        "（一个 <call_x> 标签），要么一次结案（一个 <verdict> 标签）。"
                        "本轮同时出现了多个动作，因此都未执行。"
                        "请重新输出：只保留你要做的那个动作。]"
                    )
                self._logger.add_system_message(protocol)
                conversation.append({"from": "user", "value": protocol})
                calls, candidate_verdict = [], None
            else:
                calls = action["calls"]
            phase_action_finish = bool(
                self._phase_active()
                and not action.get("violation")
                and action.get("finish")
                and not candidate_verdict
                and not calls)

            # Record the model's response to a deep review-permission turn
            # before any controller refusal/execution changes the action.
            if (active_review_permission is not None
                    and self._request_mode == "deep"):
                audit_round = active_review_permission.get("audit_round")
                if isinstance(audit_round, dict):
                    attempt = {
                        "turn": model_turn_count,
                        "protocol_mode": turn_protocol_mode,
                        "raw_output": raw_output,
                        "action_kind": (
                            "call" if calls else
                            "verdict" if candidate_verdict else
                            "finish_investigation" if phase_action_finish else
                            "protocol_violation" if action.get("violation")
                            else "no_action"),
                        "calls": [
                            {"tool": name, "bbox": bbox}
                            for name, bbox in (calls or [])],
                        "violation": action.get("violation"),
                        "verdict": (candidate_verdict or {}).get("verdict"),
                        "local_manipulation": (candidate_verdict or {}).get(
                            "local_manipulation"),
                        "suspicious_regions": (candidate_verdict or {}).get(
                            "suspicious_regions") or [],
                        "primary_evidence": (candidate_verdict or {}).get(
                            "primary_evidence") or [],
                        "report": (candidate_verdict or {}).get("report"),
                        "synthesis": (candidate_verdict or {}).get("synthesis"),
                        "reasoning": Parser.parse_reasoning(raw_output) or "",
                        "planning": Parser.parse_planning(raw_output) or "",
                        "refused": False,
                    }
                    audit_round.setdefault("model_attempts", []).append(attempt)
                    audit_round["model_response_turn"] = model_turn_count
                    audit_round["model_protocol_mode"] = turn_protocol_mode
                    audit_round["model_output"] = raw_output
                    audit_round["model_action"] = attempt["action_kind"]
                    audit_round["model_verdict"] = attempt["verdict"]
                    audit_round["model_local_manipulation"] = attempt[
                        "local_manipulation"]
                    audit_round["model_report"] = attempt["report"]
                    audit_round["model_synthesis"] = attempt["synthesis"]
                    audit_round["model_reasoning"] = attempt["reasoning"]
                    audit_round["model_planning"] = attempt["planning"]
                    audit_round["model_suspicious_regions"] = attempt[
                        "suspicious_regions"]
                    audit_round["model_calls_requested"] = attempt["calls"]

            # §14.146 phase legality: investigation turns accept one expert
            # call or finish_investigation (never a formal verdict); formal
            # verdict turns accept one verdict only (never calls/finish).
            phase_violation_handled = False
            if self._phase_active():
                rt = self._phase_runtime
                rt["model_turn_count"] = model_turn_count
                rt["expert_call_count"] = expert_call_count
                rt["phase"] = current_phase
                if phase_turn_meta is not None:
                    if calls:
                        phase_turn_meta["action_type"] = "expert_call"
                        phase_turn_meta["tool"] = calls[0][0] if calls else None
                    elif candidate_verdict:
                        phase_turn_meta["verdict"] = candidate_verdict.get(
                            "verdict")
                    elif phase_action_finish:
                        phase_turn_meta["finish"] = True
                if current_phase == "investigation":
                    if phase_action_finish:
                        finish_text = str(action.get("finish_text") or "").strip()
                        if phase_turn_meta is not None:
                            phase_turn_meta["action_type"] = "finish_investigation"
                        finish_record = {
                            "turn": model_turn_count,
                            "reason": finish_text,
                            "phase_before": "investigation",
                            "phase_after": "verdict",
                            "global_status": rt["tracker"].status("global"),
                            "local_status": rt["tracker"].status("local"),
                            "evidence_count": len(evidence_chain),
                            "evidence_ids": [
                                token.get("evidence_id")
                                for token in evidence_chain
                                if token.get("evidence_id")],
                            "measured_tools": {
                                "global": list(rt["tracker"].snapshot(
                                    include_history=False)[
                                        "global_investigation"]["measured_tools"]),
                                "local": list(rt["tracker"].snapshot(
                                    include_history=False)[
                                        "local_investigation"]["measured_tools"]),
                            },
                            "had_pending_review": bool(
                                active_review_permission is not None),
                        }
                        rt["finish_events"].append(finish_record)
                        rt["finish_count"] += 1
                        self._phase_snapshot(
                            "finish_investigation", "finish_investigation",
                            reason=finish_text,
                            phase="investigation",
                            review_pending=active_review_permission,
                            extra={
                                "finish_reason": finish_text,
                                "phase_before": "investigation",
                                "phase_after": "verdict",
                            })
                        if active_review_permission is not None:
                            audit_round = active_review_permission.get(
                                "audit_round")
                            if isinstance(audit_round, dict):
                                audit_round["model_action"] = "rewrite_verdict"
                                audit_round["resolved_turn"] = model_turn_count
                                audit_round["model_finish_reason"] = finish_text
                            review_permission_pending = None
                        current_phase = "verdict"
                        rt["phase"] = "verdict"
                        rt["in_post_last_check_investigation"] = False
                        self._phase_set_system_prompt("verdict")
                        self._phase_event(
                            "finish_investigation",
                            finish_reason=finish_text,
                            phase_before="investigation",
                            phase_after="verdict",
                            model_turn=model_turn_count)
                        msg = self._phase_switch_formal_message()
                        self._phase_add_prompt_message(
                            "phase_switch_to_formal", msg)
                        self._logger.add_system_message(msg)
                        conversation.append({"from": "user", "value": msg})
                        self._phase_snapshot(
                            "finish_investigation_phase_switch",
                            "phase_switch",
                            reason=finish_text,
                            phase="verdict",
                            extra={"phase_before": "investigation",
                                   "phase_after": "verdict"})
                        previous_action = None
                        continue
                    if candidate_verdict or action.get("verdict"):
                        # A formal verdict is not a legal investigation action.
                        rt["early_verdict_violations"] += 1
                        protocol_violations += 1
                        if phase_turn_meta is not None:
                            phase_turn_meta["action_type"] = "early_verdict_refused"
                        msg = (
                            "[System: 当前仍是调查阶段，不能提交正式 <verdict> "
                            "或最终标签；本轮裁决未采纳，也未触发 LAST CHECK。"
                            "请先完成调查：只输出一个 <call_x> 调用剩余专家，"
                            "或输出 <finish_investigation> 说明现有证据已足够并"
                            "进入正式裁决阶段。]"
                        )
                        self._phase_add_prompt_message(
                            "early_verdict_refusal", msg)
                        self._logger.add_system_message(msg)
                        conversation.append({"from": "user", "value": msg})
                        self._phase_snapshot(
                            "phase_violation", "early_verdict_refused",
                            reason="formal_verdict_not_allowed_in_investigation",
                            review_pending=active_review_permission,
                            extra={
                                "raw_verdict": (
                                    candidate_verdict or {}).get("verdict"),
                                "raw_local_manipulation": (
                                    candidate_verdict or {}).get(
                                        "local_manipulation"),
                            })
                        candidate_verdict = None
                        action["verdict"] = False
                        calls = []
                        phase_violation_handled = True
                    elif (calls and active_review_permission is not None
                          and active_review_permission.get("protocol_mode")
                          == "normal"):
                        allowed = [
                            str(tool) for tool in (
                                active_review_permission.get("allowed_tools")
                                or [])]
                        bad = [name for name, _bbox in calls
                               if allowed and name not in allowed]
                        if bad:
                            rt["retest_permission_refusals"] += 1
                            protocol_violations += 1
                            if phase_turn_meta is not None:
                                phase_turn_meta["action_type"] = (
                                    "retest_permission_refused")
                            allowed_text = "、".join(
                                f"`{tool}`" for tool in allowed)
                            msg = (
                                "[System: LAST CHECK 复核返回调查阶段后，本轮只允许"
                                "调用复核权限内的工具"
                                + (f"（{allowed_text}）" if allowed_text else "")
                                + " 或输出 <finish_investigation>；本轮请求的"
                                f" {', '.join(bad)} 不在允许补测范围内，未执行。"
                                "请重新选择。]"
                            )
                            self._phase_add_prompt_message(
                                "retest_permission_refusal", msg)
                            self._logger.add_system_message(msg)
                            conversation.append({"from": "user", "value": msg})
                            self._phase_snapshot(
                                "phase_violation",
                                "retest_permission_refused",
                                tool=bad[0] if bad else None,
                                reason="tool_not_in_last_check_retest_permission",
                                review_pending=active_review_permission,
                                extra={"requested_tools": [
                                    name for name, _bbox in calls],
                                    "allowed_tools": allowed})
                            calls = []
                            phase_violation_handled = True
                else:  # current_phase == "verdict"
                    if calls:
                        rt["verdict_phase_call_refusals"] += 1
                        protocol_violations += 1
                        requested = [name for name, _bbox in calls]
                        if phase_turn_meta is not None:
                            phase_turn_meta["action_type"] = (
                                "verdict_phase_call_refused")
                            phase_turn_meta["tool"] = (requested[0]
                                                       if requested else None)
                        msg = (
                            "[System: 当前是正式裁决阶段，只允许输出一个 "
                            "<verdict>；本轮专家调用未执行。请依据已有证据直接"
                            "提交或重写正式裁决，不要输出 <call_x>。]"
                        )
                        self._phase_add_prompt_message(
                            "verdict_phase_call_refusal", msg)
                        self._logger.add_system_message(msg)
                        conversation.append({"from": "user", "value": msg})
                        self._phase_snapshot(
                            "phase_violation", "verdict_phase_call_refused",
                            tool=requested[0] if requested else None,
                            reason="call_not_allowed_in_formal_verdict_phase",
                            review_pending=active_review_permission,
                            extra={"requested_tools": requested})
                        calls = []
                        phase_violation_handled = True
                    elif phase_action_finish:
                        rt["verdict_phase_finish_refusals"] += 1
                        protocol_violations += 1
                        if phase_turn_meta is not None:
                            phase_turn_meta["action_type"] = (
                                "verdict_phase_finish_refused")
                        msg = (
                            "[System: 当前已是正式裁决阶段，不能重复输出 "
                            "<finish_investigation>；请直接依据已有证据输出一个 "
                            "<verdict>。]"
                        )
                        self._phase_add_prompt_message(
                            "verdict_phase_finish_refusal", msg)
                        self._logger.add_system_message(msg)
                        conversation.append({"from": "user", "value": msg})
                        self._phase_snapshot(
                            "phase_violation", "verdict_phase_finish_refused",
                            reason="finish_not_allowed_in_formal_verdict_phase",
                            review_pending=active_review_permission)
                        phase_violation_handled = True

            # A final-consistency correction or a final-permission review
            # accepts a rewritten verdict only.  Refuse a tool call before the
            # executor runs, so neither path can trigger an extra expert call.
            review_final_permission = bool(
                active_review_permission is not None
                and self._request_mode == "deep"
                and active_review_permission.get("protocol_mode") == "final")
            if ((verdict_validation_pending and calls)
                    or (review_final_permission and calls)):
                reason = (
                    "validation_correction_accepts_verdict_only"
                    if verdict_validation_pending
                    else "review_final_permission_accepts_verdict_only")
                if verdict_validation_pending:
                    verdict_validation_checks.append({
                        "turn": model_turn_count,
                        "status": "tool_call_refused",
                        "candidate_verdict": (candidate_verdict or {}).get(
                            "verdict"),
                        "candidate_local": (candidate_verdict or {}).get(
                            "local_manipulation"),
                        "reason": reason,
                    })
                if review_final_permission:
                    audit_round = active_review_permission.get("audit_round")
                    if isinstance(audit_round, dict):
                        refusal = {
                            "turn": model_turn_count,
                            "protocol_mode": turn_protocol_mode,
                            "reason": reason,
                            "calls_requested": [
                                {"tool": name, "bbox": bbox}
                                for name, bbox in calls],
                            "raw_output": raw_output,
                        }
                        review_permission_refusals.append(refusal)
                        audit_round.setdefault(
                            "refused_attempts", []).append(refusal)
                        if audit_round.get("model_attempts"):
                            audit_round["model_attempts"][-1]["refused"] = True
                            audit_round["model_attempts"][-1][
                                "refused_reason"] = reason
                        audit_round["model_action"] = (
                            "call_refused_final_permission")
                if verdict_validation_pending:
                    note = (
                        "[System: 最终裁决一致性校验轮只接受结案标签，不接受新的"
                        "专家调用；本轮工具调用未执行。请基于已有证据重写 "
                        "<reasoning>、report 和 <verdict>，不要输出 "
                        "<call_x>。控制器不修改你的标签。]"
                    )
                else:
                    note = (
                        "[System: 本轮复核只允许重写裁决，不接受新的专家调用；"
                        "本轮工具调用未执行。请先修正复核意见指出的全部问题，"
                        "只输出简短的 <reasoning> 和完整 <verdict>，不要输出 "
                        "<call_x>。控制器不修改你的标签。]"
                    )
                self._logger.add_system_message(note)
                conversation.append({"from": "user", "value": note})
                previous_action = None
                continue

            # Audit the natural-language explanation after a local return.
            # This deliberately does NOT gate the action: no fixed heading or
            # field is required, and a missing flag never triggers a rewrite.
            # The prompt asks for one or two sentences; the trace records
            # whether broad location/visible/effect/reliability cues were seen.
            if (pending_local_explanation is not None
                    and HALTING_POLICY == "v3"
                    and self._request_mode == "deep"
                    and os.environ.get("FORENSIC_DEEP_LOCAL_REVIEW", "1") != "0"):
                pending = pending_local_explanation
                components = local_explanation_components(
                    raw_output, need_trufor=bool(pending.get("need_trufor")))
                observed = local_explanation_observed(
                    raw_output, need_trufor=bool(pending.get("need_trufor")))
                pending["observed_components"] = components
                pending["status"] = "observed" if observed else "not_detected"
                pending["correction_sent"] = False
                pending["audited_output"] = raw_output[-3000:]
                local_explanation_checks.append(pending)
                pending_local_explanation = None

            turn_calls_executed = True
            turn_signature_parts: list = []

            if calls:
                # 4d. Execute each expert call
                turn_calls_executed = True   # did every call in this turn run?
                last_evidence_source = None
                if (active_review_permission is not None
                        and self._request_mode == "deep"):
                    audit_round = active_review_permission.get("audit_round")
                    if isinstance(audit_round, dict):
                        audit_round["model_action"] = "retest"
                        audit_round["called_tools"] = [
                            name for name, _ in calls]
                        audit_round["resolved_turn"] = model_turn_count
                    review_permission_pending = None
                for expert_name, rel_bbox in calls:
                    if self._phase_active():
                        rt = self._phase_runtime
                        rt["model_turn_count"] = model_turn_count
                        rt["expert_call_count"] = expert_call_count
                        rt["phase"] = current_phase
                        self._phase_snapshot(
                            "expert_call_before", "expert_call",
                            tool=expert_name,
                            review_pending=(review_permission_pending
                                            if review_permission_pending is not None
                                            else active_review_permission),
                            extra={"requested_bbox": rel_bbox,
                                   "phase_at_call": current_phase,
                                   "expert_source": self._expert_by_call.get(
                                       expert_name, "")})
                    # Convert normalized [0,1000] → absolute pixel coordinates,
                    # keeping both spaces in the trace (plan.md §4.8 G1).
                    # §4.17 R9: a call without a bbox is legal — every expert
                    # measures the whole image, and the region was only ever a
                    # diagnostic note.  Nothing is invented here: the trace
                    # records that no region was requested.
                    if rel_bbox is None:
                        transform = {"region_pixels": [0, 0, h, w],
                                     "region_normalized_1000": None}
                        abs_bbox = [0, 0, h, w]
                        patch = img
                    else:
                        transform = CoordinateTransformer.transform(rel_bbox, w, h)
                        abs_bbox = transform["region_pixels"]
                        patch = ImageUtils.crop_bbox(img, abs_bbox)

                    source_name = self._expert_by_call.get(expert_name, "")
                    expert = self._experts.get(source_name)
                    if expert is None:
                        # 工具缺席要如实呈现（阶段 4.4）。旧行为是静默 continue：
                        # 于是"会话没有这个工具"与"模型没调用它"在 trace 里长得一样，
                        # 而模型会一直重试同一个不存在的工具直到预算耗尽。
                        unavailable_tool_calls.append(expert_name)
                        turn_calls_executed = False
                        turn_signature_parts.append(("unavailable", expert_name))
                        available = ", ".join(sorted(self._expert_by_call)) or "（无）"
                        if self._phase_active() and current_phase == "investigation":
                            notice = (
                                f"[System: 本次会话不提供 {expert_name}。可用工具：{available}。"
                                "请从可用工具中选择仍能回答当前问题的工具；若确实没有"
                                "适用工具，可输出 <finish_investigation> 说明限制并结束调查。]"
                            )
                        else:
                            notice = (
                                f"[System: 本次会话不提供 {expert_name}。可用工具：{available}。"
                                "请从可用工具中选择仍能回答当前问题的工具；若确实没有适用"
                                "工具，再说明限制并结案。]"
                            )
                        self._logger.add_system_message(notice)
                        conversation.append({"from": "user", "value": notice})
                        if self._phase_active():
                            rt = self._phase_runtime
                            rt["model_turn_count"] = model_turn_count
                            rt["phase"] = current_phase
                            if phase_turn_meta is not None:
                                phase_turn_meta["call_outcome"] = "tool_not_served"
                            self._phase_snapshot(
                                "expert_call_after", "expert_call_not_executed",
                                tool=expert_name,
                                reason="tool_not_served",
                                extra={"phase_at_call": current_phase})
                        continue

                    # G7 entry 3 (measured in the acceptance run): every expert
                    # measures the whole image deterministically, so a second
                    # call to the same expert in one session *cannot* return
                    # anything new.  The model does it anyway — 48.6% of all
                    # executions in the 120-session batch were repeats — and
                    # running the expert first and deduplicating on evidence_id
                    # afterwards pays the GPU time and the call budget before
                    # noticing.  So the check moves in front of the measurement:
                    # an expensive call that cannot add information is not made,
                    # and it is not charged to the budget either (the budget
                    # buys measurements, not repetitions).
                    if source_name in measured_sources:
                        skipped_duplicate_calls += 1
                        turn_calls_executed = False
                        # A repeat request is an action that produced nothing;
                        # the loop guard must see it as one (the bbox differs,
                        # the measurement does not).
                        turn_signature_parts.append(("repeat", source_name))
                        if source_name not in skipped_sources:
                            skipped_sources.append(source_name)
                        if self._phase_active() and current_phase == "investigation":
                            notice = (
                                f"[System: 工具 `{self._tool_id(source_name)}` 已在本会话对整图测量过"
                                f"（{measured_sources[source_name]}），整图测量与区域无关，"
                                f"重复调用不会产生新的测量，已跳过执行。请转向尚未解决的"
                                f"问题；若现有证据已足够，可输出 <finish_investigation> 说明理由。]"
                            )
                        else:
                            notice = (
                                f"[System: 工具 `{self._tool_id(source_name)}` 已在本会话对整图测量过"
                                f"（{measured_sources[source_name]}），整图测量与区域无关，"
                                f"重复调用不会产生新的测量，已跳过执行。请转向尚未解决的"
                                f"问题；若现有证据已足够，再说明结案依据。]"
                            )
                        self._logger.add_conversation_turn("user", notice)
                        conversation.append({"from": "user", "value": notice})
                        if self._phase_active():
                            rt = self._phase_runtime
                            rt["model_turn_count"] = model_turn_count
                            rt["phase"] = current_phase
                            if phase_turn_meta is not None:
                                phase_turn_meta["call_outcome"] = "duplicate_skipped"
                            self._phase_snapshot(
                                "expert_call_after", "expert_call_not_executed",
                                tool=self._tool_id(source_name),
                                reason="duplicate_measurement",
                                extra={"existing_evidence_id":
                                       measured_sources[source_name]})
                        continue

                    expert_call_count += 1
                    turn_signature_parts.append(("call", source_name))
                    if self._phase_active():
                        rt = self._phase_runtime
                        rt["model_turn_count"] = model_turn_count
                        rt["expert_call_count"] = expert_call_count
                        rt["phase"] = current_phase
                        if phase_turn_meta is not None:
                            phase_turn_meta["tool"] = self._tool_id(source_name)
                        if current_phase == "investigation":
                            if rt.get("in_post_last_check_investigation"):
                                rt["post_last_check_retests"] += 1
                            else:
                                rt["investigation_stage_calls"] += 1
                                if not evidence_chain:
                                    rt["investigation_stage_first_calls"] += 1
                                else:
                                    rt["investigation_stage_autonomous_retests"] += 1

                    # G3-a: the measurement is taken on the whole image.  The
                    # reliability table is calibrated on full images (n=700),
                    # while a crop has a different metric distribution —
                    # measuring the crop and then reading the full-image table
                    # binned the evidence against the wrong population (noise
                    # crop median 1.262 vs 2.529 full).  The model's bbox keeps
                    # its role as the diagnostic and visualisation region.
                    try:
                        expert_result = expert.analyze(img)
                    except Exception as exc:                      # noqa: BLE001
                        # 加载失败、超时、NaN、缺权重——如实记录为 failed，
                        # 会话继续（提案：不得伪装成正常返回，也不该让整个会话崩掉）。
                        failure_kind = getattr(exc, "failure_kind", "execution_error")
                        failed_tool_calls.append(f"{source_name}: "
                                                 f"{type(exc).__name__}: {exc}")
                        failed_sources.add(source_name)
                        turn_calls_executed = False
                        turn_signature_parts.append(("failed", source_name))
                        evidence_chain.append({
                            "evidence_id": f"E-failed-{source_name}",
                            "source": source_name,
                            "call_id": self._tool_id(source_name),
                            "capability": self._capability_key(source_name),
                            "evidence_name": getattr(expert, "evidence_name", source_name),
                            "status": "failed",
                            "failure_kind": failure_kind,
                            "reason": f"{type(exc).__name__}: {exc}",
                            "measurement_scope": "global",
                            "model_delivered": "slim",
                        })
                        self._logger.add_evidence(evidence_chain[-1])
                        investigation_tracker.record_failure(
                            self._tool_id(source_name),
                            failure_kind=failure_kind,
                            reason=f"{type(exc).__name__}: {exc}",
                            expert=source_name,
                            turn=model_turn_count,
                        )
                        if self._phase_active() and current_phase == "investigation":
                            notice = (
                                f"[System: 工具 `{self._tool_id(source_name)}` 执行失败"
                                f"（{type(exc).__name__}）。"
                                "**这不是中性测量，也不是证据**：不要把它当作已获得的测量。"
                                "这是一项缺失的测量；请说明它限制了哪一问。"
                                "先检查其他仍可调用的工具能否回答同一问题或另一个问题；"
                                "若有这样的工具且预算允许，继续调用；若当前条件确实无法"
                                "继续调查，可输出 <finish_investigation> 说明该失败缺口和"
                                "无法继续的原因。]"
                            )
                        else:
                            notice = (
                                f"[System: 工具 `{self._tool_id(source_name)}` 执行失败"
                                f"（{type(exc).__name__}）。"
                                "**这不是中性测量，也不是证据**：不要把它当作已获得的测量。"
                                "这是一项缺失的测量；请说明它限制了哪一问。"
                                "先检查其他仍可调用的工具能否回答同一问题或另一个问题；"
                                "若有这样的工具且预算允许，先继续调查。只有当前条件确实无法"
                                "继续调查时，才在 Uncertain 中说明该失败缺口和无法继续的原因。]"
                            )
                        self._logger.add_system_message(notice)
                        conversation.append({"from": "user", "value": notice})
                        if self._phase_active():
                            rt = self._phase_runtime
                            rt["model_turn_count"] = model_turn_count
                            rt["expert_call_count"] = expert_call_count
                            rt["phase"] = current_phase
                            if phase_turn_meta is not None:
                                phase_turn_meta["call_outcome"] = "failed"
                            self._phase_snapshot(
                                "expert_call_after", "expert_call_failed",
                                tool=self._tool_id(source_name),
                                reason=f"execution_failure:{failure_kind}",
                                review_pending=review_permission_pending,
                                extra={"failure_kind": failure_kind,
                                       "expert_source": source_name,
                                       "phase_at_call": current_phase})
                        # The failure is a measurement gap, not a neutral
                        # result.  Restate both question statuses so the model
                        # sees what failed and what is still callable in one
                        # place — the same state note used after a success.
                        if self._phase_active():
                            self._phase_inject_state_note(
                                "state_note_after_failure",
                                conversation=conversation,
                                review_pending=review_permission_pending)
                        else:
                            state_note = self._state_note(
                                evidence_chain, list(self._experts), measured_sources,
                                tool_names=self._call_by_source,
                                registry=self._capabilities,
                                request_mode=self._request_mode)
                            self._logger.add_system_message(state_note)
                            conversation.append({"from": "user", "value": state_note})
                        continue

                    # G2 §4.9: attach empirical reliability / calibrated
                    # likelihood from the calibration table when available.
                    calibration = None
                    if self._reliability_table is not None:
                        calibration = self._reliability_table.lookup(
                            expert_result.source, expert_result.raw_metric,
                            condition=self._condition,
                        )

                    # Build Evidence Token
                    evidence_token = EvidenceTokenizer.tokenize(
                        expert_result, abs_bbox, (h, w),
                        region_normalized=transform["region_normalized_1000"],
                        measurement_scope="global",
                        region_area_ratio=(
                            (abs_bbox[2] - abs_bbox[0]) * (abs_bbox[3] - abs_bbox[1])
                            / float(h * w)
                        ) if h and w else None,
                        reliability=calibration["reliability"] if calibration else None,
                        calibrated_likelihood=calibration["calibrated_likelihood"] if calibration else None,
                        condition_metadata=calibration["condition_metadata"] if calibration else None,
                        semantics_aligned=calibration["semantics_aligned"] if calibration else None,
                        applicability=calibration["applicability"] if calibration else None,
                        applicability_conditions=calibration["applicability_conditions"] if calibration else None,
                        calibration=self._calibration_block(calibration),
                    )
                    evidence_token["call_id"] = self._tool_id(expert_result.source)
                    evidence_token["capability"] = self._capability_key(
                        expert_result.source)

                    # For an aligned PIM board, the "requested region" is the
                    # bbox on the PIM call itself.  A bbox supplied to an
                    # earlier TruFor call is not a request for this PIM
                    # measurement, so it is not reused as one: with no PIM
                    # bbox the board focuses on PIM's own high-response region
                    # and records `requested_region=None`.
                    requested_pixels = abs_bbox if rel_bbox is not None else None
                    requested_norm = (
                        transform.get("region_normalized_1000")
                        if rel_bbox is not None else None)

                    # G3-b: settle the token's direction before anything reads
                    # it — the calibrated likelihood is the authority, the
                    # expert's claim and its prose are brought into line.
                    # v3 的方向权威是分数语义登记表；v2 复算仍走校准表
                    # （replay 必须复现它产出的批次，方向不能换来源）。
                    EvidenceRectifier.rectify(
                        evidence_token, prefer_registry=not self._uses_reference)

                    # Deterministic semantic-consistency gate (plan.md §4.8 G1):
                    # for a rectified token this is now a verification that
                    # should pass; uncalibrated tokens still get the old guard.
                    EvidenceConsistencyChecker.enforce(evidence_token)

                    # Duplicate suppression (plan.md §4.8 G1): identical
                    # results must not enter the chain, the conversation or
                    # the halting statistics twice.
                    evidence_id = evidence_token["evidence_id"]
                    if evidence_id in seen_evidence_ids:
                        suppressed_duplicate_count += 1
                        # The call still has to be answered.  Swallowing it
                        # silently left the model's turn dangling in the
                        # session log and taught it that a call may be
                        # followed by a conclusion with nothing in between
                        # (29 samples in the 2026-10-11 review).
                        notice = (
                            f"[System: 本次调用返回的证据与已有的 {evidence_id} 完全"
                            f"相同，已按去重规则忽略，未产生新的测量。请转向尚未解决的"
                            f"问题，不要重复调用同一工具与同一区域；若现有证据已足够，"
                            f"再说明结案依据。]"
                        )
                        self._logger.add_conversation_turn("user", notice)
                        conversation.append({"from": "user", "value": notice})
                        continue
                    seen_evidence_ids.add(evidence_id)
                    called_experts.add(expert_result.source)
                    measured_sources[expert_result.source] = evidence_id
                    failed_sources.discard(expert_result.source)
                    if (preclose_checks
                            and preclose_checks[-1].get("after_check") == "awaiting"):
                        preclose_checks[-1]["after_check"] = "called"
                        preclose_checks[-1]["called_expert"] = expert_result.source
                    if (real_guard_checks
                            and real_guard_checks[-1].get("after_check") == "awaiting"):
                        real_guard_checks[-1]["after_check"] = "called"
                        real_guard_checks[-1]["called_tool"] = self._tool_id(
                            expert_result.source)
                    for check in last_check_checks:
                        if check.get("after_check") == "awaiting":
                            check["after_check"] = "called"
                            check["called_tool"] = self._tool_id(expert_result.source)
                    if (active_review_permission is not None
                            and self._request_mode == "deep"):
                        audit_round = active_review_permission.get("audit_round")
                        if isinstance(audit_round, dict):
                            audit_round.setdefault(
                                "executed_call_results", []).append({
                                    "turn": model_turn_count,
                                    "tool": self._tool_id(expert_result.source),
                                    "source": expert_result.source,
                                    "evidence_id": evidence_id,
                                })
                    turns_without_new_evidence = -1  # counted at the turn's end

                    # Persist the diagnostic region crop (G1) and the expert's
                    # visual artifacts (G2) when the current condition will
                    # actually show them. Paths are project-relative so traces
                    # stay portable; the message builder resolves them on load.
                    attach_images = self._evidence_injection in ("image", "text+image")
                    artifact_rels = []
                    if attach_images:
                        region_rel = self._save_artifact(patch, evidence_id, "region")
                        if region_rel:
                            evidence_token["diagnostic_region_image"] = region_rel
                            artifact_rels.append(region_rel)
                        try:
                            # Rendered from the same input the metric was
                            # measured on, so the picture and the number
                            # describe one thing (G3-a).
                            rendered = expert.render_artifacts(img)
                        except Exception:
                            rendered = {}
                        layout = getattr(expert, "last_artifact_layout", {}) or {}
                        artifact_layout = {}
                        for artifact_name, artifact_image in rendered.items():
                            rel = self._save_artifact(artifact_image, evidence_id, artifact_name)
                            if rel:
                                artifact_rels.append(rel)
                                if artifact_name in layout:
                                    artifact_layout[artifact_name] = {
                                        **dict(layout[artifact_name]),
                                        "path": rel,
                                    }
                        if artifact_layout:
                            # Full maps stay in the token for review overlays.
                            # The model may instead receive the same-region
                            # trio built below.
                            evidence_token["artifact_layout"] = artifact_layout
                        # A same-region trio (original / anomaly / confidence)
                        # makes the three delivered images share one content
                        # size.  It is rendered from the arrays of this
                        # measurement; no second TruFor call is made.
                        model_rels = []
                        try:
                            panels = {}
                            model_layout = {}
                            # New PIM presentation: one frame covering the
                            # requested region and PIM's actual response, with
                            # the prior TruFor anomaly/confidence maps aligned
                            # to it.  This is a view of two measurements
                            # already taken; it calls neither expert again.
                            if (os.environ.get("FORENSIC_EVIDENCE_PRESENTATION")
                                    == "aligned_pim"
                                    and expert_result.source == "pim_expert"):
                                trufor_expert = self._experts.get("trufor_expert")
                                # The expert object is reused across images in
                                # a batch; `_last` belongs to the previous
                                # image until it analyzes this one.  Never put
                                # maps from another image on PIM's board: only
                                # a TruFor token in THIS session is evidence.
                                trufor_in_session = any(
                                    token.get("source") == "trufor_expert"
                                    and token.get("status") != "failed"
                                    for token in evidence_chain)
                                trufor_maps = (
                                    trufor_expert.delivered_maps()
                                    if (trufor_in_session and callable(
                                        getattr(trufor_expert,
                                                "delivered_maps", None)))
                                    else {})
                                render_aligned = getattr(
                                    expert, "render_aligned_evidence", None)
                                if (callable(render_aligned)
                                        and trufor_maps.get("map") is not None):
                                    panels, model_layout = render_aligned(
                                        img, requested_pixels, requested_norm,
                                        trufor_maps.get("map"),
                                        trufor_maps.get("conf"))
                                    if panels:
                                        evidence_token["aligned_evidence"] = True
                            if not panels:
                                render_region = getattr(
                                    expert, "render_region_artifacts", None)
                                if callable(render_region):
                                    # Deep mode anchors the visual crop on the
                                    # expert's own high-response candidate, not
                                    # on a model-supplied bbox: a wrong pre-call
                                    # bbox made the model describe unrelated
                                    # content.  Fast mode keeps its historical
                                    # delivery (requested bbox when present) so
                                    # this integration does not change fast.
                                    if self._request_mode == "deep":
                                        region_arg = None
                                        normalized_arg = None
                                    else:
                                        region_arg = (
                                            abs_bbox if rel_bbox is not None
                                            else None)
                                        normalized_arg = (
                                            transform.get(
                                                "region_normalized_1000")
                                            if rel_bbox is not None else None)
                                    panels, model_layout = render_region(
                                        img, region_arg, normalized_arg)
                            for panel_name, panel_image in panels.items():
                                rel = self._save_artifact(
                                    panel_image, evidence_id,
                                    f"model_{panel_name}")
                                if rel:
                                    model_rels.append(rel)
                                    model_layout[panel_name]["path"] = rel
                            if model_rels and len(model_rels) == len(panels):
                                evidence_token["model_image_layout"] = model_layout
                                evidence_token["diagnostic_region_image"] = model_rels[0]
                                artifact_rels = model_rels
                            else:
                                model_rels = []
                        except Exception:
                            model_rels = []
                        if model_rels:
                            if len(model_rels) > 1:
                                evidence_token["visual_artifacts"] = model_rels[1:]
                            else:
                                evidence_token.pop("visual_artifacts", None)
                        elif len(artifact_rels) > 1:
                            # Fallback for experts without a region renderer.
                            evidence_token["visual_artifacts"] = artifact_rels[1:]

                    if artifact_rels:
                        # Keep the real filesystem path and the anonymous
                        # model-visible path together in the internal token.
                        # Fast and deep share this path mapping; the model sees
                        # only the anonymous path while image loading below
                        # still uses `artifact_rels`.
                        evidence_token["artifact_display_map"] = [
                            {
                                "actual": str(rel),
                                "visible": EvidenceTokenizer.visible_artifact_path(
                                    str(rel), evidence_token.get("evidence_id")),
                            }
                            for rel in artifact_rels
                        ]

                    # New evidence presentation: when the model supplied a
                    # concrete suspicious bbox and the expert exposes the
                    # delivered maps, add a region-level summary computed from
                    # the same measurement.  This is not a new tool call and
                    # never sees masks or ground truth.  The baseline mode
                    # leaves the token exactly as before.
                    presentation = os.environ.get(
                        "FORENSIC_EVIDENCE_PRESENTATION")
                    summary_allowed = (
                        presentation == "aligned_pim"
                        or (presentation == "region_summary"
                            and expert_result.source != "pim_expert"))
                    # aligned_pim also summarises a local expert's own
                    # high-response crop when the model gave no bbox.  The
                    # old region_summary mode keeps its old bbox-only contract.
                    summary_region = requested_pixels
                    summary_norm = requested_norm
                    summary_source = (
                        "model_bbox" if rel_bbox is not None
                        else "prior_trufor_bbox")
                    if presentation == "aligned_pim" and summary_region is None:
                        summary_source = "expert_high_response"
                    if (summary_allowed
                            and (summary_region is not None
                                 or presentation == "aligned_pim")
                            and hasattr(expert, "region_summary")):
                        try:
                            summary = expert.region_summary(
                                summary_region, summary_norm,
                                summary_source, (h, w))
                            if summary:
                                evidence_token["region_summary"] = summary
                        except Exception:  # noqa: BLE001
                            # A summary is an aid, never a reason to fail a
                            # measurement that already succeeded.
                            pass
                    # PIM and TruFor are independent local measurements.  When
                    # both are present, compare TruFor on PIM's actual
                    # high-response region; this is a view of the same two
                    # measurements, not a new expert call.
                    if (presentation == "aligned_pim"
                            and expert_result.source == "pim_expert"):
                        try:
                            trufor_expert = self._experts.get("trufor_expert")
                            # Same session rule as the aligned board: a
                            # reused expert's `_last` map may belong to an
                            # earlier image, so require a TruFor token from
                            # this session before comparing.
                            trufor_in_session = any(
                                token.get("source") == "trufor_expert"
                                and token.get("status") != "failed"
                                for token in evidence_chain)
                            pim_summary = evidence_token.get("region_summary") or {}
                            # Only compare on an actual PIM response region.
                            # The peak-context fallback when PIM has no high
                            # response is not a response location, and the
                            # cross token must not relabel it as one.
                            compare_pixels = (
                                pim_summary.get("pim_high_response_bbox_pixels")
                                if pim_summary.get("has_significant_high_response")
                                else None)
                            if (trufor_in_session
                                    and compare_pixels is not None
                                    and callable(getattr(
                                        trufor_expert, "region_summary", None))):
                                compare_norm = CoordinateTransformer.absolute_to_relative(
                                    compare_pixels, w, h)
                                cross = trufor_expert.region_summary(
                                    compare_pixels, compare_norm,
                                    "pim_high_response", (h, w))
                                if cross:
                                    evidence_token["cross_expert_trufor"] = cross
                        except Exception:  # noqa: BLE001
                            pass

                    # Numbered candidate regions from the maps already
                    # delivered by the local experts.  This is a view of those
                    # measurements; it never calls an expert and never uses
                    # masks or ground truth.  If only one local expert has
                    # returned, its candidates are delivered normally.
                    prior_candidate_snapshot = [
                        dict(item) for item in candidate_history
                        if isinstance(item, dict)]
                    if expert_result.source in ("trufor_expert", "pim_expert"):
                        local_maps = {}
                        for source_name in ("trufor_expert", "pim_expert"):
                            if source_name not in measured_sources:
                                continue
                            local_expert = self._experts.get(source_name)
                            if local_expert is None:
                                continue
                            getter = getattr(local_expert, "delivered_maps", None)
                            if callable(getter):
                                maps = getter() or {}
                            elif source_name == "pim_expert":
                                maps = {
                                    "map": getattr(local_expert, "_last_map", None),
                                    "conf": None,
                                }
                            else:
                                maps = {}
                            if maps.get("map") is not None:
                                local_maps[source_name] = maps
                        if local_maps:
                            try:
                                candidates = build_candidates(
                                    local_maps, h, w,
                                    source_labels=self._call_by_source,
                                    evidence_ids=measured_sources,
                                    previous=candidate_history)
                                evidence_token["candidate_regions"] = candidates
                                hint = (
                                    _candidate_followup_hint(
                                        candidates, candidate_history,
                                        last_check_checks)
                                    if self._candidate_exclusion else None)
                                if hint:
                                    if self._request_mode == "deep":
                                        hint["instruction"] = (
                                            CANDIDATE_EVIDENCE_POLICY_CN_DEEP
                                            + " 这些是复核后局部专家返回的新增"
                                              "或更新候选；候选只是证据引用，"
                                              "不是标签。证据不足时可继续调用"
                                              "可用工具或保留 Uncertain。")
                                    evidence_token["candidate_followup_hint"] = hint
                                    candidate_followup_hints.append(hint)
                                by_id = {
                                    item["candidate_id"]: item
                                    for item in candidate_history
                                    if item.get("candidate_id")}
                                for item in candidates:
                                    if item.get("candidate_id"):
                                        by_id[item["candidate_id"]] = item
                                candidate_history = list(by_id.values())
                            except Exception:  # noqa: BLE001
                                # Candidate discovery is an aid; never fail a
                                # measurement that already succeeded.
                                pass
                    if (self._request_mode == "deep"
                            and expert_result.source == "pim_expert"
                            and evidence_token.get("status", "measured") != "failed"):
                        try:
                            pim_check = _pim_region_check(
                                expert, requested_pixels, requested_norm,
                                prior_candidate_snapshot,
                                evidence_token.get("candidate_regions") or [],
                                h, w)
                            if pim_check:
                                evidence_token["pim_region_check"] = pim_check
                        except Exception:  # noqa: BLE001
                            # Region-view aid must never fail a valid measurement.
                            pass

                    # 这次投递给模型的是什么形状（阶段 4.3）：token 自己记住，
                    # 账本、转换与审计都据此判断"模型当时能引用哪些字段"，
                    # 不必由调用方传参——归档 trace 也因此能自证模型看到了什么。
                    if self._uses_reference:
                        evidence_token["model_delivered"] = "full"   # v2 复算投递完整 token
                    elif self._evidence_injection == "none":
                        evidence_token["model_delivered"] = "none"
                    else:
                        evidence_token["model_delivered"] = "slim"

                    # Record (always — the chain is the audit source of truth)
                    evidence_chain.append(evidence_token)
                    self._logger.add_evidence(evidence_token)
                    investigation_tracker.record_measurement(
                        self._tool_id(expert_result.source),
                        evidence_id=evidence_id,
                        expert=expert_result.source,
                        token=evidence_token,
                        turn=model_turn_count,
                    )
                    if self._phase_active():
                        rt = self._phase_runtime
                        rt["model_turn_count"] = model_turn_count
                        rt["expert_call_count"] = expert_call_count
                        rt["phase"] = current_phase
                        if phase_turn_meta is not None:
                            phase_turn_meta["call_outcome"] = "measured"
                        self._phase_snapshot(
                            "expert_call_after", "expert_call_measured",
                            tool=self._tool_id(expert_result.source),
                            reason="valid_measurement",
                            review_pending=review_permission_pending,
                            extra={"evidence_id": evidence_id,
                                   "expert_source": expert_result.source,
                                   "phase_at_call": current_phase})
                    last_evidence_source = expert_result.source

                    # Surface to the model according to the injection mode
                    # (G2-d experiment axis: text channel vs visual channel).
                    if self._evidence_injection == "none":
                        pass
                    elif self._evidence_injection == "text":
                        # 模型只看到精简包（提案 §5）：一个主分数 + 尺度/方向/阈值 +
                        # 执行状态 + 测量范围 + 适用条件；完整 token 仍在 evidence_chain
                        # 与 trace 里，供账本、转换与人工复核。
                        evidence_json = EvidenceTokenizer.to_json(
                            EvidenceTokenizer.model_visible(
                                evidence_token,
                                request_mode=self._request_mode))
                        self._logger.add_conversation_turn("user", evidence_json)
                        conversation.append({"from": "user", "value": evidence_json})
                    elif self._evidence_injection == "image":
                        # G3-a: the metric is measured on the whole image, so
                        # the artifacts are whole-image products.  Calling them
                        # "the analysis of region [bbox]" would have the model
                        # read a global spectrum as a local finding — the very
                        # confusion this condition exists to test without.
                        marker = (
                            f"[诊断证据图已附：{expert_result.source} 在**整幅图像**上"
                            f"计算法证指标；所附产物图均为整图产物，其中区域图对应你提出的"
                            f"关注区域 {abs_bbox}（仅为诊断关注点，不限定测量范围）。"
                            f"请结合图像自行判断。]"
                        )
                        self._logger.add_conversation_turn(
                            "user", marker, image_paths=artifact_rels
                        )
                        conversation.append({
                            "from": "user", "value": marker,
                            "image_paths": artifact_rels,
                        })
                    else:  # "text+image" (default) —— 同样只投递精简包
                        evidence_json = EvidenceTokenizer.to_json(
                            EvidenceTokenizer.model_visible(
                                evidence_token,
                                request_mode=self._request_mode))
                        self._logger.add_conversation_turn(
                            "user", evidence_json, image_paths=artifact_rels or None
                        )
                        conversation.append({
                            "from": "user",
                            "value": evidence_json,
                            **({"image_paths": artifact_rels} if artifact_rels else {}),
                        })
                        # §4.17: the state, restated after every measurement.
                        # The token stays above; this line is what stops the
                        # model from going back for a measurement it already
                        # has (41 of 56 acceptance sessions did).
                        if self._phase_active():
                            self._phase_inject_state_note(
                                "state_note_after_measurement",
                                conversation=conversation,
                                review_pending=review_permission_pending)
                        else:
                            state_note = self._state_note(
                                evidence_chain, list(self._experts), measured_sources,
                                tool_names=self._call_by_source,
                                registry=self._capabilities,
                                request_mode=self._request_mode)
                            self._logger.add_conversation_turn("user", state_note)
                            conversation.append({"from": "user", "value": state_note})
                        hint = evidence_token.get("candidate_followup_hint")
                        # Deep mode merges this review-return candidate note
                        # into the deep local-evidence note below, so the same
                        # return carries one candidate message, not two.
                        if isinstance(hint, dict) and self._request_mode != "deep":
                            parts = []
                            for item in hint.get("candidates") or []:
                                sources = "/".join(
                                    str(source) for source in
                                    (item.get("sources") or []))
                                parts.append(
                                    f"{item.get('candidate_id')}（bbox "
                                    f"{item.get('bbox_normalized_1000')}，来源 "
                                    f"{sources or '未知'}，可靠性 "
                                    f"{item.get('reliability') if item.get('reliability') is not None else '不可用'}）")
                            hint_note = (
                                "[System: 复核后候选核对提示：本次局部专家返回了"
                                "新增或更新候选 "
                                + "；".join(parts)
                                + "。" + CANDIDATE_EVIDENCE_POLICY_CN
                                + " 候选只是证据引用，不是标签。]"
                            )
                            self._logger.add_system_message(hint_note)
                            conversation.append({"from": "user",
                                                 "value": hint_note})
                    # Arm the explanation audit only after the local evidence
                    # was actually delivered to the model.  `need_trufor`
                    # describes the evidence state the next turn must account
                    # for; it is computed from valid tokens in this session.
                    if (HALTING_POLICY == "v3"
                            and self._request_mode == "deep"
                            and self._evidence_injection != "none"
                            and os.environ.get(
                                "FORENSIC_DEEP_LOCAL_REVIEW", "1") != "0"
                            and self._capability_key(expert_result.source)
                            == "local_manipulation"):
                        measured_local = {
                            token.get("source") for token in evidence_chain
                            if token.get("status") != "failed"
                            and self._capability_key(token.get("source"))
                            == "local_manipulation"}
                        pending_local_explanation = {
                            "evidence_id": evidence_id,
                            "source": expert_result.source,
                            "tool": self._tool_id(expert_result.source),
                            "after_local_turn": model_turn_count,
                            "need_trufor": "trufor_expert" in measured_local,
                            "status": "pending",
                            "correction_sent": False,
                        }
                # Shared second-local-view hint, attached to the evidence
                # delivery itself: no FIRST LOOK / LAST CHECK condition.  The
                # model decides whether the named region is worth a second
                # local measurement.
                if (not local_followup_hint_sent
                        and last_evidence_source
                        and self._evidence_injection in ("text+image", "image")
                        and self._capability_key(last_evidence_source)
                        == "local_manipulation"):
                    other_local = [
                        source for source in self._capabilities.sources_for(
                            "local_manipulation")
                        if source in self._experts
                        and source != last_evidence_source
                        and source not in measured_sources
                        and source not in failed_sources]
                    if other_local:
                        local_followup_hint_sent = True
                        other_tools = [self._tool_id(source)
                                       for source in other_local]
                        hint = (
                            "[System: 局部证据复核提示：当前局部工具已返回对齐的"
                            "原图/异常图（以及可用时的可靠性图）。如果你在同一区域"
                            "看到具体疑点（物体、接缝、背景或文字），而该工具在"
                            "该处可靠性低、覆盖不足或定位不清，可以调用另一位局部"
                            "专家复核：" + "、".join(f"`{name}`" for name in other_tools)
                            + "。疑点是否值得补测由你判断；若现有证据已足够，可继续。"
                            "结束调查前请分别评估总体目标与局部目标，区分已测量有充分"
                            "证据/已测量但证据有歧义/尚未测量/工具不可用或失败；"
                            "若局部尚未测量，不得写成未发现局部编辑。]"
                        )
                        local_followup_hints.append({
                            "after_expert": last_evidence_source,
                            "other_tools": other_tools,
                        })
                        self._logger.add_system_message(hint)
                        conversation.append({"from": "user", "value": hint})
                # Fast-only local-evidence note.  It carries the actual
                # candidates from this return, so the next turn can tie the
                # hotspot to the original content instead of dismissing it as
                # "looks natural".  It is a prompt, not a gate: the model still
                # chooses one call or one verdict.
                if (self._request_mode == "fast"
                        and last_evidence_source
                        and self._evidence_injection in ("text+image", "text")
                        and self._capability_key(last_evidence_source)
                        == "local_manipulation"):
                    fast_hint = self._fast_local_evidence_note(
                        evidence_chain, last_evidence_source)
                    if fast_hint:
                        self._logger.add_system_message(fast_hint["note"])
                        conversation.append({"from": "user",
                                             "value": fast_hint["note"]})
                        fast_local_evidence_hints.append(fast_hint)
                # Deep-only local-evidence note.  It uses the same candidate
                # summary as fast mode but keeps the deep joint schema: the
                # local question is answered separately from whole-image
                # origin, and the model still owns the label and tool choice.
                if (self._request_mode == "deep"
                        and last_evidence_source
                        and self._evidence_injection in ("text+image", "text")
                        and self._capability_key(last_evidence_source)
                        == "local_manipulation"):
                    deep_hint = self._deep_local_evidence_note(
                        evidence_chain, last_evidence_source,
                        phase=(current_phase if self._phase_active() else None))
                    if deep_hint:
                        self._logger.add_system_message(deep_hint["note"])
                        conversation.append({"from": "user",
                                             "value": deep_hint["note"]})
                        deep_local_evidence_hints.append(deep_hint)
            else:
                # No calls and no verdict — the turn has no legal action.
                # Fast mode treats this as a format error even when the tag
                # structure looks valid: a call buried inside <planning> or an
                # unparseable <verdict> is not an action, and silently
                # continuing would let the model repeat it.
                if not candidate_verdict and not phase_violation_handled:
                    valid, msg = Parser.validate_tag_structure(
                        raw_output,
                        protocol_mode=("investigation"
                                       if self._phase_active()
                                       and current_phase == "investigation"
                                       else "normal"))
                    if not valid or self._request_mode == "fast":
                        default_msg = (
                            "本轮没有合法动作：每轮必须恰好输出一个 <call_*> "
                            "或一个 <finish_investigation>。"
                            if self._phase_active()
                            and current_phase == "investigation"
                            else ("本轮没有合法动作：每轮必须恰好输出一个 "
                                  "<call_*> 或一个 <verdict>。"))
                        correction = self._format_correction(
                            raw_output, msg or default_msg,
                            self._known_parser_tools)
                        self._logger.add_system_message(correction)
                        conversation.append({"from": "user", "value": correction})

            # 4e. Ask the halting policy what to do next
            if HALTING_POLICY in ("v2", "v3"):
                turns_without_new_evidence = (
                    0 if len(evidence_chain) > evidence_before_turn
                    else max(0, turns_without_new_evidence) + 1
                )
                # §4.17 R5: v3's loop guards are about *actions* — the same
                # action again, or a turn that never became one — not about
                # "no new evidence", which a legal first call also produces.
                if calls:
                    action_signature = tuple(turn_signature_parts) or ("call",)
                elif candidate_verdict:
                    action_signature = ("verdict",)
                else:
                    action_signature = ()
                    format_failure_turns += 1
                # A repeat request is a no-progress action whether or not it
                # repeats the previous turn verbatim: the measurement it asks
                # for is already in the conversation.
                no_progress = any(part[0] == "repeat"
                                  for part in turn_signature_parts)
                if action_signature and (no_progress or action_signature == previous_action):
                    repeated_action_turns += 1
                elif action_signature:
                    repeated_action_turns = 0
                invalid_action_turns = 0 if action_signature else invalid_action_turns + 1
                previous_action = action_signature

                if HALTING_POLICY == "v3":
                    decision = HaltingPolicyV3.decide(
                        compute_reference=self._uses_reference,
                        model_turns=model_turn_count,
                        expert_calls=expert_call_count,
                        evidence_chain=evidence_chain,
                        candidate_verdict=candidate_verdict,
                        available_experts=self._expert_weights(),
                        called_experts=called_experts,
                        repeated_actions=repeated_action_turns,
                        invalid_actions=invalid_action_turns,
                        tools_available=self._allow_exploration,
                        max_model_turns=turn_budget,
                    )
                else:
                    decision = HaltingPolicyV2.decide(
                        model_turns=model_turn_count,
                        expert_calls=expert_call_count,
                        evidence_chain=evidence_chain,
                        candidate_verdict=candidate_verdict,
                        available_experts=self._expert_weights(),
                        called_experts=called_experts,
                        turns_without_new_evidence=turns_without_new_evidence,
                        tools_available=self._allow_exploration,
                    )
                policy_decision = decision
                if decision.action == "continue":
                    if HALTING_POLICY == "v3":
                        if candidate_verdict:
                            # A <verdict> tag with a label that is not
                            # Real/Fake/Uncertain: a protocol problem, and it
                            # is answered as one — never by quietly choosing a
                            # label the model did not write.
                            protocol = (
                                "[System: <verdict> 中的 verdict 必须是 Real / Fake / "
                                "Uncertain 之一。请按 SOP 重新输出你的结案。]"
                            )
                            self._logger.add_system_message(protocol)
                            conversation.append({"from": "user", "value": protocol})
                        elif decision.advisory and not advisory_sent:
                            # The reference's estimate, marked as advice.  It
                            # never forbids a call: v3 executes legal calls
                            # whether or not the estimate is positive.
                            advisory_sent = True
                            note = (
                                "[System: 策略的参考估计认为继续调用收益有限，"
                                "但这只是参考，不影响你也无权阻止你的取证判断；"
                                "若仍有未解决的问题和未用过的工具，优先补测；"
                                "若没有，再说明结案依据。]"
                            )
                            self._logger.add_system_message(note)
                            conversation.append({"from": "user", "value": note})
                    elif candidate_verdict:
                        # A verdict tag was overridden: say so, or the model
                        # will simply repeat it until the budget runs out.
                        override = (
                            f"[System: 你的结论与当前校准后验不一致"
                            f"（P(Fake)={decision.posterior:.2f}，"
                            f"冲突度={decision.conflict_score:.2f}），"
                            f"暂不能结案。请继续取证：建议调用 "
                            f"{decision.next_expert or '下一个未使用的专家'}，"
                            f"或说明为何现有证据足以支持你的结论。]"
                        )
                        self._logger.add_system_message(override)
                        conversation.append({"from": "user", "value": override})
                    continue
                halting_reason = decision.primary_reason
                # v2: the policy owns the label.  v3: the model does — the
                # policy only decided that the session ends (§4.17 R5).
                if HALTING_POLICY == "v3":
                    accepted = (candidate_verdict or {}).get("verdict") in (
                        HaltingPolicyV3.LEGAL_LABELS) and bool(
                        (candidate_verdict or {}).get("report"))
                else:
                    accepted = decision.primary_reason in (
                        HaltingPolicyV2.CANDIDATE_ACCEPTED,
                        HaltingPolicyV2.CANDIDATE_WITHOUT_TOOLS,
                    )
                # §14.146 formal-verdict snapshot (one per accepted formal
                # verdict, including pure rewrites after review/validation).
                if (self._phase_active() and accepted
                        and isinstance(candidate_verdict, dict)
                        and current_phase == "verdict"):
                    rt = self._phase_runtime
                    rt["model_turn_count"] = model_turn_count
                    rt["expert_call_count"] = expert_call_count
                    rt["phase"] = current_phase
                    ev_count = len(evidence_chain)
                    previous_ev_count = rt.get(
                        "last_formal_verdict_evidence_count")
                    pure_rewrite = bool(
                        previous_ev_count is not None
                        and ev_count == previous_ev_count)
                    rt["formal_verdict_count"] += 1
                    if pure_rewrite:
                        rt["pure_verdict_rewrites"] += 1
                    rt["last_formal_verdict_evidence_count"] = ev_count
                    if phase_turn_meta is not None:
                        phase_turn_meta["action_type"] = "formal_verdict"
                        phase_turn_meta["verdict"] = candidate_verdict.get(
                            "verdict")
                    self._phase_snapshot(
                        "formal_verdict", "formal_verdict",
                        reason=("pure_verdict_rewrite" if pure_rewrite
                                else "formal_verdict"),
                        phase="verdict",
                        review_pending=active_review_permission,
                        extra={
                            "candidate_verdict": candidate_verdict.get(
                                "verdict"),
                            "candidate_local_manipulation": candidate_verdict.get(
                                "local_manipulation"),
                            "formal_verdict_index": rt["formal_verdict_count"],
                            "evidence_count": ev_count,
                            "pure_verdict_rewrite": pure_rewrite,
                        })
                # §14.136 audit: record each accepted verdict round and close
                # the previous review-permission turn.  Audit reads only.
                current_audit_verdict_round = None
                if (self._request_mode == "deep"
                        and HALTING_POLICY == "v3"
                        and accepted
                        and isinstance(candidate_verdict, dict)):
                    received_audit = (
                        (active_review_permission or {}).get("audit_round")
                        if active_review_permission is not None else None)
                    measured_tokens_at_round = [
                        token for token in evidence_chain
                        if token.get("status", "measured") != "failed"]
                    measured_tools_at_round = sorted({
                        token.get("call_id")
                        or self._tool_id(token.get("source"))
                        for token in measured_tokens_at_round
                        if token.get("source") or token.get("call_id")})
                    local_tools_at_round = sorted({
                        token.get("call_id")
                        or self._tool_id(token.get("source"))
                        for token in measured_tokens_at_round
                        if self._capability_key(token.get("source"))
                        == "local_manipulation"})
                    current_audit_verdict_round = {
                        "round_index": len(audit_verdict_rounds),
                        "turn": model_turn_count,
                        "protocol_mode": turn_protocol_mode,
                        "source": "model_verdict_round",
                        "verdict": candidate_verdict.get("verdict"),
                        "local_manipulation": candidate_verdict.get(
                            "local_manipulation"),
                        "suspicious_regions": candidate_verdict.get(
                            "suspicious_regions") or [],
                        "primary_evidence": candidate_verdict.get(
                            "primary_evidence") or [],
                        "report": candidate_verdict.get("report"),
                        "synthesis": candidate_verdict.get("synthesis"),
                        "reasoning": Parser.parse_reasoning(raw_output) or "",
                        "planning": Parser.parse_planning(raw_output) or "",
                        "raw_output": raw_output,
                        "evidence_ids": [
                            token.get("evidence_id")
                            for token in evidence_chain
                            if token.get("evidence_id")],
                        "evidence_count": len(evidence_chain),
                        "tools_measured": measured_tools_at_round,
                        "local_tools_measured": local_tools_at_round,
                        "local_measurement_present": bool(local_tools_at_round),
                        "candidate_snapshot": _candidate_audit_snapshot(
                            _latest_candidate_regions(evidence_chain)),
                        "received_review_round_id": (
                            received_audit.get("review_round_id")
                            if isinstance(received_audit, dict) else None),
                        "received_review_types": [
                            entry.get("kind")
                            for entry in (received_audit.get("review_entries")
                                          or [])]
                        if isinstance(received_audit, dict) else [],
                        "received_final_validation_feedback": bool(
                            verdict_validation_pending),
                        "reviews_triggered": [],
                    }
                    audit_verdict_rounds.append(current_audit_verdict_round)
                    if active_review_permission is not None:
                        audit_round = active_review_permission.get("audit_round")
                        if isinstance(audit_round, dict):
                            if audit_round.get("model_action") != "retest":
                                audit_round["model_action"] = "rewrite_verdict"
                            audit_round["resolved_turn"] = model_turn_count
                            audit_round["model_verdict"] = candidate_verdict.get(
                                "verdict")
                            audit_round["model_local_manipulation"] = (
                                candidate_verdict.get("local_manipulation"))
                        review_permission_pending = None
                # Deep LAST CHECK consistency review.  A verdict may be legal
                # while its own text says an untried, still-callable local tool
                # is needed for an Uncertain dimension -- the 65749 shape
                # (overall Fake, local Uncertain).  Ask once to make the
                # action and the reason agree; the model still chooses.
                review_notes = []
                review_entries = []
                evidence_key = _last_check_evidence_key(evidence_chain)
                callable_sources_now = [
                    source for source in self._experts
                    if source not in measured_sources
                    and source not in failed_sources]
                callable_tool_ids_now = [
                    self._tool_id(source) for source in callable_sources_now]
                callable_local_tool_ids_now = [
                    self._tool_id(source) for source in callable_sources_now
                    if self._capability_key(source) == "local_manipulation"]
                callable_whole_tool_ids_now = [
                    self._tool_id(source) for source in callable_sources_now
                    if self._capability_key(source) == "whole_image_origin"]
                budget_remaining_now = (
                    model_turn_count < turn_budget
                    and expert_call_count < MAX_EXPERT_CALLS)
                # Deep LAST CHECK consistency review.  A verdict may be legal
                # while its own text says an untried, still-callable local tool
                # is needed for an Uncertain dimension.  The model still
                # chooses; unified permission below keeps prompt/parser/action
                # agreement.
                if (HALTING_POLICY == "v3" and accepted
                        and self._last_check
                        and self._request_mode == "deep"
                        and (candidate_verdict or {}).get("verdict") != "Uncertain"
                        and model_turn_count < turn_budget
                        and expert_call_count < MAX_EXPERT_CALLS):
                    candidate_tool_names = dict(self._call_by_source)
                    untried_now = [
                        source for source in (list(self._experts))
                        if source not in measured_sources
                        and source not in failed_sources]
                    gap = _closing_consistency_gap(
                        raw_output, candidate_verdict, untried_now,
                        {source: self._capability_key(source)
                         for source in untried_now},
                        candidate_tool_names)
                    if gap:
                        issue_key = _last_check_issue_key(
                            "closing_consistency", "closing_gap",
                            evidence_key, gap["cited_tools"])
                        if issue_key in last_check_seen_issues:
                            gap = None
                    if gap:
                        last_check_seen_issues.add(issue_key)
                        labels = "、".join(
                            f"`{name}`" for name in gap["cited_tools"])
                        check = {
                            "turn": model_turn_count,
                            "mode": "deep",
                            "kind": "closing_consistency",
                            "candidate_verdict": (
                                candidate_verdict or {}).get("verdict"),
                            "uncertain_dimensions": gap["cited_capabilities"],
                            "cited_experts": gap["cited_experts"],
                            "cited_tools": gap["cited_tools"],
                            "evidence": gap["evidence"],
                            "after_check": "awaiting",
                        }
                        closing_consistency_checks.append(check)
                        last_check_checks.append(check)
                        note = (
                            f"[System: LAST CHECK（深判结案一致性复核）：你的结案"
                            f"文本把 {labels} 说成当前未定分项的缺口或能影响该分项"
                            f"的证据，但本轮没有调用它，且它仍可用。请重新选择："
                            f"若这次测量可能改变该分项，只输出一个对应的 "
                            f"<call_x>，不要同时给 verdict；若仍要结案，请明确"
                            f"说明为什么现有证据足以带着这个不确定性结案，以及"
                            f"该测量为什么不会改变结论。调用仍由你选择。]"
                        )
                        final_note = (
                            f"[System: LAST CHECK（深判结案一致性复核）：你的结案"
                            f"文本把 {labels} 说成当前未定分项的缺口或能影响该分项"
                            "的证据，但当前没有可用于该测量的工具或剩余预算不足，"
                            "本轮不能补测。请重新考虑该分项/结论：说明为什么现有"
                            "证据足以带着这个不确定性结案，以及该测量为什么不会"
                            "改变结论；本轮不要输出工具调用。最终结论仍由你决定。]"
                        )
                        review_notes.append(note)
                        review_entries.append({
                            "kind": "closing_consistency",
                            "issues": [],
                            "candidate_ids": [],
                            "substantive": True,
                            "applicable_tools": [
                                tool for tool in gap["cited_tools"]
                                if tool in callable_tool_ids_now],
                            "note": note,
                            "final_note": final_note,
                            "check": check,
                        })
                # Measured local tools must not be described as missing, and a
                # local Tampered label must be grounded in a local candidate.
                measured_local_sources = [
                    source for source in measured_sources
                    if self._capability_key(source) == "local_manipulation"]
                if (HALTING_POLICY == "v3" and accepted
                        and self._last_check
                        and self._request_mode == "deep"
                        and measured_local_sources
                        and model_turn_count <= turn_budget):
                    local_gap = _local_closing_gap(
                        raw_output, candidate_verdict, measured_local_sources,
                        measured_sources, self._call_by_source,
                        _latest_candidate_regions(evidence_chain))
                    if local_gap:
                        # Deduplicate each substantive issue independently within
                        # the same evidence state.  A combined feedback (e.g.
                        # stale tool wording + ungrounded Tampered) must not
                        # re-send the remaining issue after the model fixes only
                        # the wording; only new evidence changes evidence_key.
                        local_issue_keys = {
                            _last_check_issue_key(
                                "local_closing", issue, evidence_key,
                                tuple(local_gap["tools"]))
                            for issue in local_gap["issues"]}
                        if local_issue_keys and all(
                                key in last_check_seen_issues
                                for key in local_issue_keys):
                            local_gap = None
                    if local_gap:
                        last_check_seen_issues.update(local_issue_keys)
                        check = {
                            "turn": model_turn_count,
                            "mode": "deep",
                            "kind": "local_closing",
                            "candidate_verdict": (
                                candidate_verdict or {}).get("verdict"),
                            "issues": local_gap["issues"],
                            "tools": local_gap["tools"],
                            "evidence_ids": local_gap["evidence_ids"],
                            "evidence": local_gap["evidence"],
                            "after_check": "awaiting",
                        }
                        last_check_checks.append(check)
                        sentences = []
                        tools_text = "、".join(
                            f"`{name}`" for name in local_gap["tools"])
                        if "measured_tool_reported_missing" in local_gap["issues"]:
                            stale = [
                                str(item.get("phrase") or "").strip()
                                for item in local_gap.get("evidence") or []
                                if str(item.get("phrase") or "").strip()]
                            sentences.append(
                                f"本轮已测量局部工具 {tools_text}"
                                f"（{', '.join(local_gap['evidence_ids'])}），"
                                "但你的结案文本把它写成未调用或未测量。"
                                + (f" 具体问题表述：{'；'.join(stale)}。"
                                   if stale else "")
                                + " 请删除这类表述，明确写出已测量的工具和"
                                  "evidence_id；不得保留“局部编辑未测量”"
                                  "这类与 tool_status 冲突的句子。")
                        if "tampered_without_local_region" in local_gap["issues"]:
                            sentences.append(
                                "你的局部结论是 Tampered，但 suspicious_regions "
                                "没有引用局部候选 bbox 和局部 evidence_id；"
                                "全图 bbox 或只有整图证据不算局部定位。")
                        if "tampered_without_strong_candidate" in local_gap["issues"]:
                            sentences.append(
                                "局部 Tampered 所引用候选的预计算 strong_candidate "
                                "均为 false。强候选只是证据强度标记，不直接决定标签："
                                "TruFor 强档要求自有区域响应≥0.75 且同区可靠性≥0.60；"
                                "PIM 强响应要求自有区域响应≥0.90（PIM 无可靠性图，"
                                "高响应不等同于高可靠性）。若保留 Tampered，请逐项引用"
                                "候选的响应、可靠性、strong_candidate 与 strength_basis，"
                                "并说明除该非强候选外还有哪些有效证据（原图具体结构、"
                                "同区或其他专家响应等）足以支持局部编辑；若没有足够"
                                "证据，请改为 Uncertain 或 Not tampered。没有找到自然"
                                "结构解释本身不能把弱证据升级为强证据。")
                        note = (
                            "[System: LAST CHECK（深判局部结案复核）："
                            + "".join(sentences)
                            + " 请按最新工具状态重写结案文本，并明确回答已投递的"
                            "主要局部候选：采纳则保留局部 bbox 和局部 evidence_id，"
                            "并说明 strong_candidate/strength_basis 与支持 Tampered "
                            "的其他有效证据；不采纳则说明原图中与其位置形状吻合的"
                            "具体结构，或改为 Uncertain（证据不足/疑点未解）或 "
                            "Not tampered（已排除）。不得把已测工具写成未调用。"
                            "最终结论仍由你决定。]")
                        local_substantive = (
                            "tampered_without_strong_candidate"
                            in local_gap["issues"])
                        review_notes.append(note)
                        review_entries.append({
                            "kind": "local_closing",
                            "issues": list(local_gap["issues"]),
                            "candidate_ids": [],
                            "substantive": local_substantive,
                            "applicable_tools": (
                                list(callable_local_tool_ids_now)
                                if local_substantive else []),
                            "note": note,
                            "final_note": note,
                            "local_sentences": sentences,
                            "available_tools": list(callable_local_tool_ids_now),
                            "check": check,
                        })
                # Fixed fast-mode Real review: keep main fast path untouched.
                if (HALTING_POLICY == "v3"
                        and self._request_mode == "fast"
                        and accepted
                        and (candidate_verdict or {}).get("verdict") == "Real"
                        and not fast_real_review_sent
                        and model_turn_count < turn_budget
                        and expert_call_count < MAX_EXPERT_CALLS
                        and self._fast_low_probe_without_local(evidence_chain)):
                    local_callable = [
                        source for source in self._capabilities.sources_for(
                            "local_manipulation")
                        if source in self._experts
                        and source not in measured_sources
                        and source not in failed_sources]
                    if local_callable:
                        whole_tools = [self._tool_id(token.get("source"))
                                       for token in evidence_chain
                                       if self._capability_key(token.get("source"))
                                       == "whole_image_origin"
                                       and token.get("status") != "failed"]
                        local_tools = [self._tool_id(source)
                                       for source in local_callable]
                        check = {
                            "turn": model_turn_count,
                            "mode": "fast",
                            "kind": "real_review",
                            "candidate_verdict": "Real",
                            "reason": "low_probe_without_local",
                            "whole_tools": whole_tools,
                            "local_tools": local_tools,
                            "after_check": "awaiting",
                        }
                        real_guard_checks.append(check)
                        fast_real_review_sent = True
                        fast_real_review_pending = {
                            "turn": model_turn_count,
                            "raw_output": raw_output,
                            "candidate_verdict": candidate_verdict,
                            "check": check,
                        }
                        note = (
                            "[System: 快判 Real 复核：当前唯一有效测量是 PROBE "
                            "低分，没有有效局部测量。PROBE 低分只支持真实拍摄"
                            "倾向，不能回答是否存在后续局部编辑。局部编辑可能"
                            "肉眼难以察觉；画面看起来自然、找不到明显接缝，"
                            "都不能单独作为排除局部编辑的依据。请判断一次局部"
                            "测量是否可能改变总体结论：若可能，自主选择一位"
                            "可用局部专家（" + "、".join(
                                f"`{name}`" for name in local_tools)
                            + "，由你选择，只输出一个 <call_x>）；若你结合"
                            "本图和已有证据仍坚持 Real，请用一句理由说明并只"
                            "输出一个 <verdict> Real。若证据不足且无法补测，"
                            "输出 <verdict> Uncertain 并说明原因。本轮只输出"
                            "一个动作。同一会话只复核这一次。]"
                        )
                        review_notes.append(note)
                # A closing-gap correction.  It fires when the model's own
                # Uncertain verdict names an expert that is served, still
                # untried, applicable in this session, and inside budget.
                if (HALTING_POLICY == "v3" and accepted
                        and (self._request_mode == "fast" or self._last_check)
                        and (True if self._last_check else not preclose_checks)
                        and model_turn_count < turn_budget
                        and expert_call_count < MAX_EXPERT_CALLS):
                    gap = _closing_gap(
                        raw_output, candidate_verdict, list(self._experts),
                        measured_sources, failed_sources, self._call_by_source)
                    if gap and self._last_check:
                        issue_key = _last_check_issue_key(
                            "closing_gap", "uncertain_tool_gap",
                            evidence_key, gap["untried_tools"])
                        if issue_key in last_check_seen_issues:
                            gap = None
                        else:
                            last_check_seen_issues.add(issue_key)
                    if gap:
                        labels = "、".join(gap["cited_tools"])
                        check = {
                            "turn": model_turn_count,
                            "verdict": "Uncertain",
                            "cited_experts": gap["cited_experts"],
                            "untried_experts": gap["untried_experts"],
                            "cited_tools": gap["cited_tools"],
                            "untried_tools": gap["untried_tools"],
                            "after_check": "awaiting",
                        }
                        preclose_checks.append(check)
                        check["mode"] = self._request_mode
                        check["kind"] = "closing_gap"
                        if self._last_check:
                            last_check_checks.append(check)
                            mode_label = "深判" if self._request_mode == "deep" else "快判"
                            title = f"LAST CHECK（{mode_label}结案补测复核）"
                        else:
                            title = "结案前检查"
                        note = (
                            f"[System: {title}：你的结案以“"
                            f"{labels} 尚未调用/未测量”作为 Uncertain 的主要原因，"
                            "但该工具仍在本次会话中可用，预算也允许。"
                            "若你认为它能补足这个缺口，请先做一次补测；"
                            "若你认为它不适用或补测不会实质改变结论，请明确说明理由。"
                            "若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。"
                            "若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，"
                            "或它为何不能回答当前问题。最终结论仍由你决定。]"
                        )
                        review_notes.append(note)
                        if self._request_mode == "deep":
                            final_note = (
                                f"[System: {title}：你的结案以“"
                                f"{labels} 尚未调用/未测量”作为 Uncertain 的"
                                "主要原因，但当前没有可用于该测量的工具或剩余"
                                "预算不足，本轮不能补测。请重新考虑该分项/结论："
                                "说明该测量为何不适用或不会实质改变结论，或为何"
                                "现有证据足以结案；本轮不要输出工具调用。最终"
                                "结论仍由你决定。]"
                            )
                            review_entries.append({
                                "kind": "closing_gap",
                                "issues": [],
                                "candidate_ids": [],
                                "substantive": True,
                                "applicable_tools": [
                                    tool for tool in gap["cited_tools"]
                                    if tool in callable_tool_ids_now],
                                "note": note,
                                "final_note": final_note,
                                "check": check,
                            })
                # An evidence-coverage correction: preserve main semantics and
                # wording on normal permission; final-permission only strips
                # call guidance.  It never supplies a label.
                coverage_now = (
                    coverage_issues(
                        candidate_verdict or {}, raw_output, evidence_chain,
                        list(self._experts),
                        registry=self._capabilities,
                        overall_schema=True)
                    if (HALTING_POLICY == "v3" and accepted
                        and self._request_mode == "deep") else []
                )
                actionable_now = actionable_coverage(coverage_now)
                new_coverage = []
                for issue in actionable_now:
                    issue_key = _last_check_issue_key(
                        "coverage", str(issue.get("code")), evidence_key,
                        (issue.get("field"), tuple(issue.get("tools") or ())))
                    if issue_key not in last_check_seen_issues:
                        new_coverage.append((issue_key, issue))
                if (HALTING_POLICY == "v3" and accepted
                        and self._request_mode == "deep"
                        and self._last_check
                        and new_coverage
                        and model_turn_count < turn_budget):
                    coverage_check_sent = True
                    if coverage_original_output is None:
                        coverage_original_output = raw_output
                        coverage_original_issues = coverage_now
                    for issue_key, _issue in new_coverage:
                        last_check_seen_issues.add(issue_key)
                    coverage_check_record = {
                        "turn": model_turn_count,
                        "mode": "deep",
                        "kind": "coverage_review",
                        "candidate_verdict": (candidate_verdict or {}).get("verdict"),
                        "issues": [issue.get("code")
                                   for _key, issue in new_coverage],
                        "after_check": "awaiting",
                    }
                    last_check_checks.append(coverage_check_record)
                    coverage_issues_new = [
                        issue for _key, issue in new_coverage]
                    coverage_feedback = coverage_note(
                        coverage_issues_new, self._capabilities)
                    coverage_feedback = coverage_feedback.replace(
                        "[System: 证据覆盖检查：",
                        "[System: LAST CHECK（深判证据覆盖复核）：", 1)
                    coverage_final = coverage_final_note(
                        coverage_issues_new, self._capabilities)
                    coverage_final = coverage_final.replace(
                        "[System: 证据覆盖检查（仅重写裁决轮）：",
                        "[System: LAST CHECK（深判证据覆盖复核）：", 1)
                    coverage_substantive = any(
                        issue.get("code") in _REVIEW_SUBSTANTIVE_COVERAGE_CODES
                        for issue in coverage_issues_new)
                    coverage_applicable = []
                    if coverage_substantive:
                        for issue in coverage_issues_new:
                            if issue.get("code") not in _REVIEW_SUBSTANTIVE_COVERAGE_CODES:
                                continue
                            issue_tools = list(issue.get("tools") or [])
                            tools_to_consider = (
                                issue_tools if issue_tools
                                else list(callable_tool_ids_now))
                            for tool in tools_to_consider:
                                if (tool in callable_tool_ids_now
                                        and tool not in coverage_applicable):
                                    coverage_applicable.append(tool)
                    review_notes.append(coverage_feedback)
                    review_entries.append({
                        "kind": "coverage_review",
                        "issues": [issue.get("code")
                                   for issue in coverage_issues_new],
                        "issue_details": copy.deepcopy(coverage_issues_new),
                        "candidate_ids": [],
                        "substantive": bool(coverage_substantive),
                        "applicable_tools": coverage_applicable,
                        "note": coverage_feedback,
                        "final_note": coverage_final,
                        "check": coverage_check_record,
                    })
                # Per-region negative check: a Not tampered conclusion must
                # account for each material local hotspot candidate.
                if (HALTING_POLICY == "v3" and accepted
                        and self._last_check
                        and self._candidate_exclusion
                        and self._request_mode == "deep"
                        and (candidate_verdict or {}).get(
                            "local_manipulation") == "Not tampered"
                        and model_turn_count < turn_budget
                        and expert_call_count < MAX_EXPERT_CALLS):
                    candidates = _latest_candidate_regions(evidence_chain)
                    gap = _candidate_policy_gap(
                        raw_output, candidates, candidate_verdict or {})
                    if not gap:
                        gap = _candidate_exclusion_gap(raw_output, candidates)
                    if gap:
                        issue_key = _last_check_issue_key(
                            "candidate_exclusion", "unexplained_candidates",
                            evidence_key, gap["candidate_ids"])
                        if issue_key in last_check_seen_issues:
                            gap = None
                    if gap:
                        last_check_seen_issues.add(issue_key)
                        parts = []
                        for item in gap["candidates"]:
                            sources = "/".join(
                                str(source) for source in (item.get("sources") or []))
                            reliability = item.get("reliability")
                            parts.append(
                                f"{item.get('candidate_id')}（bbox "
                                f"{item.get('bbox_normalized_1000')}，来源 "
                                f"{sources or '未知'}，可靠性 "
                                f"{reliability if reliability is not None else '不可用'}）")
                        check = {
                            "turn": model_turn_count,
                            "mode": "deep",
                            "kind": "candidate_exclusion",
                            "candidate_verdict": (
                                candidate_verdict or {}).get("verdict"),
                            "candidate_ids": gap["candidate_ids"],
                            "candidate_bboxes": gap["bboxes"],
                            "candidate_sources": gap["sources"],
                            "candidate_reliabilities": gap["reliabilities"],
                            **({"policy_reasons": gap["reasons"]}
                               if gap.get("reasons") else {}),
                            "after_check": "awaiting",
                        }
                        last_check_checks.append(check)
                        note = (
                            "[System: LAST CHECK（深判 Not tampered 候选复核）："
                            "你准备判定局部无编辑，但以下高响应候选没有得到同"
                            "区域的排除依据："
                            + "；".join(parts)
                            + "。" + CANDIDATE_EVIDENCE_POLICY_CN_DEEP
                            + " 若需要补测，只输出一个 <call_x>；若仍要 Not "
                            "tampered，请具体说明这些候选为何不影响局部结论。"
                            "最终结论仍由你决定。]"
                        )
                        final_note = (
                            "[System: LAST CHECK（深判 Not tampered 候选复核）："
                            "你准备判定局部无编辑，但以下高响应候选没有得到同"
                            "区域的排除依据："
                            + "；".join(parts)
                            + "。" + CANDIDATE_EVIDENCE_POLICY_CN_DEEP
                            + " 当前没有适用的可调用局部工具或预算不足，本轮"
                            "不要输出工具调用；请逐项具体说明这些候选为何不影响"
                            "局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]"
                        )
                        review_notes.append(note)
                        review_entries.append({
                            "kind": "candidate_exclusion",
                            "issues": [],
                            "candidate_ids": list(gap["candidate_ids"]),
                            "candidate_parts": list(parts),
                            "substantive": True,
                            "applicable_tools": list(callable_local_tool_ids_now),
                            "note": note,
                            "final_note": final_note,
                            "check": check,
                        })
                # §14.155 spatial evidence citation consistency review.
                # Reuses the existing structured_region_check / candidate
                # ownership checks inside LAST CHECK and its evidence-state
                # dedup set; it never edits labels or localization boxes.
                if (HALTING_POLICY == "v3" and accepted
                        and self._last_check
                        and self._request_mode == "deep"
                        and model_turn_count < turn_budget
                        and expert_call_count < MAX_EXPERT_CALLS):
                    spatial_candidates = _latest_candidate_regions(evidence_chain)
                    spatial_findings = list(
                        _structured_region_citation_findings(
                            raw_output, candidate_verdict or {},
                            spatial_candidates, evidence_chain))
                    spatial_findings.extend(
                        _same_region_citation_findings(
                            raw_output, spatial_candidates))
                    new_spatial = []
                    for finding in spatial_findings:
                        if not isinstance(finding, dict):
                            continue
                        code = str(finding.get("code") or finding.get("kind")
                                   or "spatial_conflict")
                        issue_key = _last_check_issue_key(
                            "spatial_citation", code, evidence_key,
                            (finding.get("region_index"),
                             tuple(finding.get("bbox") or []),
                             str(finding.get("candidate_id") or ""),
                             tuple(finding.get("cited_evidence_ids") or []),
                             str(finding.get("wrong_evidence_id") or "")))
                        if issue_key in last_check_seen_issues:
                            continue
                        new_spatial.append((issue_key, finding))
                    if new_spatial:
                        for issue_key, _finding in new_spatial:
                            last_check_seen_issues.add(issue_key)
                        compact_findings = []
                        finding_lines = []
                        for _issue_key, finding in new_spatial:
                            compact_findings.append(copy.deepcopy(finding))
                            prefix = (
                                f"region[{finding.get('region_index')}]"
                                if finding.get("region_index") is not None
                                else "region")
                            if finding.get("bbox") is not None:
                                prefix += f" bbox {finding.get('bbox')}"
                            if finding.get("candidate_id"):
                                prefix += f"（候选 {finding.get('candidate_id')}）"
                            why = str(finding.get("why") or
                                      finding.get("sentence") or "")
                            finding_lines.append(f"{prefix}：{why}")
                        codes = sorted({
                            str(finding.get("code") or finding.get("kind")
                                or "spatial_conflict")
                            for _key, finding in new_spatial})
                        check = {
                            "turn": model_turn_count,
                            "mode": "deep",
                            "kind": "spatial_citation",
                            "candidate_verdict": (
                                candidate_verdict or {}).get("verdict"),
                            "codes": codes,
                            "findings": compact_findings,
                            "after_check": "awaiting",
                        }
                        last_check_checks.append(check)
                        findings_text = "\n".join(
                            f"- {line}" for line in finding_lines)
                        note = (
                            "[System: LAST CHECK（深判空间引用一致性复核）："
                            "你的 suspicious_regions/结论与已投递候选或请求区域的"
                            "实测事实不一致：\n" + findings_text + "\n"
                            + _SPATIAL_REVIEW_GUIDANCE_CN
                            + " 请根据证据自行修正引用、重新解释、补测（若当前"
                            "允许）或重新裁决。]")
                        final_note = (
                            "[System: LAST CHECK（深判空间引用一致性复核）："
                            "你的 suspicious_regions/结论与已投递候选或请求区域的"
                            "实测事实不一致：\n" + findings_text + "\n"
                            + _SPATIAL_REVIEW_GUIDANCE_CN
                            + " 当前没有适用的可调用局部工具或预算不足，本轮不要"
                            "输出工具调用；请仅依据已有证据重新提交合法 <verdict>"
                            "（修正引用/重新解释/重新裁决）。]")
                        review_notes.append(note)
                        review_entries.append({
                            "kind": "spatial_citation",
                            "issues": codes,
                            "findings": compact_findings,
                            "finding_lines": finding_lines,
                            "candidate_ids": sorted({
                                str(finding.get("candidate_id"))
                                for _key, finding in new_spatial
                                if finding.get("candidate_id")}),
                            "substantive": True,
                            "applicable_tools": list(
                                callable_local_tool_ids_now),
                            "note": note,
                            "final_note": final_note,
                            "check": check,
                        })
                # §14.154 final-label consistency has priority over ordinary
                # LAST CHECK feedback, its dedup set and its review count.
                # A conflict is handled here, before any review entry can
                # return the session to investigation or consume a separate
                # correction turn; other closing findings from the same
                # verdict are merged into this one feedback (conflict first).
                validation_conflict_now = False
                validation_overall_now = (candidate_verdict or {}).get("verdict")
                validation_local_now = None
                if (HALTING_POLICY == "v3" and accepted
                        and self._request_mode == "deep"
                        and self._has_local_capability()):
                    fields_now, _issues_now = extract_overall(
                        candidate_verdict or {},
                        evidence_ids=[token.get("evidence_id")
                                      for token in evidence_chain
                                      if token.get("evidence_id")])
                    validation_local_now = (
                        fields_now.get("local_manipulation")
                        or (candidate_verdict or {}).get("local_manipulation"))
                    validation_conflict_now = bool(
                        str(validation_local_now or "").strip().lower()
                        == "tampered"
                        and validation_overall_now != "Fake")
                if validation_conflict_now:
                    if verdict_validation_original_output is None:
                        verdict_validation_original_output = raw_output
                        verdict_validation_original_verdict = validation_overall_now
                        verdict_validation_original_local = validation_local_now
                    merged_entries = _validation_other_review_entries(
                        review_entries, self._capabilities)
                    merged_types = [
                        entry.get("kind") for entry in merged_entries]
                    other_feedback = None
                    if merged_entries:
                        permission_other = _review_permission_decision(
                            merged_entries,
                            budget_remaining=False,
                            final_validation_pending=True)
                        if self._phase_active():
                            other_feedback = _phased_review_feedback(
                                merged_entries, permission_other)
                        else:
                            other_notes = [
                                (entry.get("note")
                                 if entry.get("kind") == "local_closing"
                                 else entry.get("final_note")
                                 or entry.get("note") or "")
                                for entry in merged_entries]
                            if len(other_notes) == 1:
                                other_feedback = other_notes[0]
                            else:
                                other_findings = "\n".join(
                                    item.removeprefix("[System: ").removesuffix("]")
                                    for item in other_notes if item)
                                other_feedback = (
                                    "[System: 同一份结案的其他复核意见\n"
                                    f"{other_findings}]")
                    cert_now = certainty_issues(
                        candidate_verdict or {}, validation_overall_now)[1]
                    cert_note_clean = None
                    cert_full_note = None
                    if cert_now and not certainty_check_sent:
                        cert_full_note = certainty_note(cert_now)
                        cert_note_clean = _strip_system_feedback_wrapper(
                            cert_full_note)
                        if other_feedback:
                            other_feedback = (
                                other_feedback.rstrip() + "\n" + cert_note_clean)
                        else:
                            other_feedback = cert_note_clean
                    for entry in review_entries:
                        chk = entry.get("check")
                        if isinstance(chk, dict):
                            chk["merged_into_final_validation"] = True
                            chk["merged_review_kind"] = entry.get("kind")
                    if model_turn_count < turn_budget:
                        feedback = _final_validation_feedback(
                            str(validation_overall_now),
                            str(validation_local_now),
                            extra_final_only=False,
                            other_feedback=other_feedback)
                        verdict_validation_feedback = feedback
                        verdict_validation_pending = True
                        verdict_validation_trigger_reason = (
                            verdict_validation_trigger_reason
                            or "formal_verdict_label_conflict")
                        if cert_now and cert_full_note is not None:
                            certainty_check_sent = True
                            certainty_original_output = raw_output
                            certainty_original_issues = list(cert_now)
                            certainty_feedback = cert_full_note
                        verdict_validation_checks.append({
                            "turn": model_turn_count,
                            "status": "correcting",
                            "candidate_verdict": validation_overall_now,
                            "candidate_local": validation_local_now,
                            "reason": "local_tampered_overall_not_fake",
                            "trigger_reason": verdict_validation_trigger_reason,
                            "budget_mode": "existing_normal_turn_budget",
                            "merged_review_types": merged_types,
                            "merged_other_feedback": other_feedback,
                            "feedback": feedback,
                        })
                        self._logger.add_system_message(feedback)
                        conversation.append(
                            {"from": "user", "value": feedback})
                        previous_action = None
                        continue
                    # Last normal turn (or a forced closing turn already on
                    # the boundary): defer the one merged feedback to the
                    # extra final-only correction after this verdict is built.
                    verdict_validation_trigger_reason = (
                        verdict_validation_trigger_reason
                        or "formal_verdict_label_conflict")
                    verdict_validation_extra_trigger_reason = (
                        verdict_validation_extra_trigger_reason
                        or "normal_turn_budget_exhausted_label_conflict")
                    verdict_validation_merged_other_feedback = other_feedback
                    verdict_validation_merged_review_types = merged_types
                    if cert_now and cert_full_note is not None:
                        certainty_check_sent = True
                        certainty_original_output = raw_output
                        certainty_original_issues = list(cert_now)
                        certainty_feedback = cert_full_note
                    review_entries.clear()
                    review_notes.clear()
                if self._request_mode == "deep" and review_entries:
                    permission = _review_permission_decision(
                        review_entries,
                        budget_remaining=budget_remaining_now,
                        final_validation_pending=verdict_validation_pending)
                    if self._phase_active():
                        feedback_note = _phased_review_feedback(
                            review_entries, permission)
                    elif permission.get("protocol_mode") == "normal":
                        notes_for_feedback = [
                            (_local_closing_retest_note(entry)
                             if entry.get("kind") == "local_closing"
                             else entry.get("note") or "")
                            for entry in review_entries]
                        if len(notes_for_feedback) == 1:
                            feedback_note = notes_for_feedback[0]
                        else:
                            findings = "\n".join(
                                item.removeprefix("[System: ").removesuffix("]")
                                for item in notes_for_feedback if item)
                            feedback_note = (
                                "[System: LAST CHECK（同一份结案的复核意见）\n"
                                f"{findings}]")
                    else:
                        notes_for_feedback = [
                            (entry.get("note")
                             if entry.get("kind") == "local_closing"
                             else entry.get("final_note") or entry.get("note") or "")
                            for entry in review_entries]
                        if any(entry.get("kind") == "coverage_review"
                               for entry in review_entries):
                            for entry in review_entries:
                                if entry.get("kind") == "coverage_review":
                                    coverage_feedback = entry.get("final_note")
                        if len(notes_for_feedback) == 1:
                            feedback_note = notes_for_feedback[0]
                        else:
                            findings = "\n".join(
                                item.removeprefix("[System: ").removesuffix("]")
                                for item in notes_for_feedback if item)
                            feedback_note = (
                                "[System: LAST CHECK（同一份结案的复核意见）\n"
                                f"{findings}]")
                    review_round_id = len(review_protocol_rounds)
                    source_round = (
                        current_audit_verdict_round
                        if isinstance(current_audit_verdict_round, dict)
                        else None)
                    audit_round = {
                        "review_round_id": review_round_id,
                        "feedback_turn": model_turn_count,
                        "source_verdict_round_index": (
                            source_round.get("round_index")
                            if source_round is not None else None),
                        "source_verdict": {
                            "verdict": (candidate_verdict or {}).get("verdict"),
                            "local_manipulation": (candidate_verdict or {}).get(
                                "local_manipulation"),
                        },
                        "review_entries": [
                            _review_entry_audit(entry)
                            for entry in review_entries],
                        "review_types": [entry.get("kind")
                                         for entry in review_entries],
                        "feedback_action_mode": (
                            "call_or_finish"
                            if self._phase_active()
                            and permission.get("protocol_mode") == "normal"
                            else ("rewrite_verdict_only"
                                  if self._phase_active() else "legacy")),
                        "permission": dict(permission),
                        "feedback_text": feedback_note,
                        "model_attempts": [],
                        "model_action": None,
                        "resolved_turn": None,
                        "model_response_turn": None,
                        "model_protocol_mode": None,
                        "allowed_retest": bool(permission.get("retest_allowed")),
                        "retest_allowed": bool(permission.get("retest_allowed")),
                    }
                    review_protocol_rounds.append(audit_round)
                    review_permission_pending = {
                        "protocol_mode": permission["protocol_mode"],
                        "allowed_actions": permission["allowed_actions"],
                        "allowed_tools": permission["allowed_tools"],
                        "permission": permission,
                        "audit_round": audit_round,
                        "review_entries": audit_round["review_entries"],
                    }
                    if self._phase_active():
                        rt = self._phase_runtime
                        rt["model_turn_count"] = model_turn_count
                        rt["expert_call_count"] = expert_call_count
                        if permission.get("protocol_mode") == "normal":
                            # §14.146: LAST CHECK permits retesting -> return
                            # to the investigation phase; model chooses a
                            # permitted retest or finish_investigation.
                            rt["last_check_returns_to_investigation"] += 1
                            self._phase_snapshot(
                                "last_check_feedback", "last_check_feedback",
                                reason=permission.get("reason"),
                                phase="verdict",
                                review_pending=None,
                                extra={
                                    "review_round_id": review_round_id,
                                    "review_types": [
                                        entry.get("kind")
                                        for entry in review_entries],
                                    "permission": permission,
                                    "feedback_text": feedback_note,
                                })
                            current_phase = "investigation"
                            rt["phase"] = current_phase
                            rt["in_post_last_check_investigation"] = True
                            self._phase_set_system_prompt("investigation")
                            self._phase_event(
                                "last_check_return_to_investigation",
                                reason=permission.get("reason"),
                                allowed_tools=list(
                                    permission.get("allowed_tools") or []),
                                review_round_id=review_round_id,
                                review_types=[
                                    entry.get("kind")
                                    for entry in review_entries],
                                model_turn=model_turn_count)
                            rt["review_returns"].append({
                                "turn": model_turn_count,
                                "reason": permission.get("reason"),
                                "review_round_id": review_round_id,
                                "review_types": [
                                    entry.get("kind")
                                    for entry in review_entries],
                                "allowed_tools": list(
                                    permission.get("allowed_tools") or []),
                                "feedback_text": feedback_note,
                            })
                            self._phase_add_prompt_message(
                                "last_check_feedback", feedback_note)
                            self._logger.add_system_message(feedback_note)
                            conversation.append(
                                {"from": "user", "value": feedback_note})
                            return_msg = self._phase_return_investigation_message(
                                permission.get("reason")
                                or "last_check_retest_allowed",
                                review_pending=review_permission_pending)
                            self._phase_add_prompt_message(
                                "last_check_return_to_investigation",
                                return_msg)
                            self._logger.add_system_message(return_msg)
                            conversation.append(
                                {"from": "user", "value": return_msg})
                            self._phase_snapshot(
                                "last_check_return_to_investigation",
                                "return_to_investigation",
                                reason=permission.get("reason"),
                                phase="investigation",
                                review_pending=review_permission_pending,
                                extra={
                                    "review_round_id": review_round_id,
                                    "allowed_tools": list(
                                        permission.get("allowed_tools") or []),
                                    "phase_before": "verdict",
                                    "phase_after": "investigation",
                                })
                            previous_action = None
                            continue
                        # Rewrite-only review stays in the formal verdict phase.
                        rt["last_check_rewrite_only"] += 1
                        self._phase_event(
                            "last_check_rewrite_only",
                            reason=permission.get("reason"),
                            review_round_id=review_round_id,
                            review_types=[
                                entry.get("kind") for entry in review_entries],
                            model_turn=model_turn_count)
                        self._phase_snapshot(
                            "last_check_feedback", "last_check_feedback",
                            reason=permission.get("reason"),
                            phase="verdict",
                            review_pending=review_permission_pending,
                            extra={
                                "review_round_id": review_round_id,
                                "review_types": [
                                    entry.get("kind")
                                    for entry in review_entries],
                                "permission": permission,
                                "feedback_text": feedback_note,
                            })
                        self._phase_add_prompt_message(
                            "last_check_feedback_rewrite_only", feedback_note)
                        self._logger.add_system_message(feedback_note)
                        conversation.append(
                            {"from": "user", "value": feedback_note})
                        previous_action = None
                        continue
                    self._logger.add_system_message(feedback_note)
                    conversation.append({"from": "user", "value": feedback_note})
                    previous_action = None
                    continue
                if review_notes:
                    note = review_notes[0]
                    if len(review_notes) > 1:
                        findings = "\n".join(
                            item.removeprefix("[System: ").removesuffix("]")
                            for item in review_notes)
                        note = f"[System: LAST CHECK（同一份结案的复核意见）\n{findings}]"
                    self._logger.add_system_message(note)
                    conversation.append({"from": "user", "value": note})
                    previous_action = None
                    continue
                # One certainty-field correction.  The schema says certainty is
                # null for an Uncertain overall verdict and High/Medium/Low
                # only for Real/Fake.  The model's value is never silently
                # repaired or converted; it is asked once to make the field
                # consistent, and both answers are kept.
                certainty_now = (
                    certainty_issues(
                        candidate_verdict or {},
                        (candidate_verdict or {}).get("verdict"),
                    )[1]
                    if (HALTING_POLICY == "v3" and accepted
                        and self._request_mode == "deep") else []
                )
                if (HALTING_POLICY == "v3" and accepted
                        and self._request_mode == "deep"
                        and certainty_now
                        and not certainty_check_sent
                        and model_turn_count < turn_budget):
                    certainty_check_sent = True
                    certainty_original_output = raw_output
                    certainty_original_issues = list(certainty_now)
                    certainty_feedback = certainty_note(certainty_now)
                    self._logger.add_system_message(certainty_feedback)
                    conversation.append({"from": "user", "value": certainty_feedback})
                    previous_action = None
                    continue
                # §4.17 R3/R4: the ledger is the only authority on what was
                # measured, and **every** conclusion this pipeline adopts goes
                # through it — the accepted-candidate shortcut used to skip the
                # check entirely, so a fabrication inside an accepted candidate
                # would have been rendered into training data unexamined.  One
                # correction is allowed; the original and the correction are
                # both recorded, never silently dropped.
                ledger = EvidenceLedger.from_session(
                    evidence_chain, skipped_sources=skipped_sources,
                    served=list(self._experts),
                    system_texts=self._system_texts(conversation),
                    tool_names=self._call_by_source,
                    strict_local_aliases=(self._request_mode == "fast"),
                )
                if accepted and (candidate_verdict or {}).get("report"):
                    final_output = raw_output
                    adopted_from = "candidate"
                    adopted_calls = [name for name, _ in calls]
                    adopted_calls_executed = turn_calls_executed
                else:
                    note = self._conclusion_note(
                        decision, ledger, turns_without_new_evidence)
                    final_output = self._request_conclusion(
                        image_path, conversation, note
                    )
                    model_turn_count += 1
                    adopted_from = "closing_turn"
                    # A closing turn's calls are never executed (the controller
                    # does not run the measurement engine from this entry), so
                    # any call written here is recorded as unexecuted.
                    adopted_calls = [name for name, _ in Parser.executable_calls(final_output, self._known_parser_tools)]
                    adopted_calls_executed = False
                ledger_findings = ledger.findings(final_output)
                # §4.17 R5: only *defects* are corrected automatically.  A
                # candidate finding (a direction read out of a near-chance
                # value, a number that only exists in an expert's prose) is a
                # judgement call: it is recorded for a person and never spent
                # on the single correction the session gets.
                ledger_defects = [
                    f for f in ledger_findings
                    if f.get("severity", "defect") == "defect"]
                ledger_candidates = [
                    f for f in ledger_findings
                    if f.get("severity", "defect") != "defect"]
                region_candidates = _latest_candidate_regions(evidence_chain)
                region_findings = _same_region_citation_findings(
                    final_output, region_candidates)
                initial_verdict_for_regions = (
                    Parser.parse_verdict(final_output) or {})
                structured_region_findings = (
                    _structured_region_citation_findings(
                        final_output, initial_verdict_for_regions,
                        region_candidates, evidence_chain))
                defects = (ledger_defects + region_findings
                           + structured_region_findings)
                evidence_check = {
                    "status": "pass",
                    "findings": [],
                    "candidates": ledger_findings,
                    "same_region_check": {
                        "status": "pass" if not region_findings else "finding",
                        "findings": region_findings,
                    },
                    "structured_region_check": {
                        "status": ("pass" if not structured_region_findings
                                   else "finding"),
                        "findings": structured_region_findings,
                    },
                    "entry": adopted_from,
                    "caveat": "未命中不等于已证明忠实：检查只覆盖已定义的模式",
                }
                if defects:
                    correction_parts = []
                    if ledger_defects:
                        correction_parts.append(
                            correction_note(
                                ledger, ledger_defects,
                                verdict_only=(self._request_mode == "fast")))
                    if region_findings:
                        correction_parts.append(
                            _same_region_correction(region_findings))
                    if structured_region_findings:
                        correction_parts.append(
                            _structured_region_correction(
                                structured_region_findings))
                    correction = "\n".join(correction_parts)
                    corrected = self._request_conclusion(
                        image_path, conversation, correction)
                    model_turn_count += 1
                    remaining = ledger.findings(corrected)
                    remaining_defects = [f for f in remaining
                                         if f.get("severity", "defect") == "defect"]
                    remaining_region = _same_region_citation_findings(
                        corrected, region_candidates)
                    corrected_verdict = Parser.parse_verdict(corrected) or {}
                    remaining_structured = (
                        _structured_region_citation_findings(
                            corrected, corrected_verdict,
                            region_candidates, evidence_chain))
                    corrected_calls = Parser.executable_calls(
                        corrected, self._known_parser_tools)
                    correction_incomplete = None
                    if not corrected_verdict.get("verdict"):
                        correction_incomplete = (
                            "tool_call_only" if corrected_calls
                            else "no_parseable_verdict")
                    elif (remaining_defects or remaining_region
                            or remaining_structured):
                        correction_incomplete = "evidence_reference_failed"
                    evidence_check = {
                        "status": ("pass_after_correction"
                                   if (corrected_verdict.get("verdict")
                                       and not remaining_defects
                                       and not remaining_region
                                       and not remaining_structured)
                                   else "failed"),
                        **({"correction_incomplete": correction_incomplete}
                           if correction_incomplete else {}),
                        "findings": defects,
                        "after_correction": (remaining_defects + remaining_region
                                             + remaining_structured),
                        "candidates": ledger_candidates + [
                            f for f in remaining
                            if f.get("severity", "defect") != "defect"],
                        "same_region_check": {
                            "status": ("pass_after_correction"
                                       if not remaining_region else "failed"),
                            "findings": region_findings,
                            "after_correction": remaining_region,
                        },
                        "structured_region_check": {
                            "status": ("pass_after_correction"
                                       if not remaining_structured
                                       else "failed"),
                            "findings": structured_region_findings,
                            "after_correction": remaining_structured,
                        },
                        "correction_note": correction,
                        "original_closing": final_output[-4000:],
                        "original_verdict": initial_verdict_for_regions,
                        "entry": adopted_from,
                        "caveat": "未命中不等于已证明忠实：检查只覆盖已定义的模式",
                    }
                    final_output = corrected
                    # Calls written into a correction turn are never executed:
                    # a training sample must not show a call as part of the
                    # answer that produced a verdict.
                    adopted_from = "correction"
                    adopted_calls = [name for name, _ in Parser.executable_calls(final_output, self._known_parser_tools)]
                    adopted_calls_executed = False
                model_candidate = Parser.parse_verdict(final_output) or {}
                conclusion = {
                    "source": adopted_from,
                    "calls": adopted_calls,
                    "calls_executed": adopted_calls_executed,
                    "verdict_parse": "ok" if model_candidate.get("verdict") else "failed",
                }
                # §4.17 R5: in v3 the label is whatever the adopted conclusion
                # says — `Real`, `Fake`, `Uncertain` or nothing parseable.
                # The posterior is recorded beside it and never becomes it.
                # A session with no parseable conclusion is *not* an
                # abstention: it is a failed conclusion, and the two are
                # counted apart (`verdict_status`).
                if HALTING_POLICY == "v3":
                    proposed = model_candidate.get("verdict")
                    if proposed in HaltingPolicyV3.LEGAL_LABELS:
                        final_label = proposed
                        verdict_status = "model_concluded"
                    else:
                        final_label = "Uncertain"
                        verdict_status = "no_parseable_conclusion"
                    # New schema: qualitative certainty replaces numeric
                    # confidence.  It is validated against the overall label;
                    # an invalid value is not repaired or converted.  Fast mode
                    # has no certainty field and does not run this check.
                    final_confidence = None
                    if self._request_mode == "fast":
                        final_certainty = None
                        certainty_problems = []
                        certainty_check = None
                    else:
                        final_certainty, certainty_problems = certainty_issues(
                            model_candidate, final_label)
                        if certainty_check_sent:
                            certainty_status = (
                                "pass_after_correction" if not certainty_problems
                                else "failed")
                            certainty_check = {
                                "status": certainty_status,
                                "issues": list(certainty_original_issues),
                                "feedback": certainty_feedback,
                                "original_output": certainty_original_output,
                                "corrected_output": final_output,
                                "remaining_issues": list(certainty_problems),
                            }
                        elif certainty_problems:
                            certainty_check = {
                                "status": "not_corrected",
                                "issues": list(certainty_problems),
                                "feedback": None,
                                "original_output": None,
                                "corrected_output": None,
                                "remaining_issues": list(certainty_problems),
                            }
                        else:
                            certainty_check = {
                                "status": "pass",
                                "issues": [],
                                "feedback": None,
                                "original_output": None,
                                "corrected_output": None,
                                "remaining_issues": [],
                            }
                else:
                    final_label = decision.verdict
                    final_confidence = decision.confidence
                    final_certainty = None
                    certainty_problems = []
                    verdict_status = "policy_label"
                # Review counters: what stayed untried, what failed, and
                # whether the adopted Uncertain still cites an untried expert.
                # These are records only; none of them changes the label.
                untried_experts = [
                    source for source in self._experts
                    if source not in measured_sources and source not in failed_sources
                ]
                failed_experts = [
                    source for source in self._experts if source in failed_sources
                ]
                for check in preclose_checks:
                    if check.get("after_check") == "awaiting":
                        check["after_check"] = "concluded_without_new_measurement"
                for check in real_guard_checks:
                    if check.get("after_check") == "awaiting":
                        check["after_check"] = "concluded_without_new_measurement"
                for check in last_check_checks:
                    if check.get("after_check") == "awaiting":
                        check["after_check"] = "concluded_without_new_measurement"
                abstention_cited_untried_expert = (
                    _cited_untried_experts(
                        final_output, untried_experts, self._call_by_source)
                    if final_label == "Uncertain" else [])
                if self._request_mode == "deep":
                    # New deep schema: the model writes one overall verdict and
                    # the local conclusion; the controller fills the legacy
                    # whole-image field after adoption.
                    joint_fields, joint_issues = extract_overall(
                        model_candidate,
                        evidence_ids=[token.get("evidence_id")
                                      for token in evidence_chain
                                      if token.get("evidence_id")],
                    )
                else:
                    joint_fields, joint_issues = {}, []
                joint_issues.extend(f"certainty: {problem}"
                                    for problem in certainty_problems)
                # Final label consistency gate.  This is independent of
                # LAST CHECK and its dedup set: a local Tampered label must
                # co-occur with overall Fake.  A correction uses remaining
                # normal turns first; on the boundary it records a pending
                # extra final-only correction which is executed once below
                # after this verdict is built.  The controller never changes
                # the model's labels.
                validation_local = (
                    joint_fields.get("local_manipulation")
                    or model_candidate.get("local_manipulation"))
                validation_conflict = bool(
                    str(validation_local or "").strip().lower() == "tampered"
                    and final_label != "Fake")
                if (HALTING_POLICY == "v3"
                        and self._request_mode == "deep"
                        and self._has_local_capability()):
                    if validation_conflict:
                        if verdict_validation_original_output is None:
                            verdict_validation_original_output = final_output
                            verdict_validation_original_verdict = final_label
                            verdict_validation_original_local = validation_local
                        if verdict_validation_trigger_reason is None:
                            verdict_validation_trigger_reason = (
                                "formal_verdict_label_conflict")
                        if model_turn_count < turn_budget:
                            feedback = _final_validation_feedback(
                                final_label, str(validation_local),
                                extra_final_only=False,
                                other_feedback=(
                                    verdict_validation_merged_other_feedback
                                    if verdict_validation_merged_other_feedback
                                    else None))
                            verdict_validation_feedback = feedback
                            verdict_validation_pending = True
                            verdict_validation_checks.append({
                                "turn": model_turn_count,
                                "status": "correcting",
                                "candidate_verdict": final_label,
                                "candidate_local": validation_local,
                                "reason": "local_tampered_overall_not_fake",
                                "trigger_reason": verdict_validation_trigger_reason,
                                "budget_mode": "existing_normal_turn_budget",
                                "merged_review_types": list(
                                    verdict_validation_merged_review_types),
                                "feedback": feedback,
                            })
                            self._logger.add_system_message(feedback)
                            conversation.append({
                                "from": "user", "value": feedback})
                            previous_action = None
                            continue
                        if verdict_validation_extra_trigger_reason is None:
                            verdict_validation_extra_trigger_reason = (
                                "forced_conclusion_label_conflict"
                                if adopted_from == "closing_turn"
                                else "normal_turn_budget_exhausted_label_conflict")
                        verdict_validation_failed = True
                        verdict_validation_pending = False
                        verdict_validation_checks.append({
                            "turn": model_turn_count,
                            "status": "pending_extra_final_only",
                            "extra_final_only": True,
                            "candidate_verdict": final_label,
                            "candidate_local": validation_local,
                            "reason": "budget_exhausted",
                            "trigger_reason": verdict_validation_extra_trigger_reason,
                            "merged_review_types": list(
                                verdict_validation_merged_review_types),
                            "feedback": None,
                        })
                    else:
                        if verdict_validation_pending:
                            verdict_validation_corrected = True
                        verdict_validation_checks.append({
                            "turn": model_turn_count,
                            "status": ("pass_after_correction"
                                       if verdict_validation_corrected
                                       else "pass"),
                            "candidate_verdict": final_label,
                            "candidate_local": validation_local,
                            "reason": None,
                            "trigger_reason": verdict_validation_trigger_reason,
                            "budget_mode": (
                                "existing_normal_turn_budget"
                                if verdict_validation_corrected else None),
                            "feedback": None,
                        })
                        verdict_validation_pending = False
                # Review flags only; the model's bbox is preserved verbatim.
                map_stats = next(
                    (token.get("map_stats") for token in evidence_chain
                     if self._capability_key(token.get("source")) == "local_manipulation"
                     and token.get("map_stats")),
                    None,
                )
                region_flags = review_region_flags(
                    joint_fields.get("suspicious_regions") or [],
                    (h, w), model_candidate.get("report") or "", map_stats)
                if region_flags and self._request_mode == "deep":
                    joint_fields["suspicious_region_review_flags"] = region_flags
                if HALTING_POLICY == "v3" and self._request_mode == "deep":
                    final_coverage_issues = coverage_issues(
                        model_candidate, final_output, evidence_chain,
                        list(self._experts),
                        registry=self._capabilities,
                        overall_schema=True)
                    remaining_actionable = actionable_coverage(
                        final_coverage_issues)
                    if coverage_check_sent:
                        coverage_status = (
                            "pass_after_correction" if not remaining_actionable
                            else "failed")
                        coverage_corrected_output = final_output
                    elif not final_coverage_issues:
                        coverage_status = "pass"
                    elif not remaining_actionable:
                        coverage_status = "pass_with_candidates"
                    else:
                        coverage_status = "not_corrected"
                    coverage_check = {
                        "status": coverage_status,
                        "issues": (coverage_original_issues
                                   if coverage_check_sent
                                   else final_coverage_issues),
                        "feedback": coverage_feedback,
                        "original_output": coverage_original_output,
                        "corrected_output": coverage_corrected_output,
                        "remaining_issues": final_coverage_issues,
                    }
                    if remaining_actionable:
                        joint_issues.extend(
                            f"coverage: {issue.get('code')}: "
                            f"{issue.get('message')}"
                            for issue in remaining_actionable)
                    if self._last_check and remaining_actionable:
                        budget_exhausted = (
                            model_turn_count >= turn_budget
                            or expert_call_count >= MAX_EXPERT_CALLS)
                        last_check_unresolved = [{
                            "code": issue.get("code"),
                            "message": issue.get("message"),
                            "field": issue.get("field"),
                            "value": issue.get("value"),
                            "reason": ("budget_exhausted" if budget_exhausted
                                       else "not_repeated_same_evidence"),
                        } for issue in remaining_actionable]
                if (self._request_mode == "deep"
                        and self._has_local_capability()
                        and not joint_fields):
                    joint_issues.append(
                        "joint verdict fields missing from the adopted conclusion")
                if (self._request_mode == "deep"
                        and self._has_local_capability()
                        and joint_fields.get("local_manipulation")
                        in ("Tampered", "Not tampered")
                        and not self._measured_with_capability(
                            evidence_chain, "local_manipulation")):
                    joint_issues.append(
                        "local manipulation judgment without a local-capability "
                        "measurement")
                model_primary = model_candidate.get("primary_evidence")
                if (isinstance(model_primary, list)
                        and all(isinstance(item, str) for item in model_primary)):
                    joint_fields["primary_evidence"] = list(model_primary)
                tool_status = self._tool_status(
                    evidence_chain, measured_sources, failed_sources)
                measured_tools = [item["tool"] for item in
                                  tool_status["measured"]]
                report_text = model_candidate.get("report") or (
                    "取证后仍未形成可判定方向，按疑罪从无输出 Uncertain。"
                    if verdict_status == "no_parseable_conclusion"
                    else "基于校准后验与已获取证据的判定。")
                report_text, report_fixes = _normalize_measured_tool_status(
                    report_text, measured_tools)
                report_text = (
                    f"{tool_status['text']} {report_text}"
                    if report_text else tool_status["text"])
                candidate_assessment = _candidate_assessment_audit(
                    final_output, _latest_candidate_regions(evidence_chain))
                validation_payload = None
                validation_final_local = (
                    joint_fields.get("local_manipulation")
                    or model_candidate.get("local_manipulation"))
                local_downgrade = bool(
                    verdict_validation_original_local == "Tampered"
                    and str(validation_final_local or "")
                    .strip().lower() != "tampered")
                downgrade_audit = (
                    _build_local_downgrade_audit(
                        original_output=verdict_validation_original_output,
                        original_verdict=verdict_validation_original_verdict,
                        original_local=verdict_validation_original_local,
                        final_output=final_output,
                        final_verdict={
                            **(final_verdict or {}),
                            "verdict": final_label,
                            "local_manipulation": validation_final_local,
                            "suspicious_regions": joint_fields.get(
                                "suspicious_regions", []),
                            "report": report_text,
                        },
                        final_local=validation_final_local,
                        evidence_chain=evidence_chain)
                    if local_downgrade else None)
                if (HALTING_POLICY == "v3"
                        and self._request_mode == "deep"
                        and self._has_local_capability()):
                    validation_status = (
                        "failed" if verdict_validation_failed
                        else "pass_after_correction"
                        if verdict_validation_corrected else "pass")
                    validation_payload = {
                        "status": validation_status,
                        "checks": list(verdict_validation_checks),
                        "original_output": verdict_validation_original_output,
                        "original_verdict": verdict_validation_original_verdict,
                        "original_local": verdict_validation_original_local,
                        "final_output": final_output,
                        "final_verdict": final_label,
                        "final_local": validation_final_local,
                        "local_downgrade": local_downgrade,
                        **({"local_downgrade_audit": downgrade_audit}
                           if downgrade_audit is not None else {}),
                        "feedback": verdict_validation_feedback,
                        "trigger_reason": verdict_validation_trigger_reason,
                        "extra_final_only": {
                            "used": bool(verdict_validation_extra_turn_count),
                            "turn_count": int(verdict_validation_extra_turn_count),
                            "trigger_reason": verdict_validation_extra_trigger_reason,
                        },
                        "turn_accounting": _build_turn_accounting(
                            model_turn_count, turn_budget, expert_call_count,
                            verdict_validation_extra_turn_count,
                            trigger_reason=verdict_validation_trigger_reason,
                            extra_trigger_reason=(
                                verdict_validation_extra_trigger_reason),
                            validation_status=validation_status),
                    }
                final_verdict = {
                    "verdict": final_label,
                    # Was this label the model's own conclusion, or the
                    # fallback for a conclusion that never parsed?  Merging
                    # the two would inflate the abstention rate.
                    "verdict_status": verdict_status,
                    **({"certainty": final_certainty,
                        "verdict_schema": CERTAINTY_VERDICT_SCHEMA}
                       if HALTING_POLICY == "v3" and self._request_mode == "deep"
                       else {"confidence": final_confidence}
                       if HALTING_POLICY != "v3" else {}),
                    "request_mode": self._request_mode,
                    **({"fast_real_check": real_guard_checks}
                       if real_guard_checks else {}),
                    **({"last_check_checks": last_check_checks}
                       if last_check_checks else {}),
                    **({"local_followup_hints": local_followup_hints}
                       if local_followup_hints else {}),
                    **({"fast_local_evidence_hints": fast_local_evidence_hints}
                       if fast_local_evidence_hints else {}),
                    **({"deep_local_evidence_hints": deep_local_evidence_hints}
                       if deep_local_evidence_hints else {}),
                    **({"candidate_followup_hints": candidate_followup_hints}
                       if candidate_followup_hints else {}),
                    "tool_status": tool_status,
                    **({"tool_status_corrections": report_fixes}
                       if report_fixes else {}),
                    **({"candidate_assessment_check": candidate_assessment}
                       if candidate_assessment["assessments"] else {}),
                    "report": report_text,
                    **joint_fields,
                    **({"verdict_validation": validation_payload,
                        "verdict_validation_failed": bool(
                            verdict_validation_failed),
                        "turn_accounting": _build_turn_accounting(
                            model_turn_count, turn_budget, expert_call_count,
                            verdict_validation_extra_turn_count,
                            trigger_reason=verdict_validation_trigger_reason,
                            extra_trigger_reason=(
                                verdict_validation_extra_trigger_reason),
                            validation_status=validation_payload.get(
                                "status"))}
                       if validation_payload is not None else {}),
                    # 参考后验与预计收益只属于 v1/v2 复算；v3 里这些字段**不出现**，
                    # 而不是写成 0.5/0.0 那种"看起来像算过"的缺省值。
                    **({
                        "posterior": round(decision.posterior, 4),
                        "tool_utilities": dict(decision.tool_utilities or {}),
                        "conflict_score": round(decision.conflict_score, 4),
                        "redundancy_discounts": HaltingPolicyV2.discount_report(evidence_chain),
                    } if self._uses_reference else {}),
                    "policy_reason": decision.primary_reason,
                    "policy_reasons": list(decision.all_reasons),
                    "model_candidate": model_candidate.get("verdict"),
                    "evidence_check": evidence_check,
                    **({"coverage_check": coverage_check} if coverage_check else {}),
                    **({"last_check_unresolved": last_check_unresolved}
                       if last_check_unresolved else {}),
                    **({"certainty_check": certainty_check}
                       if certainty_check else {}),
                    # §4.17 R4: check-pass / format-valid / conclusion-faithful
                    # / trainable are four different things.  This block is the
                    # first three; `trainable` is the conversion gate's call.
                    "conclusion": conclusion,
                    # §4.17 R5 的参考块只在 v1/v2 复算里出现；v3 没有参考，
                    # 就不留一个"空参考"字段让人以为它算了但没算出来。
                    **({
                        "reference": {
                            "recommendation": getattr(decision, "reference_label", None),
                            "advisory": list(getattr(decision, "advisory", []) or []),
                            "note": "参考后验与建议不构成标签；标签一律取自模型结案",
                        },
                    } if self._uses_reference else {}),
                }
                if joint_issues:
                    final_verdict["joint_verdict_issues"] = joint_issues
                break

            should_halt, reason = HaltingChecker.check(
                model_turn_count, expert_call_count, evidence_chain, raw_output
            )
            if should_halt:
                halting_reason = reason

                # Budget / info gain: force model to produce verdict
                if reason in (
                    HaltingChecker.BUDGET_EXHAUSTED,
                    HaltingChecker.INFO_GAIN_CONVERGED,
                ):
                    budget_msg = (
                        "[System: 取证资源（Budget）已耗尽或信息增益收敛，"
                        "请立即基于已获取的全部证据撰写最终报告并输出 <verdict>。]"
                    )
                    final_output = self._request_conclusion(
                        image_path, conversation, budget_msg
                    )
                    model_turn_count += 1
                    final_verdict = Parser.parse_verdict(final_output) or {
                        "verdict": "Uncertain",
                        **({"certainty": None,
                            "verdict_schema": CERTAINTY_VERDICT_SCHEMA}
                           if HALTING_POLICY == "v3" and self._request_mode == "deep"
                           else {"confidence": 0.5}
                           if HALTING_POLICY != "v3" else {}),
                        "report": "取证资源耗尽，无法做出确定结论。",
                    }
                    final_verdict["request_mode"] = self._request_mode
                    final_verdict = self._attach_joint_fields(final_verdict, evidence_chain)

                # Conflict: force reflection + uncertain verdict
                elif reason == HaltingChecker.EVIDENCE_CONFLICT:
                    conflict_msg = (
                        "[System: 法证证据出现强冲突（疑罪从无 — Conflict Halting），"
                        "请进行双向反思并输出 Uncertain 置信度校准结论。]"
                    )
                    final_output = self._request_conclusion(
                        image_path, conversation, conflict_msg
                    )
                    model_turn_count += 1
                    final_verdict = Parser.parse_verdict(final_output) or {
                        "verdict": "Uncertain",
                        **({"certainty": None,
                            "verdict_schema": CERTAINTY_VERDICT_SCHEMA}
                           if HALTING_POLICY == "v3" and self._request_mode == "deep"
                           else {"confidence": 0.45}
                           if HALTING_POLICY != "v3" else {}),
                        "report": "证据冲突，疑罪从无。",
                    }
                    final_verdict["request_mode"] = self._request_mode
                    final_verdict = self._attach_joint_fields(final_verdict, evidence_chain)

                break

        # 5. If loop ended without verdict (emergency fallback)
        if final_verdict is None:
            halting_reason = halting_reason or HaltingChecker.BUDGET_EXHAUSTED
            final_verdict = {
                "verdict": "Uncertain",
                # the loop never produced a conclusion: not an abstention
                "verdict_status": "no_parseable_conclusion",
                **({"certainty": None,
                    "verdict_schema": CERTAINTY_VERDICT_SCHEMA}
                   if HALTING_POLICY == "v3" and self._request_mode == "deep"
                   else {"confidence": 0.5}
                   if HALTING_POLICY != "v3" else {}),
                "request_mode": self._request_mode,
                "report": "分析过程异常终止，无法做出确定结论。",
            }

        # A budget/conflict fallback can bypass the normal adoption block.
        # Apply the same hard consistency audit there and record it, without
        # changing labels.  Normal paths already carry a validation payload.
        if (HALTING_POLICY == "v3"
                and self._request_mode == "deep"
                and self._has_local_capability()
                and isinstance(final_verdict, dict)
                and "verdict_validation" not in final_verdict):
            fallback_local = final_verdict.get("local_manipulation")
            fallback_conflict = bool(
                str(fallback_local or "").strip().lower() == "tampered"
                and final_verdict.get("verdict") != "Fake")
            checks = [{
                "turn": model_turn_count,
                "status": "failed" if fallback_conflict else "pass",
                "candidate_verdict": final_verdict.get("verdict"),
                "candidate_local": fallback_local,
                "reason": ("local_tampered_overall_not_fake"
                           if fallback_conflict else None),
                "feedback": None,
            }]
            final_verdict["verdict_validation"] = {
                "status": "failed" if fallback_conflict else "pass",
                "checks": checks,
                "original_output": (verdict_validation_original_output
                                    or final_output),
                "original_verdict": (verdict_validation_original_verdict
                                     or final_verdict.get("verdict")),
                "original_local": (verdict_validation_original_local
                                   or fallback_local),
                "final_output": final_output,
                "final_verdict": final_verdict.get("verdict"),
                "final_local": fallback_local,
                "local_downgrade": False,
                "feedback": None,
            }
            final_verdict["verdict_validation_failed"] = fallback_conflict

        # §14.154 one independent final-only formal-verdict correction.
        # This runs only when the ordinary turn budget is exhausted (or a
        # forced conclusion ended with a conflict).  It never reopens
        # investigation, never calls an expert, and never repeats ordinary
        # LAST CHECK; controller labels are never edited here.
        if (HALTING_POLICY == "v3"
                and self._request_mode == "deep"
                and self._has_local_capability()
                and isinstance(final_verdict, dict)
                and final_verdict.get("verdict_validation_failed")
                and verdict_validation_extra_turn_count == 0):
            payload_before = final_verdict.get("verdict_validation") or {}
            before_output = final_output or payload_before.get(
                "final_output") or ""
            before_verdict = final_verdict.get("verdict")
            before_local = final_verdict.get("local_manipulation")
            if verdict_validation_original_output is None:
                verdict_validation_original_output = (
                    payload_before.get("original_output") or before_output)
                verdict_validation_original_verdict = (
                    payload_before.get("original_verdict") or before_verdict)
                verdict_validation_original_local = (
                    payload_before.get("original_local") or before_local)
            if verdict_validation_trigger_reason is None:
                verdict_validation_trigger_reason = (
                    "formal_verdict_label_conflict")
            if verdict_validation_extra_trigger_reason is None:
                closed_by_forced = (
                    (final_verdict.get("conclusion") or {}).get("source")
                    in ("closing_turn", "extra_final_validation_correction")
                    or halting_reason == HaltingChecker.BUDGET_EXHAUSTED)
                verdict_validation_extra_trigger_reason = (
                    "forced_conclusion_label_conflict" if closed_by_forced
                    else "normal_turn_budget_exhausted_label_conflict")
            feedback = _final_validation_feedback(
                str(before_verdict), str(before_local),
                extra_final_only=True,
                other_feedback=verdict_validation_merged_other_feedback)
            verdict_validation_feedback = feedback
            if self._phase_active():
                rt = self._phase_runtime
                rt["model_turn_count"] = model_turn_count
                rt["phase"] = "verdict"
            corrected_output = self._request_conclusion(
                image_path, conversation, feedback, protocol_mode="final",
                context="extra_final_validation",
                extra_final_validation=True)
            model_turn_count += 1
            verdict_validation_extra_turn_count += 1
            if self._phase_active():
                rt = self._phase_runtime
                rt["model_turn_count"] = model_turn_count
                rt["phase"] = "verdict"

            corrected_candidate = Parser.parse_verdict(corrected_output) or {}
            corrected_label = corrected_candidate.get("verdict")
            corrected_calls = Parser.executable_calls(
                corrected_output, self._known_parser_tools)
            corrected_fields, corrected_joint_issues = extract_overall(
                corrected_candidate,
                evidence_ids=[token.get("evidence_id")
                              for token in evidence_chain
                              if token.get("evidence_id")])
            corrected_local_value = corrected_fields.get("local_manipulation")
            if (corrected_local_value is None
                    and "local_manipulation" in corrected_candidate):
                corrected_local_value = corrected_candidate.get(
                    "local_manipulation")
            effective_after_local = (
                corrected_local_value
                if corrected_local_value is not None else before_local)
            corrected_legal = corrected_label in HaltingPolicyV3.LEGAL_LABELS
            corrected_has_report = bool(corrected_candidate.get("report"))
            corrected_conflict = bool(
                str(effective_after_local or "").strip().lower() == "tampered"
                and corrected_label != "Fake")
            if not corrected_label:
                failure_reason = "extra_final_correction_no_parseable_verdict"
            elif not corrected_legal:
                failure_reason = "extra_final_correction_illegal_verdict_label"
            elif corrected_calls:
                failure_reason = (
                    "extra_final_correction_tool_call_not_allowed")
            elif not corrected_has_report:
                failure_reason = "extra_final_correction_missing_report"
            elif corrected_conflict:
                failure_reason = (
                    "conflict_persisted_after_extra_final_correction")
            else:
                failure_reason = None
            resolved = failure_reason is None
            adopt_corrected = bool(
                corrected_legal and corrected_has_report and not corrected_calls
                and (resolved or corrected_conflict))
            if adopt_corrected:
                final_output = corrected_output
                model_candidate = corrected_candidate
                final_verdict["verdict"] = corrected_label
                final_verdict["verdict_status"] = "model_concluded"
                final_verdict["model_candidate"] = corrected_label
                if "local_manipulation" in corrected_fields:
                    final_verdict["local_manipulation"] = corrected_fields[
                        "local_manipulation"]
                elif corrected_candidate.get("local_manipulation") is not None:
                    final_verdict["local_manipulation"] = corrected_candidate[
                        "local_manipulation"]
                if "suspicious_regions" in corrected_fields:
                    final_verdict["suspicious_regions"] = corrected_fields[
                        "suspicious_regions"]
                if isinstance(corrected_candidate.get("primary_evidence"), list):
                    final_verdict["primary_evidence"] = list(
                        corrected_candidate.get("primary_evidence") or [])
                cert_value, cert_issues_after = certainty_issues(
                    corrected_candidate, corrected_label)
                final_verdict["certainty"] = cert_value
                tool_status_now = self._tool_status(
                    evidence_chain, measured_sources, failed_sources)
                measured_tools_now = [
                    item["tool"] for item in tool_status_now["measured"]]
                corrected_report = corrected_candidate.get("report") or ""
                report_norm, report_fixes_now = (
                    _normalize_measured_tool_status(
                        corrected_report, measured_tools_now))
                final_verdict["report"] = (
                    f"{tool_status_now['text']} {report_norm}"
                    if report_norm else tool_status_now["text"])
                if report_fixes_now:
                    final_verdict["tool_status_corrections"] = report_fixes_now
                final_verdict["conclusion"] = {
                    "source": ("extra_final_validation_correction"
                               if resolved else
                               "extra_final_validation_correction_failed"),
                    "calls": [name for name, _bbox in corrected_calls],
                    "calls_executed": False,
                    "verdict_parse": "ok",
                }
                final_joint_issues = list(corrected_joint_issues or [])
                final_joint_issues.extend(
                    f"certainty: {problem}"
                    for problem in cert_issues_after)
                cov_issues_new = coverage_issues(
                    corrected_candidate, corrected_output, evidence_chain,
                    list(self._experts), registry=self._capabilities,
                    overall_schema=True)
                cov_actionable_new = actionable_coverage(cov_issues_new)
                final_joint_issues.extend(
                    f"coverage: {issue.get('code')}: {issue.get('message')}"
                    for issue in cov_actionable_new)
                if final_joint_issues:
                    final_verdict["joint_verdict_issues"] = final_joint_issues
                else:
                    final_verdict.pop("joint_verdict_issues", None)
                if coverage_check_sent:
                    cov_status_after = (
                        "pass_after_correction" if not cov_actionable_new
                        else "failed")
                elif not cov_issues_new:
                    cov_status_after = "pass"
                elif not cov_actionable_new:
                    cov_status_after = "pass_with_candidates"
                else:
                    cov_status_after = "not_corrected"
                coverage_check = {
                    "status": cov_status_after,
                    "issues": (coverage_original_issues
                               if coverage_check_sent else cov_issues_new),
                    "feedback": coverage_feedback,
                    "original_output": coverage_original_output,
                    "corrected_output": (corrected_output
                                         if coverage_check_sent
                                         else coverage_corrected_output),
                    "remaining_issues": cov_issues_new,
                }
                final_verdict["coverage_check"] = coverage_check
                if self._last_check and cov_actionable_new:
                    final_verdict["last_check_unresolved"] = [{
                        "code": issue.get("code"),
                        "message": issue.get("message"),
                        "field": issue.get("field"),
                        "value": issue.get("value"),
                        "reason": "budget_exhausted",
                    } for issue in cov_actionable_new]
                elif not cov_actionable_new:
                    final_verdict.pop("last_check_unresolved", None)
                if certainty_check_sent or cert_issues_after:
                    certainty_check = {
                        "status": (
                            ("pass_after_correction"
                             if not cert_issues_after else "failed")
                            if certainty_check_sent else "not_corrected"),
                        "issues": (list(certainty_original_issues)
                                   if certainty_check_sent
                                   else list(cert_issues_after)),
                        "feedback": (certainty_feedback
                                     if certainty_check_sent else None),
                        "original_output": (certainty_original_output
                                            if certainty_check_sent else None),
                        "corrected_output": (corrected_output
                                             if certainty_check_sent else None),
                        "remaining_issues": list(cert_issues_after),
                    }
                    final_verdict["certainty_check"] = certainty_check
            final_labels_after = (
                final_verdict.get("verdict") if adopt_corrected
                else before_verdict)
            final_local_after = (
                final_verdict.get("local_manipulation") if adopt_corrected
                else before_local)
            verdict_validation_corrected = bool(resolved)
            verdict_validation_failed = not resolved
            verdict_validation_pending = False
            if verdict_validation_failed:
                final_verdict["verdict_validation_failure_reason"] = (
                    failure_reason)
            else:
                final_verdict.pop("verdict_validation_failure_reason", None)
            extra_check = {
                "turn": model_turn_count,
                "status": ("pass_after_correction" if resolved
                           else "failed"),
                "extra_final_only": True,
                "candidate_verdict": corrected_label,
                "candidate_local": effective_after_local,
                "previous_verdict": before_verdict,
                "previous_local": before_local,
                "reason": (failure_reason if failure_reason
                           else "local_tampered_overall_not_fake"),
                "trigger_reason": verdict_validation_extra_trigger_reason,
                "feedback": feedback,
            }
            verdict_validation_checks.append(extra_check)
            local_downgrade_after = bool(
                str(verdict_validation_original_local or "")
                .strip().lower() == "tampered"
                and str(final_local_after or "")
                .strip().lower() != "tampered")
            downgrade_audit_after = (
                _build_local_downgrade_audit(
                    original_output=verdict_validation_original_output,
                    original_verdict=verdict_validation_original_verdict,
                    original_local=verdict_validation_original_local,
                    final_output=final_output,
                    final_verdict=final_verdict,
                    final_local=final_local_after,
                    evidence_chain=evidence_chain)
                if local_downgrade_after else None)
            validation_status_final = (
                "pass_after_correction" if resolved else "failed")
            extra_block = {
                "used": True,
                "turn_count": int(verdict_validation_extra_turn_count),
                "trigger_reason": verdict_validation_extra_trigger_reason,
                "normal_turn_budget": int(turn_budget),
                "before": {
                    "verdict": before_verdict,
                    "local_manipulation": before_local,
                    "output": before_output,
                },
                "after": {
                    "verdict": final_labels_after,
                    "local_manipulation": final_local_after,
                    "output": corrected_output,
                },
                "corrected_output": corrected_output,
                "corrected_calls_requested": [
                    name for name, _bbox in corrected_calls],
                "corrected_calls_executed": False,
                "status": "resolved" if resolved else "failed",
                "failure_reason": failure_reason,
                "feedback": feedback,
            }
            final_verdict["verdict_validation"] = {
                "status": validation_status_final,
                "checks": list(verdict_validation_checks),
                "original_output": verdict_validation_original_output,
                "original_verdict": verdict_validation_original_verdict,
                "original_local": verdict_validation_original_local,
                "final_output": final_output,
                "final_verdict": final_labels_after,
                "final_local": final_local_after,
                "local_downgrade": local_downgrade_after,
                **({"local_downgrade_audit": downgrade_audit_after}
                   if downgrade_audit_after is not None else {}),
                "feedback": verdict_validation_feedback,
                "failure_reason": failure_reason,
                "trigger_reason": verdict_validation_trigger_reason,
                "extra_final_only": extra_block,
                "turn_accounting": _build_turn_accounting(
                    model_turn_count, turn_budget, expert_call_count,
                    verdict_validation_extra_turn_count,
                    trigger_reason=verdict_validation_trigger_reason,
                    extra_trigger_reason=(
                        verdict_validation_extra_trigger_reason),
                    validation_status=validation_status_final),
            }
            final_verdict["verdict_validation_failed"] = bool(
                verdict_validation_failed)
            final_verdict["turn_accounting"] = _build_turn_accounting(
                model_turn_count, turn_budget, expert_call_count,
                verdict_validation_extra_turn_count,
                trigger_reason=verdict_validation_trigger_reason,
                extra_trigger_reason=verdict_validation_extra_trigger_reason,
                validation_status=validation_status_final)
            if self._phase_active():
                self._phase_snapshot(
                    "extra_final_validation_correction", "formal_verdict",
                    reason=("resolved" if resolved else failure_reason),
                    phase="verdict",
                    extra={
                        "extra_final_only": True,
                        "extra_trigger_reason": (
                            verdict_validation_extra_trigger_reason),
                        "before": extra_block["before"],
                        "after": extra_block["after"],
                        "status": extra_block["status"],
                        "failure_reason": failure_reason,
                        "local_downgrade": local_downgrade_after,
                    })
        # §14.154 accounting is present on every deep local session so the
        # evaluation can separate investigation/verdict turns from the one
        # protocol correction turn.
        if (HALTING_POLICY == "v3" and self._request_mode == "deep"
                and self._has_local_capability()
                and isinstance(final_verdict, dict)):
            if "verdict_validation" in final_verdict:
                fv_payload = final_verdict["verdict_validation"]
                fv_status = fv_payload.get("status")
                if "turn_accounting" not in fv_payload:
                    fv_payload["turn_accounting"] = _build_turn_accounting(
                        model_turn_count, turn_budget, expert_call_count,
                        verdict_validation_extra_turn_count,
                        trigger_reason=verdict_validation_trigger_reason,
                        extra_trigger_reason=(
                            verdict_validation_extra_trigger_reason),
                        validation_status=fv_status)
                if "trigger_reason" not in fv_payload:
                    fv_payload["trigger_reason"] = (
                        verdict_validation_trigger_reason)
                if "extra_final_only" not in fv_payload:
                    fv_payload["extra_final_only"] = {
                        "used": bool(verdict_validation_extra_turn_count),
                        "turn_count": int(verdict_validation_extra_turn_count),
                        "trigger_reason": verdict_validation_extra_trigger_reason,
                    }
            if "turn_accounting" not in final_verdict:
                final_verdict["turn_accounting"] = _build_turn_accounting(
                    model_turn_count, turn_budget, expert_call_count,
                    verdict_validation_extra_turn_count,
                    trigger_reason=verdict_validation_trigger_reason,
                    extra_trigger_reason=verdict_validation_extra_trigger_reason,
                    validation_status=((final_verdict.get("verdict_validation")
                                        or {}).get("status")))
        # The controller is the sole writer of the compatibility field.  It
        # copies the adopted overall verdict into whole_image_generation for
        # every new deep session, including budget/conflict fallbacks.
        if self._request_mode == "deep" and isinstance(final_verdict, dict):
            final_verdict = finalise_overall_truth(final_verdict)

        # §14.136 independent read-only candidate/review audit.  It reads
        # already collected evidence/review/round records only and never
        # changes model input, closing rules, permissions or final labels.
        audit_payload = None
        if (self._request_mode == "deep" and HALTING_POLICY == "v3"
                and isinstance(final_verdict, dict)):
            audit_candidates = (
                candidate_history or _latest_candidate_regions(evidence_chain))
            local_measured_now = any(
                token.get("capability") == "local_manipulation"
                and token.get("status", "measured") != "failed"
                for token in evidence_chain)
            callable_local_now = [
                self._tool_id(source) for source in self._experts
                if self._capability_key(source) == "local_manipulation"
                and source not in measured_sources
                and source not in failed_sources]
            final_local_now = str(
                final_verdict.get("local_manipulation") or "")
            unfinished_now = bool(
                not local_measured_now
                and final_local_now in ("Uncertain", "Not tampered", ""))
            reason_raw_now = None
            if unfinished_now:
                reason_raw_now = {
                    "verdict": final_verdict.get("verdict"),
                    "local_manipulation": final_verdict.get(
                        "local_manipulation"),
                    "reasoning": Parser.parse_reasoning(final_output) or "",
                    "synthesis": (model_candidate.get("synthesis")
                                  or final_verdict.get("synthesis") or ""),
                    "report": (model_candidate.get("report")
                               or final_verdict.get("report") or ""),
                }
            audit_payload = _build_candidate_adoption_audit(
                final_output=final_output,
                final_verdict=final_verdict,
                evidence_chain=evidence_chain,
                candidates=audit_candidates,
                verdict_rounds=audit_verdict_rounds,
                review_rounds=review_protocol_rounds,
                model_candidate=model_candidate,
                local_investigation={
                    "local_capability_measured": local_measured_now,
                    "callable_local_tools_at_close": callable_local_now,
                    "unfinished_local_investigation_direct_close": (
                        unfinished_now),
                    "direct_close_reason_raw": reason_raw_now,
                },
            )
            review_audit = {
                "schema": "deep_review_action_permission_audit/1",
                "rounds": audit_payload.get("review_rounds") or [],
                "permission_refusals": list(review_permission_refusals),
                "summary": {
                    "review_rounds_total": audit_payload["summary"].get(
                        "review_rounds_total"),
                    "review_rounds_allowing_retest": audit_payload[
                        "summary"].get("review_rounds_allowing_retest"),
                    "review_rounds_rewrite_only": audit_payload[
                        "summary"].get("review_rounds_rewrite_only"),
                    "review_rounds_with_model_retest": audit_payload[
                        "summary"].get("review_rounds_with_model_retest"),
                    "permission_refusals": len(review_permission_refusals),
                },
            }
            final_verdict["candidate_adoption_audit"] = audit_payload
            final_verdict["review_action_permission_audit"] = review_audit

        # §14.141 Independent post-verdict synthesis.  Only deep mode with a
        # local capability triggers it; fast mode never calls this interface.
        synthesis_stage = None
        investigation_stage = None
        if (self._request_mode == "deep"
                and self._has_local_capability()
                and isinstance(final_verdict, dict)):
            investigation_elapsed_s = round(
                time.perf_counter() - run_started, 3)
            synthesis_record, synthesis_text = self._run_independent_synthesis(
                image_path, final_output, final_verdict, evidence_chain,
                measured_sources, failed_sources, halting_reason)
            total_elapsed_s = round(time.perf_counter() - run_started, 3)
            synthesis_elapsed_s = float(
                synthesis_record.get("elapsed_s") or 0.0)
            timing = {
                "investigation_elapsed_s": investigation_elapsed_s,
                "synthesis_elapsed_s": synthesis_elapsed_s,
                "total_elapsed_s": total_elapsed_s,
                "end_to_end_elapsed_s": total_elapsed_s,
            }
            synthesis_record["investigation_elapsed_s"] = investigation_elapsed_s
            synthesis_record["synthesis_elapsed_s"] = synthesis_elapsed_s
            synthesis_record["total_elapsed_s"] = total_elapsed_s
            synthesis_record["timing"] = dict(timing)
            # Write the independent report into the existing public field; the
            # frozen verdict/local/certainty/report/regions remain untouched.
            final_verdict["synthesis"] = synthesis_text
            final_verdict["independent_synthesis"] = synthesis_record
            record_status = synthesis_record.get("status")
            if record_status == "completed":
                check_status = "pass"
            elif record_status == "skipped_invalid_verdict":
                check_status = "skipped_invalid_verdict"
            else:
                check_status = "failed"
            synthesis_check = {
                "status": check_status,
                "stage": "independent_post_verdict",
                "independent": True,
                "feedback": None,
                "original_output": None,
                "remaining_missing": not bool(synthesis_text),
                **({"reason": (synthesis_record.get("failure_reason")
                               or synthesis_record.get("skipped_reason"))}
                   if (synthesis_record.get("failure_reason")
                       or synthesis_record.get("skipped_reason")) else {}),
            }
            final_verdict["synthesis_check"] = synthesis_check
            final_verdict["stage_timing"] = dict(timing)
            input_stats = dict(synthesis_record.get("input_stats") or {})
            gen_stats = dict(synthesis_record.get("generation_stats") or {})
            synthesis_stage = {
                "schema": SYNTHESIS_SCHEMA,
                "status": record_status,
                "failure_reason": synthesis_record.get("failure_reason"),
                "elapsed_s": synthesis_elapsed_s,
                "max_new_tokens": SYNTHESIS_MAX_NEW_TOKENS,
                "input_tokens": (input_stats.get("input_tokens")
                                 if input_stats.get("input_tokens") is not None
                                 else gen_stats.get("prompt_tokens")),
                "generated_tokens": gen_stats.get("generated_tokens"),
                "truncated": gen_stats.get("truncated"),
                "images_attached": synthesis_record.get("images_attached"),
                "call_attempts": synthesis_record.get("call_attempts"),
                "retry_count": synthesis_record.get("retry_count"),
                "parser_protocol_used": False,
                "frozen_fields_preserved": synthesis_record.get(
                    "frozen_fields_preserved"),
                "evidence_chain_preserved": synthesis_record.get(
                    "evidence_chain_preserved"),
            }
            investigation_calls = self._model_log().get("model_calls") or []
            inv_gen = [call.get("generation_stats") or {}
                       for call in investigation_calls]
            inv_inputs = [call.get("input_stats") or {}
                          for call in investigation_calls]
            investigation_stage = {
                "elapsed_s": investigation_elapsed_s,
                "model_call_attempts": len(investigation_calls),
                "generated_tokens": sum(
                    int(stats.get("generated_tokens") or 0)
                    for stats in inv_gen),
                "input_tokens": sum(
                    int(stats.get("input_tokens") or 0)
                    for stats in inv_inputs),
                "format_retries": sum(
                    int(call.get("attempt") or 0) > 0
                    for call in investigation_calls),
                "truncated_calls": sum(
                    bool(stats.get("truncated")) for stats in inv_gen),
            }

        # §14.145 final investigation-state snapshot and independent
        # abstention-reason audit.  These are recorded separately from
        # final_verdict labels and never affect prompts/labels/flow.
        fv_for_state = final_verdict or {}
        validation_for_state = fv_for_state.get("verdict_validation") or {}
        validation_budget = any(
            isinstance(chk, dict) and chk.get("reason") == "budget_exhausted"
            for chk in (validation_for_state.get("checks") or []))
        last_check_budget = any(
            isinstance(item, dict) and item.get("reason") == "budget_exhausted"
            for item in (fv_for_state.get("last_check_unresolved") or []))
        budget_exhausted_final = bool(
            halting_reason == HaltingChecker.BUDGET_EXHAUSTED
            or validation_budget or last_check_budget)
        format_failure_final = bool(
            fv_for_state.get("verdict_status") == "no_parseable_conclusion"
            or fv_for_state.get("verdict_validation_failed")
            or halting_reason in ("format_failure", "loop_protection"))
        investigation_tracker.record_termination(
            halting_reason or None,
            turn=model_turn_count,
            verdict_status=fv_for_state.get("verdict_status"),
            format_failure=format_failure_final,
            budget_exhausted=budget_exhausted_final,
            details={
                "protocol_violations": protocol_violations,
                "format_failure_turns": format_failure_turns,
                "invalid_action_turns": invalid_action_turns,
                "verdict_validation_failed": bool(
                    fv_for_state.get("verdict_validation_failed")),
            },
        )
        if self._phase_active():
            rt = self._phase_runtime
            rt["model_turn_count"] = model_turn_count
            rt["expert_call_count"] = expert_call_count
            rt["termination_reason"] = halting_reason or None
            rt["budget_exhausted"] = bool(budget_exhausted_final)
            final_forced = bool(
                budget_exhausted_final or format_failure_final
                or fv_for_state.get("verdict_validation_failed")
                or not fv_for_state.get("verdict_status"))
            self._phase_snapshot(
                "final_closure", "final_closure",
                reason=(halting_reason or (
                    "model_concluded"
                    if fv_for_state.get("verdict_status") else None)),
                phase=rt.get("phase", "investigation"),
                forced_closure=final_forced,
                budget_exhausted=budget_exhausted_final,
                extra={
                    "closed": True,
                    "final_phase": rt.get("phase", "investigation"),
                    "final_verdict": fv_for_state.get("verdict"),
                    "final_local_manipulation": fv_for_state.get(
                        "local_manipulation"),
                    "verdict_status": fv_for_state.get("verdict_status"),
                    "evidence_count": len(evidence_chain),
                    "evidence_ids": [
                        token.get("evidence_id")
                        for token in evidence_chain
                        if token.get("evidence_id")],
                })
        investigation_snapshot = investigation_tracker.snapshot(
            budget_exhausted=budget_exhausted_final,
            termination_reason=halting_reason or None,
            turn=model_turn_count,
            evidence_chain=evidence_chain,
            measured_sources=measured_sources,
            failed_sources=failed_sources,
        )
        if self._phase_active():
            investigation_snapshot["phase"] = self._phase_runtime.get(
                "phase", "investigation")
        state_reasoning = Parser.parse_reasoning(final_output or "") or ""
        state_report = (fv_for_state.get("report") or "")
        if not state_report:
            parsed_for_state = Parser.parse_verdict(final_output or "") or {}
            state_report = parsed_for_state.get("report") or ""
        phase_protocol = None
        if self._phase_active():
            phase_protocol = self._phase_finalize_protocol(
                final_verdict=final_verdict, model_turn_count=model_turn_count)
        abstention_audit = classify_abstention_reasons(
            overall_label=fv_for_state.get("verdict"),
            local_label=fv_for_state.get("local_manipulation"),
            investigation_state=investigation_snapshot,
            verdict_status=fv_for_state.get("verdict_status"),
            verdict_validation_failed=bool(
                fv_for_state.get("verdict_validation_failed")),
            halting_reason=halting_reason or None,
            budget_exhausted=budget_exhausted_final,
            format_failure=format_failure_final,
            model_reasoning=state_reasoning,
            model_report=state_report,
            objective_context={
                "format_failure_turns": format_failure_turns,
                "invalid_action_turns": invalid_action_turns,
                "protocol_violations": protocol_violations,
                "termination_reason": halting_reason or None,
            },
            last_check_unresolved=fv_for_state.get("last_check_unresolved") or [],
            failed_tool_calls=list(failed_tool_calls),
        )

        # 6. Finalise SFT data with observable counters
        v3_signals = None
        if HALTING_POLICY == "v3":
            v3_signals = {
                "repeated_action_turns": repeated_action_turns,
                "invalid_action_turns": invalid_action_turns,
                "format_failure_turns": format_failure_turns,
                "model_label": (final_verdict or {}).get("model_candidate"),
            }
            # 参考派生信号只在真算了参考时记录（阶段 4.2）：不写 None，
            # 免得读者以为"算了但没算出来"。
            if self._uses_reference:
                reference = (final_verdict or {}).get("reference") or {}
                v3_signals["advisory_notes"] = list(reference.get("advisory") or [])
                v3_signals["reference_recommendation"] = reference.get("recommendation")
        tool_bindings = {
            call_id: {
                "expert": source_name,
                "capability": self._capability_key(source_name),
            }
            for call_id, source_name in sorted(self._expert_by_call.items())
        }
        counters = self._build_counters(
            model_turn_count, expert_call_count,
            suppressed_duplicate_count, evidence_chain,
            skipped_duplicate_calls=skipped_duplicate_calls,
            policy_decision=policy_decision,
            available_experts=list(self._experts),
            available_tools=sorted(self._expert_by_call),
            tool_bindings=tool_bindings,
            evidence_check=evidence_check,
            conclusion=(final_verdict or {}).get("conclusion"),
            v3_signals=v3_signals,
            protocol_violations=protocol_violations,
            unavailable_tool_calls=list(unavailable_tool_calls),
            failed_tool_calls=list(failed_tool_calls),
            preclose_checks=list(preclose_checks),
            fast_real_guard=self._fast_real_guard,
            fast_real_guard_checks=list(real_guard_checks),
            fast_real_review=("fixed" if self._request_mode == "fast" else None),
            last_check=self._last_check,
            last_check_checks=list(last_check_checks),
            closing_consistency_checks=list(closing_consistency_checks),
            local_followup_hints=list(local_followup_hints),
            fast_local_evidence_hints=list(fast_local_evidence_hints),
            deep_local_evidence_hints=list(deep_local_evidence_hints),
            candidate_followup_hints=list(candidate_followup_hints),
            local_explanation_checks=list(local_explanation_checks),
            untried_experts=list(untried_experts),
            failed_experts=list(failed_experts),
            untried_tools=[self._tool_id(source) for source in untried_experts],
            failed_tools=[self._tool_id(source) for source in failed_experts],
            abstention_cited_untried_expert=list(abstention_cited_untried_expert),
            abstention_cited_untried_tool=[
                self._tool_id(source)
                for source in abstention_cited_untried_expert],
            condition=self._condition,
            verdict_status=(final_verdict or {}).get("verdict_status"),
            verdict_label=(final_verdict or {}).get("verdict"),
            reference_fields=self._uses_reference,
            synthesis_stage=synthesis_stage,
            investigation_stage=investigation_stage,
        )
        counters["request_mode"] = self._request_mode
        if isinstance(final_verdict, dict) and final_verdict.get(
                "turn_accounting"):
            counters["turn_accounting"] = copy.deepcopy(
                final_verdict.get("turn_accounting"))
            counters["verdict_validation"] = copy.deepcopy(
                final_verdict.get("verdict_validation"))
        counters["investigation_state"] = investigation_snapshot
        counters["global_investigation"] = investigation_snapshot.get(
            "global_investigation")
        counters["local_investigation"] = investigation_snapshot.get(
            "local_investigation")
        counters["abstention_reasons"] = abstention_audit
        if phase_protocol is not None:
            counters["phase_protocol"] = phase_protocol
            counters["phase"] = self._phase_runtime.get("phase", "investigation")
            counters["investigation_snapshots"] = copy.deepcopy(
                self._phase_runtime["snapshots"])
            counters["finish_investigation"] = copy.deepcopy(
                self._phase_runtime["finish_events"])
        if audit_payload is not None:
            counters["candidate_adoption_audit"] = audit_payload
            counters["review_action_permission_audit"] = final_verdict.get(
                "review_action_permission_audit")
        self._logger.finalize_sft(
            final_verdict, model_turn_count, halting_reason, counters=counters,
            # 模型侧的原始记录：每次调用的提示原文与统计、被格式校验拒掉的尝试、
            # 以及初始 system prompt 原文。客户端不支持就写空——空即"未记录"。
            model_log=self._model_log(),
        )
        sft_path = self._logger.save_sft()

        return {
            "session_id": self._logger.session_id,
            "image_path": image_path,
            "ground_truth": ground_truth,
            "request_mode": self._request_mode,
            "final_verdict": final_verdict,
            "total_steps": model_turn_count,       # legacy alias (deprecated)
            "model_turn_count": model_turn_count,
            "expert_call_count": expert_call_count,
            "unique_evidence_count": len(evidence_chain),
            "suppressed_duplicate_count": suppressed_duplicate_count,
            "skipped_duplicate_calls": skipped_duplicate_calls,
            "weighted_cost": counters["weighted_cost"],
            "halting_reason": halting_reason,
            **({"turn_accounting": copy.deepcopy(
                    final_verdict.get("turn_accounting"))}
               if isinstance(final_verdict, dict)
               and final_verdict.get("turn_accounting") else {}),
            "evidence_chain": evidence_chain,
            "conversation": conversation,
            "sft_data_path": sft_path,
            "investigation_state": investigation_snapshot,
            "global_investigation": investigation_snapshot.get(
                "global_investigation"),
            "local_investigation": investigation_snapshot.get(
                "local_investigation"),
            "abstention_reasons": abstention_audit,
            **({"phase_protocol": phase_protocol,
                "phase": self._phase_runtime.get("phase", "investigation"),
                "investigation_snapshots": copy.deepcopy(
                    self._phase_runtime["snapshots"]),
                "finish_investigation": copy.deepcopy(
                    self._phase_runtime["finish_events"])}
               if phase_protocol is not None else {}),
            **({"independent_synthesis": final_verdict.get("independent_synthesis")}
               if (final_verdict or {}).get("independent_synthesis") else {}),
            **({"stage_timing": final_verdict.get("stage_timing")}
               if (final_verdict or {}).get("stage_timing") else {}),
        }

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _attach_joint_fields(self, verdict: dict, evidence_chain=None) -> dict:
        """Carry the new overall-truth/local fields through fallback paths.

        The model no longer writes ``whole_image_generation``; the controller
        fills it from the adopted overall verdict.  This helper is used by the
        budget/conflict fallback conclusions as well as the normal close.
        """
        if (self._request_mode != "deep"
                or not self._has_local_capability()
                or not isinstance(verdict, dict)):
            return verdict
        fields, issues = extract_overall(
            verdict,
            evidence_ids=[token.get("evidence_id")
                          for token in (evidence_chain or [])
                          if token.get("evidence_id")],
        )
        if not fields:
            issues.append("overall/local fields missing from the conclusion")
        verdict.update(fields)
        if issues:
            verdict["joint_verdict_issues"] = issues
        return finalise_overall_truth(verdict)

    def _save_artifact(self, image, evidence_id: str, name: str) -> Optional[str]:
        """
        Persist an evidence artifact (region crop or expert visualization).

        Returns the project-relative artifact path, or None when saving fails
        (artifact persistence must never break the analysis loop).
        """
        session_id = self._logger.session_id
        if not session_id or image is None or getattr(image, "size", 0) == 0:
            return None
        rel_path = os.path.join(
            "traces", "evidence", session_id, f"{name}_{evidence_id}.png"
        )
        abs_path = os.path.join(PROJECT_ROOT, rel_path)
        if ImageUtils.save_image(abs_path, image):
            return rel_path.replace(os.sep, "/")
        return None

    @staticmethod
    def _calibration_block(calibration: Optional[dict]) -> Optional[dict]:
        """
        Which mapping produced this token's probability, and where it was fitted.

        The numbers travel with their origin: a reader of the trace (or of the
        SFT sample built from it) must be able to tell an A-group mapping from
        something fitted on the group it is being judged on.  None when the
        lookup returned nothing — absent means "no mapping", not "unknown".
        """
        if not calibration:
            return None
        provenance = calibration.get("provenance") or {}
        metadata = calibration.get("condition_metadata") or {}
        return {
            "table": "calibration/reliability_table.json",
            "fitted_on": provenance.get("fitted_on"),
            "mapping": provenance.get("mapping"),
            "sources": provenance.get("sources"),
            "samples": provenance.get("samples"),
            "split_hash": provenance.get("split_hash"),
            "weights_sha256": provenance.get("weights_sha256"),
            # The mapping stays a pooled quantile lookup; only the *weight* is
            # per format.  Saying that here keeps "per-format calibration"
            # from being read into the probabilities (§4.17 acceptance).
            "mapping_scope": "pooled_quantile_bins",
            "weight_basis": metadata.get("weight_basis"),
            "weight": metadata.get("weight"),
            "condition": metadata.get("condition"),
        }

    def _expert_weights(self) -> Dict[str, float]:
        """
        Measured decision weight per registered expert (G3-c).

        The calibration table's polarity-corrected separation is what the
        expert can still tell apart after every confound G2-b could remove;
        experts without a measurement get no weight, so the policy will not
        pay for calling them.
        """
        if not self._uses_reference:
            # v3 不预计收益，也就不必读校准表：没有读者。
            return {}
        separations: Dict[str, Optional[float]] = {}
        for source_name in self._experts:
            entry = None
            if self._reliability_table is not None:
                entry = self._reliability_table.expert_entry(source_name)
            if entry is None:
                separations[source_name] = None
                continue
            # The format's own measured separation when it is known (A2).
            separations[source_name] = self._reliability_table.weight_of(
                entry, self._condition)[0]
        return HaltingPolicyV2.expert_weights(separations)

    def _only_whole_measurement(self, evidence_chain: List[dict]) -> bool:
        """True when every valid measurement is whole-image origin.

        The fast evidence check fires only when PROBE is the sole valid
        measurement: a valid local return already answers the local question,
        and a strong PROBE reading is not a low-score Real premise.
        """
        valid = [token for token in evidence_chain
                 if token.get("status", "measured") != "failed"]
        if not valid:
            return False
        capabilities = [self._capability_key(token.get("source"))
                        for token in valid]
        if any(cap == "local_manipulation" for cap in capabilities):
            return False
        return all(cap == "whole_image_origin" for cap in capabilities)

    def _fast_local_evidence_note(self, evidence_chain: List[dict],
                                  source: str) -> Optional[dict]:
        """Fast-only note tying the returned candidates to the local question.

        It reuses the candidates already built from the delivered maps; no
        expert is called, no mask or ground truth is read, and no label is
        supplied.  The model still answers with one action.
        """
        token = next(
            (item for item in reversed(evidence_chain)
             if item.get("source") == source
             and item.get("status", "measured") != "failed"),
            None)
        if token is None:
            return None
        candidates = [
            item for item in (token.get("candidate_regions") or [])
            if isinstance(item, dict) and _candidate_is_local(item)]
        if not candidates:
            return None
        top = candidates[0]
        bbox = top.get("bbox_normalized_1000")
        sources = "、".join(
            str(item) for item in (top.get("sources") or [])) or "未知"
        mean = top.get("mean_response")
        reliability = top.get("reliability")
        area = top.get("area_fraction")
        mean_text = f"{float(mean):.3f}" if isinstance(mean, (int, float)) else "不可用"
        reliability_text = (
            f"{float(reliability):.3f}"
            if isinstance(reliability, (int, float)) else "不可用")
        area_text = (
            f"{float(area) * 100:.1f}%"
            if isinstance(area, (int, float)) else "未知")
        candidate_text = (
            f"{top.get('candidate_id') or '候选'}（bbox {bbox}，来源 {sources}，"
            f"平均响应 {mean_text}，同区可靠性 {reliability_text}，"
            f"高响应面积 {area_text}）")
        if len(candidates) > 1:
            candidate_text += f"；另有 {len(candidates) - 1} 个较小候选"
        note = (
            "[System: 快判局部证据提示：本次 `"
            + self._tool_id(source)
            + "` 返回主要候选 " + candidate_text + "。请结合原图说明该热区"
            "对应什么内容、这份证据是否支持局部编辑，再按协议只输出一个"
            "动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有"
            "能解释该响应的具体同区反证，一位专家足以支持总体 Fake；局部"
            "编辑可能肉眼难以察觉，不必指出具体改了什么或用了什么方法。"
            "低 PROBE 只支持拍摄来源，不影响局部编辑判断。"
            "若要排除强响应，"
            "必须指出原图中具体哪个结构能解释热区的位置、形状和覆盖范围；"
            "“画面自然”“没看见接缝”或仅猜测阴影、纹理、压缩不足以排除。"
            "PIM 按热图与对应内容判断；两位局部专家在同一区域响应可作为"
            "额外支持。证据有具体歧义时，由你决定补测或提交 Uncertain。]")
        return {
            "note": note,
            "source": source,
            "tool": self._tool_id(source),
            "candidate_id": top.get("candidate_id"),
            "bbox_normalized_1000": bbox,
            "sources": list(top.get("sources") or []),
            "mean_response": mean,
            "reliability": reliability,
            "area_fraction": area,
            "other_candidates": max(0, len(candidates) - 1),
        }

    def _deep_local_evidence_note(self, evidence_chain: List[dict],
                                  source: str, *,
                                  phase: Optional[str] = None) -> Optional[dict]:
        """One deep local return, with own/other candidate attribution.

        PIM is often called after TruFor.  The candidate list attached to the
        PIM token is merged, so its first candidate may belong only to TruFor.
        This note therefore separates the current expert's own candidates from
        previously measured experts' candidates.  Same-region wording is only
        emitted when the two own hotspots actually intersect.
        """
        token = next(
            (item for item in reversed(evidence_chain)
             if item.get("source") == source
             and item.get("status", "measured") != "failed"),
            None)
        if token is None:
            return None
        tool_id = self._tool_id(source)
        display = {"pim": "PIM", "trufor": "TruFor"}.get(
            tool_id, str(tool_id).upper())

        def display_for(expert: str) -> str:
            return {"pim": "PIM", "trufor": "TruFor"}.get(
                expert, str(expert).upper())

        visible = EvidenceTokenizer.model_visible(
            token, request_mode="deep")
        candidates = [
            item for item in (visible.get("candidate_regions") or [])
            if isinstance(item, dict) and _candidate_is_local(item)]
        own = [item for item in candidates if item.get("own_evidence")]
        other_in_token = [
            item for item in candidates if item.get("other_expert_only")]
        candidate_status = visible.get("candidate_status") or {}

        def fmt(item: dict, expert: str) -> str:
            per_source = item.get("per_source") or {}
            data = per_source.get(expert) or {}
            bbox = (data.get("bbox_normalized_1000")
                    or item.get("bbox_normalized_1000"))
            mean = data.get("mean_response")
            if mean is None:
                mean = item.get("mean_response")
            mean_band = (data.get("mean_response_band")
                         or item.get("mean_response_band"))
            area = data.get("area_fraction")
            if area is None:
                area = item.get("area_fraction")
            head = (f"{item.get('candidate_id') or '候选'} · "
                    f"{display_for(expert)}")
            parts = []
            if isinstance(mean, (int, float)):
                parts.append(f"响应 {float(mean):.3f}"
                             f"（{mean_band or '未分档'}）")
            else:
                parts.append("响应 不可用")
            if expert == "trufor":
                reliability = data.get("reliability")
                if reliability is None:
                    reliability = item.get("reliability")
                reliability_band = (data.get("reliability_band")
                                    or item.get("reliability_band"))
                if isinstance(reliability, (int, float)):
                    parts.append(f"同区可靠性 {float(reliability):.3f}"
                                 f"（{reliability_band or '未分档'}）")
                else:
                    parts.append("同区可靠性 不可用")
            parts.append(f"bbox {bbox}")
            if isinstance(area, (int, float)):
                parts.append(f"占全图 {float(area) * 100:.1f}%")
            if expert == "pim":
                position = (data.get("position_hint")
                            or item.get("position_hint"))
                if position:
                    parts.append(f"位置 {position}")
            return head + "：" + "，".join(parts)

        image_line = ""
        if tool_id == "trufor":
            raw = token.get("raw_metric")
            image_band = (visible.get("score") or {}).get("band_note")
            if isinstance(raw, (int, float)) and image_band:
                image_line = (f"本次 `trufor` 图级异常分数 "
                              f"{float(raw):.4f}（{image_band}）。")
        elif tool_id == "pim":
            image_line = "PIM 无图级分数、无独立可靠性图。"

        if not own:
            other_text = ""
            if other_in_token:
                other = other_in_token[0]
                other_expert = next(
                    (expert for expert in (other.get("sources") or [])
                     if expert != tool_id), "其他专家")
                other_text = (
                    " 现有候选 " + fmt(other, other_expert)
                    + " 属于已测的其他专家，不能算作 "
                    + f"{display} 的确认。")
            else:
                other_text = " 当前没有该专家自己的高响应候选。"
            if tool_id == "pim":
                status_line = (
                    " PIM 未在该区域提供佐证（若本次未指定请求框，表示 PIM "
                    "未形成自有高响应候选，具体请求框/此前候选区域响应见 "
                    "pim_region_check；PIM 未确认仅表示缺少第二位专家的同区"
                    "支持，不能据此直接否定或降级 TruFor 的可靠独立证据）。"
                    "已有 TruFor 证据仍按其区域响应和同区可靠性判断；强响应"
                    "且高可靠性、无具体同区反证时可直接支持局部 Tampered。")
            elif tool_id == "trufor":
                status_line = (
                    " TruFor 未在该区域提供佐证。已有 PIM 证据仍按其区域"
                    "响应判断。")
            else:
                status_line = (
                    f" {display} 未在该区域提供佐证；已有其他局部专家的"
                    "证据仍按其区域响应判断。")
            note = (
                "[System: 深判局部证据提示：本次 `"
                + tool_id
                + "` 已测。"
                + other_text
                + status_line
                + "]")
            return {
                "note": note,
                "source": source,
                "tool": tool_id,
                "candidate_id": None,
                "bbox_normalized_1000": None,
                "sources": [],
                "mean_response": None,
                "reliability": None,
                "area_fraction": None,
                "other_candidates": len(other_in_token),
                "candidate_status": candidate_status.get("status"),
                "followup_candidates": [],
                "followup_candidate_ids": [],
            }

        top = own[0]
        bbox = top.get("bbox_normalized_1000")
        parts = [f"本次 `{tool_id}` 返回主要候选（本专家自有）"
                 f"{fmt(top, tool_id)}。"]
        if len(own) > 1:
            parts.append(f"另有 {len(own) - 1} 个自有候选。")

        # Cross-expert candidates that are present in this merged candidate.
        per_source = top.get("per_source") or {}
        cross_experts = [
            expert for expert in per_source if expert != tool_id]
        overlap_iou = top.get("cross_expert_overlap_iou")
        if cross_experts:
            for expert in cross_experts:
                parts.append(fmt(top, expert) + "。")
            if isinstance(overlap_iou, (int, float)) and overlap_iou > 0:
                overlap_bbox = top.get("cross_expert_overlap_bbox")
                parts.append(
                    "两位专家的自有热区实际相交，mask IoU "
                    f"{float(overlap_iou):.3f}"
                    + (f"，交叠 bbox {overlap_bbox}" if overlap_bbox else "")
                    + "；可作为同区响应。")
            else:
                parts.append(
                    "当前候选没有记录到与上述专家的同区 mask 交叠，不能"
                    "写成同区共同支持。")
        else:
            # The current token may only carry its own candidate; look for
            # another measured local expert's own candidate in the chain.
            other_own = []
            for other_token in evidence_chain:
                if other_token is token:
                    continue
                if other_token.get("status") == "failed":
                    continue
                if self._capability_key(other_token.get("source")) != \
                        "local_manipulation":
                    continue
                other_tool = self._tool_id(other_token.get("source"))
                other_visible = EvidenceTokenizer.model_visible(
                    other_token, request_mode="deep")
                for item in other_visible.get("candidate_regions") or []:
                    if not isinstance(item, dict):
                        continue
                    if other_tool in (item.get("sources") or []):
                        other_own.append((other_tool, item))
                        break
            if other_own:
                other_tool, other_item = other_own[0]
                parts.append(
                    f"此前已测 {display_for(other_tool)} 的自有候选："
                    + fmt(other_item, other_tool) + "。")
                if isinstance(overlap_iou, (int, float)) and overlap_iou > 0:
                    parts.append(
                        "两位专家的自有热区实际相交，mask IoU "
                        f"{float(overlap_iou):.3f}；可作为同区响应。")
                else:
                    parts.append(
                        "当前候选没有记录到与该候选的同区 mask 交叠，不能"
                        "写成同区共同支持。")
            else:
                parts.append(
                    "本次没有其他已测局部专家的自有候选，不能声称两位同区。")

        # Keep the existing review-return candidate merge.  It is a new or
        # updated candidate, not a second confirmation of the main one.
        followup = token.get("candidate_followup_hint") or {}
        followup_candidates = [
            item for item in (followup.get("candidates") or [])
            if isinstance(item, dict)]
        new_followup = [
            item for item in followup_candidates
            if not (item.get("candidate_id") == top.get("candidate_id")
                    and item.get("bbox_normalized_1000") == bbox)]
        if followup_candidates and not new_followup:
            parts.append("本次为复核后返回，主要候选同上。")
        elif new_followup:
            review_parts = []
            for item in new_followup:
                item_sources = "/".join(
                    str(value) for value in (item.get("sources") or [])) or "未知"
                item_mean = item.get("mean_response")
                item_reliability = item.get("reliability")
                review_parts.append(
                    f"{item.get('candidate_id')}（bbox "
                    f"{item.get('bbox_normalized_1000')}，来源 {item_sources}，"
                    f"平均响应 {item_mean if isinstance(item_mean, (int, float)) else '不可用'}，"
                    f"同区可靠性 {item_reliability if isinstance(item_reliability, (int, float)) else '不可用'}）")
            parts.append(
                "复核后新增/更新候选：" + "；".join(review_parts)
                + "。这些候选只是证据引用，不是标签；仍按上述同区证据原则"
                "判断，不要求两位专家同时响应。")

        pim_check = token.get("pim_region_check") if tool_id == "pim" else None
        if isinstance(pim_check, dict):
            req = pim_check.get("requested_region")
            if isinstance(req, dict):
                parts.append(
                    "PIM 请求区域"
                    + (f"（对应候选 {req.get('candidate_id')}）"
                       if req.get("candidate_id") else "（未匹配已投递候选）")
                    + f" bbox {req.get('bbox')} 内实际响应：mean "
                    f"{req.get('mean_response')}、peak {req.get('peak_response')}、"
                    f"高响应占比 {req.get('high_response_fraction')}"
                    f"（{req.get('high_response_pixels')} px）；"
                    f"same_region_support={str(bool(req.get('same_region_support'))).lower()}"
                    f"（{req.get('same_region_support_basis')}）。")
            else:
                priors = pim_check.get("prior_candidate_regions") or []
                if priors:
                    prior_text = "；".join(
                        f"{item.get('candidate_id')} bbox {item.get('bbox')} "
                        f"mean {item.get('mean_response')} / peak "
                        f"{item.get('peak_response')} / 高响应占比 "
                        f"{item.get('high_response_fraction')}（source="
                        f"{item.get('source')}，same_region_support="
                        f"{str(bool(item.get('same_region_support'))).lower()}）"
                        for item in priors)
                    parts.append(
                        "本次 PIM 调用未指定请求区域，不虚构 requested_region；"
                        "以下 PIM 响应位于此前已投递的 TruFor 候选区域，来源标记为 "
                        "prior_trufor_candidate，不是模型本次请求框：" + prior_text + "。")
                else:
                    parts.append(
                        "本次 PIM 调用未指定请求区域，且此前没有已投递局部候选；"
                        "requested_region 为空，不虚构请求区域。")
            independent = pim_check.get("independent_candidates") or []
            if independent:
                parts.append(
                    "PIM 在其他位置发现的独立候选：" + "、".join(str(x) for x in independent)
                    + "；它们与请求区域/此前候选不同区，必须分别评价，不能写成"
                    "同区共同支持。请明确回答两点：PIM 是否支持原来的局部疑点，"
                    "以及 PIM 是否在其他位置发现了独立异常。若该独立候选响应"
                    "有效、覆盖 TruFor 未覆盖区域或提供更合理的候选范围，可据此"
                    "更新最终 bbox/候选选择，不要求始终沿用 TruFor 主候选或第一位"
                    "专家的主候选；若 PIM 未在请求区域复现，也不直接否定 TruFor "
                    "的可靠独立证据。")
            else:
                parts.append("PIM 没有在其他位置形成独立候选。")
            actual = pim_check.get("actual_high_response") or {}
            if actual:
                parts.append(
                    "PIM 全图实际高响应：has_high_response="
                    f"{str(bool(actual.get('has_high_response'))).lower()}，"
                    f"bbox={actual.get('bbox_normalized_1000')}，"
                    f"peak={actual.get('peak_response')}。")

        parts.append(
            "空间引用与融合规则（三类区域必须分开）：requested region = 你调用专家时"
            "给出的请求 bbox；detected candidate = 专家实际检测到高响应的候选"
            "（candidate_id/bbox/per_source）；final suspicious region = 你最终在 "
            "verdict suspicious_regions 输出的 bbox。若请求区域响应低而专家在其他位置"
            "发现高响应，请分别说明两区域；可转向专家新发现区域但需说明转移理由。"
            "每个局部判断只引用与该区域实际对应的专家证据；多位专家只有空间上支持"
            "同一内容或同一编辑事件时才可作为相互印证；不同区域高响应不能直接叠加为"
            "同区域强证据；单专家充分证据可独立成立；若你看到视觉异常但对应区域专家"
            "实测不支持，请区分视觉观察与工具证据，不能声称该区域获得专家确认。允许"
            "结合完整对象、周边环境、边界、遮挡、光照、阴影和接触关系将最终定位合理"
            "扩展至完整编辑对象（专家热区可能只覆盖其边缘/接触面/局部纹理）；最终框"
            "不要求与候选框完全一致，不以固定 IoU 否决合理扩展，但需在 reason/reasoning "
            "中说明专家响应与最终区域的空间和内容关联。若最终区域与引用候选明显分离"
            "且没有具体关联解释，控制器会要求修正引用、重新解释、补测或重新裁决；"
            "控制器不修改你的标签或定位框。结束调查前请按两目标分别说明证据及"
            "已测量有充分证据/已测量但证据有歧义/尚未测量/工具不可用或失败状态；"
            "未调查局部不得写成未发现局部编辑。")
        parts.append(
            CANDIDATE_EVIDENCE_POLICY_CN_DEEP
            + " 候选的回答依据必须引用 candidate_id 与 per_source 各专家自己的数值，"
              "不得混淆专家归属，也不得把图级分数、区域响应、可靠性或区域外峰值"
              "互相替代。"
            + (
                f"当前仍是调查阶段：请按五步判断是否存在具体且值得继续调查的"
                f"问题；有则调用针对该问题的专家，没有则在 <finish_investigation> "
                f"中简要说明两个目标的有效证据、具体疑点与结束理由；不要在本阶段"
                f"输出 <verdict> 或最终标签。进入正式裁决后需明确回答主要自有"
                f"候选 {top.get('candidate_id') or '该候选'}。"
                if phase == "investigation" else
                f"本轮必须在 verdict 中明确回答主要自有候选 "
                f"{top.get('candidate_id') or '该候选'}：采纳则 "
                "local_manipulation=Tampered；排除则写出原图中实际存在、位置/"
                "形状/范围能解释该热区的具体结构；若不能采纳也不能排除，判 "
                "Uncertain 并说明缺少什么。不得只写“局部无证据支持”，不得虚构"
                "视觉痕迹，也不得把已测量工具写成未调用。"))
        note = "[System: 深判局部证据提示：" + image_line + "".join(parts) + "]"
        return {
            "note": note,
            "source": source,
            "tool": tool_id,
            "candidate_id": top.get("candidate_id"),
            "bbox_normalized_1000": bbox,
            "sources": list(top.get("sources") or []),
            "mean_response": top.get("mean_response"),
            "reliability": top.get("reliability"),
            "area_fraction": top.get("area_fraction"),
            "other_candidates": len(other_in_token),
            "candidate_status": candidate_status.get("status"),
            "followup_candidates": followup_candidates,
            "followup_candidate_ids": [
                item.get("candidate_id") for item in followup_candidates],
        }

    def _fast_low_probe_without_local(self,
                                      evidence_chain: List[dict]) -> bool:
        """Review trigger: low whole score and no local measurement."""
        return (self._whole_measurement_low(evidence_chain)
                and self._only_whole_measurement(evidence_chain))

    def _fast_review_action_legal(self, action: dict,
                                  candidate_verdict: Optional[dict],
                                  measured_sources: Dict[str, str],
                                  failed_sources: set) -> bool:
        """One legal action in the fixed Real-review response.

        A call is legal only when it names a served local-manipulation expert
        that has not been measured or failed.  The capability comes from the
        registry, not a hard-coded tool name.  A verdict is legal only with a
        legal label and a report sentence.  Everything else counts as "no
        legal action", and the controller adopts the Real that triggered the
        review.
        """
        if action.get("violation"):
            return False
        calls = action.get("calls") or []
        if calls:
            if len(calls) != 1:
                return False
            name, _ = calls[0]
            source = self._expert_by_call.get(name)
            return bool(source
                        and self._capability_key(source)
                        == "local_manipulation"
                        and source not in measured_sources
                        and source not in failed_sources)
        verdict = (candidate_verdict or {}).get("verdict")
        return bool(candidate_verdict
                    and verdict in HaltingPolicyV3.LEGAL_LABELS
                    and (candidate_verdict or {}).get("report"))

    @staticmethod
    def _format_correction(text: str, message: str, known_tools=None) -> str:
        """
        A correction the model can act on (§4.17).

        "请包含 <call_*> 或 <verdict> 标签" is useless when the model *did*
        write a call tag — inside <planning>, where it is read as prose.  One
        BigGAN session did that three times and died as a format failure with
        a message telling it to do what it had already done.  When the tags
        are buried, the correction quotes the exact line to move.
        """
        buried = Parser.prose_only_calls(text, known_tools)
        if buried:
            tags = "  ".join(f"<call_{name}></call_{name}>" for name in buried)
            return (
                "[System: 输出位置错误 —— 你在 <planning>（或 <reasoning>）内写了调用标签，"
                "块内的标签只是文字引用，**不会被执行**。请把调用单独放在 </planning> 之后：\n"
                f"  {tags}\n"
                "一轮只能有一个动作：一次这样的调用，或一个 <verdict> 结案。]"
            )
        return (
            f"[System: 输出格式错误 — {message} "
            f"请严格按照 SOP 格式重新输出，包含 <call_*> 或 <verdict> 标签。]"
        )

    def _model_log(self) -> dict:
        """
        模型侧的原始记录（阶段 4.6）。客户端没有这套接口时返回**空**结构。

        容忍是刻意的：测试替身与第三方客户端不该被这段记录绑死；而"空"在页面上
        就是"未记录"——不许拿别的来源补出来冒充原始日志（旧批次就是这样处理的）。
        """
        calls = getattr(self._mllm, "call_log", None)
        prompt = getattr(self._mllm, "system_prompt_record", None)
        report_calls = getattr(self._mllm, "report_log", None)
        log = {
            "model_calls": list(calls() or []) if callable(calls) else [],
            "system_prompt": (prompt() or {}) if callable(prompt) else {},
        }
        if callable(report_calls):
            log["independent_synthesis_calls"] = [
                dict(entry) for entry in (report_calls() or [])]
        return log

    def _run_independent_synthesis(
            self, image_path: str, final_output: str, final_verdict: dict,
            evidence_chain: List[dict], measured_sources: Dict[str, str],
            failed_sources: set, halting_reason: Optional[str]):
        """Run the single post-verdict synthesis call without touching the verdict."""
        protected_keys = (
            "verdict", "verdict_status", "local_manipulation", "certainty",
            "report", "suspicious_regions", "whole_image_generation",
            "conclusion", "evidence_check", "coverage_check",
            "last_check_checks", "last_check_unresolved", "verdict_validation",
            "verdict_validation_failed", "tool_status",
            "candidate_adoption_audit", "review_action_permission_audit",
            "model_candidate", "joint_verdict_issues",
        )
        frozen_before = copy.deepcopy({
            key: final_verdict.get(key)
            for key in protected_keys if key in final_verdict})
        evidence_digest_before = hashlib.sha256(json.dumps(
            evidence_chain, ensure_ascii=False, sort_keys=True,
            default=str).encode("utf-8")).hexdigest()[:16]
        base_record = {
            "schema": SYNTHESIS_SCHEMA,
            "stage": "independent_post_verdict",
            "status": "failed",
            "raw_output": "",
            "output_text": "",
            "max_new_tokens": SYNTHESIS_MAX_NEW_TOKENS,
            "parser_protocol_used": False,
            "retry_count": 0,
            "call_attempts": 0,
            "prompt_text": None,
            "prompt_sha256": None,
            "images_attached": 0,
            "input_stats": {},
            "generation_stats": {},
            "elapsed_s": 0.0,
            "input_tokens": None,
            "generated_tokens": None,
            "truncated": None,
        }

        def finish(record: dict) -> dict:
            frozen_after = {
                key: final_verdict.get(key)
                for key in protected_keys if key in final_verdict}
            record["frozen_fields_preserved"] = bool(
                frozen_before == copy.deepcopy(frozen_after))
            evidence_digest_after = hashlib.sha256(json.dumps(
                evidence_chain, ensure_ascii=False, sort_keys=True,
                default=str).encode("utf-8")).hexdigest()[:16]
            record["evidence_chain_preserved"] = bool(
                evidence_digest_before == evidence_digest_after)
            return record

        label = (final_verdict or {}).get("verdict")
        skip_reason = None
        if label not in HaltingPolicyV3.LEGAL_LABELS:
            skip_reason = "invalid_verdict_label"
        elif (final_verdict or {}).get("verdict_status") == "no_parseable_conclusion":
            skip_reason = "no_parseable_conclusion"
        elif (final_verdict or {}).get("verdict_validation_failed"):
            skip_reason = "verdict_validation_failed"
        else:
            parsed_final = Parser.parse_verdict(final_output) or {}
            if (not parsed_final.get("verdict")
                    and (final_verdict or {}).get("model_candidate")
                    not in HaltingPolicyV3.LEGAL_LABELS):
                skip_reason = "no_parseable_conclusion"
        if skip_reason:
            record = dict(base_record)
            record["status"] = "skipped_invalid_verdict"
            record["skipped_reason"] = skip_reason
            record["frozen_fields"] = {
                "verdict": (final_verdict or {}).get("verdict"),
                "local_manipulation": (final_verdict or {}).get(
                    "local_manipulation"),
                "certainty": (final_verdict or {}).get("certainty"),
                "report": (final_verdict or {}).get("report") or "",
                "reasoning": Parser.parse_reasoning(final_output) or "",
                "suspicious_regions": copy.deepcopy(
                    (final_verdict or {}).get("suspicious_regions") or []),
            }
            return finish(record), ""

        served = [{
            "tool": self._tool_id(source),
            "source": source,
            "capability": self._capability_key(source),
        } for source in self._experts]
        try:
            prepared = prepare_independent_synthesis(
                final_verdict=final_verdict,
                final_output=final_output,
                evidence_chain=evidence_chain,
                image_path=image_path,
                served_tools=served,
                measured_sources=measured_sources,
                failed_sources=failed_sources,
                halting_reason=halting_reason,
            )
        except Exception as exc:  # noqa: BLE001
            record = dict(base_record)
            record["status"] = "failed"
            record["failure_reason"] = "input_build_error"
            record["error"] = f"{type(exc).__name__}: {exc}"
            record["frozen_fields"] = {
                "verdict": (final_verdict or {}).get("verdict"),
                "local_manipulation": (final_verdict or {}).get(
                    "local_manipulation"),
                "certainty": (final_verdict or {}).get("certainty"),
                "report": (final_verdict or {}).get("report") or "",
                "reasoning": Parser.parse_reasoning(final_output) or "",
                "suspicious_regions": copy.deepcopy(
                    (final_verdict or {}).get("suspicious_regions") or []),
            }
            return finish(record), ""

        record = dict(base_record)
        record["context_version"] = SYNTHESIS_CONTEXT_VERSION
        method = getattr(self._mllm, "generate_independent_report", None)
        started = time.perf_counter()
        client_record = None
        if not callable(method):
            record["failure_reason"] = "client_interface_unavailable"
            record["error"] = (
                "MLLM client does not expose generate_independent_report")
        else:
            record["call_attempts"] = 1
            try:
                client_record = method(
                    prepared["messages"],
                    max_new_tokens=SYNTHESIS_MAX_NEW_TOKENS)
                if not isinstance(client_record, dict):
                    record["failure_reason"] = "invalid_client_record"
                    record["error"] = (
                        f"generate_independent_report returned "
                        f"{type(client_record).__name__}")
                    client_record = {}
            except Exception as exc:  # noqa: BLE001
                record["failure_reason"] = "inference_error"
                record["error"] = f"{type(exc).__name__}: {exc}"
                client_record = {}
        elapsed_s = round(time.perf_counter() - started, 3)
        record["elapsed_s"] = elapsed_s
        if isinstance(client_record, dict) and client_record:
            for key in (
                    "status", "raw_output", "output_text", "prompt_text",
                    "prompt_sha256", "images_attached", "input_stats",
                    "generation_stats", "retry_count", "call_attempts",
                    "parser_protocol_used", "failure_reason", "error"):
                if key in client_record:
                    record[key] = copy.deepcopy(client_record[key])
            if client_record.get("elapsed_s") is not None:
                record["client_elapsed_s"] = client_record.get("elapsed_s")
        raw_text = str(record.get("raw_output") or "")
        output_text = str(record.get("output_text") or raw_text or "").strip()
        record["raw_output"] = raw_text
        record["max_new_tokens"] = SYNTHESIS_MAX_NEW_TOKENS
        record["parser_protocol_used"] = False
        if not record.get("status") and output_text:
            record["status"] = "completed"
        if record.get("status") == "completed" and output_text:
            record["status"] = "completed"
            record["output_text"] = output_text
        else:
            if record.get("status") != "skipped_invalid_verdict":
                record["status"] = "failed"
            if not record.get("failure_reason"):
                record["failure_reason"] = (
                    "empty_output" if not output_text
                    else str(record.get("status") or "generation_failed"))
            record["output_text"] = ""
        input_stats = dict(record.get("input_stats") or {})
        gen_stats = dict(record.get("generation_stats") or {})
        record["input_stats"] = input_stats
        record["generation_stats"] = gen_stats
        record["input_tokens"] = (
            input_stats.get("input_tokens")
            if input_stats.get("input_tokens") is not None
            else gen_stats.get("prompt_tokens"))
        record["generated_tokens"] = gen_stats.get("generated_tokens")
        record["truncated"] = gen_stats.get("truncated")
        if not record.get("images_attached"):
            record["images_attached"] = len(prepared["attached_images"])
        prompt_text = record.get("prompt_text")
        if not record.get("prompt_sha256") and prompt_text:
            record["prompt_sha256"] = hashlib.sha256(
                str(prompt_text).encode("utf-8")).hexdigest()[:16]
        record["actual_input"] = {
            "context_version": prepared.get("context_version"),
            "system_prompt": prepared["system_prompt"],
            "system_prompt_sha256": hashlib.sha256(
                prepared["system_prompt"].encode("utf-8")).hexdigest()[:16],
            "context_text": prepared["context_text"],
            "prompt_text": prompt_text,
            "prompt_sha256": record.get("prompt_sha256"),
            "images": prepared["attached_images"],
            "mapping": prepared["mapping"],
        }
        record["frozen_fields"] = prepared["frozen_fields"]
        record["candidate_count"] = prepared["candidate_count"]
        record["served_count"] = prepared["served_count"]
        record["model"] = {
            "name": getattr(self._mllm, "name", None),
            "model_id": getattr(self._mllm, "model_id", None),
            "revision": getattr(self._mllm, "revision", None),
        }
        record = finish(record)
        synthesis_text = (
            output_text if record.get("status") == "completed" else "")
        return record, synthesis_text

    def _tool_status(self, evidence_chain: List[dict],
                     measured_sources: Dict[str, str],
                     failed_sources: set) -> dict:
        """Controller-owned measured / failed / not-called status."""
        served = list(self._experts)
        measured = [
            {"tool": self._tool_id(source),
             "source": source,
             "evidence_id": measured_sources.get(source)}
            for source in served if source in measured_sources
        ]
        failed = []
        for source in served:
            if source in measured_sources or source not in failed_sources:
                continue
            token = next(
                (item for item in reversed(evidence_chain)
                 if item.get("source") == source
                 and item.get("status") == "failed"),
                {})
            failed.append({
                "tool": self._tool_id(source),
                "source": source,
                "reason": token.get("reason"),
            })
        not_called = [
            {"tool": self._tool_id(source), "source": source}
            for source in served
            if source not in measured_sources and source not in failed_sources
        ]
        measured_text = "、".join(
            f"{item['tool']}({item['evidence_id']})" for item in measured
        ) or "无"
        failed_text = "、".join(
            f"{item['tool']}({item.get('reason') or '失败'})" for item in failed
        ) or "无"
        not_called_text = "、".join(
            item["tool"] for item in not_called) or "无"
        return {
            "measured": measured,
            "failed": failed,
            "not_called": not_called,
            "text": (f"工具状态：已测量 {measured_text}；失败 {failed_text}；"
                     f"未调用 {not_called_text}。"),
        }

    @staticmethod
    def _state_note(evidence_chain: List[dict], served, measured_sources: Dict[str, str],
                    tool_names: Optional[Dict[str, str]] = None,
                    registry: Optional[CapabilityRegistry] = None,
                    request_mode: str = "deep") -> str:
        """
        What the session has, said plainly, after every measurement (§4.17).

        41 of the 56 acceptance sessions asked for a tool it had already
        measured (the notice was sent, the request was skipped) — so the
        result had been delivered and the model still went back for it.  The
        answer is not to hide the token but to stop making the model
        re-derive the state from a JSON blob: the executed tools, their key
        fields, and what is still available, restated after every measurement.
        The full token stays in the conversation above this line.

        The note is grouped by capability, not by expert name.  Two local
        tools therefore appear as two independent rows with their own status
        and evidence_id.  One valid local measurement is a local evidence
        base; whether to close depends on whether a specific suspicion still
        materially affects the local judgment.
        """
        cap_registry = registry or load_registry()
        names = dict(tool_names or {})

        def tool_id(source: str) -> str:
            return names.get(source) or cap_registry.call_id_for_source(source) or source

        lines = [_state_line(token, request_mode=request_mode)
                 for token in evidence_chain]
        # "Failed" means executed and failed; "untried" means served and never
        # executed.  They are different gaps and the note keeps them apart.
        failed_sources = {
            token.get("source") for token in evidence_chain
            if token.get("status") == "failed" and token.get("source")
            and token.get("source") not in measured_sources
        }
        remaining = [source for source in (served or [])
                     if source not in measured_sources
                     and source not in failed_sources]

        def question_status(source: str) -> str:
            if source not in (served or []):
                return "本次会话不提供"
            if source in measured_sources:
                return f"已测量（{measured_sources[source]}）"
            failed_token = next(
                (token for token in evidence_chain
                 if token.get("source") == source
                 and token.get("status") == "failed"),
                None,
            )
            if failed_token is None:
                return "尚未测量"
            detail = re.sub(r"\s+", " ", str(failed_token.get("reason") or ""))[:160]
            return (f"执行失败（{detail}）；这是缺失的测量" if detail
                    else "执行失败；这是缺失的测量")

        groups: Dict[str, List[str]] = {}
        for source in (served or []):
            binding = cap_registry.binding_for_source(source)
            key = binding.capability if binding else "other"
            groups.setdefault(key, []).append(source)
        order = [key for key in ("whole_image_origin", "local_manipulation", "other")
                 if key in groups]
        question_lines = []
        for key in order:
            if key == "other":
                heading = "- 其他工具"
            else:
                capability = cap_registry.capability(key)
                heading = f"- {capability.display_name}（{key}）"
            question_lines.append(heading)
            for source in groups[key]:
                question_lines.append(f"  - {tool_id(source)}：{question_status(source)}")
        status_block = ("\n问题状态：\n" + "\n".join(question_lines)
                        if question_lines else "")
        remaining_text = "、".join(tool_id(source) for source in remaining) or "（无）"
        failed_text = "、".join(tool_id(source) for source in sorted(failed_sources)) or "（无）"
        local_note = ""
        if "local_manipulation" in groups:
            if request_mode == "fast":
                local_note = (
                    "\n局部未测只影响局部分项；快判只回答总体。整图 AI-generated "
                    "已成立时，总体 Fake 可直接结案；不要为了填局部字段而补测。")
            else:
                local_note = (
                    "\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 "
                    "Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；"
                    "局部 Tampered 时总体 verdict 必须是 Fake。"
                    "总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI "
                    "生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 "
                    "Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生"
                    "单独的整图生成分项。"
                    "已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；"
                    "不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充"
                    "什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；"
                    "若已失败，说明缺失测量，并检查其他工具能否回答部分问题。")
        closing_note = ""
        if request_mode == "fast":
            check_text = (
                "\n结案前检查：先看已有测量是否足以支持总体结论；"
                "只有在剩余测量可能改变总体结论时才补测。"
                "已成立的整图 AI-generated → 总体 Fake 不因局部未测、"
                "局部未发现编辑或仍有工具可用而改变；准备判 Real 时再按提示"
                "检查局部测量。")
            closing_note = (
                "\n下一轮格式：每轮恰好一个动作。证据不足时只输出一个 "
                "<call_x>，调用一位尚未测量的可用专家；可以结案时只输出一个 "
                "<verdict>（Real/Fake），report 写一句证据依据；证据不足且"
                "没有能解决疑点的可用补测时，输出 <verdict> Uncertain，"
                "report 写一句原因。")
        else:
            check_text = (
                "\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；"
                "若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；"
                "若只用一个工具结案，说明为什么第二个测量不会实质改变结论；"
                "若无法继续调查，说明是工具失败、无适用工具还是预算限制。")
        return (
            "[System: 本会话状态 —— 已执行的专家/工具：\n" + "\n".join(lines) +
            status_block +
            f"\n尚可调用（尚未尝试）：{remaining_text}。"
            f"已尝试但失败：{failed_text}。"
            "每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，"
            "系统会跳过执行并白费一轮。"
            + check_text + local_note + closing_note + "]"
        )

    @staticmethod
    def _system_texts(conversation: List[Dict[str, str]]) -> List[str]:
        """
        The numbers the system itself put in the conversation.

        A model quoting "系统参考后验 P(Fake)=0.63" is not fabricating; only
        the notes the pipeline injected may be cited this way, never the
        expert tokens (attributing another expert's value is a defect).
        """
        return [turn.get("value", "") for turn in conversation
                if turn.get("from") == "user"
                and turn.get("value", "").startswith("[System:")]

    @staticmethod
    def _conclusion_note(decision, ledger=None,
                         turns_without_new_evidence: int = 0) -> str:
        """
        Frame the closing turn truthfully (§4.17 R2/R4).

        The old default asked the model to "explain why the existing tools
        cannot reduce the uncertainty further" — a leading question, and the
        phrasing it invited is all over the audit's `other` bucket.  The note
        now names the real reason, states what the ledger contains, and asks
        for a conclusion from those measurements or a plain statement of what
        is missing.  It never suggests a label.

        The stall wording describes what v2 actually measures: consecutive
        turns that produced no new evidence — not "the same content twice"
        (v2 never compares the texts).  The strict repeated-action semantics
        belong to v3.
        """
        summary = ledger.summary() if ledger is not None else ""
        tail = ("请只使用已执行的专家返回过的数值给出结论；若这些测量不足以判定，"
                "说明经过当前可行调查后还缺哪种测量，以及为什么无法继续调查"
                "（工具失败、没有适用工具或预算限制）。")
        if decision.primary_reason == HaltingPolicyV2.BUDGET_EXHAUSTED:
            head = "[System: 取证预算已耗尽，本次会话到此结束。"
        elif HaltingPolicyV2.CONFLICT_UNRESOLVED in decision.all_reasons:
            head = "[System: 证据之间存在未解决的冲突，且不再有新的取证。"
        elif getattr(HaltingPolicyV3, "LOOP_PROTECTION", None) == decision.primary_reason:
            head = ("[System: 会话因重复或无效的动作而终止"
                    "（同一动作连续出现，或始终没有形成合法的调用/结案）。")
        elif getattr(HaltingPolicyV3, "FORMAT_FAILURE", None) == decision.primary_reason:
            head = "[System: 连续多轮没有形成合法的动作或结案，会话到此结束。"
        elif decision.primary_reason == HaltingPolicyV2.MODEL_STALLED:
            turns = getattr(decision, "stall_turns", 0) or turns_without_new_evidence
            head = (
                f"[System: 你已连续 {turns} 轮没有新增任何测量结果"
                "（判定依据是每轮是否产生新证据，不是每轮文字是否逐字相同），"
                "会话到此结束。"
            )
        else:
            head = "[System: 当前策略估计继续调用收益不足（这是策略的估计，不是对工具能力的定论）。"
        body = head if head.endswith("。") else head + "。"
        if summary:
            body += summary + "。"
        return f"{body}{tail}]"

    def _generate_model(self, image_path: str,
                        conversation: List[Dict[str, str]],
                        protocol_mode: str = "normal") -> str:
        """Call generate with protocol_mode when the client supports it.

        Test doubles and older clients keep their two-argument signature; the
        real Qwen client carries the mode into parser validation and retry
        wording.
        """
        try:
            params = inspect.signature(self._mllm.generate).parameters
        except (TypeError, ValueError):
            params = {}
        if "protocol_mode" in params:
            return self._mllm.generate(
                image_path, conversation, protocol_mode=protocol_mode)
        return self._mllm.generate(image_path, conversation)

    @staticmethod
    def _final_output_contract() -> str:
        return (
            "[System: 结案输出格式：本轮只重写裁决，请输出简短的 <reasoning> "
            "和完整的 <verdict>；如果直接返回结构完整、可解析的裸 <verdict> "
            "也可以接受。不要输出 <call_*>，不要调用任何专家。]"
        )

    def _request_conclusion(
        self, image_path: str, conversation: List[Dict[str, str]], note: str,
        protocol_mode: str = "final", *, context: Optional[str] = None,
        extra_final_validation: bool = False,
    ) -> str:
        """Inject a system note and ask the MLLM for its final verdict turn."""
        phase_turn_record = None
        if self._phase_active():
            rt = self._phase_runtime
            rt["phase"] = rt.get("phase", "investigation")
            switched = rt["phase"] != "verdict"
            if switched:
                rt["phase"] = "verdict"
                self._phase_set_system_prompt("verdict")
                self._phase_event(
                    "forced_conclusion_phase_switch",
                    reason=(note or "")[:200],
                    phase_before="investigation", phase_after="verdict",
                    model_turn=int(rt.get("model_turn_count", 0)) + 1)
                self._phase_snapshot(
                    "forced_conclusion_phase_switch", "forced_conclusion",
                    reason=(note or "")[:200], phase="verdict",
                    forced_closure=True,
                    extra={"phase_before": "investigation",
                           "phase_after": "verdict",
                           "note": note})
                forced_msg = self._phase_forced_formal_message()
                self._phase_add_prompt_message("forced_formal_phase", forced_msg)
                self._logger.add_system_message(forced_msg)
                conversation.append({"from": "user", "value": forced_msg})
                rt["forced_conclusion_count"] += 1
            else:
                self._phase_set_system_prompt("verdict")
            phase_turn_record = {
                "turn": int(rt.get("model_turn_count", 0)) + 1,
                "phase": "verdict",
                "protocol_mode": protocol_mode,
                "context": (context or ("forced_conclusion" if switched
                                        else "review_verdict")),
                "active_review": False,
                "verdict_validation_pending": bool(
                    getattr(self, "_phase_pending_validation", False)
                    or extra_final_validation),
                "verdict_validation_extra_turn": bool(extra_final_validation),
                "status_rewrite_pending": False,
                "action_type": "closing_verdict",
                "tool": None,
                "finish": False,
                "verdict": None,
                "closing_note": note,
            }
            rt["turn_records"].append(phase_turn_record)
            self._phase_add_prompt_message("closing_note", note)
        self._logger.add_system_message(note)
        conversation.append({"from": "user", "value": note})
        if protocol_mode == "final":
            contract = self._final_output_contract()
            self._logger.add_system_message(contract)
            conversation.append({"from": "user", "value": contract})

        output = self._generate_model(
            image_path, conversation, protocol_mode=protocol_mode)
        self._logger.add_conversation_turn("gpt", output)
        conversation.append({"from": "gpt", "value": output})
        if self._phase_active():
            rt = self._phase_runtime
            rt["model_turn_count"] = int(rt.get("model_turn_count", 0)) + 1
            parsed = Parser.parse_verdict(output) or {}
            if phase_turn_record is not None:
                phase_turn_record["verdict"] = parsed.get("verdict")
        return output

    @staticmethod
    def _build_counters(
        model_turn_count: int,
        expert_call_count: int,
        suppressed_duplicate_count: int,
        evidence_chain: List[dict],
        skipped_duplicate_calls: int = 0,
        policy_decision=None,
        available_experts: Optional[List[str]] = None,
        available_tools: Optional[List[str]] = None,
        tool_bindings: Optional[Dict[str, dict]] = None,
        evidence_check: Optional[dict] = None,
        conclusion: Optional[dict] = None,
        v3_signals: Optional[dict] = None,
        protocol_violations: int = 0,
        unavailable_tool_calls: Optional[List[str]] = None,
        failed_tool_calls: Optional[List[str]] = None,
        preclose_checks: Optional[List[dict]] = None,
        fast_real_guard: bool = False,
        fast_real_guard_checks: Optional[List[dict]] = None,
        fast_real_review: Optional[str] = None,
        last_check: bool = False,
        last_check_checks: Optional[List[dict]] = None,
        closing_consistency_checks: Optional[List[dict]] = None,
        local_followup_hints: Optional[List[dict]] = None,
        fast_local_evidence_hints: Optional[List[dict]] = None,
        deep_local_evidence_hints: Optional[List[dict]] = None,
        candidate_followup_hints: Optional[List[dict]] = None,
        local_explanation_checks: Optional[List[dict]] = None,
        untried_experts: Optional[List[str]] = None,
        failed_experts: Optional[List[str]] = None,
        untried_tools: Optional[List[str]] = None,
        failed_tools: Optional[List[str]] = None,
        abstention_cited_untried_expert: Optional[List[str]] = None,
        abstention_cited_untried_tool: Optional[List[str]] = None,
        condition: Optional[str] = None,
        reference_fields: bool = True,
        verdict_status: Optional[str] = None,
        verdict_label: Optional[str] = None,
        synthesis_stage: Optional[dict] = None,
        investigation_stage: Optional[dict] = None,
    ) -> dict:
        """Assemble the observable counter block recorded in the trace."""
        counters = {
            "model_turn_count": model_turn_count,
            "expert_call_count": expert_call_count,
            "unique_evidence_count": len(evidence_chain),
            "suppressed_duplicate_count": suppressed_duplicate_count,
            # G7 entry 3: calls skipped *before* execution because the expert
            # had already measured this image.  Counted separately from the
            # post-hoc suppression so a reader can tell a wasted GPU call from
            # a call that never happened.
            "skipped_duplicate_calls": skipped_duplicate_calls,
            "weighted_cost": round(
                expert_call_count + TURN_COST_WEIGHT * model_turn_count, 4
            ),
            "policy_version": HALTING_POLICY,
            # What this session was allowed to call.  Without it a stop reason
            # like "no expected gain" cannot be audited after the fact: a
            # restricted policy and a full toolkit can stop for opposite
            # reasons and the trace looked identical (0 of 3237 traces
            # recorded this before 2026-10-11).
            "available_experts": sorted(available_experts or []),
            # Model-facing names and their bindings.  The actual expert stays
            # in `available_experts`; a reader can compare the two layers.
            "available_tools": sorted(available_tools or []),
            "tool_bindings": dict(tool_bindings or {}),
            # Which format cell the calibration weights were read for (A2).
            "calibration_condition": condition,
            # §4.17 R9: how many turns carried more than one action and were
            # refused unexecuted.
            "protocol_violations": protocol_violations,
            # 阶段 4.4：工具缺席与执行失败各自留痕——缺字段会读成"没发生"。
            "unavailable_tool_calls": list(unavailable_tool_calls or []),
            "failed_tool_calls": list(failed_tool_calls or []),
            # Closing-gap audit.  "untried" means served and never executed;
            # "failed" means executed and failed.  They are different facts
            # and the review must not merge them.
            "untried_experts": sorted(untried_experts or []),
            "failed_experts": sorted(failed_experts or []),
            "untried_tools": sorted(untried_tools or []),
            "failed_tools": sorted(failed_tools or []),
            "preclose_checks": list(preclose_checks or []),
            "fast_real_guard": bool(fast_real_guard),
            "fast_real_guard_checks": list(fast_real_guard_checks or []),
            "fast_real_review": fast_real_review,
            "last_check": bool(last_check),
            "last_check_checks": list(last_check_checks or []),
            "closing_consistency_checks": list(
                closing_consistency_checks or []),
            "local_followup_hints": list(local_followup_hints or []),
            "fast_local_evidence_hints": list(fast_local_evidence_hints or []),
            "deep_local_evidence_hints": list(deep_local_evidence_hints or []),
            "candidate_followup_hints": list(candidate_followup_hints or []),
            "local_explanation_checks": list(local_explanation_checks or []),
            "local_explanations_observed": sum(
                1 for check in (local_explanation_checks or [])
                if check.get("status") == "observed"),
            "local_explanations_not_detected": sum(
                1 for check in (local_explanation_checks or [])
                if check.get("status") == "not_detected"),
            "local_explanation_corrections": sum(
                1 for check in (local_explanation_checks or [])
                if check.get("correction_sent")),
            "abstention_cited_untried_expert": sorted(
                abstention_cited_untried_expert or []),
            "abstention_cited_untried_tool": sorted(
                abstention_cited_untried_tool or []),
        }
        if investigation_stage is not None:
            counters["investigation_stage"] = dict(investigation_stage)
        if synthesis_stage is not None:
            counters["synthesis_stage"] = dict(synthesis_stage)
        if policy_decision is not None:
            # A replay must be able to explain the stop from the trace alone.
            counters.update({
                "policy_reason": policy_decision.primary_reason,
                "policy_reasons": list(policy_decision.all_reasons),
                # The evidence ledger's verdict on the closing turn (§4.17 R3).
                "evidence_check_status": (evidence_check or {}).get("status"),
            })
            if reference_fields:
                counters.update({
                    "posterior": round(policy_decision.posterior, 4),
                    "conflict_score": round(policy_decision.conflict_score, 4),
                    "candidate_overridden": (
                        HaltingPolicyV2.CANDIDATE_OVERRIDDEN
                        in policy_decision.all_reasons),
                    # The estimate the reason rests on, per expert still uncalled.
                    "tool_utilities": dict(policy_decision.tool_utilities or {}),
                    # Which tokens were read at less than full weight, and after whom.
                    "redundancy_discounts": HaltingPolicyV2.discount_report(
                        evidence_chain or []),
                })
        if v3_signals:
            counters.update(v3_signals)
        if conclusion is not None:
            pass
            # §4.17 R4: one `pass` cannot stand for four different things.
            # These are the check and the format/purity of the adopted
            # conclusion; `trainable` is decided by the conversion gate.
            counters.update({
                "conclusion_source": conclusion.get("source"),
                "conclusion_verdict_parse": conclusion.get("verdict_parse"),
                "conclusion_calls_unexecuted": bool(
                    conclusion.get("calls") and not conclusion.get("calls_executed")),
                # Findings a person still has to look at (§4.17 R5)
                # A conclusion that never parsed is not an abstention: the
                # abstention rate must not absorb it (§4.17 R5).
                "verdict_status": verdict_status,
                "model_abstained": bool(
                    verdict_status == "model_concluded" and verdict_label == "Uncertain"),
                "evidence_candidates": len((evidence_check or {}).get("candidates") or []),
                "evidence_candidate_kinds": sorted({
                    finding.get("kind") for finding in
                    (evidence_check or {}).get("candidates") or []}),
            })
        return counters
