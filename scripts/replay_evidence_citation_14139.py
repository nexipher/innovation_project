#!/usr/bin/env python3
"""§14.139 replay: validate structured suspicious_regions citation checks on
existing §14.138 real traces and counterfactual legal/illegal mutations."""
from __future__ import annotations

import copy
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from state_machine.controller import (  # noqa: E402
    _latest_candidate_regions,
    _same_region_citation_findings,
    _structured_region_citation_findings,
)
from utils.parser import Parser  # noqa: E402

C_DIR = ROOT / "sft_data/deep_review_delivery_14138_20261215"
OUT = ROOT / "sft_data/deep_review_evidence_citation_14139_20261215/analysis"
FOCUS = [
    "eb_gen_016_letter_style_real__original",
    "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95",
    "mnw__Real__DIV2K_valid_HR__0879__q95",
    "autosplice__44747__edited",
    "eb_gen_024_cat__edited",
    "eb_gen_026_bird__edited",
    "eb_gen_026_bird__original",
    "columbia__canong3_kodakdcs330_sub_13__edited",
]


def load_records():
    rows = []
    for batch in ("batch1", "batch2"):
        rows.extend(json.loads((C_DIR / batch / "records.json").read_text(
            encoding="utf-8")))
    return rows


def final_output(trace: dict) -> str:
    gpt = [turn.get("value") or "" for turn in trace.get("conversations") or []
           if turn.get("from") == "gpt"]
    return gpt[-1] if gpt else ""


def compose_output(original_output: str, verdict: dict) -> str:
    reasoning = Parser.parse_reasoning(original_output) or ""
    return ("<reasoning>" + reasoning + "</reasoning>\n<verdict>"
            + json.dumps(verdict, ensure_ascii=False) + "</verdict>")


def run_check(output: str, verdict: dict, trace: dict):
    chain = trace.get("evidence_chain") or []
    candidates = _latest_candidate_regions(chain)
    structured = _structured_region_citation_findings(
        output, verdict, candidates, chain)
    textual = _same_region_citation_findings(output, candidates)
    return structured, textual


def _codes(findings):
    return [f.get("code") or f.get("kind") for f in findings]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    records = load_records()
    by_id = {row["sample_id"]: row for row in records}
    truth_samples = json.loads((C_DIR / "samples_60.json").read_text(
        encoding="utf-8"))["samples"]
    truth_by_id = {sample["sample_id"]: sample for sample in truth_samples}
    missing_truth_ids = sorted(set(by_id) - set(truth_by_id))
    if missing_truth_ids:
        raise SystemExit(
            f"samples_60.json missing sample truth: {missing_truth_ids}")
    traces = {}
    for sid, row in by_id.items():
        traces[sid] = json.loads((ROOT / row["trace_path"]).read_text(
            encoding="utf-8"))
    baseline_rows = []
    baseline_summary = {
        "n": len(records),
        "truth_source": str(
            (C_DIR / "samples_60.json").relative_to(ROOT)),
        "truth_sample_count": len(truth_by_id),
        "truth_label_counts": dict(Counter(
            sample.get("label") for sample in truth_samples)),
        "truth_local_counts": dict(Counter(
            sample.get("local_manipulation") for sample in truth_samples)),
        "samples_with_structured_findings": [],
        "samples_with_text_findings": [],
        "suspicious_region_samples": [],
    }
    for row in records:
        sid = row["sample_id"]
        truth = truth_by_id[sid]
        trace = traces[sid]
        output = final_output(trace)
        verdict = Parser.parse_verdict(output) or {}
        structured, textual = run_check(output, verdict, trace)
        if verdict.get("suspicious_regions"):
            baseline_summary["suspicious_region_samples"].append(sid)
        if structured:
            baseline_summary["samples_with_structured_findings"].append(sid)
        if textual:
            baseline_summary["samples_with_text_findings"].append(sid)
        baseline_rows.append({
            "sample_id": sid,
            "truth_label": truth.get("label"),
            "truth_local": truth.get("local_manipulation"),
            "verdict": verdict.get("verdict"),
            "local": verdict.get("local_manipulation"),
            "suspicious_regions": verdict.get("suspicious_regions") or [],
            "structured_findings": structured,
            "text_findings": textual,
        })

    focus_rows = []
    for sid in FOCUS:
        row = by_id[sid]
        truth = truth_by_id[sid]
        trace = traces[sid]
        output = final_output(trace)
        verdict = Parser.parse_verdict(output) or {}
        structured, textual = run_check(output, verdict, trace)
        focus_rows.append({
            "sample_id": sid,
            "truth": f"{truth.get('label')}/{truth.get('local_manipulation')}",
            "truth_label": truth.get("label"),
            "truth_local": truth.get("local_manipulation"),
            "final": f"{verdict.get('verdict')}/{verdict.get('local_manipulation')}",
            "final_label": verdict.get("verdict"),
            "final_local": verdict.get("local_manipulation"),
            "order": row.get("executed_order") or [],
            "suspicious_regions": verdict.get("suspicious_regions") or [],
            "structured_finding_codes": _codes(structured),
            "text_finding_codes": _codes(textual),
        })

    def verdict_of(sid):
        return copy.deepcopy(Parser.parse_verdict(final_output(traces[sid])) or {})

    def out_of(sid):
        return final_output(traces[sid])

    # Counterfactual mutations on real traces.
    mutations = []

    def add_mutation(name, sid, description, expected_codes, output, verdict):
        structured, textual = run_check(output, verdict, traces[sid])
        codes = _codes(structured) + _codes(textual)
        mutations.append({
            "name": name,
            "base_sample": sid,
            "description": description,
            "expected_codes": expected_codes,
            "actual_codes": codes,
            "passed": sorted(codes) == sorted(expected_codes),
            "structured_findings": structured,
            "text_findings": textual,
        })

    # 1. 016 original baseline (naturally triggered error)
    add_mutation(
        "016_original_baseline", FOCUS[0],
        "real §14.138 trace: text says PIM c4 non-overlap, region c1 registers PIM id",
        ["text_structured_same_region_conflict"],
        out_of(FOCUS[0]), verdict_of(FOCUS[0]))

    # 2. 016 original repaired: remove PIM id from c1 evidence (single TruFor legal)
    v = verdict_of(FOCUS[0])
    v["suspicious_regions"][0]["evidence"] = ["E-fd5c372ea4"]
    add_mutation(
        "016_remove_pim_id_legal_single", FOCUS[0],
        "same trace with PIM id removed from c1 region evidence; TruFor single support legal",
        [], compose_output(out_of(FOCUS[0]), v), v)

    # 3. 016 original legal separate regions: c1 TruFor and c4 PIM
    v = verdict_of(FOCUS[0])
    v["suspicious_regions"] = [
        {"bbox": [946, 854, 1000, 991],
         "reason": "TruFor c1 支持该区域，单专家可支持局部 Tampered",
         "evidence": ["E-fd5c372ea4"]},
        {"bbox": [710, 558, 845, 1000],
         "reason": "PIM c4 为另一区域的独立异常发现",
         "evidence": ["E-7730d40adf"]},
    ]
    add_mutation(
        "016_separate_regions_legal", FOCUS[0],
        "same trace with c1/TruFor and c4/PIM listed as two separate regions",
        [], compose_output(out_of(FOCUS[0]), v), v)

    # 4. 016 corrected dual: explicit positive same-region text, keep both ids
    old_phrase = (
        "PIM 的 c4 候选区域（[710, 558, 845, 1000]）响应值为 0.766（区域响应明显），"
        "与 TruFor 的 c1 候选区域在空间上不重叠，但 PIM 在该区域的响应值较高，"
        "表明该区域也可能存在局部编辑。")
    new_phrase = (
        "TruFor 的 c1 候选与 PIM 在请求框 c1 内的响应区域存在实际同区重叠"
        "（mask IoU 0.509，overlap 高响应像素 3094），同区支持该区域；"
        "PIM 独立候选 c4 位于另一区域。")
    reasoning = Parser.parse_reasoning(out_of(FOCUS[0])) or ""
    positive = reasoning.replace(old_phrase, new_phrase)
    v = verdict_of(FOCUS[0])
    v["synthesis"] = str(v.get("synthesis") or "").replace(
        old_phrase, new_phrase)
    v["suspicious_regions"][0]["reason"] = (
        "TruFor c1 与 PIM 请求框 c1 存在实际同区重叠，同区支持该区域")
    add_mutation(
        "016_corrected_positive_dual_legal", FOCUS[0],
        "same trace, text corrected to state actual c1 PIM overlap; dual ids kept",
        [], "<reasoning>" + positive + "</reasoning>\n<verdict>"
        + json.dumps(v, ensure_ascii=False) + "</verdict>", v)

    # 5. 024 edited baseline: single TruFor + explicit PIM no-same-region text
    add_mutation(
        "024_edited_baseline_legal", "eb_gen_024_cat__edited",
        "real trace: c1 evidence only TruFor, text says PIM no同区支持",
        [], out_of("eb_gen_024_cat__edited"), verdict_of("eb_gen_024_cat__edited"))

    # 6. 024 edited counterfactual wrong PIM citation (not naturally triggered)
    v = verdict_of("eb_gen_024_cat__edited")
    v["suspicious_regions"][0]["evidence"] = [
        "E-1193a6a5c6", "E-8aad6de6aa"]
    add_mutation(
        "024_edited_add_wrong_pim_id", "eb_gen_024_cat__edited",
        "real trace mutation: add PIM E-8aad6de6aa to TruFor-only c1 region",
        ["evidence_candidate_mismatch"],
        compose_output(out_of("eb_gen_024_cat__edited"), v), v)

    # 7. 44747 edited counterfactual legal dual same-region region
    v = verdict_of("autosplice__44747__edited")
    v["suspicious_regions"] = [{
        "bbox": [641, 370, 887, 544],
        "reason": "TruFor 和 PIM 高响应区域高度重叠（mask IoU 0.897），同区支持",
        "evidence": ["E-aecf59fad5", "E-abb78762e8"],
    }]
    add_mutation(
        "44747_edited_legal_true_dual", "autosplice__44747__edited",
        "real trace mutation: add true dual same-region region using merged c1 IDs",
        [], compose_output(out_of("autosplice__44747__edited"), v), v)

    # 8. 026 edited baseline: legal single-expert Tampered
    add_mutation(
        "026_edited_baseline_single_expert_legal", "eb_gen_026_bird__edited",
        "real trace: single TruFor region supports Tampered, PIM not cited",
        [], out_of("eb_gen_026_bird__edited"), verdict_of("eb_gen_026_bird__edited"))

    # 9. Columbia13 edited baseline: legal true dual same-region
    add_mutation(
        "columbia13_baseline_true_dual_legal",
        "columbia__canong3_kodakdcs330_sub_13__edited",
        "real trace: merged c1 per_source both, overlap 196200, dual evidence",
        [], out_of("columbia__canong3_kodakdcs330_sub_13__edited"),
        verdict_of("columbia__canong3_kodakdcs330_sub_13__edited"))

    # 10. No-suspicious-region baseline samples (Firefly, 0879, 026 original)
    for sid in (FOCUS[1], FOCUS[2], FOCUS[6]):
        add_mutation(
            f"baseline_no_region_{sid.split('__')[0]}_{len(mutations)}", sid,
            "real trace with empty suspicious_regions: checker must not fire",
            [], out_of(sid), verdict_of(sid))

    payload = {
        "schema": "deep_review_evidence_citation_14139_replay/1",
        "baseline_full60": {
            "summary": baseline_summary,
            "rows": baseline_rows,
        },
        "focus8_baseline": focus_rows,
        "counterfactual_mutations": mutations,
        "all_mutations_passed": all(item["passed"] for item in mutations),
    }
    (OUT / "trace_replay.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    lines = [
        "# §14.139 §14.138 真实 trace 引用校验回放",
        "",
        f"- 真值来源：`{baseline_summary['truth_source']}`（{baseline_summary['truth_sample_count']} 张，按 sample_id 关联；标签分布 {baseline_summary['truth_label_counts']}，局部真值分布 {baseline_summary['truth_local_counts']}）",
        f"- 60 图回放：结构化发现样本 {baseline_summary['samples_with_structured_findings']}",
        f"- 60 图文本同区检查发现样本：{baseline_summary['samples_with_text_findings']}",
        f"- 有 suspicious_regions 样本：{len(baseline_summary['suspicious_region_samples'])}",
        f"- 反事实回放全部通过：{payload['all_mutations_passed']}",
        "",
        "## 8 焦点样本回放",
        "| sample | truth | final | order | structured codes | text codes | suspicious_regions |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in focus_rows:
        lines.append(
            f"| {row['sample_id']} | {row['truth']} | {row['final']} | "
            f"{'>'.join(row['order'])} | "
            f"{','.join(row['structured_finding_codes']) or '—'} | "
            f"{','.join(row['text_finding_codes']) or '—'} | "
            f"{json.dumps(row['suspicious_regions'], ensure_ascii=False)} |")
    lines += [
        "",
        "## 反事实/合法边界回放",
        "| mutation | base sample | expected | actual | passed | description |",
        "|---|---|---|---|---|---|",
    ]
    for item in mutations:
        lines.append(
            f"| {item['name']} | {item['base_sample']} | "
            f"{','.join(item['expected_codes']) or '[]'} | "
            f"{','.join(item['actual_codes']) or '[]'} | "
            f"{item['passed']} | {item['description']} |")
    (OUT / "trace_replay.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({
        "baseline_samples_with_structured": baseline_summary[
            "samples_with_structured_findings"],
        "baseline_samples_with_text": baseline_summary[
            "samples_with_text_findings"],
        "mutations": [(m["name"], m["passed"], m["actual_codes"])
                      for m in mutations],
        "all_mutations_passed": payload["all_mutations_passed"],
        "out": str(OUT),
    }, ensure_ascii=False, indent=2))
    return 0 if payload["all_mutations_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
