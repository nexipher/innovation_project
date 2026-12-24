# §14.198 当前进度

- 更新时间：2026-12-24T23:01:59+08:00
- 分支：`codex/trufor-evidence-adoption`；正式基线 `baseline-14.196`=`e2ee3d4f`（main 未变）
- 当前阶段：Stage 2 `orig60_deep_B0_B1` 已完成（44/44 新会话，复用76）；下一阶段 Stage 3 待启动
- 新运行总计：132/336（Stage1 88 + Stage2 44）；复用 224；预计剩余：Stage3 136 + Stage4 68 = 204
- Stage2 阶段结果：B0 51/60（85.00%，系统失败0，局部F1 .7222，loc_hit11/18）→ B1 46/60（76.67%，系统失败4，局部F1 .6487，loc_hit10/18）；raw B1 49/60；B1新增系统失败4需工程审计
- GPU峰值：37821 MB；推理失败：0；异常：无
- 阶段详细：`analysis/stage2_orig60_deep.json`；事件见 `run.log`，序列见 `progress.jsonl`/`sequence_status.json`
