# Deep evidence SFT — representative trajectories

Each section is one source session. Original and delivered evidence images are linked; the supervised target is the final assistant turn after the local expert return.

## strong_edited — `autosplice__54029__1__q95`

- Source trace: `sft_data/sft_candidates_20261127/traces/forensic_sft_session_20261128_112124_54029_1.json`
- Original: `dataset/AutoSplice_q95/Forged_JPEG100/54029_1.jpg`
- Context calls: trufor → probe
- Target: verdict
- Target label: Fake/Uncertain/Tampered
- Delivered evidence images:
  - [`traces/evidence/session_20261128_112124_54029_1/model_original_crop_E-376c1fea8e.png`](traces/evidence/session_20261128_112124_54029_1/model_original_crop_E-376c1fea8e.png)
  - [`traces/evidence/session_20261128_112124_54029_1/model_anomaly_map_E-376c1fea8e.png`](traces/evidence/session_20261128_112124_54029_1/model_anomaly_map_E-376c1fea8e.png)
  - [`traces/evidence/session_20261128_112124_54029_1/model_confidence_map_E-376c1fea8e.png`](traces/evidence/session_20261128_112124_54029_1/model_confidence_map_E-376c1fea8e.png)
  - [`traces/evidence/session_20261128_112124_54029_1/region_E-a637e4b86c.png`](traces/evidence/session_20261128_112124_54029_1/region_E-a637e4b86c.png)

![original](dataset/AutoSplice_q95/Forged_JPEG100/54029_1.jpg)

```text
<reasoning>
TruFor 0.9995，异常图的高响应落在右侧白色衣物，可靠性图在同一区域为高可靠，原图也显示该衣物下缘与背景的分界较直；这支持局部内容变化。PROBE 0.7219 高于 0.5，但它是整图判别器的原始分数，不定位、也不是校准概率；原图其余场景的照片连续性只是视觉观察，不能替代独立的整图来源测量。整图来源因此保留 Uncertain，不写成 Real；局部 Tampered 支撑总体 Fake。
</reasoning>
<verdict>
{"verdict": "Fake", "whole_image_generation": "Uncertain", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [300, 760, 935, 910], "reason": "TruFor 高响应集中在右侧白色衣物，可靠性图同区域可靠，原图该处内容边界较直", "evidence": ["E-376c1fea8e"]}], "certainty": "High", "primary_evidence": ["trufor_expert"], "report": "TruFor 高响应局限在右侧白色衣物且可靠，支持局部篡改；PROBE 只有整图高分、没有独立的整图来源支撑，整图 Uncertain，总体由局部篡改判 Fake。"}
</verdict>
```

## strong_edited — `autosplice__40745__1__q95`

- Source trace: `sft_data/sft_deep_local_20261202/traces/forensic_sft_session_20261202_092910_40745_1.json`
- Original: `dataset/AutoSplice_q95/Forged_JPEG100/40745_1.jpg`
- Context calls: probe → trufor → pim
- Target: verdict
- Target label: Fake/Uncertain/Tampered
- Delivered evidence images:
  - [`traces/evidence/session_20261202_092910_40745_1/region_E-aae126d96e.png`](traces/evidence/session_20261202_092910_40745_1/region_E-aae126d96e.png)
  - [`traces/evidence/session_20261202_092910_40745_1/model_original_crop_E-59e1a3ec92.png`](traces/evidence/session_20261202_092910_40745_1/model_original_crop_E-59e1a3ec92.png)
  - [`traces/evidence/session_20261202_092910_40745_1/model_anomaly_map_E-59e1a3ec92.png`](traces/evidence/session_20261202_092910_40745_1/model_anomaly_map_E-59e1a3ec92.png)
  - [`traces/evidence/session_20261202_092910_40745_1/model_confidence_map_E-59e1a3ec92.png`](traces/evidence/session_20261202_092910_40745_1/model_confidence_map_E-59e1a3ec92.png)
  - [`traces/evidence/session_20261202_092910_40745_1/model_original_crop_E-0952cd6326.png`](traces/evidence/session_20261202_092910_40745_1/model_original_crop_E-0952cd6326.png)
  - [`traces/evidence/session_20261202_092910_40745_1/model_anomaly_map_E-0952cd6326.png`](traces/evidence/session_20261202_092910_40745_1/model_anomaly_map_E-0952cd6326.png)

![original](dataset/AutoSplice_q95/Forged_JPEG100/40745_1.jpg)

```text
<reasoning>
PROBE 的整图来源分数为 0.998777，高于阈值，但这是局部拼接图，单靠全局分数不能写成整图 AI-generated；整图按 Uncertain。TruFor 的局部分数为 0.864676，异常图高响应面积约 3.2%，高响应只落在圆形箭头牌，整图可靠性均值约 0.938、整图低可靠比例约 1.1%；箭头高响应区在可靠性图上可靠，但覆盖只到箭头，覆盖不到空白横牌/菱形牌。PIM 同区域复核的异常峰值为 0.996、高响应面积约 38.9%，热图覆盖整块标志组，和原图看到的牌组边界/空白牌替换疑点对得上。TruFor 的箭头高响应与 PIM 的整块牌组响应在同一区域相互补充，足以支持局部 Tampered；整图来源仍按 Uncertain，总体因局部篡改判 Fake。
</reasoning>
<verdict>
{"verdict": "Fake", "whole_image_generation": "Uncertain", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [40, 40, 300, 235], "reason": "TruFor 高响应覆盖箭头牌，PIM 高响应覆盖整块标志组；牌组与天空/立柱边界不自然，空白横牌像后贴内容。", "evidence": ["E-59e1a3ec92", "E-0952cd6326"]}], "certainty": "Medium", "primary_evidence": ["probe", "trufor", "pim"], "synthesis": "PROBE 高分只说明整图来源存疑，整图按 Uncertain；TruFor 在箭头牌有高可靠高响应但覆盖不足，PIM 补出整块牌组的高响应；两者在同一牌组区域相互补充，局部按 Tampered，总体 Fake。", "report": "牌组区域有 TruFor 箭头高响应和 PIM 整块牌组高响应，局部按篡改；整图来源只凭 PROBE 高分不足以写成 AI-generated，保持不确定。"}
</verdict>
```

## counter_evidence — `autosplice__40323__authentic__q95`

- Source trace: `sft_data/sft_deep_local_20261202/traces/forensic_sft_session_20261202_092910_40323.json`
- Original: `dataset/AutoSplice_q95/Authentic/40323.jpg`
- Context calls: probe → trufor → pim
- Target: verdict
- Target label: Real/Real/Not tampered
- Delivered evidence images:
  - [`traces/evidence/session_20261202_092910_40323/region_E-e9e1ee701c.png`](traces/evidence/session_20261202_092910_40323/region_E-e9e1ee701c.png)
  - [`traces/evidence/session_20261202_092910_40323/model_original_crop_E-697d4721ca.png`](traces/evidence/session_20261202_092910_40323/model_original_crop_E-697d4721ca.png)
  - [`traces/evidence/session_20261202_092910_40323/model_anomaly_map_E-697d4721ca.png`](traces/evidence/session_20261202_092910_40323/model_anomaly_map_E-697d4721ca.png)
  - [`traces/evidence/session_20261202_092910_40323/model_confidence_map_E-697d4721ca.png`](traces/evidence/session_20261202_092910_40323/model_confidence_map_E-697d4721ca.png)
  - [`traces/evidence/session_20261202_092910_40323/model_original_crop_E-20e14a591c.png`](traces/evidence/session_20261202_092910_40323/model_original_crop_E-20e14a591c.png)
  - [`traces/evidence/session_20261202_092910_40323/model_anomaly_map_E-20e14a591c.png`](traces/evidence/session_20261202_092910_40323/model_anomaly_map_E-20e14a591c.png)

![original](dataset/AutoSplice_q95/Authentic/40323.jpg)

```text
<reasoning>
PROBE 的整图来源分数为 0.00592，远低于阈值，支持整图为 Real。TruFor 的局部分数为 0.552192，略高于阈值；异常图高响应面积约 24.8%，峰值落在画面右侧/警示牌边缘，整图可靠性均值约 0.852、整图低可靠比例约 11.5%；牌面/画面边缘在可靠性图上偏低，这次响应在边缘处并不可靠。PIM 同区域复核的异常峰值为 0.859，高响应面积约 26.7%，区域几乎覆盖整块警示牌；但 PIM 没有图级分数和可靠性图，而且热图亮的正是牌面文字/边框本身，不是新增内容。综合看，高响应可由警示牌和画面边界解释，图上没有可见的内容变化，局部写 Not tampered；整图低分支持 Real，总体 Real。
</reasoning>
<verdict>
{"verdict": "Real", "whole_image_generation": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "Medium", "primary_evidence": ["probe", "trufor", "pim"], "synthesis": "PROBE 低分支持整图 Real；TruFor 的高响应沿警示牌/画面边缘分布，边缘可靠性偏低；PIM 也主要亮在牌面文字和边框，没有补出内容变化。局部按 Not tampered，总体 Real。", "report": "整图来源低分支持真实拍摄；局部高响应可由警示牌文字和画面边缘解释，PIM 复核未补出编辑内容，局部按未篡改。"}
</verdict>
```

## counter_evidence — `genimage__SD14__084_sdv4_00020__q95`

- Source trace: `sft_data/sft_deep_local_20261202/traces/forensic_sft_session_20261202_092909_084_sdv4_00020.json`
- Original: `dataset/GenImage_q95/SD14/084_sdv4_00020.jpg`
- Context calls: probe → trufor
- Target: verdict
- Target label: Fake/AI-generated/Not tampered
- Delivered evidence images:
  - [`traces/evidence/session_20261202_092909_084_sdv4_00020/region_E-20d673f3be.png`](traces/evidence/session_20261202_092909_084_sdv4_00020/region_E-20d673f3be.png)
  - [`traces/evidence/session_20261202_092909_084_sdv4_00020/model_original_crop_E-779c3b52b7.png`](traces/evidence/session_20261202_092909_084_sdv4_00020/model_original_crop_E-779c3b52b7.png)
  - [`traces/evidence/session_20261202_092909_084_sdv4_00020/model_anomaly_map_E-779c3b52b7.png`](traces/evidence/session_20261202_092909_084_sdv4_00020/model_anomaly_map_E-779c3b52b7.png)
  - [`traces/evidence/session_20261202_092909_084_sdv4_00020/model_confidence_map_E-779c3b52b7.png`](traces/evidence/session_20261202_092909_084_sdv4_00020/model_confidence_map_E-779c3b52b7.png)

![original](dataset/GenImage_q95/SD14/084_sdv4_00020.jpg)

```text
<reasoning>
PROBE 的整图来源分数为 0.999948，高于阈值，支持整图为 AI-generated。TruFor 的局部分数为 0.915157，异常图高响应面积约 3.7%，峰值正好落在孔雀羽毛的眼斑；整图可靠性均值约 0.972、整图低可靠比例约 0.17%；眼斑区域在可靠性图上高可靠，说明这次高响应在工具看来是可靠的。但眼斑是羽毛的自然同心结构，图上没有添加、删除或替换的边界；高响应更像规则纹理被局部工具捕捉，而不是一次局部编辑。整图生成与局部编辑独立：整图按 AI-generated；局部没有内容变化，按 Not tampered。
</reasoning>
<verdict>
{"verdict": "Fake", "whole_image_generation": "AI-generated", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "synthesis": "PROBE 高分支持整图 AI-generated；TruFor 的高响应落在孔雀羽毛的自然眼斑上，可靠性虽高但没有内容变化，不能据此写成局部 Tampered；整图生成与局部编辑独立，局部按 Not tampered。", "report": "整图来源高分支持 AI 生成；局部高响应对应羽毛的自然眼斑，没有编辑边界，局部按未篡改。"}
</verdict>
```

## ambiguous_evidence — `autosplice__60430__1__q95`

- Source trace: `sft_data/sft_deep_local_20261202/coverage_contrast/traces/forensic_sft_session_20261202_145424_60430_1.json`
- Original: `dataset/AutoSplice_q95/Forged_JPEG100/60430_1.jpg`
- Context calls: trufor
- Target: call_pim
- Delivered evidence images:
  - [`traces/evidence/session_20261202_145424_60430_1/model_original_crop_E-1526dd6165.png`](traces/evidence/session_20261202_145424_60430_1/model_original_crop_E-1526dd6165.png)
  - [`traces/evidence/session_20261202_145424_60430_1/model_anomaly_map_E-1526dd6165.png`](traces/evidence/session_20261202_145424_60430_1/model_anomaly_map_E-1526dd6165.png)
  - [`traces/evidence/session_20261202_145424_60430_1/model_confidence_map_E-1526dd6165.png`](traces/evidence/session_20261202_145424_60430_1/model_confidence_map_E-1526dd6165.png)

![original](dataset/AutoSplice_q95/Forged_JPEG100/60430_1.jpg)

```text
<planning>
Suspected Region: [466, 0, 997, 984]
Visual Observation: TruFor 的主要响应在右手/手腕（高响应面积约 3.7%），该处可靠性偏低；前臂、肩部附近和头部边缘没有同等响应。
Suspected Anomalies: TruFor 只测到手腕，未覆盖前臂、肩部附近和头部边缘；这些未覆盖区域正好是人物剪贴边界，会影响局部判断，需要 PIM 同区域复核。
Tool Target & Hypothesis: <call_pim></call_pim> —— 同一区域覆盖不足，调用 PIM 补一张热图复核未覆盖的疑点。
</planning>
<call_pim></call_pim>
```

## ambiguous_evidence — `autosplice__45883__1__q95`

- Source trace: `sft_data/sft_deep_local_20261202/traces/forensic_sft_session_20261202_092911_45883_1.json`
- Original: `dataset/AutoSplice_q95/Forged_JPEG100/45883_1.jpg`
- Context calls: trufor → pim → probe
- Target: verdict
- Target label: Uncertain/Uncertain/Uncertain
- Delivered evidence images:
  - [`traces/evidence/session_20261202_092911_45883_1/model_original_crop_E-aeec9c0290.png`](traces/evidence/session_20261202_092911_45883_1/model_original_crop_E-aeec9c0290.png)
  - [`traces/evidence/session_20261202_092911_45883_1/model_anomaly_map_E-aeec9c0290.png`](traces/evidence/session_20261202_092911_45883_1/model_anomaly_map_E-aeec9c0290.png)
  - [`traces/evidence/session_20261202_092911_45883_1/model_confidence_map_E-aeec9c0290.png`](traces/evidence/session_20261202_092911_45883_1/model_confidence_map_E-aeec9c0290.png)
  - [`traces/evidence/session_20261202_092911_45883_1/model_original_crop_E-abb7a188be.png`](traces/evidence/session_20261202_092911_45883_1/model_original_crop_E-abb7a188be.png)
  - [`traces/evidence/session_20261202_092911_45883_1/model_anomaly_map_E-abb7a188be.png`](traces/evidence/session_20261202_092911_45883_1/model_anomaly_map_E-abb7a188be.png)
  - [`traces/evidence/session_20261202_092911_45883_1/region_E-19bd224080.png`](traces/evidence/session_20261202_092911_45883_1/region_E-19bd224080.png)

![original](dataset/AutoSplice_q95/Forged_JPEG100/45883_1.jpg)

```text
<reasoning>
TruFor 的局部分数为 0.44205，低于阈值；异常图高响应面积约 7.0%，只落在面部/颈部一小片，整图可靠性均值约 0.831、整图低可靠比例约 5.8%；面部/颈部高响应区在可靠性图上中等偏低。PIM 同区域复核的异常峰值为 0.996，但高响应面积约 24.4%，仍主要覆盖面部/颈部，没有覆盖头发和肩部的大部分疑点；PIM 没有可靠性图。两张热图都没有把原图看到的头部/上身剪贴边界完整覆盖，因此不能确认整块区域被替换，局部写 Uncertain，而不是 Tampered；也不能仅凭低分写 Not tampered。PROBE 的整图来源分数为 0.980206，高于阈值，但整图仍缺少独立支撑，按 Uncertain。总体 Uncertain，certainty 为空。
</reasoning>
<verdict>
{"verdict": "Uncertain", "whole_image_generation": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": null, "primary_evidence": ["trufor", "pim", "probe"], "synthesis": "TruFor 与 PIM 都在面部/颈部有高响应，但覆盖不到头发/肩部的大部分疑点，局部证据不足以确认编辑，也不能排除编辑；局部 Uncertain。PROBE 高分缺少独立支撑，整图 Uncertain，总体 Uncertain。", "report": "头部/上身有局部疑点，但 TruFor 和 PIM 的热图覆盖不足，局部保持不确定；整图来源也只有单一高分，总体不确定。"}
</verdict>
```
