# §14.157 48GB GPU 批量推理优化与12图并发对照报告

- 分支 `codex/inference-acceleration`（在 §14.156 基础上继续，未合 main）；沿用共享权重、多会话独立状态、动态批量、未填充 SDPA、线程安全专家代理；不改正式 main 鉴伪策略、提示词、专家配置/阈值、图像/证据内容、BF16/greedy/non-thinking、fast1024/deep2048/synthesis1024、FIRST LOOK/LAST CHECK/candidate_exclusion、调查/裁决/独立 synthesis 逻辑；未量化、未训练、未开展60/200/1000图正式评测、未合 main。

- 48GB 环境：`NVIDIA GeForce RTX 4090, 49140 MiB, 48507 MiB, 4 MiB, 8.9`；GPU 属性 `NVIDIA GeForce RTX 4090` 显存 48510.1 MiB，SM 128，L2 75497472；CUDA 12.4，PyTorch 2.5.1+cu124，Transformers 5.14.0，Python 3.12.3，cuDNN 90100；flash_attn=None，vllm=None；cgroup limit=77309411328。
- §14.156 32GB 环境对照：`NVIDIA vGPU-32GB, 32760 MiB, 32356 MiB, 4 MiB, 8.9`；GPU 属性 `NVIDIA vGPU-32GB` 显存 32358.1 MiB，SM 80，L2 67108864；CUDA 12.4，PyTorch 2.5.1+cu124，Transformers 5.14.0。
- 模型固定 Qwen3-VL-8B-Instruct `0c351dd0`，BF16、greedy、non-thinking；12 张代表样本与 §14.156 完全一致（`samples_12.json` 复制），专家缓存口径相同（TruFor/PIM 既有 baseline60 cache + §14.156 真实 PROBE 落盘缓存；真实在线另用空 cache + `--real-experts`）。

## 1. 48GB 原版串行基线与 32GB 对比

| 模式 | 48GB墙钟s | 加载s | 单图均值s | P50s | P95s | 图/h | 输入token | 输出token | decode tok/s | TTFT均值s | vision s | processor s | 峰值显存GB | GPU util% | 重试 | 截断 | 失败 | 48相对32墙钟x | 48相对32 decode x |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fast | 294.0 | 12.20 | 23.27 | 15.63 | 47.54 | 146.96 | 364837 | 8700 | 36.41 | 0.737 | 4.31 | 3.99 | 23.34 | 89.0 | 5 | 1 | 0 | 1.44 | 1.65 |
| deep | 916.3 | 8.83 | 75.30 | 74.22 | 105.06 | 47.15 | 1091515 | 24520 | 31.43 | 1.340 | 15.43 | 12.01 | 27.58 | 93.5 | 1 | 0 | 0 | 1.83 | 1.50 |

- 48GB fast 基线：12/12、0 failures，墙钟 294.0s，单图均值 23.27s、P50 15.63s、P95 47.54s，147.0 图/h；输入 364837 / 输出 8700 tokens；GPU decode 36.41 tok/s，TTFT 0.737s，vision 4.31s，processor 3.99s；峰值调用显存 23.34GB，GPU util 89.0%；重复前缀占比 0.6382。
- 48GB deep 基线：12/12、0 failures，墙钟 916.3s，单图均值 75.30s、P50 74.22s、P95 105.06s，47.1 图/h；输入 1091515 / 输出 24520 tokens；GPU decode 31.43 tok/s，TTFT 1.340s，vision 15.43s，processor 12.01s，synthesis 93.0s；峰值 27.58GB，GPU util 93.5%，synthesis 12/12；重复前缀占比 0.9133。

### 1.1 48GB 与 32GB 原版基线差异（GPU 变化本身带来的收益与行为漂移）

| 模式 | 48/32墙钟x | 48/32 decode x | raw一致/12 | raw文本差异/12 | 总体标签变化 | 局部标签变化 | bbox变化 | 专家顺序变化 | 专家次数变化 | 轮次变化 |
|---|---|---|---|---|---|---|---|---|---|---|
| fast | 1.444 | 1.645 | 0 | 12 | 2 | 0 | 0 | 1 | 1 | 3 |
| deep | 1.834 | 1.503 | 0 | 12 | 1 | 6 | 2 | 7 | 7 | 7 |

- 说明：48GB RTX 4090 相比32GB vGPU 的 GPU 变化本身同时带来速度提升与贪心输出漂移（同一冻结权重/预算/提示，不同CUDA/GPU核数值路径）；因此本轮所有加速/行为对照统一以**同一48GB上重跑的串行基线**为基准，§14.156 的32GB结果仅作跨GPU参考。

### 1.2 阶段耗时与重复前缀/图像规模（48GB基线）

| 模式 | generate合计s | TTFT合计s | decode窗口s | vision s | processor s | message build s | 专家计时s | 控制器/证据残差s | synthesis s | 调用数 | mean输入tok | max输入tok | mean输出tok | mean附图 | 最大附图 | mean系统提示tok | 重复前缀占比 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fast | 269.2 | 30.2 | 239.0 | 4.31 | 3.99 | 0.000 | 0.220 | 17.7 | 0.0 | 41 | 8898.5 | 20131 | 212.2 | 1.54 | 6 | 6053.0 | 0.6382 |
| deep | 876.7 | 96.5 | 780.2 | 15.43 | 12.01 | 0.000 | 0.442 | 21.1 | 93.0 | 72 | 15159.9 | 35131 | 340.6 | 2.79 | 7 | 9526.0 | 0.9133 |

- 重复前缀/系统提示/图像评估：见上表重复前缀占比/mean输入/EOS；
  - fast：加权重复前缀占比 0.6382，线性估算重复前缀 prefill 节省上限 19.3s（=TTFT合计×重复占比，含vision，仅为线性粗估）；单会话最长 prompt KV 估算 2.97GB，共享系统提示前缀 KV 估算 0.89GB；system prompt token 均值 6053.0。
  - deep：加权重复前缀占比 0.9133，线性估算重复前缀 prefill 节省上限 88.1s（=TTFT合计×重复占比，含vision，仅为线性粗估）；单会话最长 prompt KV 估算 5.18GB，共享系统提示前缀 KV 估算 1.41GB；system prompt token 均值 9526.0。
- 本轮实现/验证了跨轮重复图像的处理器预处理缓存（`--preprocess-cache`，bit-exact 验证见 `analysis/preprocess_cache_verification.json`），不改文本 token 化与生成；历史前缀/系统提示 KV Cache 复用在 Transformers DynamicCache 下需处理 Qwen3-VL MRoPE、左padding、多图证据变化与每会话 KV 显存（单会话最长prompt KV可达数 GB），本轮评估为后续高价值方向（vLLM paged/prefix cache），未冒险实现。视觉编码总耗时在48基线中占比很小（见上表/阶段占比），视觉特征缓存收益有限且涉及 deepstack/M-RoPE，报告为评估项。

## 2. 动态批量调度与执行优化实现

- `mllm/inference_runtime.py` 新增 `memory_profile=auto|legacy32|dynamic48`（auto：GPU显存≥40GiB选dynamic48，否则legacy32保持§14.156稳定配置不变）；新增 `length_similarity_ratio`（默认2.0）、`expert_reserve_gb`、`preprocess_cache`；`SharedBackend`/`Coordinator`/`_select_batch_ex`/`_batch_fits`/`_execute_batch`/`_memory_budget`/`_estimate_batch_memory` 完成动态显存模型与行为日志。
- **显存估算模型**：批次增量显存 = 含padding的KV Cache（`B*(max_len+max_new_tokens)*kv_bytes_per_token`，显式分离 pad KV）+ prefill激活（`B*max_len*0.14MB`）+ vision编码估计（基础+像素字节×系数+图像数）+ decode步激活（基础+B×每行）+ 固定开销；对照当前可用显存（free+reserved-allocated）扣除安全余量（max(2GiB, 4%总显存)，真实专家另加 `--expert-reserve-gb`）与1.05安全系数；长上下文不再被固定 `max_input>20000` 硬拒绝，只有实际显存不足才缩批/拆单。32GB auto仍走原legacy32公式与20000限制。
- **合批相似性**：48GB 下按相同 `max_new_tokens` 分组后，按输入长度排序并按 `max/min <= length_similarity_ratio` 聚簇；优先选择可容纳的最大相似簇，减少长短请求 padding 与互相等待；记录每个请求被延迟的原因（`memory_limit`/`length_spread`/`max_batch`/`single_fallback_no_batch_fit`/`legacy_deep_ctx_guard_gt20000` 等）。
- **每批日志**：`perf_selection_14157/1`（批次选择、候选尝试、拒绝原因、估算/预算）与 `perf_batch_14156/1` 扩展字段（actual batch size、各请求输入长度、min/max/sum、padding tokens/比例、allocated_before、incremental_peak、估算增量、误差、fit_detail、selection_reason、deferred、queue_wait、generate/TTFT/generated tokens）写入 `perf_calls.jsonl`，并在 `analysis/batch_details.json` 汇总；逐调用 `perf_call_14156/1` 增加 prompt/input_ids/pixel_values/image_grid/mm_token 哈希与图像指纹，用于输入一致性验证。
- **执行层优化**：活跃会话感知的 batch 等待（尾部仅剩少量会话时不再等待完整 batch window，减少无效排队）；图像 PIL 缓存 + 同图处理器 `_process_images` 单图结果缓存（按 path+mtime+size，按图像顺序拼接 singleton 像素/网格与替换符）；共享权重/processor；`--release-mode none` 避免每样本 gc/empty_cache，OOM 异常无 traceback 回退保留；专家代理增加 `wait_s`（等锁）与 `total_wall_s` 观测，真实专家模型在会话间共享同一实例/权重（常驻复用）。
- 明确边界：缓存只复用模型/processor前端图像处理/已加载专家权重，不复用其他会话的裁决、生成文本、调查动作或对话状态。

## 3. 批量调度、显存估算与拒绝原因实测

| run | profile | 图/h | avg batch | batch分布 | mean pad tok | pad比例 | 选择决策 | 延迟合批原因 | 尝试失败原因 | 估算GB | 实测增量GB | 均值误差GB | 平均绝对误差GB | 最大绝对误差GB | 缩批次数 | 单请求回退 | 错误 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| optimized_deep_c2 | dynamic48 | 43.9 | 1.62 | {"2": 29, "1": 18} | 1140 | 0.033 | 47 | {"length_spread": 2} | {} | 9.76 | 7.31 | -2.446 | 2.446 | 3.61 | 2 | 0 | 0 |
| optimized_deep_c4 | dynamic48 | 52.2 | 1.94 | {"3": 9, "2": 10, "1": 15, "4": 2} | 4503 | 0.088 | 36 | {"length_spread": 9} | {} | 12.31 | 9.65 | -2.655 | 2.655 | 4.39 | 9 | 0 | 0 |
| optimized_deep_c4_real_experts | dynamic48 | 41.2 | 1.87 | {"3": 7, "1": 20, "4": 4, "2": 8} | 2606 | 0.051 | 39 | {"memory_limit": 7, "length_spread": 6} | {"memory_limit": 10} | 12.51 | 9.66 | -2.853 | 2.853 | 5.37 | 11 | 0 | 0 |
| optimized_deep_c6 | dynamic48 | 38.0 | 2.44 | {"4": 5, "5": 3, "3": 6, "1": 11, "2": 7} | 2539 | 0.043 | 32 | {"memory_limit": 6, "length_spread": 4} | {"memory_limit": 7} | 15.37 | 12.16 | -3.211 | 3.211 | 4.61 | 8 | 0 | 0 |
| optimized_fast_c2 | dynamic48 | 220.8 | 1.56 | {"2": 13, "1": 10} | 609 | 0.032 | 23 | {"length_spread": 2} | {} | 5.73 | 3.93 | -1.794 | 1.794 | 2.56 | 2 | 0 | 0 |
| optimized_fast_c4 | dynamic48 | 244.6 | 2.77 | {"4": 4, "3": 5, "1": 3, "2": 1} | 3763 | 0.100 | 13 | {"length_spread": 2} | {} | 10.20 | 7.69 | -2.513 | 2.513 | 3.23 | 2 | 0 | 0 |
| optimized_fast_c6 | dynamic48 | 257.6 | 3.00 | {"5": 3, "4": 1, "6": 1, "3": 2, "1": 5} | 5482 | 0.113 | 12 | {"length_spread": 2} | {} | 11.59 | 8.87 | -2.711 | 2.711 | 4.59 | 2 | 0 | 0 |
| optimized_fast_c6_real_experts | dynamic48 | 198.5 | 3.30 | {"5": 2, "1": 2, "4": 2, "6": 1, "3": 1, "2": 2} | 4548 | 0.093 | 10 | {} | {} | 12.29 | 9.44 | -2.849 | 2.849 | 4.30 | 0 | 0 | 0 |
| optimized_fast_c8 | dynamic48 | 257.2 | 3.46 | {"6": 1, "7": 2, "5": 1, "4": 2, "1": 5} | 6191 | 0.102 | 11 | {"length_spread": 2} | {} | 13.15 | 10.18 | -2.971 | 2.971 | 5.10 | 2 | 0 | 0 |

- 估算误差定义：`实测增量 = 该 batch generate 期间 max_memory_allocated - batch开始前 allocated`；`误差 = 实测增量 - 平面估算增量`；正误差表示低估，负误差表示高估。每批明细（含真实 batch size、每请求 input_tokens、padding、selection_reason、deferred/reject reason、estimate/measured/error、fit_detail 分量）见 `analysis/batch_details.json`。

## 4. 12图并发实验结果（48GB，缓存命中口径 + 真实在线对照）

| run | mode | 并发 | 真实专家 | 墙钟s | 相对48基线加速x | decode加速x | 输出token/基线 | 墙钟/图s | 单图会话均值s | P50s | P95s | 图/h | GPU decode tok/s | GPU util% | 峰值调用显存GB | 输出token | 模型调用 | 专家调用 | 模型轮次 | 重试 | 截断 | OOM | 失败 | raw一致/12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| optimized_deep_c2 | deep | 2 | False | 984.5 | 0.93 | 1.14 | 1.219 | 82.04 | 162.67 | 161.14 | 250.72 | 43.88 | 35.90 | 94.1 | 32.63 | 29890 | 76 | 25 | 62 | 2 | 1 | 0 | 0 | 0 |
| optimized_deep_c4 | deep | 4 | False | 828.3 | 1.11 | 1.12 | 0.996 | 69.03 | 249.85 | 239.21 | 408.44 | 52.15 | 35.24 | 95.3 | 39.22 | 24417 | 70 | 25 | 57 | 1 | 0 | 0 | 0 | 0 |
| optimized_deep_c4_real_experts | deep | 4 | True | 1048.8 | 0.87 | 1.06 | 1.161 | 87.40 | 346.76 | 321.77 | 521.58 | 41.19 | 33.39 | 92.8 | 38.77 | 28464 | 73 | 25 | 60 | 1 | 1 | 0 | 0 | 0 |
| optimized_deep_c6 | deep | 6 | False | 1136.8 | 0.81 | 1.12 | 1.401 | 94.73 | 498.94 | 493.53 | 662.29 | 38.00 | 35.11 | 96.4 | 41.32 | 34344 | 78 | 27 | 63 | 3 | 3 | 0 | 0 | 0 |
| optimized_fast_c2 | fast | 2 | False | 195.6 | 1.50 | 1.19 | 0.752 | 16.30 | 29.39 | 24.31 | 55.19 | 220.80 | 43.31 | 90.3 | 24.23 | 6546 | 36 | 16 | 33 | 3 | 0 | 0 | 0 | 1 |
| optimized_fast_c4 | fast | 4 | False | 176.6 | 1.66 | 1.39 | 0.746 | 14.72 | 51.59 | 40.47 | 102.28 | 244.56 | 50.53 | 89.8 | 29.96 | 6492 | 36 | 16 | 31 | 5 | 0 | 0 | 0 | 0 |
| optimized_fast_c6 | fast | 6 | False | 167.7 | 1.75 | 1.58 | 0.783 | 13.98 | 66.29 | 56.93 | 112.72 | 257.56 | 57.70 | 90.8 | 36.77 | 6814 | 36 | 17 | 34 | 2 | 0 | 0 | 0 | 1 |
| optimized_fast_c6_real_experts | fast | 6 | True | 217.6 | 1.35 | 1.27 | 0.819 | 18.14 | 92.97 | 78.55 | 172.37 | 198.51 | 46.31 | 85.8 | 37.29 | 7123 | 33 | 14 | 31 | 2 | 1 | 0 | 0 | 0 |
| optimized_fast_c8 | fast | 8 | False | 167.9 | 1.75 | 1.63 | 0.800 | 13.99 | 80.82 | 71.30 | 141.33 | 257.24 | 59.36 | 92.1 | 39.88 | 6962 | 38 | 17 | 34 | 4 | 0 | 0 | 0 | 0 |

- 单图会话均值/P50/P95 含并发排队/批次等待；墙钟/图 与 图/h 才是多图吞吐口径；`相对48基线加速` 为该 run 墙钟相对同模式48GB串行基线；`decode加速x` 为批次内总生成token/decode窗口相对基线，用于区分真正推理吞吐提升与行为差异导致的少生成token/少调用（配合“输出token/基线”列）。

- 并发探索停止说明：fast c6 与 c8 墙钟 167.7s vs 167.9s（吞吐 257.6 vs 257.2 图/h），c8 未继续提升且峰值调用显存 36.77→39.88GB；deep c6 墙钟 1136.8s 明显慢于 c4 828.3s，生成token 34344 vs 24417，峰值显存 41.32GB、尝试/延迟拒绝含 memory_limit；按“更高并发无明显收益或显存余量不足可结束探索”未继续 deep c8（部分记录归档 stopped_runs/deep_c8_stopped）。

### 4.1 32GB 与 48GB 完整性能对照表

| run | mode | 并发 | runtime | 墙钟s | 图/h | 单图均值s | GPU decode tok/s | 峰值显存GB | GPU util% | avg batch | 相对32GB串行x | 相对48GB串行x |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 32GB baseline_fast | fast | 1 | baseline | 424.6 | 101.75 | 34.55 | 22.13 | 23.71 | 79.1 | 1.00 | 1.00 | 1.00 |
| 32GB baseline_deep | deep | 1 | baseline | 1680.7 | 25.70 | 139.12 | 20.91 | 27.51 | 90.4 | 1.00 | 1.00 | 1.00 |
| 32GB opt_deep_c1 | deep | 1 | shared_batch | 1678.9 | 25.73 | 139.28 | 20.84 | 27.51 | 90.4 | 1.00 | 1.00 | 1.00 |
| 32GB opt_deep_c2 | deep | 2 | shared_batch | 1341.2 | 32.21 | 215.39 | 23.59 | 33.02 | 92.4 | 1.51 | 1.25 | 1.00 |
| 32GB opt_deep_c4 | deep | 4 | shared_batch | 1422.3 | 30.37 | 425.27 | 22.88 | 27.51 | 92.7 | 1.19 | 1.18 | 1.00 |
| 32GB opt_fast_c1 | fast | 1 | shared_batch | 415.1 | 104.07 | 33.97 | 22.54 | 23.71 | 80.6 | 1.00 | 1.02 | 1.00 |
| 32GB opt_fast_c2 | fast | 2 | shared_batch | 295.1 | 146.38 | 44.98 | 29.05 | 29.29 | 82.2 | 1.70 | 1.44 | 1.00 |
| 32GB opt_fast_c4 | fast | 4 | shared_batch | 253.1 | 170.67 | 75.14 | 35.97 | 28.81 | 89.7 | 2.50 | 1.68 | 1.00 |
| 32GB opt_fast_c4_real_experts | fast | 4 | shared_batch | 307.5 | 140.48 | 90.33 | 31.78 | 28.81 | 80.3 | 2.06 | 1.38 | 1.00 |
| 48GB optimized_deep_c2 | deep | 2 | shared_batch | 984.5 | 43.88 | 162.67 | 35.90 | 32.63 | 94.1 | 1.62 | 1.71 | 0.93 |
| 48GB optimized_deep_c4 | deep | 4 | shared_batch | 828.3 | 52.15 | 249.85 | 35.24 | 39.22 | 95.3 | 1.94 | 2.03 | 1.11 |
| 48GB optimized_deep_c4_real_experts | deep | 4 | shared_batch | 1048.8 | 41.19 | 346.76 | 33.39 | 38.77 | 92.8 | 1.87 | 1.60 | 0.87 |
| 48GB optimized_deep_c6 | deep | 6 | shared_batch | 1136.8 | 38.00 | 498.94 | 35.11 | 41.32 | 96.4 | 2.44 | 1.48 | 0.81 |
| 48GB optimized_fast_c2 | fast | 2 | shared_batch | 195.6 | 220.80 | 29.39 | 43.31 | 24.23 | 90.3 | 1.56 | 2.17 | 1.50 |
| 48GB optimized_fast_c4 | fast | 4 | shared_batch | 176.6 | 244.56 | 51.59 | 50.53 | 29.96 | 89.8 | 2.77 | 2.40 | 1.66 |
| 48GB optimized_fast_c6 | fast | 6 | shared_batch | 167.7 | 257.56 | 66.29 | 57.70 | 36.77 | 90.8 | 3.00 | 2.53 | 1.75 |
| 48GB optimized_fast_c6_real_experts | fast | 6 | shared_batch | 217.6 | 198.51 | 92.97 | 46.31 | 37.29 | 85.8 | 3.30 | 1.95 | 1.35 |
| 48GB optimized_fast_c8 | fast | 8 | shared_batch | 167.9 | 257.24 | 80.82 | 59.36 | 39.88 | 92.1 | 3.46 | 2.53 | 1.75 |
| 48GB 48baseline_fast | fast | 1 | baseline | 294.0 | 146.96 | 23.27 | 36.41 | 23.34 | 89.0 | 1.00 | 1.44 | 1.00 |
| 48GB 48baseline_deep | deep | 1 | baseline | 916.3 | 47.15 | 75.30 | 31.43 | 27.58 | 93.5 | 1.00 | 1.83 | 1.00 |

- 说明：32GB 行的“相对32GB串行x”列仅为占位（旧报告加速见 §14.156 report）；48GB 行分别给出相对32GB串行基线与相对48GB串行基线的墙钟加速；48GB GPU 变化本身使串行基线加速约 1.4x（见 §1.1），后续并发/调度加速相对48GB基线单独统计。

**相对 32GB 优化配置的提升（同模式、缓存口径、非真实在线）**

| mode | 32GB最佳opt | 32GB墙钟s | 32GB图/h | 32GB相对32基线x | 32GB峰值GB | 48GB最佳opt | 48GB墙钟s | 48GB图/h | 48GB相对48基线x | 48GB峰值GB | 48/32优化墙钟x | 48/32优化吞吐x |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fast | opt_fast_c4 | 253.1 | 170.7 | 1.68 | 28.81 | optimized_fast_c6 | 167.7 | 257.6 | 1.75 | 36.77 | 1.51 | 1.51 |
| deep | opt_deep_c2 | 1341.2 | 32.2 | 1.25 | 33.02 | optimized_deep_c4 | 828.3 | 52.2 | 1.11 | 39.22 | 1.62 | 1.62 |

### 4.2 分阶段耗时（48GB 优化运行）

| run | mode | generate合计s | TTFT合计s | decode窗口s | vision s | processor s | message build s | 专家执行s | 专家等锁s | 控制器/证据残差s | synthesis s | 排队等待合计s | prefill约 tok/s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| optimized_deep_c2 | deep | 948.3 | 115.8 | 832.5 | 16.49 | 16.50 | 1.311 | 0.519 | 0.184 | 16.6 | 204.0 | 278.7 | 10182 |
| optimized_deep_c4 | deep | 806.6 | 113.7 | 692.9 | 15.17 | 18.09 | 1.471 | 0.708 | 0.167 | 16.0 | 438.2 | 1081.0 | 9377 |
| optimized_deep_c4_real_experts | deep | 986.8 | 134.3 | 852.5 | 22.13 | 21.83 | 1.277 | 128.443 | 123.979 | 106.4 | 651.5 | 1785.0 | 9161 |
| optimized_deep_c6 | deep | 1114.3 | 136.2 | 978.1 | 19.48 | 26.53 | 1.768 | 0.815 | 0.200 | 19.4 | 817.3 | 2368.8 | 9452 |
| optimized_fast_c2 | fast | 180.1 | 29.0 | 151.2 | 4.29 | 4.45 | 0.732 | 0.233 | 0.000 | 5.2 | 0.0 | 42.1 | 10980 |
| optimized_fast_c4 | fast | 162.9 | 34.4 | 128.5 | 4.31 | 6.33 | 0.900 | 0.291 | 0.000 | 5.4 | 0.0 | 114.1 | 9193 |
| optimized_fast_c6 | fast | 154.4 | 36.3 | 118.1 | 4.23 | 7.95 | 0.976 | 0.398 | 0.149 | 7.7 | 0.0 | 196.3 | 8926 |
| optimized_fast_c6_real_experts | fast | 187.1 | 33.2 | 153.8 | 4.73 | 11.76 | 1.242 | 53.608 | 112.676 | 22.9 | 0.0 | 108.0 | 8901 |
| optimized_fast_c8 | fast | 155.8 | 38.6 | 117.3 | 4.53 | 10.45 | 1.177 | 0.363 | 0.000 | 6.3 | 0.0 | 226.4 | 8841 |

### 4.3 真实专家在线对照（PROBE/TruFor/PIM 与 MLLM 并发）

| run | mode | 并发 | 墙钟s | 相对48基线x | 图/h | 峰值调用显存GB | GPU mem max MB | GPU util% | 专家执行s | 专家等锁s | 专家总wall s | 分工具 | 失败 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| optimized_deep_c4_real_experts | deep | 4 | 1048.8 | 0.87 | 41.2 | 38.77 | 39771 | 92.8 | 128.44 | 123.98 | 252.42 | {"probe": {"n": 10, "elapsed_sum_s": 24.5014, "wait_sum_s": 58.8612, "wait_max_s": 21.9134, "cached_n": 0}, "trufor": {"n": 12, "elapsed_sum_s": 100.5286, "wait_sum_s": 65.1182, "wait_max_s": 15.1867, "cached_n": 0}, "pim": {"n": 3, "elapsed_sum_s": 3.4131, "wait_sum_s": 0.0, "wait_max_s": 0.0, "cached_n": 0}} | 0 |
| optimized_fast_c6_real_experts | fast | 6 | 217.6 | 1.35 | 198.5 | 37.29 | 37627 | 85.8 | 53.61 | 112.68 | 166.28 | {"probe": {"n": 11, "elapsed_sum_s": 24.5686, "wait_sum_s": 103.3724, "wait_max_s": 21.9969, "cached_n": 0}, "trufor": {"n": 2, "elapsed_sum_s": 20.1582, "wait_sum_s": 9.3038, "wait_max_s": 9.3038, "cached_n": 0}, "pim": {"n": 1, "elapsed_sum_s": 8.8808, "wait_sum_s": 0.0, "wait_max_s": 0.0, "cached_n": 0}} | 0 |

- 真实在线模式使用 `--real-experts` + 新空 `--cache-dir`（无PROBE/TruFor/PIM缓存命中），专家模型在会话间共享常驻/复用；`专家执行s` 为 Tool 实际执行计时，`专家等锁s` 为同工具共享锁等待，`专家总wall = 等锁+执行`。

**48GB 独立 fresh 专家测量（串行、12图，未与MLLM并发；用于成本估算与参考，不等同于在线并发时延）**

| expert | n | 合计s | 均值s | 去首调均值s | 中位s | 最大s |
|---|---|---|---|---|---|---|
| probe | 12 | 26.91 | 2.242 | 0.195 | 0.195 | 24.763 |
| trufor_real | 12 | 69.45 | 5.788 | 5.827 | 5.629 | 8.002 |
| pim_real | 12 | 5.03 | 0.419 | 0.198 | 0.172 | 2.859 |

- 模型加载：PROBE 首调含加载 26.91s，PIM 加载 2.12s；独立测量峰值显存 PROBE 2.68GB、TruFor 0.009GB、PIM 1.13GB；PIM 缓存查询均值 0.0114s，TruFor 缓存查询均值 0.0336s。

## 5. 行为对照与准确率/定位指标

### 5.1 行为差异分类统计（相对48GB同模式串行基线；类别分开不混称标签变化）

| run | 任意行为字段变化 | 总体标签变化 | 局部标签变化 | bbox变化 | 专家顺序变化 | 专家次数变化 | 轮次变化 | 首工具变化 | synthesis状态变化 | raw完全一致/12 | raw文本差异/12 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| optimized_deep_c2 | 5 | 0 | 2 | 1 | 1 | 0 | 4 | 0 | 0 | 0 | 12 |
| optimized_deep_c4 | 7 | 1 | 3 | 2 | 3 | 2 | 7 | 1 | 0 | 0 | 12 |
| optimized_deep_c4_real_experts | 9 | 1 | 5 | 3 | 4 | 4 | 8 | 1 | 0 | 0 | 12 |
| optimized_deep_c6 | 10 | 1 | 5 | 3 | 5 | 4 | 8 | 2 | 0 | 0 | 12 |
| optimized_fast_c2 | 5 | 1 | N/A | N/A | 3 | 2 | 4 | 1 | 0 | 1 | 11 |
| optimized_fast_c4 | 4 | 0 | N/A | N/A | 2 | 1 | 3 | 1 | 0 | 0 | 12 |
| optimized_fast_c6 | 3 | 0 | N/A | N/A | 1 | 1 | 3 | 0 | 0 | 1 | 11 |
| optimized_fast_c6_real_experts | 5 | 1 | N/A | N/A | 4 | 3 | 4 | 1 | 0 | 0 | 12 |
| optimized_fast_c8 | 4 | 0 | N/A | N/A | 2 | 1 | 3 | 1 | 0 | 0 | 12 |

### 5.2 改判样本分类（正确↔错误 / 弃权变化）与首次生成文本分歧

- `optimized_deep_c2`（deep，相对48基线）：行为字段变化 5 个；raw 完全一致 0/12。
  - 总体改判：无
  - 局部改判：[{"sample_id": "mnw__Real__DIV2K_valid_HR__0824__q95", "truth": "Not tampered", "base": "Uncertain", "opt": "Not tampered", "change_class": "abstain_to_correct"}, {"sample_id": "eb_gen_026_bird__edited", "truth": "Tampered", "base": "Tampered", "opt": "Uncertain", "change_class": "correct_to_abstain"}]
  - `genimage__SD15__836_sdv5_00039__q95`：变化类别=['model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=179（base/opt tokens=176/189）。
  - `mnw__Real__DIV2K_valid_HR__0824__q95`：变化类别=['local_label', 'model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=62（base/opt tokens=187/201）。
  - `autosplice__51724__authentic`：变化类别=['expert_order']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=120（base/opt tokens=327/321）。
  - `eb_gen_045_letter_style_outdoor__original`：变化类别=['model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=69（base/opt tokens=277/243）。
  - `eb_gen_026_bird__edited`：变化类别=['local_label', 'bbox', 'model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=102（base/opt tokens=219/249）。
  - 仅raw文本分歧、行为字段未变的样本：[{"sample_id": "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95", "where": "model_call", "call_index": 0, "turn": 1, "char": 159, "base_tokens": 219, "opt_tokens": 228}, {"sample_id": "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95", "where": "model_call", "call_index": 0, "turn": 1, "char": 376, "base_tokens": 237, "opt_tokens": 254}, {"sample_id": "autosplice__44747__edited", "where": "model_call", "call_index": 0, "turn": 1, "char": 133, "base_tokens": 211, "opt_tokens": 188}, {"sample_id": "columbia__canonxt_kodakdcs330_sub_19__authentic", "where": "model_call", "call_index": 0, "turn": 1, "char": 82, "base_tokens": 181, "opt_tokens": 231}, {"sample_id": "columbia__canonxt_kodakdcs330_sub_11__edited", "where": "model_call", "call_index": 3, "turn": 4, "char": 125, "base_tokens": 451, "opt_tokens": 496}, {"sample_id": "eb_gen_026_bird__original", "where": "model_call", "call_index": 0, "turn": 1, "char": 90, "base_tokens": 259, "opt_tokens": 239}, {"sample_id": "eb_gen_016_letter_style_real__edited", "where": "model_call", "call_index": 0, "turn": 1, "char": 133, "base_tokens": 191, "opt_tokens": 220}]
- `optimized_deep_c4`（deep，相对48基线）：行为字段变化 7 个；raw 完全一致 0/12。
  - 总体改判：[{"sample_id": "mnw__Real__DIV2K_valid_HR__0824__q95", "truth": "Real", "base": "Real", "opt": "Fake", "change_class": "correct_to_error"}]
  - 局部改判：[{"sample_id": "genimage__SD15__836_sdv5_00039__q95", "truth": "Not tampered", "base": "Not tampered", "opt": "Uncertain", "change_class": "correct_to_abstain"}, {"sample_id": "mnw__Real__DIV2K_valid_HR__0824__q95", "truth": "Not tampered", "base": "Uncertain", "opt": "Tampered", "change_class": "abstain_to_error"}, {"sample_id": "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95", "truth": "Not tampered", "base": "Not tampered", "opt": "Uncertain", "change_class": "correct_to_abstain"}]
  - `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`：变化类别=['model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=159（base/opt tokens=219/224）。
  - `genimage__SD15__836_sdv5_00039__q95`：变化类别=['local_label', 'model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=88（base/opt tokens=176/176）。
  - `mnw__Real__DIV2K_valid_HR__0824__q95`：变化类别=['overall_label', 'local_label', 'bbox', 'model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=203（base/opt tokens=187/194）。
  - `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95`：变化类别=['local_label', 'model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=376（base/opt tokens=237/241）。
  - `autosplice__51724__authentic`：变化类别=['expert_order', 'model_turns']；首次文本分歧 model_call call#1 turn=2 attempt=0 char=135（base/opt tokens=381/517）。
  - `columbia__canonxt_kodakdcs330_sub_11__edited`：变化类别=['expert_order', 'expert_count', 'model_turns', 'first_tool']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=142（base/opt tokens=214/206）。
  - `eb_gen_026_bird__edited`：变化类别=['bbox', 'expert_order', 'expert_count', 'model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=102（base/opt tokens=219/248）。
  - 仅raw文本分歧、行为字段未变的样本：[{"sample_id": "autosplice__44747__edited", "where": "model_call", "call_index": 0, "turn": 1, "char": 158, "base_tokens": 211, "opt_tokens": 202}, {"sample_id": "columbia__canonxt_kodakdcs330_sub_19__authentic", "where": "model_call", "call_index": 0, "turn": 1, "char": 81, "base_tokens": 181, "opt_tokens": 184}, {"sample_id": "eb_gen_045_letter_style_outdoor__original", "where": "model_call", "call_index": 0, "turn": 1, "char": 69, "base_tokens": 277, "opt_tokens": 186}, {"sample_id": "eb_gen_026_bird__original", "where": "model_call", "call_index": 0, "turn": 1, "char": 269, "base_tokens": 259, "opt_tokens": 243}, {"sample_id": "eb_gen_016_letter_style_real__edited", "where": "model_call", "call_index": 1, "turn": 2, "char": 157, "base_tokens": 415, "opt_tokens": 449}]
- `optimized_deep_c4_real_experts`（deep，相对48基线）：行为字段变化 9 个；raw 完全一致 0/12。
  - 总体改判：[{"sample_id": "mnw__Real__DIV2K_valid_HR__0824__q95", "truth": "Real", "base": "Real", "opt": "Fake", "change_class": "correct_to_error"}]
  - 局部改判：[{"sample_id": "genimage__SD15__836_sdv5_00039__q95", "truth": "Not tampered", "base": "Not tampered", "opt": "Tampered", "change_class": "correct_to_error"}, {"sample_id": "mnw__Real__DIV2K_valid_HR__0824__q95", "truth": "Not tampered", "base": "Uncertain", "opt": "Tampered", "change_class": "abstain_to_error"}, {"sample_id": "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95", "truth": "Not tampered", "base": "Not tampered", "opt": "Uncertain", "change_class": "correct_to_abstain"}, {"sample_id": "eb_gen_026_bird__original", "truth": "Not tampered", "base": "Uncertain", "opt": "Not tampered", "change_class": "abstain_to_correct"}, {"sample_id": "eb_gen_026_bird__edited", "truth": "Tampered", "base": "Tampered", "opt": "Not tampered", "change_class": "correct_to_error"}]
  - `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`：变化类别=['model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=159（base/opt tokens=219/224）。
  - `genimage__SD15__836_sdv5_00039__q95`：变化类别=['local_label', 'bbox', 'model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=88（base/opt tokens=176/176）。
  - `mnw__Real__DIV2K_valid_HR__0824__q95`：变化类别=['overall_label', 'local_label', 'bbox', 'model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=203（base/opt tokens=187/194）。
  - `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95`：变化类别=['local_label', 'expert_order', 'expert_count', 'model_turns']；首次文本分歧 model_call call#1 turn=2 attempt=0 char=25（base/opt tokens=556/487）。
  - `autosplice__51724__authentic`：变化类别=['expert_order', 'expert_count', 'model_turns']；首次文本分歧 model_call call#1 turn=2 attempt=0 char=26（base/opt tokens=381/449）。
  - `columbia__canonxt_kodakdcs330_sub_11__edited`：变化类别=['expert_order', 'expert_count', 'model_turns', 'first_tool']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=142（base/opt tokens=214/187）。
  - `eb_gen_045_letter_style_outdoor__original`：变化类别=['model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=69（base/opt tokens=277/161）。
  - `eb_gen_026_bird__original`：变化类别=['local_label']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=269（base/opt tokens=259/243）。
  - `eb_gen_026_bird__edited`：变化类别=['local_label', 'bbox', 'expert_order', 'expert_count', 'model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=102（base/opt tokens=219/233）。
  - 仅raw文本分歧、行为字段未变的样本：[{"sample_id": "autosplice__44747__edited", "where": "model_call", "call_index": 0, "turn": 1, "char": 336, "base_tokens": 211, "opt_tokens": 202}, {"sample_id": "columbia__canonxt_kodakdcs330_sub_19__authentic", "where": "model_call", "call_index": 0, "turn": 1, "char": 82, "base_tokens": 181, "opt_tokens": 231}, {"sample_id": "eb_gen_016_letter_style_real__edited", "where": "model_call", "call_index": 3, "turn": 4, "char": 12, "base_tokens": 509, "opt_tokens": 497}]
- `optimized_deep_c6`（deep，相对48基线）：行为字段变化 10 个；raw 完全一致 0/12。
  - 总体改判：[{"sample_id": "mnw__Real__DIV2K_valid_HR__0824__q95", "truth": "Real", "base": "Real", "opt": "Fake", "change_class": "correct_to_error"}]
  - 局部改判：[{"sample_id": "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95", "truth": "Not tampered", "base": "Not tampered", "opt": "Uncertain", "change_class": "correct_to_abstain"}, {"sample_id": "genimage__SD15__836_sdv5_00039__q95", "truth": "Not tampered", "base": "Not tampered", "opt": "Tampered", "change_class": "correct_to_error"}, {"sample_id": "mnw__Real__DIV2K_valid_HR__0824__q95", "truth": "Not tampered", "base": "Uncertain", "opt": "Tampered", "change_class": "abstain_to_error"}, {"sample_id": "eb_gen_045_letter_style_outdoor__original", "truth": "Not tampered", "base": "Not tampered", "opt": "Uncertain", "change_class": "correct_to_abstain"}, {"sample_id": "eb_gen_026_bird__original", "truth": "Not tampered", "base": "Uncertain", "opt": "Not tampered", "change_class": "abstain_to_correct"}]
  - `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`：变化类别=['local_label', 'model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=233（base/opt tokens=219/224）。
  - `genimage__SD15__836_sdv5_00039__q95`：变化类别=['local_label', 'bbox', 'expert_order', 'expert_count']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=88（base/opt tokens=176/217）。
  - `mnw__Real__DIV2K_valid_HR__0824__q95`：变化类别=['overall_label', 'local_label', 'bbox', 'model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=62（base/opt tokens=187/201）。
  - `autosplice__51724__authentic`：变化类别=['expert_order', 'first_tool']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=188（base/opt tokens=327/310）。
  - `columbia__canonxt_kodakdcs330_sub_19__authentic`：变化类别=['model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=119（base/opt tokens=181/182）。
  - `columbia__canonxt_kodakdcs330_sub_11__edited`：变化类别=['expert_order', 'expert_count', 'model_turns', 'first_tool']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=142（base/opt tokens=214/207）。
  - `eb_gen_045_letter_style_outdoor__original`：变化类别=['local_label', 'expert_order', 'expert_count', 'model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=69（base/opt tokens=277/161）。
  - `eb_gen_026_bird__original`：变化类别=['local_label', 'model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=269（base/opt tokens=259/243）。
  - `eb_gen_026_bird__edited`：变化类别=['bbox', 'expert_order', 'expert_count', 'model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=102（base/opt tokens=219/233）。
  - `eb_gen_016_letter_style_real__edited`：变化类别=['model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=194（base/opt tokens=191/210）。
  - 仅raw文本分歧、行为字段未变的样本：[{"sample_id": "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95", "where": "model_call", "call_index": 0, "turn": 1, "char": 378, "base_tokens": 237, "opt_tokens": 241}, {"sample_id": "autosplice__44747__edited", "where": "model_call", "call_index": 0, "turn": 1, "char": 133, "base_tokens": 211, "opt_tokens": 179}]
- `optimized_fast_c2`（fast，相对48基线）：行为字段变化 5 个；raw 完全一致 1/12。
  - 总体改判：[{"sample_id": "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95", "truth": "Real", "base": "Uncertain", "opt": "Real", "change_class": "abstain_to_correct"}]
  - 局部改判：无
  - `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`：变化类别=['overall_label', 'expert_order', 'expert_count', 'model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=66（base/opt tokens=182/190）。
  - `genimage__SD15__836_sdv5_00039__q95`：变化类别=['model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=73（base/opt tokens=162/146）。
  - `autosplice__51724__authentic`：变化类别=['expert_order', 'expert_count', 'model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=427（base/opt tokens=277/282）。
  - `columbia__canonxt_kodakdcs330_sub_11__edited`：变化类别=['expert_order', 'first_tool']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=140（base/opt tokens=219/228）。
  - `eb_gen_016_letter_style_real__edited`：变化类别=['model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=71（base/opt tokens=218/171）。
  - 仅raw文本分歧、行为字段未变的样本：[{"sample_id": "mnw__Real__DIV2K_valid_HR__0824__q95", "where": "model_call", "call_index": 0, "turn": 1, "char": 89, "base_tokens": 140, "opt_tokens": 144}, {"sample_id": "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95", "where": "model_call", "call_index": 0, "turn": 1, "char": 56, "base_tokens": 205, "opt_tokens": 228}, {"sample_id": "autosplice__44747__edited", "where": "model_call", "call_index": 1, "turn": 2, "char": 179, "base_tokens": 208, "opt_tokens": 200}, {"sample_id": "columbia__canonxt_kodakdcs330_sub_19__authentic", "where": "model_call", "call_index": 0, "turn": 1, "char": 189, "base_tokens": 168, "opt_tokens": 165}, {"sample_id": "eb_gen_026_bird__original", "where": "model_call", "call_index": 0, "turn": 1, "char": 69, "base_tokens": 203, "opt_tokens": 217}, {"sample_id": "eb_gen_026_bird__edited", "where": "model_call", "call_index": 0, "turn": 1, "char": 95, "base_tokens": 173, "opt_tokens": 179}]
- `optimized_fast_c4`（fast，相对48基线）：行为字段变化 4 个；raw 完全一致 0/12。
  - `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`：变化类别=['expert_order', 'expert_count', 'model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=66（base/opt tokens=182/184）。
  - `genimage__SD15__836_sdv5_00039__q95`：变化类别=['model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=136（base/opt tokens=162/151）。
  - `autosplice__44747__edited`：变化类别=['model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=108（base/opt tokens=152/150）。
  - `columbia__canonxt_kodakdcs330_sub_11__edited`：变化类别=['expert_order', 'first_tool']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=107（base/opt tokens=219/229）。
  - 仅raw文本分歧、行为字段未变的样本：[{"sample_id": "mnw__Real__DIV2K_valid_HR__0824__q95", "where": "model_call", "call_index": 0, "turn": 1, "char": 132, "base_tokens": 140, "opt_tokens": 154}, {"sample_id": "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95", "where": "model_call", "call_index": 0, "turn": 1, "char": 56, "base_tokens": 205, "opt_tokens": 221}, {"sample_id": "autosplice__51724__authentic", "where": "model_call", "call_index": 1, "turn": 2, "char": 166, "base_tokens": 257, "opt_tokens": 260}, {"sample_id": "columbia__canonxt_kodakdcs330_sub_19__authentic", "where": "model_call", "call_index": 0, "turn": 1, "char": 162, "base_tokens": 168, "opt_tokens": 163}, {"sample_id": "eb_gen_045_letter_style_outdoor__original", "where": "model_call", "call_index": 0, "turn": 1, "char": 163, "base_tokens": 171, "opt_tokens": 187}, {"sample_id": "eb_gen_026_bird__original", "where": "model_call", "call_index": 0, "turn": 1, "char": 106, "base_tokens": 203, "opt_tokens": 214}, {"sample_id": "eb_gen_026_bird__edited", "where": "model_call", "call_index": 0, "turn": 1, "char": 95, "base_tokens": 173, "opt_tokens": 190}, {"sample_id": "eb_gen_016_letter_style_real__edited", "where": "model_call", "call_index": 0, "turn": 1, "char": 71, "base_tokens": 218, "opt_tokens": 187}]
- `optimized_fast_c6`（fast，相对48基线）：行为字段变化 3 个；raw 完全一致 1/12。
  - `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`：变化类别=['model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=66（base/opt tokens=182/185）。
  - `autosplice__51724__authentic`：变化类别=['expert_order', 'expert_count', 'model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=427（base/opt tokens=277/282）。
  - `eb_gen_016_letter_style_real__edited`：变化类别=['model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=56（base/opt tokens=218/189）。
  - 仅raw文本分歧、行为字段未变的样本：[{"sample_id": "genimage__SD15__836_sdv5_00039__q95", "where": "model_call", "call_index": 0, "turn": 1, "char": 78, "base_tokens": 162, "opt_tokens": 155}, {"sample_id": "mnw__Real__DIV2K_valid_HR__0824__q95", "where": "model_call", "call_index": 0, "turn": 1, "char": 262, "base_tokens": 140, "opt_tokens": 162}, {"sample_id": "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95", "where": "model_call", "call_index": 0, "turn": 1, "char": 56, "base_tokens": 205, "opt_tokens": 245}, {"sample_id": "autosplice__44747__edited", "where": "model_call", "call_index": 0, "turn": 1, "char": 169, "base_tokens": 152, "opt_tokens": 149}, {"sample_id": "columbia__canonxt_kodakdcs330_sub_19__authentic", "where": "model_call", "call_index": 0, "turn": 1, "char": 162, "base_tokens": 168, "opt_tokens": 164}, {"sample_id": "columbia__canonxt_kodakdcs330_sub_11__edited", "where": "model_call", "call_index": 0, "turn": 1, "char": 107, "base_tokens": 219, "opt_tokens": 232}, {"sample_id": "eb_gen_026_bird__original", "where": "model_call", "call_index": 1, "turn": 2, "char": 1, "base_tokens": 52, "opt_tokens": 188}, {"sample_id": "eb_gen_026_bird__edited", "where": "model_call", "call_index": 0, "turn": 1, "char": 95, "base_tokens": 173, "opt_tokens": 190}]
- `optimized_fast_c6_real_experts`（fast，相对48基线）：行为字段变化 5 个；raw 完全一致 0/12。
  - 总体改判：[{"sample_id": "eb_gen_016_letter_style_real__edited", "truth": "Fake", "base": "Fake", "opt": "Uncertain", "change_class": "correct_to_abstain"}]
  - 局部改判：无
  - `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`：变化类别=['expert_order', 'expert_count', 'model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=66（base/opt tokens=182/185）。
  - `mnw__Real__DIV2K_valid_HR__0824__q95`：变化类别=['model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=262（base/opt tokens=140/162）。
  - `autosplice__51724__authentic`：变化类别=['expert_order', 'expert_count', 'model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=427（base/opt tokens=277/282）。
  - `columbia__canonxt_kodakdcs330_sub_11__edited`：变化类别=['expert_order', 'first_tool']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=107（base/opt tokens=219/225）。
  - `eb_gen_016_letter_style_real__edited`：变化类别=['overall_label', 'expert_order', 'expert_count', 'model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=56（base/opt tokens=218/212）。
  - 仅raw文本分歧、行为字段未变的样本：[{"sample_id": "genimage__SD15__836_sdv5_00039__q95", "where": "model_call", "call_index": 0, "turn": 1, "char": 78, "base_tokens": 162, "opt_tokens": 155}, {"sample_id": "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95", "where": "model_call", "call_index": 1, "turn": 2, "char": 67, "base_tokens": 224, "opt_tokens": 194}, {"sample_id": "autosplice__44747__edited", "where": "model_call", "call_index": 0, "turn": 1, "char": 169, "base_tokens": 152, "opt_tokens": 149}, {"sample_id": "columbia__canonxt_kodakdcs330_sub_19__authentic", "where": "model_call", "call_index": 0, "turn": 1, "char": 189, "base_tokens": 168, "opt_tokens": 165}, {"sample_id": "eb_gen_045_letter_style_outdoor__original", "where": "model_call", "call_index": 0, "turn": 1, "char": 294, "base_tokens": 171, "opt_tokens": 168}, {"sample_id": "eb_gen_026_bird__original", "where": "model_call", "call_index": 0, "turn": 1, "char": 122, "base_tokens": 203, "opt_tokens": 214}, {"sample_id": "eb_gen_026_bird__edited", "where": "model_call", "call_index": 0, "turn": 1, "char": 95, "base_tokens": 173, "opt_tokens": 197}]
- `optimized_fast_c8`（fast，相对48基线）：行为字段变化 4 个；raw 完全一致 0/12。
  - `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`：变化类别=['model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=214（base/opt tokens=182/190）。
  - `autosplice__51724__authentic`：变化类别=['expert_order', 'expert_count', 'model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=427（base/opt tokens=277/282）。
  - `columbia__canonxt_kodakdcs330_sub_11__edited`：变化类别=['expert_order', 'first_tool']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=107（base/opt tokens=219/228）。
  - `eb_gen_016_letter_style_real__edited`：变化类别=['model_turns']；首次文本分歧 model_call call#0 turn=1 attempt=0 char=153（base/opt tokens=218/193）。
  - 仅raw文本分歧、行为字段未变的样本：[{"sample_id": "genimage__SD15__836_sdv5_00039__q95", "where": "model_call", "call_index": 0, "turn": 1, "char": 136, "base_tokens": 162, "opt_tokens": 154}, {"sample_id": "mnw__Real__DIV2K_valid_HR__0824__q95", "where": "model_call", "call_index": 0, "turn": 1, "char": 132, "base_tokens": 140, "opt_tokens": 154}, {"sample_id": "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95", "where": "model_call", "call_index": 0, "turn": 1, "char": 56, "base_tokens": 205, "opt_tokens": 221}, {"sample_id": "autosplice__44747__edited", "where": "model_call", "call_index": 0, "turn": 1, "char": 112, "base_tokens": 152, "opt_tokens": 160}, {"sample_id": "columbia__canonxt_kodakdcs330_sub_19__authentic", "where": "model_call", "call_index": 0, "turn": 1, "char": 159, "base_tokens": 168, "opt_tokens": 170}, {"sample_id": "eb_gen_045_letter_style_outdoor__original", "where": "model_call", "call_index": 0, "turn": 1, "char": 163, "base_tokens": 171, "opt_tokens": 187}, {"sample_id": "eb_gen_026_bird__original", "where": "model_call", "call_index": 0, "turn": 1, "char": 122, "base_tokens": 203, "opt_tokens": 214}, {"sample_id": "eb_gen_026_bird__edited", "where": "model_call", "call_index": 0, "turn": 1, "char": 95, "base_tokens": 173, "opt_tokens": 191}]

### 5.3 准确率、局部检出、误报、弃权与定位IoU（12图，相对真值）

| run | mode | 总体正确 | 局部正确 | both正确 | 局部检出TP | 局部误报FP | 总体弃权 | 局部弃权 | bbox IoU(0填补) | mask IoU(0填补) | bbox命中率(编辑4) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| optimized_deep_c2 | deep | 11/12 | 9/12 | 9/12 | 3/4 | 0/8 | 1/12 | 3/12 | 0.476 | 0.366 | 0.750 |
| optimized_deep_c4 | deep | 10/12 | 7/12 | 7/12 | 4/4 | 1/8 | 1/12 | 4/12 | 0.476 | 0.366 | 0.750 |
| optimized_deep_c4_real_experts | deep | 10/12 | 7/12 | 7/12 | 3/4 | 2/8 | 1/12 | 2/12 | 0.476 | 0.366 | 0.750 |
| optimized_deep_c6 | deep | 10/12 | 7/12 | 7/12 | 4/4 | 2/8 | 1/12 | 3/12 | 0.476 | 0.366 | 0.750 |
| optimized_fast_c2 | fast | 11/12 | N/A | N/A | N/A | N/A | 1/12 | N/A | N/A | N/A | N/A |
| optimized_fast_c4 | fast | 10/12 | N/A | N/A | N/A | N/A | 2/12 | N/A | N/A | N/A | N/A |
| optimized_fast_c6 | fast | 10/12 | N/A | N/A | N/A | N/A | 2/12 | N/A | N/A | N/A | N/A |
| optimized_fast_c6_real_experts | fast | 9/12 | N/A | N/A | N/A | N/A | 3/12 | N/A | N/A | N/A | N/A |
| optimized_fast_c8 | fast | 10/12 | N/A | N/A | N/A | N/A | 2/12 | N/A | N/A | N/A | N/A |
| 48baseline_fast | fast | 10/12 | N/A | N/A | N/A | N/A | 2/12 | N/A | N/A | N/A | N/A |
| 48baseline_deep | deep | 11/12 | 9/12 | 9/12 | 4/4 | 0/8 | 1/12 | 3/12 | 0.618 | 0.494 | 1.000 |

- fast 模式评分只输出总体标签（无局部标签/区域字段），局部正确/both/TP/FP/IoU 记为 N/A；deep 按4张编辑图计算局部检出/IoU、按8张未编辑图计算局部误报。改判分类中 `Uncertain`/None 视为弃权，`error_to_correct`/`correct_to_error`/`abstain_*` 见 §5.2。

### 5.4 单样本 vs 批量输入语义/视觉一致性校验

| run | 首调prompt_sha一致 | 首调input_tokens一致 | 首调image_tokens一致 | 首调pixel hash存在 | 首调pixel hash唯一 | 跨样本pixel碰撞 | 首调图像路径不符 | 同prompt_sha调用匹配 | 同prompt_sha token不一致 |
|---|---|---|---|---|---|---|---|---|---|
| optimized_deep_c2 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 0 | 0 | 15 | 0 |
| optimized_deep_c4 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 0 | 0 | 14 | 0 |
| optimized_deep_c4_real_experts | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 0 | 0 | 15 | 0 |
| optimized_deep_c6 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 0 | 0 | 12 | 0 |
| optimized_fast_c2 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 0 | 0 | 14 | 0 |
| optimized_fast_c4 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 0 | 0 | 13 | 0 |
| optimized_fast_c6 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 0 | 0 | 14 | 0 |
| optimized_fast_c6_real_experts | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 0 | 0 | 13 | 0 |
| optimized_fast_c8 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 0 | 0 | 12 | 0 |
| repro_deep_c4_r2 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 0 | 0 | 13 | 0 |
| repro_fast_c6_r2 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 0 | 0 | 14 | 0 |

- 跨批量运行首调输入张量一致性：12/12 样本的 pixel_values_sha16 在所有优化运行间一致，input_ids 0/12，mm_token_type_ids 0/12，image_grid_thw 12/12；不一致项数 24。`pixel_values/image_grid_thw` 跨运行一致；`input_ids/mm_token_type_ids` 跨不同并发运行因 batch padding 长度不同（同语义 token 左右补 pad）哈希不同，属预期；每 run 相对单样本基线的非 pad 语义/token/图像一致性见上表（均12/12）。
- 每个优化调用在 `perf_calls.jsonl` 记录 `input_hashes`（prompt_sha16、input_ids_sha16、pixel_values_sha16、image_grid_thw_sha16、mm_token_type_ids_sha16）与图像指纹（path/mtime_ns/size）；上述校验验证单样本基线 vs 批量请求的输入文本/输入token/图像token/像素张量/网格一致、图像路径正确、无跨会话像素张量串用；同一 prompt_sha 的非首调也逐token核对。

## 6. 并发结果可重复性验证

| repeat run | raw完全一致/12 | 总体标签变化 | 局部标签变化 | bbox变化 | 专家顺序变化 | 专家次数变化 | 轮次变化 | 合批分组变化样本数 | 配对调用输入hash一致 | 首调prompt一致 | 首调pixel hash存在 | 图像路径不符 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| repro_deep_c4_r2 | 5 | 0 | 2 | 2 | 1 | 1 | 4 | 7 | 49/64 | 12/12 | 12/12 | 0 |
| repro_fast_c6_r2 | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 36/36 | 12/12 | 12/12 | 0 |

- `repro_deep_c4_r2`：batch分组变化样本 7/12；配对调用输入哈希一致 49/64；行为字段变化 4/12，raw完全一致 5/12。
  - `autosplice__51724__authentic`：差异类别=['model_turns']；首次文本分歧 model_call call#6 turn=6 char=84。
  - `eb_gen_045_letter_style_outdoor__original`：差异类别=['model_turns']；首次文本分歧 model_call call#1 turn=2 char=111。
  - `eb_gen_026_bird__original`：差异类别=['local_label', 'bbox', 'model_turns']；首次文本分歧 model_call call#0 turn=1 char=90。
  - `eb_gen_026_bird__edited`：差异类别=['local_label', 'bbox', 'expert_order', 'expert_count', 'model_turns']；首次文本分歧 model_call call#1 turn=2 char=56。
  - 合批分组变化示例：[{"sample_id": "autosplice__44747__edited", "main": [[1, 0, "investigation", 4, ["autosplice__51724__authentic", "columbia__canonxt_kodakdcs330_sub_11__edited", "columbia__canonxt_kodakdcs330_sub_19__authentic"]], [2, 0, "investigation", 3, ["autosplice__51724__authentic", "columbia__canonxt_kodakdcs330_sub_19__authentic"]], [3, 0, "investigation", 4, ["autosplice__51724__authentic", "columbia__canonxt_kodakdcs330_sub_11__edited", "columbia__canonxt_kodakdcs330_sub_19__authentic"]], [4, 0, "investigation", 3, ["autosplice__51724__authentic", "eb_gen_045_letter_style_outdoor__original"]], [4, 0, "synthesis", 2, ["columbia__canonxt_kodakdcs330_sub_19__authentic"]]], "repeat": [[1, 0, "investigation", 4, ["autosplice__51724__authentic", "columbia__canonxt_kodakdcs330_sub_11__edited", "columbia__canonxt_kodakdcs330_sub_19__authentic"]], [2, 0, "investigation", 3, ["autosplice__51724__authentic", "columbia__canonxt_kodakdcs330_sub_19__authentic"]], [3, 0, "investigation", 4, ["autosplice__51724__authentic", "columbia__canonxt_kodakdcs330_sub_11__edited", "columbia__canonxt_kodakdcs330_sub_19__authentic"]], [4, 0, "investigation", 3, ["autosplice__51724__authentic", "eb_gen_045_letter_st
- `repro_fast_c6_r2`：batch分组变化样本 0/12；配对调用输入哈希一致 36/36；行为字段变化 0/12，raw完全一致 12/12。

## 7. 推荐配置与200/1000图成本估算

**表：按48GB实测基线/吞吐外推（估算，基线/优化，分钟）**

| 图片数 | 快判 | 深判 | 固定双 | 固定三 | 七组(A–G) | 纯MLLM快 | 纯MLLM深 | 七组+纯MLLM快 | 七组+纯MLLM深 |
|---|---|---|---|---|---|---|---|---|---|
| 200 | 77.6/44.2 | 251.0/226.9 | 131.4/118.8 | 208.7/188.7 | 689.4/599.4 | 19.0/10.8 | 24.5/22.2 | 708.4/610.3 | 713.9/621.6 |
| 1000 | 387.8/221.2 | 1255.0/1134.7 | 657.0/594.1 | 1043.5/943.5 | 3447.0/2997.1 | 95.0/54.2 | 122.6/110.9 | 3542.0/3051.3 | 3569.6/3108.0 |

- 估算口径：快判基线 23.27s/图、深判基线 75.30s/图取本轮48GB串行基线实测；优化倍数为48GB实测最佳稳定配置（快判 1.75x optimized_fast_c6；深判 1.11x optimized_deep_c4）。固定双/固定三未在12图单跑，按 §14.142 历史值 × 48GB/历史深判基线比 0.682 估算（39.42/62.61s）；三专家原始执行取 48GB fresh 测量（排除首次含加载调用） 约 6.22s/图；纯MLLM假设每图1次无工具调用，按本轮48GB首个调查调用均值外推（快 5.70s/图、深 7.36s/图），未实际运行纯MLLM组。固定双/三与纯MLLM均为估算；七组(A–G)=三专家阶段+快判+深判+固定双+固定三。

- **推荐配置**：
  - 快判批量评测：`optimized_fast_c6`（并发 6，`--memory-profile auto --length-similarity-ratio 2.0 --batch-window-ms 500 --memory-safe --image-cache --preprocess-cache --release-mode none`；实际显存峰值 36.77GB，行为变化需见§5）。
  - 深判批量评测：`optimized_deep_c4`（并发 4，同动态配置；峰值 39.22GB；行为/定位变化见§5，正式准确率需先行为回归）。
  - 真实专家在线：fast `optimized_fast_c6_real_experts`（并发 6，墙钟 217.6s，峰值 37.29GB，专家等锁合计 112.68s）；deep `optimized_deep_c4_real_experts`（并发 4，墙钟 1048.8s，峰值 38.77GB，专家等锁合计 123.98s）；加 `--real-experts --expert-reserve-gb 4.0` 与独立空 cache 目录。
  - 单图交互式运行：原版单流 `--runtime baseline --release-mode per_sample`（48GB串行基线，行为参考）；如需批处理代码的单流可设 `--concurrency 1 --max-batch 1 --image-cache --preprocess-cache --release-mode none`（本轮未单独跑48GB优化c1，收益有限，输出一致性以baseline为准）。

## 8. 结论

- 48GB相对48GB串行基线墙钟加速：快判最佳 `optimized_fast_c6` **1.75x**（decode 1.58x）；深判最佳 `optimized_deep_c4` **1.11x**（decode 1.12x）。
- 相对32GB串行基线总墙钟加速（GPU升级 + 48GB优化合并）：fast `optimized_fast_c6` **2.53x**（424.6→167.7s），deep `optimized_deep_c4` **2.03x**（1680.7→828.3s）；其中48GB GPU本身相对32GB串行贡献 fast约 1.44x、deep约 1.83x（见§1.1），其余为48GB并发/调度优化。
- **优化增益（相对48GB同GPU串行基线）未达到 2–4× 整体吞吐目标**；若以相对32GB串行基线的最终吞吐计，fast/deep约达到2×边缘（见上），但含GPU变化、batch行为导致输出token变化等效应。剩余瓶颈见 §4.2/§3（decode权重/带宽、HF逐行attention/GEMM小核、prefill/padding、EOS前已完成序列继续decode、深判排队与显存安全缩批、行为token变化）；若正式需要更高吞吐，继续评估 vLLM/连续批处理/paged KV/prefix caching 与更高带宽/显存GPU（vLLM本环境仍未安装，按用户要求本轮优先完善Transformers后端）。
- 最佳 `fast` 配置 `optimized_fast_c6` 行为/准确率：行为字段变化 3/12（总体标签0、局部标签N/A、bboxN/A、专家顺序1、专家次数1、轮次3），raw完全一致 1/12；总体正确 10/12、局部正确 None/N/A、局部TP None/N/A、局部FP None/N/A、IoU bbox N/A。
- 最佳 `deep` 配置 `optimized_deep_c4` 行为/准确率：行为字段变化 7/12（总体标签1、局部标签3、bbox2、专家顺序3、专家次数2、轮次7），raw完全一致 0/12；总体正确 10/12、局部正确 7/12、局部TP 4/4、局部FP 1/8、IoU bbox 0.476。
- 相对32GB优化配置：见§4.1“相对32GB优化配置的提升”表；跨GPU加速不是纯并发收益。
- 是否值得继续尝试vLLM/连续批处理/其他后端：**值得**（若目标是稳定达到2–4×以上吞吐且控制显存/排队；当前HF批量行为漂移与显存余量/调度限制明显；vLLM需独立环境/兼容依赖与Qwen3-VL验证）；是否可进入完整60图行为回归：**采用批量c2/c4/更高并发用于正式评测前必须先做完整60图行为回归**；若本轮行为差异仍显著（§5/§6），当前48GB结果只能作性能/行为对照，不应直接替换正式main串行/准确率评测。
