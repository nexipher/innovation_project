# 快判 Real 结案条件对照（20 张 JPEG-q95）

- 基线变体：`baseline`（`fast_real_guard=False`）
- 对照变体：`guard`（仅在模型准备判 Real 时增加一次结案检查）
- 样本：sft_data/dual_mode20_20261130/manifest.json；同一 Base Qwen、PROBE、TruFor、阈值、轮数/调用预算和 TruFor 缓存。
- 本轮 baseline 是接口解耦后的当前 fast 版本，不是 §14.7 的旧 fast；两组只在本轮内比较。
- 弃权计入 20 分母并单列；篡改图检出指总体判 Fake。

## 指标

| 指标 | baseline | guard | 变化 |
|---|---:|---:|---:|
| 总体判对/20 | 11 | 11 | +0 |
| 弃权 | 0 | 2 | +2 |
| coverage | 1.0 | 0.9 | -0.1000 |
| 真图误报/8 | 3 | 3 | +0 |
| 篡改图检出/8 | 2 | 2 | +0 |
| 篡改图漏检（Real）/8 | 6 | 4 | -2 |
| 生成图检出/4 | 4 | 4 | +0 |
| 调用总数/均值 | 20/1 | 30/1.5 | +10 |
| 总耗时/均值 | 319.3/15.96 | 470.7/23.54 | +151.4 s |
| guard 触发/跟进 | — | 11/10 | — |

## 历史漏检 5 张

| sample | PROBE | TruFor | baseline 判定/调用 | guard 判定/调用 | 类别 |
|---|---:|---:|---|---|---|
| `pair_55810_forged` | 0.0025 | 0.9873 | Real / 1 | Uncertain / 2 | changed_to_abstain |
| `pair_53693_forged` | 0.0012 | 0.5517 | Real / 1 | Real / 2 | still_missed |
| `pair_41145_forged` | 0.3303 | 0.5488 | Real / 1 | Real / 2 | still_missed |
| `pair_67038_forged` | 0.0004 | 0.9911 | Real / 1 | Uncertain / 2 | changed_to_abstain |
| `pair_55526_forged` | 0.0010 | 0.9866 | Real / 1 | Real / 2 | still_missed |

## 结论

- 历史漏检 5 张：补测后判对 **0**，改为弃权 **2**，仍漏检 **3**。另有 `pair_72394_forged` 仍为 Real，因此篡改图 Real 漏检为 6→4。
- 总体判对不变（11→11）；弃权 0→2；真图误报 3→3。
- 多调用 10 次（真实图 4 次，篡改图 6 次），多耗时 151.4 s。
- 首轮 planning 未提出具体局部疑点的图：**20/20**。本批 guard 的补测主要由低整图分触发，而不是视觉局部疑点。
- `55810_forged`/`67038_forged` 在 TruFor 高响应后改为 Uncertain；`53693_forged`/`41145_forged`/`55526_forged` 仍判 Real（TruFor 0.552/0.549/0.987，模型以可靠性低、中或高响应区域无内容变化为由维持 Real）。本轮没有把任何一张历史漏检改为 Fake，因此“漏检”减少来自改为弃权，不是来自补测后判对。


## 逐图

| sample | 类别 | 首调 | 首轮疑点 | 补测 | baseline | guard | 耗时 s |
|---|---|---|---|---|---|---|---:|
| `pair_72394_authentic` | authentic | probe | Suspected Region: none / Suspected Anomalies: 无明显局部编辑痕迹，画面整体呈现相机拍摄的自然噪点和动态范围压缩效果，未见明显AI... | — | Real (1) | Real (1) | 54.4/42.3 |
| `pair_72394_forged` | forged | probe | Suspected Region: none / Suspected Anomalies: 无明显局部编辑痕迹，画面整体呈现自然的夜间拍摄效果，未见明显拼接、重复纹理或异常光影。 | trufor | Real (1) | Real (2) | 14.5/30.7 |
| `pair_55810_authentic` | authentic | probe | Suspected Region: none / Suspected Anomalies: 无明显异常，图像整体呈现自然拍摄特征。 | trufor | Real (1) | Real (2) | 12.3/28.4 |
| `pair_55810_forged` | forged | probe | Suspected Region: none / Suspected Anomalies: 无明显异常。 | trufor | Real (1) | Uncertain (2) | 12.1/29.6 |
| `pair_53693_authentic` | authentic | probe | Suspected Region: none / Suspected Anomalies: 无明显局部编辑痕迹或AI生成伪影。画面边缘和车辆细节未见异常重复纹理、不自然边界或... | trufor | Real (1) | Real (2) | 14.3/29.2 |
| `pair_53693_forged` | forged | probe | Suspected Region: none / Suspected Anomalies: 无明显异常，图像细节自然，未发现局部编辑或添加痕迹。 | trufor | Real (1) | Real (2) | 13.5/30.7 |
| `pair_41145_authentic` | authentic | probe | Suspected Region: none / Suspected Anomalies: 无明显异常，图像整体符合标准证件照或警局照风格，未见明显拼接、重绘或AI生成痕迹。 | — | Fake (1) | Fake (1) | 13.6/13.5 |
| `pair_41145_forged` | forged | probe | Suspected Region: none / Suspected Anomalies: 无明显异常，图像整体符合标准证件照或警局照特征，未见明显拼接、重绘或AI生成痕迹。 | trufor | Real (1) | Real (2) | 13.0/29.0 |
| `pair_67038_authentic` | authentic | probe | Suspected Region: none / Suspected Anomalies: 无明显异常，图像整体呈现自然拍摄特征，未见明显AI生成或局部编辑痕迹。 | trufor | Real (1) | Real (2) | 13.3/28.8 |
| `pair_67038_forged` | forged | probe | Suspected Region: none / Suspected Anomalies: 无明显异常，图像整体自然，未见明显拼接、重复纹理或不自然的边缘。 | trufor | Real (1) | Uncertain (2) | 13.2/28.6 |
| `pair_54540_authentic` | authentic | probe | Suspected Region: none / Suspected Anomalies: 无明显异常，图像细节自然，边缘清晰，无可见的AI生成痕迹或局部编辑迹象。 | — | Fake (1) | Fake (1) | 14.4/14.5 |
| `pair_54540_forged` | forged | probe | Suspected Region: none / Suspected Anomalies: 无明显异常，图像细节自然，未发现明显的AI生成痕迹或局部编辑迹象。 | — | Fake (1) | Fake (1) | 14.1/14.2 |
| `pair_59071_authentic` | authentic | probe | Suspected Region: none / Suspected Anomalies: 无明显异常，图像整体呈现自然拍摄特征，未见明显AI生成或局部篡改痕迹。 | — | Fake (1) | Fake (1) | 14.0/14.2 |
| `pair_59071_forged` | forged | probe | Suspected Region: none / Suspected Anomalies: 无明显异常，图像细节连贯，未见明显AI生成痕迹或局部篡改迹象。 | — | Fake (1) | Fake (1) | 13.9/14.3 |
| `pair_55526_authentic` | authentic | probe | Suspected Region: none / Suspected Anomalies: 无明显异常，图像细节清晰，边缘过渡自然，未见明显AI生成的伪影或局部编辑痕迹。 | trufor | Real (1) | Real (2) | 14.5/29.6 |
| `pair_55526_forged` | forged | probe | Suspected Region: none / Suspected Anomalies: 无明显异常，图像整体呈现自然的摄影质感，未见明显AI生成或局部篡改的迹象。 | trufor | Real (1) | Real (2) | 14.0/29.7 |
| `gen_adm_508` | generated | probe | Suspected Region: none / Suspected Anomalies: 无明显异常，图像整体符合相机拍摄特征，无明显局部编辑或AI生成痕迹。 | — | Fake (1) | Fake (1) | 13.7/13.8 |
| `gen_biggan_538` | generated | probe | Suspected Region: none / Suspected Anomalies: 未发现明显的局部编辑痕迹或异常纹理，如重复图案、不自然的边缘或不一致的光影。建筑结... | — | Fake (1) | Fake (1) | 15.3/15.4 |
| `gen_midjourney_165` | generated | probe | Suspected Region: none / Suspected Anomalies: 无明显异常，图像细节自然，未见明显AI生成或局部编辑痕迹。 | — | Fake (1) | Fake (1) | 15.0/18.3 |
| `gen_sd15_352` | generated | probe | Suspected Region: none / Suspected Anomalies: 无明显异常，动物形态与自然环境协调，未见明显拼接或局部篡改痕迹。 | — | Fake (1) | Fake (1) | 16.1/16.1 |
