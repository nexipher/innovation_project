"""Evidence-coverage checks for the two joint answers.

The checks read **capabilities**, not expert names:

* a definite ``whole_image_generation`` needs a valid measurement from a served
  tool whose capability is ``whole_image_origin``;
* a definite ``local_manipulation`` needs a valid measurement from a served
  tool whose capability is ``local_manipulation``;
* one valid local measurement covers the local question.  When two local tools
  are served, the model does not have to call both; it may use one and explain
  why it skipped the other;
* whole-image generation and local editing are independent: a generated image
  can also be locally tampered.  There is no ``Not applicable`` local value; the
  local answer is Tampered / Not tampered / Uncertain from local evidence;
* ``whole_image_generation = Uncertain`` / ``local_manipulation = Uncertain`` are
  always allowed, so a single-tool conclusion remains legal;
* cross-tool "mutually supports / cross-validates" wording is recorded when a
  whole-image and a local measurement both exist, unless the sentence negates
  it;
* a definite edit-process claim (for example "text was added later") is
  actionable wording, because an anomaly map is a response, not an edit
  history; a negated mention is left alone.

The controller may use the actionable issues for one targeted correction.  It
never rewrites the model's fields itself.  The issue codes keep their historical
names (`..._without_probe`, `..._without_trufor`) so old traces and review
scripts still key on them; the messages and the logic speak in capabilities.
"""

from __future__ import annotations

import re
from typing import Iterable, List, Optional

from experts.capabilities import CapabilityRegistry, load_registry

MUTUAL_STRONG = re.compile(
    r"(?:相互验证|互相验证|相互印证|互相印证|双重验证|交叉验证|交叉印证|"
    r"共同支持|彼此印证|相互支持|同时高分|均高|"
    r"mutual(?:ly)? valid|cross.?validat|corroborat|high agreement|both high)",
    re.I)
NEGATION = re.compile(
    r"(?:不|无需|无须|并非|不是|未|没有|无|no|not|without|cannot|can't)\s*$",
    re.I)
PROCESS_CLAIM = re.compile(
    r"(?:后期添加|后期合成|后期编辑|添加了|被添加|被合成|抠图|合成到|"
    r"拼接到|移花接木|added later|pasted|composited)", re.I)
LOCAL_CANDIDATE_ONLY = re.compile(
    r"(?:(?<!不)仅(?:为|是|提供|显示|支持)?[^。；\n]{0,12}候选|"
    r"候选(?:而|但)?(?:非|不是|不构成)(?:证明|确证)|"
    r"未提供(?:明确|具体)?的?(?:编辑|篡改)(?:内容|证据)|"
    r"无法(?:确认|证明)(?:是否)?(?:存在)?(?:局部)?(?:编辑|篡改))", re.I)

ACTIONABLE = ("whole_image_without_probe", "local_manipulation_without_trufor",
              "local_uncertain_without_trufor",
              "local_not_applicable_removed",
              "cross_task_mutual_validation", "edit_process_claim",
              "overall_real_with_fake_dimension",
              "overall_fake_without_fake_dimension",
              "overall_uncertain_with_fake_dimension",
              "overall_real_with_unmeasured_whole",
              "local_tampered_candidate_only",
              "overall_not_fake_with_local_tampered",
              "overall_real_with_whole_fake_evidence",
              "overall_fake_without_support")

WHOLE = "whole_image_origin"
LOCAL = "local_manipulation"


def _measured_sources(evidence_chain: Iterable[dict]) -> set:
    return {
        token.get("source")
        for token in evidence_chain or []
        if token.get("source") and token.get("status", "measured") != "failed"
    }


def _failed_sources(evidence_chain: Iterable[dict]) -> set:
    return {
        token.get("source")
        for token in evidence_chain or []
        if token.get("source") and token.get("status") == "failed"
    }


def _state_sources(tool_state: Optional[dict],
                   evidence_chain: Iterable[dict]) -> tuple:
    """Read measured/failed source names from a unified tracker view.

    ``tool_state`` is the output of ``investigation_state.derive_tool_views``;
    when absent, legacy callers keep deriving from raw evidence tokens.
    """
    if isinstance(tool_state, dict):
        measured_raw = tool_state.get("measured_sources")
        if isinstance(measured_raw, dict):
            measured = set(measured_raw.keys())
        else:
            measured = set(measured_raw or [])
        failed = set(tool_state.get("failed_sources") or [])
        return measured, failed
    return _measured_sources(evidence_chain), _failed_sources(evidence_chain)


def _token_capability(token: dict,
                      registry: Optional[CapabilityRegistry]) -> Optional[str]:
    """Capability of one evidence token, without guessing from its score.

    Current traces carry ``capability``.  Older/custom traces may only carry
    the expert source; the registry is the source of truth for those.
    """
    capability = token.get("capability")
    if capability:
        return str(capability)
    if registry is not None:
        binding = registry.binding_for_source(str(token.get("source") or ""))
        if binding is not None:
            return binding.capability
    return None


def _whole_supports_fake(evidence_chain: Iterable[dict],
                         registry: Optional[CapabilityRegistry] = None) -> bool:
    """Whether a measured whole-image token points to the fake side.

    Only tokens from the ``whole_image_origin`` capability are considered.
    Local TruFor/PIM scores above their diagnostic threshold are local
    candidates, not whole-image Fake evidence.
    """
    for token in evidence_chain or []:
        if token.get("status") == "failed":
            continue
        if _token_capability(token, registry) != WHOLE:
            continue
        support = str(token.get("support") or "").lower()
        if support in ("ai-generated", "fake"):
            return True
        direction = str(token.get("direction_for_this_value") or "").lower()
        if direction in ("ai-generated", "fake"):
            return True
        raw = token.get("raw_metric")
        threshold = token.get("threshold")
        if (isinstance(raw, (int, float))
                and isinstance(threshold, (int, float))
                and float(raw) >= float(threshold)):
            return True
    return False


def _clause_prefix(text: str, start: int, window: int) -> str:
    """Text before a match, cut at the latest sentence boundary."""
    prefix = text[max(0, start - window):start]
    cut = max((prefix.rfind(ch) for ch in "。；;！？\n"), default=-1)
    return prefix[cut + 1:] if cut >= 0 else prefix


def _negated(text: str, match) -> bool:
    prefix = _clause_prefix(text, match.start(), 24)
    if NEGATION.search(prefix):
        return True
    # "两者结果一致，但不构成相互验证" negates the phrase in the same clause
    # without putting the negator immediately before it.  Do not treat a bare
    # "不" in "不同维度" as negation unless it is one of these phrases.
    return bool(re.search(
        r"(?:不构成|不能|不应|不要|不可|无法|并非|不是|没有|无需|无须)",
        prefix, re.I))


def _served_bindings(served, registry: CapabilityRegistry):
    return list(registry.resolve_many(served or ()))


# Runtime split (§14.190): objective facts live in validation_pipeline; this
# module's runtime `last_check` layer keeps only subjective/wording review.
# The old combined return is retained as the compatibility entry point.
OBJECTIVE_COVERAGE_CODES = frozenset({
    "overall_not_fake_with_local_tampered",
    "local_not_applicable_removed",
    "local_manipulation_without_trufor",
    "whole_image_without_probe",
    "overall_real_with_fake_dimension",
    "overall_fake_without_fake_dimension",
    "overall_uncertain_with_fake_dimension",
})
LAST_CHECK_COVERAGE_CODES = frozenset({
    # Sufficiency/decision review (evidence enough? more investigation useful?).
    "overall_real_with_whole_fake_evidence",
    "overall_fake_without_support",
    "overall_real_with_unmeasured_whole",
    "local_uncertain_without_trufor",
    # Wording/explanation review.
    "cross_task_mutual_validation",
    "local_tampered_candidate_only",
    "edit_process_claim",
})


def _filter_layer(issues: List[dict], layer: str) -> List[dict]:
    if layer == "all":
        return issues
    if layer == "objective":
        allowed = OBJECTIVE_COVERAGE_CODES
    elif layer == "last_check":
        allowed = LAST_CHECK_COVERAGE_CODES
    else:
        raise ValueError(f"unknown coverage layer: {layer!r}")
    return [issue for issue in issues if issue.get("code") in allowed]


_WHOLE_REF = re.compile(
    r"(?:\bprobe\b|probe_dino|whole[_ -]?image|整图|全图|全局|"
    r"whole-image origin|whole-image generation)", re.I)
_LOCAL_REF = re.compile(
    r"(?:\btrufor\b|\bpim\b|局部|local(?:\s+manipulation)?|"
    r"热点|热图|异常图|heatmap|candidate|候选)", re.I)
_LOCAL_PAIR = re.compile(
    r"(?:trufor[^。；;\n]{0,40}pim|pim[^。；;\n]{0,40}trufor|"
    r"两位局部|两个局部|双局部|two local)", re.I)
_GENERIC_SUBJECT = re.compile(
    r"(?:两个专家|两位专家|两者|二者|双方|two experts|both experts|"
    r"实验结果|结果|测量)", re.I)


def _mutual_validation_findings(text: str, measured_whole: bool,
                                measured_local: bool,
                                local_tool_count: int = 0) -> List[dict]:
    """Flag only cross-task (whole-image vs local) mutual-validation claims.

    §14.190 §5.5: TruFor and PIM are both local experts and may corroborate
    the same region when the actual spatial facts support it.  PROBE answers a
    different question and cannot corroborate a local tool.  If the referents
    cannot be identified reliably, return an audit-only record instead of a
    forced correction; the spatial citation checks own local-local claims.
    """
    if not (measured_whole and measured_local and text):
        return []
    issues: List[dict] = []
    for sentence in re.split(r"[。；;\n]", text or ""):
        if not sentence.strip():
            continue
        matches = list(MUTUAL_STRONG.finditer(sentence))
        if not matches:
            continue
        match = matches[0]
        if _negated(sentence, match):
            continue
        whole_ref = bool(_WHOLE_REF.search(sentence))
        local_ref = bool(_LOCAL_REF.search(sentence))
        local_pair = bool(_LOCAL_PAIR.search(sentence))
        if local_pair and not whole_ref:
            # Explicit same-task local corroboration; spatial facts are checked
            # by controller._same_region_citation_findings.
            continue
        if whole_ref and local_ref and not local_pair:
            issues.append({
                "code": "cross_task_mutual_validation",
                "severity": "wording",
                "phrase": match.group(0),
                "message": ("the whole-image and local capabilities answer "
                            "different questions; do not call their results "
                            "mutual validation/support"),
                "instance": sentence[:220],
            })
            break
        if whole_ref and local_ref and local_pair:
            # Mentioning both tasks near a local-pair sentence is ambiguous;
            # record only if the sentence itself is cross-task wording.
            if re.search(r"(?:probe|整图|全图)[^。；;\n]{0,30}(?:trufor|pim|局部|热图)", sentence, re.I):
                issues.append({
                    "code": "cross_task_mutual_validation",
                    "severity": "wording",
                    "phrase": match.group(0),
                    "message": ("the whole-image and local capabilities answer "
                                "different questions; do not call their results "
                                "mutual validation/support"),
                    "instance": sentence[:220],
                })
                break
            continue
        if _GENERIC_SUBJECT.search(sentence) and local_tool_count <= 1:
            issues.append({
                "code": "cross_task_mutual_validation",
                "severity": "wording",
                "phrase": match.group(0),
                "message": ("the whole-image and local capabilities answer "
                            "different questions; do not call their results "
                            "mutual validation/support"),
                "instance": sentence[:220],
            })
            break
        # Unreliable referents: keep an audit record, never force a rewrite.
        issues.append({
            "code": "cross_task_mutual_validation_ambiguous",
            "severity": "audit",
            "phrase": match.group(0),
            "message": ("mutual-support wording with unverified referents; "
                        "recorded for audit only"),
            "instance": sentence[:220],
        })
    return issues


def _coverage_issues_overall(candidate: dict, text: str,
                             evidence_chain: Iterable[dict],
                             served: Iterable[str],
                             cap_registry: CapabilityRegistry,
                             tool_state: Optional[dict] = None,
                             layer: str = "all") -> List[dict]:
    """Coverage checks for the new overall-truth schema.

    The model writes one overall verdict and one local conclusion.  The legacy
    whole-image-generation field is not a model field, so Fake is supported by
    either a local Tampered finding or a measured whole-image token that points
    to the fake side.
    """
    measured, failed = _state_sources(tool_state, evidence_chain)
    bindings = _served_bindings(served, cap_registry)
    if not bindings:
        for name in served or ():
            binding = cap_registry.binding_for_source(str(name))
            if binding is not None:
                bindings.append(binding)
    whole_served = [b for b in bindings if b.capability == WHOLE]
    local_served = [b for b in bindings if b.capability == LOCAL]
    measured_whole = any(b.source_name in measured for b in whole_served)
    measured_local = any(b.source_name in measured for b in local_served)
    whole_callable = [b for b in whole_served if b.source_name not in failed]
    local_callable = [b for b in local_served if b.source_name not in failed]
    whole_tools = [b.call_id for b in whole_served]
    local_tools = [b.call_id for b in local_served]

    overall = candidate.get("verdict")
    local = candidate.get("local_manipulation")
    whole_fake = measured_whole and _whole_supports_fake(
        evidence_chain, cap_registry)
    issues: List[dict] = []
    if local == "Tampered" and overall != "Fake":
        issues.append({
            "code": "overall_not_fake_with_local_tampered",
            "severity": "defect",
            "field": "verdict",
            "value": overall,
            "message": ("local_manipulation = Tampered requires the overall "
                        "verdict to be Fake; the controller fills the legacy "
                        "whole-image field from the overall verdict"),
        })
    if overall == "Real" and whole_fake:
        issues.append({
            "code": "overall_real_with_whole_fake_evidence",
            "severity": "defect",
            "field": "verdict",
            "value": overall,
            "message": ("overall verdict is Real while the measured whole-image "
                        "evidence points to the fake side; an upper-band PROBE "
                        "score strengthens whole-image AI-generation suspicion and "
                        "can support overall Fake, not a separate AI-generated field"),
        })
    if overall == "Fake" and local != "Tampered" and not whole_fake:
        issues.append({
            "code": "overall_fake_without_support",
            "severity": "defect",
            "field": "verdict",
            "value": overall,
            "message": ("overall verdict is Fake but neither local Tampered nor "
                        "a measured whole-image token supports the fake side"),
        })
    if overall == "Real" and whole_callable and not measured_whole:
        issues.append({
            "code": "overall_real_with_unmeasured_whole",
            "severity": "defect",
            "capability": WHOLE,
            "tools": whole_tools,
            "message": ("overall verdict is Real while a whole-image origin tool "
                        "is unmeasured and still available; an absent local "
                        "finding is not positive evidence of authentic capture"),
        })
    if local == "Not applicable":
        issues.append({
            "code": "local_not_applicable_removed",
            "severity": "defect",
            "field": "local_manipulation",
            "value": local,
            "message": ("local_manipulation = Not applicable is no longer a "
                        "legal answer; use Tampered, Not tampered or Uncertain "
                        "from the local evidence"),
        })
    if (local in ("Tampered", "Not tampered")
            and local_callable and not measured_local):
        issues.append({
            "code": "local_manipulation_without_trufor",
            "severity": "defect",
            "capability": LOCAL,
            "field": "local_manipulation",
            "value": local,
            "tools": local_tools,
            "message": ("local_manipulation is definite without a valid local "
                        "manipulation measurement; the local question is "
                        "unmeasured"),
        })
    if local == "Uncertain" and local_callable and not measured_local:
        issues.append({
            "code": "local_uncertain_without_trufor",
            "severity": "defect",
            "capability": LOCAL,
            "field": "local_manipulation",
            "value": local,
            "tools": local_tools,
            "message": ("local_manipulation is Uncertain while a local tool is "
                        "still callable and unmeasured; the local question was "
                        "not actually investigated"),
        })
    if measured_whole and measured_local and text:
        local_tool_count = len(local_served)
        issues.extend(_mutual_validation_findings(
            text, measured_whole, measured_local, local_tool_count))
    if text and measured_local and local == "Tampered":
        candidate_only = LOCAL_CANDIDATE_ONLY.search(text)
        has_localisation = bool(candidate.get("suspicious_regions"))
        if (candidate_only and not _negated(text, candidate_only)
                and not has_localisation):
            issues.append({
                "code": "local_tampered_candidate_only",
                "severity": "defect",
                "phrase": candidate_only.group(0),
                "message": ("local_manipulation is Tampered while the text "
                            "describes the local evidence as only a candidate "
                            "or not proof; either name a supported content "
                            "change or use local Uncertain"),
            })
    if text and measured_local and local == "Tampered":
        match = PROCESS_CLAIM.search(text)
        if match:
            prefix = _clause_prefix(text, match.start(), 24)
            negated = bool(re.search(
                r"(?:不能|无法|不应|不要|不可|并未|没有|并非|不是|不|"
                r"未发现|未见|未显示|未确认|不能确认|无法确认)",
                prefix, re.I))
            if not negated:
                issues.append({
                    "code": "edit_process_claim",
                    "severity": "wording",
                    "phrase": match.group(0),
                    "message": ("an anomaly map is a response, not an edit "
                                "history; do not assert which edit was performed"),
                })
    return _filter_layer(issues, layer)


def coverage_issues(candidate: dict, text: str, evidence_chain: Iterable[dict],
                    served: Iterable[str],
                    registry: Optional[CapabilityRegistry] = None,
                    overall_schema: bool = False,
                    tool_state: Optional[dict] = None,
                    layer: str = "all") -> List[dict]:
    """Return unsupported definite fields and cross-task wording issues.

    `served` may contain call IDs or source names; the registry resolves both,
    so old callers that still pass source names keep working.  `overall_schema`
    selects the new single-overall-label checks.  `tool_state` is an optional
    unified tracker view (`derive_tool_views`); when supplied it is the single
    measured/failed source authority instead of re-parsing tokens.
    """
    candidate = candidate or {}
    cap_registry = registry or load_registry()
    if overall_schema:
        return _coverage_issues_overall(candidate, text, evidence_chain,
                                        served, cap_registry, tool_state=tool_state,
                                        layer=layer)
    measured, failed = _state_sources(tool_state, evidence_chain)
    bindings = _served_bindings(served, cap_registry)
    if not bindings:
        # Old/custom sources that predate the registry: preserve the old
        # probe/trufor lookup rather than silently dropping every check.
        for name in served or ():
            binding = cap_registry.binding_for_source(str(name))
            if binding is not None:
                bindings.append(binding)

    whole_served = [b for b in bindings if b.capability == WHOLE]
    local_served = [b for b in bindings if b.capability == LOCAL]
    measured_whole = any(b.source_name in measured for b in whole_served)
    measured_local = any(b.source_name in measured for b in local_served)
    whole_callable = [b for b in whole_served if b.source_name not in failed]
    local_callable = [b for b in local_served if b.source_name not in failed]
    whole_tools = [b.call_id for b in whole_served]
    local_tools = [b.call_id for b in local_served]

    issues: List[dict] = []
    whole = candidate.get("whole_image_generation")
    local = candidate.get("local_manipulation")
    overall = candidate.get("verdict")
    fake_dimension = (whole == "AI-generated" or local == "Tampered")
    if overall == "Real" and fake_dimension:
        issues.append({
            "code": "overall_real_with_fake_dimension",
            "severity": "defect",
            "message": ("overall verdict is Real while whole_image_generation is "
                        "AI-generated or local_manipulation is Tampered; Real "
                        "requires no supported target-fake dimension"),
        })
    elif overall == "Fake" and not fake_dimension:
        issues.append({
            "code": "overall_fake_without_fake_dimension",
            "severity": "defect",
            "message": ("overall verdict is Fake but neither dimension supports "
                        "AI-generation or local tampering"),
        })
    elif overall == "Uncertain" and fake_dimension:
        issues.append({
            "code": "overall_uncertain_with_fake_dimension",
            "severity": "defect",
            "message": ("a dimension is definite Fake while the overall verdict "
                        "is Uncertain; either the overall is Fake, or that "
                        "dimension must be downgraded to Uncertain with the "
                        "unresolved contradiction named"),
        })
    if (overall == "Real"
            and local != "Tampered"
            and whole_callable
            and not measured_whole):
        issues.append({
            "code": "overall_real_with_unmeasured_whole",
            "severity": "defect",
            "capability": WHOLE,
            "tools": whole_tools,
            "message": ("overall verdict is Real while a whole-image origin tool "
                        "is unmeasured and still available; an absent local "
                        "finding is not positive evidence of authentic capture"),
        })
    if local == "Not applicable":
        issues.append({
            "code": "local_not_applicable_removed",
            "severity": "defect",
            "field": "local_manipulation",
            "value": local,
            "message": ("local_manipulation = Not applicable is no longer a "
                        "legal answer; whole-image generation and local editing "
                        "are independent. Use Tampered, Not tampered or "
                        "Uncertain from the local evidence."),
        })
    if (whole in ("Real", "AI-generated")
            and whole_served
            and not measured_whole):
        issues.append({
            "code": "whole_image_without_probe",
            "severity": "defect",
            "capability": WHOLE,
            "field": "whole_image_generation",
            "value": whole,
            "tools": whole_tools,
            "message": ("whole_image_generation is definite without a valid "
                        "whole-image origin measurement; the whole-image "
                        "question is unmeasured"),
        })
    if (local in ("Tampered", "Not tampered")
            and local_callable
            and not measured_local):
        issues.append({
            "code": "local_manipulation_without_trufor",
            "severity": "defect",
            "capability": LOCAL,
            "field": "local_manipulation",
            "value": local,
            "tools": local_tools,
            "message": ("local_manipulation is definite without a valid local "
                        "manipulation measurement; the local question is "
                        "unmeasured"),
        })
    if (local == "Uncertain"
            and local_callable
            and not measured_local):
        issues.append({
            "code": "local_uncertain_without_trufor",
            "severity": "defect",
            "capability": LOCAL,
            "field": "local_manipulation",
            "value": local,
            "tools": local_tools,
            "message": ("local_manipulation is Uncertain while a local tool is "
                        "still callable and unmeasured; the local question was "
                        "not actually investigated"),
        })
    if measured_whole and measured_local and text:
        local_tool_count = len(local_served)
        issues.extend(_mutual_validation_findings(
            text, measured_whole, measured_local, local_tool_count))
    if text and measured_local and local == "Tampered":
        candidate_only = LOCAL_CANDIDATE_ONLY.search(text)
        # A model that already supplies a localisation box and names the
        # same-region content has done the work this check asks for.  The
        # 2026-11-28 regression was caused by treating the cautious phrase
        # "仅提供候选" as a reason to erase such a Tampered answer.
        has_localisation = bool(candidate.get("suspicious_regions"))
        if (candidate_only and not _negated(text, candidate_only)
                and not has_localisation):
            issues.append({
                "code": "local_tampered_candidate_only",
                "severity": "defect",
                "phrase": candidate_only.group(0),
                "message": ("local_manipulation is Tampered while the text "
                            "describes the local evidence as only a candidate "
                            "or not proof; either name a supported content "
                            "change or use local Uncertain"),
            })
    if text and measured_local and local == "Tampered":
        match = PROCESS_CLAIM.search(text)
        if match:
            prefix = _clause_prefix(text, match.start(), 24)
            negated = bool(re.search(
                r"(?:不能|无法|不应|不要|不可|并未|没有|并非|不是|不|"
                r"未发现|未见|未显示|未确认|不能确认|无法确认)",
                prefix, re.I))
            if not negated:
                issues.append({
                    "code": "edit_process_claim",
                    "severity": "wording",
                    "phrase": match.group(0),
                    "message": ("an anomaly map is a response, not an edit "
                                "history; do not assert which edit was performed"),
                })
    return _filter_layer(issues, layer)


def actionable(issues: Iterable[dict]) -> List[dict]:
    return [issue for issue in issues or []
            if issue.get("code") in ACTIONABLE]


def _call_tags(tools) -> str:
    tools = [str(tool) for tool in (tools or []) if tool]
    return "、".join(f"<call_{tool}>" for tool in tools)


def _tool_phrase(issue: dict, fallback: str) -> str:
    tags = _call_tags(issue.get("tools"))
    return tags or fallback


def coverage_final_note(issues: Iterable[dict],
                        registry: Optional[CapabilityRegistry] = None) -> str:
    """Rewrite-only coverage feedback for a final-permission review turn.

    Used only when the controller has decided there is no applicable callable
    expert or no remaining budget.  It keeps the main coverage standards but
    contains no tool-call instruction/tag so prompt, parser and controller
    agree on a rewrite-only turn.  The normal coverage_note is unchanged.
    """
    issues = list(issues or [])
    lines = [
        "[System: 证据覆盖检查（仅重写裁决轮）：以下分项、总体标签关系或措辞"
        "没有得到本会话的测量支持，且当前没有可用于补测的适用工具或剩余预算。"
        "本轮不要输出工具调用；请在不伪造测量、不把未测量写成已调查的前提下"
        "修正以下问题，并如实说明测量缺失或限制。"
    ]
    for issue in issues:
        code = issue.get("code")
        if code == "overall_not_fake_with_local_tampered":
            lines.append(
                "- local_manipulation=Tampered，但总体 verdict 不是 Fake。"
                "项目规则要求局部确认 Tampered 时总体必须是 Fake。请把总体"
                "改为 Fake，或说明为什么该局部 Tampered 不成立并降级局部。")
        elif code == "overall_real_with_whole_fake_evidence":
            lines.append(
                "- 总体 verdict=Real，但整图工具的有效测量指向 Fake（如 PROBE "
                "落在增强/大幅增强档）。PROBE 强档增强整图 AI 生成嫌疑，可支持"
                "总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部"
                "编辑。请重新权衡总体，或说明该分数在本案不适用的具体反证，"
                "并把总体改为 Uncertain。")
        elif code == "overall_fake_without_support":
            lines.append(
                "- 总体 verdict=Fake，但局部不是 Tampered，且没有整图工具的"
                "有效测量指向 Fake。当前不能补测；请改为 Uncertain 并说明缺口，"
                "不要把局部自然解释或未测量的整图来源当成 Fake 依据。")
        elif code == "whole_image_without_probe":
            lines.append(
                "- whole_image_generation=" + str(issue.get("value"))
                + "，但本会话没有整图来源能力的有效测量。整图生成分项应写 "
                "Uncertain，或明确说明非整图来源的依据边界；不要把局部工具的"
                "高分改写成整图生成结论。整图生成与局部编辑独立，不要因为整图"
                "改为 Uncertain 就把局部分项改成 Not applicable；局部仍按局部"
                "能力测量/同区域内容写 Tampered、Not tampered 或 Uncertain。"
                "若局部只是 Not tampered，总体 Real 也仍缺正向真实证据，需同时"
                "把总体改为 Uncertain 或说明已有正向依据的边界。")
        elif code == "local_manipulation_without_trufor":
            lines.append(
                "- local_manipulation=" + str(issue.get("value"))
                + "，但本会话没有局部能力的有效测量；当前不能补测。局部问题"
                "未测时只能如实写合法值 Uncertain，并明确说明是尚未调用/缺乏"
                "可用局部工具，不能把未测量当作已调查；不能使用“未测量”等非法 "
                "local_manipulation 值。整图生成与局部编辑独立，不能用整图生成"
                "判局部为 Not applicable；总体真伪由唯一的 overall verdict 回答；"
                "局部 Tampered 时总体必须是 Fake。")
        elif code == "local_uncertain_without_trufor":
            lines.append(
                "- local_manipulation=Uncertain，但本会话没有局部能力的有效测量；"
                "当前不能补测。不要在没有局部测量时把 Uncertain 当作已完成调查；"
                "本轮只能如实保留合法值 Uncertain，并在文字中明确说明是尚未调用"
                "或没有可用局部工具的限制（不能写成“未测量”等非法值）。整图 "
                "AI-generated 不会使局部变成 Not applicable。")
        elif code == "local_not_applicable_removed":
            lines.append(
                "- local_manipulation=Not applicable 已不再是合法输出。整图生成"
                "与局部编辑是两个独立问题，生成图也可能被后续局部篡改。"
                "请只按局部能力测量/同区域内容写 Tampered、Not tampered 或 "
                "Uncertain；若 whole=AI-generated，总体仍必须是 Fake。")
        elif code == "cross_task_mutual_validation":
            lines.append(
                "- “" + str(issue.get("phrase")) + "”把整图来源能力和局部能力"
                "写成相互验证/相互支持。两者测量不同问题，只能分别说明各自"
                "贡献；若同一句已经否定该说法，可保留否定表述。这条检查覆盖 "
                "reasoning 和报告全文。")
        elif code == "edit_process_claim":
            lines.append(
                "- “" + str(issue.get("phrase")) + "”从异常图断言了具体编辑"
                "过程。异常图只是响应候选，不是编辑历史；请改为描述响应位置/"
                "强度及其局限。")
        elif code == "overall_real_with_fake_dimension":
            lines.append(
                "- 总体 verdict=Real，但整图生成分项为 AI-generated 或局部分项为 "
                "Tampered。Real 要求本次检查没有足以支持目标局部篡改的证据；"
                "若分项确有 Fake 支持，总体应为 Fake，或明确说明证据冲突。")
        elif code == "overall_fake_without_fake_dimension":
            lines.append(
                "- 总体 verdict=Fake，但两个分项都没有支持整图生成或局部篡改。"
                "Fake 需要至少一个目标分项有证据支持；当前不能补测，请修正"
                "分项或把总体改为 Uncertain 并说明未决问题。")
        elif code == "overall_uncertain_with_fake_dimension":
            lines.append(
                "- 只要 whole_image_generation=AI-generated（即使 local="
                "Uncertain），总体必须是 Fake；只要 local_manipulation="
                "Tampered（即使 whole=Uncertain），总体也必须是 Fake。"
                "若认为该分项本身不可靠，应先把该分项改为 Uncertain 并在报告中"
                "说明未决矛盾；不能用“另一个维度未测”作为总体 Uncertain 的理由。")
        elif code == "overall_real_with_unmeasured_whole":
            lines.append(
                "- 总体 verdict=Real，但整图来源能力仍可调用却未测量（整图分项"
                "可能写成了 Real 或 Uncertain）。当前不能补测；局部“未发现篡改”"
                "只排除了一个方向，不能单独证明整图真实；请把总体改为 Uncertain "
                "或说明已有的正向真实证据及其边界。")
        elif code == "local_tampered_candidate_only":
            lines.append(
                "- “" + str(issue.get("phrase")) + "”说明你把局部证据当作"
                "“仅候选/非证明”，但 local_manipulation 写成了 Tampered。"
                "Tampered 需要能说明被支持的内容变化和同区域响应；若只有候选，"
                "请改为 Uncertain。若把局部改为 Uncertain，请同时检查总体：只要 "
                "whole_image_generation=AI-generated，整图仍是 Fake 分项，总体必须"
                "保持 Fake，不能改成 Uncertain；只有整图分项也降为 Uncertain 时，"
                "才按无 Fake 分项改为 Real 或 Uncertain。")
    lines.append(
        "如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是"
        "没有适用工具；不要为了保持原结论而编造测量。]")
    return "\n".join(lines)


def coverage_note(issues: Iterable[dict],
                  registry: Optional[CapabilityRegistry] = None) -> str:
    """One targeted correction; it never supplies a label."""
    issues = list(issues or [])
    cap_registry = registry or load_registry()
    local_ids = list(cap_registry.call_ids_for(LOCAL))
    whole_ids = list(cap_registry.call_ids_for(WHOLE))
    lines = [
        "[System: 证据覆盖检查：以下分项、总体标签关系或措辞没有得到本会话的测量支持。"
        "请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> "
        "简要说明并重新输出 <verdict>。"
        "若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；"
        "同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；"
        "任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。"
    ]
    for issue in issues:
        code = issue.get("code")
        if code == "overall_not_fake_with_local_tampered":
            lines.append(
                "- local_manipulation=Tampered，但总体 verdict 不是 Fake。"
                "新版只有一个总体真伪判断；局部确认 Tampered 时总体必须是 "
                "Fake，整图字段由控制器同步为 Fake。请把总体改为 Fake，"
                "或在报告中说明为什么该局部 Tampered 不成立并降级局部。")
        elif code == "overall_real_with_whole_fake_evidence":
            lines.append(
                "- 总体 verdict=Real，但整图工具的有效测量指向 Fake（如 PROBE "
                "落在增强/大幅增强档）。PROBE 强档增强整图 AI 生成嫌疑，可支持"
                "总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部"
                "编辑。它不是单独的“整图 AI-generated”分项；请重新权衡总体，"
                "或说明该分数在本案不适用的具体反证，并把总体改为 Uncertain。")
        elif code == "overall_fake_without_support":
            lines.append(
                "- 总体 verdict=Fake，但局部不是 Tampered，且没有整图工具的"
                "有效测量指向 Fake。请补测能支持总体 Fake 的工具，或改为 "
                "Uncertain 并说明缺口；不要把局部自然解释或未测量的整图来源"
                "当成 Fake 依据。")
        elif code == "whole_image_without_probe":
            tools = _tool_phrase(issue, _call_tags(whole_ids) or "对应的整图来源工具")
            lines.append(
                f"- whole_image_generation={issue.get('value')}，但本会话没有 "
                "整图来源能力的有效测量。局部证据可以支持总体 Fake，但整图生成分项"
                f"应写 Uncertain，或明确说明非整图来源的依据边界；可用的整图工具："
                f"{tools}。不要把局部工具的高分改写成整图生成结论。整图生成与局部"
                "编辑独立，不要因为整图改为 Uncertain 就把局部分项改成 Not "
                "applicable；局部仍按局部能力测量/同区域内容写 Tampered、"
                "Not tampered 或 Uncertain。若局部只是 Not tampered，总体 Real "
                "也仍缺正向真实证据，必须同时改总体或补测整图工具。")
        elif code == "local_manipulation_without_trufor":
            tools = _tool_phrase(issue, _call_tags(local_ids) or "对应的局部工具")
            lines.append(
                f"- local_manipulation={issue.get('value')}，但本会话没有局部能力"
                f"的有效测量。可用的局部工具：{tools}。请先调用其中一位"
                f"（只输出一个 <call_x>）；局部问题未测时应写 Uncertain。"
                "一位局部工具有效测量即可覆盖局部问题，不要求把同类工具全部调用"
                "一遍；若跳过另一位，说明它能补充什么、为什么本案可以跳过。"
                "调用后若局部高分且同区域有高响应，局部写 Tampered 并说明响应"
                "区域与内容；若低分/无高响应，局部写 Not tampered（不是 Not "
                "applicable）。总体真伪由唯一的 overall verdict 回答；局部 "
                "Tampered 时总体必须是 Fake。")
        elif code == "local_uncertain_without_trufor":
            tools = _tool_phrase(issue, _call_tags(local_ids) or "对应的局部工具")
            lines.append(
                "- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，"
                f"而局部工具仍可调用：{tools}。请先输出一个局部 <call_x> 再结案；"
                "一位局部工具有效测量即可覆盖局部问题，不要求全部调用。"
                "调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，"
                "按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作"
                "已调查；整图 AI-generated 不会使局部变成 Not applicable。")
        elif code == "local_not_applicable_removed":
            lines.append(
                "- local_manipulation=Not applicable 已不再是合法输出。整图生成"
                "与局部编辑是两个独立问题，生成图也可能被后续局部篡改。"
                "请只按局部能力测量/同区域内容写 Tampered、Not tampered 或 "
                "Uncertain；若 whole=AI-generated，总体仍必须是 Fake。")
        elif code == "cross_task_mutual_validation":
            lines.append(
                f"- “{issue.get('phrase')}”把整图来源能力和局部能力写成相互验证/"
                "相互支持。两者测量不同问题，只能分别说明各自贡献；例如改为"
                "“整图来源支持整图真实；局部能力支持局部无篡改；两者回答不同"
                "问题，不能合并成相互验证”。若同一句已经否定该说法，可保留"
                "否定表述。这条检查覆盖 reasoning 和报告全文，只改 report 不够。")
        elif code == "edit_process_claim":
            lines.append(
                f"- “{issue.get('phrase')}”从异常图断言了具体编辑过程。异常图"
                "只是响应候选，不是编辑历史；请改为描述响应位置/强度及其局限。")
        elif code == "overall_real_with_fake_dimension":
            lines.append(
                "- 总体 verdict=Real，但整图生成分项为 AI-generated 或局部分项为 "
                "Tampered。Real 要求本次检查没有足以支持目标局部篡改的证据；"
                "若分项确有 Fake 支持，总体应为 Fake，或明确说明证据冲突。")
        elif code == "overall_fake_without_fake_dimension":
            lines.append(
                "- 总体 verdict=Fake，但两个分项都没有支持整图生成或局部篡改。"
                "Fake 需要至少一个目标分项有证据支持；请补测/修正分项，"
                "或把总体改为 Uncertain 并说明未决问题。")
        elif code == "overall_uncertain_with_fake_dimension":
            lines.append(
                "- 只要 whole_image_generation=AI-generated（即使 local="
                "Uncertain），总体必须是 Fake；只要 local_manipulation="
                "Tampered（即使 whole=Uncertain），总体也必须是 Fake。"
                "若你认为该分项本身不可靠（例如整图分数与视觉冲突），请先把"
                "该分项改为 Uncertain 并在报告中说明未决矛盾；不能只以"
                "“另一个维度未测”为总体 Uncertain 的理由，也不能保留确定"
                "Fake 分项而总体 Uncertain。")
        elif code == "overall_real_with_unmeasured_whole":
            tools = _tool_phrase(issue, _call_tags(whole_ids) or "对应的整图工具")
            lines.append(
                "- 总体 verdict=Real，但整图来源能力仍可调用却未测量（整图分项"
                f"可能写成了 Real 或 Uncertain）。可用的整图工具：{tools}。"
                "局部“未发现篡改”只排除了一个方向，不能单独证明整图真实；"
                "请调用一个整图工具，或说明已有的正向真实证据，或把总体改为 "
                "Uncertain。")
        elif code == "local_tampered_candidate_only":
            lines.append(
                f"- “{issue.get('phrase')}”说明你把局部证据当作“仅候选/非证明”，"
                "但 local_manipulation 写成了 Tampered。Tampered 需要能说明"
                "被支持的内容变化和同区域响应；若只有候选，请改为 Uncertain。\n"
                "  若把局部改为 Uncertain，请同时检查总体：只要 "
                "whole_image_generation=AI-generated，整图仍是 Fake 分项，"
                "总体必须保持 Fake，不能改成 Uncertain；只有整图分项也降为 "
                "Uncertain 时，才按无 Fake 分项改为 Real 或 Uncertain。")
    lines.append(
        "如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是"
        "没有适用工具；不要为了保持原结论而编造测量。]")
    return "\n".join(lines)
