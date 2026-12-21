# §14.165 逐图差异与典型改判案例

以下按对照对列出所有发生总体/局部/专家路径/bbox/证据异常的样本；详情见 changed_cases.json 与 summary.json。

## A_vs_C1

- 变更摘要: {"local_label_changed": 24, "unedited_new_fp": 3, "bbox_changed": 11, "expert_order_changed": 11, "expert_count_changed": 11, "edited_tampered_lost": 3, "overall_label_changed": 3}
- 专题摘要: {"overall_change_classes": {"correct_to_abstain": 1, "correct_to_error": 2}, "local_change_classes": {"correct_to_error": 4, "correct_to_abstain": 4, "abstain_to_correct": 10, "error_to_abstain": 2, "abstain_to_error": 2, "error_to_correct": 2}, "measured_not_adopted_b": 8, "sufficient_not_adopted_b": 3, "new_unedited_fp_b": 3, "bbox_shift_or_loss_b": 5, "expert_path_change_with_label_change": 6, "evidence_or_format_or_verdict_issue_cases": 9, "cause_tag_counts": {"engineering_anomaly_or_issue": 13, "backend_fixed_or_prompt_following_offset": 31, "model_judgment": 3}}

| sample | truth | a→b verdict/local | order change | bbox change | evidence/issues | first divergence call/turn |
|---|---|---|---|---|---|---|
| `genimage__SD15__836_sdv5_00039__q95` | Fake/Not tampered | Fake/Not tampered → Fake/Tampered | N (['probe', 'trufor']→['probe', 'trufor']) | Y | ev pass/pass_after_correction | 0/1 |
| `genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95` | Real/Not tampered | Real/Not tampered → Real/Not tampered | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | turns 4/6 | 0/1 |
| `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95` | Fake/Not tampered | Fake/Not tampered → Fake/Tampered | N (['probe', 'trufor']→['probe', 'trufor']) | Y | — | 0/1 |
| `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95` | Fake/Not tampered | Fake/Not tampered → Fake/Uncertain | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | — | 1/2 |
| `mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95` | Fake/Not tampered | Fake/Uncertain → Fake/Not tampered | Y (['probe', 'trufor', 'pim']→['probe', 'trufor']) | N | turns 6/5 | 0/1 |
| `mnw__Real__DIV2K_valid_HR__0857__q95` | Real/Not tampered | Uncertain/Not tampered → Uncertain/Uncertain | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | — | 0/1 |
| `autosplice__67476__authentic` | Real/Not tampered | Fake/Uncertain → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 5/6 | 0/1 |
| `autosplice__67476__edited` | Fake/Tampered | Fake/Not tampered → Fake/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | N | — | 0/1 |
| `autosplice__51724__authentic` | Real/Not tampered | Uncertain/Uncertain → Uncertain/Uncertain | Y (['trufor', 'pim', 'probe']→['trufor', 'pim']) | N | ev failed/pass,turns 7/5 | 0/1 |
| `autosplice__51724__edited` | Fake/Tampered | Fake/Uncertain → Fake/Tampered | N (['probe', 'trufor']→['probe', 'trufor']) | Y | turns 4/5 | 0/1 |
| `columbia__canong3_kodakdcs330_sub_13__edited` | Fake/Tampered | Fake/Tampered → Fake/Tampered | Y (['probe', 'trufor']→['trufor']) | N | turns 3/2 | 0/1 |
| `eb_gen_045_letter_style_outdoor__original` | Fake/Not tampered | Fake/Not tampered → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | Y | — | 0/1 |
| `eb_gen_026_bird__original` | Fake/Not tampered | Fake/Uncertain → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | — | 0/1 |
| `eb_gen_026_bird__edited` | Fake/Tampered | Fake/Tampered → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | Y | — | 0/1 |
| `eb_gen_024_cat__original` | Fake/Not tampered | Fake/Uncertain → Fake/Tampered | N (['probe', 'trufor']→['probe', 'trufor']) | Y | turns 4/5 | 0/1 |
| `genimage__ADM__161_adm_85__q95` | Fake/Not tampered | Fake/Uncertain → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 5/4 | 0/1 |
| `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95` | Fake/Not tampered | Uncertain/Tampered → Uncertain/Not tampered | Y (['probe', 'trufor', 'pim']→['probe', 'trufor']) | Y | turns 7/5 | 0/1 |
| `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95` | Fake/Not tampered | Fake/Not tampered → Fake/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 5/4 | 0/1 |
| `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95` | Fake/Not tampered | Fake/Uncertain → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 4/5 | 0/1 |
| `mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95` | Fake/Not tampered | Fake/Uncertain → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 4/5 | 0/1 |
| `mnw__Real__DIV2K_valid_HR__0858__q95` | Real/Not tampered | Real/Not tampered → Uncertain/Not tampered | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | turns 5/7 | 0/1 |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | Real/Not tampered | Real/Uncertain → Real/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | ev failed/pass | 0/1 |
| `autosplice__41587__edited` | Fake/Tampered | Fake/Tampered → Real/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | Y | — | 0/1 |
| `autosplice__63067__edited` | Fake/Tampered | Fake/Uncertain → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | — | 0/1 |
| `autosplice__55762__edited` | Fake/Tampered | Fake/Uncertain → Fake/Tampered | N (['probe', 'trufor']→['probe', 'trufor']) | Y | turns 4/5 | 0/1 |
| `columbia__canonxt_kodakdcs330_sub_11__edited` | Fake/Tampered | Fake/Tampered → Fake/Tampered | Y (['probe', 'trufor']→['trufor']) | N | turns 4/2 | 0/1 |
| `columbia__canong3_kodakdcs330_sub_04__authentic` | Real/Not tampered | Real/Uncertain → Real/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 4/5 | 0/1 |
| `columbia__canong3_kodakdcs330_sub_04__edited` | Fake/Tampered | Fake/Tampered → Fake/Tampered | Y (['trufor']→['probe', 'trufor']) | N | turns 2/4 | 0/1 |
| `columbia__canong3_canonxt_sub_15__edited` | Fake/Tampered | Real/Not tampered → Real/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 5/4 | 0/1 |
| `eb_gen_081_ostrich__edited` | Fake/Tampered | Fake/Tampered → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | Y | — | 0/1 |
| `eb_gen_016_letter_style_real__original` | Fake/Not tampered | Fake/Tampered → Real/Not tampered | Y (['probe', 'trufor', 'pim']→['probe', 'trufor']) | Y | — | 0/1 |

## A_vs_C2

- 变更摘要: {"expert_order_changed": 12, "expert_count_changed": 12, "local_label_changed": 23, "unedited_new_fp": 3, "bbox_changed": 10, "overall_label_changed": 9, "edited_tampered_lost": 3}
- 专题摘要: {"overall_change_classes": {"abstain_to_error": 2, "abstain_to_correct": 1, "correct_to_abstain": 5, "correct_to_error": 1}, "local_change_classes": {"correct_to_error": 3, "abstain_to_correct": 11, "abstain_to_error": 2, "error_to_abstain": 3, "correct_to_abstain": 3, "error_to_correct": 1}, "measured_not_adopted_b": 9, "sufficient_not_adopted_b": 2, "new_unedited_fp_b": 3, "bbox_shift_or_loss_b": 5, "expert_path_change_with_label_change": 8, "evidence_or_format_or_verdict_issue_cases": 10, "cause_tag_counts": {"backend_fixed_or_prompt_following_offset": 30, "engineering_anomaly_or_issue": 15, "model_judgment": 2}}

| sample | truth | a→b verdict/local | order change | bbox change | evidence/issues | first divergence call/turn |
|---|---|---|---|---|---|---|
| `genimage__Midjourney__303_midjourney_198__q95` | Fake/Not tampered | Fake/Not tampered → Fake/Not tampered | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | turns 5/6 | 0/1 |
| `genimage__SD15__836_sdv5_00039__q95` | Fake/Not tampered | Fake/Not tampered → Fake/Tampered | N (['probe', 'trufor']→['probe', 'trufor']) | Y | turns 5/4 | 0/1 |
| `mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95` | Fake/Not tampered | Fake/Uncertain → Fake/Not tampered | Y (['probe', 'trufor', 'pim']→['probe', 'trufor']) | N | turns 6/5 | 0/1 |
| `mnw__Real__DIV2K_valid_HR__0857__q95` | Real/Not tampered | Uncertain/Not tampered → Fake/Tampered | N (['probe', 'trufor']→['probe', 'trufor']) | Y | turns 6/5 | 0/1 |
| `autosplice__44747__authentic` | Real/Not tampered | Uncertain/Uncertain → Real/Not tampered | Y (['probe', 'trufor']→['probe']) | N | turns 5/3 | 0/1 |
| `autosplice__67476__authentic` | Real/Not tampered | Fake/Uncertain → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 5/6 | 0/1 |
| `autosplice__51724__authentic` | Real/Not tampered | Uncertain/Uncertain → Fake/Tampered | Y (['trufor', 'pim', 'probe']→['trufor']) | Y | ev failed/pass,turns 7/3 | 0/1 |
| `columbia__canong3_kodakdcs330_sub_13__edited` | Fake/Tampered | Fake/Tampered → Fake/Tampered | Y (['probe', 'trufor']→['trufor']) | N | turns 3/2 | 0/1 |
| `eb_gen_045_letter_style_outdoor__edited` | Fake/Tampered | Fake/Not tampered → Fake/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 5/4 | 0/1 |
| `eb_gen_026_bird__original` | Fake/Not tampered | Fake/Uncertain → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | — | 0/1 |
| `eb_gen_026_bird__edited` | Fake/Tampered | Fake/Tampered → Fake/Tampered | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | Y | ev pass/pass_after_correction,turns 5/6 | 0/1 |
| `eb_gen_024_cat__original` | Fake/Not tampered | Fake/Uncertain → Fake/Not tampered | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | turns 4/6 | 0/1 |
| `genimage__ADM__161_adm_85__q95` | Fake/Not tampered | Fake/Uncertain → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 5/4 | 0/1 |
| `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95` | Fake/Not tampered | Uncertain/Tampered → Uncertain/Uncertain | N (['probe', 'trufor', 'pim']→['probe', 'trufor', 'pim']) | Y | turns 7/6 | 0/1 |
| `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95` | Real/Not tampered | Real/Not tampered → Uncertain/Not tampered | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | turns 5/6 | 0/1 |
| `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95` | Fake/Not tampered | Fake/Not tampered → Fake/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 5/4 | 0/1 |
| `mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95` | Fake/Not tampered | Fake/Uncertain → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 4/5 | 0/1 |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | Real/Not tampered | Real/Uncertain → Real/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | ev failed/pass | 0/1 |
| `mnw__Real__DIV2K_valid_HR__0808__q95` | Real/Not tampered | Real/Not tampered → Uncertain/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 5/6 | 0/1 |
| `autosplice__63067__edited` | Fake/Tampered | Fake/Uncertain → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | — | 0/1 |
| `autosplice__55762__edited` | Fake/Tampered | Fake/Uncertain → Fake/Tampered | N (['probe', 'trufor']→['probe', 'trufor']) | Y | turns 4/5 | 0/1 |
| `columbia__canonxt_kodakdcs330_sub_11__authentic` | Real/Not tampered | Real/Not tampered → Uncertain/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 5/6 | 1/2 |
| `columbia__canonxt_kodakdcs330_sub_11__edited` | Fake/Tampered | Fake/Tampered → Fake/Tampered | Y (['probe', 'trufor']→['trufor']) | N | turns 4/2 | 0/1 |
| `columbia__canong3_kodakdcs330_sub_04__authentic` | Real/Not tampered | Real/Uncertain → Real/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 4/5 | 0/1 |
| `columbia__canong3_kodakdcs330_sub_04__edited` | Fake/Tampered | Fake/Tampered → Uncertain/Uncertain | Y (['trufor']→['probe', 'trufor', 'pim']) | Y | turns 2/6 | 0/1 |
| `columbia__canong3_canonxt_sub_15__edited` | Fake/Tampered | Real/Not tampered → Real/Uncertain | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | turns 5/6 | 0/1 |
| `eb_gen_081_ostrich__edited` | Fake/Tampered | Fake/Tampered → Fake/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | Y | turns 5/4 | 0/1 |
| `eb_gen_016_letter_style_real__original` | Fake/Not tampered | Fake/Tampered → Uncertain/Not tampered | Y (['probe', 'trufor', 'pim']→['probe', 'trufor']) | Y | turns 4/6 | 0/1 |
| `eb_gen_016_letter_style_real__edited` | Fake/Tampered | Fake/Tampered → Real/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | Y | — | 0/1 |
| `eb_gen_110_gecko__original` | Fake/Not tampered | Fake/Uncertain → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | — | 0/1 |

## A_vs_D1

- 变更摘要: {"expert_order_changed": 9, "expert_count_changed": 9, "local_label_changed": 21, "unedited_new_fp": 2, "bbox_changed": 7, "overall_label_changed": 6, "edited_tampered_lost": 2}
- 专题摘要: {"overall_change_classes": {"abstain_to_error": 1, "correct_to_abstain": 3, "correct_to_error": 2}, "local_change_classes": {"correct_to_error": 1, "correct_to_abstain": 7, "abstain_to_correct": 7, "error_to_abstain": 2, "abstain_to_error": 3, "error_to_correct": 1}, "measured_not_adopted_b": 8, "sufficient_not_adopted_b": 1, "new_unedited_fp_b": 2, "bbox_shift_or_loss_b": 4, "expert_path_change_with_label_change": 7, "evidence_or_format_or_verdict_issue_cases": 7, "cause_tag_counts": {"backend_fixed_or_prompt_following_offset": 26, "engineering_anomaly_or_issue": 16, "model_judgment": 1}}

| sample | truth | a→b verdict/local | order change | bbox change | evidence/issues | first divergence call/turn |
|---|---|---|---|---|---|---|
| `genimage__Wukong__425_wukong_image188__q95` | Fake/Not tampered | Fake/Uncertain → Fake/Uncertain | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | turns 4/7 | 0/1 |
| `genimage__SD15__836_sdv5_00039__q95` | Fake/Not tampered | Fake/Not tampered → Fake/Tampered | N (['probe', 'trufor']→['probe', 'trufor']) | Y | turns 5/4 | 0/1 |
| `genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95` | Real/Not tampered | Real/Not tampered → Real/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | N | — | 0/1 |
| `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95` | Real/Not tampered | Real/Uncertain → Real/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | — | 0/1 |
| `mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95` | Fake/Not tampered | Fake/Uncertain → Fake/Not tampered | Y (['probe', 'trufor', 'pim']→['probe', 'trufor']) | N | turns 6/5 | 0/1 |
| `mnw__Real__DIV2K_valid_HR__0857__q95` | Real/Not tampered | Uncertain/Not tampered → Uncertain/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | N | — | 0/1 |
| `autosplice__44747__authentic` | Real/Not tampered | Uncertain/Uncertain → Uncertain/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 5/6 | 0/1 |
| `autosplice__44747__edited` | Fake/Tampered | Fake/Tampered → Fake/Tampered | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | turns 4/5 | 0/1 |
| `autosplice__67476__authentic` | Real/Not tampered | Fake/Uncertain → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | — | 0/1 |
| `autosplice__67476__edited` | Fake/Tampered | Fake/Not tampered → Fake/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | N | — | 0/1 |
| `autosplice__51724__authentic` | Real/Not tampered | Uncertain/Uncertain → Fake/Tampered | Y (['trufor', 'pim', 'probe']→['trufor']) | Y | ev failed/pass,turns 7/3 | 0/1 |
| `autosplice__51724__edited` | Fake/Tampered | Fake/Uncertain → Fake/Not tampered | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | turns 4/6 | 0/1 |
| `columbia__canong3_kodakdcs330_sub_13__authentic` | Real/Not tampered | Real/Not tampered → Real/Uncertain | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | turns 5/6 | 0/1 |
| `eb_gen_026_bird__edited` | Fake/Tampered | Fake/Tampered → Fake/Tampered | N (['probe', 'trufor']→['probe', 'trufor']) | Y | — | 0/1 |
| `eb_gen_024_cat__edited` | Fake/Tampered | Fake/Tampered → Fake/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | Y | turns 5/4 | 0/1 |
| `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95` | Real/Not tampered | Real/Not tampered → Real/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | N | — | 0/1 |
| `mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95` | Fake/Not tampered | Fake/Uncertain → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 4/5 | 0/1 |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | Real/Not tampered | Real/Uncertain → Uncertain/Uncertain | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | ev failed/pass,turns 5/6 | 0/1 |
| `autosplice__41587__edited` | Fake/Tampered | Fake/Tampered → Real/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | Y | — | 0/1 |
| `autosplice__63067__edited` | Fake/Tampered | Fake/Uncertain → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | — | 0/1 |
| `autosplice__55762__edited` | Fake/Tampered | Fake/Uncertain → Fake/Tampered | N (['probe', 'trufor']→['probe', 'trufor']) | Y | turns 4/5 | 0/1 |
| `columbia__canonxt_kodakdcs330_sub_11__authentic` | Real/Not tampered | Real/Not tampered → Uncertain/Uncertain | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | turns 5/6 | 0/1 |
| `columbia__canong3_kodakdcs330_sub_04__authentic` | Real/Not tampered | Real/Uncertain → Real/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 4/5 | 0/1 |
| `columbia__canong3_canonxt_sub_15__edited` | Fake/Tampered | Real/Not tampered → Real/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 5/4 | 0/1 |
| `eb_gen_081_ostrich__original` | Fake/Not tampered | Fake/Not tampered → Uncertain/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 5/6 | 0/1 |
| `eb_gen_016_letter_style_real__original` | Fake/Not tampered | Fake/Tampered → Real/Not tampered | Y (['probe', 'trufor', 'pim']→['probe', 'trufor']) | Y | turns 4/5 | 0/1 |

## C1_vs_C2

- 变更摘要: {"expert_order_changed": 13, "expert_count_changed": 13, "local_label_changed": 17, "bbox_changed": 10, "overall_label_changed": 11, "unedited_new_fp": 2, "edited_tampered_lost": 3}
- 专题摘要: {"overall_change_classes": {"abstain_to_error": 2, "abstain_to_correct": 2, "correct_to_abstain": 4, "error_to_correct": 1, "error_to_abstain": 1, "correct_to_error": 1}, "local_change_classes": {"error_to_correct": 3, "abstain_to_correct": 4, "abstain_to_error": 3, "correct_to_abstain": 4, "error_to_abstain": 2, "correct_to_error": 1}, "measured_not_adopted_b": 9, "sufficient_not_adopted_b": 2, "new_unedited_fp_b": 2, "bbox_shift_or_loss_b": 5, "expert_path_change_with_label_change": 10, "evidence_or_format_or_verdict_issue_cases": 6, "cause_tag_counts": {"run_volatility": 25, "engineering_anomaly_or_issue": 13, "model_judgment_or_other": 1, "model_judgment": 2}}

| sample | truth | a→b verdict/local | order change | bbox change | evidence/issues | first divergence call/turn |
|---|---|---|---|---|---|---|
| `genimage__Midjourney__303_midjourney_198__q95` | Fake/Not tampered | Fake/Not tampered → Fake/Not tampered | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | turns 5/6 | 1/2 |
| `genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95` | Real/Not tampered | Real/Not tampered → Real/Not tampered | Y (['probe', 'trufor', 'pim']→['probe', 'trufor']) | N | turns 6/5 | 1/2 |
| `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95` | Fake/Not tampered | Fake/Tampered → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | Y | — | 0/1 |
| `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95` | Fake/Not tampered | Fake/Uncertain → Fake/Not tampered | Y (['probe', 'trufor', 'pim']→['probe', 'trufor']) | N | — | 0/1 |
| `mnw__Real__DIV2K_valid_HR__0857__q95` | Real/Not tampered | Uncertain/Uncertain → Fake/Tampered | Y (['probe', 'trufor', 'pim']→['probe', 'trufor']) | Y | turns 6/5 | 0/1 |
| `autosplice__44747__authentic` | Real/Not tampered | Uncertain/Uncertain → Real/Not tampered | Y (['probe', 'trufor']→['probe']) | N | turns 5/3 | 0/1 |
| `autosplice__67476__edited` | Fake/Tampered | Fake/Uncertain → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | — | 0/1 |
| `autosplice__51724__authentic` | Real/Not tampered | Uncertain/Uncertain → Fake/Tampered | Y (['trufor', 'pim']→['trufor']) | Y | turns 5/3 | 0/1 |
| `autosplice__51724__edited` | Fake/Tampered | Fake/Tampered → Fake/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | Y | — | 0/1 |
| `eb_gen_045_letter_style_outdoor__original` | Fake/Not tampered | Fake/Not tampered → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | Y | — | 1/2 |
| `eb_gen_045_letter_style_outdoor__edited` | Fake/Tampered | Fake/Not tampered → Fake/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | N | ev failed/pass,turns 6/4 | 0/1 |
| `eb_gen_026_bird__edited` | Fake/Tampered | Fake/Not tampered → Fake/Tampered | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | Y | ev pass/pass_after_correction,turns 5/6 | 0/1 |
| `eb_gen_024_cat__original` | Fake/Not tampered | Fake/Tampered → Fake/Not tampered | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | Y | turns 5/6 | 1/2 |
| `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95` | Fake/Not tampered | Uncertain/Not tampered → Uncertain/Uncertain | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | turns 5/6 | 0/1 |
| `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95` | Real/Not tampered | Real/Not tampered → Uncertain/Not tampered | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | turns 5/6 | 0/1 |
| `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95` | Fake/Not tampered | Fake/Not tampered → Fake/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | N | — | 0/1 |
| `mnw__Real__DIV2K_valid_HR__0858__q95` | Real/Not tampered | Uncertain/Not tampered → Real/Not tampered | Y (['probe', 'trufor', 'pim']→['probe', 'trufor']) | N | turns 7/5 | 0/1 |
| `mnw__Real__DIV2K_valid_HR__0808__q95` | Real/Not tampered | Real/Not tampered → Uncertain/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | — | 0/1 |
| `autosplice__41587__edited` | Fake/Tampered | Real/Uncertain → Fake/Tampered | N (['probe', 'trufor']→['probe', 'trufor']) | Y | — | 1/2 |
| `columbia__canonxt_kodakdcs330_sub_11__authentic` | Real/Not tampered | Real/Not tampered → Uncertain/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 5/6 | 0/1 |
| `columbia__canong3_kodakdcs330_sub_04__edited` | Fake/Tampered | Fake/Tampered → Uncertain/Uncertain | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | Y | turns 4/6 | 0/1 |
| `columbia__canong3_canonxt_sub_15__edited` | Fake/Tampered | Real/Uncertain → Real/Uncertain | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | turns 4/6 | 0/1 |
| `eb_gen_081_ostrich__edited` | Fake/Tampered | Fake/Not tampered → Fake/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 5/4 | 0/1 |
| `eb_gen_016_letter_style_real__original` | Fake/Not tampered | Real/Not tampered → Uncertain/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 4/6 | 0/1 |
| `eb_gen_016_letter_style_real__edited` | Fake/Tampered | Fake/Tampered → Real/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | Y | — | 0/1 |
| `eb_gen_110_gecko__original` | Fake/Not tampered | Fake/Uncertain → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | — | 1/2 |

## C1_vs_D1

- 变更摘要: {"expert_order_changed": 15, "expert_count_changed": 15, "local_label_changed": 20, "bbox_changed": 9, "overall_label_changed": 5, "unedited_new_fp": 2, "edited_tampered_lost": 2}
- 专题摘要: {"overall_change_classes": {"abstain_to_error": 1, "abstain_to_correct": 1, "correct_to_abstain": 3}, "local_change_classes": {"correct_to_abstain": 9, "abstain_to_correct": 4, "error_to_correct": 3, "abstain_to_error": 1, "correct_to_error": 2, "error_to_abstain": 1}, "measured_not_adopted_b": 8, "sufficient_not_adopted_b": 1, "new_unedited_fp_b": 2, "bbox_shift_or_loss_b": 4, "expert_path_change_with_label_change": 9, "evidence_or_format_or_verdict_issue_cases": 9, "cause_tag_counts": {"engineering_anomaly_or_issue": 18, "backend_fixed_or_prompt_following_offset": 29, "model_judgment": 1}}

| sample | truth | a→b verdict/local | order change | bbox change | evidence/issues | first divergence call/turn |
|---|---|---|---|---|---|---|
| `genimage__Wukong__425_wukong_image188__q95` | Fake/Not tampered | Fake/Uncertain → Fake/Uncertain | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | turns 4/7 | 0/1 |
| `genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95` | Real/Not tampered | Real/Not tampered → Real/Uncertain | Y (['probe', 'trufor', 'pim']→['probe', 'trufor']) | N | turns 6/4 | 0/1 |
| `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95` | Real/Not tampered | Real/Uncertain → Real/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 4/5 | 0/1 |
| `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95` | Fake/Not tampered | Fake/Tampered → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | Y | — | 0/1 |
| `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95` | Fake/Not tampered | Fake/Uncertain → Fake/Not tampered | Y (['probe', 'trufor', 'pim']→['probe', 'trufor']) | N | turns 6/5 | 1/2 |
| `mnw__Real__DIV2K_valid_HR__0857__q95` | Real/Not tampered | Uncertain/Uncertain → Uncertain/Uncertain | Y (['probe', 'trufor', 'pim']→['probe', 'trufor']) | N | — | 0/1 |
| `autosplice__44747__authentic` | Real/Not tampered | Uncertain/Uncertain → Uncertain/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 5/6 | 0/1 |
| `autosplice__44747__edited` | Fake/Tampered | Fake/Tampered → Fake/Tampered | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | — | 0/1 |
| `autosplice__51724__authentic` | Real/Not tampered | Uncertain/Uncertain → Fake/Tampered | Y (['trufor', 'pim']→['trufor']) | Y | turns 5/3 | 0/1 |
| `autosplice__51724__edited` | Fake/Tampered | Fake/Tampered → Fake/Not tampered | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | Y | turns 5/6 | 0/1 |
| `columbia__canong3_kodakdcs330_sub_13__authentic` | Real/Not tampered | Real/Not tampered → Real/Uncertain | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | — | 0/1 |
| `columbia__canong3_kodakdcs330_sub_13__edited` | Fake/Tampered | Fake/Tampered → Fake/Tampered | Y (['trufor']→['probe', 'trufor']) | N | turns 2/4 | 0/1 |
| `eb_gen_045_letter_style_outdoor__original` | Fake/Not tampered | Fake/Not tampered → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | Y | turns 5/4 | 0/1 |
| `eb_gen_026_bird__original` | Fake/Not tampered | Fake/Not tampered → Fake/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | N | ev pass/failed | 0/1 |
| `eb_gen_026_bird__edited` | Fake/Tampered | Fake/Not tampered → Fake/Tampered | N (['probe', 'trufor']→['probe', 'trufor']) | Y | — | 0/1 |
| `eb_gen_024_cat__original` | Fake/Not tampered | Fake/Tampered → Fake/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | Y | turns 5/4 | 0/1 |
| `eb_gen_024_cat__edited` | Fake/Tampered | Fake/Tampered → Fake/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | Y | turns 5/4 | 0/1 |
| `genimage__ADM__161_adm_85__q95` | Fake/Not tampered | Fake/Not tampered → Fake/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 4/5 | 0/1 |
| `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95` | Fake/Not tampered | Uncertain/Not tampered → Uncertain/Tampered | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | Y | turns 5/7 | 0/1 |
| `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95` | Real/Not tampered | Real/Not tampered → Real/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | N | — | 1/2 |
| `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95` | Fake/Not tampered | Fake/Uncertain → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 4/5 | 0/1 |
| `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95` | Fake/Not tampered | Fake/Not tampered → Fake/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 5/4 | 0/1 |
| `mnw__Real__DIV2K_valid_HR__0858__q95` | Real/Not tampered | Uncertain/Not tampered → Real/Not tampered | Y (['probe', 'trufor', 'pim']→['probe', 'trufor']) | N | turns 7/5 | 0/1 |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | Real/Not tampered | Real/Not tampered → Uncertain/Uncertain | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | turns 5/6 | 0/1 |
| `columbia__canonxt_kodakdcs330_sub_11__authentic` | Real/Not tampered | Real/Not tampered → Uncertain/Uncertain | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | turns 5/6 | 0/1 |
| `columbia__canonxt_kodakdcs330_sub_11__edited` | Fake/Tampered | Fake/Tampered → Fake/Tampered | Y (['trufor']→['probe', 'trufor']) | N | turns 2/4 | 0/1 |
| `columbia__canong3_kodakdcs330_sub_04__edited` | Fake/Tampered | Fake/Tampered → Fake/Tampered | Y (['probe', 'trufor']→['trufor']) | N | turns 4/2 | 0/1 |
| `eb_gen_081_ostrich__original` | Fake/Not tampered | Fake/Not tampered → Uncertain/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 5/6 | 0/1 |
| `eb_gen_081_ostrich__edited` | Fake/Tampered | Fake/Not tampered → Fake/Tampered | N (['probe', 'trufor']→['probe', 'trufor']) | Y | — | 0/1 |

## C2_vs_D1

- 变更摘要: {"expert_order_changed": 15, "expert_count_changed": 15, "local_label_changed": 21, "overall_label_changed": 10, "bbox_changed": 8, "edited_tampered_lost": 2, "unedited_new_fp": 1}
- 专题摘要: {"overall_change_classes": {"error_to_abstain": 1, "correct_to_abstain": 3, "abstain_to_correct": 3, "correct_to_error": 1, "abstain_to_error": 1, "error_to_correct": 1}, "local_change_classes": {"correct_to_abstain": 11, "abstain_to_correct": 4, "error_to_abstain": 2, "abstain_to_error": 3, "error_to_correct": 1}, "measured_not_adopted_b": 8, "sufficient_not_adopted_b": 1, "new_unedited_fp_b": 1, "bbox_shift_or_loss_b": 6, "expert_path_change_with_label_change": 8, "evidence_or_format_or_verdict_issue_cases": 13, "cause_tag_counts": {"backend_fixed_or_prompt_following_offset": 32, "engineering_anomaly_or_issue": 16, "model_judgment": 1}}

| sample | truth | a→b verdict/local | order change | bbox change | evidence/issues | first divergence call/turn |
|---|---|---|---|---|---|---|
| `genimage__Midjourney__303_midjourney_198__q95` | Fake/Not tampered | Fake/Not tampered → Fake/Not tampered | Y (['probe', 'trufor', 'pim']→['probe', 'trufor']) | N | turns 6/5 | 0/1 |
| `genimage__Wukong__425_wukong_image188__q95` | Fake/Not tampered | Fake/Uncertain → Fake/Uncertain | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | turns 4/7 | 0/1 |
| `genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95` | Real/Not tampered | Real/Not tampered → Real/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 5/4 | 0/1 |
| `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95` | Real/Not tampered | Real/Uncertain → Real/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | — | 0/1 |
| `mnw__Real__DIV2K_valid_HR__0857__q95` | Real/Not tampered | Fake/Tampered → Uncertain/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | Y | turns 5/6 | 0/1 |
| `autosplice__44747__authentic` | Real/Not tampered | Real/Not tampered → Uncertain/Not tampered | Y (['probe']→['probe', 'trufor']) | N | turns 3/6 | 0/1 |
| `autosplice__44747__edited` | Fake/Tampered | Fake/Tampered → Fake/Tampered | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | turns 3/5 | 0/1 |
| `autosplice__67476__edited` | Fake/Tampered | Fake/Not tampered → Fake/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | N | — | 0/1 |
| `autosplice__51724__edited` | Fake/Tampered | Fake/Uncertain → Fake/Not tampered | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | turns 5/6 | 0/1 |
| `columbia__canong3_kodakdcs330_sub_13__authentic` | Real/Not tampered | Real/Not tampered → Real/Uncertain | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | turns 5/6 | 0/1 |
| `columbia__canong3_kodakdcs330_sub_13__edited` | Fake/Tampered | Fake/Tampered → Fake/Tampered | Y (['trufor']→['probe', 'trufor']) | N | turns 2/4 | 0/1 |
| `eb_gen_045_letter_style_outdoor__edited` | Fake/Tampered | Fake/Uncertain → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 4/5 | 0/1 |
| `eb_gen_026_bird__original` | Fake/Not tampered | Fake/Not tampered → Fake/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | N | ev pass/failed | 0/1 |
| `eb_gen_026_bird__edited` | Fake/Tampered | Fake/Tampered → Fake/Tampered | Y (['probe', 'trufor', 'pim']→['probe', 'trufor']) | Y | ev pass_after_correction/pass,turns 6/5 | 0/1 |
| `eb_gen_024_cat__original` | Fake/Not tampered | Fake/Not tampered → Fake/Uncertain | Y (['probe', 'trufor', 'pim']→['probe', 'trufor']) | N | turns 6/4 | 0/1 |
| `eb_gen_024_cat__edited` | Fake/Tampered | Fake/Tampered → Fake/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | Y | turns 5/4 | 0/1 |
| `genimage__ADM__161_adm_85__q95` | Fake/Not tampered | Fake/Not tampered → Fake/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 4/5 | 0/1 |
| `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95` | Fake/Not tampered | Uncertain/Uncertain → Uncertain/Tampered | N (['probe', 'trufor', 'pim']→['probe', 'trufor', 'pim']) | Y | turns 6/7 | 0/1 |
| `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95` | Real/Not tampered | Uncertain/Not tampered → Real/Uncertain | Y (['probe', 'trufor', 'pim']→['probe', 'trufor']) | N | turns 6/5 | 0/1 |
| `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95` | Fake/Not tampered | Fake/Uncertain → Fake/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 4/5 | 0/1 |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | Real/Not tampered | Real/Not tampered → Uncertain/Uncertain | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | turns 5/6 | 0/1 |
| `mnw__Real__DIV2K_valid_HR__0808__q95` | Real/Not tampered | Uncertain/Not tampered → Real/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 6/5 | 0/1 |
| `autosplice__41587__edited` | Fake/Tampered | Fake/Tampered → Real/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | Y | — | 0/1 |
| `columbia__canonxt_kodakdcs330_sub_11__authentic` | Real/Not tampered | Uncertain/Not tampered → Uncertain/Uncertain | Y (['probe', 'trufor']→['probe', 'trufor', 'pim']) | N | — | 0/1 |
| `columbia__canonxt_kodakdcs330_sub_11__edited` | Fake/Tampered | Fake/Tampered → Fake/Tampered | Y (['trufor']→['probe', 'trufor']) | N | turns 2/4 | 0/1 |
| `columbia__canong3_kodakdcs330_sub_04__edited` | Fake/Tampered | Uncertain/Uncertain → Fake/Tampered | Y (['probe', 'trufor', 'pim']→['trufor']) | Y | turns 6/2 | 0/1 |
| `columbia__canong3_canonxt_sub_15__edited` | Fake/Tampered | Real/Uncertain → Real/Uncertain | Y (['probe', 'trufor', 'pim']→['probe', 'trufor']) | N | turns 6/4 | 0/1 |
| `eb_gen_081_ostrich__original` | Fake/Not tampered | Fake/Not tampered → Uncertain/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 5/6 | 0/1 |
| `eb_gen_081_ostrich__edited` | Fake/Tampered | Fake/Uncertain → Fake/Tampered | N (['probe', 'trufor']→['probe', 'trufor']) | Y | turns 4/5 | 0/1 |
| `eb_gen_016_letter_style_real__original` | Fake/Not tampered | Uncertain/Not tampered → Real/Not tampered | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 6/5 | 0/1 |
| `eb_gen_016_letter_style_real__edited` | Fake/Tampered | Real/Not tampered → Fake/Tampered | N (['probe', 'trufor']→['probe', 'trufor']) | Y | turns 5/4 | 0/1 |
| `eb_gen_110_gecko__original` | Fake/Not tampered | Fake/Not tampered → Fake/Uncertain | N (['probe', 'trufor']→['probe', 'trufor']) | N | turns 4/5 | 0/1 |

