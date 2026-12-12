"""
Qwen2.5-VL chat-message construction (plan.md §4.8 G1).

Kept import-light (PIL + stdlib only) so the conversation protocol can be
unit-tested on CPU without loading transformers/torch.

Multi-turn image protocol:
  - the original image stays attached to the first user turn;
  - every evidence turn may carry `image_paths` (diagnostic region crops),
    which are attached as image blocks before the evidence text;
  - later turns never drop earlier images — the full history is rebuilt on
    every generate() call.
"""

import os
from typing import Dict, List, Optional

from PIL import Image

from config import PROJECT_ROOT
from state_machine.candidate_policy import CANDIDATE_EVIDENCE_POLICY_EN

"""Qwen2.5-VL chat-message construction (plan.md §4.8 G1).

Kept import-light (PIL + stdlib only) so the conversation protocol can be
unit-tested on CPU without loading transformers/torch.

Multi-turn image protocol:
  - the original image stays attached to the first user turn;
  - every evidence turn may carry `image_paths` (diagnostic region crops),
    which are attached as image blocks before the evidence text;
  - later turns never drop earlier images — the full history is rebuilt on
    every generate() call.

The forensic prompt is assembled per tool policy (G4-b): a trajectory that may
call only the noise expert must not be told that three experts exist, or the
model spends turns requesting tools the session will not serve.  The default
policy reproduces the shipped all-tools prompt byte for byte.
"""

import os
from typing import Dict, Iterable, List, Optional

from PIL import Image

from config import PROJECT_ROOT
from experts.capabilities import CapabilityRegistry, ToolBinding, load_registry
from mllm.legacy_fast_policy import restore_fast_prompt

# Per-tool prompt fragments: the action the model may emit, and what that tool
# was measured to do on the format-balanced calibration set (G2-b).
TOOL_ACTIONS: Dict[str, str] = {
    "probe": "- <call_probe>[ymin, xmin, ymax, xmax]</call_probe> → call AI-generation detector (whole-image score)",
    "freq": "- <call_freq>[ymin, xmin, ymax, xmax]</call_freq>  → call frequency-domain expert",
    "noise": "- <call_noise>[ymin, xmin, ymax, xmax]</call_noise> → call noise residual expert",
    "jpeg": "- <call_jpeg>[ymin, xmin, ymax, xmax]</call_jpeg>   → call JPEG compression expert",
    "trufor": "- <call_trufor>[ymin, xmin, ymax, xmax]</call_trufor> → call local manipulation/localization expert",
}

TOOL_MEASURES: Dict[str, str] = {
    "probe": "- <call_probe>  AI-generation discriminator over the whole image. Its score is\n  the model's predicted probability for the AI-generated/fake class (official\n  classification threshold 0.5; HIGH points to Fake, LOW points to Real), but it is\n  NOT calibrated on this project's target data. It measures the image as a whole and\n  locates NOTHING — never restate it as a physical artifact or as an area of the\n  image; use localization evidence for regions and coverage.",
    "freq": "- <call_freq>  multi-scale frequency analysis. WEAK evidence (separation 0.56-0.63,\n  barely above chance). Use it to corroborate, never as the deciding signal.",
    "noise": "- <call_noise> residual micro-noise LEVEL. COUNTER-INTUITIVE: a HIGH level points to\n  Real (camera sensor micro-noise) and a LOW level points to Fake (smooth generator\n  output). This is stable across image formats. Do NOT read a high value as forgery.",
    "jpeg": "- <call_jpeg>  JPEG compression history (blockiness / DCT structure). A HIGH level\n  points to Real (a camera JPEG that was saved or re-saved), NOT to forgery. After\n  heavy re-compression (quality <= 70) this measurement is near chance and must be\n  ignored.",
    "trufor": "- <call_trufor>  local manipulation/localization. It returns a detector score plus\n  an anomaly map and a confidence map aligned to the ORIGINAL image, and its bbox\n  is a diagnostic region in [0,1000]. A high score/high anomaly map is evidence of\n  LOCAL manipulation, NOT a whole-image AI-generation score; the confidence map\n  says where the map is reliable. Do not use it to answer the whole-image question,\n  and do not treat a bright region as proof without checking its confidence and\n  the original image.",
}

# 登记表支持的工具有序表；freq/jpeg/noise 是待退役的旧工具，保留其手写文本供
# 历史复算与 v2 对照装配提示词（阶段 4.4：提示词由登记表生成，不再手写新工具）。
TOOL_ORDER = ("probe", "npr", "univfd", "noise", "freq", "jpeg")
EXTRA_TOOLS = ("trufor",)
ALL_TOOL_TAGS = TOOL_ORDER + EXTRA_TOOLS
REGISTRY_TAGS = ("probe", "npr", "univfd", "noise")


def _registry_entries() -> Dict[str, dict]:
    """variant（probe/npr/univfd/noise）→ 登记表条目。"""
    try:
        from utils.score_semantics import load
    except Exception:                     # 登记表不可用时不阻断历史装配
        return {}
    out = {}
    for _name, record in load()["experts"].items():
        variant = record.get("variant")
        if variant:
            out[variant] = record
    return out


def _tool_text(tag: str, binding: ToolBinding, capability, record: Optional[dict]) -> str:
    """
    One available tool, described by its capability and call ID.

    The model needs to know what it may call and what evidence will come back;
    it does not need the Python class or the weight filename.  The numeric
    semantics still come from the single score-semantics registry, so a tool's
    direction and conditions cannot drift away from its token.
    """
    action = (f"- <call_{tag}>[ymin, xmin, ymax, xmax]</call_{tag}> → tool `{tag}`; "
              f"capability `{binding.capability}`"
              + (f" ({capability.display_name})" if capability else ""))
    lines = [action]
    if capability is not None:
        lines.append(f"  Answers: {capability.question}")
        lines.append(f"  Provides: {capability.provides}.")
    if record is not None:
        semantics = record["raw_score"]
        threshold = record["threshold"]
        scope = record["preprocess"]["measurement_scope"]
        direction = {
            "higher_is_fake": "HIGH points to Fake, LOW points to Real",
            "higher_is_real": "COUNTER-INTUITIVE: HIGH points to Real, LOW points to Fake",
            "none": "no direction",
        }[semantics["direction"]]
        lines.extend([
            f"  Range {semantics['range'][0]}–{semantics['range'][1]}, threshold "
            f"{threshold['value']} (chosen on: {threshold['chosen_on']}). {direction}.",
            "  It is NOT a calibrated probability; do not average it with another tool's score.",
            f"  Scope: {scope} — " + (
                "it measures the WHOLE image and locates nothing."
                if scope == "global" else
                "it does NOT see the image edges; do not read it as a whole-image measurement."),
        ])
        # 只投喂给模型看的那一句；内部说明（含统计数值与写法备注）不进提示词。
        if record.get("prompt_note"):
            # The registry's note is written for people and uses the expert's
            # product name.  The model-facing layer speaks in call IDs and
            # capabilities; substitute the names here rather than duplicate
            # the note in a second table.
            note = str(record["prompt_note"])
            for internal in ("PROBE", "TruFor", "NPR", "UnivFD"):
                note = note.replace(internal, f"`{tag}`")
            lines.append(f"  Condition: {note}")
    elif binding.model_note:
        lines.append(f"  {binding.model_note}")
    if capability is not None and capability.is_global:
        lines.append("  This is the WHOLE-IMAGE ORIGIN capability; it cannot answer "
                     "local editing or localisation.")
    elif capability is not None and capability.is_local:
        lines.append("  This is the LOCAL MANIPULATION capability; it cannot answer "
                     "whole-image origin.")
    if binding.artifacts:
        lines.append("  It returns visual artifacts: " + ", ".join(binding.artifacts) + ".")
    lines.append(f"  Call ID `{tag}` is the only tag for this tool; do not invent variations.")
    return "\n".join(lines)

PROMPT_HEAD = "You are an AI forensic image analyst. You MUST follow this EXACT format in EVERY response. Do NOT write free-form analysis.\n\n"
PROMPT_MID = (" Do NOT use <call_call_freq>, <call_call_noise>, <call_call_probe>, <call_frequency>, or any other variation.\n\n"
    "ONE ACTION PER RESPONSE (mandatory): exactly ONE of the two structures below.\n"
    "Never a call together with a verdict, never two calls in one response. A response\n"
    "carrying more than one action is refused unexecuted, and the turn is wasted.\n\n"
    "COORDINATES: bbox values are integers in range [0, 1000], format [ymin, xmin, ymax, xmax].\n"
    "These are NORMALIZED image coordinates, not pixels: pixel width/height, canvas\n"
    "size and content-box values are never bbox values. A bbox equal to the image's\n"
    "pixel dimensions is invalid; use [0,0,1000,1000] only for the whole frame.\n"
    "The bbox is OPTIONAL. Every tool measures the WHOLE image, so a region only marks\n"
    "what you find visually interesting; it does not restrict the measurement. If nothing\n"
    "stands out, call the expert once without a bbox — do NOT invent a suspicious region.\n\n"
    "RESPONSE FORMAT (MANDATORY — every response must contain one of these two structures):\n\n"
    "Structure A — When you need forensic evidence:\n"
    "<planning>\n"
    "Suspected Region: [ymin, xmin, ymax, xmax] or none\n"
    "Visual Observation: [describe the scene and the main subject objectively — what is in the\n"
    "  picture, its texture, edges, lighting and colour; this is description, not a verdict]\n"
    "Suspected Anomalies: [what, if anything, looks off; if nothing stands out, say so plainly.\n"
    "  Never invent noise, compression blocks or sensor artifacts you cannot see — the experts\n"
    "  measure those; the generic sentence alone is not a description]\n"
    "Tool Target & Hypothesis: [the tool's CALL ID only, e.g. probe — and why;\n"
    "  a <call_x> tag here is read as a second request and the whole turn is refused]\n"
    "</planning>\n"
    "<call_EXPERT_NAME>[ymin, xmin, ymax, xmax]</call_EXPERT_NAME>\n"
    "(the bbox may be left out entirely: <call_EXPERT_NAME></call_EXPERT_NAME>)\n"
    "The call tag appears EXACTLY ONCE, AFTER </planning>. Never write a <call_x> tag\n"
    "inside the planning block, and never two tags in one response.\n\n"
    "Structure B — When you have enough evidence to conclude:\n"
    "<reasoning>\n"
    "[Cross-reference the expert findings with your visual observations. When the evidence\n"
    " points in different directions, name the conflicting experts, their readings and the\n"
    " limits those readings carry, then decide from the evidence whether to call another\n"
    " expert, conclude or abstain. Never invoke a \"presumption of innocence\" instead of\n"
    " analysing the evidence. Describe visible artefacts as what you see (blockiness, blur);\n"
    " do not assert their cause, and take image dimensions from the input metadata rather\n"
    " than from appearance. State how many experts returned a valid measurement and whether\n"
    " you compared them across experts. Before giving the verdict, check that the overall\n"
    " label, whole_image_generation, local_manipulation and report are mutually consistent.]\n"
    "</reasoning>\n"
    "<verdict>\n"
    "{\"verdict\": \"Real\"|\"Fake\"|\"Uncertain\", \"certainty\": \"High\"|\"Medium\"|\"Low\"|null, \"primary_evidence\": [\"evidence_name1\"], \"report\": \"concise forensic report in Chinese\"}\n"
    "(certainty = your own qualitative certainty in the FINAL verdict: High/Medium/Low for Real/Fake, null for Uncertain; based on evidence\n"
    " quality, tool applicability and unresolved questions; not P(Real/Fake): RULES 9)\n"
    "</verdict>\n\n")

# Legacy example line kept separate so the joint mode can replace exactly this
# schema without rewriting the rest of the protocol.
LEGACY_VERDICT_JSON = (
    '{\"verdict\": \"Real\"|\"Fake\"|\"Uncertain\", \"certainty\": \"High\"|\"Medium\"|\"Low\"|null, '
    '\"primary_evidence\": [\"evidence_name1\"], \"report\": \"concise forensic '
    'report in Chinese\"}')
JOINT_VERDICT_JSON = (
    '{"verdict": "Real"|"Fake"|"Uncertain", '
    '"local_manipulation": "Tampered"|"Not tampered"|"Uncertain", '
    '"suspicious_regions": [{"bbox": [ymin,xmin,ymax,xmax], "reason": "what local '
    'evidence supports this region", "evidence": ["evidence_id1"]}], '
    '"certainty": "High"|"Medium"|"Low"|null, "primary_evidence": ["evidence_name1"], '
    '"synthesis": "one coherent paragraph in Chinese: key observations, how the evidence '
    'pieces relate, the overall verdict and the remaining uncertainty; name every served '
    'but unused expert and why it was not needed", '
    '"report": "concise forensic report in Chinese"}')
DEEP_ROLE_GUIDANCE = (
    "\n你是一名专业的图像取证分析人员，根据原图和取证工具返回的证据作出判断。\n")


DEEP_COMPACT_MID = (
    "\nONE ACTION PER RESPONSE: exactly one <call_X> (bbox optional) or one "
    "<verdict>; never both, never two calls.\n"
    "COORDINATES: bbox is [ymin, xmin, ymax, xmax] in normalized [0,1000]; "
    "use [0,0,1000,1000] only for the whole frame.\n\n"
    "Structure A — need evidence:\n"
    "<planning>\nSuspected Region: [bbox] or none\n"
    "Visual Observation: objective scene/content description\n"
    "Suspected Anomalies: what looks off; if nothing stands out, say so plainly. Never invent noise, compression blocks or sensor artifacts you cannot see.\n"
    "Tool Target & Hypothesis: call id and why; a <call_x> tag here is read as a second request\n</planning>\n"
    "<call_EXPERT_NAME>[bbox]</call_EXPERT_NAME>\n"
    "The bbox is OPTIONAL; do NOT invent a suspicious region. The call tag appears EXACTLY ONCE, AFTER </planning>.\n\n"
    "Structure B — conclude:\n"
    "<reasoning>[brief cross-check of the evidence and the remaining limitation]"
    "</reasoning>\n<verdict>__SCHEMA__</verdict>\n"
    "Close every block (including </verdict>); an unclosed output is refused.\n")


DEEP_COMPACT_LOCAL = (
    "\nDEEP MODE SYNTHESIS: write one coherent synthesis paragraph connecting "
    "the key observations, the separate whole-image and local evidence, the "
    "final verdict and the remaining uncertainty. Do not average the two "
    "capabilities or call simultaneous responses mutual verification.\n")


DEEP_COMPACT_PIM = (
    "\nPIM EVIDENCE (deep mode): PIM returns a high-response location heatmap "
    "and candidate region, but NO image-level score and no independent "
    "reliability map. Judge the original content under that high-response "
    "location; a bright region is a candidate, not proof.\n")


DEEP_COMPACT_LOCAL_EXPLANATION = (
    "\nLOCAL EVIDENCE EXPLANATION (deep mode) — reliability-aware: after EVERY "
    "TruFor or PIM return, before any new call or verdict, first complete a short "
    "interpretation in the current <reasoning> or <planning>: first name the "
    "original content under the actual candidate region / candidate bbox (not "
    "the most salient object elsewhere), then the response strength and "
    "coverage, then the same-region reliability and its degree (for TruFor; PIM "
    "has no reliability map), then how this supports or limits the local-edit "
    "judgment. For PIM, use the hotspot's position, extent and covered content. "
    "For TruFor, state the region response and same-region reliability separately; keep the image-level score separate; never combine them into a new score. Analyze the "
    "candidate at three spatial levels: INTERIOR: object content, texture and "
    "structure. BOUNDARY: whether the response follows the object outline, plus "
    "seam, cutout, halo, occlusion and transition. SURROUNDING: lighting, "
    "shadow, perspective, scale, depth of field and colour. Local edits may be "
    "invisible.\n"
    "Adjust by evidence regime, without new hard thresholds:\n"
    "- Strong response + high same-region reliability + concrete content: prefer "
    "the expert evidence. Natural texture, continuous boundary or scene harmony "
    "cannot alone reject it; a high-reliability response covering a complete "
    "object supports a whole-object splice, insertion or replacement hypothesis. "
    "With no specific counter-evidence, sufficient expert evidence can support "
    "local Tampered and overall Fake; report the visual absence honestly. Do not "
    "invent visual anomalies or a specific edit process.\n"
    "- Visible response + medium/low reliability: weigh visual analysis. Consider "
    "both an edit explanation (insertion, splicing, replacement, filling, "
    "repainting) and a non-edit explanation (natural texture, mirror/glass "
    "reflection, transparency, shadow, occlusion, watermark, compression or "
    "normal imaging structure). Compare both with the actual hotspot's position, "
    "shape, extent and content. Medium/low reliability is a lead: do not "
    "strengthen it into confirmed tampering by subjective guess, and do not "
    "dismiss it solely because the eye sees no anomaly.\n"
    "- Low response + high reliability: weaken the edit suspicion for that "
    "region; use coverage and the other candidates.\n"
    "- Low response + low reliability: limited support and limited exclusion; "
    "use the concrete doubt in the original image to decide whether another "
    "expert review is needed.\n"
    "A watermark, natural edge, texture or compression-artifact explanation must "
    "match the actual hotspot and visible structure in position, shape and "
    "extent; a matching specific structure is concrete counter-evidence, while a "
    "different-region explanation does not explain this hotspot.\n"
    "If TruFor has a strong response but same-region reliability is not high, "
    "both edit and natural explanations are plausible, the hotspot covers a "
    "concrete object but replacement is unclear, localization is incomplete or "
    "unclear, or you are about to conclude local Uncertain while another local "
    "expert remains available: consider whether PIM can resolve that concrete "
    "point, improve localization or change the local conclusion. If it can, "
    "prefer an actual PIM call before concluding; if the evidence is sufficient "
    "or PIM cannot help, explain why and close. After PIM, state the content, "
    "response and coverage of its candidate and how the new evidence changes the "
    "judgment; PIM has no independent reliability map—do not invent one.\n"
    "When both local experts have been called: clear same-region responses can "
    "corroborate; PIM can supplement a low-reliability TruFor; if they disagree, "
    "compare position, coverage and content; if both respond to a watermark, "
    "reflection, glass, transparent material or similar structure, consider a "
    "common false response. Either may be called first or review the other; an "
    "overall Fake conclusion does not complete the local investigation.\n")

DEEP_FIELD_SEMANTICS = (
    "\nFIELD SEMANTICS (deep mode; read once, do not restate):\n"
    "- `verdict` answers whether the current image is Fake under the project "
    "definition: sufficient whole-image AI-generation evidence OR sufficient "
    "local content tampering evidence supports overall Fake.\n"
    "- `local_manipulation` answers whether local content editing exists; a "
    "capture and a generated image can both be locally edited. When it is "
    "`Tampered`, `verdict` MUST be `Fake`.\n"
    "- PROBE is whole-image AI-generation evidence. Its low-score direction "
    "`Real` is PROBE's own detection tendency, not the overall verdict; a low "
    "PROBE score weakens whole-image generation suspicion and does not exclude "
    "local editing. Low PROBE and local `Tampered` can coexist, and then "
    "`verdict` MUST still be `Fake`. PROBE's five bands, threshold and "
    "evidence-token wording are unchanged.\n")


DEEP_COMPACT_GUIDANCE = (
    "\nDEEP TASK: complete two independent investigation targets: (1) overall "
    "truth (Real / Fake / Uncertain) and (2) whether there is local content "
    "editing, with a region and evidence when found. A determined overall verdict "
    "does not complete the local investigation: AI-generated images can also be "
    "locally edited, and local edits may be invisible. They are independent in "
    "both directions: overall Real/Fake can stand while local is Uncertain. "
    "`local_manipulation` is a separate finding (Tampered / Not tampered / "
    "Uncertain). do not output "
    "whole_image_generation; the controller fills that compatibility field from "
    "the overall verdict. You choose tool use, order and closure timing.\n"
    "Principles:\n"
    "- TruFor and PIM are independent local measurements; either may be called "
    "first and either may review the other. If the TruFor hotspot has a concrete "
    "suspicion but same-region reliability is not high, its coverage is incomplete "
    "or localization is unclear, consider whether PIM can resolve that specific "
    "point or improve localization; PIM first may also be reviewed by TruFor. "
    "This is a judgment, not a forced call.\n"
    "- Sufficient evidence from one expert can support a conclusion for the "
    "target that expert measured. A whole-image score alone does not complete "
    "the local investigation; sufficient local evidence can support local "
    "Tampered and overall Fake. Responses from two experts in the same region "
    "can corroborate each other; one valid local measurement is a local evidence "
    "base, not automatic closure; whether you can close depends on whether a "
    "specific suspicion still materially affects the local judgment. State the "
    "separate measurements rather than calling them independent validation.\n"
    "- You decide whether to retest. Before closing, assess each target "
    "separately. Local Uncertain is honest when local evidence remains "
    "insufficient after considering the available measurement, but it is not a "
    "default for skipping an unmeasured local investigation. If a local expert "
    "is available and the local question has no valid measurement, prefer one "
    "local measurement or state a case-specific reason why it cannot help.\n"
    "- A definite local Not tampered requires a valid local measurement. "
    "Without that measurement the local question is uninvestigated, not "
    "automatically Not tampered or Uncertain; call an available local expert or "
    "explain why it cannot help. A local Uncertain or Not tampered does not "
    "force the overall label.\n"
    "- Report the actual tool status: never describe a measured tool as not "
    "called or not measured. Distinguish measured-but-insufficient, not called, "
    "and measurement failed.\n"
    "- You cannot see SRM residuals, DCT histograms or sensor noise without the "
    "tool that measures them; do not invent artefacts.\n"
    "- Use evidence IDs and candidate IDs/bboxes from the delivered tokens; "
    "never invent a measurement or a region. Call order is yours; either served "
    "local tool may start or review the other. A local anomaly response is not "
    "proof of absence; state which question is uncertain and what measurement is "
    "missing. In maps, blue = low response and red = high response; the panels "
    "show the SAME content region. Take pixel width/height from metadata, never "
    "from appearance. Do not state that content was 'added later' from an "
    "anomaly map. Check low reliability and high reliability at the object's own "
    "location; the LOCAL MANIPULATION capability is separate from whole-image "
    "origin.\n")


DEEP_COMPACT_EVIDENCE = (
    "\nEVIDENCE TOKEN: read `evidence_id`, `expert`, `capability`, "
    "`measurement`, `status`, `scope`, `score` (including `direction`, "
    "`direction` (`direction` says which side means what), "
    "`direction_for_this_value`, `raw_band`), `reading`, and, when present, "
    "`candidate_regions`/`visual_artifacts`. A failed or missing measurement is "
    "not a neutral result. Do not compare or average scores from different "
    "tools; scores are NOT comparable across tools. A local map/crop, anomaly "
    "map and reliability map show the same "
    "content region; bbox values are normalized [0,1000]. A bright map region "
    "is a candidate, not proof. `visual_artifacts` are tool-produced images "
    "delivered with the token; check the original crop, anomaly map and "
    "reliability map at the same content location. When `artifact_layout."
    "context_applied` is true, the crop also shows surrounding context around "
    "the actual candidate region; `region_normalized_1000` is the candidate, "
    "not the crop boundary.\n")


DEEP_COMPACT_RULES = (
    "\nRULES:\n"
    "1. One action per response; call each tool at most once per session. "
    "Every tool measures the whole image, so a repeated call returns the same "
    "measurement.\n"
    "2. Never fabricate evidence, scores, evidence IDs or candidate IDs. Use "
    "only tokens actually delivered in this session.\n"
    "3. Before a verdict, check which question has a valid measurement, which "
    "is untried, and which failed; do not write 'not measured' for a measured "
    "tool. A missing measurement cannot be reported as Not tampered.\n"
    "4. If a served tool is still callable and a concrete unresolved question "
    "could change the conclusion, you may call it. If you close without it, "
    "state the case-specific reason. Do not write \"I did not call X\" as the "
    "reason for Uncertain when X is still callable.\n"
    "5. Describe visible artefacts as observations; an anomaly map is a "
    "response, not an edit history. Do not claim an edit process from a map.\n"
    "6. `certainty` is your qualitative confidence in the final overall "
    "verdict: High/Medium/Low for Real/Fake, null for Uncertain; never derive "
    "it from a score formula.\n"
    "7. Never write the Chinese phrases “交叉验证/相互验证/共同支持” as if "
    "two tools were independent; state their separate contributions.\n"
    "8. Each expert measures the WHOLE image and locates nothing by itself; a "
    "bbox marks visual interest, not a measurement region. Do not restate a "
    "crop-based measurement as a whole-image finding; `scope=center_crop` "
    "never saw the edges. Call each tool AT MOST ONCE per session; this is a "
    "hard rule, not advice.\n"
    "9. Describe visible artefacts as observations; do not assert their cause. "
    "A conclusion may state how many distinct tools returned a VALID measurement "
    "and call it a cross-tool comparison, but never a cross-expert comparison or "
    "independent cross-validation. Never invoke a 'presumption of innocence' "
    "instead of analysing the evidence. Take image dimensions from input "
    "metadata; never infer \"high resolution\" from appearance.\n"
    "10. You decide when the evidence is sufficient to conclude, subject only "
    "to the session budget; an honest Uncertain is preferred over a confident "
    "mistake. OVERALL LABEL: verdict is the project's overall truth label. "
    "Target local tampering means content addition, deletion or replacement; "
    "ordinary re-encoding is not itself Fake. Authentic capture and later local "
    "tampering can coexist. `certainty` is your qualitative certainty in the "
    "final overall verdict: High/Medium/Low for Real/Fake; for Uncertain use "
    "null. Never derive certainty from tool scores or a formula. A single-expert "
    "conclusion is valid only for the target its evidence answers; a whole-image "
    "measurement does not complete the local target.\n")


JOINT_GUIDANCE = (
    "\nDEEP TASK: the overall `verdict` is the ONLY whole-image truth judgment. "
    "Use Real / Fake / Uncertain. Do NOT output `whole_image_generation`; the "
    "controller copies the adopted overall verdict into that compatibility field. "
    "`local_manipulation` is a separate local finding: Tampered / Not tampered / "
    "Uncertain. Local Tampered requires a valid local-capability measurement and "
    "same-region content support, and the overall verdict MUST be Fake. Read "
    "PROBE's raw score in five bands: lower bands weaken whole-image AI-generation "
    "suspicion; upper bands strengthen it; a sufficiently strong score can support "
    "overall Fake. Lower bands do not by themselves establish overall Real and do "
    "not exclude local editing. Natural appearance or a low local score does not "
    "cancel a strong global score. PROBE is not a separate 'whole image was "
    "AI-generated' field, and a high score must not be copied into one. Do not set "
    "overall Uncertain solely because a score is "
    "not a calibrated probability or does not localize; name a concrete image "
    "counter-example or a case-specific applicability doubt instead. "
    "`Not tampered` means this examination found no evidence sufficient to support "
    "local tampering; it is not proof that nothing was altered. A valid local score "
    "below its decision threshold, with no high-response region, supports `Not "
    "tampered`; do not choose Uncertain merely because the score cannot prove "
    "absence. Use local Uncertain when the score is above threshold but only a "
    "candidate, the map is unreliable, the measurement failed, or no local tool "
    "measured the local question. `Uncertain` is not a generic abstention: name "
    "which question is uncertain, what limits the evidence (failed/missing "
    "measurement, applicability, low reliability, image-text mismatch), and what "
    "information is missing. Do not use 'cannot prove it was not tampered' as the "
    "whole reason, and do not turn a missing measurement into Not tampered. "
    "Local closing check: if a local expert was measured, the report must not say "
    "it was not measured or not called; distinguish 'measured but evidence "
    "limited' from 'not called'. If TruFor and PIM own hotspots overlap with a "
    "strong response (明显/很强) and at least 较高/高 reliability where available, "
    "and no specific same-region structure (watermark, logo, timestamp, border, "
    "text, or an existing object boundary) explains the position and shape of the "
    "hotspot, choose local Tampered; do not use generation texture, generation "
    "process, or natural appearance as the counter-evidence. Exception: if the "
    "overlapping strong response is exactly a visible watermark, logo, timestamp, "
    "border, or text overlay, treat that candidate as non-content and exclude it; "
    "strong responses from both experts on a watermark still do not make it a "
    "local edit. Put "
    "local suspicions in `suspicious_regions` with original-image [0,1000] bbox, a "
    "concrete reason, and the evidence_id(s) that support them; use an empty list "
    "when there is no local suspicion. A full-image bbox means the global range, "
    "not a localized finding. A bright map region is a candidate, not proof. "
    "Whole-image evidence and local evidence answer different questions: explain "
    "their separate contributions; do NOT average them and do NOT treat the "
    "coincidence as mutual verification. Call order is yours: if your initial "
    "observation gives a concrete local suspicion, you may call a local tool first, "
    "then decide whether a whole-image tool is needed for the overall question. "
    "Before a verdict, check which question has a valid measurement, which is "
    "unresolved, and whether an untried served tool could change the answer. If it "
    "could, and the budget allows, call it. If you conclude with one tool, explain "
    "why the other measurement would not materially change the final conclusion. "
    "Do not cite 'X was not called' as the reason for Uncertain while X is still "
    "callable; if X failed, treat that gap separately. MULTIPLE LOCAL TOOLS: when "
    "more than one local tool is served, each has its own call ID, call status and "
    "evidence attribution. You may measure with one and skip the other. one valid "
    "local measurement is a local evidence base, not automatic closure; whether "
    "you can close depends on whether a specific suspicion still materially "
    "affects the local judgment. When you skip a served local tool, say what it "
    "could add and why it would not materially change the local answer. Do not "
    "call every local tool merely to fill a list, and never treat one local tool's "
    "score as another's. Local tool artifacts: when a served local tool returns "
    "maps, the original crop, anomaly map and confidence map show the SAME content "
    "region at the same content size; titles and colour legends are outside the "
    "content. In the anomaly map blue is low and red is high response; in the "
    "confidence map blue is low and red is high reliability. For that same region, "
    "state separately: (a) what is visible in the original, (b) what the anomaly "
    "response is there, (c) what the reliability is there, and (d) how that "
    "combination supports or limits the local conclusion. Do not transfer a red "
    "background in the reliability map onto the object; check the object's own "
    "location. Do not assert a specific editing process from an anomaly map. If a "
    "local tool returns no visual artifacts, it provided only its score; do not "
    "infer a map or a region it did not return. Bboxes are normalized [0,1000]; "
    "pixel dimensions and layout values are never bboxes.\n")

JOINT_RULE_10 = (
    "\n10. When a whole-image origin tool and a local manipulation tool are both "
    "served, do not merge their questions: the whole-image tool speaks to the "
    "single overall truth verdict; the local tool speaks to local manipulation and "
    "may return same-region map/conf panels in original-image coordinates. The "
    "five PROBE bands read as follows: lower bands weaken whole-image AI-generation "
    "suspicion; upper bands strengthen it; a sufficiently strong score can support "
    "overall Fake; lower bands do not by themselves establish overall Real and do "
    "not exclude local editing. Natural appearance or a low local score does not "
    "cancel a strong global score. It is not a separate 'whole image AI-generated' "
    "answer, and the model must not output whole_image_generation. A map bright spot is a local candidate, not "
    "proof; for the same content location, state the original content, the anomaly "
    "response, and the reliability separately, give the region in normalized "
    "[0,1000], and cite the evidence_id. Do not transfer a red background in the "
    "reliability map onto the object. Do not assert a specific editing process from "
    "the map. Do not average the two scores or call simultaneous high scores mutual "
    "verification. If local_manipulation=Tampered, the overall verdict MUST be Fake. "
    "If more than one local tool is served, their statuses and evidence are "
    "independent; one valid local measurement is a local evidence base, not "
    "automatic closure—whether to close depends on whether a specific suspicion "
    "still materially affects the local judgment.\n")


FAST_VERDICT_JSON = (
    '{\"verdict\": \"Real\"|\"Fake\"|\"Uncertain\", '
    '\"report\": \"one short sentence in Chinese naming the main evidence and the main limitation\"}')
FAST_GUIDANCE = (
    "\nFAST MODE (this session answers only the overall question): output ONLY "
    "`verdict` (Real / Fake / Uncertain) and one short `report` sentence. Do NOT "
    "output whole_image_generation, local_manipulation, suspicious_regions or a "
    "separate synthesis.\n"
    "CLOSE FIRST. If a measurement you already have is sufficient, conclude now; "
    "do not call another tool merely to fill an unmeasured field or because a "
    "tool is still available. Specifically:\n"
    "- PROBE: sufficiently strong whole-image AI-generation evidence, with no "
    "specific whole-image counter-evidence, supports verdict Fake directly. Local "
    "unmeasured, local no-edit, or other tools still available do NOT weaken an "
    "established whole-image Fake.\n"
    "- Local expert: a strong edit finding in a specific content region, with no "
    "concrete counter-evidence explaining the response at that same region, "
    "supports verdict Fake directly; one local expert is enough. State where the "
    "anomaly evidence falls and what the original content there shows; you do not "
    "need to first name what changed or the editing method. Distinguish strong "
    "evidence from an isolated hotspot. For TruFor, combine the anomaly map with "
    "the reliability at the same region; for PIM, judge the hotspot by the content "
    "it covers and the specific evidence at that location.\n"
    "- PROBE answers only whole-image AI origin; a local tool answers local "
    "editing. Do not merge or average them. A visible watermark, natural edge or "
    "compression boundary explains only its own region; it does not dismiss a "
    "different content hotspot.\n"
    "Only when the current evidence is insufficient should you consider a "
    "follow-up measurement or Uncertain.\n"
    "REAL: a low PROBE score weakens whole-image AI-generation suspicion; it does "
    "not by itself establish Real and cannot answer whether a later local edit "
    "exists. Local edits may be hard to see; a natural-looking picture or no "
    "obvious seam cannot alone exclude local editing. When only a low PROBE is "
    "measured, no valid local measurement exists, and a local expert and budget "
    "are available, the controller sends Real back for one review. Decide whether "
    "one local measurement could change the overall conclusion; if it could, "
    "choose TruFor or PIM yourself. If you still conclude Real, close with one "
    "sentence combining this image and the existing evidence. A low PROBE score "
    "does not by itself establish Real.\n"
    "Call order is yours. If a concrete region looks suspicious, call a local "
    "tool first; otherwise either served tool may start. Never repeat a "
    "measurement. If you close with one tool, the report names what it supports "
    "and what remains unmeasured. In fast mode, do not turn a missing second "
    "dimension into a reason for Uncertain.")
FAST_RULE = (
    "\n10. FAST CLOSE FIRST: when a measurement you already have is sufficient, "
    "conclude immediately; do not call another tool merely because it is available "
    "or a field is unmeasured. The five PROBE bands read as lower bands weaken "
    "whole-image AI-generation suspicion and upper bands strengthen it; a "
    "sufficiently strong PROBE reading with no specific whole-image "
    "counter-evidence supports Fake directly. A sufficiently strong local edit "
    "finding in a specific content region, with no same-region concrete "
    "counter-evidence, supports Fake directly; one local expert is enough. Local "
    "unmeasured, local no-edit, or other available tools do not weaken an "
    "established whole-image Fake. Only insufficient evidence calls for a "
    "follow-up measurement or Uncertain.\n"
    "\n11. FAST REAL CLOSING: a low PROBE score weakens whole-image AI-generation "
    "suspicion; it does not by itself establish Real and cannot answer whether a "
    "later local edit exists. Local edits may be hard to see; a natural-looking "
    "picture or no obvious seam cannot alone exclude local editing. When only a "
    "low PROBE is measured, no valid local measurement exists, and a local expert "
    "and budget are available, the controller sends Real back for one review. "
    "Decide whether one local measurement could change the overall conclusion; if "
    "it could, choose TruFor or PIM yourself. If you still conclude Real, close "
    "with one sentence combining this image and the existing evidence.\n")
FAST_LOCAL_EVIDENCE_GUIDANCE = (
    "\nFAST LOCAL EVIDENCE (after a local tool returns): You may state where the "
    "anomaly evidence falls and what the original content there shows without first "
    "naming what changed or the editing method. If a local expert gives strong "
    "evidence in a specific content region and there is no concrete counter-evidence "
    "that explains the response at that same region, accept it and close Fake. With "
    "sufficient evidence, one local expert can support overall Fake; you do not need "
    "the second local expert or a whole-image measurement before closing. Distinguish "
    "strong evidence from an isolated hotspot. For TruFor, read the anomaly map "
    "together with the reliability at the same region: high anomaly plus usable "
    "same-region reliability and a specific content location is strong; a bright "
    "spot without same-region reliability or content support is only a hotspot. For "
    "PIM, judge the hotspot by the content it covers and the specific evidence at "
    "that location; PIM has no reliability map, so its absence alone is not a reason "
    "to dismiss a content-specific response, and a bright region alone is not proof. "
    "If the evidence is still insufficient, decide whether to call the other served "
    "local tool or return Uncertain. PROBE answers only whether the whole image is "
    "AI-generated; its score neither proves nor disproves local manipulation.\n")
FAST_LOCAL_EVIDENCE_RULE = (
    "\n12. FAST LOCAL EVIDENCE: a strong local-expert finding in a specific content "
    "region can support overall Fake on its own, even when you cannot name the edit "
    "or its method. State where the evidence falls, the same-region content, and for "
    "TruFor the same-region reliability. Distinguish strong evidence (TruFor anomaly "
    "+ same-region reliability; PIM content-specific hotspot) from an isolated bright "
    "spot. A watermark/edge/compression explanation excludes only its own region. If "
    "evidence is insufficient, call the other local tool or return Uncertain. PROBE "
    "only answers whole-image AI origin.\n")
FAST_ACTION_PROTOCOL = (
    "\nFAST ACTION PROTOCOL (exactly one action per turn; the action itself "
    "states whether you can close):\n"
    "- <call_x></call_x>: current evidence is insufficient; continue by "
    "calling one served expert that has not been measured. Do not output a "
    "verdict in the same turn.\n"
    "- <verdict> with Real or Fake: you can close; the report gives one "
    "sentence naming the evidence basis. Do not call a tool in the same "
    "turn.\n"
    "- <verdict> with Uncertain: evidence is still insufficient and no "
    "available follow-up can resolve the remaining doubt; the report gives "
    "one sentence naming the reason.\n"
    "Two calls, or a call together with a verdict, in one turn is a format "
    "error; so is a turn with no legal action.\n")
FAST_ACTION_RULE = (
    "\n13. FAST ACTION PROTOCOL: output exactly one action per turn. A "
    "<call_x> action means the evidence is insufficient: call one served, "
    "not-yet-measured expert. A <verdict> action with Real or Fake means you "
    "can close: give the evidence basis in one report sentence. A <verdict> "
    "action with Uncertain means the evidence is insufficient and no "
    "available follow-up can resolve the doubt: give the reason in one "
    "report sentence. Multiple actions in one turn, or no legal action, is "
    "a format error.\n")
FAST_FIRST_LOOK = (
    "\nFIRST LOOK (do this before selecting a tool): inspect the main objects as "
    "physical objects. Check whether each one is supported/grounded, whether its "
    "scale and perspective fit the scene, and whether its boundary, lighting and "
    "reflection match the surroundings. If you find a concrete inconsistency, put "
    "its normalized [ymin, xmin, ymax, xmax] box in `Suspected Region`, and in "
    "`Suspected Anomalies` say briefly what you see (object, support, perspective "
    "or boundary). Then choose the tool yourself: a concrete local anomaly is "
    "grounds to call a served local manipulation tool first. If no concrete "
    "anomaly is visible, write `Suspected Region: none` and you may call a "
    "whole-image origin tool first. Do not write none just because the scene is "
    "globally plausible; do not call a whole-image tool before naming a concrete "
    "local observation when one exists.\n")
# Shared FIRST LOOK block.  The legacy name is kept because the fast A/B
# prompts and tests from §14.15 reference it; new callers use `first_look`.
FIRST_LOOK = FAST_FIRST_LOOK
DEEP_SYNTHESIS_GUIDANCE = (
    "\nDEEP MODE SYNTHESIS: in addition to the overall verdict and the local "
    "conclusion, write `synthesis`: one coherent paragraph after the evidence "
    "record. It must connect the key visual observations and the tool "
    "measurements, explain how they support the overall verdict, and name the "
    "remaining uncertainty. For every served tool that was not called, say what "
    "it could have added and why this case could proceed without it. Do not turn "
    "the synthesis into a second list of scores; explain the reasoning.\n")
DEEP_SYNTHESIS_RULE = (
    "\n11. DEEP MODE: the verdict must include a non-empty `synthesis` paragraph "
    "after the local conclusion and the report. It connects observations, evidence "
    "and the overall verdict, and explains why any served-but-unused tool could be "
    "skipped.\n")
DEEP_PIM_GUIDANCE = (
    "\nPIM EVIDENCE (deep mode): PIM is a map-only local tool. After PIM returns, "
    "state explicitly (a) which part of the image its high response falls on and "
    "the normalized bbox of that actual response, (b) whether that location is "
    "inside or outside the region you asked to inspect, and (c) whether it supports "
    "or conflicts with the TruFor anomaly/confidence reading for the same content. "
    "PIM has NO image-level score and NO confidence map: do not dismiss it merely "
    "because it lacks a score. Judge its value from where the response falls and "
    "whether the original content there shows a plausible edit boundary. A response "
    "on a natural edge, watermark, background or compression boundary is a candidate "
    "that may not be tampering; if that is the only support, do not set "
    "local_manipulation=Tampered without a concrete content change. Before you "
    "conclude with local_manipulation=Uncertain while PIM is still untried, decide "
    "once: if PIM's map could resolve the specific uncovered or unreliable content "
    "region, call PIM (one call); if it cannot, say why. Do not write that PIM is "
    "needed and then submit a verdict without calling it. If you use PIM's response "
    "as a suspicious region, put the actual response location in "
    "`suspicious_regions`, not the requested crop by default; if the response is "
    "outside the requested region, say so.\n")
DEEP_PIM_RULE = (
    "\n12. PIM EVIDENCE: after PIM, name the high-response location, compare it with "
    "the original suspicion and the TruFor map/confidence result, and say whether "
    "the response supports or conflicts with the local conclusion. PIM has no "
    "image-level score; its map location and the original content are the evidence.\n")
DEEP_LOCAL_EXPLANATION_GUIDANCE = (
    "\nLOCAL EVIDENCE EXPLANATION (deep mode): after EVERY TruFor or PIM return, "
    "the next response must first explain that evidence in one or two natural "
    "sentences inside `<planning>` (if continuing) or `<reasoning>` (if "
    "concluding), before the action.  Say: (a) where the response falls in the "
    "ORIGINAL image, using normalized [ymin,xmin,ymax,xmax] when a region is "
    "available; (b) what is visible at that location in the original; (c) how "
    "it affects the local_manipulation judgment.  For TruFor, also state the "
    "reliability at that same response region.  Natural wording is fine — no "
    "fixed heading or fields are required.\n"
    "SCOPE: a watermark, natural edge, compression, background or other natural "
    "explanation applies ONLY to the hotspot you name.  It does not explain a "
    "different independent content hotspot elsewhere in the image.  If another "
    "content hotspot exists, inspect that region separately using the original "
    "image and its reliability.  A response that matches a concrete content "
    "anomaly in the original may support Tampered without naming the edit "
    "method.  If the evidence is still insufficient and a recheck could change "
    "the local conclusion, decide whether to call PIM.  The overall verdict is "
    "the single whole-image truth judgment; local naturalness does not settle it. "
    "A sufficiently strong upper-band PROBE score strengthens whole-image "
    "AI-generation suspicion and can support overall Fake; lower bands weaken "
    "suspicion but do not by themselves establish overall Real and do not exclude "
    "local editing. Natural appearance or a low local score does not cancel a "
    "strong global score. It is not a separate AI-generated field.\n")
DEEP_LOCAL_EXPLANATION_RULE = (
    "\n13. LOCAL EVIDENCE EXPLANATION: after TruFor/PIM, start the next "
    "planning/reasoning with one or two natural sentences covering the response "
    "location, visible original content, and effect on the local judgment; "
    "TruFor also states same-region reliability.  No fixed heading or fields "
    "are required.  A watermark/natural-edge/compression explanation is scoped "
    "to its named hotspot and must not dismiss a different independent content "
    "hotspot.  A concrete content anomaly can support Tampered without naming "
    "an edit method.  If a recheck could change the local conclusion, decide "
    "whether to call PIM.  Overall truth stays on whole-image evidence; do not "
    "write a separate whole_image_generation field.\n")
DEEP_CANDIDATE_DECISION_GUIDANCE = (
    "\n" + CANDIDATE_EVIDENCE_POLICY_EN + "\n"
    "CANDIDATE EVIDENCE DECISION (deep mode): before selecting "
    "local_manipulation, assess every candidate that could change the local "
    "conclusion, one by one, as `支持编辑`, `可解释`, or `仍存疑`. Cite the "
    "candidate_id and its actual per-source evidence: TruFor's own-region mean "
    "response and reliability, PIM's own-region mean response (PIM reliability "
    "is unavailable), and the TruFor reliability measured inside the actual "
    "overlap when supplied.  `per_source` says which expert produced which "
    "number; `overlap` is the actual intersection, not a same-bbox assumption. "
    "Applicable same-region high-reliability expert evidence takes precedence "
    "over a bare impression that the region 'looks natural'. To mark a "
    "high-response candidate `可解释`, name the specific original structure "
    "whose location and shape explain that hotspot; a generic mention of a "
    "watermark, edge, background or compression is insufficient. If a hotspot "
    "remains unexplained and its reliability is low (or PIM reliability is "
    "unavailable), use local_manipulation=Uncertain after the existing review "
    "rather than a confident Not tampered.  This is a required checklist: write "
    "one line per material local candidate in your reasoning, using "
    "`cX=支持编辑`, `cX=可解释` or `cX=仍存疑`; a local Not tampered is "
    "inconsistent if a material candidate is unassessed.  A high same-region "
    "TruFor/PIM response with TruFor reliability at or above 0.7 and a real "
    "overlap cannot be dismissed by 'looks natural' alone; choose 支持编辑 or "
    "仍存疑, and do not choose Not tampered for that candidate unless it is "
    "exactly a visible non-content watermark; a watermark exception applies "
    "only to that candidate and does not clear another candidate.  If the "
    "choice is 支持编辑, local Tampered is allowed directly from the expert "
    "evidence and candidate bbox; you need not first see what changed or name "
    "the edit method, and the overall verdict MUST then be Fake.  PROBE is a "
    "whole-image measurement: its upper bands strengthen whole-image AI-generation "
    "suspicion and a sufficiently strong score can support overall Fake; its lower "
    "bands weaken suspicion but do not by themselves establish overall Real and do "
    "not exclude local manipulation. Natural appearance or a low local score does "
    "not cancel a strong global score. It must not be written as a separate "
    "AI-generated field. Judge local first, then synthesize the overall verdict. Do not give "
    "High-certainty Real from a low PROBE score alone while a local doubt could "
    "change the overall conclusion. Do not set overall Uncertain solely because "
    "PROBE is not calibrated or does not localize; state a concrete image "
    "counter-example or a case-specific applicability doubt. Visual naturalness "
    "alone does not override PROBE.\n")
DEEP_CANDIDATE_DECISION_RULE = (
    "\n14. CANDIDATE EVIDENCE DECISION: before the local label, assess each "
    "material candidate as 支持编辑 / 可解释 / 仍存疑, citing candidate_id and "
    "per-source evidence (TruFor own mean/reliability; PIM own mean, no "
    "reliability; overlap TruFor reliability). High-reliability same-region "
    "evidence outranks 'looks natural'. Explaining away a hotspot requires the "
    "specific original structure and how its location/shape matches; generic "
    "watermark/edge/background wording is not enough. An unexplained hotspot "
    "with low reliability (or PIM-only, no reliability) supports local "
    "Uncertain. A candidate with TruFor mean >=0.5, TruFor reliability >=0.7 "
    "and a real TruFor/PIM overlap is positive same-region evidence: choose "
    "支持编辑 or 仍存疑, never Not tampered, unless that candidate is exactly a "
    "visible watermark/logo/timestamp/border/UI overlay; for that candidate "
    "mark 可解释 and exclude that candidate only. A visible watermark/logo is "
    "not content addition and overrides the strong-evidence rule for that "
    "candidate only; it does not clear another candidate or make the whole "
    "local label Not tampered by itself; every other candidate is judged "
    "independently. Natural background, trees, grass, sky, terrain or texture "
    "is content, not such an exception.  If the choice is 支持编辑, local "
    "Tampered is allowed directly from the expert evidence and candidate bbox; "
    "you need not see the edit first or name its method, and the overall "
    "verdict MUST then be Fake. PROBE is whole-image evidence for the overall "
    "verdict: upper bands strengthen whole-image AI-generation suspicion and a "
    "sufficiently strong score can support Fake; lower bands weaken suspicion but "
    "do not by themselves establish Real and do not exclude local editing. Natural "
    "appearance or a low local score does not cancel a strong global score. Do not "
    "set High-certainty Real from low PROBE alone while a local doubt could change "
    "the overall conclusion. Do not set "
    "overall Uncertain solely because PROBE is not calibrated or does not "
    "localize; state a concrete image counter-example or a case-specific "
    "applicability doubt. Visual naturalness alone does not override PROBE. "
    "The per-candidate assessment is a required audit: write "
    "`cX=支持编辑|可解释|仍存疑` for every material candidate.\n"
    "\n15. TOOL STATUS: the controller supplies the authoritative measured / "
    "failed / not-called record. Do not claim a measured tool was uncalled; "
    "explain only how each measured expert affects the conclusion and why any "
    "still-available uncalled tool was skipped.\n")

PROMPT_TAIL_BASE = (
    "\nEach evidence token you receive has EXACTLY these fields:\n"
    "  `evidence_id`, `expert`, `capability`, `measurement`, `status`, `scope`,\n"
    "  `score` = {`name`, `value`, `range`, `direction`, `direction_for_this_value`,\n"
    "             `threshold`, `threshold_chosen_on`, `raw_band`,\n"
    "             `is_calibrated_probability`: always false},\n"
    "  `reading` = a short account of what was measured and the conditions under which\n"
    "              the number may be read,\n"
    "  `artifact_layout` (when maps are attached) = content-area label and\n"
    "             colour-legend names (no layout value is a bbox),\n"
    "  and, when the tool rendered one, `visual_artifacts` + `artifact_meaning`.\n"
    "  `expert` is the stable CALL ID of the tool that produced this token; `capability`\n"
    "  says which question it answers.\n"
    "\n1. There is ONE score per token. Its `direction` says which side means what —\n"
    "   follow it, never your own expectation about the tool. Scores from different\n"
    "   tools are NOT comparable and must not be averaged or ranked against each other.\n"
    "2. Read the `reading` before using the number: it states the conditions. `direction`\n"
    "   is the tool's scale; `direction_for_this_value` is what THIS number means under\n"
    "   those conditions. When it is `Uncertain`, the number carries no direction here:\n"
    "   say so instead of forcing one.\n"
    "3. A whole-image origin tool's score may be the model's predicted probability for\n"
    "   the AI-generated/fake class (its own threshold is in the token; check the\n"
    "   direction field), but it is NOT calibrated on this project's target data. Other\n"
    "   tools' scores may not be probabilities. Never present any raw score as a\n"
    "   calibrated probability.\n"
    "4. `status` tells you whether a measurement happened: a `failed` or missing\n"
    "   measurement is NOT a neutral result, and must never be reported as one. State\n"
    "   which measurement is missing and how that gap limits the current conclusion.\n"
    "   If another served tool can still measure that question and the budget allows,\n"
    "   call it before treating the gap as final.\n"
    "5. `scope` says what the tool could see: `global` = the whole image;\n"
    "   `center_crop` = it never saw the edges. Do not restate a crop-based measurement\n"
    "   as a whole-image finding, and do not restate a whole-image score as describing\n"
    "   an area.\n"
    "6. `visual_artifacts` are tool-produced images delivered with this token.\n"
    "   A local tool that returns maps delivers an original crop, an anomaly-map crop\n"
    "   and a confidence-map crop of the SAME content region at the same content size;\n"
    "   titles and colour bars are outside the content. For that region, state\n"
    "   separately: what is visible in the original, what the anomaly response is\n"
    "   there, what the reliability is there, and how that combination supports or\n"
    "   limits the conclusion. Do not transfer a red background in the reliability map\n"
    "   onto the object; check the object's own location. In the anomaly map, blue =\n"
    "   low response and red = high response. In the confidence map, blue = low\n"
    "   reliability and red = high reliability. A red/bright region is a LOCAL\n"
    "   candidate, not proof; low confidence means do not lean on that area. Do not\n"
    "   assert a specific editing process (for example 'text was added later') from\n"
    "   an anomaly map. Artifacts do not replace the score and are not calibrated\n"
    "   probabilities. Predicted boxes are normalized original-image [0,1000];\n"
    "   never copy a pixel dimension, canvas size or layout value into a bbox.\n"
    "   If the panels are a full-frame context view, do not use\n"
    "   [0,0,1000,1000] as a local suspicious region; leave suspicious_regions\n"
    "   empty and say no localized region was established. If they are an\n"
    "   anomaly-peak inspection crop, it is a candidate from the existing map,\n"
    "   not a new measurement and not a predicted bbox. If a tool returned no\n"
    "   `visual_artifacts`, it provided only its score; do not infer a map or a\n"
    "   region it did not return.\n"
    "7. `raw_band` is a five-bin reading aid. For a whole-image PROBE raw score,\n"
    "   the bands mean: [0,0.2) greatly weakens whole-image AI-generation\n"
    "   suspicion; [0.2,0.4) weakens it; [0.4,0.6) is near the discriminant\n"
    "   threshold and is only a weak directional signal; [0.6,0.8) strengthens\n"
    "   it; [0.8,1] greatly strengthens it. The middle band needs more visual and\n"
    "   other-measurement analysis. These are raw-score readings, not calibrated\n"
    "   probabilities or labels; the raw score and 0.5 threshold are preserved.\n"
    "   A strong upper-band score can support overall Fake; a lower-band score\n"
    "   weakens AI-generation suspicion but does not by itself establish overall\n"
    "   Real and does not exclude local editing. It does not map directly to a\n"
    "   label or confidence, and the same band across tools does not mean equal\n"
    "   evidence strength.\n"
)

# Reading rules that only make sense when the tool is served.  A session
# without PROBE must not be told how to read PROBE's token: the prompt's job is
# to describe this session, and the model is never shown a tool it cannot call.
#
# 这里**没有 probe**：登记表标签（`REGISTRY_TAGS`）的说明由 `_registry_tool_text`
# 生成，而本表在拼接时明确过滤掉这些标签——所以 probe 的条目曾经是一段永远不
# 生效的死代码（写在那儿，模型永远看不到）。它唯一有用的那句（PROBE 的分数不是
# 校准概率）已搬进登记表的 `prompt_note`，那里才是模型真正读到的地方。
TOOL_READ_NOTES: Dict[str, str] = {}

PROMPT_TAIL_RULES = "\nRULES:\n1. Before you conclude, check which questions already have a valid measurement,\n   which are unresolved, and which served tools have not been tried. If an\n   unresolved question is material to the final verdict, and a served tool is\n   applicable and the budget allows, call it. Use as many measurements as the\n   unresolved questions require, but never repeat a measurement. A single-tool conclusion is allowed only when you explain why the second measurement would not materially change the final conclusion.\n2. Call each tool AT MOST ONCE per session. Every tool measures the WHOLE image, so a\n   second call — whatever region you name — returns the same measurement: the system\n   answers it with the numbers you already have, and the turn is wasted. This is a\n   hard rule, not advice.\n3. EVERY response carries exactly one action tag: one <call_x> (bbox optional) or\n   one <verdict>. A response with no tag, or with more than one action, is refused.\n4. NEVER fabricate evidence — only reference evidence tokens you have received.\n5. You decide when the evidence is sufficient to conclude. `Uncertain` is not a default\n   when a tool is still available: if an unresolved question could be answered by a served,\n   applicable tool and the budget allows, investigate before concluding. If the evidence is\n   weak, conflicting, or mostly `Uncertain`/`disabled`, you may still say \"Uncertain\" — an\n   honest Uncertain is preferred over a confident mistake — but it must describe the\n   limitation that remains after the feasible investigation, or explain why the\n   investigation cannot continue (failed tool, no applicable tool, budget/format limit).\n   Do not write \"I did not call X\" as the reason for Uncertain when X is still callable.\n   An Uncertain conclusion must say which question is uncertain, what limits the evidence\n   (failed/missing measurement, applicability, low reliability, image-text mismatch), and\n   what is missing. `Not tampered` means this examination found no evidence sufficient to\n   support local tampering; it is not proof of absence, and a missing measurement must not\n   become Not tampered. A valid local score below its decision threshold, with no high-response region,\n   does support Not tampered; do not choose Uncertain merely because the score\n   cannot prove absence.\n6. Describe only what you can SEE before a call — appearance, texture, edges, lighting.\n   You cannot see SRM residuals, DCT histograms or sensor noise in the picture itself;\n   make those claims only after the tool that measures them has returned a token.\n7. Every conclusion states the scope of the evidence: how many distinct tools returned\n   a VALID measurement, and whether you compared them ACROSS TOOLS. Call it a cross-tool\n   comparison, never \"independent cross-validation\": two detectors can share training\n   sources or fail together. Never write the Chinese phrases \"交叉验证\", \"相互验证\",\n   \"共同支持\" or \"相互支持\" in reasoning or report; state the two separate\n   contributions instead. One measurement is not a comparison, and calling a second tool\n   does not by itself make the verification independent. When a whole-image measurement\n   and a local measurement are both high, explain their separate contributions; do not\n   average them or call the coincidence mutual verification. State what the missing evidence limits only when it\n   bears on the conclusion.\n8. Visible artefacts are observations (blockiness, blur, banding): describe them, do not\n   assert their cause. An anomaly map shows a response, not an edit history; never state\n   which edit was performed (for example, text added later). Never claim that compression, re-encoding or sensor noise has been\n   measured, ruled out or shown not to affect a result — only the tool that measures\n   them may say anything about them, and only within its recorded `scope`. Take image\n   dimensions from the input metadata; never infer \"high resolution\" from appearance.\n9. `certainty` is YOUR OWN qualitative certainty in the final overall verdict.\n   For Real or Fake use High / Medium / Low; for Uncertain use null and do NOT report\n   a separate \"confidence in abstaining\". High = the key evidence applies to this\n   task, supports the final conclusion, and no important unresolved issue is likely\n   to change it. Medium = the conclusion is supported, but a false positive, local\n   reliability limit, or another reasonable explanation still needs weight. Low =\n   evidence is weak, contradictory, a key measurement is missing, or image-text\n   correspondence is unclear. Never derive certainty from tool scores, score\n   bands, tool counts or a formula, and do not force a uniform distribution.\n   An `Uncertain` verdict with High/Medium/Low certainty is invalid: certainty is\n   not a confidence in abstaining. Use null for Uncertain. Do not treat an\n   uncalibrated tool score as uninformative: the raw score is used with its\n   recorded measured performance, and a high whole-image score is evidence for\n   AI-generated unless a concrete visual or other measurement contradicts it. Do\n   not set a dimension or the overall verdict to Uncertain solely because a score\n   is not a calibrated probability. High requires no important unresolved issue:\n   if your own main limitation says the key measurement is uncalibrated, only a\n   candidate, or missing, use Medium or Low, not High.\n   The whole-image origin capability and the local manipulation capability answer\n   logically independent questions: a low local score (no local tampering) does not\n   weaken a high whole-image score, because a whole AI-generated image need not\n   contain local tampering. Do not require local\n   evidence to corroborate whole-image generation, and do not downgrade a\n   well-supported whole-image AI-generated answer merely because the local\n   question is unmeasured or negative. Whole-image generation and local editing\n   are independent: a generated image may also be locally tampered, and an\n   authentic capture may contain a later local edit. Never infer\n   local_manipulation=Not applicable from whole_image_generation=AI-generated or\n   from a high whole-image score; local must be Tampered, Not tampered or Uncertain\n   from local evidence. If whole_image_generation is AI-generated, overall MUST Fake\n   even when local is Uncertain or Not tampered. If local is Tampered, overall\n   MUST Fake even when whole is Uncertain.\n   OVERALL LABEL: verdict answers whether the image contains this project's target\n   whole-image generation OR target local content tampering. Real = the evidence\n   tends to authentic capture AND this examination found no evidence sufficient to\n   support target local tampering. Fake = the evidence supports at least one of\n   whole-image generation or target local tampering. Uncertain = the evidence is\n   insufficient for either choice, or an unresolved contradiction could change it.\n   Target local tampering means content addition, deletion or replacement; ordinary\n   re-encoding or resizing is not itself Fake. Authentic capture and later local\n   tampering can coexist; a low whole-image score alone does not establish overall Real.\n   A dimension being Uncertain does NOT force the overall verdict to be Uncertain:\n   whole-image evidence may support Fake while local is Uncertain, or local tampering\n   may support Fake while whole-image is Uncertain. If whole_image_generation is\n   AI-generated, the overall verdict MUST be Fake (keep local_manipulation at\n   Uncertain if it was not measured). If local_manipulation is Tampered, the\n   overall verdict MUST be Fake (keep whole-image at Uncertain if it was not\n   measured). Do NOT write overall Uncertain while either definite Fake\n   dimension remains; if you believe that dimension itself is unreliable,\n   downgrade that dimension to Uncertain and name the unresolved contradiction.\n   Conversely, local `Not tampered` alone, or an unmeasured whole-image question\n   while a whole-image tool is still available, does not establish overall Real: state the\n   positive evidence tending to authentic capture. A local anomaly\n   response is a candidate, not proof; if you describe it as only a candidate and\n   cannot name a supported content change, use local `Uncertain`, not `Tampered`.\n   A mid-band anomaly score (the `higher` band, not the `high` band) is a\n   candidate; without same-region reliability and a concrete content change, use\n   local `Uncertain`. A high-band score in a non-content area is also a candidate,\n   not `Tampered`.\n   Before concluding, check that the overall label, the two dimensions, and the\n   report are consistent. The report must give one short sentence naming the main\n   support and the main limitation; the main support must support the overall\n   verdict, not the opposite direction.\n"

SUBSET_NOTE = ("(In this session ONLY the tools listed above exist. Requests for any other "
               "tool will not be served, and spending a turn on one wastes the budget.)")


DEEP_OVERALL_RULES = (
    "   The overall `verdict` is the ONLY whole-image truth judgment. Use Real / "
    "Fake / Uncertain. PROBE measures whole-image origin evidence. Read its raw "
    "score in five bands: lower bands weaken whole-image AI-generation suspicion; "
    "upper bands strengthen it; a sufficiently strong score can support overall "
    "Fake. Lower bands do not by themselves establish overall Real and do not "
    "exclude local editing. Natural appearance or a low local score does not "
    "cancel a strong global score. The score is not a separate 'whole image "
    "AI-generated' label and must not be copied into a field the model writes. Do "
    "not set the overall verdict to Uncertain solely "
    "because a score is uncalibrated, not a probability, or not localizing; if you "
    "keep Uncertain, name a concrete visual or measured counter-example, or a "
    "case-specific applicability doubt.\n"
    "   Local manipulation is a separate finding. A definite local Tampered needs "
    "a valid local-capability measurement and same-region content support; when "
    "local_manipulation=Tampered, the overall verdict MUST be Fake. A local "
    "Not tampered or Uncertain does not by itself make the overall Real or "
    "Uncertain while whole-image evidence supports Fake. If overall Real, the "
    "evidence must tend to authentic capture and this examination must have found "
    "no evidence sufficient to support target local tampering; an absent local "
    "finding is not positive evidence of authentic capture, and an unmeasured "
    "whole-image tool that is still callable is a gap.\n"
    "   OVERALL LABEL: verdict answers whether the image is Real, Fake, or "
    "Uncertain under the project target (whole-image generation OR target local "
    "content tampering). Real = evidence tends to authentic capture AND no "
    "evidence sufficient for target local tampering. Fake = evidence supports "
    "whole-image generation OR target local tampering. Uncertain = evidence is "
    "insufficient for either choice, or an unresolved contradiction could change "
    "it. Target local tampering means content addition, deletion or replacement; "
    "ordinary re-encoding or resizing is not itself Fake. Authentic capture and "
    "later local tampering can coexist. If local_manipulation=Tampered, overall "
    "MUST be Fake; do not write overall Uncertain while local Tampered remains. "
    "If overall is Fake from whole-image evidence while local is Uncertain or "
    "Not tampered, say which measurement supports Fake.\n"
    "   Before concluding, check that the overall verdict, local_manipulation, "
    "suspicious_regions and report are consistent. The report gives one short "
    "sentence naming the main support and the main limitation; the main support "
    "must support the overall verdict, not the opposite direction. The model "
    "must not output whole_image_generation; the controller fills that "
    "compatibility field with the adopted overall verdict.\n")


def _deep_tail_rules() -> str:
    marker = ("   The whole-image origin capability and the local manipulation "
              "capability answer")
    index = PROMPT_TAIL_RULES.find(marker)
    if index < 0:
        raise RuntimeError("deep rule marker not found in PROMPT_TAIL_RULES")
    return PROMPT_TAIL_RULES[:index] + DEEP_OVERALL_RULES


def build_forensic_prompt(allowed_tools: Optional[Iterable[str]] = None,
                          request_mode: str = "deep",
                          capability_registry: Optional[CapabilityRegistry] = None,
                          fast_first_look: bool = False,
                          first_look: bool = False) -> str:
    """
    Assemble the forensic system prompt for a tool policy and request mode.

    Args:
        allowed_tools: call IDs the session will serve.  None keeps the legacy
            default list, reproducing the shipped prompt.  Source names and old
            tool names are resolved through the capability registry, so a
            caller holding an old trace does not have to translate them.
        request_mode: "fast" answers only the overall verdict with one short
            reason; "deep" keeps whole/local dimensions and requires a synthesis
            paragraph.  Old callers default to deep.
        capability_registry: binding table to use.  None loads the shipped one;
            tests and replacements pass an overlay.
        fast_first_look: legacy fast-only observation prompt variant.  It asks
            for a physical-object check (support, perspective, boundary) and a
            first-turn region before tool choice.  Default False preserves the
            previous fast prompt for the §14.14 baseline.
        first_look: shared observation prompt for fast and deep.  Same block as
            the legacy switch, but it is appended in either mode; the mode's own
            verdict schema and output rules are unchanged.  Default False.
    """
    if request_mode not in ("fast", "deep"):
        raise ValueError(f"request_mode must be 'fast' or 'deep', got {request_mode!r}")
    cap_registry = capability_registry or load_registry()
    requested = list(TOOL_ORDER if allowed_tools is None else allowed_tools)
    bindings: List[ToolBinding] = []
    unknown: List[str] = []
    for name in requested:
        binding = cap_registry.binding(name)
        if binding is None:
            unknown.append(str(name))
        elif binding not in bindings:
            bindings.append(binding)
    if unknown:
        raise ValueError(f"unknown tools: {unknown}")
    if not bindings:
        raise ValueError("a forensic prompt needs at least one tool; use the "
                         "baseline prompt for a no-tool session")
    bindings.sort(key=lambda item: (item.order, item.call_id))
    tools = [binding.call_id for binding in bindings]

    scores = _registry_entries()
    actions_list = []
    for binding in bindings:
        record = scores.get(binding.call_id)
        capability = cap_registry.capability(binding.capability)
        actions_list.append(_tool_text(binding.call_id, binding, capability, record))
    actions = "\n".join(actions_list)
    # The legacy default (probe/npr/univfd/noise/freq/jpeg) is the full
    # historical prompt and must not carry a "subset" banner.  Any policy that
    # omits one of those tools is a subset and says so; a dual policy that adds
    # a local tool but omits npr/univfd is also a subset.
    if allowed_tools is not None and not set(TOOL_ORDER).issubset(set(tools)):
        actions = actions + "\n" + SUBSET_NOTE
    # 登记表已把"测什么、怎么读、什么条件"写进了 action 段，故旧的两段仅用于
    # 没有登记条目、也没有能力说明的旧工具（freq/jpeg），且只在被允许时才出现。
    measures_text = "\n".join(
        TOOL_MEASURES[binding.call_id] for binding in bindings
        if binding.call_id not in REGISTRY_TAGS
        and not binding.model_note
        and binding.call_id in TOOL_MEASURES)
    measures = ("WHAT EACH TOOL ACTUALLY MEASURES (empirical calibration on this "
                "project's own format-balanced, labelled sources):\n"
                + measures_text + "\n\n") if measures_text else ""
    read_notes = "".join(TOOL_READ_NOTES[binding.call_id] for binding in bindings
                         if binding.call_id in TOOL_READ_NOTES
                         and binding.call_id not in REGISTRY_TAGS)

    mid = PROMPT_MID
    rules = PROMPT_TAIL_RULES
    if request_mode == "fast":
        mid = mid.replace(LEGACY_VERDICT_JSON, FAST_VERDICT_JSON)
        mid = mid.replace(
            "Before giving the verdict, check that the overall\n"
            " label, whole_image_generation, local_manipulation and report are mutually consistent.",
            "Before giving the verdict, check that the overall verdict and the one-sentence "
            "report are consistent and supported by the measurement(s) you actually received.")
        mid = mid.replace(
            "(certainty = your own qualitative certainty in the FINAL verdict: "
            "High/Medium/Low for Real/Fake, null for Uncertain; based on evidence\n"
            " quality, expert applicability and unresolved questions; not "
            "P(Real/Fake): RULES 9)",
            "(fast mode: do not output a certainty field; keep the report to one short sentence.)")
        if first_look or fast_first_look:
            mid += FIRST_LOOK
        mid += FAST_GUIDANCE
        mid += FAST_LOCAL_EVIDENCE_GUIDANCE
        mid += FAST_ACTION_PROTOCOL
        rules += FAST_RULE
        rules += FAST_LOCAL_EVIDENCE_RULE
        rules += FAST_ACTION_RULE
    elif request_mode == "deep":
        local_served = any(
            binding.capability == "local_manipulation" for binding in bindings)
        schema = JOINT_VERDICT_JSON if local_served else LEGACY_VERDICT_JSON
        deep_mid = DEEP_COMPACT_MID.replace("__SCHEMA__", schema)
        if local_served:
            deep_mid += DEEP_COMPACT_LOCAL
            deep_mid += DEEP_COMPACT_LOCAL_EXPLANATION
        if ("pim" in tools
                and os.environ.get("FORENSIC_DEEP_PIM_GUIDANCE", "1") != "0"):
            deep_mid += DEEP_COMPACT_PIM
        if first_look:
            deep_mid += FIRST_LOOK
        deep_mid += DEEP_FIELD_SEMANTICS
        deep_mid += DEEP_COMPACT_GUIDANCE
        prompt = (PROMPT_HEAD
                  + DEEP_ROLE_GUIDANCE
                  + "AVAILABLE ACTIONS (use EXACTLY these tag names — do NOT invent variations):\n"
                  + actions + "\n\nFORBIDDEN: one action with two calls, a call inside "
                  "planning/reasoning, invented tool names, or a call and verdict together.\n"
                  + deep_mid
                  + measures + DEEP_COMPACT_EVIDENCE
                  + read_notes + DEEP_COMPACT_RULES)
        return prompt
    role_note = DEEP_ROLE_GUIDANCE if request_mode == "deep" else ""
    prompt = (PROMPT_HEAD
              + role_note
              + "AVAILABLE ACTIONS (use EXACTLY these tag names — do NOT invent variations):\n"
              + actions + "\n\nFORBIDDEN:" + mid
              + measures + "HOW TO READ AN EVIDENCE TOKEN:"
              + PROMPT_TAIL_BASE + read_notes + rules)
    if request_mode == "fast":
        prompt = restore_fast_prompt(prompt)
    return prompt


FORENSIC_SYSTEM_PROMPT = build_forensic_prompt()

# A TruFor turn carries three images: the diagnostic region crop, the anomaly
# map and the confidence map.  Capping at two silently dropped the confidence
# map — the model then saw a bright anomaly map with no reliability signal.
# The aligned PIM presentation carries four: original crop, PIM map, TruFor
# anomaly and TruFor confidence, all on the same crop.
MAX_REGION_IMAGES_PER_TURN = 4
# The local-view input experiment attaches four overlapping crops to the
# first turn.  This is input-only; tools and the controller are unchanged.
MAX_INITIAL_LOCAL_VIEWS = 4

# No-tool variant (G2-d condition 1): the RGB baseline must answer from the
# image alone, so tool calls are forbidden instead of merely unavailable.
# The no-tool protocol, in two versions that differ for one reason.
#
# The historical one is what the G2-d/G3-e arms were measured under; it asks
# for reasoning and a verdict, and its text is frozen — those comparisons are
# part of the record and a prompt edit would quietly re-open them.
#
# The training version adds an explicit <observation> section.  Without it the
# model's visual description lands wherever it likes (a <planning> block it was
# not asked for, or the top of its reasoning), and the converter that builds
# training samples then has nowhere to read it from — which is how 30 of the
# first batch's 56 no-tool sessions became metadata-only observations and were
# rejected by the validator.
BASELINE_SYSTEM_PROMPT = """You are an AI forensic image analyst. Decide whether the image is real (camera-captured) or AI-generated/tampered using ONLY your own visual inspection. You have NO access to external forensic tools in this session.

CRITICAL OUTPUT FORMAT RULES:
1. Do NOT output <planning> or <call_*> tags — tool calls are forbidden.
2. Respond with a short <reasoning> block and then the verdict JSON:
<reasoning>
[your visual observations supporting the judgement]
</reasoning>
<verdict>
{"verdict": "Real"|"Fake"|"Uncertain", "confidence": 0.0-1.0, "primary_evidence": [], "report": "concise report in Chinese"}
</verdict>
"""

TRAINING_BASELINE_PROMPT = """You are an AI forensic image analyst. Decide whether the image is real (camera-captured) or AI-generated/tampered using ONLY your own visual inspection. You have NO access to external forensic tools in this session.

CRITICAL OUTPUT FORMAT RULES:
1. Do NOT output <planning> or <call_*> tags — tool calls are forbidden.
2. Respond with THREE sections in this order:
<observation>
[what you can actually see and a reviewer could check: subjects, composition,
texture, colour, lighting, edges — facts about the picture itself. No verdict,
no guess about how it was made.]
</observation>
<reasoning>
[what those observations suggest, and what remains uncertain]
</reasoning>
<verdict>
{"verdict": "Real"|"Fake"|"Uncertain", "certainty": "High"|"Medium"|"Low"|null, "primary_evidence": [], "report": "concise report in Chinese"}
</verdict>
(certainty = your own qualitative certainty in THIS verdict: High/Medium/Low for Real/Fake, null for Uncertain; based on evidence
quality, expert applicability and unresolved questions; not P(Real/Fake).)
"""



def _load_image(path: str) -> Optional[Image.Image]:
    """Load an image; relative paths resolve against the project root."""
    try:
        resolved = path if os.path.isabs(path) else os.path.join(PROJECT_ROOT, path)
        return Image.open(resolved).convert("RGB")
    except Exception:
        return None


def build_messages(image_path: str, history: List[Dict[str, str]],
                   system_prompt: str = FORENSIC_SYSTEM_PROMPT) -> List[dict]:
    """
    Convert internal conversation history into Qwen2.5-VL chat messages.

    Args:
        image_path: Path of the original image under analysis.
        history: List of {"from": "user"|"gpt", "value": str, ...} turns.
                 User turns may carry optional "image_paths" (region crops).
        system_prompt: System prompt variant (forensic default or the no-tool
                 baseline prompt used by the G2-d comparison).

    Returns:
        List of Qwen-style message dicts (role/content blocks).
    """
    messages: List[dict] = [
        {"role": "system", "content": system_prompt},
    ]

    for turn in history:
        role = turn.get("from", "user")
        value = turn.get("value", "")

        if role != "user":
            messages.append({"role": "assistant", "content": value})
            continue

        content_blocks: List[dict] = []

        if "<image>" in value:
            # Initial prompt: attach the original image, then any optional
            # first-turn local views (only the input experiment sets these).
            image = _load_image(image_path)
            if image is not None:
                content_blocks.append({"type": "image", "image": image})
            for region_path in list(turn.get("image_paths") or [])[:MAX_INITIAL_LOCAL_VIEWS]:
                region = _load_image(region_path)
                if region is not None:
                    content_blocks.append({"type": "image", "image": region})
            text = value.replace("<image>\n", "").replace("<image>", "")
        else:
            text = value
            # Diagnostic region crops attached to this turn (G1).
            for region_path in list(turn.get("image_paths") or [])[:MAX_REGION_IMAGES_PER_TURN]:
                image = _load_image(region_path)
                if image is not None:
                    content_blocks.append({"type": "image", "image": image})

        content_blocks.append({"type": "text", "text": text})
        messages.append({"role": "user", "content": content_blocks})

    if not history:
        # First turn: original image + task instruction.
        content_blocks: List[dict] = []
        image = _load_image(image_path)
        if image is not None:
            content_blocks.append({"type": "image", "image": image})
        content_blocks.append({"type": "text", "text": (
            "请分析这张图像的真实性，并使用法证工具箱开展多轮质证。"
            "首先输出 <planning> 标签，然后根据需要调用本会话提供的工具。"
        )})
        messages.append({"role": "user", "content": content_blocks})

    return messages


def collect_images(messages: List[dict]) -> List[Image.Image]:
    """Extract PIL images from message content blocks, in placeholder order."""
    images: List[Image.Image] = []
    for message in messages:
        content = message.get("content", "")
        if isinstance(content, list):
            for block in content:
                if isinstance(block, dict) and block.get("type") == "image":
                    image = block.get("image")
                    if isinstance(image, Image.Image):
                        images.append(image)
    return images
