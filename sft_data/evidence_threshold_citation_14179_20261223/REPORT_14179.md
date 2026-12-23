# §14.179 实际测量声明优先于规则阈值语义修复报告

日期：2026-12-23（CST）  
分支：`codex/evidence-threshold-citation`（基于 §14.178 提交 `04f38486`）  
范围：保留 §14.178 修复，仅修改 `utils/evidence_ledger.py` 数值引用校验、`tests/test_evidence_threshold_citation_14178.py`（补充回归）及 `scripts/replay_evidence_validation_14178.py`（三组离线回放）；不调整鉴伪策略、模型提示词、专家阈值、空间证据投递、工具调用、最终裁决或 synthesis；未运行 GPU 评测。

## 1. 新增错误放行复现

### 1.1 复现配置
使用 §14.178 测试证据构造函数 `_ledger`：
- PIM c4 平均响应 **0.826**
- TruFor c1 平均响应 **0.655**
- TruFor c1 同区可靠性 **0.47**

### 1.2 三条目标句的三组结果
| 句子 | A0（原 main `fbe94e9a`） | A1（§14.178 `04f38486`） | A2（§14.179 本轮） |
|---|---|---|---|
| `PIM在c4的实测平均响应达到0.90，符合强候选标准。` | `fabricated_value 0.90` | **[]（错误放行）** | `fabricated_value 0.90` |
| `PIM在c4的实测平均响应达到0.90，因此属于强候选。` | `fabricated_value 0.90` | **[]（错误放行）** | `fabricated_value 0.90` |
| `PIM该区域平均响应达到0.90，超过强候选标准。` | `fabricated_value 0.90` | **[]（错误放行）** | `fabricated_value 0.90` |

第三条在原 main A0 可以正确拦截，§14.178 因新阈值分类逻辑错误放行，属于明确新增回归；A2 已恢复拦截。复现明细（含 A0/A1/A2 逐句结果与等阈值证据通过案例）保存在 `repro_14179_new_cases.json`。

### 1.3 根因定位（`utils/evidence_ledger.py`）
- §14.178 的 `_rule_threshold_reference()` 用**整句** `sentence` 计算 `rule_context`/`strong_context`：
  ```python
  rule_context = bool(_RULE_THRESHOLD_SCOPE_RE.search(clause)
                      or _RULE_THRESHOLD_SCOPE_RE.search(sentence or ""))
  ...
  elif rule_context and (comparator_before or comparator_after):
      intent = value in known_compared
      strict_scope = False
  ```
  上述三个句子在逗号前是当前区域/候选的实际测量声明（含 `实测`、`c4`、`该区域`、`达到`），逗号后才出现 `强候选标准`/`属于强候选`/`超过强候选标准`；但整句规则上下文让前面的数字被当作“规则阈值比较”。`value=0.90` 属于 `known_compared`，`_allowed_rule_thresholds_scoped()` 又因整句含 `强候选`/`PIM`/响应指标而给出允许的 PIM 响应阈值 `0.90`，于是 `_rule_threshold_reference()` 返回 `legal=True`，`_numbers_in()` 直接跳过，实际证据 0.826 的核对被绕过。
- `_allowed_rule_thresholds_scoped()` 的专家作用域/sentence fallback、`strong_context` 的 sentence fallback 进一步扩大了整句规则语境覆盖范围，使“后置规则说明”反过来豁免前置实测值。
- 同时，`_is_claim()`/`_METRIC_VALUE_CLAIM` 对符号比较和英文 `reached` 等实际测量表达覆盖不足，导致部分符号/英文实测声明根本没有进入核对（A0/A1 均漏检，A2 一并补齐）。

## 2. 修复原理与实现

### 2.1 当前子句语义优先
在 `_rule_threshold_reference()` 中调整优先级（仅 `utils/evidence_ledger.py`）：
1. **显式阈值短语直接绑定数字**：前置阈值短语（`强候选阈值/标准/要求（X）`、`强候选阈值 0.75` 等）保持原 §14.178 逻辑；新增后置阈值短语 `_THRESHOLD_PHRASE_AFTER_RE`（`0.90 的强候选标准`、`0.90 is the strong-candidate threshold`、`0.90 是强候选阈值` 等），按专家/指标严格校验作用域，错误阈值仍报 `unsupported_rule_threshold`。
2. **实际测量声明优先于规则说明**：新增 `_measurement_declaration_context()`；当当前子句明确声明实际测量（`实测/测得/actual measured/measured...`、`该区域/当前区域/this region...`、单个候选 ID 绑定、`平均响应为/达到 0.75`、`reliability reached 0.60` 等）时，`_rule_threshold_reference()` 返回 `None`，数字进入真实 token 字段核对；**后续子句出现强候选标准/阈值/规则说明不能豁免前面的实测值**。
3. **规则定义保留**：对直接附着在数字前的 `需达到 0.90 才属于强候选`、`must reach 0.90 to be a strong candidate`、数字后的 `才属于/即为/视为强候选` 等规则模态/目标，仍识别为规则阈值；候选列表括注的等级边界（如 `其三个自有候选……“明显”水平（mean_response ≥ 0.75）`）不会被当作实测数值。
4. **符号/英文实测覆盖**：新增 `_SYMBOLIC_MEASUREMENT_CLAIM`（仅在出现实测/当前区域/候选等观察上下文时把 `响应≥0.90` 等当测量声明，避免把 `自有区域响应≥0.75` 这类规则定义误当未测专家结果）；扩展 `_METRIC_VALUE_CLAIM`/`_ENGLISH_CLAIM` 支持 `reached/reaches/equaled/...`；保留 §14.178 的 1002 与 AD-1 路径。
5. **指标作用域后缀**：`_threshold_metric_scope()` 允许后置阈值短语前的 `的`（如 `0.60 的同区可靠性强候选标准`），使专家/指标错误阈值仍被严格拒绝。

### 2.2 语义结果示例（默认证据 0.826/0.655/0.47）
- 实际声明与规则阈值分别核验：
  - `PIM在c4的实测响应为0.826，低于强候选阈值0.90。` → `[]`（实测匹配 0.826，阈值 0.90 合法）
  - `PIM在c4的实测响应为0.999，高于强候选阈值0.90。` → 仅 `fabricated_value 0.999`
  - `PIM在c4的实测响应为0.826，低于强候选阈值0.75。` → 仅 `unsupported_rule_threshold 0.75`
  - `PIM在c4的实测响应达到0.90，符合0.90的强候选标准。` → 仅 `fabricated_value 0.90`（第一个 0.90 按实测核对，阈值 0.90 合法）
- 前后子句交换顺序（中英文）均正确拆分；同句实测与阈值相同/不同、符号表达式（`≥`/`<=`）均有回归测试。
- 当证据真实测量值恰好等于合法阈值时（单独用 PIM 平均响应 0.90、TruFor 响应 0.75、TruFor 可靠性 0.60 构造），`PIM在c4的实测平均响应达到0.90，符合强候选标准。`、`TruFor在c1的实测平均响应为0.75，同区可靠性为0.60。` 等均通过（不因数字等于阈值被误判，也不因规则说明被豁免）。

## 3. 针对性测试与全量测试

- 测试文件：`tests/test_evidence_threshold_citation_14178.py` 新增 5 个测试函数，共 **13 项**：
  - 新增三句错误放行及中英文/交换顺序/符号/括号变体均触发 `fabricated_value 0.90`；
  - PIM/TruFor 响应与同区可靠性实测声明（真实值通过、虚构值 0.90/0.75/0.60 与无 PIM 可靠性字段仍拒绝；双值句均检查）；
  - 实测值恰好等于合法阈值且证据真实存在时通过；
  - 同句实测+规则阈值拆分、错误阈值/错误实测、前后子句交换、中文/英文/符号；
  - 规则要求与等级边界保持合法引用（含 `PIM自有区域平均响应需达到0.90才属于强候选`、`TruFor强候选要求区域平均响应≥0.75且同区可靠性≥0.60`、`PIM响应达到0.90即为强候选`、英文 `must/reaches...to be a strong candidate`、历史 `明显水平（mean_response ≥ 0.75）` 与 PIM 规则句）。
- 结果：
  - 定向 `tests/test_evidence_threshold_citation_14178.py`：**13 passed**。
  - 相关定向 14 文件：**263 passed in 5.80s**。
  - 全量 `pytest -q`：**2091 passed, 6 skipped, 2 warnings in 80.21s**（exit 0，2026-12-23 14:30 CST）。
- 历史 §14.178 回归保持：1002 A3 全部 gpt turns、AD-1 合法比较/非法边界（0.999、0.533418、0.53）测试继续通过。

## 4. 1111 轮三组离线对照（A0/A1/A2）

### 4.1 配置与覆盖
- 脚本：`scripts/replay_evidence_validation_14178.py`（已更新为三组模式；默认输出 `sft_data/evidence_threshold_citation_14179_20261223/`）。
- 引用版本：
  - **A0**：原 main `fbe94e9a`，ledger sha256 `7672eee276a6cb0b1845a881b5dd5464bdc82f9ca64e52601365882c9ef7c17c`
  - **A1**：§14.178 `04f38486`，ledger sha256 `707d0a9af7c64b69c175abeacd2e6b85693f88af38e820a022255f40b2519e8d`
  - **A2**：本轮工作树 `utils/evidence_ledger.py`，ledger sha256 `5dcd3e9e2af7629223178391b4eb2b10719370d2a493d70d91168ac0d89781e1`
- 同一历史语料 **394 有效会话 / 1111 裁决轮**（first_closing 384、intermediate_closing 333、final_closing 371、correction 13、first_final_closing 10），missing_evidence=0、errors=0，覆盖原 §14.178 的全部 11 个历史子集。

### 4.2 三组总体统计
| 数据集组 | 会话/裁决轮 | A0 异常轮/记录 | A1 异常轮/记录 | A2 异常轮/记录 | A0→A1 拒绝转通过/通过转拒绝/移除/新增 | A1→A2 拒绝转通过/通过转拒绝/移除/新增 | A0→A2 拒绝转通过/通过转拒绝/移除/新增 |
|---|---:|---:|---:|---:|---:|---:|---:|
| §14.175–177 代表/历史（A0/A1/A2/A3） | 54/158 | 11/12 | 0/0 | 0/0 | 11/0/12/0 | 0/0/0/0 | 11/0/12/0 |
| §14.173 80图（pilot50+eval30） | 80/230 | 10/12 | 4/6 | 4/6 | 6/0/6/0 | 0/0/0/0 | 6/0/6/0 |
| §14.173 60图深判 D1 | 60/164 | 11/15 | 6/6 | 6/6 | 5/0/9/0 | 0/0/0/0 | 5/0/9/0 |
| 原200图深判 A | 200/559 | 22/24 | 7/8 | 7/8 | 15/0/16/0 | 0/0/0/0 | 15/0/16/0 |
| **合计** | **394/1111** | **54/63** | **17/20** | **17/20** | **37/0/43/0** | **0/0/0/0** | **37/0/43/0** |

- 记录状态：pass 380、failed 11、pass_after_correction 3（均按原始历史记录，原始 trace/records 未改）。
- **A0→A1**（§14.178 既有修复，复核保持）：37 个拒绝→通过轮（intermediate 22、correction 8、first 7；涉及 20 个会话），43 条 removed finding = 35 条规则阈值/阈值比较误判（`fabricated_value` 26：0.75×21/0.60×3/0.90×2；`unsupported_rule_threshold` 8：0.531/0.58/0.4109/0.517；`misattributed_field` 1：0.505）+ 8 条通用本地别名 `fabricated_expert_result` 误归因；新增 0 条、新增拒绝 0 轮。
- **A1→A2**（本轮修复）：**历史 1111 轮中没有任何一轮的 finding key 发生变化**（拒绝转通过 0、通过转拒绝 0、移除 0、新增 0；持续 17 轮/20 条与 A1 完全一致）。因此 `changed_cases_A1_to_A2.jsonl` 为空、`changed_findings_A1_to_A2.csv` 仅表头；这是历史语料中没有新放行句式，而非跳过回放。
- **A0→A2** 与 A0→A1 相同：37/0/43/0；持续 17 轮/20 条为修复前已存在非阈值残留（`fabricated_expert_result` 12 条假设/否定/将来时提及、`misattributed_field 0.9805` 3 条、`misattributed_value 0.4056` 1 条、`misattributed_value 0.0001` 2 条、`unsupported_rule_threshold 0.18` 2 条非法边界），本轮未新增拒绝，也未放宽。
- 结论确认：
  - **1002**：A0–A3 历史跑次以及历史库中所有 1002 会话，A1/A2 均 **0 异常**；A0 的合法阈值误判（spatial 11 轮/12 条）未在 A1/A2 重现。
  - **§14.178 已消除的合法引用误判未回归**：A1→A2 历史 0 变化，spatial 组 A1/A2 均为 0/0，新增测试与旧测试全部通过。
  - **新发现虚构测量值正确拦截**：`repro_14179_new_cases.json` 的默认证据下 A1→A2 有 8 条复现差异（三条目标句 + 同句阈值、交换顺序、英文 `reached`、中文/英文符号实测），A1 为 `[]` 的均变为 A2 `fabricated_value`（值为 0.90 或 0.60，均有真实证据 0.826/0.655/0.47 作为反证）；A0 对其中部分原本已拦截，A2 全部恢复/补齐。
  - **等阈值真实证据通过**：`equal_threshold_ledger` 的 6 条例（证据中真实存在 PIM .90、TruFor .75/.60）A0/A1/A2 全部 `[]`；错误阈值/错误实测仍按 `unsupported_rule_threshold`/`fabricated_value` 拦截。
  - 回放仅评价校验逻辑，不将反馈减少折算为准确率或耗时提升。

## 5. 残余问题与交付

- 本轮仅改数值引用校验及相关测试/回放脚本、报告；未改鉴伪策略、模型提示词、专家阈值、空间证据投递、工具调用、最终裁决或 synthesis；未启动 GPU。
- 残余问题沿用 `KNOWN_ISSUES.md §AR`：模型采纳/反证/弃权、partial/weak/containment synthesis 省略、17 轮/20 条旧非阈值引用校验残留、主动调查/PIM 路由/调查裁决分离、文档域/小图能力等；本轮不扩大范围。
- 产物：`sft_data/evidence_threshold_citation_14179_20261223/{REPORT_14179.md,replay_summary.json,per_round_compare.csv,changed_cases_A0_to_A1.jsonl,changed_cases_A1_to_A2.jsonl,changed_cases_A0_to_A2.jsonl,changed_findings_A0_to_A1.csv,changed_findings_A1_to_A2.csv,changed_findings_A0_to_A2.csv,remaining_defects_A2.jsonl,repro_14179_new_cases.json}`。
