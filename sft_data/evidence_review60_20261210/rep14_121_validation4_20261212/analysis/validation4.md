# §14.121 four-sample validation

| sample | final | validation | checks | report |
|---|---|---|---|---|
| `columbia__canonxt_kodakdcs330_sub_11__edited` | Uncertain/Uncertain | pass | 6:pass | 工具状态：已测量 probe(E-fdb3c3be3c)、trufor(E-25eead93e2)；失败 无；未调用 pim。 图像整体真伪已测，局部编辑调查已测。TruFor 在 [264, 692, 630, 973] 区域检测到极强异常信号，但该区域原图内容为模糊书架背景，无任何可解释的局部编辑结构，异常响应无法被原图内容解释，因此无法确认是否存在局部编辑，局部调查结果为 Uncertain。PROBE 测得整图 AI 生成类预测概率 0.0008（方向：Real），该低分大幅减弱整图 AI 生成嫌疑，但不排 |
| `columbia__canong3_kodakdcs330_sub_18__edited` | Fake/Tampered | pass | 2:pass | 工具状态：已测量 trufor(E-c74fd226b4)；失败 无；未调用 probe、pim。 图像存在局部篡改，主要嫌疑区域为植物与背景的拼接处（bbox [637, 120, 1000, 1000]），该区域存在明显的边缘不连续和拼接痕迹，与 TruFor 的高响应区域高度吻合。TruFor 工具返回的局部篡改检测分数为 0.9978，远高于其诊断阈值 0.5，表明图像存在局部篡改。因此，图像整体为 Fake。 |
| `columbia__canong3_kodakdcs330_sub_04__edited` | Fake/Tampered | pass | 2:pass | 工具状态：已测量 trufor(E-d6224b9431)；失败 无；未调用 probe、pim。 图像左上角孔洞区域存在局部编辑嫌疑，TruFor 工具检测分数 0.9976，高响应区域覆盖孔洞及内部物体，与原图异常吻合，支持局部内容被替换或添加。因此，图像整体判定为 Fake。 |
| `eb_gen_016_letter_style_real__edited` | Fake/Tampered | pass | 4:pass | 工具状态：已测量 probe(E-584c4c3e1c)、trufor(E-17b515705d)；失败 无；未调用 pim。 PROBE 工具返回原始分数 0.2503，位于较低区间，方向为 Real，但该分数仅减弱整图 AI 生成的怀疑，不支持整体 Fake，且不能排除局部编辑。TruFor 工具返回局部篡改检测分数 0.7992（高于诊断阈值），并在图像中多个区域（c1、c2、c3）检测到高响应异常，其中 c1 区域（[332, 719, 562, 1000]）响应最强（0.765），同区可靠性为中等（0.5 |

## Notes

- 18/04/016 are Fake/Tampered. 04 adopts the strong TruFor candidate without PIM review.
- 11 is Uncertain/Uncertain: TruFor 0.999988 / candidate response .993 / reliability .988 is downgraded to Uncertain before a local-T verdict is submitted; no validation conflict existed to correct.

## Raw final output for 11

```
<reasoning>
TruFor 在 [264, 692, 630, 973] 区域检测到极强局部篡改信号（anomaly_score=0.999988，响应强度 0.993，可靠性 0.988），但该区域原图内容为模糊书架背景，无任何可解释的局部编辑结构，异常响应无法被原图内容解释，因此无法确认是否存在局部编辑，局部调查结果为 Uncertain。PROBE 测得整图 AI 生成类预测概率 0.0008（方向：Real），该低分大幅减弱整图 AI 生成嫌疑，但不排斥局部编辑。由于局部调查结果为 Uncertain，且 PROBE 低分仅减弱 AI 生成嫌疑，不支持整体为 Real 或 Fake，整体真伪判定为 Uncertain。整图真伪已测，局部编辑调查已测，证据已完备，无需补测。
</reasoning>
<verdict>{"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Low", "primary_evidence": ["E-25eead93e2", "E-fdb3c3be3c"], "synthesis": "图像整体真伪已测，局部编辑调查已测。TruFor 在 [264, 692, 630, 973] 区域检测到极强异常信号（anomaly_score=0.999988，响应强度 0.993，可靠性 0.988），但该区域原图内容为模糊书架背景，无任何可解释的局部编辑结构，异常响应无法被原图内容解释，因此无法确认是否存在局部编辑，局部调查结果为 Uncertain。PROBE 测得整图 AI 生成类预测概率 0.0008（方向：Real），该低分大幅减弱整图 AI 生成嫌疑，但不排斥局部编辑。由于局部调查结果为 Uncertain，且 PROBE 低分仅减弱 AI 生成嫌疑，不支持整体为 Real 或 Fake，整体真伪判定为 Uncertain。", "report": "图像整体真伪已测，局部编辑调查已测。TruFor 在 [264, 692, 630, 973] 区域检测到极强异常信号，但该区域原图内容为模糊书架背景，无任何可解释的局部编辑结构，异常响应无法被原图内容解释，因此无法确认是否存在局部编辑，局部调查结果为 Uncertain。PROBE 测得整图 AI 生成类预测概率 0.0008（方向：Real），该低分大幅减弱整图 AI 生成嫌疑，但不排斥局部编辑。由于局部调查结果为 Uncertain，且 PROBE 低分仅减弱 AI 生成嫌疑，不支持整体为 Real 或 Fake，整体真伪判定为 Uncertain。"}</verdict>
```

## LAST CHECK off regression for 11

`columbia__canonxt_kodakdcs330_sub_11__edited` with LAST CHECK omitted:
final **Real/Not tampered**, validation status `pass`, TruFor 0.999988 / response .993 /
reliability .988. The model downgrades local to Not tampered and overall to Real
without ever submitting local Tampered; the final gate sees no conflict. Raw
output is in `rep14_121_validation4_nolastcheck_20261212/analysis/report.md`.
