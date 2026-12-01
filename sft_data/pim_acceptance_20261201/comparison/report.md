# PIM 深判验收 — EditBench 041 / 088 / 015

6 张 q95（3 对原图+编辑图）；Base Qwen deep；FIRST LOOK + LAST CHECK 开启；Arm A `probe+trufor`，Arm B `probe+trufor+pim`。PIM 只在模型自主选择时调用。

## 总体

| arm | 总体判 Fake | 局部分项正确 | 调用 | 耗时 |
|---|---:|---:|---:|---:|
| probe+trufor | 4/6 | 2/6 | 12 | 420.6 s |
| probe+trufor+pim | 3/6 | 2/6 | 11 | 415.8 s |

- PIM 实际调用 **0/6**：无。
- 局部结论变化 **0** 张；总体结论变化 **1** 张。
- 原图新增局部 Tampered 误报：无。
- 编辑图局部补回：无；局部丢失：无。

## 逐对

| pair | variant | TruFor verdict (whole/local) | PIM arm verdict (whole/local) | order (PIM arm) | PIM called | PIM high | PIM IoU | regional |
|---|---|---|---|---|---:|---:|---:|---|
| eb_gen_041_letter_style_real | original | Fake (AI-generated/Uncertain) | Fake (AI-generated/Uncertain) | trufor→probe | N | — | — | — |
| eb_gen_041_letter_style_real | edited | Fake (AI-generated/Uncertain) | Uncertain (Uncertain/Uncertain) | trufor | N | — | — | — |
| eb_gen_088_letter_style_real | original | Real (Real/Not tampered) | Real (Real/Not tampered) | probe→trufor | N | — | — | — |
| eb_gen_088_letter_style_real | edited | Real (Real/Not tampered) | Real (Real/Not tampered) | probe→trufor | N | — | — | — |
| eb_gen_015_sawfish | original | Fake (AI-generated/Uncertain) | Fake (AI-generated/Uncertain) | probe→trufor | N | — | — | — |
| eb_gen_015_sawfish | edited | Fake (AI-generated/Tampered) | Fake (AI-generated/Tampered) | probe→trufor | N | — | — | — |

## PIM 调用与局部变化

- 本轮模型没有实际调用 PIM；Arm B 与 Arm A 的差异仅来自 prompt 里多了一个可选工具。
- 逐条 trace 显示，模型在 041、088、015 都以“TruFor 已测量/足够，PIM 非必需”为由跳过；PIM 的“文字/水印低置信区域应复核”提示没有改变它的工具选择。
- 唯一总体变化是 041 edited：TruFor 组 Fake，PIM 组改为 Uncertain；这不是 PIM 证据带来的改判，而是模型没有调用 PIM、只调用 TruFor 后把整图维度留成 Uncertain。

## LAST CHECK

- Arm A 触发 6/6；Arm B 触发 5/6。

## 解释与建议

- PIM 适配器本身已跑通：官方权重 strict load；单张 041 edited 的 PIM 高响应面积 0.1050，与既有 `pim_new15` 结果一致；mock 管线可生成 original+anomaly 两栏证据，且 token 明确 `score_available=False`、无图级分数。
- 但 Base Qwen 在这 6 个 session 中没有选择 PIM。原因是模型把 TruFor 的一次局部测量当作已经覆盖局部问题，并把水印/文字区域解释为水印而非编辑。
- 因而本轮不能声称 PIM 提供了新的 Agent 证据，也不能据此估计 PIM 的误报；PIM 在 041/088/015 的离线潜力仍只能引用既有独立评测（§14.12：IoU 0.421/0.500/0.620）。
- 建议不要默认把 PIM 接入深判；若继续，应先做“第二位局部专家”选择策略的小批对照（例如 LAST CHECK 明确要求复核文字/水印区域），并重新验收。

## 产物

- `trufor_arm/{records.json,run_meta.json,traces/}`；
- `pim_arm/{records.json,run_meta.json,traces/}`；
- `comparison/{per_image.csv,summary.json,report.md}`；
- 工具：`scripts/{build_pim_acceptance6,run_pim_acceptance6,analyze_pim_acceptance6}.py`。

## 边界

只验收 3 对 EditBench 案例，样本量小；PIM 无图级分数、无置信图，局部判断仍由模型结合原图作出。
