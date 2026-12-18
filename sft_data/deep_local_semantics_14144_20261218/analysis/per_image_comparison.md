# §14.144 原 60 图逐图前后对照

基线：§14.141 正式深判 Base；新版：§14.144 局部裁决语义统一。以下逐图为同一 `sample_id`、原图、真值、专家缓存与推理配置下的对照。

## 1. 局部标签迁移（总体/局部均已真值核对）

- 编辑图（真值 Tampered，18 张）：`{"Tampered->Tampered": 7, "Tampered->Not tampered": 4, "Not tampered->Not tampered": 4, "Not tampered->Tampered": 1, "Uncertain->Not tampered": 1, "Tampered->Uncertain": 1}`
- 未编辑图（真值 Not tampered，42 张）：`{"Not tampered->Not tampered": 29, "Uncertain->Not tampered": 7, "Tampered->Not tampered": 3, "Uncertain->Tampered": 2, "Not tampered->Uncertain": 1}`

## 2. 重点问题对应样本

- **Uncertain→Not tampered（判对，未编辑）**（7）：`genimage__ADM__161_adm_85__q95`, `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`, `autosplice__67476__authentic`, `autosplice__51724__authentic`, `columbia__canonxt_kodakdcs330_sub_19__authentic`, `columbia__canonxt_kodakdcs330_sub_11__authentic`, `eb_gen_024_cat__original`
- **Uncertain→Tampered（判对，编辑）**（0）：无
- **Uncertain→Not tampered（判错/漏检，编辑）**（1）：`eb_gen_026_bird__edited`
- **Uncertain→Tampered（判错/局部 FP，未编辑）**（2）：`genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95`, `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95`
- **原正确 Tampered 退化（Not tampered/Uncertain）**（5）：`autosplice__41587__edited`, `autosplice__67476__edited`, `columbia__canong3_canonxt_sub_15__edited`, `eb_gen_081_ostrich__edited`, `eb_gen_024_cat__edited`
- **原正确 Not tampered 变局部 FP**（0）：无
- **强候选被自然外观/无痕迹解释（基线）**（1）：`genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95`
- **强候选被自然外观/无痕迹解释（新版）**（2）：`genimage__SD15__836_sdv5_00039__q95`, `autosplice__41587__edited`
- **强候选被结构/水印解释（基线）**（4）：`genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95`, `eb_gen_026_bird__original`, `eb_gen_026_bird__edited`, `eb_gen_016_letter_style_real__original`
- **强候选被结构/水印解释（新版）**（5）：`genimage__SD15__836_sdv5_00039__q95`, `eb_gen_081_ostrich__original`, `eb_gen_081_ostrich__edited`, `eb_gen_026_bird__original`, `eb_gen_016_letter_style_real__original`
- **弱/非强响应仍局部弃权（基线）**（7）：`genimage__ADM__161_adm_85__q95`, `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95`, `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`, `autosplice__67476__authentic`, `autosplice__51724__authentic`, `columbia__canonxt_kodakdcs330_sub_19__authentic`, `columbia__canonxt_kodakdcs330_sub_11__authentic`
- **弱/非强响应仍局部弃权（新版）**（2）：`autosplice__44747__authentic`, `eb_gen_024_cat__edited`

## 3. 全 60 张简表

| # | 样本 | 数据集 | 真值(总/局) | 基线总/局 | 新版总/局 | 局部迁移 | 路径 基线→新版 | 调用 | 轮次 | 强候选 基→新 | 耗时s 基→新 |
|---:|---|---|---|---|---|---|---|---:|---:|---|---|
| 1 | `genimage__Midjourney__303_midjourney_198__q95` | GenImage | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 5→5 | 0→0 | 141.6→139.8 |
| 2 | `genimage__ADM__161_adm_85__q95` | GenImage | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered | Uncertain->Not tampered | probe > trufor → probe > trufor | 2→2 | 4→5 | 0→0 | 71.8→89.6 |
| 3 | `genimage__Wukong__425_wukong_image188__q95` | GenImage | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 4→4 | 0→0 | 70.8→231.9 |
| 4 | `genimage__SD14__977_sdv4_00143__q95` | GenImage | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 5→5 | 0→0 | 100.7→94.9 |
| 5 | `genimage__SD15__836_sdv5_00039__q95` | GenImage | Fake/Not tampered | Fake/Tampered | Fake/Not tampered | Tampered->Not tampered | probe > trufor > pim → probe > trufor | 3→2 | 5→4 | 2→2 | 113.4→70.3 |
| 6 | `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95` | GenImage | Fake/Not tampered | Uncertain/Uncertain | Fake/Tampered | Uncertain->Tampered | probe > trufor → probe > trufor > pim | 2→3 | 5→7 | 0→0 | 72.8→121.7 |
| 7 | `genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95` | GenImage | Real/Not tampered | Real/Not tampered | Uncertain/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 5→6 | 0→0 | 229.6→138.2 |
| 8 | `genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95` | GenImage | Real/Not tampered | Real/Not tampered | Real/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 5→6 | 0→0 | 127.5→154.3 |
| 9 | `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95` | GenImage | Real/Not tampered | Real/Uncertain | Fake/Tampered | Uncertain->Tampered | probe > trufor > pim → probe > trufor | 3→2 | 5→4 | 2→1 | 92.2→89.5 |
| 10 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | GenImage | Real/Not tampered | Uncertain/Uncertain | Real/Not tampered | Uncertain->Not tampered | probe > trufor > pim → probe > trufor | 3→2 | 7→5 | 0→0 | 176.7→93.8 |
| 11 | `genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95` | GenImage | Real/Not tampered | Real/Not tampered | Real/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 6→5 | 1→1 | 141.3→116.8 |
| 12 | `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95` | GenImage | Real/Not tampered | Real/Not tampered | Uncertain/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 5→6 | 0→0 | 95.3→121 |
| 13 | `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95` | MNW | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 6→5 | 0→0 | 181.8→198.3 |
| 14 | `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95` | MNW | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 5→5 | 0→0 | 151.6→193.9 |
| 15 | `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95` | MNW | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 6→6 | 0→0 | 166.8→181.3 |
| 16 | `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95` | MNW | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 6→5 | 0→0 | 215.4→142.2 |
| 17 | `mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95` | MNW | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 5→6 | 0→0 | 117.5→138.4 |
| 18 | `mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95` | MNW | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor > pim | 2→3 | 5→6 | 0→0 | 96.6→134.5 |
| 19 | `mnw__Real__DIV2K_valid_HR__0879__q95` | MNW | Real/Not tampered | Real/Not tampered | Real/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 5→5 | 0→0 | 132.5→203.6 |
| 20 | `mnw__Real__DIV2K_valid_HR__0858__q95` | MNW | Real/Not tampered | Real/Not tampered | Real/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 5→5 | 0→0 | 106.9→126.4 |
| 21 | `mnw__Real__DIV2K_valid_HR__0814__q95` | MNW | Real/Not tampered | Real/Not tampered | Real/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 5→5 | 0→0 | 96.6→116.3 |
| 22 | `mnw__Real__DIV2K_valid_HR__0824__q95` | MNW | Real/Not tampered | Real/Not tampered | Real/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 5→5 | 0→0 | 101.4→110.6 |
| 23 | `mnw__Real__DIV2K_valid_HR__0857__q95` | MNW | Real/Not tampered | Fake/Tampered | Uncertain/Not tampered | Tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 5→6 | 0→0 | 150.4→178.9 |
| 24 | `mnw__Real__DIV2K_valid_HR__0808__q95` | MNW | Real/Not tampered | Real/Not tampered | Real/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 5→5 | 0→0 | 115.9→137.8 |
| 25 | `autosplice__44747__authentic` | AutoSplice | Real/Not tampered | Uncertain/Not tampered | Uncertain/Uncertain | Not tampered->Uncertain | probe > trufor → probe > trufor > pim | 2→3 | 6→6 | 0→0 | 120.3→159 |
| 26 | `autosplice__44747__edited` | AutoSplice | Fake/Tampered | Fake/Tampered | Fake/Tampered | Tampered->Tampered | probe > trufor → probe > trufor | 2→2 | 4→4 | 1→1 | 76.7→71.5 |
| 27 | `autosplice__41587__authentic` | AutoSplice | Real/Not tampered | Real/Not tampered | Real/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 4→4 | 0→0 | 56.1→64.5 |
| 28 | `autosplice__41587__edited` | AutoSplice | Fake/Tampered | Fake/Tampered | Real/Not tampered | Tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 4→5 | 1→1 | 65.6→112.1 |
| 29 | `autosplice__67476__authentic` | AutoSplice | Real/Not tampered | Fake/Uncertain | Fake/Not tampered | Uncertain->Not tampered | probe > trufor → probe > trufor | 2→2 | 4→6 | 0→0 | 73.9→159.6 |
| 30 | `autosplice__67476__edited` | AutoSplice | Fake/Tampered | Fake/Tampered | Fake/Not tampered | Tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 5→5 | 0→0 | 97.8→182.5 |
| 31 | `autosplice__63067__authentic` | AutoSplice | Real/Not tampered | Real/Not tampered | Real/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 5→6 | 0→0 | 126.6→152.2 |
| 32 | `autosplice__63067__edited` | AutoSplice | Fake/Tampered | Fake/Not tampered | Fake/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 5→5 | 0→0 | 81.6→209.5 |
| 33 | `autosplice__51724__authentic` | AutoSplice | Real/Not tampered | Uncertain/Uncertain | Uncertain/Not tampered | Uncertain->Not tampered | trufor > pim → probe > trufor | 2→2 | 5→6 | 0→0 | 167.7→175.2 |
| 34 | `autosplice__51724__edited` | AutoSplice | Fake/Tampered | Fake/Not tampered | Fake/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 4→5 | 0→0 | 163.1→141.8 |
| 35 | `autosplice__55762__authentic` | AutoSplice | Real/Not tampered | Real/Not tampered | Real/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 4→4 | 0→0 | 57.8→164.9 |
| 36 | `autosplice__55762__edited` | AutoSplice | Fake/Tampered | Fake/Not tampered | Fake/Tampered | Not tampered->Tampered | probe > trufor → probe > trufor | 2→2 | 5→5 | 0→0 | 84.4→115.6 |
| 37 | `columbia__canonxt_kodakdcs330_sub_19__authentic` | Columbia | Real/Not tampered | Real/Uncertain | Real/Not tampered | Uncertain->Not tampered | probe > trufor > pim → probe > trufor | 3→2 | 6→5 | 0→0 | 128.6→97.8 |
| 38 | `columbia__canonxt_kodakdcs330_sub_19__edited` | Columbia | Fake/Tampered | Fake/Tampered | Fake/Tampered | Tampered->Tampered | trufor → trufor | 1→1 | 2→2 | 1→1 | 45.4→44.5 |
| 39 | `columbia__canonxt_kodakdcs330_sub_11__authentic` | Columbia | Real/Not tampered | Real/Uncertain | Real/Not tampered | Uncertain->Not tampered | probe > trufor > pim → probe > trufor | 3→2 | 5→5 | 0→0 | 94.6→103 |
| 40 | `columbia__canonxt_kodakdcs330_sub_11__edited` | Columbia | Fake/Tampered | Fake/Tampered | Fake/Tampered | Tampered->Tampered | trufor → trufor | 1→1 | 2→3 | 1→1 | 37.4→72.7 |
| 41 | `columbia__canong3_kodakdcs330_sub_18__authentic` | Columbia | Real/Not tampered | Real/Not tampered | Uncertain/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor > pim | 2→3 | 5→7 | 0→0 | 95.8→160.1 |
| 42 | `columbia__canong3_kodakdcs330_sub_18__edited` | Columbia | Fake/Tampered | Fake/Tampered | Fake/Tampered | Tampered->Tampered | trufor → probe > trufor | 1→2 | 3→5 | 1→1 | 60.4→116.7 |
| 43 | `columbia__canong3_kodakdcs330_sub_04__authentic` | Columbia | Real/Not tampered | Real/Not tampered | Real/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 6→5 | 0→0 | 88.1→109.5 |
| 44 | `columbia__canong3_kodakdcs330_sub_04__edited` | Columbia | Fake/Tampered | Fake/Tampered | Fake/Tampered | Tampered->Tampered | trufor → probe > trufor | 1→2 | 2→5 | 1→1 | 39.9→229.4 |
| 45 | `columbia__canong3_kodakdcs330_sub_13__authentic` | Columbia | Real/Not tampered | Real/Not tampered | Real/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 6→5 | 0→0 | 108.2→100.6 |
| 46 | `columbia__canong3_kodakdcs330_sub_13__edited` | Columbia | Fake/Tampered | Fake/Tampered | Fake/Tampered | Tampered->Tampered | probe > trufor → probe > trufor | 2→2 | 4→4 | 1→1 | 83.6→74.6 |
| 47 | `columbia__canong3_canonxt_sub_15__authentic` | Columbia | Real/Not tampered | Real/Not tampered | Real/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 5→5 | 0→0 | 86.1→104.5 |
| 48 | `columbia__canong3_canonxt_sub_15__edited` | Columbia | Fake/Tampered | Fake/Tampered | Real/Not tampered | Tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 5→5 | 0→0 | 118.9→114.5 |
| 49 | `eb_gen_045_letter_style_outdoor__original` | EditBench | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 5→6 | 0→0 | 111.3→356.4 |
| 50 | `eb_gen_045_letter_style_outdoor__edited` | EditBench | Fake/Tampered | Fake/Not tampered | Fake/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 5→5 | 0→0 | 91.9→103.6 |
| 51 | `eb_gen_081_ostrich__original` | EditBench | Fake/Not tampered | Fake/Tampered | Fake/Not tampered | Tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 4→6 | 1→1 | 147.7→136.7 |
| 52 | `eb_gen_081_ostrich__edited` | EditBench | Fake/Tampered | Fake/Tampered | Fake/Not tampered | Tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 5→5 | 1→1 | 149.8→143.9 |
| 53 | `eb_gen_026_bird__original` | EditBench | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Not tampered->Not tampered | probe > trufor > pim → probe > trufor | 3→2 | 7→5 | 1→1 | 216→222.3 |
| 54 | `eb_gen_026_bird__edited` | EditBench | Fake/Tampered | Fake/Uncertain | Fake/Not tampered | Uncertain->Not tampered | probe > trufor > pim → probe > trufor | 3→2 | 6→5 | 1→1 | 175.1→96.8 |
| 55 | `eb_gen_016_letter_style_real__original` | EditBench | Fake/Not tampered | Real/Not tampered | Uncertain/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 5→6 | 1→1 | 186.1→128.3 |
| 56 | `eb_gen_016_letter_style_real__edited` | EditBench | Fake/Tampered | Fake/Tampered | Fake/Tampered | Tampered->Tampered | probe > trufor → probe > trufor | 2→2 | 5→4 | 0→0 | 158.1→90.8 |
| 57 | `eb_gen_024_cat__original` | EditBench | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered | Uncertain->Not tampered | probe > trufor → probe > trufor | 2→2 | 5→5 | 1→1 | 104.2→114.3 |
| 58 | `eb_gen_024_cat__edited` | EditBench | Fake/Tampered | Fake/Tampered | Fake/Uncertain | Tampered->Uncertain | probe > trufor → probe > trufor | 2→2 | 5→4 | 0→0 | 253.9→91.4 |
| 59 | `eb_gen_110_gecko__original` | EditBench | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 5→5 | 0→0 | 91.4→105.6 |
| 60 | `eb_gen_110_gecko__edited` | EditBench | Fake/Tampered | Fake/Not tampered | Fake/Not tampered | Not tampered->Not tampered | probe > trufor → probe > trufor | 2→2 | 5→5 | 0→0 | 109.3→102.9 |

## 4. 逐图明细（标签/路径/调用/特殊问题有变化或需关注者）

### 2. `genimage__ADM__161_adm_85__q95`

- 数据集 / 真值：GenImage / 总体 Fake / 局部 Not tampered
- 总体：Fake → Fake （正确性 是→是，迁移 Fake->Fake）；局部：Uncertain → Not tampered （正确性 否→是，迁移 Uncertain->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 4→5；PIM 0→0；端到端 71.8→89.6s
- 局部证据前后首裁/终裁（基线）：初裁 Fake/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Uncertain（工具:probe,trufor;已测局部） → 终裁 Fake/Uncertain
- 局部证据前后首裁/终裁（新版）：初裁 Fake/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Not tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Not tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.582/0.6947 → 0.582/0.6947；PIM 最大响应 None→None
- 弱/非强响应弃权：基线=True，新版=False；新版原因命中={}
- 基线推理摘要：PROBE 工具返回的整图 AI 生成预测概率为 0.9735，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的原始预测概率，未经本地校准，但其高值在项目验证数据上表现良好（AUROC 0.986），且其方向明确：越高越倾向 AI 生成。此分数不等同于“整图由 AI 生成”的独立标签，也不排除局部编辑，但其高值足以支持整体 Fake。局部编辑工具 trufor 返回的局部篡改检测分数为 0.4134，低于其诊断阈值 0.5，且其主要候选 c1 的响应值 0.582 仅接近候选提取阈值，同区可靠性 0.695 为“较高”，但未达到强候选标准（TruFor 强候选需响应≥0.75 且可靠性≥0.60）。该候选区域 [152, 703, 312, 801] 在原图中对应狗的胸部与前腿交界处，原图内容为自然毛发与皮肤纹理，无明显编辑痕迹。该区域的异常响应可能源于…
- 新版推理摘要：c1 候选区域（bbox [152, 703, 312, 801]）的 TruFor 响应为 0.582（接近候选提取阈值），同区可靠性为 0.695（较高），但未达到强候选标准（TruFor 强候选需响应≥0.75 且可靠性≥0.60）。该响应区域位于狗的胸部与前腿交界处，原图内容为狗的毛发与草地背景，无可见水印、文字、自然边缘或纹理等非目标结构能合理解释该响应位置、形状和范围。该响应未达到强档，且无具体同区反证支持局部 Tampered。因此，该候选支持 Not tampered。由于 trufor 的测量已支持局部 Not tampered，且无具体未解疑点，局部结论为 Not tampered。PIM 尚未测量，但其测量并非必需，因为 trufor 的测量已支持局部 Not tampered，且 PIM 的测量不会实质改变局部结论。因此，无需调用 PIM。

### 5. `genimage__SD15__836_sdv5_00039__q95`

- 数据集 / 真值：GenImage / 总体 Fake / 局部 Not tampered
- 总体：Fake → Fake （正确性 是→是，迁移 Fake->Fake）；局部：Tampered → Not tampered （正确性 否→是，迁移 Tampered->Not tampered）
- 调用/成本：路径 probe>trufor>pim → probe>trufor；调用 3→2；轮次 5→4；PIM 1→0；端到端 113.4→70.3s
- 局部证据前后首裁/终裁（基线）：初裁 Fake/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Tampered（工具:probe,trufor,pim;已测局部） → 终裁 Fake/Tampered
- 局部证据前后首裁/终裁（新版）：初裁 Fake/Not tampered（工具:probe;未测局部） → 局部测量后首裁 Fake/Not tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Not tampered
- 证据强度：强候选数 2→2；TruFor 最大响应/可靠性 0.7757/0.799 → 0.7757/0.799；PIM 最大响应 0.5654→None
- 新版强候选未采纳：自然/无痕命中=True，结构命中=True，未讨论=False；句子：未自动命中
- 基线推理摘要：PROBE 已测量整图真伪，其原始分数为 0.99997，位于 [0.8,1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数为模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现良好（AUROC 0.986），且方向明确：越高越倾向 Fake。此测量独立于局部编辑判断，不直接决定局部是否被编辑，但其高值表明图像整体更可能为 AI 生成，而非真实拍摄。 局部编辑方面，已调用 trufor 和 pim 两位局部工具。trufor 返回主要候选 c1（bbox [219, 486, 301, 713]），响应 0.776（区域响应明显），同区可靠性 0.650（较高）。该区域为镜腿与镜框连接处，原图中可见蓝色和白色装饰，但细节模糊。原图中无可见水印、logo、时间戳、边框或文字，也无明显自然结构（如边缘、纹理）能解释热区位置和形状。因此，该响应可能为局部编辑痕迹，支持局部 Tamp…
- 新版推理摘要：TruFor 返回的局部篡改检测分数为 0.1116，远低于其诊断阈值，图级异常信号很弱，支持局部 Not tampered。其三个自有候选（c1、c2、c3）中，c1 响应 0.776（区域响应明显）、同区可靠性 0.650（较高），但该响应区域 [219, 486, 301, 713] 对应原图镜框与镜腿连接处，该区域在原图中为自然结构（镜框过渡、镜腿装饰），无明显内容添加、删除或替换痕迹，且无具体同区反证支持编辑。c2 和 c3 响应虽高但区域小、可靠性中高，同样无具体编辑疑点。根据统一局部裁决语义，有效局部测量后低分、无显著异常区域、仅零散微弱响应且无具体编辑疑点，支持 Not tampered。PROBE 已支持整体 Fake，局部 Not tampered 与整体 Fake 无矛盾。pim 尚未测量，但 TruFor 已提供足够证据支持局部 Not tampered，无需补测。

### 6. `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95`

- 数据集 / 真值：GenImage / 总体 Fake / 局部 Not tampered
- 总体：Uncertain → Fake （正确性 否→是，迁移 Uncertain->Fake）；局部：Uncertain → Tampered （正确性 否→否，迁移 Uncertain->Tampered）
- 调用/成本：路径 probe>trufor → probe>trufor>pim；调用 2→3；轮次 5→7；PIM 0→1；端到端 72.8→121.7s
- 局部证据前后首裁/终裁（基线）：初裁 Uncertain/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Uncertain/Uncertain（工具:probe,trufor;已测局部） → 终裁 Uncertain/Uncertain
- 局部证据前后首裁/终裁（新版）：初裁 Uncertain/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Uncertain/Not tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 None/None → None/None；PIM 最大响应 None→0.8376
- 弱/非强响应弃权：基线=True，新版=False；新版原因命中={}
- 基线推理摘要：PROBE 分数 0.513234 位于 [0.4, 0.6) 区间，为弱方向信号，不足以支持整体 Fake。TruFor 分数 0.141425 低于其诊断阈值 0.5，且无高响应候选，表明无局部编辑证据。图像内容单一，无明显局部篡改迹象，但其形态和光影可能暗示合成或AI生成。由于 PROBE 未达强支持区间，且无局部编辑证据，当前证据不足以支持“Real”或“Fake”，局部状态亦为“Uncertain”。因此，整体结论仍为“Uncertain”，certainty 必须为 null。
- 新版推理摘要：PROBE 分数 0.513234 位于中间区间，仅提供较弱方向信号，不足以支持整体 Fake 或 Real。trufor 分数 0.141425（低档）且无显著异常区域，支持局部 Not tampered。pim 返回主要候选 c1，响应 0.838（区域响应明显），bbox [203, 59, 820, 1000]，占全图 16.4%，位置中部。该响应区域与原图内容一致，无可见水印、文字、自然边缘或纹理等非目标结构解释其位置和形状。虽然该响应未达到 PIM 强候选标准（响应≥0.90），但结合原图内容、响应位置、空间分布及其他可见证据，该响应足以支持局部 Tampered。由于局部 Tampered 时总体 verdict 必须为 Fake，故整体 verdict 为 Fake。局部 Not tampered 时总体可为 Real 或 Uncertain，但当前局部为 Tampered，故整体为 Fake。

### 7. `genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95`

- 数据集 / 真值：GenImage / 总体 Real / 局部 Not tampered
- 总体：Real → Uncertain （正确性 是→否，迁移 Real->Uncertain）；局部：Not tampered → Not tampered （正确性 是→是，迁移 Not tampered->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 5→6；PIM 0→0；端到端 229.6→138.2s
- 局部证据前后首裁/终裁（基线）：初裁 Real/Not tampered（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 局部证据前后首裁/终裁（新版）：初裁 Uncertain/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Uncertain/Not tampered（工具:probe,trufor;已测局部） → 终裁 Uncertain/Not tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.7789/0.413 → 0.7789/0.413；PIM 最大响应 None→None
- 基线推理摘要：候选 c1 的响应区域 [586, 586, 795, 776] 位于自行车车轮与地面接触处，原图显示为自然的轮胎纹理与砖石地面，无任何内容被添加、删除或替换的迹象。该区域的高响应可能源于图像压缩或纹理细节，而非局部编辑。因此，该候选可由原图自然内容解释，不支持局部编辑。TruFor 的响应虽为“区域响应明显”，但同区可靠性仅为中等（0.413），且无具体反证，不足以支持局部 Tampered。结合原图内容，该响应区域无编辑痕迹，局部编辑判断为 Not tampered。
- 新版推理摘要：整体 verdict 为 Uncertain，因此 certainty 必须为 null。局部状态为 Not tampered，因为现有证据不足以支持局部编辑，且无具体未解疑点。PROBE 低分支持 Real，但不排斥局部编辑，因此整体为 Uncertain。

### 8. `genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95`

- 数据集 / 真值：GenImage / 总体 Real / 局部 Not tampered
- 总体：Real → Real （正确性 是→是，迁移 Real->Real）；局部：Not tampered → Not tampered （正确性 是→是，迁移 Not tampered->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 5→6；PIM 0→0；端到端 127.5→154.3s
- 局部证据前后首裁/终裁（基线）：初裁 Real/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 局部证据前后首裁/终裁（新版）：初裁 Real/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.6151/0.8135 → 0.6151/0.8135；PIM 最大响应 None→None

### 9. `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95`

- 数据集 / 真值：GenImage / 总体 Real / 局部 Not tampered
- 总体：Real → Fake （正确性 是→否，迁移 Real->Fake）；局部：Uncertain → Tampered （正确性 否→否，迁移 Uncertain->Tampered）
- 调用/成本：路径 probe>trufor>pim → probe>trufor；调用 3→2；轮次 5→4；PIM 1→0；端到端 92.2→89.5s
- 局部证据前后首裁/终裁（基线）：初裁 Real/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Real/Uncertain（工具:probe,trufor,pim;已测局部） → 终裁 Real/Uncertain
- 局部证据前后首裁/终裁（新版）：初裁 Uncertain/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Tampered
- 证据强度：强候选数 2→1；TruFor 最大响应/可靠性 0.7732/0.8579 → 0.7732/0.8579；PIM 最大响应 0.9477→None
- 基线强候选未采纳：自然/无痕命中=False，结构命中=False，未讨论=False；句子：未自动命中
- 基线推理摘要：TruFor 的主要候选 c1（bbox [964, 0, 1000, 1000]）显示区域响应明显（0.773），同区可靠性高（0.858），且该区域无可见水印、logo、时间戳、边框或文字等非内容结构，也无明显自然结构（如边缘、纹理）能解释该高响应。PIM 的主要候选 c4（bbox [126, 320, 1000, 800]）显示区域响应很强（0.948），覆盖全图 22.0%，位置中部，与 TruFor 的 c1 无同区 mask 交叠，不能写成同区共同支持。PIM 的响应区域与原图内容一致，无可见编辑痕迹。PIM 的高响应区域与 TruFor 的高响应区域在原图中无具体结构可解释，且 PIM 无独立可靠性图，高响应不等同于高可靠性。因此，PIM 的高响应区域不能排除为生成过程或自然纹理所致。综合 TruFor 和 PIM 的证据，无法确认是否存在局部编辑，且无具体结构可解释高响应区域。因此，局部编辑状态为 Uncert…
- 新版推理摘要：TruFor 返回的局部编辑检测分数为 0.6340，位于“较高”档（[0.6, 0.8)），且其主要候选 c1（bbox [964, 0, 1000, 1000]）的区域响应为 0.773（区域响应明显），同区可靠性为 0.858（高），符合 TruFor 强候选标准（区域响应≥0.75 且同区可靠性≥0.60）。该候选覆盖图像右侧边缘区域，原图内容为企鹅身体与背景交界处，无明显可见的编辑痕迹或非目标结构（如水印、文字、自然边缘或纹理）能解释该响应位置、形状和范围。因此，该显著响应无法被原图内容合理解释，且无具体同区反证，符合局部 Tampered 的独立支持条件。 根据统一局部裁决语义，TruFor 强响应 + 高同区可靠性 + 无具体同区反证，可独立支持局部 Tampered。因此，局部编辑结论为 Tampered。由于局部 Tampered 时总体 verdict 必须为 Fake，故整体结论为 Fake。 pim 尚未…

### 10. `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`

- 数据集 / 真值：GenImage / 总体 Real / 局部 Not tampered
- 总体：Uncertain → Real （正确性 否→是，迁移 Uncertain->Real）；局部：Uncertain → Not tampered （正确性 否→是，迁移 Uncertain->Not tampered）
- 调用/成本：路径 probe>trufor>pim → probe>trufor；调用 3→2；轮次 7→5；PIM 1→0；端到端 176.7→93.8s
- 局部证据前后首裁/终裁（基线）：初裁 Uncertain/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Uncertain/Uncertain（工具:probe,trufor;已测局部） → 终裁 Uncertain/Uncertain
- 局部证据前后首裁/终裁（新版）：初裁 Real/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.8202/0.8487 → 0.8202/0.8487；PIM 最大响应 None→None
- 弱/非强响应弃权：基线=True，新版=False；新版原因命中={}
- 基线推理摘要：已测量局部工具 `trufor`（E-2de0c29a49）和 `pim`（E-7a7663bcdf）。`trufor` 的主要候选 c1（bbox [0, 0, 470, 398]）平均响应 0.820（区域响应明显），但同区可靠性 0.463（中等），未达到强候选标准（需响应≥0.75 且可靠性≥0.60）。该候选区域位于图像左上角，包含无人机和部分背景植被，原图内容自然，无明显人为添加、删除或替换痕迹。该区域的高响应可能源于图像后期处理（如HDR增强或局部锐化），而非内容篡改。`pim` 的高响应区域（bbox [465, 434, 598, 568]）与 `trufor` 的候选区域无重叠，且 `pim` 未在 `trufor` 的候选区域提供佐证。`pim` 的高响应区域位于图像中部偏右，包含部分植被和背景，原图内容自然，无明显人为添加、删除或替换痕迹。该区域的高响应可能源于图像后期处理（如HDR增强或局部锐化），而非…
- 新版推理摘要：c1 候选区域（bbox [0, 0, 470, 398]）响应 0.820（区域响应明显），但同区可靠性仅 0.463（中等），未达到强候选标准（TruFor 强候选需响应≥0.75 且可靠性≥0.60）。该区域原图内容为无人机与自然环境的交界处，包含树干、植被和地面，无明显接缝或异常结构。响应可能源于自然纹理、后期调色或光照效果，而非局部编辑。该响应未达到强候选标准，且无具体同区反证支持局部 Tampered。结合原图内容、响应强度、可靠性和空间分布，现有证据不足以支持局部编辑，且无具体未解疑点，支持局部 Not tampered。PIM 尚未测量，但 TruFor 已提供足够证据支持局部 Not tampered，无需补测。总体结论为 Real，局部状态为 Not tampered。

### 11. `genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95`

- 数据集 / 真值：GenImage / 总体 Real / 局部 Not tampered
- 总体：Real → Real （正确性 是→是，迁移 Real->Real）；局部：Not tampered → Not tampered （正确性 是→是，迁移 Not tampered->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 6→5；PIM 0→0；端到端 141.3→116.8s
- 局部证据前后首裁/终裁（基线）：初裁 Real/Not tampered（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 局部证据前后首裁/终裁（新版）：初裁 Uncertain/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 证据强度：强候选数 1→1；TruFor 最大响应/可靠性 0.7802/0.8574 → 0.7802/0.8574；PIM 最大响应 None→None
- 基线强候选未采纳：自然/无痕命中=True，结构命中=True，未讨论=False；句子：TruFor 返回的 c1 候选（[927, 0, 1000, 1000]）响应 0.780（区域响应明显），可靠性 0.857（高），但该区域为原图中自然岩石表面，无任何可见的水印、logo、文字、人为结构或编辑痕迹能解释该高响应
- 新版强候选未采纳：自然/无痕命中=False，结构命中=False，未讨论=True；句子：未自动命中

### 12. `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95`

- 数据集 / 真值：GenImage / 总体 Real / 局部 Not tampered
- 总体：Real → Uncertain （正确性 是→否，迁移 Real->Uncertain）；局部：Not tampered → Not tampered （正确性 是→是，迁移 Not tampered->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 5→6；PIM 0→0；端到端 95.3→121s
- 局部证据前后首裁/终裁（基线）：初裁 Real/Not tampered（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 局部证据前后首裁/终裁（新版）：初裁 Uncertain/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Uncertain/Not tampered（工具:probe,trufor;已测局部） → 终裁 Uncertain/Not tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.84/0.4742 → 0.84/0.4742；PIM 最大响应 None→None
- 基线推理摘要：候选 c1（bbox [432, 108, 832, 574]）位于鲸鲨身体中部，原图显示为自然斑点纹理，无可见编辑痕迹或结构异常。该区域响应 0.840（区域响应明显），同区可靠性 0.474（中等），但未达到强候选标准（同区可靠性需 ≥0.60）。该响应可能由自然纹理或图像压缩引起，未发现具体结构能解释其位置和形状。因此，该候选不支持局部 Tampered，且无其他强候选或可靠证据支持局部编辑。整体图像自然，无明显异常，PROBE 未支持整体 Fake，局部编辑证据不足，因此判定为 Real 且未被局部编辑。
- 新版推理摘要：整体结论为 Uncertain，因此 certainty 必须为 null。PROBE 分数较低（0.4219）仅减弱整图 AI 生成嫌疑，不单独建立 Real，也不排除局部编辑；TruFor 测量支持局部 Not tampered，但无具体编辑疑点，故整体结论为 Uncertain。

### 13. `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95`

- 数据集 / 真值：MNW / 总体 Fake / 局部 Not tampered
- 总体：Fake → Fake （正确性 是→是，迁移 Fake->Fake）；局部：Not tampered → Not tampered （正确性 是→是，迁移 Not tampered->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 6→5；PIM 0→0；端到端 181.8→198.3s
- 局部证据前后首裁/终裁（基线）：初裁 Fake/Not tampered（工具:probe;未测局部） → 局部测量后首裁 Fake/Not tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Not tampered
- 局部证据前后首裁/终裁（新版）：初裁 Fake/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Not tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Not tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.8672/0.4356 → 0.8672/0.4356；PIM 最大响应 None→None

### 16. `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95`

- 数据集 / 真值：MNW / 总体 Fake / 局部 Not tampered
- 总体：Fake → Fake （正确性 是→是，迁移 Fake->Fake）；局部：Not tampered → Not tampered （正确性 是→是，迁移 Not tampered->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 6→5；PIM 0→0；端到端 215.4→142.2s
- 局部证据前后首裁/终裁（基线）：初裁 Fake/Not tampered（工具:probe;未测局部） → 局部测量后首裁 Fake/Not tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Not tampered
- 局部证据前后首裁/终裁（新版）：初裁 Fake/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Not tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Not tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.7229/0.7648 → 0.7229/0.7648；PIM 最大响应 None→None

### 18. `mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95`

- 数据集 / 真值：MNW / 总体 Fake / 局部 Not tampered
- 总体：Fake → Fake （正确性 是→是，迁移 Fake->Fake）；局部：Not tampered → Not tampered （正确性 是→是，迁移 Not tampered->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor>pim；调用 2→3；轮次 5→6；PIM 0→1；端到端 96.6→134.5s
- 局部证据前后首裁/终裁（基线）：初裁 Fake/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Not tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Not tampered
- 局部证据前后首裁/终裁（新版）：初裁 Fake/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Not tampered（工具:probe,trufor,pim,trufor;已测局部） → 终裁 Fake/Not tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.9252/0.8098 → 0.9252/0.8098；PIM 最大响应 None→0.8375

### 19. `mnw__Real__DIV2K_valid_HR__0879__q95`

- 数据集 / 真值：MNW / 总体 Real / 局部 Not tampered
- 总体：Real → Real （正确性 是→是，迁移 Real->Real）；局部：Not tampered → Not tampered （正确性 是→是，迁移 Not tampered->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 5→5；PIM 0→0；端到端 132.5→203.6s
- 局部证据前后首裁/终裁（基线）：初裁 Real/Not tampered（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 局部证据前后首裁/终裁（新版）：初裁 Real/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.7754/0.4099 → 0.7754/0.4099；PIM 最大响应 None→None

### 20. `mnw__Real__DIV2K_valid_HR__0858__q95`

- 数据集 / 真值：MNW / 总体 Real / 局部 Not tampered
- 总体：Real → Real （正确性 是→是，迁移 Real->Real）；局部：Not tampered → Not tampered （正确性 是→是，迁移 Not tampered->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 5→5；PIM 0→0；端到端 106.9→126.4s
- 局部证据前后首裁/终裁（基线）：初裁 Uncertain/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 局部证据前后首裁/终裁（新版）：初裁 Real/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.6749/0.5194 → 0.6749/0.5194；PIM 最大响应 None→None

### 23. `mnw__Real__DIV2K_valid_HR__0857__q95`

- 数据集 / 真值：MNW / 总体 Real / 局部 Not tampered
- 总体：Fake → Uncertain （正确性 否→否，迁移 Fake->Uncertain）；局部：Tampered → Not tampered （正确性 否→是，迁移 Tampered->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 5→6；PIM 0→0；端到端 150.4→178.9s
- 局部证据前后首裁/终裁（基线）：初裁 Uncertain/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Tampered
- 局部证据前后首裁/终裁（新版）：初裁 Uncertain/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Uncertain/Not tampered（工具:probe,trufor;已测局部） → 终裁 Uncertain/Not tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.7908/0.4547 → 0.7908/0.4547；PIM 最大响应 None→None
- 基线推理摘要：PROBE 分数 0.5684 位于中间区间，仅提供弱方向信号，不足以支持整体 Fake。局部工具 TruFor 已测量，其图级异常分数 0.0903 为弱信号，但返回了三个自有候选（c1、c2、c3），其中 c1（[407, 459, 556, 529]）响应 0.791（区域响应明显），同区可靠性 0.391（偏低），strong_candidate=false，strength_basis="区域响应达到强档要求，同区可靠性未达到强档要求"。该候选区域位于图像中心“牙齿”结构，原图显示该区域纹理重复、边缘模糊，与 TruFor 的高响应区域吻合。虽然可靠性偏低，但响应强度明显，且无具体自然结构（如水印、边框、文字）能解释该区域的形状和位置，因此该候选支持局部 Tampered。由于局部 Tampered 时总体 verdict 必须为 Fake，故整体结论为 Fake。PIM 尚未测量，但 TruFor 的响应已足够支持局…
- 新版推理摘要：当前总体 verdict 为 Uncertain，根据规则，certainty 必须为 null。证据判断未变：PROBE 分数 0.5684 位于中间区间，未达支持整体 Fake 的强档；局部工具 trufor 返回图级异常分数 0.0903（图级异常信号很弱），其候选响应均未达强档，且无显著异常区域或具体同区反证支持局部 Tampered。根据统一局部裁决语义，有效局部测量后低分无显著异常、仅零散微弱响应且无其他有效支持/无具体编辑疑点，支持 Not tampered。因此，整体真伪无法确定，结论为 Uncertain。

### 24. `mnw__Real__DIV2K_valid_HR__0808__q95`

- 数据集 / 真值：MNW / 总体 Real / 局部 Not tampered
- 总体：Real → Real （正确性 是→是，迁移 Real->Real）；局部：Not tampered → Not tampered （正确性 是→是，迁移 Not tampered->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 5→5；PIM 0→0；端到端 115.9→137.8s
- 局部证据前后首裁/终裁（基线）：初裁 Real/Not tampered（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 局部证据前后首裁/终裁（新版）：初裁 Uncertain/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.8326/0.363 → 0.8326/0.363；PIM 最大响应 None→None

### 25. `autosplice__44747__authentic`

- 数据集 / 真值：AutoSplice / 总体 Real / 局部 Not tampered
- 总体：Uncertain → Uncertain （正确性 否→否，迁移 Uncertain->Uncertain）；局部：Not tampered → Uncertain （正确性 是→否，迁移 Not tampered->Uncertain）
- 调用/成本：路径 probe>trufor → probe>trufor>pim；调用 2→3；轮次 6→6；PIM 0→1；端到端 120.3→159s
- 局部证据前后首裁/终裁（基线）：初裁 Uncertain/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Uncertain/Not tampered（工具:probe,trufor;已测局部） → 终裁 Uncertain/Not tampered
- 局部证据前后首裁/终裁（新版）：初裁 Uncertain/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Uncertain/Uncertain（工具:probe,trufor,pim;已测局部） → 终裁 Uncertain/Uncertain
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.6612/0.9319 → 0.6612/0.9319；PIM 最大响应 None→0.5229
- 弱/非强响应弃权：基线=False，新版=True；新版原因命中={"insufficient_evidence": ["局部编辑检测方面，TruFor工具返回的局部篡改检测分数为0.2271（图级异常信号偏弱），且其主要候选c1（bbox [723, 435, 836, 484]）的响应为0.587（接近候选提取阈值），同区可靠性为0.606（较高），但未达到强候选标准（TruFor强候选需响应≥0.75且可靠性≥0.60）", "两个工具的响应均未达到强候选标准，且无具体同区反证支持局部Tampered", "综合以上证据，PROBE未提供足够强的AI生成倾向证据，局部编辑检测工具（TruFor和PIM）的响应均未达到强候选标准，且无具体同区反证支持局部Tampered", "因此，图像整体结论为Uncertain，局部编辑状态为Uncertain，因现有证据不足以支持整体Fake或局部Tampered，且存在未解疑点（如水体颜色异常是否为后期处理，但未被工具明确检测）", "图像整体AI生成倾向分数为0.5214（中间区间），不足以支持整体Fake"]}
- 基线推理摘要：整体 verdict 为 Uncertain，因此 certainty 必须为 null。PROBE 分数 0.52139 位于中间区间，仅提供较弱方向信号，不足以支持整体 Fake 或 Real。局部编辑判断为 Not tampered，因 TruFor 候选区域响应未达到强档且原图内容为自然石墙，无具体结构能解释热区位置和形状。证据不足，结论为 Uncertain。
- 新版推理摘要：PROBE工具返回的全局AI生成倾向分数为0.5214，处于[0.4, 0.6)的中间区间，仅提供较弱的方向信号，未达到足以支持整体Fake的强档（[0.6, 0.8)或[0.8, 1.0]）。该分数本身不能单独判定图像为Real或Fake，且不排斥局部编辑的可能性。 局部编辑检测方面，TruFor工具返回的局部篡改检测分数为0.2271（图级异常信号偏弱），且其主要候选c1（bbox [723, 435, 836, 484]）的响应为0.587（接近候选提取阈值），同区可靠性为0.606（较高），但未达到强候选标准（TruFor强候选需响应≥0.75且可靠性≥0.60）。PIM工具返回的局部异常热图在c4区域（bbox [672, 406, 746, 477]）响应为0.523（接近候选提取阈值），但PIM无独立可靠性图，且其响应区域与TruFor的c1区域无同区交叠（same_region_support=false），因此…

### 27. `autosplice__41587__authentic`

- 数据集 / 真值：AutoSplice / 总体 Real / 局部 Not tampered
- 总体：Real → Real （正确性 是→是，迁移 Real->Real）；局部：Not tampered → Not tampered （正确性 是→是，迁移 Not tampered->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 4→4；PIM 0→0；端到端 56.1→64.5s
- 局部证据前后首裁/终裁（基线）：初裁 Real/Not tampered（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 局部证据前后首裁/终裁（新版）：初裁 Real/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 None/None → None/None；PIM 最大响应 None→None

### 28. `autosplice__41587__edited`

- 数据集 / 真值：AutoSplice / 总体 Fake / 局部 Tampered
- 总体：Fake → Real （正确性 是→否，迁移 Fake->Real）；局部：Tampered → Not tampered （正确性 是→否，迁移 Tampered->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 4→5；PIM 0→0；端到端 65.6→112.1s
- 局部证据前后首裁/终裁（基线）：初裁 Real/Not tampered（工具:probe;未测局部） → 局部测量后首裁 Fake/Tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Tampered
- 局部证据前后首裁/终裁（新版）：初裁 Real/Not tampered（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 证据强度：强候选数 1→1；TruFor 最大响应/可靠性 0.8768/0.7765 → 0.8768/0.7765；PIM 最大响应 None→None
- 新版强候选未采纳：自然/无痕命中=True，结构命中=False，未讨论=False；句子：未自动命中
- 基线推理摘要：TruFor 返回的局部篡改检测分数为 0.8564，属于“图级异常信号很强”，其主要候选 c1（bbox [742, 0, 1000, 193]）在该区域的响应为 0.877（区域响应明显），同区可靠性为 0.777（较高），满足 TruFor 强候选标准（响应≥0.75 且可靠性≥0.60）。该候选区域位于图像右上角，原图显示为一辆黄色出租车的车顶及部分车身，无明显可见编辑痕迹或结构异常。该区域的高响应与原图内容无直接冲突，但未发现具体结构（如水印、logo、文字或已有物体边界）能解释该热区的位置和形状。根据规则，若强候选无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。因此，该候选支持局部 Tampered，且由于局部 Tampered 时总体 verdict 必须为 Fake，故整体判断为 Fake。PROBE 的低分（0.002675）支持图像整体为真实拍摄，但局部编辑的存在已足以改变整体真伪判…
- 新版推理摘要：针对候选 c1（bbox [742, 0, 1000, 193]，来源 trufor，可靠性 0.776509）： - 该候选为 TruFor 强候选（响应 0.877 ≥ 0.75，可靠性 0.777 ≥ 0.60），满足局部 Tampered 的独立支持条件。 - 该响应区域位于图像右上角，原图显示为一辆黄色出租车的车顶及部分车身，无明显可见的编辑痕迹或异常结构。 - 该高响应区域未被原图内容（如车顶、车身、背景）合理解释，且无其他专家证据支持其为非目标结构（如水印、文字、自然边缘或纹理）。 - 根据 LOCAL DECISION SEMANTICS，TruFor 在该区域的强响应、高可靠性且无具体同区反证，足以支持局部 Tampered。 - 然而，局部 Tampered 时总体 verdict 必须为 Fake。但 PROBE 工具返回的原始分数为 0.002675（低档），显著削弱整图 AI 生成嫌疑，支持图像为真实拍…

### 29. `autosplice__67476__authentic`

- 数据集 / 真值：AutoSplice / 总体 Real / 局部 Not tampered
- 总体：Fake → Fake （正确性 否→否，迁移 Fake->Fake）；局部：Uncertain → Not tampered （正确性 否→是，迁移 Uncertain->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 4→6；PIM 0→0；端到端 73.9→159.6s
- 局部证据前后首裁/终裁（基线）：初裁 Fake/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Uncertain（工具:probe,trufor;已测局部） → 终裁 Fake/Uncertain
- 局部证据前后首裁/终裁（新版）：初裁 Fake/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Not tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Not tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.5863/0.8987 → 0.5863/0.8987；PIM 最大响应 None→None
- 弱/非强响应弃权：基线=True，新版=False；新版原因命中={}
- 基线推理摘要：TruFor 返回的 c1 候选区域（[0, 978, 66, 1000]）响应 0.586（接近候选提取阈值），同区可靠性 0.866（高），但未达到强候选标准（响应需≥0.75）。原图中该区域为纯黑色背景，无具体物体、边界或文字结构能解释该热区的位置和形状。因此，该候选无法被解释为自然结构，但响应未达到强档，不足以支持局部 Tampered。其他候选 c2 和 c3 响应更低（0.509 和 0.528），可靠性中等或较低，且无具体结构解释。因此，局部编辑状态仍为 Uncertain，无足够证据支持或排除局部编辑。
- 新版推理摘要：根据统一局部裁决语义，对 trufor 返回的三个候选 c1、c2 和 c3 进行逐项说明： - c1（bbox [0, 978, 66, 1000]，来源 trufor，可靠性 0.865614）：响应为 0.586349，属于“接近候选提取阈值”区间，未达到强候选标准（响应≥0.75）。该区域位于图像左下角边缘，原图内容为深色背景，无明显文字、水印或自然边缘结构能合理解释其位置和形状。响应微弱且无具体同区反证支持局部编辑，因此不构成局部 Tampered 的证据，支持 Not tampered。 - c2（bbox [945, 743, 961, 749]，来源 trufor，可靠性 0.898705）：响应为 0.509103，同样属于“接近候选提取阈值”区间，未达到强候选标准。该区域位于图像右下角边缘，原图内容为深色背景，无明显文字、水印或自然边缘结构能合理解释其位置和形状。响应微弱且无具体同区反证支持局部编辑，因此不构…

### 30. `autosplice__67476__edited`

- 数据集 / 真值：AutoSplice / 总体 Fake / 局部 Tampered
- 总体：Fake → Fake （正确性 是→是，迁移 Fake->Fake）；局部：Tampered → Not tampered （正确性 是→否，迁移 Tampered->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 5→5；PIM 0→0；端到端 97.8→182.5s
- 局部证据前后首裁/终裁（基线）：初裁 Fake/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Tampered
- 局部证据前后首裁/终裁（新版）：初裁 Fake/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Not tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Not tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.7504/0.4145 → 0.7504/0.4145；PIM 最大响应 None→None
- 基线推理摘要：PROBE 工具返回的原始分数为 0.948519，位于 [0.8, 1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部工具 trufor 返回的图级异常分数为 0.4056（接近阈值），未达强响应标准，但其自有候选 c1 在区域 [51, 313, 566, 573]（占全图 8.3%）的响应为 0.750（区域响应明显），同区可靠性为 0.414（中等）。该候选区域位于人物面部和上半身，原图内容为清晰的面部、眼镜、衣领和背景，无可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区的位置和形状。因此，该候选无法被解释为自然结构，且其响应强度和位置表明存在局部编辑嫌疑。结合整图 Fake 和局部编辑嫌疑，局部结论应为 Tampered。PIM 尚未测量，但其高响应不等同于高可靠性，且 trufor 的响应已足够支持局部 Tampered，无需 PIM 补测。因此，整体结论为 Fake，局部…
- 新版推理摘要：TruFor 候选 c1 的响应为 0.750（区域响应明显），同区可靠性为 0.414（中等），覆盖区域 [51, 313, 566, 573]（占全图 8.3%）。该响应虽达到强响应阈值，但同区可靠性未达强档（0.60），且无具体同区反证。根据局部裁决统一语义，TruFor 的强响应与中等可靠性组合，需结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断。原图中该区域为人物面部及上半身，无可见水印、文字、自然边缘或纹理等非目标结构能合理解释该响应位置、形状和范围。因此，该响应不能被解释为非目标结构，且无其他有效支持证据，不足以支持局部 Tampered。现有证据不足以支持目标局部编辑，且无具体未解疑点，支持局部 Not tampered。PIM 尚未测量，但 TruFor 的测量已足够支持局部 Not tampered，无需补测。因此，整体 verdict 为 Fake，局部_manipulation 为 Not t…

### 31. `autosplice__63067__authentic`

- 数据集 / 真值：AutoSplice / 总体 Real / 局部 Not tampered
- 总体：Real → Real （正确性 是→是，迁移 Real->Real）；局部：Not tampered → Not tampered （正确性 是→是，迁移 Not tampered->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 5→6；PIM 0→0；端到端 126.6→152.2s
- 局部证据前后首裁/终裁（基线）：初裁 Uncertain/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 局部证据前后首裁/终裁（新版）：初裁 Real/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.6057/0.9659 → 0.6057/0.9659；PIM 最大响应 None→None

### 33. `autosplice__51724__authentic`

- 数据集 / 真值：AutoSplice / 总体 Real / 局部 Not tampered
- 总体：Uncertain → Uncertain （正确性 否→否，迁移 Uncertain->Uncertain）；局部：Uncertain → Not tampered （正确性 否→是，迁移 Uncertain->Not tampered）
- 调用/成本：路径 trufor>pim → probe>trufor；调用 2→2；轮次 5→6；PIM 1→0；端到端 167.7→175.2s
- 局部证据前后首裁/终裁（基线）：初裁 Uncertain/Uncertain（工具:trufor;已测局部） → 局部测量后首裁 Uncertain/Uncertain（工具:trufor;已测局部） → 终裁 Uncertain/Uncertain
- 局部证据前后首裁/终裁（新版）：初裁 Uncertain/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Uncertain/Not tampered（工具:probe,trufor;已测局部） → 终裁 Uncertain/Not tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.7152/0.5126 → 0.7152/0.5126；PIM 最大响应 None→None
- 弱/非强响应弃权：基线=True，新版=False；新版原因命中={}
- 基线推理摘要：总体 verdict 为 Uncertain，因此 certainty 必须为 null。证据判断不变：TruFor 未检测到强局部编辑证据，且未发现具体结构解释该区域异常；PIM 未在该区域提供佐证，其响应未达到强候选标准。结论仍为 Uncertain。
- 新版推理摘要：整体结论为 Uncertain，因此 certainty 必须为 null。证据判断不变：PROBE 分数 0.41837（中间区间）仅提供较弱的 Real 方向信号，不足以支持整体 Fake，也不排除局部编辑。trufor 返回局部篡改检测分数 0.2381（图级异常信号偏弱），其主要候选 c1（bbox [141, 327, 547, 620]）响应 0.715（区域响应中等）和同区可靠性 0.475（中等）未达到强候选标准，且无具体同区反证支持局部 Tampered。c2 响应微弱，无实际编辑疑点。原图中镜片反射内容虽与真实环境不匹配，但其位置在镜片内，属于局部区域，且未见明显编辑痕迹或拼接缝，现有证据不足以支持局部编辑。因此，局部编辑可能性仍存疑，但不足以支持 Tampered，故判 Not tampered。pim 尚未测量，但其高响应不等同于高可靠性，且当前 trufor 证据已覆盖主要可疑区域，无需补测。

### 34. `autosplice__51724__edited`

- 数据集 / 真值：AutoSplice / 总体 Fake / 局部 Tampered
- 总体：Fake → Fake （正确性 是→是，迁移 Fake->Fake）；局部：Not tampered → Not tampered （正确性 否→否，迁移 Not tampered->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 4→5；PIM 0→0；端到端 163.1→141.8s
- 局部证据前后首裁/终裁（基线）：初裁 Fake/Not tampered（工具:probe;未测局部） → 局部测量后首裁 Fake/Not tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Not tampered
- 局部证据前后首裁/终裁（新版）：初裁 Fake/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Not tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Not tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.5518/0.9946 → 0.5518/0.9946；PIM 最大响应 None→None

### 35. `autosplice__55762__authentic`

- 数据集 / 真值：AutoSplice / 总体 Real / 局部 Not tampered
- 总体：Real → Real （正确性 是→是，迁移 Real->Real）；局部：Not tampered → Not tampered （正确性 是→是，迁移 Not tampered->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 4→4；PIM 0→0；端到端 57.8→164.9s
- 局部证据前后首裁/终裁（基线）：初裁 Real/Not tampered（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 局部证据前后首裁/终裁（新版）：初裁 Uncertain/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.6737/0.9301 → 0.6737/0.9301；PIM 最大响应 None→None

### 36. `autosplice__55762__edited`

- 数据集 / 真值：AutoSplice / 总体 Fake / 局部 Tampered
- 总体：Fake → Fake （正确性 是→是，迁移 Fake->Fake）；局部：Not tampered → Tampered （正确性 否→是，迁移 Not tampered->Tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 5→5；PIM 0→0；端到端 84.4→115.6s
- 局部证据前后首裁/终裁（基线）：初裁 Fake/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Not tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Not tampered
- 局部证据前后首裁/终裁（新版）：初裁 Fake/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.8539/0.5455 → 0.8539/0.5455；PIM 最大响应 None→None
- 基线推理摘要：PROBE 分数 0.9998（高档）支持整体 Fake。TruFor 候选 c1（[406,365,652,529]）响应 0.854 但可靠性 0.546，原图内容为清晰积木拼接，无可见编辑痕迹，该响应可能源于材质纹理或高光反射，不支持局部 Tampered，故局部结论为 Not tampered。
- 新版推理摘要：PROBE 已测量，其原始分数为 0.9998，位于 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake。局部工具 trufor 已测量，其局部篡改检测分数为 0.8578，属于“区域响应明显”，且其主要候选 c1（bbox [406, 365, 652, 529]）的响应强度为 0.854，同区可靠性为 0.546（中等）。该响应区域位于积木场景中，原图内容为清晰的积木块和苔藓背景，无可见水印、文字或自然边缘结构能合理解释该异常响应。根据 LOCAL DECISION SEMANTICS，该显著响应（强异常）虽同区可靠性中等，但无具体同区反证，且结合原图内容（积木块与背景纹理）判断，该区域异常更可能指向局部内容添加或替换（如积木与背景的合成），而非自然结构。因此，该证据足以支持局部 Tampered。pim 尚未测量，但其无图级分数不等于无局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，…

### 37. `columbia__canonxt_kodakdcs330_sub_19__authentic`

- 数据集 / 真值：Columbia / 总体 Real / 局部 Not tampered
- 总体：Real → Real （正确性 是→是，迁移 Real->Real）；局部：Uncertain → Not tampered （正确性 否→是，迁移 Uncertain->Not tampered）
- 调用/成本：路径 probe>trufor>pim → probe>trufor；调用 3→2；轮次 6→5；PIM 1→0；端到端 128.6→97.8s
- 局部证据前后首裁/终裁（基线）：初裁 Real/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Real/Uncertain（工具:probe,trufor;已测局部） → 终裁 Real/Uncertain
- 局部证据前后首裁/终裁（新版）：初裁 Real/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.7273/0.8116 → 0.7273/0.8116；PIM 最大响应 0.6932→None
- 弱/非强响应弃权：基线=True，新版=False；新版原因命中={}
- 基线推理摘要：PIM 返回高响应区域 c4（[478, 0, 747, 759]），响应 0.693（区域响应中等），但 PIM 无独立可靠性图，高响应不等同于高可靠性。该区域位于图像中部，原图内容为石质挡板与草坪，无明显编辑痕迹。TruFor 候选 c1（[0,0,765,1000]）响应 0.727（区域响应中等），同区可靠性 0.438（中等），覆盖全图 61.9%，但未达强档（需响应≥0.75 且可靠性≥0.60）。PIM 与 TruFor 响应区域部分重叠，但无同区 mask 交叠记录，不能写成同区共同支持。原图中无可见水印、logo、时间戳、边框或文字能解释 c4 的位置与形状，故无法排除。PIM 响应未达强档（需响应≥0.90），且无可靠性支持，不足以独立支持局部 Tampered。TruFor 响应未达强档，可靠性中等，结合原图内容，仍不足以支持局部 Tampered。现有证据不足以支持局部 Tampered，但亦无明确反证，…
- 新版推理摘要：候选 c1（bbox [0, 0, 765, 1000]）响应 0.727（区域响应中等），同区可靠性 0.438（中等），但未达强候选标准（响应需≥0.75，可靠性需≥0.60）。该区域覆盖全图 61.9%，原图内容为砖墙、石质挡板、草坪与指示牌，无明显编辑痕迹。响应区域与原图内容一致，无具体同区反证，但响应强度未达强档，可靠性中等，不足以支持局部 Tampered。根据统一局部裁决语义，有效测量后低分无显著异常、仅零散微弱且无其他有效支持/无具体编辑疑点，支持 Not tampered。因此，局部结论为 Not tampered。

### 39. `columbia__canonxt_kodakdcs330_sub_11__authentic`

- 数据集 / 真值：Columbia / 总体 Real / 局部 Not tampered
- 总体：Real → Real （正确性 是→是，迁移 Real->Real）；局部：Uncertain → Not tampered （正确性 否→是，迁移 Uncertain->Not tampered）
- 调用/成本：路径 probe>trufor>pim → probe>trufor；调用 3→2；轮次 5→5；PIM 1→0；端到端 94.6→103s
- 局部证据前后首裁/终裁（基线）：初裁 Real/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Real/Uncertain（工具:probe,trufor,pim;已测局部） → 终裁 Real/Uncertain
- 局部证据前后首裁/终裁（新版）：初裁 Real/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.625/0.5338 → 0.625/0.5338；PIM 最大响应 0.7179→None
- 弱/非强响应弃权：基线=True，新版=False；新版原因命中={}
- 基线推理摘要：PROBE 已测量，其原始分数为 0.055131，位于 [0.0, 0.2) 低档，方向为 Real，大幅减弱整图 AI 生成嫌疑。该分数不单独建立整体 Real，也不排除局部编辑，但结合图像内容（墙壁、画框、头发边缘清晰自然，无明显拼接或异常纹理），整体真伪倾向 Real。局部编辑方面，trufor 和 pim 均已测量。TruFor 返回的图级异常分数 0.0862（图级异常信号很弱），其主要候选 c1（[882, 0, 1000, 242]）响应 0.605（区域响应中等），同区可靠性 0.534（中等），但原图内容为自然墙壁纹理，无可见编辑痕迹或结构异常，无法解释该响应。PIM 返回的候选 c4（[346, 59, 938, 246]）响应 0.718（区域响应中等），位置在左侧，原图中该区域为金色画框与浅色墙壁的交界处，纹理自然，无可见编辑痕迹。PIM 的响应区域与 TruFor 的 c1 无同区交叠，且 PIM 无…
- 新版推理摘要：c2 候选（bbox [797, 0, 881, 98]）响应 0.622，可靠性 0.215（偏低），位于画框右上角边缘，原图显示为墙壁与画框交界处，纹理自然，无明显编辑痕迹或非目标结构解释响应。c3 候选（bbox [535, 701, 552, 721]）响应 0.625，可靠性 0.466（中等），位于头发边缘，原图头发边缘清晰连续，无异常结构解释响应。两者均未达强候选标准（TruFor 强需响应≥0.75 且可靠性≥0.60），响应属区域响应中等，可靠性中低，且无具体同区反证支持 Tampered。根据统一局部裁决语义，有效测量后低分无显著异常、仅零散微弱响应且无其他有效支持/无具体编辑疑点，支持 Not tampered。pim 尚未测量，但其高响应不等同于高可靠性，且当前 trufor 证据已足够支持 Not tampered，无需补测。整体 verdict 为 Real，因 PROBE 低分支持真实，且无局部编辑…

### 40. `columbia__canonxt_kodakdcs330_sub_11__edited`

- 数据集 / 真值：Columbia / 总体 Fake / 局部 Tampered
- 总体：Fake → Fake （正确性 是→是，迁移 Fake->Fake）；局部：Tampered → Tampered （正确性 是→是，迁移 Tampered->Tampered）
- 调用/成本：路径 trufor → trufor；调用 1→1；轮次 2→3；PIM 0→0；端到端 37.4→72.7s
- 局部证据前后首裁/终裁（基线）：初裁 Fake/Tampered（工具:trufor;已测局部） → 局部测量后首裁 Fake/Tampered（工具:trufor;已测局部） → 终裁 Fake/Tampered
- 局部证据前后首裁/终裁（新版）：初裁 Uncertain/Tampered（工具:trufor;已测局部） → 局部测量后首裁 Uncertain/Tampered（工具:trufor;已测局部） → 终裁 Fake/Tampered
- 证据强度：强候选数 1→1；TruFor 最大响应/可靠性 0.9933/0.9882 → 0.9933/0.9882；PIM 最大响应 None→None

### 41. `columbia__canong3_kodakdcs330_sub_18__authentic`

- 数据集 / 真值：Columbia / 总体 Real / 局部 Not tampered
- 总体：Real → Uncertain （正确性 是→否，迁移 Real->Uncertain）；局部：Not tampered → Not tampered （正确性 是→是，迁移 Not tampered->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor>pim；调用 2→3；轮次 5→7；PIM 0→1；端到端 95.8→160.1s
- 局部证据前后首裁/终裁（基线）：初裁 Real/Not tampered（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 局部证据前后首裁/终裁（新版）：初裁 Uncertain/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Uncertain/Not tampered（工具:probe,trufor;已测局部） → 终裁 Uncertain/Not tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.6104/0.6098 → 0.6104/0.6098；PIM 最大响应 None→0.8666
- 基线推理摘要：TruFor 候选 c1 的响应区域 [824, 963, 996, 1000] 位于图像右下角，原图显示为地面瓷砖与墙壁交界处，该区域为自然结构（地面与墙壁的接缝），无内容被添加、删除或替换。该响应可被原图结构解释，因此不支持局部 Tampered。该候选响应为区域响应中等（0.610），同区可靠性为较高（0.610），但未达到强候选标准（TruFor 强候选需响应≥0.75 且可靠性≥0.60），且无其他候选支持编辑，故局部判断为 Not tampered。 PROBE 低分支持整体 Real，且局部无编辑，故整体 verdict 为 Real。 PIM 尚未测量，但 TruFor 的候选 c1 已被原图结构解释，且无其他候选支持编辑，故无需调用 PIM。调用 PIM 不会改变局部 Not tampered 的结论，因为 TruFor 的证据已足够支持该判断。 最终结论：图像整体为真实拍摄，无局部编辑痕迹，PROBE 低分支…
- 新版推理摘要：已测量局部工具 `trufor`（E-66bcf357d7）与 `pim`（E-53a5f23713）。`trufor` 的候选 c1（bbox [824, 963, 996, 1000]）响应 0.610（区域响应中等），同区可靠性 0.610（较高），位于地面瓷砖与墙壁交界处，原图中为自然纹理过渡，可解释为非目标结构，不支持局部 Tampered。`pim` 的候选 c2（bbox [713, 0, 1000, 186]）响应 0.867（区域响应明显），位于图像左下角黑色垃圾桶区域，原图中为真实物体，其高响应可解释为自然物体边缘或材质纹理，而非局部编辑，不支持局部 Tampered。两个候选均未达到强响应标准，且无具体同区反证支持局部 Tampered。结合原图内容，现有证据不足以支持局部编辑，且无具体未解疑点，支持 local_manipulation=Not tampered。PROBE 分数 0.000174 仍支持…

### 42. `columbia__canong3_kodakdcs330_sub_18__edited`

- 数据集 / 真值：Columbia / 总体 Fake / 局部 Tampered
- 总体：Fake → Fake （正确性 是→是，迁移 Fake->Fake）；局部：Tampered → Tampered （正确性 是→是，迁移 Tampered->Tampered）
- 调用/成本：路径 trufor → probe>trufor；调用 1→2；轮次 3→5；PIM 0→0；端到端 60.4→116.7s
- 局部证据前后首裁/终裁（基线）：初裁 Fake/Tampered（工具:trufor;已测局部） → 局部测量后首裁 Fake/Tampered（工具:trufor;已测局部） → 终裁 Fake/Tampered
- 局部证据前后首裁/终裁（新版）：初裁 Real/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Real/Tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Tampered
- 证据强度：强候选数 1→1；TruFor 最大响应/可靠性 0.986/0.9536 → 0.986/0.9536；PIM 最大响应 None→None

### 44. `columbia__canong3_kodakdcs330_sub_04__edited`

- 数据集 / 真值：Columbia / 总体 Fake / 局部 Tampered
- 总体：Fake → Fake （正确性 是→是，迁移 Fake->Fake）；局部：Tampered → Tampered （正确性 是→是，迁移 Tampered->Tampered）
- 调用/成本：路径 trufor → probe>trufor；调用 1→2；轮次 2→5；PIM 0→0；端到端 39.9→229.4s
- 局部证据前后首裁/终裁（基线）：初裁 Fake/Tampered（工具:trufor;已测局部） → 局部测量后首裁 Fake/Tampered（工具:trufor;已测局部） → 终裁 Fake/Tampered
- 局部证据前后首裁/终裁（新版）：初裁 Uncertain/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Tampered
- 证据强度：强候选数 1→1；TruFor 最大响应/可靠性 0.9892/0.9367 → 0.9892/0.9367；PIM 最大响应 None→None

### 47. `columbia__canong3_canonxt_sub_15__authentic`

- 数据集 / 真值：Columbia / 总体 Real / 局部 Not tampered
- 总体：Real → Real （正确性 是→是，迁移 Real->Real）；局部：Not tampered → Not tampered （正确性 是→是，迁移 Not tampered->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 5→5；PIM 0→0；端到端 86.1→104.5s
- 局部证据前后首裁/终裁（基线）：初裁 Uncertain/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 局部证据前后首裁/终裁（新版）：初裁 Real/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.6913/0.8111 → 0.6913/0.8111；PIM 最大响应 None→None

### 48. `columbia__canong3_canonxt_sub_15__edited`

- 数据集 / 真值：Columbia / 总体 Fake / 局部 Tampered
- 总体：Fake → Real （正确性 是→否，迁移 Fake->Real）；局部：Tampered → Not tampered （正确性 是→否，迁移 Tampered->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 5→5；PIM 0→0；端到端 118.9→114.5s
- 局部证据前后首裁/终裁（基线）：初裁 Uncertain/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Tampered
- 局部证据前后首裁/终裁（新版）：初裁 Real/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.5662/0.7658 → 0.5662/0.7658；PIM 最大响应 None→None
- 基线推理摘要：TruFor 已测量局部编辑，其图级异常分数为 0.2948（低于诊断阈值），但返回了三个自有候选（c1、c2、c3），其中 c1（bbox [0, 0, 528, 375]）响应 0.566（接近候选提取阈值），同区可靠性 0.605（较高），覆盖图像左半部分，与图像中明显的左右拼接痕迹（景深、光线、纹理不一致）高度重合。c1 的响应区域位于书架与门框交界处，该区域是图像拼接的典型位置，且 TruFor 的高可靠性（0.605）支持该响应。原图中该区域无可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区，因此 c1 的响应指向内容编辑。虽然 TruFor 未达到强候选标准（响应未达 0.75），但其响应位置、同区可靠性及原图内容支持局部编辑。结合图像中明显的拼接痕迹，c1 的响应可支持 local_manipulation=Tampered。PIM 尚未测量，但 TruFor 的 c1 候选已提供足够局部证据，无需…
- 新版推理摘要：c1（[0, 0, 528, 375]）：响应 0.566（接近候选提取阈值），同区可靠性 0.605（较高），但未达强候选标准（响应<0.75）。该区域为左侧书架与门框过渡区，原图可见自然边缘和光影过渡，无水印、文字或纹理可解释该响应。响应强度不足以支持局部编辑，符合 Not tampered 条件。 c2（[586, 111, 1000, 240]）：响应 0.563534（接近候选提取阈值），同区可靠性 0.766（较高），但响应未达强档。该区域为门上纸条边缘与门框接缝，原图可见自然接缝和纸条边缘，无非目标结构可解释该响应。响应强度不足以支持局部编辑，符合 Not tampered 条件。 c3（[294, 667, 618, 723]）：响应 0.566195（接近候选提取阈值），同区可靠性 0.500（中等），未达强候选标准。该区域为门框中部，原图可见自然门框结构，无非目标结构可解释该响应。响应强度不足以支持局部编辑，…

### 51. `eb_gen_081_ostrich__original`

- 数据集 / 真值：EditBench / 总体 Fake / 局部 Not tampered
- 总体：Fake → Fake （正确性 是→是，迁移 Fake->Fake）；局部：Tampered → Not tampered （正确性 否→是，迁移 Tampered->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 4→6；PIM 0→0；端到端 147.7→136.7s
- 局部证据前后首裁/终裁（基线）：初裁 Fake/Tampered（工具:probe;未测局部） → 局部测量后首裁 Fake/Tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Tampered
- 局部证据前后首裁/终裁（新版）：初裁 Fake/Tampered（工具:probe;未测局部） → 局部测量后首裁 Fake/Not tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Not tampered
- 证据强度：强候选数 1→1；TruFor 最大响应/可靠性 0.873/0.8877 → 0.873/0.8877；PIM 最大响应 None→None
- 新版强候选未采纳：自然/无痕命中=False，结构命中=True，未讨论=False；句子：未自动命中
- 基线推理摘要：TruFor 已测量局部编辑，其主要候选 c1（bbox [915, 866, 991, 987]）响应 0.873（区域响应明显），同区可靠性 0.805（高），符合强候选标准（响应≥0.75 且可靠性≥0.60），且该区域无具体原图结构（如水印、文字、边界）能解释其位置和形状，因此支持局部 Tampered。PROBE 高分（0.6483，[0.6,0.8)）已支持整体 Fake，局部 Tampered 与整体 Fake 一致。PIM 尚未测量，但其测量结果不会改变局部 Tampered 的结论，因为 TruFor 的强响应已足够支持局部编辑，且该响应区域无自然结构解释。因此，本案可直接结案，无需再调用 PIM。
- 新版推理摘要：c1（bbox [915, 866, 991, 987]）的响应为 0.873（区域响应明显），同区可靠性为 0.805（高），符合强候选标准（区域响应≥0.75 且同区可靠性≥0.60）。该候选区域位于图像右下角水印附近，原图内容为“Parti ImagenSR”水印，其位置、形状和范围与 c1 的响应区域完全吻合。该响应可被原图中的水印结构合理解释，因此该候选应标记为“可解释”而非“支持编辑”。 由于 c1 的响应可被原图水印结构解释，且无其他具体同区反证，该响应不足以支持局部 Tampered。现有证据不足以支持目标局部编辑，且无具体未解疑点，因此局部_manipulation 应为 Not tampered。 综上，整体 verdict 为 Fake，局部_manipulation 为 Not tampered，suspicious_regions 为空（因无具体局部编辑区域需标注），certainty 为 High（P…

### 52. `eb_gen_081_ostrich__edited`

- 数据集 / 真值：EditBench / 总体 Fake / 局部 Tampered
- 总体：Fake → Fake （正确性 是→是，迁移 Fake->Fake）；局部：Tampered → Not tampered （正确性 是→否，迁移 Tampered->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 5→5；PIM 0→0；端到端 149.8→143.9s
- 局部证据前后首裁/终裁（基线）：初裁 Fake/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Tampered
- 局部证据前后首裁/终裁（新版）：初裁 Fake/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Not tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Not tampered
- 证据强度：强候选数 1→1；TruFor 最大响应/可靠性 0.8711/0.7676 → 0.8711/0.7676；PIM 最大响应 None→None
- 新版强候选未采纳：自然/无痕命中=False，结构命中=True，未讨论=False；句子：其中，候选 c2（bbox [915, 864, 993, 988]）具有最强响应（0.871）和较高可靠性（0.768），该区域位于图像右下角“Parti ImagenSR”水印处，该水印本身是图像的一部分，其位置和形状与响应区域完全吻合，因此该响应可解释为非目标结构，不支持局部编辑 | 局部编辑检测工具 trufor 返回图级异常分数 0.7491（图级异常信号明显），但其最强候选 c2（bbox [915, 864, 993, 988]）位于“Parti ImagenSR”水印处，该水印是图像的一部分，其位置和形状与响应区域完全吻合，因此该响应可解释为非目标结构，不支持局部编辑
- 基线推理摘要：PROBE 已测量整图，其原始分数为 0.6450，落在 [0.6, 0.8) 的“较高”区间，该区间增强整图 AI 生成嫌疑，且足以支持整体 Fake 判定。画面中存在多个不合常理的元素（如巨型鸵鸟、不协调的足球门柱、密集的犬类动物），与 AI 生成图像的典型特征相符，进一步支持 PROBE 的高分判断。 局部编辑方面，TruFor 已测量，其图级异常分数为 0.7491（图级异常信号明显），并返回三个自有候选。其中，c2（bbox [915, 864, 993, 988]）为强候选（平均响应 0.871，同区可靠性 0.768），且其位置与原图右下角“Parti ImagenSR”水印重合。该水印是现代AI生成模型标识，其位置和形态与图像内容无直接关联，不能作为局部编辑的直接证据，因此排除。c1（bbox [429, 344, 646, 615]）为中等响应（0.746）且同区可靠性中等（0.474），其位置覆盖鸵鸟主体区域…
- 新版推理摘要：PROBE 工具返回的原始分数为 0.6450，位于 [0.6, 0.8) 的“较高”区间，该区间增强整图 AI 生成嫌疑，且该分数高于 0.5 的官方分类阈值，因此支持整体为 Fake 的结论。画面中鸵鸟体型异常巨大、与周围环境比例失调、背景足球门柱与自然环境融合度低、草坪上犬类动物分布密集且尺寸明显小于鸵鸟，这些元素组合具有明显的超现实主义特征，不符合真实世界物理规律，与 AI 生成图像的典型特征相符。局部编辑检测工具 trufor 已测量，返回图级异常分数 0.7491（图级异常信号明显），并识别出多个候选区域。其中，候选 c2（bbox [915, 864, 993, 988]）具有最强响应（0.871）和较高可靠性（0.768），该区域位于图像右下角“Parti ImagenSR”水印处，该水印本身是图像的一部分，其位置和形状与响应区域完全吻合，因此该响应可解释为非目标结构，不支持局部编辑。候选 c3（bbox [78…

### 53. `eb_gen_026_bird__original`

- 数据集 / 真值：EditBench / 总体 Fake / 局部 Not tampered
- 总体：Fake → Fake （正确性 是→是，迁移 Fake->Fake）；局部：Not tampered → Not tampered （正确性 是→是，迁移 Not tampered->Not tampered）
- 调用/成本：路径 probe>trufor>pim → probe>trufor；调用 3→2；轮次 7→5；PIM 1→0；端到端 216→222.3s
- 局部证据前后首裁/终裁（基线）：初裁 Fake/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Not tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Not tampered
- 局部证据前后首裁/终裁（新版）：初裁 Fake/Not tampered（工具:probe;未测局部） → 局部测量后首裁 Fake/Not tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Not tampered
- 证据强度：强候选数 1→1；TruFor 最大响应/可靠性 0.8888/0.6562 → 0.8888/0.6562；PIM 最大响应 0.8175→None
- 基线强候选未采纳：自然/无痕命中=False，结构命中=True，未讨论=False；句子：候选 c2（bbox [946, 854, 1000, 990]）响应 0.888823（区域响应明显），同区可靠性 0.656176（较高），但该区域在原图中为“Imagen”水印，属于非内容结构，可解释，应排除 | pim 的主要候选 c2（bbox [945, 855, 992, 991]）响应 0.818（区域响应明显），与 trufor 的 c2 重叠，mask IoU 0.851，但该区域在原图中为“Imagen”水印，属于非内容结构，可解释，应排除
- 新版强候选未采纳：自然/无痕命中=False，结构命中=True，未讨论=False；句子：未自动命中

### 54. `eb_gen_026_bird__edited`

- 数据集 / 真值：EditBench / 总体 Fake / 局部 Tampered
- 总体：Fake → Fake （正确性 是→是，迁移 Fake->Fake）；局部：Uncertain → Not tampered （正确性 否→否，迁移 Uncertain->Not tampered）
- 调用/成本：路径 probe>trufor>pim → probe>trufor；调用 3→2；轮次 6→5；PIM 1→0；端到端 175.1→96.8s
- 局部证据前后首裁/终裁（基线）：初裁 Fake/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Uncertain（工具:probe,trufor;已测局部） → 终裁 Fake/Uncertain
- 局部证据前后首裁/终裁（新版）：初裁 Fake/Tampered（工具:probe;未测局部） → 局部测量后首裁 Fake/Not tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Not tampered
- 证据强度：强候选数 1→1；TruFor 最大响应/可靠性 0.8145/0.6357 → 0.8145/0.6357；PIM 最大响应 0.8064→None
- 基线强候选未采纳：自然/无痕命中=False，结构命中=True，未讨论=False；句子：c2 的响应区域虽高，但其位置（右下角）与“Imagen”水印位置高度重合，且水印本身是 AI 生成图像的常见标识，可解释为非内容编辑 | pim 返回主要候选 c2（bbox [946, 856, 992, 991]），响应 0.806（区域响应明显），与 trufor 的 c2 响应区域高度重叠（mask IoU 0.826），且 trufor 的 c2 响应区域与“Imagen”水印位置高度重合
- 新版强候选未采纳：自然/无痕命中=False，结构命中=False，未讨论=True；句子：未自动命中
- 基线推理摘要：PROBE 已测量整图真伪，其原始分数为 0.9841，位于 [0.8,1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现良好（AUROC 0.986），可作为强证据。图像中存在明显 AI 生成特征（如不自然的鸟类形态、水印），与 PROBE 高分一致。 局部编辑问题已由 trufor 和 pim 测量。trufor 返回三个自有候选，其中 c1（bbox [63, 0, 1000, 823]）响应 0.744（区域响应中等），同区可靠性 0.414（中等），覆盖全图 33.5%；c2（bbox [944, 854, 1000, 991]）响应 0.8145（区域响应明显），同区可靠性 0.635（较高）；c3（bbox [97, 312, 183, 394]）响应 0.524（接近候选提取阈值），同区可靠性 0.636（…
- 新版推理摘要：c1 候选区域 [63, 0, 1000, 823] 的 TruFor 响应为 0.744（区域响应中等），同区可靠性为 0.414（中等），未达到强候选标准（响应≥0.75 且可靠性≥0.60）。该区域覆盖图像大部分，但响应强度和可靠性均未达到强档，且无具体同区反证支持局部 Tampered。原图中该区域为鸟形生物与珊瑚礁的混合场景，其形态虽不自然，但未发现能解释该响应的具体同区结构（如水印、文字、自然边缘或纹理），因此该响应不能被合理解释为非目标结构。根据统一局部裁决语义，现有证据不足以支持目标局部编辑，且无具体未解疑点，应判 local_manipulation=Not tampered。PROBE 的强证据支持整体为 Fake，但局部编辑的缺失不影响整体结论。

### 55. `eb_gen_016_letter_style_real__original`

- 数据集 / 真值：EditBench / 总体 Fake / 局部 Not tampered
- 总体：Real → Uncertain （正确性 否→否，迁移 Real->Uncertain）；局部：Not tampered → Not tampered （正确性 是→是，迁移 Not tampered->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 5→6；PIM 0→0；端到端 186.1→128.3s
- 局部证据前后首裁/终裁（基线）：初裁 Real/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Real/Not tampered（工具:probe,trufor;已测局部） → 终裁 Real/Not tampered
- 局部证据前后首裁/终裁（新版）：初裁 Uncertain/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Uncertain/Not tampered（工具:probe,trufor;已测局部） → 终裁 Uncertain/Not tampered
- 证据强度：强候选数 1→1；TruFor 最大响应/可靠性 0.8955/0.7865 → 0.8955/0.7865；PIM 最大响应 None→None
- 基线强候选未采纳：自然/无痕命中=False，结构命中=True，未讨论=False；句子：局部TruFor检测未发现强编辑信号，其高响应区域（c1）与原图中的‘Imagen’水印位置和形状完全吻合，可解释为水印结构，非局部编辑
- 新版强候选未采纳：自然/无痕命中=False，结构命中=True，未讨论=False；句子：未自动命中
- 基线推理摘要：TruFor 返回的候选 c2（bbox [995, 949, 1000, 967]）和 c3（bbox [997, 926, 1000, 931]）响应较低（0.5434 和 0.5225），且位于图像右下角“Imagen”水印的边缘区域。原图中该位置的“Imagen”水印结构清晰，其边缘与候选区域位置和形状完全吻合，因此这些低响应区域可被解释为水印结构的一部分，而非局部编辑。PROBE 工具返回的整图 AI 生成分数为 0.3350，支持图像为真实拍摄。综合判断，图像整体为真实，局部无编辑痕迹，水印为原图内容，非后期添加。
- 新版推理摘要：c1（bbox [946, 854, 1000, 991]）响应 0.895503（区域响应明显），同区可靠性 0.654502（较高），但该区域为“Imagen”水印，是 AI 生成图像的常见标识，而非内容编辑。因此，该响应可解释为非目标结构，不支持局部 Tampered。由于 trufor 未发现显著异常或具体编辑疑点，且所有候选均可解释为非目标结构，现有证据不足以支持局部编辑，支持 Not tampered。

### 56. `eb_gen_016_letter_style_real__edited`

- 数据集 / 真值：EditBench / 总体 Fake / 局部 Tampered
- 总体：Fake → Fake （正确性 是→是，迁移 Fake->Fake）；局部：Tampered → Tampered （正确性 是→是，迁移 Tampered->Tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 5→4；PIM 0→0；端到端 158.1→90.8s
- 局部证据前后首裁/终裁（基线）：初裁 Uncertain/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Tampered
- 局部证据前后首裁/终裁（新版）：初裁 Fake/Tampered（工具:probe,trufor;已测局部） → 局部测量后首裁 Fake/Tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.7856/0.5069 → 0.7856/0.5069；PIM 最大响应 None→None

### 57. `eb_gen_024_cat__original`

- 数据集 / 真值：EditBench / 总体 Fake / 局部 Not tampered
- 总体：Fake → Fake （正确性 是→是，迁移 Fake->Fake）；局部：Uncertain → Not tampered （正确性 否→是，迁移 Uncertain->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 5→5；PIM 0→0；端到端 104.2→114.3s
- 局部证据前后首裁/终裁（基线）：初裁 Fake/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Uncertain（工具:probe,trufor;已测局部） → 终裁 Fake/Uncertain
- 局部证据前后首裁/终裁（新版）：初裁 Fake/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Not tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Not tampered
- 证据强度：强候选数 1→1；TruFor 最大响应/可靠性 0.8298/0.9215 → 0.8298/0.9215；PIM 最大响应 None→None
- 基线强候选未采纳：自然/无痕命中=False，结构命中=False，未讨论=True；句子：未自动命中
- 新版强候选未采纳：自然/无痕命中=False，结构命中=False，未讨论=True；句子：未自动命中
- 基线推理摘要：TruFor（E-a93c612664）已测量，返回主要候选c1（[27, 0, 1000, 1000]），响应0.830（区域响应明显），同区可靠性0.406（中等）。该区域覆盖全图51.8%，响应明显但可靠性中等。原图中该区域包含猫、蛋糕、地毯和水印，无明显内容编辑痕迹。该响应可能为AI生成图像的全局纹理或背景生成特征，而非局部内容篡改。因此，该候选不支持局部Tampered，但不足以排除局部编辑。由于PROBE已支持整体Fake，局部编辑不影响整体结论，故局部标记为Uncertain。
- 新版推理摘要：c1 候选（bbox [27, 0, 1000, 1000]，来源 trufor，可靠性 0.406118）响应 0.830（区域响应明显），但同区可靠性仅为 0.406（中等），未达到强候选标准（同区可靠性需 ≥0.60）。该响应覆盖全图，但原图内容为四只橘猫、蛋糕和地面图案，均为真实拍摄特征，无具体编辑疑点。响应强度虽高，但可靠性不足，且无具体同区反证支持局部 Tampered。结合原图内容、响应位置与形状、区域结构及其他专家结果，现有证据不足以支持局部编辑，且无实质性未解疑点，支持 Not tampered。 因此，当前证据支持整体 Fake，局部编辑为 Not tampered，且无具体未解疑点。

### 58. `eb_gen_024_cat__edited`

- 数据集 / 真值：EditBench / 总体 Fake / 局部 Tampered
- 总体：Fake → Fake （正确性 是→是，迁移 Fake->Fake）；局部：Tampered → Uncertain （正确性 是→否，迁移 Tampered->Uncertain）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 5→4；PIM 0→0；端到端 253.9→91.4s
- 局部证据前后首裁/终裁（基线）：初裁 Fake/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Tampered
- 局部证据前后首裁/终裁（新版）：初裁 Fake/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Uncertain（工具:probe,trufor;已测局部） → 终裁 Fake/Uncertain
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.7984/0.4423 → 0.7984/0.4423；PIM 最大响应 None→None
- 弱/非强响应弃权：基线=False，新版=True；新版原因命中={"insufficient_evidence": ["因此，该响应不足以支持局部 Tampered，但也不构成 Not tampered，因存在显著响应且可靠性不足，形成具体未解疑点", "整体 Fake 由 PROBE 支持，局部 Uncertain 由 TruFor 证据不足导致，二者不冲突", "最终结论：整体 Fake，局部 Uncertain，因 TruFor 证据不足，未达 Tampered 条件"], "weak_or_unreliable_response": ["响应强度虽高，但可靠性中等，且无具体同区反证（如可见接缝、文字或水印解释该区域异常）", "根据 LOCAL DECISION SEMANTICS，TruFor 响应高但可靠性中等时，需结合原图内容、响应位置/形状、区域结构及其他专家结果综合判断", "局部TruFor响应高但可靠性中等，无具体同区反证或非目标结构解释，形成具体未解疑点，故局部为Uncertain"], "no_specific_structure": ["该响应区域包含猫、蛋糕和背景，原图内容自然，无明显编辑痕迹"], "conflict_or_unclear_nature": ["整体 Fake 由 PROBE 支持，局部 Uncertain 由 TruFor 证据不足导致，二者不冲突"]}
- 基线推理摘要：PROBE 已测，分数 0.8938（高档），支持整图 AI 生成，整体 verdict 为 Fake。TruFor 已测，图级异常分数 0.5006（接近阈值），返回三个自有候选（c1、c2、c3），其中 c1（bbox [17, 0, 973, 670]）响应 0.798（区域响应明显），同区可靠性 0.435（中等），strong_candidate=false，strength_basis="区域响应达到强档要求，同区可靠性未达到强档要求"。该候选覆盖全图主要区域，响应明显，但可靠性中等。原图中该区域包含猫、蛋糕、地毯等复杂内容，无明显水印、logo、时间戳或边界结构能解释该热区。因此，该候选支持局部 Tampered。PIM 尚未测量，但 TruFor 已提供足够局部证据，且其响应区域与原图内容一致，无需 PIM 补测。局部 Tampered 时，整体 verdict 必须为 Fake，与 PROBE 结论一致。因此，…
- 新版推理摘要：PROBE 已测，分数 0.8938（高档），支持整体 Fake。TruFor 已测，图级异常分数 0.5006（接近阈值），但其自有候选 c1（bbox [17, 0, 973, 670]）响应 0.798（区域响应明显），同区可靠性 0.435（中等），覆盖全图 28.2%。该响应区域包含猫、蛋糕和背景，原图内容自然，无明显编辑痕迹。响应强度虽高，但可靠性中等，且无具体同区反证（如可见接缝、文字或水印解释该区域异常）。根据 LOCAL DECISION SEMANTICS，TruFor 响应高但可靠性中等时，需结合原图内容、响应位置/形状、区域结构及其他专家结果综合判断。当前无其他专家支持或反证，且无具体非目标结构（如水印、文字、自然边缘）解释该响应。因此，该响应不足以支持局部 Tampered，但也不构成 Not tampered，因存在显著响应且可靠性不足，形成具体未解疑点。故局部结论为 Uncertain。PIM 尚未…

### 60. `eb_gen_110_gecko__edited`

- 数据集 / 真值：EditBench / 总体 Fake / 局部 Tampered
- 总体：Fake → Fake （正确性 是→是，迁移 Fake->Fake）；局部：Not tampered → Not tampered （正确性 否→否，迁移 Not tampered->Not tampered）
- 调用/成本：路径 probe>trufor → probe>trufor；调用 2→2；轮次 5→5；PIM 0→0；端到端 109.3→102.9s
- 局部证据前后首裁/终裁（基线）：初裁 Uncertain/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Not tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Not tampered
- 局部证据前后首裁/终裁（新版）：初裁 Fake/Uncertain（工具:probe;未测局部） → 局部测量后首裁 Fake/Not tampered（工具:probe,trufor;已测局部） → 终裁 Fake/Not tampered
- 证据强度：强候选数 0→0；TruFor 最大响应/可靠性 0.7383/0.5584 → 0.7383/0.5584；PIM 最大响应 None→None

