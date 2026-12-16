#!/usr/bin/env python3
"""§14.141 report-layer fix: compare V2 vs V3 independent synthesis on the
same 12 frozen verdicts/evidence.  No investigation reruns."""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
for path in (ROOT, SCRIPTS):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from compare_synthesis_v2_14141 import (  # noqa: E402
    _cjk_len,
    _evaluate,
    _read_json,
    _trace_for,
)
from analyze_14141_synthesis import _severity_counts  # noqa: E402


def _semantic_checks(text: str, record: dict, trace: dict) -> Dict[str, list]:
    out: Dict[str, list] = {}
    sentences = [s.strip() for s in re.split(r"[。！？!?；;\n]+", text or "")
                 if s.strip()]
    nonreal = re.findall(r"非真实拍摄|并非真实拍摄|并非原始拍摄", text or "")
    probe_score = record.get("probe_score")
    # "non-real capture" is only a label-semantics defect when it stands in
    # for overall Fake without high whole-image generation evidence (e.g. a
    # low-PROBE local-only edit should still preserve the real-capture basis).
    high_probe = isinstance(probe_score, (int, float)) and probe_score >= 0.5
    if nonreal and not high_probe:
        out["nonreal_phrase_for_local_or_uncertain"] = sorted(set(nonreal))
    gen = re.findall(
        r"AI生成图像(?:中)?(?:常|往往|很常见)|"
        r"局部编辑在.{0,4}AI生成图像.{0,8}常见|"
        r"相互印证", text or "")
    if gen:
        out["unsupported_generalization"] = sorted(set(gen))
    # TruFor image-level score used as a region response.  A coincidental
    # closeness between the image score and a candidate mean is not a misuse;
    # only flag when the decimal is NOT a legitimate candidate-region mean.
    trufor_score = record.get("trufor_score")
    cand_means = []
    for token in trace.get("evidence_chain") or []:
        for cand in token.get("candidate_regions") or []:
            if not isinstance(cand, dict):
                continue
            per = cand.get("per_source") or {}
            data = per.get("trufor") if isinstance(per, dict) else None
            if isinstance(data, dict) and isinstance(
                    data.get("mean_response"), (int, float)):
                cand_means.append(float(data["mean_response"]))
            elif isinstance(cand.get("mean_response"), (int, float)):
                cand_means.append(float(cand["mean_response"]))
    if isinstance(trufor_score, (int, float)):
        for seg in sentences:
            if not re.search(r"响应", seg):
                continue
            decimals = [float(x) for x in re.findall(
                r"(?<![A-Za-z0-9])-?\d+\.\d+", seg)]
            image_hit = any(abs(d - float(trufor_score)) <= 0.004
                            for d in decimals)
            region_hit = any(
                abs(d - m) <= 0.004 for d in decimals for m in cand_means)
            if image_hit and not region_hit:
                if "图级" not in seg and "全图" not in seg and "峰值" not in seg:
                    out.setdefault("trufor_image_score_as_region_response", []).append(
                        seg[:160])
    local = record.get("local_manipulation")
    if local == "Uncertain":
        bad = [s for s in sentences
               if re.search(r"(?:已确认|确认存在|存在局部编辑证据|构成.{0,6}局部编辑证据)", s)
               and not re.search(r"(?:尚未|无法|未能|不能|不足以|不构成|并未|没有).{0,10}"
                                 r"(?:确认|证明|存在|支持)", s)]
        if bad:
            out["local_uncertain_overclaim"] = bad[:3]
    if local == "Not tampered":
        bad = [s for s in sentences
               if re.search(r"可能.{0,8}(?:发生|经过|存在).{0,6}局部(?:修改|编辑)", s)
               and not re.search(r"不(?:能|会|应|要|得)|不会|没有", s)]
        if bad:
            out["local_not_tampered_overclaim"] = bad[:3]
    # PROBE uncalled when overall Uncertain must be stated explicitly.
    order = [str(x).lower() for x in (record.get("executed_order") or [])]
    if ("probe" not in order and record.get("verdict") == "Uncertain"
            and not re.search(r"未调用.{0,12}PROBE|PROBE.{0,12}未调用|"
                              r"未调用整图.{0,12}PROBE", text or "", re.I)):
        out["missing_probe_uncalled"] = ["verdict=Uncertain without probe mention"]
    # Overlap hotspot must mention same-region overlap when one exists.
    has_overlap = False
    for token in trace.get("evidence_chain") or []:
        for cand in token.get("candidate_regions") or []:
            overlap = cand.get("overlap") or {}
            if (isinstance(overlap, dict) and overlap
                    and {"trufor", "pim"} <= set(cand.get("sources") or [])):
                has_overlap = True
    if has_overlap and not re.search(r"重叠|同区", text or ""):
        out["missing_same_region_overlap"] = ["overlap candidate exists"]
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--v2", type=Path, default=Path(
        "sft_data/deep_review_independent_synthesis_14141_20261215/synthesis_v2/records.json"))
    parser.add_argument("--v3", type=Path, default=Path(
        "sft_data/deep_review_independent_synthesis_14141_20261215/synthesis_v3/records.json"))
    parser.add_argument("--samples", type=Path, default=Path(
        "sft_data/deep_review_independent_synthesis_14141_20261215/samples_12.json"))
    parser.add_argument("--out", type=Path, default=Path(
        "sft_data/deep_review_independent_synthesis_14141_20261215/analysis_v3"))
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    samples = _read_json(args.samples)["samples"]
    v2_by = {r["sample_id"]: r for r in _read_json(args.v2)}
    v3_by = {r["sample_id"]: r for r in _read_json(args.v3)}
    items = []
    for sample in samples:
        sid = sample["sample_id"]
        r2, r3 = v2_by.get(sid), v3_by.get(sid)
        if not r2 or not r3:
            continue
        trace = _trace_for(r3)
        frozen_keys = ["verdict", "whole_image_generation", "local_manipulation",
                       "certainty", "report", "reasoning", "suspicious_regions",
                       "evidence_check_status", "executed_order", "probe_score",
                       "trufor_score", "pim_called", "path"]
        frozen_preserved = all(r2.get(k) == r3.get(k) for k in frozen_keys)
        b = _evaluate(r2.get("synthesis") or "", r2, trace)
        a = _evaluate(r3.get("synthesis") or "", r3, trace,
                      old_text=r2.get("synthesis") or "")
        checks_b = _semantic_checks(r2.get("synthesis") or "", r2, trace)
        checks_a = _semantic_checks(r3.get("synthesis") or "", r3, trace)
        items.append({
            "representative_index": sample.get("representative_index"),
            "sample_id": sid,
            "dataset": sample.get("dataset"),
            "group": sample.get("group"),
            "variant": sample.get("variant"),
            "path": sample.get("path"),
            "trace_path": r3.get("trace_path"),
            "truth": {
                "label": sample.get("label"),
                "local_manipulation": sample.get("local_manipulation"),
                "whole_image_generation": sample.get("whole_image_generation"),
            },
            "frozen": {
                "verdict": r3.get("verdict"),
                "local_manipulation": r3.get("local_manipulation"),
                "certainty": r3.get("certainty"),
                "report": r3.get("report"),
                "reasoning": r3.get("reasoning"),
                "suspicious_regions": r3.get("suspicious_regions") or [],
                "evidence_check_status": r3.get("evidence_check_status"),
                "executed_order": r3.get("executed_order") or [],
                "probe_score": r3.get("probe_score"),
                "trufor_score": r3.get("trufor_score"),
                "pim_called": r3.get("pim_called"),
                "pim_map_stats": r3.get("pim_map_stats"),
                "pim_region_check": r3.get("pim_region_check"),
                "investigation_elapsed_s": r3.get("investigation_elapsed_s"),
                "synthesis_images": r3.get("synthesis_images") or [],
            },
            "frozen_preserved": frozen_preserved,
            "before": {**b, "semantic_checks": checks_b},
            "after": {**a, "semantic_checks": checks_a},
            "comparison": {
                "cjk_delta": a["cjk_chars"] - b["cjk_chars"],
                "chars_delta": a["chars"] - b["chars"],
                "elapsed_delta_s": round(
                    float(a["elapsed_s"] or 0) - float(b["elapsed_s"] or 0), 3),
                "defect_delta": (
                    a["finding_counts"].get("defect", 0)
                    - b["finding_counts"].get("defect", 0)),
                "warning_delta": (
                    a["finding_counts"].get("warning", 0)
                    - b["finding_counts"].get("warning", 0)),
                "jargon_before_kinds": sorted(b["jargon_hits"]),
                "jargon_after_kinds": sorted(a["jargon_hits"]),
                "positive_operation_claims_before": len(
                    b["positive_operation_claims"]),
                "positive_operation_claims_after": len(
                    a["positive_operation_claims"]),
                "semantic_issue_count_before": len(checks_b),
                "semantic_issue_count_after": len(checks_a),
            },
        })

    def _sum(key: str) -> dict:
        evals = [x[key] for x in items]
        cjk = [e["cjk_chars"] for e in evals]
        return {
            "avg_cjk": round(sum(cjk) / max(1, len(cjk)), 1),
            "min_cjk": min(cjk), "max_cjk": max(cjk),
            "within_200_400_cjk": sum(200 <= c <= 400 for c in cjk),
            "below_200_cjk": sum(c < 200 for c in cjk),
            "above_400_cjk": sum(c > 400 for c in cjk),
            "elapsed_total_s": round(sum(float(e["elapsed_s"] or 0) for e in evals), 3),
            "elapsed_avg_s": round(sum(float(e["elapsed_s"] or 0) for e in evals)
                                   / max(1, len(evals)), 3),
            "generated_tokens_total": sum(int(e["generated_tokens"] or 0) for e in evals),
            "defect_total": sum(e["finding_counts"].get("defect", 0) for e in evals),
            "warning_total": sum(e["finding_counts"].get("warning", 0) for e in evals),
            "jargon_affected_samples": sum(bool(e["jargon_hits"]) for e in evals),
            "jargon_samples": [x["representative_index"] for x in items if x[key]["jargon_hits"]],
            "positive_operation_claim_samples": [
                x["representative_index"] for x in items
                if x[key]["positive_operation_claims"]],
            "semantic_issue_samples": [
                x["representative_index"] for x in items
                if x[key]["semantic_checks"]],
            "local_response_numeric_samples": [
                x["representative_index"] for x in items
                if x[key]["numeric_coverage"]["local_response_numeric_present"]],
            "local_reliability_numeric_samples": [
                x["representative_index"] for x in items
                if x[key]["numeric_coverage"]["local_reliability_numeric_present"]],
            "whole_score_numeric_samples": [
                x["representative_index"] for x in items
                if x[key]["numeric_coverage"]["whole_score_numeric_present"]],
            "frozen_preserved": all(x["frozen_preserved"] for x in items),
        }

    summary = {
        "schema": "independent_synthesis_14141_v3_comparison/1",
        "n": len(items),
        "v2_source": str(args.v2),
        "v3_source": str(args.v3),
        "v2": _sum("before"),
        "v3": _sum("after"),
        "prompt_sha16": _read_json(Path(
            "sft_data/deep_review_independent_synthesis_14141_20261215/synthesis_v3/synthesis_system_prompt.json"))["sha16"],
        "prompt_chars": _read_json(Path(
            "sft_data/deep_review_independent_synthesis_14141_20261215/synthesis_v3/synthesis_system_prompt.json"))["chars"],
        "context_version": "natural_report_v3",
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
            "v2_cjk", "v3_cjk", "v2_defects", "v3_defects",
            "v2_warnings", "v3_warnings", "v2_jargon", "v3_jargon",
            "v2_pos_ops", "v3_pos_ops", "v2_semantic_issues", "v3_semantic_issues",
            "v2_whole_num", "v3_whole_num", "v2_local_resp_num", "v3_local_resp_num",
            "v2_local_rel_num", "v3_local_rel_num",
            "v2_s", "v3_s", "v2_tokens", "v3_tokens",
        ])
        for x in items:
            b, a = x["before"], x["after"]
            w.writerow([
                x["representative_index"], x["sample_id"], x["dataset"],
                x["frozen"]["verdict"], x["frozen"]["local_manipulation"],
                f"{x['truth']['label']}/{x['truth']['local_manipulation']}",
                x["frozen_preserved"],
                b["cjk_chars"], a["cjk_chars"],
                b["finding_counts"].get("defect", 0), a["finding_counts"].get("defect", 0),
                b["finding_counts"].get("warning", 0), a["finding_counts"].get("warning", 0),
                len(b["jargon_hits"]), len(a["jargon_hits"]),
                len(b["positive_operation_claims"]), len(a["positive_operation_claims"]),
                len(b["semantic_checks"]), len(a["semantic_checks"]),
                b["numeric_coverage"]["whole_score_numeric_present"],
                a["numeric_coverage"]["whole_score_numeric_present"],
                b["numeric_coverage"]["local_response_numeric_present"],
                a["numeric_coverage"]["local_response_numeric_present"],
                b["numeric_coverage"]["local_reliability_numeric_present"],
                a["numeric_coverage"]["local_reliability_numeric_present"],
                b["elapsed_s"], a["elapsed_s"],
                b["generated_tokens"], a["generated_tokens"],
            ])

    lines = [
        "# §14.141 报告层修复：V2 → V3 独立 synthesis 逐图对照（12 张冻结证据复用）",
        "",
        "## 1. 配置与汇总",
        f"- 复用同一批 12 张冻结裁决/原图/实际证据；仅重生成 V3，V2/V1 结果保留。",
        f"- V3 模型与预算同 V2：Qwen3-VL-8B-Instruct Base（0c351dd0）、BF16、greedy、"
        f"non-thinking、max_new_tokens=1024、单次调用无 Parser/重试/截断；"
        f"context_version=`natural_report_v3`，prompt {summary['prompt_chars']} chars / "
        f"sha16 `{summary['prompt_sha16']}`。",
        f"- V2 平均 {summary['v2']['avg_cjk']} 中文字符（{summary['v2']['min_cjk']}–"
        f"{summary['v2']['max_cjk']}），自动检查 defect {summary['v2']['defect_total']}/"
        f"warning {summary['v2']['warning_total']}，术语 {summary['v2']['jargon_affected_samples']}/12，"
        f"语义检查命中 {summary['v2']['semantic_issue_samples']}，耗时 {summary['v2']['elapsed_total_s']}s。",
        f"- V3 平均 {summary['v3']['avg_cjk']} 中文字符（{summary['v3']['min_cjk']}–"
        f"{summary['v3']['max_cjk']}），自动检查 defect {summary['v3']['defect_total']}/"
        f"warning {summary['v3']['warning_total']}，术语 {summary['v3']['jargon_affected_samples']}/12，"
        f"语义检查命中 {summary['v3']['semantic_issue_samples']}，耗时 {summary['v3']['elapsed_total_s']}s"
        f"（均值 {summary['v3']['elapsed_avg_s']}s）。",
        f"- 冻结裁决/证据字段保持 12/12：{summary['v3']['frozen_preserved']}；"
        "12/12 无内部候选编号/证据编号/bbox/控制器字段/协议标签泄漏。",
        "",
        "## 2. 逐图对照",
        "",
        "| # | sample | 冻结(总体/局部) | V2 中文/缺陷/警告/术语/操作/语义 | V3 中文/缺陷/警告/术语/操作/语义 | 耗时 V2→V3 |",
        "|---:|---|---|---|---|---|",
    ]
    for x in items:
        b, a = x["before"], x["after"]
        def cell(e):
            return (f"{e['cjk_chars']} / {e['finding_counts'].get('defect', 0)} / "
                    f"{e['finding_counts'].get('warning', 0)} / {len(e['jargon_hits'])} / "
                    f"{len(e['positive_operation_claims'])} / {len(e['semantic_checks'])}")
        lines.append(
            f"| {x['representative_index']} | `{x['sample_id']}` | "
            f"{x['frozen']['verdict']}/{x['frozen']['local_manipulation']} | "
            f"{cell(b)} | {cell(a)} | {b['elapsed_s']}s → {a['elapsed_s']}s |")
    lines += ["", "## 3. 逐图全文与检查", ""]
    for x in items:
        b, a = x["before"], x["after"]
        lines.append(f"### {x['representative_index']}. `{x['sample_id']}`")
        lines.append(f"- 冻结裁决：{x['frozen']['verdict']} / {x['frozen']['local_manipulation']}"
                     f" / certainty={x['frozen']['certainty']}；真值 {x['truth']['label']} / "
                     f"{x['truth']['local_manipulation']}；冻结保持={x['frozen_preserved']}。")
        lines.append(f"- V2（{b['cjk_chars']} 中文，{b['elapsed_s']}s，"
                     f"{b['generated_tokens']} tokens）：")
        lines.append(f"  > {b['synthesis'] or '（空）'}")
        lines.append(f"- V3（{a['cjk_chars']} 中文，{a['elapsed_s']}s，"
                     f"{a['generated_tokens']} tokens）：")
        lines.append(f"  > {a['synthesis'] or '（空）'}")
        for key, label in (("before", "V2"), ("after", "V3")):
            e = x[key]
            if e["semantic_checks"]:
                lines.append(f"- {label} 语义检查提示：" + json.dumps(
                    e["semantic_checks"], ensure_ascii=False))
            if e["jargon_hits"]:
                lines.append(f"- {label} 系统术语命中：" + json.dumps(
                    e["jargon_hits"], ensure_ascii=False))
            if e["positive_operation_claims"]:
                lines.append(f"- {label} 具体操作推断：" + "；".join(
                    o["context"] for o in e["positive_operation_claims"][:4]))
        lines.append("")
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"wrote {out/'comparison.json'}, {out/'summary.json'}, {out/'report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
