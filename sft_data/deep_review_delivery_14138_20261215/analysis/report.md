# §14.138 深判局部证据投递与结案复核修复实验报告

- 日期：2026-12-15
- 分支：`codex/deep-review-preserve-coverage`（自 `origin/main` `0fe9de2d` 创建）
- 对照：A=§14.130 正式深判；B=§14.136 权限修复版本；C=§14.138 当前版本
- 配置：Qwen3-VL-8B-Instruct Base（无 LoRA）、BF16、greedy、non-thinking、`max_new_tokens=2048`、FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true、PROBE/TruFor/PIM、匿名证据路径、原 60 JPEG-q95、同 baseline60 专家缓存。

## 1. 三组总体对照（60 图）

| 指标 | A §14.130 | B §14.136 | C §14.138 |
|---|---:|---:|---:|
| 总体判对 | 53 | 52 | **51** |
| 总体弃权 | 3 | 3 | **5** |
| 真图 FP | 2 | 3 | **2** |
| Fake 检出 | 33 | 33 | **31** |
| 局部 T | 9 | 10 | **8** |
| 局部 FP | 4 | 6 | **2** |
| 编辑局部弃权 | 4 | 3 | **2** |
| 未编辑局部对 | 28 | 28 | **32** |
| both | 36 | 37 | **37** |
| bbox IoU | 0.354 | 0.3899 | **0.3472** |
| pixel IoU | 0.3169 | 0.3465 | **0.2998** |
| 专家调用 | 126 | 134 | **126** |
| PIM 调用 | 9 | 17 | **9** |
| 首调分布 | {'probe': 57, 'trufor': 3} | {'probe': 57, 'trufor': 3} | **{'probe': 56, 'trufor': 4}** |
| 调用长度分布 | {'2': 50, '3': 8, '1': 2} | {'2': 42, '3': 16, '1': 2} | **{'2': 48, '3': 9, '1': 3}** |
| 局部专家覆盖样本 | 60 | 60 | **60** |
| 编辑图局部覆盖 | 18 | 18 | **18** |
| 双局部专家样本数 | 9 | 17 | **9** |
| 仅 PROBE 结案 | 0 | 0 | **0** |
| 轮次 | 303 | 310 | **296** |
| 生成 tokens | 154264 | 155968 | **149074** |
| 截断 | 4 | 4 | **5** |
| 格式重试 | 7 | 7 | **7** |
| format exhausted | 0 | 0 | **0** |
| 复核权限冲突轮 | 5 | 0 | **0** |
| protocol violations | 0 | 0 | **0** |
| coverage failed | 2 | 3 | **3** |
| 有 joint issues | 3 | 4 | **5** |
| 最终标签冲突 | 0 | 0 | **0** |
| 审计未完成局部调查直接结案 | — | 0 | **0** |
| 总耗时 s | 7509.5 | 7763.4 | **7491.5** |

## 2. 五数据集分项

### A_14_130

| 数据集 | 总体对 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | both | bbox IoU | pixel IoU | 调用 | 耗时s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| AutoSplice | 8/12 | 2 | 1/6 | 5/6 | 1/6 | 0/6 | 4/12 | 0.0279 | 0.0412 | 25 | 1295.8 |
| Columbia | 10/12 | 0 | 1/6 | 5/6 | 5/6 | 1/6 | 9/12 | 0.8155 | 0.6912 | 22 | 1020.4 |
| EditBench | 11/12 | 1 | 0/0 | 11/12 | 3/6 | 1/6 | 7/12 | 0.2184 | 0.2184 | 26 | 1986.3 |
| GenImage | 12/12 | 0 | 0/6 | 6/6 | 0/0 | 2/12 | 10/12 | None | None | 26 | 1307.1 |
| MNW | 12/12 | 0 | 0/6 | 6/6 | 0/0 | 0/12 | 6/12 | None | None | 27 | 1899.8 |

### B_14_136

| 数据集 | 总体对 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | both | bbox IoU | pixel IoU | 调用 | 耗时s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| AutoSplice | 8/12 | 2 | 1/6 | 5/6 | 1/6 | 0/6 | 4/12 | 0.0279 | 0.0412 | 25 | 1299.0 |
| Columbia | 10/12 | 0 | 1/6 | 5/6 | 5/6 | 1/6 | 9/12 | 0.8155 | 0.6912 | 23 | 1056.3 |
| EditBench | 11/12 | 1 | 0/0 | 11/12 | 4/6 | 1/6 | 8/12 | 0.3262 | 0.3071 | 30 | 1975.4 |
| GenImage | 12/12 | 0 | 0/6 | 6/6 | 0/0 | 2/12 | 10/12 | None | None | 26 | 1357.3 |
| MNW | 11/12 | 0 | 1/6 | 6/6 | 0/0 | 2/12 | 6/12 | None | None | 30 | 2075.4 |

### C_14_138

| 数据集 | 总体对 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | both | bbox IoU | pixel IoU | 调用 | 耗时s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| AutoSplice | 9/12 | 1 | 1/6 | 5/6 | 0/6 | 0/6 | 3/12 | 0.0 | 0.0 | 25 | 1254.6 |
| Columbia | 11/12 | 0 | 0/6 | 5/6 | 5/6 | 0/6 | 11/12 | 0.8155 | 0.6912 | 22 | 1098.2 |
| EditBench | 10/12 | 2 | 0/0 | 10/12 | 3/6 | 1/6 | 6/12 | 0.226 | 0.2082 | 29 | 1817.3 |
| GenImage | 10/12 | 2 | 0/6 | 5/6 | 0/0 | 0/12 | 9/12 | None | None | 24 | 1481.4 |
| MNW | 11/12 | 0 | 1/6 | 6/6 | 0/0 | 1/12 | 8/12 | None | None | 26 | 1840.0 |

## 3. 四类别分项

| 类别 | A 对/弃权/T/FP | B 对/弃权/T/FP | C 对/弃权/T/FP |
|---|---|---|---|
| real_photo | 20/24 / 2 / 0 / 1 | 19/24 / 2 / 0 / 2 | **20/24 / 2 / 0 / 1** |
| pure_ai | 17/18 / 1 / 0 / 3 | 17/18 / 1 / 0 / 4 | **16/18 / 2 / 0 / 1** |
| real_base_edit | 10/12 / 0 / 6 / 0 | 10/12 / 0 / 6 / 0 | **10/12 / 0 / 5 / 0** |
| ai_base_edit | 6/6 / 0 / 3 / 0 | 6/6 / 0 / 4 / 0 | **5/6 / 1 / 3 / 0** |

## 4. 复核权限与 wording

见 `review_permission_audit.md`。

## 5. 候选采纳、降级与未完成局部调查

见 `candidate_adoption_audit.md`。

## 6. 18 张编辑图漏检归因

见 `edited_miss_causes.md`。

## 7. 42 张未编辑图高响应/误报来源

见 `unedited_fp_sources.md`。

## 8. 相对 A/B 的变化

- C vs A：{'local_changed': 23, 'verdict_changed': 8, 'old_wrong_or_abstain_to_new_correct': 3, 'old_both_to_new_not_both': 8, 'old_not_both_to_new_both': 9, 'old_correct_to_new_wrong_or_abstain': 5}
- C vs B：{'local_changed': 22, 'verdict_changed': 9, 'old_wrong_or_abstain_to_new_correct': 4, 'old_both_to_new_not_both': 8, 'old_not_both_to_new_both': 8, 'old_correct_to_new_wrong_or_abstain': 5}
- 逐图：`per_image_3way.csv`、`changes_C_vs_A.csv`、`changes_C_vs_B.csv`

## 9. §14.138 新增审计摘要

- 候选强度字段投递：{"samples_with_delivered_local_pack": 57, "candidate_entries_delivered": 171, "candidate_entries_with_all_top_fields": 171, "per_source_entries_delivered": 177, "per_source_entries_with_fields": 177, "missing_field_counts": {}, "strong_flag_mismatches": []}
- local_closing：{"A_14_130": {"local_closing_checks_total": 17, "samples_with_local_closing": 17, "samples_rechecked_after_new_evidence": [], "recheck_after_new_evidence_count": 0}, "B_14_136": {"local_closing_checks_total": 17, "samples_with_local_closing": 17, "samples_rechecked_after_new_evidence": [], "recheck_after_new_evidence_count": 0}, "C_14_138": {"local_closing_checks_total": 8, "samples_with_local_closing": 8, "samples_rechecked_after_new_evidence": [], "recheck_after_new_evidence_count": 0}}
- 数值引用校验：{"A_14_130": {"arm": "A_14_130", "stored_evidence_checks": 60, "stored_status_counts": {"pass": 52, "failed": 8}, "stored_failed": 8, "correction_incomplete_counts": {"evidence_reference_failed": 8}, "finding_kind_counts": {"offline.misattributed_field": 4, "stored.same_region_citation": 10, "after_correction.same_region_citation": 6, "stored.fabricated_value": 2, "after_correction.fabricated_value": 2, "stored.misattributed_value": 3, "after_correction.misattributed_value": 3, "offline.fabricated_value": 1, "offline.misattributed_value": 1, "offline.unsupported_rule_threshold": 2, "offline.direction_conflict": 3}, "samples_with_offline_findings": 7, "offline_ledger_errors": 0, "final_text_has_legal_interval_0.6_0.8": 5, "false_interval_fabricated_value_samples": [], "final_text_has_invented_0.3_threshold": 0, "invented_threshold_missed_samples": []}, "B_14_136": {"arm": "B_14_136", "stored_evidence_checks": 60, "stored_status_counts": {"pass": 53, "failed": 7}, "stored_failed": 7, "correction_incomplete_counts": {"evidence_reference_failed": 7}, "finding_kind_counts": {"offline.misattributed_field": 4, "stored.same_region_citation": 8, "after_correction.same_region_citation": 7, "stored.fabricated_value": 3, "after_correction.fabricated_value": 2, "offline.unsupported_rule_threshold": 3, "stored.misattributed_value": 3, "after_correction.misattributed_value": 3, "offline.fabricated_value": 1, "offline.misattributed_value": 1, "offline.direction_conflict": 3}, "samples_with_offline_findings": 8, "offline_ledger_errors": 0, "final_text_has_legal_interval_0.6_0.8": 5, "false_interval_fabricated_value_samples": [], "final_text_has_invented_0.3_threshold": 1, "invented_threshold_missed_samples": []}, "C_14_138": {"arm": "C_14_138", "stored_evidence_checks": 60, "stored_status_counts": {"pass": 58, "pass_after_correction": 2}, "stored_failed": 0, "correction_incomplete_counts": {}, "finding_kind_counts": {"offline.direction_conflict": 3, "stored.misattributed_value": 1, "stored.misattributed_field": 1}, "samples_with_offline_findings": 1, "offline_ledger_errors": 0, "final_text_has_legal_interval_0.6_0.8": 2, "false_interval_fabricated_value_samples": [], "final_text_has_invented_0.3_threshold": 0, "invented_threshold_missed_samples": []}}
- PIM 请求区域投递：{"pim_tokens": 9, "missing_pim_region_check": 0, "with_requested_region": 4, "with_prior_candidate_regions": 5, "with_independent_candidates": 5, "requested_zero_high_response": 0, "requested_same_region_support_true": 4, "requested_matched_candidate": 4, "visible_pack_has_pim_region_check": 9, "raw_map_verified": 4, "raw_map_mismatches": [], "samples_missing_check": []}
- PIM 调用前后变化：{"pim_samples": 9, "pre_to_post_changed": 5, "pre_to_post_unchanged": 4}
- 详细报告：`candidate_strength_delivery.md`、`local_closing_recheck_audit.md`、`numeric_validation_audit.md`、`pim_region_check_audit.md`、`pim_contribution_audit.md`。

## 10. 12 样本专项验证（A/B/C）

| 指标 | A §14.130 | B §14.136 | C §14.138 |
|---|---:|---:|---:|
| 总体判对 | 9 | 8 | **10** |
| 总体弃权 | 1 | 1 | **1** |
| 真图 FP | 1 | 2 | **0** |
| Fake 检出 | 7 | 7 | **7** |
| 局部 T | 2 | 3 | **2** |
| 局部 FP | 3 | 5 | **1** |
| 编辑局部弃权 | 1 | 0 | **1** |
| 未编辑局部对 | 2 | 2 | **6** |
| both | 3 | 4 | **7** |
| 专家调用 | 27 | 33 | **28** |
| PIM 调用 | 3 | 9 | **4** |
| 轮次 | 66 | 70 | **66** |
| 生成 tokens | 39811 | 40222 | **31014** |
| 截断 | 2 | 2 | **1** |
| 格式重试 | 5 | 5 | **1** |
| protocol violations | 0 | 0 | **0** |
| 耗时 s | 1940.9 | 2062.1 | **1695.7** |

- 逐样本表：`valid12_comparison.md`；完整证据/输出/LAST CHECK：`valid12_typical_evidence.json`、`valid12_typical_cases.md` 与 `valid12/traces/`。
- 健康度：{"failures": 0, "coverage_status_counts": {"pass_after_correction": 10, "failed": 2}, "halting_reason_counts": {"model_concluded": 11, "loop_protection": 1}, "evidence_check_status_counts": {"pass": 12}, "protocol_violations": 0, "final_label_conflicts": 0, "protocol_permission_mismatches": 0, "review_conflicts_old_style": 0}

## 11. 结论与剩余问题

见 `conclusion.md`。

