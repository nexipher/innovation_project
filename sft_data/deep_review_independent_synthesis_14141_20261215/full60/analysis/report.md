# §14.141 报告层修复 + 完整 60 图深判回归对照

## 1. 运行范围与配置
- 新完整深判：/root/autodl-tmp/innovation_project/sft_data/deep_review_independent_synthesis_14141_20261215/full60/batch1+2，样本范围 60 张 JPEG-q95（原 §14.138 samples_60.json；真值按 sample_id）。
- 配置：Qwen3-VL-8B-Instruct Base（0c351dd0）、无 LoRA、BF16、greedy、non-thinking、FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true、PROBE/TruFor/PIM、匿名证据路径、调查 max_new_tokens=2048、独立 synthesis max_new_tokens=1024、baseline60 缓存。
- 对照范围：§14.138 C 完整 60；§14.130 F60 历史基线完整 60；§14.139 focus8 仅 8 张子集（同时列出新完整运行同 8 张子集与 §14.138 同 8 张子集，避免把不同范围混为一谈）。
- 运行失败：0；弃权与失败计入总分母。

## 2. 统一比较表（总体与局部）

| 版本/范围 | 总体正确 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | 未编辑局部对 | 同时判对 | bbox IoU | pixel IoU | 专家调用 | 调查耗时s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| §14.130 F60（60） | 53/60 | 3 | 2/24 | 33/36 | 9/18 | 4/42 | 28/42 | 36/60 | 0.3540 | 0.3169 | 126 | 7509.5 |
| §14.138 C60（60） | 51/60 | 5 | 2/24 | 31/36 | 8/18 | 2/42 | 32/42 | 37/60 | 0.3472 | 0.2998 | 126 | 7491.5 |
| §14.139 focus8（8） | 8/8 | 0 | 0/1 | 7/7 | 3/4 | 1/4 | 3/4 | 6/8 | 0.5496 | 0.4944 | 21 | 1293.6 |
| §14.138 同8子集（8） | 8/8 | 0 | 0/1 | 7/7 | 3/4 | 1/4 | 3/4 | 6/8 | 0.5496 | 0.4944 | 21 | 1220.4 |
| 本轮 V3 完整60（60） | 53/60 | 4 | 2/24 | 34/36 | 12/18 | 3/42 | 30/42 | 40/60 | 0.4578 | 0.4079 | 123 | 6392.15 |
| 本轮 V3 同8子集（8） | 7/8 | 0 | 0/1 | 6/7 | 3/4 | 0/4 | 4/4 | 6/8 | 0.6079 | 0.5189 | 18 | 1275.5 |

> 本轮 V3 的专家调用/调查耗时仅统计调查阶段；独立 synthesis 单列见下。

### 2.1 本轮五数据集
| 数据集 | n | 总体正确 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | 同时判对 | bbox IoU | pixel IoU |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| AutoSplice | 12 | 9/12 | 2 | 1/6 | 6/6 | 3/6 | 0/6 | 6/12 | 0.2717 | 0.2452 |
| Columbia | 12 | 12/12 | 0 | 0/6 | 6/6 | 6/6 | 0/6 | 10/12 | 0.8752 | 0.7516 |
| EditBench | 12 | 11/12 | 0 | 0/0 | 11/12 | 3/6 | 1/6 | 6/12 | 0.2266 | 0.2269 |
| GenImage | 12 | 10/12 | 2 | 0/6 | 5/6 | 0/0 | 1/12 | 7/12 | — | — |
| MNW | 12 | 11/12 | 0 | 1/6 | 6/6 | 0/0 | 1/12 | 11/12 | — | — |

## 3. 自主调用、LAST CHECK 与 PIM
- 首调：{'probe': 55, 'trufor': 5}；单/双/三专家：4/49/7；专家总调用 123（均值 2.05）；模型轮次 292（均值 4.867）。
- PIM：调用样本 8，首调 0，非首调复核 8，指定复核区域 1，其中同区支持为真 0，独立候选 4；PIM 调用前后局部改变 1、总体改变 0；PIM 样本最终局部正确 1/8、总体正确 6/8。
- LAST CHECK：触发样本 57，触发 105 次；触发后补测动作 60（工具 {'trufor': 55, 'pim': 5}）；检查记录 134（种类 {'closing_consistency': 16, 'coverage_review': 57, 'candidate_exclusion': 36, 'closing_gap': 12, 'local_closing': 13}）。
- 本地测量覆盖：60/60；编辑图覆盖 18/18；未编辑覆盖 42/42。

## 4. 工程稳定性与独立 synthesis
- 调查阶段：截断 9、格式重试 9、protocol violations 0、verdict_validation_failed 0、evidence_check failed 0、files 0；halting_reason {'model_concluded': 60}。
- 独立 synthesis：{'completed': 60}；冻结字段保持 60/60、证据链保持 60/60；平均 257.5 中文字符（184–373）；自动检查 defect 0/warning 0 {}；术语泄漏 7 张；语义检查命中 0 张 []。
- 耗时/token（60 张调查阶段）：调查 6392.15s + 独立 synthesis 624.54s = 7020.64s；调查 generated/input 123111/4869473；synthesis generated/input 13236/528456；总 generated/input 136347/5397929。

## 5. 与 §14.138 C60 的逐图变化
- 总体新增判对 5：['genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95', 'autosplice__41587__edited', 'columbia__canong3_canonxt_sub_15__edited', 'eb_gen_081_ostrich__original', 'eb_gen_110_gecko__edited']
- 总体丢失判对 3：['genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95', 'autosplice__51724__authentic', 'eb_gen_016_letter_style_real__original']
- 局部新增 Tampered 5：['autosplice__44747__edited', 'autosplice__41587__edited', 'autosplice__67476__edited', 'columbia__canong3_canonxt_sub_15__edited', 'eb_gen_081_ostrich__edited']
- 局部丢失 Tampered 1：['eb_gen_026_bird__edited']
- 局部新增 FP 2：['genimage__SD15__836_sdv5_00039__q95', 'eb_gen_081_ostrich__original']
- 局部移除 FP 1：['eb_gen_016_letter_style_real__original']
- 调用路径变化 16：['genimage__SD15__836_sdv5_00039__q95', 'genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95', 'genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95', 'mnw__Real__DIV2K_valid_HR__0814__q95', 'mnw__Real__DIV2K_valid_HR__0808__q95', 'autosplice__44747__edited', 'autosplice__51724__authentic', 'columbia__canonxt_kodakdcs330_sub_19__authentic', 'columbia__canonxt_kodakdcs330_sub_11__authentic', 'columbia__canong3_kodakdcs330_sub_04__edited', 'columbia__canong3_kodakdcs330_sub_13__edited', 'eb_gen_045_letter_style_outdoor__edited', 'eb_gen_026_bird__edited', 'eb_gen_016_letter_style_real__original', 'eb_gen_024_cat__original', 'eb_gen_024_cat__edited']

| # | sample | 真值 | §14.138 总体/局部 | 本轮 总体/局部 | 变化 | 路径（旧→新） | 局部IoU旧→新 | synthesis语义提示 |
|---:|---|---|---|---|---|---|---|---|
| 1 | `autosplice__41587__authentic` | Real/Not tampered | Real/Not tampered | Real/Not tampered | — | probe>trufor→probe>trufor | None→None |  |
| 2 | `autosplice__41587__edited` | Fake/Tampered | Real/Not tampered | Fake/Tampered | 总体、局部 | probe>trufor→probe>trufor | 0.0→0.659 |  |
| 3 | `autosplice__44747__authentic` | Real/Not tampered | Uncertain/Not tampered | Uncertain/Not tampered | — | probe>trufor→probe>trufor | None→None |  |
| 4 | `autosplice__44747__edited` | Fake/Tampered | Fake/Uncertain | Fake/Tampered | 局部、路径 | probe>trufor>pim→probe>trufor | 0.0→0.8034 |  |
| 5 | `autosplice__51724__authentic` | Real/Not tampered | Real/Uncertain | Uncertain/Uncertain | 总体、路径 | trufor>probe→trufor>pim | None→None |  |
| 6 | `autosplice__51724__edited` | Fake/Tampered | Fake/Not tampered | Fake/Not tampered | — | probe>trufor→probe>trufor | 0.0→0.0 |  |
| 7 | `autosplice__55762__authentic` | Real/Not tampered | Real/Not tampered | Real/Not tampered | — | probe>trufor→probe>trufor | None→None |  |
| 8 | `autosplice__55762__edited` | Fake/Tampered | Fake/Not tampered | Fake/Not tampered | — | probe>trufor→probe>trufor | 0.0→0.0 |  |
| 9 | `autosplice__63067__authentic` | Real/Not tampered | Real/Not tampered | Real/Not tampered | — | probe>trufor→probe>trufor | None→None |  |
| 10 | `autosplice__63067__edited` | Fake/Tampered | Fake/Not tampered | Fake/Not tampered | — | probe>trufor→probe>trufor | 0.0→0.0 |  |
| 11 | `autosplice__67476__authentic` | Real/Not tampered | Fake/Uncertain | Fake/Uncertain | — | probe>trufor→probe>trufor | None→None |  |
| 12 | `autosplice__67476__edited` | Fake/Tampered | Fake/Uncertain | Fake/Tampered | 局部 | probe>trufor→probe>trufor | 0.0→0.1675 |  |
| 13 | `columbia__canong3_canonxt_sub_15__authentic` | Real/Not tampered | Real/Not tampered | Real/Not tampered | — | probe>trufor→probe>trufor | None→None |  |
| 14 | `columbia__canong3_canonxt_sub_15__edited` | Fake/Tampered | Real/Not tampered | Fake/Tampered | 总体、局部 | probe>trufor→probe>trufor | 0.0→0.3577 |  |
| 15 | `columbia__canong3_kodakdcs330_sub_04__authentic` | Real/Not tampered | Real/Not tampered | Real/Not tampered | — | probe>trufor→probe>trufor | None→None |  |
| 16 | `columbia__canong3_kodakdcs330_sub_04__edited` | Fake/Tampered | Fake/Tampered | Fake/Tampered | 路径 | probe>trufor→trufor | 0.9813→0.9813 |  |
| 17 | `columbia__canong3_kodakdcs330_sub_13__authentic` | Real/Not tampered | Real/Not tampered | Real/Not tampered | — | probe>trufor→probe>trufor | None→None |  |
| 18 | `columbia__canong3_kodakdcs330_sub_13__edited` | Fake/Tampered | Fake/Tampered | Fake/Tampered | 路径 | probe>trufor>pim→probe>trufor | 0.984→0.984 |  |
| 19 | `columbia__canong3_kodakdcs330_sub_18__authentic` | Real/Not tampered | Real/Not tampered | Real/Not tampered | — | probe>trufor→probe>trufor | None→None |  |
| 20 | `columbia__canong3_kodakdcs330_sub_18__edited` | Fake/Tampered | Fake/Tampered | Fake/Tampered | — | trufor→trufor | 0.9814→0.9814 |  |
| 21 | `columbia__canonxt_kodakdcs330_sub_11__authentic` | Real/Not tampered | Real/Not tampered | Real/Uncertain | 局部、路径 | probe>trufor→probe>trufor>pim | None→None |  |
| 22 | `columbia__canonxt_kodakdcs330_sub_11__edited` | Fake/Tampered | Fake/Tampered | Fake/Tampered | — | trufor→trufor | 0.9571→0.9571 |  |
| 23 | `columbia__canonxt_kodakdcs330_sub_19__authentic` | Real/Not tampered | Real/Not tampered | Real/Uncertain | 局部、路径 | probe>trufor→probe>trufor>pim | None→None |  |
| 24 | `columbia__canonxt_kodakdcs330_sub_19__edited` | Fake/Tampered | Fake/Tampered | Fake/Tampered | — | trufor→trufor | 0.9894→0.9894 |  |
| 25 | `eb_gen_016_letter_style_real__edited` | Fake/Tampered | Fake/Tampered | Fake/Tampered | — | probe>trufor→probe>trufor | 0.1417→0.1417 |  |
| 26 | `eb_gen_016_letter_style_real__original` | Fake/Not tampered | Fake/Tampered | Real/Not tampered | 总体、局部、路径 | probe>trufor>pim→probe>trufor | None→None |  |
| 27 | `eb_gen_024_cat__edited` | Fake/Tampered | Fake/Tampered | Fake/Tampered | 路径 | probe>trufor>pim→probe>trufor | 0.6443→0.6443 |  |
| 28 | `eb_gen_024_cat__original` | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | 局部、路径 | probe>trufor>pim→probe>trufor | None→None |  |
| 29 | `eb_gen_026_bird__edited` | Fake/Tampered | Fake/Tampered | Fake/Uncertain | 局部、路径 | probe>trufor→probe>trufor>pim | 0.5702→0.0 |  |
| 30 | `eb_gen_026_bird__original` | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | — | probe>trufor>pim→probe>trufor>pim | None→None |  |
| 31 | `eb_gen_045_letter_style_outdoor__edited` | Fake/Tampered | Fake/Not tampered | Fake/Not tampered | 路径 | probe>trufor>pim→probe>trufor | 0.0→0.0 |  |
| 32 | `eb_gen_045_letter_style_outdoor__original` | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | — | probe>trufor→probe>trufor | None→None |  |
| 33 | `eb_gen_081_ostrich__edited` | Fake/Tampered | Fake/Not tampered | Fake/Tampered | 局部 | probe>trufor→probe>trufor | 0.0→0.5734 |  |
| 34 | `eb_gen_081_ostrich__original` | Fake/Not tampered | Uncertain/Not tampered | Fake/Tampered | 总体、局部 | probe>trufor→probe>trufor | None→None |  |
| 35 | `eb_gen_110_gecko__edited` | Fake/Tampered | Uncertain/Not tampered | Fake/Not tampered | 总体 | probe>trufor→probe>trufor | 0.0→0.0 |  |
| 36 | `eb_gen_110_gecko__original` | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered | 局部 | probe>trufor→probe>trufor | None→None |  |
| 37 | `genimage__ADM__161_adm_85__q95` | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | — | probe>trufor→probe>trufor | None→None |  |
| 38 | `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95` | Fake/Not tampered | Uncertain/Not tampered | Uncertain/Uncertain | 局部 | probe>trufor→probe>trufor | None→None |  |
| 39 | `genimage__Midjourney__303_midjourney_198__q95` | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | — | probe>trufor→probe>trufor | None→None |  |
| 40 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | 总体、局部、路径 | probe>trufor→probe>trufor>pim | None→None |  |
| 41 | `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95` | Real/Not tampered | Uncertain/Uncertain | Real/Not tampered | 总体、局部 | probe>trufor→probe>trufor | None→None |  |
| 42 | `genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95` | Real/Not tampered | Real/Not tampered | Real/Not tampered | — | probe>trufor→probe>trufor | None→None |  |
| 43 | `genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95` | Real/Not tampered | Real/Not tampered | Real/Not tampered | — | probe>trufor→probe>trufor | None→None |  |
| 44 | `genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95` | Real/Not tampered | Real/Not tampered | Real/Not tampered | — | probe>trufor→probe>trufor | None→None |  |
| 45 | `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95` | Real/Not tampered | Real/Not tampered | Real/Uncertain | 局部、路径 | probe>trufor→probe>trufor>pim | None→None |  |
| 46 | `genimage__SD14__977_sdv4_00143__q95` | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | — | probe>trufor→probe>trufor | None→None |  |
| 47 | `genimage__SD15__836_sdv5_00039__q95` | Fake/Not tampered | Fake/Not tampered | Fake/Tampered | 局部、路径 | probe>trufor→probe>trufor>pim | None→None |  |
| 48 | `genimage__Wukong__425_wukong_image188__q95` | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | — | probe>trufor→probe>trufor | None→None |  |
| 49 | `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95` | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered | 局部 | probe>trufor→probe>trufor | None→None |  |
| 50 | `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95` | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | — | probe>trufor→probe>trufor | None→None |  |
| 51 | `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95` | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | — | probe>trufor→probe>trufor | None→None |  |
| 52 | `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95` | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | — | probe>trufor→probe>trufor | None→None |  |
| 53 | `mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95` | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | — | probe>trufor→probe>trufor | None→None |  |
| 54 | `mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95` | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered | 局部 | probe>trufor→probe>trufor | None→None |  |
| 55 | `mnw__Real__DIV2K_valid_HR__0808__q95` | Real/Not tampered | Real/Not tampered | Real/Not tampered | 路径 | probe>trufor>pim→probe>trufor | None→None |  |
| 56 | `mnw__Real__DIV2K_valid_HR__0814__q95` | Real/Not tampered | Real/Not tampered | Real/Not tampered | 路径 | probe>trufor>pim→probe>trufor | None→None |  |
| 57 | `mnw__Real__DIV2K_valid_HR__0824__q95` | Real/Not tampered | Real/Uncertain | Real/Not tampered | 局部 | probe>trufor→probe>trufor | None→None |  |
| 58 | `mnw__Real__DIV2K_valid_HR__0857__q95` | Real/Not tampered | Fake/Tampered | Fake/Tampered | — | probe>trufor→probe>trufor | None→None |  |
| 59 | `mnw__Real__DIV2K_valid_HR__0858__q95` | Real/Not tampered | Real/Not tampered | Real/Not tampered | — | probe>trufor→probe>trufor | None→None |  |
| 60 | `mnw__Real__DIV2K_valid_HR__0879__q95` | Real/Not tampered | Real/Not tampered | Real/Not tampered | — | probe>trufor→probe>trufor | None→None |  |

## 6. Focus 8 明细（§14.139 对照 + 本轮同 8 张）

- `eb_gen_016_letter_style_real__original`：真值 Fake/Not tampered；§14.138 Fake/Tampered；§14.139 Fake/Tampered；本轮 Real/Not tampered；路径 ['probe', 'trufor', 'pim'] / ['probe', 'trufor', 'pim'] / ['probe', 'trufor']
- `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95`：真值 Fake/Not tampered；§14.138 Fake/Not tampered；§14.139 Fake/Not tampered；本轮 Fake/Not tampered；路径 ['probe', 'trufor'] / ['probe', 'trufor'] / ['probe', 'trufor']
- `mnw__Real__DIV2K_valid_HR__0879__q95`：真值 Real/Not tampered；§14.138 Real/Not tampered；§14.139 Real/Not tampered；本轮 Real/Not tampered；路径 ['probe', 'trufor'] / ['probe', 'trufor'] / ['probe', 'trufor']
- `autosplice__44747__edited`：真值 Fake/Tampered；§14.138 Fake/Uncertain；§14.139 Fake/Uncertain；本轮 Fake/Tampered；路径 ['probe', 'trufor', 'pim'] / ['probe', 'trufor', 'pim'] / ['probe', 'trufor']
- `eb_gen_024_cat__edited`：真值 Fake/Tampered；§14.138 Fake/Tampered；§14.139 Fake/Tampered；本轮 Fake/Tampered；路径 ['probe', 'trufor', 'pim'] / ['probe', 'trufor', 'pim'] / ['probe', 'trufor']
- `eb_gen_026_bird__edited`：真值 Fake/Tampered；§14.138 Fake/Tampered；§14.139 Fake/Tampered；本轮 Fake/Uncertain；路径 ['probe', 'trufor'] / ['probe', 'trufor'] / ['probe', 'trufor', 'pim']
- `eb_gen_026_bird__original`：真值 Fake/Not tampered；§14.138 Fake/Not tampered；§14.139 Fake/Not tampered；本轮 Fake/Not tampered；路径 ['probe', 'trufor', 'pim'] / ['probe', 'trufor', 'pim'] / ['probe', 'trufor', 'pim']
- `columbia__canong3_kodakdcs330_sub_13__edited`：真值 Fake/Tampered；§14.138 Fake/Tampered；§14.139 Fake/Tampered；本轮 Fake/Tampered；路径 ['probe', 'trufor', 'pim'] / ['probe', 'trufor', 'pim'] / ['probe', 'trufor']
