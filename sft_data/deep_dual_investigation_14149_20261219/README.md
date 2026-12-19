# §14.149 原60图剩余44张深判评测与完整60图汇总

## 范围与配置
- 分支 `codex/deep-investigation-state`；基线 §14.147（`9af31122`），正式 main 对照 §14.141（`5b32d5cd`）。仅补齐原60图中除 §14.147 16张代表样本外的剩余44张，并复用原16张 C 结果合并为完整60图；不修改运行时策略/控制器/提示词，不训练、不合并 main。
- 模型：Qwen3-VL-8B-Instruct Base `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`，BF16/greedy/non-thinking，`max_new_tokens=2048`，调查/正式裁决分离 `FORENSIC_DEEP_SEPARATED_PHASES=1`，轮次预算9、专家预算5，LAST CHECK=true、candidate_exclusion=true，独立 synthesis。
- Prompt/请求核验：调查 system `51,127 chars / 10,617 tokens / 141d23d8da350928`，正式裁决 `44,174/9,359/2ceea5e43b445c2e`，基础深判 `44,569/9,526/8270f418371e3fea`，阶段切换 `a6eaafc2484b7648`、LAST CHECK 返回 `a04bceeb22bd0362`、schema `57f93864bcf8f928`；60/60 traces 实际用户请求 sha16=`88c5a93948f0fa6f`，全部与 §14.147 一致（batch1/batch2 prompt_mismatch=[]）。
- 专家缓存：`/root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache`。
- 样本划分：`samples_batch1.json`（22张）、`samples_batch2.json`（22张），由 `scripts/run_dual_rest44_14149.py` 按数据集/真值/编辑类型确定性分层交替划分并平衡至22/22；`samples_44.json` 为原始清单顺序。
- 实际运行：2026-12-19 10:14:00–11:26:22 CST（batch1 22/22，0 failures）→ 自动继续 11:26:22–12:47:13 CST（batch2 22/22，0 failures）；总计44/44完成0 failures；运行 HEAD `a0e1bdad`（运行时文件与 §14.147 `8ec469f5` 无差异）；GPU `NVIDIA vGPU-32GB, 32760 MiB`（batch1/batch2 env 为 14143 MiB free / 18216 MiB used），torch `2.5.1+cu124`/CUDA `12.4`/transformers `5.14.0`，cgroup memory limit `96636764160`；峰值显存 31.86GB。

## 结果摘要（完整60，未改运行时；与 §14.141 main 对照）
- §14.149 双目标+分离（原16复用 + 新44合并60）：总体正确 **48/60（80.0%）**，BA **0.7847**，真图FP **3**，总体弃权 **7**；局部 Tampered **11/18**、未编辑局部FP **6/42**、编辑/未编辑局部弃权 **3/18、14/42**、局部正确 **33/60**、both **31/60**，IoU bbox/pixel **0.4074/0.3554**。
- §14.141 正式 main（60）：总体正确 **53/60（88.3%）**，BA **0.8681**，真图FP **2**，总体弃权 **4**；局部 Tampered **12/18**、未编辑局部FP **3/42**、编辑/未编辑局部弃权 **1/18、9/42**、局部正确 **42/60**、both **40/60**，IoU **0.4578/0.4079**。
- 分层：原16 总体 13/16、局部8/16、both7、IoU .3097/.2512（main 14/16、8/16、both8、IoU .3256/.2768）；剩余44 总体 35/44、局部25/44、both24、IoU .4855/.4389（main 39/44、34/44、both32、IoU .5636/.5128）。
- 调用/成本（完整60 dual vs main）：首调 probe 59/1/0 vs 55/5/0；单/双/三专家 0/6/54 vs 4/49/7；PIM 54/60（90.0%） vs 8/60（13.3%）；模型轮次均值 6.83 vs 4.87；专家调用均值 2.90 vs 2.05；调查耗时均值 197.2s vs 106.5s；端到端均值 209.2s vs 117.0s；format retries 19 vs 9；truncated 19 vs 9；verdict 校验失败 3/60 vs 0/60（3例均 `Uncertain/Tampered` 非法组合：columbia sub19、Glide 00035、016 original）；synthesis 完成 57/60 vs 60/60（3例 skipped_invalid_verdict）；冻结字段/证据链保持 60/60，state 一致 60/60，预算耗尽0，协议违规0。
- 剩余44行为：最终三专家 **38/44（86.4%）**、双专家6/44、单专家0；首正式裁决前已测3专家 20/44（45.5%）；首次finish已测1/2/3工具分布 15/9/20；首裁前主动补测49次/29样本；LAST CHECK 触发38样本59条、返回20次、rewrite-only32次、LAST CHECK后补测33次/18样本。简单桶：C（PROBE≥.8 & TruFor<.3 无高响应候选，n=9）9/9三专家且PIM 9/9；B（PROBE<.2 & TruFor<.3 无高响应候选，n=8）仅2/8双专家、6/8三专家；A（强TruFor，n=10）4/10双专家、6/10三专家。简单样本大多仍不能自主停止。
- PIM率与难度：剩余44 PIM 38/44（86.4%）仍高；分层 PIM：edited 70% vs unedited 91.2%，strong TruFor 60% vs no-strong 94.1%，TruFor<.3 92.9% vs ≥.5 60%，PROBE≥.8/中间 100%；原16 100% 主要不是难度（同策略在更简单层 PIM 更高；旧16强候选6/6全调PIM vs 剩余44强候选4/10跳过PIM），主因仍是 §14.148 指出的提示/状态块/LAST CHECK 机械推动。
- 与 main 对比结论：**没有实际判断收益**：完整60 overall -5、BA -0.0834、local -9、both -9、IoU -0.0525、局部FP +3、局部弃权 +7、成本/失败显著上升；配对 McNemar p=0.0625(overall)/0.0931(local)/0.0784(both)，方向一致退化；净改善7 vs 净退化18（改善如55762 edited、024 original、045 edited、081 original，退化如67476 edited、columbia sub19、016 original、Glide 00035 等）。

## 文件入口
- `samples_44.json`、`samples_batch1.json`、`samples_batch2.json`、`batch_manifest.json`
- `runs/batch1/`、`runs/batch2/`：`records.json/jsonl`、`traces/`（各22条）、`run.log`、`run_meta.json`、`failures.json`、`prompt_comparison.json`、`prompts/`
- `records_44.json`：两批合并44条；`run_meta.json`：调度/完成状态与环境快照（root）
- `combined_60/records_60.json/jsonl`、`combined_60/samples_60.json`、`combined_60/trace_index.json`：60图合并记录与 trace 索引（原16 trace 指向 §14.147 原目录）
- `analysis/summary.json`：全部指标、配对检验、简单桶、PIM 难度分层、provenance
- `analysis/per_image_60_comparison.csv/json`：60图逐图 main vs §14.149 对照（裁决/正确/IoU/调用/轮次/成本/LAST CHECK/验证/简单桶）
- `analysis/report.md`：完整报告（指标表、main 对照、停止行为、四问回答、成本稳定性、案例索引）
- `analysis/cases.md/json`：15个重点案例（原始模型输出与关键专家证据）
- `analysis/rows_dual.json`、`analysis/rows_main.json`、`analysis/run_provenance.json`
- 脚本：`scripts/run_dual_rest44_14149.py`（批次调度）、`scripts/analyze_deep_dual_14149.py`（合并/指标/对照）、`scripts/analyze_deep_dual_14149_report.py`（报告/案例）
