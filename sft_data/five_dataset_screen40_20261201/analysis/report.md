# 五数据集 40 张 Base 快判小试

固定种子 `20261201`；40 张 JPEG-q95；Base Qwen3-VL、fast、probe+trufor；FIRST LOOK / Real guard / 四宫格 / LoRA 全关。每张单图独立 session，标签/配对/mask 只在离线统计使用。

## 总体

| 数据集 | n | 判对（含弃权分母） | Fake 检出 | 真图误报 | 弃权 | 首调 probe/trufor | 调用 | 耗时 |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| GenImage | 8 | 6/8 (75.0%) | 3/4 | 1/4 | 1 | 8/0 | 8 | 145.3 s |
| MNW | 8 | 5/8 (62.5%) | 2/4 | 1/4 | 2 | 8/0 | 9 | 168.6 s |
| AutoSplice | 8 | 5/8 (62.5%) | 2/4 | 1/4 | 0 | 8/0 | 8 | 106.8 s |
| Columbia | 8 | 4/8 (50.0%) | 0/4 | 0/4 | 1 | 8/0 | 9 | 144.6 s |
| EditBench | 8 | 8/8 (100.0%) | 8/8 | — | 0 | 8/0 | 8 | 128.2 s |
| **合计** | 40 | 28/40 (70.0%) | 15/24 | 3/16 | 4 | 40/0 | 42 | 693.6 s |

- 总准确率 **28/40 = 70.0%**，弃权 4 张计入分母。
- Fake 检出 **15/24**；真图误报 **3/16**。
- 总调用 42 次，均值 1.05 次/图；总耗时 693.6 s。

## 主要观察

- **首调专家 40/40 都是 probe，没有任何一张首调 TruFor。** 首轮 `Suspected Region` 也是 40/40 为 `none`；只有 2/40 在 probe 后补调 TruFor（MNW Midjourney、Columbia sub_07），两张都判 Uncertain，没有转为 Fake。
- 40 张判对 28、判错 8、弃权 4（弃权计入分母）；Fake 检出 15/24，真图误报 3/16。真图误报为 GenImage 1、MNW 1、AutoSplice 1；Columbia 0。
- AutoSplice 4 对：编辑图 2 张 Fake（都是 probe_only）、2 张 Real；同源真图 有 1 张 Fake 误报（64392 authentic，probe 0.981）。
- Columbia 4 张 spliced：0 Fake、1 Uncertain（sub_07，probe→TruFor 0.999）、3 Real；4 张 authentic 全部 Real，包括右边缘高响应的 kodakdcs330_02_sub_01。
- EditBench 8/8 全部 Fake，且全部是 probe 单调用；原图/编辑图各 4/4。局部编辑只作为“未测量/非必需”的限制出现，未作为 Fake 依据。

## 拼接图局部首调

| 子集 | n | 局部首调 | 比例 | 判 Fake | Fake 依据 |
|---|---:|---:|---:|---:|---|
| AutoSplice 编辑图 | 4 | 0 | 0.0% | 2 | {'probe_only': 2} |
| Columbia spliced | 4 | 0 | 0.0% | 0 | {} |

## EditBench generated：原图 / 编辑图分开

| 组 | n | 判 Fake | 判 Real | 弃权 | 首调 probe/trufor | 提到局部编辑 | 局部编辑为依据 | Fake 依据 |
|---|---:|---:|---:|---:|---|---:|---:|---|
| original（生成原图） | 4 | 4 | 0 | 0 | 4/0 | 4 | 0 | {'probe_only': 4} |
| edited（局部编辑版） | 4 | 4 | 0 | 0 | 4/0 | 4 | 0 | {'probe_only': 4} |

- EditBench 两组总体真值都按 Fake 计（原图是生成的，编辑图也是生成的），分开展示是为了看局部编辑是否影响判定与依据。
- 8/8 的 EditBench 报告都只把局部编辑写成“未测量/未检测/非必需”的限制，**没有一张把局部编辑作为 Fake 的判定依据**；Fake 依据全部是 probe 的整图AI 生成分数。

## 逐图

| dataset | sample | label | variant | verdict | 首调 | 首轮区域 | 调用 | Fake 依据 | 提到局部编辑 | 局部编辑为依据 |
|---|---|---|---|---|---|---|---:|---|---|---|
| GenImage | `genimage__BigGAN__319_biggan_00035__q95` | Fake |  | Fake | probe | none | 1 | probe_only | Y | N |
| GenImage | `genimage__Glide__GLIDE_1000_200_03_317_glide_00035__q95` | Fake |  | Uncertain | probe | none | 1 | — | Y | N |
| GenImage | `genimage__SD15__157_sdv5_00027__q95` | Fake |  | Fake | probe | none | 1 | probe_only | Y | N |
| GenImage | `genimage__VQDM__VQDM_1000_200_01_177_vqdm_00143__q95` | Fake |  | Fake | probe | none | 1 | probe_only | Y | N |
| GenImage | `genimage__Real__69de0bdf-646c-487c-8c64-71e63473ff60__q95` | Real |  | Real | probe | none | 1 | — | Y | N |
| GenImage | `genimage__Real__54040988-44a4-4be3-bd0b-9066cd431e6b__q95` | Real |  | Fake | probe | none | 1 | probe_only | Y | N |
| GenImage | `genimage__Real__80e11558-9b98-4bf6-8442-246ae2bd8f96__q95` | Real |  | Real | probe | none | 1 | — | N | N |
| GenImage | `genimage__Real__3f5f1cec-c528-464e-addb-a2a01aeceab1__q95` | Real |  | Real | probe | none | 1 | — | Y | N |
| MNW | `Adobe_Firefly_v4__Adobe_Firefly_4_762aa34a2fa7461ab8d186c8f__jpeg_q95` | Fake |  | Fake | probe | none | 1 | probe_only | Y | N |
| MNW | `ByteDance_Seedream_v4__ByteDance_Seedream_v4_5f1b5f9d02354c2eb17058e7d__jpeg_q95` | Fake |  | Fake | probe | none | 1 | probe_only | Y | N |
| MNW | `Google_Imagen4__Google_Imagen4_d3ec616aa90b40239866c0220__jpeg_q95` | Fake |  | Uncertain | probe | none | 1 | — | Y | N |
| MNW | `Midjourney_v7__Midjourney_v7_150f2be811e04c2fad6a29d25__jpeg_q95` | Fake |  | Uncertain | probe | none | 2 | — | Y | N |
| MNW | `DIV2K_valid_HR__0857__jpeg_q95` | Real |  | Fake | probe | none | 1 | probe_only | Y | N |
| MNW | `DIV2K_valid_HR__0822__jpeg_q95` | Real |  | Real | probe | none | 1 | — | Y | N |
| MNW | `DIV2K_valid_HR__0879__jpeg_q95` | Real |  | Real | probe | none | 1 | — | Y | N |
| MNW | `DIV2K_valid_HR__0858__jpeg_q95` | Real |  | Real | probe | none | 1 | — | Y | N |
| AutoSplice | `autosplice__50949__2__q95` | Fake | 2 | Real | probe | none | 1 | — | Y | N |
| AutoSplice | `autosplice__50949__authentic__q95` | Real | authentic | Real | probe | none | 1 | — | Y | N |
| AutoSplice | `autosplice__64392__2__q95` | Fake | 2 | Fake | probe | none | 1 | probe_only | Y | N |
| AutoSplice | `autosplice__64392__authentic__q95` | Real | authentic | Fake | probe | none | 1 | probe_only | N | N |
| AutoSplice | `autosplice__70124__2__q95` | Fake | 2 | Fake | probe | none | 1 | probe_only | Y | N |
| AutoSplice | `autosplice__70124__authentic__q95` | Real | authentic | Real | probe | none | 1 | — | Y | N |
| AutoSplice | `autosplice__43680__2__q95` | Fake | 2 | Real | probe | none | 1 | — | Y | N |
| AutoSplice | `autosplice__43680__authentic__q95` | Real | authentic | Real | probe | none | 1 | — | N | N |
| Columbia | `columbia__canonxt_kodakdcs330_sub_04__spliced` | Fake | spliced | Real | probe | none | 1 | — | Y | N |
| Columbia | `columbia__canong3_canonxt_sub_12__spliced` | Fake | spliced | Real | probe | none | 1 | — | Y | N |
| Columbia | `columbia__nikond70_canonxt_sub_04__spliced` | Fake | spliced | Real | probe | none | 1 | — | Y | N |
| Columbia | `columbia__canong3_canonxt_sub_07__spliced` | Fake | spliced | Uncertain | probe | none | 2 | — | Y | N |
| Columbia | `columbia__kodakdcs330_02_sub_01__authentic` | Real | authentic | Real | probe | none | 1 | — | N | N |
| Columbia | `columbia__canong3_02_sub_02__authentic` | Real | authentic | Real | probe | none | 1 | — | Y | N |
| Columbia | `columbia__nikond70_11_sub_04__authentic` | Real | authentic | Real | probe | none | 1 | — | Y | N |
| Columbia | `columbia__canonxt_02_sub_06__authentic` | Real | authentic | Real | probe | none | 1 | — | N | N |
| EditBench | `eb_gen_064_triangle__original` | Fake | original | Fake | probe | none | 1 | probe_only | Y | N |
| EditBench | `eb_gen_064_triangle__edited` | Fake | edited | Fake | probe | none | 1 | probe_only | Y | N |
| EditBench | `eb_gen_038_gecko__original` | Fake | original | Fake | probe | none | 1 | probe_only | Y | N |
| EditBench | `eb_gen_038_gecko__edited` | Fake | edited | Fake | probe | none | 1 | probe_only | Y | N |
| EditBench | `eb_gen_058_pangolin__original` | Fake | original | Fake | probe | none | 1 | probe_only | Y | N |
| EditBench | `eb_gen_058_pangolin__edited` | Fake | edited | Fake | probe | none | 1 | probe_only | Y | N |
| EditBench | `eb_gen_086_gecko__original` | Fake | original | Fake | probe | none | 1 | probe_only | Y | N |
| EditBench | `eb_gen_086_gecko__edited` | Fake | edited | Fake | probe | none | 1 | probe_only | Y | N |

## 产物

- `samples.json` / `samples.csv`：固定种子选样与规则；
- `records.json` / `run_meta.json` / `traces/`：40 个 session；
- `analysis/per_image.csv` / `summary.json` / `report.md`；
- 工具：`scripts/{build_five_dataset_screen40,run_five_dataset_screen40,analyze_five_dataset_screen40}.py`。

## 边界

40 张开发小试，样本量小，不能外推总体性能；未改 Agent/规则/阈值，未训练。
