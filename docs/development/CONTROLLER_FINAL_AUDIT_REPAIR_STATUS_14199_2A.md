# CONTROLLER_FINAL_AUDIT 修复状态补记（§14.199.2a + 2026-12-25 补修）

> `CONTROLLER_FINAL_AUDIT.md`/`CONTROLLER_FINAL_DESIGN.md` 位于 `codex/trufor-evidence-adoption` @ `91e30ea1`（未合并 main）。本轮分支 `codex/controller-objective-validation-fix` 以 `origin/main`/`baseline-14.196` `e2ee3d4f` 为起点，只修复公共控制器客观校验；不复制 §14.197 运行时。审计原始产物位于主工作区 `sft_data/controller_final_audit_14199_1_20261225/`（及远端 `91e30ea1`），本轮产物位于 `sft_data/controller_objective_fix_14199_2a_20261225/`。
>
> 2026-12-25 补修后，本文档从根目录移至 `docs/development/`（符合 `tests/test_doc_layout.py` 根目录文档布局约束），并更新为 V2 结果。

| 审计项（§14.199.1） | 当前状态（V2 补修后） | 证据/边界 |
|---|---|---|
| P0-1 数值/阈值/归属/反馈 | 已修复代码+单测+560离线回放；**未真实模型验证** | 描述性不等式+字段角色+合法阈值；F17-09 跨专家回指误拒消除；F17-07 仅剩真实 `area_fraction<0.002` 错误（c1=.002334/c2=.000565/c3=.00026），反馈含字段/候选/实际值；F17-04 c2=.898512 不满足 `>0.9` 仍拒并标人工 |
| P0-2 51724 same-region | 已修（离线） | F17-10 消除；B0 026 bird counter-evidence 误 negation 修复；真正共同支持仍拒 |
| P0-3 primary_evidence | 已修（离线） | F17-12/13/16/17 last candidate pass；F17-13 PIM 句为明确‘尚未测量+根据共享规则’条件规则复述，V2 放行；raw 保留+audit |
| P0-4 未调用工具负向声明 | 已修（离线，含上下文补修） | V1 曾将 22 条历史 accepted 判为漏检；V2 逐条复核：15 条真实事实错误仍拒、6 条条件规则复述放行（V1 误拒）、1 条语义歧义保留拒绝并标人工；无其他新增 pass→fail |
| P0-5 certainty | 已修（离线） | 6 例历史 accepted certainty failed 全部识别 `certainty_invalid`；raw 保留不静默归一 |
| P0-6 fast失败状态/弃权 | 已修（离线） | 9 例 fast失败投影 system_execution_failure；fast local 280/280 N/A |
| P1-2 local未检测 | 已修（离线） | F17-11 误读消除；F17-15/F17-02 真实未测继续拒绝 |
| P1-1 格式重试/P1-3 提示整体整理/P1-4 profile迁移 | 未做（留 §14.199.2b/2c） | 本轮不改正常提示整体/parser 策略；仅精简客观纠错反馈 |
| 17失败总体 | last candidate pass 11：F17-05/06/08/09/10/11/12/13/14/16/17；仍拒 6：F17-01/02/03/04/07/15 | 离线 verdict-layer；A1 fast 4 fixed/2 still；B0 无原始系统失败 |
| 560回放（V0/V1/V2） | V0 543 pass/17 fail；V1 524/36（pass→pass 515/fail→pass 9/fail→fail 8/pass→fail 28）；V2 532/28（pass→pass 521/fail→pass 11/fail→fail 6/pass→fail 22） | V2 pass→fail=6 certainty +15 真实事实错误 +1 语义歧义；V1→V2 变化 8 会话（6 规则复述放行 + F17-09/F17-13）；统计由逐会话 CSV 生成并做 total/arm/category/subset 一致性断言 |
| A1 快判 | V2 138 pass/2 fail；pass→fail 0；4 fail→pass（F17-05/06/08/09）；仍拒 F17-04（人工边界）/F17-07（真实 area 错误） | 未来可集成候选；保留人工复核与真实回归 |
| B0 深判 | V2 135 pass/5 fail；5 pass→fail = 3 certainty + 2 未调用 PIM 真实错误；无 fail→pass（V0 无系统失败） | 5 条均非误拒；需模型真实回归纠正，不能当正式成绩 |
| 真实模型验证/最终冻结 | 未做/未合并 main | 留 §14.199.3；分支已推送，本轮停止在补修 |

完整说明见 `sft_data/controller_objective_fix_14199_2a_20261225/REPORT_14199_2A.md`、`plan.md`、`KNOWN_ISSUES.md`、`CONTROLLER_AUDIT.md §22`。

## §14.199.2b 补记（2026-12-25，基于 `e65f07a6`）

- 已完成 A1 fast / B0 deep 离线集成与隔离验证：A1 fast system/token/state/hint 140/140 精确匹配 §14.198 A1；B0 deep system/token/state/hint/synthesis 140/140 精确匹配 §14.196 B0；同进程交替 280 token/280 prompt 无污染；语言边界补修指定 allow/deny 全过，560 回放保持 521/11/6/22；专项 40+6 passed、全量 2278 passed/6 skipped。
- 未运行模型/专家/GPU，未合并 main，未开展 §14.199.2c；遗留 F17-04/语义歧义人工、B0 旧提示长文本/文档措辞与格式重试协议留后续；详见 `sft_data/controller_mode_integration_14199_2b_20261225/REPORT_14199_2B.md`。
