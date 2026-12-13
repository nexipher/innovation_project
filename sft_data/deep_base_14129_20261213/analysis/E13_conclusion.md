# §14.129 13 图匿名路径对照结论

13 图仅用于路径诊断；A/B/C/D 来自 §14.128，E 使用当前代码和匿名逻辑路径 `evidence/{evidence_id}/{role}.png`。E 的 28 条可见路径全部通过匿名审计（`path_audit_E13.json`：28/28，0 泄漏命中）。

| 组 | 总体判对 | 局部 T | 局部 FP | 局部弃权 | 同时判对 | IoU | 调用 | 耗时 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A 历史 §14.113.2 | 11/13 | 3 | 1 | 1 | 11/13 | 0.5365 | 28 | 1840.0 |
| B 当前 GPU + 历史代码/路径 | 11/13 | 3 | 1 | 1 | 11/13 | 0.5365 | 28 | 1936.6 |
| C 当前代码 + 历史路径 | 11/13 | 3 | 1 | 2 | 10/13 | 0.5365 | 28 | 1916.1 |
| D §14.127 basename | 12/13 | 0 | 0 | 10 | 2/13 | 0.0 | 28 | 1646.1 |
| E §14.129 匿名路径 | 11/13 | 2 | 1 | 3 | 7/13 | 0.2706 | 28 | 1902.5 |

## 关键样本

- `autosplice__44747__edited`：E 仍为 Fake/Not tampered，局部 T 未恢复；E 与 A/D 的首次分歧都在 call 3，唯一差异是 `visual_artifacts` 路径文本（`artifact_path_only`）。匿名路径没有重现历史 full path 的 Tampered 结论。
- `autosplice__67476__edited`：E 恢复为 Fake/Tampered（D 为 Uncertain）；首次分歧同样是 call 3 的路径文本，说明逻辑路径可以改变采纳，但不保证与历史 full path 同向。
- `eb_gen_024_cat__edited`：E 保持 Fake/Tampered（D Uncertain），局部 T 保留。
- `columbia__canong3_kodakdcs330_sub_04__authentic`：E 变成 **Fake/Tampered**（真值 Real/Not），是新增真图局部 FP；A/C 为 Real/Not，D 为 Real/Uncertain。匿名路径不是“更保守”，它在真实照片上也可能更激进。
- `eb_gen_110_gecko__original`：E 为 Fake/Not tampered，C/D 为 Fake/Uncertain。E 与 D 使用同一当前裁剪，唯一变化是路径文本；逻辑路径把该样本的局部判断拉回 Not，说明路径效应可以覆盖裁剪效应。
- `mnw__Real__DIV2K_0824`：E 为 Real/Uncertain（总体对，局部弃权）；D 为 Real/Not，A/C 为 Fake/Tampered。E 保住了 D 的总体改善，但局部没有保住 Not。
- `mnw__Real__DIV2K_0858`：E 为 Real/Not，与 D 相同；A/C 为 Uncertain/Uncertain。匿名路径保留了该改善。
- `mnw__Real__DIV2K_0857`：E 为 Uncertain/Not tampered（总体错，局部对）；A/C 为 Real/Not，D 为 Uncertain/Uncertain。
- Firefly 150/20aff：E 局部 Uncertain，A/C 为 Not，D 为 Uncertain；匿名路径没有恢复历史 Not。
- Columbia sub15 authentic / de2be2cc / eb024 original：E 均为 Real/Not 或 Fake/Not，与 A/C/D 的总体局部主结论一致。

## 首次分歧

E 相对 A 和相对 D，13 张的首次分歧都在首次局部判决（call 3，0857 为 call 4），差异类型均为 `artifact_path_only`：prompt 只改变 `visual_artifacts` 的路径字符串，`artifact_layout` 和实际图片哈希/尺寸不变。E 不是通过裁剪变化得到这些标签，而是模型对匿名逻辑路径的读取方式发生了变化。

## 判断

- 匿名路径投递正确、无类别/样本/数据集/session 泄漏；实际图片加载与 trace 映射保留。
- 13 图上 E 的局部 T 2/13、同时判对 7/13，介于 A/C（T3、both10-11）和 D（T0、both2）之间；但新增 Columbia sub04 真图 FP，且 44747 局部 T 未恢复。13 图不作为整体性能结论，继续跑完整 60 图。
