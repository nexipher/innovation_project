# PIM 深判 — 6 对 EditBench 新样本

12 张 q95（6 对原图+编辑图）；Base Qwen deep；FIRST LOOK + LAST CHECK 开启；Arm A `probe+trufor`，Arm B `probe+trufor+pim`；PIM 只在模型自主选择时调用。

## 总体

| arm | 总体判 Fake | 局部分项正确 | 调用 | 耗时 |
|---|---:|---:|---:|---:|
| probe+trufor | 8/12 | 5/12 | 24 | 774.1 s |
| probe+trufor+pim | 8/12 | 5/12 | 24 | 812.6 s |

- PIM 实际调用 **0/12**：无。
- 局部结论变化 **1** 张；总体结论变化 **0** 张。
- 原图新增局部 Tampered 误报：无。
- 编辑图局部补回：无；局部丢失：无。

## 逐对

| pair | variant | TruFor verdict/local | PIM arm verdict/local | order | PIM | high | IoU | region |
|---|---|---|---|---|---:|---:|---:|---|
| eb_gen_025_dog | original | Fake/Not tampered | Fake/Not tampered | probe→trufor | N | — | — | — |
| eb_gen_025_dog | edited | Fake/Not tampered | Fake/Not tampered | probe→trufor | N | — | — | — |
| eb_gen_034_pangolin | original | Fake/Uncertain | Fake/Uncertain | trufor→probe | N | — | — | — |
| eb_gen_034_pangolin | edited | Real/Not tampered | Real/Not tampered | probe→trufor | N | — | — | — |
| eb_gen_050_bird | original | Real/Not tampered | Real/Not tampered | probe→trufor | N | — | — | — |
| eb_gen_050_bird | edited | Fake/Tampered | Fake/Tampered | probe→trufor | N | — | — | — |
| eb_gen_076_rodent | original | Fake/Not tampered | Fake/Not tampered | probe→trufor | N | — | — | — |
| eb_gen_076_rodent | edited | Fake/Not tampered | Fake/Not tampered | probe→trufor | N | — | — | — |
| eb_gen_102_cat | original | Real/Not tampered | Real/Not tampered | probe→trufor | N | — | — | — |
| eb_gen_102_cat | edited | Real/Not tampered | Real/Not tampered | probe→trufor | N | — | — | — |
| eb_gen_112_letter_style_real | original | Fake/Uncertain | Fake/Uncertain | probe→trufor | N | — | — | — |
| eb_gen_112_letter_style_real | edited | Fake/Not tampered | Fake/Uncertain | trufor→probe | N | — | — | — |

## PIM 调用与变化

- 本轮模型没有实际调用 PIM。

## 局部变化

- `eb_gen_112_letter_style_real__edited`：Not tampered → Uncertain。

## 总体变化

- 总体结论没有变化。

## 产物

- `trufor_arm/{records.json,run_meta.json,traces/}`；
- `pim_arm/{records.json,run_meta.json,traces/}`；
- `comparison/{per_image.csv,summary.json,report.md}`；
- 选样：`samples.json`；工具：`scripts/{build_pim_editbench6_holdout,run_pim_acceptance6,analyze_pim_editbench6}.py`。

## 边界

6 对开发样本，未参与本轮提示词/规则调整；EditBench 100 对留出集未动。PIM 无图级分数/置信图；未改阈值、对齐裁剪或开关默认值。
