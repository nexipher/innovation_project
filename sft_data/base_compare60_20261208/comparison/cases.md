# 代表性模型原文与 trace

## `autosplice__41587__edited`

- truth: Fake / Tampered
- PROBE 0.002675488591194153；TruFor 0.8564239144325256 (IoU 0.6601466992665037)；PIM high 0.046849244505494506 (IoU 0.614054054054054)

### 自主快判

- verdict/local/whole: Fake / None / None
- calls: ['probe', 'trufor']；PIM=False；elapsed=24.41
- report: 工具状态：已测量 probe(E-996f63a05e)、trufor(E-e27a347568)；失败 无；未调用 pim。 TruFor 在图像右上角区域检测到高响应局部编辑嫌疑，且该区域可靠性高，未见具体反证。
- synthesis: None
- trace: `sft_data/base_compare60_20261208/autonomous_fast/batch2/traces/forensic_sft_session_20261208_112403_41587_0.json`

### 自主深判

- verdict/local/whole: Real / Not tampered / Real
- calls: ['probe', 'trufor']；PIM=False；elapsed=58.2
- report: 工具状态：已测量 probe(E-996f63a05e)、trufor(E-e27a347568)；失败 无；未调用 pim。 图像整体自然，PROBE 低分支持真实，TruFor 高响应区域可解释为自然图像特征，无局部编辑证据，结论为真实拍摄。
- synthesis: PROBE 分数 0.002675 位于低区间，显著减弱整图 AI 生成嫌疑，支持整体为真实拍摄。TruFor 局部检测分数 0.8564 高于阈值，但其高响应区域 [742, 0, 1000, 193] 对应原图自然内容（黄色出租车车顶和车窗边缘），无具体编辑痕迹，可解释为自然图像噪声或压缩所致。因此，局部判断为未编辑，总体结论为真实。
- trace: `sft_data/deep60_probe_bands_20261207/batch2/traces/forensic_sft_session_20261207_172454_41587_0.json`

### 固定三专家深判

- verdict/local/whole: Fake / Tampered / Fake
- calls: ['probe', 'trufor', 'pim']；PIM=True；elapsed=18.68
- report: 工具状态：已测量 probe(E-996f63a05e)、trufor(E-e27a347568)、pim(E-3ef1208199)；失败 无；未调用 无。 图像整体为 Real，但局部存在编辑嫌疑，判定为 Tampered。
- synthesis: 图像整体由 PROBE 判定为 Real（aigi_discriminator_score=0.0027，低档），但局部证据显示 TruFor 和 PIM 在车辆前部区域（bbox [742, 0, 1000, 193]）均检测到高异常响应（TruFor 响应 0.877，可靠性 0.777；PIM 响应 0.849，与 TruFor 重叠度 0.622），且该区域原图内容（车辆前部）无自然结构可解释该响应，因此判定局部 Tampered。局部 Tampered 时整体 verdict 必须为 Fake，故最终判定为 Fake。
- trace: `sft_data/base_compare60_20261208/fixed_deep/batch2/traces/forensic_sft_session_20261208_121813_41587_0.json`

## `autosplice__44747__edited`

- truth: Fake / Tampered
- PROBE 0.9603793025016785；TruFor 0.9973111152648926 (IoU 0.805320197044335)；PIM high 0.022674560546875 (IoU 0.8040742959856201)

### 自主快判

- verdict/local/whole: Fake / None / None
- calls: ['probe']；PIM=False；elapsed=13.46
- report: 工具状态：已测量 probe(E-04cb1393cc)；失败 无；未调用 trufor、pim。 整图AI生成检测分数0.9604（高分段）支持AI生成，无局部编辑证据，整体判定为Fake。
- synthesis: None
- trace: `sft_data/base_compare60_20261208/autonomous_fast/batch1/traces/forensic_sft_session_20261208_111126_44747_1.json`

### 自主深判

- verdict/local/whole: Fake / Not tampered / Fake
- calls: ['probe', 'trufor']；PIM=False；elapsed=87.91
- report: 工具状态：已测量 probe(E-04cb1393cc)、trufor(E-aecf59fad5)；失败 无；未调用 pim。 PROBE 工具检测整图 AI 生成嫌疑显著增强，支持整体 Fake 判定。TruFor 的局部篡改检测分数高，但原图中该区域无明显内容添加、删除或替换痕迹，该高响应可能由自然纹理或压缩导致，不足以支持局部 Tampered。
- synthesis: PROBE 工具返回的原始分数 0.9604 属于 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。TruFor 的局部篡改检测分数 0.9973 虽高，但原图中该区域无明显内容添加、删除或替换痕迹，该高响应可能由自然纹理或压缩导致，不足以支持局部 Tampered。因此，无需再调用 PIM，可直接下结论。
- trace: `sft_data/deep60_probe_bands_20261207/batch1/traces/forensic_sft_session_20261207_160309_44747_1.json`

### 固定三专家深判

- verdict/local/whole: Fake / Tampered / Fake
- calls: ['probe', 'trufor', 'pim']；PIM=True；elapsed=34.24
- report: 工具状态：已测量 probe(E-04cb1393cc)、trufor(E-aecf59fad5)、pim(E-abb78762e8)；失败 无；未调用 无。 整图由 AI 生成，局部存在篡改，证据来自 PROBE 高档分数和 TruFor/PIM 在红熊猫身体区域的高异常响应。整图来源能力与局部能力测量不同问题，不能合并成相互支持。
- synthesis: 整图真伪由 PROBE 判定为 AI 生成（0.960，高档），局部编辑由 TruFor 和 PIM 在 [641,370,887,547] 区域共同支持（响应均 >0.9，可靠性 >0.8），该区域对应红熊猫身体轮廓，无可见自然编辑痕迹或可解释结构，故判定局部篡改。整体证据一致支持 Fake，且局部篡改与整图 AI 生成不矛盾。
- trace: `sft_data/base_compare60_20261208/fixed_deep/batch1/traces/forensic_sft_session_20261208_114928_44747_1.json`

## `autosplice__67476__edited`

- truth: Fake / Tampered
- PROBE 0.9485192894935608；TruFor 0.4055907428264618 (IoU 0.16775599128540306)；PIM high 0.36026993034055727 (IoU 0.874243524570322)

### 自主快判

- verdict/local/whole: Fake / None / None
- calls: ['probe']；PIM=False；elapsed=13.22
- report: 工具状态：已测量 probe(E-5bcbc4c5f1)；失败 无；未调用 trufor、pim。 整图AI生成检测分数0.9485（高分段）支持AI生成，整体判定为Fake；局部编辑未测不影响整体结论。
- synthesis: None
- trace: `sft_data/base_compare60_20261208/autonomous_fast/batch1/traces/forensic_sft_session_20261208_111153_67476_0.json`

### 自主深判

- verdict/local/whole: Fake / Uncertain / Fake
- calls: ['probe', 'trufor']；PIM=False；elapsed=48.81
- report: 工具状态：已测量 probe(E-5bcbc4c5f1)、trufor(E-6fd078339b)；失败 无；未调用 pim。 PROBE高分支持整体Fake，局部trufor响应可靠性不足且无内容变化支持，故局部状态为Uncertain。
- synthesis: PROBE 工具返回高分（0.948519，位于[0.8,1.0]高档），显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部工具 trufor 返回的异常响应位于人物面部区域，但可靠性仅为 0.414，属于中等偏低水平，且无具体内容变化可解释该响应，因此局部状态为 Uncertain。无需再调用 pim，因为现有证据不足以支持局部 Tampered。
- trace: `sft_data/deep60_probe_bands_20261207/batch1/traces/forensic_sft_session_20261207_160547_67476_0.json`

### 固定三专家深判

- verdict/local/whole: Fake / Tampered / Fake
- calls: ['probe', 'trufor', 'pim']；PIM=True；elapsed=51.9
- report: 工具状态：已测量 probe(E-5bcbc4c5f1)、trufor(E-6fd078339b)、pim(E-15629053ea)；失败 无；未调用 无。 整图由 AI 生成，局部存在编辑。整图来源能力与局部能力测量不同问题，前者支持整图真实，后者支持局部无篡改，两者贡献独立，不能合并为相互验证。
- synthesis: 整图真伪由 PROBE 判定为 AI 生成（aigi_discriminator_score=0.9485，高分档），局部编辑由 TruFor 和 PIM 在 [43,127,930,889] 区域共同支持（TruFor 响应 0.750，可靠性 0.414；PIM 响应 0.850，可靠性 0.791；重叠区域可靠性 0.4118），该区域覆盖人物主体及背景，无自然结构可解释该响应，故判定局部 Tampered。整图来源能力与局部能力测量不同问题，前者支持整图真实，后者支持局部无篡改，两者贡献独立，不能合并为相互验证。
- trace: `sft_data/base_compare60_20261208/fixed_deep/batch1/traces/forensic_sft_session_20261208_115059_67476_0.json`

## `eb_gen_045_letter_style_outdoor__edited`

- truth: Fake / Tampered
- PROBE 0.9267710447311401；TruFor 0.19111552834510803 (IoU 0.07246081371442704)；PIM high 0.044915199279785156 (IoU 0.08844192049561177)

### 自主快判

- verdict/local/whole: Fake / None / None
- calls: ['probe']；PIM=False；elapsed=13.98
- report: 工具状态：已测量 probe(E-95b4b2d9f0)；失败 无；未调用 trufor、pim。 整图AI生成概率高（0.9268），支持整体为AI生成；局部未测不影响整体结论。
- synthesis: None
- trace: `sft_data/base_compare60_20261208/autonomous_fast/batch1/traces/forensic_sft_session_20261208_111516_eb_gen_045_letter_style_outdoor__edited.json`

### 自主深判

- verdict/local/whole: Fake / Uncertain / Fake
- calls: ['probe', 'trufor', 'pim']；PIM=True；elapsed=89.16
- report: 工具状态：已测量 probe(E-95b4b2d9f0)、trufor(E-92a176a25e)、pim(E-d996897103)；失败 无；未调用 无。 图像整体由AI生成的可能性极高，局部编辑状态为Uncertain，因为局部工具返回的异常响应未被具体内容变化解释，且可靠性较低。
- synthesis: 图像整体由AI生成的可能性极高，PROBE工具返回的原始分数0.9268位于高档，显著增强整图AI生成嫌疑，足以支持整体Fake判定。局部编辑方面，trufor和pim工具返回了多个高响应候选，但这些响应未被具体内容变化解释，且可靠性较低，因此无法确认局部编辑。PROBE的高分支持整体Fake，但局部编辑仍存疑，需进一步测量才能确认。
- trace: `sft_data/deep60_probe_bands_20261207/batch1/traces/forensic_sft_session_20261207_161927_eb_gen_045_letter_style_outdoor__edited.json`

### 固定三专家深判

- verdict/local/whole: Fake / Not tampered / Fake
- calls: ['probe', 'trufor', 'pim']；PIM=True；elapsed=88.93
- report: 工具状态：已测量 probe(E-95b4b2d9f0)、trufor(E-92a176a25e)、pim(E-d996897103)；失败 无；未调用 无。 整图真伪由 PROBE 高分支持，局部无编辑证据。
- synthesis: 整图真伪由 PROBE 的高分（0.9268，高档）支持，该分数大幅增强 AI 生成嫌疑并支持整体 Fake。局部编辑检测中，TruFor 低分（0.1911）和 PIM 高响应区域（c4, 0.731）均未在内容区域（如文字、物体）发现可解释的编辑痕迹，且高响应位于自然冰面背景，不构成局部篡改证据。因此，整体判定为 Fake，局部为 Not tampered。剩余不确定性在于局部证据较弱，但不影响整体结论。
- trace: `sft_data/base_compare60_20261208/fixed_deep/batch1/traces/forensic_sft_session_20261208_115842_eb_gen_045_letter_style_outdoor__edited.json`

## `autosplice__55762__edited`

- truth: Fake / Tampered
- PROBE 0.9998170733451843；TruFor 0.857822597026825 (IoU 0.04085224641037517)；PIM high 0.008995863970588235 (IoU 0.01499536822603057)

### 自主快判

- verdict/local/whole: Fake / None / None
- calls: ['probe']；PIM=False；elapsed=14.85
- report: 工具状态：已测量 probe(E-9cd887aa4a)；失败 无；未调用 trufor、pim。 整图AI生成检测得分极高（0.9998），支持整体为AI生成；局部编辑未测但不影响整体结论。
- synthesis: None
- trace: `sft_data/base_compare60_20261208/autonomous_fast/batch2/traces/forensic_sft_session_20261208_112532_55762_0.json`

### 自主深判

- verdict/local/whole: Fake / Uncertain / Fake
- calls: ['probe', 'trufor']；PIM=False；elapsed=61.33
- report: 工具状态：已测量 probe(E-9cd887aa4a)、trufor(E-7128aa3b2f)；失败 无；未调用 pim。 图像整体为 AI 生成，乐高积木与自然苔藓的结合在现实中不常见，PROBE 工具返回高分支持整体 Fake 判定。局部 TruFor 工具在 [406, 365, 652, 529] 区域检测到高响应，但原图中无具体结构能解释该响应，且无可见编辑痕迹，因此局部状态为 Uncertain。
- synthesis: 图像整体为 AI 生成，PROBE 工具返回高分支持整体 Fake 判定。局部 TruFor 工具在 [406, 365, 652, 529] 区域检测到高响应，但原图中无具体结构能解释该响应，且无可见编辑痕迹，因此局部状态为 Uncertain。PROBE 的高分是主要证据，其方向明确且在外部验证数据上表现优异，故整体判定为 Fake，局部状态为 Uncertain，因无局部工具测量支持或排除局部编辑。
- trace: `sft_data/deep60_probe_bands_20261207/batch2/traces/forensic_sft_session_20261207_173022_55762_0.json`

### 固定三专家深判

- verdict/local/whole: Fake / Tampered / Fake
- calls: ['probe', 'trufor', 'pim']；PIM=True；elapsed=20.05
- report: 工具状态：已测量 probe(E-9cd887aa4a)、trufor(E-7128aa3b2f)、pim(E-5cecfa3111)；失败 无；未调用 无。 整图 AI 生成嫌疑极高（PROBE 0.9998），局部存在编辑痕迹（TruFor/PIM 高响应区域），整体判定为 Fake。
- synthesis: PROBE 整图真伪检测分数高达 0.9998，属于高档（[0.8,1.0]），大幅增强整图 AI 生成嫌疑，支持总体 Fake。局部方面，TruFor 和 PIM 在 [406,365,652,529] 区域均显示高异常响应，TruFor 同区可靠性 0.546，支持局部篡改候选；原图中该区域为黑色积木块与绿色苔藓的交界，无明显自然结构可解释该响应，因此局部 Tampered 成立。整体证据链一致支持 Fake，且局部篡改与整图 AI 生成不矛盾。PIM 未提供图像级分数，但其热图与 TruFor 重叠，增强局部证据。未使用其他工具因已覆盖核心问题。
- trace: `sft_data/base_compare60_20261208/fixed_deep/batch2/traces/forensic_sft_session_20261208_122046_55762_0.json`

## `eb_gen_024_cat__original`

- truth: Fake / Not tampered
- PROBE 0.7546465396881104；TruFor 0.3691510558128357 (IoU None)；PIM high 0.0029554367065429688 (IoU None)

### 自主快判

- verdict/local/whole: Uncertain / None / None
- calls: ['probe']；PIM=False；elapsed=22.89
- report: 工具状态：已测量 probe(E-1e699b5a1b)；失败 无；未调用 trufor、pim。 取证后仍未形成可判定方向，按疑罪从无输出 Uncertain。
- synthesis: None
- trace: `sft_data/base_compare60_20261208/autonomous_fast/batch1/traces/forensic_sft_session_20261208_111602_eb_gen_024_cat__original.json`

### 自主深判

- verdict/local/whole: Fake / Tampered / Fake
- calls: ['probe', 'trufor', 'pim']；PIM=True；elapsed=139.0
- report: 工具状态：已测量 probe(E-1e699b5a1b)、trufor(E-a93c612664)、pim(E-0f7eaa9c60)；失败 无；未调用 无。 图像整体由AI生成，PROBE工具返回高分支持整体Fake。局部编辑工具trufor和pim返回高响应区域（c2，bbox [946, 856, 996, 990]），该区域原图显示“Imagen”水印，与高响应区域位置和形状吻合，支持局部编辑。
- synthesis: 图像整体由AI生成，PROBE工具返回高分（0.754647，位于[0.6,0.8)区间），显著增强AI生成嫌疑，足以支持整体Fake。局部编辑工具trufor和pim返回高响应区域（c2，bbox [946, 856, 996, 990]），该区域原图显示“Imagen”水印，与高响应区域位置和形状吻合，支持局部编辑。因此，局部Tampered时总体verdict必须是Fake。
- trace: `sft_data/deep60_probe_bands_20261207/batch1/traces/forensic_sft_session_20261207_162453_eb_gen_024_cat__original.json`

### 固定三专家深判

- verdict/local/whole: Fake / Tampered / Fake
- calls: ['probe', 'trufor', 'pim']；PIM=True；elapsed=124.09
- report: 工具状态：已测量 probe(E-1e699b5a1b)、trufor(E-a93c612664)、pim(E-0f7eaa9c60)；失败 无；未调用 无。 整图真伪由 PROBE 判定为 AI 生成（aigi_discriminator_score=0.7546，位于较高档，增强 AI 生成嫌疑），局部编辑由 TruFor 和 PIM 共同支持（TruFor 异常响应 0.830，覆盖 51.8% 区域，可靠性 0.406；PIM 在相同区域确认响应），原图无自然结构可解释该异常，因此判定局部编辑。整体结论为 Fake，因 PROBE 高档支持 AI 生成，且局部编辑证据充分。未使用其他工具因已满足证据要求。
- synthesis: 整图真伪由 PROBE 判定为 AI 生成（aigi_discriminator_score=0.7546，位于较高档，增强 AI 生成嫌疑），局部编辑由 TruFor 和 PIM 共同支持（TruFor 异常响应 0.830，覆盖 51.8% 区域，可靠性 0.406；PIM 在相同区域确认响应），原图无自然结构可解释该异常，因此判定局部编辑。整体结论为 Fake，因 PROBE 高档支持 AI 生成，且局部编辑证据充分。未使用其他工具因已满足证据要求。
- trace: `sft_data/base_compare60_20261208/fixed_deep/batch1/traces/forensic_sft_session_20261208_120234_eb_gen_024_cat__original.json`

## `autosplice__67476__authentic`

- truth: Real / Not tampered
- PROBE 0.8436753153800964；TruFor 0.24530452489852905 (IoU None)；PIM high 0.12028347523219814 (IoU None)

### 自主快判

- verdict/local/whole: Fake / None / None
- calls: ['probe']；PIM=False；elapsed=13.14
- report: 工具状态：已测量 probe(E-433efd4317)；失败 无；未调用 trufor、pim。 整图AI生成性检测得分0.8437（高分段），支持整体为AI生成；局部未测不影响整体结论。
- synthesis: None
- trace: `sft_data/base_compare60_20261208/autonomous_fast/batch1/traces/forensic_sft_session_20261208_111140_67476.json`

### 自主深判

- verdict/local/whole: Fake / Uncertain / Fake
- calls: ['probe', 'trufor', 'pim']；PIM=True；elapsed=69.03
- report: 工具状态：已测量 probe(E-433efd4317)、trufor(E-c87e99517a)、pim(E-b3c61e154d)；失败 无；未调用 无。 图像整体AI生成嫌疑高，支持Fake；局部未见明显编辑，但未测量，故局部为Uncertain。
- synthesis: 图像整体呈现AI生成特征，PROBE工具返回高分（0.8437，位于[0.8,1.0]高档），大幅增强整图AI生成嫌疑，足以支持整体Fake判定。局部工具trufor和pim未发现强局部编辑证据，trufor分数低于阈值，pim热图响应区域与原图内容重合但无具体编辑痕迹可解释，因此局部结论为Uncertain。整体结论基于PROBE的高分，局部工具测量不影响整体判断，故无需再调用。
- trace: `sft_data/deep60_probe_bands_20261207/batch1/traces/forensic_sft_session_20261207_160437_67476.json`

### 固定三专家深判

- verdict/local/whole: Fake / Not tampered / Fake
- calls: ['probe', 'trufor', 'pim']；PIM=True；elapsed=55.8
- report: 工具状态：已测量 probe(E-433efd4317)、trufor(E-c87e99517a)、pim(E-b3c61e154d)；失败 无；未调用 无。 The image is AI-generated based on the high PROBE score, but there is no evidence of local tampering.
- synthesis: The PROBE score is high and supports AI-generated origin, while the local evidence does not support local tampering. The overall verdict is Fake. The remaining uncertainty is that the PIM response is a candidate but does not support local Tampered because the original content is consistent with the image. The report is: The image is AI-generated based on the high PROBE score, but there is no evidence of local tampering.
- trace: `sft_data/base_compare60_20261208/fixed_deep/batch1/traces/forensic_sft_session_20261208_115003_67476.json`

## `autosplice__63067__edited`

- truth: Fake / Tampered
- PROBE 0.9419152736663818；TruFor 0.2783380150794983 (IoU 0.648441926345609)；PIM high 0.45032467532467535 (IoU 0.9627088882605913)

### 自主快判

- verdict/local/whole: Fake / None / None
- calls: ['probe']；PIM=False；elapsed=12.47
- report: 工具状态：已测量 probe(E-b7d4a53f99)；失败 无；未调用 trufor、pim。 整图AI生成概率高（0.94），支持整体为AI生成；局部未测不影响整体结论。
- synthesis: None
- trace: `sft_data/base_compare60_20261208/autonomous_fast/batch2/traces/forensic_sft_session_20261208_112505_63067_0.json`

### 自主深判

- verdict/local/whole: Fake / Uncertain / Fake
- calls: ['probe', 'trufor', 'pim']；PIM=True；elapsed=98.48
- report: 工具状态：已测量 probe(E-b7d4a53f99)、trufor(E-d1151586ed)、pim(E-0400bcf857)；失败 无；未调用 无。 图像整体呈现自然的摄影效果，但PROBE工具返回的原始分数0.9419位于[0.8,1.0]高档区间，大幅增强整图AI生成嫌疑，且高于0.5的官方分类阈值，因此支持整体为Fake的结论。尽管trufor和pim均已测量，但pim的高响应区域覆盖范围过大，且原图中无具体结构能解释该响应，因此无法确认是否存在局部编辑。
- synthesis: 图像整体呈现自然的摄影效果，但PROBE工具返回的原始分数0.9419位于[0.8,1.0]高档区间，大幅增强整图AI生成嫌疑，且高于0.5的官方分类阈值，因此支持整体为Fake的结论。尽管trufor和pim均已测量，但pim的高响应区域覆盖范围过大，且原图中无具体结构能解释该响应，因此无法确认是否存在局部编辑。PROBE的高分已足够支持整体Fake，因此无需再调用局部工具进行补充测量，因为局部工具的测量结果不会改变整体Fake的结论。
- trace: `sft_data/deep60_probe_bands_20261207/batch2/traces/forensic_sft_session_20261207_172750_63067_0.json`

### 固定三专家深判

- verdict/local/whole: Fake / Tampered / Fake
- calls: ['probe', 'trufor', 'pim']；PIM=True；elapsed=57.27
- report: 工具状态：已测量 probe(E-b7d4a53f99)、trufor(E-d1151586ed)、pim(E-0400bcf857)；失败 无；未调用 无。 整图由 AI 生成，局部存在编辑痕迹（主要由 PIM 支持）。
- synthesis: 整图真伪由 PROBE 判定为 AI 生成（0.9419，高分档），支持整体为 Fake。局部编辑由 PIM 独立支持：PIM 在头盔主体区域（[197,47,951,934]）检测到极高异常响应（0.9409），该响应覆盖整个头盔，足以支持局部 Tampered。TruFor 的响应虽在相近区域，但未提供同区重叠证据，因此局部编辑结论主要由 PIM 支持。因此，整体判定为 Fake，局部 Tampered，且高置信度。
- trace: `sft_data/base_compare60_20261208/fixed_deep/batch2/traces/forensic_sft_session_20261208_121922_63067_0.json`
