# §14.198 当前进度

- 更新时间：2026-12-25T01:01:31+08:00
- 分支：`codex/trufor-evidence-adoption`；正式基线 `baseline-14.196`=`e2ee3d4f`（main 未变）
- 当前阶段：**Stage 0–4 全部完成**（全部140图×4组=560位置完整：复用224，新运行336）；Stage 5 统一统计/工作台/报告进行中
- 新运行：336/336（A0 112、A1 112、B1 112；B0 全复用140）；推理失败0；OOM 0；GPU峰值约49GB
- Stage1 wall 1999.1s（orig60 fast，88新）；Stage2 1539.5s（orig60 deep，44新）；Stage3 3675.6s（cross80 fast，136新）；Stage4 2740.0s（cross80 deep，68新）
- 核心结果（合并有效136）：fast A0/A1 formal 均98/136（72.06%），raw 98→102，Real FP4→3，calls262→233，PIM33→1，retries270→192，系统失败3→6；deep B0→B1 formal94→85（69.12%→62.50%），系统失败0→8，local F1 .5000→.4949，loc_hit20→22/64，Real FP3→5，local FP5→9；B1仅强证据采纳/部分定位改善，整体不支持保留。
- 阶段详细：`analysis/stage1..4_*.json`、`analysis/summary*.json`；最终报告/工作台待提交。
