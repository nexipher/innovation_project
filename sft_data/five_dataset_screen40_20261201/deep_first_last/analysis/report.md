# 五数据集 40 张 Base 深判（FIRST LOOK + LAST CHECK）

固定种子 `20261201`；40 张 JPEG-q95；Base Qwen3-VL、deep、probe+trufor；FIRST LOOK 与 LAST CHECK 显式开启；Real guard/四宫格/LoRA 关闭。每张单图独立 session；标签/配对/mask 只在离线统计使用。

## 总体（与快判参考）

| 模式 | 判对（弃权分母） | Fake 检出 | 真图误报 | 弃权 | 首调 probe/trufor | 调用 | 耗时 |
|---|---:|---:|---:|---:|---|---:|---:|
| 快判参考 | 28/40 (70.0%) | 15/24 | 3/16 | 4 | 40/0 | 42 | 693.6 s |
| 深判 FIRST LOOK+LAST CHECK | 32/40 (80.0%) | 20/24 | 3/16 | 2 | 35/5 | 77 | 2438.6 s |

- 首轮 `Suspected Region` 非 none：**2/40**；首调 TruFor：**5/40**。

## 分数据集

| 数据集 | n | 判对 | Fake 检出 | 真图误报 | 弃权 | 首调 probe/trufor | 调用 | 耗时 |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| GenImage | 8 | 6/8 (75.0%) | 4/4 | 1/4 | 1 | 8/0 | 16 | 449.5 s |
| MNW | 8 | 5/8 (62.5%) | 2/4 | 1/4 | 0 | 8/0 | 16 | 525.6 s |
| AutoSplice | 8 | 6/8 (75.0%) | 3/4 | 1/4 | 1 | 8/0 | 16 | 484.0 s |
| Columbia | 8 | 7/8 (87.5%) | 3/4 | 0/4 | 0 | 5/3 | 13 | 424.0 s |
| EditBench | 8 | 8/8 (100.0%) | 8/8 | — | 0 | 6/2 | 16 | 555.4 s |

## 快判参考 vs 深判（分数据集判对）

| 数据集 | 快判 | 深判 | 变化 |
|---|---:|---:|---:|
| GenImage | 6/8 | 6/8 | +0 |
| MNW | 5/8 | 5/8 | +0 |
| AutoSplice | 5/8 | 6/8 | +1 |
| Columbia | 4/8 | 7/8 | +3 |
| EditBench | 8/8 | 8/8 | +0 |

## 整图 / 局部分项（只算明确标签）

| 分项 | n | 判对 | 弃权 | 判错 |
|---|---:|---:|---:|---:|
| 整图生成（GenImage+MNW+EditBench） | 24 | 20 | 0 | 4 |
| 局部篡改（AutoSplice+Columbia+EditBench） | 24 | 15 | 7 | 2 |

- 整图只用 GenImage + MNW + EditBench（EditBench 原图/编辑图都算 AI-generated）；
AutoSplice/Columbia 的整图是真实底图+局部编辑，未纳入整图分项。
- 局部只用 AutoSplice + Columbia + EditBench（原图 Not tampered、编辑图 Tampered）；
GenImage/MNW 无局部编辑真值，未纳入局部分项。

## 拼接图局部首调 / Fake 依据

| 子集 | n | 局部首调 | 比例 | 判 Fake | 依据 |
|---|---:|---:|---:|---:|---|
| AutoSplice 编辑图 | 4 | 0 | 0.0% | 3 | {'local_manipulation': 2, 'whole_image': 1} |
| Columbia spliced | 4 | 3 | 75.0% | 3 | {'local_manipulation': 3} |

## EditBench 原图 / 编辑图

| 组 | n | 判 Fake | 判 Real | 弃权 | 首调 probe/trufor | 局部 Tampered | 局部编辑为依据 |
|---|---:|---:|---:|---:|---|---:|---:|
| original | 4 | 4 | 0 | 0 | 3/1 | 0 | 0 |
| edited | 4 | 4 | 0 | 0 | 3/1 | 1 | 0 |

## LAST CHECK

- 触发 **40/40**；补测 37 张；结论改变 **6/40**。
- 复核类型：{'closing_gap': 7, 'coverage_review': 35}；跟进：{'called': 37, 'concluded_without_new_measurement': 5}；一次 session 收到两类复核：2 张。
- `genimage__BigGAN__319_biggan_00035__q95`（GenImage，Fake）：Uncertain → **Fake**，跟进 called。
- `autosplice__50949__2__q95`（AutoSplice，Fake）：Real → **Fake**，跟进 called。
- `autosplice__70124__2__q95`（AutoSplice，Fake）：Uncertain → **Fake**，跟进 called。
- `autosplice__43680__2__q95`（AutoSplice，Fake）：Uncertain → **Fake**，跟进 called。
- `eb_gen_038_gecko__original`（EditBench，Fake）：Uncertain → **Fake**，跟进 called。
- `eb_gen_086_gecko__edited`（EditBench，Fake）：Uncertain → **Fake**，跟进 called。

- 6 张改判全部是 Fake 真值：LAST CHECK 前为 Real（1）或 Uncertain（5），复核并补测后改为 Fake；没有把原本正确的结论改错。

## 结论

- 深判 32/40（80.0%），比快判参考 28/40 高 **4 张**；Fake 检出 20/24（快判 15/24），真图误报仍为 3/16（没有新增误报），弃权 2（快判 4）。
- 增益集中在 AutoSplice（5→6）和 Columbia（4→7）；GenImage/MNW/EditBench 的总体判对数不变。
- FIRST LOOK 使局部首调从快判的 0/8（AutoSplice+Columbia 拼接图）变为 **Columbia 3/4、AutoSplice 0/4**；首轮区域仍只有 2/40。AutoSplice 的三张 Fake 中两张靠局部证据、一张靠整图生成。
- LAST CHECK 触发 40/40、补测 37 张、改变 6 张结论；总调用 77（快判 42），总耗时 2438.6 s（快判 693.6 s），约 3.5 倍。

## 逐图

| dataset | sample | label | verdict | Fake 依据 | whole | local | 首调 | 调用 | LAST CHECK | 改变 |
|---|---|---|---|---|---|---|---|---:|---|---|
| GenImage | `genimage__BigGAN__319_biggan_00035__q95` | Fake | Fake | whole_image | AI-generated | Not tampered | probe | 2 | Uncertain→Fake | Y |
| GenImage | `genimage__Glide__GLIDE_1000_200_03_317_glide_00035__q95` | Fake | Fake | whole_image | AI-generated | Not tampered | probe | 2 | Fake→Fake | N |
| GenImage | `genimage__SD15__157_sdv5_00027__q95` | Fake | Fake | whole_image | AI-generated | Not tampered | probe | 2 | Fake→Fake | N |
| GenImage | `genimage__VQDM__VQDM_1000_200_01_177_vqdm_00143__q95` | Fake | Fake | whole_image | AI-generated | Not tampered | probe | 2 | Fake→Fake | N |
| GenImage | `genimage__Real__69de0bdf-646c-487c-8c64-71e63473ff60__q95` | Real | Real | — | Real | Uncertain | probe | 2 | Real→Real | N |
| GenImage | `genimage__Real__54040988-44a4-4be3-bd0b-9066cd431e6b__q95` | Real | Fake | whole_image | AI-generated | Not tampered | probe | 2 | Fake→Fake | N |
| GenImage | `genimage__Real__80e11558-9b98-4bf6-8442-246ae2bd8f96__q95` | Real | Real | — | Real | Not tampered | probe | 2 | Real→Real | N |
| GenImage | `genimage__Real__3f5f1cec-c528-464e-addb-a2a01aeceab1__q95` | Real | Uncertain | — | Real | Uncertain | probe | 2 | Uncertain→Uncertain | N |
| MNW | `Adobe_Firefly_v4__Adobe_Firefly_4_762aa34a2fa7461ab8d186c8f__jpeg_q95` | Fake | Fake | whole_image | AI-generated | Uncertain | probe | 2 | Fake→Fake | N |
| MNW | `ByteDance_Seedream_v4__ByteDance_Seedream_v4_5f1b5f9d02354c2eb17058e7d__jpeg_q95` | Fake | Fake | whole_image | AI-generated | Not tampered | probe | 2 | Fake→Fake | N |
| MNW | `Google_Imagen4__Google_Imagen4_d3ec616aa90b40239866c0220__jpeg_q95` | Fake | Real | — | Real | Not tampered | probe | 2 | Real→Real | N |
| MNW | `Midjourney_v7__Midjourney_v7_150f2be811e04c2fad6a29d25__jpeg_q95` | Fake | Real | — | Real | Not tampered | probe | 2 | Real→Real | N |
| MNW | `DIV2K_valid_HR__0857__jpeg_q95` | Real | Fake | whole_image | AI-generated | Not tampered | probe | 2 | Fake→Fake | N |
| MNW | `DIV2K_valid_HR__0822__jpeg_q95` | Real | Real | — | Real | Not tampered | probe | 2 | Real→Real | N |
| MNW | `DIV2K_valid_HR__0879__jpeg_q95` | Real | Real | — | Real | Not tampered | probe | 2 | Real→Real | N |
| MNW | `DIV2K_valid_HR__0858__jpeg_q95` | Real | Real | — | Real | Not tampered | probe | 2 | Real→Real | N |
| AutoSplice | `autosplice__50949__2__q95` | Fake | Fake | local_manipulation | Real | Tampered | probe | 2 | Real→Fake | Y |
| AutoSplice | `autosplice__50949__authentic__q95` | Real | Real | — | Real | Not tampered | probe | 2 | Real→Real | N |
| AutoSplice | `autosplice__64392__2__q95` | Fake | Uncertain | — | Uncertain | Uncertain | probe | 2 | Uncertain→Uncertain | N |
| AutoSplice | `autosplice__64392__authentic__q95` | Real | Fake | whole_image | AI-generated | Uncertain | probe | 2 | Fake→Fake | N |
| AutoSplice | `autosplice__70124__2__q95` | Fake | Fake | whole_image | AI-generated | Tampered | probe | 2 | Uncertain→Fake | Y |
| AutoSplice | `autosplice__70124__authentic__q95` | Real | Real | — | Real | Not tampered | probe | 2 | Real→Real | N |
| AutoSplice | `autosplice__43680__2__q95` | Fake | Fake | local_manipulation | Real | Tampered | probe | 2 | Uncertain→Fake | Y |
| AutoSplice | `autosplice__43680__authentic__q95` | Real | Real | — | Real | Not tampered | probe | 2 | Real→Real | N |
| Columbia | `columbia__canonxt_kodakdcs330_sub_04__spliced` | Fake | Fake | local_manipulation | Uncertain | Tampered | trufor | 1 | Fake→Fake | N |
| Columbia | `columbia__canong3_canonxt_sub_12__spliced` | Fake | Fake | local_manipulation | Uncertain | Uncertain | trufor | 1 | Fake→Fake | N |
| Columbia | `columbia__nikond70_canonxt_sub_04__spliced` | Fake | Real | — | Real | Uncertain | probe | 2 | Real→Real | N |
| Columbia | `columbia__canong3_canonxt_sub_07__spliced` | Fake | Fake | local_manipulation | Uncertain | Tampered | trufor | 1 | Fake→Fake | N |
| Columbia | `columbia__kodakdcs330_02_sub_01__authentic` | Real | Real | — | Real | Uncertain | probe | 2 | Real→Real | N |
| Columbia | `columbia__canong3_02_sub_02__authentic` | Real | Real | — | Real | Not tampered | probe | 2 | Real→Real | N |
| Columbia | `columbia__nikond70_11_sub_04__authentic` | Real | Real | — | Real | Not tampered | probe | 2 | Real→Real | N |
| Columbia | `columbia__canonxt_02_sub_06__authentic` | Real | Real | — | Real | Not tampered | probe | 2 | Real→Real | N |
| EditBench | `eb_gen_064_triangle__original` | Fake | Fake | whole_image | AI-generated | Uncertain | probe | 2 | Fake→Fake | N |
| EditBench | `eb_gen_064_triangle__edited` | Fake | Fake | whole_image | AI-generated | Uncertain | probe | 2 | Fake→Fake | N |
| EditBench | `eb_gen_038_gecko__original` | Fake | Fake | whole_image | AI-generated | Not tampered | trufor | 2 | Uncertain→Fake | Y |
| EditBench | `eb_gen_038_gecko__edited` | Fake | Fake | whole_image | AI-generated | Tampered | probe | 2 | Fake→Fake | N |
| EditBench | `eb_gen_058_pangolin__original` | Fake | Fake | whole_image | AI-generated | Not tampered | probe | 2 | Fake→Fake | N |
| EditBench | `eb_gen_058_pangolin__edited` | Fake | Fake | whole_image | AI-generated | Not tampered | probe | 2 | Fake→Fake | N |
| EditBench | `eb_gen_086_gecko__original` | Fake | Fake | whole_image | AI-generated | Not tampered | probe | 2 | Fake→Fake | N |
| EditBench | `eb_gen_086_gecko__edited` | Fake | Fake | whole_image | AI-generated | Not tampered | trufor | 2 | Uncertain→Fake | Y |

## 产物

- `deep_first_last/{records.json,run_meta.json,traces/}`；
- `deep_first_last/analysis/{per_image.csv,summary.json,report.md}`；
- 工具：`scripts/{run_five_dataset_deep_shared,analyze_five_dataset_deep_shared}.py`。

## 边界

40 张开发小试，样本量小，不能外推总体性能；未改专家/阈值，未训练。
