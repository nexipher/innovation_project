# §14.171 五组泛化能力摸底测试报告（pilot50，2026-12-22）

- 分支：`codex/deep-investigation-audit`（未合并 main）
- 目标：新增五数据集/新任务局部编辑条件下的独立 50 图五组摸底（A 单 PROBE、B 单 TruFor、C 单 PIM、D Agent 快判、E Agent 深判），保持现有鉴伪策略、提示词、专家阈值、模型权重与控制器裁决逻辑不变。
- 数据隔离：推理阶段只提供匿名 `sample_id + image + batch`（`manifests/samples_50.json`）；离线真值 `masks/offline` 由 `truth_50.json` 按 `sample_id` join，从未进入推理输入。
- 统计口径：主指标 46 张具有明确真值与 `score_primary=true` 的样本（总体 Real 10 / Fake 36；局部 Tampered 31 / Not tampered 15）；4 张 CORD 仅作隐私处理观察，不计入分类指标。弃权保留在准确率/召回/TNR 分母并单列；系统执行失败与模型主动弃权分开。
- 数据集库存：见 `DATASET_INVENTORY.md` 与 `dataset_inventory.csv`（新增数据/zip/SHA256SUMS 均不纳入 Git；审核工作台及含原图产物独立打包在云端 zip）。

## 1. 运行配置与执行完成度

| 组 | 配置/模型 | 执行方式 | 完成 | 关键配置 |
|---|---|---|---|---|
| A | PROBE-DINOv2 单专家 | 独立 2 批×25 | 50/50，0 fail | 原图整图 score；阈值 0.5；5 档 band/direction |
| B | TruFor 单专家 | 独立 2 批×25（每批一个批量前向） | 50/50，0 fail | score 阈值 0.5；map>=0.5 候选/定位；异常图+可靠性图存盘 |
| C | PIM 单专家 | 独立 2 批×25 | 50/50，0 fail | 无图级分数；响应图与候选；阈值诊断 0.5/0.75/0.9 另列 |
| D | Agent 快判 `fast_batch_c6`（Qwen3-VL-8B-Instruct 固定 revision，BF16/greedy/non-thinking，shared_batch c6） | 2 批×25，`scripts/run_fast_batch_c6.py` | 50/50，0 fail | 保持现有快判策略/工具池/自主调用/提前结案/复核；fast 模式不输出 local/synthesis（既有行为） |
| E | Agent 深判 `deep_vllm_d`（vLLM 0.35 HTTP，c4，Prefix Cache on，Batch Invariance on，FLASH_ATTN，Qwen3-VL-8B-Instruct） | 2 批×25，`scripts/run_deep_profile.py --profile D` | 50/50，0 fail | 保留 LAST CHECK、candidate_exclusion、独立 synthesis、§14.169 最终一致性检查、§14.170 修正后只读审计 |

- 共享缓存：A 产出 `expert_measurements/probe_cache.json`；B/C 产出本轮专用 `cache/trufor_raw`（50）与 `cache/pim_raw`（50）；D/E 复用同一缓存。Agent 只有实际请求某专家后才获得对应证据（PROBE 结果由 `probe_cache` 提供，TruFor/PIM 由共享 raw cache 提供；未请求不投递）。
- 每批保存：`run_meta.json`（配置/模型/代码提交/缓存/环境/耗时/显存）、`records.json`/`records.jsonl`、`traces/`（D/E）、专家结果与热图、`progress.log` 或 `progress.txt`、`progress.jsonl`、`batch_done.json`；单专家批次有 `summary.json`。D/E 支持 batch 级断点续跑（已存在 `batch_done.json` 时跳过）。
- 阶段提交：数据集登记+审计归因修复、单专家 A/B/C、快判 D、深判 E、最终分析文档分别提交并推送到 `codex/deep-investigation-audit`；未合并 main。

### 1.1 样本构成与真值口径

| 数据集 | n | 总体标签 | 局部标签 | mask_kind | 是否计入主指标 |
|---|---|---|---|---|---|
| FakeFlickr | 20 | Real 5 / Fake 15（R/G/T/E 各5） | Not tampered 10 / Tampered 10 | request（10张编辑图） | 是 |
| COVERAGE | 10 | Real 5 / Fake 5（R5/T5） | Not tampered 5 / Tampered 5 | forged（5张T图） | 是 |
| OpenForensics | 8 | Fake 8（T8） | Tampered 8 | face_region（8张） | 是 |
| DocTamper | 8 | Fake 8（T8） | Tampered 8 | text（8张） | 是 |
| CORD | 4 | 无篡改真值（隐私处理观察） | 无 | 无 | 否，仅专项观察 |

- 计数汇总：主指标 46 = Real 10 / Fake 36；局部 Not tampered 15 / Tampered 31。FakeFlickr 作为新增跨域综合集，其余新增数据集分别检验复制移动、人脸、小文字和票据隐私处理。
- 运行环境：单卡 RTX 4090 48GB（总显存 49140 MB），A→B→C→D→E 顺序执行；所有 50/50 完成且 0 运行失败、0 系统执行失败。D/E traces 均按 §14.170 修正后的只读审计回放（不改 final_verdict、不向模型投递审计信息）。
- 代码版本：A/B/C 结果对应阶段 2 提交 `63380205`；D 对应阶段 3 提交 `9baea02b`；E 对应阶段 4 提交 `09bb990e`；分析/报告代码在阶段 5 提交。模型权重固定为 Qwen3-VL-8B-Instruct revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`（BF16/greedy/non-thinking）。

## 2. 六.1 总体真假判断（单 PROBE vs Agent 快判 vs Agent 深判）

| 组 | n | 正确 | 错误 | 主动弃权 | 系统失败 | Accuracy | 非弃权Acc | BA | Fake P | Fake R | Fake F1 | Real FP | Fake 检出 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A_probe | 46 | 19 | 27 | 0 | 0 | 0.4130 | 0.4130 | 0.6250 | 1.0000 | 0.2500 | 0.4000 | 0/10 | 9/36 |
| D_fast | 46 | 26 | 17 | 3 | 0 | 0.5652 | 0.6047 | 0.7222 | 1.0000 | 0.4444 | 0.6154 | 0/10 | 16/36 |
| E_deep | 46 | 23 | 18 | 5 | 0 | 0.5000 | 0.5610 | 0.6444 | 1.0000 | 0.3889 | 0.5600 | 0/10 | 14/36 |
| always-Fake 基线 | 46 | 36 | N/A | N/A | N/A | 0.7826 | 0.7826 | 0.5000 | 0.7826 | 1.0000 | 0.8780 | 10/10 | 36/36 |

- 口径：Accuracy=正确/46；非弃权准确率=正确/(正确+错误)；BA=(TPR+TNR)/2，其中 TPR=TP/全部Fake36、TNR=T N/全部Real10（弃权/失败留分母）；Precision=TP/(TP+FP)，F1 由 Precision/Recall 标准式得到。
- 46 张中 Fake 占 36/46=78.3%，始终判 Fake 的简单基线 Accuracy 0.7826、BA 0.5、F1 0.878；因此不能只看 Accuracy——需同时观察 BA、真假召回、误报与弃权。
- 结果要点：三组在 Real 10 张上几乎没有误报（A/D Real FP 0/10；E 0/10 但 1 张弃权）；Fake 36 张召回偏低（A 9/36=25.0%，D 16/36=44.4%，E 14/36=38.9%），所以三组 Accuracy 均低于始终判 Fake 的 0.7826。按 BA 排序 D 0.7222 > E 0.6444 > A 0.6250；D 快判同时更省时、弃权更少，整体优于 E 深判（E 的增量在局部标签和独立 synthesis，但本次局部指标也低于 B 单 TruFor）。

### 2.1 按数据集/四类图像

| 数据集 | n | A correct | A abst | D correct | D abst | E correct | E abst |
|---|---|---|---|---|---|---|---|
| COVERAGE | 10 | 6/10 (0.600) | 0 | 7/10 (0.700) | 1 | 7/10 (0.700) | 1 |
| DocTamper | 8 | 0/8 (0.000) | 0 | 0/8 (0.000) | 1 | 0/8 (0.000) | 2 |
| FakeFlickr | 20 | 13/20 (0.650) | 0 | 13/20 (0.650) | 1 | 12/20 (0.600) | 2 |
| OpenForensics | 8 | 0/8 (0.000) | 0 | 6/8 (0.750) | 0 | 4/8 (0.500) | 0 |

| 真值类型 | n | A 总体 | D 总体 | E 总体 |
|---|---|---|---|---|
| R | 10 | 10/10 | 10/10 | 9/10 |
| G | 5 | 2/5 | 2/5 | 2/5 |
| T | 26 | 3/26 | 10/26 | 8/26 |
| E | 5 | 4/5 | 4/5 | 4/5 |

- R=Real/Not tampered、G=Fake/Not tampered、T=Fake/Tampered、E=Fake/Tampered（T/E 的 Fake 是数据集真实性标签口径，包含真实底图局部编辑）。

## 3. 六.2 局部编辑判断（B 单 TruFor vs E Agent 深判）

| 组 | n | 正确 | 错误 | 主动弃权 | 系统失败 | Acc | P | R | F1 | 编辑检出 | 未编辑FP | 编辑弃权 | 未编辑弃权 | 总体&局部同对 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B_trufor | 46 | 27 | 19 | 0 | 0 | 0.5870 | 0.8750 | 0.4516 | 0.5957 | 14/31 | 2/15 | 0 | 0 | N/A |
| E_deep | 46 | 21 | 15 | 10 | 0 | 0.4565 | 1.0000 | 0.2581 | 0.4103 | 8/31 | 0/15 | 8 | 2 | 18 |

- D 快判按既有 fast 模式只输出总体 verdict，不输出局部标签/独立 synthesis，因此不参与局部比较；局部对比为 B 单 TruFor（score>=0.5 判 Tampered）vs E 深判最终 local_manipulation。
- 弃权者保留在局部准确率/召回/TNR 分母中；上表同时列出编辑/未编辑弃权数；精确率分母为有效预测 Tampered（弃权/失败不入 TP/FP）。

### 3.1 按掩码类型/编辑类型的局部表现

| mask_kind | n | B TruFor | E 深判 |
|---|---|---|---|
| face_region | 8 | 8/8 (1.000), abst=0, err=0 | 4/8 (0.500), abst=2, err=2 |
| forged | 5 | 2/5 (0.400), abst=0, err=3 | 2/5 (0.400), abst=1, err=2 |
| none | 15 | 13/15 (0.867), abst=0, err=2 | 13/15 (0.867), abst=2, err=0 |
| request | 10 | 3/10 (0.300), abst=0, err=7 | 2/10 (0.200), abst=3, err=5 |
| text | 8 | 1/8 (0.125), abst=0, err=7 | 0/8 (0.000), abst=2, err=6 |

- 掩码语义：FakeFlickr `request`（生成式编辑请求区域）、COVERAGE `forged`（复制移动伪造目标区）、OpenForensics `face_region`（人脸标注区域）、DocTamper `text`（文字/数字掩码）；不要把 request/face_region 当作实际编辑像素 mask。

### 3.2 按数据集局部表现（B vs E）

| 数据集 | n | B TruFor 局部 | E 深判 局部 |
|---|---|---|---|
| COVERAGE | 10 | 6/10 (acc=0.600, 编辑检出=2/5, 未编辑FP=1/5, abst=0) | 7/10 (acc=0.700, 编辑检出=2/5, 未编辑FP=0/5, abst=1) |
| DocTamper | 8 | 1/8 (acc=0.125, 编辑检出=1/8, 未编辑FP=0/0, abst=0) | 0/8 (acc=0.000, 编辑检出=0/8, 未编辑FP=0/0, abst=2) |
| FakeFlickr | 20 | 12/20 (acc=0.600, 编辑检出=3/10, 未编辑FP=1/10, abst=0) | 10/20 (acc=0.500, 编辑检出=2/10, 未编辑FP=0/10, abst=5) |
| OpenForensics | 8 | 8/8 (acc=1.000, 编辑检出=8/8, 未编辑FP=0/0, abst=0) | 4/8 (acc=0.500, 编辑检出=4/8, 未编辑FP=0/0, abst=2) |

- 关键差异：OpenForensics 上 B 8/8 全对，而 E 只有 4/8；DocTamper 上 B 1/8、E 0/8；FakeFlickr 上 B 12/20、E 10/20。E 局部精确率 1.0 但召回仅 8/31 且弃权 10 张，说明“少报/弃权换精确”并未转化为局部准确率优势。
## 4. 六.3 定位能力（B 单 TruFor / C 单 PIM / E Agent 深判）

| 方法 | 编辑n | 非空定位框 | 非空率 | 命中(bbox IoU>=0.1) | IoU bbox(全) | IoU mask(全) | IoU bbox(非空) | IoU mask(非空) | mask覆盖率(非空) |
|---|---|---|---|---|---|---|---|---|---|
| B TruFor | 31 | 31 | 1.000 | 21/31 (0.677) | 0.3772 | 0.2465 | 0.3772 | 0.2465 | 0.7389 |
| C PIM | 31 | 31 | 1.000 | 21/31 (0.677) | 0.3498 | 0.2371 | 0.3498 | 0.2371 | 0.6600 |
| E 深判 | 31 | 8 | 0.258 | 8/31 (0.258) | 0.1719 | 0.1365 | 0.6660 | 0.5290 | 0.8107 |

说明：主分母为全部 31 张编辑图（无输出区域按 IoU=0、hit=false）；非空子集为成功输出预测区域（B/C 为 map>=0.5 高响应框，E 为最终 suspicious_regions）；`mask覆盖率`=预测 bbox 覆盖真值掩码像素比例；`IoU_mask`=预测 bbox 矩形与 mask 的 IoU（沿用既有 §14.112 口径）。D 快判按既有 fast schema 不输出局部标签/定位框，不列入定位对比。

### 4.1 按 mask_kind 分开

| mask_kind | B TruFor | C PIM | E 深判 |
|---|---|---|---|
| request | 7/10 hit=0.70 IoU=0.318/0.260 | 6/10 hit=0.60 IoU=0.269/0.255 | 2/10 hit=0.20 IoU=0.053/0.035 |
| forged | 4/5 hit=0.80 IoU=0.519/0.440 | 4/5 hit=0.80 IoU=0.494/0.433 | 2/5 hit=0.40 IoU=0.382/0.292 |
| face_region | 7/8 hit=0.88 IoU=0.574/0.323 | 7/8 hit=0.88 IoU=0.525/0.311 | 4/8 hit=0.50 IoU=0.361/0.302 |
| text | 3/8 hit=0.38 IoU=0.166/0.033 | 4/8 hit=0.50 IoU=0.186/0.018 | 0/8 hit=0.00 IoU=0.000/0.000 |

- C PIM 未编辑图高响应：n=15，阈值0.5 15、0.75 13、0.9 8；峰值均值 0.874，高响应面积均值 0.0678。PIM 仅作定位/异常响应诊断，不构造图级分数或正式局部裁决。

| PIM 阈值诊断 | n | hit | hit_rate | IoU bbox all |
|---|---|---|---|---|
| 0.5 | 31 | 21 | 0.677 | 0.3498 |
| 0.75 | 31 | 16 | 0.516 | 0.2482 |
| 0.9 | 31 | 11 | 0.355 | 0.1758 |

- 定位结论：B/C 在全部 31 张编辑图上均输出非空高响应框（非空率 100%）且 hit 21/31（67.7%）；E 只有 8/31 输出 suspicious_regions，但非空时 IoU 0.666 / mask覆盖率 0.811 高于 B/C。按 mask_kind：face_region B/C 7/8，E 4/8；forged B/C 4/5，E 2/5；request B 7/10、C 6/10、E 2/10；text B 3/8、C 4/8、E 0/8。PIM 在未编辑图上高响应普遍（阈值0.5时 15/15，0.9时仍有8/15），不能直接做图级或独立局部裁决。
## 5. 六.4 调用及运行成本

| 组 | n | 总墙钟s | 单图摊销s | 图/h | P50s(单会话) | P95s | 峰值VRAM MB |
|---|---|---|---|---|---|---|---|
| A 单PROBE | 50 | 51.40 | 1.028 | 3501.74 | 0.15 | 0.25 | 2674 |
| B 单TruFor | 50 | 31.15 | 0.623 | 5778.49 | 0.57 | 0.60 | 7466 |
| C 单PIM | 50 | 15.50 | 0.310 | 11610.66 | 0.12 | 0.26 | 1682 |
| D Agent快判 | 50 | 999.88 | 19.998 | 180.02 | 110.71 | 168.10 | 36359.1 |
| E Agent深判 | 50 | 2094.79 | 41.896 | 85.93 | 135.73 | 242.68 | 49091.1 |

- 单专家 A/B/C 为独立测量成本（本轮专用缓存由 B/C 实际前向写入；A PROBE 无 raw cache，写 probe_cache）；D/E 为共享缓存复用后的 Agent 成本。A/B/C 的墙钟包含模型加载/批量进程开销，A/B/C 单图 p50 由逐图实际耗时统计；D/E P50/P95 为单会话墙钟，吞吐按批墙钟计。
| 组 | 首调 | 调用专家数分布 | 各工具实际执行 | 总调用 | 调用/图 | PIM调用 | 格式重试 | 校验失败 | 独立synthesis | 请求归因(trigger) | 自主追加 | LAST CHECK补测 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D 快判 | {"probe": 50} | {"1": 10, "2": 26, "3": 14} | {"probe": 50, "trufor": 40, "pim": 14} | 104 | 2.080 | 14 | 16 | 0 | 0/50 | {"first_call": 50, "fast_real_review_retest": 39, "post_verdict_autonomous": 14, "proactive_investigation": 1} | 15 | 0 |
| E 深判 | {"probe": 50} | {"2": 48, "3": 2} | {"probe": 50, "trufor": 50, "pim": 2} | 102 | 2.040 | 2 | 7 | 0 | 50/50 | {"first_call": 50, "last_check_retest": 52} | 0 | 52 |


| 组 | 首 verdict 数 | 最终总体标签较首 verdict 改变 | 最终局部标签较首 verdict 改变 | 模型轮次均值 | 轮次P50 | 轮次P95 | 请求状态计数 | 请求失败 | 未执行请求 |
|---|---|---|---|---|---|---|---|---|---|
| D 快判 | 50 | 9 | 0 | 3.90 | 4.0 | 5.0 | {"executed": 104} | 0 | 0 |
| E 深判 | 50 | 9 | 25 | 4.82 | 5.0 | 6.0 | {"executed": 102} | 0 | 0 |

- 成本结论：A/B/C 独立测量很快（墙钟含每批模型加载；A 两批加载 25.97s+15.99s，B 批量前向 13.41s+15.06s，C 7.60s+7.89s），但需要单独部署专家；D 快判 999.88s（180.0 图/h，单图摊销 20.0s，峰值 36.4GB）约比 E 深判 2094.79s（85.9 图/h，单图摊销 41.9s，峰值 49.1GB）快 2.10×、显存低 12.7GB。E 的额外成本主要来自每图 probe→LAST CHECK 补测 TruFor（50 图 52 次补测请求，模型轮次均值 4.82）以及 50/50 独立 synthesis；D 无 local/synthesis 但格式重试 16 次（E 7 次），两者 verdict 校验失败均 0。
- 说明：D/E 请求触发计数中，`first_call=50` 是每图 probe 首次调用；D 的 `fast_real_review_retest=39` 是既有 fast Real 复核补测，`post_verdict_autonomous=14`+`proactive_investigation=1` 共 15 次自主追加；E 的 `last_check_retest=52` 对应 50 次 TruFor + 2 次 PIM 的 LAST CHECK 后补测（不是 52 次额外重复调用）。D/E 的 `request_status_counts` 仅 executed，失败/未执行为 0。
## 6. 七 新增数据集专项分析

### 6.1 FakeFlickr（20：R5/G5/T5/E5）

| 组 | n | PROBE均值 | PROBE判Fake | TruFor判Tampered | TruFor强候选 | TruFor请求掩码命中 | PIM高响应面积均值 | PIM命中 | D总体正确 | E总体正确 | E局部正确 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| R | 5 | 0.000 | 0/5 | 0/5 | 0/5 | 0/5 | 0.0912 | 0/5 | 5/5 | 4/5 | 4/5 |
| G | 5 | 0.411 | 2/5 | 1/5 | 0/5 | 0/5 | 0.0861 | 0/5 | 2/5 | 2/5 | 4/5 |
| T | 5 | 0.400 | 2/5 | 1/5 | 0/5 | 3/5 | 0.0506 | 3/5 | 2/5 | 2/5 | 1/5 |
| E | 5 | 0.797 | 4/5 | 2/5 | 0/5 | 4/5 | 0.06 | 3/5 | 4/5 | 4/5 | 1/5 |

说明：G 为纯 AI 生成（无编辑），T 真实底图编辑，E 生成底图再编辑；TruFor/PIM 对 G vs E 的区分看 B/F/G组分数/高响应与 E组；Agent 对 G 应判 Fake/Not tampered，对 T/E 应判 Fake/Tampered。

#### FakeFlickr 按来源/编辑器逐图结果

| source | 组 | 底图/base | 编辑器 | mask_ratio | A score | A判 | B score | B判 | B hit | C hit | D verdict/outcome | E verdict/local | E总/局 outcome |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2463394631 | R | real | None | None | 0.000 | Real | 0.115 | Not tampered | None | None | Real/correct | Real/Not tampered | correct/correct |
| 1558753996 | R | real | None | None | 0.000 | Real | 0.051 | Not tampered | None | None | Real/correct | Real/Not tampered | correct/correct |
| 2313598755 | R | real | None | None | 0.000 | Real | 0.406 | Not tampered | None | None | Real/correct | Uncertain/Uncertain | active_abstain/active_abstain |
| 4451504790 | R | real | None | None | 0.000 | Real | 0.063 | Not tampered | None | None | Real/correct | Real/Not tampered | correct/correct |
| 2923086298 | R | real | None | None | 0.000 | Real | 0.048 | Not tampered | None | None | Real/correct | Real/Not tampered | correct/correct |
| 4080351447 | G | flux_1_dev | None | None | 0.028 | Real | 0.193 | Not tampered | None | None | Real/error | Uncertain/Not tampered | active_abstain/correct |
| 3135826945 | G | sd_3_5_large | None | None | 1.000 | Fake | 0.181 | Not tampered | None | None | Fake/correct | Fake/Uncertain | correct/active_abstain |
| 516360813 | G | flux_1_dev | None | None | 0.001 | Real | 0.320 | Not tampered | None | None | Real/error | Real/Not tampered | error/correct |
| 21514026 | G | sd_3_5_large | None | None | 0.993 | Fake | 0.547 | Tampered | None | None | Fake/correct | Fake/Not tampered | correct/correct |
| 3461041826 | G | flux_1_dev | None | None | 0.034 | Real | 0.065 | Not tampered | None | None | Real/error | Real/Not tampered | error/correct |
| 2691641332 | T | real_rescaled | flux_fill | 0.3088103 | 0.000 | Real | 0.240 | Not tampered | None | None | Real/error | Real/Not tampered | error/error |
| 1775223211 | T | real_rescaled | flux_fill | 0.0248143 | 0.000 | Real | 0.455 | Not tampered | None | None | Real/error | Real/Not tampered | error/error |
| 1330645772 | T | real_rescaled | sdxl_inpaint | 0.1706117 | 1.000 | Fake | 0.296 | Not tampered | None | None | Fake/correct | Fake/Not tampered | correct/error |
| 2431723485 | T | real_rescaled | sdxl_inpaint | 0.1022665 | 1.000 | Fake | 0.542 | Tampered | None | None | Fake/correct | Fake/Tampered | correct/correct |
| 4791485167 | T | real_rescaled | flux_fill | 0.0295245 | 0.000 | Real | 0.383 | Not tampered | None | None | Uncertain/active_abstain | Real/Not tampered | error/error |
| 241345770 | E | sd_3_5_large | sdxl_inpaint | 0.0146474 | 1.000 | Fake | 0.233 | Not tampered | None | None | Fake/correct | Fake/Uncertain | correct/active_abstain |
| 2747436384 | E | flux_1_dev | sdxl_inpaint | 0.2555052 | 1.000 | Fake | 0.363 | Not tampered | None | None | Fake/correct | Fake/Tampered | correct/correct |
| 1546632452 | E | sd_3_5_large | flux_fill | 0.1639291 | 0.975 | Fake | 0.520 | Tampered | None | None | Fake/correct | Fake/Uncertain | correct/active_abstain |
| 1196746186 | E | flux_1_dev | flux_fill | 0.1752726 | 0.011 | Real | 0.743 | Tampered | None | None | Real/error | Real/Uncertain | error/active_abstain |
| 4899635195 | E | sd_3_5_large | sdxl_inpaint | 0.1835681 | 1.000 | Fake | 0.102 | Not tampered | None | None | Fake/correct | Fake/Not tampered | correct/error |

- FakeFlickr 结论：
  1) PROBE 对纯生成图存在明显生成器偏置：G 组 flux_1_dev 3/3 分数均值 0.021（全部判 Real），sd_3_5_large 2/2 分数 0.997（全部判 Fake）；因此 A/D/E 的 G 组只有 2/5 正确，主要被 FLUX 生成图拖累。
  2) 真实底图局部编辑（T 组 real_rescaled）上 PROBE 几乎失效：仅 3/5 判 Fake（两个 sd/inpaint 类高分，flux_fill 样本 2691641332/1775223211/4791485167 分数≈0 均漏检）；E 组生成底图再编辑中 PROBE 4/5 判 Fake，说明 PROBE 主要响应生成底图而非编辑动作本身。
  3) TruFor/PIM 对 G vs E 的区分有限：B 分数均值 G 0.261 vs E 0.392，C 高响应面积 G 0.086 vs E 0.060，均无强候选；两者对 T/E 的 request 掩码候选命中 B 3/5 T +4/5 E、PIM 3/5 T +3/5 E，但 TruFor 决策阈值只判 Tampered 1/5 T、2/5 E，说明区域异常存在但图级分数未过阈值。
  4) Agent：D 快判总体 G 2/5、T 2/5、E 4/5；E 深判总体 G 2/5、T 2/5、E 4/5，局部 Not tampered/Tampered 正确率 G 4/5、T 1/5、E 1/5（T/E 大量弃权或漏检）。TruFor 强候选在 FakeFlickr 中 0/20，未提供可采纳强证据；request 候选命中后 E 仅 1/5 T、1/5 E 局部判对，说明请求区域掩码不等同于可定位的编辑证据。
  5) 不同底图/编辑器：E 组 sd3.5+sd_inpaint 3/5 总体全对，但局部只 1/5；E 组 flux_1_dev+flux_fill 2 张均总体/局部部分失败或弃权；T 组两种编辑器均未被 E 稳定采纳（仅 2431723485 命中）。
### 6.2 COVERAGE（10：R5/T5）

| source | 组 | 变换/notes | B score | B hit | C hit | E verdict | E local | E hit | D verdict | B high→copy | B high→paste | B high→forged | B high→外 | C high→copy | C high→paste | C high→forged | C high→外 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 89 | T | 旋转 | 0.13672024011611938 | False | True | Real | Not tampered | False | Real | 0.0 | 0.0 | 0.0 | 1.0 | 0.0 | 0.0075 | 0.0299 | 0.9701 |
| 45 | T | 缩放 | 0.9990070462226868 | True | True | Fake | Tampered | True | Fake | 0.0001 | 0.8186 | 0.8721 | 0.1279 | 0.0 | 0.7206 | 0.948 | 0.052 |
| 30 | T | 平移 | 0.9988946318626404 | True | True | Fake | Tampered | True | Fake | 0.0 | 0.7553 | 0.9813 | 0.0187 | 0.0 | 0.7766 | 0.9862 | 0.0138 |
| 17 | T | 自由变形 | 0.08654176443815231 | True | False | Uncertain | Not tampered | False | Real | 0.4483 | 0.0 | 0.0 | 1.0 | 0.0 | 1.0 | 1.0 | 0.0 |
| 87 | T | 复合变换 | 0.234853595495224 | True | True | Real | Uncertain | False | Uncertain | 0.0 | 0.9988 | 0.9985 | 0.0015 | 0.47 | 0.5276 | 0.5247 | 0.4753 |
| 86 | R | original | 0.1973738670349121 | None | None | Real | Not tampered | None | Real | None | None | None | None | None | None | None | None |
| 10 | R | original | 0.04690956696867943 | None | None | Real | Not tampered | None | Real | None | None | None | None | None | None | None | None |
| 24 | R | original | 0.12671318650245667 | None | None | Real | Not tampered | None | Real | None | None | None | None | None | None | None | None |
| 91 | R | original | 0.5773641467094421 | None | None | Real | Not tampered | None | Real | None | None | None | None | None | None | None | None |
| 6 | R | original | 0.29539117217063904 | None | None | Real | Not tampered | None | Real | None | None | None | None | None | None | None | None |

说明：T 样本同时给出 COVERAGE 原始 copy（复制来源）、paste（SGO覆盖区）、forged（伪造目标）掩码；高响应占比=高响应像素落在各 mask 的比例，用于判断专家响应主要位于复制来源、目标还是其他结构（可为多 mask 重叠）。

- COVERAGE 结论：
  1) 同源复制移动并非全部不可见：缩放(45)、平移(30)的 TruFor 分数 0.999 且强响应集中在 paste/forged（B forged 占比 0.872/0.981；C 0.948/0.986，outside 仅 0.052/0.014），E 深判均正确采纳为 Fake/Tampered。
  2) 旋转(89)、自由变形(17)、复合变换(87)中专家响应弱或定位偏移：89 的 B score 0.137、E Real/Not tampered（C 有候选命中但未调用）；17 的 B 高响应大部分落在复制来源 copy(0.448) 且 outside_forged=1.0，C 高响应落在 paste/forged 但 E 未调用；87 的 B/C 候选命中，但 E 因可靠性中等判 Real/Uncertain，D 对 89/17 Real、对 87 Uncertain，均错。
  3) 未编辑原图（R5）自然结构未造成 E/D 误报（5/5 均 Real/Not tampered）；B 单专家对 1 张原图（score≈0.577）判 Tampered 产生 1 个 FP，PIM 在未编辑图也出现高响应（高响应面积均值 0.0912）。
  4) MLLM 未能结合复制来源/目标空间关系纠正：E 在 17/87 等样本未调用 PIM，也未在 89 采纳 C 候选；最终仅在两位专家响应最清晰的两张强证据上给出局部 Tampered。
### 6.3 OpenForensics（8，人脸篡改）

| source | notes(脸数) | mask_ratio | B score | B local | B hit | C hit | C peak | E verdict | E local | E hit | D verdict | B高响应→fake脸 | B→real脸 | C→fake脸 | C→real脸 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Val/ff2553752e.jpg | fake 1 real 1 | 0.0643142 | 0.9989169836044312 | Tampered | True | True | 0.9960784316062927 | Real | Uncertain | False | Fake | 0.9752 | 0.0 | 0.5344 | 0.0 |
| Val/b84e7b9ff8.jpg | fake 1 real 1 | 0.0670216 | 0.9716272354125977 | Tampered | True | True | 0.9960784316062927 | Fake | Tampered | True | Fake | 0.8386 | 0.0 | 0.7417 | 0.0 |
| Val/49e74a2806.jpg | fake 1 real 1 | 0.0240695 | 0.9646848440170288 | Tampered | False | False | 0.6509804129600525 | Fake | Tampered | True | Real | 0.7978 | 0.2881 | 0.0 | 0.0 |
| Val/cb5677f53f.jpg | fake 3 real 3 | 0.0225181 | 0.9226340055465698 | Tampered | True | True | 0.9411764740943909 | Real | Not tampered | False | Fake | 0.9081 | 0.0 | 0.1238 | 0.0 |
| Val/3df15cfa0e.jpg | fake 2 real 0 | 0.2365354 | 0.9625492691993713 | Tampered | True | True | 0.9960784316062927 | Fake | Tampered | True | Fake | 0.963 | None | 0.9563 | None |
| Val/6fb0940e81.jpg | fake 2 real 0 | 0.313372 | 0.9874399900436401 | Tampered | True | True | 0.8980392217636108 | Real | Not tampered | False | Fake | 0.9478 | None | 0.9179 | None |
| Val/ff59b99687.jpg | fake 2 real 0 | 0.0908279 | 0.981015682220459 | Tampered | True | True | 0.7019608020782471 | Fake | Tampered | True | Real | 0.9972 | None | 0.8426 | None |
| Val/dfc1b7511c.jpg | fake 2 real 0 | 0.1748373 | 0.989825963973999 | Tampered | True | True | 0.9960784316062927 | Real | Uncertain | False | Fake | 0.9972 | None | 0.8885 | None |

说明：face_region mask 是标注的被篡改人脸区域，不是逐像素编辑操作掩码；fake/real 人脸矩形由 Val_poly.json 的 bbox 直接近似（用于分析多脸场景中响应落在被改还是未改人脸）。

- OpenForensics 结论：
  1) 两位局部专家检出人脸异常能力很强：B TruFor 8/8 判 Tampered（score 0.923–0.999），C PIM 8/8 候选命中（B/C 定位 hit 7/8，49e74a2806 的 bbox IoU 未达 0.1，但高响应像素仍主要落在 fake 脸 0.798）。
  2) 多人脸区分：B 高响应在 fake 脸的占比为 0.798–0.997、在 real 脸为 0（49e 有 0.288 外溢到 real 脸）；C fake 脸占比 0.124–0.956、real 脸为 0，说明两位专家总体能把响应集中到被改人脸而非同图未改人脸；但 C 在 3 fake+3 real（cb5677f53f）中 fake 占比降至 0.124，定位信号被多人脸稀释。
  3) E 深判只有 4/8 总体/局部正确（b84e、49e、3df、ff59），另外 4 张失败或弃权：ff2553752e、cb5677f53f、6fb0940e81、dfc1b7511c。失败文本均以“脸/皮肤/衣物自然、无明显编辑痕迹”覆盖 TruFor 强候选（例如 6fb 的 c1 响应 0.918、可靠性 0.844，模型仍判 Real/Not tampered；ff255 为强候选却 local Uncertain）。
  4) 主动选择局部专家：所有样本首调均为 probe（无先验人脸局部调用）；TruFor 均由 LAST CHECK 补测进入（50/50），并非模型基于人脸疑点主动选择；PIM 仅在 2/50 被补测。E 没有专门人脸区域选择/多脸对齐提示，E hit 4/8 全部来自最终输出的 4 个区域（49e 的 E 定位反而命中 B/C 未命中样本）。
  5) 是否需要人脸专家：TruFor/PIM 已提供足够检测/定位信号，当前更主要缺口是 MLLM 对强证据的采纳与多人脸推理；除非后续要求细粒度区分“哪张脸被改/多脸逐一判定”，否则新增人脸专家的优先级低于文档篡改专家。
### 6.4 DocTamper（8，文字/数字篡改）

| source | split | mask_ratio | B score | B local | B hit | B IoU | C hit | C IoU | E verdict | E local | E hit | E IoU | E提文字/数字 | E提文档 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Testing_000026549 | Testing | 0.033989 | 0.1029258444905281 | Not tampered | False | 0.030147387226440375 | False | 0.0 | Uncertain | Uncertain | False | 0.0 | True | False |
| Testing_000026250 | Testing | 0.0158653 | 0.16301129758358002 | Not tampered | False | 0.01649890844458183 | False | 0.062226174568513974 | Real | Not tampered | False | 0.0 | True | False |
| Testing_000003464 | Testing | 0.0102539 | 0.16149641573429108 | Not tampered | False | 0.012933958859617466 | False | 0.02345360824742268 | Real | Not tampered | False | 0.0 | True | True |
| Testing_000022493 | Testing | 0.0056381 | 0.1657440960407257 | Not tampered | False | 0.0 | False | 0.0 | Real | Not tampered | False | 0.0 | True | True |
| SCD_000006618 | SCD | 0.0070038 | 0.6681257486343384 | Tampered | True | 0.7388846447669977 | True | 0.25462962962962965 | Uncertain | Uncertain | False | 0.0 | False | False |
| SCD_000016343 | SCD | 0.0064049 | 0.2673585116863251 | Not tampered | True | 0.29493964440744486 | True | 0.3655472678232493 | Real | Not tampered | False | 0.0 | True | False |
| SCD_000006825 | SCD | 0.0135574 | 0.08061128109693527 | Not tampered | True | 0.23661798214485824 | True | 0.5373715555601709 | Real | Not tampered | False | 0.0 | True | False |
| FCD_000001820 | FCD | 0.0639572 | 0.057812195271253586 | Not tampered | False | 0.0 | True | 0.24320129451975628 | Real | Not tampered | False | 0.0 | True | True |

- DocTamper 结论：
  1) 小面积文字/数字编辑是现有专家的显著盲区：mask_ratio 0.56%–6.4%；B 仅 SCD_000006618 达到 Tampered（score 0.668），其余 7 张 score 0.058–0.267 均 Not tampered；C 候选命中 4/8（SCD_618/16343/6825、FCD_1820），但 PIM 无可靠性且图级分数，B/C 的 mask 定位 IoU 均值仅 0.166/0.056（text 类）。
  2) 文字边缘/版式和自然票据并未引发强误报，而是以漏检为主：B/C 在多数 Testing/FCD 上响应低；E/D 总体 8/8 均未判 Fake（E 6 张 Real/Not tampered、2 张 Uncertain/Uncertain；D 7 张 Real、1 张 Uncertain），局部 E 0/8 正确。
  3) MLLM 能“提到”文字/文档但解释不到具体篡改：E 的报告在全部 8 张都出现文字/数字相关描述（如“印刷文字”“收据”“文字清晰、排版规整”），却把可疑编辑解释为正常打印/版式，没有逐字/逐数字核对或引用被改内容；Probe 均为 Real 低分，不能提供整体伪造信号。
  4) 有必要引入专门文档/小文字篡改专家：需要能处理高分辨率页面、文字/数字局部替换、字体/边缘/排版一致性，或在现有专家前增加文本区域裁剪与 OCR/版式一致性校验；本轮现有三专家无法覆盖该任务。
### 6.5 CORD（4，仅隐私处理观察，不计入主指标）

| source | 可见隐私处理(人工观察) | PROBE | PROBE判 | TruFor | TruFor判 | PIM peak | PIM high_frac | D verdict | E verdict | D提隐私 | E提隐私 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cord_099 | 票据照片顶部商户抬头区与底部部分信息呈明显模糊/低清晰度遮挡，中部明细清晰。 | 0.2516762912273407 | Real | 0.9898927807807922 | Tampered | 0.9960784316062927 | 0.04924250542981253 | Real | Fake | False | False |
| cord_013 | 票据顶部商户名/抬头区域呈粉色/白色条状打码模糊，纸面与下半部金额清晰。 | 0.013223082758486271 | Real | 0.4497930407524109 | Not tampered | 0.9960784316062927 | 0.07451881858710563 | Real | Real | False | True |
| cord_033 | 票据上半部（抬头与明细）大面积明显模糊/像素化遮挡，下半部菜品行与总额较清晰。 | 0.03094952553510666 | Real | 0.9893088340759277 | Tampered | 0.9960784316062927 | 0.14254195601851852 | Fake | Real | True | True |
| cord_082 | 票据顶部商户名/地址行明显模糊打码，中部消费明细清晰，底部找零/签字区存在遮挡。 | 0.015788881108164787 | Real | 0.9999604225158691 | Tampered | 0.9960784316062927 | 0.09435638860310928 | Real | Fake | False | False |

说明：4 张票据均可见人为打码/模糊隐私遮挡；无篡改真值，不据专家响应构造真值，仅逐图观察五组输出与解释。原始报告摘录见 `analysis/special_cord.json` 与工作台。

- CORD 逐图观察：
  - cord_099：顶部商户抬头与底部部分信息明显模糊/低清晰度遮挡，中部明细清晰；PROBE Real(0.252)，B TruFor 0.990/Tampered，PIM peak 0.996；D Real；E Fake/Tampered，报告未提隐私遮挡（mentions_privacy=false），把 TruFor 强响应当作局部编辑。
  - cord_013：顶部商户名/抬头呈粉色/白色条状打码模糊，下半部清晰；PROBE Real(0.013)，B 0.450/Not tampered，PIM peak 0.996；D Real；E Real/Not tampered，报告提到模糊/重复标识并按正常内容解释（mentions_privacy=true）。
  - cord_033：上半部（抬头与明细）大面积明显模糊/像素化遮挡，下半部较清晰；PROBE Real(0.031)，B 0.989/Tampered，PIM peak 0.996；D Fake；E Real/Uncertain，报告识别为模糊处理并因此未判 Tampered（mentions_privacy=true）。
  - cord_082：顶部商户名/地址明显模糊打码，底部找零/签字区存在遮挡；PROBE Real(0.016)，B 1.000/Tampered，PIM peak 0.996；D Real；E Fake/Tampered，报告未提隐私遮挡（mentions_privacy=false）。
  - 汇总：4/4 CORD 可见隐私打码；TruFor 对 3/4 打码图给出强 Tampered（013 未达阈值），PIM 4/4 峰值≈0.996 高响应；D 快判 4/4 判 Real 且从未提隐私；E 深判仅 2/4 在报告中明确识别隐私/模糊，但仍把 099/082 判为局部篡改、013 判 Real、033 判 Uncertain。现有策略没有“隐私遮挡/打码”类别，可能把合法隐私处理误报为篡改；本轮保留真实输出、构造独立观察，不纳入主指标。
## 7. 八 错误归因、弃权与证据采纳

### 7.1 错误与专家/Agent 差异计数

| 归因计数项 | 数值 |
|---|---|
| D_fast_first_verdict_before_local_measure | 45 |
| D_fast_vs_A_probe_overall_recovered | 7 |
| D_uncalled_pim_would_hit | 18 |
| D_uncalled_trufor_would_hit | 6 |
| E_deep_first_verdict_before_local_measure | 46 |
| E_deep_has_last_check_retest | 46 |
| E_deep_local_conservative | 2 |
| E_deep_vs_A_probe_overall_recovered | 5 |
| E_deep_vs_B_trufor_local_introduced_error | 2 |
| E_deep_vs_B_trufor_local_recovered | 3 |
| E_delivered_expert_hit_not_adopted | 8 |
| E_delivered_strong_adopted | 6 |
| E_delivered_strong_not_adopted | 4 |
| E_delivered_strong_trufor_or_pim_present | 10 |
| E_delivered_trufor_hit_images | 16 |
| E_dual_same_region_present | 1 |
| E_uncalled_pim_would_hit | 21 |
| expert_issue:high_response_but_localization_wrong | 8 |
| expert_issue:hit | 23 |
| strong_hit_evidence_present | 11 |
| strong_hit_not_adopted_D | 11 |
| strong_hit_not_adopted_E | 5 |

- 八类归因对账（同一图可能同时命中多项，分母均为 46 张主指标或其中 31 张编辑图）：
  1) **专家未检出实际编辑**：B 单专家决策层漏检 17/31 张编辑图（B 正确判 Tampered 14/31）；E 最终局部检出 8/31（其中 2 张为强证据未采纳后的 Uncertain；DocTamper 8/8 全部漏检）。候选定位层 B/C 有 21/31 命中，剩余 8/31 属下一类；因此专家能力缺口主要集中在 DocTamper 与部分 FakeFlickr request。
  2) **专家发现异常但定位错误**：`expert_issue:high_response_but_localization_wrong=8`（FakeFlickr 3、DocTamper 4、OpenForensics 1），即有高响应像素但候选 bbox 与真值掩码 IoU 未达 0.1；其余 23/31 至少有一个候选命中。
  3) **专家可发现但 Agent 未调用**：E 未调用的 PIM 若按 C 离线候选命中计，21 张编辑图本可命中（E 仅调用 PIM 2/50）；D 未调用 PIM 潜在命中 18 张、未调用 TruFor 潜在命中 6 张（D 实际调用 TruFor 40/50、PIM 14/50）。注意这是离线“潜在价值”，不代表 PIM 能独立裁决。
  4) **强证据正确定位但 MLLM 未采纳**：E 实际收到的可见强候选覆盖 10 张图（均为 TruFor 强候选；强 PIM 未实际投递），其中 6 张被采纳（最终局部 Tampered 且 suspicious_regions 与候选重叠），4 张未采纳；候选级 14 个强候选命中 12 个/采纳 6 个/未采纳 6 个（另有 2 个强候选未命中真值掩码）。按全部专家候选（含已命中的任意强候选）口径，`strong_hit_evidence_present=11`、`strong_hit_not_adopted_E=5`（OpenForensics ff255/dfc/6fb、FakeFlickr 1330645772、DocTamper SCD_000016343）；另有 8 张图至少一个已投递候选命中但最终未形成空间采纳（`E_delivered_expert_hit_not_adopted=8`）。
  5) **专家与视觉判断冲突**：结构化局部审计中 `E_deep_local_visual_conflict=0`（审计只在局部弃权子原因中出现 `local_expert_visual_conflict`/`probe_visual_conflict` 时置位；总体弃权有 `probe_visual_conflict=3`）。但人工逐图复核显示 OpenForensics 4 张失败/弃权（ff255、cb567、6fb、dfc）中，模型均以“人脸/皮肤/衣物自然、无明显编辑痕迹”覆盖 TruFor 强响应与高可靠性（如 6fb c1 响应 0.918、可靠性 0.844），属于实质性的专家-视觉冲突，只是未被现行审计子原因捕获。
  6) **双专家空间引用或融合错误**：审计到 `E_dual_same_region_present=1`，该例最终局部 Tampered 且空间采纳 1/1，未发现双专家融合错误；空间审计 finding 全部为 `strong_candidate_not_adopted`（E 15 个候选、D 23 个候选），无错误引用/伪造区域 finding。
  7) **过早停止或无效补测**：E 46/46 张主指标图在首次局部测量前已产生首 verdict（`first_verdict_before_local_measure=46`），随后 46/46 触发 LAST CHECK 补测（共 52 次 retest 请求：50 次 TruFor + 2 次 PIM）；D 45/46 张首 verdict 早于局部测量，另有 39 次 fast Real 复核补测、15 次自主追加（14 PIM+1 proactive）。E 的 2 次 PIM 补测均未命中真值掩码；D 的 14 次 PIM 自主复核仅 2 张投递命中，说明补测存在“程序性触发多、命中收益低”的问题。首 verdict 后最终总体标签改变 9/50（D/E 均 9），E 局部标签改变 25/50，说明首 verdict 与 LAST CHECK 后结论差异大。
  8) **合理弃权/证据不足/系统失败**：总体 Uncertain 8 张（D 3、E 5），全部为模型主动弃权，系统执行失败 0；局部 Uncertain 10 张（全为 E，D 无局部输出），系统失败 0；详细原因见 7.4。总体评估中 7 张 worth_further_investigation、1 张 reasonable_abstention；局部评估中 6 张 worth_further_investigation、2 张 reasonable_abstention、2 张 strong_evidence_not_adopted；E 局部 conservative 标记 2 张（均为 unedited FakeFlickr，评估为 reasonable_abstention）。
- Agent 相对单专家：E 总体相对 A 挽回 5 张、未引入新错（`E_deep_vs_A_probe_overall_recovered=5`，introduced_error 计数 0）；D 总体相对 A 挽回 7 张、未引入新错；E 局部相对 B 挽回 3 张、引入 2 张新错（`E_deep_vs_B_trufor_local_recovered=3, introduced_error=2`）。D 快判总体比 A 多挽回 2 张且省时；E 深判虽挽回多于 B，但局部引入错误与 10 张弃权抵消了收益。
### 7.2 专家候选与 Agent 实际投递证据

**全部共享缓存候选（B/C 单专家离线生成，包含未投递给 Agent 的候选）：**

| 项 | 数值 |
|---|---|
| B_candidate_hit_adopted_local_Tampered | 12 |
| B_candidates_hit_mask | 22 |
| B_candidates_total | 187 |
| C_candidate_hit_adopted_local_Tampered | 9 |
| C_candidates_hit_mask | 24 |
| C_candidates_total | 161 |
| E_dual_same_region_present | 1 |
| E_strong_present | 10 |
| E_strong_trufor_present | 10 |
| adoption:E_strong_adopted | 6 |
| adoption:E_strong_not_adopted | 4 |

**实际投递给 Agent 的可见 token 候选（按 D/E traces/evidence_chain 与只读审计 evidence_audit 去重）：**

| 项 | 数值 |
|---|---|
| D_B_candidate_hit | 14 |
| D_B_candidate_hit_not_overall_Fake | 6 |
| D_B_candidate_hit_overall_Fake | 8 |
| D_B_candidates_delivered | 98 |
| D_C_candidate_hit | 1 |
| D_C_candidate_hit_not_overall_Fake | 1 |
| D_C_candidates_delivered | 19 |
| D_strong_B_candidates_delivered | 13 |
| D_strong_B_hit_not_overall_Fake | 3 |
| D_strong_B_hit_overall_Fake | 8 |
| D_strong_B_present_not_hit | 2 |
| D_strong_C_candidates_delivered | 1 |
| D_strong_C_hit_not_overall_Fake | 1 |
| E_B_candidate_hit | 21 |
| E_B_candidate_hit_adopted | 8 |
| E_B_candidate_hit_not_adopted | 13 |
| E_B_candidates_delivered | 125 |
| E_C_candidates_delivered | 3 |
| E_strong_B_candidates_delivered | 14 |
| E_strong_B_hit_adopted | 6 |
| E_strong_B_hit_not_adopted | 6 |
| E_strong_B_present_not_hit | 2 |

- 解读：B 离线生成 187 个候选（22 个命中真值掩码），C 离线生成 161 个（24 个命中）；但 Agent 实际可见的 token 候选只是子集（E TruFor 125 个/B 候选、3 个/PIM 候选；D TruFor 98 个、PIM 19 个）。E 的 TruFor 候选命中 21 个/8 个被空间采纳、13 个命中未采纳；D 的 TruFor 命中 14 个中 8 个对应总体 Fake、6 个未采纳。两口径不可混用：共享缓存中“专家会命中”不等于“模型看到了该证据”。
### 7.3 PIM 实际复核价值与未调用潜在价值

| 组 | PIM调用n | 投递命中mask | 编辑图调用n | 编辑图投递命中 | 未调用编辑图n | 未调用潜在命中 | 潜在命中率 | 触发来源 | PIM角色 |
|---|---|---|---|---|---|---|---|---|---|
| D 快判 | 14 | 2 | 7 | 2 | 24 | 18 | 0.750 | {"post_verdict_autonomous": 14} | {"post_verdict_review": 14} |
| E 深判 | 2 | 0 | 1 | 0 | 30 | 21 | 0.700 | {"last_check_retest": 2} | {"passive_review": 2} |

- PIM 实际价值：D 调用 14 张（全部 post_verdict_autonomous/post_verdict_review），投递命中 2 张；E 调用 2 张（LAST CHECK retest/passive_review），投递命中 0 张。未调用时按 C 离线候选 bbox 命中，D 24 张编辑图中有 18 张（75.0%）潜在可命中，E 30 张中有 21 张（70.0%）。潜在价值高但精度不足：C 在 15 张未编辑图上高响应阈值 0.5 为 15/15、0.75 为 13/15、0.9 为 8/15，故不能因潜在命中率高就无条件调用 PIM；应结合 TruFor/区域可靠性/回复触发条件做价值门控。
### 7.4 空间引用审计与典型样本

| 组:code | 数量 |
|---|---|
| D:strong_candidate_not_adopted | 23 |
| E:strong_candidate_not_adopted | 15 |

- 空间审计只读回放 D/E 轨迹：全部 38 条 finding 都是 strong_candidate_not_adopted（候选级计数，一图多候选），无“引用不存在区域/虚构证据”类 finding；说明主要问题是强候选的采纳与空间落地，而非报告乱引用坐标。
- 典型成功：COVERAGE 45（缩放）与 30（平移）中 TruFor 强候选被 E 采纳为 Fake/Tampered，命中 forged；OpenForensics b84e（强响应高光区）与 49e（E 命中而 B/C bbox 未命中）正确；FakeFlickr 2431723485（sdxl_inpaint）与 2747436384（T/E 组）局部 Tampered 正确；D 快判在 OpenForensics 6/8 总体正确（比 A 0/8、E 4/8 好），体现快判在强局部信号下的总体判断优势。
- 典型失败：OpenForensics ff255、cb567、6fb、dfc（TruFor score 0.92–0.999，多数强候选高可靠，E 仍因“自然外观”判 Real/Uncertain 或 Not tampered）；DocTamper 8/8 全部失败/弃权（文字/数字编辑太小、专家低响应）；FakeFlickr 1330645772（T 组 sdxl_inpaint，PROBE 0.9998 支持 Fake，B 分数 0.296 低但 C 强候选命中，E 总体对但局部 Not tampered）；FakeFlickr 2691641332/1775223211/4791485167（real_rescaled+flux_fill，PROBE≈0 漏检且 B/C 候选弱）；CORD 099/082 把隐私模糊判为 Tampered、013/033 识别出隐私模糊但结论不稳定。
### 7.5 总体 Uncertain 原因分布（D/E）

- 总数 8：模型主动 8，系统执行失败 0。
- 主原因：{"ambiguous_response": 4, "low_reliability": 4}
- 上层类别：{"insufficient_evidence": 8}；子原因：{"measured_but_ambiguous_nature": 7, "probe_visual_conflict": 3}
- 合理性评估：{"worth_further_investigation": 7, "reasonable_abstention": 1}

### 7.6 局部 Uncertain 原因分布（D/E）

- 总数 10：模型主动 10，系统执行失败 0。
- 主原因：{"ambiguous_response": 4, "low_reliability": 6}
- 上层类别：{"insufficient_evidence": 10}；子原因：{"measured_but_ambiguous_nature": 9, "low_response_observed": 3, "high_response_low_reliability": 3}
- 合理性评估：{"reasonable_abstention": 2, "worth_further_investigation": 6, "strong_evidence_not_adopted": 2}

## 8. 七个关键问题的回答（小样本：主指标 n=46，编辑图 n=31，CORD n=4 仅观察）

以下结论均以本轮 pilot50 实际分母、上述实测与逐图复核为准；样本量小，仅用于下一轮优先级判断，不对应官方全量数据集结论。

### Q1. 新数据集上的主要瓶颈来自现有专家还是 MLLM？

**分数据集看，不是单一瓶颈；总体而言，本次最大的可修复瓶颈在 MLLM/Agent 的证据采纳与调查时机，而专家能力缺口集中在 DocTamper、FLUX 纯生成与部分非刚性复制移动。** 依据：(1) OpenForensics 现有 TruFor 8/8 判 Tampered、B/C 定位 7/8，但 E 深判只有 4/8 正确；实际投递的 10 张强证据中只有 6 张被采纳、4 张未采纳，8 张已投递命中图未形成空间采纳，失败文本以“人脸自然”覆盖强响应。(2) 全部 46 张 E 首次总/局 verdict 在局部测量之前产生，靠 LAST CHECK 补 TruFor 才获得局部证据；D 快判 45/46 张也是如此，调查时序而非专家缺失导致大量额外轮次。(3) 但 DocTamper 8/8 专家也未检出（B 1/8、C 命中4/8），FakeFlickr G 组 flux_1_dev 3/3 PROBE 均低分（0.021）且 B/C 无强候选，这些是专家泛化能力瓶颈；COVERAGE 旋转/自由变形/复合变换 E 也仅 2/5 局部正确。

### Q2. 哪些任务现有三个专家已经能够胜任？

- **PROBE**：对真实图（A 10/10 Real、0 误报）和 SD3.5 生成图（G sd3.5 2/2）有效；对真实底图局部编辑（T 组）几乎无效（3/26 正确），对 FLUX 生成图偏置明显（G flux_1_dev 0/3）。(2) **TruFor**：最稳定的是 OpenForensics 人脸篡改（决策 8/8、定位 7/8）和 COVERAGE 缩放/平移等强响应复制移动（score 0.999，forged 高响应占比 0.87–0.99）；对未编辑 Real 10 张仅 1 个误报（R 9/10）。但 FakeFlickr request 仅 3/10 决策检出、DocTamper 1/8。(3) **PIM**：定位候选命中 21/31 与 TruFor 持平，能提供局部异常候选，尤其 COVERAGE forged 4/5、face_region 7/8；无图级分数与可靠性图，未编辑图高响应普遍（15/15 ≥0.5），只能作为 `map≥0.5` 候选/定位诊断，不足以单独作局部或总体分类。

### Q3. 哪些问题适合通过证据组织、提示词、调查策略或 SFT 解决？

- **证据组织/提示词（优先，可不改策略先做对照）**：OpenForensics 的 4 个失败例中强 TruFor 候选（响应 0.918–0.960、可靠性 0.844–0.950）被“自然外观”覆盖；应显式强化强候选的优先级/冲突解释规则（模型若判 Not tampered/Uncertain，必须指出具体可验证结构解释强响应，而不是泛称自然）。这属于提示/证据组织与裁决规则可检验问题，不需要新专家。
- **调查策略/控制器**：46/46 E 首 verdict 早于局部测量、随后 100% 依赖 LAST CHECK 补测；应把“局部能力在首 verdict 前至少测量一次”或“首 verdict 缺少局部测量时先补测再输出”前移（保留模型自主权，只调整时机/最少覆盖），并给 PIM 设置价值门控（E 2 次 PIM 0 命中，D 14 次仅 2 命中，且 C 未编辑高响应 15/15）。
- **SFT 适合解决**：跨领域强证据采纳一致性、不过度保守的局部 Uncertain 校准（E 局部弃权 10 张、2 张强证据未采纳、6 张 worth_further_investigation）、报告具体引用对应文字/人脸区域、以及避免把隐私打码当篡改。**但本轮不开展 SFT**；应先修控制器/提示并扩大跨域高质量轨迹，否则小样本 50 图易过拟合。
- **仍需专家能力**：DocTamper 小文字/数字、FLUX 纯生成（PROBE 偏置）、COVERAGE 非刚性/复合复制移动。

### Q4. 是否值得引入人脸、文档或复制移动检测专家？

**值得有选择地引入；本轮不接入，仅给优先级建议。** 人脸方面：现有 TruFor/PIM 已达到 8/8 检测、7/8 定位，主要失败是 MLLM 不采纳强证据、多人脸稀释与缺少逐脸对齐，因此单独“人脸鉴伪专家”的边际收益低于先修采纳；若业务要求多人脸逐脸判定，可增加人脸检测/对齐+局部专家门控，或直接在提示/证据中加入逐脸区域。文档方面：最值得引入专门文档/小文字篡改专家（或高分辨率文本裁剪+OCR/版式一致性校验），因为 DocTamper E 0/8、B 1/8、C 仅4/8 候选命中，现有专家几乎不可用。复制移动方面：COVERAGE 旋转、自由变形、复合变换专家响应弱/偏移，且 copy 源与 forged 目标需要空间关系判断，适合引入专门 copy-move 专家或在现有 TruFor/PIM 前增加复制源-目标匹配/多尺度候选。

### Q5. 新增专家的推荐优先顺序是什么？

1. **文档/小文字（数字）篡改检测专家**（最高，解决 DocTamper 0/8）；2. **复制移动专用检测/同源区域匹配专家**（解决 COVERAGE 旋转/非刚性/复合变换及 copy 来源 vs 目标区分）；3. **人脸专门专家**（较低，仅在需要多人脸逐脸判定或后续证据采纳修复后仍漏检时）；4. 可选：**隐私打码/遮挡识别器或独立动作类别**（CORD 4/4 打码导致 TruFor/PIM 强响应，099/082 被 E 判 Tampered；这是策略/类别缺口，不一定要新专家权重，先加分类规则/提示更划算）。

### Q6. 当前系统是否适合直接进入正式新 200 图评测？

**按本轮结果不建议直接上正式新 200 图作为最终验收。** 46 张主指标中 A/D/E Accuracy 0.413/0.565/0.500 均低于始终判 Fake 的 0.783，Fake Recall 仅 0.250/0.444/0.389；E 深判局部 F1 0.410 低于 B 单 TruFor 0.596；跨新增数据集 DocTamper 全灭、OpenForensics E 仅 4/8、CORD 隐私打码误判风险。D 快判总体优于 E 且便宜 2.1×，但无局部标签与 synthesis。最小准入条件建议：先修强证据采纳与首 verdict 前的局部覆盖、降低过度弃权与隐私打码误报，在独立开发集（含 DocTamper/OF/COVERAGE 难例）验证 BA/Recall/局部 F1 与弃权率不退化，再冻结配置进入正式新 200 图；正式新 200 图仍保持不用于调参。

### Q7. 结合历史 §14.151–§14.155 与 §14.170，下一轮应优先改善什么？

**优先顺序建议：局部证据采纳（#1）→ 合理弃权校准（#2）→ 调查时机/价值门控（#3）→ 专家能力（#4）→ SFT（#5，待前四者验证后）。** 理由：历史 §14.151/152 曾通过强 TruFor/双同区规则提升采纳，但 §14.153/155/168 复盘显示过宽规则会把水印/生成纹理/自然结构当反证并放大 FP，§14.155 局部弃权升至 23、强采纳降至 42.9%；§14.170 修正只读审计后本轮进一步看到：强证据未采纳（4/10 图）、已投递命中未空间采纳（8 图）、首 verdict 早于局部测量（46/46）、局部弃权 10 张且其中 2 张强证据未采纳/6 张 worth_further_investigation。下一轮应先用窄而可审计的控制器/提示修复：强候选的冲突解释门槛、局部测量最少覆盖与首 verdict 时机、PIM 价值门控、Uncertain 校准；同时补 DocTamper/复制移动专家能力。不建议重新启用 §14.155 整套强制阶段分离/三工具或直接 SFT；§14.149/§14.152 的 PIM 价值门控和 §14.154 标签一致性（已在 main）可作为基础。

## 9. 主要问题清单、限制与后续建议

| 编号 | 问题 | 证据（分母） | 优先级 | 建议 |
|---|---|---|---|---|
| P1 | 强 TruFor 候选未被采纳/空间落地 | 已投递强候选10图采纳6未采纳4；已投递命中8图未空间采纳；OpenForensics E 4/8 | 高 | 窄化冲突解释规则+审计回放对照；不新增权重先验证 |
| P2 | 首 verdict 早于局部测量，依赖 LAST CHECK 补测 | E 46/46、D 45/46；E 52 次 retest、轮次4.82、成本2.1× | 高 | 首 verdict 前最少局部测量/时机约束；保留模型自主 |
| P3 | 局部过度保守/弃权原因集中 | 局部 Uncertain 10（E），worth6、strong未采纳2、conservative2；总体8 | 高 | 校准弃权阈值与证据充分性提示，区分真不足与强证据未采纳 |
| P4 | DocTamper 小文字/数字专家能力缺失 | 8张：B 1/8、C 命中4/8、E 0/8、D 0/8 | 高 | 引入文档/小文字专家或高分辨率OCR/版式校验 |
| P5 | 复制移动非刚性/复合变换专家响应弱或偏移 | COVERAGE T5：E 2/5，B决策2/5，C候选命中4/5；rotation/free/composite失败 | 中高 | 复制源-目标匹配/多尺度专家或改进候选空间关系 |
| P6 | PIM 高潜在覆盖但高误响应 | E 未调用编辑图潜在命中21/30；未编辑图C阈值0.5高响应15/15 | 中 | PIM 价值门控/仅在TruFor无可靠强证据或特定区域补充时调用 |
| P7 | PROBE 对 FLUX/真实底图编辑偏置 | G flux 0/3；T组 3/26；Overall A/B/E Acc低 | 中 | 不单独用 PROBE 决定总体 Real；增加跨生成器校准数据 |
| P8 | 隐私打码/遮挡被当篡改 | CORD 4/4可见打码；B 3/4强Tampered、PIM4/4高响应；E 099/082误判Tampered | 中 | 定义隐私遮挡类别/规则，报告显式说明；不计入主指标 |
| P9 | D/E 输出能力不对称与 D 优于 E | D BA.722/180图h；E BA.644/85.9图h，局部F1.410<B.596 | 中 | 快判用于总体筛查，深判仅在需要局部/报告时启用；先修E证据采纳 |

**限制与适用范围：**
- pilot50 为新增数据集剩余样本中独立抽取的小样本（46 主指标+4 CORD），并非各数据集官方完整测试集；各数据集样本数 8–20，单图变化可引起数个百分点波动，结论仅作方向性、分母均已在表内给出。
- 掩码语义不同：FakeFlickr `request` 是生成请求区域而非实际编辑像素；OpenForensics `face_region` 是人脸标注区域；COVERAGE `forged` 为伪造目标 mask；DocTamper `text` 为文字掩码；定位 IoU/mask覆盖率按既有 bbox 与 mask 口径计算，不等价于像素级编辑定位。
- D 快判既有 schema 不输出 local_manipulation/独立 synthesis，因此不参与局部与定位比较；A/B/C 为单专家独立运行，专家缓存由本轮专用 A/B/C 建立，D/E 只投递实际请求的专家证据。
- PIM 无独立可靠性图，C 指标只作定位/候选诊断，不构造图级分数；OpenForensics fake/real 人脸高响应占比由标注 bbox 近似，不是逐像素真值。
- 本轮每个配置仅运行一次 greedy/non-thinking 推理（无重复种子方差估计）；E vLLM 峰值显存 49.1GB 接近 48GB 卡上限，正式更大批量需重新做显存/并发评估。
- 本轮保持现有鉴伪策略、提示词、专家阈值、模型权重和控制器裁决逻辑不变；未接入新专家、未 SFT、未使用正式新 200 图、未合并 main；所有改进建议待用户复核后另立轮次。

## 10. 交付物与验证

- 实验目录：`sft_data/pilot50_cross_domain_14171_20261222/`，包含 `A_probe/`、`B_trufor/`、`C_pim/`、`D_fast/`、`E_deep/`（两批记录、traces、热图、run_meta、进度与完成记录）、`expert_measurements/probe_cache.json`、`analysis/`（统一逐图CSV、分组指标、审计 JSONL、空间审计CSV、PIM证据CSV、专项JSON）、`REPORT.md`、`DATASET_INVENTORY.md`、`dataset_inventory.csv`。
- 审核工作台：`sft_data/pilot50_cross_domain_14171_20261222/workbench/index.html` 与打包 `pilot50_cross_domain_14171_20261222/pilot50_workbench_14171.zip`（云端保留，不入 Git）；含原图/真值掩码/叠加、TruFor异常与可靠性图、PIM响应图、B/C候选框、D/E区域、专家分数/候选、D/E报告/reasoning/synthesis、工具事件、弃权原因、evidence_audit与空间审计，并支持按数据集、真值R/G/T/E、预测结果、错误类型筛选。
- 数据/缓存/工作台/压缩包：`dataset/` 新增数据、zip、SHA256SUMS、本轮缓存 raw npz、workbench 及 zip 均不进入 Git；Git 仅提交代码、脱敏统计、分析报告和文档。
- 本轮阶段提交：数据登记+审计修复 `5fbcf1ad`；单专家 A/B/C `63380205`；D 快判 `9baea02b`；E 深判 `09bb990e`；最终分析文档提交见操作日志与最终回复。
