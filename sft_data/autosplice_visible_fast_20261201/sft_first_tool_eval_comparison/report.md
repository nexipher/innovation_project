# Base vs LoRA — 原盲审 10 对

Base 复用 §14.14 `fast_run` 的 24 张结果；LoRA 用同一批输入、同一 fast prompt（FIRST LOOK 关闭）、同一控制器/专家/阈值/TruFor cache 新跑；唯一变化是是否加载 LoRA adapter。

## 编辑图（10）

| 指标 | Base | LoRA |
|---|---:|---:|
| 首轮 bbox 命中真值区域 | 0/10 | **0/10** |
| 首轮直接调局部专家 | 0/10 | **0/10** |
| 一次调用判对 Fake | 4/10 | **4/10** |
| Fake / Real / Uncertain | 4 / 6 / 0 | **5 / 4 / 1** |
| 调用总数 | 10 | **11** |
| 编辑图耗时 | 181.7 s | **351.9 s** |

## 同源未编辑图（10）

| 指标 | Base | LoRA |
|---|---:|---:|
| 首轮直接调局部专家 | 0/10 | **0/10** |
| Fake 误报 | 0/10 | **0/10** |
| Uncertain | 0 | **0** |
| Real 正确 | 10/10 | **10/10** |
| 调用总数 | 10 | **10** |
| 原图耗时 | 139.9 s | **248.4 s** |

## 已知参照（单列）

- 43680_1：Base Fake → LoRA Fake；LoRA 首轮区域 False，直接局部 True。
- 42724_0：Base Uncertain → LoRA Uncertain；LoRA 首轮区域 False，直接局部 False。

## 逐图

| sample | class | base | lora | base tool | lora tool | base bbox | lora bbox | base local | lora local | base 1call | lora 1call | calls | category |
|---|---|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---|---|
| `39579_0__edited` | edited | Real | Real | probe | probe | False | False | False | False | False | False | 1→1 | no_region_no_object |
| `41234_0__edited` | edited | Real | Real | probe | probe | False | False | False | False | False | False | 1→1 | no_region_no_object |
| `45269_0__edited` | edited | Fake | Fake | probe | probe | False | False | False | False | True | True | 1→1 | no_region_text_object |
| `51264_0__edited` | edited | Fake | Fake | probe | probe | False | False | False | False | True | True | 1→1 | no_region_text_object |
| `53969_2__edited` | edited | Real | Real | probe | probe | False | False | False | False | False | False | 1→1 | no_region_text_object |
| `54297_0__edited` | edited | Fake | Fake | probe | probe | False | False | False | False | True | True | 1→1 | no_region_text_object |
| `62070_0__edited` | edited | Real | Uncertain | probe | probe | False | False | False | False | False | False | 1→1 | no_region_text_object |
| `68471_1__edited` | edited | Real | Real | probe | probe | False | False | False | False | False | False | 1→1 | no_region_text_object |
| `69776_0__edited` | edited | Fake | Fake | probe | probe | False | False | False | False | True | True | 1→1 | no_region_text_object |
| `70091_0__edited` | edited | Real | Fake | probe | probe | False | False | False | False | False | False | 1→2 | no_region_text_object |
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
