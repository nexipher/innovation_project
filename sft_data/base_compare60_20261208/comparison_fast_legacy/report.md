# Fast 模式：§14.84 → 恢复前 → 恢复后

| 指标 | §14.84 | 恢复前 | 恢复后 |
|---|---:|---:|---:|
| 总体判对 /60 | 51 | 40 | 52 |
| 弃权 | 3 | 18 | 2 |
| 真图误报 /24 | 4 | 1 | 4 |
| 整图生成底图判 Fake /24 | 23 | 20 | 23 |
| 纯整图生成 /18 | 18 | 15 | 17 |
| 生成底图+编辑 /6 | 5 | 5 | 6 |
| 真实底图编辑 /12 | 10 | 11 | 10 |
| 专家调用 | 93 | 93 | 93 |
| 场均调用 | 1.550 | 1.550 | 1.550 |
| 一次调用判对 | 32 | 30 | 32 |
| 端到端耗时 s | 1693.400 | 1423.700 | 1242.300 |

## 五数据集总体判对/弃权

| 数据集 | §14.84 对/弃 | 恢复前 对/弃 | 恢复后 对/弃 | 真图误报 旧/前/后 |
|---|---|---|---|---|
| GenImage | 11/12, 1 | 7/12, 5 | 11/12, 0 | 0/6/0/1 |
| MNW | 11/12, 0 | 9/12, 3 | 10/12, 1 | 1/6/0/1 |
| AutoSplice | 7/12, 1 | 7/12, 4 | 9/12, 0 | 3/6/1/2 |
| Columbia | 11/12, 0 | 8/12, 3 | 11/12, 0 | 0/6/0/0 |
| EditBench | 11/12, 1 | 9/12, 3 | 11/12, 1 | 0/0/0/0 |

## 11 张 Real→Uncertain 的恢复

- 恢复后回到 Real：10/11
- 仍 Uncertain：0/11
- 改判 Fake：1/11

| sample | §14.84 | 恢复前 | 恢复后 | 恢复后调用 |
|---|---|---|---|---|
| `genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95` | Real | Uncertain | Real | 3 / ['probe', 'trufor', 'pim'] |
| `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95` | Real | Uncertain | Fake | 2 / ['probe', 'trufor'] |
| `columbia__canong3_kodakdcs330_sub_18__authentic` | Real | Uncertain | Real | 3 / ['probe', 'trufor', 'pim'] |
| `genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95` | Real | Uncertain | Real | 2 / ['probe', 'trufor'] |
| `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95` | Real | Uncertain | Real | 2 / ['probe', 'trufor'] |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | Real | Uncertain | Real | 2 / ['probe', 'trufor'] |
| `mnw__Real__DIV2K_valid_HR__0808__q95` | Real | Uncertain | Real | 2 / ['probe', 'trufor'] |
| `autosplice__63067__authentic` | Real | Uncertain | Real | 2 / ['probe', 'trufor'] |
| `autosplice__55762__authentic` | Real | Uncertain | Real | 3 / ['probe', 'trufor', 'pim'] |
| `columbia__canonxt_kodakdcs330_sub_11__authentic` | Real | Uncertain | Real | 2 / ['probe', 'trufor'] |
| `columbia__canong3_kodakdcs330_sub_04__authentic` | Real | Uncertain | Real | 2 / ['probe', 'trufor'] |

## 三个重点样本

| sample | §14.84 | 恢复前 | 恢复后 |
|---|---|---|---|
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | Uncertain | Real | Real |
| `autosplice__41587__authentic` | Uncertain | Real | Real |
| `autosplice__41587__edited` | Real | Fake | Real |
