# §14.80 深判局部证据提示 A/B（10 对 AutoSplice）

## 配置

- A：main `de87114` 深判流程；B：`exp/deep-local-hint`，只在深判局部证据返回后加入候选提示。
- 10 对 AutoSplice（5 明显 + 5 隐蔽），同源 authentic 对照，20 张JPEG-q95；Base Qwen non-thinking、三专家、同 cache；FIRST LOOK=false，LAST CHECK=true，candidate_exclusion=on。
- 配对、组别和掩码只用于离线评分；模型每次只看到一张图。

## 总览

| 指标 | A | B |
|---|---:|---:|
| 整图判对 | 13/20 | 13/20 |
| 编辑局部 Tampered | 9/10 | 8/10 |
| 总体判对 | 17/20 | 17/20 |
| 未编辑局部 Tampered 误报 | 0/10 | 0/10 |
| 弃权 | 1/20 | 1/20 |
| 定位 IoU（全部/已定位） | 0.689/0.689 | 0.637/0.637 |
| 调用总数/平均 | 46/2.3 | 45/2.25 |
| 平均耗时 | 83.13 s | 69.97 s |
| 明显 整图判对 | 6/10 | 6/10 |
| 明显 编辑局部 Tampered | 5/5 | 4/5 |
| 明显 总体判对 | 9/10 | 9/10 |
| 明显 真图局部误报 | 0/5 | 0/5 |
| 明显 弃权 | 0/10 | 0/10 |
| 明显 定位 IoU（全部/已定位） | 0.761/0.761 | 0.655/0.655 |
| 明显 调用/平均 | 26/2.6 | 23/2.3 |
| 明显 平均耗时 | 90.93 s | 67.78 s |
| 隐蔽 整图判对 | 7/10 | 7/10 |
| 隐蔽 编辑局部 Tampered | 4/5 | 4/5 |
| 隐蔽 总体判对 | 8/10 | 8/10 |
| 隐蔽 真图局部误报 | 0/5 | 0/5 |
| 隐蔽 弃权 | 1/10 | 1/10 |
| 隐蔽 定位 IoU（全部/已定位） | 0.616/0.616 | 0.62/0.62 |
| 隐蔽 调用/平均 | 20/2.0 | 22/2.2 |
| 隐蔽 平均耗时 | 75.33 s | 72.16 s |

## 逐图

| 样本 | 组 | 真值 | A 整图/局部/总体 | B 整图/局部/总体 | A 调用 | B 调用 | A IoU | B IoU |
|---|---|---|---|---|---|---|---|---|
| P01__41242__edited | obvious | Fake | Real/Tampered/Fake | Real/Tampered/Fake | probe→trufor→pim | probe→trufor→pim | 0.735294 | 0.735294 |
| P01__41242__authentic | obvious | Real | Real/Not tampered/Real | Real/Not tampered/Real | probe→trufor→pim | probe→trufor→pim | — | — |
| P02__42911__edited | obvious | Fake | AI-generated/Tampered/Fake | AI-generated/Uncertain/Fake | probe→trufor→pim | probe→trufor | 0.522972 | 0.0 |
| P02__42911__authentic | obvious | Real | AI-generated/Uncertain/Fake | AI-generated/Not tampered/Fake | probe→trufor | probe→trufor | — | — |
| P03__43821__edited | obvious | Fake | AI-generated/Tampered/Fake | AI-generated/Tampered/Fake | probe→trufor | probe→trufor | 0.802917 | 0.802917 |
| P03__43821__authentic | obvious | Real | Real/Not tampered/Real | Real/Not tampered/Real | probe→trufor→pim | probe→trufor | — | — |
| P04__44492__edited | obvious | Fake | Real/Tampered/Fake | Real/Tampered/Fake | probe→trufor→pim | probe→trufor→pim | 0.840803 | 0.840803 |
| P04__44492__authentic | obvious | Real | Real/Not tampered/Real | Real/Not tampered/Real | probe→trufor | probe→trufor | — | — |
| P05__62791__edited | obvious | Fake | AI-generated/Tampered/Fake | AI-generated/Tampered/Fake | probe→trufor→pim | probe→trufor | 0.90106 | 0.89569 |
| P05__62791__authentic | obvious | Real | Real/Not tampered/Real | Real/Not tampered/Real | probe→trufor | probe→trufor | — | — |
| P06__52626__edited | subtle | Fake | AI-generated/Tampered/Fake | AI-generated/Tampered/Fake | probe→trufor | probe→trufor→pim | 0.460597 | 0.477344 |
| P06__52626__authentic | subtle | Real | Real/Not tampered/Real | Real/Not tampered/Real | probe→trufor | probe→trufor | — | — |
| P07__53560__edited | subtle | Fake | Real/Tampered/Fake | Real/Tampered/Fake | probe→trufor | probe→trufor | 0.896341 | 0.896341 |
| P07__53560__authentic | subtle | Real | Real/Not tampered/Real | Real/Not tampered/Real | probe→trufor | probe→trufor | — | — |
| P08__61270__edited | subtle | Fake | AI-generated/Tampered/Fake | AI-generated/Tampered/Fake | probe→trufor | probe→trufor | 0.828246 | 0.828246 |
| P08__61270__authentic | subtle | Real | AI-generated/Uncertain/Uncertain | AI-generated/Uncertain/Uncertain | probe | probe | — | — |
| P09__63103__edited | subtle | Fake | Real/Not tampered/Real | Real/Not tampered/Real | probe→trufor | probe→trufor | 0.0 | 0.0 |
| P09__63103__authentic | subtle | Real | Real/Not tampered/Real | Real/Not tampered/Real | probe→trufor | probe→trufor | — | — |
| P10__67916__edited | subtle | Fake | Real/Tampered/Fake | Real/Tampered/Fake | probe→trufor→pim | probe→trufor→pim | 0.897241 | 0.897241 |
| P10__67916__authentic | subtle | Real | Real/Uncertain/Real | Real/Not tampered/Real | probe→trufor | probe→trufor→pim | — | — |

## 隐蔽编辑的结案说明

### P06__52626__edited
- A：Fake / Tampered；工具状态：已测量 probe(E-2c98a33c62)、trufor(E-926680558e)；失败 无；未调用 pim。 图像整体被判定为AI生成，支持Fake结论；局部编辑证据支持局部Tampered，因TruFor在该区域返回高异常响应且高可靠性。
- B：Fake / Tampered；工具状态：已测量 probe(E-2c98a33c62)、trufor(E-926680558e)、pim(E-2268e5c9bb)；失败 无；未调用 无。 图像整体为AI生成，局部存在内容异常，整体结论为Fake。
- B synthesis：图像整体被probe工具判定为AI生成（aigi_discriminator_score=0.9583），支持整图来源为AI生成。局部编辑方面，trufor和pim工具在区域[660, 503, 855, 751]均返回高异常响应，且响应区域高度重叠，表明可能存在局部内容异常，尽管肉眼难以辨认具体改动。因此，局部编辑状态为Tampered。整体结论为Fake，因整图来源为AI生成，且局部编辑状态为Tampered。未调用其他工具，因现有证据已足够支持结论。

### P07__53560__edited
- A：Fake / Tampered；工具状态：已测量 probe(E-f8c04d7887)、trufor(E-9b3a48748e)；失败 无；未调用 pim。 图像整体为真实拍摄，但局部存在编辑痕迹，故整体判定为 Fake。
- B：Fake / Tampered；工具状态：已测量 probe(E-f8c04d7887)、trufor(E-9b3a48748e)；失败 无；未调用 pim。 图像整体为真实拍摄，但局部存在编辑痕迹，因此整体判定为 Fake。
- B synthesis：整图来源由 probe 判定为 Real（aigi_discriminator_score=0.4016），但局部编辑工具 trufor 在 [141, 398, 562, 837] 区域检测到高响应异常（mean_response=0.902）且同区可靠性高（0.824），原图中无具体结构能解释该响应，因此支持局部 Tampered。整体证据支持 Fake，且确定性为 High。pim 无需调用，因为 TruFor 的证据已足够支持局部 Tampered。

### P08__61270__edited
- A：Fake / Tampered；工具状态：已测量 probe(E-8b3e07d1b3)、trufor(E-ec5c07ac0c)；失败 无；未调用 pim。 整图来源工具 probe 显示图像为AI生成，局部编辑工具 trufor 在 [125, 315, 344, 506] 区域检测到强异常响应和高可靠性，支持局部编辑，因此整体结论为 Fake。
- B：Fake / Tampered；工具状态：已测量 probe(E-8b3e07d1b3)、trufor(E-ec5c07ac0c)；失败 无；未调用 pim。 整图来源工具 probe 显示图像为AI生成，局部编辑工具 trufor 在 [125, 315, 344, 506] 区域检测到强异常响应且可靠性高，但原图中无具体结构能解释该响应，因此判局部 Tampered。整体结论为Fake。
- B synthesis：整图来源工具 probe 显示图像为AI生成（aigi_discriminator_score=0.987735），根据规则，整体结论必须为Fake。局部编辑工具 trufor 在 [125, 315, 344, 506] 区域检测到强异常响应（mean_response=0.958）且可靠性高（reliability=0.894），但原图中无具体结构能解释该响应，因此判局部 Tampered。整体 Fake 判定由整图 AI 生成支持，局部 Tampered 由 trufor 异常图支持。

### P09__63103__edited
- A：Real / Not tampered；工具状态：已测量 probe(E-3772cf5517)、trufor(E-63ef6027cc)；失败 无；未调用 pim。 图像为真实拍摄，无局部编辑痕迹。
- B：Real / Not tampered；工具状态：已测量 probe(E-3772cf5517)、trufor(E-63ef6027cc)；失败 无；未调用 pim。 图像为真实拍摄，无局部编辑痕迹。
- B synthesis：图像整体视觉自然，无明显AI生成伪影，probe工具返回低分（0.1880）支持其为真实拍摄。局部TruFor工具在[151, 152, 458, 613]区域返回高异常响应（0.921）和高可靠性（0.942），但原图内容自然，无明显局部编辑痕迹，该响应可解释为自然现象（如纹理或光照变化），不支持局部篡改。因此，判断为未被篡改。

### P10__67916__edited
- A：Fake / Tampered；工具状态：已测量 probe(E-ccd9a44e59)、trufor(E-a8aad5946e)、pim(E-330c995b9e)；失败 无；未调用 无。 图像整体为真实相机拍摄，但局部存在编辑痕迹，支持总体 Fake。
- B：Fake / Tampered；工具状态：已测量 probe(E-ccd9a44e59)、trufor(E-a8aad5946e)、pim(E-330c995b9e)；失败 无；未调用 无。 图像整体为真实相机拍摄，但局部存在编辑，故总体判定为 Fake。
- B synthesis：图像整体由 probe 工具判定为真实来源（aigi_discriminator_score=0.001369，远低于阈值 0.5），视觉上无明显AI生成伪影。局部编辑问题由 trufor 和 pim 工具测量，两者均在 [0, 0, 984, 757] 区域显示高响应，表明该区域存在局部编辑候选。因此，图像整体为真实来源，但局部存在编辑，故总体判定为 Fake。

## 说明

- 整图真值均为 Real（AutoSplice 原图是真实照片）；编辑图的局部真值为 Tampered，总体为 Fake。
- IoU 使用模型 `suspicious_regions` bbox 与离线编辑掩码 bbox；全部按未定位计 0，已定位子集另列。
- 弃权按总体 verdict=Uncertain 计。
