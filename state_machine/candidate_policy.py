"""Shared deep-judgement policy for local candidate evidence."""

CANDIDATE_EVIDENCE_POLICY_EN = (
    "VISUAL OBSERVATION VS LOCAL EXPERT EVIDENCE: local edits may be blended, "
    "redrawn, re-encoded or otherwise made hard to see; an edit may leave no "
    "visible trace. Visual observation describes scene content, spatial "
    "relations, semantic oddities and possible non-edit explanations; local "
    "experts measure anomaly signals that may not be directly visible. Reliable "
    "and sufficient expert evidence should be adopted: no visible abnormality, "
    "natural appearance, no visible seam, a plausible-looking object, or inability "
    "to describe the editing process is NOT a concrete same-region counter-example "
    "and cannot by itself veto strong expert evidence. Distinguish (1) no visible "
    "edit trace from (2) a concrete same-region counter-example: only (2) — an "
    "actually visible structure in the original whose location, shape and extent "
    "explain the hotspot (for example a watermark, logo, timestamp, border, text, "
    "reflection or real object edge) — can challenge strong expert evidence. "
    "Guessing that a watermark, compression artifact or natural texture might "
    "exist is insufficient; a specific exclusion explains only its named candidate "
    "and never dismisses another independent content hotspot. When expert evidence "
    "is weak, same-region reliability is limited, or experts conflict, combine it "
    "with original content, spatial relations and other expert results. "
    "TRUFOR READING: keep separate (a) the image-level anomaly score (overall "
    "signal of local anomaly in the image), (b) the candidate's region mean "
    "response (strength at that candidate), (c) same-region reliability "
    "(confidence in that region) and (d) peaks outside the region (never transfer "
    "to another region). Do not multiply them into a score. `strong_candidate` and "
    "`strength_basis` are evidence-strength fields, not labels: TruFor is strong iff its own-region "
    "mean response >= 0.75 AND same-region reliability >= 0.60; PIM is strong iff "
    "its own-region mean response >= 0.90 (PIM has no reliability map; a high "
    "response is not high reliability). Evidence sufficiency: (1) a strong TruFor "
    "own-region response with high same-region reliability and no valid same-region "
    "counter-evidence can independently support local Tampered and overall Fake, "
    "even if the content looks natural, the edit is invisible or the original "
    "content cannot be reconstructed; the report may say no visible trace was "
    "seen while noting the reliable local measurement, and keeps the candidate "
    "bbox. (2) High response with medium/low reliability is judged together with "
    "covered content, surroundings, candidate shape, local visual suspicion and "
    "any PIM evidence; low reliability reduces independent support but does not "
    "automatically negate the region anomaly or force Uncertain. A strong PIM "
    "own-region response with content support can independently support Tampered "
    "without requiring TruFor confirmation. (3) Low response "
    "or non-strong candidates: check concrete visual suspicion, other valid expert "
    "evidence and independent anomaly regions; do not deny editing solely because "
    "a candidate is below the strong threshold, and do not upgrade weak evidence "
    "merely because no natural explanation is found. "
    "TRUFOR-PIM REGION FUSION: PIM is map-only with no image-level score and no "
    "confidence map; its response map does not carry TruFor's score or reliability "
    "meaning. When both local experts returned, compare each candidate region: "
    "candidate ID, position and covered content; TruFor's actual response and "
    "reliability there; PIM's actual response there; each expert's own candidates "
    "and spatial relation; and any actual original structure explaining the "
    "anomaly. (4) Valid same-region responses from both experts can strengthen "
    "each other; both need not reach their highest band. With concrete image "
    "content and no concrete same-region counter-evidence they can support "
    "Tampered even when no visible edit trace exists. (5) If PIM shows no high "
    "response in the requested region, that means only no second-expert "
    "same-region support there: it does not directly negate TruFor's reliable "
    "independent evidence. Conversely, valid independent PIM anomaly evidence is "
    "not negated by TruFor's low image-level score. (6) PIM may find an "
    "independent candidate or a more complete localization than TruFor "
    "(including an edit region TruFor did not cover or a better candidate range); "
    "update the final bbox/candidate choice from the evidence rather than always "
    "keeping the first expert's main candidate. A response region may cover a "
    "whole added/replaced/repainted object; assess the object itself, its "
    "boundary and surroundings, not only tiny internal anomalies. (7) Responses "
    "in different regions are evaluated separately and never merged into "
    "same-region mutual support. Distinguish PIM's response inside the requested "
    "region, high response outside it and the whole-map peak; never cite an "
    "outside-region peak as evidence for the requested region. PIM has no "
    "reliability map, so its absence alone is not a reason to dismiss a "
    "content-specific response; a bright region alone is not proof. (8) Non-target "
    "structures (watermark, logo, text, reflection, natural edge) may cause a "
    "response, but a candidate may be excluded/explained only when such a "
    "structure actually exists in the original and its location, shape and extent "
    "match the hotspot; do not exclude reliable evidence by guessing a possible "
    "watermark/compression/natural texture, and do not ignore other independent "
    "content candidates because one candidate is a watermark. "
    "PROBE RELATION: PROBE measures whole-image AI-generation evidence only. Its "
    "low score weakens AI-generation suspicion and is fully compatible with "
    "authentic capture plus later local editing; it cannot offset or invalidate "
    "reliable local edit evidence. Its high score supports overall Fake but does "
    "not itself prove local editing. Local expert evidence strength is not "
    "determined by PROBE. PROBE raw bands: [0,0.2) greatly weakens; [0.2,0.4) "
    "weakens; [0.4,0.6) near threshold/weak directional; [0.6,0.8) strengthens; "
    "[0.8,1] greatly strengthens whole-image AI-generation suspicion. PROBE is "
    "not a calibrated probability and not a separate whole_image_generation field. "
    "Local Tampered requires a valid local-capability measurement and sufficient "
    "adopted local evidence; when local_manipulation=Tampered, the overall verdict "
    "MUST be Fake. Never invent visual traces or claim a measured tool was uncalled."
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


# Deep-mode controller/review feedback wording (Chinese); the legacy CN policy
# above is kept byte-for-byte for fast-mode hints.
CANDIDATE_EVIDENCE_POLICY_CN_DEEP = (
    "局部证据采纳与融合：局部编辑可能融合、重绘或重新编码，肉眼可能看不到痕迹。"
    "视觉观察描述内容、空间关系、语义疑点与可能的非编辑解释；局部专家测量肉眼难以直接"
    "看到的异常信号。可靠且充分的专家证据应优先采纳；“画面自然/没有明显接缝/物体看起来"
    "合理/无法描述修改过程”不是具体同区反证，不能据此否决强专家证据。只有原图中实际"
    "存在且位置、形状、覆盖范围能解释热区的结构（水印、logo、时间戳、边框、文字、反射、"
    "自然边缘等）才是具体同区反证；不能靠猜测存在水印/压缩/自然纹理排除，也不能因某候选"
    "是水印忽视其他独立内容候选。"
    "TruFor 需区分图级异常分数、候选区域响应、同区可靠性和区域外峰值，不能简单相乘；"
    "`strong_candidate` 是强度标记而非标签：TruFor 强候选=自有区域平均响应≥0.75 且同区"
    "可靠性≥0.60，PIM 强候选=自有区域平均响应≥0.90（无可靠性图，高响应≠高可靠）。"
    "强 TruFor 响应+高同区可靠性且无具体同区反证时，即使看不见编辑痕迹或无法重建原始"
    "内容，也可独立支持局部 Tampered 与总体 Fake，保留候选 bbox，可在报告中如实说明"
    "肉眼未见明显痕迹但测量可靠。高响应+中低可靠需结合覆盖内容、周围环境、形状、局部"
    "疑点与 PIM 综合判断，低可靠不自动否定区域异常，也不直接判 Uncertain。低响应/非强"
    "候选应检查具体视觉疑点、其他有效专家证据和独立异常区域，不能仅因未达强档否认编辑，"
    "也不能因无法解释弱响应就升级为篡改。"
    "TruFor/PIM 按候选区域对照：候选 ID/位置/内容、TruFor 响应与同区可靠性、PIM 实际"
    "响应、各自自有候选及空间关系、原图具体结构。同区有效响应可相互加强（不要求最高分档），"
    "结合具体内容且缺少具体同区反证可支持 Tampered，即使无明显编辑痕迹。PIM 未在原请求"
    "区域复现异常只表示缺少额外同区支持，不能直接否定 TruFor 的可靠独立证据；TruFor 图级"
    "低分也不能否决 PIM 有效独立证据。PIM 可发现独立候选或更完整定位（含 TruFor 未覆盖"
    "区域或更合理范围），可据此更新最终 bbox/候选选择，不要求沿用第一位专家主候选；响应"
    "可覆盖整个添加/替换/重绘对象，需结合对象、边界与环境，不能只找内部细小异常。"
    "不同区域分别评价，不能合并成同区互证；明确区分 PIM 请求区域响应、区域外高响应和全图"
    "峰值，禁止把区域外峰值当作请求区域证据。PROBE 低分只减弱整图 AI 生成嫌疑，与真实"
    "拍摄后局部编辑完全兼容，不能抵消可靠局部证据；PROBE 高分支持总体 Fake 但不直接证明"
    "局部编辑；局部证据强弱不由 PROBE 决定。不得虚构视觉痕迹或把已测工具写成未调用。"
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
