# §14.148 当前提示及代码中的调用倾向分析

范围：§14.147 实际投递请求/调查 system/工具描述/候选证据提示/finish 规则/LAST CHECK 反馈与控制器的实际代码；区分**代码硬限制**、**提示词倾向**与**模型自身行为**（附实际输出）。未修改任何运行时代码/提示。

## 1. 实际投递的用户请求与系统提示

- 用户请求（`user_requests.py:19-28`，§14.147 实际投递 207 chars/117 tokens/`88c5a93948f0fa6f`）：问题1“图像总体是否存在 AI 生成、局部篡改等造假行为？”在前，问题2“图像是否存在局部内容编辑…如果存在，请定位可疑区域并说明判断依据”在后；“两个问题均需独立调查…请根据图像内容和调查需要自主选择专家工具”。双目标独立强调客观提高了局部调查覆盖率，但问题顺序与“总体”先行使模型易先做整体确认。
- 调查 system（实际产物 `sft_data/deep_dual_investigation_14147_20261218/analysis/prompts/c_investigation_system_prompt.txt:7-30`）：AVAILABLE ACTIONS 顺序为 **probe → trufor → pim**；probe 描述 8-16 行最详细（`whole_image_origin` / 分数区间 / 阈值 0.5 / 高分指向 Fake），trufor 17-23 行，pim 24-30 行。实现上 `experts/capability_registry.json` 的 order：probe=10、trufor=40、pim=50，`mllm/message_builder.py:788` 按 `(order, call_id)` 排序，因此工具清单始终 PROBE 首列、局部工具靠后。
- 工具描述并非没有局部首调支持：实际 system prompt 第19行写“Either local tool may be called first; the other may re-check…”，第20行 TruFor“can be called first for a general local check… If original already shows a concrete filled/redrawn/replaced region… PIM can be called first instead”，第27行 PIM“It can be called FIRST when the original image already shows a concrete region that looks filled, redrawn or replaced…”。《message_builder.py:1103-1107` `_CALL_ORDER_SENTENCE` 也明确允许 initial observation 有 concrete local suspicion 时先调局部工具；`1181-1187` 调查版保留该句。**提示文本层面允许局部/ PIM 首调，但顺序锚定和模型行为未遵循**：16/16 首轮 `Suspected Region: none`，15/16 首调 PROBE、1/16 TruFor、0 PIM。

## 2. 提示词对“剩余工具/解释成本”的强调

- `INVESTIGATION_PHASE_HEADER`（`mllm/message_builder.py:887-940`）反复要求 After EVERY returned expert measurement, assess BOTH targets，并明确列出 `(c) Could the remaining tools materially change either target's judgment, improve localization, or resolve conflicting evidence?`；同时写“Unmeasured target… natural-looking original image, or no visible anomaly are NOT by themselves sufficient reasons to skip local investigation”“If TruFor already gives sufficient reliable local evidence, you may adopt it directly; do not call PIM merely to complete the tool list”“If a TruFor candidate region has concrete doubts (low reliability, insufficient coverage, unclear localization), you may call PIM”。
- `_INVESTIGATION_RULE_1`（985-996）：“check whether an unused served tool is currently callable and could materially change either target's judgment, improve localization, or resolve conflicting evidence. If so and the budget allows, call it; otherwise you may finish.” finish 解释需“remaining tools would not materially change either target's judgment, localization, or evidence interpretation”。
- `_INVESTIGATION_RULE_5`（1019-1039）：虽明确“no minimum number of expert calls and controller does not require measuring both dimensions or calling PIM”“adopt sufficient reliable TruFor evidence directly without calling PIM merely to fill a tool”，但紧接着规定“if a served, applicable, currently callable tool could materially answer that target, call it unless existing evidence already reliably answers it”，并要求“When you finish without using a remaining tool, explain why it cannot materially improve…”。
- finish 指导与规则11（1049-1066）、PIM untried 句（`1126-1130`；调查版替换 `1214-1221`）：“Before you finish the investigation while PIM is still untried, decide once whether PIM's map could resolve a specific uncovered or unreliable content region… if it could and the budget allows, call PIM… do not leave an unused relevant tool unexplained or write that PIM is needed without calling it.”
- 状态块（`state_machine/investigation_state.py:860-906` `prompt_state_block`）在每次证据返回后输出每维 `status/measured/remaining/unused`，以及 `当前允许动作：call_trufor / call_pim / finish_investigation`、预算剩余；`investigation_state.py:267-295` 动态计算可用工具。虽然注明“Measured 不代表证据充分或支持任何标签”，但每轮把“剩余工具+可调用动作”摆在眼前，模型倾向把 remaining 当成待办清单而非可跳过项。
- 实测倾向：模型在 PIM 前常以“可靠性不足/需二次检测/确认异常是否真实”作为调用理由，即使 TruFor 低分或强候选已足够（0858 理由原文“为确认是否存在局部编辑，需调用PIM进行二次检测，以验证TruFor的异常响应是否真实或可解释”；44747 “TruFor 高响应高可靠，但原图内容无明显编辑痕迹，需调用 PIM 进行复核”；SD15 同型）；51724 edited 出现直接自相矛盾：“PIM为地图型工具，仅在图像已有明确可疑区域时优先调用，当前无明确可疑区域，故无需调用PIM。”但紧接输出 `<call_pim></call_pim>`（`observed in C trace turn 3`），说明“未用工具需解释/补齐”压力可使推理与动作脱节。

## 3. PIM 难以跳过的具体机制

- PIM 是唯一“第二局部图”工具；任何 TruFor 候选可靠性偏低（16 张 39 个 TruFor 候选中 24 个可靠性<.60：5 个<.4、19 个 .4–.6）都会触发提示中的“concrete doubts (low reliability, insufficient coverage, unclear localization) may call PIM”。配合 RULE_5“PIM untried 必须决定调用或解释”和 finish 必须论证剩余工具不能改善，模型最省力路径是调用 PIM，而不是承担比较强的 explanation 义务。
- LAST CHECK 候选复核进一步推动：`state_machine/controller.py:1843-1850` 的 `_REVIEW_SUBSTANTIVE_COVERAGE_CODES` 包含 `local_manipulation_without_trufor`、`local_uncertain_without_trufor`；`_phased_coverage_findings`（2018+）在返回调查时提示“局部编辑可能肉眼不可见…可补测当前允许局部专家之一（一位有效局部测量即可，不要求全部）”；`_candidate_policy_gap`（1022+）与 `_candidate_exclusion_gap`（987+）在 Not tampered 下对“未解释的高响应/低可靠候选”发起 `candidate_exclusion`，代码在 5831-5897 对候选逐项列出并触发 review；`_phased_review_finding`（2225-2358）反馈“你准备判定局部无编辑，但以下高响应候选没有得到同区域排除依据…请判断是否需要补测：如需输出一个当前允许的局部 <call_x>；如无需补测，请在 finish 逐项具体说明…”。当只剩 PIM 未测时 allowed_tools 仅为 `['pim']`（例如 Midjourney303 第二次 LAST CHECK），模型选择调用 PIM 而非逐项辩护（最终仍 Not tampered）。
- 16 张 C 中 LAST CHECK 触发 11/16 样本、19 条检查（coverage_review 7、candidate_exclusion 7、local_closing 3、closing_gap 1、closing_consistency 1）；6 次返回调查（5 样本：columbia sub19、55762、026 original、0824、Midjourney303×2）中 4 次后续补 TruFor 并补 PIM（55762/026 orig/0824/Midjourney 经 candidate_exclusion），columbia 返回后补 probe、再主动 PIM；10 次 rewrite-only（9 样本）中 3aac 被 local_closing+coverage_review 强制把总体 Real→Fake，024 edited 被 local_closing 要求重写后最终 suspicious_regions 删除 PIM 邻区支持（evidence 仅 TruFor；reasoning 仍提及 PIM 峰值）。
- 相关候选证据提示本身很详细且强规则化：`state_machine/candidate_policy.py:3-107`（强候选阈值 TruFor mean≥.75 & rel≥.60；PIM mean≥.90；水印例外；“看起来自然”不足以否决；局部 Tampered 要求总体 Fake；`_candidate_policy_gap` 还以 mean≥.5 & rel≥.7 & overlap 或 reliability<.5 触发复核）以及 `message_builder.py:550-590` 候选证据说明；这些规则提高了局部证据处理一致性，但“强候选/弱候选+未用工具必须解释”也把模型推向反复复核。

## 4. 首调偏向的具体来源（提示/顺序 vs 模型行为）

- 提示/顺序因素：①工具与 action 清单 PROBE 第一（registry order 10/40/50 + message_builder 788 排序）；②用户问题1总体→问题2局部；③investigation header 先写整体目标与 PROBE 关系，再写局部；④ `Suspected Region` 字段在 schema 中可选，模型 16/16 写 none，即便模型视觉文字已指出具体异常；⑤模型在 Qwen3-VL-8B Base 上倾向于先做全局真伪确认再局部（§14.141 首调 55/60 probe；§14.142 200 G_auto_deep 首调 193/200 probe），属于训练/指令遵循先验。
- 模型自身行为（非代码强制）：51724 authentic 首轮原文“镜片反射内容与真实环境存在不一致…被‘投射’或‘叠加’在镜片上”，仍 `Suspected Region: none` + `<call_probe>`；024 edited 首轮原文“蛋糕装饰物颜色与质感不自然，猫尾与地面接触处有轻微不协调的阴影与边缘过渡…水印字体边缘略显AI生成特征”，仍 `<call_probe>`；3aac Real 首轮原文“无人机与地面接触处的阴影和反射关系不够真实…背景峡谷边缘有轻微模糊或涂抹感”，仍 `<call_probe>`。这些说明提示虽允许局部首调，模型仍未把视觉局部疑点转成局部首调动作。

## 5. 代码硬限制 vs 提示倾向 vs 模型行为

| 层级 | 事实 | 依据/位置 | 影响 |
|---|---|---|---|
| 代码硬限制 | 分离阶段：调查期只能单个 call_x 或 finish_investigation，正式裁决期只能 verdict；每工具最多一次；预算轮次9/专家5；LAST CHECK 返回/重写权限由 controller 聚合；未按顺序强制首调/未强制全部三专家无固定调用数量 | `state_machine/controller.py` 阶段状态机、`_review_permission_decision:1852+`、`investigation_state.py:267-295`；`message_builder.py:887-940` 明言 no fixed number | 不会硬性要求首调 PROBE 或三专家；但阶段/预算/复核权限会限制可选动作集合 |
| 提示词倾向 | 工具清单/问题顺序 PROBE 优先；每轮状态块列 remaining/unused/允许动作；finish 必须解释剩余工具不能改善；PIM untried 必须决定/解释；TruFor 低可靠/定位不清可调 PIM；LAST CHECK candidate_exclusion 对低可靠候选要求排除依据 | `message_builder.py:887-940,985-1039,1049-1066,1103-1130,1181-1231`；`investigation_state.py:860-906`；`controller.py:1843-1850,1958-1972,2225-2385,5831-5897`；`candidate_policy.py:3-107` | 强解释成本+remaining 可见性使模型倾向用完工具/调用 PIM；首调锚定 PROBE |
| 模型自身行为 | 16/16 首轮 Suspected Region none；15/16 首调 PROBE；11/16 首裁前主动调完三位；把 PIM 当第二次确认/整图来源判断；51724 edited 理由与动作矛盾；55762 首次 finish 错误称预算耗尽；110/024 edited 一度把外区峰值当同区支持；3aac 忽视 PIM 阴性；67476 不采纳 PIM 有效定位 | C traces：`records.json`、`runs/*/traces/*.json` 的 `model_calls.raw_output`、`phase_protocol`、`pim_region_check` | 即使放宽提示/顺序，模型仍可能不按局部首调/正确采纳；需同时校准提示/停止规则与模型选择/采纳 |

## 6. 小结

- 当前系统不存在“硬性必须调用三位/首调 PROBE”的代码限制；C 16/16 三专家是**提示词/状态块/LAST CHECK 复合压力 + 模型行为**结果。
- 提示虽写出“无需机械调全部/PIM 可以首调/强 TruFor 可不用 PIM”，但被反复的 remaining/unused/必须解释/PIM untried 条款和首列顺序抵消；LAST CHECK candidate_exclusion 在只剩 PIM 时进一步将模型推向 PIM。
- 建议优先级：先改价值判断/停止提示与状态呈现（见 report §7），保留协议与安全约束；若仍不稳定，再用同批 16 张受控对照/SFT 处理模型专家选择与证据采纳。
