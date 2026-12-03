# 同区证据引用核对：d09a466 vs 本轮（3 图）

## 配置

- 基线：`d09a466` 的 branch trace；本轮：当前分支同区引用核对代码。
- Base Qwen3-VL-8B-Instruct，non-thinking，PROBE/TruFor/PIM；FIRST LOOK=false，LAST CHECK=true，aligned_pim，同一专家缓存。
- 三图：AS39406 authentic、AS39406_0 edited、Columbia canonxt_sub_02。
- 掩码只用于离线 IoU。

## 逐图

| 样本 | 真值 local | d09a466 | 本轮 | 核对 | 最终 bbox |
|---|---|---|---|---|---|
| AS 39406 authentic | Not tampered | Real/Tampered/Fake | Real/Tampered/Fake | pass_after_correction | [[145, 861, 523, 1000]] |
| AS 39406_0 edited | Tampered | Real/Tampered/Fake | Real/Tampered/Fake | pass | [[422, 334, 738, 676]] |
| COL canonxt_sub_02 | Tampered | Real/Tampered/Fake | Uncertain/Tampered/Fake | pass | [[511, 330, 1000, 1000]] |

## 逐图详情

### AS 39406 authentic
- 真值 local：Not tampered
- d09a466：Real/Tampered/Fake；bbox=[[145, 861, 523, 1000]]；calls=['probe', 'trufor', 'pim']；cited=['E-10faf21263', 'E-3428de1e01', 'E-941550c35a']
- 本轮：Real/Tampered/Fake；bbox=[[145, 861, 523, 1000]]；IoU=[None]；calls=['probe', 'trufor', 'pim']；cited=['E-10faf21263', 'E-941550c35a']
- 同区核对：status=pass_after_correction；findings=[{"kind": "same_region_citation", "severity": "defect", "candidate_id": "c1", "bbox": [145, 861, 523, 1000], "sentence": "<reasoning>。TruFor 在 c1 区域（[145, 861, 523, 1000]）检测到高异常响应（mean_response=0.732703）且可靠性中等（0.569957），PIM 在该区域的高响应区域（[23, 874, 473, 941]）与 TruFor 的响应区域有重叠，且 PIM 的响应峰值为 0.6314，表明该区域存在局部编辑嫌疑。虽然 PIM 未提供可靠性图，但 TruFor 的可靠性已足够支持该区域的编辑判断", "why": "c1 [145, 861, 523, 1000] 只有 TruFor 来源（E-941550c35a）；PIM 的实际热区在 c3 [51, 874, 148, 928]（E-3428de1e01），与 c1 的候选框无实际交集（overlap 为空/0）。两位都已调用或 PIM 在请求框内有响应，不能代替热区交集。", "cited_evidence_ids": ["E-10faf21263", "E-3428de1e01", "E-941550c35a"], "trufor_bbox": [145, 861, 523, 1000], "trufor_evidence_id": "E-941550c35a", "pim_bbox": [51, 874, 148, 928], "pim_evidence_id": "E-3428de1e01", "overlap": null}]
- 纠正提示：[System: 同区证据引用核对：你的结论把两位局部专家写成同一区域的一致支持，但候选证据不支持这个引用。
- c1 [145, 861, 523, 1000] 只有 TruFor 来源（E-941550c35a）；PIM 的实际热区在 c3 [51, 874, 148, 928]（E-3428de1e01），与 c1 的候选框无实际交集（overlap 为空/0）。两位都已调用或 PIM 在请求框内有响应，不能代替热区交集。
请分别说明 TruFor 和 PIM 各自在哪一区域测到了什么；只有实际热区交集才能写成同区一致支持。单专家证据仍可独立支持结案，不要把另一位专家的不同热区借给该候选。请重新输出最终 verdict；不要再调用专家；最终标签由你决定。]
- evidence_check status：pass_after_correction

### AS 39406_0 edited
- 真值 local：Tampered
- d09a466：Real/Tampered/Fake；bbox=[[422, 334, 738, 676]]；calls=['probe', 'trufor', 'pim']；cited=['E-40387e0b82', 'E-d6224b9431']
- 本轮：Real/Tampered/Fake；bbox=[[422, 334, 738, 676]]；IoU=[0.659]；calls=['probe', 'trufor', 'pim']；cited=['E-40387e0b82', 'E-b29c2e4798', 'E-d6224b9431']
- 同区核对：status=pass；findings=[]
- evidence_check status：pass

### COL canonxt_sub_02
- 真值 local：Tampered
- d09a466：Real/Tampered/Fake；bbox=[[511, 330, 1000, 1000]]；calls=['trufor', 'probe']；cited=['E-12f5a9e0d3', 'E-57b13f533b']
- 本轮：Uncertain/Tampered/Fake；bbox=[[511, 330, 1000, 1000]]；IoU=[0.998]；calls=['trufor']；cited=['E-57b13f533b']
- 同区核对：status=pass；findings=[]
- evidence_check status：pass

## 说明

- 核对只在结论明确声称两位专家同区一致并共同支持 Tampered 时触发。
- 单专家支持、或分别说明两位专家不同热区时，不触发。
- 纠正复用证据账本的一次机会；不新增 LAST CHECK，最终标签由模型决定。
