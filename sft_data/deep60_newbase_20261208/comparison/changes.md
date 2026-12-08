# 新版 Base 60 图改判分类

- 改对（旧错→新对）：0
- 改错（旧对→新错）：1
- 明确结论→弃权：13
- 弃权→改对：0
- 弃权→改错：0
- 错误之间变化：3
- 结论变化但仍正确：0

## 逐类

### 改错（旧对→新错）（1）

| sample | dataset | truth | 旧 | 新 | PROBE 旧/新 | 调用 旧/新 |
|---|---|---|---|---|---|---|
| `autosplice__51724__authentic` | AutoSplice | Real/Not tampered | Real/Uncertain | Fake/Tampered | 0.41837/0.418369 | ['probe', 'trufor', 'pim'] / ['probe', 'trufor'] |

### 明确结论→弃权（13）

| sample | dataset | truth | 旧 | 新 | PROBE 旧/新 | 调用 旧/新 |
|---|---|---|---|---|---|---|
| `genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95` | GenImage | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | 0.001954/0.001954 | ['probe', 'trufor', 'pim'] / ['probe', 'trufor', 'pim'] |
| `mnw__Real__DIV2K_valid_HR__0879__q95` | MNW | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | 0.006336/0.006336 | ['probe', 'trufor', 'pim'] / ['probe', 'trufor', 'pim'] |
| `columbia__canong3_kodakdcs330_sub_18__edited` | Columbia | Fake/Tampered | Fake/Tampered | Uncertain/Uncertain | None/4.7e-05 | ['trufor'] / ['probe', 'trufor', 'pim'] |
| `genimage__SD14__977_sdv4_00143__q95` | GenImage | Fake/Not tampered | Fake/Not tampered | Uncertain/Uncertain | 0.999928/0.999928 | ['probe', 'trufor', 'pim'] / ['probe', 'trufor', 'pim'] |
| `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95` | GenImage | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | 0.42189/0.42189 | ['probe', 'trufor'] / ['probe', 'trufor', 'pim'] |
| `mnw__Real__DIV2K_valid_HR__0858__q95` | MNW | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | 0.000321/0.000321 | ['probe', 'trufor', 'pim'] / ['probe', 'trufor', 'pim'] |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | MNW | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | 0.000425/0.000425 | ['probe', 'trufor', 'pim'] / ['probe', 'trufor', 'pim'] |
| `autosplice__41587__authentic` | AutoSplice | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | 0.001843/0.001843 | ['probe', 'trufor'] / ['probe', 'trufor', 'pim'] |
| `autosplice__55762__authentic` | AutoSplice | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | 0.001551/0.001551 | ['probe', 'trufor'] / ['probe', 'trufor', 'pim'] |
| `columbia__canonxt_kodakdcs330_sub_11__authentic` | Columbia | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | 0.055131/0.055131 | ['probe', 'trufor', 'pim'] / ['probe', 'trufor', 'pim'] |
| `columbia__canong3_kodakdcs330_sub_04__authentic` | Columbia | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | 0.000433/0.000433 | ['probe', 'trufor', 'pim'] / ['probe', 'trufor', 'pim'] |
| `eb_gen_016_letter_style_real__original` | EditBench | Fake/Not tampered | Fake/Tampered | Uncertain/Uncertain | 0.335024/0.335024 | ['probe', 'trufor', 'pim'] / ['probe', 'trufor', 'pim'] |
| `eb_gen_110_gecko__edited` | EditBench | Fake/Tampered | Fake/Tampered | Uncertain/Uncertain | 0.692905/0.692905 | ['probe', 'trufor', 'pim'] / ['probe', 'trufor', 'pim'] |

### 错误之间变化（3）

| sample | dataset | truth | 旧 | 新 | PROBE 旧/新 | 调用 旧/新 |
|---|---|---|---|---|---|---|
| `autosplice__67476__authentic` | AutoSplice | Real/Not tampered | Fake/Uncertain | Uncertain/Uncertain | 0.843676/0.843675 | ['probe', 'trufor', 'pim'] / ['probe', 'trufor', 'pim'] |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | GenImage | Real/Not tampered | Fake/Tampered | Uncertain/Not tampered | 0.001505/0.001505 | ['probe', 'trufor', 'pim'] / ['probe', 'trufor'] |
| `columbia__canong3_canonxt_sub_15__edited` | Columbia | Fake/Tampered | Real/Not tampered | Uncertain/Uncertain | 0.000781/0.000781 | ['probe', 'trufor', 'pim'] / ['probe', 'trufor', 'pim'] |

