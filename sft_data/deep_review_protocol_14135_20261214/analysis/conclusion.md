# §14.135 结论摘要

## 结论先行

1. **复核动作权限冲突已修复**：深判统一 `review_entries` → `_review_permission_decision` → 单一统一反馈结尾；每项检查只描述问题，允许动作只在结尾统一出现；控制器实际权限、提示、Parser/ Qwen normal/final 格式重试一致。旧 §14.130 实际 5 个“复核允许调用但下一轮 final”冲突轮（含用户 4 例 + `eb_gen_045_letter_style_outdoor__edited`），新 60 图 0 冲突、0 拒绝、0 文案/协议/结尾不一致；4 张已知冲突样本最终代码复跑 4/4 完成、0 failure，模型可自主补测（Columbia 15 authentic、EB 016 original）或重新结案（MNW 0808、EB 024 original）。
2. **只读候选/降级审计可用且不改变决策**：新 trace 写入 `candidate_adoption_audit` 与 `review_action_permission_audit`，按候选/裁决轮/复核轮保留原始文本、bbox/evidence、专家响应/可靠性、强候选/同区支持、允许动作/实际选择、新证据/无新证据降级。新运行 52 候选/17 样本；强候选 5/5 样本，采纳 3/5（60%，均为正确 Tampered；旧 9/17=52.94%）；未采纳 2（均未编辑：EB 016 original 水印排除、eb70b946 自然边缘解释，审计不判定语义对错）；无强候选仍 Tampered 0（旧 5）；复核后无新证据降级 2（026 edited coverage_review、016 edited local_closing）。
3. **完整 60 图回归出现重大行为回退，不建议直接合入 main**：

| 指标 | §14.130 旧 | §14.135 新 |
|---|---:|---:|
| 总体判对 | 53/60 | 48/60 |
| 弃权 | 3 | 8 |
| 真图 FP | 2/24 | 1/24 |
| Fake 检出 | 33/36 | 29/36 |
| 局部 T | 9/18 | 3/18 |
| 局部 FP | 4/42 | 0/42 |
| both | 36/60 | 5/60 |
| IoU bbox / pixel | .354 / .3169 | .164 / .1423 |
| 专家调用 / PIM | 126 / 9 | 78 / 4 |
| 带局部工具调用样本 | 60/60 | 17/60 |
| 截断 / 重试 / exhausted | 4 / 7 / 0 | 11 / 13 / 0 |
| 覆盖检查 failed | 2/60 | 44/60 |
| 耗时 s | 7509.5 | 6244.2 |

- 复核权限审计：91 轮复核（88 允许补测、3 只重写；模型实际补测 14 轮/12 样本、重写 77 轮；允许补测轮中 74/88 选重写）。统一权限去掉旧强制调用语气后，Base 模型大量跳过局部测量、直接 rewrite 保留未测/覆盖缺陷；局部 FP 0 与未编辑 local 正确 28→3、局部 Uncertain 14→51 同时出现，说明 FP 下降主要来自不测量/弃权而非判别力提升。
- 局部检出不足归因：18 编辑样本中 12/18 新运行无任何局部候选（模型不调局部工具；旧运行全部 18 有候选），3/18 有非强候选未采纳（专家证据强度不足），3/18 强候选正确采纳（Columbia 04/18/canonxt19 edited）。旧强候选未采纳（41587/44747/026e）本轮未进入局部工具路径。控制器方面，权限冲突虽清零，但允许 rewrite 后现有 LAST CHECK 去重/最终门不会强迫解决 `local_uncertain_without_trufor` 等实质覆盖问题（44/60 failed、47/60 joint issues）；local_closing 还造成 016 edited 无新证据 Tampered→Uncertain（旧正确→新错）。专家误报（旧 4 个局部 FP）本轮因未调用局部工具改为 Uncertain，不代表误报机制已解决。
- 4 图中 MNW 0808 与 EB 024 original 新模型选 rewrite（局部 Uncertain），Columbia 15 authentic 先 rewrite 后 retest trufor 再 final 重写（Real/Uncertain），EB 016 original normal 轮两次 retest（trufor、pim）保持 Uncertain/Not tampered；4 图均无权限冲突、无非法 local、审计字段完整。

## 后续建议

- **不建议当前直接合入 main**；保留 `codex/deep-review-protocol` 分支代码/测试/数据/审计。下一步在不改快判、不改阈值/预算前提下，先解决“normal 允许 rewrite 但实质覆盖缺口未修正仍被接受”的反馈/控制策略（或做提示精简/SFT 校准），再以相同匿名路径与配置重跑 60 图，验收需同时满足权限一致与局部覆盖/检出不明显回退；随后再决定合入。

## 产物索引

- 完整报告：`report.md`；逐图：`per_image.csv`；变化：`changes.md`；复核专项：`review_permission_audit.md`；候选审计：`candidate_adoption_audit.md`；重点错例：`focus_cases.md`；冲突4原文对照：`conflict4_comparison.md`；总 JSON：`summary.json`。
- 测试：`tests/test_deep_review_protocol_14135.py`；运行/分析脚本见 `scripts/`。
