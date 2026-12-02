#!/usr/bin/env python3
"""Build the coverage-contrast candidate manifest and scripted trajectories.

Five train-split AutoSplice forged cases:
  * P1-P3: TruFor high response covers only part of the suspicious object;
    the uncovered part affects the local judgment, so PIM is called.
  * N1-N2: TruFor high response covers the key suspicious region with high
    reliability and the original content agrees, so PIM stays available but
    is not called.

The assistant text is scripted; PROBE/TruFor/PIM and all evidence tokens are
real runtime output produced later by run_deep_local_candidates.py.  Truth,
mask and IoU stay in the manifest/review page, never in the dialogue.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
OUT = ROOT / "sft_data/sft_deep_local_20261202/coverage_contrast"
SCREENING = ROOT / "sft_data/sft_candidates_20261127/screening/per_sample.csv"

CASES = [
    {
        "sample_id": "autosplice__60430__1__q95",
        "short_id": "P1",
        "category": "coverage_partial_pim",
        "bbox": [466, 0, 997, 984],
        "visual": "男子举着报纸，画面右侧是人物头部/肩部，下方右手捏住报纸边缘；人物轮廓和报纸/背景过渡偏硬。",
        "suspect": "人物整块可能是后贴内容；右手和人物头部/肩部都需要局部异常与可靠性核对。",
        "hypo": "先测人物区域的异常响应和可靠性，重点看高响应是否覆盖整个疑点。",
        "trufor_obs": "TruFor 的主要响应在右手/手腕（高响应面积约 3.7%），该处可靠性偏低；前臂、肩部附近和头部边缘没有同等响应。",
        "trufor_doubt": "TruFor 只测到手腕，未覆盖前臂、肩部附近和头部边缘；这些未覆盖区域正好是人物剪贴边界，会影响局部判断，需要 PIM 同区域复核。",
        "pim_obs": "PIM 在前臂、肩部附近和头部边缘有额外响应，高响应面积约 13.5%，补出了 TruFor 未覆盖的区域。",
        "final_reason": "TruFor 的局部分数为 {{TRUFOR_SCORE}}，异常图主要响应在右手/手腕，高响应面积约 3.7%，该处可靠性偏低；前臂、肩部附近和头部边缘没有同等响应。PIM 同区域复核的高响应面积约 13.5%，在前臂、肩部附近和头部边缘有额外响应，与 TruFor 的手腕响应、原图人物剪贴边界对齐。TruFor 只覆盖手腕，PIM 补出前臂、肩部附近和头部边缘的额外响应，局部按 Tampered；整图来源未测，保持 Uncertain。",
        "verdict_reason": "TruFor 主要响应在手腕且该处可靠性偏低；PIM 在前臂、肩部附近和头部边缘有额外响应，人物边界与背景不连续。",
        "synthesis": "TruFor 只覆盖右手/手腕且该处可靠性偏低，不能确认前臂、肩部附近和头部边缘；PIM 在这些位置补出额外响应，并与原图人物边界对齐，局部按 Tampered。整图来源未测，保持 Uncertain，总体因局部篡改判 Fake。",
        "report": "人物手腕有 TruFor 主要响应但该处可靠性偏低；PIM 在前臂、肩部附近和头部边缘补出额外响应，局部按篡改；整图来源未测，保持不确定。",
        "certainty": "Medium",
    },
    {
        "sample_id": "autosplice__68120__2__q95",
        "short_id": "P2",
        "category": "coverage_partial_pim",
        "bbox": [0, 48, 988, 989],
        "visual": "男子穿深色西装站在浅色背景前；人物头部、肩部和躯干轮廓与背景分离，西装边缘偏硬。",
        "suspect": "人物整体可能是后贴内容；面部、肩部和躯干都需要局部异常与可靠性核对。",
        "hypo": "先测人物区域的异常响应和可靠性，确认高响应是否覆盖面部之外的身体。",
        "trufor_obs": "TruFor 高响应集中在面部/头部（高响应面积约 8.0%），可靠性图在面部偏青/黄；躯干和手臂只有弱响应，整图可靠性均值约 0.773、低可靠比例约 4.0%。",
        "trufor_doubt": "TruFor 只把面部/头部测成高响应，肩部、躯干和手臂没有被同等级覆盖；这些未覆盖区域是人物剪贴轮廓的一部分，会影响局部判断，需要 PIM 复核。",
        "pim_obs": "PIM 除头部外，部分肩部和躯干也有响应，高响应面积约 25.0%，补出 TruFor 未覆盖的肩部/躯干区域。",
        "final_reason": "TruFor 的局部分数为 {{TRUFOR_SCORE}}，异常图高响应面积约 8.0%，集中在面部/头部，可靠性均值约 0.773、低可靠比例约 4.0%；肩部、躯干和手臂没有同等级高响应。PIM 同区域复核的高响应面积约 25.0%，除头部外，部分肩部和躯干也有响应，补出了 TruFor 未覆盖的肩部/躯干。TruFor 面部响应与 PIM 在部分肩部和躯干的响应、原图人物轮廓相互补充，局部按 Tampered；整图来源未测，保持 Uncertain。",
        "verdict_reason": "TruFor 面部高响应覆盖不足，PIM 除头部外，部分肩部和躯干也有响应；人物轮廓与背景不连续。",
        "synthesis": "TruFor 只覆盖面部/头部且可靠性中等偏低，肩部/躯干仍是疑点；PIM 除头部外，部分肩部和躯干也有响应，局部按 Tampered。整图来源未测，保持 Uncertain，总体因局部篡改判 Fake。",
        "report": "人物面部有 TruFor 高响应但覆盖不足；PIM 除头部外，部分肩部和躯干也有响应，局部按篡改；整图来源未测，保持不确定。",
        "certainty": "Medium",
    },
    {
        "sample_id": "autosplice__62150__1__q95",
        "short_id": "P3",
        "category": "coverage_partial_pim",
        "bbox": [3, 39, 752, 992],
        "visual": "男子穿白色背心站在红色背景和 Capitals 标志前；人物头部、肩臂和躯干边缘与背景过渡偏硬。",
        "suspect": "人物整体可能是后贴内容；头部、肩臂和躯干都需要局部异常与可靠性核对。",
        "hypo": "先测人物区域的异常响应和可靠性，确认高响应是否覆盖头部之外的身体。",
        "trufor_obs": "TruFor 高响应集中在头部/面部（高响应面积约 8.6%），可靠性在头部中等；手臂和躯干边缘没有同等级高响应，整图可靠性均值约 0.856、低可靠比例约 0.5%。",
        "trufor_doubt": "TruFor 只把头部/面部测成高响应，肩臂和躯干边缘没有被覆盖；这些区域与背景的边界同样生硬，未覆盖部分会影响局部判断，需要 PIM 复核。",
        "pim_obs": "PIM 的高响应覆盖头部、肩臂和躯干，高响应面积约 28.1%，补出 TruFor 未覆盖的手臂/躯干边缘。",
        "final_reason": "TruFor 的局部分数为 {{TRUFOR_SCORE}}，异常图高响应面积约 8.6%，集中在头部/面部，可靠性均值约 0.856、低可靠比例约 0.5%；肩臂和躯干边缘没有同等级高响应。PIM 同区域复核的高响应面积约 28.1%，覆盖头部、肩臂和躯干。TruFor 头部响应与 PIM 的肩臂/躯干响应、原图人物边界互相对上，局部按 Tampered；整图来源未测，保持 Uncertain。",
        "verdict_reason": "TruFor 头部高响应覆盖不足，PIM 补出头部、肩臂和躯干高响应；人物轮廓与背景不连续。",
        "synthesis": "TruFor 只覆盖头部/面部，肩臂/躯干边缘仍是疑点；PIM 补出头部、肩臂和躯干高响应，局部按 Tampered。整图来源未测，保持 Uncertain，总体因局部篡改判 Fake。",
        "report": "人物头部有 TruFor 高响应但覆盖不足；PIM 补出头部、肩臂和躯干高响应，局部按篡改；整图来源未测，保持不确定。",
        "certainty": "Medium",
    },
    {
        "sample_id": "autosplice__71090__1__q95",
        "short_id": "N1",
        "category": "coverage_sufficient_no_pim",
        "bbox": [0, 0, 992, 742],
        "visual": "仓库前景是一辆盖着浅色篷布的大卡车；篷布大面积平整，边缘和绑带处有折线，篷布与车体/背景交界偏硬。",
        "suspect": "篷布整体可能有替换/重绘；需要 TruFor 检查篷布主体高响应和可靠性。",
        "hypo": "先测篷布主体区域的异常响应与可靠性，确认高响应是否覆盖主要疑点。",
        "trufor_obs": "TruFor 的高响应覆盖篷布主体（高响应面积约 59.9%），并延伸至上方背景；峰值在篷布边缘/褶皱，可靠性均值约 0.936、低可靠比例 0%；高响应区与篷布内容对齐。",
        "final_reason": "TruFor 的局部分数为 {{TRUFOR_SCORE}}，高于阈值；异常图高响应面积约 59.9%，覆盖篷布主体，并延伸至上方背景，峰值在篷布边缘和褶皱，整图可靠性均值约 0.936、低可靠比例 0%；高响应区域与篷布轮廓、绑带和褶皱位置对得上。未覆盖的少量边缘没有形成独立的高响应疑点，原图内容和可靠性图已经足以支持局部 Tampered；PIM 未调用，因为它只返回异常图，不会补出更强的覆盖判据。整图来源未测，保持 Uncertain。",
        "verdict_reason": "TruFor 高响应覆盖篷布主体并延伸至上方背景，可靠性高，高响应与篷布边缘/褶皱对齐。",
        "synthesis": "TruFor 高响应覆盖篷布主体并延伸至上方背景，可靠性高，原图篷布边界/褶皱与热图对齐，证据足以确认局部 Tampered；PIM 不会提供可靠性图或更强判据，故不调用。整图来源未测，保持 Uncertain，总体因局部篡改判 Fake。",
        "report": "篷布主体及上方背景有高覆盖、高可靠的 TruFor 高响应，局部按篡改；PIM 未调用；整图来源未测，保持不确定。",
        "certainty": "High",
        "no_pim": True,
    },
    {
        "sample_id": "autosplice__55749__0__q95",
        "short_id": "N2",
        "category": "coverage_sufficient_no_pim",
        "bbox": [406, 105, 859, 988],
        "visual": "蛇盘在黄色物体上，黄色物体占据画面右侧；物体边缘与背景/蛇身交界偏硬，表面纹理不连续。",
        "suspect": "黄色物体整体可能是后贴内容；需要 TruFor 检查物体主体高响应与可靠性。",
        "hypo": "先测黄色物体区域的异常响应与可靠性，确认高响应是否覆盖主要疑点。",
        "trufor_obs": "TruFor 的高响应集中在蛇身与黄色物体交界附近（高响应面积约 24.8%），峰值在该交界上缘，可靠性均值约 0.911、低可靠比例约 0.1%；高响应与物体轮廓对齐。",
        "final_reason": "TruFor 的局部分数为 {{TRUFOR_SCORE}}，高于阈值；异常图高响应面积约 24.8%，集中在蛇身与黄色物体交界附近，峰值在该交界上缘，整图可靠性均值约 0.911、低可靠比例约 0.1%；高响应区域与物体轮廓、蛇身接触位置对得上。未覆盖的主要是物体边缘和低响应过渡带，没有形成独立疑点，原图内容和可靠性图已经足以支持局部 Tampered；PIM 未调用，因为它只返回异常图，不会补出更强的覆盖判据。整图来源未测，保持 Uncertain。",
        "verdict_reason": "TruFor 高响应集中在蛇身与黄色物体交界附近，可靠性高，高响应与物体轮廓/蛇身接触位置对齐。",
        "synthesis": "TruFor 高响应集中在蛇身与黄色物体交界附近且可靠性高，原图物体边界/蛇身关系与热图对齐，证据足以确认局部 Tampered；PIM 不会提供可靠性图或更强判据，故不调用。整图来源未测，保持 Uncertain，总体因局部篡改判 Fake。",
        "report": "蛇身与黄色物体交界附近有高覆盖、高可靠的 TruFor 高响应，局部按篡改；PIM 未调用；整图来源未测，保持不确定。",
        "certainty": "High",
        "no_pim": True,
    },
]


def _load_screening() -> dict:
    with SCREENING.open(encoding="utf-8") as handle:
        return {row["sample_id"]: row for row in csv.DictReader(handle)}


def _first_turn(case: dict) -> str:
    bbox = case["bbox"]
    return (
        "<planning>\n"
        f"Suspected Region: {bbox}\n"
        f"Visual Observation: {case['visual']}\n"
        f"Suspected Anomalies: {case['suspect']}\n"
        f"Tool Target & Hypothesis: <call_trufor>{bbox}</call_trufor> —— {case['hypo']}\n"
        "</planning>\n"
        f"<call_trufor>{bbox}</call_trufor>"
    )


def _pim_turn(case: dict) -> str:
    bbox = case["bbox"]
    return (
        "<planning>\n"
        f"Suspected Region: {bbox}\n"
        f"Visual Observation: {case['trufor_obs']}\n"
        f"Suspected Anomalies: {case['trufor_doubt']}\n"
        "Tool Target & Hypothesis: <call_pim></call_pim> —— 同一区域覆盖不足，"
        "调用 PIM 补一张热图复核未覆盖的疑点。\n"
        "</planning>\n"
        "<call_pim></call_pim>"
    )


def _verdict(case: dict) -> str:
    bbox = case["bbox"]
    evidence = ["{{TRUFOR_ID}}"] if case.get("no_pim") else ["{{TRUFOR_ID}}", "{{PIM_ID}}"]
    primary = ["trufor"] if case.get("no_pim") else ["trufor", "pim"]
    verdict = {
        "verdict": "Fake",
        "whole_image_generation": "Uncertain",
        "local_manipulation": "Tampered",
        "suspicious_regions": [{
            "bbox": bbox,
            "reason": case["verdict_reason"],
            "evidence": evidence,
        }],
        "certainty": case["certainty"],
        "primary_evidence": primary,
        "synthesis": case["synthesis"],
        "report": case["report"],
    }
    return (
        "<reasoning>\n" + case["final_reason"] + "\n"
        "</reasoning>\n"
        "<verdict>\n" + json.dumps(verdict, ensure_ascii=False) + "\n"
        "</verdict>"
    )


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    screening = _load_screening()
    manifest_samples, scripts = [], []
    for case in CASES:
        screen = screening[case["sample_id"]]
        if screen["split"] != "train":
            raise SystemExit(f"{case['sample_id']} is not train split")
        manifest_samples.append({
            "sample_id": case["sample_id"],
            "short_id": case["short_id"],
            "category": case["category"],
            "role": "coverage_contrast",
            "review_status": "pending",
            "review_status_label": "待审核",
            "in_training_draft": False,
            "split": "train",
            "path": screen["path"],
            "source_path": screen["source_path"],
            "mask_path": screen["mask_path"],
            "ground_truth": "Fake",
            "whole_truth": "Real",
            "local_truth": "Tampered",
            "task_truth": {"whole_image_generation": "Uncertain",
                           "local_manipulation": "Tampered"},
            "selection_note": (
                "TruFor 只覆盖部分疑点" if not case.get("no_pim")
                else "TruFor 覆盖关键疑点且可靠性充分"),
            "screening_review_only": {
                "trufor_score": float(screen["trufor_score"]),
                "trufor_high_fraction": float(screen["high_response_fraction"]),
                "trufor_confidence_mean": float(screen["confidence_mean"]),
                "trufor_low_confidence_fraction": float(screen["low_confidence_fraction"]),
                "trufor_mask_iou": float(screen["iou"]),
                "pim_high_fraction": (
                    None if case.get("no_pim")
                    else {
                        "autosplice__60430__1__q95": 0.134521484375,
                        "autosplice__68120__2__q95": 0.24976898521505375,
                        "autosplice__62150__1__q95": 0.281344696969697,
                    }[case["sample_id"]]),
            },
        })
        outputs = [_first_turn(case)]
        call_order = ["trufor"]
        if not case.get("no_pim"):
            outputs.append(_pim_turn(case))
            call_order.append("pim")
        outputs.append(_verdict(case))
        scripts.append({
            "sample_id": case["sample_id"],
            "call_order": call_order,
            "outputs": outputs,
            "verdict": {"verdict": "Fake",
                        "whole_image_generation": "Uncertain",
                        "local_manipulation": "Tampered"},
        })
    (OUT / "manifest.json").write_text(
        json.dumps({"schema": "coverage_contrast_manifest/1",
                    "purpose": "coverage-based PIM decision contrast",
                    "samples": manifest_samples},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "candidate_scripts.json").write_text(
        json.dumps({"schema": "coverage_contrast_scripts/1",
                    "assistant_source": "scripted candidate; real experts at runtime",
                    "samples": scripts},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (OUT / "samples.csv").open("w", newline="", encoding="utf-8") as handle:
        fields = ["short_id", "sample_id", "category", "review_status",
                  "in_training_draft", "ground_truth", "local_truth",
                  "call_order", "path", "mask_path", "trufor_score",
                  "trufor_high_fraction", "trufor_confidence_mean",
                  "pim_high_fraction"]
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for sample, script in zip(manifest_samples, scripts):
            row = dict(sample)
            row["call_order"] = "→".join(script["call_order"])
            row.update({key: sample["screening_review_only"].get(key)
                        for key in ("trufor_score", "trufor_high_fraction",
                                    "trufor_confidence_mean", "pim_high_fraction")})
            writer.writerow({key: row.get(key) for key in fields})
    print(json.dumps({
        "out": str(OUT),
        "samples": len(manifest_samples),
        "pim_cases": sum(1 for s in scripts if "pim" in s["call_order"]),
        "no_pim_cases": sum(1 for s in scripts if "pim" not in s["call_order"]),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
