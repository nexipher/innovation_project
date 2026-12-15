# §14.136 候选采纳与降级审计

独立只读审计字段（C/B trace）；A 由 §14.135 离线同规则重建。自然结构解释不作关键词真值判断，原文保留。

## 三组候选汇总

| 指标 | A §14.130 | B §14.135 | C §14.136 |
|---|---:|---:|---:|
| candidate_count | 147 | 52 | 164 |
| samples_with_any_candidate | 58 | 17 | 58 |
| strong_candidate_count | 17 | 5 | 18 |
| samples_with_strong_candidate | 16 | 5 | 17 |
| strong_candidates_adopted_as_tampered | 9 | 3 | 11 |
| samples_with_strong_candidate_adopted_as_tampered | 8 | 3 | 10 |
| strong_candidate_adoption_rate_candidate_level | 0.5294 | 0.6 | 0.6111 |
| strong_candidate_adoption_rate_sample_level | 0.5 | 0.6 | 0.5882 |
| strong_candidates_not_adopted | 8 | 2 | 7 |
| no_strong_candidate_but_final_tampered_samples | ['autosplice__67476__edited', 'columbia__canong3_kodakdcs330_sub_04__authentic', 'eb_gen_016_letter_style_real__edited', 'eb_gen_024_cat__edited', 'genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95'] | [] | ['autosplice__67476__edited', 'columbia__canong3_kodakdcs330_sub_04__authentic', 'eb_gen_016_letter_style_real__edited', 'eb_gen_024_cat__edited', 'genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95', 'mnw__Real__DIV2K_valid_HR__0879__q95'] |
| tampered_downgraded_after_review | 0 | 2 | 1 |
| tampered_downgraded_after_review_without_new_evidence | 0 | 2 | 1 |
| tampered_downgraded_after_review_without_new_evidence_to_uncertain | 0 | 2 | 1 |
| tampered_downgraded_after_review_without_new_evidence_to_not_tampered | 0 | 0 | 0 |
| tampered_downgraded_after_final_validation | 0 | 0 | 0 |
| review_rounds_total | 0 | 91 | 102 |
| review_rounds_allowing_retest | 0 | 88 | 96 |
| review_rounds_rewrite_only | 0 | 3 | 6 |
| review_rounds_with_model_retest | 0 | 14 | 67 |
| review_rounds_with_model_rewrite | 0 | 77 | 35 |
| candidate_strength_reviews | 0 | 1 | 9 |
| unfinished_local_investigation_direct_close_samples | [] | [] | [] |

## C 强候选未采纳样本

autosplice__41587__edited, autosplice__44747__edited, eb_gen_016_letter_style_real__original, eb_gen_024_cat__original, eb_gen_081_ostrich__original, genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95, genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95

## C 强候选采纳样本

columbia__canong3_kodakdcs330_sub_04__edited, columbia__canong3_kodakdcs330_sub_13__edited, columbia__canong3_kodakdcs330_sub_18__edited, columbia__canonxt_kodakdcs330_sub_11__edited, columbia__canonxt_kodakdcs330_sub_19__edited, eb_gen_026_bird__edited, eb_gen_026_bird__original, eb_gen_081_ostrich__edited, genimage__SD15__836_sdv5_00039__q95, mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95

## C 无强候选仍判 Tampered

autosplice__67476__edited, columbia__canong3_kodakdcs330_sub_04__authentic, eb_gen_016_letter_style_real__edited, eb_gen_024_cat__edited, genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95, mnw__Real__DIV2K_valid_HR__0879__q95

## C 未完成局部调查直接结案（审计标记）

（无）

## C 强候选明细

- genimage__SD15__836_sdv5_00039__q95 cid=c1 bbox=[219, 486, 301, 713] truth=Not tampered tf=0.77566/0.649906 pim=None two=False outcome=strong_adopted_tampered final=Fake/Tampered
- genimage__SD15__836_sdv5_00039__q95 cid=c2 bbox=[213, 717, 250, 787] truth=Not tampered tf=0.756606/0.798982 pim=None two=False outcome=strong_adopted_tampered final=Fake/Tampered
- genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95 cid=c1 bbox=[964, 0, 1000, 1000] truth=Not tampered tf=0.773224/0.85785 pim=None two=False outcome=strong_not_adopted_other_reference final=Real/Not tampered
- genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95 cid=c1 bbox=[927, 0, 1000, 1000] truth=Not tampered tf=0.780197/0.857367 pim=None two=False outcome=strong_not_adopted_specific_rule_hit final=Real/Not tampered
- mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95 cid=c4 bbox=[767, 74, 1000, 318] truth=Not tampered tf=None/None pim=0.924755 two=False outcome=strong_adopted_tampered final=Fake/Tampered
- autosplice__44747__edited cid=c1 bbox=[641, 370, 887, 544] truth=Tampered tf=0.903044/0.81424 pim=None two=False outcome=strong_not_adopted_exclusion_basis_only final=Fake/Not tampered
- autosplice__41587__edited cid=c1 bbox=[742, 0, 1000, 193] truth=Tampered tf=0.876776/0.776509 pim=None two=False outcome=strong_not_adopted_specific_rule_hit final=Real/Not tampered
- columbia__canonxt_kodakdcs330_sub_19__edited cid=c1 bbox=[454, 708, 766, 1000] truth=Tampered tf=0.987994/0.980737 pim=None two=False outcome=strong_adopted_tampered final=Fake/Tampered
- columbia__canonxt_kodakdcs330_sub_11__edited cid=c1 bbox=[264, 692, 630, 973] truth=Tampered tf=0.99327/0.9882 pim=None two=False outcome=strong_adopted_tampered final=Fake/Tampered
- columbia__canong3_kodakdcs330_sub_18__edited cid=c1 bbox=[637, 120, 1000, 1000] truth=Tampered tf=0.986014/0.953603 pim=None two=False outcome=strong_adopted_tampered final=Fake/Tampered
- columbia__canong3_kodakdcs330_sub_04__edited cid=c1 bbox=[0, 0, 620, 535] truth=Tampered tf=0.989166/0.92267 pim=None two=False outcome=strong_adopted_tampered final=Fake/Tampered
- columbia__canong3_kodakdcs330_sub_13__edited cid=c1 bbox=[0, 321, 873, 996] truth=Tampered tf=0.94556/0.924269 pim=None two=False outcome=strong_adopted_tampered final=Fake/Tampered
- eb_gen_081_ostrich__original cid=c1 bbox=[915, 866, 991, 987] truth=Not tampered tf=0.872979/0.8046 pim=None two=False outcome=strong_not_adopted_specific_rule_hit final=Fake/Not tampered
- eb_gen_081_ostrich__edited cid=c2 bbox=[914, 864, 993, 988] truth=Tampered tf=0.871076/0.767604 pim=0.890939 two=True outcome=strong_adopted_tampered final=Fake/Tampered
- eb_gen_026_bird__original cid=c2 bbox=[945, 854, 1000, 991] truth=Not tampered tf=0.888823/0.656176 pim=0.817549 two=True outcome=strong_adopted_tampered final=Fake/Tampered
- eb_gen_026_bird__edited cid=c2 bbox=[944, 854, 1000, 991] truth=Tampered tf=0.814541/0.63522 pim=None two=False outcome=strong_adopted_tampered final=Fake/Tampered
- eb_gen_016_letter_style_real__original cid=c1 bbox=[946, 854, 1000, 991] truth=Not tampered tf=0.895503/0.654502 pim=0.660844 two=True outcome=strong_not_adopted_specific_rule_hit final=Uncertain/Not tampered
- eb_gen_024_cat__original cid=c2 bbox=[946, 856, 996, 990] truth=Not tampered tf=0.761987/0.921513 pim=None two=False outcome=strong_not_adopted_other_reference final=Fake/Not tampered

## C 按样本降级/复核事件

详细 JSON 见 `candidate_adoption_audit.json`、CSV 见 `C_candidate_adoption_candidates.csv`。
