# Columbia 25 图 — 快判 Real 结案 guard 回归

基线为现有 `fast_run/records.json`；guard 为新增 `fast_run_guard_20261201/`。同一批 q95、同一 Base Qwen、PROBE/TruFor、阈值、预算；FIRST LOOK 关闭。

## 总体

| 指标 | 基线 | guard | 变化 |
|---|---:|---:|---:|
| 拼接图判 Fake | 8/15 | 8/15 | +0 |
| 原漏检 7 张中判 Fake | 0/7 | 0/7 | +0 |
| 原漏检 7 张中判 Uncertain | 0/7 | 0/7 | +0 |
| 原漏检 7 张中仍判 Real | 7/7 | 7/7 | +0 |
| 真图判 Fake | 0/10 | 0/10 | +0 |
| 真图判 Uncertain | 0/10 | 0/10 | +0 |
| 调用总数 | 27 | 34 | +7 |
| 总耗时 | 504.8 s | 659.2 s | +154.4 s |
| 拼接图局部首调 | 6/15 | 6/15 | +0 |
| guard 触发 | — | 17/25 | — |

## 原漏检 7 张

| sample | 基线 | guard | 首调 | guard 调用 | 额外调用 | 独立 TruFor | guard 触发/跟进 |
|---|---|---|---|---|---:|---:|---|
| `columbia__canong3_canonxt_sub_09__spliced` | Real | Real | probe | probe→trufor | +1 | 0.9982 | 1 / called |
| `columbia__canong3_canonxt_sub_12__spliced` | Real | Real | probe | probe→trufor | +1 | 0.9099 | 1 / called |
| `columbia__canong3_kodakdcs330_sub_01__spliced` | Real | Real | probe | probe→trufor | +1 | 0.9999 | 1 / called |
| `columbia__canong3_nikond70_sub_03__spliced` | Real | Real | probe | probe→trufor | +1 | 0.9601 | 1 / called |
| `columbia__canong3_nikond70_sub_15__spliced` | Real | Real | probe | probe→trufor | +1 | 0.8353 | 1 / called |
| `columbia__canonxt_kodakdcs330_sub_04__spliced` | Real | Real | probe | probe→trufor | +1 | 0.9999 | 1 / called |
| `columbia__nikond70_canonxt_sub_04__spliced` | Real | Real | probe | probe | +0 | 0.9893 | 1 / concluded_without_new_measurement |

- 挽回为 Fake：无。
- 改为 Uncertain：无。
- 仍为 Real：columbia__canong3_canonxt_sub_09__spliced, columbia__canong3_canonxt_sub_12__spliced, columbia__canong3_kodakdcs330_sub_01__spliced, columbia__canong3_nikond70_sub_03__spliced, columbia__canong3_nikond70_sub_15__spliced, columbia__canonxt_kodakdcs330_sub_04__spliced, columbia__nikond70_canonxt_sub_04__spliced。

## 真图 10 张

| sample | 基线 | guard | 首调 | guard 调用 | PROBE | 独立 TruFor | guard 触发 |
|---|---|---|---|---|---:|---:|---|
| `columbia__canong3_02_sub_02__authentic` | Real | Real | probe | probe | 0.002433 | 0.3116 | Y |
| `columbia__canong3_05_sub_01__authentic` | Real | Real | probe | probe | 0.002808 | 0.1373 | Y |
| `columbia__canong3_08_sub_05__authentic` | Real | Real | probe | probe | 0.000204 | 0.2509 | Y |
| `columbia__canonxt_02_sub_01__authentic` | Real | Real | probe | probe | 0.00515 | 0.0901 | Y |
| `columbia__canonxt_02_sub_06__authentic` | Real | Real | probe | probe | 0.000605 | 0.0413 | Y |
| `columbia__canonxt_05_sub_02__authentic` | Real | Real | probe | probe→trufor | 0.000126 | 0.0508 | Y |
| `columbia__nikond70_05_sub_02__authentic` | Real | Real | probe | probe | 0.005417 | 0.4621 | Y |
| `columbia__nikond70_08_sub_01__authentic` | Real | Real | probe | probe | 0.217249 | 0.3485 | Y |
| `columbia__kodakdcs330_02_sub_01__authentic` | Real | Real | probe | probe | 4.4e-05 | 0.7361 | Y |
| `columbia__nikond70_11_sub_04__authentic` | Real | Real | probe | probe | 0.013909 | 0.1586 | Y |

- 新增真图 Fake 误报：**0/10**（无）。
- 新增真图 Uncertain：**0/10**（无）。

## 右边缘高响应真图（重点）

- `columbia__kodakdcs330_02_sub_01__authentic`：基线 **Real**，guard **Real**；首调 `probe`，guard 调用 `probe`，额外调用 +0。
- PROBE `4.4e-05`，独立 TruFor `0.7361`；guard 触发 1 次，跟进 ['concluded_without_new_measurement']。
- guard 报告：整图来源模型得分极低支持真实拍摄，局部无视觉异常且未测但无矛盾
- 该图 TruFor 的高响应主要在右边缘窄条和底部椅脚/轮子；guard 触发后模型**没有调用 TruFor**，仍判 Real。没有新增误报，但这也说明“高响应非内容区”没有被模型当作编辑证据。

## 为什么 0 张改判

- guard 在 7 张原漏检上全部触发；6 张补调了 TruFor，1 张（`nikond70_canonxt_sub_04`）以“无局部可疑区域”说明后直接维持 Real。
- 6 张补调的 TruFor 独立分数为 **0.8353–0.9999**，异常图/可靠性图也在编辑区给出高响应；但模型在报告里一致地以“高响应只是候选、没有具体内容变化证据”为由维持 Real。
- 这正是当前提示词的高门槛：它没有被高分直接推成 Fake，但也没有把“可靠区域的高响应 + 原图中的弱疑点”组合成足以判 Fake 的局部证据。因此 0 张改判不是 guard 没触发，而是模型对局部证据的采信标准没有改变。
- 代价是 +7 次调用、+154.4 s；收益是 0 张改判，真图 0 新增 Fake/Uncertain。按当前行为，不建议直接采用该 guard 作为默认快判规则。

## 首调路径

- 拼接图局部首调：基线 6/15 → guard 6/15；基线局部首调被保留 6/6。
- 逐图首调见 `per_image.csv` 的 `baseline_first_tool` / `guard_first_tool`；guard 只在模型准备判 Real 时追加检查，不改变首轮看图/选工具规则。

## 产物

- `fast_run_guard_20261201/{records.json,run_meta.json,traces/}`；
- `guard_comparison/{per_image.csv,comparison.json,report.md}`；
- `guard_run.log`；工具 `scripts/{run_columbia_dev_fast,analyze_columbia_guard}.py`。

## 边界

只跑 Columbia 15+10 开发集；未改专家、阈值、深判，未训练，FIRST LOOK 关闭。样本量小，不能外推总体性能。
