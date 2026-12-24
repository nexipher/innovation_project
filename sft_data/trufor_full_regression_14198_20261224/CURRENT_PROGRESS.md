# §14.198 当前进度

- 更新时间：2026-12-25T00:10:16+08:00
- 分支：`codex/trufor-evidence-adoption`；正式基线 `baseline-14.196`=`e2ee3d4f`（main 未变）
- 当前阶段：Stage 3 `cross80_fast_A0_A1` 已完成（136/136 新会话，复用24）；下一阶段 Stage 4 待启动
- 新运行总计：268/336（Stage1 88 + Stage2 44 + Stage3 136）；复用 224；预计剩余：Stage4 68
- Stage3 阶段结果：A0 46/76（60.53%，系统失败1，Real FP1，PIM23，calls2.158）→ A1 46/76（60.53%，系统失败4，Real FP0，PIM1，calls1.882）；raw 46→48；retries150→102；真图FP 1→0
- 累计阶段完成：Stage1/2/3 均已完成；Stage4 跨域深判 B1 待运行（约45–55分钟）
- GPU峰值：40489 MB；推理失败：0；异常：无（Stage3 曾因批次名映射脚本错误即时修复后重跑，无样本完成/污染）
- 阶段详细：`analysis/stage3_cross80_fast.json`；事件见 `run.log`，序列见 `progress.jsonl`/`sequence_status.json`
