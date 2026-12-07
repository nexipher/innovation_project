# Deep SFT v2 代表轨迹

## 高 PROBE 未编辑生成图：`mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95`

- 类型：new；类别：高 PROBE 未编辑生成图
- 真值：总体 Fake，局部 Not tampered
- 目标：Fake/Not tampered，certainty Medium
- 轨迹：`traces/mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95.json`
- 证据摘要：`{"probe": {"score": 0.999982, "bbox": null, "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": null, "peak_normalized_1000": null, "high_response_fraction": null, "confidence_mean": null, "low_confidence_fraction": null}, "trufor": {"score": 0.093642, "bbox": null, "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": 0.9722294807434082, "peak_normalized_1000": [893, 829], "high_response_fraction": 0.005773790494458653, "confidence_mean": 0.9718531751252986, "low_confidence_fraction": 0.006096147698209719}, "pim": {"score": null, "bbox": null, "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": 0.9529411792755127, "peak_normalized_1000": [205, 442], "high_response_fraction": 0.07574461849957374, "confidence_mean": null, "low_confidence_fraction": null}}`

目标报告：

> PROBE 高档支持总体 Fake；TruFor/PIM 的纹理响应未形成内容变化边界，局部 Not tampered。

目标综合说明：

> PROBE 高档大幅增强整图 AI 生成嫌疑，本案没有可核对的全局反证；TruFor 和 PIM 的热区只落在纹理/边缘，没有内容添加、删除或替换边界，局部 Not tampered，总体 Fake。

## 极低 PROBE + 可靠局部：`autosplice__48152__0__q95`

- 类型：rewrite；类别：极低 PROBE + 可靠局部
- 真值：总体 Fake，局部 Tampered
- 目标：Fake/Tampered，certainty High
- 轨迹：`traces/autosplice__48152__0__q95.json`
- 证据摘要：`{"probe": {"score": 0.012551, "bbox": null, "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": null, "peak_normalized_1000": null, "high_response_fraction": null, "confidence_mean": null, "low_confidence_fraction": null}, "trufor": {"score": 0.981143, "bbox": null, "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": 0.993834376335144, "peak_normalized_1000": [600, 583], "high_response_fraction": 0.028221899224806203, "confidence_mean": 0.9557396083708025, "low_confidence_fraction": 0.0029675387596899225}}`

目标报告：

> PROBE 低档只减弱 AI 生成嫌疑；船体局部热图命中、可靠性高且与内容对齐，局部按篡改，总体 Fake。

目标综合说明：

> PROBE 低档只减弱 AI 生成嫌疑，不建立 Real；TruFor 高分为船体、可靠性高且与船体/水线对得上，虽然肉眼痕迹弱，证据已足够确认局部 Tampered，总体 Fake。

## 水印非内容结构：`wm_mnw_imagen_brick__original`

- 类型：new；类别：水印非内容结构
- 真值：总体 Fake，局部 Not tampered
- 目标：Fake/Not tampered，certainty High
- 轨迹：`traces/wm_mnw_imagen_brick__original.json`
- 证据摘要：`{"probe": {"score": 0.999726, "bbox": null, "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": null, "peak_normalized_1000": null, "high_response_fraction": null, "confidence_mean": null, "low_confidence_fraction": null}, "trufor": {"score": 0.999255, "bbox": null, "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": 0.9996200799942017, "peak_normalized_1000": [962, 778], "high_response_fraction": 0.008256392045454546, "confidence_mean": 0.98221688075991, "low_confidence_fraction": 0.0}, "pim": {"score": null, "bbox": null, "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": 0.9882352948188782, "peak_normalized_1000": [462, 417], "high_response_fraction": 0.18981286251183713, "confidence_mean": null, "low_confidence_fraction": null}}`

目标报告：

> PROBE 高档支持总体 Fake；TruFor 的局部高响应落在右下角可见水印上，PIM 峰值不在水印且未形成内容变化，局部 Not tampered。

目标综合说明：

> PROBE 高档支持总体 Fake；TruFor 的高响应恰好落在右下角 Imagen 水印，水印是非内容结构；PIM 的峰值在别处但没有连贯内容变化边界，局部 Not tampered，总体 Fake。

## 真实内容编辑对照：`autosplice__40745__1__q95`

- 类型：rewrite；类别：水印 vs 内容编辑
- 真值：总体 Fake，局部 Tampered
- 目标：Fake/Tampered，certainty Medium
- 轨迹：`traces/autosplice__40745__1__q95.json`
- 证据摘要：`{"probe": {"score": 0.998777, "bbox": null, "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": null, "peak_normalized_1000": null, "high_response_fraction": null, "confidence_mean": null, "low_confidence_fraction": null}, "trufor": {"score": 0.864676, "bbox": null, "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": 0.9751586318016052, "peak_normalized_1000": [475, 416], "high_response_fraction": 0.03231534090909091, "confidence_mean": 0.9381011917610979, "low_confidence_fraction": 0.011102523395721925}, "pim": {"score": null, "bbox": null, "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": 0.9960784316062927, "peak_normalized_1000": [298, 318], "high_response_fraction": 0.3888807653743315, "confidence_mean": null, "low_confidence_fraction": null}}`

目标报告：

> PIM 覆盖整组路牌，是主要定位依据；TruFor 只在圆形箭头牌附近提供参考；局部 Tampered，总体 Fake。

目标综合说明：

> PIM 的广域高响应覆盖圆形箭头牌、菱形牌和空白横牌，牌组边界与热区对齐，是主要定位依据；TruFor 仅在箭头牌附近提供参考。局部 Tampered 只确认整组路牌，空白横牌的具体编辑方式仍不确定；总体因局部篡改判 Fake。

## 同区证据不足 → 调用 PIM：`autosplice__60430__1__q95`

- 类型：rewrite；类别：同区补测 / 可靠性
- 真值：总体 Fake，局部 Tampered
- 目标：Fake/Tampered，certainty Medium
- 轨迹：`traces/autosplice__60430__1__q95.json`
- 证据摘要：`{"trufor": {"score": 0.836078, "bbox": null, "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": 0.9987573623657227, "peak_normalized_1000": [792, 608], "high_response_fraction": 0.036692301432291664, "confidence_mean": 0.9106853332389923, "low_confidence_fraction": 0.0184326171875}, "pim": {"score": null, "bbox": null, "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": 0.9960784316062927, "peak_normalized_1000": [753, 543], "high_response_fraction": 0.134521484375, "confidence_mean": null, "low_confidence_fraction": null}}`

目标报告：

> 人物手腕有 TruFor 主要响应且该处可靠性偏低；PIM 在手腕附近及人物右侧补出额外响应，局部按篡改；局部 Tampered 使总体为 Fake。

目标综合说明：

> TruFor 的手腕热点可靠性偏低，不能单独确认；PIM 在手腕附近及人物右侧补出额外响应，并与人物边界一致，局部按 Tampered；整图来源未测，局部 Tampered 使总体为 Fake。

## 局部证据已足够 → 直接结案：`autosplice__55749__0__q95`

- 类型：rewrite；类别：单专家结案 / 坐标修正
- 真值：总体 Fake，局部 Tampered
- 目标：Fake/Tampered，certainty High
- 轨迹：`traces/autosplice__55749__0__q95.json`
- 证据摘要：`{"trufor": {"score": 0.971251, "bbox": null, "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": 0.997547447681427, "peak_normalized_1000": [290, 702], "high_response_fraction": 0.24788411458333334, "confidence_mean": 0.9112094201333699, "low_confidence_fraction": 0.0007222493489583334}}`

目标报告：

> 蛇身与黄色物体交界附近有高覆盖、高可靠的 TruFor 高响应，局部按篡改；PIM 未调用；整图来源未测；局部 Tampered 使总体为 Fake。

目标综合说明：

> TruFor 高响应集中在蛇身与黄色物体交界附近，区域可靠性高，原图物体边界/蛇身关系与热图对齐，证据足以确认局部 Tampered；PIM 不会提供可靠性图或更强判据，故不调用。整图来源未测；局部 Tampered 使总体为 Fake。

## 高 PROBE 编辑图 / 局部 Uncertain：`autosplice__45883__1__q95`

- 类型：rewrite；类别：高 PROBE 编辑图 / 局部 Uncertain
- 真值：总体 Fake，局部 Tampered
- 目标：Fake/Uncertain，certainty Medium
- 轨迹：`traces/autosplice__45883__1__q95.json`
- 证据摘要：`{"trufor": {"score": 0.44205, "bbox": null, "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": 0.9752912521362305, "peak_normalized_1000": [626, 792], "high_response_fraction": 0.07049344346049047, "confidence_mean": 0.8306267124223865, "low_confidence_fraction": 0.05807220708446866}, "pim": {"score": null, "bbox": null, "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": 0.9960784316062927, "peak_normalized_1000": [276, 647], "high_response_fraction": 0.2435073228882834, "confidence_mean": null, "low_confidence_fraction": null}, "probe": {"score": 0.980206, "bbox": null, "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": null, "peak_normalized_1000": null, "high_response_fraction": null, "confidence_mean": null, "low_confidence_fraction": null}}`

目标报告：

> PROBE 高档支持总体 Fake；TruFor/PIM 只在面部/颈部有局部响应，未形成连贯内容边界，局部 Uncertain。

目标综合说明：

> PROBE 高档大幅增强整图 AI 生成嫌疑，自然光照和局部 Uncertain 不能压低该全局信号，总体 Fake；TruFor/PIM 的热图覆盖不足，局部 Uncertain。

