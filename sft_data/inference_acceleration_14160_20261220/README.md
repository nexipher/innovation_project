# §14.160 深判推理加速实验目录（2026-12-20）

分支：`codex/deep-inference-acceleration`（基于 `origin/main` `c6a8d592`，未修改 main）。
目标：在不改变正式鉴伪策略/提示/图像分辨率/专家工具/轮次预算/独立 synthesis 的前提下，研究 Prefix Cache、vLLM 连续批处理与并发调度；先完成 §14.157 原12张代表样本对照，停在12图阶段等待确认。

## 1. 环境与模型

- GPU：NVIDIA GeForce RTX 4090 48GB（49140 MiB，sm89）；cgroup memory limit 77309411328。
- 正式系统环境未修改：Python 3.12.3 / torch 2.5.1+cu124 / transformers 5.14.0 / 无系统 vllm、flash_attn。
- vLLM 隔离环境：`/root/autodl-tmp/vllm_env_14160`（vLLM 0.13.0、torch 2.9.0+cu128、transformers 4.57.6，约11GB）；`vllm serve` 使用本地快照权重 `/root/autodl-tmp/models/Qwen3-VL-8B-Instruct/snapshots/0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`（revision `0c351dd0`），`--served-model-name qwen3-vl-8b`，BF16，greedy（temperature=0），`--generation-config vllm`。
- 生成参数保持：调查 max_new_tokens=2048，独立 synthesis=1024，non-thinking；PROBE/TruFor/PIM 权重阈值协议与缓存口径不变；未量化/缩提示/减图/减专家/取消报告。
- 完整配置/版本/命令：`run_config.json`；环境信息也写在每组 `run_meta.json`。

## 2. 样本与专家缓存

- 12图样本：`samples_12.json`（复制自 §14.157 `sft_data/inference_acceleration_14157_20261220/samples_12.json`）。
- Smoke 清单：`samples_smoke_long_short.json`（长多专家 `autosplice__51724__authentic` + 短样本 `autosplice__44747__edited`）。
- 标准专家测量缓存（A/B/C/D c2/c4/c6/cache-off 共用）：`--cache-dir /root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache`，`--probe-cache sft_data/inference_acceleration_14156_20261220/expert_measurements/probe_cache.json`。
- 真实在线专家：`D_vllm_c4_pc_on_real_experts` 使用空目录 `real_experts_cache/` + `--real-experts`（空 probe_cache），23次专家调用全部 `cached=False`（probe 10 / trufor 12 / pim 1），专家累计耗时130.59s、锁等待106.37s；缓存产物约104MB保留用于复核。

## 3. 目录结构

| 路径 | 内容 |
|---|---|
| `C_prefix_c1/` | C组：Transformers 单流 + 会话内 Prefix Cache（`run_meta.json`/records/perf/traces/gpu） |
| `D_vllm_c2_pc_on/` | D组：vLLM 并发2 + Prefix Cache 开（max_model_len=65536） |
| `D_vllm_c4_pc_on/` | D组：vLLM 并发4 + Prefix Cache 开（速度最佳主配置，max_model_len=65536） |
| `D_vllm_c6_pc_on/` | D组：vLLM 并发6 + Prefix Cache 开（max_model_len=65536） |
| `D_vllm_c4_pc_off/` | D组：vLLM 并发4 + Prefix Cache 关（同后端同并发开关对照） |
| `D_vllm_c4_pc_on_real_experts/` | D组：最佳配置 + 真实在线专家（gpu_memory_utilization=0.70，留显存余量） |
| `smoke/D_smoke_vllm_c1/` | vLLM 后端冒烟验证（长多专家+短样本） |
| `attempts/` | 40960 max_model_len 的旧/失败尝试（含 HTTP 400 失败记录），仅作过程审计，不参与最终分析 |
| `analysis/` | `prefix_analysis_14160.json`、`summary.json`、`per_image.json/csv`、`report.md`、`review_notes.md` |
| `logs/` | 各组启动/运行主日志（vLLM服务日志在各组 `vllm_server.log`） |
| `real_experts_cache/` | 真实专家运行生成的 TruFor/PIM 原始缓存（空目录启动，非复用缓存；约104MB `.npz` 留在本机磁盘，`.gitignore` 排除不提交，可由空缓存重跑复现） |
| `run_config.json` | 机器可读的完整配置/环境/命令/组元数据 |

A组（§14.157 `baseline48/deep`，916.274s）与B组（§14.157 `optimized/deep_c4`，828.341s）按同硬件/同代码/同缓存/同参数要求复用，不在本目录重复。C/D 均在本目录新跑。

## 4. 12图结果速览（详细见 `analysis/report.md`）

| 组 | 总墙钟s（含启动） | 服务墙钟s | 图/h | 总体正确 | 局部正确 | bbox IoU | 备注 |
|---|---:|---:|---:|---:|---:|---:|---|
| A 原始Transformers串行（复用） | 916.3 | 916.3 | 47.1 | 11/12 | 9/12 | 0.6184 | 同卡基线 |
| B Transformers并发4（复用） | 828.3 | 828.3 | 52.2 | 10/12 | 7/12 | 0.4759 | 1.11× |
| C Transformers前缀缓存单流 | 1007.3 | 1007.3 | 42.9 | 10/12 | 9/12 | 0.6184 | 命中64.1%，单流慢9%且漂移 |
| D vLLM并发2 + Cache开 | 507.3 | 463.1 | 85.2 | 11/12 | 7/12 | 0.4759 | 1.98×服务 / 1.81×总 |
| D vLLM并发4 + Cache关 | 513.8 | 469.6 | 84.1 | 11/12 | 9/12 | 0.2745 | 同并发对照，2个编辑bbox丢失 |
| D vLLM并发4 + Cache开 | 302.0 | 257.8 | 143.1 | 11/12 | 8/12 | 0.4759 | **3.55×服务 / 3.03×总，速度最佳** |
| D vLLM并发4 + Cache开 + 真实专家 | 364.6 | 322.4 | 118.5 | 11/12 | 9/12 | 0.6184 | 2.84×服务 / 2.51×总，显存峰值48.7GB |
| D vLLM并发6 + Cache开 | 327.8 | 285.7 | 131.8 | 11/12 | 10/12 | 0.6184 | 局部最优但长尾/漂移，3.21×服务 |

关键数字：vLLM prefix cache c4-on 命中 769,200/1,057,587 tokens（72.73%），首调跨会话系统前缀复用104,720 tokens；同并发开/关缓存：prefill总时间57.6s vs 181.5s，TTFT均值1.33s vs 2.77s，墙钟257.8s vs 469.6s（1.82×）。所有组首调 prompt/input_ids/pixel_values/grid/mm_type 哈希与A 12/12完全一致，vLLM逐请求prompt_tokens与服务端完全一致；同工具证据值0不一致；行为差异来自后端/并发数值路径对greedy轨迹的影响（5个D配置11/12样本有字段变化），不是输入协议或缓存复用内容错误。

## 5. 复现命令

```bash
cd /root/autodl-tmp/innovation_project
# Smoke（2样本）
python scripts/run_vllm_14160.py \
  --samples sft_data/inference_acceleration_14160_20261220/samples_smoke_long_short.json \
  --out sft_data/inference_acceleration_14160_20261220/smoke/D_smoke_vllm_c1 \
  --mode deep --concurrency 1 --arm 14160_D_smoke_vllm_c1 \
  --cache-dir /root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache \
  --probe-cache sft_data/inference_acceleration_14156_20261220/expert_measurements/probe_cache.json \
  --enable-prefix-caching
# C（Transformers单流前缀缓存）
python scripts/run_perf_14156.py \
  --samples sft_data/inference_acceleration_14160_20261220/samples_12.json \
  --out sft_data/inference_acceleration_14160_20261220/C_prefix_c1 \
  --mode deep --runtime baseline --release-mode per_sample --prefix-cache \
  --cache-dir /root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache \
  --probe-cache sft_data/inference_acceleration_14156_20261220/expert_measurements/probe_cache.json \
  --arm 14160_C_prefix_c1
# D 例：并发4 + Prefix Cache 开（默认 max_model_len=65536, gpu util=0.78）
python scripts/run_vllm_14160.py \
  --samples sft_data/inference_acceleration_14160_20261220/samples_12.json \
  --out sft_data/inference_acceleration_14160_20261220/D_vllm_c4_pc_on \
  --mode deep --concurrency 4 --arm 14160_D_vllm_c4_pc_on_ml65536 \
  --cache-dir /root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache \
  --probe-cache sft_data/inference_acceleration_14156_20261220/expert_measurements/probe_cache.json \
  --enable-prefix-caching
# D cache-off：同命令 --concurrency 4 --no-enable-prefix-caching
# D real experts：同 c4 命令 --real-experts --gpu-memory-utilization 0.70 \
#   --cache-dir sft_data/inference_acceleration_14160_20261220/real_experts_cache（空目录）
# 分析/报告
python scripts/analyze_accel_14160.py
python scripts/analyze_accel_14160_report.py
```

注意：D 组默认 `max_model_len=65536`（模型 `text_config.max_position_embeddings=262144`）。旧 `40960` 尝试因并发数值漂移产生长度42137 tokens 的合法prompt被HTTP 400拒绝，失败/旧运行保留在 `attempts/`；最终分析只用统一65536的完整12/12运行。

## 6. 结论与后续

- 是否扩到60图：建议扩到原60图完整行为回归（主候选 `D_vllm_c4_pc_on`，并以 `D_vllm_c6_pc_on` 与真实在线专家c4作为质量/显存对照），重点复核局部标签、bbox IoU、evidence_check（少量文字引用瑕疵）与并发非确定性。
- 当前按要求停在12图阶段，未运行60/200/1000图，未修改正式默认配置，未合并 main。详见 `analysis/report.md` 第7/8节与 `KNOWN_ISSUES.md` §Z、`plan.md` §14.160。
