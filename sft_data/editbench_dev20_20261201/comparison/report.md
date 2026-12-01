# PIM vs TruFor — EditBench 开发集 20 对

- 5 对复用上一轮结果；其余 15 对补跑。同一 JPEG-q95；mask 只做离线评估。
- TruFor：score>=0.5 记检出、IoU>=0.1 记定位；PIM 无图级 score，只用 p>=0.5 高响应和 map IoU。
- 定位：TruFor 13/20，PIM 9/20；IoU 均值 0.276 vs 0.200。
- 原图高响应均值：TruFor 0.070，PIM 0.040；PIM 原图 mask 内 >=10%：6/20；PIM 原图水印区 >10%：19/20。

## 逐对

| pair | 组 | 边缘 | TF IoU | PIM IoU | TF mask high 原→编 (Δ) | PIM mask high 原→编 (Δ) | TF 原 high | PIM 原 high | 备注 |
|---|---|---|---:|---:|---|---|---:|---:|---|
| `eb_gen_015_sawfish` | existing_verified |  | 0.601 | 0.620 | 0.000→0.622 (+0.622) | 0.000→0.632 (+0.632) | 0.005 | 0.004 |  |
| `eb_gen_025_dog` | existing_verified |  | 0.000 | 0.005 | 0.001→0.000 (-0.001) | 0.000→0.005 (+0.005) | 0.009 | 0.002 |  |
| `eb_gen_028_cat` | new_photo_small_mask |  | 0.473 | 0.039 | 0.089→0.490 (+0.401) | 0.013→0.042 (+0.029) | 0.032 | 0.013 | TF补PIM漏检 |
| `eb_gen_029_pig` | existing_verified |  | 0.187 | 0.539 | 0.000→0.191 (+0.190) | 0.446→0.546 (+0.099) | 0.007 | 0.162 | PIM原图同区已高 |
| `eb_gen_034_pangolin` | new_photo_small_mask |  | 0.639 | 0.001 | 0.035→0.639 (+0.605) | 0.147→0.001 (-0.146) | 0.009 | 0.039 | TF补PIM漏检 |
| `eb_gen_038_gecko` | new_photo_small_mask |  | 0.362 | 0.000 | 0.668→0.972 (+0.304) | 0.000→0.000 (+0.000) | 0.502 | 0.008 | TF补PIM漏检 |
| `eb_gen_041_letter_style_real` | new_photo_small_mask |  | 0.003 | 0.515 | 0.097→0.004 (-0.093) | 0.000→0.539 (+0.539) | 0.070 | 0.009 | PIM补TF漏检 |
| `eb_gen_050_bird` | new_photo_small_mask |  | 0.904 | 0.326 | 0.019→0.944 (+0.925) | 0.116→0.334 (+0.218) | 0.015 | 0.042 |  |
| `eb_gen_052_cat` | new_photo_small_mask |  | 0.502 | 0.002 | 0.175→0.502 (+0.327) | 0.006→0.002 (-0.004) | 0.035 | 0.007 | TF补PIM漏检 |
| `eb_gen_058_pangolin` | new_photo_small_mask |  | 0.161 | 0.000 | 0.000→0.167 (+0.167) | 0.087→0.000 (-0.087) | 0.008 | 0.028 | TF补PIM漏检 |
| `eb_gen_064_triangle` | existing_verified |  | 0.293 | 0.271 | 0.072→0.293 (+0.221) | 0.000→0.299 (+0.299) | 0.022 | 0.021 |  |
| `eb_gen_072_cat` | new_photo_small_mask |  | 0.269 | 0.321 | 0.130→0.269 (+0.139) | 0.209→0.510 (+0.301) | 0.028 | 0.066 | PIM原图同区已高 |
| `eb_gen_076_rodent` | new_photo_small_mask |  | 0.048 | 0.000 | 0.104→0.058 (-0.046) | 0.000→0.000 (+0.000) | 0.059 | 0.053 |  |
| `eb_gen_080_llama` | new_photo_small_mask |  | 0.102 | 0.000 | 0.112→0.104 (-0.008) | 0.000→0.000 (+0.000) | 0.034 | 0.008 | TF补PIM漏检 |
| `eb_gen_085_sloth` | new_photo_small_mask |  | 0.000 | 0.023 | 0.050→0.000 (-0.050) | 0.056→0.030 (-0.026) | 0.019 | 0.092 |  |
| `eb_gen_086_gecko` | new_photo_small_mask |  | 0.008 | 0.000 | 0.000→0.018 (+0.018) | 0.000→0.000 (+0.000) | 0.106 | 0.098 |  |
| `eb_gen_088_letter_style_real` | new_photo_small_mask |  | 0.023 | 0.500 | 0.135→0.025 (-0.110) | 0.151→0.630 (+0.478) | 0.014 | 0.053 | PIM补TF漏检；PIM原图同区已高 |
| `eb_gen_102_cat` | new_photo_small_mask |  | 0.441 | 0.549 | 0.000→0.445 (+0.445) | 0.229→0.593 (+0.365) | 0.008 | 0.075 | PIM原图同区已高 |
| `eb_gen_112_letter_style_real` | new_photo_small_mask | Y | 0.079 | 0.249 | 0.017→0.086 (+0.068) | 0.000→0.263 (+0.263) | 0.011 | 0.008 | PIM补TF漏检；核验边缘 |
| `eb_gen_114_three` | existing_verified |  | 0.420 | 0.035 | 0.788→0.583 (-0.205) | 0.023→0.036 (+0.013) | 0.414 | 0.017 | TF补PIM漏检 |

## 补漏与覆盖

- TruFor 独有定位（PIM 漏）：eb_gen_028_cat, eb_gen_034_pangolin, eb_gen_038_gecko, eb_gen_052_cat, eb_gen_058_pangolin, eb_gen_080_llama, eb_gen_114_three。
- PIM 独有定位（补 TruFor 漏）：eb_gen_041_letter_style_real, eb_gen_088_letter_style_real, eb_gen_112_letter_style_real。
- 两者都定位：eb_gen_015_sawfish, eb_gen_029_pig, eb_gen_050_bird, eb_gen_064_triangle, eb_gen_072_cat, eb_gen_102_cat。
- 两者都漏：eb_gen_025_dog, eb_gen_076_rodent, eb_gen_085_sloth, eb_gen_086_gecko。
- 核验边缘样本：eb_gen_112_letter_style_real。
- PIM 独有 3 项中，严格核验通过 2 项（041、088），112 为核验边缘。
- PIM IoU 更高、但原图同 mask 内已 >=10%：eb_gen_029_pig, eb_gen_072_cat, eb_gen_088_letter_style_real, eb_gen_102_cat。

## 原图响应与特异性

- PIM 原图高响应 >=1%：eb_gen_028_cat, eb_gen_029_pig, eb_gen_034_pangolin, eb_gen_050_bird, eb_gen_058_pangolin, eb_gen_064_triangle, eb_gen_072_cat, eb_gen_076_rodent, eb_gen_085_sloth, eb_gen_086_gecko, eb_gen_088_letter_style_real, eb_gen_102_cat, eb_gen_114_three。
- PIM 原图 mask 内 >=10%：eb_gen_029_pig, eb_gen_034_pangolin, eb_gen_050_bird, eb_gen_072_cat, eb_gen_088_letter_style_real, eb_gen_102_cat。
- PIM 原图水印区 >10%：eb_gen_015_sawfish, eb_gen_028_cat, eb_gen_029_pig, eb_gen_034_pangolin, eb_gen_038_gecko, eb_gen_041_letter_style_real, eb_gen_050_bird, eb_gen_052_cat, eb_gen_058_pangolin, eb_gen_064_triangle, eb_gen_072_cat, eb_gen_076_rodent, eb_gen_080_llama, eb_gen_085_sloth, eb_gen_086_gecko, eb_gen_088_letter_style_real, eb_gen_102_cat, eb_gen_112_letter_style_real, eb_gen_114_three。
- PIM 原图 mask <10% 且编辑后 Δ>=0.2（编辑特异）：eb_gen_015_sawfish, eb_gen_041_letter_style_real, eb_gen_064_triangle, eb_gen_112_letter_style_real。
- 典型误响应：PIM 原图水印区（19/20 有 >10% 高响应）；pig/072/102 的原图 mask 内已有高响应；088 的原图 bike 字样也已有响应；这些不能直接当作编辑后新证据。

## 字母/文字子集

- dev 中 letter_style 共 3 对：eb_gen_041_letter_style_real, eb_gen_088_letter_style_real, eb_gen_112_letter_style_real。
- 定位：TruFor 0/3，PIM 3/3；IoU 均值 0.035 vs 0.421。
- PIM 在这 3 对全部定位；其中 112 是核验边缘。

## 是否值得做深判复核

**有条件值得，但不建议作为通用第三专家或替换 TruFor。** PIM 的独有增益集中在
字母/文字编辑：3/3 letter_style 定位，而 TruFor 0/3；严格核验通过的 2 对
（041、088）是实际补漏。反面是：总分 PIM 9/20 vs TruFor 13/20，7 对我它漏
而 TruFor 定位；6/20 原图 mask 内已有 >=10% 响应，19/20 原图水印区 >10%。
若要做深判复核，建议先限定：TruFor local 低/Uncertain 的字母/文字类；PIM
原图同区响应 <10%；排除 Imagen 水印区域；只在 PIM 编辑图 Δ>=0.2 时作为补证。
按这个门槛，041 干净；088 需把原图 bike 响应列为限制；112 是核验边缘，
需单独看。仍需在留出集/更多文字样本验证后再接入。

## 代表性图

`heatmaps/<pair>.jpg` 为 20 对全量 7 栏图；`cases/` 含 `pim_recovers_*`、`preexisting_*`、`strict_edge_*`。

## 边界

只做 20 对开发集独立评测；未使用留出集，未接入 Agent/深判，未训练。
