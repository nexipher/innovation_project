# §14.117 Thinking 稳定性四组对照

## 指标

| 指标 | A §14.113.4 | B §14.114 | C §14.115 | D §14.117 Thinking 16384 |
|---|---:|---:|---:|---:|
| 总体判对 /16 | 13 | 15 | 15 | 11 |
| 总体弃权 | 2 | 1 | 1 | 5 |
| 真图判对 /4 | 2 | 3 | 3 | 4 |
| 真图误报 | 1 | 0 | 0 | 0 |
| 真图弃权 | 1 | 1 | 1 | 0 |
| Fake 检出 /12 | 11 | 12 | 12 | 7 |
| 局部 Tampered /8 | 4 | 1 | 3 | 2 |
| 局部 Not tampered /8 | 2 | 0 | 1 | 1 |
| 局部弃权 /8 | 2 | 7 | 4 | 5 |
| 局部误报 /8 | 3 | 0 | 0 | 1 |
| IoU（8 编辑图） | 0.4015 | 0.1229 | 0.2085 | 0.1932 |
| 专家调用 | 38 | 20 | 26 | 34 |
| 模型轮次 | 92 | 52 | 61 | 51 |
| LAST CHECK 总数 | 45 | 13 | 17 | 0 |
| closure_review | 0 | 13 | 17 | 0 |
| closure 补测 | 0 | 3 | 9 | 0 |
| closure 解释结案 | 0 | 10 | 8 | 0 |
| 局部覆盖 /16 | 16 | 5 | 11 | 14 |
| PROBE 调用/首调 | 16/14 | 15/15 | 15/15 | 16/16 |
| TruFor 调用/首调 | 16/2 | 4/0 | 10/0 | 8/0 |
| PIM 调用/首调 | 6/0 | 1/1 | 1/1 | 10/0 |
| 双局部专家样本 | 6 | 0 | 0 | 4 |
| PIM 在 TruFor 后 | 6 | 0 | 0 | 2 |
| 编辑图 PIM / 其中 Tampered | 4/3 | 1/1 | 1/1 | 6/1 |
| 未编辑图 PIM / 其中误报 | 2/1 | 0/0 | 0/0 | 4/1 |
| 双局部且编辑 Tampered | 3 | 0 | 0 | 0 |
| 生成 token 总量 | — | — | — | 235380 |
| Thinking 字符总量 | — | — | — | 422331 |
| 正式回答字符总量 | — | — | — | 25419 |
| 截断调用 | — | — | — | 9 |
| 格式重试 | — | — | — | 9 |
| 协议违规 | — | — | — | 0 |
| 峰值显存 GB | — | — | — | 24.89 |
| 耗时 s | 2418.4 | 791.6 | 992.4 | 9793.0 |

## 专家调用数分布

| 调用数 | A | B | C | D |
|---:|---:|---:|---:|---:|
| 1 | 0 | 12 | 6 | 2 |
| 2 | 10 | 4 | 10 | 10 |
| 3 | 6 | 0 | 0 | 4 |

## 编辑图局部路径与失败类型

| sample | A | B | C | D | D 路径 | D 失败 |
|---|---|---|---|---|---|---|
| `columbia__canonxt_kodakdcs330_sub_19__edited` | Uncertain/Tampered | Fake/Tampered | Fake/Tampered | Uncertain/Uncertain | probe→pim | model_failed_to_adopt |
| `autosplice__44747__edited` | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | Fake/Tampered | probe→trufor | — |
| `autosplice__67476__edited` | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | Fake/Uncertain | probe→trufor→pim | model_failed_to_adopt |
| `autosplice__55762__edited` | Fake/Not tampered | Fake/Uncertain | Fake/Tampered | Fake/Uncertain | probe→pim | expert_negative |
| `eb_gen_024_cat__edited` | Fake/Not tampered | Fake/Uncertain | Fake/Tampered | Fake/Tampered | probe→pim | — |
| `eb_gen_026_bird__edited` | Fake/Tampered | Fake/Uncertain | Fake/Not tampered | Fake/Uncertain | probe→trufor | expert_negative |
| `eb_gen_110_gecko__edited` | Fake/Uncertain | Fake/Uncertain | Fake/Uncertain | Uncertain/Uncertain | probe→trufor→pim | model_failed_to_adopt |
| `autosplice__51724__edited` | Fake/Uncertain | Fake/Uncertain | Fake/Uncertain | Fake/Not tampered | probe→pim→trufor | model_failed_to_adopt |

## 逐图四组裁决

| sample | truth | A | B | C | D | D status | D vs C | calls A/B/C/D | D path |
|---|---|---|---|---|---|---|---|---|
| `mnw__Real__DIV2K_valid_HR__0858__q95` | Real/Not tampered | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | Real/Not tampered | ok | fixed | 2/2/2/2 | probe→trufor |
| `autosplice__51724__authentic` | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | Real/Uncertain | Real/Uncertain | ok | same | 2/2/2/3 | probe→pim→trufor |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | Fake/Tampered | Uncertain/Tampered | Fake/Tampered | Fake/Tampered | Uncertain/Uncertain | timeout | worsened | 3/1/1/2 | probe→pim |
| `autosplice__44747__edited` | Fake/Tampered | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | Fake/Tampered | ok | same | 2/1/1/2 | probe→trufor |
| `autosplice__67476__edited` | Fake/Tampered | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | Fake/Uncertain | ok | same | 3/1/2/3 | probe→trufor→pim |
| `autosplice__55762__edited` | Fake/Tampered | Fake/Not tampered | Fake/Uncertain | Fake/Tampered | Fake/Uncertain | ok | same | 2/1/2/2 | probe→pim |
| `eb_gen_024_cat__original` | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered | Uncertain/Uncertain | timeout | worsened | 2/1/2/2 | probe→pim |
| `eb_gen_024_cat__edited` | Fake/Tampered | Fake/Not tampered | Fake/Uncertain | Fake/Tampered | Fake/Tampered | ok | same | 2/1/2/2 | probe→pim |
| `eb_gen_026_bird__original` | Fake/Not tampered | Fake/Tampered | Fake/Uncertain | Fake/Not tampered | Fake/Tampered | ok | same | 3/1/2/2 | probe→pim |
| `eb_gen_026_bird__edited` | Fake/Tampered | Fake/Tampered | Fake/Uncertain | Fake/Not tampered | Fake/Uncertain | ok | same | 3/1/2/2 | probe→trufor |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | Real/Not tampered | Fake/Tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | ok | same | 2/2/2/2 | probe→trufor |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | Real/Not tampered | Real/Not tampered | Real/Uncertain | Real/Uncertain | Real/Uncertain | ok | same | 2/1/1/2 | probe→pim |
| `genimage__SD15__836_sdv5_00039__q95` | Fake/Not tampered | Fake/Tampered | Fake/Uncertain | Fake/Not tampered | Uncertain/Uncertain | timeout | worsened | 2/1/2/1 | probe |
| `eb_gen_110_gecko__edited` | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | Fake/Uncertain | Uncertain/Uncertain | ok | worsened | 2/2/1/3 | probe→trufor→pim |
| `genimage__Midjourney__303_midjourney_198__q95` | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | Fake/Uncertain | Uncertain/Uncertain | failed | worsened | 3/1/1/1 | probe |
| `autosplice__51724__edited` | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | Fake/Uncertain | Fake/Not tampered | ok | same | 3/1/1/3 | probe→pim→trufor |

## D 改判（相对 C）

- fixed: `mnw__Real__DIV2K_valid_HR__0858__q95` Uncertain/Uncertain → Real/Not tampered（probe→trufor）
- worsened: `columbia__canonxt_kodakdcs330_sub_19__edited` Fake/Tampered → Uncertain/Uncertain（probe→pim）
- worsened: `eb_gen_024_cat__original` Fake/Not tampered → Uncertain/Uncertain（probe→pim）
- worsened: `genimage__SD15__836_sdv5_00039__q95` Fake/Not tampered → Uncertain/Uncertain（probe）
- worsened: `eb_gen_110_gecko__edited` Fake/Uncertain → Uncertain/Uncertain（probe→trufor→pim）
- worsened: `genimage__Midjourney__303_midjourney_198__q95` Fake/Uncertain → Uncertain/Uncertain（probe）
