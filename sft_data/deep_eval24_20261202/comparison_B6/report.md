# 旧 B + Not tampered 高响应复核：12 图对照

## 配置

- 起点：commit `489803c9` 的旧 B；独立 worktree `innovation_project_b6`。
- 唯一变量：深判 LAST CHECK 的 Not tampered 高响应复核。触发条件为局部 Not tampered、TruFor 图级分数 >=0.90、主要热区高响应像素平均可靠性 >=0.80；每会话最多一次。
- 工具池、证据包、专家阈值、PIM 选择规则、其他控制器逻辑、FIRST LOOK=false、LAST CHECK=true、aligned_pim 不变。
- 12 图：§14.51 的 5 对 10 图 + 旧 B 判成 Not tampered 的 Columbia 两张编辑图。旧 B 直接复用。

## 汇总

| 指标 | 旧 B | B6 |
|---|---:|---:|
| 整图正确 | 9 | 9 |
| 局部正确 | 8 | 7 |
| 总体正确 | 9 | 9 |
| 整图弃权 | 0 | 0 |
| 局部弃权 | 0 | 2 |
| 总体弃权 | 0 | 0 |
| 编辑图数 | 7 | 7 |
| 编辑局部正确 | 4 | 4 |
| 未编辑图数 | 5 | 5 |
| 未编辑局部正确 | 4 | 3 |
| 未编辑局部误报 | 1 | 1 |
| 编辑未定位 | 3 | 3 |
| 编辑 IoU（全部） | 0.389 | 0.389 |
| 编辑 IoU（有框） | 0.681 | 0.681 |
| 平均调用 | 2 | 2.083 |
| 平均耗时(s) | 67.431 | 66.664 |
| PIM 调用 | 0 | 1 |

- 触发：B6 **2/12** 图；触发后改为 Tampered 0 张、改为 Uncertain 0 张、维持 Not tampered 2 张；触发会话调用 PIM 1 次。

## 旧 B 判对的 4 张编辑图

| 样本 | 旧 B 局部 | B6 局部 | 保住 | 触发 | 旧/新调用 |
|---|---|---|---|---|---|
| AS 39457_0 | Tampered | Tampered | 是 | 否 | probe→trufor / probe→trufor |
| AS 39549_0 | Tampered | Tampered | 是 | 否 | probe→trufor / probe→trufor |
| EB 002_bird edit | Tampered | Tampered | 是 | 否 | probe→trufor / probe→trufor |
| EB 003_monkey edit | Tampered | Tampered | 是 | 否 | probe→trufor / probe→trufor |

## 39406_0 与两张 Columbia

| 样本 | 真值局部 | 旧 B（总/整/局） | B6（总/整/局） | 触发 | 触发后 | bbox/IoU |
|---|---|---|---|---|---|---|
| AS 39406_0 | Tampered | Real/Real/Not tampered | Real/Real/Not tampered | 是 | called | —/0.000 |
| COL kodakdcs330 sub01 | Tampered | Real/Real/Not tampered | Real/Real/Not tampered | 是 | concluded_without_new_measurement | —/0.000 |
| COL canonxt sub04 | Tampered | Real/Real/Not tampered | Real/Real/Uncertain | 否 | — | —/0.000 |

## 未编辑图

| 样本 | 旧 B（总/整/局） | B6（总/整/局） | 旧/新局部误报 | 触发 |
|---|---|---|---|---|
| AS 39406 auth | Real/Real/Not tampered | Real/Real/Not tampered | 否/否 | 否 |
| AS 39457 auth | Real/Real/Not tampered | Real/Real/Uncertain | 否/否 | 否 |
| AS 39549 auth | Real/Real/Not tampered | Real/Real/Not tampered | 否/否 | 否 |
| EB 002_bird orig | Fake/AI-generated/Not tampered | Fake/AI-generated/Not tampered | 否/否 | 否 |
| EB 003_monkey orig | Fake/Real/Tampered | Fake/Real/Tampered | 是/是 | 否 |

## 逐图

| 样本 | 真值（整/局） | 旧 B（总/整/局） | B6（总/整/局） | 触发 | 分数/可靠性 | 热区 | 旧/新调用 | 新 bbox/IoU |
|---|---|---|---|---|---|---|---|---|
| AS 39406 auth | Real/Not tampered | Real/Real/Not tampered | Real/Real/Not tampered | 否 | —/— | — | probe→trufor / probe→trufor | —/— |
| AS 39406_0 | Real/Tampered | Real/Real/Not tampered | Real/Real/Not tampered | 是 | 0.998/0.915 | [398, 318, 945, 1000] | probe→trufor / probe→trufor→pim | —/0.000 |
| AS 39457 auth | Real/Not tampered | Real/Real/Not tampered | Real/Real/Uncertain | 否 | —/— | — | probe→trufor / probe→trufor | —/— |
| AS 39457_0 | Real/Tampered | Fake/AI-generated/Tampered | Fake/AI-generated/Tampered | 否 | —/— | — | probe→trufor / probe→trufor | [7, 4, 1000, 812]/0.802 |
| AS 39549 auth | Real/Not tampered | Real/Real/Not tampered | Real/Real/Not tampered | 否 | —/— | — | probe→trufor / probe→trufor | —/— |
| AS 39549_0 | Real/Tampered | Fake/AI-generated/Tampered | Fake/AI-generated/Tampered | 否 | —/— | — | probe→trufor / probe→trufor | [0, 309, 1000, 1000]/0.828 |
| EB 002_bird orig | AI-generated/Not tampered | Fake/AI-generated/Not tampered | Fake/AI-generated/Not tampered | 否 | —/— | — | probe→trufor / probe→trufor | —/— |
| EB 002_bird edit | AI-generated/Tampered | Fake/AI-generated/Tampered | Fake/AI-generated/Tampered | 否 | —/— | — | probe→trufor / probe→trufor | [247, 573, 1000, 1000]/0.955 |
| EB 003_monkey orig | AI-generated/Not tampered | Fake/Real/Tampered | Fake/Real/Tampered | 否 | —/— | — | probe→trufor / probe→trufor | —/— |
| EB 003_monkey edit | AI-generated/Tampered | Fake/AI-generated/Tampered | Fake/AI-generated/Tampered | 否 | —/— | — | probe→trufor / probe→trufor | [690, 336, 1000, 1000]/0.138 |
| COL kodakdcs330 sub01 | Real/Tampered | Real/Real/Not tampered | Real/Real/Not tampered | 是 | 1.000/0.980 | [167, 62, 933, 585] | probe→trufor / probe→trufor | —/0.000 |
| COL canonxt sub04 | Real/Tampered | Real/Real/Not tampered | Real/Real/Uncertain | 否 | —/— | — | probe→trufor / probe→trufor | —/0.000 |
