# 深判投递修改：60 图对照

| 指标 | §14.100 Base | 修改后 |
|---|---:|---:|
| 总体判对 /60 | 53 | 53 |
| 弃权 | 3 | 4 |
| 真图误报 /24 | 2 | 1 |
| Fake 检出 /36 | 33 | 32 |
| 纯生成 /18 | 17 | 16 |
| 真实底图编辑 /12 | 10 | 10 |
| 生成底图再编辑 /6 | 6 | 6 |
| 局部 Tampered /18 | 9 | 8 |
| 局部弃权 /18 | 5 | 5 |
| 局部误报 /42 | 6 | 2 |
| 定位 IoU | 0.3519 | 0.3246 |
| 专家调用 | 157 | 138 |
| 一次调用判对 | 2 | 2 |

## 逐图变化

| sample | truth | old | new |
|---|---|---|---|
| `genimage__ADM__161_adm_85__q95` | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain |
| `genimage__SD15__836_sdv5_00039__q95` | Fake/Not tampered | Fake/Tampered | Fake/Not tampered |
| `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95` | Fake/Not tampered | Uncertain/Uncertain | Uncertain/Not tampered |
| `genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95` | Real/Not tampered | Real/Uncertain | Real/Not tampered |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | Real/Not tampered | Fake/Tampered | Real/Not tampered |
| `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95` | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered |
| `mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95` | Fake/Not tampered | Fake/Tampered | Fake/Uncertain |
| `autosplice__44747__edited` | Fake/Tampered | Fake/Not tampered | Fake/Tampered |
| `eb_gen_045_letter_style_outdoor__original` | Fake/Not tampered | Fake/Tampered | Fake/Not tampered |
| `eb_gen_045_letter_style_outdoor__edited` | Fake/Tampered | Fake/Uncertain | Fake/Not tampered |
| `eb_gen_081_ostrich__original` | Fake/Not tampered | Fake/Not tampered | Fake/Tampered |
| `eb_gen_026_bird__original` | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered |
| `eb_gen_026_bird__edited` | Fake/Tampered | Fake/Tampered | Fake/Not tampered |
| `eb_gen_016_letter_style_real__original` | Fake/Not tampered | Fake/Tampered | Uncertain/Uncertain |
| `eb_gen_110_gecko__edited` | Fake/Tampered | Fake/Tampered | Fake/Uncertain |
