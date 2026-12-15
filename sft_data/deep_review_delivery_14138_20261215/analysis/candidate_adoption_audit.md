# §14.138 候选采纳与降级审计

独立只读审计字段（C/B trace）；A 由 §14.135 离线同规则重建。自然结构解释不作关键词真值判断，原文保留。

## 三组候选汇总

| 指标 | A §14.130 | B §14.136 | C §14.138 |
|---|---:|---:|---:|
| candidate_count | 147 | 164 | 154 |
| samples_with_any_candidate | 58 | 58 | 57 |
| strong_candidate_count | 17 | 18 | 17 |
| samples_with_strong_candidate | 16 | 17 | 16 |
| strong_candidates_adopted_as_tampered | 9 | 11 | 7 |
| samples_with_strong_candidate_adopted_as_tampered | 8 | 10 | 7 |
| strong_candidate_adoption_rate_candidate_level | 0.5294 | 0.6111 | 0.4118 |
| strong_candidate_adoption_rate_sample_level | 0.5 | 0.5882 | 0.4375 |
| strong_candidates_not_adopted | 8 | 7 | 10 |
| no_strong_candidate_but_final_tampered_samples | ['autosplice__67476__edited', 'columbia__canong3_kodakdcs330_sub_04__authentic', 'eb_gen_016_letter_style_real__edited', 'eb_gen_024_cat__edited', 'genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95'] | ['autosplice__67476__edited', 'columbia__canong3_kodakdcs330_sub_04__authentic', 'eb_gen_016_letter_style_real__edited', 'eb_gen_024_cat__edited', 'genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95', 'mnw__Real__DIV2K_valid_HR__0879__q95'] | ['eb_gen_016_letter_style_real__edited', 'eb_gen_024_cat__edited', 'mnw__Real__DIV2K_valid_HR__0857__q95'] |
| tampered_downgraded_after_review | 0 | 1 | 0 |
| tampered_downgraded_after_review_without_new_evidence | 0 | 1 | 0 |
| tampered_downgraded_after_review_without_new_evidence_to_uncertain | 0 | 1 | 0 |
| tampered_downgraded_after_review_without_new_evidence_to_not_tampered | 0 | 0 | 0 |
| tampered_downgraded_after_final_validation | 0 | 0 | 0 |
| review_rounds_total | 0 | 102 | 103 |
| review_rounds_allowing_retest | 0 | 96 | 93 |
| review_rounds_rewrite_only | 0 | 6 | 10 |
| review_rounds_with_model_retest | 0 | 67 | 55 |
| review_rounds_with_model_rewrite | 0 | 35 | 48 |
| candidate_strength_reviews | 0 | 9 | 4 |
| unfinished_local_investigation_direct_close_samples | [] | [] | [] |

## C 强候选未采纳样本

autosplice__41587__edited, autosplice__44747__edited, eb_gen_024_cat__original, eb_gen_026_bird__original, eb_gen_081_ostrich__edited, eb_gen_081_ostrich__original, genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95, genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95, genimage__SD15__836_sdv5_00039__q95

## C 强候选采纳样本

columbia__canong3_kodakdcs330_sub_04__edited, columbia__canong3_kodakdcs330_sub_13__edited, columbia__canong3_kodakdcs330_sub_18__edited, columbia__canonxt_kodakdcs330_sub_11__edited, columbia__canonxt_kodakdcs330_sub_19__edited, eb_gen_016_letter_style_real__original, eb_gen_026_bird__edited

## C 无强候选仍判 Tampered

eb_gen_016_letter_style_real__edited, eb_gen_024_cat__edited, mnw__Real__DIV2K_valid_HR__0857__q95

## C 未完成局部调查直接结案（审计标记）

（无）

## C 强候选明细

- genimage__SD15__836_sdv5_00039__q95 cid=c1 bbox=[219, 486, 301, 713] truth=Not tampered tf=0.77566/0.649906 pim=None two=False outcome=strong_not_adopted_exclusion_basis_only final=Fake/Not tampered
- genimage__SD15__836_sdv5_00039__q95 cid=c2 bbox=[213, 717, 250, 787] truth=Not tampered tf=0.756606/0.798982 pim=None two=False outcome=strong_not_adopted_exclusion_basis_only final=Fake/Not tampered
- genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95 cid=c1 bbox=[964, 0, 1000, 1000] truth=Not tampered tf=0.773224/0.85785 pim=None two=False outcome=strong_not_adopted_exclusion_basis_only final=Real/Not tampered
- genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95 cid=c1 bbox=[927, 0, 1000, 1000] truth=Not tampered tf=0.780197/0.857367 pim=None two=False outcome=strong_not_adopted_other_reference final=Real/Not tampered
- autosplice__44747__edited cid=c1 bbox=[641, 370, 887, 547] truth=Tampered tf=0.903044/0.81424 pim=0.918163 two=True outcome=strong_not_adopted_not_discussed final=Fake/Uncertain
- autosplice__41587__edited cid=c1 bbox=[742, 0, 1000, 193] truth=Tampered tf=0.876776/0.776509 pim=None two=False outcome=strong_not_adopted_specific_rule_hit final=Real/Not tampered
- columbia__canonxt_kodakdcs330_sub_19__edited cid=c1 bbox=[454, 708, 766, 1000] truth=Tampered tf=0.987994/0.980737 pim=None two=False outcome=strong_adopted_tampered final=Fake/Tampered
- columbia__canonxt_kodakdcs330_sub_11__edited cid=c1 bbox=[264, 692, 630, 973] truth=Tampered tf=0.99327/0.9882 pim=None two=False outcome=strong_adopted_tampered final=Fake/Tampered
- columbia__canong3_kodakdcs330_sub_18__edited cid=c1 bbox=[637, 120, 1000, 1000] truth=Tampered tf=0.986014/0.953603 pim=None two=False outcome=strong_adopted_tampered final=Fake/Tampered
- columbia__canong3_kodakdcs330_sub_04__edited cid=c1 bbox=[0, 0, 620, 535] truth=Tampered tf=0.989166/0.92267 pim=None two=False outcome=strong_adopted_tampered final=Fake/Tampered
- columbia__canong3_kodakdcs330_sub_13__edited cid=c1 bbox=[0, 321, 875, 1000] truth=Tampered tf=0.94556/0.924269 pim=0.926516 two=True outcome=strong_adopted_tampered final=Fake/Tampered
- eb_gen_081_ostrich__original cid=c1 bbox=[915, 866, 991, 987] truth=Not tampered tf=0.872979/0.8046 pim=None two=False outcome=strong_not_adopted_specific_rule_hit final=Uncertain/Not tampered
- eb_gen_081_ostrich__edited cid=c2 bbox=[915, 864, 993, 988] truth=Tampered tf=0.871076/0.767604 pim=None two=False outcome=strong_not_adopted_specific_rule_hit final=Fake/Not tampered
- eb_gen_026_bird__original cid=c2 bbox=[945, 854, 1000, 991] truth=Not tampered tf=0.888823/0.656176 pim=0.817549 two=True outcome=strong_not_adopted_specific_rule_hit final=Fake/Not tampered
- eb_gen_026_bird__edited cid=c2 bbox=[944, 854, 1000, 991] truth=Tampered tf=0.814541/0.63522 pim=None two=False outcome=strong_adopted_tampered final=Fake/Tampered
- eb_gen_016_letter_style_real__original cid=c1 bbox=[946, 854, 1000, 991] truth=Not tampered tf=0.895503/0.654502 pim=0.660844 two=True outcome=strong_adopted_tampered final=Fake/Tampered
- eb_gen_024_cat__original cid=c2 bbox=[946, 856, 996, 990] truth=Not tampered tf=0.761987/0.921513 pim=0.686902 two=True outcome=strong_not_adopted_specific_rule_hit final=Fake/Not tampered

## C 按样本降级/复核事件

详细 JSON 见 `candidate_adoption_audit.json`、CSV 见 `C_candidate_adoption_candidates.csv`。
