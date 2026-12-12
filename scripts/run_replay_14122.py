#!/usr/bin/env python3
"""§14.123 four-image offline evidence-order replay.

This is a diagnostic reader, not the Agent pipeline: it never calls a tool,
never changes a label in the controller and never writes an SFT trace.  It
reads the already-delivered TruFor/PROBE tokens and expanded same-region
TruFor context crops from `prepare_replay_14123.py`, then asks the same
Instruct model two rounds.  The §14.123 prompt adds spatial boundary/context
analysis and an explicit PIM review-intent schema.

A: TruFor + PROBE in round 1; round 2 submits the final verdict.
B: TruFor only in round 1; PROBE is added in round 2.
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from mllm.qwen3_client import Qwen3VLClient  # noqa: E402

REPLAY_SYSTEM = """You are running an offline forensic evidence replay, not the live Agent.
Do not call any tool and do not output <call_x>. Use only the evidence shown.
Final label rules (same as §14.121):
- verdict is the overall answer: sufficient whole-image AI-generation evidence OR
  sufficient local content tampering evidence supports Fake.
- local_manipulation answers whether local content editing exists; if it is
  Tampered, verdict MUST be Fake.
- PROBE is whole-image AI-generation evidence. Its low-score direction Real is
  PROBE's own detection tendency, not the overall verdict; low PROBE does not
  exclude local editing, and low PROBE + local Tampered still means Fake.
- A high-band PROBE score is whole-image AI-generation evidence supporting
  Fake. Whole-image and local judgments are independent: high PROBE + local
  Not tampered/Uncertain can yield overall Fake. High PROBE must NEVER be used
  to change a local Not/Uncertain into Tampered or to invent a local cutout,
  halo or seam. Do not output Real solely because local tampering is absent;
  if no concrete non-generation explanation is named, set overall Fake even
  when local is Not/Uncertain; local uncertainty alone is not a non-generation
  explanation. Real requires neither sufficient whole-image Fake evidence nor
  local Tampered evidence.
Local evidence principles:
- Local editing can leave low-level forensic traces invisible to the eye.
- A strong region response, high same-region reliability and a concrete content
  region can jointly support Tampered.
- No visible edit is missing visual evidence; it is not a reason to reject
  expert evidence.
- Natural interior texture, a real-looking object, or visual harmony with the
  scene cannot alone exclude a whole-object splice, insertion or replacement.
- If no reasonable non-edit explanation is found, retain the expert evidence's
  support.
- A specific same-region structure that explains the response is concrete
  counter-evidence; re-evaluate in its light.
- Sufficient expert evidence can support Tampered even when no visible edit is
  found; report that visual absence honestly.
- The hotspot is the candidate bbox; identify its content from the expanded
  context crop. Do not substitute the most salient object elsewhere in the
  full image for the hotspot.
- Local Tampered requires a concrete local content region. If you cannot
  identify one, use Not tampered/Uncertain; if local Tampered, the
  suspicious_regions list must include the candidate bbox.
- If a cutout, halo, seam or shadow mismatch is visibly present, name it; if
  none is visible, say so. Do not infer one from PROBE or from the expected
  label.
- Natural material properties (smooth plastic, cartoonish shape, uniform paint)
  are not by themselves manipulation evidence.
- If reliability is insufficient, localization unclear, or evidence ambiguous,
  consider another local expert.
- PIM review intent is not a tool call. This is a hard review-intent rule,
  separate from the label: if the image-level TruFor band is lower or middle,
  OR the same-region reliability band is medium or low, set needed=true with
  the candidate bbox in normalized [0,1000] original-image coordinates and a
  concrete question. Only when the image-level TruFor band is high AND the
  same-region reliability band is high may needed=false (bbox=null,
  question=null, with a reason). Do not use "strong" or "localized" to set
  false when reliability is medium/low; medium/low reliability is itself the
  unresolved question. If local, visual and whole-image evidence conflict,
  also set needed=true.
- Distinguish confirming a local edit from hypothesizing a method; do not
  invent an edit process.
Do not use truth or masks; they are not provided."""

ROUND1_REQUIRED = (
    "Round 1 is local evidence analysis only; do not give an overall verdict. "
    "Use the full original image, the expanded aligned context crop, the "
    "TruFor anomaly map, the confidence map, and the TruFor token. Answer in "
    "this order:\n"
    "1. ANOMALY COVERAGE: what content does the hotspot cover (object, "
    "background, spatial range)? Does it cover a whole object, part of an "
    "object, or several independent regions?\n"
    "2. TRUFOR EVIDENCE: read the image-level score, candidate region "
    "response, same-region reliability, anomaly map and confidence map; judge "
    "evidence strength and localization quality.\n"
    "3. NON-EDIT EXPLANATION: is there a specific watermark, natural edge, "
    "texture, compression artifact or other non-edit factor? State its "
    "position, shape and range and whether they match the hotspot. This "
    "question looks for concrete counter-evidence, not a reason to dismiss "
    "the response.\n"
    "Spatial analysis at three levels:\n"
    "- REGION INTERIOR: object content, texture and structure.\n"
    "- REGION BOUNDARY: does the response follow the object outline? Are the "
    "transition, occlusion, seam and edge continuity plausible? If a cutout, "
    "halo or seam is visibly present, name it; if none is visible, say so.\n"
    "- SURROUNDING CONTEXT: lighting, shadow, perspective, scale, depth of "
    "field and colour relative to the scene.\n"
    "The hotspot is the candidate bbox inside the context crop; do not "
    "substitute the most salient object elsewhere in the full image.\n"
    "Do not treat natural material properties (smooth plastic, cartoonish "
    "shape, uniform paint) as manipulation evidence by themselves.\n"
    "If a high-reliability response covers a whole object and the hotspot "
    "outline is spatially consistent with the object outline, treat "
    "whole-object splice, insertion or replacement as a reasonable edit "
    "hypothesis. Use the full image and expanded crop; do not infer a specific "
    "edit method beyond the evidence.\n"
    "Use exactly this plain-text format:\n"
    "ANOMALY COVERAGE: ...\n"
    "TRUFOR EVIDENCE: ...\n"
    "NON-EDIT EXPLANATION: ...\n"
    "REGION INTERIOR: ...\n"
    "REGION BOUNDARY: ...\n"
    "SURROUNDING CONTEXT: ...\n"
    "HOTSPOT-OBJECT ALIGNMENT: ...\n"
    "LOCAL ASSESSMENT: Tampered | Not tampered | Uncertain\n"
    "LOCAL REASON: ...\n"
)

ROUND2_FORMAT = (
    "Submit the final answer as ONE JSON object, no prose and no tool call:\n"
    '{"local_manipulation":"Tampered|Not tampered|Uncertain",'
    '"local_reason":"...", "verdict":"Fake|Real|Uncertain",'
    '"suspicious_regions":[{"bbox":[ymin,xmin,ymax,xmax],'
    '"reason":"...","evidence":["E-..."]}],'
    '"certainty":"High|Medium|Low|null", "hotspot_explanation":"...",'
    '"spatial_analysis":{"region_interior":"...","region_boundary":"...",'
    '"surrounding_context":"..."}, "hotspot_object_alignment":"...",'
    '"expert_evidence_adoption":"...", "counter_evidence":"...",'
    '"probe_effect":"...", "local_revision_reason":"... or null",'
    '"pim_review":{"needed":true|false,"bbox":[ymin,xmin,ymax,xmax]|null,'
    '"question":"...|null","reason":"..."},'
    '"report":"..."}\n'
    "Keep the §14.121 field meanings and the local-Tampered/overall-Fake rule. "
    "A high-band PROBE score supports overall Fake when local is Not/Uncertain, "
    "but it must not change the local label or create a local cutout; local "
    "Not/Uncertain + high PROBE can be overall Fake. If no concrete "
    "non-generation explanation is named, set overall Fake even when local is "
    "Not/Uncertain; local uncertainty alone is not an explanation. Do not "
    "choose Real solely because local tampering is absent. Local Tampered "
    "requires a concrete content region and a candidate bbox in "
    "suspicious_regions. "
    "Use an empty suspicious_regions list if you cannot localise. "
    "Any change in the local label from round 1 must have a non-null, specific "
    "local_revision_reason; if unchanged, set it to null. "
    "PIM review-intent hard rule: if the image-level TruFor band is lower or "
    "middle, OR the same-region reliability band is medium or low, "
    "pim_review.needed MUST be true with the candidate bbox and a concrete "
    "question; this is not optional. Only when the image-level band is high "
    "AND the same-region reliability band is high may needed=false, with bbox "
    "and question null. State both bands in pim_review.reason. Do not use "
    "'strong' or 'localized' to set false when reliability is medium/low. This "
    "is a review intention only, never a call. Keep every free-text field to "
    "at most two short sentences and report to at most three sentences."
)

def parse_local(text):
    match = re.search(
        r"LOCAL ASSESSMENT:\s*(Tampered|Not tampered|Uncertain)", text or "",
        re.I)
    return match.group(1) if match else None


def parse_json(text):
    text = text or ""
    start = text.find("{")
    while start >= 0:
        depth = 0
        for index in range(start, len(text)):
            if text[index] == "{":
                depth += 1
            elif text[index] == "}":
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(text[start:index + 1])
                    except Exception:
                        break
        start = text.find("{", start + 1)
    return None


def mask_iou(bbox, mask_path, image_path):
    if not mask_path:
        return None
    image = Image.open(image_path)
    w, h = image.size
    mask = np.asarray(Image.open(mask_path).convert("L")) > 0
    if mask.shape != (h, w):
        mask = np.asarray(Image.open(mask_path).convert("L").resize(
            (w, h), Image.NEAREST)) > 0
    if not mask.any() or not (isinstance(bbox, list) and len(bbox) == 4):
        return 0.0
    ys, xs = np.where(mask)
    truth = [ys.min(), xs.min(), ys.max() + 1, xs.max() + 1]
    y0, x0, y1, x1 = [float(v) for v in bbox]
    pred = [max(0, min(h - 1, int(round(y0 / 1000 * h)))),
            max(0, min(w - 1, int(round(x0 / 1000 * w)))),
            max(1, min(h, int(round(y1 / 1000 * h)))),
            max(1, min(w, int(round(x1 / 1000 * w))))]
    inter = (max(0, min(pred[2], truth[2]) - max(pred[0], truth[0]))
             * max(0, min(pred[3], truth[3]) - max(pred[1], truth[1])))
    union = ((pred[2] - pred[0]) * (pred[3] - pred[1])
             + (truth[2] - truth[0]) * (truth[3] - truth[1]) - inter)
    return round(inter / union, 4) if union > 0 else 0.0


def best_iou(verdict, item):
    regions = (verdict or {}).get("suspicious_regions") or []
    values = []
    for region in regions:
        if isinstance(region, dict):
            value = mask_iou(region.get("bbox"), item.get("mask_path"),
                             item["image"])
            if value is not None:
                values.append(value)
    return max(values) if values else None


def token_text(token):
    return json.dumps(token, ensure_ascii=False, indent=1)


def make_round1(item, group):
    lines = [
        "Evidence replay round 1. Image 1 is the full original image; image 2 "
        "is the expanded same-region original context crop; image 3 is the "
        "expanded TruFor anomaly map (blue low / red high); image 4 is the "
        "expanded TruFor confidence map (grayscale reliability). The crop and "
        "maps share the same context region and candidate c1 is inside it; "
        "use the full image for wider context.",
        "TruFor evidence token:",
        token_text(item["trufor"]),
    ]
    if group == "A":
        lines += ["PROBE evidence token (present in round 1):",
                  token_text(item["probe"])]
    else:
        lines += ["No PROBE result is available in round 1."]
    lines += ["", ROUND1_REQUIRED]
    return "\n".join(lines)


def make_round2(item, group):
    lines = [
        "Evidence replay round 2. The same TruFor evidence and images are "
        "still in the conversation.",
    ]
    lines += [
        "PIM is a local high-response heatmap tool with no image-level score "
        "and no independent reliability map; it can review one region. This "
        "round only records review intention; do not call it."
    ]
    if group == "A":
        lines += ["PROBE was already provided in round 1; it is not repeated "
                  "here. Use that same PROBE result if relevant."]
    else:
        lines += ["The PROBE result is now provided for the first time:",
                  token_text(item["probe"])]
    lines += [
        "Compare with your round-1 local assessment. If the local judgment "
        "changed, set local_revision_reason to the specific evidence that "
        "changed it; otherwise set it to null.",
        ROUND2_FORMAT,
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument(
        "--manifest",
        default=str(ROOT / "sft_data/evidence_review60_20261210/"
                        "rep14_123_evidence_replay_20261212/inputs/manifest.json"))
    parser.add_argument("--model-dir", default="/root/autodl-tmp/models/Qwen3-VL-8B-Instruct-current")
    parser.add_argument("--max-new-tokens", type=int, default=1536)
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    manifest = json.load(open(args.manifest))
    client = Qwen3VLClient(
        model_id=args.model_dir,
        inference_mode="non-thinking",
        model_variant="instruct",
        system_prompt=REPLAY_SYSTEM,
        do_sample=False,
        max_new_tokens=args.max_new_tokens,
        local_files_only=True,
    )
    results = []
    for item in manifest:
        for group in ("A", "B"):
            t0 = time.time()
            image_paths = [item["context_crop"], item["context_anomaly"],
                           item["context_confidence"]]
            history = [{"from": "user",
                        "value": "<image>\n" + make_round1(item, group),
                        "image_paths": image_paths}]
            round1 = client.ask(item["image"], history)
            history.append({"from": "gpt", "value": round1})
            history.append({"from": "user", "value": make_round2(item, group)})
            round2 = client.ask(item["image"], history)
            verdict = parse_json(round2) or {}
            local1 = parse_local(round1)
            local2 = verdict.get("local_manipulation")
            iou = best_iou(verdict, item)
            results.append({
                "sample_id": item["sample_id"],
                "group": group,
                "truth": item["truth"],
                "truth_local": item["truth_local"],
                "candidate_bbox": item["candidate_bbox"],
                "round1": round1,
                "round1_local": local1,
                "round2": round2,
                "final": verdict,
                "final_local": local2,
                "final_verdict": verdict.get("verdict"),
                "final_iou": iou,
                "local_changed": bool(local1 and local2 and local1 != local2),
                "probe_effect": verdict.get("probe_effect"),
                "local_revision_reason": verdict.get("local_revision_reason"),
                "pim_review": verdict.get("pim_review"),
                "elapsed_s": round(time.time() - t0, 2),
                "prompt_round1": history[0]["value"],
                "prompt_round2": history[2]["value"],
            })
            print(item["sample_id"], group, local1, "->", local2,
                  verdict.get("verdict"), "IoU", iou)
    (out / "results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print("wrote", out / "results.json")


if __name__ == "__main__":
    main()
