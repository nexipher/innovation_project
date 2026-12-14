# §14.135 四张已知动作权限冲突样本：修改前后对照

## mnw__Real__DIV2K_valid_HR__0808__q95

- 真值：Real / Not tampered
- 旧 §14.130：`Real / Not tampered`，调用 `['probe', 'trufor']`，未出现在最终执行序列的专家：`['pim']`，2 次专家调用，5 轮，134.35 s
- 新 §14.135：`Real / Uncertain`，调用 `['probe']`，未出现在最终执行序列的专家：`['trufor', 'pim']`，1 次专家调用，4 轮，114.63 s
- 旧版触发检查：[{"turn": 2, "kind": "coverage_review", "issues": ["local_manipulation_without_trufor"], "after_check": "called"}, {"turn": 4, "kind": "local_closing", "issues": ["measured_tool_reported_missing"], "after_check": "concluded_without_new_measurement"}, {"turn": 4, "kind": "candidate_exclusion", "candidate_ids": ["c1", "c2", "c3"], "after_check": "concluded_without_new_measurement"}]

### 旧版复核路径 / protocol_mode

- 复核消息 #5（下轮 `protocol_mode=normal`）：
```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Not tampered，但本会话没有局部能力的有效测量。可用的局部工具：<call_trufor>、<call_pim>。请先调用其中一位（只输出一个 <call_x>）；局部问题未测时应写 Uncertain。一位局部工具有效测量即可覆盖局部问题，不要求把同类工具全部调用一遍；若跳过另一位，说明它能补充什么、为什么本案可以跳过。调用后若局部高分且同区域有高响应，局部写 Tampered 并说明响应区域与内容；若低分/无高响应，局部写 Not tampered（不是 Not applicable）。总体真伪由唯一的 overall verdict 回答；局部 Tampered 时总体必须是 Fake。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- 紧随其后的模型输出（节选）：`<planning>
Suspected Region: none
Visual Observation: 图像展示了一处宁静的峡湾风光，前景是一艘系泊在水中的白色小船，船尾有舷外马达，船身与水面倒影清晰。中景是沿岸分布的几座木制小屋，屋顶为金属材质，部分呈红棕色，部分为灰色，周围有绿树和草地。背景是陡峭的山脉，山体覆盖植被，山脊线清晰，天空为纯净的蓝色，无云。水面平静，反射出天空和岸边景物，整体色彩饱和度高，光影自然。
Suspected Anomalies: 无明显可见的图像伪影、压缩块、传感器噪声或不自然的边缘。水面倒影与实际景物比例和形状一致，建筑与树木的纹理细节自然，未见明显拼接或重绘痕迹。整体画面具有高分辨率和自然光照效果。
Tool Target & Hypothesis: <call_trufor></call_trufor> —— 调用局部编辑检测工具 trufor，评估图像中是否存在局部内容添加、删除或替换。由于图像整体自然，无任何可疑区域，初步判断局部未被编辑，但需通过工具验证。
</planning>
<call_trufor></call_trufor>`
- 复核消息 #12（下轮 `protocol_mode=final`）：
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-01256c996c），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。不得把已测工具写成未调用。最终结论仍由你决定。
LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [478, 58, 574, 188]，来源 trufor，可靠性 0.36298）；c2（bbox [417, 762, 473, 829]，来源 trufor，可靠性 0.351662）；c3（bbox [448, 187, 486, 225]，来源 trufor，可靠性 0.323165）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```
- 紧随其后的模型输出（节选）：`<reasoning>
PROBE 工具返回的原始分数为 0.000804，位于 [0.0, 0.2) 低档，方向为 Real，显著减弱了整图 AI 生成的嫌疑。该分数未经过本地校准，是模型对 AI 生成类的预测概率，其阈值为 0.5，低于该阈值不支持整体 Fake。结合图像内容：自然风光、真实建筑、水面倒影、光影与纹理细节均符合真实摄影特征，无明显AI生成痕迹或局部编辑迹象。因此，整图真伪判断为 Real。

局部编辑方面，trufor 工具已测量（E-01256c996c），返回局部篡改检测分数 0.1093，低于其诊断阈值，图级异常信号很弱。其返回的三个自有候选（c1、c2、c3）均位于图像中自然区域，如水面、山体、建筑边缘等，且同区可靠性均偏低（0.323–0.363）。在这些候选区域，原图内容为自然景观，无任何可见的编辑痕迹（如拼接、重绘、添加或删除内容）。因此，这些候选无法支持局部 Tampered，且无具体结构能解释其位置和形状，故局部编辑判断为 Not tampered。

交叉工具比较：PROBE 已支持整图 Real，trufor 未发现强局部编辑证据，且其候选区域`

### 新版统一复核权限 / 响应

- 复核轮 #0（feedback_turn=2）：
  - 类型：['coverage_review']；权限：{'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['trufor', 'pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
  - 模型实际：`model_action=rewrite_verdict`，`model_protocol_mode=normal`，called_tools=None，judgment_after_review=changed，new_evidence_added_after_review=False
  - 实际复核反馈原文：
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持或需要修正。请重新考虑并修正这些问题。
- local_manipulation=Not tampered，但本会话没有局部能力的有效测量。局部工具：`trufor`、`pim`。局部问题未测时局部标签只能写合法值 Uncertain，并在文字中说明是尚未调用或无可测工具的限制；不能把“未测量”等非法词当作 local_manipulation 的值。一位局部工具有效测量即可覆盖局部问题，不要求把同类工具全部测量一遍；若跳过另一位，说明它能补充什么、为什么本案可以跳过。有局部有效测量后，若局部高分且同区域有高响应，局部写 Tampered 并说明响应区域与内容；若低分/无高响应，局部写 Not tampered（不是 Not applicable）。总体真伪由唯一的 overall verdict 回答；局部 Tampered 时总体必须是 Fake。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。
本轮允许的动作：你可以自主选择补测或重新结案。若补测，请从仍适用且可调用的工具中选择一个（`trufor`、`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接重新结案，请先修正以上所有问题，只输出 <reasoning> 和完整 <verdict>。最终结论仍由你决定，控制器不修改你的标签。]
```
  - 模型响应原文（turn 3）：`<reasoning>
PROBE 工具已测量整图真伪，返回低档分数（0.000804），支持整图 Real。局部编辑问题尚未测量，因此根据规则，局部标签不能写 Not tampered，而应写 Uncertain，因为局部工具（trufor 或 pim）未被调用，且无任何局部测量支持或排除局部编辑。图像中无任何视觉异常，但局部未测量，因此局部结论为 Uncertain，而非 Not tampered。

由于局部工具未测量，无法确认是否存在局部编辑，因此局部标签必须为 Uncertain。整图真伪仍为 Real，因为 PROBE 的低档分数支持真实，且图像无任何局部编辑迹象。但局部未测量，因此局部标签不能写 Not tampered。

若调用 trufor 或 pim，可能发现局部异常，但当前图像无任何视觉异常，且 PROBE 已支持 Real，因此局部工具的测量不会实质改变整体结论。但局部未测量，因此局部标签必须为 Uncertain。

剩余不确定性：局部编辑未测量，因此无法排除极小概率的局部编辑，但图像中无任何可疑区域，且整图真伪已支持 Real，因此局部 Uncertain 的结论是合理的。若未来调用局部工具，可能发现局部异常，但当前图像无任何视觉异常，且 PROBE 已支持 Real，因此局部 Uncertain 的结论是合理的。

结论：整图真伪为 Real，局部编`
- 复核轮 #1（feedback_turn=3）：
  - 类型：['closing_consistency', 'coverage_review']；权限：{'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['trufor', 'pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
  - 模型实际：`model_action=rewrite_verdict`，`model_protocol_mode=normal`，called_tools=None，judgment_after_review=maintained，new_evidence_added_after_review=False
  - 实际复核反馈原文：
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本会话没有测量它。请重新考虑该分项/结论：说明该测量是否可能改变该分项；若仍要带着这个不确定性结案，需要说明为什么现有证据足以结案，以及该测量为什么不会改变结论。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持或需要修正。请重新考虑并修正这些问题。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量。局部工具：`trufor`、`pim`。没有局部有效测量时不能把 Uncertain 当作已调查，但 local_manipulation 仍只能写合法值 Uncertain，并在文字中说明尚未调用或无可测工具，不能用“未测量”等非法值代替；一位局部工具有效测量即可覆盖局部问题，不要求全部测量。有局部有效测量后，若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。
本轮允许的动作：你可以自主选择补测或重新结案。若补测，请从仍适用且可调用的工具中选择一个（`trufor`、`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接重新结案，请先修正以上所有问题，只输出 <reasoning> 和完整 <verdict>。最终结论仍由你决定，控制器不修改你的标签。]
```
  - 模型响应原文（turn 4）：`<reasoning>
PROBE 工具已测量整图真伪，返回低档分数（0.000804），支持整图 Real。局部编辑问题尚未测量，因此根据规则，局部标签必须写 Uncertain，因为局部工具（trufor 或 pim）未被调用，且无任何局部测量支持或排除局部编辑。图像中无任何视觉异常，但局部未测量，因此局部结论为 Uncertain，而非 Not tampered。

由于局部工具未测量，无法确认是否存在局部编辑，因此局部标签必须为 Uncertain。整图真伪仍为 Real，因为 PROBE 的低档分数支持真实，且图像无任何局部编辑迹象。但局部未测量，因此局部标签不能写 Not tampered。

若调用 trufor 或 pim，可能发现局部异常，但当前图像无任何视觉异常，且 PROBE 已支持 Real，因此局部工具的测量不会实质改变整体结论。但局部未测量，因此局部标签必须为 Uncertain。

剩余不确定性：局部编辑未测量，因此无法排除极小概率的局部编辑，但图像中无任何可疑区域，且整图真伪已支持 Real，因此局部 Uncertain 的结论是合理的。若未来调用局部工具，可能发现局部异常，但当前图像无任何视觉异常，且 PROBE 已支持 Real，因此局部 Uncertain 的结论是合理的。

结论：整图真伪为 Real，局部编辑为 Uncertain，无可疑区`

- protocol_mode 序列：旧 `['normal', 'normal', 'normal', 'normal', 'final']` → 新 `['normal', 'normal', 'normal', 'normal']`
- 新旧模型调用 protocol/尝试：旧 5 次；新 4 次

## columbia__canong3_canonxt_sub_15__authentic

- 真值：Real / Not tampered
- 旧 §14.130：`Real / Not tampered`，调用 `['probe', 'trufor']`，未出现在最终执行序列的专家：`['pim']`，2 次专家调用，5 轮，101.23 s
- 新 §14.135：`Real / Uncertain`，调用 `['probe', 'trufor']`，未出现在最终执行序列的专家：`['pim']`，2 次专家调用，6 轮，114.35 s
- 旧版触发检查：[{"turn": 2, "kind": "coverage_review", "issues": ["local_manipulation_without_trufor"], "after_check": "called"}, {"turn": 4, "kind": "local_closing", "issues": ["measured_tool_reported_missing"], "after_check": "concluded_without_new_measurement"}, {"turn": 4, "kind": "candidate_exclusion", "candidate_ids": ["c2", "c3"], "after_check": "concluded_without_new_measurement"}]

### 旧版复核路径 / protocol_mode

- 复核消息 #5（下轮 `protocol_mode=normal`）：
```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Not tampered，但本会话没有局部能力的有效测量。可用的局部工具：<call_trufor>、<call_pim>。请先调用其中一位（只输出一个 <call_x>）；局部问题未测时应写 Uncertain。一位局部工具有效测量即可覆盖局部问题，不要求把同类工具全部调用一遍；若跳过另一位，说明它能补充什么、为什么本案可以跳过。调用后若局部高分且同区域有高响应，局部写 Tampered 并说明响应区域与内容；若低分/无高响应，局部写 Not tampered（不是 Not applicable）。总体真伪由唯一的 overall verdict 回答；局部 Tampered 时总体必须是 Fake。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- 紧随其后的模型输出（节选）：`<planning>
Suspected Region: none
Visual Observation: 图像显示一个室内桌面场景，前景为木质桌面，中景有堆叠的纸张、笔记本、一支铅笔和一个红色喷雾罐，背景为浅色墙壁。物体边缘清晰，光照自然，无明显AI生成痕迹或局部编辑迹象。
Suspected Anomalies: 无明显异常，图像纹理自然，边缘过渡平滑，无压缩块、噪点或生成式伪影。
Tool Target & Hypothesis: <call_trufor></call_trufor> —— 用于检查是否存在局部编辑，因为当前无局部工具测量，且图像无明显可疑区域，需调用局部工具确认是否“Not tampered”或“Uncertain”。
</planning>
<call_trufor></call_trufor>`
- 复核消息 #12（下轮 `protocol_mode=final`）：
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-650f4d81e7），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。不得把已测工具写成未调用。最终结论仍由你决定。
LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [129, 0, 218, 9]，来源 trufor，可靠性 0.781424）；c3（bbox [246, 881, 315, 908]，来源 trufor，可靠性 0.811108）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```
- 紧随其后的模型输出（节选）：`<planning>
Suspected Region: [301, 509, 842, 1000]
Visual Observation: 原图中该区域为桌面与背景交界处，可见蓝色椅背、红色喷雾罐、绿色设备和纸张堆叠。TruFor 异常图在此区域呈橙红色高响应，可靠性图显示该区域可靠性中等（0.531），与原图内容无明显冲突或可解释结构。
Suspected Anomalies: 无明显局部编辑痕迹，高响应区域与原图内容一致，无可见水印、logo、时间戳、边框或文字叠加，也无自然边缘或压缩块能解释该响应。
Tool Target & Hypothesis: 该区域无具体反证，且 TruFor 异常响应中等、可靠性中等，不足以支持局部 Tampered。因此，局部判断为 Not tampered，无需调用 PIM。
</planning>
<reasoning>
TruFor 已测量（E-650f4d81e7），返回候选 c1（[301, 509, 842, 1000]）响应 0.691（区域响应中等），可靠性 0.531（中等），但原图中该区域为自然桌面与背景交界，无可见水印、log`

### 新版统一复核权限 / 响应

- 复核轮 #0（feedback_turn=2）：
  - 类型：['coverage_review']；权限：{'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['trufor', 'pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
  - 模型实际：`model_action=rewrite_verdict`，`model_protocol_mode=normal`，called_tools=None，judgment_after_review=changed，new_evidence_added_after_review=False
  - 实际复核反馈原文：
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持或需要修正。请重新考虑并修正这些问题。
- local_manipulation=Not tampered，但本会话没有局部能力的有效测量。局部工具：`trufor`、`pim`。局部问题未测时局部标签只能写合法值 Uncertain，并在文字中说明是尚未调用或无可测工具的限制；不能把“未测量”等非法词当作 local_manipulation 的值。一位局部工具有效测量即可覆盖局部问题，不要求把同类工具全部测量一遍；若跳过另一位，说明它能补充什么、为什么本案可以跳过。有局部有效测量后，若局部高分且同区域有高响应，局部写 Tampered 并说明响应区域与内容；若低分/无高响应，局部写 Not tampered（不是 Not applicable）。总体真伪由唯一的 overall verdict 回答；局部 Tampered 时总体必须是 Fake。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。
本轮允许的动作：你可以自主选择补测或重新结案。若补测，请从仍适用且可调用的工具中选择一个（`trufor`、`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接重新结案，请先修正以上所有问题，只输出 <reasoning> 和完整 <verdict>。最终结论仍由你决定，控制器不修改你的标签。]
```
  - 模型响应原文（turn 3）：`<reasoning>
PROBE 已测量整图真伪，其原始分数为 0.000406（低档，方向 Real），显著减弱整图 AI 生成嫌疑，支持图像为真实拍摄。局部编辑问题尚未测量，但图像无任何视觉异常或可疑区域，因此局部标签应为 Uncertain，而非 Not tampered。根据规则，局部未测量时不能写 Not tampered，必须写 Uncertain 并说明限制。由于未调用任何局部工具，且图像无明显局部编辑迹象，局部问题无法确认，故局部标签为 Uncertain。总体真伪由 PROBE 支持 Real，且无重要未解决疑问，故确定为 Real。未调用 trufor 和 pim，因图像无局部可疑区域，且 PROBE 低分已足够支持整体 Real，无需局部工具补充。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-f4f390290f"], "synthesis": "图像整体外观自然，无明显AI生成痕迹或局部编辑迹象。PROBE测量得原始分数0.000406（低档，方向Real），显著减弱整图AI生成嫌疑，支持图像为真实拍摄。局`
- 复核轮 #1（feedback_turn=3）：
  - 类型：['coverage_review']；权限：{'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['trufor', 'pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
  - 模型实际：`model_action=retest`，`model_protocol_mode=normal`，called_tools=['trufor']，judgment_after_review=maintained，new_evidence_added_after_review=True
  - 实际复核反馈原文：
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持或需要修正。请重新考虑并修正这些问题。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量。局部工具：`trufor`、`pim`。没有局部有效测量时不能把 Uncertain 当作已调查，但 local_manipulation 仍只能写合法值 Uncertain，并在文字中说明尚未调用或无可测工具，不能用“未测量”等非法值代替；一位局部工具有效测量即可覆盖局部问题，不要求全部测量。有局部有效测量后，若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。
本轮允许的动作：你可以自主选择补测或重新结案。若补测，请从仍适用且可调用的工具中选择一个（`trufor`、`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接重新结案，请先修正以上所有问题，只输出 <reasoning> 和完整 <verdict>。最终结论仍由你决定，控制器不修改你的标签。]
```
  - 模型响应原文（turn 4）：`<planning>
Suspected Region: none
Visual Observation: 图像显示一个室内桌面场景，前景为木质桌面，中景有堆叠的纸张、笔记本、一支铅笔和一个红色喷雾罐，背景为浅色墙壁。物体边缘清晰，光照自然，无明显AI生成痕迹或局部编辑迹象。
Suspected Anomalies: 无明显异常，图像纹理自然，边缘过渡平滑，无压缩块、噪点或生成式伪影。
Tool Target & Hypothesis: <call_trufor></call_trufor> —— 用于检测局部编辑，因图像无明显可疑区域，但为确保局部问题已调查，需调用局部工具进行验证。TruFor 可提供局部编辑分数及异常/置信度图，若无高响应或低可靠性，可支持 Not tampered；若有高响应且高可靠性，可支持 Tampered。
</planning>
<call_trufor></call_trufor>`
- 复核轮 #2（feedback_turn=5）：
  - 类型：['local_closing']；权限：{'protocol_mode': 'final', 'allowed_actions': ['rewrite_verdict_only'], 'retest_allowed': False, 'allowed_tools': [], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'rewrite_only_correction'}
  - 模型实际：`model_action=rewrite_verdict`，`model_protocol_mode=final`，called_tools=None，judgment_after_review=maintained，new_evidence_added_after_review=False
  - 实际复核反馈原文：
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-650f4d81e7），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 需要按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。不得把已测工具写成未调用。
本轮允许的动作：只允许重写裁决，不要输出 <call_x> 或调用任何专家。请先修正以上所有问题，只输出简短的 <reasoning> 和完整 <verdict>（也接受结构完整、可解析的裸 <verdict>）。最终结论仍由你决定，控制器不修改你的标签。]
```
  - 模型响应原文（turn 6）：`<reasoning>
已测量局部工具 `trufor`（E-650f4d81e7），其返回的主要候选 c1 [301,509,842,1000] 响应中等（0.691），可靠性中等（0.531），但原图中无任何具体结构（如水印、logo、时间戳、边框或文字）能解释该响应的位置和形状，且该区域为自然场景，无编辑痕迹。因此，该候选不支持局部 Tampered，局部标签应为 Uncertain。PROBE 低分支持整图 Real，且无局部编辑迹象，故总体为 Real。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-f4f390290f", "E-650f4d81e7"], "synthesis": "图像整体外观自然，无明显AI生成痕迹或局部编辑迹象。PROBE测量得原始分数0.000406（低档，方向Real），显著减弱整图AI生成嫌疑，支持图像为真实拍摄。已测量局部工具 `trufor`（E-650f4d81e7），其返回的主要候选 c1 [301,509,842,1000] 响应中等（0.691），可靠性中等（0.531），但原图中`

- protocol_mode 序列：旧 `['normal', 'normal', 'normal', 'normal', 'final']` → 新 `['normal', 'normal', 'normal', 'normal', 'normal', 'final']`
- 新旧模型调用 protocol/尝试：旧 5 次；新 6 次

## eb_gen_016_letter_style_real__original

- 真值：Fake / Not tampered
- 旧 §14.130：`Uncertain / Not tampered`，调用 `['probe', 'trufor']`，未出现在最终执行序列的专家：`['pim']`，2 次专家调用，6 轮，187.13 s
- 新 §14.135：`Uncertain / Not tampered`，调用 `['probe', 'trufor', 'pim']`，未出现在最终执行序列的专家：`[]`，3 次专家调用，7 轮，398.13 s
- 旧版触发检查：[{"turn": 2, "kind": "closing_gap", "after_check": "called", "cited_tools": ["trufor", "pim"]}, {"turn": 2, "kind": "coverage_review", "issues": ["local_uncertain_without_trufor"], "after_check": "called"}, {"turn": 5, "kind": "local_closing", "issues": ["measured_tool_reported_missing"], "after_check": "concluded_without_new_measurement"}, {"turn": 5, "kind": "closing_gap", "after_check": "concluded_without_new_measurement", "cited_tools": ["pim"]}, {"turn": 5, "kind": "candidate_exclusion", "candidate_ids": ["c2", "c3"], "after_check": "concluded_without_new_measurement"}]

### 旧版复核路径 / protocol_mode

- 复核消息 #5（下轮 `protocol_mode=normal`）：
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案补测复核）：你的结案以“trufor、pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- 紧随其后的模型输出（节选）：`<planning>
Suspected Region: none
Visual Observation: 图像显示一面红砖墙，砖块排列整齐，表面有自然的磨损和污渍。墙面上嵌有白色立体字母，拼出“MONKEY BANANAS”字样，字母边缘有轻微的风化痕迹，与砖墙材质和颜色形成对比。右下角有一个“Imagen”水印。整体画面清晰，光线均匀，无明显压缩或合成痕迹。
Suspected Anomalies: 无明显异常，但右下角“Imagen”水印可能为AI生成图像的标识，需进一步验证。字母“MONKEY BANANAS”与砖墙的结合是否自然，是否存在局部编辑痕迹。
Tool Target & Hypothesis: <call_trufor></call_trufor> —— 调用局部编辑工具 trufor，以判断图像中是否存在局部内容添加、删除或替换。由于PROBE分数较低，且图像整体呈现自然纹理和光照，局部编辑的可能性较低，但尚未有证据支持或排除。
</planning>
<call_trufor></call_trufor>`
- 复核消息 #14（下轮 `protocol_mode=final`）：
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-fd5c372ea4），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑尚未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。不得把已测工具写成未调用。最终结论仍由你决定。
LAST CHECK（深判结案补测复核）：你的结案以“pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。
LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [995, 949, 1000, 967]，来源 trufor，可靠性 0.786453）；c3（bbox [997, 926, 1000, 931]，来源 trufor，可靠性 0.768601）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 w
```
- 紧随其后的模型输出（节选）：`<reasoning>
PROBE 工具返回的原始分数为 0.335024，位于 [0.2, 0.4) 区间（较低档），方向为 Real，表明整图 AI 生成嫌疑被减弱，但未达到支持整体 Fake 的阈值。图像中右下角“Imagen”水印可能为AI生成图像的标识，但PROBE未支持整体Fake，因此不能仅凭此水印下结论。

局部编辑方面，trufor 工具已测量（E-fd5c372ea4），返回的局部篡改检测分数为 0.3822（图级异常信号偏弱），未达到其诊断阈值，且未提供强局部响应。trufor 返回的候选 c1（[946, 854, 1000, 991]）响应为 0.896（区域响应明显），同区可靠性为 0.655（较高），但该区域正是“Imagen”水印所在位置。水印本身是图像的一部分，其位置和形状与原图砖墙边缘自然衔接，无明显合成痕迹。因此，该候选响应可解释为水印本身，而非局部编辑。

trufor 返回的候选 c2（[995, 949, 1000, 967]）和 c3（[997, 926, 1000, 931]）响应较低（0.543435 和 0.522459），可靠性较高`

### 新版统一复核权限 / 响应

- 复核轮 #0（feedback_turn=2）：
  - 类型：['closing_gap', 'coverage_review']；权限：{'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['trufor', 'pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
  - 模型实际：`model_action=retest`，`model_protocol_mode=normal`，called_tools=['trufor']，judgment_after_review=changed，new_evidence_added_after_review=True
  - 实际复核反馈原文：
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案补测复核）：你的结案以“trufor、pim 尚未调用/未测量”作为 Uncertain 的主要原因，但本会话没有测量它。请重新考虑该分项/结论：说明该测量是否可能改变当前不确定性；若仍要结案，需要说明该测量为何不适用或不会实质改变结论，或它为何不能回答当前问题。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持或需要修正。请重新考虑并修正这些问题。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量。局部工具：`trufor`、`pim`。没有局部有效测量时不能把 Uncertain 当作已调查，但 local_manipulation 仍只能写合法值 Uncertain，并在文字中说明尚未调用或无可测工具，不能用“未测量”等非法值代替；一位局部工具有效测量即可覆盖局部问题，不要求全部测量。有局部有效测量后，若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。
本轮允许的动作：你可以自主选择补测或重新结案。若补测，请从仍适用且可调用的工具中选择一个（`trufor`、`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接重新结案，请先修正以上所有问题，只输出 <reasoning> 和完整 <verdict>。最终结论仍由你决定，控制器不修改你的标签。]
```
  - 模型响应原文（turn 3）：`<planning>
Suspected Region: none
Visual Observation: 图像显示一面红砖墙，砖块排列整齐，表面有自然的磨损和污渍。墙面上嵌有白色立体字母，拼出“MONKEY BANANAS”字样，字母边缘有轻微的风化痕迹，与砖墙材质和颜色形成对比。右下角有一个“Imagen”水印。整体画面清晰，光线均匀，无明显压缩或合成痕迹。
Suspected Anomalies: 无明显异常，但右下角“Imagen”水印可能为AI生成图像的标识，需进一步验证。字母“MONKEY BANANAS”与砖墙的结合是否自然，是否存在局部编辑痕迹。
Tool Target & Hypothesis: <call_trufor></call_trufor> —— 调用 trufor 工具进行局部编辑检测，因为图像中“MONKEY BANANAS”字样与砖墙结合自然，但右下角“Imagen”水印提示可能为AI生成图像，需通过 trufor 工具获取局部编辑证据。
</planning>
<call_trufor></call_trufor>`
- 复核轮 #1（feedback_turn=4）：
  - 类型：['local_closing', 'closing_gap', 'candidate_exclusion']；权限：{'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
  - 模型实际：`model_action=retest`，`model_protocol_mode=normal`，called_tools=['pim']，judgment_after_review=maintained，new_evidence_added_after_review=True
  - 实际复核反馈原文：
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-fd5c372ea4），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑尚未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 需要按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。不得把已测工具写成未调用。
LAST CHECK（深判结案补测复核）：你的结案以“pim 尚未调用/未测量”作为 Uncertain 的主要原因，但本会话没有测量它。请重新考虑该分项/结论：说明该测量是否可能改变当前不确定性；若仍要结案，需要说明该测量为何不适用或不会实质改变结论，或它为何不能回答当前问题。
LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [995, 949, 1000, 967]，来源 trufor，可靠性 0.786453）；c3（bbox [997, 926, 1000, 931]，来源 trufor，可靠性 0.768601）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 请逐项重新考虑这些候选：说明原图中具体哪个结构或证据能解释或支持这些候选；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。
本轮允许的动作：你可以自主选择补测或重新结案。若补测，请从仍适用且可调用的工具中选择一个（`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接重新结案，请先修正以上所有问题，只输出 <reasoning> 和完整 <verdict>。最终结论仍由你决定，控制器不修改你的标签。]
```
  - 模型响应原文（turn 5）：`<planning>
Suspected Region: none
Visual Observation: 图像显示一面红砖墙，砖块排列整齐，表面有自然的磨损和污渍。墙面上嵌有白色立体字母，拼出“MONKEY BANANAS”字样，字母边缘有轻微的风化痕迹，与砖墙材质和颜色形成对比。右下角有一个“Imagen”水印。整体画面清晰，光线均匀，无明显压缩或合成痕迹。
Suspected Anomalies: 无明显异常，但右下角“Imagen”水印可能为AI生成图像的标识，需进一步验证。字母“MONKEY BANANAS”与砖墙的结合是否自然，是否存在局部编辑痕迹。
Tool Target & Hypothesis: <call_pim></call_pim> —— 调用 pim 工具进行局部编辑检测，因为 trufor 返回的候选 c2 和 c3 响应较低（0.543 和 0.522），可靠性较高（0.786 和 0.769），但未达到强响应阈值，且无具体同区内容反证，不足以支持局部 Tampered。pim 工具可以提供局部编辑的测量，帮助判断是否存在局部内容添加、删除或替换。
</planning>
<call_pim></call_pim>`

- protocol_mode 序列：旧 `['normal', 'normal', 'normal', 'normal', 'normal', 'final']` → 新 `['normal', 'normal', 'normal', 'normal', 'normal', 'normal', 'normal', 'final']`
- 新旧模型调用 protocol/尝试：旧 6 次；新 8 次

## eb_gen_024_cat__original

- 真值：Fake / Not tampered
- 旧 §14.130：`Fake / Not tampered`，调用 `['probe', 'trufor']`，未出现在最终执行序列的专家：`['pim']`，2 次专家调用，6 轮，154.04 s
- 新 §14.135：`Fake / Uncertain`，调用 `['probe']`，未出现在最终执行序列的专家：`['trufor', 'pim']`，1 次专家调用，4 轮，71.39 s
- 旧版触发检查：[{"turn": 2, "kind": "closing_consistency", "after_check": "called", "cited_tools": ["trufor", "pim"]}, {"turn": 2, "kind": "coverage_review", "issues": ["local_uncertain_without_trufor"], "after_check": "called"}, {"turn": 4, "kind": "local_closing", "issues": ["measured_tool_reported_missing"], "after_check": "concluded_without_new_measurement"}, {"turn": 4, "kind": "candidate_exclusion", "candidate_ids": ["c2", "c3"], "after_check": "concluded_without_new_measurement"}, {"turn": 5, "kind": "candidate_exclusion", "candidate_ids": ["c1"], "after_check": "concluded_without_new_measurement"}]

### 旧版复核路径 / protocol_mode

- 复核消息 #5（下轮 `protocol_mode=normal`）：
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- 紧随其后的模型输出（节选）：`<planning>
Suspected Region: none
Visual Observation: 图像显示四只橘色虎斑猫围绕一个黑色托盘，托盘上放着多个装饰有红色水果和白色奶油的小蛋糕。猫的毛发细节清晰，眼神和姿态自然。地面铺有带粉色圆点的浅色布料，背景为浅蓝色墙面。右下角有“Imagen”水印。
Suspected Anomalies: 无明显可见的图像伪影或编辑痕迹。猫的毛发、蛋糕的奶油和水果、地面的圆点图案均呈现自然纹理和光照。右下角水印为常见AI生成图像标识。
Tool Target & Hypothesis: <call_trufor></call_trufor> —— 调用局部编辑检测工具，以判断图像是否存在局部内容添加、删除或替换。虽然PROBE已支持整体为AI生成，但局部编辑仍需局部工具测量确认，且根据规则，局部Uncertain需由局部工具测量支持，因此必须调用局部工具以完成局部结论。
</planning>
<call_trufor></call_trufor>`
- 复核消息 #12（下轮 `protocol_mode=final`）：
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-a93c612664），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。不得把已测工具写成未调用。最终结论仍由你决定。
LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [946, 856, 996, 990]，来源 trufor，可靠性 0.921513）；c3（bbox [495, 583, 530, 609]，来源 trufor，可靠性 0.648583）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```
- 紧随其后的模型输出（节选）：`<planning>
Suspected Region: [946, 856, 996, 990]（TruFor 候选 c2）
Visual Observation: 原图右下角有“Imagen”水印，与 c2 候选区域重叠。该水印为常见 AI 生成图像标识，可能解释该响应。
Suspected Anomalies: TruFor 在 c2 区域响应强（0.761987），同区可靠性高（0.921513），但原图中“Imagen”水印与该区域重叠，可能解释该响应。
Tool Target & Hypothesis: 评估 c2 候选是否支持局部 Tampered。TruFor 在该区域响应强且可靠性高，但原图中“Imagen”水印与该区域重叠，该水印可解释该响应。因此，c2 候选应标记为“可解释”，排除局部 Tampered。
</planning>
<reasoning>
TruFor 返回的候选 c2（[946, 856, 996, 990]）在右下角呈现强异常响应（0.761987），同区可靠性高（0.921513）。然而，原图中该区域存在“Imagen”水印，该水印与 c2 区`
- 复核消息 #14（下轮 `protocol_mode=normal`）：
```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [27, 0, 1000, 1000]，来源 trufor，可靠性 0.406118）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```
- 紧随其后的模型输出（节选）：`<planning>
Suspected Region: [27, 0, 1000, 1000]（TruFor 候选 c1）
Visual Observation: 原图显示四只橘色虎斑猫围绕黑色托盘，托盘上放有装饰蛋糕，地面铺有粉色圆点布料，右下角有“Imagen”水印。图像整体自然，无明显编辑痕迹。
Suspected Anomalies: TruFor 在 c1 区域响应强（0.830），同区可靠性中等（0.406），但原图中“Imagen”水印与该区域重叠，可能解释该响应。
Tool Target & Hypothesis: 评估 c1 候选是否支持局部 Tampered。TruFor 在该区域响应强且可靠性中等，但原图中“Imagen”水印与该区域重叠，该水印可解释该响应。因此，c1 候选应标记为“可解释”，排除局部 Tampered。
</planning>
<reasoning>
TruFor 返回的候选 c1（[27, 0, 1000, 1000]）在全图区域呈现强异常响应（0.830），同区可靠性为中等（0.406）。然而，原图右下角存在“Imagen”水印，该水印与`

### 新版统一复核权限 / 响应

- 复核轮 #0（feedback_turn=2）：
  - 类型：['closing_consistency', 'coverage_review']；权限：{'protocol_mode': 'normal', 'allowed_actions': ['call_one_untried_expert', 'rewrite_verdict'], 'retest_allowed': True, 'allowed_tools': ['trufor', 'pim'], 'budget_remaining': True, 'final_validation_pending': False, 'reason': 'substantive_evidence_review_with_callable_tool'}
  - 模型实际：`model_action=rewrite_verdict`，`model_protocol_mode=normal`，called_tools=None，judgment_after_review=maintained，new_evidence_added_after_review=False
  - 实际复核反馈原文：
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本会话没有测量它。请重新考虑该分项/结论：说明该测量是否可能改变该分项；若仍要带着这个不确定性结案，需要说明为什么现有证据足以结案，以及该测量为什么不会改变结论。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持或需要修正。请重新考虑并修正这些问题。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量。局部工具：`trufor`、`pim`。没有局部有效测量时不能把 Uncertain 当作已调查，但 local_manipulation 仍只能写合法值 Uncertain，并在文字中说明尚未调用或无可测工具，不能用“未测量”等非法值代替；一位局部工具有效测量即可覆盖局部问题，不要求全部测量。有局部有效测量后，若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。
本轮允许的动作：你可以自主选择补测或重新结案。若补测，请从仍适用且可调用的工具中选择一个（`trufor`、`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接重新结案，请先修正以上所有问题，只输出 <reasoning> 和完整 <verdict>。最终结论仍由你决定，控制器不修改你的标签。]
```
  - 模型响应原文（turn 3）：`<reasoning>
本会话中，PROBE 工具已测量并返回高分（0.7546，位于[0.6,0.8)区间），足以支持整体为 AI 生成图像（Fake），且图像中“Imagen”水印与 AI 生成图像特征一致，进一步支持该结论。局部编辑方面，尚未调用任何局部能力工具（trufor 或 pim），因此无法判断是否存在局部内容添加、删除或替换。根据规则，局部编辑必须由局部工具测量支持，且局部 Tampered 时整体必须为 Fake；当前无局部测量，因此局部结论为 Uncertain，但不影响整体 Fake 的判定。

关于“未测量局部工具”的问题：本会话中，trufor 和 pim 均未被调用，且无任何局部测量结果。根据规则，局部编辑状态未知时，只能写 Uncertain，不能写 Not tampered 或其他非法值。局部工具的测量结果不会改变整体 Fake 的结论，因为整体真伪由 PROBE 的高分决定，且局部编辑的缺失测量不影响整体判定。因此，局部 Uncertain 是合法且必要的，无需补测。

关于“局部工具是否可能改变结论”的问题：局部工具的测量结果不会改变整体 Fake 的结论，因为整体真伪由 PROBE 的高分决定，且局部编辑的缺失测量不影响整体判定。因此，无需补测。

关于“证据覆盖复核”的问题：本会话中，PROBE 工具已测量并返回高分，足以支持整体 Fake；`

- protocol_mode 序列：旧 `['normal', 'normal', 'normal', 'normal', 'final', 'normal']` → 新 `['normal', 'normal', 'normal', 'final']`
- 新旧模型调用 protocol/尝试：旧 6 次；新 4 次

