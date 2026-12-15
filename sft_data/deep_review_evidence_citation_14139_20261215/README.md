# §14.139 最终证据引用一致性修复交付

- 分支：`codex/deep-review-preserve-coverage`（运行提交 `d8ebbb35`；未合并 main）
- 模型：Qwen3-VL-8B-Instruct Base（revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`）、BF16、greedy、non-thinking、`max_new_tokens=2048`
- 配置：FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true、PROBE/TruFor/PIM、匿名证据路径、同 baseline60 缓存
- 提示未改：deep 44,752 chars / `bfe6923235173c17`；fast 27,754 chars / `7d4bfa117fab7a84`

## 目录

- `run_config.json`：配置、对照与 8 样本清单
- `samples_focus8.json`：8 个专项样本
- `focus8/`：8 样本运行结果（records、traces、run_meta、prompt、failures、run.log）
- `analysis/report.md`：代码修改、回放、8 样本验证、相对 main 差异与合并准备
- `analysis/conclusion.md`：结论、剩余问题与合入建议
- `analysis/focus8_comparison.json` / `.md`：逐样本 §14.138 vs §14.139 证据归属、引用、校验反馈、最终输出
- `analysis/trace_replay.json` / `.md`：§14.138 60 图真实 trace 回放与 12 项反事实/合法边界验证

## 结果摘要

- 8 样本：verdict/local 与 §14.138 全部一致；仅 016 original 经结构化引用纠错（轮次 5→6，`pass_after_correction`），suspicious_regions 从错误合并双 ID 拆为 TruFor c1 + PIM c4 两个独立区域；0 失败、0 协议违规、0 最终标签冲突。
- 真实 trace 回放：60 图仅 016 original 命中 `text_structured_same_region_conflict`；12 项反事实/合法边界全部通过。
- 全量测试：`1912 passed, 6 skipped`（87.47s）。
- 建议：§14.139 引用修复可合入；整个实验分支因 §14.138 全60总体/Fake/局部T/IoU回退尚未重跑验证，不建议无条件直接合入 main。详见 `analysis/conclusion.md`。
