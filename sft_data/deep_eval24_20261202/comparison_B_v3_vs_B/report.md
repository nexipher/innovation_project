# B_v3 自然解释 10 图对照

## 配置

- 5 对：AutoSplice 39406/39457/39549，EditBench 002_bird/003_monkey；每对 edited + unedited。
- 同一 Base Qwen、三专家、cache、FIRST LOOK=false、LAST CHECK=true、aligned_pim；旧 B/B_v2 直接复用。
- B_v3：解释要求改为 1–2 句自然语言，无固定标题/字段；控制器只做自然覆盖审计，不因结构缺失补写。提示中加入“自然解释只作用于对应热区”的限定。

## 汇总（10 图）

| 指标 | 旧 B | B_v2 | B_v3 |
|---|---:|---:|---:|
| 整图正确 | 7 | 7 | 7 |
| 局部正确 | 8 | 5 | 5 |
| 总体正确 | 9 | 8 | 8 |
| 局部弃权 | 0 | 4 | 4 |
| 编辑局部正确 | 4 | 1 | 1 |
| 未编辑局部误报 | 1 | 0 | 0 |
| 编辑未定位 | 1 | 4 | 4 |
| 编辑 IoU（全部） | 0.545 | 0.057 | 0.000 |
| 编辑 IoU（有框） | 0.681 | 0.285 | 0.000 |
| 平均调用 | 2 | 2 | 2.200 |
| 平均耗时(s) | 69.530 | 83.395 | 74.540 |
| PIM 调用 | 0 | 0 | 2 |
| 无框摘要 | 0 | 10 | 10 |
| 解释补写 | 0 | 2 | 0 |
| 自然解释审计通过 | 0 | 0 | 12 |

## 四个退步编辑图

| 样本 | 旧 B 局部 | B_v2 局部 | B_v3 局部 | B_v3 挽回 | 旧/B_v2/B_v3 调用 |
|---|---|---|---|---|---|
| AS 39457_0 | Tampered | Uncertain | Uncertain | 否 | probe→trufor / probe→trufor / probe→trufor |
| AS 39549_0 | Tampered | Uncertain | Uncertain | 否 | probe→trufor / probe→trufor / probe→trufor |
| EB 002_bird edit | Tampered | Uncertain | Uncertain | 否 | probe→trufor / probe→trufor / probe→trufor |
| EB 003_monkey edit | Tampered | Not tampered | Tampered | 是 | probe→trufor / probe→trufor / probe→trufor |

- `39406_0`：B_v2 Tampered，B_v3 Not tampered；未保持。
- 未编辑图局部误报：B 1/5，B_v2 0/5，B_v3 0/5。
- 编辑图未定位：B 1/5，B_v2 4/5，B_v3 4/5。
- 平均调用：B 2，B_v2 2，B_v3 2.200。

## 自然解释区域限定审计

| 样本 | 水印句/限定 | 自然边缘句/限定 | 固定标题 | 最终局部 |
|---|---:|---:|---|---|
| AS 39406 auth | 0/0 | 0/1 | 否 | Not tampered |
| AS 39406_0 | 0/0 | 0/0 | 否 | Not tampered |
| AS 39457 auth | 0/0 | 0/0 | 否 | Not tampered |
| AS 39457_0 | 0/0 | 0/0 | 否 | Uncertain |
| AS 39549 auth | 0/0 | 0/0 | 否 | Not tampered |
| AS 39549_0 | 0/0 | 0/0 | 否 | Uncertain |
| EB 002_bird orig | 0/1 | 0/0 | 否 | Not tampered |
| EB 002_bird edit | 0/0 | 0/0 | 否 | Uncertain |
| EB 003_monkey orig | 2/21 | 0/0 | 否 | Uncertain |
| EB 003_monkey edit | 7/40 | 0/0 | 否 | Tampered |

## 逐图

| 样本 | 真值 | 旧 B（总/整/局） | B_v2（总/整/局） | B_v3（总/整/局） | B/B_v2/B_v3 调用 | B_v3 补写 | B_v3 无框摘要 |
|---|---|---|---|---|---|---:|---|
| AS 39406 auth | Real/Not tampered | Real/Real/Not tampered | Real/Real/Not tampered | Real/Real/Not tampered | probe→trufor / probe→trufor / probe→trufor | 0 | 1/1 |
| AS 39406_0 | Real/Tampered | Real/Real/Not tampered | Fake/Real/Tampered | Real/Real/Not tampered | probe→trufor / probe→trufor / probe→trufor | 0 | 1/1 |
| AS 39457 auth | Real/Not tampered | Real/Real/Not tampered | Real/Real/Not tampered | Real/Real/Not tampered | probe→trufor / probe→trufor / probe→trufor→pim | 0 | 2/2 |
| AS 39457_0 | Real/Tampered | Fake/AI-generated/Tampered | Fake/AI-generated/Uncertain | Fake/AI-generated/Uncertain | probe→trufor / probe→trufor / probe→trufor | 0 | 1/1 |
| AS 39549 auth | Real/Not tampered | Real/Real/Not tampered | Real/Real/Not tampered | Real/Real/Not tampered | probe→trufor / probe→trufor / probe→trufor | 0 | 1/1 |
| AS 39549_0 | Real/Tampered | Fake/AI-generated/Tampered | Uncertain/Uncertain/Uncertain | Fake/AI-generated/Uncertain | probe→trufor / probe→trufor / probe→trufor | 0 | 1/1 |
| EB 002_bird orig | AI-generated/Not tampered | Fake/AI-generated/Not tampered | Fake/AI-generated/Not tampered | Fake/AI-generated/Not tampered | probe→trufor / probe→trufor / probe→trufor | 0 | 1/1 |
| EB 002_bird edit | AI-generated/Tampered | Fake/AI-generated/Tampered | Fake/AI-generated/Uncertain | Fake/AI-generated/Uncertain | probe→trufor / probe→trufor / probe→trufor | 0 | 1/1 |
| EB 003_monkey orig | AI-generated/Not tampered | Fake/Real/Tampered | Fake/AI-generated/Uncertain | Uncertain/Uncertain/Uncertain | probe→trufor / probe→trufor / probe→trufor→pim | 0 | 1/1 |
| EB 003_monkey edit | AI-generated/Tampered | Fake/AI-generated/Tampered | Real/Real/Not tampered | Fake/AI-generated/Tampered | probe→trufor / probe→trufor / probe→trufor | 0 | 0/0 |
