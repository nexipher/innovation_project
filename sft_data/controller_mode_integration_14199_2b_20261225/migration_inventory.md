# §14.199.2b A1 快判 / B0 深判迁移清单

本清单由 `migration_inventory.csv` 展开，逐项说明快判专属、深判专属、共享逻辑及“不迁入”的 B1 深判改动。

| 文件/组件 | 归属 | 处理 | 原因/验证 |
|---|---|---|---|
| `mllm/evidence_semantics.py`（新模块，4 段英文共享语义常量） | fast 专属使用 | 新增；仅 fast prompt/证据说明使用，保留 A1 原文以匹配 hash | §14.197 A1 系统提示；不得整体迁入使 B0 采用 B1 语义 |
| `mllm/legacy_fast_policy.py::restore_fast_prompt` | fast 专属 | 按 §14.197 更新：只恢复 PROBE 措辞与 FAST_RULE7，不再替换 FAST_REAL/FAST_RULE10_11 | A1 fast prompt hash `bbe0e3e86fce3431` |
| `mllm/message_builder.py`：FAST_GUIDANCE / FAST_RULE / FAST_LOCAL_EVIDENCE_* / PROMPT_TAIL_RULES_FAST / fast 分支 shared semantics | fast 专属 | 迁移 A1 文本；shared semantics 仅在 `request_mode=="fast"` 追加 | A1 system prompt 33,167 chars/`bbe0e3e86fce3431`，与 §14.198 A1 历史逐字节一致 |
| `mllm/message_builder.py`：JOINT_GUIDANCE / DEEP_PIM_* / DEEP_LOCAL_EXPLANATION_* / DEEP_CANDIDATE_DECISION_* / PROMPT_TAIL_RULES / INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT | deep 专属（B0） | 保留 §14.196 baseline 原文，不采用 §14.197 B1 改写 | B0 system prompt 44,569 chars/`8270f418371e3fea`、synthesis 1,865 chars/`aad42ae1eeb5f3dd` 与 B0 历史一致 |
| `mllm/initial_context.py` | 共享 | 不改；fast/deep 初始任务保持历史原样 | 560/560 initial user request 匹配 |
| `state_machine/evidence_tokenizer.py::model_visible`（新增 `trufor_score_band_meaning`、fast reading/PIM reading/band_note/phenomenon） | fast 专属 | `request_mode=="fast"` 使用 §14.197 新语义；deep 保留 §14.196 旧 reading/文本 | A1 241/241、B0 282/282 证据 token 字段与键顺序完全一致 |
| `state_machine/evidence_tokenizer.py`：candidate_regions_note / artifact_meaning / 最终键顺序 | fast 专属 | fast 使用 §14.197 新说明与显式顺序；deep 保留 B0 旧说明/插入顺序 | B0 token 与历史 140/140 完全一致 |
| `state_machine/evidence_tokenizer.py::tokenize` 计算、候选与空间渲染 | 共享 | 不改计算逻辑；只在模型可见文案/顺序按模式选择 | 保留共享专家证据计算、候选生成、空间关系 |
| `state_machine/candidate_policy.py` | fast 新常量 / deep 旧常量 | 新增 `CANDIDATE_EVIDENCE_POLICY_{EN,CN}_FAST`；旧 EN/CN 原样留给 deep；fast 复核提示用 CN_FAST | A1 复核提示与 §14.197 一致；B0 deep prompt/LAST CHECK 不变 |
| `state_machine/controller.py`：`_state_line` / `_fast_local_evidence_note` / fast candidate hint CN / 导入 band 与 `CONDITIONAL_ACTION_CN` | fast 专属 | 迁移 A1 行为；deep 保留 B0 旧 `_state_line` 与旧注记 | A1 状态提示 241/241、局部提示 101/101；B0 282/282、146/146 精确匹配 |
| `state_machine/controller.py`：`_deep_local_evidence_note` / `_local_closing_retest_note` / deep LAST CHECK strong 反馈 / deep state note / synthesis 调用 | deep 专属（B0） | 保持 §14.196 baseline 原逻辑，拒绝 §14.197 B1 简化改写 | B0 历史状态/局部提示/综合输入 140/140 精确匹配；B1 差异列为预期对照 |
| `state_machine/controller.py` / `validation_pipeline.py`：§14.199.2a 公共修复 + 本轮语言补修 | 共享 | 全部保留，不因模式集成回退 | 560 回放仍为 521/11/6/22，一致性检查全 true；语言 allow/deny 全过 |
| `state_machine/candidate_regions.py` / `spatial_relations.py` / `investigation_state.py` / `tokenize` / `experts` / `synthesis_report.prepare` | 共享 | 保持 baseline+§14.199.2a | 共享专家池、实际证据计算、候选生成、Tracker、客观校验、失败状态记录 |
| §14.197 B1 deep prompt / deep local hint / deep LAST CHECK / 新 synthesis system prompt / candidate_policy 原常量替换 | **不迁入** | 明确不移植 | 属于 B1 深判实验策略，会污染 B0 深判 |

## 集中式模式选择

- 模式差异集中在：`mllm/message_builder.py::build_forensic_prompt`（fast/deep 提示常量与 fast shared semantics）、`state_machine/evidence_tokenizer.py::model_visible`（fast/deep 文案与键顺序）、`state_machine/controller.py` 的 `_state_line` 与 `_fast_local_evidence_note`（fast 专属）以及 candidate hint 文案选择；deep 路径全部保留原实现。
- 未复制整套控制器，未在控制器各处散落大量 `if request_mode`；没有改变专家池、阈值、模型权重、生成预算、FIRST LOOK/LAST CHECK 默认配置。
