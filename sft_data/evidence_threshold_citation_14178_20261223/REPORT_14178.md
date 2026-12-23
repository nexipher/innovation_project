# §14.178 证据引用校验器规则阈值/实际测量值语义修复报告

日期：2026-12-23（CST）  
分支：`codex/evidence-threshold-citation`（基于 main `fbe94e9a`）  
范围：仅修复 `utils/evidence_ledger.py` 的数值引用校验及命名归因边界，新增回归测试与离线回放脚本/产物；未改专家阈值、模型提示词、空间证据投递、工具调用、LAST CHECK 其他逻辑、最终裁决、synthesis、推理配置；未运行 GPU/模型评测，未开展其他策略优化；暂不合并 main。

## 1. 1002 A3 复现与根因

### 1.1 复现来源与原始记录
- 复用 §14.177 真实输出：`sft_data/spatial_evidence_coverage_14175_20261223/real_compare/A3_scope_14177/traces/forensic_sft_session_20261223_131549_1002b0012ba52394e29a.json`。
- 原始 `final_verdict.evidence_check.status=failed`，`correction_incomplete="evidence_reference_failed"`；记录 `findings` 两条：
  - `fabricated_value 0.75`：`且所有候选（c1、c2、c3）响应均低于强候选阈值（0.75）`
  - `fabricated_value 0.90`：`且 PIM 响应未达到强候选标准（0.90）`
- `after_correction` 仍留 `fabricated_value 0.90`；原修正反馈明确要求模型“不要自行编造不存在的强档规则或阈值”，把合法规则引用错误地当成虚构数值反馈给模型。
- 原始 trace/records 未修改；逐句复现明细保存在 `repro_1002.json`。

### 1.2 实际规则阈值（唯一来源 `state_machine/candidate_policy.py`）
| 专家/指标 | 强候选规则 | 基线 `utils/evidence_ledger.py` 的问题 |
|---|---|---|
| PIM 平均响应 | `PIM_STRONG_MEAN_RESPONSE = 0.90` | `LOCAL_RULE_THRESHOLDS = (0.5, 0.6, 0.75, 0.9)` 是扁平并集，没有按专家/指标区分 |
| TruFor 区域响应 | `TRUFOR_STRONG_MEAN_RESPONSE = 0.75` | 同上 |
| TruFor 同区可靠性 | `TRUFOR_STRONG_RELIABILITY = 0.60` | 同上 |

### 1.3 1002 A3 逐句触发链
`repro_1002.json.sentence_checks` 记录了基线逐函数条件；四个失败轮的旧 finding 与修复后结果：

| 轮次（turn） | 句子/子句 | 旧 finding | 旧校验触发条件 | 修复后 |
|---:|---|---|---|---|
| 11/17 | `局部工具 trufor 已测量，…，且所有候选（c1、c2、c3）响应均低于强候选阈值（0.75）` | `fabricated_value 0.75` | `_explicit_threshold_citation_before=False`；`_rule_threshold_context_at=False`；`_is_legal_threshold_comparison=False`；`_number_field_role=threshold`；全局 allowed=`[0.5,0.6,0.75,0.9]`，但按实际字段核对时 token 中没有 0.75 字段 | `[]` |
| 17/20 | `…且 PIM 响应未达到强候选标准（0.90）` | `fabricated_value 0.90` | `_explicit_threshold_citation_before=False`；`_rule_threshold_context_at=False`；`_is_legal_threshold_comparison=False`；`_number_field_role=response`；按 PIM 实际响应字段核对失败（实际候选 c4 响应 0.841） | `[]` |
| 全部 7 个 gpt turn | 修复后逐轮 `findings()` | 旧共 4 条（0.75×2、0.90×2） | 上述同一路径 | **0 条** |

根因分解：
1. `_RULE_THRESHOLD_WORD_BEFORE` 在 `强候选阈值（`、`强候选标准（` 上先匹配到较早的 `强候选`（而不是后面的 `阈值/标准`），随后 `_explicit_threshold_citation_before()` 把比较前缀 `低于`/`未达到` 判为“这是比较后的实测值”，返回 `False`；但按 §14.163 的本意，只有没有显式阈值词的“未达强候选标准（X）”才可能是被比较测量，含 `阈值` 的规则引用不能这样一刀切。
2. `_compared_standard_cue()` 只对匹配到的阈值词片段做判断；由于正则先匹配 `强候选`，它把 `强候选标准（0.90）` 当成 compared measurement，而 `_number_field_role()` 退到 `response`/`reliability`/`threshold` 角色。
3. §14.166 AD-1 的 `_is_legal_threshold_comparison()` 只检查紧邻数字前的 `_COMPARATOR_BEFORE_RE`（或紧后规则比较词）；`低于强候选阈值（0.75）`、`未达到强候选标准（0.90）` 的比较词与数字之间隔着 `强候选阈值（`/`强候选标准（`，所以 `comparison=False`，合法阈值比较被漏掉。
4. `_rule_threshold_context_at()` 同样只认紧邻数字的显式阈值/符号/比较词；这里数字在括号内，前文先经过比较词和规则词，未被识别为阈值上下文，于是落入实测数值检查。`_check_number()` 只按已投递 token 的实际字段值比对，0.90/0.75 都不在 token 数值中，最终报 `fabricated_value`。
5. `_allowed_rule_thresholds()` 返回全局并集而非按专家/指标/指标名约束；即使触发阈值分支，也缺少“PIM 阈值 0.75”“TruFor 可靠性阈值 0.75”这类错误作用域拦截能力。

### 1.4 0.75/0.60/0.90 是否存在相同问题
- **0.90（PIM 响应阈值）**：1002 A3 原始轮与纠错后仍被报 `fabricated_value`，直接导致 `failed`。
- **0.75（TruFor 响应阈值）**：与 0.90 同一触发链；1002 A0/A1/A2/A3 四个跑次均出现（A0/A1/A3 原记录 `failed`，A2 因模型把 0.75 改写成 `≥0.75` 才 `pass_after_correction`）；另外 `TruFor 区域响应未达到强候选阈值（0.75）` 在独立复现中同样被误报。
- **0.60（TruFor 同区可靠性阈值）**：带专家名时同样误报（如 `TruFor 同区可靠性未达到强候选要求（0.60）` → 旧 `fabricated_value 0.60`）；不带专家名时旧校验器因没有 subject 直接跳过数值检查（表面通过但属于漏检路径，并非正确识别阈值）。修复后两者都按规则阈值正确通过。
- 结论：**1002 是校验器误判，不是模型虚构数值**；原 §14.177 报告/计划/问题清单中“模型仍写虚构 0.90 阈值”的归因已更正，原始 A3 records/traces 保持不变。

## 2. 修复语义与实现（`utils/evidence_ledger.py`）

### 2.1 规则阈值来源复用
- 通过 lazy `_strong_rule_thresholds()` 从 `state_machine.candidate_policy` 读取 `PIM_STRONG_MEAN_RESPONSE=0.90`、`TRUFOR_STRONG_MEAN_RESPONSE=0.75`、`TRUFOR_STRONG_RELIABILITY=0.60`，避免循环 import 且不新增独立阈值源；`_local_rule_thresholds()` 与兼容属性 `LOCAL_RULE_THRESHOLDS` 继续保留本地诊断 0.5/PROBE 边界 `(0.2,0.4,0.6,0.8)` 结构。
- 阈值作用域按专家（TruFor/PIM，同子句同时出现两专家时不强行绑定 last expert）与指标（response/reliability）分别校验；指标取数字前后最近指标词，后缀优先，去除跨子句 sentence-level 指标 fallback。

### 2.2 数值分类规则
1. **显式规则阈值短语**（`强候选标准/阈值/要求`、`判定/诊断阈值`、英文 `strong-candidate threshold/standard/requirement/criterion` 等）：按专家/指标严格检查；声明式错误作用域仍报 `unsupported_rule_threshold`（如 `PIM 强候选阈值 0.75`、`TruFor 强候选阈值 0.90`、`TruFor 同区可靠性阈值 0.75`、`PIM 可靠性阈值 0.60`）。
2. **带比较前缀的规则标准引用**（`未达/低于/高于/接近…强候选标准/阈值（X）`，中文/英文/冒号/括号/`≥≤`）：仅当 X 属于已知规则阈值（局部阈值或上下文 PROBE 边界）时按阈值比较处理，并校验专家/指标作用域；未知数值如 `0.999`、`0.533418`、`0.53` 仍按实测值/发明阈值走原拒绝路径。
3. **只有比较符号/比较词、没有显式阈值词**：保留 §14.166 AD-1 合法阈值比较兼容；符号 `>`/`<`/`≤`/`≥` 在值为已知阈值或规则上下文时按阈值处理，否则按实测值核对。
4. **隐式/无主语测量表达**（`响应0.826`、`可靠性0.60`、`测得…`、`response is 0.90`、`Expert detection result is 0.90` 等）：有主语时按原专家绑定；无主语时进入通用测量核对（只覆盖测量/专家/响应/可靠性/分数/result 等 cue，不误伤 AUROC）；真实测量值即使恰好等于阈值也按实际字段核对，不等于阈值即可放行。
5. **同句实测值+规则阈值拆分**：`PIM 当前区域响应0.826，低于强候选标准0.90` 中 0.826 按实际字段核对，0.90 按 PIM 规则阈值核对；把实测值写错（0.999）仍报 `fabricated_value`，把 PIM 阈值写成 0.75 仍报 `unsupported_rule_threshold`。
6. **AD-1 与归因边界保持**：保留逗号子句专家主语绑定、候选 ID 列表保护、合法阈值比较兼容与非法边界拒绝；`_explicit_threshold_citation_before()` 先判比较前缀，避免把 `低于阈值（0.4109）` 误当阈值声明；修复候选 ID 在数字后出现时的归属；`_named_sources()` 对裸 `局部编辑/局部篡改/局部操作/局部操纵/局部定位` 等通用别名仅在后接 `专家/工具/检测器/检测/分数/模型/结果/测量` 时视为点名 TruFor，避免“局部编辑迹象”等普通词误触 `fabricated_expert_result`；`_dedupe()` key 加入 value/field 以保留同句多个不同错误值。

## 3. 测试与离线回放

### 3.1 单测
- 新增 `tests/test_evidence_threshold_citation_14178.py` 8 项：
  1. 阈值定义复用 `candidate_policy` 常量；
  2. 1002 A3 原始 closing 与全部 7 个 gpt turn 均 clean；
  3. 中英文合法规则阈值引用（括号、冒号、比较符号、≥/≤、must reach 等）；
  4. 等于阈值的真实测量通过、虚构测量 0.90/0.75 仍拒绝（中英文双值句均检查）；
  5. 无主语测量声明（专家检测结果0.90 / Expert detection result is 0.90 / 当前区域响应0.999）仍拒绝；
  6. 错误专家/指标阈值拒绝（PIM≥0.75、TruFor≥0.90、TruFor可靠性0.75、PIM可靠性0.60、符号/英文错误阈值等）；
  7. 同句实测值+规则阈值拆分；
  8. §14.166 AD-1 回归（合法比较保留、0.999/0.533418/0.53 仍拦截）。
- 全量 `pytest -q`：**2086 passed, 6 skipped, 2 warnings in 81.13s**（exit 0，2026-12-23 13:57 CST）。
- 相关定向测试（引用/证据账本/空间证据/阈值/重写等 14 个文件）：**258 passed in 5.69s**。

### 3.2 离线回放配置与覆盖
- 脚本：`scripts/replay_evidence_validation_14178.py`；baseline 动态加载 `git show fbe94e9a:utils/evidence_ledger.py`（sha256 `7672eee276a6cb0b1845a881b5dd5464bdc82f9ca64e52601365882c9ef7c17c`），after 为当前工作树 `utils/evidence_ledger.py`（sha256 `707d0a9af7c64b69c175abeacd2e6b85693f88af38e820a022255f40b2519e8d`）。
- 对每个会话只累积该轮之前实际投递的 evidence tokens，重建 Old/New `Ledger` 后对原始 assistant 输出调用 `findings()`；覆盖 first/intermediate/correction/final 及 first_final closing 轮；无缺失 evidence（missing_evidence=0）、无运行异常（errors=0）。
- 覆盖数据集：§14.175–§14.177 代表/历史 A0/A1/A2 各16 + A3 6（54 会话）；§14.173 80图深判 pilot50+eval30（80 会话）；§14.173 已有60图深判 D1（60 会话）；原200图深判 `inference_acceleration_14166_20261221/A`（200 会话）。合计 **394 有效会话，1111 裁决轮**：first_closing 384、intermediate_closing 333、final_closing 371、correction 13、first_final_closing 10。
- 产物：`replay_summary.json`、`per_round_compare.csv`、`changed_cases.jsonl`（37 条拒绝→通过）、`changed_findings.csv`（43 条 removed + 0 added）、`remaining_defects.jsonl`（17 条残留轮）、`repro_1002.json`。

### 3.3 回放统计（baseline→after）
| 数据集组 | 会话 | 裁决轮 | 有缺陷轮（前→后） | finding（前→后） | 拒绝→通过轮 | 新增拒绝轮 | 持续轮 | 移除 finding | 其中阈值/引用相关 | 新增 finding |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| §14.175–177（A0/A1/A2/A3） | 54 | 158 | 11→0 | 12→0 | 11 | 0 | 0 | 12 | 12 | 0 |
| §14.173 80图（pilot50+eval30） | 80 | 230 | 10→4 | 12→6 | 6 | 0 | 4 | 6 | 5 | 0 |
| §14.173 60图深判 D1 | 60 | 164 | 11→6 | 15→6 | 5 | 0 | 6 | 9 | 6 | 0 |
| 原200图深判 A | 200 | 559 | 22→7 | 24→8 | 15 | 0 | 7 | 16 | 12 | 0 |
| **合计** | **394** | **1111** | **54→17** | **63→20** | **37** | **0** | **17** | **43** | **35** | **0** |

- 记录状态下共有 pass 380、failed 11、pass_after_correction 3；回放修复后所有修复轮均由 `before_defects>0` 变为 `after_defects=0`，但本报告**只评价校验逻辑，不把反馈减少计为准确率/耗时提升**。
- 37 个拒绝→通过轮按轮类型：intermediate_closing 22、correction 8、first_closing 7；没有改变 `final_closing`/`first_final_closing` 轮（这些轮原旧校验已通过或仅保留非阈值残留）。
- **1002 全历史**：A0/A1/A2/A3 四个跑次共 12 条旧 finding、11 个轮次（A0 3条/3轮，A1 3条/3轮，A2 2条/2轮，A3 4条/3轮）全部为同一阈值误判；修复后全部 clean，原 A2 的 `pass_after_correction` 与 A0/A1/A3 的 failed 记录保留不变。
- 逐条归因（43 条 removed）：
  - **35 条规则阈值/阈值比较误判**：
    - `fabricated_value` 26 条：合法规则阈值引用 `0.75`×21（TruFor 响应强候选阈值）、`0.60`×3（TruFor 可靠性强候选阈值）、`0.90`×2（PIM 响应强候选阈值）。
    - `unsupported_rule_threshold` 8 条：实测值放在“低于/接近阈值（X）”中被旧逻辑误认成阈值声明：`0.4109`×3、`0.58`×3、`0.531`×1、`0.517`×1；修复后按实测值核对并与已投递 token 匹配。
    - `misattributed_field` 1 条：同句第二个实测值 `0.505`（c2 mean_response）被误归为 threshold。
  - **8 条通用本地别名误归因** `fabricated_expert_result`：句中没有点名 TruFor 的实际检测结果却是否定/假设/计划措辞（如“即使 trufor 或 pim 返回局部编辑证据”“显示器”等）；修复后不再把裸“局部编辑”等通用词当作 TruFor 已测量事实。
  - `removed_unclassified=0`，即 **0 条错误放行**；removed 中没有任何真实虚构测量值。
- 17 个持续残留轮 / 20 条 finding（均为修复前已存在、非新增拒绝）：
  - `fabricated_expert_result` 12 条：假设/否定/将来时提及（如“即使 trufor 或 pim 返回…”“其结果可能显示…”“其返回的 anomaly_map…”）仍被旧/新校验器报出；本轮未扩大修改范围。
  - `misattributed_field` 3 条：`0.9805` 被写成“PROBE 高置信度AI生成概率”的字段归类残留。
  - `misattributed_value` 3 条：`0.4056`×1、`0.0001`×2 的 PROBE 分数/概率字段归因残留。
  - `unsupported_rule_threshold` 2 条：`可靠性均极低（≤0.18）` 的非法边界写法（AD-1 旧行为也拒绝，非合法阈值）。
- **历史真实虚构数值识别**：本次回放的 43 条 removed 经逐句核对均为合法阈值/实测比较或通用别名误报，没有将真实虚构数值放行；同时新增/既有回归验证下列会继续被拦截：
  - 虚构实测：`PIM 在该区域的平均响应为0.90`（实际0.826）、`PIM response is 0.90`、`TruFor 测得区域响应0.90、可靠性0.75`（中英文）、`专家检测结果为0.90`、`Expert detection result is 0.90`、`当前区域响应0.999`。
  - 错误阈值/作用域：PIM 写0.75、TruFor 写0.90、TruFor可靠性写0.75、PIM可靠性写0.60、PIM符号比较0.75、英文错误阈值。
  - AD-1 非法值：0.999、0.533418、0.53；同句 0.999 与合法0.90 会分别只报 0.999。

## 4. 五问结论

1. **1002 是模型虚构数值还是校验器误判？** 校验器误判。0.90 是系统规则 `PIM_STRONG_MEAN_RESPONSE`，0.75 是 `TRUFOR_STRONG_MEAN_RESPONSE`；1002 A3 原始句子是“未达到强候选标准（0.90）/低于强候选阈值（0.75）”，模型没有虚构阈值。修复后该 trace 全部 7 个 gpt turn 均通过；§14.177 相关错误归因已同步更正并保留原始 records/traces。
2. **此前 AD-1 为什么没有覆盖这种表达？** AD-1 只处理“比较词紧邻数字”的合法阈值比较和显式阈值词紧邻数字的引用；`强候选标准/阈值（0.90/0.75）` 中比较词与数字间隔着规则词和括号，`_is_legal_threshold_comparison` 的比较检查为 False；`_explicit_threshold_citation_before` 又因正则先匹配 `强候选` 而把比较前缀判成实测值；`_compared_standard_cue`/`_number_field_role` 随之退到 response/threshold；同时 allowed thresholds 是全局并集，无专家/指标作用域，也无法识别无主语/英文/比较符号变体。
3. **历史评测中有多少次类似错误退回？** 394 会话/1111 裁决轮中，37 个裁决轮（涉及 20 个会话）从拒绝变通过，共移除 43 条 finding：35 条阈值/引用相关（含 26 条合法阈值被报 fabricated_value、8 条实测值被误报 unsupported_rule_threshold、1 条实测值误归因为 threshold）+ 8 条通用本地别名误归因；**新增拒绝 0 轮、新增 fabricated 0 条、错误放行 0 条**。其余 17 轮/20 条为修复前已存在的非阈值残留；另有 1002 A0–A3 共 11 轮/12 条全部修复。
4. **修复后是否仍能拦截真实虚构测量值和错误阈值？** 是。回归测试覆盖虚构测量0.90/0.75（中英文、双值句）、无主语“专家检测结果0.90”、0.999、AD-1 0.999/0.533418/0.53，以及 PIM阈值0.75/TruFor阈值0.90/TruFor可靠性0.75/PIM可靠性0.60/符号及英文错误作用域，全部仍产生 defect；同句实测与阈值拆分正确。回放中也没有任何真实虚构数值被放行。
5. **是否建议直接合并 main、是否需真实模型复测？** 本修复只改校验器及测试，不涉及模型输出/提示词/策略/阈值/投递，全量测试与 394 会话离线回放均通过、无新增拒绝；建议用户复核后**可直接合并 main**（本轮按要求暂不合并）。**不必为验证本修复单独跑 GPU 真实模型复测**；如后续要评估“减少错误修正反馈后模型结案/采纳变化”，可作为单独批准的实验，但不要把回放反馈减少折算成准确率/耗时收益。

## 5. 范围与残余

- 本轮未修改 `state_machine/controller.py`、`state_machine/candidate_policy.py`（仅读取常量）、提示词、工具/投递、最终裁决、synthesis、推理配置；未运行新 GPU 任务；未合并 main。
- 残留问题记录于 `KNOWN_ISSUES.md §AR`：模型采纳/反证/弃权（原 AP/AQ）、partial/weak/containment 的 synthesis 完整性、残余 17 轮/20 条非阈值引用校验残留、主动调查/PIM路由/调查裁决分离、文档域/小图能力等仍挂起。
- 产物：`scripts/replay_evidence_validation_14178.py`、`tests/test_evidence_threshold_citation_14178.py`、本目录 `replay_summary.json`、`per_round_compare.csv`、`changed_cases.jsonl`、`changed_findings.csv`、`remaining_defects.jsonl`、`repro_1002.json`、`REPORT_14178.md`。
