# §14.85 五数据集 60 图：自主 vs 固定三专家

固定组由评测脚本执行 PROBE→TruFor→PIM 各一次；同一 Base Qwen 在快判或深判格式下结案。两种模式 FIRST LOOK=false；快判 LAST CHECK=false，深判 LAST CHECK=true、candidate_exclusion=on。数据、缓存、模型和解码与 §14.84 相同。

## 总览

| 指标 | 自主快判 | 固定快判 | 自主深判 | 固定深判 |
|---|---:|---:|---:|---:|
| 总体判对 | 51 | 44 | 45 | 49 |
| 弃权 | 3 | 2 | 8 | 0 |
| 真图误报 | 4 | 12 | 5 | 10 |
| 调用总数 | 93 | 180 | 146 | 180 |
| 调用均值 | 1.55 | 3 | 2.43 | 3 |
| 总耗时 | 1693.4 | 1091.1 | 5542.6 | 2274.3 |
| 平均耗时 | 28.22 | 18.18 | 92.38 | 37.91 |
| 一次调用判对 | 32 | 0 | 3 | 0 |

## 分数据集

| 数据集 | 指标 | 自主快判 | 固定快判 | 自主深判 | 固定深判 |
|---|---|---:|---:|---:|---:|
| GenImage | 总体判对 | 11 | 8 | 9 | 9 |
| GenImage | 弃权 | 1 | 0 | 1 | 0 |
| GenImage | 真图误报 | 0 | 4 | 2 | 3 |
| GenImage | 调用总数 | 20 | 36 | 30 | 36 |
| GenImage | 总耗时 | 371.1 | 282.1 | 945.6 | 496.2 |
| MNW | 总体判对 | 11 | 9 | 10 | 11 |
| MNW | 弃权 | 0 | 0 | 1 | 0 |
| MNW | 真图误报 | 1 | 3 | 1 | 1 |
| MNW | 调用总数 | 19 | 36 | 33 | 36 |
| MNW | 总耗时 | 397.1 | 300.0 | 1761.7 | 589.3 |
| AutoSplice | 总体判对 | 7 | 7 | 7 | 9 |
| AutoSplice | 弃权 | 1 | 2 | 3 | 0 |
| AutoSplice | 真图误报 | 3 | 3 | 1 | 3 |
| AutoSplice | 调用总数 | 19 | 36 | 27 | 36 |
| AutoSplice | 总耗时 | 295.9 | 151.4 | 926.2 | 281.2 |
| Columbia | 总体判对 | 11 | 9 | 9 | 8 |
| Columbia | 弃权 | 0 | 0 | 1 | 0 |
| Columbia | 真图误报 | 0 | 2 | 1 | 3 |
| Columbia | 调用总数 | 22 | 36 | 24 | 36 |
| Columbia | 总耗时 | 415.2 | 163.9 | 789.4 | 452.4 |
| EditBench | 总体判对 | 11 | 11 | 10 | 12 |
| EditBench | 弃权 | 1 | 0 | 2 | 0 |
| EditBench | 真图误报 | 0 | 0 | 0 | 0 |
| EditBench | 调用总数 | 13 | 36 | 32 | 36 |
| EditBench | 总耗时 | 214.0 | 193.7 | 1119.7 | 455.2 |

## 深判整图与局部

| 数据集 | 指标 | 自主深判 | 固定深判 |
|---|---|---:|---:|
| GenImage | 整图来源判对 | 12 | 10 |
| GenImage | 编辑局部 Tampered | 0 | 0 |
| GenImage | 未编辑局部误报 | 3 | 3 |
| GenImage | 定位 IoU | None | None |
| MNW | 整图来源判对 | 10 | 11 |
| MNW | 编辑局部 Tampered | 0 | 0 |
| MNW | 未编辑局部误报 | 2 | 3 |
| MNW | 定位 IoU | None | None |
| AutoSplice | 整图来源判对 | 4 | 5 |
| AutoSplice | 编辑局部 Tampered | 0 | 3 |
| AutoSplice | 未编辑局部误报 | 1 | 1 |
| AutoSplice | 定位 IoU | 0.0 | 0.253 |
| Columbia | 整图来源判对 | 9 | 12 |
| Columbia | 编辑局部 Tampered | 5 | 5 |
| Columbia | 未编辑局部误报 | 1 | 3 |
| Columbia | 定位 IoU | 0.816 | 0.817 |
| EditBench | 整图来源判对 | 10 | 12 |
| EditBench | 编辑局部 Tampered | 4 | 5 |
| EditBench | 未编辑局部误报 | 2 | 5 |
| EditBench | 定位 IoU | 0.285 | 0.365 |

## 固定调用挽回 / 新增错误 / 自主少调仍判对

### fast
- 固定挽回（3）：`genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`, `autosplice__41587__edited`, `eb_gen_016_letter_style_real__edited`
- 固定新增错误（10）：`genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95`, `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95`, `genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95`, `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95`, `mnw__Real__DIV2K_valid_HR__0858__q95`, `mnw__Real__DIV2K_valid_HR__0814__q95`, `autosplice__63067__authentic`, `columbia__canonxt_kodakdcs330_sub_11__authentic`, `columbia__canong3_canonxt_sub_15__authentic`, `eb_gen_016_letter_style_real__original`
- 自主少调仍判对（36）：`genimage__Midjourney__303_midjourney_198__q95`, `genimage__ADM__161_adm_85__q95`, `genimage__Wukong__425_wukong_image188__q95`, `genimage__SD14__977_sdv4_00143__q95`, `genimage__SD15__836_sdv5_00039__q95`, `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95`, `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95`, `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95`, `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95`, `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95`, `mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95`, `mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95`, `mnw__Real__DIV2K_valid_HR__0879__q95`, `mnw__Real__DIV2K_valid_HR__0824__q95`, `autosplice__44747__edited`, `autosplice__67476__edited`, `autosplice__63067__edited`, `autosplice__51724__edited`, `autosplice__55762__edited`, `columbia__canonxt_kodakdcs330_sub_19__authentic`, `columbia__canonxt_kodakdcs330_sub_19__edited`, `columbia__canonxt_kodakdcs330_sub_11__edited`, `columbia__canong3_kodakdcs330_sub_18__edited`, `columbia__canong3_kodakdcs330_sub_04__authentic`, `columbia__canong3_kodakdcs330_sub_04__edited`, `columbia__canong3_kodakdcs330_sub_13__edited`, `eb_gen_045_letter_style_outdoor__original`, `eb_gen_045_letter_style_outdoor__edited`, `eb_gen_081_ostrich__original`, `eb_gen_081_ostrich__edited`, `eb_gen_026_bird__original`, `eb_gen_026_bird__edited`, `eb_gen_024_cat__original`, `eb_gen_024_cat__edited`, `eb_gen_110_gecko__original`, `eb_gen_110_gecko__edited`

### deep
- 固定挽回（7）：`genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95`, `mnw__Real__DIV2K_valid_HR__0808__q95`, `autosplice__41587__edited`, `autosplice__67476__edited`, `columbia__canonxt_kodakdcs330_sub_11__authentic`, `eb_gen_045_letter_style_outdoor__original`, `eb_gen_110_gecko__edited`
- 固定新增错误（3）：`genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95`, `columbia__canonxt_kodakdcs330_sub_19__authentic`, `columbia__canong3_kodakdcs330_sub_04__authentic`
- 自主少调仍判对（21）：`genimage__ADM__161_adm_85__q95`, `genimage__Wukong__425_wukong_image188__q95`, `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95`, `genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95`, `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95`, `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95`, `mnw__Real__DIV2K_valid_HR__0858__q95`, `autosplice__44747__edited`, `autosplice__41587__authentic`, `autosplice__55762__authentic`, `autosplice__55762__edited`, `columbia__canonxt_kodakdcs330_sub_19__edited`, `columbia__canonxt_kodakdcs330_sub_11__edited`, `columbia__canong3_kodakdcs330_sub_18__authentic`, `columbia__canong3_kodakdcs330_sub_18__edited`, `columbia__canong3_kodakdcs330_sub_04__edited`, `columbia__canong3_kodakdcs330_sub_13__edited`, `eb_gen_081_ostrich__original`, `eb_gen_016_letter_style_real__original`, `eb_gen_016_letter_style_real__edited`, `eb_gen_110_gecko__original`

## AutoSplice 6 张编辑图

| 样本 | 自主局部 | 固定局部 | TruFor IoU/覆盖 | PIM IoU/覆盖 | 分类 |
|---|---|---|---|---|---|
| `autosplice__44747__edited` | Uncertain | Tampered | 0.805/1.364 | 0.817/1.385 | 强证据被采纳 |
| `autosplice__41587__edited` | Not tampered | Tampered | 0.660/1.094 | 0.601/1.167 | 强证据被采纳 |
| `autosplice__67476__edited` | Uncertain | Uncertain | 0.168/0.273 | 0.845/1.377 | 模型拿到有力证据仍排除 |
| `autosplice__63067__edited` | Uncertain | Uncertain | 0.048/0.066 | 0.963/1.329 | 模型拿到有力证据仍排除 |
| `autosplice__51724__edited` | Not tampered | Uncertain | 0.002/0.002 | 0.058/0.060 | 专家热区未覆盖编辑区 |
| `autosplice__55762__edited` | Uncertain | Tampered | 0.041/0.042 | 0.041/0.042 | 热区未覆盖编辑区但模型仍判 Tampered（定位错误） |

## 解读

- **固定快判不比自主快判好**：总体 51/60→44/60，真图误报 4/24→12/24；固定组每张 3 次调用，只挽回 3 张，却新增 10 张错误。自主快判有 36 张在调用更少（多数 1 次）时仍判对。强制把三份证据都投给快判，会把原本单 PROBE 正确的真图/生成图推成错误。
- **固定深判总体提升，但代价是真图误报和局部误报**：总体 45/60→49/60，弃权 8→0，整图来源 45/60→50/60；但真图误报 5/24→10/24，局部误报 9/42→15/42。局部 Tampered 9/18→13/18，IoU 0.367→0.478；固定组多出 7 张挽回、3 张新增错误，同时 21 张自主少调仍判对。
- **AutoSplice 6 张编辑图局部 0/6→3/6**：44747、41587 在 TruFor/PIM 同区强响应下判 Tampered，属于证据被采纳；55762 虽然也判 Tampered，但热区与编辑掩码 IoU 仅 0.041，属于标签对、定位错。67476、63067 的 PIM 候选覆盖编辑区（IoU 0.845/0.963），模型仍以“PIM 无图级分数/可靠性不足、原图自然”保留 Uncertain，属于拿到有力证据后仍排除。51724 的热区基本没有覆盖编辑区（IoU 0.002/0.058），局部 Uncertain。
- **PIM 没有独立挽回任何一张 AutoSplice edited**：44747/41587 的 TruFor 已同区命中，PIM 只是佐证；67476/63067 的 PIM 强响应被模型排除；51724 连 PIM 也没覆盖。固定组提高局部检出，主要来自 TruFor 同区强证据被采纳，而不是 PIM 单独补测。
- **定位问题**：固定深判 AutoSplice IoU 0.253（44747 0.817、41587 0.660、55762 0.041，其余 0）；55762 说明“局部 Tampered”标签正确不等于候选框正确，不能只按标签计成功。
- **固定深判的副作用**：GenImage/MNW 生成图的局部误报各 3 张，EditBench 生成底图 5 张；这些图本来没有局部编辑，固定三专家反而让模型更容易把生成伪影写成局部 Tampered。

## 下一轮 SFT 最该训练的行为

最该训练的是 **“固定三专家同区强证据 → 局部 Tampered + 对应候选框”的证据采纳与定位行为**，而不是继续增加专家调用：

- 正向样本：TruFor/PIM 在同一具体内容区域有高响应，且 TruFor 同区可靠性高（如 44747、41587），模型应直接输出局部 Tampered，并选与热区一致的 bbox；不能因为肉眼看不出改动、或整图 PROBE 指向 AI-generated，就改回 Uncertain/Not tampered。
- 负向/校准样本：PIM 只有全图级热图、无同区可靠性，或候选框不覆盖编辑区（如 51724、55762）时，不能仅凭图级分数报局部 Tampered；应保留 Uncertain 或要求补测，避免把生成图/生成底图误报成局部编辑。
- 对 67476/63067 这类“PIM 覆盖编辑区但无图级分数”的样本，SFT 应教模型使用候选框与同区证据，而不是只看 PIM 是否有标量分数；这是本轮最明确的固定三专家收益缺口。

本轮只做固定调用对照和分析，运行时代码沿用 main，不启动 SFT；固定调用可作为下一轮 SFT 的行为对照数据。

## 轨迹

- 自主：`batch{1,2}/{fast,deep}/traces/`
- 固定：`batch{1,2}/fixed_{fast,deep}/traces/`
- 逐图对照：`comparison_fixed/per_image.csv`、`per_image.json`
