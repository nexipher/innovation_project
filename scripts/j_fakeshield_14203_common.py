#!/usr/bin/env python3
"""Shared constants, official FakeShield DTE parsing/diagnostics, mask metrics
and progress helpers for §14.203 J group (FakeShield, frozen benchmark2000)."""
from __future__ import annotations
import collections, fcntl, hashlib, json, math, os, re, subprocess, sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "dataset/benchmark2000_v1"
EXP = ROOT / "sft_data/benchmark2000_j_fakeshield_14203"
CONFIG = EXP / "config"
MANIFESTS = EXP / "manifests"
DET = EXP / "detection"
DET_BATCHES = DET / "batches"
LOC = EXP / "localization"
LOC_BATCHES = LOC / "batches"
MASKS = LOC / "masks"
OVERLAYS = LOC / "overlays"
LOGS = EXP / "logs"
ANALYSIS = EXP / "analysis"
REVIEW = EXP / "review_j"
STAGE_REPORTS = EXP / "stage_reports"

FS = Path("/root/autodl-tmp/external_eval/fakeshield")
FS_REPO = FS / "FakeShield-main"
FS_WEIGHTS = FS / "weights"
FS_CLIP = FS / "clip"
FS_LOC = FS / "smoke/loc"
FS_SMOKE = FS / "smoke"
FS_PY = Path("/root/fakeshield_envs/runtime312/bin/python")
FS_DTE_MODEL = FS_WEIGHTS / "DTE-FDM"
FS_MFLM_MODEL = FS_WEIGHTS / "MFLM"
FS_DTG = FS_WEIGHTS / "DTG.pth"
FS_SAM = FS_WEIGHTS / "checkpoints/sam_vit_h_4b8939.pth"

AG_EXP = ROOT / "sft_data/benchmark2000_formal_14200"
AG_ANALYSIS = AG_EXP / "analysis"
AG_REVIEW = AG_EXP / "review/workbench"
H_EXP = ROOT / "sft_data/benchmark2000_h_qwen_14201"
H_ANALYSIS = H_EXP / "analysis"
I_EXP = ROOT / "sft_data/benchmark2000_i_fakevlm_14202"
I_ANALYSIS = I_EXP / "analysis"

BASE_RUNTIME_COMMIT = "ff2f5370ac2ad5d6578c57b26a3ab24f2b9eb15e"
MAIN_COMMIT = "a6138164"
START_HEAD = "af124b4b"
FROZEN_HASHES = {
    "inputs.json": "99a5afcb32a52d4e3dd908217e57e18a5302a6c8488390a8e4ca6be8d291851a",
    "truth.json": "d6dc25241065b216dc1978dd00e78bcb69f9faa812a5d06d4ab5a76f4ec5d770",
    "manifests/candidate_manifest.csv": "f87616e86fc4f7cde6fed3a29cd0d2743d464feab1e69eee95a40b8a77b14132",
}
GROUPS10 = ["A_probe", "B_trufor", "C_pim", "F_fast", "G_auto_deep",
            "D_fixed_dual", "E_fixed_triple", "H_qwen", "I_fakevlm", "J_fakeshield"]
AG_GROUPS = ["A_probe", "B_trufor", "C_pim", "F_fast", "G_auto_deep", "D_fixed_dual", "E_fixed_triple"]
OVERALL_GROUPS = ["A_probe", "F_fast", "G_auto_deep", "D_fixed_dual", "E_fixed_triple", "H_qwen", "I_fakevlm", "J_fakeshield"]
LOCAL_GROUPS = ["B_trufor", "G_auto_deep", "D_fixed_dual", "E_fixed_triple", "H_qwen", "J_fakeshield"]
GROUP_LABELS = {
    "A_probe": "A PROBE单专家", "B_trufor": "B TruFor单专家", "C_pim": "C PIM单专家",
    "F_fast": "F 自主快判A3", "G_auto_deep": "G 自主深判B2",
    "D_fixed_dual": "D 固定双专家", "E_fixed_triple": "E 固定三专家",
    "H_qwen": "H 裸Qwen3-VL单轮", "I_fakevlm": "I FakeVLM外部可解释鉴伪",
    "J_fakeshield": "J FakeShield外部可解释鉴伪定位",
}
UNPARSEABLE = "UNPARSEABLE"
SYSTEM_FAILURE = "SYSTEM_FAILURE"
OFFICIAL_REPO_COMMIT = "b22717d7d524cbf617b8841d488d1edf56ceb7f3"
WEIGHT_REPO = "zhipeixu/fakeshield-v1-22b"
WEIGHT_REV = "db861d30d9dc842fde855d95170e24a7a86d5a8a"
CLIP_REPO = "openai/clip-vit-large-patch14-336"
CLIP_REV = "ce19dc912ca5cd21c8a653c79e251e808ccabcd1"

# Official playground/eval_jsonl.py question text (verbatim)
DTE_PS_TEXT = ("Was this photo taken directly from the camera without any processing? Has it been tampered with "
               "by any artificial photo modification techniques such as ps? Please zoom in on any details in "
               "the image, paying special attention to the edges of the objects, capturing some unnatural edges "
               "and perspective relationships, some incorrect semantics, unnatural lighting and darkness etc.")
DTG_PREFIX = {
    0: "This is a picture that is suspected to have been tampered with by AIGC inpainting. ",
    1: "This is a picture that is suspected to have been tampered with by DeepFake. ",
    2: "This is a picture that is suspected to have been tampered with by Photoshop. ",
}
DTG_CLASS_NAMES = {0: "AIGC_inpainting", 1: "DeepFake", 2: "Photoshop"}
OFFICIAL_SKIP_SUBSTRING = "has not been tampered with"
EXPLANATORY_QUESTION_LIST = [
    "Based on the description of the tampered area, please give the mask of the tampered area.",
    "Please provide a mask of the tampered region based on the description of the tampered region given above.",
    "Please give the mask of the tampered area based on the description of the tampered area given above.",
]
DTE_SEED_BASE = 14203
LOC_QUESTION_SEED_BASE = 14203
# Official DTE defaults verified from scripts/eval model_vqa.py
DTE_CONFIG_OFFICIAL = {
    "conv_mode": "llava_v1",
    "temperature": 0.2,
    "do_sample": True,
    "top_p": None,
    "num_beams": 1,
    "max_new_tokens": 1024,
    "use_cache": True,
    "model_dtype": "float16",
    "image_aspect_ratio": "pad",
    "model_path": "weights/DTE-FDM (symlink FakeShield-main/weight/fakeshield-v1-22b/DTE-FDM)",
    "dtg_path": "weights/DTG.pth",
    "image_folder": "absolute frozen JPEG path (no recompression; RGB convert as official)",
    "system_prompt": "llava_v1 template system prompt in DTE-FDM/llava/conversation.py",
}
MFLM_CONFIG_OFFICIAL = {
    "precision": "bf16", "image_size": 1024, "model_max_length": 1536,
    "max_tokens_new": 512, "num_beams": 1,
    "conv_type": "llava_v1", "use_mm_start_end": True,
    "vision_tower": "openai/clip-vit-large-patch14-336 (local symlink FakeShield-main/openai -> ../clip)",
    "tokenizer": "use_fast=False; pad_token=unk_token; official special tokens",
    "external_bbox": None, "region_encoder": "skipped/None by smoke/loc no-box compatibility; no-box path only",
    "skip_rule": 'if "has not been tampered with" in DTE raw output: skip localization (official exact substring)',
    "question_selection": "random.choice(EXPLANATORY_QUESTION_LIST) with deterministic per-sample seed recorded",
    "mask_save": "binary 0/255 L-mode lossless PNG at original image size (prepare_mask official postprocessing)",
}


def ts() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def jload(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def jwrite(path, obj):
    p = Path(path); p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    tmp.replace(p)


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for ch in iter(lambda: fh.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def sha256_text(text) -> str:
    return hashlib.sha256(str(text).encode("utf-8")).hexdigest()


def ensure_dirs():
    for d in (EXP, CONFIG, MANIFESTS, DET, DET_BATCHES, LOC, LOC_BATCHES, MASKS, OVERLAYS,
              LOGS, ANALYSIS, REVIEW, STAGE_REPORTS):
        d.mkdir(parents=True, exist_ok=True)


def det_batch_dir(batch: int) -> Path:
    return DET_BATCHES / f"batch{batch:03d}"


def loc_batch_dir(batch: int) -> Path:
    return LOC_BATCHES / f"batch{batch:03d}"


def batch_manifest_path(batch: int) -> Path:
    return MANIFESTS / "batches" / f"j_batch{batch:03d}.json"


def git_cmd(*args):
    try:
        return subprocess.check_output(["git", *args], cwd=str(ROOT), text=True,
                                       stderr=subprocess.STDOUT).strip()
    except Exception as exc:  # noqa: BLE001
        return f"error: {exc}"


def load_truth_dict():
    """Offline truth only; never imported by model request builders/manifests."""
    rows = jload(DATA / "truth.json", [])
    out = {}
    for t in rows:
        sid = t["sample_id"]
        rec = dict(t)
        rec.update({
            "truth_overall": t.get("label"), "truth_local": t.get("local"),
            "truth_group": t.get("truth_group"), "module": t.get("module"),
            "dataset": t.get("dataset"), "subsource": t.get("subsource"),
            "content_class": t.get("content_class"), "content_label": t.get("content_label"),
            "edit_method": t.get("edit_method"), "edit_detail": t.get("edit_detail"),
            "generator": t.get("generator"), "era_bin": t.get("era_bin"), "era_year": t.get("era_year"),
            "mask_kind": t.get("mask_kind"), "mask_area_ratio": t.get("mask_area_ratio"),
            "mask_subsets": t.get("mask_subsets") or [],
            "localization_scope": t.get("localization_scope"),
            "localization_primary_metric_eligible": bool(t.get("localization_primary_metric_eligible")),
            "imd2020_localization_ambiguous": bool(t.get("imd2020_localization_ambiguous")),
            "history_unseen_dataset": bool(t.get("history_unseen_dataset")),
            "final_image_sha256": t.get("final_image_sha256"),
        })
        out[sid] = rec
    return out


# ---------------- DTE official-answer parser ----------------
_NEG_PATTERNS = [
    ("neg_has_not_been_tampered", re.compile(r"\b(?:picture|image|photo|it)\s+(?:has|have|was|were|is|are)\s+not\s+(?:been\s+)?(?:tampered(?:\s+with)?|manipulated|modified|edited|altered|forged|fake|synthetic)\b", re.I)),
    ("neg_aux_not_been", re.compile(r"\b(?:has|have|was|were|is|are)\s+not\s+(?:been\s+)?(?:tampered(?:\s+with)?|manipulated|modified|edited|altered|forged)\b", re.I)),
    ("neg_not_tampered", re.compile(r"\bnot\s+(?:a\s+)?(?:tampered|manipulated|modified|edited|forged)\b", re.I)),
    ("neg_no_tampering", re.compile(r"\bno\s+(?:(?:obvious|clear|visible|apparent|significant|evident|suspicious|noticeable)\s+)*(?:tampering|tampered\s+(?:area|region|part)|manipulation|modification|editing|edit|forgery|(?:signs?|evidence|traces?|indications?)\s+of\s+(?:(?:digital|artificial|image|photo|visual|obvious|visible|apparent)\s+)*(?:tampering|manipulation|editing|forgery)|artificial\s+(?:modification|tampering))\b", re.I)),
    ("neg_without_tampering", re.compile(r"\b(?:without|free\s+(?:from|of)|absence\s+of)\s+(?:any\s+)?(?:(?:signs?|evidence|traces?|indications?)\s+of\s+)?(?:(?:digital|artificial|image|photo|visual|obvious|visible|apparent)\s+)*(?:tampering|manipulation|modification|editing|forgery)\b", re.I)),
    ("neg_untampered", re.compile(r"\b(?:picture|image|photo|photograph|it|this)\s+(?:is|was|were|are|appears?\s+to\s+be|seems?\s+to\s+be)\s+(?:an?\s+)?(?:untampered|unmanipulated|unmodified|unedited|unaltered|authentic|genuine)\b", re.I)),
    ("neg_appears_real", re.compile(r"\b(?:picture|image|photo|photograph|it)\s+(?:appears?|seems?)\s+to\s+be\s+(?:a\s+)?(?:real|genuine|authentic|unaltered|unmodified|unedited|untampered)(?:[\s,]+(?:and\s+)?(?:unaltered|unmodified|unedited|untampered|real|genuine|authentic))*\s+(?:photograph|photo|image|picture)?\b", re.I)),
    ("neg_camera_direct", re.compile(r"\b(?:taken|photographed|captured)\s+(?:directly\s+)?(?:from|by)\s+(?:the\s+|a\s+)?camera\b|\bdirect\s+capture\s+(?:from|by|with)\s+(?:the\s+|a\s+)?camera\b", re.I)),
    ("neg_nothing_tampered", re.compile(r"\bnothing\s+(?:has\s+been|was|is)\s+(?:tampered|manipulated|modified|edited)\b", re.I)),
    ("neg_does_not_appear", re.compile(r"\b(?:does|do|did)\s+not\s+(?:appear|seem|show\s+signs?)\s+(?:to\s+(?:have\s+been|be)\s+)?(?:tampered|manipulated|modified|edited|forged)\b", re.I)),
    ("neg_appears_not_to_have_been", re.compile(r"\b(?:appears?|seems?)\s+not\s+to\s+(?:have\s+been|be)\s+(?:tampered(?:\s+with)?|manipulated|modified|edited|altered|forged)\b", re.I)),
]
_POS_PATTERNS = [
    ("pos_picture_has_been", re.compile(r"\b(?:picture|image|photo|it)\s+(?:has|have|was|were|is|are)\s+(?:been\s+)?(?:tampered(?:\s+with)?|manipulated|modified|edited|altered|forged)\b", re.I)),
    ("pos_has_been", re.compile(r"\b(?:has|have|was|were)\s+been\s+(?:tampered(?:\s+with)?|manipulated|modified|edited|altered|forged)\b", re.I)),
    ("pos_tampering_detected", re.compile(r"\b(?:tampering|manipulation|modification|editing|forgery)\s+(?:is|was|has\s+been)\s+(?:detected|present|found|identified|observed|evident)\b", re.I)),
    ("pos_there_is_tampering", re.compile(r"\b(?:there\s+(?:is|are)|exists?)\s+(?:clear\s+|obvious\s+|visible\s+|significant\s+)?(?:signs?\s+of\s+)?(?:tampering|manipulation|modification|editing|forgery)\b", re.I)),
    ("pos_the_tampered_area", re.compile(r"\b(?:the\s+)?(?:tampered|manipulated|edited|modified)\s+(?:area|region|part|portion)\b", re.I)),
    ("pos_this_is_tampered", re.compile(r"\bthis\s+(?:is|appears\s+to\s+be)\s+(?:a\s+)?(?:tampered|manipulated|edited|modified|forged)\s+(?:image|photo|picture)\b", re.I)),
    ("pos_picture_contains", re.compile(r"\b(?:picture|image|photo)\s+(?:contains|shows|exhibits)\s+(?:signs?\s+of\s+)?(?:tampering|manipulation|editing|modification|forgery)\b", re.I)),
    ("pos_yes_tampered", re.compile(r"\byes\b[^.\n]{0,60}\b(?:tampered|manipulated|modified|edited)\b", re.I)),
]
_HEADER_STRIP_RE = [
    re.compile(r"^\s*(?:#+\s*)?(?:\d+[\.\)]\s*)?(?:whether|if|is|was|has|does)\b[^:：]{0,220}[:：]\s*", re.I | re.S),
    re.compile(r"^\s*(?:#+\s*)?(?:\d+[\.\)]\s*)?description\s+of\s+the\s+tampered\s+(?:area|region)\b[^:：]{0,160}[:：]\s*", re.I | re.S),
    re.compile(r"^\s*(?:#+\s*)?(?:\d+[\.\)]\s*)?(?:answer|judgment|decision)\s*[:：]\s*", re.I),
]
_BASIS_SPLIT_RE = re.compile(r"(?:^|\n|\s)(?:2[\.\)]\s*)?judgment\s+basis\s*[:：]?", re.I)


def _strip_dte_header(text: str):
    t = text or ""
    removed = []
    for _ in range(4):
        changed = False
        for rx in _HEADER_STRIP_RE:
            m = rx.match(t)
            if m and m.end() > 0:
                removed.append(m.group(0).strip()[:220])
                t = t[m.end():].lstrip()
                changed = True
                break
        if not changed:
            break
    # strip leading markdown/quote/bullet/quotes and "1." numbering
    t = re.sub(r"^\s*(?:[-*•]|\d+[\.\)])\s*", "", t)
    t = t.strip().strip('"“”')
    return t, removed


def _conditional_context(text: str, start: int, end: int):
    pre = text[max(0, start - 50):start]
    post = text[end:min(len(text), end + 12)]
    if re.search(r"\b(?:if|whether|suppose|assuming|when|in\s+case)\s+(?:the\s+)?$", pre, re.I):
        return "conditional_prefix"
    if re.search(r"^\s*\?", post):
        return "question_mark"
    return None


def parse_dte_output(raw_output: str, *, truncated: bool = False,
                     inference_failed: bool = False, inference_error: str | None = None):
    """Parse explicit final tamper judgment from DTE-FDM raw output.
    Priority: explicit decision span before Judgment basis; template header
    stripped; explicit negation/positive patterns sorted by earliest mention;
    conditional/question matches ignored; UNPARSEABLE if no explicit judgment.
    Positive -> Fake/Tampered; negative -> Real/Not tampered."""
    res = {
        "raw_output": raw_output,
        "raw_chars": len(raw_output) if isinstance(raw_output, str) else None,
        "raw_sha256": sha256_text(raw_output) if isinstance(raw_output, str) else None,
        "decision_span": None, "basis_span": None, "header_removed": [],
        "dte_tamper_status": "unparseable",
        "unified_overall": UNPARSEABLE,
        "dte_local_text": UNPARSEABLE,
        "parse_status": "unparseable",
        "parse_rule": None,
        "parse_rule_polarity": None,
        "matched_snippets": [],
        "ignored_conditionals": [],
        "contradiction_flag": False,
        "positive_match_n": 0, "negative_match_n": 0,
        "first_positive_text": None, "first_negative_text": None,
        "truncated": bool(truncated), "inference_failed": bool(inference_failed),
        "inference_error": inference_error,
        "decision_text_for_display": None,
    }
    if inference_failed:
        res["parse_status"] = "inference_failure"
        return res
    if not isinstance(raw_output, str) or not raw_output.strip():
        res["parse_status"] = "empty_output"
        return res
    # decision span = before Judgment basis section
    m_basis = _BASIS_SPLIT_RE.search(raw_output)
    if m_basis and m_basis.start() > 5:
        decision_raw = raw_output[:m_basis.start()].strip()
        basis = raw_output[m_basis.end():].strip()
        res["basis_span"] = basis
    else:
        decision_raw = raw_output.strip()
        basis = ""
    cleaned, removed = _strip_dte_header(decision_raw)
    res["header_removed"] = removed
    res["decision_span"] = decision_raw
    res["decision_text_for_display"] = cleaned[:1200]
    # collect all matches with positions; ignore conditionals
    matches = []
    for name, rx in _NEG_PATTERNS:
        for m in rx.finditer(cleaned):
            ctx = _conditional_context(cleaned, m.start(), m.end())
            item = {"polarity": "negative", "rule": name, "start": m.start(), "end": m.end(),
                    "text": m.group(0), "context": cleaned[max(0, m.start() - 50):m.end() + 50]}
            if ctx:
                item["ignored_reason"] = ctx; res["ignored_conditionals"].append(item)
            else:
                matches.append(item)
    for name, rx in _POS_PATTERNS:
        for m in rx.finditer(cleaned):
            ctx = _conditional_context(cleaned, m.start(), m.end())
            item = {"polarity": "positive", "rule": name, "start": m.start(), "end": m.end(),
                    "text": m.group(0), "context": cleaned[max(0, m.start() - 50):m.end() + 50]}
            if ctx:
                item["ignored_reason"] = ctx; res["ignored_conditionals"].append(item)
            else:
                matches.append(item)
    # fallback: leading yes/no if no explicit pattern
    if not matches and cleaned:
        lead = cleaned[:120].strip().lower()
        if re.match(r"^(?:yes|yeah|correct|indeed)\b", lead) and any(k in cleaned.lower() for k in ("tamper", "manipulat", "edit", "modif", "forg")):
            matches.append({"polarity": "positive", "rule": "lead_yes_fallback", "start": 0, "end": min(3, len(cleaned)),
                            "text": cleaned[:3], "context": cleaned[:120]})
        elif re.match(r"^(?:no|nope|negative)\b", lead) and any(k in cleaned.lower() for k in ("tamper", "manipulat", "edit", "modif", "forg", "authentic")):
            matches.append({"polarity": "negative", "rule": "lead_no_fallback", "start": 0, "end": min(2, len(cleaned)),
                            "text": cleaned[:2], "context": cleaned[:120]})
    # dedupe overlapping same polarity (prefer longest at same start/inside span)
    matches.sort(key=lambda x: (x["start"], -(x["end"] - x["start"]), 0 if x["polarity"] == "negative" else 1))
    dedup = []
    for m in matches:
        if any(d["polarity"] == m["polarity"] and d["start"] <= m["start"] and m["end"] <= d["end"] for d in dedup):
            continue
        if any(d["polarity"] == m["polarity"] and abs(d["start"] - m["start"]) <= 1 for d in dedup):
            continue
        dedup.append(m)
    matches = sorted(dedup, key=lambda x: (x["start"], -(x["end"] - x["start"]), 0 if x["polarity"] == "negative" else 1))
    # suppress opposite-polarity matches fully contained inside a longer explicit match
    filtered = []
    for m in matches:
        contained = False
        for other in matches:
            if other is m: continue
            if other["polarity"] != m["polarity"] and other["start"] <= m["start"] and m["end"] <= other["end"]:
                contained = True; break
        if not contained:
            filtered.append(m)
    matches = sorted(filtered, key=lambda x: (x["start"], 0 if x["polarity"] == "negative" else 1))
    pos = [m for m in matches if m["polarity"] == "positive"]
    neg = [m for m in matches if m["polarity"] == "negative"]
    res["positive_match_n"] = len(pos); res["negative_match_n"] = len(neg)
    res["first_positive_text"] = pos[0]["context"] if pos else None
    res["first_negative_text"] = neg[0]["context"] if neg else None
    res["matched_snippets"] = [{"polarity": m["polarity"], "rule": m["rule"], "text": m["text"],
                                "context": m["context"]} for m in matches[:10]]
    # polarity presence in decision vs whole raw
    full_low = (raw_output or "").lower()
    def _basis_has_assertion(basis_text, polarity):
        pats = _POS_PATTERNS if polarity == "positive" else _NEG_PATTERNS
        cue = re.compile(r"\b(?:no|not|without|suggest|suggests|suggesting|indicate|indicates|indicating|might|could|if|whether|would|unlikely|absence|lack|unclear|uncertain|possible|possibly|appears?\s+to|seems?\s+to|potential|potentially)\b", re.I)
        for _, rx in pats:
            for m in rx.finditer(basis_text or ""):
                pre = (basis_text or "")[max(0, m.start() - 75):m.start()]
                if cue.search(pre):
                    continue
                return True
        return False
    if pos and neg:
        res["contradiction_flag"] = True
    elif pos and not neg:
        if _basis_has_assertion(basis, "negative"):
            res["contradiction_flag"] = True
    elif neg and not pos:
        if _basis_has_assertion(basis, "positive"):
            res["contradiction_flag"] = True
    if not matches:
        res["parse_status"] = "unparseable_no_explicit_judgment"
        return res
    first = matches[0]
    if first["polarity"] == "positive":
        res["dte_tamper_status"] = "tampered"
        res["unified_overall"] = "Fake"
        res["dte_local_text"] = "Tampered"
        res["parse_status"] = "ok"
    else:
        res["dte_tamper_status"] = "not_tampered"
        res["unified_overall"] = "Real"
        res["dte_local_text"] = "Not tampered"
        res["parse_status"] = "ok"
    res["parse_rule"] = first["rule"]
    res["parse_rule_polarity"] = first["polarity"]
    return res


# ---------------- generic text diagnostics / explanation proxies ----------------
_SAFE_NONASCII_PUNCT = set("‘’“”–—…•·°×±→←↑↓")
_OBJECT_TERMS = re.compile(
    r"\b(?:person|people|man|woman|boy|girl|child|face|eye|eyes|eyebrow|eyebrows|nose|mouth|lip|lips|hair|hand|hands|skin|body|head|arm|leg|ear|teeth|tooth|"
    r"building|buildings|house|car|cars|vehicle|road|street|tree|trees|animal|animals|dog|cat|bird|horse|fish|flower|flowers|plant|plants|food|shirt|dress|shoe|shoes|bag|"
    r"text|texts|word|words|letter|letters|sign|signs|logo|document|paper|screen|phone|computer|object|objects|item|items|background|foreground|sky|water|mountain|cloud|fence|window|door|table|chair|robot|product|bottle|cup|book|poster|ticket|receipt|frame)\b", re.I)
_SPATIAL_TERMS = re.compile(
    r"\b(?:left|right|top|bottom|upper|lower|center|central|middle|corner|quadrant|side|edge|edges|border|foreground|background|behind|front|near|around|beside|above|below|between|located|location|position|area|region|part|portion|frame|upper-left|upper-right|lower-left|lower-right|center-left|center-right|top-left|top-right|bottom-left|bottom-right)\b", re.I)
_EVIDENCE_TERMS = re.compile(
    r"\b(?:light|lights|lighting|shadow|shadows|texture|textures|edge|edges|boundary|blur|blurry|blurriness|artifact|artifacts|inconsistent|inconsistency|inconsistencies|distortion|distorted|perspective|reflection|reflections|proportion|proportions|scale|noise|noisy|compression|transition|transitions|semantic|semantics|skin|pixel|pixels|misalign|misaligned|smooth|smoother|sharp|sharpness|color|colors|colour|brightness|contrast|repetition|repetitive|geometry|geometric|natural|unnatural|seam|seams|blend|blending|ghost|halo|resolution|grain|gradient|alignment|shape|size|angle)\b", re.I)


def text_diagnostics(raw: str, *, generated_tokens: int | None = None,
                     max_new_tokens: int | None = None, eos_generated: bool | None = None):
    s = "" if raw is None else str(raw)
    abn = []
    for ch in s:
        o = ord(ch)
        if o < 32 and ch not in "\n\r\t":
            abn.append({"char": repr(ch), "codepoint": f"U+{o:04X}", "kind": "control"})
        elif o > 127 and ch not in _SAFE_NONASCII_PUNCT:
            abn.append({"char": ch, "codepoint": f"U+{o:04X}", "kind": "non_ascii"})
    words = re.findall(r"[A-Za-z0-9]+", s.lower())
    c8 = collections.Counter(tuple(words[i:i + 8]) for i in range(max(0, len(words) - 7)))
    max8 = max(c8.values()) if c8 else 0
    max_run = 0; cur = 1
    for i in range(1, len(s)):
        if s[i] == s[i - 1]:
            cur += 1; max_run = max(max_run, cur)
        else:
            cur = 1
    long_phrase = bool(re.search(r"(.{10,80}?)\1{2,}", s))
    rep = bool(max8 >= 3 or max_run >= 12 or long_phrase)
    return {
        "abnormal_char_flag": bool(abn), "abnormal_char_count": len(abn),
        "abnormal_chars": abn[:20],
        "non_ascii_codepoints": sorted({f"U+{ord(c):04X}" for c in s if ord(c) > 127}),
        "repetition_flag": rep, "repetition_max_8gram_count": int(max8),
        "repetition_max_char_run": int(max(max_run, 1)),
        "repetition_long_phrase_3x": long_phrase,
        "reached_max_new_tokens": bool(generated_tokens is not None and max_new_tokens is not None
                                       and generated_tokens >= max_new_tokens and not bool(eos_generated)),
        "generated_tokens": generated_tokens, "max_new_tokens": max_new_tokens,
        "eos_generated": eos_generated,
        "word_count": len(words), "char_count": len(s),
        "normalized_text": re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", s.lower())).strip(),
    }


def explanation_proxy_metrics(raw_output: str, parsed: dict | None = None):
    """Rule-based explanation-quality proxies (explicitly NOT human correctness).
    Uses decision text + basis section minus official question/template headers."""
    parsed = parsed or {}
    raw = "" if raw_output is None else str(raw_output)
    decision = parsed.get("decision_span")
    basis = parsed.get("basis_span")
    if decision is None:
        m = _BASIS_SPLIT_RE.search(raw)
        decision = raw[:m.start()].strip() if m and m.start() > 5 else raw.strip()
        basis = raw[m.end():].strip() if m and m.start() > 5 else ""
    cleaned, _ = _strip_dte_header(decision or "")
    # remove the first explicit decision sentence for residual explanation
    residual_dec = cleaned
    for pat in (r"^\s*(?:the\s+)?(?:picture|image|photo|it)\s+(?:has|have|was|were|is|are)\s+(?:not\s+)?(?:been\s+)?(?:tampered(?:\s+with)?|manipulated|modified|edited|altered|forged)[^.\n]*[\.\n]?\s*",
                r"^\s*(?:no|yes)\b[^.\n]*[\.\n]?\s*"):
        residual_dec = re.sub(pat, "", residual_dec, count=1, flags=re.I)
    expl_text = (residual_dec or "") + "\n" + (basis or "")
    expl_text = expl_text.strip()
    expl_words = re.findall(r"[A-Za-z0-9]+", expl_text)
    decision_words = re.findall(r"[A-Za-z0-9]+", cleaned or "")
    # label-only heuristic: nothing beyond decision/template headers or <6 substantive words
    label_only = bool(len(expl_words) < 6 or len(re.sub(r"[^A-Za-z0-9]+", "", expl_text)) < 25)
    valid_explanation = bool(not label_only and len(expl_words) >= 6)
    obj_terms = sorted({m.group(0).lower() for m in _OBJECT_TERMS.finditer(expl_text)})
    spatial_terms = sorted({m.group(0).lower() for m in _SPATIAL_TERMS.finditer(expl_text)})
    evidence_terms = sorted({m.group(0).lower() for m in _EVIDENCE_TERMS.finditer(expl_text)})
    # contradiction is defined by the versioned parser (decision span opposite
    # polarities or explicit non-hedged basis assertion), not naive substring scan
    contradiction_full = bool(parsed.get("contradiction_flag"))
    return {
        "explanation_text_for_proxy": expl_text[:4000],
        "explanation_chars": len(expl_text),
        "explanation_words": len(expl_words),
        "decision_words": len(decision_words),
        "valid_explanation_rule": valid_explanation,
        "label_only_rule": label_only,
        "object_mention_proxy": bool(obj_terms),
        "object_terms_proxy": obj_terms[:20],
        "spatial_location_proxy": bool(spatial_terms),
        "spatial_terms_proxy": spatial_terms[:20],
        "specific_evidence_proxy": bool(evidence_terms),
        "evidence_terms_proxy": evidence_terms[:25],
        "detection_explanation_contradiction": contradiction_full,
        "proxy_note": "rule-based textual proxy only; NOT human explanation correctness; not used to alter official labels",
    }


# ---------------- mask / localization metrics ----------------
def bbox_iou(left, right) -> float:
    ly1, lx1, ly2, lx2 = (float(v) for v in left)
    ry1, rx1, ry2, rx2 = (float(v) for v in right)
    inter = (max(0.0, min(ly2, ry2) - max(ly1, ry1))
             * max(0.0, min(lx2, rx2) - max(lx1, rx1)))
    union = ((ly2 - ly1) * (lx2 - lx1) + (ry2 - ry1) * (rx2 - rx1) - inter)
    return inter / union if union > 0 else 0.0


def mask_eval(pred_mask_path, truth: dict):
    """Compare a J binary predicted mask PNG to frozen GT mask. Returns zero-
    imputed metrics when missing/empty/failed; status valid_nonempty_mask vs empty etc.
    Uses same bbox_iou / GT mask definitions as frozen benchmark2000 protocol."""
    import numpy as np
    from PIL import Image
    out = {
        "mask_path": str(pred_mask_path) if pred_mask_path else None,
        "pred_mask_exists": bool(pred_mask_path and Path(pred_mask_path).exists()),
        "pred_size_matches_original": None, "pred_size": None, "original_size": None,
        "predicted_any": False, "valid_nonempty_mask": False,
        "pred_area_px": 0, "pred_area_ratio": 0.0,
        "pred_bbox_px": None, "pred_bbox_norm_1000": None,
        "truth_bbox_px": None, "iou_bbox": 0.0, "iou_mask": 0.0,
        "hit_bbox": False, "hit_mask": False,
        "pixel_tp": 0, "pixel_fp": 0, "pixel_fn": 0,
        "pixel_precision": 0.0, "pixel_recall": 0.0, "pixel_f1": 0.0,
        "mask_status_detail": None,
    }
    orig_path = DATA / truth.get("image", "")
    mask_rel = truth.get("mask_rel")
    if not orig_path.exists():
        out["mask_status_detail"] = "original_image_missing"; return out
    with Image.open(orig_path) as im:
        orig_w, orig_h = im.size
    out["original_size"] = [orig_w, orig_h]
    if not mask_rel:
        out["mask_status_detail"] = "no_gt_mask"; return out
    gt_path = DATA / mask_rel
    if not gt_path.exists():
        out["mask_status_detail"] = "gt_mask_missing"; return out
    with Image.open(gt_path) as gm:
        gm = gm.convert("L")
        if gm.size != (orig_w, orig_h):
            gm = gm.resize((orig_w, orig_h), Image.NEAREST)
        gt = np.asarray(gm) > 0
    ys, xs = np.where(gt)
    truth_bbox = [int(ys.min()), int(xs.min()), int(ys.max()) + 1, int(xs.max()) + 1] if len(ys) else None
    out["truth_bbox_px"] = truth_bbox
    if not (pred_mask_path and Path(pred_mask_path).exists()):
        out["mask_status_detail"] = "mask_file_missing"; return out
    with Image.open(pred_mask_path) as pm:
        out["pred_size"] = list(pm.size)
        out["pred_size_matches_original"] = tuple(pm.size) == (orig_w, orig_h)
        arr = np.asarray(pm.convert("L")) > 0
    if arr.shape != (orig_h, orig_w):
        out["mask_status_detail"] = "size_mismatch"; return out
    pred = arr
    out["pred_area_px"] = int(pred.sum())
    out["pred_area_ratio"] = float(pred.sum()) / float(orig_h * orig_w)
    out["predicted_any"] = bool(pred.any())
    out["valid_nonempty_mask"] = bool(pred.any())
    if not pred.any():
        out["mask_status_detail"] = "empty_mask"; return out
    ys, xs = np.where(pred)
    pbox = [int(ys.min()), int(xs.min()), int(ys.max()) + 1, int(xs.max()) + 1]
    out["pred_bbox_px"] = pbox
    out["pred_bbox_norm_1000"] = [
        int(round(pbox[0] / orig_h * 1000)), int(round(pbox[1] / orig_w * 1000)),
        int(round(pbox[2] / orig_h * 1000)), int(round(pbox[3] / orig_w * 1000))]
    if truth_bbox:
        out["iou_bbox"] = float(bbox_iou(pbox, truth_bbox))
        inter = int((pred & gt).sum()); union = int((pred | gt).sum())
        out["iou_mask"] = float(inter / union) if union else 0.0
        out["hit_bbox"] = bool(out["iou_bbox"] >= 0.1)
        out["hit_mask"] = bool(out["iou_mask"] >= 0.1)
    tp = int((pred & gt).sum()); fp = int((pred & ~gt).sum()); fn = int((~pred & gt).sum())
    out["pixel_tp"] = tp; out["pixel_fp"] = fp; out["pixel_fn"] = fn
    p = tp / (tp + fp) if (tp + fp) else 0.0
    r = tp / (tp + fn) if (tp + fn) else 0.0
    out["pixel_precision"] = float(p); out["pixel_recall"] = float(r)
    out["pixel_f1"] = float(2 * p * r / (p + r)) if (p + r) else 0.0
    out["mask_status_detail"] = "valid_nonempty_mask"
    return out


def route_analysis(parsed: dict, raw_output: str):
    official_skip = bool(isinstance(raw_output, str) and OFFICIAL_SKIP_SUBSTRING in raw_output)
    status = parsed.get("dte_tamper_status")
    if official_skip and status == "not_tampered":
        mismatch = "consistent_skip_negative"
    elif official_skip and status == "tampered":
        mismatch = "skip_but_text_positive"
    elif official_skip and status not in ("not_tampered", "tampered"):
        mismatch = "skip_unparseable"
    elif (not official_skip) and status == "not_tampered":
        mismatch = "entered_but_text_negative"
    elif (not official_skip) and status == "tampered":
        mismatch = "consistent_enter_positive"
    else:
        mismatch = "entered_unparseable"
    return {
        "official_skip_substring_present": official_skip,
        "official_skip_substring": OFFICIAL_SKIP_SUBSTRING,
        "route_action": "skip_localization" if official_skip else "run_localization",
        "route_mismatch_type": mismatch,
        "natural_language_negative_without_official_phrase": bool((not official_skip) and status == "not_tampered"),
        "skip_but_text_positive": bool(official_skip and status == "tampered"),
    }


# ---------------- record/progress loaders ----------------
def _read_jsonl(path):
    out = []
    p = Path(path)
    if not p.exists():
        return out
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except Exception:
                pass
    return out


def load_records(kind: str):
    """kind in {'detection','localization'}; returns (by_sid, batch_status)."""
    recs = {}; status = {}
    base = DET_BATCHES if kind == "detection" else LOC_BATCHES
    for b in range(1, 101):
        d = base / f"batch{b:03d}"
        rows = []
        if (d / "records.json").exists():
            x = jload(d / "records.json", None)
            if isinstance(x, list): rows = x
        if not rows:
            rows = _read_jsonl(d / "records.jsonl")
        seen = set(); clean = []
        for r in rows:
            if isinstance(r, dict) and r.get("sample_id") and r["sample_id"] not in seen:
                seen.add(r["sample_id"]); clean.append(r)
        for r in clean:
            recs[r["sample_id"]] = r
        done = jload(d / "batch_done.json", {}) or {}
        meta = jload(d / "run_meta.json", {}) or {}
        status[b] = {
            "records": len(clean),
            "done": bool(done.get("done")),
            "wall_s": meta.get("batch_wall_s"),
            "completed_at": done.get("finished_at"),
        }
    return recs, status


def _gpu_disk():
    gpu = {}
    try:
        out = subprocess.check_output(["nvidia-smi", "--query-gpu=memory.used,memory.total,utilization.gpu",
                                       "--format=csv,noheader,nounits"], text=True, timeout=10).strip().splitlines()[0]
        parts = [x.strip() for x in out.split(",")]
        gpu = {"mem_used_mb": float(parts[0]), "mem_total_mb": float(parts[1]), "util_gpu": float(parts[2])}
    except Exception as exc:  # noqa: BLE001
        gpu = {"error": str(exc)}
    try:
        stt = os.statvfs("/root/autodl-tmp")
        disk = {"free_gb": round(stt.f_bavail * stt.f_frsize / (1024 ** 3), 2),
                "total_gb": round(stt.f_blocks * stt.f_frsize / (1024 ** 3), 2)}
    except Exception as exc:  # noqa: BLE001
        disk = {"error": str(exc)}
    return gpu, disk


def update_progress(phase=None, status=None, current_batch=None, event="batch", extra=None,
                    write_html=True):
    """Read detection/localization records and atomically update shared
    progress.json / progress.txt / progress.html / progress.jsonl / state.json."""
    fh = (EXP / "progress.lock").open("w")
    try:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        state = jload(EXP / "state.json", {}) or {}
        if phase is not None: state["phase"] = phase
        if status is not None: state["status"] = status
        if current_batch is not None: state["current_batch"] = current_batch
        if state.get("status") == "running":
            state["paused_reason"] = None
        state["updated_at"] = ts()
        det_recs, det_bstat = load_records("detection")
        loc_recs, loc_bstat = load_records("localization")
        n_det = len(det_recs)
        det_batches_done = sum(1 for b, x in det_bstat.items() if x["done"])
        loc_skipped = 0; loc_need = 0; loc_done = 0; loc_pending = 0
        loc_status = collections.Counter()
        dte_fail = dte_unparse = det_expl_valid = det_label_only = 0
        det_trunc = det_abn = det_rep = 0
        elapsed_det = 0.0; elapsed_loc = 0.0
        for sid, r in det_recs.items():
            p = r.get("parsed") or {}
            if p.get("inference_failed"):
                dte_fail += 1
            if p.get("unified_overall") == UNPARSEABLE and not p.get("inference_failed"):
                dte_unparse += 1
            if (r.get("explanation_proxy") or {}).get("valid_explanation_rule"):
                det_expl_valid += 1
            if (r.get("explanation_proxy") or {}).get("label_only_rule"):
                det_label_only += 1
            diag = r.get("diagnostics") or {}
            if diag.get("abnormal_char_flag"): det_abn += 1
            if diag.get("repetition_flag"): det_rep += 1
            if diag.get("reached_max_new_tokens"): det_trunc += 1
            if isinstance(r.get("elapsed_s"), (int, float)):
                elapsed_det += float(r["elapsed_s"])
            if (r.get("route") or {}).get("official_skip_substring_present"):
                loc_skipped += 1
            else:
                loc_need += 1
                lr = loc_recs.get(sid)
                if lr and lr.get("status") not in (None, "pending", "not_started"):
                    loc_done += 1
                else:
                    loc_pending += 1
        for sid, lr in loc_recs.items():
            st = lr.get("status")
            loc_status[str(st)] += 1
            if isinstance(lr.get("elapsed_s"), (int, float)):
                elapsed_loc += float(lr["elapsed_s"])
        loc_batches_done = sum(1 for b, x in loc_bstat.items() if x["done"])
        # throughput/ETA
        det_walls = [float(x["wall_s"]) for x in det_bstat.values() if x["done"] and isinstance(x.get("wall_s"), (int, float))]
        det_wall_sum = sum(det_walls)
        mean_det_elapsed = elapsed_det / n_det if n_det else None
        eta_det_h = ((2000 - n_det) * mean_det_elapsed / 3600.0) if mean_det_elapsed is not None else None
        loc_el = [float(lr["elapsed_s"]) for lr in loc_recs.values() if isinstance(lr.get("elapsed_s"), (int, float))]
        mean_loc_elapsed = (sum(loc_el) / len(loc_el)) if loc_el else None
        eta_loc_h = (loc_pending * mean_loc_elapsed / 3600.0) if mean_loc_elapsed is not None else None
        gpu, disk = _gpu_disk()
        snap = {
            "schema": "benchmark2000_j_progress_14203/1",
            "updated_at": ts(), "group": "J_fakeshield",
            "phase": state.get("phase"), "status": state.get("status", "initialized"),
            "current_batch": state.get("current_batch"),
            "detection_batches_done": det_batches_done, "detection_batches_total": 100,
            "detection_completed": n_det, "detection_total": 2000,
            "detection_percent": round(n_det / 2000 * 100.0, 2),
            "detection_failures": dte_fail, "detection_unparseable": dte_unparse,
            "detection_valid_explanation_proxy": det_expl_valid,
            "detection_label_only_proxy": det_label_only,
            "detection_abnormal_char": det_abn, "detection_repetition": det_rep,
            "detection_truncated": det_trunc,
            "detection_elapsed_sum_s": round(elapsed_det, 3),
            "detection_mean_image_elapsed_s": round(mean_det_elapsed, 4) if mean_det_elapsed is not None else None,
            "detection_batch_wall_s_sum": round(det_wall_sum, 3),
            "detection_throughput_img_per_h_from_batch_wall": (round(n_det * 3600.0 / det_wall_sum, 2)
                                                               if det_wall_sum else None),
            "detection_eta_remaining_hours": round(eta_det_h, 2) if eta_det_h is not None else None,
            "localization_total_needed": loc_need,
            "localization_skipped_official_not_tampered": loc_skipped,
            "localization_processed": loc_done, "localization_pending": loc_pending,
            "localization_batches_done": loc_batches_done, "localization_batches_total": 100,
            "localization_status_counts": dict(loc_status),
            "localization_failure_total": sum(v for k, v in loc_status.items() if k in ("localization_inference_failed", "postprocess_failed", "no_seg_no_valid_seg", "empty_mask")),
            "localization_elapsed_sum_s": round(elapsed_loc, 3),
            "localization_mean_image_elapsed_s": round(mean_loc_elapsed, 4) if mean_loc_elapsed is not None else None,
            "localization_eta_remaining_hours": round(eta_loc_h, 2) if eta_loc_h is not None else None,
            "detection_batches": det_bstat,
            "localization_batches": loc_bstat,
            "gpu": gpu, "disk": disk,
            "paused_reason": state.get("paused_reason"),
            "last_event": extra or {},
        }
        jwrite(EXP / "progress.json", snap)
        lines = [
            f"benchmark2000 J FakeShield progress @ {snap['updated_at']}",
            f"phase={snap['phase']} status={snap['status']} current_batch={snap['current_batch']}",
            f"detection_completed={n_det}/2000 batches={det_batches_done}/100 failures={dte_fail} unparseable={dte_unparse} "
            f"explanation_valid_proxy={det_expl_valid} label_only_proxy={det_label_only} abnormal={det_abn} repetition={det_rep} truncated={det_trunc}",
            f"localization_skipped_official={loc_skipped} need={loc_need} processed={loc_done} pending={loc_pending} statuses={dict(loc_status)}",
            f"det_mean_s={snap['detection_mean_image_elapsed_s']} det_throughput_img_h={snap['detection_throughput_img_per_h_from_batch_wall']} det_eta_h={snap['detection_eta_remaining_hours']}",
            f"loc_mean_s={snap['localization_mean_image_elapsed_s']} loc_eta_h={snap['localization_eta_remaining_hours']}",
            f"gpu={gpu} disk={disk} paused_reason={snap['paused_reason']}",
        ]
        (EXP / "progress.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        with (EXP / "progress.jsonl").open("a", encoding="utf-8") as lf:
            lf.write(json.dumps({"ts": ts(), "event": event, "phase": snap["phase"], "status": snap["status"],
                                 "detection_completed": n_det, "detection_batches_done": det_batches_done,
                                 "localization_skipped_official": loc_skipped, "localization_processed": loc_done,
                                 "localization_pending": loc_pending,
                                 "extra": extra or {}}, ensure_ascii=False) + "\n")
        if write_html:
            det_rows = "".join(
                f"<tr><td>{b:03d}</td><td>{x['records']}/20</td><td>{x['done']}</td><td>{x['wall_s']}</td></tr>"
                for b, x in sorted(det_bstat.items()))
            loc_rows = "".join(
                f"<tr><td>{b:03d}</td><td>{x['records']}/20</td><td>{x['done']}</td><td>{x['wall_s']}</td></tr>"
                for b, x in sorted(loc_bstat.items()) if x["records"] or x["done"])
            html = f"""<!doctype html><meta charset=utf-8><title>J group progress</title>
<style>body{{font-family:system-ui;margin:20px}}table{{border-collapse:collapse;margin-bottom:20px}}td,th{{border:1px solid #ccc;padding:4px 8px}}</style>
<h1>§14.203 J FakeShield进度</h1>
<p>phase={snap['phase']} status={snap['status']} current_batch={snap['current_batch']}</p>
<p>检测 {n_det}/2000（批 {det_batches_done}/100，失败 {dte_fail}，UNPARSEABLE {dte_unparse}）；定位跳过 {loc_skipped} / 需定位 {loc_need} / 已处理 {loc_done} / 待处理 {loc_pending}；状态 {dict(loc_status)}</p>
<p>CPU? GPU={gpu} 磁盘={disk} 检测吞吐={snap['detection_throughput_img_per_h_from_batch_wall']}图/h 检测ETA={snap['detection_eta_remaining_hours']}h 定位ETA={snap['localization_eta_remaining_hours']}h</p>
<h2>检测批次</h2><table><tr><th>batch</th><th>records</th><th>done</th><th>wall_s</th></tr>{det_rows}</table>
<h2>定位批次</h2><table><tr><th>batch</th><th>records</th><th>done</th><th>wall_s</th></tr>{loc_rows}</table>"""
            (EXP / "progress.html").write_text(html, encoding="utf-8")
        state["last_snapshot"] = {"ts": ts(), "phase": snap["phase"],
                                  "detection_completed": n_det, "localization_processed": loc_done}
        jwrite(EXP / "state.json", state)
        return snap
    finally:
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
        finally:
            fh.close()
