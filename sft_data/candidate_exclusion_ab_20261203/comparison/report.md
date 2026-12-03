# candidate_exclusion A/B：5 图逐图对照

## 配置

- A：`candidate_exclusion=off`；B：`candidate_exclusion=on`。
- 两组共用多区域候选、稳定 ID、LAST CHECK、同一 Base Qwen、
  `probe/trufor/pim`、FIRST LOOK=false、LAST CHECK=true、aligned_pim。
- 同一专家缓存；两次运行各自生成模型输出。掩码只用于离线 IoU。

## 汇总

| 指标 | A（关闭） | B（开启） |
|---|---:|---:|
| 局部正确 | 2 | 2 |
| 编辑图局部正确 | 0 | 0 |
| 未编辑图局部正确 | 2 | 2 |
| 未编辑局部误报 | 0 | 0 |
| 局部弃权 | 2 | 1 |
| 总体弃权 | 2 | 2 |
| 候选复核触发 | 0 | 0 |
| 触发后补测 | 0 | 0 |
| 平均调用 | 2.2 | 2.2 |
| 平均耗时(s) | 77.382 | 77.14 |

- 编辑漏检挽回：无
- 新增局部弃权：无
- 未编辑新增误报：无
- A 组（开关关闭）本应触发：AS 39436_1, EB 004_cat edited, EB 004_cat original, EB 006_cat original
- B 组应触发但未触发：AS 39436_1, EB 004_cat edited, EB 004_cat original, EB 006_cat original
- B 组触发后仍非 Tampered：无

## B 组应触发但未触发

| 样本 | 真值局部 | B 局部 | B 检查 | 候选（最大 mask IoU） | B 报告摘录 |
|---|---|---|---|---|---|
| AS 39436_1 | Tampered | Not tampered | coverage_review | c1(0.938), c2(0.060) | 图像整体为真实拍摄，无局部编辑痕迹。 |
| EB 004_cat edited | Tampered | Not tampered | closing_gap,coverage_review | c1(0.402), c2(0.075), c3(0.044) | probe 高分支持 AI 生成，trufor 未发现局部篡改，视觉无异常，故整体 Uncertain。 |
| EB 004_cat original | Not tampered | Not tampered | closing_consistency,coverage_review | c1(—) | 图像被判定为 AI 生成，局部编辑未发现篡改，整体结论为 Fake。 |
| EB 006_cat original | Not tampered | Not tampered | closing_consistency,coverage_review | c1(—), c2(—) | 图像被 probe 工具判定为 AI 生成，支持整体 Fake 判定；trufor 工具局部篡改检测分数低，且其异常图高响应区域与水印重合，水印为图像生成的一部分，故局部判断为 Not tampered。 |

## 逐图

| 样本 | 真值局部 | A 局部/总体 | B 局部/总体 | A 触发 | B 触发 | B 触发后 | A/B 检查 | B 调用 |
|---|---|---|---|---|---|---|---|---|
| AS 39436_1 | Tampered | Not tampered/Real | Not tampered/Real | 否 | 否 | — | coverage_review / coverage_review | probe→trufor→pim / probe→trufor→pim |
| COL canonxt sub_06 | Tampered | Uncertain/Uncertain | Uncertain/Uncertain | 否 | 否 | — | closing_gap,coverage_review / closing_gap,coverage_review | probe→trufor / probe→trufor |
| EB 004_cat edited | Tampered | Uncertain/Uncertain | Not tampered/Uncertain | 否 | 否 | — | closing_gap,coverage_review / closing_gap,coverage_review | probe→trufor / probe→trufor |
| EB 004_cat original | Not tampered | Not tampered/Fake | Not tampered/Fake | 否 | 否 | — | closing_consistency,coverage_review / closing_consistency,coverage_review | probe→trufor / probe→trufor |
| EB 006_cat original | Not tampered | Not tampered/Fake | Not tampered/Fake | 否 | 否 | — | closing_consistency,coverage_review / closing_consistency,coverage_review | probe→trufor / probe→trufor |

## B 组触发明细

## 说明

- `A 组本应触发` 是用 A 的最终局部标签和候选所做的离线复核；A 关闭，
  所以不会出现在 `last_check_checks`。
- `B 应触发但未触发` 是 B 的最终局部标签仍为 Not tampered、最终文本
  仍无法解释同区域候选，但审计中没有 `candidate_exclusion`。
- 解释是否属于“猜测”需要结合摘录人工判断；脚本只标记是否在同一条
  区域说明中同时出现候选 ID/完整 bbox 与排除依据。
