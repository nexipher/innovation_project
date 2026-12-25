# regression_tests — §14.199.2a（V2 补修）

- 新增专项：`test_controller_objective_fix_14199_2a.py`（39 passed；首版 31 + 补修 8：含指定 5 允许/4 拒绝句、TruFor/PROBE 同类、规则复述放行与独立虚假声明拒绝、F17-09 回指/显式错误/歧义、F17-07 字段角色/反馈实际值）。
- 目标回归：`test_controller_objective_fix_14199_2a.py` + `test_controller_v3.py` + `test_validation_pipeline_14189.py` + `test_evidence_threshold_citation_14178.py` = 103 passed。
- 旧测试调整说明：`tests/test_controller_v3.py` 2 个测试原依赖“非法 certainty 静默归一 None 且可接受”的错误旧行为，已按 P0-5 更新为保留 raw certainty、`certainty_check=failed`、`verdict_accepted=False`；其余旧断言未弱化。
- 全量：`full_pytest.log` = **2271 passed, 6 skipped**（CPU-only；未加载模型权重；摘要见 `full_pytest_summary.txt`，完整 log 被仓库 `*.log` 忽略规则排除）；`docs` 根目录布局因状态文档移至 `docs/development/` 通过。本地测试用受保护数据集 symlink（不入 Git）。
