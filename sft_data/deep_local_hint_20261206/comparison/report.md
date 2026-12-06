# §14.80 深判局部证据提示 A/B（10 对 AutoSplice）

## 配置

- A：main `de87114` 深判流程；B：`exp/deep-local-hint`，只在深判局部证据返回后加入候选提示。
- 10 对 AutoSplice（5 明显 + 5 隐蔽），同源 authentic 对照，20 张JPEG-q95；Base Qwen non-thinking、三专家、同 cache；FIRST LOOK=false，LAST CHECK=true，candidate_exclusion=on。
- 配对、组别和掩码只用于离线评分；模型每次只看到一张图。

## 总览

| 指标 | A | B |
|---|---:|---:|
| 整图判对 | 13/20 | 13/20 |
| 编辑局部 Tampered | 7/10 | 9/10 |
| 总体判对 | 17/20 | 17/20 |
| 未编辑局部 Tampered 误报 | 0/10 | 0/10 |
| 弃权 | 1/20 | 1/20 |
| 定位 IoU（全部/已定位） | 0.487/0.487 | 0.689/0.689 |
| 调用总数/平均 | 45/2.25 | 46/2.3 |
| 平均耗时 | 74.1 s | 83.13 s |
| 明显 整图判对 | 6/10 | 6/10 |
| 明显 编辑局部 Tampered | 4/5 | 5/5 |
| 明显 总体判对 | 9/10 | 9/10 |
| 明显 真图局部误报 | 0/5 | 0/5 |
| 明显 弃权 | 0/10 | 0/10 |
| 明显 定位 IoU（全部/已定位） | 0.528/0.528 | 0.761/0.761 |
| 明显 调用/平均 | 23/2.3 | 26/2.6 |
| 明显 平均耗时 | 69.37 s | 90.93 s |
| 隐蔽 整图判对 | 7/10 | 7/10 |
| 隐蔽 编辑局部 Tampered | 3/5 | 4/5 |
| 隐蔽 总体判对 | 8/10 | 8/10 |
| 隐蔽 真图局部误报 | 0/5 | 0/5 |
| 隐蔽 弃权 | 1/10 | 1/10 |
| 隐蔽 定位 IoU（全部/已定位） | 0.446/0.446 | 0.616/0.616 |
| 隐蔽 调用/平均 | 22/2.2 | 20/2.0 |
| 隐蔽 平均耗时 | 78.83 s | 75.33 s |

## 逐图

| 样本 | 组 | 真值 | A 整图/局部/总体 | B 整图/局部/总体 | A 调用 | B 调用 | A IoU | B IoU |
|---|---|---|---|---|---|---|---|---|
| P01__41242__edited | obvious | Fake | Real/Tampered/Fake | Real/Tampered/Fake | probe→trufor→pim | probe→trufor→pim | 0.735294 | 0.735294 |
| P01__41242__authentic | obvious | Real | Real/Not tampered/Real | Real/Not tampered/Real | probe→trufor→pim | probe→trufor→pim | — | — |
| P02__42911__edited | obvious | Fake | AI-generated/Tampered/Fake | AI-generated/Tampered/Fake | probe→trufor→pim | probe→trufor→pim | 0.522972 | 0.522972 |
| P02__42911__authentic | obvious | Real | AI-generated/Not tampered/Fake | AI-generated/Uncertain/Fake | probe→trufor | probe→trufor | — | — |
| P03__43821__edited | obvious | Fake | AI-generated/Not tampered/Fake | AI-generated/Tampered/Fake | probe→trufor | probe→trufor | 0.0 | 0.802917 |
| P03__43821__authentic | obvious | Real | Real/Not tampered/Real | Real/Not tampered/Real | probe→trufor | probe→trufor→pim | — | — |
| P04__44492__edited | obvious | Fake | Real/Tampered/Fake | Real/Tampered/Fake | probe→trufor | probe→trufor→pim | 0.485907 | 0.840803 |
| P04__44492__authentic | obvious | Real | Real/Not tampered/Real | Real/Not tampered/Real | probe→trufor | probe→trufor | — | — |
| P05__62791__edited | obvious | Fake | AI-generated/Tampered/Fake | AI-generated/Tampered/Fake | probe→trufor | probe→trufor→pim | 0.89569 | 0.90106 |
| P05__62791__authentic | obvious | Real | Real/Not tampered/Real | Real/Not tampered/Real | probe→trufor | probe→trufor | — | — |
| P06__52626__edited | subtle | Fake | AI-generated/Tampered/Fake | AI-generated/Tampered/Fake | probe→trufor | probe→trufor | 0.460597 | 0.460597 |
| P06__52626__authentic | subtle | Real | Real/Not tampered/Real | Real/Not tampered/Real | probe→trufor | probe→trufor | — | — |
| P07__53560__edited | subtle | Fake | Real/Tampered/Fake | Real/Tampered/Fake | probe→trufor→pim | probe→trufor | 0.870006 | 0.896341 |
| P07__53560__authentic | subtle | Real | Real/Not tampered/Real | Real/Not tampered/Real | probe→trufor | probe→trufor | — | — |
| P08__61270__edited | subtle | Fake | AI-generated/Uncertain/Fake | AI-generated/Tampered/Fake | probe→trufor | probe→trufor | 0.0 | 0.828246 |
| P08__61270__authentic | subtle | Real | AI-generated/Uncertain/Uncertain | AI-generated/Uncertain/Uncertain | probe | probe | — | — |
| P09__63103__edited | subtle | Fake | Real/Not tampered/Real | Real/Not tampered/Real | probe→trufor | probe→trufor | 0.0 | 0.0 |
| P09__63103__authentic | subtle | Real | Real/Not tampered/Real | Real/Not tampered/Real | probe→trufor | probe→trufor | — | — |
| P10__67916__edited | subtle | Fake | Real/Tampered/Fake | Real/Tampered/Fake | probe→trufor→pim | probe→trufor→pim | 0.897241 | 0.897241 |
| P10__67916__authentic | subtle | Real | Real/Uncertain/Real | Real/Uncertain/Real | probe→trufor→pim | probe→trufor | — | — |

## 隐蔽编辑的结案说明

### P06__52626__edited
- A：Fake / Tampered；工具状态：已测量 probe(E-2c98a33c62)、trufor(E-926680558e)；失败 无；未调用 pim。 图像整体为AI生成，局部存在编辑（鹅的主体区域），整体结论为Fake。
- B：Fake / Tampered；工具状态：已测量 probe(E-2c98a33c62)、trufor(E-926680558e)；失败 无；未调用 pim。 图像整体被判定为AI生成，支持Fake结论；局部编辑证据支持局部Tampered，因TruFor在该区域返回高异常响应且高可靠性。
- B synthesis：图像整体被probe工具判定为AI生成（aigi_discriminator_score=0.9583），支持整图来源为AI生成。TruFor在局部区域[660, 503, 852, 740]返回高异常响应（mean_response=0.869）且高可靠性（reliability=0.784），表明该区域可能存在局部编辑，支持局部Tampered。整体结论为Fake，因整图来源为AI生成且局部编辑证据支持局部Tampered。未调用pim，因TruFor已提供足够证据支持局部Tampered，且pim为地图-only工具，其响应需与TruFor的高响应区域重叠，但TruFor的高响应区域已足够支持局部Tampered。

### P07__53560__edited
- A：Fake / Tampered；工具状态：已测量 probe(E-f8c04d7887)、trufor(E-9b3a48748e)、pim(E-a7dc7cd4b3)；失败 无；未调用 无。 图像整体为真实拍摄，但局部存在编辑痕迹，因此整体判定为 Fake。
- B：Fake / Tampered；工具状态：已测量 probe(E-f8c04d7887)、trufor(E-9b3a48748e)；失败 无；未调用 pim。 图像整体为真实拍摄，但局部存在编辑痕迹，故整体判定为 Fake。
- B synthesis：图像整体由 probe 判定为 Real（aigi_discriminator_score=0.4016），但局部编辑证据明确：trufor 在巴士车头火焰与烟雾区域返回高响应（mean_response=0.9017，reliability=0.8242），支持局部 Tampered。局部编辑的存在不影响整图来源的判断，因此整体判定为 Fake，且确定性为 High。未调用 pim，因 trufor 的高响应和高可靠性已足够支持局部编辑的判断。

### P08__61270__edited
- A：Fake / Uncertain；工具状态：已测量 probe(E-8b3e07d1b3)、trufor(E-ec5c07ac0c)；失败 无；未调用 pim。 整图来源工具 probe 显示图像为AI生成，根据规则，整体结论必须为Fake，局部编辑未测量，故为Uncertain。
- B：Fake / Tampered；工具状态：已测量 probe(E-8b3e07d1b3)、trufor(E-ec5c07ac0c)；失败 无；未调用 pim。 整图来源工具 probe 显示图像为AI生成，局部编辑工具 trufor 在 [125, 315, 344, 506] 区域检测到强异常响应和高可靠性，支持局部编辑，因此整体结论为 Fake。
- B synthesis：整图来源工具 probe 显示图像为AI生成（aigi_discriminator_score=0.987735），根据规则，整体结论必须为Fake。局部编辑工具 trufor 在 [125, 315, 344, 506] 区域检测到强异常响应（mean_response=0.958219）和高可靠性（reliability=0.894149），原图中无具体结构可解释该响应，支持局部编辑或生成，因此局部判断为 Tampered。整图 AI-generated 不影响局部 Tampered 判定，但整体 Fake 判定必须成立。

### P09__63103__edited
- A：Real / Not tampered；工具状态：已测量 probe(E-3772cf5517)、trufor(E-63ef6027cc)；失败 无；未调用 pim。 图像为真实拍摄，无局部编辑痕迹。
- B：Real / Not tampered；工具状态：已测量 probe(E-3772cf5517)、trufor(E-63ef6027cc)；失败 无；未调用 pim。 图像为真实拍摄，无局部编辑痕迹。
- B synthesis：图像整体视觉自然，probe工具返回低分（0.1880）支持其为真实拍摄。局部trufor工具虽在鱼肉区域返回高异常响应（0.920611，可靠性0.941873），但原图中该区域无明显编辑痕迹，无具体结构能解释该响应，因此判断为未被篡改。尽管局部工具返回高响应，但无具体反证支持编辑，故局部判为 Not tampered。

### P10__67916__edited
- A：Fake / Tampered；工具状态：已测量 probe(E-ccd9a44e59)、trufor(E-a8aad5946e)、pim(E-330c995b9e)；失败 无；未调用 无。 图像整体为真实相机拍摄，但局部编辑问题已判定为 Tampered，因此整体判定为 Fake。
- B：Fake / Tampered；工具状态：已测量 probe(E-ccd9a44e59)、trufor(E-a8aad5946e)、pim(E-330c995b9e)；失败 无；未调用 无。 图像整体为真实相机拍摄，但局部存在编辑痕迹，支持总体 Fake。
- B synthesis：图像整体由 probe 工具判定为真实来源（aigi_discriminator_score=0.001369，远低于阈值 0.5），视觉上无明显AI生成伪影。局部编辑问题由 trufor 和 pim 工具分别支持，trufor 在 [0, 0, 984, 757] 区域显示高异常响应且高可靠性，pim 在 [516, 755, 875, 995] 区域显示高响应，原图中未见具体反证，支持局部编辑。因此，整体判定为 Fake，局部 Tampered。

## 说明

- 整图真值均为 Real（AutoSplice 原图是真实照片）；编辑图的局部真值为 Tampered，总体为 Fake。
- IoU 使用模型 `suspicious_regions` bbox 与离线编辑掩码 bbox；全部按未定位计 0，已定位子集另列。
- 弃权按总体 verdict=Uncertain 计。
