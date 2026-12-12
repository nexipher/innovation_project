# PIM first cases

## columbia__canonxt_kodakdcs330_sub_19__edited

- truth: Fake/Tampered
- order: pim
- final: Fake/Tampered
- TruFor candidate: null
- PIM candidate: {"iou": 0.9829, "bbox": [454, 711, 766, 1000], "mean_response": 0.963823, "reliability": null, "candidate_id": "c1"}
- PIM peak/fraction: 0.9960784316062927/0.06953373661747685
- final IoU: 0.9829
- report: 工具状态：已测量 pim(E-7b08a7147b)；失败 无；未调用 probe、trufor。 图像右下角存在局部编辑嫌疑，PIM 异常热图显示该区域响应极强，与原图中疑似后期添加的绿色叶片位置吻合，且该叶片边缘与背景不连贯，符合局部编辑特征。因此，图像整体判定为 Fake，局部编辑已确认。未调用 trufor 是因为 PIM 证据已足够支持局部 Tampered，且该区域异常响应明确，无需复核。
- trace: `sft_data/evidence_review60_20261210/full60_rep14_115_20261212/traces/forensic_sft_session_20261212_113223_canonxt_kodakdcs330_sub_19__spliced.json`

## columbia__canong3_kodakdcs330_sub_04__edited

- truth: Fake/Tampered
- order: pim→probe→trufor
- final: Uncertain/Uncertain
- TruFor candidate: {"iou": 0.9785, "bbox": [0, 0, 620, 539], "mean_response": 0.989166, "reliability": 0.922708, "candidate_id": "c1"}
- PIM candidate: {"iou": 0.9785, "bbox": [0, 0, 620, 539], "mean_response": 0.952931, "reliability": null, "candidate_id": "c1"}
- PIM peak/fraction: 0.9960784316062927/0.27844112229519785
- final IoU: 0.9785
- report: 工具状态：已测量 probe(E-13e18eaa70)、trufor(E-d6224b9431)、pim(E-1b40afb032)；失败 无；未调用 无。 图像局部区域 [0, 0, 620, 539] 存在高响应异常（PIM mean_response=0.953），与原图中圆形孔洞及其内部物体（胶带座和黄色小鸭）完全重合；原图中孔洞边缘过于平滑、与周围墙面纹理不连续，且内部物体与孔洞透视关系不自然，与异常热图响应区域高度吻合，支持局部编辑嫌疑。但整图真伪已测（probe），其原始分数为 0.00021（方向：Real），远低于 0.5 阈值，大幅减弱整图 AI 生成嫌疑，但不否定局部编辑。由于局部 Tampered 时总体 verdict 必须为 Fake，而当前整图真伪为 Real，因此局部 Tampered 与整体 Real 无法共存，必须重新评估局部结论。但当前TruFor 已测量 复核，无法确认局部编辑是否真实存在，故整体结论仍为 Uncertain。
- trace: `sft_data/evidence_review60_20261210/full60_rep14_115_20261212/traces/forensic_sft_session_20261212_113925_canong3_kodakdcs330_sub_04__spliced.json`

