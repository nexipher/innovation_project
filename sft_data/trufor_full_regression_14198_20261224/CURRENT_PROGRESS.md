# §14.198 当前进度

- 更新时间：2026-12-24T22:34:31+08:00
- 分支：`codex/trufor-evidence-adoption`；正式基线 `baseline-14.196`=`e2ee3d4f`（main 未变）
- 当前阶段：Stage 1 `orig60_fast_A0_A1` 已完成（88/88 新会话，复用32）；下一阶段 Stage 2 待启动
- 新运行总计：88/336；复用 224；预计剩余：Stage2 44 + Stage3 136 + Stage4 68 = 248
- Stage1 阶段结果：A0 52/60（86.67%，系统失败2）、A1 52/60（86.67%，系统失败2），raw正确52→54；调用98→90，PIM10→0，retries120→90
- GPU峰值：40653 MB；推理失败：0；异常：无
- 阶段详细：`analysis/stage1_orig60_fast.json`；事件见 `run.log`，序列见 `progress.jsonl`/`sequence_status.json`
