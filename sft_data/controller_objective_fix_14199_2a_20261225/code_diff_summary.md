# code_diff_summary — §14.199.2a（V2 补修）

基线 `e2ee3d4f` → 工作区（运行时 5 文件 + 旧测试 2 断言 + 新增专项）：
- `utils/evidence_ledger.py` +311/-24（相对基线；相对 c896c724 +131/-20）：阈值作用域/描述性不等式/多候选/实测优先/反馈精简；补修继承回指 F17-09、面积分数字段角色、强度规则语境、why 含实际值。
- `state_machine/validation_pipeline.py` +380/-12（相对基线；相对 c896c724 +59/-7）：测量状态/未调用负向/预算限制/primary_evidence 规范化/local 检测边界/certainty objective；补修分句条件/缺证据/规则复述上下文、ledger feedback 带字段/候选/实际值。
- `state_machine/controller.py` +82/-25（首版修改，补修未改）：same-region 字段/否定窗口、certainty raw 保留、v3 fast/deep validation payload/flag/turn accounting 与 fallback 传播。
- `utils/eval_metrics.py` +13/-4（首版修改，补修未改）：fast local N/A projection。
- `tests/test_controller_v3.py` +13/-5（首版修改）：2 个旧 certainty 断言更新（原行为非法 certainty 静默归一 null 并可接受；新行为保留原值+失败不被接受）。
- `tests/test_controller_objective_fix_14199_2a.py` +597（相对基线）；新增 39 tests（首版 31 + 补修 8；补修相对 c896c724 +178）。
- 补修新增/更新离线脚本：`analysis_scripts/replay_objective_14199_2a.py`、`build_artifacts_14199_2a.py`、`build_workbench_14199_2a.py`、`validate_workbench_14199_2a.js`；未改其他运行时文件。
