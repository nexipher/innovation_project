# §14.82 深判候选提示合并后 20 图汇总

## 基线与配置

- 代码：`exp/deep-local-hint` 的 `1a4ef0fb`（§14.81 最终去重版）。
- 复用：`merged_hint_five_v3` 的 5 张（P03 43821 edited/authentic、P08
  61270 edited、P09 63103 edited/authentic）。
- 补跑：其余 15 张，输出在
  `merged_hint_twenty_v3/remaining_fifteen/`。
- 20 张 AutoSplice JPEG-q95（5 明显 + 5 隐蔽，同源 authentic 对照）。
  Base Qwen3-VL-8B-Instruct non-thinking、greedy，PROBE/TruFor/PIM，同
  cache；FIRST LOOK=false，LAST CHECK=true，candidate_exclusion=on。
  模型从原图自主首调、补测和结案；掩码仅用于离线评分。
- 对照：§14.80 A（原深判）和 §14.80 B（去重前候选提示）。
- 15 张补跑 15/15 完成、0 failures，均 `model_concluded`。

## 总览

| 指标 | §14.80 A | §14.80 B | 合并 v3 |
|---|---:|---:|---:|
| 整图判对 | 13/20 | 13/20 | 13/20 |
| 编辑局部 Tampered | 7/10 | **9/10** | **8/10** |
| 总体判对 | 17/20 | 17/20 | 17/20 |
| 未编辑局部 Tampered 误报 | 0/10 | 0/10 | 0/10 |
| 弃权 | 1/20 | 1/20 | 1/20 |
| 定位 IoU（全部/已定位） | 0.487/0.487 | **0.689/0.689** | **0.637/0.637** |
| 调用总数/平均 | 45/2.25 | 46/2.30 | 45/2.25 |
| 总耗时 | 1482.0 s | 1662.6 s | 1399.5 s |
| 平均耗时 | 74.10 s | 83.13 s | 69.97 s |

## 分组

| 组 | 指标 | A | B | v3 |
|---|---|---:|---:|---:|
| 明显（10 图） | 整图判对 | 6/10 | 6/10 | 6/10 |
| 明显 | 编辑局部 Tampered | 4/5 | **5/5** | **4/5** |
| 明显 | 总体判对 | 9/10 | 9/10 | 9/10 |
| 明显 | 真图局部误报 | 0/5 | 0/5 | 0/5 |
| 明显 | 弃权 | 0/10 | 0/10 | 0/10 |
| 明显 | 定位 IoU | 0.528 | **0.761** | **0.655** |
| 明显 | 调用/平均 | 23/2.30 | 26/2.60 | 23/2.30 |
| 明显 | 平均耗时 | 69.37 s | 90.93 s | 67.78 s |
| 隐蔽（10 图） | 整图判对 | 7/10 | 7/10 | 7/10 |
| 隐蔽 | 编辑局部 Tampered | 3/5 | **4/5** | **4/5** |
| 隐蔽 | 总体判对 | 8/10 | 8/10 | 8/10 |
| 隐蔽 | 真图局部误报 | 0/5 | 0/5 | 0/5 |
| 隐蔽 | 弃权 | 1/10 | 1/10 | 1/10 |
| 隐蔽 | 定位 IoU | 0.446 | 0.616 | **0.620** |
| 隐蔽 | 调用/平均 | 22/2.20 | 20/2.00 | 22/2.20 |
| 隐蔽 | 平均耗时 | 78.83 s | 75.33 s | 72.16 s |

## 逐图对照

| 样本 | 组 | 真值 | A 整图/局部/总体 | B 整图/局部/总体 | v3 整图/局部/总体 | 调用数 A/B/v3 | IoU A/B/v3 | v3 耗时 |
|---|---|---|---|---|---:|---:|---:|
| P01 41242 edited | 明显 | Fake | Real/Tampered/Fake | Real/Tampered/Fake | Real/Tampered/Fake | 3/3/3 | 0.735/0.735/0.735 | 100.75 s |
| P01 41242 authentic | 明显 | Real | Real/Not/Real | Real/Not/Real | Real/Not/Real | 3/3/3 | —/—/— | 64.40 s |
| P02 42911 edited | 明显 | Fake | AI-generated/Tampered/Fake | AI-generated/Tampered/Fake | AI-generated/**Uncertain**/Fake | 3/3/**2** | 0.523/0.523/**0.000** | 52.19 s |
| P02 42911 authentic | 明显 | Real | AI-generated/Not/Fake | AI-generated/Uncertain/Fake | AI-generated/Not/Fake | 2/2/2 | —/—/— | 51.11 s |
| P03 43821 edited | 明显 | Fake | AI-generated/Not/Fake | AI-generated/Tampered/Fake | AI-generated/Tampered/Fake | 2/2/2 | 0.000/0.803/0.803 | 94.51 s |
| P03 43821 authentic | 明显 | Real | Real/Not/Real | Real/Not/Real | Real/Not/Real | 2/3/2 | —/—/— | 51.62 s |
| P04 44492 edited | 明显 | Fake | Real/Tampered/Fake | Real/Tampered/Fake | Real/Tampered/Fake | 2/3/3 | 0.486/0.841/0.841 | 91.44 s |
| P04 44492 authentic | 明显 | Real | Real/Not/Real | Real/Not/Real | Real/Not/Real | 2/2/2 | —/—/— | 52.93 s |
| P05 62791 edited | 明显 | Fake | AI-generated/Tampered/Fake | AI-generated/Tampered/Fake | AI-generated/Tampered/Fake | 2/3/2 | 0.896/0.901/0.896 | 61.73 s |
| P05 62791 authentic | 明显 | Real | Real/Not/Real | Real/Not/Real | Real/Not/Real | 2/2/2 | —/—/— | 57.17 s |
| P06 52626 edited | 隐蔽 | Fake | AI-generated/Tampered/Fake | AI-generated/Tampered/Fake | AI-generated/Tampered/Fake | 2/2/3 | 0.461/0.461/0.477 | 128.85 s |
| P06 52626 authentic | 隐蔽 | Real | Real/Not/Real | Real/Not/Real | Real/Not/Real | 2/2/2 | —/—/— | 53.42 s |
| P07 53560 edited | 隐蔽 | Fake | Real/Tampered/Fake | Real/Tampered/Fake | Real/Tampered/Fake | 3/2/2 | 0.870/0.896/0.896 | 63.19 s |
| P07 53560 authentic | 隐蔽 | Real | Real/Not/Real | Real/Not/Real | Real/Not/Real | 2/2/2 | —/—/— | 75.10 s |
| P08 61270 edited | 隐蔽 | Fake | AI-generated/Uncertain/Fake | AI-generated/Tampered/Fake | AI-generated/Tampered/Fake | 2/2/2 | 0.000/0.828/0.828 | 71.83 s |
| P08 61270 authentic | 隐蔽 | Real | AI-generated/Uncertain/Uncertain | AI-generated/Uncertain/Uncertain | AI-generated/Uncertain/Uncertain | 1/1/1 | —/—/— | 52.51 s |
| P09 63103 edited | 隐蔽 | Fake | Real/Not/Real | Real/Not/Real | Real/Not/Real | 2/2/2 | 0.000/0.000/0.000 | 59.65 s |
| P09 63103 authentic | 隐蔽 | Real | Real/Not/Real | Real/Not/Real | Real/Not/Real | 2/2/2 | —/—/— | 53.09 s |
| P10 67916 edited | 隐蔽 | Fake | Real/Tampered/Fake | Real/Tampered/Fake | Real/Tampered/Fake | 3/3/3 | 0.897/0.897/0.897 | 85.95 s |
| P10 67916 authentic | 隐蔽 | Real | Real/Uncertain/Real | Real/Uncertain/Real | Real/**Not**/Real | 3/2/3 | —/—/— | 78.05 s |

## 与 B 的变化

### P02 42911 edited（唯一编辑局部检出回退）

- B：`probe→trufor→pim`，局部 Tampered，IoU 0.523。
- v3：`probe→trufor`，局部 Uncertain，IoU 0；总体仍 Fake、整图仍
  AI-generated。
- 轨迹：v3 的合并提示在主候选 c1（TruFor mean 0.851/可靠性 0.656）后
  追加了复核新增 c2（bbox `[402, 117, 586, 250]`，mean 0.758/可靠性
  0.492），并写“这些候选只是证据引用，不是标签；仍按上述同区证据原则
  判断，不要求两位专家同时响应”。模型随后写“原图内容自然，无可见篡改
  痕迹”，直接判局部 Uncertain，没有调用同轮已提示可用的 PIM。
- B 的路径不同：B 先收到单独的「复核后候选核对提示」（c1/c2 + 完整
  候选策略，含“若候选判断是支持编辑，局部标签必须 Tampered，不能因为
  看不出内容变化而保留 Uncertain”），再收到 PIM 复核提示，实际调用
  PIM；PIM 在 c1 同区返回 mean 0.918/可靠性 0.683，最终局部 Tampered。
- 这是本轮唯一改变编辑局部检出的样本，直接导致 9/10→8/10、IoU
  0.689→0.637。

### 其他变化（不影响编辑检出与误报）

- P02 42911 authentic：B 局部 Uncertain→v3 Not tampered。v3 TruFor
  0.729 但可靠性仅 0.393，未调 PIM；总体仍 Fake，非 Tampered 误报。
- P10 67916 authentic：B 局部 Uncertain→v3 Not tampered；v3 多调 PIM
  （PIM 0.929、无可靠性），模型以自然人群场景解释，总体 Real；非
  Tampered 误报。
- P05 62791 edited：B 调 PIM、v3 未调；局部仍 Tampered，IoU
  0.901→0.896。
- P06 52626 edited：B 未调 PIM、v3 调 PIM；局部仍 Tampered，IoU
  0.461→0.477。
- P03 43821 authentic：B 调 PIM、v3 未调；结论不变。
- P03 43821 edited、P08 61270 edited：局部 Tampered 保住，IoU 0.803、
  0.828；P09 63103 edited 仍漏检，IoU 0。

## 候选提示计数

- 20 条 trace 共有 25 次局部专家返回（TruFor/PIM）。
- 22 次返回出现 1 条「深判局部证据提示」；0 次出现 2 条及以上；0 条
  单独的「复核后候选核对提示」。
- 剩余 3 次返回没有候选提示：P04 44492 authentic、P05 62791 authentic、
  P07 53560 authentic。三张的 TruFor 分数分别为 0.154、0.123、0.079，
  `candidate_regions` 为空，按现有逻辑没有可投递的局部候选；不是提示
  重复或遗漏。
- 20 张的 `candidate_followup_hints` 与合并后的
  `deep_local_evidence_hints` 轨迹均保留。

## 结论与合并建议

- 去重版机械上达到目标：同一次局部返回最多一条候选提示，没有单独的
  复核候选提示，候选/复核轨迹保留；真图局部 Tampered 误报仍 0/10；
  整图、总体、弃权与 A/B 完全一致。
- 但未保住 B 的局部指标：编辑局部 Tampered 9/10→8/10，平均 IoU
  0.689→0.637；唯一回退是 P02 42911 edited。原因是合并提示追加复核新增
  c2 后，模型把“肉眼无可见改动”当作保留 Uncertain 的理由，并未补调
  PIM；B 的单独复核提示里的强证据规则和随后 PIM 调用避免了这一点。
- **不建议按当前 `1a4ef0fb` 直接合入 main。** 如果目标是保住 B 的
  9/10 和 0.689，需要先修 P02 类“复核新增第二候选 + 未补测 PIM”路径；
  本轮未改代码，等确认后再做定向修复并复跑 P02 与 5 图回归。
- 若接受 8/10、0.637 的取舍，v3 的成本更低：调用 45（B 46，A 45），
  总耗时 1399.5 s（B 1662.6 s，A 1482.0 s），平均 69.97 s。但按本轮
  设定目标，仍建议先修再合并。

## 轨迹与数据

- 合并 20 图记录：`merged_hint_twenty_v3/records.json`
- 复用 5 图 trace：`merged_hint_five_v3/traces/`
- 补跑 15 图 trace：`merged_hint_twenty_v3/remaining_fifteen/traces/`
- 三向逐图 JSON：`comparison_twenty_v3/per_image.json`
- A vs v3、B vs v3 的机器报告：
  `comparison_twenty_v3/{a_vs_c,b_vs_c}/report.md`
