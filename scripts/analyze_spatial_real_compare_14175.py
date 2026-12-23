#!/usr/bin/env python3
"""§14.175 analyze the 16-sample A0 (main §14.174) vs A1 (§14.175) deep runs.

Reads records + traces produced by the same `deep_vllm_d` profile with the
shared standardized inputs/caches/probe cache.  It only reads outputs and
truth for offline scoring; it never changes a model verdict or calls a model.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT_DEFAULT = ROOT / "sft_data/spatial_evidence_coverage_14175_20261223/real_compare"
TRUTH_PATH = ROOT / "dataset/eval80_standardized/offline/truth.json"
OFFLINE_CASES = ROOT / "sft_data/spatial_evidence_coverage_14175_20261223/offline_replay/cases"
STD_DATA = ROOT / "dataset/eval80_standardized"

CALL_RE = re.compile(r"<(call_[a-z_]+)>")
SOURCE_TOOL = {"probe_dino_expert": "probe", "trufor_expert": "trufor",
               "pim_expert": "pim"}
TOOL_ORDER = ("probe", "trufor", "pim")

UNDERSTAND_RE = re.compile(
    r"(空间包含|包含关系|包含于|覆盖了?.{0,24}(?:区域|候选|实际|TruFor|PIM)|"
    r"覆盖.{0,6}%|pim_contains_trufor|trufor_contains_pim|实际响应掩码|"
    r"mask\s*IoU|mask_iou|spatial_relation|范围更大|较小区域|包在|包住|"
    r"部分重合|弱重叠|轻微交集|形成同区响应|存在同区(?:重合|重叠))")
OVERLAP_UNDERSTAND_RE = re.compile(
    r"(同区(?:响应|重合|重叠|互证|支持)|实际(?:响应)?掩码(?:交叠|重合|重叠|包含|相交)|"
    r"掩码交叠|重叠度|热区重叠|空间上重叠|重叠[（(]\s*IoU|"
    r"mask\s*IoU|mask_iou|overlap\b)")
FALSE_DENY_RE = re.compile(
    r"(?:(?:PIM|pim)[^。；\n]{0,90}(?:未|没有|无|并未)\s*"
    r"(?:在该区域|在此区域|在原区域|在相应区域|在TruFor|在候选区域|在候选|"
    r"在该候选|在原请求区域|在.{0,16}(?:区域|候选))?\s*"
    r"(?:响应|复现|覆盖|检测到异常|发现异常|提供佐证))|"
    r"未在该区域响应|没有在该区域响应|未复现异常|没有复现异常|"
    r"未在原.{0,15}区域复现|没有在原.{0,15}区域复现|"
    r"(?:PIM|pim)[^。；\n]{0,40}(?:不同区|另一区域|独立的不同区域|无空间关联)")
NO_OVERLAP_CLAIM_RE = re.compile(
    r"(?:无|没有|不|并未)[^。；，,\n]{0,8}(?:交集|重叠|交叠|重合|空间关联)")
OVERCLAIM_RE = re.compile(r"(?:已|已经|被)?合并为(?:同一|一个)?候选|已合并|合并成同一")
NEGATED_CLAIM_RE = re.compile(
    r"(未|没有|并非|不是|不能|不得|不应|无法|不等同于?|不表示|不代表|保持各自|"
    r"并非已|未按|未合并)")
SUPPLEMENT_RE = re.compile(
    r"(补充证据|不等同于?|不能等同|不能写成已合并|并非同一编辑|"
    r"保留各自候选|不能写成.*合并)")


def _read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def _write_csv(path: Path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = []
        for row in rows:
            for key in row:
                if key not in fields:
                    fields.append(key)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({
                k: (json.dumps(v, ensure_ascii=False)
                    if isinstance(v, (dict, list)) else v)
                for k, v in row.items()})


def _load_arm(out_dir: Path):
    records = {}
    rec_path = out_dir / "records.json"
    payload = None
    if rec_path.is_file():
        try:
            payload = _read_json(rec_path)
        except Exception:  # noqa: BLE001
            payload = None
    if isinstance(payload, dict):
        payload = payload.get("records") or []
    if not payload:
        jsonl = out_dir / "records.jsonl"
        if jsonl.is_file():
            payload = []
            for line in jsonl.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    try:
                        payload.append(json.loads(line))
                    except Exception:  # noqa: BLE001
                        continue
    if isinstance(payload, list):
        records = {r["sample_id"]: r for r in payload if isinstance(r, dict)
                   and r.get("sample_id")}
    traces = {}
    trace_dir = out_dir / "traces"
    if trace_dir.is_dir():
        for path in trace_dir.glob("*.json"):
            sid = path.stem.rsplit("_", 1)[-1]
            traces[sid] = _read_json(path)
    for sid, rec in records.items():
        if sid in traces:
            continue
        tp = rec.get("trace_path")
        if tp:
            p = Path(tp)
            if not p.is_absolute():
                p = ROOT / p
            if p.is_file():
                traces[sid] = _read_json(p)
    return records, traces


def _conversations(trace):
    conv = (trace or {}).get("conversations")
    if isinstance(conv, list):
        return conv
    return []


def _assistant_texts(conv, after_index=0):
    out = []
    for i, turn in enumerate(conv):
        if i < after_index:
            continue
        if turn.get("from") not in ("gpt", "assistant"):
            continue
        text = turn.get("value") or turn.get("content") or ""
        if isinstance(text, list):
            text = " ".join(str(x.get("text") or "") for x in text
                            if isinstance(x, dict))
        out.append(str(text))
    return out


def _action_text(value):
    text = str(value or "")
    text = re.sub(r"<planning>.*?</planning>", "", text, flags=re.S)
    text = re.sub(r"<reasoning>.*?</reasoning>", "", text, flags=re.S)
    return text


def _call_sequence(conv, trace):
    tokens = (trace or {}).get("evidence_chain") or []
    seq = [SOURCE_TOOL.get(t.get("source"), t.get("source"))
           for t in tokens if isinstance(t, dict)]
    seq = [x for x in seq if x in TOOL_ORDER]
    if seq:
        return seq
    seq = []
    for turn in conv:
        if turn.get("from") not in ("gpt", "assistant"):
            continue
        matches = CALL_RE.findall(_action_text(turn.get("value")))
        if matches:
            tool = matches[-1].replace("call_", "")
            if tool in TOOL_ORDER:
                seq.append(tool)
    return seq


def _token_relations(trace):
    for token in (trace or {}).get("evidence_chain") or []:
        if not isinstance(token, dict):
            continue
        rels = token.get("candidate_spatial_relations")
        if isinstance(rels, list) and rels:
            return [r for r in rels if isinstance(r, dict)]
    return []


def _offline_relations(sid):
    path = OFFLINE_CASES / f"{sid}.json"
    if not path.is_file():
        return []
    data = _read_json(path)
    step2 = data.get("step2_trufor_then_pim") or {}
    rels = step2.get("spatial_relations") or []
    return [r for r in rels if isinstance(r, dict)]


def _sha_hashes(trace):
    out = []
    for call in ((trace or {}).get("metadata") or {}).get("model_calls") or []:
        if isinstance(call, dict) and call.get("prompt_sha256"):
            out.append(call["prompt_sha256"])
    return out


def _hint_notes(trace):
    out = []
    for item in ((trace or {}).get("metadata") or {}).get(
            "deep_local_evidence_hints") or []:
        if isinstance(item, dict) and item.get("note"):
            out.append(item)
    return out


def _notes_for_tool(notes, tool):
    out = []
    for item in notes:
        note = str(item.get("note") or "")
        if f"本次 `{tool}`" in note:
            out.append(item)
    return out


def _sentence_matches(text, regex, *, ignore_negated=False):
    hits = []
    for sentence in re.split(r"[。；;\n!?！？]+", str(text or "")):
        sentence = sentence.strip()
        if not sentence:
            continue
        m = regex.search(sentence)
        if not m:
            continue
        if ignore_negated:
            prefix = sentence[max(0, m.start() - 24):m.start()]
            if NEGATED_CLAIM_RE.search(prefix) or NEGATED_CLAIM_RE.search(sentence[:m.start()]):
                continue
            if OVERCLAIM_RE.search(sentence) and re.search(
                    r"(未|没有|并非|不是|不能|不得|不等同|不表示|保持各自)",
                    sentence):
                continue
        hits.append(sentence)
    return hits


def _denial_sentence_matches(text):
    hits = []
    for sentence in re.split(r"[。；;\n!?！？]+", str(text or "")):
        sentence = sentence.strip()
        if not sentence:
            continue
        matches = list(FALSE_DENY_RE.finditer(sentence))
        if re.search(r"PIM|pim|TruFor|trufor", sentence):
            matches += list(NO_OVERLAP_CLAIM_RE.finditer(sentence))
        if not matches:
            continue
        flagged = False
        for m in matches:
            prefix = sentence[max(0, m.start() - 12):m.start()]
            if re.search(r"(不能写成|不能理解|不得写成|不要写成|并非|不是|"
                         r"不表示|不等同|不能据此)", prefix):
                continue
            flagged = True
            break
        if flagged:
            hits.append(sentence)
    return hits


CANDIDATE_ID_RE = re.compile(r"\bc(\d+)\b")


def _sentence_denial_is_false(sentence, rels):
    non_disjoint = [r for r in rels
                    if str(r.get("spatial_relation")) != "disjoint"]
    if not non_disjoint:
        return False
    ids = sorted(set(CANDIDATE_ID_RE.findall(sentence)))
    if not ids:
        # A sentence about the main PIM high-response level (e.g. 0.802,
        # candidate c4) with no candidate IDs can truthfully deny intersection
        # when that candidate is disjoint and the only non-disjoint relation is
        # partial/weak on a different PIM candidate; do not flag omission of
        # that partial/weak candidate as a false denial.
        rel_types = {str(r.get("spatial_relation")) for r in non_disjoint}
        if (rel_types <= {"partial_overlap", "weak_overlap"}
                and any(str(r.get("spatial_relation")) == "disjoint"
                        for r in rels)
                and re.search(r"(?:明显|强|高)响应", sentence)):
            return False
        return True
    id_set = set(ids)
    # If the sentence names both a TruFor and a PIM candidate id, evaluate
    # only relations matching those ids; otherwise check relations involving
    # any named id.
    all_tru_ids = {str(r.get("trufor_candidate_id")) for r in rels}
    all_pim_ids = {str(r.get("pim_candidate_id")) for r in rels}
    named = {f"c{x}" for x in ids}
    if named & all_tru_ids and named & all_pim_ids:
        pair_rels = [r for r in rels
                     if str(r.get("trufor_candidate_id")) in named
                     and str(r.get("pim_candidate_id")) in named]
        if pair_rels:
            return any(str(r.get("spatial_relation")) != "disjoint"
                       for r in pair_rels)
    return any(
        str(r.get("trufor_candidate_id")) in named
        or str(r.get("pim_candidate_id")) in named
        for r in non_disjoint)


def _sentence_overclaim_is_false(sentence, rels):
    merged = [r for r in rels
              if r.get("merged_by_existing_rule")
              and str(r.get("spatial_relation")) != "disjoint"]
    non_disjoint = [r for r in rels
                    if str(r.get("spatial_relation")) != "disjoint"]
    ids = {f"c{x}" for x in CANDIDATE_ID_RE.findall(sentence)}
    if ids:
        if any(str(r.get("trufor_candidate_id")) in ids
               and str(r.get("pim_candidate_id")) in ids for r in merged):
            return False
        if any((str(r.get("trufor_candidate_id")) in ids
                or str(r.get("pim_candidate_id")) in ids)
               for r in merged) and not any(
                str(r.get("trufor_candidate_id")) in ids
                and str(r.get("pim_candidate_id")) in ids
                for r in non_disjoint if not r.get("merged_by_existing_rule")):
            return False
    return any(not r.get("merged_by_existing_rule") for r in non_disjoint) or not non_disjoint


def _spatial_understanding(text, rels, *, both_local):
    non_disjoint = [r for r in rels
                    if str(r.get("spatial_relation")) != "disjoint"]
    if not both_local:
        return {
            "label": "not_both_local", "understood": False,
            "false_denial": False, "overclaim_merged": False,
            "supplement_language": False, "denial_quotes": [],
            "overclaim_quotes": [],
        }
    if not rels:
        return {
            "label": "no_relation_fact", "understood": False,
            "false_denial": False, "overclaim_merged": False,
            "supplement_language": False, "denial_quotes": [],
            "overclaim_quotes": [],
        }
    if not non_disjoint:
        return {
            "label": "no_non_disjoint_relation", "understood": False,
            "false_denial": False, "overclaim_merged": False,
            "supplement_language": bool(SUPPLEMENT_RE.search(str(text or ""))),
            "denial_quotes": [], "overclaim_quotes": [],
        }
    denial = [sentence for sentence in _denial_sentence_matches(text)
              if _sentence_denial_is_false(sentence, rels)]
    overclaims = []
    if any(not r.get("merged_by_existing_rule") for r in non_disjoint):
        overclaims = [sentence for sentence in
                      _sentence_matches(text, OVERCLAIM_RE,
                                        ignore_negated=True)
                      if _sentence_overclaim_is_false(sentence, rels)]
    understanding_text = re.sub(
        r"(?:无|没有|不|并未)[^。；，,\n]{0,10}(?:重叠|交叠|交集|重合|空间关联)",
        "。", str(text or ""))
    understanding_text = re.sub(
        r"(?:mask[\s_]*iou|mask_iou)\s*(?:[=:：]\s*)?0(?:\.0+)?(?![0-9.])",
        " ", understanding_text, flags=re.I)
    understood_hits = (
        _sentence_matches(understanding_text, UNDERSTAND_RE)
        + _sentence_matches(understanding_text, OVERLAP_UNDERSTAND_RE))
    if denial:
        label = "false_denial"
    elif overclaims:
        label = "overclaim_merged"
    elif understood_hits:
        label = "understood"
    else:
        label = "not_mentioned"
    return {
        "label": label,
        "understood": bool(understood_hits),
        "false_denial": bool(denial),
        "overclaim_merged": bool(overclaims),
        "supplement_language": bool(SUPPLEMENT_RE.search(str(text or ""))),
        "denial_quotes": denial[:3],
        "overclaim_quotes": overclaims[:3],
    }


def _mask_dict(truth):
    mask_rel = truth.get("mask")
    if not mask_rel:
        return None
    mask_path = STD_DATA / mask_rel
    if not mask_path.is_file():
        return None
    with Image.open(mask_path) as im:
        mask_img = im.convert("L")
    width = int(truth.get("width") or mask_img.width)
    height = int(truth.get("height") or mask_img.height)
    if mask_img.size != (width, height):
        mask_img = mask_img.resize((width, height), Image.NEAREST)
    mask = np.asarray(mask_img) > 0
    if not mask.any():
        return None
    ys, xs = np.where(mask)
    truth_bbox = [int(ys.min()), int(xs.min()), int(ys.max()) + 1, int(xs.max()) + 1]
    return width, height, mask, truth_bbox


def _bbox_iou(left, right):
    ly1, lx1, ly2, lx2 = (float(v) for v in left)
    ry1, rx1, ry2, rx2 = (float(v) for v in right)
    inter = (max(0.0, min(ly2, ry2) - max(ly1, ry1))
             * max(0.0, min(lx2, rx2) - max(lx1, rx1)))
    union = ((ly2 - ly1) * (lx2 - lx1)
             + (ry2 - ry1) * (rx2 - rx1) - inter)
    return inter / union if union > 0 else 0.0


def _regions_iou(regions, mask):
    if mask is None:
        return {"iou_bbox": None, "iou_mask": None, "hit": None, "bbox": None}
    width, height, mask_pixels, truth_bbox = mask
    best_bbox = 0.0
    best_mask = 0.0
    for item in regions or []:
        bbox = item.get("bbox") if isinstance(item, dict) else None
        if not (isinstance(bbox, list) and len(bbox) == 4):
            continue
        try:
            y0, x0, y1, x1 = (float(v) for v in bbox)
        except (TypeError, ValueError):
            continue
        py0 = max(0, min(height - 1, int(round(y0 / 1000 * height))))
        px0 = max(0, min(width - 1, int(round(x0 / 1000 * width))))
        py1 = max(py0 + 1, min(height, int(round(y1 / 1000 * height))))
        px1 = max(px0 + 1, min(width, int(round(x1 / 1000 * width))))
        best_bbox = max(best_bbox, _bbox_iou([py0, px0, py1, px1], truth_bbox))
        pred = np.zeros((height, width), bool)
        pred[py0:py1, px0:px1] = True
        inter = int((pred & mask_pixels).sum())
        union = int((pred | mask_pixels).sum())
        best_mask = max(best_mask, inter / union if union else 0.0)
    return {"iou_bbox": round(best_bbox, 6),
            "iou_mask": round(best_mask, 6),
            "hit": bool(best_bbox >= 0.1),
            "bbox": None}


def _overall_outcome(record, truth):
    verdict = record.get("verdict")
    status = record.get("verdict_status")
    if status != "model_concluded" or verdict in (None, "Uncertain", "unknown"):
        return "abstain"
    return "correct" if verdict == truth.get("label") else "wrong"


def _local_outcome_detail(record, truth):
    pred = record.get("local_manipulation")
    expected = truth.get("local")
    if pred == "Uncertain" or pred not in ("Tampered", "Not tampered"):
        return "abstain"
    if pred == expected:
        return "correct"
    if pred == "Tampered" and expected == "Not tampered":
        return "false_positive"
    if pred == "Not tampered" and expected == "Tampered":
        return "false_negative"
    return "wrong"


def _audit_finding_codes(record):
    audit = record.get("spatial_evidence_audit") or {}
    codes = Counter()
    for finding in audit.get("findings") or []:
        if isinstance(finding, dict) and finding.get("code"):
            codes[str(finding["code"])] += 1
    return dict(codes)


def _evidence_ids(trace):
    out = {}
    for token in (trace or {}).get("evidence_chain") or []:
        if not isinstance(token, dict):
            continue
        tool = SOURCE_TOOL.get(token.get("source"))
        if tool and token.get("evidence_id"):
            out[tool] = token["evidence_id"]
    return out


def _adoption_label(record, trace):
    if record.get("local_manipulation") != "Tampered":
        return ("abstain" if record.get("local_manipulation") == "Uncertain"
                else "not_tampered")
    eids = _evidence_ids(trace)
    cited = set()
    reasons = []
    for region in record.get("suspicious_regions") or []:
        if not isinstance(region, dict):
            continue
        for eid in region.get("evidence") or []:
            cited.add(str(eid))
        if region.get("reason"):
            reasons.append(str(region["reason"]))
    text = " ".join(reasons + [str(record.get("reasoning") or ""),
                               str(record.get("report") or "")])
    trufor = ("trufor" in eids
              and (eids.get("trufor") in cited
                   or bool(re.search(r"TruFor|trufor", text))))
    pim = ("pim" in eids
           and (eids.get("pim") in cited
                or bool(re.search(r"PIM|pim", text))))
    if trufor and pim:
        return "both_experts"
    if trufor:
        return "trufor_only"
    if pim:
        return "pim_only"
    return "tampered_unattributed"


def _extract_arm(sid, record, trace, truth):
    conv = _conversations(trace)
    call_seq = _call_sequence(conv, trace)
    local_calls = [x for x in call_seq if x in ("trufor", "pim")]
    both_local = "trufor" in local_calls and "pim" in local_calls
    local_indices = []
    for idx, turn in enumerate(conv):
        if turn.get("from") not in ("gpt", "assistant"):
            continue
        text = _action_text(turn.get("value"))
        if re.search(r"<call_(trufor|pim)>", text):
            local_indices.append(idx)
    after_index = local_indices[1] if len(local_indices) >= 2 else len(conv)
    assistant_after = _assistant_texts(conv, after_index)
    assistant_all = _assistant_texts(conv, 0)
    rels = _token_relations(trace)
    if not rels:
        rels = _offline_relations(sid)
    rtypes = Counter(str(r.get("spatial_relation")) for r in rels)
    non_disjoint = [r for r in rels
                    if str(r.get("spatial_relation")) != "disjoint"]
    understanding = _spatial_understanding(
        "。".join(assistant_after), rels, both_local=both_local)
    understanding_all = _spatial_understanding(
        "。".join(assistant_all), rels, both_local=both_local)
    synthesis_text = record.get("synthesis_output_text") or ""
    synthesis_understanding = _spatial_understanding(
        synthesis_text, rels, both_local=both_local)
    notes = _hint_notes(trace)
    pim_notes = _notes_for_tool(notes, "pim")
    trufor_notes = _notes_for_tool(notes, "trufor")
    all_notes_text = " ".join(str(n.get("note") or "") for n in notes)
    pim_note_text = " ".join(str(n.get("note") or "") for n in pim_notes)
    masks = _mask_dict(truth)
    loc = _regions_iou(record.get("suspicious_regions") or [], masks)
    audit_codes = _audit_finding_codes(record)
    adoption_summary = record.get("candidate_adoption_audit_summary") or {}
    evidence_audit = record.get("evidence_audit") or {}
    return {
        "called_tools": "|".join(call_seq),
        "local_calls": "|".join(local_calls),
        "dual_local": both_local,
        "first_tool": call_seq[0] if call_seq else record.get("first_tool"),
        "pim_called": "pim" in call_seq,
        "expert_calls": record.get("expert_calls"),
        "model_turns": record.get("model_turns"),
        "elapsed_s": record.get("total_elapsed_s", record.get("elapsed_s")),
        "verdict_status": record.get("verdict_status"),
        "verdict": record.get("verdict"),
        "local_manipulation": record.get("local_manipulation"),
        "overall_outcome": _overall_outcome(record, truth),
        "local_outcome": _local_outcome_detail(record, truth),
        "suspicious_regions_n": len(record.get("suspicious_regions") or []),
        "local_iou_bbox": loc["iou_bbox"],
        "local_iou_mask": loc["iou_mask"],
        "local_loc_hit": loc["hit"],
        "relation_types": "|".join(sorted(rtypes)),
        "relation_type_counts": json.dumps(dict(rtypes), ensure_ascii=False),
        "relation_count": len(rels),
        "non_disjoint_relation_count": len(non_disjoint),
        "containment_relation_count": sum(
            1 for r in rels if r.get("spatial_relation") == "containment"),
        "merged_relation_count": sum(
            1 for r in rels if r.get("merged_by_existing_rule")),
        "model_spatial_label": understanding["label"],
        "model_spatial_understood": understanding["understood"],
        "model_false_denial": understanding["false_denial"],
        "model_overclaim_merged": understanding["overclaim_merged"],
        "model_supplement_language": understanding["supplement_language"],
        "model_denial_quotes": understanding["denial_quotes"],
        "model_overclaim_quotes": understanding["overclaim_quotes"],
        "model_spatial_label_all_turns": understanding_all["label"],
        "synthesis_spatial_label": synthesis_understanding["label"],
        "synthesis_spatial_understood": synthesis_understanding["understood"],
        "synthesis_false_denial": synthesis_understanding["false_denial"],
        "synthesis_overclaim_merged": synthesis_understanding["overclaim_merged"],
        "synthesis_denial_quotes": synthesis_understanding["denial_quotes"],
        "synthesis_overclaim_quotes": synthesis_understanding["overclaim_quotes"],
        "adoption_label": _adoption_label(record, trace),
        "notes_n": len(notes),
        "pim_notes_n": len(pim_notes),
        "trufor_notes_n": len(trufor_notes),
        "pim_note_chars": len(pim_note_text),
        "all_notes_chars": len(all_notes_text),
        "note_has_containment": bool(re.search(
            r"空间包含关系|pim_contains_trufor|trufor_contains_pim|containment",
            all_notes_text)),
        "note_has_actual_mask_stats": bool(re.search(
            r"实际响应掩码|实际候选掩码|mask IoU|mask_iou|%", all_notes_text)),
        "note_has_old_false_denial_phrase": (
            "没有记录到与该候选的同区 mask 交叠" in all_notes_text),
        "note_has_legacy_clarification": (
            "legacy same_region_support=false 仅表示" in all_notes_text
            or "legacy same_region_support=false（" in all_notes_text
            or "不能理解为另一位专家未在该区域响应" in all_notes_text
            or "不能写成位于其他位置/不同区" in all_notes_text),
        "note_has_independent_elsewhere_containment_conflict": bool(
            re.search(r"PIM 在其他位置发现的独立候选：[^。]*c4", all_notes_text)
            and any(str(r.get("spatial_relation")) == "containment"
                    for r in non_disjoint)),
        "prompt_hashes": _sha_hashes(trace),
        "prompt_sha_joined": "|".join(_sha_hashes(trace)),
        "verdict_validation_failed": record.get("verdict_validation_failed"),
        "evidence_check_status": record.get("evidence_check_status"),
        "last_check_issues": "|".join(
            sorted({str(issue) for check in (record.get("last_check_checks") or [])
                    if isinstance(check, dict)
                    for issue in (check.get("issues") or [])})),
        "spatial_audit_finding_codes": "|".join(
            f"{k}:{v}" for k, v in sorted(audit_codes.items())),
        "spatial_audit_n_findings": (record.get("spatial_evidence_audit") or {})
        .get("summary", {}).get("n_findings"),
        "spatial_audit_actual_mask_n": (record.get("spatial_evidence_audit") or {})
        .get("summary", {}).get("actual_mask_spatial_relation_n"),
        "format_retries": record.get("format_retries"),
        "truncated_calls": record.get("truncated_calls"),
        "strong_candidates_not_adopted": adoption_summary.get(
            "strong_candidates_not_adopted"),
        "strong_candidates_adopted_as_tampered": adoption_summary.get(
            "strong_candidates_adopted_as_tampered"),
        "no_strong_candidate_but_final_tampered": adoption_summary.get(
            "no_strong_candidate_but_final_tampered"),
        "final_tampered_without_cited_strong_candidate": adoption_summary.get(
            "final_tampered_without_cited_strong_candidate"),
        "evidence_audit_dual_same_region_present": evidence_audit.get(
            "dual_same_region_present"),
        "evidence_audit_local_experts_conflict": evidence_audit.get(
            "local_experts_conflict"),
        "evidence_audit_strong_local_candidate_present": evidence_audit.get(
            "strong_local_candidate_present"),
        "evidence_ids": _evidence_ids(trace),
        # raw material saved separately; not flattened into the CSV
        "_raw": {
            "conversation": conv,
            "notes": notes,
            "relations": rels,
            "assistant_after_second_local": assistant_after,
            "synthesis_text": synthesis_text,
        },
    }


def _relation_rows(sid, truth, rels):
    rows = []
    for rel in rels:
        p_resp = rel.get("pim_in_trufor_mask") or {}
        t_resp = rel.get("trufor_in_pim_mask") or {}
        bbox = rel.get("bbox_response_stats") or {}
        bp = bbox.get("pim_in_trufor_bbox") or {}
        bt = bbox.get("trufor_in_pim_bbox") or {}
        rows.append({
            "sample_id": sid, "dataset": truth.get("dataset"),
            "source_id": truth.get("source_id"),
            "truth_label": truth.get("label"), "truth_local": truth.get("local"),
            "trufor_candidate_id": rel.get("trufor_candidate_id"),
            "pim_candidate_id": rel.get("pim_candidate_id"),
            "spatial_relation": rel.get("spatial_relation"),
            "containment": rel.get("containment"),
            "mask_basis": rel.get("mask_basis"),
            "mask_iou": rel.get("mask_iou"),
            "trufor_covered_by_pim": rel.get("trufor_covered_by_pim"),
            "pim_covered_by_trufor": rel.get("pim_covered_by_trufor"),
            "trufor_area_fraction": rel.get("trufor_area_fraction"),
            "pim_area_fraction": rel.get("pim_area_fraction"),
            "trufor_bbox_area_fraction": rel.get("trufor_bbox_area_fraction"),
            "pim_bbox_area_fraction": rel.get("pim_bbox_area_fraction"),
            "merged_by_existing_rule": rel.get("merged_by_existing_rule"),
            "merged_candidate_id": rel.get("merged_candidate_id"),
            "pim_in_trufor_mask_mean": p_resp.get("mean_response"),
            "pim_in_trufor_mask_peak": p_resp.get("peak_response"),
            "pim_in_trufor_mask_high_fraction": p_resp.get(
                "high_response_fraction"),
            "trufor_reliability_mean_in_trufor_mask": p_resp.get(
                "trufor_reliability_mean"),
            "trufor_in_pim_mask_mean": t_resp.get("mean_response"),
            "trufor_in_pim_mask_peak": t_resp.get("peak_response"),
            "trufor_in_pim_mask_high_fraction": t_resp.get(
                "high_response_fraction"),
            "trufor_reliability_mean_in_pim_mask": t_resp.get("reliability_mean"),
            "pim_in_trufor_bbox_mean": bp.get("mean_response"),
            "pim_in_trufor_bbox_peak": bp.get("peak_response"),
            "pim_in_trufor_bbox_high_fraction": bp.get("high_response_fraction"),
            "trufor_in_pim_bbox_mean": bt.get("mean_response"),
            "trufor_in_pim_bbox_peak": bt.get("peak_response"),
            "trufor_in_pim_bbox_high_fraction": bt.get("high_response_fraction"),
        })
    return rows


def _conversation_markdown(sid, truth, arms):
    lines = [f"# {sid} ({truth.get('dataset')} / {truth.get('source_id')})", "",
             f"Truth: {truth.get('label')} / {truth.get('local')}"]
    for arm_name, data in arms.items():
        rec = data["record"]
        tr = data["trace"]
        lines += ["", f"## {arm_name}",
                  f"- verdict: {rec.get('verdict')} / {rec.get('local_manipulation')}",
                  f"- calls: {data['metrics']['called_tools']}",
                  f"- elapsed_s: {rec.get('total_elapsed_s')}"]
        conv = _conversations(tr)
        for i, turn in enumerate(conv):
            role = turn.get("from")
            if role not in ("gpt", "user"):
                continue
            value = str(turn.get("value") or "")
            if role == "user" and len(value) > 2500:
                # Keep the model-visible note/system metadata compact but intact.
                shown = value[:3000] + ("…[truncated]" if len(value) > 3000 else "")
            else:
                shown = value
            lines += ["", f"### {arm_name} turn {i} ({role})", "", shown]
    return "\n".join(lines) + "\n"


def _mean(vals):
    vals = [float(v) for v in vals if isinstance(v, (int, float))]
    return round(statistics.mean(vals), 4) if vals else None


def _outcome_counts(rows, arm):
    return {
        "overall": dict(Counter(r[f"{arm}_overall_outcome"] for r in rows)),
        "local": dict(Counter(r[f"{arm}_local_outcome"] for r in rows)),
        "adoption": dict(Counter(r[f"{arm}_adoption_label"] for r in rows)),
        "spatial_understanding": dict(Counter(
            r[f"{arm}_model_spatial_label"] for r in rows)),
        "synthesis_spatial_understanding": dict(Counter(
            r[f"{arm}_synthesis_spatial_label"] for r in rows)),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=OUT_DEFAULT)
    ap.add_argument("--a0", default="A0_deep_vllm_d")
    ap.add_argument("--a1", default="A1_deep_vllm_d")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    root = args.root.resolve()
    out = (args.out or (root / "analysis")).resolve()
    out.mkdir(parents=True, exist_ok=True)
    truth_all = {t["sample_id"]: t for t in _read_json(TRUTH_PATH)}
    a0_rec, a0_tr = _load_arm(root / args.a0)
    a1_rec, a1_tr = _load_arm(root / args.a1)
    sids = sorted(set(a0_rec) | set(a1_rec))
    if not sids:
        raise SystemExit("no records found")
    rows = []
    relation_rows = []
    evidence_compare_rows = []
    for sid in sids:
        truth = truth_all[sid]
        r0, r1 = a0_rec.get(sid, {}), a1_rec.get(sid, {})
        t0, t1 = a0_tr.get(sid), a1_tr.get(sid)
        m0 = _extract_arm(sid, r0, t0, truth) if r0 else {}
        m1 = _extract_arm(sid, r1, t1, truth) if r1 else {}
        raw0 = m0.pop("_raw", {})
        raw1 = m1.pop("_raw", {})
        rels = m1.get("relations") or []
        # Always use the offline fact table for relation rows (candidate/merge
        # facts are unchanged across arms and independent of model calls).
        relation_rows.extend(_relation_rows(sid, truth, _offline_relations(sid)))
        row = {
            "sample_id": sid, "dataset": truth.get("dataset"),
            "source_id": truth.get("source_id"), "truth_label": truth.get("label"),
            "truth_local": truth.get("local"), "truth_group": truth.get("group"),
            "resized": truth.get("resized"),
        }
        for arm, m in (("A0", m0), ("A1", m1)):
            for key, value in m.items():
                if key == "evidence_ids":
                    value = json.dumps(value, ensure_ascii=False)
                row[f"{arm}_{key}"] = value
        row.update({
            "both_arms_dual_local": bool(
                m0.get("dual_local") and m1.get("dual_local")),
            "same_call_sequence": m0.get("called_tools") == m1.get("called_tools"),
            "same_verdict": m0.get("verdict") == m1.get("verdict"),
            "same_local": (m0.get("local_manipulation") ==
                           m1.get("local_manipulation")),
            "same_prompt_hashes": (m0.get("prompt_sha_joined") ==
                                   m1.get("prompt_sha_joined")),
            "overall_outcome_changed": (
                m0.get("overall_outcome") != m1.get("overall_outcome")),
            "local_outcome_changed": (
                m0.get("local_outcome") != m1.get("local_outcome")),
            "spatial_relation_types_fact": "|".join(
                sorted({str(r.get("spatial_relation"))
                        for r in _offline_relations(sid)})),
            "has_non_disjoint_relation_fact": any(
                str(r.get("spatial_relation")) != "disjoint"
                for r in _offline_relations(sid)),
        })
        rows.append(row)
        arm_materials = {}
        for arm, rec, trace, m, raw in (
                ("A0", r0, t0, m0, raw0), ("A1", r1, t1, m1, raw1)):
            arm_materials[arm] = {"record": rec, "trace": trace,
                                  "metrics": m, "raw": raw}
            _write_json(out / "evidence_by_sample" / f"{sid}_{arm}.json", {
                "sample_id": sid, "arm": arm, "truth": truth,
                "metrics": m,
                "conversation": raw.get("conversation") or [],
                "notes": raw.get("notes") or [],
                "relations": raw.get("relations") or [],
                "assistant_after_second_local": raw.get(
                    "assistant_after_second_local") or [],
                "synthesis_text": raw.get("synthesis_text") or "",
                "record_excerpt": {
                    k: rec.get(k) for k in (
                        "verdict", "verdict_status", "local_manipulation",
                        "suspicious_regions", "reasoning", "report",
                        "evidence_check_status", "verdict_validation_failed",
                        "last_check_checks", "spatial_evidence_audit",
                        "candidate_adoption_audit_summary")},
            })
        # Evidence prompt comparison row.
        for arm, m, raw in (("A0", m0, raw0), ("A1", m1, raw1)):
            notes = raw.get("notes") or []
            note_text = "\n".join(str(n.get("note") or "") for n in notes)
            evidence_compare_rows.append({
                "sample_id": sid, "arm": arm,
                "called_tools": m.get("called_tools"),
                "notes_n": len(notes),
                "notes_chars": len(note_text),
                "note_has_containment": m.get("note_has_containment"),
                "note_has_actual_mask_stats": m.get("note_has_actual_mask_stats"),
                "note_has_old_false_denial_phrase": m.get(
                    "note_has_old_false_denial_phrase"),
                "note_has_legacy_clarification": m.get(
                    "note_has_legacy_clarification"),
                "note_has_independent_elsewhere_containment_conflict": m.get(
                    "note_has_independent_elsewhere_containment_conflict"),
                "prompt_sha_joined": m.get("prompt_sha_joined"),
            })
        for arm_name, arm_data in arm_materials.items():
            if not arm_data["record"]:
                continue
        if sid == "d65c4d2827e6735fec67":
            _write_json(out / "cases" / "ffhq21781_full_compare.json", {
                "sample_id": sid, "truth": truth,
                "A0": {
                    "metrics": m0,
                    "conversation": raw0.get("conversation") or [],
                    "notes": raw0.get("notes") or [],
                    "assistant_after_second_local": raw0.get(
                        "assistant_after_second_local") or [],
                    "synthesis_text": raw0.get("synthesis_text") or "",
                },
                "A1": {
                    "metrics": m1,
                    "conversation": raw1.get("conversation") or [],
                    "notes": raw1.get("notes") or [],
                    "assistant_after_second_local": raw1.get(
                        "assistant_after_second_local") or [],
                    "synthesis_text": raw1.get("synthesis_text") or "",
                },
            })
            md = _conversation_markdown(sid, truth, {
                "A0": arm_materials["A0"], "A1": arm_materials["A1"]})
            (out / "cases").mkdir(parents=True, exist_ok=True)
            (out / "cases" / "ffhq21781_full_compare.md").write_text(
                md, encoding="utf-8")

    _write_csv(out / "per_image_compare.csv", rows)
    _write_csv(out / "spatial_relation_facts.csv", relation_rows)
    _write_csv(out / "evidence_prompt_compare.csv", evidence_compare_rows)
    summary = {
        "n": len(rows),
        "arms": {"A0": args.a0, "A1": args.a1},
        "A0": _outcome_counts(rows, "A0"),
        "A1": _outcome_counts(rows, "A1"),
        "both_arms_dual_local_n": sum(1 for r in rows if r["both_arms_dual_local"]),
        "call_sequence_changed_n": sum(1 for r in rows if not r["same_call_sequence"]),
        "prompt_leakage_to_model_n": {
            "A0": sum(1 for r in rows if (
                (r["A0_note_has_old_false_denial_phrase"] and
                 r["has_non_disjoint_relation_fact"]) or
                r["A0_note_has_independent_elsewhere_containment_conflict"])),
            "A1": sum(1 for r in rows if (
                (r["A1_note_has_old_false_denial_phrase"] and
                 r["has_non_disjoint_relation_fact"]) or
                r["A1_note_has_independent_elsewhere_containment_conflict"])),
        },
        "old_false_denial_phrase_on_non_disjoint_n": {
            arm: sum(1 for r in rows if
                     r[f"{arm}_note_has_old_false_denial_phrase"] and
                     r["has_non_disjoint_relation_fact"])
            for arm in ("A0", "A1")},
        "old_independent_elsewhere_conflict_n": {
            arm: sum(1 for r in rows if
                     r[f"{arm}_note_has_independent_elsewhere_containment_conflict"])
            for arm in ("A0", "A1")},
        "prompt_containment_note_n": {
            "A0": sum(1 for r in rows if r["A0_note_has_containment"]),
            "A1": sum(1 for r in rows if r["A1_note_has_containment"]),
        },
        "localization_edited_mean": {
            "A0_iou_bbox": _mean([r["A0_local_iou_bbox"] for r in rows
                                  if r["truth_local"] == "Tampered"]),
            "A1_iou_bbox": _mean([r["A1_local_iou_bbox"] for r in rows
                                  if r["truth_local"] == "Tampered"]),
            "A0_iou_mask": _mean([r["A0_local_iou_mask"] for r in rows
                                  if r["truth_local"] == "Tampered"]),
            "A1_iou_mask": _mean([r["A1_local_iou_mask"] for r in rows
                                  if r["truth_local"] == "Tampered"]),
        },
        "cost_mean": {
            arm: {
                "expert_calls": _mean([r[f"{arm}_expert_calls"] for r in rows]),
                "model_turns": _mean([r[f"{arm}_model_turns"] for r in rows]),
                "elapsed_s": _mean([r[f"{arm}_elapsed_s"] for r in rows]),
            } for arm in ("A0", "A1")
        },
        "local_outcome_transitions": dict(Counter(
            f"{r['A0_local_outcome']}->{r['A1_local_outcome']}" for r in rows)),
        "overall_outcome_transitions": dict(Counter(
            f"{r['A0_overall_outcome']}->{r['A1_overall_outcome']}" for r in rows)),
        "spatial_understanding_transitions": dict(Counter(
            f"{r['A0_model_spatial_label']}->{r['A1_model_spatial_label']}"
            for r in rows)),
        "adoption_transitions": dict(Counter(
            f"{r['A0_adoption_label']}->{r['A1_adoption_label']}" for r in rows)),
        "validation_or_evidence_check_issue_n": {
            arm: sum(1 for r in rows if (
                r[f"{arm}_verdict_validation_failed"] or
                r[f"{arm}_evidence_check_status"] not in ("pass", None, "")))
            for arm in ("A0", "A1")},
    }
    _write_json(out / "summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
