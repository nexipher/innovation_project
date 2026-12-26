# §2026-12-26T22:26:32+08:00 阶段报告 B_trufor

- 生成时间：2026-12-26T22:26:32+08:00；样本数：2000（可用批次 [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100]）
- 运行阶段：ABC
- 局部 formal：n=2000 TP/FP/FN/TN=286/124/514/1076 P/R/F1=0.6976/0.3575/0.4727 abstain=0 SF=0 (explicit FN=514, abstain FN=0, SF FN=0)
- 局部 raw：P/R/F1=0.6976/0.3575/0.4727
- 总体+局部联合：both_correct=0/2000 (0.0), overall_correct_local_wrong=0, overall_wrong_local_correct=0
- 定位主指标（primary_783，source=raw_expert_map）：n=783 bbox IoU mean=0.3587 mask IoU mean=0.3192 hit(bbox>=0.1)=0.6871 hit(mask>=0.1)=0.5504 predicted_any=0.9617
- 成本：batch_wall_mean_s=16.33 throughput=4409.193 img/h per_image_elapsed_mean=0.8159 p90=0.947 p95=0.9754 input_tokens_mean=None generated_tokens_mean=None peak_vram_max=None cache_hit_rate=None online_est_mean_s=None
- 失败/异常归因（自动）：{'local_wrong': 638}
- 归因说明：全部为客观统计或运行时自动规则/semantic_audit，非人工审核。
