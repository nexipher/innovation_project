# v2c 第一轮 LoRA：12 图三臂分析

- 旧 Base：`41cb7b67`，60 图批次中的这 12 条记录（PROBE 提示词哈希 `95344298668892b8`）。
- 当前 Base / 当前 LoRA：HEAD `2f335740`，提示词哈希 `375f8f852ee4d4c0`；同一 Qwen 快照、同一专家缓存、同一推理参数和开关，唯一变量是 `--adapter`。
- 训练：v2c 20 切片 × 2 epoch = 40 步；adapter `sft_data/deep_sft_v2c_lora_20261207/adapter/`。

## 总览

| 指标 | 旧 Base | 当前 Base | 当前 LoRA |
|---|---:|---:|---:|
| 总体判对（弃权计分母） | 10 | 9 | 9 |
| 弃权 | 0 | 3 | 1 |
| 真图误报 | 1 | 0 | 1 |
| 编辑局部 Tampered / 3 | 0 | 2 | 0 |
| 未编辑局部误报 / 9 | 3 | 0 | 0 |
| 定位 IoU mask-bbox | 0.000 | 0.473 | 0.000 |
| 定位 IoU mask-pixel | 0.000 | 0.380 | 0.000 |
| 专家调用总数 | 30 | 34 | 18 |
| 场均调用 | 2.500 | 2.830 | 1.500 |
| PIM 调用图数 | 6 | 10 | 0 |
| 总耗时 s | 1123.400 | 1054.000 | 590.200 |
| 平均耗时 s | 93.610 | 87.830 | 49.190 |
| 整图字段==verdict | 12 | 12 | 12 |

## 逐图总体/局部

| sample | category | truth | 旧 Base | 当前 Base | 当前 LoRA |
|---|---|---|---|---|---|
| `genimage__Wukong__425_wukong_image188__q95` | very_high_probe_generated | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered |
| `genimage__Midjourney__303_midjourney_198__q95` | very_high_probe_generated | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered |
| `genimage__SD15__836_sdv5_00039__q95` | very_high_probe_generated | Fake/Not tampered | Fake/Tampered | Fake/Not tampered | Fake/Not tampered |
| `autosplice__67476__authentic` | high_probe_authentic | Real/Not tampered | Fake/Uncertain | Uncertain/Uncertain | Fake/Uncertain |
| `autosplice__41587__edited` | subtle_local_edit | Fake/Tampered | Real/Not tampered | Fake/Tampered | Real/Not tampered |
| `autosplice__44747__edited` | subtle_local_edit | Fake/Tampered | Fake/Not tampered | Fake/Tampered | Fake/Uncertain |
| `autosplice__63067__edited` | subtle_local_edit | Fake/Tampered | Fake/Uncertain | Fake/Not tampered | Fake/Not tampered |
| `eb_gen_024_cat__original` | watermark_high_response | Fake/Not tampered | Fake/Tampered | Fake/Uncertain | Fake/Not tampered |
| `eb_gen_045_letter_style_outdoor__original` | watermark_high_response | Fake/Not tampered | Fake/Tampered | Fake/Not tampered | Fake/Uncertain |
| `genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95` | ordinary_real | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain |
| `mnw__Real__DIV2K_valid_HR__0814__q95` | ordinary_real | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered |
| `autosplice__55762__authentic` | ordinary_real | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | Real/Not tampered |

## 编辑图定位

| sample | 旧 Base 框 / IoU | 当前 Base 框 / IoU | 当前 LoRA 框 / IoU |
|---|---|---|---|
| `autosplice__41587__edited` | `None` / 0.000 | `[680, 0, 1000, 193]` / 0.601 | `None` / 0.000 |
| `autosplice__44747__edited` | `None` / 0.000 | `[641, 370, 887, 547]` / 0.817 | `None` / 0.000 |
| `autosplice__63067__edited` | `None` / 0.000 | `None` / 0.000 | `None` / 0.000 |

## 实际工具调用

| sample | 旧 Base | 当前 Base | 当前 LoRA |
|---|---|---|---|
| `genimage__Wukong__425_wukong_image188__q95` | ['probe', 'trufor']（PIM=False） | ['probe', 'trufor']（PIM=False） | ['probe', 'trufor']（PIM=False） |
| `genimage__Midjourney__303_midjourney_198__q95` | ['probe', 'trufor', 'pim']（PIM=True） | ['probe', 'trufor', 'pim']（PIM=True） | ['probe']（PIM=False） |
| `genimage__SD15__836_sdv5_00039__q95` | ['probe', 'trufor']（PIM=False） | ['probe', 'trufor']（PIM=False） | ['probe']（PIM=False） |
| `autosplice__67476__authentic` | ['probe', 'trufor', 'pim']（PIM=True） | ['probe', 'trufor', 'pim']（PIM=True） | ['probe']（PIM=False） |
| `autosplice__41587__edited` | ['probe', 'trufor']（PIM=False） | ['probe', 'trufor', 'pim']（PIM=True） | ['probe', 'trufor']（PIM=False） |
| `autosplice__44747__edited` | ['probe', 'trufor']（PIM=False） | ['probe', 'trufor', 'pim']（PIM=True） | ['probe']（PIM=False） |
| `autosplice__63067__edited` | ['probe', 'trufor', 'pim']（PIM=True） | ['probe', 'trufor', 'pim']（PIM=True） | ['probe', 'trufor']（PIM=False） |
| `eb_gen_024_cat__original` | ['probe', 'trufor', 'pim']（PIM=True） | ['probe', 'trufor', 'pim']（PIM=True） | ['probe', 'trufor']（PIM=False） |
| `eb_gen_045_letter_style_outdoor__original` | ['probe', 'trufor', 'pim']（PIM=True） | ['probe', 'trufor', 'pim']（PIM=True） | ['probe']（PIM=False） |
| `genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95` | ['probe', 'trufor', 'pim']（PIM=True） | ['probe', 'trufor', 'pim']（PIM=True） | ['trufor']（PIM=False） |
| `mnw__Real__DIV2K_valid_HR__0814__q95` | ['probe', 'trufor']（PIM=False） | ['probe', 'trufor', 'pim']（PIM=True） | ['probe', 'trufor']（PIM=False） |
| `autosplice__55762__authentic` | ['probe', 'trufor']（PIM=False） | ['probe', 'trufor', 'pim']（PIM=True） | ['probe', 'trufor']（PIM=False） |

## 主要发现

### 1. 旧 Base → 当前 Base：PROBE 投递修订的效果

- 极高 PROBE 生成图三张（Wukong / Midjourney / SD15）三臂总体均为 Fake。SD15 旧 Base 的局部 Tampered 误报在当前 Base 改为 Not tampered。Midjourney 当前 Base 因调用 PIM 把局部从 Not 改成 Uncertain，属于保守化代价。
- 低 PROBE 隐蔽编辑 41587：旧 Base Real/Not → 当前 Base **Fake/Tampered**；44747：旧 Base Fake/Not → 当前 Base **Fake/Tampered**。两张都在补充 PIM 后采纳局部高响应，说明 PROBE 低档不再压掉局部强证据。
- 水印：旧 Base 的 3 张未编辑局部误报（SD15、EB 024、EB 045）全部消失；当前 Base 未编辑局部误报 **0/9**。
- 代价：67476 authentic 从 Fake 改为 Uncertain（不再误报 Fake，但仍未判对）；9e373e 与 55762 两张普通真图从 Real 改为 Uncertain。总体判对 10→9，弃权 0→3，真图误报 1→0，编辑局部 Tampered 0→2，IoU 0→0.473。
- 当前 Base 仍有两处报告与工具状态不一致：EB 024 已调用 probe/trufor/pim，报告却写“局部未测量”；9e373e 已测量三个工具，报告同时写“局部未测量”“未尝试的局部工具 trufor 和 pim 已测量”“需进一步调用 trufor”。这是报告生成层的缺陷，不是证据缺失。

### 2. 当前 Base → 当前 LoRA：小试后的行为变化

- 工具调用收缩：34→18，PIM 10→0，平均耗时 87.8→49.2 s。12 张里 LoRA 没有一次 PIM 调用；5 张只调 PROBE 就直接结案（Midjourney、SD15、67476、44747、EB 045）。
- 总体判对同为 9/12，但错误组成变了：67476 Uncertain→**Fake**（高档 PROBE 真图误报回归）；41587 Fake/Tampered→**Real/Not**（局部强证据被压掉）；55762 Uncertain→**Real**（普通真图改对）；44747 局部 Tampered→Uncertain。
- 局部：当前 Base 2/3 Tampered、IoU 0.473；当前 LoRA **0/3 Tampered、IoU 0**，三张编辑图全部漏掉或停在 Uncertain/Not。
- 水印：两臂未编辑局部误报均为 0。LoRA 的 EB 024 报告给出了正确的“Imagen 水印是非内容结构”解释，但只调了 probe+trufor；EB 045 只调 probe，局部停在 Uncertain。LoRA 避免水印误报的一部分原因是**没有测量局部工具**，不能据此认为它学会了水印语义。
- 高档 PROBE 生成图：LoRA 三张全 Fake/Not，但 Midjourney 与 SD15 只调 PROBE；总体正确，局部 Not 是未测量后的直接断言。
- 低 PROBE：41587 只调 probe+trufor，报告把 TruFor 0.856 的响应解释为“天空/云层，没有内容变化硬边”，最终 Real；这正是 SFT 要修的低 PROBE + 强局部失败类型，LoRA 没有学会。55762 的 LoRA 报告则能写出 TruFor 低分、高响应面积和具体区域，判 Real，是少数正向迁移。

### 3. 重点问题

- **PROBE 高低分采纳**：高档生成图三臂都采纳；高档真图 67476 只有当前 Base 压住了 Fake（改 Uncertain），LoRA 又按高档直接判 Fake。低档 + 强局部 41587 只有当前 Base 采纳局部证据判 Fake，LoRA 压回 Real。
- **局部强证据是否被压低**：当前 Base 在 41587/44747 通过 PIM 补充后判 Tampered；LoRA 在这两张都没有调用 PIM，41587 明确把高响应解释成自然天空，44747 只调 PROBE 后局部 Uncertain。LoRA 的局部召回从 2/3 降到 0/3。
- **水印是否误判**：当前 Base 已消除 3 张水印/局部误报；LoRA 也没有局部误报，但 024 的正确解释建立在只测 TruFor、不测 PIM 的基础上，045 则停在 Uncertain。
- **PIM 补测 vs 直接结案**：当前 Base 12 张里 10 张调用 PIM；LoRA 0 张。LoRA 更常在 PROBE 后直接给出总体裁决，局部用视觉描述补齐。训练集 20 个切片里只有 1 个 call_pim 目标、多数 verdict 目标是“已有证据后裁决”，这一分布与观察到的调用收缩方向一致；但单次 40 步训练不足以证明因果，需要后续对照。

## 代表性原文

**41587 edited（低 PROBE + TruFor 0.856）**

- 当前 Base：`TruFor 和 PIM 在右上角区域 [680, 0, 1000, 193] 返回高响应，且同区可靠性高，无具体结构可解释该响应，支持局部编辑。PROBE 低分虽削弱 AI 生成嫌疑，但局部编辑证据已足够支持总体 Fake。`
- 当前 LoRA：`PROBE 低档只减弱整图 AI 生成嫌疑，不建立 Real；TruFor 高响应在图像上部天空/云层，没有遮挡、替换或新增内容的硬边，局部 Not tampered；总体 Real。`
- trace：`sft_data/deep_lora12_20261207/base/traces/forensic_sft_session_20261207_213805_41587_0.json`；`.../lora/traces/forensic_sft_session_20261207_215408_41587_0.json`

**67476 authentic（PROBE 0.844 真图）**

- 当前 Base：`PROBE 工具返回的高分（0.8437）大幅增强整图 AI 生成嫌疑，可支持总体 Fake，但非自动判定。局部工具 trufor 和 pim 均未发现强局部编辑证据……整体结论为 Uncertain。`
- 当前 LoRA：`PROBE 高档大幅增强整图 AI 生成嫌疑，本案总体 Fake；局部没有形成可测量的疑点，因此 Uncertain，PIM 和 TruFor 未调用。`
- trace：`sft_data/deep_lora12_20261207/base/traces/forensic_sft_session_20261207_213626_67476.json`；`.../lora/traces/forensic_sft_session_20261207_215342_67476.json`

**44747 edited（PROBE 0.960 + TruFor 0.997）**

- 当前 Base：`局部工具 TruFor 和 PIM 在红熊猫背部区域（[641, 370, 887, 547]）检测到高响应（TruFor 响应 0.903，可靠性 0.814；PIM 响应 0.918），原图内容自然但工具响应高，支持局部编辑。`
- 当前 LoRA：只调用 PROBE；`PROBE 高档大幅增强整图 AI 生成嫌疑，总体 Fake；局部没有可定位的内容变化，因此 Uncertain。`
- trace：`sft_data/deep_lora12_20261207/base/traces/forensic_sft_session_20261207_213923_44747_1.json`；`.../lora/traces/forensic_sft_session_20261207_215502_44747_1.json`

**EB 024 original（Imagen 水印）**

- 当前 Base：调用 probe/trufor/pim，却写 `局部未测量，故局部状态为 Uncertain`（报告与 tool_status 不一致）。
- 当前 LoRA：只调用 probe+trufor；`TruFor 的猫身/头部响应是自然毛发/动物轮廓，'Imagen' 水印是非内容结构，局部 Not tampered。`
- trace：`sft_data/deep_lora12_20261207/base/traces/forensic_sft_session_20261207_214143_eb_gen_024_cat__original.json`；`.../lora/traces/forensic_sft_session_20261207_215630_eb_gen_024_cat__original.json`

**55762 authentic（低 PROBE 普通真图）**

- 当前 Base：`PROBE 低分仅减弱 AI 生成嫌疑……局部工具 trufor 返回强异常响应（0.674）且可靠性高（0.930），但原图中该区域为模糊的深色区域……无法确认……整体 Uncertain。`
- 当前 LoRA：`TruFor 低分，全图高响应面积约 0.005871%，位于画面右侧物体/边界，没有内容变化证据，局部 Not tampered；PROBE 低档只减弱 AI 生成嫌疑，不建立 Real，但本案局部已闭合，总体 Real。`
- trace：`sft_data/deep_lora12_20261207/base/traces/forensic_sft_session_20261207_214925_55762.json`；`.../lora/traces/forensic_sft_session_20261207_220017_55762.json`

## 结论与边界

当前 40 步 LoRA 总体判对与当前 Base 同为 9/12，但把 Base 已经修好的局部证据采纳（41587/44747）压了回去，并让高档 PROBE 真图 67476 重新误报 Fake；同时把 PIM 调用从 10 张降到 0 张，平均耗时近乎减半。它的行为更像是在模仿目标答复的结论与措辞，而不是稳定执行“先取证、再裁决”的流程。当前 Base 仍有弃权偏多和报告与 tool_status 不一致的问题。样本只有 12 张、训练只有 2 epoch/40 步，不能据此外推；本轮不调整推理规则，也不启动整批训练。
