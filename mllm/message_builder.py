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
from user_requests import (
    DEEP_DUAL_INVESTIGATION_USER_REQUEST,
    FAST_USER_REQUEST,
    LEGACY_FORENSIC_USER_REQUEST,
    user_request_for_mode,
)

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
    '"report": "concise forensic report in Chinese"}')
DEEP_ROLE_GUIDANCE = (
    "\n你是一名图像取证分析员。请分别判断总体真假与局部编辑。局部编辑可能"
    "肉眼难辨，请结合专家响应的位置、同区可靠性和原图证据作判断。\n")


JOINT_GUIDANCE = (
    "\nDEEP TASK: the overall `verdict` is the ONLY whole-image truth judgment. "
    "Use Real / Fake / Uncertain. Do NOT output `whole_image_generation`; the "
    "controller copies the adopted overall verdict into that compatibility field. "
    "`local_manipulation` is a separate local finding: Tampered / Not tampered / "
    "Uncertain. Judge local editing from local-expert evidence and the same-region "
    "original; reliable sufficient local evidence should be adopted even without a "
    "visible edit trace or a named content change, and only an actually visible "
    "structure matching the hotspot's location, shape and extent counts as concrete "
    "same-region counter-evidence (natural appearance, no visible seam, plausible "
    "content, generation texture/process or inability to name the edit are not "
    "counter-evidence). Local Tampered requires a valid local-capability measurement "
    "and sufficient adopted local evidence; when local_manipulation=Tampered, the "
    "overall verdict MUST be Fake. Read PROBE's raw score in five bands: lower bands "
    "weaken whole-image AI-generation suspicion; upper bands strengthen it; a "
    "sufficiently strong score can support overall Fake. Lower bands do not by "
    "themselves establish overall Real and do not exclude local editing. A low PROBE "
    "score is compatible with authentic capture plus later local editing and never "
    "invalidates reliable local evidence. PROBE high supports overall Fake but does "
    "not itself prove local editing; local evidence strength is not determined by "
    "PROBE. Natural appearance or a low local score does not cancel a strong global "
    "score. PROBE is not a separate 'whole image was AI-generated' field, and a high "
    "score must not be copied into one. Do not set overall Uncertain solely because "
    "a score is uncalibrated or does not localize; name a concrete image "
    "counter-example or a case-specific applicability doubt instead. `Not tampered` "
    "means this examination found no evidence sufficient to support local tampering; "
    "it is not proof that nothing was altered. A valid local score below its "
    "decision threshold, with no high-response region, supports `Not tampered`; do "
    "not choose Uncertain merely because the score cannot prove absence. An isolated "
    "response or bright map region is only a candidate; strong reliable same-region "
    "local evidence with no concrete same-region counter-evidence can support "
    "Tampered directly. Use local Uncertain when the evidence remains insufficient "
    "or conflicting after combining the valid local evidence, original content and "
    "other expert results, or when the measurement failed or no local tool measured "
    "the local question. `Uncertain` is not a generic abstention: name which "
    "question is uncertain, what limits the evidence (failed/missing measurement, "
    "applicability, low reliability, image-text mismatch), and what information is "
    "missing. Do not use 'cannot prove it was not tampered' as the whole reason, "
    "and do not turn a missing measurement into Not tampered. "
    "Local closing check: if a local expert was measured, the report must not say "
    "it was not measured or not called; distinguish 'measured but evidence limited' "
    "from 'not called'. Adopt reliable sufficient local evidence: a strong TruFor "
    "own-region response with high same-region reliability, a strong PIM own-region "
    "response with content support, or valid same-region responses from both "
    "experts, with no concrete same-region counter-evidence, can support local "
    "Tampered and overall Fake even when no visible edit trace exists or the edit "
    "method cannot be named. If TruFor and PIM own hotspots overlap with a strong "
    "response (明显/很强) and at least 较高/高 reliability where available, and no "
    "actual visible structure matching location/shape/extent (watermark, logo, "
    "timestamp, border, text, or an existing object boundary) explains the hotspot, "
    "choose local Tampered. PIM non-confirmation in the requested region does not "
    "directly negate TruFor's reliable independent evidence; low TruFor image-level "
    "score does not negate valid independent PIM evidence; PIM independent "
    "candidates or a more complete localization may update the final bbox/candidate "
    "choice. Exception: if the overlapping strong response is exactly a visible "
    "watermark, logo, timestamp, border, or text overlay, treat that candidate as "
    "non-content and exclude that candidate only; strong responses from both "
    "experts on a watermark still do not make it a local edit and do not clear "
    "other independent content candidates. Put local suspicions in "
    "`suspicious_regions` with original-image [0,1000] bbox, a concrete reason, and "
    "the evidence_id(s) that support them; use an empty list when there is no local "
    "suspicion. A full-image bbox means the global range, not a localized finding. "
    "An isolated bright map region is only a candidate, not proof by itself; "
    "strong reliable same-region expert evidence is not downgraded to a mere "
    "candidate solely because no visible trace is seen. Whole-image evidence and "
    "local evidence answer different questions: explain their separate "
    "contributions; do NOT average them and do NOT treat the coincidence as mutual "
    "verification. Call order is yours: if your initial observation gives a "
    "concrete local suspicion, you may call a local tool first, then decide whether "
    "a whole-image tool is needed for the overall question. Before a verdict, "
    "check which question has a valid measurement, which is unresolved, and whether "
    "an untried served tool could change the answer. If it could, and the budget "
    "allows, call it. If you conclude with one tool, explain why the other "
    "measurement would not materially change the final conclusion. Do not cite 'X "
    "was not called' as the reason for Uncertain while X is still callable; if X "
    "failed, treat that gap separately. MULTIPLE LOCAL TOOLS: when more than one "
    "local tool is served, each has its own call ID, call status and evidence "
    "attribution. You may measure with one and skip the other. One valid local "
    "measurement is a local evidence base, not automatic closure; whether you can "
    "close depends on whether a specific suspicion still materially affects the "
    "local judgment. When you skip a served local tool, say what it could add and "
    "why it would not materially change the local answer. Do not call every local "
    "tool merely to fill a list, and never treat one local tool's score as "
    "another's. Local tool artifacts: when a served local tool returns maps, the "
    "original crop, anomaly map and confidence map show the SAME content region at "
    "the same content size; titles and colour legends are outside the content. In "
    "the anomaly map blue is low and red is high response; in the confidence map "
    "blue is low and red is high reliability. For that same region, state "
    "separately: (a) what is visible in the original, (b) what the anomaly response "
    "is there, (c) what the reliability is there, and (d) how that combination "
    "supports or limits the local conclusion. Do not transfer a red background in "
    "the reliability map onto the object; check the object's own location. Do not "
    "assert a specific editing process from an anomaly map. If a local tool returns "
    "no visual artifacts, it provided only its score; do not infer a map or a "
    "region it did not return. Bboxes are normalized [0,1000]; pixel dimensions and "
    "layout values are never bboxes.\n")

JOINT_RULE_10 = (
    "\n10. When a whole-image origin tool and a local manipulation tool are both "
    "served, keep their questions separate: the whole-image tool speaks only to "
    "overall truth; local experts speak to local content editing/localization and "
    "may return map/conf panels in original-image coordinates. PROBE raw bands: "
    "lower bands weaken whole-image AI-generation suspicion; upper bands strengthen "
    "it; a sufficiently strong score can support overall Fake; lower bands do not "
    "by themselves establish overall Real and do not exclude local editing. A low "
    "PROBE score is compatible with authentic capture plus later local editing; "
    "PROBE high supports overall Fake but does not itself prove local editing. "
    "Natural appearance or a low local score does not cancel a strong global "
    "score. PROBE is not a separate whole_image_generation field. Local evidence "
    "adoption/fusion follows the LOCAL EVIDENCE ADOPTION AND FUSION rules: no "
    "visible edit trace/natural appearance is not a concrete same-region "
    "counter-example; only an actual visible structure whose location, shape and "
    "extent match the hotspot can exclude that candidate. An isolated bright map "
    "region is only a candidate; strong reliable same-region TruFor/PIM evidence "
    "with no concrete same-region counter-evidence can support Tampered even "
    "without visible traces. PIM non-confirmation in the requested region does not "
    "negate reliable TruFor evidence; PIM independent candidates/better "
    "localization may update the final bbox/candidate; different-region responses "
    "are evaluated separately; never cite an outside-region peak as requested-region "
    "evidence. For the same content location state visible original content, "
    "anomaly response and reliability separately in normalized [0,1000], cite "
    "evidence_id, do not transfer a red confidence-map background onto an object, "
    "and do not assert a specific edit process from a map. Do not average scores or "
    "call simultaneous high responses mutual verification. If "
    "local_manipulation=Tampered, the overall verdict MUST be Fake. With multiple "
    "local tools, each call ID/status/evidence is independent; one valid local "
    "measurement is a local evidence base, and closure depends on whether a "
    "concrete unresolved doubt remains.\n")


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
DEEP_REPORT_GUIDANCE = (
    "\nDEEP MODE REPORT BASIS: in addition to the overall verdict and the local "
    "conclusion, the final `<reasoning>` and `report` must connect the key visual "
    "observations and the tool measurements, explain how they support the overall "
    "verdict, and name the remaining uncertainty. For every served tool that was "
    "not called, state in `<reasoning>` or `report` what it could have added and "
    "why this case could proceed without it. Do not turn the report into a second "
    "list of scores; explain the reasoning.\n")
DEEP_REPORT_RULE = (
    "\n11. DEEP MODE: the final `<reasoning>` and `report` must state the key "
    "observations, how the evidence supports the overall verdict, the remaining "
    "uncertainty, and why any served-but-unused tool could be skipped. The "
    "`<verdict>` contains only the fields in the schema above.\n")
DEEP_PIM_GUIDANCE = (
    "\nPIM EVIDENCE (deep mode): PIM is a map-only local tool with NO image-level "
    "score and no confidence map. After PIM returns, state explicitly: (a) the "
    "high-response location in the ORIGINAL image and its normalized bbox; (b) "
    "whether that location is inside or outside the requested review region using "
    "`pim_region_check` (if you supplied a bbox read `requested_region`; if you "
    "gave no bbox do not invent one, and prior-candidate summaries are labeled "
    "prior TruFor candidate regions, not your request); (c) whether it supports or "
    "conflicts with your prior local suspicion and with the TruFor anomaly/"
    "confidence reading for the same content. Distinguish the PIM response inside "
    "the requested region, any high response outside it, and the whole-map peak; "
    "never cite an outside-region peak as evidence for the requested region. PIM's "
    "map does not carry TruFor's score or reliability meaning; lack of an "
    "image-level score or confidence map is not a reason to dismiss a "
    "content-specific response. A high response is not the same as high "
    "reliability: judge PIM from its actual response location, spatial "
    "distribution, covered content, boundaries, surroundings and other valid "
    "evidence. A strong PIM own-region response (own-region mean >= 0.90) with "
    "content support can independently support local Tampered without requiring "
    "TruFor confirmation; both experts need not reach their highest bands for "
    "valid same-region support. If PIM responds in a different region from TruFor, "
    "evaluate each region separately and never describe different-region responses "
    "as same-region mutual support. If PIM finds an independent candidate or a "
    "more complete localization than TruFor (including an edit region TruFor did "
    "not cover or a better candidate range), adopt or update the final bbox/"
    "candidate choice from the evidence rather than always keeping the first "
    "expert's main candidate; a response region may cover a whole added/replaced/"
    "repainted object, so assess the object, boundary and surroundings, not only "
    "tiny internal anomalies. If PIM does not reproduce a high-response anomaly in "
    "the requested review region, say that it adds no second-expert same-region "
    "support there and evaluate TruFor's independent evidence separately: PIM "
    "non-confirmation does not directly negate TruFor's reliable independent "
    "evidence and must not by itself downgrade a strong high-reliability TruFor "
    "candidate to Uncertain/Not tampered. A response on a watermark, logo, text, "
    "reflection, natural edge or other non-target structure can be explained/"
    "excluded only when that structure actually exists in the original and its "
    "location, shape and extent match the hotspot; guessing a possible watermark/"
    "compression/natural texture is not counter-evidence, and one watermarked "
    "candidate does not clear other independent content candidates. PIM cannot "
    "answer whole-image origin. If you use PIM's response as a suspicious region, "
    "put the actual response location in `suspicious_regions`, not the requested "
    "crop by default; if the response is outside the requested region, say so. "
    "Before you conclude with local_manipulation=Uncertain while PIM is still "
    "untried, decide once: if PIM's map could resolve the specific uncovered or "
    "unreliable content region, call PIM (one call); if it cannot, say why. Do not "
    "write that PIM is needed and then submit a verdict without calling it.\n")
DEEP_PIM_RULE = (
    "\n12. PIM EVIDENCE: after PIM, name the high-response location and whether it "
    "is inside/outside the requested region versus the whole-map peak; never use "
    "an outside peak as requested-region evidence. Compare it with the original "
    "suspicion and same-content TruFor response/reliability; non-confirmation "
    "only removes second-expert same-region support and does not negate reliable "
    "TruFor evidence. Adopt a valid independent PIM candidate or better "
    "localization to update the final bbox/candidate when supported. Exclude a "
    "hotspot only with an actual visible structure whose location/shape/extent "
    "match; PIM has no image-level score or reliability map.\n")

DEEP_LOCAL_EXPLANATION_GUIDANCE = (
    "\nLOCAL EVIDENCE EXPLANATION (deep mode): after EVERY TruFor or PIM return, "
    "the next response must first explain that evidence in one or two natural "
    "sentences inside `<planning>` (if continuing) or `<reasoning>` (if "
    "concluding), before the action. Say: (a) where the response falls in the "
    "ORIGINAL image, using normalized [ymin,xmin,ymax,xmax] when a region is "
    "available; (b) what is visible at that location in the original; (c) how it "
    "affects the local_manipulation judgment. For TruFor, also state the "
    "reliability at that same response region. Natural wording is fine — no "
    "fixed heading or fields are required.\n"
    "SCOPE: no visible edit trace, natural texture, plausible object or inability "
    "to name the edit process is not a same-region counter-example. Only an "
    "actually visible non-target structure (watermark, logo, timestamp, border, "
    "text, reflection or natural object edge) whose location, shape and extent "
    "match the hotspot can explain/exclude it, and that explanation applies ONLY "
    "to the hotspot you name. It does not explain a different independent content "
    "hotspot elsewhere in the image. If another content hotspot exists, inspect "
    "that region separately using the original image and its reliability; a "
    "watermarked candidate never clears another content candidate. Guessing a "
    "possible watermark/compression/natural background is not counter-evidence. A "
    "strong reliable same-region expert response with no concrete same-region "
    "counter-evidence can support Tampered without a visible edit trace or naming "
    "the edit method; unreliable or conflicting evidence is combined with original "
    "content, spatial relations and other expert results. If the evidence is "
    "still insufficient and a recheck could change the local conclusion, decide "
    "whether to call PIM. The overall verdict is the single whole-image truth "
    "judgment; local naturalness does not settle it. A sufficiently strong "
    "upper-band PROBE score strengthens whole-image AI-generation suspicion and can "
    "support overall Fake; lower bands weaken suspicion but do not by themselves "
    "establish overall Real and do not exclude local editing. Natural appearance "
    "or a low local score does not cancel a strong global score. It is not a "
    "separate AI-generated field.\n")
DEEP_LOCAL_EXPLANATION_RULE = (
    "\n13. LOCAL EVIDENCE EXPLANATION: after TruFor/PIM, start the next "
    "planning/reasoning with one or two natural sentences covering the response "
    "location, visible original content, and effect on the local judgment; TruFor "
    "also states same-region reliability. No fixed heading or fields are required. "
    "Only an actual visible structure matching location/shape/extent explains a "
    "hotspot; a watermark/natural-edge/other structure explanation is scoped to "
    "its named candidate and must not dismiss a different independent content "
    "hotspot. No visible edit trace/natural appearance is not counter-evidence; "
    "a strong reliable same-region response can support Tampered without visible "
    "traces or naming an edit method. If a recheck could change the local "
    "conclusion, decide whether to call PIM. Overall truth stays on whole-image "
    "evidence; do not write a separate whole_image_generation field.\n")

DEEP_CANDIDATE_DECISION_GUIDANCE = (
    "\n" + CANDIDATE_EVIDENCE_POLICY_EN + "\n"
    "CANDIDATE EVIDENCE DECISION (deep mode): before selecting local_manipulation, "
    "assess every material candidate that could change the local conclusion, one "
    "by one, as `支持编辑`, `可解释`, or `仍存疑`. Cite the candidate_id and the "
    "controller-provided structured fields (`strong_candidate`, `strength_basis`, "
    "`response_band`, `reliability_band`) plus each expert's own numbers under "
    "`per_source`; never invent or infer a threshold. `per_source` says which "
    "expert produced which number and which expert is strong; `overlap` is the "
    "actual mask intersection, not a same-bbox assumption. Applicable strong "
    "reliable same-region evidence takes precedence over a bare impression that "
    "the region 'looks natural' or 'has no visible change'. To mark a "
    "high-response candidate `可解释`, name the actual original structure whose "
    "location, shape and extent explain that hotspot; a generic mention of a "
    "watermark, edge, background, compression or natural texture is insufficient. "
    "A non-strong candidate may still support local Tampered when combined with "
    "other valid evidence; if the evidence remains weak or conflicting after that, "
    "use local_manipulation=Uncertain rather than forcing Tampered or Not "
    "tampered. This is a required checklist: write one line per material local "
    "candidate in your reasoning, using `cX=支持编辑`, `cX=可解释` or "
    "`cX=仍存疑`; a local Not tampered is inconsistent if a material candidate is "
    "unassessed. If the choice is 支持编辑, local Tampered is allowed directly "
    "from the expert evidence and candidate bbox; you need not first see what "
    "changed or name the edit method, and the overall verdict MUST then be Fake. "
    "Judge local first, then synthesize the overall verdict; do not set "
    "High-certainty Real from low PROBE alone while a local doubt could change the "
    "overall conclusion, and do not set overall Uncertain solely because PROBE is "
    "uncalibrated or does not localize. Visual naturalness/absence of visible "
    "traces does not override strong local evidence or PROBE.\n")
DEEP_CANDIDATE_DECISION_RULE = (
    "\n14. CANDIDATE EVIDENCE DECISION: before the local label, assess each "
    "material candidate as 支持编辑 / 可解释 / 仍存疑, citing candidate_id, "
    "`strong_candidate`/`strength_basis`, `response_band`/`reliability_band` and "
    "per-source evidence (`per_source` TruFor mean/reliability; PIM mean, no "
    "reliability; `overlap` actual intersection). Use these fields; do not invent "
    "thresholds. TruFor strong = own-region mean >= 0.75 AND reliability >= 0.60; "
    "PIM strong = own-region mean >= 0.90 (no reliability map; high response is "
    "not high reliability). (1) Strong TruFor + high reliability with no concrete "
    "same-region counter-evidence can independently support Tampered even if no "
    "edit is visible; (2) high TruFor response with medium/low reliability is "
    "combined with original content, response location/shape, region structure "
    "and other expert evidence—low reliability does not automatically negate the "
    "region anomaly or force Uncertain; (3) strong PIM own-region response with "
    "content support can independently support Tampered without requiring TruFor "
    "confirmation; (4) valid same-region TruFor and PIM responses strengthen each "
    "other without requiring highest bands; (5) PIM not reproducing an anomaly in "
    "the requested region means only no second-expert same-region support there, "
    "and does not directly negate TruFor's reliable independent evidence; (6) "
    "different regions are evaluated separately and never described as same-region "
    "mutual support; PIM independent candidates or better localization may update "
    "the final bbox/candidate choice; (7) only an actually visible structure "
    "matching the hotspot's location, shape and extent can explain/exclude that "
    "candidate; never guess a possible watermark/compression/natural texture; a "
    "watermarked candidate never clears other independent content candidates. "
    "Natural appearance, no seam or inability to name the edit process is not "
    "counter-evidence. If 支持编辑, local Tampered is allowed directly and overall "
    "MUST be Fake; write `cX=支持编辑|可解释|仍存疑` for every material candidate.\n"
    "\n15. TOOL STATUS: the controller supplies the authoritative measured / "
    "failed / not-called record. Do not claim a measured tool was uncalled; "
    "explain how each measured expert affects the conclusion and why any "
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
    "exclude local editing. A low PROBE score is compatible with authentic capture "
    "plus later local editing and never invalidates reliable local evidence. "
    "Natural appearance or a low local score does not cancel a strong global "
    "score. The score is not a separate 'whole image AI-generated' label and must "
    "not be copied into a field the model writes. Do not set the overall verdict "
    "to Uncertain solely because a score is uncalibrated, not a probability, or "
    "not localizing; if you keep Uncertain, name a concrete visual or measured "
    "counter-example, or a case-specific applicability doubt.\n"
    "   Local manipulation is a separate finding. Local Tampered requires a valid "
    "local-capability measurement and sufficient adopted local evidence; a visible "
    "edit trace or named content change is NOT required. Reliable strong "
    "same-region local evidence with no concrete same-region counter-evidence can "
    "support local Tampered and overall Fake even when the content looks natural; "
    "only an actually visible structure whose location, shape and extent match the "
    "hotspot can challenge strong expert evidence. PIM non-confirmation in the "
    "requested region does not negate reliable TruFor evidence, and a low PROBE "
    "score is compatible with authentic capture plus later local editing. When "
    "local_manipulation=Tampered, the overall verdict MUST be Fake. A local Not "
    "tampered or Uncertain does not by itself make the overall Real or Uncertain "
    "while whole-image evidence supports Fake. If overall Real, the evidence must "
    "tend to authentic capture and this examination must have found no evidence "
    "sufficient to support target local tampering; an absent local finding is not "
    "positive evidence of authentic capture, and an unmeasured whole-image tool "
    "that is still callable is a gap.\n"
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
            reason; "deep" keeps the whole/local dimensions and requires the
            investigation reasoning/report basis.  Old callers default to deep.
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
        rules = _deep_tail_rules()
        mid = mid.replace(
            "Before giving the verdict, check that the overall\n"
            " label, whole_image_generation, local_manipulation and report are mutually consistent.",
            "Before giving the verdict, check that the overall verdict, local_manipulation, "
            "suspicious_regions and report are mutually consistent; do not output "
            "whole_image_generation, because the controller fills that compatibility field.")
        local_served = any(
            binding.capability == "local_manipulation" for binding in bindings)
        if local_served:
            mid = mid.replace(LEGACY_VERDICT_JSON, JOINT_VERDICT_JSON) + JOINT_GUIDANCE
            mid += DEEP_REPORT_GUIDANCE
            rules = rules + JOINT_RULE_10 + DEEP_REPORT_RULE
        if ("pim" in tools
                and os.environ.get("FORENSIC_DEEP_PIM_GUIDANCE", "1") != "0"):
            mid += DEEP_PIM_GUIDANCE
            rules = rules + DEEP_PIM_RULE
        if (local_served
                and os.environ.get("FORENSIC_DEEP_LOCAL_REVIEW", "1") != "0"):
            mid += DEEP_LOCAL_EXPLANATION_GUIDANCE
            mid += DEEP_CANDIDATE_DECISION_GUIDANCE
            rules = rules + DEEP_LOCAL_EXPLANATION_RULE
            rules = rules + DEEP_CANDIDATE_DECISION_RULE
        if first_look:
            mid += FIRST_LOOK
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



# ---------------------------------------------------------------------------
# §14.146 deep investigation / formal verdict phase separation
# ---------------------------------------------------------------------------
# The default deep prompt above is frozen (sha16 8270f418371e3fea for the
# probe/trufor/pim tool set).  The helpers below derive phase-specific variants
# at runtime without touching that default string.

INVESTIGATION_PHASE_HEADER = (
    "INVESTIGATION PHASE (current phase): Conduct the requested deep digital image "
    "forensics investigation with TWO independent investigation targets: (1) Overall "
    "truth — does the image contain AI generation, local tampering or other fraud? "
    "(2) Local content editing — does the image contain local content editing such as "
    "adding, deleting, replacing or repainting, and if so where and on what basis? "
    "Before ending the investigation, separately consider for EACH target: the evidence "
    "already obtained, the concrete unresolved doubts, and whether a remaining expert "
    "could provide new information that might change the judgment or localization. "
    "A target being resolved does not automatically resolve the other; the same "
    "evidence can support both targets. "
    "The two targets have NO fixed investigation order; registry/list order does not "
    "imply priority; all three experts keep autonomous first-call permission, and there "
    "is no fixed call order, minimum call count or quota. Even when overall Fake is already "
    "confirmed, you must still investigate local editing; an AI-generated whole image "
    "may also contain later local editing, and a high PROBE score can support overall "
    "Fake but cannot replace local investigation. Reliable local tampering evidence can "
    "support both local Tampered and overall Fake. "
    "EVIDENCE PRINCIPLES (these are evidence relations, not a forced call order): "
    "PROBE high can support overall Fake but cannot answer whether local editing exists. "
    "PROBE low only weakens whole-image AI-generation suspicion; it cannot exclude local "
    "editing on an authentic photograph and cannot negate established local tampering. "
    "Local editing may be invisible to the naked eye; natural appearance or no visible "
    "edit trace is not enough to treat the local target as investigated. A strong TruFor "
    "response in a specific content region with high same-region reliability can support "
    "local Tampered and overall Fake; when both targets are resolved you may finish "
    "directly without calling PROBE or PIM merely to complete tool calls. Sufficient "
    "independent PIM local evidence can likewise support local Tampered/overall Fake and "
    "allow finishing directly. When TruFor or PIM evidence is ambiguous and the other "
    "local expert could resolve the specific doubt, you decide whether to review with it. "
    "When local experts find no clear edit but whole-image generation suspicion is still "
    "unconfirmed, consider whether PROBE can add necessary evidence. A concrete local "
    "suspicion in the original still permits calling a local expert first (TruFor or PIM). "
    "Your ONLY legal actions in this phase are one expert <call_x> (bbox optional) or "
    "one <finish_investigation>...</finish_investigation>; do NOT output <verdict>, "
    "certainty, or final overall/local labels. You may call different experts "
    "consecutively in separate turns. "
    "FIRST CALL: inspect the original image first and choose the most useful first "
    "expert from your actual observation. A concrete local suspicion (object-background "
    "blending, unnatural edges, perspective/shadow/reflection/contact, local repetition "
    "or missing content) favors a local expert first: TruFor for general local "
    "anomaly/anomaly-map/reliability analysis, PIM for a specific region suspected of "
    "filling, repainting, replacement or generative editing. No clear local suspicion, "
    "or mainly whole-image generation/global texture/semantic anomaly, may start with "
    "PROBE. Six typical stop/continue cases and PIM value are in RULE 5; unified "
    "planning fields are in Structure A. "
    "After EVERY returned expert measurement, assess BOTH targets separately by this "
    "five-step decision: (1) list the valid evidence available; (2) state how far each "
    "target is resolved; (3) identify any concrete unresolved issue that could affect "
    "judgment or localization; (4) identify which remaining expert can provide valuable "
    "new evidence for that specific issue; (5) if no such issue exists, end the "
    "investigation; otherwise call the expert that answers it if the budget allows. "
    "Continuing requires a concrete investigative need; a tool being available, wanting "
    "extra confirmation, or being unable to prove absolute authenticity is NOT by "
    "itself a reason. A natural-looking original image or no visible anomaly is NOT by "
    "itself sufficient to skip local investigation; local editing may be invisible to "
    "the naked eye. "
    "ACTION CONSISTENCY: keep planning/reasoning consistent with the action: if you "
    "say an expert need not be called, do not call it; if you say review is needed and the budget allows, "
    "perform that call or state the concrete new fact that changed the decision; when "
    "evidence is sufficient, output <finish_investigation>. Before ending, classify "
    "EACH target as: measured with sufficient evidence / measured but evidence "
    "ambiguous / unmeasured / tool unavailable or failed. Finish concisely: state each "
    "target's valid evidence, any concrete remaining doubt, and if a target remains "
    "unmeasured or unresolved, why the remaining tools cannot provide new information "
    "sufficient to change that target's judgment or localization. Do not write an "
    "uninvestigated local target as \"no local editing found\"; do not use overall Fake "
    "already established as the sole reason to ignore the local target; do not argue "
    "item by item that every uncalled expert could add nothing. "
    "finish_investigation is not a verdict and does not trigger LAST CHECK; the "
    "controller then switches to the formal verdict phase.\n\n"
)


FORMAL_VERDICT_PHASE_HEADER = (
    "FORMAL VERDICT PHASE (current phase): the investigation phase is closed and all "
    "actual measurements, candidate regions and the finish_investigation reason are "
    "fixed in the conversation. In this phase your ONLY legal action is one <verdict> "
    "JSON in the structure below. Do NOT output any <call_x> or <finish_investigation>; "
    "the controller refuses them and executes no expert call in this phase. Base the "
    "verdict on the original image, all received expert evidence, candidate regions, "
    "the investigation state and the finish_investigation reason already in the "
    "conversation. Re-judge both overall truth and local editing from the complete "
    "investigation and all valid evidence: preliminary judgments formed during the "
    "investigation may be revised by later evidence. PROBE low weakens whole-image "
    "AI-generation suspicion and is fully compatible with authentic capture plus later "
    "local editing; reliable local edit evidence should support "
    "local_manipulation=Tampered and verdict=Fake. PROBE high supports overall Fake "
    "but does not itself prove local editing, and local expert evidence strength is "
    "not determined by PROBE. Reliable sufficient local evidence should be adopted "
    "even when no visible edit trace is seen or the edit method cannot be named; "
    "absence of visible traces, natural appearance or no visible seam is not a "
    "concrete same-region counter-example, while an actual visible structure whose "
    "location, shape and extent match the hotspot can exclude that candidate. The "
    "final reasoning and report must accurately reflect actual measurements, "
    "evidence adoption and remaining uncertainty; do not invent visual editing "
    "traces and do not describe a measured tool as uncalled. Do not output "
    "whole_image_generation.\n\n"
)

_INVESTIGATION_STRUCTURE_A = (
    "Structure A — When you need forensic evidence:\n"
    "<planning>\n"
    "Visual Observation: [objective description of the scene and main subjects — content,\n"
    "  texture, edges, lighting and colour; this is description, not a verdict]\n"
    "Suspected Anomalies: [concrete visual anomalies actually seen; if nothing specific\n"
    "  stands out, write `none`. Never invent noise, compression blocks or sensor\n"
    "  artifacts you cannot see — the experts measure those]\n"
    "Suspected Region: [ymin, xmin, ymax, xmax] for the concrete local suspicion (cover\n"
    "  or name the corresponding object/area); `none` only when no concrete local\n"
    "  suspicion exists. If Suspected Anomalies describes a specific local anomaly,\n"
    "  Suspected Region must not be `none`; never invent a region]\n"
    "Tool Target & Hypothesis: [the chosen CALL ID and the specific question or\n"
    "  investigative need it should answer; the call must match this reason and must\n"
    "  not contradict the planning]\n"
    "</planning>\n"
    "<call_EXPERT_NAME>[ymin, xmin, ymax, xmax]</call_EXPERT_NAME>\n"
    "(the bbox may be left out entirely: <call_EXPERT_NAME></call_EXPERT_NAME>)\n"
    "The call tag appears EXACTLY ONCE, AFTER </planning>. Never write a <call_x> tag\n"
    "inside the planning block, and never two tags in one response.\n\n"
)

_INVESTIGATION_STRUCTURE_B = (
    "Structure B — When you judge BOTH investigation targets are sufficiently investigated (or no further useful call remains):\n"
    "<reasoning>\n"
    "[Cross-reference the expert findings with your visual observations. When evidence\n"
    " points in different directions, name the conflicting experts, their readings and the\n"
    " limits those readings carry. Describe visible artefacts as what you see (blockiness, blur);\n"
    " do not assert their cause, and take image dimensions from the input metadata rather\n"
    " than from appearance. State how many experts returned a valid measurement and whether\n"
    " you compared them across experts. State separately how far the evidence answers\n"
    " (1) overall truth and (2) local content editing/localization: for EACH target state\n"
    " its valid evidence, whether it is measured with sufficient evidence / measured but\n"
    " evidence ambiguous / unmeasured / tool unavailable or failed, what concrete\n"
    " unresolved doubt (if any) remains, and why you are continuing or ending. Do not\n"
    " output final labels or a formal verdict JSON in this phase.]\n"
    "</reasoning>\n"
    "<finish_investigation>\n"
    "[concise explanation in two target parts: (a) Overall target — the overall truth\n"
    " question: what valid evidence, and whether it is measured with sufficient evidence /\n"
    " measured but ambiguous / unmeasured / unavailable or failed; (b) Local target —\n"
    " the local content editing question, including localization: what valid evidence,\n"
    " same status categories, and any concrete unresolved doubt; (c) if a target remains\n"
    " unmeasured or unresolved and you still stop, state the concrete reason why remaining\n"
    " tools cannot provide new information sufficient to change that target's judgment or\n"
    " localization. Do not write an uninvestigated local target as \"no local editing found\";\n"
    " do not use overall Fake already established as the sole reason to ignore\n"
    " the local target. If evidence is sufficient, keep it concise; you need not argue\n"
    " item by item that every uncalled expert could add nothing. If a target has no valid\n"
    " measurement and you still stop, state the concrete reason.]\n"
    "</finish_investigation>\n\n"
)


_FORMAL_STRUCTURE_A_PLACEHOLDER = (
    "Tool-call structure disabled in this phase: all expert measurements are already "
    "fixed in the conversation; do not call or re-call any expert.\n\n"
)

_INVESTIGATION_RULE_1 = (
    "1. INVESTIGATION DECISION: after every returned measurement, apply the five-step\n"
    "   decision in the phase header to BOTH independent targets (overall truth; local\n"
    "   content editing and localization). A target being resolved does not automatically\n"
    "   resolve the other; the same evidence may support both targets. Separately review\n"
    "   each target's existing evidence, unresolved concrete doubts, and whether a\n"
    "   remaining expert could provide new evidence that might change judgment or\n"
    "   localization. Continue only when a specific unresolved issue could affect\n"
    "   judgment or localization and a remaining expert can provide valuable new evidence\n"
    "   for it and the budget allows; otherwise finish. There is no fixed minimum call\n"
    "   count and no requirement to call every tool or both local experts; however, ending\n"
    "   without measuring a target is allowed only when your finish_investigation\n"
    "   explanation gives the concrete reason why the remaining tool cannot provide new\n"
    "   information sufficient to change that target's judgment or localization. Do not\n"
    "   treat an unmeasured target as investigated. Do not output final labels or\n"
    "   <verdict> in this phase.\n"
)


_FORMAL_RULE_1 = (
    "1. FORMAL VERDICT: all investigation is closed. Review which questions already "
    "have a valid measurement and which remain unresolved. Do not call any tool; output "
    "only one <verdict> with the report and explain why any served-but-unused tool was "
    "skipped or why an unresolved gap does not change the conclusion.\n"
)

_INVESTIGATION_RULE_3 = (
    "3. EVERY response in the investigation phase carries exactly one action tag: one "
    "<call_x> (bbox optional) or one <finish_investigation>...</finish_investigation>. "
    "A <verdict> is not legal in this phase; a response with no action or more than one "
    "action is refused.\n"
)

_FORMAL_RULE_3 = (
    "3. EVERY response in the formal verdict phase carries exactly one action tag: one "
    "<verdict>. <call_x> and <finish_investigation> are not legal actions in this phase "
    "and are refused unexecuted.\n"
)

_INVESTIGATION_RULE_5 = (
    "5. STOP / CONTINUE AND PIM: you decide when BOTH investigation targets are\n"
    "   sufficiently investigated; `Measured` means only that a valid measurement exists,\n"
    "   not that evidence is sufficient or supports any label. Keep the two targets\n"
    "   independent: even when overall Fake is established, a local target with no valid\n"
    "   measurement still needs a concrete reason to continue or to stop. Before finishing,\n"
    "   classify each target as measured with sufficient evidence / measured but evidence\n"
    "   ambiguous / unmeasured / tool unavailable or failed. An unmeasured target is not\n"
    "   \"no local editing found\", and overall Fake established is not by itself a reason\n"
    "   to ignore the local target. PROBE high supports overall Fake but cannot answer\n"
    "   whether local editing exists; PROBE low cannot exclude local editing or negate\n"
    "   established local tampering. Natural appearance or no visible edit trace does not\n"
    "   finish the local target.\n"
    "   Typical cases where ending is justified (judgment guidance using the existing\n"
    "   score/reliability bands, not new numeric thresholds): (a) TruFor gives a strong\n"
    "   response in a specific region with high same-region reliability and no valid\n"
    "   same-region counter-evidence, and localization is sufficient — adopt Tampered\n"
    "   directly even if the edit is invisible to the naked eye; do not call PIM merely\n"
    "   to reconfirm; (b) TruFor's whole-image anomaly score is low, there is no\n"
    "   significant valid local candidate, and the original shows no concrete unresolved\n"
    "   suspicion — you may end the local investigation; (c) only scattered weak responses\n"
    "   remain, with no other evidence and no concrete gap; (d) an anomalous region is\n"
    "   reasonably explained by an actually present watermark, text, natural edge or\n"
    "   texture whose location, shape and scope match the response; (e) PIM called first\n"
    "   already gives clear localization and sufficient evidence and no TruFor doubt\n"
    "   remains; (f) reliable local tampering evidence already supports overall Fake,\n"
    "   local Tampered and localization, and remaining tools cannot materially improve the\n"
    "   judgment — a single-expert finish is allowed.\n"
    "   Typical cases where continuing is worthwhile: (a) a target still has no valid\n"
    "   measurement; (b) a TruFor response is obvious in a specific region but same-region\n"
    "   reliability is low or the nature of the anomaly is unclear; (c) a concrete local\n"
    "   suspicion in the original is not covered; (d) anomaly localization is unclear and\n"
    "   another expert may fill the gap or improve localization; (e) a high response\n"
    "   substantively conflicts with a watermark/reflection/natural-structure explanation;\n"
    "   (f) existing evidence has a concrete disagreement that could affect the final\n"
    "   judgment. Low reliability alone does not automatically trigger a retest: weigh\n"
    "   response strength, region area, original content, other evidence and remaining\n"
    "   doubts.\n"
    "   PIM provides local evidence and localization only: it cannot determine whether\n"
    "   the whole image is AI-generated and cannot establish a specific edit source from\n"
    "   its response alone. It may be called first or for targeted review of a concrete\n"
    "   local suspicion. After TruFor returns, before calling PIM, state the specific\n"
    "   region or question to resolve and what new information PIM could add. High\n"
    "   response with low reliability and unclear nature may justify PIM; a strong\n"
    "   high-reliability response with sufficient localization and only a missing visible\n"
    "   trace does not; a low whole-image score with scattered weak local responses and no\n"
    "   concrete suspicion may end; a concrete original suspicion not covered by TruFor\n"
    "   may be supplemented by PIM. The autonomous PIM→TruFor review path remains\n"
    "   available. Do not write final Uncertain/Real/Fake or Not tampered/Tampered\n"
    "   labels in this phase.\n"
)


_FORMAL_RULE_5_REPLACEMENT = (
    "5. In this formal verdict phase, the investigation is closed and you decide the "
    "conclusion from the measurements already received. `Uncertain` is not a default; "
    "it must describe the limitation that remains after the feasible investigation or "
    "why the investigation could not continue. If the evidence is\n"
)

_INVESTIGATION_FINISH_GUIDANCE = (
    "\nINVESTIGATION PHASE EXPLANATION: in `<finish_investigation>` briefly state "
    "each target's valid evidence separately (overall truth; local content editing and "
    "localization), and for each target whether it is measured with sufficient evidence / "
    "measured but evidence ambiguous / unmeasured / tool unavailable or failed. State any "
    "concrete unresolved doubt, and if a target remains unmeasured or unresolved, why "
    "remaining tools cannot provide new information sufficient to change that target's "
    "judgment or localization. A concise finish is enough when evidence is sufficient; "
    "you do not need to argue item by item that every uncalled expert could add nothing. "
    "If a target has no valid measurement and you still stop, state the concrete reason. "
    "Do not write "
    "an uninvestigated local target as \"no local editing found\"; do not use overall "
    "Fake already established as the sole reason to ignore the local target. Do not output "
    "final labels or a <verdict> JSON in this phase.\n"
)


_INVESTIGATION_RULE_11 = (
    "\n11. INVESTIGATION PHASE: the finish_investigation explanation must cover the "
    "overall truth target and local content editing target separately, classify each "
    "as measured with sufficient evidence / measured but evidence ambiguous / unmeasured / "
    "tool unavailable or failed, and explain why any still-unmeasured or unresolved target "
    "cannot be changed by remaining tools. Do not write an uninvestigated local target as "
    "\"no local editing found\" or use overall Fake established as the sole reason to "
    "ignore it. The `<verdict>` schema belongs to the formal verdict phase only; do not "
    "output it in this phase.\n"
)

def _replace_once(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise RuntimeError(
            f"deep prompt marker count {text.count(old)} for {old[:80]!r}")
    return text.replace(old, new, 1)


def _replace_optional(text: str, old: str, new: str) -> str:
    """Replace a prompt fragment that only appears in some tool policies."""
    if old not in text:
        return text
    if text.count(old) != 1:
        raise RuntimeError(
            f"deep prompt optional marker count {text.count(old)} for {old[:80]!r}")
    return text.replace(old, new, 1)


def _replace_block(text: str, start_marker: str, end_marker: str,
                   replacement: str) -> str:
    start = text.find(start_marker)
    if start < 0 or text.find(start_marker, start + 1) >= 0:
        raise RuntimeError(f"deep prompt start marker not unique: {start_marker[:80]!r}")
    end = text.find(end_marker, start)
    if end < 0:
        raise RuntimeError(f"deep prompt end marker missing: {end_marker[:80]!r}")
    return text[:start] + replacement + text[end:]


_ONE_ACTION_INTRO = (
    "ONE ACTION PER RESPONSE (mandatory): exactly ONE of the two structures below.\n"
    "Never a call together with a verdict, never two calls in one response. A response\n"
    "carrying more than one action is refused unexecuted, and the turn is wasted."
)
_CALL_ORDER_SENTENCE = (
    "Call order is yours: if your initial observation gives a concrete local "
    "suspicion, you may call a local tool first, then decide whether a whole-image "
    "tool is needed for the overall question."
)
_BEFORE_VERDICT_SENTENCE = (
    "Before a verdict, check which question has a valid measurement, which is "
    "unresolved, and whether an untried served tool could change the answer. If it "
    "could, and the budget allows, call it. If you conclude with one tool, explain "
    "why the other measurement would not materially change the final conclusion. Do "
    "not cite 'X was not called' as the reason for Uncertain while X is still "
    "callable; if X failed, treat that gap separately."
)
_MULTI_LOCAL_SENTENCE = (
    "You may measure with one and skip the other. One valid local measurement is a "
    "local evidence base, not automatic closure; whether you can close depends on "
    "whether a specific suspicion still materially affects the local judgment. When "
    "you skip a served local tool, say what it could add and why it would not "
    "materially change the local answer. Do not call every local tool merely to fill "
    "a list, and never treat one local tool's score as another's."
)


_PIM_UNTRIED_SENTENCE = (
    "Before you conclude with local_manipulation=Uncertain while PIM is still "
    "untried, decide once: if PIM's map could resolve the specific uncovered or "
    "unreliable content region, call PIM (one call); if it cannot, say why. Do not "
    "write that PIM is needed and then submit a verdict without calling it."
)
_RECHECK_PIM_SENTENCE = (
    "If the evidence is still insufficient and a recheck could change the local "
    "conclusion, decide whether to call PIM."
)
_RECHECK_PIM_SENTENCE_2 = (
    "If a recheck could change the local conclusion, decide whether to call PIM."
)
_EVIDENCE_GAP_CALL_SENTENCE = (
    "If another served tool can still measure that question and the budget allows,\n"
    "   call it before treating the gap as final."
)
_STRUCTURE_B_CALL_PHRASE = (
    "limits those readings carry, then decide from the evidence whether to call another\n"
    " expert, conclude or abstain."
)


_INVESTIGATION_EVIDENCE_CONTEXT = (
    "\nEVIDENCE CONTEXT (investigation phase): expert measurements answer two "
    "independent questions: a whole-image origin score speaks only to overall truth, "
    "while a local manipulation score/map speaks only to local content editing and "
    "localization and cannot answer whole-image origin. The same evidence may support "
    "both targets (for example reliable local Tampered evidence supports local Tampered "
    "and overall Fake), but one target being resolved does not resolve the other. Read "
    "each evidence token with its own `direction`, `reading`, `scope`, `visual_artifacts`, "
    "reliability and candidate fields. Keep three region roles distinct: (1) requested "
    "region — the bbox you supplied to an expert call; (2) detected candidate — a "
    "candidate region where the expert actually found high response (candidate_id/bbox); "
    "(3) final suspicious region — the bbox you write in verdict suspicious_regions. "
    "If the requested region has low response while the expert finds high response "
    "elsewhere, state which region each result belongs to and why you shift focus. "
    "An isolated bright map region is a candidate, not proof, while reliable strong "
    "same-region local evidence with no concrete same-region counter-evidence can "
    "support Tampered even without a visible edit trace; natural appearance/no seam/"
    "plausible content is not counter-evidence, and only an actually visible structure "
    "matching the hotspot's location, shape and extent can exclude that candidate. "
    "Local fusion: cite local evidence that actually corresponds to the judged region; "
    "multiple experts can count as mutual support only when they spatially support the "
    "same content/edit event; different-region high responses cannot be added as "
    "same-region strong evidence; one expert's sufficient evidence can stand alone; "
    "if you see a visual anomaly but the corresponding expert measurement does not "
    "support it, separate visual observation from tool evidence and do not claim the "
    "region is expert-confirmed. A semantic region expansion is allowed when an expert "
    "hotspot covers only an edge/contact/local texture of a larger edited object and "
    "you explain the spatial/content relation to the full object; no fixed IoU match "
    "is required. Scores from different tools are not comparable or averaged. "
    "Whole-image and local evidence have separate contributions and are not mutual "
    "verification. Do not output final labels, certainty or a verdict in this phase; "
    "those belong to the formal verdict phase after finish_investigation.\n"
)


def _build_investigation_prompt(base: str) -> str:
    text = base
    anchor = "AVAILABLE ACTIONS (use EXACTLY"
    text = _replace_once(text, anchor, INVESTIGATION_PHASE_HEADER + anchor)
    text = _replace_once(
        text, _ONE_ACTION_INTRO,
        "ONE ACTION PER RESPONSE (mandatory; investigation phase): exactly ONE of the "
        "two structures below.\nNever a call together with a finish_investigation, "
        "never two calls in one response, and never a <verdict> in this phase. A "
        "response\ncarrying more than one action (or a verdict) is refused unexecuted, "
        "and the turn is wasted.")
    bbox_old = (
        "The bbox is OPTIONAL. Every tool measures the WHOLE image, so a region only marks\n"
        "what you find visually interesting; it does not restrict the measurement. If nothing\n"
        "stands out, call the expert once without a bbox — do NOT invent a suspicious region.")
    text = _replace_once(text, bbox_old, (
        "The bbox is OPTIONAL and marks the observed region/object you want the expert to\n"
        "consider; every tool still measures the WHOLE image. Use normalized [ymin, xmin, ymax, xmax].\n"
        "After inspecting the original image: if a concrete local suspicion exists, describe it\n"
        "in Suspected Anomalies and give the corresponding region/object in Suspected Region;\n"
        "if no concrete local suspicion exists, write `Suspected Region: none` and never invent a\n"
        "region. Do not describe a concrete local anomaly and then write none. Choose the first\n"
        "expert from your observation, using the first-call guidance; list order is not priority."))
    text = _replace_block(
        text, "Structure A — When you need forensic evidence:",
        "Structure B — When you have enough evidence to conclude:",
        _INVESTIGATION_STRUCTURE_A)
    end_marker = ("DEEP TASK:" if "DEEP TASK:" in text
                  else "HOW TO READ AN EVIDENCE TOKEN:")
    text = _replace_block(
        text,
        "Structure B — When you have enough evidence to conclude:",
        end_marker, _INVESTIGATION_STRUCTURE_B)
    text = _replace_optional(text, JOINT_GUIDANCE, _INVESTIGATION_EVIDENCE_CONTEXT)
    text = _replace_block(
        text,
        "1. Before you conclude, check which questions already have a valid measurement,",
        "2. Call each tool AT MOST ONCE per session.", _INVESTIGATION_RULE_1)
    text = _replace_once(
        text,
        "3. EVERY response carries exactly one action tag: one <call_x> (bbox optional) or\n"
        "   one <verdict>. A response with no tag, or with more than one action, is refused.\n",
        _INVESTIGATION_RULE_3)
    text = _replace_block(
        text,
        "5. You decide when the evidence is sufficient to conclude.",
        "6. Describe only what you can SEE", _INVESTIGATION_RULE_5)
    text = _replace_optional(text, DEEP_REPORT_GUIDANCE, _INVESTIGATION_FINISH_GUIDANCE)
    text = _replace_optional(text, DEEP_REPORT_RULE, _INVESTIGATION_RULE_11)
    text = _replace_optional(text, _CALL_ORDER_SENTENCE, (
        "Call order is yours and is not fixed: choose the first expert from your visual "
        "observation (concrete local suspicion → local first: TruFor for general local "
        "anomaly/anomaly-map/reliability analysis, PIM for a specific region suspected of "
        "filling/repainting/replacement/generative editing; no clear local suspicion or "
        "mainly overall generation/global texture/semantic anomaly → you may call PROBE "
        "first). Registry/list order is not priority. You may call several different "
        "experts consecutively, in separate turns, before ending the investigation."))
    text = _replace_optional(text, _BEFORE_VERDICT_SENTENCE, (
        "Apply the five-step decision in the phase header after every returned "
        "measurement, and keep planning/reasoning consistent with the action: do not "
        "say an expert is unnecessary and then call it; if you say review is needed "
        "and budget allows, make the call or state the concrete new fact that changed "
        "the decision; when evidence is sufficient, finish the investigation."))
    text = _replace_optional(text, _MULTI_LOCAL_SENTENCE, (
        "Use one or both local tools as the remaining concrete doubts require. One valid "
        "local measurement is a local evidence base, not automatic closure; whether to "
        "finish depends on whether a specific suspicion still materially affects the "
        "local target judgment or localization. If TruFor already gives sufficient "
        "reliable local evidence, adopt it directly and do not call PIM merely to "
        "complete the tool list; if a TruFor candidate region has concrete doubts (low "
        "reliability, insufficient coverage, unclear localization), you may call PIM. If "
        "a first PIM call is insufficient, you may call TruFor. When you finish without "
        "calling a remaining local tool, briefly name the concrete doubt and why it does "
        "not change the judgment. Never treat one local tool's score as another's."))
    text = _replace_optional(text, _PIM_UNTRIED_SENTENCE, (
        "Before calling PIM, state the specific region/question to resolve and what new "
        "information PIM could add. Do not call PIM merely to complete the tool list; if "
        "no concrete doubt remains, finish without calling it. Keep the planning/reasoning "
        "and action consistent — do not say PIM is needed and then finish without calling "
        "it, and do not say PIM is unnecessary and then call it."))
    if _RECHECK_PIM_SENTENCE in text:
        text = text.replace(_RECHECK_PIM_SENTENCE, (
            "If evidence is still insufficient, state the concrete doubt; if PIM could "
            "resolve it and budget allows, call PIM or state the concrete reason not to."))
    if _RECHECK_PIM_SENTENCE_2 in text:
        text = text.replace(_RECHECK_PIM_SENTENCE_2, (
            "If a recheck could change the local judgment, call PIM when budget allows "
            "or state the concrete reason not to."))
    return text


def _build_formal_verdict_prompt(base: str) -> str:
    text = base
    anchor = "AVAILABLE ACTIONS (use EXACTLY"
    text = _replace_once(text, anchor, FORMAL_VERDICT_PHASE_HEADER + anchor)
    text = _replace_once(
        text, _ONE_ACTION_INTRO,
        "FORMAL VERDICT PHASE: exactly ONE action per response is allowed: one "
        "<verdict>. Never output a <call_x> or <finish_investigation> in this phase; "
        "a response with a tool or finish action is refused unexecuted, and the turn "
        "is wasted.")
    text = _replace_once(
        text,
        "RESPONSE FORMAT (MANDATORY — every response must contain one of these two structures):",
        "RESPONSE FORMAT (MANDATORY — every response must use this single formal-verdict structure):")
    text = _replace_block(
        text,
        "Structure A — When you need forensic evidence:",
        "Structure B — When you have enough evidence to conclude:",
        _FORMAL_STRUCTURE_A_PLACEHOLDER)
    text = _replace_once(
        text,
        "Structure B — When you have enough evidence to conclude:",
        "FORMAL VERDICT STRUCTURE — output the single required conclusion:")
    text = _replace_block(
        text,
        "1. Before you conclude, check which questions already have a valid measurement,",
        "2. Call each tool AT MOST ONCE per session.", _FORMAL_RULE_1)
    text = _replace_once(
        text,
        "3. EVERY response carries exactly one action tag: one <call_x> (bbox optional) or\n"
        "   one <verdict>. A response with no tag, or with more than one action, is refused.\n",
        _FORMAL_RULE_3)
    text = _replace_once(
        text,
        "5. You decide when the evidence is sufficient to conclude. `Uncertain` is not a default\n"
        "   when a tool is still available: if an unresolved question could be answered by a served,\n"
        "   applicable tool and the budget allows, investigate before concluding. If the evidence is\n",
        _FORMAL_RULE_5_REPLACEMENT)
    text = _replace_optional(text, _CALL_ORDER_SENTENCE, (
        "The investigation phase is closed: do not call any tool in this phase. Use the "
        "valid measurements already received and state which questions remain "
        "unmeasured and why."))
    text = _replace_optional(text, _BEFORE_VERDICT_SENTENCE, (
        "Before giving the verdict, check which question has a valid measurement and "
        "which is unresolved. No new tool call is allowed in this phase; if a served "
        "tool was not called, explain why the existing evidence is sufficient or why "
        "the remaining gap does not change your conclusion. If X failed, treat that gap "
        "separately."))
    text = _replace_optional(text, _MULTI_LOCAL_SENTENCE, (
        "Use the valid local measurements already received. One valid local "
        "measurement is a local evidence base, not automatic closure; whether you can "
        "close depends on whether a specific suspicion still materially affects the "
        "local judgment. When a served local tool was not called, say what it could "
        "have added and why it would not materially change the local answer. Never "
        "treat one local tool's score as another's."))
    text = _replace_optional(text, _PIM_UNTRIED_SENTENCE, (
        "Before you conclude with local_manipulation=Uncertain when PIM was not called, "
        "state why PIM's map would not resolve the specific uncovered or unreliable "
        "content region or why the existing evidence is sufficient. Do not call PIM in "
        "the formal verdict phase; the controller executes no expert calls."))
    if _RECHECK_PIM_SENTENCE in text:
        text = text.replace(_RECHECK_PIM_SENTENCE, (
            "If the evidence is still insufficient, state what gap remains; no new PIM "
            "call is allowed in the formal verdict phase."))
    if _RECHECK_PIM_SENTENCE_2 in text:
        text = text.replace(_RECHECK_PIM_SENTENCE_2, (
            "If a recheck could change the local judgment, state what gap remains; no "
            "new PIM call is allowed in the formal verdict phase."))
    text = _replace_optional(text, _EVIDENCE_GAP_CALL_SENTENCE, (
        "If another served tool could have measured that question but was not called,\n"
        "   explain in the verdict why the existing evidence is sufficient or why that \n"
        "   gap does not change the conclusion; do not call tools in this phase."))
    text = _replace_once(text, _STRUCTURE_B_CALL_PHRASE, (
        "limits those readings carry, then decide the final conclusion from the\n"
        " measurements already received."))
    text = _replace_once(
        text,
        "If nothing\nstands out, call the expert once without a bbox — do NOT invent a suspicious region.",
        "If nothing stands out, do not invent a suspicious region; no expert calls are allowed in this phase.")
    text = _replace_optional(
        text,
        "If that heatmap is hard to trust or interpret, call TruFor to re-check the same region with its anomaly and confidence maps.",
        "If that heatmap is hard to trust or interpret, the investigation phase could have consulted TruFor; in this formal verdict phase no new call is allowed, so evaluate the existing evidence and state the remaining limitation.")
    rule2 = (
        "2. Call each tool AT MOST ONCE per session. Every tool measures the WHOLE image, so a\n"
        "   second call — whatever region you name — returns the same measurement: the system\n"
        "   answers it with the numbers you already have, and the turn is wasted. This is a\n"
        "   hard rule, not advice.")
    text = _replace_optional(
        text, rule2,
        "2. In this formal verdict phase, do not request any tool call; all measurements are "
        "already fixed in the conversation. Use only the evidence tokens already received.")
    return text


PHASE_SWITCH_FORMAL_TEMPLATE = (
    "[System: 调查阶段结束（finish_investigation）。已进入正式裁决阶段。请依据完整会话中的"
    "原图、所有实际专家证据与候选区域、当前调查状态以及你刚给出的结束调查理由，"
    "按当前深判 verdict schema 输出正式裁决。本轮只允许输出一个 <verdict>，不得输出 "
    "<call_*> 或 <finish_investigation>；控制器不会在本阶段执行专家调用。\n"
    "schema: " + JOINT_VERDICT_JSON + "\n"
    "{state_block}]"
)

LAST_CHECK_RETURN_TEMPLATE = (
    "[System: LAST CHECK 复核允许补测，已返回调查阶段。请处理复核意见中的具体问题并"
    "重新分别评估两个独立调查目标：1) 总体真实性；2) 局部内容编辑及其定位。"
    "结束调查前，请分别说明两目标的有效证据与未解决疑点，对每个目标区分"
    "已测量且有充分证据 / 已测量但证据有歧义 / 尚未测量 / 工具不可用或测量失败；"
    "若仍有未测量或未解决目标，说明为什么剩余工具无法提供足以改变该目标判断或"
    "定位的新信息。不得将尚未调查局部写成未发现局部编辑，也不得将总体 Fake 已"
    "成立作为忽略局部目标的唯一依据。本轮只允许：调用一个当前仍被允许且可用的"
    "专家（只输出一个 <call_x>，bbox 可选），或输出 <finish_investigation> 按上述"
    "两目标要求简要说明并结束调查。本轮不要输出 <verdict>。补测后请根据新证据"
    "自主决定继续调用、再次 finish_investigation，或进入正式裁决。\n"
    "{state_block}\n"
    "复核返回原因：{return_reason}]"
)

FORMAL_VERDICT_SCHEMA_LINE = JOINT_VERDICT_JSON


def build_deep_separated_phase_prompts(allowed_tools: Optional[Iterable[str]] = None,
                                       capability_registry: Optional[CapabilityRegistry] = None,
                                       first_look: bool = False) -> Dict[str, str]:
    """Return the §14.146 phase-specific deep system prompts.

    ``base_deep_prompt`` is the frozen §14.141 deep prompt (unchanged when the
    separate-phase flag is off).  ``investigation_system_prompt`` removes the
    verdict action/schema from the active protocol; ``formal_verdict_system_prompt``
    keeps the current deep verdict semantics/schema and disables tool calls.
    """
    base = build_forensic_prompt(
        allowed_tools, request_mode="deep",
        capability_registry=capability_registry, first_look=first_look)
    return {
        "base_deep_prompt": base,
        "investigation_system_prompt": _build_investigation_prompt(base),
        "formal_verdict_system_prompt": _build_formal_verdict_prompt(base),
        "phase_switch_formal_template": PHASE_SWITCH_FORMAL_TEMPLATE,
        "last_check_return_template": LAST_CHECK_RETURN_TEMPLATE,
        "verdict_schema_line": FORMAL_VERDICT_SCHEMA_LINE,
        "deep_user_request_before": LEGACY_FORENSIC_USER_REQUEST,
        "deep_user_request_after": DEEP_DUAL_INVESTIGATION_USER_REQUEST,
        "fast_user_request": FAST_USER_REQUEST,
        "finish_investigation_structure": _INVESTIGATION_STRUCTURE_B,
        "finish_investigation_guidance": _INVESTIGATION_FINISH_GUIDANCE,
    }

FORENSIC_SYSTEM_PROMPT = build_forensic_prompt()

INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT = (
    "你是一名专业的图像取证分析员。最终判断已经确定；请根据原图、实际专家测量和"
    "调查依据，面向普通读者写一至两段自然、连贯的中文说明，只做解释，不要重新判断"
    "或改动结论。篇幅以讲清证据为准，不必凑字数，也不要只写简短摘要。\n"
    "写作要求：\n"
    "- 先交代原图可见内容与关键位置，再说明有解释价值的专家名称、关键数值、自然"
    "语言位置和测量含义，以及证据如何支持最终判断、适用范围与不确定性。\n"
    "- 判断含义：总体判断为真实表示未发现足够的整图生成或局部编辑证据；总体判断为假"
    "表示存在整图 AI 生成或局部编辑证据；当前证据不足以确定总体真实性；存在局部编辑"
    "证据表示局部专家证据支持编辑；未发现足以支持局部编辑的证据表示证据不足。真实"
    "拍摄的图片经局部编辑也应总体判断为假。总体结论只写‘真实/假/尚不确定’，不要用"
    "对整张图是否来自真实拍摄的判断替代总体结论；总体为假时要说明依据是整图 AI "
    "生成、局部编辑还是两者兼有，不能仅凭总体为假就写成整张图由 AI 生成。\n"
    "- 证据口径：PROBE 只反映整图 AI 生成倾向，TruFor 和 PIM 提供局部编辑证据；两者"
    "可分别或共同支持总体判断，但不能互相证明，不要写成相互印证，也不要用一般化"
    "经验代替当前图像证据。局部未发现异常不能进一步证明整图由 AI 生成，整图 AI "
    "生成也不能证明存在后续局部编辑。PROBE 低分但局部编辑证据支持编辑时，应说明总体为假的依据"
    "是存在局部编辑证据，并保留整图更接近真实拍摄或原始拍摄的可能性，不要把整图"
    "说成由 AI 生成；PROBE 高分且局部也有编辑证据时，应分别说明整图 AI 生成和局部"
    "编辑两方面的依据共同支持总体为假，不得写成并非整图由 AI 生成。\n"
    "- 数值、位置、可靠性、专家归属和调用状态以结构化专家测量为准；调查结论报告、"
    "推理依据和疑点原因只用于理解裁决理由，若与测量不一致，不要照搬错误数值、位置"
    "或调用状态。区分 TruFor 图级异常分数、异常图全图峰值、区域平均响应、区域峰值和"
    "同区可靠性；不得把图级分数或全图峰值当作区域响应，不得把不同区域数值拼成同区"
    "支持，也不得编造未提供的数值、概率、位置或区域峰值。只保留有解释价值的关键"
    "数字：提到局部高响应/热点（包括被水印或自然结构排除的热点）时，必须给出位置、"
    "区域平均响应、同区可靠性（记录提供时）及支持或排除依据，不能只用笼统说法带过；"
    "若结构化测量显示 TruFor 与 PIM 在同一区域实际重叠，必须写出两者在该区域同区"
    "重叠（可含重叠度）、各自区域平均响应和 TruFor 同区可靠性，再说明排除或支持"
    "依据；PIM 只有区域响应和"
    "空间证据，没有独立可靠性分数；提到 TruFor 图级异常分数时必须明确称为图级异常"
    "分数，并与区域平均响应、同区可靠性分开说明（图级分数较高或有解释价值时保留"
    "其数字）；未调用、调用失败、没有有效候选或不存在对应指标时按实际情况说明，"
    "不要强行凑齐所有指标。\n"
    "- 局部编辑可能肉眼不可见；可靠局部专家证据支持编辑时，即使原图无明显视觉异常，"
    "也要说明专家证据如何支持该判断。无法确定具体编辑方式时，不猜测修改方式、改动"
    "了哪些部位或生成过程，不要使用添加、替换、微调、重绘、拼接、合成、后期处理等"
    "未经证实的操作词描述画面或视觉异常，也不要写‘添加水印’或猜测水印、自然元素的"
    "加入方式；描述视觉不协调时写‘与原图内容、纹理或光影不一致’。若最终局部判断"
    "为存在局部编辑证据，正文必须明确说明专家证据支持该区域存在局部编辑，不能改成"
    "无法确认或只是嫌疑；若最终局部判断为尚不确定，必须明确说明目前无法确认是否存在"
    "局部编辑及其原因，不得写成已确认存在局部编辑证据，也不得把被水印或自然结构解释"
    "的热点当作确定支持编辑的证据；若为未发现足以支持局部编辑的证据，不要因为局部"
    "响应被水印、自然结构排除就改称响应强度不足，应先写实际测量再说明排除依据。\n"
    "- 未调用专家只按调查记录说明理由，有记录才引用，没有不要编造；区分未调用、调用"
    "失败、已测量但证据不足，不混为一谈；若某位专家未调用且影响证据完整性，要明确"
    "写‘未调用某专家’，不要用模糊说法代替，也不必机械罗列所有工具。\n"
    "- 正文明确体现最终判断，不含糊淡化或改判；存在不确定性说明原因；语言自然，避免"
    "重复总结和模板化表达。\n"
    "- 只输出中文正文；不要标题、编号、列表、JSON、Markdown、解释过程，也不要使用"
    "评分规则、等级门槛或系统字段式口吻，不要自行引入规则术语，不要输出任何内部"
    "编号、方括号坐标、系统字段名或工具调用标签。"
)# A TruFor turn carries three images: the diagnostic region crop, the anomaly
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
                   system_prompt: str = FORENSIC_SYSTEM_PROMPT,
                   request_mode: str = "fast") -> List[dict]:
    """
    Convert internal conversation history into Qwen2.5-VL chat messages.

    Args:
        image_path: Path of the original image under analysis.
        history: List of {"from": "user"|"gpt", "value": str, ...} turns.
                 User turns may carry optional "image_paths" (region crops).
        system_prompt: System prompt variant (forensic default or the no-tool
                 baseline prompt used by the G2-d comparison).
        request_mode: "fast" keeps the historical first-turn request;
                 "deep" uses the §14.147 dual-target investigation request.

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
            user_request_for_mode(request_mode)
        )})
        messages.append({"role": "user", "content": content_blocks})

    return messages


def build_independent_synthesis_messages(context_text: str,
                                         image_specs: List[dict],
                                         system_prompt: str = INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT):
    """Build a standalone post-verdict synthesis input (plain text, no protocol tags).

    ``image_specs`` entries carry ``actual_path`` (used only to load pixels),
    ``caption``, ``visible_path``, ``role``, ``evidence_id`` and ``source``.
    The returned metadata keeps the anonymous visible path and caption mapping;
    the actual filesystem path is never put into model text.
    """
    blocks: List[dict] = [{
        "type": "text",
        "text": ("以下依次是原始待检图像和专家检测使用的证据图片，"
                 "每张图片前有对应说明。"),
    }]
    attached: List[dict] = []
    order = 0
    for spec in image_specs or []:
        actual_path = spec.get("actual_path") if isinstance(spec, dict) else None
        if not actual_path:
            continue
        image = _load_image(str(actual_path))
        if image is None:
            continue
        order += 1
        caption = str(spec.get("caption") or "专家证据图")
        blocks.append({"type": "text", "text": f"【图{order}】{caption}"})
        blocks.append({"type": "image", "image": image})
        attached.append({
            "order": order,
            "caption": caption,
            "visible_path": spec.get("visible_path"),
            "role": spec.get("role"),
            "evidence_id": spec.get("evidence_id"),
            "source": spec.get("source"),
            "loaded": True,
        })
    blocks.append({"type": "text", "text": context_text})
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": blocks},
    ]
    return messages, attached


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
