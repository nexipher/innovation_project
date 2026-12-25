# CONTROLLER_FINAL_AUDIT 修复状态补记（§14.199.2a）

> `CONTROLLER_FINAL_AUDIT.md`/`CONTROLLER_FINAL_DESIGN.md` 位于 `codex/trufor-evidence-adoption` @ `91e30ea1`（未合并 main），本轮分支 `codex/controller-objective-validation-fix` 以 `origin/main`/`baseline-14.196` `e2ee3d4f` 为起点，只修复公共控制器客观校验；不复制 §14.197 运行时。审计原始产物位于主工作区 `sft_data/controller_final_audit_14199_1_20261225/`（及远端 `91e30ea1`），本轮产物位于 `sft_data/controller_objective_fix_14199_2a_20261225/`。

| 审计项（§14.199.1） | 本轮（§14.199.2a）状态 | 证据/边界 |
|---|---|---|
| P0-1 数值/阈值/归属/反馈 | 已修复代码+单测+560离线回放；**未真实模型验证** | F17-05/06/08/14 等误拒消除；F17-03 真实错归属仍拒；F17-04/07 仍拒；report `failure17_before_after.csv` |
| P0-2 51724 same-region | 已修（离线） | F17-10 消除；B0 026 bird counter-evidence 误 negation 修复；真正共同支持仍拒 |
| P0-3 primary_evidence | 已修（离线） | F17-12/16/17 last candidate pass；F17-13 因未测PIM负向仍拒；raw 保留+audit |
| P0-4 未调用工具负向声明 | 已修（离线） | 560回放新增22例历史 accepted 漏检（B0 2/B1 20）；`new_rejections_review.md` 复核非新误拒，需模型重述 |
| P0-5 certainty | 已修（离线） | 6例历史 accepted certainty failed 全部识别 `certainty_invalid`；raw 保留不静默归一；`certainty_review.csv` |
| P0-6 fast失败状态/弃权 | 已修（离线） | 9例 fast失败投影 system_execution_failure；fast local 280/280 N/A；`fast_status_audit.csv`、`fast_local_na_summary.json` |
| P1-2 local未检测 | 已修（离线） | F17-11 误读消除；F17-15/F17-02 真实未测继续拒绝 |
| P1-1 格式重试/P1-3 提示整体整理/P1-4 profile迁移 | 未做（留 §14.199.2b/2c） | 本轮不改正常提示/parser 策略；仅精简客观纠错反馈 |
| 17失败总体 | A0 3/A1 6/B0 0/B1 8；fail→pass 9（A1 3/B1 6），fail→fail 8；详见 failure17_before_after | 离线 verdict-layer，不是正式重评成绩 |
| 560回放 | pass→pass 515、fail→pass 9、fail→fail 8、pass→fail 28、unreplayable 0 | pass→fail = 6 certainty + 22 未调用工具负向声明；复核无新误拒，需真实回归 |
| 真实模型验证/最终冻结 | 未做/未合并 main | 留 §14.199.3；本轮 worktree 分支 `codex/controller-objective-validation-fix` 已推送 |

完整说明见 `sft_data/controller_objective_fix_14199_2a_20261225/REPORT_14199_2A.md`、`plan.md §14.199.2a`、`KNOWN_ISSUES.md §14.199.2a`。
