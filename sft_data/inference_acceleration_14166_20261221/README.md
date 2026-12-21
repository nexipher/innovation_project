# §14.166 AD-1修复 + 原200图 A/C/D 深判完整对照（2026-12-21~22）

- 分支：`codex/deep-inference-acceleration`（未合并 main，不切换正式默认）。
- 固定清单：原 §14.142 `samples_200.json` 字节一致副本（sha256 `1801031be2e1adbec25791d515ab97c206bcb782e7aed012ee197b34eb25c284`），4批×50按原顺序；A1–A4→C1–C4→D1–D4，共600次完整深判会话，0失败。
- 环境：A=正式 Transformers（Python3.12.3/torch2.5.1+cu124/transformers5.14.0，串行c1/per_sample），C/D=独立 `/root/autodl-tmp/vllm_env_14164`（vLLM0.35.0/torch2.14.0+cu130/transformers5.25.1，c4/FLASH_ATTN/Prefix Cache），C `VLLM_BATCH_INVARIANT=0`、D `=1`；Qwen3-VL-8B-Instruct `0c351dd0` BF16 greedy temperature=0 non-thinking，调查2048/synthesis1024。
- 专家缓存：A/C/D共享 `expert_cache/probe_cache.json` + `sft_data/five_dataset_200_20261208/cache/{trufor_raw,pim_raw}`，验证见 `expert_cache/verification.json`；缺失输入图/掩码已从历史commit原样恢复。
- AD-1修复：`../AD1_FIX.md`、`AD1_OFFLINE_REGRESSION.{md,json}`；代码改动 `utils/evidence_ledger.py`（commit `bb01f818`），新增 `tests/test_engineering_fixes_14166.py`。

## 交付物索引

- 最终完整报告：`analysis/EXPERIMENT_REPORT.md`（含9个问题回答）。
- 五组对照：`analysis/five_group_comparison.{md,json,csv}`；历史七组扩展：`analysis/seven_group_extended.{md,json,csv}`。
- 逐图：`analysis/per_image.{csv,json}`；配对/统计：`analysis/paired_stats.{md,json}`、`analysis/paired_changes_by_sample.csv`、`analysis/case_attribution_stats.json`。
- 专家调用与采纳：`analysis/behavior_adoption.{md,json}`；性能资源：`analysis/performance_resources.{md,json}`；代表案例：`analysis/cases.md`。
- 原始记录：`A/`、`C/`、`D/`（batch1–4 records/traces/perf_calls/GPU logs + group_meta.json）；日志：`logs/`；进度：`progress.md/json`、`stage_stats.csv/json`；配置：`run_config.json`、`samples_*`；历史提取：`history/`。
- 摘要JSON：`analysis/analysis_summary.json`。

## 核心结果速览

| 组 | 总体正确/200 | 局部正确/200 | 联合正确/200 | 总墙钟s | 相对A加速 |
|---|---:|---:|---:|---:|---:|
| A | 162 (0.810) | 130 (0.650) | 115 | 15836.1 | 1.00× |
| C | 156 (0.780) | 128 (0.640) | 114 | 3773.0 | 4.20× |
| D | 160 (0.800) | 127 (0.635) | 113 | 7695.8 | 2.06× |
| H2 | 150 (0.750) | 125 (0.625) | 109 | 22075.9* | 历史对照 |
| H1 | 156 (0.780) | 125 (0.625) | 111 | 16045.8* | 历史对照 |

*历史墙钟来自历史记录，硬件/缓存/配置不同不可直接比较。H2→A总体+6.0pp（McNemar p=0.029，显著）；A→D总体-1.0pp(p=0.824)、局部-1.5pp(p=0.804)均不显著但存在确定性固定偏移（27总体/74局部标签变化）；A→C总体-3.0pp(p=0.210)且C历史/当前均显示BI off不可复现。正式科研评测首选A，D仅在接受固定偏移时作可复现vLLM候选；日常开发用C，确定性回归用A/D。未合并main、未切换正式默认、未迁入§14.145–§14.155、未做新200图/SFT。
