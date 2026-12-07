# 12 图三臂对照：旧 Base → 当前 Base → 当前 LoRA

| 指标 | 旧 Base (41cb7b67) | 当前 Base | 当前 LoRA |
|---|---:|---:|---:|
| 总体判对（弃权计分母） | 10 | 9 | 9 |
| 弃权 | 0 | 3 | 1 |
| 真图误报 | 1 | 0 | 1 |
| 编辑局部 Tampered | 0 | 2 | 0 |
| 未编辑局部误报 | 3 | 0 | 0 |
| 定位 IoU（mask-bbox，n=3） | 0.000 | 0.473 | 0.000 |
| 定位 IoU（mask-pixel，n=3） | 0.000 | 0.380 | 0.000 |
| 专家调用总数 | 30 | 34 | 18 |
| 场均调用 | 2.500 | 2.830 | 1.500 |
| PIM 调用图数 | 6 | 10 | 0 |
| 总耗时 s | 1123.400 | 1054.000 | 590.200 |
| 平均耗时 s | 93.610 | 87.830 | 49.190 |
| 整图字段 == verdict | 12 | 12 | 12 |

## 逐图

| sample | category | truth | 旧 Base | 当前 Base | 当前 LoRA | PIM old/base/lora |
|---|---|---|---|---|---|---|
| `genimage__Wukong__425_wukong_image188__q95` | very_high_probe_generated | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | False/False/False |
| `genimage__Midjourney__303_midjourney_198__q95` | very_high_probe_generated | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered | True/True/False |
| `genimage__SD15__836_sdv5_00039__q95` | very_high_probe_generated | Fake/Not tampered | Fake/Tampered | Fake/Not tampered | Fake/Not tampered | False/False/False |
| `autosplice__67476__authentic` | high_probe_authentic | Real/Not tampered | Fake/Uncertain | Uncertain/Uncertain | Fake/Uncertain | True/True/False |
| `autosplice__41587__edited` | subtle_local_edit | Fake/Tampered | Real/Not tampered | Fake/Tampered | Real/Not tampered | False/True/False |
| `autosplice__44747__edited` | subtle_local_edit | Fake/Tampered | Fake/Not tampered | Fake/Tampered | Fake/Uncertain | False/True/False |
| `autosplice__63067__edited` | subtle_local_edit | Fake/Tampered | Fake/Uncertain | Fake/Not tampered | Fake/Not tampered | True/True/False |
| `eb_gen_024_cat__original` | watermark_high_response | Fake/Not tampered | Fake/Tampered | Fake/Uncertain | Fake/Not tampered | True/True/False |
| `eb_gen_045_letter_style_outdoor__original` | watermark_high_response | Fake/Not tampered | Fake/Tampered | Fake/Not tampered | Fake/Uncertain | True/True/False |
| `genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95` | ordinary_real | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | True/True/False |
| `mnw__Real__DIV2K_valid_HR__0814__q95` | ordinary_real | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | False/True/False |
| `autosplice__55762__authentic` | ordinary_real | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | Real/Not tampered | False/True/False |

## 改判

- 旧 Base → 当前 Base 总体改判：['autosplice__67476__authentic', 'autosplice__41587__edited', 'genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95', 'autosplice__55762__authentic']
- 旧 Base → 当前 Base 局部改判：['genimage__Midjourney__303_midjourney_198__q95', 'genimage__SD15__836_sdv5_00039__q95', 'autosplice__41587__edited', 'autosplice__44747__edited', 'autosplice__63067__edited', 'eb_gen_024_cat__original', 'eb_gen_045_letter_style_outdoor__original', 'genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95', 'autosplice__55762__authentic']
- 当前 Base → 当前 LoRA 总体改判：['autosplice__67476__authentic', 'autosplice__41587__edited', 'autosplice__55762__authentic']
- 当前 Base → 当前 LoRA 局部改判：['genimage__Midjourney__303_midjourney_198__q95', 'autosplice__41587__edited', 'autosplice__44747__edited', 'eb_gen_024_cat__original', 'eb_gen_045_letter_style_outdoor__original', 'autosplice__55762__authentic']
- 当前 Base 弃权：['autosplice__67476__authentic', 'genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95', 'autosplice__55762__authentic']；当前 LoRA 弃权：['genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95']
- 当前 Base 真图误报：[]；当前 LoRA 真图误报：['autosplice__67476__authentic']
- 当前 Base 局部误报：[]；当前 LoRA 局部误报：[]
- 当前 Base 局部漏检：['autosplice__63067__edited']；当前 LoRA 局部漏检：['autosplice__41587__edited', 'autosplice__44747__edited', 'autosplice__63067__edited']

