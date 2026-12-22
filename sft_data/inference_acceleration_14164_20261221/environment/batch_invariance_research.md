# §14.164 Batch Invariance 研究与环境确认

生成日期：2026-12-21（实验目录 `sft_data/inference_acceleration_14164_20261221`）。
本文件记录正式安装前的官方文档/源码核对、硬件与模型兼容性判断，以及实际安装后在本机
RTX 4090 SM89 上的运行时探测结果。

## 1. 资料结论（官方文档与原始研究）

资料快照保存在 `environment/official_docs/`：

- Thinking Machines《Defeating Nondeterminism in LLM Inference》
  (`thinkingmachines_nondeterminism.txt`)：LLM 推理不可复现的主要原因是数值计算顺序随
  batch / 矩阵形状改变：GEMM 的 tiling、split-K、BF16 累加顺序，attention 的 split-KV、
  batch 下 kernel 调度，以及 RMSNorm/softmax 等归约的实现。只固定请求内容或固定随机种子
  不能消除这些随批次组成的差异；需要 batch-invariant 的确定性 kernel（固定 K 分块/固定
  累加顺序、attention 单 split 等），并用实际多批次输出验证。通常有吞吐/延迟代价。
- vLLM 0.13.0 官方文档
  (`vllm_0.13.0_batch_invariance.txt`)：`VLLM_BATCH_INVARIANT=1` 启用；硬件要求
  **compute capability >= 9.0**（H100/H200/B100/B200）；测试模型列表为文本模型
  （DeepSeek、Qwen3 dense/MoE、Llama3 等），未列出 Qwen3-VL。因此 0.13.0 官方不支持
  RTX 4090 SM89，也不保证 Qwen3-VL 多模态。
- vLLM 0.35.0 官方文档
  (`vllm_0.35.0_batch_invariance.txt`)：PyPI 最新 stable 0.35.0（2026-12-08 发布，
  Python >=3.11,<3.15）；硬件要求 **NVIDIA compute capability >= 8.0**；测试模型列表
  含 Qwen3-VL 2B/4B Instruct（单图与视频输入），**未列 8B**。
- 最新开发文档（main/latest，页面日期 2026-12-17，
  `vllm_latest_batch_invariance.txt`)：NVIDIA >= 8.0；测试模型列表已列出
  `Qwen/Qwen3-VL-8B-Instruct`，但括号明确为 **single image and video inputs**，未列出
  多图输入；多图/多轮工具证据需要自行兼容性验证。文档同时指出：
  - 实现使用确定性 kernel、禁用会引入非确定性的优化；CUDA 上 bf16 未量化 forward
    linear 在有调优表时使用 tuned matmul，Hopper 未调优形状使用 generic M-bucket；
    tuned 形状配合 breakable CUDA graphs，可 `VLLM_USE_BREAKABLE_CUDAGRAPH=0` 关闭。
  - 多模态视觉 attention：`FLASH_ATTN` encoder backend 在 Hopper FA3 时 BI 禁用
    Split-KV；B200 上版本选择器改用 FA2。
  - 启用 BI 可能影响性能；这是保证可复现性的有意取舍。

**版本选择**：按“优先满足当前硬件和模型要求的官方稳定版本”原则，选择 PyPI 最新 stable
**vLLM 0.35.0**，独立安装到 `/root/autodl-tmp/vllm_env_14164`；保留正式 Transformers
环境（Python 3.12.3 / torch 2.5.1+cu124 / transformers 5.14.0）与旧 vLLM 0.13.0 实验环境
`/root/autodl-tmp/vllm_env_14160` 不动。稳定版官方只明确测试过 Qwen3-VL 2B/4B 单图/视频，
8B 与多图未列入官方验证清单，因此先做小规模兼容性验证并记录（第一阶段/第二阶段）。

## 2. 0.35.0 源码与本地硬件核对

安装的 vLLM 0.35.0 源码（sdist 与站点包一致）关键路径：

- `vllm/model_executor/determinism/batch_invariant.py`
  - `init_batch_invariance()`：resolve tuned matmul configs、调用
    `override_envs_for_invariance()`、`enable_batch_invariant_mode()`，并设置
    TF32 为 ieee。
  - `override_envs_for_invariance()` 设置 `VLLM_ALLREDUCE_USE_SYMM_MEM=0`、
    `CUBLAS_WORKSPACE_CONFIG=:4096:8`、`VLLM_USE_AOT_COMPILE=0`、NCCL 确定性参数，
    并设置 `torch._inductor.config.batch_invariant=True`（若该版本提供）。
  - `enable_batch_invariant_mode()` 在 CUDA SM80 family（包含 RTX 4090 SM89）安装
    `aten::mm/addmm/matmul/linear` 的 Triton persistent matmul 覆盖；另有
    softmax/log_softmax/mean.dim/bmm 的确定性覆盖；关闭 bf16/fp16 reduced-precision
    reduction，首选 cuBLASLt；SM89 有专门 shared-memory 安全 block size 调整注释
    （`SM89 N=1 fp32 ... >101376`）。
  - Triton persistent matmul 沿 K 维固定分块顺序、FP32 accumulator，因此相同 token
    在不同 batch/M 下行相同。
- `vllm/model_executor/determinism/batch_invariant_configs.py`
  - 架构族 `ada`（SM89）tuned matmul 表只包含 hidden=2048 系列的 5 个形状
    `(12288,2048),(2048,6144),(4096,2048),(151936,2048),(2048,2048)`；Qwen3-VL-8B
    的文本层形状（hidden=4096, intermediate=12288，QKV N=6144、o 4096x4096、
    gate_up 24576x4096、down 4096x12288、lm_head 151936x4096）不在 tuned 表中，
    使用默认 M-bucket 配置（`BLOCK_M/N/K=64/64/32, GROUP_SIZE_M=8, warps=4,
    stages=2`）。这预计意味着 SM89 上 Qwen3-VL-8B 的 BI 性能代价可能较大，需实测。
- `vllm/v1/attention/backends/flash_attn.py`、`triton_attn.py`：
  `supports_batch_invariance()` 返回 True；`FlashAttentionBackend` 在 BI 下 metadata
  builder 固定 `max_num_splits=1` 并禁用 AOT schedule；`fa_utils.py` 在 BI 下禁用 FA4
  （版本 4 具有 batch-shape 相关调度），SM89 本身只支持 FA2（`flash_attn_interface.py`：
  FA2 >= SM80，FA3 仅 SM90，FA4 仅 SM90/100/110）。因此本机实际为 **FlashAttention 2**。
- `vllm/model_executor/layers/attention/attention.py`：BI + Prefix Cache 仅在
  `FLASHINFER` / `TRITON_MLA` 后端不兼容并自动关闭 Prefix Cache；**FLASH_ATTN 可与
  Prefix Cache 同时使用**，本实验选择 FLASH_ATTN 保持 Prefix Cache 开启。
- `vllm/model_executor/layers/attention/mm_encoder_attention.py` 与
  `vllm/v1/attention/ops/vit_attn_wrappers.py`：Qwen3-VL 视觉 encoder 的
  `MMEncoderAttention` 根据 `get_vit_attn_backend()` 选择 backend；0.35 中 SM89
  支持列表首选 FLASH_ATTN，视觉 attention 与语言模型都走 FLASH_ATTN（见启动日志
  `attention | 63 | FLASH_ATTN | visual.blocks.[0-26]..., language_model...`）。
  `vit_flash_attn_wrapper` 只在 `fa_version == 3` 且 BI 时设置 `num_splits=1`；
  SM89 上 FA2 不使用 FA3 split-KV 路径。多图场景仍可能存在视觉预处理/kernel 的批次
  相关差异，因此必须用真实多图请求实测而不是只依据源码推断。
- CUDA Graph / torch.compile / Chunked Prefill：0.35 默认 `enable_chunked_prefill=True`；
  本机实际配置（启动日志）为 `max_num_batched_tokens=8192`、`chunked_prefill` 开启、
   decoder `cudagraph_mode=FULL_AND_PIECEWISE`、capture sizes `[1,2,4,8]`、
  `compile_mm_encoder=False`、`cudagraph_mm_encoder=False`；
  `use_breakable_cudagraph=False`（Qwen3-VL-8B 形状未命中 Ada tuned 表，未触发自动
  breakable 开关）。BI 的确定性不依赖关闭 chunked prefill 或 prefix cache。
- 依赖限制：0.35.0 要求 `torch==2.14.0`（cu13 wheel），与旧环境不同；模型权重仍是同一
  Qwen3-VL-8B-Instruct snapshot `0c351dd0...`（BF16 未量化，未修改权重/提示词/采样参数）。
  新环境安装后 `vllm` 启动提示 `FlashInfer kernels are disabled`（缺少
  `flashinfer-cubin` 与可用 `nvcc/ninja`）；本实验显式使用 `--attention-backend FLASH_ATTN`
  和 greedy 采样，不依赖 FlashInfer attention；日志中 top-p/top-k sampler 回退不影响
  temperature=0 greedy 行为，已在启动日志记录。

## 3. 本机实际运行时探测（安装后）

独立进程探测脚本：`scripts/probe_bi_runtime_14164.py`，结果：
`environment/bi_runtime_probe_off.json` / `bi_runtime_probe_on.json`。

- 硬件/软件：RTX 4090 47.37 GiB，compute capability `[8, 9]`；Python 3.12.3；
  vLLM 0.35.0；torch 2.14.0+cu130；transformers 5.25.1；tokenizers 0.23.3；
  Triton 3.8.0；FlashInfer Python 0.7.6.post1（cubin 缺失）。
- **BI off**：`envs_flag_after=False`，`batch_invariant_mode_after=False`；
  `allow_bf16_reduced_precision_reduction=True`；`matmul.fp32_precision=none`；
  `cudnn.conv.fp32_precision=tf32`。对 Qwen3-VL-8B 形状 `M=6144,K=4096,N=1` 的 BF16
  linear：M=1 单行 vs batch37 的同一行 **不相等**（max abs diff `0.00390625`），
  vs batch4 max abs diff `0.015625`；同形状单请求重复执行相等。
- **BI on**：`init_batch_invariance()` 后 `envs_flag_after=True`、
  `batch_invariant_mode_after=True`；环境变为
  `VLLM_ALLREDUCE_USE_SYMM_MEM=0`、`CUBLAS_WORKSPACE_CONFIG=:4096:8`、
  `VLLM_USE_AOT_COMPILE=0`、`NCCL_LAUNCH_MODE=GROUP`、`NCCL_PROTO=Simple`、
  `NCCL_NTHREADS=1`；`allow_bf16/bf16_reduced_precision_reduction=False`、
  `matmul.fp32_precision=ieee`、`cudnn.conv.fp32_precision=ieee`。
  同一 `M=6144,K=4096,N=1` linear：M=1 vs batch37 **逐位相等**（max diff `0.0`），
  vs batch4 逐位相等；RMSNorm 对比亦相等。
- tuned matmul 配置：`tuned_matmul_arch_family=ada`，设备 tuned 表键为
  `225/226` hidden=2048 形状；Qwen3-VL-8B 的 6144x4096 等形状全部 `is_default=True`；
  Qwen3-1.7B 形状 `(4096,2048)` 等命中 tuned 配置。这与第 2 节源码核对一致。
- vLLM 服务端实际生效证据（阶段 1 记录）：server 进程与 EngineCore 进程的
  `/proc/<pid>/environ` 均包含 `VLLM_BATCH_INVARIANT=1`（或 0）；服务启动日志显示
  `Using FlashAttention version 2`、63 层全部 `FLASH_ATTN`（27 个 visual block attention
  + 36 个 language layer attention）、chunked prefill 8192、Prefix Cache 开启；
  固定请求全部返回的 `prompt_token_ids` 与本地正式环境 processor token IDs 逐 token
  一致；阶段 1 的 off/on 固定请求一致性实测用于最终确认实际生效（见
  `analysis/batch_invariance_stage1.md`）。

## 4. 方案边界

- 保持原始 Qwen3-VL-8B-Instruct 权重、BF16、greedy/temperature=0/non-thinking、
  investigation 2048 / synthesis 1024、原有系统提示词/工具协议/专家池/阈值/
  证据缓存/§14.163 修复；不降低分辨率、不减少证据、不限制工具调用。
- 实验配置：`VLLM_BATCH_INVARIANT` 用真实进程环境变量在启动前设置；
  `--attention-backend FLASH_ATTN`；`--enable-prefix-caching`；连续批处理
  `--max-num-seqs 4 --max-num-batched-tokens 8192`；`--seed 0`；`--generation-config vllm`。
- 阶段 1 使用 `VLLM_SERVER_DEV_MODE=1` 仅为了调用 `/reset_prefix_cache`、
  `/reset_mm_cache`、`/reset_encoder_cache` 精确制造冷缓存对照；阶段 2 生产式运行关闭该
  调试模式，仅保留 fresh server per round。
