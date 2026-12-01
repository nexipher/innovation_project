# IML-ViT vs TruFor — EditBench 5 对独立对照

- 样本：5 对 EditBench generated（10 张 JPEG-q95）；mask 只用于离线评估。
- PIM：官方 checkpoint 仅 Google Drive/Baidu；Drive 从本实例连接超时，Baidu 需账号/客户端，未取得权重，本轮未跑 PIM。
- TruFor：既有 `analysis/trufor/` 结果，score>=0.5 记检出，IoU>=0.1 记定位。
- IML-ViT：官方 checkpoint `9fa9ae88…`，strict load；**无图级 score**，只用 p>=0.5 的高响应面积和编辑图 IoU，不补造分数。
- IML 预处理：官方 pad 到 1024x1024、ImageNet norm、左上角裁回原图；dummy zero mask/edge mask，仅取 mask_pred。

## 聚合

| 指标 | TruFor | IML-ViT |
|---|---:|---:|
| 编辑图定位 IoU>=0.1 | 4/5 | 1/5 |
| 编辑图 IoU 均值 | 0.300 | 0.129 |
| 未编辑原图高响应面积均值 | 0.092 | 0.012 |
| 未编辑原图高响应>=1% | 2/5 | 2/5 |
| 图级 score | 有（score>=0.5） | 无 |

## 逐图

| pair | 变体 | TruFor score | TruFor high | TruFor IoU | IML high | IML mask high | IML IoU |
|---|---|---:|---:|---:|---:|---:|---:|
| `eb_gen_029_pig` | original | 0.160 | 0.007 | 0.000 | 0.017 | — | — |
| `eb_gen_029_pig` | edited | 0.115 | 0.074 | 0.187 | 0.022 | 0.047 | 0.046 |
| `eb_gen_025_dog` | original | 0.275 | 0.009 | 0.001 | 0.019 | — | — |
| `eb_gen_025_dog` | edited | 0.473 | 0.009 | 0.000 | 0.013 | 0.015 | 0.014 |
| `eb_gen_015_sawfish` | original | 0.947 | 0.005 | 0.000 | 0.005 | — | — |
| `eb_gen_015_sawfish` | edited | 0.601 | 0.111 | 0.601 | 0.107 | 0.602 | 0.584 |
| `eb_gen_064_triangle` | original | 0.152 | 0.022 | 0.070 | 0.009 | — | — |
| `eb_gen_064_triangle` | edited | 0.469 | 0.060 | 0.293 | 0.009 | 0.001 | 0.000 |
| `eb_gen_114_three` | original | 0.265 | 0.414 | 0.537 | 0.009 | — | — |
| `eb_gen_114_three` | edited | 0.336 | 0.320 | 0.420 | 0.009 | 0.001 | 0.001 |

## 重点

- TruFor 未定位（IoU<0.1）的编辑图：eb_gen_025_dog。
- IML 新定位到（IoU>=0.1）的 TruFor 漏检：无。
- IML 独有定位：无。
- IML 未编辑原图新出现 >=1% 高响应：eb_gen_029_pig, eb_gen_025_dog。
- 锯鳐原图水印区域（归一化 (944, 851, 1000, 994)）IML 高响应面积 0.601、最大 1.000、均值 0.575；水印区外高响应为 0.000。

## 未编辑原图的 IML 高响应

| pair | 总高响应 | 水印区内 | 水印区外 |
|---|---:|---:|---:|
| `eb_gen_029_pig` | 0.017 | 0.646 | 0.011 |
| `eb_gen_025_dog` | 0.019 | 0.342 | 0.017 |
| `eb_gen_015_sawfish` | 0.005 | 0.601 | 0.000 |
| `eb_gen_064_triangle` | 0.009 | 0.651 | 0.004 |
| `eb_gen_114_three` | 0.009 | 0.659 | 0.003 |

## 产物

`heatmaps/<pair>.jpg` 为 7 栏并排图（原图/编辑图/mask/TruFor 原图/IML 原图/TruFor 编辑图/IML 编辑图）；`focus_pig.jpg`、`focus_triangle.jpg` 为编辑区裁剪；`sawfish_watermark.jpg` 为锯鳐原图水印区裁剪。

## 边界

本轮只做 5 对独立定位对照；IML 无图级 score，不与 TruFor score 相加或平均；未改 Agent、阈值、深判或训练。
