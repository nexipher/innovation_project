# §14.142 正式 Base 200 图七组横向评测报告（统计修正版 v2.1 · BA统一口径）

- 生成时间：2026-12-17T12:49:46
- 范围：batch 1..4，scope=200/200；统计版本：`v2.1_corrected_ba`；**离线重算，未重新推理**；原始 records/traces/专家测量未改动。
- 旧版统计：`legacy_v1_14142/`；原始运行：2026-12-16 13:09:22 CST 启动，2026-12-17 08:44:50 CST 断点续跑，11:05:54 CST 全部200×7完成，0记录失败。
- 环境：NVIDIA GeForce RTX 4080 SUPER, 32760 MiB, 29548 MiB, 2684 MiB
- 运行时/记录失败：0；协议校验失败/无可解析裁决：3 例（E组3例，详见§1.3）；主动弃权仅计有效Uncertain。
- 口径核心修正：①无效裁决/无可解析/运行失败三分独立，无效裁决计总分母、不计正确/不计主动弃权；②五数据集独立表含实际分子分母与N/A；③PROBE总体真假+整图AI生成来源分列；TruFor图级异常分数判定与异常图定位分离；PIM map>=0.5仅称“存在高响应区域”、无正式局部裁决；④统一定位主分母=全部60编辑图，missing/invalid IoU=0；⑤自主调用按控制器事件+trace事件重分类，区分模型自主/复核建议后自选/显式纠错要求/固定程序/重复跳过/实际执行/不可靠区分；⑥Balanced Accuracy统一口径：正负类召回率均以对应真值全部样本为分母（总体TPR/120、TNR/80；局部TPR/60、TNR/140），主动弃权/协议失败/运行失败保留在分母中，确定答案准确率与覆盖率继续单列。

## 1. 无效裁决/协议校验失败与决策结果拆解

### 1.1 总体决策结果拆解（总分母200）

| 组 | n | 正确 | 总体错误 | 主动弃权 | 协议校验失败 | 运行失败 | 准确率(正确/n) | 确定准确率(正确/(正确+错误)) | 有效覆盖率((正确+错误)/n) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A PROBE 单专家 | 200 | 147 | 53 | 0 | 0 | 0 | 0.7350 | 0.7350 | 1.0000 |
| B TruFor 单专家 | — | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| C PIM 单专家 | — | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| D 固定双专家深判 | 200 | 161 | 30 | 9 | 0 | 0 | 0.8050 | 0.8429 | 0.9550 |
| E 固定三专家深判 | 200 | 153 | 42 | 2 | 3 | 0 | 0.7650 | 0.7846 | 0.9750 |
| F 自主快判 | 200 | 160 | 24 | 16 | 0 | 0 | 0.8000 | 0.8696 | 0.9200 |
| G 自主深判 | 200 | 150 | 25 | 25 | 0 | 0 | 0.7500 | 0.8571 | 0.8750 |

### 1.2 局部决策结果拆解（总分母200）

| 组 | 局部决策类型 | n | 局部正确 | 局部错误 | 主动弃权 | 协议校验失败 | 运行失败 | 局部准确率(正确/n) | 确定准确率/覆盖率 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A PROBE 单专家 | N/A | — | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| B TruFor 单专家 | TruFor 图级异常分数>=0.5 判定 | 200 | 163 | 37 | 0 | 0 | 0 | 0.8150 | 0.8150/1.0000 |
| C PIM 单专家 | PIM高响应非正式裁决(N/A) | — | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| D 固定双专家深判 | Agent 最终 local_manipulation | 200 | 150 | 34 | 16 | 0 | 0 | 0.7500 | 0.8152/0.9200 |
| E 固定三专家深判 | Agent 最终 local_manipulation | 200 | 132 | 49 | 16 | 3 | 0 | 0.6600 | 0.7293/0.9050 |
| F 自主快判 | N/A | — | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| G 自主深判 | Agent 最终 local_manipulation | 200 | 125 | 24 | 51 | 0 | 0 | 0.6250 | 0.8389/0.7450 |

### 1.3 协议校验失败/无可解析/运行失败明细（原始输出保留）

| 组 | 样本ID | 数据集 | 真值(总体/局部) | 原始verdict | 原始local | 失败原因 | 详情 | 计分处理 |
|---|---|---|---|---|---|---|---|---|
| E 固定三专家深判 | `eb_gen_048_cat__original` | EditBench | Fake/Not tampered | Uncertain | None | no_parseable_conclusion | no_parseable_conclusion | 计入200分母；不计正确/不计有效错误/不计主动弃权，计协议校验失败 |
| E 固定三专家深判 | `genimage__Real__c1fd7045-df08-401c-826d-0d3705a2bec6__q95` | GenImage | Real/Not tampered | Real | Tampered | verdict_validation_failed | turn=6 status=failed reason=budget_exhausted candidate=Real/Tampered | 计入200分母；不计正确/不计有效错误/不计主动弃权，计协议校验失败 |
| E 固定三专家深判 | `eb_gen_057_ostrich__edited` | EditBench | Fake/Tampered | Real | Tampered | verdict_validation_failed | turn=5 status=correcting reason=local_tampered_overall_not_fake candidate=Real/Tampered; turn=6 status=failed reason=budget_exhausted candidate=Real/Tampered | 计入200分母；不计正确/不计有效错误/不计主动弃权，计协议校验失败 |

运行失败：0 例；上表3例均为E组无效裁决（2 verdict_validation_failed + 1 no_parseable_conclusion），原始输出与raw suspicious_regions保留于records/traces；无效裁决不计正确也不计模型主动弃权。另：G组 `eb_gen_073_dog__edited` 虽 halting_reason=budget_exhausted，但 verdict_status=model_concluded、verdict_validation=pass、model_abstained=True，为有效 Uncertain，按主动弃权计（计入G总体/局部主动弃权，不计协议失败）。

### 1.4 总体 P/R/F1/BA（有效裁决口径，分母明细）

| 组 | TP(Fake正确) | FP(真图误报) | FN(真Fake未检出) | TN(真图有效正确) | 精度 | 召回 | F1 | BA | 分母说明 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| A PROBE 单专家 | 75 | 8 | 45 | 72 | 0.9036 | 0.6250 | 0.7389 | 0.7625 | 精度TP/(TP+FP)；TPR=TP/120(全部Fake真值)；TNR=TN/80(全部Real真值；主动弃权/协议失败/运行失败留分母) |
| D 固定双专家深判 | 97 | 13 | 23 | 64 | 0.8818 | 0.8083 | 0.8435 | 0.8042 | 精度TP/(TP+FP)；TPR=TP/120(全部Fake真值)；TNR=TN/80(全部Real真值；主动弃权/协议失败/运行失败留分母) |
| E 固定三专家深判 | 102 | 28 | 18 | 51 | 0.7846 | 0.8500 | 0.8160 | 0.7437 | 精度TP/(TP+FP)；TPR=TP/120(全部Fake真值)；TNR=TN/80(全部Real真值；主动弃权/协议失败/运行失败留分母) |
| F 自主快判 | 95 | 10 | 25 | 65 | 0.9048 | 0.7917 | 0.8444 | 0.8021 | 精度TP/(TP+FP)；TPR=TP/120(全部Fake真值)；TNR=TN/80(全部Real真值；主动弃权/协议失败/运行失败留分母) |
| G 自主深判 | 94 | 9 | 26 | 56 | 0.9126 | 0.7833 | 0.8430 | 0.7417 | 精度TP/(TP+FP)；TPR=TP/120(全部Fake真值)；TNR=TN/80(全部Real真值；主动弃权/协议失败/运行失败留分母) |

### 1.5 局部 P/R/F1/BA（有效局部裁决口径，分母明细）

| 组 | 局部决策类型 | TP | FP | FN | TN | 精度 | 召回 | F1 | BA | 分母说明 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| B TruFor 单专家 | TruFor 图级异常分数>=0.5 判定 | 39 | 16 | 21 | 124 | 0.7091 | 0.6500 | 0.6783 | 0.7679 | 精度TP/(TP+FP)；TPR=TP/60(全部编辑真值；主动弃权/协议失败/运行失败留分母)；TNR=TN/140(全部未编辑真值；主动弃权/协议失败/运行失败留分母)；TN=有效Not tampered |
| D 固定双专家深判 | Agent 最终 local_manipulation | 34 | 12 | 26 | 116 | 0.7391 | 0.5667 | 0.6415 | 0.6976 | 精度TP/(TP+FP)；TPR=TP/60(全部编辑真值；主动弃权/协议失败/运行失败留分母)；TNR=TN/140(全部未编辑真值；主动弃权/协议失败/运行失败留分母)；TN=有效Not tampered |
| E 固定三专家深判 | Agent 最终 local_manipulation | 43 | 38 | 17 | 89 | 0.5309 | 0.7167 | 0.6099 | 0.6762 | 精度TP/(TP+FP)；TPR=TP/60(全部编辑真值；主动弃权/协议失败/运行失败留分母)；TNR=TN/140(全部未编辑真值；主动弃权/协议失败/运行失败留分母)；TN=有效Not tampered |
| G 自主深判 | Agent 最终 local_manipulation | 33 | 11 | 27 | 92 | 0.7500 | 0.5500 | 0.6346 | 0.6036 | 精度TP/(TP+FP)；TPR=TP/60(全部编辑真值；主动弃权/协议失败/运行失败留分母)；TNR=TN/140(全部未编辑真值；主动弃权/协议失败/运行失败留分母)；TN=有效Not tampered |

> C PIM无正式局部篡改裁决，局部F1/最终Tampered指标均为N/A；其map>=0.5仅称“存在高响应区域”，见§2.3。

## 2. 单专家与PIM修正口径

### 2.1 A PROBE：图级总体真假 vs 整图AI生成来源检测（分列）

| 评价目标 | 真值定义 | n_pos/n_neg | TP | FP | FN | TN | 准确率 | 精度 | 召回 | F1 | BA | AUROC/AP |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 总体真假（原任务口径） | Fake(120)/Real(80) | 120/80 | 75 | 8 | 45 | 72 | 0.7350 | 0.9036 | 0.6250 | 0.7389 | 0.7625 | 0.8142/0.8905 |
| 整图AI生成来源检测（单列） | whole_image_generation AI-generated(80)/Real(120) | 80/120 | 61 | 22 | 19 | 98 | 0.7950 | 0.7349 | 0.7625 | 0.7485 | 0.7896 | 0.8900/0.8155 |

| 来源子类（whole_image_generation/局部） | n | 预测AI-generated | 判对 | 准确率 |
|---|---:|---:|---:|---:|
| pure_generated | 60 | 50 | 50 | 0.8333 |
| generated_base_edited | 20 | 11 | 11 | 0.5500 |
| real_base_edited | 40 | 14 | 26 | 0.6500 |
| real_original | 80 | 8 | 72 | 0.9000 |

- PROBE分数分布（全部）：均值0.4201、中位0.1982、P10/P25/P75/P90=0.0003/0.0024/0.9371/0.9989；Fake分布均值0.6161，Real分布均值0.1260。
- 说明：总体真假口径把40张真实底图编辑(real-base edited)记作Fake；整图AI生成来源仅把60纯生成+20生成底图再编辑记作AI-generated(80)，把80原真图+40真实底图编辑记作Real(120)。两表分开，避免混同。

### 2.2 B TruFor：图级异常分数判定 vs 异常图定位（分开统计）

| 部分 | 评价 | 数值/分母 | 说明 |
|---|---|---|---|
| 图级异常分数判定 | 对local_manipulation真值(score>=0.5判阳性) | TP=39/60, FP=16/140, FN=21/60, TN=124/140, 准确率=163/200 (0.8150), P/R/F1=0.709/0.650/0.678, BA=0.768 | 有效错误=37/200，主动弃权N/A(确定性分数阈值)，协议失败/运行失败0 |
| 异常图定位能力 | map>=0.5候选框bbox IoU>=0.1 | 命中=54/60；编辑图map高响应=60/60，未编辑=132/140 | 全60编辑图IoU bbox/mask=0.5037/0.4445 (n=60)；非空区域n=60 IoU=0.5037/0.4445 |

**B TruFor按数据集响应强度/可靠性/定位**

| 数据集 | 编辑n/未编辑n | 编辑/未编辑显著高响应样本数 | 编辑/未编辑map高响应数 | 编辑/未编辑高响应面积fraction均值 | 编辑/未编辑峰值均值 | 编辑/未编辑高响应可靠性均值 | 定位命中/编辑n |
|---|---:|---:|---:|---:|---:|---:|---:|
| GenImage | 0/40 | 0/34 | 0/34 | N/A/0.0524 | N/A/0.820 | N/A/0.5167 | 0/0 |
| MNW | 0/40 | 0/39 | 0/39 | N/A/0.0645 | N/A/0.948 | N/A/0.4030 | 0/0 |
| AutoSplice | 20/20 | 20/19 | 20/19 | 0.1622/0.0234 | 0.925/0.772 | 0.5945/0.5459 | 16/20 |
| Columbia | 20/20 | 20/20 | 20/20 | 0.3723/0.0685 | 1.000/0.921 | 0.8500/0.4425 | 20/20 |
| EditBench | 20/20 | 20/20 | 20/20 | 0.1182/0.1080 | 0.972/0.981 | 0.4973/0.5006 | 18/20 |

注：B图级异常分数判定与异常图定位不是同一指标；异常图高响应/可靠性数字仅按§14.112专家响应/可靠性定义展示，不替代人工裁决。

### 2.3 C PIM：存在高响应区域（map>=0.5，非正式篡改裁决，非总体真伪分数）

| 范围 | 编辑n | 编辑高响应覆盖 | 未编辑n | 未编辑高响应比例 | 高响应面积fraction均值(编辑/未编辑) | 峰值均值(编辑/未编辑) | 定位命中/编辑n | 全部编辑IoU bbox/mask (zero,n=60) | 非空区域IoU bbox/mask (n) |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| 全部200 | 60 | 59/60 (0.983) | 140 | 121/140 (0.864) | 0.1703/0.0642 | 0.951/0.813 | 49/60 (0.817) | 0.5054/0.4405 | 0.5140/0.4479 (n=59) |
| GenImage | 0 | N/A | 40 | 31/40 (0.775) | N/A/0.0676 | N/A/0.782 | N/A | N/A/N/A | N/A/N/A (n=0) |
| MNW | 0 | N/A | 40 | 36/40 (0.900) | N/A/0.0602 | N/A/0.835 | N/A | N/A/N/A | N/A/N/A (n=0) |
| AutoSplice | 20 | 19/20 (0.950) | 20 | 16/20 (0.800) | 0.2029/0.0622 | 0.921/0.706 | 17/20 (0.850) | 0.5348/0.4579 | 0.5629/0.4820 (n=19) |
| Columbia | 20 | 20/20 (1.000) | 20 | 18/20 (0.900) | 0.2053/0.0463 | 0.978/0.789 | 18/20 (0.900) | 0.6240/0.5322 | 0.6240/0.5322 (n=20) |
| EditBench | 20 | 20/20 (1.000) | 20 | 20/20 (1.000) | 0.1026/0.0854 | 0.954/0.959 | 14/20 (0.700) | 0.3576/0.3313 | 0.3576/0.3313 (n=20) |

注：PIM无原生图级分数，不把异常图峰值当作总体真实性分数；map>=0.5只命名为“存在高响应区域”，不解释为正式局部Tampered裁决、不参与C的局部F1/最终Tampered子集。编辑/未编辑高响应覆盖仅是异常响应统计；高响应面积指map>=0.5像素占全图比例fraction；定位命中=map>=0.5候选框bbox IoU>=0.1。GenImage/MNW编辑n=0，编辑列N/A。

## 3. 五数据集独立统计表（全部标分子/分母，不适用标N/A）

### 3.1 表1：五数据集各组总体统计（独立重算；全部标实际分子/分母）

| 数据集 | 组 | n | 总体正确 | 准确率 | Fake检出 | Real判对 | 真图误报 | 主动弃权 | 协议校验失败 | 运行失败 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| GenImage | A PROBE 单专家 | 40 | 40/40 | 40/40 (1.0000) | 20/20 (1.000) | 20/20 (1.000) | 0/20 (0.000) | 0/40 | 0/40 | 0/40 |
| GenImage | B TruFor 单专家 | 40 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| GenImage | C PIM 单专家 | 40 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| GenImage | D 固定双专家深判 | 40 | 37/40 | 37/40 (0.9250) | 20/20 (1.000) | 17/20 (0.850) | 2/20 (0.100) | 1/40 | 0/40 | 0/40 |
| GenImage | E 固定三专家深判 | 40 | 32/40 | 32/40 (0.8000) | 20/20 (1.000) | 12/20 (0.600) | 7/20 (0.350) | 0/40 | 1/40 | 0/40 |
| GenImage | F 自主快判 | 40 | 38/40 | 38/40 (0.9500) | 20/20 (1.000) | 18/20 (0.900) | 1/20 (0.050) | 1/40 | 0/40 | 0/40 |
| GenImage | G 自主深判 | 40 | 35/40 | 35/40 (0.8750) | 20/20 (1.000) | 15/20 (0.750) | 3/20 (0.150) | 2/40 | 0/40 | 0/40 |
| MNW | A PROBE 单专家 | 40 | 38/40 | 38/40 (0.9500) | 18/20 (0.900) | 20/20 (1.000) | 0/20 (0.000) | 0/40 | 0/40 | 0/40 |
| MNW | B TruFor 单专家 | 40 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| MNW | C PIM 单专家 | 40 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| MNW | D 固定双专家深判 | 40 | 37/40 | 37/40 (0.9250) | 18/20 (0.900) | 19/20 (0.950) | 0/20 (0.000) | 2/40 | 0/40 | 0/40 |
| MNW | E 固定三专家深判 | 40 | 36/40 | 36/40 (0.9000) | 19/20 (0.950) | 17/20 (0.850) | 3/20 (0.150) | 0/40 | 0/40 | 0/40 |
| MNW | F 自主快判 | 40 | 36/40 | 36/40 (0.9000) | 18/20 (0.900) | 18/20 (0.900) | 0/20 (0.000) | 2/40 | 0/40 | 0/40 |
| MNW | G 自主深判 | 40 | 34/40 | 34/40 (0.8500) | 18/20 (0.900) | 16/20 (0.800) | 0/20 (0.000) | 5/40 | 0/40 | 0/40 |
| AutoSplice | A PROBE 单专家 | 40 | 30/40 | 30/40 (0.7500) | 14/20 (0.700) | 16/20 (0.800) | 4/20 (0.200) | 0/40 | 0/40 | 0/40 |
| AutoSplice | B TruFor 单专家 | 40 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| AutoSplice | C PIM 单专家 | 40 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| AutoSplice | D 固定双专家深判 | 40 | 32/40 | 32/40 (0.8000) | 18/20 (0.900) | 14/20 (0.700) | 6/20 (0.300) | 1/40 | 0/40 | 0/40 |
| AutoSplice | E 固定三专家深判 | 40 | 29/40 | 29/40 (0.7250) | 18/20 (0.900) | 11/20 (0.550) | 9/20 (0.450) | 1/40 | 0/40 | 0/40 |
| AutoSplice | F 自主快判 | 40 | 32/40 | 32/40 (0.8000) | 18/20 (0.900) | 14/20 (0.700) | 5/20 (0.250) | 1/40 | 0/40 | 0/40 |
| AutoSplice | G 自主深判 | 40 | 28/40 | 28/40 (0.7000) | 17/20 (0.850) | 11/20 (0.550) | 4/20 (0.200) | 5/40 | 0/40 | 0/40 |
| Columbia | A PROBE 单专家 | 40 | 16/40 | 16/40 (0.4000) | 0/20 (0.000) | 16/20 (0.800) | 4/20 (0.200) | 0/40 | 0/40 | 0/40 |
| Columbia | B TruFor 单专家 | 40 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| Columbia | C PIM 单专家 | 40 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| Columbia | D 固定双专家深判 | 40 | 32/40 | 32/40 (0.8000) | 18/20 (0.900) | 14/20 (0.700) | 5/20 (0.250) | 2/40 | 0/40 | 0/40 |
| Columbia | E 固定三专家深判 | 40 | 30/40 | 30/40 (0.7500) | 19/20 (0.950) | 11/20 (0.550) | 9/20 (0.450) | 0/40 | 0/40 | 0/40 |
| Columbia | F 自主快判 | 40 | 30/40 | 30/40 (0.7500) | 15/20 (0.750) | 15/20 (0.750) | 4/20 (0.200) | 2/40 | 0/40 | 0/40 |
| Columbia | G 自主深判 | 40 | 31/40 | 31/40 (0.7750) | 17/20 (0.850) | 14/20 (0.700) | 2/20 (0.100) | 4/40 | 0/40 | 0/40 |
| EditBench | A PROBE 单专家 | 40 | 23/40 | 23/40 (0.5750) | 23/40 (0.575) | N/A | N/A | 0/40 | 0/40 | 0/40 |
| EditBench | B TruFor 单专家 | 40 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| EditBench | C PIM 单专家 | 40 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| EditBench | D 固定双专家深判 | 40 | 23/40 | 23/40 (0.5750) | 23/40 (0.575) | N/A | N/A | 3/40 | 0/40 | 0/40 |
| EditBench | E 固定三专家深判 | 40 | 26/40 | 26/40 (0.6500) | 26/40 (0.650) | N/A | N/A | 1/40 | 2/40 | 0/40 |
| EditBench | F 自主快判 | 40 | 24/40 | 24/40 (0.6000) | 24/40 (0.600) | N/A | N/A | 10/40 | 0/40 | 0/40 |
| EditBench | G 自主深判 | 40 | 22/40 | 22/40 (0.5500) | 22/40 (0.550) | N/A | N/A | 9/40 | 0/40 | 0/40 |

注：B/C 无总体真伪裁决，总体列 N/A；主动弃权仅计有效 Uncertain；协议校验失败含 verdict_validation_failed/no_parseable_conclusion；运行失败计缺失/异常记录。

### 3.2 表2：五数据集各组局部检测、未编辑局部FP、局部弃权与局部F1

| 数据集 | 组 | 局部决策类型 | 编辑n | 未编辑n | 局部检出/阳性 | 未编辑局部FP | 局部弃权(编辑) | 局部弃权(全部) | 局部F1 (TP/FP/FN) |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| GenImage | A PROBE 单专家 | N/A（无局部裁决） | 0 | 40 | N/A | N/A | N/A | N/A | N/A |
| GenImage | B TruFor 单专家 | TruFor 图级异常分数>=0.5 判定 | 0 | 40 | N/A | 6/40 (0.150) | N/A | 0/40 (0.000) | N/A |
| GenImage | C PIM 单专家 | N/A（PIM 高响应非正式裁决，见2.3/高响应表） | 0 | 40 | N/A | N/A | N/A | N/A | N/A |
| GenImage | D 固定双专家深判 | Agent 最终 local_manipulation | 0 | 40 | N/A | 5/40 (0.125) | N/A | 2/40 (0.050) | N/A |
| GenImage | E 固定三专家深判 | Agent 最终 local_manipulation | 0 | 40 | N/A | 15/40 (0.375) | N/A | 1/40 (0.025) | N/A |
| GenImage | F 自主快判 | N/A（无局部裁决） | 0 | 40 | N/A | N/A | N/A | N/A | N/A |
| GenImage | G 自主深判 | Agent 最终 local_manipulation | 0 | 40 | N/A | 5/40 (0.125) | N/A | 10/40 (0.250) | N/A |
| MNW | A PROBE 单专家 | N/A（无局部裁决） | 0 | 40 | N/A | N/A | N/A | N/A | N/A |
| MNW | B TruFor 单专家 | TruFor 图级异常分数>=0.5 判定 | 0 | 40 | N/A | 3/40 (0.075) | N/A | 0/40 (0.000) | N/A |
| MNW | C PIM 单专家 | N/A（PIM 高响应非正式裁决，见2.3/高响应表） | 0 | 40 | N/A | N/A | N/A | N/A | N/A |
| MNW | D 固定双专家深判 | Agent 最终 local_manipulation | 0 | 40 | N/A | 2/40 (0.050) | N/A | 2/40 (0.050) | N/A |
| MNW | E 固定三专家深判 | Agent 最终 local_manipulation | 0 | 40 | N/A | 9/40 (0.225) | N/A | 5/40 (0.125) | N/A |
| MNW | F 自主快判 | N/A（无局部裁决） | 0 | 40 | N/A | N/A | N/A | N/A | N/A |
| MNW | G 自主深判 | Agent 最终 local_manipulation | 0 | 40 | N/A | 3/40 (0.075) | N/A | 11/40 (0.275) | N/A |
| AutoSplice | A PROBE 单专家 | N/A（无局部裁决） | 20 | 20 | N/A | N/A | N/A | N/A | N/A |
| AutoSplice | B TruFor 单专家 | TruFor 图级异常分数>=0.5 判定 | 20 | 20 | 15/20 (0.750) | 3/20 (0.150) | 0/20 (0.000) | 0/40 (0.000) | 0.7895 (15/3/5) |
| AutoSplice | C PIM 单专家 | N/A（PIM 高响应非正式裁决，见2.3/高响应表） | 20 | 20 | N/A | N/A | N/A | N/A | N/A |
| AutoSplice | D 固定双专家深判 | Agent 最终 local_manipulation | 20 | 20 | 14/20 (0.700) | 2/20 (0.100) | 1/20 (0.050) | 2/40 (0.050) | 0.7778 (14/2/6) |
| AutoSplice | E 固定三专家深判 | Agent 最终 local_manipulation | 20 | 20 | 14/20 (0.700) | 5/20 (0.250) | 3/20 (0.150) | 5/40 (0.125) | 0.7179 (14/5/6) |
| AutoSplice | F 自主快判 | N/A（无局部裁决） | 20 | 20 | N/A | N/A | N/A | N/A | N/A |
| AutoSplice | G 自主深判 | Agent 最终 local_manipulation | 20 | 20 | 10/20 (0.500) | 0/20 (0.000) | 7/20 (0.350) | 16/40 (0.400) | 0.6667 (10/0/10) |
| Columbia | A PROBE 单专家 | N/A（无局部裁决） | 20 | 20 | N/A | N/A | N/A | N/A | N/A |
| Columbia | B TruFor 单专家 | TruFor 图级异常分数>=0.5 判定 | 20 | 20 | 20/20 (1.000) | 1/20 (0.050) | 0/20 (0.000) | 0/40 (0.000) | 0.9756 (20/1/0) |
| Columbia | C PIM 单专家 | N/A（PIM 高响应非正式裁决，见2.3/高响应表） | 20 | 20 | N/A | N/A | N/A | N/A | N/A |
| Columbia | D 固定双专家深判 | Agent 最终 local_manipulation | 20 | 20 | 18/20 (0.900) | 1/20 (0.050) | 1/20 (0.050) | 3/40 (0.075) | 0.9231 (18/1/2) |
| Columbia | E 固定三专家深判 | Agent 最终 local_manipulation | 20 | 20 | 19/20 (0.950) | 5/20 (0.250) | 1/20 (0.050) | 2/40 (0.050) | 0.8636 (19/5/1) |
| Columbia | F 自主快判 | N/A（无局部裁决） | 20 | 20 | N/A | N/A | N/A | N/A | N/A |
| Columbia | G 自主深判 | Agent 最终 local_manipulation | 20 | 20 | 17/20 (0.850) | 0/20 (0.000) | 2/20 (0.100) | 5/40 (0.125) | 0.9189 (17/0/3) |
| EditBench | A PROBE 单专家 | N/A（无局部裁决） | 20 | 20 | N/A | N/A | N/A | N/A | N/A |
| EditBench | B TruFor 单专家 | TruFor 图级异常分数>=0.5 判定 | 20 | 20 | 4/20 (0.200) | 3/20 (0.150) | 0/20 (0.000) | 0/40 (0.000) | 0.2963 (4/3/16) |
| EditBench | C PIM 单专家 | N/A（PIM 高响应非正式裁决，见2.3/高响应表） | 20 | 20 | N/A | N/A | N/A | N/A | N/A |
| EditBench | D 固定双专家深判 | Agent 最终 local_manipulation | 20 | 20 | 2/20 (0.100) | 2/20 (0.100) | 2/20 (0.100) | 7/40 (0.175) | 0.1667 (2/2/18) |
| EditBench | E 固定三专家深判 | Agent 最终 local_manipulation | 20 | 20 | 10/20 (0.500) | 4/20 (0.200) | 1/20 (0.050) | 3/40 (0.075) | 0.5882 (10/4/10) |
| EditBench | F 自主快判 | N/A（无局部裁决） | 20 | 20 | N/A | N/A | N/A | N/A | N/A |
| EditBench | G 自主深判 | Agent 最终 local_manipulation | 20 | 20 | 6/20 (0.300) | 3/20 (0.150) | 5/20 (0.250) | 9/40 (0.225) | 0.4138 (6/3/14) |

注：局部F1按局部有效二分类计算：TP=编辑图有效Tampered，FP=未编辑图有效Tampered，FN=编辑n−TP（主动弃权/协议失败留分母），TN仅有效Not tampered；各数据集的编辑/未编辑分母来自锁定清单。GenImage/MNW编辑n=0故编辑列N/A；C PIM无正式局部篡改裁决，局部F1为N/A，其map>=0.5高响应指标见2.3节。B为TruFor图级异常分数>=0.5判定，D/E/G为Agent最终local_manipulation。

### 3.3 表3：总体与局部同时判对（D/E/G）

| 数据集 | n | D 固定双专家 | E 固定三专家 | G 自主深判 |
|---|---:|---:|---:|---:|
| GenImage | 40 | 33/40 (0.825) | 23/40 (0.575) | 23/40 (0.575) |
| MNW | 40 | 35/40 (0.875) | 25/40 (0.625) | 24/40 (0.600) |
| AutoSplice | 40 | 27/40 (0.675) | 23/40 (0.575) | 18/40 (0.450) |
| Columbia | 40 | 32/40 (0.800) | 29/40 (0.725) | 31/40 (0.775) |
| EditBench | 40 | 9/40 (0.225) | 16/40 (0.400) | 13/40 (0.325) |
| **全部** | 200 | 136/200 (0.680) | 116/200 (0.580) | 109/200 (0.545) |

注：同时判对=总体 outcome=correct 且局部 outcome=correct；无效裁决不计正确；A/F无局部裁决、B/C无总体裁决，N/A。

### 3.4 表4：五数据集各组定位命中与IoU（分母=该数据集全部编辑图）

| 数据集 | 组 | 编辑n | 专家原始热图命中(TruFor/PIM/任一；B/C仅自身) | Agent已调专家热图命中 | Agent输出区域定位命中 | 最终Tampered+定位正确 | 全部编辑bbox/pixel IoU (n=编辑n) | 非空区域bbox/pixel IoU (n) | 最终Tampered子集bbox/pixel IoU (n) |
|---|---|---:|---|---:|---:|---:|---|---|---|
| GenImage | B TruFor 单专家 | 0 | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| GenImage | C PIM 单专家 | 0 | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| GenImage | D 固定双专家深判 | 0 | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| GenImage | E 固定三专家深判 | 0 | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| GenImage | G 自主深判 | 0 | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| MNW | B TruFor 单专家 | 0 | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| MNW | C PIM 单专家 | 0 | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| MNW | D 固定双专家深判 | 0 | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| MNW | E 固定三专家深判 | 0 | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| MNW | G 自主深判 | 0 | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| AutoSplice | B TruFor 单专家 | 20 | TruFor=16/20 (PIM/任一 N/A) | N/A | N/A | N/A | 0.4440/0.4002 (n=20) | 0.4440/0.4002 (n=20) | N/A |
| AutoSplice | C PIM 单专家 | 20 | PIM=17/20 (TruFor/任一 N/A) | N/A | N/A | N/A | 0.5348/0.4579 (n=20) | 0.5629/0.4820 (n=19) | N/A |
| AutoSplice | D 固定双专家深判 | 20 | 16/17/18 (n=20) | 16/20 (0.800) | 13/20 (0.650) | 13/20 (0.650) | 0.3512/0.3422 (n=20) | 0.5017/0.4889 (n=14) | 0.5017/0.4889 (n=14) |
| AutoSplice | E 固定三专家深判 | 20 | 16/17/18 (n=20) | 18/20 (0.900) | 14/20 (0.700) | 14/20 (0.700) | 0.4778/0.4209 (n=20) | 0.6825/0.6012 (n=14) | 0.6825/0.6012 (n=14) |
| AutoSplice | G 自主深判 | 20 | 16/17/18 (n=20) | 16/20 (0.800) | 10/20 (0.500) | 10/20 (0.500) | 0.2907/0.2755 (n=20) | 0.5814/0.5510 (n=10) | 0.5814/0.5510 (n=10) |
| Columbia | B TruFor 单专家 | 20 | TruFor=20/20 (PIM/任一 N/A) | N/A | N/A | N/A | 0.5998/0.4992 (n=20) | 0.5998/0.4992 (n=20) | N/A |
| Columbia | C PIM 单专家 | 20 | PIM=18/20 (TruFor/任一 N/A) | N/A | N/A | N/A | 0.6240/0.5322 (n=20) | 0.6240/0.5322 (n=20) | N/A |
| Columbia | D 固定双专家深判 | 20 | 20/18/20 (n=20) | 20/20 (1.000) | 18/20 (0.900) | 18/20 (0.900) | 0.7123/0.5995 (n=20) | 0.7914/0.6661 (n=18) | 0.7914/0.6661 (n=18) |
| Columbia | E 固定三专家深判 | 20 | 20/18/20 (n=20) | 20/20 (1.000) | 19/20 (0.950) | 19/20 (0.950) | 0.7621/0.6456 (n=20) | 0.8022/0.6795 (n=19) | 0.8022/0.6795 (n=19) |
| Columbia | G 自主深判 | 20 | 20/18/20 (n=20) | 20/20 (1.000) | 16/20 (0.800) | 16/20 (0.800) | 0.6805/0.5798 (n=20) | 0.8006/0.6822 (n=17) | 0.8006/0.6822 (n=17) |
| EditBench | B TruFor 单专家 | 20 | TruFor=18/20 (PIM/任一 N/A) | N/A | N/A | N/A | 0.4672/0.4341 (n=20) | 0.4672/0.4341 (n=20) | N/A |
| EditBench | C PIM 单专家 | 20 | PIM=14/20 (TruFor/任一 N/A) | N/A | N/A | N/A | 0.3576/0.3313 (n=20) | 0.3576/0.3313 (n=20) | N/A |
| EditBench | D 固定双专家深判 | 20 | 18/14/19 (n=20) | 18/20 (0.900) | 2/20 (0.100) | 2/20 (0.100) | 0.0949/0.0923 (n=20) | 0.9490/0.9228 (n=2) | 0.9490/0.9228 (n=2) |
| EditBench | E 固定三专家深判 | 20 | 18/14/19 (n=20) | 19/20 (0.950) | 6/20 (0.300) | 6/20 (0.300) | 0.2240/0.2344 (n=20) | 0.4481/0.4687 (n=10) | 0.4481/0.4687 (n=10) |
| EditBench | G 自主深判 | 20 | 18/14/19 (n=20) | 18/20 (0.900) | 5/20 (0.250) | 4/20 (0.200) | 0.1786/0.1786 (n=20) | 0.4465/0.4465 (n=8) | 0.4567/0.4706 (n=6) |

注：GenImage/MNW无编辑图，全部局部定位/IoU为N/A；B/C experts/Agent 区分见4节；阈值bbox IoU>=0.1；missing/invalid region IoU=0；Uncertain保留候选计入Agent输出区域命中与全部/非空IoU，不计入最终Tampered+定位正确或最终Tampered子集。

## 4. 统一定位评价（主分母=全部60张编辑图；阈值bbox IoU>=0.1）

| 组 | 编辑n | 专家原始热图命中 TruFor/PIM/任一（B/C仅自身） | Agent实际调用专家热图命中 | Agent最终输出区域定位命中 | 最终Tampered+定位正确 | 全部编辑bbox/pixel IoU (zero-imputed,n=60) | 非空预测区域bbox/pixel IoU (n) | 最终Tampered子集bbox/pixel IoU (n) | Uncertain保留候选计数/命中 |
|---|---:|---|---:|---:|---:|---|---|---|---|
| B TruFor 单专家 | 60 | TruFor=54/60 (单专家) | N/A | N/A | N/A | 0.5037/0.4445 (n=60) | 0.5037/0.4445 (n=60) | N/A（B/C无正式局部Tampered裁决） | N/A |
| C PIM 单专家 | 60 | PIM=49/60 (单专家) | N/A | N/A | N/A | 0.5054/0.4405 (n=60) | 0.5140/0.4479 (n=59) | N/A（B/C无正式局部Tampered裁决） | N/A |
| D 固定双专家深判 | 60 | 54/49/57 (n=60) | 54/60 (0.900) | 33/60 (0.550) | 33/60 (0.550) | 0.3861/0.3447 (n=60) | 0.6814/0.6082 (n=34) | 0.6814/0.6082 (n=34) | 0/0 |
| E 固定三专家深判 | 60 | 54/49/57 (n=60) | 57/60 (0.950) | 39/60 (0.650) | 39/60 (0.650) | 0.4880/0.4336 (n=60) | 0.6809/0.6050 (n=43) | 0.6809/0.6050 (n=43) | 0/0 |
| G 自主深判 | 60 | 54/49/57 (n=60) | 54/60 (0.900) | 31/60 (0.517) | 30/60 (0.500) | 0.3833/0.3446 (n=60) | 0.6570/0.5908 (n=35) | 0.6717/0.6039 (n=33) | 1/0 |

定位口径说明：
- pixel IoU 即 mask IoU：预测 bbox 栅格化为像素掩码后与真值 mask 的 IoU；与bbox IoU并列报告。
- 主分母固定为全部60张编辑图；没有有效预测区域（空区域、map<0.5或无效裁决）时bbox/pixel IoU计0。
- 专家原始热图命中：TruFor/PIM map>=0.5 候选框bbox与真值mask bbox IoU>=0.1（B/C为其单专家，D/E/G同时列TruFor/PIM/任一，均为原始专家测量，不要求被Agent调用）。
- Agent实际调用专家热图命中：仅当该样本实际执行的专家序列含对应专家且该专家热图命中。B/C为单专家基线列其自身命中；Agent最终输出区域定位命中/最终Tampered+定位正确仅D/E/G适用，B/C为N/A。
- 全部编辑IoU使用全60编辑图zero-imputed均值（B/C map候选或D/E/G有效suspicious_regions；缺失/无效=0）；非空预测区域IoU只在该组有效非空预测区域子集统计并标n；最终Tampered子集IoU仅D/E/G有效最终Tampered子集，B的图级异常分数>=0.5子集另在2.2表列示，C无正式Tampered子集（N/A）。
- B/C专家原始命中与定位统计属于单专家异常图能力，不是MLLM最终裁决；C map>=0.5只称“存在高响应区域”。
- Uncertain保留候选框：G等有效Uncertain带suspicious_regions时，计入Agent最终输出区域定位命中、全部编辑IoU、非空预测区域IoU；但不计入最终Tampered子集、最终Tampered+定位正确及最终Tampered决策。G中另1例有效Not tampered输出仍保留可疑候选且区域命中（`eb_gen_018_letter_style_real__edited`, 真值编辑图），同样计入Agent输出区域命中/全部与非空IoU，但不计入最终Tampered+定位正确；这解释G Agent输出区域命中31/60 vs 最终Tampered+定位正确30/60；该例Uncertain保留候选1例未命中（区域IoU<0.1）。
- 无效裁决（协议校验失败/无可解析/运行失败）的原始输出保留在records/traces中的raw字段，但不作为有效预测区域计入定位指标（IoU计0/命中False），并单列协议失败。

## 5. Agent自主调用复核（基于控制器事件与trace，不只看上一条System消息）

### 5.1 调用来源分类（请求数/实际执行数）

| 组 | 模型自主首调 | 模型自主补测 | 控制器复核建议后模型自选 | 控制器明确纠错要求后动作 | 固定程序安排 | 无法可靠区分 | 请求总数 | 实际执行 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| D 固定双专家深判 | 0/0 | 0/0 | 0/0 | 0/0 | 400/400 | 0/0 | 400 | 400 |
| E 固定三专家深判 | 0/0 | 0/0 | 0/0 | 1/0 | 600/600 | 0/0 | 601 | 600 |
| F 自主快判 | 200/200 | 3/3 | 120/120 | 0/0 | 0/0 | 0/0 | 323 | 323 |
| G 自主深判 | 200/200 | 2/2 | 214/214 | 1/1 | 0/0 | 0/0 | 417 | 417 |

### 5.2 调用请求与实际执行结果拆解

| 组 | 请求总数 | 实际执行 | 重复请求/跳过 | 工具不可用 | 执行失败 | 协议/格式拒绝 | 复核只写拒绝调用 | 无法可靠区分 | malformed/未闭合协议轮 | 事件执行不匹配 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| D 固定双专家深判 | 400 | 400 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| E 固定三专家深判 | 601 | 600 | 1 | 0 | 0 | 0 | 0 | 0 | 7 | 0 |
| F 自主快判 | 323 | 323 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| G 自主深判 | 417 | 417 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 |

### 5.3 控制器复核/纠错来源细项（请求数/执行数）

| 组 | 来源细项 | 请求 | 执行 | 重复跳过 |
|---|---|---:|---:|---:|
| D 固定双专家深判 | fixed_program_arranged:fixed_force_probe | 200 | 200 | 0 |
| D 固定双专家深判 | fixed_program_arranged:fixed_force_trufor | 200 | 200 | 0 |
| E 固定三专家深判 | controller_explicit_correction_action:protocol_or_format_recovery | 1 | 0 | 1 |
| E 固定三专家深判 | fixed_program_arranged:fixed_force_pim | 200 | 200 | 0 |
| E 固定三专家深判 | fixed_program_arranged:fixed_force_probe | 200 | 200 | 0 |
| E 固定三专家深判 | fixed_program_arranged:fixed_force_trufor | 200 | 200 | 0 |
| F 自主快判 | controller_review_suggestion_model_chosen:fast_real_review | 86 | 86 | 0 |
| F 自主快判 | controller_review_suggestion_model_chosen:last_check:preclose_closing_gap | 3 | 3 | 0 |
| F 自主快判 | controller_review_suggestion_model_chosen:local_review_hint | 31 | 31 | 0 |
| F 自主快判 | model_autonomous_followup:evidence_state_or_evidence_note | 3 | 3 | 0 |
| F 自主快判 | model_autonomous_initial:initial_prompt_first_call | 200 | 200 | 0 |
| G 自主深判 | controller_explicit_correction_action:protocol_or_format_recovery | 1 | 1 | 0 |
| G 自主深判 | controller_review_suggestion_model_chosen:last_check:candidate_exclusion+closing_gap | 2 | 2 | 0 |
| G 自主深判 | controller_review_suggestion_model_chosen:last_check:candidate_exclusion+local_closing | 1 | 1 | 0 |
| G 自主深判 | controller_review_suggestion_model_chosen:last_check:closing_consistency | 4 | 4 | 0 |
| G 自主深判 | controller_review_suggestion_model_chosen:last_check:closing_consistency+coverage_review | 57 | 57 | 0 |
| G 自主深判 | controller_review_suggestion_model_chosen:last_check:closing_consistency+local_closing | 1 | 1 | 0 |
| G 自主深判 | controller_review_suggestion_model_chosen:last_check:closing_gap | 7 | 7 | 0 |
| G 自主深判 | controller_review_suggestion_model_chosen:last_check:closing_gap+coverage_review | 27 | 27 | 0 |
| G 自主深判 | controller_review_suggestion_model_chosen:last_check:closing_gap+local_closing | 3 | 3 | 0 |
| G 自主深判 | controller_review_suggestion_model_chosen:last_check:coverage_review | 107 | 107 | 0 |
| G 自主深判 | controller_review_suggestion_model_chosen:local_review_hint | 5 | 5 | 0 |
| G 自主深判 | model_autonomous_followup:evidence_state_or_evidence_note | 2 | 2 | 0 |
| G 自主深判 | model_autonomous_initial:initial_prompt_first_call | 200 | 200 | 0 |

### 5.4 首调分布、调用路径与PIM/LAST CHECK

| 组 | 首调工具分布 | 执行调用总数/均次 | 单/双/三专家调用 | 一次调用判对 | PIM首调/总调用 | PIM主动复核/同区/独立 | PIM调用前后verdict/local变化 | LAST CHECK触发样本/检查/后追调/结论变化 |
|---|---|---:|---|---:|---|---|---|---|
| D 固定双专家深判 | {'probe': 200} | 400/2 | 0/200/0 | 0 | 0/0 | 0/0/0 | 0/0 | 139/161/0/1 |
| ↳ probe>trufor | n=200 正确=161 准确=0.805 主动弃权=9 协议失败=0 均值耗时=57.8s | | | | | | | | |
| E 固定三专家深判 | {'probe': 200} | 600/3 | 0/0/200 | 0 | 0/200 | 200/109/132 | 0/0 | 144/157/0/5 |
| ↳ probe>trufor>pim | n=200 正确=153 准确=0.765 主动弃权=2 协议失败=3 均值耗时=91.8s | | | | | | | | |
| F 自主快判 | {'probe': 186, 'trufor': 12, 'pim': 2} | 323/1.615 | 109/59/32 | 90 | 2/34 | 32/16/0 | 2/0 | 0/0/0/0 |
| ↳ pim | n=2 正确=2 准确=1.000 主动弃权=0 协议失败=0 均值耗时=18.1s | | | | | | | | |
| ↳ probe | n=95 正确=77 准确=0.810 主动弃权=10 协议失败=0 均值耗时=18.6s | | | | | | | | |
| ↳ probe>trufor | n=59 正确=43 准确=0.729 主动弃权=1 协议失败=0 均值耗时=40.3s | | | | | | | | |
| ↳ probe>trufor>pim | n=32 正确=27 准确=0.844 主动弃权=4 协议失败=0 均值耗时=53.3s | | | | | | | | |
| ↳ trufor | n=12 正确=11 准确=0.917 主动弃权=1 协议失败=0 均值耗时=20.6s | | | | | | | | |
| G 自主深判 | {'probe': 193, 'trufor': 7} | 417/2.085 | 7/169/24 | 7 | 0/24 | 24/11/14 | 0/2 | 194/343/214/93 |
| ↳ probe>trufor | n=169 正确=134 准确=0.793 主动弃权=12 协议失败=0 均值耗时=105.9s | | | | | | | | |
| ↳ probe>trufor>pim | n=24 正确=9 准确=0.375 主动弃权=13 协议失败=0 均值耗时=157.2s | | | | | | | | |
| ↳ trufor | n=7 正确=7 准确=1.000 主动弃权=0 协议失败=0 均值耗时=58.3s | | | | | | | | |

- 分类规则：先按固定组 `forced_calls`（程序安排）标记；非固定调用根据该模型回合之前**自上一个gpt回合之后注入的全部用户/系统消息**及控制器元数据判断，而非仅看最后一条是否含 `[System:`。
- `model_autonomous_initial`：模型首回合自行首调（无控制器复核/纠错事件）；`model_autonomous_followup`：普通证据/会话状态或证据提示后的自行补测；`controller_review_suggestion_model_chosen`：控制器发出复核/补测建议（LAST CHECK各类、局部证据复核提示、快判Real复核、结案前检查）后模型自主决定并选择工具；`controller_explicit_correction_action`：控制器协议/格式纠错明确要求输出合法动作后的动作（未指定具体专家）；`fixed_program_arranged`：D/E固定程序安排；`indeterminate`：规则无法可靠归属者单独标记。
- 本轮控制器明确指定某一专家必须执行的调用事件数为 0（`controller_explicit_tool_required_events=0`）；固定组之外的所有实际执行调用均由模型选择工具，即使触发来自控制器复核建议或协议/格式纠错。
- malformed/未闭合协议轮为离线Parser解析计数（含最终预算后未闭合输出轮；不等同于成本表原始protocol/format重试计数），不当作可执行调用请求；E的1次显式纠错后probe请求被重复检测跳过，记为重复请求/跳过，不计实际执行。
- 判读：F自主快判首调200次全为模型自主选择（probe186/trufor12/pim2），自主补测3次，控制器复核建议后模型选择120次；G自主深判首调200、自主补测2次、控制器复核建议后模型选择214次、显式协议纠错后1次；D/E固定程序安排分别400/600次（E另有1次重复请求跳过）。重复请求合计1、工具不可用0、执行失败0、无法可靠区分0，事件序列与实际执行顺序逐样本核对一致。

## 6. 专家证据采纳（修正后局部有效裁决口径）

| 组 | PROBE低/中/高区间 verdict 分布 | TruFor高响应+高可靠(采纳Tampered率) | TruFor中低可靠(T/U/N/PF) | PIM与TruFor同区采纳(T/U/N/PF) | 专家命中但未判Tampered(有效) | 未编辑假响应被过滤(Not/含Unc/仍FP/协议失败) | 专家自身漏检 |
|---|---|---|---|---|---:|---|---:|
| D 固定双专家深判 | {'high': {'Fake': 79}, 'low': {'Real': 75, 'Uncertain': 6, 'Fake': 29}, 'middle': {'Real': 6, 'Uncertain': 3, 'Fake': 2}} | 32/57 (0.5614) | T=14/U=12/N=109/PF=0 (n=135) | T=0/U=0/N=0/PF=0 (n=0) | 23/57 (PF=0) | 115/127/12/0 (n=139) | 3 |
| E 固定三专家深判 | {'high': {'Fake': 78, 'ProtocolFailure': 1}, 'low': {'Real': 60, 'Fake': 46, 'ProtocolFailure': 2, 'Uncertain': 2}, 'middle': {'Fake': 6, 'Real': 5}} | 37/57 (0.6491) | T=43/U=15/N=74/PF=3 (n=135) | T=63/U=11/N=32/PF=3 (n=109) | 13/57 (PF=1) | 88/99/38/2 (n=139) | 3 |
| F 自主快判 | {'high': {'Fake': 78, 'Uncertain': 1}, 'low': {'Real': 74, 'Fake': 22, 'Uncertain': 14}, 'middle': {'Real': 5, 'Fake': 5, 'Uncertain': 1}} | N/A | N/A | N/A | N/A | N/A | 3 |
| G 自主深判 | {'high': {'Fake': 76, 'Uncertain': 3}, 'low': {'Real': 70, 'Fake': 25, 'Uncertain': 15}, 'middle': {'Uncertain': 7, 'Real': 2, 'Fake': 2}} | 26/57 (0.4561) | T=18/U=37/N=80/PF=0 (n=135) | T=0/U=9/N=2/PF=0 (n=11) | 24/57 (PF=0) | 92/128/11/0 (n=139) | 3 |

- PROBE三档：低<0.4、中[0.4,0.6)、高>=0.6；无效裁决在总体verdict分布中单列ProtocolFailure，不计有效Uncertain/Tampered。
- TruFor高响应=region_summary.has_significant_high_response；高可靠=high_response_confidence_mean>=0.6；中低可靠<0.6。PIM同区=高响应bbox IoU>=0.1；未编辑高响应过滤四列依次为：有效Not tampered数 / 有效非Tampered(Not tampered+Uncertain)数 / 仍判Tampered的真图FP数 / 协议失败数；total=未编辑高响应样本139。
- 编辑局部漏判归因（有效漏判，不含协议失败；协议失败单列）：
  - D 固定双专家深判：有效漏判 26 = 未调用可命中 0 + 已调用命中未采纳 23 + 专家自身漏检 3；有效TP 34/60；另协议失败编辑 0（不计有效漏判）。
  - E 固定三专家深判：有效漏判 16 = 未调用可命中 0 + 已调用命中未采纳 13 + 专家自身漏检 3；有效TP 43/60；另协议失败编辑 1（不计有效漏判）。
  - G 自主深判：有效漏判 27 = 未调用可命中 0 + 已调用命中未采纳 24 + 专家自身漏检 3；有效TP 33/60；另协议失败编辑 0（不计有效漏判）。

## 6.1 总体/局部同时判对（全局）

- D 固定双专家深判：136/200 (0.6800)；A/F无局部、B/C无总体为N/A。
- E 固定三专家深判：116/200 (0.5800)；A/F无局部、B/C无总体为N/A。
- G 自主深判：109/200 (0.5450)；A/F无局部、B/C无总体为N/A。

## 7. 工程与成本（沿用原始运行实测，未重新推理）

| 组 | 模型轮次 mean/median/P95 | 输入/输出 token 均值(调查+合成) | 格式重试/截断/预算耗尽 | 标签一致性失败/证据检查失败 | 单专家实测或专家缓存读取 mean/median/P95(s) | 冷专家路径和 mean/median/P95(s) | 缓存调查 mean/median/P95(s) | 独立 synthesis mean/median/P95(s) | Agent缓存全流程 mean/median/P95(s) | 无缓存估算 mean/median/P95(s) | 峰值显存GB max/mean |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A PROBE 单专家 | N/A | N/A | N/A | N/A | 0.79/0.22/0.69 | — | N/A | N/A | N/A | 0.79/0.22/0.69 | N/A |
| B TruFor 单专家 | N/A | N/A | N/A | N/A | 7.63/7.34/10.78 | — | N/A | N/A | N/A | 7.63/7.34/10.78 | N/A |
| C PIM 单专家 | N/A | N/A | N/A | N/A | 0.33/0.23/0.65 | — | N/A | N/A | N/A | 0.33/0.23/0.65 | N/A |
| D 固定双专家深判 | 3.91/4.00/5.00 | 44590/1112 | 3/3/0 | 0/6 | 0.03/0.03/0.09 | 8.42/7.50/11.97 | 47.89/45.87/87.99 | 9.82/9.29/15.33 | 57.79/54.88/101.56 | 66.17/63.39/109.14 | 28.09/26.18 |
| E 固定三专家深判 | 4.96/5.00/6.00 | 65535/1592 | 39/37/1 | 2/10 | 0.04/0.03/0.14 | 8.75/7.67/12.66 | 80.52/60.15/189.71 | 11.18/10.36/19.26 | 91.79/72.62/201.64 | 100.51/79.72/208.72 | 31.99/28.94 |
| F 自主快判 | 3.20/3.00/5.00 | 31308/632 | 35/1/0 | 0/19 | 0.02/0.00/0.10 | 4.77/6.27/11.08 | 30.68/23.16/59.18 | — | 30.68/23.16/59.18 | 35.43/28.36/67.65 | 26.10/23.87 |
| G 自主深判 | 4.89/5.00/6.00 | 88584/2156 | 22/17/1 | 0/3 | 0.04/0.03/0.14 | 8.46/7.54/11.97 | 99.77/92.11/177.14 | 10.53/9.95/17.92 | 110.38/102.64/185.68 | 118.81/110.73/193.31 | 29.54/27.78 |

- 实测/估算分列：A/B/C为fresh cache实际冷推理耗时；D/E/F/G专家缓存读取与冷专家路径和分列；Agent缓存全流程为真实墙钟，无缓存估算=缓存全流程实测-缓存专家读取+实际调用专家本轮冷推理耗时之和。
- 单专家耗时含每批首样本冷加载尖峰（PROBE 4个约28s，其余中位0.22s）；均值/中位/P95分列。

### 7.1 独立synthesis质量（D/E/G，完成分母）

| 组 | 完成/失败/跳过(总200) | 冻结字段保持(完成) | 证据链保持(完成) | 证据引用准确率 | 术语/内部泄漏样本 | 语义问题样本 | 缺陷/警告 | 平均中文字符(完成) | 跳过原因 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| D 固定双专家深判 | 200/0/0 | 200/200 | 200/200 | 0.9969 | 15 | 3 | 0/12 | 252.3 | — |
| E 固定三专家深判 | 197/0/3 | 197/197 | 197/197 | 1.0000 | 19 | 7 | 0/0 | 268.9 | {'no_parseable_conclusion': 1, 'verdict_validation_failed': 2} |
| G 自主深判 | 200/0/0 | 200/200 | 200/200 | 1.0000 | 30 | 11 | 0/6 | 268.8 | — |

- 运行时/记录失败：0；协议校验失败/无可解析裁决共3例均在E组（2 verdict_validation_failed + 1 no_parseable_conclusion），保留原始输出并计入总分母与协议失败统计，不计正确、不计主动弃权；独立synthesis跳过3例与这些无效裁决对应。
- 原始运行工程计数（格式重试/截断/预算耗尽/标签一致性/证据检查/显存等）保持不变，仅统计口径修正；E的3例无效裁决在overall/local outcome与synthesis跳过分列。

## 8. 配对显著性与McNemar精确检验（修正后正确性：无效裁决不计正确）

| 比较 | 指标 | n | 前者对后者错 | 前者错后者对 | 净胜 | 双侧精确p |
|---|---|---:|---:|---:|---:|---:|
| A_probe vs D_fixed_dual | overall | 200 | 11 | 25 | -14 | 0.0288 |
| A_probe vs E_fixed_triple | overall | 200 | 24 | 30 | -6 | 0.497 |
| A_probe vs F_fast | overall | 200 | 8 | 21 | -13 | 0.0241 |
| A_probe vs G_auto_deep | overall | 200 | 20 | 23 | -3 | 0.761 |
| D_fixed_dual vs E_fixed_triple | overall | 200 | 19 | 11 | 8 | 0.2 |
| D_fixed_dual vs F_fast | overall | 200 | 11 | 10 | 1 | 1 |
| D_fixed_dual vs G_auto_deep | overall | 200 | 21 | 10 | 11 | 0.0708 |
| E_fixed_triple vs F_fast | overall | 200 | 15 | 22 | -7 | 0.324 |
| E_fixed_triple vs G_auto_deep | overall | 200 | 20 | 17 | 3 | 0.743 |
| F_fast vs G_auto_deep | overall | 200 | 22 | 12 | 10 | 0.121 |
| B_trufor vs D_fixed_dual | local | 200 | 19 | 6 | 13 | 0.0146 |
| B_trufor vs E_fixed_triple | local | 200 | 43 | 12 | 31 | 3.31e-05 |
| B_trufor vs G_auto_deep | local | 200 | 49 | 11 | 38 | 7.56e-07 |
| D_fixed_dual vs E_fixed_triple | local | 200 | 39 | 21 | 18 | 0.0273 |
| D_fixed_dual vs G_auto_deep | local | 200 | 45 | 20 | 25 | 0.00263 |
| E_fixed_triple vs G_auto_deep | local | 200 | 40 | 33 | 7 | 0.483 |

注：总体比较组=A/D/E/F/G；局部二元比较组=B/D/E/G（C无正式局部裁决，不参与）。E的3例协议失败按非正确计分。

## 9. 与§14.112历史200图对照（修正后新口径）

- 历史来源：`exp/base200-baseline-20261208` commit `3d684271`，Base `176b0368`；本轮Base `5d8e603a`。
- 硬件：历史NVIDIA GeForce RTX 4090 49,140 MiB (run_config)；本轮NVIDIA GeForce RTX 4080 SUPER, 32,760 MiB (actual environment)。
- 提示词：历史fast 27754（7d4bfa117fab7a84）、deep 40758（58355f92451b7248）；本轮3工具deep 44569/`8270f418371e3fea`；D固定双专家2工具deep 40,808/`4822441f6425df4f`；F fast同历史。
- 独立synthesis：历史无 §14.141 独立 natural_report_v3 synthesis；报告来自结案字段；本轮冻结裁决后独立 synthesis natural_report_v3，max_new_tokens=1024。max_new_tokens 历史deep 1024 vs 本轮调查2048。
- 固定组包装：历史 run_deep_eval7.FixedThenQwen(allow_followup=False, 末尾附加固定工具序列完成提示)；本轮 mllm.fixed_dual.FixedDualMLLM（无末尾附加提示；D 仅两工具池，E 三工具池）。
- 控制器差异：当前 main 正式 Base 5d8e603a vs 历史 176b0368；提示词/证据包/LAST CHECK/标签一致性/报告层均有后续演化，比较需按同口径注明差异。
- 证据路径：历史 同一锁定 samples_200.json（sha256 1801031b…）：样本 path 字段均为 dataset/...jpg；trace image_path 为绝对 dataset 路径，证据条目使用匿名 image_map/evidence_id；专家缓存位于 sft_data/five_dataset_200_20261208/cache；本轮 复用同一 samples_200.json 与样本/掩码/匿名证据路径；本轮专家缓存为全新 sft_data/base200_full_comparison_14142_20261216/cache（未复用历史缓存）；deep 证据包/报告层使用当前 Base 5d8e603a（3 工具提示 44,569 chars；D 固定双专家为 2 工具 40,808 chars）。
- 口径差异：历史 §14.112：fast/auto_deep/fixed_deep；无 D 固定双专家臂、无冻结裁决后的独立 natural_report_v3 synthesis；历史 fixed_deep 为三专家固定；历史记录缺少本轮扩展的自主性细分/采纳审计/stage_timing/token/格式重试等字段，指标口径按本轮七组扩展（D/E/F/G 自主性、采纳归因、McNemar、synthesis 审计），数值不可直接等同于同口径增益；另本轮v2无效裁决/协议失败与PIM/TruFor/定位口径修正，历史§14.112仅有fast/auto_deep/fixed_deep三臂且无v2对应字段，比较只能作参考。

| 新组↔历史臂 | n | 总体新挽回 | 总体新丢失 | 新真图FP | 移除真图FP | 新主动弃权 | 移除主动弃权 | 新总体协议失败 | 局部新挽回 | 局部丢失 | 新局部FP | 移除局部FP | 新局部协议失败 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| F 自主快判↔fast | 200 | 8 | 8 | 0 | 0 | 8 | 11 | 0 | 0 | 0 | 0 | 0 | 0 |
| G 自主深判↔auto_deep | 200 | 11 | 17 | 3 | 3 | 17 | 9 | 0 | 10 | 5 | 0 | 9 | 0 |
| E 固定三专家深判↔fixed_deep | 200 | 6 | 19 | 13 | 0 | 2 | 2 | 3 | 4 | 11 | 0 | 20 | 3 |

## 10. 修正前后（v1→v2）指标差异表

旧版统计完整保留于 `legacy_v1_14142/`；原始 records、traces、专家测量均未改动，本轮仅离线重新统计。下表列出发生数值/语义变化的项（以及解释）。

| 组 | 范围 | 指标 | v1旧值 | v2修正值 | 说明 |
|---|---|---|---|---|---|
| D_fixed_dual | overall | balanced_accuracy | 0.8198 | 0.8042 | 同口径复核 |
| E_fixed_triple | overall | correct | 154 | 153 | 无效裁决/协议失败/主动弃权拆分 |
| E_fixed_triple | overall | abstain | 3 | 2 | 无效裁决/协议失败/主动弃权拆分 |
| E_fixed_triple | overall | accuracy_with_abstain_denominator | 0.77 | 0.765 | 无效裁决/协议失败/主动弃权拆分 |
| E_fixed_triple | overall | determined_accuracy | 0.7817 | 0.7846 | 无效裁决/协议失败/主动弃权拆分 |
| E_fixed_triple | overall | coverage | 0.985 | 0.975 | 无效裁决/协议失败/主动弃权拆分 |
| E_fixed_triple | overall | balanced_accuracy | 0.75 | 0.7437 | 无效裁决/协议失败/主动弃权拆分 |
| E_fixed_triple | overall | error | 43 | 42 | v1隐含error=n-correct-abstain（未单列协议失败） |
| E_fixed_triple | overall | protocol_failure | 未单列(0) | 3 | 新增协议校验/无可解析/运行失败独立分类 |
| F_fast | overall | balanced_accuracy | 0.8292 | 0.8021 | 同口径复核 |
| G_auto_deep | overall | balanced_accuracy | 0.8224 | 0.7417 | 同口径复核 |
| D_fixed_dual | local | balanced_accuracy | 0.7405 | 0.6976 | 同口径复核 |
| E_fixed_triple | local | edited_detected | 44 | 43 | 无效裁决/协议失败/主动弃权拆分 |
| E_fixed_triple | local | local_false_positive | 39 | 38 | 无效裁决/协议失败/主动弃权拆分 |
| E_fixed_triple | local | local_abstain_all | 17 | 16 | 无效裁决/协议失败/主动弃权拆分 |
| E_fixed_triple | local | precision | 0.5301 | 0.5309 | 无效裁决/协议失败/主动弃权拆分 |
| E_fixed_triple | local | recall | 0.7333 | 0.7167 | 无效裁决/协议失败/主动弃权拆分 |
| E_fixed_triple | local | f1 | 0.6154 | 0.6099 | 无效裁决/协议失败/主动弃权拆分 |
| E_fixed_triple | local | balanced_accuracy | 0.7274 | 0.6762 | 无效裁决/协议失败/主动弃权拆分 |
| E_fixed_triple | local | correct | 133 | 132 | v1正确=局部TP+未编辑Not tampered；不扣协议失败 |
| E_fixed_triple | local | error | 50 | 49 | v1隐含error=n-正确-局部弃权（未单列协议失败） |
| E_fixed_triple | local | protocol_failure | 未单列(0) | 3 | 新增协议校验/无可解析/运行失败独立分类 |
| G_auto_deep | local | balanced_accuracy | 0.7357 | 0.6036 | 同口径复核 |
| C_pim | localization | all_edited_iou_bbox_primary | 0.514 | 0.5054 | C主口径改为全60编辑图zero-imputed；非空预测区域另列 |
| C_pim | localization | all_edited_iou_mask_primary | 0.4479 | 0.4405 | C主口径改为全60编辑图zero-imputed；非空预测区域另列 |
| E_fixed_triple | localization | edited_localization_hit | 40 | 39 | 有效裁决输出区域命中；E invalid排除 |
| E_fixed_triple | localization | final_tampered_and_localization_correct | 40 | 39 | 无效裁决不计入 |
| E_fixed_triple | localization | all_edited_iou_bbox_mean | 0.4987 | 0.488 | 无效预测区域IoU计0 |
| E_fixed_triple | localization | all_edited_iou_mask_mean | 0.4434 | 0.4336 | 无效预测区域IoU计0 |
| E_fixed_triple | localization | final_tampered_subset_iou_bbox_mean | 0.6801 | 0.6809 | 无效裁决排除 |
| E_fixed_triple | localization | final_tampered_subset_iou_mask_mean | 0.6046 | 0.605 | 无效裁决排除 |
| E_fixed_triple | localization | final_tampered_subset_n | 44 | 43 | 无效裁决排除 |
| A_probe vs E_fixed_triple | paired_overall | b/c and p | 23/30 p=0.4101027164 | 24/30 p=0.4966174353 | 无效裁决不再计正确 |
| B_trufor vs E_fixed_triple | paired_local | b/c and p | 43/13 p=7.333218397e-05 | 43/12 p=3.305376473e-05 | 无效裁决不再计正确 |
| D_fixed_dual vs E_fixed_triple | paired_local | b/c and p | 39/22 p=0.0396170149 | 39/21 p=0.02734013387 | 无效裁决不再计正确 |
| D_fixed_dual vs E_fixed_triple | paired_overall | b/c and p | 18/11 p=0.2649308965 | 19/11 p=0.2004884221 | 无效裁决不再计正确 |
| E_fixed_triple vs F_fast | paired_overall | b/c and p | 15/21 p=0.4050322461 | 15/22 p=0.3240086001 | 无效裁决不再计正确 |
| E_fixed_triple vs G_auto_deep | paired_local | b/c and p | 41/33 p=0.4159851975 | 40/33 p=0.4827885568 | 无效裁决不再计正确 |
| E_fixed_triple vs G_auto_deep | paired_overall | b/c and p | 20/16 p=0.617719317 | 20/17 p=0.7428293587 | 无效裁决不再计正确 |
| E_fixed_triple | historical_paired | local_new_correct | 5 | 4 | 无效裁决/新口径重算逐图得失 |
| E_fixed_triple | historical_paired | local_new_fp | 17 | 16 | 无效裁决/新口径重算逐图得失 |
| E_fixed_triple | historical_paired | new_abstain | 3 | 2 | 无效裁决/新口径重算逐图得失 |
| E_fixed_triple | historical_paired | new_local_protocol_failure | 0 | 3 | 无效裁决/新口径重算逐图得失 |
| E_fixed_triple | historical_paired | new_overall_protocol_failure | 0 | 3 | 无效裁决/新口径重算逐图得失 |
| E_fixed_triple | historical_paired | overall_lost_correct | 18 | 19 | 无效裁决/新口径重算逐图得失 |

**结构/语义修正（不改变原始数值但改变解释）**：
- 修正无效裁决：E组 `genimage__Real__c1fd7045...`（Real/Tampered冲突）与 `eb_gen_057_ostrich__edited`（Real/Tampered冲突）由v1按原始标签计入总体/局部正确或错误，改为协议校验失败（不计正确/不计主动弃权）；`eb_gen_048_cat__original`（no_parseable_conclusion, Uncertain/None）由v1总体主动弃权/局部弃权改为协议校验失败。结果E总体正确154→153、主动弃权3→2、协议失败0→3、有效错误43→42；E局部TP44→43、FP39→38、主动弃权全部17→16、协议失败0→3、局部正确133→132；E定位/最终Tampered+定位正确40→39，相关IoU变化；其余六组正式裁决/局部计数原始数值不变（C PIM定位主口径按全60 zero-imputed重述为.5054/.4405）。
- 报告结构修正：原report中“总/局”等列名与实际统计不一致，现拆为独立总体表/局部表/同时判对表/定位表；D/E/G总体表不再混放局部检出/FP。
- PIM语义修正：原C PIM local_pred曾将 map>=0.5 写作Tampered/Not tampered并纳入局部检测/误报/F1；v2明确改名为“存在高响应区域”，C的正式局部裁决/F1/最终Tampered子集标为N/A，单列编辑高响应覆盖、未编辑比例、高响应面积、峰值与定位；数字同旧高响应统计，解释不再与正式篡改裁决混同。
- TruFor拆分：B的图级异常分数>=0.5判定与map>=0.5异常图定位分表；B原有指标数值不变；map候选IoU全60zero-imputed（B无缺失仍同值），非空区域另列。
- 定位主口径统一：全部60张编辑图为主分母，C全部编辑IoU由v1非空口径0.514/0.448改为全60 zero-imputed 0.5054/0.4405（B及D/G数值不变，E因无效裁决排除而变化）；非空区域IoU保留并标n。
- 自主调用复核：旧版仅按上一条消息是否含System判定autonomous/feedback；v2按控制器事件/元数据细分为模型自主首调/补测、控制器复核建议后模型自选、控制器协议纠错后动作、固定程序安排、重复跳过/未执行/不可靠；旧版F feedback120与G feedback215中，F的120实为120次复核建议后自选，G的215=214次复核建议后自选+1次协议/格式显式纠错要求后动作（E另有1次同类请求因重复测量被跳过），不是“控制器强制指定工具”。
- 结论影响：**原有核心结论不变**：D/F总体最高（161/153/160等修正后E153），E仍高召回伴随高假阳性（TP43/FP38、真图FP28、协议失败3），G弃权/耗时最高、局部弱于TruFor/PIM专家热图，PIM互补定位存在但净收益被假阳性/采纳抵消，主要瓶颈仍是证据采纳与最终裁决校准，F快判成本最低、深判相对快判成本收益不划算。仅E相关精确数值及配对检验/E-vs历史逐图计数微调、C PIM全编辑IoU主口径改为全60 zero-imputed（.5054/.4405）、以及Balanced Accuracy统一为“TPR/TNR均以对应真值全部样本为分母（弃权/协议失败/运行失败留分母）”：总体BA A .7625、D .8198→.8042、E .7500→.7437、F .8292→.8021、G .8224→.7417；局部BA B .7679、D .7405→.6976、E .7274→.6762、G .7357→.6036。PIM/TruFor/定位/自主统计语义/结构修正不改变核心定性结论；详见analysis.md§6。

## 11. 研究问题回答（修正版 v2）

### Q1. Agent 能否提升单专家总体或局部能力？
- 总体：D 161/200（弃权9、协议失败0、真图FP13） vs A 147/200；F 160/200（弃权16、真图FP10）；E 153/200（弃权2、协议失败3、真图FP28）；G 150/200（弃权25、真图FP9）。A overall误报8、Fake检出75/120。
- 局部：D TP 34/60、FP 12/140；E TP 43/60、FP 38/140；G TP 33/60、FP 11/140；B图级异常分数>=0.5 TP39/FP16、C高响应覆盖59/60/未编辑高响应121/140。
- 结论：相对PROBE，D（+14，p=0.0288）与F（+13，p=0.0241）显著提升总体；E修正后+6不显著（p见第8节），G+3且弃权25。局部上Agent精确率/FP优于PIM高响应，但召回低于PIM/TruFor热图；Agent最终Tampered子集IoU高于单专家全编辑IoU，说明Agent判Tampered时定位更准但更保守。

### Q2. 自主调用能否在保持/提升准确率的同时减少调用与耗时？
- F：自主首调200次、自主补测3次、复核建议后自选120次；实际执行323（均1.615），缓存全流程均值30.7s，总体160/200。
- G：自主首调200次、自主补测2次、复核建议后自选214次、协议纠错后动作1次；实际执行417（均2.085），均值110.4s，总体150/200、弃权25。
- 结论：F快判用更少调用/时间达到与D基本持平的总体（160 vs 161，配对p=1.0）；G自主深判调用比E少但LAST CHECK复核/后追调带来214次复核建议后自选调用，耗时高于E（110.4s vs 91.8s），未同时实现省调用与保准确。自主“省调用/省时”只在快判路径成立。

### Q3. 第三专家PIM是否有互补价值？
- 定位互补：TruFor/PIM专家原始热图在60编辑图上 both46、仅TruFor8、仅PIM3、并集57、共同漏检3；PIM高响应覆盖59/60、未编辑高响应121/140，峰值在未编辑接近饱和（均值0.813），不能当总体真伪分数。
- D vs E：总体161 vs 153（协议失败3），局部TP34 vs 43，局部FP12 vs 38，真图FP13 vs 28；调用400 vs600，耗时57.8s vs91.8s。E的PIM同区采纳63/109、PIM独立发现132，未编辑高响应过滤Not tampered 88/139，仍局部FP38/140。
- 结论：PIM提供真实互补定位信息并把E局部召回从34提高到43（修正后），但局部FP12→38、真图FP13→28、总体161→153（非显著），净收益被假阳性和证据采纳校准抵消；PIM的价值需依赖更严格的采纳/排除规则，而非简单固定三专家调用。

### Q4. 自主深判相对快判多花成本买到了什么？
- F 160/200、弃权16、耗时均值30.7s；G 150/200、弃权25、耗时110.4s（3.60x），多了局部Tampered/定位与独立synthesis；G局部TP33/60、FP11/140、编辑局部弃权14；F vs G配对本轮F净胜+10（p=0.121）。
- 结论：当前深判额外成本未换回总体提升，且弃权从16升至25；换回的是局部能力、suspicious_regions与结构化报告/独立synthesis。若未来仅需总体真伪且重视成本，快判性价比更高；深判应先修证据采纳/结案校准而非继续加长调查。

### Q5. 主要瓶颈：专家能力、工具选择、证据采纳还是最终裁决？
- D/E/G编辑漏判（有效漏判，不含协议失败）：D 26 = 专家自身漏检3+未调用可命中0+已调用命中未采纳23；E 16 = 3+0+13（另协议失败编辑1）；G 27 = 3+0+24。专家自身仅漏检3/60、未调用可命中0；漏判主体是已调用专家命中但最终未采纳。
- E证实行采样/假阳性仍是问题：E未编辑高响应仍局部FP38/140、真图FP28/80；G高弃权25/200、局部弃权14/60且同区PIM样本0/11最终Tampered；说明最终裁决的证据权衡/拒答校准是主要瓶颈。

### Q6. SFT重点建议
- 优先训练“已调用专家命中但最终未判Tampered/局部Uncertain”的证据采纳与结案校准；区分同区强可靠性TruFor、PIM高响应与自然结构/水印反例，降低未编辑图假阳性。
- 校准主动性/弃权阈值：G过保守（25/200弃权/25.5%局部弃权）而E过激进（真图FP28/80、局部FP38/140）；SFT目标应是保持高召回的同时减少FP并缩小过度弃权。
- 对LAST CHECK/协议纠错触发的追调与报告层：保留既有独立synthesis与一致性约束，同时优化工具选择效率；快判保持低成本高确定准确率；200张不入训练集，SFT前先评审本轮基线。

## 12. 交付与索引

- 修正版（v2.1 BA统一口径）：`summary.json`、`per_image.csv`、`per_image.json`、`report.md`、`analysis.md`、`cases.md`、`v1_v2_diff.md`、`v1_v2_diff.json`；旧版统计：`legacy_v1_14142/`（v1原始）与`legacy_v2_pre_ba_14142/`（V2未统一BA前）。
- 逐图修正语义见`per_image.csv`新增列（overall_outcome/local_outcome/failure_reason/raw_verdict/raw_local/valid_output等）；原始records/traces/专家测量不变。

