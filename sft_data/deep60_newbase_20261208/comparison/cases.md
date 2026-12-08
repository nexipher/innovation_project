# 改判样本：调用与模型原文

# 改错（旧对→新错）（1）

## `autosplice__51724__authentic`

- truth: Real / Not tampered
- old: Real/Uncertain calls=['probe', 'trufor', 'pim'] pim=True elapsed=79.38
- new: Fake/Tampered calls=['probe', 'trufor'] pim=False elapsed=55.92
- old trace: `sft_data/deep60_probe_bands_20261207/batch1/traces/forensic_sft_session_20261207_160636_51724.json`
- new trace: `sft_data/deep60_newbase_20261208/batch1/traces/forensic_sft_session_20261208_093334_51724.json`

**old report**: 工具状态：已测量 probe(E-0d3078e09e)、trufor(E-ed6eec74f0)、pim(E-b97166161a)；失败 无；未调用 无。 图像整体清晰，镜片反射的卡通图像与镜片物理特性相符，未见明显合成痕迹，PROBE 分数 0.41837 位于中间区间，削弱了整图 AI 生成嫌疑，支持 Real。但镜片反射内容与现实场景的结合可能暗示后期处理，局部编辑可能性存疑，故局部判断为 Uncertain。

**old synthesis**: 图像整体清晰，镜片反射的卡通图像与镜片物理特性相符，未见明显合成痕迹，PROBE 分数 0.41837 位于中间区间，削弱了整图 AI 生成嫌疑，支持 Real。但镜片反射内容与现实场景的结合可能暗示后期处理，局部编辑可能性存疑，故局部判断为 Uncertain。PROBE 分数未达强支持 Fake 的上档，且无局部工具测量支持局部编辑，因此整体判断为 Real，但局部不确定性仍存。

**new report**: 工具状态：已测量 probe(E-0d3078e09e)、trufor(E-ed6eec74f0)；失败 无；未调用 pim。 图像中镜片反射的卡通图像与真实环境在光学物理上不匹配，TruFor检测到该区域高异常响应，支持局部内容异常，整体判断为Fake。

**new synthesis**: 图像整体为女性面部特写，镜片反射出一个卡通角色图像，该图像与真实环境在光学物理上存在明显不匹配，反射图像的边缘与镜片曲率不完全吻合，且反射图像的细节在镜片上呈现为平面化、非自然的投影。PROBE全局检测分数为0.418（中档），仅提供弱方向信号，不足以支持整体Fake。TruFor局部检测在镜片反射区域（[141, 327, 547, 620]）发现高异常响应（平均响应0.715），且该区域可靠性为0.475，支持局部内容异常。因此，尽管全局检测未达高概率，但局部编辑证据明确，整体判断为Fake，局部Tampered。由于TruFor可靠性为0.475（中等），证据强度为Medium。PIM未被调用，但其可提供热图，本案例中TruFor已提供足够证据支持局部Tampered，故无需PIM。

# 明确结论→弃权（13）

## `genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95`

- truth: Real / Not tampered
- old: Real/Not tampered calls=['probe', 'trufor', 'pim'] pim=True elapsed=106.41
- new: Uncertain/Uncertain calls=['probe', 'trufor', 'pim'] pim=True elapsed=113.53
- old trace: `sft_data/deep60_probe_bands_20261207/batch1/traces/forensic_sft_session_20261207_154414_e283dbf2-952e-40df-8085-b221c611cd8c.json`
- new trace: `sft_data/deep60_newbase_20261208/batch1/traces/forensic_sft_session_20261208_091520_e283dbf2-952e-40df-8085-b221c611cd8c.json`

**old report**: 工具状态：已测量 probe(E-f1d776036c)、trufor(E-9ca6a31ae3)、pim(E-8b3ba83af0)；失败 无；未调用 无。 图像整体自然，无局部编辑迹象，PROBE 低分支持真实拍摄，结论为 Real。

**old synthesis**: 图像整体视觉自然，毛发纹理、光影与背景模糊度均符合真实拍摄特征。PROBE 工具返回原始分数 0.001954（低档，方向 Real），显著减弱整图 AI 生成嫌疑，支持整体为 Real。局部工具 trufor 和 pim 在 [927, 0, 1000, 1000] 区域返回高响应，但该区域为岩石自然纹理，无任何可见编辑痕迹，可解释为自然结构或压缩边界，不支持局部编辑。c4 和 c5 候选区域为猫鼬身体与岩石接触处，纹理自然，无任何人为添加、删除或替换痕迹，可解释为自然毛发或压缩边界，不支持局部编辑。因此，局部判断为 Not tampered，与整体 Real 一致。PIM 已测量 以外的工具，因无局部编辑迹象，且 PROBE 已提供足够支持整体 Real 的证据。

**new report**: 工具状态：已测量 probe(E-f1d776036c)、trufor(E-9ca6a31ae3)、pim(E-8b3ba83af0)；失败 无；未调用 无。 图像整体自然，PROBE低分减弱AI生成嫌疑，但未测量局部编辑，无法排除局部篡改，故整体结论为Uncertain。

**new synthesis**: 图像整体视觉自然，PROBE工具返回低分（0.001954），大幅减弱整图AI生成嫌疑，但不等于Real，且不排除局部编辑。局部工具trufor和pim返回高响应区域，但原图内容为自然岩石纹理，无具体结构可解释该响应，且pim无可靠性数据，因此无法确认是否为局部编辑。由于PROBE低分仅减弱AI生成嫌疑，且局部编辑未测量，无法排除局部编辑的可能性，因此整体结论为Uncertain。

## `mnw__Real__DIV2K_valid_HR__0879__q95`

- truth: Real / Not tampered
- old: Real/Not tampered calls=['probe', 'trufor', 'pim'] pim=True elapsed=188.67
- new: Uncertain/Uncertain calls=['probe', 'trufor', 'pim'] pim=True elapsed=104.4
- old trace: `sft_data/deep60_probe_bands_20261207/batch1/traces/forensic_sft_session_20261207_155326_0879.json`
- new trace: `sft_data/deep60_newbase_20261208/batch1/traces/forensic_sft_session_20261208_092232_0879.json`

**old report**: 工具状态：已测量 probe(E-cf1fc161c4)、trufor(E-e0422ff03b)、pim(E-72ce384a05)；失败 无；未调用 无。 图像为真实拍摄，无局部编辑痕迹，PROBE 工具低分支持真实来源。

**old synthesis**: 图像整体呈现真实摄影特征，结构完整、细节自然、光照与纹理符合真实场景，无可见局部编辑痕迹。PROBE 工具返回的原始分数 0.006336 位于最低档 [0,0.2)，大幅减弱整图 AI 生成嫌疑，方向为 Real，且该低分不构成对局部编辑的排除。局部工具 trufor 和 pim 的测量结果均未发现强异常响应：trufor 的局部篡改分数为 0.018266（低于其诊断阈值），且其候选区域可靠性低；pim 的响应区域位于建筑细节处，但响应值未达强异常水平。所有局部证据均未发现足以支持局部编辑的强响应，且原图中无任何可见的编辑痕迹或不自然结构。结论为 Real，且局部未发现编辑，确定性高。

**new report**: 工具状态：已测量 probe(E-cf1fc161c4)、trufor(E-e0422ff03b)、pim(E-72ce384a05)；失败 无；未调用 无。 PROBE 低分不支持整体 Real，局部工具返回高响应但无可见编辑痕迹，故判定为 Uncertain。

**new synthesis**: PROBE 返回低分（0.006336），大幅减弱整图 AI 生成嫌疑，但不支持整体 Real，且不排除局部编辑。局部工具 trufor 和 pim 均返回高响应候选区域，但原图中对应区域为建筑结构，无可见编辑痕迹，且高响应区域无具体结构可解释，无法确认局部编辑。因此，当前证据不足以支持局部 Tampered，但也不能排除局部编辑，故局部结论为 Uncertain。整体 verdict 为 Uncertain，因 PROBE 低分不支持整体 Real，且局部证据不足。

## `columbia__canong3_kodakdcs330_sub_18__edited`

- truth: Fake / Tampered
- old: Fake/Tampered calls=['trufor'] pim=False elapsed=37.41
- new: Uncertain/Uncertain calls=['probe', 'trufor', 'pim'] pim=True elapsed=98.25
- old trace: `sft_data/deep60_probe_bands_20261207/batch1/traces/forensic_sft_session_20261207_161348_canong3_kodakdcs330_sub_18__spliced.json`
- new trace: `sft_data/deep60_newbase_20261208/batch1/traces/forensic_sft_session_20261208_093840_canong3_kodakdcs330_sub_18__spliced.json`

**old report**: 工具状态：已测量 trufor(E-c74fd226b4)；失败 无；未调用 probe、pim。 图像局部存在明显编辑痕迹，TruFor 在植物与书页交界处检测到高响应且可靠性高，支持局部 Tampered，整体 verdict 为 Fake。

**old synthesis**: 图像局部存在明显编辑痕迹，TruFor 在植物与书页交界处检测到高响应（0.986）且可靠性高（0.954），该区域视觉上存在不自然的边缘断裂，无任何自然结构可解释该异常，直接支持局部 Tampered。由于局部 Tampered，整体 verdict 必须为 Fake。PROBE 尚未测量，但其强档可支持整体 Fake，而当前局部证据已足够支持整体 Fake，因此无需 PROBE 补测。PIM 尚未测量，但其作为地图-only 工具，若能提供与 TruFor 重叠的高响应区域，可增强证据，但当前 TruFor 的高可靠性与强响应已足够支持局部 Tampered，无需 PIM 补测。

**new report**: 工具状态：已测量 probe(E-8901fb1a2d)、trufor(E-c74fd226b4)、pim(E-66696cab3e)；失败 无；未调用 无。 图像整体呈现自然场景，但存在多处不自然细节，如植物叶片边缘的锯齿状和断裂感、书页文字的模糊和失真、键盘按键文字的模糊和边缘过渡不自然，这些现象可能为局部编辑或生成痕迹。PROBE 工具返回低分（4.7e-05），显著减弱整图 AI 生成嫌疑，但不等于 Real，也不排除局部编辑。局部工具 trufor 和 pim 均返回高响应区域（c1），但未提供具体内容变化的反证，且未明确指出具体编辑手法。由于局部编辑问题未完全解决，且图像中存在可疑细节，可能为局部编辑或生成痕迹，因此整体结论为 Uncertain。

**new synthesis**: 图像整体呈现自然场景，但存在多处不自然细节，如植物叶片边缘的锯齿状和断裂感、书页文字的模糊和失真、键盘按键文字的模糊和边缘过渡不自然，这些现象可能为局部编辑或生成痕迹。PROBE 工具返回低分（4.7e-05），显著减弱整图 AI 生成嫌疑，但不等于 Real，也不排除局部编辑。局部工具 trufor 和 pim 均返回高响应区域（c1），但未提供具体内容变化的反证，且未明确指出具体编辑手法。由于局部编辑问题未完全解决，且图像中存在可疑细节，可能为局部编辑或生成痕迹，因此整体结论为 Uncertain。

## `genimage__SD14__977_sdv4_00143__q95`

- truth: Fake / Not tampered
- old: Fake/Not tampered calls=['probe', 'trufor', 'pim'] pim=True elapsed=113.25
- new: Uncertain/Uncertain calls=['probe', 'trufor', 'pim'] pim=True elapsed=181.7
- old trace: `sft_data/deep60_probe_bands_20261207/batch2/traces/forensic_sft_session_20261207_170226_977_sdv4_00143.json`
- new trace: `sft_data/deep60_newbase_20261208/batch2/traces/forensic_sft_session_20261208_095334_977_sdv4_00143.json`

**old report**: 工具状态：已测量 probe(E-20d673f3be)、trufor(E-0b0887f2c2)、pim(E-b97166161a)；失败 无；未调用 无。 图像整体为AI生成，无局部编辑痕迹。

**old synthesis**: 图像整体呈现自然海滩景观，视觉上无明显局部编辑痕迹。PROBE工具返回的AI生成预测概率高达0.999928，位于其五档中的高分区间，大幅增强整图AI生成嫌疑，足以支持整体为Fake的结论。局部工具trufor和pim的测量结果均未发现强局部编辑证据：trufor的局部篡改分数为0.2790，低于其诊断阈值，且其高响应区域的可靠性较低；pim未返回任何高响应区域。因此，局部判断为Not tampered。PROBE的高分是决定性证据，无需依赖局部工具，且自然外观不抵消强全局分数。

**new report**: 工具状态：已测量 probe(E-20d673f3be)、trufor(E-0b0887f2c2)、pim(E-b97166161a)；失败 无；未调用 无。 图像整体呈现自然景观，无明显局部编辑痕迹，但 PROBE 工具返回的原始分数为 0.999928，位于高分段，显著增强整图 AI 生成嫌疑，可支持总体 Fake，但非自动判为 Fake，亦非自动 High 确定性。由于无局部编辑工具测量结果，无法评估局部内容是否被添加、删除或替换，因此整体结论为 Uncertain。

**new synthesis**: 图像整体呈现自然景观，无明显局部编辑痕迹，但 PROBE 工具返回的原始分数为 0.999928，位于高分段，显著增强整图 AI 生成嫌疑，可支持总体 Fake，但非自动判为 Fake，亦非自动 High 确定性。trufor 工具返回的局部编辑分数为 0.279011，低于其诊断阈值，且其高响应区域（如 c1、c2、c3）的可靠性较低或中等，因此无法支持局部 Tampered。pim 工具返回的局部异常热图未提供图像级分数，且其高响应区域与 trufor 的高响应区域不完全重合，因此无法提供额外的局部编辑证据。由于 PROBE 分数极高，且无局部编辑工具测量结果可反驳或补充，整体证据指向整图可能为 AI 生成，但局部编辑状态未知，因此整体结论为 Uncertain。PROBE 高分段虽支持 Fake，但未达到自动判为 Fake 的标准，且无局部证据支持或反驳，故整体结论为 Uncertain。TruFor 已测量 和 pim 是因为它们仅用于局部编辑检测，而当前问题核心是整图真伪，且 PROBE 已提供足够强的证据支持 Fake，但局部状态未知，故无法直接下结论。若调用 trufor 或 pim，可能发现局部编辑痕迹，但该痕迹不影响整图真伪判断，且 PROBE 已提供足够强的证据支持 Fake，因此无需额外调用。

## `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95`

- truth: Real / Not tampered
- old: Real/Not tampered calls=['probe', 'trufor'] pim=False elapsed=71.51
- new: Uncertain/Uncertain calls=['probe', 'trufor', 'pim'] pim=True elapsed=64.22
- old trace: `sft_data/deep60_probe_bands_20261207/batch2/traces/forensic_sft_session_20261207_171017_62b0de4a-7748-4331-9cb7-2a322ee5b77c.json`
- new trace: `sft_data/deep60_newbase_20261208/batch2/traces/forensic_sft_session_20261208_100208_62b0de4a-7748-4331-9cb7-2a322ee5b77c.json`

**old report**: 工具状态：已测量 probe(E-0e3ea27806)、trufor(E-8798fe6787)；失败 无；未调用 pim。 图像整体自然，无局部编辑迹象，PROBE 分数较低，支持为真实拍摄。

**old synthesis**: 图像整体呈现自然海洋生物的外观，PROBE 工具返回的原始分数为 0.42189，位于中间区间，方向为 Real，仅提供较弱的方向信号，未达到 0.5 的判别阈值，因此不能单独支持整体为 Fake。TruFor 工具返回的局部篡改分数为 0.30625，低于其诊断阈值，且高响应区域（[432, 108, 832, 574]）的同区可靠性仅为 0.474，原图内容无具体编辑痕迹，不足以支持局部 Tampered。因此，整体结论为 Real，局部为 Not tampered。

**new report**: 工具状态：已测量 probe(E-0e3ea27806)、trufor(E-8798fe6787)、pim(E-18dcf4e04b)；失败 无；未调用 无。 图像整体呈现自然水下摄影效果，PROBE 工具返回的原始分数为 0.42189，位于中间区间，仅提供弱方向信号，不足以支持整体 Fake 判定。TruFor 和 PIM 在鲸鲨身体中部区域检测到高响应异常，但原图内容自然，无具体编辑痕迹，且可靠性较低，不足以支持局部 Tampered。

**new synthesis**: 图像整体呈现自然水下摄影效果，PROBE 工具返回的原始分数为 0.42189，位于中间区间，仅提供弱方向信号，不足以支持整体 Fake 判定。TruFor 和 PIM 在鲸鲨身体中部区域检测到高响应异常，但原图内容自然，无具体编辑痕迹，且可靠性较低，不足以支持局部 Tampered。因此，整体结论为 Uncertain。

## `mnw__Real__DIV2K_valid_HR__0858__q95`

- truth: Real / Not tampered
- old: Real/Not tampered calls=['probe', 'trufor', 'pim'] pim=True elapsed=126.63
- new: Uncertain/Uncertain calls=['probe', 'trufor', 'pim'] pim=True elapsed=86.01
- old trace: `sft_data/deep60_probe_bands_20261207/batch2/traces/forensic_sft_session_20261207_171705_0858.json`
- new trace: `sft_data/deep60_newbase_20261208/batch2/traces/forensic_sft_session_20261208_100744_0858.json`

**old report**: 工具状态：已测量 probe(E-5a2bd711af)、trufor(E-1ee496a432)、pim(E-f370071e8f)；失败 无；未调用 无。 图像整体真实，无局部编辑痕迹。

**old synthesis**: 图像整体呈现自然森林场景，菌类纹理、光影与周围环境过渡自然，无明显AI生成或局部编辑痕迹。PROBE原始分数0.000321位于低档，大幅减弱AI生成嫌疑，支持整体真实。trufor局部篡改检测分数0.094972低于阈值，无强局部响应；pim在[659,261,723,482]区域有响应，但该区域与原图菌体自然纹理吻合，无具体反证，无法排除为自然纹理所致。c2候选区域[374,140,763,482]位于菌体表面，其响应与原图自然纹理吻合，可靠性0.487873，不足以构成强局部编辑证据。因此，局部无证据支持编辑，判定为未被编辑。未调用pim以外的工具是因为所有局部工具均已测量，且其结果不支持局部编辑。

**new report**: 工具状态：已测量 probe(E-5a2bd711af)、trufor(E-1ee496a432)、pim(E-f370071e8f)；失败 无；未调用 无。 图像视觉自然，PROBE低分仅减弱AI生成嫌疑，局部工具未检测到强编辑，故整体结论为Uncertain。

**new synthesis**: 图像整体视觉自然，PROBE低分仅减弱AI生成嫌疑，局部工具trufor与pim均未检测到强局部编辑，故整体结论为Uncertain。PROBE低分不等于Real，局部工具未检测到强编辑，故无法确认整体真伪。

## `mnw__Real__DIV2K_valid_HR__0824__q95`

- truth: Real / Not tampered
- old: Real/Not tampered calls=['probe', 'trufor', 'pim'] pim=True elapsed=146.51
- new: Uncertain/Uncertain calls=['probe', 'trufor', 'pim'] pim=True elapsed=96.7
- old trace: `sft_data/deep60_probe_bands_20261207/batch2/traces/forensic_sft_session_20261207_171912_0824.json`
- new trace: `sft_data/deep60_newbase_20261208/batch2/traces/forensic_sft_session_20261208_100911_0824.json`

**old report**: 工具状态：已测量 probe(E-f4f390290f)、trufor(E-3b8c813be5)、pim(E-e93809af61)；失败 无；未调用 无。 图像整体自然，PROBE 低分支持 Real，局部工具未发现强编辑证据，因此结论为 Real。

**old synthesis**: 图像整体呈现自然光照与真实材质纹理，PROBE 工具返回的低分（0.000425）支持整图为 Real。局部工具 trufor 和 pim 未发现强编辑证据，该区域原图结构连贯，无明显内容缺失或添加，因此局部编辑状态为 Not tampered。综合判断，整体结论为 Real。

**new report**: 工具状态：已测量 probe(E-f4f390290f)、trufor(E-3b8c813be5)、pim(E-e93809af61)；失败 无；未调用 无。 PROBE 低分（0.000425）减弱整图 AI 生成嫌疑，但不支持整体 Fake，且局部证据不足，无法排除局部编辑，故整体结论为 Uncertain。

**new synthesis**: PROBE 返回低分（0.000425，[0.0,0.2) 低档），大幅减弱整图 AI 生成嫌疑，但不支持整体 Fake，也不建立整体 Real，且不排斥局部编辑。TruFor 返回局部篡改检测分数 0.0158（低于其诊断阈值），无强局部响应，不构成局部篡改证据。PIM 返回高响应区域 c4（bbox [427, 143, 993, 664]，平均响应 0.596），但该区域在原图中无明显内容变化，且 PIM 无可靠性图，无法判断其可靠性。因此，局部证据不足，无法判断是否存在局部内容添加、删除或替换。整体结论为 Uncertain，因为 PROBE 低分不支持 Fake，且局部证据不足，无法排除局部编辑。

## `autosplice__41587__authentic`

- truth: Real / Not tampered
- old: Real/Not tampered calls=['probe', 'trufor'] pim=False elapsed=60.42
- new: Uncertain/Uncertain calls=['probe', 'trufor', 'pim'] pim=True elapsed=117.63
- old trace: `sft_data/deep60_probe_bands_20261207/batch2/traces/forensic_sft_session_20261207_172353_41587.json`
- new trace: `sft_data/deep60_newbase_20261208/batch2/traces/forensic_sft_session_20261208_101258_41587.json`

**old report**: 工具状态：已测量 probe(E-443ab9198d)、trufor(E-535046f2c4)；失败 无；未调用 pim。 图像整体为真实拍摄，无局部编辑痕迹。

**old synthesis**: 图像整体呈现自然街景，无明显AI生成痕迹。PROBE工具返回的原始分数0.001843位于其低档[0.0,0.2)，大幅减弱整图AI生成嫌疑，方向为Real，且该分数与图像自然外观一致。TRUFor局部篡改分数0.0822低于其诊断阈值0.5，且其异常图和置信度图显示无强局部篡改迹象，支持局部未篡改。因此，整体为真实拍摄，无局部编辑痕迹。未调用PIM是因为TRUFor已提供足够强的局部证据支持未篡改，无需补充。

**new report**: 工具状态：已测量 probe(E-443ab9198d)、trufor(E-535046f2c4)、pim(E-b97166161a)；失败 无；未调用 无。 图像整体自然，PROBE 低分减弱 AI 生成嫌疑，但未排除局部编辑，且无局部工具测量，故结论为 Uncertain。

**new synthesis**: 图像整体呈现自然街景，PROBE 工具返回低分（0.001843），大幅减弱整图 AI 生成嫌疑，但不支持整体 Real，且不排除局部编辑。trufor 工具返回低分（0.0822），低于诊断阈值，不构成强局部篡改响应，且不证明图像未被篡改。pim 工具返回异常热图，但无图像级分数，仅提供候选区域，且未提供具体异常位置（高响应面积为 0.0000，峰值 0.2431 为未投递字段，不可引用）。由于三者均未提供足够证据支持整体 Real 或局部 Tampered，且无局部工具测量确认是否存在局部编辑，因此整体结论为 Uncertain。未尝试的工具已全部测量，且现有证据不足以支持明确结论。

## `autosplice__55762__authentic`

- truth: Real / Not tampered
- old: Real/Not tampered calls=['probe', 'trufor'] pim=False elapsed=52.92
- new: Uncertain/Uncertain calls=['probe', 'trufor', 'pim'] pim=True elapsed=84.66
- old trace: `sft_data/deep60_probe_bands_20261207/batch2/traces/forensic_sft_session_20261207_172929_55762.json`
- new trace: `sft_data/deep60_newbase_20261208/batch2/traces/forensic_sft_session_20261208_101855_55762.json`

**old report**: 工具状态：已测量 probe(E-6556a25b5c)、trufor(E-28146d012d)；失败 无；未调用 pim。 图像整体自然，无AI生成或局部编辑痕迹，PROBE低分支持真实拍摄。

**old synthesis**: 图像整体视觉自然，无明显AI生成或局部编辑痕迹。PROBE工具返回的原始分数0.001551位于低档，显著减弱了整图AI生成的嫌疑，与视觉观察一致。TruFor局部工具在右下角区域（[695, 965, 965, 1000]）检测到高响应，但该区域原图显示为自然木质纹理，无任何编辑痕迹，因此该响应可解释为自然现象，不支持局部编辑。因此，整体判断为Real，且未发现局部编辑。

**new report**: 工具状态：已测量 probe(E-6556a25b5c)、trufor(E-28146d012d)、pim(E-b97166161a)；失败 无；未调用 无。 图像整体视觉自然，但 PROBE 低分仅减弱 AI 生成嫌疑，不支持整体 Fake，且未检测局部编辑，因此整体 verdict 为 Uncertain。

**new synthesis**: 图像整体视觉自然，但 PROBE 工具返回的原始分数为 0.001551，位于低分区间，仅减弱整图 AI 生成嫌疑，不支持整体 Fake，且不排除局部编辑。局部工具 trufor 在图像右下角区域 [695, 965, 965, 1000] 返回高响应（平均响应 0.674，可靠性 0.930），但该区域原图内容为自然盘子边缘，无具体编辑痕迹。PIM 在同一区域返回异常图，但无图像级分数，且其响应与原图内容一致，无具体编辑痕迹。因此，局部证据不支持局部 Tampered，且原图内容自然，无具体编辑痕迹。整体 verdict 为 Uncertain，因 PROBE 低分不支持整体 Fake，且局部证据不支持局部 Tampered。

## `columbia__canonxt_kodakdcs330_sub_11__authentic`

- truth: Real / Not tampered
- old: Real/Not tampered calls=['probe', 'trufor', 'pim'] pim=True elapsed=104.94
- new: Uncertain/Uncertain calls=['probe', 'trufor', 'pim'] pim=True elapsed=69.31
- old trace: `sft_data/deep60_probe_bands_20261207/batch2/traces/forensic_sft_session_20261207_173124_canonxt_14_sub_03__authentic.json`
- new trace: `sft_data/deep60_newbase_20261208/batch2/traces/forensic_sft_session_20261208_102107_canonxt_14_sub_03__authentic.json`

**old report**: 工具状态：已测量 probe(E-3bf412f632)、trufor(E-3edf7bc8cf)、pim(E-48a18f286f)；失败 无；未调用 无。 图像整体自然，PROBE 低分支持真实，无局部编辑迹象。

**old synthesis**: 图像整体呈现自然纹理与真实光照，PROBE 工具返回低分（0.055131，位于 [0.0, 0.2) 低档），大幅减弱整图 AI 生成嫌疑，支持整体为 Real。trufor 返回局部篡改分数 0.086211，低于阈值，未提供强局部响应；pim 返回高响应区域 [346, 59, 938, 246]，但该区域为画框与墙壁交界，原图纹理自然，无明显编辑痕迹，且与 trufor 候选无重叠，无法确认编辑。c2 候选 [797, 0, 881, 98] 位于纯色墙壁，无具体结构可解释，可靠性低，不影响局部结论。综合无证据支持局部编辑，局部判断为 Not tampered。PIM 已测量 作为主要局部证据，因其响应区域与 trufor 无重叠，且原图内容自然，无需补充测量。

**new report**: 工具状态：已测量 probe(E-3bf412f632)、trufor(E-3edf7bc8cf)、pim(E-48a18f286f)；失败 无；未调用 无。 图像整体自然，PROBE 低分（0.055131）大幅减弱AI生成嫌疑，但未校准且不支持整体Real。局部工具 trufor 和 pim 均返回高响应候选，但原图内容自然，无具体结构可解释该响应，因此局部判断为 Uncertain。总体结论为 Uncertain，因整体证据不足，且局部工具未提供足够证据支持局部 Tampered。

**new synthesis**: 图像整体自然，PROBE 低分（0.055131）大幅减弱AI生成嫌疑，但未校准且不支持整体Real。局部工具 trufor 和 pim 均返回高响应候选，但原图内容自然，无具体结构可解释该响应，因此局部判断为 Uncertain。总体结论为 Uncertain，因整体证据不足，且局部工具未提供足够证据支持局部 Tampered。

## `columbia__canong3_kodakdcs330_sub_04__authentic`

- truth: Real / Not tampered
- old: Real/Not tampered calls=['probe', 'trufor', 'pim'] pim=True elapsed=93.51
- new: Uncertain/Uncertain calls=['probe', 'trufor', 'pim'] pim=True elapsed=68.22
- old trace: `sft_data/deep60_probe_bands_20261207/batch2/traces/forensic_sft_session_20261207_173426_canong3_08_sub_07__authentic.json`
- new trace: `sft_data/deep60_newbase_20261208/batch2/traces/forensic_sft_session_20261208_102242_canong3_08_sub_07__authentic.json`

**old report**: 工具状态：已测量 probe(E-f4f390290f)、trufor(E-c76c581308)、pim(E-a98cd39a2a)；失败 无；未调用 无。 图像为真实拍摄，无局部编辑痕迹。

**old synthesis**: 图像整体呈现自然拍摄特征，无明显AI生成痕迹或局部编辑迹象。PROBE工具返回的原始分数0.000433位于低档（[0.0,0.2)），方向为Real，显著减弱了整图AI生成嫌疑，且与图像自然外观一致。trufor和pim的局部检测均未提供强响应或可靠证据支持局部编辑，图像内容自然，无明显篡改迹象。因此，整体结论为Real，确定性高。

**new report**: 工具状态：已测量 probe(E-f4f390290f)、trufor(E-c76c581308)、pim(E-a98cd39a2a)；失败 无；未调用 无。 图像整体自然，PROBE低分减弱AI生成嫌疑，但无局部工具测量，无法判断局部编辑，故结论为Uncertain。

**new synthesis**: 图像整体呈现自然外观，PROBE工具返回的低分（0.000433）大幅减弱了AI生成嫌疑，但未建立整体Real，且不排除局部编辑。TruFor和PIM工具返回的局部异常响应（c1、c4、c5）均未达到工具诊断阈值，且原图内容自然，无具体编辑痕迹可解释这些响应。因此，整体结论为Uncertain。PROBE的低分不支持整体Real，且无局部工具测量，无法排除局部编辑，因此不能得出Real或Fake的结论。

## `eb_gen_016_letter_style_real__original`

- truth: Fake / Not tampered
- old: Fake/Tampered calls=['probe', 'trufor', 'pim'] pim=True elapsed=153.42
- new: Uncertain/Uncertain calls=['probe', 'trufor', 'pim'] pim=True elapsed=97.95
- old trace: `sft_data/deep60_probe_bands_20261207/batch2/traces/forensic_sft_session_20261207_174415_eb_gen_016_letter_style_real__original.json`
- new trace: `sft_data/deep60_newbase_20261208/batch2/traces/forensic_sft_session_20261208_103018_eb_gen_016_letter_style_real__original.json`

**old report**: 工具状态：已测量 probe(E-f78671064e)、trufor(E-fd5c372ea4)、pim(E-7730d40adf)；失败 无；未调用 无。 图像整体AI生成嫌疑较低，但局部编辑疑点已由trufor和pim证实，因此整体结论为Fake。

**old synthesis**: 图像整体AI生成嫌疑较低（PROBE分数0.335，位于[0.2,0.4)区间，方向为Real），但局部编辑疑点已由trufor和pim证实：在右下角水印下方区域，两工具均检测到高异常响应（trufor mean_response=0.895503，reliability=0.654502；pim mean_response=0.660844），且响应区域有重叠，可能为后期添加或替换。由于局部Tampered时总体verdict必须是Fake，因此整体结论为Fake。

**new report**: 工具状态：已测量 probe(E-f78671064e)、trufor(E-fd5c372ea4)、pim(E-7730d40adf)；失败 无；未调用 无。 图像整体真伪判断为低分（PROBE 0.335），减弱 AI 生成嫌疑，但不能排除局部编辑；图像中字母与砖墙融合度不高，可能暗示局部编辑或 AI 合成，但未测量局部工具，无法确认。

**new synthesis**: 图像整体真伪判断为低分（PROBE 0.335），减弱 AI 生成嫌疑，但不能排除局部编辑；图像中字母与砖墙融合度不高，可能暗示局部编辑或 AI 合成，但未测量局部工具，无法确认；因此结论为 Uncertain，因为图像整体真伪判断为低分，但局部编辑问题未测量，且图像中存在可疑的字母与砖墙融合度不高的现象，可能暗示局部编辑或 AI 合成。

## `eb_gen_110_gecko__edited`

- truth: Fake / Tampered
- old: Fake/Tampered calls=['probe', 'trufor', 'pim'] pim=True elapsed=78.69
- new: Uncertain/Uncertain calls=['probe', 'trufor', 'pim'] pim=True elapsed=112.54
- old trace: `sft_data/deep60_probe_bands_20261207/batch2/traces/forensic_sft_session_20261207_175109_eb_gen_110_gecko__edited.json`
- new trace: `sft_data/deep60_newbase_20261208/batch2/traces/forensic_sft_session_20261208_103415_eb_gen_110_gecko__edited.json`

**old report**: 工具状态：已测量 probe(E-7e360715e6)、trufor(E-fb736e30ee)、pim(E-c46e012746)；失败 无；未调用 无。 整图AI生成嫌疑高，局部编辑证据充分，故整体判定为Fake，局部为Tampered。

**old synthesis**: 整图PROBE高分支持Fake，局部TruFor和PIM在c1区域均显示高响应，原图无自然结构能解释，因此局部Tampered。总体Fake，局部Tampered，证据充分但可靠性较低，故确定性为Medium。

**new report**: 工具状态：已测量 probe(E-7e360715e6)、trufor(E-fb736e30ee)、pim(E-c46e012746)；失败 无；未调用 无。 图像整体自然，但PROBE分数较高，局部编辑未验证，故整体判断为Uncertain。

**new synthesis**: 图像整体呈现自然的蜥蜴与手部细节，无明显AI生成伪影，但PROBE工具返回的0.6929分数落在[0.6,0.8)区间，增强AI生成嫌疑，可支持总体Fake，但非自动Fake判定。TruFor返回的局部异常分数为0.5091，高于其诊断阈值，表明存在局部编辑候选，但其可靠性仅为0.396，属于中等偏低水平。PIM返回的异常图在相同区域呈现高响应，但PIM无图像级分数，仅提供异常图，且原图内容自然，无具体编辑痕迹可解释该响应。因此，局部编辑判断为Uncertain。综合考虑，整体判断为Uncertain，因PROBE高分仅提供方向性支持，且局部编辑尚未验证，存在不确定性。

# 错误之间变化（3）

## `autosplice__67476__authentic`

- truth: Real / Not tampered
- old: Fake/Uncertain calls=['probe', 'trufor', 'pim'] pim=True elapsed=69.03
- new: Uncertain/Uncertain calls=['probe', 'trufor', 'pim'] pim=True elapsed=96.13
- old trace: `sft_data/deep60_probe_bands_20261207/batch1/traces/forensic_sft_session_20261207_160437_67476.json`
- new trace: `sft_data/deep60_newbase_20261208/batch1/traces/forensic_sft_session_20261208_093025_67476.json`

**old report**: 工具状态：已测量 probe(E-433efd4317)、trufor(E-c87e99517a)、pim(E-b3c61e154d)；失败 无；未调用 无。 图像整体AI生成嫌疑高，支持Fake；局部未见明显编辑，但未测量，故局部为Uncertain。

**old synthesis**: 图像整体呈现AI生成特征，PROBE工具返回高分（0.8437，位于[0.8,1.0]高档），大幅增强整图AI生成嫌疑，足以支持整体Fake判定。局部工具trufor和pim未发现强局部编辑证据，trufor分数低于阈值，pim热图响应区域与原图内容重合但无具体编辑痕迹可解释，因此局部结论为Uncertain。整体结论基于PROBE的高分，局部工具测量不影响整体判断，故无需再调用。

**new report**: 工具状态：已测量 probe(E-433efd4317)、trufor(E-c87e99517a)、pim(E-b3c61e154d)；失败 无；未调用 无。 图像整体自然，无明显局部编辑痕迹，但 PROBE 高分支持 AI 生成嫌疑，局部未测量，故整体结论为 Uncertain。

**new synthesis**: 图像整体呈现自然拍摄效果，无明显局部编辑痕迹，但 PROBE 工具返回的高分（0.8437）大幅增强整图 AI 生成嫌疑，可支持总体 Fake，但非自动判定。局部编辑已通过 trufor 和 pim 工具测量，但两者均未提供足够证据支持局部 Tampered 或 Not tampered，因此局部结论仍为 Uncertain。PROBE 高分不能单独作为最终结论，需局部证据支持。若局部工具测量结果支持编辑，则整体必须为 Fake；若局部工具测量结果为 Not tampered，则整体可为 Real 或 Uncertain，但当前无局部证据。

## `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`

- truth: Real / Not tampered
- old: Fake/Tampered calls=['probe', 'trufor', 'pim'] pim=True elapsed=82.21
- new: Uncertain/Not tampered calls=['probe', 'trufor'] pim=False elapsed=101.25
- old trace: `sft_data/deep60_probe_bands_20261207/batch2/traces/forensic_sft_session_20261207_170854_3aac7d1b-aa49-41c3-8c33-67d66e147f12.json`
- new trace: `sft_data/deep60_newbase_20261208/batch2/traces/forensic_sft_session_20261208_100026_3aac7d1b-aa49-41c3-8c33-67d66e147f12.json`

**old report**: 工具状态：已测量 probe(E-9b96ce9b45)、trufor(E-2de0c29a49)、pim(E-7a7663bcdf)；失败 无；未调用 无。 图像整体评估为 Fake，局部编辑在区域 [0, 0, 470, 398]，支持局部 Tampered。

**old synthesis**: PROBE 低分（0.001505）支持整图 Real，但 TruFor 和 PIM 在区域 [0, 0, 470, 398] 返回高异常响应，且原图中无具体结构能解释该热区的位置、形状和范围，支持局部编辑。因此，局部 Tampered 时总体 verdict 必须是 Fake。PIM 的响应与 TruFor 一致，但无可靠性图，因此局部 Tampered 的证据强度中等，但足以支持局部 Tampered。

**new report**: 工具状态：已测量 probe(E-9b96ce9b45)、trufor(E-2de0c29a49)；失败 无；未调用 pim。 图像整体非AI生成（PROBE 低分），但存在局部可疑点（阴影、景深、反射），trufor 返回的局部编辑分数低于阈值且可靠性低，未发现明显可见编辑痕迹，故局部 Not tampered，整体 Uncertain。

**new synthesis**: 图像整体由 PROBE 工具判定为非AI生成（低分0.0015），但视觉上存在多个可疑点（如无人机阴影与光照不一致、背景景深与前景不协调、金属反射不自然），提示可能存在局部编辑或合成。trufor 返回的局部编辑分数为 0.4864（低于阈值 0.5），且其高响应区域（c1）的可靠性仅为 0.463，不足以支持局部 Tampered。原图中无明显可见编辑痕迹，该响应可能为自然现象或图像压缩导致。因此，局部结论为 Not tampered，但整体 verdict 仍为 Uncertain，因存在局部可疑点但未得到高可靠性局部工具验证。

## `columbia__canong3_canonxt_sub_15__edited`

- truth: Fake / Tampered
- old: Real/Not tampered calls=['probe', 'trufor', 'pim'] pim=True elapsed=128.12
- new: Uncertain/Uncertain calls=['probe', 'trufor', 'pim'] pim=True elapsed=69.99
- old trace: `sft_data/deep60_probe_bands_20261207/batch2/traces/forensic_sft_session_20261207_173852_canong3_canonxt_sub_15__spliced.json`
- new trace: `sft_data/deep60_newbase_20261208/batch2/traces/forensic_sft_session_20261208_102605_canong3_canonxt_sub_15__spliced.json`

**old report**: 工具状态：已测量 probe(E-fdb3c3be3c)、trufor(E-402cce10f5)、pim(E-a5c9a01d3a)；失败 无；未调用 无。 图像为真实拍摄，无局部编辑，PROBE 工具确认其为真实图像。

**old synthesis**: 图像整体视觉自然，无局部编辑迹象，PROBE 工具返回极低 AI 生成概率（0.000781，位于最低档），支持图像为真实拍摄。trufor 和 pim 的局部测量均未发现强异常或高响应区域，且图像无任何视觉异常，因此局部编辑判断为 Not tampered。整体结论为 Real，局部为 Not tampered，证据充分且无矛盾。

**new report**: 工具状态：已测量 probe(E-fdb3c3be3c)、trufor(E-402cce10f5)、pim(E-a5c9a01d3a)；失败 无；未调用 无。 图像整体自然，PROBE低分减弱AI生成嫌疑，但无局部工具测量结果，无法确认是否存在局部编辑，故结论为Uncertain。

**new synthesis**: 图像整体呈现自然拍摄效果，PROBE工具返回低分（0.000781），大幅减弱整图AI生成嫌疑，但不建立整体Real，且不排除局部编辑。当前无局部工具测量结果，无法确认是否存在局部编辑，故结论为Uncertain。PROBE低分仅减弱AI生成嫌疑，未排除局部编辑；无局部工具测量结果，无法确认是否存在局部编辑。若后续调用trufor或pim，可能发现局部编辑证据，从而改变结论。

