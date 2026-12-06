# 具体同区反证（counter）

图片均为该条轨迹实际专家返回的 artifact；目标答复取自 `candidates.json` 的修订目标。

## `autosplice__67006__authentic__q95`

- 来源轨迹：`sft_data/sft_candidates_20261127/traces/forensic_sft_session_20261128_112155_67006.json`
- 待检图：`dataset/AutoSplice_q95/Authentic/67006.jpg`
- 原始来源真值：`Real`；新总体真值：`Real`；局部真值：`Not tampered`
- 目标动作：`verdict`；目标来源：`revised_real_trace_target`
- 控制器整图字段：`Uncertain`（= 新总体 verdict）
- evidence: {"probe": {"score": 0.552667, "bbox": [250, 360, 415, 570], "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": null, "peak_normalized_1000": null, "high_response_fraction": null, "confidence_mean": null, "low_confidence_fraction": null}, "trufor": {"score": 0.428067, "bbox": [250, 360, 415, 570], "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": 0.8121504187583923, "peak_normalized_1000": [279, 447], "high_response_fraction": 0.015117291114058356, "confidence_mean": 0.9354195222264744, "low_confidence_fraction": 0.0}}

### 图像

| 原图 | TruFor 异常图 | TruFor 可靠性图 | PIM 异常图 |
|---|---|---|---|
| ![autosplice__67006__authentic__q95 original](../audit_assets/67006/original.jpg) | ![autosplice__67006__authentic__q95 trufor anomaly](../audit_assets/67006/trufor_anomaly.png) | ![autosplice__67006__authentic__q95 trufor confidence](../audit_assets/67006/trufor_confidence.png) | — |

### 修订后目标答复（模型只写总体/局部/依据；整图字段由控制器同步）

```text
<reasoning>
TruFor 局部分数为 0.4281，低于阈值；原图同一位置是金属眼镜框、镜片边缘、眉骨和帽檐下方阴影，这些都是真实肖像的细结构；局部响应可由此解释，没有内容替换边界。原图还可见老照片的相纸纹理、皮肤/帽檐细节和灰色背景，这些具体视觉反证与边界高分冲突。局部按 Not tampered；总体 Uncertain，certainty 为 null。 PROBE 0.5527 仅略高于阈值，支持总体 Fake 但力度有限；老照片相纸、帽檐、眼镜和皮肤细节自然，局部 Not tampered，总体 Uncertain。
</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": null, "primary_evidence": ["trufor_expert", "probe_dino_expert"], "report": "PROBE 0.5527 仅略高于阈值，支持总体 Fake 但力度有限；老照片相纸、帽檐、眼镜和皮肤细节自然，局部 Not tampered，总体 Uncertain。", "synthesis": "原图老照片的相纸纹理、帽檐/眼镜/皮肤和灰色背景自然，TruFor 局部响应可由眼镜框/帽檐阴影解释，局部 Not tampered； PROBE 0.5527 仅略高于阈值，支持总体 Fake 但力度有限；老照片相纸、帽檐、眼镜和皮肤细节自然，局部 Not tampered，总体 Uncertain。"}
</verdict>
```

> 替换图：原先的孔雀图 SD14/084_sdv4_00020 已移除。67006 是 AutoSplice Authentic 真值、train split；TruFor 峰值 0.812 落在眼镜框/镜片边缘和帽檐阴影，和真实肖像细结构对齐，局部 Not tampered；不是编辑边界。

## `autosplice__65547__authentic__q95`

- 来源轨迹：`sft_data/sft_candidates_20261127/traces/forensic_sft_session_20261128_112153_65547.json`
- 待检图：`dataset/AutoSplice_q95/Authentic/65547.jpg`
- 原始来源真值：`Real`；新总体真值：`Real`；局部真值：`Not tampered`
- 目标动作：`verdict`；目标来源：`revised_real_trace_target`
- 控制器整图字段：`Uncertain`（= 新总体 verdict）
- evidence: {"trufor": {"score": 0.897234, "bbox": [473, 323, 1000, 1000], "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": 0.990871250629425, "peak_normalized_1000": [914, 535], "high_response_fraction": 0.178192138671875, "confidence_mean": 0.7955948677326887, "low_confidence_fraction": 0.0052490234375}, "probe": {"score": 0.037187, "bbox": [470, 320, 1000, 1000], "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": null, "peak_normalized_1000": null, "high_response_fraction": null, "confidence_mean": null, "low_confidence_fraction": null}}

### 图像

| 原图 | TruFor 异常图 | TruFor 可靠性图 | PIM 异常图 |
|---|---|---|---|
| ![autosplice__65547__authentic__q95 original](../audit_assets/65547/original.jpg) | ![autosplice__65547__authentic__q95 trufor anomaly](../audit_assets/65547/trufor_anomaly.png) | ![autosplice__65547__authentic__q95 trufor confidence](../audit_assets/65547/trufor_confidence.png) | — |

### 修订后目标答复（模型只写总体/局部/依据；整图字段由控制器同步）

```text
<reasoning>
TruFor 局部分数为 0.8972，异常图高响应面积约 17.82%，峰值落在肩部/衣领；原图同一位置是衣物褶皱、肩线与墙面背景的交界，高响应可以落在这些真实结构上，但可靠性只算中等，且没有清楚的内容替换边界。局部保留 Uncertain，总体 Uncertain，certainty 为 null。 PROBE 0.0372 低于阈值，支持总体 Real；但局部肩部/衣领证据仍不确定，总体 Uncertain。
</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [{"bbox": [470, 320, 1000, 1000], "reason": "TruFor 高响应（0.8972，面积约 17.82%，可靠性均值约 0.796）在肩部/衣领，原图该处是衣物褶皱、肩线与墙面交界；缺少内容层面的替换边界。", "evidence": ["E-6303837ef8"]}], "certainty": null, "primary_evidence": ["trufor_expert", "probe_dino_expert"], "report": "PROBE 0.0372 低于阈值，支持总体 Real；但局部肩部/衣领证据仍不确定，总体 Uncertain。", "synthesis": "TruFor 在肩部/衣领的高响应（面积约 17.82%，可靠性均值约 0.796）只能算候选，原图该处是衣物褶皱和墙面交界，缺少内容替换证据，局部 Uncertain；总体 Uncertain。 PROBE 0.0372 低于阈值，支持总体 Real；但局部肩部/衣领证据仍不确定，总体 Uncertain。"}
</verdict>
```

> 第二张反证：TruFor 0.8972 的肩部/衣领高响应可落到衣物褶皱和墙面交界，但可靠性只算中等、没有内容替换边界，因此局部保留 Uncertain，而不是硬写 Not。
