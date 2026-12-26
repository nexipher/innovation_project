# §2026-12-27T07:08:33+08:00 阶段报告 F_fast

- 生成时间：2026-12-27T07:08:33+08:00；样本数：2000（可用批次 [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100]）
- 运行阶段：FG
- 总体 formal：n=2000 Acc=0.711 Macro-F1=0.7244 BalancedAcc=0.7459 Real P/R/F1=0.6144/0.92/0.7367 Fake P/R/F1=0.9436/0.5717/0.712 abstain=73 SF=2 coverage=0.9625
- 总体 raw：Acc=0.7115 Macro-F1=0.7245 abstain=73 SF=0
- 定位主指标（primary_783，source=final_prediction）：n=783 bbox IoU mean=0.0 mask IoU mean=0.0 hit(bbox>=0.1)=0.0 hit(mask>=0.1)=0.0 predicted_any=0.0
- Agent 行为：avg_calls=1.671 first_call={'probe': 1.0} tool_call_rate={'probe': 1.0, 'trufor': 0.6675, 'pim': 0.004} retests=1334 last_check_retests=17 pim_called=8 pim_increment=8/8 strong_hit_adopted=119/138 strong_fp_excluded=59/99 weak_overadopt=21 conflict=1352 citation_pass=1974 SF=2
- 成本：batch_wall_mean_s=297.816 throughput=241.76 img/h per_image_elapsed_mean=None p90=None p95=None input_tokens_mean=31865.002 generated_tokens_mean=551.648 peak_vram_max=41.41 cache_hit_rate=0.9985 online_est_mean_s=None
- 失败/异常归因（自动）：{'abstain': 73, 'overall_wrong': 503, 'format_retry_or_invalid_model_turn': 1, 'truncated_call': 1, 'evidence_check_issue': 26, 'system_failure': 2}
- 归因说明：全部为客观统计或运行时自动规则/semantic_audit，非人工审核。
