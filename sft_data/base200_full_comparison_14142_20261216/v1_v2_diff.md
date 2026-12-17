# §14.142 统计修正前后差异（v1→v2）

旧版：`legacy_v1_14142/summary.json` 与同目录旧报告；新版：根目录 v2 文件。仅离线重算，无重新推理。

| 组 | 范围 | 指标 | v1旧值 | v2修正值 | 说明 |
|---|---|---|---|---|---|
| D_fixed_dual | overall | balanced_accuracy | 0.8198 | 0.8042 | 同口径复核 |
| E_fixed_triple | overall | correct | 154 | 153 | 无效裁决/协议失败/主动弃权拆分 |
| E_fixed_triple | overall | abstain | 3 | 2 | 无效裁决/协议失败/主动弃权拆分 |
| E_fixed_triple | overall | accuracy_with_abstain_denominator | 0.77 | 0.765 | 无效裁决/协议失败/主动弃权拆分 |
| E_fixed_triple | overall | determined_accuracy | 0.7817 | 0.7846 | 无效裁决/协议失败/主动弃权拆分 |
| E_fixed_triple | overall | coverage | 0.985 | 0.975 | 无效裁决/协议失败/主动弃权拆分 |
| E_fixed_triple | overall | balanced_accuracy | 0.75 | 0.7437 | 无效裁决/协议失败/主动弃权拆分 |
| E_fixed_triple | overall | error | 43 | 42 | v1隐含error=n-correct-abstain（未单列协议失败） |
| E_fixed_triple | overall | protocol_failure | 未单列(0) | 3 | 新增协议校验/无可解析/运行失败独立分类 |
| F_fast | overall | balanced_accuracy | 0.8292 | 0.8021 | 同口径复核 |
| G_auto_deep | overall | balanced_accuracy | 0.8224 | 0.7417 | 同口径复核 |
| D_fixed_dual | local | balanced_accuracy | 0.7405 | 0.6976 | 同口径复核 |
| E_fixed_triple | local | edited_detected | 44 | 43 | 无效裁决/协议失败/主动弃权拆分 |
| E_fixed_triple | local | local_false_positive | 39 | 38 | 无效裁决/协议失败/主动弃权拆分 |
| E_fixed_triple | local | local_abstain_all | 17 | 16 | 无效裁决/协议失败/主动弃权拆分 |
| E_fixed_triple | local | precision | 0.5301 | 0.5309 | 无效裁决/协议失败/主动弃权拆分 |
| E_fixed_triple | local | recall | 0.7333 | 0.7167 | 无效裁决/协议失败/主动弃权拆分 |
| E_fixed_triple | local | f1 | 0.6154 | 0.6099 | 无效裁决/协议失败/主动弃权拆分 |
| E_fixed_triple | local | balanced_accuracy | 0.7274 | 0.6762 | 无效裁决/协议失败/主动弃权拆分 |
| E_fixed_triple | local | correct | 133 | 132 | v1正确=局部TP+未编辑Not tampered；不扣协议失败 |
| E_fixed_triple | local | error | 50 | 49 | v1隐含error=n-正确-局部弃权（未单列协议失败） |
| E_fixed_triple | local | protocol_failure | 未单列(0) | 3 | 新增协议校验/无可解析/运行失败独立分类 |
| G_auto_deep | local | balanced_accuracy | 0.7357 | 0.6036 | 同口径复核 |
| C_pim | localization | all_edited_iou_bbox_primary | 0.514 | 0.5054 | C主口径改为全60编辑图zero-imputed；非空预测区域另列 |
| C_pim | localization | all_edited_iou_mask_primary | 0.4479 | 0.4405 | C主口径改为全60编辑图zero-imputed；非空预测区域另列 |
| E_fixed_triple | localization | edited_localization_hit | 40 | 39 | 有效裁决输出区域命中；E invalid排除 |
| E_fixed_triple | localization | final_tampered_and_localization_correct | 40 | 39 | 无效裁决不计入 |
| E_fixed_triple | localization | all_edited_iou_bbox_mean | 0.4987 | 0.488 | 无效预测区域IoU计0 |
| E_fixed_triple | localization | all_edited_iou_mask_mean | 0.4434 | 0.4336 | 无效预测区域IoU计0 |
| E_fixed_triple | localization | final_tampered_subset_iou_bbox_mean | 0.6801 | 0.6809 | 无效裁决排除 |
| E_fixed_triple | localization | final_tampered_subset_iou_mask_mean | 0.6046 | 0.605 | 无效裁决排除 |
| E_fixed_triple | localization | final_tampered_subset_n | 44 | 43 | 无效裁决排除 |
| A_probe vs E_fixed_triple | paired_overall | b/c and p | 23/30 p=0.4101027164 | 24/30 p=0.4966174353 | 无效裁决不再计正确 |
| B_trufor vs E_fixed_triple | paired_local | b/c and p | 43/13 p=7.333218397e-05 | 43/12 p=3.305376473e-05 | 无效裁决不再计正确 |
| D_fixed_dual vs E_fixed_triple | paired_local | b/c and p | 39/22 p=0.0396170149 | 39/21 p=0.02734013387 | 无效裁决不再计正确 |
| D_fixed_dual vs E_fixed_triple | paired_overall | b/c and p | 18/11 p=0.2649308965 | 19/11 p=0.2004884221 | 无效裁决不再计正确 |
| E_fixed_triple vs F_fast | paired_overall | b/c and p | 15/21 p=0.4050322461 | 15/22 p=0.3240086001 | 无效裁决不再计正确 |
| E_fixed_triple vs G_auto_deep | paired_local | b/c and p | 41/33 p=0.4159851975 | 40/33 p=0.4827885568 | 无效裁决不再计正确 |
| E_fixed_triple vs G_auto_deep | paired_overall | b/c and p | 20/16 p=0.617719317 | 20/17 p=0.7428293587 | 无效裁决不再计正确 |
| E_fixed_triple | historical_paired | local_new_correct | 5 | 4 | 无效裁决/新口径重算逐图得失 |
| E_fixed_triple | historical_paired | local_new_fp | 17 | 16 | 无效裁决/新口径重算逐图得失 |
| E_fixed_triple | historical_paired | new_abstain | 3 | 2 | 无效裁决/新口径重算逐图得失 |
| E_fixed_triple | historical_paired | new_local_protocol_failure | 0 | 3 | 无效裁决/新口径重算逐图得失 |
| E_fixed_triple | historical_paired | new_overall_protocol_failure | 0 | 3 | 无效裁决/新口径重算逐图得失 |
| E_fixed_triple | historical_paired | overall_lost_correct | 18 | 19 | 无效裁决/新口径重算逐图得失 |

完整变动（含未变化项）见 `v1_v2_diff.json` `rows_all`。结构/语义修正与结论影响见 `report.md` §10 与 `analysis.md` §6。
