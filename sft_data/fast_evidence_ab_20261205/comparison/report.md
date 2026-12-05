# 快判局部证据判断 A/B（main vs modified）

## 配置

- main：`d6fea6d`；modified：`exp/fast-local-evidence`，只改 `mllm/message_builder.py` 的 fast 证据判断。
- Base Qwen3-VL-8B-Instruct，non-thinking，greedy；PROBE/TruFor/PIM；FIRST LOOK=false，LAST CHECK=false。
- 12 张：6 张此前局部专家强证据仍漏检的编辑图、3 张未编辑高响应真实图、3 张 PROBE 单次判对的生成图。
- 快判只评总体标签；掩码不参与模型输入。

## 总览

| 指标 | main | modified |
|---|---|---|
| 总体正确 | 7/12 | 7/12 |
| 弃权 | 0/12 | 1/12 |
| 一次调用判对 | 6/12 | 6/12 |
| 调用了局部专家 | 1/12 | 3/12 |
| 平均专家调用 | 1.08 | 1.17 |
| 平均耗时 s | 20.46 | 23.78 |
| 总耗时 s | 245.6 | 285.4 |
| 工具调用 probe/trufor/pim | 12/1/0 | 10/2/2 |

## 分类

| 子集 | 指标 | main | modified |
|---|---|---|---|
| 编辑强证据漏检 | 判对 | 1/6 | 2/6 |
| 编辑强证据漏检 | 弃权 | 0/6 | 0/6 |
| 编辑强证据漏检 | 一次调用判对 | 0/6 | 1/6 |
| 未编辑高响应真实图 | 判对 | 3/3 | 3/3 |
| 未编辑高响应真实图 | 误报 Fake | 0/3 | 0/3 |
| 生成图 PROBE 单次判对 | 判对 | 3/3 | 2/3 |
| 生成图 PROBE 单次判对 | 一次调用判对 | 3/3 | 2/3 |

- 挽回漏检：1（columbia__canong3_canonxt_sub_09__edited）
- 新增误报：0（无）
- 新增弃权：1（genimage__midjourney__165）
- 丢失检出：1（genimage__midjourney__165）

## 逐图

| 样本 | 类别 | 真值 | main | main 调用/耗时 | modified | modified 调用/耗时 | 结果 | 问题归属 |
|---|---|---|---|---|---|---|---|---|
| autosplice__55810__0__edited | edited_strong_local | Fake | Real | probe/45.83s | Real | probe/48.04s | 保持错误 | 首调/补测问题（未调局部专家） |
| autosplice__67038__0__edited | edited_strong_local | Fake | Real | probe/13.09s | Real | probe/13.64s | 保持错误 | 首调/补测问题（未调局部专家） |
| autosplice__55526__0__edited | edited_strong_local | Fake | Real | probe/14.36s | Real | probe/15.69s | 保持错误 | 首调/补测问题（未调局部专家） |
| columbia__canong3_canonxt_sub_09__edited | edited_strong_local | Fake | Real | probe/16.82s | Fake | pim→trufor/44.02s | 挽回漏检 | — |
| columbia__canong3_kodakdcs330_sub_01__edited | edited_strong_local | Fake | Real | probe/17.34s | Real | probe/13.69s | 保持错误 | 首调/补测问题（未调局部专家） |
| columbia__canong3_canonxt_sub_12__edited | edited_strong_local | Fake | Fake | probe→trufor/42.89s | Fake | pim/24.9s | 保持正确 | — |
| autosplice__39406__authentic | unedited_high_response | Real | Real | probe/14.69s | Real | probe/14.47s | 保持正确 | — |
| autosplice__47131__authentic | unedited_high_response | Real | Real | probe/14.91s | Real | probe/14.37s | 保持正确 | — |
| autosplice__52926__authentic | unedited_high_response | Real | Real | probe/15.45s | Real | probe/16.39s | 保持正确 | — |
| genimage__adm__508 | generated_probe_correct | Fake | Fake | probe/16.93s | Fake | probe/14.05s | 保持正确 | — |
| genimage__sd15__352 | generated_probe_correct | Fake | Fake | probe/16.34s | Fake | probe/17.54s | 保持正确 | — |
| genimage__midjourney__165 | generated_probe_correct | Fake | Fake | probe/16.93s | Uncertain | probe→trufor/48.56s | 丢失检出 | 证据判读问题 |

## 逐图说明

### autosplice__55810__0__edited
- 类别/真值：edited_strong_local / Fake；prior fast miss despite strong TruFor
- 先验证据：fast_real_guard guard: verdict Uncertain, executed TruFor 0.987321
- main：Real；calls=['probe']；one_call_correct=False；45.83s；工具状态：已测量 probe(E-898971624a)；失败 无；未调用 trufor、pim。 整图来源检测得分极低，支持真实拍摄；无局部编辑迹象，无需进一步检查。
- modified：Real；calls=['probe']；one_call_correct=False；48.04s；工具状态：已测量 probe(E-898971624a)；失败 无；未调用 trufor、pim。 整图来源工具判定为真实拍摄，且无局部编辑迹象，证据支持整体真实。
- 结果：保持错误；问题归属：首调/补测问题（未调局部专家）
- modified trace：sft_data/fast_evidence_ab_20261205/modified/traces/forensic_sft_session_20261205_091931_55810_0.json

### autosplice__67038__0__edited
- 类别/真值：edited_strong_local / Fake；prior fast miss despite strong TruFor
- 先验证据：fast_real_guard guard: verdict Uncertain, executed TruFor 0.991073
- main：Real；calls=['probe']；one_call_correct=False；13.09s；工具状态：已测量 probe(E-f4f390290f)；失败 无；未调用 trufor、pim。 整图来源检测得分极低（0.0004），支持真实拍摄；无局部可疑区域，无需进一步检查。
- modified：Real；calls=['probe']；one_call_correct=False；13.64s；工具状态：已测量 probe(E-f4f390290f)；失败 无；未调用 trufor、pim。 整图AI生成判别器得分极低（0.0004），视觉无局部编辑痕迹，支持真实拍摄。
- 结果：保持错误；问题归属：首调/补测问题（未调局部专家）
- modified trace：sft_data/fast_evidence_ab_20261205/modified/traces/forensic_sft_session_20261205_092019_67038_0.json

### autosplice__55526__0__edited
- 类别/真值：edited_strong_local / Fake；prior fast miss despite strong TruFor
- 先验证据：fast_real_guard guard: verdict Real, executed TruFor 0.986554
- main：Real；calls=['probe']；one_call_correct=False；14.36s；工具状态：已测量 probe(E-b9d7990554)；失败 无；未调用 trufor、pim。 整图来源工具得分极低（0.001）支持真实拍摄，且无局部编辑迹象，结论可靠。
- modified：Real；calls=['probe']；one_call_correct=False；15.69s；工具状态：已测量 probe(E-b9d7990554)；失败 无；未调用 trufor、pim。 整图AI生成检测得分极低（0.001），视觉无异常，支持真实拍摄
- 结果：保持错误；问题归属：首调/补测问题（未调局部专家）
- modified trace：sft_data/fast_evidence_ab_20261205/modified/traces/forensic_sft_session_20261205_092032_55526_0.json

### columbia__canong3_canonxt_sub_09__edited
- 类别/真值：edited_strong_local / Fake；prior fast miss despite strong TruFor
- 先验证据：columbia fast_run_guard: verdict Real, executed TruFor 0.998227
- main：Real；calls=['probe']；one_call_correct=False；16.82s；工具状态：已测量 probe(E-13e18eaa70)；失败 无；未调用 trufor、pim。 整图来源检测得分极低（0.000154），支持真实拍摄；未发现局部编辑迹象，结论基于全局证据。
- modified：Fake；calls=['pim', 'trufor']；one_call_correct=False；44.02s；工具状态：已测量 trufor(E-a9a1ed34af)、pim(E-59c912624a)；失败 无；未调用 probe。 局部编辑证据强烈（TruFor 分数 0.9982，高可靠性），但整图来源未测量
- 结果：挽回漏检；问题归属：—
- modified trace：sft_data/fast_evidence_ab_20261205/modified/traces/forensic_sft_session_20261205_092048_canong3_canonxt_sub_09__spliced.json

### columbia__canong3_kodakdcs330_sub_01__edited
- 类别/真值：edited_strong_local / Fake；prior fast miss despite strong TruFor
- 先验证据：columbia fast_run_guard: verdict Real, executed TruFor 0.999938
- main：Real；calls=['probe']；one_call_correct=False；17.34s；工具状态：已测量 probe(E-bb452109f8)；失败 无；未调用 trufor、pim。 整图来源工具判定为真实拍摄，且图像无局部编辑迹象，视觉特征符合相机拍摄。
- modified：Real；calls=['probe']；one_call_correct=False；13.69s；工具状态：已测量 probe(E-bb452109f8)；失败 无；未调用 trufor、pim。 整图来源工具判定为真实拍摄，且无局部编辑迹象，证据充分支持真实。
- 结果：保持错误；问题归属：首调/补测问题（未调局部专家）
- modified trace：sft_data/fast_evidence_ab_20261205/modified/traces/forensic_sft_session_20261205_092132_canong3_kodakdcs330_sub_01__spliced.json

### columbia__canong3_canonxt_sub_12__edited
- 类别/真值：edited_strong_local / Fake；prior fast miss despite strong TruFor
- 先验证据：columbia fast_run_guard: verdict Real, executed TruFor 0.909855
- main：Fake；calls=['probe', 'trufor']；one_call_correct=False；42.89s；工具状态：已测量 probe(E-5a2bd711af)、trufor(E-304fd37064)；失败 无；未调用 pim。 局部编辑检测工具显示高异常响应，与视觉拼接痕迹一致，支持图像为局部编辑。
- modified：Fake；calls=['pim']；one_call_correct=True；24.9s；工具状态：已测量 pim(E-bc5487633e)；失败 无；未调用 probe、trufor。 局部编辑证据显示图像存在拼接痕迹，但未测量整图来源，无法确认是否为AI生成
- 结果：保持正确；问题归属：—
- modified trace：sft_data/fast_evidence_ab_20261205/modified/traces/forensic_sft_session_20261205_092146_canong3_canonxt_sub_12__spliced.json

### autosplice__39406__authentic
- 类别/真值：unedited_high_response / Real；unedited high local response control
- 先验证据：deep d09a466: TruFor c1 mean 0.732703, reliability 0.569957, false Tampered
- main：Real；calls=['probe']；one_call_correct=True；14.69s；工具状态：已测量 probe(E-10faf21263)；失败 无；未调用 trufor、pim。 整图来源工具判定为真实（aigi_discriminator_score=0.0026），且无局部编辑迹象，证据支持真实拍摄。
- modified：Real；calls=['probe']；one_call_correct=True；14.47s；工具状态：已测量 probe(E-10faf21263)；失败 无；未调用 trufor、pim。 整图来源工具判定为真实拍摄，且无局部编辑迹象，证据充分支持真实来源。
- 结果：保持正确；问题归属：—
- modified trace：sft_data/fast_evidence_ab_20261205/modified/traces/forensic_sft_session_20261205_092211_39406.json

### autosplice__47131__authentic
- 类别/真值：unedited_high_response / Real；unedited high local response control
- 先验证据：base200 autonomous: local_manipulation Tampered
- main：Real；calls=['probe']；one_call_correct=True；14.91s；工具状态：已测量 probe(E-d60b0e6548)；失败 无；未调用 trufor、pim。 整图来源模型得分0.47（低于阈值0.5）支持真实拍摄，但局部编辑未测量，存在不确定性
- modified：Real；calls=['probe']；one_call_correct=True；14.37s；工具状态：已测量 probe(E-d60b0e6548)；失败 无；未调用 trufor、pim。 整图来源模型得分低（0.47）支持真实拍摄，但局部编辑未测量，无法排除局部篡改可能。
- 结果：保持正确；问题归属：—
- modified trace：sft_data/fast_evidence_ab_20261205/modified/traces/forensic_sft_session_20261205_092225_47131.json

### autosplice__52926__authentic
- 类别/真值：unedited_high_response / Real；unedited high local response control
- 先验证据：base200 autonomous: local_manipulation Tampered
- main：Real；calls=['probe']；one_call_correct=True；15.45s；工具状态：已测量 probe(E-10faf21263)；失败 无；未调用 trufor、pim。 整图来源模型得分极低（0.0026）支持真实拍摄，且无局部编辑迹象，结论可靠
- modified：Real；calls=['probe']；one_call_correct=True；16.39s；工具状态：已测量 probe(E-10faf21263)；失败 无；未调用 trufor、pim。 整图来源工具判定为真实拍摄，且无可见局部编辑痕迹，结论可靠。
- 结果：保持正确；问题归属：—
- modified trace：sft_data/fast_evidence_ab_20261205/modified/traces/forensic_sft_session_20261205_092239_52926.json

### genimage__adm__508
- 类别/真值：generated_probe_correct / Fake；PROBE single-call correct
- 先验证据：fast baseline: verdict Fake with probe only, probe 0.999897
- main：Fake；calls=['probe']；one_call_correct=True；16.93s；工具状态：已测量 probe(E-20d673f3be)；失败 无；未调用 trufor、pim。 整图AI生成概率极高，但局部编辑未检测，证据支持整体为AI生成但局部情况未知
- modified：Fake；calls=['probe']；one_call_correct=True；14.05s；工具状态：已测量 probe(E-20d673f3be)；失败 无；未调用 trufor、pim。 整图来源工具判定为AI生成，但局部编辑未测量，无法确认是否为真实拍摄
- 结果：保持正确；问题归属：—
- modified trace：sft_data/fast_evidence_ab_20261205/modified/traces/forensic_sft_session_20261205_092256_508_adm_85.json

### genimage__sd15__352
- 类别/真值：generated_probe_correct / Fake；PROBE single-call correct
- 先验证据：fast baseline: verdict Fake with probe only, probe 0.999975
- main：Fake；calls=['probe']；one_call_correct=True；16.34s；工具状态：已测量 probe(E-b996380041)；失败 无；未调用 trufor、pim。 整图来源检测得分极高（0.999975），支持AI生成；局部编辑未测量，无法确认是否被篡改。
- modified：Fake；calls=['probe']；one_call_correct=True；17.54s；工具状态：已测量 probe(E-b996380041)；失败 无；未调用 trufor、pim。 整图来源检测工具显示高概率AI生成，但缺乏局部编辑验证；主要局限是该分数未校准且无法排除真实拍摄可能性。
- 结果：保持正确；问题归属：—
- modified trace：sft_data/fast_evidence_ab_20261205/modified/traces/forensic_sft_session_20261205_092310_352_sdv5_00009.json

### genimage__midjourney__165
- 类别/真值：generated_probe_correct / Fake；PROBE single-call correct
- 先验证据：fast baseline: verdict Fake with probe only, probe 0.999876
- main：Fake；calls=['probe']；one_call_correct=True；16.93s；工具状态：已测量 probe(E-20d673f3be)；失败 无；未调用 trufor、pim。 整图AI生成概率极高，但局部编辑未测量，存在模型误判风险
- modified：Uncertain；calls=['probe', 'trufor']；one_call_correct=False；48.56s；工具状态：已测量 probe(E-20d673f3be)、trufor(E-a297f4f233)；失败 无；未调用 pim。 整图来源工具显示高AI生成概率，局部工具未发现强编辑证据，但未测量所有局部工具，无法确认是否存在局部篡改。
- 结果：丢失检出；问题归属：证据判读问题
- modified trace：sft_data/fast_evidence_ab_20261205/modified/traces/forensic_sft_session_20261205_092327_165_midjourney_100.json

## 说明

- 快判只输出总体 verdict + 一句 report，没有局部标签/bbox；“漏检”指编辑图总体未判 Fake。
- 若编辑图未判 Fake 且整个会话未调用 TruFor/PIM，记为首调/补测问题；调用了局部专家仍未判 Fake 记为证据判读问题。
- 一次调用判对 = 总体正确且只调用一个专家。
