# 200 张开发集：单专家与固定阈值融合基线

复用 `sft_data/independent_expert_20261127/per_sample.csv` 的现有专家分数；不加载 Qwen、不重跑专家。阈值均为 0.5。

总体真值：Real 60（Real 30 + AutoSplice authentic 30）；Fake 140（GenImage generated 80 + AutoSplice forged 60）。

| 方法 | 判对/200 | 真图误报/60 | 生成图检出/80 | 局部篡改检出/60 | 弃权 |
|---|---:|---:|---:|---:|---:|
| 单 PROBE ≥0.5 | 167/200 (0.835) | 10/60 | 74/80 | 43/60 | 0 |
| 单 TruFor ≥0.5 | 100/200 (0.500) | 12/60 | 11/80 | 41/60 | 0 |
| 融合 OR（任一≥0.5） | 172/200 (0.860) | 20/60 | 74/80 | 58/60 | 0 |
| 融合 AND（两者≥0.5） | 95/200 (0.475) | 2/60 | 11/80 | 26/60 | 0 |

## 读法

- 单 PROBE 对 AutoSplice forged 判 Fake，是因为整图分数高，不代表局部定位；单 TruFor 对 GenImage generated 大多判 Real，因为其图像级 score 是局部篡改检测，不是整图生成分数。
- OR 融合把任一专家过阈值都判 Fake；AND 要求两者都过阈值。两者均无弃权，因此准确率不能与 Agent 的弃权口径直接等同。
- 后续 Agent 汇总会把弃权计入分母；与这些二值基线比较时，同时给 coverage。

逐图：`per_sample.csv`；完整指标：`report.json`。
