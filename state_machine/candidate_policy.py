"""Shared deep-judgement policy for local candidate evidence."""

LOCAL_DECISION_SEMANTICS_EN = (
    "LOCAL DECISION SEMANTICS (apply consistently to local_manipulation and every local candidate assessment):\n"
    "1. Tampered: valid local-expert evidence is sufficient to support target content "
    "addition, deletion, replacement or other local editing. Local editing may be visually "
    "subtle. TruFor with a strong own-region response, high same-region reliability and no "
    "concrete same-region counter-evidence explaining that response can independently support "
    "Tampered. Judge using the candidate's original-image content, response strength, "
    "reliability and spatial distribution. An anomalous region may cover the whole edited "
    "object; do not require a visible seam, recovery of pre-edit content, or naming the edit "
    "method. Natural appearance, no visible anomaly, and a low PROBE score are not sufficient "
    "to directly dismiss reliable local editing evidence. PIM independent evidence and "
    "same-region TruFor-PIM corroboration remain in force.\n"
    "2. Not tampered: a valid local measurement has been completed, the available evidence is "
    "not sufficient to support target local editing, and there is no substantive unresolved "
    "doubt that could change the local conclusion. Not tampered is supported when: (a) a "
    "valid local detection score is low and no significant abnormal region is found; "
    "(b) only scattered, weak responses lacking other valid support remain and no concrete "
    "editing doubt is formed; or (c) a significant response can be reasonably explained by an "
    "actual non-target structure in the original image (visible watermark, text, natural "
    "edge, texture, etc.) whose location, shape and extent match the response. Not tampered "
    "means this valid examination found no evidence sufficient to support local editing; it "
    "is not proof of absence, and does not require proving the image absolutely unmodified "
    "or finding a definite natural explanation for every weak response. Read a low "
    "image-level local score together with candidate regions; never ignore an independently "
    "supported strong local response.\n"
    "3. Uncertain: distinguish three cases in reasoning/report while keeping the label "
    "Uncertain: (a) Not yet measured — the valid measurement needed for the local question "
    "is missing; when other applicable experts remain available, the model decides whether "
    "to continue investigating. (b) Unable to measure — tool failure, invalid measurement, "
    "or no applicable tool; available evidence cannot answer the local question. (c) Measured "
    "but unresolved — a concrete unresolved doubt that could change the local conclusion, "
    "such as a significant response with insufficient reliability, a substantive conflict "
    "between valid expert evidence, an abnormal region whose nature cannot be determined, or "
    "a specific suspicious region not effectively covered. Explicitly distinguish 'not "
    "enough evidence to support tampering' from 'an unresolved tampering doubt'. A weak "
    "response alone does not automatically mean Uncertain. Do not abstain merely because "
    "editing cannot be completely ruled out, another expert remains available, or the "
    "detector cannot prove absolute authenticity.\n"
    "4. After a retest returns new evidence, reassess the local question from all currently "
    "valid evidence; an earlier Uncertain caused only by a missing measurement is not a "
    "reason to keep Uncertain."
)

LOCAL_DECISION_SEMANTICS_CN = (
    "局部裁决统一语义（用于 local_manipulation 及所有局部候选判断）："
    "Tampered = 有效局部专家证据足以支持目标内容的添加、删除、替换或其他局部编辑。"
    "局部编辑可能肉眼难辨；TruFor 在具体内容区域具有强响应、同区可靠性高，且不存在能解释该响应的具体同区反证时，"
    "可独立支持 Tampered。应结合候选区域对应的原图内容、响应强度、可靠性和空间分布判断；"
    "异常区域可能覆盖整个被编辑对象，不要求观察到明显接缝、还原编辑前内容或指出具体编辑手法；"
    "自然外观、肉眼未发现异常、低 PROBE 分数均不足以直接否定可靠的局部编辑证据。保留 PIM 独立证据和双专家同区互证机制。"
    "Not tampered = 已完成有效局部测量，现有证据不足以支持目标局部编辑，且不存在可能改变局部结论的实质性未解决疑点。"
    "以下情况支持 Not tampered：有效局部检测分数较低、未发现显著异常区域；仅存在零散、微弱、缺少其他有效支持的响应，"
    "没有形成具体编辑疑点；显著响应能够由原图中实际存在的水印、文字、自然边缘、纹理等非目标结构合理解释，且解释与响应位置、形状和范围相符。"
    "Not tampered 表示本次有效检查未发现足以支持局部编辑的证据，无需证明图像绝对没有被修改，也无需为每个微弱响应找到确定的自然解释。"
    "局部图级低分仍需结合候选区域判断，不得因此忽略具有独立支持的局部强响应。"
    "Uncertain 在推理/报告中区分三种情况（最终标签仍为 Uncertain）："
    "尚未测量：当前缺少回答局部问题所需的有效测量，其他适用专家仍可用时由模型判断是否继续调查；"
    "无法测量：工具失败、测量无效或缺少适用工具，现有证据无法回答局部问题；"
    "已测量但存疑：存在具体且可能改变局部结论的未解决疑点，例如显著响应但可靠性不足、有效专家证据存在实质性冲突、"
    "异常区域性质无法确定，或具体可疑区域没有得到有效覆盖。"
    "明确区分“没有足够证据支持篡改”与“存在尚未解决的篡改疑点”；弱响应本身不自动意味着 Uncertain；"
    "不能仅因为无法完全排除编辑的可能性、尚有其他专家可用，或检测器无法证明绝对真实而弃权。"
    "补测获得新证据后，应根据当前全部有效证据重新判断，之前因未测量给出的 Uncertain 不构成维持弃权的依据。"
)

CANDIDATE_EVIDENCE_POLICY_EN = (
    "CANDIDATE EVIDENCE POLICY (deep mode): follow the LOCAL DECISION SEMANTICS above. "
    "Read each candidate's precomputed fields `strong_candidate`, `strength_basis`, "
    "`response_band`, `reliability_band`, and each expert's own numbers under `per_source`; "
    "never transfer one expert's response or reliability to the other. `strong_candidate` is "
    "an evidence-strength flag, not a label: TruFor is strong iff its own-region mean response "
    "is >= 0.75 and same-region reliability is >= 0.60; PIM is strong iff its own-region mean "
    "response is >= 0.90 (PIM has no reliability map, so a high response is not the same as "
    "high reliability). Evidence sufficiency: "
    "(1) a strong TruFor own-region response with high same-region reliability, and no "
    "concrete same-region counter-evidence, can independently support local Tampered and its "
    "candidate bbox; you need not first see what changed or name the edit method. "
    "(2) A TruFor response that is high but with medium/low reliability is judged together "
    "with the original image, response location and shape, region structure, and any other "
    "expert evidence; response strength alone is not high reliability. Weak or scattered "
    "responses lacking other valid support and forming no concrete editing doubt support "
    "Not tampered; do not keep Uncertain merely because they cannot be absolutely ruled out. "
    "(3) A strong PIM own-region response is important local-anomaly evidence. PIM has no "
    "reliability map; judge it from the response location, spatial distribution, original "
    "content, and other visible evidence. When those make the doubt sufficient, PIM can "
    "independently support local Tampered without requiring TruFor confirmation. "
    "(4) When TruFor and PIM both provide valid own-region responses in the same region, they "
    "corroborate each other. (5) If PIM does not reproduce an anomaly in the requested "
    "review region, that only means it gives no second-expert same-region support there; it "
    "does not directly negate TruFor's independent evidence. (6) When TruFor and PIM "
    "respond in different regions, evaluate each region separately and never describe them "
    "as same-region mutual corroboration. (7) Not finding a natural-structure explanation "
    "does not by itself upgrade weak evidence into strong evidence; a significant response "
    "can be explained as a non-target structure only with an actual original-image "
    "structure (watermark, text, natural edge, texture, etc.) whose location, shape and "
    "extent match. Generic 'looks natural' or scene-category wording is not a concrete "
    "same-region explanation. If a candidate assessment is 支持编辑, local Tampered is "
    "required and the overall verdict MUST be Fake; do not leave local Uncertain only "
    "because you cannot see the content change. For a weak/scattered response without other "
    "valid support and without concrete editing doubt, mark it `可解释` as creating no "
    "concrete editing doubt; a definite natural explanation is not required for every weak "
    "response. Mark `仍存疑` only when a concrete unresolved doubt that could change the "
    "local conclusion remains. A visible watermark/logo/timestamp/border/UI overlay applies "
    "only to that candidate where its location, shape and extent explain the hotspot; mark "
    "that candidate 可解释 and judge every other candidate independently. A non-target "
    "structure includes an actual visible watermark, text, natural edge or texture matching "
    "the response's location, shape and extent; scene-category wording alone is not a "
    "specific explanation. Local Tampered does not imply AI-generated: overall truth is "
    "judged once from all evidence. PROBE raw-score bands: lower bands weaken whole-image "
    "AI-generation suspicion; upper bands strengthen it; a sufficiently strong score can "
    "support overall Fake; lower bands do not by themselves establish overall Real and do "
    "not exclude local manipulation. Do not set overall Uncertain solely because PROBE is "
    "uncalibrated or not localizing; with specific image counter-evidence or a "
    "case-specific applicability problem, state it. Natural appearance or a low local score "
    "alone does not override PROBE. The model makes the final label; the controller fills "
    "the compatibility whole_image_generation field from it."
)

CANDIDATE_EVIDENCE_POLICY_CN = (
    LOCAL_DECISION_SEMANTICS_CN
    + "候选机制保留：阅读 `strong_candidate`、`strength_basis`、`response_band`、"
    "`reliability_band` 与 `per_source` 中各专家自己的数值，不得把一个专家的响应或可靠性挪给另一个专家。"
    "`strong_candidate` 是固定证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；"
    "PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。"
    "（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；"
    "（2）TruFor 响应较高但同区可靠性中低时，结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断；"
    "（3）PIM 独立强响应是重要局部异常证据，结合响应区域、空间分布、原图内容和其他可见证据，证据充分时可独立支持 Tampered，不要求必须由 TruFor 确认；"
    "（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；"
    "（5）PIM 未在原复核区域复现异常只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；"
    "（6）两位专家在不同区域产生响应时分别评价，不得写成同区互证；"
    "（7）没有找到自然结构解释本身不能把弱证据升级为强证据；显著响应只有能由原图中实际存在的水印、文字、自然边缘、纹理等非目标结构"
    "按位置、形状和范围合理解释时，才按可解释的非目标异常处理；泛泛“画面自然”或只报场景类别不是具体同区解释。"
    "水印等非目标结构例外只适用于被具体指出且位置形状范围吻合的候选，其他候选仍逐项独立判断；它不能单独把整个局部标签定为 Not tampered。"
    "对零散、微弱、缺少其他有效支持且没有形成具体编辑疑点的响应，可标为可解释/无具体编辑疑点，无需为每个微弱响应找到确定自然解释；"
    "“仍存疑”只用于存在具体且可能改变局部结论的未解疑点。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake。"
    "局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。"
    "PROBE 原始分数五档：低档减弱整图 AI 生成嫌疑，高档增强；足够强可支持总体 Fake；低档不单独建立 Real，也不排除局部编辑。"
    "不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。"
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
