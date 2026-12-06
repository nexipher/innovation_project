# §14.81 深判候选提示合并后 5 图回归

## 配置

- 对照：§14.80 B 组（`B/records.json`，深判局部证据候选提示）。
- 本轮：`exp/deep-local-hint`，在 `44255ab` 基础上把复核返回后的候选核对
  提示并入深判局部证据提示，并对与主候选相同的复核候选去重。
- 5 张 AutoSplice JPEG-q95：P03 43821 edited/authentic、P08 61270 edited、
  P09 63103 edited/authentic。Base Qwen3-VL-8B-Instruct non-thinking、
  greedy，PROBE/TruFor/PIM，同 cache；FIRST LOOK=false，LAST CHECK=true，
  candidate_exclusion=on。掩码与配对只用于离线评分。

## 合并实现

- 深判不再单独发送「复核后候选核对提示」；`_deep_local_evidence_note`
  读取同一次局部专家返回的 `candidate_followup_hint`，把复核后新增/更新
  候选并入同一条「深判局部证据提示」。
- 提示保留本次主要候选的 ID、bbox、来源、平均响应、同区可靠性和高响应
  面积；若复核候选与主候选 ID 和 bbox 相同，只写“本次为复核后返回，
  主要候选同上”，不重复列一遍。仅真正新增/更新（ID 或 bbox 不同）的
  候选追加到同一条提示。
- 候选和复核轨迹仍写入 `deep_local_evidence_hints` 的
  `followup_candidates` / `followup_candidate_ids`，以及
  `candidate_followup_hints`；快判路径、LAST CHECK 触发条件、证据引用
  校验和工具选择未改。

## 迭代记录

- v1：把完整 `CANDIDATE_EVIDENCE_POLICY_CN` 并入合并提示。P03 43821
  edited 局部 Tampered→Uncertain，P09 63103 authentic 局部
  Not→Tampered、总体 Fake（新增真图误报）；否决。
- v2：去掉完整策略，但重复列出与主候选相同的 c1。P03 43821 edited
  局部 Tampered→Not tampered；否决。
- v3：对与主候选相同的复核候选去重，只在复核返回时注明“主要候选同上”。
  本轮采用。

## 总览（5 张）

| 指标 | §14.80 B | 合并 v3 |
|---|---:|---:|
| 整图判对 | 3/5 | 3/5 |
| 编辑局部 Tampered | 2/3 | 2/3 |
| 总体判对 | 4/5 | 4/5 |
| 未编辑局部 Tampered 误报 | 0/2 | 0/2 |
| 弃权 | 0/5 | 0/5 |
| 定位 IoU（全部/已定位） | 0.544/0.544 | 0.544/0.544 |
| 调用总数/平均 | 11/2.20 | 10/2.00 |
| 总耗时 | 335.5 s | 330.7 s |
| 平均耗时 | 67.11 s | 66.14 s |

## 逐图

| 样本 | 真值 | B 整图/局部/总体 | v3 整图/局部/总体 | B 调用 | v3 调用 | B 耗时 | v3 耗时 | B IoU | v3 IoU |
|---|---|---|---|---|---|---|---:|---:|---:|---:|
| P03__43821__edited | Fake | AI-generated/Tampered/Fake | AI-generated/Tampered/Fake | probe→trufor | probe→trufor | 62.52 s | 94.51 s | 0.803 | 0.803 |
| P03__43821__authentic | Real | Real/Not tampered/Real | Real/Not tampered/Real | probe→trufor→pim | probe→trufor | 90.65 s | 51.62 s | — | — |
| P08__61270__edited | Fake | AI-generated/Tampered/Fake | AI-generated/Tampered/Fake | probe→trufor | probe→trufor | 73.01 s | 71.83 s | 0.828 | 0.828 |
| P09__63103__edited | Fake | Real/Not tampered/Real | Real/Not tampered/Real | probe→trufor | probe→trufor | 55.63 s | 59.65 s | 0.000 | 0.000 |
| P09__63103__authentic | Real | Real/Not tampered/Real | Real/Not tampered/Real | probe→trufor | probe→trufor | 53.72 s | 53.09 s | — | — |

5 张标签与 §14.80 B 完全一致，IoU 完全一致；调用 11→10，总耗时
335.5→330.7 s。差异来自 P03 authentic：B 额外调用 PIM（90.65 s），v3
未调用（51.62 s）；P03 edited 本身 62.52→94.51 s，两者基本抵消。

## 提示计数

- 5 条 trace 均为：每次局部专家返回 1 条「深判局部证据提示」，
  0 条单独的「复核后候选核对提示」。
- 每张图的 `candidate_followup_hints` 仍保留 1 条，合并后的
  `deep_local_evidence_hints[0].followup_candidate_ids` 与之一致。
- P03 43821 edited/authentic、P08 61270 edited 的复核候选与主候选相同，
  提示写“本次为复核后返回，主要候选同上”；P09 63103 两张有新增 c2，
  提示在主候选 c1 后追加 c2，仍只有一条提示。

## 逐图结案理由

### P03 43821 edited（局部保住）

- TruFor c1 `[0, 266, 902, 578]`，平均响应 0.887，同区可靠性 0.659。
- v3 模型：热区覆盖蛋糕主体，原图内容完整、无明显添加/删除/替换；
  但无具体结构能解释该响应，按同区证据原则判局部 Tampered，总体 Fake。
- 与 B 的结论、候选框一致；说明去重后的合并提示没有再把“看不出改动”
  变成排除强响应的理由。

### P08 61270 edited（局部保住）

- TruFor c1 `[125, 315, 344, 506]`，平均响应 0.958，同区可靠性 0.894。
- v3 模型：原图该区域无具体结构能解释该响应，判局部 Tampered，总体 Fake。
- 与 B 一致，IoU 0.828。

### P09 63103 edited（仍漏检）

- TruFor c1 `[151, 152, 458, 613]`，平均响应 0.921，同区可靠性 0.942；
  复核新增 c2 `[440, 160, 445, 168]`，平均响应 0.510，可靠性 0.782。
- v3 模型仍写“原图内容自然，该响应可解释为自然现象（如纹理或光照变化）”，
  判局部 Not tampered、总体 Real。与 B 相同，仍是已知反例。
- 合并提示已把 c2 并入同一条，但没有改变该图的判读；问题仍在
  “高响应 + 高可靠 + 无具体同区反证”与“看不出改动”的冲突。

### P03 43821 authentic / P09 63103 authentic（无新增局部误报）

- P03 authentic：TruFor 分数 0.2344，低于阈值，局部 Not tampered，
  总体 Real；v3 未调 PIM，B 调了 PIM，结论相同。
- P09 authentic：TruFor 分数 0.3765，同区可靠性 0.436，局部 Not tampered，
  总体 Real；无新增局部 Tampered 误报。

## 验证

- 定向：`tests/test_deep_local_hint.py` + `tests/test_candidate_followups.py`
  25 passed。
- 深判相关 73 passed；全量 `pytest -q` 1803 passed, 4 skipped，1 项既有
  `variants_g7_b1` 归档路径检查失败（worktree 未链接该数据，与本次无关）。
- 5 图运行 5/5 完成、0 failures，均 `model_concluded`。

## 结论

- 合并后每次局部返回只有一条候选提示，候选与复核轨迹仍在；5 图标签和
  定位与 §14.80 B 一致，P03/P08 局部检出保住，P09 仍漏检，两张原图无
  新增局部误报。
- 调用 11→10、总耗时 335.5→330.7 s；主要成本变化是 P03 authentic 不再
  补调 PIM。
- 本轮停在提示合并与 5 图回归；不合并 main、不改快判、不启动 SFT。

## 轨迹

- 合并 v3：`sft_data/deep_local_hint_20261206/merged_hint_five_v3/traces/`
- §14.80 B：`sft_data/deep_local_hint_20261206/B/traces/`
- 逐图 JSON：`sft_data/deep_local_hint_20261206/comparison_v3/per_image.json`
