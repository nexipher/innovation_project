# §2026-12-29T15:17:37+08:00 阶段报告 E_fixed_triple

- 生成时间：2026-12-29T15:17:37+08:00；样本数：2000（可用批次 [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100]）
- 运行阶段：DE
- 总体 formal：n=2000 Acc=0.675 Macro-F1=0.7011 BalancedAcc=0.6727 Real P/R/F1=0.6571/0.6613/0.6592 Fake P/R/F1=0.8129/0.6842/0.743 abstain=57 SF=128 coverage=0.9075
- 总体 raw：Acc=0.714 Macro-F1=0.7199 abstain=74 SF=1
- 局部 formal：n=2000 TP/FP/FN/TN=399/351/401/565 P/R/F1=0.532/0.4988/0.5148 abstain=308 SF=128 (explicit FN=249, abstain FN=94, SF FN=58)
- 局部 raw：P/R/F1=0.5257/0.55/0.5376
- 总体+局部联合：both_correct=938/2000 (0.469), overall_correct_local_wrong=213, overall_wrong_local_correct=25
- 定位主指标（primary_783，source=final_prediction）：n=783 bbox IoU mean=0.2274 mask IoU mean=0.1976 hit(bbox>=0.1)=0.3729 hit(mask>=0.1)=0.3729 predicted_any=0.4917
- Agent 行为：avg_calls=3.0 first_call={'probe': 1.0} tool_call_rate={'probe': 1.0, 'trufor': 1.0, 'pim': 1.0} retests=0 last_check_retests=0 pim_called=2000 pim_increment=1734/2000 strong_hit_adopted=227/245 strong_fp_excluded=61/320 weak_overadopt=352 conflict=949 citation_pass=1785 SF=128
- 成本：batch_wall_mean_s=694.299 throughput=103.702 img/h per_image_elapsed_mean=124.2868 p90=203.7033 p95=252.1837 input_tokens_mean=54761.0285 generated_tokens_mean=1194.5085 peak_vram_max=38.486 cache_hit_rate=0.9938 online_est_mean_s=125.3762
- 失败/异常归因（自动）：{'abstain': 309, 'overall_wrong': 465, 'local_wrong': 600, 'system_failure': 128, 'evidence_check_issue': 215, 'format_retry_or_invalid_model_turn': 134, 'truncated_call': 134}
- 归因说明：全部为客观统计或运行时自动规则/semantic_audit，非人工审核。
