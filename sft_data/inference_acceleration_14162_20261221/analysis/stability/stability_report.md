# §14.162 稳定性分析（诊断40图）

生成时间：2026-12-21T10:18:44；B1–B3轮次：['B1', 'B2', 'B3']；历史B0含§14.161全60图过滤到诊断40。

## 1. 各轮指标

| run | overall correct/acc | local correct/acc | local P/R/F1 | TP/18 | FP/42 | bboxIoU hit | calls | PIM | turns | retries/trunc | evidence_check | synthesis |
|---|---|---|---|---|---|---|---:|---:|---:|---|---|---|
| A0 | 33/0.825 | 24/0.6 | 0.8/0.6154/0.6957 | 8/18 | 2/42 | 0.4134/0.6154 | 82 | 3 | 195 | 6/5 | {'pass': 39, 'pass_after_correction': 1} | {'completed': 39, 'skipped_invalid_verdict': 1} |
| B0 | 32/0.8 | 20/0.5 | 0.8571/0.4615/0.6 | 6/18 | 1/42 | 0.2775/0.3846 | 83 | 4 | 196 | 9/8 | {'pass': 37, 'failed': 2, 'pass_after_correction': 1} | {'completed': 40} |
| C0 | 30/0.75 | 25/0.625 | 0.75/0.4615/0.5714 | 6/18 | 2/42 | 0.3182/0.4615 | 82 | 4 | 197 | 11/10 | {'pass': 37, 'failed': 3} | {'completed': 39, 'skipped_invalid_verdict': 1} |
| B1 | 32/0.8 | 23/0.575 | 1.0/0.5385/0.7 | 7/18 | 0/42 | 0.3458/0.5385 | 84 | 5 | 199 | 6/6 | {'pass': 36, 'pass_after_correction': 1, 'failed': 3} | {'completed': 40} |
| B2 | 33/0.825 | 28/0.7 | 0.8889/0.6154/0.7273 | 8/18 | 1/42 | 0.3689/0.4615 | 85 | 6 | 197 | 15/13 | {'pass_after_correction': 1, 'pass': 39} | {'completed': 39, 'skipped_invalid_verdict': 1} |
| B3 | 30/0.75 | 21/0.525 | 0.6364/0.5385/0.5833 | 7/18 | 4/42 | 0.371/0.4615 | 83 | 4 | 198 | 3/1 | {'pass': 37, 'failed': 3} | {'completed': 39, 'skipped_invalid_verdict': 1} |

## 2. B1–B3 均值/范围（min–max）

| metric | rounds | mean | min | max | range |
|---|---|---:|---:|---:|---:|
| overall_correct | [32, 33, 30] | 31.6667 | 30 | 33 | 3 |
| overall_accuracy | [0.8, 0.825, 0.75] | 0.7917 | 0.75 | 0.825 | 0.075 |
| overall_abstain | [5, 4, 7] | 5.3333 | 4 | 7 | 3 |
| overall_bal_acc | [0.7637, 0.8159, 0.7088] | 0.7628 | 0.7088 | 0.8159 | 0.1071 |
| overall_precision | [0.9583, 0.9167, 0.9167] | 0.9306 | 0.9167 | 0.9583 | 0.0416 |
| overall_recall | [0.8846, 0.8462, 0.8462] | 0.859 | 0.8462 | 0.8846 | 0.0384 |
| overall_f1 | [0.92, 0.88, 0.88] | 0.8933 | 0.88 | 0.92 | 0.04 |
| real_fp | [1, 2, 2] | 1.6667 | 1 | 2 | 1 |
| fake_missed_to_real | [2, 1, 1] | 1.3333 | 1 | 2 | 1 |
| fake_abstain | [1, 3, 3] | 2.3333 | 1 | 3 | 2 |
| local_correct | [23, 28, 21] | 24 | 21 | 28 | 7 |
| local_accuracy | [0.575, 0.7, 0.525] | 0.6 | 0.525 | 0.7 | 0.175 |
| local_precision | [1.0, 0.8889, 0.6364] | 0.8418 | 0.6364 | 1.0 | 0.3636 |
| local_recall_tp_over_edited | [0.5385, 0.6154, 0.5385] | 0.5641 | 0.5385 | 0.6154 | 0.0769 |
| local_f1 | [0.7, 0.7273, 0.5833] | 0.6702 | 0.5833 | 0.7273 | 0.144 |
| local_edited_tp | [7, 8, 7] | 7.3333 | 7 | 8 | 1 |
| local_edited_fn_nottampered | [2, 2, 2] | 2 | 2 | 2 | 0 |
| local_edited_uncertain | [4, 3, 4] | 3.6667 | 3 | 4 | 1 |
| local_edited_fp | [0, 1, 4] | 1.6667 | 0 | 4 | 4 |
| local_unedited_uncertain | [11, 6, 9] | 8.6667 | 6 | 11 | 5 |
| local_both_correct | [20, 25, 18] | 21 | 18 | 25 | 7 |
| local_both_correct_rate | [0.5, 0.625, 0.45] | 0.525 | 0.45 | 0.625 | 0.175 |
| local_measure_coverage | [1.0, 1.0, 1.0] | 1.0 | 1.0 | 1.0 | 0.0 |
| iou_bbox_zero_imputed | [0.3458, 0.3689, 0.371] | 0.3619 | 0.3458 | 0.371 | 0.0252 |
| iou_mask_zero_imputed | [0.2974, 0.3249, 0.318] | 0.3134 | 0.2974 | 0.3249 | 0.0275 |
| bbox_hit_rate | [0.5385, 0.4615, 0.4615] | 0.4872 | 0.4615 | 0.5385 | 0.077 |
| calls_total | [84, 85, 83] | 84 | 83 | 85 | 2 |
| calls_mean | [2.1, 2.125, 2.075] | 2.1 | 2.075 | 2.125 | 0.05 |
| pim_samples | [5, 6, 4] | 5 | 4 | 6 | 2 |
| turns_total | [199, 197, 198] | 198 | 197 | 199 | 2 |
| turns_mean | [4.975, 4.925, 4.95] | 4.95 | 4.925 | 4.975 | 0.05 |
| last_check_samples | [40, 40, 40] | 40 | 40 | 40 | 0 |
| last_check_items | [85, 92, 85] | 87.3333 | 85 | 92 | 7 |
| last_check_called | [59, 61, 57] | 59 | 57 | 61 | 4 |
| format_retries | [6, 15, 3] | 8 | 3 | 15 | 12 |
| format_retry_samples | [4, 8, 2] | 4.6667 | 2 | 8 | 6 |
| truncated_calls | [6, 13, 1] | 6.6667 | 1 | 13 | 12 |
| truncated_samples | [4, 8, 1] | 4.3333 | 1 | 8 | 7 |
| verdict_validation_failed_samples | [0, 1, 1] | 0.6667 | 0 | 1 | 1 |
| synthesis_completed_n | [40, 39, 39] | 39.3333 | 39 | 40 | 1 |
| elapsed_s_sum | [3375.846, 3699.027, 3034.623] | 3369.832 | 3034.623 | 3699.027 | 664.404 |
| elapsed_s_mean | [84.396, 92.476, 75.866] | 84.246 | 75.866 | 92.476 | 16.61 |
| elapsed_s_p50 | [75.424, 82.553, 71.46] | 76.479 | 71.46 | 82.553 | 11.093 |
| elapsed_s_max | [287.479, 440.568, 134.421] | 287.4893 | 134.421 | 440.568 | 306.147 |
| generated_tokens_sum | [88071, 102584, 77695] | 89450 | 77695 | 102584 | 24889 |
| input_tokens_sum | [3330227, 3478260, 3257458] | 3355315 | 3257458 | 3478260 | 220802 |
| synthesis_tokens_sum | [9227, 8578, 8960] | 8921.6667 | 8578 | 9227 | 649 |
| synthesis_elapsed_s_sum | [353.486, 319.257, 331.696] | 334.813 | 319.257 | 353.486 | 34.229 |

## 3. 一致率与四类

- B1–B3 标签一致：{'n': 40, 'true_n': 15, 'rate': 0.375}；顺序一致：{'n': 40, 'true_n': 31, 'rate': 0.775}；bbox一致：{'n': 40, 'true_n': 29, 'rate': 0.725}
- B0–B3（4轮）标签一致：{'n': 40, 'true_n': 12, 'rate': 0.3}；顺序一致：{'n': 40, 'true_n': 29, 'rate': 0.725}；bbox一致：{'n': 40, 'true_n': 28, 'rate': 0.7}
- 四类：{'engineering_anomaly': 19, 'volatile_between_runs': 13, 'stable_fixed_deviation_from_A': 2, 'stable_correct': 6}
- 纯标签结果类：{'stable_correct': 12, 'volatile_labels': 25, 'stable_fixed_deviation_from_A': 2, 'stable_wrong_same_as_A': 1}
- 工程事件样本数：19；标签波动样本：['autosplice__41587__edited', 'autosplice__44747__authentic', 'autosplice__51724__edited', 'autosplice__55762__edited', 'autosplice__67476__authentic', 'autosplice__67476__edited', 'columbia__canong3_canonxt_sub_15__edited', 'columbia__canong3_kodakdcs330_sub_04__authentic', 'columbia__canong3_kodakdcs330_sub_18__authentic', 'eb_gen_016_letter_style_real__edited', 'eb_gen_024_cat__original', 'eb_gen_026_bird__edited', 'eb_gen_045_letter_style_outdoor__original', 'eb_gen_081_ostrich__edited', 'genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95', 'genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95', 'genimage__SD14__977_sdv4_00143__q95', 'genimage__SD15__836_sdv5_00039__q95', 'genimage__Wukong__425_wukong_image188__q95', 'mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95', 'mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95', 'mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95', 'mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95', 'mnw__Real__DIV2K_valid_HR__0824__q95', 'mnw__Real__DIV2K_valid_HR__0857__q95']

## 4. 首次输出分歧（成对）

| pair | samples | all_raw_equal | differ | first_diff_call_hist | prompt_sha_equal_counts |
|---|---:|---:|---:|---|---|
| A0_vs_B1 | 40 | 0 | 40 | {'0': 39, '1': 1} | {'True': 40} |
| A0_vs_C0 | 40 | 0 | 40 | {'0': 38, '1': 2} | {'True': 40} |
| B0_vs_B1 | 40 | 0 | 40 | {'0': 37, '1': 2, '3': 1} | {'True': 40} |
| B1_vs_B2 | 40 | 0 | 40 | {'1': 10, '0': 29, '3': 1} | {'True': 40} |
| B1_vs_B3 | 40 | 0 | 40 | {'1': 9, '0': 30, '2': 1} | {'True': 40} |
| B1_vs_C0 | 40 | 0 | 40 | {'0': 38, '1': 2} | {'True': 40} |
| B2_vs_B3 | 40 | 0 | 40 | {'1': 9, '2': 1, '0': 30} | {'True': 40} |

## 5. 输入/证据一致性 vs A0

| run | compared | prompt_sha equal | input_stats equal | evidence equal(common experts) | tool set same |
|---|---:|---:|---:|---:|---:|
| B0 | 40 | 40 | 40 | 40/40 | 35 |
| C0 | 40 | 40 | 40 | 40/40 | 36 |
| B1 | 40 | 40 | 40 | 40/40 | 36 |
| B2 | 40 | 40 | 40 | 40/40 | 35 |
| B3 | 40 | 40 | 40 | 40/40 | 35 |

## 6. 波动样本排序（前10）

| rank | sample_id | score | class | dimensions | engineering | B1/B2/B3 labels |
|---:|---|---:|---|---|---|---|
| 1 | `mnw__Real__DIV2K_valid_HR__0857__q95` | 57 | engineering_anomaly | ['verdict', 'local', 'order', 'bbox', 'turns', 'pim', 'evidence_check'] | ['B1:evidence_check=pass_after_correction'] | Uncertain/Uncertain/Fake/Tampered/Fake/Tampered |
| 2 | `columbia__canong3_canonxt_sub_15__edited` | 57 | engineering_anomaly | ['verdict', 'local', 'order', 'bbox', 'turns', 'pim', 'format_retries', 'truncated_calls'] | ['B2:truncated_calls=1', 'B2:format_retries=1'] | Fake/Tampered/Uncertain/Uncertain/Uncertain/Uncertain |
| 3 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 51 | engineering_anomaly | ['verdict', 'local', 'order', 'pim', 'format_retries', 'truncated_calls'] | ['B1:truncated_calls=3', 'B1:format_retries=3', 'B2:truncated_calls=6', 'B2:format_retries=7', 'B2:protocol_violations=2'] | Uncertain/Uncertain/Real/Not tampered/Real/Not tampered |
| 4 | `eb_gen_016_letter_style_real__edited` | 48 | engineering_anomaly | ['verdict', 'order', 'bbox', 'turns', 'pim', 'format_retries', 'truncated_calls'] | ['B2:truncated_calls=1', 'B2:format_retries=2', 'B2:verdict_validation_failed', 'B2:synthesis=skipped_invalid_verdict', 'B3:truncated_calls=1', 'B3:format_retries=2', 'B3:verdict_validation_failed', 'B3:synthesis=skipped_invalid_verdict'] | Fake/Tampered/Uncertain/Tampered/Uncertain/Tampered |
| 5 | `mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95` | 34 | volatile_between_runs | ['local', 'order', 'bbox', 'turns', 'pim'] | [] | Fake/Uncertain/Fake/Uncertain/Fake/Tampered |
| 6 | `autosplice__41587__edited` | 34 | volatile_between_runs | ['verdict', 'local', 'bbox', 'turns'] | [] | Real/Not tampered/Fake/Tampered/Fake/Tampered |
| 7 | `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95` | 33 | engineering_anomaly | ['local', 'order', 'turns', 'pim', 'evidence_check'] | ['B3:evidence_check=failed'] | Uncertain/Not tampered/Uncertain/Uncertain/Uncertain/Uncertain |
| 8 | `genimage__SD15__836_sdv5_00039__q95` | 32 | volatile_between_runs | ['local', 'order', 'bbox', 'turns', 'pim'] | [] | Fake/Uncertain/Fake/Uncertain/Fake/Tampered |
| 9 | `mnw__Real__DIV2K_valid_HR__0824__q95` | 32 | engineering_anomaly | ['verdict', 'local', 'evidence_check'] | ['B1:evidence_check=failed'] | Real/Uncertain/Real/Not tampered/Uncertain/Uncertain |
| 10 | `columbia__canong3_kodakdcs330_sub_18__authentic` | 31 | engineering_anomaly | ['local', 'turns', 'format_retries', 'truncated_calls'] | ['B2:truncated_calls=1', 'B2:format_retries=1'] | Real/Not tampered/Real/Uncertain/Real/Not tampered |
