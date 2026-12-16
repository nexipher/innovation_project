# 200 图代表性案例

## AutoSplice 编辑图

| sample | truth | 快判 | 自主深判（局部） | 固定深判（局部） |
|---|---|---|---|---|
| `autosplice__58891__edited` | Fake/Tampered | Fake | Real（Not tampered） | Fake（Tampered） |
| `autosplice__73034__edited` | Fake/Tampered | Fake | Fake（Uncertain） | Fake（Tampered） |
| `autosplice__42821__edited` | Fake/Tampered | Fake | Fake（Uncertain） | Fake（Tampered） |
| `autosplice__54568__edited` | Fake/Tampered | Fake | Fake（Tampered） | Fake（Tampered） |
| `autosplice__60340__edited` | Fake/Tampered | Fake | Uncertain（Uncertain） | Fake（Tampered） |
| `autosplice__60137__edited` | Fake/Tampered | Fake | Fake（Uncertain） | Fake（Tampered） |
| `autosplice__46937__edited` | Fake/Tampered | Fake | Fake（Uncertain） | Fake（Tampered） |
| `autosplice__63062__edited` | Fake/Tampered | Fake | Fake（Tampered） | Fake（Tampered） |
| `autosplice__41759__edited` | Fake/Tampered | Fake | Fake（Uncertain） | Fake（Tampered） |
| `autosplice__64375__edited` | Fake/Tampered | Fake | Fake（Not tampered） | Fake（Tampered） |
| `autosplice__41734__edited` | Fake/Tampered | Real | Real（Not tampered） | Real（Not tampered） |
| `autosplice__69949__edited` | Fake/Tampered | Fake | Fake（Tampered） | Fake（Tampered） |
| `autosplice__47470__edited` | Fake/Tampered | Fake | Fake（Tampered） | Fake（Tampered） |
| `autosplice__46873__edited` | Fake/Tampered | Fake | Fake（Not tampered） | Fake（Tampered） |
| `autosplice__64593__edited` | Fake/Tampered | Fake | Fake（Tampered） | Fake（Tampered） |
| `autosplice__50998__edited` | Fake/Tampered | Real | Real（Not tampered） | Fake（Tampered） |
| `autosplice__71618__edited` | Fake/Tampered | Fake | Fake（Tampered） | Fake（Tampered） |
| `autosplice__51191__edited` | Fake/Tampered | Fake | Real（Not tampered） | Fake（Tampered） |
| `autosplice__53270__edited` | Fake/Tampered | Fake | Fake（Tampered） | Fake（Tampered） |
| `autosplice__70144__edited` | Fake/Tampered | Fake | Fake（Uncertain） | Fake（Tampered） |

## 自主快判：总体错误与弃权

| sample | dataset | truth | verdict | local | calls | report |
|---|---|---|---|---|---|---|
| `mnw__Midjourney_v7__Midjourney_v7_15f391481c3f47c0bde5b27d6__q95` | MNW | Fake | Real | — | 2 | 工具状态：已测量 probe(E-3463447a97)、trufor(E-ac8c4ef3c2)；失败 无；未调用 pim。 整图AI生成概率低（0.348），局部编辑证据不足且可靠性低，支持真实拍摄。 |
| `autosplice__58891__authentic` | AutoSplice | Real | Uncertain | — | 3 | 工具状态：已测量 probe(E-78873339af)、trufor(E-1c0f5c4621)、pim(E-c1ce5db343)；失败 无；未调用 无。 整图来源为真实倾向，但局部编辑检测未发现强证据，无法排除局部篡改可能 |
| `autosplice__73034__authentic` | AutoSplice | Real | Fake | — | 1 | 工具状态：已测量 probe(E-30d8385c6f)；失败 无；未调用 trufor、pim。 整图AI生成证据（probe得分0.91）支持Fake，局部未测不影响整体结论 |
| `columbia__canong3_canonxt_sub_25__edited` | Columbia | Fake | Uncertain | — | 3 | 工具状态：已测量 probe(E-13e18eaa70)、trufor(E-4da1985814)、pim(E-4d0b48af32)；失败 无；未调用 无。 局部编辑候选区域（[0,0,1000,490]）异常响应高但无原图内容解释，且整图AI生成概率极低，证据不足支持明确结论。 |
| `eb_gen_083_wombat__original` | EditBench | Fake | Uncertain | — | 3 | 工具状态：已测量 probe(E-46b27da87b)、trufor(E-6d2e1bfbb7)、pim(E-f505e612ae)；失败 无；未调用 无。 图像风格为绘画，probe 低分支持真实倾向，但局部编辑未测且无明确编辑证据，无法确定是否为AI生成或局部编辑。 |
| `eb_gen_095_letter_style_outdoor__edited` | EditBench | Fake | Uncertain | — | 1 | 工具状态：已测量 trufor(E-c1c21e4e4e)；失败 无；未调用 probe、pim。 局部编辑检测分数低于阈值，且无强编辑证据支持；整图真伪未测，证据不足 |
| `eb_gen_083_wombat__edited` | EditBench | Fake | Uncertain | — | 1 | 工具状态：已测量 probe(E-daf57f8b19)；失败 无；未调用 trufor、pim。 probe 判定整图为真实来源，但图像中存在疑似后期添加的人类手掌与水印，局部编辑可能性未排除，证据不足。 |
| `mnw__DIV2K_valid_HR__0805__q95` | MNW | Real | Uncertain | — | 1 | 工具状态：已测量 probe(E-28d7cd9116)；失败 无；未调用 trufor、pim。 整图AI生成证据不足（probe得分0.00115），局部编辑未测，无法排除局部编辑可能。 |
| `autosplice__46937__authentic` | AutoSplice | Real | Fake | — | 1 | 工具状态：已测量 probe(E-f2abcbf639)；失败 无；未调用 trufor、pim。 整图AI生成概率极高（probe 0.996），支持整体为AI生成；局部编辑未测但不影响整体结论。 |
| `autosplice__64375__authentic` | AutoSplice | Real | Fake | — | 2 | 工具状态：已测量 probe(E-5a2bd711af)、trufor(E-e5c829459f)；失败 无；未调用 pim。 局部编辑检测工具 TruFor 在图像底部区域发现高响应（平均0.672，可靠性0.652），且无原图内容可解释该响应，支持局部编辑存在，故整体判定为伪造。 |
| `columbia__canong3_kodakdcs330_sub_12__authentic` | Columbia | Real | Fake | — | 1 | 工具状态：已测量 probe(E-835d0ec027)；失败 无；未调用 trufor、pim。 整图AI生成概率0.6538（高于阈值0.5），支持整体为AI生成；局部未测不影响整体结论。 |
| `columbia__nikond70_canonxt_sub_06__edited` | Columbia | Fake | Real | — | 2 | 工具状态：已测量 probe(E-cf1fc161c4)、trufor(E-d37b62cb18)；失败 无；未调用 pim。 整图来源 probe 显示低生成概率（0.0063），支持真实拍摄；局部 TruFor 异常响应未被原图内容明确解释，不足以支持局部编辑，故总体仍为 Real。 |
| `eb_gen_104_llama__original` | EditBench | Fake | Real | — | 2 | 工具状态：已测量 probe(E-91da05d9cf)、trufor(E-e62155a5ef)；失败 无；未调用 pim。 整图来源工具显示低AI生成概率，局部工具未发现强编辑证据，图像整体自然。 |
| `eb_gen_017_letter_style_painting__original` | EditBench | Fake | Uncertain | — | 1 | 工具状态：已测量 probe(E-418cb9777b)；失败 无；未调用 trufor、pim。 probe 低分支持真实，但图像风格与AI生成特征矛盾，局部未测无法排除AI生成或编辑，证据不足 |
| `eb_gen_099_monkey__original` | EditBench | Fake | Uncertain | — | 1 | 工具状态：已测量 probe(E-9cc828850f)；失败 无；未调用 trufor、pim。 probe 低分支持 Real，但图像风格与水印暗示 AI 生成，局部未测无法排除编辑，证据矛盾且不充分。 |
| `eb_gen_048_cat__edited` | EditBench | Fake | Real | — | 2 | 工具状态：已测量 probe(E-e1ba62ef01)、trufor(E-88d83ee76d)；失败 无；未调用 pim。 整图来源检测支持真实拍摄，局部编辑检测无强响应且可靠性低，图像整体自然。 |
| `eb_gen_099_monkey__edited` | EditBench | Fake | Uncertain | — | 1 | 工具状态：已测量 probe(E-9a7a3eb873)；失败 无；未调用 trufor、pim。 probe 低分支持真实拍摄，但图像风格高度非写实，与低分矛盾；无局部编辑测量，无法排除AI生成或数字绘画可能性。 |
| `genimage__Real__1309de72-d92d-4106-bce0-e833a411f3fa__q95` | GenImage | Real | Fake | — | 2 | 工具状态：已测量 probe(E-9c7154f439)、trufor(E-dfa888a0d9)；失败 无；未调用 pim。 局部编辑候选（TruFor 分数 0.703，同区可靠性 0.774）支持 Fake，整图 AI 生成概率低但不足以排除局部编辑 |
| `autosplice__47470__authentic` | AutoSplice | Real | Fake | — | 1 | 工具状态：已测量 probe(E-1f2cb92c9c)；失败 无；未调用 trufor、pim。 整图AI生成概率高（0.936），支持Fake；局部未测但不影响整体结论。 |
| `autosplice__46873__authentic` | AutoSplice | Real | Uncertain | — | 1 | 工具状态：已测量 probe(E-e20cc412e7)；失败 无；未调用 trufor、pim。 整图AI生成概率低（0.017），但局部未测，无法排除后期合成可能 |
| `autosplice__41734__edited` | AutoSplice | Fake | Real | — | 2 | 工具状态：已测量 probe(E-54cc5dfd0b)、trufor(E-c1ccc1ff06)；失败 无；未调用 pim。 整图AI生成检测分数低（0.375），局部编辑检测无强响应且无具体反证，支持真实拍摄。 |
| `columbia__canong3_kodakdcs330_sub_10__authentic` | Columbia | Real | Fake | — | 1 | 工具状态：已测量 probe(E-797b744bcc)；失败 无；未调用 trufor、pim。 整图AI生成概率0.684（高于阈值0.5），支持整体为AI生成；局部编辑未测但不影响整体结论。 |
| `columbia__canong3_nikond70_sub_21__edited` | Columbia | Fake | Uncertain | — | 3 | 工具状态：已测量 probe(E-13e18eaa70)、trufor(E-e06aee0578)、pim(E-90b092f81e)；失败 无；未调用 无。 局部工具返回高响应但无具体编辑内容，probe 支持真实拍摄，证据矛盾，无法确定。 |
| `columbia__canong3_canonxt_sub_14__edited` | Columbia | Fake | Real | — | 2 | 工具状态：已测量 probe(E-12f5a9e0d3)、trufor(E-84845714c6)；失败 无；未调用 pim。 整图AI生成概率极低（0.0001），局部编辑证据虽高分但无具体内容反证，支持真实拍摄 |
| `eb_gen_019_letter_style_painting__original` | EditBench | Fake | Uncertain | — | 1 | 工具状态：已测量 probe(E-3feaa8dd68)；失败 无；未调用 trufor、pim。 probe 判定为真实（0.3162），但图像含‘Imagen’水印及AI绘画风格，局部未测，无法排除AI生成或局部编辑可能。 |
| `eb_gen_111_sawfish__original` | EditBench | Fake | Uncertain | — | 3 | 工具状态：已测量 probe(E-af5a08c8aa)、trufor(E-1219105e5d)、pim(E-df26a138b0)；失败 无；未调用 无。 图像整体AI生成检测分数低，但局部编辑工具未发现强编辑证据，且图像内容存在不合常理的组合，证据不足支持整体Fake。 |
| `eb_gen_019_letter_style_painting__edited` | EditBench | Fake | Uncertain | — | 1 | 工具状态：已测量 probe(E-88fe67c72c)；失败 无；未调用 trufor、pim。 probe 低分支持真实，但图像风格与水印强烈暗示AI生成，且局部未测，无法排除生成可能 |
| `eb_gen_111_sawfish__edited` | EditBench | Fake | Uncertain | — | 1 | 工具状态：已测量 probe(E-b5760401d1)；失败 无；未调用 trufor、pim。 probe 判定为真实（0.112），但图像内容存在明显不合理之处（鱼与披萨盒组合、表面过度光滑、水印异常），局部编辑可能性高，但未测量局部编辑，无法确认是否为AI生成或局部篡改。 |
| `mnw__DIV2K_valid_HR__0823__q95` | MNW | Real | Uncertain | — | 1 | 工具状态：已测量 probe(E-823dc85902)；失败 无；未调用 trufor、pim。 整图AI生成证据不足（probe分数0.0022），且无局部编辑测量支持Fake，无法排除局部编辑可能 |
| `mnw__Google_Imagen4__Google_Imagen4_96c580d3ccf940189173cd828__q95` | MNW | Fake | Uncertain | — | 1 | 工具状态：已测量 probe(E-9683c15cb6)；失败 无；未调用 trufor、pim。 整图来源模型得分偏低支持真实，但图像存在AI生成视觉特征且无局部编辑证据，不足以确定整体真伪。 |
| `autosplice__53270__authentic` | AutoSplice | Real | Fake | — | 1 | 工具状态：已测量 probe(E-43e0120fe6)；失败 无；未调用 trufor、pim。 整图AI生成概率0.6313（probe）支持Fake，局部未测不影响整体结论 |
| `autosplice__50998__edited` | AutoSplice | Fake | Real | — | 2 | 工具状态：已测量 probe(E-ad28d299a2)、trufor(E-9564d3e939)；失败 无；未调用 pim。 整图AI生成概率极低（0.0106），局部异常响应无具体编辑证据支持，仍支持真实拍摄。 |
| `columbia__canong3_nikond70_sub_14__authentic` | Columbia | Real | Fake | — | 1 | 工具状态：已测量 probe(E-b68bdc74e8)；失败 无；未调用 trufor、pim。 整图AI生成概率高（probe 0.77），支持整体为AI生成；局部未测不影响整体结论。 |
| `columbia__canong3_nikond70_sub_29__authentic` | Columbia | Real | Fake | — | 1 | 工具状态：已测量 probe(E-e748619a6d)；失败 无；未调用 trufor、pim。 整图AI生成证据（probe得分0.73）支持Fake，局部未测不影响整体结论 |
| `columbia__nikond70_canonxt_sub_23__edited` | Columbia | Fake | Real | — | 2 | 工具状态：已测量 probe(E-3fbe7d2cc2)、trufor(E-ed54760c9b)；失败 无；未调用 pim。 整图AI生成概率极低（0.0465），局部编辑证据不足且无高可靠性热区，支持真实拍摄。 |
| `eb_gen_069_letter_style_outdoor__original` | EditBench | Fake | Real | — | 2 | 工具状态：已测量 probe(E-39056a92fc)、trufor(E-0c1f1f303b)；失败 无；未调用 pim。 整图来源检测分数低（0.1278），局部编辑检测分数低且无具体内容支持编辑，图像整体自然。 |
| `eb_gen_073_dog__original` | EditBench | Fake | Real | — | 2 | 工具状态：已测量 probe(E-7fe12f5937)、trufor(E-a41870981e)；失败 无；未调用 pim。 整图AI生成概率低（0.2545），局部trufor热区响应高但同区可靠性中等且原图内容无编辑痕迹，不足以支持局部编辑；整体仍支持真实拍摄。 |
| `eb_gen_069_letter_style_outdoor__edited` | EditBench | Fake | Real | — | 2 | 工具状态：已测量 probe(E-860cb3530d)、trufor(E-d361f69b61)；失败 无；未调用 pim。 整图AI生成判别分数低（0.138），局部编辑检测无强响应且水印区域可靠性低，支持真实拍摄。 |
| `eb_gen_073_dog__edited` | EditBench | Fake | Uncertain | — | 3 | 工具状态：已测量 probe(E-53c359894a)、trufor(E-1362c322d7)、pim(E-52f97ef5a2)；失败 无；未调用 无。 整图来源工具显示低AI生成概率，但局部编辑工具在足球中心区域显示高响应，且无具体反证解释该响应，无法排除局部生成或编辑。 |
| `eb_gen_051_monkey__edited` | EditBench | Fake | Uncertain | — | 1 | 工具状态：已测量 probe(E-77f32711f0)；失败 无；未调用 trufor、pim。 probe 低分支持真实倾向但图像风格明显人工化，局部未测无法排除编辑，证据不足 |

## 自主深判：总体错误与弃权

| sample | dataset | truth | verdict | local | calls | report |
|---|---|---|---|---|---|---|
| `genimage__Real__7c5a37fe-1d91-4365-afcf-40913ca44486__q95` | GenImage | Real | Uncertain | Uncertain | 3 | 工具状态：已测量 probe(E-93964da5e1)、trufor(E-e09d1de3df)、pim(E-3fc2788163)；失败 无；未调用 无。 图像整体呈现出高度艺术化和理想化的视觉效果，色彩饱和度高、边缘柔和，虽无明显压缩或传感器噪声，但与真实水母拍摄的自然细节存在差异。PROBE 工具返回的原始分数为 0.01652，位于低档，方向为 Real，显著减弱了整图 AI 生成的嫌疑，但该分数未经过本地校准，不能单独作为最终结论。TruFor 工具返回的局部篡改检测分数为 0.357315，低于其诊断阈值 0.5，未达到强局部编辑的判定标准。PIM 工具返回的异常图在区域 [108, 0, 195, 196] 显示高响应，但无可靠性数据，且该区域与原图中水母形态一致，无明显可见的编辑痕迹。因此，现有证据不足以支持或否定整体真伪或局部编辑，整体真伪和局部编辑均判断为 Uncertain，且不确定性较高。 |
| `genimage__Real__e98dcc72-e679-4a3b-a373-7ced47736201__q95` | GenImage | Real | Uncertain | Uncertain | 3 | 工具状态：已测量 probe(E-28d7cd9116)、trufor(E-c87369fadb)、pim(E-b97166161a)；失败 无；未调用 无。 PROBE 低分支持整体 Real，但视觉存在AI生成特征；局部工具返回高异常响应但无具体反证，故整体和局部均为 Uncertain。 |
| `mnw__Midjourney_v7__Midjourney_v7_15f391481c3f47c0bde5b27d6__q95` | MNW | Fake | Real | Not tampered | 3 | 工具状态：已测量 probe(E-3463447a97)、trufor(E-ac8c4ef3c2)、pim(E-5f9ff673ad)；失败 无；未调用 无。 图像整体自然，无AI生成痕迹，PROBE低分支持Real，局部无编辑迹象，结论为Real。 |
| `autosplice__73034__authentic` | AutoSplice | Real | Fake | Not tampered | 3 | 工具状态：已测量 probe(E-30d8385c6f)、trufor(E-576cef9574)、pim(E-b97166161a)；失败 无；未调用 无。 图像整体为AI生成，视觉上无局部编辑痕迹。 |
| `autosplice__42821__authentic` | AutoSplice | Real | Fake | Tampered | 3 | 工具状态：已测量 probe(E-7df1ea4785)、trufor(E-c5f310d733)、pim(E-071208c294)；失败 无；未调用 无。 图像整体自然，PROBE 分数支持 Real，但 TruFor 的局部编辑检测支持 Tampered，因此总体为 Fake。 |
| `autosplice__58891__edited` | AutoSplice | Fake | Real | Not tampered | 2 | 工具状态：已测量 probe(E-28d7cd9116)、trufor(E-b0b1ca88f2)；失败 无；未调用 pim。 图像整体自然，PROBE低值支持真实拍摄，局部TruFor高响应区域原图内容自然，无编辑痕迹，故整体判定为Real，局部为Not tampered。 |
| `autosplice__60340__edited` | AutoSplice | Fake | Uncertain | Uncertain | 3 | 工具状态：已测量 probe(E-bfec050af3)、trufor(E-ef14cc0f0c)、pim(E-863a69d2c0)；失败 无；未调用 无。 图像面部特征过于精致，可能暗示AI生成或后期处理，但PROBE分数仅提供弱支持，局部工具未提供强证据，证据不足。 |
| `columbia__nikond70_kodakdcs330_sub_01__authentic` | Columbia | Real | Uncertain | Uncertain | 3 | 工具状态：已测量 probe(E-f4f390290f)、trufor(E-69bdc0c5b2)、pim(E-ea332092d1)；失败 无；未调用 无。 图像整体自然，PROBE低分支持真实，但局部工具trufor和pim返回高响应区域，未指向具体内容编辑，且原图无明显异常，故局部为Uncertain。 |
| `columbia__canonxt_kodakdcs330_sub_05__edited` | Columbia | Fake | Real | Uncertain | 2 | 工具状态：已测量 probe(E-96fdd2c9da)、trufor(E-25eead93e2)；失败 无；未调用 pim。 图像整体为 Real，但橡皮鸭边缘存在不自然裁剪痕迹，提示可能存在局部编辑，但 TruFor 的高响应区域与橡皮鸭边缘无直接关联，且没有具体同区反证，因此局部编辑状态为 Uncertain。 |
| `eb_gen_083_wombat__original` | EditBench | Fake | Real | Not tampered | 3 | 工具状态：已测量 probe(E-46b27da87b)、trufor(E-6d2e1bfbb7)、pim(E-f505e612ae)；失败 无；未调用 无。 图像整体为绘画风格，无AI生成伪影，PROBE低分支持真实；局部编辑检测工具trufor和pim均未发现强局部响应或可解释结构，图像主体无编辑痕迹，水印为非内容结构，故未发现局部编辑。 |
| `genimage__Real__494976e3-50bb-4869-8dc7-929a680e5a0d__q95` | GenImage | Real | Uncertain | Not tampered | 2 | 工具状态：已测量 probe(E-b57ba84970)、trufor(E-1cc6ef73ea)；失败 无；未调用 pim。 图像整体真伪评估为 Uncertain，因 PROBE 显示低 AI 生成嫌疑，但未测量局部编辑，且 trufor 的局部候选响应可靠性低，不足以支持局部 Tampered。 |
| `autosplice__46937__authentic` | AutoSplice | Real | Fake | Not tampered | 3 | 工具状态：已测量 probe(E-f2abcbf639)、trufor(E-7b362413ff)、pim(E-b97166161a)；失败 无；未调用 无。 图像整体为 AI 生成，PROBE 工具高分支持，局部编辑状态未测，结论为 Fake。 |
| `autosplice__41759__authentic` | AutoSplice | Real | Uncertain | Uncertain | 3 | 工具状态：已测量 probe(E-4bcaf25774)、trufor(E-9f452813ef)、pim(E-56e4fcbd8a)；失败 无；未调用 无。 图像整体视觉自然，PROBE 工具返回低分，减弱 AI 生成嫌疑，但未排除局部编辑，且未调用局部工具，故结论为 Uncertain。 |
| `columbia__canong3_kodakdcs330_sub_12__authentic` | Columbia | Real | Fake | Not tampered | 3 | 工具状态：已测量 probe(E-835d0ec027)、trufor(E-8d671f2bd5)、pim(E-a05687036a)；失败 无；未调用 无。 图像整体为均匀浅灰绿色背景，左侧有垂直阴影带，视觉上简洁。PROBE 工具返回的原始分数为 0.6538，落在 [0.6, 0.8) 区间，该区间增强整图 AI 生成嫌疑，足以支持整体 Fake 的结论。trufor 返回的局部编辑分数为 0.0804，远低于其诊断阈值（0.5），且其异常图中高响应区域（c1）位于图像中心偏右，与原图内容无明显对应，可靠性仅为 0.151，因此无法支持局部 Tampered。pim 返回的异常热图在多个区域（c3、c4、c5）有响应，但其平均响应值均低于 0.5，且无可靠性数据，因此无法支持局部 Tampered。由于 PROBE 的高置信度 AI 生成嫌疑已足够支持整体 Fake，且局部工具返回的证据均不支持局部 Tampered，因此整体结论为 Fake，局部为 Not tampered。 |
| `eb_gen_104_llama__original` | EditBench | Fake | Real | Not tampered | 3 | 工具状态：已测量 probe(E-91da05d9cf)、trufor(E-e62155a5ef)、pim(E-6f2e311d7a)；失败 无；未调用 无。 图像整体视觉自然，无明显AI生成痕迹，局部编辑检测分数低，未发现局部篡改。 |
| `eb_gen_017_letter_style_painting__original` | EditBench | Fake | Uncertain | Uncertain | 3 | 工具状态：已测量 probe(E-418cb9777b)、trufor(E-440a462a23)、pim(E-55ecbe9b70)；失败 无；未调用 无。 图像整体AI生成嫌疑被减弱，但局部编辑情况未确认，因此整体真伪尚不明确。 |
| `eb_gen_099_monkey__original` | EditBench | Fake | Real | Uncertain | 3 | 工具状态：已测量 probe(E-9cc828850f)、trufor(E-789478d9c0)、pim(E-93f1a9496a)；失败 无；未调用 无。 图像整体为真实绘制，无明显 AI 生成特征，但局部水印的存在和未测量的局部工具使局部编辑状态不确定。 |
| `eb_gen_048_cat__edited` | EditBench | Fake | Real | Uncertain | 3 | 工具状态：已测量 probe(E-e1ba62ef01)、trufor(E-88d83ee76d)、pim(E-a662c6798e)；失败 无；未调用 无。 图像整体自然，PROBE 低分支持真实拍摄，无局部编辑证据，故整体为 Real。 |
| `eb_gen_104_llama__edited` | EditBench | Fake | Uncertain | — | 3 | 工具状态：已测量 probe(E-3305c11c21)、trufor(E-e000f44af4)、pim(E-402bddb8d4)；失败 无；未调用 无。 取证后仍未形成可判定方向，按疑罪从无输出 Uncertain。 |
| `eb_gen_099_monkey__edited` | EditBench | Fake | Real | Not tampered | 3 | 工具状态：已测量 probe(E-9a7a3eb873)、trufor(E-5b553c6661)、pim(E-92f713fe24)；失败 无；未调用 无。 图像为卡通风格，笔触感明显，无明显AI生成特征，PROBE分数低支持Real，局部编辑未被证实，因此局部为Not tampered。 |
| `mnw__DIV2K_valid_HR__0845__q95` | MNW | Real | Uncertain | Uncertain | 3 | 工具状态：已测量 probe(E-443ab9198d)、trufor(E-33ce3d87eb)、pim(E-b97166161a)；失败 无；未调用 无。 图像整体呈现高度对称、几何结构规整、缺乏自然环境细节，但 PROBE 工具返回的原始分数为 0.001789（位于最低档 [0.0, 0.2)，方向为 Real），表明其整体特征更符合真实拍摄的自然图像，而非AI生成。然而，由于尚未调用任何局部编辑检测工具（trufor 或 pim），无法判断是否存在局部内容修改。因此，虽然整图真伪倾向 Real，但因缺乏局部编辑证据，整体结论为 Uncertain。 |
| `autosplice__47470__authentic` | AutoSplice | Real | Fake | Uncertain | 3 | 工具状态：已测量 probe(E-1f2cb92c9c)、trufor(E-311106bbd1)、pim(E-ee85a90bc2)；失败 无；未调用 无。 图像整体自然，但PROBE检测显示高AI生成嫌疑，支持整体Fake；局部未测，故局部状态为Uncertain。 |
| `autosplice__41734__edited` | AutoSplice | Fake | Real | Not tampered | 2 | 工具状态：已测量 probe(E-54cc5dfd0b)、trufor(E-c1ccc1ff06)；失败 无；未调用 pim。 图像为真实拍摄，无局部编辑，整体自然，PROBE低分支持真实，trufor局部证据支持未编辑。 |
| `columbia__canong3_kodakdcs330_sub_10__authentic` | Columbia | Real | Fake | Not tampered | 2 | 工具状态：已测量 probe(E-797b744bcc)、trufor(E-71df6e8aa5)；失败 无；未调用 pim。 图像整体呈现AI生成嫌疑，PROBE分数0.6840支持Fake，局部编辑检测分数0.0695支持Not tampered，两者不矛盾。 |
| `columbia__canong3_nikond70_sub_21__edited` | Columbia | Fake | Real | Uncertain | 3 | 工具状态：已测量 probe(E-13e18eaa70)、trufor(E-e06aee0578)、pim(E-90b092f81e)；失败 无；未调用 无。 图像整体为真实拍摄，PROBE 支持 Real；TruFor 和 PIM 局部高分响应覆盖背景和边缘，未指向具体内容，局部判断为 Uncertain。 |
| `columbia__nikond70_canonxt_sub_07__edited` | Columbia | Fake | Real | Not tampered | 2 | 工具状态：已测量 probe(E-b9d7990554)、trufor(E-c74fd226b4)；失败 无；未调用 pim。 图像整体自然，无局部编辑迹象，PROBE 工具低档分数支持 Real 判定。 |
| `eb_gen_057_ostrich__original` | EditBench | Fake | Real | Not tampered | 3 | 工具状态：已测量 probe(E-7cf5fd6be9)、trufor(E-174fe2fb9c)、pim(E-5cecfa3111)；失败 无；未调用 无。 图像整体真实，无局部编辑迹象，PROBE分数弱支持AI生成但不足以推翻真实判断。 |
| `eb_gen_111_sawfish__original` | EditBench | Fake | Uncertain | Not tampered | 3 | 工具状态：已测量 probe(E-af5a08c8aa)、trufor(E-1219105e5d)、pim(E-df26a138b0)；失败 无；未调用 无。 图像前景生物形态异常、与披萨摆放关系不自然，右下角水印疑似AI生成标识，视觉上存在局部编辑嫌疑，但PROBE工具返回低分（0.234132，[0.2,0.4)档，方向Real），减弱整图AI生成嫌疑，未支持整体Fake。trufor工具返回局部篡改分数0.387222（低于阈值0.5），其主要候选c2（[45,716,62,750]）对应图像右下角“Parti ImagenSR”水印，该水印为可见非内容结构，其高响应可被解释为水印本身，而非局部编辑。pim工具返回候选c4（[914,867,985,989]），该区域同样为水印的一部分，其高响应（mean_response=0.907）也可被解释为水印本身，而非局部编辑。因此，局部编辑可能性低，局部标签应为Not tampered。但PROBE低分不支持整体Fake，而图像中存在多个可疑区域，局部编辑可能性高，但未测量，因此无法确定。 |
| `eb_gen_019_letter_style_painting__edited` | EditBench | Fake | Uncertain | Uncertain | 3 | 工具状态：已测量 probe(E-88fe67c72c)、trufor(E-ece38f0120)、pim(E-2c9f225544)；失败 无；未调用 无。 图像风格具AI生成特征，但PROBE分数未达支持AI生成阈值，局部编辑证据不足，故结论为Uncertain。 |
| `eb_gen_057_ostrich__edited` | EditBench | Fake | Uncertain | Uncertain | 2 | 工具状态：已测量 probe(E-550f3d773a)、trufor(E-1ae2607070)；失败 无；未调用 pim。 图像整体呈现为真实拍摄的壁画场景，PROBE 低分（0.1910）大幅减弱 AI 生成嫌疑，但未提供局部编辑证据，无法确认壁画是否为后期添加或替换。局部编辑未测量，因此无法判断是否为 Tampered。 |
| `eb_gen_111_sawfish__edited` | EditBench | Fake | Uncertain | Not tampered | 3 | 工具状态：已测量 probe(E-b5760401d1)、trufor(E-7d80406eb5)、pim(E-1c114f3970)；失败 无；未调用 无。 图像整体呈现AI生成倾向，但PROBE低档分数（0.112）仅减弱AI生成嫌疑，未提供足够证据支持整体Fake。图像中鱼体异常金属光泽、水印与背景文字的合成痕迹，可能指向局部编辑，但局部工具检测到的高响应区域为清晰水印，无具体内容变化支持局部编辑。因此，当前证据不足以支持整体Fake或Real，结论为Uncertain。 |
| `genimage__Real__1aba29a7-9bbc-487c-b23e-51d19a7f21e9__q95` | GenImage | Real | Uncertain | Uncertain | 3 | 工具状态：已测量 probe(E-20f0d514a6)、trufor(E-bcd78c958f)、pim(E-b97166161a)；失败 无；未调用 无。 图像整体自然，PROBE 低分减弱 AI 生成嫌疑，但未测量局部编辑，故整体结论为 Uncertain。 |
| `mnw__Google_Imagen4__Google_Imagen4_96c580d3ccf940189173cd828__q95` | MNW | Fake | Uncertain | Uncertain | 3 | 工具状态：已测量 probe(E-9683c15cb6)、trufor(E-9389ed04cb)、pim(E-aa3427242a)；失败 无；未调用 无。 图像整体风格高度统一，PROBE 的原始分数为 0.472，落在中间区间，仅提供较弱的‘Real’方向信号，不足以支持‘Fake’或‘Real’。trufor 的局部异常分数为 0.12894，低于其诊断阈值，不足以支持局部编辑。pim 返回的高响应区域 c4（bbox [516, 166, 965, 481]）在原图中对应人物的上半身和背景区域，但该区域的异常响应未被 trufor 的高可靠性响应支持，且 pim 无可靠性图，无法判断其可靠性。因此，现有证据不足以支持局部编辑，但也不能排除局部编辑的可能性。整体真伪为‘Uncertain’，局部编辑为‘Uncertain’。 |
| `autosplice__53270__authentic` | AutoSplice | Real | Fake | Not tampered | 3 | 工具状态：已测量 probe(E-43e0120fe6)、trufor(E-c3c70951d9)、pim(E-b97166161a)；失败 无；未调用 无。 图像整体由AI生成，PROBE工具返回的原始分数0.6313落在[0.6,0.8)区间，该区间增强整图AI生成嫌疑，足以支持整体Fake结论。图像无局部可疑区域，无需调用局部工具进行补充测量。 |
| `autosplice__70144__authentic` | AutoSplice | Real | Uncertain | Not tampered | 3 | 工具状态：已测量 probe(E-87a1a61eb6)、trufor(E-7cf896cc72)、pim(E-6c900f979f)；失败 无；未调用 无。 图像整体自然，PROBE低分支持真实，局部工具检测到高响应但原图内容可解释，故局部为Not tampered，整体为Uncertain。 |
| `autosplice__50998__edited` | AutoSplice | Fake | Real | Not tampered | 2 | 工具状态：已测量 probe(E-ad28d299a2)、trufor(E-9564d3e939)；失败 无；未调用 pim。 图像为真实拍摄，无局部编辑痕迹，PROBE 分数支持真实，整体结论为 Real。 |
| `autosplice__51191__edited` | AutoSplice | Fake | Real | Not tampered | 2 | 工具状态：已测量 probe(E-1d460cedc9)、trufor(E-ddf07494fa)；失败 无；未调用 pim。 图像为自然摄影，无AI生成或局部编辑痕迹，判定为真实。 |
| `columbia__canong3_nikond70_sub_14__authentic` | Columbia | Real | Fake | Uncertain | 2 | 工具状态：已测量 probe(E-b68bdc74e8)、trufor(E-ac617ab72e)；失败 无；未调用 pim。 图像整体呈现AI生成特征，PROBE检测分数0.773254位于[0.6,0.8)高分段，显著增强整图AI生成嫌疑，可支持整体Fake结论。trufor返回局部篡改检测分数0.127072（低于其诊断阈值0.5），无强局部响应，不构成局部编辑证据。原图中无明显局部编辑迹象，且trufor的高响应区域（c1: [720, 0, 794, 316]）可靠性仅为0.283，属于低可靠性区域，可能由画框边缘反光或图像压缩导致，无具体内容变化。因此，局部编辑判断为Uncertain，无需调用pim进行补充测量。 |
| `columbia__canong3_nikond70_sub_29__authentic` | Columbia | Real | Fake | Not tampered | 3 | 工具状态：已测量 probe(E-e748619a6d)、trufor(E-1e15a6ddb2)、pim(E-b97166161a)；失败 无；未调用 无。 图像整体为均匀灰蓝色渐变背景，无局部内容，无法判断局部编辑。PROBE 分数 0.7306 支持整体为 Fake。 |
| `eb_gen_069_letter_style_outdoor__original` | EditBench | Fake | Real | Not tampered | 3 | 工具状态：已测量 probe(E-39056a92fc)、trufor(E-0c1f1f303b)、pim(E-1c804606c4)；失败 无；未调用 无。 图像整体倾向真实拍摄，且无局部篡改证据。 |
| `eb_gen_051_monkey__original` | EditBench | Fake | Uncertain | Uncertain | 3 | 工具状态：已测量 probe(E-f34c3e2d47)、trufor(E-3ef36cf6da)、pim(E-e762cd0758)；失败 无；未调用 无。 图像呈现手绘风格，无明显AI生成特征，PROBE分数弱倾向AI生成，局部编辑未测量，结论为Uncertain。 |
| `eb_gen_069_letter_style_outdoor__edited` | EditBench | Fake | Real | Not tampered | 3 | 工具状态：已测量 probe(E-860cb3530d)、trufor(E-d361f69b61)、pim(E-556cfe934b)；失败 无；未调用 无。 图像整体为真实拍摄，无局部编辑迹象，PROBE工具低分支持整图为Real。 |
| `eb_gen_073_dog__edited` | EditBench | Fake | Real | Not tampered | 2 | 工具状态：已测量 probe(E-53c359894a)、trufor(E-1362c322d7)；失败 无；未调用 pim。 PROBE低分支持Real，TruFor局部检测候选区无编辑证据，整体结论为Real。 |
| `eb_gen_051_monkey__edited` | EditBench | Fake | Real | Not tampered | 3 | 工具状态：已测量 probe(E-77f32711f0)、trufor(E-2b2ddff7fb)、pim(E-b97bd0fe59)；失败 无；未调用 无。 图像为人工创作的几何卡通插画，无AI生成特征，无局部编辑痕迹，整体判定为真实。 |

## 固定三专家深判：总体错误与弃权

| sample | dataset | truth | verdict | local | calls | report |
|---|---|---|---|---|---|---|
| `genimage__Real__301c7f29-5c5a-47d4-9cb1-8edb4f70f44d__q95` | GenImage | Real | Fake | Tampered | 3 | 工具状态：已测量 probe(E-6227a22f05)、trufor(E-c14365d03f)、pim(E-5e10d55ae5)；失败 无；未调用 无。 图像整体为 Real，但局部存在编辑痕迹，判定为 Fake。 |
| `mnw__Midjourney_v7__Midjourney_v7_15f391481c3f47c0bde5b27d6__q95` | MNW | Fake | Real | Not tampered | 3 | 工具状态：已测量 probe(E-3463447a97)、trufor(E-ac8c4ef3c2)、pim(E-5f9ff673ad)；失败 无；未调用 无。 整图真实，无局部篡改。 |
| `autosplice__73034__authentic` | AutoSplice | Real | Fake | Tampered | 3 | 工具状态：已测量 probe(E-30d8385c6f)、trufor(E-576cef9574)、pim(E-b97166161a)；失败 无；未调用 无。 PROBE's high score supports overall Fake; TruFor and PIM's local evidence supports local Tampered in region [294, 371, 584, 594]. |
| `autosplice__42821__authentic` | AutoSplice | Real | Fake | Tampered | 3 | 工具状态：已测量 probe(E-7df1ea4785)、trufor(E-c5f310d733)、pim(E-071208c294)；失败 无；未调用 无。 图像整体为 Real，但局部存在编辑嫌疑，主要集中在图像底部区域。 |
| `eb_gen_083_wombat__original` | EditBench | Fake | Real | Not tampered | 3 | 工具状态：已测量 probe(E-46b27da87b)、trufor(E-6d2e1bfbb7)、pim(E-f505e612ae)；失败 无；未调用 无。 图像为一幅风格统一的绘画，专家证据支持其真实性。 |
| `mnw__DIV2K_valid_HR__0802__q95` | MNW | Real | Fake | Tampered | 3 | 工具状态：已测量 probe(E-1fb838e896)、trufor(E-4153414308)、pim(E-55ecbe9b70)；失败 无；未调用 无。 图像整体由AI生成嫌疑低，但局部存在编辑痕迹，证据指向[541,546,890,847]区域，整体判定为伪造。 |
| `autosplice__46937__authentic` | AutoSplice | Real | Fake | Uncertain | 3 | 工具状态：已测量 probe(E-f2abcbf639)、trufor(E-7b362413ff)、pim(E-b97166161a)；失败 无；未调用 无。 整图 AI 生成嫌疑高，局部无足够证据支持编辑。 |
| `columbia__canong3_kodakdcs330_sub_12__authentic` | Columbia | Real | Fake | Uncertain | 3 | 工具状态：已测量 probe(E-835d0ec027)、trufor(E-8d671f2bd5)、pim(E-a05687036a)；失败 无；未调用 无。 整图 AI 生成嫌疑显著，局部无足够证据支持编辑。 |
| `eb_gen_104_llama__original` | EditBench | Fake | Real | Not tampered | 3 | 工具状态：已测量 probe(E-91da05d9cf)、trufor(E-e62155a5ef)、pim(E-6f2e311d7a)；失败 无；未调用 无。 PROBE 0.4030（弱 Real）与 TRUFor 0.1990（无强局部响应）共同支持 Real，但证据弱，局部工具可靠性低。 |
| `eb_gen_017_letter_style_painting__original` | EditBench | Fake | Real | Not tampered | 3 | 工具状态：已测量 probe(E-418cb9777b)、trufor(E-440a462a23)、pim(E-55ecbe9b70)；失败 无；未调用 无。 整图真伪判定为 Real，局部无篡改。 |
| `eb_gen_099_monkey__original` | EditBench | Fake | Real | Not tampered | 3 | 工具状态：已测量 probe(E-9cc828850f)、trufor(E-789478d9c0)、pim(E-93f1a9496a)；失败 无；未调用 无。 PROBE strongly supports Real; local tools show no strong evidence for tampering. |
| `eb_gen_048_cat__edited` | EditBench | Fake | Real | Not tampered | 3 | 工具状态：已测量 probe(E-e1ba62ef01)、trufor(E-88d83ee76d)、pim(E-a662c6798e)；失败 无；未调用 无。 The image is Real, with no evidence of local tampering. The whole-image PROBE score is low, weakening AI-generation suspicion, and the local TruFor score is below threshold, indicating no strong local response. The PIM anomaly map shows a high-response region, but it does not correspond to any specific content anomaly. The original image shows no visible signs of local tampering. |
| `eb_gen_099_monkey__edited` | EditBench | Fake | Real | Not tampered | 3 | 工具状态：已测量 probe(E-9a7a3eb873)、trufor(E-5b553c6661)、pim(E-92f713fe24)；失败 无；未调用 无。 PROBE strongly supports Real; local tools do not support local Tampered. |
| `genimage__Real__1309de72-d92d-4106-bce0-e833a411f3fa__q95` | GenImage | Real | Fake | Tampered | 3 | 工具状态：已测量 probe(E-9c7154f439)、trufor(E-dfa888a0d9)、pim(E-b97166161a)；失败 无；未调用 无。 图像整体为 Real，但局部存在篡改，主要嫌疑区域为 [177, 366, 1000, 894]，由 TruFor 异常响应与高可靠性支持。 |
| `autosplice__47470__authentic` | AutoSplice | Real | Fake | Uncertain | 3 | 工具状态：已测量 probe(E-1f2cb92c9c)、trufor(E-311106bbd1)、pim(E-ee85a90bc2)；失败 无；未调用 无。 整图由 AI 生成嫌疑高，局部无篡改证据。 |
| `autosplice__41734__edited` | AutoSplice | Fake | Real | Not tampered | 3 | 工具状态：已测量 probe(E-54cc5dfd0b)、trufor(E-c1ccc1ff06)、pim(E-92f713fe24)；失败 无；未调用 无。 PROBE低档支持Real，TRUFor和PIM无强局部篡改证据，故整体为Real，局部未篡改。 |
| `columbia__canong3_kodakdcs330_sub_10__authentic` | Columbia | Real | Fake | Tampered | 3 | 工具状态：已测量 probe(E-797b744bcc)、trufor(E-71df6e8aa5)、pim(E-66525a342a)；失败 无；未调用 无。 PROBE's score of 0.684 supports AI-generation; PIM's high-response region [47, 0, 923, 102] supports local manipulation; the original content's frame-like structure supports the local suspicion. Overall verdict: Fake. |
| `columbia__canong3_nikond70_sub_07__authentic` | Columbia | Real | Fake | Tampered | 3 | 工具状态：已测量 probe(E-f658852d32)、trufor(E-df7d048eb1)、pim(E-5526e57508)；失败 无；未调用 无。 The image is judged Fake due to strong local manipulation evidence (TruFor score 0.868, PIM support) in the region [0,0,1000,402], despite a low whole-image AI-generation suspicion (PROBE 0.107). |
| `eb_gen_019_letter_style_painting__original` | EditBench | Fake | Real | Not tampered | 3 | 工具状态：已测量 probe(E-3feaa8dd68)、trufor(E-8108941713)、pim(E-e50781a6b8)；失败 无；未调用 无。 The image is a painting with a 'KEEP OUT' sign, and the PROBE score of 0.3162 (lower band) weakens AI-generation suspicion. TruFor and PIM both show a high-response region around the sign, but with low reliability (TruFor reliability 0.563, PIM no reliability), which does not support local Tampered. The original content is consistent with the artistic style and does not show clear signs of editing. The overall verdict is Real, local_manipulation is Not tampered, and no suspicious regions are established. |
| `eb_gen_057_ostrich__original` | EditBench | Fake | Real | Not tampered | 3 | 工具状态：已测量 probe(E-7cf5fd6be9)、trufor(E-174fe2fb9c)、pim(E-5cecfa3111)；失败 无；未调用 无。 The whole-image origin tool returned a middle-band score, and the local tools returned no strong evidence for local tampering, with the only hotspot being explainable as a watermark. |
| `eb_gen_057_ostrich__edited` | EditBench | Fake | Real | Not tampered | 3 | 工具状态：已测量 probe(E-550f3d773a)、trufor(E-1ae2607070)、pim(E-440aa00ebd)；失败 无；未调用 无。 整图真伪判定为 Real，局部未发现篡改痕迹。 |
| `eb_gen_111_sawfish__edited` | EditBench | Fake | Real | Not tampered | 3 | 工具状态：已测量 probe(E-b5760401d1)、trufor(E-7d80406eb5)、pim(E-1c114f3970)；失败 无；未调用 无。 整图真伪判定为 Real，局部无篡改证据。 |
| `genimage__Real__86f94718-3e9c-43d9-81f0-4f62cd605085__q95` | GenImage | Real | Fake | Tampered | 3 | 工具状态：已测量 probe(E-823dc85902)、trufor(E-df198ebea9)、pim(E-f4fb275e20)；失败 无；未调用 无。 图像整体为 Real，但局部存在编辑嫌疑，主要集中在人群后方背景区域。 |
| `genimage__Real__da485c28-1ae9-4451-8e82-1ff09600cc5e__q95` | GenImage | Real | Fake | Tampered | 3 | 工具状态：已测量 probe(E-5c1ea58d33)、trufor(E-43f192b755)、pim(E-ddeeda3651)；失败 无；未调用 无。 整图真伪由 PROBE 判定为 Real，但局部编辑由 TruFor 和 PIM 各自独立支持，故整体结论为 Fake。整图来源能力（probe）与局部能力（trufor/pim）测量不同问题，前者支持整图真实，后者支持局部编辑，两者不能合并成相互验证。 |
| `mnw__ByteDance_Seedream_v4__ByteDance_Seedream_v4_1f7c1fdf6f1e4471b921ea5f0__q95` | MNW | Fake | Uncertain | — | 3 | 工具状态：已测量 probe(E-b996380041)、trufor(E-cd39f8d2ff)、pim(E-04cd6cab63)；失败 无；未调用 无。 取证后仍未形成可判定方向，按疑罪从无输出 Uncertain。 |
| `mnw__Google_Imagen4__Google_Imagen4_96c580d3ccf940189173cd828__q95` | MNW | Fake | Real | Not tampered | 3 | 工具状态：已测量 probe(E-9683c15cb6)、trufor(E-9389ed04cb)、pim(E-aa3427242a)；失败 无；未调用 无。 整图真伪为 Real，无局部篡改证据。 |
| `autosplice__53270__authentic` | AutoSplice | Real | Fake | Uncertain | 3 | 工具状态：已测量 probe(E-43e0120fe6)、trufor(E-c3c70951d9)、pim(E-b97166161a)；失败 无；未调用 无。 整图 AI 生成嫌疑强（PROBE 0.6313），局部无足够证据支持编辑（TruFor 0.1525，PIM 无图像级分数），整体判定为 Fake。 |
| `columbia__canong3_nikond70_sub_14__authentic` | Columbia | Real | Fake | Uncertain | 3 | 工具状态：已测量 probe(E-b68bdc74e8)、trufor(E-ac617ab72e)、pim(E-550dde2348)；失败 无；未调用 无。 整图 AI 生成嫌疑高，局部无确凿篡改证据。 |
| `columbia__canong3_nikond70_sub_29__authentic` | Columbia | Real | Fake | Tampered | 3 | 工具状态：已测量 probe(E-e748619a6d)、trufor(E-1e15a6ddb2)、pim(E-b97166161a)；失败 无；未调用 无。 The image is Fake, supported by a strong whole-image AI-generation suspicion (PROBE score 0.7306) and localized manipulation evidence (TruFor and PIM both indicate a suspicious region at [499,653,525,676]). |
| `eb_gen_069_letter_style_outdoor__original` | EditBench | Fake | Real | Not tampered | 3 | 工具状态：已测量 probe(E-39056a92fc)、trufor(E-0c1f1f303b)、pim(E-1c804606c4)；失败 无；未调用 无。 PROBE supports Real; TRUFor and PIM show no strong local tampering; the image is Real with no local edits. |
| `eb_gen_069_letter_style_outdoor__edited` | EditBench | Fake | Real | Not tampered | 3 | 工具状态：已测量 probe(E-860cb3530d)、trufor(E-d361f69b61)、pim(E-556cfe934b)；失败 无；未调用 无。 图像整体真实，局部未发现足够证据支持编辑。 |
| `eb_gen_073_dog__edited` | EditBench | Fake | Real | Not tampered | 3 | 工具状态：已测量 probe(E-53c359894a)、trufor(E-1362c322d7)、pim(E-52f97ef5a2)；失败 无；未调用 无。 PROBE supports Real; TRUFor and PIM show high responses in the same region which is explained by the watermark, not local tampering. Therefore, local_manipulation is Not tampered. The overall verdict is Real. |
| `eb_gen_051_monkey__edited` | EditBench | Fake | Real | Not tampered | 3 | 工具状态：已测量 probe(E-77f32711f0)、trufor(E-2b2ddff7fb)、pim(E-b97bd0fe59)；失败 无；未调用 无。 图像整体为 Real，无局部编辑证据。 |
| `eb_gen_117_letter_style_outdoor__edited` | EditBench | Fake | Uncertain | — | 3 | 工具状态：已测量 probe(E-429dcb691e)、trufor(E-b1118ac3d5)、pim(E-f7c2fbaec1)；失败 无；未调用 无。 取证后仍未形成可判定方向，按疑罪从无输出 Uncertain。 |

## 真图误报（三组）

| sample | 快判 | 自主深判 | 固定深判 |
|---|---|---|---|
| `genimage__Real__301c7f29-5c5a-47d4-9cb1-8edb4f70f44d__q95` | Real | Real | Fake |
| `autosplice__73034__authentic` | Fake | Fake | Fake |
| `autosplice__42821__authentic` | Real | Fake | Fake |
| `mnw__DIV2K_valid_HR__0802__q95` | Real | Real | Fake |
| `autosplice__46937__authentic` | Fake | Fake | Fake |
| `autosplice__64375__authentic` | Fake | Real | Real |
| `columbia__canong3_kodakdcs330_sub_12__authentic` | Fake | Fake | Fake |
| `genimage__Real__1309de72-d92d-4106-bce0-e833a411f3fa__q95` | Fake | Real | Fake |
| `autosplice__47470__authentic` | Fake | Fake | Fake |
| `columbia__canong3_kodakdcs330_sub_10__authentic` | Fake | Fake | Fake |
| `columbia__canong3_nikond70_sub_07__authentic` | Real | Real | Fake |
| `genimage__Real__86f94718-3e9c-43d9-81f0-4f62cd605085__q95` | Real | Real | Fake |
| `genimage__Real__da485c28-1ae9-4451-8e82-1ff09600cc5e__q95` | Real | Real | Fake |
| `autosplice__53270__authentic` | Fake | Fake | Fake |
| `columbia__canong3_nikond70_sub_14__authentic` | Fake | Fake | Fake |
| `columbia__canong3_nikond70_sub_29__authentic` | Fake | Fake | Fake |

## 编辑图局部漏检（深判）

| sample | dataset | 自主深判 | 固定深判 |
|---|---|---|---|
| `autosplice__58891__edited` | AutoSplice | Not tampered | Tampered |
| `autosplice__73034__edited` | AutoSplice | Uncertain | Tampered |
| `autosplice__42821__edited` | AutoSplice | Uncertain | Tampered |
| `autosplice__60340__edited` | AutoSplice | Uncertain | Tampered |
| `columbia__canonxt_kodakdcs330_sub_05__edited` | Columbia | Uncertain | Tampered |
| `eb_gen_044_letter_style_indoor__edited` | EditBench | Uncertain | Tampered |
| `eb_gen_095_letter_style_outdoor__edited` | EditBench | Tampered | Not tampered |
| `eb_gen_098_bird__edited` | EditBench | Uncertain | Tampered |
| `autosplice__60137__edited` | AutoSplice | Uncertain | Tampered |
| `autosplice__46937__edited` | AutoSplice | Uncertain | Tampered |
| `autosplice__41759__edited` | AutoSplice | Uncertain | Tampered |
| `autosplice__64375__edited` | AutoSplice | Not tampered | Tampered |
| `eb_gen_048_cat__edited` | EditBench | Uncertain | Not tampered |
| `eb_gen_104_llama__edited` | EditBench | None | Tampered |
| `eb_gen_017_letter_style_painting__edited` | EditBench | Not tampered | Tampered |
| `eb_gen_099_monkey__edited` | EditBench | Not tampered | Not tampered |
| `autosplice__41734__edited` | AutoSplice | Not tampered | Not tampered |
| `autosplice__46873__edited` | AutoSplice | Not tampered | Tampered |
| `columbia__canong3_nikond70_sub_21__edited` | Columbia | Uncertain | Tampered |
| `columbia__nikond70_canonxt_sub_07__edited` | Columbia | Not tampered | Tampered |
| `eb_gen_019_letter_style_painting__edited` | EditBench | Uncertain | Tampered |
| `eb_gen_068_letter_style_indoor__edited` | EditBench | Uncertain | Tampered |
| `eb_gen_057_ostrich__edited` | EditBench | Uncertain | Not tampered |
| `eb_gen_018_letter_style_real__edited` | EditBench | Not tampered | Tampered |
| `eb_gen_111_sawfish__edited` | EditBench | Not tampered | Not tampered |
| `autosplice__50998__edited` | AutoSplice | Not tampered | Tampered |
| `autosplice__51191__edited` | AutoSplice | Not tampered | Tampered |
| `autosplice__70144__edited` | AutoSplice | Uncertain | Tampered |
| `eb_gen_043_letter_style_painting__edited` | EditBench | Not tampered | Tampered |
| `eb_gen_069_letter_style_outdoor__edited` | EditBench | Not tampered | Not tampered |
| `eb_gen_073_dog__edited` | EditBench | Not tampered | Not tampered |
| `eb_gen_051_monkey__edited` | EditBench | Not tampered | Not tampered |
| `eb_gen_117_letter_style_outdoor__edited` | EditBench | Not tampered | None |
