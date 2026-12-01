# Columbia Uncompressed — 25 张 TruFor 独立结果

15 张拼接图 + 10 张真图，沿用快判同一批 JPEG-q95。8 张快判已调用的 TruFor 结果直接复用（同权重、同预处理、同 cache key），其余 7 张拼接图 和 10 张真图补跑；每张单图推理，官方 camera2 mask 只做离线评分。

TruFor 协议：score>=0.5 记图级检出，map p>=0.5，IoU>=0.1 记定位命中。

## 总体

| 子集 | n | 图级检出 | 定位命中 | 两项都满足 |
|---|---:|---:|---:|---:|
| 拼接图（全部） | 15 | 15 | 14 | 14 |
| 其中：复用快判 8 张 | 8 | 8 | 8 | 8 |
| 其中：补跑 7 张 | 7 | 7 | 6 | 6 |
| 真图 | 10 | 1（误报） | — | — |

- 拼接图 IoU 均值 **0.710**；复用 8 张分数与快判记录最大差 **4.59e-07**。

## 快判漏掉的 7 张拼接图

| sample | TruFor score | >0.5 | IoU | 定位命中 | 两项都满足 | map high | 说明 |
|---|---:|:---:|---:|:---:|:---:|---:|---|
| `columbia__canong3_canonxt_sub_09__spliced` | 0.9982 | Y | 0.005 | N | N | 0.678 | 图级检出但未定位 |
| `columbia__canong3_canonxt_sub_12__spliced` | 0.9099 | Y | 0.319 | Y | Y | 0.981 | 图级检出且定位 |
| `columbia__canong3_kodakdcs330_sub_01__spliced` | 0.9999 | Y | 0.973 | Y | Y | 0.283 | 图级检出且定位 |
| `columbia__canong3_nikond70_sub_03__spliced` | 0.9601 | Y | 0.418 | Y | Y | 0.523 | 图级检出且定位 |
| `columbia__canong3_nikond70_sub_15__spliced` | 0.8353 | Y | 0.357 | Y | Y | 0.981 | 图级检出且定位 |
| `columbia__canonxt_kodakdcs330_sub_04__spliced` | 0.9999 | Y | 0.981 | Y | Y | 0.197 | 图级检出且定位 |
| `columbia__nikond70_canonxt_sub_04__spliced` | 0.9893 | Y | 0.172 | Y | Y | 0.350 | 图级检出且定位 |

- **7/7 图级检出**；**6/7 定位命中 IoU>=0.1**；**6/7 两项都满足**。
- 未定位的是 **columbia__canong3_canonxt_sub_09__spliced**：score 0.9982，但 IoU 0.005；其高响应面积很大但落在 camera2 区域之外，热图单列为 `cases/fast_missed_no_localization_*`。
- 其余 6 张的 IoU：canong3_canonxt_sub_12 0.319, canong3_kodakdcs330_sub_01 0.973, canong3_nikond70_sub_03 0.418, canong3_nikond70_sub_15 0.357, canonxt_kodakdcs330_sub_04 0.981, nikond70_canonxt_sub_04 0.172。

## 8 张复用结果

| sample | 快判 TruFor score | 本次 score | 差 | IoU |
|---|---:|---:|---:|---:|
| `columbia__canong3_canonxt_sub_02__spliced` | 0.993170 | 0.993170 | 0.00e+00 | 0.952 |
| `columbia__canong3_canonxt_sub_04__spliced` | 0.999851 | 0.999851 | 0.00e+00 | 0.975 |
| `columbia__canong3_canonxt_sub_07__spliced` | 0.998573 | 0.998573 | 0.00e+00 | 0.966 |
| `columbia__canong3_canonxt_sub_16__spliced` | 0.999927 | 0.999927 | 0.00e+00 | 0.969 |
| `columbia__canong3_kodakdcs330_sub_21__spliced` | 0.998812 | 0.998812 | 0.00e+00 | 0.903 |
| `columbia__canong3_kodakdcs330_sub_23__spliced` | 0.985705 | 0.985705 | 0.00e+00 | 0.875 |
| `columbia__canonxt_kodakdcs330_sub_14__spliced` | 0.999873 | 0.999873 | 0.00e+00 | 0.966 |
| `columbia__nikond70_kodakdcs330_sub_06__spliced` | 0.997480 | 0.997480 | 0.00e+00 | 0.818 |

## 真图（10 张）

| sample | score | >0.5 | map high | 最大高响应位置 | 归一化 bbox |
|---|---:|:---:|---:|---|---|
| `columbia__canong3_02_sub_02__authentic` | 0.3116 | N | 0.0033 | 上中区域 | [0.52, 0.174, 0.633, 0.217] |
| `columbia__canong3_05_sub_01__authentic` | 0.1373 | N | 0.0103 | 右边缘窄条 | [0.972, 0.0, 1.0, 0.653] |
| `columbia__canong3_08_sub_05__authentic` | 0.2509 | N | 0.0104 | 右边缘窄条 | [0.976, 0.34, 1.0, 0.905] |
| `columbia__canonxt_02_sub_01__authentic` | 0.0901 | N | 0.0001 | 左边缘窄条 | [0.015, 0.835, 0.023, 0.846] |
| `columbia__canonxt_02_sub_06__authentic` | 0.0413 | N | 0.0017 | 中左区域 | [0.102, 0.495, 0.167, 0.572] |
| `columbia__canonxt_05_sub_02__authentic` | 0.0508 | N | 0.0127 | 下右区域 | [0.826, 0.762, 0.882, 0.966] |
| `columbia__nikond70_05_sub_02__authentic` | 0.4621 | N | 0.0118 | 下右区域 | [0.827, 0.872, 1.0, 1.0] |
| `columbia__nikond70_08_sub_01__authentic` | 0.3485 | N | 0.0354 | 上右区域 | [0.861, 0.047, 1.0, 0.342] |
| `columbia__kodakdcs330_02_sub_01__authentic` | 0.7361 | Y | 0.0206 | 右边缘窄条 | [0.975, 0.0, 1.0, 0.523] |
| `columbia__nikond70_11_sub_04__authentic` | 0.1586 | N | 0.0088 | 下右区域 | [0.476, 0.683, 1.0, 1.0] |

- 图级分数 >0.5 的真图：**1/10**（columbia__kodakdcs330_02_sub_01__authentic）。
- 原图高响应面积 >=1%：**6/10**（columbia__canong3_05_sub_01__authentic, columbia__canong3_08_sub_05__authentic, columbia__canonxt_05_sub_02__authentic, columbia__nikond70_05_sub_02__authentic, columbia__nikond70_08_sub_01__authentic, columbia__kodakdcs330_02_sub_01__authentic）。高响应主要集中在边缘窄条或画面下方的背景带，需结合原图与热图判断，不能当作编辑区域证据。
- 唯一的真图分数误报 `kodakdcs330_02_sub_01`（0.7361）除右边缘窄条外，底部椅脚/轮子也有若干小高响应连通域（见 `cases/authentic_score_fp_*`），不是连贯的编辑区域。

## 结论与下一步

**7 张快判漏检里，TruFor 图级检出 7/7、定位命中 6/7、两项都满足 6/7。** 独立 TruFor 对这批漏检有明确补充价值；尤其 6 张的 camera2 IoU 在 0.17–0.98，说明不只是图级分数高。唯一例外是 sub_09：图级分数 0.998，但 IoU 0.005，高响应落在 camera2 之外，不能算定位证据。

因此值得进入下一步“固定提供 TruFor 证据的快判对照”，但应先处理两点：(1) sub_09 这类高响应但不在编辑区的样本，不能只给分数，要同时给区域；(2) 真图有 1/10 图级误报（kodakdcs330_02_sub_01，score 0.736），若快判直接采信 TruFor 分数会引入误报。对照时应保持 Agent 自主判决，把 TruFor 分数/区域作为固定证据而不是直接标签。

## 产物

- `trufor_full/{report.json,raw/,cache/}`：25 张推理结果；cache 中 8 张为快判复用；
- `trufor_analysis/{per_image.csv,fast_missed7.csv,summary.json,report.md,heatmaps/,cases/}`；
- 工具：`scripts/{build_columbia_trufor_inputs,analyze_columbia_trufor}.py`，推理复用 `scripts/trufor_editbench_dev15_eval.py`。

## 边界

只跑 TruFor 独立评测；未改 Agent/规则/阈值，未训练，FIRST LOOK 保持关闭。样本为 15+10 自动预筛开发集，未经人工盲审；官方 camera2 是相机来源区域，不是二值人工编辑 mask。
