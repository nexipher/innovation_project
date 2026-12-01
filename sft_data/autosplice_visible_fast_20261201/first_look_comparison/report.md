# AutoSplice 快判首轮观察：基线 vs FIRST LOOK 提示

同一 10 对 + 43680/42724；每张独立单图。只改 fast 首轮观察提示；控制器、结案规则、专家、阈值、缓存口径不变。

## 编辑图（10）

| 指标 | 基线 | FIRST LOOK |
|---|---:|---:|
| 首轮 bbox 命中真值区域 | 0/10 | **0/10** |
| 首轮直接调用局部专家 | 0/10 | **0/10** |
| 一次调用判对 Fake | 4/10 | **3/10** |
| Fake / Real / Uncertain | 4 / 6 / 0 | **3 / 6 / 1** |
| 调用总数 | 10 | **11** |
| 编辑图耗时 | 181.7 s | **209.5 s** |

首轮分类（FIRST LOOK）：
- 命中区域且直接局部专家：**0**
- 命中区域但仍先调全局工具：**0**
- 未命中区域、文字提到对象：**8**
- 未命中区域、文字也未提对象：**2**

## 全部 20 张选中样本

| 指标 | 基线 | FIRST LOOK |
|---|---:|---:|
| 总体判对 | 14/20 | **13/20** |
| 编辑图 Fake | 4/10 | **3/10** |
| 原图 Real 正确 | 10/10 | **10/10** |
| 原图 Fake 误报 | 0/10 | **0/10** |
| 弃权 | 0 | **1** |
| 调用总数 | 20 | **21** |
| 总耗时 | 321.7 s | **345.9 s** |

## 已知参照（单列）

- 43680_1：基线 Fake → FIRST LOOK Real；variant 首轮区域 False，直接局部 False，一次 Fake False。
- 42724_0：基线 Uncertain → FIRST LOOK Uncertain；variant 首轮区域 False，直接局部 False，一次 Fake False。
- 43680 原图：Real → Real；42724 原图：Real → Real。

## 逐图

| sample | class | base verdict | var verdict | base tool | var tool | base bbox hit | var bbox hit | base local | var local | base one-call | var one-call | calls (base→var) | category |
|---|---|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---|---|
| `39579_0__edited` | edited | Real | Real | probe | probe | False | False | False | False | False | False | 1→1 | no_region_no_object |
| `41234_0__edited` | edited | Real | Real | probe | probe | False | False | False | False | False | False | 1→1 | no_region_no_object |
| `45269_0__edited` | edited | Fake | Fake | probe | probe | False | False | False | False | True | True | 1→1 | no_region_text_object |
| `51264_0__edited` | edited | Fake | Fake | probe | probe | False | False | False | False | True | True | 1→1 | no_region_text_object |
| `53969_2__edited` | edited | Real | Real | probe | probe | False | False | False | False | False | False | 1→1 | no_region_text_object |
| `54297_0__edited` | edited | Fake | Fake | probe | probe | False | False | False | False | True | True | 1→1 | no_region_text_object |
| `62070_0__edited` | edited | Real | Real | probe | probe | False | False | False | False | False | False | 1→1 | no_region_text_object |
| `68471_1__edited` | edited | Real | Real | probe | probe | False | False | False | False | False | False | 1→1 | no_region_text_object |
| `69776_0__edited` | edited | Fake | Uncertain | probe | probe | False | False | False | False | True | False | 1→2 | no_region_text_object |
| `70091_0__edited` | edited | Real | Real | probe | probe | False | False | False | False | False | False | 1→1 | no_region_text_object |
| `39579_0__original` | original | Real | Real | probe | probe | None | None | False | False | False | False | 1→1 | original |
| `41234_0__original` | original | Real | Real | probe | probe | None | None | False | False | False | False | 1→1 | original |
| `45269_0__original` | original | Real | Real | probe | probe | None | None | False | False | False | False | 1→1 | original |
| `51264_0__original` | original | Real | Real | probe | probe | None | None | False | False | False | False | 1→1 | original |
| `53969_2__original` | original | Real | Real | probe | probe | None | None | False | False | False | False | 1→1 | original |
| `54297_0__original` | original | Real | Real | probe | probe | None | None | False | False | False | False | 1→1 | original |
| `62070_0__original` | original | Real | Real | probe | probe | None | None | False | False | False | False | 1→1 | original |
| `68471_1__original` | original | Real | Real | probe | probe | None | None | False | False | False | False | 1→1 | original |
| `69776_0__original` | original | Real | Real | probe | probe | None | None | False | False | False | False | 1→1 | original |
| `70091_0__original` | original | Real | Real | probe | probe | None | None | False | False | False | False | 1→1 | original |
