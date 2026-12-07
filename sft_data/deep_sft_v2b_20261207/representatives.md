# Deep SFT v2b 代表轨迹

## 高 PROBE 未编辑生成图（分区描述）：`mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95`

- 目标类型：verdict；变更：new；类别：高 PROBE 未编辑生成图
- 真值：总体 Fake，局部 Not tampered
- 目标：Fake/Not tampered
- 轨迹：`sft_data/deep_sft_v2b_20261207/traces/forensic_sft_session_20261207_190307_ByteDance_Seedream_v4_ffa02efc72b4429f8edc00423.json`

目标报告：

> PROBE 高档支持总体 Fake；TruFor 的上方/左侧小响应与 PIM 的中部候选不是同一位置，都没有形成内容变化边界，局部 Not tampered。

目标综合说明：

> PROBE 高档大幅增强整图 AI 生成嫌疑，本案没有可核对的全局反证，总体 Fake；TruFor 的候选在上方/左侧边缘，PIM 的候选在画面中部，两组位置不同，均未形成内容添加/删除/替换边界，局部 Not tampered。

## 警示牌响应 / 局部 Not tampered：`mnw__Fake__Google_Imagen4__8e423fb__q95`

- 目标类型：verdict；变更：new；类别：高 PROBE 未编辑生成图
- 真值：总体 Fake，局部 Not tampered
- 目标：Fake/Not tampered
- 轨迹：`sft_data/deep_sft_v2b_20261207/traces/forensic_sft_session_20261207_190309_Google_Imagen4_8e423fb379e2406c8884a9163.json`

目标报告：

> PROBE 高档支持总体 Fake；PIM c4 覆盖完整的警示牌，文字/边框可解释响应，未形成内容变化边界，局部 Not tampered。

目标综合说明：

> PROBE 高档大幅增强整图 AI 生成嫌疑，本案没有可核对的全局反证，总体 Fake；PIM c4 的约 0.910 响应覆盖完整可见的警示牌，牌面文字/黑边/矩形边框可解释该响应，且没有内容变化边界，局部 Not tampered。

## 极低 PROBE + 可靠局部：`autosplice__48152__0__q95`

- 目标类型：verdict；变更：rewrite；类别：极低 PROBE + 可靠局部
- 真值：总体 Fake，局部 Tampered
- 目标：Fake/Tampered
- 轨迹：`sft_data/deep_sft_v2b_20261207/traces/forensic_sft_session_20261207_190304_48152_0.json`

目标报告：

> PROBE 低档只减弱 AI 生成嫌疑；船体局部热图命中、可靠性高且与内容对齐，局部按篡改，总体 Fake。

目标综合说明：

> PROBE 低档只减弱 AI 生成嫌疑，不建立 Real；TruFor 高分为船体、同区可靠性高且与船体/水线对得上，虽然肉眼痕迹弱，证据已足够确认局部 Tampered，总体 Fake。

## 水印 vs 内容编辑（水印）：`wm_mnw_imagen_couple__original`

- 目标类型：verdict；变更：new；类别：水印非内容结构
- 真值：总体 Fake，局部 Not tampered
- 目标：Fake/Not tampered
- 轨迹：`sft_data/deep_sft_v2b_20261207/traces/forensic_sft_session_20261207_190316_wm_mnw_imagen_couple__original.json`

目标报告：

> PROBE 高档支持总体 Fake；TruFor/PIM 在右下角水印 c1 有重叠响应（交集 IoU 约 0.638），水印不是内容编辑；PIM c2 另处响应没有连贯内容变化边界，局部 Not tampered。

目标综合说明：

> PROBE 高档支持总体 Fake；TruFor 和 PIM 都在右下角“Imagen”水印 c1 有响应，交集 IoU 约 0.638，但水印是非内容结构；PIM c2 在人物/背景另处有响应，没有形成连贯内容变化边界，局部 Not tampered。

## 同区证据不足 → call_pim：`autosplice__60430__1__q95__call_pim`

- 目标类型：call_pim；变更：rewrite；类别：同区补测 / 可靠性
- 真值：总体 Fake，局部 Tampered
- 目标：—/—
- 轨迹：`sft_data/deep_sft_v2b_20261207/traces/forensic_sft_session_20261207_190306_60430_1.json`

目标报告：

> （call_pim 目标无 verdict）

## PIM 返回后的裁决目标：`autosplice__60430__1__q95`

- 目标类型：verdict；变更：rewrite；类别：同区补测 / 可靠性
- 真值：总体 Fake，局部 Tampered
- 目标：Fake/Tampered
- 轨迹：`sft_data/deep_sft_v2b_20261207/traces/forensic_sft_session_20261207_190306_60430_1.json`

目标报告：

> TruFor 的手腕/右侧热点同区可靠性偏低；PIM c1 在手腕附近及人物边界补出额外响应，局部按篡改；局部 Tampered 使总体为 Fake。

目标综合说明：

> TruFor 的局部主候选在人物右侧/手腕，同区可靠性偏低，不能单独确认；PIM c1 在该处及人物边界补出额外响应，局部按 Tampered；整图来源未测，局部 Tampered 使总体为 Fake。

## 低 PROBE + 局部干净 → Real：`autosplice__60480__authentic__q95`

- 目标类型：verdict；变更：new；类别：低 PROBE 局部干净 → Real
- 真值：总体 Real，局部 Not tampered
- 目标：Real/Not tampered
- 轨迹：`sft_data/deep_sft_v2b_20261207/traces/forensic_sft_session_20261207_190317_60480.json`

目标报告：

> PROBE 低档只减弱 AI 生成嫌疑；TruFor 低于阈值，右缘响应可由自然毛发/草地边界解释，局部 Not tampered，总体 Real。

目标综合说明：

> PROBE 低档只减弱整图 AI 生成嫌疑，不建立 Real；TruFor 低于阈值，右缘响应可由自然毛发/草地边界解释，没有内容替换硬边，局部 Not tampered；总体 Real。

## 局部高响应 + 可靠性疑点 → Uncertain：`autosplice__65547__authentic__q95`

- 目标类型：verdict；变更：new；类别：局部高响应 / 可靠性疑点 → Uncertain
- 真值：总体 Real，局部 Not tampered
- 目标：Uncertain/Uncertain
- 轨迹：`sft_data/deep_sft_v2b_20261207/traces/forensic_sft_session_20261207_190318_65547.json`

目标报告：

> PROBE 低档只减弱 AI 生成嫌疑；TruFor 的肩部/衣领高响应缺少内容替换证据且同区可靠性有差异，局部 Uncertain，总体 Uncertain。

目标综合说明：

> PROBE 低档只减弱整图 AI 生成嫌疑，不建立 Real；TruFor 的肩部/衣领高分只是候选，原图是衣物褶皱和红墙交界，同区可靠性有差异，局部 Uncertain；总体 Uncertain。

