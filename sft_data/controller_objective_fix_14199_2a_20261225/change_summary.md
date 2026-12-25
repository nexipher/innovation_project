# change_summary — §14.199.2a（V2 补修）

- 首版基于 `origin/main` `e2ee3d4f` 新建 `codex/controller-objective-validation-fix`（独立 worktree），修复 P0-1/P0-1补充/P0-2/P0-3/P0-4/P0-5/P0-6/P1-2；首版提交 `d03fa2fe`/`42a3ef48`/`c896c724`。
- **2026-12-25 补修（基于 `c896c724`，仅客观校验与统计）**：
  - 未调用专家阴性结果：`validation_pipeline._tool_claim_finding` 增加分句级条件、缺证据原因、显式规则复述（前缀尚未测量/未被调用 + 根据规则/系统提示 + 后缀不能否定 TruFor）豁免；前句真实状态/假设不豁免后句独立虚假声明；指定 5 允许/4 拒绝句与 TruFor/PROBE 同类覆盖。
  - 跨专家指代：`evidence_ledger._numbers_in` 继承/回指解析修复 F17-09（其响应 0.587 归 PIM c4；显式错误仍拒；等值歧义走 candidate audit）。
  - 字段归属：`_number_field_role` 将面积分数映射 `area_fraction`；可靠性 `<0.2` 不再误作规则阈值；描述性 why 与 validation feedback 带字段/候选/实际值（F17-07 c1=.002334/c2=.000565/c3=.00026）；`强支持(>0.8)` 规则语境避免误拒。
  - 统计/审核：V1 归档；summary 由 per-session CSV 生成并一致性断言；`false_reject` 实际填写 + `manual_review_needed`；原 28 条复核；V0/V1/V2 三版本对比；修正报告 514/515 不一致；工作台 V2 45 卡（含 6 条 V1 误拒已放行、4 例人工标记）。
- 未改 prompt/专家/阈值/策略/预算/图像/synthesis/评测口径；未运行 MLLM/专家/GPU；未运行 260/2000；未 SFT；未合并 main；未开展 §14.199.2b。
- 验证：专项 39 passed、目标回归 103 passed、全量 2271 passed/6 skipped；V0 543/17 → V1 524/36 → V2 532/28；V2 pass→fail 22 = 6 certainty + 15 真实事实错误 + 1 语义歧义；17 失败 last candidate pass 11/仍拒 6。
- 产物：`REPORT_14199_2A.md`、`replay560_*`、`replay_versions/V1_c896c724/`、`three_version_comparison.*`、`original28_review.csv`、`new_rejections_review.*`、`released_false_rejections.*`、`failure17_*`、`certainty_review.csv`、`fast_status_audit.csv`、`repair_mapping.csv`、`regression_tests/`、`review/` + ZIP/SHA；`docs/development/CONTROLLER_FINAL_AUDIT_REPAIR_STATUS_14199_2A.md`。
