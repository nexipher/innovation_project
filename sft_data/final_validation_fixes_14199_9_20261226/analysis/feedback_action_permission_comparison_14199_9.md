# §14.199.9 反馈文本与动作权限对照

## 1. LAST CHECK normal + certainty 合并（e292 场景）
- 修复前 trace msg#5 同时含互斥动作：
  - `- 本轮是结案/仅重写裁决轮：只输出 <reasoning>...</reasoning> 后跟完整、JSON 合法的 <verdict>（deep schema：verdict、local_manipulation、suspicious_regions、certainty、primary_evidence、report）；必须包含 <reasoning> 与完整 <verdict>，不要输出裸 <verdict>，不要调用任何工具。`
  - `本轮按普通调查/裁决协议执行，允许以下两种动作之一：`
- 修复后 controller 同一反馈只保留 normal 协议：
  - `本轮按普通调查/裁决协议执行` = True
  - 含“不要调用任何工具/不要再调用工具” = False
  - 含“仅重写裁决轮” = False
  - allowed_actions = ['call_one_untried_expert', 'rewrite_verdict']
  - allowed_tools = ['trufor', 'pim']
  - model_protocol_mode = normal
  - model_action = retest
  - verdict_accepted = True

## 2. rewrite-only 合并（无适用工具）
- controller 验证 passed = True
- 含结案/仅重写裁决轮 = True
- 含普通调查/继续调查 = False
- allowed_actions = ['rewrite_verdict_only']
- allowed_tools = []
- model_protocol_mode = final
- model_action = rewrite_verdict
- verdict_accepted = True

## 3. 04 反馈定位（6536 原始 final candidate）
[System: 客观事实校验：你的正式裁决与已执行记录/候选事实存在冲突：
- reasoning 字段中的“局部编辑尚未测量”与当前工具状态冲突：局部编辑实际已测量（TruFor=E-bdb9dbda74）。 report 字段已正确记录该测量，需保持各字段一致；原句：“由于 PROBE 已明确支持整体 Fake，且局部编辑尚未测量，但局部编辑的测量不会改变整体结论（因为局部 Tampered 时整体必须为 Fake，而当前整体为 Fake，局部未测），因此可以基于 PROBE 的高分直接结案”。
  修正要求：请将 reasoning 字段中的“局部编辑尚未测量”改为与当前工具状态一致的描述（当前实际：TruFor=E-bdb9dbda74）。report 字段已正确记录，请保持各字段一致，只需修正该处过时描述。
当前只允许基于已有证据重写正式裁决（不要调用新专家）；请修正上述与真实记录冲突的断言/引用，保留真实测量状态与证据，最终标签由你决定。
本轮是结案/仅重写裁决轮（仅修正客观事实/裁决错误，禁止调用工具或重新调查）。只输出 <reasoning>...</reasoning> 后跟完整、JSON 合法的 <verdict>{"verdict": "Real"|"Fake"|"Uncertain", "local_manipulation": "Tampered"|"Not tampered"|"Uncertain", "suspicious_regions": [{"bbox": [ymin,xmin,ymax,xmax], "reason": "what local evidence supports this region", "evidence": ["evidence_id1"]}], "certainty": "High"|"Medium"|"Low"|null, "primary_evidence": ["evidence_id or source(E-id) or measured expert/call id"], "report": "concise forensic report in Chinese"}</verdict>；必须包含 <reasoning> 与完整 <verdict>（verdict、local_manipulation、suspicious_regions、certainty、primary_evidence、report）；不要输出裸 <verdict>，不要输出 <call_*> 或调用专家。
控制器不会替你修改标签、报告或候选事实。]

## 4. 覆盖的场景
- normal LAST CHECK + certainty 合并且模型重测：通过（expert_call_count 1→2）。
- normal LAST CHECK + certainty 合并且模型直接重写合法裁决：通过（无工具调用，verdict_accepted=true）。
- rewrite-only / budget exhausted / forced closing / extra final-only / 纯结构化 certainty 修正：均保持禁止工具、单一协议。
- 单一动作协议来源：`_review_permission_decision` → `_effective_retest_permission` → `_review_protocol_footer` / allowed_actions / tracker / parser。
