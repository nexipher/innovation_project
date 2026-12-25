# change_summary — §14.199.2a

- 从 `origin/main` `e2ee3d4f` 新建 `codex/controller-objective-validation-fix`（独立 worktree），未继承 §14.197/§14.199.1 运行时改动。
- 修复 P0-1（EvidenceLedger 阈值/归属/描述性不等式 + 反馈精简）、P0-1补充（工具价值判断 vs 预算/耗尽、false budget limitation）、P0-2（51724 同区字段/否定窗口）、P0-3（primary_evidence source(E-id) 只读规范化+审计）、P0-4（未调用工具负向结果声明）、P0-5（certainty objective 校验+raw 保留）、P0-6（fast/deep 统一 validation payload/失败字段/abstention；fast local N/A）、P1-2（局部未检测 vs 未测量）。
- 未改 prompt/专家/阈值/预算/图像/synthesis/评测口径；未运行 MLLM/专家/GPU；未合并 main。
- 验证：新增31测试、相关240测试、全量2255 passed/6 skipped；560回放 pass→pass514/fail→pass9/fail→fail8/pass→fail28；17失败逐案 before/after；6 certainty旧漏洞全部识别；9 fast失败状态投影为 system_execution_failure。
- 产物：`REPORT_14199_2A.md`、`repair_mapping.csv`、`failure17_before_after.*`、`failure17_cases/`、`replay560_*`、`changed_validation_cases.csv`、`new_rejections_review.md`、`certainty_review.csv`、`fast_status_audit.csv`、`regression_tests/`、`review/` + ZIP。
