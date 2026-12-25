"""Shared deep-judgement policy for local candidate evidence."""

CANDIDATE_EVIDENCE_POLICY_EN = (
    "PROBE is whole-image evidence for the single overall truth verdict. Read "
    "its raw score in five bands: [0,0.2) greatly weakens whole-image "
    "AI-generation suspicion; [0.2,0.4) weakens it; [0.4,0.6) is near the "
    "discriminant threshold and is only a weak directional signal; [0.6,0.8) "
    "strengthens it; [0.8,1] greatly strengthens it. A sufficiently strong "
    "score can support overall Fake. Lower bands weaken suspicion but do not "
    "by themselves establish overall Real, and do not exclude local "
    "manipulation. Natural appearance or a low local score does not cancel a "
    "strong global score. PROBE neither supports nor excludes local "
    "manipulation, and it is not a separate 'whole image AI-generated' field. "
    "Judge the local question first from local-expert evidence and the "
    "same-region original. Read each candidate's precomputed fields "
    "`strong_candidate`, `strength_basis`, `response_band`, `reliability_band`, "
    "and each expert's own numbers under `per_source`; never transfer one "
    "expert's response or reliability to the other. `strong_candidate` is an "
    "evidence-strength flag, not a label: TruFor is strong iff its own-region "
    "mean response is >= 0.75 and same-region reliability is >= 0.60; PIM is "
    "strong iff its own-region mean response is >= 0.90 (PIM has no "
    "reliability map, so a high response is not the same as high reliability). "
    "Evidence sufficiency: (1) a strong TruFor own-region response with high "
    "same-region reliability, and no specific same-region counter-evidence, can "
    "independently support local Tampered and its candidate bbox; you need not "
    "first see what changed or name the edit method. (2) A TruFor response "
    "that is high but with medium/low reliability is judged together with the "
    "original image, response location and shape, region structure, and any "
    "other expert evidence; response strength alone is not high reliability. "
    "(3) A strong PIM own-region response is important local-anomaly evidence. "
    "PIM has no reliability map; judge it from the response location, spatial "
    "distribution, original content, and other visible evidence. When those "
    "make the doubt sufficient, PIM can independently support local Tampered "
    "without requiring TruFor confirmation. (4) When TruFor and PIM both "
    "provide valid own-region responses in the same region, they corroborate "
    "each other. (5) If PIM does not reproduce an anomaly in the requested "
    "review region, that only means it gives no second-expert same-region "
    "support there; it does not directly negate TruFor's independent evidence. "
    "(6) When TruFor and PIM respond in different regions, evaluate each region "
    "separately and never describe them as same-region mutual corroboration. "
    "(7) Not finding a natural-structure explanation does not by itself upgrade "
    "weak evidence into strong evidence. If a candidate assessment is 支持编辑, "
    "local Tampered is required and the overall verdict MUST be Fake; do not "
    "leave local Uncertain only because you cannot see the content change. "
    "'Looks natural' is not counter-evidence; generic natural background or "
    "texture does not explain a high-response hotspot. Naming only a scene "
    "category (background, trees, grass, sky, texture) is not a specific "
    "structure; name a concrete object, boundary or text whose location and "
    "shape match the hotspot. If reliability is low, the evidence is "
    "insufficient, or the doubt remains unresolved after combining the "
    "available evidence, local may stay Uncertain. If a candidate is exactly a "
    "visible watermark or another non-content structure, mark that candidate "
    "可解释 and exclude that candidate only; the exception applies only where "
    "the visible watermark's specific location and shape explain the hotspot, "
    "and every other candidate is judged independently. A non-content structure "
    "means a visible watermark, logo, timestamp, border or UI overlay; natural "
    "background, trees, grass, sky, terrain and texture are image content, NOT "
    "a non-content structure, and cannot use the watermark exception. This "
    "watermark exception overrides the strong same-region rule only for that "
    "candidate; it does not clear another candidate and does not by itself make "
    "the whole local label Not tampered. The local label is Not tampered only "
    "when every material candidate is explained or no candidate supports "
    "editing. Local Tampered does not imply AI-generated: overall truth is "
    "judged once from all evidence. The upper PROBE bands strengthen "
    "whole-image AI-generation suspicion and a sufficiently strong score can "
    "support overall Fake; the lower bands weaken suspicion but do not by "
    "themselves establish overall Real and do not exclude local manipulation. "
    "Do not set overall Uncertain solely because PROBE is uncalibrated or not "
    "localizing; with specific image counter-evidence or a case-specific "
    "applicability problem, state it. Visual naturalness or a low local score "
    "alone does not override PROBE. The model makes the final label; the "
    "controller fills the compatibility whole_image_generation field from it."
)

CANDIDATE_EVIDENCE_POLICY_CN = (
    "PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) "
    "大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，"
    "只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。"
    "足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。"
    "画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。"
    "先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、"
    "`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；"
    "不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签："
    "TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90"
    "（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性："
    "（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，"
    "无需先肉眼看出改了什么或确定编辑手法；"
    "（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，"
    "不能把响应强度直接等同于高可靠性；"
    "（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，"
    "证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；"
    "（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；"
    "（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；"
    "（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；"
    "（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。"
    "若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。"
    "“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）"
    "不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，"
    "局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；"
    "水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。"
    "非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，"
    "不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。"
    "只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；"
    "总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，"
    "但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；"
    "若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。"
    "最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。"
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

# §14.197 A1 fast wording (§14.199.2b: fast only; deep B0 keeps the
# original constants above unchanged).
CANDIDATE_EVIDENCE_POLICY_EN_FAST = (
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

CANDIDATE_EVIDENCE_POLICY_CN_FAST = (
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

