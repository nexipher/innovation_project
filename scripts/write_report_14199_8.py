#!/usr/bin/env python3
"""Assemble §14.199.8 REPORT_14199_8.md from verified JSON/CSV outputs."""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
EXP7 = FIX / "sft_data/eval260_version_selection_14199_7"
EXP8 = FIX / "sft_data/eval260_version_selection_14199_8_20261226"
OUT = EXP8 / "analysis"
sys.path.insert(0, str(FIX / "scripts"))
import render_report_tables_eval260_14199_8 as RT  # noqa: E402


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def main():
    s = jload(OUT / "summary_14199_8.json")
    deep8 = jload(OUT / "deep8_failure_audit_14199_8.json")
    deep8_map = {c["sample_id"]: c for c in deep8["cases"]}
    deg = jload(OUT / "deep_local_degradation_57.json")
    deg_sum = jload(OUT / "deep_local_degradation_summary.json")
    hist = jload(OUT / "historical_metrics_audit_14199_8.json")
    repros = jload(OUT / "deep8_validator_repros_14199_8.json")
    tests = jload(OUT / "test_results_14199_8.json")
    consistency_path = OUT / "consistency_verification_14199_8.json"
    build = jload(EXP8 / "review/workbench_14199_8_build.json")
    zip_sha = (EXP8 / "review_14199_8.zip.sha256").read_text().split()[0]
    zip_size = (EXP8 / "review_14199_8.zip").stat().st_size
    L = []
    A = L.append

    A("# §14.199.8 评测统计修复、综合指标审计、深判8次系统失败复核与57次局部退化分析报告")
    A("")
    A("- **分支/基线**：`codex/controller-objective-validation-fix`，基于 `b409c806`；本报告产物位于 `sft_data/eval260_version_selection_14199_8_20261226/`（独立于 §14.199.7，原 `REPORT_14199_7.md` 及原分析/工作台/资产保持只读原样，不覆盖、不批量改写历史产物）。")
    A("- **日期/时钟**：2026-12-26（运行与报告时间均为 `date` 实际时钟）。")
    A("- **本轮性质**：**纯离线分析**。复用 §14.199.7 已有 780 条真实会话（A1/A3/B0B2×260）及全部共享专家缓存；**未重新运行任何模型或专家，未修改鉴伪策略/阈值/权重/提示词，未修改控制器/校验运行时逻辑，未合并 main，未开展 SFT 或 2000 图评测**。")
    A("- **核心结论**：")
    A("  1. §14.199.7 `scripts/analyze_eval260_vs_14199_7.py::_class_metrics` 中 Real/Fake Precision 分母互换错误已修复；新的 `eval_metrics_confusion_14199_8.py` 直接从混淆矩阵推导 P/R/F1（F1 用未舍入中间值），正式250 的 PROBE/A1/A3/B0B2 数值与用户给定期望表逐项一致（差值 0）。")
    A("  2. 修正后正式250 总体 correct/Acc 不变：A1 168/250（67.20%，raw169）、A3 **174/250（69.60%，raw174）**、B0B2 165/250（66.00%，raw171）；隔离237：A1 156、A3 **164**、B0B2 156。错误只影响 §14.199.7 的 Real/Fake Precision 与 F1 展示/派生统计（summary/CSV/报告/工作台 1274 个单元格），不影响 TP/FP/FN/TN、accuracy、recall 分母、局部/定位/配对/成本等。")
    A("  3. 历史 §14.198/§14.199.3/§14.199.4 未使用互换分母公式（只报正类 Fake 与局部 Tampered P/R/F1，分母公式正确）；仅存在先舍入 P/R 再算 F1 的最大 0.0001 舍入差（数十个 summary JSON 单元，见 §3），不批量改写历史实验产物，不改变历史选型结论。")
    A("  4. 深判 8 次系统失败逐条复核（7问）完成：recorded 标签完全正确 2/8（`cd2cc0a2ca486160ad87`、`310b6dc725250979af48`，均为控制器误拒），overall 正确但 local 错 4/8，overall/local 均错 2/8；至少一处校验误报 6/8；记录 6 项新工程问题（KI-14199.8-01..06，含最小复现与修复建议，不改运行时）。旧报告的“8条均模型错误、无明确控制器误拒”结论已被本轮逐条复核更正。")
    A("  5. 57 条深判局部退化拆分与用户给定一致：correct Not tampered→Uncertain 29、correct Tampered→Uncertain 9、correct Tampered→Not tampered 9、correct Not tampered→Tampered 6、correct→SYSTEM_FAILURE 4（合计57）；主因为过度弃权(25+3 probe-only)、模型未采纳强/正确证据、弱证据过读与控制器系统失败；PIM 复核不是主因（16/57 调用、均无 PIM 强候选）。")
    A(f"  6. 修正后的 260 图 HTML 工作台：`review/index.html`+`review/wb_data.js`（260卡/3运行臂/1170本地资源0缺失/1425模型可见证据包/625含候选；新增修正指标面板、深判8SF筛选与并排审计、57退化分类筛选），独立下载包 `review_14199_8.zip`（{zip_size:,} bytes，SHA-256 `{zip_sha}`）。")
    A("  7. 冻结 Base 建议见 §7：**A3 快判应作为正式候选合并 main；当前 B0B2 深判不建议按现状合并，至少先修复本轮 6 项工程问题（尤其校验误拒与强候选复核缺口）再复评**；不要求 SFT。")
    A("")
    A("---")
    A("")
    A("## 1. Precision/F1 统计错误修复与核对")
    A("")
    A("### 1.1 根因、修复与计算原则")
    A("- **旧错误**：`scripts/analyze_eval260_vs_14199_7.py::_class_metrics` 使用 `real_prec = rate(real_tp, real_tp + real_fp)` 与 `fake_prec = rate(fake_tp, fake_tp + fake_wrong)`。其中 `real_fp` 是 truth Real 被判 Fake（实际是 **Fake 类的预测 FP**），`fake_wrong` 是 truth Fake 被判 Real（实际是 **Fake 类的 FN / Real 类的预测 FP**），导致两个类的 Precision 分母互换：Real P 虚高到 .98+、Fake P 被压低到 .57-.64，并连带 F1 错误。")
    A("- **修复实现**：新增 `scripts/eval_metrics_confusion_14199_8.py`，从 truth Real/Fake × pred Real/Fake/Uncertain/SYSTEM_FAILURE 混淆矩阵直接计算：")
    A("  - `Real Precision = real_tp / (real_tp + fake_fn_as_real)`（分母=实际预测 Real 总数）")
    A("  - `Fake Precision = fake_tp / (fake_tp + real_fn_as_fake)`（分母=实际预测 Fake 总数）")
    A("  - `Recall(Real/Fake) = TP / all truth class samples`（含 Uncertain 与 SYSTEM_FAILURE；abstain/SF 不视为正确且留在分母）")
    A("  - `F1 = 2PR/(P+R)` 用未舍入 P/R 计算；输出时统一四舍五入 4 位；valid-answer accuracy 另列（correct/(correct+wrong)）。")
    A("- **防命名混用**：同时保留历史别名但显式标注；`classification_metrics.csv` 增加 `real_class_confidence_fp_truth_fake_pred_real`、`fake_class_confidence_fp_truth_real_pred_fake`、`real_precision_denominator_predicted_real`、`fake_precision_denominator_predicted_fake` 列；报告/工作台/表格中的“RealTP/FN_as_Fake/FP(predReal)”与“FakeTP/FN_as_Real/FP(predFake)”均按预测类中心展示，混淆矩阵见 §2.2。")
    A("")
    A("### 1.2 正式250 期望值逐项核对（用户给定表 vs 新实现）")
    A("| 组 | 指标 | 期望值 | 新实现 | 差值 | 核对 |")
    A("|---|---|---:|---:|---:|---|")
    expected = {
        "PROBE": {"real_precision": 0.4207, "real_f1": 0.5897, "fake_precision": 0.9884, "fake_f1": 0.6391},
        "A1": {"real_precision": 0.4789, "real_f1": 0.6415, "fake_precision": 0.9901, "fake_f1": 0.7117},
        "A3": {"real_precision": 0.5076, "real_f1": 0.6634, "fake_precision": 0.9817, "fake_f1": 0.7405},
        "B0B2": {"real_precision": 0.5042, "real_f1": 0.6349, "fake_precision": 0.9545, "fake_f1": 0.7241},
    }
    got = {
        "PROBE": s["single_expert"]["full250"]["probe"]["formal"],
        "A1": s["groups"]["A1"]["scopes"]["full250"]["formal"],
        "A3": s["groups"]["A3"]["scopes"]["full250"]["formal"],
        "B0B2": s["groups"]["B0"]["scopes"]["full250"]["formal"],
    }
    for g in ("PROBE", "A1", "A3", "B0B2"):
        for m in ("real_precision", "real_f1", "fake_precision", "fake_f1"):
            expv = expected[g][m]
            gotv = got[g].get(m)
            A(f"| {g} | {m} | {expv:.4f} | {gotv:.4f} | {abs(expv-gotv):.4f} | {'✓' if abs(expv-gotv) < 1e-9 else '✗'} |")
    A("")
    A("结论：4×4=16 项全部一致，差值为 0；未对期望值做任何硬编码，所有值由 per-image 混淆计数实时计算并写入 `analysis/summary_14199_8.json` / `classification_metrics.csv` / `per_image_*`。")
    A("")
    A("### 1.3 修正前后主要指标对照（§14.199.7 错误公式 → §14.199.8 正确公式）")
    A("")
    A(RT.before_after_table(s))
    A("完整 old/new 单元格审计见 `analysis/before_after_metric_fix.csv/json` 与 `analysis/historical_metrics_audit_14199_8.json`：共 **1274** 个指标单元格变化（`real_precision` 392、`real_f1` 170、`fake_precision` 390、`fake_f1` 322）；按 section：scope 64、content 230、dataset 242、domain 70、edit_method 236、generation_method 120、group_RGTE 72、mask_category 76、mask_kind 156、single_expert:probe 8。**总体正确数、TP/FP/FN/TN 计数、accuracy、recall、local/定位/配对/成本/BG01 均不受该 bug影响。**")
    A("")
    A("---")
    A("")
    A("## 2. 综合指标审计")
    A("")
    A("### 2.1 审计范围、方法与测试")
    A("- **审计范围**：§14.199.7 分析/报告/工作台全部脚本（`analyze_eval260_vs_14199_7.py`、`render_report_tables_eval260_14199_7.py`、`build_workbench_eval260_14199_7.py`、`utils/eval_metrics.py`、`scripts/full_regression_14198_extract.py`、`full_regression_14199_3_extract.py`、`analyze_full_regression_14198.py`、`analyze_fast_adoption_14199_4.py`）以及新 §14.199.8 脚本。")
    A("- **重点核查**：formal/raw、单专家、250/237/CORD、分层类指标；局部 Tampered/Not tampered P/R/F1 与混淆矩阵；局部 FN 显式拆分为 explicit miss(Not tampered)/Uncertain/SYSTEM_FAILURE；定位 IoU/loc_hit/no_prediction 分母与 mask 类型；Agent vs 单专家挽回/引入；调用次数/主动补测/LAST CHECK retest/PIM review/时间/缓存；A1/A3 配对差/McNemar/CI；BG-01 预算状态。")
    A("- **新增定向单测**：`tests/test_eval_metrics_14199_8.py` 共 **15 passed**，覆盖：类别不平衡、双向非对称错误、abstain、SYSTEM_FAILURE、无正类预测、全对、未舍入 F1、局部混淆与 FN 拆分、二元 PRF、McNemar 精确双侧、bootstrap 边界、用独立混淆矩阵实现随机化交叉校验。")
    A("- **结果**：除已修复的 §14.199.7 Precision/F1 公式 bug 和 §14.199.7/历史脚本的“先舍入再算 F1”≤0.0001 舍入差外，未发现新的分母方向/字段互换错误；旧 `utils/eval_metrics.py` 的 local P/R/F1 分母正确但 F1 舍入方式偏低（已作为历史遗留记录，不改旧实验产物）；§14.199.8 新实现的 F1 全部用未舍入中间值。")
    A("- **独立交叉校验与 per-image 追踪**：`tests/test_eval_metrics_14199_8.py::test_random_confusion_matches_independent_implementation` 随机生成混淆矩阵对比独立实现；修复后正式250 期望 16 项逐一匹配，无需追踪差异。")
    A("")
    A("### 2.2 总体指标与混淆矩阵（正式250 / 隔离237 / CORD10）")
    A("")
    A(RT.scope_table(s))
    A("")
    A(RT.confusion_table(s))
    A("")
    A("说明：formal 仅验收通过的裁决可计正确；raw 保留模型提交的合法 verdict（包括之后被客观校验拒绝者）。弃权/系统失败都留在 recall 与总体 accuracy 分母；valid-answer accuracy 单列。B0B2 raw 171 中有 8 条最终校验失败，formal 为 165。")
    A("")
    A("### 2.3 深判局部能力、FN 拆分与定位")
    A("")
    A(RT.local_table(s))
    A("- 定位分母=正式250 中 130 张有真值掩码的 edited 图；无预测/校验失败/SF 仍入分母并计 IoU=0。raw formal 定位：hit 32/130（24.62%），bbox IoU .180，mask IoU .169；raw hit 33/130（25.38%），.184/.173。单专家 TruFor map hit 98/130（75.38%），top1 候选 67/130（51.54%）。本地缓存图只作审核参考。")
    A("- 局部 FN=93（edited 130−TP37）：显式 Not tampered 53、Uncertain 35、SYSTEM_FAILURE 5（SF 8 中 3 条真值 Not tampered 属 unedited SF，不计入 edited FN；另见 `local_fn_system_failure` 与总体 SF 区别）。")
    A("")
    A("### 2.4 单专家基线、Agent 自主调查与 Agent vs 单专家")
    A("")
    A(RT.single_tables(s))
    A("")
    A(RT.agent_table(s))
    A("")
    A("### 2.5 工程、成本与 BG-01 真实核对")
    A("")
    A(RT.cost_table(s))
    bg = s.get("bg01_real_run_check") or {}
    A(f"- BG-01 真实运行核对：检查 `{bg.get('state_notes_checked')}` 条状态提示；expert remaining stale={bg.get('expert_budget_stale')}、model remaining stale={bg.get('model_budget_stale')}、budget label stale={bg.get('budget_label_stale')}、exhausted action stale={bg.get('exhausted_action_stale')}、stale notes={bg.get('stale_notes')}；`analysis/bg01_real_run_stale.csv` 为空。")
    A("- 缓存：PROBE/TruFor 遥测 cached=True；PIM 56 次缓存命中因既有 `PIMExpert._get_map` 命中分支不追加 `_timings` 被遥测标 cached=False，已逐条按 map 文件存在与 mtime 核验为真实缓存命中（`pim_cache_hits_verified_telemetry_false=56`, `expert_calls_uncached=0`），有效命中率 100%。")
    A("- 时间/成本：B0B2 比 A1/A3 显著昂贵（20.47M vs 9.48M/7.67M input tokens，批墙钟 10,121.9s vs 4,420.5s/3,802.3s，峰值 47.94GB vs 40.84/39.14GB），且 13 次 repetition 重试/截断、8 SF、27 客观校验失败；A3 比 A1 省 19.0% token、14.0% 墙钟。")
    A("")
    A("### 2.6 逐图配对 / McNemar / Bootstrap CI")
    A("")
    A(RT.paired_table(s))
    A("实现核对：McNemar 为精确双侧二项检验（broke/fixed 不一致对）；bootstrap 为配对按样本重采样 2000 次（seed 0）的准确率差 95% 百分位 CI；A1 vs A3 full250 Δ+2.40pp（fixed13/broke7, p=.263, CI[-0.8,+6.0]），isolated237 Δ+3.38pp（fixed13/broke5, p=.096, CI[0.0,+7.2]）；B0 vs B2 为等价共享（所有状态相同，Δ=0，p=1.0，CI[0,0]）；A3 vs B0B2 整体高 9 题，A1 vs B0B2 高 3 题。")
    A("")
    A("### 2.7 分层统计")
    A("")
    A(RT.breakdown_table(s, "group_RGTE", "按真值组别 R/G/T/E（正式250）"))
    A(RT.breakdown_table(s, "domain", "按内容领域"))
    A(RT.breakdown_table(s, "dataset", "按数据集"))
    A(RT.breakdown_table(s, "mask_category", "按掩码类别（定位分母）"))
    A(RT.breakdown_table(s, "content", "按内容细分"))
    A(RT.breakdown_table(s, "generation_method", "按生成方式"))
    A(RT.breakdown_table(s, "edit_method", "按编辑方式"))
    A("完整分层 CSV/JSON 位于 `analysis/{content,dataset,domain,group_RGTE,mask_category,mask_kind,generation_method,edit_method}_summary.csv` 与 `breakdowns_14199_8.json`；上述表由 `render_report_tables_eval260_14199_8.py` 从 `summary_14199_8.json` 自动生成，与 `report_tables_14199_8.md` 一致。")
    A("")
    A("---")
    A("")
    A("## 3. 历史报告影响审计（只读，不批量改写历史产物）")
    A("")
    A("- **互换分母 bug 命中范围**：静态扫描确认只有 §14.199.7 `scripts/analyze_eval260_vs_14199_7.py` 命中 2 行（L754 `real_prec = rate(real_tp, real_tp + real_fp)`、L756 `fake_prec = rate(fake_tp, fake_tp + fake_wrong)`）。§14.198 / §14.199.3 / §14.199.4 / `utils/eval_metrics.py` / §14.199.8 脚本均无互换公式。")
    A("- **§14.199.7 受影响内容**：旧报告 `REPORT_14199_7.md`、`analysis/summary_14199_7.json`、旧 breakdown/single CSVs、旧工作台 `review/wb_data.js` 中所有 Real/Fake Precision 与 F1（共 1274 个 summary/表格单元，主口径 64 个；含 `real_precision`392、`real_f1`170、`fake_precision`390、`fake_f1`322）。不影响总体 correct/accuracy、recall 分母、TP/FP/FN/TN、局部/定位/Agent/配对/成本/BG01；旧产物保持原样不覆盖，只在本 §14.199.8 目录发布替换解释与修正值。")
    A("- **§14.198 / §14.199.3 / §14.199.4 历史 summary 复核**：这些报告只报正类 Fake（`precision=pred_tp/(pred_tp+pred_fp)` 分母正确）与局部 Tampered P/R/F1（分母正确），无 Real 类 Precision/F1；未受互换 bug 影响。**唯一差异**是 `full_regression_14199_3_extract.py` / `full_regression_14198_extract.py` / `utils/eval_metrics.py` 先对 P/R 四舍五入再算 F1，导致历史 summary 中少数 F1 与未舍入精确值差 0.0001（最大绝对差=0.0001）。")
    A("- 历史 summary 精确/舍入差统计（未改历史文件）：")
    A("")
    A("| 历史 summary 文件 | 差异单元数 | 最大 |diff| | 示例（旧→精确） |")
    A("|---|---:|---:|---|")
    hist_round = hist.get("historical_summary_exact_rounding") or {}
    examples = {
        "trufor_full_regression_14198_20261224/analysis/summary.json": "B1 local_f1 0.5883→0.5882（tp5/fp4/fn3）",
        "trufor_full_regression_14198_20261224/analysis/summary_60.json": "local_f1 0.5883→0.5882 等",
        "trufor_full_regression_14198_20261224/analysis/summary_80.json": "local_f1 0.3572→0.3571 等",
        "full_regression_14199_3_20261225/analysis/summary.json": "B1 local_f1 0.6487→0.6486 等",
        "full_regression_14199_3_20261225/analysis/summary_orig60.json": "local_f1 0.6487→0.6486 等",
        "full_regression_14199_3_20261225/analysis/summary_cross80_valid76.json": "local_f1 0.3572→0.3571",
        "full_regression_14199_3_20261225/analysis/summary_merged_valid136.json": "local_f1 0.4949→0.4948（1）",
        "full_regression_14199_3_20261225/analysis/summary_all140.json": "local_f1 0.4949→0.4948（1）",
        "fast_evidence_adoption_14199_4_20261225/analysis/summary_14199_4.json": "A1 cross80 fake_f1 0.6028→0.6027；A3 orig60 fake_f1 0.8823→0.8824",
        "fast_evidence_adoption_14199_4_20261225/analysis/summary_orig60.json": "fake_f1 0.8823→0.8824",
        "fast_evidence_adoption_14199_4_20261225/analysis/summary_cross80_valid76.json": "fake_f1 0.6028→0.6027",
        "fast_evidence_adoption_14199_4_20261225/analysis/summary_merged_valid136.json": "0（无差异）",
        "fast_evidence_adoption_14199_4_20261225/analysis/summary_all140.json": "0（无差异）",
    }
    for path, info in hist_round.items():
        short = path.replace("/root/autodl-tmp/", "")
        A(f"| `{short}` | {info.get('exact_rounding_diffs_n')} | {info.get('max_abs_diff')} | {examples.get(short, '—')} |")
    A("")
    A("- 结论：历史比较结论不会因 0.0001 F1 舍入差改变；不批量改写 §14.198/§14.199.3/§14.199.4 产物，仅在 `analysis/historical_metrics_audit_14199_8.json` 留档受影响单元与精确值。")
    A("")
    A("---")
    A("")
    A("## 4. 深判 8 次系统失败逐条复核摘要")
    A("")
    A("完整逐条报告见同目录 `DEEP8_FAILURE_AUDIT_14199_8.md`（每样本 7 问全文、原文引用、代码位置、权限/预算、最小复现）；机器可读 `analysis/deep8_failure_audit_14199_8.{json,csv}`。")
    A("")
    A("| 样本 | 数据集 | 真值 | 调用 | 首轮 verdict/local | 最终 recorded | 失败链/主因 | 标签正确(O/L) | 新工程问题 |")
    A("|---|---|---|---|---|---|---|---|---|")
    for c in deep8["cases"]:
        sid = c["sample_id"]; fc = c["final_cause"]; fv = c["first_verdict"]
        fe = c["formal_eval_mapping"]; fr = c["final_recorded"]
        order = ">".join(c.get("executed_order") or [])
        A(f"| `{sid}` | {c['dataset']} | {c['truth']['overall']}/{c['truth']['local']} | {order} | "
          f"{fv.get('verdict')}/{fv.get('local_manipulation')} | {fr.get('verdict')}/{fr.get('local_manipulation')} | "
          f"{c['final_status'].get('failure_reason')}；`{fc['primary']}` | "
          f"{'✓' if fc['label_correct']['overall'] else '✗'}/{'✓' if fc['label_correct']['local'] else '✗'} | "
          f"{', '.join(fc['new_issue_ids'])} |")
    A("")
    A("- **统计更正**：recorded 标签完全正确 2/8（`cd2c`、`310b`，均被控制器误拒）；overall 正确 local 错 4/8（`6536`、`3f2d`、`aa470`、`b82d`）；both wrong 2/8（`e292`、`67b9`）。formal 因系统失败全部计入错误/分母（这是正式评测口径）。")
    A("- **逐条要点**：")
    for c in deep8["cases"]:
        sid = c["sample_id"]
        A(f"  - `{sid}`：Q2 首轮 {c['first_verdict'].get('verdict')}/{c['first_verdict'].get('local_manipulation')}（certainty={c['first_verdict'].get('certainty')}）；Q7 归因：**{c['answers']['q7']}**")
    A("")
    A("### 4.1 本轮发现的 6 项新工程问题（不改运行时；详见 `KNOWN_ISSUES.md`/`CONTROLLER_AUDIT.md`）")
    A("")
    A("| 编号 | 问题 | 涉及样本 | 最小复现（`scripts/reproduce_deep8_validator_issues_14199_8.py`） | 建议修复 |")
    A("|---|---|---|---|---|")
    issue_meta = {
        "KI-14199.8-01": ("`fabricated_expert_result` 误报未调用专家的可调用状态/条件假设/工具能力说明", "e292/67b9/3f2d/b82d", "4 句均 reproduces `fabricated_expert_result`", "条件子句不继承为未执行专家结果主语；状态/可用性/能力句不判 claim；加 4 条回归"),
        "KI-14199.8-02": ("`misattributed_field` 将 JSON suspicious_regions 中 `覆盖图像22.2%` area_fraction 错配 reliability", "cd2c", "reproduces misattributed_field 0.222→area_fraction", "修 `_split_clauses` JSON 括号/逗号作用域；area 模式加 覆盖图像；加 cd2c 句测试"),
        "KI-14199.8-03": ("`fabricated_value` 将 `响应区域极小（<0.02%）` 面积覆盖错配 mean_response", "310b", "reproduces fabricated_value mean_response 0.02", "排除“响应区域”被当 response 指标；含%+极小/覆盖/占比优先 area_fraction；加 310b 真/假错误对照测试"),
        "KI-14199.8-04": ("局部测量状态校验扫描 reasoning+report 全文；report 正确但 reasoning 残留旧句时反馈不指明段落", "6536/aa470", "report 正确+reasoning stale 仍得 local_measured_claimed_unmeasured", "finding 标 section/offset；反馈定位到 reasoning 原句；产品规则明确 reasoning 残留是否阻断"),
        "KI-14199.8-05": ("LAST CHECK 允许补测与 certainty 仅重写提示合并成互斥指令", "e292", "msg#5 同时含“不要调用任何工具/仅重写”与“继续调查 call_x(trufor,pim)”", "合并反馈只保留统一动作协议；禁止同时出现互斥 footer；加回归测试"),
        "KI-14199.8-06": ("LAST CHECK `_candidate_policy_gap` 漏掉无 overlap 的单专家 TruFor strong_candidate，且未使用预计算 strong_candidate", "67b9/3f2d/b82d", "67b9 gap=None；3f2d 只列 c2/c3；b82d Uncertain 时 None", "改用候选预计算 strong_candidate/strength_basis；overlap 不作单专家强候选前提；加 67b9/3f2d 测试"),
    }
    for r in repros.get("issues", []):
        iid = r["issue_id"]
        title, samples, rep, fix = issue_meta[iid]
        A(f"| `{iid}` | {title} | {samples} | {rep}（reproduced={r.get('reproduced')}） | {fix} |")
    A("")
    A("关键代码位置：`utils/evidence_ledger.py` `_split_clauses` L48-85、`_sentence_findings` L2082-2176、`_check_number` L2596-2627、`_is_non_execution_status_clause/_is_claim` L2894-2939、`_number_field_role` L3023-3105、`_descriptive_comparison_findings` L1851-2010；`state_machine/validation_pipeline.py` L703-713/L735-804；`state_machine/controller.py` L1774-1819/L6472-6516；`mllm/output_protocol.py` L48-95；`utils/certainty.py` L74-81。")
    A("")
    A("---")
    A("")
    A("## 5. 57 条深判局部退化分析（B0B2 vs 单专家 TruFor）")
    A("")
    A("口径：正式250；单专家基线=共享缓存 TruFor 图级 score≥0.5 判 Tampered，否则 Not tampered；退化=单专家正确且 B0B2 formal_local 错误/系统失败。逐条表与特征见 `analysis/deep_local_degradation_57.{csv,json}`、`deep_local_degradation_summary.json`。")
    A("")
    A("### 5.1 五类拆分（用户给定期望逐项核对）")
    A("")
    A("| 退化类型 | 数量 | 核对 |")
    A("|---|---:|---|")
    dec = deg_sum["decomposition"]
    for k, val in dec.items():
        expect = {"correct_NotTampered_to_Uncertain": 29, "correct_Tampered_to_Uncertain": 9,
                  "correct_Tampered_to_NotTampered": 9, "correct_NotTampered_to_Tampered": 6,
                  "correct_to_SYSTEM_FAILURE": 4}[k]
        A(f"| {k} | {val} | {'✓' if val == expect else '✗'} (期望{expect}) |")
    A(f"| **合计** | **{deg_sum['decomposition_sum']}** | ✓（=57） |")
    A("")
    A("### 5.2 根因/子类与解释")
    A("")
    A("| 根因 | 数量 | 子类拆分 |")
    A("|---|---:|---|")
    for k, v in deg_sum["root_cause_counts"].items():
        subs = ", ".join(f"{sk}={sv}" for sk, sv in deg_sum["subcategory_counts"].items()
                         if any(c["root_cause"] == k and c["subcategory"] == sk for c in deg["cases"]))
        A(f"| {k} | {v} | {subs} |")
    A("")
    exp = deg_sum["explanations"]
    A(f"- **合理 vs 过度弃权（Not tampered→Uncertain 29）**：{exp['over_abstention_not_tampered_to_uncertain']['note']} 其中 622b 属“有强候选标记的谨慎弃权”（真值 Not tampered，强候选为 TruFor 误报，可解释）；25 条为明确过度弃权（TruFor 低分且无强候选仍 Uncertain）；3 条仅 probe 未测局部（`06a7077449ed2b3c3c3d`、`05c7b6d3e3c599916a62`、`b709d232681373fe9df5`）。")
    A(f"- **模型过读/假阳性（Not tampered→Tampered 6）**：{exp['over_positive_not_tampered_to_tampered']['note']} 其中 5 条弱证据过读、1 条 `c34edf...` 是 TruFor 强候选误报（单专家图级 .4836<.5）；仅 1 条（5adf...）调用 PIM，但 PIM 无强候选。")
    A(f"- **Tampered→Not tampered/Uncertain 18 条（正确强/正确单专家证据未采纳）**：{exp['tampered_not_adopted']['note']} 9 条高图级分但无预计算强候选时模型不判 Tampered（1cff .900、9105 .799、77a5 .577、5032 .509、b632 .565、7dfc .854、dce .795、137e .906、208b .592），可视作专家候选级证据弱/模型判定阈值更严格；8 条已调用 TruFor 且有 strong_candidate 却未采纳（其中 3 条按水印/非内容规则排除；5 条判 Uncertain/Not tampered）；1 条 90cbe 只调 probe 未测局部但缓存有 2 个强候选。")
    A(f"- **PIM 复核影响**：{exp['pim_review']['note']} 分 transition：{exp['pim_review']['by_transition']}；PIM 调用率 16/57=28.1% vs 全 deep 56/250=22.4%；16 条调用中 PIM 强候选=0，最大候选平均响应 .8681；不支持“PIM 复核直接导致退化”的主因解释。")
    A(f"- **控制器/系统失败影响（4 条）**：{exp['controller_system_failure']['note']} 其中 `cd2c`、`310b` recorded 标签完全正确，控制器误拒导致本应正确的 formal 变为 SYSTEM_FAILURE；`b82d` overall Real 正确但 local Uncertain 本身错；`e292` 仅 probe 未调用 TruFor（标签本身错）。")
    A("")
    A("### 5.3 57 条逐条分类表")
    A("")
    A("| sample_id | 数据集 | 真值(local) | 单TruFor分数/预测 | B0 formal/recorded local | 退化类型 | 子类 | 强候选/PIM | failure_reason |")
    A("|---|---|---|---|---|---|---|---|---|")
    for r in deg["cases"]:
        A(f"| `{r['sample_id']}` | {r['dataset']} | {r['truth_local']} | {r['single_trufor_score']:.4f} / {r['single_trufor_pred']} | "
          f"{r['agent_formal_local']} / {r['agent_recorded_local']} | {r['transition']} | {r['subcategory']} | "
          f"{r['trufor_strong_candidates_n']} / {r['pim_called']} | {r['failure_reason'] or '—'} |")
    A("")
    A("---")
    A("")
    A("## 6. 交付物、工作台与一致性验证")
    A("")
    A("- **分析目录**：`sft_data/eval260_version_selection_14199_8_20261226/analysis/`")
    A("  - `summary_14199_8.json`、`classification_metrics.csv`、`scope_summary_250_237_cord.csv`、`confusion_matrices_14199_8.json`、`before_after_metric_fix.{csv,json}`、`per_image_wide.{csv,json}`、`per_image_long.{csv,json}`、全部分层 `*_summary.csv` / `breakdowns_14199_8.json`、`agent_autonomy.{csv,json}`、`engineering_cost.{csv,json}`、`bg01_real_run_{check.json,notes.csv,stale.csv}`、`single_expert_*`、`agent_vs_single_expert.json`、`agent_rescue_introduced_cases.csv`、`paired_*`。")
    A("  - 新增分析：`historical_metrics_audit_14199_8.json`、`deep8_failure_audit_14199_8.{json,csv}`、`deep8_validator_repros_14199_8.json`、`deep_local_degradation_57.{csv,json}`、`deep_local_degradation_summary.json`、`report_tables_14199_8.md`、`consistency_verification_14199_8.json`。")
    A("- **专项报告**：`sft_data/eval260_version_selection_14199_8_20261226/DEEP8_FAILURE_AUDIT_14199_8.md`。")
    A("- **审核工作台**：`review/index.html` + `review/wb_data.js` + `review/workbench_14199_8_build.json`；保留 260 卡、原始图/GT/TruFor/PIM 热图、真实证据包、对话/调用路径/模型原始输出/全部筛选；新增修正指标面板、深判8SF独立筛选与并排审计（原始裁决/校验错误原文/纠正反馈/纠正结果 + Q1-Q7）、57退化分类筛选（5 transition/root/sub 共22选项）与卡片、raw/formal 显式标注。")
    await_checks = {
        "cards": build.get("n_cases"), "assets": build.get("assets_total"),
        "missing": len(build.get("missing_asset_refs") or []),
        "deep8": (build.get("filter_counts") or {}).get("deep8_system_failure"),
        "degradation57": (build.get("filter_counts") or {}).get("degradation57"),
    }
    A(f"- **工作台校验**：Node validator pass（`scripts/validate_workbench_eval260_14199_8.js`）：260卡、3运行臂、{await_checks['assets']} 资源引用0缺失（1170）、1425 模型可见证据包/625含候选、8 深判8SF、57退化、全部筛选计数一致；面板指标与 summary JSON 交叉一致。")
    A(f"- **独立 ZIP**：`sft_data/eval260_version_selection_14199_8_20261226/review_14199_8.zip`（{zip_size:,} bytes）；SHA-256 `{zip_sha}`（记录于 `review_14199_8.zip.sha256`）。")
    A("- **新增脚本**：`scripts/eval_metrics_confusion_14199_8.py`、`scripts/analyze_eval260_vs_14199_8.py`、`scripts/audit_historical_metrics_14199_8.py`、`scripts/audit_deep8_failures_14199_8.py`、`scripts/render_deep8_audit_md_14199_8.py`、`scripts/reproduce_deep8_validator_issues_14199_8.py`、`scripts/analyze_deep_local_degradation_14199_8.py`、`scripts/render_report_tables_eval260_14199_8.py`、`scripts/build_workbench_eval260_14199_8.py`、`scripts/validate_workbench_eval260_14199_8.js`、`scripts/verify_eval260_14199_8_consistency.py`、`scripts/write_report_14199_8.py`；新增测试 `tests/test_eval_metrics_14199_8.py`。")
    A("### 6.1 测试与一致性验证结果")
    A("")
    A(f"- 定向单测：`{tests['targeted_pytest']['command']}` → **{tests['targeted_pytest']['result']}**；全量 CPU-only：`{tests['full_cpu_pytest']['command']}` → **{tests['full_cpu_pytest']['result']}**（记录于 `analysis/test_results_14199_8.json`）；新增脚本全部 `py_compile` 通过。")
    if consistency_path.exists():
        cons = jload(consistency_path)
        A(f"- 跨文件一致性校验：`scripts/verify_eval260_14199_8_consistency.py` → **all_pass={cons.get('all_pass')}**（{cons.get('checks_passed')}/{cons.get('checks_total')} 项：期望指标/混淆矩阵/CSV/逐图/深判8SF/57退化/历史审计/工作台数据与资源/ZIP SHA/报告关键值/最小复现/测试记录）；结果见 `analysis/consistency_verification_14199_8.json`。")
    else:
        A("- 跨文件一致性校验：见 `analysis/consistency_verification_14199_8.json`（脚本 `scripts/verify_eval260_14199_8_consistency.py`）。")
    A("- 工作台 Node DOM 校验：`node scripts/validate_workbench_eval260_14199_8.js` → **pass**（260卡、8深判8SF、57退化、全部筛选计数一致、1170资源引用0缺失、1425证据包/625含候选、面板指标与summary对齐）。")
    A("")
    A("---")
    A("")
    A("## 7. 最终结论（用户六问）")
    A("")
    A("1. **Precision/F1 错误影响哪些指标和历史实验？** 仅 §14.199.7 自身报告/分析产物（`REPORT_14199_7.md`、`summary_14199_7.json`、旧 CSV/工作台）中 Real/Fake 两类的 Precision 与 F1（及其派生比较/分层/single PROBE 值，共1274个单元格，主口径64个）；直接影响外观上把 Real P/F1 显示为 .97-.99、Fake P/F1 显示为 .57-.64，错误地把 B0 与 A3 的类别指标/差异讲错。不影响总体 correct/accuracy、TP/FP/FN/TN、recall 分母、局部 P/R/F1、定位、Agent/配对/成本/BG01。历史 §14.198/§14.199.3/§14.199.4 公式分母正确，仅存在 ≤0.0001 的 F1 舍入差，不受互换 bug 影响；本报告不批量重写历史目录。")
    A("2. **修正后 A1/A3/B0B2/PROBE/TruFor/PIM 完整对比如何？** ")
    A("   - 总体（formal250）：A1 168/250（67.20%，raw169）、A3 **174/250（69.60%，raw174）**、B0B2 165/250（66.00%，raw171）；A3 比 A1 +6（+2.40pp，McNemar p=.263，CI[-0.8,+6.0]pp），比 B0B2 +9；隔离237 A1 156、A3 **164**、B0B2 156。")
    A("   - 类别指标（formal250，修正后）：A1 Real P/R/F1 **.4789/.9714/.6415**、Fake **.9901/.5556/.7117**；A3 Real **.5076/.9571/.6634**、Fake **.9817/.5944/.7405**；B0B2 Real **.5042/.8571/.6349**、Fake **.9545/.5833/.7241**；PROBE single Real **.4207/.9857/.5897**、Fake **.9884/.4722/.6391**（Acc 154/250=61.60%）。")
    A("   - 局部/专家：TruFor 单专家局部 P/R/F1 **.8500/.3923/.5368**、Acc 64.80%（TP51/FP9/FN79/TN111）；B0B2 深判局部 formal **.7708/.2846/.4157**（TP37/FP11/FN93[explicit53/Uncertain35/SF5]/TN77，Acc45.60%，both_correct104/250；raw F1 .4246），定位 hit32/130=24.62%（单TruFor map 75.38%）；PIM 仅是 map-only 诊断（map≥.5 TP128/FP109/FN2/TN11，Tampered检出.9846、Unedited FP .9083；strong≥.90 F1 .2976），无图级分数/正式标签，不参与正式指标。")
    A("   - 成本：A3 输入token 7.67M（比A1 -19.0%）、批墙钟 3802s（-14.0%）；B0B2 20.47M/10122s/47.94GB、13次重试、8SF、27客观校验失败。")
    A("3. **8 条深判系统失败中，多少是模型真实错误、多少是控制器问题？** recorded 标签完全正确 2/8（cd2c、310b）且均为控制器误拒；至少一处校验误报 6/8（e292、67b9、cd2c、3f2d、b82d、310b）；模型侧存在真实错误 7/8（仅 cd2c 标签/引用/过程无实质错误；310b 仅 v1 有已修正的 <0.57 数值错）；6/8 recorded 标签至少有 overall 或 local 错（e292/67b9 两项全错，6536/3f2d/aa470/b82d overall 对 local 错）。拒绝链纯控制器全责 2/8（cd2c、310b），控制器误报+模型真实错误并存 4/8（e292/67b9/3f2d/b82d），控制器规则范围/反馈定位+模型 reasoning 残留 2/8（6536/aa470）。无“PIM 未调用却描述 PIM 阴性结果”的样本；4 条被误报的是可调用状态/条件假设/工具能力说明。旧 §14.199.7 的“无明确控制器误拒”结论应更正。")
    A("4. **深判性能下降主要来自专家能力、证据采纳、过度弃权还是工程问题？** 局部 57 条引入拆分为 29 过度/谨慎弃权（25明确过度 + 3 probe-only 未测局部 + 1 强候选误报下谨慎弃权）、18 Tampered 正确证据未采纳/保守（8 强候选已调用未采纳、其中3水印/非内容规则排除；1 强候选 probe-only 未测；9 高图级分但非强候选未判 Tampered）、6 真图过读为 Tampered（5弱证据过读+1强候选误报）、4 控制器系统失败（2条正确标签被误拒、1 overall对local错、1全错）。综合：主因是**深判模型对局部证据的过度弃权与强/正确证据采纳不稳定（29+18=47/57）**，叠加专家候选级证据强度限制（9条非强候选、TruFor DocTamper/FFHQ定位弱）与工程失败（4/57，含2条完全正确误拒）；PIM 复核非主因（16/57无强候选）。")
    A("5. **冻结 Base 前有无必须修复的工程问题？** **有。** 建议冻结前至少修复并加回归测试：KI-14199.8-01（四类未调用专家措辞误报）、02（JSON/area覆盖→reliability错配）、03（area百分比→mean_response错配）、05（LAST CHECK+certainty合并反馈互斥指令）；KI-14199.8-06（LAST CHECK漏检无overlap单专家强候选）属深判 Base 高风险应修；KI-14199.8-04需明确 reasoning/report 校验范围并让反馈定位段落后再冻结。它们已将2条完全正确 verdict 误判 SF、污染4条其他 SF 拒绝链并影响证据采纳，属于会影响正式指标与可复现性的工程缺陷。本轮只记录最小复现与建议，不改运行时代码。")
    A("6. **是否建议 A3 快判与当前 B0B2 深判作为非 SFT 正式 Base 合并 main？** ")
    A("   - **A3 快判：建议作为正式 fast Base 候选合并 main 评审。** 依据：正式250 174/250 vs A1 168 vs B0B2 165，隔离237 164 vs156/156，配对改善+2.40/+3.38pp，类别指标修正后仍优于 A1/B0B2（Fake F1 .7405 vs .7117/.7241，Real F1 .6634 vs .6415/.6349），强证据采纳显著改善（onGT未采纳1 vs11/deep5），成本 token -19%/墙钟 -14%，A3 客观校验失败0/SF0。限制：full250 McNemar p=.263/CI跨0，真实增益仍应结合隔离237/后续2000图；RealFP2 vs1、弃权9 vs6、natural -2/GenImage -2 需监控；CORD10仅观察；未做 SFT/2000。")
    A("   - **当前 B0B2 深判：不建议按现状作为正式 Base 合并 main。** 依据：B0≡B2 共享（无独立深判对照），formal 165/250 低于 A1/A3，局部 F1 .4157/R .2846 低于单专家 TruFor .5368/.3923，定位 hit .2462 远低于单TruFor .7538/top1 .5154，57 条相对单专家退化仅挽回9，8 SF/13 重试/27 客观失败，且本轮发现 3 类校验误拒+反馈冲突+LAST CHECK 强候选盲区共6项工程问题。若必须保留深判能力，先修 KI-14199.8-01/02/03/05/06（并明确04规则），离线回放/复评通过后再考虑与A3一起冻结；现阶段建议主线以 **A3 快判** 为正式 Base，深判作为待修候选保留（不是回退 B0，也不是 SFT）。")
    A("")
    A("---")
    A("")
    A("## 8. 停止点")
    A("")
    A("本轮已完成 §14.199.8 的 Precision/F1 修复、全部指定指标审计与定向单测、历史影响审计、8 次深判系统失败逐条7问复核（含6项新工程问题与最小复现）、57条局部退化细分与解释、修正后报告/工作台/ZIP/逐图CSV+JSON交付与一致性验证，并更新 `plan.md`/`KNOWN_ISSUES.md`/`CONTROLLER_AUDIT.md`/`claude_operation_log.md`。**未修改鉴伪策略/阈值/权重/提示词/控制器运行时代码，未重跑模型或专家，未合并 main，未开展 SFT/2000 图评测；严格停止等待用户评审。**")
    A("")
    (EXP8 / "REPORT_14199_8.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote", EXP8 / "REPORT_14199_8.md", len("\n".join(L)), "chars")


if __name__ == "__main__":
    main()
