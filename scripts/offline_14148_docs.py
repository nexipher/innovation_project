#!/usr/bin/env python3
"""§14.148 Markdown/docs generation for difficulty, code/prompt tendency, cases, report, README."""
from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import analyze_offline_14148 as core
import offline_14148_report as rep
from offline_14148_report import (
    MANUAL, fmt_num, fmt_pct, md_table, truncate, FIRST_CALL_TRIAGE_DEF,
    PIM_NECESSITY_DEF, PIM_CONTRIBUTION_DEF,
)
from analyze_offline_14148 import (
    ANA, B_DIR, C_DIR, OUT, ROOT, SAMPLES_16, SAMPLES_200, PER_IMAGE_200,
    SUMMARY_200, SHORT,
)

# ---------------------------------------------------------------------------
# Difficulty
# ---------------------------------------------------------------------------

def _d200_extra() -> dict:
    rows = core._d200_rows()
    tam = [r for r in rows if r["truth_local"] == "Tampered"]
    nt = [r for r in rows if r["truth_local"] == "Not tampered"]
    tp = sum(1 for r in tam if (r["trufor_score"] or 0) >= 0.5)
    fp = sum(1 for r in nt if (r["trufor_score"] or 0) >= 0.5)
    fn = sum(1 for r in tam if (r["trufor_score"] or 0) < 0.5)
    tn = sum(1 for r in nt if (r["trufor_score"] or 0) < 0.5)
    by_ds = {}
    for ds in sorted(set(r["dataset"] for r in rows)):
        rs = [r for r in rows if r["dataset"] == ds]
        gvals = [r["groups"].get("G_auto_deep") for r in rs
                 if (r["groups"].get("G_auto_deep") or {}).get("available")]
        tam_ds = [r for r in rs if r["truth_local"] == "Tampered"]
        nt_ds = [r for r in rs if r["truth_local"] == "Not tampered"]
        by_ds[ds] = {
            "n": len(rs),
            "edited_n": len(tam_ds),
            "G_overall_correct_n": sum(1 for v in gvals if v.get("overall_correct")),
            "G_local_correct_n": sum(1 for v in gvals if v.get("local_correct")),
            "G_edited_detected_n": sum(1 for v in gvals if v.get("local_outcome") == "correct"
                                       and False),
            "G_local_outcomes": dict(Counter(v.get("local_outcome") for v in gvals)),
            "G_iou_bbox_mean": core.mean(v.get("region_iou_bbox") for v in gvals),
            "G_iou_pixel_mean": core.mean(v.get("region_iou_mask") for v in gvals),
            "G_pim_called_n": sum(1 for v in gvals if v.get("pim_called")),
            "G_three_expert_n": sum(1 for v in gvals if (v.get("expert_calls") or 0) >= 3),
            "G_first_probe_n": sum(1 for v in gvals if v.get("first_tool") == "probe"),
        }
    return {
        "trufor_local_error": {
            "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "error_n": fp + fn,
            "error_rate": round((fp + fn) / len(rows), 4),
            "edited_miss_rate": round(fn / len(tam), 4) if tam else None,
            "unedited_fp_rate": round(fp / len(nt), 4) if nt else None,
        },
        "by_dataset": by_ds,
    }


def write_difficulty(difficulty: dict, rows16: List[dict]):
    (ANA / "difficulty_comparison.json").write_text(
        json.dumps(difficulty, ensure_ascii=False, indent=2), encoding="utf-8")
    d200_extra = _d200_extra()
    s16 = difficulty["groups"]["g16_14141_A"]
    s44 = difficulty["groups"]["g44_14141_A"]
    s60 = difficulty["groups"]["g60_14141_A"]
    c16 = difficulty["g16_14147_C"]
    d200 = difficulty["g200_14142_overall"]
    d200_tf = d200_extra["trufor_local_error"]
    tests = difficulty.get("tests_16_vs_44_exploratory") or {}
    G_OV = SUMMARY_200["metrics"]["G_auto_deep"]["overall"]
    G_LOC = SUMMARY_200["metrics"]["G_auto_deep"]["local"]

    lines = [
        "# §14.148 16 张 / 剩余 44 张 / 原 200 张难度与选择偏差比较", "",
        "优先口径：§14.141 原 60 图 Base（A 版）按 `samples_16.json` 的 sample_id 分为 16 张与剩余 44 张（同一版本/提示/专家缓存，唯一差异是样本本身）；§14.147 C 16 与 §14.142 200 图作为版本/规模参照。",
        "真值来源：samples_16 / samples_60 / samples_200 的 label、local_manipulation、mask_path；§14.141/§14.147 records 的 local_manipulation 已被预测覆盖，不作为真值。",
        "",
        "## 1. 原 16 张来源与选择方式（追溯）", "",
        "- `samples_16.json` 元数据：`original §14.114/§14.115/§14.124 16 representative samples, selected by sample_id from §14.141 samples_60.json`；manifest 记录 group 标注：obvious 6（51724 authentic、55762 edited、024 original、024 edited、110 gecko、51724 edited）、subtle 2（columbia sub19 edited、44747 edited）、mid 3（67476 edited、026 original、026 edited）、Real 3（0858、0824、3aac Real）、SD15 1、Midjourney 1。",
        "- 历史 §14.146/§14.147 计划均写明“先用原16张代表样本（§14.114/§14.115/§14.124 清单）做小批验证/快速迭代，不扩完整60图”；现有记录未发现随机种子或概率抽样规则，属于按明显/细微/中等分组挑选的代表样本，不是从 60 张随机抽样。",
        "- 因而 16 张在编辑比例（8/16=50% vs 60 图 18/60=30%）、生成图/真图比例、数据集构成（AutoSplice 5、EditBench 5、GenImage 3、MNW 2、Columbia 1）上均非 60 图的无偏缩影；历史 §14.120/§14.146/§14.147 均记录过 16 与其余 44 在局部/定位上的分化，本报告以 §14.141 同版本重算为准。",
        "",
        "## 2. 核心指标对照（16 vs 44 vs 60；C16 与 200 参照）", "",
    ]

    def row_metric(name, f16, f44, f60, fc16, f200):
        return [name, f16, f44, f60, fc16, f200]

    table = [
        row_metric("n", s16["n"], s44["n"], s60["n"], c16["n"], d200["n"]),
        row_metric("数据集", s16["dataset_counts"], s44["dataset_counts"], s60["dataset_counts"], "同16", d200["dataset_counts"]),
        row_metric("Fake / Real", f"{s16['fake_n']}/{s16['real_n']}", f"{s44['fake_n']}/{s44['real_n']}", f"{s60['fake_n']}/{s60['real_n']}", f"{c16['fake_n']}/{c16['real_n']}", f"{d200['fake_n']}/{d200['real_n']}"),
        row_metric("编辑图比例", f"{s16['edited_n']}/{s16['n']}={fmt_pct(s16['edited_n']/s16['n'])}", f"{s44['edited_n']}/{s44['n']}={fmt_pct(s44['edited_n']/s44['n'])}", f"{s60['edited_n']}/{s60['n']}={fmt_pct(s60['edited_n']/s60['n'])}", f"{c16['edited_n']}/{c16['n']}={fmt_pct(c16['edited_n']/c16['n'])}", f"{d200['edited_n']}/{d200['n']}={fmt_pct(d200['edited_n']/d200['n'])}"),
        row_metric("PROBE 分数档 [0,.2)/[.2,.4)/[.4,.6)/[.6,.8)/[.8,1]",
                   json.dumps(s16["probe_bands"], ensure_ascii=False),
                   json.dumps(s44["probe_bands"], ensure_ascii=False),
                   json.dumps(s60["probe_bands"], ensure_ascii=False),
                   json.dumps(c16["probe_bands"], ensure_ascii=False),
                   json.dumps(d200["probe_bands"], ensure_ascii=False)),
        row_metric("PROBE 临界 [.4,.6) 比例", fmt_pct(s16["probe_borderline_0.4_0.6_rate"]), fmt_pct(s44["probe_borderline_0.4_0.6_rate"]), fmt_pct(s60["probe_borderline_0.4_0.6_rate"]), fmt_pct(c16["probe_borderline_0.4_0.6_n"]/c16["n"] if c16.get("n") else None), fmt_pct(d200["probe_borderline_0.4_0.6_rate"])),
        row_metric("PROBE 均值/中位", f"{fmt_num(s16['probe_mean'])}/{fmt_num(s16['probe_median'])}", f"{fmt_num(s44['probe_mean'])}/{fmt_num(s44['probe_median'])}", f"{fmt_num(s60['probe_mean'])}/{fmt_num(s60['probe_median'])}", f"{fmt_num(c16['probe_mean'])}/{fmt_num(c16['probe_median'])}", f"{fmt_num(d200['probe_mean'])}/{fmt_num(d200['probe_median'])}"),
        row_metric("TruFor 图级均值/中位", f"{fmt_num(s16['trufor_score_mean'])}/{fmt_num(s16['trufor_score_median'])}", f"{fmt_num(s44['trufor_score_mean'])}/{fmt_num(s44['trufor_score_median'])}", f"{fmt_num(s60['trufor_score_mean'])}/{fmt_num(s60['trufor_score_median'])}", f"{fmt_num(c16['trufor_score_mean'])}/{fmt_num(c16['trufor_score_median'])}", f"{fmt_num(d200['trufor_score_mean'])}/{fmt_num(d200['trufor_score_median'])}"),
        row_metric("TruFor ≥.5 张数", s16["trufor_score_ge_0.5_n"], s44["trufor_score_ge_0.5_n"], s60["trufor_score_ge_0.5_n"], c16["trufor_score_ge_0.5_n"], d200["trufor_score_ge_0.5_n"]),
        row_metric("TruFor 候选响应均值/可靠性均值", f"{fmt_num(s16['trufor_cand_response_mean'])}/{fmt_num(s16['trufor_cand_reliability_mean'])}", f"{fmt_num(s44['trufor_cand_response_mean'])}/{fmt_num(s44['trufor_cand_reliability_mean'])}", f"{fmt_num(s60['trufor_cand_response_mean'])}/{fmt_num(s60['trufor_cand_reliability_mean'])}", "同16专家缓存", "无逐候选（200仅map/region摘要）"),
        row_metric("候选响应≥.75 比例", fmt_pct(s16["trufor_cand_response_ge_0.75_rate"]), fmt_pct(s44["trufor_cand_response_ge_0.75_rate"]), fmt_pct(s60["trufor_cand_response_ge_0.75_rate"]), "同16", f"map高响应存在 {d200['trufor_high_response_n']}/{d200['n']}={fmt_pct(d200['trufor_high_response_rate'])}"),
        row_metric("强候选样本数/比例", f"{s16['trufor_strong_samples_n']}/{s16['n']}={fmt_pct(s16['trufor_strong_samples_rate'])}", f"{s44['trufor_strong_samples_n']}/{s44['n']}={fmt_pct(s44['trufor_strong_samples_rate'])}", f"{s60['trufor_strong_samples_n']}/{s60['n']}={fmt_pct(s60['trufor_strong_samples_rate'])}", "同16专家缓存", "无逐候选（高响应+可靠性≥.6 样本见下）"),
        row_metric("高响应低可靠候选比例 / 样本比例", f"{s16['trufor_high_resp_low_rel_candidate_rate']:.3f} / {s16['trufor_high_resp_low_rel_samples_n']}/{s16['n']}={fmt_pct(s16['trufor_high_resp_low_rel_samples_rate'])}", f"{s44['trufor_high_resp_low_rel_candidate_rate']:.3f} / {s44['trufor_high_resp_low_rel_samples_n']}/{s44['n']}={fmt_pct(s44['trufor_high_resp_low_rel_samples_rate'])}", f"{s60['trufor_high_resp_low_rel_candidate_rate']:.3f} / {s60['trufor_high_resp_low_rel_samples_n']}/{s60['n']}={fmt_pct(s60['trufor_high_resp_low_rel_samples_rate'])}", "同16", f"map高响应低可靠 {d200['trufor_high_response_low_reliability_n']}/{d200['n']}={fmt_pct(d200['trufor_high_response_low_reliability_rate'])}"),
        row_metric("多候选样本比例", f"{s16['trufor_multi_candidate_samples']}/{s16['n']}={fmt_pct(s16['trufor_multi_candidate_rate'])}", f"{s44['trufor_multi_candidate_samples']}/{s44['n']}={fmt_pct(s44['trufor_multi_candidate_rate'])}", f"{s60['trufor_multi_candidate_samples']}/{s60['n']}={fmt_pct(s60['trufor_multi_candidate_rate'])}", "同16", "无逐候选（200指标缺失/不可比）"),
        row_metric("TruFor map high_frac 均值", fmt_num(s16["trufor_map_high_fraction_mean"]), fmt_num(s44["trufor_map_high_fraction_mean"]), fmt_num(s60["trufor_map_high_fraction_mean"]), "同16", fmt_num(d200["trufor_map_high_fraction_mean"])),
        row_metric("TruFor map 低可靠像素比例均值", fmt_num(s16["trufor_map_low_confidence_fraction_mean"]), fmt_num(s44["trufor_map_low_confidence_fraction_mean"]), fmt_num(s60["trufor_map_low_confidence_fraction_mean"]), "同16", fmt_num(d200["trufor_low_confidence_fraction_mean"])),
        row_metric("TruFor 专家局部错误率（≥.5 判 Tampered）", f"{s16['trufor_local_expert_error']['error_n']}/{s16['n']}={fmt_pct(s16['trufor_local_expert_error']['error_rate'])}（TP{s16['trufor_local_expert_error']['tp']}/FP{s16['trufor_local_expert_error']['fp']}/FN{s16['trufor_local_expert_error']['fn']}）", f"{s44['trufor_local_expert_error']['error_n']}/{s44['n']}={fmt_pct(s44['trufor_local_expert_error']['error_rate'])}（TP{s44['trufor_local_expert_error']['tp']}/FP{s44['trufor_local_expert_error']['fp']}/FN{s44['trufor_local_expert_error']['fn']}）", f"{s60['trufor_local_expert_error']['error_n']}/{s60['n']}={fmt_pct(s60['trufor_local_expert_error']['error_rate'])}", "同16", f"{d200_tf['error_n']}/{d200['n']}={fmt_pct(d200_tf['error_rate'])}（TP{d200_tf['tp']}/FP{d200_tf['fp']}/FN{d200_tf['fn']}）"),
        row_metric("TruFor top 候选定位（编辑图 pixel IoU 均值/命中≥.1）", f"{fmt_num(s16['trufor_top_candidate_loc_edited']['iou_pixel_mean'])} / {s16['trufor_top_candidate_loc_edited']['hit_iou_ge_0.1_n']}/{s16['trufor_top_candidate_loc_edited']['n']}", f"{fmt_num(s44['trufor_top_candidate_loc_edited']['iou_pixel_mean'])} / {s44['trufor_top_candidate_loc_edited']['hit_iou_ge_0.1_n']}/{s44['trufor_top_candidate_loc_edited']['n']}", f"{fmt_num(s60['trufor_top_candidate_loc_edited']['iou_pixel_mean'])} / {s60['trufor_top_candidate_loc_edited']['hit_iou_ge_0.1_n']}/{s60['trufor_top_candidate_loc_edited']['n']}", "同16", "B_trufor 地图指标：IoU bbox .5037/pixel .4445（summary）"),
        row_metric("PIM/TruFor 同区支持（PIM 调用内）", f"{s16['pim_same_region_n']}/{s16['pim_called_n']}", f"{s44['pim_same_region_n']}/{s44['pim_called_n']}", f"{s60['pim_same_region_n']}/{s60['pim_called_n']}", "C 16 见 pim_contribution", f"同区候选 {d200['trufor_pim_high_same_region_n']}/{d200['n']}={fmt_pct(d200['trufor_pim_high_same_region_rate'])}（全部200，非仅PIM调用）"),
        row_metric("Base 总体正确/弃权/真图FP/Fake检出", f"{s16['overall_correct_n']}/{s16['n']}、{s16['overall_abstain_n']}、{s16['real_fp_n']}、{s16['fake_detected_n']}", f"{s44['overall_correct_n']}/{s44['n']}、{s44['overall_abstain_n']}、{s44['real_fp_n']}、{s44['fake_detected_n']}", f"{s60['overall_correct_n']}/{s60['n']}、{s60['overall_abstain_n']}、{s60['real_fp_n']}、{s60['fake_detected_n']}", f"{c16['overall_correct_n']}/{c16['n']}、{c16['overall_abstain_n']}、{c16['real_fp_n']}、{c16['fake_detected_n']}", f"G {G_OV['correct']}/{d200['n']}、{G_OV['active_abstain']}、{G_OV['real_false_positive']}、{G_OV['fake_detected']}"),
        row_metric("Base 局部正确/Tampered 编辑/未编辑FP/编辑弃权/未编辑弃权", f"{s16['local_correct_n']}/{s16['n']}、{s16['local_tampered_edited_n']}/{s16['tampered_n']}、{s16['local_fp_unedited_n']}/{s16['not_tampered_n']}、{s16['local_abstain_edited_n']}/{s16['tampered_n']}、{s16['local_abstain_unedited_n']}/{s16['not_tampered_n']}", f"{s44['local_correct_n']}/{s44['n']}、{s44['local_tampered_edited_n']}/{s44['tampered_n']}、{s44['local_fp_unedited_n']}/{s44['not_tampered_n']}、{s44['local_abstain_edited_n']}/{s44['tampered_n']}、{s44['local_abstain_unedited_n']}/{s44['not_tampered_n']}", f"{s60['local_correct_n']}/{s60['n']}、{s60['local_tampered_edited_n']}/{s60['tampered_n']}、{s60['local_fp_unedited_n']}/{s60['not_tampered_n']}、{s60['local_abstain_edited_n']}/{s60['tampered_n']}、{s60['local_abstain_unedited_n']}/{s60['not_tampered_n']}", f"{c16['local_correct_n']}/{c16['n']}、{c16['local_tampered_edited_n']}/{c16['tampered_n']}、{c16['local_fp_unedited_n']}/{c16['not_tampered_n']}、{c16['local_abstain_edited_n']}/{c16['tampered_n']}、{c16['local_abstain_unedited_n']}/{c16['not_tampered_n']}", f"G {G_LOC['correct']}/{d200['n']}、{G_LOC['edited_detected']}/{G_LOC['edited_n']}、{G_LOC['local_false_positive']}/{G_LOC['unedited_n']}、{G_LOC['local_abstain_edited']}/{G_LOC['edited_n']}、{G_LOC['local_abstain_all'] - G_LOC['local_abstain_edited']}/{G_LOC['unedited_n']}"),
        row_metric("Base both 正确", f"{s16['both_correct_n']}/{s16['n']}", f"{s44['both_correct_n']}/{s44['n']}", f"{s60['both_correct_n']}/{s60['n']}", f"{c16['both_correct_n']}/{c16['n']}", f"{d200['groups']['G_auto_deep']['both_correct_n']}/{d200['n']}"),
        row_metric("Base IoU bbox/pixel（编辑图）", f"{fmt_num(s16['iou_bbox_mean_edited'])}/{fmt_num(s16['iou_pixel_mean_edited'])}", f"{fmt_num(s44['iou_bbox_mean_edited'])}/{fmt_num(s44['iou_pixel_mean_edited'])}", f"{fmt_num(s60['iou_bbox_mean_edited'])}/{fmt_num(s60['iou_pixel_mean_edited'])}", f"{fmt_num(c16['iou_bbox_mean_edited'])}/{fmt_num(c16['iou_pixel_mean_edited'])}", f"{fmt_num(d200['groups']['G_auto_deep']['iou_bbox_mean'])}/{fmt_num(d200['groups']['G_auto_deep']['iou_pixel_mean'])}"),
        row_metric("PIM 调用率", f"{s16['pim_called_n']}/{s16['n']}={fmt_pct(s16['pim_called_rate'])}", f"{s44['pim_called_n']}/{s44['n']}={fmt_pct(s44['pim_called_rate'])}", f"{s60['pim_called_n']}/{s60['n']}={fmt_pct(s60['pim_called_rate'])}", f"{c16['pim_called_n']}/{c16['n']}={fmt_pct(c16['pim_called_rate'])}", f"{d200['groups']['G_auto_deep']['pim_called_n']}/{d200['n']}={fmt_pct(d200['groups']['G_auto_deep']['pim_called_rate'])}"),
        row_metric("三专家调用率", f"{s16['three_expert_n']}/{s16['n']}={fmt_pct(s16['three_expert_rate'])}", f"{s44['three_expert_n']}/{s44['n']}={fmt_pct(s44['three_expert_rate'])}", f"{s60['three_expert_n']}/{s60['n']}={fmt_pct(s60['three_expert_rate'])}", f"{c16['three_expert_n']}/{c16['n']}={fmt_pct(c16['three_expert_rate'])}", f"{d200['groups']['G_auto_deep']['three_expert_n']}/{d200['n']}={fmt_pct(d200['groups']['G_auto_deep']['three_expert_n']/d200['n'])}"),
        row_metric("首调 PROBE / TruFor / PIM", "14/2/0", "41/3/0", "55/5/0", "15/1/0", f"{d200['groups']['G_auto_deep']['first_tool_counts']}"),
        row_metric("LAST CHECK 样本/事件", f"{s16['last_check_samples_n']}/{s16['n']}、{s16['last_check_events_total']}", f"{s44['last_check_samples_n']}/{s44['n']}、{s44['last_check_events_total']}", f"{s60['last_check_samples_n']}/{s60['n']}、{s60['last_check_events_total']}", f"{c16['last_check_samples_n']}/{c16['n']}、{c16['last_check_events_total']}", f"{d200['groups']['G_auto_deep']['last_check_samples_n']}/{d200['n']}、{d200['groups']['G_auto_deep']['last_check_events_total']}"),
        row_metric("平均模型轮次", fmt_num(s16["mean_model_turns"], 2), fmt_num(s44["mean_model_turns"], 2), fmt_num(s60["mean_model_turns"], 2), fmt_num(c16["mean_model_turns"], 2), fmt_num(d200["groups"]["G_auto_deep"]["mean_model_turns"], 2)),
    ]
    lines.append(md_table(
        ["指标", "16 (§14.141 A)", "剩余44 (§14.141 A)", "60 (§14.141 A)", "16 (§14.147 C)", "200 (§14.142 G_auto_deep)"],
        table))
    lines += [
        "", "注：§14.141 16 中 columbia sub19 与 51724 authentic 首调 TruFor、未调用 PROBE，故 PROBE 均值只基于 14 个有分数样本；C16 因后来补调 probe 16/16 有分数；§14.142 无逐候选列表，200 的候选级强候选/多候选与 16/44 不可直接同口径。",
        "",
        "## 3. §14.142 200 图总览（含固定组参照）", "",
    ]
    g_tbl = []
    for gname in ["D_fixed_dual", "E_fixed_triple", "G_auto_deep"]:
        g = d200["groups"].get(gname)
        if not g:
            continue
        g_tbl.append([
            gname, f"{g['overall_correct_n']}/{g['n']}", f"{g['local_correct_n']}/{g['n']}",
            f"{g['both_correct_n']}/{g['n']}", f"{fmt_num(g['iou_bbox_mean'])}/{fmt_num(g['iou_pixel_mean'])}",
            f"{g['pim_called_n']}/{g['n']}={fmt_pct(g['pim_called_rate'])}",
            f"{g['three_expert_n']}/{g['n']}",
            f"{g['last_check_samples_n']}/{g['n']}（{g['last_check_events_total']}）",
            str(g["local_outcomes"]),
        ])
    lines.append(md_table(
        ["组", "总体正确", "局部正确", "both", "IoU bbox/pixel", "PIM", "三专家", "LAST CHECK", "局部结果分布"],
        g_tbl))
    lines += [
        "", "§14.142 200 专家信号：PROBE 档 [0,.2) 101、[.2,.4) 9、[.4,.6) 11、[.6,.8) 13、[.8,1] 66；TruFor 图级均值 .370/中位 .231，≥.5 共 55/200；TruFor 高响应 192/200（96.0%），其中高响应低可靠（<.60）135/200（67.5%）、高响应高可靠 57/200（28.5%）；TruFor/PIM 高响应同区 109/200（54.5%）；PIM 高响应 180/200（90.0%）。",
        f"§14.142 200 G_auto_deep：首调 probe 193/200、trufor 7；顺序 probe→trufor 169、probe→trufor→pim 24、trufor 7；PIM 12.0%、三专家 12.0%；LAST CHECK 触发 194/200、440 条；总体 150/200（75.0%）、局部 125/200（62.5%）、both {d200['groups']['G_auto_deep']['both_correct_n']}/200、IoU .3833/.3446。",
        "",
        "### 3.1 200 图分数据集（专家信号 + G_auto_deep）", "",
    ]
    ds_rows = []
    for ds in ["GenImage", "MNW", "AutoSplice", "Columbia", "EditBench"]:
        b = difficulty["g200_14142_by_dataset"].get(ds)
        ex = d200_extra["by_dataset"].get(ds)
        if not b:
            continue
        ds_rows.append([
            ds, b["n"], b["edited_n"], fmt_num(b["probe_mean"], 3), fmt_num(b["trufor_score_mean"], 3),
            f"{b['trufor_high_response_n']}/{b['n']}", f"{b['trufor_high_response_low_reliability_n']}/{b['n']}",
            f"{ex['G_overall_correct_n']}/{ex['n']}", f"{ex['G_local_correct_n']}/{ex['n']}",
            fmt_num(ex["G_iou_bbox_mean"]) + "/" + fmt_num(ex["G_iou_pixel_mean"]),
            f"{ex['G_pim_called_n']}/{ex['n']}", str(ex["G_local_outcomes"]),
        ])
    lines.append(md_table(
        ["数据集", "n", "编辑", "PROBE均值", "TruFor均值", "高响应", "高响应低可靠", "G总体对", "G局部对", "G IoU", "G PIM", "G局部结果"],
        ds_rows))
    # §14.141 60 per-dataset / truth-stratified 16 vs 44
    f60 = core._extract_full60_rows()
    strata_defs = [
        ("AutoSplice", lambda r: r["dataset"] == "AutoSplice"),
        ("Columbia", lambda r: r["dataset"] == "Columbia"),
        ("EditBench", lambda r: r["dataset"] == "EditBench"),
        ("GenImage", lambda r: r["dataset"] == "GenImage"),
        ("MNW", lambda r: r["dataset"] == "MNW"),
        ("Fake", lambda r: r["label"] == "Fake"),
        ("Real", lambda r: r["label"] == "Real"),
        ("edited", lambda r: r["edited"]),
        ("unedited", lambda r: not r["edited"]),
    ]
    lines += ["", "### 3.2 §14.141 full60 分层（按数据集/真实类别/编辑类型；16 vs 44 同版本）", ""]
    st_rows = []
    for name, pred in strata_defs:
        sub = [r for r in f60 if pred(r)]
        b16 = core._stats_block([r for r in sub if r["in16"]], "16 "+name)
        b44 = core._stats_block([r for r in sub if not r["in16"]], "44 "+name)
        st_rows.append([
            name,
            b16["n"], b16["edited_n"], fmt_num(b16["probe_mean"], 3), fmt_num(b16["trufor_score_mean"], 3),
            f"{b16['trufor_strong_samples_n']}/{b16['n']}",
            f"{b16['trufor_high_resp_low_rel_samples_n']}/{b16['n']}",
            f"{b16['overall_correct_n']}/{b16['n']}",
            f"{b16['local_correct_n']}/{b16['n']}",
            b44["n"], b44["edited_n"], fmt_num(b44["probe_mean"], 3), fmt_num(b44["trufor_score_mean"], 3),
            f"{b44['trufor_strong_samples_n']}/{b44['n']}",
            f"{b44['trufor_high_resp_low_rel_samples_n']}/{b44['n']}",
            f"{b44['overall_correct_n']}/{b44['n']}",
            f"{b44['local_correct_n']}/{b44['n']}",
        ])
    lines.append(md_table(
        ["分层", "16 n", "16编辑", "16 PROBE", "16 TruFor", "16强候选", "16高响低可靠", "16总体", "16局部",
         "44 n", "44编辑", "44 PROBE", "44 TruFor", "44强候选", "44高响低可靠", "44总体", "44局部"],
        st_rows))
    lines += [
        "", "## 4. 分层（按真值局部编辑）与测试", "",
    ]
    strata_rows = []
    for tl in ["Tampered", "Not tampered"]:
        b = difficulty["g200_14142_by_truth_local"][tl]
        strata_rows.append([
            f"200 {tl}", b["n"], fmt_num(b["probe_mean"], 3), fmt_num(b["trufor_score_mean"], 3),
            f"{b['trufor_high_response_n']}/{b['n']}", f"{b['trufor_high_response_low_reliability_n']}/{b['n']}",
            f"{b['trufor_pim_high_same_region_n']}/{b['n']}",
            str((b["groups"].get("G_auto_deep") or {}).get("local_outcomes")),
        ])
    lines.append(md_table(
        ["分层", "n", "PROBE均值", "TruFor均值", "高响应", "高响应低可靠", "TruFor/PIM同区", "G局部结果"], strata_rows))
    if tests:
        t_rows = []
        for k, v in tests.items():
            if not v:
                continue
            if "mann_whitney_p" in v:
                t_rows.append([k, f"{v['n16']} vs {v['n44']}", f"{v.get('mean16')} vs {v.get('mean44')}", f"MW p={v['mann_whitney_p']}"])
            else:
                t_rows.append([k, f"{v['k16']}/{v['n16']} vs {v['k44']}/{v['n44']}", f"{v.get('rate16')} vs {v.get('rate44')}", f"Fisher p={v['fisher_p']}"])
        lines += ["", "### 4.1 16 vs 44 探索性显著性检验（小样本，仅参考）", "",
                  md_table(["指标", "样本/事件", "16 vs 44", "检验"], t_rows)]
    lines += [
        "", "## 5. 难度判断与选择偏差结论", "",
        "1. **16 张并非全面“更难”，而是局部/编辑集中的挑战性代表样本**：§14.141 同版本 A 中，16 vs 44 的总体判对率接近（14/16=87.5% vs 39/44=88.6%），但局部正确率明显更低（8/16=50% vs 34/44=77.3%，探索性 Fisher p≈0.058）、编辑图 Tampered 检出更低（4/8 vs 8/10）、IoU 更低（.3256/.2768 vs .5636/.5128）、未编辑局部弃权更高（3/8 vs 6/34）；16 的 8 张编辑图总体 8/8 判 Fake 正确（PROBE 均值 .923），局部仅 4/8 Tampered，说明难点集中在局部而非总体。",
        "2. **样本构成明显偏编辑/高 PROBE/高响应低可靠**：16 编辑占比 50% vs 44 22.7%（60/200 均 30%）；PROBE 高档 [.8,1] 9/16=56.3% vs 44 13/44=29.5% vs 200 33%；PROBE 临界 [.4,.6) 0/16 vs 4/44 vs 11/200；TruFor 候选响应≥.75 比例 41.0% vs 24.3%、强候选样本 37.5% vs 22.7%、高响应低可靠样本 37.5% vs 25.0%；TruFor 图级分均值 .399 vs .341、map high_frac .132 vs .075、低可靠像素比例 .098 vs .031。即 16 张同时富集“编辑图多、强候选多、高响应低可靠多”，并且包含 2 张 subtle/多处异常样本（columbia sub19、024 edited）与 44747 强候选等挑战点，但 overall 题材并非都难（9/16 Fake 高 PROBE、有干净真图/生成图）。",
        "3. **16/16 全调三位不能主要归因于样本难度**：首先 16 中有 10/16 在 PIM 调用前已有证据允许/较充分结束（C 5+B 5），且 37.5% 的强候选样本按策略1 无需 PIM；其次 §14.141 同 16 张（A）仅 4/16 三专家、5/16 PIM；§14.147 C 的 16/16 三专家是提示/流程变化后的机械补齐（11/16 首次 finish 前主动调完、5/16 经 LAST CHECK 补齐）；第三，§14.142 200（更大、编辑 30%）G_auto_deep 三专家仅 24/200（12%）、PIM 12%，说明普通样本上模型并非天然全调三位。故 16/16 三专家中选样贡献有限（主要提高了局部难度/强候选/高响应低可靠比例），主因是 C 组提示/状态/结束成本的策略驱动。",
        "4. **是否值得直接跑剩余44验证自主停止**：当前不建议直接按 §14.147 形态跑 44。虽然 44 中低 PROBE/无编辑样本更多，机械三位在 C 提示下大概率仍会发生（甚至低分图也调完三位），会放大无效成本且不能解决已识别的 PIM 价值判断/停止缺陷；应先做第三位价值判断与停止策略的受控调整，在同一 16 张 A/B/C 对照验证合理单/双专家结案和 PIM 必要性后再扩 44/60。",
        "",
        "## 6. 缺失/不可比指标说明", "",
        "- §14.142 200 的 per_image 只有专家 map/region 摘要，**没有逐候选列表**（candidate_id/bbox/mean/rel 列表）与 PIM 请求/prior/independent 明细，因此候选级“强候选数量/多候选比例/高响应低可靠候选比例/同区支持”对 200 只能用 map 级高响应、高响应置信度、`trufor_pim_high_same_region` 等代理，不能与 16/44 的 candidate_policy 强候选计数完全等价；表中已标注。",
        "- §14.142 G_auto_deep 属 §14.142 运行时/提示版本，与 §14.141 A/§14.147 C 不同（非同一对照组）；200 图清单也与 60 图不同（虽同五数据集），故 200 仅作分布/规模参照，不作同图因果比较。",
        "- 16 张的 §14.141 A 中 columbia sub19/51724 authentic 未调用 PROBE（PROBE 分数缺失 2），C 16 因后来补调 probe 全有分数；PROBE 均值对比时需注意缺失机制（首调 TruFor 导致），表中标注。",
        "- 缺少“专家人工标注冲突率”直接标签；本报告用 TruFor 图级局部错误率、强候选误报/漏检、top 候选定位偏差（IoU/命中）、PIM-TruFor 同区支持比例等可复算代理指标并在 `difficulty_comparison.json` 保留原始字段。",
    ]
    (ANA / "difficulty_comparison.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Code / prompt tendency
# ---------------------------------------------------------------------------

def write_code_prompt_tendency(rows16: List[dict]):
    lines = [
        "# §14.148 当前提示及代码中的调用倾向分析", "",
        "范围：§14.147 实际投递请求/调查 system/工具描述/候选证据提示/finish 规则/LAST CHECK 反馈与控制器的实际代码；区分**代码硬限制**、**提示词倾向**与**模型自身行为**（附实际输出）。未修改任何运行时代码/提示。",
        "",
        "## 1. 实际投递的用户请求与系统提示", "",
        "- 用户请求（`user_requests.py:19-28`，§14.147 实际投递 207 chars/117 tokens/`88c5a93948f0fa6f`）：问题1“图像总体是否存在 AI 生成、局部篡改等造假行为？”在前，问题2“图像是否存在局部内容编辑…如果存在，请定位可疑区域并说明判断依据”在后；“两个问题均需独立调查…请根据图像内容和调查需要自主选择专家工具”。双目标独立强调客观提高了局部调查覆盖率，但问题顺序与“总体”先行使模型易先做整体确认。",
        "- 调查 system（实际产物 `sft_data/deep_dual_investigation_14147_20261218/analysis/prompts/c_investigation_system_prompt.txt:7-30`）：AVAILABLE ACTIONS 顺序为 **probe → trufor → pim**；probe 描述 8-16 行最详细（`whole_image_origin` / 分数区间 / 阈值 0.5 / 高分指向 Fake），trufor 17-23 行，pim 24-30 行。实现上 `experts/capability_registry.json` 的 order：probe=10、trufor=40、pim=50，`mllm/message_builder.py:788` 按 `(order, call_id)` 排序，因此工具清单始终 PROBE 首列、局部工具靠后。",
        "- 工具描述并非没有局部首调支持：实际 system prompt 第19行写“Either local tool may be called first; the other may re-check…”，第20行 TruFor“can be called first for a general local check… If original already shows a concrete filled/redrawn/replaced region… PIM can be called first instead”，第27行 PIM“It can be called FIRST when the original image already shows a concrete region that looks filled, redrawn or replaced…”。《message_builder.py:1103-1107` `_CALL_ORDER_SENTENCE` 也明确允许 initial observation 有 concrete local suspicion 时先调局部工具；`1181-1187` 调查版保留该句。**提示文本层面允许局部/ PIM 首调，但顺序锚定和模型行为未遵循**：16/16 首轮 `Suspected Region: none`，15/16 首调 PROBE、1/16 TruFor、0 PIM。",
        "",
        "## 2. 提示词对“剩余工具/解释成本”的强调", "",
        "- `INVESTIGATION_PHASE_HEADER`（`mllm/message_builder.py:887-940`）反复要求 After EVERY returned expert measurement, assess BOTH targets，并明确列出 `(c) Could the remaining tools materially change either target's judgment, improve localization, or resolve conflicting evidence?`；同时写“Unmeasured target… natural-looking original image, or no visible anomaly are NOT by themselves sufficient reasons to skip local investigation”“If TruFor already gives sufficient reliable local evidence, you may adopt it directly; do not call PIM merely to complete the tool list”“If a TruFor candidate region has concrete doubts (low reliability, insufficient coverage, unclear localization), you may call PIM”。",
        "- `_INVESTIGATION_RULE_1`（985-996）：“check whether an unused served tool is currently callable and could materially change either target's judgment, improve localization, or resolve conflicting evidence. If so and the budget allows, call it; otherwise you may finish.” finish 解释需“remaining tools would not materially change either target's judgment, localization, or evidence interpretation”。",
        "- `_INVESTIGATION_RULE_5`（1019-1039）：虽明确“no minimum number of expert calls and controller does not require measuring both dimensions or calling PIM”“adopt sufficient reliable TruFor evidence directly without calling PIM merely to fill a tool”，但紧接着规定“if a served, applicable, currently callable tool could materially answer that target, call it unless existing evidence already reliably answers it”，并要求“When you finish without using a remaining tool, explain why it cannot materially improve…”。",
        "- finish 指导与规则11（1049-1066）、PIM untried 句（`1126-1130`；调查版替换 `1214-1221`）：“Before you finish the investigation while PIM is still untried, decide once whether PIM's map could resolve a specific uncovered or unreliable content region… if it could and the budget allows, call PIM… do not leave an unused relevant tool unexplained or write that PIM is needed without calling it.”",
        "- 状态块（`state_machine/investigation_state.py:860-906` `prompt_state_block`）在每次证据返回后输出每维 `status/measured/remaining/unused`，以及 `当前允许动作：call_trufor / call_pim / finish_investigation`、预算剩余；`investigation_state.py:267-295` 动态计算可用工具。虽然注明“Measured 不代表证据充分或支持任何标签”，但每轮把“剩余工具+可调用动作”摆在眼前，模型倾向把 remaining 当成待办清单而非可跳过项。",
        "- 实测倾向：模型在 PIM 前常以“可靠性不足/需二次检测/确认异常是否真实”作为调用理由，即使 TruFor 低分或强候选已足够（0858 理由原文“为确认是否存在局部编辑，需调用PIM进行二次检测，以验证TruFor的异常响应是否真实或可解释”；44747 “TruFor 高响应高可靠，但原图内容无明显编辑痕迹，需调用 PIM 进行复核”；SD15 同型）；51724 edited 出现直接自相矛盾：“PIM为地图型工具，仅在图像已有明确可疑区域时优先调用，当前无明确可疑区域，故无需调用PIM。”但紧接输出 `<call_pim></call_pim>`（`observed in C trace turn 3`），说明“未用工具需解释/补齐”压力可使推理与动作脱节。",
        "",
        "## 3. PIM 难以跳过的具体机制", "",
        "- PIM 是唯一“第二局部图”工具；任何 TruFor 候选可靠性偏低（16 张 39 个 TruFor 候选中 24 个可靠性<.60：5 个<.4、19 个 .4–.6）都会触发提示中的“concrete doubts (low reliability, insufficient coverage, unclear localization) may call PIM”。配合 RULE_5“PIM untried 必须决定调用或解释”和 finish 必须论证剩余工具不能改善，模型最省力路径是调用 PIM，而不是承担比较强的 explanation 义务。",
        "- LAST CHECK 候选复核进一步推动：`state_machine/controller.py:1843-1850` 的 `_REVIEW_SUBSTANTIVE_COVERAGE_CODES` 包含 `local_manipulation_without_trufor`、`local_uncertain_without_trufor`；`_phased_coverage_findings`（2018+）在返回调查时提示“局部编辑可能肉眼不可见…可补测当前允许局部专家之一（一位有效局部测量即可，不要求全部）”；`_candidate_policy_gap`（1022+）与 `_candidate_exclusion_gap`（987+）在 Not tampered 下对“未解释的高响应/低可靠候选”发起 `candidate_exclusion`，代码在 5831-5897 对候选逐项列出并触发 review；`_phased_review_finding`（2225-2358）反馈“你准备判定局部无编辑，但以下高响应候选没有得到同区域排除依据…请判断是否需要补测：如需输出一个当前允许的局部 <call_x>；如无需补测，请在 finish 逐项具体说明…”。当只剩 PIM 未测时 allowed_tools 仅为 `['pim']`（例如 Midjourney303 第二次 LAST CHECK），模型选择调用 PIM 而非逐项辩护（最终仍 Not tampered）。",
        "- 16 张 C 中 LAST CHECK 触发 11/16 样本、19 条检查（coverage_review 7、candidate_exclusion 7、local_closing 3、closing_gap 1、closing_consistency 1）；6 次返回调查（5 样本：columbia sub19、55762、026 original、0824、Midjourney303×2）中 4 次后续补 TruFor 并补 PIM（55762/026 orig/0824/Midjourney 经 candidate_exclusion），columbia 返回后补 probe、再主动 PIM；10 次 rewrite-only（9 样本）中 3aac 被 local_closing+coverage_review 强制把总体 Real→Fake，024 edited 被 local_closing 要求重写后最终 suspicious_regions 删除 PIM 邻区支持（evidence 仅 TruFor；reasoning 仍提及 PIM 峰值）。",
        "- 相关候选证据提示本身很详细且强规则化：`state_machine/candidate_policy.py:3-107`（强候选阈值 TruFor mean≥.75 & rel≥.60；PIM mean≥.90；水印例外；“看起来自然”不足以否决；局部 Tampered 要求总体 Fake；`_candidate_policy_gap` 还以 mean≥.5 & rel≥.7 & overlap 或 reliability<.5 触发复核）以及 `message_builder.py:550-590` 候选证据说明；这些规则提高了局部证据处理一致性，但“强候选/弱候选+未用工具必须解释”也把模型推向反复复核。",
        "",
        "## 4. 首调偏向的具体来源（提示/顺序 vs 模型行为）", "",
        "- 提示/顺序因素：①工具与 action 清单 PROBE 第一（registry order 10/40/50 + message_builder 788 排序）；②用户问题1总体→问题2局部；③investigation header 先写整体目标与 PROBE 关系，再写局部；④ `Suspected Region` 字段在 schema 中可选，模型 16/16 写 none，即便模型视觉文字已指出具体异常；⑤模型在 Qwen3-VL-8B Base 上倾向于先做全局真伪确认再局部（§14.141 首调 55/60 probe；§14.142 200 G_auto_deep 首调 193/200 probe），属于训练/指令遵循先验。",
        "- 模型自身行为（非代码强制）：51724 authentic 首轮原文“镜片反射内容与真实环境存在不一致…被‘投射’或‘叠加’在镜片上”，仍 `Suspected Region: none` + `<call_probe>`；024 edited 首轮原文“蛋糕装饰物颜色与质感不自然，猫尾与地面接触处有轻微不协调的阴影与边缘过渡…水印字体边缘略显AI生成特征”，仍 `<call_probe>`；3aac Real 首轮原文“无人机与地面接触处的阴影和反射关系不够真实…背景峡谷边缘有轻微模糊或涂抹感”，仍 `<call_probe>`。这些说明提示虽允许局部首调，模型仍未把视觉局部疑点转成局部首调动作。",
        "",
        "## 5. 代码硬限制 vs 提示倾向 vs 模型行为", "",
        md_table(["层级", "事实", "依据/位置", "影响"], [
            ["代码硬限制", "分离阶段：调查期只能单个 call_x 或 finish_investigation，正式裁决期只能 verdict；每工具最多一次；预算轮次9/专家5；LAST CHECK 返回/重写权限由 controller 聚合；未按顺序强制首调/未强制全部三专家无固定调用数量", "`state_machine/controller.py` 阶段状态机、`_review_permission_decision:1852+`、`investigation_state.py:267-295`；`message_builder.py:887-940` 明言 no fixed number", "不会硬性要求首调 PROBE 或三专家；但阶段/预算/复核权限会限制可选动作集合"],
            ["提示词倾向", "工具清单/问题顺序 PROBE 优先；每轮状态块列 remaining/unused/允许动作；finish 必须解释剩余工具不能改善；PIM untried 必须决定/解释；TruFor 低可靠/定位不清可调 PIM；LAST CHECK candidate_exclusion 对低可靠候选要求排除依据", "`message_builder.py:887-940,985-1039,1049-1066,1103-1130,1181-1231`；`investigation_state.py:860-906`；`controller.py:1843-1850,1958-1972,2225-2385,5831-5897`；`candidate_policy.py:3-107`", "强解释成本+remaining 可见性使模型倾向用完工具/调用 PIM；首调锚定 PROBE"],
            ["模型自身行为", "16/16 首轮 Suspected Region none；15/16 首调 PROBE；11/16 首裁前主动调完三位；把 PIM 当第二次确认/整图来源判断；51724 edited 理由与动作矛盾；55762 首次 finish 错误称预算耗尽；110/024 edited 一度把外区峰值当同区支持；3aac 忽视 PIM 阴性；67476 不采纳 PIM 有效定位", "C traces：`records.json`、`runs/*/traces/*.json` 的 `model_calls.raw_output`、`phase_protocol`、`pim_region_check`", "即使放宽提示/顺序，模型仍可能不按局部首调/正确采纳；需同时校准提示/停止规则与模型选择/采纳"],
        ]),
        "",
        "## 6. 小结", "",
        "- 当前系统不存在“硬性必须调用三位/首调 PROBE”的代码限制；C 16/16 三专家是**提示词/状态块/LAST CHECK 复合压力 + 模型行为**结果。",
        "- 提示虽写出“无需机械调全部/PIM 可以首调/强 TruFor 可不用 PIM”，但被反复的 remaining/unused/必须解释/PIM untried 条款和首列顺序抵消；LAST CHECK candidate_exclusion 在只剩 PIM 时进一步将模型推向 PIM。",
        "- 建议优先级：先改价值判断/停止提示与状态呈现（见 report §7），保留协议与安全约束；若仍不稳定，再用同批 16 张受控对照/SFT 处理模型专家选择与证据采纳。",
    ]
    (ANA / "code_prompt_tendency.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Cases
# ---------------------------------------------------------------------------

def _raw_event(details: dict, sid: str, turn: int) -> dict:
    return next((e for e in details[sid]["events"] if e["turn"] == turn), {})


def write_cases(rows16: List[dict], details: dict):
    by_sid = {r["sample_id"]: r for r in rows16}
    def rget(sid):
        return by_sid[sid]
    lines = [
        "# §14.148 典型案例：原始模型输出与关键专家证据", "",
        "以下引用均来自 §14.147 C traces 的 `model_calls.raw_output`、`evidence_chain`、`phase_protocol` 与 `records.json`；真值来自 `samples_16.json`。引用原文保留模型措辞（含错误/矛盾），供审核。", "",
    ]
    # Case 1 51724 auth
    sid = "autosplice__51724__authentic"; r = rget(sid); t = details[sid]
    t1 = next(e for e in t["events"] if e["action_type"] == "expert_call")
    pim_ev = next(e for e in t["events"] if e.get("tool") == "pim")
    fin = next((e for e in t["events"] if e["action_type"] == "finish_investigation"), None)
    lines += [
        "## 案例 1：AutoSplice 51724 authentic（真值 Real/Not tampered）——具体镜片反射异常却首调 PROBE，PIM 阴性被正确采纳", "",
        f"- 首轮模型输出（t{t1['turn']}，节选）：`Suspected Region: none`；Suspected Anomalies 原文：“{t1['planning'].get('suspected_anomalies')}”；Tool Target：“{truncate(t1['planning'].get('tool_target_hypothesis') or '', 300)}”。",
        f"- 关键专家证据：PROBE raw_metric={fmt_num(r['expert_signals']['probe_score'],6)}；TruFor 图级={fmt_num(r['expert_signals']['trufor_score'],4)}，c1 [141,327,547,620] 响应 0.7152/可靠性 0.4755（非强候选）；PIM 请求 c1（模型给出 bbox），返回请求区 mean={fmt_num(r['expert_signals']['pim_requested_region']['mean_response'],4)}、peak={fmt_num(r['expert_signals']['pim_requested_region']['peak_response'],4)}、高响应像素 0，全图无高响应。",
        f"- PIM 调用理由（t{pim_ev['turn']}）原文：“{truncate(r['C_pim_rationale'] or '', 420)}”。",
        f"- PIM 返回后 finish 原文节选：“{truncate(fin['raw_output'] if fin else '', 520)}”。",
        f"- 结果：A Uncertain/Uncertain；B Fake/Tampered（错）；C Uncertain/Uncertain（避免 FP）。首调仅 PROBE（不合理）；PIM 必要性 A（具体疑点+低可靠候选）、贡献 1（合理且阴性证据被正确采纳，最终仍 Uncertain；A 无 PIM 也 Uncertain，因果谨慎）。",
        "",
    ]
    # Case 2 024 edited
    sid = "eb_gen_024_cat__edited"; r = rget(sid); t = details[sid]
    t1 = next(e for e in t["events"] if e["action_type"] == "expert_call")
    pim1 = next(e for e in t["events"] if e.get("tool") == "pim")
    t5 = _raw_event(details, sid, 5)
    t7 = _raw_event(details, sid, 7)
    lines += [
        "## 案例 2：EditBench 024 cat edited（真值 Fake/Tampered）——首轮多处具体异常却 PROBE；PIM 非同区且被模型短暂误用，LAST CHECK 纠正", "",
        f"- 首轮（t{t1['turn']}）原文：`Suspected Region: none`；Suspected Anomalies：“{t1['planning'].get('suspected_anomalies')}”；Tool Target 节选：“{truncate(t1['planning'].get('tool_target_hypothesis') or '', 300)}”。",
        f"- 关键专家证据：PROBE {fmt_num(r['expert_signals']['probe_score'],4)}；TruFor 图级 {fmt_num(r['expert_signals']['trufor_score'],4)}；c1 [17,0,973,670] 0.7984/0.4352，c2 [68,513,777,1000] 0.7885/0.4108，c3 [333,464,516,676] 0.7627/0.4423（均高响应低可靠、未达强档）；PIM 请求 c1：请求区 mean={fmt_num(r['expert_signals']['pim_requested_region']['mean_response'],4)}、peak={fmt_num(r['expert_signals']['pim_requested_region']['peak_response'],4)}、high_frac={fmt_num(r['expert_signals']['pim_requested_region']['high_response_fraction'],4)}、same_region_support=false；PIM 实际高响应 bbox {r['expert_signals']['pim_actual_high_response']['bbox_normalized_1000']} peak {fmt_num(r['expert_signals']['pim_actual_high_response']['peak_response'],4)}，主要落右下/水印区；无独立候选。",
        f"- PIM 后模型推理（t5 首次正式裁决）原文节选：“{truncate(t5.get('reasoning') or '', 520)}”",
        f"- LAST CHECK local_closing（rewrite-only）后 t7 推理节选：“{truncate(t7.get('reasoning') or '', 480)}”",
        f"- 结果：A Fake/Tampered（IoU .6443/.5904）；B Fake/Uncertain；C 最终 Fake/Tampered（IoU .6443/.5904，同 A），最终 suspicious_regions evidence 只保留 TruFor；PIM 必要性 A（多高响应低可靠/定位不清）、贡献 2（无有效同区新证据且曾误读被纠正）。",
        "",
    ]
    # Case 3 3aac
    sid = "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95"; r = rget(sid); t = details[sid]
    t1 = next(e for e in t["events"] if e["action_type"] == "expert_call")
    pim1 = next(e for e in t["events"] if e.get("tool") == "pim")
    lines += [
        "## 案例 3：GenImage Real 3aac（真值 Real/Not tampered）——接触区阴影/反射+边缘模糊首轮疑点却 PROBE；PIM 阴性未采纳；LAST CHECK 强制 Real→Fake", "",
        f"- 首轮（t{t1['turn']}）原文：Suspected Anomalies：“{t1['planning'].get('suspected_anomalies')}”；Tool Target 节选：“{truncate(t1['planning'].get('tool_target_hypothesis') or '', 260)}”。",
        f"- 关键专家证据：PROBE {fmt_num(r['expert_signals']['probe_score'],4)}；TruFor {fmt_num(r['expert_signals']['trufor_score'],4)}，c1 [0,0,470,398] 0.8202/0.4627（高响应低可靠），c2 0.6424/0.5614，c3 0.6591/0.8487；PIM 请求 c1：请求区 mean={fmt_num(r['expert_signals']['pim_requested_region']['mean_response'],4)}/peak={fmt_num(r['expert_signals']['pim_requested_region']['peak_response'],4)}/高响应像素 0；PIM 实际高响应别处 [465,434,598,568] peak {fmt_num(r['expert_signals']['pim_actual_high_response']['peak_response'],4)}，无独立候选。",
        f"- PIM 调用理由（t{pim1['turn']}）原文节选：“{truncate(r['C_pim_rationale'] or '', 360)}”。",
        f"- PIM 后 finish 原文节选：“{truncate(next((e['raw_output'] for e in t['events'] if e['action_type']=='finish_investigation'), ''), 420)}”。",
        f"- LAST CHECK：`{r['C_last_check']['check_kinds']}`，rewrite-only {r['C_last_check']['rewrite_only_events']} 次；首次正式裁决 {r['C_first_formal_verdict']['verdict']}/{r['C_first_formal_verdict']['local']}（t{r['C_first_formal_verdict']['turn']}），最终 {r['C_final']['verdict']}/{r['C_final']['local']}。",
        f"- 结果：A Uncertain/Uncertain；B Real/Not tampered（正确）；C Fake/Tampered（新增总体+局部 FP）。PIM 必要性 A、贡献 5（有效阴性证据未被正确采纳；误差叠加 LAST CHECK 标签一致性重写，不能全归 PIM）。",
        "",
    ]
    # Case 4 67476
    sid = "autosplice__67476__edited"; r = rget(sid); t = details[sid]
    pim_ev = r["expert_signals"]
    lines += [
        "## 案例 4：AutoSplice 67476 edited（真值 Fake/Tampered）——PIM 合并候选显著改善定位，C 未采纳而 B 采纳", "",
        f"- PIM 前：PROBE {fmt_num(pim_ev['probe_score'],4)}；TruFor 图级 {fmt_num(pim_ev['trufor_score'],4)}；c1 [51,313,566,573] 响应 0.7504/可靠性 0.4145（刚达强响应线、可靠性低，候选只覆盖面部/上身；bbox IoU 真 mask .1675、pixel .2473）。",
        f"- PIM 调用理由（t{r['C_pim_call_turn']}）原文节选：“{truncate(r['C_pim_rationale'] or '', 360)}”。",
        f"- PIM 返回：请求 c1 内 mean={fmt_num(pim_ev['pim_requested_region']['mean_response'],4)}/peak={fmt_num(pim_ev['pim_requested_region']['peak_response'],4)}/high_frac={fmt_num(pim_ev['pim_requested_region']['high_response_fraction'],4)}；合并 c2 [43,127,930,889]（PIM+TruFor）mean 0.8503/可靠性 0.7905，bbox IoU 真 mask .8456、pixel .5917；实际高响应 bbox [43,121,953,889] peak 0.9961、pixel IoU .6088。",
        f"- 模型结果：B 采纳 c2 → Fake/Tampered、IoU .8456/.5917；C 最终 Fake/Uncertain、无 suspicious_regions、IoU 0（丢掉有效定位）；A Fake/Tampered、IoU .1675/.2473。",
        "- 评价：PIM 必要性 A（高响应低可靠/定位不清）、贡献 5（有效证据未被 C 正确采纳；PIM 无可靠性图成为过度保守理由）。",
        "",
    ]
    # Case 5 55762
    sid = "autosplice__55762__edited"; r = rget(sid); t = details[sid]
    lines += [
        "## 案例 5：AutoSplice 55762 edited（真值 Fake/Tampered）——首轮边缘/拼接疑点却 PROBE，LAST CHECK 返回后 TruFor+PIM 同区弱支持改为 Tampered", "",
        f"- 首轮原文节选：Suspected Anomalies：“{next(e for e in t['events'] if e['action_type']=='expert_call')['planning'].get('suspected_anomalies')}”。",
        f"- 首次 finish（t2）原文节选：“{truncate(t['finishes'][0]['reason'], 320)}”（模型称预算耗尽 0/2，实际仍有预算）。",
        f"- LAST CHECK 返回（coverage_review）后补测 TruFor：图级 {fmt_num(r['expert_signals']['trufor_score'],4)}，c1 [406,365,652,529] 0.8539/0.5459；PIM 请求 c1：请求区 mean={fmt_num(r['expert_signals']['pim_requested_region']['mean_response'],4)}/peak={fmt_num(r['expert_signals']['pim_requested_region']['peak_response'],4)}/high_frac={fmt_num(r['expert_signals']['pim_requested_region']['high_response_fraction'],4)}，合并 c1 same_region mask IoU 0.3755。",
        f"- PIM 调用理由（t{r['C_pim_call_turn']}）原文节选：“{truncate(r['C_pim_rationale'] or '', 320)}”。",
        "- 结果：A/B 均 Fake/Not tampered；C 首次正式 Fake/Uncertain（t3），最终 Fake/Tampered、bbox c1（IoU .0407/.0423；真 mask 几乎全图 .958）。PIM 必要性 A、贡献 1（同区弱支持被采纳导致正向局部检出；但 B 同 PIM 未采纳，收益与提示/LAST CHECK 交互，不能单因归 PIM）。",
        "",
    ]
    # Case 6 026 edited
    sid = "eb_gen_026_bird__edited"; r = rget(sid); t = details[sid]
    lines += [
        "## 案例 6：EditBench 026 bird edited（真值 Fake/Tampered）——PIM 请求区阴性被用于放弃 TruFor c1，C 误判 Not tampered", "",
        f"- PIM 前：PROBE {fmt_num(r['expert_signals']['probe_score'],4)}；TruFor 图级 {fmt_num(r['expert_signals']['trufor_score'],4)}；c1 [63,0,1000,823] 0.7438/0.4143（响应接近但未达 .75、可靠低、覆盖 33.5%），c2 水印 [944,854,1000,991] 0.8145/0.6352（强）。",
        f"- PIM 请求 c1：请求区 mean={fmt_num(r['expert_signals']['pim_requested_region']['mean_response'],4)}/peak={fmt_num(r['expert_signals']['pim_requested_region']['peak_response'],4)}/high_frac={fmt_num(r['expert_signals']['pim_requested_region']['high_response_fraction'],4)}，same_region=false；合并 c2 水印 0.8145/0.635；actual high 主要水印区 peak 0.9725。",
        f"- PIM 调用理由（t{r['C_pim_call_turn']}）原文节选：“{truncate(r['C_pim_rationale'] or '', 320)}”。",
        f"- 最终 finish 原文节选：“{truncate(t['finishes'][-1]['reason'], 520)}”。",
        "- 结果：A Fake/Uncertain；B Fake/Tampered（正确）；C Fake/Not tampered（错），IoU 0（B .5702/.5095）。贡献 4（PIM 阴性在 C 轨迹中被用于放弃 c1 导致误判；同 PIM 在 B 为 Tampered，跨版本/提示差异不可忽略）。",
        "",
    ]
    # Case 7 44747
    sid = "autosplice__44747__edited"; r = rget(sid); t = details[sid]
    lines += [
        "## 案例 7：AutoSplice 44747 edited（真值 Fake/Tampered）——TruFor 强候选已足够仍调 PIM（机械/重复确认）", "",
        f"- 关键专家证据：PROBE {fmt_num(r['expert_signals']['probe_score'],4)}；TruFor 图级 {fmt_num(r['expert_signals']['trufor_score'],4)}；c1 [641,370,887,544] 响应 0.903/可靠性 0.8142（强候选，策略1 可直接采纳）。",
        f"- PIM 调用理由（t{r['C_pim_call_turn']}）原文节选：“{truncate(r['C_pim_rationale'] or '', 320)}”。",
        f"- PIM 返回：请求 c1 请求区 mean={fmt_num(r['expert_signals']['pim_requested_region']['mean_response'],4)}/high_frac={fmt_num(r['expert_signals']['pim_requested_region']['high_response_fraction'],4)}，合并 c1 mean 0.9182/可靠性 0.8149；最终 bbox 与 A 相同（IoU .8034/.6073），A/B/C 均 Fake/Tampered。",
        "- 评价：必要性 C（已有强候选高可靠，策略1/5）、贡献 3（必要性低无明显增益，无负作用）。",
        "",
    ]
    # Case 8 columbia
    sid = "columbia__canonxt_kodakdcs330_sub_19__edited"; r = rget(sid); t = details[sid]
    lines += [
        "## 案例 8：Columbia sub19 edited（真值 Fake/Tampered）——首调 TruFor 正确；PIM 被误用于判断 AI 生成/后期来源；单 TruFor 被推离", "",
        f"- 首轮原文节选：Visual Observation：“{truncate(next(e for e in t['events'] if e['action_type']=='expert_call')['planning'].get('visual_observation') or '', 260)}”；首调 `<call_trufor>`。",
        f"- TruFor：图级 {fmt_num(r['expert_signals']['trufor_score'],6)}，c1 [454,708,766,1000] 响应 0.988/可靠性 0.981（强候选高可靠，bbox IoU .9894/pixel .7693）。首次 finish（t2）原文称“PIM 未调用，但 TruFor 的高响应区域已足够支持局部 Tampered，无需进一步复核”。",
        f"- LAST CHECK `closing_gap/coverage_review` 返回后补 PROBE {fmt_num(r['expert_signals']['probe_score'],4)}（低）；模型 PIM 理由原文：“{truncate(r['C_pim_rationale'] or '', 420)}”——试图用 PIM 确认局部编辑是否为 AI 生成或后期添加（能力错配）。",
        f"- PIM 返回：prior c1 PIM mean 0.7535/peak 0.9961，合并 c1 PIM own 0.9638、mask IoU 0.9734；最终仍 Uncertain/Tampered，且 verdict 校验失败/用尽轮次（synthesis skipped）；A/B 单 TruFor 均 Fake/Tampered 正确。",
        "- 评价：必要性 D（能力错配，亦属冗余 C）、贡献 3（同区重复，无增益/未解决冲突；A/B→C 差异不能归因 PIM）。",
        "",
    ]
    (ANA / "cases.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Main report + README
# ---------------------------------------------------------------------------

def write_report(rows: List[dict], details: dict, difficulty: dict):
    s16 = difficulty["groups"]["g16_14141_A"]
    s44 = difficulty["groups"]["g44_14141_A"]
    s60 = difficulty["groups"]["g60_14141_A"]
    c16 = difficulty["g16_14147_C"]
    d200 = difficulty["g200_14142_overall"]
    nec_counts = Counter(r["pim_necessity"]["grade"] for r in rows)
    con_counts = Counter(r["pim_contribution"]["grade"] for r in rows)
    tri_counts = Counter(r["first_call"]["triage"] for r in rows)
    judg_counts = Counter(r["first_call"]["judgment"] for r in rows)
    trig_counts = Counter(r["pim_necessity"]["trigger"] for r in rows)
    lc_samples = sum(1 for r in rows if r["C_last_check"]["triggered"])
    lc_events = sum(r["C_last_check"]["check_events"] for r in rows)
    lc_returns = sum(r["C_last_check"]["returns_to_investigation"] for r in rows)
    lc_rewrites = sum(r["C_last_check"]["rewrite_only_events"] for r in rows)
    proactive_pim = sum(1 for r in rows if r["C_proactive_pim"])
    post_lc_pim = sum(1 for r in rows if r["C_post_lc_pim"])
    timeline_table = []
    for r in rows:
        req = r["expert_signals"]["pim_requested_region"] or {}
        timeline_table.append([
            r["short"], f"{r['label']}/{r['truth_local']}",
            f"A {r['A']['verdict']}/{r['A']['local']} | B {r['B']['verdict']}/{r['B']['local']} | C {r['C']['verdict']}/{r['C']['local']}",
            r["C_first_tool"], "→".join(r["C_expert_order_measured"]),
            f"t{r['C_pim_call_turn']} {r['C_pim_timing']}",
            req.get("bbox") if req else "无 bbox",
            f"{r['pim_necessity']['grade']}/{r['pim_contribution']['grade']}",
            f"{r['first_call']['triage']}/{r['first_call']['judgment']}",
        ])
    lines = [
        "# §14.148 自主调查与 PIM 调用必要性离线分析报告", "",
        f"生成时间：{datetime.now().isoformat(timespec='seconds')}；分支 `codex/deep-investigation-state`；基线 §14.147（`9af31122`）。",
        "**边界**：仅离线读取已有代码、评测记录、专家证据与模型原始对话；不修改运行时代码/提示词/控制器，不重新运行模型，不做新推理/训练/main 合并。", "",
        "## 0. 数据口径与真值纠正", "",
        "- §14.147 C 组 `records.json` 与 §14.141 full60 `records.json` 的 `local_manipulation` 字段已被最终预测覆盖，**不能作真值**；本报告所有真值只从 `samples_16.json` / `samples_60.json` / `samples_200.json` 的 `label`、`local_manipulation`、`mask_path` 读取。",
        "- 16 张真值：Real/Not tampered 4 张（0858、51724 authentic、0824、3aac Real）；Fake/Tampered 8 张（columbia sub19、44747、67476、55762、024 edited、026 edited、110 gecko、51724 edited）；Fake/Not tampered 4 张（024 original、026 original、SD15 836、Midjourney 303）。",
        "- 项目 `bbox_normalized_1000` 约定为 `[y0,x0,y1,x1]`（与 `scripts/analyze_deep_phased_14146.py` 的 mask_bbox/raster_bbox_iou 一致）；本报告 IoU 沿用 §14.147 summary 口径（只有最终 local=Tampered 的最终 suspicious_regions 框计入 IoU；Uncertain 保留框不计入，另在 `per_image_16.json` 保留 retained_region_iou）。",
        "- 所有定量表/原始摘录在 `sft_data/offline_analysis_14148_20261218/analysis/`：`per_image_16.csv/json`、`per_image_timelines.md`、`first_call_analysis.md/json`、`pim_before_states.md/json`、`pim_necessity.md/json`、`pim_contribution.md/json`、`difficulty_comparison.md/json`、`code_prompt_tendency.md`、`cases.md`、`raw_excerpts.json`。", "",
        "## 1. 核心结论摘要", "",
        f"1. **16 张逐图轨迹**：C 组 16/16 最终均实际调用 probe+trufor+pim（48 次有效测量；2 次重复调用跳过：44747、0824；4 次格式重试各1，见时间线）；PIM 11/16 在首次正式裁决前主动调用、5/16 在 LAST CHECK 返回后补调用；首调 15 PROBE/1 TruFor/0 PIM；16/16 首轮 `Suspected Region: none`。",
        f"2. **首调合理性（仅首轮可见原图+输出）**：明确局部异常 {tri_counts.get('clear_local_suspicion',0)}/16（51724 authentic、columbia sub19、024 edited、3aac Real），其中 3 张仍首调 PROBE（51724 authentic、024 edited、3aac），仅 columbia sub19 首调 TruFor 合理（但未给区域）。边界局部疑点 {tri_counts.get('borderline_local_doubt',0)}/16；无具体局部疑点/整图语义异常 {tri_counts.get('no_specific_local_doubt',0)+tri_counts.get('whole_image_semantic_anomaly',0)}/16，PROBE 合理。评价分布：{dict(judg_counts)}。",
        f"3. **PIM 调用前必要性（A–E）**：A={nec_counts.get('A',0)}（明确复核必要：51724 authentic、67476、55762、024 edited、3aac）、B={nec_counts.get('B',0)}（合理但可结束：024 original、026 original、026 edited、0824、110 gecko）、C={nec_counts.get('C',0)}（证据充分/价值有限：0858、44747、SD15、Midjourney 303、51724 edited）、D={nec_counts.get('D',0)}（能力错配：columbia sub19）、E={nec_counts.get('E',0)}。触发：{dict(trig_counts)}。即 10/16 非必需（5C+5B）或更严重（1D），仅 5/16 明确必要；10/16 由具体疑点触发（含强弱），3/16 追求绝对确定，1/16 LAST CHECK 压力，1/16 机械自相矛盾，1/16 能力错配。",
        f"4. **PIM 后实际贡献（1–5）**：1 类有效增益={con_counts.get('1',0)}（51724 authentic 阴性避免 FP、0824 阴性排除假阳性、55762 同区弱支持翻出正确 Tampered）；2 类合理无有效新增={con_counts.get('2',0)}（024 original、024 edited、026 original、110 gecko）；3 类低必要无明显增益={con_counts.get('3',0)}（0858、columbia sub19、44747、SD15、Midjourney 303、51724 edited）；4 类新增证据导致误判={con_counts.get('4',0)}（026 edited，C 的 PIM 阴性被用于放弃 c1）；5 类有效证据未正确采纳={con_counts.get('5',0)}（67476 定位提升未被 C 采纳；3aac 阴性未被采纳且 LAST CHECK 强制改 Fake）。",
        f"5. **16 vs 44 vs 200 难度/选择偏差**：16 张不是全面更难，而是编辑/强候选/高响应低可靠富集的代表样本：§14.141 同版本 16 vs 44 总体正确 14/16（87.5%）vs 39/44（88.6%）接近，但编辑占比 50% vs 22.7%、PROBE 高档 [.8,1] 9/16 vs 13/44、TruFor 强候选样本 37.5% vs 22.7%、高响应低可靠样本 37.5% vs 25.0%、局部正确 8/16（50%）vs 34/44（77.3%）、IoU .3256/.2768 vs .5636/.5128。200 图编辑 30%、三专家 24/200（12%）、PIM 12%；16/16 三位不能主要归因选样，主要是 C 提示/状态/结束成本推动（A 同 16 张仅 4/16 三专家、5/16 PIM）。",
        f"6. **代码/提示倾向**：无硬性首调/三专家/直调 PIM 限制；但工具清单/问题顺序 PROBE 优先（registry order 10/40/50、prompt 第7-30行、用户问题1→2），状态块每轮列 remaining/unused 与允许动作，RULE_1/5/finish 指导/PIM untried 条款要求解释剩余工具且 finish 需论证“cannot materially improve”，加上 LAST CHECK candidate_exclusion 在只剩 PIM 时 allowed_tools=['pim']，形成强 PIM/全工具倾向。模型自身倾向（首轮 Suspected Region none、15/16 首调 PROBE、51724 edited 理由自相矛盾、110/024 edited 误读 PIM 峰值、3aac/67476 不采纳）也独立存在。",
        "7. **最终三选一建议**：**优先选择第 2 项——调整第三位专家价值判断与合理停止策略，再做同批 16 张 A/B/C 对照**；不建议直接按 §14.147 跑剩余 44，也不建议先做 SFT（详见 §7）。", "",
        "## 2. 16 张逐图专家选择与 PIM 必要性对照表", "",
    ]
    lines.append(md_table(
        ["样本", "真值(总/局)", "A|B|C 裁决", "C首调", "C顺序", "PIM时机", "PIM请求区", "必要性/贡献", "首轮分诊/首调评价"], timeline_table))
    lines += [
        "", "注：详细 7 步时间线（首轮→第一/二/三位专家→PIM→finish/最终→LAST CHECK，含原始输出摘录）见 `per_image_timelines.md`；逐图完整字段见 `per_image_16.json`。",
        "",
        "## 3. 首调选择合理性（仅首轮可见原图与模型输出）", "",
        "详见 `first_call_analysis.md`。要点：",
        f"- clear_local_suspicion：51724 authentic（镜片内卡通反射/疑似叠加；模型却写 none 并 PROBE）、columbia sub19（右下异常叶片；首调 TruFor 合理但无区域）、024 edited（猫尾阴影/蛋糕装饰/水印字体；仍 PROBE）、3aac Real（无人机接触阴影反射/峡谷边缘模糊；仍 PROBE）。",
        "- borderline_local_doubt：55762（乐高边缘/景深/白背景拼接；PROBE 可接受但 TruFor 更贴合）、026 edited（鸟轮廓轻微融合；borderline）、SD15（镜腿细节模糊；probe 可合理）、110 gecko（整体纹理均匀，无明确边界；probe 合理）。",
        "- 无具体局部疑点：0858、44747、67476、024 original、0824、Midjourney 303、51724 edited（probe 合理）；026 original 是整图主体语义异常（水下鸟形生物，whole_image_semantic_anomaly；probe 合理）。",
        "- 更适合首调：columbia sub19→TruFor；51724 authentic/024 edited/3aac→TruFor 或 PIM；55762/026 edited 若坚持局部疑点优先→TruFor（PROBE 仍可接受）。",
        "- 首调偏向检查：见 `code_prompt_tendency.md` §4（registry/工具顺序、问题顺序、Suspected Region 可选、模型先验）。",
        "",
        "## 4. PIM 调用前必要性与调用后实际贡献", "",
        "必要性回放（隐藏 PIM 返回与真值）见 `pim_necessity.md/json`，调用前状态见 `pim_before_states.md/json`，实际贡献见 `pim_contribution.md/json`。",
        "",
        "### 4.1 必要性汇总", "",
        f"- A={nec_counts.get('A',0)}：51724 authentic（具体反射疑点+TruFor .715/.475）、67476（.750/.414 定位不清）、55762（.854/.546 高响应中低可靠）、024 edited（三高响应低可靠宽候选+原图多局部异常）、3aac（.820/.463+接触区疑点）。",
        f"- B={nec_counts.get('B',0)}：024 original（c1 全图高响应低可靠，但低图级分+水印可解释）、026 original（c1 .681/.415 低可靠，但水印+低分）、026 edited（c1 .744/.414 大框低可靠，但低分+水印）、0824（c1/c2 .83/.52/.40 小区域，图级极低+原图自然）、110 gecko（c1 .735/.396 临界低可靠，原图纹理均匀）。",
        f"- C={nec_counts.get('C',0)}：0858、44747、SD15、Midjourney 303、51724 edited（分别对应策略2/1/1/2/2：低分无强候选、强候选已足、强候选已足、极低分+LAST CHECK 推动、低分+理由矛盾）。",
        f"- D={nec_counts.get('D',0)}：columbia sub19（用 PIM 判断 AI 生成/后期来源，能力错配；亦冗余）。",
        f"- 触发：{dict(trig_counts)}。具体疑点触发 10/16，追求绝对确定 3/16，LAST CHECK 推动 1/16，机械/自相矛盾 1/16，能力错配 1/16。",
        "",
        "### 4.2 贡献汇总与实际观测/离线推断", "",
        f"- 1 类（合理+有效增益）{con_counts.get('1',0)}：51724 authentic（PIM c1 请求区 mean .122/高响应0→模型采纳阴性避免 Tampered FP；A 也 Uncertain）、0824（prior c1–c3 PIM 响应 .019/.198/0→维持 Real/Not；A 也正确）、55762（PIM c1 同区弱支持 .267/peak .722/high .222 并入 c1→C 局部 Uncertain→Tampered 正确；B 同 PIM 未采纳）。",
        f"- 2 类（合理无有效新增）{con_counts.get('2',0)}：024 original（仅水印同区确认）、024 edited（c1 请求区 .028 阴性，模型短暂误用被 LAST CHECK 纠正，最终同 A）、026 original（c1 阴性 .006/水印同区/独立 c4 .677，未改变 Uncertain）、110 gecko（c1 请求区 .110 弱，模型先误引外区 .9098 后纠正，无同区新增）。",
        f"- 3 类（低必要无明显增益）{con_counts.get('3',0)}：0858、columbia sub19、44747、SD15、Midjourney 303、51724 edited。",
        f"- 4 类（新增证据致误判）{con_counts.get('4',0)}：026 edited（PIM c1 阴性 .023 + 水印同区 → C 放弃 c1 判 Not tampered 错；A Uncertain、B Tampered 正确但不同提示，非同因）。",
        f"- 5 类（有效未采纳）{con_counts.get('5',0)}：67476（PIM 合并 c2 bbox IoU .8456/pixel .5917 显著优于 TruFor c1 .1675/.2473；B 采纳、C Uncertain 丢框）、3aac（PIM c1 请求区 0 响应强阴性，模型仍 Tampered，且 LAST CHECK 强制总体 Real→Fake）。",
        "- 离线推断边界：无 PIM 反事实重跑；A/B/C 是不同提示/流程版本，跨版本改判仅作参照，不能把 C→A/B 差异直接归因 PIM。所有“实际观测”均指 trace/records 可见的 PIM 返回数值、模型原文引用及最终裁决。",
        "",
        "## 5. 16 张 / 剩余 44 张 / 原 200 张难度比较摘要", "",
        "详见 `difficulty_comparison.md/json`。",
        f"- §14.141 同版本：16 vs 44：总体正确 14/16（87.5%）vs 39/44（88.6%）；局部正确 8/16（50%）vs 34/44（77.3%）；编辑 Tampered 4/8 vs 8/10；未编辑局部弃权 3/8 vs 6/34；IoU bbox/pixel .3256/.2768 vs .5636/.5128；TruFor 专家局部错误 3/16（18.8%）vs 6/44（13.6%）；top 候选定位 pixel IoU .2826 vs .4127、命中 4/8 vs 6/10；16 编辑图总体 8/8 判 Fake 正确（PROBE 均值 .923）但局部仅 4/8 Tampered，难点在局部而非总体。",
        "- 样本固有分布：16 编辑 50% vs 44 22.7% vs 200 30%；PROBE 高档 [.8,1] 9/16 vs 13/44 vs 66/200；PROBE 临界 0/16 vs 4/44 vs 11/200；TruFor 候选响应≥.75 41.0% vs 24.3%（200 高响应存在 96%，其中低可靠 67.5%）；强候选样本 37.5% vs 22.7%；高响应低可靠样本 37.5% vs 25.0%；map high_frac .132 vs .075；低可靠像素 .098 vs .031。",
        "- 策略/选样区分：§14.141 同 16 张 A 仅 4/16 三专家、5/16 PIM；§14.147 C 16/16 三专家、16/16 PIM；§14.142 200 G_auto_deep 24/200（12%）三专家/PIM。说明 16/16 三专家主要不是选样造成，而是 §14.147 提示/LAST CHECK/停止策略导致；选样确实让局部更挑战（编辑、强候选、高响应低可靠偏多）。",
        "- 16 张来源：§14.114/§14.115/§14.124 代表样本，按 obvious 6/subtle 2/mid 3/Real 3/SD15 1/Midjourney 1 人工挑选，无随机抽样记录；历史用于小批快速迭代。",
        "- 是否先跑剩余 44：否（先调整第三位/停止策略并同批 16 验证；44 虽低分样本更多，但 C 提示仍会机械三位、放大成本且不能检验合理停止）。",
        "",
        "## 6. 当前提示及代码的调用倾向摘要", "",
        "详见 `code_prompt_tendency.md`。核心：",
        "- 硬限制：无首调/三专家/PIM 强制；仅阶段动作/单动作/工具一次/预算/LAST CHECK 权限等。",
        "- 提示倾向：PROBE 首列+问题1总体先→首调锚定；`remaining/unused` 每轮展示+finish 需解释剩余工具不能改善+PIM untried 必须决定/解释→耗尽/补齐；`candidate_exclusion` 对低可靠/未解释候选触发、只剩 PIM 时 allowed_tools=['pim']→LAST CHECK 推动 PIM；TruFor“concrete doubts … may call PIM”在低可靠候选普遍存在时几乎总可援引。",
        "- 模型自身：16/16 Suspected Region none、15/16 首调 PROBE；11/16 首裁前主动三位；51724 edited 自相矛盾；55762 误称预算耗尽；110/024 edited 误读 PIM 区域；3aac/67476 不采纳。",
        "- `candidate_policy.py` 强阈值/水印例外/“自然不足以否决”等规则本身不是调用强制，但其严格解释要求与 PIM 低可靠条款组合放大了提示倾向。",
        "",
        "## 7. 建议的自主调查与合理停止策略（离线建议，未改运行时）", "",
        "1. **首调决策规则显式化并消除顺序锚定**：把局部工具描述/Suspected Region 字段放在更前（或按“明确局部疑点→TruFor/PIM；无具体局部疑点→PROBE；整图语义异常但无局部边界→PROBE”的决策表放在用户问题前）；要求模型若视觉文字指出具体异常必须填 Suspected Region 并说明为何不首调局部工具（当前 16/16 none）。",
        "2. **停止/第三位专家价值门**：在调查提示与状态块中增加清晰可执行的“停止即允许”规则：①TruFor 强候选（mean≥.75 & rel≥.60）且无同区反证→可直接采纳、停止局部，不需要 PIM（明确“肉眼不可见”不构成复核理由）；②TruFor 低图级分且无 ≥.75 候选/无具体原图疑点→允许结束，不以“未用 PIM 无法证明绝对无编辑”为由追加；③PIM 仅在（a）TruFor 响应≥.75 但同区可靠性<.60/定位不清，或（b）原图具体未决疑点 TruFor 未覆盖/异常图不一致，或（c）水印/自然解释与强候选冲突需要第二图时调用；④两维均已有有效测量且无具体未决疑点时，剩余工具可用本身不构成调用理由（明确把可用工具标为 optional 而非 remaining checklist）。",
        "3. **降低未用工具解释成本与状态压力**：状态块在每维 Measured 后不再列 `remaining/unused` 或改为 `optional tools`；finish 说明改为简短（无需逐工具论证“cannot materially improve”），只有模型主张证据不足/Uncertain 时才需解释为何不补测；删除/弱化“do not leave an unused relevant tool unexplained”；为合理单/双专家结案提供正反例（强 TruFor 单局部、低分无候选单 probe、PIM 阴性不可否定强 TruFor 等）。",
        "4. **LAST CHECK 去机械推动**：`candidate_exclusion` 不应仅因低可靠性/弱候选或未复现就要求同区排除；仅对 ≥.75 高响应且未解释/强候选高可靠未采纳发起，并避免“只剩 PIM → allowed_tools=['pim']”的暗示（改为可结束说明或明确允许 finish 并接受证据不足）；覆盖率返回中明确“一位有效局部测量即可，无需 PIM 补齐”；保留 local_closing 防止 Tampered 无强候选，但避免把低可靠弱候选写成“高响应候选”。",
        "5. **PIM 能力边界与采纳规则**：明确 PIM 不能判断整图 AI 生成/生成 vs 后期来源；禁止用 PIM 解决 PROBE 低与局部 Tampered 冲突（columbia 型）；强化“请求区域 vs PIM 实际他区峰值”区分（110/024 edited 型误读）；对 PIM 合并同区候选（67476 型）给出采纳定位优先规则，对 PIM 明确阴性不得把 TruFor 中等响应直接升级 Tampered 也不得自动降 Not tampered（026 edited 型应保留 Uncertain）。",
        "6. **若规则/提示调整后仍不稳定**：再用受控同批 16 张采集（或扩量）高质量专家选择/停止/采纳轨迹做 SFT（选项3），而不是在未修正系统性提示/控制器推动前先扩 44/60 或先 SFT。",
        "",
        "### 最终三选一判断", "",
        "**推荐：调整第三位专家价值判断与合理停止策略后，再做同批 16 张对照（第 2 项）。**",
        "- 依据：16/16 三专家与 16/16 PIM 中仅 5/16 必要（A），10/16 属 B/C、1/16 D；实际贡献仅 3/16 有效增益、4/16 无新增、6/16 低必要无增益、1/16 致误判、2/16 有效未采纳；问题集中在可先通过提示/状态/LAST CHECK 规则修正的第三位价值判断与 PIM 采纳/停止成本，而非样本不足或模型固定能力；16 张选样富集编辑/强候选/高响应低可靠使局部难度真实存在，但同版本 A 仅 4/16 三专家、200 图仅 12% 三专家证明机械三位主要来自 §14.147 策略。",
        "- 不选第 1 项（直接剩余 44 验证）：未解决机械三位/PIM 价值判断时会放大无效调用与成本，且 44 中低分/无编辑样本更多，无法区分选样效应与策略问题。",
        "- 不选第 3 项（先 SFT）：当前 16 张仅 1 组 A/B/C，系统提示/LAST CHECK 仍有明确可修的偏置（remaining/unused、解释成本、candidate_exclusion 只剩 PIM），先做受控规则/提示校准成本更低、可解释、便于同批 16 验证；SFT 作为规则调整不足时的后备。",
        "",
        "## 8. 局限性", "",
        "- 本分析为离线事后审查，首调/必要性/贡献的人工评分含判断成分；已在各表给出依据与边界样本说明（尤其 024 edited、0824、026 edited、110、51724 authentic、3aac、columbia sub19 的 A/C/D/B 边界）。",
        "- 无 PIM 反事实重跑；A/B/C 跨版本结果不能作单变量因果；贡献评价中的“有效增益/误判”按 C 轨迹观测与跨臂对照标注。",
        "- 16 张样本量小，难度统计检验为探索性（Fisher/Mann-Whitney p 值仅参考）；200 图缺逐候选列表/PIM region_check，部分候选级指标不可比。",
        "- 未修改任何运行时代码/提示/控制器；建议部分留待用户审核后另开实验。",
    ]
    (ANA / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_readme(rows: List[dict], difficulty: dict):
    nec = Counter(r["pim_necessity"]["grade"] for r in rows)
    con = Counter(r["pim_contribution"]["grade"] for r in rows)
    text = f"""# §14.148 自主调查与 PIM 调用必要性离线分析

- 分支：`codex/deep-investigation-state`；基线 §14.147（`9af31122`）；生成时间：{datetime.now().isoformat(timespec='seconds')}。
- 边界：只离线读取已有代码、§14.147 16 张 C traces/records、§14.146 B records、§14.141 A baseline/full60、§14.142 200 图结果与 samples 真值；不修改运行时代码/提示词/控制器，不重新运行模型，不训练，不合并 main。
- 真值：全部从 `samples_16.json` / `samples_60.json` / `samples_200.json` 读取；§14.147/§14.141 records 的 `local_manipulation` 已被最终预测覆盖，不作真值。
- 坐标约定：`bbox_normalized_1000 = [y0,x0,y1,x1]`（与 §14.146/§14.147 分析脚本 mask_bbox/raster_bbox_iou 一致）。

## 关键结果

- 16/16 C 最终调用 probe+trufor+pim（48 次有效测量，2 次重复跳过，4 次格式重试）；PIM 11/16 首裁前主动、5/16 LAST CHECK 后；首调 15 PROBE / 1 TruFor / 0 PIM；16/16 首轮 Suspected Region: none。
- 首调合理性（仅首轮原图+模型输出）：明确局部异常 4 张，其中 3 张仍首调 PROBE（51724 authentic、024 edited、3aac），1 张首调 TruFor 合理（columbia sub19，未给区域）；8 张无具体局部疑点/整图语义异常，PROBE 合理。
- PIM 必要性（调用前、隐藏返回与真值）：A={nec.get('A',0)}、B={nec.get('B',0)}、C={nec.get('C',0)}、D={nec.get('D',0)}、E={nec.get('E',0)}（明确必要仅 5/16）。
- PIM 贡献（调用后实际观测）：1={con.get('1',0)}、2={con.get('2',0)}、3={con.get('3',0)}、4={con.get('4',0)}、5={con.get('5',0)}（有效增益 3/16；用后无有效新增 4/16；低必要无增益 6/16；致误判 1/16；有效未采纳 2/16）。
- 难度：§14.141 同版本 16 vs 44 总体正确 14/16 vs 39/44 接近；局部正确 8/16（50%）vs 34/44（77.3%）、IoU .3256/.2768 vs .5636/.5128 更低；16 编辑占 50% vs 22.7%、PROBE 高档 9/16 vs 13/44、强候选样本 37.5% vs 22.7%。16/16 三专家主要不是选样（A 同 16 仅 4/16 三专家、200 G 仅 12%），而是 §14.147 提示/状态/LAST CHECK 推动。
- 最终建议：选择第 2 项——先调整第三位专家价值判断与合理停止策略，再做同批 16 张 A/B/C 对照；不直接扩 44、不先 SFT。

## 文件

- `analysis/report.md`：主报告（§0–§8）。
- `analysis/per_image_16.csv/json`：16 张逐图专家选择、A/B/C 裁决、PIM 前后字段、首调判断、PIM 必要性/贡献评分。
- `analysis/per_image_timelines.md`：16 张 7 步时间线（首轮→三位专家→PIM→finish/最终→LAST CHECK）。
- `analysis/first_call_analysis.md/json`：首调合理性（仅首轮可见信息）。
- `analysis/pim_before_states.md/json`：隐藏 PIM 返回/真值的调用前回放。
- `analysis/pim_necessity.md/json`：A–E 分类与依据。
- `analysis/pim_contribution.md/json`：1–5 贡献分类、实际观测/因果边界。
- `analysis/difficulty_comparison.md/json`：16/剩余44/原200 难度、选择偏差、分层、测试。
- `analysis/cases.md`：典型案例原始模型输出与专家证据。
- `analysis/code_prompt_tendency.md`：提示/代码调用倾向与硬限制/提示/模型行为区分。
- `analysis/raw_excerpts.json`：原始模型输出、finish、LAST CHECK、关键专家证据摘录。
- 脚本：`scripts/analyze_offline_14148.py`（核心提取与难度计算）、`scripts/offline_14148_report.py`（人工离线评分与逐图/贡献/首调输出）、`scripts/offline_14148_docs.py`（难度/倾向/案例/主报告生成）。
- 原始数据：`sft_data/deep_dual_investigation_14147_20261218/`、`sft_data/deep_phased_investigation_14146_20261218/`、`sft_data/deep_review_independent_synthesis_14141_20261215/full60/`、`sft_data/base200_full_comparison_14142_20261216/`。
"""
    (OUT / "README.md").write_text(text, encoding="utf-8")


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

def run_full():
    ANA.mkdir(parents=True, exist_ok=True)
    rows, details = core.build_c_rows()
    rows = rep.enrich_rows(rows, details)
    difficulty = core.build_difficulty()
    # clean development probe file
    probe = ANA / "_raw_probe_14148.json"
    if probe.exists():
        probe.unlink()
    rep.write_per_image(rows, details)
    rep.write_first_call(rows, details)
    rep.write_pim_necessity(rows)
    rep.write_pim_before_states(rows, details)
    rep.write_pim_contribution(rows, details)
    rep.write_timelines(rows, details)
    rep.write_raw_excerpts(rows, details)
    write_difficulty(difficulty, rows)
    write_code_prompt_tendency(rows)
    write_cases(rows, details)
    write_report(rows, details, difficulty)
    write_readme(rows, difficulty)
    print("done ->", OUT)
    return rows, details, difficulty
