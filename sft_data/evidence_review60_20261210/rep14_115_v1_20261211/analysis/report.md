# §14.115 深判调查目标修正：16 图三臂对照

## 指标

| 指标 | A §14.113.4 | B §14.114 | C §14.115 |
|---|---:|---:|---:|
| 总体判对 /16 | 13 | 15 | 15 |
| 总体弃权 | 2 | 1 | 1 |
| 真图判对 | 2 | 3 | 3 |
| 真图误报 | 1 | 0 | 0 |
| 真图弃权 | 1 | 1 | 1 |
| 局部 Tampered /8 | 4 | 1 | 3 |
| 局部 Not tampered /8 | 2 | 0 | 1 |
| 局部弃权 /8 | 2 | 7 | 4 |
| 局部误报 /8 | 3 | 0 | 0 |
| IoU（8 编辑图） | 0.4015 | 0.1229 | 0.2085 |
| 专家调用 | 38 | 20 | 26 |
| 模型轮次 | 92 | 52 | 61 |
| LAST CHECK 总数 | 45 | 13 | 17 |
| closure_review | 0 | 13 | 17 |
| closure 后补测 | 0 | 3 | 9 |
| closure 后解释结案 | 0 | 10 | 8 |
| 局部覆盖 /16 | 16 | 5 | 11 |
| 编辑图局部覆盖 /8 | 8 | 2 | 5 |
| 未编辑图局部覆盖 /8 | 8 | 3 | 6 |
| 耗时 s | 2418.4 | 791.6 | 992.4 |

## 专家调用数分布

| 调用数 | A | B | C |
|---:|---:|---:|---:|
| 1 | 0 | 12 | 6 |
| 2 | 10 | 4 | 10 |
| 3 | 6 | 0 | 0 |

## 编辑图失败类型

| 类型 | A | B | C |
|---|---:|---:|---:|
| 无局部测量 | 0 | 6 | 3 |
| 专家阴性/弱 | 2 | 1 | 2 |
| 模型未采纳强信号 | 2 | 0 | 0 |

## 编辑图局部调查路径

| sample | A | B | C | B review | C review | B failure | C failure |
|---|---|---|---|---|---|---|---|
| `columbia__canonxt_kodakdcs330_sub_19__edited` | Uncertain/Tampered `trufor→probe→pim` | Fake/Tampered `pim` | Fake/Tampered `pim` | — | — | — | — |
| `autosplice__44747__edited` | Fake/Tampered `probe→trufor` | Fake/Uncertain `probe` | Fake/Uncertain `probe` | — | 1次（补测0/解释1） | no_local_measurement | no_local_measurement |
| `autosplice__67476__edited` | Fake/Tampered `probe→trufor→pim` | Fake/Uncertain `probe` | Fake/Uncertain `probe→trufor` | 1次（补测0/解释1） | 1次（补测1/解释0） | no_local_measurement | expert_negative |
| `autosplice__55762__edited` | Fake/Not tampered `probe→trufor` | Fake/Uncertain `probe` | Fake/Tampered `probe→trufor` | 2次（补测0/解释2） | 1次（补测1/解释0） | no_local_measurement | — |
| `eb_gen_024_cat__edited` | Fake/Not tampered `probe→trufor` | Fake/Uncertain `probe` | Fake/Tampered `probe→trufor` | 1次（补测0/解释1） | 1次（补测1/解释0） | no_local_measurement | — |
| `eb_gen_026_bird__edited` | Fake/Tampered `probe→trufor→pim` | Fake/Uncertain `probe` | Fake/Not tampered `probe→trufor` | — | 1次（补测1/解释0） | no_local_measurement | expert_negative |
| `eb_gen_110_gecko__edited` | Fake/Uncertain `probe→trufor` | Fake/Uncertain `probe→trufor` | Fake/Uncertain `probe` | 1次（补测1/解释0） | 1次（补测0/解释1） | expert_negative | no_local_measurement |
| `autosplice__51724__edited` | Fake/Uncertain `probe→trufor→pim` | Fake/Uncertain `probe` | Fake/Uncertain `probe` | 1次（补测0/解释1） | 1次（补测0/解释1） | no_local_measurement | no_local_measurement |

## 逐图总体对照

| sample | truth | A | B | C | C vs B | calls A/B/C |
|---|---|---|---|---|---|---|
| `mnw__Real__DIV2K_valid_HR__0858__q95` | Real/Not tampered | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | worsened | 2/2/2 |
| `autosplice__51724__authentic` | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | Real/Uncertain | fixed | 2/2/2 |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | Fake/Tampered | Uncertain/Tampered | Fake/Tampered | Fake/Tampered | same | 3/1/1 |
| `autosplice__44747__edited` | Fake/Tampered | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | same | 2/1/1 |
| `autosplice__67476__edited` | Fake/Tampered | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | same | 3/1/2 |
| `autosplice__55762__edited` | Fake/Tampered | Fake/Not tampered | Fake/Uncertain | Fake/Tampered | same | 2/1/2 |
| `eb_gen_024_cat__original` | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered | same | 2/1/2 |
| `eb_gen_024_cat__edited` | Fake/Tampered | Fake/Not tampered | Fake/Uncertain | Fake/Tampered | same | 2/1/2 |
| `eb_gen_026_bird__original` | Fake/Not tampered | Fake/Tampered | Fake/Uncertain | Fake/Not tampered | same | 3/1/2 |
| `eb_gen_026_bird__edited` | Fake/Tampered | Fake/Tampered | Fake/Uncertain | Fake/Not tampered | same | 3/1/2 |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | Real/Not tampered | Fake/Tampered | Real/Not tampered | Real/Not tampered | same | 2/2/2 |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | Real/Not tampered | Real/Not tampered | Real/Uncertain | Real/Uncertain | same | 2/1/1 |
| `genimage__SD15__836_sdv5_00039__q95` | Fake/Not tampered | Fake/Tampered | Fake/Uncertain | Fake/Not tampered | same | 2/1/2 |
| `eb_gen_110_gecko__edited` | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | Fake/Uncertain | same | 2/2/1 |
| `genimage__Midjourney__303_midjourney_198__q95` | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | Fake/Uncertain | same | 3/1/1 |
| `autosplice__51724__edited` | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | Fake/Uncertain | same | 3/1/1 |

## 关键改判

- `mnw__Real__DIV2K_valid_HR__0858__q95`：A Real/Not tampered → B Real/Not tampered → C Uncertain/Uncertain（C vs A: worsened；C vs B: worsened）
- `autosplice__51724__authentic`：A Uncertain/Uncertain → B Uncertain/Uncertain → C Real/Uncertain（C vs A: fixed；C vs B: fixed）
- `columbia__canonxt_kodakdcs330_sub_19__edited`：A Uncertain/Tampered → B Fake/Tampered → C Fake/Tampered（C vs A: fixed；C vs B: same）
- `mnw__Real__DIV2K_valid_HR__0824__q95`：A Fake/Tampered → B Real/Not tampered → C Real/Not tampered（C vs A: fixed；C vs B: same）
