# §14.80 深判局部证据候选提示 A/B

## 基线与分支

- 基线 main：`de87114`（已含快判合并与历史补齐）。
- 实验分支：`exp/deep-local-hint`，B 组只改 `state_machine/controller.py` 的
  深判局部证据投递：TruFor/PIM 返回后加一条基于本次主要候选的系统提示，
  相同返回只提示一次。
- A 组为基线深判流程，B 组为候选提示版本；A/B 都保持现有 LAST CHECK、
  证据引用校验、candidate_exclusion 和工具选择逻辑。

## 配置

- 10 对 AutoSplice（5 明显 + 5 隐蔽），每对同源 authentic 对照，共 20 张
  JPEG-q95。整图真值均为 Real；编辑图局部 Tampered、总体 Fake，未编辑图
  局部 Not tampered、总体 Real。
- Base Qwen3-VL-8B-Instruct，non-thinking，greedy；PROBE/TruFor/PIM；
  同 cache；FIRST LOOK=false，LAST CHECK=true，candidate_exclusion=on；
  每次只输入一张图，模型自主首调、补测和结案。
- 配对、组别和掩码只用于离线评分。

## 总览

| 指标 | A | B |
|---|---:|---:|
| 整图判对 | 13/20 | 13/20 |
| 编辑局部 Tampered | 7/10 | **9/10** |
| 总体判对 | 17/20 | 17/20 |
| 未编辑局部 Tampered 误报 | 0/10 | 0/10 |
| 弃权 | 1/20 | 1/20 |
| 定位 IoU（全部/已定位） | 0.487/0.487 | **0.689/0.689** |
| 调用总数/平均 | 45 / 2.25 | 46 / 2.30 |
| 平均耗时 | 74.10 s | 83.13 s |
| 总耗时 | 1481.96 s | 1662.61 s |

## 分组

| 组 | 指标 | A | B |
|---|---|---:|---:|
| 明显（10 图） | 整图判对 | 6/10 | 6/10 |
| 明显 | 编辑局部 Tampered | 4/5 | **5/5** |
| 明显 | 总体判对 | 9/10 | 9/10 |
| 明显 | 真图局部误报 | 0/5 | 0/5 |
| 明显 | 弃权 | 0/10 | 0/10 |
| 明显 | 定位 IoU | 0.528 | **0.761** |
| 明显 | 调用/平均 | 23 / 2.30 | 26 / 2.60 |
| 明显 | 平均耗时 | 69.37 s | 90.93 s |
| 隐蔽（10 图） | 整图判对 | 7/10 | 7/10 |
| 隐蔽 | 编辑局部 Tampered | 3/5 | **4/5** |
| 隐蔽 | 总体判对 | 8/10 | 8/10 |
| 隐蔽 | 真图局部误报 | 0/5 | 0/5 |
| 隐蔽 | 弃权 | 1/10 | 1/10 |
| 隐蔽 | 定位 IoU | 0.446 | **0.616** |
| 隐蔽 | 调用/平均 | 22 / 2.20 | 20 / 2.00 |
| 隐蔽 | 平均耗时 | 78.83 s | 75.33 s |

## 逐图变化

| 样本 | A 整图/局部/总体 | B 整图/局部/总体 | 变化 |
|---|---|---|---|
| P01 41242 edited | Real/Tampered/Fake | Real/Tampered/Fake | 无 |
| P01 41242 authentic | Real/Not/Real | Real/Not/Real | 无 |
| P02 42911 edited | AI-generated/Tampered/Fake | AI-generated/Tampered/Fake | 无 |
| P02 42911 authentic | AI-generated/Not/Fake | AI-generated/**Uncertain**/Fake | 局部 Not→Uncertain |
| P03 43821 edited | AI-generated/Not/Fake | AI-generated/**Tampered**/Fake | **局部挽回**，IoU 0→0.803 |
| P03 43821 authentic | Real/Not/Real | Real/Not/Real | B 多调 PIM |
| P04 44492 edited | Real/Tampered/Fake | Real/Tampered/Fake | B 多调 PIM，IoU 0.486→0.841 |
| P04 44492 authentic | Real/Not/Real | Real/Not/Real | 无 |
| P05 62791 edited | AI-generated/Tampered/Fake | AI-generated/Tampered/Fake | B 多调 PIM，IoU 0.896→0.901 |
| P05 62791 authentic | Real/Not/Real | Real/Not/Real | 无 |
| P06 52626 edited | AI-generated/Tampered/Fake | AI-generated/Tampered/Fake | 无 |
| P06 52626 authentic | Real/Not/Real | Real/Not/Real | 无 |
| P07 53560 edited | Real/Tampered/Fake | Real/Tampered/Fake | B 少调 PIM，IoU 0.870→0.896 |
| P07 53560 authentic | Real/Not/Real | Real/Not/Real | 无 |
| P08 61270 edited | AI-generated/Uncertain/Fake | AI-generated/**Tampered**/Fake | **局部挽回**，IoU 0→0.828 |
| P08 61270 authentic | AI-generated/Uncertain/Uncertain | AI-generated/Uncertain/Uncertain | 无 |
| P09 63103 edited | Real/Not/Real | Real/Not/Real | 仍漏检，IoU 0 |
| P09 63103 authentic | Real/Not/Real | Real/Not/Real | 无 |
| P10 67916 edited | Real/Tampered/Fake | Real/Tampered/Fake | 无 |
| P10 67916 authentic | Real/Uncertain/Real | Real/Uncertain/Real | B 少调 PIM |

- 编辑局部 Tampered：7/10→9/10，新增 P03 43821（明显组）和 P08 61270
  （隐蔽组）；P09 63103 仍漏检。
- 未编辑局部 Tampered 误报：0/10→0/10；P02 authentic 局部由 Not 变
  Uncertain，但不是 Tampered 误报。
- 整图判对、总体判对、弃权均无变化；定位 IoU 从 0.487 提升到 0.689。
- 调用 45→46（+1），平均耗时 74.10→83.13 s（+9.03 s，约 +12.2%）。

## 隐蔽编辑实际结案说明

### P06 52626（A/B 均局部 Tampered）

- B 合成：Probe 0.9583 判 AI-generated；TruFor 在 `[660, 503, 852, 740]`
  高响应 0.869、可靠性 0.784，支持局部 Tampered；未调 PIM。
- 这是 B 提示生效的正常路径：模型明确引用候选区域和可靠性。

### P07 53560（A/B 均局部 Tampered）

- B 合成：Probe 0.4016 判 Real；TruFor 在巴士车头火焰/烟雾区域
  `mean_response=0.9017`、`reliability=0.8242`，支持局部 Tampered；
  B 未调 PIM，仍判 Fake。
- 说明“整图来源独立判断，低 PROBE 不排除局部篡改”被正确执行。

### P08 61270（B 局部挽回）

- A：TruFor 高响应但局部 Uncertain，最终 Fake/Uncertain。
- B：提示候选 `[125, 315, 344, 506]`，mean 0.958、可靠性 0.894；模型写
  “原图中无具体结构可解释该响应，支持局部编辑或生成”，局部 Tampered，
  总体 Fake。IoU 从 0 到 0.828。
- 这是本轮最直接的“肉眼难以辨认具体改动，但专家支持区域 + 局部
  Tampered”案例。

### P09 63103（仍漏检）

- B 提示候选 `[151, 152, 458, 613]`，mean 0.921、可靠性 0.942；模型
  仍写“原图中该区域无明显编辑痕迹，无具体结构能解释该响应，因此判断为
  未被篡改……无具体反证支持编辑，故局部判为 Not tampered”。
- 与提示规则矛盾：高响应、高可靠、无具体反证，却仍判 Not。说明提示对
  “无明显可见变化”这一类样本仍未稳定改变判读。

## 结论

- B 的局部候选提示在不改变整图/总体/弃权、且不新增真图局部 Tampered
  误报的前提下，将编辑局部 Tampered 从 7/10 提到 9/10，定位 IoU 从
  0.487 提到 0.689；代价是 +1 次调用、平均耗时 +12.2%。
- 主要收益是 P03、P08 两处局部判读；P09 仍是反例，P02 authentic 的局部
  从 Not 变 Uncertain（不是 Tampered 误报）。
- 整图和总体没有净提升：本批编辑图总体本来就多已判 Fake，提示主要改善
  局部字段与定位，而不是总体标签。
- 本轮只做深判小批 A/B，不合并 main、不改快判、不启动 SFT；是否继续
  修 P09 类“无可见变化”判读，待确认。

## 轨迹

- A：`sft_data/deep_local_hint_20261206/A/traces/`
- B：`sft_data/deep_local_hint_20261206/B/traces/`
- 逐图 JSON：`sft_data/deep_local_hint_20261206/comparison/per_image.json`
- 指标报告：`sft_data/deep_local_hint_20261206/comparison/report.md`
