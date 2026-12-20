# §14.156 推理性能分析与加速实验（12 图快判/深判）

分支：`codex/inference-acceleration`（从 `origin/main` `5b32d5cd` 新建；不合并 `codex/deep-investigation-state` 的 §14.145–§14.155）。
本轮只做性能测量、独立推理层工程加速与 12 图快照对照；不改 Qwen3-VL-8B-Instruct 权重（`0c351dd0`）/BF16/greedy/non-thinking、提示词、图像与证据内容、专家权重/阈值、max_new_tokens（fast 1024 / deep 2048 / synthesis 1024）、控制器调查/裁决/独立 synthesis 策略，不训练、不跑新 200 图正式评测、不合并 main。

## 1. 代码与脚本

新增（不修改 main 原路径，baseline 作为基准/回退）：

- `mllm/perf_profile.py`：可选 profiling（`ProfiledQwen3VLClient` 包装原推理流程，只增加 CUDA Event/CPU 计时与 GPU 采样，不改变输入/生成参数）、`GpuSampler`、`PerfCollector`、环境信息。
- `mllm/inference_runtime.py`：独立共享推理层。
  - `SharedBackend`：一次加载的 Qwen3VL 权重/processor 被多个独立会话共享；协调线程按 `max_new_tokens` 收集多会话已准备请求、按短窗口与显存安全动态批量；左 padding + `attention_mask` + `mm_token_type_ids`；可选图像加载缓存；`_unpadded_sdpa_attention_forward` 在保持左 padding 语义的前提下按每行真实 token 后缀调用无 mask SDPA，避开 PyTorch SDPA 对 4D bool padding mask 的慢路径（B=1 无 padding 时自动委托原始实现）；显存安全估算包含输入 + 完整生成预算 KV 与激活余量，批量异常时回退单请求。
  - `SessionQwen3VLClient`：每会话独立客户端/对话/协议解析/格式重试/预算/日志，底层请求交给 `SharedBackend`。
  - `SessionExpertProxy`：线程安全共享已加载专家实例；按会话快照/恢复 TruFor `_last` 与 PIM `_last_map`、`last_artifact_layout`；PROBE 可读真实落盘测量缓存，否则真实运行。
  - `build_optimized_session` / `wrap_raw_experts`：构建与 main 相同配置的 `ForensicStateMachine`（fast/deep 的 first_look/last_check/candidate_exclusion 等与 `main.build_pipeline` 一致）。
- `scripts/benchmark_experts_14156.py`：12 图真实专家测量（PROBE 进程内、TruFor 子进程冷启动、PIM 进程内，另测 TruFor/PIM 缓存查找），写 `expert_measurements/`。
- `scripts/run_perf_14156.py`：12 图 fast/deep 基线（原 main 配置 + profiling）或优化版（`--runtime shared_batch`）运行器；逐调用 `perf_calls.jsonl`、批量事件 `perf_batch_14156/1`、GPU 采样、records/traces、failures、run_meta。`--real-experts` 可绕过 PROBE/TruFor/PIM 缓存做真实在线专家口径。
- `scripts/analyze_accel_14156.py`：汇总性能/阶段/行为对照到 `analysis/summary.json`、`per_image_comparison.{json,csv}`。
- `scripts/analyze_accel_14156_report.py`：生成 `analysis/report.md`、`analysis/hardware_estimates.json`。
- `tests/test_inference_runtime_14156.py`：CPU 单元测试（文本统计、专家代理快照隔离、TruFor layout、显存缩批、unpadded attention 与 masked 参考一致性）。

## 2. 12 图代表样本

`samples_12.json`：从原 60 图抽样，覆盖五个数据集（GenImage 2、MNW 2、AutoSplice 2、Columbia 2、EditBench 4）；Real 4 / Fake 8；edited 4 / unedited 8；真实图、整图生成图、局部编辑图、原图/编辑配对；快判与深判均覆盖单专家、双专家、三专家路径。

## 3. 专家缓存口径（重要）

- Agent 对照（baseline/optimized 12 图）默认使用 **缓存命中口径**：
  - TruFor/PIM 复用既有 `/root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache/{trufor_raw,pim_raw}`；
  - PROBE 使用本轮真实测量落盘 `expert_measurements/probe_cache.json`；
- 真实专家耗时单独由 `benchmark_experts_14156.py` 在 fresh 目录真实运行测量（`expert_measurements/expert_timings.json`、`fresh_cache/`），不把缓存查找耗时冒充专家推理；
- `--real-experts` 运行（若存在）将 `--cache-dir` 指到新空目录并禁用 PROBE 缓存，记录真实在线专家端到端耗时（含专家执行与模型/子进程加载）。

## 4. 复现命令

环境要求：`FORENSIC_ALLOW_GPU=1`；GPU 可用；专家权重路径与 `run_perf_14156.py` 中 `_setup_env` 默认一致。

```bash
cd /root/autodl-tmp/innovation_project
export FORENSIC_ALLOW_GPU=1

# 1) 真实专家测量（已运行）
python scripts/benchmark_experts_14156.py

# 2) 原版基线（已运行）
python scripts/run_perf_14156.py --runtime baseline --mode fast \
  --out sft_data/inference_acceleration_14156_20261220/baseline/fast
python scripts/run_perf_14156.py --runtime baseline --mode deep \
  --out sft_data/inference_acceleration_14156_20261220/baseline/deep

# 3) 优化版（shared_batch；并发 1/2/4）
for c in 1 2 4; do
  python scripts/run_perf_14156.py --runtime shared_batch --mode fast \
    --out sft_data/inference_acceleration_14156_20261220/optimized/fast_c$c \
    --concurrency $c --max-batch $c --batch-window-ms 500 \
    --memory-safe --image-cache --release-mode none --arm opt_fast_c$c
  python scripts/run_perf_14156.py --runtime shared_batch --mode deep \
    --out sft_data/inference_acceleration_14156_20261220/optimized/deep_c$c \
    --concurrency $c --max-batch $c --batch-window-ms 500 \
    --memory-safe --image-cache --release-mode none --arm opt_deep_c$c
done

# 4) 真实在线专家口径（已运行 fast；空 cache 目录 + 禁用 PROBE 缓存）
mkdir -p sft_data/inference_acceleration_14156_20261220/online_real_cache/cache_real_fast_c4/{trufor_raw,pim_raw}
python scripts/run_perf_14156.py --runtime shared_batch --mode fast \
  --out sft_data/inference_acceleration_14156_20261220/optimized/fast_c4_real_experts \
  --concurrency 4 --max-batch 4 --batch-window-ms 500 \
  --memory-safe --image-cache --release-mode none --real-experts \
  --cache-dir sft_data/inference_acceleration_14156_20261220/online_real_cache/cache_real_fast_c4 \
  --arm opt_fast_c4_real_experts

# 5) 分析与报告
python scripts/analyze_accel_14156.py
python scripts/analyze_accel_14156_report.py
```

## 5. 结果文件

- `expert_measurements/`：真实专家计时、PROBE 真实结果缓存、测量元数据；`fresh_cache/` 为测量时真实 TruFor/PIM npz 输出（约 105MB，未随分支提交，可由第 1 步重新生成）。
- `baseline/{fast,deep}/`：原版 12 图逐调用/批量/GPU 采样/records/traces/run_meta。
- `optimized/`：优化版并发配置运行目录（`fast_c1/c2/c4`、`deep_c1/c2/c4`，以及真实在线专家口径 `fast_c4_real_experts`）；深判 c4 首次 OOM 失败记录归档在 `failed_runs/deep_c4_pre_fix/`。
- `failed_runs/deep_c4_pre_fix/`：deep_c4 首跑 OOM（2 成功/10 失败、wall 541.056s）的 failures/records/backend_stats/traces/run_log.txt，供审计错误原因与修复对照。
- `analysis/`：`summary.json`、`runs_summary.csv`、`per_image_comparison.json/csv`、`report.md`、`hardware_estimates.json`。
- 真实在线专家运行使用的空缓存目录 `online_real_cache/` 为临时产物（未提交；专家实际计时在 `optimized/fast_c4_real_experts/records.json` 中）；开发过程 `smoke/` 已清理，非正式对照以 `baseline/`、`optimized/`、`analysis/` 为准。

## 5.1 实测结果速览（详见 `analysis/report.md`/`summary.json`/`runs_summary.csv`）

- 原版基线（当前 vGPU，缓存命中专家口径）：fast 12/12、0 failures，墙钟 424.553s，单图均值 34.55s/P50 22.81s/P95 80.93s，101.75 图/h，GPU decode 22.13 tok/s，峰值调用显存 23.71GB，GPU util 79.07%；deep 12/12、0 failures，墙钟 1680.693s，单图均值 139.12s/P50 143.19s/P95 198.27s，25.70 图/h，GPU decode 20.91 tok/s，峰值 27.51GB，GPU util 90.36%，synthesis 12/12、153.77s。
- **复现注意**：`opt_deep_c2` 为修复显存安全参数前的激进余量运行（峰值33.02GB、0 failures 但接近32GB上限）；当前代码中深判显存安全为保守参数（KV×1.35、激活余量8.5+1.5×(B−1)GiB、最大输入>20000不做多请求batch），重跑 c2 可能得到不同批量分布/墙钟；`opt_deep_c4` 是修复后重跑（峰值27.51GB、0 failures）。`opt_fast_c4`、`opt_fast_c2` 与基线/优化 c1 使用 fast 余量（KV×1.25、激活余量5+1×(B−1)GiB）。
- 优化版 fast 12 图：
  - c1：415.096s（1.023x），raw **12/12 完全一致**，0 行为变化（纯工程优化）；
  - c2：295.121s（1.439x），GPU decode 29.05 tok/s（1.313x），峰值 29.29GB，batch 2:14/1:6，行为字段变化 3/12；
  - c4：253.12s（1.677x），GPU decode 35.97 tok/s（1.625x），峰值 28.81GB，batch 均值 2.50，行为字段变化 5/12（含 51724 verdict Fake→Uncertain）；0 failures/0 protocol violations。
  - 真实在线专家实测（`fast_c4_real_experts`，空 cache + 禁用 PROBE 缓存 + 在线真实执行 PROBE/TruFor/PIM）：12/12、0 failures，墙钟 **307.509s**（较缓存命中 c4 253.12s 多 54.4s；相对基线缓存 424.553s 为 1.381x；在线实测专家计时合计 55.05s；行为字段变化 7/12）。
- 优化版 deep 12 图：
  - c1：1678.921s（1.001x），raw+synthesis **12/12 完全一致**，0 行为变化；
  - c2（修复前较激进显存余量）：1341.235s（1.253x），GPU decode 23.59 tok/s（1.129x），峰值 **33.02GB**（贴近32GB卡上限，不推荐作为稳定配置），行为字段变化 7/12；
  - c4（修复显存安全与 OOM 回退后重跑）：**1422.314s（1.182x）**，GPU decode 22.88 tok/s（1.094x），峰值 27.51GB，batch 2:11/1:48，0 failures/0 backend errors，行为字段变化 6/12；会话延迟高（含排队），不作为逐字一致替代。
- 运行错误记录：deep_c4 首跑在约 532s 出现 OOM 并因异常 traceback 持有张量+未先释放导致 10 例连锁失败（2 成功/10 失败，wall 541.056s）；原因、修复与原始失败目录 `failed_runs/deep_c4_pre_fix/` 见 `analysis/report.md` §4.1.1 与 `KNOWN_ISSUES.md` §V（V-13/V-14）。修复后 deep_c4 重跑成功。
- 结论：当前 32GB vGPU + HF 批量仅实现 fast 1.44/1.68x、deep 1.18/1.25x，未达 2–4x 目标；真实在线专家额外成本在 fast 实测约54s（并发下低于串行孤立计时）；批处理数值差异会改变部分样本标签/定位/调用，正式准确率评测不能直接替换 baseline/c1。

## 6. 解释与边界

- 基线/优化版使用同一 GPU（`NVIDIA vGPU-32GB`）、同一模型权重、同一提示与预算；基线单流与优化版单流（c1）在同一会话配置下用于验证纯工程优化（无批处理数值差异）。
- c2/c4 使用 BF16 批量 GEMM 与批量解码，属于批处理数值路径；若与原版 greedy 输出出现首次分歧，原因、样本与首次差异位置见 `analysis/report.md` §4.2 与 `per_image_comparison.*`，不将其隐瞒。
- 优化版不改变控制器调查/专家选择/证据投递/裁决或独立 synthesis 逻辑；不缓存/复用任何历史 MLLM 裁决、动作或生成文本；仅复用已加载权重/processor、图像 PIL 读取对象（按路径+mtime+size 校验）、专家真实测量缓存与每会话生成内部 HF KV cache。
- 当前 32GB vGPU 上批量解码受显存带宽/批量核效率与左 padding attention 路径限制；vLLM 评估与硬件估算见 `analysis/report.md` §6–§7（估算与实测分列）。
