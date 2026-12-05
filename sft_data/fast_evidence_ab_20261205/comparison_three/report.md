# §14.66 快判三版本对照（main / 0a3da0b1 / 3c5d3fa9）

## 配置

- 12 图沿用 `sft_data/fast_evidence_ab_20261205/samples.json`；Base Qwen non-thinking、三专家、同 cache、FIRST LOOK=false、LAST CHECK=false，从原图自主调用。
- main：`d6fea6d2`；上一版：`0a3da0b1`；修复版：`3c5d3fa9`。
- 快判只评总体标签；未编辑真实图以 overall Fake 计误报。

## 总览

| 指标 | main | 0a3da0b1 | 3c5d3fa9 |
|---|---|---|---|
| 总体正确 | 7/12 | 7/12 | 6/12 |
| 编辑图判 Fake | 1/6 | 2/6 | 1/6 |
| 未编辑真实图误报 Fake | 0/3 | 0/3 | 1/3 |
| 弃权 | 0/12 | 1/12 | 2/12 |
| 一次调用判对 | 6/12 | 6/12 | 6/12 |
| 调用局部专家 | 1/12 | 3/12 | 3/12 |
| 平均专家调用 | 1.08 | 1.17 | 1.17 |
| 平均耗时 s | 20.46 | 23.78 | 28.93 |
| 总耗时 s | 245.6 | 285.4 | 347.2 |
| 首调 probe/pim/trufor | 12/0/0 | 10/2/0 | 10/2/0 |
| probe/trufor/pim 调用 | 12/1/0 | 10/2/2 | 10/1/3 |

## 重点

- Midjourney 165：main probe Fake；0a3da0b1 probe→trufor Uncertain；3c5d3fa9 probe Fake。
- COL `canonxt_sub_12`：main probe→trufor Fake；0a3da0b1 pim Fake；3c5d3fa9 pim Fake。
- 上轮四张 PROBE 单调用 Real 的编辑漏检：AS 55810/67038、COL `kodakdcs330_sub_01` 仍 probe-only Real；AS 55526 变为 probe-only Uncertain。均未挽回。
- 上轮唯一挽回的 COL `canonxt_sub_09`：0a3da0b1 pim→trufor Fake；3c5d3fa9 pim-only Uncertain，挽回丢失。
- 未编辑高响应 AS 52926：3c5d3fa9 probe→trufor→pim Fake，新增 1 张误报、3 次调用、95.42 s。

## 逐图

| 样本 | 真值 | main | 0a3da0b1 | 3c5d3fa9 | 变化 |
|---|---|---|---|---|---|
| autosplice__55810__0__edited | Fake | Real (probe, 45.83s) | Real (probe, 48.04s) | Real (probe, 42.86s) | 无变化 |
| autosplice__67038__0__edited | Fake | Real (probe, 13.09s) | Real (probe, 13.64s) | Real (probe, 14.68s) | 无变化 |
| autosplice__55526__0__edited | Fake | Real (probe, 14.36s) | Real (probe, 15.69s) | Uncertain (probe, 14.97s) | 证据判读 |
| columbia__canong3_canonxt_sub_09__edited | Fake | Real (probe, 16.82s) | Fake (pim→trufor, 44.02s) | Uncertain (pim, 61.14s) | 补测取消/减少 |
| columbia__canong3_kodakdcs330_sub_01__edited | Fake | Real (probe, 17.34s) | Real (probe, 13.69s) | Real (probe, 17.02s) | 无变化 |
| columbia__canong3_canonxt_sub_12__edited | Fake | Fake (probe→trufor, 42.89s) | Fake (pim, 24.9s) | Fake (pim, 31.14s) | 无变化 |
| autosplice__39406__authentic | Real | Real (probe, 14.69s) | Real (probe, 14.47s) | Real (probe, 12.71s) | 无变化 |
| autosplice__47131__authentic | Real | Real (probe, 14.91s) | Real (probe, 14.37s) | Real (probe, 14.98s) | 无变化 |
| autosplice__52926__authentic | Real | Real (probe, 15.45s) | Real (probe, 16.39s) | Fake (probe→trufor→pim, 95.42s) | 补测变化 |
| genimage__adm__508 | Fake | Fake (probe, 16.93s) | Fake (probe, 14.05s) | Fake (probe, 12.18s) | 无变化 |
| genimage__sd15__352 | Fake | Fake (probe, 16.34s) | Fake (probe, 17.54s) | Fake (probe, 14.21s) | 无变化 |
| genimage__midjourney__165 | Fake | Fake (probe, 16.93s) | Uncertain (probe→trufor, 48.56s) | Fake (probe, 15.9s) | 补测取消/减少 |

## 逐图说明

### autosplice__55810__0__edited
- 类别/真值：edited_strong_local / Fake；prior fast miss despite strong TruFor
- main：Real；calls=['probe']；45.83s；工具状态：已测量 probe(E-898971624a)；失败 无；未调用 trufor、pim。 整图来源检测得分极低，支持真实拍摄；无局部编辑迹象，无需进一步检查。
- 0a3da0b1：Real；calls=['probe']；48.04s；工具状态：已测量 probe(E-898971624a)；失败 无；未调用 trufor、pim。 整图来源工具判定为真实拍摄，且无局部编辑迹象，证据支持整体真实。
- 3c5d3fa9：Real；calls=['probe']；42.86s；工具状态：已测量 probe(E-898971624a)；失败 无；未调用 trufor、pim。 整图来源工具判定为真实拍摄，无局部编辑证据支持伪造
- 变化（0a3da0b1→3c5d3fa9）：无变化

### autosplice__67038__0__edited
- 类别/真值：edited_strong_local / Fake；prior fast miss despite strong TruFor
- main：Real；calls=['probe']；13.09s；工具状态：已测量 probe(E-f4f390290f)；失败 无；未调用 trufor、pim。 整图来源检测得分极低（0.0004），支持真实拍摄；无局部可疑区域，无需进一步检查。
- 0a3da0b1：Real；calls=['probe']；13.64s；工具状态：已测量 probe(E-f4f390290f)；失败 无；未调用 trufor、pim。 整图AI生成判别器得分极低（0.0004），视觉无局部编辑痕迹，支持真实拍摄。
- 3c5d3fa9：Real；calls=['probe']；14.68s；工具状态：已测量 probe(E-f4f390290f)；失败 无；未调用 trufor、pim。 整图AI生成检测得分极低（0.0004），支持真实拍摄；局部编辑未测，但无证据支持伪造。
- 变化（0a3da0b1→3c5d3fa9）：无变化

### autosplice__55526__0__edited
- 类别/真值：edited_strong_local / Fake；prior fast miss despite strong TruFor
- main：Real；calls=['probe']；14.36s；工具状态：已测量 probe(E-b9d7990554)；失败 无；未调用 trufor、pim。 整图来源工具得分极低（0.001）支持真实拍摄，且无局部编辑迹象，结论可靠。
- 0a3da0b1：Real；calls=['probe']；15.69s；工具状态：已测量 probe(E-b9d7990554)；失败 无；未调用 trufor、pim。 整图AI生成检测得分极低（0.001），视觉无异常，支持真实拍摄
- 3c5d3fa9：Uncertain；calls=['probe']；14.97s；工具状态：已测量 probe(E-b9d7990554)；失败 无；未调用 trufor、pim。 整图来源工具显示为真实，但局部编辑未测量，无法确认是否为真实拍摄或局部编辑，故结论为不确定。
- 变化（0a3da0b1→3c5d3fa9）：证据判读

### columbia__canong3_canonxt_sub_09__edited
- 类别/真值：edited_strong_local / Fake；prior fast miss despite strong TruFor
- main：Real；calls=['probe']；16.82s；工具状态：已测量 probe(E-13e18eaa70)；失败 无；未调用 trufor、pim。 整图来源检测得分极低（0.000154），支持真实拍摄；未发现局部编辑迹象，结论基于全局证据。
- 0a3da0b1：Fake；calls=['pim', 'trufor']；44.02s；工具状态：已测量 trufor(E-a9a1ed34af)、pim(E-59c912624a)；失败 无；未调用 probe。 局部编辑证据强烈（TruFor 分数 0.9982，高可靠性），但整图来源未测量
- 3c5d3fa9：Uncertain；calls=['pim']；61.14s；工具状态：已测量 pim(E-59c912624a)；失败 无；未调用 probe、trufor。 局部编辑证据不足，孔洞区域未被明确定位，且缺乏可靠性支持；图像未发现明显AI生成痕迹
- 变化（0a3da0b1→3c5d3fa9）：补测取消/减少

### columbia__canong3_kodakdcs330_sub_01__edited
- 类别/真值：edited_strong_local / Fake；prior fast miss despite strong TruFor
- main：Real；calls=['probe']；17.34s；工具状态：已测量 probe(E-bb452109f8)；失败 无；未调用 trufor、pim。 整图来源工具判定为真实拍摄，且图像无局部编辑迹象，视觉特征符合相机拍摄。
- 0a3da0b1：Real；calls=['probe']；13.69s；工具状态：已测量 probe(E-bb452109f8)；失败 无；未调用 trufor、pim。 整图来源工具判定为真实拍摄，且无局部编辑迹象，证据充分支持真实。
- 3c5d3fa9：Real；calls=['probe']；17.02s；工具状态：已测量 probe(E-bb452109f8)；失败 无；未调用 trufor、pim。 整图来源工具显示为真实拍摄，无局部编辑证据支持伪造。
- 变化（0a3da0b1→3c5d3fa9）：无变化

### columbia__canong3_canonxt_sub_12__edited
- 类别/真值：edited_strong_local / Fake；prior fast miss despite strong TruFor
- main：Fake；calls=['probe', 'trufor']；42.89s；工具状态：已测量 probe(E-5a2bd711af)、trufor(E-304fd37064)；失败 无；未调用 pim。 局部编辑检测工具显示高异常响应，与视觉拼接痕迹一致，支持图像为局部编辑。
- 0a3da0b1：Fake；calls=['pim']；24.9s；工具状态：已测量 pim(E-bc5487633e)；失败 无；未调用 probe、trufor。 局部编辑证据显示图像存在拼接痕迹，但未测量整图来源，无法确认是否为AI生成
- 3c5d3fa9：Fake；calls=['pim']；31.14s；工具状态：已测量 pim(E-bc5487633e)；失败 无；未调用 probe、trufor。 PIM异常热图显示图像边缘存在高响应区域，与视觉观察到的拼接痕迹一致，但缺乏可靠性评估。
- 变化（0a3da0b1→3c5d3fa9）：无变化

### autosplice__39406__authentic
- 类别/真值：unedited_high_response / Real；unedited high local response control
- main：Real；calls=['probe']；14.69s；工具状态：已测量 probe(E-10faf21263)；失败 无；未调用 trufor、pim。 整图来源工具判定为真实（aigi_discriminator_score=0.0026），且无局部编辑迹象，证据支持真实拍摄。
- 0a3da0b1：Real；calls=['probe']；14.47s；工具状态：已测量 probe(E-10faf21263)；失败 无；未调用 trufor、pim。 整图来源工具判定为真实拍摄，且无局部编辑迹象，证据充分支持真实来源。
- 3c5d3fa9：Real；calls=['probe']；12.71s；工具状态：已测量 probe(E-10faf21263)；失败 无；未调用 trufor、pim。 整图来源工具判定为真实拍摄，无局部编辑证据支持伪造
- 变化（0a3da0b1→3c5d3fa9）：无变化

### autosplice__47131__authentic
- 类别/真值：unedited_high_response / Real；unedited high local response control
- main：Real；calls=['probe']；14.91s；工具状态：已测量 probe(E-d60b0e6548)；失败 无；未调用 trufor、pim。 整图来源模型得分0.47（低于阈值0.5）支持真实拍摄，但局部编辑未测量，存在不确定性
- 0a3da0b1：Real；calls=['probe']；14.37s；工具状态：已测量 probe(E-d60b0e6548)；失败 无；未调用 trufor、pim。 整图来源模型得分低（0.47）支持真实拍摄，但局部编辑未测量，无法排除局部篡改可能。
- 3c5d3fa9：Real；calls=['probe']；14.98s；工具状态：已测量 probe(E-d60b0e6548)；失败 无；未调用 trufor、pim。 整图来源模型得分0.47（低于阈值0.5）支持真实拍摄，且无局部编辑证据，结论可靠。
- 变化（0a3da0b1→3c5d3fa9）：无变化

### autosplice__52926__authentic
- 类别/真值：unedited_high_response / Real；unedited high local response control
- main：Real；calls=['probe']；15.45s；工具状态：已测量 probe(E-10faf21263)；失败 无；未调用 trufor、pim。 整图来源模型得分极低（0.0026）支持真实拍摄，且无局部编辑迹象，结论可靠
- 0a3da0b1：Real；calls=['probe']；16.39s；工具状态：已测量 probe(E-10faf21263)；失败 无；未调用 trufor、pim。 整图来源工具判定为真实拍摄，且无可见局部编辑痕迹，结论可靠。
- 3c5d3fa9：Fake；calls=['probe', 'trufor', 'pim']；95.42s；工具状态：已测量 probe(E-10faf21263)、trufor(E-3f5a9b496d)、pim(E-dc968a5e35)；失败 无；未调用 无。 整图来源工具显示为真实拍摄，但局部编辑工具检测到高响应区域，支持局部篡改可能性
- 变化（0a3da0b1→3c5d3fa9）：补测变化

### genimage__adm__508
- 类别/真值：generated_probe_correct / Fake；PROBE single-call correct
- main：Fake；calls=['probe']；16.93s；工具状态：已测量 probe(E-20d673f3be)；失败 无；未调用 trufor、pim。 整图AI生成概率极高，但局部编辑未检测，证据支持整体为AI生成但局部情况未知
- 0a3da0b1：Fake；calls=['probe']；14.05s；工具状态：已测量 probe(E-20d673f3be)；失败 无；未调用 trufor、pim。 整图来源工具判定为AI生成，但局部编辑未测量，无法确认是否为真实拍摄
- 3c5d3fa9：Fake；calls=['probe']；12.18s；工具状态：已测量 probe(E-20d673f3be)；失败 无；未调用 trufor、pim。 整图AI生成证据强烈支持Fake，局部未测不影响整体结论
- 变化（0a3da0b1→3c5d3fa9）：无变化

### genimage__sd15__352
- 类别/真值：generated_probe_correct / Fake；PROBE single-call correct
- main：Fake；calls=['probe']；16.34s；工具状态：已测量 probe(E-b996380041)；失败 无；未调用 trufor、pim。 整图来源检测得分极高（0.999975），支持AI生成；局部编辑未测量，无法确认是否被篡改。
- 0a3da0b1：Fake；calls=['probe']；17.54s；工具状态：已测量 probe(E-b996380041)；失败 无；未调用 trufor、pim。 整图来源检测工具显示高概率AI生成，但缺乏局部编辑验证；主要局限是该分数未校准且无法排除真实拍摄可能性。
- 3c5d3fa9：Fake；calls=['probe']；14.21s；工具状态：已测量 probe(E-b996380041)；失败 无；未调用 trufor、pim。 整图AI生成概率极高，无局部编辑证据可反驳，结论为AI生成
- 变化（0a3da0b1→3c5d3fa9）：无变化

### genimage__midjourney__165
- 类别/真值：generated_probe_correct / Fake；PROBE single-call correct
- main：Fake；calls=['probe']；16.93s；工具状态：已测量 probe(E-20d673f3be)；失败 无；未调用 trufor、pim。 整图AI生成概率极高，但局部编辑未测量，存在模型误判风险
- 0a3da0b1：Uncertain；calls=['probe', 'trufor']；48.56s；工具状态：已测量 probe(E-20d673f3be)、trufor(E-a297f4f233)；失败 无；未调用 pim。 整图来源工具显示高AI生成概率，局部工具未发现强编辑证据，但未测量所有局部工具，无法确认是否存在局部篡改。
- 3c5d3fa9：Fake；calls=['probe']；15.9s；工具状态：已测量 probe(E-20d673f3be)；失败 无；未调用 trufor、pim。 整图来源工具判定为AI生成，局部编辑未测，故整体判定为Fake。
- 变化（0a3da0b1→3c5d3fa9）：补测取消/减少

## 说明

- “编辑图判 Fake”只看总体标签，不看局部字段；弃权单列，不算检出。
- 变化分类：首调不同=首调变化；首调相同但调用序列变长/变短=补测变化/补测取消；调用相同而标签变化=证据判读。
