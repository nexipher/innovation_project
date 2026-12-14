# §14.127 深判新 Base 60 图回归

状态：**60/60 已完成，0 runtime failures；本轮不合并 main。** 总体 53/60、弃权 4、真图 FP 1/24、局部 T 8/18、局部 FP 3/42、IoU 0.3432、同时判对 32/60、调用 133；相对 main 总体持平，但局部 T/同时判对/IoU 略低；相对 §14.113.2 总体 +2，但局部 T 与同时判对下降。完整结论见 `analysis/conclusion.md`。

- 分支：`codex/deep-base-integration`（从 `origin/main` `c6a644dc` 建立）
- 基线：§14.113.2 runtime `9787587f`
- 本轮整合提交：`d0484039`（14.113.2 + 14.113.1 + 14.117 basename + 14.121 最终标签校验 + 14.124 专家候选裁剪）
- 快判隔离提交：`0dd290dc`（把 basename/候选裁剪限定到 deep，快判恢复 main 投递；不参与本评测）
- 批次运行时：batch1 于 2026-12-12 19:20:10 启动（`d0484039`）；batch2 于 batch1 结束后启动（`0dd290dc`）。两批 deep 行为一致；batch1 启动早于 `cde5813c`，records 无 `suspicious_regions`，分析从 trace 读取。`run_meta.git_commit` 是批次结束时的 HEAD，不是启动版本。
- 模型：Qwen3-VL-8B-Instruct `0c351dd0`，原版 Base，无 LoRA，BF16，greedy/non-thinking，max_new_tokens=1024
- 工具：PROBE/TruFor/PIM；FIRST LOOK off，LAST CHECK on，candidate_exclusion on；context margin 0
- 数据：原 60 张 JPEG-q95 开发图，五数据集各 12；复用 baseline60 专家缓存，只重跑 MLLM 决策
- 产物：`batch1/`、`batch2/`（records/traces/run_meta/prompt）、`analysis/`（summary/per_image/per_image.csv/changes/pim_cases/report/cases/errors/conclusion）、`run_config.json`
- 历史 records 只读取不重跑；来源见 `analysis/history_manifest.json`。
