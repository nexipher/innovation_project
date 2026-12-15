# §14.136 深判复核权限修复与调查行为保持实验

- 日期：2026-12-15
- 分支：`codex/deep-review-preserve-coverage`（自 `origin/main` `0fe9de2d` 创建）
- 运行代码：`989a0556`
- 对照：A=§14.130 正式深判（`sft_data/deep_base_14130_20261214/F60/batch{1,2}`）；B=§14.135（`origin/codex/deep-review-protocol` `18e26043`，离线归档对照）；C=本目录 `batch1`/`batch2`
- 配置：Qwen3-VL-8B-Instruct Base、无 LoRA、BF16、greedy、non-thinking、`max_new_tokens=2048`、FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true、PROBE/TruFor/PIM、匿名路径、原 60 JPEG-q95、baseline60 专家缓存；deep prompt 41,654 chars / `c5236351e347a021` 与 main 一致。
- 约束：未修改快判、未精简深判系统提示、未改专家阈值/预算/策略、未开展独立 synthesis/SFT/200 图、未合并 main。

## 结果摘要

- **12 张代表样本**（`valid12/`，12/12，0 failures，0 冲突，0 拒绝，0 仅 PROBE，12/12 局部专家覆盖）：C 与 A 在 11/12 结论一致，026 edited 改善（A Fake/Uncertain→C Fake/Tampered）；B 在多数样本因直接重写降为 Uncertain/仅 probe。逐图对照见 `analysis/valid12_comparison.md`。
- **完整 60 图**（`batch1`/`batch2`，均 0 failures、0 exhausted，运行于 `989a0556`）：总体判对 **52/60**（A53/B48）、弃权3（3/8）、真图FP **3/24**（2/1）、Fake **33/36**（33/29）、局部T **10/18**（9/3）、局部FP **6/42**（4/0）、both **37/60**（36/5）、bbox/pixel IoU **.3899/.3465**（.3540/.3169；.1640/.1423）、调用 **134**（126/78）、PIM **17**（9/4）、局部专家覆盖 **60/60**（60/17）、仅PROBE **0**（0/43）、截断4/重试7/exhausted0（同 A）、耗时 **7763.4 s**（7509.5/6244.2）、coverage failed **3/60**（2/44）、复核权限冲突 **0**（5/0）。
- **复核审计**：102 轮（允许96/只重写6；实际补测67轮/56样本、重写35；0拒绝/0协议不匹配/0冲突）；83 轮 normal 主路径保留 main 措辞，13 轮 normal local_closing 必要适配（保留全部 main 修正 + 可用工具/跳过理由要求），6 轮 final 无调用提示；无 §14.135 弱化 footer（0/102）；实际 prompt_text 含反馈102/102，系统 prompt sha 与 main 相同。
- **候选审计**：164 候选/58 样本；强候选18/17，采纳11（61.1%）/10（58.8%）（A9/17=52.9%、8=50%）；强候选未采纳7；无强候选仍Tampered6（3真编辑+3FP）；复核无新证据降级事件1（026e 中间降级后经补测恢复 Tampered，最终降级0）；未完成局部调查直接结案0/60（B启发式43）。
- **归因**：18 编辑图漏检8（A9/B15）：未调用局部0、调用未命中3（63067e/51724e/55762e）、弱候选命中3（canonxt15e/045e/110e）、强命中未采纳2（44747e/41587e）、复核最终降级0、其他0；C 仅比 A 恢复 026e。42 未编辑局部FP6：A原4+新2（Firefly20aff PIM-only 强响应采纳、MNW0879 无强候选仍Tampered）。
- **建议**：有条件建议合入 main（核心冲突修复、调查能力保持且局部T/both/IoU改善；需记录总体53→52、真图FP2→3、局部FP4→6 的新增/既有 FP）；本轮未合并 main。详情见 `analysis/report.md`、`analysis/conclusion.md`。

## 运行命令

```bash
cd /root/autodl-tmp/innovation_project
# 12 代表样本
FORENSIC_ALLOW_GPU=1 python scripts/run_deep_review_preserve_14136.py \
  --samples sft_data/deep_review_preserve_coverage_14136_20261215/samples_valid12.json \
  --out sft_data/deep_review_preserve_coverage_14136_20261215/valid12 \
  --cache-dir /root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache \
  --arm deep_review_14136_valid12
# 完整 60 图两批
FORENSIC_ALLOW_GPU=1 python scripts/run_deep_review_preserve_14136.py \
  --samples sft_data/deep_review_preserve_coverage_14136_20261215/samples_batch1.json \
  --out sft_data/deep_review_preserve_coverage_14136_20261215/batch1 \
  --cache-dir /root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache \
  --arm deep_review_14136_batch1
FORENSIC_ALLOW_GPU=1 python scripts/run_deep_review_preserve_14136.py \
  --samples sft_data/deep_review_preserve_coverage_14136_20261215/samples_batch2.json \
  --out sft_data/deep_review_preserve_coverage_14136_20261215/batch2 \
  --cache-dir /root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache \
  --arm deep_review_14136_batch2
# 分析
python scripts/analyze_valid12_14136.py
python scripts/analyze_14_136.py
python scripts/render_14_136_reports.py
python scripts/audit_prompt_text_14136.py
```

## 代码与目录

- 代码：`state_machine/controller.py`（统一复核权限 + 只读候选/复核审计 + 候选/裁决/复核轮字段）、`utils/coverage.py`（保留 main `coverage_note`；新增仅 final 用的 `coverage_final_note`）
- 测试：`tests/test_deep_review_preserve_coverage_14136.py`（11 项：rewrite-only main 原文/final；candidate_exclusion retest main 原文；状态修正+候选复核合并 normal；多证据复核 main coverage 文案保留；专家用尽 final 无调用提示；预算/final validation final；final 拒绝调用；normal/final 重试继承；coverage final 无调用且 main note 不变；候选审计分类/降级/未完成局部调查；审计不改决策）
- 数据：`samples_*.json`、`run_config.json`、`valid12/`、`batch1/`、`batch2/`、日志、`analysis/`（report/conclusion/summary/per_image_3way/valid12_comparison/review_permission_audit/prompt_text_audit/candidate_adoption_audit/edited_miss_causes/unedited_fp_sources/changes_C_vs_{A,B} 等）
