# 旧 B vs 多区域候选 B：新 24 图

## 配置

- oldB：commit `489803c9` 旧 B；candidateB：独立 worktree `innovation_project_b7`。
- 两臂同一 Base Qwen、三专家、cache、FIRST LOOK=false、LAST CHECK=true、aligned_pim；都从原图自主深判。
- 24 图：AutoSplice/Columbia/EditBench 各 4 编辑 + 4 未编辑；AutoSplice/EditBench 同源配对，Columbia 官方无同源配对。
- 候选：TruFor/PIM 已生成 map 的 `map>=0.5` 连通区域，rank = mean(response) * sqrt(area fraction)；两专家同时返回时按 mask IoU>=0.20 贪心合并，合并区并集、分数取高者，保留独有区域；只投递前 3 个。
- 候选定位命中阈值：候选 bbox 与编辑 mask bbox IoU >= 0.10。

## 汇总

| 指标 | oldB | candidateB |
|---|---:|---:|
| 整图正确 | 20 | 18 |
| 局部正确 | 14 | 14 |
| 总体正确 | 17 | 18 |
| 局部弃权 | 5 | 5 |
| 编辑局部正确 | 3 | 4 |
| 未编辑局部误报 | 0 | 0 |
| 编辑未定位 | 9 | 8 |
| 编辑 IoU（全部） | 0.170 | 0.163 |
| 编辑 IoU（有框） | 0.679 | 0.490 |
| 平均调用 | 2 | 1.958 |
| 平均耗时(s) | 71.237 | 58.707 |
| PIM 调用 | 1 | 1 |

- 候选投递：candidateB 12/12 编辑图有候选列表；编辑图 top1/top2/top3 命中 **9/9/9**（12 张编辑图）。
- Qwen 编辑局部检出（Tampered）：candidateB 4/12；总体 Fake：7/12。
- 候选已命中但 Qwen 局部仍漏检：**5** 张；总体仍漏检：**4** 张。
- 候选本身没覆盖编辑区（top3 全不命中）：**3** 张。
- 模型引用候选编号：**2/24** 张（编辑图 1/12）；引用候选 bbox 数字：7/24（编辑图 5/12，数字全命中为宽松审计）。
- PIM 调用：1；其中补出 TruFor 未覆盖编辑区：**1** 张。

## 前 3 候选命中（编辑图）

| 样本 | 候选数 | c1/c2/c3 IoU | top1 | top2 | top3 | Qwen 局部 | Qwen 总体 | 引用编号/bbox | 标记 |
|---|---:|---|---|---|---|---|---|---|---|
| AS 39436_1 | 1 | 0.946 | 是 | 是 | 是 | Not tampered | Real | 否/是 | 候选命中但局部漏检；候选命中但总体漏检 |
| AS 39460_1 | 3 | 0.035/0.009/0.003 | 否 | 否 | 否 | Not tampered | Fake | 否/否 | 候选未覆盖 |
| AS 39553_0 | 3 | 0.644/0.000/0.000 | 是 | 是 | 是 | Tampered | Fake | 否/是 | — |
| AS 39576_1 | 2 | 0.659/0.001 | 是 | 是 | 是 | Uncertain | Uncertain | 否/否 | 候选命中但局部漏检；候选命中但总体漏检 |
| COL sub_01 edit | 3 | 0.583/0.000/0.001 | 是 | 是 | 是 | Tampered | Fake | 否/是 | — |
| COL sub_03 edit | 3 | 0.000/0.000/0.000 | 否 | 否 | 否 | Not tampered | Real | 否/否 | 候选未覆盖 |
| COL sub_05 edit | 3 | 0.299/0.473/0.001 | 是 | 是 | 是 | Tampered | Fake | 否/是 | — |
| COL sub_06 edit | 1 | 0.301 | 是 | 是 | 是 | Not tampered | Real | 否/否 | 候选命中但局部漏检；候选命中但总体漏检 |
| EB 004_cat edit | 3 | 0.402/0.075/0.044 | 是 | 是 | 是 | Not tampered | Uncertain | 否/否 | 候选命中但局部漏检；候选命中但总体漏检 |
| EB 005_pig edit | 3 | 0.611/0.000/0.000 | 是 | 是 | 是 | Uncertain | Fake | 否/否 | 候选命中但局部漏检 |
| EB 006_cat edit | 3 | 0.000/0.004/0.000 | 否 | 否 | 否 | Uncertain | Fake | 是/否 | 候选未覆盖 |
| EB 007_horse edit | 3 | 0.260/0.123/0.000 | 是 | 是 | 是 | Tampered | Fake | 否/是 | — |

## 逐图（全部 24）

| 样本 | 真值（整/局） | oldB（总/整/局） | candidateB（总/整/局） | 候选 top1/2/3 | 候选 IoU c1/c2/c3 | PIM 补区 | 旧/新调用 | 旧/新耗时(s) |
|---|---|---|---|---|---|---|---:|---:|
| AS 39436_1 | Real/Tampered | Real/Real/Not tampered | Real/Real/Not tampered | 是/是/是 | 0.946 | — | probe→trufor / probe→trufor | 86.69/79.67 |
| AS 39436 auth | Real/Not tampered | Real/Real/Not tampered | Real/Real/Not tampered | 否/否/否 | — | — | probe→trufor / probe→trufor | 54.38/45.51 |
| AS 39460_1 | Real/Tampered | Fake/AI-generated/Not tampered | Fake/AI-generated/Not tampered | 否/否/否 | 0.035/0.009/0.003 | — | probe→trufor / probe→trufor | 75.64/70.82 |
| AS 39460 auth | Real/Not tampered | Real/Real/Not tampered | Real/Real/Not tampered | 否/否/否 | — | — | probe→trufor / probe→trufor | 57.59/50.5 |
| AS 39553_0 | Real/Tampered | Fake/AI-generated/Tampered | Fake/AI-generated/Tampered | 是/是/是 | 0.644/0.000/0.000 | — | probe→trufor / probe→trufor | 75.6/51.22 |
| AS 39553 auth | Real/Not tampered | Uncertain/Real/Uncertain | Uncertain/Real/Uncertain | 否/否/否 | — | — | probe→trufor / probe→trufor | 75.12/73.32 |
| AS 39576_1 | Real/Tampered | Uncertain/Uncertain/Uncertain | Uncertain/Uncertain/Uncertain | 是/是/是 | 0.659/0.001 | — | probe→trufor / probe→trufor | 109.73/89.75 |
| AS 39576 auth | Real/Not tampered | Real/Real/Not tampered | Real/Real/Not tampered | 否/否/否 | — | — | probe→trufor / probe→trufor | 73.33/45.9 |
| COL sub_01 edit | Real/Tampered | Fake/Real/Tampered | Fake/Uncertain/Tampered | 是/是/是 | 0.583/0.000/0.001 | — | trufor→probe / trufor | 67.63/34.89 |
| COL sub_03 edit | Real/Tampered | Real/Real/Not tampered | Real/Real/Not tampered | 否/否/否 | 0.000/0.000/0.000 | — | probe→trufor / probe→trufor | 56.11/49.1 |
| COL sub_05 edit | Real/Tampered | Uncertain/Real/Uncertain | Fake/Uncertain/Tampered | 是/是/是 | 0.299/0.473/0.001 | 是(0.080) | pim→probe / pim→trufor | 108.3/52.12 |
| COL sub_06 edit | Real/Tampered | Real/Real/Not tampered | Real/Real/Not tampered | 是/是/是 | 0.301 | — | probe→trufor / probe→trufor | 56.17/50.07 |
| COL 02_sub_01 auth | Real/Not tampered | Real/Real/Not tampered | Real/Real/Not tampered | 否/否/否 | — | — | probe→trufor / probe→trufor | 49.85/43.79 |
| COL 02_sub_03 auth | Real/Not tampered | Real/Real/Not tampered | Real/Real/Not tampered | 否/否/否 | — | — | probe→trufor / probe→trufor | 55.58/47.53 |
| COL 02_sub_04 auth | Real/Not tampered | Real/Real/Not tampered | Real/Real/Not tampered | 否/否/否 | — | — | probe→trufor / probe→trufor | 56.85/48.65 |
| COL 02_sub_06 auth | Real/Not tampered | Real/Real/Not tampered | Real/Real/Not tampered | 否/否/否 | — | — | probe→trufor / probe→trufor | 53.04/47.09 |
| EB 004_cat orig | AI-generated/Not tampered | Fake/AI-generated/Not tampered | Fake/AI-generated/Not tampered | 否/否/否 | — | — | probe→trufor / probe→trufor | 67.13/59.44 |
| EB 004_cat edit | AI-generated/Tampered | Uncertain/Uncertain/Not tampered | Uncertain/Uncertain/Not tampered | 是/是/是 | 0.402/0.075/0.044 | — | probe→trufor / probe→trufor | 88.2/80.42 |
| EB 005_pig orig | AI-generated/Not tampered | Fake/AI-generated/Not tampered | Fake/AI-generated/Uncertain | 否/否/否 | — | — | probe→trufor / probe→trufor | 96.1/83.43 |
| EB 005_pig edit | AI-generated/Tampered | Fake/AI-generated/Uncertain | Fake/AI-generated/Uncertain | 是/是/是 | 0.611/0.000/0.000 | — | probe→trufor / probe→trufor | 85.11/79.46 |
| EB 006_cat orig | AI-generated/Not tampered | Fake/AI-generated/Not tampered | Fake/AI-generated/Not tampered | 否/否/否 | — | — | probe→trufor / probe→trufor | 61.74/53.46 |
| EB 006_cat edit | AI-generated/Tampered | Fake/AI-generated/Uncertain | Fake/AI-generated/Uncertain | 否/否/否 | 0.000/0.004/0.000 | — | probe→trufor / probe→trufor | 58.87/52.92 |
| EB 007_horse orig | AI-generated/Not tampered | Fake/AI-generated/Not tampered | Fake/AI-generated/Not tampered | 否/否/否 | — | — | probe→trufor / probe→trufor | 69.66/59.13 |
| EB 007_horse edit | AI-generated/Tampered | Fake/AI-generated/Tampered | Fake/AI-generated/Tampered | 是/是/是 | 0.260/0.123/0.000 | — | probe→trufor / probe→trufor | 71.28/60.78 |
