# §14.160 深判推理加速（Prefix Cache / vLLM / 连续批处理）12图对照报告

- 分支 `codex/deep-inference-acceleration`（基于最新 main `c6a8d592`，未合并/修改 main）。沿用正式深判策略：Qwen3-VL-8B-Instruct `0c351dd0`、BF16、greedy、non-thinking、调查 max_new_tokens=2048 / 独立 synthesis=1024、PROBE/TruFor/PIM 权重阈值协议、系统提示/候选区域/证据分档/匿名路径/FIRST LOOK/LAST CHECK/结案规则/独立 synthesis 全不变；未迁入 §14.145–§14.155 策略实验，未量化/缩提示/减图片/减专家调用/取消报告。
- 样本：复用 §14.157 原12张代表样本（复制到 `samples_12.json`）。专家证据口径：A/B/C 与 D_prefix_on/off/c2/c6 共用同一 `probe_cache.json` 与 baseline60 TruFor/PIM 缓存目录；仅 `D_vllm_c4_pc_on_real_experts` 使用空缓存目录+空 probe_cache 强制真实在线专家。模型自主决定调用/结案。
- 参考组复用：A=`§14.157 baseline48/deep`（916.274s）、B=`optimized/deep_c4`（828.341s），同48GB RTX4090、同代码/提示/缓存/参数，按要求直接复用。
- 环境隔离：正式系统 Python 3.12.3/torch 2.5.1+cu124/transformers 5.14.0 未改动；vLLM 0.13.0 安装在独立 venv `/root/autodl-tmp/vllm_env_14160`（torch 2.9.0+cu128、transformers 4.57.6），服务端使用本地快照权重，`--served-model-name qwen3-vl-8b`。

## 1. 现有深判推理瓶颈（§14.157 48GB A组串行基线，精确 token 重建）

| 阶段 | 耗时 | 占总墙钟 | 说明 |
|---|---|---|---|
| 调查调用 decode | 702.4s | 76.66% | 60次调查调用生成解码 |
| 调查调用 prefill/TTFT | 83.5s | 9.11% | 含视觉编码与重复上下文 |
| 独立 synthesis decode | 77.9s | 8.50% | 12次独立报告生成 |
| 独立 synthesis prefill | 13.0s | 1.42% |  |
| 独立 synthesis 总阶段 | 93.0s | 10.15% | 与调查分开计时 |
| 视觉编码（调查+synthesis） | 15.44s | 1.68% | 139+62次附图重复视觉前向 |
| processor（调查+synthesis） | 12.02s | 1.31% |  |
| 控制器/专家/间隔残差 | 26.54s | 2.90% | 含专家 cache 查找/日志/控制器 |
| 总 decode（调查+synthesis） | 780.2s | 85.15% | 主瓶颈 |
| 总 prefill/TTFT（调查+synthesis） | 96.5s | 10.53% | Prefix Cache 可作用部分 |
| 总墙钟 | 916.3s | 100% |  |

- 精确 token 重建（60次调查调用；processor 实际 token 序列校验 `validation_errors=[]`）：调查总输入 **975,135** tokens（均值 16,252.2，含 synthesis 共72调用均值 15,159.9，最大调查输入35,131）。同会话相邻调用可安全复用前缀（逐 token 相同且图像块 grid/像素一致、不切半图像）**677,835** tokens，命中率 **0.6951**；排除12个冷启动首调后 **0.8003**（677,835/847,003）。
- 跨会话首调公共安全系统提示前缀 **9535** tokens（截到首个图像 token 前；naive LCP 9631 tokens 包含相同 image placeholder id 但图像像素不同，不能直接跨会话复用）。
- 图像重复：调查阶段附图 139 次 vs 唯一图 62 张（冗余 77 次，占 55.4%）；图像 token 总计 129,460，其中在可复用前缀内 66,643、新增后缀 62,817。
- “91.33% 重复前缀”来自 §14.157 的 `prefix_repeat_tokens_est=(prev_prompt+prev_generated)/current_input` 按72调用（含 synthesis）求和；synthesis 是独立新提示却继承调查的 prev 计数（repeat_est 289,244 > synthesis 输入 116,380），高估了实际可复用 token。按 token/图像/M-RoPE 一致性的精确调查前缀命中率为 **0.6951**（非首调 0.8003）；文本重复比例≠实际 KV 命中率≠理论加速上限。
- 单流上限：即使把全部 prefill/TTFT（96.5s）清零，单流理论上限也只有 **1.118×**。瓶颈优先级：① 多会话 decode 并行/连续批处理（decode 占 85.15%）；② Prefix/KV cache 与长上下文重复 prefill（prefill 占 10.53%）；③ 独立 synthesis（占 10.15%，可在连续批处理中重叠）；④ 视觉/processor（合计约2.99%）。

## 2. 实验组与启动配置

| 组 | backend | runtime | 并发 | Prefix Cache | 真实专家 | max_model_len | gpu_mem_util | vLLM KV tokens | 总墙钟s | 服务启动s |
|---|---|---|---|---|---|---|---|---|---|---|
| A Transformers 原始串行（同GPU基线，复用§14.157） | baseline | baseline | 1 | off | False | - | - | - | 916.3 | 0.0 |
| B Transformers 并发4（复用§14.157） | shared_batch | shared_batch | 4 | off | False | - | - | - | 828.3 | 0.0 |
| C Transformers 单流 + Prefix Cache | baseline | baseline | 1 | on | False | - | - | - | 1007.3 | 0.0 |
| D vLLM 并发2 + Prefix Cache 开 | vllm_http | vllm_http | 2 | on | False | 65536 | 0.78 | 130720 | 507.3 | 44.1 |
| D vLLM 并发4 + Prefix Cache 关（同并发对照） | vllm_http | vllm_http | 4 | off | False | 65536 | 0.78 | 130720 | 513.8 | 44.1 |
| D vLLM 并发4 + Prefix Cache 开（速度最佳主配置） | vllm_http | vllm_http | 4 | on | False | 65536 | 0.78 | 130720 | 302.0 | 44.1 |
| D vLLM 并发4 + Prefix Cache 开 + 真实在线专家 | vllm_http | vllm_http | 4 | on | True | 65536 | 0.7 | 103120 | 364.6 | 42.1 |
| D vLLM 并发6 + Prefix Cache 开 | vllm_http | vllm_http | 6 | on | False | 65536 | 0.78 | 130720 | 327.8 | 42.1 |

**vLLM 配置（run_meta/server command）**：
- `D_vllm_c2_pc_on`：vllm=0.13.0，dtype=BF16，enable_prefix_caching=True，max_model_len=65536，gpu_memory_utilization=0.78，max_num_seqs=2，max_num_batched_tokens=8192，limit_images=16，mm_processor_cache_gb=4.0，kv_cache_dtype=auto，enforce_eager=False；attention=FLASH_ATTN，KV缓存=17.95GiB/130720 tokens，block_size=16（/metrics cache_config_info），model_loading=16.7683GiB。
- `D_vllm_c4_pc_off`：vllm=0.13.0，dtype=BF16，enable_prefix_caching=False，max_model_len=65536，gpu_memory_utilization=0.78，max_num_seqs=4，max_num_batched_tokens=8192，limit_images=16，mm_processor_cache_gb=4.0，kv_cache_dtype=auto，enforce_eager=False；attention=FLASH_ATTN，KV缓存=17.95GiB/130720 tokens，block_size=16（/metrics cache_config_info），model_loading=16.7683GiB。
- `D_vllm_c4_pc_on`：vllm=0.13.0，dtype=BF16，enable_prefix_caching=True，max_model_len=65536，gpu_memory_utilization=0.78，max_num_seqs=4，max_num_batched_tokens=8192，limit_images=16，mm_processor_cache_gb=4.0，kv_cache_dtype=auto，enforce_eager=False；attention=FLASH_ATTN，KV缓存=17.95GiB/130720 tokens，block_size=16（/metrics cache_config_info），model_loading=16.7683GiB。
- `D_vllm_c4_pc_on_real_experts`：vllm=0.13.0，dtype=BF16，enable_prefix_caching=True，max_model_len=65536，gpu_memory_utilization=0.7，max_num_seqs=4，max_num_batched_tokens=8192，limit_images=16，mm_processor_cache_gb=4.0，kv_cache_dtype=auto，enforce_eager=False；attention=FLASH_ATTN，KV缓存=14.16GiB/103120 tokens，block_size=16（/metrics cache_config_info），model_loading=16.7683GiB。
- `D_vllm_c6_pc_on`：vllm=0.13.0，dtype=BF16，enable_prefix_caching=True，max_model_len=65536，gpu_memory_utilization=0.78，max_num_seqs=6，max_num_batched_tokens=8192，limit_images=16，mm_processor_cache_gb=4.0，kv_cache_dtype=auto，enforce_eager=False；attention=FLASH_ATTN，KV缓存=17.95GiB/130720 tokens，block_size=16（/metrics cache_config_info），model_loading=16.7683GiB。

- **max_model_len 调整记录**：初次 D 使用 `40960`（为原始最大35131+2048留余量）。并发 rollout 因 vLLM 数值路径漂移产生更长合法轨迹，`D_vllm_c4_pc_on` 第1次尝试/`D_vllm_c6_pc_on` 第1次尝试出现 HTTP 400：`decoder prompt (length 42137) > maximum model length 40960`。模型原生 `text_config.max_position_embeddings=262144`，故统一改为 `65536`（仅提高上下文上限，不改策略/输入/token 生成参数；KV 池仍按显存固定为130,720 tokens），重跑全部 D 组 12/12 完成；失败与旧尝试完整保留在 `attempts/`。
- **smoke 验证**：新后端先用 `samples_smoke_long_short.json`（长多专家样本 `autosplice__51724__authentic`，3专家/基线6轮；短样本 `autosplice__44747__edited`，4轮）验证：2/2、0 失败，服务启动42.1s、服务墙钟77.2s（含启动119.3s），逐调用 `prompt_tokens` 与服务端完全一致，vLLM prefix hits 68,320/98,940 tokens，GPU 峰值37.7GB；产物在 `smoke/D_smoke_vllm_c1/`。

## 3. 性能对照（12图）

| 组 | 总墙钟s | 服务墙钟s | 启动s | 图/h(按总墙钟) | 摊销s/图 | 会话均值s | P50s | P95s | 输入tok | 输出tok | 输出tok/s(总墙钟) | 失败 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A Transformers 原始串行（同GPU基线，复用§14.157） | 916.3 | 916.3 | 0.0 | 47.15 | 76.36 | 75.30 | 74.22 | 105.06 | 1091515 | 24520 | 26.76 | 0 |
| B Transformers 并发4（复用§14.157） | 828.3 | 828.3 | 0.0 | 52.15 | 69.03 | 249.85 | 239.21 | 408.44 | 1065831 | 24417 | 29.48 | 0 |
| C Transformers 单流 + Prefix Cache | 1007.3 | 1007.3 | 0.0 | 42.89 | 83.94 | 82.88 | 71.82 | 137.79 | 1155508 | 28862 | 28.65 | 0 |
| D vLLM 并发2 + Prefix Cache 开 | 507.3 | 463.1 | 44.1 | 85.16 | 42.27 | 75.96 | 71.96 | 132.62 | 1210579 | 31675 | 68.39 | 0 |
| D vLLM 并发4 + Prefix Cache 关（同并发对照） | 513.8 | 469.6 | 44.1 | 84.09 | 42.81 | 138.78 | 134.21 | 227.68 | 1247503 | 34382 | 73.21 | 0 |
| D vLLM 并发4 + Prefix Cache 开（速度最佳主配置） | 302.0 | 257.8 | 44.1 | 143.07 | 25.16 | 71.31 | 71.12 | 103.31 | 1057587 | 23374 | 90.66 | 0 |
| D vLLM 并发4 + Prefix Cache 开 + 真实在线专家 | 364.6 | 322.4 | 42.1 | 118.50 | 30.38 | 101.55 | 93.71 | 156.18 | 1053651 | 24724 | 76.68 | 0 |
| D vLLM 并发6 + Prefix Cache 开 | 327.8 | 285.7 | 42.1 | 131.78 | 27.32 | 108.27 | 88.64 | 217.36 | 1223476 | 34350 | 120.23 | 0 |

| 组 | client TTFT均/P95 s | prefill约tok/s | 服务TTFT均值s | 服务排队均值s | 单请求decode tok/s | synthesis总s | 调查调用耗时和s | GPU util均/峰% | GPU显存峰值MB | 视觉编码s/次数 | processor s | 专家耗时/等待s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A Transformers 原始串行（同GPU基线，复用§14.157） | 1.340/2.713 | 11311 | N/A | N/A | 32.52 | 93.0 | 796.7 | 93.5/100 | 28017 | 15.43/N/A | 12.01 | 0.4/0.0 |
| B Transformers 并发4（复用§14.157） | 3.816/6.538 | 9377 | N/A | N/A | 18.93 | 438.0 | 2542.7 | 95.3/100 | 39521 | 15.17/N/A | 18.09 | 0.7/0.2 |
| C Transformers 单流 + Prefix Cache | 1.442/4.064 | 11132 | N/A | N/A | 35.95 | 103.5 | 866.7 | 92.0/100 | 34817 | 10.43/49 | 14.08 | 0.5/0.0 |
| D vLLM 并发2 + Prefix Cache 开 | 1.029/3.753 | 23454 | 0.902 | 0.0000 | 41.76 | 84.0 | 808.2 | 89.3/100 | 39225 | N/A(vLLM无逐请求视觉计时；见mm cache) | 15.18 | 0.9/0.0 |
| D vLLM 并发4 + Prefix Cache 关（同并发对照） | 2.768/6.559 | 6875 | 2.590 | 0.0346 | 26.64 | 139.1 | 1508.0 | 91.8/100 | 39199 | N/A(vLLM无逐请求视觉计时；见mm cache) | 15.23 | 0.7/0.5 |
| D vLLM 并发4 + Prefix Cache 开（速度最佳主配置） | 1.333/5.040 | 18349 | 1.132 | 0.0000 | 33.99 | 114.9 | 723.2 | 86.0/100 | 39279 | N/A(vLLM无逐请求视觉计时；见mm cache) | 13.56 | 0.7/0.0 |
| D vLLM 并发4 + Prefix Cache 开 + 真实在线专家 | 1.567/5.689 | 17225 | 1.370 | 0.1077 | 36.40 | 108.2 | 764.0 | 76.0/100 | 48748 | N/A(vLLM无逐请求视觉计时；见mm cache) | 14.59 | 130.6/106.4 |
| D vLLM 并发6 + Prefix Cache 开 | 1.368/5.473 | 20942 | 1.083 | 0.0000 | 31.83 | 105.1 | 1174.2 | 86.9/100 | 39159 | N/A(vLLM无逐请求视觉计时；见mm cache) | 16.14 | 0.7/0.3 |

- 口径：vLLM 总墙钟=服务墙钟+一次性服务启动（模型加载/编译/捕获）；A/B/C 墙钟按原运行方式含加载或 per-sample 释放。会话延迟口径沿用 §14.157（baseline 首样本扣一次性模型加载；并发会话含队列/批调度等待）。`单请求decode tok/s` 为各请求 decode 速率均值；并发总量以 `输出tok/s(总墙钟)` 为准。vLLM 的 `synthesis总s` / `调查调用耗时和s` 是并发请求耗时之和（重叠，不等于墙钟）。
- vLLM 请求内视觉编码耗时/次数未通过 OpenAI 指标暴露；以服务端 `mm_cache_queries/hits` 和客户端本地 processor 耗时补充。Baseline/C 记录客户端 `vision_encoder_s/calls`（C 通过缓存避免重复视觉前向：49 calls / 10.43s）。

### 3.1 Prefix Cache、KV 容量与并发服务指标

| 组 | 缓存开关 | 复用tokens | 重算tokens | 命中率 | 非首调命中率 | vLLM首调复用tokens | 服务端hit/queries比 | prompt token T/F/unk | KV使用峰/均% | 并发峰/均 | 等待峰 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A Transformers 原始串行（同GPU基线，复用§14.157） | off | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| B Transformers 并发4（复用§14.157） | off | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| C Transformers 单流 + Prefix Cache | on | 740345 | 415163 | 0.6407 | 0.7206 | N/A | N/A | N/A | N/A | N/A | N/A |
| D vLLM 并发2 + Prefix Cache 开 | on | 911104 | 299475 | 0.7526 | 0.7450 | 104720 | 0.7526 | 75/0/0 | 40.3/18.611 | 2/1.587 | 0 |
| D vLLM 并发4 + Prefix Cache 关（同并发对照） | off | N/A | N/A | N/A | N/A | N/A | None | 79/0/0 | 80.6/41.87 | 4/3.128 | 2 |
| D vLLM 并发4 + Prefix Cache 开（速度最佳主配置） | on | 769200 | 288387 | 0.7273 | 0.7149 | 104720 | 0.7273 | 68/0/0 | 56.7/29.779 | 4/2.917 | 0 |
| D vLLM 并发4 + Prefix Cache 开 + 真实在线专家 | on | 772368 | 281283 | 0.7330 | 0.7214 | 104720 | 0.733 | 68/0/0 | 72.0/33.08 | 4/2.567 | 1 |
| D vLLM 并发6 + Prefix Cache 开 | on | 943136 | 280340 | 0.7709 | 0.7654 | 104720 | 0.7709 | 77/0/0 | 56.2/33.707 | 6/4.074 | 0 |

- C组为**会话内** TF prefix cache：72次调用复用740,345 / 1,155,508 tokens（64.07%；非首调72.06%），新视觉块126次，KV估算峰值6.522GB，裁剪/重算415,163 tokens。
- vLLM 每请求通过 `--enable-prompt-tokens-details` 返回 `prompt_tokens_details.cached_tokens`（vLLM在0时省略字段，按0计）；服务端 Prometheus `prefix_cache_queries_total/hits_total` 为 token 口径，两者吻合。跨会话公共系统提示（9,535 tokens）在 vLLM 全局块缓存中也被首调复用（5个D组首调复用合计均104,720 tokens）。
- vLLM KV 池固定130,720 tokens（0.78 util，17.95GiB；真实专家运行0.70 util，14.16GiB/103,120 tokens）。所有D组 `num_preemptions_total=0`；`D_vllm_c4_pc_off` KV峰值80.6%、等待峰2；开启缓存时c4峰值56.7%、等待峰0。

| 组 | server prompt tok | server gen tok | 成功请求 | prefill时间和s | decode时间和s | queue和s | prefill tok/s | decode tok/s | prompt tok/s(墙钟) | gen tok/s(墙钟) | mm cache命中/查询 | 抢占 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D vLLM 并发2 + Prefix Cache 开 | 1210579.0 | 31675.0 | 75.0 | 51.61 | 781.52 | 0.001 | 23454 | 40.53 | 2614 | 68.39 | 162.0/216.0 | 0.0 |
| D vLLM 并发4 + Prefix Cache 关（同并发对照） | 1247503.0 | 34382.0 | 79.0 | 181.45 | 1395.29 | 2.732 | 6875 | 24.64 | 2656 | 73.21 | 178.0/230.0 | 0.0 |
| D vLLM 并发4 + Prefix Cache 开（速度最佳主配置） | 1057587.0 | 23374.0 | 68.0 | 57.64 | 715.33 | 0.001 | 18349 | 32.68 | 4102 | 90.66 | 144.0/196.0 | 0.0 |
| D vLLM 并发4 + Prefix Cache 开 + 真实在线专家 | 1053651.0 | 24724.0 | 68.0 | 61.17 | 730.37 | 7.320 | 17225 | 33.85 | 3268 | 76.68 | 136.0/186.0 | 0.0 |
| D vLLM 并发6 + Prefix Cache 开 | 1223476.0 | 34350.0 | 77.0 | 58.42 | 1137.62 | 0.001 | 20942 | 30.19 | 4282 | 120.23 | 157.0/205.0 | 0.0 |

## 4. 效果与定位指标

| 组 | 总体正确 | 总体Acc | Acc(弃权分母) | BA | Precision | Recall | F1 | 总体弃权 | 局部正确 | 局部Acc | 两项同时 | 局部TP/编辑 | 局部FP/未编辑 | 局部弃权 | bbox IoU | mask IoU | bbox命中率 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A Transformers 原始串行（同GPU基线，复用§14.157） | 11/12 | 0.9167 | 0.9167 | 0.8750 | 1.0000 | 1.0000 | 1.0000 | 1 | 9/12 | 0.7500 | 9/12 | 4/4 | 0/8 | 3 | 0.6184 | 0.4936 | 1.000 |
| B Transformers 并发4（复用§14.157） | 10/12 | 0.8333 | 0.8333 | 0.7500 | 0.8889 | 1.0000 | 0.9412 | 1 | 7/12 | 0.5833 | 7/12 | 4/4 | 1/8 | 4 | 0.4759 | 0.3662 | 0.750 |
| C Transformers 单流 + Prefix Cache | 10/12 | 0.8333 | 0.8333 | 0.8125 | 0.8750 | 0.8750 | 0.8750 | 1 | 9/12 | 0.7500 | 9/12 | 4/4 | 2/8 | 1 | 0.6184 | 0.4936 | 1.000 |
| D vLLM 并发2 + Prefix Cache 开 | 11/12 | 0.9167 | 0.9167 | 0.8750 | 1.0000 | 1.0000 | 1.0000 | 1 | 7/12 | 0.5833 | 7/12 | 3/4 | 1/8 | 4 | 0.4759 | 0.3662 | 0.750 |
| D vLLM 并发4 + Prefix Cache 关（同并发对照） | 11/12 | 0.9167 | 0.9167 | 0.8750 | 1.0000 | 1.0000 | 1.0000 | 1 | 9/12 | 0.7500 | 9/12 | 2/4 | 0/8 | 2 | 0.2745 | 0.2144 | 0.500 |
| D vLLM 并发4 + Prefix Cache 开（速度最佳主配置） | 11/12 | 0.9167 | 0.9167 | 0.8750 | 1.0000 | 1.0000 | 1.0000 | 1 | 8/12 | 0.6667 | 8/12 | 3/4 | 0/8 | 3 | 0.4759 | 0.3662 | 0.750 |
| D vLLM 并发4 + Prefix Cache 开 + 真实在线专家 | 11/12 | 0.9167 | 0.9167 | 0.8750 | 0.8889 | 1.0000 | 0.9412 | 0 | 9/12 | 0.7500 | 9/12 | 4/4 | 2/8 | 1 | 0.6184 | 0.4936 | 1.000 |
| D vLLM 并发6 + Prefix Cache 开 | 11/12 | 0.9167 | 0.9167 | 0.8750 | 1.0000 | 1.0000 | 1.0000 | 1 | 10/12 | 0.8333 | 10/12 | 4/4 | 1/8 | 1 | 0.6184 | 0.4936 | 1.000 |

- 定位/IoU口径与 §14.157 一致：4张编辑图用 eval200 mask/regions_iou，无预测或缺失计1个0；`local_manipulation=Uncertain` 计入局部弃权；总体/局部正确均把弃权视为不正确。A（原始串行）总体11/12、局部9/12、局部检出4/4、未编辑FP0/8（其中3张局部弃权）、bbox IoU0.6184。

### 4.1 逐图结果（Verdict / Local，调用顺序，轮次）

| 样本 | 真值 V/L | A | C | D c2 on | D c4 off | D c4 on | D c4 real | D c6 on |
|---|---|---|---|---|---|---|---|---|
| genimage__Real__3aac7d1b-aa49-41c3-8c3 | Real/Not tampered | Real/Not tampered [probe,trufor] t6 | Real/Not tampered [probe,trufor] t5 | Real/Uncertain [probe,trufor,pim] t6 | Real/Not tampered [probe,trufor] t5 | Real/Not tampered [probe,trufor] t5 | Real/Not tampered [probe,trufor] t5 | Real/Not tampered [probe,trufor] t5 |
| genimage__SD15__836_sdv5_00039 | Fake/Not tampered | Fake/Not tampered [probe,trufor] t5 | Fake/Tampered [probe,trufor,pim] t5 | Fake/Not tampered [probe,trufor] t6 | Fake/Not tampered [probe,trufor] t7 | Fake/Uncertain [probe,trufor] t4 | Fake/Tampered [probe,trufor] t5 | Fake/Tampered [probe,trufor] t5 |
| mnw__Real__DIV2K_valid_HR | Real/Not tampered | Real/Uncertain [probe,trufor] t4 | Real/Not tampered [probe,trufor] t5 | Real/Not tampered [probe,trufor] t5 | Real/Not tampered [probe,trufor] t5 | Real/Not tampered [probe,trufor] t5 | Real/Not tampered [probe,trufor] t5 | Real/Not tampered [probe,trufor] t5 |
| mnw__Fake__Adobe_Firefly_v4 | Fake/Not tampered | Fake/Not tampered [probe,trufor] t5 | Uncertain/Uncertain [probe,trufor,pim] t7 | Fake/Tampered [probe,trufor,pim] t7 | Fake/Not tampered [probe,trufor] t5 | Fake/Uncertain [probe,trufor] t4 | Fake/Uncertain [probe,trufor,pim] t6 | Fake/Not tampered [probe,trufor] t7 |
| autosplice__51724__authentic | Real/Not tampered | Uncertain/Uncertain [trufor,pim,probe] t6 | Fake/Tampered [trufor] t3 | Uncertain/Uncertain [probe,trufor,pim] t6 | Uncertain/Uncertain [trufor,probe,pim] t6 | Uncertain/Uncertain [trufor,pim] t5 | Fake/Tampered [trufor] t4 | Uncertain/Uncertain [trufor] t5 |
| autosplice__44747__edited | Fake/Tampered | Fake/Tampered [probe,trufor] t4 | Fake/Tampered [probe,trufor] t4 | Fake/Tampered [probe,trufor] t4 | Fake/Uncertain [probe,trufor,pim] t6 | Fake/Tampered [probe,trufor] t4 | Fake/Tampered [probe,trufor] t4 | Fake/Tampered [probe,trufor] t5 |
| columbia__canonxt_kodakdcs330_sub_19__authentic | Real/Not tampered | Real/Not tampered [probe,trufor] t5 | Real/Not tampered [probe,trufor] t5 | Real/Not tampered [probe,trufor] t6 | Real/Not tampered [probe,trufor] t6 | Real/Not tampered [probe,trufor] t5 | Real/Not tampered [probe,trufor] t5 | Real/Not tampered [probe,trufor] t6 |
| columbia__canonxt_kodakdcs330_sub_11__edited | Fake/Tampered | Fake/Tampered [probe,trufor] t4 | Fake/Tampered [probe,trufor] t4 | Fake/Tampered [trufor] t2 | Fake/Tampered [trufor] t2 | Fake/Tampered [trufor] t2 | Fake/Tampered [trufor] t2 | Fake/Tampered [trufor] t2 |
| eb_gen_045_letter_style_outdoor__original | Fake/Not tampered | Fake/Not tampered [probe,trufor] t5 | Fake/Not tampered [probe,trufor] t6 | Fake/Uncertain [probe,trufor] t4 | Fake/Not tampered [probe,trufor] t6 | Fake/Not tampered [probe,trufor] t6 | Fake/Not tampered [probe,trufor] t6 | Fake/Not tampered [probe,trufor] t6 |
| eb_gen_026_bird__original | Fake/Not tampered | Fake/Uncertain [probe,trufor] t5 | Fake/Not tampered [probe,trufor] t5 | Fake/Not tampered [probe,trufor] t5 | Fake/Not tampered [probe,trufor] t5 | Fake/Not tampered [probe,trufor,pim] t7 | Fake/Not tampered [probe,trufor] t4 | Fake/Not tampered [probe,trufor] t5 |
| eb_gen_026_bird__edited | Fake/Tampered | Fake/Tampered [probe,trufor] t5 | Fake/Tampered [probe,trufor] t5 | Fake/Uncertain [probe,trufor] t5 | Fake/Not tampered [probe,trufor] t5 | Fake/Not tampered [probe,trufor] t5 | Fake/Tampered [probe,trufor] t5 | Fake/Tampered [probe,trufor] t5 |
| eb_gen_016_letter_style_real__edited | Fake/Tampered | Fake/Tampered [probe,trufor] t5 | Fake/Tampered [probe,trufor] t5 | Fake/Tampered [probe,trufor] t5 | Fake/Tampered [probe,trufor] t5 | Fake/Tampered [probe,trufor] t4 | Fake/Tampered [probe,trufor] t5 | Fake/Tampered [probe,trufor] t5 |

完整逐图明细（含重试/截断/输入输出 token/bboxes/改判分类）见 `analysis/per_image.csv` 与 `per_image.json`。

## 5. 专家调用、轮次、失败与 synthesis

| 组 | PROBE | TruFor | PIM | 均值调用/图 | 首调P/T/M | 单专家 | 轮次合计 | 轮次均值 | 格式重试 | 截断 | 预算耗尽 | 推理失败 | 协议违规 | synthesis完成 | 冻结保持 | 证据链保持 | verdict校验失败 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A Transformers 原始串行（同GPU基线，复用§14.157） | 12 | 12 | 1 | 2.083 | P11/T1/M0 | 0/12 | 59 | 4.917 | 1 | 0 | 0 | 0 | 0 | 12/12 | 12 | 12 | 0 |
| B Transformers 并发4（复用§14.157） | 11 | 12 | 2 | 2.083 | P10/T2/M0 | 1/12 | 57 | 4.750 | 1 | 0 | 0 | 0 | 0 | 12/12 | 12 | 12 | 0 |
| C Transformers 单流 + Prefix Cache | 11 | 12 | 2 | 2.083 | P11/T1/M0 | 1/12 | 59 | 4.917 | 1 | 1 | 0 | 0 | 0 | 12/12 | 12 | 12 | 0 |
| D vLLM 并发2 + Prefix Cache 开 | 11 | 12 | 3 | 2.167 | P11/T1/M0 | 1/12 | 61 | 5.083 | 2 | 2 | 0 | 0 | 0 | 12/12 | 12 | 12 | 0 |
| D vLLM 并发4 + Prefix Cache 关（同并发对照） | 11 | 12 | 2 | 2.083 | P10/T2/M0 | 1/12 | 63 | 5.250 | 4 | 3 | 1 | 0 | 0 | 12/12 | 12 | 12 | 0 |
| D vLLM 并发4 + Prefix Cache 开（速度最佳主配置） | 10 | 12 | 2 | 2.000 | P10/T2/M0 | 1/12 | 56 | 4.667 | 0 | 0 | 0 | 0 | 0 | 12/12 | 12 | 12 | 0 |
| D vLLM 并发4 + Prefix Cache 开 + 真实在线专家 | 10 | 12 | 1 | 1.917 | P10/T2/M0 | 2/12 | 56 | 4.667 | 0 | 0 | 0 | 0 | 0 | 12/12 | 12 | 12 | 0 |
| D vLLM 并发6 + Prefix Cache 开 | 10 | 12 | 0 | 1.833 | P10/T2/M0 | 2/12 | 61 | 5.083 | 4 | 4 | 0 | 0 | 0 | 12/12 | 12 | 12 | 0 |

- `A Transformers 原始串行（同GPU基线，复用§14.157）`：调用序列 {"probe -> trufor": 11, "trufor -> pim -> probe": 1}；halting={"model_concluded": 12}；evidence_check={"pass": 12}；synthesis_check={"pass": 12}；专家计时和=0.442s/等待=0.000s。
- `B Transformers 并发4（复用§14.157）`：调用序列 {"probe -> trufor": 9, "trufor -> probe -> pim": 1, "trufor": 1, "probe -> trufor -> pim": 1}；halting={"model_concluded": 12}；evidence_check={"pass": 11, "pass_after_correction": 1}；synthesis_check={"pass": 12}；专家计时和=0.708s/等待=0.167s。
- `C Transformers 单流 + Prefix Cache`：调用序列 {"probe -> trufor": 9, "probe -> trufor -> pim": 2, "trufor": 1}；halting={"model_concluded": 12}；evidence_check={"pass": 12}；synthesis_check={"pass": 12}；专家计时和=0.506s/等待=0.000s。
- `D vLLM 并发2 + Prefix Cache 开`：调用序列 {"probe -> trufor": 8, "probe -> trufor -> pim": 3, "trufor": 1}；halting={"model_concluded": 12}；evidence_check={"pass": 10, "failed": 2}；synthesis_check={"pass": 12}；专家计时和=0.862s/等待=0.000s。
- `D vLLM 并发4 + Prefix Cache 关（同并发对照）`：调用序列 {"probe -> trufor": 9, "trufor -> probe -> pim": 1, "probe -> trufor -> pim": 1, "trufor": 1}；halting={"model_concluded": 11, "budget_exhausted": 1}；evidence_check={"pass": 11, "failed": 1}；synthesis_check={"pass": 12}；专家计时和=0.716s/等待=0.526s。
- `D vLLM 并发4 + Prefix Cache 开（速度最佳主配置）`：调用序列 {"probe -> trufor": 9, "trufor -> pim": 1, "trufor": 1, "probe -> trufor -> pim": 1}；halting={"model_concluded": 12}；evidence_check={"pass": 12}；synthesis_check={"pass": 12}；专家计时和=0.687s/等待=0.000s。
- `D vLLM 并发4 + Prefix Cache 开 + 真实在线专家`：调用序列 {"probe -> trufor": 9, "trufor": 2, "probe -> trufor -> pim": 1}；halting={"model_concluded": 12}；evidence_check={"pass": 11, "failed": 1}；synthesis_check={"pass": 12}；专家计时和=130.587s/等待=106.373s。
- `D vLLM 并发6 + Prefix Cache 开`：调用序列 {"probe -> trufor": 10, "trufor": 2}；halting={"model_concluded": 12}；evidence_check={"pass": 10, "failed": 2}；synthesis_check={"pass": 12}；专家计时和=0.721s/等待=0.255s。

- vLLM 组出现少量 `evidence_check_status=failed`（c2 2张、c4_off 1张、real 1张、c6 2张），原因均为并发数值漂移下模型结案文字中的**表述缺陷**（如把 TruFor 候选 c1 的 reliability 0.396 误归到 c2/c3、把 0.53 等证据数值写成规则阈值、或引用未执行的 PIM 假设结果），而非专家测量/输入/证据链错误；所有组 `synthesis_status=completed` 12/12、`synthesis_check=pass` 12/12、冻结字段保持12/12、证据链保持12/12、0 预算耗尽、0 推理失败。

## 6. 逐图行为变化与输入/证据一致性（相对 A 原始串行）

| 组 | 任意行为字段变化 | 总体标签 | 局部标签 | bbox | 专家顺序 | 专家次数 | 模型轮次 | 首工具 | synthesis状态 | raw完全一致 |
|---|---|---|---|---|---|---|---|---|---|---|
| B Transformers 并发4（复用§14.157） | 7 | 1 | 3 | 2 | 3 | 2 | 7 | 1 | 0 | 0/12 |
| C Transformers 单流 + Prefix Cache | 7 | 2 | 5 | 2 | 3 | 3 | 5 | 0 | 0 | 0/12 |
| D vLLM 并发2 + Prefix Cache 开 | 10 | 0 | 6 | 2 | 4 | 3 | 6 | 2 | 0 | 0/12 |
| D vLLM 并发4 + Prefix Cache 关（同并发对照） | 10 | 0 | 4 | 2 | 3 | 2 | 7 | 1 | 0 | 0/12 |
| D vLLM 并发4 + Prefix Cache 开（速度最佳主配置） | 10 | 0 | 5 | 1 | 3 | 3 | 9 | 1 | 0 | 0/12 |
| D vLLM 并发4 + Prefix Cache 开 + 真实在线专家 | 8 | 1 | 5 | 2 | 3 | 3 | 7 | 1 | 0 | 0/12 |
| D vLLM 并发6 + Prefix Cache 开 | 10 | 0 | 3 | 1 | 2 | 2 | 8 | 1 | 0 | 0/12 |

- `B Transformers 并发4（复用§14.157）` 总体改判：[{"sample_id": "mnw__Real__DIV2K_valid_HR__0824__q95", "truth": "Real", "base": "Real", "opt": "Fake", "change_class": "correct_to_error"}]
- `B Transformers 并发4（复用§14.157）` 局部改判：[{"sample_id": "genimage__SD15__836_sdv5_00039__q95", "truth": "Not tampered", "base": "Not tampered", "opt": "Uncertain", "change_class": "correct_to_abstain"}, {"sample_id": "mnw__Real__DIV2K_valid_HR__0824__q95", "truth": "Not tampered", "base": "Uncertain", "opt": "Tampered", "change_class": "abstain_to_error"}, {"sample_id": "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95", "truth": "Not tampered", "base": "Not tampered", "opt": "Uncertain", "change_class": "correct_to_abstain"}]
- `C Transformers 单流 + Prefix Cache` 总体改判：[{"sample_id": "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95", "truth": "Fake", "base": "Fake", "opt": "Uncertain", "change_class": "correct_to_abstain"}, {"sample_id": "autosplice__51724__authentic", "truth": "Real", "base": "Uncertain", "opt": "Fake", "change_class": "abstain_to_error"}]
- `C Transformers 单流 + Prefix Cache` 局部改判：[{"sample_id": "genimage__SD15__836_sdv5_00039__q95", "truth": "Not tampered", "base": "Not tampered", "opt": "Tampered", "change_class": "correct_to_error"}, {"sample_id": "mnw__Real__DIV2K_valid_HR__0824__q95", "truth": "Not tampered", "base": "Uncertain", "opt": "Not tampered", "change_class": "abstain_to_correct"}, {"sample_id": "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95", "truth": "Not tampered", "base": "Not tampered", "opt": "Uncertain", "change_class": "correct_to_abstain"}, {"sample_id": "autosplice__51724__authentic", "truth": "Not tampered", "base": "Uncertain", "opt": "Tampered", "change_class": "abstain_to_error"}, {"sample_id": "eb_gen_026_bird__original", "truth": "Not tampered", "base": "Uncertain", "opt": "Not tampered", "change_class": "abstain_to_correct"}]
- `D vLLM 并发2 + Prefix Cache 开` 局部改判：[{"sample_id": "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95", "truth": "Not tampered", "base": "Not tampered", "opt": "Uncertain", "change_class": "correct_to_abstain"}, {"sample_id": "mnw__Real__DIV2K_valid_HR__0824__q95", "truth": "Not tampered", "base": "Uncertain", "opt": "Not tampered", "change_class": "abstain_to_correct"}, {"sample_id": "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95", "truth": "Not tampered", "base": "Not tampered", "opt": "Tampered", "change_class": "correct_to_error"}, {"sample_id": "eb_gen_045_letter_style_outdoor__original", "truth": "Not tampered", "base": "Not tampered", "opt": "Uncertain", "change_class": "correct_to_abstain"}, {"sample_id": "eb_gen_026_bird__original", "truth": "Not tampered", "base": "Uncertain", "opt": "Not tampered", "change_class": "abstain_to_correct"}, {"sample_id": "eb_gen_026_bird__edited", "truth": "Tampered", "base": "Tampered", "opt": "Uncertain", "change_class": "correct_to_abstain"}]
- `D vLLM 并发4 + Prefix Cache 关（同并发对照）` 局部改判：[{"sample_id": "mnw__Real__DIV2K_valid_HR__0824__q95", "truth": "Not tampered", "base": "Uncertain", "opt": "Not tampered", "change_class": "abstain_to_correct"}, {"sample_id": "autosplice__44747__edited", "truth": "Tampered", "base": "Tampered", "opt": "Uncertain", "change_class": "correct_to_abstain"}, {"sample_id": "eb_gen_026_bird__original", "truth": "Not tampered", "base": "Uncertain", "opt": "Not tampered", "change_class": "abstain_to_correct"}, {"sample_id": "eb_gen_026_bird__edited", "truth": "Tampered", "base": "Tampered", "opt": "Not tampered", "change_class": "correct_to_error"}]
- `D vLLM 并发4 + Prefix Cache 开（速度最佳主配置）` 局部改判：[{"sample_id": "genimage__SD15__836_sdv5_00039__q95", "truth": "Not tampered", "base": "Not tampered", "opt": "Uncertain", "change_class": "correct_to_abstain"}, {"sample_id": "mnw__Real__DIV2K_valid_HR__0824__q95", "truth": "Not tampered", "base": "Uncertain", "opt": "Not tampered", "change_class": "abstain_to_correct"}, {"sample_id": "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95", "truth": "Not tampered", "base": "Not tampered", "opt": "Uncertain", "change_class": "correct_to_abstain"}, {"sample_id": "eb_gen_026_bird__original", "truth": "Not tampered", "base": "Uncertain", "opt": "Not tampered", "change_class": "abstain_to_correct"}, {"sample_id": "eb_gen_026_bird__edited", "truth": "Tampered", "base": "Tampered", "opt": "Not tampered", "change_class": "correct_to_error"}]
- `D vLLM 并发4 + Prefix Cache 开 + 真实在线专家` 总体改判：[{"sample_id": "autosplice__51724__authentic", "truth": "Real", "base": "Uncertain", "opt": "Fake", "change_class": "abstain_to_error"}]
- `D vLLM 并发4 + Prefix Cache 开 + 真实在线专家` 局部改判：[{"sample_id": "genimage__SD15__836_sdv5_00039__q95", "truth": "Not tampered", "base": "Not tampered", "opt": "Tampered", "change_class": "correct_to_error"}, {"sample_id": "mnw__Real__DIV2K_valid_HR__0824__q95", "truth": "Not tampered", "base": "Uncertain", "opt": "Not tampered", "change_class": "abstain_to_correct"}, {"sample_id": "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95", "truth": "Not tampered", "base": "Not tampered", "opt": "Uncertain", "change_class": "correct_to_abstain"}, {"sample_id": "autosplice__51724__authentic", "truth": "Not tampered", "base": "Uncertain", "opt": "Tampered", "change_class": "abstain_to_error"}, {"sample_id": "eb_gen_026_bird__original", "truth": "Not tampered", "base": "Uncertain", "opt": "Not tampered", "change_class": "abstain_to_correct"}]
- `D vLLM 并发6 + Prefix Cache 开` 局部改判：[{"sample_id": "genimage__SD15__836_sdv5_00039__q95", "truth": "Not tampered", "base": "Not tampered", "opt": "Tampered", "change_class": "correct_to_error"}, {"sample_id": "mnw__Real__DIV2K_valid_HR__0824__q95", "truth": "Not tampered", "base": "Uncertain", "opt": "Not tampered", "change_class": "abstain_to_correct"}, {"sample_id": "eb_gen_026_bird__original", "truth": "Not tampered", "base": "Uncertain", "opt": "Not tampered", "change_class": "abstain_to_correct"}]

| 组 | 首调prompt一致 | input_tokens一致 | image_tokens一致 | input_ids_sha一致 | pixel_sha一致 | grid_sha一致 | mm_type_sha一致 | 同工具证据一致/可比 | 输入不一致项数 | 工具集差异样本数 | vLLM prompt token T/F/unk |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B Transformers 并发4（复用§14.157） | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 0 | 2 | N/A |
| C Transformers 单流 + Prefix Cache | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 0 | 3 | N/A |
| D vLLM 并发2 + Prefix Cache 开 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 0 | 3 | 75/0/0 |
| D vLLM 并发4 + Prefix Cache 关（同并发对照） | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 0 | 2 | 79/0/0 |
| D vLLM 并发4 + Prefix Cache 开（速度最佳主配置） | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 0 | 3 | 68/0/0 |
| D vLLM 并发4 + Prefix Cache 开 + 真实在线专家 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 0 | 3 | 68/0/0 |
| D vLLM 并发6 + Prefix Cache 开 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 0 | 2 | 77/0/0 |

- 所有组首调 prompt 文本、input_tokens、image_tokens、附图数、input_ids SHA、pixel_values SHA、image_grid_thw SHA、mm_token_type_ids SHA 与 A 逐项 12/12 完全一致；vLLM 服务端 `prompt_tokens` 与实际本地 processor token 数逐调用完全相等（0 不一致、0 未知），且隔离 vLLM venv 中 transformers 4.57.6 processor 与正式环境 5.14.0 对同一图/提示输出完全相同的 input_ids/pixel_values SHA。说明不存在图像预处理/提示/视觉协议差异。
- 同工具证据链值（support 与 raw_metric）在 12/12 可比样本上 0 不一致；差异仅在模型路径选择导致调用工具集合不同（如额外调用 PIM、省略 PROBE），反映模型自主决策与数值轨迹漂移，不是专家测量变化。

### 6.1 vLLM greedy 并发轨迹敏感性（同一输入在5个匹配D组间的变化）

- 跨最终5个D配置（c2_on/c4_off/c4_on/c4_real/c6_on，temperature=0、同模型/输入/证据缓存），**11/12** 样本至少一个行为字段变化：`{"local": 7, "order": 5, "turns": 9, "calls": 5, "bboxes": 7, "truncated": 5, "verdict": 1}`（bbox计数含理由文字变化；仅坐标变化样本数见下）。说明即使 greedy，连续批处理组批形状/前缀块填充/注意力 kernel 数值路径也会改变极少数 greedy token 选择，随后沿协议轨迹放大。

| 样本 | 变化字段(非bbox) | bbox变化 | verdict/local变化 |
|---|---|---|---|
| autosplice__44747__edited | local,order,turns,calls,truncated | bbox文字 | {"local": {"D_vllm_c2_pc_on": "Tampered", "D_vllm_c4_pc_off": "Uncertain", "D_vllm_c4_pc_on": "Tampered", "D_vllm_c4_pc_on_real_experts": "Tampered", "D_vllm_c6_pc_on": "Tampered"}} |
| autosplice__51724__authentic | verdict,local,order,turns,calls,truncated | bbox文字 | {"verdict": {"D_vllm_c2_pc_on": "Uncertain", "D_vllm_c4_pc_off": "Uncertain", "D_vllm_c4_pc_on": "Uncertain", "D_vllm_c4_pc_on_real_experts": "Fake", "D_vllm_c6_pc_on": "Uncertain"}, "local": {"D_vllm_c2_pc_on": "Uncertain", "D_vllm_c4_pc_off": "Uncertain", "D_vllm_c4_pc_on": "Uncertain", "D_vllm_c4_pc_on_real_experts": "Tampered", "D_vllm_c6_pc_on": "Uncertain"}} |
| columbia__canonxt_kodakdcs330_sub_11__edited | - | bbox文字 | {} |
| columbia__canonxt_kodakdcs330_sub_19__authentic | turns | - | {} |
| eb_gen_016_letter_style_real__edited | turns,truncated | bbox文字 | {} |
| eb_gen_026_bird__edited | local | bbox文字 | {"local": {"D_vllm_c2_pc_on": "Uncertain", "D_vllm_c4_pc_off": "Not tampered", "D_vllm_c4_pc_on": "Not tampered", "D_vllm_c4_pc_on_real_experts": "Tampered", "D_vllm_c6_pc_on": "Tampered"}} |
| eb_gen_026_bird__original | order,turns,calls | - | {} |
| eb_gen_045_letter_style_outdoor__original | local,turns,truncated | - | {"local": {"D_vllm_c2_pc_on": "Uncertain", "D_vllm_c4_pc_off": "Not tampered", "D_vllm_c4_pc_on": "Not tampered", "D_vllm_c4_pc_on_real_experts": "Not tampered", "D_vllm_c6_pc_on": "Not tampered"}} |
| genimage__Real__3aac7d1b-aa49-41c3-8c3 | local,order,turns,calls | - | {"local": {"D_vllm_c2_pc_on": "Uncertain", "D_vllm_c4_pc_off": "Not tampered", "D_vllm_c4_pc_on": "Not tampered", "D_vllm_c4_pc_on_real_experts": "Not tampered", "D_vllm_c6_pc_on": "Not tampered"}} |
| genimage__SD15__836_sdv5_00039 | local,turns | bbox文字 | {"local": {"D_vllm_c2_pc_on": "Not tampered", "D_vllm_c4_pc_off": "Not tampered", "D_vllm_c4_pc_on": "Uncertain", "D_vllm_c4_pc_on_real_experts": "Tampered", "D_vllm_c6_pc_on": "Tampered"}} |
| mnw__Fake__Adobe_Firefly_v4 | local,order,turns,calls,truncated | bbox文字 | {"local": {"D_vllm_c2_pc_on": "Tampered", "D_vllm_c4_pc_off": "Not tampered", "D_vllm_c4_pc_on": "Uncertain", "D_vllm_c4_pc_on_real_experts": "Uncertain", "D_vllm_c6_pc_on": "Not tampered"}} |


## 7. 结论：明确回答七个问题

1. **瓶颈在哪里**：A 组墙钟 916.3s 中，decode 780.2s（85.15%）、prefill/TTFT 96.5s（10.53%）、独立 synthesis 阶段 93.0s（10.15%）、视觉 15.4s（1.68%）、processor 12.0s（1.31%）、控制器/专家/间隔残差 26.5s（2.90%）。**主瓶颈是多会话 decode 并行（连续批处理），其次才是重复 prefill/长上下文与 synthesis。**
2. **Prefix Cache 可复用多少、独立收益如何**：精确调查总输入 975,135 tokens 中安全前缀可复用 677,835（**0.6951**；非首调 **0.8003**），跨会话安全系统提示 **9535** tokens；调查附图 139 次、唯一图 62 张（冗余77次）。Transformers 会话内前缀缓存 C 组实际命中 0.6407（非首调 0.7206），TTFT/prefill 降低但单流 decode 占主导且数值漂移增加轨迹长度，C 总墙钟 1007.3s（0.910×，未加速）。vLLM 侧独立开关同并发对照：c4 on vs c4 off，缓存命中 **0.7273**（服务端 hits/queries 0.7273，首调跨会话复用 104,720 tokens），服务端 prefill 总时间 57.6s vs 181.5s，TTFT均值 1.333s vs 2.768s，服务墙钟 257.8s vs 469.6s（**1.822× 独立收益**；墙钟含轨迹/输出长度差异，prefill/TTFT 是更干净的缓存收益指标）。
3. **vLLM / 连续批处理收益**：
   - `D vLLM 并发2 + Prefix Cache 开`：总墙钟 507.3s（服务 463.1s + 启动 44.1s），相对 A 串行 **1.806×**（服务墙钟 **1.978×**），相对 B Transformers c4 **1.633×**；吞吐 85.2 图/h，输出 68.39 tok/s(总墙钟)，单请求 decode 41.76 tok/s，TTFT均值 1.029s，GPU util均值 89.3%，显存峰值 39225MB，抢占 0.0。
   - `D vLLM 并发4 + Prefix Cache 关（同并发对照）`：总墙钟 513.8s（服务 469.6s + 启动 44.1s），相对 A 串行 **1.783×**（服务墙钟 **1.951×**），相对 B Transformers c4 **1.612×**；吞吐 84.1 图/h，输出 73.21 tok/s(总墙钟)，单请求 decode 26.64 tok/s，TTFT均值 2.768s，GPU util均值 91.8%，显存峰值 39199MB，抢占 0.0。
   - `D vLLM 并发4 + Prefix Cache 开（速度最佳主配置）`：总墙钟 302.0s（服务 257.8s + 启动 44.1s），相对 A 串行 **3.034×**（服务墙钟 **3.554×**），相对 B Transformers c4 **2.743×**；吞吐 143.1 图/h，输出 90.66 tok/s(总墙钟)，单请求 decode 33.99 tok/s，TTFT均值 1.333s，GPU util均值 86.0%，显存峰值 39279MB，抢占 0.0。
   - `D vLLM 并发4 + Prefix Cache 开 + 真实在线专家`：总墙钟 364.6s（服务 322.4s + 启动 42.1s），相对 A 串行 **2.513×**（服务墙钟 **2.842×**），相对 B Transformers c4 **2.272×**；吞吐 118.5 图/h，输出 76.68 tok/s(总墙钟)，单请求 decode 36.40 tok/s，TTFT均值 1.567s，GPU util均值 76.0%，显存峰值 48748MB，抢占 0.0。
   - `D vLLM 并发6 + Prefix Cache 开`：总墙钟 327.8s（服务 285.7s + 启动 42.1s），相对 A 串行 **2.795×**（服务墙钟 **3.207×**），相对 B Transformers c4 **2.527×**；吞吐 131.8 图/h，输出 120.23 tok/s(总墙钟)，单请求 decode 31.83 tok/s，TTFT均值 1.368s，GPU util均值 86.9%，显存峰值 39159MB，抢占 0.0。
   - 并发曲线：c2 1.806×（服务 1.978×）→ c4 **3.034×（服务 3.554×）最优** → c6 2.795×（服务 3.207×，受数值轨迹漂移/长尾样本与高并发竞态影响反而回落）。
4. **最佳平衡配置**：速度最优为 `D_vllm_c4_pc_on`（vLLM 0.13.0、并发4、Prefix Cache 开、max_model_len=65536、max_num_batched_tokens=8192、gpu_memory_utilization=0.78、BF16/greedy）：**总墙钟加速 3.034×、服务墙钟 3.554×、143.1 图/h、摊销25.2s/图**；12图总体11/12与A相同，但局部8/12 vs 9/12、bbox IoU 0.4759 vs 0.6184（1张编辑图局部漏检且无bbox），且 evidence_check 12/12 通过。若要求12图定位指标不低于/优于A：`D_vllm_c6_pc_on` 局部10/12、bbox 0.6184 但总墙钟285.7s（2.80×）且样本长尾明显（Adobe 263.6s）；真实在线专家 `D_vllm_c4_pc_on_real_experts` 局部9/12、bbox 0.6184、总墙钟322.4s（2.51×）、显存峰值48.75GB（余量仅约0.4GB），更适合作为质量验证/保守配置。考虑到 greedy 轨迹在并发批次下非确定（5个D配置11/12样本有字段变化），推荐 **`D_vllm_c4_pc_on` 作为进入60图回归的主候选配置**，同时将 c6-on 与真实在线专家c4作为质量/资源对照。
5. **相对同卡原始串行的真实加速**：A 总墙钟 916.3s。按总墙钟（含一次性vLLM服务启动）：B 1.106×、C 0.910×、D c2 1.806×、D c4 off 1.783×、D c4 on **3.034×**、D c4 real 2.513×、D c6 on 2.795×。按服务墙钟（不计启动，用于大规模摊销参考）：D c2 1.978×、D c4 off 1.951×、D c4 on **3.554×**、D c4 real 2.842×、D c6 on 3.207×。
6. **200/1000图深判预计时间（基于12图实测摊销线性外推，估算非实测）**：
| 组 | 每图摊销s | 200图 分钟 | 1000图 分钟 | 200图 小时 | 1000图 小时 |
|---|---|---|---|---|---|
| A Transformers 原始串行（同GPU基线，复用§14.157） | 76.36 | 254.5 | 1272.6 | 4.24 | 21.21 |
| B Transformers 并发4（复用§14.157） | 69.03 | 230.1 | 1150.5 | 3.83 | 19.17 |
| C Transformers 单流 + Prefix Cache | 83.94 | 279.8 | 1399.0 | 4.66 | 23.32 |
| D vLLM 并发2 + Prefix Cache 开 | 42.27 | 140.9 | 704.6 | 2.35 | 11.74 |
| D vLLM 并发4 + Prefix Cache 关（同并发对照） | 42.81 | 142.7 | 713.5 | 2.38 | 11.89 |
| D vLLM 并发4 + Prefix Cache 开（速度最佳主配置） | 25.16 | 83.9 | 419.4 | 1.40 | 6.99 |
| D vLLM 并发4 + Prefix Cache 开 + 真实在线专家 | 30.38 | 101.3 | 506.3 | 1.69 | 8.44 |
| D vLLM 并发6 + Prefix Cache 开 | 27.32 | 91.1 | 455.3 | 1.52 | 7.59 |

   - 口径：摊销=总墙钟/12（vLLM含一次性启动；启动在更大批量中被摊薄，故大规模更接近服务墙钟口径）。200/1000图为线性估算：未实际运行；实际还会受数据集长度分布、在线专家真实耗时占比、并发长尾、显存KV/队列影响（真实在线专家组12图摊销30.4s/图已含23次未缓存专家调用）。
7. **是否值得进入60图完整行为回归**：**值得，且应先做60图回归再考虑200/1000或正式切换**。理由：vLLM c4-on 同卡达到约3.0×总墙钟/3.6×服务墙钟吞吐，但12图已观察到并发数值路径导致的局部标签/定位差异（局部正确8/12、bbox IoU 0.4759 vs A 9/12、0.6184；跨D运行11/12样本存在行为字段变化），c6-on局部10/12与真实在线专家c4局部9/12各有取舍；这些都不足以用12图定论。建议60图固定同一12样本扩展集、同缓存口径，对比A串行与D c4-on（并可加c6-on/真实专家），重点复核标签/局部定位/证据引用（evidence_check）/bbox IoU/合成一致性，必要时对vLLM并发做重复运行量化非确定性。

## 8. 人工复核与因果分析（§14.160）

### 8.1 环境、启动与可复现性里程碑

- 正式系统环境未修改（Python 3.12.3 / torch 2.5.1+cu124 / transformers 5.14.0）；vLLM 独立安装于 `/root/autodl-tmp/vllm_env_14160`（vllm 0.13.0，torch 2.9.0+cu128，transformers 4.57.6，约11GB）。安装曾因数据盘临时空间不足中断，改用 root 分区 TMPDIR 续装成功，临时 wheel/目录已清理；`vllm/model_executor/models/qwen3_vl.py` 存在，`vllm serve --help=all` 确认支持 `--enable/--no-enable-prefix-caching`、`--max-num-seqs`、`--max-num-batched-tokens`、`--limit-mm-per-prompt`、`--mm-processor-cache-gb`、`--gpu-memory-utilization`、`--max-model-len`、`--generation-config`、`--enable-prompt-tokens-details` 等。
- vLLM 服务端使用本地快照目录 `/root/autodl-tmp/models/Qwen3-VL-8B-Instruct/snapshots/0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`（与正式 Qwen3-VL-8B-Instruct `0c351dd0` 同一权重），避免 venv 中 transformers 4.57 以 repo id 访问 huggingface.co；`HF_HUB_OFFLINE=1`、`TRANSFORMERS_OFFLINE=1`、`VLLM_NO_USAGE_STATS=1`。
- CPU 对比验证：正式环境 transformers 5.14.0 与 vLLM venv transformers 4.57.6 对同一提示+原图生成完全相同的 `input_ids` SHA（`e408689480242faa`，长度9771，192个图像token，grid `[[1,24,32]]`）与 `pixel_values` SHA（`4051a4ab71b00d55`，shape `[768,1536]`，mean -0.367161，std 0.558656）。vLLM 服务端逐请求 `prompt_tokens` 与客户端本地 processor 完全一致（D组全部 68/75/79/77 次请求 match=True，0 false，0 unknown）。
- vLLM 服务启动约40–44s（模型加载3.4s/16.77GiB，torch.compile/捕获约25–33s）；本机 RTX4090（sm89）实际使用 FLASH_ATTN backend，Qwen3VLForConditionalGeneration。
- 统一服务参数（D组）：BF16，`--dtype bfloat16`，`temperature=0`/greedy（请求 top_p=1.0，服务端 `--generation-config vllm` 避免 HF generation_config 默认值覆盖；原模型 generation_config 的 temperature/top_p/top_k 不用于温度0贪心），`max_new_tokens=2048`（synthesis `max_tokens=1024`），`max_model_len=65536`，`max_num_batched_tokens=8192`，`limit-mm-per-prompt={"image":16}`，`mm_processor_cache_gb=4.0`，`gpu_memory_utilization=0.78`（真实在线专家运行降为0.70），`enable-prompt-tokens-details`；服务默认日志显示 block_size=16、prefix_caching_hash_algo=sha256。
- Smoke（`smoke/D_smoke_vllm_c1/`，最终带 prompt-token-details/generation-config vllm 的复测）：长多专家样本 `autosplice__51724__authentic`（3专家、基线6轮）+ 短样本 `autosplice__44747__edited`（4轮）。2/2、0失败，服务启动42.120s、服务墙钟77.203s、总墙钟119.323s，GPU峰值37,737MB；9次请求成功，prefix cache hits 68,320/98,940 tokens（69.05%），mm cache 15/23，preemptions 0；首次请求TTFT 4.57s（含冷启动/图编译预热），后续调用0.14–0.92s。长样本 vLLM 输出 Fake/Tampered、trufor/3轮（基线 Uncertain/Uncertain、trufor→pim→probe/6轮）；短样本 Fake/Tampered、probe→trufor/4轮（与基线同路径但文本不同），说明后端可用但数值轨迹敏感，因此按计划继续12图对照。
- 评测过程中发现 `max_model_len=40960` 会被并发数值漂移导致的合法更长轨迹拒绝（HTTP 400：`decoder prompt (length 42137) is longer than the maximum model length of 40960`）；模型原生 `text_config.max_position_embeddings=262144`，因此将 D 组统一提高到 `65536`（不改变提示/图像/token预算，只放开上下文上限；KV池仍为17.95GiB/130,720 tokens）。40960 的尝试（含1次400失败与重跑）保留在 `attempts/`，最终报告只使用统一65536的12/12完整组。

### 8.2 瓶颈与精确 token 复用结论

- A组（§14.157 原始串行，墙钟916.274s）精确重建60次调查调用（共975,135 tokens，均值16,252 tokens，最大35,131；processor 校验0错误）：相邻 safe prefix 复用677,835 tokens（69.51%；排除12冷启动80.03%）；total safe prefix与naive LCP相同（未遇图像半块）。跨会话首调公共安全系统前缀9,535 tokens；naive LCP 9,631因错误跨过不同图像但同image placeholder id的边界，不能直接复用。
- 图像附件139次、唯一图62张（77次冗余=55.4%）；图像token总数129,460，其中前缀内可复用66,643、新后缀62,817。视觉编码合计15.43s（1.68%墙钟），processor 12.01s（1.31%）。
- 墙钟分解：调查decode 702.37s+调查TTFT/prefill 83.47s+独立synthesis阶段92.99s（decode77.86s+prefill13.03s）+控制器/专家残差26.54s；总decode 780.23s（85.15%）、总prefill/TTFT96.50s（10.53%）、synthesis阶段10.15%。单流即使消除全部prefill理论加速上限仅1.118×；消除91.33%文本重复估算下也仅1.106×。因此加速核心必须是多会话decode并行/连续批处理，前缀缓存用于削减prefill/TTFT和显存重复视觉KV（可观测但不是主加速来源）。
- 旧“91.33%重复前缀”是估算口径错误继承：synthesis 72次调用的一次性计数把调查prev计算进去（synthesis repeat_est 289,244 > 其实际输入116,380），不能代表可安全复用的token比例；调查实际token前缀命中率69.51%（非首调80.03%）。

### 8.3 C组（Transformers 前缀缓存单流）复核

- 实现 `mllm/prefix_cache.py`：严格校验input_ids公共前缀、image block起止/grid_thw/pixel_values slice `torch.equal`，不允许跨过变化的图像或切半图像；suffix forward显式传位置编码/完整attention_mask，DynamicCache裁剪；每会话独立缓存；KV估算约144KiB/token（36层、8 KV头、128 head_dim、FP16/BF16 K+V）。
- C组12/12成功0失败，wall 1007.254s（0.91× A，慢9.9%），72次调用复用740,345/1,155,508 tokens（64.07%；非首调72.06%），重算415,163，新视觉块126，裁剪322,256 tokens，KV估算峰值6.522GB；视觉编码调用49次/10.43s（基线A 15.43s，C有缓存内已编码块不重编码）；总输入1,155,508 tokens、输出28,862（A 24,520），1次截断2048，1次格式重试，0失败；平均TTFT 1.44s（A 1.34s），decode均值35.95 tok/s。
- 行为：C整体总体10/12（A 11/12），局部9/12（同A），bbox IoU0.6184（同A），但局部FP2/8（SDV5、autosplice51724）vs A 0/8；总体改判2：Adobe Fake→Uncertain（correct→abstain）、autosplice51724 Uncertain→Fake（abstain→error）；局部改判5。所有首调输入哈希/证据与A完全一致，PIM额外调用为模型路径变化；失败在于数值路径差异（SDPA前缀K/V重新计算与缓存路径对齐差异，BF16下会改变greedy token；此前调试显示全量vs缓存suffix logits最大差约1.31），不是token/图像/位置编码错误。C说明：单流只做前缀缓存无法带来2–4×吞吐，且数值漂移会造成行为变化；不能把“缓存复用正确性”与“后端数值等价性”混为一谈。

### 8.4 D组（vLLM 连续批处理）复核与逐图因果

- 所有D组输入协议与证据无差异：首调prompt文本SHA、input_tokens、image_tokens、附图数、input_ids/pixel_values/image_grid_thw/mm_token_type_ids SHA 全部12/12与A一致；vLLM服务端prompt_tokens逐调用完全等于本地processor；12/12可比样本的同工具证据值（support/raw_metric）0不一致。差异只在模型自主调用集合（额外PIM/省略PROBE）和模型输出文本/轨迹。
- 关键样本逐一核对（A vs C/D；证据值见 trace）：
  - `genimage__Real__3aac7d1b...`（真Real/Not tampered）：probe=Real 0.001505、trufor=Uncertain 0.486399 在所有组完全相同。A/C/c4off/c4on/c6/real 得 Real/Not tampered；D c2 因额外调PIM且结案文字不同得 Real/Uncertain（局部correct→abstain）。不是缓存错误。
  - `genimage__SD15__836_sdv5_00039__q95`（真Fake/Not tampered）：probe=AI-generated 0.99997、trufor=Uncertain 0.111649 全部一致。A/c2/c4off Fake/Not tampered；C Fake/Tampered（局部correct→error）；D c4on Fake/Uncertain（局部correct→abstain）；D real/c6 Fake/Tampered（局部FP，且c6见bbox候选c1 [219,486,301,713]）；各组总体 verdict 均为 Fake，局部标签存在差异（C/real/c6 的局部 Tampered 为FP）。
  - `mnw__Real__DIV2K_valid_HR__0824__q95`（真Real/Not tampered）：probe=Real 0.000425、trufor=Uncertain 0.015751 全部一致。A局部Uncertain、B错误Fake/Tampered；C及所有D均纠正为Real/Not tampered（局部abstain→correct），B的误差来自Transformers并发批量数值路径。
  - `mnw__Fake__Adobe_Firefly_v4...`（真Fake/Not tampered）：probe=AI-generated 0.710623、trufor=Uncertain 0.140542 公共一致。A Fake/Not tampered；C Uncertain/Uncertain（整体abstain；多调PIM）；D c2 Fake/Tampered（PIM后局部FP）；D c4off Fake/Not tampered；D c4on Fake/Uncertain（局部abstain）；D real Fake/Uncertain（多调PIM，局部abstain）；D c6 Fake/Not tampered但发生2次截断、7轮、263.6s长尾（轨迹漂移使c4/c6墙钟受此样本拖累）。该样本也是c6/旧c4 40960 HTTP400的来源（长轨迹prompt42137）。
  - `autosplice__51724__authentic`（真Real/Not tampered；基线A Uncertain/Uncertain，严格总体算错）：证据 trufor=Uncertain 0.238065、probe=Real 0.41837、pim=Uncertain。A Uncertain/Uncertain（abstain→严格错）；C Fake/Tampered（abstain→error，且只调trufor）；D c2/c4off/c4on/c6 Uncertain/Uncertain（路径不同但总体仍严格错）；D real Fake/Tampered（局部/总体FP错误，只调trufor，evidence_check报告引用未执行PIM的假设结果失败）。说明同一输入在并发vLLM不同运行会走向不同标签，且C的Fake/Tampered不是缓存复用内容错误（首调输入/证据一致）。
  - `autosplice__44747__edited`（真Fake/Tampered）：证据probe=AI-generated 0.960379、trufor=Uncertain 0.997311。A/C/c2/c4on/c6/real Fake/Tampered（C/c6各有1次截断2048但最终正确，bbox相同）；D c4off Fake/Uncertain且丢bbox（局部correct→abstain，直接拉低c4off IoU）。
  - `eb_gen_026_bird__edited`（真Fake/Tampered）：证据probe=AI-generated 0.984098、trufor=Uncertain 0.377142。A/C Fake/Tampered并有bbox [63,0,1000,823]；D c2 Fake/Uncertain（无bbox）、D c4off/c4on Fake/Not tampered（局部漏检、无bbox）、D real/c6 Fake/Tampered且保留同bbox。该项是c4on局部TP3而非4、bbox IoU下降的主因。
  - `eb_gen_026_bird__original`（真Fake/Not tampered）：A/ B局部Uncertain；D组多改Not tampered（正确消歧），c4on额外调PIM（7轮）但总体Fake正确。
  - `columbia_sub_11_edited`（真Fake/Tampered）：A调probe→trufor，D各配置均只调trufor、2轮但结论Fake/Tampered、bbox完全一致；证据trufor相同（probe在A存在、D省略）；属于模型路径简化，非证据值差异。
  - 其余 `eb_gen_045_original`、`columbia_sub_19`、`eb_gen_016_edited` 总体/局部基本保持正确；D c2在eb045局部变Uncertain（correct→abstain），D c4off在eb016总体/局部仍正确但1次截断；输入/证据值一致。
- 汇总：A总体11/12、局部9/12、bbox .6184、mask .4936；C 10/9/.6184；B 10/7/.4759（复用§14.157）；D c2 11/7/.4759；D c4off 11/9/.2745（丢失两个真编辑bbox）；D c4on 11/8/.4759；D c4real 11/9/.6184；D c6 11/10/.6184（局部最优但1个未编辑FP SDV5、且轨迹/截断变长）。总体11/12的组仍把autosplice51724 Real判为Uncertain或Fake（严格口径计错），因此“总体正确相同”不代表逐图完全一致。
- vLLM greedy 非确定性：跨5个最终D配置（c2/c4off/c4on/c4real/c6on，temperature=0、同输入/证据/缓存口径），11/12样本出现至少一个行为字段变化：局部标签7、调用顺序5、轮次9、调用数5、bbox文本/坐标7（仅坐标变化5）、截断5、总体标签1。相同并发4的c4on与c4real（仅专家缓存/显存util不同）也出现局部/顺序差异（例如SDV5、autosplice51724等），说明连续批处理组批形状、prefix cache块由哪个请求填充以及FLASH_ATTN/SDPA数值差异会让极少token argmax翻转并沿协议放大；这不是prompt/图像/证据协议差异（首调哈希与证据值全一致），但意味着**正式策略若切换vLLM，必须把数值非确定性当作行为变化纳入回归**，不能只按单次12图判定。
- vLLM evidence_check失败（共6个样本-组：c2 Adobe、c2 columbia_sub19；c4off columbia_sub19；real autosplice51724；c6 Adobe、c6 columbia_sub19）：全部是模型结案文字引用瑕疵（TruFor候选reliability误归候选、把证据数值0.53/0.35%写成规则阈值、提及未执行的PIM假设结果），不是专家测量/工具输入/证据链值变化；所有组synthesis_status=completed 12/12、synthesis_check=pass 12/12、冻结字段保持12/12、证据链保持12/12、verdict_validation_failed=0、预算耗尽0、推理失败0。Protocol/format重试与截断主要出现在c2/c4off/c6与C（c4on/real为0），进一步体现模型轨迹漂移。

### 8.5 性能与资源复核

- 总墙钟/服务墙钟（A=916.274s）：B 828.341s（1.11×）；C 1007.254s（0.91×）；D c2 507.283/463.146s（1.81×/1.98×）；D c4off 513.758/469.644s（1.78×/1.95×）；D c4on 301.954/257.819s（**3.03×/3.55×**）；D c4real 364.564/322.439s（2.51×/2.84×）；D c6on 327.811/285.708s（2.80×/3.21×）。图/h(总墙钟)：A47.1，C42.9，c2 85.2，c4off84.1，c4on143.1，c4real118.5，c6on131.8；摊销s/图：c4on 25.16s（A76.36s）。
- Prefix Cache独立收益（同vLLM后端同并发4）：c4on vs c4off：命中72.73%（服务端769,200/1,057,587 tokens；首调跨会话复用104,720，非首调71.49%），prefill总和57.6s vs181.5s，服务端prefill速度18,349 vs6,875 tok/s，client TTFT均值1.33 vs2.77s（P95 5.04 vs6.56s），KV峰值56.7% vs80.6%，墙钟257.8 vs469.6s（1.82×）；但c4off轨迹更长（63轮/3截断/4重试/79请求 vs c4on 56轮/0截断/0重试/68请求），故墙钟差含轨迹差异，TTFT/prefill时间是更纯粹的缓存收益证据。Vllm首调跨会话复用（104,720 tokens）来自共享9,535 token系统前缀；mm_processor cache击中率约70–77%（如c4on 144/196）。
- 显存/KV：0.78 util时模型16.77GiB+KV17.95GiB（130,720 tokens），其余框架/图捕获约1–2GiB；运行峰值NVIDIA显存39.2–39.3GB。KV周期性日志峰值：c2 40.3%、c4on 56.7%、c6on 56.2%、c4off 80.6%（等待峰2）；运行并发最大分别2/4/6，等待在c2/c4on/c6均0；抢占0。真实在线专家运行降至0.70 util：KV14.16GiB/103,120 tokens，峰值KV使用73.6%、运行并发最大4、等待峰1–2（服务端queue均值0.108s），NVIDIA显存峰值**48,748MB**（仅比49,140MB总显存余约392MB），平均35,951MB，GPU util均值76.0%。真实专家23次调用全部cached=False（probe10/trufor12/pim1），专家累计耗时130.59s、锁等待106.37s；证明推理服务与全部真实专家可在48GB共存，但0.70仍需进一步降低/util余量或串行专家化以留安全边界，生产不宜按0.78直接跑真实专家。
- 200/1000图线性估算（总墙钟摊销，未实测）：c4on 200图≈83.9分钟/1.40h、1000图≈419.4分钟/6.99h；c6on 200≈91.1分钟/7.59h；c4real 200≈101.3分钟/8.44h；c4off 200≈142.7分钟/11.89h；A 200≈254.5分钟/21.2h、1000≈1273分钟/21.2h；C 200≈279.8分钟、1000≈23.3h。大规模下服务启动（40–44s）被摊薄，更接近服务墙钟口径；真实专家在线耗时与长尾会主导方差。

### 8.6 结论与建议/限制

- 最佳速度配置：`D_vllm_c4_pc_on`（并发4+Prefix Cache开，max_model_len65536，gpu util0.78，BF16/greedy）达到同卡原始串行的约3.03×总墙钟/3.55×服务墙钟，143图/h；但12图局部指标较A下降（局部正确8 vs9、bbox IoU .4759 vs .6184），且存在并发greedy轨迹非确定性。
- 质量更稳的候选：`D_vllm_c6_pc_on`局部10/12、bbox IoU .6184，但总墙钟285.7s（2.80×）且Adobe长尾263.6s；`D_vllm_c4_pc_on_real_experts`局部9/12、bbox .6184、总墙钟364.6s（2.51×）、显存峰值48.7GB，适合做在线专家共存验证而非当前速度首选。
- 建议进入**原60图完整行为回归**（先不改main/正式默认配置）：候选 c4on 为主，c6on/real c4 作质量与内存对照；固定max_model_len65536、同缓存口径，逐图审查标签/局部/bbox/调用路径/evidence_check/synthesis一致性，并至少重复一次并发运行以量化非确定性。60图通过前不建议把vLLM设为正式深判默认，也不建议直接扩大到200/1000图或合并到main。
- 限制：12图样本量小；每组主要单次运行（失败/旧尝试保留attempts）；vLLM服务端未暴露逐请求视觉编码耗时，只能用mm cache/vision-attach与客户端processor时间补充；VLLM prefix cache与连续批处理在48GB上对长上下文/并发组合敏感（显存/KV约130k tokens，真实专家需更低util）；当前仅完成12图阶段，按用户要求停止等待确认。

