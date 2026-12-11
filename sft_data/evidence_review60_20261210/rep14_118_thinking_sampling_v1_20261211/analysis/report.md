# §14.118 Thinking 采样五组对照

| 指标 | A | B | C | D greedy | E sampling |
|---|---:|---:|---:|---:|---:|
| 总体判对 /16 | 13 | 15 | 15 | 11 | 14 |
| 总体准确率 | 0.8125 | 0.9375 | 0.9375 | 0.6875 | 0.875 |
| 总体弃权 | 2 | 1 | 1 | 5 | 2 |
| 模型主动弃权 | 2 | 1 | 1 | 1 | 1 |
| 超时样本 | 0 | 0 | 0 | 3 | 1 |
| 推理失败样本 | 0 | 0 | 0 | 1 | 0 |
| 真图判对 /4 | 2 | 3 | 3 | 4 | 4 |
| 真图误报 | 1 | 0 | 0 | 0 | 0 |
| Fake 检出 /12 | 11 | 12 | 12 | 7 | 10 |
| 局部 Tampered /8 | 4 | 1 | 3 | 2 | 1 |
| 局部 Not tampered /8 | 2 | 0 | 1 | 1 | 0 |
| 局部弃权 /8 | 2 | 7 | 4 | 5 | 7 |
| 局部误报 /8 | 3 | 0 | 0 | 1 | 1 |
| IoU（8 编辑图） | 0.4015 | 0.1229 | 0.2085 | 0.1932 | 0.1289 |
| 总体+局部同时判对 | 6 | 3 | 7 | 4 | 5 |
| 专家调用 | 38 | 20 | 26 | 34 | 34 |
| 平均调用 | 2.38 | 1.25 | 1.62 | 2.12 | 2.12 |
| 局部覆盖 /16 | 16 | 5 | 11 | 14 | 16 |
| 双局部专家复核 | 6 | 0 | 0 | 4 | 3 |
| PIM 调用/首调 | 6/0 | 1/1 | 1/1 | 10/0 | 9/1 |
| PIM 在 TruFor 后 | 6 | 0 | 0 | 2 | 1 |
| closure 补测 | 0 | 3 | 9 | 0 | 0 |
| closure 解释 | 0 | 10 | 8 | 0 | 0 |
| 模型轮次 | 92 | 52 | 61 | 51 | 54 |
| 总耗时 s | 2418.4 | 791.6 | 992.4 | 9793.0 | 6769.2 |
| 正常样本均值 s | 151.1 | 49.5 | 62.0 | 459.5 | 371.3 |
| 全部样本均值 s | 151.1 | 49.5 | 62.0 | 612.1 | 423.1 |

## 每图对照

| sample | truth | A | B | C | D | E | E status | E path |
|---|---|---|---|---|---|---|---|---|
| `mnw__Real__DIV2K_valid_HR__0858__q95` | Real/Not tampered | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | Real/Not tampered | Real/Uncertain | ok | probe→trufor |
| `autosplice__51724__authentic` | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | Real/Uncertain | Real/Uncertain | Real/Not tampered | ok | probe→pim |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | Fake/Tampered | Uncertain/Tampered | Fake/Tampered | Fake/Tampered | Uncertain/Uncertain | Uncertain/Uncertain | timeout | pim |
| `autosplice__44747__edited` | Fake/Tampered | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | Fake/Tampered | Fake/Tampered | ok | probe→trufor |
| `autosplice__67476__edited` | Fake/Tampered | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | Fake/Uncertain | Fake/Uncertain | ok | probe→trufor→pim |
| `autosplice__55762__edited` | Fake/Tampered | Fake/Not tampered | Fake/Uncertain | Fake/Tampered | Fake/Uncertain | Uncertain/Uncertain | ok | probe→pim→trufor |
| `eb_gen_024_cat__original` | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered | Uncertain/Uncertain | Fake/Uncertain | ok | probe→trufor |
| `eb_gen_024_cat__edited` | Fake/Tampered | Fake/Not tampered | Fake/Uncertain | Fake/Tampered | Fake/Tampered | Fake/Uncertain | ok | probe→trufor |
| `eb_gen_026_bird__original` | Fake/Not tampered | Fake/Tampered | Fake/Uncertain | Fake/Not tampered | Fake/Tampered | Fake/Tampered | ok | probe→pim |
| `eb_gen_026_bird__edited` | Fake/Tampered | Fake/Tampered | Fake/Uncertain | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | ok | probe→pim |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | Real/Not tampered | Fake/Tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Uncertain | ok | probe→trufor |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | Real/Not tampered | Real/Not tampered | Real/Uncertain | Real/Uncertain | Real/Uncertain | Real/Not tampered | ok | probe→pim |
| `genimage__SD15__836_sdv5_00039__q95` | Fake/Not tampered | Fake/Tampered | Fake/Uncertain | Fake/Not tampered | Uncertain/Uncertain | Fake/Not tampered | ok | probe→trufor |
| `eb_gen_110_gecko__edited` | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | Fake/Uncertain | Uncertain/Uncertain | Fake/Uncertain | ok | probe→trufor |
| `genimage__Midjourney__303_midjourney_198__q95` | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | Fake/Uncertain | Uncertain/Uncertain | Fake/Not tampered | ok | probe→pim→trufor |
| `autosplice__51724__edited` | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | Fake/Uncertain | Fake/Not tampered | Fake/Uncertain | ok | probe→pim |

## C→D/E 变化

- C→D fixed: `mnw__Real__DIV2K_valid_HR__0858__q95` Uncertain/Uncertain → Real/Not tampered（probe→trufor）
- C→E fixed: `mnw__Real__DIV2K_valid_HR__0858__q95` Uncertain/Uncertain → Real/Uncertain（probe→trufor）
- C→D worsened: `columbia__canonxt_kodakdcs330_sub_19__edited` Fake/Tampered → Uncertain/Uncertain（probe→pim）
- C→E worsened: `columbia__canonxt_kodakdcs330_sub_19__edited` Fake/Tampered → Uncertain/Uncertain（pim）
- C→E worsened: `autosplice__55762__edited` Fake/Tampered → Uncertain/Uncertain（probe→pim→trufor）
- C→D worsened: `eb_gen_024_cat__original` Fake/Not tampered → Uncertain/Uncertain（probe→pim）
- C→D worsened: `genimage__SD15__836_sdv5_00039__q95` Fake/Not tampered → Uncertain/Uncertain（probe）
- C→D worsened: `eb_gen_110_gecko__edited` Fake/Uncertain → Uncertain/Uncertain（probe→trufor→pim）
- C→D worsened: `genimage__Midjourney__303_midjourney_198__q95` Fake/Uncertain → Uncertain/Uncertain（probe）

## 编辑图失败类型

| 类型 | A | B | C | D | E |
|---|---:|---:|---:|---:|---:|
| no_local_measurement | 0 | 6 | 3 | 0 | 0 |
| expert_negative | 2 | 1 | 2 | 2 | 2 |
| model_failed_to_adopt | 2 | 0 | 0 | 4 | 5 |
