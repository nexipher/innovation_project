# §14.77 main（d6fea6d2）vs 快判 B（a5b99fe）合并判断

## 配置

- main：`d6fea6d2`；B：`a5b99fe`（§14.75）。
- 同一批 20 张 AutoSplice JPEG-q95：10 对（5 明显 + 5 隐蔽），每对同源
  authentic 对照；样本、分组、配对与掩码只用于离线评分。
- Base Qwen3-VL-8B-Instruct，non-thinking，greedy；PROBE/TruFor/PIM；
  FIRST LOOK=false，LAST CHECK=false，同 cache；每次只输入一张图，模型
  自主首调、补测、结案。B 结果直接复用已有运行，未重跑 A/B。

## 总体

| 指标 | main | B |
|---|---:|---:|
| 总体正确 | 13/20 | **17/20** |
| 编辑 Fake | 6/10 | **9/10** |
| 真图误报 Fake | 1/10 | **2/10** |
| 弃权 | 2/20 | 0/20 |
| 首调局部 | 0/20 | 0/20 |
| 实际调局部 | 1/20 | 12/20 |
| 调用总数/平均 | 21 / 1.05 | 34 / 1.70 |
| 平均耗时 | 17.48 s | 29.26 s |
| 总耗时 | 349.6 s | 585.2 s |
| 协议违规/格式失败轮 | 0 / 0 | 0 / 0 |

## 分组

| 组 | 指标 | main | B |
|---|---|---:|---:|
| 明显（10 图） | 总体正确 | 7/10 | 9/10 |
| 明显 | 编辑 Fake | 3/5 | 5/5 |
| 明显 | 真图误报 | 1/5 | 1/5 |
| 明显 | 弃权 | 0/10 | 0/10 |
| 明显 | 首调局部 | 0/5 | 0/5 |
| 明显 | 实际调局部（编辑/真图） | 0/5、0/5 | 2/5、3/5 |
| 明显 | 调用/平均 | 10 / 1.00 | 16 / 1.60 |
| 明显 | 平均耗时 | 17.62 s | 27.96 s |
| 隐蔽（10 图） | 总体正确 | 6/10 | 8/10 |
| 隐蔽 | 编辑 Fake | 3/5 | 4/5 |
| 隐蔽 | 真图误报 | 0/5 | 1/5 |
| 隐蔽 | 弃权 | 2/10 | 0/10 |
| 隐蔽 | 首调局部 | 0/5 | 0/5 |
| 隐蔽 | 实际调局部（编辑/真图） | 1/5、0/5 | 3/5、4/5 |
| 隐蔽 | 调用/平均 | 11 / 1.10 | 18 / 1.80 |
| 隐蔽 | 平均耗时 | 17.34 s | 30.56 s |

## 逐图对照

| 样本 | 组 | 真值 | main 最终/调用 | B 最终/调用 | 变化 |
|---|---|---|---|---|---|
| P01__41242__edited | 明显 | Fake | Real (probe) | **Fake** (probe→trufor) | 挽回 |
| P01__41242__authentic | 明显 | Real | Real (probe) | Real (probe) | 无变化 |
| P02__42911__edited | 明显 | Fake | Fake (probe) | Fake (probe) | 无变化 |
| P02__42911__authentic | 明显 | Real | **Fake** (probe) | **Fake** (probe) | 误报保持 |
| P03__43821__edited | 明显 | Fake | Fake (probe) | Fake (probe) | 无变化 |
| P03__43821__authentic | 明显 | Real | Real (probe) | Real (probe→trufor→pim) | 多 2 次局部调用 |
| P04__44492__edited | 明显 | Fake | Real (probe) | **Fake** (probe→trufor) | 挽回 |
| P04__44492__authentic | 明显 | Real | Real (probe) | Real (probe→trufor) | 多 1 次局部调用 |
| P05__62791__edited | 明显 | Fake | Fake (probe) | Fake (probe) | 无变化 |
| P05__62791__authentic | 明显 | Real | Real (probe) | Real (probe→trufor) | 多 1 次局部调用 |
| P06__52626__edited | 隐蔽 | Fake | Fake (probe) | Fake (probe) | 无变化 |
| P06__52626__authentic | 隐蔽 | Real | Uncertain (probe) | Real (probe→trufor) | 弃权转对，多 1 次 |
| P07__53560__edited | 隐蔽 | Fake | Fake (probe→trufor) | Fake (probe→trufor) | 无变化 |
| P07__53560__authentic | 隐蔽 | Real | Real (probe) | Real (probe→trufor) | 多 1 次局部调用 |
| P08__61270__edited | 隐蔽 | Fake | Fake (probe) | Fake (probe) | 无变化 |
| P08__61270__authentic | 隐蔽 | Real | Uncertain (probe) | **Fake** (probe) | **新增误报** |
| P09__63103__edited | 隐蔽 | Fake | Real (probe) | **Fake** (probe→trufor) | 挽回 |
| P09__63103__authentic | 隐蔽 | Real | Real (probe) | Real (probe→trufor→pim) | 多 2 次局部调用 |
| P10__67916__edited | 隐蔽 | Fake | Real (probe) | Real (probe→trufor) | 仍忽略，多 1 次 |
| P10__67916__authentic | 隐蔽 | Real | Real (probe) | Real (probe→trufor) | 多 1 次局部调用 |

## 挽回、忽略与误报

- B 挽回（main 非 Fake → B Fake）：P01 41242（明显）、P04 44492（明显）、
  P09 63103（隐蔽）。
- B 仍忽略：P10 67916（隐蔽）。
- B 新增误报（main 非 Fake → B Fake 的真图）：P08 61270 authentic。
  main 为 Uncertain，B 为 Fake。
- 两组都存在的误报：P02 42911 authentic（main/B 均 Fake，PROBE 单调用）。
- main 另有 P06 52626 authentic Uncertain；B 转 Real（正确），但 P08 转
  Fake（错误）。

## 额外调用用在哪里

B 比 main 多 13 次专家调用（34 vs 21）：

- 编辑图挽回：P01 +1（trufor）、P04 +1（trufor）、P09 +1（trufor）。
- 编辑图仍忽略：P10 +1（trufor）。
- 真图复核：P03 +2（trufor、pim）、P04 +1、P05 +1、P06 +1、P07 +1、
  P09 +2、P10 +1。
- P02/P08 两张误报仍为 PROBE 单调用，未增加调用。

耗时 main 17.48 s/图、349.6 s；B 29.26 s/图、585.2 s；平均增加约 67%。

## 强证据与误报的实际理由

- P01 41242（B 挽回）：B 看到候选覆盖人物/自行车、可靠性 0.853，判
  “高响应未被原图内容解释，无其他反证，支持局部编辑”，Fake；main 只
  调 PROBE 0.457，以“视觉无异常、无需局部工具”判 Real。
- P04 44492（B 挽回）：main 只调 PROBE 0.0128，以“无局部编辑迹象”判
  Real；B 经复核和候选提示后判 Fake。
- P09 63103（B 挽回）：main 只调 PROBE 0.188，以“无具体可疑区域”判
  Real；B 经 TruFor 候选（可靠性 0.942）判 Fake。
- P08 61270 authentic（B 新增误报）：main 看到 PROBE 0.9921 但写
  “夜间长曝光特征与高分矛盾，无法确认”，判 Uncertain；B 直接以 PROBE
  高分判 Fake，未调局部专家。
- P02 42911 authentic（A/B 均误报）：PROBE 0.9936，直接 Fake。
- P10 67916（B 仍忽略）：B 的候选近全图 `[0,0,984,757]`、可靠性 0.689，
  模型认为复杂纹理/压缩解释高响应，判 Real。

## 合并判断

按用户给定的门槛：

- 编辑检出：main 6/10 → B 9/10，提升。
- 总体判对：main 13/20 → B 17/20，提升。
- 真图误报：main 1/10 → B 2/10，**增加**（新增 P08 61270 authentic）。
- 额外调用/耗时：调用 21→34（+62%），平均耗时 17.48→29.26 s（+67%）。

因为真图误报增加，且调用/耗时明显增加，**不满足合并条件**。按本轮要求
保留 main 现状，不把快判实验分支合入 main。P08 的 PROBE 单调用误报是
决定性回归；P02 是两组共有的旧误报。

## 轨迹

- main：`sft_data/fast_ab_pairs_20261205/main/traces/`
- B：`sft_data/fast_ab_pairs_20261205/B/traces/`
- 逐图 JSON：`sft_data/fast_ab_pairs_20261205/comparison_main_vs_B/per_image.json`
- 指标报告：`sft_data/fast_ab_pairs_20261205/comparison_main_vs_B/report.md`
