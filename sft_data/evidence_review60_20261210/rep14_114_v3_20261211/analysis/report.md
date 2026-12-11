# §14.114 代表 16 图对照

## 指标

| 指标 | §14.113.4 | §14.114 |
|---|---:|---:|
| 总体判对 /16 | 13 | 15 |
| 总体弃权 | 2 | 1 |
| 真图判对 | 2/4 | 3/4 |
| 真图误报 | 1 | 0 |
| 真图弃权 | 1 | 1 |
| 局部 Tampered | 4/8 | 1/8 |
| 局部误报 | 3 | 0 |
| IoU | 0.4015 | 0.1229 |
| 专家调用 | 38 | 20 |
| 模型轮次 | 92 | 52 |
| 耗时 s | 2418.4 | 791.6 |

## 提示词

- 深判三专家系统提示：41654 → 14410 字符（-65.4%）
- 局部证据提示均值：1367.0 → 425 字符
- 状态提示均值：950.1 → 435 字符
- LAST CHECK 反馈：13 条

## 逐图

| sample | truth | old | new | calls | checks |
|---|---|---|---|---|---|
| `mnw__Real__DIV2K_valid_HR__0858__q95` | Real/Not tampered | Real/Not tampered | Real/Not tampered | 2→2 | closing_gap,coverage_review,candidate_exclusion→closure_review |
| `autosplice__51724__authentic` | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | 2→2 | local_closing,closing_consistency,coverage_review,local_closing,whole_image_closing,closing_gap→— |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | Fake/Tampered | Uncertain/Tampered | Fake/Tampered | 3→1 | local_closing,whole_image_closing,closing_gap,coverage_review,local_closing,coverage_review→— |
| `autosplice__44747__edited` | Fake/Tampered | Fake/Tampered | Fake/Uncertain | 2→1 | coverage_review,local_closing→— |
| `autosplice__67476__edited` | Fake/Tampered | Fake/Tampered | Fake/Uncertain | 3→1 | closing_consistency,coverage_review,local_closing→closure_review |
| `autosplice__55762__edited` | Fake/Tampered | Fake/Not tampered | Fake/Uncertain | 2→1 | coverage_review→closure_review,closure_review |
| `eb_gen_024_cat__original` | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | 2→1 | closing_consistency,coverage_review,candidate_exclusion→closure_review |
| `eb_gen_024_cat__edited` | Fake/Tampered | Fake/Not tampered | Fake/Uncertain | 2→1 | coverage_review,local_closing,candidate_exclusion→closure_review |
| `eb_gen_026_bird__original` | Fake/Not tampered | Fake/Tampered | Fake/Uncertain | 3→1 | coverage_review→closure_review |
| `eb_gen_026_bird__edited` | Fake/Tampered | Fake/Tampered | Fake/Uncertain | 3→1 | coverage_review,local_closing→— |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | Real/Not tampered | Fake/Tampered | Real/Not tampered | 2→2 | closing_consistency,coverage_review,local_closing→closure_review |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | Real/Not tampered | Real/Not tampered | Real/Uncertain | 2→1 | coverage_review,candidate_exclusion→closure_review |
| `genimage__SD15__836_sdv5_00039__q95` | Fake/Not tampered | Fake/Tampered | Fake/Uncertain | 2→1 | closing_consistency,coverage_review→closure_review |
| `eb_gen_110_gecko__edited` | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | 2→2 | closing_consistency,coverage_review,local_closing→closure_review |
| `genimage__Midjourney__303_midjourney_198__q95` | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | 3→1 | closing_consistency,coverage_review→closure_review |
| `autosplice__51724__edited` | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | 3→1 | closing_consistency,coverage_review,local_closing→closure_review |

## 改判

- fixed: `columbia__canonxt_kodakdcs330_sub_19__edited` Uncertain/Tampered → Fake/Tampered
- verdict_changed: `columbia__canonxt_kodakdcs330_sub_19__edited` Uncertain/Tampered → Fake/Tampered
- fixed: `mnw__Real__DIV2K_valid_HR__0824__q95` Fake/Tampered → Real/Not tampered
- verdict_changed: `mnw__Real__DIV2K_valid_HR__0824__q95` Fake/Tampered → Real/Not tampered
