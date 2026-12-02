# 旧 B + 仅 TruFor 无框热区摘要：10 图对照

## 配置

- 起点：commit `489803c9` 的旧 B 运行时；只改 TruFor 模型可见证据包。
- 5 对：AS 39406/39457/39549，EB002_bird/003_monkey；旧 B 10 图复用。
- 同 Base Qwen、三专家、cache、FIRST LOOK=false、LAST CHECK=true、aligned_pim；旧 B 提示词/控制器结案/PIM 投递/工具策略不变。

## 汇总

| 指标 | 旧 B | 旧 B + TruFor 摘要 |
|---|---:|---:|
| 整图正确 | 7 | 7 |
| 局部正确 | 8 | 5 |
| 总体正确 | 9 | 9 |
| 局部弃权 | 0 | 3 |
| 编辑局部正确 | 4 | 1 |
| 未编辑局部误报 | 1 | 1 |
| 编辑未定位 | 1 | 4 |
| 编辑 IoU（全部） | 0.545 | 0.142 |
| 编辑 IoU（有框） | 0.681 | 0.713 |
| 平均调用 | 2 | 2 |
| 平均耗时(s) | 69.530 | 63.713 |
| PIM 调用 | 0 | 0 |
| 无框 TruFor 调用 | 10 | 10 |
| 收到 TruFor 摘要 | 0 | 10 |
| 引用热区位置 | 0 | 8 |
| 引用热区可靠性 | 0 | 6 |

## 旧 B 判对的 4 张编辑图

| 样本 | 旧 B 局部 | 新局部 | 保住 | 旧/新调用 |
|---|---|---|---|---|
| AS 39457_0 | Tampered | Tampered | 是 | probe→trufor / probe→trufor |
| AS 39549_0 | Tampered | Uncertain | 否 | probe→trufor / probe→trufor |
| EB 002_bird edit | Tampered | Uncertain | 否 | probe→trufor / probe→trufor |
| EB 003_monkey edit | Tampered | Uncertain | 否 | probe→trufor / probe→trufor |

- `39406_0`：旧 B Not tampered → 新 Not tampered；未改对。
- 未编辑局部误报：旧 1/5，新 1/5。
- 编辑未定位：旧 1/5，新 4/5；IoU 全部/有框：旧 0.545/0.681，新 0.142/0.713。

## 摘要投递与引用

| 样本 | 无框 TruFor/摘要 | 引用区域 | 引用可靠性 |
|---|---:|---|---|
| AS 39406 auth | 1/1 | 是 | 是 |
| AS 39406_0 | 1/1 | 是 | 是 |
| AS 39457 auth | 1/1 | 是 | 是 |
| AS 39457_0 | 1/1 | 是 | 否 |
| AS 39549 auth | 1/1 | 是 | 是 |
| AS 39549_0 | 1/1 | 是 | 否 |
| EB 002_bird orig | 1/1 | 是 | 是 |
| EB 002_bird edit | 1/1 | 否 | 否 |
| EB 003_monkey orig | 1/1 | 是 | 否 |
| EB 003_monkey edit | 1/1 | 否 | 是 |

## 逐图

| 样本 | 真值（整/局） | 旧 B（总/整/局） | 新（总/整/局） | 旧/新调用 | 旧/新耗时(s) | 摘要 | 引用区/可靠性 |
|---|---|---|---|---|---:|---|---|
| AS 39406 auth | Real/Not tampered | Real/Real/Not tampered | Real/Real/Not tampered | probe→trufor / probe→trufor | 49.63/77.07 | 1/1 | 是/是 |
| AS 39406_0 | Real/Tampered | Real/Real/Not tampered | Real/Real/Not tampered | probe→trufor / probe→trufor | 90.37/55.83 | 1/1 | 是/是 |
| AS 39457 auth | Real/Not tampered | Real/Real/Not tampered | Real/Real/Not tampered | probe→trufor / probe→trufor | 50.01/47.04 | 1/1 | 是/是 |
| AS 39457_0 | Real/Tampered | Fake/AI-generated/Tampered | Fake/AI-generated/Tampered | probe→trufor / probe→trufor | 59.59/54.2 | 1/1 | 是/否 |
| AS 39549 auth | Real/Not tampered | Real/Real/Not tampered | Real/Real/Not tampered | probe→trufor / probe→trufor | 59.63/53.48 | 1/1 | 是/是 |
| AS 39549_0 | Real/Tampered | Fake/AI-generated/Tampered | Fake/AI-generated/Uncertain | probe→trufor / probe→trufor | 61.19/53.54 | 1/1 | 是/否 |
| EB 002_bird orig | AI-generated/Not tampered | Fake/AI-generated/Not tampered | Fake/AI-generated/Not tampered | probe→trufor / probe→trufor | 62.59/55.55 | 1/1 | 是/是 |
| EB 002_bird edit | AI-generated/Tampered | Fake/AI-generated/Tampered | Fake/AI-generated/Uncertain | probe→trufor / probe→trufor | 80.34/69.01 | 1/1 | 否/否 |
| EB 003_monkey orig | AI-generated/Not tampered | Fake/Real/Tampered | Fake/Real/Tampered | probe→trufor / probe→trufor | 99.9/103.99 | 1/1 | 是/否 |
| EB 003_monkey edit | AI-generated/Tampered | Fake/AI-generated/Tampered | Fake/AI-generated/Uncertain | probe→trufor / probe→trufor | 82.05/67.42 | 1/1 | 否/是 |
