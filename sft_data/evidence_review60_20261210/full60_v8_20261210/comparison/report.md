# 深判局部采纳：60 图对照

| 指标 | §14.113.1 | 本轮 |
|---|---:|---:|
| 总体判对 /60 | 53 | 51 |
| 弃权 | 4 | 5 |
| 真图误报 /24 | 1 | 2 |
| Fake 检出 /36 | 32 | 32 |
| 局部 Tampered /18 | 8 | 11 |
| 局部弃权 /18 | 5 | 1 |
| 局部误报 /42 | 2 | 2 |
| 定位 IoU | 0.3246 | 0.4331 |
| 专家调用 | 138 | 127 |
| 一次调用判对 | 2 | 2 |

## 逐图变化

| sample | truth | old | new |
|---|---|---|---|
| `genimage__Midjourney__303_midjourney_198__q95` | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain |
| `genimage__ADM__161_adm_85__q95` | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered |
| `genimage__SD15__836_sdv5_00039__q95` | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain |
| `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95` | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered |
| `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95` | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered |
| `mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95` | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain |
| `mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95` | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered |
| `mnw__Real__DIV2K_valid_HR__0858__q95` | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | Real/Not tampered | Real/Not tampered | Fake/Tampered |
| `mnw__Real__DIV2K_valid_HR__0857__q95` | Real/Not tampered | Uncertain/Uncertain | Real/Not tampered |
| `autosplice__67476__authentic` | Real/Not tampered | Fake/Uncertain | Fake/Not tampered |
| `autosplice__67476__edited` | Fake/Tampered | Fake/Uncertain | Fake/Tampered |
| `autosplice__63067__edited` | Fake/Tampered | Fake/Uncertain | Fake/Not tampered |
| `autosplice__51724__authentic` | Real/Not tampered | Real/Uncertain | Uncertain/Uncertain |
| `autosplice__55762__edited` | Fake/Tampered | Fake/Uncertain | Fake/Not tampered |
| `eb_gen_081_ostrich__original` | Fake/Not tampered | Fake/Tampered | Fake/Not tampered |
| `eb_gen_026_bird__original` | Fake/Not tampered | Fake/Not tampered | Fake/Tampered |
| `eb_gen_026_bird__edited` | Fake/Tampered | Fake/Not tampered | Fake/Tampered |
| `eb_gen_016_letter_style_real__original` | Fake/Not tampered | Uncertain/Uncertain | Uncertain/Not tampered |
| `eb_gen_024_cat__original` | Fake/Not tampered | Fake/Tampered | Fake/Not tampered |
| `eb_gen_024_cat__edited` | Fake/Tampered | Fake/Not tampered | Fake/Tampered |
| `eb_gen_110_gecko__original` | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered |
| `eb_gen_110_gecko__edited` | Fake/Tampered | Fake/Uncertain | Fake/Not tampered |
