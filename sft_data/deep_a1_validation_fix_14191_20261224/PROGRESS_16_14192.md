# §14.192 A1-Fix 16 图阶段（节点 2）

- 运行：A1-Fix runtime commit `9b9f8227`（d1d347cf + §14.191 校验/归属修复）；vLLM `0.35.0`（`/root/autodl-tmp/vllm_env_14164/bin/vllm`，命令行显式指定）；Qwen3-VL-8B-Instruct@0c351dd0/BF16/并发4/Prefix Cache on/Batch Invariance on/FLASH_ATTN/seed0/同专家与 probe 缓存；16/16 完成，failures=0，OOM=0，wall=588.229s（runner wrapper 642.48s含服务器启动/采样）。
- 对照 A1 original（d1d347cf 独立运行，§14.189 real_compare/A1_16）：
  - **首轮/模型输出**：16/16 初始 user 消息逐字相同；16/16 首个 assistant 输出逐字相同；16/16 完整 conversation 逐字相同；divergence_cause 全部 `identical`；16/16 verdict/local/report 逐字相同；无纠正/校验差异。
  - **结案/状态**：16/16 `verdict_accepted=true`，`failure_category=none`，validation_failed 0，synthesis 16/16 completed；A1-Fix 输出与 A1 原版完全一致。
  - **检测（raw=formal，均16图）**：overall 13/16，local 9/16，TP6/FP3/FN2/Uncertain2，precision .6667/recall .75/F1 .7059，loc_hit 4/18?（分母edited 8，loc_hit 4/8），bbox IoU .4159，mask IoU .3251，both_correct 9。与 A1 original 16 完全一致（不重复计算检测门禁；任务规定16阶段无检测门禁，继续运行 remaining44）。
  - **成本**：elapsed total 2083.306s（mean 130.21），model turns 66（mean4.12），expert calls32（mean2），investigation input 1,092,677 / generated 25,502，synthesis input 136,385 / generated3,527；与 A1 original 16 对应值一致（输入/生成 token 逐项相同），说明本轮工程修复不影响干净轨迹的推理行为与成本。
- 结论：16图工程正常；A1-Fix 运行时代码冻结不变，继续 remaining44 batch1（22）与 batch2（22）。产物：`A1Fix_60/16/`（records/traces/run_meta/perf/gpu/logs）、`analysis_60/summary.json`（16阶段快照）、`progress.jsonl`。
