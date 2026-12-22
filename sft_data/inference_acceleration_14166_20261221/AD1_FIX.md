# §14.166 AD-1 证据检查器误报修复说明与离线回归

## 问题与根因

AD-1 来自 §14.164/§14.165：`utils/evidence_ledger.py` 按中英文逗号/顿号切分子句后，存在三类误报：

1. **显式专家点名在非断言子句被跳过，导致后续子句继承旧主语**：例如 §14.164 C1 eb016 报告句 “整图…（PROBE 分数 0.2503），但局部编辑证据明确（TruFor 响应 0.765…，且图级异常分数 0.7992，另有两个响应高于 0.75 的候选）”。“TruFor 响应 0.765”所在子句不被判为断言，主语仍停留 PROBE，后面的 0.7992/0.75 被判 `misattributed_value`（实际属于 TruFor raw_metric/规则阈值）；§14.165 C1 SD15 “局部工具 trufor 已测量，其返回的候选 c1…区域响应 0.776”同理。
2. **候选 ID 列表被顿号/逗号拆散**：§14.165 C1 MNW0814 “其三个候选（c1、c2、c3）均未达强候选标准（响应未达 0.75 或可靠性未达 0.60）”被拆成 c1/c2/c3 三个子句，最后只剩 c3 候选范围；0.75 又被容差匹配成 c1.mean_response(0.746，两位小数舍入)，报 `misattributed_value`，0.60 报 `fabricated_value`。
3. **括号内解释性候选缩小前句候选列表范围**：§14.162 B2 “三个自有候选（c1、c2、c3）…同区可靠性均低于 0.3（c1 为 0.111…” 子句只抓到括号内 c1，导致 0.3 只能匹配 c1 area_percent 而误报；需保留前句多候选范围。
4. **合法强候选规则阈值比较未被识别**：含否定比较词“未达/未及/达不到/不足/不符合/不满足”的 “响应未达 0.75 或可靠性未达 0.60”，以及无显式“强候选/阈值”词的“另有两个响应高于 0.75 的候选”，0.75/0.60 实际是规则阈值而非测量值。

## 修复内容（仅 `utils/evidence_ledger.py` 检查器逻辑；不改策略/控制器/提示词/专家/阈值）

- 逗号子句显式专家点名（即使该子句本身不是结果断言）更新后续子句专家主语；`_named_sources` 对物证词（压缩/噪声/频域）的屏蔽保持，b2 视觉描述仍不误设主语。
- 新增 `_split_clauses`：保护候选 ID 列表（`c1、c2、c3` / `c1,c2`）不被逗号类分隔符拆散；用于规则阈值/子句分析。
- 子句候选 ID 出现在未闭合解释性括号内（“低于 0.3（c1 为 0.111”）且已有前句候选时，不缩窄候选列表。
- 比较词集合新增 `未达(?:到)?|未及|达不到|不足|不符合|不满足`；`_is_legal_threshold_comparison` 允许含“候选/阈值/门槛/标准/强档/强候选/规则”的子句结合合法阈值进行阈值比较豁免（非法上限如 0.53 仍被检查/报错；0.75/0.60/0.5/0.9/0.2/0.4/0.6/0.8 等合法规则阈值按上下文允许）。

## 回归验证

- 新增 `tests/test_engineering_fixes_14166.py`（5 tests）：
  - §14.164 C1 eb016 原报告/区域理由句（PROBE/TruFor/0.7992/0.75）→ 0 findings；
  - §14.165 C1 MNW0814 候选列表+“未达 0.75/0.60”句 → 0 findings；
  - §14.165 C1 SD15 括号内 TruFor 主语句子 → 0 findings；
  - 反例保留：PROBE 引用 TruFor 0.7992 → `misattributed_value`；0.7999/c1 0.99 → `fabricated_value`；c3 0.765 → 错误候选 `misattributed_value`；
  - 非法阈值比较 0.53 仍报 defect、合法 0.60 不受影响。
- `python scripts/validate_14163_offline.py`：§14.163 离线回归 evidence 30/30 FP 消除、16/16 会话、0 unresolved、ledger_candidate_findings 0；format/truncation 结果保持。
- 历史真实 trace 回归：对 §14.164 C1 eb016、§14.165 C1 SD15/MNW0814 trace 中所有 model_calls 应用新 ledger → defect=0（原 AD-1 误报消除）；eb016/SD15/0814 原句均 clean。
- 测试：`pytest -q tests/test_engineering_fixes_14166.py tests/test_engineering_fixes_14163.py tests/test_evidence_ledger.py tests/test_deep_review_delivery_14138.py` 105 passed；全量 `pytest -q` 1998 passed, 6 skipped, 2 warnings in 72.61s。
- 提交：`bb01f818 fix(plan-14.166): resolve AD-1 evidence checker clause binding false positives`。

## 200图正式评测中发现的同类边界残留（未在运行中修改）

- 为保持 A/C/D 600次会话同一检查器版本（`bb01f818`），运行期间未再修改 `utils/evidence_ledger.py`。
- A/C/D 证据检查非 pass 会话分别 6/6/4（failed 4/4/3，pass_after_correction 2/2/1），finding kinds 以 `unsupported_rule_threshold`、`fabricated_value`、`misattributed_value` 为主，另有 `structured_region_citation`、`fabricated_expert_result`。多数为阈值措辞启发式仍误把测量值当规则阈值/虚构值，例如“该区域响应接近阈值（0.580）”“平均响应均未达到强档（0.75）”“局部TruFor分数低于阈值（0.4109）”“未达到强同区可靠性（0.60）”“PROBE工具返回极低AI生成概率（0.0001）”；多数未改变最终标签，但触发控制器纠错回合（个别 failed 仍保留纠正后句子）。
- 历史 AD-1 回归用例（§14.164 C1 eb016、§14.165 C1 MNW0814、SD15）仍保持0 findings；离线回归30/30通过。上述200图残留属于**AD-1同类但不同措辞模式**的检查器边界问题，已记入 KNOWN_ISSUES AF，后续若要求零残余误报需单独修复并回归，不建议在未复测情况下改变已发布200图结果。
