# D 固定双专家 vs C 固定三专家

D 复用 C 的 Base、deep 提示、FIRST LOOK=false、LAST CHECK、aligned_pim 和 cache；固定 `probe→trufor`，不调用 PIM。
C 为已有固定 `probe→trufor→pim` 结果。掩码仅离线评分。

| 组 | 整图正确 | 局部正确 | 总体正确 | 局部弃权 | 编辑局部 | 未编辑误报 | 未定位 | IoU(全部/已定位) | 调用 | 耗时(s) |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| D | 14 | 20 | 22 | 4 | 9/12 | 0/12 | 5/12 | 0.369/0.633 | 2 | 22.296 |
| C | 14 | 20 | 21 | 4 | 8/12 | 0/12 | 4/12 | 0.432/0.648 | 3 | 26.979 |

- 加入 PIM 后局部改对：1；局部改错：1；总体改对：0；总体改错：1；整图改对/改错：2/2；标签不变但位置变化：8。
- C 报告引用 PIM：23/24；引用具体响应位置：22/24。

## 局部改对 / 改错 / 位置变化

| 图 | D 局部/总体 | C 局部/总体 | 变化 | D IoU | C IoU | PIM 引用 |
|---|---|---|---|---:|---:|---|
| `autosplice__39406__0__q95` | Tampered/Fake | Tampered/Fake | 位置变化 | 0.283 | 0.551 | Y |
| `autosplice__39549__0__q95` | Tampered/Fake | Tampered/Fake | 位置变化 | 0.828 | 0.916 | Y |
| `columbia__canong3_canonxt_sub_02__spliced` | Tampered/Fake | Tampered/Fake | 位置变化 | 0.928 | 0.996 | Y |
| `columbia__canong3_kodakdcs330_sub_01__spliced` | Tampered/Fake | Tampered/Fake | 位置变化 | 0.842 | 0.972 | Y |
| `columbia__nikond70_canonxt_sub_04__spliced` | Tampered/Fake | Tampered/Fake | 位置变化 | 0.000 | 0.000 | Y |
| `editbench__eb_gen_000_cat__edited` | Tampered/Fake | Tampered/Fake | 位置变化 | 0.490 | 0.426 | Y |
| `editbench__eb_gen_001_dog__edited` | Tampered/Fake | Tampered/Fake | 位置变化 | 0.000 | 0.378 | Y |
| `editbench__eb_gen_003_monkey__original` | Uncertain/Fake | Not tampered/Real | 改对、总体改错 | — | — | Y |
| `editbench__eb_gen_003_monkey__edited` | Tampered/Fake | Uncertain/Fake | 改错、位置变化 | 0.138 | 0.000 | Y |
