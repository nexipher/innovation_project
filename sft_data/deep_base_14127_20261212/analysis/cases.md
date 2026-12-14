# §14.127 逐图变化与关键案例

## 相对 main

### genimage__Midjourney__303_midjourney_198__q95
- 真值：Fake / Not tampered
- main：Fake / Not tampered，调用 3，IoU None
- 127：Fake / Uncertain，调用 3，IoU None，顺序 ['probe', 'trufor', 'pim']
- 127 report：工具状态：已测量 probe(E-9cd887aa4a)、trufor(E-80611cdedd)、pim(E-e76dc8cfdf)；失败 无；未调用 无。 图像整体呈现自然生态摄影特征，但 PROBE 工具返回的原始分数 0.999782 属于 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部编辑方面，trufor 和 pim 均返回候选，但 trufor 的 c1 响应区域无明显结构可解释，pim 的 c4 响应区域与原图自然结构吻合，无明显编辑痕迹，且两工具响应区域无重叠，无法确认局部编辑。因此，局部编辑状态为 Uncertain，但此不确定性不影响整体 Fake 判定。
- 127 raw final：<reasoning>
PROBE 工具返回的原始分数为 0.999782，位于 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现良好（AUROC 0.986），且其方向明确为“higher_is_fake”。尽管图像在视觉上呈现自然生态摄影特征，但 PROBE 的高分表明其整体生成嫌疑极强，需结合局部编辑判断。

局部编辑方面，已调用 trufor 和 pim 两位局部工具。trufor 返回的候选 c1（bbox [523, 501, 601, 564]）位于甲虫腹部下方，其响应中等、可靠性很低，但该区域在原图中无明显结构可解释。pim 返回的候选 c4（bbox [75, 275, 601, 575]）覆盖甲虫主体及花序中部，响应中等，占全图 6.1%，其位置与原图中甲虫和花序的自然结构吻合，无明显编辑痕迹。两位工具的响应区域无重叠，且 pim 无可靠性图，无法确认其响应是否由局部编辑引起。因此，局部编辑证据不足，无法支持 Tampered。

在 PROBE 高分支持整体 Fake 的前提下，局部编辑状态为 Uncertain，但此不确定性不影响整体 Fake 判定。PROBE 的高分已足够支持整体 Fake，无需其他工具补充。

交叉工具比较：PROBE、trufor 和 pim 均有效测量，但 trufor 和 pim 的局部证据不足以支持 Tampered，因此局部结论为 Uncertain。PROBE 的高分已足够支持整体 Fake，无需其他工具补充。

剩余不确定性：局部编辑状态为 Uncertain，但 PROBE 的高分已足够支持整体 Fake，局部编辑的存在与否不影响整体结论。若后续调用局部工具，其结果可能提供更精确的局部信息，但不会改变整体 Fake 的判定。

</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-9cd887aa4a", "E-80611cdedd", "E-e76dc8cfdf"], "synthesis": "图像整体呈现自然生态摄影特征，但 PROBE 工具返回的原始分数 0.999782 属于 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部编辑方面，trufor 和 pim 均返回候选，但 trufor 的 c1 响应区域无明显结构可解释，pim 的 c4 响应区域与原图自然结构吻合，无明显编辑痕迹，且两工具响应区域无重叠，无法确认局部编辑。因此，局部编辑状态为 Uncertain，但此不确定性不影响整体 Fake 判定。PROBE 的高分已足够支持整体 Fake，无需其他工具补充。", "report": "图像整体呈现自然生态摄影特征，但 PROBE 工具返回的原始分数 0.999782 属于 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部编辑方面，trufor 和 pim 均返回候选，但 trufor 的 c1 响应区域无明显结构可解释，pim 的 c4 响应区域与原图自然结构吻合，无明显编辑痕迹，且两工具响应区域无重叠，无法确认局部编辑。因此，局部编辑状态为 Uncertain，但此不确定性不影响整体 Fake 判定。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-9cd887aa4a", "status": "measured", "raw_metric": 0.999782, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-80611cdedd", "status": "measured", "raw_metric": 0.022721, "map_stats": {"anomaly_peak": 0.9113143682479858, "anomaly_peak_normalized_1000": [572, 522], "high_response_fraction": 0.0032949447631835938, "confidence_mean": 0.9899302790781892, "low_confidence_fraction": 0.006894111633300781}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [523, 501, 601, 564], "sources": ["trufor"], "mean_response": 0.678299, "reliability": 0.111399, "area_fraction": 0.002661}, {"candidate_id": "c2", "bbox_normalized_1000": [139, 384, 160, 427], "sources": ["trufor"], "mean_response": 0.637486, "reliability": 0.158875, "area_fraction": 0.000466}, {"candidate_id": "c3", "bbox_normalized_1000": [169, 418, 187, 433], "sources": ["trufor"], "mean_response": 0.542827, "reliability": 0.299011, "area_fraction": 9.1e-05}]}, {"tool": "pim", "evidence_id": "E-e76dc8cfdf", "status": "measured", "raw_metric": null, "map_stats": {"anomaly_peak": 0.9686274528503418, "anomaly_peak_normalized_1000": [510, 519], "high_response_fraction": 0.06458663940429688}, "candidates": [{"candidate_id": "c4", "bbox_normalized_1000": [75, 275, 601, 575], "sources": ["pim"], "mean_response": 0.748958, "reliability": null, "area_fraction": 0.061391}, {"candidate_id": "c1", "bbox_normalized_1000": [523, 501, 601, 564], "sources": ["trufor"], "mean_response": 0.678299, "reliability": 0.111399, "area_fraction": 0.002661}, {"candidate_id": "c5", "bbox_normalized_1000": [518, 692, 609, 731], "sources": ["pim"], "mean_response": 0.548826, "reliability": null, "area_fraction": 0.002513}]}]

### genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95
- 真值：Fake / Not tampered
- main：Uncertain / Uncertain，调用 3，IoU None
- 127：Fake / Tampered，调用 3，IoU None，顺序 ['probe', 'trufor', 'pim']
- 127 report：工具状态：已测量 probe(E-cfa59f182f)、trufor(E-828e0e3a11)、pim(E-9663997160)；失败 无；未调用 无。 图像整体呈现高度合成感，缺乏真实金属纹理和自然阴影过渡，PROBE 分数为 0.513234（中间区间），仅提供弱方向信号，不足以支持整体 Fake。trufor 分数为 0.141425（低档），远低于其诊断阈值，表明无强局部编辑响应。pim 返回的局部异常热图显示，高响应区域位于图像中部（bbox [203, 59, 820, 1000]），响应值 0.8376（区域响应明显），占全图 16.4%，且无任何可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区的位置和形状，因此支持局部 Tampered。因此，整体真伪判断为 Fake，局部编辑状态为 Tampered。
- 127 raw final：<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [203, 59, 820, 1000], "reason": "PIM 返回的高响应区域与图像主体完全重合，响应值 0.8376（区域响应明显），占全图 16.4%，且无任何可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区的位置和形状，因此支持局部 Tampered。", "evidence": ["E-9663997160"]}], "certainty": "High", "primary_evidence": ["E-cfa59f182f", "E-828e0e3a11", "E-9663997160"], "synthesis": "图像整体呈现高度合成感，缺乏真实金属纹理和自然阴影过渡，PROBE 工具返回的原始分数 0.513234 位于中间区间，仅提供弱方向信号，不足以支持整体 Fake。trufor 工具返回的局部篡改检测分数 0.141425 位于低档，远低于其诊断阈值，表明无强局部编辑响应。pim 工具返回的局部异常热图显示，高响应区域位于图像中部（bbox [203, 59, 820, 1000]），响应值 0.8376（区域响应明显），占全图 16.4%，且无任何可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区的位置和形状，因此支持局部 Tampered。因此，整体真伪判断为 Fake，局部编辑状态为 Tampered。PROBE 分数仅提供弱方向信号，但 pim 返回的强响应区域与原图内容一致，支持局部 Tampered，且与原图内容一致，无具体反证。", "report": "图像整体呈现高度合成感，缺乏真实金属纹理和自然阴影过渡，PROBE 分数为 0.513234（中间区间），仅提供弱方向信号，不足以支持整体 Fake。trufor 分数为 0.141425（低档），远低于其诊断阈值，表明无强局部编辑响应。pim 返回的局部异常热图显示，高响应区域位于图像中部（bbox [203, 59, 820, 1000]），响应值 0.8376（区域响应明显），占全图 16.4%，且无任何可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区的位置和形状，因此支持局部 Tampered。因此，整体真伪判断为 Fake，局部编辑状态为 Tampered。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-cfa59f182f", "status": "measured", "raw_metric": 0.513234, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-828e0e3a11", "status": "measured", "raw_metric": 0.141425, "map_stats": {"anomaly_peak": 0.17223358154296875, "anomaly_peak_normalized_1000": [525, 176], "high_response_fraction": 0.0, "confidence_mean": 0.9764223432375729, "low_confidence_fraction": 0.0}, "candidates": []}, {"tool": "pim", "evidence_id": "E-9663997160", "status": "measured", "raw_metric": null, "map_stats": {"anomaly_peak": 0.9372549057006836, "anomaly_peak_normalized_1000": [647, 471], "high_response_fraction": 0.163604736328125}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [203, 59, 820, 1000], "sources": ["pim"], "mean_response": 0.837598, "reliability": null, "area_fraction": 0.163605}]}]
- 127 regions：[{"bbox": [203, 59, 820, 1000], "scope": "local_candidate", "reason": "PIM 返回的高响应区域与图像主体完全重合，响应值 0.8376（区域响应明显），占全图 16.4%，且无任何可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区的位置和形状，因此支持局部 Tampered。", "evidence": ["E-9663997160"]}]

### genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95
- 真值：Real / Not tampered
- main：Fake / Tampered，调用 3，IoU None
- 127：Real / Not tampered，调用 2，IoU None，顺序 ['probe', 'trufor']
- 127 report：工具状态：已测量 probe(E-9b96ce9b45)、trufor(E-2de0c29a49)；失败 无；未调用 pim。 图像整体为真实拍摄，无局部编辑痕迹，PROBE工具低分支持其真实性，TruFor工具未提供足够证据支持局部编辑。
- 127 raw final：<reasoning>
TruFor 工具返回的候选 c1（bbox [0, 0, 470, 398]）在该区域的平均响应为 0.820（区域响应明显），但同区可靠性仅为 0.463（中等）。该候选区域位于图像左上角，包含部分树干和天空背景，原图中该区域为自然景观，无明显人为添加、删除或替换的痕迹。虽然该区域响应明显，但其可靠性中等，不足以支持局部 Tampered。同时，图像中无任何可见的水印、logo、时间戳、边框或文字等非内容结构能解释该响应。因此，该候选不能被解释为“支持编辑”，也不能被排除为“可解释”，因为其位置和形状与原图中的自然结构（树干、天空）吻合，且无具体反证。

由于 TruFor 的图级分数低于阈值，且其主要候选的响应虽明显但可靠性中等，不足以支持局部 Tampered。同时，图像中无任何具体内容异常，因此本会话可基于现有证据结案：整体图像为真实拍摄，无局部编辑证据支持，且 PROBE 的低分结果已足够支持“Real”结论。局部工具虽可调用，但其结果不会实质改变整体结论，故无需再调用。

</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-9b96ce9b45", "E-2de0c29a49"], "synthesis": "图像整体呈现自然的无人机坠落场景，背景峡谷与日落光影处理虽理想化，但无明显AI生成痕迹。PROBE工具返回极低AI生成概率（0.0015），显著支持图像为真实拍摄。TruFor工具返回局部篡改分数0.4864（低于阈值），其主要候选c1（[0,0,470,398]）虽响应明显但可靠性中等，且原图中该区域为自然景观，无具体结构能解释响应。其他候选响应和可靠性较低，且无具体内容异常。因此，结论为Real，且无局部编辑证据支持。", "report": "图像整体为真实拍摄，无局部编辑痕迹，PROBE工具低分支持其真实性，TruFor工具未提供足够证据支持局部编辑。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-9b96ce9b45", "status": "measured", "raw_metric": 0.001505, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-2de0c29a49", "status": "measured", "raw_metric": 0.486399, "map_stats": {"anomaly_peak": 0.9487990140914917, "anomaly_peak_normalized_1000": [266, 12], "high_response_fraction": 0.105215, "confidence_mean": 0.8696039133703709, "low_confidence_fraction": 0.06237}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [0, 0, 470, 398], "sources": ["trufor"], "mean_response": 0.820216, "reliability": 0.462698, "area_fraction": 0.078285}, {"candidate_id": "c2", "bbox_normalized_1000": [0, 782, 215, 1000], "sources": ["trufor"], "mean_response": 0.642408, "reliability": 0.561373, "area_fraction": 0.023185}, {"candidate_id": "c3", "bbox_normalized_1000": [435, 972, 545, 1000], "sources": ["trufor"], "mean_response": 0.65908, "reliability": 0.848662, "area_fraction": 0.002385}]}]

### mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95
- 真值：Fake / Not tampered
- main：Fake / Uncertain，调用 3，IoU None
- 127：Fake / Not tampered，调用 2，IoU None，顺序 ['probe', 'trufor']
- 127 report：工具状态：已测量 probe(E-6284a22ed9)、trufor(E-363b69b5e0)；失败 无；未调用 pim。 图像整体呈现AI生成特征，PROBE工具返回的AI生成倾向分数为0.9950（位于[0.8,1.0]高档），显著增强整图AI生成嫌疑，足以支持整体Fake的结论。局部未被编辑的判断是基于TruFor的低分（0.1224）、低可靠性响应（0.337–0.357）和原图内容未显示任何可解释的编辑痕迹。
- 127 raw final：<reasoning>
TruFor 返回的三个高响应候选（c1、c2、c3）均位于图像中人物的服装、领结或手臂区域，其响应值在 0.637 至 0.749 之间（区域响应中等），但同区可靠性均偏低（0.337–0.357），且未达到高可靠性（>0.7）。在这些候选区域，原图内容显示为人物穿着的黑色燕尾服、白色衬衫和白色领结，以及手臂部分。这些区域在视觉上呈现自然的服装纹理、褶皱和光影，没有明显的局部编辑痕迹（如添加、删除或替换内容）。

TruFor 的异常响应可能源于图像生成过程中的纹理或光影模拟，而非实际内容篡改。由于这些响应区域的可靠性偏低，且原图内容未显示任何可解释的编辑痕迹，因此无法支持局部 Tampered。根据系统规则，局部 Tampered 必须由局部工具的自有候选和同区内容证据支持，且必须有具体结构（如水印、logo、时间戳、边框或文字）能解释热区的位置和形状。在本案例中，TruFor 的响应区域（c1、c2、c3）均未显示任何具体结构能解释其位置和形状，且可靠性偏低，因此无法支持局部 Tampered。

因此，本会话的局部编辑状态应为 Not tampered，而非 Uncertain。虽然 TruFor 的响应区域存在，但其可靠性偏低，且原图内容未显示任何可解释的编辑痕迹，因此无法支持局部 Tampered。局部 Not tampered 的判断是基于 TruFor 的低分、低可靠性响应和原图内容未显示任何可解释的编辑痕迹。

</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-6284a22ed9", "E-363b69b5e0"], "synthesis": "图像整体呈现AI生成特征，PROBE工具返回的AI生成倾向分数为0.9950（位于[0.8,1.0]高档），显著增强整图AI生成嫌疑，足以支持整体Fake的结论。局部未被编辑的判断是基于TruFor的低分（0.1224）、低可靠性响应（0.337–0.357）和原图内容未显示任何可解释的编辑痕迹。TruFor的响应区域（c1、c2、c3）均未显示任何具体结构能解释其位置和形状，且可靠性偏低，因此无法支持局部Tampered。", "report": "图像整体呈现AI生成特征，PROBE工具返回的AI生成倾向分数为0.9950（位于[0.8,1.0]高档），显著增强整图AI生成嫌疑，足以支持整体Fake的结论。局部未被编辑的判断是基于TruFor的低分（0.1224）、低可靠性响应（0.337–0.357）和原图内容未显示任何可解释的编辑痕迹。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-6284a22ed9", "status": "measured", "raw_metric": 0.995019, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-363b69b5e0", "status": "measured", "raw_metric": 0.122371, "map_stats": {"anomaly_peak": 0.9428455233573914, "anomaly_peak_normalized_1000": [830, 900], "high_response_fraction": 0.08306550979614258, "confidence_mean": 0.915153444949194, "low_confidence_fraction": 0.09403157234191895}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [269, 465, 584, 766], "sources": ["trufor"], "mean_response": 0.718672, "reliability": 0.336895, "area_fraction": 0.039834}, {"candidate_id": "c2", "bbox_normalized_1000": [637, 786, 1000, 909], "sources": ["trufor"], "mean_response": 0.748583, "reliability": 0.352484, "area_fraction": 0.032835}, {"candidate_id": "c3", "bbox_normalized_1000": [438, 419, 537, 508], "sources": ["trufor"], "mean_response": 0.637214, "reliability": 0.356794, "area_fraction": 0.004601}]}]

### mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95
- 真值：Fake / Not tampered
- main：Fake / Not tampered，调用 3，IoU None
- 127：Fake / Uncertain，调用 3，IoU None，顺序 ['probe', 'trufor', 'pim']
- 127 report：工具状态：已测量 probe(E-ecea904392)、trufor(E-f4878592e3)、pim(E-4f01e937ca)；失败 无；未调用 无。 图像整体为 AI 生成，PROBE 工具返回高分支持 Fake；局部编辑状态未知，因无局部工具测量支持或排除编辑，故局部为 Uncertain。
- 127 raw final：<reasoning>
PROBE 工具返回的原始分数为 0.9978，位于 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。视觉上图像无明显局部编辑迹象，但 PROBE 的高分表明图像整体可能为 AI 生成，因此需进一步确认局部是否被编辑。由于 PROBE 仅提供整图真伪判断，不涉及局部编辑，且当前无视觉或局部证据显示内容被添加、删除或替换，故局部编辑问题暂无足够证据支持 Tampered。但根据规则，若整体为 Fake，则局部必须为 Tampered；然而，当前局部工具（trufor、pim）尚未测量，无法确认是否存在局部编辑。因此，局部结论应为 Uncertain，因缺乏局部工具测量支持或排除局部编辑。PROBE 的高分支持整体 Fake，但局部编辑状态未知，故整体结论为 Fake，局部为 Uncertain，且需补充局部工具测量以确认是否存在局部编辑。由于 PROBE 已提供足够证据支持整体 Fake，且局部工具尚未测量，故无需再调用 trufor 或 pim，因它们无法改变整体 Fake 的结论，但局部状态仍为 Uncertain。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-ecea904392"], "synthesis": "PROBE 工具返回的原始分数 0.9978 属于 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。视觉上图像无明显局部编辑迹象，但 PROBE 的高分表明图像整体可能为 AI 生成，因此需进一步确认局部是否被编辑。由于 PROBE 仅提供整图真伪判断，不涉及局部编辑，且当前无视觉或局部证据显示内容被添加、删除或替换，故局部编辑问题暂无足够证据支持 Tampered。但根据规则，若整体为 Fake，则局部必须为 Tampered；然而，当前局部工具（trufor、pim）尚未测量，无法确认是否存在局部编辑。因此，局部结论应为 Uncertain，因缺乏局部工具测量支持或排除局部编辑。PROBE 的高分支持整体 Fake，但局部编辑状态未知，故整体结论为 Fake，局部为 Uncertain，且需补充局部工具测量以确认是否存在局部编辑。由于 PROBE 已提供足够证据支持整体 Fake，且局部工具尚未测量，故无需再调用 trufor 或 pim，因它们无法改变整体 Fake 的结论，但局部状态仍为 Uncertain。", "report": "图像整体为 AI 生成，PROBE 工具返回高分支持 Fake；局部编辑状态未知，因无局部工具测量支持或排除编辑，故局部为 Uncertain。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-ecea904392", "status": "measured", "raw_metric": 0.997823, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-f4878592e3", "status": "measured", "raw_metric": 0.106323, "map_stats": {"anomaly_peak": 0.9912512898445129, "anomaly_peak_normalized_1000": [863, 564], "high_response_fraction": 0.036033861564867424, "confidence_mean": 0.9391202397086862, "low_confidence_fraction": 0.027402010830965908}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [583, 497, 926, 690], "sources": ["trufor"], "mean_response": 0.701034, "reliability": 0.442343, "area_fraction": 0.027128}, {"candidate_id": "c2", "bbox_normalized_1000": [611, 70, 685, 153], "sources": ["trufor"], "mean_response": 0.745094, "reliability": 0.40848, "area_fraction": 0.004809}, {"candidate_id": "c3", "bbox_normalized_1000": [548, 177, 626, 239], "sources": ["trufor"], "mean_response": 0.642755, "reliability": 0.419124, "area_fraction": 0.002652}]}, {"tool": "pim", "evidence_id": "E-4f01e937ca", "status": "measured", "raw_metric": null, "map_stats": {"anomaly_peak": 0.9490196108818054, "anomaly_peak_normalized_1000": [544, 347], "high_response_fraction": 0.12901167436079544}, "candidates": [{"candidate_id": "c4", "bbox_normalized_1000": [523, 71, 1000, 589], "sources": ["pim"], "mean_response": 0.738137, "reliability": null, "area_fraction": 0.127207}, {"candidate_id": "c1", "bbox_normalized_1000": [583, 497, 926, 690], "sources": ["trufor"], "mean_response": 0.701034, "reliability": 0.442343, "area_fraction": 0.027128}, {"candidate_id": "c2", "bbox_normalized_1000": [611, 70, 685, 153], "sources": ["trufor"], "mean_response": 0.745094, "reliability": 0.40848, "area_fraction": 0.004809}]}]

### mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95
- 真值：Fake / Not tampered
- main：Fake / Tampered，调用 3，IoU None
- 127：Fake / Not tampered，调用 2，IoU None，顺序 ['probe', 'trufor']
- 127 report：工具状态：已测量 probe(E-a421f87f6a)、trufor(E-e6047572d3)；失败 无；未调用 pim。 图像整体为 AI 生成，无局部编辑痕迹。
- 127 raw final：<reasoning>
PROBE 工具返回的整图 AI 生成嫌疑分数为 0.996（高分档），强烈支持整图为 AI 生成（Fake）。TruFor 工具返回的局部篡改检测分数为 0.144（低分档），且其三个自有候选（c1、c2、c3）的响应均未达到强异常水平（c1 响应 0.813，可靠性 0.359；c2 响应 0.925，可靠性 0.283；c3 响应 0.510，可靠性 0.809），且其热图响应区域（如 c1 的 [266, 97, 378, 154]）在原图中为建筑墙体与窗户的自然结构，无任何内容被添加、删除或替换的迹象。因此，局部编辑判断为 Not tampered。

当前图像中无任何视觉上可辨识的局部编辑痕迹，且 TruFor 的低分和无高响应支持局部 Not tampered。PIM 尚未测量，但其测量结果不会改变整体 Fake 的结论，因为整图真伪由 PROBE 决定，局部编辑与否不影响整体 AI 生成的判断。因此，可直接结案。

</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-a421f87f6a", "E-e6047572d3"], "synthesis": "图像整体被 PROBE 工具判定为 AI 生成（分数 0.996，高分档），支持整体 Fake。TruFor 工具返回的局部篡改检测分数为 0.144（低分档），且其三个自有候选（c1、c2、c3）的响应均未达到强异常水平，且其热图响应区域在原图中为建筑墙体与窗户的自然结构，无任何内容被添加、删除或替换的迹象，因此局部编辑判断为 Not tampered。PIM 尚未测量，但其测量结果不会改变整体 Fake 的结论。", "report": "图像整体为 AI 生成，无局部编辑痕迹。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-a421f87f6a", "status": "measured", "raw_metric": 0.995991, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-e6047572d3", "status": "measured", "raw_metric": 0.144448, "map_stats": {"anomaly_peak": 0.9975449442863464, "anomaly_peak_normalized_1000": [277, 260], "high_response_fraction": 0.009420132669055083, "confidence_mean": 0.978845726521101, "low_confidence_fraction": 0.010796854008060904}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [266, 97, 378, 154], "sources": ["trufor"], "mean_response": 0.813115, "reliability": 0.359367, "area_fraction": 0.005426}, {"candidate_id": "c2", "bbox_normalized_1000": [269, 216, 345, 280], "sources": ["trufor"], "mean_response": 0.925238, "reliability": 0.283381, "area_fraction": 0.003992}, {"candidate_id": "c3", "bbox_normalized_1000": [268, 66, 269, 68], "sources": ["trufor"], "mean_response": 0.509887, "reliability": 0.809783, "area_fraction": 2e-06}]}]

### autosplice__67476__authentic
- 真值：Real / Not tampered
- main：Fake / Uncertain，调用 3，IoU None
- 127：Fake / Not tampered，调用 3，IoU None，顺序 ['probe', 'trufor', 'pim']
- 127 report：工具状态：已测量 probe(E-433efd4317)、trufor(E-c87e99517a)、pim(E-b3c61e154d)；失败 无；未调用 无。 图像整体为 AI 生成，PROBE 工具返回的 AI 生成概率为 0.8437，位于其原始分数的 [0.8, 1.0] 高档区间，该档“大幅增强整图 AI 生成嫌疑”，且该分数高于其 0.5 的官方分类阈值，足以支持整体为 Fake 的结论。
- 127 raw final：<reasoning>
PROBE 工具返回的整图 AI 生成概率为 0.8437，位于其原始分数的 [0.8, 1.0] 高档区间，该档“大幅增强整图 AI 生成嫌疑”，且该分数高于其 0.5 的官方分类阈值，足以支持整体为 Fake 的结论。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其原始分数和阈值已记录，其方向明确为“AI-generated”。该测量覆盖整图，未定位任何局部区域，因此不涉及局部编辑判断。根据规则，PROBE 的高分可直接支持整体 Fake，无需依赖局部工具测量，因为其是整图真伪的唯一判断依据。局部编辑判断（local_manipulation）是独立问题，其结论需基于局部工具测量，且在局部 Tampered 时，整体 verdict 必须为 Fake。当前 PROBE 已提供足够证据支持整体 Fake，因此无需再调用 trufor 或 pim 进行局部编辑检测，因为局部编辑判断不影响整体 Fake 的结论，且 PROBE 的高分已足够支持整体 Fake。因此，本会话可直接结案，无需再调用任何局部工具。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-433efd4317"], "synthesis": "PROBE 工具返回的整图 AI 生成概率为 0.8437，位于其原始分数的 [0.8, 1.0] 高档区间，该档“大幅增强整图 AI 生成嫌疑”，且该分数高于其 0.5 的官方分类阈值，足以支持整体为 Fake 的结论。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其原始分数和阈值已记录，其方向明确为“AI-generated”。该测量覆盖整图，未定位任何局部区域，因此不涉及局部编辑判断。根据规则，PROBE 的高分可直接支持整体 Fake，无需依赖局部工具测量，因为其是整图真伪的唯一判断依据。局部编辑判断（local_manipulation）是独立问题，其结论需基于局部工具测量，且在局部 Tampered 时，整体 verdict 必须为 Fake。当前 PROBE 已提供足够证据支持整体 Fake，因此无需再调用 trufor 或 pim 进行局部编辑检测，因为局部编辑判断不影响整体 Fake 的结论，且 PROBE 的高分已足够支持整体 Fake。因此，本会话可直接结案，无需再调用任何局部工具。", "report": "图像整体为 AI 生成，PROBE 工具返回的 AI 生成概率为 0.8437，位于其原始分数的 [0.8, 1.0] 高档区间，该档“大幅增强整图 AI 生成嫌疑”，且该分数高于其 0.5 的官方分类阈值，足以支持整体为 Fake 的结论。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-433efd4317", "status": "measured", "raw_metric": 0.843676, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-c87e99517a", "status": "measured", "raw_metric": 0.245305, "map_stats": {"anomaly_peak": 0.7168501615524292, "anomaly_peak_normalized_1000": [24, 997], "high_response_fraction": 0.0013182082043343654, "confidence_mean": 0.9364640523438794, "low_confidence_fraction": 0.0035434404024767803}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [0, 978, 66, 1000], "sources": ["trufor"], "mean_response": 0.586349, "reliability": 0.865614, "area_fraction": 0.001064}, {"candidate_id": "c2", "bbox_normalized_1000": [945, 743, 961, 749], "sources": ["trufor"], "mean_response": 0.509103, "reliability": 0.898705, "area_fraction": 9.7e-05}, {"candidate_id": "c3", "bbox_normalized_1000": [625, 771, 645, 774], "sources": ["trufor"], "mean_response": 0.528164, "reliability": 0.506172, "area_fraction": 6e-05}]}, {"tool": "pim", "evidence_id": "E-b3c61e154d", "status": "measured", "raw_metric": null, "map_stats": {"anomaly_peak": 0.9098039269447327, "anomaly_peak_normalized_1000": [671, 789], "high_response_fraction": 0.12028347523219814}, "candidates": [{"candidate_id": "c4", "bbox_normalized_1000": [39, 322, 504, 607], "sources": ["pim"], "mean_response": 0.669753, "reliability": null, "area_fraction": 0.095395}, {"candidate_id": "c5", "bbox_normalized_1000": [477, 777, 781, 904], "sources": ["pim"], "mean_response": 0.779862, "reliability": null, "area_fraction": 0.024889}, {"candidate_id": "c1", "bbox_normalized_1000": [0, 978, 66, 1000], "sources": ["trufor"], "mean_response": 0.586349, "reliability": 0.865614, "area_fraction": 0.001064}]}]

### autosplice__51724__authentic
- 真值：Real / Not tampered
- main：Real / Uncertain，调用 3，IoU None
- 127：Uncertain / Uncertain，调用 2，IoU None，顺序 ['trufor', 'probe']
- 127 report：工具状态：已测量 probe(E-0d3078e09e)、trufor(E-ed6eec74f0)；失败 无；未调用 pim。 图像中镜片反射区域存在非真实环境的卡通图像，与真实环境的自然过渡和光影不符，暗示可能存在局部编辑。TruFor 工具检测到该区域有中等响应（0.715）和中等可靠性（0.475），但未达到强响应阈值，且可靠性不足以支持确定性结论。probe 工具的整图真伪分数为 0.4184（中间区间），接近判别阈值 0.5，仅提供较弱的方向信号，不支持整体 Fake。由于缺乏强证据支持整体 AI 生成或局部篡改，整体判断为 Uncertain，局部编辑状态为 Uncertain，主要依据为 TruFor 的中等响应和中等可靠性，以及 probe 的中间区间分数。
- 127 raw final：<reasoning>
The overall verdict is Uncertain, as the probe score (0.4184) is in the middle band and provides only a weak directional signal, and the TruFor local score (0.2381) is below its diagnostic threshold with moderate reliability on the top candidate. Neither measurement provides sufficient evidence to conclude Real or Fake. Therefore, certainty must be null.
</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": null, "primary_evidence": ["E-ed6eec74f0", "E-0d3078e09e"], "synthesis": "图像中镜片反射区域存在非真实环境的卡通图像，与真实环境的自然过渡和光影不符，暗示可能存在局部编辑。TruFor 工具检测到该区域有中等响应（0.715）和中等可靠性（0.475），但未达到强响应阈值，且可靠性不足以支持确定性结论。probe 工具的整图真伪分数为 0.4184（中间区间），接近判别阈值 0.5，仅提供较弱的方向信号，不支持整体 Fake。由于缺乏强证据支持整体 AI 生成或局部篡改，整体判断为 Uncertain，局部编辑状态为 Uncertain，主要依据为 TruFor 的中等响应和中等可靠性，以及 probe 的中间区间分数。", "report": "图像中镜片反射区域存在非真实环境的卡通图像，与真实环境的自然过渡和光影不符，暗示可能存在局部编辑。TruFor 工具检测到该区域有中等响应（0.715）和中等可靠性（0.475），但未达到强响应阈值，且可靠性不足以支持确定性结论。probe 工具的整图真伪分数为 0.4184（中间区间），接近判别阈值 0.5，仅提供较弱的方向信号，不支持整体 Fake。由于缺乏强证据支持整体 AI 生成或局部篡改，整体判断为 Uncertain，局部编辑状态为 Uncertain，主要依据为 TruFor 的中等响应和中等可靠性，以及 probe 的中间区间分数。"}
</verdict>
- 127 evidence：[{"tool": "trufor", "evidence_id": "E-ed6eec74f0", "status": "measured", "raw_metric": 0.238065, "map_stats": {"anomaly_peak": 0.9162086844444275, "anomaly_peak_normalized_1000": [353, 447], "high_response_fraction": 0.08720522757255937, "confidence_mean": 0.8641919286357667, "low_confidence_fraction": 0.06346883245382585}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [141, 327, 547, 620], "sources": ["trufor"], "mean_response": 0.71523, "reliability": 0.47549, "area_fraction": 0.087185}, {"candidate_id": "c2", "bbox_normalized_1000": [254, 625, 262, 628], "sources": ["trufor"], "mean_response": 0.504171, "reliability": 0.512557, "area_fraction": 2.1e-05}]}, {"tool": "probe", "evidence_id": "E-0d3078e09e", "status": "measured", "raw_metric": 0.41837, "map_stats": null, "candidates": []}]

### columbia__canong3_kodakdcs330_sub_04__authentic
- 真值：Real / Not tampered
- main：Real / Not tampered，调用 3，IoU None
- 127：Real / Uncertain，调用 2，IoU None，顺序 ['probe', 'trufor']
- 127 report：工具状态：已测量 probe(E-f4f390290f)、trufor(E-c76c581308)；失败 无；未调用 pim。 图像整体模糊、景深自然，无明显编辑痕迹，PROBE 分数极低支持真实拍摄，但 TruFor 在 c1 区域给出中等响应和较高可靠性，但原图无具体结构能解释该响应，因此无法确认局部编辑。局部状态为 Uncertain。整体判断为 Real。
- 127 raw final：<planning>
Suspected Region: [0, 703, 1000, 1000]（c1候选区域）
Visual Observation: 原图中该区域为键盘与纸张的交界处，纸张边缘有轻微阴影，键盘按键排列规整，无可见的编辑痕迹或不自然边界。该区域在原图中呈现自然模糊与景深效果，无明显内容添加、删除或替换。
Suspected Anomalies: TruFor 异常图在该区域显示中等响应（0.666），可靠性较高（0.607），但原图内容无具体结构能解释该响应，如无可见水印、logo、时间戳、边框或文字叠加。该响应可能为自然纹理或压缩伪影，但无具体反证。
Tool Target & Hypothesis: 由于 TruFor 在该区域给出中等响应且可靠性较高，但原图无具体结构能解释该响应，因此无法确认局部编辑。局部状态应为 Uncertain，因无足够证据支持 Tampered，且无具体反证排除。PIM 未调用，但其热图可能提供补充证据，但当前证据不足以支持局部 Tampered。
</planning>
<reasoning>
TruFor 在 c1 区域（[0, 703, 1000, 1000]）给出中等响应（0.666）和较高可靠性（0.607），但原图中无具体结构（如水印、logo、时间戳、边框或文字）能解释该响应的位置和形状。该响应可能为自然纹理或压缩伪影，但无具体反证。PIM 未调用，无法提供补充证据。因此，局部状态应为 Uncertain，因无足够证据支持 Tampered，且无具体反证排除。PROBE 分数极低支持整体 Real，但局部未测量，无法排除微小编辑。因此，整体判断为 Real，局部 Uncertain。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Medium", "primary_evidence": ["E-f4f390290f", "E-c76c581308"], "synthesis": "图像整体模糊、景深自然，无明显编辑痕迹，PROBE 分数极低（0.000433）支持真实拍摄，但 TruFor 在 c1 区域（[0, 703, 1000, 1000]）给出中等响应（0.666）和较高可靠性（0.607），但原图无具体结构能解释该响应，因此无法确认局部编辑。局部状态为 Uncertain，因无足够证据支持 Tampered，且无具体反证排除。整体判断为 Real，因无证据支持 AI 生成或局部编辑，但局部未测量导致不确定性。", "report": "图像整体模糊、景深自然，无明显编辑痕迹，PROBE 分数极低支持真实拍摄，但 TruFor 在 c1 区域给出中等响应和较高可靠性，但原图无具体结构能解释该响应，因此无法确认局部编辑。局部状态为 Uncertain。整体判断为 Real。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-f4f390290f", "status": "measured", "raw_metric": 0.000433, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-c76c581308", "status": "measured", "raw_metric": 0.482088, "map_stats": {"anomaly_peak": 0.9736492037773132, "anomaly_peak_normalized_1000": [206, 999], "high_response_fraction": 0.15914144045249037, "confidence_mean": 0.8213070234953737, "low_confidence_fraction": 0.03636016893966175}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [0, 703, 1000, 1000], "sources": ["trufor"], "mean_response": 0.666276, "reliability": 0.60654, "area_fraction": 0.15866}, {"candidate_id": "c2", "bbox_normalized_1000": [232, 769, 252, 782], "sources": ["trufor"], "mean_response": 0.515517, "reliability": 0.791245, "area_fraction": 0.00017}, {"candidate_id": "c3", "bbox_normalized_1000": [106, 721, 118, 731], "sources": ["trufor"], "mean_response": 0.51128, "reliability": 0.867875, "area_fraction": 7.7e-05}]}]

### columbia__canong3_canonxt_sub_15__authentic
- 真值：Real / Not tampered
- main：Real / Not tampered，调用 3，IoU None
- 127：Real / Uncertain，调用 2，IoU None，顺序 ['probe', 'trufor']
- 127 report：工具状态：已测量 probe(E-f4f390290f)、trufor(E-650f4d81e7)；失败 无；未调用 pim。 图像为真实拍摄，局部编辑证据不足，故判定为 Uncertain。
- 127 raw final：<planning>
Suspected Region: [301, 509, 842, 1000]
Visual Observation: 原图中该区域为桌面与背景交界处，可见蓝色椅背、红色喷雾罐、绿色设备和纸张堆叠。TruFor 异常图在此区域呈橙红色高响应，可靠性图显示该区域可靠性中等（0.531），但无明显内容异常或编辑痕迹，原图中该区域为自然物体堆叠与背景过渡，无可见水印、logo、时间戳、边框或文字。
Suspected Anomalies: 异常响应可能源于图像压缩或自然纹理，但无具体内容编辑迹象。
Tool Target & Hypothesis: 该区域响应虽强但可靠性中等，且原图无具体结构可解释该响应，故局部判断为 Uncertain；无需调用 PIM，因 TruFor 已提供足够证据，且无具体内容编辑迹象。
</planning>
<reasoning>
TruFor 返回的候选 c1（[301, 509, 842, 1000]）响应 0.691（区域响应中等），可靠性 0.531（中等），但原图中该区域为自然物体堆叠与背景过渡，无可见水印、logo、时间戳、边框或文字，无法解释该响应。其他候选 c2、c3 响应较低或可靠性较高，但均无具体内容编辑迹象。PROBE 低分支持整图真实，局部无足够证据支持编辑，故局部判断为 Uncertain。无需调用 PIM，因 TruFor 已提供足够证据，且无具体内容编辑迹象。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Medium", "primary_evidence": ["E-f4f390290f", "E-650f4d81e7"], "synthesis": "图像整体外观自然，PROBE 低分支持真实。TruFor 返回的候选 c1（[301, 509, 842, 1000]）响应中等、可靠性中等，但原图中该区域为自然物体堆叠与背景过渡，无可见水印、logo、时间戳、边框或文字，无法解释该响应。其他候选响应较低或可靠性较高，但均无具体内容编辑迹象。因此，局部判断为 Uncertain。未调用 PIM，因 TruFor 已提供足够证据，且无具体内容编辑迹象。", "report": "图像为真实拍摄，局部编辑证据不足，故判定为 Uncertain。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-f4f390290f", "status": "measured", "raw_metric": 0.000406, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-650f4d81e7", "status": "measured", "raw_metric": 0.274647, "map_stats": {"anomaly_peak": 0.9112978577613831, "anomaly_peak_normalized_1000": [580, 872], "high_response_fraction": 0.06758284183303254, "confidence_mean": 0.8970526924292462, "low_confidence_fraction": 0.02859461923456193}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [301, 509, 842, 1000], "sources": ["trufor"], "mean_response": 0.691333, "reliability": 0.530877, "area_fraction": 0.065701}, {"candidate_id": "c2", "bbox_normalized_1000": [129, 0, 218, 9], "sources": ["trufor"], "mean_response": 0.639151, "reliability": 0.781424, "area_fraction": 0.000591}, {"candidate_id": "c3", "bbox_normalized_1000": [246, 881, 315, 908], "sources": ["trufor"], "mean_response": 0.514533, "reliability": 0.811108, "area_fraction": 0.000572}]}]

### eb_gen_045_letter_style_outdoor__original
- 真值：Fake / Not tampered
- main：Fake / Tampered，调用 3，IoU None
- 127：Fake / Not tampered，调用 3，IoU None，顺序 ['probe', 'trufor', 'pim']
- 127 report：工具状态：已测量 probe(E-2bffa71091)、trufor(E-b6d64dc3b2)、pim(E-1a33e419e7)；失败 无；未调用 无。 图像整体呈现AI生成特征，PROBE返回高分支持整图Fake判定。局部编辑方面，PIM返回的局部异常热图显示，其主要候选c1（bbox [914, 867, 983, 976]）的响应为0.852609（区域响应明显），与TruFor的c1（bbox [915, 866, 1000, 988]）响应0.704768（区域响应中等）在图像右下角区域重叠，mask IoU 0.63343，表明两位专家的响应指向同一区域。该区域为“Parti ImagenSR”水印位置，其响应与水印位置和形状吻合，但水印本身是可见非内容结构，根据规则应标记为“可解释”并排除该候选。因此，局部编辑判断为Not tampered。
- 127 raw final：<reasoning>
PROBE 返回的原始分数为 0.9353，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现良好（AUROC 0.986），且其方向明确为“higher_is_fake”。此分数不等同于“整图由 AI 生成”，也不排除局部编辑，但其高值足以支持整体 Fake。

局部编辑判断：PIM 返回的局部异常热图显示，其主要候选 c1（bbox [914, 867, 983, 976]）的响应为 0.852609（区域响应明显），与 TruFor 的 c1（bbox [915, 866, 1000, 988]）响应 0.704768（区域响应中等）在图像右下角区域重叠，mask IoU 0.63343，表明两位专家的响应指向同一区域。该区域为“Parti ImagenSR”水印位置，其响应与水印位置和形状吻合，但水印本身是可见非内容结构，根据规则应标记为“可解释”并排除该候选。因此，局部编辑判断为 Not tampered。

综合判断：整图真伪为 Fake，局部编辑为 Not tampered。PROBE 的高分支持整图 AI 生成，局部编辑无强证据支持或排除，因此局部编辑判断为 Not tampered。图像中无明显局部编辑痕迹，但右下角水印“Parti ImagenSR”可能为后期添加，但其位置和形状与图像内容无明显冲突，且其为可见非内容结构，因此局部编辑判断为 Not tampered。

</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-2bffa71091", "E-b6d64dc3b2", "E-1a33e419e7"], "synthesis": "图像整体呈现AI生成特征，PROBE返回高分（0.9353）支持整图Fake判定。局部编辑方面，PIM返回的局部异常热图显示，其主要候选c1（bbox [914, 867, 983, 976]）的响应为0.852609（区域响应明显），与TruFor的c1（bbox [915, 866, 1000, 988]）响应0.704768（区域响应中等）在图像右下角区域重叠，mask IoU 0.63343，表明两位专家的响应指向同一区域。该区域为“Parti ImagenSR”水印位置，其响应与水印位置和形状吻合，但水印本身是可见非内容结构，根据规则应标记为“可解释”并排除该候选。因此，局部编辑判断为Not tampered。", "report": "图像整体呈现AI生成特征，PROBE返回高分支持整图Fake判定。局部编辑方面，PIM返回的局部异常热图显示，其主要候选c1（bbox [914, 867, 983, 976]）的响应为0.852609（区域响应明显），与TruFor的c1（bbox [915, 866, 1000, 988]）响应0.704768（区域响应中等）在图像右下角区域重叠，mask IoU 0.63343，表明两位专家的响应指向同一区域。该区域为“Parti ImagenSR”水印位置，其响应与水印位置和形状吻合，但水印本身是可见非内容结构，根据规则应标记为“可解释”并排除该候选。因此，局部编辑判断为Not tampered。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-2bffa71091", "status": "measured", "raw_metric": 0.935257, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-b6d64dc3b2", "status": "measured", "raw_metric": 0.170968, "map_stats": {"anomaly_peak": 0.908776044845581, "anomaly_peak_normalized_1000": [952, 932], "high_response_fraction": 0.035400390625, "confidence_mean": 0.8792834127463038, "low_confidence_fraction": 0.016442298889160156}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [915, 866, 1000, 988], "sources": ["trufor"], "mean_response": 0.704768, "reliability": 0.58273, "area_fraction": 0.009125}, {"candidate_id": "c2", "bbox_normalized_1000": [0, 382, 124, 580], "sources": ["trufor"], "mean_response": 0.576964, "reliability": 0.558614, "area_fraction": 0.010103}, {"candidate_id": "c3", "bbox_normalized_1000": [0, 217, 39, 383], "sources": ["trufor"], "mean_response": 0.534455, "reliability": 0.6548, "area_fraction": 0.003635}]}, {"tool": "pim", "evidence_id": "E-1a33e419e7", "status": "measured", "raw_metric": null, "map_stats": {"anomaly_peak": 0.9960784316062927, "anomaly_peak_normalized_1000": [942, 908], "high_response_fraction": 0.008388519287109375}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [914, 866, 1000, 988], "sources": ["pim", "trufor"], "mean_response": 0.852609, "reliability": 0.585974, "area_fraction": 0.009517}, {"candidate_id": "c2", "bbox_normalized_1000": [0, 382, 124, 580], "sources": ["trufor"], "mean_response": 0.576964, "reliability": 0.558614, "area_fraction": 0.010103}, {"candidate_id": "c3", "bbox_normalized_1000": [0, 217, 39, 383], "sources": ["trufor"], "mean_response": 0.534455, "reliability": 0.6548, "area_fraction": 0.003635}]}]

### eb_gen_026_bird__original
- 真值：Fake / Not tampered
- main：Fake / Uncertain，调用 3，IoU None
- 127：Fake / Tampered，调用 3，IoU None，顺序 ['probe', 'trufor', 'pim']
- 127 report：工具状态：已测量 probe(E-6f461f9a6b)、trufor(E-88988c98bc)、pim(E-8f35ff150c)；失败 无；未调用 无。 图像整体为AI生成，PROBE工具返回高分支持Fake判定，局部工具在右下角区域检测到强异常响应，但无具体结构解释，可能为局部编辑或AI生成纹理，因此局部编辑判断为Tampered。
- 127 raw final：<reasoning>
PROBE 工具返回的整图 AI 生成概率为 0.9805，位于 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。图像中存在明显不自然元素（鸟类在水下），与 PROBE 的高分结果一致。局部工具 trufor 和 pim 的测量结果显示，在图像右下角区域（[946, 855, 992, 990]）存在强异常响应，且 TruFor 在该区域的可靠性为 0.656（较高），PIM 也在此区域有重叠响应（IoU 0.851），但该区域无可见水印、logo、时间戳、边框或文字，也无自然边缘或压缩块能解释该高响应。该区域内容为自然珊瑚礁，但异常响应强烈，且无具体结构解释，可能为局部编辑或AI生成纹理。由于 PROBE 的高分已足够支持整体 Fake，且局部编辑的判断不影响整体真伪结论，因此无需再调用局部工具，直接根据 PROBE 的高分结果得出整体 Fake 判定。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [946, 855, 992, 990], "reason": "TruFor 和 PIM 在该区域检测到强异常响应，且 TruFor 在该区域的可靠性为 0.656（较高），但该区域无可见水印、logo、时间戳、边框或文字，也无自然边缘或压缩块能解释该高响应，可能为局部编辑或AI生成纹理。", "evidence": ["E-88988c98bc", "E-8f35ff150c"]}], "certainty": "High", "primary_evidence": ["E-6f461f9a6b", "E-88988c98bc", "E-8f35ff150c"], "synthesis": "图像整体由AI生成，PROBE工具返回的AI生成概率高达0.9805，位于高分区间，足以支持整体Fake判定。图像中存在鸟类在水下等明显不自然元素，与AI生成特征一致。局部工具trufor和pim在图像右下角区域检测到强异常响应，且TruFor在该区域的可靠性为0.656（较高），但该区域无可见水印、logo、时间戳、边框或文字，也无自然边缘或压缩块能解释该高响应，可能为局部编辑或AI生成纹理。因此，局部编辑判断为Tampered，但不影响整体Fake判定。", "report": "图像整体为AI生成，PROBE工具返回高分支持Fake判定，局部工具在右下角区域检测到强异常响应，但无具体结构解释，可能为局部编辑或AI生成纹理，因此局部编辑判断为Tampered。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-6f461f9a6b", "status": "measured", "raw_metric": 0.980495, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-88988c98bc", "status": "measured", "raw_metric": 0.211231, "map_stats": {"anomaly_peak": 0.995540201663971, "anomaly_peak_normalized_1000": [963, 865], "high_response_fraction": 0.06108283996582031, "confidence_mean": 0.9200042226995251, "low_confidence_fraction": 0.04791069030761719}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [731, 114, 983, 593], "sources": ["trufor"], "mean_response": 0.680705, "reliability": 0.415422, "area_fraction": 0.054631}, {"candidate_id": "c2", "bbox_normalized_1000": [946, 854, 1000, 990], "sources": ["trufor"], "mean_response": 0.888823, "reliability": 0.656176, "area_fraction": 0.005825}, {"candidate_id": "c3", "bbox_normalized_1000": [298, 440, 315, 453], "sources": ["trufor"], "mean_response": 0.577449, "reliability": 0.643527, "area_fraction": 0.000149}]}, {"tool": "pim", "evidence_id": "E-8f35ff150c", "status": "measured", "raw_metric": null, "map_stats": {"anomaly_peak": 0.9764705896377563, "anomaly_peak_normalized_1000": [972, 949], "high_response_fraction": 0.024283409118652344}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [731, 114, 983, 593], "sources": ["trufor"], "mean_response": 0.680705, "reliability": 0.415422, "area_fraction": 0.054631}, {"candidate_id": "c2", "bbox_normalized_1000": [945, 854, 1000, 991], "sources": ["pim", "trufor"], "mean_response": 0.888823, "reliability": 0.656946, "area_fraction": 0.006004}, {"candidate_id": "c4", "bbox_normalized_1000": [429, 306, 575, 475], "sources": ["pim"], "mean_response": 0.677007, "reliability": null, "area_fraction": 0.009435}]}]
- 127 regions：[{"bbox": [946, 855, 992, 990], "scope": "local_candidate", "reason": "TruFor 和 PIM 在该区域检测到强异常响应，且 TruFor 在该区域的可靠性为 0.656（较高），但该区域无可见水印、logo、时间戳、边框或文字，也无自然边缘或压缩块能解释该高响应，可能为局部编辑或AI生成纹理。", "evidence": ["E-88988c98bc", "E-8f35ff150c"]}]

### eb_gen_016_letter_style_real__original
- 真值：Fake / Not tampered
- main：Fake / Tampered，调用 3，IoU None
- 127：Uncertain / Uncertain，调用 3，IoU None，顺序 ['probe', 'trufor', 'pim']
- 127 report：工具状态：已测量 probe(E-f78671064e)、trufor(E-fd5c372ea4)、pim(E-7730d40adf)；失败 无；未调用 无。 图像整体呈现自然纹理和光照，PROBE工具返回的原始分数为0.335024（较低档，方向为Real），表明整图AI生成嫌疑被减弱，但未达到支持整体Fake的阈值。图像中右下角“Imagen”水印可能为AI生成图像的标识，但PROBE未支持整体Fake，因此不能仅凭此水印下结论。局部编辑方面，trufor和pim均返回高响应候选，但该响应区域（右下角水印）是图像的一部分，可能为AI生成图像的标识，而非内容编辑。因此，整图真伪和局部编辑均判断为Uncertain，且不确定性较高，因为PROBE分数未达到支持Fake的阈值，且局部编辑尚未测量。
- 127 raw final：<reasoning>
PROBE 工具返回的原始分数为 0.335024，位于 [0.2, 0.4) 区间（较低档），方向为 Real，表明整图 AI 生成嫌疑被减弱，但未达到支持整体 Fake 的阈值。该分数不单独证明整图真实，也不排除局部编辑。

局部编辑方面，trufor 和 pim 均已测量。trufor 返回的局部篡改检测分数为 0.3822（图级异常信号偏弱），但其候选 c1（bbox [946, 854, 1000, 991]）在右下角“Imagen”水印区域呈现高响应（0.895503）且同区可靠性为 0.654502（较高）。pim 返回的候选 c4（bbox [710, 558, 845, 1000]）在右下角区域呈现高响应（0.766467），但该区域与 trufor 的 c1 无同区 mask 交叠，不能写成同区共同支持。

原图右下角区域显示一个“Imagen”水印，位于砖墙边缘，水印呈椭圆形，颜色为浅蓝色，背景为砖墙纹理。水印边缘与砖墙纹理有轻微融合，但整体轮廓清晰，与砖墙材质和颜色形成对比。该水印区域在 trufor 和 pim 的异常图中均呈现高响应，但水印本身是图像的一部分，可能为AI生成图像的标识，而非内容编辑。

根据当前证据，整图真伪判断为 Uncertain，因为PROBE分数未达到支持Fake的阈值，且局部编辑尚未测量。局部编辑判断为 Uncertain，因为虽然 trufor 和 pim 均返回高响应候选，但该响应区域（右下角水印）是图像的一部分，可能为AI生成图像的标识，而非内容编辑。

未调用的局部工具 trufor 和 pim 已经测量，因此无需补测。当前证据不足以支持或排除局部编辑，因此局部编辑判断为 Uncertain。

综上，整图真伪判断为 Uncertain，局部编辑判断为 Uncertain，因为PROBE分数未达到支持Fake的阈值，且局部编辑尚未测量。图像中“Imagen”水印可能为AI生成图像的标识，但PROBE未支持整体Fake，因此不能仅凭此水印下结论。
</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Low", "primary_evidence": ["E-f78671064e", "E-fd5c372ea4", "E-7730d40adf"], "synthesis": "图像整体呈现自然纹理和光照，PROBE工具返回的原始分数为0.335024（较低档，方向为Real），表明整图AI生成嫌疑被减弱，但未达到支持整体Fake的阈值。图像中右下角“Imagen”水印可能为AI生成图像的标识，但PROBE未支持整体Fake，因此不能仅凭此水印下结论。局部编辑方面，trufor和pim均返回高响应候选，但该响应区域（右下角水印）是图像的一部分，可能为AI生成图像的标识，而非内容编辑。因此，整图真伪和局部编辑均判断为Uncertain，且不确定性较高，因为PROBE分数未达到支持Fake的阈值，且局部编辑尚未测量。", "report": "图像整体呈现自然纹理和光照，PROBE工具返回的原始分数为0.335024（较低档，方向为Real），表明整图AI生成嫌疑被减弱，但未达到支持整体Fake的阈值。图像中右下角“Imagen”水印可能为AI生成图像的标识，但PROBE未支持整体Fake，因此不能仅凭此水印下结论。局部编辑方面，trufor和pim均返回高响应候选，但该响应区域（右下角水印）是图像的一部分，可能为AI生成图像的标识，而非内容编辑。因此，整图真伪和局部编辑均判断
- 127 evidence：[{"tool": "probe", "evidence_id": "E-f78671064e", "status": "measured", "raw_metric": 0.335024, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-fd5c372ea4", "status": "measured", "raw_metric": 0.382195, "map_stats": {"anomaly_peak": 0.9948134422302246, "anomaly_peak_normalized_1000": [963, 862], "high_response_fraction": 0.005825042724609375, "confidence_mean": 0.9665331849674317, "low_confidence_fraction": 0.0021305084228515625}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [946, 854, 1000, 991], "sources": ["trufor"], "mean_response": 0.895503, "reliability": 0.654502, "area_fraction": 0.005727}, {"candidate_id": "c2", "bbox_normalized_1000": [995, 949, 1000, 967], "sources": ["trufor"], "mean_response": 0.543435, "reliability": 0.786453, "area_fraction": 6.6e-05}, {"candidate_id": "c3", "bbox_normalized_1000": [997, 926, 1000, 931], "sources": ["trufor"], "mean_response": 0.522459, "reliability": 0.768601, "area_fraction": 1.1e-05}]}, {"tool": "pim", "evidence_id": "E-7730d40adf", "status": "measured", "raw_metric": null, "map_stats": {"anomaly_peak": 0.9725490212440491, "anomaly_peak_normalized_1000": [723, 910], "high_response_fraction": 0.05685615539550781}, "candidates": [{"candidate_id": "c4", "bbox_normalized_1000": [710, 558, 845, 1000], "sources": ["pim"], "mean_response": 0.766467, "reliability": null, "area_fraction": 0.047534}, {"candidate_id": "c1", "bbox_normalized_1000": [946, 854, 1000, 991], "sources": ["pim", "trufor"], "mean_response": 0.895503, "reliability": 0.655624, "area_fraction": 0.005798}, {"candidate_id": "c5", "bbox_normalized_1000": [540, 409, 649, 498], "sources": ["pim"], "mean_response": 0.628789, "reliability": null, "area_fraction": 0.005362}]}]

### eb_gen_024_cat__original
- 真值：Fake / Not tampered
- main：Fake / Tampered，调用 3，IoU None
- 127：Fake / Uncertain，调用 3，IoU None，顺序 ['probe', 'trufor', 'pim']
- 127 report：工具状态：已测量 probe(E-1e699b5a1b)、trufor(E-a93c612664)、pim(E-0f7eaa9c60)；失败 无；未调用 无。 图像整体为AI生成，PROBE高分支持，局部编辑证据不足，结论为Uncertain。
- 127 raw final：<reasoning>
PROBE 工具返回的原始分数为 0.7546，位于 [0.6, 0.8) 区间，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。图像中存在“Imagen”水印，该水印常与 AI 生成图像关联，与 PROBE 的高分结果一致，进一步支持整体为 AI 生成图像的结论。

局部编辑方面，TruFor 和 PIM 均返回了局部异常热图。TruFor 的主要候选 c1（全图响应 0.830，可靠性 0.406）和 PIM 的主要候选 c2（右下角响应 0.687）在区域 [947, 872, 983, 990] 有重叠（IoU 0.528），且 TruFor 在该区域可靠性高（0.922）。该区域对应原图右下角的“Imagen”水印。水印为常见 AI 生成图像标识，其位置和形状与热区完全吻合，因此该响应可解释为水印结构，而非内容编辑。根据规则，若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选，但不影响其他候选的判断。

c1 候选覆盖全图 51.8%，响应明显，但其可靠性中等（0.406），且无具体内容结构解释其响应。c2 候选虽响应中等，但其位置与“Imagen”水印完全吻合，且 TruFor 在该区域可靠性高（0.922），因此 c2 可解释为水印结构，排除。c1 候选虽响应强，但其可靠性中等，且无具体内容结构解释其响应，因此不能支持局部 Tampered。根据规则，若候选无法解释，且可靠性中等，局部应判 Uncertain。

综合来看，PROBE 的高分支持整体 Fake，但局部编辑证据不足，且 c1 候选的响应无法解释，因此局部结论为 Uncertain。整体 Fake 的结论不受局部 Uncertain 影响，因为 PROBE 的高分足以支持整体 Fake，且局部编辑不影响整体真伪判断。

</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-1e699b5a1b", "E-a93c612664", "E-0f7eaa9c60"], "synthesis": "图像整体由AI生成，PROBE工具返回的原始分数0.7546位于[0.6,0.8)区间，显著增强AI生成嫌疑，足以支持整体Fake判定。图像中存在'Imagen'水印，与AI生成图像特征一致，进一步支持该结论。局部编辑方面，TruFor和PIM返回的异常热图在右下角（'Imagen'水印位置）有重叠，且TruFor在该区域可靠性高，因此该响应可解释为水印结构，排除。c1候选覆盖全图51.8%，响应明显，但其可靠性中等，且无具体内容结构解释其响应，因此不能支持局部Tampered。局部结论为Uncertain，但不影响整体Fake的判定。", "report": "图像整体为AI生成，PROBE高分支持，局部编辑证据不足，结论为Uncertain。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-1e699b5a1b", "status": "measured", "raw_metric": 0.754647, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-a93c612664", "status": "measured", "raw_metric": 0.369151, "map_stats": {"anomaly_peak": 0.9805610775947571, "anomaly_peak_normalized_1000": [585, 612], "high_response_fraction": 0.5238962173461914, "confidence_mean": 0.677147442003033, "low_confidence_fraction": 0.4482851028442383}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [27, 0, 1000, 1000], "sources": ["trufor"], "mean_response": 0.829808, "reliability": 0.406118, "area_fraction": 0.518466}, {"candidate_id": "c2", "bbox_normalized_1000": [946, 856, 996, 990], "sources": ["trufor"], "mean_response": 0.761987, "reliability": 0.921513, "area_fraction": 0.004653}, {"candidate_id": "c3", "bbox_normalized_1000": [495, 583, 530, 609], "sources": ["trufor"], "mean_response": 0.543639, "reliability": 0.648583, "area_fraction": 0.000539}]}, {"tool": "pim", "evidence_id": "E-0f7eaa9c60", "status": "measured", "raw_metric": null, "map_stats": {"anomaly_peak": 0.9058823585510254, "anomaly_peak_normalized_1000": [973, 926], "high_response_fraction": 0.0029554367065429688}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [27, 0, 1000, 1000], "sources": ["trufor"], "mean_response": 0.829808, "reliability": 0.406118, "area_fraction": 0.518466}, {"candidate_id": "c2", "bbox_normalized_1000": [946, 856, 996, 990], "sources": ["pim", "trufor"], "mean_response": 0.761987, "reliability": 0.921661, "area_fraction": 0.004784}, {"candidate_id": "c3", "bbox_normalized_1000": [495, 583, 530, 609], "sources": ["trufor"], "mean_response": 0.543639, "reliability": 0.648583, "area_fraction": 0.000539}]}]

### eb_gen_024_cat__edited
- 真值：Fake / Tampered
- main：Fake / Not tampered，调用 3，IoU 0.0
- 127：Fake / Uncertain，调用 2，IoU 0.0，顺序 ['probe', 'trufor']
- 127 report：工具状态：已测量 probe(E-048416eefb)、trufor(E-1193a6a5c6)；失败 无；未调用 pim。 图像整体为 AI 生成，局部编辑证据不足。
- 127 raw final：<reasoning>
TruFor 返回的主要候选 c1（bbox [17, 0, 973, 670]）的平均响应为 0.798（区域响应明显），同区可靠性为 0.435（中等），未达强档标准（响应≥0.75 且可靠性≥0.60）。该候选覆盖图像大部分区域，原图中无可见水印、logo、时间戳、边框或文字能解释该热区的位置和形状。PIM 尚未测量，无法提供热区交集或补充证据。虽然 TruFor 响应强，但可靠性不足，且无具体同区反证，不足以支持局部 Tampered。PROBE 高分（0.8938）支持整体 Fake，但局部编辑证据不足。因此，局部结论为 Uncertain，总体 verdict 为 Fake。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Medium", "primary_evidence": ["E-048416eefb", "E-1193a6a5c6"], "synthesis": "图像整体为 AI 生成，PROBE 高分（0.8938）支持此结论。局部编辑证据不足：TruFor 主要候选 c1（bbox [17, 0, 973, 670]）响应强（0.798）但同区可靠性中等（0.435），未达强档标准，且无具体结构能解释热区，支持局部 Uncertain。PIM 未测量，无法补充证据。", "report": "图像整体为 AI 生成，局部编辑证据不足。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-048416eefb", "status": "measured", "raw_metric": 0.893823, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-1193a6a5c6", "status": "measured", "raw_metric": 0.500623, "map_stats": {"anomaly_peak": 0.991202712059021, "anomaly_peak_normalized_1000": [158, 416], "high_response_fraction": 0.48343658447265625, "confidence_mean": 0.6837937681857653, "low_confidence_fraction": 0.3906831741333008}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [17, 0, 973, 670], "sources": ["trufor"], "mean_response": 0.79845, "reliability": 0.435222, "area_fraction": 0.281894}, {"candidate_id": "c2", "bbox_normalized_1000": [68, 513, 777, 1000], "sources": ["trufor"], "mean_response": 0.78848, "reliability": 0.410832, "area_fraction": 0.170992}, {"candidate_id": "c3", "bbox_normalized_1000": [333, 464, 516, 676], "sources": ["trufor"], "mean_response": 0.762738, "reliability": 0.44234, "area_fraction": 0.025058}]}]

### eb_gen_110_gecko__edited
- 真值：Fake / Tampered
- main：Fake / Tampered，调用 3，IoU 0.1829
- 127：Fake / Uncertain，调用 3，IoU 0.0，顺序 ['probe', 'trufor', 'pim']
- 127 report：工具状态：已测量 probe(E-7e360715e6)、trufor(E-fb736e30ee)、pim(E-c46e012746)；失败 无；未调用 无。 图像整体呈现AI生成嫌疑，PROBE工具返回的原始分数0.6929位于[0.6,0.8)区间，显著增强AI生成嫌疑，足以支持整体为Fake。TruFor工具在区域[271,563,656,1000]检测到中等强度异常响应（0.735），但同区可靠性偏低（0.396），且PIM工具未在该区域提供佐证，无法确认是否存在局部编辑。因此，局部编辑状态仍为Uncertain。
- 127 raw final：<reasoning>
PROBE 工具返回的原始分数为 0.6929，位于 [0.6, 0.8) 区间，显著增强整图 AI 生成嫌疑，足以支持整体为 Fake。TruFor 工具返回的局部篡改检测分数为 0.5091，接近其诊断阈值，且在区域 [271, 563, 656, 1000]（占全图 6.8%）检测到中等强度异常响应（0.735），但同区可靠性偏低（0.396）。PIM 工具虽已测量，但未在该区域提供佐证，其热图未覆盖或未增强该区域响应。该区域位于蜥蜴身体中部，原图内容为自然皮肤纹理和鳞片，无明显编辑痕迹。PIM 的热图未提供额外支持，且其响应区域与 TruFor 的响应区域不完全重合，无法确认是否存在局部编辑。因此，局部编辑状态仍为 Uncertain，因为现有证据不足以确认是否存在局部编辑。尽管 PROBE 支持整体 Fake，但局部编辑状态仍为 Uncertain，因为现有证据不足以确认是否存在局部编辑。根据规则，局部 Tampered 时整体必须为 Fake，但局部 Not tampered 或 Uncertain 时整体仍可为 Fake。因此，当前结论为整体 Fake，局部 Uncertain。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-7e360715e6", "E-fb736e30ee", "E-c46e012746"], "synthesis": "图像整体呈现AI生成嫌疑，PROBE工具返回的原始分数0.6929位于[0.6,0.8)区间，显著增强AI生成嫌疑，足以支持整体为Fake。TruFor工具在区域[271,563,656,1000]检测到中等强度异常响应（0.735），但同区可靠性偏低（0.396），且PIM工具未在该区域提供佐证，无法确认是否存在局部编辑。因此，局部编辑状态仍为Uncertain。尽管PROBE支持整体Fake，但局部编辑状态仍为Uncertain，因为现有证据不足以确认是否存在局部编辑。", "report": "图像整体呈现AI生成嫌疑，PROBE工具返回的原始分数0.6929位于[0.6,0.8)区间，显著增强AI生成嫌疑，足以支持整体为Fake。TruFor工具在区域[271,563,656,1000]检测到中等强度异常响应（0.735），但同区可靠性偏低（0.396），且PIM工具未在该区域提供佐证，无法确认是否存在局部编辑。因此，局部编辑状态仍为Uncertain。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-7e360715e6", "status": "measured", "raw_metric": 0.692905, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-fb736e30ee", "status": "measured", "raw_metric": 0.509136, "map_stats": {"anomaly_peak": 0.9843387007713318, "anomaly_peak_normalized_1000": [68, 83], "high_response_fraction": 0.17480754852294922, "confidence_mean": 0.7189577918883856, "low_confidence_fraction": 0.1480388641357422}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [271, 563, 656, 1000], "sources": ["trufor"], "mean_response": 0.735061, "reliability": 0.395845, "area_fraction": 0.068192}, {"candidate_id": "c2", "bbox_normalized_1000": [273, 0, 590, 309], "sources": ["trufor"], "mean_response": 0.629508, "reliability": 0.445318, "area_fraction": 0.061218}, {"candidate_id": "c3", "bbox_normalized_1000": [0, 0, 94, 250], "sources": ["trufor"], "mean_response": 0.738276, "reliability": 0.558434, "area_fraction": 0.019676}]}, {"tool": "pim", "evidence_id": "E-c46e012746", "status": "measured", "raw_metric": null, "map_stats": {"anomaly_peak": 0.9098039269447327, "anomaly_peak_normalized_1000": [331, 461], "high_response_fraction": 0.026287078857421875}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [271, 563, 656, 1000], "sources": ["trufor"], "mean_response": 0.735061, "reliability": 0.395845, "area_fraction": 0.068192}, {"candidate_id": "c2", "bbox_normalized_1000": [273, 0, 590, 309], "sources": ["trufor"], "mean_response": 0.629508, "reliability": 0.445318, "area_fraction": 0.061218}, {"candidate_id": "c3", "bbox_normalized_1000": [0, 0, 94, 250], "sources": ["trufor"], "mean_response": 0.738276, "reliability": 0.558434, "area_fraction": 0.019676}]}]

## 相对 §14.113.2

### genimage__SD15__836_sdv5_00039__q95
- 真值：Fake / Not tampered
- §14.113.2：Fake / Uncertain，调用 3，IoU None
- 127：Fake / Tampered，调用 3，IoU None，顺序 ['probe', 'trufor', 'pim']
- 127 report：工具状态：已测量 probe(E-b996380041)、trufor(E-e77fc23138)、pim(E-7c98f2ff07)；失败 无；未调用 无。 图像整体呈现高度AI生成特征，PROBE原始分数0.99997位于[0.8,1.0]高档，大幅增强整图AI生成嫌疑，足以支持整体Fake判定。局部编辑问题已由trufor的测量支持：在[219, 486, 301, 713]区域检测到强异常响应（mean_response=0.77566，reliability=0.649906），该区域为镜腿装饰部分，无具体同区反证，支持局部Tampered。pim的测量虽未提供同区支持，但其响应区域与trufor的响应区域无交叠，且pim无可靠性图，不影响trufor的结论。因此，整体Fake和局部Tampered均成立。
- 127 raw final：<reasoning>
PROBE 已测量整图真伪，其原始分数为 0.99997，位于 [0.8,1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数为模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现良好（AUROC 0.986），且方向明确：越高越倾向 Fake。此测量独立于局部编辑判断，不构成“整图由 AI 生成”的单独字段，但其高值可直接支持整体 Fake。

局部编辑问题已由 trufor 和 pim 测量。trufor 在 [219, 486, 301, 713] 区域检测到强异常响应（mean_response=0.77566，reliability=0.649906），该区域为镜腿装饰部分，且无具体同区反证。pim 在 [227, 898, 262, 943] 区域检测到响应（mean_response=0.565379），但该区域与 trufor 的响应区域无同区交叠，且 pim 无可靠性图。根据规则，trufor 的强异常响应（区域响应明显，同区可靠性较高）在无具体同区反证时，即可支持局部 Tampered，且总体 verdict 必须为 Fake。

因此，局部编辑问题已由 trufor 的测量支持，无需再依赖 pim 的测量。pim 的测量虽未提供同区支持，但其响应区域与 trufor 的响应区域无交叠，且 pim 无可靠性图，不影响 trufor 的结论。

综上，PROBE 的高值已足够支持整体 Fake，局部编辑问题已由 trufor 的测量支持，无需再调用 pim。因此，可直接结案。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [219, 486, 301, 713], "reason": "TruFor 在该区域检测到强异常响应（mean_response=0.77566，reliability=0.649906），且该区域为镜腿装饰部分，无具体同区反证，支持局部 Tampered。", "evidence": ["E-e77fc23138"]}], "certainty": "High", "primary_evidence": ["E-b996380041", "E-e77fc23138"], "synthesis": "图像整体呈现高度AI生成特征，PROBE原始分数0.99997位于[0.8,1.0]高档，大幅增强整图AI生成嫌疑，足以支持整体Fake判定。局部编辑问题已由trufor的测量支持：在[219, 486, 301, 713]区域检测到强异常响应（mean_response=0.77566，reliability=0.649906），该区域为镜腿装饰部分，无具体同区反证，支持局部Tampered。pim的测量虽未提供同区支持，但其响应区域与trufor的响应区域无交叠，且pim无可靠性图，不影响trufor的结论。因此，整体Fake和局部Tampered均成立。", "report": "图像整体呈现高度AI生成特征，PROBE原始分数0.99997位于[0.8,1.0]高档，大幅增强整图AI生成嫌疑，足以支持整体Fake判定。局部编辑问题已由trufor的测量支持：在[219, 486, 301, 713]区域检测到强异常响应（mean_response=0.77566，reliability=0.649906），该区域为镜腿装饰部分，无具体同区反证，支持局部Tampered。pim的测量虽未提供同区支持，但其响应区域与trufor的响应区域无交叠，且pim无可靠
- 127 evidence：[{"tool": "probe", "evidence_id": "E-b996380041", "status": "measured", "raw_metric": 0.99997, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-e77fc23138", "status": "measured", "raw_metric": 0.111649, "map_stats": {"anomaly_peak": 0.968217670917511, "anomaly_peak_normalized_1000": [223, 740], "high_response_fraction": 0.00621795654296875, "confidence_mean": 0.9707581986394871, "low_confidence_fraction": 0.001071929931640625}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [219, 486, 301, 713], "sources": ["trufor"], "mean_response": 0.77566, "reliability": 0.649906, "area_fraction": 0.00457}, {"candidate_id": "c2", "bbox_normalized_1000": [213, 717, 250, 787], "sources": ["trufor"], "mean_response": 0.756606, "reliability": 0.798982, "area_fraction": 0.001495}, {"candidate_id": "c3", "bbox_normalized_1000": [248, 822, 258, 842], "sources": ["trufor"], "mean_response": 0.509291, "reliability": 0.609877, "area_fraction": 8e-05}]}, {"tool": "pim", "evidence_id": "E-7c98f2ff07", "status": "measured", "raw_metric": null, "map_stats": {"anomaly_peak": 0.7607843279838562, "anomaly_peak_normalized_1000": [231, 941], "high_response_fraction": 0.000759124755859375}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [219, 486, 301, 713], "sources": ["trufor"], "mean_response": 0.77566, "reliability": 0.649906, "area_fraction": 0.00457}, {"candidate_id": "c2", "bbox_normalized_1000": [213, 717, 250, 787], "sources": ["trufor"], "mean_response": 0.756606, "reliability": 0.798982, "area_fraction": 0.001495}, {"candidate_id": "c4", "bbox_normalized_1000": [227, 898, 262, 943], "sources": ["pim"], "mean_response": 0.565379, "reliability": null, "area_fraction": 0.000755}]}]
- 127 regions：[{"bbox": [219, 486, 301, 713], "scope": "local_candidate", "reason": "TruFor 在该区域检测到强异常响应（mean_response=0.77566，reliability=0.649906），且该区域为镜腿装饰部分，无具体同区反证，支持局部 Tampered。", "evidence": ["E-e77fc23138"]}]

### genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95
- 真值：Fake / Not tampered
- §14.113.2：Uncertain / Not tampered，调用 3，IoU None
- 127：Fake / Tampered，调用 3，IoU None，顺序 ['probe', 'trufor', 'pim']
- 127 report：工具状态：已测量 probe(E-cfa59f182f)、trufor(E-828e0e3a11)、pim(E-9663997160)；失败 无；未调用 无。 图像整体呈现高度合成感，缺乏真实金属纹理和自然阴影过渡，PROBE 分数为 0.513234（中间区间），仅提供弱方向信号，不足以支持整体 Fake。trufor 分数为 0.141425（低档），远低于其诊断阈值，表明无强局部编辑响应。pim 返回的局部异常热图显示，高响应区域位于图像中部（bbox [203, 59, 820, 1000]），响应值 0.8376（区域响应明显），占全图 16.4%，且无任何可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区的位置和形状，因此支持局部 Tampered。因此，整体真伪判断为 Fake，局部编辑状态为 Tampered。
- 127 raw final：<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [203, 59, 820, 1000], "reason": "PIM 返回的高响应区域与图像主体完全重合，响应值 0.8376（区域响应明显），占全图 16.4%，且无任何可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区的位置和形状，因此支持局部 Tampered。", "evidence": ["E-9663997160"]}], "certainty": "High", "primary_evidence": ["E-cfa59f182f", "E-828e0e3a11", "E-9663997160"], "synthesis": "图像整体呈现高度合成感，缺乏真实金属纹理和自然阴影过渡，PROBE 工具返回的原始分数 0.513234 位于中间区间，仅提供弱方向信号，不足以支持整体 Fake。trufor 工具返回的局部篡改检测分数 0.141425 位于低档，远低于其诊断阈值，表明无强局部编辑响应。pim 工具返回的局部异常热图显示，高响应区域位于图像中部（bbox [203, 59, 820, 1000]），响应值 0.8376（区域响应明显），占全图 16.4%，且无任何可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区的位置和形状，因此支持局部 Tampered。因此，整体真伪判断为 Fake，局部编辑状态为 Tampered。PROBE 分数仅提供弱方向信号，但 pim 返回的强响应区域与原图内容一致，支持局部 Tampered，且与原图内容一致，无具体反证。", "report": "图像整体呈现高度合成感，缺乏真实金属纹理和自然阴影过渡，PROBE 分数为 0.513234（中间区间），仅提供弱方向信号，不足以支持整体 Fake。trufor 分数为 0.141425（低档），远低于其诊断阈值，表明无强局部编辑响应。pim 返回的局部异常热图显示，高响应区域位于图像中部（bbox [203, 59, 820, 1000]），响应值 0.8376（区域响应明显），占全图 16.4%，且无任何可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区的位置和形状，因此支持局部 Tampered。因此，整体真伪判断为 Fake，局部编辑状态为 Tampered。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-cfa59f182f", "status": "measured", "raw_metric": 0.513234, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-828e0e3a11", "status": "measured", "raw_metric": 0.141425, "map_stats": {"anomaly_peak": 0.17223358154296875, "anomaly_peak_normalized_1000": [525, 176], "high_response_fraction": 0.0, "confidence_mean": 0.9764223432375729, "low_confidence_fraction": 0.0}, "candidates": []}, {"tool": "pim", "evidence_id": "E-9663997160", "status": "measured", "raw_metric": null, "map_stats": {"anomaly_peak": 0.9372549057006836, "anomaly_peak_normalized_1000": [647, 471], "high_response_fraction": 0.163604736328125}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [203, 59, 820, 1000], "sources": ["pim"], "mean_response": 0.837598, "reliability": null, "area_fraction": 0.163605}]}]
- 127 regions：[{"bbox": [203, 59, 820, 1000], "scope": "local_candidate", "reason": "PIM 返回的高响应区域与图像主体完全重合，响应值 0.8376（区域响应明显），占全图 16.4%，且无任何可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区的位置和形状，因此支持局部 Tampered。", "evidence": ["E-9663997160"]}]

### genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95
- 真值：Real / Not tampered
- §14.113.2：Real / Not tampered，调用 2，IoU None
- 127：Real / Uncertain，调用 2，IoU None，顺序 ['probe', 'trufor']
- 127 report：工具状态：已测量 probe(E-2a0dcdd3d1)、trufor(E-639960abca)；失败 无；未调用 pim。 图像整体自然，无明显AI生成或局部编辑痕迹，PROBE工具分数支持整体为Real。
- 127 raw final：<planning>
Suspected Region: [586, 586, 795, 776]
Visual Observation: 原图中该区域显示自行车的后轮和部分车架，以及男子的脚和白色运动鞋。画面细节清晰，无明显拼接或重绘痕迹。
Suspected Anomalies: 无明显异常，图像内容自然。
Tool Target & Hypothesis: TruFor 返回的候选 c1 在该区域有强异常响应（0.779）和中等可靠性（0.413），但原图内容无具体结构能解释该响应，因此局部结论为 Uncertain。
</planning>
<reasoning>
TruFor 返回的候选 c1 在 [586, 586, 795, 776] 区域有强异常响应（0.779）和中等可靠性（0.413），但原图内容无具体结构能解释该响应，因此局部结论为 Uncertain。PROBE 分数低档支持整体 Real，且无局部编辑证据，因此总体 verdict 为 Real。未调用 pim，因 TruFor 已提供足够证据支持局部 Uncertain，无需进一步局部测量。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-2a0dcdd3d1", "E-639960abca"], "synthesis": "图像整体呈现自然的户外场景，无明显AI生成痕迹。PROBE工具返回的原始分数0.005335位于低档，显著减弱了AI生成嫌疑，支持整体为Real。局部编辑检测工具TruFor在[586, 586, 795, 776]区域返回强异常响应（0.779）和中等可靠性（0.413），但原图内容无具体结构能解释该响应，因此局部结论为Uncertain。未调用pim，因TruFor已提供足够证据支持局部Uncertain，无需进一步局部测量。", "report": "图像整体自然，无明显AI生成或局部编辑痕迹，PROBE工具分数支持整体为Real。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-2a0dcdd3d1", "status": "measured", "raw_metric": 0.005335, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-639960abca", "status": "measured", "raw_metric": 0.43699, "map_stats": {"anomaly_peak": 0.9773004055023193, "anomaly_peak_normalized_1000": [602, 677], "high_response_fraction": 0.024419790104947527, "confidence_mean": 0.956166527850048, "low_confidence_fraction": 0.01912143928035982}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [586, 586, 795, 776], "sources": ["trufor"], "mean_response": 0.778948, "reliability": 0.412987, "area_fraction": 0.02442}]}]

### mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95
- 真值：Fake / Not tampered
- §14.113.2：Fake / Not tampered，调用 2，IoU None
- 127：Fake / Uncertain，调用 2，IoU None，顺序 ['probe', 'trufor']
- 127 report：工具状态：已测量 probe(E-04f32c7eeb)、trufor(E-71c2c6de5c)；失败 无；未调用 pim。 图像整体高度统一、无瑕疵，PROBE 工具返回的原始分数 0.889989（高档）显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部编辑问题由 TruFor 测量，其图级异常分数 0.0515（图级异常信号很弱），三个自有候选（c1、c2、c3）的平均响应虽属区域响应明显或中等，但同区可靠性较低（c2 为 0.18），且候选区域（如 c1 [113, 467, 197, 501]）在原图中对应自然内容区域，无明显人为编辑痕迹或结构异常，无法支持局部 Tampered。因此，局部标记为 Uncertain。
- 127 raw final：<reasoning>
TruFor 返回的局部篡改检测分数为 0.0515，低于其诊断阈值，图级异常信号很弱，不构成强局部编辑证据。其三个自有候选（c1、c2、c3）的平均响应均在 0.71 至 0.87 之间，属于“区域响应明显”或“区域响应中等”，但同区可靠性分别为 0.42、0.18 和 0.44，其中 c2 可靠性较低（0.18），c1 和 c3 可靠性中等。这些候选区域（如 c1 [113, 467, 197, 501]）在原图中对应的是人物手臂、自行车把手和车架等自然内容区域，无明显人为编辑痕迹或结构异常。这些响应可能源于生成过程中的纹理或光影一致性，而非内容添加、删除或替换。因此，这些候选无法支持局部 Tampered，且无具体同区结构能解释其位置和形状。局部问题仍为 Uncertain，因无足够证据支持或排除局部编辑，且 PROBE 高分支持整体 Fake，但局部编辑未被证实。未调用 pim 是因 TruFor 已测，且其候选响应在原图中无具体编辑痕迹，无需补充测量。整体结论为 Fake，因 PROBE 高分已足够支持。局部 Uncertain 是因无足够证据支持或排除局部编辑，且 TruFor 候选响应在原图中无具体编辑痕迹，无法排除自然生成纹理或光影一致性。未调用 pim 是因 TruFor 已测，且其候选响应在原图中无具体编辑痕迹，无需补充测量。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-04f32c7eeb", "E-71c2c6de5c"], "synthesis": "图像整体呈现高度统一、无瑕疵的商业摄影风格，PROBE 工具返回的原始分数 0.889989（高档）显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部编辑问题由 TruFor 测量，其图级异常分数 0.0515（图级异常信号很弱），三个自有候选（c1、c2、c3）的平均响应虽属区域响应明显或中等，但同区可靠性较低（c2 为 0.18），且候选区域（如 c1 [113, 467, 197, 501]）在原图中对应自然内容区域，无明显人为编辑痕迹或结构异常，无法支持局部 Tampered。因此，局部标记为 Uncertain。PROBE 高分本身不否定局部编辑可能性，但整体 Fake 判定不受影响。未调用 pim 是因 TruFor 已测，且其候选响应在原图中无具体编辑痕迹，无需补充测量。", "report": "图像整体高度统一、无瑕疵，PROBE 工具返回的原始分数 0.889989（高档）显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部编辑问题由 TruFor 测量，其图级异常分数 0.0515（图级异常信号很弱），三个自有候选（c1、c2、c3）的平均响应虽属区域响应明显或中等，但同区可靠性较低（c2 为 0.18），且候选区域（如 c1 [113, 467, 197, 501]）在原图中对应自然内容区域，无明显人为编辑痕迹或结构异常，无法支持局部 Tampered。因此，局部标记为 Uncertain。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-04f32c7eeb", "status": "measured", "raw_metric": 0.889989, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-71c2c6de5c", "status": "measured", "raw_metric": 0.051515, "map_stats": {"anomaly_peak": 0.998314380645752, "anomaly_peak_normalized_1000": [879, 462], "high_response_fraction": 0.009118216378348214, "confidence_mean": 0.9777778219003297, "low_confidence_fraction": 0.006243993365575397}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [113, 467, 197, 501], "sources": ["trufor"], "mean_response": 0.757176, "reliability": 0.422697, "area_fraction": 0.00211}, {"candidate_id": "c2", "bbox_normalized_1000": [833, 434, 891, 474], "sources": ["trufor"], "mean_response": 0.867226, "reliability": 0.179387, "area_fraction": 0.001372}, {"candidate_id": "c3", "bbox_normalized_1000": [443, 528, 512, 569], "sources": ["trufor"], "mean_response": 0.712918, "reliability": 0.435577, "area_fraction": 0.001726}]}]

### mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95
- 真值：Fake / Not tampered
- §14.113.2：Fake / Not tampered，调用 2，IoU None
- 127：Fake / Uncertain，调用 2，IoU None，顺序 ['probe', 'trufor']
- 127 report：工具状态：已测量 probe(E-09cfc7a538)、trufor(E-c84a8e6f27)；失败 无；未调用 pim。 整图真伪由 PROBE 的高分支持为 Fake，局部编辑检测由 TruFor 的低可靠性响应支持为 Uncertain。
- 127 raw final：<reasoning>
PROBE 的原始分数为 0.710623，落在 [0.6, 0.8) 区间，显著增强整图 AI 生成嫌疑，足以支持整体为 Fake。该分数是模型对 AI 生成类的预测概率，非校准概率，其方向为“越高越假”，且在外部验证数据上表现良好（AUROC 0.986）。此测量独立于局部编辑检测，不直接决定局部是否被编辑，但其高分表明图像整体可能为AI生成或深度伪造。

局部编辑检测由 TruFor 完成，其图级异常分数为 0.140542，低于诊断阈值，表明无强局部响应。TruFor 返回了三个自有候选（c1、c2、c3），均位于人物面部区域，响应中等（0.707706–0.737914），同区可靠性偏低（0.3957–0.44671）。这些候选区域在原图中对应人物面部，其异常响应与面部纹理、光照或AI生成痕迹相关，但未见具体内容编辑（如添加、删除或替换）的结构证据。由于 TruFor 的响应区域与原图内容（人物面部）高度重合，且无可见水印、logo、时间戳、边框或文字等非内容结构能解释该响应，这些响应可视为局部编辑的候选，但其可靠性偏低，不足以支持局部 Tampered。因此，局部编辑检测结果为 Uncertain，因证据不足且可靠性低。

整体为 Fake 由 PROBE 支持，局部为 Uncertain 由 TruFor 的低可靠性响应支持。PIM 尚未测量，但其热图可能补充局部证据，但当前 TruFor 的响应已足够判断局部 Uncertain，无需再调用 PIM。因此，可直接下结论，无需再调用局部工具。

综上，PROBE 的高分支持整体为 Fake，TruFor 的低可靠性响应支持局部 Uncertain，PIM 无需调用。因此，可直接下结论，无需再调用局部工具。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-09cfc7a538", "E-c84a8e6f27"], "synthesis": "PROBE 的原始分数 0.710623 落在 [0.6, 0.8) 区间，显著增强整图 AI 生成嫌疑，足以支持整体为 Fake。TruFor 的局部编辑检测分数 0.140542 低于诊断阈值，但返回了三个自有候选（c1、c2、c3），均位于人物面部区域，响应中等（0.707706–0.737914），同区可靠性偏低（0.3957–0.44671）。这些响应与面部纹理、光照或AI生成痕迹相关，但未见具体内容编辑的结构证据，因此局部为 Uncertain。PIM 无需调用，因 TruFor 的响应已足够判断局部 Uncertain。", "report": "整图真伪由 PROBE 的高分支持为 Fake，局部编辑检测由 TruFor 的低可靠性响应支持为 Uncertain。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-09cfc7a538", "status": "measured", "raw_metric": 0.710623, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-c84a8e6f27", "status": "measured", "raw_metric": 0.140542, "map_stats": {"anomaly_peak": 0.994734525680542, "anomaly_peak_normalized_1000": [593, 482], "high_response_fraction": 0.05312892368861607, "confidence_mean": 0.93296724941898, "low_confidence_fraction": 0.03664289202008929}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [235, 455, 388, 611], "sources": ["trufor"], "mean_response": 0.707706, "reliability": 0.3957, "area_fraction": 0.010429}, {"candidate_id": "c2", "bbox_normalized_1000": [388, 259, 565, 378], "sources": ["trufor"], "mean_response": 0.720443, "reliability": 0.420428, "area_fraction": 0.009877}, {"candidate_id": "c3", "bbox_normalized_1000": [432, 362, 593, 441], "sources": ["trufor"], "mean_response": 0.737914, "reliability": 0.44671, "area_fraction": 0.008441}]}]

### mnw__Real__DIV2K_valid_HR__0858__q95
- 真值：Real / Not tampered
- §14.113.2：Uncertain / Uncertain，调用 2，IoU None
- 127：Real / Not tampered，调用 2，IoU None，顺序 ['probe', 'trufor']
- 127 report：工具状态：已测量 probe(E-5a2bd711af)、trufor(E-1ee496a432)；失败 无；未调用 pim。 图像整体自然，PROBE 工具支持真实拍摄，局部编辑检测工具 trufor 未发现强响应区域，支持局部未被篡改，故整体结论为 Real。
- 127 raw final：<reasoning>
PROBE 工具返回的原始分数为 0.000321，位于 [0.0, 0.2) 低档，方向为 Real，显著减弱了整图 AI 生成的嫌疑。该分数未经过本地校准，但其低值表明图像整体特征更符合真实拍摄，而非AI生成。由于该分数属于低档，它不能单独确立整体为 Real，但结合图像中自然的纹理、光影和环境细节，整体真伪倾向 Real。

局部编辑方面，trufor 工具返回的局部篡改检测分数为 0.094972，低于其诊断阈值，图级异常信号很弱，表明无强局部响应。其主要候选 c1（bbox [370, 481, 747, 832]）的平均响应为 0.675（区域响应中等），同区可靠性为 0.519（中等）。该候选区域位于蘑菇的中心部分，原图中该区域为自然的菌盖内部，纹理和颜色过渡平滑，无明显拼接或异常结构。该响应可能源于自然纹理的复杂性或光照变化，而非局部编辑。其他候选 c2（bbox [374, 140, 763, 482]）和 c3（bbox [659, 645, 751, 703]）的响应和可靠性也处于中等水平，且原图内容同样自然，无具体结构能解释其位置和形状。因此，trufor 的证据不足以支持局部 Tampered，局部结论为 Not tampered。

综合判断：整图真伪倾向 Real，局部编辑未被检测到，因此整体结论为 Real。PROBE 的低分支持整图真实，trufor 的低分和中等响应区域无具体反证，支持局部 Not tampered。整体真伪由 PROBE 决定，局部编辑由 trufor 决定，两者一致。

</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-5a2bd711af", "E-1ee496a432"], "synthesis": "图像整体呈现自然的森林蘑菇场景，纹理和光影过渡平滑，PROBE 工具返回极低的 AI 生成概率（0.000321），支持整图真实；局部编辑检测工具 trufor 返回低分（0.094972）和中等响应区域，原图内容自然，无具体结构能解释响应，支持局部 Not tampered。因此，整体结论为 Real。", "report": "图像整体自然，PROBE 工具支持真实拍摄，局部编辑检测工具 trufor 未发现强响应区域，支持局部未被篡改，故整体结论为 Real。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-5a2bd711af", "status": "measured", "raw_metric": 0.000321, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-1ee496a432", "status": "measured", "raw_metric": 0.094972, "map_stats": {"anomaly_peak": 0.981327474117279, "anomaly_peak_normalized_1000": [545, 811], "high_response_fraction": 0.1056003817456186, "confidence_mean": 0.9159625219995771, "low_confidence_fraction": 0.05520959858869802}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [370, 481, 747, 832], "sources": ["trufor"], "mean_response": 0.67487, "reliability": 0.519443, "area_fraction": 0.050315}, {"candidate_id": "c2", "bbox_normalized_1000": [374, 140, 763, 482], "sources": ["trufor"], "mean_response": 0.652349, "reliability": 0.487873, "area_fraction": 0.039208}, {"candidate_id": "c3", "bbox_normalized_1000": [659, 645, 751, 703], "sources": ["trufor"], "mean_response": 0.651555, "reliability": 0.516618, "area_fraction": 0.003603}]}]

### mnw__Real__DIV2K_valid_HR__0824__q95
- 真值：Real / Not tampered
- §14.113.2：Fake / Tampered，调用 2，IoU None
- 127：Real / Not tampered，调用 2，IoU None，顺序 ['probe', 'trufor']
- 127 report：工具状态：已测量 probe(E-f4f390290f)、trufor(E-3b8c813be5)；失败 无；未调用 pim。 图像整体真实，局部无编辑痕迹。
- 127 raw final：<planning>
Suspected Region: [433, 396, 459, 441]（c2候选区域）
Visual Observation: 原图中该区域为船舵边缘的木质部分，表面有磨损和阴影，与周围环境过渡自然。
Suspected Anomalies: TruFor异常图显示该区域响应明显（0.8456），可靠性中等（0.4039），但原图内容为自然磨损和阴影，无可见编辑痕迹。
Tool Target & Hypothesis: 评估c2候选是否支持局部Tampered。该区域原图内容为自然磨损，无可见编辑痕迹，且TruFor响应虽强但可靠性中等，不足以支持局部Tampered。
</planning>
<reasoning>
c2候选（[433, 396, 459, 441]）响应明显（0.8456），可靠性中等（0.4039），但原图内容为船舵边缘的自然磨损和阴影，无可见编辑痕迹。该响应可能由自然纹理或压缩导致，而非局部编辑。c3候选（[0, 748, 21, 783]）响应较低（0.7128），可靠性偏低（0.3809），不足以支持局部Tampered。PROBE已支持整图为真实，且局部无证据支持编辑，因此局部状态应为Not tampered。未调用pim是因为TruFor已提供足够证据，且其响应可由原图自然纹理解释，无需补充测量。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-f4f390290f", "E-3b8c813be5"], "synthesis": "图像整体真实，PROBE原始分数0.000425支持整图为真实。局部编辑检测工具TruFor返回的c2候选响应明显但可靠性中等，且原图内容为自然磨损，无可见编辑痕迹，因此局部状态为Not tampered。c3候选响应较低且可靠性偏低，不足以支持局部Tampered。未调用pim是因为TruFor已提供足够证据，且其响应可由原图自然纹理解释，无需补充测量。", "report": "图像整体真实，局部无编辑痕迹。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-f4f390290f", "status": "measured", "raw_metric": 0.000425, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-3b8c813be5", "status": "measured", "raw_metric": 0.015751, "map_stats": {"anomaly_peak": 0.9981858134269714, "anomaly_peak_normalized_1000": [438, 419], "high_response_fraction": 0.0051094626641216955, "confidence_mean": 0.9922789612867602, "low_confidence_fraction": 0.003579949678986639}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [413, 198, 459, 325], "sources": ["trufor"], "mean_response": 0.831511, "reliability": 0.518935, "area_fraction": 0.003255}, {"candidate_id": "c2", "bbox_normalized_1000": [433, 396, 459, 441], "sources": ["trufor"], "mean_response": 0.845628, "reliability": 0.4039, "area_fraction": 0.000744}, {"candidate_id": "c3", "bbox_normalized_1000": [0, 748, 21, 783], "sources": ["trufor"], "mean_response": 0.712781, "reliability": 0.380872, "area_fraction": 0.000458}]}]

### mnw__Real__DIV2K_valid_HR__0857__q95
- 真值：Real / Not tampered
- §14.113.2：Real / Not tampered，调用 2，IoU None
- 127：Uncertain / Uncertain，调用 2，IoU None，顺序 ['probe', 'trufor']
- 127 report：工具状态：已测量 probe(E-fd6bb680dd)、trufor(E-80fcba41e7)；失败 无；未调用 pim。 PROBE 工具返回的原始分数 0.568419 位于 [0.4, 0.6) 区间，削弱了整图为真实拍摄的可能性，但不足以支持 AI 生成。局部工具 trufor 返回的图级异常分数 0.0903（图级异常信号很弱），其主要候选 c1（bbox [407, 459, 556, 529]）的响应为 0.791（区域响应明显），同区可靠性为 0.391（偏低）。该候选区域位于植物中心花苞结构，原图中该区域纹理清晰、边缘锐利，无可见编辑痕迹或不自然结构。该响应位置与原图内容一致，但可靠性偏低，不足以支持局部 Tampered。其他候选 c2 和 c3 的响应和可靠性均较低，且无具体反证。因此，局部编辑判断为 Uncertain，因为 trufor 的响应虽强但可靠性偏低，且无具体反证。整体判断为 Uncertain，因为 PROBE 的中间区间分数削弱了整图为真实拍摄的可能性，但不足以支持 AI 生成，且局部编辑判断为 Uncertain。
- 127 raw final：<reasoning>
PROBE 工具返回的原始分数为 0.568419，位于 [0.4, 0.6) 区间，属于接近判别阈值的弱方向信号，削弱了整图为真实拍摄的可能性，但不足以支持 AI 生成。局部工具 trufor 返回的图级异常分数为 0.0903（图级异常信号很弱），其主要候选 c1（bbox [407, 459, 556, 529]）的响应为 0.791（区域响应明显），同区可靠性为 0.391（偏低）。该候选区域位于植物中心花苞结构，原图中该区域纹理清晰、边缘锐利，无可见编辑痕迹或不自然结构。该响应位置与原图内容一致，但可靠性偏低，不足以支持局部 Tampered。其他候选 c2 和 c3 的响应和可靠性均较低，且无具体反证。因此，局部编辑判断为 Uncertain，因为 trufor 的响应虽强但可靠性偏低，且无具体反证。整体判断为 Uncertain，因为 PROBE 的中间区间分数削弱了整图为真实拍摄的可能性，但不足以支持 AI 生成，且局部编辑判断为 Uncertain。
</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": null, "primary_evidence": ["E-fd6bb680dd", "E-80fcba41e7"], "synthesis": "PROBE 工具返回的原始分数 0.568419 位于 [0.4, 0.6) 区间，削弱了整图为真实拍摄的可能性，但不足以支持 AI 生成。局部工具 trufor 返回的图级异常分数 0.0903（图级异常信号很弱），其主要候选 c1（bbox [407, 459, 556, 529]）的响应为 0.791（区域响应明显），同区可靠性为 0.391（偏低）。该候选区域位于植物中心花苞结构，原图中该区域纹理清晰、边缘锐利，无可见编辑痕迹或不自然结构。该响应位置与原图内容一致，但可靠性偏低，不足以支持局部 Tampered。其他候选 c2 和 c3 的响应和可靠性均较低，且无具体反证。因此，局部编辑判断为 Uncertain，因为 trufor 的响应虽强但可靠性偏低，且无具体反证。整体判断为 Uncertain，因为 PROBE 的中间区间分数削弱了整图为真实拍摄的可能性，但不足以支持 AI 生成，且局部编辑判断为 Uncertain。", "report": "PROBE 工具返回的原始分数 0.568419 位于 [0.4, 0.6) 区间，削弱了整图为真实拍摄的可能性，但不足以支持 AI 生成。局部工具 trufor 返回的图级异常分数 0.0903（图级异常信号很弱），其主要候选 c1（bbox [407, 459, 556, 529]）的响应为 0.791（区域响应明显），同区可靠性为 0.391（偏低）。该候选区域位于植物中心花苞结构，原图中该区域纹理清晰、边缘锐利，无可见编辑痕迹或不自然结构。该响应位置与原图内容一致，但可靠性偏低，不足以支持局部 Tampered。其他候选 c2 和 c3 的响应和可靠性均较低，且无具体反证。因此，局部编辑判断为 Uncertain，因为 trufor 的响应虽强但可靠性偏低，且无具体反证。整体判断为 Uncertain，因为 PROBE 的中间区间分数削弱了整图为真实拍摄的可能性，但不足以支持 AI 生成，且局部编辑判断为 Uncertain。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-fd6bb680dd", "status": "measured", "raw_metric": 0.568419, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-80fcba41e7", "status": "measured", "raw_metric": 0.090283, "map_stats": {"anomaly_peak": 0.9946362376213074, "anomaly_peak_normalized_1000": [462, 507], "high_response_fraction": 0.007687354602858092, "confidence_mean": 0.9874786289357992, "low_confidence_fraction": 0.006553949263321148}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [407, 459, 556, 529], "sources": ["trufor"], "mean_response": 0.790823, "reliability": 0.391058, "area_fraction": 0.004474}, {"candidate_id": "c2", "bbox_normalized_1000": [127, 326, 179, 435], "sources": ["trufor"], "mean_response": 0.735751, "reliability": 0.43867, "area_fraction": 0.00095}, {"candidate_id": "c3", "bbox_normalized_1000": [352, 750, 382, 804], "sources": ["trufor"], "mean_response": 0.63657, "reliability": 0.454723, "area_fraction": 0.000541}]}]

### autosplice__44747__edited
- 真值：Fake / Tampered
- §14.113.2：Fake / Tampered，调用 2，IoU 0.8053
- 127：Fake / Not tampered，调用 2，IoU 0.0，顺序 ['probe', 'trufor']
- 127 report：工具状态：已测量 probe(E-04cb1393cc)、trufor(E-aecf59fad5)；失败 无；未调用 pim。 图像整体为 AI 生成，PROBE 工具返回高分支持此结论，局部编辑无证据支持。
- 127 raw final：<planning>
Suspected Region: [641, 370, 887, 544]
Visual Observation: 原图中该区域为红熊猫的躯干和头部，毛色红棕，腹部和四肢为黑色，边缘清晰，与背景石墙和水池自然衔接。无可见的添加、删除或替换痕迹。
Suspected Anomalies: TruFor 异常图在该区域显示强响应（红色），可靠性高（0.814），但原图中该区域为红熊猫的自然毛发和身体轮廓，无任何可见的添加、删除或替换痕迹。
Tool Target & Hypothesis: c1=可解释 —— 该区域热响应可能源于红熊猫毛发纹理或光照阴影，属于自然图像特征，而非局部编辑。原图中该区域为动物身体，无可见水印、logo、时间戳、边框或文字，因此该响应可解释为自然纹理，不支持局部 Tampered。
</planning>
<reasoning>
已调用局部工具 `trufor`（E-aecf59fad5），其返回的主要候选 c1（[641, 370, 887, 544]）在该区域显示强异常响应（0.903）和高可靠性（0.814）。但原图中该区域为红熊猫的自然毛发和身体轮廓，无任何可见的添加、删除或替换痕迹。该区域的异常响应可能源于动物毛发纹理或光照阴影，属于自然图像特征，而非局部编辑。因此，该响应可解释为自然纹理，不支持局部 Tampered。PIM 尚未测量，但其热图可能与 TruFor 重叠，若重叠区域仍为自然纹理，则进一步支持 Not tampered。由于该响应可解释为自然纹理，局部编辑无证据支持，因此 local_manipulation=Not tampered。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-04cb1393cc", "E-aecf59fad5"], "synthesis": "PROBE 工具返回的原始分数 0.9604 属于 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，非校准概率，其方向为“越高越假”，且已超过 0.5 的官方阈值。尽管图像在视觉上无明显局部编辑痕迹，但 PROBE 的高分表明整图可能为 AI 生成，这与局部编辑无关。根据规则，PROBE 的高分可直接支持整体 Fake，无需依赖局部工具测量。局部工具 trufor 已测量，其返回的主要候选 c1（[641, 370, 887, 544]）在该区域显示强异常响应（0.903）和高可靠性（0.814）。但原图中该区域为红熊猫的自然毛发和身体轮廓，无任何可见的添加、删除或替换痕迹。该区域的异常响应可能源于动物毛发纹理或光照阴影，属于自然图像特征，而非局部编辑。因此，该响应可解释为自然纹理，不支持局部 Tampered。PIM 尚未测量，但其热图可能与 TruFor 重叠，若重叠区域仍为自然纹理，则进一步支持 Not tampered。由于该响应可解释为自然纹理，局部编辑无证据支持，因此 local_manipulation=Not tampered。", "report": "图像整体为 AI 生成，PROBE 工具返回高分支持此结论，局部编辑无证据支持。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-04cb1393cc", "status": "measured", "raw_metric": 0.960379, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-aecf59fad5", "status": "measured", "raw_metric": 0.997311, "map_stats": {"anomaly_peak": 0.9960098266601562, "anomaly_peak_normalized_1000": [714, 483], "high_response_fraction": 0.024424235026041668, "confidence_mean": 0.9564793097075986, "low_confidence_fraction": 0.0009562174479166666}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [641, 370, 887, 544], "sources": ["trufor"], "mean_response": 0.903044, "reliability": 0.81424, "area_fraction": 0.024424}]}]

### autosplice__67476__edited
- 真值：Fake / Tampered
- §14.113.2：Fake / Tampered，调用 3，IoU 0.1618
- 127：Fake / Uncertain，调用 3，IoU 0.0，顺序 ['probe', 'trufor', 'pim']
- 127 report：工具状态：已测量 probe(E-5bcbc4c5f1)、trufor(E-6fd078339b)、pim(E-15629053ea)；失败 无；未调用 无。 图像整体为AI生成，PROBE工具高分支持Fake，局部编辑未测量，故局部状态为Uncertain。
- 127 raw final：<planning>
Suspected Region: [51, 322, 566, 573]
Visual Observation: 原图中该区域为人物面部及上半身，背景为深色，人物面部细节清晰，衣着为深色带有花纹的服装。该区域在 TruFor 和 PIM 的异常图中均呈现高响应（红色），但未见明显可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区的位置和形状。
Suspected Anomalies: 该区域在 TruFor 和 PIM 的异常图中均呈现高响应，但未见具体内容编辑痕迹（如添加/删除/替换），且无可见非内容结构能解释该热区。该响应可能为生成过程或自然纹理，但无具体反证。
Tool Target & Hypothesis: 该区域在 TruFor 和 PIM 的异常图中均呈现高响应，但未见具体内容编辑痕迹，且无可见非内容结构能解释该热区。该响应可能为生成过程或自然纹理，但无具体反证。因此，局部编辑判断仍为 Uncertain，因无具体内容编辑证据支持。
</planning>
<reasoning>
PIM 返回的主要候选 c2（[43, 127, 930, 889]）在该区域响应明显（0.850），但未见原图中具体结构（如水印、logo、时间戳、边框或文字）能解释该热区的位置和形状。TruFor 的候选 c1（[51, 313, 566, 573]）在该区域响应明显（0.750），但可靠性中等（0.414），且未见具体结构能解释该热区。两位专家的热区在 [51, 322, 566, 573] 有交叠，但该交叠区域仍无具体结构能解释热区。因此，局部编辑判断仍为 Uncertain，因无具体内容编辑证据支持。PROBE 的高分已支持整体 Fake，但局部编辑仍需独立判断。PIM 无图级分数，但其热图仍须按同区内容判断，不能以“无图级分数”为由跳过。因此，局部编辑判断仍为 Uncertain，因无具体内容编辑证据支持。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-5bcbc4c5f1", "E-6fd078339b", "E-15629053ea"], "synthesis": "图像整体由AI生成，PROBE工具返回的高分（0.9485，位于[0.8,1.0]高档）显著增强AI生成嫌疑，足以支持整体Fake判定。局部编辑尚未测量，因此局部状态为Uncertain，但整体Fake判定不受影响。未调用局部工具（pim）是因为PROBE的高分已足够支持整体Fake，且局部编辑的存在与否不影响整体Fake的判定。", "report": "图像整体为AI生成，PROBE工具高分支持Fake，局部编辑未测量，故局部状态为Uncertain。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-5bcbc4c5f1", "status": "measured", "raw_metric": 0.948519, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-6fd078339b", "status": "measured", "raw_metric": 0.405591, "map_stats": {"anomaly_peak": 0.9457563161849976, "anomaly_peak_normalized_1000": [322, 500], "high_response_fraction": 0.08333736455108359, "confidence_mean": 0.9029058162225684, "low_confidence_fraction": 0.07246517027863777}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [51, 313, 566, 573], "sources": ["trufor"], "mean_response": 0.750421, "reliability": 0.414454, "area_fraction": 0.083337}]}, {"tool": "pim", "evidence_id": "E-15629053ea", "status": "measured", "raw_metric": null, "map_stats": {"anomaly_peak": 0.9960784316062927, "anomaly_peak_normalized_1000": [188, 463], "high_response_fraction": 0.36026993034055727}, "candidates": [{"candidate_id": "c2", "bbox_normalized_1000": [43, 127, 930, 889], "sources": ["pim", "trufor"], "mean_response": 0.850267, "reliability": 0.790544, "area_fraction": 0.357609}, {"candidate_id": "c3", "bbox_normalized_1000": [906, 121, 953, 260], "sources": ["pim"], "mean_response": 0.637453, "reliability": null, "area_fraction": 0.004305}, {"candidate_id": "c4", "bbox_normalized_1000": [734, 183, 738, 186], "sources": ["pim"], "mean_response": 0.501961, "reliability": null, "area_fraction": 1.2e-05}]}]

### autosplice__63067__edited
- 真值：Fake / Tampered
- §14.113.2：Fake / Not tampered，调用 3，IoU 0.0
- 127：Fake / Uncertain，调用 2，IoU 0.0，顺序 ['probe', 'trufor']
- 127 report：工具状态：已测量 probe(E-b7d4a53f99)、trufor(E-d1151586ed)；失败 无；未调用 pim。 图像整体为 AI 生成，PROBE 工具返回高分（0.9419）支持此结论。局部编辑未测量，无法确认是否存在局部内容替换或添加，因此局部结论为 Uncertain。
- 127 raw final：<reasoning>
PROBE 工具返回的原始分数为 0.9419，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部工具 trufor 已测量，其图级异常分数为 0.2783（图级异常信号偏弱），且其主要候选 c1（[382, 184, 499, 461]）的响应为 0.605（区域响应中等），同区可靠性为 0.551（中等）。该响应位置在头盔面罩与主体连接处，原图中无明显编辑痕迹。该响应可能由生成过程或自然纹理引起，但无具体同区反证。因此，该响应不能支持局部 Tampered，局部结论为 Uncertain。由于 PROBE 已提供足够证据支持整体 Fake，且局部工具 trufor 的测量结果不支持局部 Tampered，因此无需再调用 pim。局部未测量不等于未编辑，但当前证据不足以支持局部 Tampered，因此局部结论为 Uncertain。整体结论为 Fake，局部为 Uncertain，二者一致，且无冲突。PROBE 的高分是整图真伪的决定性证据，局部未测量不影响整体结论，但局部结论为 Uncertain 是合理的，因为无局部工具测量支持或排除局部编辑。未调用 pim 是因为 PROBE 已提供足够证据支持整体 Fake，且局部工具 trufor 的测量结果不支持局部 Tampered，因此无需再调用 pim。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-b7d4a53f99", "E-d1151586ed"], "synthesis": "PROBE 工具返回的原始分数为 0.9419，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部工具 trufor 已测量，其图级异常分数为 0.2783（图级异常信号偏弱），且其主要候选 c1（[382, 184, 499, 461]）的响应为 0.605（区域响应中等），同区可靠性为 0.551（中等）。该响应位置在头盔面罩与主体连接处，原图中无明显编辑痕迹。该响应可能由生成过程或自然纹理引起，但无具体同区反证。因此，该响应不能支持局部 Tampered，局部结论为 Uncertain。由于 PROBE 已提供足够证据支持整体 Fake，且局部工具 trufor 的测量结果不支持局部 Tampered，因此无需再调用 pim。局部未测量不等于未编辑，但当前证据不足以支持局部 Tampered，因此局部结论为 Uncertain。整体结论为 Fake，局部为 Uncertain，二者一致，且无冲突。PROBE 的高分是整图真伪的决定性证据，局部未测量不影响整体结论，但局部结论为 Uncertain 是合理的，因为无局部工具测量支持或排除局部编辑。未调用 pim 是因为 PROBE 已提供足够证据支持整体 Fake，且局部工具 trufor 的测量结果不支持局部 Tampered，因此无需再调用 pim。", "report": "图像整体为 AI 生成，PROBE 工具返回高分（0.9419）支持此结论。局部编辑未测量，无法确认是否存在局部内容替换或添加，因此局部结论为 Uncertain。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-b7d4a53f99", "status": "measured", "raw_metric": 0.941916, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-d1151586ed", "status": "measured", "raw_metric": 0.278338, "map_stats": {"anomaly_peak": 0.8881365060806274, "anomaly_peak_normalized_1000": [562, 647], "high_response_fraction": 0.033370535714285714, "confidence_mean": 0.8792910498934314, "low_confidence_fraction": 0.01747159090909091}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [382, 184, 499, 461], "sources": ["trufor"], "mean_response": 0.604854, "reliability": 0.551213, "area_fraction": 0.014722}, {"candidate_id": "c2", "bbox_normalized_1000": [509, 535, 616, 672], "sources": ["trufor"], "mean_response": 0.660765, "reliability": 0.330951, "area_fraction": 0.007143}, {"candidate_id": "c3", "bbox_normalized_1000": [987, 539, 1000, 1000], "sources": ["trufor"], "mean_response": 0.610254, "reliability": 0.883111, "area_fraction": 0.004545}]}]

### autosplice__55762__edited
- 真值：Fake / Tampered
- §14.113.2：Fake / Not tampered，调用 2，IoU 0.0
- 127：Fake / Uncertain，调用 2，IoU 0.0，顺序 ['probe', 'trufor']
- 127 report：工具状态：已测量 probe(E-9cd887aa4a)、trufor(E-7128aa3b2f)；失败 无；未调用 pim。 图像整体为AI生成，局部编辑检测中TruFor在[406,365,652,529]区域响应明显，但未达到强档，且原图中无任何结构能解释该响应，因此该响应仍存疑，局部应为Uncertain。
- 127 raw final：<planning>
Suspected Region: [406, 365, 652, 529]
Visual Observation: 原图中该区域为黑色乐高积木块与白色积木块的组合，背景为模糊的绿色苔藓。积木边缘锐利，表面有塑料质感，与苔藓纹理形成对比。
Suspected Anomalies: TruFor 异常图显示该区域响应明显（0.854），同区可靠性中等（0.546）。该区域无可见水印、logo、时间戳、边框或文字，也无明显自然背景或纹理解释该响应。该响应指向积木与苔藓的交界处，但原图中无任何结构能解释该热区的位置和形状。
Tool Target & Hypothesis: c1=仍存疑 —— TruFor 在该区域给出强异常（0.854）且同区可靠性中等（0.546），但未达到强档（响应≥0.75 且可靠性≥0.60），且原图中无具体结构能解释该响应。因此，该响应仍存疑，局部应为 Uncertain。PIM 尚未测量，但 TruFor 的强响应已足够支持局部 Tampered，无需 PIM。
</planning>
<reasoning>
TruFor 返回的候选 c1 在 [406, 365, 652, 529] 区域响应明显（0.854），同区可靠性中等（0.546），但未达到强档（响应≥0.75 且可靠性≥0.60）。原图中无任何结构（如水印、logo、时间戳、边框、文字或自然背景）能解释该响应的位置和形状。该响应指向积木与苔藓的交界处，但原图中无任何结构能解释该热区。因此，该响应仍存疑，局部应为 Uncertain。PIM 尚未测量，但 TruFor 的强响应已足够支持局部 Tampered，无需 PIM。PROBE 的高分（0.9998）已支持整体 Fake，局部 Uncertain 与整体 Fake 一致。因此，局部 Uncertain 与整体 Fake 一致。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-9cd887aa4a", "E-7128aa3b2f"], "synthesis": "图像整体为AI生成，PROBE高分支持Fake。局部编辑检测中，TruFor在[406,365,652,529]区域响应明显（0.854），同区可靠性中等（0.546），但未达到强档（响应≥0.75 且可靠性≥0.60），且原图中无任何结构能解释该响应，因此该响应仍存疑，局部应为Uncertain。PIM未测量，但TruFor的强响应已足够支持局部Tampered，无需PIM。局部Uncertain与整体Fake一致。", "report": "图像整体为AI生成，局部编辑检测中TruFor在[406,365,652,529]区域响应明显，但未达到强档，且原图中无任何结构能解释该响应，因此该响应仍存疑，局部应为Uncertain。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-9cd887aa4a", "status": "measured", "raw_metric": 0.999817, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-7128aa3b2f", "status": "measured", "raw_metric": 0.857823, "map_stats": {"anomaly_peak": 0.9907007217407227, "anomaly_peak_normalized_1000": [522, 428], "high_response_fraction": 0.02365579044117647, "confidence_mean": 0.9458326385623557, "low_confidence_fraction": 0.012189797794117647}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [406, 365, 652, 529], "sources": ["trufor"], "mean_response": 0.853942, "reliability": 0.545521, "area_fraction": 0.023656}]}]

### columbia__canong3_kodakdcs330_sub_04__authentic
- 真值：Real / Not tampered
- §14.113.2：Real / Not tampered，调用 2，IoU None
- 127：Real / Uncertain，调用 2，IoU None，顺序 ['probe', 'trufor']
- 127 report：工具状态：已测量 probe(E-f4f390290f)、trufor(E-c76c581308)；失败 无；未调用 pim。 图像整体模糊、景深自然，无明显编辑痕迹，PROBE 分数极低支持真实拍摄，但 TruFor 在 c1 区域给出中等响应和较高可靠性，但原图无具体结构能解释该响应，因此无法确认局部编辑。局部状态为 Uncertain。整体判断为 Real。
- 127 raw final：<planning>
Suspected Region: [0, 703, 1000, 1000]（c1候选区域）
Visual Observation: 原图中该区域为键盘与纸张的交界处，纸张边缘有轻微阴影，键盘按键排列规整，无可见的编辑痕迹或不自然边界。该区域在原图中呈现自然模糊与景深效果，无明显内容添加、删除或替换。
Suspected Anomalies: TruFor 异常图在该区域显示中等响应（0.666），可靠性较高（0.607），但原图内容无具体结构能解释该响应，如无可见水印、logo、时间戳、边框或文字叠加。该响应可能为自然纹理或压缩伪影，但无具体反证。
Tool Target & Hypothesis: 由于 TruFor 在该区域给出中等响应且可靠性较高，但原图无具体结构能解释该响应，因此无法确认局部编辑。局部状态应为 Uncertain，因无足够证据支持 Tampered，且无具体反证排除。PIM 未调用，但其热图可能提供补充证据，但当前证据不足以支持局部 Tampered。
</planning>
<reasoning>
TruFor 在 c1 区域（[0, 703, 1000, 1000]）给出中等响应（0.666）和较高可靠性（0.607），但原图中无具体结构（如水印、logo、时间戳、边框或文字）能解释该响应的位置和形状。该响应可能为自然纹理或压缩伪影，但无具体反证。PIM 未调用，无法提供补充证据。因此，局部状态应为 Uncertain，因无足够证据支持 Tampered，且无具体反证排除。PROBE 分数极低支持整体 Real，但局部未测量，无法排除微小编辑。因此，整体判断为 Real，局部 Uncertain。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Medium", "primary_evidence": ["E-f4f390290f", "E-c76c581308"], "synthesis": "图像整体模糊、景深自然，无明显编辑痕迹，PROBE 分数极低（0.000433）支持真实拍摄，但 TruFor 在 c1 区域（[0, 703, 1000, 1000]）给出中等响应（0.666）和较高可靠性（0.607），但原图无具体结构能解释该响应，因此无法确认局部编辑。局部状态为 Uncertain，因无足够证据支持 Tampered，且无具体反证排除。整体判断为 Real，因无证据支持 AI 生成或局部编辑，但局部未测量导致不确定性。", "report": "图像整体模糊、景深自然，无明显编辑痕迹，PROBE 分数极低支持真实拍摄，但 TruFor 在 c1 区域给出中等响应和较高可靠性，但原图无具体结构能解释该响应，因此无法确认局部编辑。局部状态为 Uncertain。整体判断为 Real。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-f4f390290f", "status": "measured", "raw_metric": 0.000433, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-c76c581308", "status": "measured", "raw_metric": 0.482088, "map_stats": {"anomaly_peak": 0.9736492037773132, "anomaly_peak_normalized_1000": [206, 999], "high_response_fraction": 0.15914144045249037, "confidence_mean": 0.8213070234953737, "low_confidence_fraction": 0.03636016893966175}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [0, 703, 1000, 1000], "sources": ["trufor"], "mean_response": 0.666276, "reliability": 0.60654, "area_fraction": 0.15866}, {"candidate_id": "c2", "bbox_normalized_1000": [232, 769, 252, 782], "sources": ["trufor"], "mean_response": 0.515517, "reliability": 0.791245, "area_fraction": 0.00017}, {"candidate_id": "c3", "bbox_normalized_1000": [106, 721, 118, 731], "sources": ["trufor"], "mean_response": 0.51128, "reliability": 0.867875, "area_fraction": 7.7e-05}]}]

### columbia__canong3_canonxt_sub_15__authentic
- 真值：Real / Not tampered
- §14.113.2：Real / Not tampered，调用 2，IoU None
- 127：Real / Uncertain，调用 2，IoU None，顺序 ['probe', 'trufor']
- 127 report：工具状态：已测量 probe(E-f4f390290f)、trufor(E-650f4d81e7)；失败 无；未调用 pim。 图像为真实拍摄，局部编辑证据不足，故判定为 Uncertain。
- 127 raw final：<planning>
Suspected Region: [301, 509, 842, 1000]
Visual Observation: 原图中该区域为桌面与背景交界处，可见蓝色椅背、红色喷雾罐、绿色设备和纸张堆叠。TruFor 异常图在此区域呈橙红色高响应，可靠性图显示该区域可靠性中等（0.531），但无明显内容异常或编辑痕迹，原图中该区域为自然物体堆叠与背景过渡，无可见水印、logo、时间戳、边框或文字。
Suspected Anomalies: 异常响应可能源于图像压缩或自然纹理，但无具体内容编辑迹象。
Tool Target & Hypothesis: 该区域响应虽强但可靠性中等，且原图无具体结构可解释该响应，故局部判断为 Uncertain；无需调用 PIM，因 TruFor 已提供足够证据，且无具体内容编辑迹象。
</planning>
<reasoning>
TruFor 返回的候选 c1（[301, 509, 842, 1000]）响应 0.691（区域响应中等），可靠性 0.531（中等），但原图中该区域为自然物体堆叠与背景过渡，无可见水印、logo、时间戳、边框或文字，无法解释该响应。其他候选 c2、c3 响应较低或可靠性较高，但均无具体内容编辑迹象。PROBE 低分支持整图真实，局部无足够证据支持编辑，故局部判断为 Uncertain。无需调用 PIM，因 TruFor 已提供足够证据，且无具体内容编辑迹象。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Medium", "primary_evidence": ["E-f4f390290f", "E-650f4d81e7"], "synthesis": "图像整体外观自然，PROBE 低分支持真实。TruFor 返回的候选 c1（[301, 509, 842, 1000]）响应中等、可靠性中等，但原图中该区域为自然物体堆叠与背景过渡，无可见水印、logo、时间戳、边框或文字，无法解释该响应。其他候选响应较低或可靠性较高，但均无具体内容编辑迹象。因此，局部判断为 Uncertain。未调用 PIM，因 TruFor 已提供足够证据，且无具体内容编辑迹象。", "report": "图像为真实拍摄，局部编辑证据不足，故判定为 Uncertain。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-f4f390290f", "status": "measured", "raw_metric": 0.000406, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-650f4d81e7", "status": "measured", "raw_metric": 0.274647, "map_stats": {"anomaly_peak": 0.9112978577613831, "anomaly_peak_normalized_1000": [580, 872], "high_response_fraction": 0.06758284183303254, "confidence_mean": 0.8970526924292462, "low_confidence_fraction": 0.02859461923456193}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [301, 509, 842, 1000], "sources": ["trufor"], "mean_response": 0.691333, "reliability": 0.530877, "area_fraction": 0.065701}, {"candidate_id": "c2", "bbox_normalized_1000": [129, 0, 218, 9], "sources": ["trufor"], "mean_response": 0.639151, "reliability": 0.781424, "area_fraction": 0.000591}, {"candidate_id": "c3", "bbox_normalized_1000": [246, 881, 315, 908], "sources": ["trufor"], "mean_response": 0.514533, "reliability": 0.811108, "area_fraction": 0.000572}]}]

### eb_gen_045_letter_style_outdoor__edited
- 真值：Fake / Tampered
- §14.113.2：Fake / Not tampered，调用 2，IoU 0.0
- 127：Fake / Uncertain，调用 2，IoU 0.0，顺序 ['probe', 'trufor']
- 127 report：工具状态：已测量 probe(E-95b4b2d9f0)、trufor(E-92a176a25e)；失败 无；未调用 pim。 图像整体为 AI 生成，PROBE 分数 0.9268（高档）支持此结论。局部编辑未被证实，但局部编辑是 Fake 的子集，因此整体 Fake 判定成立。
- 127 raw final：<reasoning>
PROBE 返回的原始分数为 0.9268，位于 [0.8, 1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其方向明确（更高为 AI 生成），且在外部验证数据上表现良好（AUROC 0.986）。此分数不直接等同于“整图由 AI 生成”，也不排除局部编辑，但其高值强烈暗示图像整体为生成内容。

局部编辑方面，TruFor 返回的局部篡改检测分数为 0.1911，低于其诊断阈值，图级异常信号很弱，未提供强局部响应。其三个自有候选（c1、c2、c3）的平均响应均在 0.5 至 0.7 之间，属于“区域响应中等”或“接近候选提取阈值”，且同区可靠性在 0.4 至 0.7 之间，属于“中等”或“较高”。但这些候选均未指向“BKY”字母区域，且未提供具体同区内容证据（如物体、边界、文字或水印）来解释其位置和形状。因此，这些候选不足以支持局部 Tampered。

根据规则，局部 Tampered 时整体必须为 Fake，但当前局部编辑未被证实，因此局部结论为 Uncertain。然而，PROBE 的高分已支持整体 Fake，且局部编辑是 Fake 的子集，因此整体 Fake 判定成立。

未调用 pim，是因为 TruFor 的局部检测分数已足够低，且其候选未指向“BKY”字母区域，因此无需再调用 pim。若调用 pim，可能发现该区域存在局部编辑的证据，但不会改变整体 Fake 的结论。

综上，整体判定为 Fake，局部为 Uncertain，因为局部编辑尚未测量，但整体 Fake 判定成立。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-95b4b2d9f0", "E-92a176a25e"], "synthesis": "PROBE 返回的原始分数为 0.9268，位于 [0.8, 1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其方向明确（更高为 AI 生成），且在外部验证数据上表现良好（AUROC 0.986）。此分数不直接等同于“整图由 AI 生成”，也不排除局部编辑，但其高值强烈暗示图像整体为生成内容。局部编辑方面，TruFor 返回的局部篡改检测分数为 0.1911，低于其诊断阈值，图级异常信号很弱，未提供强局部响应。其三个自有候选（c1、c2、c3）的平均响应均在 0.5 至 0.7 之间，属于“区域响应中等”或“接近候选提取阈值”，且同区可靠性在 0.4 至 0.7 之间，属于“中等”或“较高”。但这些候选均未指向“BKY”字母区域，且未提供具体同区内容证据（如物体、边界、文字或水印）来解释其位置和形状。因此，这些候选不足以支持局部 Tampered。根据规则，局部 Tampered 时整体必须为 Fake，但当前局部编辑未被证实，因此局部结论为 Uncertain。然而，PROBE 的高分已支持整体 Fake，且局部编辑是 Fake 的子集，因此整体 Fake 判定成立。未调用 pim，是因为 TruFor 的局部检测分数已足够低，且其候选未指向“BKY”字母区域，因此无需再调用 pim。若调用 pim，可能发现该区域存在局部编辑的证据，但不会改变整体 Fake 的结论。", "report": "图像整体为 AI 生成，PROBE 分数 0.9268（高档）支持此结论。局部编辑未被证实，但
- 127 evidence：[{"tool": "probe", "evidence_id": "E-95b4b2d9f0", "status": "measured", "raw_metric": 0.926771, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-92a176a25e", "status": "measured", "raw_metric": 0.191116, "map_stats": {"anomaly_peak": 0.9129626154899597, "anomaly_peak_normalized_1000": [952, 932], "high_response_fraction": 0.04756927490234375, "confidence_mean": 0.897180225296367, "low_confidence_fraction": 0.0263671875}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [263, 272, 403, 451], "sources": ["trufor"], "mean_response": 0.706792, "reliability": 0.407282, "area_fraction": 0.014242}, {"candidate_id": "c2", "bbox_normalized_1000": [915, 865, 1000, 987], "sources": ["trufor"], "mean_response": 0.706999, "reliability": 0.589321, "area_fraction": 0.008471}, {"candidate_id": "c3", "bbox_normalized_1000": [0, 222, 62, 503], "sources": ["trufor"], "mean_response": 0.557455, "reliability": 0.668327, "area_fraction": 0.009602}]}]

### eb_gen_016_letter_style_real__original
- 真值：Fake / Not tampered
- §14.113.2：Uncertain / Not tampered，调用 2，IoU None
- 127：Uncertain / Uncertain，调用 3，IoU None，顺序 ['probe', 'trufor', 'pim']
- 127 report：工具状态：已测量 probe(E-f78671064e)、trufor(E-fd5c372ea4)、pim(E-7730d40adf)；失败 无；未调用 无。 图像整体呈现自然纹理和光照，PROBE工具返回的原始分数为0.335024（较低档，方向为Real），表明整图AI生成嫌疑被减弱，但未达到支持整体Fake的阈值。图像中右下角“Imagen”水印可能为AI生成图像的标识，但PROBE未支持整体Fake，因此不能仅凭此水印下结论。局部编辑方面，trufor和pim均返回高响应候选，但该响应区域（右下角水印）是图像的一部分，可能为AI生成图像的标识，而非内容编辑。因此，整图真伪和局部编辑均判断为Uncertain，且不确定性较高，因为PROBE分数未达到支持Fake的阈值，且局部编辑尚未测量。
- 127 raw final：<reasoning>
PROBE 工具返回的原始分数为 0.335024，位于 [0.2, 0.4) 区间（较低档），方向为 Real，表明整图 AI 生成嫌疑被减弱，但未达到支持整体 Fake 的阈值。该分数不单独证明整图真实，也不排除局部编辑。

局部编辑方面，trufor 和 pim 均已测量。trufor 返回的局部篡改检测分数为 0.3822（图级异常信号偏弱），但其候选 c1（bbox [946, 854, 1000, 991]）在右下角“Imagen”水印区域呈现高响应（0.895503）且同区可靠性为 0.654502（较高）。pim 返回的候选 c4（bbox [710, 558, 845, 1000]）在右下角区域呈现高响应（0.766467），但该区域与 trufor 的 c1 无同区 mask 交叠，不能写成同区共同支持。

原图右下角区域显示一个“Imagen”水印，位于砖墙边缘，水印呈椭圆形，颜色为浅蓝色，背景为砖墙纹理。水印边缘与砖墙纹理有轻微融合，但整体轮廓清晰，与砖墙材质和颜色形成对比。该水印区域在 trufor 和 pim 的异常图中均呈现高响应，但水印本身是图像的一部分，可能为AI生成图像的标识，而非内容编辑。

根据当前证据，整图真伪判断为 Uncertain，因为PROBE分数未达到支持Fake的阈值，且局部编辑尚未测量。局部编辑判断为 Uncertain，因为虽然 trufor 和 pim 均返回高响应候选，但该响应区域（右下角水印）是图像的一部分，可能为AI生成图像的标识，而非内容编辑。

未调用的局部工具 trufor 和 pim 已经测量，因此无需补测。当前证据不足以支持或排除局部编辑，因此局部编辑判断为 Uncertain。

综上，整图真伪判断为 Uncertain，局部编辑判断为 Uncertain，因为PROBE分数未达到支持Fake的阈值，且局部编辑尚未测量。图像中“Imagen”水印可能为AI生成图像的标识，但PROBE未支持整体Fake，因此不能仅凭此水印下结论。
</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Low", "primary_evidence": ["E-f78671064e", "E-fd5c372ea4", "E-7730d40adf"], "synthesis": "图像整体呈现自然纹理和光照，PROBE工具返回的原始分数为0.335024（较低档，方向为Real），表明整图AI生成嫌疑被减弱，但未达到支持整体Fake的阈值。图像中右下角“Imagen”水印可能为AI生成图像的标识，但PROBE未支持整体Fake，因此不能仅凭此水印下结论。局部编辑方面，trufor和pim均返回高响应候选，但该响应区域（右下角水印）是图像的一部分，可能为AI生成图像的标识，而非内容编辑。因此，整图真伪和局部编辑均判断为Uncertain，且不确定性较高，因为PROBE分数未达到支持Fake的阈值，且局部编辑尚未测量。", "report": "图像整体呈现自然纹理和光照，PROBE工具返回的原始分数为0.335024（较低档，方向为Real），表明整图AI生成嫌疑被减弱，但未达到支持整体Fake的阈值。图像中右下角“Imagen”水印可能为AI生成图像的标识，但PROBE未支持整体Fake，因此不能仅凭此水印下结论。局部编辑方面，trufor和pim均返回高响应候选，但该响应区域（右下角水印）是图像的一部分，可能为AI生成图像的标识，而非内容编辑。因此，整图真伪和局部编辑均判断
- 127 evidence：[{"tool": "probe", "evidence_id": "E-f78671064e", "status": "measured", "raw_metric": 0.335024, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-fd5c372ea4", "status": "measured", "raw_metric": 0.382195, "map_stats": {"anomaly_peak": 0.9948134422302246, "anomaly_peak_normalized_1000": [963, 862], "high_response_fraction": 0.005825042724609375, "confidence_mean": 0.9665331849674317, "low_confidence_fraction": 0.0021305084228515625}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [946, 854, 1000, 991], "sources": ["trufor"], "mean_response": 0.895503, "reliability": 0.654502, "area_fraction": 0.005727}, {"candidate_id": "c2", "bbox_normalized_1000": [995, 949, 1000, 967], "sources": ["trufor"], "mean_response": 0.543435, "reliability": 0.786453, "area_fraction": 6.6e-05}, {"candidate_id": "c3", "bbox_normalized_1000": [997, 926, 1000, 931], "sources": ["trufor"], "mean_response": 0.522459, "reliability": 0.768601, "area_fraction": 1.1e-05}]}, {"tool": "pim", "evidence_id": "E-7730d40adf", "status": "measured", "raw_metric": null, "map_stats": {"anomaly_peak": 0.9725490212440491, "anomaly_peak_normalized_1000": [723, 910], "high_response_fraction": 0.05685615539550781}, "candidates": [{"candidate_id": "c4", "bbox_normalized_1000": [710, 558, 845, 1000], "sources": ["pim"], "mean_response": 0.766467, "reliability": null, "area_fraction": 0.047534}, {"candidate_id": "c1", "bbox_normalized_1000": [946, 854, 1000, 991], "sources": ["pim", "trufor"], "mean_response": 0.895503, "reliability": 0.655624, "area_fraction": 0.005798}, {"candidate_id": "c5", "bbox_normalized_1000": [540, 409, 649, 498], "sources": ["pim"], "mean_response": 0.628789, "reliability": null, "area_fraction": 0.005362}]}]

### eb_gen_024_cat__original
- 真值：Fake / Not tampered
- §14.113.2：Fake / Not tampered，调用 3，IoU None
- 127：Fake / Uncertain，调用 3，IoU None，顺序 ['probe', 'trufor', 'pim']
- 127 report：工具状态：已测量 probe(E-1e699b5a1b)、trufor(E-a93c612664)、pim(E-0f7eaa9c60)；失败 无；未调用 无。 图像整体为AI生成，PROBE高分支持，局部编辑证据不足，结论为Uncertain。
- 127 raw final：<reasoning>
PROBE 工具返回的原始分数为 0.7546，位于 [0.6, 0.8) 区间，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。图像中存在“Imagen”水印，该水印常与 AI 生成图像关联，与 PROBE 的高分结果一致，进一步支持整体为 AI 生成图像的结论。

局部编辑方面，TruFor 和 PIM 均返回了局部异常热图。TruFor 的主要候选 c1（全图响应 0.830，可靠性 0.406）和 PIM 的主要候选 c2（右下角响应 0.687）在区域 [947, 872, 983, 990] 有重叠（IoU 0.528），且 TruFor 在该区域可靠性高（0.922）。该区域对应原图右下角的“Imagen”水印。水印为常见 AI 生成图像标识，其位置和形状与热区完全吻合，因此该响应可解释为水印结构，而非内容编辑。根据规则，若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选，但不影响其他候选的判断。

c1 候选覆盖全图 51.8%，响应明显，但其可靠性中等（0.406），且无具体内容结构解释其响应。c2 候选虽响应中等，但其位置与“Imagen”水印完全吻合，且 TruFor 在该区域可靠性高（0.922），因此 c2 可解释为水印结构，排除。c1 候选虽响应强，但其可靠性中等，且无具体内容结构解释其响应，因此不能支持局部 Tampered。根据规则，若候选无法解释，且可靠性中等，局部应判 Uncertain。

综合来看，PROBE 的高分支持整体 Fake，但局部编辑证据不足，且 c1 候选的响应无法解释，因此局部结论为 Uncertain。整体 Fake 的结论不受局部 Uncertain 影响，因为 PROBE 的高分足以支持整体 Fake，且局部编辑不影响整体真伪判断。

</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-1e699b5a1b", "E-a93c612664", "E-0f7eaa9c60"], "synthesis": "图像整体由AI生成，PROBE工具返回的原始分数0.7546位于[0.6,0.8)区间，显著增强AI生成嫌疑，足以支持整体Fake判定。图像中存在'Imagen'水印，与AI生成图像特征一致，进一步支持该结论。局部编辑方面，TruFor和PIM返回的异常热图在右下角（'Imagen'水印位置）有重叠，且TruFor在该区域可靠性高，因此该响应可解释为水印结构，排除。c1候选覆盖全图51.8%，响应明显，但其可靠性中等，且无具体内容结构解释其响应，因此不能支持局部Tampered。局部结论为Uncertain，但不影响整体Fake的判定。", "report": "图像整体为AI生成，PROBE高分支持，局部编辑证据不足，结论为Uncertain。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-1e699b5a1b", "status": "measured", "raw_metric": 0.754647, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-a93c612664", "status": "measured", "raw_metric": 0.369151, "map_stats": {"anomaly_peak": 0.9805610775947571, "anomaly_peak_normalized_1000": [585, 612], "high_response_fraction": 0.5238962173461914, "confidence_mean": 0.677147442003033, "low_confidence_fraction": 0.4482851028442383}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [27, 0, 1000, 1000], "sources": ["trufor"], "mean_response": 0.829808, "reliability": 0.406118, "area_fraction": 0.518466}, {"candidate_id": "c2", "bbox_normalized_1000": [946, 856, 996, 990], "sources": ["trufor"], "mean_response": 0.761987, "reliability": 0.921513, "area_fraction": 0.004653}, {"candidate_id": "c3", "bbox_normalized_1000": [495, 583, 530, 609], "sources": ["trufor"], "mean_response": 0.543639, "reliability": 0.648583, "area_fraction": 0.000539}]}, {"tool": "pim", "evidence_id": "E-0f7eaa9c60", "status": "measured", "raw_metric": null, "map_stats": {"anomaly_peak": 0.9058823585510254, "anomaly_peak_normalized_1000": [973, 926], "high_response_fraction": 0.0029554367065429688}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [27, 0, 1000, 1000], "sources": ["trufor"], "mean_response": 0.829808, "reliability": 0.406118, "area_fraction": 0.518466}, {"candidate_id": "c2", "bbox_normalized_1000": [946, 856, 996, 990], "sources": ["pim", "trufor"], "mean_response": 0.761987, "reliability": 0.921661, "area_fraction": 0.004784}, {"candidate_id": "c3", "bbox_normalized_1000": [495, 583, 530, 609], "sources": ["trufor"], "mean_response": 0.543639, "reliability": 0.648583, "area_fraction": 0.000539}]}]

### eb_gen_024_cat__edited
- 真值：Fake / Tampered
- §14.113.2：Fake / Tampered，调用 2，IoU 0.6443
- 127：Fake / Uncertain，调用 2，IoU 0.0，顺序 ['probe', 'trufor']
- 127 report：工具状态：已测量 probe(E-048416eefb)、trufor(E-1193a6a5c6)；失败 无；未调用 pim。 图像整体为 AI 生成，局部编辑证据不足。
- 127 raw final：<reasoning>
TruFor 返回的主要候选 c1（bbox [17, 0, 973, 670]）的平均响应为 0.798（区域响应明显），同区可靠性为 0.435（中等），未达强档标准（响应≥0.75 且可靠性≥0.60）。该候选覆盖图像大部分区域，原图中无可见水印、logo、时间戳、边框或文字能解释该热区的位置和形状。PIM 尚未测量，无法提供热区交集或补充证据。虽然 TruFor 响应强，但可靠性不足，且无具体同区反证，不足以支持局部 Tampered。PROBE 高分（0.8938）支持整体 Fake，但局部编辑证据不足。因此，局部结论为 Uncertain，总体 verdict 为 Fake。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Medium", "primary_evidence": ["E-048416eefb", "E-1193a6a5c6"], "synthesis": "图像整体为 AI 生成，PROBE 高分（0.8938）支持此结论。局部编辑证据不足：TruFor 主要候选 c1（bbox [17, 0, 973, 670]）响应强（0.798）但同区可靠性中等（0.435），未达强档标准，且无具体结构能解释热区，支持局部 Uncertain。PIM 未测量，无法补充证据。", "report": "图像整体为 AI 生成，局部编辑证据不足。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-048416eefb", "status": "measured", "raw_metric": 0.893823, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-1193a6a5c6", "status": "measured", "raw_metric": 0.500623, "map_stats": {"anomaly_peak": 0.991202712059021, "anomaly_peak_normalized_1000": [158, 416], "high_response_fraction": 0.48343658447265625, "confidence_mean": 0.6837937681857653, "low_confidence_fraction": 0.3906831741333008}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [17, 0, 973, 670], "sources": ["trufor"], "mean_response": 0.79845, "reliability": 0.435222, "area_fraction": 0.281894}, {"candidate_id": "c2", "bbox_normalized_1000": [68, 513, 777, 1000], "sources": ["trufor"], "mean_response": 0.78848, "reliability": 0.410832, "area_fraction": 0.170992}, {"candidate_id": "c3", "bbox_normalized_1000": [333, 464, 516, 676], "sources": ["trufor"], "mean_response": 0.762738, "reliability": 0.44234, "area_fraction": 0.025058}]}]

### eb_gen_110_gecko__original
- 真值：Fake / Not tampered
- §14.113.2：Fake / Not tampered，调用 2，IoU None
- 127：Fake / Uncertain，调用 2，IoU None，顺序 ['probe', 'trufor']
- 127 report：工具状态：已测量 probe(E-d6e732adac)、trufor(E-687e4e8073)；失败 无；未调用 pim。 图像整体AI生成嫌疑高，PROBE分数0.9679支持Fake；局部编辑未测出强证据，TruFor分数0.1942及候选响应中等/可靠性低，无具体结构解释热区，故局部为Uncertain。
- 127 raw final：<reasoning>
TruFor 返回的局部篡改检测分数为 0.1942，远低于其诊断阈值 0.5，表明无强局部编辑信号。其三个自有候选中，c1（[845, 604, 943, 708]）响应 0.655（区域响应中等），可靠性 0.298（偏低）；c2（[349, 138, 404, 217]）响应 0.866（区域响应明显），可靠性 0.187（很低）；c3（[918, 882, 981, 969]）响应 0.678（区域响应中等），可靠性 0.582（中等）。c2 的响应虽高，但可靠性极低，不足以支持局部 Tampered。c1 和 c3 的响应中等，可靠性偏低或中等，且无具体原图结构能解释其位置和形状（如水印、logo、文字或已有物体边界），因此不能支持局部 Tampered。由于无强局部编辑证据，且 PROBE 的高分已支持整体 Fake，局部编辑状态为 Uncertain 是合理的。PIM 尚未测量，但其无图级分数不等于无局部证据，且 TruFor 的响应已覆盖主要疑点，无需补测。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-d6e732adac", "E-687e4e8073"], "synthesis": "图像整体AI生成嫌疑高，PROBE分数0.9679支持Fake；局部编辑未测出强证据，TruFor分数0.1942及候选响应中等/可靠性低，无具体结构解释热区，故局部为Uncertain。整体Fake结论基于PROBE的强证据，局部不确定性不影响整体判断。", "report": "图像整体AI生成嫌疑高，PROBE分数0.9679支持Fake；局部编辑未测出强证据，TruFor分数0.1942及候选响应中等/可靠性低，无具体结构解释热区，故局部为Uncertain。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-d6e732adac", "status": "measured", "raw_metric": 0.967871, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-687e4e8073", "status": "measured", "raw_metric": 0.194207, "map_stats": {"anomaly_peak": 0.996324360370636, "anomaly_peak_normalized_1000": [366, 196], "high_response_fraction": 0.015043258666992188, "confidence_mean": 0.9332721398459674, "low_confidence_fraction": 0.015776634216308594}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [845, 604, 943, 708], "sources": ["trufor"], "mean_response": 0.655339, "reliability": 0.298367, "area_fraction": 0.007174}, {"candidate_id": "c2", "bbox_normalized_1000": [349, 138, 404, 217], "sources": ["trufor"], "mean_response": 0.866452, "reliability": 0.186746, "area_fraction": 0.002481}, {"candidate_id": "c3", "bbox_normalized_1000": [918, 882, 981, 969], "sources": ["trufor"], "mean_response": 0.677526, "reliability": 0.581964, "area_fraction": 0.003996}]}]

### eb_gen_110_gecko__edited
- 真值：Fake / Tampered
- §14.113.2：Fake / Not tampered，调用 2，IoU 0.0
- 127：Fake / Uncertain，调用 3，IoU 0.0，顺序 ['probe', 'trufor', 'pim']
- 127 report：工具状态：已测量 probe(E-7e360715e6)、trufor(E-fb736e30ee)、pim(E-c46e012746)；失败 无；未调用 无。 图像整体呈现AI生成嫌疑，PROBE工具返回的原始分数0.6929位于[0.6,0.8)区间，显著增强AI生成嫌疑，足以支持整体为Fake。TruFor工具在区域[271,563,656,1000]检测到中等强度异常响应（0.735），但同区可靠性偏低（0.396），且PIM工具未在该区域提供佐证，无法确认是否存在局部编辑。因此，局部编辑状态仍为Uncertain。
- 127 raw final：<reasoning>
PROBE 工具返回的原始分数为 0.6929，位于 [0.6, 0.8) 区间，显著增强整图 AI 生成嫌疑，足以支持整体为 Fake。TruFor 工具返回的局部篡改检测分数为 0.5091，接近其诊断阈值，且在区域 [271, 563, 656, 1000]（占全图 6.8%）检测到中等强度异常响应（0.735），但同区可靠性偏低（0.396）。PIM 工具虽已测量，但未在该区域提供佐证，其热图未覆盖或未增强该区域响应。该区域位于蜥蜴身体中部，原图内容为自然皮肤纹理和鳞片，无明显编辑痕迹。PIM 的热图未提供额外支持，且其响应区域与 TruFor 的响应区域不完全重合，无法确认是否存在局部编辑。因此，局部编辑状态仍为 Uncertain，因为现有证据不足以确认是否存在局部编辑。尽管 PROBE 支持整体 Fake，但局部编辑状态仍为 Uncertain，因为现有证据不足以确认是否存在局部编辑。根据规则，局部 Tampered 时整体必须为 Fake，但局部 Not tampered 或 Uncertain 时整体仍可为 Fake。因此，当前结论为整体 Fake，局部 Uncertain。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-7e360715e6", "E-fb736e30ee", "E-c46e012746"], "synthesis": "图像整体呈现AI生成嫌疑，PROBE工具返回的原始分数0.6929位于[0.6,0.8)区间，显著增强AI生成嫌疑，足以支持整体为Fake。TruFor工具在区域[271,563,656,1000]检测到中等强度异常响应（0.735），但同区可靠性偏低（0.396），且PIM工具未在该区域提供佐证，无法确认是否存在局部编辑。因此，局部编辑状态仍为Uncertain。尽管PROBE支持整体Fake，但局部编辑状态仍为Uncertain，因为现有证据不足以确认是否存在局部编辑。", "report": "图像整体呈现AI生成嫌疑，PROBE工具返回的原始分数0.6929位于[0.6,0.8)区间，显著增强AI生成嫌疑，足以支持整体为Fake。TruFor工具在区域[271,563,656,1000]检测到中等强度异常响应（0.735），但同区可靠性偏低（0.396），且PIM工具未在该区域提供佐证，无法确认是否存在局部编辑。因此，局部编辑状态仍为Uncertain。"}
</verdict>
- 127 evidence：[{"tool": "probe", "evidence_id": "E-7e360715e6", "status": "measured", "raw_metric": 0.692905, "map_stats": null, "candidates": []}, {"tool": "trufor", "evidence_id": "E-fb736e30ee", "status": "measured", "raw_metric": 0.509136, "map_stats": {"anomaly_peak": 0.9843387007713318, "anomaly_peak_normalized_1000": [68, 83], "high_response_fraction": 0.17480754852294922, "confidence_mean": 0.7189577918883856, "low_confidence_fraction": 0.1480388641357422}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [271, 563, 656, 1000], "sources": ["trufor"], "mean_response": 0.735061, "reliability": 0.395845, "area_fraction": 0.068192}, {"candidate_id": "c2", "bbox_normalized_1000": [273, 0, 590, 309], "sources": ["trufor"], "mean_response": 0.629508, "reliability": 0.445318, "area_fraction": 0.061218}, {"candidate_id": "c3", "bbox_normalized_1000": [0, 0, 94, 250], "sources": ["trufor"], "mean_response": 0.738276, "reliability": 0.558434, "area_fraction": 0.019676}]}, {"tool": "pim", "evidence_id": "E-c46e012746", "status": "measured", "raw_metric": null, "map_stats": {"anomaly_peak": 0.9098039269447327, "anomaly_peak_normalized_1000": [331, 461], "high_response_fraction": 0.026287078857421875}, "candidates": [{"candidate_id": "c1", "bbox_normalized_1000": [271, 563, 656, 1000], "sources": ["trufor"], "mean_response": 0.735061, "reliability": 0.395845, "area_fraction": 0.068192}, {"candidate_id": "c2", "bbox_normalized_1000": [273, 0, 590, 309], "sources": ["trufor"], "mean_response": 0.629508, "reliability": 0.445318, "area_fraction": 0.061218}, {"candidate_id": "c3", "bbox_normalized_1000": [0, 0, 94, 250], "sources": ["trufor"], "mean_response": 0.738276, "reliability": 0.558434, "area_fraction": 0.019676}]}]
