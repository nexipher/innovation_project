# §14.202 I 组 FakeVLM 2000 图正式对照执行摘要

- 完成：100/100 批、2000/2000 图；推理失败 0；batch001 工程验证 PASS；官方问题逐字、BF16+FA2+16+4 官方配置实际执行并通过 FA2 生效验证。
- I 正式指标：Acc **0.6035**，Macro-F1 **0.602**，BalancedAcc 0.6159；Real P/R/F1 0.5032/0.6775/0.5775；Fake P/R/F1 0.7205/0.5542/0.6265；RealFP 258，FakeRecall 0.5542，UNPARSEABLE 0，SF(含UNPARSEABLE) 0，解释率 0.598。
- 输出形态：正常分类+解释 1196；仅标签 804；UNPARSEABLE 0；推理失败 0；异常字符 1300；重复 68；达256上限 317。灵敏度解析 Acc 0.6035/Macro-F1 0.602，分歧 0（原文全保留）。
- I vs H_qwen：ΔAcc +5.75pp（CI95 [3.05, 8.4]），McNemar p=3.82e-05；I挽回 442 / I恶化 327；ΔF1 0.075（CI95 [4.76, 10.3]）。
- I vs F_fast：ΔAcc -10.75pp（CI95 [-13.05, -8.4]），McNemar p=0.0；I挽回 223 / I恶化 438；ΔF1 -0.1224（CI95 [-14.62, -9.98]）。
- I vs G_auto_deep：ΔAcc -9.45pp（CI95 [-12.05, -6.9]），McNemar p=0.0；I挽回 260 / I恶化 449；ΔF1 -0.1165（CI95 [-14.27, -9.17]）。
- I vs A_probe：ΔAcc -5.85pp（CI95 [-8.1, -3.5]），McNemar p=1.06e-06；I挽回 226 / I恶化 343；ΔF1 -0.0553（CI95 [-7.7, -3.27]）。
- I vs D_fixed_dual：ΔAcc -10.55pp（CI95 [-13.15, -8.05]），McNemar p=0.0；I挽回 260 / I恶化 471；ΔF1 -0.1269（CI95 [-15.13, -10.29]）。
- I vs E_fixed_triple：ΔAcc -7.15pp（CI95 [-10.0, -4.55]），McNemar p=5.1e-07；I挽回 330 / I恶化 473；ΔF1 -0.0991（CI95 [-12.78, -7.37]）。
- 成本：batch wall 合计 3118s，吞吐 2309.17 图/h，单图生成摊销均值 1.5132s，峰值 alloc/reserved 23.54/26.5GB。
- 交付物：`REPORT_14202.md`、`analysis/per_image_comparison.csv/json`、A–I指标/配对/成本/原始输出/分歧/代表案例、`config/`快照、`stage_reports/`、I审核工作台 `review_i/` + 独立增量ZIP。未改 Base/A–H，未触碰 FakeShield，未 SFT，未合并 main。
