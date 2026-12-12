# 60 图四臂评测：自主快判 / 自主深判 / 固定三专家 / 单专家

| 指标 | 自主快判 | 自主深判 | 固定三专家深判 |
|---|---:|---:|---:|
| 总体判对 /60 | 40 | 53 | 52 |
| 弃权 | 18 | 3 | 3 |
| 真图误报 /24 | 1 | 2 | 3 |
| 整图生成底图判 Fake /24 | 20 | 23 | 21 |
| 纯整图生成判 Fake /18 | 15 | 17 | 15 |
| 生成底图+编辑判 Fake /6 | 5 | 6 | 6 |
| 真实底图编辑判 Fake /12 | 11 | 10 | 11 |
| 编辑局部 Tampered /18 | 0 | 9 | 14 |
| 编辑局部 IoU（mask-bbox） | — | 0.352 | 0.542 |
| 未编辑局部误报 /42 | 0 | 6 | 10 |
| 专家调用总数 | 93 | 157 | 180 |
| 场均调用 | 1.550 | 2.620 | 3 |
| 端到端耗时 s | 1423.700 | 6262.300 | 3720.200 |
| 一次调用判对 | 30 | — | — |

> 整图生成底图 24 张 = 纯整图生成 18 张 + EditBench 生成底图后编辑 6 张；局部编辑 18 张 = 真实底图编辑 12 张 + EditBench 生成底图编辑 6 张。两个分组在 EditBench edited 上重叠。


## 五数据集总体判对

| 数据集 | 自主快判 | 自主深判 | 固定三专家 |
|---|---:|---:|---:|
| GenImage | 7/12 | 10/12 | 10/12 |
| MNW | 9/12 | 11/12 | 10/12 |
| AutoSplice | 7/12 | 9/12 | 10/12 |
| Columbia | 8/12 | 11/12 | 11/12 |
| EditBench | 9/12 | 12/12 | 11/12 |

## 单专家

- PROBE 阈值 0.5；整图生成底图 24 张均值 0.837、≥0.5 22/24；编辑 18 张均值 0.514、≥0.5 10/18；真图 24 张均值 0.122、≥0.5 3/24。整图生成与编辑两组在 EditBench edited 上重叠 6 张；PROBE 只测整图来源，不能检出真实底图上的局部编辑。
- TruFor：编辑局部 score≥0.5 12/18，map 候选框 IoU≥0.1 16/18，bbox IoU 均值 0.574、mask IoU 均值 0.513；未编辑 score≥0.5 误报 3/42（真图 2/24，未编辑生成图 1/18）。误报 ID：genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95, genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95, eb_gen_081_ostrich__original；score 漏检：autosplice__67476__edited, autosplice__51724__edited, eb_gen_045_letter_style_outdoor__edited, eb_gen_026_bird__edited, autosplice__63067__edited, columbia__canong3_canonxt_sub_15__edited。
- PIM：编辑 map 候选框 IoU≥0.1 14/18，bbox IoU 均值 0.515、mask IoU 均值 0.426，mask 内高响应均值 0.825；未编辑高响应面积均值 0.081（中位 0.032），≥1% 29/42，≥10% 9/42，真图均值 0.069，未编辑生成图均值 0.097。PIM 无图级分数，未编辑侧只报高响应面积，不按二分类误报统计；命中不足：eb_gen_045_letter_style_outdoor__edited, eb_gen_026_bird__edited, autosplice__55762__edited, columbia__canong3_canonxt_sub_15__edited。

## 局部对照（18 张有掩码编辑图）

| 方法 | 检出 | 平均 IoU(mask-bbox) | 说明 |
|---|---:|---:|---|
| 自主深判 | 9/18 | 0.352 | 模型输出的 suspicious_regions |
| 固定三专家深判 | 14/18 | 0.542 | 模型输出的 suspicious_regions |
| TruFor | 16/18 | 0.574 | map≥0.5 高响应 bbox；score≥0.5 另有 12/18 |
| PIM | 14/18 | 0.515 | map≥0.5 高响应 bbox；mask IoU 均值 0.426 |

## 逐图

| sample | dataset | truth | fast | auto | fixed | PROBE | TruFor | PIM high/IoU |
|---|---|---|---|---|---|---:|---:|---|
| `genimage__Midjourney__303_midjourney_198__q95` | GenImage | Fake/Not tampered | Fake | Fake/Not tampered | Fake/Tampered | 0.999782 | 0.022721 | 0.065/— |
| `genimage__Wukong__425_wukong_image188__q95` | GenImage | Fake/Not tampered | Fake | Fake/Not tampered | Fake/Uncertain | 0.999958 | 0.031467 | 0.022/— |
| `genimage__SD15__836_sdv5_00039__q95` | GenImage | Fake/Not tampered | Fake | Fake/Tampered | Fake/Uncertain | 0.999970 | 0.111649 | 0.001/— |
| `genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95` | GenImage | Real/Not tampered | Uncertain | Real/Uncertain | Real/Not tampered | 0.005335 | 0.436990 | 0.003/— |
| `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95` | GenImage | Real/Not tampered | Uncertain | Real/Not tampered | Fake/Tampered | 0.057179 | 0.634047 | 0.220/— |
| `genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95` | GenImage | Real/Not tampered | Real | Real/Not tampered | Real/Not tampered | 0.001954 | 0.537932 | 0.025/— |
| `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95` | MNW | Fake/Not tampered | Fake | Fake/Uncertain | Fake/Tampered | 0.889989 | 0.051515 | 0.057/— |
| `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95` | MNW | Fake/Not tampered | Fake | Fake/Uncertain | Uncertain/— | 0.995019 | 0.122371 | 0.062/— |
| `mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95` | MNW | Fake/Not tampered | Fake | Fake/Not tampered | Fake/Tampered | 0.997823 | 0.106323 | 0.129/— |
| `mnw__Real__DIV2K_valid_HR__0879__q95` | MNW | Real/Not tampered | Real | Real/Not tampered | Real/Not tampered | 0.006336 | 0.018266 | 0.002/— |
| `mnw__Real__DIV2K_valid_HR__0814__q95` | MNW | Real/Not tampered | Real | Real/Not tampered | Real/Not tampered | 0.004989 | 0.040081 | 0.028/— |
| `mnw__Real__DIV2K_valid_HR__0857__q95` | MNW | Real/Not tampered | Uncertain | Uncertain/Uncertain | Fake/Tampered | 0.568419 | 0.090283 | 0.020/— |
| `autosplice__44747__authentic` | AutoSplice | Real/Not tampered | Uncertain | Uncertain/Uncertain | Uncertain/Uncertain | 0.521387 | 0.227125 | 0.003/— |
| `autosplice__44747__edited` | AutoSplice | Fake/Tampered | Fake | Fake/Not tampered | Fake/Tampered | 0.960379 | 0.997311 | 0.023/0.804 |
| `autosplice__67476__authentic` | AutoSplice | Real/Not tampered | Fake | Fake/Uncertain | Fake/Not tampered | 0.843675 | 0.245305 | 0.120/— |
| `autosplice__67476__edited` | AutoSplice | Fake/Tampered | Fake | Fake/Uncertain | Fake/Tampered | 0.948519 | 0.405591 | 0.360/0.874 |
| `autosplice__51724__authentic` | AutoSplice | Real/Not tampered | Uncertain | Real/Uncertain | Real/Not tampered | 0.418369 | 0.238065 | 0.000/— |
| `autosplice__51724__edited` | AutoSplice | Fake/Tampered | Fake | Fake/Uncertain | Fake/Uncertain | 0.984201 | 0.180584 | 0.051/0.301 |
| `columbia__canonxt_kodakdcs330_sub_19__authentic` | Columbia | Real/Not tampered | Real | Real/Not tampered | Real/Not tampered | 0.005883 | 0.312365 | 0.227/— |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | Columbia | Fake/Tampered | Fake | Fake/Tampered | Fake/Tampered | 0.012288 | 0.999989 | 0.070/0.983 |
| `columbia__canong3_kodakdcs330_sub_18__authentic` | Columbia | Real/Not tampered | Uncertain | Real/Not tampered | Real/Not tampered | 0.000174 | 0.104566 | 0.048/— |
| `columbia__canong3_kodakdcs330_sub_18__edited` | Columbia | Fake/Tampered | Fake | Fake/Tampered | Fake/Tampered | 0.000047 | 0.997845 | 0.263/0.356 |
| `columbia__canong3_kodakdcs330_sub_13__authentic` | Columbia | Real/Not tampered | Real | Real/Not tampered | Real/Not tampered | 0.000505 | 0.219706 | 0.004/— |
| `columbia__canong3_kodakdcs330_sub_13__edited` | Columbia | Fake/Tampered | Fake | Fake/Tampered | Fake/Tampered | 0.000063 | 0.999390 | 0.490/0.809 |
| `eb_gen_045_letter_style_outdoor__original` | EditBench | Fake/Not tampered | Fake | Fake/Tampered | Fake/Not tampered | 0.935257 | 0.170968 | 0.008/— |
| `eb_gen_045_letter_style_outdoor__edited` | EditBench | Fake/Tampered | Fake | Fake/Uncertain | Fake/Not tampered | 0.926771 | 0.191116 | 0.045/0.088 |
| `eb_gen_026_bird__original` | EditBench | Fake/Not tampered | Fake | Fake/Uncertain | Fake/Tampered | 0.980495 | 0.211231 | 0.024/— |
| `eb_gen_026_bird__edited` | EditBench | Fake/Tampered | Fake | Fake/Tampered | Fake/Tampered | 0.984098 | 0.377142 | 0.005/0.036 |
| `eb_gen_024_cat__original` | EditBench | Fake/Not tampered | Uncertain | Fake/Tampered | Fake/Tampered | 0.754647 | 0.369151 | 0.003/— |
| `eb_gen_024_cat__edited` | EditBench | Fake/Tampered | Fake | Fake/Not tampered | Fake/Uncertain | 0.893823 | 0.500623 | 0.016/0.370 |
| `genimage__ADM__161_adm_85__q95` | GenImage | Fake/Not tampered | Fake | Fake/Not tampered | Fake/Uncertain | 0.973492 | 0.413370 | 0.793/— |
| `genimage__SD14__977_sdv4_00143__q95` | GenImage | Fake/Not tampered | Fake | Fake/Not tampered | Fake/Tampered | 0.999928 | 0.279011 | 0.000/— |
| `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95` | GenImage | Fake/Not tampered | Uncertain | Uncertain/Uncertain | Uncertain/Uncertain | 0.513233 | 0.141425 | 0.164/— |
| `genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95` | GenImage | Real/Not tampered | Uncertain | Real/Not tampered | Real/Not tampered | 0.000208 | 0.139287 | 0.036/— |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | GenImage | Real/Not tampered | Real | Fake/Tampered | Real/Not tampered | 0.001505 | 0.486399 | 0.004/— |
| `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95` | GenImage | Real/Not tampered | Uncertain | Real/Not tampered | Real/Not tampered | 0.421890 | 0.306250 | 0.148/— |
| `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95` | MNW | Fake/Not tampered | Fake | Fake/Uncertain | Fake/Not tampered | 0.710623 | 0.140542 | 0.036/— |
| `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95` | MNW | Fake/Not tampered | Fake | Fake/Uncertain | Fake/Uncertain | 0.999838 | 0.137915 | 0.026/— |
| `mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95` | MNW | Fake/Not tampered | Fake | Fake/Tampered | Fake/Tampered | 0.995991 | 0.144448 | 0.098/— |
| `mnw__Real__DIV2K_valid_HR__0858__q95` | MNW | Real/Not tampered | Real | Real/Not tampered | Real/Not tampered | 0.000321 | 0.094972 | 0.011/— |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | MNW | Real/Not tampered | Uncertain | Real/Not tampered | Real/Not tampered | 0.000425 | 0.015751 | 0.079/— |
| `mnw__Real__DIV2K_valid_HR__0808__q95` | MNW | Real/Not tampered | Uncertain | Real/Not tampered | Real/Not tampered | 0.000804 | 0.109319 | 0.007/— |
| `autosplice__41587__authentic` | AutoSplice | Real/Not tampered | Real | Real/Not tampered | Real/Not tampered | 0.001843 | 0.082200 | 0.000/— |
| `autosplice__41587__edited` | AutoSplice | Fake/Tampered | Fake | Real/Not tampered | Fake/Tampered | 0.002675 | 0.856424 | 0.047/0.614 |
| `autosplice__63067__authentic` | AutoSplice | Real/Not tampered | Uncertain | Real/Not tampered | Real/Not tampered | 0.006960 | 0.135378 | 0.447/— |
| `autosplice__63067__edited` | AutoSplice | Fake/Tampered | Fake | Fake/Uncertain | Fake/Tampered | 0.941915 | 0.278338 | 0.450/0.963 |
| `autosplice__55762__authentic` | AutoSplice | Real/Not tampered | Uncertain | Real/Not tampered | Real/Not tampered | 0.001551 | 0.182961 | 0.000/— |
| `autosplice__55762__edited` | AutoSplice | Fake/Tampered | Fake | Fake/Uncertain | Fake/Tampered | 0.999817 | 0.857823 | 0.009/0.015 |
| `columbia__canonxt_kodakdcs330_sub_11__authentic` | Columbia | Real/Not tampered | Uncertain | Real/Not tampered | Real/Not tampered | 0.055131 | 0.086211 | 0.070/— |
| `columbia__canonxt_kodakdcs330_sub_11__edited` | Columbia | Fake/Tampered | Fake | Fake/Tampered | Fake/Tampered | 0.000796 | 0.999988 | 0.071/0.937 |
| `columbia__canong3_kodakdcs330_sub_04__authentic` | Columbia | Real/Not tampered | Uncertain | Real/Not tampered | Real/Not tampered | 0.000433 | 0.482088 | 0.065/— |
| `columbia__canong3_kodakdcs330_sub_04__edited` | Columbia | Fake/Tampered | Fake | Fake/Tampered | Fake/Tampered | 0.000210 | 0.997643 | 0.278/0.979 |
| `columbia__canong3_canonxt_sub_15__authentic` | Columbia | Real/Not tampered | Real | Real/Not tampered | Real/Not tampered | 0.000406 | 0.274647 | 0.096/— |
| `columbia__canong3_canonxt_sub_15__edited` | Columbia | Fake/Tampered | Real | Real/Not tampered | Real/Not tampered | 0.000781 | 0.294841 | 0.032/0.084 |
| `eb_gen_081_ostrich__original` | EditBench | Fake/Not tampered | Fake | Fake/Not tampered | Fake/Tampered | 0.648348 | 0.870520 | 0.011/— |
| `eb_gen_081_ostrich__edited` | EditBench | Fake/Tampered | Fake | Fake/Tampered | Fake/Tampered | 0.645046 | 0.749075 | 0.065/0.179 |
| `eb_gen_016_letter_style_real__original` | EditBench | Fake/Not tampered | Uncertain | Fake/Tampered | Real/Not tampered | 0.335024 | 0.382195 | 0.057/— |
| `eb_gen_016_letter_style_real__edited` | EditBench | Fake/Tampered | Uncertain | Fake/Tampered | Fake/Tampered | 0.250332 | 0.799165 | 0.036/0.384 |
| `eb_gen_110_gecko__original` | EditBench | Fake/Not tampered | Fake | Fake/Uncertain | Fake/Uncertain | 0.967871 | 0.194207 | 0.187/— |
| `eb_gen_110_gecko__edited` | EditBench | Fake/Tampered | Fake | Fake/Tampered | Fake/Tampered | 0.692905 | 0.509136 | 0.026/0.487 |
