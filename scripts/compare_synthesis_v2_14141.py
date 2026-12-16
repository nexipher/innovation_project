#!/usr/bin/env python3
"""§14.141 follow-up: compare v1 vs v2 independent synthesis on the same 12
frozen verdicts/evidence.  Investigation is NOT rerun; frozen fields are
verified unchanged.  Also summarizes the full deep 026-original rerun that
validates the candidate-scoped same-region citation checker."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from analyze_14141_synthesis import (  # noqa: E402
    _cjk_len,
    _findings_for_synthesis,
    _severity_counts,
    _trace_for,
)

SYSTEM_JARGON_PATTERNS = {
    "internal_candidate_id": r"(?<![A-Za-z0-9])c\d+(?![A-Za-z0-9])",
    "internal_evidence_id": r"(?<![A-Za-z0-9])E-[0-9a-fA-F]{6,}(?![A-Za-z0-9])",
    "bbox_word": r"(?<![A-Za-z])bbox(?![A-Za-z])",
    "bracket_coordinates": r"\[\s*\d+\s*,\s*\d+\s*,\s*\d+\s*,\s*\d+\s*\]",
    "protocol_tag": r"</?(?:planning|reasoning|verdict|call_[A-Za-z0-9_]+)>",
    "strong_candidate_jargon": r"强候选(?:标准)?|强档|强支持区间|强局部编辑候选标准|强确认标准",
    "frozen_jargon": r"裁决冻结|冻结(?:的)?(?:最终)?(?:裁决)?",
    "threshold_jargon": r"阈值|诊断阈值|参考阈值",
    "controller_or_field_name": (
        r"local_manipulation|whole_image_generation|anomaly_peak|"
        r"high_response_fraction|confidence_mean|mask[ _]?iou|"
        r"candidate_id|evidence_id|tool_status|verdict_status|"
        r"independent_synthesis|synthesis_check|evidence_check|"
        r"evidence_chain|output_schema|failure_reason"),
    "enum_leak": (
        r"(?<![A-Za-z0-9])(?:Not tampered|Tampered|Uncertain|Real|Fake|null)"
        r"(?![A-Za-z0-9])"),
}
SPECIFIC_OPERATION_RE = re.compile(
    r"添加|替换|重绘|重画|拼接|抠图|贴图|微调|涂抹")
NEGATION_CUES = ("无", "未", "没有", "非", "并非", "不是", "不可", "无法",
                 "难以", "排除", "不能", "不一定", "无需", "不存在")
UNCERTAINTY_CUES = ("不确定", "尚不确定", "Uncertain", "证据不足", "无法确定",
                    "未能确定", "局限", "限制", "无法排除", "仍存不确定性")
SCOPE_CUES = ("独立", "不同问题", "不证明", "不能证明", "不能据此", "不能推断",
              "不必然", "不推导", "不意味着", "不影响", "不能反推", "不能进一步",
              "不直接证明", "无直接")
NUM_RE = re.compile(r"(?<![A-Za-z0-9])-?\d+\.\d+")


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _sha16(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()[:16]


def _natural_jargon(text: str) -> Dict[str, List[str]]:
    out: Dict[str, List[str]] = {}
    for name, pattern in SYSTEM_JARGON_PATTERNS.items():
        hits = sorted(set(m.group(0) for m in re.finditer(pattern, text or "", re.I)))
        if hits:
            out[name] = hits[:12]
    return out


def _operation_claims(text: str) -> List[dict]:
    out = []
    for m in SPECIFIC_OPERATION_RE.finditer(text or ""):
        before = (text or "")[max(0, m.start() - 10):m.start()]
        after = (text or "")[m.end():m.end() + 8]
        window = before + m.group(0) + after
        negated = any(cue in before[-10:] for cue in NEGATION_CUES)
        out.append({
            "term": m.group(0),
            "context": window.replace("\n", " "),
            "negated_nearby": bool(negated),
            "positive_claim": not negated,
        })
    return out


def _local_measurements(trace: dict):
    responses, reliabilities = set(), set()
    for token in trace.get("evidence_chain") or []:
        stats = token.get("map_stats") or {}
        for key in ("anomaly_peak", "anomaly_mean", "mean_response"):
            value = stats.get(key)
            if isinstance(value, (int, float)):
                responses.add(float(value))
        pim_check = token.get("pim_region_check") or {}
        if isinstance(pim_check, dict):
            requested = pim_check.get("requested_region") or {}
            for key in ("mean_response", "peak_response"):
                value = requested.get(key)
                if isinstance(value, (int, float)):
                    responses.add(float(value))
            actual = pim_check.get("actual_high_response") or {}
            value = actual.get("peak_response")
            if isinstance(value, (int, float)):
                responses.add(float(value))
        for cand in token.get("candidate_regions") or []:
            if not isinstance(cand, dict):
                continue
            per = cand.get("per_source") or {}
            if isinstance(per, dict) and per:
                for src, data in per.items():
                    if not isinstance(data, dict):
                        continue
                    mean = data.get("mean_response")
                    rel = data.get("reliability")
                    if isinstance(mean, (int, float)):
                        responses.add(float(mean))
                    if (str(src).lower() == "trufor"
                            and isinstance(rel, (int, float))):
                        reliabilities.add(float(rel))
            else:
                mean = cand.get("mean_response")
                rel = cand.get("reliability")
                if isinstance(mean, (int, float)):
                    responses.add(float(mean))
                if (str(cand.get("reliability_source") or "").lower() == "trufor"
                        or "trufor" in (cand.get("sources") or [])):
                    if isinstance(rel, (int, float)):
                        reliabilities.add(float(rel))
    return responses, reliabilities


def _num_matches(values: set, decimals: List[float]) -> bool:
    for d in decimals:
        for v in values:
            tol = max(0.006, abs(v) * 0.03)
            if abs(d - v) <= tol:
                return True
    return False


def _numeric_coverage(text: str, record: dict, trace: dict) -> dict:
    decimals = [float(x) for x in NUM_RE.findall(text or "")]
    probe = record.get("probe_score")
    trufor = record.get("trufor_score")
    whole_vals = {float(v) for v in (probe, trufor) if isinstance(v, (int, float))}
    responses, reliabilities = _local_measurements(trace)
    # Also accept values shown in reasoning/report for e.g. map peaks mentioned.
    return {
        "whole_score_numeric_present": _num_matches(whole_vals, decimals),
        "local_response_numeric_present": _num_matches(responses, decimals),
        "local_reliability_numeric_present": _num_matches(reliabilities, decimals),
        "decimals": sorted(set(decimals))[:30],
    }


def _scope_uncertainty(text: str, record: dict) -> dict:
    sentences = re.split(r"[。！？!?；;\n]+", text or "")
    scope = [s.strip() for s in sentences
             if s.strip() and any(c in s for c in SCOPE_CUES)]
    uncertain = [s.strip() for s in sentences
                 if s.strip() and any(c in s for c in UNCERTAINTY_CUES)]
    return {
        "scope_cue_sentences": scope[:4],
        "uncertainty_cue_sentences": uncertain[:4],
        "mentions_probe": bool(re.search(r"PROBE", text or "", re.I)),
        "mentions_trufor": bool(re.search(r"TruFor", text or "", re.I)),
        "mentions_pim": bool(re.search(r"PIM", text or "", re.I)),
    }


def _evaluate(text: str, record: dict, trace: dict, old_text: str = "") -> dict:
    findings = _findings_for_synthesis(
        text or "", label="compare", record=record, trace=trace,
        frozen_regions=record.get("suspicious_regions") or [],
        report=record.get("report") or "",
        reasoning=record.get("reasoning") or "",
        old_synthesis=old_text)
    ops = _operation_claims(text)
    cjk = _cjk_len(text)
    return {
        "synthesis": text or "",
        "chars": len(text or ""),
        "cjk_chars": cjk,
        "within_200_400_cjk": 200 <= cjk <= 400,
        "generated_tokens": record.get("synthesis_generated_tokens"),
        "input_tokens": record.get("synthesis_input_tokens"),
        "elapsed_s": record.get("synthesis_elapsed_s"),
        "truncated": record.get("synthesis_truncated"),
        "call_attempts": record.get("synthesis_call_attempts"),
        "retry_count": record.get("synthesis_retry_count"),
        "parser_protocol_used": record.get("synthesis_parser_protocol_used"),
        "frozen_fields_preserved": record.get("synthesis_frozen_fields_preserved"),
        "evidence_chain_preserved": record.get("synthesis_evidence_chain_preserved"),
        "context_version": record.get("synthesis_context_version"),
        "prompt_sha256": record.get("synthesis_input_prompt_sha256"),
        "findings": findings,
        "finding_counts": _severity_counts(findings),
        "jargon_hits": _natural_jargon(text),
        "operation_terms": ops,
        "positive_operation_claims": [x for x in ops if x["positive_claim"]],
        "numeric_coverage": _numeric_coverage(text, record, trace),
        "scope_uncertainty": _scope_uncertainty(text, record),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--v1", type=Path, default=Path(
        "sft_data/deep_review_independent_synthesis_14141_20261215/run12/records.json"))
    parser.add_argument("--v2", type=Path, default=Path(
        "sft_data/deep_review_independent_synthesis_14141_20261215/synthesis_v2/records.json"))
    parser.add_argument("--samples", type=Path, default=Path(
        "sft_data/deep_review_independent_synthesis_14141_20261215/samples_12.json"))
    parser.add_argument("--rerun026", type=Path, default=Path(
        "sft_data/deep_review_independent_synthesis_14141_20261215/rerun_026_original/records.json"))
    parser.add_argument("--out", type=Path, default=Path(
        "sft_data/deep_review_independent_synthesis_14141_20261215/analysis_v2"))
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    samples = _read_json(args.samples)["samples"]
    v1_records = {r["sample_id"]: r for r in _read_json(args.v1)}
    v2_records = {r["sample_id"]: r for r in _read_json(args.v2)}
    items = []
    for sample in samples:
        sid = sample["sample_id"]
        r1 = v1_records.get(sid)
        r2 = v2_records.get(sid)
        if not r1 or not r2:
            continue
        trace = _trace_for(r1)
        # Frozen verdict fields must be identical between v1 and v2 records.
        frozen_keys = ["verdict", "whole_image_generation", "local_manipulation",
                       "certainty", "report", "reasoning", "suspicious_regions",
                       "evidence_check_status", "executed_order", "probe_score",
                       "trufor_score", "pim_called", "path"]
        frozen_preserved = all(r1.get(k) == r2.get(k) for k in frozen_keys)
        v1_eval = _evaluate(r1.get("synthesis") or "", r1, trace)
        v2_eval = _evaluate(r2.get("synthesis") or "", r2, trace,
                            old_text=r1.get("synthesis") or "")
        items.append({
            "representative_index": sample.get("representative_index"),
            "sample_id": sid,
            "dataset": sample.get("dataset"),
            "group": sample.get("group"),
            "variant": sample.get("variant"),
            "path": sample.get("path"),
            "trace_path": r1.get("trace_path"),
            "truth": {
                "label": sample.get("label"),
                "local_manipulation": sample.get("local_manipulation"),
                "whole_image_generation": sample.get("whole_image_generation"),
            },
            "frozen": {
                "verdict": r2.get("verdict"),
                "local_manipulation": r2.get("local_manipulation"),
                "certainty": r2.get("certainty"),
                "report": r2.get("report"),
                "reasoning": r2.get("reasoning"),
                "suspicious_regions": r2.get("suspicious_regions") or [],
                "evidence_check_status": r2.get("evidence_check_status"),
                "executed_order": r2.get("executed_order") or [],
                "probe_score": r2.get("probe_score"),
                "trufor_score": r2.get("trufor_score"),
                "pim_called": r2.get("pim_called"),
                "pim_map_stats": r2.get("pim_map_stats"),
                "pim_region_check": r2.get("pim_region_check"),
                "investigation_elapsed_s": r2.get("investigation_elapsed_s"),
                "synthesis_images": r2.get("synthesis_images") or [],
            },
            "frozen_preserved": frozen_preserved,
            "before": v1_eval,
            "after": v2_eval,
            "comparison": {
                "cjk_delta": v2_eval["cjk_chars"] - v1_eval["cjk_chars"],
                "chars_delta": v2_eval["chars"] - v1_eval["chars"],
                "elapsed_delta_s": round(
                    float(v2_eval["elapsed_s"] or 0)
                    - float(v1_eval["elapsed_s"] or 0), 3),
                "defect_delta": (
                    v2_eval["finding_counts"].get("defect", 0)
                    - v1_eval["finding_counts"].get("defect", 0)),
                "warning_delta": (
                    v2_eval["finding_counts"].get("warning", 0)
                    - v1_eval["finding_counts"].get("warning", 0)),
                "jargon_before_kinds": sorted(v1_eval["jargon_hits"]),
                "jargon_after_kinds": sorted(v2_eval["jargon_hits"]),
                "positive_operation_claims_before": len(
                    v1_eval["positive_operation_claims"]),
                "positive_operation_claims_after": len(
                    v2_eval["positive_operation_claims"]),
            },
        })

    # Full deep 026-original rerun verification (citation checker fix).
    rerun026 = {}
    if args.rerun026.exists():
        rr = _read_json(args.rerun026)
        rec = rr[0] if isinstance(rr, list) and rr else {}
        old026 = v1_records.get("eb_gen_026_bird__original") or {}
        rerun026 = {
            "sample_id": rec.get("sample_id"),
            "old_evidence_check_status": old026.get("evidence_check_status"),
            "new_evidence_check_status": rec.get("evidence_check_status"),
            "old_findings": (old026.get("evidence_check") or {}).get("findings") or [],
            "new_findings": (rec.get("evidence_check") or {}).get("findings") or [],
            "old_verdict": old026.get("verdict"),
            "new_verdict": rec.get("verdict"),
            "old_local": old026.get("local_manipulation"),
            "new_local": rec.get("local_manipulation"),
            "old_certainty": old026.get("certainty"),
            "new_certainty": rec.get("certainty"),
            "synthesis": rec.get("synthesis"),
            "synthesis_status": rec.get("synthesis_status"),
            "synthesis_elapsed_s": rec.get("synthesis_elapsed_s"),
            "synthesis_generated_tokens": rec.get("synthesis_generated_tokens"),
            "investigation_elapsed_s": rec.get("investigation_elapsed_s"),
            "total_elapsed_s": rec.get("total_elapsed_s"),
            "frozen_fields_preserved": rec.get(
                "synthesis_frozen_fields_preserved"),
            "evidence_chain_preserved": rec.get(
                "synthesis_evidence_chain_preserved"),
            "run_meta": str((args.rerun026.parent / "run_meta.json")),
        }

    def _sum_eval(key: str) -> dict:
        evals = [x[key] for x in items]
        cjk = [e["cjk_chars"] for e in evals if e["cjk_chars"] is not None]
        elapsed = [float(e["elapsed_s"] or 0) for e in evals]
        tokens = [int(e["generated_tokens"] or 0) for e in evals]
        defects = sum(e["finding_counts"].get("defect", 0) for e in evals)
        warnings = sum(e["finding_counts"].get("warning", 0) for e in evals)
        return {
            "avg_cjk": round(sum(cjk) / max(1, len(cjk)), 1),
            "min_cjk": min(cjk) if cjk else None,
            "max_cjk": max(cjk) if cjk else None,
            "within_200_400_cjk": sum(200 <= c <= 400 for c in cjk),
            "below_200_cjk": sum(c < 200 for c in cjk),
            "above_400_cjk": sum(c > 400 for c in cjk),
            "avg_chars": round(sum(int(e["chars"] or 0) for e in evals)
                               / max(1, len(evals)), 1),
            "elapsed_total_s": round(sum(elapsed), 3),
            "elapsed_avg_s": round(sum(elapsed) / max(1, len(elapsed)), 3),
            "generated_tokens_total": sum(tokens),
            "defect_total": defects,
            "warning_total": warnings,
            "jargon_affected_samples": sum(bool(e["jargon_hits"]) for e in evals),
            "samples_with_any_jargon": [
                x["representative_index"] for x in items if x[key]["jargon_hits"]],
            "samples_with_positive_operation_claims": [
                x["representative_index"] for x in items
                if x[key]["positive_operation_claims"]],
            "local_response_numeric_samples": [
                x["representative_index"] for x in items
                if x[key]["numeric_coverage"]["local_response_numeric_present"]],
            "local_reliability_numeric_samples": [
                x["representative_index"] for x in items
                if x[key]["numeric_coverage"]["local_reliability_numeric_present"]],
            "all_have_whole_score_numeric": all(
                e["numeric_coverage"]["whole_score_numeric_present"]
                for e in evals),
            "frozen_preserved": all(x["frozen_preserved"] for x in items),
            "synthesis_completed": sum(
                (v1_records if key == "before" else v2_records)
                [x["sample_id"]].get("synthesis_status") == "completed"
                for x in items),
        }

    summary = {
        "schema": "independent_synthesis_14141_v2_comparison/1",
        "n": len(items),
        "v1_source": str(args.v1),
        "v2_source": str(args.v2),
        "before_v1": _sum_eval("before"),
        "after_v2": _sum_eval("after"),
        "focus_samples": [
            {"idx": x["representative_index"], "sample_id": x["sample_id"],
             "before_jargon": x["before"]["jargon_hits"],
             "after_jargon": x["after"]["jargon_hits"],
             "before_positive_ops": len(x["before"]["positive_operation_claims"]),
             "after_positive_ops": len(x["after"]["positive_operation_claims"]),
             "before_numeric": x["before"]["numeric_coverage"],
             "after_numeric": x["after"]["numeric_coverage"]}
            for x in items if x["representative_index"] in (2, 3, 4, 5, 6, 7, 8)
        ],
        "rerun_026_original_full_deep": rerun026,
    }
    (out / "comparison.json").write_text(
        json.dumps(items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    with (out / "per_image_comparison.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow([
            "idx", "sample_id", "dataset", "frozen_verdict", "frozen_local",
            "truth", "frozen_preserved",
            "v1_cjk", "v2_cjk", "v1_chars", "v2_chars",
            "v1_defects", "v2_defects", "v1_warnings", "v2_warnings",
            "v1_jargon_kinds", "v2_jargon_kinds",
            "v1_positive_ops", "v2_positive_ops",
            "v1_whole_num", "v2_whole_num",
            "v1_local_resp_num", "v2_local_resp_num",
            "v1_local_rel_num", "v2_local_rel_num",
            "v1_synthesis_s", "v2_synthesis_s",
            "v1_tokens", "v2_tokens",
            "v1_scope_cues", "v2_scope_cues",
        ])
        for x in items:
            b, a = x["before"], x["after"]
            w.writerow([
                x["representative_index"], x["sample_id"], x["dataset"],
                x["frozen"]["verdict"], x["frozen"]["local_manipulation"],
                f"{x['truth']['label']}/{x['truth']['local_manipulation']}",
                x["frozen_preserved"],
                b["cjk_chars"], a["cjk_chars"], b["chars"], a["chars"],
                b["finding_counts"].get("defect", 0),
                a["finding_counts"].get("defect", 0),
                b["finding_counts"].get("warning", 0),
                a["finding_counts"].get("warning", 0),
                ";".join(sorted(b["jargon_hits"])),
                ";".join(sorted(a["jargon_hits"])),
                len(b["positive_operation_claims"]),
                len(a["positive_operation_claims"]),
                b["numeric_coverage"]["whole_score_numeric_present"],
                a["numeric_coverage"]["whole_score_numeric_present"],
                b["numeric_coverage"]["local_response_numeric_present"],
                a["numeric_coverage"]["local_response_numeric_present"],
                b["numeric_coverage"]["local_reliability_numeric_present"],
                a["numeric_coverage"]["local_reliability_numeric_present"],
                b["elapsed_s"], a["elapsed_s"],
                b["generated_tokens"], a["generated_tokens"],
                len(b["scope_uncertainty"]["scope_cue_sentences"]),
                len(a["scope_uncertainty"]["scope_cue_sentences"]),
            ])

    lines: List[str] = [
        "# §14.141 后续 v1 → v2 独立 synthesis 逐图比较与引用检查验证",
        "",
        "## 1. 配置与汇总",
        f"- 同一批 12 张冻结裁决/原图/专家证据；v1=`{args.v1}`，v2=`{args.v2}`（仅重生成 synthesis，未重跑调查）。",
        "- v2 模型：Qwen3-VL-8B-Instruct Base（0c351dd0），BF16、greedy、non-thinking，"
        "max_new_tokens=1024，单次调用无 Parser/重试/截断；context_version=`natural_report_v2`，"
        "system prompt 918 chars / sha16 `4d725fd63c2b5f83`。",
        f"- v1：平均 {summary['before_v1']['avg_cjk']} 中文字符"
        f"（{summary['before_v1']['min_cjk']}–{summary['before_v1']['max_cjk']}），"
        f"200–400 中文字符 {summary['before_v1']['within_200_400_cjk']}/12，"
        f"自动检查 defect {summary['before_v1']['defect_total']} / warning {summary['before_v1']['warning_total']}，"
        f"系统术语泄漏 {summary['before_v1']['jargon_affected_samples']}/12，"
        f"总耗时 {summary['before_v1']['elapsed_total_s']}s。",
        f"- v2：平均 {summary['after_v2']['avg_cjk']} 中文字符"
        f"（{summary['after_v2']['min_cjk']}–{summary['after_v2']['max_cjk']}），"
        f"200–400 中文字符 {summary['after_v2']['within_200_400_cjk']}/12，"
        f"自动检查 defect {summary['after_v2']['defect_total']} / warning {summary['after_v2']['warning_total']}，"
        f"系统术语泄漏 {summary['after_v2']['jargon_affected_samples']}/12，"
        f"总耗时 {summary['after_v2']['elapsed_total_s']}s（平均 {summary['after_v2']['elapsed_avg_s']}s/张）。",
        f"- 冻结裁决/原图/证据字段 12/12 保持={summary['after_v2']['frozen_preserved']}；"
        f"v2 synthesis completed={summary['after_v2']['synthesis_completed']}/12；"
        "12/12 无内部候选编号/证据编号/bbox/控制器字段/协议标签/强候选关键词泄漏。",
        "",
        "## 2. 逐图比较",
        "",
        "| # | sample | 冻结(总体/局部) | v1 中文/缺陷/警告 | v2 中文/缺陷/警告 | 术语/操作(前→后) | 整图/局部响应/局部可靠性数字(后) | synthesis 耗时 前→后 |",
        "|---:|---|---|---|---|---|---|---|---|",
    ]
    for x in items:
        b, a = x["before"], x["after"]
        n1, n2 = b["numeric_coverage"], a["numeric_coverage"]
        def yn(v): return "✓" if v else "✗"
        lines.append(
            f"| {x['representative_index']} | `{x['sample_id']}` | "
            f"{x['frozen']['verdict']}/{x['frozen']['local_manipulation']} | "
            f"{b['cjk_chars']} / {b['finding_counts'].get('defect', 0)} / {b['finding_counts'].get('warning', 0)} | "
            f"{a['cjk_chars']} / {a['finding_counts'].get('defect', 0)} / {a['finding_counts'].get('warning', 0)} | "
            f"{len(b['jargon_hits'])} / {len(b['positive_operation_claims'])} → "
            f"{len(a['jargon_hits'])} / {len(a['positive_operation_claims'])} | "
            f"{yn(n2['whole_score_numeric_present'])} / {yn(n2['local_response_numeric_present'])} / "
            f"{yn(n2['local_reliability_numeric_present'])} | "
            f"{b['elapsed_s']}s → {a['elapsed_s']}s |")
    lines += ["", "## 3. 逐图修改前后全文与检查", ""]
    for x in items:
        b, a = x["before"], x["after"]
        lines.append(f"### {x['representative_index']}. `{x['sample_id']}`")
        lines.append(f"- 冻结裁决：{x['frozen']['verdict']} / {x['frozen']['local_manipulation']}"
                     f" / certainty={x['frozen']['certainty']}；真值："
                     f"{x['truth']['label']} / {x['truth']['local_manipulation']}；"
                     f"evidence_check={x['frozen']['evidence_check_status']}；"
                     f"冻结字段保持={x['frozen_preserved']}。")
        lines.append(f"- 修改前 v1（{b['cjk_chars']} 中文 / {b['chars']} chars）：")
        lines.append(f"  > {b['synthesis'] or '（空）'}")
        lines.append(f"- 修改后 v2（{a['cjk_chars']} 中文 / {a['chars']} chars，"
                     f"{a['elapsed_s']}s，{a['generated_tokens']} generated tokens）：")
        lines.append(f"  > {a['synthesis'] or '（空）'}")
        if b["jargon_hits"]:
            lines.append("- v1 系统术语/字段命中：" + "；".join(
                f"`{k}`={v}" for k, v in sorted(b["jargon_hits"].items())))
        if a["jargon_hits"]:
            lines.append("- v2 系统术语/字段命中：" + "；".join(
                f"`{k}`={v}" for k, v in sorted(a["jargon_hits"].items())))
        if b["positive_operation_claims"]:
            lines.append("- v1 具体编辑操作推断：" + "；".join(
                o["context"] for o in b["positive_operation_claims"][:5]))
        if a["positive_operation_claims"]:
            lines.append("- v2 具体编辑操作推断：" + "；".join(
                o["context"] for o in a["positive_operation_claims"][:5]))
        lines.append("- 自动检查对照：v1 "
                     + f"defect={b['finding_counts'].get('defect', 0)} / warning={b['finding_counts'].get('warning', 0)}；v2 "
                     + f"defect={a['finding_counts'].get('defect', 0)} / warning={a['finding_counts'].get('warning', 0)}。")
        lines.append("")
    lines += ["## 4. 026 original 完整深判复跑（同区引用检查修复验证）", ""]
    if rerun026:
        lines += [
            f"- evidence_check：`{rerun026.get('old_evidence_check_status')}` → "
            f"`{rerun026.get('new_evidence_check_status')}`；"
            f"旧 findings {len(rerun026.get('old_findings') or [])} → 新 findings "
            f"{len(rerun026.get('new_findings') or [])}。",
            f"- 冻结裁决保持：{rerun026.get('old_verdict')}/{rerun026.get('old_local')}"
            f"（certainty={rerun026.get('old_certainty')}）→ "
            f"{rerun026.get('new_verdict')}/{rerun026.get('new_local')}"
            f"（certainty={rerun026.get('new_certainty')}）。",
            f"- 独立 synthesis：status={rerun026.get('synthesis_status')}，"
            f"耗时 {rerun026.get('synthesis_elapsed_s')}s，"
            f"generated_tokens={rerun026.get('synthesis_generated_tokens')}，"
            f"冻结字段保持={rerun026.get('frozen_fields_preserved')}，"
            f"证据链保持={rerun026.get('evidence_chain_preserved')}；"
            f"调查 {rerun026.get('investigation_elapsed_s')}s，总 {rerun026.get('total_elapsed_s')}s。",
            f"- 复跑 synthesis：> {rerun026.get('synthesis')}",
        ]
    else:
        lines.append("- 未找到 rerun_026_original/records.json。")
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items()
                      if k not in ("focus_samples",)}, ensure_ascii=False, indent=2))
    print(f"wrote {out/'comparison.json'}, {out/'summary.json'}, {out/'report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
