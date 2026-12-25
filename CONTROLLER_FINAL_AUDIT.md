# 图像取证 Agent 控制器冻结前最终审计（§14.199.1）

- 审计日期：2026-12-25（Asia/Shanghai）
- 审计分支：`codex/trufor-evidence-adoption`，审计起点 HEAD `d38112f3`
- 正式基线：tag `baseline-14.196` → `e2ee3d4f8107c8e69ef24d762b543c0e2eb428bd`（运行时等价 `7fc5e05b`；baseline worktree `/root/autodl-tmp/innovation_project_baseline_14196`）
- §14.197 运行时：`d8599964`（fast）/ `fca1e19e`（deep final）；`fca1e19e..d38112f3` 无运行时代码变化
- 审计范围：只读代码、历史轨迹、§14.198 全量产物、离线 CPU 统计；**未修改任何运行时/提示词/专家/评测/测试断言，未启动 MLLM/专家/GPU。**
- 审计产物：`sft_data/controller_final_audit_14199_1_20261225/`；工作台 `review/index.html` + 独立 ZIP `review_14199_1.zip` + SHA-256；设计文档 `CONTROLLER_FINAL_DESIGN.md`。

## 0. 结论摘要

1. **版本边界清楚**：V0（§14.196 main）与 V1（§14.197）运行时差异仅 6 个文件（`mllm/evidence_semantics.py` 新增、`mllm/legacy_fast_policy.py`、`mllm/message_builder.py`、`state_machine/candidate_policy.py`、`state_machine/controller.py`、`state_machine/evidence_tokenizer.py`，695+/871-）；**验证/账本/解析/状态/覆盖/确定性/halting 代码 V0↔V1 逐字一致**。V1 改动集中在模型可见提示/证据注记/候选策略文字，未改阈值/校验条件/采纳门/预算/评测。
2. **17 次正式系统失败全部逐条复核**（A0 3 / A1 6 / B0 0 / B1 8；按 arm-sample，不去重同一图片）：主因 F2 控制器错误拒绝 9、F3 协议/字段/表达歧义 5、F5 1、F6 1、F1 1；确定误拒 9、被拒输出含真实模型错误 7、协议/预算相关 7、需人工复核 4；原始总体判对 8/17（A1 4、B1 4），原始局部判对 3（B1：0879、columbia13、dafe），原始总体+局部同时对 3（均B1）。
3. **可工程恢复的上限必须分层**：严格确定工程误拒且 raw 总体正确：A1 F17-05/06/08 3例 + B1 F17-12（0879）1例（raw 双正确）；A1 F17-04（3ec3）条件性（近似界值+阈值作用域，raw 总体正确，人工复核）；B1 F17-11（Imagen4）只可能恢复 raw 总体（raw 局部本身错）、F17-13（columbia13）与 F17-17（d63c）含未调用PIM负向声明（新校验下 contested，人工）；F17-10/01/02/03/07/09/14/15/16 等 raw 错或模型真实矛盾，工程修复不能直接变成正确。反事实不是正式成绩，正式恢复需新版本回归。
4. **发现两项未在17失败表内的新工程问题（共享 V0/V1）**：
   - **fast 失败审计口径漏洞**：9 个 fast validation_failed 会话的 `final_verdict` 缺 `verdict_validation_failed` 字段，导致 `abstention_reasons` 将 3 个 raw Uncertain 失败记为 `model_active_abstention`、其余记为 `none`，而非 `system_execution_failure`（B1 8/8正确）。
   - **certainty_check 非阻塞 + 字段静默归一化**：6 个 accepted 会话（B0 3/B1 3）`certainty_check.status=failed` 且 `remaining_issues` 非空，仍 `verdict_accepted=True`；`certainty_issues()` 对非法值返回 None，controller 把最终 `certainty` 写成 None（模型原输出 Medium/Low），与“never silently repaired”注释不一致。
5. **LAST CHECK 关闭时仍保留必要客观验证**（`evaluate_objective_facts` always-on），但 deep LAST CHECK 内部 checks 与 objective/label gate 仍有职责重叠/重复反馈（P-17/BA-5），且 `coverage_issues` 仍兼具客观与主观（P-03/BA-5）。
6. **快判格式重试主因是提示/解析契约不一致，不是模型随机退化**：A0 278/A1 195 次失败 attempt 中 A0 261/A1 193 为完整裸 `<verdict>`（A0 15/A1 2 为裸 `<call_>`），被 normal-mode `Parser.diagnose_format` 以缺 planning/reasoning 拒绝；`FAST_INITIAL_TASK`（只回答总体结论和一句依据）、FAST MODE（output ONLY verdict）与 Structure B（要求 reasoning）矛盾；final-mode 却接受裸 verdict。失败 attempts 占输入 token A0 29.51%/A1 23.81%、生成 13.45%/9.59%。
7. **迁移建议明确**：推荐采用 **A1 fast + B0 deep** 的 profile 隔离组合；从 `baseline-14.196`/main 建集成分支，以不可变 profile manifest 只给 fast 注入 V1 prompt/shared semantics/tokenizer/PIM-notes，deep 精确保持 V0 deep prompt `8270f418371e3fea`、synthesis `aad42ae1eeb5f3dd`、V0 token/notes/candidate_policy；共享校验修复同时作用于两模式。**不建议**全局切 V1 deep（§14.198 B1 formal 94→85、系统失败 0→8、Real FP 3→5 明确退化）或全局留 V0 fast（丢失 A1 fast 有效 136 raw 98→102、Real FP4→3、calls 262→233、PIM33→1）。
8. **§14.198 统计复核 0 标签/正确性 mismatch、0 summary mismatch**；快判 11+36=47 与 76=46 的差异是**口径混用**：11 是 A1 cross12 raw 正确，36 是 A1 cross_remaining64 formal 正确；同源 §14.198 完整 cross76 A1 formal=46（10+36）、raw=48（11+37）；差样本为 `3ec3...`（raw Fake 正确→formal SF）与 `a913...`（raw Real 正确→formal SF）。无统计代码错误；fast per_image local 列 `SYSTEM_FAILURE` 是 N/A 占位元数据问题（局部汇总未使用）。

## 1. 实际运行流程（V0/V1 fast/deep）

> 行号以当前 V1（`fca1e19e`，与 HEAD 运行时等价）为准；V0 行号略有偏移但同一控制流（验证/账本/解析/状态/halting 代码逐字一致）。配置入口 `main.py`/`config.py`；核心 `ForensicStateMachine.run`（`state_machine/controller.py:3830-9075`）。

### 1.1 29 环节追踪表（压缩）

| # | 环节 | 实际文件/函数（V1行号） | 输入→输出 / 调用者→被调用者 | 状态来源/模式差异/开关 | 模型可见？阻止工具？额外调用？标签影响？历史路径 |
|---|---|---|---|---|---|
|1|用户请求进入|`main.py:build_*`/runner → `controller.run(image_path,...)`|图像路径/请求参数→会话启动|无状态；fast/deep由`--request-mode`/runner config选；无开关|—|
|2|模式/配置加载|`main.py:210-249`; `mllm/runtime_profiles.py`; `config.py:35-39`|request_mode/fast|`MAX_MODEL_TURNS=6`,`MAX_EXPERT_CALLS=5`,`TURN_COST_WEIGHT=.5`;vLLM deep profile C/D；fast Transformers batch|—|
|3|图像加载/匿名化/附件|`controller._generate_model`/logger；artifact path匿名；`initial_context.py`|原图路径→首轮图附件+匿名artifact相对名|真实路径不入模型文本；上下文审计记录|原图首轮可见；无标签|
|4|system prompt|`message_builder.build_forensic_prompt`(`754-897`V1)/V1 shared semantics|request_mode+tools→system|V0 fast 27,754 `7d4bfa117fab7a84`;deep44,569 `8270f418371e3fea`;V1 fast33,167 `bbe0e3e86fce3431`;deep45,833 `9f36f652cdb7e524`;synthesis V0 1,865 `aad42ae1...`/V1 1,992 `476b1bfb...`|可见；含工具/规则；无直接标签|
|5|初始user request|`mllm/initial_context.py:20-28,60-70`|mode→`<image>\nFAST_INITIAL_TASK`/`DEEP_INITIAL_TASK`|V0=V1文本；FAST说“只回答总体结论和一句依据”与normal parser冲突|可见；fast格式重试诱因|
|6|首次视觉观察|模型自身在首轮输出（或`FIRST_LOOK`块）|无程序强制|14.198 configs `first_look=false`,`fast_first_look=false`；历史开关仍在但未启用|可见仅若开启；当前无|
|7|FIRST LOOK|`message_builder.FIRST_LOOK`；`build_forensic_prompt(first_look/fast_first_look)`|—|当前两版四臂关闭；legacy可用|不生效|
|8|工具池注册/描述|`experts/capabilities.py`/`main.py`；`message_builder._tool_text`|served tools probe/trufor/pim|工具池相同V0/V1；PIM描述自相矛盾（PCF-04）|可见；无标签|
|9|MLLM首轮调用|`controller.run` loop`4025`→`_generate_model`(`10311`)|messages+image→raw|fast max_new_tokens1024;deep2048|client retry不占turn；无标签|
|10|客户端生成/格式解析|`mllm/qwen_client.py:225-306`; `utils/parser.py:diagnose_format 685-801`,`repair 519`|raw→effective/format_diag|client `_max_retries=2`（3 attempts）；normal需planning/reasoning；final接受裸verdict|client内部临时反馈可见；不阻止工具；可多生成；不直接改标签|
|11|工具调用检查|`Parser.protocol_action 395`; controller`4182`+|raw→action/calls|单动作；final拒绝call；多动作协议反馈|反馈可见；阻止执行非法动作；可消耗turn；不直接改标签|
|12|重复/不可用/失败请求|controller`~4517`,`~4555`; tracker|call+measured/registry→skip/notice|重复不执行不扣expert预算；unavailable/failed记通知/失败token；560会话0次|反馈可见；阻止执行；耗turn；无有效证据|
|13|专家真实执行/缓存|`experts/*`（离线缓存只读；真实定义`expert_source`）|tool+bbox→raw measurement|14.198 `real_experts=false`，`expert_source=read_only_caches_on_tool_call_only`；只有实际调用才返回token/cache；成功`expert_call_count++`(`4614`)|结果可见；预算专家5；不自动触发新实验；无标签|
|14|EvidenceTokenizer/证据包|`EvidenceTokenizer`; `evidence_tokenizer.py`; `evidence_rectifier`/`consistency`|专家raw→token+candidates+spatial+reading|V1改reading/候选字段顺序/新增band_meaning（fast+deep）；V0旧文本；`text+image`默认|可见文本+图（每轮附件≤4）；rectifier可改token文案/支持；不改标签|
|15|EvidenceLedger登记|`utils/evidence_ledger.py` (findings`1629+`)|token+raw verdict→facts/findings|共享V0/V1；只在verdict后评估；不写token|不直接可见；用于客观判定/反馈；可触发纠正；不改标签|
|16|候选区域/稳定ID|`candidate_regions.build_candidates_with_spatial`; `evidence_tokenizer.py:900-980`|maps/candidates→stable c1/c2+per_source/spatial|V0/V1合并规则相同；V1 token增加candidate_status/notes；12/55 PIM calls含pim+trufor merged|可见；影响模型引用；不直接标签|
|17|InvestigationTracker|`investigation_state.py:snapshot`; controller`3681-3708`; tracker sync|events→runtime snapshot|主状态源；legacy measured/failed variables同步；560/560一致；fast/deep同|间接经state_note/tool_status可见；无直接标签|
|18|模型可见消息/附件|`controller._state_note 9879`,`_conclusion_note 10267`,`_tool_status 9785`; `message_builder.build_messages_with_audit 1075-1304`|state+证据→user/system消息|V1去重/条件化动作；V0旧密集提示；`_state_note` fast/deep共享代码；附件按顺序≤4；首轮原图|可见；不改标签|
|19|后续调查/自主补测|controller loop`4025+`; `_allow_exploration`; expert dispatch|模型call→继续|只有model call触发专家；无controller强制/自动调用；expert budget/callable检查；fast固定Real review可退回一次|取决于模型；无强制；可额外tool generation；无直接标签|
|20|模型首次提交verdict|`Parser.parse_verdict 136`+`protocol_action`|raw→candidate_verdict/labels/report|JSON/枚举校验；label conflict gate优先；fast/report仅overall+report|模型输出；可触发纠正；标签来自模型|
|21|客观事实校验|`validation_pipeline.evaluate_objective_facts 902-1007`（controller`5617`等）|verdict+snapshot+chain→objective_result|**v3 always-on fast+deep，独立于LAST CHECK**；measurement/primary/ledger/region/label/report；R-MEAS/B/CITE/REG/LAB/REP|不直接可见（反馈经系统消息）；defect可阻止采纳；消耗turn（inline/extra）；不改标签，拒绝/失败|
|22|LAST CHECK及其他结案前|`controller` `5669 closing_consistency`,`5744 local_closing`,`5847 fast_real_review`,`5906 closing_gap`,`5985 coverage`,`6059 candidate_exclusion`,`6146 label conflict`,`6278 review permission`|verdict+state+budget→review entries/permission|fast固定preclose+fixed Real review（无deep LAST CHECK）；deep `last_check`+candidate_exclusion/coverage等；可关闭的仅语义复核；label conflict独立|反馈可见；阻止/退回；消耗turn/可补测；不改标签（要求模型重写）|
|23|反馈合并/重写/返回调查|`_review_permission_decision 2821`, `_final_validation_feedback`; loop`continue`|entries→merged feedback+permission|合并LAST CHECK/objective/certainty；normal可补测/重写，final仅重写；去重key证据/工具；同证据可重复issue受seen控制|反馈可见；可阻止工具/要求重写；可额外turn；可改变纠错方向|
|24|证据纠正/标签纠正/候选采纳|controller`6820-7050` inline correction；`ValidationCandidateManager 1082`; `label conflict gate 7130-7330`|defect→correction→revalidate→adopt|仅一次inline（<6 tur）或deep边界extra；纠正输出必须通过协议+合法标签+report+objective才覆盖；失败保留原候选状态并标失败|纠正提示可见；calls不执行；可额外生成；通过后才影响标签；无静默改标签|
|25|预算耗尽/forced/extra/emergency|loop`4025`; forced`6535`; budget/conflict`7578/7631`; emergency`7675`; extra`7981-8450`|budget/model turns/无合法候选→强制结案|MAX_MODEL_TURNS=6, MAX_EXPERT_CALLS=5；forced/extra increment；extra仅deep local预算边界一次；fast无extra；P0-6 fast失败字段缺口；fallback Uncertain/no_parseable|forced/extra提示可见；不执行call；额外生成；fallback标签仅无合法verdict时，合法标签不静默改|
|26|最终接受/失败|`controller` final_verdict/adoption`7470-7550`; `final_status.derive_final_status 23-179`|candidate/adopted→final_status|validation_failed/ accepted/ correction_attempted/adopted/budget_exhausted/synthesis_status；17 failures为SYSTEM_FAILURE|记录；无标签改动（合法标签）|
|27|最终状态冻结|`investigation_tracker.snapshot`; `_sync_tracker_views`; final_verdict; conversation|state→frozen snapshot/audit|560/560 runtime consistency；fast verdict_validation_failed缺失（P0-6）；无last_check_unresolved accepted（审计检查）|可见/审计；不改标签|
|28|独立synthesis|`_run_independent_synthesis 9552`及其 helper；synthesis prompt|B0/B1 deep accepted合法verdict+原图/证据/report→synthesis|仅deep；不会改变final标签/report；B0 140 completed；B1 132完成/8 skipped（全系统失败）；单次generate无格式重试；max_new_tokens1024；V1 prompt 1992 vs V0 1865|synthesis文本仅报告层；不影响标签；不改final字段|
|29|records/trace/审计/评测|`utils/logger`; `final_status`; `investigation_audit`; `abstention_reasons`; `scripts/analyze_full_regression_14198.py`|session→records/trace/per_image/metrics|raw/formal dual；posthoc audit只读；P0-6 fast abstention错分；certainty 6 accepted failed；fast local placeholder；历史旧前缀只读|审计用；不回流决策；不改历史|

### 1.2 V0/V1 关键差异（迁移相关）

- 仅 6 文件：`mllm/evidence_semantics.py`（V1新增共享语义 7,943 chars）、`legacy_fast_policy.py`（V1停止旧FAST_REAL/RULE10_11 restore）、`message_builder.py`（V1 fast/deep/synthesis prompt重写）、`candidate_policy.py`（V1压缩改写，阈值函数未改）、`controller.py`（V1 PIM/local notes文字与少量候选注记；控制流/validation未改）、`evidence_tokenizer.py`（V1 `trufor_score_band_meaning`、reading/字段顺序/candidate_status；结构字段值未改）。
- **V0/V1 验证核心完全一致**：`validation_pipeline.py`、`utils/evidence_ledger.py`、`utils/parser.py`、`final_status.py`、`halting_v3.py`、`investigation_state.py`、`abstention_reasons.py`、`coverage.py`、`certainty.py`、`candidate_regions.py`、`evidence_rectifier.py`、`synthesis_report.py`。因此 P0 多数是共用逻辑，不是 V1 新引入。
- V1 fast 新增的共享语义/候选注记在 A1 生效；V1 deep B1 prompt 45,833/系统失败8较B0明显退化，**冻结组合不建议使用 V1 deep**。

### 1.3 四张 Mermaid 图（当前实际实现，非理想设计）

```mermaid
flowchart LR
  U[用户/评测请求<br/>main.py/runner] --> C[ForensicStateMachine.run<br/>controller.py:3830]
  C --> CFG[Request/Mode配置<br/>fast/deep; MAX_TURNS=6; MAX_EXPERTS=5]
  CFG --> P[PromptBuilder<br/>V0 27754/44569; V1 33167/45833]
  P --> M[MLLM Qwen3-VL<br/>client generate max_retries=2]
  M -->|format valid| PA[Parser verdict/action]
  M -->|invalid format| CR[client内部重试<br/>不占controller turn]
  CR --> M
  M -->|tool call| TR[工具检查<br/>protocol/duplicate/unavailable]
  TR -->|actual call| EX[专家池 probe/trufor/pim<br/>14.198 read_only_caches_on_tool_call_only]
  EX --> TOK[EvidenceTokenizer + rectifier<br/>token/candidates/spatial]
  TOK --> TRK[InvestigationTracker runtime snapshot]
  TOK --> MSG[模型可见消息/图片≤4]
  MSG --> M
  PA --> OBJ[Objective Validation<br/>always-on V0/V1 shared]
  OBJ --> LC[LAST CHECK语义复核<br/>deep可开关; fast固定preclose+Real review]
  OBJ --> LB[标签冲突gate<br/>local Tampered=>overall Fake]
  LC --> FB[反馈合并/重写/补测]
  LB --> FB
  FB --> M
  OBJ -->|pass| ADOPT[ValidationCandidateManager/最终接受]
  ADOPT --> FIN[final_verdict/final_status/snapshot]
  FIN --> SYN[独立synthesis deep only<br/>不改标签/report]
  FIN --> AUD[records/trace/audit/eval]
  OBJ -->|失败且无可用纠正| SF[SYSTEM_FAILURE 正式系统失败]
  LC -->|重试/失败| SF
  style M fill:#e8f1ff
  style EX fill:#e8f1ff
  style OBJ fill:#fff3cd
  style LC fill:#e2f0d9
  style AUD fill:#eeeeee
  style SF fill:#f8d7da
```

```mermaid
flowchart TD
  A0[fast初始化<br/>initial_context FAST_INITIAL_TASK<br/>“只回答总体结论和一句依据”] --> A1[system prompt: V0 27754 / V1 33167<br/>shared semantics仅V1]
  A1 --> A2[Model turn: max 6 normal<br/>每turn最多1个动作]
  A2 -->|normal输出缺planning/reasoning| AR[client diagnose_format失败<br/>裸verdict/裸call -> 重试至多2次]
  AR --> A2
  A2 -->|call| AT[执行probe/trufor/pim<br/>仅模型请求时执行]
  AT --> A3[EvidenceTokenizer V0/V1<br/>V1 token reading/notes]
  A3 --> A2
  A2 -->|verdict| AV[Parser/协议检查]
  AV --> AO[Objective validation always-on<br/>measurement/ledger/region/label/report]
  AO -->?|通过| ARC[fast固定Real review<br/>仅首次低PROBE+无local时退回一次]
  ARC -->|reaffirm Real/合法| ACC[接受verdict]
  ARC -->|补充local call/重写| A2
  AO -->|defect且turn<6| AEV[inline证据纠正 final-only<br/>不执行call; +1 turn]
  AEV --> AO
  AO -->|defect且边界turn>=6| AF[fast无extra final-only<br/>直接失败]
  AEV -->|纠正失败| AF
  AF --> ASF[SYSTEM_FAILURE<br/>raw标签保留]
  ACC --> AOUT[raw/formal/accepted<br/>synthesis不运行; 无deep LAST CHECK]
  AO -->|无合法候选/forced| AFORCE[forced closing turn +1<br/>不执行call]
  AFORCE --> AO
  style A2 fill:#e8f1ff
  style AT fill:#e8f1ff
  style AO fill:#fff3cd
  style ARC fill:#e2f0d9
  style ASF fill:#f8d7da
```

```mermaid
flowchart TD
  B0[deep初始化 DEEP_INITIAL_TASK/首轮原图<br/>V0 prompt44569 / V1 prompt45833<br/>synthesis V0 1865/V1 1992] --> B1[system + 初始user]
  B1 --> B2[MLLM turn normal<br/>max 6 normal; tools probe/trufor/pim]
  B2 -->|call| BT[工具协议/重复/不可用检查<br/>执行专家/缓存→token+候选+spatial]
  BT --> B3[EvidenceTokenizer+候选+tracker<br/>V0/ V1 reading差异]
  B3 --> B2
  B2 -->|verdict| BV[Parser normal: 需reasoning+verdict]
  BV --> BO[Objective validation always-on<br/>V0/V1共享]
  BO --> BLC[LAST CHECK + candidate_exclusion/coverage<br/>deep last_check可配置; label conflict gate优先]
  BLC -->|需补测或重写| BFB[合并反馈→模型下一turn<br/>review permission normal/final]
  BFB --> B2
  BO -->|defect且turn<6| BEC[inline correction +1 turn final-only]
  BEC --> BO
  BLC -->|通过| BACC[accept]
  BEC -->|通过| BACC
  BEC -->|失败且预算边界| BEX[extra final-only +1 turn<br/>仅deep local一次]
  BEX --> BO
  BEX -->|失败| BSF[SYSTEM_FAILURE/raw保留]
  BO -->|失败无机会| BSF
  BACC --> BSYN[独立synthesis单次调用<br/>冻结字段/evidence digest; 不改标签]
  BSYN --> BOUT[final_verdict/final_status/snapshot/audit]
  BSF --> BOUT
  BO -->|forced/budget| BF[forced closing turn +1<br/>不执行call]
  BF --> BO
  style B2 fill:#e8f1ff
  style BT fill:#e8f1ff
  style BO fill:#fff3cd
  style BLC fill:#e2f0d9
  style BSF fill:#f8d7da
  style BOUT fill:#eeeeee
```

```mermaid
flowchart TD
  V[模型提交verdict<br/>Parser.parse_verdict] --> S[单动作协议/标签枚举/report缺失检查]
  S --> LC[标签一致性 gate<br/>local Tampered=>overall Fake; 优先合并反馈]
  S --> OBJ[Objective facts always-on<br/>validate_measurement_state, primary_evidence,<br/>EvidenceLedger, same_region, structured_region,<br/>report_missing, certainty(deep)]
  OBJ -->|pass且无label conflict| PL[LAST CHECK语义复核<br/>deep: closing_consistency/local_closing/<br/>closing_gap/coverage_review/candidate_exclusion;<br/>fast: fixed preclose+Real review]
  PL -->|pass| ADOPT[ValidationCandidateManager.adopt<br/>final_status accepted=true]
  OBJ -->|defect| CORR{accepted? budget<6?}
  PL -->|退回| CORR
  CORR -->|inline: turn<6| INL[证据/客观纠正 final-only<br/>model_turn_count+1; 不执行call]
  INL --> RE[重新协议/标签/objective校验]
  RE -->|pass| ADOPT
  RE -->|fail且边界/forced| EX{deep local且error?}
  CORR -->|边界/forced且 deep| EX
  EX -->|yes且未用extra| EXT[extra final-only +1<br/>只重写verdict/report]
  EXT --> RE
  EX -->|no或extra失败| FAIL[SYSTEM_FAILURE<br/>validation_failed=true; raw保留; synthesis skipped]
  CORR -->|forced/无合法verdict| FORCE[forced conclusion +1<br/>final contract; fallback Uncertain/no_parseable]
  FORCE --> OBJ
  ADOPT --> RPT[report verbatim/report_check<br/>final_verdict/status/snapshot]
  FAIL --> RPT
  RPT --> AUD[audit/records/eval dual口径]
  style OBJ fill:#fff3cd
  style PL fill:#e2f0d9
  style INL fill:#fdebd0
  style EXT fill:#fdebd0
  style FAIL fill:#f8d7da
  style AUD fill:#eeeeee
```

## 2. 控制器规则清单与权限矩阵

- 规则清单 `controller_rule_inventory.csv`：**66 行**，其中有效 62 条、历史遗留/不可达 4 条（G）。按类型：A 结构与协议 6、B 客观事实 17、C 标签逻辑一致性 4、D 调查充分性/语义复核 12、E 执行权限/预算 16、F 仅审计 7、G 历史遗留 4。按运行归属：objective_validation 27（A+B+C）、semantic_review 12（D）、execution_limit 16（E）、audit_only 7（F）、legacy 4（G）。
- 每条规则在 CSV 中给出文件/函数/V0,V1行号/触发/数据源/flag/阶段/反馈文本/允许动作/阻塞/重试/去重/预算/标签影响/实际 §14.198 使用/建议；并附 10 问答案（why/历史问题/当前生效/重复/统一位置/保留强制或转LAST CHECK/转审计/删除兼容/移除损失）在规则推荐说明和 `repair_plan.md` 中统一回答。
- 权限矩阵 `controller_permission_matrix.csv`：20 项。关键结论：
  - V0/V1 权限相同：首调 probe/trufor/pim 任一允许（无强制/禁用）；TruFor 后可调 PIM，PIM 后可调 TruFor；PIM/PROBE/局部工具可首调；可单专家结案；可提交 Uncertain/Not tampered/Tampered（受标签一致性约束）；控制器**不强制调用任何专家**；**不直接修改合法模型标签**；不静默改 report（新轨迹 560/560 verbatim）；可改证据 token/候选展示（rectifier/candidate build）；只允许实际调用返回的证据进入模型。
  - 实际 §14.198：PIM 首调 0；所有 PIM 调用均 probe/trufor 之后；A0 33/A1 1（post_auto）/B0 9/B1 12；fast 33→1 是模型/提示指引结果（共享 PIM 自主复核+FAST CLOSE FIRST），**不是权限被删/控制器限制**。
  - 控制器确实阻止工具：非法动作/多动作、final/仅重写轮 call、未知工具、重复整图 source、失败调用（重试由模型决定）；560 会话 protocol/unavailable/duplicate/failed 均 0。
- 检查矩阵 `validation_pipeline_matrix.csv`：30 项检查，含 fast/deep/LAST CHECK关闭/阻塞/补测/直接解释/重写/去重/轮次/forced-final 适用/推荐归属；清晰列出 LAST CHECK 内外的客观检查与仅审计。

## 3. 历史 issue 复核状态（保留原编号）

- 复核 87 个编号（原 P-01..P-25、PC-01..PC-10、后续 F-1..F-7、BA-1..BA-12、BB-1..BB-11、BD-1..BD-9、ENG-01..ENG-13），详见 `historical_issue_matrix.csv`；不重编号、不删旧记录；原 P/PC 全部保留。
- 总状态分布：**A 4、B 6、C 41、D 12、E 24**（87项；completion: fixed 5、partial 32、open 38、open_architecture 1、not_applicable 11）。
  - 原 P-01..P-25：A 4（P-01/P-04/P-07/P-14，均有真实运行验证）；B 5（P-05/P-16/P-18/P-20/P-21，行为已验证但结构/契约残余）；C 10（P-02/P-03/P-06/P-08/P-09/P-10/P-15/P-17/P-19/P-23，部分修复仍影响正确性/有效性/权限）；D 3（P-11/P-12/P-13 legacy/审计依赖）；E 3（P-22/P-24/P-25 模型/数据/SFT）。
  - 原 PC-01..PC-10：C 9（PC-01..PC-07/PC-09/PC-10）、D 1（PC-08 命名/legacy）。全部仍有活跃问题或部分残余，未标全部解决。
  - 后续 F/BA/BB/BD/ENG：C 若干（F-1/F-2/F-3/F-4/F-5；BA-1..BA-5、BA-11；BB-1/3/5；BD-1/7；ENG-01/05/06/07/11/13 等），D/E 其余；**不准把 partial 当 fixed**，矩阵 completion 列逐项标 partial/open。
- 重点核验结论：P-01/P-14 A；P-02/P-03/P-04/P-05/P-07 分别为 C/C/A/B/A（P-04/P-07已真实验证；P-02/P-03残留uncalled negative/false positive/last-check overlap；P-05行为一致但legacy双写）；P-16..P-21 为 B/C/D 混合（架构残余未完成，不标记全部关闭）。

## 4. LAST CHECK 与游离检查（13问直答）

1. **每次正式 verdict 实际执行**：Parser/协议/标签枚举/report缺失 + 标签一致性 gate + `evaluate_objective_facts`（measurement_state → primary_evidence → EvidenceLedger 数值/阈值/归属/方向 → same_region/structured region → label consistency → report_check）+（deep）+ `certainty_check` + LAST CHECK（deep; `last_check` 可配置）+ review permission/合并反馈；强制/紧急/extra 也重跑 objective。
2. **所有正式路径同一基础客观校验？** 是。`evaluate_objective_facts` 在 normal、evidence correction、forced/emergency、extra final-only 均运行；v3 fast+deep always-on，不依赖 LAST CHECK。B1 8例与 A0/A1 失败均经过它。
3. **游离语义检查？** 有：deep LAST CHECK 的 closing_consistency/local_closing/closing_gap/coverage_review/candidate_exclusion 是语义充分性检查（可配置）；fast 固定 preclose/fast_real_review 不在 deep LAST CHECK 内，但应保留为 fast profile 的固定 semantic review。`local_closing` 与 objective measurement_state 有重叠 regex（P-17/BA-5），应统一到 ReviewPlan/FeedbackPlanner 并拆 coverage 客观/主观。
4. **LAST CHECK 关闭时仍阻塞的检查**：Parser/协议/标签枚举/报告缺失/measurement_state/primary_evidence/EvidenceLedger/same_region/structured region/label consistency/certainty（deep；当前非阻塞 bug 待修）/label conflict gate/objective failure + ValidationCandidateManager；fast fixed preclose/fast_real_review仍运行。
5. **LAST CHECK 开启重复反馈**：deep LAST CHECK checks 与 objective defects 可同轮并存（runtime B0 coverage 97/B1 96、candidate_exclusion 82/75、local_closing 14/16 等），经 `_final_validation_feedback`/`_objective_issues_for_review` 部分合并，但同证据仍可能多类反馈（P-17/BA-5）；未发现同一 issue 相同证据无限重复（seen key 生效）。
6. **同证据多退回？** `last_check_seen_issues` 以 (kind/code, evidence_key, tools) 去重；新证据返回 evidence_key 改变后可重查；coverage_check_sent 等一次性注意；审计未发现同 key 重复多轮（但 17失败纠正/extra 会重复同一新输出缺陷）。
7. **新证据后旧去重阻止？** 设计上 evidence_key 含 evidence_ids sorted tuple，新 token 改变 key 允许重查；本轮未发现旧去重错误阻止新证据的实例；需在 §14.199.3 加证据更新回归。
8. **快/深无依据差异？** 有：fast 无 deep LAST CHECK/candidate_exclusion/coverage/synthesis；fast 无 extra final-only；fast固定 preclose/fast_real_review；`evaluate_objective_facts` 共用；`certainty` 仅deep；budget/shared state_note 共用但分支差异（P-06）。这些是模式设计差异，需文档/测试固定；P0-6 fast失败字段缺口属无依据工程差异。
9. **提醒 vs 强制**：反馈/注意多数“退回模型重写”，最终强制由 Parser/objective/label gate/候选采纳/预算/forced 产生；LAST CHECK 自身不静默改写标签；提示中的“必须补测”字句已V1弱化为条件化，但 controller review permission 可限制 normal/final 工具权限（真正强制）。
10. **模型解释未调用仍反复要求补测？** LAST CHECK `closing_consistency`/`closing_gap` 对非Uncertain/Uncertain 未试工具可检验解释词；模型解释若不满足关键词/justified 仍可能被要求；V1删除绝对强制句但语义反馈仍存在；需模型校准/ReviewPlan 改进，未见同一证据无限循环（去重）。
11. **先允许结案再撤销？** `closing_gap`/`fast_real_review`/review permission 可在模型已给合法verdict后发反馈要求重写/补测；这是设计上的结案前复核而非静默撤销；最终只有通过客观/重验的候选被采纳；fast 边界失败属流程不对称（P-06）。
12. **通过改局部/降 certainty/改 Uncertain 绕过？** 不能绕过客观校验：任何新 verdict 都重新走 label/measurement/objective；label conflict gate 阻止 local Tampered+overall非Fake；但 certainty 失败当前非阻塞（P0-5），且局部降级/改 Uncertain 可能被模型用来规避争议（记录审计；不硬编码标签）。
13. **隐性“高分必须采纳/强候选才Tampered”？** 无硬编码控制器规则（不把分数直接变标签）；V1 shared semantics 明确 strong 非必要、高响应中低可靠可用；但模型实践中仍可能阈值依赖（BB-10/BD-2/3），属模型校准（P3），不是控制器强制；`_candidate_policy_gap`/`local_closing` 是解释要求，不直接改标签。
- **设计原则检查**：结构/协议/客观事实/标签关系为必要验证（代码满足，除 P0-5 certainty 漏洞、P0-6 记录字段）；模型判断/充分性/视觉解释在语义复核/模型自主（基本满足但提示/P-17重叠）；控制器不替代标签（满足）；LAST CHECK 关闭不关闭客观验证（满足）。

## 5. 17 次正式系统失败逐条表

> 每案完整时间线（初始请求、工具顺序、每轮 model call/client attempt、原始输出、证据ID/数值、首次失败函数/条件、反馈原文、纠正动作/新错误、预算/permission、forced/extra、raw/formal、synthesis、统计）见 `failure17_cases/F17-xx_*.md|json`；工作台 `review/index.html` 可展开查看原文。下表为逐案结论（F17-01..17）。

| ID | arm/version | sample_id | truth (O/L) | raw (O/L) | formal | failure_codes → reason | 主类/次类 | 误拒 | 真实模型错误（被拒输出） | 协议/预算 | 人工复核 | raw O正确 / L正确 | 关键原因/归因与修复 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
|F17-01|A0/V0|autosplice__44747__authentic|Real/Not tampered|Uncertain/—|SF|unsupported_rule_threshold→fabricated×5; correction_evidence_reference_failed|F5/F1|否|是|是|否|否/—|模型先写0.7非法阈值；反馈列阈值清单后纠正复述被当fabricated；真实模型错误+反馈陷阱；不可恢复正确|
|F17-02|A0/V0|eb_gen_016_letter_style_real__original|Fake/Not tampered|Real/—|SF|local_measured_claimed_unmeasured; correction_objective_validation_failed|F2/F1,F5|是|是|否|否|否/—|反馈误把PIM `.766` 归TruFor(defect)；纠正仍称local未测（真实）；raw错；校验误报不改变raw错|
|F17-03|A0/V0|1dcc59f630a123e8cc3a|Fake/Not tampered|Uncertain/—|SF|misattributed_value; evidence_check failed|F1/F7|否|是|是|否|否/—|真实错归属 TruFor .702(实际TruFor .596/PIM .702)；turn6边界fast无extra/纠正机会；正确拒绝但预算边界|
|F17-04|A1/V1|3ec3e624d6466fdbb052|Fake/Tampered|Fake/—|SF|unsupported_rule_threshold(0.9/>0.7); correction_evidence_reference_failed|F2/F3,F5|是|否|否|是|是/—|0.7近似匹配c3 reliability .6756，忽略c1/c2；纠正仍>0.9/>0.7；条件性可恢复，人工|
|F17-05|A1/V1|columbia__canong3_kodakdcs330_sub_13__authentic|Real/Not tampered|Real/—|SF|misattributed_field(0.4→c2.area_percent); correction_evidence_reference_failed|F2/—|是|否|否|否|是/—|合法TruFor 0.4分档阈值被错归候选area_percent；确定性误拒，P0-1|
|F17-06|A1/V1|columbia__canong3_kodakdcs330_sub_04__edited|Fake/Tampered|Fake/—|SF|available_tools_claimed_exhausted; correction_objective_validation_failed|F2/F3|是|否|否|否|是/—|`无可用工具可改变此结论`充分性句被误当工具耗尽；确定性误拒，P0-1|
|F17-07|A1/V1|18fcfac2160b17ed493b|Fake/Tampered|Real/—|SF|unsupported_rule_threshold(×3); correction_evidence_reference_failed|F2/F1,F3|是|否|否|是|否/—|描述性不等式(>0.77/<0.2/<0.002)+PIM .9作用域误判；raw Real错；校验误报但不能恢复正确|
|F17-08|A1/V1|a91357475026afe0e455|Real/Not tampered|Real/—|SF|unsupported_rule_threshold(>0.77/<0.2); correction_evidence_reference_failed|F2/—|是|否|否|否|是/—|真描述性不等式被当规则阈值；确定性误拒，P0-1|
|F17-09|A1/V1|d63c8cc7cb09a772fc2c|Fake/Tampered|Uncertain/—|SF|misattributed_value(PIM .587误归TruFor); correction_evidence_reference_failed|F2/F1|是|是|否|否|否/—|“其”回指PIM .587误归TruFor+stale需调pim；raw Uncertain错；校验误报不改变raw错|
|F17-10|B1/V1|autosplice__51724__authentic|Real/Not tampered|Fake/Tampered|SF|region_citation/same_region_citation; correction_evidence_reference_failed|F2/F1|是|否|否|否|否/否|同区可靠性字段+否定PIM句误判共同支持；B0同句pass不对称；raw错；P0-2|
|F17-11|B1/V1|mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95|Fake/Not tampered|Fake/Uncertain|SF|local_measured_claimed_unmeasured; correction_objective_validation_failed|F3/F2|否|否|是|是|是/否|“局部编辑未检测”被读未测量；raw overall对/local Uncertain错；表达歧义人工，P1-2|
|F17-12|B1/V1|mnw__Real__DIV2K_valid_HR__0879__q95|Real/Not tampered|Real/Not tampered|SF|primary_evidence_unknown(×3); extra_final_correction_objective_validation_failed|F3/F6|否|否|是|否|是/是|probe(E-id)组合写法被拒，3次含extra同一形式；schema/validator契约歧义；raw双正确，P0-3可恢复|
|F17-13|B1/V1|columbia__canong3_kodakdcs330_sub_13__authentic|Real/Not tampered|Real/Not tampered|SF|primary_evidence_unknown(×2); correction_objective_validation_failed|F3/F1,F6|否|是|是|是|是/是|primary_evidence组合+未测PIM负向句(PIM未复现异常)漏检；raw双正确但新负向校验下contested，人工|
|F17-14|B1/V1|f05f4e014cc050aaaee8|Fake/Tampered|Uncertain/Uncertain|SF|fabricated_value(0.60); correction_evidence_reference_failed|F2/—|是|否|否|否|否/否|合法TruFor可靠性阈值0.60未识别；raw Uncertain错；确定性校验误拒，P0-1|
|F17-15|B1/V1|dafe4755258675806829|Real/Not tampered|Real/Not tampered|SF|local_measured_claimed_unmeasured; extra_final_correction_objective_validation_failed|F6/F1|否|是|否|否|是/是|报告写“局部编辑尚未测量”但TruFor已测；反馈后3次输出完全相同；真实模型指令跟随失败，保留拒绝|
|F17-16|B1/V1|c5f20f1171d3afa380fa|Fake/Tampered|Real/Not tampered|SF|primary_evidence_unknown(×2); extra_final_correction_objective_validation_failed|F3/F6|否|否|是|否|否/否|primary_evidence组合写法；raw错；P0-3修协议但不恢复正确|
|F17-17|B1/V1|d63c8cc7cb09a772fc2c|Fake/Tampered|Real/Not tampered|SF|primary_evidence_unknown; correction_objective_validation_failed|F3/F1,F6|否|是|是|否|否/否|primary_evidence组合+潜在未测PIM负向声明；raw错；P0-3/P0-4|

### 5.1 分层统计（arm-sample，不等于唯一sample）

| 指标 | A0 | A1 | B0 | B1 | 合计 |
|---|---:|---:|---:|---:|---:|
|正式系统失败|3|6|0|8|17|
|确定校验误拒（false_reject_confirmed）|1|6|0|2|9|
|被拒输出含真实模型错误（true_model_error_in_rejected_output）|3|1|0|3|7|
|协议/预算相关（protocol_or_budget_issue）|2|0|0|5|7|
|需人工复核|0|2|0|2|4|
|raw总体正确|0|4|0|4|8|
|raw局部正确|N/A|N/A|0|3|3（B1 0879/columbia13/dafe）|
|raw总体+局部同时对|N/A|N/A|0|3|3|
|主归因（F1/F2/F3/F5/F6）|1/1/0/1/0|0/6/0/0/0|0/0/0/0/0|0/2/5/0/1|1/9/5/1/1|

> flag 统计以 `failure17_summary.json` 布尔字段逐项求和（同一案例可多flag）：false_reject_confirmed=9（A0 1/A1 6/B1 2；对应 F17-02,04,05,06,07,08,09,10,14）；true_model_error_in_rejected_output=7（A0 3/A1 1/B1 3；F17-01,02,03,09,13,15,17）；protocol_or_budget_issue=7（A0 2/B1 5；F17-01,03,11,12,13,16,17）；manual_review_needed=4（A1 2/B1 2；F17-04,07,11,13）。raw overall correct=8（A1 4：04/05/06/08；B1 4：11/12/13/15）；raw local correct B1=3（12/13/15）；raw overall+local both正确 B1=3。

### 5.2 可恢复性/反事实上限（严格区分）

- **确证工程误拒且 raw 总体正确**：A1 F17-05、F17-06、F17-08（3例，fast 无local），raw 总体正确可恢复；A1 F17-04（1例，条件性：需同时修近似界值与阈值作用域，raw总体正确，需人工确认）；B1 F17-12（0879，raw 总体+局部均正确，primary_evidence 规范化后可恢复）。
- **部分/争议恢复**：B1 F17-11（Imagen4）仅 raw 总体正确、raw 局部 Uncertain≠truth Not tampered；即使修 `local_未检测` 正则，正式双标签不能全对，且该案被标人工复核；B1 F17-13（columbia13）raw 双正确，但含未调用PIM负向声明，新增校验若严格会要求纠正，需人工；F17-15（dafe）raw双正确但模型真实输出矛盾且重复，不能通过工程放行，需模型重跑。
- **不能通过工程变正确**：raw 本身错或模型错误输出：F17-01(raw Uncertain/truth Real),F17-02(Real/Fake),F17-03(Uncertain/Fake),F17-07(Real/Fake),F17-09(Uncertain/Fake),F17-10(Fake/Real),F17-14(Uncertain/Fake),F17-16(Real/Fake),F17-17(Real/Fake) 共 9 例 raw 总体错误；另有 F17-11 局部错、F17-15 真实矛盾。
- **统计分层**：原始正式成绩（17例均formal SYSTEM_FAILURE，不计正确）；原始MLLM raw成绩（8/17总体正确，其中 A1 4=3ec3/sub13/sub04/a913；B1 4=Imagen4/0879/columbia13/dafe；raw双标签正确3=B1 0879/columbia13/dafe）；仅消除已证实误拒的离线理论上限 = A1 ≤4（3确定+1条件）、B1 ≤1 clean（0879）+1 contested（columbia13）+1 only-overall（Imagen4）——**不等于修复后真实成绩，必须新版本重跑确认**。

### 5.3 51724 行级证据（B1 F17-10 / B0 pass）

- 句子①：`TruFor 在镜片反射区域...同区可靠性为中等（reliability=0.47549）` → `_SAME_REGION_CLAIM` 命中“同区”（字段名“同区可靠性”被误读为空间同区声明）。
- 句子②：`PIM 在该区域未检测到高响应（peak_response=0.32549...），但 PIM 无图级分数和可靠性图，其结果不能否定 TruFor 的独立证据` → `_NEGATED_SAME_REGION` 未覆盖“未检测到高响应/不能否定”，窗口仍被当肯定联合支持。
- 句子③（suspicious_regions reason）：`PIM 未在该区域提供佐证但不能否定 TruFor 的独立证据` → 纠正复述后同样命中，`correction_evidence_reference_failed`。
- 实际候选 c1 仅 TruFor 来源（E-ed6eec74f0）；PIM own candidates disjoint/no overlap（PIM evidence E-b97166161a）；**“TruFor单候选可靠性”≠“TruFor+PIM同区共同支持”**，当前校验混淆。
- 对称性：B0 51724（V0，order trufor，无PIM token）reasoning 含 `PIM 尚未测量，但...PIM 未在请求区域复现异常...不能据此否定 TruFor 的独立证据`（重复2次），evidence_check/same_region pass；说明未调用工具负向声明检查缺失（P0-4）且B0/B1校验路径不对称。

## 6. 调查状态/Uncertain/工具权限审计

- `investigation_state_audit.csv`：560/560 runtime tracker 与 evidence_chain/measured/failed 一致（0 mismatches）；tool_status ID 0 mismatch；state note ID 0 not-in-chain；snapshots allowed_tools配对一致；LAST CHECK/state封存审计。
- **Uncertain分离**：`final_status`正确分离 accepted active Uncertain（A0 2/A1 1/B0 7/B1 11）与 system failure（A0 3/A1 6/B0 0/B1 8）；raw Uncertain 含失败的 A0 4/A1 2/B0 7/B1 11。**但**（新发现）fast 9 validation_failed 缺 `verdict_validation_failed` 字段，导致 `abstention_reasons` 将 A0/A1 raw Uncertain 的 3 例误为 `model_active_abstention`、其余6例误为 none，0例标 `system_execution_failure`（B1 8/8 正确）。修复列入 P0-6。
- **certainty**：6 accepted（B0 3/B1 3）`certainty_check.status=failed` 但仍 accepted；最终 certainty 被 `certainty_issues` 归一为 None，模型原输出 Medium/Low；未阻塞且静默归一化，列入 P0-5。
- 状态区分进入模型可见：`_state_note`/`_tool_status`/LAST CHECK 展示 measured/failed/unmeasured、预算、工具权限；后端 audit 字段（candidate_adoption/abstention/investigation_audit）只读不直接进 prompt；Offline PIM potential 永不 model-visible。
- 工具权限实测（§14.198）：`executed_order`/first_tool：A0 probe139/trufor1；A1 probe140；B0 probe136/trufor4；B1 probe135/trufor5；PIM全部在 probe/trufor 后；无 unavailable/duplicate/failed/protocol violation；review permission 允许补测/重写按预算；fast固定Real review 96/100 次（A0中94 call+2 reaffirm；A1?），未发现“客户端只接受verdict但提示允许补测”冲突（final模式才仅verdict，协议与提示一致）；B1 forced 1/PIM extra 3 all failed。
- 模型是否主动收到错误未测提示？state_note按实际 tracker；但失败/未测负向句漏检（P0-4）与 local_未检测误读（P1-2）显示文本/状态边界仍需修复。

## 7. 提示词审计

- 实际渲染 prompt 存于 `sft_data/trufor_evidence_adoption_14197_20261224/prompt_{before,after}/`；CPU重建hash与560 trace `metadata.system_prompt.text` 140/140匹配（A0 `7d4bfa11...`, A1 `bbe0e3e8...`, B0 `8270f418...`, B1 `9f36f652...`）；synthesis V0 1,865/aad42ae1→V1 1,992/476b1bfb。
- 长度与模块份额（`prompt_inventory.csv`）：V1 fast 33,167 chars（+5,413,+19.50%），V1 shared semantics 块约7,943 chars（TRUFOR 2394+LOCAL_ADOPTION 2999+PIM_REVIEW 2162+ACTION_CLOSING 383+newlines），占 fast 23.95%、deep 17.33%；V0 fast 27,754/deep 44,569/synth1,865。实际 trace首轮/每轮重复投递system且每轮证据/状态note重复，token cost见 format_retry_analysis/budget。
- 主要重复/冲突（`prompt_conflicts.csv` 10项）：PCF-01 fast initial/FAST MODE裸verdict vs Structure B/normal parser；PCF-02 fast残留certainty/RULES9；PCF-03 V1 shared语义与旧提示多处重复；PCF-04 PIM工具描述自相矛盾（声称local manipulation score/anomaly/confidence maps vs NO image-level score/confidence）；PCF-05 primary_evidence schema歧义；PCF-06 rule7禁“共同支持/相互印证” vs shared/synthesis用“共同支持/corroborate”；PCF-07未调用PIM负向模板；PCF-08 deep多块重复/阈值复述；PCF-09 legacy restore/死常量；PCF-10阈值多处硬编码自然语言复述（0.75/0.60/0.90 与0.5）与ledger作用域bug互相影响。
- FIRST LOOK：14.198四组配置 `first_look=false, fast_first_look=false`，实际prompt无FIRST LOOK块；历史代码保留但未启用。
- 格式重试（`format_retry_analysis.csv`）：A0 278 bad attempts/140会话（每会话至少1次），A1 195/121；A0/A1 all140 attempts 793/686，turns515/491，mean1.540/1.397；B0 14 bad/14会话（全部turn2 repetition_degenerate+truncated），B1 12/11；code counts A0 missing_required_block276+repetition2；A1 missing_required_block195；裸verdict261/193，裸tool15/2，truncated2/0；valid136 A0 270 bad/769 attempts/499 turns(1.541)，A1 192/665/473(1.406)，B0 13，B1 10。token失败占比：输入A0 29.51%/A1 23.81%/B0 1.79%/B1 1.63%；生成13.45%/9.59%/12.34%/11.29%。主因为normal-mode拒绝完整裸verdict（client重试可成功但成本高），非指令遵循随机失败；需P1-1统一协议。
- 抽样格式例子：`<verdict>{"verdict":"Real","report":"..."}</verdict>`（无planning/reasoning）→ `missing_required_block`；deep B0/B1为重复退化截断。

## 8. 专家证据/空间/PIM审计

- TruFor职能在代码/token/prompt基本区分：image score（图级嫌疑，不定位/非整图AI概率）vs region mean_response（位置/强度）vs reliability（同区预测质量），但 V1 shared语义与V0多处自然语言仍重复阈值，模型仍出现阈值依赖/错误归属/自然视觉否定（模型能力，P3）；PIM无图级分数/置信图/可靠性，但prompt工具描述矛盾（PCF-04）且 `PIM 尚未测量...未复现异常` 未被状态校验覆盖（P0-4）。
- 候选/空间：`candidate_regions` 稳定c1..、mask/bbox/containment/partial/disjoint计算相同V0/V1；V1 token增加candidate_status/candidate_regions_note/reading；**12/55 §14.198 PIM调用含 pim+trufor 合并候选**（A0 6/B0 3/B1 3/A1 0），存在合并候选被误读为PIM自有/借TruFor可靠性的边界（P0/P1-候选语义）；b0 51724 PIM token候选仅trufor曾为历史问题，V1 token有own/other/merged note但仍需审计。
- PIM实际价值（`pim_permission_audit.csv`）：总55调用（A0 33,A1 1,B0 9,B1 12），独立trace事件计数与CSV完全一致；角色 post_auto 41、last_check 8、proactive_after_tool 6；own response 31/1/8/11（A0/A1/B0/B1）；own_gt_hit 5/0/2/1；new correct candidate仅A0 3；无PIM首调；所有调用在probe/trufor后；PIM fast 33→1=模型/提示引导（共享PIM自主复核+fast close first），权限V0/V1均允许首调/复核/不调用，controller未强制/禁止；offline uncalled potential summary（A0 36 hit/23 strong of107 uncalled等）仅是离线缓存+GT诊断，`offline_evidence_visible_to_model=False`，不可当作模型输入/因果收益。深度新增PIM调用无稳定new hit，部分为proactive/last_check，无法通过工程强制PIM修复（P3），但候选归属/未测负向校验可工程修（P0）。
- 51724行级见 §5.3；未调用PIM负向句 B0 pass/B1 fail不对称见 `evidence_citation_audit.csv` E-CIT-01/02/04。

## 9. 预算、重试、推理阶段（8问直答）

- `budget_analysis.csv`：`MAX_MODEL_TURNS=6`（loop `controller.py:4025 while model_turn_count < MAX_MODEL_TURNS+1`，允许forced/extra额外调用），`MAX_EXPERT_CALLS=5`，`TURN_COST_WEIGHT=0.5`（legacy），client `max_retries=2`（3 attempts/controller generate，client重试不占controller turn但消耗input/generate token），fast max_new_tokens1024、deep2048、synthesis1024；vLLM `max_model_len=65536, gpu_memory_utilization=.78,max_num_seqs=4,max_num_batched_tokens=8192,enable_prefix_caching=true`，HTTP timeout1200s（启动timeout 600s in runner），deep config `batch_invariant=true`，14.198 deep `read_only_caches_on_tool_call_only`、`real_experts=false`。
- 观测（all140）：A0 515 turns/793 attempts/270 experts；A1 491/686/241；B0 620/634/282；B1 625/637/285；max attempts/session A0 8/A1 8/B0 7/B1 8；max turns 6/6/6/7；forced turns仅B1 1；extra final-only B1 3（0879/dafe/c5f20，均失败）；budget_exhausted B1 3；correction_attempted A0 8/A1 10/B0 1/B1 11；correction_adopted A0 6/A1 4/B0 3/B1 10（runtime_usage_summary字段口径；注意其可含非inline correction标志，17失败均correction_attempted且未adopt，最终以failure17为准）。
- 直答：1) 最坏单图 LLM 生成：fast 理论≤8 controller generations（7 top/forced +1 correction/forced边界）×3 client attempts = 24 investigation attempts；deep +1 extra final-only = 9×3=27 +1 synthesis =28（理论组合边界，未观测；观测max attempts/session 8）。2) 正常6轮会话底层可发生十几次生成（若每轮client重试，正常6轮可18次 attempts；另有 inline correction/extra/forced）。3) 隐藏重试=client attempts1/2（不占controller turn，仅在model_calls/audit中）。4) 预算耗尽时：有 forced closing（再生成一次，无工具）；extra final-only仅deep local boundary一次；fast边界无extra（F17-03/01暴露）。5) 仅结案权限(final)只接受重写verdict/report，不执行工具（模型可能仍写call被拒/记录未执行）。6) 存在“expert budget未耗尽但model turn用尽/官方final轮”情形（fast turn6边界；final review permission限制）；7) fast/deep都有forced+client retry等兜底，deep额外extra；fast无extra但client retry仍可导致高成本，P1-1应分离协议重试与语义轮次。8) 应明确分离：协议/格式失败重试（client）vs controller语义/客观纠正轮次（计turn/预算审计）——建议文档/统计分层，不改当前预算设置。

## 10. 评测统计复核

- `metric_reconciliation.csv`：独立从 trace projection 复算 560 per_image 标签/正确性，**0 mismatch**；自动比对 `summary.json` 10 subsets×4 arms（含 fast overall/raw/abstain/SF/real_fp/fake_detect；deep raw/valid overall/local TP/FP/FN/TN/loc_hit/edited_n）**0 mismatch**。
- §14.198关键复核数字（与summary一致）：merged136 formal overall/raw correct：A0 98/98 SF3 abst2 FP4；A1 98/102 SF6 abst1 FP3；B0 94 raw=formal SF0 abst7 FP3 local TP23 FP5 FN41 TN49 loc_hit20/64；B1 85/89 SF8 abst11 FP5 local TP24 FP9 FN40 TN43 loc_hit22/64。orig60 A0 52=raw/SF2/FP3, A1 52 formal/54 raw; B0 51 raw=formal; B1 46 formal/49 raw SF4；cross80 valid76 A046, A1 46 formal/48 raw, B0343, B1 39 formal/40 raw。
- **12+64 vs76差异**：A1 cross12 formal10/raw11；remaining64 formal36/raw37；full76 formal46/raw48。11是raw cross12，36是formal remaining64；混用即47；同源相加 formal 10+36=46，raw 11+37=48；差样本 `3ec3...`（raw Fake正确→formal SF）在cross12、`a913...`（raw Real正确→formal SF）在remaining64；无§14.198统计错误。§14.197/旧记录 raw口径与§14.198 formal双口径须注明，不追溯改写。
- 其他：4 CORD4 observation-only cross80 `score_primary=False` 不入labeled分母（valid76）；raw/formal均保留分母中的SF，不把失败排除；local FN包含模糊/弃权/失败；loc_hit=bbox IoU≥0.1分母edited（deeper metrics summary）；fast per_image local=`SYSTEM_FAILURE`是N/A占位、`local_system_failure=False`、局部指标不参与fast统计（报告/工作台建议显示N/A）；离线PIM potential标False model-visible；历史复用224 + 新336分开注记。

## 11. 快判 A1 + 深判 B0 兼容性/迁移

- 建议**采用**。详见 `version_migration_matrix.csv` 16行：
  - V0/V1差异6文件；fast需V1 fast prompt/shared semantics/V1 tokenizer/V1 PIM-notes/legacy restore（A1 fast prompt hash `bbe0e3e86fce3431`）；deep需V0 deep prompt `8270f418371e3fea`、V0 synthesis `aad42ae1eeb5f3dd`、V0 tokenizer/notes/candidate_policy、无shared semantics注入。
  - 共享不变核心（validation_pipeline/evidence_ledger/parser/final_status/halting_v3/investigation_state/abstention/coverage/certainty/candidate_regions/rectifier/synthesis_report）共用单实现；P0/P1校验修复同时作用于A1/B0；不建议复制controller或全局切V1 deep（B1退化）。
  - 安全隔离：不可变profile manifest（fast=V1_14197 bundle, deep=V0_14196 bundle）+已渲染prompt/synthesis/token/note golden hash测试+运行metadata记录profile；不改写V0/V1历史记录。若仅做冻结前方案，§14.199.2从`baseline-14.196`/main建集成分支迁移；不在本轮实施。
  - 兼容性测试重点：B0 deep prompt必须保持`8270f418371e3fea`、synthesis V0`aad42ae1`、无`TRUFOR METRIC ROLES`共享块；A1 fast保持`bbe0e3e86fce3431`；token/notes V0/V1 golden；同controller核心双模式回归。

## 12. P0/P1 冻结前清单与后续研究

- **P0（必须修并验收）**：P0-1 ledger阈值/字段/不等式/指代作用域；P0-2 51724 same_region字段/否定修复；P0-3 primary_evidence schema+validator规范化；P0-4 未调用工具负向/虚构预算限制校验；P0-5 certainty非阻塞+静默归一化；P0-6 fast verdict_validation_failed传播/abstention口径。详见 `repair_plan.md`（每条含文件/函数/前逻辑/后逻辑/风险/测试/离线回放/是否重跑/验收）。
- **P1（冻结前建议）**：P1-1 fast normal/final裸verdict协议统一（格式重试主因）；P1-2 local_未检测边界（F17-11/dafe）；P1-3 提示词冲突PCF-01/02/04/05/06/07/10（受控、hash记录，B0保留V0文本）；P1-4 A1fast+B0deep profile隔离；P1-5部分审计/报告口径（fast local N/A等）。
- **P2（可冻结后）**：死常量/legacy清理、提示去重压缩、coverage/legacy双轨收口、审计私有依赖、_normalize helper、报告口径补充。
- **P3/后续研究/SFT（不阻断工程冻结）**：强证据vs视觉自然解释、过采纳/真实图FP、阈值依赖/合理弃权、专家域能力（文档/人脸/自然/旋转缩放）、PIM自主价值/路由、坐标XY/YX、数据独立性与SFT/新260/2000。保留§14.200新260图综合评测、§14.201约2000图正式综合评测、§14.202外部系统横向比较、§14.203消融/汇报材料、§14.204按正式结果决定SFT。

## 13. 核心十五问直答

1. **实际工作流/职责**：见 §1 29环节+Mermaid四图；入口main→controller.run；MLLM自主调用专家/提交verdict；controller协议/工具执行/证据token/状态/客观校验/LAST CHECK/纠正/预算/冻结；synthesis只解释不改判。
2. **有效控制规则数**：`controller_rule_inventory.csv` 共66条=**有效62条**（A6+B17+C4=27客观校验；D12语义复核/LAST CHECK/提示语义；E16执行限制；F7仅审计）+G4历史遗留/不可达；每条含10问。
3. **原CONTROLLER_AUDIT问题状态**：原P25项 A4/B5/C10/D3/E3；原PC10项 C9/D1；全87编号总A4/B6/C41/D12/E24；部分修复拆项保留原编号并明示partial（`historical_issue_matrix.csv`）。
4. **LAST CHECK外游离语义检查**：有，deep LAST CHECK的closing_consistency/local_closing/closing_gap/coverage_review/candidate_exclusion为语义充分性；fast固定preclose/fast_real_review独立于deep LAST CHECK也应保留在fast profile；objective/测量/引用/标签一致性/报告缺失/certainty属always-on独立；coverage客观/主观需拆分（见§4/Q4-9、validation_pipeline_matrix.csv）。
5. **17失败逐条结论表**：见 §5完整17行+F17-01..17 case文件/工作台。
6. **明确误拒/模型真实错误/预算或纠正流程**：误拒9（F2主类）；被拒输出含真实模型错误7；协议/预算相关7；人工复核4；原始总体正确8，局部正确3(B1)，双正确3(B1)。详见§5.1。
7. **原始正确可恢复 vs 必须重跑**：确定工程误拒且raw总体正确 A1 3（F17-05/06/08）+条件A1 1（F17-04）+B1 1双标签（0879/F17-12）可离线证明/反事实恢复；B1 Imagen4仅overall部分、columbia13 contested、dafe模型重跑；其余9 raw错工程无法变正确；所有正式恢复须新版本重跑/回归，反事实不计正式成绩。
8. **快判格式重试主因**：normal-mode parser拒绝完整裸verdict（A0 261/A1 193为裸verdict，裸call15/2），与FAST_INITIAL_TASK/FAST MODE/Structure B冲突，final却接受裸verdict；失败attempts占token高（A0输入29.51%/生成13.45%）；非模型随机退化。
9. **控制器是否限制自主首调/PIM复核/停止/结案**：权限V0/V1相同，允许首调probe/trufor/pim任一位、允许PIM后TruFor及TruFor后PIM、允许单专家/直接结案、允许自主调用/不调用PIM；控制器未强制专家；实际PIM首调0；fast PIM33→1是提示/模型行为非权限限制；控制器会阻止非法动作/final轮call/重复/不可用，并按review permission限制normal vs final工具；不直接改合法标签。
10. **Uncertain与测量状态分离**：final_status层面已分离（accepted active Uncertain A0 2/A1 1/B0 7/B1 11 vs system failure 3/6/0/8）；但fast 9 failures因缺verdict_validation_failed致abstention_reasons误分3例model_active+6例none；certainty 6 accepted failed且字段归一None；未调用负向声明/局部未检测误读仍存（P0-4/P0-5/P0-6/P1-2）。
11. **提示词重复/冲突/冗余/失效位置**：见 §7 与 `prompt_conflicts.csv` PCF-01..10；重点fast裸verdict/ certainty残留、PIM描述自相矛盾、primary_evidence schema歧义、rule7共同支持冲突、共享语义重复+fast长度+19.5%、阈值硬编码重复、legacy死常量。
12. **§14.198统计准确性/12+64/76差异**：独立复算560行0 mismatch、summary 0 mismatch；A1 47是raw cross12 11 + formal remaining64 36混口径；同源cross76 formal46(10+36)/raw48(11+37)；差样本3ec3/a913；无统计错误；fast local占位为N/A元数据问题；双口径/分母注记见`metric_reconciliation.csv`。
13. **是否仍建议A1快判+B0深判/安全分离**：是，建议A1 fast(V1)+B0 deep(V0) profile隔离；从baseline-14.196建集成分支；不可变profile manifest+fast V1/deep V0 prompt/synthesis/token/notes/candidate_policy；共享validation单实现并修P0；不采用V1 deep（B1退化）；详见§11/`version_migration_matrix.csv`/`CONTROLLER_FINAL_DESIGN.md`。
14. **P0/P1冻结前清单**：P0-1..P0-6、P1-1..P1-5，见§12与`repair_plan.md`。
15. **可留后续研究/SFT**：P3清单：证据采纳/视觉校准/过采纳/阈值依赖/合理弃权、专家域能力、PIM路由价值、坐标XY/YX、数据独立性/SFT/新260-2000；见§12及§14.204路线。
