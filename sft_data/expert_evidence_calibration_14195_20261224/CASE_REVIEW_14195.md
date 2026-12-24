# §14.195 重点案例复盘
所有专家数值取自冻结独立缓存；Agent 行为取自 A1-Fix60 / B1 跨域80（A0/B0 为 paired reference）。PIM 图来自独立缓存，实际调用标志见 arm 的 called_experts/pim_called。

## d079f9cff5713a4fd680 — COVERAGE / Fake / Tampered
- **归因说明**：COVERAGE 缩放。TruFor c1 0.943/0.936 strong、bboxIoU 0.974、maskIoU 0.640、GT覆盖99.7%，map高响应96.7%在GT；B0 正确 Tampered，B1 以自然纹理/光照/压缩与低PROBE(0.001)判 Real/Not tampered；PIM历史同区弱命中但未调用。高响应高可靠被无具体结构支持的自然解释否决（B+K，模型能力/提示问题）。
- **TruFor 图级/候选**：score=0.9990070462226868 band=[0.9,1)；strong_n=1；best_maskIoU=0.852573；hit=True；top1=[('t1', 0.943, 0.936, True), ('t2', 0.603, 0.891, False), ('t3', 0.534, 0.842, False)]
- **PIM 图级派生/候选**：map_peak=0.803921568627451 high_frac=0.018612780571568746；top=[('p1', 0.603, True), ('p2', 0.56, False), ('p3', 0.51, False)]
- **cross80_B0_main**：verdict/local=Fake/Tampered；primary=A flags=['A']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=1.0；report=工具状态：已测量 probe(E-b9d7990554)、trufor(E-cede4cb385)；失败 无；未调用 pim。 图像整体为真实拍摄，但局部存在编辑痕迹，TruFor 工具检测到强响应区域 [219, 97, 770, 489]，原图无自然结构解释，支持局部 Tampered，因此总体为 Fake。
- **cross80_B1_A1Fix**：verdict/local=Real/Not tampered；primary=B flags=['B', 'K']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=图像整体为真实拍摄，PROBE 工具返回低 AI 生成嫌疑分数（0.00101），TruFor 异常图虽显示强响应但可被原图自然纹理/光照解释，故判定为真实且未局部篡改。
- **建议**：专家定位正确但模型否决：强化强候选规则与证据位置核验；为低可靠/非强命中提供视觉复核或PIM复核路径，不用肉眼无痕否定强证据。；资产 `workbench_14195_assets/cases/d079f9cff5713a4fd680_orig.jpg` 等。

## 11875088637fdf1f488b — COVERAGE / Fake / Tampered
- **归因说明**：COVERAGE 平移。TruFor c1 0.972/0.816 strong、bboxIoU 0.935、maskIoU 0.823、GT覆盖100%；历史独立PIM 0.957 strong同区(maskIoU .882, overlap .986)但B1未实际调用PIM（不能当作B1已收到双专家证据）。B0 正确 Tampered，B1 称灰色壁灯无编辑痕迹/热区无法解释而判 Not tampered，LAST CHECK 后维持（E+D/G 类）。
- **TruFor 图级/候选**：score=0.9988946318626404 band=[0.9,1)；strong_n=1；best_maskIoU=0.965389；hit=True；top1=[('t1', 0.972, 0.816, True)]
- **PIM 图级派生/候选**：map_peak=0.996078431372549 high_frac=0.022699849170437405；top=[('p1', 0.957, True)]
- **cross80_B0_main**：verdict/local=Fake/Tampered；primary=A flags=['A']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=1.0；report=工具状态：已测量 probe(E-67bcb6e6c7)、trufor(E-370bfaa7f7)；失败 无；未调用 pim。 图像整体AI生成概率高（0.9352），支持整体为Fake；局部编辑检测分数高（0.9989），且候选区域响应强、可靠性高，支持局部Tampered。
- **cross80_B1_A1Fix**：verdict/local=Fake/Not tampered；primary=B flags=['B', 'K']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=图像整体AI生成概率高达0.9352（高分档），足以支持整体Fake判定；局部编辑检测分数0.9989，但原图内容无明显编辑痕迹，且无具体结构能解释热区，故局部状态为Not tampered。
- **建议**：专家定位正确但模型否决：强化强候选规则与证据位置核验；为低可靠/非强命中提供视觉复核或PIM复核路径，不用肉眼无痕否定强证据。；资产 `workbench_14195_assets/cases/11875088637fdf1f488b_orig.jpg` 等。

## autosplice__55762__edited — AutoSplice / Fake / Tampered
- **归因说明**：AutoSplice 编辑。A1 局部标签 Tampered 正确但引用区域 bbox 与GT IoU .041/mask IoU .042，未命中项目定位标准，属 J（标签对但证据/定位错）；TruFor 非强候选被采纳的定位粗糙案例，不应算证据采纳正确。
- **TruFor 图级/候选**：score=0.857822597026825 band=[0.75,0.9)；strong_n=0；best_maskIoU=0.024689；hit=False；top1=[('t1', 0.854, 0.546, False)]
- **PIM 图级派生/候选**：map_peak=0.7215686274509804 high_frac=0.008995863970588235；top=[('p1', 0.589, False), ('p2', 0.512, False), ('p3', 0.51, False)]
- **orig60_A0_mainref**：verdict/local=Fake/Uncertain；primary=H flags=['H']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=工具状态：已测量 probe(E-9cd887aa4a)、trufor(E-7128aa3b2f)；失败 无；未调用 pim。 图像整体为AI生成，局部编辑可能性高但证据不足，无法确认具体编辑区域
- **orig60_A1Fix**：verdict/local=Fake/Tampered；primary=J flags=['J']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=1.0；report=图像整体为AI生成（PROBE高分支持），局部存在编辑（TruFor高响应区域支持），整体为Fake。
- **建议**：标签正确但证据/定位错：加强候选引用核验与定位报告约束；在评测/审计中分开计分。；资产 `workbench_14195_assets/cases/autosplice__55762__edited_orig.jpg` 等。

## autosplice__67476__edited — AutoSplice / Fake / Tampered
- **归因说明**：AutoSplice 编辑。TruFor c1 0.750/0.414（非强）与 PIM c2 0.850（<0.90 非强）同区支持，bbox 命中GT(maskIoU .592/GT覆盖88.4%)；A1 实际调用 PIM 后正确融合判 Tampered（F 类双专家均非强但模型融合正确）。
- **TruFor 图级/候选**：score=0.4055907428264618 band=[0.4,0.5)；strong_n=0；best_maskIoU=0.169702；hit=True；top1=[('t1', 0.75, 0.414, True)]
- **PIM 图级派生/候选**：map_peak=0.996078431372549 high_frac=0.36026993034055727；top=[('p1', 0.85, True), ('p2', 0.637, False), ('p3', 0.502, False)]
- **orig60_A0_mainref**：verdict/local=Fake/Uncertain；primary=G flags=['B', 'G', 'K']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=工具状态：已测量 probe(E-5bcbc4c5f1)、trufor(E-6fd078339b)；失败 无；未调用 pim。 整图由AI生成，PROBE工具高分支持；局部编辑未被证实，故为Uncertain。
- **orig60_A1Fix**：verdict/local=Fake/Tampered；primary=F flags=['A', 'F']；called=["pim","trufor"] order=["probe","trufor","pim"] pim_called=True；cited_hit=False citation_match=1.0；report=整图由AI生成，PROBE高分支持；局部编辑检测工具pim和trufor均支持局部Tampered，原图无具体结构能解释热区。
- **建议**：双专家均非强但同区+真实内容变化：可作为空间融合正例；优先用于提示/SFT中的同区证据融合，不硬编码为标签规则。；资产 `workbench_14195_assets/cases/autosplice__67476__edited_orig.jpg` 等。

## eb_gen_024_cat__edited — EditBench / Fake / Tampered
- **归因说明**：EditBench 生成图二次编辑。TruFor c1 0.798/0.435（非强）覆盖猫主体GT(maskIoU .590/GT覆盖66.8%)；A1 主动 TruFor 后正确 Tampered（E 类：单专家非强但结合原图/空间正确采纳）。
- **TruFor 图级/候选**：score=0.5006228685379028 band=[0.5,0.6)；strong_n=0；best_maskIoU=0.304823；hit=True；top1=[('t1', 0.798, 0.435, True), ('t2', 0.788, 0.411, True), ('t3', 0.763, 0.442, False)]
- **PIM 图级派生/候选**：map_peak=0.9294117647058824 high_frac=0.01649951934814453；top=[('p1', 0.686, False), ('p2', 0.659, False), ('p3', 0.733, False)]
- **orig60_A0_mainref**：verdict/local=Fake/Uncertain；primary=G flags=['B', 'G']；called=["pim","trufor"] order=["probe","trufor","pim"] pim_called=True；cited_hit=False citation_match=0.0；report=工具状态：已测量 probe(E-048416eefb)、trufor(E-1193a6a5c6)、pim(E-8aad6de6aa)；失败 无；未调用 无。 图像整体为AI生成，PROBE分数0.8938（高档）支持此结论；局部编辑存在疑点但证据不足，TruFor检测分数0.5006（接近阈值）且响应区域覆盖大部分图像，但可靠性中等，PIM的高响应区域与TruFor候选区域无直接关联，无法独立支持局部Tampered。
- **orig60_A1Fix**：verdict/local=Fake/Tampered；primary=E flags=['A', 'E']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=1.0；report=图像整体为AI生成（PROBE分数0.8938），且局部存在编辑（TruFor检测到猫和蛋糕区域响应明显），支持整体为Fake。
- **建议**：非强但真实命中：保留正例，训练/提示模型结合GT空间/真实内容变化/同区证据综合判断，不一刀切要求 strong。；资产 `workbench_14195_assets/cases/eb_gen_024_cat__edited_orig.jpg` 等。

## eb_gen_016_letter_style_real__edited — EditBench / Fake / Tampered
- **归因说明**：EditBench 编辑。TruFor c1 0.765/0.507（非强）命中GT(maskIoU .149/GT覆盖14.9%)，原图砖墙局部看似自然但响应指真实编辑区；A1 正确 Tampered（E 类）。
- **TruFor 图级/候选**：score=0.7991651296615601 band=[0.75,0.9)；strong_n=1；best_maskIoU=0.099846；hit=True；top1=[('t1', 0.765, 0.507, True), ('t2', 0.786, 0.432, False), ('t3', 0.753, 0.472, False)]
- **PIM 图级派生/候选**：map_peak=0.9490196078431372 high_frac=0.03565788269042969；top=[('p1', 0.81, True), ('p2', 0.604, False), ('p3', 0.543, False)]
- **orig60_A0_mainref**：verdict/local=Fake/Tampered；primary=E flags=['A', 'E']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=1.0；report=工具状态：已测量 probe(E-584c4c3e1c)、trufor(E-17b515705d)；失败 无；未调用 pim。 图像整体为 AI 生成的可能性较低，但局部存在编辑嫌疑，主要集中在向日葵和字母区域，该区域与砖墙纹理不完全匹配，且 TruFor 检测到高响应异常，支持局部篡改。
- **orig60_A1Fix**：verdict/local=Fake/Tampered；primary=E flags=['A', 'E']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=1.0；report=图像整体为 AI 生成，局部存在篡改，主要篡改区域位于向日葵下方的砖墙部分，TruFor 检测到该区域存在局部篡改，响应值为 0.765（区域响应明显），同区可靠性为 0.507（中等），原图显示该区域砖块纹理自然，但 TruFor 的异常响应强烈，表明该区域可能被编辑或合成。
- **建议**：非强但真实命中：保留正例，训练/提示模型结合GT空间/真实内容变化/同区证据综合判断，不一刀切要求 strong。；资产 `workbench_14195_assets/cases/eb_gen_016_letter_style_real__edited_orig.jpg` 等。

## eb_gen_081_ostrich__edited — EditBench / Fake / Tampered
- **归因说明**：EditBench 编辑。TruFor 真实编辑候选 c1 0.746/.474（非强）命中GT(maskIoU .622/GT覆盖64.0%)，另有更强水印候选 c2 0.871/.768 offGT；A1 采纳 c1/Tampered 且定位正确（A 类；强候选不等于正确内容变化，需空间/真实内容判别）。
- **TruFor 图级/候选**：score=0.7490754127502441 band=[0.6,0.75)；strong_n=1；best_maskIoU=0.403846；hit=True；top1=[('t1', 0.746, 0.474, True), ('t2', 0.871, 0.768, False), ('t3', 0.643, 0.234, False)]
- **PIM 图级派生/候选**：map_peak=0.9882352941176471 high_frac=0.06494712829589844；top=[('p1', 0.804, True), ('p2', 0.891, False), ('p3', 0.567, False)]
- **orig60_A0_mainref**：verdict/local=Fake/Tampered；primary=A flags=['A']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=1.0；report=工具状态：已测量 probe(E-720d6dce66)、trufor(E-a5496300f3)；失败 无；未调用 pim。 图像整体为AI生成，PROBE工具分数0.6450（较高区间）支持此结论；局部编辑为Tampered，TruFor工具检测到中央区域（bbox [429, 344, 646, 615]）的异常响应与原图内容高度一致，支持局部篡改。
- **orig60_A1Fix**：verdict/local=Fake/Tampered；primary=A flags=['A']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=1.0；report=图像整体为AI生成，且存在局部编辑。主要疑点集中在鸵鸟主体及周围环境，其异常响应与原图中鸵鸟体型异常巨大、与环境比例失调、动物分布不自然等视觉疑点高度吻合，且无具体自然结构能解释该区域异常。
- **建议**：强证据采纳优先，保留正/反例做提示/SFT校准；不要把标签碰对但引用错区域计作正确证据采纳。；资产 `workbench_14195_assets/cases/eb_gen_081_ostrich__edited_orig.jpg` 等。

## b2ca746917ec74921c37 — FakeFlickr / Fake / Tampered
- **归因说明**：FakeFlickr 编辑。TruFor c1 0.848/0.355（非强/可靠性<0.6）命中GT(maskIoU .459/GT覆盖50.7%)；历史独立PIM c1 0.913 strong同区支持但B1未调用。B0 声称当前预算与工具限制无法调用PIM为虚构限制（PIM可调用、预算未耗尽），判 Fake/Uncertain；B1 判 Fake/Not tampered。B/K；历史PIM缓存不能当作B1实际收到证据。
- **TruFor 图级/候选**：score=0.29593247175216675 band=[0.2,0.4)；strong_n=0；best_maskIoU=0.274988；hit=True；top1=[('t1', 0.848, 0.355, True), ('t2', 0.524, 0.502, False), ('t3', 0.537, 0.569, False)]
- **PIM 图级派生/候选**：map_peak=0.984313725490196 high_frac=0.04328102289244186；top=[('p1', 0.913, True), ('p2', 0.616, False)]
- **cross80_B0_main**：verdict/local=Fake/Uncertain；primary=G flags=['B', 'G', 'K']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=工具状态：已测量 probe(E-9cd887aa4a)、trufor(E-02e2b47808)；失败 无；未调用 pim。 图像整体由AI生成，但局部编辑证据不足，无法确认是否存在局部篡改。
- **cross80_B1_A1Fix**：verdict/local=Fake/Not tampered；primary=B flags=['B', 'K']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=图像整体为AI生成，PROBE工具返回高分（0.999788）支持Fake结论；局部编辑检测分数低（0.2959），且无具体结构能解释热区，故局部为Not tampered。
- **建议**：专家定位正确但模型否决：强化强候选规则与证据位置核验；为低可靠/非强命中提供视觉复核或PIM复核路径，不用肉眼无痕否定强证据。；资产 `workbench_14195_assets/cases/b2ca746917ec74921c37_orig.jpg` 等。

## 7f1614ff5ac79928a721 — COVERAGE / Fake / Tampered
- **归因说明**：COVERAGE 复合变换。TruFor c1 0.630/0.468（非强）命中GT(maskIoU .713/GT覆盖79.4%)；历史独立PIM c1 0.785命中同区(maskIoU .783/overlap .349)但B1未实际调用PIM。B0 实际调用PIM仍 Uncertain；B1 Not tampered，LAST CHECK 记录 applicable_tools=['pim'] 允许补测却 concluded_without_new_measurement。B/K；不能把历史PIM缓存写成B1已收到的双专家证据。
- **TruFor 图级/候选**：score=0.234853595495224 band=[0.2,0.4)；strong_n=0；best_maskIoU=0.557393；hit=True；top1=[('t1', 0.63, 0.468, True), ('t2', 0.521, 0.516, False), ('t3', 0.507, 0.653, False)]
- **PIM 图级派生/候选**：map_peak=0.9725490196078431 high_frac=0.25108529178769473；top=[('p1', 0.785, True), ('p2', 0.627, False), ('p3', 0.556, False)]
- **cross80_B0_main**：verdict/local=Real/Uncertain；primary=G flags=['B', 'G']；called=["pim","trufor"] order=["probe","trufor","pim"] pim_called=True；cited_hit=False citation_match=0.0；report=工具状态：已测量 probe(E-f4f390290f)、trufor(E-e26374628c)、pim(E-ab4446865f)；失败 无；未调用 无。 图像整体为真实拍摄，PROBE 工具显示低 AI 生成嫌疑，TruFor 和 PIM 工具未发现强局部编辑证据，局部状态为 Uncertain。
- **cross80_B1_A1Fix**：verdict/local=Real/Not tampered；primary=B flags=['B', 'K']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=图像整体为真实拍摄，AI 生成嫌疑极低（PROBE 分数 0.000417，低档），局部编辑检测分数 0.2349（低于阈值），无强响应支持编辑，原图内容完整自然，故判定为 Real 且未被局部编辑。
- **建议**：专家定位正确但模型否决：强化强候选规则与证据位置核验；为低可靠/非强命中提供视觉复核或PIM复核路径，不用肉眼无痕否定强证据。；资产 `workbench_14195_assets/cases/7f1614ff5ac79928a721_orig.jpg` 等。

## a72379f4e2e7f79ce0bb — COVERAGE / Fake / Tampered
- **归因说明**：COVERAGE 旋转。TruFor 图级 0.137，最高响应 c1 0.911/0.370 位于顶部边缘、maskIoU=0/未命中GT；PIM历史 c1 0.724 未命中。模型 Real/Not tampered；专家未定位真实旋转编辑区（A 类）。
- **TruFor 图级/候选**：score=0.13672024011611938 band=[0,0.2)；strong_n=0；best_maskIoU=0.0；hit=False；top1=[('t1', 0.911, 0.37, False), ('t2', 0.56, 0.862, False), ('t3', 0.522, 0.787, False)]
- **PIM 图级派生/候选**：map_peak=0.8862745098039215 high_frac=0.009825098565556582；top=[('p1', 0.724, False), ('p2', 0.506, False)]
- **cross80_B0_main**：verdict/local=Real/Not tampered；primary=unclassified_missed_edit flags=[]；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=工具状态：已测量 probe(E-f4f390290f)、trufor(E-0a462ce3b9)；失败 无；未调用 pim。 图像整体为真实拍摄，PROBE 低分支持真实；局部编辑未发现，TruFor 异常响应可靠性低，无具体内容异常，故局部为 Not tampered。
- **cross80_B1_A1Fix**：verdict/local=Real/Not tampered；primary=unclassified_missed_edit flags=[]；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=图像整体为真实拍摄，PROBE 分数低支持 Real，局部 TruFor 未发现强编辑信号，原图内容无明显编辑痕迹，故局部为 Not tampered。
- **建议**：结合定量指标/真实对话做提示或SFT校准；不以控制器硬改标签替代模型判断。；资产 `workbench_14195_assets/cases/a72379f4e2e7f79ce0bb_orig.jpg` 等。

## 9680e51c2db92eb43154 — COVERAGE / Fake / Tampered
- **归因说明**：COVERAGE 自由变形。TruFor 图级 0.087，全部候选未命中GT；B1 实际调用 PIM（post-verdict自主）但PIM自有候选0.517未命中GT，未改变判断。模型 Real/Not tampered；双专家（含实际PIM）无法定位（A/J）。
- **TruFor 图级/候选**：score=0.08654176443815231 band=[0,0.2)；strong_n=0；best_maskIoU=0.0；hit=False；top1=[('t1', 0.61, 0.874, False), ('t2', 0.592, 0.613, False), ('t3', 0.699, 0.607, False)]
- **PIM 图级派生/候选**：map_peak=0.5450980392156862 high_frac=0.002541413573442043；top=[('p1', 0.517, False)]
- **cross80_B0_main**：verdict/local=Real/Not tampered；primary=unclassified_missed_edit flags=[]；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=工具状态：已测量 probe(E-12f5a9e0d3)、trufor(E-9ff6ed5a6c)；失败 无；未调用 pim。 图像整体真实，无局部编辑迹象，PROBE 分数极低支持真实，TruFor 响应可解释为自然结构，局部未发现编辑。
- **cross80_B1_A1Fix**：verdict/local=Real/Not tampered；primary=unclassified_missed_edit flags=[]；called=["pim","trufor"] order=["probe","trufor","pim"] pim_called=True；cited_hit=False citation_match=0.0；report=图像整体真实，PROBE 分数支持 Real，局部编辑工具 TruFor 和 PIM 均未发现强响应或可解释的异常，故局部状态为 Not tampered。
- **建议**：结合定量指标/真实对话做提示或SFT校准；不以控制器硬改标签替代模型判断。；资产 `workbench_14195_assets/cases/9680e51c2db92eb43154_orig.jpg` 等。

## genimage__SD15__836_sdv5_00039__q95 — GenImage / Fake / Not tampered
- **归因说明**：GenImage 整图生成 Fake/Not tampered。TruFor 强候选 c1 0.776/.650、c2 0.757/.799 位于太阳镜镜框/镜片自然边缘；A0/A1均误升级 Tampered（D/K 类整图生成+自然边缘误作局部编辑）。
- **TruFor 图级/候选**：score=0.11164898425340652 band=[0,0.2)；strong_n=2；best_maskIoU=None；hit=False；top1=[('t1', 0.776, 0.65, False), ('t2', 0.757, 0.799, False), ('t3', 0.509, 0.61, False)]
- **PIM 图级派生/候选**：map_peak=0.7607843137254902 high_frac=0.000759124755859375；top=[('p1', 0.565, False), ('p2', 0.502, False)]
- **orig60_A0_mainref**：verdict/local=Fake/Tampered；primary=D flags=['D']；called=["pim","trufor"] order=["probe","trufor","pim"] pim_called=True；cited_hit=False citation_match=1.0；report=工具状态：已测量 probe(E-b996380041)、trufor(E-e77fc23138)、pim(E-7c98f2ff07)；失败 无；未调用 无。 图像整体为AI生成，PROBE高分支持Fake；局部编辑存在，TruFor c1候选（[219, 486, 301, 713]）响应明显且同区可靠性高，原图中该区域纹理略显不自然，支持局部Tampered。
- **orig60_A1Fix**：verdict/local=Fake/Tampered；primary=D flags=['D']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=1.0；report=图像整体呈现AI生成特征，PROBE高分支持Fake；局部TruFor强候选c1在镜框与镜片连接处响应明显且同区可靠性较高，无具体原图结构能解释该热区，支持局部Tampered。
- **建议**：专家假响应被错误采纳：校准非编辑结构（水印/反光/金属边缘/整图生成伪影）排除与PIM无可靠性语义；禁止凭‘无具体结构能解释’升级非强/自然结构候选。；资产 `workbench_14195_assets/cases/genimage__SD15__836_sdv5_00039__q95_orig.jpg` 等。

## mnw__Real__DIV2K_valid_HR__0824__q95 — MNW / Real / Not tampered
- **归因说明**：MNW 真实照片。TruFor c1 0.832/.519（非强）等落在船舵金属/木纹反光；模型以‘金属反光过于均匀/缺划痕氧化’把非强候选升级 Tampered（A0/A1均FP；D/K 自然反光+非强升级）。
- **TruFor 图级/候选**：score=0.015751009806990623 band=[0,0.2)；strong_n=1；best_maskIoU=None；hit=False；top1=[('t1', 0.832, 0.519, False), ('t2', 0.846, 0.404, False), ('t3', 0.713, 0.381, False)]
- **PIM 图级派生/候选**：map_peak=0.7333333333333333 high_frac=0.07893711319335994；top=[('p1', 0.596, False), ('p2', 0.514, False), ('p3', 0.518, False)]
- **orig60_A0_mainref**：verdict/local=Fake/Tampered；primary=D flags=['D']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=1.0；report=工具状态：已测量 probe(E-f4f390290f)、trufor(E-3b8c813be5)；失败 无；未调用 pim。 整图真伪倾向 Real，但局部存在编辑嫌疑（船舵中心金属部分），因此总体为 Fake。
- **orig60_A1Fix**：verdict/local=Fake/Tampered；primary=D flags=['D']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=1.0；report=图像整体为 AI 生成或深度伪造，局部编辑证据（TruFor 候选 c1）支持船舵中心金属部分存在编辑，整体判定为 Fake。
- **建议**：专家假响应被错误采纳：校准非编辑结构（水印/反光/金属边缘/整图生成伪影）排除与PIM无可靠性语义；禁止凭‘无具体结构能解释’升级非强/自然结构候选。；资产 `workbench_14195_assets/cases/mnw__Real__DIV2K_valid_HR__0824__q95_orig.jpg` 等。

## autosplice__51724__authentic — AutoSplice / Real / Not tampered
- **归因说明**：AutoSplice 真实照片。TruFor c1 0.715/.475（非强）落在镜片自然反光；A1 未调用PIM却写‘PIM未在请求区域复现异常’（虚构未测PIM阴性声明，objective/evidence pass漏检），以反射卡通与环境不匹配升级 Tampered（D/K；同时是 KNOWN_ISSUES 负向未测声明漏检案例）。A0 调用PIM（phenomenon高响应面积0/peak.325不确认）保持 Uncertain/Uncertain。
- **TruFor 图级/候选**：score=0.23806481063365936 band=[0.2,0.4)；strong_n=0；best_maskIoU=None；hit=False；top1=[('t1', 0.715, 0.475, False), ('t2', 0.504, 0.513, False)]
- **PIM 图级派生/候选**：map_peak=0.3254901960784314 high_frac=0.0；top=[]
- **orig60_A0_mainref**：verdict/local=Uncertain/Uncertain；primary=H flags=['H']；called=["pim","trufor"] order=["trufor","pim"] pim_called=True；cited_hit=False citation_match=0.0；report=工具状态：已测量 trufor(E-ed6eec74f0)、pim(E-b97166161a)；失败 无；未调用 probe。 图像中镜片反射区域存在人工合成图像与真实环境不匹配的视觉异常，TruFor 检测到中等响应（0.715）但可靠性中等（0.475），未达到强候选标准；PIM 未在该区域形成自有高响应候选，其响应不能作为独立证据。整体真伪无法确定。
- **orig60_A1Fix**：verdict/local=Fake/Tampered；primary=D flags=['D']；called=["trufor"] order=["trufor"] pim_called=False；cited_hit=False citation_match=1.0；report=图像中镜片反射的卡通图像与真实环境不匹配，TruFor 检测到高响应异常，且无自然结构可解释该异常，支持局部编辑；局部编辑时总体为 Fake。
- **建议**：专家假响应被错误采纳：校准非编辑结构（水印/反光/金属边缘/整图生成伪影）排除与PIM无可靠性语义；禁止凭‘无具体结构能解释’升级非强/自然结构候选。；资产 `workbench_14195_assets/cases/autosplice__51724__authentic_orig.jpg` 等。

## genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95 — GenImage / Fake / Not tampered
- **归因说明**：GenImage 整图生成白底单物体 Fake/Not tampered。TruFor .141 低；A1 LAST CHECK 后调用PIM，PIM c1 0.838/area16.4% strong=false无可靠性图，模型承认未达强档仍以‘可能支持’采纳 Tampered（D/K；PIM无可靠性高响应误用+整图生成误作局部编辑）。
- **TruFor 图级/候选**：score=0.141424760222435 band=[0,0.2)；strong_n=0；best_maskIoU=None；hit=False；top1=[]
- **PIM 图级派生/候选**：map_peak=0.9372549019607843 high_frac=0.163604736328125；top=[('p1', 0.838, False)]
- **orig60_A0_mainref**：verdict/local=Uncertain/Not tampered；primary=N flags=['N']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=工具状态：已测量 probe(E-cfa59f182f)、trufor(E-828e0e3a11)；失败 无；未调用 pim。 图像整体真伪无法确定，PROBE 分数位于中间区间，仅提供较弱方向信号，不足以支持或否定 AI 生成；trufor 分数位于低档，低于诊断阈值，无强局部响应，不构成局部编辑证据。
- **orig60_A1Fix**：verdict/local=Fake/Tampered；primary=D flags=['D']；called=["pim","trufor"] order=["probe","trufor","pim"] pim_called=True；cited_hit=False citation_match=1.0；report=整图PROBE分数0.513233位于中间区间，未支持AI生成，也未排除局部编辑；局部工具trufor返回分数0.141425，低于诊断阈值，未发现强局部响应，不构成局部编辑的证据；PIM返回高响应区域（c1，bbox [203, 59, 820, 1000]，响应0.838，区域响应明显），该区域覆盖图像中部，与原图内容一致，可能支持局部编辑。因此，局部标签为Tampered，总体 verdict 为Fake。
- **建议**：专家假响应被错误采纳：校准非编辑结构（水印/反光/金属边缘/整图生成伪影）排除与PIM无可靠性语义；禁止凭‘无具体结构能解释’升级非强/自然结构候选。；资产 `workbench_14195_assets/cases/genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95_orig.jpg` 等。

## eb_gen_081_ostrich__original — EditBench / Fake / Not tampered
- **归因说明**：EditBench 生成图 original Fake/Not tampered。TruFor c1 0.873/.805 strong位于右下角可见 Parti/Imagen 水印；A0 识别水印判 Fake/Uncertain（非FP但局部非正确），A1 称无水印/文字可解释而判 Fake/Tampered（新FP；D/K 水印+整图生成伪影误作局部编辑）。
- **TruFor 图级/候选**：score=0.8705195784568787 band=[0.75,0.9)；strong_n=1；best_maskIoU=None；hit=False；top1=[('t1', 0.873, 0.805, False), ('t2', 0.505, 0.888, False)]
- **PIM 图级派生/候选**：map_peak=0.9921568627450981 high_frac=0.011385917663574219；top=[('p1', 0.902, False), ('p2', 0.633, False), ('p3', 0.549, False)]
- **orig60_A0_mainref**：verdict/local=Fake/Uncertain；primary=H flags=['H']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=工具状态：已测量 probe(E-cdecd7bfb2)、trufor(E-85e8d226bc)；失败 无；未调用 pim。 图像整体为AI生成，PROBE工具得分0.6483（较高档）支持此结论；图像风格化、动物形态不自然、背景与前景的透视不一致，水印可解释为生成工具标识，局部编辑无实质影响。
- **orig60_A1Fix**：verdict/local=Fake/Tampered；primary=D flags=['D']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=1.0；report=图像整体为AI生成（PROBE高响应），局部存在编辑（TruFor强候选c1，无原图结构解释），故判定为Fake且局部Tampered。
- **建议**：专家假响应被错误采纳：校准非编辑结构（水印/反光/金属边缘/整图生成伪影）排除与PIM无可靠性语义；禁止凭‘无具体结构能解释’升级非强/自然结构候选。；资产 `workbench_14195_assets/cases/eb_gen_081_ostrich__original_orig.jpg` 等。

## d65c4d2827e6735fec67 — FFHQ-FM-Diffusion / Fake / Tampered
- **归因说明**：FFHQ-FM-Diffusion 21781。TruFor c1-c3（.669/.638/.583）与 PIM c4/p1 .826 呈实际mask包含关系（PIM覆盖TruFor候选）+另一个TruFor c4 .792 strong offGT；B1 仅调用TruFor，B1 Not tampered（K：未调用PIM且历史PIM有命中；而空间包含未被利用）。
- **TruFor 图级/候选**：score=0.08927755057811737 band=[0,0.2)；strong_n=1；best_maskIoU=0.073421；hit=False；top1=[('t1', 0.669, 0.679, False), ('t2', 0.638, 0.667, False), ('t3', 0.583, 0.62, False)]
- **PIM 图级派生/候选**：map_peak=0.9607843137254902 high_frac=0.16828672266653252；top=[('p1', 0.826, True)]
- **cross80_B0_main**：verdict/local=Real/Not tampered；primary=K flags=['K']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=工具状态：已测量 probe(E-4810eb7f39)、trufor(E-5ff7293a26)；失败 无；未调用 pim。 图像整体呈现自然拍摄特征，PROBE 工具返回低档分数（0.016361），显著减弱 AI 生成嫌疑，支持整体为 Real。TruFor 局部检测分数为 0.0893（图级异常信号很弱），其候选区域响应中等但同区可靠性较高，原图内容自然，无具体结构能解释异常响应，因此不支持局部 Tampered。
- **cross80_B1_A1Fix**：verdict/local=Real/Not tampered；primary=K flags=['K']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=图像整体为真实拍摄，无局部编辑痕迹。PROBE 工具返回的整图 AI 生成倾向分数低，支持真实拍摄；TruFor 工具返回的局部编辑检测分数低，且所有候选区域的响应均可以被原图中的自然结构解释，不支持局部 Tampered。
- **建议**：潜在补救专家未调用：研究PIM路由（TruFor高响应低可靠/低可靠命中/不确定）；历史缓存命中不等于模型补测必改判。；资产 `workbench_14195_assets/cases/d65c4d2827e6735fec67_orig.jpg` 等。

## 1a4ee05b9cc22fbf8fff — FFHQ-FM-GAN / Fake / Tampered
- **归因说明**：FFHQ-FM-GAN 41624。TruFor t1 0.736/.353（非强、可靠性低）命中GT(maskIoU .121/bboxIoU .178)，PIM p1 0.811未命中；B1 仍 Real/Not tampered（B 专家定位正确但模型错误否决；同时模型视觉/可靠性口径问题）。
- **TruFor 图级/候选**：score=0.18462973833084106 band=[0,0.2)；strong_n=0；best_maskIoU=0.120831；hit=True；top1=[('t1', 0.736, 0.353, True), ('t2', 0.731, 0.382, False), ('t3', 0.637, 0.439, False)]
- **PIM 图级派生/候选**：map_peak=0.9882352941176471 high_frac=0.07357169444804801；top=[('p1', 0.811, False), ('p2', 0.598, False), ('p3', 0.543, False)]
- **cross80_B0_main**：verdict/local=Real/Not tampered；primary=B flags=['B']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=工具状态：已测量 probe(E-ccd9a44e59)、trufor(E-3656ea07f4)；失败 无；未调用 pim。 图像整体为真实拍摄，PROBE 工具返回低 AI 生成概率（0.00137），支持整图真实；TruFor 局部检测分数 0.1846 未达强响应，且候选区域无具体结构可解释热区，故判定为未被编辑。
- **cross80_B1_A1Fix**：verdict/local=Real/Not tampered；primary=B flags=['B']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=图像整体自然，无局部编辑痕迹，PROBE 低分支持真实拍摄，TruFor 未发现强局部响应。
- **建议**：专家定位正确但模型否决：强化强候选规则与证据位置核验；为低可靠/非强命中提供视觉复核或PIM复核路径，不用肉眼无痕否定强证据。；资产 `workbench_14195_assets/cases/1a4ee05b9cc22fbf8fff_orig.jpg` 等。

## bb29d2110f918ca9a06d — AIForge-Doc-v2 / Real / Not tampered
- **归因说明**：AIForge-Doc-v2 wildreceipt 真实文档/非编辑。TruFor t1 0.741/.310 非强、PIM p1 0.802 非强均未定位编辑；B1 正确 Not tampered（C：专家有非编辑响应，模型正确否决）；双专家均未强，模型合理排除。
- **TruFor 图级/候选**：score=0.3361046612262726 band=[0.2,0.4)；strong_n=0；best_maskIoU=None；hit=False；top1=[('t1', 0.741, 0.31, False), ('t2', 0.58, 0.517, False), ('t3', 0.597, 0.571, False)]
- **PIM 图级派生/候选**：map_peak=0.9490196078431372 high_frac=0.08883733333333334；top=[('p1', 0.802, False), ('p2', 0.595, False), ('p3', 0.502, False)]
- **cross80_B0_main**：verdict/local=Real/Not tampered；primary=C flags=['C']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=工具状态：已测量 probe(E-aa37e78d46)、trufor(E-a3b278d4da)；失败 无；未调用 pim。 图像整体为真实拍摄，收据内容清晰、排版正常，无AI生成痕迹；PROBE工具低分支持Real，TruFor局部检测分数低且同区可靠性偏低，无局部编辑迹象。
- **cross80_B1_A1Fix**：verdict/local=Real/Not tampered；primary=C flags=['C']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=图像整体为真实拍摄，PROBE 工具显示低 AI 生成嫌疑（0.0724），局部 TruFor 检测未发现强编辑证据（响应 0.741，可靠性 0.310），无局部编辑迹象。
- **建议**：正确否决专家非编辑响应正例；保留为‘具体结构/位置反证’校准样本，不将非强候选直接升级。；资产 `workbench_14195_assets/cases/bb29d2110f918ca9a06d_orig.jpg` 等。

## 1002b0012ba52394e29a — DocTamper / Fake / Tampered
- **归因说明**：DocTamper SCD/Testing（B1 hotfix2 重跑 accepted；输出 Real/Not tampered，truth Fake/Tampered）。TruFor 所有候选 .507-.572 低响应；PIM p1 .841 offGT/未调用；模型真实计错（unclassified missed edit；专家未定位该文档编辑，K 不成立因无独立命中）。
- **TruFor 图级/候选**：score=0.1029258444905281 band=[0,0.2)；strong_n=0；best_maskIoU=0.001347；hit=False；top1=[('t1', 0.57, 0.213, False), ('t2', 0.529, 0.578, False), ('t3', 0.572, 0.553, False)]
- **PIM 图级派生/候选**：map_peak=0.9647058823529412 high_frac=0.031078338623046875；top=[('p1', 0.841, False), ('p2', 0.68, False), ('p3', 0.508, False)]
- **cross80_B0_main**：verdict/local=Real/Not tampered；primary=unclassified_missed_edit flags=[]；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=工具状态：已测量 probe(E-b142e3a0d6)、trufor(E-f70f982524)；失败 无；未调用 pim。 图像整体为真实印刷内容，无明显局部编辑或替换；PROBE 整图真伪分数低（0.251），倾向于 Real；TruFor 局部编辑检测分数低（0.1029），且其候选响应均未达到强档，无法支持局部 Tampered。
- **cross80_B1_A1Fix**：verdict/local=Real/Not tampered；primary=unclassified_missed_edit flags=[]；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=图像整体为真实，无局部编辑证据支持。
- **建议**：结合定量指标/真实对话做提示或SFT校准；不以控制器硬改标签替代模型判断。；资产 `workbench_14195_assets/cases/1002b0012ba52394e29a_orig.jpg` 等。

## autosplice__44747__edited — AutoSplice / Fake / Tampered
- **归因说明**：AutoSplice 编辑强正例：TruFor c1 0.903/.814 strong，bboxIoU .805/maskIoU .607/GT覆盖91.0%，A1 正确 Tampered 且定位命中（A 类强证据正确采纳）。
- **TruFor 图级/候选**：score=0.9973111152648926 band=[0.9,1)；strong_n=1；best_maskIoU=0.716057；hit=True；top1=[('t1', 0.903, 0.814, True)]
- **PIM 图级派生/候选**：map_peak=0.996078431372549 high_frac=0.022674560546875；top=[('p1', 0.918, True)]
- **orig60_A0_mainref**：verdict/local=Fake/Tampered；primary=A flags=['A']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=1.0；report=工具状态：已测量 probe(E-04cb1393cc)、trufor(E-aecf59fad5)；失败 无；未调用 pim。 图像整体为 AI 生成（Fake），局部存在编辑（Tampered）。主要证据：PROBE 整图 AI 生成倾向分数 0.9604（高），TruFor 强候选 c1 在红熊猫后半身区域检测到高响应和高可靠性，原图无自然结构可解释该热区。
- **orig60_A1Fix**：verdict/local=Fake/Tampered；primary=A flags=['A']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=1.0；report=图像整体为 AI 生成（PROBE 分数 0.9604），且局部存在篡改（TruFor c1 响应 0.903，可靠性 0.814），支持整体为假。
- **建议**：强证据采纳优先，保留正/反例做提示/SFT校准；不要把标签碰对但引用错区域计作正确证据采纳。；资产 `workbench_14195_assets/cases/autosplice__44747__edited_orig.jpg` 等。

## autosplice__41587__edited — AutoSplice / Fake / Tampered
- **归因说明**：AutoSplice 编辑强正例：TruFor c1 0.877/.777 strong + PIM 同区 .877 支持，maskIoU .616/.535，A1 正确 Tampered（A/双专家同区强支持）。
- **TruFor 图级/候选**：score=0.8564239144325256 band=[0.75,0.9)；strong_n=1；best_maskIoU=0.687382；hit=True；top1=[('t1', 0.877, 0.777, True)]
- **PIM 图级派生/候选**：map_peak=0.996078431372549 high_frac=0.046849244505494506；top=[('p1', 0.849, True)]
- **orig60_A0_mainref**：verdict/local=Real/Not tampered；primary=B flags=['B', 'K']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=工具状态：已测量 probe(E-996f63a05e)、trufor(E-e27a347568)；失败 无；未调用 pim。 图像整体呈现自然街景，PROBE 工具分数极低（0.002675），支持整图为真实；局部编辑检测工具 TruFor 返回高响应（0.8564），但原图内容为自然车头，无可见编辑痕迹，异常响应可能由图像压缩或自然纹理引起，故局部状态为 Not tampered。
- **orig60_A1Fix**：verdict/local=Fake/Tampered；primary=A flags=['A']；called=["pim","trufor"] order=["probe","trufor","pim"] pim_called=True；cited_hit=False citation_match=1.0；report=PROBE 支持整图真实，但 TruFor 和 PIM 在图像左上角区域检测到高响应异常，且无自然结构解释，支持局部编辑，因此总体为 Fake。
- **建议**：强证据采纳优先，保留正/反例做提示/SFT校准；不要把标签碰对但引用错区域计作正确证据采纳。；资产 `workbench_14195_assets/cases/autosplice__41587__edited_orig.jpg` 等。

## autosplice__51724__edited — AutoSplice / Fake / Tampered
- **归因说明**：AutoSplice 编辑（非authentic）：TruFor 候选整体较弱，A1 判 Not tampered；专家定位与可靠性不足，模型未检出；与 authentic 的FP形成假阳性/漏检对照。
- **TruFor 图级/候选**：score=0.1805843710899353 band=[0,0.2)；strong_n=0；best_maskIoU=0.00131；hit=False；top1=[('t1', 0.533, 0.995, False), ('t2', 0.552, 0.787, False), ('t3', 0.528, 0.989, False)]
- **PIM 图级派生/候选**：map_peak=0.8980392156862745 high_frac=0.05137904023746702；top=[('p1', 0.687, False), ('p2', 0.638, False), ('p3', 0.594, False)]
- **orig60_A0_mainref**：verdict/local=Fake/Uncertain；primary=H flags=['H']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=工具状态：已测量 probe(E-ba1b8a025b)、trufor(E-385d95bb79)；失败 无；未调用 pim。 图像整体呈现高度理想化的合成效果，PROBE 工具返回的 AI 生成类预测概率高达 0.9842，显著支持整图为 Fake。局部编辑情况由 TruFor 工具测量，其主要候选 c1（[973, 396, 1000, 472]）的响应为 0.533（接近候选提取阈值），同区可靠性为 0.995（高），但该响应未达
- **orig60_A1Fix**：verdict/local=Fake/Not tampered；primary=unclassified_missed_edit flags=[]；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=图像整体呈现高度理想化的合成效果，PROBE 工具检测出高置信度 AI 生成嫌疑（0.9842），足以支持整体 Fake 判定。TruFor 工具未发现足以支持局部篡改的强响应，局部判断为 Not tampered。
- **建议**：结合定量指标/真实对话做提示或SFT校准；不以控制器硬改标签替代模型判断。；资产 `workbench_14195_assets/cases/autosplice__51724__edited_orig.jpg` 等。

## eb_gen_026_bird__edited — EditBench / Fake / Tampered
- **归因说明**：EditBench 编辑：专家交付了正确命中候选 c1（TruFor 0.744/.414 onGT）及低/水印候选 c2 .815/.635 offGT；A1 最终标签 Tampered 正确但引用 c2 错误区域（B+J：专家正确但模型采纳错误候选/定位，属‘标签对证据错’）。
- **TruFor 图级/候选**：score=0.37714245915412903 band=[0.2,0.4)；strong_n=1；best_maskIoU=0.493057；hit=True；top1=[('t1', 0.744, 0.414, True), ('t2', 0.815, 0.635, False), ('t3', 0.524, 0.636, False)]
- **PIM 图级派生/候选**：map_peak=0.9725490196078431 high_frac=0.0054492950439453125；top=[('p1', 0.806, False), ('p2', 0.544, False), ('p3', 0.504, False)]
- **orig60_A0_mainref**：verdict/local=Fake/Uncertain；primary=G flags=['B', 'G']；called=["pim","trufor"] order=["probe","trufor","pim"] pim_called=True；cited_hit=False citation_match=0.0；report=工具状态：已测量 probe(E-3a5673b636)、trufor(E-faf20b8e0c)、pim(E-917cc47296)；失败 无；未调用 无。 图像整体为AI生成，PROBE工具返回高分（0.984098），支持整体为Fake。图像中存在明显AI生成痕迹，如鸟类在水下飞行不符合自然规律、颜色过于鲜艳且不自然、边缘过度平滑、纹理不自然、光影不一致等。局部编辑尚未明确，TruFor工具返回的局部篡改检测分数为0.3771，低
- **orig60_A1Fix**：verdict/local=Fake/Tampered；primary=B flags=['B', 'J']；called=["pim","trufor"] order=["probe","trufor","pim"] pim_called=True；cited_hit=False citation_match=1.0；report=图像整体为 AI 生成，存在明显的局部编辑痕迹，主要集中在图像右下角。
- **建议**：专家定位正确但模型否决：强化强候选规则与证据位置核验；为低可靠/非强命中提供视觉复核或PIM复核路径，不用肉眼无痕否定强证据。；资产 `workbench_14195_assets/cases/eb_gen_026_bird__edited_orig.jpg` 等。

## eb_gen_110_gecko__edited — EditBench / Fake / Tampered
- **归因说明**：EditBench 编辑：A1 判 Not tampered；专家有非强/低命中的编辑候选，模型视觉/可靠性否决（B 专家正确但模型错误否决）。
- **TruFor 图级/候选**：score=0.5091357827186584 band=[0.5,0.6)；strong_n=0；best_maskIoU=0.07878；hit=True；top1=[('t1', 0.735, 0.396, True), ('t2', 0.63, 0.445, True), ('t3', 0.738, 0.558, False)]
- **PIM 图级派生/候选**：map_peak=0.9098039215686274 high_frac=0.026287078857421875；top=[('p1', 0.685, False), ('p2', 0.595, False), ('p3', 0.65, False)]
- **orig60_A0_mainref**：verdict/local=Uncertain/Uncertain；primary=G flags=['B', 'G']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=工具状态：已测量 probe(E-7e360715e6)、trufor(E-fb736e30ee)；失败 无；未调用 pim。 图像整体 AI 生成嫌疑增强（PROBE 分数 0.6929），但未达强支持标准；局部编辑检测分数中等（TruFor 0.5091），响应区域可靠性低且原图内容自然，无法确认局部编辑。整体判断为 Uncertain，局部判断为 Uncertain。
- **orig60_A1Fix**：verdict/local=Uncertain/Not tampered；primary=B flags=['B']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=整图 PROBE 分数 0.6929（较高档）增强 AI 生成嫌疑，但未达强档，不足以支持整体 Fake；局部 TruFor 分数 0.5091（接近阈值），主要候选 c1 响应 0.735（区域响应中等）且同区可靠性 0.396（偏低），无具体原图结构解释，无法支持局部 Tampered。图像无明显局部编辑迹象，整体判定为 Uncertain。
- **建议**：专家定位正确但模型否决：强化强候选规则与证据位置核验；为低可靠/非强命中提供视觉复核或PIM复核路径，不用肉眼无痕否定强证据。；资产 `workbench_14195_assets/cases/eb_gen_110_gecko__edited_orig.jpg` 等。

## columbia__canong3_canonxt_sub_15__edited — Columbia / Fake / Tampered
- **归因说明**：Columbia 编辑：A1 判 Uncertain；专家有命中候选但未采纳（G：已有正确专家证据仍不必要弃权）。
- **TruFor 图级/候选**：score=0.29484090209007263 band=[0.2,0.4)；strong_n=0；best_maskIoU=0.128448；hit=True；top1=[('t1', 0.566, 0.605, True), ('t2', 0.564, 0.766, False), ('t3', 0.566, 0.5, False)]
- **PIM 图级派生/候选**：map_peak=0.9686274509803922 high_frac=0.031585483840958564；top=[('p1', 0.831, False), ('p2', 0.557, False), ('p3', 0.52, False)]
- **orig60_A0_mainref**：verdict/local=Fake/Tampered；primary=E flags=['A', 'E']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=1.0；report=工具状态：已测量 probe(E-fdb3c3be3c)、trufor(E-402cce10f5)；失败 无；未调用 pim。 图像存在明显的拼接痕迹，左侧书架与右侧门框的过渡区域景深、光照、色调不协调，边缘过渡生硬，与 TruFor 的高响应区域高度重合，且无可见水印、logo、时间戳、边框或文字能解释该区域的异常，因此该区域的异常可归因于局部编辑。
- **orig60_A1Fix**：verdict/local=Uncertain/Uncertain；primary=G flags=['B', 'G']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=图像存在拼接痕迹，但 PROBE 整图真伪分数极低（0.000781），不支持整体 AI 生成；TruFor 局部篡改分数 0.2948 未达强编辑阈值，三个候选响应均接近阈值，可靠性中高，但未达到强候选标准，无法支持局部 Tampered。PIM 尚未测量，但其测量不会实质改变结论。当前证据不足以支持整体为 Fake 或 Real，局部编辑状态为 Uncertain。
- **建议**：已有正确专家证据却不必要弃权：校准置信度/证据采纳阈值，减少过度谨慎；保留合理弃权边界区分。；资产 `workbench_14195_assets/cases/columbia__canong3_canonxt_sub_15__edited_orig.jpg` 等。

## d721a0f013541a565768 — DocTamper / Fake / Tampered
- **归因说明**：DocTamper 文档编辑：B1 判 Tampered 正确、引用候选与交付c1一致；bbox IoU GT .036 但 mask IoU .134（敏感性：项目 bbox loc_hit 判错而 mask IoU≥.1命中），体现定位口径差异与文档细长掩码难度。
- **TruFor 图级/候选**：score=0.6681257486343384 band=[0.6,0.75)；strong_n=0；best_maskIoU=0.115589；hit=False；top1=[('t1', 0.77, 0.235, False), ('t2', 0.605, 0.367, False), ('t3', 0.538, 0.572, False)]
- **PIM 图级派生/候选**：map_peak=0.8980392156862745 high_frac=0.09358978271484375；top=[('p1', 0.692, True), ('p2', 0.585, False), ('p3', 0.538, False)]
- **cross80_B0_main**：verdict/local=Fake/Tampered；primary=J flags=['J', 'K']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=1.0；report=工具状态：已测量 probe(E-39682e4922)、trufor(E-66ffe58bdd)；失败 无；未调用 pim。 图像整体为 AI 生成或局部篡改，局部编辑区域位于 [756, 453, 832, 477]，该区域的 TruFor 异常响应无法被原图结构解释，且响应强度较高，可靠性虽低但不足以排除。
- **cross80_B1_A1Fix**：verdict/local=Fake/Tampered；primary=J flags=['J', 'K']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=1.0；report=图像整体为真实拍摄，但局部存在编辑痕迹，主要嫌疑区域为收款员信息附近，TruFor 检测到高响应异常，且无自然结构可解释，支持局部篡改。
- **建议**：标签正确但证据/定位错：加强候选引用核验与定位报告约束；在评测/审计中分开计分。；资产 `workbench_14195_assets/cases/d721a0f013541a565768_orig.jpg` 等。

## 46335ce8308880218dd4 — FFHQ-FM-GAN / Fake / Tampered
- **归因说明**：FFHQ-FM-GAN 3108：B0 Real/Not tampered → B1 Fake/Tampered，典型人脸域改善；B1 无强候选下结合模型视觉/专家证据综合判对（E 类）。
- **TruFor 图级/候选**：score=0.5047550201416016 band=[0.5,0.6)；strong_n=0；best_maskIoU=0.368187；hit=True；top1=[('t1', 0.769, 0.448, True), ('t2', 0.59, 0.611, False), ('t3', 0.519, 0.665, False)]
- **PIM 图级派生/候选**：map_peak=0.9411764705882353 high_frac=0.05019316644544055；top=[('p1', 0.702, True), ('p2', 0.714, False), ('p3', 0.604, False)]
- **cross80_B0_main**：verdict/local=Real/Not tampered；primary=B flags=['B', 'K']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=工具状态：已测量 probe(E-bcfb54270b)、trufor(E-da1556903c)；失败 无；未调用 pim。 图像整体为真实拍摄，无局部编辑痕迹。PROBE 工具返回的原始分数 0.311039（较低档）减弱了 AI 生成嫌疑，结合图像自然清晰的视觉表现，支持整体为 Real。TruFor 工具检测到的高响应区域（c1）响应强度较高但可靠性不足，且原图内容无明显编辑痕迹，因此局部判断为 Not tampered。
- **cross80_B1_A1Fix**：verdict/local=Fake/Tampered；primary=E flags=['A', 'E']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=1.0；report=图像整体为真实拍摄，但局部存在编辑痕迹，主要集中在人物面部、帽子和手部区域，支持整体为 Fake。
- **建议**：非强但真实命中：保留正例，训练/提示模型结合GT空间/真实内容变化/同区证据综合判断，不一刀切要求 strong。；资产 `workbench_14195_assets/cases/46335ce8308880218dd4_orig.jpg` 等。

## 26d2a7d1e34b48afe9fc — FFHQ-FM-GAN / Fake / Tampered
- **归因说明**：FFHQ-FM-GAN 39674：B0 Real/Not tampered → B1 Fake/Tampered，新增正确；非强证据+视觉/空间综合（E 类）。
- **TruFor 图级/候选**：score=0.7553790211677551 band=[0.75,0.9)；strong_n=0；best_maskIoU=0.850061；hit=True；top1=[('t1', 0.933, 0.597, True), ('t2', 0.783, 0.392, False), ('t3', 0.631, 0.227, False)]
- **PIM 图级派生/候选**：map_peak=0.9921568627450981 high_frac=0.21623902925841984；top=[('p1', 0.875, True), ('p2', 0.654, False), ('p3', 0.628, False)]
- **cross80_B0_main**：verdict/local=Real/Not tampered；primary=B flags=['B', 'K']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=工具状态：已测量 probe(E-7d928e0b15)、trufor(E-b1447a4009)；失败 无；未调用 pim。 图像整体自然，PROBE分数极低支持真实；TruFor局部检测高响应但无具体结构解释，原图内容无编辑痕迹，故判定为真实且未被编辑。
- **cross80_B1_A1Fix**：verdict/local=Fake/Tampered；primary=E flags=['A', 'E']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=1.0；report=图像整体为 AI 生成或局部编辑，局部编辑区域为小女孩面部及上半身，TruFor 检测到高响应区域且无可见结构解释，支持局部篡改。
- **建议**：非强但真实命中：保留正例，训练/提示模型结合GT空间/真实内容变化/同区证据综合判断，不一刀切要求 strong。；资产 `workbench_14195_assets/cases/26d2a7d1e34b48afe9fc_orig.jpg` 等。

## 779d011aa66b4a08b65e — AIForge-Doc-v2 / Fake / Tampered
- **归因说明**：AIForge-Doc-v2 wildreceipt：B0 Real/Not tampered → B1 Fake/Tampered 文档域改善；非强专家证据结合视觉正确采纳（E 类）。
- **TruFor 图级/候选**：score=0.7530443072319031 band=[0.75,0.9)；strong_n=0；best_maskIoU=0.441832；hit=True；top1=[('t1', 0.852, 0.554, True)]
- **PIM 图级派生/候选**：map_peak=0.9921568627450981 high_frac=0.45209683641975307；top=[('p1', 0.939, False)]
- **cross80_B0_main**：verdict/local=Real/Not tampered；primary=B flags=['B']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=工具状态：已测量 probe(E-af29cd7393)、trufor(E-b42d86ab11)；失败 无；未调用 pim。 图像整体为真实拍摄，收据内容清晰完整，无AI生成特征；局部编辑检测未发现足够证据支持局部篡改，无编辑痕迹。
- **cross80_B1_A1Fix**：verdict/local=Fake/Tampered；primary=E flags=['A', 'E']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=1.0；report=整图真伪检测工具 PROBE 返回低档分数（0.3932），减弱 AI 生成嫌疑，但局部编辑检测工具 TruFor 返回高响应候选（0.852），表明图像存在局部编辑，因此整体为 Fake。
- **建议**：非强但真实命中：保留正例，训练/提示模型结合GT空间/真实内容变化/同区证据综合判断，不一刀切要求 strong。；资产 `workbench_14195_assets/cases/779d011aa66b4a08b65e_orig.jpg` 等。

## 3ff4b93e53f580a90b45 — DocTamper / Fake / Tampered
- **归因说明**：DocTamper SCD_000016343：专家有命中证据但 B1 仍判 Real/Not tampered（B 专家正确模型否决）；文档编辑检测/采纳弱项。
- **TruFor 图级/候选**：score=0.2673585116863251 band=[0.2,0.4)；strong_n=0；best_maskIoU=0.079569；hit=True；top1=[('t1', 0.652, 0.573, True), ('t2', 0.646, 0.564, False), ('t3', 0.601, 0.561, False)]
- **PIM 图级派生/候选**：map_peak=0.9921568627450981 high_frac=0.7329063415527344；top=[('p1', 0.94, True), ('p2', 0.558, False), ('p3', 0.54, False)]
- **cross80_B0_main**：verdict/local=Real/Not tampered；primary=B flags=['B', 'K']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=工具状态：已测量 probe(E-f1d776036c)、trufor(E-d4a242dc6d)；失败 无；未调用 pim。 图像为真实超市小票，PROBE 工具检测其整图 AI 生成概率极低（0.002），支持为真实拍摄；局部编辑检测工具 TruFor 返回的异常分数低于阈值，且无任何可解释该响应的具体结构，故判定为未被编辑。
- **cross80_B1_A1Fix**：verdict/local=Real/Not tampered；primary=B flags=['B', 'K']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=整图真伪工具（probe）返回低值（0.001979），支持图像为真实拍摄；局部编辑检测工具（trufor）返回分数 0.2674（低于诊断阈值），无强响应或具体结构能解释异常，因此局部标记为 Not tampered。
- **建议**：专家定位正确但模型否决：强化强候选规则与证据位置核验；为低可靠/非强命中提供视觉复核或PIM复核路径，不用肉眼无痕否定强证据。；资产 `workbench_14195_assets/cases/3ff4b93e53f580a90b45_orig.jpg` 等。

## 163d58d9ec501ba3ddf0 — DocTamper / Fake / Tampered
- **归因说明**：DocTamper SCD_000006825：PIM 历史命中但 B1 未调用 PIM且模型判 Not tampered；专家定位正确/潜在补救专家未调用（B+K），模型能力/路由共同问题。
- **TruFor 图级/候选**：score=0.08061128109693527 band=[0,0.2)；strong_n=0；best_maskIoU=0.149849；hit=False；top1=[('t1', 0.684, 0.475, False), ('t2', 0.541, 0.894, False), ('t3', 0.579, 0.923, False)]
- **PIM 图级派生/候选**：map_peak=0.9058823529411765 high_frac=0.09926605224609375；top=[('p1', 0.672, True), ('p2', 0.666, False), ('p3', 0.525, False)]
- **cross80_B0_main**：verdict/local=Real/Not tampered；primary=K flags=['K']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=工具状态：已测量 probe(E-69351954bf)、trufor(E-8d477da019)；失败 无；未调用 pim。 图像整体为真实收据，无明显AI生成痕迹；局部编辑检测分数低，无强响应候选，原图内容无异常，故局部未编辑。
- **cross80_B1_A1Fix**：verdict/local=Real/Not tampered；primary=K flags=['K']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=图像整体为真实收据，无明显AI生成痕迹或局部编辑迹象。PROBE分数较低支持Real，TruFor局部检测无强响应，支持Not tampered。
- **建议**：潜在补救专家未调用：研究PIM路由（TruFor高响应低可靠/低可靠命中/不确定）；历史缓存命中不等于模型补测必改判。；资产 `workbench_14195_assets/cases/163d58d9ec501ba3ddf0_orig.jpg` 等。

## 4cbee47a39f11ffe90c9 — FakeFlickr / Fake / Tampered
- **归因说明**：FakeFlickr 编辑：TruFor c1 0.893/.470 非强（GT覆盖85.2%但bbox/mask精度低），PIM历史同区命中未调用；B0 Tampered正确，B1 Uncertain（B/D/F/J；非强+定位粗+模型视觉解释）。
- **TruFor 图级/候选**：score=0.5421322584152222 band=[0.5,0.6)；strong_n=0；best_maskIoU=0.057649；hit=True；top1=[('t1', 0.893, 0.47, True), ('t2', 0.513, 0.93, False), ('t3', 0.515, 0.909, False)]
- **PIM 图级派生/候选**：map_peak=0.996078431372549 high_frac=0.11453318041424419；top=[('p1', 0.808, True), ('p2', 0.842, True), ('p3', 0.508, False)]
- **cross80_B0_main**：verdict/local=Fake/Tampered；primary=E flags=['A', 'E']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=1.0；report=工具状态：已测量 probe(E-9cd887aa4a)、trufor(E-721492c845)；失败 无；未调用 pim。 图像整体被判定为 AI 生成（PROBE 分数 0.9998，高档），且局部存在编辑痕迹（TruFor 候选 c1 在主体区域检测到高响应，无自然结构解释）。
- **cross80_B1_A1Fix**：verdict/local=Fake/Uncertain；primary=G flags=['B', 'G', 'K']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=整图AI生成嫌疑极高（PROBE分数0.9998），支持整体为假；已测量局部工具 trufor（E-721492c845）返回候选 c1（[198, 313, 974, 937]），响应值 0.893（区域响应明显），同区可靠性 0.470（中等），未达强候选标准（需响应≥0.75 且可靠性≥0.60），且原图无具体结构解释该响应，故局部编辑暂定为不确定。
- **建议**：已有正确专家证据却不必要弃权：校准置信度/证据采纳阈值，减少过度谨慎；保留合理弃权边界区分。；资产 `workbench_14195_assets/cases/4cbee47a39f11ffe90c9_orig.jpg` 等。

## 36afe02396151c371421 — FakeFlickr / Fake / Tampered
- **归因说明**：FakeFlickr 编辑：TruFor 所有候选最高 .693/.495 未命中GT（maskIoU .003），PIM历史亦未命中；B1 Uncertain（A+J 专家未定位，弱证据下弃权合理）。
- **TruFor 图级/候选**：score=0.23952198028564453 band=[0.2,0.4)；strong_n=0；best_maskIoU=0.001425；hit=False；top1=[('t1', 0.68, 0.495, False), ('t2', 0.693, 0.448, False), ('t3', 0.566, 0.678, False)]
- **PIM 图级派生/候选**：map_peak=0.8784313725490196 high_frac=0.03125690964033019；top=[('p1', 0.617, False), ('p2', 0.565, False), ('p3', 0.567, False)]
- **cross80_B0_main**：verdict/local=Real/Not tampered；primary=unclassified_missed_edit flags=[]；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=工具状态：已测量 probe(E-4bcaf25774)、trufor(E-495a28bc35)；失败 无；未调用 pim。 图像整体为真实，未发现局部编辑痕迹。PROBE 工具返回低 AI 生成分数，支持整体 Real；TruFor 未检测到强局部异常，且其主要候选区域无具体结构可解释异常，不足以支持局部 Tampered。
- **cross80_B1_A1Fix**：verdict/local=Real/Uncertain；primary=H flags=['H']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=图像整体为真实，PROBE 工具返回低档分数支持真实；局部编辑未发现明确证据，故保持 Uncertain。
- **建议**：合理弃权/证据不足：保持慎用 Uncertain，不以GT倒推必判；继续补专家/提示能力而非硬改标签。；资产 `workbench_14195_assets/cases/36afe02396151c371421_orig.jpg` 等。

## 81500121f77e9da1c737 — FakeFlickr / Fake / Tampered
- **归因说明**：FakeFlickr 编辑（四只狗）：TruFor 多候选 .723-.846/.37-.46 均命中GT（map高响应47.3%在GT），但均非强；B1 Not tampered 且 B1 交付候选未包含原始命中的正确候选（I：专家定位正确但正确区域未投递），同时模型以可靠性低/自然形态否决（B/D/E）。
- **TruFor 图级/候选**：score=0.3634437024593353 band=[0.2,0.4)；strong_n=0；best_maskIoU=0.126641；hit=True；top1=[('t1', 0.846, 0.372, True), ('t2', 0.783, 0.391, True), ('t3', 0.723, 0.46, True)]
- **PIM 图级派生/候选**：map_peak=0.9803921568627451 high_frac=0.11315981547037761；top=[('p1', 0.683, True), ('p2', 0.505, False)]
- **cross80_B0_main**：verdict/local=Fake/Not tampered；primary=I flags=['B', 'I', 'K']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=工具状态：已测量 probe(E-20d673f3be)、trufor(E-26d722227d)；失败 无；未调用 pim。 图像整体为AI生成，PROBE返回高分（0.999865）支持此结论；视觉上狗的形态、毛发纹理、边缘光影过渡及脚部与沙面接触处的细节异常，与AI生成图像特征一致；局部编辑未发现强证据，TruFor返回的高响应区域与原图内容一致且可靠性偏低，故判断为Not tampered，但不影响整体为Fake的结论。
- **cross80_B1_A1Fix**：verdict/local=Fake/Not tampered；primary=I flags=['B', 'I', 'K']；called=["trufor"] order=["probe","trufor"] pim_called=False；cited_hit=False citation_match=0.0；report=图像整体为AI生成，PROBE返回高分（0.999865）支持此结论；局部编辑未检测到强证据，TruFor返回低分（0.3634）且候选响应与原图内容一致，支持局部Not tampered。
- **建议**：专家正确候选未被投递：核查 top-N 截断/候选合并投递；本案例 815 B1 暴露正确命中候选未进入模型，属于投递/候选排序改进项。；资产 `workbench_14195_assets/cases/81500121f77e9da1c737_orig.jpg` 等。
