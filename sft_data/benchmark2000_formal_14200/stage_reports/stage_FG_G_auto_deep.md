# §2026-12-28T05:02:56+08:00 阶段报告 G_auto_deep

- 生成时间：2026-12-28T05:02:56+08:00；样本数：2000（可用批次 [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100]）
- 运行阶段：FG
- 总体 formal：n=2000 Acc=0.698 Macro-F1=0.7185 BalancedAcc=0.726 Real P/R/F1=0.6176/0.8662/0.7211 Fake P/R/F1=0.9202/0.5858/0.7159 abstain=77 SF=37 coverage=0.943
- 总体 raw：Acc=0.709 Macro-F1=0.724 abstain=82 SF=1
- 局部 formal：n=2000 TP/FP/FN/TN=235/117/565/768 P/R/F1=0.6676/0.2938/0.408 abstain=479 SF=37 (explicit FN=364, abstain FN=185, SF FN=16)
- 局部 raw：P/R/F1=0.6593/0.3/0.4124
- 总体+局部联合：both_correct=962/2000 (0.481), overall_correct_local_wrong=122, overall_wrong_local_correct=36
- 定位主指标（primary_783，source=final_prediction）：n=783 bbox IoU mean=0.1642 mask IoU mean=0.1395 hit(bbox>=0.1)=0.2388 hit(mask>=0.1)=0.2465 predicted_any=0.2874
- Agent 行为：avg_calls=2.185 first_call={'probe': 0.992, 'trufor': 0.008} tool_call_rate={'probe': 0.992, 'trufor': 0.9985, 'pim': 0.1945} retests=1242 last_check_retests=1242 pim_called=389 pim_increment=346/389 strong_hit_adopted=157/198 strong_fp_excluded=74/195 weak_overadopt=131 conflict=1354 citation_pass=1877 SF=37
- 成本：batch_wall_mean_s=775.034 throughput=92.899 img/h per_image_elapsed_mean=139.2361 p90=213.7873 p95=247.5565 input_tokens_mean=80097.6015 generated_tokens_mean=1648.4545 peak_vram_max=0.0 cache_hit_rate=0.9735 online_est_mean_s=None
- 失败/异常归因（自动）：{'overall_wrong': 490, 'local_wrong': 481, 'format_retry_or_invalid_model_turn': 120, 'truncated_call': 118, 'evidence_check_issue': 123, 'abstain': 485, 'system_failure': 37}
- 归因说明：全部为客观统计或运行时自动规则/semantic_audit，非人工审核。
