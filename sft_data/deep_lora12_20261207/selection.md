# 12 图锁定清单

- 来源：`sft_data/deep60_probe_bands_20261207/samples_60.json`
- sha256：`e167f5ec013a661dd271daa31c50fe69e1e450237374f674c87ba51d8f0e0868`
- 五张指定图全部在列；两组复用同一清单。

| sample_id | dataset | category | truth | old Base | old local | PROBE | TruFor | PIM |
|---|---|---|---|---|---|---:|---:|---|
| `genimage__Wukong__425_wukong_image188__q95` | GenImage | very_high_probe_generated | Fake/Not tampered | Fake | Not tampered | 0.999958 | 0.031467 | False |
| `genimage__Midjourney__303_midjourney_198__q95` | GenImage | very_high_probe_generated | Fake/Not tampered | Fake | Not tampered | 0.999782 | 0.022721 | True |
| `genimage__SD15__836_sdv5_00039__q95` | GenImage | very_high_probe_generated | Fake/Not tampered | Fake | Tampered | 0.99997 | 0.111649 | False |
| `autosplice__67476__authentic` | AutoSplice | high_probe_authentic | Real/Not tampered | Fake | Uncertain | 0.843676 | 0.245305 | True |
| `autosplice__41587__edited` | AutoSplice | subtle_local_edit | Fake/Tampered | Real | Not tampered | 0.002675 | 0.856424 | False |
| `autosplice__44747__edited` | AutoSplice | subtle_local_edit | Fake/Tampered | Fake | Not tampered | 0.960379 | 0.997311 | False |
| `autosplice__63067__edited` | AutoSplice | subtle_local_edit | Fake/Tampered | Fake | Uncertain | 0.941916 | 0.278338 | True |
| `eb_gen_024_cat__original` | EditBench | watermark_high_response | Fake/Not tampered | Fake | Tampered | 0.754647 | 0.369151 | True |
| `eb_gen_045_letter_style_outdoor__original` | EditBench | watermark_high_response | Fake/Not tampered | Fake | Tampered | 0.935257 | 0.170968 | True |
| `genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95` | GenImage | ordinary_real | Real/Not tampered | Real | Not tampered | 0.000208 | 0.139287 | True |
| `mnw__Real__DIV2K_valid_HR__0814__q95` | MNW | ordinary_real | Real/Not tampered | Real | Not tampered | 0.004989 | 0.040081 | False |
| `autosplice__55762__authentic` | AutoSplice | ordinary_real | Real/Not tampered | Real | Not tampered | 0.001551 | 0.182961 | False |
