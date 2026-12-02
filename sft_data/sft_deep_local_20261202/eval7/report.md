# 深判局部证据 SFT 小试 — Base vs LoRA（7 图）

训练：7 条正式清单 × 2 epoch，attention+MLP LoRA（rank 16 / alpha 32，SGD lr 0.001）。
评测：7 张未参与训练的 validation 图；deep，probe+trufor+pim，FIRST LOOK/LAST CHECK 关闭。
两组对照：自主调用（模型自己选工具）与固定证据（两臂同一真实 probe→trufor→pim 序列）。

## 自主调用

| 指标 | Base | LoRA |
|---|---:|---:|
| 总体判对 | 3/7 | 2/7 |
| 局部分项判对 | 1/7 | 1/7 |
| 真实编辑局部 Tampered | 0/5 | 0/5 |
| 真图局部误报 | 0/2 | 0/2 |
| 弃权（总体或局部） | 6/7 | 4/7 |
| PIM 调用 | 0/7 | 0/7 |

两臂都只调用 PROBE（7/7），没有调用 TruFor/PIM；因此局部标签是在未测量局部时给出的。LoRA 把 67065、57276 判成更明确的 Not tampered/Real，总体从 3/7 降到 2/7。

## 固定证据

| 指标 | Base | LoRA |
|---|---:|---:|
| 总体判对 | 5/7 | 5/7 |
| 局部分项判对 | 4/7 | 4/7 |
| 真实编辑局部 Tampered | 2/5 | 2/5 |
| 真图局部误报 | 0/2 | 0/2 |
| 弃权（总体或局部） | 1/7 | 1/7 |
| PIM 调用 | 7/7 | 7/7 |

两臂逐图局部结论相同：42958/67065 Tampered；40489 Not tampered；43686 Uncertain；57276 Not tampered；d1b49378 Not tampered；65749 Not tampered。LoRA 没有改善局部检出、真图误报或弃权。

## 逐图（自主调用）

| sample | truth local | Base | LoRA | Base order | LoRA order |
|---|---|---|---|---|---|
| `val__autosplice__42958__1__q95` | Tampered | Uncertain | Uncertain | probe | probe |
| `val__autosplice__67065__0__q95` | Tampered | Uncertain | Not tampered | probe | probe |
| `val__autosplice__40489__2__q95` | Tampered | Uncertain | Uncertain | probe | probe |
| `val__autosplice__43686__1__q95` | Tampered | Uncertain | Uncertain | probe | probe |
| `val__autosplice__57276__0__q95` | Tampered | Uncertain | Not tampered | probe | probe |
| `val__genimage__Real__d1b49378-c9ac-40d2-b520-d16ce16d3805__q95` | Not tampered | Not tampered | Not tampered | probe | probe |
| `val__autosplice__65749__authentic__q95` | Not tampered | Uncertain | Uncertain | probe | probe |

详细逐图：`comparison/report.md`（自主）、`fixed_comparison/report.md`（固定证据）。

## 结论

- 7×2 LoRA 没学会在具体局部疑点/低可靠热图时调用 TruFor/PIM；自主调用退化，不能证明它更会区分“证据足够/该补测/补测后仍不确定”。
- 固定同一真实证据后，LoRA 与 Base 的局部判断相同；没有局部检出或真图误报改善。
- 不建议扩大训练或默认启用；需要更多局部优先样本、更多 epoch 或改训练目标后重新验收。

## 边界

7 张验证图、7 条训练轨迹、2 epoch；样本量小。未使用训练图或 EditBench 留出集；未改阈值/专家/控制器规则。
