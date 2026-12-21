# §14.164 vLLM Batch Invariance 验证与 §14.163 遗留修复（2026-12-21）

分支：`codex/deep-inference-acceleration`（基于 `340f077f`，未合并 main，等待复核）。
本轮完成：① §14.163 两个遗留工程问题修复；② vLLM 0.35.0 Batch Invariance 环境/源码/运行时调研；
③ 第一阶段固定请求批次不变性验证（BI off/on 对照）；④ 第二阶段 12 张代表样本完整深判
C（新版 BI off，3 轮）/D（新版 BI on，3 轮 + 1 次逆序提交）重复对照；⑤ 与 §14.163 A/B 及
§14.162 B1–B3 历史结果的对照分析。保持鉴伪策略、专家调用权限、证据采纳标准、原模型权重
（Qwen3-VL-8B-Instruct `0c351dd0`）、全部系统提示词/工具协议/专家池/阈值/实验缓存、
BF16 greedy temperature=0 non-thinking、调查 2048 / synthesis 1024（未改采样/重复惩罚、
未升 4096）、§14.163 证据检查与格式修复不变；未扩到 60/200 图，未开展其他鉴伪策略修改或
SFT；未合并 main。

## 1. §14.163 遗留工程修复

| 问题 | 修复 | 产物 |
|---|---|---|
| `scripts/analyze_validation_14163.py` CSV 历史结果键名不匹配（列用 A0/B0/B1/B2/B3，实际结果为 A0_14161/B0_14161/B1_14162/B2_14162/B3_14162），历史列为空 | 新增 `HISTORICAL_RUN_KEYS` 统一映射，CSV 输出优先用实际历史结果键，并复用已有结果重跑分析脚本（未重新推理） | `sft_data/inference_acceleration_14163_20261221/analysis/validation_per_sample.csv` 已重新生成，12 行 A0/B0/B1/B2/B3/new A/new B 列全部非空 |
| `utils/parser.py` 约 440 行与 852 行重复定义 `validate_tag_structure`（旧实现被后定义覆盖） | 删除旧实现，仅保留 §14.163 基于 `diagnose_format` 的统一实现（normal/final 契约一致） | `utils/parser.py` 中 AST 仅 1 个定义；新增回归 `tests/test_engineering_fixes_14164.py` |

## 2. Batch Invariance 研究与环境

完整调研见 `environment/batch_invariance_research.md`；环境记录见
`environment/environment_report.json`、`environment/install.log`、`environment/official_docs/`。

- **版本与硬件**：原 vLLM 0.13.0 官方文档要求 NVIDIA compute capability >= 9.0，测试模型
  列表不含 Qwen3-VL；PyPI 最新 stable **vLLM 0.35.0**（2026-12-08）官方硬件要求降为
  **>= 8.0**，文档测试 Qwen3-VL 2B/4B 单图/视频，最新开发文档（2026-12-17）列出
  Qwen3-VL-8B-Instruct 单图/视频；**多图输入没有官方测试条目**，因此本轮在保留原模型
  权重/配置前提下做真实多图/多轮兼容性验证。
- **独立环境**：`/root/autodl-tmp/vllm_env_14164`（Python 3.12.3、vLLM 0.35.0、
  torch 2.14.0+cu130、transformers 5.25.1、tokenizers 0.23.3、triton 3.8.0、
  flashinfer-python 0.7.6.post1，9.4G）。离线复用 `/root/autodl-tmp/vllm_wheels_14164`
  （4.2G/217 wheels）安装，安装日志 `environment/install.log`。正式 Transformers 环境
  （torch 2.5.1+cu124 / transformers 5.14.0）与旧 vLLM 0.13.0 环境 `/root/autodl-tmp/vllm_env_14160`
  均保留未改；模型 snapshot `0c351dd0` 未改。安装前后磁盘：`/root/autodl-tmp` 26G→17G 可用；
  当前仍有 17G 空闲。
- **RTX 4090 SM89 支持**：官方 >=8.0 覆盖 RTX 4090（CC 8.9）；0.35.0 源码
  `vllm/model_executor/determinism/batch_invariant.py` 在 CUDA SM80 family（含 SM89）
  安装 Triton persistent matmul 覆盖（aten mm/addmm/matmul/linear），固定 K 分块/FP32
  累加；并覆盖 softmax/log_softmax/mean/bmm，关闭 bf16/fp16 reduced precision reduction，
  TF32 改为 ieee，设置 `CUBLAS_WORKSPACE_CONFIG=:4096:8`、
  `VLLM_ALLREDUCE_USE_SYMM_MEM=0`、`VLLM_USE_AOT_COMPILE=0` 与 NCCL 确定性环境变量。
- **Attention / CUDA Graph / Chunked Prefill / Prefix Cache**：本机选择
  `--attention-backend FLASH_ATTN`（SM89 上实际 FA2；日志 63 层全部 `FLASH_ATTN`：
  27 visual block attention + 36 language layer attention）；BI 下 FA metadata builder 固定
  `max_num_splits=1` 并禁用 AOT schedule；chunked prefill 默认开启（max_num_batched_tokens
  8192）；decoder CUDA Graph `FULL_AND_PIECEWISE`（sizes 1/2/4/8），
  `compile_mm_encoder=False`/`cudagraph_mm_encoder=False`，Qwen3-VL-8B 未命中 Ada tuned
  matmul 表，`use_breakable_cudagraph=False`。0.35 源码中 BI+Prefix Cache 仅对
  FLASHINFER/TRITON_MLA 禁用缓存；FLASH_ATTN 保留 Prefix Cache 开启。
- **运行时生效验证**（`scripts/probe_bi_runtime_14164.py`，结果
  `environment/bi_runtime_probe_{off,on}.json`）：
  - off：`batch_invariant_mode=False`，Qwen3-VL-8B 形状 `M=1,N=6144,K=4096` BF16 linear
    单行 vs batch37 **不相等**（max abs diff 0.00390625；vs batch4 0.015625）。
  - on：`envs_flag_after=True`、`batch_invariant_mode_after=True`，同一形状 vs batch37/4
    **逐位相等（max diff 0.0）**；`allow_bf16/fp16_reduced_precision_reduction=False`，
    `matmul.fp32_precision=ieee`，`cudnn.conv.fp32_precision=ieee`。
  - 实际服务进程/EngineCore 的 `/proc/<pid>/environ` 含 `VLLM_BATCH_INVARIANT=1/0`，
    日志显示 `Using FlashAttention version 2`、FLASH_ATTN 63 层、chunked prefill 与
    Prefix Cache 开启；所有固定请求/真实 Agent 调用的 server `prompt_token_ids` 与本地
    正式环境 processor 逐 token 匹配。启动日志出现 FlashInfer cubin 不可用提示（缺少
    `flashinfer-cubin`/可用 nvcc/ninja），不影响显式 FLASH_ATTN 与 greedy 采样，已记录。
- **性能代价预期**：Ada tuned matmul 表仅含 hidden=2048 的 5 个形状；Qwen3-VL-8B 的
  4096 hidden 形状（QKV 6144x4096、o 4096x4096、gate_up 24576x4096、down 4096x12288、
  lm_head 151936x4096）使用默认 persistent matmul 配置，实测 decode 明显变慢（见下）。

## 3. 第一阶段：固定请求批次不变性验证

固定请求由 `scripts/build_fixed_requests_14164.py` 从 §14.162 `factor/V1P1` 的 5 张
因素样本轨迹重建，保存于 `fixed_requests/`（`manifest.json`、每请求 JSON 含消息结构、
无损 PNG 图片、prompt 文本、完整 prompt token IDs、本地 processor 哈希；22 张唯一图片）。
共 10 条请求，覆盖 5 类：

- `original_only_first_turn` ×2（仅原图首轮）
- `trufor_multimage_evidence` ×2（TruFor 返回后的 4 图证据请求，输入 17.2k/31.0k tokens）
- `pim_multiexpert_evidence` ×1（PIM 返回后的 6 图多专家证据请求，29.1k tokens）
- `last_check_verdict` ×3（LAST CHECK 后的裁决请求，18.8k–23.1k tokens）
- `independent_synthesis` ×2（独立 synthesis，5/7 图，预算 1024）

所有请求重建的 prompt sha、输入 token/图片数与保存轨迹一致。服务配置：
`VLLM_BATCH_INVARIANT=0/1` 启动前设置；`--attention-backend FLASH_ATTN`；
`--enable-prefix-caching`；`--max-num-seqs 4 --max-num-batched-tokens 8192`；
`--max-model-len 65536 --gpu-memory-utilization 0.78 --seed 0`；`--generation-config vllm`；
固定请求按原预算正常生成（investigation 2048 / synthesis 1024，greedy temperature=0）。
阶段1使用 `VLLM_SERVER_DEV_MODE=1` 调用 `/reset_prefix_cache`、`/reset_mm_cache`、
`/reset_encoder_cache` 精确构造冷缓存；每 BI 模式一个 fresh server，共 60 runs/模式。

结果文件：`analysis/batch_invariance_stage1.{json,md}`、
`analysis/batch_invariance_stage1_requests.csv`，原始输出 `fixed_requests_stage1/{off,on}/runs.jsonl`。

| BI | runs | pairs | 完整token序列一致(pair) | 文本一致(pair) | action一致 | calls/verdict/bbox一致 | 全部条件全同(request) | 首次分歧token(min/median/max) |
|---|---:|---:|---:|---:|---:|---|---:|---|
| off | 60 | 150 | 27/150 (18.0%) | 27/150 (18.0%) | 133/150 | 150/134/137 | 0/10 | 1 / 85 / 313 |
| on | 60 | 150 | **150/150 (100%)** | **150/150 (100%)** | **150/150** | **150/150/150** | **10/10** | 无分歧 |

逐条件相对 `single_cold` 的 token 一致：off 为 hot 3/10、c2 2/10、c4 0/10、order 2/10、
mixed 3/10；on 全部 10/10。冷/热缓存：冷缓存 cached_tokens=0（190377 prompt tokens），
热缓存 cached_tokens=190016/190377=99.81%；cold-vs-hot 完全一致 off 3/10 vs on **10/10**。
所有 120 次运行 `prompt_token_ids` 均与本地 processor 逐 token 一致（0 mismatch），
每个请求在所有条件下的 prompt token 序列唯一一致。

**生成性能（阶段1）**：平均 TTFT/prefill 基本不受 BI 影响（on/off TTFT 倍率约
0.85–1.37×；cold single TTFT 2.74s vs 2.82s），但 decode 显著变慢：

| condition | BI off gen mean ms | BI on gen mean ms | gen time 倍率(on/off) | client wall 倍率 | 吞吐倍率(off/on) | 条件墙钟 off/on s |
|---|---:|---:|---:|---:|---:|---|
| single_cold | 7576 | 23748 | 3.14× | 2.52× | 2.36× | 106.2 / 267.2（sum client wall） |
| hot_cache | 8042 | 23712 | 2.95× | 2.91× | 2.85× | 82.1 / 239.1 |
| concurrent2 | 10383 | 26645 | 2.57× | 2.31× | 2.17× | 65.0 / 149.4 |
| concurrent4 | 16187 | 30976 | 1.91× | 1.79× | 1.83× | 50.0 / 94.5 |
| order_changed | 15184 | 30562 | 2.01× | 1.83× | 2.01× | 48.7 / 89.5 |
| mixed_length | 10231 | 26747 | 2.61× | 2.24× | 2.25× | 78.7 / 186.4 |

GPU 峰值显存约 38.3–38.6GB（off/on 基本相同）；GPU 利用率 off 97.9–100%，on 99.2–99.7%。
阶段1 server cold start off 38.1s / on 50.1s（相同启动缓存状态；首次安装后首次启动含编译较慢）。

## 4. 第二阶段：12 张代表样本真实深判对照

清单复用 §14.163 `validation_manifest.json`（12 张：8 张非编辑 + 4 张编辑；同顺序），
D4 使用 `validation_manifest_reversed.json`（逆序提交）。A = §14.163 A_serial（Transformers
串行），B = §14.163 B_vllm_c4_pc_on（vLLM 0.13 c4 + Prefix Cache on），B1–B3 = §14.162
40图诊断集的同 12 张子集（仅用于历史重复性/指标参照，其 40 图墙钟不与 12 图混比）。
C/D 均为 vLLM 0.35.0、c4、Prefix Cache on、`--attention-backend FLASH_ATTN`、fresh server
每轮、相同 seed0/参数/专家缓存（probe_cache sha16 `b539b2a223e695a6`）；C 设置
`VLLM_BATCH_INVARIANT=0`，D 设置 `VLLM_BATCH_INVARIANT=1`；每轮 12/12 成功、0 失败。

输出：`C1..C3/`、`D1..D4/` 各含 records/traces/perf_calls/server metrics/group_meta/log；
`analysis/validation_comparison_14164.{json,md}`、`analysis/validation_per_sample_14164.csv`。

### 4.1 会话层面可复现性（同后端自身）

| 组 | repeats | overall标签一致 | local标签一致 | 联合标签一致 | 首调一致 | 完整调用路径 | 模型轮次 | bbox | 原始文本全同 | 生成token全同 | 合成状态一致 | 证据检查状态一致 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| C (0.35 BI off, C1–C3) | 3 | 10/12 | 9/12 | 9/12 | 12/12 | 11/12 | 6/12 | 10/12 | **0/12** | **0/12** | 12/12 | 11/12 |
| D (0.35 BI on, D1–D3) | 3 | **12/12** | **12/12** | **12/12** | **12/12** | **12/12** | **12/12** | **12/12** | **12/12** | **12/12** | **12/12** | **12/12** |
| D (含 D4 逆序, 4 轮) | 4 | **12/12** | **12/12** | **12/12** | **12/12** | **12/12** | **12/12** | **12/12** | **12/12** | **12/12** | **12/12** | **12/12** |
| D1 vs D4 成对 | 2 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 |
| B1–B3 历史 (0.13 BI off) | 3 | 9/12 | 5/12 | 4/12 | 12/12 | 8/12 | 4/12 | 9/12 | 0/12 | 0/12 | 11/12 | 8/12 |

成对一致率（所有重复对）：C 标签 29/36(80.6%)、路径 34/36(94.4%)、轮次 24/36(66.7%)、
bbox 32/36(88.9%)、文本/token 0/36；D 全部 72/72(100%)；B 标签 20/36(55.6%)、路径
28/36(77.8%)、轮次 20/36(55.6%)、bbox 30/36(83.3%)、文本/token 0/36。
D4 的 `group_meta.sample_order` 与 `run_meta.samples` 确认与 D1–D3 相反（首尾样本互换），
其结果仍与 D1–D3 全部 12 张完全一致。

### 4.2 逐轮正确率、定位、证据、格式、synthesis、专家路径

| run | overall | local | both | bbox IoU/hit | mask IoU | evidence 非pass/行 | format重试/截断 | protocol违规 | vvf | budget耗尽 | synthesis完成 | PIM率 | elapsed mean/sum s |
|---|---:|---:|---:|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| A 14163 (Transformers串行) | 11/12 | 8/12 | 8/12 | 0.2743/0.6 | 0.2550 | 0/0 | 1/1 | 0 | 1 | 0 | 11/12 | 1/12 | 75.95 / 911.44 |
| B 14163 (vLLM0.13 c4 PC) | 10/12 | 8/12 | 7/12 | 0.2682/0.6 | 0.2403 | 1/3 | 3/3 | 0 | 0 | 1 | 12/12 | 2/12 | 79.16 / 949.96 |
| C1 (0.35 BI off) | 11/12 | 9/12 | 8/12 | 0.2743/0.6 | 0.2550 | 1/2* | 2/2 | 0 | 0 | 0 | 12/12 | 0/12 | 67.73 / 812.80 |
| C2 | 11/12 | 8/12 | 8/12 | 0.1423/0.4 | 0.1318 | 0/0 | 1/1 | 0 | 0 | 0 | 12/12 | 1/12 | 64.56 / 774.72 |
| C3 | 10/12 | 9/12 | 8/12 | 0.1423/0.4 | 0.1318 | 0/0 | 1/1 | 0 | 0 | 0 | 12/12 | 0/12 | 59.89 / 718.70 |
| D1 (0.35 BI on) | 10/12 | 6/12 | 6/12 | 0.1423/0.4 | 0.1318 | 0/0 | 2/2 | 0 | 1 | 0 | 11/12 | 3/12 | 171.27 / 2055.30 |
| D2 | 10/12 | 6/12 | 6/12 | 0.1423/0.4 | 0.1318 | 0/0 | 2/2 | 0 | 1 | 0 | 11/12 | 3/12 | 171.15 / 2053.83 |
| D3 | 10/12 | 6/12 | 6/12 | 0.1423/0.4 | 0.1318 | 0/0 | 2/2 | 0 | 1 | 0 | 11/12 | 3/12 | 171.08 / 2052.94 |
| D4 (逆序提交) | 10/12 | 6/12 | 6/12 | 0.1423/0.4 | 0.1318 | 0/0 | 2/2 | 0 | 1 | 0 | 11/12 | 3/12 | 169.71 / 2036.56 |

\* C1 唯一 evidence 非pass 为 `eb_gen_016...` 的 `pass_after_correction`：模型报告在逗号
子句“且图级异常分数 0.7992”“另有两个响应高于 0.75 的候选”被检查器 `misattributed_value`
误报（子句切分后失去前文 TruFor 主语；数值实际均属/接近已投递 TruFor 字段）；模型按反馈
纠正后最终通过。该项是 §14.163 检查器未覆盖的新措辞残余误报；为保持与 A/B 对照代码一致，
本轮未修改检查器，已记入 KNOWN_ISSUES §AD。D 四轮 evidence 全部 pass 12/12；D 的
format 重试/截断均为 2（模型重复退化，§14.163 定向纠正后恢复，原始输出/预算 2048 未改），
无结构修复篡改；D 的固定 `verdict_validation_failed=1` 为 Glide 的
Uncertain/Tampered 非法组合（A 旧结果也出现同类问题），其 synthesis 按协议跳过，其余
11 张完成；所有 D 轮 PIM 复核 3/12（probe→trufor 9，probe→trufor→pim 3），专家调用均值
2.25；C 专家调用均值 2.00/2.08/2.00，PIM 0/1/0。

调查/合成预算：C/D 所有轮次 investigation `max_new_tokens=2048`、synthesis `1024`
（从轨迹/format 元数据统计一致），无 4096 预算；`protocol_violations=0`；C/D
prompt tokens 与本地 processor 全部匹配。

### 4.3 与 A/B 对照及跨后端标签一致性

同 12 张样本跨后端逐样本一致数（D 取 D1；D1–D4 输出完全相同）：

| pair | verdict同 | local同 | joint同 | order同 | bbox同 |
|---|---:|---:|---:|---:|---:|
| A vs D | 11/12 | 8/12 | 8/12 | 10/12 | 10/12 |
| B vs D | 9/12 | 8/12 | 7/12 | 8/12 | 8/12 |
| C1 vs D | 11/12 | 6/12 | 6/12 | 9/12 | 9/12 |
| D1 vs D4 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 |

C 三轮与 A 的 verdict 同 12/11/11、local 同 8/9/8、joint 同 8/8/8、order 同 11/12/11；
D 稳定输出与 A 存在固定差异，不要求逐字相同，但说明 BI 的确定性不自动等于更高准确率；
D 单次固定输出的 local 正确 6/12、bbox 0.1423/hit 0.4 低于 A 串行 8/12、0.2743/0.6，也
低于 C 的均值（overall 10.67/12、local 8.67/12、both 8/12）。

### 4.4 性能：服务墙钟、吞吐、缓存、GPU 与加速比

| run | total wall s | cold start s | batch elapsed s | images/h (total/batch) | session elapsed mean s | TTFT mean s | decode tok/s mean | agg decode tok/s | agg prefill tok/s (approx) | Prefix Cache hit(server/client) | GPU util mean/max % | GPU mem max MB |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---|---:|---:|
| A 14163 (参考 wall 921.75s, elapsed sum 911.44s) | — | — | — | — | 75.95 | 1.144 | 33.34 | 32.37 | 12210 | — | 92.1/100 | 26637 |
| B 14163 (vLLM0.13 c4) | 344.10 | 46.13 | 297.88* | 125.5/145.0* | 79.16 | 0.919 | 37.78 | 36.01 | 15119 | 78.4%/78.4% | 80.2/100 | 39997 |
| C1 | 355.42 | 75.08 | 280.22 | 121.6/154.2 | 67.73 | 0.678 | 40.09 | 39.06 | 20317 | 77.7%/77.7% | 78.4/100 | 39017 |
| C2 | 291.84 | 39.06 | 252.71 | 148.0/171.0 | 64.56 | 0.746 | 39.47 | 38.53 | 18440 | 77.3%/77.3% | 84.7/100 | 38543 |
| C3 | 249.11 | 38.04 | 211.03 | 173.4/204.7 | 59.89 | 0.761 | 39.13 | 38.14 | 17958 | 77.4%/77.4% | 83.5/100 | 38543 |
| D1 | 699.61 | 50.05 | 649.52 | 61.8/66.5 | 171.27 | 0.733 | 16.35 | 15.98 | 19641 | 77.7%/77.7% | 92.2/100 | 38679 |
| D2 | 700.87 | 51.06 | 649.78 | 61.6/66.5 | 171.15 | 0.715 | 16.35 | 15.98 | 20137 | 77.7%/77.7% | 92.1/100 | 38679 |
| D3 | 701.67 | 52.06 | 649.58 | 61.6/66.5 | 171.08 | 0.720 | 16.37 | 15.99 | 19977 | 77.7%/77.7% | 91.9/100 | 38679 |
| D4 (逆序) | 613.58 | 50.06 | 563.48 | 70.4/76.7 | 169.71 | 0.776 | 16.72 | 16.15 | 18532 | 77.7%/77.7% | 91.7/100 | 38357 |

\* B 行 batch elapsed 使用 §14.163 报告口径 297.876s（CSV/表参考含冷启动 344.1s）；C/D 的
batch 为批处理墙钟，total 为启动+批处理总墙钟。TTFT 为客户端/服务端 per-request 指标汇总；
prefill 吞吐为近似 `sum(input_tokens)/sum(ttft)`，仅用于同口径相对比较。

- **BI 开销（D1–D3 同序 vs C1–C3，同版本同配置仅切换 BI）**：总墙钟均值
  700.72s vs 298.79s = **2.35×**；batch 649.63s vs 247.98s = **2.62×**；session elapsed
  均值 171.17s vs 64.06s = **2.67×**；decode tok/s 均值 16.35 vs 39.56 = off/on **2.42×**；
  aggregate decode off/on 2.41×；TTFT 0.72s vs 0.73s = **0.99×**（基本持平）；
  吞吐 images/h(batch) 66.5 vs 176.6 = off/on 2.66×。BI 代价主要来自 persistent Triton
  matmul decode（与源码中 Qwen3-VL-8B 形状未命中 Ada tuned 表、使用默认 64x64x32 配置一致）。
- **相对原始 A 串行加速**：C 3 轮总墙钟均值 298.79s → 921.75/298.79 = **3.08×**
  （batch 248.0 vs A elapsed sum 911.44 = 3.68×）；D1–D3 均值 700.72s → **1.32×** 总墙钟
  （batch 649.63 vs 911.44 = **1.40×**）；D4 逆序 613.58s → 1.50× 总墙钟 / 1.62× batch。
  D 相对旧 B（0.13 BI off 总墙钟 344.1s）较慢约 2.04×，但这是用约 2× 时间换取 100%
  会话/顺序可复现性；C 相对 B 同配置版本升级约 1.15× 总墙钟/1.20× batch（单次计时参考，
  非同轮 A/B 对照）。
- **版本升级 vs Batch Invariance**：0.13→0.35（C vs B）提升 prefill/decode 单次吞吐
  （TTFT 0.919→0.728s，decode 37.8→39.6 tok/s）、C 3 轮准确率 overall 11/11/10、local
  9/8/9（B 10/8/7、8/8/8）；但 C 仍原始文本/生成 token 全同 0/12、标签仅 10/12 全一致，
  不可复现问题未被版本升级解决。D（BI on）解决全部自复现与顺序不变性（12/12 四轮完全
  一致），代价是 decode 约 2.4× 变慢、TTFT 持平、且固定输出相对 A/B/C 有差异和
  Glide 固定 vvf/synthesis skip（1/12）。Prefix Cache 在 C/D 均约 77.3–77.7% 命中，
  连续批处理 c4 正常且 D4 逆序调度仍完全一致，说明可同时保留 Prefix Cache 和连续批处理。

## 5. 明确结论（回答用户问题）

1. **RTX 4090 能否正常启用官方 Batch Invariance？** 能。使用 vLLM 0.35.0 官方
   `VLLM_BATCH_INVARIANT=1`、FLASH_ATTN（FA2）、SM89 上 Triton persistent matmul 覆盖，
   运行时探测、服务进程环境、日志和固定请求/Agent 实测均证实生效；vLLM 0.13.0 官方
   要求 CC>=9.0，不适合本机。
2. **Qwen3-VL 多图、多轮 Agent 是否满足批次不变性？** 在本配置（0.35.0 + RTX4090 +
   FLASH_ATTN + Prefix Cache + 原图像/证据/提示词）下实测满足：4 图 TruFor 证据、6 图 PIM
   多专家证据、多轮工具/LAST CHECK/synthesis 固定请求在单请求/并发2/并发4/逆序/长短混合/
   冷热缓存全部 150/150 对一致；12 张 Agent 会话 D 四轮含逆序 12/12 完全一致。官方文档
   只验证单图/视频，因此这是本机本配置的实测兼容性结论，不宣称超出该配置的通用保证。
3. **多轮重复及改变批次顺序后最终标签/工具路径能否稳定复现？** 能（D 组）：总体标签、
   局部标签、联合标签、首调、完整专家路径、模型轮次、bbox、全部模型调用原始文本/生成
   token、synthesis 状态与证据检查状态在 D1–D4（含 D4 逆序）12/12 完全一致；C（BI off）
   与旧 B1–B3 均不稳定（原始文本全同 0/12）。
4. **版本升级和 Batch Invariance 分别带来什么改善？** 版本升级（0.13→0.35 BI off）带来
   吞吐/延迟改善（TTFT 更低、decode 更高、C 单次墙钟约 298.8s vs B 344.1s）和部分单次
   准确率/证据状态改善，但不解决批次不可复现（C 文本/token 全同仍 0/12）。BI 带来
   100% 自身可复现与批次/顺序不变性，并保留 Prefix Cache/连续批处理；代价是 BI on 相对
   C 总墙钟约 2.35×、batch 2.62×、decode 2.42×，固定输出与 A/B/C 不同（可能有利/不利，
   本 12 张单次 D local/定位低于 A）。
5. **开启 BI 后能否保留 Prefix Cache 和连续批处理加速？** 能。FLASH_ATTN 下 Prefix
   Cache 保持开启且 C/D 命中率约 77.3–77.7%（阶段1 热缓存命中 99.81%），并发4连续批处理
   正常运行，D4 逆序调度仍 100% 一致；BI 主要损失在 decode 算力（约 2.4×），prefill/TTFT
   基本不变，仍有批处理相对串行加速。
6. **相比原始串行实际还能保留多少加速？** D1–D3 同序平均总墙钟 700.7s vs A 921.75s
   保留约 **1.32×** 总墙钟加速（batch 649.6s vs A elapsed sum 911.4s 约 **1.40×**）；
   D4 逆序总墙钟 613.6s 约 1.50×（batch 1.62×）；C（BI off）保留约 3.08× 总墙钟/
   3.68× batch。BI 后仍高于 1×，但明显低于旧 BI off 的 2.6–3.1×。
7. **是否值得作为正式深判批量推理候选、进入下一轮 60 图回归？** 值得作为**下一轮 60 图
   回归的实验候选**（具备官方 BI、RTX4090 可用、多图/多轮可复现 100%、保留 Prefix Cache
   与连续批处理、相对 A 仍有 1.3–1.4× 加速、证据检查 12/12 pass、格式重试可由 §14.163
   恢复、预算参数不变）。但**不建议本轮直接切换正式默认或合并 main**：原因包括 12 张
   固定输出 local 正确/定位低于 A（6/12 vs 8/12，bbox 0.1423 vs 0.2743）、固定输出与 A/B/C
   存在差异、Glide 固定 vvf/synthesis skip 1/12、BI 带来 2.35× 总墙钟/2.62× batch 代价、
   C1 检查器残余误报需后续修复，且 12 张样本量小；需下一轮 60 图回归（A 串行 vs D BI on）
   复核准确率/定位/证据与耗时后再决定是否正式采用。

## 6. 产物与复现命令

- 修改代码：`scripts/analyze_validation_14163.py`（历史键名映射/CSV 重新生成）、
  `utils/parser.py`（删除重复 `validate_tag_structure`）；新增实验脚本：
  `scripts/build_fixed_requests_14164.py`、`scripts/probe_bi_runtime_14164.py`、
  `scripts/vllm_14164_common.py`、`scripts/run_batch_invariance_14164.py`、
  `scripts/analyze_batch_invariance_14164.py`、`scripts/run_14164_validation.py`、
  `scripts/analyze_validation_14164.py`；新增测试 `tests/test_engineering_fixes_14164.py`。
- 实验目录：`environment/`（调研/环境/安装日志/官方文档快照/运行时探针/requirements）、
  `fixed_requests/`（manifest+10 请求 JSON+22 PNG 图片）、
  `fixed_requests_stage1/{off,on}/`（服务日志/环境快照/runs.jsonl/events.jsonl/指标/汇总）、
  `C1..C3/`、`D1..D4/`（records/traces/perf_calls/server_metrics/group_meta/log）、
  `analysis/`（`batch_invariance_stage1.{json,md}`、
  `batch_invariance_stage1_requests.csv`、`validation_comparison_14164.{json,md}`、
  `validation_per_sample_14164.csv`）、`logs/`（各轮命令/控制台/进度）、`run_config.json`。
- **测试结果**：定向回归 174 passed（含新增 `tests/test_engineering_fixes_14164.py` 4 项、
  §14.163 19 项、parser/protocol/controller/evidence/fast 等）；全量 `pytest -q`
  **1993 passed, 6 skipped, 2 warnings in 72.90s**（退出码 0）。
- 复现命令：
```bash
cd /root/autodl-tmp/innovation_project
python scripts/build_fixed_requests_14164.py
/root/autodl-tmp/vllm_env_14164/bin/python scripts/probe_bi_runtime_14164.py --mode off
/root/autodl-tmp/vllm_env_14164/bin/python scripts/probe_bi_runtime_14164.py --mode on
python scripts/run_batch_invariance_14164.py --modes off,on
python scripts/analyze_batch_invariance_14164.py
python scripts/run_14164_validation.py --rounds C1,C2,C3,D1,D2,D3,D4
python scripts/analyze_validation_14164.py
pytest -q tests/test_engineering_fixes_14164.py tests/test_engineering_fixes_14163.py tests/test_parser.py
pytest -q
```
（A_14163 与 B_14163 结果直接复用 §14.163 产物，不在本轮重跑。）

## 7. 后续安排（本轮仅记录，不实施）

1. vLLM Batch Invariance 的正式化与确定性推理：下一轮 60 图 A 串行 vs D（BI on）
   回归，确认准确率/定位/证据/耗时；评估 tuned matmul 配置/性能优化及固定输出偏移。
2. 原 200 图扩大对照（工程修复与 BI 候选稳定后，按原 200 图口径进行 A/B/D 对照）。
3. 整合 §14.145–§14.155 的有效深判策略（筛选、回归、消融，不破坏现有调查/结案协议）。
4. 新 200 图独立泛化评测（独立于开发/调参集，评估工程修复与后续策略）。
5. SFT 及后续消融实验（在工程基线、确定性后端与评测口径稳定后开展）。

## 8. 已知残余问题（详见 KNOWN_ISSUES §AD）

- **新发现检查器残余误报**：C1 eb016 报告逗号子句失去专家主语后触发
  `misattributed_value`（0.7992 / 0.75），纠正后通过；不影响 D（D 无此输出），但属
  §14.163 检查器待修工程问题。
- **D 固定输出差异/性能/模型判断**：BI 自身完全可复现，但相对 A 固定差异（joint 8/12）
  与 local/bbox 偏低；Glide 固定 `Uncertain/Tampered` 非法组合导致 vvf/synthesis skip；
  BI 性能代价约 2.35× 总墙钟/2.62× batch；decode 受未命中 Ada tuned matmul 表影响。
- **模型自身证据判断问题**（水印/自然结构强候选、方位一致性、synthesis 语义检查等）
  仍未处理，正式评测仍需人工复核。
