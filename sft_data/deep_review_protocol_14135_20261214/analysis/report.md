# §14.135 深判复核动作权限修复与强候选采纳审计报告

- 日期：2026-12-14–2026-12-15
- 分支：`codex/deep-review-protocol`（从 `origin/main` `0fe9de2d` 创建）
- 运行代码：`a8a33c4b`（统一复核权限 + 只读审计）→ `074e9c6d`（复核问题文本去动作化 + 审计细化）→ `92644d11`（问题文本去调用标签）→ `012ee3ea`（覆盖复核措辞明确合法 local 标签，防“未测量”非法值）
- 对照：§14.130 正式深判 Base（`sft_data/deep_base_14130_20261214/F60/batch{1,2}`）
- 配置：Qwen3-VL-8B-Instruct Base、无 LoRA、BF16、greedy、non-thinking、`max_new_tokens=2048`、FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true、PROBE/TruFor/PIM、匿名证据路径、候选锚定裁剪、原 60 JPEG-q95、同一 baseline60 专家缓存；deep prompt 41,654 chars / `c5236351e347a021` 未变。
- 运行范围：4 张已知冲突样本（`conflict4/`）+ 完整 60 图两批各 30（`batch1/` 2026-12-14 23:06:45–2026-12-15 00:05:04；`batch2/` 00:05:11–00:51:12）；均 0 runtime failure、0 format exhausted。批运行 `run_meta.environment.git_commit=012ee3ea`；`conflict4` run_meta 记录为 `92644d11`（其运行工作树已含 `012ee3ea` 的覆盖措辞修复）。
- 约束遵守：未修改快判（fast 路径/提示/开关不变）、未精简深判系统提示、未调整强候选阈值/专家策略/预算、未开展独立 synthesis/SFT/200 图、未合并 main。

## 1. 总体对照（60 图）

| 指标 | §14.130 baseline | §14.135 新运行 | 变化 |
|---|---:|---:|---:|
| 总体判对 | 53/60 (88.33%) | **48/60 (80.00%)** | -5 |
| 总体弃权 | 3 | **8** | +5 |
| 总体判错 | 4 | **4** | 0（成员变化） |
| 真图误报 | 2/24 | **1/24** | -1 |
| Fake 检出 | 33/36 | **29/36** | -4 |
| 局部检出（Tampered） | 9/18 | **3/18** | -6 |
| 局部误报 | 4/42 | **0/42** | -4 |
| 编辑局部弃权 | 4/18 | **12/18** | +8 |
| 未编辑局部对（Not tampered） | 28/42 | **3/42** | -25 |
| 同时判对（总体+局部） | 36/60 | **5/60** | -31 |
| bbox IoU | 0.3540 | **0.1640** | -0.1900 |
| pixel IoU | 0.3169 | **0.1423** | -0.1746 |
| 专家调用 | 126（均 2.10） | **78（均 1.30）** | -48 |
| PIM 调用 | 9 | **4** | -5 |
| 带局部工具调用的样本 | 60/60 | **17/60** | -43 |
| 局部工具调用次数（TruFor+PIM） | 69 | **21** | -48 |
| 轮次 | 303 | **244** | -59 |
| 生成 tokens | 154,264 | **137,671** | -16,593 |
| 截断 | 4 | **11** | +7 |
| 格式重试 | 7 | **13** | +6 |
| format exhausted | 0 | **0** | 0 |
| 总耗时 s | 7509.5 | **6244.2（批均 104.1）** | -1265.3 |
| runtime failures | 0 | **0** | 0 |
| 覆盖检查 failed | 2/60 | **44/60** | +42 |
| 有 joint_verdict_issues | 3/60 | **47/60** | +44 |
| certainty not_corrected | 1/60 | **3/60** | +2 |

### 1.1 总体判错/弃权成员（新运行）

- 判错 4（总体真值）：`autosplice__41587__edited`（Fake→Real，旧也错）、`autosplice__67476__authentic`（Real→Fake，旧也错）、`columbia__canong3_canonxt_sub_15__edited`（Fake→Real，旧也错）、`columbia__canong3_kodakdcs330_sub_13__edited`（Fake→Real，旧对→新错）。
- 弃权 8（总体 Uncertain）：`autosplice__44747__authentic`（旧弃权）、`autosplice__51724__authentic`（旧弃权）、`columbia__canonxt_kodakdcs330_sub_11__edited`（旧对→新弃权）、`eb_gen_016_letter_style_real__edited`（旧对→新弃权）、`eb_gen_016_letter_style_real__original`（旧弃权）、`genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95`（旧 Fake 对总体正确→新弃权；旧局部 FP）、`mnw__Real__DIV2K_valid_HR__0857__q95`（旧对→新弃权）、`mnw__Real__DIV2K_valid_HR__0858__q95`（旧对→新弃权）。
- 旧对→新错/弃权 6：Columbia 13 edited、Columbia 11 edited、EditBench 016 edited、GenImage Glide 00035、MNW 0857、MNW 0858；旧错→新对 1：Columbia 04 authentic（Fake/Tampered→Real/Not tampered）。
- 新真图 FP 仅 1：`autosplice__67476__authentic`（旧还有 Columbia 04 authentic，已改对）；新 Fake 漏检 7：`41587 edited` Real、`canonxt15 edited` Real、`Columbia 13 edited` Real，其余 4 为 Uncertain（Columbia 11 edited、016 edited、016 original、Glide）。

## 2. 五数据集与四类别分项

| 数据集 | 新总体对 | 新弃权 | 新真图FP | 新Fake检出 | 新局部T | 新局部FP | 新both | bbox IoU | pixel IoU | 新调用 | 新耗时s | 旧总体/局部T/局部FP/both/调用 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| AutoSplice | 8/12 | 2 | 1/6 | 5/6 | 0/6 | 0/6 | 0/12 | 0.0000 | 0.0000 | 14 | 1001.2 | 旧 8 / 1 / 0 / 4 / 25 |
| Columbia | 9/12 | 1 | 0/6 | 3/6 | 3/6 | 0/6 | 4/12 | 0.4920 | 0.4269 | 17 | 916.4 | 旧 10 / 5 / 1 / 9 / 22 |
| EditBench | 10/12 | 2 | 0/0 | 10/12 | 0/6 | 0/6 | 0/12 | 0.0000 | 0.0000 | 16 | 1352.3 | 旧 11 / 3 / 1 / 7 / 26 |
| GenImage | 11/12 | 1 | 0/6 | 5/6 | 0/0 | 0/12 | 1/12 | None | None | 14 | 955.2 | 旧 12 / 0 / 2 / 10 / 26 |
| MNW | 10/12 | 2 | 0/6 | 6/6 | 0/0 | 0/12 | 0/12 | None | None | 17 | 2019.1 | 旧 12 / 0 / 0 / 6 / 27 |

| 类别 | 新判对 | 新弃权 | 新local T | 新local FP | 新local对 | 新调用 | 旧判对 | 旧弃权 | 旧local T | 旧local FP | 旧local对 | 旧调用 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| real_photo (24) | 19/24 | 4 | 0 | 0 | 2 | 33 | 20/24 | 2 | 0 | 1 | 17 | 51 |
| pure_ai (18) | 16/18 | 2 | 0 | 0 | 1 | 23 | 17/18 | 1 | 0 | 3 | 11 | 40 |
| real_base_edit (12) | 8/12 | 1 | 3 | 0 | 3 | 14 | 10/12 | 0 | 6 | 0 | 6 | 22 |
| ai_base_edit (6) | 5/6 | 1 | 0 | 0 | 0 | 8 | 6/6 | 0 | 3 | 0 | 3 | 13 |

- 局部标签分布（60 图）：旧 Not tampered 33 / Tampered 13 / Uncertain 14；新 Not tampered 6 / Tampered 3 / Uncertain 51。新未编辑 42 图中 39 图 local=Uncertain（旧 10），因此局部 FP 4→0 主要是“不测量→多数改弃权”的结果，不是区分度提升；未编辑局部判对 28→3、both 36→5 需在合入决策中重点看待。

## 3. 四张已知冲突样本复跑（最终代码）

最终代码复跑 `conflict4/`：4/4 完成、0 failures、0 review_permission_refusal、0 allow-call/final 冲突；提示/动作权限一致，模型可自主补测或重新结案，审计字段完整。旧版对照来自 §14.130 F60 同一 4 图。

| 样本 | 旧 §14.130 | 新 §14.135（最终代码） | 复核轮/权限/动作 | 关键对照 |
|---|---|---|---|---|
| `mnw__Real__DIV2K_valid_HR__0808__q95`（Real/Not tampered） | Real/Not tampered；probe>trufor；5 轮 134.35s；旧 final 冲突位于复核消息#12 | **Real/Uncertain**；仅 probe；4 轮 114.63s；protocol 序列 `normal×4` | round0 coverage_review/normal/[trufor,pim]/rewrite_verdict（changed）；round1 closing_consistency+coverage_review/normal/[trufor,pim]/rewrite_verdict（maintained） | 以前 final 模式里仍出现候选复核“若需要补测”文字；新版本所有允许动作只出现在统一结尾，且正常轮允许模型选择补测或重写。本样本模型选择重写并保留局部 Uncertain（未测），未再触发权限冲突。 |
| `columbia__canong3_canonxt_sub_15__authentic`（Real/Not tampered） | Real/Not tampered；probe>trufor；5 轮 101.23s；旧 final 冲突消息#12 | **Real/Uncertain**；probe>trufor；6 轮 114.35s；protocol `normal×5,final` | round0 coverage_review/normal→rewrite_verdict；round1 coverage_review/normal→**retest trufor**（同区候选 c1/c2/c3，均非强档）；round2 local_closing/final/[]→rewrite_verdict（模型改用合法 Uncertain 并说明已测 trufor） | 新 local_closing 只给 final 重写；模型先在 normal 轮自主重测 trufor，再在 final 轮只重写，无调用冲突；候选审计记录 c1 0.691/0.531、c2 0.639/0.781、c3 0.515/0.811 及原文。 |
| `eb_gen_016_letter_style_real__original`（Fake/Not tampered） | Uncertain/Not tampered；probe>trufor；6 轮 187.13s；旧 final 冲突消息#14 | **Uncertain/Not tampered**；probe>trufor>**pim**；7 轮 398.13s（1 次格式重试/1 次截断，重试后合法）；protocol `normal×7,final` | round0 closing_gap+coverage_review/normal/[trufor,pim]→**retest trufor**；round1 local_closing+closing_gap+candidate_exclusion/normal/[pim]→**retest pim**；最终 certainty 仍为 Low 触发既有 certainty 局限（见 §6.4） | 旧版本 `local_closing` 强制 final 而 `candidate_exclusion/closing_gap` 文案仍允许补测；新版三项合并为同一反馈，先 normal 允许补测 pim，再进入最终重写；强候选 c1 0.8955/0.6545、PIM 0.6608 同区支持 True，最终以“Imagen 水印”排除（outcome=strong_not_adopted_specific_rule_hit）。 |
| `eb_gen_024_cat__original`（Fake/Not tampered） | Fake/Not tampered；probe>trufor；6 轮 154.04s；旧 final 冲突消息#12 | **Fake/Uncertain**；仅 probe；4 轮 71.39s；protocol `normal×3,final` | round0 closing_consistency+coverage_review/normal/[trufor,pim]→rewrite_verdict（maintained Fake/Uncertain）；最终 certainty 格式重写为 final | 旧版 `local_closing` final 与候选允许补测冲突（并出现 final→normal 跳转）；新版统一反馈为 normal，模型选择直接重写保持 Fake/Uncertain，之后仅做最终标签/格式重写，无调用。 |

- 旧版冲突扫描（§14.130 精确 raw-output 映射）实际发现 **5** 个“复核消息允许调用但下一轮 protocol_mode=final”的冲突轮：用户列出的 4 个 + `eb_gen_045_letter_style_outdoor__edited`（旧消息#12：closing_consistency 允许补测 pim + local_closing 设 final）。新运行同类冲突 **0**。
- 详细逐条旧/新原文、旧 protocol 序列、模型输出与候选表见 `conflict4_comparison.md` / `.json` 和 `conflict4/traces/*.json`。
- 说明：`conflict4` 首版（用 `92644d11` 工作树运行时，覆盖措辞尚未明确合法值）样本 2/1 曾出现模型把 local 写成非法字符串“未测量”、Parser 只记为 joint issue 而最终 local=None 的问题；在完整批第 6 图 Glide 早期复现后停止该批，补丁 `012ee3ea` 明确“局部未测仍写合法值 Uncertain、不能用未测量等非法值”，复测 Glide 与全部 conflict4 均不再产生非法 local 值，随后重跑完整 60 图（最终数据只来自 `012ee3ea`）。

## 4. 复核动作权限修复专项（60 图）

### 4.1 一致性与冲突

- 复核轮总数 **91**：允许补测 **88**、只能重写 **3**；模型实际补测 **14** 轮（12 个样本）、重写裁决 **77** 轮（其中 74 轮发生在允许补测轮，3 轮发生在 final-only 轮）；允许调用但被 Parser/控制器拒绝 **0**；review_permission_refusal **0**。
- 复核问题文本中残留允许调用措辞 **0**；`protocol_mode` 与权限不一致 **0**；统一结尾与权限不一致 **0**；新版“提示允许调用但下一轮 final”冲突轮 **0**。
- 唯一 `protocol_violations=1` 在 `mnw__Real__DIV2K_valid_HR__0857__q95`：属于普通 retest 轮输出未闭合/截断（5 次截断、4 次格式重试，重试后合法），不是“允许调用 vs Parser final 拒绝”的权限冲突；该样本最终 8 轮、898.56s，调用 probe>trufor>pim，最终 Uncertain/Uncertain。
- 复核类型计数（按轮内检查项）：coverage_review 74、closing_consistency 27、closing_gap 9、candidate_exclusion 5、local_closing 4；组合以单一 coverage_review 48 轮为主，另有 closing_consistency+coverage_review 21 轮、closing_gap+coverage_review 5 轮等；所有检查记录、逐轮反馈/模型输出/允许动作/实际选择均保存在 `review_action_permission_audit.json` 与 `review_permission_rounds.csv`。
- 只重写 3 轮均在 final 模式完成且无调用：
  - `autosplice__44747__authentic` round2 local_closing / final rewrite（Uncertain/Uncertain）；
  - `columbia__canonxt_kodakdcs330_sub_19__edited` round0 coverage_review 非实质 issue / final rewrite（Fake/Tampered）；
  - `columbia__canong3_canonxt_sub_15__authentic` round2 local_closing / final rewrite（Real/Uncertain）。

### 4.2 实际选择与 PIM/局部检出/FP 影响

- 允许补测 88 轮中模型选重写 74 轮（84.1%），实际补测仅 14 轮（15.9%，12 个样本）：`eb70b946`、`Firefly 150f401b`、`Midjourney 159bb8`、`MNW 0857`（2 轮 trufor+pim）、`AutoSplice 44747 authentic`、`51724 authentic`、`Columbia 04 authentic`、`Columbia 13 authentic`、`Columbia canonxt15 authentic`、`Columbia canonxt15 edited`、`eb_gen_045 edited`、`eb_gen_016 original`（2 轮 trufor+pim）；带局部工具调用的样本总数仅 17/60（旧 60/60），局部工具调用 21 次（旧 69 次）。
- 旧版 conversations 中 76 条 LAST CHECK 复核消息，旧覆盖检查 failed 仅 2/60；新版复核 91 轮中模型大量直接重写，**覆盖检查 failed 44/60**、joint_verdict_issues 47/60；`local_uncertain_without_trufor` 等实质覆盖问题在重写后仍存在，控制器按既有去重后允许结案（见 §6.4 残余问题）。
- PIM 实际调用 4 次（旧 9）：`autosplice 51724 authentic`（trufor>pim，维持 Uncertain/Uncertain）、`eb_gen_016 original`（probe>trufor>pim，维持 Uncertain/Not tampered）、`Midjourney 159bb8`（probe>trufor>pim，Fake/Uncertain；旧 Fake/Not tampered）、`MNW 0857`（probe>trufor>pim，Uncertain/Uncertain；旧 Real/Not tampered）。未见 PIM-only 局部 FP；新运行局部 FP 0/42，但这是局部测量大幅减少+局部多写 Uncertain 的结果（未编辑 local Not tampered 正确 28→3）。
- 局部检出 9/18→3/18，且新 3 个全部来自实际调用 TruFor 的 Columbia 编辑样本（04/18/canonxt19 edited，3 个强候选均采纳）；旧版中 6 个局部 T（67476e、columbia13e、columbia11e、016e、024e、081e）新运行未调用局部工具或复核后降级而丢失。14 轮补测中有 5 轮发生 verdict/local 改变（如 Columbia 04 authentic 重测后 Fake/Tampered→Real/Uncertain→最终 Real/Not tampered）。

## 5. 强候选采纳与降级审计（独立只读）

审计实现位于 `state_machine/controller.py` 的 `_build_candidate_adoption_audit` / `_candidate_audit_record` 等只读 helper，写入 trace `final_verdict.candidate_adoption_audit` 与 metadata 计数；不改变模型输入、结案、工具权限、标签（回归测试 `test_audit_fields_present_and_do_not_change_decisions` 验证）。每候选保留 candidate_id、bbox、evidence_id/per_source_evidence_id、专家来源、TruFor response/reliability、PIM response、强候选判定及规则、两局部专家同区支持、最终/相关复核前后 local/overall、引用区域与证据、解释原文片段、新证据与无新证据降级；`heuristic_note` 声明关键词/既有规则字段只作离线筛选，不判定自然结构解释是否成立。完整表见 `candidate_adoption_audit.json`、`candidate_adoption_candidates.csv`、`baseline_14_130_candidate_adoption_candidates.csv`。

| 指标 | §14.130 baseline（离线同规则重建） | §14.135 新运行 |
|---|---:|---:|
| 候选总数 / 有候选样本 | 147 / 58 | **52 / 17** |
| 强候选数 / 有强候选样本 | 17 / 16 | **5 / 5** |
| 强候选以 Tampered 采纳（候选级/样本级） | 9 (52.94%) / 8 (50.00%) | **3 (60.00%) / 3 (60.00%)** |
| 强候选未采纳（最终 Uncertain/Not tampered） | 8（8 样本） | **2（2 样本）** |
| 新强候选未采纳分类 | other_reference 2, specific_rule_hit 4, exclusion_basis_only 1, not_discussed 1 | **exclusion_basis_only 1, specific_rule_hit 1** |
| 强候选采纳（编辑/未编辑） | 6 Tampered / 3 Not tampered | **3 Tampered / 0 Not tampered** |
| 强候选未采纳（编辑/未编辑） | Tampered 3 / Not tampered 5 | **Tampered 0 / Not tampered 2** |
| 无强候选仍判 Tampered 的样本 | 5（67476e、columbia04a、016e、024e、Glide） | **0** |
| 最终 Tampered 但未引用强候选 | 5 | **0** |
| 复核后 Last Check 降级事件（无新证据） | —（无审计字段） | **2（2）** |
| 最终标签一致性门降级 | 0 | **0** |
| 候选强度复核（local_closing 非强 Tampered） | — | **1 轮：rewrite_verdict，changed 1** |
| 无新证据复核轮：维持/改变 | — | **77 轮：维持 56 / 改变 21** |

- 新运行 5 个强候选全部位于 5 个不同样本：
  - 采纳 3/3（均真实 Tampered）：`columbia__canong3_kodakdcs330_sub_04__edited` c1 [0,0,620,535] TruFor 0.989/0.923；`columbia__canong3_kodakdcs330_sub_18__edited` c1 [637,120,1000,1000] 0.986/0.954；`columbia__canonxt_kodakdcs330_sub_19__edited` c1 [454,708,766,1000] 0.988/0.981；均走 TruFor-only 路径被模型采纳为局部 Tampered（suspicious_regions 引用 bbox/evidence）。
  - 未采纳 2/2（均未编辑 truth Not tampered）：`eb_gen_016_letter_style_real__original` c1 [946,854,1000,991] TruFor 0.8955/0.6545 + PIM 0.6608 同区支持 True，模型以右下角可见 Imagen 水印排除（specific_rule_hit），最终 Uncertain/Not tampered；`genimage__Real__eb70b946...` c1 [964,0,1000,1000] TruFor 0.7732/0.8579，模型以企鹅头颈羽毛自然边缘解释（exclusion_basis_only），最终 Real/Uncertain。审计仅记录文本与规则命中，不判定解释语义是否正确（两例 truth 局部均为 Not tampered）。
- 复核后降级 2 事件（均无新证据）：
  - `eb_gen_026_bird__edited`（truth Fake/Tampered）：初始 Fake/Tampered 无局部测量 → coverage_review（normal，允许 trufor/pim）→ 模型重写 Fake/Uncertain，coverage_review 后 from_local Tampered→Uncertain，`new_evidence_added=false`；
  - `eb_gen_016_letter_style_real__edited`（truth Fake/Tampered）：初始 Fake/Tampered（TruFor 候选 c1 0.765/0.507、c2 0.786/0.432、c3 0.753/0.472 均未达强档）→ local_closing（normal，允许 pim）反馈“局部 Tampered 未达强档” → 模型重写 Uncertain/Uncertain，local_closing 后 Tampered→Uncertain，`new_evidence_added=false`；该样本旧 §14.130 为 Fake/Tampered 正确，新运行降级后双错，属于复核机制直接导致的正例丢失。
- 编辑样本对照（18 edited）：
  - 旧 §14.130：18/18 有局部候选；强候选 9 个（6 采纳为正确 T=columbia04e/11e/13e/18e/canonxt19e/081e；3 强候选未采纳=44747e/41587e/026e）；非强候选 9 个（3 个 local T 正确=67476e/016e/024e；6 个未检出=63067e/51724e/55762e/canonxt15e/045e/110e）；候选覆盖 IoU≥0.1：15/18。
  - 新 §14.135：仅 6/18 有局部候选（3 强候选全部采纳=Columbia 04/18/canonxt19 edited；3 非强候选未采纳=canonxt15e/045e/016e）；**12/18 无局部候选（因模型选择重写未调用局部工具）**；候选覆盖 IoU≥0.1：6/18；local T 3/18。即新增的 6 个局部 T 损失中，全部来自“局部工具未被调用/无候选”，而非强候选在已有测量下被自然解释；旧版 3 个“强候选被自然解释忽略”样本在新运行根本没进入局部工具路径。

## 6. 重点错例、归因与残余问题

### 6.1 重点错例简表（完整原文/热图位置见 `focus_cases.md` / `.json`）

| 样本 | 真值 | 旧 §14.130 | 新 §14.135 | 主因分类 |
|---|---|---|---|---|
| EditBench 026 original | Fake/Not tampered | Fake/Tampered（局部 FP；probe>trufor>pim） | Fake/Uncertain（仅 probe） | 新未调局部工具；PROBE 高分直接结案，coverage_review 后重写 Uncertain，旧局部 FP 消失但 local 真实 Not tampered 未命中 |
| EditBench 026 edited | Fake/Tampered | Fake/Uncertain（probe>trufor，强候选 c2 未讨论） | Fake/Uncertain（仅 probe；初始 Tampered→Uncertain 降级） | 无新证据复核后降级 + 未调局部工具；旧已漏检，新 lost 非旧正确 |
| EditBench 024 original | Fake/Not tampered | Fake/Not tampered（probe>trufor，c2 强 0.762/0.922 未纳入） | Fake/Uncertain（仅 probe；保留合法 Uncertain，不再调用 trufor） | 模型直接重写不补测；旧总体正确仍正确，局部 FP 消失但 local 未测；强候选审计无候选（新未测） |
| EditBench 024 edited | Fake/Tampered | Fake/Tampered（probe>trufor，正确） | Fake/Uncertain（仅 probe，初始/重写均 Uncertain） | 模型不调局部工具→漏检（旧 local T 丢失），无降级事件（初始即 Uncertain） |
| Columbia 04 authentic | Real/Not tampered | Fake/Tampered（旧局部 FP+总体 FP；probe>trufor） | **Real/Not tampered（修复）**（probe>trufor；round0 重测 trufor→candidate_exclusion normal rewrite） | 权限修复后重测/重写路径纠正了旧错误；候选 c1 0.666/0.607 非强，模型排除自然过渡 |
| Columbia 04 edited | Fake/Tampered | Fake/Tampered | Fake/Tampered（保持；probe>trufor；c1 强 0.989/0.923 采纳） | 强候选采纳正确；无复核 |
| Columbia 15 authentic | Real/Not tampered | Real/Not tampered | Real/Uncertain（probe>trufor；覆盖/局部结案复核后保留 Uncertain） | 统一 normal/final 路径一致；模型在 local_closing final 重写已测表述；local 精度损失（不是 FP） |
| Columbia 15 edited | Fake/Tampered | Real/Not tampered（漏检） | Real/Not tampered（probe>trufor；候选均非强→candidate_exclusion rewrite） | 无 strong 候选（TruFor 0.566/0.605 等），candidate_exclusion normal 允许 pim 但模型选择重写 → 专家/证据弱 + 模型不补测 |
| AutoSplice 41587 authentic | Real/Not tampered | Real/Not tampered | Real/Uncertain（仅 probe） | 模型不调局部工具；旧 local 正确变为 Uncertain |
| AutoSplice 41587 edited | Fake/Tampered | Real/Not tampered（旧已错；probe>trufor） | Real/Not tampered（仅 probe；coverage→closing_consistency/coverage 两次 rewrite，最后写 Not tampered 未测） | 模型跳过局部工具并在重写轮写 Not tampered（覆盖检查 failed），旧错维持；无强候选新测 |
| AutoSplice 51724 authentic | Real/Not tampered | Uncertain/Uncertain（trufor>pim） | Uncertain/Uncertain（trufor>pim；closing_gap normal retest pim） | 模型自主重测 PIM 但结论仍弃权；旧/新一致 |
| AutoSplice 51724 edited | Fake/Tampered | Fake/Not tampered（漏检；probe>trufor） | Fake/Uncertain（仅 probe；coverage 后重写） | 模型不调局部工具；旧漏检，新局部弃权 |
| AutoSplice 55762 authentic | Real/Not tampered | Real/Not tampered | Real/Uncertain（仅 probe） | 模型不调局部工具；局部正确→Uncertain |
| AutoSplice 55762 edited | Fake/Tampered | Fake/Not tampered（漏检；probe>trufor） | Fake/Uncertain（仅 probe） | 模型不调局部工具；旧漏检，新弃权 |
| AutoSplice 67476 authentic | Real/Not tampered | Fake/Uncertain（旧真图 FP；probe>trufor>pim） | Fake/Uncertain（仅 probe；coverage/closing 重写保持） | 真图 FP 仍在，但 PIM/trufor 均未调用；模型直接重写，无强候选记录 |
| AutoSplice 67476 edited | Fake/Tampered | Fake/Tampered（旧唯一 AutoSplice 局部 T；probe>trufor） | Fake/Uncertain（仅 probe） | 模型不调局部工具 → 旧正确局部 T 丢失 |
| GenImage SD15 836 | Fake/Not tampered | Fake/Tampered（旧局部 FP；probe>trufor，候选 0.776/0.650） | Fake/Uncertain（仅 probe；coverage 后重写） | 旧局部 FP 移除，但未测 local Uncertain；旧强候选解释路径消失 |
| GenImage Glide 00035 | Fake/Not tampered | Fake/Tampered（旧局部 FP；probe>trufor>pim，PIM-only .838 被误采纳） | Uncertain/Uncertain（仅 probe；closing_gap+coverage normal rewrite） | 旧局部 FP + 总体错；新总体弃权、局部 Uncertain；不调用局部工具 |
| eb_gen_016 original（冲突4） | Fake/Not tampered | Uncertain/Not tampered（probe>trufor） | Uncertain/Not tampered（probe>trufor>pim；2 轮 normal retest trufor/pim） | 模型在 normal 权限自主补测 PIM；强候选 c1 水印排除（exclusion）；总体仍弃权（旧/新一致错） |
| eb_gen_016 edited | Fake/Tampered | Fake/Tampered（正确；probe>trufor>pim） | Uncertain/Uncertain（probe>trufor；local_closing 后降级） | 复核机制导致正确局部 T 降级（无新证据），强档阈值未达（0.765/0.507） |

### 6.2 局部检出不足归因（18 编辑样本）

1. **专家能力/证据强度（实际调用时）**：新运行实际对 6 个编辑样本调用了局部工具；其中 3 个产生强候选并被模型采纳（Columbia 04/18/canonxt19，正确），3 个只有非强候选（Columbia 15 edited、045 edited、016 edited；TruFor 响应/可靠性均未达强档），模型均未采纳，构成 3/15 漏检。其余 12 个编辑样本未调用局部工具，无法在本轮直接评估专家能力；但旧 §14.130 相同样本/缓存的候选审计显示：12 个中有 3 个曾有强候选（41587、44747、026 edited，旧模型未采纳）和 9 个仅非强候选，说明专家候选在旧运行存在，但本轮未暴露给模型。
2. **模型证据采纳/调查选择**：新运行 15 个漏检中 12 个（80%）没有任何局部候选，唯一原因是模型在 probe 后选择直接结案/重写（或重写轮写 Uncertain/Not tampered），未调用局部工具；允许补测 88 轮中 74 轮选择重写。旧运行中专家已给出强候选的 41587、44747、026 edited 也因模型自然解释不采纳（旧审计 3 个编辑强候选未采纳）。因此当前最大瓶颈是模型局部调查/证据采纳策略，而非专家在已调用条件下完全不能定位。
3. **控制器限制/复核机制**：权限冲突修复有效（旧 5 个 final 冲突轮→新 0、0 拒绝、0 文案/协议/结尾不一致）；但统一反馈的 normal 权限允许 rewrite 后，控制器在重写仍留 `local_uncertain_without_trufor`/`local_manipulation_without_trufor` 时按既有 LAST CHECK 去重允许结案（新覆盖 failed 44/60、joint issues 47/60，旧 2/60、3/60），且不会强制模型补测（符合“不强制专家”要求但造成大量未测/弃权）；local_closing 复核还直接造成 016 edited 的 Tampered→Uncertain 无新证据降级（旧正确→新错）。最终标签一致性门独立运行，新运行 0 次降级、0 verdict_validation_non_pass，未静默改标签。
4. **专家误报**：新运行局部 FP 0/42 不是专家/模型判别力提升的直接证明：60 图中只有 17 图调用局部工具，未编辑 42 图 39 图局部 Uncertain；旧 4 个局部 FP（026 original、Glide、SD15、Columbia 04 authentic）新均未产生局部 Tampered，其中 Columbia 04 authentic 因重测+重写改对，其余因未调用局部工具/直接重写改为 Uncertain。强候选未采纳 2 例均为未编辑样本（水印/自然边缘），未造成新局部 FP；旧版曾将非强/中档热区误采纳为 4 个 FP。

### 6.3 对提示精简/SFT 的启示（仅记录，不实施）

- 权限统一解决“提示允许调用但 Parser final 拒绝”的一致性冲突，但把“是否补测”完全交给模型后，Base 模型系统性选择低成本 rewrite（84% 允许轮），导致局部测量覆盖从 60/60 降至 17/60、both 36→5。后续提示精简/反馈设计需要：对不可由文字修复的实质覆盖缺口（未测局部且工具仍可调用）明确“直接结案需说明不补测理由/或仍受覆盖缺陷约束”，或提供可控的强约束开关；同时保留统一动作收尾与不强制 PIM 原则。
- SFT 需要监督“何时必须补测、如何把强候选与同区证据写入结论、何时可合理排除水印/自然结构”，重点配对：旧强候选被自然解释忽略（41587/44747/026e）、强候选正确采纳（Columbia）、非强候选不误报（026 original/Glide/SD15）、以及无新证据降级（016e）。独立 synthesis 与 SFT 本轮未开展。

### 6.4 本轮残余问题

- 统一反馈 normal 下模型可重复选择 rewrite 并保留实质覆盖缺陷；LAST CHECK 既有去重使其不再追问，最终 `coverage_check.status=failed` 44/60、`joint_verdict_issues` 47/60（含 `local_uncertain_without_trufor`、`local_manipulation_without_trufor`、`certainty` 等）。这是需要后续版本决定“是否硬拒绝/二次反馈/计入同步指标”的主要问题。
- 中间版本曾暴露 Parser/最终门对非法 `local_manipulation` 字符串（如“未测量”）只记 joint issue 并把最终 local 置 None；已用反馈措辞明确合法值并在最终 60 图避免（最终 records 无非法 local/null），但 codes 层面的强校验仍未新增（本轮保持原 Parser/最终门行为）。
- `certainty_check` 在最终 016 original 中出现 `not_corrected`（模型 raw certainty 仍 Low、controller 存 final certainty=None；因轮次/最终门路径未成功纠正），3/60 样本有 `certainty` joint issue；属既有 certainty 检查/轮次交互问题，未改阈值或规则。
- 单样本 `MNW 0857` 因 5 次截断/4 次格式重试/1 次协议违规耗时 898.6s；整体截断 11（旧 4）、格式重试 13（旧 7），但 format exhausted 仍 0，全部最终合法。
- 历史 200 图路径风险、独立 synthesis/SFT/200 图评测均未开展（沿用 KNOWN_ISSUES 原编号）。

## 7. 回归测试、产物与合入建议

- 定向测试：`tests/test_deep_review_protocol_14135.py` 10 项（仅重写 final、无调用提示；单独证据复核可补测；状态修正+候选复核合并；多复核合并反馈；专家用尽 final；预算不足/final validation pending final；final 轮拒绝调用；normal/final 格式重试继承；审计分类/无新证据降级；审计不改变决策）。最终全量 `pytest -q` 结果见 `plan.md` §14.135 与本分支提交记录（运行后记录）。
- 产物目录：`sft_data/deep_review_protocol_14135_20261214/`
  - `run_config.json`、`samples_{60,batch1,batch2,conflict4}.json`、`README.md`
  - `conflict4/`（records/records.jsonl/failures/traces/run_meta）、`conflict4.log`
  - `batch1/`、`batch2/`（各 30 records/traces/run_meta，failures=[]）、`batch{1,2}.log`
  - `analysis/`：`report.md`、`conclusion.md`、`summary.json`、`per_image.{json,csv}`、`changes.{json,csv,md}`、`review_permission_audit.{json,md}`、`review_permission_rounds.csv`、`candidate_adoption_audit.{json,md}`、`candidate_adoption_candidates.csv`、`baseline_14_130_candidate_adoption_candidates.csv`、`focus_cases.{json,md}`、`edited_sample_diagnostics.json`、`conflict4_comparison.{json,md}`
  - 分析/渲染脚本：`scripts/analyze_conflict4_14135.py`、`analyze_14_135.py`、`render_14_135_reports.py`、`render_report_14_135.py`；运行脚本 `scripts/run_deep_review_protocol_14135.py`
- **合入建议：不建议当前直接合入 main。** 复核动作权限的工程冲突已修复（旧 5 个冲突轮→0，提示/协议/结尾/拒绝检查全一致，只读审计可用且不改变决策），但完整 60 图回归出现显著行为与效果回退：总体 53→48、局部 T 9→3、both 36→5、bbox IoU .354→.164、coverage failed 2→44，说明放开 rewrite 后 Base 模型大量跳过局部测量并保留未解决覆盖缺陷；该回退超过可接受的“仅为权限整理”的范围。建议先在本实验分支保留结果与审计，下一步在同一匿名/配置下调整统一反馈与直接结案约束（或 SFT/提示精简后）再重跑 60 图评估；确认不牺牲局部检出/覆盖后再考虑合入 main。本轮未合并 main。
