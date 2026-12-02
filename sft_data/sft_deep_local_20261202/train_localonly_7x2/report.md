# 深判局部证据 SFT 小试 — 只监督局部证据轮（7 条 × 2 epoch）

- 数据：7 条，A1/B1/C1/B2/D1/D2/E1；A2 仅参考、C2 仅对照。
- 训练：attention + MLP LoRA，rank 16，alpha 32，SGD lr 0.001，2 epoch = 14 steps。
- 目标：保留完整会话、首轮描述、首调与全部工具证据；**只对局部专家（TruFor/PIM）返回后的助手轮计 loss**——是否需要补测、补测后怎么判、证据足够时如何结案。
- PIM 之后若再调 PROBE，该轮视为整图上下文，不计 loss；最终结案轮始终计入。
- 监督轮次与逐条 loss 轮审计：`loss_turns.json`；监督 token 合计 3883。
- 序列：最长 12604 tokens；未截断。
- loss：first 1.483470，last 1.482870；mean step 12.815 s；peak allocated 27.416 GB。
- adapter：`sft_data/sft_deep_local_20261202/train_localonly_7x2/adapter`。
- 日志：`sft_data/sft_deep_local_20261202/train_localonly_7x2/train_localonly_7x2.log`。

## 样本与参与 loss 的轮次

| sample | calls | input tokens | supervised assistant turns | 参与 loss 的轮次 | supervised tokens |
|---|---|---:|---|---|---:|
| `autosplice__45713__authentic__q95` | probe → trufor → pim | 12219 | 2,3 | #2 补测→pim；#3 结案 | 559 |
| `autosplice__41158__authentic__q95` | probe → trufor | 10295 | 2 | #2 结案 | 363 |
| `autosplice__40323__authentic__q95` | probe → trufor → pim | 12449 | 2,3 | #2 补测→pim；#3 结案 | 580 |
| `autosplice__40745__1__q95` | probe → trufor → pim | 12502 | 2,3 | #2 补测→pim；#3 结案 | 696 |
| `autosplice__56646__0__q95` | trufor → pim → probe | 12604 | 1,3 | #1 补测→pim；#3 结案 | 665 |
| `autosplice__45883__1__q95` | trufor → pim → probe | 12367 | 1,3 | #1 补测→pim；#3 结案 | 561 |
| `autosplice__48152__0__q95` | probe → trufor | 10335 | 2 | #2 结案 | 459 |

## 边界

7 条小样本、2 epoch；只用于验证“只监督局部证据轮”这一训练目标能否改变判读，
不作为收敛或泛化结论。
