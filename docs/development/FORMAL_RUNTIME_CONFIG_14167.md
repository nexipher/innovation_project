# §14.167 正式推理运行配置（深判 A/C/D + 快判批量）

本文件记录自 `codex/deep-inference-acceleration` 合并入 `main`（合并提交见 `git log` / `plan.md §14.167` / `claude_operation_log.md`）后的正式运行配置。三种深判运行方式沿用 §14.166 在固定原 200 图上的实测参数；所有配置共用未改动的鉴伪策略、专家工具池（PROBE/TruFor/PIM）、提示词、控制器、证据校验（含 AD-1 修复 `bb01f818`）和独立 synthesis。未修改提示词、调查流程、裁决逻辑；未迁入 §14.145–§14.155 深判策略实验。

## 1. 深判 A/C/D 正式配置

| 配置 | profile | 引擎/参数 | 用途 |
|---|---|---|---|
| **A**（默认） | `deep_serial_a` | Transformers 原始串行，concurrency=1，`release_mode=per_sample`，不启用实验性 Prefix Cache；单图入口 `main.py` 保持原默认行为 | 默认配置、正式质量基线、单图交互 |
| **C** | `deep_vllm_c` | vLLM 0.35（`/root/autodl-tmp/vllm_env_14164`），concurrency=4，`FLASH_ATTN`，`--enable-prefix-caching`，`VLLM_BATCH_INVARIANT=0`（Batch Invariance 关闭）；`max_model_len=65536`、`gpu_memory_utilization=0.78`、`max_num_seqs=4`、`max_num_batched_tokens=8192`、`limit_images=16`、`mm_processor_cache_gb=4.0`、`seed=0` | 快速开发、批量实验（不保证逐次复现） |
| **D** | `deep_vllm_d` | 同 C，但 `VLLM_BATCH_INVARIANT=1`（Batch Invariance 开启） | 后续大规模批量评测的优先配置（可复现；与 A 存在固定输出差异，见已知问题） |

三种深判配置共同的模型/输入/流程：`Qwen/Qwen3-VL-8B-Instruct` 固定 revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`、BF16、greedy temperature=0、non-thinking、调查 max_new_tokens=2048、独立 synthesis max_new_tokens=1024、deep 模式、工具集 `("probe","trufor","pim")`、`last_check=True`、`candidate_exclusion=True`。快判（fast）配置与 `main.py` 默认入口保持不变；`default_serial` 与 `fast_batch_c6`（并发 6）保持原参数。

代理/夹具：`mllm/runtime_profiles.py` 定义 `DEEP_PROFILES`（A/C/D）、`PROFILES`（含 `default_serial`、`fast_batch_c6`、`deep_serial_a`、`deep_vllm_c`、`deep_vllm_d`）和 `resolve_deep_profile_name`；`scripts/run_deep_profile.py` 是正式深判启动入口。该入口仅导入标准库/纯配置，不导入 vLLM；未安装 vLLM 的环境仍可使用 A（`main.py` 或 A profile）。C/D 仅在显式选择 profile/显式传 `--batch-invariant`/`--no-batch-invariant` 并调用隔离 vLLM 环境时启用。

## 2. 实际启动命令

以下命令中的 `<...>` 替换为实际路径；缓存目录 `--cache-dir` 指向 PROBE/TruFor/PIM 共享专家缓存（`trufor_raw`/`pim_raw`），`--probe-cache` 指向 PROBE JSON 缓存；`--samples` 为含 `samples` 列表的 JSON（如 §14.142 固定 200 图清单）。`FORENSIC_ALLOW_GPU=1` 为既有 GPU 授权开关（A 的 `run_perf_14156.py` 路径强制检查）。

### A：默认原始 Transformers 串行（单图交互）
```bash
FORENSIC_ALLOW_GPU=1 python main.py --image <image_path> --mllm qwen
```
默认不传 profile 时 `scripts/run_perf_14156.py` 仍保持原串行默认行为；正式批处理 A profile 命令：
```bash
FORENSIC_ALLOW_GPU=1 python scripts/run_deep_profile.py --profile A \
  --samples <samples.json> --out <out_dir> \
  --probe-cache <probe_cache.json> --cache-dir <baseline_cache_dir>
# 等价显式 runner：
FORENSIC_ALLOW_GPU=1 python scripts/run_perf_14156.py --profile deep_serial_a \
  --samples <samples.json> --out <out_dir> \
  --probe-cache <probe_cache.json> --cache-dir <baseline_cache_dir>
```
不传 profile 的原默认入口（自定义时）：
```bash
FORENSIC_ALLOW_GPU=1 python scripts/run_perf_14156.py --mode deep \
  --runtime baseline --release-mode per_sample --concurrency 1 \
  --samples <samples.json> --out <out_dir> \
  --probe-cache <probe_cache.json> --cache-dir <baseline_cache_dir>
```

### C：vLLM 0.35 c4，Prefix Cache 开，Batch Invariance 关
```bash
FORENSIC_ALLOW_GPU=1 python scripts/run_deep_profile.py --profile C \
  --samples <samples.json> --out <out_dir> \
  --probe-cache <probe_cache.json> --cache-dir <baseline_cache_dir>
```
等价的显式参数入口（使用 vLLM 0.35 隔离环境）：
```bash
FORENSIC_ALLOW_GPU=1 python scripts/run_vllm_14160.py \
  --samples <samples.json> --out <out_dir> \
  --mode deep --runtime vllm_http --concurrency 4 \
  --vllm-bin /root/autodl-tmp/vllm_env_14164/bin/vllm \
  --model-id Qwen/Qwen3-VL-8B-Instruct \
  --model-revision 0c351dd01ed87e9c1b53cbc748cba10e6187ff3b \
  --served-model-name qwen3-vl-8b \
  --max-model-len 65536 --gpu-memory-utilization 0.78 \
  --max-num-seqs 4 --max-num-batched-tokens 8192 \
  --limit-images 16 --mm-processor-cache-gb 4.0 --seed 0 \
  --no-batch-invariant --attention-backend FLASH_ATTN \
  --enable-prefix-caching --log-submit-events \
  --probe-cache <probe_cache.json> --cache-dir <baseline_cache_dir>
```

### D：vLLM 0.35 c4，Prefix Cache 开，Batch Invariance 开
```bash
FORENSIC_ALLOW_GPU=1 python scripts/run_deep_profile.py --profile D \
  --samples <samples.json> --out <out_dir> \
  --probe-cache <probe_cache.json> --cache-dir <baseline_cache_dir>
```
等价显式命令：将上一节 `--no-batch-invariant` 改为 `--batch-invariant`（其余相同；或 `--profile deep_vllm_d`）。

### 快判批量（保持现有配置不变）
```bash
FORENSIC_ALLOW_GPU=1 python scripts/run_fast_batch_c6.py \
  --samples <fast_samples.json> --out <fast_out_dir> \
  --probe-cache <probe_cache.json> --cache-dir <baseline_cache_dir>
# 等价：scripts/run_perf_14156.py --profile fast_batch_c6 ...
```
快判默认原始串行：`scripts/run_perf_14156.py --mode fast --runtime baseline --release-mode per_sample ...`；`fast_batch_c6` 为原有 shared_batch/concurrency=6 批量配置（未改参数）。

### 检查命令/测试（不加载 GPU）
```bash
python scripts/run_deep_profile.py --profile A --samples /tmp/samples.json --out /tmp/out --dry-run
python scripts/run_deep_profile.py --profile C --samples /tmp/samples.json --out /tmp/out --dry-run
python scripts/run_deep_profile.py --profile D --samples /tmp/samples.json --out /tmp/out --dry-run
python scripts/run_fast_batch_c6.py --samples /tmp/samples.json --out /tmp/out --dry-run
pytest -q tests/test_runtime_profiles_14159.py tests/test_runtime_profiles_14167.py
```

## 3. §14.166 正式对照结果（原 200 图，直接复用不重跑）

| 组 | 总体正确 | 局部检出 | 局部误报 | 吞吐加速 |
|---|---:|---:|---:|---:|
| A | 162/200 | 35/60 | 10/140 | 1.00×（基线） |
| C | 156/200 | 29/60 | 13/140 | 4.20× |
| D | 160/200 | 30/60 | 8/140 | 2.06× |

来源：`sft_data/inference_acceleration_14166_20261221/analysis/EXPERIMENT_REPORT.md`、`five_group_comparison.*`、`paired_stats.*`。

## 4. 已知问题（保留）

1. 不同推理后端存在逐图裁决差异：A 与 D 有 27 张总体标签、74 张局部标签发生变化；BI 改善重复推理稳定性，但不保证与 Transformers 输出一致。
2. 加速配置下局部检出有所下降（C 29/60、D 30/60，对比 A 35/60）。
3. 深判首调仍高度集中于 PROBE，PIM 主动调用率较低，局部强证据采纳仍有改善空间。
4. 历史记录中的检查器边界残留（§AF-1，阈值措辞类启发式误报）按原样保留于 `KNOWN_ISSUES.md`，不属于本轮新改动；AD-1（连续候选 ID、阈值比较与实测值区分、括号内候选作用域、跨分句专家归属）已标记修复。

## 5. 后续计划（仅记录）

复盘 §14.145–§14.155 深判策略实验 → 优化自主调查与局部证据融合 → 新 200 图跨领域评测 → 冻结 SFT Base → 开展 SFT 和千图横向评测。本轮完成合并与文档更新后停止，不迁入 §14.145–§14.155 策略改动，不调整提示词/调查流程/裁决逻辑，不开展新评测和 SFT。
