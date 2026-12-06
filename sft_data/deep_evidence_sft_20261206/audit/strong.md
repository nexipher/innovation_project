# 强证据支持局部编辑（strong）

图片均为该条轨迹实际专家返回的 artifact；目标答复取自 `candidates.json` 的修订目标。

## `autosplice__40745__1__q95`

- 来源轨迹：`sft_data/sft_deep_local_20261202/traces/forensic_sft_session_20261202_092910_40745_1.json`
- 待检图：`dataset/AutoSplice_q95/Forged_JPEG100/40745_1.jpg`
- 真值：`Real / Tampered`
- 目标动作：`verdict`；目标来源：`revised_real_trace_target`
- evidence: {"probe": {"score": 0.998777, "bbox": [40, 40, 300, 235], "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": null, "peak_normalized_1000": null, "high_response_fraction": null, "confidence_mean": null, "low_confidence_fraction": null}, "trufor": {"score": 0.864676, "bbox": [40, 40, 300, 235], "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": 0.9751585125923157, "peak_normalized_1000": [475, 416], "high_response_fraction": 0.03231534090909091, "confidence_mean": 0.9381011959920478, "low_confidence_fraction": 0.011102523395721925}, "pim": {"score": null, "bbox": [91, 141, 821, 961], "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": 0.9960784316062927, "peak_normalized_1000": [298, 318], "high_response_fraction": 0.3888807653743315, "confidence_mean": null, "low_confidence_fraction": null}}

### 图像

| 原图 | TruFor 异常图 | TruFor 可靠性图 | PIM 异常图 |
|---|---|---|---|
| ![autosplice__40745__1__q95 original](../audit_assets/40745/original.jpg) | ![autosplice__40745__1__q95 trufor anomaly](../audit_assets/40745/trufor_anomaly.png) | ![autosplice__40745__1__q95 trufor confidence](../audit_assets/40745/trufor_confidence.png) | ![autosplice__40745__1__q95 pim anomaly](../audit_assets/40745/pim_anomaly.png) |

### 修订后目标答复

```text
<reasoning>
TruFor 局部分数为 0.8647，异常图高响应面积约 3.23%，但初始请求框 [40,40,300,235] 只落在牌组左上方小片区域，覆盖不了整块牌组；整图可靠性均值约 0.938，低可靠比例约 1.11%。PIM 复核同区域的高响应面积约 38.89%、峰值 0.996，热区覆盖整块标志组（圆形箭头牌、菱形牌和空白横牌），原图该处是牌面与天空/立柱的交界。两种局部证据在同一牌组区域重合，足以确认该牌组区域存在编辑。PROBE 0.9988 高于阈值，接近饱和，支持整图 AI-generated，这是整图来源的正向证据；原图金属立柱、支架、电线和蓝色天空渐变虽然看起来自然，但局部编辑覆盖了画面主要可疑内容，画面中没有能排除整帧生成的具体结构。局部 Tampered 与整图 AI-generated 可以并存；空白横牌的具体来源及其余区域仍不确定。总体 Fake。
</reasoning>
<verdict>
{"verdict": "Fake", "whole_image_generation": "AI-generated", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [91, 141, 821, 961], "reason": "TruFor 高响应落在圆形箭头牌（面积约 3.23%）；PIM 高响应面积约 38.89%、峰值 0.996，热区覆盖整块标志组；原图牌面与天空/立柱边界对齐，支持该牌组区域局部编辑，但不把整图视为拼接。", "evidence": ["E-59e1a3ec92", "E-0952cd6326"]}], "certainty": "Medium", "primary_evidence": ["trufor_expert", "pim_expert", "probe_dino_expert"], "report": "PROBE 0.9988 接近饱和，支持整图 AI-generated；TruFor 在圆形箭头牌有高响应，PIM 同区热图覆盖整块标志组，局部确认牌组区域 Tampered，空白横牌具体来源和其余画面仍不确定；整图 AI-generated，总体 Fake。"}
</verdict>
```

> 修订点：去掉“整张图是局部拼接图”的旧先验；PROBE 0.9988 接近饱和，按整图 AI-generated；TruFor 箭头牌和 PIM 整块牌组热图只确认牌组区域 Tampered，原 bbox 按 PIM 高响应区改为 [91,141,821,961]，空白横牌具体来源和其余画面仍不确定。

## `autosplice__54029__1__q95`

- 来源轨迹：`sft_data/sft_candidates_20261127/traces/forensic_sft_session_20261128_112124_54029_1.json`
- 待检图：`dataset/AutoSplice_q95/Forged_JPEG100/54029_1.jpg`
- 真值：`Real / Tampered`
- 目标动作：`verdict`；目标来源：`revised_real_trace_target`
- evidence: {"trufor": {"score": 0.999517, "bbox": [305, 666, 805, 985], "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": 0.9997798800468445, "peak_normalized_1000": [557, 828], "high_response_fraction": 0.09104192643391522, "confidence_mean": 0.9364113277724324, "low_confidence_fraction": 0.00011689526184538653}, "probe": {"score": 0.721901, "bbox": [300, 760, 935, 910], "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": null, "peak_normalized_1000": null, "high_response_fraction": null, "confidence_mean": null, "low_confidence_fraction": null}}

### 图像

| 原图 | TruFor 异常图 | TruFor 可靠性图 | PIM 异常图 |
|---|---|---|---|
| ![autosplice__54029__1__q95 original](../audit_assets/54029/original.jpg) | ![autosplice__54029__1__q95 trufor anomaly](../audit_assets/54029/trufor_anomaly.png) | ![autosplice__54029__1__q95 trufor confidence](../audit_assets/54029/trufor_confidence.png) | — |

### 修订后目标答复

```text
<reasoning>
TruFor 局部分数为 0.9995，异常图高响应面积约 9.10%，峰值落在右侧白色衣物下缘；整图可靠性均值约 0.936，低可靠比例约 0.01%。原图同一位置是白色衣物与树影的交界，高响应沿衣物边缘分布，支持这一区域存在局部编辑。PROBE 0.7219 高于阈值，支持整图 AI-generated，这是整图来源的正向证据。但原图可见真实树皮纹理、草地、水面、晾衣绳和多件衣物褶皱，透视与光影连续，没有整帧生成的重复结构；已确认异常只在右侧白色衣物，PROBE 是整图分数，无法区分整帧生成与真实照片中的局部合成插入，高分可能来自该局部内容。整图来源仍 Uncertain。局部 Tampered 只覆盖右侧白色衣物，其余画面是否编辑仍不确定；总体因局部篡改判 Fake。
</reasoning>
<verdict>
{"verdict": "Fake", "whole_image_generation": "Uncertain", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [300, 760, 935, 910], "reason": "TruFor 高响应（0.9995，高响应面积约 9.10%，可靠性均值约 0.936）集中在右侧白色衣物下缘，原图该处是衣物与树影交界；支持该区域局部编辑。", "evidence": ["E-376c1fea8e"]}], "certainty": "High", "primary_evidence": ["trufor_expert", "probe_dino_expert"], "report": "PROBE 0.7219 高于阈值，支持整图 AI-generated；原图树皮、草地、水面和衣物褶皱自然连续，已确认异常只在右侧白色衣物，PROBE 无法区分整帧生成与局部合成插入，整图 Uncertain；局部 Tampered，其余区域仍不确定，总体 Fake。"}
</verdict>
```

> 修订点：PROBE 0.7219 明确写成支持整图 AI-generated 的正向证据；因原图树皮、草地、水面和衣物褶皱具体连续，且已确认异常只在右侧白色衣物，保留整图 Uncertain，写明 PROBE 无法区分整帧生成与局部合成插入；局部 Tampered。
