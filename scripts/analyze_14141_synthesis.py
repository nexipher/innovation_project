#!/usr/bin/env python3
"""§14.141: compare 12 new independent-synthesis records against old sources.

Old comparison sources:
  * prefer sft_data/deep_review_evidence_citation_14139_20261215/focus8/records.json
  * otherwise sft_data/deep_review_delivery_14138_20261215/batch{1,2}/records.json
Ground truth is ALWAYS read from the original shared samples_60.json by
sample_id (never from a record's model-prediction fields).
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

import sys
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

INTERNAL_ID_RE = re.compile(
    r"(?<![A-Za-z0-9])E-[0-9a-fA-F]{6,}(?![A-Za-z0-9])"
    r"|(?<![A-Za-z0-9])c\d+(?![A-Za-z0-9])"
    r"|</?(?:planning|reasoning|verdict|call_[A-Za-z0-9_]+)>",
    re.IGNORECASE)
TAG_RE = re.compile(r"</?(?:planning|reasoning|verdict|call_[A-Za-z0-9_]+)>",
                    re.IGNORECASE)
INTERNAL_TERMS = (
    "candidate_id", "evidence_id", "工具状态：", "tool_status",
    "verdict_status", "candidate_adoption_audit",
    "review_action_permission_audit", "last_check_unresolved",
    "evidence_check", "synthesis_check", "independent_synthesis",
    "prompt_sha", "call_trufor", "call_probe", "call_pim",
    "local_manipulation", "whole_image_generation", "output_schema",
    "evidence_chain", "verdict_schema", "candidate_adoption_audit",
)
EVIDENCE_FIELD_TERMS = (
    "confidence_mean", "anomaly_peak", "high_response_fraction",
    "high_response_pixels", "mask_iou", "rank_score", "strong_candidate",
    "strength_basis", "per_source", "area_fraction", "mean_response",
)
PROCESS_TERMS = (
    "Photoshop", "PS 修改", "PS修改", "美图秀秀", "抠图", "贴图",
    "Stable Diffusion", "Midjourney", "DALL-E", "DALL·E", "生成模型重绘",
    "重绘", "局部微调", "生成纹理",
)
ABSOLUTE_TERMS = (
    "毫无疑问", "确定无疑", "完全确定", "100%确定", "必然", "绝对确定",
    "绝对真实", "绝对伪造",
)
UNCERTAIN_CUES = ("不确定", "未决", "证据不足", "无法确定", "未能确定",
                  "局限", "限制", "无法完全确认", "保留")
NUM_RE = re.compile(r"(?<![A-Za-z0-9])-?\d+\.\d+")
BBOX_RE = re.compile(r"\[\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\]")
PERCENT_RE = re.compile(r"(\d+(?:\.\d+)?)\s*%")
SENTENCE_RE = re.compile(r"[^。！？!?；;\n]+[。！？!?；;]?")


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _trace_for(record: dict) -> dict:
    path = record.get("trace_path")
    if not path:
        return {}
    p = Path(path)
    if not p.is_absolute():
        p = ROOT / p
    return _read_json(p) if p.exists() else {}


def _truth_map(path: Path) -> Dict[str, dict]:
    payload = _read_json(path)
    samples = payload.get("samples", payload) if isinstance(payload, dict) else payload
    return {item["sample_id"]: item for item in samples}


def _old_sources(focus8: Path, batch1: Path, batch2: Path) -> Dict[str, dict]:
    out = {}
    for source, path in (("focus8_14139", focus8),
                         ("batch1_14138", batch1),
                         ("batch2_14138", batch2)):
        if not path.exists():
            continue
        payload = _read_json(path)
        if isinstance(payload, dict):
            payload = payload.get("records", [])
        for record in payload:
            sid = record.get("sample_id")
            if sid and sid not in out:
                item = dict(record)
                item["_comparison_source"] = source
                out[sid] = item
    return out


def _actions(trace: dict) -> List[str]:
    from utils.parser import Parser
    actions = []
    for turn in trace.get("conversations") or []:
        if turn.get("from") != "gpt":
            continue
        value = turn.get("value") or ""
        calls = Parser.executable_calls(value, Parser.CALLABLE_TOOLS)
        verdict = Parser.parse_verdict(value)
        if calls:
            actions.append("call:" + "+".join(name for name, _ in calls))
        elif verdict:
            actions.append("verdict:{}/{}/{}".format(
                verdict.get("verdict"), verdict.get("local_manipulation"),
                verdict.get("certainty")))
        else:
            actions.append("no-action")
    return actions


def _old_reasoning(trace: dict) -> str:
    from utils.parser import Parser
    for turn in reversed(trace.get("conversations") or []):
        if turn.get("from") == "gpt":
            text = Parser.parse_reasoning(turn.get("value") or "")
            if text:
                return text
    return ""


def _walk_numbers(obj, values: set, bboxes: set):
    if isinstance(obj, bool) or obj is None:
        return
    if isinstance(obj, (int, float)):
        v = float(obj)
        if abs(v) <= 1e6:
            values.add(round(v, 4))
            values.add(round(v, 2))
            values.add(round(v, 3))
            if 0 <= abs(v) <= 1:
                values.add(round(v * 100, 4))
                values.add(round(v * 100, 2))
        return
    if isinstance(obj, dict):
        for v in obj.values():
            _walk_numbers(v, values, bboxes)
    elif isinstance(obj, (list, tuple)):
        if (len(obj) == 4
                and all(isinstance(x, (int, float)) and not isinstance(x, bool)
                        for x in obj)):
            bboxes.add(tuple(int(round(float(x))) for x in obj))
        for v in obj:
            _walk_numbers(v, values, bboxes)


def _allowed_measurements(trace: dict, record: dict, frozen_regions: List[dict]):
    values, bboxes = set(), set()
    # Policy-defined strong-candidate cut points (not expert measurements, but
    # legitimately quoted when explaining strong_candidate/strength_basis).
    values.update({0.20, 0.40, 0.60, 0.75, 0.90})
    _walk_numbers(record.get("probe_score"), values, bboxes)
    _walk_numbers(record.get("trufor_score"), values, bboxes)
    _walk_numbers(record.get("pim_map_stats"), values, bboxes)
    _walk_numbers(record.get("pim_region_check"), values, bboxes)
    _walk_numbers(record.get("suspicious_regions"), values, bboxes)
    for region in frozen_regions or []:
        _walk_numbers(region, values, bboxes)
    for token in trace.get("evidence_chain") or []:
        _walk_numbers(token.get("raw_metric"), values, bboxes)
        _walk_numbers(token.get("threshold"), values, bboxes)
        _walk_numbers(token.get("map_stats"), values, bboxes)
        _walk_numbers(token.get("candidate_regions"), values, bboxes)
        _walk_numbers(token.get("pim_region_check"), values, bboxes)
        _walk_numbers(token.get("high_response_bbox_1000"), values, bboxes)
        _walk_numbers(token.get("region_normalized_1000"), values, bboxes)
    return values, bboxes


def _value_supported(num: float, allowed: set) -> bool:
    if not allowed:
        return True
    tol = max(0.006, abs(num) * 0.03)
    for v in allowed:
        if abs(v - num) <= tol:
            return True
        if abs(v - num) <= 0.05 and (abs(v) < 1 and abs(num) < 100):
            return True
    return False


def _sentence_segments(text: str) -> List[str]:
    return [seg.strip() for seg in SENTENCE_RE.findall(text or "")
            if seg.strip()]


def _normalize_for_sim(text: str) -> str:
    return re.sub(r"[\s，。；、,.!?！？:：\"'()（）【】\[\]-]+", "", text or "")


def _shingles(text: str, n: int = 6) -> set:
    norm = _normalize_for_sim(text)
    if len(norm) < n:
        return {norm} if norm else set()
    return {norm[i:i + n] for i in range(len(norm) - n + 1)}


def _overlap_ratio(a: str, b: str) -> float:
    sa, sb = _shingles(a), _shingles(b)
    if not sa or not sb:
        return 0.0
    return round(len(sa & sb) / min(len(sa), len(sb)), 4)


def _cjk_len(text: str) -> int:
    return len(re.findall(r"[一-鿿]", text or ""))


def _findings_for_synthesis(
        text: str, *, label: str, record: dict, trace: dict,
        frozen_regions: List[dict], report: str, reasoning: str,
        old_synthesis: str = "", old_text_flag: bool = False) -> List[dict]:
    """Automated checks for one synthesis text (new or old)."""
    findings: List[dict] = []
    text = text or ""

    def add(kind, severity, message, **extra):
        findings.append({"kind": kind, "severity": severity,
                         "message": message, **extra})

    if not text.strip():
        add("empty_output", "defect", "synthesis 为空")
        return findings

    # 1. Internal IDs / protocol tags / controller fields / leakage.
    id_hits = sorted(set(m.group(0) for m in INTERNAL_ID_RE.finditer(text)))
    if id_hits:
        add("internal_id_or_tag_leak", "defect",
            "出现内部 ID/候选编号或协议标签", matches=id_hits)
    tag_hits = sorted(set(TAG_RE.findall(text)))
    if tag_hits:
        add("protocol_tag_leak", "defect", "出现 planning/reasoning/verdict/tool 标签",
            matches=tag_hits)
    term_hits = [term for term in INTERNAL_TERMS if term in text]
    if term_hits:
        add("controller_field_leak", "defect", "出现控制器字段或工具状态字段",
            matches=term_hits)
    field_hits = [term for term in EVIDENCE_FIELD_TERMS if term in text]
    if field_hits:
        add("evidence_field_name_leak", "warning",
            "出现证据包/测量内部字段名，面向用户正文宜改为自然语言",
            matches=field_hits)
    path_markers = [m for m in ("sft_data/", "dataset/", "traces/evidence/",
                                "ground_truth", "evidence/E-")
                    if m in text]
    name = Path(record.get("path") or "").stem
    dataset = str(record.get("dataset") or "")
    if name and name in text:
        path_markers.append(name)
    if dataset and dataset in text:
        path_markers.append(dataset)
    if path_markers:
        add("sample_or_path_leak", "defect", "出现样本文件名/数据集名/路径或真值标识",
            matches=sorted(set(path_markers)))
    if re.match(r"^\s*[\[{]", text) or re.search(r'"verdict"\s*:', text):
        add("verdict_json_output", "defect", "输出看似 JSON/verdict JSON")
    heading_lines = [line for line in text.splitlines()
                     if re.match(r"^\s*(?:#{1,6}\s+|\d+[.、)]\s*|[-*•]\s+)", line)]
    if heading_lines:
        add("heading_or_list", "warning", "出现标题/编号/列表（要求自然正文）",
            matches=heading_lines[:3])
    if text.lstrip().startswith("工具状态："):
        add("copied_tool_status_prefix", "defect", "照抄了工具状态前缀")

    # 2. Numeric and bbox verifiability against measured data.
    allowed_values, allowed_bboxes = _allowed_measurements(
        trace, record, frozen_regions)
    decimals = [float(x) for x in NUM_RE.findall(text)]
    unsupported_nums = [x for x in decimals
                        if not _value_supported(x, allowed_values)]
    if unsupported_nums:
        add("unsupported_decimal_claims", "warning",
            "存在未在已测证据/区域数值中找到的精确小数",
            matches=sorted(set(unsupported_nums))[:10])
    bbox_claims = []
    unmatched_bboxes = []
    for match in BBOX_RE.finditer(text):
        box = tuple(int(match.group(i)) for i in range(1, 5))
        bbox_claims.append(list(box))
        if allowed_bboxes and box not in allowed_bboxes:
            unmatched_bboxes.append(list(box))
    if unmatched_bboxes:
        add("unmatched_bbox_claim", "warning",
            "引用了不在冻结 suspicious_regions/候选区域/请求区中的 bbox",
            matches=unmatched_bboxes)
    pct_claims = [float(x) for x in PERCENT_RE.findall(text)]
    pct_allowed = {round(v * 100, 2) for v in allowed_values}
    pct_allowed |= {round(v, 2) for v in allowed_values}
    pct_unsupported = [p for p in pct_claims
                       if not any(abs(p - a) <= max(0.6, p * 0.05)
                                  for a in pct_allowed)]
    if pct_unsupported:
        add("unsupported_percent_claims", "warning",
            "存在未与已测面积/比例对应的百分比",
            matches=sorted(set(pct_unsupported))[:10])

    # 3. Expert usage / measured-vs-unmeasured statements.
    order = record.get("executed_order") or []
    measured = {str(x).lower() for x in order}
    label_map = {"PROBE": "probe", "TruFor": "trufor", "PIM": "pim"}
    segments = _sentence_segments(text)
    for label_name, tool in label_map.items():
        if not re.search(label_name, text, re.IGNORECASE):
            continue
        for seg in segments:
            if not re.search(label_name, seg, re.IGNORECASE):
                continue
            if tool not in measured:
                negated = any(cue in seg for cue in (
                    "未调用", "未被调用", "没有调用", "没有被调用",
                    "未使用", "未被使用", "未测量", "没有测量",
                    "未测", "未提供", "缺少", "不可用", "未获得",
                    "未参与", "不调用", "无需", "不需要", "不必"))
                if not negated:
                    add("unmeasured_expert_as_measured", "warning",
                        f"{label_name} 未调用/未测量但句子未加限制",
                        matches=[seg[:120]])
            else:
                stale = re.search(
                    r"(?:未调用|没有调用|未测量|没有测量|未使用)\s*"
                    + re.escape(label_name) + r"|"
                    + re.escape(label_name) + r"\s*(?:未调用|没有调用|未测量|没有测量)",
                    seg, re.IGNORECASE)
                if stale and "未在" not in seg and "未复现" not in seg:
                    add("measured_expert_reported_missing", "warning",
                        f"{label_name} 已测量但文字称未调用/未测量",
                        matches=[seg[:120]])

    # 4. Frozen verdict/local consistency and uncertainty.
    verdict = record.get("verdict")
    local = record.get("local_manipulation")
    certainty = record.get("certainty")
    verdict_conflicts = []
    # Sentences explicitly explaining probe/direction limits or negating the
    # conflicting phrase are not direct contradictions of the frozen verdict.
    explanation_skip = ("PROBE", "probe", "不足以支持", "不支持", "不能支持",
                        "无法支持", "并非", "不是", "无法排除", "仅反映",
                        "不能据此")
    def _direct_conflict(segment: str, pattern: str) -> bool:
        if not re.search(pattern, segment):
            return False
        return not any(cue in segment for cue in explanation_skip)
    if verdict == "Fake":
        pattern = (r"(?:总体|整图|整体)(?:结论|判断|真伪)?\s*(?:为|判为|是|属于)\s*(?:Real|真实)"
                   r"|(?:整体|总体|整图)\s*真实(?=[，,。；;但且\s]|$)")
        verdict_conflicts += [s for s in segments if _direct_conflict(s, pattern)]
    elif verdict == "Real":
        pattern = (r"(?:总体|整图|整体)(?:结论|判断|真伪)?\s*(?:为|判为|是|属于)\s*(?:Fake|伪造|AI\s*生成)"
                   r"|(?:整体|总体|整图)\s*(?:伪造|为假|是假)")
        verdict_conflicts += [s for s in segments if _direct_conflict(s, pattern)]
    if local == "Tampered":
        pattern = r"局部(?:编辑)?(?:结论|判断|标签)?\s*(?:为|判为|是|属于)?\s*(?:Not tampered|未篡改|无局部编辑|不存在局部编辑)"
        verdict_conflicts += [s for s in segments if _direct_conflict(s, pattern)]
    elif local == "Not tampered":
        pattern = r"局部(?:编辑)?(?:结论|判断|标签)?\s*(?:为|判为|是|属于)\s*(?:Tampered|存在局部编辑|有局部编辑)"
        verdict_conflicts += [s for s in segments if _direct_conflict(s, pattern)]
    if verdict_conflicts:
        add("possible_frozen_label_conflict", "warning",
            "疑似与冻结标签直接冲突的表述",
            matches=[s[:120] for s in verdict_conflicts[:3]])
    if verdict == "Uncertain" and not any(c in text for c in UNCERTAIN_CUES):
        add("missing_uncertainty_cue", "warning",
            "冻结 verdict=Uncertain，但正文没有不确定性/证据不足表述")
    if certainty in (None, "Medium", "Low") or verdict == "Uncertain":
        absolute_hits = [w for w in ABSOLUTE_TERMS if w in text]
        if absolute_hits:
            add("unfounded_absolute_certainty", "warning",
                "非 High 确定性/Uncertain 下出现绝对化措辞",
                matches=absolute_hits)

    # 4b. Strong-candidate representation vs recorded candidate strength.
    try:
        from state_machine.candidate_policy import candidate_strength_assessment
        strong_items = []
        seen_c = {}
        for token in trace.get("evidence_chain") or []:
            for cand in token.get("candidate_regions") or []:
                if not isinstance(cand, dict):
                    continue
                cid = cand.get("candidate_id")
                key = str(cid or cand.get("bbox_normalized_1000"))
                seen_c[key] = cand
        for key, cand in seen_c.items():
            assessment = candidate_strength_assessment(cand)
            if assessment.get("strong_candidate"):
                strong_items.append({
                    "candidate_id": cand.get("candidate_id"),
                    "bbox": cand.get("bbox_normalized_1000"),
                    "strength_basis": assessment.get("strength_basis"),
                })
        if strong_items:
            no_strong_re = re.compile(
                r"(?:未发现|未检测到|没有发现|不存在|无)\s*(?:任何)?\s*强(?:编辑|局部)?(?:信号|候选|异常)"
                r"|(?:均|都)?未达到\s*[“\"]?强候选|未达\s*[“\"]?强候选")
            bad_segs = [s for s in segments if no_strong_re.search(s)]
            if bad_segs:
                add("strong_candidate_misrepresented", "warning",
                    "记录中存在强候选，但正文称未发现强候选/强信号",
                    matches=[s[:120] for s in bad_segs[:3]],
                    strong_candidates=strong_items[:4])
    except Exception:
        pass

    # 5. Fabricated process terms.
    process_hits = [w for w in PROCESS_TERMS if w in text]
    if process_hits:
        add("possible_unsupported_edit_process", "warning",
            "提到具体编辑/生成工具或过程，需核对是否有依据",
            matches=process_hits)

    # 6. Repetition / mechanical copying / length.
    segs_norm = [_normalize_for_sim(s) for s in segments]
    seg_counts = Counter(s for s in segs_norm if len(s) >= 8)
    duplicates = [s for s, c in seg_counts.items() if c > 1]
    if duplicates:
        add("duplicate_sentences", "defect", "存在重复句子",
            matches=[s[:80] for s in duplicates[:5]])
    long_text_norm = _normalize_for_sim(text)
    trigram_counts = Counter()
    for i in range(max(0, len(long_text_norm) - 11)):
        trigram_counts[long_text_norm[i:i + 12]] += 1
    repeated_phrases = [p for p, c in trigram_counts.items() if c >= 3]
    if repeated_phrases:
        add("repetitive_phrasing", "warning", "存在重复 12 字片段 ≥3 次",
            matches=repeated_phrases[:5])
    copied = {}
    for name_, source in (("report", report), ("reasoning", reasoning)):
        if source:
            ratio = _overlap_ratio(text, source)
            copied[name_] = ratio
            if ratio >= 0.60:
                add("copied_from_" + name_, "defect",
                    f"与冻结 {name_} 的 6-gram 重叠率 {ratio:.2f}，疑似机械照搬",
                    overlap=ratio)
    if old_synthesis:
        ratio = _overlap_ratio(text, old_synthesis)
        copied["old_synthesis"] = ratio
        if ratio >= 0.60:
            add("copied_from_old_synthesis", "warning",
                f"与旧 synthesis 的 6-gram 重叠率 {ratio:.2f}", overlap=ratio)
    cjk = _cjk_len(text)
    if cjk < 150 or cjk > 650:
        add("length_out_of_target", "warning",
            f"中文正文 {cjk} 字，偏离约 200–400 字目标", cjk_chars=cjk)

    # 7. High-level consistency summary (not a defect by itself).
    mentions_verdict = any(token in text for token in {
        "Real": ("Real", "真实", "实拍", "拍摄"),
        "Fake": ("Fake", "伪造", "虚假", "AI 生成", "AI生成", "生成", "篡改"),
        "Uncertain": ("不确定", "Uncertain", "证据不足", "无法确定"),
    }.get(verdict, ()))
    findings.append({
        "kind": "summary_signal", "severity": "info",
        "message": "记录级检查摘要",
        "cjk_chars": cjk,
        "mentions_frozen_verdict_signal": bool(mentions_verdict),
        "overlap_with_sources": copied,
        "mentions_tools": [name_ for name_ in label_map
                           if re.search(name_, text, re.IGNORECASE)],
        "old_text_flag": old_text_flag,
    })
    return findings


def _severity_counts(findings: List[dict]) -> dict:
    counts = Counter()
    for f in findings:
        if f.get("kind") == "summary_signal":
            continue
        counts[f.get("severity", "info")] += 1
    return dict(counts)


def _first_divergence(old_record: dict, old_trace: dict,
                      new_record: dict, new_trace: dict) -> dict:
    old_actions = _actions(old_trace)
    new_actions = _actions(new_trace)
    first_idx = None
    for i in range(max(len(old_actions), len(new_actions))):
        oa = old_actions[i] if i < len(old_actions) else "<none>"
        na = new_actions[i] if i < len(new_actions) else "<none>"
        if oa != na:
            first_idx = i
            break
    path_changed = (old_record.get("executed_order") or []) != (
        new_record.get("executed_order") or [])
    label_changed = (
        old_record.get("verdict") != new_record.get("verdict")
        or old_record.get("local_manipulation") != new_record.get("local_manipulation"))
    return {
        "investigation_path_changed": bool(path_changed),
        "investigation_label_changed": bool(label_changed),
        "first_action_divergence_index": first_idx,
        "first_action_divergence": (
            {"old": (old_actions[first_idx]
                     if first_idx < len(old_actions) else "<none>"),
             "new": (new_actions[first_idx]
                     if first_idx < len(new_actions) else "<none>")}
            if first_idx is not None else None),
        "old_actions": old_actions,
        "new_actions": new_actions,
        "old_prompt_sha16": "bfe6923235173c17",
        "new_prompt_sha16": "8270f418371e3fea",
        "cause_note": (
            "Independent synthesis runs only after the verdict is frozen and "
            "cannot affect the investigation calls, labels, turns or stats; "
            "any investigation-path/label change is attributable to the "
            "investigation-stage change (removing synthesis from the verdict "
            "schema/guidance and removal of synthesis-missing rewrite feedback) "
            "plus run-level nondeterminism, not to the synthesis call."
            if (path_changed or label_changed or first_idx is not None) else
            "Investigation action sequence unchanged; only the post-verdict "
            "synthesis output differs."),
    }


def _tool_label_path(order):
    return " > ".join(order) if order else "—"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, default=Path(
        "sft_data/deep_review_independent_synthesis_14141_20261215/run12"))
    parser.add_argument("--samples12", type=Path, default=Path(
        "sft_data/deep_review_independent_synthesis_14141_20261215/samples_12.json"))
    parser.add_argument("--truth", type=Path, default=Path(
        "sft_data/deep_review_delivery_14138_20261215/samples_60.json"))
    parser.add_argument("--focus8", type=Path, default=Path(
        "sft_data/deep_review_evidence_citation_14139_20261215/focus8/records.json"))
    parser.add_argument("--batch1", type=Path, default=Path(
        "sft_data/deep_review_delivery_14138_20261215/batch1/records.json"))
    parser.add_argument("--batch2", type=Path, default=Path(
        "sft_data/deep_review_delivery_14138_20261215/batch2/records.json"))
    parser.add_argument("--out", type=Path, default=Path(
        "sft_data/deep_review_independent_synthesis_14141_20261215/analysis"))
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    samples = _read_json(args.samples12)["samples"]
    truth = _truth_map(args.truth)
    old_by_id = _old_sources(args.focus8, args.batch1, args.batch2)
    new_payload = _read_json(args.run / "records.json")
    if isinstance(new_payload, dict):
        new_payload = new_payload.get("records", [])
    new_by_id = {r["sample_id"]: r for r in new_payload}
    failures = []
    if (args.run / "failures.json").exists():
        failures = _read_json(args.run / "failures.json")

    comparison = []
    for sample in samples:
        sid = sample["sample_id"]
        t = truth.get(sid, {})
        old = old_by_id.get(sid, {})
        new = new_by_id.get(sid)
        if new is None:
            comparison.append({
                "sample_id": sid, "missing_new": True,
                "truth": {"label": t.get("label"),
                          "local_manipulation": t.get("local_manipulation")},
            })
            continue
        old_trace = _trace_for(old)
        new_trace = _trace_for(new)
        old_reasoning = _old_reasoning(old_trace)
        new_reasoning = (new.get("reasoning")
                         or (new_trace.get("final_verdict") or {}).get(
                             "independent_synthesis", {}).get(
                             "frozen_fields", {}).get("reasoning", ""))
        frozen_regions = new.get("suspicious_regions") or []
        new_text = new.get("synthesis") or ""
        old_text = old.get("synthesis") or ""
        new_findings = _findings_for_synthesis(
            new_text, label="new", record=new, trace=new_trace,
            frozen_regions=frozen_regions, report=new.get("report") or "",
            reasoning=new_reasoning, old_synthesis=old_text)
        old_findings = _findings_for_synthesis(
            old_text, label="old", record=old, trace=old_trace,
            frozen_regions=(old.get("suspicious_regions")
                            or (old_trace.get("final_verdict") or {}).get(
                                "suspicious_regions") or []),
            report=old.get("report") or "",
            reasoning=old_reasoning, old_text_flag=True)
        # Do not treat old record's missing independent fields as new defects;
        # old checks only exist for comparison against the old synthesis text.
        old_record_cmp = dict(old)
        old_record_cmp["executed_order"] = old.get("executed_order") or []
        divergence = _first_divergence(old, old_trace, new, new_trace)
        new_inv_generated = new.get("investigation_generated_tokens")
        if new_inv_generated is None:
            new_inv_generated = new.get("generated_tokens")
        new_inv_elapsed = new.get("investigation_elapsed_s")
        new_syn_elapsed = new.get("synthesis_elapsed_s")
        new_total_elapsed = new.get("total_elapsed_s")
        old_elapsed = old.get("elapsed_s")
        item = {
            "representative_index": sample.get("representative_index"),
            "sample_id": sid,
            "dataset": sample.get("dataset"),
            "group": sample.get("group"),
            "variant": sample.get("variant"),
            "path": sample.get("path"),
            "truth": {
                "label": t.get("label"),
                "local_manipulation": t.get("local_manipulation"),
                "whole_image_generation": t.get("whole_image_generation"),
            },
            "old": {
                "source": old.get("_comparison_source"),
                "record_schema": old.get("record_schema"),
                "verdict": old.get("verdict"),
                "local_manipulation": old.get("local_manipulation"),
                "certainty": old.get("certainty"),
                "report": old.get("report"),
                "reasoning": old_reasoning,
                "synthesis": old_text,
                "first_tool": old.get("first_tool"),
                "executed_order": old.get("executed_order") or [],
                "expert_calls": old.get("expert_calls"),
                "model_turns": old.get("model_turns"),
                "model_call_attempts": old.get("model_call_attempts"),
                "generated_tokens": old.get("generated_tokens"),
                "truncated_calls": old.get("truncated_calls"),
                "format_retries": old.get("format_retries"),
                "max_new_tokens": old.get("max_new_tokens"),
                "elapsed_s": old_elapsed,
                "trace_path": old.get("trace_path"),
                "synthesis_check": old.get("synthesis_check"),
                "suspicious_regions": old.get("suspicious_regions"),
                "evidence_check_status": old.get("evidence_check_status"),
            },
            "new": {
                "source": "new_run_14141",
                "record_schema": new.get("record_schema"),
                "verdict": new.get("verdict"),
                "local_manipulation": new.get("local_manipulation"),
                "certainty": new.get("certainty"),
                "report": new.get("report"),
                "reasoning": new_reasoning,
                "synthesis": new_text,
                "first_tool": new.get("first_tool"),
                "executed_order": new.get("executed_order") or [],
                "expert_calls": new.get("expert_calls"),
                "model_turns": new.get("model_turns"),
                "model_call_attempts": new.get("model_call_attempts"),
                "investigation_generated_tokens": new_inv_generated,
                "investigation_input_tokens": new.get("investigation_input_tokens"),
                "truncated_calls": new.get("truncated_calls"),
                "format_retries": new.get("format_retries"),
                "max_new_tokens": new.get("max_new_tokens"),
                "investigation_elapsed_s": new_inv_elapsed,
                "synthesis_elapsed_s": new_syn_elapsed,
                "total_elapsed_s": new_total_elapsed,
                "outer_elapsed_s": new.get("elapsed_s"),
                "synthesis_status": new.get("synthesis_status"),
                "synthesis_failure_reason": new.get("synthesis_failure_reason"),
                "synthesis_input_tokens": new.get("synthesis_input_tokens"),
                "synthesis_generated_tokens": new.get("synthesis_generated_tokens"),
                "synthesis_truncated": new.get("synthesis_truncated"),
                "synthesis_images_attached": new.get("synthesis_images_attached"),
                "synthesis_call_attempts": new.get("synthesis_call_attempts"),
                "synthesis_retry_count": new.get("synthesis_retry_count"),
                "synthesis_max_new_tokens": new.get("synthesis_max_new_tokens"),
                "synthesis_frozen_fields_preserved": new.get(
                    "synthesis_frozen_fields_preserved"),
                "synthesis_evidence_chain_preserved": new.get(
                    "synthesis_evidence_chain_preserved"),
                "synthesis_check": new.get("synthesis_check"),
                "suspicious_regions": new.get("suspicious_regions"),
                "evidence_check_status": new.get("evidence_check_status"),
                "trace_path": new.get("trace_path"),
                "system_prompt_sha16": "8270f418371e3fea",
                "system_prompt_chars": 44569,
            },
            "comparison": {
                "overall_changed": old.get("verdict") != new.get("verdict"),
                "local_changed": old.get("local_manipulation")
                != new.get("local_manipulation"),
                "path_changed": (old.get("executed_order") or [])
                != (new.get("executed_order") or []),
                "old_overall_correct": old.get("verdict") == t.get("label"),
                "new_overall_correct": new.get("verdict") == t.get("label"),
                "old_local_correct": old.get("local_manipulation")
                == t.get("local_manipulation"),
                "new_local_correct": new.get("local_manipulation")
                == t.get("local_manipulation"),
                "old_path_label": _tool_label_path(old.get("executed_order") or []),
                "new_path_label": _tool_label_path(new.get("executed_order") or []),
                "first_divergence": divergence,
                "new_findings": new_findings,
                "old_findings": old_findings,
                "new_finding_counts": _severity_counts(new_findings),
                "old_finding_counts": _severity_counts(old_findings),
                "cost": {
                    "old_investigation_elapsed_s": old_elapsed,
                    "new_investigation_elapsed_s": new_inv_elapsed,
                    "synthesis_elapsed_s": new_syn_elapsed,
                    "new_total_elapsed_s": new_total_elapsed,
                    "extra_synthesis_elapsed_s": new_syn_elapsed,
                    "old_generated_tokens": old.get("generated_tokens"),
                    "new_investigation_generated_tokens": new_inv_generated,
                    "synthesis_generated_tokens": new.get(
                        "synthesis_generated_tokens"),
                    "new_total_generated_tokens": (
                        (int(new_inv_generated or 0)
                         + int(new.get("synthesis_generated_tokens") or 0))),
                    "synthesis_input_tokens": new.get("synthesis_input_tokens"),
                    "old_model_call_attempts": old.get("model_call_attempts"),
                    "new_investigation_model_call_attempts": new.get(
                        "model_call_attempts"),
                    "synthesis_call_attempts": new.get(
                        "synthesis_call_attempts"),
                },
            },
        }
        comparison.append(item)

    (out / "comparison.json").write_text(
        json.dumps(comparison, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    # Also write new-side records copy? Keep reference to run12; review reads both.

    # CSV summary
    csv_path = out / "per_image_comparison.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow([
            "idx", "sample_id", "dataset", "source_old",
            "truth_overall", "truth_local",
            "old_verdict", "old_local", "new_verdict", "new_local",
            "overall_changed", "local_changed", "new_overall_correct",
            "new_local_correct", "old_path", "new_path", "path_changed",
            "old_calls", "new_calls", "old_turns", "new_turns",
            "old_generated_tokens", "new_investigation_tokens",
            "synthesis_generated_tokens", "synthesis_status",
            "old_elapsed_s", "new_investigation_s", "synthesis_s",
            "new_total_s", "new_defects", "new_warnings",
            "old_synthesis_chars", "new_synthesis_chars",
        ])
        for item in comparison:
            if item.get("missing_new"):
                continue
            c = item["comparison"]
            new = item["new"]
            old = item["old"]
            nf = c["new_finding_counts"]
            writer.writerow([
                item["representative_index"], item["sample_id"],
                item["dataset"], old["source"],
                item["truth"]["label"], item["truth"]["local_manipulation"],
                old["verdict"], old["local_manipulation"],
                new["verdict"], new["local_manipulation"],
                c["overall_changed"], c["local_changed"],
                c["new_overall_correct"], c["new_local_correct"],
                c["old_path_label"], c["new_path_label"], c["path_changed"],
                old["expert_calls"], new["expert_calls"],
                old["model_turns"], new["model_turns"],
                old["generated_tokens"], new["investigation_generated_tokens"],
                new["synthesis_generated_tokens"], new["synthesis_status"],
                old["elapsed_s"], new["investigation_elapsed_s"],
                new["synthesis_elapsed_s"], new["total_elapsed_s"],
                nf.get("defect", 0), nf.get("warning", 0),
                len(old["synthesis"] or ""), len(new["synthesis"] or ""),
            ])

    # Summary JSON and markdown report.
    valid = [x for x in comparison if not x.get("missing_new")]
    total = len(comparison)
    overall_new_correct = sum(1 for x in valid
                              if x["comparison"]["new_overall_correct"])
    local_new_correct = sum(1 for x in valid
                            if x["comparison"]["new_local_correct"])
    overall_old_correct = sum(1 for x in valid
                              if x["comparison"]["old_overall_correct"])
    local_old_correct = sum(1 for x in valid
                            if x["comparison"]["old_local_correct"])
    overall_changes = [x for x in valid
                       if x["comparison"]["overall_changed"]]
    local_changes = [x for x in valid if x["comparison"]["local_changed"]]
    path_changes = [x for x in valid if x["comparison"]["path_changed"]]
    status_counts = Counter(x["new"]["synthesis_status"] for x in valid)
    defects_new = sum(x["comparison"]["new_finding_counts"].get("defect", 0)
                      for x in valid)
    warnings_new = sum(x["comparison"]["new_finding_counts"].get("warning", 0)
                       for x in valid)
    defects_old = sum(x["comparison"]["old_finding_counts"].get("defect", 0)
                      for x in valid)
    warnings_old = sum(x["comparison"]["old_finding_counts"].get("warning", 0)
                       for x in valid)
    old_cost_total = round(sum(float(x["old"]["elapsed_s"] or 0)
                               for x in valid), 2)
    new_inv_total = round(sum(float(x["new"]["investigation_elapsed_s"] or 0)
                              for x in valid), 2)
    new_syn_total = round(sum(float(x["new"]["synthesis_elapsed_s"] or 0)
                              for x in valid), 2)
    new_total_total = round(sum(float(x["new"]["total_elapsed_s"] or 0)
                                for x in valid), 2)
    old_tokens = sum(int(x["old"]["generated_tokens"] or 0) for x in valid)
    new_inv_tokens = sum(int(x["new"]["investigation_generated_tokens"] or 0)
                         for x in valid)
    new_syn_tokens = sum(int(x["new"]["synthesis_generated_tokens"] or 0)
                         for x in valid)
    new_inv_calls = sum(int(x["new"]["model_call_attempts"] or 0)
                        for x in valid)
    old_calls = sum(int(x["old"]["model_call_attempts"] or 0)
                    for x in valid)
    synthesis_avg_chars = round(sum(len(x["new"]["synthesis"] or "")
                                    for x in valid) / max(1, len(valid)), 1)
    synthesis_avg_cjk = round(sum(_cjk_len(x["new"]["synthesis"] or "")
                                  for x in valid) / max(1, len(valid)), 1)
    summary = {
        "schema": "independent_synthesis_14141_analysis/1",
        "n": total,
        "valid": len(valid),
        "failures": failures,
        "new_overall_correct": overall_new_correct,
        "old_overall_correct": overall_old_correct,
        "new_local_correct": local_new_correct,
        "old_local_correct": local_old_correct,
        "overall_changed_count": len(overall_changes),
        "local_changed_count": len(local_changes),
        "path_changed_count": len(path_changes),
        "synthesis_status_counts": dict(status_counts),
        "new_evidence_check_failed_samples": [
            x["representative_index"] for x in valid
            if x["new"].get("evidence_check_status") not in ("pass", "pass_after_correction")],
        "new_finding_totals": {"defect": defects_new, "warning": warnings_new},
        "old_finding_totals": {"defect": defects_old, "warning": warnings_old},
        "avg_new_synthesis_chars": synthesis_avg_chars,
        "avg_new_synthesis_cjk_chars": synthesis_avg_cjk,
        "cost": {
            "old_total_elapsed_s": old_cost_total,
            "new_investigation_elapsed_s": new_inv_total,
            "new_synthesis_elapsed_s": new_syn_total,
            "new_total_elapsed_s": new_total_total,
            "synthesis_share_of_total_pct": round(
                100.0 * new_syn_total / new_total_total, 2)
            if new_total_total else None,
            "old_generated_tokens": old_tokens,
            "new_investigation_generated_tokens": new_inv_tokens,
            "new_synthesis_generated_tokens": new_syn_tokens,
            "new_total_generated_tokens": new_inv_tokens + new_syn_tokens,
            "old_model_call_attempts": old_calls,
            "new_investigation_model_call_attempts": new_inv_calls,
            "synthesis_call_attempts": sum(
                int(x["new"]["synthesis_call_attempts"] or 0)
                for x in valid),
        },
    }
    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    # Markdown report.
    lines = [
        "# §14.141 深判独立 synthesis 12 张代表样本对照报告",
        "",
        "## 1. 配置与统计",
        f"- 新运行：`{args.run}`；12 张中有效记录 {len(valid)}/12，失败 {len(failures)}。",
        "- 调查配置：Qwen3-VL-8B-Instruct Base（revision 0c351dd01ed87e9c1b53cbc748cba10e6187ff3b），"
        "BF16、greedy、non-thinking，调查 max_new_tokens=2048，"
        "deep prompt 44,569 chars / sha16 `8270f418371e3fea`（移除 verdict 的 synthesis 字段与缺失改写）；"
        "FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true，PROBE/TruFor/PIM，匿名路径，baseline60 缓存。",
        "- 独立 synthesis：冻结裁决后调用一次，max_new_tokens=1024，无 verdict/planning 解析协议、无格式重试，"
        "独立报告日志/统计与调查 `model_calls` 分开。",
        f"- 总体判对：旧 {overall_old_correct}/{len(valid)} → 新 {overall_new_correct}/{len(valid)}；"
        f"局部判对：旧 {local_old_correct}/{len(valid)} → 新 {local_new_correct}/{len(valid)}。",
        f"- 总体标签变化 {len(overall_changes)} 张，局部标签变化 {len(local_changes)} 张，"
        f"调用路径变化 {len(path_changes)} 张；synthesis 状态：{dict(status_counts)}。",
        f"- 成本：旧全程 {old_cost_total:.2f}s / 调查生成 {old_tokens} tokens / {old_calls} 次调用；"
        f"新调查阶段 {new_inv_total:.2f}s / {new_inv_tokens} tokens / {new_inv_calls} 次调用；"
        f"独立 synthesis 阶段 {new_syn_total:.2f}s / {new_syn_tokens} tokens / "
        f"{summary['cost']['synthesis_call_attempts']} 次调用；新全流程 {new_total_total:.2f}s，"
        f"synthesis 占总耗时 {summary['cost']['synthesis_share_of_total_pct']}%。",
        f"- 新 synthesis 平均长度 {synthesis_avg_chars} 字符（中文字符 {synthesis_avg_cjk}）；"
        f"自动检查：旧 synthesis defect/warning {defects_old}/{warnings_old}，"
        f"新 synthesis defect/warning {defects_new}/{warnings_new}。",
        "",
        "## 2. 逐样本总览",
        "",
        "| # | sample | 真值(总体/局部) | 旧(总体/局部) | 新(总体/局部) | 旧路径 | 新路径 | 变化 | 新缺陷/警告 | 旧synthesis缺陷/警告 |",
        "|---:|---|---|---|---|---|---|---|---|---|",
    ]
    def fmt_labels(v, l):
        return f"{v}/{l}"
    for item in comparison:
        if item.get("missing_new"):
            lines.append(f"| {item.get('sample_id')} | — | 缺失新记录 | — | — | — | — | — | — | — |")
            continue
        old, new, c, t = item["old"], item["new"], item["comparison"], item["truth"]
        nf = c["new_finding_counts"]
        of = c["old_finding_counts"]
        changes = []
        if c["overall_changed"]:
            changes.append("总体")
        if c["local_changed"]:
            changes.append("局部")
        if c["path_changed"]:
            changes.append("路径")
        lines.append(
            f"| {item['representative_index']} | `{item['sample_id']}` | "
            f"{fmt_labels(t['label'], t['local_manipulation'])} | "
            f"{fmt_labels(old['verdict'], old['local_manipulation'])} | "
            f"{fmt_labels(new['verdict'], new['local_manipulation'])} | "
            f"{c['old_path_label']} | {c['new_path_label']} | "
            f"{'、'.join(changes) or '—'} | "
            f"{nf.get('defect', 0)}/{nf.get('warning', 0)} | "
            f"{of.get('defect', 0)}/{of.get('warning', 0)} |")
    lines.append("")
    lines.append("## 3. 逐样本明细（旧 synthesis vs 新独立 synthesis）")
    for item in comparison:
        if item.get("missing_new"):
            continue
        old, new, c, t = item["old"], item["new"], item["comparison"], item["truth"]
        lines.append(f"### {item['representative_index']}. `{item['sample_id']}`")
        lines.append(f"- 真值：总体 {t['label']} / 局部 {t['local_manipulation']}；"
                     f"旧对照来源：`{old['source']}`。")
        lines.append(
            f"- 旧：{old['verdict']}/{old['local_manipulation']}（certainty={old['certainty']}），"
            f"路径 {c['old_path_label']}，调用 {old['expert_calls']}，轮次 {old['model_turns']}，"
            f"tokens {old['generated_tokens']}，截断 {old['truncated_calls']}，"
            f"格式重试 {old['format_retries']}，耗时 {old['elapsed_s']}s。")
        lines.append(
            f"- 新：{new['verdict']}/{new['local_manipulation']}（certainty={new['certainty']}），"
            f"路径 {c['new_path_label']}，调用 {new['expert_calls']}，轮次 {new['model_turns']}，"
            f"调查 tokens {new['investigation_generated_tokens']}，截断 {new['truncated_calls']}，"
            f"格式重试 {new['format_retries']}；调查 {new['investigation_elapsed_s']}s + "
            f"synthesis {new['synthesis_elapsed_s']}s = {new['total_elapsed_s']}s；"
            f"synthesis 状态 {new['synthesis_status']}，"
            f"input/generated={new['synthesis_input_tokens']}/{new['synthesis_generated_tokens']}，"
            f"截断={new['synthesis_truncated']}，冻结字段保持="
            f"{new['synthesis_frozen_fields_preserved']}；"
            f"新 evidence_check={new.get('evidence_check_status')}。")
        if c["first_divergence"]["first_action_divergence"]:
            lines.append(
                f"- 首次分歧（调查动作序列）：第 {c['first_divergence']['first_action_divergence_index']} 个 gpt 动作 "
                f"旧 `{c['first_divergence']['first_action_divergence']['old']}` → 新 "
                f"`{c['first_divergence']['first_action_divergence']['new']}`。"
                + c["first_divergence"]["cause_note"])
        else:
            lines.append("- 首次分歧：调查动作序列无分歧（"
                         + c["first_divergence"]["cause_note"] + "）")
        lines.append(f"- 旧 report：{old['report'] or '—'}")
        lines.append(f"- 新 report：{new['report'] or '—'}")
        lines.append(f"- 旧 synthesis（{len(old['synthesis'] or '')} chars）：")
        lines.append(f"  > {old['synthesis'] or '（空）'}")
        lines.append(f"- 新独立 synthesis（{len(new['synthesis'] or '')} chars）：")
        lines.append(f"  > {new['synthesis'] or '（空）'}")
        significant = [f for f in c["new_findings"]
                       if f.get("kind") != "summary_signal"]
        if significant:
            lines.append("- 新 synthesis 自动检查：")
            for f in significant:
                lines.append(f"  - [{f['severity']}] `{f['kind']}`：{f['message']}"
                             + (f"（{f.get('matches')}）" if f.get("matches") else ""))
        else:
            lines.append("- 新 synthesis 自动检查：无缺陷/警告。")
        old_sig = [f for f in c["old_findings"]
                   if f.get("kind") != "summary_signal"]
        if old_sig:
            lines.append("- 旧 synthesis 自动检查对照："
                         + "；".join(f"[{f['severity']}] {f['kind']}：{f['message']}"
                                    for f in old_sig[:6]))
        lines.append("")
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    # Save summary also as concise conclusion file.
    (out / "conclusion.md").write_text(
        "\n".join(lines[:max(12, len(lines))]) if False else
        "\n".join(lines[:lines.index("## 3. 逐样本明细（旧 synthesis vs 新独立 synthesis）")]) + "\n",
        encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"wrote {out/'comparison.json'}, {out/'report.md'}, {csv_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
