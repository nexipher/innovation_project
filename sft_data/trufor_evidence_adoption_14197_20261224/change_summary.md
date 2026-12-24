# §14.197 TruFor 证据语义与采纳方式调整：分析与变更摘要

日期：2026-12-24；分支：`codex/trufor-evidence-adoption`（基于 `baseline-14.196` / `e2ee3d4f`）。
本轮只调整模型可见语义、提示词组织、工具返回文本与状态提示；**不新增控制器阈值/强制调用/裁决字段/正则规则/融合公式/调查阶段**，不改专家权重、原始测量、候选算法、标签定义、校验与采纳保护。

## 一、修改前代码事实核对（对应任务 §二 的 10 个问题）

1. **TruFor 图级分数的计算/记录/投递**
   - `experts/trufor.py`：上游 TruFor 单次 forward 产出 anomaly map、confidence map 与图级 `score`（`raw_metric`）；`RECIPE_VERSION="trufor-v1"`，缓存按输入 BGR 字节+权重 SHA+recipe 键控。
   - `state_machine/evidence_tokenizer.py::EvidenceTokenizer.tokenize` 将 `raw_metric`/`threshold` 写入完整 token；`controller.py` 在 `EvidenceTokenizer.tokenize(...)` 后补 `call_id`/`capability`、候选、artifact 等。
   - `EvidenceTokenizer.model_visible` 的 `local_manipulation` 分支把 TruFor 图级分数放入 `visible["score"]["value"]`，`direction="higher_is_local_manipulation"`，`threshold` 默认 0.5；图级分档 `trufor_score_band` **只在 deep 模式写入** `score.band_note` 与 `reading`，fast 模式不显示该分档。
   - 控制器深判局部返回提示 `_deep_local_evidence_note` 又以 `本次 trufor 图级异常分数 ...（band）` 重复一次；状态行 `_state_line` 再重复一次分数值/方向（`manipulation_anomaly_score=...（该值的方向：...）`）。

2. **图级分数是否进入实际模型输入、字段与措辞**
   - 是。完整 token 与模型可见 token 均含 `score.value`（原始分数）与 `score.threshold=0.5`；deep 还有 `score.band_note`（如“图级异常信号很强”）与 `reading` 中 `图级异常分数 X（band）`；fast 仅 `score.value` + 通用局部 `direction_for_this_value`（“above threshold — a local manipulation candidate; NOT proof...”）+ `raw_band` 通用五档阅读注记。当前措辞把图级分数与区域响应共用同一局部描述，未明确图级分数判断“存在局部篡改的嫌疑”的独立职责。

3. **区域响应与可靠性的分档**
   - `state_machine/evidence_tokenizer.py`：`local_response_band` 五档：`<0.5 低于候选提取阈值`、`<0.6 接近候选提取阈值`、`<0.75 区域响应中等`、`<0.9 区域响应明显`、`>=0.9 区域响应很强`。
   - `reliability_band` 五档：`<0.2 很低`、`<0.4 偏低`、`<0.6 中等`、`<0.8 较高`、`>=0.8 高`。
   - `local_candidate_pack` 仅在 deep 模式把 `strong_candidate`/`strength_basis`/`response_band`/`reliability_band`/`per_source` 附到候选；fast 模式 `candidate_regions` 仅投原始 `_CANDIDATE_FIELDS`。

4. **`strong_candidate` 在哪些位置影响模型判断**
   - 定义：`state_machine/candidate_policy.py`：TruFor strong = own-region `mean_response>=0.75` 且同区 `reliability>=0.60`；PIM strong = own-region `mean_response>=0.90`（无可靠性图）。计算函数 `trufor_strength_assessment`/`pim_strength_assessment` 未改。
   - 模型可见：deep token 的候选字段 `strong_candidate`/`strength_basis`；`message_builder.py` 的 `CANDIDATE_EVIDENCE_POLICY_EN`、`DEEP_CANDIDATE_DECISION_GUIDANCE/RULE`、`JOINT_GUIDANCE`；`controller.py` 的 `_deep_local_evidence_note`、`_state_note`、LAST CHECK 局部结案反馈（`tampered_without_strong_candidate` 等，仅提示/审计，不改标签）；审计 `_candidate_audit_record` 读取同一定义。fast 当前不接收 `strong_candidate` 字段，但系统提示 `FAST_GUIDANCE/FAST_LOCAL_EVIDENCE_*` 以“strong local evidence”措辞影响判断；fast 返回提示不含 strong 字段。

5. **是否让模型误以为只有 `strong_candidate` 才能判 Tampered**
   - 有风险。`JOINT_GUIDANCE`/`DEEP_CANDIDATE_DECISION_RULE` 虽写“strong_candidate 是证据强度标记，不是标签”“非强候选可支持”，但同时大量重复 “strong TruFor + high reliability ... independently support”，并把 `CANDIDATE_EVIDENCE_POLICY` 的充分性条款以 strong 优先叙述；`controller.py:5810` LAST CHECK 在 `tampered_without_strong_candidate` 时仍要求额外解释；§14.195 实证 73/136 报告出现“未达强/非强”，其中 65/73（89.0%）最终 Uncertain/Not tampered。需要明确“高响应+较低可靠性仍可用”“中等图级分数/孤立高响应结合具体内容判断”“strong 不是必要条件”。

6. **是否让模型误以为必须肉眼看到编辑痕迹才能采纳专家**
   - 存在矛盾。提示虽有“局部编辑可能肉眼难辨/无需先看出改了什么”（FAST/ DEEP / JOINT / token reading），但旧 fast `PROMPT_TAIL_RULES` 末尾仍写 “A local anomaly response is a candidate, not proof; if you describe it as only a candidate and cannot name a supported content change, use local Uncertain, not Tampered. A mid-band anomaly score ... without same-region reliability and a concrete content change, use local Uncertain... A high-band score in a non-content area is also a candidate, not Tampered.” 同时多处要求“结合原图和同区内容支持”且缺乏允许“无可见痕迹但强证据支持 Tampered”的正向示例，容易被模型理解为必须肉眼看到具体改动或命名内容变化。需要统一替换为“允许在无法肉眼看到痕迹/还原原图/确定编辑方式时判 Tampered”。

7. **图级证据是否被区域描述淹没/遗漏/错误解释**
   - 有。deep 中图级分数只以 `band_note` 简短标签出现在 token `score`/`reading` 与重复的 `_deep_local_evidence_note`，而长候选 `candidate_regions_note`、PIM/空间说明、`DEEP_CANDIDATE_DECISION` 与状态提示占用大量篇幅；fast 甚至不显示图级五档方向。图级分数未在提示中明确“判断是否存在局部篡改的图级检测输出、不定位、不等于整图 AI 生成概率”，也未说明高图级分（≥0.8）应优先认真检查相符局部证据、中段需审慎。需要按“图级概况 → 候选区域 → 视觉附件 → 后续选择”的逻辑组织 token/提示文本（不改视觉附件数量/顺序）。

8. **PIM 当前在什么情况下被建议首调或复核**
   - 工具注册 `experts/capability_registry.json` 的 `model_note`：PIM 可在原图已见具体 filled/redrawn/replaced 区域且定位优先时首调；TruFor 在需要通用局部检查或异常/可靠性图时首调/复核；两者顺序自主。`DEEP_PIM_GUIDANCE`/`_state_note`/局部复核提示/状态注记已有“疑点可调用另一位局部专家”“基于具体疑点选择”，但缺少 §七 的具体 PIM 复核触发清单（高图级分但主候选可靠性不足/与内容不吻合、低图级分但内容指向集中高响应、疑似填补重绘替换、仅视觉直觉欲否决强 TruFor、异常覆盖完整对象、多个分散小候选），也缺少“证据充分无需机械调用”的明确清单。

9. **是否要求既继续调用工具又必须立即提交 verdict 的冲突**
   - 有。`controller.py::_deep_local_evidence_note` 以 “本轮必须在 verdict 中明确回答主要自有候选 ... 采纳则 local_manipulation=Tampered；排除则...；若不能...判 Uncertain” 收尾，未条件化；同轮还可能附加局部复核提示“可以调用另一位局部专家复核”及动作协议“每轮恰好一个动作”；在 LAST CHECK 的 `_local_closing_retest_note` 虽写“若需要补测...只输出一个 call；若直接结案...”，相对清晰，但工具返回提示与通用动作协议存在明显语义冲突。应改为条件表达：“如果决定结案，请在裁决中说明相关候选；如果仍有能改变结论的具体疑点，可以继续调用适用工具；不要同轮既调用又裁决”。

10. **快判与深判是否存在相互矛盾的专家证据解释**
   - 有。fast 与 deep 各自拼装多段重叠文本：`FAST_GUIDANCE`/`FAST_RULE`/`FAST_LOCAL_EVIDENCE_GUIDANCE`/`FAST_LOCAL_EVIDENCE_RULE` 与 deep 的 `JOINT_GUIDANCE`/`DEEP_CANDIDATE_DECISION_*`/`DEEP_LOCAL_EXPLANATION_*`/`CANDIDATE_EVIDENCE_POLICY_*` 分别维护 strong、可靠性、视觉反证、同区、PIM、弃权口径；deep 用 `strong_candidate` 字段、fast 无字段；fast 经 `restore_fast_prompt()` 回退部分旧措辞，旧 tail 仍有“mid-band/high-band 需内容变化”限制；两模式对“高响应低可靠性”“未达强候选”“PIM 复核”表述不完全一致。本轮将抽出共享证据语义层，统一三指标职责、局部证据采纳与 PIM 复核原则，再分别保留 FAST 快速结案/低分方向 Real 与 DEEP 完整裁决/synthesis 的差异。

## 二、本轮修改原则（不改变控制器裁决规则）

- 共享语义：`mllm/evidence_semantics.py` 提供三指标职责、五档图级方向说明（不改原始分数/阈值/既有五档边界/标签名称）、局部证据采纳原则与 PIM 自主复核原则；`message_builder.py` 在 fast/deep 系统提示中统一注入一次，替换/压缩重复冲突段落。
- 快判/深判提示：保留 PROBE 五档与低分方向 Real、FIRST LOOK/LAST CHECK 默认、动作协议、single-tool/自主首调/Real 复核、独立 synthesis；仅按 §六–§八 更新局部证据/PIM/结案表达与条件化动作说明。
- 工具证据包：token 中图级分数首次放在最前并补充明确职责说明（不新增 token JSON 字段，沿用 `score.value/band_note/reading` 与现有文本）；fast/deep 均显示 TruFor 图级五档方向与候选响应/可靠性分档语义；deep 返回提示不再重复完整候选数值/图级数值；fast 返回提示不再重复全部数值；视觉附件顺序/数量/预处理不变。
- 状态提示：保留调查状态/预算/权限/动作格式与事实（不改 tracker/objective/validation），去掉每轮重复的完整定义与数值复述，改为引用上文 token/共享规则；`_state_line` 不重复数值（仅记录已测量与 evidence_id）。
- synthesis：只在已有证据口径段补充三指标职责澄清，不改裁决/不改输入结构。
- 严格禁止：新阈值/强制调用/新 LAST CHECK 项/新正则语义规则/新 JSON 字段/融合公式/新轮次/固定顺序/样本 ID/文件名/GT 分支；不改专家、缓存、候选算法、校验/采纳逻辑。

## 三、实际修改文件、函数与提示变化（2026-12-24，提交前记录）

### 3.1 修改文件/函数
- **新增 `mllm/evidence_semantics.py`**：共享模型可见语义单一来源：`TRUFOR_METRIC_SEMANTICS_EN`（图级分数五档方向与职责、区域响应、同区可靠性、strong_candidate 非必要条件）、`LOCAL_ADOPTION_EN`（6.1–6.6 局部证据采纳/视觉反证/高响应中低可靠/中图级孤立高响应/低图级局部强响应）、`PIM_REVIEW_EN`（7.1 七类自主复核触发、7.2 无需机械调用、7.3 融合/空间/不虚构 PIM 指标）、`ACTION_CLOSING_EN`（条件化结案/继续调用）、`LOCAL_SEMANTICS_CN`、`CONDITIONAL_ACTION_CN`。未含任何样本 ID/数据集/GT/阈值逻辑。
- **`mllm/message_builder.py`**：
  - `build_forensic_prompt` 在工具说明与 token 阅读规则之间按工具池条件注入共享语义（fast/deep 共用同一文本；无 trufor/local/pim 时相应块不注入，保持 probe-only 历史提示结构）。
  - 重写/压缩重复段落：`JOINT_GUIDANCE`、`DEEP_PIM_GUIDANCE`、`DEEP_PIM_RULE`、`DEEP_LOCAL_EXPLANATION_GUIDANCE`、`DEEP_LOCAL_EXPLANATION_RULE`、`DEEP_CANDIDATE_DECISION_GUIDANCE`、`DEEP_CANDIDATE_DECISION_RULE`、`FAST_GUIDANCE`、`FAST_RULE`、`FAST_LOCAL_EVIDENCE_GUIDANCE`、`FAST_LOCAL_EVIDENCE_RULE`、`PROMPT_TAIL_RULES` 的 fast-only 尾部。
  - 删除/替换旧冲突表达：fast tail 的“mid-band/high-band 需 concrete content change 否则 local Uncertain”、多处重复的 strong/可靠性/同区定义、重复的“必须回答主要候选/必须继续调用”并存表达；改为指向共享语义与条件化动作说明。
  - `INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT` 在既有“证据口径/数值区分”段加入三指标职责澄清（图级分数不定位/非整图 AI 概率；响应定位；可靠性为预测质量非篡改概率；不乘/不当独立专家；非强/中低可靠高响应仍可支持），不改 synthesis 输入结构/裁决。
  - `TOOL_MEASURES["trufor"]` 同步为三职责措辞（当前注册表 `model_note` 覆盖，属一致性清理）。
- **`mllm/legacy_fast_policy.py`**：`restore_fast_prompt` 继续保留已验证的 fast PROBE 工具说明（低分方向 Real）与 §14.84 raw_band 阅读注记；不再用旧 FAST_REAL/FAST_RULE10_11 覆盖新的快判共享语义。旧常量保留作历史参考。
- **`state_machine/candidate_policy.py`**：`CANDIDATE_EVIDENCE_POLICY_EN/CN` 文字压缩并统一三指标/strong 非必要/高响应中低可靠可用/非强可支持/不乘/同区非证明/水印作用域；`TRUFOR_STRONG_*`、`PIM_STRONG_*` 与 `trufor_strength_assessment`/`pim_strength_assessment` 数值逻辑**未改**。
- **`state_machine/evidence_tokenizer.py`**：
  - 新增 `trufor_score_band_meaning(value)`；`trufor_score_band` 标签和边界不变。
  - `EvidenceTokenizer.model_visible` 局部分支：图级分数五档方向与“不定位/非整图 AI 概率/不能证明具体候选/不重复计第二专家”写入 `reading`，fast/deep 均显示 `band_note`；保留原 `score.value/threshold/raw_band`；PIM 明确无图级分数/无可靠性/无置信图且 `threshold` 不是图级分数阈值；候选 note 增加响应=定位强度、可靠性=预测质量非篡改概率、不乘、高响应+中低可靠仍有效、strong 非必要等语义；artifact_meaning 将“低可靠不要依赖”改为“结合其他证据、不使高响应无效”；局部 token 键顺序整理为图级概况→候选区域/空间→视觉附件→后续提示（视觉附件内容/顺序/预处理未改，未新增 token 键）。
- **`state_machine/controller.py`**：
  - `_fast_local_evidence_note`、`_deep_local_evidence_note` 重写：仅报告主要自有候选 ID 与分档/状态，完整数值/bbox/图级分数/空间关系指向紧邻上方 token（不重复拼接）；保留返回 dict 全部审计字段；新增 fast own/other 归属分离；`_deep_local_evidence_note` 末尾强制 verdict 改为 `CONDITIONAL_ACTION_CN` 条件化表达；保留 `_spatial_relation_note_hint` 非数值空间关系指针；无自有候选时保持“不把他专家数值算作本次确认”语义。
  - `_state_line` 不再重复分数值/方向（仅列已测量与 evidence_id，细节见上方 token）；`_state_note` 局部说明去掉每轮重复的长定义，保留状态/预算/权限/动作格式与“局部输出只能是.../局部 Tampered→总体 Fake/当前已有有效局部测量”等事实，并指向系统提示共享语义。
  - LAST CHECK `tampered_without_strong_candidate` 反馈与 `_local_closing_retest_note` 文字更新：strong 非必要、高响应+中低可靠仍可能有效、不得仅因可靠性<0.60 或未达强档自动否定；条件化补测/结案语句保持；**未改**验证触发条件/阈值/采纳规则/正则模式/裁决 schema。

### 3.2 未改变项确认
- 未新增控制器阈值、强制工具调用、LAST CHECK 检查项、证据采纳门、弃权条件、语义正则、工具顺序、裁决 JSON 字段、融合公式、调查阶段或模型调用轮次。
- 未改专家权重/缓存/原始测量、候选生成/排序/ID/IoU/空间关系算法、图像预处理、25%裁剪、vLLM/生成参数、工具预算/轮次、最终校验/纠正采纳/报告原文保护逻辑、PROBE 五档与 fast 默认配置。
- 未按 sample_id/数据集/文件名/GT 分支（专项测试扫描修改文件）。

### 3.3 修改前后 system/synthesis 提示大小与 hash
| 提示 | 修改前 chars / sha16 | 修改后 chars / sha16 | 变化 |
|---|---|---|---|
| fast system（probe,trufor,pim） | 27,754 / `7d4bfa117fab7a84` | 33,167 / `bbe0e3e86fce3431` | +5,413 (+19.5%) |
| deep system（probe,trufor,pim） | 44,569 / `8270f418371e3fea` | 45,833 / `9f36f652cdb7e524` | +1,264 (+2.8%) |
| independent synthesis | 1,865 / `aad42ae1eeb5f3dd` | 1,992 / `476b1bfb677b9414` | +127 (+6.8%) |

- 完整提示前后文本与 unified diff：`prompt_before/`、`prompt_after/`、`prompt_diff/`。
- TruFor/PIM 返回提示、状态提示修改前后的实际长度在代表样本运行后记录于 `REPORT_14197.md`（运行时实际消息测量；此处不估算）。

### 3.4 初步验证
- 新增 `tests/test_evidence_semantics_14197.py`（13 tests，含真实缓存 d079 token 经 `EvidenceTokenizer.model_visible` → `build_messages` 渲染、实际 mock 控制器 fast/deep 一轮工具返回与状态提示验证、无样本/数据集分支扫描）。
- 全量 `pytest -q`：2206 passed, 6 skipped, 2 warnings（87.19s）。


## 四、补充：运行时实际提示/状态消息长度与最终验证

- 实际 trace 消息长度（`analysis/message_lengths.json`；均值 chars）：
  - fast 16图 A0→A1：TruFor 返回提示 414.2→213.8（−48.4%）；PIM 提示 514(n=1)→无 PIM 调用；状态提示 898.4→815.0（−9.3%）；TruFor token JSON 8395.0→9767.6（+16.4%）；单会话 input tokens 合计 674,509→704,449（+4.4%）。
  - deep 16图 B0→B1：TruFor 返回提示 1673.9→459.0（−72.6%）；PIM 提示 2159.0→619.5（−71.3%）；状态提示 1083.2→945.9（−12.7%）；TruFor token JSON 11990.7→13197.4（+10.1%）；input tokens 1,092,677→1,096,622（+0.4%）。
  - 跨域12 快/深同样：fast TruFor 提示416.8→213.7、状态949.5→828.6；deep TruFor提示1774.8→476.5、状态1047.5→947.6、input966,779→797,676（−17.5%）。
- 系统提示/合成提示尺寸与 hash 见 §3.3（deep 已更新为 45,833 chars/`9f36f652cdb7e524`，含补充三问题段；fast 仍 33,167/`bbe0e3e86fce3431`）。
- 最终验证：全量 `pytest -q` **2206 passed, 6 skipped, 2 warnings in 87.31s**（`tests/pytest_14197_full.txt`）；8 个运行臂 records 总数与 wall 见 `analysis/run_manifest_summary.json`；28 案例工作台构建 0 missing、JS `node --check` 通过、ZIP SHA 校验通过。
- 运行中发现的 1 例 formal 系统失败（B1 16图 `51724_authentic`）源于既有 same-region 校验器的“同区可靠性”字段措辞+否定句窗口边界；已记录 KNOWN_ISSUES BD-1，本轮未修改校验/采纳逻辑，raw/valid 并列报告。
