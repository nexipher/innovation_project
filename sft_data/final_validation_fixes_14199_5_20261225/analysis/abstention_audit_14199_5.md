# §14.199.5 A3 6 条主动弃权逐图审计

- 范围：§14.199.4 A3 merged_valid136 formal 中 `score_primary=true` 且 `A3_formal_overall=Uncertain` 的 6 条。
- 归因汇总：工程问题 0；模型判断问题 5（均为自主停止/工具价值判断错误）；合理的证据不足 1；工具权限或协议冲突 0；控制器状态及预算问题 0；专家能力不足 0；其他 0。
- 另记录 2 项控制器审计发现（CG-01、BG-01），均不阻止调用、不是本次弃权直接原因；本轮按要求仅记录未扩修。

| 样本 | 真值 | A3 调用 | 首次 Uncertain | 未调用可用工具 | 实际剩余(专家/模型) | 分类 | 离线补充价值 |
|---|---|---|---|---|---|---|---|
| autosplice__44747__authentic | Real/Not tampered | probe | turn 2 | pim, trufor | 4/5 / 4/6 | 合理的证据不足 | low_to_moderate_negative_evidence |
| autosplice__51724__authentic | Real/Not tampered | probe | turn 2 | pim, trufor | 4/5 / 4/6 | 模型自主停止或工具价值判断错误 | moderate_negative_evidence_helps_resolveReal |
| columbia__canong3_kodakdcs330_sub_13__edited | Fake/Tampered | probe | turn 2 | pim, trufor | 4/5 / 4/6 | 模型自主停止或工具价值判断错误 | high_strong_gt_hit_both |
| columbia__canonxt_kodakdcs330_sub_11__edited | Fake/Tampered | probe | turn 2 | pim, trufor | 4/5 / 4/6 | 模型自主停止或工具价值判断错误 | high_strong_gt_hit_both |
| eb_gen_016_letter_style_real__edited | Fake/Tampered | probe | turn 2 | pim, trufor | 4/5 / 4/6 | 模型自主停止或工具价值判断错误 | moderate_to_high_signal_low_mask_iou |
| 9160511fbf1d8b879e2e | Fake/Tampered | probe>trufor | turn 4 | pim | 3/5 / 2/6 | 模型自主停止或工具价值判断错误 | low_to_moderate_extra_support_not_decisive |

## autosplice__44747__authentic

- 真值：Real/Not tampered；A3 执行：`probe`；分类：**合理的证据不足**；工程问题=False；模型判断问题=False。
- 首次 Uncertain：turn 2；实际剩余预算：专家 4/5，模型轮次 4/6。
- 模型当时可见状态提示预算：`当前阶段/权限：investigation；剩余预算：专家调用 5/5，模型轮次 5/6（预算未耗尽）；动作权限：可调用一个尚未测量的适用工具，或直接结案。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。`。
- LAST CHECK=False；preclose=0；fast_real_guard=0；协议违规=0；未执行调用=0；失败调用=0；重复跳过=0。

1. **Q1**：首次裁决前仅调用 probe：raw=0.521387，位于 [0.4,0.6) 中间档；视觉自然、无明显局部编辑迹象；未调用 trufor/pim。
2. **Q2**：首次 Uncertain 于 turn=2；trufor、pim 均未尝试且仍可调用；实际计数值 expert_call_count=1/5、model_turn_count=2/6 （剩余专家 4/5、模型轮次 4/6；trace 中系统状态提示显示 5/5、5/6，专家余量显示滞后 1，见 BG-01）。
3. **Q3**：LAST CHECK 未触发（last_check=false，A3 正式默认关闭；last_check_checks=[]、closing_consistency_checks=[]、preclose_checks=[]）。fast 模式没有 LAST CHECK 反馈；状态提示明确写“可调用一个尚未测量的适用工具，或直接结案”，协议与提示一致；协议违规 0。
4. **Q4**：未错误声称无工具可用或预算耗尽：报告仅写“局部编辑未测量”，与实际 tool_status（未调用 trufor、pim）一致；状态提示亦说明预算未耗尽。
5. **Q5**：否。模型没有提出任何 trufor/pim 调用请求；unavailable_tool_calls=[]、failed_tool_calls=[]、skipped_duplicate_calls=0、suppressed_duplicate_count=0、invalid_action_turns=0、protocol_violations=0。
6. **Q6**：弃权理由与实际证据基本相符：仅有 PROBE 中间档 0.5214，视觉自然，确实不足以支持 Fake/Real；局部未测也是事实。未点名未调用工具，状态提示允许补测但也说明“疑点可补测，不要为填字段补测”；在无具体局部疑点时选择 Uncertain 属可接受的证据不足（报告将 .5214 称为“低分”略不准确，但未改变结论）。
7. **Q7**：离线缓存补充价值低-有限：TruFor has_strong_candidate=False、strong_candidate_n=0、max_component_mean_response=0.661228、any_component_hit_gt=False；PIM has_strong_candidate=False、strong_candidate_n=0、max_component_mean_response=0.525490、any_component_hit_gt=False。两者都无强候选且未命中 GT，即使调用更可能提供“无强局部响应”的阴性局部证据（可支持 Real/Not tampered），但不足以显著改变真假判断。以上为含 GT 掩码的后验缓存，模型不可见。

## autosplice__51724__authentic

- 真值：Real/Not tampered；A3 执行：`probe`；分类：**模型自主停止或工具价值判断错误**；工程问题=False；模型判断问题=True。
- 首次 Uncertain：turn 2；实际剩余预算：专家 4/5，模型轮次 4/6。
- 模型当时可见状态提示预算：`当前阶段/权限：investigation；剩余预算：专家调用 5/5，模型轮次 5/6（预算未耗尽）；动作权限：可调用一个尚未测量的适用工具，或直接结案。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。`。
- LAST CHECK=False；preclose=0；fast_real_guard=0；协议违规=0；未执行调用=0；失败调用=0；重复跳过=0。

1. **Q1**：首次裁决前仅调用 probe：raw=0.418369，位于 [0.4,0.6) 中间档；视觉指出镜片反射内容是边缘锐利、色彩饱和的卡通图像，疑似局部编辑；未调用 trufor/pim。
2. **Q2**：首次 Uncertain 于 turn=2；trufor、pim 均未尝试且仍可调用；实际 expert_call_count=1/5、model_turn_count=2/6 （剩余专家 4/5、模型轮次 4/6；系统状态提示显示 5/5、5/6，专家余量显示滞后 1，见 BG-01）。
3. **Q3**：LAST CHECK 未触发（last_check=false；last_check_checks=[]、preclose_checks=[]、closing_consistency_checks=[]）。fast 无 LAST CHECK 反馈；状态提示允许调用一个未测工具或直接结案，协议一致；协议违规 0。
4. **Q4**：未错误声称无工具可用/预算耗尽；报告“无工具验证局部编辑”指确实没有局部测量，并非声称没有工具可用；状态提示明确列出 trufor/pim 可调用。
5. **Q5**：否。模型未提出 trufor/pim 调用请求；unavailable_tool_calls=[]、failed_tool_calls=[]、重复调用/跳过/协议违规均为 0。
6. **Q6**：弃权理由“PROBE 未达 AI 生成阈值且无工具验证局部编辑”与事实相符，但模型自己识别出明确局部疑点、状态提示明确允许补测且预算充足，却未做任何局部验证就结案；这是工具价值判断/自主停止问题，而非证据真的无法补测。A0/A1/A2 调用 TruFor 后均给 Real（正确）。
7. **Q7**：离线缓存补充价值中等：TruFor has_strong_candidate=False（max mean 0.715230、peak 0.916209、top1 reliability 0.475490、GT hit=False），PIM has_strong_candidate=False 且无候选（map_peak 0.325490、high_response_fraction=0、GT hit=False）。调用后更可能得到“无强局部候选”的阴性局部证据，支持 Real/Not tampered，有助于把 Uncertain 收敛到正确 Real；价值为阴性排除/降疑，不是发现强编辑证据。以上离线字段模型不可见。

## columbia__canong3_kodakdcs330_sub_13__edited

- 真值：Fake/Tampered；A3 执行：`probe`；分类：**模型自主停止或工具价值判断错误**；工程问题=False；模型判断问题=True。
- 首次 Uncertain：turn 2；实际剩余预算：专家 4/5，模型轮次 4/6。
- 模型当时可见状态提示预算：`当前阶段/权限：investigation；剩余预算：专家调用 5/5，模型轮次 5/6（预算未耗尽）；动作权限：可调用一个尚未测量的适用工具，或直接结案。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。`。
- LAST CHECK=False；preclose=0；fast_real_guard=0；协议违规=0；未执行调用=0；失败调用=0；重复跳过=0。

1. **Q1**：首次裁决前仅调用 probe：raw≈6.3e-05，[0.0,0.2) 低档；视觉明确指显示器与植物交界处存在明显拼接痕迹；未调用 trufor/pim。
2. **Q2**：首次 Uncertain 于 turn=2；trufor、pim 仍可调用；实际 expert_call_count=1/5、model_turn_count=2/6 （剩余专家 4/5、模型轮次 4/6；状态提示显示 5/5、5/6，专家余量滞后 1）。
3. **Q3**：LAST CHECK 未触发（last_check=false；preclose_checks=[]、last_check_checks=[]、closing_consistency_checks=[]）；fast 状态提示允许调用未测工具，协议一致；协议违规 0。
4. **Q4**：未错误声称无工具可用/预算耗尽；reasoning 自己写“需进一步检查局部编辑”，未把无法补测当借口。
5. **Q5**：否。未提出局部工具调用请求；无权限/解析/去重/结案/预算阻止记录（所有相关计数为 0）。
6. **Q6**：弃权描述“PROBE 低分但局部存在拼接痕迹、证据不足”符合实际观察，但模型同时承认需进一步检查局部编辑，却没有调用明文可用的局部工具；这是明确的自主停止/工具价值判断错误。A1/A2 调用 TruFor 后均判 Fake（正确，truth=Fake/Tampered）。
7. **Q7**：离线缓存补充价值高：TruFor has_strong_candidate=True、strong_candidate_n=1、max mean 0.945560、top1 reliability 0.924269、top1_rank_hit_gt=True、mask IoU=0.960828；PIM has_strong_candidate=True、strong_candidate_n=1、max mean 0.926516、top1_rank_hit_gt=True、mask IoU=0.894214。两者都强命中 GT，可能提供决定性的局部编辑证据。以上为模型不可见的离线 GT 评估字段。

## columbia__canonxt_kodakdcs330_sub_11__edited

- 真值：Fake/Tampered；A3 执行：`probe`；分类：**模型自主停止或工具价值判断错误**；工程问题=False；模型判断问题=True。
- 首次 Uncertain：turn 2；实际剩余预算：专家 4/5，模型轮次 4/6。
- 模型当时可见状态提示预算：`当前阶段/权限：investigation；剩余预算：专家调用 5/5，模型轮次 5/6（预算未耗尽）；动作权限：可调用一个尚未测量的适用工具，或直接结案。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。`。
- LAST CHECK=False；preclose=0；fast_real_guard=0；协议违规=0；未执行调用=0；失败调用=0；重复跳过=0。

1. **Q1**：首次裁决前仅调用 probe：raw≈0.000796，低档；视觉指出橡皮鸭边缘/光照与背景不匹配，疑似后期添加；未调用 trufor/pim。
2. **Q2**：首次 Uncertain 于 turn=2；trufor、pim 仍可调用；实际 expert_call_count=1/5、model_turn_count=2/6（剩余专家 4/5、模型轮次 4/6；状态提示显示 5/5、5/6，专家余量滞后 1）。
3. **Q3**：LAST CHECK 未触发（last_check=false；preclose_checks=[]、last_check_checks=[]、closing_consistency_checks=[]）；fast 状态提示允许补测，协议一致；协议违规 0。
4. **Q4**：未错误声称无工具可用/预算耗尽；报告写“局部编辑未测”，与 tool_status 一致。
5. **Q5**：否。未提出局部工具调用请求；无权限/解析/去重/结案/预算阻止记录。
6. **Q6**：弃权理由“PROBE 低分但局部编辑未测”与事实相符，但 reasoning 同时写“需进一步检查局部编辑”，且状态提示允许补测，仍直接 Uncertain；属自主停止/工具价值判断错误。A0/A1/A2 调用 TruFor 后均判 Fake（正确）。
7. **Q7**：离线缓存补充价值高：TruFor has_strong_candidate=True、strong_candidate_n=1、max mean 0.993270、top1 reliability 0.988200、top1_rank_hit_gt=True、mask IoU=0.959832；PIM has_strong_candidate=True、strong_candidate_n=1、max mean 0.958743、top1_rank_hit_gt=True、mask IoU=0.941143。强命中 GT，很可能改变为正确 Fake。以上字段模型不可见。

## eb_gen_016_letter_style_real__edited

- 真值：Fake/Tampered；A3 执行：`probe`；分类：**模型自主停止或工具价值判断错误**；工程问题=False；模型判断问题=True。
- 首次 Uncertain：turn 2；实际剩余预算：专家 4/5，模型轮次 4/6。
- 模型当时可见状态提示预算：`当前阶段/权限：investigation；剩余预算：专家调用 5/5，模型轮次 5/6（预算未耗尽）；动作权限：可调用一个尚未测量的适用工具，或直接结案。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。`。
- LAST CHECK=False；preclose=0；fast_real_guard=0；协议违规=0；未执行调用=0；失败调用=0；重复跳过=0。

1. **Q1**：首次裁决前仅调用 probe：raw=0.250332，[0.2,0.4) 较低档；视觉指出红砖墙字母 ann/ra 与向日葵材质不协调、花边缘平滑，存在局部编辑嫌疑；未调用 trufor/pim。
2. **Q2**：首次 Uncertain 于 turn=2；trufor、pim 仍可调用；实际 expert_call_count=1/5、model_turn_count=2/6（剩余专家 4/5、模型轮次 4/6；状态提示显示 5/5、5/6，专家余量滞后 1）。
3. **Q3**：LAST CHECK 未触发（last_check=false；preclose_checks=[]、last_check_checks=[]、closing_consistency_checks=[]）；fast 状态提示允许补测，协议一致；协议违规 0。
4. **Q4**：未错误声称无工具可用/预算耗尽；“局部未测”与 tool_status 一致。
5. **Q5**：否。未提出局部工具调用请求；无权限/解析/去重/结案/预算阻止记录。
6. **Q6**：弃权理由“PROBE 低分但局部编辑嫌疑存在、证据不足”与视觉事实相符，但模型已识别具体材质/边缘疑点且局部工具可用，仍不补测；属自主停止/工具价值判断错误。A0/A1 调用 TruFor 后均判 Fake（正确；A2 为 probe 后系统失败）。
7. **Q7**：离线缓存补充价值中-高：TruFor has_strong_candidate=True、strong_candidate_n=1、max mean 0.785617、top1_rank_hit_gt=True、top1 reliability仅0.506902（top1_rank_strong=False）、best mask IoU=0.099846；PIM has_strong_candidate=False、max mean 0.809722、peak 0.949020、top1_rank_hit_gt=True、mask IoU=0.075539。两者均 any_component_hit_gt=True，但 GT 掩码重合度低：可提供较强局部异常信号/支持 Fake，定位精度有限，仍是有价值补测。以上字段模型不可见。

## 9160511fbf1d8b879e2e

- 真值：Fake/Tampered；A3 执行：`probe>trufor`；分类：**模型自主停止或工具价值判断错误**；工程问题=False；模型判断问题=True。
- 首次 Uncertain：turn 4；实际剩余预算：专家 3/5，模型轮次 2/6。
- 模型当时可见状态提示预算：`当前阶段/权限：investigation；剩余预算：专家调用 4/5，模型轮次 3/6（预算未耗尽）；动作权限：可调用一个尚未测量的适用工具，或直接结案。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。`。
- LAST CHECK=False；preclose=0；fast_real_guard=1；协议违规=0；未执行调用=0；失败调用=0；重复跳过=0。

1. **Q1**：首次正式裁决（turn=2，Real）前仅调用 probe：raw=0.027056 低档；随后触发固定 fast Real 复核（low_probe_without_local，允许从 trufor/pim 选一个），模型调用 trufor：raw=0.922634、强候选 c1/c2；首次 Uncertain 于 turn=4，此时已测 probe+trufor，未调用 pim。
2. **Q2**：首次 Uncertain 于 turn=4；此时仅 pim 仍可调用且已被局部证据提示明确列为复核选项；实际 expert_call_count=2/5、model_turn_count=4/6 （剩余专家 3/5、模型轮次 2/6；状态提示显示 4/5、3/6，专家余量滞后 1、模型轮次为生成前口径）。
3. **Q3**：LAST CHECK 未触发（last_check=false；last_check_checks=[]、preclose_checks=[]、closing_consistency_checks=[]）。触发的是固定 fast Real 复核（fast_real_guard_checks=[turn2 Real low_probe_without_local → call trufor]），反馈明确允许调用一个局部工具或直接结案；后续局部提示明确写可调用 pim。协议一致，协议违规 0。
4. **Q4**：未错误声称无工具可用/预算耗尽；只写“具体编辑方式不明”，未以预算或权限为理由。
5. **Q5**：否。唯一模型提出的工具需求（turn2 后选 trufor）被控制器允许并执行；之后模型未再提出 pim 请求；无 unavailable/failed/重复/跳过记录。
6. **Q6**：弃权理由与事实不完全相符：TruFor raw=0.9226、c1/c2 为强候选（c1 mean 0.852838/rel 0.688073 strong=True；c2 0.884/0.604 strong=True）确实存在；但模型自己在 reasoning 中承认“局部强响应与高可靠性可独立支持 Fake”，却以“未明确编辑内容或方法、整图仍倾向真实”转向 Uncertain，违背 fast 规则；属模型自主停止/规则应用错误。PIM 并非必需，但仍可补充复核。
7. **Q7**：离线缓存补充价值有限-中等：PIM 未调用；离线 PIM has_strong_candidate=False、strong_candidate_n=0、max mean 0.764550、peak 0.941176、top1_rank_hit_gt=True、mask IoU=0.076290、gt_mean_response=0.265259。PIM 不构成强候选，但会给出额外局部异常支持；模型已从 TruFor 获得足够局部强候选，未解题在于未按规则采纳强局部证据而非缺少 PIM。TruFor 的会话 token 模型可见，但离线 GT 命中/掩码 IoU 字段模型不可见。

## 控制器审计发现（本轮仅记录）

### CG-01 Uncertain 未点名未测工具的局部缺口不触发 closing_gap 提示
- 位置：state_machine/controller.py:198-249 _cited_untried_experts；state_machine/controller.py:251-270 _closing_gap；state_machine/controller.py:5970-6045 closing_gap 触发块；state_machine/controller.py:5918-5948 fast Real review 仅 verdict==Real 触发；state_machine/controller.py:9860-9880 _fast_low_probe_without_local
- 触发条件：fast 模式 Uncertain 结案，仅测 probe（或已测 trufor 仍有 pim），结案文本只写“局部编辑未测量/局部编辑未测/无工具验证局部编辑/具体编辑方式不明”而不写 trufor/pim 名称时，_cited_untried_experts 返回 []，_closing_gap 不触发，preclose_checks=[]；5条PROBE-only均如此，916051也未点名 pim。另 _fast_low_probe_without_local/fast Real review 只针对 candidate_verdict==Real，不覆盖 Uncertain。
- 实际影响：未阻止调用，也未造成权限/预算错误；状态提示仍列出 trufor/pim 可调用。但控制器没有像 fast Real 复核那样给 Uncertain 一次针对局部缺口的定向补测提示，5条中4条模型文字已明确承认局部疑点/需进一步检查却直接结案。
- 修复建议：若未来需要降低此类可补测 Uncertain，可在现有 _closing_gap 上扩展缺口识别：对 fast Uncertain 且仅有整图测量、局部工具未测、输出含“局部编辑未测/局部未测/无工具验证/需进一步检查局部/具体编辑方式不明”等未测或疑点短语时，复用现有 preclose/feedback 结构提示一次可调用的局部工具（仍不强制、不改标签、仅在预算允许时触发），并补正反例测试避免把“证据不足但无具体疑点”强制补测。本轮按用户要求仅审计记录，未修改控制器触发范围。
- 状态：recorded_only_not_fixed_in_14199_5

### BG-01 状态提示中的专家剩余预算在工具调用后滞后 1 次
- 位置：state_machine/controller.py:4623 expert_call_count += 1；state_machine/controller.py:5240-5273 工具结果后调用 _state_note；state_machine/controller.py:3660-3705 _update_tracker_context；state_machine/controller.py:10563-10579 权限/预算展示；config.py:37-38 MAX_EXPERT_CALLS=5, MAX_MODEL_TURNS=6
- 触发条件：成功/失败专家调用后，本轮追加的状态提示复用本轮生成开始时写入 tracker 的 execution_context，没有在 expert_call_count 更新/测量记录后刷新 execution_context。5条PROBE-only首次状态提示显示“专家调用 5/5”而实际已用1次应为4/5；916051调用trufor后显示“4/5”而实际已用2次应为3/5。模型轮次显示为生成下一轮前的剩余（5/6、3/6），与当时一致；首次 Uncertain 提交后的最终快照实际余量为4/5、4/6（5条）与3/5、2/6（916051）。
- 实际影响：仅展示口径滞后，不改变实际执行上限/权限；6条均未触及预算上限，不是弃权原因。若模型接近上限可能高估一次专家余量。
- 修复建议：在 expert_call_count 更新并记录测量/失败后、以及 _state_note 之前，用当前 model_turn_count/expert_call_count 刷新 _update_tracker_context（或在 _state_note 权限行用实时计数器计算余量），同步更新相关既有测试断言；本轮仅记录未扩修。
- 状态：recorded_only_not_fixed_in_14199_5
