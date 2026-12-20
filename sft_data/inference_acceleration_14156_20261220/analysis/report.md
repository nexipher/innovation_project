# §14.156 推理性能分析与加速报告（快判/深判 12 图代表样本）

- 分支 `codex/inference-acceleration`（从 origin/main `5b32d5cd` 新建）；保留 `codex/deep-investigation-state` 不合并。
- 目标：在不改模型权重/精度/提示/专家/阈值/图像/调查裁决与独立 synthesis 的前提下，测量当前 GPU 快判/深判性能并实现独立推理层的工程加速。
- 环境：NVIDIA vGPU-32GB, 32760 MiB, 32356 MiB, 4 MiB, 8.9；CUDA 12.4，PyTorch 2.5.1+cu124，Transformers 5.14.0，Python 3.12.3，cuDNN 90100；flash_attn=None，vllm=None；cgroup limit=96636764160。
- GPU 属性：NVIDIA vGPU-32GB，显存 32358.1 MiB，SM 80，L2 67108864。
- 模型固定 Qwen3-VL-8B-Instruct `0c351dd0`，BF16、greedy、non-thinking；fast max_new_tokens=1024，deep 调查 2048、独立 synthesis 1024；PROBE/TruFor/PIM 权重/阈值/缓存不变；JPEG-q95 原图与证据图内容不变。

## 1. 12 张代表样本

| sample_id | dataset | group | 总体真值 | 局部真值 | path |
|---|---|---|---|---|---|
| genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95 | GenImage | Real | Real | Not tampered | yes |
| genimage__SD15__836_sdv5_00039__q95 | GenImage | SD15 | Fake | Not tampered | yes |
| mnw__Real__DIV2K_valid_HR__0824__q95 | MNW | Real | Real | Not tampered | yes |
| mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95 | MNW | Adobe_Firefly_v4 | Fake | Not tampered | yes |
| autosplice__51724__authentic | AutoSplice | obvious | Real | Not tampered | yes |
| autosplice__44747__edited | AutoSplice | subtle | Fake | Tampered | yes |
| columbia__canonxt_kodakdcs330_sub_19__authentic | Columbia | subtle | Real | Not tampered | yes |
| columbia__canonxt_kodakdcs330_sub_11__edited | Columbia | subtle | Fake | Tampered | yes |
| eb_gen_045_letter_style_outdoor__original | EditBench | subtle | Fake | Not tampered | yes |
| eb_gen_026_bird__original | EditBench | mid | Fake | Not tampered | yes |
| eb_gen_026_bird__edited | EditBench | mid | Fake | Tampered | yes |
| eb_gen_016_letter_style_real__edited | EditBench | mid | Fake | Tampered | yes |

- 覆盖：GenImage 2、MNW 2、AutoSplice 2、Columbia 2、EditBench 4；Real 4 / Fake 8；edited 4 / unedited 8；历史深判路径含单专家（sub11 edited）、双专家、三专家；快判含单专家、双专家、三专家。

## 2. 性能基线（当前 GPU，原版 main 代码）

| 模式 | n | 失败 | 总墙钟s | 模型加载s | 单图均值s | P50 s | P95 s | 图/小时 | 输入token | 输出token | GPU decode tok/s | mean TTFT s | 峰值调用显存GB | GPU util均值% | 格式重试 | 截断 | 协议违规 | synthesis完成 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fast | 12 | 0 | 424.6 | 7.40 | 34.55 | 22.81 | 80.93 | 101.75 | 347358 | 7876 | 22.13 | 1.250 | 23.71 | 79.1 | 3 | 1 | 0 | N/A |
| deep | 12 | 0 | 1680.7 | 7.45 | 139.12 | 143.19 | 198.27 | 25.70 | 1247795 | 30338 | 20.91 | 2.398 | 27.51 | 90.4 | 1 | 1 | 0 | 12/12 |

### 2.1 分阶段耗时（基线，会话合计/墙钟占比）

| 模式 | MLLM调查调用合计s | MLLM synthesis调用合计s | GPU generate合计s | TTFT合计s | decode窗口s | vision编码s | message build s | processor s | chat template s | H2D s | decode text s | 专家查找/推理s | 控制器/证据/产物残差s | synthesis阶段s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fast | 407.3 | 0 | 402.2 | 46.2 | 355.9 | 8.1 | 0.000 | 4.817 | 0.051 | 0.194 | 0.008 | 0.174 | 14.5 | 0.0 |
| deep | 1495.5 | 153.8 | 1631.0 | 179.9 | 1451.1 | 28.9 | 0.000 | 17.216 | 0.062 | 0.744 | 0.024 | 0.404 | 25.8 | 153.8 |

- 说明：`generate_s` 含 prefill/TTFT 与 decode；`decode窗口 = generate_s - TTFT`；vision 编码包含在 TTFT 内；`MLLM调查调用合计` 为逐请求 elapsed 合计（串行基线下约等于 CPU+GPU 调用总时），`控制器/证据/产物残差` = 会话调查耗时合计 - MLLM 调查调用合计 - 专家计时合计，覆盖证据 token 化、artifact 渲染/保存、logger/序列化与控制器逻辑；基线未单独打点 `_build_messages`/图像文件读取，该部分计入调用/残差（优化版在 `message_build_s` 记录）。

### 2.2 调用与重复前缀规模

| 模式 | 调用数 | 调查调用 | synthesis调用 | mean输入token/调用 | mean输出token/调用 | 最大输入token | 最大输出token | mean附图数/调用 | 最大附图数 | mean系统提示token | 重复前缀token占比(加权) | 重复前缀token估计 | 总输入token | prefill约 tok/s | 总附图次数 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fast | 37 | 37 | 0 | 9388.1 | 212.9 | 21583 | 1024 | 1.65 | 6 | 6053.0 | 0.6208 | 215650 | 347358 | 7512.3 | 61 |
| deep | 75 | 63 | 12 | 16637.3 | 404.5 | 35477 | 2048 | 3.17 | 7 | 9526.0 | 0.9226 | 1151231 | 1247795 | 6937.5 | 238 |

## 3. 推理加速实现与配置（独立推理层）

- 新增 `mllm/perf_profile.py`（可选性能打点，不改变原推理序列）与 `mllm/inference_runtime.py`（共享权重后端 + 多会话并发 + 动态批量 HF generate + 线程安全专家代理 + 可选图像加载缓存）；原 `Qwen3VLClient`/`main.build_pipeline`/控制器/专家实现保持原路径可用，`--runtime baseline` 作为基准与回退。
- 优化版：一次加载一份 Qwen3VL 权重与 processor；每样本独立 `ForensicStateMachine`/会话客户端/Logger/证据链/预算，同一会话仍严格按模型动作顺序执行专家；后端将不同会话已准备好的同 max_new_tokens 请求在短窗口内聚合为批量 `generate`（左 padding + attention_mask + mm_token_type_ids，保留 BF16/greedy/non-thinking/原图与原证据图内容），并按可用显存动态缩小批量（KV 估算包含输入与完整生成预算；fast：KV×1.25、激活余量 5+1×(B-1) GiB；**deep 修复后：KV×1.35、激活余量 8.5+1.5×(B-1) GiB，且最大输入>20,000 不做多请求 batch**；批量异常捕获为无 traceback 错误字符串、先 gc/empty_cache 再逐成员单请求重试；专家通过线程安全代理共享现有缓存实例，使用快照保存/恢复每会话 TruFor `_last` / PIM `_last_map` 与 `last_artifact_layout`，避免跨会话 map 状态串扰；优化版默认关闭每样本 `gc.collect()+empty_cache()`（原版每样本清理）。
- **未填充 SDPA 优化**：实测 Transformers 5.14 在左 padding 批量下向 PyTorch SDPA 传入 4D bool `attention_mask`，会回退到慢核（微基准 decode 单层约 4.56 ms vs 无 mask 0.077–0.154 ms）。`mllm/inference_runtime.py` 在独立推理层内注册自定义 `sdpa` attention 接口：当收到 4D padding mask 时按行切出真实 token 后缀并调用 `attn_mask=None` 的 SDPA（prefill 用 `is_causal=True`，decode 用无 mask；GQA 走 `enable_gqa=True`），保持与 masked 参考数值等价（CPU 单测通过）；当无 padding（B=1 原版路径）时直接委托原始 `sdpa_attention_forward` 不变。该优化只在优化运行时启用，不修改 main 原文件。
- **真实专家在线口径**：`--real-experts` + 空 `--cache-dir` 关闭 PROBE 缓存，让优化版在线真实执行 PROBE/TruFor/PIM（用于和缓存命中口径分开报告）；不带该开关的对照使用既有 cache + 本轮真实 PROBE 落盘缓存。
- 未修改提示词、图像分辨率/内容、专家模型/阈值、max_new_tokens、轮次预算、证据格式、标签/定位逻辑；未量化模型。

## 4. 加速前后对照（12 图，同一 GPU/缓存口径）

| run | runtime | mode | 并发 | n | 失败 | 总墙钟s | 墙钟加速x | 墙钟/图s | 单图会话均值s(含排队) | P50 s | P95 s | 图/小时 | GPU decode tok/s | 峰值调用显存GB | GPU util% | GPU generate合计s | 重复前缀占比 | 平均batch | 与原版raw输出 | 行为变化样本数 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline_fast | baseline | fast | 1 | 12 | 0 | 424.6 | N/A | 35.38 | 34.55 | 22.81 | 80.93 | 101.75 | 22.13 | 23.71 | 79.1 | 402.2 | 0.621 | 1.00 | baseline |  |
| baseline_deep | baseline | deep | 1 | 12 | 0 | 1680.7 | N/A | 140.06 | 139.12 | 143.19 | 198.27 | 25.70 | 20.91 | 27.51 | 90.4 | 1631.0 | 0.923 | 1.00 | baseline |  |
| opt_deep_c1 | shared_batch | deep | 1 | 12 | 0 | 1678.9 | 1.00 | 139.91 | 139.28 | 142.83 | 198.23 | 25.73 | 20.84 | 27.51 | 90.4 | 1636.0 | 0.923 | 1.00 | 12/12 exact | 0 |
| opt_deep_c2 | shared_batch | deep | 2 | 12 | 0 | 1341.2 | 1.25 | 111.77 | 215.39 | 234.04 | 300.39 | 32.21 | 23.59 | 33.02 | 92.4 | 1306.6 | 0.913 | 1.51 | 0/12 exact | 7 |
| opt_deep_c4 | shared_batch | deep | 4 | 12 | 0 | 1422.3 | 1.18 | 118.53 | 425.27 | 451.64 | 533.28 | 30.37 | 22.88 | 27.51 | 92.7 | 1402.6 | 0.916 | 1.19 | 4/12 exact | 6 |
| opt_fast_c1 | shared_batch | fast | 1 | 12 | 0 | 415.1 | 1.02 | 34.59 | 33.97 | 22.40 | 79.63 | 104.07 | 22.54 | 23.71 | 80.6 | 395.5 | 0.621 | 1.00 | 12/12 exact | 0 |
| opt_fast_c2 | shared_batch | fast | 2 | 12 | 0 | 295.1 | 1.44 | 24.59 | 44.98 | 38.02 | 77.50 | 146.38 | 29.05 | 29.29 | 82.2 | 278.1 | 0.573 | 1.70 | 1/12 exact | 3 |
| opt_fast_c4 | shared_batch | fast | 4 | 12 | 0 | 253.1 | 1.68 | 21.09 | 75.14 | 65.16 | 136.05 | 170.67 | 35.97 | 28.81 | 89.7 | 240.2 | 0.602 | 2.50 | 1/12 exact | 5 |
| opt_fast_c4_real_experts | shared_batch | fast | 4 | 12 | 0 | 307.5 | 1.38 | 25.63 | 90.33 | 76.23 | 165.09 | 140.48 | 31.78 | 28.81 | 80.3 | 269.8 | 0.620 | 2.06 | 0/12 exact | 7 |

- 口径：`单图会话均值/P50/P95` 是每样本 `fsm.run` 端到端会话延迟（并发下包含排队/批次等待与同一 GPU 竞争，故 c2/c4 会话延迟反而高于 c1）；`墙钟/图`=`总墙钟/n` 才是多会话吞吐口径；`图/小时` 按总墙钟计算（含模型加载）。基线首样本包含懒加载，`单图会话均值` 对基线首样本扣除模型加载后统计，`总墙钟` 保留模型加载以与优化版同口径。
- 显存口径注：`opt_deep_c2` 运行于显存安全修复前的激进余量（峰值调用显存 33.02GB，接近 32GB 卡上限、0 failures 但余量极小）；`opt_deep_c4` 为修复后保守余量重跑（峰值 27.51GB、0 failures）。因此深判墙钟吞吐1.25x（c2激进）/1.18x（c4保守，推荐基准）；不要把 c2 的 33GB 配置当作稳定32GB推荐配置。

### 4.0 分阶段耗时与节省（各 run）

| run | mode | 并发 | GPU generate合计s | TTFT合计s | decode窗口s | vision s | processor s | message build s | 专家计时s | 控制器/证据残差s | synthesis阶段s | generate相对基线x | 排队等待合计s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline_fast | fast | 1 | 402.2 | 46.2 | 355.9 | 8.06 | 4.82 | 0.000 | 0.174 | 14.5 | 0.0 | 1.00 | 0.00 |
| baseline_deep | deep | 1 | 1631.0 | 179.9 | 1451.1 | 28.86 | 17.22 | 0.000 | 0.404 | 25.8 | 153.8 | 1.00 | 0.00 |
| opt_deep_c1 | deep | 1 | 1636.0 | 180.0 | 1456.0 | 28.82 | 17.36 | 1.480 | 0.421 | 16.5 | 154.8 | 1.00 | 0.00 |
| opt_deep_c2 | deep | 2 | 1306.6 | 191.1 | 1115.5 | 26.87 | 20.05 | 1.480 | 0.502 | 17.7 | 268.3 | 1.25 | 355.24 |
| opt_deep_c4 | deep | 4 | 1402.6 | 161.9 | 1240.7 | 27.21 | 18.81 | 1.655 | 0.571 | 16.1 | 779.7 | 1.16 | 3464.33 |
| opt_fast_c1 | fast | 1 | 395.5 | 46.2 | 349.4 | 8.04 | 4.86 | 0.843 | 0.173 | 6.8 | 0.0 | 1.02 | 0.00 |
| opt_fast_c2 | fast | 2 | 278.1 | 44.2 | 233.9 | 6.43 | 5.42 | 0.969 | 0.264 | 7.5 | 0.0 | 1.45 | 38.88 |
| opt_fast_c4 | fast | 4 | 240.2 | 53.2 | 187.1 | 7.55 | 7.41 | 1.246 | 0.254 | 7.5 | 0.0 | 1.67 | 226.12 |
| opt_fast_c4_real_experts | fast | 4 | 269.8 | 52.9 | 216.9 | 7.35 | 8.83 | 1.290 | 55.048 | 65.6 | 0.0 | 1.49 | 330.18 |

- 阶段节省说明：`GPU generate合计s` 为按 batch 事件/调用求和的实际模型 generate 时间；优化版将不同会话请求聚合，generate 合计可低于串行会话合计（GPU 时间被多会话共享）；TTFT 合计在批量下按 batch 事件计一次，prefill/vision 不随批量摊销且 padding 可能增大；`session` 单图均值/墙钟才是端到端吞吐口径；`控制器/证据残差` 为估算值，并发下 CPU 残差与 GPU 生成部分重叠。

### 4.1 并发扩展与稳定性

| run | mode | 并发 | batch分布 | 显存缩批次数 | 单请求回退 | backend错误 | mean排队s | 墙钟加速x | 会话合计加速x | 峰值调用显存GB | GPU decode tok/s | GPU util% | 显存峰值MB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| opt_deep_c1 | deep | 1 | {"1": 75} | 0 | 0 | 0 | 0.0000 | 1.00 | 1.00 | 27.51 | 20.84 | 90.4 | 27566 |
| opt_deep_c2 | deep | 2 | {"2": 23, "1": 22} | 0 | 0 | 0 | 5.2241 | 1.25 | 0.65 | 33.02 | 23.59 | 92.4 | 32622 |
| opt_deep_c4 | deep | 4 | {"2": 11, "1": 48} | 34 | 0 | 0 | 49.4904 | 1.18 | 0.33 | 27.51 | 22.88 | 92.7 | 27404 |
| opt_fast_c1 | fast | 1 | {"1": 37} | 0 | 0 | 0 | 0.0000 | 1.02 | 1.02 | 23.71 | 22.54 | 80.6 | 23726 |
| opt_fast_c2 | fast | 2 | {"2": 14, "1": 6} | 0 | 0 | 0 | 1.1434 | 1.44 | 0.77 | 29.29 | 29.05 | 82.2 | 29506 |
| opt_fast_c4 | fast | 4 | {"4": 4, "3": 4, "1": 5, "2": 1} | 6 | 0 | 0 | 6.4606 | 1.68 | 0.46 | 28.81 | 35.97 | 89.7 | 28864 |
| opt_fast_c4_real_experts | fast | 4 | {"4": 1, "3": 8, "1": 9} | 6 | 0 | 0 | 8.9238 | 1.38 | 0.38 | 28.81 | 31.78 | 80.3 | 29219 |

- fast 并发扩展：c1: 墙钟415.1s/104.1图每小时/加速1.02x/峰值23.71GB/GPU util 80.6%/batch均值1.00/失败0；c2: 墙钟295.1s/146.4图每小时/加速1.44x/峰值29.29GB/GPU util 82.2%/batch均值1.70/失败0；c4: 墙钟253.1s/170.7图每小时/加速1.68x/峰值28.81GB/GPU util 89.7%/batch均值2.50/失败0。
- deep 并发扩展：c1: 墙钟1678.9s/25.7图每小时/加速1.00x/峰值27.51GB/GPU util 90.4%/batch均值1.00/失败0；c2: 墙钟1341.2s/32.2图每小时/加速1.25x/峰值33.02GB/GPU util 92.4%/batch均值1.51/失败0；c4: 墙钟1422.3s/30.4图每小时/加速1.18x/峰值27.51GB/GPU util 92.7%/batch均值1.19/失败0。
- 统计注：`fast_c4`（以及修正前启动的运行）中 `memory_reduced_batches` 会把同一待处理组拆分后的剩余批次重复计入，该 6 次不等于 6 次显存缩批；`fast_c1/c2` 无多批拆分故为 0；`deep_c2/c4` 运行使用修正后的统计（按当前剩余组计数）。稳定性以 failures=0、backend errors=0、single_fallbacks=0 与实测显存峰值为准。

### 4.1.1 运行错误与修复记录：deep_c4 首跑 OOM

- **错误事实**：deep_c4 首次运行（12:08 前启动，旧显存安全参数）在约 532s 时发生首例 `OutOfMemoryError`，最终 records=2、failures=10、墙钟 541.1s；首例 SD15/Adobe 在长上下文 batch 生成中尝试分配 472–516MiB 失败（已分配约30.5GiB、空闲约0.46GiB），随后其异常 traceback 仍持有失败 batch 的 GPU 张量，且重试在 except 块内进行、未先 gc/empty_cache，导致其余样本在0.4–0.7s连锁 OOM。原始失败目录归档于 `failed_runs/deep_c4_pre_fix/`。
- **修复与重跑结果**：深判显存安全参数改为 KV×1.35、激活余量 8.5+1.5×(B−1) GiB，并限制最大输入>20,000 不做多请求 batch；异常改为返回纯错误字符串、释放 traceback 后 gc/empty_cache 再单请求重试。重跑 deep_c4 records=12、failures=0、墙钟 1422.3s（加速 1.18x）、峰值调用显存 27.51GB、batch分布 {"2": 11, "1": 48}、0 failures/0 backend errors；说明32GB卡上深判批处理对显存余量极敏感，必须使用保守显存安全与异常回退。
### 4.2 行为一致性（原版 vs 优化版）

- `opt_deep_c1`（deep）：完全一致 raw 输出样本 12/12，行为变化样本 0 个。
- `opt_deep_c2`（deep）：完全一致 raw 输出样本 0/12，行为变化样本 7 个。
  - 另有 5 个样本存在 raw 文本差异，但解析后的 verdict/local/专家调用顺序/次数/轮次/bbox 未变；逐样本首次字符偏移见 `per_image_comparison.*` 与 `summary.json`。
  - `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`：differences={"verdict": {"base": "Uncertain", "opt": "Real"}, "local_manipulation": {"base": "Uncertain", "opt": "Not tampered"}, "executed_order": {"base": ["probe", "trufor", "pim"], "opt": ["probe", "trufor"]}, "expert_calls": {"base": 3, "opt": 2}, "model_turns": {"base": 7, "opt": 5}}；首次 raw 分歧 call#0 turn=1 attempt=0 normal（base/opt tokens=219/229；first_char_offset=159）。
    - base@diff: `'旋桨和机身细节清晰可见，周围有植被和树根。整体画面色彩饱和，光影效果强烈，具有高动态范围（HDR）的视觉特征。图像边缘和背景中存在轻微的雾气或薄云，增强了景深感。\nSuspected Anomalies: 无明显可见的压缩块、传感器噪声或人为添加的痕迹。无人机的结构和背景环境看起来自然，但整体画面的光影和色彩处理过于理想化，可能暗示后期处理或AI生成。\nTo'`
    - opt@diff:  `'旋桨和机身细节清晰可见，周围有植被和树根。整体画面色彩饱和，光影效果强烈，具有高动态范围（HDR）的视觉特征。图像边缘和纹理看起来非常自然，没有明显的合成痕迹或异常噪点。\nSuspected Anomalies: 无明显异常。无人机的结构和周围环境的纹理、光影过渡自然，未发现明显的拼接、重绘或替换痕迹。背景中的峡谷和天空与前景的无人机和植被在景深和光照上保持'`
  - `genimage__SD15__836_sdv5_00039__q95`：differences={"local_manipulation": {"base": "Tampered", "opt": "Not tampered"}, "executed_order": {"base": ["probe", "trufor", "pim"], "opt": ["probe", "trufor"]}, "expert_calls": {"base": 3, "opt": 2}, "suspicious_bboxes": {"base": [[219, 486, 301, 713], [227, 898, 262, 943]], "opt": []}}；首次 raw 分歧 call#0 turn=1 attempt=0 normal（base/opt tokens=188/176；first_char_offset=311）。
    - base@diff: `'robe></call_probe> —— 首先判断整图是否为AI生成或真实拍摄，因为图像整体视觉上较为自然，但局部细节（如镜腿装饰）可能存疑，需先获取全局真伪判断。\n</planning>\n<call_probe></call_probe>'`
    - opt@diff:  `'robe></call_probe> —— 首先判断整图是否为AI生成或真实拍摄，因为图像整体视觉上较为自然，但局部细节模糊可能暗示生成痕迹。\n</planning>\n<call_probe></call_probe>'`
  - `autosplice__51724__authentic`：differences={"verdict": {"base": "Uncertain", "opt": "Fake"}, "local_manipulation": {"base": "Uncertain", "opt": "Tampered"}, "executed_order": {"base": ["trufor", "pim"], "opt": ["trufor"]}, "expert_calls": {"base": 2, "opt": 1}, "model_turns": {"base": 5, "opt": 3}, "suspicious_bboxes": {"base": [], "opt": [[141, 327, 547, 620]]}}；首次 raw 分歧 call#0 turn=1 attempt=0 normal（base/opt tokens=296/335；first_char_offset=159）。
    - base@diff: `'出一个清晰的、色彩鲜艳的卡通图像（类似游戏画面，包含绿色草地、紫色生物）。镜片反射的图像与真实环境（如背景、人物面部）在光学上存在明显不匹配，反射内容具有明显的数字渲染特征。镜片本身在真实世界中应反射周围环境，但此处反射内容为独立的、非环境相关的图像，这在物理上是不自然的。图像整体分辨率较低，存在轻微模糊和噪点，但反射区域的图像细节清晰，与主体面部的模糊形成'`
    - opt@diff:  `'出一个清晰的、色彩鲜艳的卡通图像（类似游戏画面，包含绿色草地、紫色生物）。镜片反射的图像与真实环境（如背景、人物面部）在纹理和边缘上存在明显不匹配，反射图像的边界锐利、色彩饱和度高，与真实环境的柔和过渡和自然光影不符。镜片本身在真实世界中应呈现环境反射，但此处反射内容为完全虚构的卡通场景，且与镜片形状和角度不完全吻合，存在明显的“镜像错位”或“内容替换”嫌疑'`
  - `columbia__canonxt_kodakdcs330_sub_19__authentic`：differences={"local_manipulation": {"base": "Uncertain", "opt": "Not tampered"}, "executed_order": {"base": ["probe", "trufor", "pim"], "opt": ["probe", "trufor"]}, "expert_calls": {"base": 3, "opt": 2}}；首次 raw 分歧 call#0 turn=1 attempt=0 normal（base/opt tokens=186/179；first_char_offset=99）。
    - base@diff: `'l Observation: 图像前景为红砖墙与灰色石质挡板，中景为绿色草坪与杂草，左侧有黑色立柱及部分指示牌（可见箭头与字母“CE”）。整体色调偏冷，光线柔和，似为傍晚或阴天拍摄。画面边缘有轻微模糊，但无明显合成痕迹或异常纹理。\nSuspected Anomalies: 无明显可见的局部编辑痕迹（如添加/删除区域、不自然的边缘或纹理断裂）。图像整体呈现自然'`
    - opt@diff:  `'l Observation: 图像前景为红砖墙与灰色石质挡板，中景为绿色草坪与杂草，左侧有黑色立柱及部分指示牌（可见箭头和字母“CE”）。整体色调偏冷，光线柔和，似为傍晚或阴天拍摄。画面边缘有轻微模糊，但无明显压缩块、噪点或合成痕迹。\nSuspected Anomalies: 无明显异常；图像结构自然，纹理连续，边缘过渡平滑，未见明显拼接或生成痕迹。\nToo'`
  - `eb_gen_045_letter_style_outdoor__original`：differences={"model_turns": {"base": 5, "opt": 6}}；首次 raw 分歧 call#0 turn=1 attempt=0 normal（base/opt tokens=151/164；first_char_offset=244）。
    - base@diff: `'迹。\nTool Target & Hypothesis: <call_probe></call_probe> —— 首先进行整图真伪判断，以确定图像整体是否为AI生成或真实拍摄。\n</planning>\n<call_probe></call_probe>'`
    - opt@diff:  `'迹。\nTool Target & Hypothesis: <call_probe></call_probe> —— 首先使用全局真伪检测工具判断整张图像是否为AI生成或存在整体伪造嫌疑，因为图像整体看起来真实，但需通过工具验证。\n</planning>\n<call_probe></call_probe>'`
  - `eb_gen_026_bird__original`：differences={"executed_order": {"base": ["probe", "trufor", "pim"], "opt": ["probe", "trufor"]}, "expert_calls": {"base": 3, "opt": 2}, "model_turns": {"base": 7, "opt": 5}}；首次 raw 分歧 call#0 turn=1 attempt=0 normal（base/opt tokens=281/260；first_char_offset=69）。
    - base@diff: `'>\nSuspected Region: none\nVisual Observation: 图像展示了一个水下珊瑚礁场景，背景为蓝色海水，前景和中景有多种形态的珊瑚。画面中央有一个醒目的黄色鸟类生物，其形态具有鸟类的特征（如翅膀、喙、尾羽），但明显处于水下环境中，这在生物学上是不自然的。该生物的羽毛纹理光滑、边缘锐利，与水下环境的散射光和水体模糊感不完全匹配。'`
    - opt@diff:  `'>\nSuspected Region: none\nVisual Observation: 图像展示了一个水下珊瑚礁场景，主体是一只通体鲜黄色、外形类似鸟类的生物，它有翅膀和尾羽，正在水中游动。背景是蓝色海水和形态各异的珊瑚礁，右下角有“Imagen”水印。该生物的形态与真实水生生物（如鱼类或水母）不符，其羽毛状结构在水下环境中显得不自然，边缘有轻微的模糊和不'`
  - `eb_gen_026_bird__edited`：differences={"local_manipulation": {"base": "Uncertain", "opt": "Tampered"}, "executed_order": {"base": ["probe", "trufor", "pim"], "opt": ["probe", "trufor"]}, "expert_calls": {"base": 3, "opt": 2}, "model_turns": {"base": 6, "opt": 5}, "suspicious_bboxes": {"base": [], "opt": [[63, 0, 1000, 823]]}}；首次 raw 分歧 call#1 turn=2 attempt=0 normal（base/opt tokens=407/502；first_char_offset=18）。
    - base@diff: `'<reasoning>\nPROBE 已测量整图真伪，其原始分数为 0.9841，位于 [0.8,1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现良好（AUROC 0.'`
    - opt@diff:  `'<reasoning>\nPROBE 工具返回的原始分数为 0.984098，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现良好（AUROC 0.9'`
- `opt_deep_c4`（deep）：完全一致 raw 输出样本 4/12，行为变化样本 6 个。
  - 另有 2 个样本存在 raw 文本差异，但解析后的 verdict/local/专家调用顺序/次数/轮次/bbox 未变；逐样本首次字符偏移见 `per_image_comparison.*` 与 `summary.json`。
  - `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`：differences={"verdict": {"base": "Uncertain", "opt": "Real"}, "local_manipulation": {"base": "Uncertain", "opt": "Not tampered"}, "executed_order": {"base": ["probe", "trufor", "pim"], "opt": ["probe", "trufor"]}, "expert_calls": {"base": 3, "opt": 2}, "model_turns": {"base": 7, "opt": 5}}；首次 raw 分歧 call#0 turn=1 attempt=0 normal（base/opt tokens=219/229；first_char_offset=159）。
    - base@diff: `'旋桨和机身细节清晰可见，周围有植被和树根。整体画面色彩饱和，光影效果强烈，具有高动态范围（HDR）的视觉特征。图像边缘和背景中存在轻微的雾气或薄云，增强了景深感。\nSuspected Anomalies: 无明显可见的压缩块、传感器噪声或人为添加的痕迹。无人机的结构和背景环境看起来自然，但整体画面的光影和色彩处理过于理想化，可能暗示后期处理或AI生成。\nTo'`
    - opt@diff:  `'旋桨和机身细节清晰可见，周围有植被和树根。整体画面色彩饱和，光影效果强烈，具有高动态范围（HDR）的视觉特征。图像边缘和纹理看起来非常自然，没有明显的合成痕迹或异常噪点。\nSuspected Anomalies: 无明显异常。无人机的结构和周围环境的纹理、光影过渡自然，未发现明显的拼接、重绘或替换痕迹。背景中的峡谷和天空与前景的无人机和植被在景深和光照上保持'`
  - `genimage__SD15__836_sdv5_00039__q95`：differences={"local_manipulation": {"base": "Tampered", "opt": "Not tampered"}, "executed_order": {"base": ["probe", "trufor", "pim"], "opt": ["probe", "trufor"]}, "expert_calls": {"base": 3, "opt": 2}, "suspicious_bboxes": {"base": [[219, 486, 301, 713], [227, 898, 262, 943]], "opt": []}}；首次 raw 分歧 call#0 turn=1 attempt=0 normal（base/opt tokens=188/176；first_char_offset=311）。
    - base@diff: `'robe></call_probe> —— 首先判断整图是否为AI生成或真实拍摄，因为图像整体视觉上较为自然，但局部细节（如镜腿装饰）可能存疑，需先获取全局真伪判断。\n</planning>\n<call_probe></call_probe>'`
    - opt@diff:  `'robe></call_probe> —— 首先判断整图是否为AI生成或真实拍摄，因为图像整体视觉上较为自然，但局部细节模糊可能暗示生成痕迹。\n</planning>\n<call_probe></call_probe>'`
  - `autosplice__51724__authentic`：differences={"verdict": {"base": "Uncertain", "opt": "Fake"}, "local_manipulation": {"base": "Uncertain", "opt": "Tampered"}, "executed_order": {"base": ["trufor", "pim"], "opt": ["trufor"]}, "expert_calls": {"base": 2, "opt": 1}, "model_turns": {"base": 5, "opt": 3}, "suspicious_bboxes": {"base": [], "opt": [[141, 327, 547, 620]]}}；首次 raw 分歧 call#0 turn=1 attempt=0 normal（base/opt tokens=296/335；first_char_offset=159）。
    - base@diff: `'出一个清晰的、色彩鲜艳的卡通图像（类似游戏画面，包含绿色草地、紫色生物）。镜片反射的图像与真实环境（如背景、人物面部）在光学上存在明显不匹配，反射内容具有明显的数字渲染特征。镜片本身在真实世界中应反射周围环境，但此处反射内容为独立的、非环境相关的图像，这在物理上是不自然的。图像整体分辨率较低，存在轻微模糊和噪点，但反射区域的图像细节清晰，与主体面部的模糊形成'`
    - opt@diff:  `'出一个清晰的、色彩鲜艳的卡通图像（类似游戏画面，包含绿色草地、紫色生物）。镜片反射的图像与真实环境（如背景、人物面部）在纹理和边缘上存在明显不匹配，反射图像的边界锐利、色彩饱和度高，与真实环境的柔和过渡和自然光影不符。镜片本身在真实世界中应呈现环境反射，但此处反射内容为完全虚构的卡通场景，且与镜片形状和角度不完全吻合，存在明显的“镜像错位”或“内容替换”嫌疑'`
  - `autosplice__44747__edited`：differences={"model_turns": {"base": 4, "opt": 6}}；首次 raw 分歧 call#0 turn=1 attempt=0 normal（base/opt tokens=182/182；first_char_offset=108）。
    - base@diff: `'tion: 图像显示一只红熊猫在类似动物园或保护区的岩石环境中。红熊猫毛色红棕，腹部和四肢为黑色，正站在浅水池边缘。背景为粗糙的石墙和一些木制结构，上方有悬挂的灯具。光照为自然日光，阴影清晰，整体画面具有较高的清晰度和细节。\nSuspected Anomalies: 未发现明显的图像伪影、压缩块、传感器噪声或边缘不连续等异常。图像内容自然，无明显后期编辑痕迹'`
    - opt@diff:  `'tion: 图像显示一只红熊猫在类似动物园或保护区的岩石环境中。红熊猫毛色红棕，腹部和四肢为黑色，正站在浅水池边缘。背景是粗糙的石墙和一些木制结构，上方有悬挂的灯具。光照为自然日光，阴影清晰，整体画面具有较高的清晰度和细节。\nSuspected Anomalies: 未发现明显的图像伪影、压缩块、传感器噪声或边缘不连续等异常。图像内容自然，无明显后期编辑痕迹'`
  - `columbia__canonxt_kodakdcs330_sub_19__authentic`：differences={"local_manipulation": {"base": "Uncertain", "opt": "Not tampered"}, "executed_order": {"base": ["probe", "trufor", "pim"], "opt": ["probe", "trufor"]}, "expert_calls": {"base": 3, "opt": 2}}；首次 raw 分歧 call#1 turn=2 attempt=0 normal（base/opt tokens=375/315；first_char_offset=129）。
    - base@diff: `'嫌疑，方向为 Real。该分数未校准，不直接等同于“真实概率”，但其低值支持整图为真实来源。视觉上图像无明显局部编辑痕迹（如添加/删除区域、不自然边缘或纹理断裂），且无压缩块、传感器噪声或合成伪影的可见迹象。由于 PROBE 仅评估整图来源，不涉及局部编辑，且其低分不排斥局部编辑，因此需结合局部工具判断。当前未调用任何局部工具（trufor/pim），无法确'`
    - opt@diff:  `'嫌疑，方向为 Real。该分数未校准，不直接等同于“真实概率”，但其低值支持整图为真实来源。视觉上图像无明显局部编辑痕迹，但 PROBE 低分不否定局部编辑可能性，仅表示整图整体更倾向真实。由于无局部编辑嫌疑，且 PROBE 低分不支持整体 Fake，当前证据不足以支持局部 Tampered，故 local_manipulation 应为 Not tampe'`
  - `eb_gen_026_bird__original`：differences={"executed_order": {"base": ["probe", "trufor", "pim"], "opt": ["probe", "trufor"]}, "expert_calls": {"base": 3, "opt": 2}, "model_turns": {"base": 7, "opt": 5}}；首次 raw 分歧 call#0 turn=1 attempt=0 normal（base/opt tokens=281/267；first_char_offset=69）。
    - base@diff: `'>\nSuspected Region: none\nVisual Observation: 图像展示了一个水下珊瑚礁场景，背景为蓝色海水，前景和中景有多种形态的珊瑚。画面中央有一个醒目的黄色鸟类生物，其形态具有鸟类的特征（如翅膀、喙、尾羽），但明显处于水下环境中，这在生物学上是不自然的。该生物的羽毛纹理光滑、边缘锐利，与水下环境的散射光和水体模糊感不完全匹配。'`
    - opt@diff:  `'>\nSuspected Region: none\nVisual Observation: 图像展示了一个水下珊瑚礁场景，主体是一只通体鲜黄色、外形类似鸟类的生物，它有翅膀和尾羽，正在水中游动。背景是蓝色海水和形态各异的珊瑚礁，右下角有“Imagen”水印。该生物的形态与真实鱼类或鸟类不符，其羽毛状结构在水下环境中显得不自然，边缘有轻微的模糊和不规则纹理，可能'`
- `opt_fast_c1`（fast）：完全一致 raw 输出样本 12/12，行为变化样本 0 个。
- `opt_fast_c2`（fast）：完全一致 raw 输出样本 1/12，行为变化样本 3 个。
  - 另有 8 个样本存在 raw 文本差异，但解析后的 verdict/local/专家调用顺序/次数/轮次/bbox 未变；逐样本首次字符偏移见 `per_image_comparison.*` 与 `summary.json`。
  - `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`：differences={"executed_order": {"base": ["probe", "trufor", "pim"], "opt": ["probe", "trufor"]}, "expert_calls": {"base": 3, "opt": 2}, "model_turns": {"base": 5, "opt": 4}}；首次 raw 分歧 call#0 turn=1 attempt=0 normal（base/opt tokens=178/182；first_char_offset=297）。
    - base@diff: `'Target & Hypothesis: <call_probe></call_probe> —— 首先使用全局AI生成判断工具，评估整图是否为AI生成，因为图像整体风格高度理想化，可能涉及AI合成。\n</planning>\n<call_probe></call_probe>'`
    - opt@diff:  `'Target & Hypothesis: <call_probe></call_probe> —— 首先使用全局AI生成检测工具判断整图是否为AI生成，因为图像整体风格高度统一、细节丰富，可能为AI合成或深度伪造。\n</planning>\n<call_probe></call_probe>'`
  - `genimage__SD15__836_sdv5_00039__q95`：differences={"model_turns": {"base": 2, "opt": 3}}；首次 raw 分歧 call#0 turn=1 attempt=0 normal（base/opt tokens=146/157；first_char_offset=118）。
    - base@diff: `'了一副红色镜框的太阳镜，放置在灰色粗糙的表面上。镜片为深黑色，镜框边缘有轻微反光。背景为均匀的灰色，表面有细小颗粒状纹理，整体光线柔和，阴影自然。\nSuspected Anomalies: 无明显异常，图像整体质感自然，无明显AI生成痕迹或局部编辑迹象。\nTool Target & Hypothesis: <call_probe></call_probe> '`
    - opt@diff:  `'了一副红色镜框的太阳镜，放置在灰色粗糙的表面上。镜片为深黑色，镜框边缘有轻微反光。背景为均匀的灰色，表面有细小颗粒状纹理。整体光线柔和，阴影自然，无明显噪点或压缩痕迹。\nSuspected Anomalies: 无明显异常，图像整体质感自然，无可见的AI生成痕迹或局部编辑迹象。\nTool Target & Hypothesis: <call_probe></'`
  - `mnw__Real__DIV2K_valid_HR__0824__q95`：differences={"model_turns": {"base": 5, "opt": 4}}；首次 raw 分歧 call#0 turn=1 attempt=0 normal（base/opt tokens=161/140；first_char_offset=89）。
    - base@diff: `'none\nVisual Observation: 图像中心是一个木质船舵，表面有锈迹和磨损，背景是蓝天白云和远处的棕榈树及建筑物。船舵周围有金属栏杆和阴影，整体画面清晰，光线自然，具有摄影质感。\nSuspected Anomalies: 无明显异常，画面细节丰富，纹理自然，无明显AI生成痕迹或局部编辑迹象。\nTool Target & Hypothesis:'`
    - opt@diff:  `'none\nVisual Observation: 图像中心是一个木质船舵，表面有锈迹和磨损，背景是蓝天白云和远处的棕榈树与建筑物。船舵周围有金属栏杆和阴影，整体画面具有明显的摄影质感，光线自然，阴影过渡平滑。\nSuspected Anomalies: 无明显异常，画面整体自然，无明显AI生成痕迹或局部编辑迹象。\nTool Target & Hypothesi'`
- `opt_fast_c4`（fast）：完全一致 raw 输出样本 1/12，行为变化样本 5 个。
  - 另有 6 个样本存在 raw 文本差异，但解析后的 verdict/local/专家调用顺序/次数/轮次/bbox 未变；逐样本首次字符偏移见 `per_image_comparison.*` 与 `summary.json`。
  - `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`：differences={"executed_order": {"base": ["probe", "trufor", "pim"], "opt": ["probe", "trufor"]}, "expert_calls": {"base": 3, "opt": 2}, "model_turns": {"base": 5, "opt": 4}}；首次 raw 分歧 call#3 turn=3 attempt=1 normal（base/opt tokens=211/213；first_char_offset=313）。
    - base@diff: `'sis: <call_trufor></call_trufor> —— 由于整图 probe 得分极低（0.0015），支持 Real，但局部未测，为复核是否可能有局部编辑，调用 TruFor 进行局部编辑检测，以确认是否存在内容添加、删除或替换。\n</planning>\n<call_trufor></call_trufor>'`
    - opt@diff:  `'sis: <call_trufor></call_trufor> —— 由于整图 probe 得分极低（0.0015），倾向真实拍摄，但无人机与环境的“完美融合”可能暗示局部编辑，因此调用 TruFor 进行局部编辑检测，以确认是否存在内容添加、删除或替换。\n</planning>\n<call_trufor></call_trufor>'`
  - `genimage__SD15__836_sdv5_00039__q95`：differences={"model_turns": {"base": 2, "opt": 3}}；首次 raw 分歧 call#0 turn=1 attempt=0 normal（base/opt tokens=146/156；first_char_offset=78）。
    - base@diff: `'ed Region: none\nVisual Observation: 图像展示了一副红色镜框的太阳镜，放置在灰色粗糙的表面上。镜片为深黑色，镜框边缘有轻微反光。背景为均匀的灰色，表面有细小颗粒状纹理，整体光线柔和，阴影自然。\nSuspected Anomalies: 无明显异常，图像整体质感自然，无明显AI生成痕迹或局部编辑迹象。\nTool Target '`
    - opt@diff:  `'ed Region: none\nVisual Observation: 图像展示了一副红色镜框的太阳镜，放置在灰色粗糙的沥青路面上。镜片为深黑色，镜框边缘有轻微反光。背景为均匀的灰色，无明显纹理或噪点。整体画面光线柔和，阴影自然，无明显合成痕迹。\nSuspected Anomalies: 无明显异常，图像整体质感自然，无可见的AI生成痕迹或局部编辑迹象。\nT'`
  - `autosplice__51724__authentic`：differences={"verdict": {"base": "Fake", "opt": "Uncertain"}, "executed_order": {"base": ["trufor"], "opt": ["probe"]}, "first_tool": {"base": "trufor", "opt": "probe"}}；首次 raw 分歧 call#0 turn=1 attempt=0 normal（base/opt tokens=230/282；first_char_offset=106）。
    - base@diff: `'vation: 图像为一张人物面部特写，焦点集中在眼睛区域。人物佩戴着一副反光太阳镜，镜片反射出一个清晰的卡通图像（类似游戏画面中的角色），背景模糊。镜片反射的图像色彩鲜艳，与人物面部的自然肤色和发丝纹理形成对比。整体画面存在轻微的运动模糊或对焦不完全，但未见明显的压缩块或传感器噪声。\nSuspected Anomalies: 镜片反射的卡通图像与真实环境不'`
    - opt@diff:  `'vation: 图像为一张人物面部特写，焦点集中在眼睛区域。人物佩戴着一副反光太阳镜，镜片反射出一个清晰的卡通图像（类似宝可梦中的小精灵），背景为绿色草地和蓝天。镜片反射的图像与真实环境（如人物面部、头发）在光学上存在明显不匹配，反射图像边缘锐利、色彩饱和，与真实环境的自然过渡不符。镜片本身为金属框，镜片反射区域与镜片非反射区域的过渡存在轻微畸变，但整体图像'`
  - `autosplice__44747__edited`：differences={"model_turns": {"base": 3, "opt": 2}}；首次 raw 分歧 call#0 turn=1 attempt=0 normal（base/opt tokens=160/144；first_char_offset=108）。
    - base@diff: `'tion: 图像显示一只红熊猫在类似动物园或保护区的岩石环境中，站在浅水池边。背景有石墙和木制结构，光线自然，阴影清晰。整体画面具有相机拍摄的质感，无明显AI生成的纹理异常或边缘伪影。\nSuspected Anomalies: 无明显异常，图像细节自然，边缘过渡平滑，无压缩块或传感器噪声的明显痕迹。\nTool Target & Hypothesis: <ca'`
    - opt@diff:  `'tion: 图像显示一只红熊猫在类似动物园或保护区的岩石环境中，站在浅水池边。背景有石墙和木制结构，光线自然，阴影清晰。动物毛发纹理细腻，边缘清晰，无明显AI生成的涂抹或变形。\nSuspected Anomalies: 无明显异常，图像整体自然，无可见的AI生成痕迹或局部编辑迹象。\nTool Target & Hypothesis: <call_probe>'`
  - `columbia__canonxt_kodakdcs330_sub_11__edited`：differences={"executed_order": {"base": ["trufor"], "opt": ["pim"]}, "first_tool": {"base": "trufor", "opt": "pim"}}；首次 raw 分歧 call#0 turn=1 attempt=0 normal（base/opt tokens=280/225；first_char_offset=37）。
    - base@diff: `'<planning>\nSuspected Region: [692, 267, 975, 612] or none\nVisual Observation: 图像显示一个书架，上面摆放着书籍、文件夹和一个玻璃花瓶。在右上角有一个黄色的橡皮鸭玩具，其边缘有明显的不自然的白色轮廓，与背景的书架和书籍不完全融合，看起来像'`
    - opt@diff:  `'<planning>\nSuspected Region: [692, 268, 975, 612] or none\nVisual Observation: 图像显示一个书架，上面摆放着书籍、文件夹和一个玻璃花瓶。在右上角有一个黄色的橡皮鸭玩具，其边缘有明显的不自然的白色轮廓和绿色阴影，与背景的书架和书籍不协调。橡'`
- `opt_fast_c4_real_experts`（fast）：完全一致 raw 输出样本 0/12，行为变化样本 7 个。
  - 另有 5 个样本存在 raw 文本差异，但解析后的 verdict/local/专家调用顺序/次数/轮次/bbox 未变；逐样本首次字符偏移见 `per_image_comparison.*` 与 `summary.json`。
  - `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`：differences={"executed_order": {"base": ["probe", "trufor", "pim"], "opt": ["probe", "trufor"]}, "expert_calls": {"base": 3, "opt": 2}, "model_turns": {"base": 5, "opt": 4}}；首次 raw 分歧 call#3 turn=3 attempt=1 normal（base/opt tokens=211/213；first_char_offset=313）。
    - base@diff: `'sis: <call_trufor></call_trufor> —— 由于整图 probe 得分极低（0.0015），支持 Real，但局部未测，为复核是否可能有局部编辑，调用 TruFor 进行局部编辑检测，以确认是否存在内容添加、删除或替换。\n</planning>\n<call_trufor></call_trufor>'`
    - opt@diff:  `'sis: <call_trufor></call_trufor> —— 由于整图 probe 得分极低（0.0015），倾向真实拍摄，但无人机与环境的“完美融合”可能暗示局部编辑，因此调用 TruFor 进行局部编辑检测，以确认是否存在内容添加、删除或替换。\n</planning>\n<call_trufor></call_trufor>'`
  - `genimage__SD15__836_sdv5_00039__q95`：differences={"model_turns": {"base": 2, "opt": 3}}；首次 raw 分歧 call#0 turn=1 attempt=0 normal（base/opt tokens=146/156；first_char_offset=78）。
    - base@diff: `'ed Region: none\nVisual Observation: 图像展示了一副红色镜框的太阳镜，放置在灰色粗糙的表面上。镜片为深黑色，镜框边缘有轻微反光。背景为均匀的灰色，表面有细小颗粒状纹理，整体光线柔和，阴影自然。\nSuspected Anomalies: 无明显异常，图像整体质感自然，无明显AI生成痕迹或局部编辑迹象。\nTool Target '`
    - opt@diff:  `'ed Region: none\nVisual Observation: 图像展示了一副红色镜框的太阳镜，放置在灰色粗糙的沥青路面上。镜片为深黑色，镜框边缘有轻微反光。背景为均匀的灰色，无明显纹理或噪点。整体画面光线柔和，阴影自然，无明显合成痕迹。\nSuspected Anomalies: 无明显异常，图像整体质感自然，无可见的AI生成痕迹或局部编辑迹象。\nT'`
  - `mnw__Real__DIV2K_valid_HR__0824__q95`：differences={"executed_order": {"base": ["probe", "trufor"], "opt": ["probe", "trufor", "pim"]}, "expert_calls": {"base": 2, "opt": 3}}；首次 raw 分歧 call#0 turn=1 attempt=0 normal（base/opt tokens=161/162；first_char_offset=89）。
    - base@diff: `'none\nVisual Observation: 图像中心是一个木质船舵，表面有锈迹和磨损，背景是蓝天白云和远处的棕榈树及建筑物。船舵周围有金属栏杆和阴影，整体画面清晰，光线自然，具有摄影质感。\nSuspected Anomalies: 无明显异常，画面细节丰富，纹理自然，无明显AI生成痕迹或局部编辑迹象。\nTool Target & Hypothesis:'`
    - opt@diff:  `'none\nVisual Observation: 图像中心是一个木质船舵，表面有锈迹和磨损，背景是蓝天白云和远处的棕榈树与建筑物。船舵周围有金属栏杆和阴影，整体画面具有明显的摄影质感，光线自然，阴影过渡平滑。\nSuspected Anomalies: 无明显异常，画面整体自然，无明显AI生成痕迹或局部编辑迹象。\nTool Target & Hypothesi'`
  - `autosplice__51724__authentic`：differences={"verdict": {"base": "Fake", "opt": "Uncertain"}, "executed_order": {"base": ["trufor"], "opt": ["probe"]}, "first_tool": {"base": "trufor", "opt": "probe"}}；首次 raw 分歧 call#0 turn=1 attempt=0 normal（base/opt tokens=230/282；first_char_offset=106）。
    - base@diff: `'vation: 图像为一张人物面部特写，焦点集中在眼睛区域。人物佩戴着一副反光太阳镜，镜片反射出一个清晰的卡通图像（类似游戏画面中的角色），背景模糊。镜片反射的图像色彩鲜艳，与人物面部的自然肤色和发丝纹理形成对比。整体画面存在轻微的运动模糊或对焦不完全，但未见明显的压缩块或传感器噪声。\nSuspected Anomalies: 镜片反射的卡通图像与真实环境不'`
    - opt@diff:  `'vation: 图像为一张人物面部特写，焦点集中在眼睛区域。人物佩戴着一副反光太阳镜，镜片反射出一个清晰的卡通图像（类似宝可梦中的小精灵），背景为绿色草地和蓝天。镜片反射的图像与真实环境（如人物面部、头发）在光学上存在明显不匹配，反射图像边缘锐利、色彩饱和，与真实环境的自然过渡不符。镜片本身为金属框，镜片反射区域与镜片非反射区域的过渡存在轻微畸变，但整体图像'`
  - `autosplice__44747__edited`：differences={"model_turns": {"base": 3, "opt": 2}}；首次 raw 分歧 call#0 turn=1 attempt=0 normal（base/opt tokens=160/144；first_char_offset=108）。
    - base@diff: `'tion: 图像显示一只红熊猫在类似动物园或保护区的岩石环境中，站在浅水池边。背景有石墙和木制结构，光线自然，阴影清晰。整体画面具有相机拍摄的质感，无明显AI生成的纹理异常或边缘伪影。\nSuspected Anomalies: 无明显异常，图像细节自然，边缘过渡平滑，无压缩块或传感器噪声的明显痕迹。\nTool Target & Hypothesis: <ca'`
    - opt@diff:  `'tion: 图像显示一只红熊猫在类似动物园或保护区的岩石环境中，站在浅水池边。背景有石墙和木制结构，光线自然，阴影清晰。动物毛发纹理细腻，边缘清晰，无明显AI生成的涂抹或变形。\nSuspected Anomalies: 无明显异常，图像整体自然，无可见的AI生成痕迹或局部编辑迹象。\nTool Target & Hypothesis: <call_probe>'`
  - `columbia__canonxt_kodakdcs330_sub_11__edited`：differences={"executed_order": {"base": ["trufor"], "opt": ["pim"]}, "first_tool": {"base": "trufor", "opt": "pim"}}；首次 raw 分歧 call#0 turn=1 attempt=0 normal（base/opt tokens=280/226；first_char_offset=37）。
    - base@diff: `'<planning>\nSuspected Region: [692, 267, 975, 612] or none\nVisual Observation: 图像显示一个书架，上面摆放着书籍、文件夹和一个玻璃花瓶。在右上角有一个黄色的橡皮鸭玩具，其边缘有明显的不自然的白色轮廓，与背景的书架和书籍不完全融合，看起来像'`
    - opt@diff:  `'<planning>\nSuspected Region: [692, 268, 975, 612] or none\nVisual Observation: 图像显示一个书架，上面摆放着书籍、文件夹和一个玻璃花瓶。在右上角有一个黄色的橡皮鸭玩具，其边缘有明显的不自然的白色轮廓和绿色阴影，与背景的书架和书籍不协调。橡'`
  - `eb_gen_045_letter_style_outdoor__original`：differences={"model_turns": {"base": 2, "opt": 3}}；首次 raw 分歧 call#0 turn=1 attempt=0 normal（base/opt tokens=171/171；first_char_offset=112）。
    - base@diff: `': 图像显示一艘船的船体部分，船身有橙色字母“GLZ.601Y”，船体上方覆盖着积雪，水面结冰，冰面有自然的裂纹和反光。图像右下角有“Parti ImagenSR”的水印。\nSuspected Anomalies: 无明显异常，图像整体看起来自然，但右下角水印可能为AI生成图像的标识。\nTool Target & Hypothesis: <call_prob'`
    - opt@diff:  `': 图像显示一艘船的船体部分，船身有橙色字母“GLZ.601Y”，船体上方覆盖着积雪，水面结冰，冰面有自然的裂纹和反光。整体画面具有自然光照和真实材质纹理，无明显AI生成痕迹。\nSuspected Anomalies: 无明显异常，图像细节自然，无明显拼接或篡改痕迹。\nTool Target & Hypothesis: <call_probe></call_'`

- 行为差异归因（如实记录）：同后端 c1 单流优化旨在逐字复现原版；c2/c4 使用 BF16 批量 GEMM/批量 attention （左 padding、不同 batch 核与归约顺序），属于批处理数值路径差异；首次分歧通常在首轮/早期 assistant raw 输出的某字符/token 处，随后通过格式解析/专家结果/后续轮次级联放大，导致轮次、token 数、专家调用或裁决/定位变化。本轮未修改任何调查策略、提示、专家权重/阈值、图像/证据内容或预算，不把差异归因于策略改动；如需正式使用批处理版本，必须做行为回归并核对标签影响。

### 4.3 专家缓存命中 vs 真实在线耗时

| 专家测量项 | n | 合计s | 均值s | 中位s | 最小s | 最大s |
|---|---|---|---|---|---|---|
| probe | 12 | 28.676 | 2.390 | 0.297 | 0.040 | 25.386 |
| trufor_real | 12 | 96.132 | 8.011 | 7.749 | 7.067 | 10.847 |
| pim_real | 12 | 6.260 | 0.522 | 0.207 | 0.086 | 3.856 |
| trufor_cache_lookup | 12 | 0.394 | 0.033 | 0.024 | 0.003 | 0.147 |
| pim_cache_lookup | 12 | 0.140 | 0.012 | 0.010 | 0.001 | 0.041 |

- 真实专家模型加载：PROBE 首次调用含加载 25.386s（12 次合计 28.676s）；PIM 首次调用含加载 3.856s（模型加载 2.772s，去除首次后均值 0.219s）；TruFor 每图子进程冷启动计入单次 ~8s（均值 8.011s）。
- `baseline_fast`：缓存命中 Agent 会话合计 422.0s；执行路径中专家真实隔离计时合计 79.5s；组合真实在线端到端估算（缓存Agent耗时 + 真实专家计时 - 缓存查找）501.3s（专家模型冷加载仅首次计入；并发重叠/GPU 竞争未建模，属估算）。
- `baseline_deep`：缓存命中 Agent 会话合计 1676.9s；执行路径中专家真实隔离计时合计 129.2s；组合真实在线端到端估算（缓存Agent耗时 + 真实专家计时 - 缓存查找）1805.7s（专家模型冷加载仅首次计入；并发重叠/GPU 竞争未建模，属估算）。
- `opt_deep_c1`：缓存命中 Agent 会话合计 1671.3s；执行路径中专家真实隔离计时合计 129.2s；组合真实在线端到端估算（缓存Agent耗时 + 真实专家计时 - 缓存查找）1800.1s（专家模型冷加载仅首次计入；并发重叠/GPU 竞争未建模，属估算）。
- `opt_deep_c2`：缓存命中 Agent 会话合计 2584.7s；执行路径中专家真实隔离计时合计 124.5s；组合真实在线端到端估算（缓存Agent耗时 + 真实专家计时 - 缓存查找）2708.9s（专家模型冷加载仅首次计入；并发重叠/GPU 竞争未建模，属估算）。
- `opt_deep_c4`：缓存命中 Agent 会话合计 5103.2s；执行路径中专家真实隔离计时合计 124.8s；组合真实在线端到端估算（缓存Agent耗时 + 真实专家计时 - 缓存查找）5227.5s（专家模型冷加载仅首次计入；并发重叠/GPU 竞争未建模，属估算）。
- `opt_fast_c1`：缓存命中 Agent 会话合计 407.6s；执行路径中专家真实隔离计时合计 79.5s；组合真实在线端到端估算（缓存Agent耗时 + 真实专家计时 - 缓存查找）486.9s（专家模型冷加载仅首次计入；并发重叠/GPU 竞争未建模，属估算）。
- `opt_fast_c2`：缓存命中 Agent 会话合计 539.7s；执行路径中专家真实隔离计时合计 75.6s；组合真实在线端到端估算（缓存Agent耗时 + 真实专家计时 - 缓存查找）615.2s（专家模型冷加载仅首次计入；并发重叠/GPU 竞争未建模，属估算）。
- `opt_fast_c4`：缓存命中 Agent 会话合计 901.7s；执行路径中专家真实隔离计时合计 61.2s；组合真实在线端到端估算（缓存Agent耗时 + 真实专家计时 - 缓存查找）962.7s（专家模型冷加载仅首次计入；并发重叠/GPU 竞争未建模，属估算）。
- `opt_fast_c4_real_experts`（**真实在线专家实测**）：墙钟 307.5s；12 个会话 elapsed 合计 1083.9s（并发下会话延迟合计不等于墙钟）；在线实际专家执行计时合计 55.05s（从运行 records 的实际 Tool 计时汇总，含 PROBE/PIM 模型加载与 TruFor 子进程冷启动、并发互斥；对照同路径隔离 fresh 计时合计 61.5s；旧字段 combined 估算值 1145.3s 不适用于本次实测）。
- 说明：`opt_fast_c4_real_experts` 的真实在线专家 12 图实测已完成；`opt_deep_c4`/`opt_deep_c2` 等并发优化的会话合计与 combined 估算包含大量排队并按会话求和，不能当成在线墙钟；仅 baseline/c1 串行会话合计接近单图延迟。deep 真实在线专家未实测，仍以隔离 fresh 测量组合估算并明确标注。
- 说明：基线/优化 12 图 Agent 对照默认使用 TruFor/PIM 既有 baseline60 cache 与本次真实 PROBE 落盘缓存（cache hit 口径）；真实专家计时来自 `expert_measurements/expert_timings.json` 的独立 fresh 测量，未把缓存命中耗时冒充真实专家推理。

## 5. 主要瓶颈与发现

- 基线快判：单图均值 34.55s，墙钟 424.6s；GPU decode 22.1 tok/s，TTFT 均值 1.250s，vision 编码合计 8.06s，processor 合计 4.82s；重复前缀占比 0.621。
- 基线深判：单图均值 139.12s，墙钟 1680.7s；GPU decode 20.9 tok/s，TTFT 均值 2.398s，vision 合计 28.86s，processor 合计 17.22s，synthesis 合计 153.8s，重复前缀占比 0.923。
- 瓶颈结论：MLLM 自回归 decode 主导绝对时间（GPU generate 中 decode 占 0.885/0.890）；单序列 decode 仅约 20–25 tok/s；快判 GPU util 79.1%、深判 90.4%，深判单流已高度占用 GPU；processor/vision 合计约 3%（fast 12.9s/424.6s，deep 46.1s/1680.7s）与控制器/证据残差约 1.5–3.4%，多轮重复前缀高（见 §2.2），TTFT 随历史增长；专家缓存命中仅毫秒级，不是缓存口径瓶颈；独立 synthesis 在深判占 9.15%（153.8s/1680.7s）；真实专家在线时 TruFor 约 8s/图、PROBE 首次加载约 25s 会显著增加。
- 优化实测（fast）：opt_fast_c1: 墙钟415.1s（1.02x）、GPU decode 22.5 tok/s（1.02x）、行为变化0样本/raw完全一致12/12；opt_fast_c2: 墙钟295.1s（1.44x）、GPU decode 29.1 tok/s（1.31x）、行为变化3样本/raw完全一致1/12；opt_fast_c4: 墙钟253.1s（1.68x）、GPU decode 36.0 tok/s（1.62x）、行为变化5样本/raw完全一致1/12。
  - 注意：输出 token 总数 基线 7876 vs 优化 opt_fast_c1 7876/opt_fast_c2 6795/opt_fast_c4 6728；批处理数值差异会改变部分样本的轮次/专家调用/生成长度，因此墙钟加速包含行为差异带来的 token 数变化，纯 GPU decode token 吞吐加速见上；c1 单流一致样本可作为无行为差异的工程优化对照。
- 优化实测（deep）：opt_deep_c1: 墙钟1678.9s（1.00x）、GPU decode 20.8 tok/s（1.00x）、行为变化0样本/raw完全一致12/12；opt_deep_c2: 墙钟1341.2s（1.25x）、GPU decode 23.6 tok/s（1.13x）、行为变化7样本/raw完全一致0/12；opt_deep_c4: 墙钟1422.3s（1.18x）、GPU decode 22.9 tok/s（1.09x）、行为变化6样本/raw完全一致4/12。
  - 注意：输出 token 总数 基线 30338 vs 优化 opt_deep_c1 30338/opt_deep_c2 26320/opt_deep_c4 28383；批处理数值差异会改变部分样本的轮次/专家调用/生成长度，因此墙钟加速包含行为差异带来的 token 数变化，纯 GPU decode token 吞吐加速见上；c1 单流一致样本可作为无行为差异的工程优化对照。

## 6. 硬件配置与运行成本建议（实测 vs 估算）

**表 A：按 §14.142 历史 200 图同组均值口径（估算，基线/优化）**

| 图片数 | 快判 min | 深判 min | 固定双 min | 固定三 min | 七组(A–G) min | 纯MLLM快 min | 纯MLLM深 min | 七组+纯MLLM快 min | 七组+纯MLLM深 min |
|---|---|---|---|---|---|---|---|---|---|
| 200 | 102.3/61.0 | 368.0/311.3 | 192.7/163.0 | 306.0/258.9 | 998.3/823.6 | 31.6/18.8 | 37.1/31.4 | 1029.9/842.4 | 1035.4/854.9 |
| 1000 | 511.7/305.1 | 1840.0/1556.7 | 963.3/815.0 | 1530.0/1294.4 | 4991.7/4117.9 | 157.8/94.1 | 185.3/156.8 | 5149.4/4212.0 | 5177.0/4274.7 |

**表 B：按当前 12 图实测基线外推当前 vGPU（估算，基线/优化）**

| 图片数 | 快判 min | 深判 min | 固定双 min | 固定三 min | 七组(A–G) min | 纯MLLM快 min | 纯MLLM深 min | 七组+纯MLLM快 min | 七组+纯MLLM深 min |
|---|---|---|---|---|---|---|---|---|---|
| 200 | 115.2/68.7 | 463.7/392.3 | 242.8/205.4 | 385.6/326.2 | 1235.7/1021.1 | 31.6/18.8 | 37.1/31.4 | 1267.3/1039.9 | 1272.8/1052.4 |
| 1000 | 575.8/343.4 | 2318.7/1961.7 | 1214.0/1027.0 | 1928.1/1631.2 | 6178.7/5105.4 | 157.8/94.1 | 185.3/156.8 | 6336.5/5199.5 | 6364.0/5262.2 |

- 表 A 口径：基线单图取 §14.142 历史 200 图同 32GB GPU 均值（快判 30.7s、深判 110.4s、固定双 57.8s、固定三 91.8s、三专家原始执行 8.8s）；优化倍数取本次 12 图**显存稳定配置**实测墙钟加速（快判 1.68x、深判 1.18x，对应 opt_fast_c4/opt_deep_c4；排除峰值调用显存≥32GB的激进配置）。
- 深判激进配置对照：`opt_deep_c2` 墙钟加速 1.25x，但峰值调用显存 33.02GB，接近32GB卡上限并曾在 c4 首跑触发 OOM（见 §4.1.1），故不纳入推荐/估算基准；若在目标GPU上经复测确认显存余量，可再评估其吞吐收益。
- 表 B 口径：快判基线 34.55s/图、深判基线 139.12s/图取本轮 12 图实测（与历史 200 图样本集/GPU 不同，当前深判/历史深判=1.26x）；固定双/固定三按该比值缩放（72.84/115.68s）为估算；三专家真实原始执行取本轮 fresh 测量去除首次加载后的每图均值（约 8.53s）。
- 固定双/固定三未在 12 图单独跑，按深判同倍数外推；七组(A–G)=三专家阶段+快判+深判+固定双+固定三；纯MLLM对照假设每图 1 次无工具 MLLM 调用，按本轮首个调查调用均值外推，未实际运行纯MLLM组；表 A/B 均为估算，非新跑 200/1000 图实测；且若批处理改变行为/输出 token 数，加速倍数受本次 12 图行为差异影响（见 §4.2）。

- 当前 32GB 实测/建议并发：见 §4.1 各并发墙钟、吞吐、显存与稳定性；优化版显存安全模式下后端按可用显存动态缩批，推荐保留 `--memory-safe --image-cache --release-mode none`；稳定推荐配置实测峰值调用显存最高 28.81 GB（快判 c4 28.81GB / 深判 c4 27.51GB；深判激进 c2 33.02GB 接近卡上限不推荐）。
- 48GB / 80GB 估算：Qwen3-VL-8B BF16 权重约 17.5GB，KV 约 0.147MB/token（36层×8 KV头×128×2×2B），长深判上下文约 2.5–5.2GB/序列（14k–35k tokens），加 prefill 激活约 3–5GB；这是**显存容量估算**，按当前 32GB 实测峰值与每槽 KV+激活，48GB 约支持比 32GB 多约 1 个中高上下文槽（长上下文约 c=2–3/短上下文 c=4–6），80GB 约可比 32GB 提高约 2–3×稳定并发（长上下文约 c=4–6/中短上下文 c=8–12）；实际并发上限还受显存带宽/批量核效率限制，需目标卡复测。
- 单卡并发 vs 多卡独立分片：本轮会话彼此独立、共享一份权重收益主要来自减少权重重复加载与批量/并发重叠；多卡可按样本/组做数据并行独立分片，无跨卡通信、近线性扩展（2卡≈2×、4卡≈4×，受每卡启动/专家/cache 与调度影响），适合 200/1000 图正式横向评测；单卡高并发主要提升吞吐并增加单图排队延迟，多卡分片可进一步降低总墙钟。
- 升级收益区分：显存容量决定可容纳并发/最大上下文（当前32GB长上下文批量受 KV+激活限制，short context 可由 memory-safe 控制）；算力（TFLOPS）影响 prefill/vision 与小批量 decode 前向；显存带宽直接决定自回归 decode 的 tok/s（权重与 KV 读取），对当前 decode 主导的瓶颈通常收益最直接；若只升显存不升带宽，收益主要来自允许更高并发 batch 而非单流速度；若升级 GPU，应优先确认实际 BF16/带宽与 MIG/vGPU 配额而非仅看显存容量。

## 7. vLLM 评估与剩余方向

- **是否可低成本启用：否（本轮未执行 vLLM 实测对照）**。环境现状：未安装 `vllm`/`flash_attn`；当前为 PyTorch 2.5.1+cu124、Transformers 5.14.0、Python 3.12.3、CUDA 12.4、NVIDIA vGPU-32GB。PyPI 元数据（`vllm==0.35.0`，2026-12-20 查询）要求 Python `>=3.11,<3.15`、`torch==2.14.0`、`transformers>=5.16.1,<5.26.0`、`flashinfer-python==0.7.6.post1`、`nvidia-cudnn-frontend>=1.33.0`、`nvidia-cutlass-dsl[cu13]==4.8.0` 等；与当前 torch 2.5.1/Transformers 5.14 环境不兼容，属于大规模重装 PyTorch/CUDA/驱动级依赖的高风险变更。镜像可查到 vllm 0.35.0 wheel（约 205MB，cp38-abi3 manylinux_2_28_x86_64）与 0.11.0 wheel（约 418MB），但 `pip download --no-deps vllm==0.35.0` 在当前网络/DNS 下超时（120s 超时，未得到 wheel），且需匹配的 CUDA/GPU 与 Qwen3-VL 权重加载验证。按用户边界不破坏当前环境、不下载大体积模型，保留 Transformers 后端为基准/回退。
- **兼容性评估（分析，非实测）**：Qwen3-VL-8B-Instruct 属于 vLLM 支持的 Qwen3-VL 多模态因果语言模型架构，但需在独立环境逐项验证：(1) 多模态输入：processor 产生的 `input_ids/attention_mask/mm_token_type_ids/pixel_values/image_grid_thw` 与图像占位 token 展开必须一致，JPEG-q95 原图与证据图顺序、重复图像必须保持；(2) 连续批处理：vLLM 可避免本轮 HF `generate` 的“已完成序列仍继续 decode 到最长 EOS”浪费，并原生提供 paged KV 与动态请求加入/退出；(3) prefix caching：系统提示/历史前缀/图像哈希需按模型版本、processor、tokenizer、图像内容与顺序命名，验证与无缓存结果一致，且不能缓存或复用历史 MLLM 裁决/动作/生成文本；(4) 图像顺序与多图消息：每个 user/证据图顺序、视觉 token 数量与坐标/匿名路径必须一致；(5) 终止条件：eos_token_id `[151645,151643]`、pad 151643、max_tokens 1024（fast/synthesis）/2048（deep 调查）、greedy/do_sample=False、non-thinking 模板开关与无工具/带工具协议解析必须映射一致；(6) 显存调度：`gpu_memory_utilization`、max_model_len、KV cache 预算需在 32GB/48GB/80GB 实测，避免长上下文/多图 prefill 激活 OOM。不同 attention/采样内核会带来数值差异，需按本报告 §4.2 同样的首次分歧与行为对照口径复核。
- 剩余优化方向（按优先度）：(1) **推理后端升级**：在独立 venv/容器验证 vLLM（或 SGLang/FlashAttention）连续批处理、paged KV、prefix caching；这是突破当前 HF 批量权重读取/逐行 attention 开销与固定长度 EOS 浪费的最直接方向；(2) **跨轮前缀 KV 复用**：本次重复前缀估计占输入 token 比例高（见 §2.2），若安全复用需处理多模态 token、动态追加与证据图变化，需严格验证等价并保留基线回退；(3) **HF 后端进一步批处理**：实现自定义 decode 循环提前移除已完成序列、减少逐层 Python/小 kernel 调用、并避免长 prefill 的 padding 计算；当前实测 decode 批量收益有限且显存/激活余量约束明显；(4) **专家在线成本**：TruFor 每图子进程冷启动约 8s，在真实在线口径占显著比例，可做常驻 worker/子进程复用与缓存校验；(5) 图像加载缓存/预处理缓存与异步保存、证据渲染与 GPU 生成流水线重叠已在多会话并发中部分实现，可继续减少 CPU 残差。

## 8. 结论与建议

- 实测加速：快判最佳 `opt_fast_c4` 相对基线墙钟 1.68x（去加载稳态 1.70x，会话合计稳态 0.46x，GPU decode tok/s 1.62x）；深判最佳 `opt_deep_c4` 相对基线墙钟 1.18x（去加载稳态 1.18x，会话合计稳态 0.33x，GPU decode tok/s 1.09x）。
- 深判显存保守口径：`opt_deep_c4` 为峰值<32GB的稳定配置（墙钟 1.18x、峰值 27.51GB）；`opt_deep_c2` 墙钟 1.25x 但峰值 33.02GB（接近32GB卡容量、使用修复前激进显存余量），不作为推荐基准。
- **未达到初步 2–4× 整体吞吐目标（以实测为准）**：当前 32GB vGPU + HF 批量路径只实现有限加速。剩余瓶颈：单流 decode 受权重/显存带宽与 GPU 份额限制（基线约 20–25 tok/s）；HF 批量虽提升 decode 聚合吞吐，但前向 GEMM/逐行 attention 小核开销、prefill 不随批量摊销且 padding 增加计算、已完成序列仍继续 decode 到最长 EOS、行为分歧改变输出 token 数，以及显存安全限制长上下文批量；这些使端到端墙钟收益远低于理论 decode 批量上限。vLLM/连续批处理/paged KV/prefix caching 是后续最值得投入的方向（但当前环境不能低成本安装验证）。
- 推荐运行配置：吞吐优先时快判用 `--runtime shared_batch --concurrency 4 --max-batch 4 --batch-window-ms 500 --memory-safe --image-cache --release-mode none`，深判用 `--concurrency 4 --max-batch 4` 同参数；若更关注单图延迟/减少排队可降并发或用 c2；默认回退 `--runtime baseline --release-mode per_sample` 可复现原版结果。若正式评测要求逐字复现原版 greedy 行为，当前仅单流 c1 保持输出一致，批量 c2/c4 必须做行为回归或等待后端升级。
- 是否值得升级 GPU：当前 32GB 可运行 c1/c2/c4 并完成本轮基准；由于端到端收益主要受 decode 权重/带宽与批量核效率限制，**若目标是 200/1000 图正式大规模且要求 2× 以上吞吐，建议优先升级到更高显存带宽/更强算力的 GPU（48GB/80GB 同时解决长上下文并发容量），并优先在目标卡验证 vLLM 连续批处理**；若仅需保持原版行为或吞吐要求不高，当前 32GB 可继续用作基准与回退，不必单独为显存容量升级。
- 是否开展完整60图行为回归：本次 12 图已观察到批处理路径的数值/行为差异（见 §4.2 首次分歧与样本），若要把 c2/c4 批处理优化用于正式评测，**值得且需要先做完整 60 图（或至少覆盖多数据集/多专家路径）行为回归**；若继续以 baseline/c1 作为正式结果，则当前 12 图足以证明单流工程改动不改变输出，可暂不扩大回归。本轮未开展 60/200 图正式评测，仅完成 12 图对照并停止等待复核。
