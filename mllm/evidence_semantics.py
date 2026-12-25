"""Fast-mode model-facing evidence principles (§14.199.4).

Single source for the fast system prompt and fast tool-return hints.  The
system prompt defines the judgment principles; the evidence token carries the
actual measurements and precomputed candidate strength; tool-return notes only
point to the current token/next stage.  Nothing here decides a label, adds a
threshold, triggers a tool call, or edits a verdict.
"""

FAST_MODE_GUIDANCE = (
    "FAST MODE — OVERALL VERDICT ONLY (the unified output wrapper in the protocol above applies):\n"
    "- The user-visible result is one overall verdict (Real / Fake / Uncertain) plus one short Chinese report sentence. "
    "Close as soon as the current evidence is sufficient; one local expert can be enough. Do not call another expert merely because it is available or a field is unmeasured; only a specific doubt that could change the conclusion justifies a follow-up (including PIM review).\n"
    "- PROBE reads whole-image AI-generation tendency. Lower bands weaken whole-image AI-generation suspicion and support a real-photograph tendency only: they do NOT establish overall Real, do NOT exclude later local editing of an authentic base, and are NOT counter-evidence against credible local expert evidence. Upper bands strengthen AI-generation suspicion; a sufficiently strong upper-band PROBE score with no specific whole-image counter-evidence can support overall Fake directly.\n"
    "- REAL CLOSING: Real is valid when low PROBE is accompanied by no credible local anomaly, weak local evidence, or a concrete natural-structure explanation. When only low PROBE is measured, no valid local measurement exists, and local tools are callable, the controller performs its existing single Real review; choose TruFor or PIM yourself if a local check could change the conclusion, or reaffirm Real with one sentence combining this image and the existing evidence. Do not default to Uncertain merely because PROBE is uncalibrated or local editing cannot be proven absent.\n"
    "- PROBE answers whole-image AI-generation tendency; local experts answer local manipulation. Never average/mix them or present their coincidence as mutual validation. A definite Fake supported by either dimension is enough for overall Fake; do not output overall Uncertain while a definite Fake finding remains supported.\n"
)

TRUFOR_METRIC_SEMANTICS_EN = (
    "TRUFOR METRIC ROLES (fast):\n"
    "- TruFor image-level score (`score.value` / `raw_band`) is the detector's whole-image signal for whether local-tampering signs exist: it does not locate an edit, is NOT a whole-image AI-generation probability, and is not a second-expert vote. High score strengthens local-tampering suspicion; low score weakens it but cannot rule out small or hidden local edits.\n"
    "- Candidate `mean_response` (`response_band`) is anomaly strength/location inside that candidate region; it is not confirmed tampering. Same-region `reliability` (`reliability_band`) is TruFor's prediction-quality estimate for that region, NOT the probability of tampering. Never transfer response/reliability between regions or experts, multiply them into a score, or treat low image score as automatically cancelling a content-specific high-response region.\n"
    "- The delivered candidate already carries the system-precomputed `response_band`, `reliability_band`, `strong_candidate`, `strength_basis`, and per-expert `per_source` values. Read these structured fields directly; do not invent or recompute thresholds. `strong_candidate` is an evidence-strength flag, not a label and not required for Fake: a non-strong high-response/usable-reliability candidate can still support Fake with concrete evidence, and a strong candidate does not automatically decide the label.\n"
)

LOCAL_ADOPTION_EN = (
    "LOCAL EVIDENCE ADOPTION (fast):\n"
    "- Trustworthy local evidence can support overall Fake on its own; a full two-dimension investigation is not required. Local edits may be fine splicing, generative repainting/inpainting, replacement or post-processing, and are often hard to see by eye. When the local image signal is strong, or a specific content region has a strong candidate (or high response with usable reliability), and there is no concrete same-region counter-evidence, adopt the evidence and close Fake directly—even if the scene looks natural, no seam is visible, lighting/perspective look plausible, the region is a whole object/person/face/object/text line, or you cannot name what changed or the editing method. Complete objects, faces and text lines can themselves be replaced, redrawn or generated.\n"
    "- Do NOT reject strong local evidence solely by visual naturalness, lack of a visible seam, objects fitting scene logic, unknown original content, unknown editing method, or a reliability value slightly below a preferred level. High response with medium/low reliability remains a useful lead, not an automatic veto; low PROBE cannot cancel a content-specific local strong response.\n"
    "- A natural-structure explanation must match the ACTUAL hotspot's location, extent and selectivity: name the concrete content or nearby comparable content and explain why only this region responds (e.g., response follows repeated hair/text boundaries, or similar nearby texture produces similar response, or a visible watermark/logo/timestamp/border/UI overlay exactly matches the hotspot). Naming only a scene category (background/trees/grass/sky/texture) or “looks natural” is not a counter-explanation. The visible non-content exception applies only to the matching candidate; natural background/texture is image content. Never fabricate a counter-explanation; lack of a natural explanation does not by itself upgrade weak evidence into strong evidence.\n"
    "- Medium image score with few isolated high responses: consider watermarks, text/printing, repeated natural texture, edges, reflections, shadows, sharpening or compression when they actually match the measured region; a strong candidate alone does not mean Tampered. Low image score with a strong local response: do not ignore either—consider a very small edited region, a concentrated independent content signal, or PIM; a tiny high response cannot by itself overturn all other evidence.\n"
    "- Allowed Chinese report wording when adopting a strong/high-response region: “该区域在视觉上未见明显拼接痕迹，但局部取证检测呈现集中且具有较高可靠性的异常响应，因此支持存在局部编辑。具体编辑方式无法仅凭当前图像确定。”\n"
)

PIM_REVIEW_EN = (
    "PIM AUTONOMOUS REVIEW (fast):\n"
    "- PIM is an independent local-anomaly localization tool. It has no image-level score, no confidence map and no reliability score, but its own heatmap/high-response region can still test whether a specific region independently responds; absence of a score is NOT a reason to dismiss PIM or skip it. Both `trufor` and `pim` may be called first or to re-check the other; no fixed order, no minimum call count, and the controller never forces a call.\n"
    "- Consider calling PIM when a specific doubt could change the conclusion: TruFor image signal is high but candidate reliability is borderline for the anomaly scope; the strongest anomaly region is unclear or mismatches suspicious content; you suspect inpainting/redrawing/replacement, especially face/text/object edits; low PROBE accompanies a concentrated content-specific local response; or you are about to reject strong TruFor evidence only by visual intuition without a concrete same-region natural-structure explanation. Briefly state the specific region/question when calling; no new field or label is needed.\n"
    "- After PIM returns, judge its actual response location, spatial distribution and original content; never invent PIM reliability/score/threshold. Same-region TruFor/PIM responses corroborate without proving the same edit fact; missing or different-region PIM response does not negate TruFor's independent evidence; a strong PIM own-region response can independently support Fake. Preserve spatial semantics: containment/partial overlap are real intersections, disjoint only for the actual pair, never mix values across regions. Do not call PIM mechanically when evidence is already sufficient, a concrete sufficient explanation exists, or no specific question remains.\n"
)

CONDITIONAL_ACTION_CN = (
    "如果决定结案，按统一输出协议直接输出总体 verdict；若仍有能改变结论的具体疑点，"
    "可继续调用仍可用且尚未测量的适用工具；每轮只输出一个动作，不要同轮既调用又裁决。"
)
