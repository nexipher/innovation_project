# regression_tests — §14.199.2a

- 新增专项：`test_controller_objective_fix_14199_2a.py`（31 passed）。
- 旧测试调整说明：`tests/test_controller_v3.py` 2 个测试原依赖“非法 certainty 静默归一 None 且可接受”的错误旧行为，已按 P0-5 更新为保留 raw certainty、`certainty_check=failed`、`verdict_accepted=False`；其余旧断言未弱化。
- 全量：`full_pytest.log` = 2255 passed, 6 skipped（CPU-only；未加载模型权重）。本地测试用受保护数据集 symlink（不入 Git）。
