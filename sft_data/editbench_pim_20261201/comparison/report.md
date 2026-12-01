# PIM vs TruFor — EditBench 5 对独立对照

- 样本：5 对 EditBench generated（10 张 JPEG-q95）；mask 只用于离线评估。
- TruFor：既有 `analysis/trufor/` 结果，score>=0.5 记检出，IoU>=0.1 记定位。
- PIM：官方 checkpoint `ckpt.pth`（667,463,871 B，sha256 `ee57e86d…`），strict load；**无图级 score**，只用 p>=0.5 的高响应面积和编辑图 IoU，不补造分数。
- PIM 预处理：RGB resize 到 512x512、ImageNet norm；softmax(logits)[:,1] 为 manipulation map，按作者脚本量化到 uint8 后 resize 回原图。

## 聚合

| 指标 | TruFor | PIM |
|---|---:|---:|
| 编辑图定位 IoU>=0.1 | 4/5 | 3/5 |
| 编辑图 IoU 均值 | 0.300 | 0.294 |
| 未编辑原图高响应面积均值 | 0.092 | 0.041 |
| 未编辑原图高响应>=1% | 2/5 | 3/5 |
| 图级 score | 有（score>=0.5） | 无 |

## 逐图

| pair | 变体 | TruFor score | TruFor high | TruFor IoU | PIM high | PIM mask high | PIM IoU |
|---|---|---:|---:|---:|---:|---:|---:|
| `eb_gen_029_pig` | original | 0.160 | 0.007 | 0.000 | 0.162 | 0.446 | — |
| `eb_gen_029_pig` | edited | 0.115 | 0.074 | 0.187 | 0.198 | 0.546 | 0.539 |
| `eb_gen_025_dog` | original | 0.275 | 0.009 | 0.001 | 0.002 | 0.000 | — |
| `eb_gen_025_dog` | edited | 0.473 | 0.009 | 0.000 | 0.002 | 0.005 | 0.005 |
| `eb_gen_015_sawfish` | original | 0.947 | 0.005 | 0.000 | 0.004 | 0.000 | — |
| `eb_gen_015_sawfish` | edited | 0.601 | 0.111 | 0.601 | 0.110 | 0.632 | 0.620 |
| `eb_gen_064_triangle` | original | 0.152 | 0.022 | 0.070 | 0.021 | 0.000 | — |
| `eb_gen_064_triangle` | edited | 0.469 | 0.060 | 0.293 | 0.081 | 0.299 | 0.271 |
| `eb_gen_114_three` | original | 0.265 | 0.414 | 0.537 | 0.017 | 0.023 | — |
| `eb_gen_114_three` | edited | 0.336 | 0.320 | 0.420 | 0.021 | 0.036 | 0.035 |

## 重点

- TruFor 未定位（IoU<0.1）的编辑图：eb_gen_025_dog。
- PIM 新定位到（IoU>=0.1）的 TruFor 漏检：无。
- PIM 独有定位：无。
- PIM 未编辑原图新出现 >=1% 高响应：eb_gen_029_pig。
- 锯鳐原图水印区域（归一化 (944, 851, 1000, 994)）PIM 高响应面积 0.459、最大 0.984、均值 0.451；水印区外高响应为 0.000。
- **猪的原图 mask 内高响应 0.446**（TruFor 0.0004）；PIM 编辑图 IoU 0.539 主要来自对猪本身的响应，不是编辑特异定位。三角字母原图 mask 内仅 0.0002，PIM 编辑 IoU 0.271（TruFor 0.293），没有更准。

## 未编辑原图的 PIM 高响应

| pair | 总高响应 | 水印区内 | 水印区外 | PIM 原图 mask 内 | TruFor 原图 mask 内 |
|---|---:|---:|---:|---:|---:|
| `eb_gen_029_pig` | 0.162 | 0.512 | 0.158 | 0.446 | 0.000 |
| `eb_gen_025_dog` | 0.002 | 0.006 | 0.002 | 0.000 | 0.001 |
| `eb_gen_015_sawfish` | 0.004 | 0.459 | 0.000 | 0.000 | 0.000 |
| `eb_gen_064_triangle` | 0.021 | 0.486 | 0.017 | 0.000 | 0.072 |
| `eb_gen_114_three` | 0.017 | 0.576 | 0.013 | 0.023 | 0.788 |

## 产物

`heatmaps/<pair>.jpg` 为 7 栏并排图（原图/编辑图/mask/TruFor 原图/PIM 原图/TruFor 编辑图/PIM 编辑图）；`focus_pig.jpg`、`focus_triangle.jpg` 为编辑区裁剪；`sawfish_watermark.jpg` 为锯鳐原图水印区裁剪。

## 边界

本轮只做 5 对独立定位对照；PIM 无图级 score，不与 TruFor score 相加或平均；未改 Agent、阈值、深判或训练。
