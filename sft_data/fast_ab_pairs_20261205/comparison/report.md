# §14.76 快判 A/B：无候选提示 vs 候选提示（10 对 AutoSplice）

## 配置

- A：`b6439b1`（§14.74，局部专家返回后无候选提示）；B：`a5b99fe`（§14.75，加入候选提示）。
- 10 对 AutoSplice（5 明显 + 5 隐蔽），同源 authentic 对照；20 张 JPEG-q95，Base Qwen non-thinking、greedy；PROBE/TruFor/PIM；`fast_real_guard=False`，FIRST LOOK=false，LAST CHECK=false，同 cache。
- 每张只输入一张图，模型自主首调、补测、结案。

## 总览

| 指标 | A | B |
|---|---:|---:|
| 总体正确 | 14/20 | 17/20 |
| 编辑 Fake | 6/10 | 9/10 |
| 真图误报 Fake | 2/10 | 2/10 |
| 弃权 | 1/20 | 0/20 |
| 首调局部 | 0/20 | 0/20 |
| 实际调局部 | 12/20 | 12/20 |
| 调用总数/平均 | 32/1.6 | 34/1.7 |
| 平均耗时 s | 33.36 | 29.26 |
| 总耗时 s | 667.3 | 585.2 |
| 格式失败轮 | 0 | 0 |

## 分组

| 组 | 指标 | A | B |
|---|---|---:|---:|
| 明显编辑 | 编辑 Fake | 4/5 | 5/5 |
| 明显编辑 | 首调局部 | 0/5 | 0/5 |
| 明显编辑 | 实际调局部 | 2/5 | 2/5 |
| 明显编辑 | 弃权 | 0/5 | 0/5 |
| 明显编辑 | 平均调用 | 1.4 | 1.4 |
| 明显编辑 | 平均耗时 s | 33.26 | 28.49 |
| 明显真图 | 误报 Fake | 1/5 | 1/5 |
| 明显真图 | 弃权 | 0/5 | 0/5 |
| 隐蔽编辑 | 编辑 Fake | 2/5 | 4/5 |
| 隐蔽编辑 | 首调局部 | 0/5 | 0/5 |
| 隐蔽编辑 | 实际调局部 | 3/5 | 3/5 |
| 隐蔽编辑 | 弃权 | 1/5 | 0/5 |
| 隐蔽编辑 | 平均调用 | 1.6 | 1.6 |
| 隐蔽编辑 | 平均耗时 s | 34.77 | 26.94 |
| 隐蔽真图 | 误报 Fake | 1/5 | 1/5 |
| 隐蔽真图 | 弃权 | 0/5 | 0/5 |

## 逐图

| 样本 | 组 | 真值 | A 最终/调用 | B 最终/调用 | 变化 |
|---|---|---|---|---|---|
| P01__41242__edited | obvious | Fake | Real (probe→trufor) | Fake (probe→trufor) | 标签变化 |
| P01__41242__authentic | obvious | Real | Real (probe) | Real (probe) | 无变化 |
| P02__42911__edited | obvious | Fake | Fake (probe) | Fake (probe) | 无变化 |
| P02__42911__authentic | obvious | Real | Fake (probe) | Fake (probe) | 无变化 |
| P03__43821__edited | obvious | Fake | Fake (probe) | Fake (probe) | 无变化 |
| P03__43821__authentic | obvious | Real | Real (probe→trufor) | Real (probe→trufor→pim) | 调用变化 |
| P04__44492__edited | obvious | Fake | Fake (probe→trufor) | Fake (probe→trufor) | 无变化 |
| P04__44492__authentic | obvious | Real | Real (probe→trufor) | Real (probe→trufor) | 无变化 |
| P05__62791__edited | obvious | Fake | Fake (probe) | Fake (probe) | 无变化 |
| P05__62791__authentic | obvious | Real | Real (probe→trufor) | Real (probe→trufor) | 无变化 |
| P06__52626__edited | subtle | Fake | Fake (probe) | Fake (probe) | 无变化 |
| P06__52626__authentic | subtle | Real | Real (probe→trufor) | Real (probe→trufor) | 无变化 |
| P07__53560__edited | subtle | Fake | Real (probe→trufor) | Fake (probe→trufor) | 标签变化 |
| P07__53560__authentic | subtle | Real | Real (probe→trufor) | Real (probe→trufor) | 无变化 |
| P08__61270__edited | subtle | Fake | Fake (probe) | Fake (probe) | 无变化 |
| P08__61270__authentic | subtle | Real | Fake (probe) | Fake (probe) | 无变化 |
| P09__63103__edited | subtle | Fake | Uncertain (probe→trufor) | Fake (probe→trufor) | 标签变化 |
| P09__63103__authentic | subtle | Real | Real (probe→trufor) | Real (probe→trufor→pim) | 调用变化 |
| P10__67916__edited | subtle | Fake | Real (probe→trufor) | Real (probe→trufor) | 无变化 |
| P10__67916__authentic | subtle | Real | Real (probe→trufor) | Real (probe→trufor) | 无变化 |

## 挽回/忽略/新增误报

- 挽回漏检：P01__41242__edited、P07__53560__edited、P09__63103__edited
- B 仍忽略：P10__67916__edited
- B 新增误报：无

## 说明

- 明显/隐蔽分组、配对关系和掩码只用于离线评分；模型每次只看到一张图。
- 格式失败轮与协议违规从 trace metadata counters 汇总。
