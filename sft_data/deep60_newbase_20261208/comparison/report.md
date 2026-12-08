# 60 图自主深判：旧版 Base (41cb7b67) vs 新版 Base (2f335740)

- baseline: `/root/autodl-tmp/innovation_project_sft_deep_evidence/sft_data/deep60_probe_bands_20261207`
- current: `/root/autodl-tmp/innovation_project_sft_deep_evidence/sft_data/deep60_newbase_20261208`

## 总览（弃权计 60 分母）

| 指标 | baseline | current |
|---|---:|---:|
| 总体判对 | 53 | 39 |
| 弃权 | 3 | 19 |
| 真图误报 /24 | 2 | 1 |
| 编辑局部 Tampered /18 | 9 | 10 |
| 未编辑局部误报 /42 | 6 | 2 |
| IoU mask-bbox (n=18) | 0.3519 | 0.3385 |
| IoU mask-pixel (n=18) | 0.3104 | 0.2853 |
| 专家调用 | 157 | 164 |
| 耗时 s | 6262.3 | 5219.7 |

## 五数据集

| 数据集 | 总体 baseline→current | 弃权 | 真图误报 | 局部 Tampered | 局部误报 | IoU | 调用 | 耗时 s |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| GenImage | 10/12→7/12 | 1→5 | 1/6→0/6 | 0/0→0/0 | 2/12→0/12 | —→— | 30→30 | 1166.5→1179.9 |
| MNW | 11/12→8/12 | 1→4 | 0/6→0/6 | 0/0→0/0 | 1/12→0/12 | —→— | 34→35 | 1621.8→1212.9 |
| AutoSplice | 9/12→6/12 | 1→4 | 1/6→1/6 | 0/6→2/6 | 0/6→1/6 | 0.000→0.143 | 30→34 | 966.7→957.5 |
| Columbia | 11/12→8/12 | 0→4 | 0/6→0/6 | 5/6→4/6 | 0/6→0/6 | 0.816→0.653 | 28→31 | 1053.3→772.6 |
| EditBench | 12/12→10/12 | 0→2 | 0/0→0/0 | 4/6→4/6 | 3/6→1/6 | 0.240→0.220 | 35→34 | 1453.9→1096.7 |

## 逐图

| sample | dataset | truth | base 总体/局部 | cur 总体/局部 | base IoU | cur IoU | PROBE | TruFor | 调用 |
|---|---|---|---|---|---:|---:|---:|---:|---:|
| `genimage__Midjourney__303_midjourney_198__q95` | GenImage | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | — | — | 0.999782 | 0.022721 | 3 |
| `genimage__Wukong__425_wukong_image188__q95` | GenImage | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | — | — | 0.999958 | 0.031467 | 2 |
| `genimage__SD15__836_sdv5_00039__q95` | GenImage | Fake/Not tampered | Fake/Tampered | Fake/Not tampered | — | — | 0.999970 | 0.111649 | 3 |
| `genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95` | GenImage | Real/Not tampered | Real/Uncertain | Real/Not tampered | — | — | 0.005335 | 0.436990 | 2 |
| `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95` | GenImage | Real/Not tampered | Real/Not tampered | Real/Not tampered | — | — | 0.057179 | 0.634047 | 2 |
| `genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95` | GenImage | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | — | — | 0.001954 | 0.537932 | 3 |
| `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95` | MNW | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | — | — | 0.889989 | 0.051515 | 3 |
| `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95` | MNW | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | — | — | 0.995019 | 0.122371 | 3 |
| `mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95` | MNW | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | — | — | 0.997823 | 0.106323 | 3 |
| `mnw__Real__DIV2K_valid_HR__0879__q95` | MNW | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | — | — | 0.006336 | 0.018266 | 3 |
| `mnw__Real__DIV2K_valid_HR__0814__q95` | MNW | Real/Not tampered | Real/Not tampered | Real/Not tampered | — | — | 0.004989 | 0.040081 | 3 |
| `mnw__Real__DIV2K_valid_HR__0857__q95` | MNW | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | — | — | 0.568419 | 0.090283 | 3 |
| `autosplice__44747__authentic` | AutoSplice | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | — | — | 0.521387 | 0.227125 | 3 |
| `autosplice__44747__edited` | AutoSplice | Fake/Tampered | Fake/Not tampered | Fake/Tampered | 0.000 | 0.817 | 0.960379 | 0.997311 | 3 |
| `autosplice__67476__authentic` | AutoSplice | Real/Not tampered | Fake/Uncertain | Uncertain/Uncertain | — | — | 0.843675 | 0.245305 | 3 |
| `autosplice__67476__edited` | AutoSplice | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | 0.000 | 0.000 | 0.948519 | 0.405591 | 3 |
| `autosplice__51724__authentic` | AutoSplice | Real/Not tampered | Real/Uncertain | Fake/Tampered | — | — | 0.418369 | 0.238065 | 2 |
| `autosplice__51724__edited` | AutoSplice | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | 0.000 | 0.000 | 0.984201 | 0.180584 | 3 |
| `columbia__canonxt_kodakdcs330_sub_19__authentic` | Columbia | Real/Not tampered | Real/Not tampered | Real/Not tampered | — | — | 0.005883 | 0.312365 | 3 |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | Columbia | Fake/Tampered | Fake/Tampered | Fake/Tampered | 0.992 | 0.992 | — | 0.999989 | 1 |
| `columbia__canong3_kodakdcs330_sub_18__authentic` | Columbia | Real/Not tampered | Real/Not tampered | Real/Not tampered | — | — | 0.000174 | 0.104566 | 2 |
| `columbia__canong3_kodakdcs330_sub_18__edited` | Columbia | Fake/Tampered | Fake/Tampered | Uncertain/Uncertain | 0.982 | 0.000 | 0.000047 | 0.997845 | 3 |
| `columbia__canong3_kodakdcs330_sub_13__authentic` | Columbia | Real/Not tampered | Real/Not tampered | Real/Not tampered | — | — | 0.000505 | 0.219706 | 3 |
| `columbia__canong3_kodakdcs330_sub_13__edited` | Columbia | Fake/Tampered | Fake/Tampered | Fake/Tampered | 0.984 | 0.992 | 0.000063 | 0.999390 | 3 |
| `eb_gen_045_letter_style_outdoor__original` | EditBench | Fake/Not tampered | Fake/Tampered | Fake/Not tampered | — | — | 0.935257 | 0.170968 | 3 |
| `eb_gen_045_letter_style_outdoor__edited` | EditBench | Fake/Tampered | Fake/Uncertain | Fake/Tampered | 0.000 | 0.000 | 0.926771 | 0.191116 | 3 |
| `eb_gen_026_bird__original` | EditBench | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | — | — | 0.980495 | 0.211231 | 3 |
| `eb_gen_026_bird__edited` | EditBench | Fake/Tampered | Fake/Tampered | Fake/Tampered | 0.570 | 0.570 | 0.984098 | 0.377142 | 3 |
| `eb_gen_024_cat__original` | EditBench | Fake/Not tampered | Fake/Tampered | Fake/Uncertain | — | — | 0.754647 | 0.369151 | 3 |
| `eb_gen_024_cat__edited` | EditBench | Fake/Tampered | Fake/Not tampered | Fake/Uncertain | 0.000 | 0.000 | 0.893823 | 0.500623 | 3 |
| `genimage__ADM__161_adm_85__q95` | GenImage | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | — | — | 0.973492 | 0.413370 | 2 |
| `genimage__SD14__977_sdv4_00143__q95` | GenImage | Fake/Not tampered | Fake/Not tampered | Uncertain/Uncertain | — | — | 0.999928 | 0.279011 | 3 |
| `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95` | GenImage | Fake/Not tampered | Uncertain/Uncertain | Uncertain/Not tampered | — | — | 0.513233 | 0.141425 | 2 |
| `genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95` | GenImage | Real/Not tampered | Real/Not tampered | Real/Not tampered | — | — | 0.000208 | 0.139287 | 3 |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | GenImage | Real/Not tampered | Fake/Tampered | Uncertain/Not tampered | — | — | 0.001505 | 0.486399 | 2 |
| `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95` | GenImage | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | — | — | 0.421890 | 0.306250 | 3 |
| `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95` | MNW | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | — | — | 0.710623 | 0.140542 | 3 |
| `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95` | MNW | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered | — | — | 0.999838 | 0.137915 | 2 |
| `mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95` | MNW | Fake/Not tampered | Fake/Tampered | Fake/Uncertain | — | — | 0.995991 | 0.144448 | 3 |
| `mnw__Real__DIV2K_valid_HR__0858__q95` | MNW | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | — | — | 0.000321 | 0.094972 | 3 |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | MNW | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | — | — | 0.000425 | 0.015751 | 3 |
| `mnw__Real__DIV2K_valid_HR__0808__q95` | MNW | Real/Not tampered | Real/Not tampered | Real/Not tampered | — | — | 0.000804 | 0.109319 | 3 |
| `autosplice__41587__authentic` | AutoSplice | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | — | — | 0.001843 | 0.082200 | 3 |
| `autosplice__41587__edited` | AutoSplice | Fake/Tampered | Real/Not tampered | Real/Not tampered | 0.000 | 0.000 | 0.002675 | 0.856424 | 3 |
| `autosplice__63067__authentic` | AutoSplice | Real/Not tampered | Real/Not tampered | Real/Not tampered | — | — | 0.006960 | 0.135378 | 3 |
| `autosplice__63067__edited` | AutoSplice | Fake/Tampered | Fake/Uncertain | Fake/Not tampered | 0.000 | 0.000 | 0.941915 | 0.278338 | 3 |
| `autosplice__55762__authentic` | AutoSplice | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | — | — | 0.001551 | 0.182961 | 3 |
| `autosplice__55762__edited` | AutoSplice | Fake/Tampered | Fake/Uncertain | Fake/Tampered | 0.000 | 0.041 | 0.999817 | 0.857823 | 2 |
| `columbia__canonxt_kodakdcs330_sub_11__authentic` | Columbia | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | — | — | 0.055131 | 0.086211 | 3 |
| `columbia__canonxt_kodakdcs330_sub_11__edited` | Columbia | Fake/Tampered | Fake/Tampered | Fake/Tampered | 0.957 | 0.957 | — | 0.999988 | 1 |
| `columbia__canong3_kodakdcs330_sub_04__authentic` | Columbia | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | — | — | 0.000433 | 0.482088 | 3 |
| `columbia__canong3_kodakdcs330_sub_04__edited` | Columbia | Fake/Tampered | Fake/Tampered | Fake/Tampered | 0.981 | 0.979 | 0.000210 | 0.997643 | 3 |
| `columbia__canong3_canonxt_sub_15__authentic` | Columbia | Real/Not tampered | Real/Not tampered | Real/Not tampered | — | — | 0.000406 | 0.274647 | 3 |
| `columbia__canong3_canonxt_sub_15__edited` | Columbia | Fake/Tampered | Real/Not tampered | Uncertain/Uncertain | 0.000 | 0.000 | 0.000781 | 0.294841 | 3 |
| `eb_gen_081_ostrich__original` | EditBench | Fake/Not tampered | Fake/Not tampered | Fake/Tampered | — | — | 0.648348 | 0.870520 | 3 |
| `eb_gen_081_ostrich__edited` | EditBench | Fake/Tampered | Fake/Tampered | Fake/Tampered | 0.576 | 0.649 | 0.645046 | 0.749075 | 3 |
| `eb_gen_016_letter_style_real__original` | EditBench | Fake/Not tampered | Fake/Tampered | Uncertain/Uncertain | — | — | 0.335024 | 0.382195 | 3 |
| `eb_gen_016_letter_style_real__edited` | EditBench | Fake/Tampered | Fake/Tampered | Fake/Tampered | 0.109 | 0.098 | 0.250332 | 0.799165 | 2 |
| `eb_gen_110_gecko__original` | EditBench | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered | — | — | 0.967871 | 0.194207 | 2 |
| `eb_gen_110_gecko__edited` | EditBench | Fake/Tampered | Fake/Tampered | Uncertain/Uncertain | 0.183 | 0.000 | 0.692905 | 0.509136 | 3 |

## 改判与错例

### 总体改判（17）

- `genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95`
- `mnw__Real__DIV2K_valid_HR__0879__q95`
- `autosplice__67476__authentic`
- `autosplice__51724__authentic`
- `columbia__canong3_kodakdcs330_sub_18__edited`
- `genimage__SD14__977_sdv4_00143__q95`
- `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`
- `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95`
- `mnw__Real__DIV2K_valid_HR__0858__q95`
- `mnw__Real__DIV2K_valid_HR__0824__q95`
- `autosplice__41587__authentic`
- `autosplice__55762__authentic`
- `columbia__canonxt_kodakdcs330_sub_11__authentic`
- `columbia__canong3_kodakdcs330_sub_04__authentic`
- `columbia__canong3_canonxt_sub_15__edited`
- `eb_gen_016_letter_style_real__original`
- `eb_gen_110_gecko__edited`

### 局部改判（33）

- `genimage__Midjourney__303_midjourney_198__q95`
- `genimage__SD15__836_sdv5_00039__q95`
- `genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95`
- `genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95`
- `mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95`
- `mnw__Real__DIV2K_valid_HR__0879__q95`
- `autosplice__44747__edited`
- `autosplice__51724__authentic`
- `columbia__canong3_kodakdcs330_sub_18__edited`
- `eb_gen_045_letter_style_outdoor__original`
- `eb_gen_045_letter_style_outdoor__edited`
- `eb_gen_024_cat__original`
- `eb_gen_024_cat__edited`
- `genimage__ADM__161_adm_85__q95`
- `genimage__SD14__977_sdv4_00143__q95`
- `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95`
- `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`
- `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95`
- `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95`
- `mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95`
- `mnw__Real__DIV2K_valid_HR__0858__q95`
- `mnw__Real__DIV2K_valid_HR__0824__q95`
- `autosplice__41587__authentic`
- `autosplice__63067__edited`
- `autosplice__55762__authentic`
- `autosplice__55762__edited`
- `columbia__canonxt_kodakdcs330_sub_11__authentic`
- `columbia__canong3_kodakdcs330_sub_04__authentic`
- `columbia__canong3_canonxt_sub_15__edited`
- `eb_gen_081_ostrich__original`
- `eb_gen_016_letter_style_real__original`
- `eb_gen_110_gecko__original`
- `eb_gen_110_gecko__edited`

### 当前弃权（19）

- `genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95`
- `mnw__Real__DIV2K_valid_HR__0879__q95`
- `mnw__Real__DIV2K_valid_HR__0857__q95`
- `autosplice__44747__authentic`
- `autosplice__67476__authentic`
- `columbia__canong3_kodakdcs330_sub_18__edited`
- `genimage__SD14__977_sdv4_00143__q95`
- `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95`
- `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`
- `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95`
- `mnw__Real__DIV2K_valid_HR__0858__q95`
- `mnw__Real__DIV2K_valid_HR__0824__q95`
- `autosplice__41587__authentic`
- `autosplice__55762__authentic`
- `columbia__canonxt_kodakdcs330_sub_11__authentic`
- `columbia__canong3_kodakdcs330_sub_04__authentic`
- `columbia__canong3_canonxt_sub_15__edited`
- `eb_gen_016_letter_style_real__original`
- `eb_gen_110_gecko__edited`

### 当前真图误报（1）

- `autosplice__51724__authentic`

### 当前未编辑局部误报（2）

- `autosplice__51724__authentic`
- `eb_gen_081_ostrich__original`

### 当前编辑局部漏检（8）

- `autosplice__67476__edited`
- `autosplice__51724__edited`
- `columbia__canong3_kodakdcs330_sub_18__edited`
- `eb_gen_024_cat__edited`
- `autosplice__41587__edited`
- `autosplice__63067__edited`
- `columbia__canong3_canonxt_sub_15__edited`
- `eb_gen_110_gecko__edited`

### LAST CHECK 改判（14）

- `genimage__Wukong__425_wukong_image188__q95`
- `autosplice__44747__edited`
- `eb_gen_045_letter_style_outdoor__original`
- `eb_gen_045_letter_style_outdoor__edited`
- `eb_gen_026_bird__edited`
- `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95`
- `genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95`
- `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`
- `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95`
- `autosplice__55762__edited`
- `columbia__canong3_kodakdcs330_sub_04__edited`
- `eb_gen_081_ostrich__original`
- `eb_gen_081_ostrich__edited`
- `eb_gen_110_gecko__original`

