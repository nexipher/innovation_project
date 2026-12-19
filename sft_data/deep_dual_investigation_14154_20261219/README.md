# §14.154 最终标签一致性检查与预算分配修复——三图验证

## 范围与配置

- 分支 `codex/deep-investigation-state`；基于 §14.152 runtime 与 §14.153 离线分析，仅改控制器最终标签一致性优先级/反馈合并/一次 extra final-only 纠正及 `fp8_per_image.csv` 导出，保留 §14.151 首调策略、局部证据融合、调查结束条件、PIM 自主复核、区域引用与快判不变；未改专家/缓存/阈值，未 SFT/200图/合 main。
- 配置与 §14.152 相同：Qwen3-VL-8B-Instruct Base `0c351dd0`，BF16/greedy/non-thinking，JPEG-q95，PROBE/TruFor/PIM 原专家与 baseline60 缓存，分离阶段、双目标、LAST CHECK、candidate exclusion、独立 synthesis，turn budget 9，expert limit 5，max_new_tokens 2048。
- 运行：`2026-12-19T20:25:27` → `2026-12-19T20:31:59`，exit=0，records=3，failures=0；validation.ok=True；GPU `NVIDIA vGPU-32GB, 32760 MiB, 32358 MiB, 1 MiB`；cgroup limit 96636764160。
- Prompt hash 校验：prompt_mismatch=[]；artifact_mismatch=[]（与 §14.152 相同基础/调查/正式/阶段切换/LAST CHECK/schema/用户请求 哈希）。
- 复现：`FORENSIC_ALLOW_GPU=1 FORENSIC_DEEP_SEPARATED_PHASES=1 python scripts/run_three_14154.py`；对照：`python scripts/compare_three_14154.py`；本章 `README.md`：`python scripts/make_readme_14154.py`。

## 逐图对照（旧 §14.152 C → 新 §14.154）

| sample_id | 旧 verdict/local | 新 verdict/local | 旧/新 turns | 旧/新 experts | 旧/新 validation | 旧/新 synthesis | 整链/共享证据一致 |
|---|---|---|---:|---:|---|---|---|
| `columbia__canong3_kodakdcs330_sub_13__edited` | Uncertain/Tampered | Fake/Tampered | 9 / 5 | 3 / 2 | failed / pass_after_correction | skipped_invalid_verdict / completed | False / True |
| `columbia__canong3_kodakdcs330_sub_18__edited` | Fake/Tampered | Fake/Tampered | 5 / 5 | 2 / 2 | pass / pass_after_correction | completed / completed | True / True |
| `eb_gen_016_letter_style_real__edited` | Fake/Tampered | Fake/Tampered | 7 / 5 | 2 / 2 | pass_after_correction / pass_after_correction | completed / completed | True / True |

## 新轮次核算与纠错细节

| sample_id | normal turns | extra final-only turns | total turns | extra trigger | extra status / failure_reason | validation failed |
|---|---:|---:|---:|---|---|---|
| `columbia__canong3_kodakdcs330_sub_13__edited` | 5 | 0 | 5 | None | None / None | False |
| `columbia__canong3_kodakdcs330_sub_18__edited` | 5 | 0 | 5 | None | None / None | False |
| `eb_gen_016_letter_style_real__edited` | 5 | 0 | 5 | None | None / None | False |

## 三个关键核对

1. `sub13 edited`：旧 `Uncertain/Tampered`（turns=9，validation=failed，synthesis=skipped_invalid_verdict）→ 新 `Fake/Tampered`（turns=5，validation=pass_after_correction，synthesis=completed）；共享 TruFor/PIM 证据顺序/指标一致=True，保留原局部 bbox `[0, 330, 873, 996]` 与两 evidence_id；旧版 LAST CHECK 返回补 probe 的 3→2 专家调用/9→5 轮次返工消失，且未降级局部标签。
2. `sub18 edited`：旧 `Fake/Tampered` → 新 `Fake/Tampered`，turns=5→5，experts=2→2，bbox `[637, 120, 1000, 1000]` 与 TruFor/PIM 证据保持不变；validation `pass`→`pass_after_correction`（标签冲突由一致性检查在同一次重写中修正，synthesis completed）。
3. `eb016 edited`：旧 `Fake/Tampered` → 新 `Fake/Tampered`，turns=7→5（-2），experts=2→2，bbox `[360, 455, 578, 672]` 与证据保持一致；原先局部候选复核+结论字段检查+最终一致性三次反馈合并为一次一致性反馈重写，synthesis 仍 completed。

## 文件入口

- `samples_3.json`：复用 §14.152 `combined_60/samples_60.json` 的三条原始样本对象（顺序 sub13, sub18, eb016）。
- `runs/three/`：`records.json/jsonl`、`traces/`、`prompts/`、`prompt_comparison.json`、`run_meta.json`、`run.log`、`failures.json`。
- `analysis/`：`report.md`（逐图旧/新对话、反馈全文、证据与标签对照）、`comparison.json`、`turn_comparison.csv`。
- `run_summary.json`：运行时间/命令/环境/校验汇总。

## 状态

- 三图验证完成后停止，等待用户确认下一步；未开展完整60/200图/SFT、未合并 main。
