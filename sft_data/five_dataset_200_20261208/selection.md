# Five-dataset 200 selection

Created: 2026-12-08T14:29:00
Seed: 20261208

## Counts

| dataset | n |
|---|---:|
| GenImage | 40 |
| MNW | 40 |
| AutoSplice | 40 |
| Columbia | 40 |
| EditBench | 40 |

## Truth composition

| class | n |
|---|---:|
| Real (overall) | 80 |
| Fake (overall) | 120 |
| whole-image generated | 80 |
| real-base edited | 40 |
| generated-base edited | 20 |

## Prior sources excluded

| dataset | excluded source units |
|---|---:|
| GenImage | 7677 |
| MNW | 103 |
| AutoSplice | 234 |
| Columbia | 37 |
| EditBench | 43 |

## Batch composition

| batch | GenImage | MNW | AutoSplice | Columbia | EditBench | total |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 10 | 10 | 10 | 10 | 10 | 50 |
| 2 | 10 | 10 | 10 | 10 | 10 | 50 |
| 3 | 10 | 10 | 10 | 10 | 10 | 50 |
| 4 | 10 | 10 | 10 | 10 | 10 | 50 |

## Samples

| batch | dataset | class | tier/group | sample | truth whole/local/overall |
|---:|---|---|---|---|---|
| 1 | GenImage | generated | ADM | `genimage__ADM__332_adm_153__q95` | AI-generated/Not tampered/Fake |
| 1 | GenImage | generated | BigGAN | `genimage__BigGAN__569_biggan_00074__q95` | AI-generated/Not tampered/Fake |
| 1 | GenImage | generated | Midjourney | `genimage__Midjourney__391_midjourney_198__q95` | AI-generated/Not tampered/Fake |
| 1 | GenImage | authentic | Real | `genimage__Real__07f7b8cb-4b6f-477a-a62a-15d34a044c0f__q95` | Real/Not tampered/Real |
| 1 | GenImage | authentic | Real | `genimage__Real__301c7f29-5c5a-47d4-9cb1-8edb4f70f44d__q95` | Real/Not tampered/Real |
| 1 | GenImage | authentic | Real | `genimage__Real__7c5a37fe-1d91-4365-afcf-40913ca44486__q95` | Real/Not tampered/Real |
| 1 | GenImage | authentic | Real | `genimage__Real__992df6fa-9b0d-4197-9a01-7664398e9d93__q95` | Real/Not tampered/Real |
| 1 | GenImage | authentic | Real | `genimage__Real__e98dcc72-e679-4a3b-a373-7ced47736201__q95` | Real/Not tampered/Real |
| 1 | GenImage | generated | SD15 | `genimage__SD15__146_sdv5_00020__q95` | AI-generated/Not tampered/Fake |
| 1 | GenImage | generated | VQDM | `genimage__VQDM__VQDM_1000_200_08_820_vqdm_00143__q95` | AI-generated/Not tampered/Fake |
| 1 | MNW | generated | Adobe_Firefly_v4 | `mnw__Adobe_Firefly_v4__Adobe_Firefly_4_17a46b4ac43f403f97196ca6c__q95` | AI-generated/Not tampered/Fake |
| 1 | MNW | generated | Adobe_Firefly_v4 | `mnw__Adobe_Firefly_v4__Adobe_Firefly_4_b7e52d8d733d48d0a261b49a5__q95` | AI-generated/Not tampered/Fake |
| 1 | MNW | generated | ByteDance_Seedream_v4 | `mnw__ByteDance_Seedream_v4__ByteDance_Seedream_v4_e5d219cf5b454ed69319ad9c6__q95` | AI-generated/Not tampered/Fake |
| 1 | MNW | authentic | DIV2K_valid_HR | `mnw__DIV2K_valid_HR__0826__q95` | Real/Not tampered/Real |
| 1 | MNW | authentic | DIV2K_valid_HR | `mnw__DIV2K_valid_HR__0829__q95` | Real/Not tampered/Real |
| 1 | MNW | authentic | DIV2K_valid_HR | `mnw__DIV2K_valid_HR__0861__q95` | Real/Not tampered/Real |
| 1 | MNW | authentic | DIV2K_valid_HR | `mnw__DIV2K_valid_HR__0884__q95` | Real/Not tampered/Real |
| 1 | MNW | authentic | DIV2K_valid_HR | `mnw__DIV2K_valid_HR__0890__q95` | Real/Not tampered/Real |
| 1 | MNW | generated | Google_Imagen4 | `mnw__Google_Imagen4__Google_Imagen4_9867fd2bf7c6407ab1ff6172c__q95` | AI-generated/Not tampered/Fake |
| 1 | MNW | generated | Midjourney_v7 | `mnw__Midjourney_v7__Midjourney_v7_15f391481c3f47c0bde5b27d6__q95` | AI-generated/Not tampered/Fake |
| 1 | AutoSplice | authentic | subtle | `autosplice__58891__authentic` | Real/Not tampered/Real |
| 1 | AutoSplice | authentic | subtle | `autosplice__73034__authentic` | Real/Not tampered/Real |
| 1 | AutoSplice | authentic | mid | `autosplice__42821__authentic` | Real/Not tampered/Real |
| 1 | AutoSplice | authentic | mid | `autosplice__54568__authentic` | Real/Not tampered/Real |
| 1 | AutoSplice | authentic | obvious | `autosplice__60340__authentic` | Real/Not tampered/Real |
| 1 | AutoSplice | edited | subtle | `autosplice__58891__edited` | Real/Tampered/Fake |
| 1 | AutoSplice | edited | subtle | `autosplice__73034__edited` | Real/Tampered/Fake |
| 1 | AutoSplice | edited | mid | `autosplice__42821__edited` | Real/Tampered/Fake |
| 1 | AutoSplice | edited | mid | `autosplice__54568__edited` | Real/Tampered/Fake |
| 1 | AutoSplice | edited | obvious | `autosplice__60340__edited` | Real/Tampered/Fake |
| 1 | Columbia | authentic | authentic | `columbia__canong3_canonxt_sub_25__authentic` | Real/Not tampered/Real |
| 1 | Columbia | authentic | authentic | `columbia__canong3_kodakdcs330_sub_02__authentic` | Real/Not tampered/Real |
| 1 | Columbia | authentic | authentic | `columbia__canonxt_kodakdcs330_sub_05__authentic` | Real/Not tampered/Real |
| 1 | Columbia | authentic | authentic | `columbia__canonxt_kodakdcs330_sub_20__authentic` | Real/Not tampered/Real |
| 1 | Columbia | authentic | authentic | `columbia__nikond70_kodakdcs330_sub_01__authentic` | Real/Not tampered/Real |
| 1 | Columbia | edited | subtle | `columbia__canonxt_kodakdcs330_sub_05__edited` | Real/Tampered/Fake |
| 1 | Columbia | edited | subtle | `columbia__nikond70_kodakdcs330_sub_01__edited` | Real/Tampered/Fake |
| 1 | Columbia | edited | mid | `columbia__canong3_kodakdcs330_sub_02__edited` | Real/Tampered/Fake |
| 1 | Columbia | edited | mid | `columbia__canonxt_kodakdcs330_sub_20__edited` | Real/Tampered/Fake |
| 1 | Columbia | edited | obvious | `columbia__canong3_canonxt_sub_25__edited` | Real/Tampered/Fake |
| 1 | EditBench | generated_base | subtle | `eb_gen_044_letter_style_indoor__original` | AI-generated/Not tampered/Fake |
| 1 | EditBench | generated_base | subtle | `eb_gen_095_letter_style_outdoor__original` | AI-generated/Not tampered/Fake |
| 1 | EditBench | generated_base | mid | `eb_gen_037_sloth__original` | AI-generated/Not tampered/Fake |
| 1 | EditBench | generated_base | mid | `eb_gen_083_wombat__original` | AI-generated/Not tampered/Fake |
| 1 | EditBench | generated_base | obvious | `eb_gen_098_bird__original` | AI-generated/Not tampered/Fake |
| 1 | EditBench | edited | subtle | `eb_gen_044_letter_style_indoor__edited` | AI-generated/Tampered/Fake |
| 1 | EditBench | edited | subtle | `eb_gen_095_letter_style_outdoor__edited` | AI-generated/Tampered/Fake |
| 1 | EditBench | edited | mid | `eb_gen_037_sloth__edited` | AI-generated/Tampered/Fake |
| 1 | EditBench | edited | mid | `eb_gen_083_wombat__edited` | AI-generated/Tampered/Fake |
| 1 | EditBench | edited | obvious | `eb_gen_098_bird__edited` | AI-generated/Tampered/Fake |
| 2 | GenImage | generated | ADM | `genimage__ADM__474_adm_91__q95` | AI-generated/Not tampered/Fake |
| 2 | GenImage | generated | Glide | `genimage__Glide__GLIDE_1000_200_01_141_glide_00127__q95` | AI-generated/Not tampered/Fake |
| 2 | GenImage | generated | Midjourney | `genimage__Midjourney__923_midjourney_100__q95` | AI-generated/Not tampered/Fake |
| 2 | GenImage | authentic | Real | `genimage__Real__0da856c2-7633-417a-894b-bf708ede5624__q95` | Real/Not tampered/Real |
| 2 | GenImage | authentic | Real | `genimage__Real__494976e3-50bb-4869-8dc7-929a680e5a0d__q95` | Real/Not tampered/Real |
| 2 | GenImage | authentic | Real | `genimage__Real__80f213db-3f88-4804-9493-6b862a52278a__q95` | Real/Not tampered/Real |
| 2 | GenImage | authentic | Real | `genimage__Real__9a19d062-2f85-4e95-847d-41a66d2c6db1__q95` | Real/Not tampered/Real |
| 2 | GenImage | authentic | Real | `genimage__Real__f2d0301f-130a-496e-9510-4193b1d699ba__q95` | Real/Not tampered/Real |
| 2 | GenImage | generated | SD15 | `genimage__SD15__173_sdv5_00027__q95` | AI-generated/Not tampered/Fake |
| 2 | GenImage | generated | Wukong | `genimage__Wukong__345_wukong_image128__q95` | AI-generated/Not tampered/Fake |
| 2 | MNW | generated | Adobe_Firefly_v4 | `mnw__Adobe_Firefly_v4__Adobe_Firefly_4_decaaf99b2954e1f8564e90c4__q95` | AI-generated/Not tampered/Fake |
| 2 | MNW | generated | ByteDance_Seedream_v4 | `mnw__ByteDance_Seedream_v4__ByteDance_Seedream_v4_4929d3fe02d842e0928e30014__q95` | AI-generated/Not tampered/Fake |
| 2 | MNW | generated | ByteDance_Seedream_v4 | `mnw__ByteDance_Seedream_v4__ByteDance_Seedream_v4_5031423831f141708a19c9aac__q95` | AI-generated/Not tampered/Fake |
| 2 | MNW | authentic | DIV2K_valid_HR | `mnw__DIV2K_valid_HR__0802__q95` | Real/Not tampered/Real |
| 2 | MNW | authentic | DIV2K_valid_HR | `mnw__DIV2K_valid_HR__0805__q95` | Real/Not tampered/Real |
| 2 | MNW | authentic | DIV2K_valid_HR | `mnw__DIV2K_valid_HR__0818__q95` | Real/Not tampered/Real |
| 2 | MNW | authentic | DIV2K_valid_HR | `mnw__DIV2K_valid_HR__0889__q95` | Real/Not tampered/Real |
| 2 | MNW | authentic | DIV2K_valid_HR | `mnw__DIV2K_valid_HR__0896__q95` | Real/Not tampered/Real |
| 2 | MNW | generated | Google_Imagen4 | `mnw__Google_Imagen4__Google_Imagen4_12e6c9f339944aa48f70c0b0d__q95` | AI-generated/Not tampered/Fake |
| 2 | MNW | generated | Midjourney_v7 | `mnw__Midjourney_v7__Midjourney_v7_ac313956728b40f0ba96bda05__q95` | AI-generated/Not tampered/Fake |
| 2 | AutoSplice | authentic | subtle | `autosplice__60137__authentic` | Real/Not tampered/Real |
| 2 | AutoSplice | authentic | mid | `autosplice__46937__authentic` | Real/Not tampered/Real |
| 2 | AutoSplice | authentic | mid | `autosplice__63062__authentic` | Real/Not tampered/Real |
| 2 | AutoSplice | authentic | obvious | `autosplice__41759__authentic` | Real/Not tampered/Real |
| 2 | AutoSplice | authentic | obvious | `autosplice__64375__authentic` | Real/Not tampered/Real |
| 2 | AutoSplice | edited | subtle | `autosplice__60137__edited` | Real/Tampered/Fake |
| 2 | AutoSplice | edited | mid | `autosplice__46937__edited` | Real/Tampered/Fake |
| 2 | AutoSplice | edited | mid | `autosplice__63062__edited` | Real/Tampered/Fake |
| 2 | AutoSplice | edited | obvious | `autosplice__41759__edited` | Real/Tampered/Fake |
| 2 | AutoSplice | edited | obvious | `autosplice__64375__edited` | Real/Tampered/Fake |
| 2 | Columbia | authentic | authentic | `columbia__canong3_canonxt_sub_08__authentic` | Real/Not tampered/Real |
| 2 | Columbia | authentic | authentic | `columbia__canong3_kodakdcs330_sub_05__authentic` | Real/Not tampered/Real |
| 2 | Columbia | authentic | authentic | `columbia__canong3_kodakdcs330_sub_12__authentic` | Real/Not tampered/Real |
| 2 | Columbia | authentic | authentic | `columbia__canonxt_kodakdcs330_sub_18__authentic` | Real/Not tampered/Real |
| 2 | Columbia | authentic | authentic | `columbia__nikond70_canonxt_sub_06__authentic` | Real/Not tampered/Real |
| 2 | Columbia | edited | subtle | `columbia__canonxt_kodakdcs330_sub_18__edited` | Real/Tampered/Fake |
| 2 | Columbia | edited | mid | `columbia__canong3_kodakdcs330_sub_05__edited` | Real/Tampered/Fake |
| 2 | Columbia | edited | mid | `columbia__nikond70_canonxt_sub_06__edited` | Real/Tampered/Fake |
| 2 | Columbia | edited | obvious | `columbia__canong3_canonxt_sub_08__edited` | Real/Tampered/Fake |
| 2 | Columbia | edited | obvious | `columbia__canong3_kodakdcs330_sub_12__edited` | Real/Tampered/Fake |
| 2 | EditBench | generated_base | subtle | `eb_gen_059_wombat__original` | AI-generated/Not tampered/Fake |
| 2 | EditBench | generated_base | mid | `eb_gen_048_cat__original` | AI-generated/Not tampered/Fake |
| 2 | EditBench | generated_base | mid | `eb_gen_104_llama__original` | AI-generated/Not tampered/Fake |
| 2 | EditBench | generated_base | obvious | `eb_gen_017_letter_style_painting__original` | AI-generated/Not tampered/Fake |
| 2 | EditBench | generated_base | obvious | `eb_gen_099_monkey__original` | AI-generated/Not tampered/Fake |
| 2 | EditBench | edited | subtle | `eb_gen_059_wombat__edited` | AI-generated/Tampered/Fake |
| 2 | EditBench | edited | mid | `eb_gen_048_cat__edited` | AI-generated/Tampered/Fake |
| 2 | EditBench | edited | mid | `eb_gen_104_llama__edited` | AI-generated/Tampered/Fake |
| 2 | EditBench | edited | obvious | `eb_gen_017_letter_style_painting__edited` | AI-generated/Tampered/Fake |
| 2 | EditBench | edited | obvious | `eb_gen_099_monkey__edited` | AI-generated/Tampered/Fake |
| 3 | GenImage | generated | ADM | `genimage__ADM__624_adm_7__q95` | AI-generated/Not tampered/Fake |
| 3 | GenImage | generated | Glide | `genimage__Glide__GLIDE_1000_200_05_553_glide_00143__q95` | AI-generated/Not tampered/Fake |
| 3 | GenImage | authentic | Real | `genimage__Real__1309de72-d92d-4106-bce0-e833a411f3fa__q95` | Real/Not tampered/Real |
| 3 | GenImage | authentic | Real | `genimage__Real__5a2c0294-c949-42c6-9411-6719ed67a6b6__q95` | Real/Not tampered/Real |
| 3 | GenImage | authentic | Real | `genimage__Real__83014981-96c4-4799-a074-22552aff84e3__q95` | Real/Not tampered/Real |
| 3 | GenImage | authentic | Real | `genimage__Real__c1fd7045-df08-401c-826d-0d3705a2bec6__q95` | Real/Not tampered/Real |
| 3 | GenImage | authentic | Real | `genimage__Real__f546cbe0-0c10-4be9-825b-bc398b8dfb6d__q95` | Real/Not tampered/Real |
| 3 | GenImage | generated | SD14 | `genimage__SD14__556_sdv4_00143__q95` | AI-generated/Not tampered/Fake |
| 3 | GenImage | generated | SD15 | `genimage__SD15__178_sdv5_00009__q95` | AI-generated/Not tampered/Fake |
| 3 | GenImage | generated | Wukong | `genimage__Wukong__42_wukong_image88__q95` | AI-generated/Not tampered/Fake |
| 3 | MNW | generated | Adobe_Firefly_v4 | `mnw__Adobe_Firefly_v4__Adobe_Firefly_4_bf546577a18c456e881214037__q95` | AI-generated/Not tampered/Fake |
| 3 | MNW | generated | ByteDance_Seedream_v4 | `mnw__ByteDance_Seedream_v4__ByteDance_Seedream_v4_9d7d03e813a8408fb3aacd65b__q95` | AI-generated/Not tampered/Fake |
| 3 | MNW | authentic | DIV2K_valid_HR | `mnw__DIV2K_valid_HR__0803__q95` | Real/Not tampered/Real |
| 3 | MNW | authentic | DIV2K_valid_HR | `mnw__DIV2K_valid_HR__0828__q95` | Real/Not tampered/Real |
| 3 | MNW | authentic | DIV2K_valid_HR | `mnw__DIV2K_valid_HR__0845__q95` | Real/Not tampered/Real |
| 3 | MNW | authentic | DIV2K_valid_HR | `mnw__DIV2K_valid_HR__0851__q95` | Real/Not tampered/Real |
| 3 | MNW | authentic | DIV2K_valid_HR | `mnw__DIV2K_valid_HR__0899__q95` | Real/Not tampered/Real |
| 3 | MNW | generated | Google_Imagen4 | `mnw__Google_Imagen4__Google_Imagen4_71976a05222e4b96a8961153e__q95` | AI-generated/Not tampered/Fake |
| 3 | MNW | generated | Google_Imagen4 | `mnw__Google_Imagen4__Google_Imagen4_99c0c94231fa49e5b5f58c801__q95` | AI-generated/Not tampered/Fake |
| 3 | MNW | generated | Midjourney_v7 | `mnw__Midjourney_v7__Midjourney_v7_54469c21a19c4d109b046a6e8__q95` | AI-generated/Not tampered/Fake |
| 3 | AutoSplice | authentic | subtle | `autosplice__41734__authentic` | Real/Not tampered/Real |
| 3 | AutoSplice | authentic | subtle | `autosplice__69949__authentic` | Real/Not tampered/Real |
| 3 | AutoSplice | authentic | mid | `autosplice__47470__authentic` | Real/Not tampered/Real |
| 3 | AutoSplice | authentic | obvious | `autosplice__46873__authentic` | Real/Not tampered/Real |
| 3 | AutoSplice | authentic | obvious | `autosplice__64593__authentic` | Real/Not tampered/Real |
| 3 | AutoSplice | edited | subtle | `autosplice__41734__edited` | Real/Tampered/Fake |
| 3 | AutoSplice | edited | subtle | `autosplice__69949__edited` | Real/Tampered/Fake |
| 3 | AutoSplice | edited | mid | `autosplice__47470__edited` | Real/Tampered/Fake |
| 3 | AutoSplice | edited | obvious | `autosplice__46873__edited` | Real/Tampered/Fake |
| 3 | AutoSplice | edited | obvious | `autosplice__64593__edited` | Real/Tampered/Fake |
| 3 | Columbia | authentic | authentic | `columbia__canong3_canonxt_sub_14__authentic` | Real/Not tampered/Real |
| 3 | Columbia | authentic | authentic | `columbia__canong3_kodakdcs330_sub_10__authentic` | Real/Not tampered/Real |
| 3 | Columbia | authentic | authentic | `columbia__canong3_nikond70_sub_07__authentic` | Real/Not tampered/Real |
| 3 | Columbia | authentic | authentic | `columbia__canong3_nikond70_sub_21__authentic` | Real/Not tampered/Real |
| 3 | Columbia | authentic | authentic | `columbia__nikond70_canonxt_sub_07__authentic` | Real/Not tampered/Real |
| 3 | Columbia | edited | subtle | `columbia__canong3_nikond70_sub_21__edited` | Real/Tampered/Fake |
| 3 | Columbia | edited | subtle | `columbia__nikond70_canonxt_sub_07__edited` | Real/Tampered/Fake |
| 3 | Columbia | edited | mid | `columbia__canong3_kodakdcs330_sub_10__edited` | Real/Tampered/Fake |
| 3 | Columbia | edited | obvious | `columbia__canong3_canonxt_sub_14__edited` | Real/Tampered/Fake |
| 3 | Columbia | edited | obvious | `columbia__canong3_nikond70_sub_07__edited` | Real/Tampered/Fake |
| 3 | EditBench | generated_base | subtle | `eb_gen_019_letter_style_painting__original` | AI-generated/Not tampered/Fake |
| 3 | EditBench | generated_base | subtle | `eb_gen_068_letter_style_indoor__original` | AI-generated/Not tampered/Fake |
| 3 | EditBench | generated_base | mid | `eb_gen_057_ostrich__original` | AI-generated/Not tampered/Fake |
| 3 | EditBench | generated_base | obvious | `eb_gen_018_letter_style_real__original` | AI-generated/Not tampered/Fake |
| 3 | EditBench | generated_base | obvious | `eb_gen_111_sawfish__original` | AI-generated/Not tampered/Fake |
| 3 | EditBench | edited | subtle | `eb_gen_019_letter_style_painting__edited` | AI-generated/Tampered/Fake |
| 3 | EditBench | edited | subtle | `eb_gen_068_letter_style_indoor__edited` | AI-generated/Tampered/Fake |
| 3 | EditBench | edited | mid | `eb_gen_057_ostrich__edited` | AI-generated/Tampered/Fake |
| 3 | EditBench | edited | obvious | `eb_gen_018_letter_style_real__edited` | AI-generated/Tampered/Fake |
| 3 | EditBench | edited | obvious | `eb_gen_111_sawfish__edited` | AI-generated/Tampered/Fake |
| 4 | GenImage | generated | BigGAN | `genimage__BigGAN__276_biggan_00035__q95` | AI-generated/Not tampered/Fake |
| 4 | GenImage | generated | Midjourney | `genimage__Midjourney__284_midjourney_198__q95` | AI-generated/Not tampered/Fake |
| 4 | GenImage | authentic | Real | `genimage__Real__1aba29a7-9bbc-487c-b23e-51d19a7f21e9__q95` | Real/Not tampered/Real |
| 4 | GenImage | authentic | Real | `genimage__Real__6ab3091c-aee2-4b9b-a63e-84bdbe462b8c__q95` | Real/Not tampered/Real |
| 4 | GenImage | authentic | Real | `genimage__Real__86f94718-3e9c-43d9-81f0-4f62cd605085__q95` | Real/Not tampered/Real |
| 4 | GenImage | authentic | Real | `genimage__Real__da485c28-1ae9-4451-8e82-1ff09600cc5e__q95` | Real/Not tampered/Real |
| 4 | GenImage | authentic | Real | `genimage__Real__fd7c1601-588b-41b0-9f30-02ece894fae2__q95` | Real/Not tampered/Real |
| 4 | GenImage | generated | SD14 | `genimage__SD14__736_sdv4_00035__q95` | AI-generated/Not tampered/Fake |
| 4 | GenImage | generated | VQDM | `genimage__VQDM__VQDM_1000_200_04_495_vqdm_00020__q95` | AI-generated/Not tampered/Fake |
| 4 | GenImage | generated | Wukong | `genimage__Wukong__901_wukong_image198__q95` | AI-generated/Not tampered/Fake |
| 4 | MNW | generated | Adobe_Firefly_v4 | `mnw__Adobe_Firefly_v4__Adobe_Firefly_4_a103086e1968425c9d17addc6__q95` | AI-generated/Not tampered/Fake |
| 4 | MNW | generated | ByteDance_Seedream_v4 | `mnw__ByteDance_Seedream_v4__ByteDance_Seedream_v4_1f7c1fdf6f1e4471b921ea5f0__q95` | AI-generated/Not tampered/Fake |
| 4 | MNW | authentic | DIV2K_valid_HR | `mnw__DIV2K_valid_HR__0806__q95` | Real/Not tampered/Real |
| 4 | MNW | authentic | DIV2K_valid_HR | `mnw__DIV2K_valid_HR__0815__q95` | Real/Not tampered/Real |
| 4 | MNW | authentic | DIV2K_valid_HR | `mnw__DIV2K_valid_HR__0823__q95` | Real/Not tampered/Real |
| 4 | MNW | authentic | DIV2K_valid_HR | `mnw__DIV2K_valid_HR__0838__q95` | Real/Not tampered/Real |
| 4 | MNW | authentic | DIV2K_valid_HR | `mnw__DIV2K_valid_HR__0853__q95` | Real/Not tampered/Real |
| 4 | MNW | generated | Google_Imagen4 | `mnw__Google_Imagen4__Google_Imagen4_96c580d3ccf940189173cd828__q95` | AI-generated/Not tampered/Fake |
| 4 | MNW | generated | Midjourney_v7 | `mnw__Midjourney_v7__Midjourney_v7_a7e34b5b131144b6bd02ae7ea__q95` | AI-generated/Not tampered/Fake |
| 4 | MNW | generated | Midjourney_v7 | `mnw__Midjourney_v7__Midjourney_v7_e7b764cf0613430da46b5fdae__q95` | AI-generated/Not tampered/Fake |
| 4 | AutoSplice | authentic | subtle | `autosplice__50998__authentic` | Real/Not tampered/Real |
| 4 | AutoSplice | authentic | subtle | `autosplice__71618__authentic` | Real/Not tampered/Real |
| 4 | AutoSplice | authentic | mid | `autosplice__51191__authentic` | Real/Not tampered/Real |
| 4 | AutoSplice | authentic | obvious | `autosplice__53270__authentic` | Real/Not tampered/Real |
| 4 | AutoSplice | authentic | obvious | `autosplice__70144__authentic` | Real/Not tampered/Real |
| 4 | AutoSplice | edited | subtle | `autosplice__50998__edited` | Real/Tampered/Fake |
| 4 | AutoSplice | edited | subtle | `autosplice__71618__edited` | Real/Tampered/Fake |
| 4 | AutoSplice | edited | mid | `autosplice__51191__edited` | Real/Tampered/Fake |
| 4 | AutoSplice | edited | obvious | `autosplice__53270__edited` | Real/Tampered/Fake |
| 4 | AutoSplice | edited | obvious | `autosplice__70144__edited` | Real/Tampered/Fake |
| 4 | Columbia | authentic | authentic | `columbia__canong3_canonxt_sub_21__authentic` | Real/Not tampered/Real |
| 4 | Columbia | authentic | authentic | `columbia__canong3_nikond70_sub_14__authentic` | Real/Not tampered/Real |
| 4 | Columbia | authentic | authentic | `columbia__canong3_nikond70_sub_29__authentic` | Real/Not tampered/Real |
| 4 | Columbia | authentic | authentic | `columbia__canonxt_kodakdcs330_sub_01__authentic` | Real/Not tampered/Real |
| 4 | Columbia | authentic | authentic | `columbia__nikond70_canonxt_sub_23__authentic` | Real/Not tampered/Real |
| 4 | Columbia | edited | subtle | `columbia__canonxt_kodakdcs330_sub_01__edited` | Real/Tampered/Fake |
| 4 | Columbia | edited | subtle | `columbia__nikond70_canonxt_sub_23__edited` | Real/Tampered/Fake |
| 4 | Columbia | edited | mid | `columbia__canong3_nikond70_sub_29__edited` | Real/Tampered/Fake |
| 4 | Columbia | edited | obvious | `columbia__canong3_canonxt_sub_21__edited` | Real/Tampered/Fake |
| 4 | Columbia | edited | obvious | `columbia__canong3_nikond70_sub_14__edited` | Real/Tampered/Fake |
| 4 | EditBench | generated_base | subtle | `eb_gen_043_letter_style_painting__original` | AI-generated/Not tampered/Fake |
| 4 | EditBench | generated_base | subtle | `eb_gen_069_letter_style_outdoor__original` | AI-generated/Not tampered/Fake |
| 4 | EditBench | generated_base | mid | `eb_gen_073_dog__original` | AI-generated/Not tampered/Fake |
| 4 | EditBench | generated_base | obvious | `eb_gen_051_monkey__original` | AI-generated/Not tampered/Fake |
| 4 | EditBench | generated_base | obvious | `eb_gen_117_letter_style_outdoor__original` | AI-generated/Not tampered/Fake |
| 4 | EditBench | edited | subtle | `eb_gen_043_letter_style_painting__edited` | AI-generated/Tampered/Fake |
| 4 | EditBench | edited | subtle | `eb_gen_069_letter_style_outdoor__edited` | AI-generated/Tampered/Fake |
| 4 | EditBench | edited | mid | `eb_gen_073_dog__edited` | AI-generated/Tampered/Fake |
| 4 | EditBench | edited | obvious | `eb_gen_051_monkey__edited` | AI-generated/Tampered/Fake |
| 4 | EditBench | edited | obvious | `eb_gen_117_letter_style_outdoor__edited` | AI-generated/Tampered/Fake |

Masks and truth are offline only. GenImage/MNW Real are whole-image Real; AutoSplice/Columbia edited are real-base Tampered; EditBench original/edited are both overall Fake and differ only in local truth.
