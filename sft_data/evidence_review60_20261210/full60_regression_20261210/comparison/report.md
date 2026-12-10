# 深判局部采纳：60 图对照

| 指标 | §14.113.1 | 本轮 |
|---|---:|---:|
| 总体判对 /60 | 51 | 48 |
| 弃权 | 5 | 7 |
| 真图误报 /24 | 2 | 3 |
| Fake 检出 /36 | 32 | 30 |
| 局部 Tampered /18 | 11 | 10 |
| 局部弃权 /18 | 1 | 5 |
| 局部误报 /42 | 2 | 4 |
| 定位 IoU | 0.4331 | 0.4719 |
| 专家调用 | 127 | 132 |
| 一次调用判对 | 2 | 1 |

## 逐图变化

| sample | truth | old | new |
|---|---|---|---|
| `genimage__SD15__836_sdv5_00039__q95` | Fake/Not tampered | Fake/Uncertain | Fake/Tampered |
| `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95` | Real/Not tampered | Real/Not tampered | Real/Uncertain |
| `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95` | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain |
| `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95` | Fake/Not tampered | Fake/Not tampered | Uncertain/None |
| `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95` | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered |
| `mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95` | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered |
| `mnw__Real__DIV2K_valid_HR__0879__q95` | Real/Not tampered | Real/Not tampered | Fake/Tampered |
| `mnw__Real__DIV2K_valid_HR__0858__q95` | Real/Not tampered | Uncertain/Uncertain | Real/Not tampered |
| `mnw__Real__DIV2K_valid_HR__0857__q95` | Real/Not tampered | Real/Not tampered | Uncertain/None |
| `autosplice__41587__edited` | Fake/Tampered | Real/Not tampered | Real/Uncertain |
| `autosplice__67476__authentic` | Real/Not tampered | Fake/Not tampered | Fake/Uncertain |
| `autosplice__63067__edited` | Fake/Tampered | Fake/Not tampered | Fake/Uncertain |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | Fake/Tampered | Fake/Tampered | Uncertain/Tampered |
| `columbia__canong3_kodakdcs330_sub_04__authentic` | Real/Not tampered | Real/Not tampered | Real/Uncertain |
| `eb_gen_045_letter_style_outdoor__edited` | Fake/Tampered | Fake/Not tampered | Fake/Uncertain |
| `eb_gen_016_letter_style_real__original` | Fake/Not tampered | Uncertain/Not tampered | Uncertain/Uncertain |
| `eb_gen_024_cat__edited` | Fake/Tampered | Fake/Tampered | Fake/Not tampered |
| `eb_gen_110_gecko__original` | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain |
| `eb_gen_110_gecko__edited` | Fake/Tampered | Fake/Not tampered | Fake/Uncertain |
