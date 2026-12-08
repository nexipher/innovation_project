# 新版 Base 60 图总览（旧 Base → 新版 Base）

| 指标 | 旧 Base (41cb7b67) | 新版 Base |
|---|---:|---:|
| 总体判对 /60 | 53 | 39 |
| 准确率（弃权计分母） | 0.883 | 0.650 |
| 弃权 | 3 | 19 |
| 真图误报 /24 | 2 | 1 |
| 编辑局部 Tampered /18 | 9 | 10 |
| 未编辑局部误报 /42 | 6 | 2 |
| IoU mask-bbox (n=18) | 0.3519 | 0.3385 |
| IoU mask-pixel (n=18) | 0.3104 | 0.2853 |
| 专家调用总数 | 157 | 164 |
| 场均调用 | 2.620 | 2.730 |
| 端到端耗时 s | 6262.300 | 5219.700 |
| 平均每图 s | 104.370 | 86.990 |
| 整图字段==verdict | 60 | 60 |

## 各专家调用次数

| 专家 | 旧 Base | 新版 Base |
|---|---:|---:|
| probe | 58 | 58 |
| trufor | 60 | 60 |
| pim | 39 | 46 |
| 合计 | 157 | 164 |

## 五数据集

| 数据集 | 总体旧→新 | 弃权 | 真图误报 | 局部 Tampered | 局部误报 | IoU | probe/trufor/pim（旧→新） | 耗时 s |
|---|---|---:|---:|---:|---:|---:|---|---:|
| GenImage | 10/12→7/12 | 1→5 | 1/6→0/6 | 0/0→0/0 | 2/12→0/12 | —→— | 12/12/6→12/12/6 | 1166.5→1179.9 |
| MNW | 11/12→8/12 | 1→4 | 0/6→0/6 | 0/0→0/0 | 1/12→0/12 | —→— | 12/12/10→12/12/11 | 1621.8→1212.9 |
| AutoSplice | 9/12→6/12 | 1→4 | 1/6→1/6 | 0/6→2/6 | 0/6→1/6 | 0.0000→0.1430 | 12/12/6→12/12/10 | 966.7→957.5 |
| Columbia | 11/12→8/12 | 0→4 | 0/6→0/6 | 5/6→4/6 | 0/6→0/6 | 0.8160→0.6532 | 10/12/6→10/12/9 | 1053.3→772.6 |
| EditBench | 12/12→10/12 | 0→2 | 0/0→0/0 | 4/6→4/6 | 3/6→1/6 | 0.2397→0.2195 | 12/12/11→12/12/10 | 1453.9→1096.7 |

## 改判分类

- 改对: 0
- 改错: 1（autosplice__51724__authentic）
- 明确结论→弃权: 13（genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95, mnw__Real__DIV2K_valid_HR__0879__q95, columbia__canong3_kodakdcs330_sub_18__edited, genimage__SD14__977_sdv4_00143__q95, genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95, mnw__Real__DIV2K_valid_HR__0858__q95, mnw__Real__DIV2K_valid_HR__0824__q95, autosplice__41587__authentic, autosplice__55762__authentic, columbia__canonxt_kodakdcs330_sub_11__authentic, columbia__canong3_kodakdcs330_sub_04__authentic, eb_gen_016_letter_style_real__original, eb_gen_110_gecko__edited）
- 弃权→改对: 0
- 弃权→改错: 0
- 错误之间变化: 3（autosplice__67476__authentic, genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95, columbia__canong3_canonxt_sub_15__edited）
- 结论变化但仍正确: 0

逐条原文与调用见 `changes.md` / `cases.md`；逐图指标见 `per_image.json`、`per_image.csv` 与 `report.md`。
