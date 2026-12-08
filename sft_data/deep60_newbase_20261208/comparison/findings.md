# 新版 Base 60 图结果与原因分析

## 结论

- 总体判对 **53/60 → 39/60**，弃权 **3 → 19**；没有一张总体改对，1 张改错（51724 authentic），13 张由明确结论变为弃权，3 张在错误之间变化（67476 authentic、3aac、Columbia sub_15 edited）。
- 新版 Base 明显更保守：真图误报 2→1、未编辑局部误报 6→2、编辑局部 Tampered 9→10，但 IoU 0.3519→0.3385（mask-bbox）和 0.3104→0.2853（mask-pixel）略降。
- 主要机制不是"证据更少"：probe 58→58、trufor 60→60，PIM 39→46，总调用 157→164。变化在**低 PROBE 不再建立 Real**，而模型又没有把"局部工具已测且无强响应"稳定写成局部 Not tampered，最终大量落到 Uncertain。
- 另一个直接原因是报告与 tool_status 不一致：新版有 **9 条**记录在已测局部工具后仍写"局部未测量/无局部工具测量/局部编辑未验证"（旧版 1 条）。模型把补测前的 Uncertain 理由带进了最终答复。
- 水印局部误报从 EditBench 3/6 降到 1/6，但没有消失：EB 081 original 新版把右下角水印响应判成局部 Tampered；EB 024/045/016 的旧水印误报则被压掉或降为 Uncertain。

## 13 条"明确结论→弃权"

### 9 张真图

`e283dbf2`、`0879`、`62b0de4a`、`0858`、`0824`、`41587 authentic`、`55762 authentic`、`Columbia sub_11 authentic`、`Columbia sub_04 authentic`。

共同模式：PROBE 低分只写"减弱 AI 生成嫌疑、不建立 Real"，局部 TruFor/PIM 已测但模型认为"没有具体内容变化/无法解释高响应"，于是局部 Uncertain、总体 Uncertain。例：

- `e283dbf2`（调用 probe/trufor/pim）：`PROBE低分减弱AI生成嫌疑，但未测量局部编辑，无法排除局部篡改，故整体结论为Uncertain。` 实际 tool_status 三个工具均已测量。
- `0879`（三个工具均已测）：`PROBE 低分不支持整体 Real，局部工具返回高响应但无可见编辑痕迹，故判定为 Uncertain。`
- `41587 authentic`（三个工具均已测）：`PROBE 低分减弱 AI 生成嫌疑，但未排除局部编辑，且无局部工具测量，故结论为 Uncertain。`
- `62b0de4a`（三个工具均已测）：`PROBE … 位于中间区间，仅提供弱方向信号…TruFor 和 PIM … 无具体编辑痕迹…整体结论为 Uncertain。`

### 2 张编辑图

- `Columbia sub_18 edited`（旧 Fake/Tampered，三个工具均已测）：`trufor 和 pim 均返回高响应区域（c1），但未提供具体内容变化的反证，且未明确指出具体编辑手法…整体结论为 Uncertain。`
- `EB 110 gecko edited`（旧 Fake/Tampered，三个工具均已测）：`TruFor 0.509 … 可靠性 0.396 … PIM 同区域高响应，但原图内容自然，无具体编辑痕迹…整体判断为 Uncertain。`

### 2 张生成图

- `SD14 977`（PROBE 0.999928，三个工具均已测）：`PROBE 高分…可支持总体 Fake，但非自动判为 Fake…由于无局部编辑工具测量结果…整体结论为 Uncertain。` 实际 trufor/pim 已测，报告与 tool_status 矛盾。
- `EB 016 original`（旧 Fake/Tampered，三个工具均已测）：`字母与砖墙融合度不高…但未测量局部工具…结论为 Uncertain。` 实际局部工具已测。

## 1 条改错：51724 authentic

- 旧：Real/Uncertain，调用 probe/trufor/pim。
- 新：**Fake/Tampered**，只调用 probe/trufor，没有调用 PIM。
- 模型原文：`镜片反射的卡通图像与真实环境在光学物理上不匹配，TruFor 检测到该区域高异常响应，支持局部内容异常，整体判断为Fake。`
- 实际 TruFor 全局分数 0.238，区域平均响应 0.715、同区可靠性 0.475；模型用视觉上的"反射不匹配"把中等可靠性局部响应升级为 Tampered。这是新版唯一的真图误报，也是新的局部误报。

## 3 条错误之间变化

- `67476 authentic`：旧 Fake/Uncertain → 新 Uncertain/Uncertain。旧的真图 Fake 误报被压掉，但仍未判对；新版报告一边说"局部未测量"，一边又说 trufor/pim 已测但不足。
- `3aac`：旧 Fake/Tampered → 新 Uncertain/Not tampered。真图误报和局部误报都被压掉，但总体仍未判对。
- `Columbia sub_15 edited`：旧 Real/Not → 新 Uncertain/Uncertain。仍是编辑漏检，局部从 Not 变成 Uncertain。

## 局部判定与定位

- 修正：`44747 edited` 局部 Not→Tampered（IoU 0.817）；`SD15 836` Tampered→Not；`EB 045 original` Tampered→Not；`EB 024 original` Tampered→Uncertain；`EB 016 original` Tampered→Uncertain；`3aac` Tampered→Not。
- 新误报：`51724 authentic`（真实照片，局部 Tampered）和 `EB 081 original`（生成底图右下角水印，局部 Tampered）。EB 081 的原文：`局部编辑检测工具在右下角水印区域返回高响应，支持局部编辑，因此总体为Fake。`
- 新漏检/降级：`Columbia sub_18 edited`、`Columbia sub_15 edited`、`EB 110 gecko edited`、`EB 024 cat edited` 等局部由 Tampered 或 Not 变为 Uncertain；AutoSplice 的 `41587 edited` 仍是 Real/Not（旧版也是 Real/Not，本轮未改对）。
- 净结果：局部 Tampered 9→10，局部误报 6→2，IoU 0.3519→0.3385；检出的增加主要来自 AutoSplice（0→2/6），Columbia 5→4/6。

## 工具调用与计时

| 专家 | 旧 Base | 新版 Base |
|---|---:|---:|
| probe | 58 | 58 |
| trufor | 60 | 60 |
| pim | 39 | 46 |
| 合计 | 157 | 164 |

- PIM 反而多调了 7 次，但 PIM 只返回热图、无图像级分数和无可靠性，模型经常写"局部证据不足/无法确认"，没有转成 Not tampered 或 Tampered。
- 端到端 6262.3 s → 5219.7 s（平均 104.37→86.99 s/图）。注意：旧 Base 跑在 RTX 4080 SUPER 31.48 GiB，新版跑在 RTX 4090 49,140 MiB，耗时差异含硬件因素。

## 原因归纳

1. **低 PROBE 的语义修订生效了，但没有配套的正向 Real 路径。** 旧版把低 PROBE 写成支持 Real，模型可以凭低分结案；新版明确"低分不建立 Real"，模型需要靠局部 Not tampered 或视觉证据建立 Real。实际中它经常把局部写成 Uncertain（没有具体内容变化），于是总体只能 Uncertain。
2. **报告没有跟上工具状态。** 9 条新版记录在 probe/trufor/pim 已测量后仍写"局部未测量"；LAST CHECK 的补测要求被满足后，模型仍在最终报告里复用补测前的理由。这直接造成一批本可判 Real 或 Not tampered 的样本落到 Uncertain。
3. **局部 Tampered 的"具体内容变化"要求变得更严格，但模型没有稳定的 Not tampered 收尾规则。** 对 41587/44747 这类 TruFor 主候选与真值区不一致的样本，模型有时补 PIM（44747 改对），有时仍不补或补了也不采纳（41587 仍 Real/Not）。
4. **水印语义没有稳定学会。** EB 024/045/016 的旧误报被压掉，但 EB 081 又把水印高响应判成 Tampered；模型没有把"非内容结构"规则稳定应用到所有水印位置。
5. **51724 是反向过冲。** 去掉低 PROBE 的 Real 支撑后，模型在中等 TruFor 区域（0.715、可靠性 0.475）上更愿意用视觉叙事升级为 Tampered，且这次没有补 PIM，形成新的真图误报。

## 边界

- 旧 Base `41cb7b67` 跑在 RTX 4080 SUPER 31.48 GiB，提示词哈希 `95344298668892b8`；新版跑在 RTX 4090 49,140 MiB，提示词哈希 `375f8f852ee4d4c0`。两组共享同一专家缓存、贪心/非 thinking 和同一套 LAST CHECK/candidate_exclusion 开关，但**硬件和提示词都不同**，不是纯硬件或纯提示词的受控实验。
- §14.107 的 12 图 Base 跑在 vGPU-48GB，和本轮 60 图不是同一设备；12 图只作参考，不能与本轮逐图强行对齐。
- 本轮只做新旧 Base 对照；固定三专家、单专家对照、合并 main 和新一轮 SFT 均未开始。
