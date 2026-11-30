# 30 张独立验证：base 自主 vs LoRA 自主

- 同一 30 图、同一系统 prompt、同一 PROBE/TruFor、同一贪心 non-thinking 自主流程；仅 Qwen 是否加载本轮 LoRA adapter 不同。
- 总体判对按 `final_verdict == ground_truth`；Uncertain 计入 30 分母并单列。

## 主表

| 指标 | base | LoRA | Δ |
|---|---:|---:|---:|
| 总体判对/30 | 25 | 24 | -1 |
| 总体准确率 | 0.8333 | 0.8000 | -0.0333 |
| 弃权/30 | 1 | 2 | +1 |
| 覆盖率 | 0.9667 | 0.9333 | — |
| 已结案准确率 | 0.8621 | 0.8571 | — |
| 真图总体误报/10 | 2 | 2 | +0 |
| 生成图总体检出/10 | 9 | 9 | +0 |
| 篡改图总体检出/10 | 9 | 8 | -1 |
| 篡改图局部 Tampered/10 | 2 | 4 | +2 |
| 真图局部误报/10 | 0 | 0 | +0 |
| 两分项同时判对/30 | 13 | 15 | +2 |
| 专家调用总数 | 58 | 59 | +1 |
| 平均每会话调用 | 1.933 | 1.967 | — |
| 调用分布 | `{2: 28, 1: 2}` | `{2: 29, 1: 1}` | — |
| 总耗时 | 1651.5 s | 2938.3 s | — |
| 峰值显存 | 21.768 GB | 23.011 GB | — |

## 按真值类别

| 类别 | n | base 判对 | LoRA 判对 | base 弃权 | LoRA 弃权 | base 局部 Tampered | LoRA 局部 Tampered |
|---|---:|---:|---:|---:|---:|---:|---:|
| real | 10 | 7 | 7 | 1 | 1 | 0 | 0 |
| generated | 10 | 9 | 9 | 0 | 0 | 2 | 3 |
| tampered | 10 | 9 | 8 | 0 | 1 | 2 | 4 |

## 补调与结案

- 调用变化：base→LoRA 增加调用 **1** 条，减少调用 **0** 条。
- 结案原因：base `{'model_concluded': 30}`；LoRA `{'model_concluded': 29, 'budget_exhausted': 1}`。
- 新判对 **1** 条，新判错 **2** 条。
- 调用数相同但总体结论改变 **3** 条；调用数相同但局部结论改变 **7** 条。

### 增加调用

| sample | class | calls | base 调用 | LoRA 调用 | base | LoRA | 证据 |
|---|---|---|---|---|---|---|---|
| `val__genimage__Midjourney__487_midjourney_197__q95` | generated | 1→2 | ['trufor'] | ['trufor', 'probe'] | Fake | Fake | TruFor 0.9101 |

### 减少调用

| sample | class | calls | base 调用 | LoRA 调用 | base | LoRA | 证据 |
|---|---|---|---|---|---|---|---|

## 证据判读变化（局部）

| sample | class | 证据 | base local | LoRA local | base overall | LoRA overall |
|---|---|---|---|---|---|---|
| `val__autosplice__41993__0__q95` | tampered | PROBE 0.8166; TruFor 0.8163 | Uncertain | Tampered | Fake | Fake |
| `val__autosplice__42958__1__q95` | tampered | PROBE 0.0262; TruFor 0.9991 | Uncertain | Tampered | Fake | Fake |
| `val__autosplice__47630__authentic__q95` | real | PROBE 0.0217; TruFor 0.1514 | Uncertain | Not tampered | Real | Real |
| `val__autosplice__56086__0__q95` | tampered | PROBE 0.7449; TruFor 0.2564 | Not tampered | Uncertain | Fake | Fake |
| `val__genimage__Glide__GLIDE_1000_200_08_806_glide_00039__q95` | generated | PROBE 0.8377; TruFor 0.6297 | Uncertain | Tampered | Fake | Fake |
| `val__genimage__Real__a383729c-0308-49c0-a7e0-8655dc90092a__q95` | real | PROBE 0.0057; TruFor 0.2699 | Not tampered | Uncertain | Real | Uncertain |
| `val__genimage__Real__d1b49378-c9ac-40d2-b520-d16ce16d3805__q95` | real | PROBE 0.0026; TruFor 0.5338 | Uncertain | Not tampered | Uncertain | Real |

## 新判对 / 新判错

| 类型 | sample | class | base | LoRA | 证据 |
|---|---|---|---|---|---|
| 新判对 | `val__genimage__Real__d1b49378-c9ac-40d2-b520-d16ce16d3805__q95` | real | Uncertain | Real | PROBE 0.0026; TruFor 0.5338 |
| 新判错 | `val__autosplice__43686__1__q95` | tampered | Fake | Uncertain | PROBE 0.7215; TruFor 0.5618 |
| 新判错 | `val__genimage__Real__a383729c-0308-49c0-a7e0-8655dc90092a__q95` | real | Real | Uncertain | PROBE 0.0057; TruFor 0.2699 |

## 口径

- 真图 = 5 AutoSplice 真图 + 5 Real，共 10；生成图 = 10；篡改图 = 10。
- 生成图的局部真值为 Not tampered（独立验证清单），所以整图/局部两项都可核对；当前规则不使用 Not applicable。
- 补调看调用次数和调用变化；结案看弃权、halt 原因和已结案准确率；证据判读看相同调用下局部/总体结论是否改变。

逐图：`per_sample.csv`；完整指标：`comparison.json`。
