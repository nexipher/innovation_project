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
PROBE 0.9988 是未校准的整图判别原始分，不定位；不能单独用它写成整图 AI-generated。TruFor 局部分数为 0.8647，异常图高响应面积约 3.23%，但初始请求框 [40,40,300,235] 只落在牌组左上方小片区域，覆盖不了整块牌组；整图可靠性均值约 0.938，低可靠比例约 1.11%。PIM 复核同区域的高响应面积约 38.89%、峰值 0.996，热区覆盖整块标志组（圆形箭头牌、菱形牌和空白横牌），原图该处是牌面与天空/立柱的交界。两种局部证据在同一牌组区域重合，足以确认该牌组区域存在编辑；但不能把整张图写成局部拼接图，空白横牌的具体来源及其余区域仍不确定。整图来源因 PROBE 高分缺少独立复核、且局部编辑可能抬升该分数，保持 Uncertain；总体 Fake。
</reasoning>
<verdict>
{"verdict": "Fake", "whole_image_generation": "Uncertain", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [91, 141, 821, 961], "reason": "TruFor 高响应落在圆形箭头牌（面积约 3.23%）；PIM 高响应面积约 38.89%、峰值 0.996，热区覆盖整块标志组；原图牌面与天空/立柱边界对齐，支持该牌组区域局部编辑，但不把整图视为拼接。", "evidence": ["E-59e1a3ec92", "E-0952cd6326"]}], "certainty": "Medium", "primary_evidence": ["trufor_expert", "pim_expert", "probe_dino_expert"], "report": "TruFor 在圆形箭头牌有高响应，PIM 同区热图覆盖整块标志组；局部证据只确认牌组区域被编辑，空白横牌具体来源和其余画面仍不确定。PROBE 0.9988 是未校准整图判别分，不能据此写成整图 AI-generated；整图 Uncertain，总体 Fake。"}
</verdict>
```

> 修订点：去掉“整张图是局部拼接图”的旧先验；用 TruFor 的箭头牌高响应和 PIM 的整块牌组热区确认牌组区域，不把空白横牌的具体来源写成已证事实。原 bbox 只落在牌组左上方小片区域，已按 PIM 高响应区改为 [91,141,821,961]。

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
TruFor 局部分数为 0.9995，异常图高响应面积约 9.10%，峰值落在右侧白色衣物下缘；整图可靠性均值约 0.936，低可靠比例约 0.01%。原图同一位置是白色衣物与树影的交界，高响应沿衣物边缘分布，支持这一区域存在局部编辑。PROBE 0.7219 高于阈值，但它是未校准的整图判别原始分、不定位；本图已由局部证据确认区域编辑，PROBE 高分也可能由该局部编辑抬升，不能单独归因为整图生成，所以整图来源保持 Uncertain。局部 Tampered 只覆盖右侧白色衣物，其余画面是否编辑仍不确定；总体因局部篡改判 Fake。
</reasoning>
<verdict>
{"verdict": "Fake", "whole_image_generation": "Uncertain", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [300, 760, 935, 910], "reason": "TruFor 高响应（0.9995，高响应面积约 9.10%，可靠性均值约 0.936）集中在右侧白色衣物下缘，原图该处是衣物与树影交界；支持该区域局部编辑。", "evidence": ["E-376c1fea8e"]}], "certainty": "High", "primary_evidence": ["trufor_expert", "probe_dino_expert"], "report": "TruFor 高响应局限在右侧白色衣物且同区可靠性高，支持该区域局部篡改；PROBE 0.7219 是未校准整图判别分，无法把高分单独归因于整图生成，整图 Uncertain；其余区域仍不确定，总体 Fake。"}
</verdict>
```

> 修订点：局部只确认右侧白色衣物；PROBE 0.7219 按未校准整图判别分处理，弃权理由写明“局部编辑可能抬升该分数”，不再写笼统的“没有独立支撑”。
