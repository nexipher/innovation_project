"""Shared deep-judgement policy for local candidate evidence."""

CANDIDATE_EVIDENCE_POLICY_EN = (
    "PROBE is whole-image evidence for the single overall verdict: lower bands weaken whole-image "
    "AI-generation suspicion; upper bands strengthen it; a sufficiently strong score can support Fake, while "
    "lower bands do not by themselves establish Real and do not exclude local editing. Natural appearance or "
    "a low local score does not cancel a strong global score. PROBE neither supports nor excludes local "
    "manipulation and is not a separate 'whole image AI-generated' field. Read local candidates' existing "
    "fields `strong_candidate`, `strength_basis`, `response_band`, `reliability_band` and `per_source`; never "
    "transfer values across experts or multiply response by reliability. `strong_candidate` is an "
    "evidence-strength flag, not a label or necessary condition: TruFor strong = own-region mean response >= "
    "0.75 and same-region reliability >= 0.60; PIM strong = own-region mean response >= 0.90 (no reliability "
    "map). High response with medium/low reliability remains a useful lead and may support Tampered after "
    "synthesis; do not reject it or choose Not tampered/Uncertain solely because reliability is below 0.60. A "
    "strong candidate does not automatically decide the label; a non-strong candidate may support Tampered "
    "with concrete content, spatial and other valid evidence. Same-region TruFor/PIM responses corroborate "
    "but do not prove the same edit fact; missing PIM same-region response does not negate TruFor; different "
    "regions are judged separately. Explaining away requires the specific original structure whose location "
    "and shape match the hotspot; the visible-watermark/logo/timestamp/border/UI exception applies only to "
    "that matching candidate, while natural background/texture is content. If a candidate is 支持编辑, local "
    "Tampered and overall Fake are required; do not leave local Uncertain only because you cannot see the "
    "content change. Local Not tampered is valid only when every material candidate is explained or no "
    "candidate supports editing. The model makes the final label; the controller fills the compatibility "
    "whole_image_generation field from it."
)

CANDIDATE_EVIDENCE_POLICY_CN = (
    "PROBE 是整图证据，只服务总体 verdict：低档减弱整图 AI 生成嫌疑，不单独建立 Real，也不排除局部编辑；高档增强嫌疑，足够强可支持 Fake；画面自然或局部低分不能压过强全局分数。PROBE "
    "不判断局部编辑，也不是单独“整图 AI 生成”字段。局部候选沿用 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band`、`"
    "per_source`，不得跨专家搬用或把响应与可靠性相乘。`strong_candidate` 是证据强度标记，不是标签或必要条件：TruFor 强=自有响应≥0.75且同区可靠性≥0.60；PIM "
    "强=自有响应≥0.90（无可靠性图）。高响应+中低可靠性仍是有效线索，综合后可支持 Tampered，不得仅因可靠性<0.60 直接判 Not "
    "tampered/Uncertain。强候选不自动决定标签，非强候选可结合具体内容、空间与其他有效证据支持 Tampered。同区 TruFor/PIM 响应可相互补充但不证明同一编辑事实；PIM "
    "未同区复现不否定 TruFor 独立证据；不同区域分别判断。排除热区需指出位置形状吻合的具体原图结构；可见水印/logo/时间戳/边框/UI "
    "例外只适用于该候选，自然背景/纹理属于图像内容。判“支持编辑”时局部必须 Tampered 且总体 Fake，不得仅因看不出内容变化而保留局部 Uncertain；所有 material "
    "候选均被解释或没有候选支持编辑时才判局部 Not tampered。最终标签由模型决定；控制器只填兼容的 whole_image_generation "
    "字段。"
)

# ---------------------------------------------------------------------------
# §14.138 candidate-strength assessment (single source of truth)
#
# Strong-candidate status is an evidence-strength flag, NOT a label.  The
# thresholds are the existing §14.113.1 / §14.136 thresholds and are kept
# unchanged:
#   * TruFor: own-region mean response >= 0.75 AND same-region reliability
#     >= 0.60.
#   * PIM (no reliability map): own-region mean response >= 0.90.
# The helper is shared by controller._candidate_is_strong() and the
# model-visible candidate pack so the model never has to guess the band rules.
# ---------------------------------------------------------------------------

TRUFOR_STRONG_MEAN_RESPONSE = 0.75
TRUFOR_STRONG_RELIABILITY = 0.60
PIM_STRONG_MEAN_RESPONSE = 0.90


def _number(value):
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def trufor_strength_assessment(mean_response, reliability) -> dict:
    """Per-expert TruFor strength flag and human-readable basis (no numbers)."""
    mean = _number(mean_response)
    rel = _number(reliability)
    response_strong = mean is not None and mean >= TRUFOR_STRONG_MEAN_RESPONSE
    reliability_strong = rel is not None and rel >= TRUFOR_STRONG_RELIABILITY
    strong = bool(response_strong and reliability_strong)
    if mean is None:
        basis = "区域响应不可用，无法判定为强候选"
    elif rel is None:
        if response_strong:
            basis = "区域响应达到强档要求，同区可靠性不可用，不能判定为强候选"
        else:
            basis = "区域响应未达到强档要求，同区可靠性不可用，不能判定为强候选"
    elif strong:
        basis = "区域响应达到强档要求，同区可靠性达到强档要求"
    elif response_strong:
        basis = "区域响应达到强档要求，同区可靠性未达到强档要求"
    elif reliability_strong:
        basis = "区域响应未达到强档要求，同区可靠性达到强档要求"
    else:
        basis = "区域响应未达到强档要求，同区可靠性未达到强档要求"
    return {
        "source": "trufor",
        "mean_response": mean,
        "reliability": rel,
        "strong_candidate": strong,
        "strength_basis": basis,
    }


def pim_strength_assessment(mean_response) -> dict:
    """Per-expert PIM strength flag and basis.

    PIM has no reliability map.  A high response is strong local-anomaly
    evidence, but it is not the same thing as high reliability.
    """
    mean = _number(mean_response)
    strong = bool(mean is not None and mean >= PIM_STRONG_MEAN_RESPONSE)
    if mean is None:
        basis = "PIM 区域响应不可用，无法判定为强响应候选（PIM 无独立可靠性图）"
    elif strong:
        basis = "PIM 区域响应达到强档要求（PIM 无独立可靠性图，高响应不等同于高可靠性）"
    else:
        basis = "PIM 区域响应未达到强档要求（PIM 无独立可靠性图，高响应不等同于高可靠性）"
    return {
        "source": "pim",
        "mean_response": mean,
        "reliability": None,
        "strong_candidate": strong,
        "strength_basis": basis,
    }


def candidate_strength_assessment(candidate: dict) -> dict:
    """Return per-source and aggregate strength assessment for one candidate.

    Values are taken from each expert's own ``per_source`` entry.  Top-level
    ``mean_response``/``reliability`` are only used as a fallback when the
    candidate belongs to a single expert (never to mix one expert's number
    into the other expert's judgment).
    """
    candidate = candidate if isinstance(candidate, dict) else {}
    sources = [str(item) for item in (candidate.get("sources") or [])
               if isinstance(item, (str, int))]
    per_source = candidate.get("per_source") if isinstance(candidate.get("per_source"), dict) else {}
    experts = []
    for expert in list(per_source.keys()) + [s for s in sources if s not in per_source]:
        if expert in ("trufor", "pim") and expert not in experts:
            experts.append(expert)
    assessments = {}
    for expert in experts:
        data = per_source.get(expert) if isinstance(per_source.get(expert), dict) else {}
        if expert == "trufor":
            mean = data.get("mean_response")
            rel = data.get("reliability")
            if mean is None and "trufor" in sources and len(sources) == 1:
                mean = candidate.get("mean_response")
            if rel is None and "trufor" in sources and len(sources) == 1:
                rel = candidate.get("reliability")
            assessments[expert] = trufor_strength_assessment(mean, rel)
        elif expert == "pim":
            mean = data.get("mean_response")
            if mean is None and "pim" in sources and len(sources) == 1:
                mean = candidate.get("mean_response")
            assessments[expert] = pim_strength_assessment(mean)
    strong = any(item.get("strong_candidate") for item in assessments.values())
    if len(assessments) == 1:
        basis = next(iter(assessments.values()))["strength_basis"]
    elif assessments:
        basis = "；".join(
            f"{expert}: {item['strength_basis']}"
            for expert, item in assessments.items())
    else:
        basis = "无可用专家响应，不能判定为强候选"
    return {
        "sources": experts,
        "per_source": assessments,
        "strong_candidate": bool(strong),
        "strength_basis": basis,
    }
