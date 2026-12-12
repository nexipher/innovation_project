# §14.128 结论：路径、裁剪与环境的变量归因

日期：2026-12-12/13。13 张差异诊断集：11 张相对 §14.113.2 退化，2 张改善。A 复用历史 §14.113.2；B 用当前 GPU + §14.113.2 代码 + 历史路径；C 用当前 §14.127 代码 + 历史路径；D 为当前 §14.127。B/C 的实际图片从当前文件读取，只有模型可见的 `visual_artifacts` 文本被重写为历史前缀。

## 1. 四组结果

| 组 | 总体判对 | 局部 T | 局部 FP | 局部弃权 | 同时判对 | IoU | 调用 | PIM | 轮次 | 耗时 s | 相对 A 首次分歧 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A 历史 §14.113.2 | 11/13 | 3 | 1 | 1 | **11/13** | **0.5365** | 28 | 2 | 71 | 1840.0 | — |
| B 当前 GPU + 历史代码/路径 | 11/13 | 3 | 1 | 1 | **11/13** | **0.5365** | 28 | 2 | 71 | 1936.6 | **0/13** |
| C 当前代码 + 历史路径 | 11/13 | 3 | 1 | 2 | 10/13 | 0.5365 | 28 | 2 | 70 | 1916.1 | **1/13** |
| D 当前 §14.127 | 12/13 | 0 | 0 | 10 | **2/13** | **0.0** | 28 | 2 | 65 | 1646.1 | **13/13** |

- **B 对 A 完全复现**：13/13 样本的每一次模型调用 `prompt_text`、`raw_output`、局部证据图片 `sha256`/尺寸都相同；标签、调用数和轮次也相同。B 只比 A 慢约 5.2%（1936.6 vs 1840.0 s）。
- **C 对 A 12/13 完全一致**；唯一差异是 `eb_gen_110_gecko__original`，原因是当前候选裁剪改了实际输入图片，不是路径。
- **D 对 A 13/13 出现首次分歧**；其中 12 张只改路径文本，1 张同时改裁剪。路径文本单独让 10 张退化、2 张改善；局部 T 3→0、局部 FP 1→0、局部弃权 1→10、同时判对 11→2、IoU 0.5365→0。

## 2. 首次分歧定位

### 2.1 B vs A：没有分歧

13/13 样本的全部模型调用 prompt/raw 相同，局部证据图片哈希与尺寸相同，最终标签相同。当前 GPU/软件环境可以完整复现历史 §14.113.2。

### 2.2 C vs A：只有 eb110 的裁剪变化

唯一首次分歧：

- 样本：`eb_gen_110_gecko__original`
- 位置：call index 3，turn 4（首次局部判决）
- prompt 长度：60,772 → 61,510；首次字符差 48,455
- `artifact_layout` 改变：历史 `inspection_region_source=model_bbox`、`content_area=requested inspection crop`；当前 `anomaly_region`、`high-response inspection crop`
- 实际图片：历史 307×233，当前 1229×1107；三张 panel 的 sha256 全部不同
- 结果：历史 Fake/Not tampered → 当前 Fake/Uncertain
- 其余 12 张：C 与 A 的 prompt/raw/图片哈希/标签全部一致。原始面板见 `input_examples/eb_gen_110_gecko__original/`。

这说明：**当前工程修复在这 12 张上没有行为影响；eb110 的差异是候选裁剪实际改变了图片内容，不是路径文本。** 最终标签一致性门在这些样本中没有触发冲突，因此不能用本轮证明其纠正效果；但它也没有造成这 13 张的退化。

### 2.3 D vs A：12 张路径文本，1 张裁剪

D 的 13 张首次分歧均在首次局部判决（call 3；0857 为 call 4），turn 4：

- 12 张 `prompt_kind=artifact_path_only`，局部证据 `artifact_layout` 相同，三张图片哈希与尺寸相同；唯一差异是 `visual_artifacts` 的字符串。
- 1 张 eb110 为 `layout_or_regions`，同时有图片像素差异。
- 路径差异示例（44747 edited）：

```text
A/C: traces/evidence/session_20261210_170753_44747_1/model_anomaly_map_E-aecf59fad5.png
D:   model_anomaly_map_E-aecf59fad5.png
```

单条 JSON 的路径文本差异为 96 chars；D 的 raw output 在首字符附近就开始改写（44747 首个差异字符 80，其他样本 1–268）。模型不是“忽略路径只读图”，路径文本进入了局部证据解释。

## 3. 逐图结果

| sample | 类别 | 真值 | A | B | C | D | D 的差异 |
|---|---|---|---|---|---|---|---|
| autosplice__44747__edited | degraded | Fake/T | Fake/T | Fake/T | Fake/T | Fake/Not | 仅路径 |
| autosplice__67476__edited | degraded | Fake/T | Fake/T | Fake/T | Fake/T | Fake/Uncertain | 仅路径 |
| columbia__canong3_canonxt_sub_15__authentic | degraded | Real/Not | Real/Not | Real/Not | Real/Not | Real/Uncertain | 仅路径 |
| columbia__canong3_kodakdcs330_sub_04__authentic | degraded | Real/Not | Real/Not | Real/Not | Real/Not | Real/Uncertain | 仅路径 |
| eb_gen_024_cat__edited | degraded | Fake/T | Fake/T | Fake/T | Fake/T | Fake/Uncertain | 仅路径 |
| eb_gen_024_cat__original | degraded | Fake/Not | Fake/Not | Fake/Not | Fake/Not | Fake/Uncertain | 仅路径 |
| eb_gen_110_gecko__original | degraded | Fake/Not | Fake/Not | Fake/Not | Fake/Uncertain | Fake/Uncertain | 路径+裁剪 |
| genimage__Real__de2be2cc... | degraded | Real/Not | Real/Not | Real/Not | Real/Not | Real/Uncertain | 仅路径 |
| mnw__Fake__Adobe_Firefly_150... | degraded | Fake/Not | Fake/Not | Fake/Not | Fake/Not | Fake/Uncertain | 仅路径 |
| mnw__Fake__Adobe_Firefly_20a... | degraded | Fake/Not | Fake/Not | Fake/Not | Fake/Not | Fake/Uncertain | 仅路径 |
| mnw__Real__DIV2K_0857 | degraded | Real/Not | Real/Not | Real/Not | Real/Not | Uncertain/Uncertain | 仅路径 |
| mnw__Real__DIV2K_0824 | improved | Real/Not | Fake/T | Fake/T | Fake/T | Real/Not | 仅路径 |
| mnw__Real__DIV2K_0858 | improved | Real/Not | Uncertain/Uncertain | Uncertain/Uncertain | Uncertain/Uncertain | Real/Not | 仅路径 |

两个“改善”样本也由路径文本造成：D 的 basename 让 0824 从 Fake/T 变成 Real/Not，让 0858 从 Uncertain/Uncertain 变成 Real/Not。因此路径文本的影响是双向的，不是简单的“basename 更差”；它改变了模型的局部解释方式，整体上在这 13 张里造成 10 降 2 升。

## 4. 结果解释

1. **§14.113.2 在当前 GPU 上能复现。** B 13/13 精确复现 A；同一环境 C 重复 3 张（44747、67476、eb024 edited）也 3/3 精确重复。当前环境内 greedy 解码稳定。
2. **GPU/推理环境不是本轮差异的主因。** 历史 GPU/驱动/CUDA/PyTorch 未写入 §14.113.2 run_meta，无法列出历史值；但 B 用同一模型权重、相同 prompt/图片/路径在当前环境完整复现 A，因此不能把差异归因于 GPU 或环境。
3. **完整路径改 basename 影响很大。** 12/13 的首次分歧只由路径文本造成；局部 T 3→0、同时判对 11→2、IoU 0.5365→0。basename 不是“去掉无用前缀”的无害清理。
4. **候选裁剪只影响 eb110。** 当前裁剪 1229×1107，历史 307×233；历史模型把 TruFor 候选解释为水印区域并判 Not tampered，当前判 Uncertain。其他 12 张当前裁剪与历史图片哈希/布局相同，所以不能把其余退化归因于裁剪。
5. **工程修复中可直接保留的：** 最终标签一致性校验（本轮未触发冲突）、记录 schema/生成统计、候选归属/分档等在 C 的 12 张上未改变 A 的行为；它们可以保留为防护/可观测性，但不能声称本轮改善了这些样本。
6. **需要调整的：** §14.117 的 basename 投递方式、§14.124 的候选裁剪。basename 必须替换为稳定路径；裁剪需针对 eb110 这类大区域/水印样本复核。

## 5. 正式管线建议

本轮不改变正式判断策略、专家阈值和控制器规则。后续建议按以下顺序：

1. **模型可见路径使用稳定、样本作用域的逻辑路径**，例如
   `evidence/{sample_id}/{evidence_id}/{role}.png`，保留目录层级，不使用 session 时间戳，也不使用裸 basename。实际文件读取仍走内部路径映射；trace 同时记录显示路径和实际路径。
2. 该逻辑路径是否能复现历史 full-path 行为，必须先用本 13 图 A/B/C/D 口径验证，再跑 60 图；不能假设“去掉 session 的 full path”一定等价。
3. **候选裁剪**：先查清 eb110 的 1229×1107 当前裁剪为何覆盖到水印/大区域；考虑限制上下文面积、或在候选区域过大时回退到历史裁剪语义。修正后在 13 图复测，再决定是否保留 §14.124。
4. 最终标签一致性门、记录 schema、生成统计可以保留；它们不是本轮差异来源。
5. 在路径和裁剪修正前，**§14.127 暂不合入 main**；当前 60 图结论（总体 53、both 32、局部 T 8）仍受 basename 投递影响，不能作为最终深判 Base 的稳定评价。

## 6. 限制

- §14.113.2 历史 GPU/驱动/CUDA/PyTorch/Transformers 未记录，标记未知；当前环境值已记录。
- 历史没有保存 input token ids 或图像 tensor hash；本轮用 prompt_text、raw_output、图片 sha256/尺寸、input_stats 近似定位，未做逐 token/逐 tensor 对齐。
- 13 张是按“两项同时判对发生变化”选出的诊断集，不能当作整体性能评价。
- B 只验证这 13 张可复现，不外推到全部 60 张；但 B 的 13/13 和 C 的 12/13 已足以排除“GPU 是这 13 张变化的主因”。
- A 的历史 artifact 文件仍在 `traces/evidence/`，本轮已按 sha256 对比；历史 trace 的图片路径未被重写。
