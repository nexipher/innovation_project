# §14.161 深判60图三组对照实验目录（2026-12-21 完成）

分支：`codex/deep-inference-acceleration`（基于 §14.160 `fdf28b56`，未修改/未合并 main）。仅测评与分析，未修改鉴伪策略/模型权重0c351dd0/BF16/greedy/non-thinking/深判2048/独立synthesis1024/提示词/工具协议/专家权重阈值/FIRST LOOK/LAST CHECK/候选区域与证据分档/独立synthesis流程/JPEG-q95；未迁入§14.145–§14.155；未做真实在线专家60图、新200图、策略优化或SFT。

## 1. 环境与模型

- RTX 4090 48GB（49140 MiB，sm89），cgroup limit 77309411328；数据盘/root空间满足运行。
- 正式系统环境未改：Python 3.12.3 / torch 2.5.1+cu124 / transformers 5.14.0。
- vLLM 隔离环境：`/root/autodl-tmp/vllm_env_14160`（vLLM 0.13.0、torch 2.9.0+cu128、transformers 4.57.6）；服务端复用本地快照 `/root/autodl-tmp/models/Qwen3-VL-8B-Instruct/snapshots/0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`，`--served-model-name qwen3-vl-8b`，BF16，greedy temperature0，`--generation-config vllm`，`--enable-prompt-tokens-details`。

## 2. 样本与专家缓存

- `samples_60.json` 与 `samples_batch1.json`/`samples_batch2.json`：字节复制自 §14.158 `sft_data/inference_acceleration_14158_20261220/`（SHA `654ceec0924cfcc5…`，两批各30张顺序不变）。
- `expert_cache/probe_cache.json`：字节复制自 §14.158（SHA `b539b2a223e695a6…`，60/60 keys；`expert_cache_prepare.json` 记录 TruFor/PIM baseline60 cache 60/60 覆盖）。
- 共享缓存目录：`--cache-dir /root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache`；三组同图调用同专家获得相同测量/热图/可靠性图（证据值同工具60/60一致）。

## 3. 三组配置与执行

| 组 | 后端 | 配置 | 执行 |
|---|---|---|---|
| A | Transformers | runtime baseline、concurrency1、release-mode per_sample、不启用实验性Prefix Cache | 当前48GB重新跑完整60图：A1→A2 两批30张，每批独立进程加载模型 |
| B | vLLM HTTP | concurrency4、enable-prefix-caching、gpu-memory-utilization0.78、max-model-len65536、max-num-batched-tokens8192、mm-processor-cache-gb4.0、max_num_seqs4、limit-images16 | 启动一次vLLM服务，B1/B2连续运行同一服务，结束后停止 |
| C | vLLM HTTP | concurrency6、enable-prefix-caching，其余与B一致（max_num_seqs6） | 启动一次vLLM服务，C1/C2连续运行同一服务，结束后停止 |

执行顺序 A1→A2→B1→B2→C1→C2；驱动脚本 `scripts/run_14161_batches.py` 在每批后调用 `scripts/analyze_accel_14161.py --phase <X>` 保存阶段统计并自动继续；遇失败/异常立即保留进度并停止（本轮六批全部30/30、0失败、无OOM/抢占/预算耗尽/协议违规）。

### 关键时间结果

- A：总墙钟4497.971s（A1 2412.217s + A2 2085.754s；模型加载合计16.387s，去加载稳态4481.584s），48.02图/h，摊销74.97s/图。
- B：冷启动40.089s，连续服务墙钟1201.121s（B1 613.711s + B2 574.668s，批间间隔1.728s），总墙钟1241.291s；174.01图/h（总）/179.83（服务），摊销20.69/20.02s；相对A总墙钟3.624×、按A稳态/B服务3.731×；prefix命中75.50%；KV峰值52.7%；GPU峰值39,999MB。
- C：冷启动41.080s，连续服务墙钟1073.128s（C1 509.293s + C2 551.164s，批间间隔1.702s），总墙钟1114.297s；193.84图/h（总）/201.28（服务），摊销18.57/17.89s；相对A总墙钟4.037×、按A稳态/C服务4.176×；prefix命中76.20%；KV峰值75.7%；GPU峰值39,879MB。

### 质量结果速览

| 组 | 总体正确 | 局部正确 | 编辑TP/18 | 未编辑FP/42 | bbox IoU | mask IoU | bbox命中 | evidence_check | synthesis完成 |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|
| A | 52/60 (0.8667, BA .8611, F1 .9143) | 38/60 (F1 .7097) | 11 | 2 | .4608 | .4023 | .6111 | pass58+corr2 | 59/60 |
| B | 51/60 (0.8500, BA .8472, F1 .9118) | 34/60 (F1 .6429) | 9 | 1 | .3627 | .3076 | .4444 | pass57+failed2+corr1 | 60/60 |
| C | 48/60 (0.8000, BA .7847, F1 .8986) | 36/60 (F1 .6000) | 9 | 3 | .3921 | .3335 | .5000 | pass57+failed3 | 59/60 |

- 联合正确 A36/60 > C33/60 > B32/60；总体弃权 A4/B6/C9；局部编辑弃权 A3/B7/C7；未编辑局部弃权 A13/B16/C12；局部专家实际测量覆盖率均60/60。
- 结论：vLLM保留显著加速（3.62×/4.04×）但B/C质量、定位、证据引用与稳定性均不如A；C退化更明显且C2批次波动（22/30正确、9截断/9重试）。12图C局部优势未稳健复现。推荐正式深判仍用A串行；若仅非权威批量初筛且必须vLLM，B c4相对优于C c6，但需人工复核；不具备合main条件。详见 `analysis/report.md` 与 `analysis/review_notes.md`。

## 4. 目录结构

| 路径 | 内容 |
|---|---|
| `run_config.json` | 配置/环境/样本/缓存/组参数与完成状态元数据 |
| `samples*.json`、`expert_cache/` | 固定60图/两批清单与共享probe/TruFor/PIM缓存元数据 |
| `A_serial/batch1,2/`、`B_vllm_c4/batch1,2/`、`C_vllm_c6/batch1,2/` | 每批 records/traces/perf_calls/gpu/server_metrics/run_meta |
| `B_vllm_c4/{group_meta.json,vllm_server.log}`、`C_vllm_c6/{group_meta.json,vllm_server.log}` | vLLM服务冷启动/连续服务时间/命令/KV日志 |
| `logs/` | driver_console.log、master.log、A1..C2.log、阶段日志、run_progress_14161.json |
| `analysis/` | phase_*_stats.{json,md}、summary.json、per_image.{json,csv}、changed_cases.json、report.md、review_notes.md |

## 5. 复现命令

```bash
cd /root/autodl-tmp/innovation_project
# 完整顺序执行（当前已运行，无需重跑）
FORENSIC_ALLOW_GPU=1 python scripts/run_14161_batches.py \
  --exp sft_data/inference_acceleration_14161_20261220
# 每批阶段统计
python scripts/analyze_accel_14161.py --exp sft_data/inference_acceleration_14161_20261220 --phase A1
# 完整汇总/逐图/差异/报告
python scripts/analyze_accel_14161.py --exp sft_data/inference_acceleration_14161_20261220
python scripts/analyze_accel_14161_report.py
```

驱动内部实际调用：A 批使用 `scripts/run_perf_14156.py --mode deep --runtime baseline --release-mode per_sample --concurrency 1 --cache-dir ... --probe-cache ...`；B/C 批使用 `scripts/run_vllm_14160.py --mode deep --server-url <同组连续服务> --concurrency 4|6 --enable-prefix-caching --max-model-len 65536 --gpu-memory-utilization 0.78 --max-num-seqs 4|6 --max-num-batched-tokens 8192 --limit-images 16 --mm-processor-cache-gb 4.0 ...`。完整命令见 `logs/*.cmd.json`、`B_vllm_c4/group_meta.json`、`C_vllm_c6/group_meta.json`、`run_config.json`。

## 6. 说明与未做事项

- vLLM逐请求视觉编码耗时/次数未由OpenAI指标暴露，以 `/metrics` mm_cache（B 741/997、C 722/976）、KV/队列日志及客户端processor耗时补充。
- 本轮未做真实在线专家60图、200/1000图实测、策略修复或SFT；200/1000仅线性估算（A约4.16h/20.82h、B约1.15h/5.75h、C约1.03h/5.16h，总墙钟口径）。
- 证据链/首调输入哈希60/60一致、vLLM prompt_tokens逐请求100%一致，说明差异不是输入/缓存错误；差异归因、逐案复核见 `analysis/review_notes.md`。
