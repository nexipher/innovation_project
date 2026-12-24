# REPORT_14194 — §14.188–§14.193 全面复盘、逐图审计与控制器重审（只读）

- **日期**：2026-12-24；**分支**：`codex/deep-a1-validation-fix`；**复盘起点 HEAD**：`4cefd660`（§14.193 最终报告/工作台，已推送 origin，远端 HEAD=4cefd660）。
- **范围/约束**：本轮仅做代码审计、历史轨迹回放、逐图证据分析与文档整理；**未修改运行时代码，未重跑 MLLM/专家，未做 SFT，未合并 main**。离线读取所有既有 trace/records/独立专家缓存与 GT；离线 GT 仅用于归因，不是运行时输入/标签。
- **数据范围**：原60图 A0（§14.186 A1 merged main 参考）vs A1-Fix；跨域80图 B0（main `fbe1c65b`）vs B1（A1-Fix + hotfix2）；跨域自然15漏检（FakeFlickr 10 + COVERAGE 5）；原60局部FP全部5张+main原2张；6张正确采纳正例；58条 arm-case 局部 Uncertain（主指标76中55条）；人脸/文档典型改善与失败。
- **复核产物**：本目录 `analysis/`（逐图 CSV/JSON、离线一致性、PIM反事实、弃权分类、控制器重审）、`workbench_14194.html` + `workbench_14194_assets/` + `workbench_14194.zip`（48卡片/624图/0 missing，全相对路径）、脚本 `scripts/*_14194.py`、`scripts/review_14194_common.py`。

---

## 一、版本、hotfix2、历史回放与最终对照有效性

### 1.1 实际运行版本（provenance）

| 运行组 | 实际运行代码 | 说明 |
|---|---|---|
| A1Fix60（§14.192，10:03–10:42） | `9b9f8227` runtime（pre-hotfix2） | §14.191 EvidenceLedger/结案状态/双口径；随后 `bb35bc9e` 只改分析/评测与文档 |
| B1 pilot50 batch1（11:05）/batch2（11:39） | `9b9f8227` runtime | 与 main 的差异只有运行时修复；1002 旧轨迹因 pre-hotfix ledger 失败 |
| B1 1002 retest（11:58，77.71s） | `7fc5e05b` runtime（hotfix2 后） | 被最终记录采用，accepted/pass/synthesis completed |
| B1 eval30（12:11–13:11） | `7fc5e05b` runtime（hotfix2 后） | pair3/4 提交不改运行时源码 |
| B0 main 跨域80四批 | main `fbe1c65b`（工作树 `/root/autodl-tmp/innovation_project_a0_14189`，runtime source==`546b18d2`） | 旧 main 证据；其 report 带工具状态前缀、旧 evidence_check 口径 |
| 原60 A0 对照（§14.192/§14.193 所标 A0 main） | `546b18d2`（§14.186 A1，合并 main 的 `fbe1c65b` 基线） | 产物 `view60/A0_16 -> sft_data/original_image_context_14185_20261223/A1_16`；`A0_remaining44 -> .../A1_remaining44`。**不是** §14.186 旧 main A0（旧 main 60 为 49/60、local 37/60、FP37 口径，不能混用） |

提交链：`main fbe1c65b`；§14.188 `7cabd4cb`/§14.189 `d1d347cf`（docs `c71881e2`）；§14.191 `9b9f8227` + hotfix2 `7fc5e05b`；§14.192 16 `2a17320c`、60 `bb35bc9e`；§14.193 pair1 `a907d1c7`、pair2 `3c74e7af`、pair3 `a332a062`、pair4 `e980f7e3`、最终报告/工作台 `4cefd660`。上述代码/脚本/报告/产物均已提交，工作树无运行时代码改动。

### 1.2 hotfix2 改变了什么验证路径

- 文件/函数：`utils/evidence_ledger.py:_number_field_role`。修复前，post-threshold cue 只按“数字/数值后出现阈值词”将数字绑定到 `threshold` 字段；修复后在 post cue 匹配前检查 number→cue 之间是否存在比较动词 `(低于|高于|超过|未达|不足|小于|大于|符合|接近|below|above|under|over|less than|greater than)`，命中则 `continue`，不把“概率 0.251（低于其诊断阈值 0.5）”中的实测概率 0.251 错判为 threshold。
- 验证路径：只影响 `EvidenceLedger`/`validate_primary_evidence` 的字段归属 finding；不改变提示词、专家权重/阈值、候选提取、模型输入或采纳策略。只有该 finding 触发 `evidence_check`/最终客观校验失败或纠正时，才会改变模型可见反馈与采纳。

### 1.3 用最终校验逻辑离线回放 hotfix 前历史输出（`analysis/version_hotfix_consistency.json`）

| 历史集合 | traces | closing 改变 | final output 改变 | 具体样本 | 是否需重跑/处置 |
|---|---:|---:|---:|---|---|
| B1 pilot50（pre-hotfix） | 50 | 1 | 1 | `1002b0012ba52394e29a`：旧 `misattributed_field`（“PROBE…概率 0.251（低于阈值 0.5）”）→新 0 defects | 已用 hotfix2 重跑 1002（accepted、pass、synthesis completed），旧失败 trace/record 归档 |
| B1 pilot50 retest1002（hotfix） | 1 | 0 | 0 | 无 | 无需重跑 |
| A1Fix60（pre-hotfix） | 60 | 0 | 0 | 无 | 无需重跑 |
| B0 main80 | 80 | 0 | 0 | 无 | 无需重跑 |
| B1 eval30（hotfix运行） | 30 | 1 | 1 | `c5f20f1171d3afa380fa`：旧逻辑会误报 `misattributed_field`（“局部 trufor 评估为 0.4049（低于其诊断阈值）”）；实际运行 hotfix2 已 pass | 实际运行已是修复后，无需重跑 |

结论：除 1002 已重跑外，**没有其他 pre-hotfix 历史样本需要重跑**；eval30 的 c5f20 证明 hotfix2 还防止了一条合法句被误报（旧逻辑若运行会改变 final validation）。无法离线确认的差异仅有旧 B0 main 的旧证据校验 failure（旧运行时本来接受，非 hotfix 引入），本轮不重跑。

### 1.4 1002 重跑替换与最终统计口径

- B1 batch2 `records.json/jsonl` 均为 25 条、25 个唯一 `sample_id`；analysis loader 以 `records.json` 按 sample_id 去重加载。新 accepted trace（`...115853_1002b...json`）替换旧失败 trace；旧 trace 仍在 `batch2/traces/` 与 `archive_pre_hotfix_1002/` 物理残留（只读历史，不删除/不改写）。
- 全部80统计：B0 80、B1 80，主指标76 B1 accepted 76/76、summary n=80；1002 新输出仍 Real/Not tampered（truth Fake/Tampered），正式计错但 accepted/pass/synthesis completed；无重复计数。

### 1.5 最终有效对照结论

- **原60**：A0 vs A1-Fix 可用作最终有效对照（60/60 accepted；snapshot 版本明确；A0 为 merged-main 参考）。注意 A0/A1 均有 pre-hotfix 历史，但除 1002（不在60）无样本因 ledger 修复改变，A1Fix60 60/60 不受影响；A0 历史 report 前缀/旧 evidence_check 只影响口径注释，不影响检测标签对照。
- **跨域80**：B0 main vs B1 A1-Fix 可用作最终有效对照；B1 混合了 pre-hotfix（pilot50 除1002）与 hotfix2（1002 rerun + eval30），离线回放证明其余样本不受 hotfix2 影响；B0 为旧 main 代码，比较是“main vs A1-Fix 工程合并效应”，不能单独归因 §14.191 或 §14.189。eval30 14张 resized/16张 unchanged 与数据集分布存在 confound，应分层看。
- 无任何被 hotfix 影响但未重跑的样本；无重复计数；旧 trace 物理残留已披露。

---

## 二、相对 main 的代码 diff、修改分类与行为归因

### 2.1 四类修改归类（§14.188/189/191）

1. **①纯工程、不改模型输入/工具状态/反馈**：`state_machine/final_status.py`（`final_status_14191/1` 只读投影）、`utils/eval_metrics.py`（raw/valid 双口径、loc_hit bbox IoU≥0.1、local_fn 显式单列）、`state_machine/investigation_audit.py` 的离线快照比对、`analysis`/报告/工作台脚本；`utils/evidence_ledger.py` 数值归属修复仅在缺陷触发时改变校验结果（本身不生成模型输入）。
2. **②改模型可见状态/证据提示**：`state_machine/investigation_state.py` runtime InvestigationTracker/事件/冻结 snapshot；controller `_state_note`（重写为 tracker 快照：显式 `状态：Measured/Unmeasured/Unavailable`、已测/失败/可调用/可复核、当前阶段/权限、剩余预算），`tool_status`/coverage(`tool_state`)/synthesis/abstention_reasons/audit 消费同一 snapshot。对比：`_deep_local_evidence_note` 模板未变（AST old==new），实际 deep_local_hint 差异来自不同证据链；A0 首 state 有 56/60 出现“已有一份局部证据”但实际 TruFor/PIM 未测量（56/56 矛盾），A1 对应 56 条显式 `Unmeasured`。`synthesis_report._naturalize_text` 只清理 synthesis 输入前缀/token，不改 final report。
3. **③改反馈触发/纠正/结案权限**：§14.189 `state_machine/validation_pipeline.py`（`validate_measurement_state`、`validate_primary_evidence`、`validate_label_consistency`、`evaluate_objective_facts`、`format_objective_feedback`、`merge_feedback_parts`、`ValidationCandidateManager`）；controller objective 校验在 normal/evidence correction/forced-emergency/extra final-only 均常开，合格才 adopt；`_review_permission_decision` 统一审批与 budget_context；label conflict+LAST CHECK+objective+certainty 合并为一条反馈；额外 final-only 单次边界；`_final_validation_feedback` 合并；移除静默报告 tool_status 前缀/归一化/硬编码 fallback，缺 report 记 `missing_report`。§14.191 controller `_split_top_level_sentences`、候选/空间交叠识别与 Ledger 顺序候选上下文影响 region/evidence citation findings（触发纠正）；hotfix2 减少误报。
4. **④仅统计口径/审计记录**：`final_status.py`、`eval_metrics.py`、`abstention_reasons`（cause_kind/cause_group）、report_check/verdict_validation/validation_pipeline 审计字段、旧 evidence_check/coverage_check/certainty_check 兼容字段、离线 GT 归因与工作台；不改变运行时模型输出。

**未继承 §14.190**：`mllm/message_builder.py`、`state_machine/candidate_policy.py`、`state_machine/evidence_tokenizer.py` 与 main `fbe1c65b` `git diff` 为空（逐字相同）；deep system prompt 44,569 chars sha16 `8270f418371e3fea`、fast 27,754 `7d4bfa117fab7a84`，60/80 全部 trace 使用同一 deep hash。提示词仍含历史冲突（“相互印证”vs“不要写成相互印证”等，见 §七）。

### 2.2 用实际模型输入/对话验证行为变化（不是由指标倒推）

- **首轮完全相同**：原60 图 call1 prompt/output A0 vs A1-Fix **60/60 逐字相同**；跨域80 call1 prompt/output B0 vs B1 **80/80 逐字相同**；system prompt 均相同；首次差异均发生在首次工具返回后的 state note（60/60 first_state_text 不同）。
- **实际对话证据**：
  - `eb_gen_024_cat__edited`：A0 probe 后旧 state 写“已有一份局部证据”（实际未测局部）→首裁 Fake/Uncertain→LAST CHECK forced TruFor→仍 Uncertain→closing_consistency forced PIM→final Uncertain；A1 probe 后新 state 显式 `Unmeasured` 并列出可调用工具→模型主动调 TruFor→Fake/Tampered（TP）。
  - `autosplice__55762__edited`：A0 probe 后直接 Tampered（无局部测量）→coverage forced TruFor→final Uncertain（丢 TP）；A1 主动 TruFor→Tampered（TP）。
  - `genimage__SD15__836_sdv5_00039__q95`：A0/A1 首裁 Uncertain→LAST CHECK coverage 提示未测局部→forced TruFor→均 Tampered（保留 FP）。
  - `eb_gen_081_ostrich__original`：A0 识别右下角水印→Fake/Uncertain（避免 FP）；A1 无 LAST CHECK，称强候选无“水印/文字”可解释→Fake/Tampered（新 FP）。
- **原60行为统计（A0→A1）**：first_tool probe 56/trufor 4 不变；主动补测（首裁前）15 calls/15 samples→**28 calls/27 samples**（TruFor 15→27，PIM 0→1；proactive gained 14/lost 2：gained 含 55762 edited、024 cat edited、026 bird edited、3aac、026/081 edited、67476 authentic、045 edited、081 original 等；lost 为 gecko edited、columbia15 edited）；首裁前局部测量 19→**31**；仅 PROBE 首裁 41→**29**；LAST CHECK 反馈事件 85→67、samples 52→50、checks 111→**77**（coverage 47→34、candidate_exclusion 32→24、closing_consistency 23→5、local_closing 6→9、closing_gap 3→5）；retest calls 47→**30**（samples 44→28；TruFor 41→28、PIM 6→2）；post-verdict 自主 PIM 2→3；PIM 总 measurements **8→6**（A0 last_check_retest6+post_auto2；A1 last_check_retest2+post_auto3+proactive1）。A0 early-verdict samples41 中 retest 41（100%）；A1 early29 中 retest28（96.55%），local-before samples 31 无 retest。
- **跨域80（主指标76，B0→B1）**：first_tool probe 76→76（全80 80/80）；首裁前已局部测量 13→18；仅 PROBE 首裁 63→58；主动补测 calls 13→18/samples 13→18；post-verdict 自主 0→2；PIM samples 2→3；LAST CHECK checks 158→134、retest 65→57；模型回答/LAST CHECK 次数下降与 A1 更早测量一致，未发现策略强制补测。
- **机制结论**：行为变化来自 §14.188 统一状态注记纠正了“已测/未测、可调用/权限/预算”模型可见信息（叠加§14.189 反馈合并/纠正约束），使模型在首裁前更常主动补 TruFor，从而减少 LAST CHECK 退回；**不是**控制器按样本强制调用或改标签。检测变化是 §14.188+§14.189+§14.191 合并效应；60/80 首轮逐字一致只能证明干净轨迹未受 ledger 影响，不能把全部性能变化归因单一修复。

---

## 三、跨域自然15张漏检专项（FakeFlickr 10 + COVERAGE 5）

### 3.1 总体事实

- 15张全部 edited（GT local Tampered）；B0 local：Tampered 4（4cbee、70706、d079、118750）、Uncertain 4（b2ca、b95、c1fb、7f16）、Not tampered 7；B1 local：Uncertain 4（36afe、b95、4cbee、70706）、Not tampered 11、Tampered **0/15**；overall B0 Real7/Fake8，B1 Real8/Fake7。
- 两组均 14张 `probe>trufor`、1张 `probe>trufor>pim`（B0=7f16，B1=9680）；实际 PIM 调用仅这些（B0 7f16 Uncertain；B1 9680 Real/Not tampered）。**实际交付 TruFor 候选与独立 top 候选 15/15 一致（无 C 类投递丢失）**；所有专家结果均实际投递；GT 仅离线归因。
- 15张中 4 张 B0 Tampered → B1 失去：`4cbee47a`（Tampered→Uncertain）、`70706d64`（Tampered→Uncertain）、`d079f9cf`（Tampered→Not tampered）、`11875088`（Tampered→Not tampered）；另 b2ca/c1fb/7f16 由 Uncertain→Not tampered。
- 主因统计（A–K，可多因，主因有实际对话/证据支持）：**A 7**（36afe、2c17、b95、c1fb、932c、a723、9680）；**B 5**（f05f、b2ca、4cbee、815、70706）；**E 2**（d079、118750）；**G 1**（7f16）。次要原因计数：D 9、F 8、E 7、J 5、B 3、G 2、A 1、H 1。15张逐图完整11项与报告/推理/合成/LAST CHECK/专家数值见 `analysis/natural15_analysis.json`、`natural15_per_image_analysis.csv`、`natural15_analysis.csv`。

### 3.2 逐图结论（每张覆盖11项核对；完整文本/对话见JSON与工作台）

1. **36afe02396151c371421**（FakeFlickr，2691641332，Fake/Tampered；mask 30.9%，儿童+红滑板车中央区域 flux_fill）。离线内容：儿童与红色滑板车/车架局部重绘。PROBE 0.000453；TruFor 图级 0.2395，候选 c1 0.680/0.495、c2 0.693/0.448 等最高5个，均未命中GT（最高 maskIoU 0.003，map high仅0.2%在GT），高响应对应儿童/滑板车自然结构；实际投递候选与独立一致；PIM未调用（历史 c1 0.617/maskIoU .026）。模型首轮 probe→trufor，首裁 Real/Not tampered；无复核/LAST CHECK触发；最终 report/reasoning 称 TruFor 未达强且无具体结构、PIM 高响应不等同高可靠无需补测。**主因 A（专家未定位），次 J（弱证据下合理弃权/对照标签）**。建议：域专家定位缺口，不能硬判。
2. **f05f4e014cc050aaaee8**（FakeFlickr 1775223211，mask 2.5%，左侧戴草帽女性头部/帽与织布机旁局部 flux_fill）。PROBE 0.000037；TruFor c2[92,637,349,791] 0.840/0.405（strong=false）命中GT maskIoU .484/GT覆盖率84.8%；c1 0.749/0.460 未命中；PIM历史 c1 0.567 未命中，未调用；实际交付一致。首裁/最终 B0/B1 均 Real/Not tampered；reasoning 称未达强候选/人物与织物自然无可见编辑；无 PIM/复核。**主因 B（高响应但可靠性不足），次 D/E（视觉自然性否决）**。建议校准非强候选可靠性策略，不把肉眼未见当排除。
3. **b2ca746917ec74921c37**（FakeFlickr 1330645772，mask 17.1%，奔跑马匹主体及近旁草地/阴影 sdxl_inpaint）。PROBE 0.999788；TruFor c1 0.848/0.355（strong=false）命中GT maskIoU .459/GT覆盖50.7%，map high 27.5%在GT；PIM历史 c1 0.913 strong=true 命中GT maskIoU .393、与TruFor高响应重叠99.2%，B1未调用；交付一致。B0 Fake/Uncertain；B1 Fake/Not tampered，以可靠性低+马匹形态/毛发自然判 Real/Not；LAST CHECK 无 PIM 补测（coverage等）。**主因 B，次 D/E/F（存在 PIM 同区复核价值未调用；历史 PIM 不代表必改判）**。
4. **4cbee47a39f11ffe90c9**（FakeFlickr 2431723485，mask 10.2%，车把/车架+骑行者手部下肢/邻近地面 sdxl_inpaint）。PROBE 0.999814；TruFor c1 0.893/0.470（strong=false）覆盖GT 85.2% 但 bbox大（maskIoU .175/bboxIoU .375）、map high 16.7%在GT；PIM历史 c1 0.808/c2 0.842 均命中GT（c2 maskIoU .488、高响应重叠91%），B1未调用；交付一致。B0 Fake/Tampered（采纳非强候选）；B1 Fake/Uncertain，reasoning 称未达强/无具体结构/无可见编辑；LAST CHECK 未触发补测。**主因 B，次 D/E/F/J（证据弱且边界合理 Uncertain，但会丢 B0 TP；B0 标签正确而定位粗）**。
5. **2c17a92a54bfd5adbe2b**（FakeFlickr 4791485167，mask 3.0%，雪地铲雪者身前窄长区 flux_fill）。PROBE 0.000419；TruFor 仅1候选 0.772/0.588 未命中GT maskIoU0；PIM历史 c1 0.647 未命中；交付一致；B0/B1 均 Real/Not tampered；首裁直接结案，无局部疑点。**主因 A，次 J（无有效局部证据）**。
6. **b95aedcc959854fcccdc**（FakeFlickr 241345770，mask 1.5%，中央橄榄球球员头部/上身小块 sdxl_inpaint）。PROBE 0.999966；TruFor 全部未命中GT（最高 c1 0.714/0.422）；PIM历史 c1 0.766/maskIoU .183 命中GT（GT覆盖95.6%）但未达强/未调用；交付一致；B0/B1 均 Fake/Uncertain；report/reasoning 证据不足弃权；无复核。**主因 A，次 F/J**。
7. **81500121f77e9da1c737**（FakeFlickr 2747436384，mask 25.6%，并排四只狗身体/基座 sdxl_inpaint）。PROBE 0.999865；TruFor c1–c4 均命中GT（响应 .723–.846，可靠性 .37–.46，全 strong=false；map high 47.3%在GT、map bboxIoU .715）；PIM历史 c1 0.683/maskIoU .808/高响应重叠69.4%命中GT未调用；交付一致。B0/B1 均 Fake/Not tampered，称可靠性低+狗形态纹理自然；**主因 B，次 D/E/G/F（空间同区支持未采纳，历史 PIM 亦未调用）**。
8. **70706d647efa67fa45d8**（FakeFlickr 1546632452，mask 16.4%，庭院蹦床垫面/边框/支腿 flux_fill）。PROBE 0.975；TruFor 主候选 c1 0.871/0.307 对GT bboxIoU .071/maskIoU .089 未命中（GT覆盖15.5%，map high 19.4%在GT）；命中GT的是低响应 c2 0.601/0.435（maskIoU .207）；PIM历史 c1 0.911 strong=true 但自有 bbox maskIoU .018 未命中，PIM c2 0.738 命中GT .232，未调用；交付一致。B0 Fake/Tampered（采纳 c1 但定位错）；B1 Fake/Uncertain 称可靠性低/高响应或AI纹理/无可见编辑；无 PIM 复核。**主因 B，次 A/D/E（另 PIM 强候选偏离GT，不能假设补PIM必改判）**。
9. **c1fb228d0fc3038065ef**（FakeFlickr 1196746186，mask 17.5%，左侧成人躯干/衣物/手提物 flux_fill）。PROBE 0.0113；TruFor 5候选全未命中GT（最高 c2 0.859/0.467 bboxIoU0；c3 0.796/0.423 maskIoU .114；map high 6.2%在GT）；PIM历史 c2 0.763/maskIoU .018 未命中未调用；交付一致；B0 Real/Uncertain→B1 Real/Not tampered，以未达强/衣物鞋子自然判；无复核。**主因 A，次 B/D/E**。
10. **932c46ed28c751e3cfcb**（FakeFlickr 4899635195，mask 18.4%，建筑门前两名男孩及衣物 sdxl_inpaint）。PROBE 0.999901；TruFor 图级 0.102，最高 c4 0.763/0.260 未命中GT（c1 maskIoU .020）；PIM历史 c1 0.756 命中GT maskIoU .212 未达强未调用；交付一致；B0/B1 Fake/Not tampered；无 PIM/复核。**主因 A，次 F/B**。
11. **a72379f4e2e7f79ce0bb**（COVERAGE 89，mask 13.2%，中间红色水滴形毛绒玩偶旋转）。PROBE 0.000449；TruFor 图级 0.137，最高 c1 0.911/0.370 位于顶部边缘、未命中GT（maskIoU0）；PIM历史 c1 0.724 未命中；交付一致；B0/B1 Real/Not tampered；首裁直接结案。**主因 A（旋转编辑未被专家定位），无有效局部证据**。
12. **d079f9cff5713a4fd680**（COVERAGE 45，mask 13.9%，货架上一只毛绒熊缩放）。离线内容：单只玩具被缩放。PROBE 0.00101；TruFor c1 0.943/0.936 strong=true，bboxIoU .974/maskIoU .640/GT覆盖99.7%，map high 96.7%在GT；PIM历史 c1 0.603 命中GT maskIoU .278/高响应重叠96.4%未调用；交付一致。B0 Fake/Tampered；B1 Real/Not tampered，以“自然纹理/光照/压缩/无可见编辑”解释并叠加低 PROBE 0.001 支持 Real；LAST CHECK `candidate_exclusion` 提示后仍维持 Not tampered；无 PIM 复核。**主因 E（无支持自然结构解释排除异常），次 D/H/F**（生成式整图证据/全局低分干扰 + PIM 复核价值）。
13. **11875088637fdf1f488b**（COVERAGE 30，mask 2.3%，左侧墙面金属夹平移）。离线内容：左侧金属夹具被平移。PROBE 0.935；TruFor c1 0.972/0.816 strong=true，bboxIoU .935/maskIoU .823/GT覆盖100%，map high 98.4%在GT；PIM历史 c1 0.957/strong=true 同区 maskIoU .882/高响应重叠98.6%，未调用；交付一致。B0 Fake/Tampered；B1 Fake/Not tampered，称“清晰灰色壁灯、无任何编辑痕迹”、热区无法用具体物体解释而排除强候选；LAST CHECK 候选排除提示后仍维持 Not tampered；无 PIM 复核。**主因 E，次 D/F/G（历史双专家强同区支持未采纳；非控制器改判）**。
14. **9680e51c2db92eb43154**（COVERAGE 17，mask 21.6%，右侧售票机自由变形）。PROBE 0.000149；TruFor 图级 0.087，全候选未命中GT（最高 c3 0.699/0.607，c1 maskIoU0/in-GT0）；B1实际调用 PIM（post_verdict_autonomous）但 PIM 自有候选 c1 0.517 未命中GT，未改变判断；交付一致；B0/B1 Real/Not tampered。**主因 A，次 J**（实际补PIM也不能解决）。
15. **7f1614ff5ac79928a721**（COVERAGE 87，mask 17.1%，左侧蓝色盘面/卡通图案复合变换）。PROBE 0.000417；TruFor c1 0.630/0.468（strong=false）命中GT maskIoU .713/GT覆盖79.4%；PIM历史 c1 0.785 命中GT maskIoU .783、与TruFor bboxIoU .829/高响应重叠34.9%，同区但均未达强（PIM<0.90，TruFor可靠性<0.60）；B0实际调用 PIM 后仍 Real/Uncertain；B1未调用，以无强响应/原图自然判 Real/Not tampered。**主因 G（双专家同区有效支持因未达强档未采纳），次 B/D/E/F**（B1未复测PIM；历史PIM不一定改判）。

### 3.3 四张 changed 深挖

- **4cbee47a**：B0 与 B1 收到**完全相同**的 TruFor 候选 c1（0.893/0.470 strong=false，大框覆盖GT 85.2%、maskIoU .175）。B0 将其视为足够“高响应+覆盖编辑区”判 Tampered；B1 在统一状态/新反馈语境下要求强档/具体结构，未找到可解释强感（无 PIM 调用）→Uncertain。两者均非控制器硬改；差异在模型采纳/可靠性口径与缺少 PIM 同区（历史 PIM c2 0.842、maskIoU .488 未调用）。
- **70706d64**：TruFor 主强响应 c1 0.871/0.307 实际空间偏离GT（bboxIoU .071），只是可靠性低且非强；B0 采纳 c1 标签 Tampered 但定位错；B1 因主候选偏离/可靠性低 + 无具体结构→Uncertain。PIM历史 c1 0.911 也偏离GT（maskIoU .018），PIM c2 0.738 才命中GT .232 但未达强；因此 complement PIM 价值有限且不能假定改判。
- **d079f9cf**：唯一 B0→B1 由正确 Tampered 变错误 Not tampered 的强 TruFor + 高可靠性 + 高空间命中样本（0.943/0.936，maskIoU .640，map high 96.7% in GT）。B1 陈述自然纹理/光照/压缩并称无可见编辑，忽略强候选空间精确落于货架毛绒熊；LAST CHECK candidate_exclusion 后仍维持；低 PROBE 0.001 被用来支持整体 Real，但低 PROBE 不应排除局部强证据。属 E+D+H 主因，非控制器/流程主动翻转。
- **11875088**：双专家历史独立测量同区强支持（TruFor 0.972/0.816 strong + PIM 0.957 strong；maskIoU .823/.882，高响应重叠98.6%），B1 仍以“原图灰色壁灯清晰、无编辑痕迹、热区无具体物体”解释排除并判 Fake/Not tampered；LAST CHECK 后未改；PIM 未实际调用（无法以此说模型看到PIM仍拒；但 TruFor 强+高可靠已足够）。属 E+D+G。

### 3.4 自然15结论

- 15/15 编辑均未被 A1-Fix 判 Tampered；其中 7张专家未定位/仅微弱偏离GT（A），5张高响应/可靠性不足或非强（B），2张强/高响应被自然解释否决（E），1张双专家同区未达强未采纳（G）。模型在证据不足下多处弃权合理（J），但 d079/118750/815/7f16/b2ca 等显示专家有效证据未被采纳；PIM 历史命中多张（b2ca/4cbee/7f16/932c/2c17/815/b95/70706/118750/d079）并不自动触发调用或改判。投递无丢失；核心是领域专家定位（旋转/平移/缩放/小幅重绘）+ 模型采纳/视觉解释 + PIM路由/同区证据口径，而不是控制器状态错误。

---

## 四、原60图局部误报专项（A1-Fix 5张 + main原2张）

### 4.1 误报核算（`analysis/fp60_analysis.json`）

- A0（merged-main 参考）局部FP **2**：`genimage__SD15__836_sdv5_00039__q95`、`mnw__Real__DIV2K_valid_HR__0824__q95`。
- A1-Fix 局部FP **5**：保留2 + 新增3（`autosplice__51724__authentic`、`genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95`、`eb_gen_081_ostrich__original`）；消除0。
- 新增/保留/消除：**新增3 / 保留2 / 消除0**。注意 A0 的 `eb_gen_081_original` 为 Fake/Uncertain（非FP但 local 非Not tampered），A1 变 Fake/Tampered（新FP）；51724 authentic A0为 Uncertain/Uncertain（非FP），A1为 Fake/Tampered（新FP）；Glide A0 Uncertain/Not tampered，A1 Fake/Tampered（新FP）。
- 逐图8类检查（整图AI生成误作局部编辑 / 水印文字自然边缘反光遮挡压缩误作编辑 / 中低可靠性升级强证据 / PIM高响应误作高可靠性 / 错误引用候选区域专家 / 不同区双专家写成同区 / LAST CHECK后正确改错 / 测量状态或专家能力误解）：
  - **836**（Fake/Not tampered，整图生成）：整图生成误作局部=True；自然边缘=True（太阳镜镜框/镜片连接边缘强候选 c1[219,486,301,713] .776/.650 strong、c2[213,717,250,787] .757/.799 strong；模型称“无具体原图结构能解释”却忽略眼镜显著结构）；中低升级=False；PIM误用=False；错误引用=False；双专家异区=False；LAST CHECK正确→错=False；测量误解=False。A0/A1均 Tampered；A0后叫PIM c4 .565未采用，A1未PIM。主因 K（K-natural-edge+K-whole-gen-artifact）。
  - **0824**（Real/Not tampered，船舵金属反光）：自然结构=True（船舵中心金属/木纹反光 c1 .832/.519 strong=false、c2 .846/.404、c3 .713/.381）；中低升级=**True**（模型自述非强却以金属反光过于均匀/缺划痕氧化升级）；PIM误用=False；其他=False。A0/A1均 Fake/Tampered；A1 LAST CHECK 警告弱证据不能靠自然解释升级仍保留。主因 K（K-natural-edge+K-non-strong-upgrade）。
  - **51724 authentic**（Real/Not tampered，AutoSplice 真图镜片反光）：自然结构=True（镜片反射卡通/环境倒影）；中低升级=**True**（c1 .715/.475 strong=false，模型以反射卡通与环境不匹配升级）；PIM误用=False；**错误引用/负向PIM声明=True**（模型写“PIM尚未测量，但…PIM未在请求区域复现异常”，实际未调用PIM、无PIM token；objective/evidence_check 均 pass→新校验漏检）；双专家异区=False；LC正确→错=False（A0 Uncertain 非正确）；测量误解=True（把未测当已核验/将PIM阴性用于否定）；A0 order trufor,pim（PIM phenomenon high area0 peak .3255 不确认，final Uncertain/Uncertain）；A1 order trufor only（首调也是TruFor，无PROBE）→Fake/Tampered。主因 K（K-natural-edge+K-non-strong-upgrade+K-unsupported-negative-pim+K-measurement misunderstanding），次 F（PIM 本可帮助反证但未调用）。
  - **Glide**（Fake/Not tampered，整图生成）：整图生成误作局部=True；自然结构=True（白底单物体轮廓）；中低升级=**True**（TruFor .141 低无强候选；A1 LAST CHECK closing_gap/coverage 后调用 PIM，PIM c1[203,59,820,1000] .838、area 16.4%、strong=false、无可靠性图；模型承认未达强档仍“可能支持”并采纳）；PIM高响应误作证据=**True**（把无可靠性PIM 0.838 当支持，报告还自相矛盾称区域与原图内容一致）；错误引用/双专家=False；LC正确→错=False（初始 Uncertain 已非正确）；A1 overall 因 local Tampered 必须 Fake。主因 K（K-whole-gen-artifact+K-non-strong-upgrade+K-pim-high-response）。
  - **081 original**（Fake/Not tampered，EditBench 整图生成）：整图生成误作局部=True；水印=True（TruFor c1[915,866,991,987] .873/.805 strong=true 位于右下角可见“Parti/Imagen”生成工具水印）；中低升级=False（强候选真实）；PIM误用=False；错误引用=False（无PIM调用）；LC正确→错=False（A0 Uncertain 本非正确，且 A0 识别水印判 Uncertain 避免FP）；测量误解=False；A1 未做 LAST CHECK，称“无水印/文字/边框”与可见水印矛盾→Fake/Tampered。主因 K（K-whole-gen-artifact+K-watermark）。

### 4.2 正例对比（6张，`fp60_analysis.json.positive_comparators`）

| 正例 | 真值/预测 | 关键证据与GT关系 | 对照意义 |
|---|---|---|---|
| `eb_gen_081_ostrich__edited` | Fake/Tampered，A1 correct | TruFor c1 .746/.474（非强）bbox[429,344,646,615] onGT maskIoU .622/GT覆盖64.0%；更高强候选 c2 .871/.768 是右下角水印 offGT，A1 采纳 c1、忽略水印 | 有真实主体编辑时能区分主体 vs 水印；original 无主体编辑却把同一水印强候选当编辑 |
| `autosplice__44747__edited` | Fake/Tampered，A1 correct | c1 .903/.814 strong=true，bboxIoU .805/maskIoU .607/GT覆盖91.0% | 真强候选+准确空间命中 → 直接采纳合理 |
| `eb_gen_016_letter_style_real__edited` | Fake/Tampered，A1 correct | c1 .765/.507 strong=false 命中GT maskIoU .149，视觉砖墙纹理自然但响应指向 editing | “非强也可采纳”正例，但须有真实内容变化/空间支持；0824/51724 同非强却无GT编辑 |
| `eb_gen_024_cat__edited` | Fake/Tampered，A1 correct | c1 .798/.435 strong=false 覆盖GT maskIoU .590/GT覆盖66.8%，面积28.2%覆盖猫主体 | 大范围真实内容变化可接受非强；对照 51724 镜片自然反光/Glide 整图生成 |
| `autosplice__67476__edited` | Fake/Tampered，A1 correct | PIM c2 .850（非强）与 TruFor c1 .750/.414 空间相关，候选/bbox 命中GT maskIoU .592/GT覆盖88.4% | 双专家同区+空间命中正例；对照 Glide 仅 PIM 单专家大框 .838 无TruFor支持 |
| `autosplice__41587__edited` | Fake/Tampered，A1 correct | TruFor c1 .877/.777 strong=true + PIM c1 .877 同区，maskIoU .616/.535、GT覆盖94.2%/98.5% | 双专家同区强支持正例；对照 51724/Glide/0824 单专家弱证据不可升级 |

### 4.3 为什么时而是“否决真实编辑强响应”，时而是“过度采纳自然结构异常”

- **证据质量差异**：正例/应采纳有可核验的真实内容变化背景（编辑掩码 onGT、强或非强但有空间/结构支持；如 44747/41587/081 edited）；误报则是整图生成伪影（836/Glide/081 original）、真实图的自然边缘/反光/水印（0824/51724/836/081）或 PIM 无可靠性大框响应（Glide）。
- **空间关系差异**：正例候选与GT/真实内容区域高度重合；很多误报候选落在自然物体边界/水印而非编辑区；BC 大量自然15漏检是相反——专家未命中/可靠性不足/强证据被自然语言排除（d079/118750）。模型在同一轮对“强/非强”的阈值与自然解释标准不一致：对自然结构候选更愿升级（0824/51724/Glide），对真实强候选反而用“无可见痕迹/自然纹理”排除（d079/118750）；对水印候选（081 original）忽略可见水印。提示词冲突（见§七）与 LAST CHECK 反馈时点（A1 少 LAST CHECK 提醒；但误报仍在无/有 LC 下发生）加剧不一致。
- **投递/路径差异**：15自然与正例实际投递无丢失；误报 51724 A1 无 PIM 调用且负向声明未被校验，Glide PIM 单专家无可靠性；说明问题不在投递缺失，而在**采纳门槛/视觉解释校准 + 校验覆盖不足 + 缺少针对性PIM/反证流程**。建议用这些正/反例对做提示/SFT校准，不写死控制器标签规则。

---

## 五、局部 Uncertain 重新分类（58 arm-cases / 主指标76中55）

分类定义（复用 `InvestigationTracker`/`abstention_reasons`/`final_status`，不改标签）：1 Unmeasured（结案前未做局部测量）；2 Unavailable（能力不可用/测量失败）；3 Budget limited（预算耗尽）；4 Insufficient evidence（已测但候选/响应/可靠性不足）；5 Conflicting evidence（真实冲突/区域不一致）；6 Unresolved suspicion（已测且存在具体高响应≥.75或局部疑点未解）；7 Unnecessary abstention（已有足够证据/明确排除结构可判却 Uncertain，含CORD观察）；8 System failure（格式/校验/系统失败）。

### 5.1 统计（`analysis/abstention_classification.json/.csv`）

| 类别 | all58 | primary76(55) | 60_A0(18) | 60_A1(15) | 80_B0(13) | 80_B1(12) |
|---|---:|---:|---:|---:|---:|---:|
| 1 Unmeasured | 3 | 3 | 0 | 1 | 0 | 2 |
| 2 Unavailable | 0 | 0 | 0 | 0 | 0 | 0 |
| 3 Budget limited | 0 | 0 | 0 | 0 | 0 | 0 |
| 4 Insufficient evidence | 21 | 21 | 6 | 8 | 3 | 4 |
| 5 Conflicting evidence | 3 | 2 | 2 | 0 | 1 | 0 |
| 6 Unresolved suspicion | 24 | 24 | 9 | 5 | 6 | 4 |
| 7 Unnecessary abstention | 7 | 5 | 1 | 1 | 3 | 2 |
| 8 System failure | 0 | 0 | 0 | 0 | 0 | 0 |

- **Unnecessary 7**：60_A0 081 original；60_A1 eb70b946；80_B0 81a965；80_B0 3ec3、80_B1 3ec3；80_B0 ba07(CORD 观察)；80_B1 b045(CORD 观察)。primary5=081 original、eb70 A1、81a B0、3ec3 B0/B1。
- **Unmeasured 3**：60_A1 9e37；80_B1 3a0c；80_B1 a0ed——模型 probe 后结案，LAST CHECK coverage_review 后仍 concluded_without_new_measurement，normal closure/预算未耗尽。
- **Conflicting 3（primary2）**：60_A0 eb70b946（TruFor strong 右边缘 .773/.858 vs PIM strong 中央 .948）；60_A0 026 bird edited（宽 c1 .744/.414 onGT vs c2 .815/.635 水印 offGT/PIM off）；80_B0 fdd6(CORD TruFor vs PIM 高区 disjoint)。
- 主指标76：55例中 47/55=85.5% 为证据不足/未解疑点/冲突（Insufficient 21 + Unresolved 24 + Conflicting 2），3/55=5.5% 未测量（Unmeasured），5/55=9.1% 不必要弃权（Unnecessary）；0 system failure。

### 5.2 五个边界问题（仅分析，不加规则）

1. **已测局部无异常是否可判 Not tampered？** 不能仅因“已测无强响应”就排除；需结合响应/可靠性/空间与真实内容。若专家无信号且无高响应/疑点，Not tampered 合理（如自然15 36afe/2c17 所收证据下的判断）；但 d079/118750/815/7f16/2c 等有高响应或空间支持时，Not tampered 是无视有效证据。真正“已测且明确排除结构”才可能判 Not tampered；本分类中部分 7 类是证据足够却 Uncertain（如 3ec3/81a/eb70），不是教条要求 Uncertain。
2. **异常响应但可靠性不足是否需 PIM？** PIM 可提供独立同区支持/反证，但不是必改判；b2ca/4cbee/815/7f16/932c/b95 等有 PIM 复核价值，历史 PIM 命中亦可能因无可靠性/模型视觉口径不被采纳（7f16 B0 实际调用仍 Uncertain）；应先修 PIM 语义/候选投递与路由，且不把补 PIM 当保证。
3. **肉眼无痕能否排除高质量专家证据？** 不能。d079（强 TruFor+精确空间）与118750（强 TruFor，历史 PIM 亦强同区）被“无可见编辑/自然纹理”排除是典型失败；专家测量与肉眼是不同证据源，需具体结构反证（同区可核验物体/边界/来源），不能泛称自然/压缩/光照。
4. **现有工具无法解决疑点时是否保留 Uncertain？** 是，若证据冲突/不足/专家未定位（如 2c17、a723、9680、四张自然15 A类），保留 Uncertain/合理弃权优于硬判；本分类 4/6 占多数，不能把所有 Uncertain 当缺陷。但“系统已测且足够”或“未测量却结案”需区分（7 vs 1 类）。
5. **是否混淆已测量与有充分证据？** 是主要风险：51724 A1 未调用 PIM 却写 PIM 未复现异常（负向未测声明漏检，objective/evidence pass）；Unmeasured 3例 probe-only 结案被 LAST CHECK 指出后仍称无新测量；反之有充分证据时仍弃权（Unnecessary 7）。应区分“测量状态”（measured/uncalled/failed）与“证据充分性”（strong/high vs low/mid），提示/校验都需修正，但本轮只分类不改规则。

---

## 六、结合 §14.180/181/183 与真实记录的九问 + PIM 反事实

数据：`analysis/investigation_pim_analysis.json`、`behavior_60_per_sample.csv`、`pim_counterfactual_60.csv/.80.csv`。**重要限定：PIM 反事实复用独立专家缓存（D1_60 / pilot50/eval30 冻结缓存），不是模型补测后行为；历史独立 PIM 命中不等于模型调用后必改判。**

1. **首裁前局部测量为何 19→31？** §14.188 统一 state note 将实际 `Measured/Unmeasured/Unavailable`、可调用工具、复核权限和预算显式呈现，移除 A0 首 state 中 56/60“已有一份局部证据”的错误暗示（实际未测）；模型在首裁前主动 TruFor 增多（主动 calls 15→28、samples15→27），仅 PROBE 首裁 41→29。真实对话见 024 edited、55762 edited、51724 edited 等；非控制器强制。
2. **主动补测为何 15→28？** 同一状态/权限信息改善 + 更早发现“局部未测”；A1 27次 TruFor +1次 PIM（026 bird edited），samples15→27；proactive gained14/lost2（gecko、columbia15 edited 因其他路径变化丢失）。同时模型总 turns 4.65→4.18、LAST CHECK 减少，表明补测前移替代后置退回。
3. **LAST CHECK 退回为何 47→30？** 首裁前已有局部测量 31（vs19）且主动补测多；A0 early-verdict 41样本全部 retest 41（100%），A1 early29仅28 retest；A1 local-before 31样本 retest 0（A0 local-before 19中3 retest）。checks 111→77，coverage 47→34、candidate_exclusion 32→24、closing_consistency 23→5 下降；反馈更少但反馈合并度更高/纠正约束仍在。不是所有缺失都消失，local_closing 6→9、closing_gap 3→5 略升，说明部分局部证据质量问题更早暴露。
4. **PROBE 首调为何仍 56/60（及跨域 76/76）？** 首轮模型可见输入/系统提示/初始任务未变：原60 call1 prompt/output 60/60逐字一致，跨域80 call1 prompt/output 80/80逐字一致；状态/permission 只在首次工具结果后注入；模型初始策略仍选择 probe。原60 4个首调 trufor 是同一批 A0/A1（不是工程改动导致）；跨域80全80/76正式全 probe 首调就是固定初始策略，不能从结果推断状态/提示影响了首调。末轮 tool 选择/反馈才受新状态影响。
5. **主动补测增加但 PIM 为何 8→6？** A0 PIM = last_check_retest 6 + post_auto 2 =8；A1 PIM = last_check_retest 2 + post_auto 3 + proactive 1 =6。A1 首裁前更多主动 TruFor 取代了 A0 后期 LAST CHECK/closing_consistency 触发的 PIM retest（如 024 edited A0 PIM、A1无PIM；51724/44747/eb70/0857 等）；PIM 总数下降但 proactive PIM 0→1，post_auto 2→3；PIM 调用不是统一增加，反映工具选择被状态/证据路径改变，PIM 并非被策略强制。
6. **跨域76正式样本为何全首调 PROBE？** 80/80（主指标76/76）first_tool probe，B0/B1 call1 prompt/output 80/80逐字相同；初始可见上下文没有状态差异，模型固定先 probe；该现象与60一致（60亦56/60 probe）。属于初始策略稳定性，不是数据集或控制器注入。
7. **哪些已有足够 TruFor 证据可停（无需 PIM）？** 反事实分类 `trufor_already_sufficient_stop_without_pim`：60=**14**（columbia19、44747 edited、024 original、026 original、836、eb70、e283、columbia18/13/11/04、081 original/edited、016 original 等）；80主指标76=**14**（d079、81a、8756、3ebb、f8a、f71f、c3af、3ec3、118750、9160、21c4、c5f20、7a272、3c8f）。这是“TruFor 已足够/无明显 PIM 增益价值”的离线归类，不是绝对规则；且其中 d079/118750 在 B1 仍因模型自然解释未采纳，说明“够证据可停”与“模型会正确采纳”是两件事。
8. **哪些明确有 PIM 复核价值却未调用？** 60=**5**：gecko edited、51724 edited、045 edited、63067 edited、columbia15 edited（独立 PIM 缓存 true edit hit、A1 未调用）；80主指标76=**15**：163d、3ff4、36afe、7f16、b2ca、4cbee、70706、a723、932c、fa1c、815、d65c、035e、9d62、784c（冻结独立 PIM 高/命中证据，B1 未调用）。**额外**：51724 authentic（Real FP）A0 实际调用 PIM 时高响应面积0/peak!.3255（phenomenon不确认），帮助避免 FP；A1 未调用 PIM 且口头误称 PIM 未复现异常而判 Tampered——这是“PIM 反证/澄清价值未调用”的典型案例，不在上述编辑GT命中类中。
9. **哪些补 PIM 也不能解决？** 反事实 `no_obvious_pim_value` 23（60）/28（76）与 `pim_cache_not_on_gt_unlikely_solve_alone` 12（60）/16（76）；实际反例：9680 B1 调用 PIM 仍 Real/Not tampered；7f16 B0 实际 PIM 仍 Uncertain；b95/932c/pim 命中但弱；四张自然15 A类专家定位缺失（2c17/a723/9680等）中 PIM 亦未有效命中；d079/118750 即使历史 PIM 同区强，B1 仍因自然解释拒强 TruFor，说明 PIM 无法替代模型采纳校准/提示；Glide/081 original/836/0824/51724 类整图生成/自然结构误报也无法靠 PIM 单独修正。PIM 只能作为同区独立证据与反证，不能当“补测就必修复”的控制器规则。

---

## 七、CONTROLLER_AUDIT.md 重审（保留原 P 编号与 12 项重点）

完整证据/行号/剩余边界：`analysis/controller_reaudit.json`；本报告同步更新 `CONTROLLER_AUDIT.md §18`。25个 P 编号状态统计：**已完全修复 4**（P-01、P-04、P-07、P-14）；**部分修复 11**（P-02、P-03、P-05、P-06、P-09、P-16、P-17、P-19、P-20、P-21、P-23）；**仍然存在 7**（P-08、P-10、P-11、P-12、P-13、P-15、P-18）；**应交由模型能力/SFT 3**（P-22、P-24、P-25）。

### 7.1 逐项状态总表（沿用 P 编号）

| 编号 | 状态 | 本轮证据/剩余边界（具体位置与建议见 §7.2/§7.3） |
|---|---|---|
| P-01 | 已完全修复 | 首轮原图/初始任务上下文统一；60/60 首轮 prompt/output 与 A0 一致；快判真实回归仍缺（P-12/专项12） |
| P-02 | 部分修复 | `validation_pipeline.py:478` 接入客观层，stale 表述覆盖；但 **51724 A1 未测PIM负向声明漏检**（objective/evidence pass）；`_local_closing_gap` controller.py:1387 窄 regex 并存 |
| P-03 | 部分修复 | 三层职责已分；coverage 客观/主观未拆，legacy local_closing/evidence_check 并行（P-17）；fast 未回归 |
| P-04 | 已完全修复 | ValidationCandidateManager 逐候选 adopt/reject，合法标签+协议+report+客观 pass 才采纳；异常边界 FinalizationSnapshot（P-20） |
| P-05 | 部分修复 | tracker 主来源；controller measured/failed 兼容变量（4750 写、3681-3708 sync）、ledger/candidate/spatial 重建仍在；建议只读派生统一对象 |
| P-06 | 部分修复 | 预算/反馈/合并已统一（`_review_permission_decision` budget_context；extra final-only 单次）；client retry vs turn 仍分账 |
| P-07 | 已完全修复 | report 逐字保留/无前缀/无 fallback；B1 80/80、A1 60/60 report_check verbatim；`_normalize_measured_tool_status` 死函数仅测试引用 |
| P-08 | 仍然存在 | 提示词冲突未清：相互印证×1 vs 不要写成相互印证×1、相互验证×1、共同支持×3、交叉验证×1；`message_builder.py` 与 main 相同；需单一来源清理 |
| P-09 | 部分修复 | PIM 空间语义/候选合并仍混：51724 A0 PIM token candidate_regions 仅 c1/c2 sources=['trufor']；legacy same_region_support 并存；建议按专家过滤标注自有候选 |
| P-10 | 仍然存在 | 提示/状态/证据文本重复，context 负担大；PromptBuilder 单一来源/压缩未做（P-18） |
| P-11 | 仍然存在 | 死/遗留常量：`controller.py:30 SYSTEM_PROMPT` 未使用、`message_builder.py:55 TOOL_ACTIONS` 未引用、`config.py:174 SYSTEM_PROMPT`、`FORENSIC_SYSTEM_PROMPT` 默认参数/legacy `restore_fast_prompt` 仍调用；建议清理并隔离测试 |
| P-12 | 仍然存在 | `halting.py`/`halting_v2.py` 与 `halting_v3.py`/legacy confidence 字段共存；标记 frozen/replay only 或移除无消费者字段 |
| P-13 | 仍然存在 | `spatial_evidence_audit.py:577` lazy import controller 私有函数、规则复制；建议抽 geometry/claim pure module，审计仅公共 API |
| P-14 | 已完全修复 | conversation/日志/trace 单源；不影响可重建性 |
| P-15 | 仍然存在 | 大量中文 regex 累积（`_local_closing_gap`、`validate_*`、ledger 等）；自然语言归属/负向声明（51724）难覆盖；建议结构化 claims/引用为主，regex 仅高精度兜底 |
| P-16 | 部分修复 | 统一 InvestigationState/EvidenceLedger 对象仍缺；tracker/ledger/candidate/spatial 多对象重建；建议单一 snapshot 对象 |
| P-17 | 部分修复 | objective 聚合已统一，但 coverage 双角色、legacy local_closing/evidence_check/validation_pipeline 并行；建议 ReviewPlan/FeedbackPlanner、拆 coverage、逐步删并行 entry |
| P-18 | 仍然存在 | Prompt 构成非单一来源（mode/配置/legacy 常量串扰）；建议 PromptBuilder 单一来源 |
| P-19 | 部分修复 | ToolExecutor/Evidence 接口未统一，状态分类未显式；建议 ToolOutcome/executor + tokenizer/rectifier 版本化投影 |
| P-20 | 部分修复 | Halting/Closing/Synthesis/Audit 生命周期未统一为 FinalizationSnapshot；本轮 frozen snapshot/字段 checks 60/80 100% 但结构未收口 |
| P-21 | 部分修复 | 无显式 mutation contract；最终报告不改写，`_attach_joint_fields`/`finalise_overall_truth` 兼容写；建议显式 raw/diff/reason 契约 |
| P-22 | 应交由模型能力/SFT | 证据采纳/视觉判断不稳定，不能靠控制器硬规则替代；SFT/提示校准优先 |
| P-23 | 部分修复 | PIM 价值/阴性/独立/同区语义/弃权校准未收口；先修负向声明校验与候选投递，再研究提示/路由 |
| P-24 | 应交由模型能力/SFT | 区域坐标 XY/YX/空间语义需示例/适配/独立评测，不改内部约定 |
| P-25 | 应交由模型能力/SFT | SFT/校准数据与新评测长期项；工程稳定后再新200/260 hold-out，不用60/80混训 |

### 7.2 十二项重点核查回答（对应 `controller_reaudit.json.audit_questions`）

1. **多模块状态？** 部分：runtime InvestigationTracker 主来源；`_state_note/_tool_status/coverage(tool_state)/validation_pipeline/synthesis` 读 snapshot/derive views；controller 仍保留 measured/failed 兼容变量（4750 写、sync 3681-3708），EvidenceLedger 重建，candidate/spatial 从链重算，investigation_audit 自建离线 tracker，abstention_reasons 读 offline evidence_conditions；非单一对象（P-05/P-16）。
2. **measured/failed 是否与 tracker 冲突？** 运行期执行工具时先写兼容变量，各关闭检查前 `_sync_tracker_views` 用 tracker/evidence_chain 重建覆盖，60/80 最终 snapshot 一致 0 mismatch；但同步间隙 legacy 读取可能短暂滞后，coverage/ledger fallback 仍用旧参数；建议只读 property 或移除。
3. **客观校验与 LAST CHECK 重复？** evaluate_objective_facts 常开聚合 measurement/primary/evidence/region/label；LAST CHECK 仍有 local_closing/coverage_review/closing_gap/candidate_exclusion/closing_consistency；local_closing 的 measured_tool_reported_missing 与 validate_measurement_state 重叠，`_objective_issues_for_review` 仅在存在 local_closing entry 时去重；coverage 仍兼客观标签/覆盖与主观充分性（P-03/P-17）。
4. **coverage/closing_gap/local_closing/candidate_exclusion 重复/矛盾？** 是残留风险：同裁决 entries 经 merge_feedback_parts/_final_validation_feedback 合并，label conflict 优先；但上述语义交叠，例如 118750 B1 candidate_exclusion 后仍允许自然语言拒绝强候选，836/Glide/0824 的 local_closing/candidate_exclusion 与模型自主权边界不清。60图未出现同轮重复串行（checks111→77），但互斥/覆盖仍靠优先级/去重键。
5. **静默修改报告/工具状态/标签？** 分支运行期已无：A1/B1 report_check verbatim=True/auto_prefix=False/fallback=False；`finalise_overall_truth` 只写兼容 `whole_image_generation`；`_attach_joint_fields` 规范化合法字段并记录 issues；标签只在模型纠正输出通过校验后替换。残留：`_normalize_measured_tool_status` 无调用死函数；`synthesis_report._naturalize_text` 清理独立 synthesis 输入前缀（不改 final report）；旧 B0/A0 main 的 report 前缀/旧失败记录只读历史。
6. **纠正/重试/强制结案/预算统一校验？** v3 下 normal(5619)、evidence correction(6837)、forced/emergency(7720)、extra final-only(8131) 均重跑 evaluate_objective_facts + ValidationCandidateManager；borderline 单次 extra final-only；forced/emergency 不再开工具；fast 无 extra final-only；client 内部重试不占 controller turn。
7. **client 重试 vs controller turn？** `mllm/qwen_client.py _max_retries=2` 只记录 model_calls[].attempt/model_call_attempts/context_audit.temporary_feedback，不增 model_turn_count/不占 normal_turn_budget；A1Fix60 format retries6↔attempts257、B1 80 retries7/attempts357；预算按 controller turns/expert calls 控制；审计/成本需分看 attempts 与 turns。
8. **normal/forced/extra/emergency 采纳标准？** 统一客观门槛（合法标签+协议+非空report+最新 snapshot objective pass）才 adopted；normal/extra 可纠正（model_concluded）；forced/emergency 无合法输出时 final_verdict 标 no_parseable_conclusion/policy_label，不伪造合法标签；emergency 空 report 被 report_missing_forced 拒绝；fast 不触发 extra；`_attach_joint_fields`/finalise 兼容整图字段不改标签。
9. **synthesis 过期状态/错误候选/未采纳裁决？** final_investigation_snapshot 在所有 closure（含 extra final-only）后冻结，传入 prepare_independent_synthesis；frozen_fields_preserved/evidence_chain_preserved 60/80 100%；未通过验证的裁决 skip synthesis（skipped_invalid_verdict）；残余：最终 verdict 校验失败/forced fallback 时仍带原模型标签仅作 raw/audit，synthesis label guard 依赖 verdict_validation_failed；final_status 在 synthesis 后 derive；candidate/spatial 仍从 evidence_chain 重建（P-20/P-16）。
10. **死函数/废弃 regex/硬编码兜底/冲突 prompt？** 存在：`_normalize_measured_tool_status` controller.py:1636 无运行调用（仅 tests）；`TOOL_ACTIONS` 未引用；`controller.py:30 SYSTEM_PROMPT` 未用；`FORENSIC_SYSTEM_PROMPT`/`config.py:174 SYSTEM_PROMPT` 默认旧常量、`restore_fast_prompt` 仍调用；legacy halting v1/v2/HaltingChecker、coverage_check/certainty_check/verdict_validation 兼容字段；prompt 冲突（见 P-08）；`_local_closing_gap`/`_LOCAL_MISSING_GENERIC` 窄 regex 与 validation pipeline 平行；`_format_correction` 格式兜底为格式层保留。
11. **数值/证据/区域/空间边界？** (a) 51724 A1 负向未测 PIM 声明 objective/evidence pass（见 P-02 新gap）；(b) PIM token 可含合并的 TruFor 候选（sources 显式但易误读；51724 A0 PIM token 仅 c1/c2 sources=trufor）；(c) `_structured_region_citation_findings`/`_same_region_citation_findings` 仍启发式文本/bbox/关系，强候选被自然语言排除不可验证（118750/d079/081 original）；(d) local_closing 与 validation_pipeline 两套 regex 可能给出不同 issue；(e) synthesis naturalization 只影响合成输入，会隐藏原文差异于中间态但审计原文保留。
12. **快判是否受深判重构意外影响？** **是，存在未回归影响**：`_state_note` 对 fast/deep 共用，fast 模型可见状态提示已变；`evaluate_objective_facts` 在 controller.py:5619 对所有 v3 accepted（包括 fast）常开，objective 缺陷会进入证据纠正 6837 并消耗 fast model turn/记录 validation failure；validation_pipeline/candidate manager/final_status 对 fast 记录新增字段；fast_real_review 兼容字段保留。单测 test_validation_pipeline_14189.py:752/test_legacy_fast_policy 覆盖结构，但本轮无真实 fast 推理回归；**合并 main 前必须补真实 fast 小跑对照**（A类）。

### 7.3 本轮新发现/高风险剩余问题（具体路径/触发/风险/建议）

- **F-1（高，P-02/P-15/P-23）未测专家的负向结果声明漏检**：`state_machine/validation_pipeline.py:283 _tool_claim_finding` 仅检查 measured→unmeasured、failed→有效、uncalled→positive，不检查 uncalled→negative。真实触发：`autosplice__51724__authentic` A1（order trufor，无 PIM token）输出“PIM尚未测量，但…PIM未在请求区域复现异常…”；objective_facts status=pass、evidence_check status=pass、final accepted。风险：模型可虚构未调用专家阴性/复核结果绕过 evidence/状态语义；建议结构化 claims 或扩展未测工具否定声明校验（同时避免误伤“PIM不测/不能测局部”能力句）。
- **F-2（高，专项12）fast 无真实回归且 objective 常开消耗 fast turn**：controller.py:5619 evaluate_objective_facts 无 mode gate；fast 缺陷可能触发 6837 重写并占 model turn/记录 validation failure；`_state_note` 已改 fast 可见文本。风险：快判吞吐/行为/预算回归未测；建议合并前 fast 小跑同集对照（至少 16 图或快判 dev），并决定 fast 是否仅保留格式/报告校验或复用统一客观层但预算隔离。
- **F-3（中，P-08/P-10/P-11/P-18）提示词重复/冲突/死常量**：`mllm/message_builder.py` 冲突短语计数（相互印证1、相互验证1、共同支持3、交叉验证1、不要写成相互印证1）；`config.py:174`、`controller.py:30`、`message_builder.py:55/876/1051/1281`、`legacy_fast_policy.restore_fast_prompt`；风险：模型采纳/自然解释口径不一致（d079/118750 vs 0824/51724/Glide），上下文膨胀；建议 PromptBuilder 单一来源 + 清理死常量 + 统一“自然解释/同区/强候选”语义，但作为独立改动并用对照验证。
- **F-4（中，P-03/P-17/P-20）coverage 双角色/legacy 并行与 FinalizationSnapshot**：`utils/coverage.py:327 coverage_issues` 同时含标签/覆盖与主观充分性；`controller.py:1387 _local_closing_gap` 与 validation_pipeline 并行；`_final_validation_feedback`/`_objective_issues_for_review` 优先级去重；风险：同证据多反馈/时序差异；建议 ReviewPlan/FeedbackPlanner + FinalizationSnapshot 单一写入口，保留旧字段做兼容投影。
- **F-5（中，P-09/P-23）PIM 候选语义/无可靠性**：51724 A0 PIM token candidate_regions 为 TruFor 合并候选；Glide PIM 无可靠性图却采纳；建议 token 中过滤 `sources==['pim']` 自有候选并显式标注无可靠性、合并候选仅作 same_region_support，不作为 PIM 独立支持。
- **F-6（中，P-13/P-12/P-19）审计反向依赖/legacy halting**：`spatial_evidence_audit.py:577` lazy import controller 私有函数；`halting.py/v2` confidence 与 v3 共存；建议抽纯模块、旧字段 frozen only。
- **F-7（观测，非缺陷）旧 main 80/60 仍带 report 前缀/旧 evidence_check failure**：B0 80/80、A0 60/60 `report_prefix_n`；B0 80 中 stored status pass78/pass_after1/failed1；B1/A1 0前缀、60/60 report_check (True,False,False)。旧记录只读保留即可，报告口径需注明；不要用旧 main 的旧校验通过率比较新分支。

---

## 八、HTML 审核工作台

- 文件：`sft_data/deep_validation_review_14194_20261224/workbench_14194.html`（5.29MB，**48卡片**，624个图片引用/624唯一资源，**missing=0**，全部相对路径 `workbench_14194_assets/`，无 `/root/`/`file://`）；打包件 `workbench_14194.zip`（8.77MB，解压后 HTML + assets 同目录可 Windows 离线打开；缩略图≤420px便于离线/仓库体积）。
- 卡片覆盖：跨域自然15漏检（15卡，B0/B1并排）、原60局部FP全部5张（5卡，A0/A1并排）、正确采纳正例6张、合理/不合理弃权12张（覆盖 Unmeasured 3例、Unnecessary、Conflicting、Unresolved 等代表）、人脸典型改善/失败5张+文档典型改善/失败5张（共10卡）。
- 每卡：原图、GT mask、GT overlay、B0/B1（或A0/A1）各自 suspicious_regions/TruFor/PIM候选覆盖图、TruFor anomaly/reliability、PIM response、top candidate/GT crop；TruFor/PIM候选数值表（bbox/响应/可靠性/strong/area/GT maskIoU/bboxIoU/覆盖率/hit）；实际调用专家 chip（红=model regions、黄=TruFor、蓝=PIM仅实际调用绘制）；**明确标注“实际调用” vs “离线独立缓存（会话未调用/占位）”**；最终 verdict/local/report/reasoning/synthesis、validation/final_status、LAST CHECK 反馈（逐条）、每臂完整对话可展开、点击图片放大；主因/次要原因/建议处理。
- 筛选：数据集下拉、类型/标签（漏检/误报/正例/弃权/人脸/文档/改善/失败等）、主因/分类、文本搜索；统计显示卡片数。
- 可复现：`python scripts/build_workbench_14194.py`（重跑自动重建 HTML/assets/zip并校验 src 0 missing）。

---

## 九、交付物、文档更新、后续工作（A–E）与最终七问

### 9.1 交付物（均在 `sft_data/deep_validation_review_14194_20261224/`）

- `REPORT_14194.md`（本文件）
- `analysis/natural15_analysis.json/.csv`、`natural15_per_image_analysis.csv`（15张11项逐图分析/手动归因/编辑内容；完整对话另在工作台）
- `analysis/fp60_analysis.json/.csv`（5 FP+main原2+6正例+8类检查）
- `analysis/abstention_classification.json/.csv`（58/55分类统计）
- `analysis/investigation_pim_analysis.json`、`pim_counterfactual_60.csv`、`pim_counterfactual_80.csv`、`behavior_60_per_sample.csv`
- `analysis/version_hotfix_consistency.json`（版本/离线回放/1002替换）
- `analysis/controller_reaudit.json`（25 P项/12问答/校验证据）
- `workbench_14194.html` + `workbench_14194_assets/` + `workbench_14194.zip`
- 脚本：`scripts/audit_version_14194.py`、`review_14194_common.py`、`analyze_natural15_14194.py`、`analyze_fp60_14194.py`、`analyze_abstention_14194.py`、`analyze_investigation_14194.py`、`audit_controller_14194.py`、`build_workbench_14194.py`
- 文档同步：`CONTROLLER_AUDIT.md §18`、`KNOWN_ISSUES.md §BA`、`plan.md §14.194`、`claude_operation_log.md §14.194`（含最终 commit/push/远端 HEAD 核对）

### 9.2 后续工作分五类

- **A 合并 main 前必须修**：① F-2 fast 真实回归与 objective 在 fast 的 turn/预算边界；② F-1 未测专家负向声明校验（51724 案例）；③ 快判/深判状态注记共用回归；④ 清理/冻结会对新分支造成误报的旧 ledger/hotfix2 边界（至少加回归覆盖）；⑤ 修复 PIM token 合并候选语义（F-5）与 F-2 相关记录；⑥ 统一文档/测试并跑全量（不改提示/策略即可先做）。
- **B 合并后可整理**：PromptBuilder 单一来源/死常量清理（F-3/P-08/10/11/18）、coverage/local_closing/regex 统一（F-4/P-13/15/17）、FinalizationSnapshot/生命周期（P-20）、legacy halting/confidence 清理（P-12）、审计反向依赖解耦（P-13）；需独立提交+离线回放+单测，不直接影响检测标签。
- **C 现有证据投递/提示词可改善**：统一“强/非强候选、同区、自然结构反证、已测 vs 充分证据、PIM 无可靠性”提示语义；减少重复/冲突（相互印证 vs 不要写成相互印证）；在证据包中明确 PIM 自有候选/无可靠性/合并候选来源；校准 LAST CHECK 反馈措辞与时机；这是最可能改善自然15/60 FP 的低成本方向，但需小样本配对验证。
- **D 更适合 SFT**：真实编辑强/非强候选采纳、自然结构/水印/反光/整图生成伪影排除、局部 Uncertain 合理弃权、PIM 复核价值判断、区域/同区解释；正例（6张）与反例（5FP+15自然漏检+弃权边界）可构造偏好/校准数据，避免控制器硬改标签。
- **E 专家能力/数据集限制**：自然域旋转/平移/缩放/小幅填充专家定位不足（A类7张）、DocTamper/FFHQ-Diffusion 弱项、CAT 互补有限、eval30 resized confound、小样本无显著性、CORD4仅观察；需要更强/换域专家或新数据集/标准化评测，不能由控制器或提示词凭空解决。

### 9.3 最终七问直答

1. **是否值得整体合并 main？** **有条件暂缓**：§14.188–14.191 工程有价值（统一状态、客观校验、报告不改写、双口径、frozen synthesis/上下文保持；60 overall+1、效率提升），但**不应按当前 HEAD 立即整体合并**——A 类 fast 未回归、F-1 负向未测声明漏检、PIM 合并候选语义、旧兼容/提示冲突未清；建议先完成 A 类最小修复与回归（不改提示/策略），再考虑合并 main；即使合并也保持 main 配对对照与回滚点。
2. **哪些检测变化可归因工程修复？** 可归因：首轮之后状态注记显式化→A1 首裁前主动补 TruFor 增多（19→31/15→28 calls）、LAST CHECK 退回/反馈减少（47→30/111→77）、模型更早结案、60 overall +1 与效率 token/wall 改善；不能归因单一修复/不能声称工程直接教会模型视觉：60 local TP+4/FN−4/F1+0.10、IoU+0.10 与 A1 主动 TruFor/同区采纳变化同时发生；80 overall+3/local−1、face/AIForge改善、自然域/FakeFlickr 0/15 下降主要是**合并效应+模型证据采纳/视觉解释+专家定位**，不是单纯工程修复的线性收益。60/80 首轮逐字一致说明干净轨迹未受 ledger 修复影响；hotfix2 仅修误报（1002/c5f20）不改检测正确性。
3. **为何原60局部提高但跨域自然0/15？** 原60含较多整图/编辑主目标明显的 AutoSplice/EditBench/GenImage，统一状态使模型更早主动 TruFor 并采纳强/同区证据，提高 TP/F1/定位；跨域自然15是 FakeFlickr/COVERAGE 的细微/几何变换（旋转/平移/缩放/小幅填充），专家常未定位（7 A类）或高响应可靠性不足/非强（5 B类），模型在自然场景更易用“无可见痕迹/自然纹理/光照/压缩”否定证据（d079/118750/815/7f16），且 COVERAGE 质检差异；A1 又少了 A0 的部分 LAST CHECK/强制路径，导致 4 张 B0 Tampered 变 Uncertain/Not tampered（0/15）。这是**领域专家能力 + 模型采纳校准/提示**问题，不是控制器统一状态的单点错。
4. **当前最主要瓶颈？** 模型对局部专家证据的采纳/视觉解释与合理弃权校准（80图 46编辑中专家定位命中35，**26张定位正确未采纳**；10张专家高响应错定位；自然15 0/15；60非编辑区strong误采9%→30%、d079/118750强证据被自然解释否决）；其次专家域定位（7/15 A类）和提示/校验语义（未测PIM负向声明、PIM合并候选、提示冲突、fast回归）。
5. **正式基线前必须解决哪些控制器问题？** A 类：① fast 真实小跑回归（`_state_note` 共用+objective 常开 5619/6837 对 fast turn/预算影响）；② 未调用专家负向结果声明校验（F-1，validation_pipeline.py:283/478）；③ PIM token 自有/合并候选语义与无可靠性标注（F-5）；④ 旧 report 前缀/旧 evidence_check/`_local_closing_gap`/legacy halting 等兼容字段口径冻结与测试（至少保证新分支 0 误导）；⑤ 确保 1002/hotfix2 无残留统计错误与旧 trace 归档路径不混载（已核实，保留回归）；⑥ 全量 pytest 与 60+80 重算一致。
6. **下一步继续提示词/SFT/先新260评测？** 建议顺序：**先完成 A 类工程小修+真实 fast 小跑回归（不碰提示/策略）→ 再做 C 类提示/证据语义校准（用本报告正反例做小规模配对验证，不改标签）→ 依据校准收益决定是否小步 SFT/偏好校准 → 最后才新200/260正式评测**。不建议未修 A 类直接 SFT或把本轮60/80当训练集（避免混测）；新260评测前应固定评测协议、双口径与工作台人工抽查。
7. **若继续优化，≤3项最高优先改动？** ①（工程/正确性）F-1 负向未测专家声明校验 + F-5 PIM候选语义 + fast真实回归（合并前必须）；②（提示/SFT校准）强/非强候选与自然结构反证规则统一：强可靠证据（d079/118750/41587/44747类）不得被“无可见痕迹/自然纹理”泛化排除；非编辑整图生成/水印/反光/自然边缘（836/0824/51724/Glide/081）不得升级为局部 Tampered；③（PIM/弃权路由）基于证据价值的 PIM 调用/阴性语义与合理弃权校准（不把历史PIM缓存命中当必改判；优先 b2ca/4cbee/815/7f16/932c/d65c/035e 等明确价值未调用，区分 Unmeasured/Insufficient/Unresolved/Unnecessary）。

### 9.4 限制披露

- 小样本（自然15、FP5、弃权58/55、正例6），无显著性检验；离线归因与人工curated含判断，已尽量以实际对话/数值/GT空间支撑并保留JSON原文。
- A0参考为§14.186 A1 merged-main，不是旧main；B0为旧main `fbe1c65b`，与新分支差异为 §14.188+§14.189+§14.191(+hotfix2) 合并效应；60/80 首轮一致仅排除首轮/干净轨迹差异，不能单独隔离每个提交贡献。
- 1002 旧失败 trace 物理残留、旧 B0/A0 记录前缀/旧证据失败只读保留；analysis loader 按 records.json 去重，不影响80统计；旧 trace 若直接全量遍历 traces 会多算，复核需用 records。
- PIM 反事实来自冻结独立缓存（D1_60/pilot50/eval30），非模型实际补测行为；历史 PIM 命中不等于模型调用后一定改判；PIM 无可靠性图；CAT-Net 仅离线互补统计不接入。
- 提示词仍与 main 相同且含历史冲突；未做 SFT、未改运行时、未重跑 MLLM/专家、未合并 main、未跑原200/新260；工作台图片为缩略图（≤720px）便于离线，原图/GT可在源数据查看；本轮仅提交分析产物与文档。
