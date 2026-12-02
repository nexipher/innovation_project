# 旧 B + 深判局部结案规则：10 图对照

## 配置

- 起点：commit `489803c9` 的旧 B 运行时；独立 worktree `innovation_project_b5`。
- 唯一变量：深判 `JOINT_RULE_10` 的局部结案标准；工具池、证据包、阈值、PIM 选择规则、控制器、FIRST LOOK/LAST CHECK 不变。
- 5 对：AS 39406/39457/39549，EB002_bird/003_monkey；旧 B 10 图复用。
- 同 Base Qwen、三专家、cache、FIRST LOOK=false、LAST CHECK=true、aligned_pim。

## 汇总

| 指标 | 旧 B | B5 |
|---|---:|---:|
| 整图正确 | 7 | 6 |
| 局部正确 | 8 | 6 |
| 总体正确 | 9 | 6 |
| 局部弃权 | 0 | 4 |
| 编辑局部正确 | 4 | 2 |
| 未编辑局部误报 | 1 | 0 |
| 编辑未定位 | 1 | 4 |
| 编辑 IoU（全部） | 0.545 | 0.068 |
| 编辑 IoU（有框） | 0.681 | 0.342 |
| 平均调用 | 2 | 2.100 |
| 平均耗时(s) | 69.530 | 88.034 |
| PIM 调用 | 0 | 1 |
| 引用高响应区 bbox | 7 | 4 |
| 定性提可靠性 | 10 | 10 |
| 可靠性限定到同区 | 10 | 10 |
| 提到边界/纹理/过渡 | 9 | 10 |
| 边界/纹理限定到同区 | 6 | 4 |
| 提到水印 | 3 | 3 |
| 提到自然边缘/纹理 | 2 | 2 |
| 提到压缩 | 8 | 9 |
| 提到高响应/热点 | 10 | 10 |
| 高响应区/编辑 mask IoU | 0.601 | 0.478 |
| 高响应区内 mask 覆盖率 | 0.538 | 0.450 |

## 旧 B 判对的 4 张编辑图

| 样本 | 旧 B 局部 | B5 局部 | 保住 | 旧/新调用 |
|---|---|---|---|---|
| AS 39457_0 | Tampered | Uncertain | 否 | probe→trufor / probe→trufor |
| AS 39549_0 | Tampered | Tampered | 是 | probe→trufor / probe→trufor |
| EB 002_bird edit | Tampered | Tampered | 是 | probe→trufor / probe→trufor→pim |
| EB 003_monkey edit | Tampered | Uncertain | 否 | probe→trufor / probe→trufor |

- `39406_0`：旧 B Not tampered → B5 Uncertain；未改对。
- 未编辑局部误报：旧 1/5，新 0/5。

## 逐图

| 样本 | 真值（整/局） | 旧 B（总/整/局） | B5（总/整/局） | 旧/新调用 | 旧/新耗时(s) | 引用区/可靠性定性 | 边界词 | 水印词 |
|---|---|---|---|---|---:|---|---|---|
| AS 39406 auth | Real/Not tampered | Real/Real/Not tampered | Real/Real/Not tampered | probe→trufor / probe→trufor | 49.63/83.77 | 是/是 | 边界,边缘,纹理,过渡 | — |
| AS 39406_0 | Real/Tampered | Real/Real/Not tampered | Uncertain/Real/Uncertain | probe→trufor / probe→trufor | 90.37/99.67 | 是/是 | 边缘,纹理,过渡 | — |
| AS 39457 auth | Real/Not tampered | Real/Real/Not tampered | Real/Real/Not tampered | probe→trufor / probe→trufor | 50.01/83.29 | 否/是 | 边缘,纹理,过渡 | — |
| AS 39457_0 | Real/Tampered | Fake/AI-generated/Tampered | Fake/AI-generated/Uncertain | probe→trufor / probe→trufor | 59.59/49.73 | 否/是 | 边缘,纹理,过渡,拼接 | — |
| AS 39549 auth | Real/Not tampered | Real/Real/Not tampered | Uncertain/Real/Uncertain | probe→trufor / probe→trufor | 59.63/81.26 | 是/是 | 边缘,纹理,拼接 | — |
| AS 39549_0 | Real/Tampered | Fake/AI-generated/Tampered | Fake/AI-generated/Tampered | probe→trufor / probe→trufor | 61.19/136.21 | 否/是 | 边缘,纹理 | — |
| EB 002_bird orig | AI-generated/Not tampered | Fake/AI-generated/Not tampered | Fake/AI-generated/Not tampered | probe→trufor / probe→trufor | 62.59/106.85 | 否/是 | 边缘,纹理,过渡 | 水印,Imagen |
| EB 002_bird edit | AI-generated/Tampered | Fake/AI-generated/Tampered | Fake/AI-generated/Tampered | probe→trufor / probe→trufor→pim | 80.34/86.99 | 是/是 | 纹理 | — |
| EB 003_monkey orig | AI-generated/Not tampered | Fake/Real/Tampered | Real/Real/Not tampered | probe→trufor / probe→trufor | 99.9/58.61 | 否/是 | 边缘 | 水印,Imagen |
| EB 003_monkey edit | AI-generated/Tampered | Fake/AI-generated/Tampered | Uncertain/Uncertain/Uncertain | probe→trufor / probe→trufor | 82.05/93.96 | 否/是 | 不一致 | 水印,Imagen |
