# Community Forensics 384 在 MNW/DIV2K q95 上的独立评测

2026-12-01，单卡 RTX 4080。只做独立评测，未训练、未改 Agent 规则、FIRST LOOK 保持关闭。

## 结论

**Community Forensics（CF）不能补回 PROBE 在 MNW 整图生成上的漏检。**

- PROBE 漏掉的 6 张生成图，CF 补回 **0 张**（6 张的 CF 分数均 ≤ 0.154）。
- CF 自身总体 TPR **45.0%**（36/80），明显低于 PROBE 的 **92.5%**（74/80）；
  AUROC **0.771** vs **0.994**。
- 真图侧：CF 新增 1 张误报（DIV2K 0879，CF 0.629），同时“放过”了 PROBE 误报的
  另一张（DIV2K 0857，CF 0.0011）。两者没有共同误报；按 OR 融合真图误报会从
  1/20 升到 2/20，而生成图召回仍是 92.5%，即**没有任何互补收益**。

因此本轮不建议把 CF 作为 MNW 的整图第二专家。

## 权重与协议

- 模型：`OwensLab/commfor-model-384`，revision
  `6076002bf0d9dd37537f965ee2f06f826c333b61`。
- 代码：`JeongsooP/Community-Forensics`，commit
  `ee5b71d43db0f3779e1edd64ee927b13f2dd6ad4`。
- 预处理器：`OwensLab/commfor-data-preprocessor`，revision
  `3540a3f0d688f8bf492a8aed48613b891f88047e`。
- 本地权重：`third_party/community_forensics/model_384/model.safetensors`，
  87,262,324 bytes，sha256
  `b89f36275f3bf5e2b040eee36597a8f19db051bff9a473a9cf7b2466284fb387`；
  `config.json` sha256
  `877416e73aac0fdbc1be723f5ddf674e78a2350305865ad9031564b287b60147`。
- 架构：timm `vit_small_patch16_384.augreg_in21k_ft_in1k`，`num_classes=1`；
  官方 state dict 的 `vit.` 前缀剥离后 strict 加载，无缺失/多余键。
- 预处理（官方 `get_transform(mode="test")`）：`Resize(440)` →
  `CenterCrop(384)` → `ToTensor`（0–1）→ ImageNet mean/std。
- 输出：logit 做一次 sigmoid，分数越高越倾向 AI 生成；阈值 **0.5**。
- 输入：`dataset/mnw_div2k/inputs_manifest.json` 中 `condition=="jpeg_q95"` 的
  100 张，4 个 MNW 生成器各 20 张 + DIV2K 真图 20 张。
- PROBE 对照：复用 `sft_data/g8_external_eval/dev1_probe_20261026_2132/scores.jsonl`
  的 q95 分数，按 `variant_id` 逐图对齐；PROBE 阈值同为 0.5。复算的
  PROBE 分组 TPR（.95/1.00/.90/.85）与既有汇总一致。

**管线校验**：用官方仓库 `test_images/` 的样例图复跑，CF 分数
`00000274.png = 0.9988`、`00000845.png = 0.9569`，与官方 notebook 给出的
`0.9988`、`0.9569` 完全一致，说明权重加载、预处理和 sigmoid 方向均正确。
`00000420.png` 下载被截断，未用于校验。

## 总体结果（80 生成 + 20 真图）

| 专家 | TPR | TNR | 平衡准确率 | AUROC |
|---|---:|---:|---:|---:|
| Community Forensics 384 | **0.450** | 0.950 | 0.700 | **0.771** |
| PROBE | **0.925** | 0.950 | 0.938 | **0.994** |

- 两者判定一致 60/100。
- OR 融合：TPR 0.925（无提升），TNR 0.900（多 1 张误报）。
- AND 融合：TPR 0.450，TNR 1.000（CF 把 PROBE 的一半真阳性压掉）。

## 分组结果（每组 20 生成 + 同一批 20 真图）

| 生成器 | CF TPR | PROBE TPR | CF AUROC | PROBE AUROC | CF 平衡准确率 | PROBE 平衡准确率 |
|---|---:|---:|---:|---:|---:|---:|
| Adobe_Firefly_v4 | 0.65 | 0.95 | 0.863 | 0.995 | 0.800 | 0.950 |
| ByteDance_Seedream_v4 | 0.65 | 1.00 | 0.893 | 1.000 | 0.800 | 0.975 |
| Google_Imagen4 | 0.25 | 0.90 | 0.665 | 0.990 | 0.600 | 0.925 |
| Midjourney_v7 | 0.25 | 0.85 | 0.665 | 0.990 | 0.600 | 0.900 |

TNR 两组共用同一批 20 张 DIV2K，均为 0.95。

CF 分数呈明显双峰：Adobe / ByteDance 的中位数分别为 0.819 / 0.840，但
Imagen4 / Midjourney 仅 0.043 / 0.085；后两组分别有 11/20、10/20 的生成图
CF 分数 < 0.1。CF 不是“整体偏保守”，而是对这两个生成器大量给出接近 0 的分数。

## 补回 / 漏检 / 误报

| 类别 | 数量 | 明细 |
|---|---:|---|
| CF 补回 PROBE 漏检 | **0 / 6** | — |
| CF 漏、PROBE 判对 | **38** | Adobe 6、ByteDance 7、Imagen4 13、Midjourney 12 |
| 双方共同漏检 | **6** | Adobe 1、Imagen4 2、Midjourney 3 |
| 双方共同检出 | 36 | — |
| CF 新增真图误报 | **1** | DIV2K 0879（CF 0.6290，PROBE 0.0063） |
| PROBE 误报、CF 判对 | 1 | DIV2K 0857（CF 0.0011，PROBE 0.5684） |
| 共同真图误报 | 0 | — |

6 张双方共同漏检及其分数：

| sample | CF | PROBE |
|---|---:|---:|
| Adobe_Firefly_4_232dcb0b0a0f4c1b97e2b283b | 0.0023 | 0.4255 |
| Google_Imagen4_24297c7685064a4c9a5ef39e7 | 0.0229 | 0.0155 |
| Google_Imagen4_d3ec616aa90b40239866c0220 | 0.1540 | 0.4581 |
| Midjourney_v7_150f2be811e04c2fad6a29d25 | 0.0003 | 0.4900 |
| Midjourney_v7_b6bfa586ff214cc9b5eea29d4 | 0.0566 | 0.1936 |
| Midjourney_v7_c52f9e42b30446178ba1a068b | 0.0010 | 0.3274 |

## 解释与边界

- q95 不是 CF 漏检的主因。补充诊断（每生成器前 10 张 + 10 张真图）：CF 生成图
  平均分 original 0.586、q95 0.601；真图平均分 original 0.272、q95 0.091。
  q95 主要压低真图分数，并未压低生成图分数。
- 官方样例的精确复现说明管线无误；本轮结论是模型在这些 MNW 生成器上的真实
  表现，不是预处理或权重加载问题。
- 每生成器仅 20 张，单阈值、单中心裁剪、无 TTA；不据此估计 CF 论文基准或
  总体泛化能力。这里只回答本项目关心的 MNW q95 子集。
- 未训练、未调阈值、未接入 Agent、未改规则；FIRST LOOK 保持关闭。

## 产物

- `sft_data/commfor_mnw_20261201/per_image.csv`：CF 逐图分数与判定。
- `sft_data/commfor_mnw_20261201/comparison.csv`：CF / PROBE 逐图对齐，
  100 行，含 `variant_id, group, generator, label, source_id, cf_score,
  cf_predicted, probe_score, probe_predicted, path`。
- `sft_data/commfor_mnw_20261201/scores.jsonl`、`metrics.json`、
  `run_meta.json`、`report.md`。
- 工具：`scripts/commfor_mnw_eval.py`、`scripts/commfor_mnw_compare.py`。

## 对 GenImage 对照的建议

**可以做，但只限一次低成本的 dev 诊断，不建议扩到全量，也不建议据此接入 Agent。**

- 现有 `sft_data/g8_external_eval/genimage_dev_20261102/scores_probe_only.jsonl`
  已有 6,299 张（5,599 生成 + 700 真图）的 PROBE 分数；CF 全量跑完约 4–5 分钟，
  可直接判断 CF 是“只在 MNW 弱”还是“整体弱”。
- 若 GenImage 上同样补不回 PROBE 漏检、且 AUROC 明显低于 PROBE，则可正式淘汰
  CF 作为整图专家；若 GenImage 上表现强，也只值得考虑 GenImage 专用，不解决
  本轮 MNW 的问题。
- 优先级低：本轮已经证明 CF 对目标缺口（MNW 整图漏检）没有贡献，GenImage
  诊断只影响“是否彻底淘汰 CF”，不影响当前 Agent 配置。
