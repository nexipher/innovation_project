# 证据仍有歧义 / 补测与直接结案（ambiguous）

图片均为该条轨迹实际专家返回的 artifact；目标答复取自 `candidates.json` 的修订目标。

## `autosplice__60430__1__q95`

- 来源轨迹：`sft_data/sft_deep_local_20261202/coverage_contrast/traces/forensic_sft_session_20261202_145424_60430_1.json`
- 待检图：`dataset/AutoSplice_q95/Forged_JPEG100/60430_1.jpg`
- 原始来源真值：`Real`；新总体真值：`Fake`；局部真值：`Tampered`
- 目标动作：`call_pim`；目标来源：`revised_real_trace_call`
- 控制器整图字段：—（目标为 call PIM，尚无最终 verdict）
- evidence: {"trufor": {"score": 0.836078, "bbox": [466, 0, 997, 984], "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": 0.9987573623657227, "peak_normalized_1000": [792, 608], "high_response_fraction": 0.036692301432291664, "confidence_mean": 0.9106852621208267, "low_confidence_fraction": 0.0184326171875}, "pim": {"score": null, "bbox": [125, 435, 1000, 1000], "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": 0.9960784316062927, "peak_normalized_1000": [753, 543], "high_response_fraction": 0.134521484375, "confidence_mean": null, "low_confidence_fraction": null}}

### 图像

| 原图 | TruFor 异常图 | TruFor 可靠性图 | PIM 异常图 |
|---|---|---|---|
| ![autosplice__60430__1__q95 original](../audit_assets/60430/original.jpg) | ![autosplice__60430__1__q95 trufor anomaly](../audit_assets/60430/trufor_anomaly.png) | ![autosplice__60430__1__q95 trufor confidence](../audit_assets/60430/trufor_confidence.png) | ![autosplice__60430__1__q95 pim anomaly](../audit_assets/60430/pim_anomaly.png) |

### 修订后目标答复（模型只写总体/局部/依据；整图字段由控制器同步）

```text
<planning>
Suspected Region: [466, 0, 997, 984]
Visual Observation: TruFor 的异常响应主要在右手腕/手表附近，高响应面积约 3.67%，整图可靠性均值约 0.911、低可靠比例约 1.84%；手掌、报纸边缘和前臂没有同等响应。
Suspected Anomalies: 这些未覆盖区域是报纸、手部和人物前臂的边界，会影响局部判断；当前只有 TruFor 已测量，PIM 尚未调用。
Tool Target & Hypothesis: <call_pim></call_pim> —— 补测同一区域热图，核对手腕响应是否延伸到报纸/手部边界。
</planning>
<call_pim></call_pim>
```

> 真实补测控制：TruFor 只在右手腕/手表附近有高响应，手掌、报纸边缘和前臂未覆盖；目标轮只引用已收到的 TruFor token，PIM 当时仍可调用。

## `autosplice__55749__0__q95`

- 来源轨迹：`sft_data/sft_deep_local_20261202/coverage_contrast/traces/forensic_sft_session_20261202_145425_55749_0.json`
- 待检图：`dataset/AutoSplice_q95/Forged_JPEG100/55749_0.jpg`
- 原始来源真值：`Real`；新总体真值：`Fake`；局部真值：`Tampered`
- 目标动作：`verdict`；目标来源：`real_trace_direct_close`
- 控制器整图字段：`Fake`（= 新总体 verdict）
- evidence: {"trufor": {"score": 0.971251, "bbox": [406, 105, 859, 988], "mean_response": null, "reliability": null, "candidate_count": 0, "anomaly_peak": 0.997547447681427, "peak_normalized_1000": [290, 702], "high_response_fraction": 0.24788411458333334, "confidence_mean": 0.9112094355926578, "low_confidence_fraction": 0.0007222493489583334}}

### 图像

| 原图 | TruFor 异常图 | TruFor 可靠性图 | PIM 异常图 |
|---|---|---|---|
| ![autosplice__55749__0__q95 original](../audit_assets/55749/original.jpg) | ![autosplice__55749__0__q95 trufor anomaly](../audit_assets/55749/trufor_anomaly.png) | ![autosplice__55749__0__q95 trufor confidence](../audit_assets/55749/trufor_confidence.png) | — |

### 修订后目标答复（模型只写总体/局部/依据；整图字段由控制器同步）

```text
<reasoning>
TruFor 的局部分数为 0.971251，高于阈值；高响应区域与物体轮廓、蛇身接触位置对得上。未覆盖的主要是物体边缘和低响应过渡带，没有形成独立疑点，原图内容和可靠性图已经足以支持局部 Tampered；PIM 未调用，因为它只返回异常图，不会补出更强的覆盖判据。 PROBE 未测量；局部 TruFor 高响应和原图蛇身/黄色物体交界支持 Tampered，总体 Fake。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [406, 105, 859, 988], "reason": "TruFor 高响应集中在蛇身与黄色物体交界附近，可靠性高，高响应与物体轮廓/蛇身接触位置对齐。", "evidence": ["E-0a57b47f6d"]}], "certainty": "High", "primary_evidence": ["trufor"], "synthesis": "TruFor 高响应集中在蛇身与黄色物体交界附近且可靠性高，原图物体边界/蛇身关系与热图对齐，证据足以确认局部 Tampered；PIM 不会提供可靠性图或更强判据，故不调用。 PROBE 未测量；局部 TruFor 高响应和原图蛇身/黄色物体交界支持 Tampered，总体 Fake。", "report": "PROBE 未测量；局部 TruFor 高响应和原图蛇身/黄色物体交界支持 Tampered，总体 Fake。"}
</verdict>
```

> 直接结案控制：原拟写 PIM 调用被撤销，因为该轮 TruFor 已经给出 0.9713、高响应面积约 24.8%、可靠性均值约 0.911；原拟写理由反而说覆盖/可靠性不足，与已收到证据相反。这里使用同一真实轨迹的 final 直接结案目标。

> 原拟写调用（已撤销，仅审核）：
>
> ```text
> <planning>
> Suspected Region: [406, 105, 859, 988]
> Visual Observation: 目前只有局部专家返回的高响应候选，热区覆盖与内容边界仍需同区第二证据核对。
> Suspected Anomalies: TruFor 在 [406, 105, 859, 988] 的 mean_response=None，reliability=None；当前覆盖/可靠性不足以单独支持 Tampered，也不能据此排除编辑。
> Tool Target & Hypothesis: <call_pim></call_pim> —— 请 PIM 对同一区域补一次热图证据，用于判断该响应是内容边界还是局部编辑。
> </planning>
> <call_pim></call_pim>
> ```
