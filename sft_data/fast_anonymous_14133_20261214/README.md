# §14.133 Fast 匿名证据路径 60 图回归数据目录

- 日期：2026-12-14
- 分支：`codex/fast-anonymous-evidence`；运行时提交 `27a5afff`（从 `origin/main` `4c6fb46b` 创建）
- 对照基线：`origin/exp/base-eval-20261208` 提交 `cbb2524b` 的 `sft_data/base_compare60_20261208/autonomous_fast_legacy/batch{1,2}/`（`candidate_exclusion=false`，不是 `autonomous_fast_legacy_ceon`）

## 目录内容

- `run_config.json`：完整运行配置、样本 sha256、历史基线信息、配置约束。
- `samples_60.json` / `samples_batch1.json` / `samples_batch2.json`：从 `cbb2524b` 历史 manifests 精确提取复制的原始顺序样本清单（hashes 见 run_config）。
- `batch1/`、`batch2/`：各 30 图 `records.json`（含 verdict、调用顺序、耗时、generation stats、visible_artifact_paths、trace_path）、`records.jsonl`、`failures.json`、`traces/*.json`（含每次 model_calls 的 `prompt_text`/`prompt_sha256`/raw output/input_stats/generation_stats）、`run_meta.json`（模型身份、环境、配置、generation totals）。
- `batch1.log` / `batch2.log`：运行日志（含模型加载与逐样本调用）。
- `analysis/`：
  - `summary.json`：全部指标（总体/类别/数据集/调用行为/耗时/横向对照/路径审计/变化汇总）。
  - `report.md`：完整分析报告（含全部用户要求指标、横向 60 表、变化归因、结论/建议）。
  - `conclusion.md`：结论摘要。
  - `per_image.{json,csv,md}`：60 图逐图对照表（旧/新 verdict、路径、调用、耗时、对错）。
  - `changes.{json,csv,md}`：10 张变化样本明细与第一分歧/路径归因审计。
  - `path_audit_old.json`、`path_audit_new.json`：实际 `prompt_text` 路径审计（旧 full path vs 新匿名路径，逐样本 paths/flags）。
  - `path_audit_fixed_14_110.json`：§14.110 fixed deep 审计（prompt_text 字段缺失而记录 0；另带 conversation_audit 显示 60/60 样本 180 条完整路径）。
  - `path_audit_14129.json`：`scripts/audit_14_129_paths.py` 对两批 trace evidence tokens/映射的审计（0 命中，全部 ok）。
  - `model_inputs/batch1_model_inputs.jsonl`（86 次调用）、`batch2_model_inputs.jsonl`（102 次调用）：导出每次模型调用的实际 `prompt_text`、prompt sha256、raw_output、valid/format_error、images_attached、input_stats、generation_stats、trace_path。

## 复现/运行命令（历史记录）

```bash
cd /root/autodl-tmp/innovation_project
# 专家环境变量由 scripts/run_fast_eval_14133.py 设置；两批独立启动
FORENSIC_ALLOW_GPU=1 python scripts/run_fast_eval_14133.py --samples sft_data/fast_anonymous_14133_20261214/samples_batch1.json \
  --out sft_data/fast_anonymous_14133_20261214/batch1 \
  --cache-dir /root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache
FORENSIC_ALLOW_GPU=1 python scripts/run_fast_eval_14133.py --samples sft_data/fast_anonymous_14133_20261214/samples_batch2.json \
  --out sft_data/fast_anonymous_14133_20261214/batch2 \
  --cache-dir /root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache
# 分析/导出（历史输出已保存）
python scripts/analyze_14_133.py
python scripts/export_model_inputs_14133.py --run-dir sft_data/fast_anonymous_14133_20261214 --out sft_data/fast_anonymous_14133_20261214/analysis/model_inputs
python scripts/audit_14_129_paths.py --run sft_data/fast_anonymous_14133_20261214/batch1 --run sft_data/fast_anonymous_14133_20261214/batch2 --out sft_data/fast_anonymous_14133_20261214/analysis/path_audit_14129.json
```

注：运行参数以 `run_config.json`、`batch*/run_meta.json` 与脚本源码为准；历史 §14.111 数据从 `cbb2524b` 提取到临时目录后分析，未改写仓库内的历史记录。复现分析时可按如下方式提取历史只读对照（`analyze_14_133.py` 默认 `/tmp/hist_fast` 与 `/tmp/hist_fixed`）：

```bash
mkdir -p /tmp/hist_fast /tmp/hist_fixed
# 历史 §14.111 fast baseline（cbb2524b）
git archive cbb2524b sft_data/base_compare60_20261208/autonomous_fast_legacy | tar -x -C /tmp/hist_fast
# 历史 §14.110 fixed deep 与 expert records（按原对比脚本来源提取到 /tmp/hist_fixed，仅横向表需要）
```
所有快判配置保持 §14.84 legacy：模型 `Qwen/Qwen3-VL-8B-Instruct@0c351dd0`、BF16、greedy、non-thinking、`max_new_tokens=1024`、tools probe/trufor/pim、request_mode fast、first_look/fast_first_look/fast_real_guard/last_check/candidate_exclusion 全 false，prompt 27,754 chars / `7d4bfa117fab7a84`。
