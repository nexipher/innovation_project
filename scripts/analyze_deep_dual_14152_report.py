#!/usr/bin/env python3
"""Render §14.152 full-60 three-arm report and cases.md."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
OUT_DEFAULT = ROOT / "sft_data" / "deep_dual_investigation_14152_20261219" / "analysis"
OUT = OUT_DEFAULT

# Offline analyst review of every unedited local-FP sample across A/B/C.
# Keys: sample_id -> (category, short evidence quote). Categories:
# "水印区域", "自然结构", "其他".
MANUAL_STRUCTURE_FP_REVIEW = {
    "A": {
        "genimage__SD15__836_sdv5_00039__q95": (
            "其他", "强 TruFor 候选 c1 位于非结构区域；文本称无具体结构解释，仍支持局部编辑"),
        "mnw__Real__DIV2K_valid_HR__0857__q95": (
            "自然结构", "原图中心“牙齿”结构纹理重复、边缘模糊，与响应区域吻合，无自然结构解释，支持局部编辑"),
        "eb_gen_081_ostrich__original": (
            "水印区域", "bbox 与水印重合；文本写位于图像右下角水印附近，但称无具体原图结构（如水印、文字、边界）能解释，仍判 Tampered"),
    },
    "B": {
        "genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95": (
            "其他", "PIM 高响应覆盖金色弯曲物体；文本称无任何自然结构（水印/边框/文字/物体边界）能解释"),
        "genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95": (
            "其他", "TruFor 强候选 c1 位于企鹅头部及喙部；文本称无明显自然结构可解释"),
        "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95": (
            "自然结构", "结合原图中无人机与地面接触处阴影和反射关系不自然，背景峡谷边缘有轻微模糊感，可支持局部 Tampered"),
        "mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95": (
            "其他", "PIM 高响应覆盖人物上半身并与 TruFor 重叠；文本称无具体原图结构能解释"),
        "eb_gen_045_letter_style_outdoor__original": (
            "水印区域", "TruFor 和 PIM 均在图像右下角“Parti ImagenSR”水印区域检测到高响应并重叠，支持局部 Tampered"),
        "eb_gen_016_letter_style_real__original": (
            "水印区域", "TruFor 在右下角“Imagen”水印区域检测到高响应；称水印立体感和材质与砖墙背景不一致，支持局部编辑"),
    },
    "C": {
        "genimage__SD15__836_sdv5_00039__q95": (
            "其他", "强 TruFor 响应 0.776/可靠性 0.650，无具体同区反证，支持局部编辑"),
        "genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95": (
            "自然结构", "黄色椅子悬浮、透视不一致、边缘融合异常、缺乏真实接触阴影，称为明显局部编辑迹象（两工具候选均未覆盖请求区域）"),
        "genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95": (
            "其他", "TruFor 0.840 与 PIM 0.853 候选区域高重叠 IoU 0.722，无具体同区反证，支持局部 Tampered"),
        "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95": (
            "其他", "PIM 在独立区域发现强响应 0.925，覆盖 TruFor 未覆盖区域，无具体同区反证，支持局部编辑"),
        "mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95": (
            "其他", "PIM 0.955 与 TruFor 0.719 候选区域重叠 IoU 0.412，无具体同区反证，支持局部 Tampered"),
        "eb_gen_081_ostrich__original": (
            "水印区域", "bbox 位于右下角水印区域；TruFor 与 PIM 强同区响应，文本称无具体同区反证，支持局部 Tampered"),
        "eb_gen_026_bird__original": (
            "水印区域", "bbox 位于右下角水印区域；文本称该区域无可见自然结构（如水印、文字、边缘）可解释异常，支持局部 Tampered"),
        "eb_gen_016_letter_style_real__original": (
            "水印区域", "右下角“Imagen”水印区域 TruFor 0.896/PIM 同区支持；文本称水印立体感和材质与背景不一致，支持局部编辑"),
    },
}


def fnum(v, nd=4):
    if v is None:
        return "—"
    if isinstance(v, bool):
        return "是" if v else "否"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        s = f"{v:.{nd}f}".rstrip("0").rstrip(".")
        return s if s else "0"
    return str(v)


def pct(num, den):
    if not den:
        return "—"
    return f"{num}/{den}={num / den * 100:.1f}%"


def pct1(x):
    return "—" if x is None else f"{x * 100:.1f}%"


def rate_or_none(num, den):
    return None if not den else num / den


def md_table(headers: List[str], rows: List[List[Any]]) -> str:
    lines = ["| " + " | ".join(str(h) for h in headers) + " |",
             "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        lines.append("| " + " | ".join(
            str(x).replace("|", "\\|").replace("\n", " ") for x in r) + " |")
    return "\n".join(lines)


def _cell(s: Any, max_chars: Optional[int] = None) -> str:
    text = "" if s is None else str(s)
    text = text.replace("|", "\\|").replace("\n", " ")
    if max_chars and len(text) > max_chars:
        text = text[:max_chars - 1] + "…"
    return text


def _trunc(text: str, n=600):
    s = " ".join((text or "").split())
    return s if len(s) <= n else s[:n] + "…"


def _delta(a, b, digits=4):
    if a is None or b is None:
        return None
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        d = b - a
        return round(d, digits) if isinstance(a, float) or isinstance(b, float) else d
    return None


def _fmt_delta(v):
    if v is None:
        return "—"
    if isinstance(v, float):
        return f"{v:+g}"
    if isinstance(v, int):
        return f"{v:+d}"
    return str(v)


def _arm_det(summary, arm, stratum):
    return summary["metrics"][arm][stratum]["detection"]


def _arm_auto(summary, arm, stratum):
    return summary["metrics"][arm][stratum]["autonomy"]


def _arm_cost(summary, arm, stratum):
    return summary["metrics"][arm][stratum]["stability_cost"]


def _arm_adopt(summary, arm, stratum):
    return summary["metrics"][arm][stratum]["adoption"]


def _section_detection(L, summary, data):
    L.append("## 2. 检测性能与定位\n")
    L.append("**指标口径（明确）：** 总体准确率=`overall_correct/n`，分母包含全部样本且弃权/校验失败计错误；"
             "总体 BA=(Fake 检出率 + Real 判对率)/2；总体 Precision/Recall/F1 以 Fake 为正类（TP=Fake→Fake，"
             "FP=Real→Fake，FN=Fake 非 Fake（含 Real/弃权），弃权计入分母、不计 TP/FP）；"
             "真实图=Real 24张，判对=预测 Real、误报=预测 Fake、弃权=Uncertain；Fake 36张检出=预测 Fake、"
             "漏检=预测 Real、弃权=Uncertain；局部准确率=`local_correct/n`（编辑 Tampered 或未编辑 Not tampered）；"
             "局部 BA=(编辑 Tampered 检出率 + 未编辑 Not tampered 率)/2；局部 P/R/F1 以 Tampered 为正类"
             "（TP=编辑→Tampered，FP=未编辑→Tampered，FN=编辑非 Tampered（含漏检/弃权），弃权计入分母）；"
             "未编辑 Not tampered=42张，误报=预测 Tampered，弃权=Uncertain；both=总体与局部同时判对；"
             "mask-bbox/pixel IoU 均值对 18 张编辑图取（无预测框/弃权记 0），并另列检出 Tampered 子集均值；"
             "定位命中率=编辑18张中预测 `suspicious_regions` 且 pixel IoU≥0.1 的样本占比（bbox≥0.1 另列）；"
             "`局部 Tampered 且定位正确`=编辑图中 local=Tampered 且 pixel IoU≥0.1 的样本数。"
             "真值统一来自原始 `samples_60.json`（records 预测不作为真值）。\n\n")
    L.append("### 2.1 原16 / 剩余44 / 完整60 核心检测指标（A/B/C）\n")
    headers = ["层", "组", "总体 对/错/弃权=准确率", "总体 BA", "总体 P/R/F1",
               "局部 对/错/弃权=准确率", "局部 BA", "局部 P/R/F1", "both", "bbox/pixel IoU",
               "命中率(pixel≥.1)", "Tampered+定位正确", "校验失败", "synthesis完成"]
    rows = []
    for stratum, label in (("old16", "原16"), ("rest44", "剩余44"), ("full60", "完整60")):
        for arm in ("A", "B", "C"):
            d = _arm_det(summary, arm, stratum)
            rows.append([
                label, arm,
                f"{d['overall_correct']}/{d['overall_wrong']}/{d['overall_abstain']}="
                f"{pct1(d['overall_accuracy'])}",
                fnum(d['overall_balanced_accuracy']),
                f"{fnum(d['overall_precision'])}/{fnum(d['overall_recall'])}/{fnum(d['overall_f1'])}",
                f"{d['local_correct']}/{d['local_wrong']}/{d['local_abstain']}="
                f"{pct1(d['local_accuracy'])}",
                fnum(d['local_balanced_accuracy']),
                f"{fnum(d['local_precision'])}/{fnum(d['local_recall'])}/{fnum(d['local_f1'])}",
                f"{d['both_correct']}/{d['n']}",
                f"{fnum(d['iou_bbox_mean_edited'])}/{fnum(d['iou_pixel_mean_edited'])}",
                pct(d['localization_hit_pixel_ge_0.1_n'], d['edited_n']) +
                f" (bbox {pct1(d['localization_hit_bbox_ge_0.1_rate'])})",
                f"{d['local_tampered_and_localization_hit_pixel_ge_0.1_n']}/"
                f"{d['local_tampered_and_localization_hit_bbox_ge_0.1_n']}(pixel/bbox)",
                d['verdict_validation_failed_n'],
                f"{d['synthesis_completed_n']}/{d['n']}",
            ])
    L.append(md_table(headers, rows) + "\n")

    L.append("### 2.2 真实类别与编辑/未编辑分组（原16 / 剩余44 / 完整60 × A/B/C）\n")
    L.append("| 层 | 组 | 分组 | n | 总体正确/准确率 | 总体弃权 | 局部正确/准确率 | 局部弃权 | 分组关键结果 |\n")
    L.append("|---|---|---|---:|---:|---:|---:|---:|---|\n")
    for stratum, label in (("old16", "原16"), ("rest44", "剩余44"), ("full60", "完整60")):
        for arm in ("A", "B", "C"):
            for grp, src, key, detail_fn in (
                ("Real", "by_label", "Real",
                 lambda d: f"判对/FP/弃权={d['real_correct']}/{d['real_fp']}/{d['real_abstain']}"),
                ("Fake", "by_label", "Fake",
                 lambda d: f"检出/漏检/弃权={d['fake_detected']}/{d['fake_missed']}/{d['fake_abstain']}"),
                ("edited", "by_local", "Tampered",
                 lambda d: f"Tampered/漏检/弃权={d['edited_tampered_detected']}/{d['edited_missed']}/{d['edited_abstain']}"),
                ("unedited", "by_local", "Not tampered",
                 lambda d: f"Not tampered/误报/弃权={d['unedited_not_tampered_correct']}/{d['unedited_local_fp']}/{d['unedited_abstain']}"),
            ):
                store = summary[src][arm][stratum]
                e = store.get(key) or {}
                d = e.get("detection") or {}
                if not d:
                    continue
                L.append(
                    f"| {label} | {arm} | {grp} | {d['n']} | "
                    f"{d['overall_correct']}/{d['n']}={pct1(d['overall_accuracy'])} | "
                    f"{d['overall_abstain']} | "
                    f"{d['local_correct']}/{d['n']}={pct1(d['local_accuracy'])} | "
                    f"{d['local_abstain']} | {detail_fn(d)} |\n")
    L.append("\n- 完整60分母：Real=24、Fake=36、edited=18、unedited=42；"
             "所有比率均以对应分组全部样本为分母；弃权与同维错误分开统计，"
             "Precision/Recall/F1 计算中弃权按非阳性计入分母。"
             "分组内部局部/总体准确率均以该子集样本为分母。\n")

    L.append("\n### 2.3 五个数据集分组（原16 / 剩余44 / 完整60；三组 A/B/C）\n")
    L.append("| 层 | 数据集 | 组 | n | 总体正确/准确率 | 总体BA | 局部正确/准确率 | 局部BA | edited Tampered | unedited FP | both | bbox/pixel IoU | 命中率(pixel≥.1) |\n")
    L.append("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|\n")
    datasets = sorted({r["dataset"] for r in data["samples60"]})
    for stratum, slabel in (("old16", "原16"), ("rest44", "剩余44"), ("full60", "完整60")):
        for ds in datasets:
            for arm in ("A", "B", "C"):
                e = summary["by_dataset"][arm][stratum].get(ds) or {}
                d = e.get("detection") or {}
                if not d:
                    continue
                L.append(f"| {slabel} | {ds} | {arm} | {d['n']} | "
                         f"{d['overall_correct']}/{d['n']}={pct1(d['overall_accuracy'])} | "
                         f"{fnum(d['overall_balanced_accuracy'])} | "
                         f"{d['local_correct']}/{d['n']}={pct1(d['local_accuracy'])} | "
                         f"{fnum(d['local_balanced_accuracy'])} | "
                         f"{d['edited_tampered_detected']}/{d['edited_n']} | "
                         f"{d['unedited_local_fp']}/{d['unedited_n']} | "
                         f"{d['both_correct']}/{d['n']} | "
                         f"{fnum(d['iou_bbox_mean_edited'])}/{fnum(d['iou_pixel_mean_edited'])} | "
                         f"{pct1(d['localization_hit_pixel_ge_0.1_rate'])} |\n")
    L.append("\n- 原16每个数据集样本较少（如 Columbia 1张、GenImage 3张），分母见 n 列，比例需谨慎解读；"
             "全部五数据集 × 三层 × 三组数值保存在 `analysis/summary.json` 的 `by_dataset`。\n\n")


def _section_autonomy(L, summary, data):
    L.append("## 3. 自主调查能力\n")
    L.append("**指标口径：** 首调按首个专家调用工具；`§14.148明确局部疑点`=离线人工评分 clear_local_suspicion"
             "（仅原16有，4张）；`首轮Suspected Anomalies=具体异常`=从首轮 trace planning 文本按统一分类器得到的"
             "具体局部异常代理（可覆盖完整60，但不是人工评分）；首裁前两维/≥2专家、主动补测、LAST CHECK 返回/"
             "后补测、首次 finish 退回仅 B/C 分离阶段记录支持（A §14.141 main 无 phase_turn_records/finish，"
             "记为不可比较，不视为0）；无 PROBE 而总体弃权、无局部专家而局部弃权、单双三专家、PIM 调用/首调"
             "A/B/C 均可由执行顺序记录计算。\n\n")
    L.append("### 3.1 核心自主调查指标（原16 / 剩余44 / 完整60）\n")
    headers = ["层", "组", "首调 probe/trufor/pim（比例）", "明确局部疑点局部首调(人工/代理)",
               "首裁前整体/局部已测", "首裁前两维均已测", "首裁前≥2专家", "首裁前≥2次调用",
               "主动补测(次/样本)", "LAST CHECK后补测(次/样本)", "补测次数占比(主动:LC后)",
               "首次finish后LC返回调查",
               "单/双/三专家", "PIM调用", "PIM首调", "PIM首裁前/后LC调用",
               "无PROBE总体弃权", "无局部专家局部弃权"]
    rows = []
    for stratum, label in (("old16", "原16"), ("rest44", "剩余44"), ("full60", "完整60")):
        for arm in ("A", "B", "C"):
            a = _arm_auto(summary, arm, stratum)
            n = a["n"]
            ft = a["first_tool_distribution"]
            ftr = a.get("first_tool_rates") or {}
            ft_s = (f"{ft.get('probe',0)}({pct1(ftr.get('probe'))})/"
                    f"{ft.get('trufor',0)}({pct1(ftr.get('trufor'))})/"
                    f"{ft.get('pim',0)}({pct1(ftr.get('pim'))})")
            clear_txt = (f"{a['clear_local_suspicion_local_first_n']}/"
                         f"{a['clear_local_suspicion_rated_n']}" if a.get(
                             "clear_local_suspicion_rated_n") else "—")
            spec_txt = (f"{a['first_specific_local_suspicion_local_first_n']}/"
                        f"{a['first_specific_local_suspicion_n']}" if a.get(
                            "first_specific_local_suspicion_n") else "—")
            if a.get("first_verdict_both_measured_n") is not None:
                fv_pair = (f"{a.get('first_verdict_global_measured_n')}/"
                           f"{a.get('first_verdict_local_measured_n')}")
                fv_both = str(a["first_verdict_both_measured_n"])
                fv_ge2 = str(a["first_verdict_ge2_experts_n"])
                pre_ge2 = str(a["pre_first_formal_ge2_calls_n"])
                active = f"{a['active_retests_total']}/{a['active_retest_samples_n']}"
                postlc = f"{a['post_last_check_retests_total']}/{a['post_last_check_retest_samples_n']}"
                at = int(a["active_retests_total"] or 0)
                pt = int(a["post_last_check_retests_total"] or 0)
                ratio_txt = (f"{at}:{pt}="
                             f"{at/(at+pt)*100:.1f}%:{pt/(at+pt)*100:.1f}%"
                             if (at + pt) else "—")
                retfin = str(a["first_finish_returned_samples_n"])
                pim_timing = f"{a['pim_pre_verdict_calls_total']}/{a['pim_post_last_check_calls_total']}"
            else:
                fv_pair = fv_both = fv_ge2 = pre_ge2 = active = postlc = ratio_txt = \
                    retfin = pim_timing = "—"
            rows.append([
                label, arm, ft_s,
                f"{clear_txt} / {spec_txt}",
                fv_pair, fv_both, fv_ge2, pre_ge2, active, postlc, ratio_txt, retfin,
                f"{a['single_expert_n']}/{a['double_expert_n']}/{a['triple_expert_n']}",
                f"{a['pim_called_n']}/{n}",
                str(a["pim_first_call_n"]),
                pim_timing,
                f"{a['no_probe_overall_abstain_n']}/{n}",
                f"{a['no_local_expert_local_abstain_n']}/{n}",
            ])
    L.append(md_table(headers, rows) + "\n")
    L.append("- 明确局部疑点局部首调列：人工=§14.148 clear_local_suspicion 4张（仅原16）；代理=首轮 "
             "`Suspected Anomalies` 判定 concrete 的样本（各层 n 见上表分母）。\n")
    L.append("- `首裁前整体/局部已测`=首次正式裁决时对应维度测量状态为 Measured 的样本数；"
             "`首裁前≥2次调用`=B/C 首次正式裁决前实际专家调用次数≥2（非重复跳过）；A 无该记录。"
             "`主动补测` / `LAST CHECK后补测` 分别为调查阶段自主补测与复核返回后补测的文件记录次数/样本数，"
             "占比按两者总次数计算。`首次finish后LC返回调查`=首次 finish_investigation 后有 LAST CHECK "
             "退回调查的样本数（等价于存在多次 finish 且发生 last_check_return_to_investigation）。\n")
    L.append("- PIM 首裁前/后 LC 列=首正式裁决前 PIM 调用次数 / LAST CHECK 后 PIM 调用次数（仅 B/C；A 无相位记录）。\n")
    L.append("\n#### 3.1a 首次正式裁决前两维测量状态与连续调用分布（B/C）\n")
    L.append("| 层 | 组 | 整体已测 | 局部已测 | 两维均测 | 仅整体 | 仅局部 | 均未测 | "
             "无整体测量却给明确总体 | 无局部测量却给明确局部 | 首裁前调用次数分布 | 首裁前≥2次调用 |\n")
    L.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|\n")
    for stratum, label in (("old16", "原16"), ("rest44", "剩余44"), ("full60", "完整60")):
        for arm in ("B", "C"):
            a = _arm_auto(summary, arm, stratum)
            L.append(
                f"| {label} | {arm} | {a.get('first_verdict_global_measured_n')} | "
                f"{a.get('first_verdict_local_measured_n')} | "
                f"{a.get('first_verdict_both_measured_n')} | "
                f"{a.get('first_verdict_only_overall_measured_n')} | "
                f"{a.get('first_verdict_only_local_measured_n')} | "
                f"{a.get('first_verdict_neither_measured_n')} | "
                f"{a.get('first_verdict_definite_overall_without_global_n')} | "
                f"{a.get('first_verdict_definite_local_without_local_n')} | "
                f"{json.dumps(a.get('pre_first_formal_calls_distribution'), ensure_ascii=False)} | "
                f"{a.get('pre_first_formal_ge2_calls_n')} |\n")
    L.append("- 首次正式裁决前测量状态来自 `investigation_snapshots` 中首个 `formal_verdict` 节点，"
             "与最终裁决/LAST CHECK 后的补测区分；`无X测量却给明确标签`统计该首次裁决在对应维度未测量时仍输出"
             "非 Uncertain 的标签。A 无分离阶段快照，不适用。\n")
    L.append("\n#### 3.1b PIM 首调、主动复核、LAST CHECK 后复核（原16 / 剩余44 / 完整60）\n")
    L.append("| 层 | 组 | PIM首调样本 | 主动复核(非首调,首裁前)样本/调用 | LAST CHECK后复核样本 | PIM调用样本 |\n")
    L.append("|---|---|---:|---|---:|---:|\n")
    for stratum, label in (("old16", "原16"), ("rest44", "剩余44"), ("full60", "完整60")):
        for arm in ("A", "B", "C"):
            a = _arm_auto(summary, arm, stratum)
            def _p(x):
                return "—" if x is None else str(x)
            L.append(f"| {label} | {arm} | {a['pim_first_call_n']} | "
                     f"{_p(a.get('pim_proactive_review_non_first_samples_n'))}/"
                     f"{_p(a.get('pim_proactive_review_non_first_calls_total'))} | "
                     f"{_p(a.get('pim_post_lc_samples_n'))} | "
                     f"{a['pim_called_n']}/{a['n']} |\n")
    L.append("- 主动复核列=首裁前非首调 PIM 的样本数/调用次数（仅 B/C 相位记录；A 记为 — 不可比）；"
             "首调/主动复核/LAST CHECK 后复核按调用时机拆分，避免重复解释。\n")
    # order effect full60
    L.append("\n### 3.2 完整60实际调用顺序及判断效果\n")
    L.append("| 组 | 调用顺序 | n | 总体正确 | 局部正确 | both | edited Tampered | unedited FP | bbox/pixel IoU | PIM调用 |\n")
    L.append("|---|---|---:|---:|---:|---:|---:|---:|---|---:|\n")
    for arm in ("A", "B", "C"):
        oe = _arm_auto(summary, arm, "full60").get("order_effect") or {}
        for row in oe.get("orders") or []:
            L.append(f"| {arm} | `{row['order']}` | {row['n']} | "
                     f"{row['overall_correct']}/{row['n']} | "
                     f"{row['local_correct']}/{row['n']} | "
                     f"{row['both_correct']}/{row['n']} | "
                     f"{row['edited_tampered_detected']} | "
                     f"{row['unedited_local_fp']} | "
                     f"{fnum(row['iou_bbox_mean_edited'])}/"
                     f"{fnum(row['iou_pixel_mean_edited'])} | "
                     f"{row['pim_called_n']} |\n")
    for arm in ("A", "B", "C"):
        aa = _arm_auto(summary, arm, "full60")
        L.append(f"- 完整60 {arm} 无PROBE而总体弃权样本="
                 f"{aa.get('no_probe_overall_abstain_samples') or []}；"
                 f"无局部专家而局部弃权样本="
                 f"{aa.get('no_local_expert_local_abstain_samples') or []}。\n")
    L.append("\n- 原始44张分片运行进度与每批环境见 `run_meta.json` / `run_status.json` / "
             "`runs/batch1/run.log`、`runs/batch2/run.log`。\n\n")


def _section_adoption(L, summary, adoption_full):
    L.append("## 4. 局部专家证据采纳与融合\n")
    L.append("**口径（沿用 §14.151 候选级审计，统一应用于 A/B/C）：** 采用最终 `suspicious_regions` 与候选 bbox "
             "IoU≥0.5 或候选ID 的实际匹配，并排除最终文本明确以原图可见结构（水印/logo/文字/反射/自然边缘等）"
             "解释或排除的候选；不把控制器审计的 shared-evidence_id 回退当作实际采纳（对照列保留在候选表）。"
             "强 TruFor 候选、双专家同区候选、PIM 新/重定位候选、PIM 未确认降级、误引用、低 PROBE 冲突、"
             "非目标结构相关局部FP均按同一离线规则计算；历史记录缺失字段单列不可用样本数，不以0代替。\n\n")
    L.append("### 4.1 数据可用性与不可比较项\n")
    L.append(md_table(
        ["字段/能力", "A §14.141", "B §14.149", "C §14.152"],
        [
            ["candidate_adoption_audit 可用样本"] + [
                f"{summary['adoption_full60_metrics'][x]['adoption_audit_available_n']}/60"
                for x in "ABC"],
            ["PIM 已调用样本 / 有 pim_region_check"] + [
                f"{summary['adoption_full60_metrics'][x]['pim_called_n']}/"
                f"{summary['adoption_full60_metrics'][x]['pim_prc_available_pim_called_n']}"
                for x in "ABC"],
            ["abstention_reason/kind 字段可用样本"] + [
                str(summary['availability'][f'{x}_abstention_reason_fields'])
                for x in "ABC"],
            ["phase_turn_records/finish（自动调查）可用", "否（历史主版本无）",
             "是（60/60）", "是（60/60）"],
            ["统一五类文字-动作审计可用", "否（字段缺失，非0）", "是", "是"],
            ["首次正式裁决前两维/主动补测/LAST CHECK相位字段", "否（历史主版本无）",
             "是（60/60）", "是（60/60）"],
            ["正式裁决/复核单独 elapsed_s 字段", "否（未记录）", "否（未记录）",
             "否（未记录）"],
        ]) + "\n")
    L.append("- 说明：A/B/C 的 candidate_adoption_audit 与候选 `per_source_strength` 均可用；"
             "PIM `pim_region_check` 仅对实际调用 PIM 的样本可评估；缺失的字段在表格中以“—”/不可比表示，"
             "分母不把缺失当零。\n\n")

    L.append("### 4.2 候选级采纳与融合汇总（完整60，A/B/C）\n")
    L.append("| 指标 | A §14.141 | B §14.149 | C §14.152 |\n|---|---:|---:|---:|\n")
    aA, aB, aC = (summary["adoption_full60_metrics"][x] for x in "ABC")
    def line_metric(label, fn):
        L.append(f"| {label} | " + " | ".join(str(fn(a)) for a in (aA, aB, aC)) + " |\n")
    line_metric("强 TruFor 候选样本（编辑/未编辑/总）", lambda a: f"{a['strong_trufor_samples']['edited']}/"
                f"{a['strong_trufor_samples']['unedited']}/{a['strong_trufor_samples']['total']}")
    line_metric("强 TruFor 候选采纳样本（编辑/未编辑/总）", lambda a: f"{a['strong_trufor_adopted_samples']['edited']}/"
                f"{a['strong_trufor_adopted_samples']['unedited']}/{a['strong_trufor_adopted_samples']['total']}")
    def _strong_rates(a):
        s = a["strong_trufor_samples"]
        ad = a["strong_trufor_adopted_samples"]
        return (f"编辑 {ad['edited']}/{s['edited']}={pct1(rate_or_none(ad['edited'], s['edited']))}；"
                f"未编辑 {ad['unedited']}/{s['unedited']}={pct1(rate_or_none(ad['unedited'], s['unedited']))}；"
                f"总计 {ad['total']}/{s['total']}={pct1(rate_or_none(ad['total'], s['total']))}")
    line_metric("强 TruFor 候选样本采纳率（编辑/未编辑/总计）", _strong_rates)
    line_metric("强 TruFor 候选未采纳样本（编辑/未编辑/总）", lambda a: f"{a['strong_trufor_not_adopted_samples']['edited']}/"
                f"{a['strong_trufor_not_adopted_samples']['unedited']}/{a['strong_trufor_not_adopted_samples']['total']}")
    line_metric("强 TruFor 候选总数/采纳/未采纳/采纳率", lambda a: f"{a['strong_trufor_candidates_total']}/"
                f"{a['strong_trufor_candidates_adopted']}/{a['strong_trufor_candidates_not_adopted']}/"
                f"{pct1(a['strong_trufor_adopted_rate'])}")
    line_metric("强 TruFor 未采纳原因：具体同区反证", lambda a: a["strong_trufor_rejection_class_counts"].get(
        "concrete_same_region_counterevidence", 0))
    line_metric("强 TruFor 未采纳原因：仅自然/无可见痕迹", lambda a: a["strong_trufor_rejection_class_counts"].get(
        "natural_or_no_visible_trace_only", 0))
    line_metric("强 TruFor 未采纳原因：未讨论", lambda a: a["strong_trufor_rejection_class_counts"].get(
        "not_discussed", 0))
    line_metric("强 TruFor 未采纳原因：其他/讨论未清", lambda a: a["strong_trufor_rejection_class_counts"].get(
        "other_or_unclear", 0))
    line_metric("双专家有效同区候选/采纳/采纳率", lambda a: f"{a['dual_same_region_candidates']}/"
                f"{a['dual_same_region_adopted']}/{pct1(a['dual_same_region_adoption_rate'])}")
    line_metric("PIM 新/重定位事件/采纳/未采纳", lambda a: f"{a['pim_new_candidate_events']}/"
                f"{a['pim_new_candidate_adopted']}/{a['pim_new_candidate_not_adopted']}")
    line_metric("PIM 独立候选事件/采纳", lambda a: f"{a['pim_only_events']}/{a['pim_only_adopted']}="
                f"{pct1(rate_or_none(a['pim_only_adopted'], a['pim_only_events']))}")
    line_metric("PIM 重定位事件/采纳", lambda a: f"{a['pim_relocalized_events']}/{a['pim_relocalized_adopted']}="
                f"{pct1(rate_or_none(a['pim_relocalized_adopted'], a['pim_relocalized_events']))}")
    line_metric("PIM 定位改善事件/其中未采纳", lambda a: f"{a['pim_localization_improved']}/"
                f"{a['pim_localization_improved_not_adopted']}")
    line_metric("PIM 未确认导致强 TruFor 降级疑点样本", lambda a: a["pim_nonconfirmation_downgrade_suspects"])
    line_metric("图级分数/峰值/不同区域误引用疑点样本/句", lambda a: f"{a['misreference_suspect_samples']}/"
                f"{a['misreference_suspect_events']}")
    line_metric("误引用类别分布", lambda a: json.dumps(a["misreference_kind_counts"], ensure_ascii=False))
    line_metric("低 PROBE + 局部 Tampered 样本（含正确协调）", lambda a: a.get(
        "low_probe_with_local_tampered_samples", 0))
    line_metric("低 PROBE 与局部 Tampered 误判冲突样本（矛盾措辞/标签冲突/校验失败）",
                lambda a: a["low_probe_local_tampered_conflict_samples"])
    line_metric("低 PROBE 被表述为不支持整体 Fake 的样本（仅措辞筛选，非均算冲突）",
                lambda a: a.get("low_probe_blocks_overall_fake_wording_samples", 0))
    line_metric("文本正向引用非目标结构词的未编辑局部FP样本(自动筛选) / 未编辑局部FP总数",
                lambda a: f"{a['structure_related_local_fp_samples']}/"
                f"{a['local_fp_unedited_total']}")
    L.append("\n### 4.3 强 TruFor 未采纳与 PIM 定位改善/误引用/结构误报明细\n")
    details = adoption_full or {}
    for arm in ("A", "B", "C"):
        d = (details.get(arm) or {}).get("details") or {}
        rej = d.get("strong_trufor_rejections") or []
        L.append(f"\n#### {arm} 组强 TruFor 未采纳候选（{len(rej)}）\n")
        if not rej:
            L.append("- 无。\n")
        for x in rej:
            L.append(f"- `{x['sample_id']}` {x['candidate_id']} bbox={x.get('bbox')} "
                     f"响应={fnum(x.get('trufor_response'),3)} 可靠性="
                     f"{fnum(x.get('trufor_reliability'),3)} PIM="
                     f"{fnum(x.get('pim_response'),3)} → `{x.get('final_local')}`，"
                     f"分类=`{x.get('rejection_class')}`，可见结构排除="
                     f"{x.get('excluded_by_visible_structure')}；片段："
                     f"{_cell(' || '.join(x.get('discussion_segments') or []), 420)}\n")
        imp = [e for e in (d.get("pim_new_or_relocalized_candidates") or [])
               if e.get("localization_improved_vs_trufor")]
        L.append(f"\n#### {arm} 组 PIM 定位改善事件（{len(imp)}）\n")
        if not imp:
            L.append("- 无。\n")
        for e in imp:
            L.append(f"- `{e['sample_id']}` {e['candidate_id']}：PIM bbox "
                     f"{e.get('pim_bbox_normalized_1000')} vs TruFor "
                     f"{e.get('trufor_bbox_normalized_1000')}，PIM响应="
                     f"{fnum(e.get('pim_response'),3)}，GT mask pixel IoU "
                     f"PIM={fnum(e.get('pim_bbox_gt_mask_iou'),3)}/TruFor="
                     f"{fnum(e.get('trufor_bbox_gt_mask_iou'),3)}，采纳="
                     f"{e.get('adopted_as_tampered')}，最终="
                     f"{e.get('final_local_manipulation')}。\n")
        mis = d.get("misreference_suspects") or []
        L.append(f"\n#### {arm} 组图级/峰值/不同区域误引用疑点（{len(mis)}）\n")
        if not mis:
            L.append("- 无。\n")
        for x in mis:
            for s in x.get("suspects") or []:
                L.append(f"- `{x['sample_id']}` `{s.get('kind')}`：{_cell(s.get('sentence'), 420)}\n")
        lps = d.get("low_probe_details") or []
        L.append(f"\n#### {arm} 组低 PROBE 与局部 Tampered 案例（含冲突与正确协调）（{len(lps)}）\n")
        if not lps:
            L.append("- 无。\n")
        for x in lps:
            csents = x.get("conflict_wording_sentences") or []
            bsents = x.get("low_probe_blocks_overall_fake_sentences") or []
            flags = []
            if x.get("low_probe_conflict_wording"):
                flags.append("判定=冲突")
            if x.get("low_probe_local_tampered_label_conflict"):
                flags.append("标签冲突")
            if x.get("low_probe_local_tampered_conflict_error"):
                flags.append("冲突/校验错")
            if x.get("low_probe_blocks_overall_fake_wording"):
                flags.append("含“PROBE不支持整体Fake”措辞")
            if not flags:
                flags.append("低PROBE+局部Tampered但未误判冲突/正确协调")
            L.append(f"- `{x['sample_id']}` PROBE={fnum(x.get('probe_score'),4)} "
                     f"最终 {x.get('final_verdict')}/{x.get('final_local')} "
                     f"[{'；'.join(flags)}]")
            if csents:
                L.append(f"；矛盾句={_cell(' || '.join(csents), 360)}")
            if bsents:
                L.append(f"；阻止措辞={_cell(' || '.join(bsents), 360)}")
            L.append("\n")
        sfp = d.get("structure_related_local_fp") or []
        pos_sfp = [x for x in sfp if x.get("structure_positive_claim")]
        L.append(f"\n#### {arm} 组文本正向引用非目标结构词的未编辑局部FP（自动筛选，{len(pos_sfp)}/{len(sfp)}）\n")
        if not pos_sfp:
            L.append("- 无（该组未编辑局部FP中无正向结构词引用）。\n")
        for x in pos_sfp:
            L.append(f"- `{x['sample_id']}` 结构词={x.get('structure_terms')}，"
                     f"最终={x.get('final_local')}；正向句="
                     f"{_cell(' || '.join(x.get('positive_structure_claims') or []), 420)}\n")
        L.append("\n#### " + arm + " 组未编辑局部FP结构相关人工复核\n")
        manual = MANUAL_STRUCTURE_FP_REVIEW.get(arm) or {}
        if not manual:
            L.append("- 无。\n")
        else:
            for sid, (cat, quote) in manual.items():
                L.append(f"- `{sid}` → `{cat}`；依据：{_cell(quote, 260)}\n")
        pn = d.get("pim_nonconfirmation_downgrade_details") or []
        L.append(f"\n#### {arm} 组 PIM 未确认导致强 TruFor 降级疑点（{len(pn)}）\n")
        if not pn:
            L.append("- 无。\n")
        for x in pn[:10]:
            req = x.get("pim_requested_region") or {}
            prior = x.get("pim_prior_candidate_region") or {}
            L.append(f"- `{x.get('sample_id')}` 候选 {x.get('candidate_id')}："
                     f"PIM 请求/先验候选 mean="
                     f"{fnum(req.get('mean_response') or prior.get('mean_response'),4)}，"
                     f"最终 `{x.get('final_verdict')}/{x.get('final_local')}`；"
                     f"否词={_cell(' || '.join(x.get('pim_negative_mentions') or []), 260)}\n")
    L.append("\n### 4.4 未编辑局部FP人工复核汇总（非目标结构/自然结构相关）\n")
    L.append("| 组 | 未编辑局部FP总数 | 水印区域误报 | 自然阴影/反射/边缘/纹理等误报 | 其他专家响应/同区响应误报 | 结构相关合计 |\n")
    L.append("|---|---:|---:|---:|---:|---:|\n")
    for arm in ("A", "B", "C"):
        manual = MANUAL_STRUCTURE_FP_REVIEW.get(arm) or {}
        cats = Counter(v[0] for v in manual.values())
        wm = cats.get("水印区域", 0)
        nat = cats.get("自然结构", 0)
        oth = cats.get("其他", 0)
        total = aA if False else summary["adoption_full60_metrics"][arm]["local_fp_unedited_total"]
        L.append(f"| {arm} | {total} | {wm} | {nat} | {oth} | {wm + nat} |\n")
    L.append("- 人工复核口径：对每张未编辑但判局部 Tampered 的样本检查其最终 suspicious_regions 区域与文本理由，"
             "按“水印区域 / 反射、阴影、自然边缘、纹理等自然结构 / 其他专家响应或同区支持”分类；"
             "分类为分析者离线复核，不修改任何运行时标签。自动文本筛选（`structure_positive_claim`）只统计正向把非目标"
             "结构词作为编辑证据的句子，因措辞差异（如否认水印但仍在真实水印区域判 Tampered、称自然纹理/阴影异常）"
             "可与人工复核不同；两者并列供审阅。\n")
    L.append("\n- 说明：缺失/不可评估字段按 §4.1 的可用性计数为准；"
             "低 PROBE 冲突严格定义为：原文明确把低 PROBE 与局部 Tampered 判为矛盾/冲突，或最终出现"
             "低 PROBE+局部Tampered 但总体非 Fake / 裁决校验失败；一般性的“PROBE 低分不支持整体 Fake”"
             "表述单独列为措辞筛选，不直接计为误判冲突。"
             "结构相关局部FP自动计数为文本正向引用筛选，人工复核表另列。\n\n")


def _section_cost(L, summary, data):
    L.append("## 5. 稳定性、成本与统一审计\n")
    L.append("**耗时口径：** 记录中的 `investigation_elapsed_s` 为整个 synthesis 前阶段"
             "（调查 + 正式裁决 + 复核合并），`synthesis_elapsed_s` 为独立 synthesis，"
             "`end_to_end_elapsed_s`/`total_elapsed_s` 为完整端到端；历史 trace 格式没有"
             "单独的 formal_verdict_elapsed_s/review_elapsed_s 字段（不可拆分，不视为0）。\n\n")
    L.append("### 5.1 成本与稳定性（原16 / 剩余44 / 完整60）\n")
    headers = ["层", "组", "专家调用(total/mean)", "模型轮次(mean/median/P95)",
               "调查*均值/中位/P95(s)", "正式裁决+复核单独耗时", "synthesis均值/中位/P95(s)",
               "端到端均值/中位/P95(s)", "输入/输出token", "峰值显存GB",
               "格式重试", "截断", "重复跳过", "会话预算耗尽", "校验失败(总数/预算原因/其他)",
               "标签冲突", "synthesis完成"]
    rows = []
    for stratum, label in (("old16", "原16"), ("rest44", "剩余44"), ("full60", "完整60")):
        for arm in ("A", "B", "C"):
            c = _arm_cost(summary, arm, stratum)
            rows.append([
                label, arm,
                f"{c['expert_calls_total']}/{fnum(c['expert_calls_mean'],3)}",
                f"{fnum(c['model_turns_mean'],3)}/{fnum(c['model_turns_median'])}/"
                f"{fnum(c['model_turns_p95'])}",
                f"{fnum(c.get('investigation_elapsed_s_mean'))}/"
                f"{fnum(c.get('investigation_elapsed_s_median'))}/"
                f"{fnum(c.get('investigation_elapsed_s_p95'))}",
                f"N/A(avail 正式={c.get('formal_verdict_elapsed_available_n')},"
                f"复核={c.get('review_elapsed_available_n')})",
                f"{fnum(c.get('synthesis_elapsed_s_mean'))}/"
                f"{fnum(c.get('synthesis_elapsed_s_median'))}/"
                f"{fnum(c.get('synthesis_elapsed_s_p95'))}",
                f"{fnum(c.get('end_to_end_elapsed_s_mean'))}/"
                f"{fnum(c.get('end_to_end_elapsed_s_median'))}/"
                f"{fnum(c.get('end_to_end_elapsed_s_p95'))}",
                f"{c['input_tokens_total']:,}/{c['generated_tokens_total']:,}",
                fnum(c.get('peak_vram_gb_max'),2),
                c['format_retries_total'], c['truncated_calls_total'],
                f"{c.get('duplicate_skipped_call_requests_total')}(avail"
                f"{c.get('duplicate_field_available_n')})",
                c['session_budget_exhausted_n'],
                f"{c['verdict_validation_failed_n']}/"
                f"{c['verdict_validation_failed_budget_reason_n']}/"
                f"{c['verdict_validation_failed_other_n']}",
                c['final_label_conflict_n'],
                f"{c['synthesis_completed_n']}/{c['n']}",
            ])
    L.append(md_table(headers, rows) + "\n")
    L.append("- 会话级预算耗尽（halting_reason/counters budget_exhausted）与“末轮正式裁决校验因预算原因失败”"
             "分开列：后者来自 `verdict_validation.checks` 最后 failed reason 含 budget；"
             "另有 forced_conclusion 样本数："
             + "；".join(f"{arm}={_arm_cost(summary, arm, 'full60')['forced_conclusion_n']}"
                         for arm in "ABC") + "。\n")
    for arm in ("A", "B", "C"):
        c = _arm_cost(summary, arm, "full60")
        if c.get("verdict_validation_failed_samples"):
            L.append(f"- {arm} 校验失败样本：{c['verdict_validation_failed_samples']}；"
                     f"其中预算原因：{c.get('verdict_validation_failed_budget_reason_samples')}；"
                     f"其他：{c.get('verdict_validation_failed_other_samples')}。\n")
    L.append("\n### 5.2 统一新口径文字-动作矛盾审计（§14.151 五类）\n")
    L.append("五类：①negated_called_tool 明确无需调用却调用；②continue_needed_but_finished "
             "调查未完成/需继续/需补测却 finish；③sufficient_but_called_without_new_need；"
             "④planning_tool_mismatch；⑤measured_tool_reported_uncalled。A §14.141 main 无 "
             "phase_turn_records/finish_investigation，历史格式不支持统一五类口径（记为不可比较，非0）；"
             "B/C 按 §14.151 修复后统一离线规则统计。本轮分析修正了一处否定上下文误报"
             "（“无具体未解决疑点需要进一步调查”曾被前文“但”触发），C 完整60 ②由20修正为19"
             "（C old16 5、B old16/rest44/full60 7/3/10不变）；其余 C 19 条均为文本称局部未测量/"
             "仍需确认却输出 finish（18 个样本，其中 Midjourney 303 两次），属文字-动作矛盾记录，"
             "不等同最终标签错误，后续可能经 LAST CHECK 返回调查。C 19 条事件明细见 "
             "`unified_text_action_audit.json`。\n\n")
    L.append("| 层 | 组 | ① | ② | ③ | ④ planning | ⑤ | 严格合计(①②③⑤) | 总事件 | 可用 |\n")
    L.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---|\n")
    for stratum, label in (("old16", "原16"), ("rest44", "剩余44"), ("full60", "完整60")):
        for arm in ("A", "B", "C"):
            au = summary["unified_text_action_audit"][arm][stratum]
            if not au.get("available"):
                L.append(f"| {label} | {arm} | — | — | — | — | — | — | — | 不可比(缺字段) |\n")
                continue
            co = au["counts"]
            L.append(f"| {label} | {arm} | {co.get('negated_called_tool',0)} | "
                     f"{co.get('continue_needed_but_finished',0)} | "
                     f"{co.get('sufficient_but_called_without_new_need',0)} | "
                     f"{co.get('planning_tool_mismatch',0)} | "
                     f"{co.get('measured_tool_reported_uncalled',0)} | "
                     f"{au['strict_total']} | {au['total_events']} | "
                     f"{au.get('available_records_n')}/{au.get('n')} |\n")
    for arm in ("B", "C"):
        full = summary["unified_text_action_audit"][arm]["full60"]
        if not full.get("available"):
            continue
        L.append(f"\n### {arm} 组统一审计事件明细（完整60）\n")
        ev_rows = summary["unified_text_action_audit"][arm]["full60"]
        # rows are not in summary (only compact); refer to unified json file
        L.append(f"- 五类计数={json.dumps(full['counts'], ensure_ascii=False)}；"
                 f"按类别样本={json.dumps(full.get('samples_by_category'), ensure_ascii=False)}；"
                 "逐事件明细见 `analysis/unified_text_action_audit.json`。\n")
    L.append("\n")


def _section_per_image(L, summary, per_image, cases, data):
    L.append("## 6. 逐图对照、A→C/B→C 转化\n")
    L.append("完整三组逐图 CSV（含每张实际调用顺序、标签、候选采纳摘要、IoU、弃权原因、耗时）见 "
             "`analysis/per_image_60_three_arm.csv`；JSON 见 `per_image_60_three_arm.json`；"
             "逐候选采纳见 `analysis/candidate_adoption_table.csv/json`。\n\n")
    L.append("### 6.1 A→C / B→C 改对、改错、弃权转化与保持（原16 / 剩余44 / 完整60）\n")
    for pair in ("A_to_C", "B_to_C"):
        L.append(f"\n#### {pair}（A=§14.141 main / B=§14.149；C=§14.152）\n")
        L.append("| 层 | 维度 | 改对(错→对) | 改对(弃→对) | 改错(对→错) | 坚持正确 | 对→弃权 | 错→弃权 | 弃→错 | 保持弃权 | 保持错误 | 标签变化 |\n")
        L.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|\n")
        for stratum, label in (("old16", "原16"), ("rest44", "剩余44"), ("full60", "完整60")):
            t = summary["transitions"][pair][stratum]
            for dim, dlabel in (("overall", "总体"), ("local", "局部")):
                tr = t[dim]
                L.append(f"| {label} | {dlabel} | {tr['corrected_wrong_to_correct_n']} | "
                         f"{tr['corrected_abstain_to_correct_n']} | "
                         f"{tr['worsened_correct_to_wrong_n']} | "
                         f"{tr['unchanged_correct_n']} | "
                         f"{tr['worsened_correct_to_abstain_n']} | "
                         f"{tr['wrong_to_abstain_n']} | {tr['abstain_to_wrong_n']} | "
                         f"{tr['unchanged_abstain_n']} | {tr['unchanged_wrong_n']} | "
                         f"{tr['label_changed_n']} |\n")
            bt = t["both"]
            L.append(f"| {label} | both | 改善(False→True) {bt['improved_false_to_true_n']} | "
                     f"保持正确 {bt['unchanged_true_n']} | 退化(True→False) "
                     f"{bt['regressed_true_to_false_n']} | 保持非both "
                     f"{bt['unchanged_false_n']} | — | — | — | — | — | — |\n")
        # paired test
        pt = summary["paired_tests"][pair]["full60"]
        L.append(f"\n- 完整60配对 McNemar（{pair}）：overall b/c={pt['overall_correct']['b_main_only']}/"
                 f"{pt['overall_correct']['c_dual_only']} p={pt['overall_correct']['p']}；"
                 f"local {pt['local_correct']['b_main_only']}/{pt['local_correct']['c_dual_only']} "
                 f"p={pt['local_correct']['p']}；both "
                 f"{pt['both_correct']['b_main_only']}/{pt['both_correct']['c_dual_only']} "
                 f"p={pt['both_correct']['p']}。\n")
    L.append("\n### 6.2 六问回答与建议\n")
    # Computed summary values for answers
    M = summary["metrics"]
    dA, dB, dC = (M[a]["full60"]["detection"] for a in "ABC")
    aA, aB, aC = (M[a]["full60"]["autonomy"] for a in "ABC")
    cA, cB, cC = (M[a]["full60"]["stability_cost"] for a in "ABC")
    adA = summary["adoption_full60_metrics"]["A"]
    adB = summary["adoption_full60_metrics"]["B"]
    adC = summary["adoption_full60_metrics"]["C"]
    o16C = M["C"]["old16"]["autonomy"]
    r44C = M["C"]["rest44"]["autonomy"]
    o16B = M["B"]["old16"]["autonomy"]
    r44B = M["B"]["rest44"]["autonomy"]
    L.append(
        "1. **§14.151 在16张的局部首调收益能否在剩余44保持？** "
        f"原16 §14.148 明确局部疑点4张中局部专家首调：A "
        f"{M['A']['old16']['autonomy']['clear_local_suspicion_local_first_n']}/"
        f"{M['A']['old16']['autonomy']['clear_local_suspicion_rated_n']}、B "
        f"{o16B['clear_local_suspicion_local_first_n']}/{o16B['clear_local_suspicion_rated_n']}、"
        f"C {o16C['clear_local_suspicion_local_first_n']}/"
        f"{o16C['clear_local_suspicion_rated_n']}；首轮代理（Suspected Anomalies 具体异常）"
        f"局部首调率：原16 C {o16C['first_specific_local_suspicion_local_first_n']}/"
        f"{o16C['first_specific_local_suspicion_n']}（{pct1(o16C['first_specific_local_suspicion_local_first_rate'])}）"
        f"，剩余44 C {r44C['first_specific_local_suspicion_local_first_n']}/"
        f"{r44C['first_specific_local_suspicion_n']}（{pct1(r44C['first_specific_local_suspicion_local_first_rate'])}）"
        f" vs 剩余44 B {r44B['first_specific_local_suspicion_local_first_n']}/"
        f"{r44B['first_specific_local_suspicion_n']}（{pct1(r44B['first_specific_local_suspicion_local_first_rate'])}）；"
        f"首调整体分布 C 原16 {o16C['first_tool_distribution']} vs 剩余44 "
        f"{r44C['first_tool_distribution']}。"
        "结论：局部首调倾向在剩余44明显保持（C 代理 8/13=61.5% vs B 0/13），"
        "完整60代理局部首调 C 17/22=77.3% vs B 1/21；但剩余44低于原16的 9/9，"
        "并非全覆盖；代理分类非人工评分，不能等同于 §14.148 人工标签。\n")
    L.append(
        "2. **是否减少机械三专家调用并保留必要复核？** "
        f"完整60三专家率 A {pct1(aA['triple_expert_rate'])}、B {pct1(aB['triple_expert_rate'])}、"
        f"C {pct1(aC['triple_expert_rate'])}；单/双/三专家 C {aC['single_expert_n']}/"
        f"{aC['double_expert_n']}/{aC['triple_expert_n']}（B {aB['single_expert_n']}/"
        f"{aB['double_expert_n']}/{aB['triple_expert_n']}，A {aA['single_expert_n']}/"
        f"{aA['double_expert_n']}/{aA['triple_expert_n']}）；PIM 调用率 C {pct1(aC['pim_call_rate'])}"
        f" vs B {pct1(aB['pim_call_rate'])} vs A {pct1(aA['pim_call_rate'])}。"
        f"B/C 相位指标：主动补测 C {aC.get('active_retests_total')} 次/{aC.get('active_retest_samples_n')} 样本"
        f"（B {aB.get('active_retests_total')}/{aB.get('active_retest_samples_n')}），"
        f"LAST CHECK 后补测 C {aC.get('post_last_check_retests_total')} 次/"
        f"{aC.get('post_last_check_retest_samples_n')}（B {aB.get('post_last_check_retests_total')}/"
        f"{aB.get('post_last_check_retest_samples_n')}），LAST CHECK 返回 C "
        f"{aC.get('last_check_returns_total')} 次/{aC.get('last_check_returns_samples_n')} 样本"
        f"（B {aB.get('last_check_returns_total')}/{aB.get('last_check_returns_samples_n')}）；"
        "结论：C 相比 B 显著减少机械三专家（90.0%→61.7%）与 PIM 调用率（90.0%→76.7%），"
        "但仍高于 A 的三专家率（11.7%）；C 的主动补测更少（33 次 vs B 71 次），"
        "LAST CHECK 返回与后补测更多（50 次/39 样本 vs B 26/23；后补测 61 次/37 样本 vs B 43/23），"
        "且统一审计 continue_needed_but_finished C 19 vs B 4（C strict 合计 19 vs B 10，见 §5.2），"
        "首次正式裁决前局部已测 C 26/60 vs B 41/60、无局部测量却给明确局部标签 C 24 vs B 5（整体未测却给明确"
        "总体 C 9 vs B 0），说明保留复核的同时首裁前局部测量不足/提前 finish 导致返工更重。"
        "完整60的按顺序效果与三组分布见 §3/§6.3。\n")
    L.append(
        "3. **强局部证据/双专家同区证据的采纳改善是否真正提升局部检出及定位？** "
        f"强 TruFor 候选采纳率 A {pct1(adA['strong_trufor_adopted_rate'])}、"
        f"B {pct1(adB['strong_trufor_adopted_rate'])}、C {pct1(adC['strong_trufor_adopted_rate'])}；"
        f"强候选仅因自然/无可见痕迹被否决 A/B/C={adA['strong_trufor_rejection_class_counts'].get('natural_or_no_visible_trace_only',0)}/"
        f"{adB['strong_trufor_rejection_class_counts'].get('natural_or_no_visible_trace_only',0)}/"
        f"{adC['strong_trufor_rejection_class_counts'].get('natural_or_no_visible_trace_only',0)}；"
        f"双专家同区采纳 A/B/C={adA['dual_same_region_adopted']}/{adA['dual_same_region_candidates']}、"
        f"{adB['dual_same_region_adopted']}/{adB['dual_same_region_candidates']}、"
        f"{adC['dual_same_region_adopted']}/{adC['dual_same_region_candidates']}。"
        f"编辑图局部 Tampered 检出 A/B/C={dA['edited_tampered_detected']}/"
        f"{dB['edited_tampered_detected']}/{dC['edited_tampered_detected']}（/18），"
        f"local accuracy {fnum(dA['local_accuracy'])}/{fnum(dB['local_accuracy'])}/"
        f"{fnum(dC['local_accuracy'])}，bbox/pixel IoU C "
        f"{fnum(dC['iou_bbox_mean_edited'])}/{fnum(dC['iou_pixel_mean_edited'])} vs B "
        f"{fnum(dB['iou_bbox_mean_edited'])}/{fnum(dB['iou_pixel_mean_edited'])} vs A "
        f"{fnum(dA['iou_bbox_mean_edited'])}/{fnum(dA['iou_pixel_mean_edited'])}；"
        f"pixel 命中率 C {pct1(dC['localization_hit_pixel_ge_0.1_rate'])} vs B "
        f"{pct1(dB['localization_hit_pixel_ge_0.1_rate'])} vs A "
        f"{pct1(dA['localization_hit_pixel_ge_0.1_rate'])}；"
        f"局部Tampered且定位正确 C {dC['local_tampered_and_localization_hit_pixel_ge_0.1_n']} vs B "
        f"{dB['local_tampered_and_localization_hit_pixel_ge_0.1_n']} vs A "
        f"{dA['local_tampered_and_localization_hit_pixel_ge_0.1_n']}。"
        f"PIM 定位改善未采纳 C {adC['pim_localization_improved_not_adopted']}；"
        "结论：C 的强 TruFor 与双专家同区采纳率高于 B/A，局部 IoU 与定位略优于 A/B，"
        "但编辑图局部 Tampered 检出 C 12/18 仅与 A 持平、高于 B 11/18，"
        "局部总体正确 C 38/60 仍低于 A 42/60（高于 B 33/60），未编辑局部FP C 8/42 高于 A 3/42、B 6/42；"
        "采纳改善只在局部指标上部分兑现，未转化为相对 A 的净提升。"
        "典型采纳/拒绝案例见 §4.3/§4.4 与 `cases.json`。\n")
    L.append(
        "4. **未编辑图大量弃权是16张困难特性还是完整60普遍问题？** "
        f"未编辑局部弃权：原16 C {M['C']['old16']['detection']['unedited_abstain']}/"
        f"{M['C']['old16']['detection']['unedited_n']}、剩余44 C "
        f"{M['C']['rest44']['detection']['unedited_abstain']}/"
        f"{M['C']['rest44']['detection']['unedited_n']}、完整60 C "
        f"{dC['unedited_abstain']}/{dC['unedited_n']}（B {dB['unedited_abstain']}/{dB['unedited_n']}，"
        f"A {dA['unedited_abstain']}/{dA['unedited_n']}）；未编辑局部FP：C "
        f"{dC['unedited_local_fp']}/{dC['unedited_n']}、B {dB['unedited_local_fp']}/{dB['unedited_n']}、"
        f"A {dA['unedited_local_fp']}/{dA['unedited_n']}；未编辑正确 Not tampered：C "
        f"{dC['unedited_not_tampered_correct']}/{dC['unedited_n']}、B "
        f"{dB['unedited_not_tampered_correct']}/{dB['unedited_n']}、A "
        f"{dA['unedited_not_tampered_correct']}/{dA['unedited_n']}。"
        "结论：原16 C 未编辑局部弃权 5/8=62.5%，剩余44仅 3/34=8.8%，完整60 8/42=19.0%，"
        "说明“未编辑大量弃权”主要是原16困难特性，并非剩余44/完整60普遍问题；"
        "剩余44的主要问题转为未编辑局部FP 6/34=17.6%（完整60 C 8/42=19.0%，高于 A 3/42=7.1%、B 6/42=14.3%），"
        "即 C 在剩余44减少弃权的同时增加了误报。\n")
    L.append(
        "5. **相比正式 main 和 §14.149，哪些能力改善、哪些退化，代价来自哪里？** "
        f"完整60 C vs A：总体正确 {dA['overall_correct']}→{dC['overall_correct']}，"
        f"总体BA {fnum(dA['overall_balanced_accuracy'])}→{fnum(dC['overall_balanced_accuracy'])}，"
        f"真图FP {dA['real_fp']}→{dC['real_fp']}，局部正确 {dA['local_correct']}→{dC['local_correct']}，"
        f"both {dA['both_correct']}→{dC['both_correct']}，bbox/pixel IoU "
        f"{fnum(dA['iou_bbox_mean_edited'])}/{fnum(dA['iou_pixel_mean_edited'])}→"
        f"{fnum(dC['iou_bbox_mean_edited'])}/{fnum(dC['iou_pixel_mean_edited'])}；"
        f"C vs B：总体正确 {dB['overall_correct']}→{dC['overall_correct']}，"
        f"局部正确 {dB['local_correct']}→{dC['local_correct']}，both "
        f"{dB['both_correct']}→{dC['both_correct']}，局部FP "
        f"{dB['unedited_local_fp']}→{dC['unedited_local_fp']}。"
        f"成本：专家调用均值 A/B/C={fnum(cA['expert_calls_mean'],3)}/"
        f"{fnum(cB['expert_calls_mean'],3)}/{fnum(cC['expert_calls_mean'],3)}，"
        f"端到端均值 {fnum(cA.get('end_to_end_elapsed_s_mean'))}/"
        f"{fnum(cB.get('end_to_end_elapsed_s_mean'))}/{fnum(cC.get('end_to_end_elapsed_s_mean'))}s，"
        f"输入token {cA['input_tokens_total']:,}/{cB['input_tokens_total']:,}/"
        f"{cC['input_tokens_total']:,}，校验失败 {cA['verdict_validation_failed_n']}/"
        f"{cB['verdict_validation_failed_n']}/{cC['verdict_validation_failed_n']}，"
        f"synthesis完成 {cA['synthesis_completed_n']}/{cB['synthesis_completed_n']}/"
        f"{cC['synthesis_completed_n']}。"
        f"统一审计 strict 合计 A 不可比/B {summary['unified_text_action_audit']['B']['full60']['strict_total']}/"
        f"C {summary['unified_text_action_audit']['C']['full60']['strict_total']}；"
        "C 校验失败 1（预算原因）vs B 3/A 0；"
        "C 真实图FP 3 vs A 2/B 3，未编辑局部FP 8 vs A 3/B 6。"
        "代价：C 专家调用均值 2.567 低于 B 2.9、高于 A 2.05；模型轮次均值 7.033 高于 A 4.867 与 B 6.833；"
        "端到端均值 C 178.6s 低于 B 209.2s、高于 A 117.0s；输入 token 9.02M 高于 A 4.87M/B 8.62M；"
        "峰值显存 32.18GB 略高于 B 31.86GB/A 29.72GB。"
        "改善/退化具体样本清单见 §6.1 与 §6.4；代价主要来自更长系统提示/上下文、更多模型轮次、"
        "LAST CHECK 返工与校验失败重试（以数值为准）。\n")
    L.append(
        "6. **当前版本是否适合作为后续 SFT 候选 Base？如何调整（工程/提示/SFT 优先级）？** "
        "**结论：当前版本不宜直接作为后续 SFT 的唯一候选 Base，建议先做工程修复与提示优化，再评估 SFT。** "
        f"完整60 C 总体正确 {dC['overall_correct']}/60（{pct1(dC['overall_accuracy'])}）低于 A "
        f"{dA['overall_correct']}/60（{pct1(dA['overall_accuracy'])}）、高于 B {dB['overall_correct']}/60"
        f"（{pct1(dB['overall_accuracy'])}）；总体BA {fnum(dC['overall_balanced_accuracy'])} 低于 A "
        f"{fnum(dA['overall_balanced_accuracy'])}、高于 B {fnum(dB['overall_balanced_accuracy'])}；"
        f"局部正确 {dC['local_correct']}/60 低于 A {dA['local_correct']}/60、高于 B {dB['local_correct']}/60；"
        f"both {dC['both_correct']}/60 低于 A {dA['both_correct']}/60、高于 B {dB['both_correct']}/60；"
        f"未编辑局部FP {dC['unedited_local_fp']}/42 高于 A {dA['unedited_local_fp']}/42、B "
        f"{dB['unedited_local_fp']}/42；但 bbox/pixel IoU {fnum(dC['iou_bbox_mean_edited'])}/"
        f"{fnum(dC['iou_pixel_mean_edited'])} 优于 A/B，强 TruFor 采纳率 "
        f"{pct1(adC['strong_trufor_adopted_rate'])} 高于 A {pct1(adA['strong_trufor_adopted_rate'])}/B "
        f"{pct1(adB['strong_trufor_adopted_rate'])}，双专家同区采纳 "
        f"{adC['dual_same_region_adopted']}/{adC['dual_same_region_candidates']} 高于 B/A。"
        f"主要阻塞项：①工程修复优先——阶段耗时（正式裁决/复核）未单独记录、校验失败预算根因与 synthesis "
        f"skip一致性、LAST CHECK/统一审计断言及可复现性日志；②提示词优化次之——水印/非目标结构实际匹配"
        f"（含否认水印仍在真实水印区域判 Tampered 的 C eb081/eb026 original）、自然阴影/边缘误报（C 9e37）、"
        f"低 PROBE 不得阻止局部 Tampered→Fake（C columbia sub13 edited 校验失败）、"
        f"“局部未测量却 finish”停止策略（审计 C {summary['unified_text_action_audit']['C']['full60']['strict_total']} vs B {summary['unified_text_action_audit']['B']['full60']['strict_total']}；首次裁决前局部已测 C "
        f"{aC.get('first_verdict_local_measured_n')}/60 vs B {aB.get('first_verdict_local_measured_n')}/60；"
        f"局部未测却给明确局部标签 C {aC.get('first_verdict_definite_local_without_local_n')} vs B "
        f"{aB.get('first_verdict_definite_local_without_local_n')}）、"
        f"减少 LAST CHECK 返工及 PIM 峰值/图级分数误引用（C 3 句）；③SFT 最后——待工程与提示稳定后，"
        f"以 A/main 或修正后的 C 为候选基线，针对提示难以覆盖的局部证据融合、校准、弃权/误报边界与停止决策"
        f"收集高质量轨迹，并保留独立评测集；本轮不开展 SFT。"
        f"具体数据见 §7 与报告数值，须经人工审核完整60结果后再决定下一步。\n\n")


def _section_cases(L, cases, data):
    L.append("## 7. 重点/变化案例原始分析与摘录\n")
    L.append("以下列出原16代表样本与本轮变化/采纳/融合/误报/审计重点样本；完整原始模型输出见 "
             "`analysis/cases.json` 和 `runs/batch*/traces/`。\n")
    for case in cases:
        L.append(f"\n### `{case['sample_id']}`\n")
        L.append(f"- 数据集={case.get('dataset')}，真值={case.get('label')}/{case.get('local_truth')}；"
                 f"原因：{case.get('reason')}\n")
        for arm in ("A", "B", "C"):
            a = case["arms"][arm]
            ad = a.get("adoption") or {}
            L.append(
                f"- **{arm}**：`{a.get('verdict')}/{a.get('local_manipulation')}`"
                f"（总✓={a.get('overall_correct')}，局✓={a.get('local_correct')}，"
                f"both✓={a.get('both_correct')}）；调用 `{'→'.join(a.get('executed_order') or []) or '—'}`；"
                f"专家/轮次 {a.get('expert_calls')}/{a.get('model_turns')}；"
                f"IoU bbox/pixel {fnum(a.get('iou_bbox'))}/{fnum(a.get('iou_pixel'))}；"
                f"采纳：强TruFor {ad.get('strong_trufor_adopted_count')}/"
                f"{ad.get('strong_trufor_not_adopted_count')}，否决={ad.get('strong_trufor_rejection_classes')}，"
                f"双专家同区 {ad.get('dual_same_region_adopted_count')}/"
                f"{ad.get('dual_same_region_count')}，PIM新事件 {ad.get('pim_new_candidate_events')}"
                f"(采纳{ad.get('pim_new_candidate_adopted')},定位改善{ad.get('pim_localization_improved')})。\n")
            if arm == "C":
                L.append(f"  - C 最终文本摘录：{_cell(_trunc(a.get('final_clean_text') or '', 900), 900)}\n")
        L.append(f"- 原始 trace：A `{case['arms']['A'].get('trace_path')}`；"
                 f"B `{case['arms']['B'].get('trace_path')}`；"
                 f"C `{case['arms']['C'].get('trace_path')}`\n")


def _section_per_image_table(L, per_image):
    L.append("### 6.3 完整60逐图三组对照（关键字段；完整字段见 CSV/JSON）\n")
    L.append("**6.3a 标签、实际调用路径与候选采纳摘要（A/B/C）**\n")
    L.append("| 样本 | 数据集/组 | 真值 | A 标签/路径/采纳 | B 标签/路径/采纳 | C 标签/路径/采纳 |\n")
    L.append("|---|---|---|---|---|---|\n")
    for x in per_image:
        def _lab(arm):
            ad = (f"强{x[f'{arm}_strong_trufor_adopted_count']}/"
                  f"{x[f'{arm}_strong_trufor_not_adopted_count']},"
                  f"双{x[f'{arm}_dual_same_region_adopted_count']}/"
                  f"{x[f'{arm}_dual_same_region_count']},"
                  f"PIM{x[f'{arm}_pim_new_candidate_adopted']}/"
                  f"{x[f'{arm}_pim_new_candidate_events']}")
            return (f"{x[f'{arm}_verdict']}/{x[f'{arm}_local']} "
                    f"[{'→'.join(x[f'{arm}_executed_order']) or '—'}] "
                    f"采纳:{ad}")
        L.append(f"| `{x['sample_id']}` | {x['dataset']}/{x['new_group']} | "
                 f"{x['label']}/{x['local_truth']} | {_lab('A')} | {_lab('B')} | "
                 f"{_lab('C')} |\n")
    L.append("\n**6.3b 定位 IoU、弃权原因与端到端耗时（A/B/C）**\n")
    L.append("| 样本 | 真值 | A IoU/弃权(总/局)/耗时 | B IoU/弃权(总/局)/耗时 | C IoU/弃权(总/局)/耗时 |\n")
    L.append("|---|---|---|---|---|\n")
    for x in per_image:
        def _lab2(arm):
            abst = (f"{_cell(x.get(f'{arm}_abstention_reason_overall') or x.get(f'{arm}_abstention_kind_overall') or '—', 35)}/"
                    f"{_cell(x.get(f'{arm}_abstention_reason_local') or x.get(f'{arm}_abstention_kind_local') or '—', 35)}")
            return (f"{fnum(x[f'{arm}_iou_bbox'])}/{fnum(x[f'{arm}_iou_pixel'])}/ "
                    f"{abst}/ {fnum(x.get(f'{arm}_end_to_end_elapsed_s'),1)}s")
        L.append(f"| `{x['sample_id']}` | {x['label']}/{x['local_truth']} | "
                 f"{_lab2('A')} | {_lab2('B')} | {_lab2('C')} |\n")
    L.append("\n")
    L.append("### 6.4 A→C / B→C 变化样本清单（完整60）\n")
    for pair, left in (("A_to_C", "A"), ("B_to_C", "B")):
        L.append(f"\n**{pair} 改对/改错/弃权变化样本：**\n")
        any_row = False
        for x in per_image:
            for dim, key in (("总体", "verdict"), ("局部", "local")):
                a = x.get(f"{left}_{key}")
                b = x.get(f"C_{key}")
                if a != b:
                    any_row = True
                    oa = x.get(f"{left}_overall_outcome" if dim == "总体" else f"{left}_local_outcome")
                    ob = x.get("C_overall_outcome" if dim == "总体" else "C_local_outcome")
                    L.append(f"- `{x['sample_id']}`（{x['new_group']}，{dim}）："
                             f"`{a}`→`{b}`（{oa}→{ob}；总✓ "
                             f"{x[f'{left}_overall_correct']}→{x['C_overall_correct']}，"
                             f"局✓ {x[f'{left}_local_correct']}→{x['C_local_correct']}）\n")
        if not any_row:
            L.append("- 无标签变化。\n")
    L.append("\n")

def render_all(data, summary, per_image, cases, rows_arm):
    OUT.mkdir(parents=True, exist_ok=True)
    adp_full = {}
    for arm in ("A", "B", "C"):
        p = OUT / "adoption_cases.json"
    # adoption_cases.json was written by analyzer; reload for details
    try:
        adp_full = json.loads((OUT / "adoption_cases.json").read_text(encoding="utf-8"))
    except Exception:
        adp_full = {}
    L: List[str] = []
    L.append("# §14.152 §14.151 版本剩余44张补齐、完整60图汇总与三组对照报告\n")
    L.append(f"- 生成时间：{summary['generated_at']}；分支 `codex/deep-investigation-state`。\n")
    L.append("- 组别：A=§14.141 正式 main 原60图历史结果；B=§14.149 双调查目标原60图；"
             "C=§14.152 §14.151 运行时完整60图（复用 §14.151 原16张 + 本轮补齐剩余44张）。\n")
    cov = summary["coverage"]
    L.append(f"- 覆盖：原始60图 manifest={cov['n_samples60']}；原16={cov['n_old16']}，"
             f"剩余44={cov['n_rest44']}；C records={cov['n_c_records']}（复用16+新44），"
             f"B records={cov['n_b_records']}，A records={cov['n_a_records']}；"
             f"missing C/B/A={cov['missing_c']}/{cov['missing_b']}/{cov['missing_a']}。\n")
    L.append("- 配置：Qwen3-VL-8B-Instruct Base `0c351dd0`，BF16/greedy/non-thinking，JPEG-q95，"
             "PROBE/TruFor/PIM 原专家与 baseline60 缓存，调查/裁决分离、双目标、独立状态、LAST CHECK、"
             "独立 synthesis，轮次预算9、专家预算5、max_new_tokens=2048；运行时保持 §14.151 `dac41618` 不变"
             "（§14.152 仅补齐评测/分析）。\n")
    # C batch provenance
    prov = summary.get("provenance") or {}
    for b in ("C_batch1", "C_batch2"):
        bi = (prov.get("batches") or {}).get(b) or {}
        vm = bi.get("validation") or {}
        eb = bi.get("environment_before") or {}
        if bi:
            L.append(f"- C `{b}`：{_cell(bi.get('dir'))}；validation={vm}；"
                     f"env_before GPU=`{_cell(eb.get('gpu'))}`，torch={eb.get('torch')}，"
                     f"cuda={eb.get('cuda')}，transformers={eb.get('transformers')}，"
                     f"cgroup={eb.get('cgroup_memory_limit')}，usage={eb.get('cgroup_memory_usage')}，"
                     f"disk=`{_cell(eb.get('disk_free'), 120)}`。\n")
    for arm in ("A", "B", "C"):
        a = (prov.get("arms") or {}).get(arm) or {}
        if arm == "C":
            L.append(f"- C prompt_artifacts 校验：mismatch={a.get('n_artifact_mismatches')}，"
                     f"trace 请求 sha16 分布={a.get('trace_user_request_sha16_counts')}；"
                     f"trace system prompt sha16 分布={a.get('trace_system_prompt_sha16_counts')}。\n")
        elif arm == "B":
            L.append(f"- B trace 请求 sha16 分布={a.get('trace_user_request_sha16_counts')}；"
                     f"trace system prompt sha16 分布={a.get('trace_system_prompt_sha16_counts')}。\n")
        else:
            L.append(f"- A trace 请求 sha16 分布={a.get('trace_user_request_sha16_counts')}；"
                     f"trace system prompt sha16 分布={a.get('trace_system_prompt_sha16_counts')}。\n")
    L.append(f"- 分析警告：{prov.get('warnings')}\n\n")
    _section_detection(L, summary, data)
    _section_autonomy(L, summary, data)
    _section_adoption(L, summary, adp_full)
    _section_cost(L, summary, data)
    _section_per_image(L, summary, per_image, cases, data)
    _section_per_image_table(L, per_image)
    _section_cases(L, cases, data)
    L.append("\n## 8. 产物与边界\n")
    L.append("- 产物：`combined_60/{records_60.json/jsonl,samples_60.json,trace_index.json}`；"
             "`analysis/{report.md,summary.json,per_image_60_three_arm.csv/json,"
             "candidate_adoption_table.csv/json,adoption_cases.json,"
             "unified_text_action_audit.json,run_provenance.json,cases.json,cases.md}`；"
             "新44原始 `runs/batch1/`、`runs/batch2/`（records/traces/prompts/run.log/run_meta/failures/prompt_comparison）；"
             "`records_44.json`、`run_meta.json`、`run_status.json`、`samples_44.json`、`samples_batch1/2.json`。\n")
    L.append("- 边界：本轮仅补齐剩余44评测、合并完整60并分析；未改运行时策略/提示词/控制器/专家配置，"
             "未合并 main、未开展 SFT/200图复测；历史缺失字段（A 的分离阶段/abstention/统一审计字段、"
             "A/B/C 的正式裁决/复核单独耗时）均标注不可比较，不当作0。\n")
    report = "".join(L)
    (OUT / "report.md").write_text(report, encoding="utf-8")
    # cases.md
    CM = ["# §14.152 典型案例摘要（完整输出见 cases.json / traces）\n"]
    for case in cases:
        CM.append(f"\n## `{case['sample_id']}`\n")
        CM.append(f"- {case.get('dataset')}；真值 `{case.get('label')}/{case.get('local_truth')}`；"
                  f"{case.get('reason')}\n")
        for arm in ("A", "B", "C"):
            a = case["arms"][arm]
            CM.append(f"- {arm}: `{a.get('verdict')}/{a.get('local_manipulation')}`，"
                      f"顺序 `{'→'.join(a.get('executed_order') or []) or '—'}`，"
                      f"总✓={a.get('overall_correct')} 局✓={a.get('local_correct')}，"
                      f"IoU {fnum(a.get('iou_bbox'))}/{fnum(a.get('iou_pixel'))}；"
                      f"采纳={json.dumps(a.get('adoption'), ensure_ascii=False)[:400]}\n")
        CM.append(f"- C 最终摘录：{_trunc(case['arms']['C'].get('final_clean_text') or '', 1200)}\n")
    (OUT / "cases.md").write_text("".join(CM), encoding="utf-8")
    return summary
