# §14.169 stage3 D0 vs D1 配对分析报告

- 生成时间：2026-12-22T12:27:21；样本数 60；配对顺序：D0（基线） vs D1（修复）。
- 变样本数：1；变样本：genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95

## 质量指标

| 指标 | D0 | D1 | 差值 |
|---|---:|---:|---:|
| overall_correct | 48 | 49 | 1 |
| overall_accuracy | 0.8 | 0.8167 | 0.016699999999999937 |
| overall_abstain | 7 | 6 | -1 |
| real_fp | 2 | 2 | 0 |
| fake_detected | 30 | 31 | 1 |
| local_correct | 37 | 37 | 0 |
| local_accuracy | 0.6167 | 0.6167 | 0.0 |
| edited_detected | 10 | 10 | 0 |
| edited_abstain | 5 | 5 | 0 |
| unedited_fp | 3 | 3 | 0 |
| unedited_abstain | 12 | 12 | 0 |
| local_abstain | 17 | 17 | 0 |
| local_f1 | 0.6452 | 0.6452 | 0.0 |
| both_correct | 33 | 33 | 0 |
| iou_bbox_mean_edited | 0.3906 | 0.3906 | 0.0 |
| iou_mask_mean_edited | 0.3376 | 0.3376 | 0.0 |
| hit_bbox_n | 9 | 9 | 0 |

## 行为/工程指标

| 指标 | D0 | D1 |
|---|---:|---:|
| first_tool_counts | {'probe': 56, 'trufor': 4} | {'probe': 56, 'trufor': 4} |
| executed_order_counts | {'probe/trufor': 49, 'probe/trufor/pim': 7, 'trufor': 4} | {'probe/trufor': 49, 'probe/trufor/pim': 7, 'trufor': 4} |
| call_count_dist | {'2': 49, '3': 7, '1': 4} | {'2': 49, '3': 7, '1': 4} |
| expert_calls_total | 123 | 123 |
| expert_calls_mean | 2.05 | 2.05 |
| model_turns_mean | 4.783 | 4.783 |
| model_turns_p50 | 5.0 | 5.0 |
| model_turns_p95 | 6.0 | 6.0 |
| format_retries_total | 8 | 8 |
| truncated_calls_total | 8 | 8 |
| verdict_validation_status_counts | {'pass': 59, 'failed': 1} | {'pass': 59, 'pass_after_correction': 1} |
| verdict_validation_failed_n | 1 | 0 |
| label_conflict_correcting_checks | 0 | 0 |
| label_conflict_pending_extra_checks | 0 | 1 |
| extra_final_only_used_n | 0 | 1 |
| extra_final_only_resolved_n | 0 | 1 |
| extra_final_only_failed_n | 0 | 0 |
| extra_final_only_elapsed_s_total | 0.0 | 27.979 |
| local_downgrade_n | 0 | 0 |
| local_downgrade_classifications | {} | {} |
| synthesis_completed_n | 59 | 60 |
| synthesis_completion_rate | 0.9833 | 1.0 |

## 性能/资源指标

| 指标 | D0 | D1 |
|---|---:|---:|
| wall_elapsed_s | 2539.667 | 2550.064 |
| throughput_sessions_per_s | 0.02363 | 0.02353 |
| throughput_sessions_per_min | 1.418 | 1.412 |
| session_elapsed_mean_s | 154.274 | 154.139 |
| session_elapsed_p50_s | 146.966 | 146.334 |
| session_elapsed_p95_s | 276.809 | 276.959 |
| model_call_elapsed_p50_s | 21.6283 | 21.6428 |
| model_call_elapsed_p95_s | 56.352 | 56.2564 |
| model_call_ttft_p50_s | 0.4526 | 0.4451 |
| model_call_ttft_p95_s | 2.2139 | 2.2256 |
| peak_vram_gb | 38.394 | 38.394 |
| validation_final_protocol_calls_n | 10 | 10 |
| validation_final_protocol_elapsed_s_total | 386.578 | 373.279 |

GPU 摘要：
- D0: {"n": 10092, "interval_s": 0.25, "gpu_util_mean": 97.48, "gpu_util_p50": 100, "gpu_util_p95": 100, "gpu_util_max": 100, "mem_used_mb_mean": 38606.6, "mem_used_mb_max": 39315.1, "mem_total_mb": 49140.0}
- D1: {"n": 10123, "interval_s": 0.25, "gpu_util_mean": 97.08, "gpu_util_p50": 100, "gpu_util_p95": 100, "gpu_util_max": 100, "mem_used_mb_mean": 38552.0, "mem_used_mb_max": 39315.1, "mem_total_mb": 49140.0}

## 组内配对比较

| 维度 | both_correct | only_D0_correct | only_D1_correct | both_incorrect | McNemar exact p |
|---|---:|---:|---:|---:|---:|
| overall_status | 48 | 0 | 1 | 11 | 1.0 |
| local_status | 37 | 0 | 0 | 23 | 1.0 |
| both_correct | 33 | 0 | 0 | 27 | 1.0 |

## 逐图变化

| 样本 | 变化 |
|---|---|
| genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95 | {"verdict": ["Uncertain", "Fake"], "verdict_validation_status": ["failed", "pass_after_correction"], "verdict_validation_failed": [true, false], "extra_final_only_used": [false, true], "synthesis_status": ["skipped_invalid_verdict", "completed"]} |

