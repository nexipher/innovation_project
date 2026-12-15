# §14.139 最终证据引用一致性修复报告

- 分支：`codex/deep-review-preserve-coverage`（先前提交 `6db448d8`；main `0fe9de2d`）
- 运行提交：`d8ebbb35`；配置同 §14.138：Qwen3-VL-8B-Instruct Base（revision `0c351dd0`，无 LoRA）、BF16、greedy、non-thinking、`max_new_tokens=2048`、FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true、PROBE/TruFor/PIM、匿名证据路径、同 baseline60 缓存
- deep prompt 未改：44,752 chars / sha16 `bfe6923235173c17`；fast prompt 未改：27,754 chars / sha16 `7d4bfa117fab7a84`
- 本轮未重跑完整 60 图，未改快判、专家阈值、候选合并 IoU、裁剪方式或系统提示主体；未开展 synthesis/SFT/200 图评测，未合并 main。

## 1. 代码修改

在 `state_machine/controller.py` 新增结构化 `suspicious_regions` 引用校验（`_structured_region_citation_findings`、`_structured_region_correction`、`_candidate_snapshots`、`_match_region_candidate`、`_region_text_negates_same_region` 等），并在既有 `evidence_check` 流程中与数值 ledger、文字同区检查并列执行：

1. **候选 ID / bbox 一致性**：按候选稳定 ID 或 bbox IoU≥0.5 将每个 `suspicious_regions` 条目匹配到实际投递候选的最新快照；若条目携带 `candidate_id`，校验该 ID 存在且 bbox 一致；否则校验 bbox 匹配已投递候选。不匹配报 `candidate_id_not_found` / `bbox_candidate_mismatch`。
2. **evidence_id 与 per_source 归属**：逐个 `evidence` 中的 ID 映射到本会话 token；未知 ID、失败/未测 token、非局部分析 token（如 PROBE）报 `unknown_evidence_id` / `unmeasured_evidence_id` / `evidence_source_mismatch`；若候选的 `per_source` 不包含被引用专家或 evidence_id 不匹配，报 `evidence_candidate_mismatch`，并在 `why` 中列出实际候选 ID、bbox、per_source bbox/response、PIM 请求区/独立候选/实际高响应区（若有）。
3. **同区支持需实际重叠**：同一候选同时引用 TruFor 与 PIM 两个局部专家的 evidence_id 作为正向支持时，要求候选 `per_source` 同时存在且 `overlap.high_response_pixels>0`；否则报 `same_region_support_missing`。
4. **文字—结构化一致性**：若候选合并区域实际有同区 overlap，但模型文字明确说明两位专家“不重叠/无同区支持/不同区/未复现/不能相互印证”等，同时又在 `suspicious_regions` 将 PIM（或其他专家）evidence_id 登记为该区域正向支持，报 `text_structured_same_region_conflict`，并在纠错反馈中给出具体候选、错误 evidence_id、实际 per_source/overlap 与独立候选归属。该规则针对 016 original：文字称 PIM c4 [710,558,845,1000] 与 TruFor c1 [946,854,1000,991] 不重叠，却在 c1 区域 evidence 同时登记 TruFor `E-fd5c372ea4` 与 PIM `E-7730d40adf`。
5. **合法引用不误伤**：
   - 不同专家分别发现不同异常区域：分别列各自 bbox + 各自 evidence_id 合法；
   - 文字中解释分歧/未复现/独立发现合法，只要不把另一位专家 ID 登记为当前区域正向支持；
   - 明确否定同区关系（如 024 edited 的 c1 仅引用 TruFor、文字说明 PIM 无同区支持）合法；
   - 单专家（TruFor 或 PIM）独立支持局部 Tampered 合法，不要求双专家确认；
   - 真实双专家同区支持（merged candidate per_source both + overlap）合法。
6. **纠错流程与失败保留**：复用原 `evidence_check` 一次纠正流程，`evidence_check` 增加 `structured_region_check`（`status/findings/after_correction`），`findings` 与 `after_correction` 包含结构化问题；纠正后仍失败时 `status=failed`、`correction_incomplete=evidence_reference_failed`，保留 `original_closing`、`original_verdict` 与未解决问题；控制器不静默修改模型标签、bbox 或 evidence_id。原有 `same_region_check`、ledger 数值检查、review 权限/coverage/last-check 流程保持。
7. **其他文件检查**：`utils/evidence_ledger.py` 的 evidence_id 归属字段、候选区域/数值绑定与舍入容差不需改动（§14.138 已验证）；`utils/joint_verdict.py` 的 suspicious_regions 解析与已知 evidence_id 全局检查保持；`_cited_local_candidates` 增加若条目带 `candidate_id` 时优先按 ID 匹配候选（兼容既有 bbox 匹配）。

新增回归测试 `tests/test_deep_review_evidence_citation_14139.py` 8 项，覆盖：错误跨区 PIM id、合法独立/分离区域、真实双专家同区支持与 overlap 缺失、明确否定同区关系、文字与结构化冲突（016 original 形态）、单专家独立支持、candidate_id/bbox/未知/失败/非局部 source 错误码、纠错成功以及纠错后仍失败且不改标签/bbox/evidence。§14.138 本地结案测试夹具中不合法的占位 evidence_id 调整为结构合法场景，以适配新校验。

**全量代码回归测试**：`pytest -q` **1912 passed, 6 skipped, 2 warnings in 87.47s**（退出码 0；含新 8 项与既有回归）。

## 2. 真实 §14.138 trace 回放验证

脚本 `scripts/replay_evidence_citation_14139.py` 读取 §14.138 完整 60 图真实 trace 与最终模型输出；**真值统一按 `sample_id` 关联 `sft_data/deep_review_delivery_14138_20261215/samples_60.json` 读取（60 张：Fake 36/Real 24；Tampered 18/Not tampered 42），模型预测单独取自 trace 最终 verdict**（已修复原先 8 焦点表把 records 中模型预测 `local_manipulation` 当作局部真值的读取错误：016 original 真值为 Fake/Not tampered、44747 edited 真值为 Fake/Tampered；基线发现统计不受影响，仅 `trace_replay.json/md` 焦点表真值字段与新增 60 图真值归属核对受影响）：

- 60 图基线回放：仅 **`eb_gen_016_letter_style_real__original`** 触发结构化问题 `text_structured_same_region_conflict`；其余 59 图 0 结构化/0 文字同区误报。
- 12 项反事实/边界回放全部通过：
  - 016 original 原状 → `text_structured_same_region_conflict`；
  - 016 original 从 c1 移除 PIM id（仅保留 TruFor）→ 合法无问题；
  - 016 original 拆成 c1/TruFor 与 c4/PIM 两个独立区域 → 合法无问题；
  - 016 original 文字改为明确说明 c1 实际同区重叠、保留双 ID → 合法无问题；
  - 024 edited 原状（c1 仅 TruFor + 文字 PIM 无同区支持）→ 合法无问题；
  - 024 edited 反事实把 PIM `E-8aad6de6aa` 登记进 c1 region → `evidence_candidate_mismatch`（实际 PIM 无该候选 per_source；PIM 实际高响应区 [490,245,983,990]）；
  - 44747 edited 反事实加入 merged c1 双 ID 同区区域（overlap .897）→ 合法无问题；
  - 026 edited 单专家 TruFor region → 合法无问题；
  - Columbia13 edited 真实双专家同区（overlap 196200）→ 合法无问题；
  - Firefly20aff / 0879 / 026 original 无 suspicious_regions → 合法无问题。

完整结果见 `trace_replay.json` / `trace_replay.md`。

## 3. 8 样本专项验证（§14.138 vs §14.139）

| # | 样本 | 真值 local | §14.138 | §14.139 | 调用路径 | 轮次(138→139) | evidence_check(138→139) | 结构化 finding |
|---:|---|---|---|---|---|---:|---|---|
| 1 | EditBench 016 original | Not tampered | Fake/Tampered | Fake/Tampered | probe>trufor>pim | 5→6 | pass→pass_after_correction | text_structured_same_region_conflict |
| 2 | MNW Firefly 20aff | Not tampered | Fake/Not tampered | Fake/Not tampered | probe>trufor | 5→5 | pass→pass | — |
| 3 | MNW 0879 | Not tampered | Real/Not tampered | Real/Not tampered | probe>trufor | 6→6 | pass→pass | — |
| 4 | AutoSplice 44747 edited | Tampered | Fake/Uncertain | Fake/Uncertain | probe>trufor>pim | 5→5 | pass→pass | — |
| 5 | EditBench 024 edited | Tampered | Fake/Tampered | Fake/Tampered | probe>trufor>pim | 6→6 | pass→pass | — |
| 6 | EditBench 026 edited | Tampered | Fake/Tampered | Fake/Tampered | probe>trufor | 5→5 | pass→pass | — |
| 7 | EditBench 026 original | Not tampered | Fake/Not tampered | Fake/Not tampered | probe>trufor>pim | 7→7 | pass→pass | — |
| 8 | Columbia13 edited | Tampered | Fake/Tampered | Fake/Tampered | probe>trufor>pim | 4→4 | pass→pass | — |

汇总：8/8 无失败；verdict/local 变化 0；改为 `suspicious_regions`、`evidence_check_status`、`model_turns` 的仅 016 original 一例；协议违规 0、最终标签冲突 0；调用 21、PIM 5、轮次 44、tokens 23,283、耗时 1,293.6s；evidence_check 7 pass + 1 pass_after_correction；structured_region_check 同；coverage 无 failed；026 original 为既有 loop_protection 1 例，其余 model_concluded；格式重试 2、截断 2。

### 016 original 实际纠错过程

- §14.138 原输出：`suspicious_regions = [{"bbox":[946,854,1000,991],"reason":"TruFor 和 PIM 的局部编辑检测结果表明该区域可能存在局部编辑","evidence":["E-fd5c372ea4","E-7730d40adf"]}]`；文字明确写 PIM c4 [710,558,845,1000] 与 TruFor c1 [946,854,1000,991] 不重叠；evidence_check=pass（绕过文字检查）。
- §14.139 校验发现 `text_structured_same_region_conflict`：候选 c1 merged per_source TruFor `E-fd5c372ea4` bbox [946,854,1000,991] mean=0.895503；PIM `E-7730d40adf` per_source bbox [946,879,982,990] mean=0.660844；overlap high_response_pixels=3094、mask_iou=0.508882；PIM 请求区 c1 mean=0.399674 peak=0.854902 high_fraction=0.40864 same_region_support=True；PIM 独立候选 c4 [710,558,845,1000]、c5 [540,409,649,498]；实际 PIM 高响应区 [540,262,982,1000] peak=0.972549。
- 反馈原文（经 `correction_note` 写入会话并进入最终结论模式，不调用工具）：指出 region[0] bbox [946,854,1000,991] 匹配 c1，但文字与双 ID 正向支持冲突；要求要么在文字/理由中明确说明 c1 实际同区 PIM 实测并保留 ID，要么移除 `E-7730d40adf` 仅以 TruFor 支持 c1，要么把 PIM 其他区域独立列出且不得登记为 c1 正向支持。
- §14.139 模型修正后输出：`suspicious_regions` 拆为两个独立区域：
  1. `{"bbox":[946,854,1000,991],"reason":"TruFor 的局部编辑检测结果表明该区域可能存在局部编辑","evidence":["E-fd5c372ea4"]}`；
  2. `{"bbox":[710,558,845,1000],"reason":"PIM 的局部编辑检测结果表明该区域可能存在局部编辑","evidence":["E-7730d40adf"]}`。
- 最终结论仍为 Fake/Tampered（模型自行保留标签；控制器未改标签/bbox/evidence）；`evidence_check=pass_after_correction`、`structured_region_check=after_correction []`；原输出与 `original_verdict` 完整保留在 evidence_check；无协议冲突。该样本真值为 Not tampered，局部 FP 仍存在（本轮只验证引用逻辑，不要求判对）。

## 4. 其余 7 样本引用与行为保持

- Firefly 20aff：无 suspicious_regions；TruFor c1 0.708/0.396 非强，PIM 未调用；与 §14.138 一致，无结构化误报。
- MNW 0879：无 suspicious_regions；TruFor c1 0.765/0.410 非强；一致。
- 44747 edited：无 suspicious_regions；文字明确 TruFor/PIM 同区重叠 mask IoU 0.897 但仍 Uncertain；结构化检查未误报，与 §14.138 一致。
- 024 edited：c1 仅 TruFor `E-1193a6a5c6`，文字明确 PIM 无同区支持；合法单专家引用，无结构化 finding，与 §14.138 一致。
- 026 edited：c1 仅 TruFor `E-faf20b8e0c`，非强候选但结合原图结构支持单专家 Tampered；合法单专家，与 §14.138 一致。
- 026 original：无 suspicious_regions；水印解释 c2、PIM c4 独立；无结构化误报，与 §14.138 一致。
- Columbia13 edited：c1 merged per_source both overlap 196200；文字明确同区高响应重叠；合法双专家同区支持，与 §14.138 一致。
- 逐样本完整候选归属、原始引用、校验反馈、LAST CHECK/系统消息与最终输出见 `focus8_comparison.json` / `focus8_comparison.md`。

## 5. 当前分支相对 main 的运行时代码差异与合并准备

相对 main `0fe9de2d`，当前分支 `d8ebbb35` 实际运行时改动仅 6 个文件（+2795/-302）：

| 文件 | 主要差异 |
|---|---|
| `state_machine/controller.py` | §14.136 统一复核动作权限与只读候选/复核审计；§14.138 取消 local_closing 会话级限制并逐问题 evidence-key 去重、同区否定词修正、PIM 请求区域投递、共享强候选判定；§14.139 结构化 suspicious_regions 引用校验/纠错流程；保持最终标签一致性门与既有覆盖规则 |
| `state_machine/candidate_policy.py` | 统一候选强度阈值与 `strength_basis`（TruFor 0.75/0.60、PIM 0.90），per-source 判定，统一 PIM/独立证据语义 |
| `state_machine/evidence_tokenizer.py` | 候选顶层/per_source 投递 `source/response_band/strong_candidate/strength_basis`；PIM `pim_region_check` 模型可见；能力读法语义统一 |
| `mllm/message_builder.py` | deep PIM/候选决策 guidance/rule 与统一语义对齐；fast prompt 未改 |
| `utils/coverage.py` | 新增 `coverage_final_note`（无可用工具/预算时的仅重写覆盖反馈，不带调用指令，权限协议一致） |
| `utils/evidence_ledger.py` | 合法区间剥离、规则阈值检查、字段/候选角色绑定、科学计数法、候选 area_percent/PIM 区域数值入账 |

**准备合入的功能**：统一 deep 复核权限（full60 冲突 5→0、协议违规 0）；local_closing 按证据状态/问题去重（无新证据不重复反馈）；候选强度字段与 PIM 语义统一投递（full60 候选字段 171/171、per_source 177/177 完整）；PIM 请求区域实测与独立候选投递（9/9 可见、4/4 请求框 raw-map 一致）；数值引用校验修复（full60 evidence_check failed 8/7→0，区间/阈值误漏报修复）；结构化 suspicious_regions 引用一致性校验（§14.139 专项 8 样本引用错误纠正成功、无协议冲突/行为回归、60 图回放仅命中 016 original）；只读候选/权限审计；匿名路径与最终标签门保持不变。

**仍然存在的问题**：① §14.138 完整 60 图相对 main/A 的行为代价仍在：总体 51 vs 53、Fake 检出 31 vs 33、局部 T 8 vs 9、bbox/pixel IoU .3472/.2998 vs .354/.3169、强候选采纳率 41.2% vs 52.9%；44747e/41587e/081e 强候选仍未采纳；局部 FP 仍有 0857 与 016orig（§14.139 仅修复 016orig 引用，未改其 Fake/Tampered 判断，真值 Not tampered）；② PIM 9 次贡献混合（2 纠正+1 确立正确、2 错误、1 未解决强候选、3 维持）；③ coverage failed 3、joint issues 5、截断 5、1 例 loop_protection；④ 本轮未重跑 60 图，无法证明 §14.139 对全量行为的影响（只验证了引用逻辑与 8 焦点无 verdict/local 变化）；⑤ 模型 suspicious_regions 仍未输出显式 `candidate_id` 字段（校验器支持该字段并通过 bbox 匹配候选 ID，提示主体未改）。

**合入建议**：§14.139 的引用一致性修复本身已具备合入条件（工程缺陷明确、测试/回放/8 样本验证通过、无协议冲突与正常结案退化）；但**不建议把当前整个实验分支无条件直接合入 main**。原因是分支整体相对 main 仍携带 §14.138 全 60 图总体判对/Fake 检出/局部 T/IoU 与强候选采纳回退（见 `sft_data/deep_review_delivery_14138_20261215/analysis/conclusion.md`），而 §14.139 仅验证 8 样本引用逻辑、没有重跑完整 60 图证明行为改善。若团队接受“局部 FP/工程一致性优先、总体与 Fake 召回下降”的权衡，可有条件合入并记录上述回退；若正式深判 Base 要求总体不降，建议先解决强候选采纳/SFT 或提示策略问题并按计划顺序完成后续工作后再评估合入。（注：§14.140 正式定型经评估接受该权衡，已合并该分支至 main，合并提交 `d9ea5913`；本报告保留当时风险判断。）
