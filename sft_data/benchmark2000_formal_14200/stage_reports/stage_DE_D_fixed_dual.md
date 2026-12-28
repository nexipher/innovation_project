# §2026-12-28T19:01:43+08:00 阶段报告 D_fixed_dual

- 生成时间：2026-12-28T19:01:43+08:00；样本数：2000（可用批次 [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100]）
- 运行阶段：DE
- 总体 formal：n=2000 Acc=0.709 Macro-F1=0.7289 BalancedAcc=0.7341 Real P/R/F1=0.6335/0.86/0.7296 Fake P/R/F1=0.9068/0.6083/0.7282 abstain=64 SF=45 coverage=0.9455
- 总体 raw：Acc=0.7295 Macro-F1=0.741 abstain=64 SF=0
- 局部 formal：n=2000 TP/FP/FN/TN=259/105/541/976 P/R/F1=0.7115/0.3237/0.445 abstain=146 SF=45 (explicit FN=469, abstain FN=53, SF FN=19)
- 局部 raw：P/R/F1=0.7139/0.3275/0.449
- 总体+局部联合：both_correct=1171/2000 (0.5855), overall_correct_local_wrong=172, overall_wrong_local_correct=56
- 定位主指标（primary_783，source=final_prediction）：n=783 bbox IoU mean=0.1865 mask IoU mean=0.1605 hit(bbox>=0.1)=0.2708 hit(mask>=0.1)=0.2784 predicted_any=0.3116
- Agent 行为：avg_calls=2.0 first_call={'probe': 1.0} tool_call_rate={'probe': 1.0, 'trufor': 1.0, 'pim': 0.0} retests=0 last_check_retests=0 pim_called=0 pim_increment=0/0 strong_hit_adopted=181/184 strong_fp_excluded=41/151 weak_overadopt=116 conflict=1360 citation_pass=1937 SF=45
- 成本：batch_wall_mean_s=476.863 throughput=150.987 img/h per_image_elapsed_mean=87.4225 p90=117.6946 p95=134.942 input_tokens_mean=38204.4805 generated_tokens_mean=946.516 peak_vram_max=38.486 cache_hit_rate=1.0 online_est_mean_s=88.3517
- 失败/异常归因（自动）：{'overall_wrong': 473, 'local_wrong': 574, 'abstain': 155, 'evidence_check_issue': 63, 'system_failure': 45, 'format_retry_or_invalid_model_turn': 30, 'truncated_call': 30}
- 归因说明：全部为客观统计或运行时自动规则/semantic_audit，非人工审核。
