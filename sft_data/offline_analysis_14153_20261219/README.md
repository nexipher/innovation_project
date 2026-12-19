# §14.153 §14.152 完整60图离线错例分析

- 报告：`analysis/report.md`；汇总数据：`analysis/summary.json`。
- 文件：`fp8_analysis.json` / `fp8_per_image.csv` / `fp8_candidates.csv` / `fp8_timeline_turns.csv`（8张局部误报逐图）；`positive_pairs.json/csv`（正例配对）；`stop60_analysis.json` / `stop60_per_image.csv`（60图停止/补测）；`label_conflict_analysis.json` / `label_conflict_sub13_timeline.csv`（标签冲突时间线）；`strong_before_pim.json/csv`；`audit_continue_needed_events.json/csv`；`issue_matrix.json/csv`、`sft_plan.csv`。
- 核心结论：8张未编辑局部FP为水印3（081/026/016 original）、生成伪影/人脸/手臂3（SD15/Firefly 20af/dfe5）、真实照片自然主体2（9e37/62b）；A/B/C FP数3/6/8。完整60：首调后1次调用即finish 36/60（probe34、trufor2、pim0）；首裁前≥2调用24/60；首次finish目标未测48/60；LAST CHECK返回39样本/50次，后补测37样本/61次；19条文字-动作矛盾（全为局部未测却finish）。标签冲突：sub13 edited 4次formal verdict后turn9 budget_exhausted validation_failed、synthesis skipped；其余59张成功修正2张（sub18 edited、eb016 edited）。
- 分类结论：A 工程 P0（标签冲突预算/纠正轮、finish/覆盖去重、bbox grounding）；B 最小提示（非强同区/PIM独立强约束、停止双目标冲突、水印语义）；C SFT（低PROBE与局部Tampered规则、证据校准/跨区/选择性采纳/停止）；D 专家/数据局限（水印/生成伪影/自然主体）；不建议把 §14.152 直接固定为 SFT 唯一候选基线，先修 P0/P1 后复测60再评估。
- 边界：只离线分析，不改运行时、不SFT/200图、不合并main。
