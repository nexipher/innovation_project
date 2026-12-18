# §14.148 自主调查与 PIM 调用必要性离线分析

- 分支：`codex/deep-investigation-state`；基线 §14.147（`9af31122`）；生成时间：2026-12-18T19:59:26。
- 边界：只离线读取已有代码、§14.147 16 张 C traces/records、§14.146 B records、§14.141 A baseline/full60、§14.142 200 图结果与 samples 真值；不修改运行时代码/提示词/控制器，不重新运行模型，不训练，不合并 main。
- 真值：全部从 `samples_16.json` / `samples_60.json` / `samples_200.json` 读取；§14.147/§14.141 records 的 `local_manipulation` 已被最终预测覆盖，不作真值。
- 坐标约定：`bbox_normalized_1000 = [y0,x0,y1,x1]`（与 §14.146/§14.147 分析脚本 mask_bbox/raster_bbox_iou 一致）。

## 关键结果

- 16/16 C 最终调用 probe+trufor+pim（48 次有效测量，2 次重复跳过，4 次格式重试）；PIM 11/16 首裁前主动、5/16 LAST CHECK 后；首调 15 PROBE / 1 TruFor / 0 PIM；16/16 首轮 Suspected Region: none。
- 首调合理性（仅首轮原图+模型输出）：明确局部异常 4 张，其中 3 张仍首调 PROBE（51724 authentic、024 edited、3aac），1 张首调 TruFor 合理（columbia sub19，未给区域）；8 张无具体局部疑点/整图语义异常，PROBE 合理。
- PIM 必要性（调用前、隐藏返回与真值）：A=5、B=5、C=5、D=1、E=0（明确必要仅 5/16）。
- PIM 贡献（调用后实际观测）：1=3、2=4、3=6、4=1、5=2（有效增益 3/16；用后无有效新增 4/16；低必要无增益 6/16；致误判 1/16；有效未采纳 2/16）。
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
