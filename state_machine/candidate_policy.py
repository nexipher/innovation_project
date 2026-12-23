"""Shared deep-judgement policy for local candidate evidence.

Thresholds and core policy live once here and are reused by the prompt,
controller strength flags and feedback text (§14.190).
"""

TRUFOR_STRONG_MEAN_RESPONSE = 0.75
TRUFOR_STRONG_RELIABILITY = 0.60
PIM_STRONG_MEAN_RESPONSE = 0.90

CANDIDATE_EVIDENCE_POLICY_EN = (
    "PROBE is whole-image evidence for the single overall truth verdict. "
    "A sufficiently strong upper-band score strengthens overall Fake suspicion; "
    "lower bands weaken suspicion but do not by themselves establish overall "
    "Real and do not exclude local manipulation. PROBE neither supports nor "
    "excludes local manipulation, is not a separate 'whole image AI-generated' "
    "field, and cannot prove that the entire image was AI-generated or "
    "distinguish an AI-generated base from later local editing. Judge the local "
    "question from local-expert evidence and the same-region original. Read each "
    "candidate's precomputed `strong_candidate`, `strength_basis`, "
    "`response_band`, `reliability_band` and each expert's own numbers under "
    "`per_source`; never transfer one expert's response or reliability to the "
    "other. `strong_candidate` is evidence strength, not a label: TruFor is "
    f"strong iff its own-region mean response >= {TRUFOR_STRONG_MEAN_RESPONSE:.2f} "
    f"and same-region reliability >= {TRUFOR_STRONG_RELIABILITY:.2f}; PIM is "
    f"strong iff its own-region mean response >= {PIM_STRONG_MEAN_RESPONSE:.2f} "
    "(PIM has no reliability map, so high response is not high reliability). "
    "Evidence sufficiency: (1) strong TruFor response with high same-region "
    "reliability and no specific same-region counter-evidence can independently "
    "support local Tampered and its candidate bbox; visible subtlety is not "
    "counter-evidence. (2) High TruFor response with medium/low reliability is "
    "judged with original content, response location/shape, region structure "
    "and other expert evidence; response strength alone is not high reliability. "
    "(3) Strong PIM own-region response is important local-anomaly evidence and, "
    "with its location, spatial distribution, original content and other visible "
    "evidence, can independently support Tampered without requiring TruFor "
    "confirmation. (4) Valid own-region TruFor and PIM responses in the same "
    "verified region corroborate each other; different regions are evaluated "
    "separately and never called same-region mutual corroboration. (5) PIM not "
    "reproducing an anomaly in the requested review region adds no second-expert "
    "same-region support there but does not directly negate TruFor's independent "
    "evidence. (6) Not finding a natural-structure explanation does not upgrade "
    "weak evidence into strong evidence. (7) A non-strong candidate may still "
    "support Tampered with other valid evidence; otherwise use local Uncertain. "
    "Explaining a hotspot requires the specific original structure whose "
    "location and shape match it; generic background/texture or scene category "
    "is not a counter-example. A visible watermark/logo/timestamp/border/UI "
    "overlay applies only to that candidate (mark it 可解释 and exclude only "
    "it); natural background, trees, grass, sky, terrain and texture are content, "
    "not a non-content exception. A candidate marked 支持编辑 requires local "
    "Tampered and overall Fake. Local Tampered does not imply AI-generation: "
    "overall truth is judged once from all evidence. The model decides; the "
    "controller only fills the compatibility whole_image_generation field."
)

CANDIDATE_EVIDENCE_POLICY_CN = (
    "PROBE 是整图证据，只服务唯一的总体真伪 verdict：高分档增强总体 Fake 嫌疑，"
    "低分档减弱生成嫌疑但不单独建立 Real，也不排除局部编辑；PROBE 不判断局部，"
    "不能证明整张图都由 AI 生成，也不能区分 AI 生成底图与后续局部编辑。"
    "局部先看局部专家证据与同区原图。阅读每个候选的预计算字段 "
    "`strong_candidate`、`strength_basis`、`response_band`、`reliability_band` "
    "及 `per_source` 各专家数值，不得挪借用另一专家的响应或可靠性。"
    f"`strong_candidate` 是证据强度不是标签：TruFor 强候选=自有区域平均响应≥"
    f"{TRUFOR_STRONG_MEAN_RESPONSE:.2f} 且同区可靠性≥"
    f"{TRUFOR_STRONG_RELIABILITY:.2f}；PIM 强候选=自有区域平均响应≥"
    f"{PIM_STRONG_MEAN_RESPONSE:.2f}（PIM 无可靠性图，高响应不等同高可靠性）。"
    "充分性：TruFor 强响应+高同区可靠性且无具体同区反证可独立支持局部 Tampered；"
    "响应高但可靠性中低须结合原图内容、响应位置/形状、区域结构及其他专家结果；"
    "PIM 强响应结合位置、分布、原图内容与其他可见证据可独立支持 Tampered，"
    "不要求 TruFor 确认；TruFor 与 PIM 在同一实际重叠区域可相互印证，"
    "不同区域分别评价，不得写成同区互证；PIM 未在复核区域复现异常只说明缺少"
    "第二位专家的同区支持，不直接否定 TruFor 独立证据；找不到自然结构解释不能"
    "把弱证据升级为强证据。候选判“支持编辑”则局部 Tampered、总体 Fake；"
    "非强候选可结合其他有效证据支持 Tampered，否则保留 Uncertain。"
    "排除热区必须指出位置/形状吻合的具体原图结构，泛泛背景/纹理/场景类别不是反证。"
    "可见水印、logo、时间戳、边框或 UI 叠加只排除该候选；自然背景、树木、草地、"
    "天空、地形和纹理属于内容，不能套用水印例外。局部 Tampered 不推出整图 AI "
    "生成；模型决定标签，控制器只填充兼容字段。"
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
