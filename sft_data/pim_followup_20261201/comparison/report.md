# PIM 第二位局部专家 — 3 图回归

Base Qwen deep，FIRST LOOK + LAST CHECK 开启；三专家池 probe+trufor+pim；与 §14.29 的 probe+trufor 结果逐图比较。

| sample | 基线 verdict/local | PIM arm verdict/local | order | PIM called | PIM high | PIM IoU | region |
|---|---|---|---|---|---:|---:|---:|---|
| `eb_gen_041_letter_style_real__edited` | Fake/Uncertain | Uncertain/Uncertain | trufor→pim | Y | 0.10500717163085938 | 0.514765 | [387, 606, 1000, 1000] |
| `eb_gen_088_letter_style_real__edited` | Real/Not tampered | Real/Not tampered | probe→trufor | N | — | 0.0 | — |
| `eb_gen_015_sawfish__original` | Fake/Uncertain | Fake/Uncertain | probe→trufor | N | — | — | — |

- PIM 实际调用 **1/3**：eb_gen_041_letter_style_real__edited。
- 局部结论变化 **0** 张；总体结论变化 **1** 张。
- 总体判 Fake：基线 2/3，PIM arm 1/3；局部分项正确：基线 0/3，PIM arm 0/3。
- `eb_gen_041_letter_style_real__edited`：LAST CHECK `[{'kind': 'pim_review', 'candidate': 'Uncertain', 'after': 'called', 'called_tool': 'pim', 'called_expert': None}]`；PIM high 0.10500717163085938, IoU 0.514765, region [387, 606, 1000, 1000], source `anomaly_region`。
- `eb_gen_088_letter_style_real__edited`：LAST CHECK `[{'kind': 'closing_gap', 'candidate': 'Uncertain', 'after': 'called', 'called_tool': None, 'called_expert': 'trufor_expert'}]`；PIM high None, IoU 0.0, region None, source `None`。
- `eb_gen_015_sawfish__original`：LAST CHECK `[{'kind': 'coverage_review', 'candidate': 'Fake', 'after': 'called', 'called_tool': 'trufor', 'called_expert': None}, {'kind': 'pim_review', 'candidate': 'Fake', 'after': 'concluded_without_new_measurement', 'called_tool': None, 'called_expert': None}]`；PIM high None, IoU None, region None, source `None`。

## 重点结论

- **041 edited**：模型先指出右下角蓝色 M，TruFor 在该处可靠性低；LAST CHECK 触发 PIM 复核，PIM 高响应落在 M 区域（high 0.1050，IoU 0.5148，region [387,606,1000,1000]）。模型调用后仍因 PIM 无置信图/图级分数而保留局部 Uncertain；总体从 Fake 变为 Uncertain。复核发生了，但没有改变局部结论。
- **088 edited**：模型没有把该图局部判为可疑（local Not tampered），未触发 PIM；仍为 Real/Not tampered，局部漏检未改善。
- **015 原图**：LAST CHECK 的 PIM 复核被触发，但模型以“现有证据足够”跳过，PIM 未调用；局部保持 Uncertain，没有把水印误判为 Tampered。

## 产物

- `pim_arm/{records.json,run_meta.json,traces/}`；
- `comparison/{per_image.csv,summary.json,report.md}`。

## 边界

3 张回归样本；PIM 无图级分数/置信图；未改阈值、对齐裁剪或开关默认值。
