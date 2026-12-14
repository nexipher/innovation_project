# §14.135 相对 §14.130 变化样本

- 变化计数：{'new_correct': 1, 'new_wrong': 6, 'new_abstain': 5, 'local_new_t': 0, 'local_lost': 6, 'local_fp_new': 0, 'local_fp_removed': 4, 'full_changed': 40, 'iou_bbox_up_02': 0, 'iou_bbox_down_02': 4, 'iou_pixel_up_02': 0, 'iou_pixel_down_02': 5}

| sample_id | dataset | 真值 | 旧 verdict/local | 新 verdict/local | 旧调用 | 新调用 | 旧/新 IoU |
|---|---|---|---|---|---|---|---|
| genimage__Midjourney__303_midjourney_198__q95 | GenImage | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain |  | probe | None/None |
| genimage__ADM__161_adm_85__q95 | GenImage | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain |  | probe | None/None |
| genimage__Wukong__425_wukong_image188__q95 | GenImage | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain |  | probe | None/None |
| genimage__SD14__977_sdv4_00143__q95 | GenImage | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain |  | probe | None/None |
| genimage__SD15__836_sdv5_00039__q95 | GenImage | Fake/Not tampered | Fake/Tampered | Fake/Uncertain |  | probe | None/None |
| genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95 | GenImage | Fake/Not tampered | Fake/Tampered | Uncertain/Uncertain |  | probe | None/None |
| genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95 | GenImage | Real/Not tampered | Real/Not tampered | Real/Uncertain |  | probe | None/None |
| genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95 | GenImage | Real/Not tampered | Real/Not tampered | Real/Uncertain |  | probe>trufor | None/None |
| genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95 | GenImage | Real/Not tampered | Real/Not tampered | Real/Uncertain |  | probe | None/None |
| genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95 | GenImage | Real/Not tampered | Real/Not tampered | Real/Uncertain |  | probe | None/None |
| genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95 | GenImage | Real/Not tampered | Real/Not tampered | Real/Uncertain |  | probe | None/None |
| mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95 | MNW | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain |  | probe | None/None |
| mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95 | MNW | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain |  | probe>trufor>pim | None/None |
| mnw__Real__DIV2K_valid_HR__0858__q95 | MNW | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain |  | probe | None/None |
| mnw__Real__DIV2K_valid_HR__0814__q95 | MNW | Real/Not tampered | Real/Not tampered | Real/Uncertain |  | probe | None/None |
| mnw__Real__DIV2K_valid_HR__0857__q95 | MNW | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain |  | probe>trufor>pim | None/None |
| mnw__Real__DIV2K_valid_HR__0808__q95 | MNW | Real/Not tampered | Real/Not tampered | Real/Uncertain |  | probe | None/None |
| autosplice__44747__edited | AutoSplice | Fake/Tampered | Fake/Not tampered | Fake/Uncertain |  | probe | 0.0/0.0 |
| autosplice__41587__authentic | AutoSplice | Real/Not tampered | Real/Not tampered | Real/Uncertain |  | probe | None/None |
| autosplice__67476__edited | AutoSplice | Fake/Tampered | Fake/Tampered | Fake/Uncertain |  | probe | 0.1675/0.0 |
| autosplice__63067__authentic | AutoSplice | Real/Not tampered | Real/Not tampered | Real/Uncertain |  | probe | None/None |
| autosplice__51724__edited | AutoSplice | Fake/Tampered | Fake/Not tampered | Fake/Uncertain |  | probe | 0.0/0.0 |
| autosplice__55762__authentic | AutoSplice | Real/Not tampered | Real/Not tampered | Real/Uncertain |  | probe | None/None |
| autosplice__55762__edited | AutoSplice | Fake/Tampered | Fake/Not tampered | Fake/Uncertain |  | probe | 0.0/0.0 |
| columbia__canonxt_kodakdcs330_sub_11__authentic | Columbia | Real/Not tampered | Real/Not tampered | Real/Uncertain |  | probe | None/None |
| columbia__canonxt_kodakdcs330_sub_11__edited | Columbia | Fake/Tampered | Fake/Tampered | Uncertain/Uncertain |  | probe | 0.9571/0.0 |
| columbia__canong3_kodakdcs330_sub_18__authentic | Columbia | Real/Not tampered | Real/Not tampered | Real/Uncertain |  | probe | None/None |
| columbia__canong3_kodakdcs330_sub_04__authentic | Columbia | Real/Not tampered | Fake/Tampered | Real/Not tampered |  | probe>trufor | None/None |
| columbia__canong3_kodakdcs330_sub_13__authentic | Columbia | Real/Not tampered | Real/Not tampered | Real/Uncertain |  | probe>trufor | None/None |
| columbia__canong3_kodakdcs330_sub_13__edited | Columbia | Fake/Tampered | Fake/Tampered | Real/Uncertain |  | probe | 0.984/0.0 |
| columbia__canong3_canonxt_sub_15__authentic | Columbia | Real/Not tampered | Real/Not tampered | Real/Uncertain |  | probe>trufor | None/None |
| eb_gen_045_letter_style_outdoor__original | EditBench | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain |  | probe | None/None |
| eb_gen_045_letter_style_outdoor__edited | EditBench | Fake/Tampered | Fake/Uncertain | Fake/Not tampered |  | probe>trufor | 0.0/0.0 |
| eb_gen_081_ostrich__original | EditBench | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain |  | probe | None/None |
| eb_gen_081_ostrich__edited | EditBench | Fake/Tampered | Fake/Tampered | Fake/Uncertain |  | probe | 0.5734/0.0 |
| eb_gen_026_bird__original | EditBench | Fake/Not tampered | Fake/Tampered | Fake/Uncertain |  | probe | None/None |
| eb_gen_016_letter_style_real__edited | EditBench | Fake/Tampered | Fake/Tampered | Uncertain/Uncertain |  | probe>trufor | 0.0928/0.0 |
| eb_gen_024_cat__original | EditBench | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain |  | probe | None/None |
| eb_gen_024_cat__edited | EditBench | Fake/Tampered | Fake/Tampered | Fake/Uncertain |  | probe | 0.6443/0.0 |
| eb_gen_110_gecko__original | EditBench | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain |  | probe | None/None |
