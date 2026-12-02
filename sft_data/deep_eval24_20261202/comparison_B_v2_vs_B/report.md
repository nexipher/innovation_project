# 新版 B（证据摘要 + 深判解释）与旧 B 逐图对照

## 配置

- 同一 24 张锁定样本、同一 Base Qwen、同一三专家工具池、同一 cache。
- 旧 B：`aligned_pim` 证据、LAST CHECK=true；无本地无框摘要、无强制解释。
- 新 B：`aligned_pim`、LAST CHECK=true；补 TruFor/PIM 证据摘要、PIM 同区域 TruFor 对照、深判先解释再动作。

## 汇总

| 指标 | 旧 B | 新 B |
|---|---:|---:|
| 整图正确 | 16 | 15 |
| 局部正确 | 14 | 14 |
| 总体正确 | 18 | 17 |
| 局部弃权 | 6 | 7 |
| 编辑图局部正确 | 6 | 3 |
| 未编辑图局部误报 | 1 | 0 |
| 编辑图无定位框 | 6 | 9 |
| 编辑图 IoU 均值（全编辑） | 0.383 | 0.189 |
| 编辑图 IoU 均值（有框） | 0.766 | 0.754 |
| 平均调用 | 2 | 2 |
| 平均耗时(s) | 70.630 | 74.892 |
| PIM 调用 | 2 | 2 |
| 结案一致性检查 | 8 | 3 |
| 无框局部调用 | 25 | 25 |
| 无框调用收到摘要 | 0 | 25 |
| 解释补写次数 | 0 | 4 |
| 触发补写的会话 | 0 | 4 |
| 补写后仍不齐 | 0 | 0 |

旧 B 中局部判错的编辑图共 6 张；新 B 挽回 1 张。

正确性翻转：

- 整图：由错转对 1 张（editbench__eb_gen_003_monkey__original）；由对转错 2 张（columbia__canonxt_kodakdcs330_sub_04__spliced, editbench__eb_gen_003_monkey__edited）。
- 局部：由错转对 4 张（autosplice__39406__0__q95, columbia__kodakdcs330_02_sub_01__authentic, editbench__eb_gen_000_cat__original, editbench__eb_gen_001_dog__original）；由对转错 4 张（autosplice__39457__0__q95, autosplice__39549__0__q95, editbench__eb_gen_002_bird__edited, editbench__eb_gen_003_monkey__edited）。
- 总体：由错转对 1 张（autosplice__39406__0__q95）；由对转错 2 张（autosplice__39549__0__q95, editbench__eb_gen_003_monkey__edited）。

## 按数据集（局部/总体/整图正确）

| 数据集 | 旧 B | 新 B |
|---|---|---|
| AutoSplice | 6/6/4 | 5/6/4 |
| Columbia | 5/6/7 | 6/6/6 |
| EditBench | 3/6/5 | 3/5/5 |

## 实际调用顺序

| 顺序 | 旧 B | 新 B |
|---|---:|---:|
| pim→trufor | 0 | 1 |
| probe→pim | 1 | 0 |
| probe→trufor | 21 | 21 |
| probe→trufor→pim | 1 | 1 |
| trufor | 1 | 1 |

## 原漏检编辑图逐图

| 样本 | 数据集 | 真值 | 旧 B 局部 | 新 B 局部 | 挽回 | 旧调用 | 新调用 |
|---|---|---|---|---|---|---|---|
| autosplice__39406__0__q95 | AutoSplice | Tampered | Not tampered | Tampered | 是 | probe→trufor | probe→trufor |
| autosplice__39446__0__q95 | AutoSplice | Tampered | Uncertain | Uncertain | 否 | probe→trufor→pim | probe→trufor |
| columbia__canong3_kodakdcs330_sub_01__spliced | Columbia | Tampered | Not tampered | Not tampered | 否 | probe→trufor | probe→trufor |
| columbia__nikond70_canonxt_sub_04__spliced | Columbia | Tampered | Not tampered | Uncertain | 否 | probe→trufor | probe→trufor→pim |
| editbench__eb_gen_000_cat__edited | EditBench | Tampered | Uncertain | Uncertain | 否 | probe→trufor | probe→trufor |
| editbench__eb_gen_001_dog__edited | EditBench | Tampered | Uncertain | Not tampered | 否 | probe→trufor | probe→trufor |

## 逐图状态

| 样本 | 编辑 | 旧 B（总/整/局） | 新 B（总/整/局） | 旧调用 | 新调用 | 解释补写 | 无框摘要 |
|---|---|---|---|---|---|---:|---|
| autosplice__39406__0__q95 | 是 | Real/Real/Not tampered | Fake/Real/Tampered | probe→trufor | probe→trufor | 0 | 1/1 |
| autosplice__39406__authentic__q95 | 否 | Real/Real/Not tampered | Real/Real/Not tampered | probe→trufor | probe→trufor | 0 | 1/1 |
| autosplice__39446__0__q95 | 是 | Fake/AI-generated/Uncertain | Fake/AI-generated/Uncertain | probe→trufor→pim | probe→trufor | 0 | 1/1 |
| autosplice__39446__authentic__q95 | 否 | Fake/AI-generated/Not tampered | Fake/AI-generated/Not tampered | probe→trufor | probe→trufor | 0 | 1/1 |
| autosplice__39457__0__q95 | 是 | Fake/AI-generated/Tampered | Fake/AI-generated/Uncertain | probe→trufor | probe→trufor | 0 | 1/1 |
| autosplice__39457__authentic__q95 | 否 | Real/Real/Not tampered | Real/Real/Not tampered | probe→trufor | probe→trufor | 1 | 1/1 |
| autosplice__39549__0__q95 | 是 | Fake/AI-generated/Tampered | Uncertain/Uncertain/Uncertain | probe→trufor | probe→trufor | 0 | 1/1 |
| autosplice__39549__authentic__q95 | 否 | Real/Real/Not tampered | Real/Real/Not tampered | probe→trufor | probe→trufor | 0 | 1/1 |
| columbia__canong3_canonxt_sub_02__spliced | 是 | Fake/Uncertain/Tampered | Fake/Uncertain/Tampered | trufor | pim→trufor | 0 | 1/1 |
| columbia__canong3_kodakdcs330_sub_01__spliced | 是 | Real/Real/Not tampered | Real/Real/Not tampered | probe→trufor | probe→trufor | 0 | 1/1 |
| columbia__canonxt_kodakdcs330_sub_04__spliced | 是 | Fake/Real/Tampered | Fake/Uncertain/Tampered | probe→pim | trufor | 0 | 1/1 |
| columbia__nikond70_canonxt_sub_04__spliced | 是 | Real/Real/Not tampered | Real/Real/Uncertain | probe→trufor | probe→trufor→pim | 1 | 2/2 |
| columbia__canong3_02_sub_02__authentic | 否 | Real/Real/Not tampered | Real/Real/Not tampered | probe→trufor | probe→trufor | 0 | 1/1 |
| columbia__canonxt_02_sub_01__authentic | 否 | Real/Real/Not tampered | Real/Real/Not tampered | probe→trufor | probe→trufor | 0 | 1/1 |
| columbia__nikond70_05_sub_02__authentic | 否 | Real/Real/Not tampered | Real/Real/Not tampered | probe→trufor | probe→trufor | 1 | 1/1 |
| columbia__kodakdcs330_02_sub_01__authentic | 否 | Real/Real/Uncertain | Real/Real/Not tampered | probe→trufor | probe→trufor | 0 | 1/1 |
| editbench__eb_gen_000_cat__original | 否 | Fake/AI-generated/Uncertain | Fake/AI-generated/Not tampered | probe→trufor | probe→trufor | 0 | 1/1 |
| editbench__eb_gen_000_cat__edited | 是 | Fake/AI-generated/Uncertain | Fake/AI-generated/Uncertain | probe→trufor | probe→trufor | 0 | 1/1 |
| editbench__eb_gen_001_dog__original | 否 | Uncertain/Uncertain/Uncertain | Real/Real/Not tampered | probe→trufor | probe→trufor | 0 | 1/1 |
| editbench__eb_gen_001_dog__edited | 是 | Uncertain/Uncertain/Uncertain | Real/Real/Not tampered | probe→trufor | probe→trufor | 0 | 1/1 |
| editbench__eb_gen_002_bird__original | 否 | Fake/AI-generated/Not tampered | Fake/AI-generated/Not tampered | probe→trufor | probe→trufor | 0 | 1/1 |
| editbench__eb_gen_002_bird__edited | 是 | Fake/AI-generated/Tampered | Fake/AI-generated/Uncertain | probe→trufor | probe→trufor | 0 | 1/1 |
| editbench__eb_gen_003_monkey__original | 否 | Fake/Real/Tampered | Fake/AI-generated/Uncertain | probe→trufor | probe→trufor | 1 | 1/1 |
| editbench__eb_gen_003_monkey__edited | 是 | Fake/AI-generated/Tampered | Real/Real/Not tampered | probe→trufor | probe→trufor | 0 | 1/1 |
