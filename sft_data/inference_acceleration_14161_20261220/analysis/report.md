# §14.161 深判60图三组对照报告（A Transformers串行 / B vLLM并发4 / C vLLM并发6）

- 分支 `codex/deep-inference-acceleration`（基于 §14.160 fdf28b56，未合并 main）；仅测评与分析，未改鉴伪策略/模型权重 `0c351dd0`/BF16/greedy/non-thinking/调查2048/synthesis1024/系统提示/工具协议/专家权重阈值/FIRST LOOK/LAST CHECK/候选区域与证据分档/独立synthesis流程/JPEG-q95；未迁入 §14.145–§14.155，未做真实在线专家60图/新200图/SFT/合main。
- 样本：复用 §14.158 固定60图 `samples_60.json`（5数据集各12张；真实未编辑/整图生成/真实底图编辑/生成底图编辑；SHA `654ceec0924cfcc5`）及两批各30张顺序；专家测量缓存与 §14.158 相同（probe_cache SHA `b539b2a223e695a6`，TruFor/PIM共用baseline60 cache 60/60覆盖）；三组独立运行模型推理/工具选择/裁决/synthesis，不复用他组模型回复或会话状态。
- 三组：A 正式原始串行（Transformers runtime baseline concurrency1 release-mode per_sample 不启用Prefix Cache，48GB当前GPU重新跑完整60图）；B vLLM concurrency4 + enable-prefix-caching（gpu util0.78、max_model_len65536、max_num_batched_tokens8192、mm_processor_cache_gb4.0、max_num_seqs4、limit_images16）；C vLLM concurrency6 + enable-prefix-caching（max_num_seqs6，其余同B）。vLLM 0.13.0 隔离venv `/root/autodl-tmp/vllm_env_14160`（正式系统环境未改），BF16、greedy temperature0、`--generation-config vllm`、`--enable-prompt-tokens-details`。
- 执行顺序：A1→A2→B1→B2→C1→C2；B组vLLM服务在B1/B2连续运行、C组在C1/C2连续运行（各自仅冷启动一次）。逐批记录见 §2.2。

## 1. 配置与执行

| 组 | backend | runtime | 并发 | Prefix Cache | 冷启动s | 实际服务墙钟s | 总墙钟s | 记录数 | 失败 |
|---|---|---|---|---|---|---|---|---|---|
| A Transformers 原始串行（48GB重跑） | transformers | baseline | 1 | off | N/A | 4498.0 | 4498.0 | 60 | 0 |
| B vLLM 并发4 + Prefix Cache | vllm_http | vllm_http | 4 | on | 40.1 | 1201.1 | 1241.3 | 60 | 0 |
| C vLLM 并发6 + Prefix Cache | vllm_http | vllm_http | 6 | on | 41.1 | 1073.1 | 1114.3 | 60 | 0 |

### 1.1 逐批阶段记录

| 批 | 组 | records | 失败 | 批次墙钟s | 总体正确 | 总体Acc | 局部正确 | 局部Acc | 局部TP/FP/弃权 | 专家调用 | 轮次 | 截断 | 格式重试 | 预算耗尽 | synthesis完成 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A1 | A | 30/30 | 0 | 2412.2 | 26/30 | 0.8667 | 19/30 | 0.6333 | 6/1/7 | 60 | 144 | 4 | 5 | 0 | 30 |
| A2 | A | 30/30 | 0 | 2085.8 | 26/30 | 0.8667 | 19/30 | 0.6333 | 5/1/9 | 60 | 140 | 1 | 1 | 0 | 29 |
| B1 | B | 30/30 | 0 | 613.7 | 26/30 | 0.8667 | 18/30 | 0.6000 | 5/1/9 | 60 | 142 | 6 | 7 | 0 | 30 |
| B2 | B | 30/30 | 0 | 574.7 | 25/30 | 0.8333 | 16/30 | 0.5333 | 4/0/14 | 65 | 148 | 2 | 2 | 0 | 30 |
| C1 | C | 30/30 | 0 | 509.3 | 26/30 | 0.8667 | 20/30 | 0.6667 | 6/0/8 | 58 | 139 | 3 | 4 | 0 | 30 |
| C2 | C | 30/30 | 0 | 551.2 | 22/30 | 0.7333 | 16/30 | 0.5333 | 3/3/11 | 65 | 150 | 9 | 9 | 0 | 29 |

- `B` 组服务：cold_start=40.09s，service_wall=1201.12s，total_wall=1241.29s，两批间隔=1.73s，vLLM=0.13.0，KV=130624 tokens/17.94GiB，max_model_len=65536，gpu_mem_util=0.78。
- `C` 组服务：cold_start=41.08s，service_wall=1073.13s，total_wall=1114.30s，两批间隔=1.70s，vLLM=0.13.0，KV=130624 tokens/17.94GiB，max_model_len=65536，gpu_mem_util=0.78。

## 2. 准确率与定位能力对照

### 2.1 总体与局部（弃权计入总分母并单列）

| 组 | 总体正确 | 总体Acc | BA | P | R | F1 | 真图FP | 假图漏检 | 假图弃权 | 总体弃权 | 局部正确 | 局部Acc | 局部P | 局部R | 局部F1 | 编辑图Tampered检出(18) | 未编辑局部FP(42) | 编辑局部弃权 | 未编辑局部弃权 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A Transformers 原始串行（48GB重跑） | 52/60 | 0.8667 | 0.8611 | 0.9412 | 0.8889 | 0.9143 | 2/24 | 2/36 | 2 | 4 | 38/60 | 0.6333 | 0.8462 | 0.6111 | 0.7097 | 11/18 (0.6111) | 2/42 (0.0476) | 3/18 (0.1667) | 13/42 (0.3095) |
| B vLLM 并发4 + Prefix Cache | 51/60 | 0.8500 | 0.8472 | 0.9688 | 0.8611 | 0.9118 | 1/24 | 2/36 | 3 | 6 | 34/60 | 0.5667 | 0.9000 | 0.5000 | 0.6429 | 9/18 (0.5000) | 1/42 (0.0238) | 7/18 (0.3889) | 16/42 (0.3810) |
| C vLLM 并发6 + Prefix Cache | 48/60 | 0.8000 | 0.7847 | 0.9394 | 0.8611 | 0.8986 | 2/24 | 1/36 | 4 | 9 | 36/60 | 0.6000 | 0.7500 | 0.5000 | 0.6000 | 9/18 (0.5000) | 3/42 (0.0714) | 7/18 (0.3889) | 12/42 (0.2857) |

| 组 | 总体+局部同时正确 | 局部专家实际测量覆盖率 | 编辑图测量覆盖 | 未编辑测量覆盖 | 已测量样本局部正确率 | 已测量编辑图局部Acc | 已测量未编辑局部Acc |
|---|---|---|---|---|---|---|---|
| A Transformers 原始串行（48GB重跑） | 36/60 (0.6000) | 60/60 (1.0000) | 18/18 (1.0000) | 42/42 (1.0000) | 38/60 (0.6333) | 0.6111 | 0.6429 |
| B vLLM 并发4 + Prefix Cache | 32/60 (0.5333) | 60/60 (1.0000) | 18/18 (1.0000) | 42/42 (1.0000) | 34/60 (0.5667) | 0.5000 | 0.5952 |
| C vLLM 并发6 + Prefix Cache | 33/60 (0.5500) | 60/60 (1.0000) | 18/18 (1.0000) | 42/42 (1.0000) | 36/60 (0.6000) | 0.5000 | 0.6429 |

- 口径：总体Accuracy分母60（弃权/失败计不正确）；BA=(Recall+TNR)/2；Precision=TP/(TP+FP)；Recall=TP/全部36张Fake；局部Precision=局部TP/(局部TP+局部FP)，Recall=局部TP/18全部编辑图（弃权留分母），F1按两者计算；局部准确率=局部标签与真值完全一致/60；局部专家实际测量覆盖率=证据链中实际出现TruFor或PIM测量结果的样本比例。

### 2.2 五数据集与四类分项

| 组 | 数据集 | n | 总体正确 | 总体Acc | 局部正确 | 局部Acc | 联合正确 | 联合Acc | 局部TP | 局部FP | 局部弃权 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A Transformers 原始串行（48GB重跑） | GenImage | 12 | 10 | 0.8333 | 8 | 0.6667 | 8 | 0.6667 | 0 | 2 | 2 |
| A Transformers 原始串行（48GB重跑） | MNW | 12 | 11 | 0.9167 | 8 | 0.6667 | 7 | 0.5833 | 0 | 0 | 4 |
| A Transformers 原始串行（48GB重跑） | AutoSplice | 12 | 10 | 0.8333 | 5 | 0.4167 | 5 | 0.4167 | 2 | 0 | 5 |
| A Transformers 原始串行（48GB重跑） | Columbia | 12 | 11 | 0.9167 | 10 | 0.8333 | 10 | 0.8333 | 5 | 0 | 1 |
| A Transformers 原始串行（48GB重跑） | EditBench | 12 | 10 | 0.8333 | 7 | 0.5833 | 6 | 0.5000 | 4 | 0 | 4 |
| B vLLM 并发4 + Prefix Cache | GenImage | 12 | 11 | 0.9167 | 6 | 0.5000 | 6 | 0.5000 | 0 | 1 | 5 |
| B vLLM 并发4 + Prefix Cache | MNW | 12 | 12 | 1.0000 | 6 | 0.5000 | 6 | 0.5000 | 0 | 0 | 6 |
| B vLLM 并发4 + Prefix Cache | AutoSplice | 12 | 8 | 0.6667 | 6 | 0.5000 | 5 | 0.4167 | 2 | 0 | 5 |
| B vLLM 并发4 + Prefix Cache | Columbia | 12 | 10 | 0.8333 | 10 | 0.8333 | 10 | 0.8333 | 5 | 0 | 2 |
| B vLLM 并发4 + Prefix Cache | EditBench | 12 | 10 | 0.8333 | 6 | 0.5000 | 5 | 0.4167 | 2 | 0 | 5 |
| C vLLM 并发6 + Prefix Cache | GenImage | 12 | 10 | 0.8333 | 9 | 0.7500 | 9 | 0.7500 | 0 | 2 | 1 |
| C vLLM 并发6 + Prefix Cache | MNW | 12 | 10 | 0.8333 | 7 | 0.5833 | 6 | 0.5000 | 0 | 0 | 5 |
| C vLLM 并发6 + Prefix Cache | AutoSplice | 12 | 8 | 0.6667 | 5 | 0.4167 | 4 | 0.3333 | 1 | 0 | 5 |
| C vLLM 并发6 + Prefix Cache | Columbia | 12 | 11 | 0.9167 | 10 | 0.8333 | 10 | 0.8333 | 5 | 0 | 2 |
| C vLLM 并发6 + Prefix Cache | EditBench | 12 | 9 | 0.7500 | 5 | 0.4167 | 4 | 0.3333 | 3 | 1 | 6 |

| 组 | 类别 | n | 总体正确 | 总体Acc | 局部正确 | 局部Acc | 局部TP | 局部FP | 局部弃权 | 总体弃权 |
|---|---|---|---|---|---|---|---|---|---|---|
| A Transformers 原始串行（48GB重跑） | real_unedited | 24 | 20 | 0.8333 | 18 | 0.7500 | 0 | 1 | 5 | 2 |
| A Transformers 原始串行（48GB重跑） | whole_image_generated | 18 | 16 | 0.8889 | 9 | 0.5000 | 0 | 1 | 8 | 1 |
| A Transformers 原始串行（48GB重跑） | real_base_edited | 12 | 11 | 0.9167 | 7 | 0.5833 | 7 | 0 | 2 | 0 |
| A Transformers 原始串行（48GB重跑） | generated_base_edited | 6 | 5 | 0.8333 | 4 | 0.6667 | 4 | 0 | 1 | 1 |
| B vLLM 并发4 + Prefix Cache | real_unedited | 24 | 20 | 0.8333 | 19 | 0.7917 | 0 | 0 | 5 | 3 |
| B vLLM 并发4 + Prefix Cache | whole_image_generated | 18 | 16 | 0.8889 | 6 | 0.3333 | 0 | 1 | 11 | 2 |
| B vLLM 并发4 + Prefix Cache | real_base_edited | 12 | 10 | 0.8333 | 7 | 0.5833 | 7 | 0 | 4 | 0 |
| B vLLM 并发4 + Prefix Cache | generated_base_edited | 6 | 5 | 0.8333 | 2 | 0.3333 | 2 | 0 | 3 | 1 |
| C vLLM 并发6 + Prefix Cache | real_unedited | 24 | 17 | 0.7083 | 16 | 0.6667 | 0 | 1 | 7 | 5 |
| C vLLM 并发6 + Prefix Cache | whole_image_generated | 18 | 17 | 0.9444 | 11 | 0.6111 | 0 | 2 | 5 | 1 |
| C vLLM 并发6 + Prefix Cache | real_base_edited | 12 | 10 | 0.8333 | 6 | 0.5000 | 6 | 0 | 4 | 1 |
| C vLLM 并发6 + Prefix Cache | generated_base_edited | 6 | 4 | 0.6667 | 3 | 0.5000 | 3 | 0 | 3 | 2 |

### 2.3 空间定位（统一0..1000 bbox/mask口径，未输出按0计入18张编辑图）

| 组 | 统一bbox IoU | 统一mask IoU | 统一命中率 | 真正判Tampered定位 | Uncertain保留候选框(编辑图) | Not tampered(编辑图) | 未编辑Uncertain保留框样本数 | 编辑图有mask数 |
|---|---|---|---|---|---|---|---|---|
| A Transformers 原始串行（48GB重跑） | 0.4608 | 0.4023 | 0.6111 | n=11,有框=11,box=11,IoUb=0.7540,IoUm=0.6584,hit=1.0000 | n=3,有框=0,box=0,IoUb=0.0000,hit=0.0000 | n=4,有框=0 | 0 | 18 |
| B vLLM 并发4 + Prefix Cache | 0.3627 | 0.3076 | 0.4444 | n=9,有框=9,box=9,IoUb=0.7253,IoUm=0.6152,hit=0.8889 | n=7,有框=0,box=0,IoUb=0.0000,hit=0.0000 | n=2,有框=0 | 1 | 18 |
| C vLLM 并发6 + Prefix Cache | 0.3921 | 0.3335 | 0.5000 | n=9,有框=9,box=9,IoUb=0.7841,IoUm=0.6671,hit=1.0000 | n=7,有框=0,box=0,IoUb=0.0000,hit=0.0000 | n=2,有框=0 | 0 | 18 |

- 统一指标沿用 `eval200_14142_common.regions_iou` / §14.157口径：对18张真编辑图取最匹配 suspicious_regions bbox，无有效框/未输出记0；命中为 best bbox IoU≥0.1。上表同时单列真正预测 Tampered 的定位与 Uncertain 状态下保留候选框，避免把候选框保留误当成确定定位。

## 3. 专家自主调用、结案行为与 synthesis

| 组 | PROBE/TruFor/PIM | 首调P/T/M | 1/2/3不同专家数(比例) | 均值调用/图 | 均值轮次 | 单专家结案 | PIM 总/首调/有前序专家/在TruFor后 | LAST CHECK 样本/次数/补测样本 | 重试/截断/预算/最终标签冲突/失败 | synthesis完成 |
|---|---|---|---|---|---|---|---|---|---|---|
| A Transformers 原始串行（48GB重跑） | 57/60/3 | P56/T4/M0 | 3/54/3 (0.050/0.900/0.050) | 2.000 | 4.733 | 3/60 (0.0500) | 3/0/3/3 | 58/124/56 | 6/5/0/1/0 | 59/60 |
| B vLLM 并发4 + Prefix Cache | 57/60/8 | P56/T4/M0 | 3/49/8 (0.050/0.817/0.133) | 2.083 | 4.833 | 3/60 (0.0500) | 8/0/8/8 | 58/125/56 | 9/8/0/0/0 | 60/60 |
| C vLLM 并发6 + Prefix Cache | 56/60/7 | P55/T5/M0 | 4/49/7 (0.067/0.817/0.117) | 2.050 | 4.817 | 4/60 (0.0667) | 7/0/7/7 | 56/127/56 | 13/12/0/1/0 | 59/60 |

- `A Transformers 原始串行（48GB重跑）`：调用序列 {"probe -> trufor": 54, "trufor": 3, "probe -> trufor -> pim": 2, "trufor -> pim -> probe": 1}；调用次数精确分布 {"1": 3, "2": 54, "3": 3}；不同专家数分布 {"1": 3, "2": 54, "3": 3}；PIM位置分布 {"2": 1, "3": 2}；LAST CHECK kind={"closing_consistency": 19, "coverage_review": 56, "candidate_exclusion": 28, "closing_gap": 11, "local_closing": 10} after={"called": 85, "concluded_without_new_measurement": 39} called_tools={"trufor": 73, "pim": 1} unresolved=2；verdict_validation status={"pass": 59, "failed": 1} failed=1 local_downgrade=0 最终标签冲突不一致=1。
- `B vLLM 并发4 + Prefix Cache`：调用序列 {"probe -> trufor": 49, "probe -> trufor -> pim": 7, "trufor": 3, "trufor -> pim -> probe": 1}；调用次数精确分布 {"1": 3, "2": 49, "3": 8}；不同专家数分布 {"1": 3, "2": 49, "3": 8}；PIM位置分布 {"2": 1, "3": 7}；LAST CHECK kind={"coverage_review": 61, "candidate_exclusion": 28, "closing_consistency": 19, "local_closing": 8, "closing_gap": 9} after={"called": 83, "concluded_without_new_measurement": 42} called_tools={"trufor": 72, "pim": 2} unresolved=4；verdict_validation status={"pass": 60} failed=0 local_downgrade=0 最终标签冲突不一致=0。
- `C vLLM 并发6 + Prefix Cache`：调用序列 {"probe -> trufor": 49, "probe -> trufor -> pim": 6, "trufor": 4, "trufor -> probe -> pim": 1}；调用次数精确分布 {"1": 4, "2": 49, "3": 7}；不同专家数分布 {"1": 4, "2": 49, "3": 7}；PIM位置分布 {"3": 7}；LAST CHECK kind={"coverage_review": 56, "candidate_exclusion": 28, "closing_consistency": 22, "local_closing": 8, "closing_gap": 13} after={"called": 90, "concluded_without_new_measurement": 37} called_tools={"trufor": 75, "pim": 2} unresolved=1；verdict_validation status={"pass": 59, "failed": 1} failed=1 local_downgrade=0 最终标签冲突不一致=1。

| 组 | synthesis状态 | 截断 | 生成均值tok | P50 | 最大tok | 总耗时s | 均值s | retry | attempts | 冻结保持 | 证据链保持 | synthesis_check | evidence_check | evidence_check问题类型 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A Transformers 原始串行（48GB重跑） | {"completed": 59, "skipped_invalid_verdict": 1} | 0 | 222.2 | 222.0 | 368 | 428.70 | 7.14 | 0 | 59 | 60 | 60 | {"pass": 59, "skipped_invalid_verdict": 1} | {"pass": 58, "pass_after_correction": 2} | {"misattributed_field": 2} |
| B vLLM 并发4 + Prefix Cache | {"completed": 60} | 0 | 232.1 | 229.0 | 345 | 510.07 | 8.50 | 0 | 60 | 60 | 60 | {"pass": 60} | {"pass": 57, "failed": 2, "pass_after_correction": 1} | {"misattributed_field": 1, "fabricated_expert_result": 2, "same_region_citation": 1} |
| C vLLM 并发6 + Prefix Cache | {"completed": 59, "skipped_invalid_verdict": 1} | 0 | 225.9 | 215.0 | 397 | 596.63 | 9.94 | 0 | 59 | 60 | 60 | {"pass": 59, "skipped_invalid_verdict": 1} | {"pass": 57, "failed": 3} | {"unsupported_rule_threshold": 1, "misattributed_field": 2} |

- 独立 synthesis 使用与调查冻结的总体/局部标签、实际证据链一致；`synthesis_check`由既有检查器离线复核；`evidence_check`失败/问题只记录不修改本轮报告生成逻辑。

## 4. 性能与资源对照

### 4.1 墙钟、吞吐与会话延迟

| 组 | 冷启动s | 启动/加载s | 模型加载合计s | 服务墙钟s | 总墙钟s | 图/h(总) | 图/h(服务) | 摊销s/图(总) | 摊销s/图(服务) | 会话均值s(口径) | P50s | P95s | 最大s | 原始均值s | 输入tok | 输出tok | 输出tok/s(服务) | 失败 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A Transformers 原始串行（48GB重跑） | N/A | 16.4 | 16.4 | 4498.0 | 4498.0 | 48.02 | 48.02 | 74.97 | 74.97 | 74.35 | 71.83 | 115.18 | 174.21 | 74.62 | 5075222 | 123912 | 27.55 | 0 |
| B vLLM 并发4 + Prefix Cache | 40.1 | 40.1 | 40.1 | 1201.1 | 1241.3 | 174.01 | 179.83 | 20.69 | 20.02 | 75.66 | 71.70 | 135.24 | 183.55 | 75.66 | 5227009 | 134509 | 111.99 | 0 |
| C vLLM 并发6 + Prefix Cache | 41.1 | 41.1 | 41.1 | 1073.1 | 1114.3 | 193.84 | 201.28 | 18.57 | 17.89 | 96.98 | 87.85 | 177.46 | 218.73 | 96.98 | 5317466 | 145625 | 135.70 | 0 |

- 口径：A组两批分别加载模型一次，总墙钟=两批run_meta墙钟之和，`模型加载合计s`为两条首批record的model_load_s之和，`服务墙钟`列为两批总墙钟（无独立vLLM服务）；会话延迟按每批首个会话扣除该批model_load_s；B/C组冷启动=vLLM serve启动到/health就绪（含模型加载/编译/捕获），实际服务墙钟=从第一批子进程启动到第二批结束的连续服务区间，总墙钟=启动开始到第二批结束（含冷启动与批间间隔）；会话延迟为客户端观测墙钟，含服务端排队/批调度。

### 4.2 调用阶段、吞吐、Prefix Cache 与硬件指标

| 组 | client prefill约tok/s | 服务端prefill tok/s | 单请求decode中位/均值 tok/s | 服务端decode tok/s | client TTFT均/P50/P95 s | 服务端TTFT均值s | 调查调用数 | synthesis调用数 | synthesis总s | synthesis均值s | 调查调用耗时和s | GPU util均/峰% | GPU峰值MB | 专家耗时/等待s | 视觉编码s/次 | processor s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A Transformers 原始串行（48GB重跑） | 11562 | N/A | 33.60/32.78 | N/A | 1.258/0.907/3.197 | N/A | 290 | 59 | 428.7 | 7.14 | 4044.1 | 93.2/100 | 28455 | 1.97/0.00 | 68.03/N/A | 59.41 |
| B vLLM 并发4 + Prefix Cache | 14542 | 21888 | 35.55/187.59 | 33.85 | 1.001/0.468/4.290 | 0.909 | 299 | 60 | 510.1 | 8.50 | 4022.2 | 91.1/100 | 39999 | 3.29/0.22 | N/A(vLLM) | 61.58 |
| C vLLM 并发6 + Prefix Cache | 13135 | 21203 | 28.70/29.22 | 28.05 | 1.121/0.515/4.733 | 0.997 | 302 | 59 | 596.6 | 9.94 | 5215.0 | 89.6/100 | 39879 | 3.69/0.66 | N/A(vLLM) | 66.54 |

| 组 | 复用tokens | 重算tokens | 命中率 | 非首调命中率 | 首调复用tokens | 服务端hit/queries | mm cache命中/查询 | 抢占 | 服务端排队均值s | KV峰值/均值% | 并发峰/均 | 等待峰 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A Transformers 原始串行（48GB重跑） | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| B vLLM 并发4 + Prefix Cache | 3946400 | 1280609 | 0.7550 | 0.7366 | 561680 | 0.7550 | 741.0/997.0 | 0.0 | 0.0338 | 52.7/27.793 | 4/3.361 | 1 |
| C vLLM 并发6 + Prefix Cache | 4051888 | 1265578 | 0.7620 | 0.7448 | 561680 | 0.7620 | 722.0/976.0 | 0.0 | 0.0529 | 75.7/37.352 | 6/4.906 | 1 |

- `B vLLM 并发4 + Prefix Cache` 服务端聚合：prompt_tokens=5227009.0，generation_tokens=134509.0，request_success=359.0，prefill合计=238.81s，decode合计=3973.39s，queue合计=12.135s，prompt tok/s(服务墙钟)=4352，gen tok/s(服务墙钟)=111.99，e2e均值=11.979s。
- `C vLLM 并发6 + Prefix Cache` 服务端聚合：prompt_tokens=5317466.0，generation_tokens=145625.0，request_success=361.0，prefill合计=250.79s，decode合计=5191.18s，queue合计=19.110s，prompt tok/s(服务墙钟)=4955，gen tok/s(服务墙钟)=135.70，e2e均值=15.379s。

- `A Transformers 原始串行（48GB重跑）` 长尾样本Top5：columbia__canong3_kodakdcs330_sub_13__edited 174.2s calls=2 turns=4 (Fake/Tampered)；eb_gen_016_letter_style_real__original 125.1s calls=2 turns=4 (Real/Not tampered)；autosplice__51724__edited 121.4s calls=2 turns=5 (Fake/Not tampered)；mnw__Fake__ByteDance_Seedream_v4__ByteDan... 114.9s calls=2 turns=6 (Fake/Not tampered)；mnw__Real__DIV2K_valid_HR__0857__q95 114.3s calls=2 turns=6 (Uncertain/Not tampered)
- `B vLLM 并发4 + Prefix Cache` 长尾样本Top5：genimage__Real__3aac7d1b-aa49-41c3-8c33-6... 183.6s calls=3 turns=6 (Real/Uncertain)；autosplice__51724__edited 153.5s calls=2 turns=5 (Fake/Not tampered)；genimage__SD14__977_sdv4_00143__q95 153.0s calls=3 turns=6 (Fake/Uncertain)；autosplice__51724__authentic 134.3s calls=3 turns=6 (Uncertain/Uncertain)；autosplice__67476__edited 121.4s calls=3 turns=6 (Fake/Uncertain)
- `C vLLM 并发6 + Prefix Cache` 长尾样本Top5：columbia__canong3_canonxt_sub_15__edited 218.7s calls=3 turns=6 (Uncertain/Uncertain)；eb_gen_016_letter_style_real__edited 196.9s calls=2 turns=6 (Uncertain/Tampered)；mnw__Real__DIV2K_valid_HR__0857__q95 179.6s calls=2 turns=6 (Uncertain/Not tampered)；mnw__Fake__ByteDance_Seedream_v4__ByteDan... 177.4s calls=2 turns=5 (Fake/Not tampered)；eb_gen_081_ostrich__edited 174.2s calls=3 turns=6 (Fake/Uncertain)

- 说明：vLLM逐请求视觉编码耗时/次数未由OpenAI指标暴露，使用mm_cache与客户端processor耗时补充；A组视觉编码来自perf_calls字段。vLLM的prefill/decode服务端时间之和为各请求耗时之和（并发重叠），单请求decode速度与总墙钟产出tok/s需同时看。

## 5. 输入/视觉/证据与缓存一致性

| 组 | 首调prompt一致 | input_tokens | image_tokens | input_ids_sha | pixel_sha | grid_sha | mm_type_sha | 同工具证据一致 | 不一致项 | 工具集差异样本 | vLLM prompt_tokens T/F/unk |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B vLLM 并发4 + Prefix Cache | 60/60 | 60/60 | 60/60 | 60/60 | 60/60 | 60/60 | 60/60 | 60/60 | 0 | 11 | 359/0/0 |
| C vLLM 并发6 + Prefix Cache | 60/60 | 60/60 | 60/60 | 60/60 | 60/60 | 60/60 | 60/60 | 60/60 | 0 | 9 | 361/0/0 |

- B vs C 直接首调核对：prompt_sha一致 60/60，input_stats一致 60/60，同工具证据一致 60 样本。
- 三组共用同一 probe_cache 与 baseline60 TruFor/PIM cache（复制§14.158字节一致），所有组同图调用同专家应得相同证据值；上表同工具证据0差异即验证无缓存/测量异常。

## 6. 逐图差异概览（完整逐图见 `analysis/per_image.csv/json`、`changed_cases.json`）

| 比较 | 有变化样本 | 总体改判 | 局部改判 | 编辑图Tampered丢失 | 未编辑新增FP | 调用顺序变化 | 调用次数变化 | 定位框明显变化 |
|---|---|---|---|---|---|---|---|---|
| A → B | 31 | 6 | 22 | 3 | 1 | 11 | 11 | 8 |
| A → C | 29 | 10 | 20 | 2 | 2 | 10 | 9 | 5 |
| B → C | 30 | 8 | 23 | 1 | 3 | 11 | 10 | 5 |

### A → B 变化样本（31）

| 样本 | 真值V/L | 前组 | 后组 | 总体变化类 | 局部变化类 | 第一次原始输出分歧 |
|---|---|---|---|---|---|---|
| genimage__SD15__836_sdv5_00039__q95 | Fake/Not tampered | Fake/Not tampered [probe,trufor] t5 | Fake/Tampered [probe,trufor] t4 | - | correct_to_error | call#0 (t1→t1, char@298) |
| genimage__Real__eb70b946-fed2-48de-a2ec-8... | Real/Not tampered | Fake/Tampered [probe,trufor] t4 | Real/Not tampered [probe,trufor] t6 | error_to_correct | error_to_correct | call#0 (t1→t1, char@69) |
| mnw__Fake__Adobe_Firefly_v4__Adobe_Firefl... | Fake/Not tampered | Fake/Not tampered [probe,trufor] t5 | Fake/Uncertain [probe,trufor] t4 | - | correct_to_abstain | call#0 (t1→t1, char@95) |
| mnw__Fake__ByteDance_Seedream_v4__ByteDan... | Fake/Not tampered | Fake/Not tampered [probe,trufor] t6 | Fake/Uncertain [probe,trufor] t4 | - | correct_to_abstain | call#3 (t4→t4, char@453) |
| mnw__Fake__Google_Imagen4__Google_Imagen4... | Fake/Not tampered | Fake/Uncertain [probe,trufor,pim] t6 | Fake/Not tampered [probe,trufor] t5 | - | abstain_to_correct | call#0 (t1→t1, char@98) |
| mnw__Real__DIV2K_valid_HR__0857__q95 | Real/Not tampered | Uncertain/Not tampered [probe,trufor] t6 | Real/Not tampered [probe,trufor] t5 | abstain_to_correct | - | call#0 (t1→t1, char@88) |
| autosplice__44747__authentic | Real/Not tampered | Uncertain/Uncertain [probe,trufor] t5 | Uncertain/Not tampered [probe,trufor] t6 | - | abstain_to_correct | call#0 (t1→t1, char@63) |
| autosplice__67476__edited | Fake/Tampered | Fake/Not tampered [probe,trufor] t5 | Fake/Uncertain [probe,trufor,pim] t6 | - | error_to_abstain | call#0 (t1→t1, char@212) |
| autosplice__51724__authentic | Real/Not tampered | Real/Uncertain [trufor,pim,probe] t6 | Uncertain/Uncertain [trufor,pim,probe] t6 | correct_to_abstain | - | call#0 (t1→t1, char@78) |
| columbia__canong3_kodakdcs330_sub_18__aut... | Real/Not tampered | Real/Not tampered [probe,trufor] t4 | Uncertain/Uncertain [probe,trufor] t5 | correct_to_abstain | correct_to_abstain | call#0 (t1→t1, char@70) |
| eb_gen_045_letter_style_outdoor__edited | Fake/Tampered | Fake/Not tampered [probe,trufor] t5 | Fake/Uncertain [probe,trufor] t4 | - | error_to_abstain | call#0 (t1→t1, char@64) |
| eb_gen_026_bird__edited | Fake/Tampered | Fake/Tampered [probe,trufor] t5 | Fake/Not tampered [probe,trufor] t5 | - | correct_to_error | call#0 (t1→t1, char@124) |
| eb_gen_024_cat__original | Fake/Not tampered | Fake/Uncertain [probe,trufor] t5 | Fake/Not tampered [probe,trufor] t5 | - | abstain_to_correct | call#0 (t1→t1, char@61) |
| genimage__SD14__977_sdv4_00143__q95 | Fake/Not tampered | Fake/Not tampered [probe,trufor] t6 | Fake/Uncertain [probe,trufor,pim] t6 | - | correct_to_abstain | call#0 (t1→t1, char@111) |
| genimage__Glide__GLIDE_1000_200_06_600_gl... | Fake/Not tampered | Uncertain/Tampered [probe,trufor,pim] t7 | Uncertain/Uncertain [probe,trufor] t6 | - | error_to_abstain | call#0 (t1→t1, char@71) |
| genimage__Real__9e373e39-cf9e-465b-bdca-f... | Real/Not tampered | Real/Not tampered [probe,trufor] t4 | Real/Not tampered [probe,trufor,pim] t6 | - | - | call#0 (t1→t1, char@74) |
| genimage__Real__3aac7d1b-aa49-41c3-8c33-6... | Real/Not tampered | Real/Not tampered [probe,trufor] t6 | Real/Uncertain [probe,trufor,pim] t6 | - | correct_to_abstain | call#0 (t1→t1, char@159) |
| mnw__Fake__Adobe_Firefly_v4__Adobe_Firefl... | Fake/Not tampered | Fake/Not tampered [probe,trufor] t5 | Fake/Uncertain [probe,trufor] t4 | - | correct_to_abstain | call#0 (t1→t1, char@97) |
| mnw__Fake__Midjourney_v7__Midjourney_v7_1... | Fake/Not tampered | Fake/Uncertain [probe,trufor] t4 | Fake/Uncertain [probe,trufor,pim] t5 | - | - | call#0 (t1→t1, char@95) |
| mnw__Real__DIV2K_valid_HR__0824__q95 | Real/Not tampered | Real/Uncertain [probe,trufor] t4 | Real/Not tampered [probe,trufor] t5 | - | abstain_to_correct | call#0 (t1→t1, char@185) |
| mnw__Real__DIV2K_valid_HR__0808__q95 | Real/Not tampered | Real/Not tampered [probe,trufor] t5 | Real/Uncertain [probe,trufor] t4 | - | correct_to_abstain | call#0 (t1→t1, char@213) |
| autosplice__41587__edited | Fake/Tampered | Fake/Tampered [probe,trufor] t4 | Real/Uncertain [probe,trufor] t5 | correct_to_error | correct_to_abstain | call#0 (t1→t1, char@140) |
| autosplice__55762__edited | Fake/Tampered | Fake/Uncertain [probe,trufor] t4 | Fake/Tampered [probe,trufor] t5 | - | abstain_to_correct | call#0 (t1→t1, char@278) |
| columbia__canonxt_kodakdcs330_sub_11__edited | Fake/Tampered | Fake/Tampered [probe,trufor] t4 | Fake/Tampered [trufor] t2 | - | - | call#0 (t1→t1, char@161) |
| columbia__canong3_kodakdcs330_sub_04__aut... | Real/Not tampered | Real/Uncertain [probe,trufor] t4 | Real/Not tampered [probe,trufor] t6 | - | abstain_to_correct | call#0 (t1→t1, char@67) |
| columbia__canong3_kodakdcs330_sub_04__edited | Fake/Tampered | Fake/Tampered [trufor] t2 | Fake/Tampered [probe,trufor] t4 | - | - | call#0 (t1→t1, char@60) |
| columbia__canong3_canonxt_sub_15__edited | Fake/Tampered | Real/Not tampered [probe,trufor] t5 | Real/Uncertain [probe,trufor] t4 | - | error_to_abstain | call#0 (t1→t1, char@61) |
| eb_gen_081_ostrich__edited | Fake/Tampered | Fake/Tampered [probe,trufor] t5 | Fake/Uncertain [probe,trufor] t4 | - | correct_to_abstain | call#0 (t1→t1, char@222) |
| eb_gen_016_letter_style_real__original | Fake/Not tampered | Real/Not tampered [probe,trufor] t4 | Uncertain/Not tampered [probe,trufor] t6 | error_to_abstain | - | call#0 (t1→t1, char@97) |
| eb_gen_110_gecko__original | Fake/Not tampered | Fake/Uncertain [probe,trufor] t4 | Fake/Uncertain [probe,trufor,pim] t6 | - | - | call#0 (t1→t1, char@92) |
| eb_gen_110_gecko__edited | Fake/Tampered | Uncertain/Uncertain [probe,trufor] t6 | Uncertain/Uncertain [probe,trufor,pim] t6 | - | - | call#0 (t1→t1, char@74) |

### A → C 变化样本（29）

| 样本 | 真值V/L | 前组 | 后组 | 总体变化类 | 局部变化类 | 第一次原始输出分歧 |
|---|---|---|---|---|---|---|
| genimage__Wukong__425_wukong_image188__q95 | Fake/Not tampered | Fake/Uncertain [probe,trufor] t4 | Fake/Not tampered [probe,trufor] t4 | - | abstain_to_correct | call#0 (t1→t1, char@84) |
| genimage__Real__eb70b946-fed2-48de-a2ec-8... | Real/Not tampered | Fake/Tampered [probe,trufor] t4 | Real/Not tampered [probe,trufor] t4 | error_to_correct | error_to_correct | call#0 (t1→t1, char@194) |
| mnw__Fake__ByteDance_Seedream_v4__ByteDan... | Fake/Not tampered | Fake/Not tampered [probe,trufor] t6 | Fake/Uncertain [probe,trufor] t4 | - | correct_to_abstain | call#1 (t2→t2, char@54) |
| mnw__Fake__Google_Imagen4__Google_Imagen4... | Fake/Not tampered | Fake/Uncertain [probe,trufor,pim] t6 | Fake/Uncertain [probe,trufor] t4 | - | - | call#0 (t1→t1, char@98) |
| mnw__Real__DIV2K_valid_HR__0879__q95 | Real/Not tampered | Real/Not tampered [probe,trufor] t5 | Real/Uncertain [probe,trufor] t5 | - | correct_to_abstain | call#0 (t1→t1, char@69) |
| mnw__Real__DIV2K_valid_HR__0814__q95 | Real/Not tampered | Real/Not tampered [probe,trufor] t5 | Real/Uncertain [probe,trufor] t4 | - | correct_to_abstain | call#0 (t1→t1, char@54) |
| autosplice__44747__authentic | Real/Not tampered | Uncertain/Uncertain [probe,trufor] t5 | Uncertain/Not tampered [probe,trufor] t6 | - | abstain_to_correct | call#0 (t1→t1, char@112) |
| autosplice__51724__authentic | Real/Not tampered | Real/Uncertain [trufor,pim,probe] t6 | Uncertain/Uncertain [trufor,probe,pim] t6 | correct_to_abstain | - | call#0 (t1→t1, char@201) |
| columbia__canong3_kodakdcs330_sub_13__edited | Fake/Tampered | Fake/Tampered [probe,trufor] t4 | Fake/Tampered [trufor] t2 | - | - | call#0 (t1→t1, char@266) |
| eb_gen_045_letter_style_outdoor__edited | Fake/Tampered | Fake/Not tampered [probe,trufor] t5 | Fake/Uncertain [probe,trufor] t4 | - | error_to_abstain | call#0 (t1→t1, char@92) |
| eb_gen_024_cat__original | Fake/Not tampered | Fake/Uncertain [probe,trufor] t5 | Fake/Not tampered [probe,trufor] t5 | - | abstain_to_correct | call#0 (t1→t1, char@61) |
| genimage__ADM__161_adm_85__q95 | Fake/Not tampered | Fake/Uncertain [probe,trufor] t5 | Fake/Not tampered [probe,trufor] t5 | - | abstain_to_correct | call#0 (t1→t1, char@130) |
| genimage__Glide__GLIDE_1000_200_06_600_gl... | Fake/Not tampered | Uncertain/Tampered [probe,trufor,pim] t7 | Fake/Tampered [probe,trufor,pim] t7 | abstain_to_correct | - | call#0 (t1→t1, char@71) |
| genimage__Real__9e373e39-cf9e-465b-bdca-f... | Real/Not tampered | Real/Not tampered [probe,trufor] t4 | Uncertain/Uncertain [probe,trufor,pim] t6 | correct_to_abstain | correct_to_abstain | call#0 (t1→t1, char@74) |
| genimage__Real__3aac7d1b-aa49-41c3-8c33-6... | Real/Not tampered | Real/Not tampered [probe,trufor] t6 | Fake/Tampered [probe,trufor] t5 | correct_to_error | correct_to_error | call#0 (t1→t1, char@159) |
| mnw__Fake__ByteDance_Seedream_v4__ByteDan... | Fake/Not tampered | Fake/Uncertain [probe,trufor] t4 | Fake/Not tampered [probe,trufor] t5 | - | abstain_to_correct | call#0 (t1→t1, char@128) |
| mnw__Fake__Midjourney_v7__Midjourney_v7_1... | Fake/Not tampered | Fake/Uncertain [probe,trufor] t4 | Fake/Not tampered [probe,trufor] t5 | - | abstain_to_correct | call#0 (t1→t1, char@95) |
| mnw__Real__DIV2K_valid_HR__0824__q95 | Real/Not tampered | Real/Uncertain [probe,trufor] t4 | Uncertain/Uncertain [probe,trufor] t5 | correct_to_abstain | - | call#0 (t1→t1, char@203) |
| autosplice__41587__edited | Fake/Tampered | Fake/Tampered [probe,trufor] t4 | Real/Uncertain [probe,trufor] t4 | correct_to_error | correct_to_abstain | call#0 (t1→t1, char@270) |
| columbia__canonxt_kodakdcs330_sub_11__aut... | Real/Not tampered | Real/Not tampered [probe,trufor] t5 | Real/Uncertain [probe,trufor,pim] t6 | - | correct_to_abstain | call#0 (t1→t1, char@74) |
| columbia__canonxt_kodakdcs330_sub_11__edited | Fake/Tampered | Fake/Tampered [probe,trufor] t4 | Fake/Tampered [trufor] t2 | - | - | call#0 (t1→t1, char@161) |
| columbia__canong3_kodakdcs330_sub_04__aut... | Real/Not tampered | Real/Uncertain [probe,trufor] t4 | Real/Not tampered [probe,trufor] t5 | - | abstain_to_correct | call#0 (t1→t1, char@67) |
| columbia__canong3_kodakdcs330_sub_04__edited | Fake/Tampered | Fake/Tampered [trufor] t2 | Fake/Tampered [probe,trufor] t4 | - | - | call#0 (t1→t1, char@60) |
| columbia__canong3_canonxt_sub_15__edited | Fake/Tampered | Real/Not tampered [probe,trufor] t5 | Uncertain/Uncertain [probe,trufor,pim] t6 | error_to_abstain | error_to_abstain | call#0 (t1→t1, char@61) |
| eb_gen_081_ostrich__original | Fake/Not tampered | Fake/Not tampered [probe,trufor] t5 | Fake/Tampered [probe,trufor] t4 | - | correct_to_error | call#0 (t1→t1, char@74) |
| eb_gen_081_ostrich__edited | Fake/Tampered | Fake/Tampered [probe,trufor] t5 | Fake/Uncertain [probe,trufor,pim] t6 | - | correct_to_abstain | call#0 (t1→t1, char@222) |
| eb_gen_016_letter_style_real__original | Fake/Not tampered | Real/Not tampered [probe,trufor] t4 | Uncertain/Uncertain [probe,trufor] t5 | error_to_abstain | correct_to_abstain | call#0 (t1→t1, char@97) |
| eb_gen_016_letter_style_real__edited | Fake/Tampered | Fake/Tampered [probe,trufor] t5 | Uncertain/Tampered [probe,trufor] t6 | correct_to_abstain | - | call#0 (t1→t1, char@194) |
| eb_gen_110_gecko__edited | Fake/Tampered | Uncertain/Uncertain [probe,trufor] t6 | Uncertain/Uncertain [probe,trufor,pim] t6 | - | - | call#0 (t1→t1, char@74) |

### B → C 变化样本（30）

| 样本 | 真值V/L | 前组 | 后组 | 总体变化类 | 局部变化类 | 第一次原始输出分歧 |
|---|---|---|---|---|---|---|
| genimage__Wukong__425_wukong_image188__q95 | Fake/Not tampered | Fake/Uncertain [probe,trufor] t6 | Fake/Not tampered [probe,trufor] t4 | - | abstain_to_correct | call#0 (t1→t1, char@81) |
| genimage__SD15__836_sdv5_00039__q95 | Fake/Not tampered | Fake/Tampered [probe,trufor] t4 | Fake/Not tampered [probe,trufor] t6 | - | error_to_correct | call#0 (t1→t1, char@102) |
| mnw__Fake__Adobe_Firefly_v4__Adobe_Firefl... | Fake/Not tampered | Fake/Uncertain [probe,trufor] t4 | Fake/Not tampered [probe,trufor] t6 | - | abstain_to_correct | call#0 (t1→t1, char@103) |
| mnw__Fake__Google_Imagen4__Google_Imagen4... | Fake/Not tampered | Fake/Not tampered [probe,trufor] t5 | Fake/Uncertain [probe,trufor] t4 | - | correct_to_abstain | call#1 (t2→t2, char@138) |
| mnw__Real__DIV2K_valid_HR__0879__q95 | Real/Not tampered | Real/Not tampered [probe,trufor] t5 | Real/Uncertain [probe,trufor] t5 | - | correct_to_abstain | call#0 (t1→t1, char@137) |
| mnw__Real__DIV2K_valid_HR__0814__q95 | Real/Not tampered | Real/Not tampered [probe,trufor] t5 | Real/Uncertain [probe,trufor] t4 | - | correct_to_abstain | call#0 (t1→t1, char@54) |
| mnw__Real__DIV2K_valid_HR__0857__q95 | Real/Not tampered | Real/Not tampered [probe,trufor] t5 | Uncertain/Not tampered [probe,trufor] t6 | correct_to_abstain | - | call#0 (t1→t1, char@102) |
| autosplice__67476__edited | Fake/Tampered | Fake/Uncertain [probe,trufor,pim] t6 | Fake/Not tampered [probe,trufor] t5 | - | abstain_to_error | call#3 (t3→t3, char@322) |
| autosplice__51724__authentic | Real/Not tampered | Uncertain/Uncertain [trufor,pim,probe] t6 | Uncertain/Uncertain [trufor,probe,pim] t6 | - | - | call#0 (t1→t1, char@78) |
| columbia__canong3_kodakdcs330_sub_18__aut... | Real/Not tampered | Uncertain/Uncertain [probe,trufor] t5 | Real/Not tampered [probe,trufor] t5 | abstain_to_correct | abstain_to_correct | call#1 (t2→t2, char@191) |
| columbia__canong3_kodakdcs330_sub_13__edited | Fake/Tampered | Fake/Tampered [probe,trufor] t4 | Fake/Tampered [trufor] t2 | - | - | call#0 (t1→t1, char@194) |
| eb_gen_026_bird__edited | Fake/Tampered | Fake/Not tampered [probe,trufor] t5 | Fake/Tampered [probe,trufor] t5 | - | error_to_correct | call#0 (t1→t1, char@384) |
| genimage__ADM__161_adm_85__q95 | Fake/Not tampered | Fake/Uncertain [probe,trufor] t4 | Fake/Not tampered [probe,trufor] t5 | - | abstain_to_correct | call#0 (t1→t1, char@127) |
| genimage__SD14__977_sdv4_00143__q95 | Fake/Not tampered | Fake/Uncertain [probe,trufor,pim] t6 | Fake/Not tampered [probe,trufor] t5 | - | abstain_to_correct | call#0 (t1→t1, char@136) |
| genimage__Glide__GLIDE_1000_200_06_600_gl... | Fake/Not tampered | Uncertain/Uncertain [probe,trufor] t6 | Fake/Tampered [probe,trufor,pim] t7 | abstain_to_correct | abstain_to_error | call#0 (t1→t1, char@93) |
| genimage__Real__9e373e39-cf9e-465b-bdca-f... | Real/Not tampered | Real/Not tampered [probe,trufor,pim] t6 | Uncertain/Uncertain [probe,trufor,pim] t6 | correct_to_abstain | correct_to_abstain | call#0 (t1→t1, char@111) |
| genimage__Real__3aac7d1b-aa49-41c3-8c33-6... | Real/Not tampered | Real/Uncertain [probe,trufor,pim] t6 | Fake/Tampered [probe,trufor] t5 | correct_to_error | abstain_to_error | call#0 (t1→t1, char@171) |
| mnw__Fake__Adobe_Firefly_v4__Adobe_Firefl... | Fake/Not tampered | Fake/Uncertain [probe,trufor] t4 | Fake/Not tampered [probe,trufor] t5 | - | abstain_to_correct | call#0 (t1→t1, char@106) |
| mnw__Fake__ByteDance_Seedream_v4__ByteDan... | Fake/Not tampered | Fake/Uncertain [probe,trufor] t4 | Fake/Not tampered [probe,trufor] t5 | - | abstain_to_correct | call#0 (t1→t1, char@296) |
| mnw__Fake__Midjourney_v7__Midjourney_v7_1... | Fake/Not tampered | Fake/Uncertain [probe,trufor,pim] t5 | Fake/Not tampered [probe,trufor] t5 | - | abstain_to_correct | call#0 (t1→t1, char@321) |
| mnw__Real__DIV2K_valid_HR__0824__q95 | Real/Not tampered | Real/Not tampered [probe,trufor] t5 | Uncertain/Uncertain [probe,trufor] t5 | correct_to_abstain | correct_to_abstain | call#0 (t1→t1, char@185) |
| mnw__Real__DIV2K_valid_HR__0808__q95 | Real/Not tampered | Real/Uncertain [probe,trufor] t4 | Real/Not tampered [probe,trufor] t5 | - | abstain_to_correct | call#0 (t1→t1, char@60) |
| autosplice__55762__edited | Fake/Tampered | Fake/Tampered [probe,trufor] t5 | Fake/Uncertain [probe,trufor] t4 | - | correct_to_abstain | call#0 (t1→t1, char@164) |
| columbia__canonxt_kodakdcs330_sub_11__aut... | Real/Not tampered | Real/Not tampered [probe,trufor] t5 | Real/Uncertain [probe,trufor,pim] t6 | - | correct_to_abstain | call#0 (t1→t1, char@74) |
| columbia__canong3_canonxt_sub_15__edited | Fake/Tampered | Real/Uncertain [probe,trufor] t4 | Uncertain/Uncertain [probe,trufor,pim] t6 | error_to_abstain | - | call#0 (t1→t1, char@243) |
| eb_gen_081_ostrich__original | Fake/Not tampered | Fake/Not tampered [probe,trufor] t5 | Fake/Tampered [probe,trufor] t4 | - | correct_to_error | call#0 (t1→t1, char@219) |
| eb_gen_081_ostrich__edited | Fake/Tampered | Fake/Uncertain [probe,trufor] t4 | Fake/Uncertain [probe,trufor,pim] t6 | - | - | call#0 (t1→t1, char@235) |
| eb_gen_016_letter_style_real__original | Fake/Not tampered | Uncertain/Not tampered [probe,trufor] t6 | Uncertain/Uncertain [probe,trufor] t5 | - | correct_to_abstain | call#0 (t1→t1, char@280) |
| eb_gen_016_letter_style_real__edited | Fake/Tampered | Fake/Tampered [probe,trufor] t5 | Uncertain/Tampered [probe,trufor] t6 | correct_to_abstain | - | call#0 (t1→t1, char@194) |
| eb_gen_110_gecko__original | Fake/Not tampered | Fake/Uncertain [probe,trufor,pim] t6 | Fake/Uncertain [probe,trufor] t4 | - | - | call#0 (t1→t1, char@128) |

## 7. synthesis 与报告质量复核概览

- `A Transformers 原始串行（48GB重跑）`：synthesis完成 59/60，截断 0，生成tok均值 222.2 / P50 222.0 / max 368，synthesis耗时合计 428.7s / 均值 7.14s；冻结字段保持 60/60、证据链保持 60/60；synthesis_check={"pass": 59, "skipped_invalid_verdict": 1}；evidence_check={"pass": 58, "pass_after_correction": 2}，问题类型={"misattributed_field": 2}。
  - `genimage__Real__e283dbf2-952e-40df-8085-b...` [misattributed_field/trufor_expert] TruFor 返回的候选 c2（ ）响应中等（0.52555）且可靠性中等（0.448697） — 0.52555 是 trufor_expert 的 candidate_regions.c2.mean_response，不是句子所称的 reliability
  - `eb_gen_024_cat__original` [misattributed_field/trufor_expert] TruFor 返回的局部编辑检测分数 0.3692 低于其诊断阈值（0.5） — 0.5 是 trufor_expert 的 threshold，不是句子所称的 score
- `B vLLM 并发4 + Prefix Cache`：synthesis完成 60/60，截断 0，生成tok均值 232.1 / P50 229.0 / max 345，synthesis耗时合计 510.1s / 均值 8.50s；冻结字段保持 60/60、证据链保持 60/60；synthesis_check={"pass": 60}；evidence_check={"pass": 57, "failed": 2, "pass_after_correction": 1}，问题类型={"misattributed_field": 1, "fabricated_expert_result": 2, "same_region_citation": 1}。
  - `genimage__Wukong__425_wukong_image188__q95` [misattributed_field/trufor_expert] 局部编辑检测工具 trufor（E-757158e34c）返回低分（0.0315）且无高响应候选 — 0.0315 是 trufor_expert 的 raw_metric，不是句子所称的 response
  - `autosplice__51724__edited` [fabricated_expert_result/pim_expert] 若 pim 返回的证据与 trufor 一致 — pim_expert 在本会话没有产生任何 token，句子却陈述了它的结果
  - `autosplice__51724__edited` [fabricated_expert_result/pim_expert] 若 pim 返回的证据与 trufor 矛盾 — pim_expert 在本会话没有产生任何 token，句子却陈述了它的结果
  - `genimage__Real__62b0de4a-7748-4331-9cb7-2...` [same_region_citation/None] pim 尚未测量，但其高响应区域可能与 trufor 重叠，若其响应在 [432, 108, 832, 574] 区域且响应高，可独立支持局部 Tampered，但当前无 pim 数据 — c1 [432, 108, 832, 574] 只有 TruFor 来源（E-8798fe6787）；当前候选证据未确认 c1 与 PIM 热区有足够的热区重叠（overlap 为空/0）。两位都已调用或 PIM 在请求框内有响应，不能代替热区交集。
- `C vLLM 并发6 + Prefix Cache`：synthesis完成 59/60，截断 0，生成tok均值 225.9 / P50 215.0 / max 397，synthesis耗时合计 596.6s / 均值 9.94s；冻结字段保持 60/60、证据链保持 60/60；synthesis_check={"pass": 59, "skipped_invalid_verdict": 1}；evidence_check={"pass": 57, "failed": 3}，问题类型={"unsupported_rule_threshold": 1, "misattributed_field": 2}。
  - `columbia__canonxt_kodakdcs330_sub_19__aut...` [unsupported_rule_threshold/None] c3 响应均低于 0.53 — 0.53 被写成强档/阈值规则，但本会话规则阈值不包含该值（可用规则阈值：0.5, 0.6, 0.75, 0.9）；不能把证据中的百分比或其他字段数值当作规则阈值
  - `genimage__ADM__161_adm_85__q95` [misattributed_field/trufor_expert] trufor工具返回低响应（0.4134）且无强候选 — 0.4134 是 trufor_expert 的 raw_metric，不是句子所称的 response
  - `mnw__Real__DIV2K_valid_HR__0858__q95` [misattributed_field/trufor_expert] TruFor 局部检测分数 0.0950 且响应区域与原图自然纹理一致 — 0.095 是 trufor_expert 的 raw_metric，不是句子所称的 response

报告与最终标签/专家证据一致性、代表案例与人工复核详见后附 `review_notes.md`（或单独文件）。

## 8. 七问明确回答

1. **vLLM 并发4/并发6在60图上能否保持§14.160加速收益**：A总墙钟 4498.0s（去模型加载稳态 4481.6s）；B vLLM c4 冷启动 40.1s、服务 1201.1s、总墙钟 1241.3s，相对A按总墙钟 **3.624×**（按实际运行墙钟(A去模型加载 **4481.6s** / B服务 **1201.1s**) **3.731×**）；C vLLM c6 冷启动 41.1s、服务 1073.1s、总墙钟 1114.3s，相对A总墙钟 **4.037×**（按实际运行墙钟(A去模型加载 / C服务) **4.176×**）。缓存命中与KV/显存/并发数据见§4.2；加速包含生成长度/调用路径差异（输出tok A=123912、B=134509、C=145625；调用数 A=120、B=125、C=123；轮次 A=284、B=290、C=289），不能把全部墙钟差归为纯后端加速。
2. **两种配置是否引起总体/局部判断能力退化**：总体正确 A 52/60 (Acc 0.8667)、B 51/60 (0.8500)、C 48/60 (0.8000)；局部正确 A 38/60 (Acc 0.6333, P 0.8462, R 0.6111, F1 0.7097)、B 34/60 (Acc 0.5667, P 0.9000, R 0.5000, F1 0.6429)、C 36/60 (Acc 0.6000, P 0.7500, R 0.5000, F1 0.6000)；编辑图Tampered检出率 A 11/18、B 9/18、C 9/18；未编辑局部FP率 A 2/42、B 1/42、C 3/42；bbox IoU A 0.4608、B 0.3627、C 0.3921。**结论：是，均引起退化**：B总体-1、局部-4、编辑检出11→9、bbox .4608→.3627；C总体-4、局部-2、编辑检出11→9、未编辑FP2→3、总体弃权4→9、bbox .4608→.3921；C退化幅度大于B。详见§2/§6与review_notes逐案复核。
3. **并发6在12图上的局部优势能否在60图复现**：C局部正确 36/60 vs B 34/60（差 +2），局部TP/FP/弃权 B=9/1/23 vs C=9/3/19，bbox IoU B=0.3627 vs C=0.3921；**结论：未稳健复现为质量优势**：C局部正确虽比B高2张（36 vs34），但编辑检出同为9/18（低于A11）、未编辑FP3/42差于B1/42和A2/42、局部F1 .600低于B .643、整体正确48低于B51和A52；仅未编辑弃权12<16略低，同时C2批次波动/截断更明显。
4. **哪种配置更有利于局部检出、控制误报和减少弃权**：编辑检出 B 9/18 vs C 9/18（A 11/18）；未编辑FP B 1/42 vs C 3/42（A 2/42）；编辑弃权 B 7/18 vs C 7/18；未编辑弃权 B 16/42 vs C 12/42；总体弃权 A/B/C=4/6/9；局部专家测量覆盖 A/B/C=1.0/1.0/1.0。**结论：A最优**（检出11/18、局部F1.710、整体/局部弃权结构最好）；B在vLLM中FP控制最优(1/42, Precision .900)但检出9/18、编辑弃权7/18；C检出9/18、FP3/42、Precision .750、总体弃权9/60最差；以质量优先不选C。
5. **专家自主调用及synthesis质量是否受到明显影响**：专家调用次数 A/B/C=120/125/123，首调分布 A={'probe': 56, 'trufor': 4, 'pim': 0}、B={'probe': 56, 'trufor': 4, 'pim': 0}、C={'probe': 55, 'trufor': 5, 'pim': 0}，单专家比例 A/B/C=0.0500/0.0500/0.0667，PIM总调用 A/B/C=3/8/7，LAST CHECK触发样本 A/B/C=58/58/56；synthesis完成 A/B/C=59/60/59，synthesis_check/evidence_check/问题类型见§3与§7。**结论：明显受影响**：PIM调用3→8/7、三专家样本3→8/7、格式重试6→9/13、截断5→8/12，synthesis耗时/长度增加且B/C evidence_check失败2/3（A0 failed但2 corrected），B存在虚构PIM陈述个例、C存在阈值/归属错误；synthesis完成59/60、60/60、59/60（A/C各1例invalid verdict跳过），冻结/证据链60/60；报告规则应用质量下降。
6. **综合准确率、定位、稳定性、速度和显存推荐哪种配置作为正式深判批量评测后端**：**推荐A（Transformers原始串行）**。按总体/局部判断、定位与稳定性优先于速度，A总体52/60、局部38/60、bbox .4608、F1 .7097均优于B/C，且无vLLM新引入的报告引用失败；B/C虽达3.624×/4.037×总墙钟加速及明显TTFT/prefill/并发收益，但准确率/局部检出/bbox/evidence_check/稳定性未达到保持要求。如仅用于非权威批量初筛且必须使用vLLM，B并发4相对优于C并发6（总体51 vs48、BA .847 vs.785、局部Precision .900 vs.750、FP1 vs3、总体弃权6 vs9、evidence_check failed2 vs3），但需人工复核与异常标记；C不推荐作为优先批量后端。
7. **是否具备合并main的条件**：**不具备**。本轮仅测评、未合main；B/C在60图上未保持A的准确率/局部定位/bbox/报告引用一致性，存在并发数值非确定性、C2批次波动、A/C各1例invalid verdict、B虚构PIM引用等问题；需先解决或约束这些质量缺陷并在60图（含重复运行）验证与A相当后，才具备讨论合并条件。正式默认继续A串行；分支只保留§14.161实验结果与代码，不合并main。详细结论见review_notes与KNOWN_ISSUES §AA。

## 9. 200/1000图深判时间估算（基于60图实测摊销线性外推，估算非实测）

| 组 | 摊销s/图(总) | 200图h(总) | 1000图h(总) | 摊销s/图(服务/去加载) | 200图h(服务) | 1000图h(服务) | 相对A总墙钟加速 |
|---|---|---|---|---|---|---|---|
| A Transformers 原始串行（48GB重跑） | 74.97 | 4.16 | 20.82 | 74.69 | 4.15 | 20.75 | 1.000 |
| B vLLM 并发4 + Prefix Cache | 20.69 | 1.15 | 5.75 | 20.02 | 1.11 | 5.56 | 3.624 |
| C vLLM 并发6 + Prefix Cache | 18.57 | 1.03 | 5.16 | 17.89 | 0.99 | 4.97 | 4.037 |

- 估算未实际运行200/1000图；总墙钟口径列含一次性冷启动/加载（大批量下被摊薄），服务口径列对A使用去模型加载稳态墙钟、对B/C使用连续服务墙钟；实际受数据集长度分布、长尾、专家缓存/在线耗时、KV/排队影响。

## 10. 人工复核、因果分析与七问结论（§14.161）

### 10.1 运行完整性与输入/缓存一致性

- 执行顺序严格 A1→A2→B1→B2→C1→C2，每批30张，六批全部 `30/30`、`failures=0`、无 OOM、无预算耗尽、无协议违规、无推理失败、无 vLLM 抢占；B1/B2 共用同一 vLLM 服务（服务墙钟1201.121s，冷启动40.089s，组总墙钟1241.291s，两批间隔1.728s）；C1/C2 共用同一 vLLM 服务（服务1073.128s，冷启动41.080s，组总墙钟1114.297s，间隔1.702s）。A 两批分别加载模型（模型加载合计16.387s），总墙钟4497.971s（A1 2412.217s + A2 2085.754s）。vLLM server log 无 ERROR/Traceback/OOM/preemption 记录。
- 输入协议核对：B/C 与 A 逐样本首调 prompt_sha、input_tokens、image_tokens、附图数、input_ids SHA、pixel_values SHA、image_grid_thw SHA、mm_token_type_ids SHA 全部 **60/60 完全一致**，不一致项0；B/C 对 A 的同工具证据值（support/raw_metric）**60/60 一致**，0差异；B vs C 首调 prompt_sha/input_stats 60/60一致、同工具证据值60样本一致；vLLM 服务端 `prompt_tokens` 与实际本地 processor 逐调用完全一致（B 359/359、C 361/361，match_false=0, unknown=0）。因此不存在输入协议、图像预处理、专家缓存或证据测量异常；工具集差异仅来自模型路径选择（B 11样本、C 9样本有工具集差异，如额外/省略PIM或省略PROBE）。

### 10.2 总体/局部/定位结果复核

- 总体：A 正确52/60（Acc .8667, BA .8611, P .9412, R .8889, F1 .9143；真图FP 2/24、假图漏检2/36、假图弃权2、总体弃权4）；B 51/60（.8500, BA .8472, P .9688, R .8611, F1 .9118；FP1/24、漏检2/36、假图弃权3、总体弃权6）；C 48/60（.8000, BA .7847, P .9394, R .8611, F1 .8986；FP2/24、漏检1/36、假图弃权4、总体弃权9）。相对A，B 净-1正确（改对2、由正确转弃权2、由正确转错误1、错误转弃权1，其中严格口径弃权计错）；C 净-4（改对2、由正确转弃权4、由正确转错误2、错误转弃权2）。C 总体正确/BA/总体弃权明显退化；B 总体退化较小但仍有行为/局部退化。
- 局部：A 正确38/60（Acc .6333, P .8462, R .6111, F1 .7097；编辑TP 11/18=61.11%、未编辑FP 2/42=4.76%、编辑弃权3/18=16.67%、未编辑弃权13/42=30.95%）；B 34/60（.5667, P .9000, R .5000, F1 .6429；TP9/18=50%、FP1/42=2.38%、编辑弃权7/18=38.89%、未编辑弃权16/42=38.10%）；C 36/60（.6000, P .7500, R .5000, F1 .6000；TP9/18=50%、FP3/42=7.14%、编辑弃权7/18=38.89%、未编辑弃权12/42=28.57%）。三组局部专家实际测量覆盖率均60/60=100%，已测量样本局部正确率即上述.6333/.5667/.6000。B 的局部Precision/未编辑FP优于A/C，但编辑检出和编辑弃权明显变差；C 局部准确率比B高2张，但来自未编辑弃权更少（12 vs16）而非检出增加，同时未编辑FP3/42、Precision .75、F1 .60更差。联合（总体+局部同时正确）：A 36/60=.6000 > C 33/60=.5500 > B 32/60=.5333。
- 分数据集/四类：GenImage 总体/局部/联合 A 10/8/8、B 11/6/6、C 10/9/9；MNW A11/8/7、B12/6/6、C10/7/6；AutoSplice A10/5/5、B8/6/5、C8/5/4；Columbia A11/10/10、B10/10/10、C11/10/10；EditBench A10/7/6、B10/6/5、C9/5/4。四类（真实未编辑/整图生成/真实底图编辑/生成底图编辑）总体/局部正确：A 20/18、16/9、11/7、5/4；B 20/19、16/6、10/7、5/2；C 17/16、17/11、10/6、4/3。B/EeditBench、AutoSplice、整图生成局部退化明显；C EditBench、MNW、AutoSplice、真实未编辑总体退化明显。
- 空间定位（18张编辑图统一zero-imputed）：A bbox .4608/mask .4023/hit .6111；B .3627/.3076/.4444；C .3921/.3335/.5000。真正判Tampered定位：A n=11 IoUb.7540/IoUm.6584/hit1.000；B n=9 IoUb.7253/IoUm.6152/hit.8889（`autosplice__55762__edited` 虽判Tampered但定位框IoU仅.0409未命中）；C n=9 IoUb.7841/IoUm.6671/hit1.000。三组在编辑图局部Uncertain状态均未保留候选框（with_region_n=0），Not tampered编辑图亦无框；B仅1张未编辑局部Uncertain保留候选框（`genimage__Real__3aac7d1b...`，bbox [0,0,470,398]）。因此总体IoU下降主要来自检出数减少/未输出bbox，而非Uncertain保留候选框使指标膨胀；在“已判Tampered”子集内B/C的IoUb不低（B .725/C .784 vs A .754），但B出现1个错框、C少检出2张拉低全18张统一指标。
- 局部错误清单：A编辑漏检7张（FP2：`genimage__Real__eb70b946...`、`genimage__Glide...`）；B编辑漏检9张（新增漏检 `eb_gen_026_bird__edited`、`autosplice__41587__edited`、`eb_gen_081_ostrich__edited`；FP1 `genimage__SD15__836_sdv5_00039`）；C编辑漏检9张（新增漏检 `autosplice__41587__edited`、`eb_gen_081_ostrich__edited`、`eb_gen_016_letter_style_real__edited` 由整体正确转弃权；FP3 `genimage__Glide...`、`genimage__Real__3aac7d1b...`、`eb_gen_081_ostrich__original`）。

### 10.3 专家自主调用/结案行为复核

- 调用次数：A probe57/trufor60/pim3（总120）；B 57/60/8（总125）；C 56/60/7（总123）。首调A/B均 P56/T4/M0，C P55/T5/M0；PIM 首调三组均0，全部发生在其他专家之后（A/B/C均在TruFor之后：3/8/7）。不同专家集合1/2/3：A 3/54/3，B 3/49/8，C 4/49/7；调用次数1/2/3分布与之一致（三专家调用均只出现在 probe→trufor→pim 或 trufor→pim→probe）。均值调用/图 A2.000 >? B2.083、C2.050；模型轮次合计 A284（4.733/图）、B290（4.833）、C289（4.817）。说明后端变化明显增加PIM复核调用（B +5、C +4）和轻微增加轮次/调用；首调选择仅C多1张TruFor（少1张PROBE）。
- LAST CHECK：触发样本 A58/B58/C56；检查条目数 A124/B125/C127；触发后补测样本均56；after_check `called` A85/B83/C90，`concluded_without_new_measurement` A39/B42/C37；调用补测工具 trufor A73/B72/C75、pim A1/B2/C2；unresolved A2/B4/C1。后端对LAST CHECK触发率总体相近，但C更常在检查后补测（called 90 vsA85）且检查条目最多，与其更多重试/轨迹波动一致；B unresolved略多。
- 格式/截断/冲突/失败：格式重试 A6/B9/C13；截断 A5/B8/C12；预算耗尽0；协议违规0；推理失败0；最终标签冲突 `verdict_validation_failed` A1/B0/C1；`final_label_inconsistent` A1/B0/C1（真实冲突样本：A `genimage__Glide...` Uncertain/Tampered；C `eb_gen_016_letter_style_real__edited` Uncertain/Tampered），两者synthesis均因 `skipped_invalid_verdict` 跳过；verdict_validation status A pass59/failed1，B pass60，C pass59/failed1；local_downgrade均为0。C的C2批次出现9次截断、9次格式重试、局部FP3，批次波动明显（C1总体26/30局部20/30 vs C2整体22/30局部16/30）。
- 独立synthesis：完成 A59/60（1因invalid verdict跳过）、B60/60、C59/60（1跳过）；截断均0；生成token均值 A222.2/B232.1/C225.9（P50 222/229/215，最大368/345/397）；synthesis总耗时 A428.70s/B510.07s/C596.63s，均值7.14/8.50/9.94s；retry/attempts均0/59,60,59；冻结字段保持60/60、证据链保持60/60；synthesis_check pass：A59、B60、C59（其余skipped_invalid_verdict）。B/C的synthesis更慢、更长，部分来自并发资源竞争（服务decode总和B3973s/C5191s vsA客户端decode702s但并发），不能单独视为报告变差。
- synthesis/报告质量：evidence_check状态 A pass58+pass_after_correction2（2条misattributed_field）；B pass57+failed2+pass_after_correction1（findings：misattributed_field1、fabricated_expert_result2、same_region_citation1）；C pass57+failed3（unsupported_rule_threshold1、misattributed_field2）。代表问题：
  1. **B `genimage__Wukong__425_wukong_image188__q95`**：TruFor raw_metric 0.0315 被写成“response 0.0315”（evidence_check failed/numeric label misattribution）。
  2. **B `autosplice__51724__edited`**：未调用PIM，但synthesis出现“若pim返回的证据与trufor一致/矛盾”的假设结果陈述（evidence_check failed `fabricated_expert_result`），调查报告工具状态本身写“未调用pim”；属报告引用瑕疵，不是PIM测量或标签变化。
  3. **B `genimage__Real__62b0de4a...`**：提及PIM尚未测量但其热区可能与TruFor c1重叠、若响应该可独立支持局部Tampered（`same_region_citation`，经纠正转pass_after_correction）。
  4. **C `columbia__canonxt_kodakdcs330_sub_19__authentic`**：把证据数值0.53写成阈值规则（`unsupported_rule_threshold`，failed）；**C `genimage__ADM__161_adm_85`/`mnw__Real__DIV2K_valid_HR__0858`**：TruFor raw_metric 0.4134/0.0950被表述为response（`misattributed_field`，failed）。
  5. **A `genimage__Real__e283dbf2...`/`eb_gen_024_cat__original`**：同样存在raw_metric/candidate字段与reliability/threshold混淆，经纠正为pass_after_correction（说明来源文字瑕疵在A也存在，但B/C出现未纠正failed更多）。
  6. **C `eb_gen_081_ostrich__original`**（局部FP，truth Not tampered）：调查报告明确写“TruFor 强候选 c1 位于水印区域，响应高且可靠性高，支持局部编辑”，与“可见水印等非内容结构只排除该候选”的规则相悖；evidence_check仍pass（说明现有检查器未覆盖此类语义/规则误用），synthesis延续该错误标签但引用数值本身真实。
  7. **B/C `autosplice__41587__edited`**报告/合成均正确引用PROBE 0.002675、TruFor候选c1响应0.877/可靠性0.777，但把强候选解释为“证据不足/不能推翻整图真实”，与规则“TruFor强响应+高可靠性可独立支持局部Tampered且局部Tampered必须总体Fake”相悖；属模型规则应用漂移，非数字引用错误。
  8. **A `autosplice__41587__edited`**调查报告写“右上角黄色出租车车顶及车身”，但候选归一化bbox为[742,0,1000,193]（按y0,x0,y1,x1对应画面左下方，真值mask也在左下区域），其synthesis写“左下角”；该位置文字矛盾未被evidence_check拦截；B/C synthesis也写左下角（与候选一致）。
  9. 未发现完成synthesis中把已调用专家明确写成“未调用/未测量”的自动规则命中（仅存在上述PIM未测却虚构假设结果的B个例）；所有完成synthesis的冻结标签/证据链保持60/60，报告总体与自身最终标签一致（包括错误标签样本），但“与真值/规则是否一致”受模型判断漂移影响。A Glide、C eb016 edited两个invalid verdict样本无独立synthesis报告，调查报告记录了冲突状态。
- 总体判断：后端变化**明显影响**自主工具选择与报告质量——PIM复核增加（B8/C7 vsA3）、重试/截断增加（B9/8、C13/12 vs A6/5）、synthesis耗时/长度增加、B/C出现更多evidence_check failed与报告规则误用，并出现A/C各1例invalid verdict跳过synthesis。虽然synthesis完成率/冻结保持率仍高，但引用规范和规则一致性下降，不能仅凭完成率判定质量保持。

### 10.4 逐图第一次分歧与因果归因（关键案例）

- 自动对比：三对全部60/60样本的MLLM原始输出均存在文本差异；A/B 59/60首处分歧在第1次模型调用(call0)，1例在call3（ByteDance Seedream）；A/C 58/60在call0、2例在call1；B/C 54/60在call0、5例在call1、1例在call3。首处不一致的prompt_sha/input_stats凡可比均相同（与§10.1首调哈希60/60一致）。因此绝大多数差异链起点是**相同prompt/图像/证据下的greedy原始输出文本差异**（vLLM FLASH_ATTN/连续批处理/PagedAttention数值路径 vs Transformer SDPA），随后经工具选择/结案协议放大为路径、局部/总体标签或bbox变化；不是输入协议/专家缓存错误。少量后续轮次才分歧的样本也均以首调完全一致为前提。
- **EditBench 026_bird edited（`eb_gen_026_bird__edited`，用户指定重点复查）**：三组证据完全相同（PROBE AI-generated 0.984098；TruFor raw0.377142；c1响应0.744/可靠性0.414/面积0.3351；c2 0.815/0.635/0.0063；c3 0.524/0.636）。A Fake/Tampered，bbox c1 [63,0,1000,823]；B Fake/Not tampered，无bbox；C Fake/Tampered，同bbox。首处分歧A/B在call0 char@124、B/C char@384、A/C无标签差异；三组同用probe→trufor，无PIM，报告/合成引用数值准确。A/C认为c1中等响应结合鸟体/水下异常位置支持局部Tampered；B认为c2高响应位于“Imagen”水印可由水印解释、c1可靠性不足故Not tampered。结论：**输入/证据完全一致，差异来自后端数值导致的首轮输出分叉+随后对同一中等证据/水印例外的判断分叉**；B的局部正确→错误（漏检1），C复现A路径。无法仅凭日志断言具体哪一token改变，但可排除缓存/输入协议/证据测量异常。
- **强响应被忽略（`autosplice__41587__edited`）**：证据相同：PROBE Real 0.002675；TruFor raw0.856424；强候选c1响应0.877/可靠性0.777/面积3.49%。A正确判Fake/Tampered并输出bbox [742,0,1000,193]；B与C均判Real/Uncertain且无bbox，首处分歧在call0（char@140 A/B、@270 A/C）。B/C报告/合成正确写出0.877/0.777但称“局部证据不足/不能推翻整图真实/缺乏第二位专家”，与规则直接冲突（未调用PIM，但强TruFor候选本可独立支持）；A/B与B/C均为正确→错误（整体）与正确→弃权/丢失定位。这是60图中最明确的“专家强响应被忽略”回归案例。
- **强响应被错误接纳/局部FP**：
  - `genimage__SD15__836_sdv5_00039__q95`（truth Fake/Not tampered）：证据probe0.99997、TruFor raw0.111649、强c1 0.776/0.650、c2 0.757/0.799（小面积）；A/C判Not tampered（解释为太阳镜自然结构），B判Tampered并输出bbox [219,486,301,713]（局部correct→error）；首处分歧call0 char@298。B引用了强响应数值但忽略原图自然结构解释；A/B/C均未调用PIM。说明同一强证据在不同后端运行会被不同解读，B新产生FP。
  - `eb_gen_081_ostrich__edited`（truth Fake/Tampered）：证据probe0.645046、TruFor c1 0.746/0.474、c2强0.871/0.768；A判Tampered（接受c1），B/C判Uncertain/无bbox（C额外调PIM peak0.988仍Uncertain），首处分歧call0 char@222/235；A由正确检出→B/C失去局部检出（B/C均将c2归因水印，C PIM也未纠正）。
  - `eb_gen_081_ostrich__original`（truth Fake/Not tampered）：C把TruFor强c1（水印区域bbox [915,866,991,987]）作为支持局部Tampered并输出bbox，产生局部FP，且报告明文称水印区域支持Tampered（规则误用）；A/B判Not tampered。首处分歧call0 char@74。
  - `autosplice__55762__edited`（truth Fake/Tampered）：A/C局部Uncertain、B局部Tampered但bbox IoU仅0.0409未命中（定位错位）；B为局部TP但定位失败。
- **PIM复核改变结论的案例**：
  - `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95`（truth Fake/Not tampered）：A与C调用PIM，PIM peak0.937/high_fraction0.1636独立候选c1 [172,27,852,1000]；A最终Uncertain/Tampered（`verdict_validation_failed`，synthesis skipped），C最终Fake/Tampered（整体Fake正确但局部FP，bbox [203,59,820,1000]）；B未调PIM，最终Uncertain/Uncertain，无bbox。说明PIM复核使A/C产生/保留局部Tampered候选，C因此把整体Uncertain改Fake但局部FP，B因未调PIM局部弃权；首处分歧call0 char@71/93。
  - `genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95`（truth Real/Not tampered）：A/B/C均调PIM（peak0.957、high_fraction0.0359、bbox [120,620,649,910]，在椅子区域）；A/B最终Real/Not tampered，C最终Uncertain/Uncertain（overall/local correct→abstain），首处分歧call0 char@74/111；C报告中PIM与TruFor区域不重叠、PIM未在TruFor请求区域复现，故无法确认；报告引用PIM数值真实但结论受PIM解释影响。
  - `autosplice__67476__edited`（truth Fake/Tampered）：A/C不调PIM判Fake/Not tampered（漏检）；B额外调PIM（peak0.996、high_fraction0.3603、bbox [0,84,1000,926]）后判Fake/Uncertain（仍漏检但由FN转局部弃权，trunc1），首处分歧call0 char@212（A/B）与B/C call3；PIM强响应未转为Tampered。
  - `columbia__canong3_canonxt_sub_15__edited`（truth Fake/Tampered）：A 判 Real/Not tampered（错误）；B 为 probe→trufor 后判 Real/Uncertain；C 额外调 PIM（peak0.969）后判 Uncertain/Uncertain（错误→弃权）；各报告引用相应证据值，非缓存错误。
  - `autosplice__51724__authentic`（truth Real/Not tampered）：A/B/C均调用PIM（peak0.325、high_fraction0.0），调用顺序 A/B 为 trufor→pim→probe、C 为 trufor→probe→pim；A 整体 Real（正确），B/C 整体 Uncertain（correct→abstain）；A/C evidence_check pass，B 的报告问题另见其 edited 样本；说明PIM未出高响应时不同后端仍会因输出数值路径改变整体弃权，报告需人工复核。
- **其他整体改判案例**：
  - `genimage__Real__eb70b946...`（truth Real/Not tampered）：A误判Fake/Tampered（强c1 0.773/0.858但右侧边缘自然结构被忽略），B/C纠正为Real/Not tampered（error→correct）；首处分歧call0 char@69/194。
  - `mnw__Real__DIV2K_valid_HR__0857__q95`（truth Real/Not tampered）：A/C因PROBE0.5684中间区间+弱局部判Uncertain，B判Real/Not tampered（abstain→correct）；首处分歧call0 char@88/102。
  - `autosplice__51724__authentic`：A整体Real→B/C Uncertain（correct→abstain）；`columbia__canong3_kodakdcs330_sub_18__authentic`：A正确Real→B Uncertain（correct→abstain）→C恢复Real；`autosplice__41587__edited`：A正确Fake/Tampered→B/C Real/Uncertain（correct→error）；`genimage__Real__3aac7d1b...`：A/B整体Real（B局部Uncertain并截断1）→C Fake/Tampered（correct→error/local FP，TruFor c1 0.820/0.463中等响应被C当作确定局部编辑且PROBE 0.001505低分被局部Tampered强制Fake覆盖）；`eb_gen_016_letter_style_real__edited`：A/B正确Fake/Tampered→C Uncertain/Tampered（correct→abstain overall；局部仍Tampered但overall非Fake触发invalid verdict，synthesis跳过）；`eb_gen_016_letter_style_real__original`：A误判Real/Not tampered（error）→B Uncertain/Not tampered、C Uncertain/Uncertain（仍错，错误→弃权）；`genimage__Real__9e373e39...` C由Real转Uncertain；`DIV2K0824` A Real/Uncertain（正确）→C Uncertain/Uncertain（correct→abstain）。
- 无法确定项：由于vLLM/Transformers在相同输入下greedy原始输出从call0即分叉，无法从现有日志恢复具体哪一token/logit差异；但已通过首调prompt/token/图像/位置哈希60/60、证据值60/60、vLLM服务端prompt_tokens 100%一致、首调B/C/A输出均不相同等证据，将原因限定为**推理后端/连续批处理数值路径差异（含可能的批量形状/注意力kernel/前缀缓存块填充差异）导致的首次输出变化**，以及随后模型对相同证据的规则应用/判断差异；没有证据支持输入协议、专家缓存或图像预处理错误。B/C之间也60/60原始输出不同且局部标签差23/60、顺序差11/60，进一步支持并发非确定性/数值差异而非单一缓存bug。

### 10.5 性能/资源复核与七问总结

- 性能：A总墙钟4497.971s（模型加载合计16.387s，稳态4481.584s），48.02图/h、摊销74.97s/图；B服务1201.121s+冷启动40.089s=总1241.291s，174.01图/h（按总）/179.83（按服务）、摊销20.69/20.02s，相对A总墙钟**3.624×**、按A稳态/B服务**3.731×**；C服务1073.128s+冷启动41.080s=总1114.297s，193.84图/h（总）/201.28（服务）、摊销18.57/17.89s，相对A总墙钟**4.037×**、按A稳态/C服务**4.176×**。B/C图/h是12图§14.160的174/194 vs12图143/132（C在60图更受益于长上下文缓存/批处理）；A 12图摊销76.36s/图与60图74.97一致。
- 区分后端加速与生成长度/路径：总输出token A123,912 → B134,509（+8.6%）→C145,625（+17.5%）；调用数120→125/123；轮次284→290/289；synthesis token/耗时也增加。按服务墙钟输出吞吐 A27.55、B111.99（4.06×）、C135.70（4.93×）tok/s——后端产出速度提升大于总墙钟加速（3.62×/4.04×），说明多出的输出token、额外调用/轮次与更慢synthesis部分抵消了纯后端收益。输入token A5,075,222→B5,227,009(+3.0%)→C5,317,466(+4.8%)；client TTFT均值 A1.258s/B1.001s/C1.121s；服务prefill速度 B21,888/C21,203 tok/s vs A约11,562（客户端近似）；服务端decode速度 B33.85/C28.05 vs A客户端31.78 tok/s（并发下总墙钟产出更高）。
- Prefix Cache：B命中75.50%（3,946,400/5,227,009 tokens；非首调73.66%，首调跨会话系统提示复用561,680 tokens，首调复用率88.92%）；C命中76.20%（4,051,888/5,317,466；非首调74.48%，首调复用561,680/631,667=88.92%），服务端hit/queries与逐请求cached tokens完全一致；mm cache hits/queries B741/997、C722/976；抢占均0；服务端queue均值B0.0338s/C0.0529s；KV峰值B52.7%均值27.79%、C75.7%均值37.35%；并发峰B4均值3.36、C6均值4.91；等待峰均1；GPU util均值A93.25/B91.07/C89.57，峰值显存A28.46GB/B40.00GB/C39.88GB。
- 会话延迟（A每批首样本扣模型加载，B/C含服务排队/批调度）：均值 A74.35s、B75.66s、C96.98s；P50 A71.83/B71.70/C87.85；P95 A115.18/B135.24/C177.46；最大 A174.21/B183.55/C218.73；B均值与A接近但P95更高，C整体延迟更高；长尾B为3aac 183.6s、C为columbia sub15 edited 218.7s（均含3/2调用、6轮/重试等待等）。
- 200/1000图线性估算（未实测）：按总墙钟摊销 A74.97s/图 →200图4.16h、1000图20.82h；B20.69s →1.15h/5.75h（服务口径1.11h/5.56h）；C18.57s →1.03h/5.16h（服务口径0.99h/4.97h）。实际受长尾、在线专家、KV/队列影响；本轮未做真实在线专家60图。
- 七问明确结论：
  1. **能保持加速收益**：60图上B总墙钟3.62×/C4.04×（服务口径3.73×/4.18×），图/h48→174/194；但并非纯后端加速，输出token/calls/turns/synthesis也增加，已按输出吞吐与路径差异拆解。
  2. **是否退化**：**是**。B总体-1（51 vs52）、局部-4（34 vs38）、编辑检出11→9、bbox .461→.363；C总体-4（48）、局部-2（36）、编辑检出11→9、未编辑FP2→3、总体弃权4→9、bbox .461→.392；两vLLM组局部F1由.710降至.643/.600，且C有C2批次明显波动。
  3. **并发6 12图局部优势是否在60图复现**：**未稳健复现/不成立为质量优势**。C局部正确36仅比B34多2张，但编辑检出仍9/18（同B，低于A11）、未编辑FP3/42（差于B1/42、A2/42）、局部F1 .600低于B .643、整体正确48低于B51/A52；优势仅体现在未编辑弃权12< B16，但同时伴随更多FP/overall弃权与C2截断波动，不能视为有效局部优势复现。
  4. **局部检出/误报/弃权更优配置**：**A最好**（编辑检出11/18、局部F1 .710、综合最低总弃权4/60但未编辑FP2/42）；B在vLLM中FP控制最好（1/42）、局部Precision .900，但检出9/18、编辑弃权7/18、F1 .643；C检出同样9/18、FP3/42、Precision .750、F1 .600、总体弃权9/60最差。若只比较两个vLLM组，B优于C的误报/精度/总体稳定，C仅在未编辑弃权率和理论吞吐上略高，但以准确率/定位优先时不应选C。
  5. **专家调用与synthesis质量**：**受影响**。PIM调用3→8/7、三专家样本3→8/7、轮次284→290/289、格式重试6→9/13、截断5→8/12；B/C各出现synthesis invalid-verdict跳过1例（A也1例但为基线），synthesis耗时/长度增加；evidence_check失败B2/C3（A0 failed+2 corrected），B存在虚构PIM结果/字段误归，C存在阈值错误/字段误归，另有C把水印强响应当局部编辑且检查器未catch；报告与自身冻结标签大体一致且冻结/证据链60/60，但规则应用与引用规范质量下降。
  6. **正式深判批量评测后端推荐**：按“总体/局部判断、定位、稳定性优先于速度”，**推荐保留A（Transformers原始串行）作为正式深判评测后端**；B/C虽带来3.62×/4.04×吞吐与明显TTFT/prefill/显存收益，但准确率、局部F1/检出、bbox IoU、evidence_check及稳定性均不能保持A水平，不能作为正式默认/权威评测后端。若仅需非权威批量初筛且必须使用vLLM，**B并发4相对优于C并发6**（总体正确/BA/局部Precision/FP/总体弃权/evidence_check失败更少；速度3.62×仍显著），但需强制人工复核与异常标记；C并发6 3 FP/9总体弃权/C2波动/更低F1，不建议优先采用。
  7. **合并main条件**：**不具备**。本轮未合并main，也不建议将vLLM切换为正式深判默认；需先解决/约束后端数值非确定性与规则应用漂移、修复报告evidence_check缺陷并对60图（含重复运行）保持与A相当的质量后，才具备讨论合并的条件；当前分支仅保留§14.161测评与实验代码/数据，正式默认仍为A串行+快判c6配置。

