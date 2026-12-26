# regression_tests — §14.199.2b

- 新增/更新专项测试：
  - `tests/test_controller_objective_fix_14199_2a.py`：40 passed（补修语言边界：当前/即使/因果/多 occurrence 作用域，含 PIM/TruFor/PROBE 正反例）。
  - `tests/test_mode_integration_14199_2b.py`：6 passed（A1/B0 prompt hash、fast/deep TruFor/PIM token 语义隔离、state line、candidate policy 文案、同进程交替无污染）。
  - 目标相关测试集合（上述 + legacy_fast_policy/fast_real_guard/deep_local_hint/original_image_context/controller_v3/validation_pipeline）：**149 passed in 12.41s**。
- 更新说明（仅 3 个旧测试断言，均因任务要求更换 fast 提示/hint 预期；deep B0 断言未弱化）：
  - `tests/test_legacy_fast_policy.py`：fast prompt hash 由旧 `7d4bfa117fab7a84` 改为 §14.197 A1 `bbe0e3e86fce3431`；deep 保持 B0 `8270f418371e3fea`。
  - `tests/test_original_image_context_14185.py`：仅 fast hash 改为 `bbe0e3e86fce3431`；deep/initial task 不变。
  - `tests/test_fast_real_guard.py`：fast 局部提示改为 A1 共享语义/条件式动作措辞；deep hint 测试保持原 B0 预期。
- 全量：`full_pytest.log` = **2278 passed, 6 skipped**（CPU-only；摘要 `full_pytest_summary.txt`；完整 log 被仓库 `*.log` 忽略规则排除）。
