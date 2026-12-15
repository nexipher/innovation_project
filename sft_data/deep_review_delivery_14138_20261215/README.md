# §14.138 局部证据投递与结案复核修复交付

- 分支：`codex/deep-review-preserve-coverage`（最终运行提交 `986a6c3d`；未合并 main）
- 模型：Qwen3-VL-8B-Instruct Base（revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`）、BF16、greedy、non-thinking、`max_new_tokens=2048`
- 配置：FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true、PROBE/TruFor/PIM、匿名证据路径、原 60 JPEG-q95、同 baseline60 缓存
- deep prompt：44,752 chars / sha16 `bfe6923235173c17`；fast prompt 未改（27,754 chars / sha16 `7d4bfa117fab7a84`）

## 目录

- `run_config.json`：对照、配置与交付清单
- `samples_60.json`、`samples_valid12.json`、`samples_batch1.json`、`samples_batch2.json`：样本清单
- `valid12/`：12 样本专项验证（records、traces、run_meta、prompt、failures、run.log）
- `batch1/`、`batch2/`：完整 60 图回归两批各 30 张
- `full60_run.log`：batch1→batch2→valid12 运行日志
- `analysis/`：三组对照与 §14.138 审计
  - `report.md`、`conclusion.md`：总体报告与结论/剩余问题/合入建议
  - `summary.json`、`per_image_3way.{csv,json}`、`changes_C_vs_{A,B}.csv`
  - `valid12_comparison.{json,md}`、`valid12_typical_evidence.json`、`valid12_typical_cases.md`
  - `candidate_adoption_audit.{json,md}`、`candidate_strength_delivery.{json,md}`
  - `local_closing_recheck_audit.{json,md}`、`numeric_validation_audit.{json,md}`
  - `pim_region_check_audit.{json,md}`、`pim_contribution_audit.{json,md}`
  - `edited_miss_causes.{json,md}`、`unedited_fp_sources.{json,md}`、`review_permission_audit.{json,md}`

## 对照与结果摘要

- A = §14.130 `sft_data/deep_base_14130_20261214/F60/`
- B = §14.136 `sft_data/deep_review_preserve_coverage_14136_20261215/`
- C = §14.138 本目录

60 图 C：总体 51/60、真图 FP 2/24、Fake 检出 31/36、局部 T 8/18、局部 FP 2/42、both 37/60、权限冲突 0、最终标签冲突 0、evidence_check 58 pass + 2 pass_after_correction + 0 failed。
12 样本 C：总体 10/12、真图 FP 0/3、局部 FP 1/7、局部 T 2/5、both 7/12；候选字段 39/39 与 per_source 42/42 完整；PIM 请求区域 2/2 raw-map 一致。
结论：局部精确率/未编辑局部对/权限一致性/数值校验/PIM 请求区投递改善；总体、Fake 检出、局部 T、IoU 与强候选采纳率下降；**不建议直接合入 main**，详见 `analysis/conclusion.md`。
