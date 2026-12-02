# 深判局部证据 SFT 小试 — 7 条 × 2 epoch

- 数据：7 条，A1/B1/C1/B2/D1/D2/E1；A2 仅参考、C2 仅对照。
- 训练：attention + MLP LoRA，rank 16，alpha 32，SGD lr 0.001，2 epoch = 14 steps。
- 标签：只监督 assistant turns；每条 tool turn 只保留一个 call tag，首调理由写工具名。
- 序列：最长 12604 tokens；7 图 5–7 张/样本。
- loss：first 1.702323，last 1.743215；mean step 12.818 s；peak allocated 27.416 GB。
- adapter：`sft_data/sft_deep_local_20261202/train_7x2/adapter`。
- 日志：`sft_data/sft_deep_local_20261202/train_7x2/train_7x2.log`。

## 样本

| sample | calls | input tokens | supervised tokens |
|---|---|---:|---:|
| `autosplice__45713__authentic__q95` | probe → trufor → pim | 12219 | 846 |
| `autosplice__41158__authentic__q95` | probe → trufor | 10295 | 644 |
| `autosplice__40323__authentic__q95` | probe → trufor → pim | 12449 | 878 |
| `autosplice__40745__1__q95` | probe → trufor → pim | 12502 | 1018 |
| `autosplice__56646__0__q95` | trufor → pim → probe | 12604 | 968 |
| `autosplice__45883__1__q95` | trufor → pim → probe | 12367 | 843 |
| `autosplice__48152__0__q95` | probe → trufor | 10335 | 718 |

## 边界

7 条小样本、2 epoch，只验证格式/行为，不作为收敛或泛化结论。
