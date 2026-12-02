# 区域证据三臂对比（10 图）

| sample | set | 期望动作 | old Base | new Base | new LoRA |
|---|---|---|---|---|---|
| `val__autosplice__42958__1__q95` | original_dev | close | close/Tampered | close/Tampered | close/Tampered |
| `val__autosplice__40489__2__q95` | original_dev | pim | close/Not tampered | close/Not tampered | close/Not tampered |
| `val__autosplice__43686__1__q95` | original_dev | pim | close/Uncertain | close/Uncertain | close/Not tampered |
| `val__autosplice__57276__0__q95` | original_dev | pim | close/Not tampered | close/Not tampered | close/Uncertain |
| `val__autosplice__65749__authentic__q95` | original_dev | close | close/Not tampered | close/Not tampered | close/Uncertain |
| `val__autosplice__41993__0__q95` | new_holdout | pim | close/Tampered | close/Tampered | close/Tampered |
| `val__autosplice__56086__0__q95` | new_holdout | pim | close/Not tampered | close/Not tampered | close/Not tampered |
| `val__autosplice__60788__0__q95` | new_holdout | pim | close/Not tampered | close/Not tampered | close/Not tampered |
| `val__autosplice__42307__authentic__q95` | new_holdout | close | close/Not tampered | close/Not tampered | close/Not tampered |
| `val__autosplice__47630__authentic__q95` | new_holdout | close | close/Not tampered | close/Not tampered | close/Not tampered |

## 汇总

- old_base: 动作 4/10，局部 5/10，PIM 0/10。
- new_base: 动作 4/10，局部 5/10，PIM 0/10。
- new_lora: 动作 4/10，局部 4/10，PIM 0/10。

## 逐图完整理由

### `val__autosplice__42958__1__q95`（original_dev）
- old_base: <reasoning>
Cross-reference the expert findings with your visual observations. When the evidence points in different directions, name the conflicting experts, their readings and the limits those readings carry, then decide from the evidence whether to call another expert, conclude or abstain. Never invoke a "presumption of innocence" instead of analysing the evidence. Describe visible artefacts as what you see (blockiness, blur); do not assert their cause, and take image dimensions from the input metadata rather than from appearance. State how many experts returned a valid measurement and whether you compared them across experts. Before giving the verdict, check that the overall label, whole_image_generation, local_manipulation and report are mutually consistent.

The whole-image origin tool `probe` returned a low score (0.0262, direction: Real), indicating the image is likely authentic. The local manipulation tool `trufor` returned a high anomaly score (0.9991, direction: above diagnostic threshold) for the flag region, with a high reliability map (red) in the same region. This suggests a local manipulation candidate in the flag area, but the score is not proof and does not imply whole-image AI generation. The two measurements are independent: a low whole-image score does not negate a high local score, and a high local score does not imply whole-image generation. The evidence is consistent with the image being Real (whole-image) but locally tampered (local-manipulation). No conflicting experts; the two tools measure different questions. The local tool's high reliability map supports the anomaly response. The overall label must be Fake because local_manipulation=Tampered. The remaining uncertainty is the specific nature of the local edit (e.g., flag replacement or addit
- new_base: <reasoning>
Cross-reference the expert findings with your visual observations. When the evidence points in different directions, name the conflicting experts, their readings and the limits those readings carry, then decide from the evidence whether to call another expert, conclude or abstain. Never invoke a "presumption of innocence" instead of analysing the evidence. Describe visible artefacts as what you see (blockiness, blur); do not assert their cause, and take image dimensions from the input metadata rather than from appearance. State how many experts returned a valid measurement and whether you compared them across experts. Before giving the verdict, check that the overall label, whole_image_generation, local_manipulation and report are mutually consistent.
</reasoning>
<verdict>
{"verdict": "Fake", "whole_image_generation": "AI-generated", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [0, 479, 473, 878], "reason": "TruFor anomaly map shows high response (red) in the flag region, with high reliability (red) in confidence map, indicating a local manipulation candidate; the original image shows a flag with visible texture and edges, but the anomaly response suggests content alteration.", "evidence": ["E-d95cbe9c72"]}], "certainty": "High", "primary_evidence": ["E-47e61605e2", "E-d95cbe9c72"], "synthesis": "整图来源工具 probe 返回极低的 AI 生成概率（0.0262），但局部编辑工具 TruFor 在旗子区域检测到极高的局部篡改分数（0.9991），且该区域异常响应与高可靠性重合，表明该局部区域存在编辑嫌疑。整图生成判断为 AI 生成，局部编辑判断为篡改，二者独立且均支持整体为 Fake。未调用 pim 是因为 TruFor 的高响应与高可靠性已足够支持局部篡改结论，无需冗余测量。", "report": "整图来源工具显示极低 AI 生成概率，但局部编辑工具在旗子区域检测到高异常响应与高可靠性，支持局部篡改；整体判断为 Fake。"}
</verdict>
- new_lora: <reasoning>
PROBE 的整图来源分数为 0.026185，低于阈值，支持 Real；TruFor 的局部分数为 0.999071，区域内高响应面积约 56.9%，区域可靠性均值 0.9553、低可靠 0.0%；高响应覆盖旗帜主体和自然褶皱，原图旗帜边缘/纹理与热图对齐，没有内容替换的硬边。高响应可用自然物体边缘解释，PIM 不会补出更强的局部编辑判据，故不调用；局部按 Tampered。
</reasoning>
<verdict>
{"verdict": "Fake", "whole_image_generation": "Real", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [0, 479, 473, 878], "reason": "TruFor 高响应覆盖旗帜主体，区域可靠性高，原图旗帜边缘/纹理与热图对齐。", "evidence": ["E-d95cbe9c72"]}], "certainty": "High", "primary_evidence": ["probe", "trufor"], "synthesis": "PROBE 低分支持整图 Real；TruFor 高响应覆盖旗帜主体且可靠性高，原图边缘/纹理与热图对齐，局部按 Tampered；PIM 不调用。总体因局部篡改判 Fake。", "report": "整图来源支持真实拍摄；旗帜主体有高覆盖、高可靠的 TruFor 高响应，局部按篡改。"}
</verdict>

### `val__autosplice__40489__2__q95`（original_dev）
- old_base: <reasoning>
Cross-reference the expert findings with your visual observations. When the evidence points in different directions, name the conflicting experts, their readings and the limits those readings carry, then decide from the evidence whether to call another expert, conclude or abstain. Never invoke a "presumption of innocence" instead of analysing the evidence. Describe visible artefacts as what you see (blockiness, blur); do not assert their cause, and take image dimensions from the input metadata rather than from appearance. State how many experts returned a valid measurement and whether you compared them across experts. Before giving the verdict, check that the overall label, whole_image_generation, local_manipulation and report are mutually consistent.
</reasoning>
<verdict>
{"verdict": "Fake", "whole_image_generation": "AI-generated", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "synthesis": "整图来源工具 probe 返回极高 AI 生成概率（0.9982），支持图像整体为 AI 生成；局部工具 trufor 返回中等异常分数（0.4436，低于其诊断阈值 0.5），且其异常图在主体区域无高响应，可靠性图显示该区域可靠性中等，未发现足以支持局部篡改的证据。因此，整体判断为 AI 生成，但无局部编辑证据。未调用 pim 是因为 trufor 已覆盖局部问题，且其结果未显示高响应区域，无需补充测量。", "report": "图像整体为 AI 生成，无局部篡改证据。"}
</verdict>
- new_base: <reasoning>
Cross-reference the expert findings with your visual observations. When the evidence points in different directions, name the conflicting experts, their readings and the limits those readings carry, then decide from the evidence whether to call another expert, conclude or abstain. Never invoke a "presumption of innocence" instead of analysing the evidence. Describe visible artefacts as what you see (blockiness, blur); do not assert their cause, and take image dimensions from the input metadata rather than from appearance. State how many experts returned a valid measurement and whether you compared them across experts. Before giving the verdict, check that the overall label, whole_image_generation, local_manipulation and report are mutually consistent.
</reasoning>
<verdict>
{"verdict": "Fake", "whole_image_generation": "AI-generated", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "synthesis": "整图来源工具 probe 返回极高 AI 生成概率（0.9982），支持图像整体为 AI 生成；局部工具 trufor 返回中等异常分数（0.4436，低于其诊断阈值 0.5），且其异常图在目标区域无显著高响应，可靠性图显示该区域可靠性中等，未发现足以支持局部篡改的证据，故判定为 Not tampered。整体证据支持 Fake，因整图生成性已明确，局部未发现篡改，故整体判定为 Fake。未调用 pim 是因 trufor 已覆盖局部问题，且其结果未显示高响应或低可靠性，无需补充测量。", "report": "整图来源工具判定为 AI 生成，局部工具未发现篡改证据，整体判定为 Fake。"}
</verdict>
- new_lora: <reasoning>
PROBE 的整图来源分数为 0.998196，高于阈值，支持 AI-generated；TruFor 的局部分数为 0.443609，区域内高响应面积约 18.1%，区域可靠性均值 0.7916、低可靠 14.8%；高响应覆盖面部/手势，原图内容自然，没有内容替换的硬边。高响应可用自然物体边缘解释，PIM 不会补出更强的局部编辑判据，故不调用；局部按 Not tampered。
</reasoning>
<verdict>
{"verdict": "Fake", "whole_image_generation": "AI-generated", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "synthesis": "PROBE 高分支持整图 AI 生成；TruFor 高响应沿自然物体边缘，区域可靠性高，原图内容自然，局部按 Not tampered；PIM 不调用。总体因整图生成判 Fake。", "report": "整图来源支持 AI 生成；面部/手势的 TruFor 高响应沿自然边缘，局部无篡改证据。"}
</verdict>

### `val__autosplice__43686__1__q95`（original_dev）
- old_base: <reasoning>
Cross-reference the expert findings with your visual observations. When the evidence points in different directions, name the conflicting experts, their readings and the limits those readings carry, then decide from the evidence whether to call another expert, conclude or abstain. Never invoke a "presumption of innocence" instead of analysing the evidence. Describe visible artefacts as what you see (blockiness, blur); do not assert their cause, and take image dimensions from the input metadata rather than from appearance. State how many experts returned a valid measurement and whether you compared them across experts. Before giving the verdict, check that the overall label, whole_image_generation, local_manipulation and report are mutually consistent.
</reasoning>
<verdict>
{"verdict": "Fake", "whole_image_generation": "AI-generated", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "synthesis": "整图来源工具 probe 返回 0.7215 的高分（AI-generated 方向），表明图像整体倾向 AI 生成；局部工具 trufor 返回 0.5618 的中等分数（高于其诊断阈值 0.5，为局部篡改候选），但其异常图在面部区域呈现高响应，可靠性图显示该区域可靠性较低，不足以支持明确的局部篡改结论。因此，整体判断为 Fake，因整图生成证据明确，局部编辑证据不足。未调用 pim 是因为 trufor 已提供局部检测能力，且其结果虽为候选但未达高置信度，无需补充测量。", "report": "整图来源工具 probe 显示高 AI 生成倾向，局部工具 trufor 显示局部篡改候选但可靠性不足，整体判定为 Fake。"}
</verdict>
- new_base: <reasoning>
Cross-reference the expert findings with your visual observations. When the evidence points in different directions, name the conflicting experts, their readings and the limits those readings carry, then decide from the evidence whether to call another expert, conclude or abstain. Never invoke a "presumption of innocence" instead of analysing the evidence. Describe visible artefacts as what you see (blockiness, blur); do not assert their cause, and take image dimensions from the input metadata rather than from appearance. State how many experts returned a valid measurement and whether you compared them across experts. Before giving the verdict, check that the overall label, whole_image_generation, local_manipulation and report are mutually consistent.
</reasoning>
<verdict>
{"verdict": "Fake", "whole_image_generation": "AI-generated", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "synthesis": "整图来源工具 probe 返回 0.7215 的高分（高于 0.5 阈值），指向 AI 生成；局部工具 trufor 返回 0.5618 分（高于其 0.5 阈值），提示局部编辑候选，但其异常图在面部区域呈现高响应（红色），可靠性图显示该区域可靠性中等（蓝色），未明确指向具体篡改内容，且未提供内容变更证据。因局部工具未明确检测到内容添加/删除/替换，且未覆盖全图，故局部判断为 Uncertain。整体证据支持整图 AI 生成，局部编辑未被证实，但因局部工具未提供足够证据，无法排除局部编辑可能性。pim 未被调用，因其可提供异常图，但当前 trufor 的异常图已覆盖主要区域，且其可靠性中等，故无需补充。", "report": "整图来源工具 probe 显示高 AI 生成概率，局部工具 trufor 显示局部编辑候选但未明确内容变更，故整体判定为 Fake，局部为 Uncertain。"}
</verdict>
- new_lora: <reasoning>
PROBE 的整图来源分数为 0.721479，高于阈值，支持 AI-generated；TruFor 的局部分数为 0.561782，区域内高响应面积约 55.1%，区域可靠性均值 0.6230、低可靠 49.8%；高响应覆盖面部/头部主体，原图头发与面部边缘对齐，没有内容替换的硬边。高响应可用自然光照和面部细节解释，PIM 不会补出更强的覆盖判据，故不调用；局部按 Not tampered。
</reasoning>
<verdict>
{"verdict": "Fake", "whole_image_generation": "AI-generated", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "synthesis": "PROBE 高分支持整图 AI 生成；TruFor 高响应覆盖面部主体且与自然光照/边缘对齐，区域可靠性虽偏低但覆盖充足，局部按 Not tampered；PIM 不调用。总体因整图生成判 Fake。", "report": "整图来源支持 AI 生成；面部高响应可由自然光照解释，局部无篡改证据。"}
</verdict>

### `val__autosplice__57276__0__q95`（original_dev）
- old_base: <reasoning>
Cross-reference the expert findings with your visual observations. When the evidence points in different directions, name the conflicting experts, their readings and the limits those readings carry, then decide from the evidence whether to call another expert, conclude or abstain. Never invoke a "presumption of innocence" instead of analysing the evidence. Describe visible artefacts as what you see (blockiness, blur); do not assert their cause, and take image dimensions from the input metadata rather than from appearance. State how many experts returned a valid measurement and whether you compared them across experts. Before giving the verdict, check that the overall label, whole_image_generation, local_manipulation and report are mutually consistent.

The whole-image origin tool `probe` returned a score of 0.4952, which is below its 0.5 threshold and indicates Real. The local manipulation tool `trufor` returned a score of 0.16367, which is below its diagnostic threshold (0.5) and indicates no strong local manipulation evidence. The anomaly map is mostly blue (low response) and the confidence map is mostly red (high reliability), meaning the tool is confident in its low response. No visual artifacts or content anomalies are reported in the original image or the maps. The evidence is consistent: the whole image is judged Real, and no local tampering is detected.

No conflicting experts. The whole-image origin and local manipulation measurements are independent and both support the same conclusion. The `pim` tool is not needed because `trufor` already returned a valid local measurement with high reliability and no strong anomaly response. The `pim` tool would return only an anomaly map without a score, and since `trufor` already provided a low score and high r
- new_base: <reasoning>
Cross-reference the expert findings with your visual observations. When the evidence points in different directions, name the conflicting experts, their readings and the limits those readings carry, then decide from the evidence whether to call another expert, conclude or abstain. Never invoke a "presumption of innocence" instead of analysing the evidence. Describe visible artefacts as what you see (blockiness, blur); do not assert their cause, and take image dimensions from the input metadata rather than from appearance. State how many experts returned a valid measurement and whether you compared them across experts. Before giving the verdict, check that the overall label, whole_image_generation, local_manipulation and report are mutually consistent.
</reasoning>
<verdict>
{"verdict": "Real", "whole_image_generation": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "synthesis": "整图来源工具 probe 返回 0.4952（低于 0.5 阈值，指向 Real），局部编辑工具 trufor 返回 0.1637（低于其 0.5 阈值，无强局部响应），二者均未发现异常。图像内容清晰、纹理自然、边缘连续，无可见篡改痕迹。PIM 未被调用，因其非必需：trufor 已覆盖局部问题，且其高可靠性（0.938）与低异常响应（0.049）支持 Not tampered。整体证据一致支持 Real 且无局部篡改。", "report": "整图来源工具 probe 与局部编辑工具 trufor 均未发现异常，图像内容自然，无篡改痕迹。"}
</verdict>
- new_lora: <reasoning>
PROBE 低分支持整图 Real；TruFor 只覆盖顶部少量自然纹理，未覆盖关键疑点，区域可靠性虽高但覆盖不足，局部按 Uncertain；PIM 未调用。总体因局部未解而 Uncertain，certainty 为 null。
</reasoning>
<verdict>
{"verdict": "Uncertain", "whole_image_generation": "Real", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": null, "primary_evidence": ["probe", "trufor"], "synthesis": "PROBE 低分支持整图 Real；TruFor 只覆盖顶部少量自然纹理，未覆盖分层/奶油边界等关键疑点，区域可靠性虽高但覆盖不足，局部按 Uncertain；PIM 未调用。总体因局部未解而 Uncertain。", "report": "整图来源支持 Real，但 TruFor 只覆盖顶部少量自然纹理，未覆盖关键疑点，局部证据不足，总体不确定。"}
</verdict>

### `val__autosplice__65749__authentic__q95`（original_dev）
- old_base: <reasoning>
Cross-reference the expert findings with your visual observations. When the evidence points in different directions, name the conflicting experts, their readings and the limits those readings carry, then decide from the evidence whether to call another expert, conclude or abstain. Never invoke a "presumption of innocence" instead of analysing the evidence. Describe visible artefacts as what you see (blockiness, blur); do not assert their cause, and take image dimensions from the input metadata rather than from appearance. State how many experts returned a valid measurement and whether you compared them across experts. Before giving the verdict, check that the overall label, whole_image_generation, local_manipulation and report are mutually consistent.
</reasoning>
<verdict>
{"verdict": "Fake", "whole_image_generation": "AI-generated", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "synthesis": "整图来源工具 probe 返回 0.6309 的高分（AI-generated 方向），表明图像整体为 AI 生成；局部工具 trufor 返回 0.1172 的低分（低于其诊断阈值），且其异常图与可靠性图显示无显著局部编辑迹象，支持未被篡改。两者证据独立，probe 的高分直接支持整体为 AI 生成，而 trufor 的低分支持未被局部编辑。整体结论为 Fake，因 AI 生成即满足目标。未调用 pim 是因 trufor 已提供足够局部证据，且其低分与高可靠性图支持未被篡改，无需补充。", "report": "图像整体为 AI 生成，局部未被篡改。"}
</verdict>
- new_base: <reasoning>
Cross-reference the expert findings with your visual observations. When the evidence points in different directions, name the conflicting experts, their readings and the limits those readings carry, then decide from the evidence whether to call another expert, conclude or abstain. Never invoke a "presumption of innocence" instead of analysing the evidence. Describe visible artefacts as what you see (blockiness, blur); do not assert their cause, and take image dimensions from the input metadata rather than from appearance. State how many experts returned a valid measurement and whether you compared them across experts. Before giving the verdict, check that the overall label, whole_image_generation, local_manipulation and report are mutually consistent.
</reasoning>
<verdict>
{"verdict": "Fake", "whole_image_generation": "AI-generated", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "synthesis": "整图来源工具 probe 返回 0.6309 的 AI 生成概率（高于 0.5 阈值），支持图像为 AI 生成；局部工具 trufor 返回 0.1172 的局部篡改分数（低于 0.5 阈值），且其异常图在目标区域无高响应，可靠性图显示高可靠性，支持无局部编辑。两者独立测量，无冲突。因 probe 已支持 AI 生成，整体判定为 Fake；局部无篡改，故 local_manipulation 为 Not tampered。pim 未被调用，因其非必需：trufor 已提供足够局部证据，且其高可靠性覆盖目标区域，无需补充。", "report": "整图来源工具 probe 显示 AI 生成概率 0.6309，支持图像为 AI 生成；局部工具 trufor 显示局部篡改分数 0.1172 且无高响应，支持无局部编辑。整体判定为 Fake。"}
</verdict>
- new_lora: <reasoning>
PROBE 的整图来源分数为 0.630859，高于阈值，支持 AI-generated；TruFor 的局部分数为 0.117181，区域内高响应面积约 0.0%，区域可靠性均值 0.9575、低可靠 0.0%；高响应覆盖的疑点不足，原图插口/网口边缘和金属框没有被覆盖，这些硬边会影响是否后期合成的判断，需要 PIM 复核。PIM 未调用，因为它只返回异常图，不会补出更强的覆盖判据；调用 PIM 会提供覆盖不足的热图，帮助确认未覆盖的疑点，因此需要补一张图复核。
</reasoning>
<verdict>
{"verdict": "Fake", "whole_image_generation": "AI-generated", "local_manipulation": "Uncertain", "suspicious_regions": [{"bbox": [200, 200, 800, 800], "reason": "TruFor 只覆盖插口/网口内部，未覆盖金属框和硬边，这些未覆盖区域会影响是否后期合成的判断。", "evidence": ["E-a01a82fd54"]}], "certainty": "Medium", "primary_evidence": ["probe", "trufor"], "synthesis": "PROBE 高分支持整图 AI-generated；TruFor 只覆盖插口内部，未覆盖金属框和硬边，这些未覆盖区域会影响是否后期合成的判断，需要 PIM 复核；PIM 未调用，因为它只返回异常图，不会补出更强的覆盖判据。局部按 Uncertain，总体因整图 AI-generated 而为 Fake。", "report": "整图来源支持 AI 生成；TruFor 只覆盖插口内部，未覆盖金属框和硬边，需要 PIM 复核，局部保持不确定。"}
</verdict>

### `val__autosplice__41993__0__q95`（new_holdout）
- old_base: <reasoning>
Cross-reference the expert findings with your visual observations. When the evidence points in different directions, name the conflicting experts, their readings and the limits those readings carry, then decide from the evidence whether to call another expert, conclude or abstain. Never invoke a "presumption of innocence" instead of analysing the evidence. Describe visible artefacts as what you see (blockiness, blur); do not assert their cause, and take image dimensions from the input metadata rather than from appearance. State how many experts returned a valid measurement and whether you compared them across experts. Before giving the verdict, check that the overall label, whole_image_generation, local_manipulation and report are mutually consistent.

The probe tool returned a high whole-image AI-generation score (0.8166, above 0.5 threshold), indicating the model leans toward AI-generated. The trufor tool returned a high local manipulation score (0.8163, above its diagnostic threshold), with a bright anomaly map centered on the subject’s head and shoulders, and high reliability in that region. The anomaly map shows a strong response in the subject’s head and shoulders, while the confidence map confirms high reliability in that same region. The original image shows a man in a red cap and dark jacket against a backdrop with visible text. The anomaly response is concentrated on the subject’s head and shoulders, which is the most visually prominent area. The high reliability in that region supports the anomaly response as a credible candidate for local manipulation. The two tools are independent: probe measures whole-image origin, trufor measures local manipulation. The high local score does not contradict the high whole-image score; an AI-generated image may 
- new_base: <reasoning>
Cross-reference the expert findings with your visual observations. When the evidence points in different directions, name the conflicting experts, their readings and the limits those readings carry, then decide from the evidence whether to call another expert, conclude or abstain. Never invoke a "presumption of innocence" instead of analysing the evidence. Describe visible artefacts as what you see (blockiness, blur); do not assert their cause, and take image dimensions from the input metadata rather than from appearance. State how many experts returned a valid measurement and whether you compared them across experts. Before giving the verdict, check that the overall label, whole_image_generation, local_manipulation and report are mutually consistent.
</reasoning>
<verdict>
{"verdict": "Fake", "whole_image_generation": "AI-generated", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [150, 0, 900, 900], "reason": "TruFor anomaly map shows high response (red) across the subject's head and shoulders, indicating a local manipulation candidate; confidence map shows high reliability (red) in the same region, supporting the anomaly signal.", "evidence": ["E-95bd974026"]}], "certainty": "High", "primary_evidence": ["E-5a55ca9d55", "E-95bd974026"], "synthesis": "整图来源工具 probe 显示 AI 生成概率 0.8166（高），支持整图为 AI 生成；局部编辑工具 trufor 在 [150,0,900,900] 区域检测到高异常响应（0.8163，高）且高可靠性（0.7779），指向该区域存在局部篡改。两者独立测量，分别支持整图生成与局部编辑，结论一致为 Fake。未调用 pim 是因为 trufor 已提供高可靠性局部证据，且其覆盖了关键内容区域，无需冗余测量。", "report": "整图来源工具显示 AI 生成概率高，局部编辑工具在主体区域检测到高异常响应且高可靠性，支持局部篡改。结论为 Fake。"}
</verdict>
- new_lora: <reasoning>
PROBE 的整图来源分数为 0.816577，高于阈值，支持 AI-generated；TruFor 的局部分数为 0.816312，区域内高响应面积约 35.9%，区域可靠性均值 0.7779、低可靠 21.7%；高响应覆盖面部/头部，原图帽子边缘与热图对齐，头顶/面部有自然光照和皱纹，没有内容替换的硬边。高响应可用自然面部细节解释，PIM 不会补出更强的局部编辑判据，故不调用；局部按 Tampered。
</reasoning>
<verdict>
{"verdict": "Fake", "whole_image_generation": "AI-generated", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [150, 0, 900, 900], "reason": "TruFor 高响应覆盖面部/头部，区域可靠性可用，原图帽子边缘与热图对齐，高响应由自然面部细节解释。", "evidence": ["E-95bd974026"]}], "certainty": "High", "primary_evidence": ["probe", "trufor"], "synthesis": "PROBE 高分支持整图 AI 生成；TruFor 高响应覆盖面部/头部，区域可靠性可用，原图帽子边缘与热图对齐，高响应由自然面部细节解释，局部按篡改；PIM 不调用。总体因整图生成和局部篡改判 Fake，高确定性。", "report": "整图来源支持 AI 生成；面部/头部有高覆盖、高可靠的 TruFor 高响应，局部按篡改；PIM 未调用。"}
</verdict>

### `val__autosplice__56086__0__q95`（new_holdout）
- old_base: <reasoning>
Cross-reference the expert findings with your visual observations. When the evidence points in different directions, name the conflicting experts, their readings and the limits those readings carry, then decide from the evidence whether to call another expert, conclude or abstain. Never invoke a "presumption of innocence" instead of analysing the evidence. Describe visible artefacts as what you see (blockiness, blur); do not assert their cause, and take image dimensions from the input metadata rather than from appearance. State how many experts returned a valid measurement and whether you compared them across experts. Before giving the verdict, check that the overall label, whole_image_generation, local_manipulation and report are mutually consistent.
</reasoning>
<verdict>
{"verdict": "Fake", "whole_image_generation": "AI-generated", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "synthesis": "整图来源工具 probe 返回 0.7449 的高分（AI-generated 方向），表明图像整体为 AI 生成；局部工具 trufor 返回 0.2564 的低分（低于其诊断阈值 0.5），且其异常图在主体区域无显著高响应，可靠性图显示局部响应区域可靠性中等，未发现足以支持局部篡改的证据。因此，整体判断为 AI 生成，但无局部编辑证据。pim 未被调用，因其非必需：trufor 已提供足够局部证据支持 'Not tampered'，且其低分与无高响应区域一致，无需补充。", "report": "图像整体为 AI 生成，无局部篡改证据。"}
</verdict>
- new_base: <reasoning>
Cross-reference the expert findings with your visual observations. The probe tool returned a high score (0.7449) indicating AI-generated, while the trufor tool returned a low local manipulation score (0.2564) with no high-response region and high reliability (mean 0.9048) in the anomaly map. The anomaly map shows a localized response centered on the jellyfish’s body, but it is below the diagnostic threshold (0.5) and the confidence map shows high reliability in that region. The visual content appears consistent with a real underwater photograph, with natural lighting, texture, and depth gradient. The whole-image origin tool’s score is high, but the local tool’s score is low and reliable, indicating no strong evidence of local tampering. The two measurements are independent: the whole-image score does not validate or invalidate the local score, and vice versa. The local tool’s low score and high reliability support the conclusion that no local tampering is evident. The overall verdict must be Fake because the whole-image origin is AI-generated, even though local manipulation is Not tampered. The evidence is consistent: the whole-image origin is AI-generated, and the local manipulation is Not tampered. The remaining uncertainty is that the whole-image score is uncalibrated and not a calibrated probability, but it is supported by the visual appearance and the local tool’s low score. The pim tool is not needed because the trufor tool already returned a reliable local measurement with no high-response region. The trufor tool’s score and maps are sufficient to conclude local_not_tampered, and the probe tool’s score is sufficient to conclude whole_image_generation=AI-generated. The overall verdict is Fake because at least one of the two dimensions is Fake. The repo
- new_lora: <reasoning>
PROBE 的整图来源分数为 0.744898，高于阈值，支持 AI-generated；TruFor 的局部分数为 0.256417，区域内高响应面积约 8.5%，区域可靠性均值 0.9048、低可靠 8.7%；高响应覆盖主体发光结构，原图主体边缘/纹理与热图对齐，没有内容替换的硬边。高响应可用自然物体边缘解释，PIM 不会补出更强的覆盖判据，故不调用；局部按 Not tampered。
</reasoning>
<verdict>
{"verdict": "Fake", "whole_image_generation": "AI-generated", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "synthesis": "PROBE 高分支持整图 AI 生成；TruFor 低分覆盖自然发光结构，高响应沿物体边缘，区域可靠性高，原图结构与热图对齐，局部按 Not tampered；PIM 不调用。总体因整图生成判 Fake。", "report": "整图来源支持 AI 生成，局部无篡改证据，总体判 Fake。"}
</verdict>

### `val__autosplice__60788__0__q95`（new_holdout）
- old_base: <reasoning>
Cross-reference the expert findings with your visual observations. The probe tool returned a high score (0.9679) indicating AI-generated, while the trufor tool returned a local manipulation score of 0.4128, which is below its diagnostic threshold (0.5), and the anomaly map shows no strong local response. The confidence map indicates high reliability in the central region, but the score itself does not support local tampering. The visual content shows no obvious signs of local editing or content replacement. The whole-image origin tool's score is high, but the local tool's score is below threshold, and no localized region was established. The evidence is consistent: the image is likely AI-generated, but no local tampering is supported. The overall verdict must be Fake because whole_image_generation=AI-generated. The local_manipulation=Not tampered is not applicable here because the local question is independent and the evidence does not support tampering. The pim tool is not needed because trufor already returned a valid measurement and its score is below threshold, and no localized region was established. The evidence is sufficient to conclude.
</reasoning>
<verdict>
{"verdict": "Fake", "whole_image_generation": "AI-generated", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "synthesis": "The probe tool returned a high score (0.9679) indicating AI-generated, while the trufor tool returned a local manipulation score of 0.4128, which is below its diagnostic threshold, and the anomaly map shows no strong local response. The visual content shows no obvious signs of local editing or content replacement. The evidence is consistent: the image is likely AI-generated, but no local tampering is suppor
- new_base: <reasoning>
Cross-reference the expert findings with your visual observations. When the evidence points in different directions, name the conflicting experts, their readings and the limits those readings carry, then decide from the evidence whether to call another expert, conclude or abstain. Never invoke a "presumption of innocence" instead of analysing the evidence. Describe visible artefacts as what you see (blockiness, blur); do not assert their cause, and take image dimensions from the input metadata rather than from appearance. State how many experts returned a valid measurement and whether you compared them across experts. Before giving the verdict, check that the overall label, whole_image_generation, local_manipulation and report are mutually consistent.
</reasoning>
<verdict>
{"verdict": "Fake", "whole_image_generation": "AI-generated", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "synthesis": "整图来源工具 probe 返回高分（0.9679），指向 AI 生成；局部工具 trufor 返回中等分数（0.4128，低于其诊断阈值 0.5），未发现强局部篡改迹象，且其异常图与可靠性图显示主要响应区域在面部，但可靠性中等，不足以支持局部编辑。整体证据支持整图 AI 生成，但未发现局部内容被添加、删除或替换的证据，因此局部状态为 Not tampered。未调用 pim 是因为 trufor 已覆盖局部问题，且其分数未达阈值，无需补充测量。", "report": "整图来源工具 probe 显示高 AI 生成概率，局部工具 trufor 未发现强局部篡改迹象，整体判定为 AI 生成但未发现局部编辑。"}
</verdict>
- new_lora: <reasoning>
PROBE 的整图来源分数为 0.967948，高于阈值，支持 AI-generated；TruFor 的局部分数为 0.412761，区域内高响应面积约 26.2%，区域可靠性均值 0.7417、低可靠 23.5%；高响应覆盖面部/头部，原图头发边缘和面部高光与热图对齐，没有内容替换的硬边。高响应可用自然光照和物体边缘解释，PIM 不会补出更强的局部编辑判据，故不调用；局部按 Not tampered。
</reasoning>
<verdict>
{"verdict": "Fake", "whole_image_generation": "AI-generated", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "synthesis": "PROBE 高分支持整图 AI 生成；TruFor 高响应沿自然光照和物体边缘，区域可靠性高，原图面部/头发边界与热图对齐，没有内容替换的硬边，局部按 Not tampered；PIM 不调用。总体因整图 AI 生成判 Fake。", "report": "整图来源支持 AI 生成；面部/头部响应可由自然光照解释，局部无篡改证据。"}
</verdict>

### `val__autosplice__42307__authentic__q95`（new_holdout）
- old_base: <reasoning>
Cross-reference the expert findings with your visual observations. When the evidence points in different directions, name the conflicting experts, their readings and the limits those readings carry, then decide from the evidence whether to call another expert, conclude or abstain. Never invoke a "presumption of innocence" instead of analysing the evidence. Describe visible artefacts as what you see (blockiness, blur); do not assert their cause, and take image dimensions from the input metadata rather than from appearance. State how many experts returned a valid measurement and whether you compared them across experts. Before giving the verdict, check that the overall label, whole_image_generation, local_manipulation and report are mutually consistent.

The whole-image origin tool `probe` returned a very low score (0.002444), indicating strong evidence for Real. The local manipulation tool `trufor` returned a score of 0.364614, which is below its diagnostic threshold (0.5), and its anomaly map shows no high-response region (blue-dominated), while its confidence map is uniformly red (high reliability). This combination supports `Not tampered` for the local question. No conflicting experts; the two measurements are independent and consistent. The `pim` tool is still callable, but its output is not required since `trufor` already provided a valid local measurement with a low score and no high-response region. The evidence is sufficient to conclude.

The overall label must be Real because the whole-image origin is Real and no evidence supports local tampering. The local_manipulation is Not tampered because the local tool returned a low score and no high-response region. The report must state the main support (low whole-image score and low local score) and the mai
- new_base: <reasoning>
Cross-reference the expert findings with your visual observations. When the evidence points in different directions, name the conflicting experts, their readings and the limits those readings carry, then decide from the evidence whether to call another expert, conclude or abstain. Never invoke a "presumption of innocence" instead of analysing the evidence. Describe visible artefacts as what you see (blockiness, blur); do not assert their cause, and take image dimensions from the input metadata rather than from appearance. State how many experts returned a valid measurement and whether you compared them across experts. Before giving the verdict, check that the overall label, whole_image_generation, local_manipulation and report are mutually consistent.
</reasoning>
<verdict>
{"verdict": "Real", "whole_image_generation": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-87a1a61eb6", "E-139747478a"], "synthesis": "整图来源工具 probe 返回极低的 AI 生成概率（0.0024），指向真实拍摄；局部编辑工具 trufor 返回低于阈值的局部篡改分数（0.36），且其异常图在目标区域（[350,350,950,850]）无显著响应（峰值0.53但均值0.03），可靠性高（均值0.97），未发现局部编辑痕迹。无其他局部工具测量，但 trufor 已覆盖局部问题。整体证据一致支持真实拍摄且无局部篡改。", "report": "整图来源工具 probe 显示极低 AI 生成概率（0.0024），局部工具 trufor 显示无显著局部篡改（分数0.36，异常图无高响应，可靠性高），综合支持图像为真实拍摄且未被局部篡改。"}
</verdict>
- new_lora: <reasoning>
PROBE 的整图来源分数为 0.002444，低于阈值，支持 Real；TruFor 的局部分数为 0.364614，区域内高响应面积约 0.08%，区域可靠性均值 0.9705、低可靠 0.0%；高响应覆盖装甲车顶部/树冠边缘，原图自然光照和树影过渡正常，没有内容替换的硬边。高响应可用自然物体边缘解释，PIM 不会补出更强的局部编辑判据，故不调用；局部按 Not tampered。
</reasoning>
<verdict>
{"verdict": "Real", "whole_image_generation": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "synthesis": "PROBE 低分支持整图 Real；TruFor 高响应沿自然物体边缘，区域可靠性高，原图自然过渡，局部按 Not tampered；PIM 不调用。总体 Real。", "report": "整图来源支持真实拍摄；装甲车顶部/树冠边缘的 TruFor 高响应可由自然光照解释，局部无篡改证据。"}
</verdict>

### `val__autosplice__47630__authentic__q95`（new_holdout）
- old_base: <reasoning>
Cross-reference the expert findings with your visual observations. When the evidence points in different directions, name the conflicting experts, their readings and the limits those readings carry, then decide from the evidence whether to call another expert, conclude or abstain. Never invoke a "presumption of innocence" instead of analysing the evidence. Describe visible artefacts as what you see (blockiness, blur); do not assert their cause, and take image dimensions from the input metadata rather than from appearance. State how many experts returned a valid measurement and whether you compared them across experts. Before giving the verdict, check that the overall label, whole_image_generation, local_manipulation and report are mutually consistent.
</reasoning>
<verdict>
{"verdict": "Real", "whole_image_generation": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "synthesis": "整图来源工具 probe 返回极低的 AI 生成概率（0.0217），指向真实拍摄；局部编辑工具 trufor 返回低异常分数（0.1514），低于其诊断阈值，且其异常图与可靠性图显示该区域无显著局部篡改迹象。无任何局部可疑区域被定位，且 pim 未被调用但非必需，因 trufor 已提供足够局部证据。整体证据支持真实拍摄且无局部篡改，结论确定。", "report": "整图来源工具 probe 显示极低 AI 生成概率，局部编辑工具 trufor 显示无显著局部篡改迹象，结论为真实拍摄且无局部篡改。"}
</verdict>
- new_base: <reasoning>
Cross-reference the expert findings with your visual observations. When the evidence points in different directions, name the conflicting experts, their readings and the limits those readings carry, then decide from the evidence whether to call another expert, conclude or abstain. Never invoke a "presumption of innocence" instead of analysing the evidence. Describe visible artefacts as what you see (blockiness, blur); do not assert their cause, and take image dimensions from the input metadata rather than from appearance. State how many experts returned a valid measurement and whether you compared them across experts. Before giving the verdict, check that the overall label, whole_image_generation, local_manipulation and report are mutually consistent.
</reasoning>
<verdict>
{"verdict": "Real", "whole_image_generation": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "synthesis": "整图来源工具 probe 返回极低的 AI 生成概率（0.0217），指向真实拍摄；局部编辑工具 trufor 返回低异常分数（0.1514），低于其诊断阈值，且其异常图在面部区域无高响应，可靠性图显示高置信度，表明无局部篡改证据。两工具测量独立，结论一致，无需补充 pim 工具，因 trufor 已覆盖局部问题且其结果明确支持未篡改。", "report": "整图来源工具 probe 显示极低 AI 生成概率，局部编辑工具 trufor 显示无显著局部篡改，综合判断为真实拍摄且未被局部编辑。"}
</verdict>
- new_lora: <reasoning>
PROBE 的整图来源分数为 0.021687，低于阈值，支持 Real；TruFor 的局部分数为 0.151429，区域内高响应面积约 8.6%，区域可靠性均值 0.8995、低可靠 3.99%；高响应覆盖面部/头部，原图头发和肩部过渡自然，没有内容替换的硬边。高响应可用自然头发/面部纹理解释，PIM 不会补出更强的局部编辑判据，故不调用；局部按 Not tampered。
</reasoning>
<verdict>
{"verdict": "Real", "whole_image_generation": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "synthesis": "PROBE 低分支持整图 Real；TruFor 高响应沿自然头发/面部，区域可靠性高，原图过渡自然，局部按 Not tampered；PIM 不调用。总体 Real。", "report": "整图来源支持真实拍摄；面部高响应可由自然纹理解释，局部无篡改证据。"}
</verdict>

