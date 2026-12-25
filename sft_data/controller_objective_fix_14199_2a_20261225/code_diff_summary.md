# code_diff_summary — §14.199.2a

基线 `e2ee3d4f` → 工作区：
- `utils/evidence_ledger.py` +190/-14：阈值作用域/描述性不等式/多候选/实测优先/反馈精简。
- `state_machine/validation_pipeline.py` +324/-8：测量状态/未调用负向/预算限制/primary_evidence规范化/local检测边界/certainty objective。
- `state_machine/controller.py` +82/-25：same-region 字段/否定窗口、certainty raw 保留、v3 fast/deep validation payload/flag/turn accounting 与 fallback 传播。
- `utils/eval_metrics.py` +13/-4：fast local N/A projection。
- `tests/test_controller_v3.py` +13/-5：仅更新2个旧 certainty 断言（原行为：非法 certainty 静默归一 null 并可接受；新行为：保留原值+失败不被接受）。
- 新增 `tests/test_controller_objective_fix_14199_2a.py`（31 tests）与审计产物目录；未改其他文件。
