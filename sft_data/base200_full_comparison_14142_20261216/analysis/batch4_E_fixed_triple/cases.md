# §14.142 典型与逐图对照案例

生成时间：2026-12-17T11:05:10
说明：真值与掩码仅用于离线分析；历史对照来自 §14.112 汇总。

## 1. 单专家与 Agent 关键案例

### F 自主快判 ↔ 历史 fast

- 总体新挽回正确：8；新丢失正确：8；新增真图FP：0；移除真图FP：0；局部新挽回：0；局部丢失：0；新增局部FP：0；移除局部FP：0。

- `autosplice__58891__authentic` [AutoSplice] truth=Real/Not tampered: 新=Real/None 历史=Uncertain/None
- `columbia__canonxt_kodakdcs330_sub_20__edited` [Columbia] truth=Fake/Tampered: 新=Real/None 历史=Fake/None
- `columbia__canong3_canonxt_sub_25__edited` [Columbia] truth=Fake/Tampered: 新=Real/None 历史=Uncertain/None
- `eb_gen_095_letter_style_outdoor__edited` [EditBench] truth=Fake/Tampered: 新=Fake/None 历史=Uncertain/None
- `eb_gen_083_wombat__edited` [EditBench] truth=Fake/Tampered: 新=Fake/None 历史=Uncertain/None
- `genimage__Real__0da856c2-7633-417a-894b-bf708ede5624__q95` [GenImage] truth=Real/Not tampered: 新=Uncertain/None 历史=Real/None
- `mnw__DIV2K_valid_HR__0805__q95` [MNW] truth=Real/Not tampered: 新=Real/None 历史=Uncertain/None
- `eb_gen_059_wombat__original` [EditBench] truth=Fake/Not tampered: 新=Uncertain/None 历史=Fake/None
- `mnw__DIV2K_valid_HR__0803__q95` [MNW] truth=Real/Not tampered: 新=Uncertain/None 历史=Real/None
- `columbia__canong3_nikond70_sub_07__authentic` [Columbia] truth=Real/Not tampered: 新=Uncertain/None 历史=Real/None
- `columbia__canong3_nikond70_sub_21__edited` [Columbia] truth=Fake/Tampered: 新=Fake/None 历史=Uncertain/None
- `columbia__canong3_canonxt_sub_14__edited` [Columbia] truth=Fake/Tampered: 新=Fake/None 历史=Real/None
- `eb_gen_019_letter_style_painting__original` [EditBench] truth=Fake/Not tampered: 新=Fake/None 历史=Uncertain/None
- `eb_gen_057_ostrich__edited` [EditBench] truth=Fake/Tampered: 新=Uncertain/None 历史=Fake/None
- `mnw__DIV2K_valid_HR__0815__q95` [MNW] truth=Real/Not tampered: 新=Uncertain/None 历史=Real/None
- `mnw__DIV2K_valid_HR__0823__q95` [MNW] truth=Real/Not tampered: 新=Real/None 历史=Uncertain/None
- `mnw__Google_Imagen4__Google_Imagen4_96c580d3ccf940189173cd828__q95` [MNW] truth=Fake/Not tampered: 新=Real/None 历史=Uncertain/None
- `columbia__canong3_canonxt_sub_21__edited` [Columbia] truth=Fake/Tampered: 新=Uncertain/None 历史=Fake/None
- `eb_gen_073_dog__original` [EditBench] truth=Fake/Not tampered: 新=Uncertain/None 历史=Real/None
- `eb_gen_073_dog__edited` [EditBench] truth=Fake/Tampered: 新=Real/None 历史=Uncertain/None
- `eb_gen_051_monkey__edited` [EditBench] truth=Fake/Tampered: 新=Real/None 历史=Uncertain/None

### G 自主深判 ↔ 历史 auto_deep

- 总体新挽回正确：11；新丢失正确：17；新增真图FP：3；移除真图FP：3；局部新挽回：10；局部丢失：5；新增局部FP：8；移除局部FP：9。

- `genimage__Real__301c7f29-5c5a-47d4-9cb1-8edb4f70f44d__q95` [GenImage] truth=Real/Not tampered: 新=Fake/Tampered 历史=Real/Not tampered
- `genimage__Real__7c5a37fe-1d91-4365-afcf-40913ca44486__q95` [GenImage] truth=Real/Not tampered: 新=Real/Not tampered 历史=Uncertain/Uncertain
- `genimage__Real__e98dcc72-e679-4a3b-a373-7ced47736201__q95` [GenImage] truth=Real/Not tampered: 新=Real/Not tampered 历史=Uncertain/Uncertain
- `mnw__DIV2K_valid_HR__0829__q95` [MNW] truth=Real/Not tampered: 新=Uncertain/Not tampered 历史=Real/Not tampered
- `autosplice__42821__authentic` [AutoSplice] truth=Real/Not tampered: 新=Real/Not tampered 历史=Fake/Tampered
- `autosplice__54568__authentic` [AutoSplice] truth=Real/Not tampered: 新=Uncertain/Not tampered 历史=Real/Not tampered
- `autosplice__58891__edited` [AutoSplice] truth=Fake/Tampered: 新=Fake/Tampered 历史=Real/Not tampered
- `autosplice__42821__edited` [AutoSplice] truth=Fake/Tampered: 新=Fake/Tampered 历史=Fake/Uncertain
- `autosplice__54568__edited` [AutoSplice] truth=Fake/Tampered: 新=Fake/Uncertain 历史=Fake/Tampered
- `autosplice__60340__edited` [AutoSplice] truth=Fake/Tampered: 新=Real/Not tampered 历史=Uncertain/Uncertain
- `columbia__nikond70_kodakdcs330_sub_01__authentic` [Columbia] truth=Real/Not tampered: 新=Real/Not tampered 历史=Uncertain/Uncertain
- `columbia__canonxt_kodakdcs330_sub_05__edited` [Columbia] truth=Fake/Tampered: 新=Fake/Tampered 历史=Real/Uncertain
- `eb_gen_044_letter_style_indoor__original` [EditBench] truth=Fake/Not tampered: 新=Fake/Not tampered 历史=Fake/Tampered
- `eb_gen_037_sloth__original` [EditBench] truth=Fake/Not tampered: 新=Fake/Uncertain 历史=Fake/Tampered
- `eb_gen_044_letter_style_indoor__edited` [EditBench] truth=Fake/Tampered: 新=Fake/Tampered 历史=Fake/Uncertain
- `genimage__Glide__GLIDE_1000_200_01_141_glide_00127__q95` [GenImage] truth=Fake/Not tampered: 新=Fake/Tampered 历史=Fake/Not tampered
- `genimage__Midjourney__923_midjourney_100__q95` [GenImage] truth=Fake/Not tampered: 新=Fake/Tampered 历史=Fake/Not tampered
- `genimage__Real__494976e3-50bb-4869-8dc7-929a680e5a0d__q95` [GenImage] truth=Real/Not tampered: 新=Real/Not tampered 历史=Uncertain/Not tampered
- `mnw__ByteDance_Seedream_v4__ByteDance_Seedream_v4_4929d3fe02d842e0928e30014__q95` [MNW] truth=Fake/Not tampered: 新=Fake/Tampered 历史=Fake/Uncertain
- `mnw__DIV2K_valid_HR__0805__q95` [MNW] truth=Real/Not tampered: 新=Uncertain/Uncertain 历史=Real/Not tampered
- `mnw__Google_Imagen4__Google_Imagen4_12e6c9f339944aa48f70c0b0d__q95` [MNW] truth=Fake/Not tampered: 新=Fake/Tampered 历史=Fake/Not tampered
- `autosplice__60137__authentic` [AutoSplice] truth=Real/Not tampered: 新=Uncertain/Uncertain 历史=Real/Not tampered
- `autosplice__63062__authentic` [AutoSplice] truth=Real/Not tampered: 新=Uncertain/Not tampered 历史=Real/Not tampered
- `autosplice__60137__edited` [AutoSplice] truth=Fake/Tampered: 新=Fake/Tampered 历史=Fake/Uncertain
- `autosplice__41759__edited` [AutoSplice] truth=Fake/Tampered: 新=Fake/Tampered 历史=Fake/Uncertain
- `autosplice__64375__edited` [AutoSplice] truth=Fake/Tampered: 新=Fake/Tampered 历史=Fake/Not tampered
- `columbia__canong3_kodakdcs330_sub_12__authentic` [Columbia] truth=Real/Not tampered: 新=Uncertain/Uncertain 历史=Fake/Not tampered
- `columbia__canonxt_kodakdcs330_sub_18__authentic` [Columbia] truth=Real/Not tampered: 新=Uncertain/Uncertain 历史=Real/Not tampered
- `columbia__nikond70_canonxt_sub_06__edited` [Columbia] truth=Fake/Tampered: 新=Real/Uncertain 历史=Fake/Tampered
- `eb_gen_059_wombat__original` [EditBench] truth=Fake/Not tampered: 新=Fake/Not tampered 历史=Fake/Tampered
- `eb_gen_048_cat__original` [EditBench] truth=Fake/Not tampered: 新=Fake/Not tampered 历史=Fake/Tampered
- `eb_gen_104_llama__original` [EditBench] truth=Fake/Not tampered: 新=Uncertain/Not tampered 历史=Real/Not tampered
- `genimage__Real__1309de72-d92d-4106-bce0-e833a411f3fa__q95` [GenImage] truth=Real/Not tampered: 新=Fake/Tampered 历史=Real/Uncertain
- `genimage__SD15__178_sdv5_00009__q95` [GenImage] truth=Fake/Not tampered: 新=Fake/Uncertain 历史=Fake/Tampered
- `mnw__Adobe_Firefly_v4__Adobe_Firefly_4_bf546577a18c456e881214037__q95` [MNW] truth=Fake/Not tampered: 新=Fake/Tampered 历史=Fake/Not tampered
- `mnw__DIV2K_valid_HR__0845__q95` [MNW] truth=Real/Not tampered: 新=Real/Not tampered 历史=Uncertain/Uncertain
- `mnw__DIV2K_valid_HR__0851__q95` [MNW] truth=Real/Not tampered: 新=Uncertain/Uncertain 历史=Real/Not tampered
- `autosplice__64593__authentic` [AutoSplice] truth=Real/Not tampered: 新=Uncertain/Uncertain 历史=Real/Not tampered
- `autosplice__64593__edited` [AutoSplice] truth=Fake/Tampered: 新=Fake/Uncertain 历史=Fake/Tampered
- `columbia__canong3_kodakdcs330_sub_10__authentic` [Columbia] truth=Real/Not tampered: 新=Uncertain/Not tampered 历史=Fake/Not tampered
- …其余 17 条见 per_image.json

### E 固定三专家深判 ↔ 历史 fixed_deep

- 总体新挽回正确：6；新丢失正确：18；新增真图FP：13；移除真图FP：0；局部新挽回：5；局部丢失：11；新增局部FP：17；移除局部FP：20。

- `genimage__ADM__332_adm_153__q95` [GenImage] truth=Fake/Not tampered: 新=Fake/Tampered 历史=Fake/Uncertain
- `genimage__Midjourney__391_midjourney_198__q95` [GenImage] truth=Fake/Not tampered: 新=Fake/Not tampered 历史=Fake/Tampered
- `mnw__Adobe_Firefly_v4__Adobe_Firefly_4_17a46b4ac43f403f97196ca6c__q95` [MNW] truth=Fake/Not tampered: 新=Fake/Not tampered 历史=Fake/Tampered
- `mnw__Adobe_Firefly_v4__Adobe_Firefly_4_b7e52d8d733d48d0a261b49a5__q95` [MNW] truth=Fake/Not tampered: 新=Fake/Not tampered 历史=Fake/Tampered
- `mnw__ByteDance_Seedream_v4__ByteDance_Seedream_v4_e5d219cf5b454ed69319ad9c6__q95` [MNW] truth=Fake/Not tampered: 新=Fake/Not tampered 历史=Fake/Tampered
- `mnw__Midjourney_v7__Midjourney_v7_15f391481c3f47c0bde5b27d6__q95` [MNW] truth=Fake/Not tampered: 新=Fake/Tampered 历史=Real/Not tampered
- `autosplice__73034__authentic` [AutoSplice] truth=Real/Not tampered: 新=Fake/Not tampered 历史=Fake/Tampered
- `autosplice__54568__authentic` [AutoSplice] truth=Real/Not tampered: 新=Fake/Tampered 历史=Real/Not tampered
- `autosplice__73034__edited` [AutoSplice] truth=Fake/Tampered: 新=Fake/Uncertain 历史=Fake/Tampered
- `columbia__canong3_kodakdcs330_sub_02__authentic` [Columbia] truth=Real/Not tampered: 新=Fake/Tampered 历史=Real/Not tampered
- `eb_gen_098_bird__original` [EditBench] truth=Fake/Not tampered: 新=Fake/Not tampered 历史=Fake/Tampered
- `eb_gen_044_letter_style_indoor__edited` [EditBench] truth=Fake/Tampered: 新=Fake/Not tampered 历史=Fake/Tampered
- `eb_gen_098_bird__edited` [EditBench] truth=Fake/Tampered: 新=Fake/Uncertain 历史=Fake/Tampered
- `genimage__Real__0da856c2-7633-417a-894b-bf708ede5624__q95` [GenImage] truth=Real/Not tampered: 新=Fake/Tampered 历史=Real/Not tampered
- `genimage__Wukong__345_wukong_image128__q95` [GenImage] truth=Fake/Not tampered: 新=Fake/Not tampered 历史=Fake/Tampered
- `mnw__DIV2K_valid_HR__0896__q95` [MNW] truth=Real/Not tampered: 新=Fake/Tampered 历史=Real/Not tampered
- `autosplice__60137__authentic` [AutoSplice] truth=Real/Not tampered: 新=Fake/Tampered 历史=Real/Not tampered
- `columbia__canong3_kodakdcs330_sub_05__authentic` [Columbia] truth=Real/Not tampered: 新=Fake/Tampered 历史=Real/Not tampered
- `eb_gen_048_cat__original` [EditBench] truth=Fake/Not tampered: 新=Uncertain/None 历史=Fake/Tampered
- `eb_gen_048_cat__edited` [EditBench] truth=Fake/Tampered: 新=Fake/Tampered 历史=Real/Not tampered
- `eb_gen_104_llama__edited` [EditBench] truth=Fake/Tampered: 新=Fake/Not tampered 历史=Fake/Tampered
- `eb_gen_099_monkey__edited` [EditBench] truth=Fake/Tampered: 新=Fake/Tampered 历史=Real/Not tampered
- `genimage__Real__83014981-96c4-4799-a074-22552aff84e3__q95` [GenImage] truth=Real/Not tampered: 新=Fake/Tampered 历史=Real/Not tampered
- `genimage__Real__c1fd7045-df08-401c-826d-0d3705a2bec6__q95` [GenImage] truth=Real/Not tampered: 新=Real/Tampered 历史=Real/Not tampered
- `genimage__Real__f546cbe0-0c10-4be9-825b-bc398b8dfb6d__q95` [GenImage] truth=Real/Not tampered: 新=Fake/Tampered 历史=Real/Not tampered
- `genimage__Wukong__42_wukong_image88__q95` [GenImage] truth=Fake/Not tampered: 新=Fake/Not tampered 历史=Fake/Tampered
- `mnw__Adobe_Firefly_v4__Adobe_Firefly_4_bf546577a18c456e881214037__q95` [MNW] truth=Fake/Not tampered: 新=Fake/Uncertain 历史=Fake/Tampered
- `mnw__ByteDance_Seedream_v4__ByteDance_Seedream_v4_9d7d03e813a8408fb3aacd65b__q95` [MNW] truth=Fake/Not tampered: 新=Fake/Not tampered 历史=Fake/Tampered
- `mnw__DIV2K_valid_HR__0828__q95` [MNW] truth=Real/Not tampered: 新=Fake/Tampered 历史=Real/Not tampered
- `mnw__Google_Imagen4__Google_Imagen4_99c0c94231fa49e5b5f58c801__q95` [MNW] truth=Fake/Not tampered: 新=Fake/Not tampered 历史=Fake/Tampered
- `autosplice__69949__authentic` [AutoSplice] truth=Real/Not tampered: 新=Fake/Tampered 历史=Real/Not tampered
- `autosplice__46873__edited` [AutoSplice] truth=Fake/Tampered: 新=Fake/Not tampered 历史=Fake/Tampered
- `autosplice__64593__edited` [AutoSplice] truth=Fake/Tampered: 新=Fake/Uncertain 历史=Fake/Tampered
- `columbia__canong3_kodakdcs330_sub_10__authentic` [Columbia] truth=Real/Not tampered: 新=Fake/Not tampered 历史=Fake/Tampered
- `columbia__canong3_nikond70_sub_21__authentic` [Columbia] truth=Real/Not tampered: 新=Fake/Tampered 历史=Real/Not tampered
- `eb_gen_019_letter_style_painting__original` [EditBench] truth=Fake/Not tampered: 新=Uncertain/Uncertain 历史=Real/Not tampered
- `eb_gen_068_letter_style_indoor__original` [EditBench] truth=Fake/Not tampered: 新=Fake/Not tampered 历史=Fake/Tampered
- `eb_gen_018_letter_style_real__original` [EditBench] truth=Fake/Not tampered: 新=Fake/Not tampered 历史=Fake/Tampered
- `eb_gen_111_sawfish__original` [EditBench] truth=Fake/Not tampered: 新=Real/Not tampered 历史=Fake/Tampered
- `eb_gen_057_ostrich__edited` [EditBench] truth=Fake/Tampered: 新=Real/Tampered 历史=Real/Not tampered
- …其余 15 条见 per_image.json

## 2. 证据采纳与专家互补案例

- 专家命中但 D_fixed_dual 未判 Tampered：`autosplice__73034__edited` [AutoSplice] truth=Tampered，专家 hit(TruFor=True,PIM=False)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 E_fixed_triple 未判 Tampered：`autosplice__73034__edited` [AutoSplice] truth=Tampered，专家 hit(TruFor=True,PIM=False)，Agent=Uncertain，调用=['probe', 'trufor', 'pim']
- 专家命中但 G_auto_deep 未判 Tampered：`autosplice__73034__edited` [AutoSplice] truth=Tampered，专家 hit(TruFor=True,PIM=False)，Agent=Uncertain，调用=['probe', 'trufor']
- 专家命中但 G_auto_deep 未判 Tampered：`autosplice__54568__edited` [AutoSplice] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Uncertain，调用=['probe', 'trufor']
- 专家命中但 D_fixed_dual 未判 Tampered：`autosplice__60340__edited` [AutoSplice] truth=Tampered，专家 hit(TruFor=False,PIM=True)，Agent=Uncertain，调用=['probe', 'trufor']
- 专家命中但 G_auto_deep 未判 Tampered：`autosplice__60340__edited` [AutoSplice] truth=Tampered，专家 hit(TruFor=False,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 D_fixed_dual 未判 Tampered：`columbia__canong3_canonxt_sub_25__edited` [Columbia] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 D_fixed_dual 未判 Tampered：`eb_gen_044_letter_style_indoor__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=False)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 E_fixed_triple 未判 Tampered：`eb_gen_044_letter_style_indoor__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=False)，Agent=Not tampered，调用=['probe', 'trufor', 'pim']
- 专家命中但 D_fixed_dual 未判 Tampered：`eb_gen_095_letter_style_outdoor__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 E_fixed_triple 未判 Tampered：`eb_gen_095_letter_style_outdoor__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor', 'pim']
- 专家命中但 D_fixed_dual 未判 Tampered：`eb_gen_037_sloth__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 D_fixed_dual 未判 Tampered：`eb_gen_098_bird__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 E_fixed_triple 未判 Tampered：`eb_gen_098_bird__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Uncertain，调用=['probe', 'trufor', 'pim']
- 专家命中但 G_auto_deep 未判 Tampered：`eb_gen_098_bird__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 D_fixed_dual 未判 Tampered：`autosplice__46937__edited` [AutoSplice] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 G_auto_deep 未判 Tampered：`autosplice__46937__edited` [AutoSplice] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Uncertain，调用=['probe', 'trufor']
- 专家命中但 G_auto_deep 未判 Tampered：`columbia__nikond70_canonxt_sub_06__edited` [Columbia] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Uncertain，调用=['probe', 'trufor']
- 专家命中但 D_fixed_dual 未判 Tampered：`eb_gen_048_cat__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 G_auto_deep 未判 Tampered：`eb_gen_048_cat__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 D_fixed_dual 未判 Tampered：`eb_gen_104_llama__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Uncertain，调用=['probe', 'trufor']
- 专家命中但 E_fixed_triple 未判 Tampered：`eb_gen_104_llama__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor', 'pim']
- 专家命中但 G_auto_deep 未判 Tampered：`eb_gen_104_llama__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Uncertain，调用=['probe', 'trufor', 'pim']
- 专家命中但 D_fixed_dual 未判 Tampered：`eb_gen_017_letter_style_painting__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Uncertain，调用=['probe', 'trufor']
- 专家命中但 G_auto_deep 未判 Tampered：`eb_gen_017_letter_style_painting__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Uncertain，调用=['probe', 'trufor']
- 专家命中但 D_fixed_dual 未判 Tampered：`eb_gen_099_monkey__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 G_auto_deep 未判 Tampered：`eb_gen_099_monkey__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 E_fixed_triple 未判 Tampered：`autosplice__64593__edited` [AutoSplice] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Uncertain，调用=['probe', 'trufor', 'pim']
- 专家命中但 G_auto_deep 未判 Tampered：`autosplice__64593__edited` [AutoSplice] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Uncertain，调用=['probe', 'trufor']
- 专家命中但 G_auto_deep 未判 Tampered：`columbia__canong3_nikond70_sub_21__edited` [Columbia] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 D_fixed_dual 未判 Tampered：`eb_gen_019_letter_style_painting__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 G_auto_deep 未判 Tampered：`eb_gen_019_letter_style_painting__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Uncertain，调用=['probe', 'trufor']
- 专家命中但 D_fixed_dual 未判 Tampered：`eb_gen_068_letter_style_indoor__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=False)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 G_auto_deep 未判 Tampered：`eb_gen_068_letter_style_indoor__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=False)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 D_fixed_dual 未判 Tampered：`eb_gen_057_ostrich__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 G_auto_deep 未判 Tampered：`eb_gen_057_ostrich__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 D_fixed_dual 未判 Tampered：`eb_gen_018_letter_style_real__edited` [EditBench] truth=Tampered，专家 hit(TruFor=False,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 E_fixed_triple 未判 Tampered：`eb_gen_018_letter_style_real__edited` [EditBench] truth=Tampered，专家 hit(TruFor=False,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor', 'pim']
- 专家命中但 G_auto_deep 未判 Tampered：`eb_gen_018_letter_style_real__edited` [EditBench] truth=Tampered，专家 hit(TruFor=False,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 E_fixed_triple 未判 Tampered：`autosplice__50998__edited` [AutoSplice] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Uncertain，调用=['probe', 'trufor', 'pim']
- 专家命中但 G_auto_deep 未判 Tampered：`autosplice__50998__edited` [AutoSplice] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 G_auto_deep 未判 Tampered：`autosplice__53270__edited` [AutoSplice] truth=Tampered，专家 hit(TruFor=False,PIM=True)，Agent=Uncertain，调用=['probe', 'trufor']
- 专家命中但 D_fixed_dual 未判 Tampered：`autosplice__70144__edited` [AutoSplice] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 E_fixed_triple 未判 Tampered：`autosplice__70144__edited` [AutoSplice] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor', 'pim']
- 专家命中但 G_auto_deep 未判 Tampered：`autosplice__70144__edited` [AutoSplice] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Uncertain，调用=['probe', 'trufor']
- 专家命中但 G_auto_deep 未判 Tampered：`columbia__canonxt_kodakdcs330_sub_01__edited` [Columbia] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Uncertain，调用=['probe', 'trufor']
- 专家命中但 D_fixed_dual 未判 Tampered：`columbia__nikond70_canonxt_sub_23__edited` [Columbia] truth=Tampered，专家 hit(TruFor=True,PIM=False)，Agent=Uncertain，调用=['probe', 'trufor']
- 专家命中但 E_fixed_triple 未判 Tampered：`columbia__nikond70_canonxt_sub_23__edited` [Columbia] truth=Tampered，专家 hit(TruFor=True,PIM=False)，Agent=Uncertain，调用=['probe', 'trufor', 'pim']
- 专家命中但 D_fixed_dual 未判 Tampered：`eb_gen_043_letter_style_painting__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=False)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 E_fixed_triple 未判 Tampered：`eb_gen_043_letter_style_painting__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=False)，Agent=Not tampered，调用=['probe', 'trufor', 'pim']
- 专家命中但 D_fixed_dual 未判 Tampered：`eb_gen_069_letter_style_outdoor__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 E_fixed_triple 未判 Tampered：`eb_gen_069_letter_style_outdoor__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor', 'pim']
- 专家命中但 G_auto_deep 未判 Tampered：`eb_gen_069_letter_style_outdoor__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 D_fixed_dual 未判 Tampered：`eb_gen_073_dog__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=False)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 G_auto_deep 未判 Tampered：`eb_gen_073_dog__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=False)，Agent=Uncertain，调用=['probe', 'trufor', 'pim']
- 专家命中但 D_fixed_dual 未判 Tampered：`eb_gen_051_monkey__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=False)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 E_fixed_triple 未判 Tampered：`eb_gen_051_monkey__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=False)，Agent=Not tampered，调用=['probe', 'trufor', 'pim']
- 专家命中但 G_auto_deep 未判 Tampered：`eb_gen_051_monkey__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=False)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 D_fixed_dual 未判 Tampered：`eb_gen_117_letter_style_outdoor__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor']
- 专家命中但 G_auto_deep 未判 Tampered：`eb_gen_117_letter_style_outdoor__edited` [EditBench] truth=Tampered，专家 hit(TruFor=True,PIM=True)，Agent=Not tampered，调用=['probe', 'trufor']

### 最终 Tampered 且定位正确/失败案例（样本）

- D_fixed_dual 编辑图 final Tampered 34 张：`autosplice__58891__edited` hit=True bboxIoU=0.6630552546045504；`autosplice__42821__edited` hit=True bboxIoU=0.6753928440915584；`autosplice__54568__edited` hit=True bboxIoU=0.7039936577147954；`columbia__canonxt_kodakdcs330_sub_05__edited` hit=True bboxIoU=0.9730596938815537；`columbia__nikond70_kodakdcs330_sub_01__edited` hit=True bboxIoU=0.4985320342742812；`columbia__canong3_kodakdcs330_sub_02__edited` hit=True bboxIoU=0.9653178420582789；`columbia__canonxt_kodakdcs330_sub_20__edited` hit=True bboxIoU=0.9905362776025236；`eb_gen_083_wombat__edited` hit=True bboxIoU=0.9796961262946571；`autosplice__60137__edited` hit=True bboxIoU=0.36666666666666664；`autosplice__63062__edited` hit=True bboxIoU=0.41498930439937115；`autosplice__41759__edited` hit=True bboxIoU=0.7915163577559398；`autosplice__64375__edited` hit=True bboxIoU=0.1030082391262694；`columbia__canonxt_kodakdcs330_sub_18__edited` hit=True bboxIoU=0.976873803655653；`columbia__canong3_kodakdcs330_sub_05__edited` hit=True bboxIoU=0.9799854077537891；`columbia__nikond70_canonxt_sub_06__edited` hit=True bboxIoU=0.4552980132450331；`columbia__canong3_canonxt_sub_08__edited` hit=True bboxIoU=0.9935183553869977；`columbia__canong3_kodakdcs330_sub_12__edited` hit=True bboxIoU=0.8309278350515464；`eb_gen_059_wombat__edited` hit=True bboxIoU=0.9182284980744544；`autosplice__69949__edited` hit=True bboxIoU=0.8599285645332561；`autosplice__47470__edited` hit=True bboxIoU=0.5717287882108737；`autosplice__64593__edited` hit=True bboxIoU=0.11993941063068025；`columbia__canong3_nikond70_sub_21__edited` hit=True bboxIoU=0.20249037155562172；`columbia__nikond70_canonxt_sub_07__edited` hit=True bboxIoU=0.8160539749119544；`columbia__canong3_kodakdcs330_sub_10__edited` hit=True bboxIoU=0.9715334712219758；`columbia__canong3_canonxt_sub_14__edited` hit=True bboxIoU=0.5259247027741083 …
- E_fixed_triple 编辑图 final Tampered 44 张：`autosplice__58891__edited` hit=True bboxIoU=0.6630552546045504；`autosplice__42821__edited` hit=True bboxIoU=0.6753928440915584；`autosplice__54568__edited` hit=True bboxIoU=0.7039936577147954；`autosplice__60340__edited` hit=True bboxIoU=0.7632440033532546；`columbia__canonxt_kodakdcs330_sub_05__edited` hit=True bboxIoU=0.9730596938815537；`columbia__nikond70_kodakdcs330_sub_01__edited` hit=True bboxIoU=0.4985320342742812；`columbia__canong3_kodakdcs330_sub_02__edited` hit=True bboxIoU=0.9653178420582789；`columbia__canonxt_kodakdcs330_sub_20__edited` hit=True bboxIoU=0.9905362776025236；`columbia__canong3_canonxt_sub_25__edited` hit=True bboxIoU=0.9973118279569892；`eb_gen_037_sloth__edited` hit=True bboxIoU=0.7405433491686461；`eb_gen_083_wombat__edited` hit=True bboxIoU=0.9796961262946571；`autosplice__60137__edited` hit=True bboxIoU=0.9464550264550264；`autosplice__46937__edited` hit=True bboxIoU=0.3052714504978064；`autosplice__63062__edited` hit=True bboxIoU=0.874302526123567；`autosplice__41759__edited` hit=True bboxIoU=0.7915163577559398；`autosplice__64375__edited` hit=True bboxIoU=0.8480833842394624；`columbia__canonxt_kodakdcs330_sub_18__edited` hit=True bboxIoU=0.976873803655653；`columbia__canong3_kodakdcs330_sub_05__edited` hit=True bboxIoU=0.9799854077537891；`columbia__nikond70_canonxt_sub_06__edited` hit=True bboxIoU=0.4552980132450331；`columbia__canong3_canonxt_sub_08__edited` hit=True bboxIoU=0.9935183553869977；`columbia__canong3_kodakdcs330_sub_12__edited` hit=True bboxIoU=0.8309278350515464；`eb_gen_059_wombat__edited` hit=True bboxIoU=0.9182284980744544；`eb_gen_048_cat__edited` hit=True bboxIoU=0.10734279918864098；`eb_gen_017_letter_style_painting__edited` hit=True bboxIoU=0.975085064469914；`eb_gen_099_monkey__edited` hit=False bboxIoU=0.040215095225321885 …
- G_auto_deep 编辑图 final Tampered 33 张：`autosplice__58891__edited` hit=True bboxIoU=0.6630552546045504；`autosplice__42821__edited` hit=True bboxIoU=0.6753928440915584；`columbia__canonxt_kodakdcs330_sub_05__edited` hit=True bboxIoU=0.9730596938815537；`columbia__nikond70_kodakdcs330_sub_01__edited` hit=True bboxIoU=0.4985320342742812；`columbia__canong3_kodakdcs330_sub_02__edited` hit=True bboxIoU=0.9653178420582789；`columbia__canonxt_kodakdcs330_sub_20__edited` hit=True bboxIoU=0.9905362776025236；`columbia__canong3_canonxt_sub_25__edited` hit=True bboxIoU=0.9973118279569892；`eb_gen_044_letter_style_indoor__edited` hit=True bboxIoU=0.10167950683149855；`eb_gen_095_letter_style_outdoor__edited` hit=False bboxIoU=0.0；`eb_gen_037_sloth__edited` hit=True bboxIoU=0.7405433491686461；`eb_gen_083_wombat__edited` hit=True bboxIoU=0.9796961262946571；`autosplice__60137__edited` hit=True bboxIoU=0.36666666666666664；`autosplice__63062__edited` hit=True bboxIoU=0.41498930439937115；`autosplice__41759__edited` hit=True bboxIoU=0.7915163577559398；`autosplice__64375__edited` hit=True bboxIoU=0.1030082391262694；`columbia__canonxt_kodakdcs330_sub_18__edited` hit=True bboxIoU=0.976873803655653；`columbia__canong3_kodakdcs330_sub_05__edited` hit=True bboxIoU=0.9799854077537891；`columbia__canong3_canonxt_sub_08__edited` hit=True bboxIoU=0.9935183553869977；`columbia__canong3_kodakdcs330_sub_12__edited` hit=True bboxIoU=0.8309278350515464；`eb_gen_059_wombat__edited` hit=True bboxIoU=0.9182284980744544；`autosplice__69949__edited` hit=True bboxIoU=0.8599285645332561；`autosplice__47470__edited` hit=True bboxIoU=0.5717287882108737；`columbia__nikond70_canonxt_sub_07__edited` hit=True bboxIoU=0.8160539749119544；`columbia__canong3_kodakdcs330_sub_10__edited` hit=True bboxIoU=0.9715334712219758；`columbia__canong3_canonxt_sub_14__edited` hit=True bboxIoU=0.5259247027741083 …

## 3. 单专家分数案例

- PROBE 真图 FP（8）：autosplice__73034__authentic，autosplice__46937__authentic，columbia__canong3_kodakdcs330_sub_12__authentic，autosplice__47470__authentic，columbia__canong3_kodakdcs330_sub_10__authentic，autosplice__53270__authentic，columbia__canong3_nikond70_sub_14__authentic，columbia__canong3_nikond70_sub_29__authentic
- PROBE Fake 漏检（45）：mnw__Midjourney_v7__Midjourney_v7_15f391481c3f47c0bde5b27d6__q95，autosplice__58891__edited，columbia__canonxt_kodakdcs330_sub_05__edited，columbia__nikond70_kodakdcs330_sub_01__edited，columbia__canong3_kodakdcs330_sub_02__edited，columbia__canonxt_kodakdcs330_sub_20__edited，columbia__canong3_canonxt_sub_25__edited，eb_gen_083_wombat__original，eb_gen_083_wombat__edited，columbia__canonxt_kodakdcs330_sub_18__edited，columbia__canong3_kodakdcs330_sub_05__edited，columbia__nikond70_canonxt_sub_06__edited，columbia__canong3_canonxt_sub_08__edited，columbia__canong3_kodakdcs330_sub_12__edited，eb_gen_104_llama__original，eb_gen_017_letter_style_painting__original，eb_gen_099_monkey__original，eb_gen_048_cat__edited，eb_gen_099_monkey__edited，autosplice__41734__edited，autosplice__69949__edited，columbia__canong3_nikond70_sub_21__edited，columbia__nikond70_canonxt_sub_07__edited，columbia__canong3_kodakdcs330_sub_10__edited，columbia__canong3_canonxt_sub_14__edited，columbia__canong3_nikond70_sub_07__edited，eb_gen_019_letter_style_painting__original，eb_gen_111_sawfish__original，eb_gen_019_letter_style_painting__edited，eb_gen_057_ostrich__edited，eb_gen_111_sawfish__edited，mnw__Google_Imagen4__Google_Imagen4_96c580d3ccf940189173cd828__q95，autosplice__50998__edited，autosplice__71618__edited，autosplice__51191__edited，columbia__canonxt_kodakdcs330_sub_01__edited，columbia__nikond70_canonxt_sub_23__edited，columbia__canong3_nikond70_sub_29__edited，columbia__canong3_canonxt_sub_21__edited，columbia__canong3_nikond70_sub_14__edited，eb_gen_069_letter_style_outdoor__original，eb_gen_073_dog__original，eb_gen_069_letter_style_outdoor__edited，eb_gen_073_dog__edited，eb_gen_051_monkey__edited
- TruFor/PIM 均未定位命中的编辑图（3）：autosplice__41734__edited，autosplice__46873__edited，eb_gen_111_sawfish__edited
