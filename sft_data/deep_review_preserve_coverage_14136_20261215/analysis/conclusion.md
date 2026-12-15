# §14.136 结论摘要

## 核心结论

1. **权限冲突修复与 main 调查行为保持均达成**：从 §14.135 选择性迁入统一复核动作权限、只读 `review_action_permission_audit`/`candidate_adoption_audit`、相关测试/分析工具；保留 main 证据覆盖判断、系统提示、阈值/候选强度、工具选择、review_notes 合并与最终标签门；未使用 §14.135 的 action-free coverage 文案或通用弱化 footer。旧 §14.130 5 个“复核允许调用但下一轮 final”冲突轮（含 4 已知例 + 045 edited）→ C **0**；C 102 复核轮（96 允许补测/6 只重写，模型实际补测 67 轮/56 样本、重写 35 轮、0 拒绝、0 协议不匹配），83 轮 normal 主路径保留 main 原措辞，13 轮 normal local_closing 仅做必要冲突适配并保留全部修正，6 轮 final 无调用提示，通用弱化 footer 0。
2. **12 张代表样本验证通过**：`valid12/` 12/12、0 failure、0 冲突、0 仅 PROBE、12/12 局部专家覆盖；C 与 A 在 11/12 结果一致，026 edited 由 A 的 Fake/Uncertain 改善为 C Fake/Tampered（局部 T/both 正确），无退化样本；B 对照仅 1/12 等覆盖差。
3. **完整 60 图回归（A §14.130 → B §14.135 → C §14.136）**：

| 指标 | A | B | C |
|---|---:|---:|---:|
| 总体判对 | 53/60 | 48/60 | **52/60** |
| 弃权 / 判错 | 3 / 4 | 8 / 4 | **3 / 5** |
| 真图 FP | 2/24 | 1/24 | **3/24** |
| Fake 检出 | 33/36 | 29/36 | **33/36** |
| 局部 T | 9/18 | 3/18 | **10/18** |
| 局部 FP | 4/42 | 0/42 | **6/42** |
| both | 36/60 | 5/60 | **37/60** |
| bbox / pixel IoU | .3540 / .3169 | .1640 / .1423 | **.3899 / .3465** |
| 专家调用 / PIM / 双局部样本 | 126 / 9 / 9 | 78 / 4 / 4 | **134 / 17 / 17** |
| 局部专家覆盖 / 编辑图覆盖 | 60/60 / 18/18 | 17/60 / 6/18 | **60/60 / 18/18** |
| 仅 PROBE 结案 | 0 | 43 | **0** |
| 复核权限冲突 | 5 | 0 | **0** |
| coverage failed / joint issues | 2 / 3 | 44 / 47 | **3 / 4** |
| 截断 / 重试 / exhausted | 4 / 7 / 0 | 11 / 13 / 0 | **4 / 7 / 0** |
| 耗时 s | 7509.5 | 6244.2 | **7763.4** |

- C 相对 A 仅 3 张变化：026 edited 局部 Tampered 改善（A Fake/Uncertain→C Fake/Tampered）；Firefly 20aff4 新增局部 FP（PIM-only 0.925 强响应采纳，Fake/Uncertain→Fake/Tampered）；MNW 0879 新增真图 FP（无强候选仍判 Tampered，Real/Uncertain→Fake/Tampered）。其余 57/60 verdict/local 与 A 相同。C 相比 B：verdict 变化8、局部变化43、both 5→37、局部覆盖17→60、coverage failed44→3，局部调查能力明显恢复。
- 候选审计：164 候选/58 样本；强候选 18/17 样本，采纳 11（61.1%）/10 样本（58.8%）高于 A 的 9/17（52.9%）/8 样本（50%）；其中 7 候选/7 个真 Tampered 正确采纳，4 候选/3 个未编辑样本误采纳（SD15 两候选、Firefly PIM-only、026 original 水印）；强候选未采纳 7（41587e/44747e 两真编辑 + 5 未编辑）；无强候选仍 Tampered 6（3 真编辑 67476e/016e/024e + 3 FP Glide/Columbia04 auth/MNW0879）；复核后无新证据降级事件 1（026e 中间降级，经后续 coverage retest 恢复 Tampered，最终降级 0；B 最终降级 2）；未完成局部调查直接结案 0/60（B 启发式 43/60）。审计字段完整、不改变行为。
- 18 编辑图漏检 8：类别1 未调用局部专家 0；类别2 调用未命中 3（63067e/51724e/55762e）；类别3 命中但弱 3（canonxt15e/045e/110e）；类别4 强命中未采纳 2（44747e/41587e）；类别5 最终降级 0（026e 已恢复）；类别6 0。相对 A（9 漏）仅恢复 026e，其余一致；相对 B 12 张未调用/降级全部恢复。42 未编辑图局部 FP 6：A 原4（SD15 强边界、Glide PIM-only、026 original 水印、Columbia04 auth 非强）+ C 新2（Firefly PIM-only 强档、MNW0879 非强仍 Tampered）；专家侧误报与模型/阈值非强采纳混合，详细分工建议见报告 §7。

## 合入建议

**建议合入 main（有条件）**：核心工程冲突已修复，main 覆盖语义/提示/工具自主性保持，局部调查覆盖恢复（60/60）、局部 T/both/IoU 均较 A 提升，调用仅 +8/PIM +8、耗时 +3.4%，无协议违规/截断回退。需在合并说明中记录总体 53→52、真图 FP2→3、局部 FP4→6（集中于新增 MNW0879 与 Firefly 20aff4，及原 026 original/Columbia04auth 旧 FP）；若团队要求总体不降，建议先复核这两例的模型采纳/PIM-only 强档后再合入。本轮未合并 main。

## 产物

`sft_data/deep_review_preserve_coverage_14136_20261215/`（run_config、samples、valid12、batch1/2 records/traces/run_meta、analysis 全套）；脚本 `scripts/{run_deep_review_preserve_14136.py,analyze_valid12_14136.py,analyze_14_136.py,render_14_136_reports.py,audit_prompt_text_14136.py}`；测试 `tests/test_deep_review_preserve_coverage_14136.py`。
