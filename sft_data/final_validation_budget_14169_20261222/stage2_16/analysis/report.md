# §14.169 stage2 A0 vs A1 配对分析报告

- 生成时间：2026-12-22T10:53:44；样本数 16；配对顺序：A0（基线） vs A1（修复）。
- 变样本数：0；变样本：无

## 质量指标

| 指标 | A0 | A1 | 差值 |
|---|---:|---:|---:|
| overall_correct | 14 | 14 | 0 |
| overall_accuracy | 0.875 | 0.875 | 0.0 |
| overall_abstain | 2 | 2 | 0 |
| real_fp | 0 | 0 | 0 |
| fake_detected | 11 | 11 | 0 |
| local_correct | 8 | 8 | 0 |
| local_accuracy | 0.5 | 0.5 | 0.0 |
| edited_detected | 4 | 4 | 0 |
| edited_abstain | 3 | 3 | 0 |
| unedited_fp | 0 | 0 | 0 |
| unedited_abstain | 4 | 4 | 0 |
| local_abstain | 7 | 7 | 0 |
| local_f1 | 0.6667 | 0.6667 | 0.0 |
| both_correct | 8 | 8 | 0 |
| iou_bbox_mean_edited | 0.3764 | 0.3764 | 0.0 |
| iou_mask_mean_edited | 0.3096 | 0.3096 | 0.0 |
| hit_bbox_n | 4 | 4 | 0 |

## 行为/工程指标

| 指标 | A0 | A1 |
|---|---:|---:|
| first_tool_counts | {'probe': 14, 'trufor': 2} | {'probe': 14, 'trufor': 2} |
| executed_order_counts | {'probe/trufor': 14, 'trufor/pim/probe': 1, 'trufor': 1} | {'probe/trufor': 14, 'trufor/pim/probe': 1, 'trufor': 1} |
| call_count_dist | {'2': 14, '3': 1, '1': 1} | {'2': 14, '3': 1, '1': 1} |
| expert_calls_total | 32 | 32 |
| expert_calls_mean | 2.0 | 2.0 |
| model_turns_mean | 4.812 | 4.812 |
| model_turns_p50 | 5.0 | 5.0 |
| model_turns_p95 | 7.0 | 7.0 |
| format_retries_total | 2 | 2 |
| truncated_calls_total | 1 | 1 |
| verdict_validation_status_counts | {'pass': 16} | {'pass': 16} |
| verdict_validation_failed_n | 0 | 0 |
| label_conflict_correcting_checks | 0 | 0 |
| label_conflict_pending_extra_checks | 0 | 0 |
| extra_final_only_used_n | 0 | 0 |
| extra_final_only_resolved_n | 0 | 0 |
| extra_final_only_failed_n | 0 | 0 |
| extra_final_only_elapsed_s_total | 0.0 | 0.0 |
| local_downgrade_n | 0 | 0 |
| local_downgrade_classifications | {} | {} |
| synthesis_completed_n | 16 | 16 |
| synthesis_completion_rate | 1.0 | 1.0 |

## 组内配对比较

| 维度 | both_correct | only_A0_correct | only_A1_correct | both_incorrect | McNemar exact p |
|---|---:|---:|---:|---:|---:|
| overall_status | 14 | 0 | 0 | 2 | 1.0 |
| local_status | 8 | 0 | 0 | 8 | 1.0 |
| both_correct | 8 | 0 | 0 | 8 | 1.0 |

## 逐图变化

- 无样本在标签、调用路径、轮次、校验/额外轮或 synthesis 状态上发生变化。

