# §14.142 Base 200 图开发评测基线 — 数据来源与可追溯路径

本目录在 `main` 中保存**正式 Base 200 图开发评测基线**的评测脚本、最终修正统计（v2.1）、逐图对照、报告与文档；大体积原始 records/traces、专家阶段快照、输入图片/掩码和缓存不入 `main`，保留在原实验分支。

## 1. 正式基线与版本

- 正式基线：§14.142 七组 A–G、锁定 200 图、无重跑；统计口径 `v2.1_corrected_ba`，schema `base200_seven_group_14142_v2_1_ba_fixed/1`。
- 基线完成与统计修正提交（实验分支）：`acfa1aba`（v1 完整结果）、`6d2cd25e`（v2 统计修正）、`fc30a6d8`（v2.1 Balanced Accuracy 统一 + 正式基线定型）。
- 数据集 manifest：`sft_data/base200_full_comparison_14142_20261216/samples_200.json`（sha256 `1801031be2e1adbec25791d515ab97c206bcb782e7aed012ee197b34eb25c284`；同 `samples_200.csv`、`run_config.json`）。
- 历史锁定来源：分支 `exp/base200-baseline-20261208` commit `3d684271`；原始 manifest `sft_data/five_dataset_200_20261208/samples_200.json`（同样本，sha256 相同）。

## 2. 原始实验分支与提交

- 分支：`codex/base200-full-comparison`
- 原始数据提交：`fc30a6d8`（完整七组 records、traces、专家测量与阶段快照均在该提交及更早实验提交中；本文件所在后续提交仅补充数据来源说明与文档，不改变原始数据）。
- 原实验分支与全部历史提交保留，无 PR；`main` 合并只保留下列小体积交付物并移除大体积路径。

## 3. 原始数据路径（保留于 `codex/base200-full-comparison`，不入 `main`）

所有路径相对仓库根目录；通过实验分支/worktree 读取：

```bash
# 示例：在单独 worktree 中检出原实验分支
git worktree add /root/autodl-tmp/innovation_project_base200_raw_14142 fc30a6d8 --detach
```

- `sft_data/base200_full_comparison_14142_20261216/batch1/` … `batch4/`：每批 50 图的 `experts/`（PROBE/TruFor/PIM 原始输出与测量）、`D_fixed_dual/`、`E_fixed_triple/`、`F_fast/`、`G_auto_deep/` 的 `records.jsonl/records.json`、`traces/`（完整对话/控制器事件/工具调用/原始 MLLM 输出）、`run_meta` 与 `comparison/`。
- `sft_data/base200_full_comparison_14142_20261216/analysis/`：分阶段快照（含 `final/`、`final_corrected/` 与各批进度对照；`main` 只保留最终根目录汇总，不保留大体积快照）。
- `sft_data/base200_full_comparison_14142_20261216/reference_14112/`：§14.112 历史 200 图对照参考（小体积副本亦随 main 保留）。
- `sft_data/five_dataset_200_20261208/inputs/`：匿名输入图片与离线真值/掩码文件（A–G 共用；真值与掩码仅离线评分，不入模型/专家提示）。
- `sft_data/base200_full_comparison_14142_20261216/cache/`：fresh 专家缓存（未入库，仅原机器实验工作区；可重新生成，诊断使用已保存到 `batch*/` 与 traces 的测量结果）。
- 运行日志与断点状态见实验分支目录内 `run.log`、`progress_state.json`（本次保留于实验分支；根目录另有小体积 `PROGRESS.md`）。

## 4. 保留于 `main` 的交付物与旧版对照

- 评测脚本：`scripts/eval200_14142_common.py`、`scripts/run_experts200_14142.py`、`scripts/run_agent200_14142.py`、`scripts/run_base200_14142.py`、`scripts/analyze_base200_14142.py`（v2.1）、`scripts/analyze_base200_14142_v1.py`（旧 v1 分析脚本归档）。
- 最终修正版统计与报告：`sft_data/base200_full_comparison_14142_20261216/{summary.json,per_image.csv,per_image.json,report.md,analysis.md,cases.md,v1_v2_diff.md,v1_v2_diff.json,PROGRESS.md,run_config.json,samples_200.json,samples_200.csv}`。
- 小体积旧版统计对照：`legacy_v1_14142/`（v1 统计/报告/分析与 v1 脚本；大体积 `legacy_final/`、`per_image.json` 属实验分支原始快照）与 `legacy_v2_pre_ba_14142/`（BA 统一前的 v2 统计/报告/差异表；大体积 `per_image.json` 属实验分支）。
- 原始数据与逐图结论追溯方式：按 `per_image.csv/json` 的样本 ID、`batch*/*/traces` 的 trace 路径和 `summary.json` 中的统计字段，到原实验分支工作树核对原始对话、专家测量与控制器反馈。

## 5. 说明

- 本基线的 200 张图片仅用于评测与离线诊断，不进入 SFT；真值与掩码不提供给模型或专家推理。
- `main` 不包含原始 traces、专家缓存、输入图片/掩码和阶段快照；如需复核或开展 §14.143 诊断，使用第 2–3 节的原实验分支提交与路径。
