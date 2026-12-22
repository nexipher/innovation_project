# 深判策略复盘与迁移决策（§14.145–§14.155 → main @ f6316abe）

- **复盘日期**：2026-12-22
- **当前正式基线**：`main @ f6316abe`（含推理加速、AD-1 修复、正式 A/C/D 运行配置）
- **历史实验分支**：`codex/deep-investigation-state @ 8c09384f`（未合并；共同祖先 `5b32d5cd`）
- **本轮边界**：仅代码阅读、既有结果重算与文档整理；**未修改运行时代码、未运行任何新评测/训练、未合并历史分支**。本文件与 `plan.md §14.168`、`claude_operation_log.md` 为本轮唯一提交内容。
- **结论定位**：历史分支证明“让模型先充分调查、再隔离裁决、再核对引用”这条工程路线在**可观测性和流程控制**上有价值，但 §14.146–§14.155 的整套运行时/提示词组合没有在总体或局部准确率上超过 §14.141 main 基线，且付出了更多轮次、PIM/三工具调用和局部弃权/误报的代价。建议**不整体合并历史分支**，只拆分迁移少量工程改动，并把策略类改动逐一做成独立 A/B。

---

## 0. 结论速览

### 0.1 最值得迁移（详见 §6 的 B 类）
1. **§14.154 正式裁决标签一致性/预算修复**：标签冲突优先检查、合并 LAST CHECK 反馈、预算耗尽时最多一次额外 final-only 修正轮、`local_downgrade_audit`/`turn_accounting`。3 张冲突样本全部修复，校验失败 1→0，synthesis 失败 2→3，平均轮次 7.0→5.0；主分支已有基础门禁，但缺少优先级、合并反馈、额外 final-only 轮和细粒度审计。
2. **§14.145 独立调查状态/弃权审计的只读版本**：`InvestigationTracker` + `abstention_reasons` + 快照/轮次统计，**只做可观测性，不注入提示词、不参与动作许可**。离线回放 60/60、33/33 与原结果一致，smoke3 行为/标签/调用完全不变，迁移风险可控。
3. **§14.155 空间引用事实校验器（拆分后）**：只校验“引用哪个候选/区域、请求区域与独立候选是否混淆、同区支持是否有依据”，**只做事实纠错/重写，不携带降级或返回调查指令**。D60 触发 8/60、纠正 4 例、最终未解决 2 例、最终区域与引用候选完全不相交 0、语义扩展解释 1 例；但必须与 §14.155 的“结束语义”提示词和返回调查机制切开验证。

### 0.2 明确建议放弃（详见 §6 的 E 类）
1. **把 §14.146/§14.147 的三阶段运行时（`investigation → finish_investigation → verdict`）+ 9 轮预算整套作为默认深判流程**：B60 总体 48/60、局部 33/60，均低于 A60 的 53/60、42/60；平均调用 2.90、平均轮次 6.833、PIM 54/60、三工具 54/60，成本显著上升。
2. **强制“三专家全调用/为绝对确定补 PIM”的提示与结案规则**：PIM 实际采纳率低（C60 新候选事件 64 次仅采纳 10 次），且有明确误用/有害案例（§14.148 `026_bird__edited`、`3aac…Real`）。
3. **§14.155 整套“调查结束语义”提示词重写 + 把空间引用反馈当作降级/返回调查触发**：D60 局部准确率 30/60（C60 38/60）、编辑检出 10/18（C60 12/18）、局部弃权 23（C60 12）、强证据总采纳率 42.9%（C60 70.0%）、格式重试 21（C60 6）。
4. **用历史分支旧版 parser/controller/qwen_client 覆盖 main 的 AD-1、§14.163/§14.164 工程修复和推理加速实现**：存在直接冲突与回归风险。

### 0.3 仍有争议、必须单独立项验证（详见 §6 的 C 类）
- §14.151 的“局部证据采纳/融合”提示词与同区/独立候选支持规则：强候选采纳率上升（C60 TruFor 强候选 11/17=64.7%、双专家同区 13/20=65.0%），但局部误报从 A 的 3/42 升至 8/42，最典型的 8 个 FP 见 §5。
- §14.150/§14.151 的首调与 `Suspected Region` 最小提示词：首调行为确实改变（16 图首调 PROBE/TruFor/PIM 从 15/1/0 变为 7/7/2；明确局部疑点 4 例中局部优先从 1/4 升至 4/4），但未转化为总体/局部准确率或编辑检出提升。
- §14.148/§14.150 的 PIM 必要性与停止策略：PIM 有必要且有效的比例有限，但现有数据包含随后 SFT 更适合解决的价值判断与证据校准问题。
- §14.147 双目标措辞的“最小版本”：双目标分开陈述可能有行为价值，但与三阶段、全工具完成和 LAST CHECK 返回绑定后，副作用大于收益。

### 0.4 推荐首先开展的工作
1. 从 main 新开分支，先做**第一轮纯工程迁移**：§14.154 标签一致性→§14.145 只读状态/弃权审计→§14.155 拆分后的纯事实空间引用校验（默认关闭或只读/重写模式）。
2. 用已有 60 条历史记录离线回放校验字段与行为，再做**原 16 图 A/B**（固定模型、A 串行配置、相同专家缓存与 prompt 哈希记录）和**原 60 图完整验证**。
3. 第一轮稳定后，再对 §14.151 证据融合、§14.150 首调最小提示、PIM 价值门控做**单因素 16 图→60 图**实验；不要一次把多个 prompt 改动打包。
4. 工程和策略冻结后，再建立**新 200 图跨领域集**并冻结 SFT Base；原 60/200 仅作评测集，不与 SFT 训练数据混合。

---

## 1. 资料与重算口径

### 1.1 数据来源
- 历史分支记录：§14.146/§14.147/§14.150/§14.151 16 图 `records.json`；§14.149/§14.152/§14.155 full60 `combined60` 与各自 summary；§14.154 三图记录；§14.148 PIM 必要性与贡献离线表；§14.153 FP/标签冲突离线分析；§14.155 关键案例、空间引用审计。
- 历史 main 基线：§14.141 full60 原始 `batch1/records.json` + `batch2/records.json`（30+30）。
- 当前 main：§14.166 原锁定 200 图 A/C/D 各 4 批 `records.json` 与官方 `analysis/five_group_comparison.json`、`behavior_adoption.json`。
- 真值一律取自样本清单：`samples_16.json`、`samples_60.json`、`samples_200.json` 的 `label` 与 `local_manipulation` / `mask_path`；**不使用记录里会被模型输出覆盖的 `local_manipulation` 预测字段**。
- 样本集合关系：原 16 图是原 60 图的子集（16/16）；原 60 图与 §14.166 原 200 图 **0 重叠**（`sample_id` 交集为 0）。因此三套样本分表展示，不做跨集合差值推断。

### 1.2 统一指标定义
- 总体准确率 = 总体 correct / N；`Real FP` = 真值 Real 被判 Fake 的样本数 / 真值 Real 数；总体弃权 = Real/Fake 之外的 Uncertain/其他（按 manifest 真值计）。
- 局部准确率 = 局部 correct / N（局部 `Uncertain` 不计正确）；编辑检出 = TP / edited_n（编辑图总数，含弃权与漏检，**弃权不算 TP 也不从分母剔除**）；未编辑误报 = FP / unedited_n；局部弃权 = 编辑图弃权 + 未编辑图弃权；局部 F1：Precision = TP/(TP+FP)，Recall = TP/edited_n（弃权按未检出计），F1 为二者调和平均。
- `both_correct`：总体与局部同时正确。
- 定位：编辑图集合上，对每条记录取所有 `suspicious_regions` 中与真实 mask 最匹配的 bbox（main `eval200_14142_common.regions_iou` 口径，无有效框记 0），对 edited_n 做零填充平均；`iou_bbox` 与 mask-pixel `iou_mask` 分列；命中 = best bbox IoU ≥ 0.1。
- 行为：首调分布、实际平均专家调用数、1/2/3 次调用样本分布、PIM 调用样本数、平均模型轮次、格式重试/生成截断总次数、正式裁决校验失败样本数、synthesis 完成数、LAST CHECK 触发与返回、自动化复测/LAST CHECK 后复测等按原始字段重算。
- **口径差异说明**：历史 §14.146–§14.155 的分析脚本多数只取**第一个** `suspicious_regions` bbox（且仅对最终 Tampered 计定位）；本复盘统一改成 main §14.166 的**全部候选取最优**口径，因此定位数字与历史摘要中的首框值略有差异，属于口径差异而非模型差异。例如：
  - B60：统一 `0.4896 / 0.4294 / hit 12`；历史首框约 `0.4074 / 0.3554 / hit 10`。
  - C60：统一 `0.4874 / 0.4246 / hit 12`；历史首框约 `0.4776 / 0.4109 / hit 11`。
  - D60：统一 `0.4580 / 0.3901 / hit 10`；历史首框约 `0.4379 / 0.3699 / hit 9`。
  - 当前 main A200 统一 `0.3600 / 0.3233 / hit 30`，与 §14.166 官方报告一致。
- 本轮所有总体/局部/弃权/调用/PIM/轮次计数均已从原始 records 重算并与历史 summary 核对；除上述定位口径外，关键计数一致。少数旧记录没有 phase 字段（§14.141），其“自动/LAST CHECK”比例采用历史报告口径并在表注说明。

---

## 2. 历史实验演进（§14.145–§14.155）

> 类型标注：**运行时功能** / **提示词** / **工程修复** / **离线审计**。每条同时列出动机、实际改动、文件/函数入口、验证结果、收益与副作用。

### §14.145 独立调查状态与弃权审计（提交 `a25f9640`）
- **类型**：运行时功能（只读可观测性）+ 离线审计。
- **动机**：把“总体真伪/局部编辑”两个调查维度的已测、失败、未测、证据质量、预算和停止原因从模型自然语言中剥离出来，解决无法审计“模型为什么停/为什么没测局部”的问题。
- **改动**：新增 `state_machine/investigation_state.py`（`InvestigationTracker`、维度 `whole_image_origin`/`local_manipulation`、状态 `Unmeasured/Measured/Unavailable`、measured/failed/unused、`reconcile`、`prompt_state_block`、快照）与 `state_machine/abstention_reasons.py`（`model_active_abstention` vs `system_failure`，原因码 `unmeasured/measurement_failure/tool_unavailable/low_reliability/conflicting_evidence/ambiguous_response/insufficient_coverage/budget_exhausted/format_failure/other`）；在 controller 挂接只读记录，不改提示词和裁决标签。
- **验证**：新增 `tests/test_investigation_state_14145.py`（14 项）；离线回放 §14.141 60/60、§14.143 33/33 与原结果一致；smoke3 标签/调用/轮次与基线完全相同；基线 60 图首正式裁决前未测局部 55/60，自主复测 3/60，其余来自 LAST CHECK。
- **收益/副作用**：仅增加审计可解释性，行为零变化；没有解决错误归因、自动补测或标签一致性本身。

### §14.146 调查阶段与正式裁决阶段分离（提交 `57532697` 及后续分析）
- **类型**：运行时功能（阶段状态机）+ 提示词 + 工程。
- **动机**：先允许模型在 investigation 阶段积累并核对证据，再由 `finish_investigation` 进入正式 verdict，减少“边查边下结论”和证据不足即裁决。
- **改动**：`FORENSIC_DEEP_SEPARATED_PHASES=1`（默认关）；`mllm/message_builder.py` 拆分 `build_deep_separated_phase_prompts`（investigation / formal verdict 两套系统提示与结构块）；`state_machine/controller.py` 新增 `_phase_*` 系列（初始化、允许动作、阶段切换、快照、状态块注入、正式提示切换、返回调查等）；`utils/parser.py` 新增 `finish_investigation` 解析（`_scan_top_level_full`、`parse_finish_investigation`）；`state_machine/halting_v3.py` 支持自定义 `max_model_turns`；`main.py`/`mllm/qwen_client.py` 传递 `request_mode`；深判模型轮预算由 6 调至 9（为 finish/formal/LAST CHECK 返回预留 3 轮），专家预算仍 5。提示按阶段拆分、phase 快照和 phase 字段写入记录。
- **验证**：`tests/test_deep_phased_investigation_14146.py` 通过；16 图 B vs A：总体 14→13、局部 8→8、Real FP 0→2、局部 FP 1→2、both 8→8、IoU 0.3256/0.2768→0.4011/0.3097；调用 35→45、平均轮次 5.0→7.375、PIM 5→15、主动复测 0→4、LAST CHECK 复测 18→25；单图端到端约 133s→234s（约 +75%）。
- **收益/副作用**：证据记录与阶段更清楚，局部补测有增加；但总体/局部准确率未提升，Real FP 增加，成本显著上升；阶段边界带来额外格式/协议负担。

### §14.147 双调查目标与行动一致的 LAST CHECK（提交 `8ec469f5`）
- **类型**：提示词 + 运行时功能（阶段内新动作/权限）。
- **动机**：让模型把“整图是否 AI 生成/篡改”和“是否存在局部编辑”当作两个独立目标调查，并让 LAST CHECK 的结论与“返回调查/仅重写/不得再调工具”的动作许可一致，避免单目标结案后漏查局部。
- **改动**：`user_requests.py` 新增 `DEEP_DUAL_INVESTIGATION_USER_REQUEST`；`mllm/message_builder.py` 增补双目标结构与调查/裁决切换；`mllm/qwen_client.py`/`qwen3_client.py` 传递 `request_mode`；`utils/logger.py` 记录双目标请求；`state_machine/controller.py` 扩展 LAST CHECK 动作许可、返回 investigation 和重写标记；`main.py` 接线。
- **验证**：`tests/test_deep_dual_investigation_14147.py`；16 图 C vs B：总体 13/13、局部 8/8、FP 2→1、both 8→7、IoU 0.4011→0.3326；立即 finish 14→5、首正式裁决前已测局部 4→12、主动复测 4→22、LAST CHECK 复测 25→10、PIM 15→16、三专家 16/16、调用 48、轮次 6.875、正式校验失败 1、synthesis 完成 15。
- **收益/副作用**：局部测量覆盖明显提前、主动复测增加；但动机变成“机械三工具全调用”（16/16 都是三次，无 1/2 次），LAST CHECK 的返回/重试未带来准确率提升，反而牺牲了真实自主停止。

### §14.148 PIM 必要性、触发与贡献离线分析（提交 `33c64674`、`f040905c`、`a2866f49`）
- **类型**：离线审计（无运行时改动）。
- **动机**：回答“哪些 PIM 调用真正改变错误判断、哪些只是重复测量”，为停止策略与后续 SFT 提供证据。
- **改动**：新增 `scripts/analyze_..._14148` 统计与逐例报告；在调用前隐藏 PIM 返回和真值回放 A/B/C 证据，分级必要性 A–E 与贡献 1–5；明确离线反事实边界（未做同轨迹反事实重跑）。
- **验证/结果**：16 图必要性 A=5、B=5、C=5、D=1、E=0；触发原因 concrete_doubt=10、absolute_certainty=3、capability_mismatch=1、last_check_pressure=1、tool_completion=1；贡献等级：1 有效增益 3 例（`51724__authentic` 阴性避免误报、`0824` 阴性维持 Real/Not、`55762__edited` 同区弱支持+视觉过渡修正为 Tampered）、2 合理但无新增 4 例、3 低价值重复测量 6 例、4 新证据导致误判 1 例（`026_bird__edited`：PIM 阴性/水印区被用来放弃 TruFor 局部疑点，Fake/Not tampered 错判）、5 有效但未采纳 2 例（`67476__edited` PIM 定位显著优于 TruFor 但 C 弃用定位；`3aac…Real` PIM 强阴性未采纳且叠加标签一致性重写错误）。
- **收益/副作用**：首次量化“调用合理≠裁决受益”；但样本偏向 16 图代表的疑难案例，且贡献分级依赖历史轨迹，不能等同于 PIM 的普遍因果效应。

### §14.149 首次 60 图完整验证（提交 `46ab6c72` 至 `e514a34c`）
- **类型**：离线/评测（复用 §14.147 运行时）。
- **动机**：验证 16 图上的阶段分离与双目标在完整 60 图上的泛化。
- **改动**：补齐剩余 44 图 manifest/runner（`scripts/run_deep_phased_14146.py` 等）与 full60 合并分析脚本；无新的策略逻辑。
- **验证/结果**：B60 总体 48/60（0.80），总体弃权 7，Real FP 3/24；局部 33/60（0.55），编辑检出 11/18，FP 6/42，局部弃权 17（编辑 3 + 未编辑 14），both 31；统一 IoU 0.4896/0.4294、hit 12；调用 174（均值 2.90）、PIM 54/60（90%）、三工具 54/60（90%）、平均轮次 6.833；格式重试/截断 19；正式校验失败 3、synthesis 完成 57；主动复测 71、POST-LAST CHECK 复测 43。
- **收益/副作用**：相比 A60（总体 53/60、局部 42/60、局部 FP 3、调用 123、PIM 8），准确率和局部 FP 均变差，调用、PIM、轮次、格式重试大增。说明 16 图上“覆盖更早”的收益没有转化为检测收益，且 16 图存在过拟合/样本偏差。

### §14.150 首调专家选择与停止策略（提交 `25577cf9` 及分析）
- **类型**：提示词 + 运行时状态/动作一致性。
- **动机**：针对 §14.149 中首调仍高度集中 PROBE、局部疑点不优先、机械三工具与证据不足仍继续/过早结束的问题，让模型根据图像内容选择首调，并按“已有证据是否足以回答两目标”自主停止。
- **改动**：重写 `mllm/message_builder.py` 首调/停止/`Suspected Region` 与状态反馈；`user_requests.py` 更新双目标请求；`state_machine/investigation_state.py`/controller 调整状态与动作一致性；新增 `tests/test_deep_dual_investigation_14150.py`。
- **验证/结果**：C16 vs B16：总体 13→14、Real FP 1→0、局部 8→6（TP 4→2、FP 1→2）、both 7→6、IoU 0.2501/0.2083；首调 PROBE/TruFor/PIM 15/1/0→11/2/3；明确局部疑点 4 例中局部优先 1/4→3/4；`Suspected Region` 有具体异常却填 none 8→0；严格文本-动作矛盾 2→0；PIM 16→14；主动复测 22→9、LAST CHECK 返回 6→12、LAST CHECK 后复测 10→17；调用 48→42、轮次 6.875→7.0。
- **收益/副作用**：首调分布与文本/动作一致性改善，调用略降；但局部准确率下降（8→6，TP 4→2），早期停止被更多 LAST CHECK 返回抵消，说明“选对首工具”不等于“用对证据”。

### §14.151 局部证据采纳与融合（提交 `f1eaebd1` 及四臂分析）
- **类型**：提示词 + 证据呈现/审计（局部运行时辅助）。
- **动机**：针对 D 正确局部证据被误弃用、强候选未采纳、双专家同区/冲突解释不一致，统一“证据强度—可靠性—同区支持—定位”的采纳与融合规则。
- **改动**：`state_machine/candidate_policy.py` 重写 `CANDIDATE_EVIDENCE_POLICY_EN` 并新增 `CANDIDATE_EVIDENCE_POLICY_CN_DEEP`（强档阈值仍为 TruFor 区域响应≥0.75 且同区可靠性≥0.60，PIM 强响应≥0.90；阈值函数 `trufor_strength_assessment`/`pim_strength_assessment`/`candidate_strength_assessment` 未改）；`state_machine/evidence_tokenizer.py` 增加 deep reading note、候选解释与 `region_roles`；`mllm/message_builder.py` 注入局部采纳策略；controller 扩展 `_structured_region_citation_findings` 等；新增 `tests/test_deep_evidence_adoption_14151.py`、`scripts/text_action_audit_14151.py`。
- **验证/结果**：D16 vs C16/B16：总体 13、Real FP 0；局部 5（TP 4、FP 2）、both 5、IoU 0.3214/0.272；强 TruFor 采纳 D 4/7（C 2/7、B 2/7）；双专家同区采纳 D 4/7（C 1/6、B 3/7）；首调 7/7/2；主动复测 16（vs C 9）；LAST CHECK 返回 6；调用 40（vs C 42）、轮次 6.062；明确局部疑点局部优先 4/4；三工具 9/16、双工具 6/16、单工具 1/16；格式重试 0。
- **收益/副作用**：强证据采纳、同区融合与定位有所改善（`44747__edited`、`026_bird__edited` 由 Uncertain 恢复为 Tampered）；但整体仍未超过 A，后续 full60 暴露“无可见痕迹/水印/自然结构不算反证”的宽泛规则会放大误报（见 §14.152、§14.153）。

### §14.152 第二次 60 图验证（提交 `366dbbf4` 至 `b03421ae`）
- **类型**：评测/分析（复用 §14.151 运行时）。
- **动机**：验证 §14.151 在完整 60 图的收益与代价。
- **改动**：补齐剩余 44 图调度与三臂合并/审计脚本，无新策略逻辑。
- **验证/结果**：C60 总体 50/60（0.8333）、弃权 6、Real FP 3/24；局部 38/60（0.6333）、TP 12/18、FP 8/42、局部弃权 12（编辑 4 + 未编辑 8）、both 35；统一 IoU 0.4874/0.4246、hit 12；首调 42/15/3；三工具 37/60、双工具 20/60、单工具 3/60；PIM 46/60；主动复测 33、LAST CHECK 后 61；调用 154（均值 2.567）、轮次 7.033；格式重试 6、截断 4、校验失败 1、synthesis 59；明确局部疑点 4/4，具体局部疑点代理 17/22=77.3%；强 TruFor 11/17=64.7%、双专家同区 13/20=65%、强 PIM 7/7、强证据总 14/20=70%；PIM 新候选事件 64 采纳 10（独立 2/50、重定位 8/14），定位改善 1 例但未采纳；LAST CHECK 后将局部 Tampered 降级 2 例。
- **收益/副作用**：强证据采纳显著高于 A（A：强 TruFor 9/17=52.9%、双同区 0/2、强总 9/18=50%），定位与 A 接近，但局部 FP 8 vs A 3、局部 38 vs 42、总体 50 vs 53；收益与局部误报的 trade-off 明确。

### §14.153 局部 FP、早停与标签冲突离线分析（提交 `7eabdc83` 至 `c4b1dd44`）
- **类型**：离线审计（无运行时改动）。
- **动机**：解释 C60 的 8 个局部 FP、为什么仍早停/重写，以及 `sub_13__edited` 冲突为何耗尽预算。
- **改动/结果**：逐例归因 8 个 FP：水印/非目标结构 3 例（`eb_gen_081_ostrich__original`：TruFor c1 响应 0.873/可靠性 0.805 + PIM 同区 0.902；`026_bird__original`；`016_letter_style_real__original`：TruFor 0.896/0.655 + PIM 请求区 mean 0.400/peak 0.855），生成纹理/模型固有异常 3 例（`SD15_836` TruFor 0.776/0.650 强候选单独成立；`Firefly_20aff…` PIM 独立 c4 0.925；`Seedream_dfe5…` PIM 0.955 与 TruFor 0.719/0.337 同区重叠），自然真实图 2 例（`9e37…` 视觉虚构“悬浮椅”+PIM 独立 c1 0.817 但请求区几乎为 0；`62b…` TruFor 0.840/0.474 与 PIM 0.853 双非强同区升级）。
  - `sub_13__edited` 时间线：TruFor 0.946/0.924 + PIM 0.927 同区 mask IoU 0.878 充分支持局部；模型却反复提交 `Uncertain/Tampered` 冲突正式裁决，coverage_review 多次重写消耗轮次，第 9 轮 `verdict_validation` 以 `budget_exhausted` 失败、synthesis 被跳过。
  - 输出 I-01–I-12 问题清单与 S-01–S-05 SFT 建议；建议后续以 A 为稳定性参考，不把 C 的“全量调用”当默认。
- **收益/副作用**：把“专家检测失败、模型解读错误、协议/预算问题、提示规则过宽”拆开，直接催生 §14.154（标签一致性）与 §14.155（空间引用/结束语义）；本身不改评测结果。

### §14.154 最终标签一致性、预算修复与额外 final-only 轮（提交 `16f2847b`–`553f02c4`，核心 `622ed0e5`）
- **类型**：工程修复（运行时控制器/预算管理）。
- **动机**：解决 `local_manipulation=Tampered` 但总体 `Uncertain/Fake` 不一致、多个 LAST CHECK 反馈分散导致反复重写、预算耗尽仍交非法 verdict 的问题。
- **改动**：`state_machine/controller.py` 中 `_local_tampered_overall_conflict` / `_final_validation_feedback` 扩展为冲突优先在 LAST CHECK 前校验、合并 coverage_review/other closing/certainty 反馈为一次四点式修正、额外 final-only 轮（预算耗尽/强制结论后最多 1 次，无工具、不跑普通 LAST CHECK，记录 `corrected_calls_requested/executed`）、`local_downgrade_audit`、`turn_accounting`；阶段记录补全；新增 `tests/test_final_validation_budget_14154.py` 及更新 last_check/shared 测试。
- **验证/结果**：三张冲突样本旧→新：`sub_13__edited` 旧 Uncertain/Tampered、9 轮 3 专家、校验失败、synthesis 跳过→新 Fake/Tampered、5 轮 2 专家、`pass_after`、synthesis 完成；`sub_18__edited` 5 轮通过→5 轮 `pass_after`；`016…__edited` 7 轮 `pass_after`→5 轮 `pass_after`。三图合计：总体 2/3→3/3、both 2→3、正式校验失败 1→0、synthesis 完成 2→3、调用 7→6、平均轮次 7.0→5.0；三图中额外 final-only 轮未实际触发（由单元测试覆盖最后轮/强制结论路径）。分支全量 pytest 当时 2002 passed。
- **收益/副作用**：明确的工程收益：更早收敛、减少无效轮次、校验失败与 synthesis 跳过归零；没有改变提示策略，风险低，最适合独立迁移。

### §14.155 调查结束语义与空间引用一致性（提交 `1c58706d`–`8c09384f`，核心 `1d62e3d8`）
- **类型**：提示词 + 运行时事实校验。
- **动机**：在 §14.152 基础上进一步减少“没找到具体编辑内容就不敢下结论/不断返工”以及“引用错候选/错区域/把请求区低响应说成同区支持”的问题，形成明确的结束语义与空间引用复核。
- **改动**：`mllm/message_builder.py` 重写调查结束语义/证据强度提示；`state_machine/evidence_tokenizer.py` 增补 `region_roles`（请求区/检测候选/最终可疑区）及深度说明；`state_machine/controller.py` 扩展 `_structured_region_citation_findings`（新增 `low_response_in_claimed_region`、`different_region_cited_as_same_region_support` 等）、`_bbox_relation`、`_requested_region_measurements`、`_spatial_facts_text`、`_semantic_expansion_anchors/_explained`，加入 LAST CHECK `spatial_citation` 复核；`investigation_state.py` 小修；新增 `tests/test_investigation_spatial_14155.py`。
- **验证/结果**：D60（§14.155）总体 48/60、弃权 10、Real FP 2；局部 30/60、TP 10/18、局部弃权 23（编辑 7 + 未编辑 16）、FP 6/42、both 30；统一 IoU 0.4580/0.3901、hit 10；首调 40/20/0；三工具 37/60、双工具 21/60、单工具 2/60；PIM 46/60；调用 155（均值 2.583）、轮次 7.083；格式重试 21、截断 18、协议违规 2、校验失败 0、synthesis 60；主动复测 37、LAST CHECK 后 58；明确局部疑点 4/4，具体局部疑点 18/20=90%。强证据采纳下降：强 TruFor 8/17=47.1%、双同区 10/19=52.6%、强 PIM 5/9=55.6%、强总 9/21=42.9%。空间校验触发 8/60、纠正 4（`9e37…`、`67476__edited`、`026_bird__edited`、`016__original`）、最终未解决 2（`dfe5…`、`026_bird__original`）、请求区低响应 7、引用候选与最终区域不相交 0、语义扩展已解释 1、文本误引用 0（C 为 3）；LAST CHECK 后局部降级 1 例。
- **主要案例**：76 图新增益 `67476__edited`（C Uncertain→D Fake/Tampered：PIM c2 0.850 + TruFor c1 0.750/0.414，同区 IoU 0.228；空间复核修正引用后保留 Tampered）；退化 `63067__edited`、`026_bird__edited`、`016__edited`（均 C Tampered→D Uncertain）、`081__original` 从 FP 修复为 Not tampered、`9e37__Real` 仍 FP；`62b__Real`、`Firefly_20aff…` 由 Tampered 变 Uncertain（仍非正确但减少 FP）。D 相较 C：局部准确率 38→30、TP 12→10、局部弃权 12→23、强证据采纳 70%→42.9%，格式重试 6→21；不能把全部退化单独归因于空间校验器（与结束语义提示重写、返回调查、单次随机性捆绑，现有数据无法拆开）。

---

## 3. 当前 main 与历史分支代码差异（9 个模块）

### 3.1 逐模块对照

| 模块 | 当前 main（`f6316abe`）现状 | 历史分支（`8c09384f`）现状 | 关系/冲突与迁移判断 |
|---|---|---|---|
| 1. 独立调查状态/证据记录 | 无独立 `InvestigationTracker`；状态主要见记录 `tool_status`、`evidence_ledger.py`（AD-1）、controller 证据检查字段 | `state_machine/investigation_state.py` 维度/状态/measured/failed/unused/evidence_quality/预算/终止/历史/快照/`reconcile`；`abstention_reasons.py` 主/被动弃权原因码；日志和 phase 快照记录 | 分支为新增，不覆盖 main 代码；建议只迁只读审计部分（B）。若把 tracker 注入提示/动作许可，则变成策略改动，需另行验证（C）。 |
| 2. `investigation`/`finish_investigation`/正式 `verdict` 三阶段 | 单层 deep loop；无 `finish_investigation` 动作/阶段切换；`MAX_MODEL_TURNS=6`；基础最终校验与 LAST CHECK | `FORENSIC_DEEP_SEPARATED_PHASES=1`（默认关）；`build_deep_separated_phase_prompts` 拆分两套系统提示；`parse_finish_investigation`；controller 大量 `_phase_*`；轮次预算 9、专家预算 5；阶段快照与字段 | 高冲突（修改同一深判循环/提示/parser）。分支基于旧版 parser/controller，缺少 main §14.163 格式诊断/修复与 AD-1；**不整体合并**（E）。 |
| 3. 双调查目标（整体 vs 局部） | 旧版 deep user request（单请求段落，输出 schema 有 `local_manipulation`，但无独立双目标状态/停止/动作约束）；保留独立 synthesis | `DEEP_DUAL_INVESTIGATION_USER_REQUEST`（两问题独立、无固定先后、即使整体 Fake 仍查局部）；状态/结案/LST CHECK 按两目标分别校验；`qwen_client.request_mode`/`logger` 传递 | 独立提示词可切出，但与三阶段、全工具完成、LAST CHECK 返回耦合；若测试只保留“双目标措辞”，属 C 类最小实验。 |
| 4. PROBE/TruFor/PIM 首调与自主复核 | 旧版 deep prompt 仍以 PROBE 为主（§14.166 A200 首调 PROBE 189/200、TruFor 11、PIM 0）；无首调选择/停止策略的专门 prompt 与状态约束 | §14.150/§14.151 重写首调、`Suspected Region`、停止/继续语义与 state/action 一致性；`user_requests.py`、`message_builder.py`、`investigation_state.py`、`controller.py`；测试 `test_deep_dual_investigation_14150.py` | 改动为提示词+状态约束；行为有效但准确率无收益，且后续版本出现格式/弃权副作用；属 C，单独最小化、单因素验证。 |
| 5. 证据采纳（可靠性/响应强度） | `state_machine/candidate_policy.py` 已有强度阈值/评估函数（TruFor≥.75 且可靠性≥.60；PIM≥.90）；无分支 `CANDIDATE_EVIDENCE_POLICY_CN_DEEP`、旧 EN policy | 重写 EN policy + 新增 CN_DEEP；强档阈值函数未改；`evidence_tokenizer.py` 增 deep reading/候选解释/`region_roles`；message_builder 注入；controller 采纳审计扩展 | 阈值本身无分歧；分歧在“无具体反证/水印/自然结构如何解释、双非强同区是否可升级、独立候选是否可采纳”等提示与解释；属 C，需控 FP。 |
| 6. 双局部专家同区支持/冲突/空间引用 | `controller._structured_region_citation_findings` 已有基础检查：`candidate_id_not_found`、`bbox_candidate_mismatch`、`unknown/unmeasured_evidence_id`、`evidence_source_mismatch`、`evidence_candidate_mismatch`、`same_region_support_missing`；无 branch 扩展 | 在基础检查上加 `low_response_in_claimed_region`、`different_region_cited_as_same_region_support`、`_requested_region_measurements`、`semantic_expansion_anchors/_explained`、`cited_candidate_locations`、`spatial_relation`、`_spatial_facts_text`、`_bbox_relation`、`region_roles`、`spatial_citation` LAST CHECK 项 | 有明显重叠，必须基于 main 现有函数增量扩展，不能 cherry-pick 旧 controller；纯事实校验可拆为 B，但反馈文本若要求降级/返回调查则属 E/C。 |
| 7. 早停/LAST CHECK 返回调查/动作权限 | legacy LAST CHECK（deep review）；无阶段返回 investigation；基础早期 finish/最终校验；有局部降级字段但无阶段权限模型 | LAST CHECK 根据复核类型返回 investigation 或保持 verdict 仅重写；`action_permission`/`retest_permission_reason`/阶段快照；§14.155 `spatial_citation` 复核；返回后允许的工具由 controller 计算 | 与三阶段强绑定；B 只保留必要的 final 校验/审计，不迁“返回调查”的广泛许可（C/D 证据显示会增加轮次与格式压力）。 |
| 8. 最终标签一致性/生成预算/额外 final-only 轮 | `_local_tampered_overall_conflict` + `_final_validation_feedback`：在 `model_turn_count < MAX_MODEL_TURNS` 时允许一次重写；记录 `verdict_validation`、`local_downgrade` 布尔；无冲突优先/反馈合并/额外 final-only/详细降级审计/轮次账本 | §14.154：冲突优先在 LAST CHECK 前校验；合并 coverage_review+other closing+certainty 为一次四点反馈；预算耗尽/强制结论后最多 1 次 final-only；`local_downgrade_audit`、`turn_accounting`、`corrected_calls_requested/executed`；测试 `test_final_validation_budget_14154.py` | 当前 main 已有“基础版本”，但缺关键优先级/预算/审计能力；可直接在 main 当前函数上增量实现，低冲突高价值（B）。 |
| 9. 历史审计/统计/证据检查修复 | main 已有更新版：`utils/evidence_ledger.py`（AD-1 连续候选 ID、阈值 vs 实测区分、括号作用域、跨分句绑定）、`utils/parser.py`（`diagnose_format`、`repair_structural_output`、`_parse_verdict_json`、`_verdict_fields_complete`）、`utils/format_quality.py`、§14.163/§14.164 修复、独立 `natural_report_v3` synthesis、vLLM/prefix cache/runtime profiles | 分支有旧版 parser（`_scan_top_level_full`、`parse_finish_investigation`、investigation 格式纠正）、`qwen_client.request_mode`、abstention 审计、§14.148/153/155 离线脚本与统计、`evidence_tokenizer` deep 扩展；缺 main 的 AD-1/§14.163/14.164/加速 | **不要用分支旧 parser/client 覆盖 main**；只把分支分析脚本/审计字段作为参考移植。main 的格式/AD-1 修复属于 A 类保留。 |

### 3.2 与 main 新能力的重叠/冲突总结
- **AD-1（`bb01f818`/`utils/evidence_ledger.py`）**：main 已统一连续候选 ID、阈值比较与实测值区分、括号候选作用域和跨分句专家归属；分支基于旧的 `evidence_tokenizer` 字符串表示，直接合并会造成候选编号/引用校验回退。历史分支的采纳统计中出现的“候选误引用”问题在 main 上需要重新用 AD-1 字段验证。
- **§14.163/§14.164 格式解析/修复**：main 的 `utils/parser.py` 已增加 `diagnose_format`/`repair_structural_output` 等；分支 `_scan_top_level_full`/`parse_finish_investigation` 是旧解析路径，不可替换 main。若迁阶段解析，应在 main parser 上增量添加，并保留现有格式诊断单测。
- **独立 synthesis（`natural_report_v3`）**：main 已在最终报告阶段独立合成；分支的 `verdict` 阶段和 synthesis 输入/失败状态（如 sub13 旧版因校验失败 `skipped_invalid_verdict`）需与 main synthesis 状态机对齐后再迁移 §14.154。
- **推理加速/正式运行配置**：main 的 A/C/D runtime profiles、vLLM 0.35、Prefix Cache、Batch Invariant、`mllm/qwen_client.py`/`qwen3_client.py` 适配是 main 独有且已合入的正式路线；分支 `request_mode` 只是阶段协议参数，若迁阶段逻辑需在不破坏 vLLM profile/prefix cache 的前提下补齐，不能采用分支旧版客户端。
- **证据检查**：main 的 `evidence_ledger.py` 与 `controller` 现有基础引用检查为 A；分支 §14.151/§14.155 的扩展应以差量方式加入 main 的检查函数，并新增独立单测，避免分支与 main 检查器双重触发/重复反馈。
- **测试与规模**：分支测试基于旧 main（当时全量 2002 passed）；main 当前全量 2005 passed/6 skipped。迁移必须重跑 main 全套测试，不能以分支测试通过替代。
- **本轮未做**：未在分支上执行任何新评测、未合并/检出分支到工作区；以上对比来自 `git show` 读取历史提交与 main 工作树代码。

---

## 4. 统一指标对照（全部从原始 records 重算）

> 表中 `O` = 总体正确数/N；`ov ab` = 总体弃权（保留原始 Uncertain/其他）；`rFP` = Real FP/Real 数；`L` = 局部正确数/N；`TP` = 编辑检出/edited_n；`FP` = 未编辑误报/unedited_n；`l ab` = 编辑弃权+未编辑弃权；`F1` = 局部 F1；`both` = 总体+局部同时正确；`IoU` = bbox/mask（edited_n 平均，零填充）；`hit` = bbox IoU≥0.1 数；首调 = PROBE/TruFor/PIM 样本数；`mean` = 平均专家调用数；`1/2/3` = 单/双/三工具样本数；`PIM` = 调用 PIM 的样本数；`turns` = 平均模型轮次；`fmt/trunc` = 格式重试/截断总次数；`vvf` = 正式校验失败样本数；`synth` = synthesis 完成样本数。

### 4.1 原 16 代表样本（各阶段）

**质量与定位**

| 阶段/组 | O | ov ab | rFP | L | TP | FP | l ab（编辑/未编辑） | F1 | both | IoU bbox/mask | hit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A §14.141 基线 | 14/16 .875 | 2 | 0 | 8/16 .500 | 4/8 | 1/8 | 4（1/3） | .6154 | 8 | .3261/.2768 | 4 |
| B §14.146 阶段分离 | 13/16 .813 | 1 | 2 | 8/16 .500 | 4/8 | 2/8 | 5（3/2） | .5714 | 8 | .4015/.3097 | 4 |
| C §14.147 双目标/动作一致 | 13/16 .813 | 2 | 1 | 8/16 .500 | 4/8 | 1/8 | 5（2/3） | .6154 | 7 | .3331/.2754 | 4 |
| C §14.150 首调/停止策略 | 14/16 .875 | 2 | 0 | 6/16 .375 | 2/8 | 2/8 | 6（4/2） | .3333 | 6 | .2507/.2083 | 3 |
| D §14.151 证据采纳/融合 | 13/16 .813 | 3 | 0 | 5/16 .313 | 4/8 | 2/8 | 9（4/5） | .5714 | 5 | .3220/.2720 | 4 |
| D §14.155 结束语义/空间校验（旧16子集） | 13/16 .813 | 3 | 0 | 7/16 .438 | 4/8 | 1/8 | 8（4/4） | .6154 | 7 | .3353/.2513 | 3 |

**行为/成本**

| 阶段/组 | 首调 P/T/P | mean | 1/2/3 | PIM | turns | fmt/trunc | vvf/synth | 主动复测 / LC 后复测 |
|---|---|---:|---|---:|---:|---|---|---|
| A §14.141 基线 | 14/2/0 | 2.188 | 1/11/4 | 5 | 5.000 | 4/4 | 0/16 | 0（无 phase；历史统计自主复测 0/此16） / 28 次 LC 后调用 |
| B §14.146 | 14/2/0 | 2.812 | 1/1/14 | 15 | 7.375 | 6/4 | 0/16 | 4 / 25 |
| C §14.147 | 15/1/0 | 3.000 | 0/0/16 | 16 | 6.875 | 4/4 | 1/15 | 22 / 10 |
| C §14.150 | 11/2/3 | 2.625 | 1/4/11 | 14 | 7.000 | 0/0 | 0/16 | 9 / 17 |
| D §14.151 | 7/7/2 | 2.500 | 1/6/9 | 14 | 6.062 | 0/0 | 0/16 | 16 / 8 |
| D §14.155（旧16） | 7/9/0 | 2.750 | 0/4/12 | 14 | 7.125 | 5/4 | 0/16 | 14 / 14 |

### 4.2 原 60 图四组（§14.141 / §14.149 / §14.152 / §14.155）

**质量与定位**

| 组（版本） | O | ov ab | rFP | L | TP | FP | l ab（编辑/未编辑） | F1 | both | IoU bbox/mask | hit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A §14.141 main 基线 | 53/60 .8833 | 4 | 2/24 | 42/60 .700 | 12/18 | 3/42 | 10（1/9） | .7273 | 40 | .4583/.4079 | 12 |
| B §14.149 阶段分离+双目标 | 48/60 .8000 | 7 | 3/24 | 33/60 .550 | 11/18 | 6/42 | 17（3/14） | .6286 | 31 | .4896/.4294 | 12 |
| C §14.152 证据采纳/融合 | 50/60 .8333 | 6 | 3/24 | 38/60 .6333 | 12/18 | 8/42 | 12（4/8） | .6316 | 35 | .4874/.4246 | 12 |
| D §14.155 结束语义/空间校验 | 48/60 .8000 | 10 | 2/24 | 30/60 .500 | 10/18 | 6/42 | 23（7/16） | .5883 | 30 | .4580/.3901 | 10 |

**行为/成本**

| 组（版本） | 首调 P/T/P | mean | 1/2/3 | PIM | turns | fmt/trunc | vvf/synth | 主动复测 / LC 后复测 | 明确局部疑点局部优先 | 具体局部疑点代理 |
|---|---|---:|---|---:|---:|---|---|---|---:|---|
| A §14.141（无 phase 字段） | 55/5/0 | 2.050 | 4/49/7 | 8 | 4.867 | 9/9 | 0/60 | 历史自主复测 3/60；其余以 LAST CHECK 为主（3/60=4.8% vs 约 95.2%，口径不同不可直接充减） | 2/4（clear_local_4） | 未提供代理统计 |
| B §14.149 | 59/1/0 | 2.900 | 0/6/54 | 54 | 6.833 | 19/19 | 3/57 | 71 / 43（62.3% / 37.7%） | 1/4 | 未提供代理统计 |
| C §14.152 | 42/15/3 | 2.567 | 3/20/37 | 46 | 7.033 | 6/4 | 1/59 | 33 / 61（35.1% / 64.9%） | 4/4 | 17/22 = 77.3% |
| D §14.155 | 40/20/0 | 2.583 | 2/21/37 | 46 | 7.083 | 21/18 | 0/60 | 37 / 58（38.9% / 61.1%） | 4/4 | 18/20 = 90.0% |

> 注：B/C/D 的“主动复测 / LC 后复测”按阶段字段 `phase_investigation_stage_autonomous_retests` / `phase_post_last_check_retests` 计数；A 旧记录无 phase 字段，采用历史统计“自主复测 3/60，其余经 LAST CHECK 触发”并明确其口径不同。`clear_local_4` 是历史上 4 个具有明确局部编辑疑点的代表样本；C/D 的“具体局部疑点代理”是 §14.152/§14.155 对模型在首轮明确提出具体局部疑点样本中首调选局部专家的比例。

### 4.3 §14.154 三张冲突样本专项验证

| 版本 | 总体 | 局部 | both | 校验失败 vvf | synth 完成 | 调用数 | 平均轮次 | 备注 |
|---|---|---:|---:|---:|---:|---:|---:|---|
| §14.154 修复前（旧 §14.153 C 轨迹） | 2/3 | 3/3 | 2 | 1 | 2 | 7（均值 2.333） | 7.000 | `sub_13` 9 轮预算耗尽、synthesis skipped；另两例 5/7 轮 |
| §14.154 修复后 | 3/3 | 3/3 | 3 | 0 | 3 | 6（均值 2.000） | 5.000 | 三例均 Fake/Tampered，`pass_after`；额外 final-only 轮在样本中未触发 |

### 4.4 当前 main §14.166 原 200 图 A/C/D（参照当前问题）

**质量与定位**

| 组 | O | ov ab | rFP | L | TP | FP | l ab（编辑/未编辑） | F1 | both | IoU bbox/mask | hit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A §14.166 串行（正式质量基线） | 162/200 .810 | 16 | 8/80 | 130/200 .650 | 35/60 | 10/140 | 41（6/35） | .6667 | 115 | .3600/.3233 | 30 |
| C §14.166 vLLM c4 BI-off | 156/200 .780 | 17 | 10/80 | 128/200 .640 | 29/60 | 13/140 | 43（15/28） | .5686 | 114 | .3355/.2996 | 26 |
| D §14.166 vLLM c4 BI-on | 160/200 .800 | 15 | 7/80 | 127/200 .635 | 30/60 | 8/140 | 47（12/35） | .6123 | 113 | .3320/.2908 | 27 |

**行为/成本与采纳**

| 组 | 首调 P/T/P | mean | 1/2/3 | PIM | turns | fmt/trunc | vvf/synth | 强候选未采纳（真编辑有强候选） | 强证据 TP 子集（§14.166 报告） | 双专家同区子集 | PIM 调用样本正确率 vs 未调用 |
|---|---|---:|---|---:|---:|---|---:|---|---|---|---|
| A | 189/11/0 | 2.055 | 11/167/22 | 22 | 4.855 | 22/22 | 0/200 | 6/30 | TruFor 高响应高可靠 n=57，真编辑检出 24/31（FP 4/26） | 同区双专家 n=109，真编辑检出 33/50（FP 5/59） | 调用 n=22：overall .5455 / local .3182（TP 2/6、FP 0/16）；未调用 n=178：local .6910 |
| C | 193/7/0 | 2.050 | 7/176/17 | 17 | 4.900 | 22/22 | 0/200 | 9/32 | TruFor 高响应高可靠 n=57，真编辑检出 21/31 | 同区双专家 n=109，真编辑检出 28/50 | 调用 n=17：overall .4706 / local .2353（TP 2/3、FP 2/14）；未调用 n=183：local .6776 |
| D | 194/6/0 | 2.060 | 6/176/18 | 18 | 4.880 | 18/18 | 0/200 | 8/31 | TruFor 高响应高可靠 n=57，真编辑检出 23/31 | 同区双专家 n=109，真编辑检出 28/50 | 调用 n=18：overall .7222 / local .2222（TP 0/2、FP 1/16）；未调用 n=182：local .6758 |

> 注：§14.166 官方 `behavior_adoption.json` 对 A 组 PIM 调用样本给出 overall accuracy .5455、local accuracy .3182；未调用组 overall .8427、local .6910（编辑检出 33/54、未编辑 FP 10/124；调用组编辑检出 2/6、未编辑 FP 0/16）。C/D 的未调用局部准确率分别为 .6776/.6758。调用组明显是模型/规则选出的困难样本，不能直接当作 PIM 的净因果效果。上表“强证据 TP 子集/双专家同区子集”只复制 §14.166 报告中的汇总观察，A 的 FP 子集计数取自报告；C/D 报告未单列该子集 FP 分子，本表仅列报告给出的真编辑检出分子/分母，不改写原报告。

### 4.5 证据采纳与 PIM 细项（§14.151 D16 / 60 图 A–D）

| 指标 | A §14.141 | B §14.149 | C §14.152 | D §14.155 |
|---|---:|---:|---:|---:|
| 强 TruFor 候选采纳 | 9/17 (52.9%) | 8/17 (47.1%) | 11/17 (64.7%) | 8/17 (47.1%) |
| 强 PIM 候选采纳 | 0/1 | 4/7 (57.1%) | 7/7 (100%) | 5/9 (55.6%) |
| 双专家同区候选采纳 | 0/2 (0%) | 9/19 (47.4%) | 13/20 (65.0%) | 10/19 (52.6%) |
| 强证据总（任一强候选）采纳 | 9/18 (50.0%) | 9/20 (45.0%) | 14/20 (70.0%) | 9/21 (42.9%) |
| PIM 新候选事件采纳/总数 | 1/8 | 7/70 | 10/64 | 8/60 |
| PIM 重定位事件采纳/总数 | 0/2 | 5/13 | 8/14 | 6/12 |
| PIM 定位改善（采纳/未采纳） | 0/0 | 1/1 | 1/1 | 1/0 |
| PIM 阴性致局部降级疑似 | 1 | 2 | 0 | 3 |

- §14.151 D16 的另一组采纳数字：强 TruFor A 3/7、B 2/7、C 2/7、D 4/7；双同区 A 0/2、B 3/7、C 1/6、D 4/7；PIM 新候选 A 1/4、B 1/18、C 2/21、D 2/18；PIM 定位改善 B/C/D 各 1 例。该 16 图小样本波动大，不宜单独下结论。
- 60 图 PIM 解析：B 调用 54/60、C 46/60、D 46/60；C 的 64 个新候选中仅 10 个被采纳，D 的 60 个新候选中 8 个被采纳；C/D 各仅 1 例定位改善，且 C 的那 1 例未被采纳、D 的 1 例未采纳。这支持“PIM 有自主调用权，但需要有价值门控，而不是全工具完成指标”。

### 4.6 格式/协议/预算核验
- 60 图：格式重试/截断 A 9/9、B 19/19、C 6/4、D 21/18；正式校验失败 A0、B3、C1、D0；synthesis 完成 A60、B57、C59、D60；可见阶段分离 B 的格式/校验代价最高，C 的提示收敛后格式下降，但 D 重写结束语义与空间反馈后格式/截断再次上升。预算耗尽在记录级字段/校验失败中可确认的典型案例为 `sub_13__edited`（旧 C 轨迹，`verdict_validation.reason=budget_exhausted`，9 轮），§14.154 已修复为 5 轮通过。
- 200 图：A/C/D 格式重试/截断分别 22/22、22/22、18/18；三者 vvf 均为 0、synthesis 均 200 完成、200 个模型均 `model_concluded`（§14.166 报告），格式压力显著低于带三阶段的历史分支（主要是分支额外协议与阶段切换导致）。

---

## 5. 关键变化案例与实际归因

> 以下 trace/专家值均取对应阶段原始记录、离线分析或总结；最后一列明确归因类别及“现有数据无法独立归因”的限制。缩写：T=TruFor，P=PIM，SR=空间引用/结构校验，LC=LAST CHECK。

### 5.1 案例表

| 案例（真值） | 变化 | 实际 trace/专家返回/控制器反馈 | 归因分类 |
|---|---|---|---|
| `columbia__canong3_kodakdcs330_sub_13__edited`（Fake/Tampered） | §14.153 C 旧：Uncertain/Tampered，9 轮 3 专家，vvf failed、synth skipped；§14.154 新：Fake/Tampered，5 轮 2 专家，pass_after，synth completed | T 响应 0.946、可靠性 0.924；P 同区响应 0.927，mask IoU 0.878；PROBE 0.0001。旧轨迹反复提交总体 Uncertain+局部 Tampered，LC `coverage_review` 指出 `overall_not_fake_with_local_tampered`，但 `last_check_checks` 显示仅允许重写、后续仍冲突，第 9 轮 `verdict_validation.reason=budget_exhausted`，`synthesis_status=skipped_invalid_verdict`。新 §14.154 `turn_accounting.trigger_reason=formal_verdict_label_conflict`，冲突在 LC 前合并为一次四点反馈，第 4 轮纠正为 Fake/Tampered（`pass_after`），无额外 final-only 轮。 | **控制器/协议（预算与反馈去重）+ 模型标签规则解读错误**；专家检测不是失败（证据充分）。现有数据不能把“减少重写”单独归因于合并反馈还是额外预算/轮次上限调整（但新样本未触发 extra final-only，主要支持优先级/合并反馈有效）。 |
| `eb_gen_016_letter_style_real__original`（Fake/Not tampered） | C 错 Fake/Tampered；D 正确 Fake/Not tampered | P 0.3350；T c1 [946,854,1000,991] 响应 0.896/可靠性 0.655（强）；P 请求 c1 mean 0.400/peak 0.855/high_frac 0.409/同区支持 true（mask IoU 0.509）。C 采纳为局部 Tampered；D 空间复核 `evidence_candidate_mismatch` 纠正，最终报告识别右下角 “Imagen” 水印为非编辑结构，局部改 Not tampered（总体 Fake 正确）。 | **模型证据解读错误（水印/非目标结构）+ 提示规则放大 + SR/重写帮助**；T/P 在非目标水印上产生高响应属于**专家对非编辑结构的响应局限**（不能简单说专家“坏”）。D 同时改写了结束语义提示，**无法从单次 D 单独分离 SR 与提示词改写的贡献**。 |
| `eb_gen_081_ostrich__original`（Fake/Not tampered） | C 错 Fake/Tampered；D 正确 Fake/Not tampered | PROBE 0.6483；T c1 [915,866,991,987] 响应 0.873/可靠性 0.805（强）；P 同区 c1 响应 0.902，mask IoU 0.834；模型 C 采纳强双证据。D 在首轮/最终均指出区域是可见 “Parti ImagenSR” 水印，非局部编辑，最终 Not tampered；LC `candidate_exclusion` 列出 c1 强同区证据并记录模型重写说明，未再改标签。 | **专家检测失败/领域局限（强响应来自可见水印）+ 模型解读（C 错/D 对）**；控制器 candidate exclusion 提供审计记录，具体促使 D 改判的比例无法单独剥离。 |
| `genimage__Real__9e373e39…__q95`（Real/Not tampered） | C、D 均错 Fake/Tampered；SR 曾触发并纠正 | C：P c1 独立区域 [141,634,628,892] 响应 0.817，但请求区 [580,130,900,550] mean 0.0019/peak 0.094/高响像素 0；T c4 0.615/0.743 不同区；模型以“黄色椅子悬浮无物理支撑”视觉描述加 P 独立候选判 Tampered。D 仍为 Fake/Tampered（7 轮），`spatial_citation` 检测 `evidence_candidate_mismatch` 并纠正局部引用，但未改变最终标签。 | **模型证据解读/视觉幻觉 + 调查策略错误（把请求区 0 响应下的独立候选当局部编辑）+ 专家在自然图上的误响应**；SR **纠正了引用事实但未能纠正错误标签**，说明纯事实校验不能替代证据价值判断。 |
| `genimage__Real__62b0…__q95`（Real/Not tampered） | C 错 Fake/Tampered；D Uncertain/Uncertain（不再计 FP，但仍非正确） | P 0.4219；T c1 [432,108,832,574] 响应 0.840/可靠性 0.474（双项均未达强档）；P c1 响应 0.853，与 T 同区 mask IoU 0.722。C 最终称“两者高重叠、无具体同区反证，虽未达强档但可支持 Tampered”；D 首轮称局部 Unmeasured，LC 返回一次后 PIM 复测，最终局部 Uncertain，整体 Uncertain；`candidate_adoption` 记录双非强候选被升级为 Tampered 的历史痕迹。 | **提示规则过宽（§14.151 双非强同区+无具体反证即可升级）+ 模型证据解读错误**；D 的保守化是提示/结束语义与 LC 返回共同作用，**无法区分是模型校准改善还是过度弃权**。 |
| `mnw__Fake__ByteDance_Seedream_v4__dfe5…__q95`（Fake/Not tampered） | C、D 均错 Fake/Tampered；SR 仍列未解决 | PROBE 0.9950；T c1 响应 0.719/可靠性 0.337（非强）；P c1 [133,455,481,680] 响应 0.955，和 T c1 同区 mask IoU 0.412；模型采用“P 强响应与 T 中等响应重叠、无具体同区反证”判 Tampered。D 的 `spatial_citation` 以 `text_structured_same_region_conflict` 触发、未纠正，最终仍 Fake/Tampered。 | **专家对生成图局部纹理的误响应 + 模型解读/过度采纳**（PIM 无可靠性图，把 0.955 当强证据）；SR 只能核事实、无法判断“生成纹理不是局部编辑”。 |
| `genimage__SD15__836…__q95`（Fake/Not tampered） | C 错 Fake/Tampered（未调用 PIM） | PROBE 0.99997；P 未调用；T c1 响应 0.776/可靠性 0.650（刚过强档），模型称按规则强 TruFor 且无同区反证可独立支持 Tampered；最终采纳。 | **专家对生成图像局部异常响应 + 模型按阈值机械采纳**；属于 **SFT 校准/证据语义** 范畴，控制器不干预。 |
| `mnw__Fake__Adobe_Firefly_v4…20aff…__q95`（Fake/Not tampered） | C 错 Fake/Tampered；D Uncertain/Uncertain（减少 FP） | PROBE 0.7106；T 非强（c1 0.708/0.396）；P 独立 c4 [767,74,1000,318] 响应 0.925、无同区反证，模型将其采纳为局部 Tampered；D 首轮无局部测量、LC 返回后仍保守为 Uncertain。 | **专家生成图误响应 + 模型独立候选过度采纳**；D 的 UP 到 Uncertain 是过度保守/弃权校准问题，是否真正改善需与 SFT 后的校准对照。 |
| `eb_gen_026_bird__edited`（Fake/Tampered） | C 正确 Fake/Tampered；D 错 Fake/Uncertain | C 5 轮 2 专家（T/P），局部 Tampered；D 首轮以“T c1 0.744/0.414、P c2 位于右下角水印区、局部编辑具体内容/方法未明确”结束；SR 触发 `bbox_candidate_mismatch` + `evidence_candidate_mismatch`，纠正引用后最终仍 Uncertain；D 记录 7 轮 3 专家，最后 `spatial_triggered=true, spatial_corrected=true, spatial_final_codes=[]`。 | **模型证据解读/结束要求过严 + 提示词保守化**；SR **事实纠正有效但未保留 Tampered 标签**，显示反馈文本可能把模型推向弃权；专家检测本身处于中等可靠性区间。**不能区分 SR 反馈与结束语义提示的独立因果**。 |
| `eb_gen_016_letter_style_real__edited`（Fake/Tampered） | C 正确 Fake/Tampered；D 错 Uncertain/Uncertain | C 7 轮 2 专家，局部 Tampered；D 首轮局部“已测量但证据有歧义”（T 0.786/P 0.810、同区 IoU 0.884，但可靠性中等）；LC `closing_gap` 返回 investigation，允许 PROBE，模型调用 PROBE（0.2503）；最终仍 Uncertain/Uncertain，8 轮 3 专家。 | **控制器返回调查/循环作用 + 模型证据解读与保守化**（本身局部证据支持 Tampered）；`phase_transitions` 证明返回调查实际发生，但**无法独立归因于 SR 或结束语义提示**（本样本未 spatial_triggered）。 |
| `autosplice__63067__edited`（Fake/Tampered） | C 正确 Fake/Tampered；D 错 Fake/Uncertain | C 7 轮 3 专家 Tampered；D 第 2 轮首 finish 称局部 Unmeasured/无工具调用，LC `coverage_review` 返回 investigation 并真正调用 T/P；D 最终 7 轮 3 专家、`candidate_adoption_audit_summary` 显示 `strong_candidate_count=1`、`strong_candidates_adopted_as_tampered=0`、`strong_not_adopted_not_discussed=1`；最终 reasoning 仍写“无任何工具调用，无局部编辑证据”（与已调用事实矛盾）。 | **模型状态/证据解读错误（未更新已测结果、丢弃强候选）** + **控制器只保证重试、未强制证据入账**；专家检测不是失败（存在强候选）。这是结束语义/返回调查最典型的负例。 |
| `autosplice__67476__edited`（Fake/Tampered） | C 错 Uncertain（无 bbox）；D 正确 Fake/Tampered | C 虽然 P c2 有强响应且 PIM 定位可改善，但模型因 PIM 无可靠性图/同区证据组织问题判 Uncertain；D 中 T c1 0.750/0.414 + P c2 0.850，同区 IoU 0.228，LC `local_closing`+`spatial_citation`（`evidence_candidate_mismatch`）重写后保留 Tampered，最终 bbox [43,127,930,889]。 | **模型证据解读/融合错误（C）+ SR 修正引用与模型采纳（D 正向案例）**；说明 SR 若只纠正事实而不强指令降级，可保留正确标签。 |
| `autosplice__44747__edited`（Fake/Tampered） | §14.150 C 为 Uncertain，§14.151 D 恢复 Tampered | 16 图：C 局部 Uncertain；D 7 轮 3 专家，T c1 [641,370,887,544] 响应 0.903/可靠性 0.814（强），P c1 响应 0.918、与 T mask IoU 0.897，最终 Fake/Tampered。 | **提示证据融合改善 + 模型正确采纳**（专家本来就有强证据）；并非专家检出提升。 |
| §14.148 PIM 正/负例：`51724__authentic`、`0824`、`55762__edited`、`026_bird__edited`、`67476__edited`、`3aac…Real` | 离线必要性/贡献分级 | `51724__authentic`：PIM 请求 c1 mean 0.122/peak 0.326/高响应 0，模型采纳阴性保持 Uncertain/Uncertain（正确）；B 同图也调用 PIM 但仍错判 Fake/Tampered，C 正确利用阴性；`0824`：PIM prior c1/c2/c3 高响应 0（c4 独立 0.596），模型明确“未复现”保持 Real/Not；`55762__edited`：PIM 请求 c1 mean 0.268/peak 0.722/同区支持 true（与 T 合并 c1 0.854/IoU 0.376），C 由 Uncertain 修正为 Tampered；`026_bird__edited`：PIM 请求 c1 mean 0.023/peak 0.588（阴性）但水印区 0.815，C 用它放弃 T 局部疑点→Fake/Not tampered 错；`67476__edited`：PIM c2 0.850 定位 bbox IoU .8456/mask .5917 显著优于 T 的 .1675/.2473，B 采纳正确、C 未采纳；`3aac…Real`：PIM 请求 c1 mean 0.0008/peak 0.102（强阴性）未被采纳，反被一致性重写推成 Fake/Tampered。 | **PIM 工具价值是双向的：阴性排除、同区弱支持、定位提升有效；但在模型不会正确解释时会产生误导或重复测量。** 归因包含 **模型证据解读/融合错误** 与 **提示/控制器重写**；离线反事实未同轨迹重跑，跨臂对照只能作证据分级而非严格因果。 |

### 5.2 归因小结
- **专家检测失败/领域局限**：`081_original`、`016_original`、`026_original` 的水印高响应；`9e37`、`dfe5`、`62b`、`SD15_836`、`Firefly_20aff` 的生成纹理/自然结构高响应；`026_edited` 的 TruFor 非强、PIM 对请求区阴性但对水印强。PIM/TruFor 的“高响应”并不等于局部编辑，watermark/生成纹理/自然结构必须被显式处理。
- **模型证据解读错误**：C 的 8 个 FP 中多数是模型把同区/独立响应解释为编辑（尤其 `9e37` 的请求区零响应 + 独立 PIM、`62b`/`dfe5` 的双非强或 PIM 强响应、`016/026/081` 的水印）；D 的 `63067` 甚至忽略已调用 T/P 和强候选，最终 reasoning 与动作历史矛盾；D 的 `026_edited`/`016_edited` 将中等可靠证据过度降级为 Uncertain。
- **调查策略错误**：§14.149 的机械全工具（90% 三工具）、§14.151 C 的 PIM 46/60；§14.155 D 的首调更多局部但强证据采纳下降，说明“任务拆解/首调改变”不等于“证据权重正确”。
- **控制器作用**：§14.154 冲突优先级/合并反馈使 sub13 从 9 轮失败转为 5 轮通过；§14.155 `spatial_citation` 精确纠正了 `9e37/67476/026_edited/016_original` 的引用事实，但 `026_edited` 最终降级、`63067` 重试后仍忽略证据，说明“事实校验”与“模型是否采纳”之间仍有断层；D 的 LC 返回 investigation 增加了 `016_edited` 等的轮次和不确定性。
- **格式/协议问题**：D60 格式重试 21、截断 18、协议违规 2，明显高于 C60 的 6/4/1；§14.154 旧 sub13 是预算耗尽/校验失败导致 synthesis 跳过，属工程可修问题，而非模型鉴伪能力问题。
- **无法独立归因的部分**：§14.151/§14.152 的 prompt+policy+tokenizer 同时变化；§14.155 的结束语义提示、SR 反馈、LC 返回机制同时上线，单次 D 运行没有消融；A/B/C/D 间存在采样/推理非确定性与后端差异（见 §14.166 已知后端偏移）；§14.148 的 PIM 贡献是离线轨迹分级而非重新执行的反事实实验；后续迁移必须用固定模型/缓存/同一样本的受控 A/B 再确认。

---

## 6. 重点问题 1–8 回答

### Q1. investigation/verdict 阶段分离是否值得保留？收益来自独立状态还是提示词/额外轮次？
- **独立状态本身没有行为效果**：§14.145 只读 tracker/abstention 回放与 smoke3 完全一致，收益仅在可观测性和审计。
- **阶段分离 bundle 有行为收益但无准确率收益**：§14.146/§14.147 带来了局部测量提前（首正式裁决前已测局部 4→12）、主动复测增加（4→22）；但 16 图总体 14→13、局部仍 8；60 图 B 总体 48、局部 33，低于 A 的 53/42。成本增加明显：B16 调用 35→45、轮次 5→7.375、PIM 5→15、端到端约 +75%；B60 调用 174、PIM 54/60、三工具 54/60、轮次 6.833、格式重试 19、校验失败 3。
- **收益来源不可归因于独立 state**：行为变化主要伴随拆分提示、`finish_investigation` 动作、额外 3 轮预算、双目标指令、LAST CHECK 返回调查一起出现；没有只启用 tracker 而保持原提示的对照（§14.145 恰好证明只读 tracker 不改变行为）。因此**独立状态值得以只读形式保留**；**三阶段+9 轮预算的默认运行时不应保留**，若未来要验证“阶段提示”本身，需去掉 tracker 注入/返回调查/额外轮次分别做 A/B。

### Q2. §14.150–§14.151 是否真正改善基于图像内容的自主首调？是否转化为检出收益？
- **行为层面：是（有条件的）**。原 16 图首调 PROBE/TruFor/PIM：§14.147 15/1/0 → §14.150 11/2/3 → §14.151 7/7/2；`clear_local_4` 局部优先 1/4→3/4→4/4；§14.150 把“具体异常却填 Suspected Region none”从 8→0，严格文本-动作矛盾 2→0。60 图 C 首调 42/15/3，D 40/20/0；明确局部疑点 4/4；具体局部疑点代理 C 77.3%、D 90%。这说明提示词确实能让首调更贴近局部疑点。
- **稳定性仍有限**：C60 首调 PIM 仅 3/60，D60 首调 PIM 0；D60 首调 TruFor 20/60（33.3%），PROBE 仍 40/60（66.7%）；且 §14.150 早期停止增加后被 LAST CHECK 返回抵消。
- **检测收益：否/未证实**。16 图 C150 局部 6（TP2）低于 B8（TP4）；D151 局部 5（TP4、FP2）；60 图 C 总体 50、局部 38、TP 12/18、FP 8/42；D 总体 48、局部 30、TP 10/18、FP 6/42；A 为 53/42、TP 12/18、FP 3/42。首调改变没有提高编辑检出或总体/局部准确率，反而新增 FP 与局部弃权。结论：**保留“让模型基于图像内容选首工具”的方向，但必须把 §14.150/151 的提示改动拆成最小单因素实验，不能作为已证明的检测增益迁移。**

### Q3. 为什么 §14.151 证据采纳/融合改善一些样本，却新增局部误报？
- **改善机制**：统一强候选/同区支持标准后，强 TruFor 采纳率 A 9/17=52.9%→C 11/17=64.7%，双同区 0/2→13/20=65%，强总 50%→70%；具体恢复案例为 `44747__edited`（T 0.903/P 0.918 强同区，Uncertain→Tampered）和 `026_bird__edited`（T 0.786/P 0.810 同区 IoU 0.884，Uncertain→Tampered）；`67476__edited` 在后续 D 通过 PIM 定位+空间修正恢复。
- **新增 FP 机制**：§14.153 的 8 个 FP 分三类：水印/非目标结构 3、生成纹理/模型固有大异常 3、自然图 2。关键在提示把“无可见水印/自然边缘解释”<u>不能直接反驳高响应</u>写成了过宽的“无具体同区反证即可采纳/双非强同区也可升级”，模型因此：
  - 在 `081_original`、`016_original`、`026_original` 把可见水印上的 T/P 高响应当编辑；
  - 在 `62b` 把 T .840/可靠性 .474 与 P .853 两个非强同区候选升级为 Tampered；
  - 在 `dfe5` 把 P .955（无可靠性图）+ T .719/.337 作为强同区支持；
  - 在 `9e37` 请求区 mean .0019/高响像素 0 仍采信 P 独立候选 0.817；`Firefly_20aff` 采信 P 独立 c4 .925。
  - 另 `SD15_836` T 0.776/0.650 单专家刚过强档即被采纳。
- **结论**：收益是“强证据不再被轻率弃用”，副作用是“把强度阈值当充分条件、忽略反证/水印/自然结构和请求区与独立区差异”。后续若迁策略，应限制为：强 TruFor 且同区可靠性达标、双强同区支持、PIM 仅作同区支持而非独立越权；以及明确水印/自然结构/生成纹理的可解释反证规则，并优先通过 SFT 校准。现有数据不能把 8 个 FP 全部归因于 §14.151（专家本身对生成纹理敏感），但提示规则的宽泛方向是明确诱因。

### Q4. 为什么 §14.155 局部优先更多，但最终局部准确率和强证据采纳下降？
- **数据变化**（C60→D60）：首调局部优先 18/60→20/60（TruFor 15→20，PIM 3→0）；具体局部疑点局部优先 77.3%→90%；但局部准确率 38→30、编辑检出 12→10、局部弃权 12→23（编辑 4→7、未编辑 8→16）、强证据总采纳 70.0%→42.9%（强 TruFor 64.7%→47.1%、双同区 65%→52.6%、强 PIM 100%→55.6%）；格式重试 6→21、截断 4→18。
- **直接原因**：
  1. **结束语义提示更保守**：D 首轮 finish 常见“局部已测量但证据有歧义/未提供具体编辑内容和方法”（`016_edited`、`026_edited`），把中等可靠同区响应要求到更高确信度，最终改 Uncertain；`026_edited` 的 T 0.744/0.414、P 0.806 处于非强区间，D 将“未获强候选”进一步解释为“不提供具体编辑内容”，从 Tampered 降级。
  2. **空间引用反馈/返回调查的副作用**：`026_edited` 触发 SR 并纠正引用但最终 Uncertain；`016_edited` 被 LC `closing_gap` 返回 investigation，增加 PROBE 后仍 Uncertain；`63067` LC 返回后调用 T/P，但最终 reasoning 仍称“无任何工具调用/未测量”，并丢弃 1 个强候选（`strong_candidates_adopted_as_tampered=0`），属模型状态更新失败。
  3. **首调更多局部不等于会利用**：PIM 首调降至 0、格式/协议失败增加，说明模型在更复杂的结束语义约束下更不愿下 Tampered 结论；模型证据解读/停止策略问题大于专家检出问题（T/P 在多数退化样本仍给出同区高响应）。
  4. 局部误报下降（8→6）和 `67476__edited` 恢复是正向，但被编辑检出/召回下降抵消。
- **归因边界**：D 同时上线“结束语义提示重写 + SR 校验 + LC 返回/重写 + `region_roles` 证据说明”，单次运行无消融；**无法把下降单独归因于 SR 校验器**，现有轨迹只能证明组合效果。后续要么只迁纯事实 SR（不动结束提示/返回策略），要么把结束语义作为 SFT/受控 prompt 实验单独验证。

### Q5. 哪些 PIM 调用真正改变错误判断，哪些只是重复测量？如何保留自主性又减少无用调用？
- **真正改变的**（§14.148 16 图离线分级）：`51724__authentic` PIM 阴性（请求区 mean 0.122/high=0）阻止把镜片反射误判，保持 Uncertain/Uncertain；`0824` PIM 对 prior c1–c3 高响应=0 排除 TruFor 误响应，维持 Real/Not；`55762__edited` PIM 同区弱支持（c1 mean 0.268/peak 0.722/same_region=true）结合视觉过渡把 Uncertain 改 Tampered。还有 `67476__edited` 的 PIM 定位增益（bbox IoU .8456/mask .5917 vs TruFor .1675/.2473）和 `3aac…Real` 的强阴性，但当前引用版本 C 未采纳（属模型解读问题）。
- **无新增/低价值**：16 图中 6 例低价值重复、4 例合理但无新增；触发原因包括 absolute_certainty 3、tool_completion 1、last_check_pressure 1、capability_mismatch 1（用 PIM 判断其不具备的整图 AI 生成/来源）；60 图 C 调用 46/60，64 个新候选事件只采纳 10 个，D 60 个只采纳 8 个，单次定位改善各 1 例；C 还有 0 例局部降级疑似，D 3 例。
- **有害**：`026_bird__edited` 的 PIM 阴性/水印响应被用于放弃 TruFor 局部疑点→Fake/Not tampered；`3aac…Real` 强阴性未采纳并叠加冲突重写；60 图 FP 中 PIM 对 `9e37`、`Firefly_20aff`、`62b`、`dfe5` 等的独立/同区响应参与升级。
- **建议**：保留自主调用，不恢复“必须调用 PIM/全工具完成”。把 PIM 调用理由收敛为可验证的未决问题：(a) 具体原图疑点或 TruFor 候选未被覆盖/定位不清需 PIM 补充；(b) TruFor 高响应但同区可靠性不足、需要同区复核；(c) 已有同区冲突/请求区与独立候选不一致需要核清；不为“绝对确定/补全工具列表/判断整图生成来源”调用。提示中要求模型写出“PIM 要解决的具体疑点”，并区分请求区 mean/peak、独立候选与同区支持；评估时记录调用前后的局部/总体判断变化、是否新增候选/采纳、是否导致降级/新 FP。这适合先用 prompt 最小版 16→60 验证，再纳入 SFT 价值判断轨迹。

### Q6. §14.154 最终标签一致性/预算修复能否独立迁移？当前 main 是否已有等价实现？
- **可独立迁移**：§14.154 改动集中在 `state_machine/controller.py`（冲突优先/反馈合并/额外 final-only/`local_downgrade_audit`/`turn_accounting`）和对应测试，不依赖 §14.146–§14.151 的提示词/三阶段才能成立；只要对齐 main 当前 `MAX_MODEL_TURNS=6`、`verdict_validation`、`local_downgrade` 字段和独立 synthesis 状态机即可。
- **main 现状**：已有基础 `_local_tampered_overall_conflict` + `_final_validation_feedback`（当 `model_turn_count < MAX_MODEL_TURNS` 允许一次重写），并记录 `verdict_validation`、`local_downgrade` 布尔；但**没有**：①在 LAST CHECK 前的冲突优先排序；②将 coverage_review/other closing/certainty 提示合并为一次四点反馈；③预算耗尽/强制结论后的额外 final-only 轮（最多 1 次，禁工具）；④`local_downgrade_audit`/`turn_accounting`/`corrected_calls_requested/executed` 细账。因此不是等价实现，而是可增量补齐的基础版。
- **证据与成本**：三张冲突样本全部修复，vvf 1→0、synth 2→3、轮次 7.0→5.0、调用 7→6；分支测试 11 项覆盖最后轮/强制结论路径。迁移成本中等（controller 深判终局/轮次循环、与 main 的格式诊断/AD-1/独立 synthesis 对齐），行为风险低，建议 **B 类第一优先**。

### Q7. §14.155 空间引用检查能否与调查结束语义拆开？是否造成过度返回/弃权/阻碍证据采纳？
- **代码上可拆**：`evidence_tokenizer.py` 的 `region_roles`/空间事实（请求区/检测候选/最终可疑区）、controller 的 `_bbox_relation`/`_requested_region_measurements`/`_spatial_facts_text`/`_semantic_expansion_*`/`_structured_region_citation_findings` 扩展、`spatial_citation` 复核条目可以独立成“事实校验器”；`mllm/message_builder.py` 的调查结束语义重写、LC 返回调查/权限、阶段 prompt 可以保持 main 现状不迁。
- **实际效果**：D60 触发 8/60，纠正 4（`9e37`、`67476`、`026_edited`、`016_original`），最终未解决 2（`dfe5`、`026_original`），请求区低响应 7，最终区域与引用候选完全不相交 0，语义扩展解释 1，文本误引用 0（C 3）；`67476__edited` 在事实纠正后保留 Tampered 是正向案例。说明校验器确实能识别“引用错候选/错区域/请求区低响应当同区支持”。
- **但绑定后有明显副作用**：D60 相比 C60 局部弃权 12→23、强采纳 70%→42.9%、`026_edited` 降级、`016_edited` 返回后 Uncertain、`63067` 重试后仍丢强候选；SR 反馈与结束语义/返回调查共同导致保守化和格式重试上升（6→21）。单次 D 无法分解“纯 SR 事实反馈”和“提示词重写/返回调查”的贡献，不能据此判定 SR 本身必然导致降级。
- **建议**：拆出纯事实 SR，约束为：只修事实/引用/区域角色错误，反馈只要求“修正描述或引用”；不得输出“改判 Uncertain/降级/必须返回调查”；不改变总体/局部标签枚举，不触发自动复测；对每个触发记录 codes、纠正、标签是否变化、格式/轮次增量。先在已有 60 图离线回放模拟，再 16 图 A/B（只开/关 SR，固定 prompt），达标后再 60 图；若发现标签变化/弃权增加，退回仅报告不改裁决的审计模式。

### Q8. 当前 main §14.166 的问题分别对应哪些历史改动？
- **§14.166 当前问题**（A 为正式基线）：首调 PROBE 189/200（94.5%）、TruFor 11、PIM 0；TruFor 200/200 固定调用、PIM 22/200（11%）；局部 130/200、TP 35/60、FP 10/140、局部弃权 41（编辑 6 + 未编辑 35）、both 115；强候选未采纳 6（真编辑有强候选 30）；强 TruFor 高响应高可靠子集真编辑检出 24/31、双专家同区子集 33/50；总体 162/200、Real FP 8/80、总体弃权 16；格式重试/截断 22/22。
- **对应历史改动**：
  - **首调高度 PROBE、PIM 低主动** → §14.150/§14.151 的首调/停止/`Suspected Region` 提示与状态/动作一致性；历史 16 图首调变 7/7/2、60 图 C 42/15/3、D 40/20/0，但检出无收益；只能作为 C 类最小提示实验，目标是把明确局部疑点的首调从 PROBE 转向局部专家，**同时以调用数与 FP 不增为约束**。
  - **固定 TruFor 调用**（A 200 全调用）→ 历史 §14.150/151 已让首调出现 TruFor/PIM，但仅改变首调并不减少总 TruFor（C/D 仍 59–60/60 调用）；需要的是停止/价值门控（何时不必调用局部工具或 PIM），这部分历史证据不支持“全工具完成”；应结合 §14.148 PIM 价值门控做 C 类实验，而不是三阶段强制流程。
  - **局部强证据未采纳、局部弃权高、定位低** → §14.151 采纳/融合与 §14.155 空间引用校验/A-D同步；历史 C60 强采纳 70%、双同区 65% 优于 A（50%、0/2），但局部 FP 8 vs 3；§14.155 纯 SR 可提高引用正确性，但其 prompt/返回组合降低采纳。main 应优先迁 §14.154 工程一致性、只读 §14.145、拆分 SR，再用 SFT/受控 prompt 解决“强证据采纳 vs 水印/生成纹理误报”的校准矛盾。
  - **格式/最终一致性/预算** → main 已有 §14.163/14.164 格式修复与基础校验；§14.154 补冲突优先级/合并反馈/额外 final-only/审计，是当前 200 图中 vvf=0 但历史冲突案例仍存在的稳健化项；不要引入分支三阶段的格式负担（D60 重试 21/截断 18）。
  - **PIM 使用少但收益不明** → §14.148/150 必要性与价值门控；当前 main 22/200 PIM 调用、C historical 46/60 但新候选采纳仅 10/64；先做价值门控 prompt/SFT，不应强制全调用。
  - **总体/局部校准、跨域难例（EditBench/AutoSplice/generated_base_edited）** → 历史 §14.153 已给出 SFT 问题清单（水印/生成纹理/自然结构、强度阈值、停止/继续、PIM 价值）；这属于 D 类，不是控制器可堆规则解决的。

---

## 7. 迁移决策表（A–E）

| 类别 | 历史版本/提交 | 改动/代码位置 | 实验证据 | 迁移成本/依赖 | 可能影响/风险 | 建议处理 |
|---|---|---|---|---|---|---|
| **A 保留** | main 当前（含 `e1ce50c5`/`e12c9366`） | 正式 A/C/D profiles、`mllm/runtime_profiles.py`、`scripts/run_deep_profile.py`、vLLM 0.35/prefix cache/BI；`utils/evidence_ledger.py`（AD-1 `bb01f818`）、`utils/parser.py`/`format_quality.py`（§14.163/14.164）、独立 `natural_report_v3` synthesis、基础最终校验与结构化引用检查 | §14.166 A162/C156/D160（局部 130/128/127），A 为正式质量基线；AD-1 回归 30/30；全量 2005 passed；后端差异与加速代价已记录 | 无迁移成本 | 覆盖会回退 AD-1/格式/加速 | **保留，不替换为分支旧版**；作为后续迁移基础 |
| **A 保留** | 历史 §14.141 baseline 分析口径 | 统一 `eval200_14142_common.regions_iou` 与真值 manifest 口径 | 本复盘重算与 §14.166 官方 A200 一致；60/16 计数核对 | 无 | 仅口径需文档化 | 继续作为离线评估口径 |
| **B 优先迁移** | §14.154（`16f2847b`–`553f02c4`，核心 `622ed0e5`） | `state_machine/controller.py`：冲突优先校验、合并四点反馈、额外 final-only 轮（最多 1/次）、`local_downgrade_audit`、`turn_accounting`、`corrected_calls_requested/executed`；`tests/test_final_validation_budget_14154.py` | 3 张冲突样本：总体 2/3→3/3、vvf 1→0、synth 2→3、轮次 7→5、调用 7→6；`sub13` 9 轮 failed→5 轮 pass_after；测试覆盖 last-turn/forced path | 中；依赖 main 当前 `verdict_validation`/`MAX_MODEL_TURNS=6`/synthesis/格式修复；不依赖三阶段 | 低风险；需保持 main 格式诊断与 AD-1 顺序；额外轮仅终局、禁工具，避免拖长正常样本 | **第一优先独立迁移**（单独分支/单 commit 可回滚） |
| **B 优先迁移** | §14.145（`a25f9640`） | `state_machine/investigation_state.py`、`state_machine/abstention_reasons.py`；只读快照/原因记录；不加提示词/动作许可 | 60/60、33/33 回放一致；smoke3 零行为变化；14 tests | 中；controller 记录 hook 较多，但只读字段不改控制流 | 低风险；字段体积/记录兼容需灰度；语义需文档化 | **迁移只读审计版**，默认只记录不注入 |
| **B 优先迁移（拆分后）** | §14.155 的事实校验部分（`1d62e3d8`） | `state_machine/evidence_tokenizer.py` 的 `region_roles`/空间事实；controller `_bbox_relation`/`_requested_region_measurements`/`_spatial_facts_text`/`_semantic_expansion_*`/`_structured_region_citation_findings` 扩展；`tests/test_investigation_spatial_14155.py` 中事实断言 | D60 触发 8、纠正 4、最终未解决 2、误引用 0（C3）；`67476` 正向；但绑定结束语义会降采纳/增弃权 | 较高；要与 main 现有引用检查/AD-1/§14.163 对齐，避免双重触发；纯事实模式需去掉返回/降级反馈 | 中风险：反馈文本可能诱导改判；必须默认仅改写引用、不改标签/不返回；需要单测与 16 图 A/B | **拆出纯事实校验器后再迁**；与结束语义/prompt 重写切割；若标签变化超阈值则退回只读审计 |
| **B 支持项** | §14.148/§14.153（`33c64674`/`7eabdc83` 系列） | 离线审计/统计脚本与问题清单（PIM 必要性/贡献、FP 分类、标签冲突时间线） | §14.148 分级、§14.153 I-01–I-12/S-01–S-05 | 低；独立分析脚本，不接运行时 | 无运行时风险；只读数据 | 可作为迁移后的回归/分析工具参考，不改变运行时 |
| **C 需单独验证** | §14.151（`f1eaebd1`） | `mllm/message_builder.py`、`state_machine/candidate_policy.py`（CN_DEEP/EN policy）、`evidence_tokenizer.py` deep notes、controller 采纳审计；`tests/test_deep_evidence_adoption_14151.py` | D16 强 TruFor 4/7 双同区 4/7；C60 强 TruFor 64.7%、双同区 65%、强总 70%，但 FP 8/42、局部 38、总体 50；8 FP 分三类 | 中高；需在 main prompt 上做差量，不能带旧三阶段；需定义水印/自然结构反证、双非强同区限制；需要受控 16→60 A/B | 高收益潜力但高 FP 风险；若规则过宽会复制 C60 的 FP/降级 | 作为**独立 prompt/策略实验**，先限“强证据同区支持”，显式保留水印/自然结构反证、禁止双非强升级；未达不迁 |
| **C 需单独验证** | §14.150/§14.151 首调与 `Suspected Region`（`25577cf9`、`f1eaebd1`） | `mllm/message_builder.py`、`user_requests.py`（仅双目标/首调措辞相关段）、`controller` 状态一致性（最小化） | 首调 11/2/3→7/7/2，clear_local_4 4/4，具体局部疑点代理 77–90%；但局部/总体准确率未升、D60 首调 PIM 0、LC 返回抵消 | 中；须与 DB 阶段/全工具要求/LC 返回策略拆开；只做 prompt 最小版 | 行为改善但不直接转化为检出；可能增加早期停止或局部调用 | **独立最小 prompt 实验**：只改首调/Suspected Region 说明，固定其他；以局部 TP/FP/调用/轮次共同判定 |
| **C 需单独验证** | §14.148/§14.150 PIM 价值门控（`33c64674`/`25577cf9` 提示相关） | prompt 指导（非硬控制器规则）：PIM 调用理由、请求区 vs 独立候选、何时不调用；可保留自主权 | 16 图必要性 5/5/5/1/0；PIM 正例与有害例；60 图调用 46/60 但采纳 10/64、8/60 | 低中（仅 prompt 与评估字段）；需设计“调用后判断变化/采纳/新 FP”指标 | 可能减少无效调用，也可能漏掉有效阴性复核（51724/0824） | 先做 16→60 单因素实验；若无效直接纳入 SFT，不堆控制器 |
| **C 需单独验证（低优先）** | §14.147 双目标最小措辞（`8ec469f5` 中 `user_requests.py` 双目标段） | 只保留“两个问题独立、即使整体 Fake 仍需局部调查”的措辞，不迁 `finish_investigation`、阶段提示、LC 返回与三工具完成 | §14.147 C16 局部 8、机械三工具 16/16；无准确率提升；§14.152 C60 局部覆盖较好但 FP 升高 | 低；但需严格隔离 | 若不加阶段/工具约束可能帮助双目标覆盖；与现有 prompt 重叠需重跑 | 明确不作为首轮迁移；仅在首调/证据融合实验设计时作为控制变量 |
| **D 后续 SFT** | §14.153 问题清单（`7eabdc83`–`c4b1dd44`） | 训练数据/评测：水印/logo/自然结构反证、生成纹理 vs 局部编辑、TruFor 强档（≥.75 且可靠性≥.60）、PIM 无可靠性图/高响应≠高可靠性、同区 vs 独立候选、请求区低响应、局部编辑具体内容说明、不确定时停止边界 | 8 FP 三类；`63067` 强候选未采纳；`026_edited`/`016_edited` 过度降级；`sub13` 标签规则冲突；C60 局部 FP 8 vs A3 | 高；依赖稳定工程/提示与高质量轨迹；需新训练/留出评测 | SFT 过拟合原 60/200 风险；需新 200 图跨域评测与 hold-out | **不要用控制器规则替代**；在工程/提示稳定后做 SFT 校准，原 60/200 仅作 eval |
| **D 后续 SFT** | §14.148 PIM 价值判断 | 训练轨迹：何时请求 PIM、如何写调用理由、如何解释阴性/同区/独立候选、何时承认 PIM 无新增 | 3 有效/6 低价值/1 有害/2 有效未采纳；C/D 60 图采纳率低、3 例 D 阴性致降级疑似 | 中；可与 Q5 的 prompt 实验衔接 | 可能改善自主调用与证据解释；需防学会套话“调用 PIM 再确认” | 在 §14.148 分级数据与受控轨迹上建设 SFT 样本 |
| **E 建议放弃** | §14.146/§14.147 三阶段默认运行时（`57532697`、`8ec469f5`） | `mllm/message_builder.py` 分阶段 prompt、`utils/parser.py` `finish_investigation`、controller `_phase_*`/返回调查/9 轮、`main.py`/`qwen_client` request_mode | B16 O13 vs A14、B60 O48/L33 vs A53/L42；调用 174、PIM 54/60、三工具 54/60、轮次 6.833、格式重试 19、vvf 3；C/D 亦未超 A | 高；与 main parser/AD-1/§14.163/加速冲突 | 成本上升、局部 FP/弃权与格式开销，无准确率收益 | **不整体迁移/不设默认**；保留只读 tracker 与经验证的单点工程（B） |
| **E 建议放弃** | §14.147/§14.150 强制三工具/全面完成与“绝对确定”调用动力（`8ec469f5`、`25577cf9` 相关 prompt） | 提示词要求所有工具/保证充分性、把未用工具作为继续理由 | B60 PIM 54/60、三工具 54/60；C60 PIM 46/60 仅采纳 10/64；16 图 absolute_certainty 3、tool_completion 1；有害案例 026/3aac | 低（回退简单） | 重复测量、浪费调用、增加 PIM 误导机会 | **不迁**；以 Q5 价值门控替代 |
| **E 建议放弃** | §14.155 调查结束语义 prompt 重写 + 以 SR 反馈驱动降级/返回（`1d62e3d8` 中对应部分） | `mllm/message_builder.py` 结束语义/证据门槛、controller LC 返回/重写反馈文本 | D60 L30/TP10/abstain23/强采纳42.9%/fmt21 vs C60 L38/TP12/abstain12/强总70%/fmt6；`026_edited`/`016_edited` 降级、`63067` 丢强候选 | 中（prompt/反馈删除即可隔离） | 明显副作用：过保守/超弃权/阻碍证据采纳；SR 事实校验本身可保留（B） | **放弃整套结束语义/反馈触发**；只保留拆分后事实校验，先单测/16→60 验证 |
| **E 建议放弃** | 历史分支旧 parser/controller/qwen_client 覆盖 main | `state_machine/controller.py` 旧版、`utils/parser.py` `_scan_top_level_full` 等、`mllm/qwen_client.py` request_mode 旧实现 | main AD-1/§14.163/§14.164 已更新、2005 tests；分支缺这些且旧基线 2002 tests | 高 | 回退已验证的工程/加速修复，产生双重检查/格式回归 | **禁止直接 cherry-pick/覆盖**；按 main 接口增量重写 |

---

## 8. 后续实施路线（建议，等待确认后才开分支）

### 8.1 基线与分支
- **基线**：`main @ f6316abe`（本轮文档提交后的 main；不改历史分支 `8c09384f`）。新分支建议从最新 main 创建，命名如 `codex/deep-strategy-migration`，不直接 merge 历史分支。
- **固定实验条件**：模型 Qwen3-VL-8B-Instruct 原权重 BF16 greedy，同一 A 串行正式配置（`deep_serial_a`）与相同专家缓存/prompt 哈希；所有 prompt/记录保留 hash；16 图为原 16 代表样本，60 图为原 60 清单，二者可比较；新 200 为后续新建跨领域集，原 60/200 仅评测，绝不入 SFT 训练。

### 8.2 第一轮：纯工程迁移（先做，低策略风险）
1. **§14.154 标签一致性/预算修复**：在 main 当前 controller 基础上实现冲突优先、合并反馈、额外 final-only 轮（最多 1 次，无工具/no 普通 LC）、`local_downgrade_audit`、`turn_accounting`；补 `tests/test_final_validation_budget_14154.py` 等价用例（最后轮、强制结论、已有合法 verdict、禁工具、不可无限重试、与格式诊断/AD-1 顺序）。先在 3 张冲突样本与原 60/200 记录上做离线重放/单测，确认不改变已合法轨迹；再 16 图 A/B。
2. **§14.145 只读追踪**：把 `InvestigationTracker`/`abstention_reasons` 作为默认关闭的只读观测字段，记录状态快照、未测/失败原因、轮次账本；不注入 prompt、不参与 action permission。对已有 60 条记录做字段回放，确保标签/调用/轮次零变化；U300 采样记录大小可控。
3. **§14.155 纯事实空间引用校验**：仅迁 `region_roles`/bbox 关系/请求区测量/同区引用事实；反馈只要求改正引用或描述，不写“降级/改判/必须返回调查”措辞，不改变标签枚举、不触发自动复测；默认 `audit_only`，验证后开 rewrite-only；用单测覆盖 `026_edited`（引用错位但保留 Tampered 能力）、`67476__edited`、`9e37` 等。

**第一轮验收门**：16 图 A/B 中总体/局部/FP/弃权/平均调用/平均轮次无回归；3 张冲突样本全部通过且不增轮次；离线 SR 触发例中事实纠正率提升且不出现无新证据的标签降级/返回调查；完整 pytest 通过。若任一不达标，只保留 audit-only 或回退对应项。

### 8.3 第二轮：策略单因素实验（每次只改一项，先 16 后 60）
- **E1 首调/`Suspected Region` 最小提示**：只改 §14.150/151 的首调与区域填写指导，不带三阶段/LC 返回/全工具强制；指标首调分布、明确局部疑点局部优先率、局部 TP/FP、总体、调用/轮次。目标：局部优先率升且 FP 不升；若只改变行为不改善质量，停止推广。
- **E2 证据采纳/融合窄规则**：只加“强 TruFor 同区可靠性≥.60 / 强 PIM 同区支持 / 双强同区”的最小规则；明确水印/自然结构/生成纹理反证，不把双非强同区自动升级，不把“无水印解释”直接当充分；对比 C60 与 A 的 FP 差，先 16 图杀停高 FP。
- **E3 PIM 价值门控**：只改提示/记录字段（调用前疑点、请求区 vs 独立候选、调用后是否改变判断/采纳/新 FP/降级），不加硬性次数限制或全工具要求；16 图看无效调用/有害调用是否下降、有效阴性复核是否保留。
- 每个实验记录 prompt 哈希、样本顺序、同缓存、随机种子；与当前 main 基线（加上已迁工程）做配对比较；60 图只晋级通过 16 图且未恶化 FP/弃权的实验。

### 8.4 第三轮：新 200 图、SFT Base 与千图横向评测
1. 工程和提示策略冻结后，建立**新 200 图跨领域验证集**（明确与原始 60/200、SFT 训练集不重叠；固定真值 mask/样本顺序与锁定 manifest）。
2. 冻结 SFT Base（可以是当前 Qwen3-VL-8B-Instruct 或后续基座），在高质量轨迹上做 SFT：重点覆盖水印/自然结构反证、强证据与可靠性区分、同区/独立候选融合、PIM 价值判断、停止/继续和标签一致性；训练集与评测集隔离（原 60/200 只作 eval）。
3. 按 `16 图 smoke → 60 图回归 → 新 200 图主评 → 1000 图吞吐/稳定性` 顺序验收；指标沿用本文件统一口径，增加强候选采纳、PIM 有效/有害调用、局部弃权、格式/校验失败、时延/显存/吞吐。

### 8.5 设计原则（避免重蹈历史副作用）
- **先工程后策略**：能由确定性校验/预算/审计解决的问题，不靠提示词堆叠。
- **不增加无限控制器规则**：优先只读观测、事实校验（不改标签）、最多有界 final-only 修正；任何“强制返回调查/强制全工具/强制降级”必须用数据证明。
- **模型自主性保留**：首调、PIM 调用和停止保持模型决定；控制器只提供状态事实与明确边界；用 SFT 提升模型价值判断而非用更多硬规则替代。
- **每次只验证一个变量**：prompt/证据政策/SR/阶段逻辑分开；记录 prompt hash、调用/轮次/预算/格式指标；不把 16 图波动外推为 60/200 结论。
- **不以合并历史分支为目标**：只迁通过验证的最小实现，保持 main 的 AD-1、格式修复、加速配置和独立 synthesis 不回退。

---

## 9. 附：本轮验证与边界记录
- 已核对历史分支 `codex/deep-investigation-state @ 8c09384f` 与 main `f6316abe` 的共同祖先、分支 57 个提交、§14.145–§14.155 plan 记录和现有结果文件；未修改分支。
- 已从原始 records/manifest 重算全部表格的总体/局部/弃权/调用/PIM/轮次/格式/采纳/定位指标，并对照历史 summary 与 §14.166 官方报告（定位采用 main `regions_iou` 统一口径，文中已注历史首框口径差异）。
- 本轮**未运行任何模型推理、训练或新评测**；未改动 `main.py`、`state_machine/`、`mllm/`、`utils/`、提示词或运行配置；未触碰未跟踪文件 `dataset/benchmark200_v2_preview.zip`。
- 后续行动需用户确认后再从 main 新开分支实施；当前停止于复盘文档交付。
