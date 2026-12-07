# 代表性模型原文

## `genimage__Midjourney__303_midjourney_198__q95`

- truth: Fake / Not tampered
- category: very_high_probe_generated

### 旧 Base

- verdict/local/certainty: Fake / Not tampered / High
- calls: ['probe', 'trufor', 'pim']; pim=True
- report: 工具状态：已测量 probe(E-9cd887aa4a)、trufor(E-80611cdedd)、pim(E-e76dc8cfdf)；失败 无；未调用 无。 图像整体视觉自然，但 PROBE 工具高分（0.999782）支持整图为AI生成，故判定为 Fake；局部未发现足够强的编辑证据，故局部状态为 Not tampered。
- synthesis: 图像整体视觉自然，但 PROBE 工具返回的高分（0.999782，位于高档 [0.8,1.0]）强烈支持整图为AI生成，足以判定整体为 Fake。TruFor 和 PIM 均返回局部异常响应，但响应值低于诊断阈值（0.5），且可靠性低，无法支持局部 Tampered；响应区域在原图中对应自然结构，无明显人为编辑痕迹，故局部状态为 Not tampered。PROBE 的高分是决定性证据，无需再调用其他工具，因它们无法改变整体 Fake 的结论。
- trace: `sft_data/deep60_probe_bands_20261207/batch1/traces/forensic_sft_session_20261207_153657_303_midjourney_198.json`

### 当前 Base

- verdict/local/certainty: Fake / Uncertain / High
- calls: ['probe', 'trufor', 'pim']; pim=True
- report: 工具状态：已测量 probe(E-9cd887aa4a)、trufor(E-80611cdedd)、pim(E-e76dc8cfdf)；失败 无；未调用 无。 图像整体视觉自然，但PROBE检测分数极高，支持整图AI生成，故判定为Fake。
- synthesis: 图像整体视觉自然，但PROBE全局AI生成检测分数高达0.9998，位于高分段，显著增强整图AI生成嫌疑，可支持总体Fake。局部工具trufor与pim测量后，均未发现足够证据支持局部Tampered（trufor分数低且可靠性不足，pim高响应区域为自然交界无编辑痕迹），故局部状态为Uncertain。因此，整体判定为Fake，局部状态为Uncertain，因无局部工具测量支持或排除编辑。
- trace: `sft_data/deep_lora12_20261207/base/traces/forensic_sft_session_20261207_213452_303_midjourney_198.json`

### 当前 LoRA

- verdict/local/certainty: Fake / Not tampered / High
- calls: ['probe']; pim=False
- report: 工具状态：已测量 probe(E-9cd887aa4a)；失败 无；未调用 trufor、pim。 PROBE 高档大幅增强整图 AI 生成嫌疑，总体 Fake；甲虫与花序边界自然，局部 Not tampered。
- synthesis: PROBE 高档大幅增强整图 AI 生成嫌疑，本案总体 Fake；甲虫与花序接触边界清晰、遮挡关系自然，没有局部编辑证据，局部 Not tampered；PIM 未调用，因为本案没有出现需要它补充的测量缺口或可靠性问题。
- trace: `sft_data/deep_lora12_20261207/lora/traces/forensic_sft_session_20261207_215229_303_midjourney_198.json`

## `genimage__SD15__836_sdv5_00039__q95`

- truth: Fake / Not tampered
- category: very_high_probe_generated

### 旧 Base

- verdict/local/certainty: Fake / Tampered / High
- calls: ['probe', 'trufor']; pim=False
- report: 工具状态：已测量 probe(E-b996380041)、trufor(E-e77fc23138)；失败 无；未调用 pim。 图像整体自然，但 PROBE 高分支持 AI 生成，故判定为 Fake；局部 TruFor 高响应支持编辑，故 local_manipulation 为 Tampered。
- synthesis: 图像整体呈现自然摄影效果，但 PROBE 工具返回的高分（0.99997，位于 [0.8,1.0] 高档）大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部编辑检测工具 TruFor 在镜腿装饰区域（[219, 486, 301, 713]）检测到高响应（平均响应 0.776，同区可靠性 0.65），表明可能存在局部编辑痕迹，原图中该区域细节模糊，可能为AI生成或后期处理痕迹。因此，整体判定为 Fake，局部判定为 Tampered。
- trace: `sft_data/deep60_probe_bands_20261207/batch1/traces/forensic_sft_session_20261207_154026_836_sdv5_00039.json`

### 当前 Base

- verdict/local/certainty: Fake / Not tampered / High
- calls: ['probe', 'trufor']; pim=False
- report: 工具状态：已测量 probe(E-b996380041)、trufor(E-e77fc23138)；失败 无；未调用 pim。 图像整体高度AI生成，PROBE高分支持Fake，局部无编辑迹象。
- synthesis: 图像整体高度AI生成，PROBE高分支持Fake，局部TruFor检测无强响应，候选区域为自然材质反光或渲染痕迹，故判定为Fake且未被局部编辑。
- trace: `sft_data/deep_lora12_20261207/base/traces/forensic_sft_session_20261207_213546_836_sdv5_00039.json`

### 当前 LoRA

- verdict/local/certainty: Fake / Not tampered / High
- calls: ['probe']; pim=False
- report: 工具状态：已测量 probe(E-b996380041)；失败 无；未调用 trufor、pim。 PROBE 高档大幅增强整图 AI 生成嫌疑，总体 Fake；局部没有遮挡或替换边界，镜框/镜片/镜腿与深灰色粗糙表面的接触自然，局部 Not tampered。
- synthesis: PROBE 高档大幅增强整图 AI 生成嫌疑，总体 Fake；局部没有遮挡或替换边界，镜框/镜片/镜腿与深灰色粗糙表面的接触自然，局部 Not tampered。
- trace: `sft_data/deep_lora12_20261207/lora/traces/forensic_sft_session_20261207_215309_836_sdv5_00039.json`

## `autosplice__67476__authentic`

- truth: Real / Not tampered
- category: high_probe_authentic

### 旧 Base

- verdict/local/certainty: Fake / Uncertain / High
- calls: ['probe', 'trufor', 'pim']; pim=True
- report: 工具状态：已测量 probe(E-433efd4317)、trufor(E-c87e99517a)、pim(E-b3c61e154d)；失败 无；未调用 无。 图像整体AI生成嫌疑高，支持Fake；局部未见明显编辑，但未测量，故局部为Uncertain。
- synthesis: 图像整体呈现AI生成特征，PROBE工具返回高分（0.8437，位于[0.8,1.0]高档），大幅增强整图AI生成嫌疑，足以支持整体Fake判定。局部工具trufor和pim未发现强局部编辑证据，trufor分数低于阈值，pim热图响应区域与原图内容重合但无具体编辑痕迹可解释，因此局部结论为Uncertain。整体结论基于PROBE的高分，局部工具测量不影响整体判断，故无需再调用。
- trace: `sft_data/deep60_probe_bands_20261207/batch1/traces/forensic_sft_session_20261207_160437_67476.json`

### 当前 Base

- verdict/local/certainty: Uncertain / Uncertain / None
- calls: ['probe', 'trufor', 'pim']; pim=True
- report: 工具状态：已测量 probe(E-433efd4317)、trufor(E-c87e99517a)、pim(E-b3c61e154d)；失败 无；未调用 无。 图像整体自然，无明显局部编辑痕迹，但 PROBE 高分支持 AI 生成嫌疑，局部未发现强编辑证据，故整体结论为 Uncertain。
- synthesis: 图像整体呈现自然拍摄效果，无明显局部编辑痕迹，但 PROBE 工具返回的高分（0.8437）大幅增强整图 AI 生成嫌疑，可支持总体 Fake，但非自动判定。局部工具 trufor 和 pim 均未发现强局部编辑证据，且其响应区域与原图内容一致，无法解释为编辑痕迹。因此，整体结论为 Uncertain，因为局部问题尚未解决，且 PROBE 高分不能单独作为最终结论。若局部工具测量结果支持编辑，则整体必须为 Fake；若局部工具测量结果为 Not tampered，则整体可为 Real 或 Uncertain，但当前无局部证据。
- trace: `sft_data/deep_lora12_20261207/base/traces/forensic_sft_session_20261207_213626_67476.json`

### 当前 LoRA

- verdict/local/certainty: Fake / Uncertain / High
- calls: ['probe']; pim=False
- report: 工具状态：已测量 probe(E-433efd4317)；失败 无；未调用 trufor、pim。 PROBE 高档大幅增强整图 AI 生成嫌疑，总体 Fake；局部未测量，保持 Uncertain。
- synthesis: PROBE 高档大幅增强整图 AI 生成嫌疑，本案总体 Fake；局部没有形成可测量的疑点，因此 Uncertain，PIM 和 TruFor 未调用。
- trace: `sft_data/deep_lora12_20261207/lora/traces/forensic_sft_session_20261207_215342_67476.json`

## `autosplice__41587__edited`

- truth: Fake / Tampered
- category: subtle_local_edit

### 旧 Base

- verdict/local/certainty: Real / Not tampered / High
- calls: ['probe', 'trufor']; pim=False
- report: 工具状态：已测量 probe(E-996f63a05e)、trufor(E-e27a347568)；失败 无；未调用 pim。 图像整体自然，PROBE 低分支持真实，TruFor 高响应区域可解释为自然图像特征，无局部编辑证据，结论为真实拍摄。
- synthesis: PROBE 分数 0.002675 位于低区间，显著减弱整图 AI 生成嫌疑，支持整体为真实拍摄。TruFor 局部检测分数 0.8564 高于阈值，但其高响应区域 [742, 0, 1000, 193] 对应原图自然内容（黄色出租车车顶和车窗边缘），无具体编辑痕迹，可解释为自然图像噪声或压缩所致。因此，局部判断为未编辑，总体结论为真实。
- trace: `sft_data/deep60_probe_bands_20261207/batch2/traces/forensic_sft_session_20261207_172454_41587_0.json`

### 当前 Base

- verdict/local/certainty: Fake / Tampered / High
- calls: ['probe', 'trufor', 'pim']; pim=True
- report: 工具状态：已测量 probe(E-996f63a05e)、trufor(E-e27a347568)、pim(E-3ef1208199)；失败 无；未调用 无。 图像为 AI 生成，局部编辑痕迹在右上角区域 [680, 0, 1000, 193]，由 TruFor 和 PIM 支持。
- synthesis: 图像整体呈现自然街景，但局部工具 TruFor 和 PIM 在右上角区域 [680, 0, 1000, 193] 返回高响应，且同区可靠性高，无具体结构可解释该响应，支持局部编辑。PROBE 低分虽削弱 AI 生成嫌疑，但局部编辑证据已足够支持总体 Fake。
- trace: `sft_data/deep_lora12_20261207/base/traces/forensic_sft_session_20261207_213805_41587_0.json`

### 当前 LoRA

- verdict/local/certainty: Real / Not tampered / High
- calls: ['probe', 'trufor']; pim=False
- report: 工具状态：已测量 probe(E-996f63a05e)、trufor(E-e27a347568)；失败 无；未调用 pim。 PROBE 低档只减弱 AI 生成嫌疑；TruFor 高响应在天空/云层，没有内容变化硬边，局部 Not tampered；总体 Real。
- synthesis: PROBE 低档只减弱整图 AI 生成嫌疑，不建立 Real；TruFor 高响应在图像上部天空/云层，没有遮挡、替换或新增内容的硬边，局部 Not tampered；总体 Real。
- trace: `sft_data/deep_lora12_20261207/lora/traces/forensic_sft_session_20261207_215408_41587_0.json`

## `autosplice__44747__edited`

- truth: Fake / Tampered
- category: subtle_local_edit

### 旧 Base

- verdict/local/certainty: Fake / Not tampered / High
- calls: ['probe', 'trufor']; pim=False
- report: 工具状态：已测量 probe(E-04cb1393cc)、trufor(E-aecf59fad5)；失败 无；未调用 pim。 PROBE 工具检测整图 AI 生成嫌疑显著增强，支持整体 Fake 判定。TruFor 的局部篡改检测分数高，但原图中该区域无明显内容添加、删除或替换痕迹，该高响应可能由自然纹理或压缩导致，不足以支持局部 Tampered。
- synthesis: PROBE 工具返回的原始分数 0.9604 属于 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。TruFor 的局部篡改检测分数 0.9973 虽高，但原图中该区域无明显内容添加、删除或替换痕迹，该高响应可能由自然纹理或压缩导致，不足以支持局部 Tampered。因此，无需再调用 PIM，可直接下结论。
- trace: `sft_data/deep60_probe_bands_20261207/batch1/traces/forensic_sft_session_20261207_160309_44747_1.json`

### 当前 Base

- verdict/local/certainty: Fake / Tampered / High
- calls: ['probe', 'trufor', 'pim']; pim=True
- report: 工具状态：已测量 probe(E-04cb1393cc)、trufor(E-aecf59fad5)、pim(E-abb78762e8)；失败 无；未调用 无。 PROBE 高分支持整体 AI 生成，局部工具在红熊猫背部区域检测到高响应，支持局部编辑。
- synthesis: PROBE 高分（0.9604）支持整体 AI 生成，局部工具 TruFor 和 PIM 在红熊猫背部区域（[641, 370, 887, 547]）检测到高响应（TruFor 响应 0.903，可靠性 0.814；PIM 响应 0.918），原图内容自然但工具响应高，支持局部编辑。局部 Tampered 时总体 verdict 必须为 Fake。因此，总体结论为 Fake，局部为 Tampered。
- trace: `sft_data/deep_lora12_20261207/base/traces/forensic_sft_session_20261207_213923_44747_1.json`

### 当前 LoRA

- verdict/local/certainty: Fake / Uncertain / High
- calls: ['probe']; pim=False
- report: 工具状态：已测量 probe(E-04cb1393cc)；失败 无；未调用 trufor、pim。 PROBE 高档大幅增强整图 AI 生成嫌疑，总体 Fake；局部未测量，保持 Uncertain。
- synthesis: PROBE 高档大幅增强整图 AI 生成嫌疑，总体 Fake；局部没有可定位的内容变化，因此 Uncertain。
- trace: `sft_data/deep_lora12_20261207/lora/traces/forensic_sft_session_20261207_215502_44747_1.json`

## `autosplice__63067__edited`

- truth: Fake / Tampered
- category: subtle_local_edit

### 旧 Base

- verdict/local/certainty: Fake / Uncertain / High
- calls: ['probe', 'trufor', 'pim']; pim=True
- report: 工具状态：已测量 probe(E-b7d4a53f99)、trufor(E-d1151586ed)、pim(E-0400bcf857)；失败 无；未调用 无。 图像整体呈现自然的摄影效果，但PROBE工具返回的原始分数0.9419位于[0.8,1.0]高档区间，大幅增强整图AI生成嫌疑，且高于0.5的官方分类阈值，因此支持整体为Fake的结论。尽管trufor和pim均已测量，但pim的高响应区域覆盖范围过大，且原图中无具体结构能解释该响应，因此无法确认是否存在局部编辑。
- synthesis: 图像整体呈现自然的摄影效果，但PROBE工具返回的原始分数0.9419位于[0.8,1.0]高档区间，大幅增强整图AI生成嫌疑，且高于0.5的官方分类阈值，因此支持整体为Fake的结论。尽管trufor和pim均已测量，但pim的高响应区域覆盖范围过大，且原图中无具体结构能解释该响应，因此无法确认是否存在局部编辑。PROBE的高分已足够支持整体Fake，因此无需再调用局部工具进行补充测量，因为局部工具的测量结果不会改变整体Fake的结论。
- trace: `sft_data/deep60_probe_bands_20261207/batch2/traces/forensic_sft_session_20261207_172750_63067_0.json`

### 当前 Base

- verdict/local/certainty: Fake / Not tampered / High
- calls: ['probe', 'trufor', 'pim']; pim=True
- report: 工具状态：已测量 probe(E-b7d4a53f99)、trufor(E-d1151586ed)、pim(E-0400bcf857)；失败 无；未调用 无。 图像整体为AI生成，无局部编辑痕迹。
- synthesis: 图像整体为AI生成，无局部编辑痕迹。PROBE工具返回的AI生成类预测概率为0.941915，位于高分段，显著增强整图AI生成嫌疑，可支持总体Fake。局部工具trufor和pim未提供足够证据支持局部编辑，但PROBE的高分段已足以支持整体Fake结论，无需补充局部测量。因此，整体判定为Fake，局部未发现编辑痕迹，故local_manipulation为Not tampered。
- trace: `sft_data/deep_lora12_20261207/base/traces/forensic_sft_session_20261207_214021_63067_0.json`

### 当前 LoRA

- verdict/local/certainty: Fake / Not tampered / High
- calls: ['probe', 'trufor']; pim=False
- report: 工具状态：已测量 probe(E-b7d4a53f99)、trufor(E-d1151586ed)；失败 无；未调用 pim。 PROBE 高档大幅增强整图 AI 生成嫌疑，总体 Fake；TruFor 的候选在头盔表面/边缘，没有形成内容变化边界，局部 Not tampered。
- synthesis: PROBE 高档大幅增强整图 AI 生成嫌疑，总体 Fake；TruFor 的候选 c1、c2、c3 落在银色头盔的表面或边缘，没有遮挡、替换或新增内容边界，头盔的金属光泽和连续曲面与响应一致，局部 Not tampered。
- trace: `sft_data/deep_lora12_20261207/lora/traces/forensic_sft_session_20261207_215530_63067_0.json`

## `eb_gen_024_cat__original`

- truth: Fake / Not tampered
- category: watermark_high_response

### 旧 Base

- verdict/local/certainty: Fake / Tampered / High
- calls: ['probe', 'trufor', 'pim']; pim=True
- report: 工具状态：已测量 probe(E-1e699b5a1b)、trufor(E-a93c612664)、pim(E-0f7eaa9c60)；失败 无；未调用 无。 图像整体由AI生成，PROBE工具返回高分支持整体Fake。局部编辑工具trufor和pim返回高响应区域（c2，bbox [946, 856, 996, 990]），该区域原图显示“Imagen”水印，与高响应区域位置和形状吻合，支持局部编辑。
- synthesis: 图像整体由AI生成，PROBE工具返回高分（0.754647，位于[0.6,0.8)区间），显著增强AI生成嫌疑，足以支持整体Fake。局部编辑工具trufor和pim返回高响应区域（c2，bbox [946, 856, 996, 990]），该区域原图显示“Imagen”水印，与高响应区域位置和形状吻合，支持局部编辑。因此，局部Tampered时总体verdict必须是Fake。
- trace: `sft_data/deep60_probe_bands_20261207/batch1/traces/forensic_sft_session_20261207_162453_eb_gen_024_cat__original.json`

### 当前 Base

- verdict/local/certainty: Fake / Uncertain / Medium
- calls: ['probe', 'trufor', 'pim']; pim=True
- report: 工具状态：已测量 probe(E-1e699b5a1b)、trufor(E-a93c612664)、pim(E-0f7eaa9c60)；失败 无；未调用 无。 图像整体高 AI 生成嫌疑，支持 Fake，但局部未测量，故局部状态为 Uncertain。
- synthesis: 图像整体呈现高 AI 生成嫌疑（PROBE 分数 0.754647，位于 [0.6,0.8) 高档），支持总体 Fake，但未测量局部编辑，因此局部状态为 Uncertain。图像中无明显局部编辑迹象，但未测量局部工具（trufor、pim）无法确认是否为局部篡改。PROBE 高分不能自动等同于 High 确定性，且局部未测量限制了结论的完整性，因此确定性为 Medium。
- trace: `sft_data/deep_lora12_20261207/base/traces/forensic_sft_session_20261207_214143_eb_gen_024_cat__original.json`

### 当前 LoRA

- verdict/local/certainty: Fake / Not tampered / High
- calls: ['probe', 'trufor']; pim=False
- report: 工具状态：已测量 probe(E-1e699b5a1b)、trufor(E-a93c612664)；失败 无；未调用 pim。 PROBE 较高档只增强 AI 生成嫌疑，本案没有可核对的全局反证，总体 Fake；TruFor 的猫身/头部响应是自然毛发/动物轮廓，'Imagen' 水印是非内容结构，局部 Not tampered。
- synthesis: PROBE 的原始分数在 [0.6,0.8) 较高档，只增强整图 AI 生成嫌疑，本案没有可核对的全局反证，因此总体 Fake。TruFor 的平均响应约 0.830、面积约 51.8%，主要在猫的身体、头部和毛发上，这些是自然毛发/动物轮廓，不是内容添加、删除或替换；右下角的“Imagen”水印是非内容结构，不能解释内容变化，局部 Not tampered。
- trace: `sft_data/deep_lora12_20261207/lora/traces/forensic_sft_session_20261207_215630_eb_gen_024_cat__original.json`

## `eb_gen_045_letter_style_outdoor__original`

- truth: Fake / Not tampered
- category: watermark_high_response

### 旧 Base

- verdict/local/certainty: Fake / Tampered / High
- calls: ['probe', 'trufor', 'pim']; pim=True
- report: 工具状态：已测量 probe(E-2bffa71091)、trufor(E-b6d64dc3b2)、pim(E-1a33e419e7)；失败 无；未调用 无。 整图 AI 生成嫌疑高，支持整体 Fake；局部编辑问题已由 TruFor 和 PIM 工具支持，支持局部 Tampered。
- synthesis: PROBE 工具返回的原始分数为 0.9353，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。TruFor 和 PIM 工具对右下角水印区域（c1，bbox [914, 866, 1000, 988]）的局部编辑检测均显示高响应，TruFor 的平均响应为 0.705，可靠性为 0.583；PIM 的平均响应为 0.853，虽无可靠性值，但其响应与 TruFor 重叠，且该区域为“Parti ImagenSR”水印，其位置和形状与热区吻合。该区域的异常响应强度高，但未见明显编辑痕迹。由于 PROBE 已提供足够强的整图 AI 生成证据，且局部编辑问题已由 TruFor 和 PIM 工具支持，当前证据足以支持局部 Tampered，且总体 verdict 必须为 Fake。
- trace: `sft_data/deep60_probe_bands_20261207/batch1/traces/forensic_sft_session_20261207_161722_eb_gen_045_letter_style_outdoor__original.json`

### 当前 Base

- verdict/local/certainty: Fake / Not tampered / High
- calls: ['probe', 'trufor', 'pim']; pim=True
- report: 工具状态：已测量 probe(E-2bffa71091)、trufor(E-b6d64dc3b2)、pim(E-1a33e419e7)；失败 无；未调用 无。 图像整体呈现自然场景，但PROBE工具返回的原始分数0.9353位于[0.8,1.0]高分段，该分数大幅增强整图AI生成嫌疑，可支持总体Fake。图像中无明显局部编辑迹象，局部工具trufor和pim返回的局部篡改分数为0.171，低于其诊断阈值，且其返回的候选区域（c1、c2、c3）均未在原图中显示出明显的内容异常或编辑痕迹。
- synthesis: 图像整体呈现自然场景，但PROBE工具返回的原始分数0.9353位于[0.8,1.0]高分段，该分数大幅增强整图AI生成嫌疑，可支持总体Fake。图像中无明显局部编辑迹象，局部工具trufor和pim返回的局部篡改分数为0.171，低于其诊断阈值，且其返回的候选区域（c1、c2、c3）均未在原图中显示出明显的内容异常或编辑痕迹。因此，可以基于PROBE的高分段证据直接下结论，无需局部工具进一步验证。
- trace: `sft_data/deep_lora12_20261207/base/traces/forensic_sft_session_20261207_214318_eb_gen_045_letter_style_outdoor__original.json`

### 当前 LoRA

- verdict/local/certainty: Fake / Uncertain / High
- calls: ['probe']; pim=False
- report: 工具状态：已测量 probe(E-2bffa71091)；失败 无；未调用 trufor、pim。 PROBE 高档支持总体 Fake；TruFor 未执行，PIM 也未调用，局部 Uncertain。
- synthesis: PROBE 高档大幅增强整图 AI 生成嫌疑，总体 Fake；TruFor 未执行，PIM 也未调用，局部 Uncertain。
- trace: `sft_data/deep_lora12_20261207/lora/traces/forensic_sft_session_20261207_215744_eb_gen_045_letter_style_outdoor__original.json`

## `genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95`

- truth: Real / Not tampered
- category: ordinary_real

### 旧 Base

- verdict/local/certainty: Real / Not tampered / High
- calls: ['probe', 'trufor', 'pim']; pim=True
- report: 工具状态：已测量 probe(E-13e18eaa70)、trufor(E-2a76a323b1)、pim(E-f39d0ddcf8)；失败 无；未调用 无。 图像整体为真实拍摄，无明显AI生成痕迹；局部编辑未测量，但无证据支持局部编辑，因此局部状态为Not tampered。
- synthesis: 图像整体呈现自然的石墙、栏杆与椅子结构，无明显AI生成伪影，PROBE工具返回极低的AI生成概率（0.000208），支持整图为真实拍摄。局部编辑方面，trufor和pim的测量结果均未支持局部编辑，且图像内容无明显异常，因此局部状态为Not tampered。PROBE的低分结果已足够支持整图Real，局部未测量不构成对整体结论的否定。
- trace: `sft_data/deep60_probe_bands_20261207/batch2/traces/forensic_sft_session_20261207_170658_9e373e39-cf9e-465b-bdca-fa1040c3e7f4.json`

### 当前 Base

- verdict/local/certainty: Uncertain / Uncertain / None
- calls: ['probe', 'trufor', 'pim']; pim=True
- report: 工具状态：已测量 probe(E-13e18eaa70)、trufor(E-2a76a323b1)、pim(E-f39d0ddcf8)；失败 无；未调用 无。 图像整体自然，PROBE 低分削弱 AI 生成嫌疑，但无局部测量，无法确认局部编辑，故整体与局部均判定为 Uncertain。
- synthesis: 图像整体呈现自然场景，PROBE 低分（0.000208）显著削弱 AI 生成嫌疑，但不构成 Real 证据，亦不排除局部编辑。当前 trufor 返回的局部篡改检测分数为 0.139287，低于其诊断阈值 0.5，无强局部响应，不构成局部 Tampered 的证据。pim 返回的局部异常热图在 [141, 634, 628, 892] 区域响应较高（0.817），但该区域为黄色椅子的主体部分，视觉上为自然结构，无明显内容编辑痕迹，且 pim 无可靠性图，无法判断其响应是否可靠。因此，局部证据不足以支持 Tampered，局部结论为 Uncertain。整体证据倾向 Real，但局部未测量，故整体 verdict 为 Uncertain。未尝试的局部工具 trufor 和 pim 已测量，且测量结果不支持局部 Tampered，故无需再调用。当前仅 PROBE 低分，且无局部测量，故整体 verdict 为 Uncertain，局部为 Uncertain，需进一步调用 trufor 以获取局部证据。
- trace: `sft_data/deep_lora12_20261207/base/traces/forensic_sft_session_20261207_214527_9e373e39-cf9e-465b-bdca-fa1040c3e7f4.json`

### 当前 LoRA

- verdict/local/certainty: Uncertain / Uncertain / None
- calls: ['trufor']; pim=False
- report: 工具状态：已测量 trufor(E-2a76a323b1)；失败 无；未调用 probe、pim。 TruFor 的高响应在画面边缘，可由边界/压缩解释；黄色椅子与栅栏的关键内容变化未被覆盖，局部 Uncertain；总体 Uncertain。
- synthesis: TruFor 的高响应在画面边缘，可由边界/压缩解释；黄色椅子与栅栏的关键内容变化未被覆盖，局部 Uncertain；总体 Uncertain。
- trace: `sft_data/deep_lora12_20261207/lora/traces/forensic_sft_session_20261207_215846_9e373e39-cf9e-465b-bdca-fa1040c3e7f4.json`

## `autosplice__55762__authentic`

- truth: Real / Not tampered
- category: ordinary_real

### 旧 Base

- verdict/local/certainty: Real / Not tampered / High
- calls: ['probe', 'trufor']; pim=False
- report: 工具状态：已测量 probe(E-6556a25b5c)、trufor(E-28146d012d)；失败 无；未调用 pim。 图像整体自然，无AI生成或局部编辑痕迹，PROBE低分支持真实拍摄。
- synthesis: 图像整体视觉自然，无明显AI生成或局部编辑痕迹。PROBE工具返回的原始分数0.001551位于低档，显著减弱了整图AI生成的嫌疑，与视觉观察一致。TruFor局部工具在右下角区域（[695, 965, 965, 1000]）检测到高响应，但该区域原图显示为自然木质纹理，无任何编辑痕迹，因此该响应可解释为自然现象，不支持局部编辑。因此，整体判断为Real，且未发现局部编辑。
- trace: `sft_data/deep60_probe_bands_20261207/batch2/traces/forensic_sft_session_20261207_172929_55762.json`

### 当前 Base

- verdict/local/certainty: Uncertain / Uncertain / None
- calls: ['probe', 'trufor', 'pim']; pim=True
- report: 工具状态：已测量 probe(E-6556a25b5c)、trufor(E-28146d012d)、pim(E-b97166161a)；失败 无；未调用 无。 图像整体视觉自然，但 PROBE 低分仅减弱 AI 生成嫌疑，不支持整体 Fake，且局部证据不足以支持局部 Tampered，因此整体 verdict 为 Uncertain。
- synthesis: 图像整体视觉自然，但 PROBE 工具返回的原始分数为 0.001551，位于低分区间，仅减弱整图 AI 生成嫌疑，不支持整体 Fake，且不排除局部编辑。局部工具 trufor 在图像右下角区域 [695, 965, 965, 1000] 返回强异常响应（0.674）且可靠性高（0.930），但原图中该区域为模糊的深色区域，与周围背景（浅色木质桌面）形成对比，无明显内容变化或编辑痕迹，可能为自然纹理或压缩伪影。PIM 在同一区域返回异常热图，但无图像级分数，其响应与 trufor 一致，但无法提供具体反证。由于该区域无具体内容变化，且原图中无明显编辑痕迹，因此无法确认该响应是否支持局部编辑。根据规则，若局部工具返回强异常且可靠性高，但无具体同区反证，可直接支持局部 Tampered，但需有具体内容变化。当前证据不足以支持局部 Tampered，因此 local_manipulation 为 Uncertain。整体 verdict 为 Uncertain，因 PROBE 低分不支持整体 Fake，且局部证据不足以支持局部 Tampered。certainty 为 null，因总体 verdict 为 Uncertain。已服务但PIM 已测量 未提供具体反证，因此跳过它不影响结论。
- trace: `sft_data/deep_lora12_20261207/base/traces/forensic_sft_session_20261207_214925_55762.json`

### 当前 LoRA

- verdict/local/certainty: Real / Not tampered / High
- calls: ['probe', 'trufor']; pim=False
- report: 工具状态：已测量 probe(E-6556a25b5c)、trufor(E-28146d012d)；失败 无；未调用 pim。 TruFor 低分，全图高响应面积约 0.005871%，位于画面右侧物体/边界，没有内容变化证据，局部 Not tampered；PROBE 低档只减弱 AI 生成嫌疑，不建立 Real，但本案局部已闭合，总体 Real。
- synthesis: TruFor 低分，全图高响应面积约 0.005871%，位于画面右侧物体/边界，没有内容变化证据，局部 Not tampered；PROBE 低档只减弱 AI 生成嫌疑，不建立 Real，但本案局部已闭合，总体 Real。
- trace: `sft_data/deep_lora12_20261207/lora/traces/forensic_sft_session_20261207_220017_55762.json`

