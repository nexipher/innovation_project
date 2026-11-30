# 专家能力接口小批回归（2026-11-30）

基线：`sft_data/dual_mode_20261130/prototype_20261130_221305`。
运行：`sft_data/capability_regression_20261130/regression_20261130_capability`。
条件：Base Qwen3-VL-8B-Instruct `0c351dd0`、PROBE、TruFor、阈值和判读策略不变；
贪心、non-thinking、`max_new_tokens=1024`；同一批图、同一 TruFor 缓存口径。

## 结果

| 路径 | 样本 | 模式 | 基线调用 | 新调用 | 证据引用 | 结论 | 变化 |
|---|---|---|---|---|---:|---|
| 单 PROBE | `genimage__ADM__422_adm_85__q95` | fast | probe | probe | `E-9cd887aa4a` | Fake / Fake | 无 |
| 单 TruFor | `autosplice__43680__1__q95` | fast | trufor | trufor | `E-aed11f3b9c` | Fake / Fake | 无 |
| 补测 | `autosplice__45359__2__q95` | fast | probe→trufor | probe | 基线 `E-cfa151241f`,`E-9ca1b4874f`；新 `E-cfa151241f` | Fake / Fake | **少一次补测；证据引用变短** |
| 深判结案 | `genimage__ADM__422_adm_85__q95` | deep | probe→trufor | probe→trufor | `E-9cd887aa4a`,`E-8e394fd8b6` | Fake / Fake | 无（TruFor 原始分 0.207075→0.207067，GPU 非确定性） |

## 结论

- 3/4 路径的调用顺序、证据引用和结论与基线一致。
- 补测路径发生变化：新接口下模型在 PROBE 0.935 后直接结案，未调用 TruFor；
  总体结论仍为 Fake，但“补测”动作和第二条证据没有出现。该变化与提示词从
  专家名改为能力/调用 ID 后的措辞变化有关，需在下一轮快判策略验证中单独
  检查，不能把它归因于阈值或控制器规则。
- 接口本身通过：新 trace 同时记录 `source`（实际专家）、`call_id`、`capability`、
  `raw_metric`；模型可见包只出现 `probe`/`trufor` 和对应能力，不出现
  `probe_dino_expert`/`trufor_expert`。
- 旧 trace 兼容：旧 token 没有 `call_id` 时按 `source` 解析回调用 ID；旧工具名
  仍可由注册表/别名解析。

## Mock 换绑验证

`tests/test_capability_registry.py`：

- 将 `trufor` 绑定改为 `second_local_expert` 后，模型调用 `<call_trufor>` 能到达
  新专家；模型可见 `expert=trufor`，后台 `source=second_local_expert`，
  `raw_metric=0.91`。
- 同时服务 `trufor` 与 `local_b` 时，两工具的状态、evidence_id 和原始分数
  独立；只测其中一位即可覆盖局部问题，不要求全部调用。
