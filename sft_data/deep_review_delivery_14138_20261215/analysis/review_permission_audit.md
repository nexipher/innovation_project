# §14.138 复核动作权限审计

C=§14.138；B=§14.136 对照（B 审计字段）；A 无权限审计，使用 main trace 复核消息/下一轮 protocol 扫描。

## 汇总

### A_14_130
- review_rounds_total: 102
- next_action_counts: {'call': 59, 'verdict/other': 43}
- old_style_conflict_rounds: 5
- old_style_conflict_samples: ['columbia__canong3_canonxt_sub_15__authentic', 'eb_gen_016_letter_style_real__original', 'eb_gen_024_cat__original', 'eb_gen_045_letter_style_outdoor__edited', 'mnw__Real__DIV2K_valid_HR__0808__q95']

### B_14_136
- review_rounds_total: 102
- review_rounds_allowing_retest: 96
- review_rounds_rewrite_only: 6
- review_rounds_with_model_retest: 67
- review_rounds_with_model_rewrite: 35
- review_rounds_with_refused_call: 0
- review_types_by_round: {'closing_consistency': 17, 'coverage_review': 57, 'candidate_exclusion': 30, 'closing_gap': 8, 'local_closing': 17}
- review_rounds_by_kind_combination: {'closing_consistency+coverage_review': 15, 'candidate_exclusion': 25, 'coverage_review': 36, 'closing_gap+coverage_review': 5, 'closing_gap': 2, 'local_closing': 12, 'closing_consistency': 1, 'coverage_review+candidate_exclusion': 1, 'local_closing+candidate_exclusion': 3, 'closing_consistency+local_closing': 1, 'local_closing+closing_gap+candidate_exclusion': 1}
- wording_135_footer_rounds: 0
- wording_135_choose_rounds: 0
- wording_main_coverage_rounds: 55
- wording_main_candidate_rounds: 29
- wording_main_closing_gap_rounds: 8
- wording_main_local_closing_rounds: 4
- protocol_permission_mismatches: []
- retest_samples: ['autosplice__41587__authentic', 'autosplice__41587__edited', 'autosplice__44747__authentic', 'autosplice__44747__edited', 'autosplice__51724__authentic', 'autosplice__51724__edited', 'autosplice__55762__authentic', 'autosplice__55762__edited', 'autosplice__63067__authentic', 'autosplice__63067__edited', 'autosplice__67476__authentic', 'autosplice__67476__edited', 'columbia__canong3_canonxt_sub_15__authentic', 'columbia__canong3_canonxt_sub_15__edited', 'columbia__canong3_kodakdcs330_sub_04__authentic', 'columbia__canong3_kodakdcs330_sub_13__authentic', 'columbia__canong3_kodakdcs330_sub_13__edited', 'columbia__canong3_kodakdcs330_sub_18__authentic', 'columbia__canonxt_kodakdcs330_sub_11__authentic', 'columbia__canonxt_kodakdcs330_sub_11__edited', 'columbia__canonxt_kodakdcs330_sub_19__authentic', 'eb_gen_016_letter_style_real__edited', 'eb_gen_016_letter_style_real__original', 'eb_gen_024_cat__edited', 'eb_gen_024_cat__original', 'eb_gen_026_bird__edited', 'eb_gen_026_bird__original', 'eb_gen_045_letter_style_outdoor__edited', 'eb_gen_045_letter_style_outdoor__original', 'eb_gen_081_ostrich__edited', 'eb_gen_081_ostrich__original', 'eb_gen_110_gecko__edited', 'eb_gen_110_gecko__original', 'genimage__ADM__161_adm_85__q95', 'genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95', 'genimage__Midjourney__303_midjourney_198__q95', 'genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95', 'genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95', 'genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95', 'genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95', 'genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95', 'genimage__SD14__977_sdv4_00143__q95', 'genimage__SD15__836_sdv5_00039__q95', 'genimage__Wukong__425_wukong_image188__q95', 'mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95', 'mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95', 'mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95', 'mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95', 'mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95', 'mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95', 'mnw__Real__DIV2K_valid_HR__0808__q95', 'mnw__Real__DIV2K_valid_HR__0814__q95', 'mnw__Real__DIV2K_valid_HR__0824__q95', 'mnw__Real__DIV2K_valid_HR__0857__q95', 'mnw__Real__DIV2K_valid_HR__0858__q95', 'mnw__Real__DIV2K_valid_HR__0879__q95']
- old_style_conflict_rounds: 0
- old_style_conflict_samples: []

### C_14_138
- review_rounds_total: 103
- review_rounds_allowing_retest: 93
- review_rounds_rewrite_only: 10
- review_rounds_with_model_retest: 55
- review_rounds_with_model_rewrite: 48
- review_rounds_with_refused_call: 0
- review_types_by_round: {'closing_consistency': 15, 'coverage_review': 58, 'candidate_exclusion': 39, 'local_closing': 8, 'closing_gap': 8}
- review_rounds_by_kind_combination: {'closing_consistency+coverage_review': 15, 'candidate_exclusion': 36, 'coverage_review': 35, 'local_closing': 6, 'closing_gap+coverage_review': 7, 'local_closing+candidate_exclusion': 2, 'closing_gap': 1, 'coverage_review+candidate_exclusion': 1}
- wording_135_footer_rounds: 0
- wording_135_choose_rounds: 0
- wording_main_coverage_rounds: 54
- wording_main_candidate_rounds: 35
- wording_main_closing_gap_rounds: 8
- wording_main_local_closing_rounds: 4
- protocol_permission_mismatches: []
- retest_samples: ['autosplice__41587__authentic', 'autosplice__41587__edited', 'autosplice__44747__authentic', 'autosplice__44747__edited', 'autosplice__51724__authentic', 'autosplice__51724__edited', 'autosplice__55762__authentic', 'autosplice__55762__edited', 'autosplice__63067__authentic', 'autosplice__63067__edited', 'autosplice__67476__authentic', 'autosplice__67476__edited', 'columbia__canong3_canonxt_sub_15__authentic', 'columbia__canong3_canonxt_sub_15__edited', 'columbia__canong3_kodakdcs330_sub_04__authentic', 'columbia__canong3_kodakdcs330_sub_04__edited', 'columbia__canong3_kodakdcs330_sub_13__authentic', 'columbia__canong3_kodakdcs330_sub_18__authentic', 'columbia__canonxt_kodakdcs330_sub_11__authentic', 'columbia__canonxt_kodakdcs330_sub_19__authentic', 'eb_gen_016_letter_style_real__edited', 'eb_gen_024_cat__edited', 'eb_gen_024_cat__original', 'eb_gen_026_bird__edited', 'eb_gen_026_bird__original', 'eb_gen_045_letter_style_outdoor__edited', 'eb_gen_045_letter_style_outdoor__original', 'eb_gen_081_ostrich__edited', 'eb_gen_081_ostrich__original', 'eb_gen_110_gecko__edited', 'eb_gen_110_gecko__original', 'genimage__ADM__161_adm_85__q95', 'genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95', 'genimage__Midjourney__303_midjourney_198__q95', 'genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95', 'genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95', 'genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95', 'genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95', 'genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95', 'genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95', 'genimage__SD14__977_sdv4_00143__q95', 'genimage__SD15__836_sdv5_00039__q95', 'genimage__Wukong__425_wukong_image188__q95', 'mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95', 'mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95', 'mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95', 'mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95', 'mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95', 'mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95', 'mnw__Real__DIV2K_valid_HR__0808__q95', 'mnw__Real__DIV2K_valid_HR__0814__q95', 'mnw__Real__DIV2K_valid_HR__0824__q95', 'mnw__Real__DIV2K_valid_HR__0857__q95', 'mnw__Real__DIV2K_valid_HR__0858__q95', 'mnw__Real__DIV2K_valid_HR__0879__q95']
- old_style_conflict_rounds: 0
- old_style_conflict_samples: []

## C 实际补测轮

| sample_id | round | types | allowed_tools | called_tools | after | judgment | new_evidence | new_tools |
|---|---:|---|---|---|---|---|---|---|
| genimage__Midjourney__303_midjourney_198__q95 | 0 | closing_consistency+coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| genimage__ADM__161_adm_85__q95 | 0 | coverage_review | trufor,pim | trufor | None/None | maintained | True | trufor |
| genimage__Wukong__425_wukong_image188__q95 | 0 | closing_consistency+coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| genimage__SD14__977_sdv4_00143__q95 | 0 | closing_consistency+coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| genimage__SD15__836_sdv5_00039__q95 | 0 | closing_consistency+coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95 | 0 | coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95 | 0 | coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95 | 0 | closing_gap+coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95 | 0 | closing_consistency+coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95 | 0 | closing_gap+coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95 | 0 | coverage_review | trufor,pim | trufor | None/None | maintained | True | trufor |
| genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95 | 0 | closing_gap+coverage_review | trufor,pim | trufor | None/None | maintained | True | trufor |
| mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95 | 0 | coverage_review | trufor,pim | trufor | None/None | maintained | True | trufor |
| mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95 | 0 | closing_consistency+coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95 | 0 | coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95 | 0 | coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95 | 0 | coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95 | 0 | coverage_review | trufor,pim | trufor | None/None | maintained | True | trufor |
| mnw__Real__DIV2K_valid_HR__0879__q95 | 0 | coverage_review | trufor,pim | trufor | None/None | maintained | True | trufor |
| mnw__Real__DIV2K_valid_HR__0858__q95 | 0 | coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| mnw__Real__DIV2K_valid_HR__0814__q95 | 0 | coverage_review | trufor,pim | trufor | None/None | maintained | True | pim,trufor |
| mnw__Real__DIV2K_valid_HR__0824__q95 | 0 | coverage_review | trufor,pim | trufor | None/None | maintained | True | trufor |
| mnw__Real__DIV2K_valid_HR__0857__q95 | 0 | closing_gap+coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| mnw__Real__DIV2K_valid_HR__0808__q95 | 0 | coverage_review | trufor,pim | trufor | None/None | maintained | True | pim,trufor |
| autosplice__44747__authentic | 0 | coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| autosplice__44747__edited | 0 | closing_consistency+coverage_review | trufor,pim | trufor | None/None | maintained | True | pim,trufor |
| autosplice__41587__authentic | 0 | closing_consistency+coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| autosplice__41587__edited | 0 | coverage_review | trufor,pim | trufor | None/None | maintained | True | trufor |
| autosplice__67476__authentic | 0 | closing_consistency+coverage_review | trufor,pim | trufor | None/None | maintained | True | trufor |
| autosplice__67476__edited | 0 | coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| autosplice__63067__authentic | 0 | coverage_review | trufor,pim | trufor | None/None | maintained | True | trufor |
| autosplice__63067__edited | 0 | closing_consistency+coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| autosplice__51724__authentic | 0 | closing_gap | probe,pim | probe | None/None | changed | True | probe |
| autosplice__51724__edited | 0 | coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| autosplice__55762__authentic | 0 | closing_consistency+coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| autosplice__55762__edited | 0 | coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| columbia__canonxt_kodakdcs330_sub_19__authentic | 0 | closing_consistency+coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| columbia__canonxt_kodakdcs330_sub_11__authentic | 0 | coverage_review | trufor,pim | trufor | None/None | maintained | True | trufor |
| columbia__canong3_kodakdcs330_sub_18__authentic | 0 | coverage_review | trufor,pim | trufor | None/None | maintained | True | trufor |
| columbia__canong3_kodakdcs330_sub_04__authentic | 0 | closing_consistency+coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| columbia__canong3_kodakdcs330_sub_04__edited | 0 | closing_gap+coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| columbia__canong3_kodakdcs330_sub_13__authentic | 0 | coverage_review | trufor,pim | trufor | None/None | maintained | True | trufor |
| columbia__canong3_canonxt_sub_15__authentic | 0 | coverage_review | trufor,pim | trufor | None/None | maintained | True | trufor |
| columbia__canong3_canonxt_sub_15__edited | 0 | coverage_review | trufor,pim | trufor | None/None | maintained | True | trufor |
| eb_gen_045_letter_style_outdoor__original | 0 | closing_consistency+coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| eb_gen_045_letter_style_outdoor__edited | 0 | closing_consistency+coverage_review | trufor,pim | trufor | None/None | changed | True | pim,trufor |
| eb_gen_081_ostrich__original | 0 | closing_gap+coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| eb_gen_081_ostrich__edited | 0 | coverage_review | trufor,pim | trufor | None/None | maintained | True | trufor |
| eb_gen_026_bird__original | 0 | coverage_review | trufor,pim | trufor | None/None | changed | True |  |
| eb_gen_026_bird__edited | 0 | coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| eb_gen_016_letter_style_real__edited | 0 | coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |
| eb_gen_024_cat__original | 0 | coverage_review | trufor,pim | trufor | None/None | maintained | True | pim,trufor |
| eb_gen_024_cat__edited | 0 | coverage_review | trufor,pim | trufor | None/None | changed | True | pim,trufor |
| eb_gen_110_gecko__original | 0 | coverage_review | trufor,pim | trufor | None/None | maintained | True | trufor |
| eb_gen_110_gecko__edited | 0 | closing_gap+coverage_review | trufor,pim | trufor | None/None | changed | True | trufor |

## C 复核轮原文（前 30 轮）

### genimage__Midjourney__303_midjourney_198__q95 round 0
- types=['closing_consistency', 'coverage_review'] issues=['local_uncertain_without_trufor'] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['trufor', 'pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=retest model_protocol=normal called=['trufor'] after=None/None judgment=changed new_evidence=True
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': True, 'has_main_candidate_call': False, 'has_main_closing_gap': False, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

### genimage__Midjourney__303_midjourney_198__q95 round 1
- types=['candidate_exclusion'] issues=[] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=rewrite_verdict model_protocol=normal called=[] after=Fake/Not tampered judgment=maintained new_evidence=False
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': False, 'has_main_candidate_call': True, 'has_main_closing_gap': False, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [523, 501, 601, 564]，来源 trufor，可靠性 0.111399）；c2（bbox [139, 384, 160, 427]，来源 trufor，可靠性 0.158875）；c3（bbox [169, 418, 187, 433]，来源 trufor，可靠性 0.299011）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```

### genimage__ADM__161_adm_85__q95 round 0
- types=['coverage_review'] issues=['local_uncertain_without_trufor'] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['trufor', 'pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=retest model_protocol=normal called=['trufor'] after=None/None judgment=maintained new_evidence=True
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': True, 'has_main_candidate_call': False, 'has_main_closing_gap': False, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

### genimage__ADM__161_adm_85__q95 round 1
- types=['local_closing'] issues=['measured_tool_reported_missing'] permission={'protocol_mode': 'final', 'allowed_actions': ['rewrite_verdict_only'], 'retest_allowed': False, 'allowed_tools': [], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'rewrite_only_correction'}
- model_action=rewrite_verdict model_protocol=final called=[] after=Fake/Uncertain judgment=maintained new_evidence=False
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': False, 'has_main_candidate_call': False, 'has_main_closing_gap': False, 'has_main_local_closing': True, 'mentions_call_tag': False}

```text
[System: LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-4d43f6bd32），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id，并说明 strong_candidate/strength_basis 与支持 Tampered 的其他有效证据；不采纳则说明原图中与其位置形状吻合的具体结构，或改为 Uncertain（证据不足/疑点未解）或 Not tampered（已排除）。不得把已测工具写成未调用。最终结论仍由你决定。]
```

### genimage__Wukong__425_wukong_image188__q95 round 0
- types=['closing_consistency', 'coverage_review'] issues=['local_uncertain_without_trufor'] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['trufor', 'pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=retest model_protocol=normal called=['trufor'] after=None/None judgment=changed new_evidence=True
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': True, 'has_main_candidate_call': False, 'has_main_closing_gap': False, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

### genimage__SD14__977_sdv4_00143__q95 round 0
- types=['closing_consistency', 'coverage_review'] issues=['local_uncertain_without_trufor'] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['trufor', 'pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=retest model_protocol=normal called=['trufor'] after=None/None judgment=changed new_evidence=True
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': True, 'has_main_candidate_call': False, 'has_main_closing_gap': False, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

### genimage__SD14__977_sdv4_00143__q95 round 1
- types=['candidate_exclusion'] issues=[] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=rewrite_verdict model_protocol=normal called=[] after=Fake/Not tampered judgment=maintained new_evidence=False
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': False, 'has_main_candidate_call': True, 'has_main_closing_gap': False, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [0, 791, 178, 1000]，来源 trufor，可靠性 0.463403）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```

### genimage__SD15__836_sdv5_00039__q95 round 0
- types=['closing_consistency', 'coverage_review'] issues=['local_uncertain_without_trufor'] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['trufor', 'pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=retest model_protocol=normal called=['trufor'] after=None/None judgment=changed new_evidence=True
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': True, 'has_main_candidate_call': False, 'has_main_closing_gap': False, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

### genimage__SD15__836_sdv5_00039__q95 round 1
- types=['candidate_exclusion'] issues=[] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=rewrite_verdict model_protocol=normal called=[] after=Fake/Not tampered judgment=maintained new_evidence=False
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': False, 'has_main_candidate_call': True, 'has_main_closing_gap': False, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [213, 717, 250, 787]，来源 trufor，可靠性 0.798982）；c3（bbox [248, 822, 258, 842]，来源 trufor，可靠性 0.609877）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```

### genimage__SD15__836_sdv5_00039__q95 round 2
- types=['candidate_exclusion'] issues=[] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=rewrite_verdict model_protocol=normal called=[] after=Fake/Not tampered judgment=maintained new_evidence=False
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': False, 'has_main_candidate_call': True, 'has_main_closing_gap': False, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c3（bbox [248, 822, 258, 842]，来源 trufor，可靠性 0.609877）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```

### genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95 round 0
- types=['coverage_review'] issues=['local_uncertain_without_trufor'] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['trufor', 'pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=retest model_protocol=normal called=['trufor'] after=None/None judgment=changed new_evidence=True
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': True, 'has_main_candidate_call': False, 'has_main_closing_gap': False, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

### genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95 round 0
- types=['coverage_review'] issues=['local_uncertain_without_trufor'] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['trufor', 'pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=retest model_protocol=normal called=['trufor'] after=None/None judgment=changed new_evidence=True
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': True, 'has_main_candidate_call': False, 'has_main_closing_gap': False, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

### genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95 round 1
- types=['candidate_exclusion'] issues=[] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=rewrite_verdict model_protocol=normal called=[] after=Real/Not tampered judgment=maintained new_evidence=False
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': False, 'has_main_candidate_call': True, 'has_main_closing_gap': False, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [586, 586, 795, 776]，来源 trufor，可靠性 0.412987）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```

### genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95 round 0
- types=['closing_gap', 'coverage_review'] issues=['local_uncertain_without_trufor'] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['trufor', 'pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=retest model_protocol=normal called=['trufor'] after=None/None judgment=changed new_evidence=True
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': True, 'has_main_candidate_call': False, 'has_main_closing_gap': True, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案补测复核）：你的结案以“trufor、pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

### genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95 round 1
- types=['candidate_exclusion'] issues=[] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=rewrite_verdict model_protocol=normal called=[] after=Real/Not tampered judgment=maintained new_evidence=False
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': False, 'has_main_candidate_call': True, 'has_main_closing_gap': False, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [315, 512, 366, 536]，来源 trufor，可靠性 0.813515）；c3（bbox [979, 142, 1000, 172]，来源 trufor，可靠性 0.637281）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```

### genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95 round 2
- types=['candidate_exclusion'] issues=[] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=rewrite_verdict model_protocol=normal called=[] after=Real/Not tampered judgment=maintained new_evidence=False
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': False, 'has_main_candidate_call': True, 'has_main_closing_gap': False, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [964, 334, 1000, 394]，来源 trufor，可靠性 0.743279）；c3（bbox [979, 142, 1000, 172]，来源 trufor，可靠性 0.637281）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```

### genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95 round 0
- types=['closing_consistency', 'coverage_review'] issues=['local_uncertain_without_trufor'] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['trufor', 'pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=retest model_protocol=normal called=['trufor'] after=None/None judgment=changed new_evidence=True
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': True, 'has_main_candidate_call': False, 'has_main_closing_gap': False, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

### genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95 round 1
- types=['candidate_exclusion'] issues=[] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=rewrite_verdict model_protocol=normal called=[] after=Real/Not tampered judgment=maintained new_evidence=False
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': False, 'has_main_candidate_call': True, 'has_main_closing_gap': False, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [968, 248, 973, 256]，来源 trufor，可靠性 0.799208）；c3（bbox [155, 782, 158, 788]，来源 trufor，可靠性 0.708092）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```

### genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95 round 0
- types=['closing_gap', 'coverage_review'] issues=['local_uncertain_without_trufor'] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['trufor', 'pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=retest model_protocol=normal called=['trufor'] after=None/None judgment=changed new_evidence=True
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': True, 'has_main_candidate_call': False, 'has_main_closing_gap': True, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案补测复核）：你的结案以“trufor、pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

### genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95 round 1
- types=['candidate_exclusion'] issues=[] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=rewrite_verdict model_protocol=normal called=[] after=Real/Not tampered judgment=maintained new_evidence=False
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': False, 'has_main_candidate_call': True, 'has_main_closing_gap': False, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [0, 0, 470, 398]，来源 trufor，可靠性 0.462698）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```

### genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95 round 0
- types=['coverage_review'] issues=['local_manipulation_without_trufor'] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['trufor', 'pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=retest model_protocol=normal called=['trufor'] after=None/None judgment=maintained new_evidence=True
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': True, 'has_main_candidate_call': False, 'has_main_closing_gap': False, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Not tampered，但本会话没有局部能力的有效测量。可用的局部工具：<call_trufor>、<call_pim>。请先调用其中一位（只输出一个 <call_x>）；局部问题未测时应写 Uncertain。一位局部工具有效测量即可覆盖局部问题，不要求把同类工具全部调用一遍；若跳过另一位，说明它能补充什么、为什么本案可以跳过。调用后若局部高分且同区域有高响应，局部写 Tampered 并说明响应区域与内容；若低分/无高响应，局部写 Not tampered（不是 Not applicable）。总体真伪由唯一的 overall verdict 回答；局部 Tampered 时总体必须是 Fake。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

### genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95 round 1
- types=['candidate_exclusion'] issues=[] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=rewrite_verdict model_protocol=normal called=[] after=Real/Not tampered judgment=maintained new_evidence=False
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': False, 'has_main_candidate_call': True, 'has_main_closing_gap': False, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [911, 150, 920, 166]，来源 trufor，可靠性 0.448697）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```

### genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95 round 0
- types=['closing_gap', 'coverage_review'] issues=['local_uncertain_without_trufor'] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['trufor', 'pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=retest model_protocol=normal called=['trufor'] after=None/None judgment=maintained new_evidence=True
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': True, 'has_main_candidate_call': False, 'has_main_closing_gap': True, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案补测复核）：你的结案以“trufor、pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

### mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95 round 0
- types=['coverage_review'] issues=['local_uncertain_without_trufor'] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['trufor', 'pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=retest model_protocol=normal called=['trufor'] after=None/None judgment=maintained new_evidence=True
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': True, 'has_main_candidate_call': False, 'has_main_closing_gap': False, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

### mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95 round 0
- types=['closing_consistency', 'coverage_review'] issues=['local_uncertain_without_trufor'] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['trufor', 'pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=retest model_protocol=normal called=['trufor'] after=None/None judgment=changed new_evidence=True
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': True, 'has_main_candidate_call': False, 'has_main_closing_gap': False, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

### mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95 round 1
- types=['candidate_exclusion'] issues=[] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=rewrite_verdict model_protocol=normal called=[] after=Fake/Not tampered judgment=maintained new_evidence=False
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': False, 'has_main_candidate_call': True, 'has_main_closing_gap': False, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [235, 455, 388, 611]，来源 trufor，可靠性 0.3957）；c2（bbox [388, 259, 565, 378]，来源 trufor，可靠性 0.420428）；c3（bbox [432, 362, 593, 441]，来源 trufor，可靠性 0.44671）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```

### mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95 round 0
- types=['coverage_review'] issues=['local_uncertain_without_trufor'] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['trufor', 'pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=retest model_protocol=normal called=['trufor'] after=None/None judgment=changed new_evidence=True
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': True, 'has_main_candidate_call': False, 'has_main_closing_gap': False, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

### mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95 round 1
- types=['candidate_exclusion'] issues=[] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=rewrite_verdict model_protocol=normal called=[] after=Fake/Not tampered judgment=maintained new_evidence=False
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': False, 'has_main_candidate_call': True, 'has_main_closing_gap': False, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [269, 465, 584, 766]，来源 trufor，可靠性 0.336895）；c2（bbox [637, 786, 1000, 909]，来源 trufor，可靠性 0.352484）；c3（bbox [438, 419, 537, 508]，来源 trufor，可靠性 0.356794）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```

### mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95 round 0
- types=['coverage_review'] issues=['local_uncertain_without_trufor'] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['trufor', 'pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=retest model_protocol=normal called=['trufor'] after=None/None judgment=changed new_evidence=True
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': True, 'has_main_candidate_call': False, 'has_main_closing_gap': False, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

### mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95 round 1
- types=['candidate_exclusion'] issues=[] permission={'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
- model_action=rewrite_verdict model_protocol=normal called=[] after=Fake/Not tampered judgment=maintained new_evidence=False
- wording={'has_135_footer': False, 'has_135_choose': False, 'has_main_coverage_call': False, 'has_main_candidate_call': True, 'has_main_closing_gap': False, 'has_main_local_closing': False, 'mentions_call_tag': True}

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [0, 254, 588, 926]，来源 trufor，可靠性 0.433006）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```

