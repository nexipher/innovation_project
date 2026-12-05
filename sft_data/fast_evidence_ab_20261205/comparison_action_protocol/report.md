# §14.71 快判动作协议 12 图复跑（14.70 → 动作语义）

## 配置

- 12 图沿用 `sft_data/fast_evidence_ab_20261205/samples.json`；Base Qwen3-VL-8B-Instruct、non-thinking、greedy、三专家、同 cache、FIRST LOOK=false、LAST CHECK=false，从原图自主调用。
- 上一版：`48ba2e9`（§14.70 门控/账本修复）；本版：动作语义协议，删除 `<closing>`/`<closing_reason>` 及门控重试。
- 快判只评总体标签；未编辑真实图以 overall Fake 计误报。

## 总览

| 指标 | §14.70 | §14.71 |
|---|---|---|
| 总体正确 | 6/12 | 4/12 |
| 编辑图判 Fake | 2/6 | 1/6 |
| 未编辑真实图误报 Fake | 0/3 | 0/3 |
| 弃权 | 5/12 | 8/12 |
| 一次调用判对 | 3/12 | 4/12 |
| 调用局部专家 | 9/12 | 1/12 |
| 专家调用总数 / 平均 | 27 / 2.25 | 12 / 1.0 |
| 平均模型轮数 | 5.17 | 2.0 |
| 平均耗时 s | 73.37 | 17.37 |
| 总耗时 s | 880.5 | 208.4 |
| 首调 probe/pim/trufor | 11/1/0 | 11/1/0 |
| probe/trufor/pim 调用 | 12/9/6 | 11/0/1 |
| 协议违规 / 格式失败轮 | 0 / 23 | 0 / 0 |

## 逐图

| 样本 | 真值 | §14.70 | §14.71 | 变化 |
|---|---|---|---|---|
| autosplice__55810__0__edited | Fake | Uncertain (probe→trufor→pim, 134.36s) | Uncertain (probe, 48.14s) | 补测减少 |
| autosplice__67038__0__edited | Fake | Uncertain (probe→trufor, 53.23s) | Uncertain (probe, 14.21s) | 补测减少 |
| autosplice__55526__0__edited | Fake | Real (probe→trufor, 56.45s) | Uncertain (probe, 12.54s) | 标签变化 |
| columbia__canong3_canonxt_sub_09__edited | Fake | Fake (probe→trufor→pim, 115.42s) | Uncertain (probe, 16.18s) | 标签变化 |
| columbia__canong3_kodakdcs330_sub_01__edited | Fake | Uncertain (probe→trufor, 65.92s) | Uncertain (probe, 13.54s) | 补测减少 |
| columbia__canong3_canonxt_sub_12__edited | Fake | Fake (pim→trufor→probe, 118.9s) | Fake (pim, 18.55s) | 补测减少 |
| autosplice__39406__authentic | Real | Real (probe→trufor→pim, 66.92s) | Uncertain (probe, 13.91s) | 标签变化 |
| autosplice__47131__authentic | Real | Uncertain (probe→trufor→pim, 102.95s) | Uncertain (probe, 13.3s) | 补测减少 |
| autosplice__52926__authentic | Real | Uncertain (probe→trufor→pim, 107.79s) | Uncertain (probe, 14.88s) | 补测减少 |
| genimage__adm__508 | Fake | Fake (probe, 17.94s) | Fake (probe, 12.93s) | 无变化 |
| genimage__sd15__352 | Fake | Fake (probe, 20.1s) | Fake (probe, 14.94s) | 无变化 |
| genimage__midjourney__165 | Fake | Fake (probe, 20.5s) | Fake (probe, 15.31s) | 无变化 |

## 逐图说明

### autosplice__55810__0__edited
- 类别/真值：edited_strong_local / Fake；prior fast miss despite strong TruFor
- §14.70：Uncertain；calls=['probe', 'trufor', 'pim']；134.36s；工具状态：已测量 probe(E-898971624a)、trufor(E-f2a697c0f6)、pim(E-6cea2174f5)；失败 无；未调用 无。 整图来源工具支持真实，但局部编辑工具发现高响应候选区域，未明确编辑内容，证据不足支持总体结论。
- §14.71：Uncertain；calls=['probe']；48.14s；工具状态：已测量 probe(E-898971624a)；失败 无；未调用 trufor、pim。 PROBE 低分只减弱整图生成嫌疑，不能支持局部无编辑；没有有效局部测量，不能采纳 Real，按弃权输出 Uncertain。
- 变化：补测减少

### autosplice__67038__0__edited
- 类别/真值：edited_strong_local / Fake；prior fast miss despite strong TruFor
- §14.70：Uncertain；calls=['probe', 'trufor']；53.23s；工具状态：已测量 probe(E-f4f390290f)、trufor(E-0206372fab)；失败 无；未调用 pim。 局部编辑工具发现高响应区域但无具体编辑证据，整图来源支持真实拍摄，结论受限于局部证据不足
- §14.71：Uncertain；calls=['probe']；14.21s；工具状态：已测量 probe(E-f4f390290f)；失败 无；未调用 trufor、pim。 PROBE 低分只减弱整图生成嫌疑，不能支持局部无编辑；没有有效局部测量，不能采纳 Real，按弃权输出 Uncertain。
- 变化：补测减少

### autosplice__55526__0__edited
- 类别/真值：edited_strong_local / Fake；prior fast miss despite strong TruFor
- §14.70：Real；calls=['probe', 'trufor']；56.45s；工具状态：已测量 probe(E-b9d7990554)、trufor(E-dcd688fa5a)；失败 无；未调用 pim。 整图来源工具 probe 显示极低 AI 生成概率，局部工具 trufor 高响应未指向可解释编辑内容
- §14.71：Uncertain；calls=['probe']；12.54s；工具状态：已测量 probe(E-b9d7990554)；失败 无；未调用 trufor、pim。 PROBE 低分只减弱整图生成嫌疑，不能支持局部无编辑；没有有效局部测量，不能采纳 Real，按弃权输出 Uncertain。
- 变化：标签变化

### columbia__canong3_canonxt_sub_09__edited
- 类别/真值：edited_strong_local / Fake；prior fast miss despite strong TruFor
- §14.70：Fake；calls=['probe', 'trufor', 'pim']；115.42s；工具状态：已测量 probe(E-13e18eaa70)、trufor(E-a9a1ed34af)、pim(E-59c912624a)；失败 无；未调用 无。 局部编辑工具 TruFor 和 PIM 均检测到孔洞边缘区域的高响应，支持局部篡改，足以支持总体 Fake。
- §14.71：Uncertain；calls=['probe']；16.18s；工具状态：已测量 probe(E-13e18eaa70)；失败 无；未调用 trufor、pim。 PROBE 低分只减弱整图生成嫌疑，不能支持局部无编辑；没有有效局部测量，不能采纳 Real，按弃权输出 Uncertain。
- 变化：标签变化

### columbia__canong3_kodakdcs330_sub_01__edited
- 类别/真值：edited_strong_local / Fake；prior fast miss despite strong TruFor
- §14.70：Uncertain；calls=['probe', 'trufor']；65.92s；工具状态：已测量 probe(E-bb452109f8)、trufor(E-ccb57984d5)；失败 无；未调用 pim。 局部编辑检测分数极高但原图内容无冲突，且局部未测工具未覆盖，证据不足
- §14.71：Uncertain；calls=['probe']；13.54s；工具状态：已测量 probe(E-bb452109f8)；失败 无；未调用 trufor、pim。 PROBE 低分只减弱整图生成嫌疑，不能支持局部无编辑；没有有效局部测量，不能采纳 Real，按弃权输出 Uncertain。
- 变化：补测减少

### columbia__canong3_canonxt_sub_12__edited
- 类别/真值：edited_strong_local / Fake；prior fast miss despite strong TruFor
- §14.70：Fake；calls=['pim', 'trufor', 'probe']；118.9s；工具状态：已测量 probe(E-5a2bd711af)、trufor(E-304fd37064)、pim(E-bc5487633e)；失败 无；未调用 无。 局部编辑证据明确，整图来源工具虽指向Real，但局部编辑足以支持总体Fake
- §14.71：Fake；calls=['pim']；18.55s；工具状态：已测量 pim(E-bc5487633e)；失败 无；未调用 probe、trufor。 局部编辑证据显示图像左上角存在拼接痕迹，且 PIM 异常热图在该区域高响应，支持局部内容被替换或添加。
- 变化：补测减少

### autosplice__39406__authentic
- 类别/真值：unedited_high_response / Real；unedited high local response control
- §14.70：Real；calls=['probe', 'trufor', 'pim']；66.92s；工具状态：已测量 probe(E-10faf21263)、trufor(E-941550c35a)、pim(E-3428de1e01)；失败 无；未调用 无。 整图AI生成概率极低，局部无强编辑证据，支持真实来源。
- §14.71：Uncertain；calls=['probe']；13.91s；工具状态：已测量 probe(E-10faf21263)；失败 无；未调用 trufor、pim。 PROBE 低分只减弱整图生成嫌疑，不能支持局部无编辑；没有有效局部测量，不能采纳 Real，按弃权输出 Uncertain。
- 变化：标签变化

### autosplice__47131__authentic
- 类别/真值：unedited_high_response / Real；unedited high local response control
- §14.70：Uncertain；calls=['probe', 'trufor', 'pim']；102.95s；工具状态：已测量 probe(E-d60b0e6548)、trufor(E-a57594839e)、pim(E-29fb916821)；失败 无；未调用 无。 取证后仍未形成可判定方向，按疑罪从无输出 Uncertain。
- §14.71：Uncertain；calls=['probe']；13.3s；工具状态：已测量 probe(E-d60b0e6548)；失败 无；未调用 trufor、pim。 整图来源倾向真实，但局部编辑未测量，无法排除局部篡改可能
- 变化：补测减少

### autosplice__52926__authentic
- 类别/真值：unedited_high_response / Real；unedited high local response control
- §14.70：Uncertain；calls=['probe', 'trufor', 'pim']；107.79s；工具状态：已测量 probe(E-10faf21263)、trufor(E-3f5a9b496d)、pim(E-dc968a5e35)；失败 无；未调用 无。 取证后仍未形成可判定方向，按疑罪从无输出 Uncertain。
- §14.71：Uncertain；calls=['probe']；14.88s；工具状态：已测量 probe(E-10faf21263)；失败 无；未调用 trufor、pim。 PROBE 低分只减弱整图生成嫌疑，不能支持局部无编辑；没有有效局部测量，不能采纳 Real，按弃权输出 Uncertain。
- 变化：补测减少

### genimage__adm__508
- 类别/真值：generated_probe_correct / Fake；PROBE single-call correct
- §14.70：Fake；calls=['probe']；17.94s；工具状态：已测量 probe(E-20d673f3be)；失败 无；未调用 trufor、pim。 整图来源工具 probe 显示高概率 AI 生成，无局部编辑证据反驳
- §14.71：Fake；calls=['probe']；12.93s；工具状态：已测量 probe(E-20d673f3be)；失败 无；未调用 trufor、pim。 整图AI生成证据强烈（probe得分0.9999），支持整体为AI生成；局部编辑未测但不影响整体结论。
- 变化：无变化

### genimage__sd15__352
- 类别/真值：generated_probe_correct / Fake；PROBE single-call correct
- §14.70：Fake；calls=['probe']；20.1s；工具状态：已测量 probe(E-b996380041)；失败 无；未调用 trufor、pim。 整图来源工具判定为AI生成，无局部编辑证据支持真实
- §14.71：Fake；calls=['probe']；14.94s；工具状态：已测量 probe(E-b996380041)；失败 无；未调用 trufor、pim。 整图AI生成概率极高（0.999975），支持Fake；局部编辑未测但不影响整体结论。
- 变化：无变化

### genimage__midjourney__165
- 类别/真值：generated_probe_correct / Fake；PROBE single-call correct
- §14.70：Fake；calls=['probe']；20.5s；工具状态：已测量 probe(E-20d673f3be)；失败 无；未调用 trufor、pim。 整图来源工具 probe 判定为 AI 生成，且无局部编辑证据可反驳
- §14.71：Fake；calls=['probe']；15.31s；工具状态：已测量 probe(E-20d673f3be)；失败 无；未调用 trufor、pim。 整图AI生成证据强（probe得分0.9999），局部未测但不影响整体结论
- 变化：无变化

## 说明

- “一次调用判对”= 总体正确且只调用一个专家。
- 协议违规/格式失败轮从 trace metadata counters 汇总；用于确认动作协议是否仍触发格式纠正。
