# §14.142 典型与逐图对照案例

生成时间：2026-12-16T13:16:42
说明：真值与掩码仅用于离线分析；历史对照来自 §14.112 汇总。

## 1. 单专家与 Agent 关键案例

### F 自主快判 ↔ 历史 fast

- 总体新挽回正确：0；新丢失正确：0；新增真图FP：0；移除真图FP：0；局部新挽回：0；局部丢失：0；新增局部FP：0；移除局部FP：0。


### G 自主深判 ↔ 历史 auto_deep

- 总体新挽回正确：0；新丢失正确：0；新增真图FP：0；移除真图FP：0；局部新挽回：0；局部丢失：0；新增局部FP：0；移除局部FP：0。


### E 固定三专家深判 ↔ 历史 fixed_deep

- 总体新挽回正确：0；新丢失正确：0；新增真图FP：0；移除真图FP：0；局部新挽回：0；局部丢失：0；新增局部FP：0；移除局部FP：0。


## 2. 证据采纳与专家互补案例


### 最终 Tampered 且定位正确/失败案例（样本）

- D_fixed_dual 编辑图 final Tampered 0 张：
- E_fixed_triple 编辑图 final Tampered 0 张：
- G_auto_deep 编辑图 final Tampered 0 张：

## 3. 单专家分数案例

- PROBE 真图 FP（1）：autosplice__73034__authentic
- PROBE Fake 漏检（9）：mnw__Midjourney_v7__Midjourney_v7_15f391481c3f47c0bde5b27d6__q95，autosplice__58891__edited，columbia__canonxt_kodakdcs330_sub_05__edited，columbia__nikond70_kodakdcs330_sub_01__edited，columbia__canong3_kodakdcs330_sub_02__edited，columbia__canonxt_kodakdcs330_sub_20__edited，columbia__canong3_canonxt_sub_25__edited，eb_gen_083_wombat__original，eb_gen_083_wombat__edited
- TruFor/PIM 均未定位命中的编辑图（0）：
