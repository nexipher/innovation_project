"""Shared model-facing semantics for local forensic evidence (§14.197).

Single source for fast and deep prompts/tool-return notes.  It only defines
how already-measured evidence should be read; it never decides a label,
introduces a threshold, triggers a tool call, or edits a verdict.
"""

TRUFOR_METRIC_SEMANTICS_EN = (
    "TRUFOR METRIC ROLES (shared by fast and deep):\n"
    "- Image-level score (`manipulation_anomaly_score`, `score.value`) is TruFor's whole-image detector output for whether tampering signs exist. Existing bands: [0,0.2) very weak — clearly weakens local-editing suspicion but does not exclude small/hidden edits; [0.2,0.4) weak — judge with candidate regions; [0.4,0.6) middle — score alone cannot decide; [0.6,0.8) increased suspicion — combine with region response, reliability and content; [0.8,1.0] very strong — prioritize and seriously consider consistent regional evidence; absent visible anomalies cannot alone dismiss it. These are evidence directions, not labels or calibrated probabilities. High score strengthens local-tampering suspicion; low score weakens but cannot rule out local editing. The image score does not locate an edit, is not a whole-image AI-generation probability, cannot prove a specific candidate, and comes from the same expert as its region values — never count it as a second-expert confirmation.\n"
    "- Region response (`mean_response`, `response_band`) is anomaly strength inside one specific candidate region: it mainly says WHERE the anomaly is and how strong the local signal is. High response means a clear forensic anomaly there, not confirmed tampering. Low image score does not automatically negate a content-specific high-response region. Judge candidates region by region; never transfer response or reliability between regions.\n"
    "- Region reliability (`reliability`, `reliability_band`) is TruFor's pixel-prediction quality estimate for that same region. High reliability strengthens credibility of that region's response; high reliability is not high tampering probability. Lower reliability calls for caution and can be combined with content, spatial distribution, boundaries, other candidates and PIM; lower reliability does NOT automatically make a high-response region invalid. Never multiply response by reliability or invent a weighted score.\n"
    "`strong_candidate` is an evidence-strength flag, not a label and not required for Tampered: TruFor strong = own-region mean response >= 0.75 AND same-region reliability >= 0.60; PIM strong = own-region mean response >= 0.90 (PIM has no reliability map). Non-strong and high-response/medium-or-low-reliability candidates can still carry useful evidence; a strong candidate does not automatically decide the label.\n"
)

LOCAL_ADOPTION_EN = (
    "LOCAL EVIDENCE ADOPTION (shared by fast and deep):\n"
    "- Local edits may be fine splicing, generative repainting, inpainting, replacement or post-processing; visually natural images can still contain local edits. Experts detect noise/texture/forensic anomalies hard to see by eye. When TruFor image signal is very strong, a clear high-response/high-reliability region exists, and there is no specific same-region counter-evidence, prioritize and adopt the forensic evidence. You may judge overall=Fake and local=Tampered even when you cannot see an edit trace, recover the original content or determine the editing method. Allowed report wording (Chinese): “该区域在视觉上未见明显拼接痕迹，但局部取证检测呈现集中且具有较高可靠性的异常响应，因此支持存在局部编辑。具体编辑方式无法仅凭当前图像确定。”\n"
    "- Do NOT reject strong evidence solely because: the scene looks normal; no obvious seam; lighting looks natural; objects fit scene logic; you cannot tell the original content; or you cannot identify the editing tool.\n"
    "- Anomaly responses may cover a whole object, person, face, text area or background region; do not assume only edges can be edited (a whole object may be inserted, replaced or generated). Analyze whether response matches full object extent, spatial relations, lighting/shadow/perspective/occlusion, and distribution inside/boundary/background. No new crop, processing or extra call is required.\n"
    "- Separate what the hotspot covers from why the anomaly arises. Naming hair/clothing/text/trees/reflections/road only identifies location; excluding via a natural structure needs evidence matching the ACTUAL region (e.g. response follows repeated hair boundaries, similar nearby texture produces similar response, weak image signal, no independent abnormal object region). Never fabricate; without sufficient counter-explanation retain the evidence's value. Lack of a natural explanation does not automatically make evidence Tampered.\n"
    "- High response with medium/low reliability: keep it as a valid lead; inspect the actual covered content, image score and other regions, and whether PIM can resolve the doubt. After synthesis it may support Tampered, or stay Uncertain if a real conflict remains. Do NOT choose Not tampered/Uncertain solely because reliability is below 0.60; low reliability is not an automatic veto.\n"
    "- Medium image score with few isolated high responses: be cautious about watermarks, logos, text/printing, repeated natural texture, object edges/high-contrast boundaries, reflections, shadows, sharpening, compression, and whether response area/distribution matches that content. Exclusion requires matching the ACTUAL measured region, response shape and content; strong_candidate alone does not mean Tampered.\n"
    "- Low image score with a strong local response: do not ignore either. Consider a very small edited region, a concentrated independent object/content signal, only weak scattered responses, or the need for PIM. Low image score cannot directly rule out local editing; a tiny high response cannot by itself overturn all other evidence.\n"
)

PIM_REVIEW_EN = (
    "PIM AUTONOMOUS REVIEW (shared by fast and deep): both `trufor` and `pim` may be called first or to re-check the other; no fixed order and no controller automatic call. Consider `pim` when a specific doubt could change the conclusion: (1) high TruFor image score but main-candidate reliability is insufficient for the anomaly scope; (2) high image score but main candidate mismatches suspicious content, possible missed edit region; (3) low image score but concentrated content-specific high local response; (4) suspected inpainting/redrawing/replacement/generative edit; (5) about to reject strong TruFor only by visual intuition without a concrete natural-structure explanation; (6) anomaly may cover a whole object and a second local expert could test same/larger extent; (7) several scattered small candidates may or may not belong to the same edited content. When calling PIM for review, briefly state the specific question; no new field, label or separate round is required. Do not call mechanically when image signal/region response/reliability are sufficiently consistent, clear evidence supports the conclusion, a concrete sufficient explanation exists, no doubt is addressable by PIM, or fast-mode Fake is already sufficiently supported.\n"
    "After PIM returns, keep existing spatial semantics (§14.175–§14.177): same edit may have different response sizes; containment can corroborate despite low IoU; partial_overlap is a real intersection; disjoint applies only to the actual pair; not merged by IoU does not mean no spatial link; never mix values across regions; same-region responses strengthen support but do not prove the same edit fact (both may respond to a watermark, text or other non-target structure). A missing same-region PIM response does not directly negate TruFor's independent evidence. PIM strong response can independently support local Tampered without requiring TruFor confirmation; interpret PIM response by actual location/content; never invent PIM reliability, confidence map, image-level score or threshold. If PIM is first and diffuse/too large/ambiguous, TruFor may still be called for general forensic evidence and reliability.\n"
)

ACTION_CLOSING_EN = (
    "ACTION / CLOSING WORDING: each response has exactly one action (one <call_x> or one <verdict>). "
    "If you decide to conclude, state the evidence and judgment for the relevant candidate(s) in your "
    "verdict/report; if a specific doubt could still change the conclusion, you may continue by calling one "
    "applicable, not-yet-measured tool. Never output a call and a verdict in the same turn.\n"
)

LOCAL_SEMANTICS_CN = (
    "TruFor 图级分数判断是否存在局部篡改嫌疑（不定位、不是整图 AI 生成概率，也不与同专家区域值"
    "重复计作第二专家确认）；区域响应说明异常在哪里及局部信号强弱；同区可靠性说明该区域预测质量，"
    "不等于篡改概率，也不能单独把高响应降为无效。数值/分档与 strong_candidate 见上方 token；"
    "strong_candidate 是证据强度标记，不是标签或必要条件。"
)

CONDITIONAL_ACTION_CN = (
    "如果决定结案，请在裁决/报告中按证据说明相关候选与判断；如果仍有能改变结论的具体疑点，"
    "可以继续调用仍可用且尚未测量的适用工具；每轮只输出一个动作，不要同轮既调用又裁决。"
)
