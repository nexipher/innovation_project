# Local-T / overall-non-Fake checks

## columbia__canonxt_kodakdcs330_sub_11__edited

- truth: Fake/Tampered
- final: Uncertain/Tampered
- final conflict: True
- checks: [{"turn": 2, "mode": "deep", "kind": "closure_review", "candidate_verdict": "Uncertain", "issues": ["local_tampered_overall_not_fake", "missing_evidence"], "evidence": [{"code": "local_tampered_overall_not_fake", "phrase": "local_manipulation=Tampered"}, {"code": "missing_evidence", "tools": ["probe", "PROBE"], "phrase": "由于未调用 probe 工具，无法判断整图真伪"}], "after_check": "called", "called_tool": "probe"}, {"turn": 4, "mode": "deep", "kind": "closure_review", "candidate_verdict": "Uncertain", "issues": ["local_tampered_overall_not_fake"], "evidence": [{"code": "local_tampered_overall_not_fake", "phrase": "local_manipulation=Tampered"}], "after_check": "concluded_without_new_measurement"}]
- report: 工具状态：已测量 probe(E-fdb3c3be3c)、trufor(E-25eead93e2)；失败 无；未调用 pim。 图像局部区域 [264, 692, 630, 973] 存在极强的局部篡改信号（TruFor anomaly_score=0.999988，响应强度 0.993，可靠性 0.988），该区域原图内容为书架和书籍，与异常响应位置完全吻合，支持局部 Tampered。但整图真伪为 Real（probe aigi_discriminator_score=0.0008），局部 Tampered 时总体 verdict 必须为 Fake，两者矛盾，故整体结论为 Uncertain。TruFor 和 probe 均已测，其测量结果可靠，但局部与整体结论矛盾，故无法确定整体为 Fake。
- trace: `sft_data/evidence_review60_20261210/full60_rep14_115_20261212/traces/forensic_sft_session_20261212_113504_canonxt_kodakdcs330_sub_11__spliced.json`

## columbia__canong3_kodakdcs330_sub_18__edited

- truth: Fake/Tampered
- final: Real/Tampered
- final conflict: True
- checks: [{"turn": 3, "mode": "deep", "kind": "closure_review", "candidate_verdict": "Real", "issues": ["local_tampered_overall_not_fake"], "evidence": [{"code": "local_tampered_overall_not_fake", "phrase": "local_manipulation=Tampered"}], "after_check": "concluded_without_new_measurement"}]
- report: 工具状态：已测量 probe(E-8901fb1a2d)、trufor(E-c74fd226b4)；失败 无；未调用 pim。 图像整体为真实拍摄，但局部存在编辑痕迹，主要集中在图像下半部分的绿植区域，该区域与书页和键盘的过渡区域存在不自然拼接，疑似后期合成或替换。整体真伪为 Real，局部编辑为 Tampered。
- trace: `sft_data/evidence_review60_20261210/full60_rep14_115_20261212/traces/forensic_sft_session_20261212_113748_canong3_kodakdcs330_sub_18__spliced.json`

## columbia__canong3_kodakdcs330_sub_04__edited

- truth: Fake/Tampered
- final: Uncertain/Uncertain
- final conflict: False
- checks: [{"turn": 2, "mode": "deep", "kind": "closure_review", "candidate_verdict": "Uncertain", "issues": ["local_tampered_overall_not_fake", "missing_evidence"], "evidence": [{"code": "local_tampered_overall_not_fake", "phrase": "local_manipulation=Tampered"}, {"code": "missing_evidence", "tools": ["probe", "trufor", "PROBE"], "phrase": "该证据支持局部编辑嫌疑，但未测量整图真伪（probe）和另一局部专家（trufor）复核，无法确认是否为AI生成或整体伪造"}], "after_check": "called", "called_tool": "probe"}]
- report: 工具状态：已测量 probe(E-13e18eaa70)、trufor(E-d6224b9431)、pim(E-1b40afb032)；失败 无；未调用 无。 图像局部区域 [0, 0, 620, 539] 存在高响应异常（PIM mean_response=0.953），与原图中圆形孔洞及其内部物体（胶带座和黄色小鸭）完全重合；原图中孔洞边缘过于平滑、与周围墙面纹理不连续，且内部物体与孔洞透视关系不自然，与异常热图响应区域高度吻合，支持局部编辑嫌疑。但整图真伪已测（probe），其原始分数为 0.00021（方向：Real），远低于 0.5 阈值，大幅减弱整图 AI 生成嫌疑，但不否定局部编辑。由于局部 Tampered 时总体 verdict 必须为 Fake，而当前整图真伪为 Real，因此局部 Tampered 与整体 Real 无法共存，必须重新评估局部结论。但当前TruFor 已测量 复核，无法确认局部编辑是否真实存在，故整体结论仍为 Uncertain。
- trace: `sft_data/evidence_review60_20261210/full60_rep14_115_20261212/traces/forensic_sft_session_20261212_113925_canong3_kodakdcs330_sub_04__spliced.json`

## eb_gen_016_letter_style_real__edited

- truth: Fake/Tampered
- final: Uncertain/Tampered
- final conflict: True
- checks: [{"turn": 4, "mode": "deep", "kind": "closure_review", "candidate_verdict": "Uncertain", "issues": ["local_tampered_overall_not_fake"], "evidence": [{"code": "local_tampered_overall_not_fake", "phrase": "local_manipulation=Tampered"}], "after_check": "concluded_without_new_measurement"}]
- report: 工具状态：已测量 probe(E-584c4c3e1c)、trufor(E-17b515705d)；失败 无；未调用 pim。 图像整体AI生成概率低（0.2503），倾向真实，但不排除局部编辑。TruFor 在向日葵及字母“ra”附近区域检测到高异常响应（0.765），同区可靠性中等（0.507），与原图中颜色过饱和、边缘不自然、字母与砖墙结合处不协调的视觉异常吻合，支持局部编辑。整体结论为Uncertain，局部状态为Tampered。
- trace: `sft_data/evidence_review60_20261210/full60_rep14_115_20261212/traces/forensic_sft_session_20261212_115359_eb_gen_016_letter_style_real__edited.json`

