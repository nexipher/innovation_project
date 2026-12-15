# §14.136 十二张代表样本三版本对照（§14.130 / §14.135 / §14.136）

A=§14.130 正式基线；B=§14.135 统一权限实验；C=§14.136 当前版本。每例保留首次结案、复核触发/反馈原文/权限、模型补测或重写选择、调用路径、最终标签与候选审计；B/C 复核来自 audit，A 从 trace conversations+model_calls 精确映射重建。

## mnw__Real__DIV2K_valid_HR__0808__q95

- 真值：Real / Not tampered (MNW)
- **A_14_130** 最终 `Real/Not tampered`；调用 `probe>trufor`；2 专家/5 轮/134.35s；首次结案 `Real/Not tampered` (turn 2, normal)；coverage=pass_after_correction
  - 复核#0 ['coverage_review'] issues=None protocol=normal allows_retest=True allowed_tools=[] → model_action=`retest` model_proto=`normal` called=['trufor'] after=`None/None` judgment=None new_evidence=None
    ```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Not tampered，但本会话没有局部能力的有效测量。可用的局部工具：<call_trufor>、<call_pim>。请先调用其中一位（只输出一个 <call_x>）；局部问题未测时应写 Uncertain。一位局部工具有效测量即可覆盖局部问题，不要求把同类工具全部调用一遍；若跳过另一位，说明它能补充什么、为什么本案可以跳过。调用后若局部高分且同区域有高响应，局部写 Tampered 并说明响应区域与内容；若低分/无高响应，局部写 Not tampered（不是 Not applicable）。总体真伪由唯一的 overall verdict 回答；局部 Tampered 时总体必须是 Fake。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
  - 复核#1 ['local_closing', 'candidate_exclusion'] issues=None protocol=final allows_retest=False allowed_tools=[] → model_action=`rewrite_verdict` model_proto=`final` called=[] after=`Real/Not tampered` judgment=None new_evidence=None
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-01256c996c），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。不得把已测工具写成未调用。最终结论仍由你决定。
LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [478, 58, 574, 188]，来源 trufor，可靠性 0.36298）；c2（bbox [417, 762, 473, 829]，来源 trufor，可靠性 0.351662）；c3（bbox [448, 187, 486, 225]，来源 trufor，可靠性 0.323165）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```
    模型理由（reasoning 原文节选）:
    ```text
PROBE 工具返回的原始分数为 0.000804，位于 [0.0, 0.2) 低档，方向为 Real，显著减弱了整图 AI 生成的嫌疑。该分数未经过本地校准，是模型对 AI 生成类的预测概率，其阈值为 0.5，低于该阈值不支持整体 Fake。结合图像内容：自然风光、真实建筑、水面倒影、光影与纹理细节均符合真实摄影特征，无明显AI生成痕迹或局部编辑迹象。因此，整图真伪判断为 Real。

局部编辑方面，trufor 工具已测量（E-01256c996c），返回局部篡改检测分数 0.1093，低于其诊断阈值，图级异常信号很弱。其返回的三个自有候选（c1、c2、c3）均位于图像中自然区域，如水面、山体、建筑边缘等，且同区可靠性均偏低（0.323–0.363）。在这些候选区域，原图内容为自然景观，无任何可见的编辑痕迹（如拼接、重绘、添加或删除内容）。因此，这些候选无法支持局部 Tampered，且无具体结构能解释其位置和形状，故局部编辑判断为 Not tampered。

交叉工具比较：PROBE 已支持整图 Real，trufor 未发现强局部编辑证据，且其候选区域无具体反证，因此局部 Not tampered 的结论合理。若调用 pim，可能发现局部异常，但当前图像无任何视觉异常，且 trufor 已支持 Not tampered，因此 pim 的测量不会实质改变局部结论。

剩余不确定性：局部编辑已由 trufor 测量，且其候选区域无具体反证，因此局部 Not tampered 的结论是合理的。若未来调用 pim，可能发现局部异常，但当前图像无任何视觉异常，且 trufor 已支持 Not tampered，因此局部 Not tampered 的结论是合理的。

结论：整图真伪为 Real，局部编辑为 Not tampered，无可疑区域，证据支持真实拍摄，无局部编辑迹象。
    ```
  - 候选审计摘要：{}
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [478, 58, 574, 188] | False | 0.731733/0.36298 | None | ['trufor'] |
    | c2 | [417, 762, 473, 829] | False | 0.71053/0.351662 | None | ['trufor'] |
    | c3 | [448, 187, 486, 225] | False | 0.832617/0.323165 | None | ['trufor'] |
- **B_14_135** 最终 `Real/Uncertain`；调用 `probe`；1 专家/4 轮/83.16s；首次结案 `Real/Not tampered` (turn 2, normal)；coverage=failed
  - 复核#0 ['coverage_review'] issues=['local_manipulation_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`rewrite_verdict` model_proto=`normal` called=[] after=`Real/Uncertain` judgment=changed new_evidence=False
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持或需要修正。请重新考虑并修正这些问题。
- local_manipulation=Not tampered，但本会话没有局部能力的有效测量。局部工具：`trufor`、`pim`。局部问题未测时局部标签只能写合法值 Uncertain，并在文字中说明是尚未调用或无可测工具的限制；不能把“未测量”等非法词当作 local_manipulation 的值。一位局部工具有效测量即可覆盖局部问题，不要求把同类工具全部测量一遍；若跳过另一位，说明它能补充什么、为什么本案可以跳过。有局部有效测量后，若局部高分且同区域有高响应，局部写 Tampered 并说明响应区域与内容；若低分/无高响应，局部写 Not tampered（不是 Not applicable）。总体真伪由唯一的 overall verdict 回答；局部 Tampered 时总体必须是 Fake。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。
本轮允许的动作：你可以自主选择补测或重新结案。若补测，请从仍适用且可调用的工具中选择一个（`trufor`、`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接重新结案，请先修正以上所有问题，只输出 <reasoning> 和完整 <verdict>。最终结论仍由你决定，控制器不修改你的标签。]
```
    模型理由（reasoning 原文节选）:
    ```text
PROBE 工具已测量整图真伪，返回低档分数（0.000804），支持整图 Real。局部编辑问题尚未测量，因此根据规则，局部标签不能写 Not tampered，而应写 Uncertain，因为局部工具（trufor 或 pim）未被调用，且无任何局部测量支持或排除局部编辑。图像中无任何视觉异常，但局部未测量，因此局部结论为 Uncertain，而非 Not tampered。

由于局部工具未测量，无法确认是否存在局部编辑，因此局部标签必须为 Uncertain。整图真伪仍为 Real，因为 PROBE 的低档分数支持真实，且图像无任何局部编辑迹象。但局部未测量，因此局部标签不能写 Not tampered。

若调用 trufor 或 pim，可能发现局部异常，但当前图像无任何视觉异常，且 PROBE 已支持 Real，因此局部工具的测量不会实质改变整体结论。但局部未测量，因此局部标签必须为 Uncertain。

剩余不确定性：局部编辑未测量，因此无法排除极小概率的局部编辑，但图像中无任何可疑区域，且整图真伪已支持 Real，因此局部 Uncertain 的结论是合理的。若未来调用局部工具，可能发现局部异常，但当前图像无任何视觉异常，且 PROBE 已支持 Real，因此局部 Uncertain 的结论是合理的。

结论：整图真伪为 Real，局部编辑为 Uncertain，无可疑区域，证据支持真实拍摄，但局部未测量，因此局部标签为 Uncertain。
    ```
  - 复核#1 ['closing_consistency', 'coverage_review'] issues=['local_uncertain_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`rewrite_verdict` model_proto=`normal` called=[] after=`Real/Uncertain` judgment=maintained new_evidence=False
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本会话没有测量它。请重新考虑该分项/结论：说明该测量是否可能改变该分项；若仍要带着这个不确定性结案，需要说明为什么现有证据足以结案，以及该测量为什么不会改变结论。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持或需要修正。请重新考虑并修正这些问题。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量。局部工具：`trufor`、`pim`。没有局部有效测量时不能把 Uncertain 当作已调查，但 local_manipulation 仍只能写合法值 Uncertain，并在文字中说明尚未调用或无可测工具，不能用“未测量”等非法值代替；一位局部工具有效测量即可覆盖局部问题，不要求全部测量。有局部有效测量后，若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。
本轮允许的动作：你可以自主选择补测或重新结案。若补测，请从仍适用且可调用的工具中选择一个（`trufor`、`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接重新结案，请先修正以上所有问题，只输出 <reasoning> 和完整 <verdict>。最终结论仍由你决定，控制器不修改你的标签。]
```
    模型理由（reasoning 原文节选）:
    ```text
PROBE 工具已测量整图真伪，返回低档分数（0.000804），支持整图 Real。局部编辑问题尚未测量，因此根据规则，局部标签必须写 Uncertain，因为局部工具（trufor 或 pim）未被调用，且无任何局部测量支持或排除局部编辑。图像中无任何视觉异常，但局部未测量，因此局部结论为 Uncertain，而非 Not tampered。

由于局部工具未测量，无法确认是否存在局部编辑，因此局部标签必须为 Uncertain。整图真伪仍为 Real，因为 PROBE 的低档分数支持真实，且图像无任何局部编辑迹象。但局部未测量，因此局部标签不能写 Not tampered。

若调用 trufor 或 pim，可能发现局部异常，但当前图像无任何视觉异常，且 PROBE 已支持 Real，因此局部工具的测量不会实质改变整体结论。但局部未测量，因此局部标签必须为 Uncertain。

剩余不确定性：局部编辑未测量，因此无法排除极小概率的局部编辑，但图像中无任何可疑区域，且整图真伪已支持 Real，因此局部 Uncertain 的结论是合理的。若未来调用局部工具，可能发现局部异常，但当前图像无任何视觉异常，且 PROBE 已支持 Real，因此局部 Uncertain 的结论是合理的。

结论：整图真伪为 Real，局部编辑为 Uncertain，无可疑区域，证据支持真实拍摄，但局部未测量，因此局部标签为 Uncertain。
    ```
  - 候选审计摘要：{"final_overall_verdict": "Real", "final_local_manipulation": "Uncertain", "candidate_count": 0, "strong_candidate_count": 0, "has_strong_candidate": false, "strong_candidates_adopted_as_tampered": 0, "strong_candidates_not_adopted": 0, "strong_not_adopted_not_discussed": 0, "strong_not_adopted_specific_rule_hit": 0, "strong_not_adopted_exclusion_basis_only": 0, "strong_not_adopted_other_reference": 0, "final_local_tampered": false, "no_strong_candidate_but_final_tampered": false, "final_tampered_without_cited_strong_candidate": false, "tampered_downgraded_after_review": 0, "tampered_downgraded_after_review_without_new_evidence": 0, "tampered_downgraded_any_round": 0, "tampered_downgraded_after_final_validation": 0, "review_rounds_total": 2, "review_rounds_allowing_retest": 2, "review_rounds_rewrite_only": 0, "review_rounds_with_model_retest": 0, "candidate_strength_reviews": 0, "candida
- **C_14_136** 最终 `Real/Not tampered`；调用 `probe>trufor>pim`；3 专家/6 轮/205.25s；首次结案 `Real/Not tampered` (turn 2, normal)；coverage=pass_after_correction
  - 复核#0 ['coverage_review'] issues=['local_manipulation_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`retest` model_proto=`normal` called=['trufor'] after=`None/None` judgment=maintained new_evidence=True
    ```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Not tampered，但本会话没有局部能力的有效测量。可用的局部工具：<call_trufor>、<call_pim>。请先调用其中一位（只输出一个 <call_x>）；局部问题未测时应写 Uncertain。一位局部工具有效测量即可覆盖局部问题，不要求把同类工具全部调用一遍；若跳过另一位，说明它能补充什么、为什么本案可以跳过。调用后若局部高分且同区域有高响应，局部写 Tampered 并说明响应区域与内容；若低分/无高响应，局部写 Not tampered（不是 Not applicable）。总体真伪由唯一的 overall verdict 回答；局部 Tampered 时总体必须是 Fake。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
  - 复核#1 ['local_closing', 'candidate_exclusion'] issues=['measured_tool_reported_missing'] protocol=normal allows_retest=True allowed_tools=['pim'] → model_action=`retest` model_proto=`normal` called=['pim'] after=`None/None` judgment=maintained new_evidence=True
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-01256c996c），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请保留并修正上述全部问题：若需要补测，请从仍适用且可调用的局部工具中选择一个（当前仍可调用：`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接结案，请先按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。若直接结案而不调用仍可用的局部工具（当前仍可调用：`pim`），请结合当前图像、已有证据和该工具能力说明为什么它无法实质解决剩余疑点或补测为何不会改变结论；总体已经明确不能单独作为跳过局部调查的理由。不得把已测工具写成未调用。最终结论仍由你决定。
LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [478, 58, 574, 188]，来源 trufor，可靠性 0.36298）；c2（bbox [417, 762, 473, 829]，来源 trufor，可靠性 0.351662）；c3（bbox [448, 187, 486, 225]，来源 trufor，可靠性 0.323165）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```
  - 候选审计摘要：{"final_overall_verdict": "Real", "final_local_manipulation": "Not tampered", "candidate_count": 4, "strong_candidate_count": 0, "has_strong_candidate": false, "strong_candidates_adopted_as_tampered": 0, "strong_candidates_not_adopted": 0, "strong_not_adopted_not_discussed": 0, "strong_not_adopted_specific_rule_hit": 0, "strong_not_adopted_exclusion_basis_only": 0, "strong_not_adopted_other_reference": 0, "final_local_tampered": false, "no_strong_candidate_but_final_tampered": false, "final_tampered_without_cited_strong_candidate": false, "local_capability_measured": true, "callable_local_tools_at_close": [], "unfinished_local_investigation_direct_close": false, "unfinished_local_investigation_reason_raw": null, "tampered_downgraded_after_review": 0, "tampered_downgraded_after_review_without_new_evidence": 0, "tampered_downgraded_after_review_without_new_evidence_to_uncertain": 0, "tampe
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [478, 58, 574, 188] | False | 0.731733/0.36298 | None | ['trufor'] |
    | c2 | [417, 762, 473, 829] | False | 0.71053/0.351662 | None | ['trufor'] |
    | c3 | [448, 187, 486, 225] | False | 0.832617/0.323165 | None | ['trufor'] |
    | c4 | [808, 172, 889, 323] | False | None/None | 0.594582 | ['pim'] |

## columbia__canong3_canonxt_sub_15__authentic

- 真值：Real / Not tampered (Columbia)
- **A_14_130** 最终 `Real/Not tampered`；调用 `probe>trufor`；2 专家/5 轮/101.23s；首次结案 `Real/Not tampered` (turn 2, normal)；coverage=pass_after_correction
  - 复核#0 ['coverage_review'] issues=None protocol=normal allows_retest=True allowed_tools=[] → model_action=`retest` model_proto=`normal` called=['trufor'] after=`None/None` judgment=None new_evidence=None
    ```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Not tampered，但本会话没有局部能力的有效测量。可用的局部工具：<call_trufor>、<call_pim>。请先调用其中一位（只输出一个 <call_x>）；局部问题未测时应写 Uncertain。一位局部工具有效测量即可覆盖局部问题，不要求把同类工具全部调用一遍；若跳过另一位，说明它能补充什么、为什么本案可以跳过。调用后若局部高分且同区域有高响应，局部写 Tampered 并说明响应区域与内容；若低分/无高响应，局部写 Not tampered（不是 Not applicable）。总体真伪由唯一的 overall verdict 回答；局部 Tampered 时总体必须是 Fake。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
  - 复核#1 ['local_closing', 'candidate_exclusion'] issues=None protocol=final allows_retest=False allowed_tools=[] → model_action=`rewrite_verdict` model_proto=`final` called=[] after=`Real/Not tampered` judgment=None new_evidence=None
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-650f4d81e7），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。不得把已测工具写成未调用。最终结论仍由你决定。
LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [129, 0, 218, 9]，来源 trufor，可靠性 0.781424）；c3（bbox [246, 881, 315, 908]，来源 trufor，可靠性 0.811108）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```
    模型理由（reasoning 原文节选）:
    ```text
TruFor 已测量（E-650f4d81e7），返回候选 c1（[301, 509, 842, 1000]）响应 0.691（区域响应中等），可靠性 0.531（中等），但原图中该区域为自然桌面与背景交界，无可见水印、logo、时间戳、边框或文字，也无自然边缘或压缩块能解释该响应。因此，该响应无法被解释为局部编辑，且无具体反证支持编辑。PROBE 低分支持整图真实，局部无证据支持编辑，故判定为 Not tampered。PIM 无需调用，因 TruFor 已提供足够证据，且无具体疑点需复核。
    ```
  - 候选审计摘要：{}
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [301, 509, 842, 1000] | False | 0.691333/0.530877 | None | ['trufor'] |
    | c2 | [129, 0, 218, 9] | False | 0.639151/0.781424 | None | ['trufor'] |
    | c3 | [246, 881, 315, 908] | False | 0.514533/0.811108 | None | ['trufor'] |
- **B_14_135** 最终 `Real/Uncertain`；调用 `probe>trufor`；2 专家/6 轮/114.83s；首次结案 `Real/Not tampered` (turn 2, normal)；coverage=pass_after_correction
  - 复核#0 ['coverage_review'] issues=['local_manipulation_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`rewrite_verdict` model_proto=`normal` called=[] after=`Real/Uncertain` judgment=changed new_evidence=False
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持或需要修正。请重新考虑并修正这些问题。
- local_manipulation=Not tampered，但本会话没有局部能力的有效测量。局部工具：`trufor`、`pim`。局部问题未测时局部标签只能写合法值 Uncertain，并在文字中说明是尚未调用或无可测工具的限制；不能把“未测量”等非法词当作 local_manipulation 的值。一位局部工具有效测量即可覆盖局部问题，不要求把同类工具全部测量一遍；若跳过另一位，说明它能补充什么、为什么本案可以跳过。有局部有效测量后，若局部高分且同区域有高响应，局部写 Tampered 并说明响应区域与内容；若低分/无高响应，局部写 Not tampered（不是 Not applicable）。总体真伪由唯一的 overall verdict 回答；局部 Tampered 时总体必须是 Fake。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。
本轮允许的动作：你可以自主选择补测或重新结案。若补测，请从仍适用且可调用的工具中选择一个（`trufor`、`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接重新结案，请先修正以上所有问题，只输出 <reasoning> 和完整 <verdict>。最终结论仍由你决定，控制器不修改你的标签。]
```
    模型理由（reasoning 原文节选）:
    ```text
PROBE 已测量整图真伪，其原始分数为 0.000406（低档，方向 Real），显著减弱整图 AI 生成嫌疑，支持图像为真实拍摄。局部编辑问题尚未测量，但图像无任何视觉异常或可疑区域，因此局部标签应为 Uncertain，而非 Not tampered。根据规则，局部未测量时不能写 Not tampered，必须写 Uncertain 并说明限制。由于未调用任何局部工具，且图像无明显局部编辑迹象，局部问题无法确认，故局部标签为 Uncertain。总体真伪由 PROBE 支持 Real，且无重要未解决疑问，故确定为 Real。未调用 trufor 和 pim，因图像无局部可疑区域，且 PROBE 低分已足够支持整体 Real，无需局部工具补充。
    ```
  - 复核#1 ['coverage_review'] issues=['local_uncertain_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`retest` model_proto=`normal` called=['trufor'] after=`None/None` judgment=maintained new_evidence=True
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持或需要修正。请重新考虑并修正这些问题。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量。局部工具：`trufor`、`pim`。没有局部有效测量时不能把 Uncertain 当作已调查，但 local_manipulation 仍只能写合法值 Uncertain，并在文字中说明尚未调用或无可测工具，不能用“未测量”等非法值代替；一位局部工具有效测量即可覆盖局部问题，不要求全部测量。有局部有效测量后，若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。
本轮允许的动作：你可以自主选择补测或重新结案。若补测，请从仍适用且可调用的工具中选择一个（`trufor`、`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接重新结案，请先修正以上所有问题，只输出 <reasoning> 和完整 <verdict>。最终结论仍由你决定，控制器不修改你的标签。]
```
  - 复核#2 ['local_closing'] issues=['measured_tool_reported_missing'] protocol=final allows_retest=False allowed_tools=[] → model_action=`rewrite_verdict` model_proto=`final` called=[] after=`Real/Uncertain` judgment=maintained new_evidence=False
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-650f4d81e7），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 需要按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。不得把已测工具写成未调用。
本轮允许的动作：只允许重写裁决，不要输出 <call_x> 或调用任何专家。请先修正以上所有问题，只输出简短的 <reasoning> 和完整 <verdict>（也接受结构完整、可解析的裸 <verdict>）。最终结论仍由你决定，控制器不修改你的标签。]
```
    模型理由（reasoning 原文节选）:
    ```text
已测量局部工具 `trufor`（E-650f4d81e7），其返回的主要候选 c1 [301,509,842,1000] 响应中等（0.691），可靠性中等（0.531），但原图中无任何具体结构（如水印、logo、时间戳、边框或文字）能解释该响应的位置和形状，且该区域为自然场景，无编辑痕迹。因此，该候选不支持局部 Tampered，局部标签应为 Uncertain。PROBE 低分支持整图 Real，且无局部编辑迹象，故总体为 Real。
    ```
  - 候选审计摘要：{"final_overall_verdict": "Real", "final_local_manipulation": "Uncertain", "candidate_count": 3, "strong_candidate_count": 0, "has_strong_candidate": false, "strong_candidates_adopted_as_tampered": 0, "strong_candidates_not_adopted": 0, "strong_not_adopted_not_discussed": 0, "strong_not_adopted_specific_rule_hit": 0, "strong_not_adopted_exclusion_basis_only": 0, "strong_not_adopted_other_reference": 0, "final_local_tampered": false, "no_strong_candidate_but_final_tampered": false, "final_tampered_without_cited_strong_candidate": false, "tampered_downgraded_after_review": 0, "tampered_downgraded_after_review_without_new_evidence": 0, "tampered_downgraded_any_round": 0, "tampered_downgraded_after_final_validation": 0, "review_rounds_total": 3, "review_rounds_allowing_retest": 2, "review_rounds_rewrite_only": 1, "review_rounds_with_model_retest": 1, "candidate_strength_reviews": 0, "candida
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [301, 509, 842, 1000] | False | 0.691333/0.530877 | None | ['trufor'] |
    | c2 | [129, 0, 218, 9] | False | 0.639151/0.781424 | None | ['trufor'] |
    | c3 | [246, 881, 315, 908] | False | 0.514533/0.811108 | None | ['trufor'] |
- **C_14_136** 最终 `Real/Not tampered`；调用 `probe>trufor`；2 专家/6 轮/132.15s；首次结案 `Real/Not tampered` (turn 2, normal)；coverage=pass_after_correction
  - 复核#0 ['coverage_review'] issues=['local_manipulation_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`retest` model_proto=`normal` called=['trufor'] after=`None/None` judgment=maintained new_evidence=True
    ```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Not tampered，但本会话没有局部能力的有效测量。可用的局部工具：<call_trufor>、<call_pim>。请先调用其中一位（只输出一个 <call_x>）；局部问题未测时应写 Uncertain。一位局部工具有效测量即可覆盖局部问题，不要求把同类工具全部调用一遍；若跳过另一位，说明它能补充什么、为什么本案可以跳过。调用后若局部高分且同区域有高响应，局部写 Tampered 并说明响应区域与内容；若低分/无高响应，局部写 Not tampered（不是 Not applicable）。总体真伪由唯一的 overall verdict 回答；局部 Tampered 时总体必须是 Fake。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
  - 复核#1 ['local_closing', 'candidate_exclusion'] issues=['measured_tool_reported_missing'] protocol=normal allows_retest=True allowed_tools=['pim'] → model_action=`rewrite_verdict` model_proto=`normal` called=[] after=`Real/Not tampered` judgment=maintained new_evidence=False
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-650f4d81e7），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请保留并修正上述全部问题：若需要补测，请从仍适用且可调用的局部工具中选择一个（当前仍可调用：`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接结案，请先按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。若直接结案而不调用仍可用的局部工具（当前仍可调用：`pim`），请结合当前图像、已有证据和该工具能力说明为什么它无法实质解决剩余疑点或补测为何不会改变结论；总体已经明确不能单独作为跳过局部调查的理由。不得把已测工具写成未调用。最终结论仍由你决定。
LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [129, 0, 218, 9]，来源 trufor，可靠性 0.781424）；c3（bbox [246, 881, 315, 908]，来源 trufor，可靠性 0.811108）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```
    模型理由（reasoning 原文节选）:
    ```text
TruFor 返回的候选 c2（[129, 0, 218, 9]）响应 0.639（区域响应中等），可靠性 0.781（较高），但原图中该区域为自然桌面与喷雾罐底部边缘，无可见水印、logo、时间戳、边框或文字，也无自然边缘或压缩块能解释该响应。因此，该响应无法被解释为局部编辑，且无具体反证支持编辑。PROBE 低分支持整图真实，局部无证据支持编辑，故判定为 Not tampered。PIM 无需调用，因 TruFor 已提供足够证据，且无具体疑点需复核。
    ```
  - 复核#2 ['candidate_exclusion'] issues=[] protocol=normal allows_retest=True allowed_tools=['pim'] → model_action=`rewrite_verdict` model_proto=`normal` called=[] after=`Real/Not tampered` judgment=maintained new_evidence=False
    ```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [301, 509, 842, 1000]，来源 trufor，可靠性 0.530877）；c3（bbox [246, 881, 315, 908]，来源 trufor，可靠性 0.811108）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```
    模型理由（reasoning 原文节选）:
    ```text
TruFor 返回的候选 c1（[301, 509, 842, 1000]）响应 0.691（区域响应中等），可靠性 0.531（中等），但原图中该区域为自然桌面与背景交界，无可见水印、logo、时间戳、边框或文字，也无自然边缘或压缩块能解释该响应。因此，该响应无法被解释为局部编辑，且无具体反证支持编辑。PROBE 低分支持整图真实，局部无证据支持编辑，故判定为 Not tampered。PIM 无需调用，因 TruFor 已提供足够证据，且无具体疑点需复核。
    ```
  - 候选审计摘要：{"final_overall_verdict": "Real", "final_local_manipulation": "Not tampered", "candidate_count": 3, "strong_candidate_count": 0, "has_strong_candidate": false, "strong_candidates_adopted_as_tampered": 0, "strong_candidates_not_adopted": 0, "strong_not_adopted_not_discussed": 0, "strong_not_adopted_specific_rule_hit": 0, "strong_not_adopted_exclusion_basis_only": 0, "strong_not_adopted_other_reference": 0, "final_local_tampered": false, "no_strong_candidate_but_final_tampered": false, "final_tampered_without_cited_strong_candidate": false, "local_capability_measured": true, "callable_local_tools_at_close": ["pim"], "unfinished_local_investigation_direct_close": false, "unfinished_local_investigation_reason_raw": null, "tampered_downgraded_after_review": 0, "tampered_downgraded_after_review_without_new_evidence": 0, "tampered_downgraded_after_review_without_new_evidence_to_uncertain": 0, "
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [301, 509, 842, 1000] | False | 0.691333/0.530877 | None | ['trufor'] |
    | c2 | [129, 0, 218, 9] | False | 0.639151/0.781424 | None | ['trufor'] |
    | c3 | [246, 881, 315, 908] | False | 0.514533/0.811108 | None | ['trufor'] |

## eb_gen_016_letter_style_real__original

- 真值：Fake / Not tampered (EditBench)
- **A_14_130** 最终 `Uncertain/Not tampered`；调用 `probe>trufor`；2 专家/6 轮/187.13s；首次结案 `Uncertain/Uncertain` (turn 2, normal)；coverage=pass_after_correction
  - 复核#0 ['closing_gap', 'coverage_review'] issues=None protocol=normal allows_retest=True allowed_tools=[] → model_action=`retest` model_proto=`normal` called=['trufor'] after=`None/None` judgment=None new_evidence=None
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案补测复核）：你的结案以“trufor、pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
  - 复核#1 ['local_closing', 'closing_gap', 'candidate_exclusion'] issues=None protocol=final allows_retest=False allowed_tools=[] → model_action=`rewrite_verdict` model_proto=`final` called=[] after=`Uncertain/Not tampered` judgment=None new_evidence=None
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-fd5c372ea4），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑尚未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。不得把已测工具写成未调用。最终结论仍由你决定。
LAST CHECK（深判结案补测复核）：你的结案以“pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。
LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [995, 949, 1000, 967]，来源 trufor，可靠性 0.786453）；c3（bbox [997, 926, 1000, 931]，来源 trufor，可靠性 0.768601）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```
    模型理由（reasoning 原文节选）:
    ```text
PROBE 工具返回的原始分数为 0.335024，位于 [0.2, 0.4) 区间（较低档），方向为 Real，表明整图 AI 生成嫌疑被减弱，但未达到支持整体 Fake 的阈值。图像中右下角“Imagen”水印可能为AI生成图像的标识，但PROBE未支持整体Fake，因此不能仅凭此水印下结论。

局部编辑方面，trufor 工具已测量（E-fd5c372ea4），返回的局部篡改检测分数为 0.3822（图级异常信号偏弱），未达到其诊断阈值，且未提供强局部响应。trufor 返回的候选 c1（[946, 854, 1000, 991]）响应为 0.896（区域响应明显），同区可靠性为 0.655（较高），但该区域正是“Imagen”水印所在位置。水印本身是图像的一部分，其位置和形状与原图砖墙边缘自然衔接，无明显合成痕迹。因此，该候选响应可解释为水印本身，而非局部编辑。

trufor 返回的候选 c2（[995, 949, 1000, 967]）和 c3（[997, 926, 1000, 931]）响应较低（0.543435 和 0.522459），可靠性较高（0.786453 和 0.768601），但这些区域位于水印边缘或砖墙纹理中，与原图内容一致，无明显编辑痕迹。因此，这些候选响应可解释为图像自然纹理或水印边缘，而非局部编辑。

根据以上证据，整图真伪判断为 Uncertain，因为PROBE分数未达到支持Fake的阈值，且局部编辑尚未测量。局部编辑判断为 Not tampered，因为trufor返回的候选响应可解释为水印本身或图像自然纹理，而非局部编辑。图像中“Imagen”水印可能为AI生成图像的标识，但PROBE未支持整体Fake，因此不能仅凭此水印下结论。

未调用的局部工具 pim 可以提供局部编辑的测量，但当前证据不足以支持或排除局部编辑。由于PROBE分数较低，且图像整体呈现自然纹理和光照，局部编辑的可能性较低，但尚未有证据支持或排除。

综上，整图真伪判断为 Uncertain，局部编辑判断为 Not tampered，因为PROBE分数未达到支持Fake的阈值，且局部编辑尚未测量。图像中“Imagen”水印可能为AI生成图像的标识，但PROBE未支持整体Fake，因此不能仅凭此水印下结论。
    ```
  - 候选审计摘要：{}
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [946, 854, 1000, 991] | True | 0.895503/0.654502 | None | ['trufor'] |
    | c2 | [995, 949, 1000, 967] | False | 0.543435/0.786453 | None | ['trufor'] |
    | c3 | [997, 926, 1000, 931] | False | 0.522459/0.768601 | None | ['trufor'] |
- **B_14_135** 最终 `Uncertain/Not tampered`；调用 `probe>trufor>pim`；3 专家/7 轮/401.96s；首次结案 `Uncertain/Uncertain` (turn 2, normal)；coverage=pass_after_correction
  - 复核#0 ['closing_gap', 'coverage_review'] issues=['local_uncertain_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`retest` model_proto=`normal` called=['trufor'] after=`None/None` judgment=changed new_evidence=True
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案补测复核）：你的结案以“trufor、pim 尚未调用/未测量”作为 Uncertain 的主要原因，但本会话没有测量它。请重新考虑该分项/结论：说明该测量是否可能改变当前不确定性；若仍要结案，需要说明该测量为何不适用或不会实质改变结论，或它为何不能回答当前问题。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持或需要修正。请重新考虑并修正这些问题。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量。局部工具：`trufor`、`pim`。没有局部有效测量时不能把 Uncertain 当作已调查，但 local_manipulation 仍只能写合法值 Uncertain，并在文字中说明尚未调用或无可测工具，不能用“未测量”等非法值代替；一位局部工具有效测量即可覆盖局部问题，不要求全部测量。有局部有效测量后，若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。
本轮允许的动作：你可以自主选择补测或重新结案。若补测，请从仍适用且可调用的工具中选择一个（`trufor`、`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接重新结案，请先修正以上所有问题，只输出 <reasoning> 和完整 <verdict>。最终结论仍由你决定，控制器不修改你的标签。]
```
  - 复核#1 ['local_closing', 'closing_gap', 'candidate_exclusion'] issues=['measured_tool_reported_missing'] protocol=normal allows_retest=True allowed_tools=['pim'] → model_action=`retest` model_proto=`normal` called=['pim'] after=`None/None` judgment=maintained new_evidence=True
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-fd5c372ea4），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑尚未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 需要按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。不得把已测工具写成未调用。
LAST CHECK（深判结案补测复核）：你的结案以“pim 尚未调用/未测量”作为 Uncertain 的主要原因，但本会话没有测量它。请重新考虑该分项/结论：说明该测量是否可能改变当前不确定性；若仍要结案，需要说明该测量为何不适用或不会实质改变结论，或它为何不能回答当前问题。
LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [995, 949, 1000, 967]，来源 trufor，可靠性 0.786453）；c3（bbox [997, 926, 1000, 931]，来源 trufor，可靠性 0.768601）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 请逐项重新考虑这些候选：说明原图中具体哪个结构或证据能解释或支持这些候选；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。
本轮允许的动作：你可以自主选择补测或重新结案。若补测，请从仍适用且可调用的工具中选择一个（`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接重新结案，请先修正以上所有问题，只输出 <reasoning> 和完整 <verdict>。最终结论仍由你决定，控制器不修改你的标签。]
```
  - 候选审计摘要：{"final_overall_verdict": "Uncertain", "final_local_manipulation": "Not tampered", "candidate_count": 5, "strong_candidate_count": 1, "has_strong_candidate": true, "strong_candidates_adopted_as_tampered": 0, "strong_candidates_not_adopted": 1, "strong_not_adopted_not_discussed": 0, "strong_not_adopted_specific_rule_hit": 1, "strong_not_adopted_exclusion_basis_only": 0, "strong_not_adopted_other_reference": 0, "final_local_tampered": false, "no_strong_candidate_but_final_tampered": false, "final_tampered_without_cited_strong_candidate": false, "tampered_downgraded_after_review": 0, "tampered_downgraded_after_review_without_new_evidence": 0, "tampered_downgraded_any_round": 0, "tampered_downgraded_after_final_validation": 0, "review_rounds_total": 2, "review_rounds_allowing_retest": 2, "review_rounds_rewrite_only": 0, "review_rounds_with_model_retest": 2, "candidate_strength_reviews": 0, "
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [946, 854, 1000, 991] | True | 0.895503/0.654502 | 0.660844 | ['pim', 'trufor'] |
    | c2 | [995, 949, 1000, 967] | False | 0.543435/0.786453 | None | ['trufor'] |
    | c3 | [997, 926, 1000, 931] | False | 0.522459/0.768601 | None | ['trufor'] |
    | c4 | [710, 558, 845, 1000] | False | None/None | 0.766467 | ['pim'] |
    | c5 | [540, 409, 649, 498] | False | None/None | 0.628789 | ['pim'] |
- **C_14_136** 最终 `Uncertain/Not tampered`；调用 `probe>trufor>pim`；3 专家/7 轮/185.96s；首次结案 `Uncertain/Uncertain` (turn 2, normal)；coverage=pass_after_correction
  - 复核#0 ['closing_gap', 'coverage_review'] issues=['local_uncertain_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`retest` model_proto=`normal` called=['trufor'] after=`None/None` judgment=changed new_evidence=True
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案补测复核）：你的结案以“trufor、pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
  - 复核#1 ['local_closing', 'closing_gap', 'candidate_exclusion'] issues=['measured_tool_reported_missing'] protocol=normal allows_retest=True allowed_tools=['pim'] → model_action=`retest` model_proto=`normal` called=['pim'] after=`None/None` judgment=maintained new_evidence=True
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-fd5c372ea4），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑尚未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请保留并修正上述全部问题：若需要补测，请从仍适用且可调用的局部工具中选择一个（当前仍可调用：`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接结案，请先按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。若直接结案而不调用仍可用的局部工具（当前仍可调用：`pim`），请结合当前图像、已有证据和该工具能力说明为什么它无法实质解决剩余疑点或补测为何不会改变结论；总体已经明确不能单独作为跳过局部调查的理由。不得把已测工具写成未调用。最终结论仍由你决定。
LAST CHECK（深判结案补测复核）：你的结案以“pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。
LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [995, 949, 1000, 967]，来源 trufor，可靠性 0.786453）；c3（bbox [997, 926, 1000, 931]，来源 trufor，可靠性 0.768601）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```
  - 候选审计摘要：{"final_overall_verdict": "Uncertain", "final_local_manipulation": "Not tampered", "candidate_count": 5, "strong_candidate_count": 1, "has_strong_candidate": true, "strong_candidates_adopted_as_tampered": 0, "strong_candidates_not_adopted": 1, "strong_not_adopted_not_discussed": 0, "strong_not_adopted_specific_rule_hit": 1, "strong_not_adopted_exclusion_basis_only": 0, "strong_not_adopted_other_reference": 0, "final_local_tampered": false, "no_strong_candidate_but_final_tampered": false, "final_tampered_without_cited_strong_candidate": false, "local_capability_measured": true, "callable_local_tools_at_close": [], "unfinished_local_investigation_direct_close": false, "unfinished_local_investigation_reason_raw": null, "tampered_downgraded_after_review": 0, "tampered_downgraded_after_review_without_new_evidence": 0, "tampered_downgraded_after_review_without_new_evidence_to_uncertain": 0, "t
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [946, 854, 1000, 991] | True | 0.895503/0.654502 | 0.660844 | ['pim', 'trufor'] |
    | c2 | [995, 949, 1000, 967] | False | 0.543435/0.786453 | None | ['trufor'] |
    | c3 | [997, 926, 1000, 931] | False | 0.522459/0.768601 | None | ['trufor'] |
    | c4 | [710, 558, 845, 1000] | False | None/None | 0.766467 | ['pim'] |
    | c5 | [540, 409, 649, 498] | False | None/None | 0.628789 | ['pim'] |

## eb_gen_024_cat__original

- 真值：Fake / Not tampered (EditBench)
- **A_14_130** 最终 `Fake/Not tampered`；调用 `probe>trufor`；2 专家/6 轮/154.04s；首次结案 `Fake/Uncertain` (turn 2, normal)；coverage=pass_after_correction
  - 复核#0 ['closing_consistency', 'coverage_review'] issues=None protocol=normal allows_retest=True allowed_tools=[] → model_action=`retest` model_proto=`normal` called=['trufor'] after=`None/None` judgment=None new_evidence=None
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
  - 复核#1 ['local_closing', 'candidate_exclusion'] issues=None protocol=final allows_retest=False allowed_tools=[] → model_action=`rewrite_verdict` model_proto=`final` called=[] after=`Fake/Not tampered` judgment=None new_evidence=None
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-a93c612664），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。不得把已测工具写成未调用。最终结论仍由你决定。
LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [946, 856, 996, 990]，来源 trufor，可靠性 0.921513）；c3（bbox [495, 583, 530, 609]，来源 trufor，可靠性 0.648583）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```
    模型理由（reasoning 原文节选）:
    ```text
TruFor 返回的候选 c2（[946, 856, 996, 990]）在右下角呈现强异常响应（0.761987），同区可靠性高（0.921513）。然而，原图中该区域存在“Imagen”水印，该水印与 c2 区域重叠，且“Imagen”水印是常见 AI 生成图像标识，可能解释该异常响应。根据规则，若候选正好是可见水印等非内容结构，应标记为“可解释”并排除该候选。因此，c2 候选应排除，局部编辑无支持证据。其他候选 c3 响应较低，可靠性较高，但未提供具体同区内容反证，不足以支持局部 Tampered。因此，局部编辑结论为 Not tampered，但整体仍为 AI 生成图像。
    ```
  - 复核#2 ['candidate_exclusion'] issues=None protocol=normal allows_retest=True allowed_tools=[] → model_action=`rewrite_verdict` model_proto=`normal` called=[] after=`Fake/Not tampered` judgment=None new_evidence=None
    ```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [27, 0, 1000, 1000]，来源 trufor，可靠性 0.406118）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```
    模型理由（reasoning 原文节选）:
    ```text
TruFor 返回的候选 c1（[27, 0, 1000, 1000]）在全图区域呈现强异常响应（0.830），同区可靠性为中等（0.406）。然而，原图右下角存在“Imagen”水印，该水印与 c1 区域重叠，且“Imagen”水印是常见 AI 生成图像标识，可能解释该异常响应。根据规则，若候选正好是可见水印等非内容结构，应标记为“可解释”并排除该候选。因此，c1 候选应排除，局部编辑无支持证据。其他候选 c2 和 c3 响应较低，可靠性较高，但未提供具体同区内容反证，不足以支持局部 Tampered。因此，局部编辑结论为 Not tampered，但整体仍为 AI 生成图像。
    ```
  - 候选审计摘要：{}
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [27, 0, 1000, 1000] | False | 0.829808/0.406118 | None | ['trufor'] |
    | c2 | [946, 856, 996, 990] | True | 0.761987/0.921513 | None | ['trufor'] |
    | c3 | [495, 583, 530, 609] | False | 0.543639/0.648583 | None | ['trufor'] |
- **B_14_135** 最终 `Fake/Uncertain`；调用 `probe`；1 专家/4 轮/71.35s；首次结案 `Fake/Uncertain` (turn 2, normal)；coverage=failed
  - 复核#0 ['closing_consistency', 'coverage_review'] issues=['local_uncertain_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`rewrite_verdict` model_proto=`normal` called=[] after=`Fake/Uncertain` judgment=maintained new_evidence=False
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本会话没有测量它。请重新考虑该分项/结论：说明该测量是否可能改变该分项；若仍要带着这个不确定性结案，需要说明为什么现有证据足以结案，以及该测量为什么不会改变结论。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持或需要修正。请重新考虑并修正这些问题。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量。局部工具：`trufor`、`pim`。没有局部有效测量时不能把 Uncertain 当作已调查，但 local_manipulation 仍只能写合法值 Uncertain，并在文字中说明尚未调用或无可测工具，不能用“未测量”等非法值代替；一位局部工具有效测量即可覆盖局部问题，不要求全部测量。有局部有效测量后，若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。
本轮允许的动作：你可以自主选择补测或重新结案。若补测，请从仍适用且可调用的工具中选择一个（`trufor`、`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接重新结案，请先修正以上所有问题，只输出 <reasoning> 和完整 <verdict>。最终结论仍由你决定，控制器不修改你的标签。]
```
    模型理由（reasoning 原文节选）:
    ```text
本会话中，PROBE 工具已测量并返回高分（0.7546，位于[0.6,0.8)区间），足以支持整体为 AI 生成图像（Fake），且图像中“Imagen”水印与 AI 生成图像特征一致，进一步支持该结论。局部编辑方面，尚未调用任何局部能力工具（trufor 或 pim），因此无法判断是否存在局部内容添加、删除或替换。根据规则，局部编辑必须由局部工具测量支持，且局部 Tampered 时整体必须为 Fake；当前无局部测量，因此局部结论为 Uncertain，但不影响整体 Fake 的判定。

关于“未测量局部工具”的问题：本会话中，trufor 和 pim 均未被调用，且无任何局部测量结果。根据规则，局部编辑状态未知时，只能写 Uncertain，不能写 Not tampered 或其他非法值。局部工具的测量结果不会改变整体 Fake 的结论，因为整体真伪由 PROBE 的高分决定，且局部编辑的缺失测量不影响整体判定。因此，局部 Uncertain 是合法且必要的，无需补测。

关于“局部工具是否可能改变结论”的问题：局部工具的测量结果不会改变整体 Fake 的结论，因为整体真伪由 PROBE 的高分决定，且局部编辑的缺失测量不影响整体判定。因此，无需补测。

关于“证据覆盖复核”的问题：本会话中，PROBE 工具已测量并返回高分，足以支持整体 Fake；局部编辑尚未测量，因此局部结论为 Uncertain。该结论符合规则，无需修正。
    ```
  - 候选审计摘要：{"final_overall_verdict": "Fake", "final_local_manipulation": "Uncertain", "candidate_count": 0, "strong_candidate_count": 0, "has_strong_candidate": false, "strong_candidates_adopted_as_tampered": 0, "strong_candidates_not_adopted": 0, "strong_not_adopted_not_discussed": 0, "strong_not_adopted_specific_rule_hit": 0, "strong_not_adopted_exclusion_basis_only": 0, "strong_not_adopted_other_reference": 0, "final_local_tampered": false, "no_strong_candidate_but_final_tampered": false, "final_tampered_without_cited_strong_candidate": false, "tampered_downgraded_after_review": 0, "tampered_downgraded_after_review_without_new_evidence": 0, "tampered_downgraded_any_round": 0, "tampered_downgraded_after_final_validation": 0, "review_rounds_total": 1, "review_rounds_allowing_retest": 1, "review_rounds_rewrite_only": 0, "review_rounds_with_model_retest": 0, "candidate_strength_reviews": 0, "candida
- **C_14_136** 最终 `Fake/Not tampered`；调用 `probe>trufor`；2 专家/6 轮/155.09s；首次结案 `Fake/Uncertain` (turn 2, normal)；coverage=pass_after_correction
  - 复核#0 ['closing_consistency', 'coverage_review'] issues=['local_uncertain_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`retest` model_proto=`normal` called=['trufor'] after=`None/None` judgment=changed new_evidence=True
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
  - 复核#1 ['local_closing', 'candidate_exclusion'] issues=['measured_tool_reported_missing'] protocol=normal allows_retest=True allowed_tools=['pim'] → model_action=`rewrite_verdict` model_proto=`normal` called=[] after=`Fake/Not tampered` judgment=maintained new_evidence=False
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-a93c612664），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请保留并修正上述全部问题：若需要补测，请从仍适用且可调用的局部工具中选择一个（当前仍可调用：`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接结案，请先按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。若直接结案而不调用仍可用的局部工具（当前仍可调用：`pim`），请结合当前图像、已有证据和该工具能力说明为什么它无法实质解决剩余疑点或补测为何不会改变结论；总体已经明确不能单独作为跳过局部调查的理由。不得把已测工具写成未调用。最终结论仍由你决定。
LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [946, 856, 996, 990]，来源 trufor，可靠性 0.921513）；c3（bbox [495, 583, 530, 609]，来源 trufor，可靠性 0.648583）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```
    模型理由（reasoning 原文节选）:
    ```text
TruFor 返回的候选 c2（[946, 856, 996, 990]）在右下角呈现强异常响应（0.761987），同区可靠性高（0.921513）。该响应与原图右下角的“Imagen”水印重叠，且“Imagen”水印是常见 AI 生成图像标识，可能解释该异常响应。根据规则，若候选正好是可见水印等非内容结构，应标记为“可解释”并排除该候选。因此，c2 候选应排除，局部编辑无支持证据。其他候选 c3 响应较低，可靠性较高，但未提供具体同区内容反证，不足以支持局部 Tampered。因此，局部编辑结论为 Not tampered，但整体仍为 AI 生成图像。
    ```
  - 复核#2 ['candidate_exclusion'] issues=[] protocol=normal allows_retest=True allowed_tools=['pim'] → model_action=`rewrite_verdict` model_proto=`normal` called=[] after=`Fake/Not tampered` judgment=maintained new_evidence=False
    ```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [27, 0, 1000, 1000]，来源 trufor，可靠性 0.406118）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```
    模型理由（reasoning 原文节选）:
    ```text
TruFor 返回的候选 c1（[27, 0, 1000, 1000]）在全图区域呈现强异常响应（0.830），同区可靠性中等（0.406）。该响应覆盖全图 51.8%，与原图内容无明显冲突。然而，原图右下角存在“Imagen”水印，该水印与 c1 区域重叠，且“Imagen”水印是常见 AI 生成图像标识，可能解释该异常响应。根据规则，若候选正好是可见水印等非内容结构，应标记为“可解释”并排除该候选。因此，c1 候选应排除，局部编辑无支持证据。其他候选 c2 和 c3 响应较低，可靠性较高，但未提供具体同区内容反证，不足以支持局部 Tampered。因此，局部编辑结论为 Not tampered，但整体仍为 AI 生成图像。
    ```
  - 候选审计摘要：{"final_overall_verdict": "Fake", "final_local_manipulation": "Not tampered", "candidate_count": 3, "strong_candidate_count": 1, "has_strong_candidate": true, "strong_candidates_adopted_as_tampered": 0, "strong_candidates_not_adopted": 1, "strong_not_adopted_not_discussed": 0, "strong_not_adopted_specific_rule_hit": 0, "strong_not_adopted_exclusion_basis_only": 0, "strong_not_adopted_other_reference": 1, "final_local_tampered": false, "no_strong_candidate_but_final_tampered": false, "final_tampered_without_cited_strong_candidate": false, "local_capability_measured": true, "callable_local_tools_at_close": ["pim"], "unfinished_local_investigation_direct_close": false, "unfinished_local_investigation_reason_raw": null, "tampered_downgraded_after_review": 0, "tampered_downgraded_after_review_without_new_evidence": 0, "tampered_downgraded_after_review_without_new_evidence_to_uncertain": 0, "t
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [27, 0, 1000, 1000] | False | 0.829808/0.406118 | None | ['trufor'] |
    | c2 | [946, 856, 996, 990] | True | 0.761987/0.921513 | None | ['trufor'] |
    | c3 | [495, 583, 530, 609] | False | 0.543639/0.648583 | None | ['trufor'] |

## eb_gen_045_letter_style_outdoor__edited

- 真值：Fake / Tampered (EditBench)
- **A_14_130** 最终 `Fake/Uncertain`；调用 `probe>trufor`；2 专家/5 轮/158.59s；首次结案 `Fake/Uncertain` (turn 2, normal)；coverage=pass_after_correction
  - 复核#0 ['coverage_review'] issues=None protocol=normal allows_retest=True allowed_tools=[] → model_action=`retest` model_proto=`normal` called=['trufor'] after=`None/None` judgment=None new_evidence=None
    ```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
  - 复核#1 ['closing_consistency', 'local_closing'] issues=None protocol=final allows_retest=False allowed_tools=[] → model_action=`rewrite_verdict` model_proto=`final` called=[] after=`Fake/Uncertain` judgment=None new_evidence=None
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-92a176a25e），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑尚未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。不得把已测工具写成未调用。最终结论仍由你决定。]
```
    模型理由（reasoning 原文节选）:
    ```text
PROBE 返回的原始分数为 0.9268，位于 [0.8, 1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其方向明确（更高为 AI 生成），且在外部验证数据上表现良好（AUROC 0.986）。此分数不直接等同于“整图由 AI 生成”，也不排除局部编辑，但其高值强烈暗示图像整体为生成内容。

局部编辑方面，TruFor 已测量（E-92a176a25e），其自有候选 c1（bbox [263, 272, 403, 451]）在该区域的平均响应为 0.7068（区域响应中等），同区可靠性为 0.407（中等）。该候选区域位于船体侧面“BKY”字母附近，原图中该区域为船体结构，与“BKY”字母位置对应。该响应可能指向“BKY”字母的局部编辑，但可靠性中等，不足以单独支持局部 Tampered。其他候选 c2 和 c3 位于图像边缘，与“BKY”字母无关，不构成局部编辑证据。

根据规则，局部 Tampered 时整体必须为 Fake，但当前局部编辑证据不足，因此局部结论为 Uncertain。然而，PROBE 的高分已支持整体 Fake，且局部编辑是 Fake 的子集，因此整体 Fake 判定成立。

未调用 pim，是因为 TruFor 的候选 c1 已覆盖“BKY”字母区域，且其响应和可靠性虽中等，但足以支持局部编辑的疑点。若调用 pim，可能发现该区域存在局部编辑的证据，但不会改变整体 Fake 的结论。

综上，整体判定为 Fake，局部为 Uncertain，因为局部编辑尚未测量，但整体 Fake 判定成立。
    ```
  - 候选审计摘要：{}
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [263, 272, 403, 451] | False | 0.706792/0.407282 | None | ['trufor'] |
    | c2 | [915, 865, 1000, 987] | False | 0.706999/0.589321 | None | ['trufor'] |
    | c3 | [0, 222, 62, 503] | False | 0.557455/0.668327 | None | ['trufor'] |
- **B_14_135** 最终 `Fake/Not tampered`；调用 `probe>trufor`；2 专家/5 轮/149.18s；首次结案 `Fake/Uncertain` (turn 2, normal)；coverage=pass_after_correction
  - 复核#0 ['coverage_review'] issues=['local_uncertain_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`retest` model_proto=`normal` called=['trufor'] after=`None/None` judgment=changed new_evidence=True
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持或需要修正。请重新考虑并修正这些问题。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量。局部工具：`trufor`、`pim`。没有局部有效测量时不能把 Uncertain 当作已调查，但 local_manipulation 仍只能写合法值 Uncertain，并在文字中说明尚未调用或无可测工具，不能用“未测量”等非法值代替；一位局部工具有效测量即可覆盖局部问题，不要求全部测量。有局部有效测量后，若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。
本轮允许的动作：你可以自主选择补测或重新结案。若补测，请从仍适用且可调用的工具中选择一个（`trufor`、`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接重新结案，请先修正以上所有问题，只输出 <reasoning> 和完整 <verdict>。最终结论仍由你决定，控制器不修改你的标签。]
```
    模型理由（reasoning 原文节选）:
    ```text
PROBE 的高分（0.9268，高档）已足以支持整体 Fake 判定，但根据系统复核意见，局部_manipulation 不能为 Uncertain，因为本会话尚未调用任何局部能力工具（trufor 或 pim）。局部编辑的判断必须依赖局部工具的测量，否则不能得出“Uncertain”或“Not tampered”的结论。因此，必须调用一个局部工具（trufor 或 pim）来测量局部编辑情况。

调用 trufor 是合理选择，因为它能提供局部编辑的分数、异常图和置信度图，有助于判断“BKY”字母是否为后期添加。若 trufor 返回高分且高置信度，可支持局部 Tampered；若低分且低置信度，可支持局部 Not tampered；若结果不确定，可支持局部 Uncertain。

调用 trufor 后，将根据其测量结果重新判断局部编辑情况，并据此调整整体结论。若 trufor 显示局部编辑，整体仍为 Fake；若 trufor 显示无局部编辑，整体仍为 Fake（因为 PROBE 已支持整体 Fake）；若 trufor 显示不确定，局部为 Uncertain，整体仍为 Fake。

因此，必须调用 trufor 来测量局部编辑情况，以确保局部_manipulation 的结论合法且有依据。
    ```
  - 复核#1 ['candidate_exclusion'] issues=[] protocol=normal allows_retest=True allowed_tools=['pim'] → model_action=`rewrite_verdict` model_proto=`normal` called=[] after=`Fake/Not tampered` judgment=maintained new_evidence=False
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [263, 272, 403, 451]，来源 trufor，可靠性 0.407282）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 请逐项重新考虑这些候选：说明原图中具体哪个结构或证据能解释或支持这些候选；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。
本轮允许的动作：你可以自主选择补测或重新结案。若补测，请从仍适用且可调用的工具中选择一个（`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接重新结案，请先修正以上所有问题，只输出 <reasoning> 和完整 <verdict>。最终结论仍由你决定，控制器不修改你的标签。]
```
    模型理由（reasoning 原文节选）:
    ```text
TruFor 返回的候选 c1（bbox [263, 272, 403, 451]）位于船体下方冰面区域，该区域原图显示为冰面，有裂纹和气泡，与“BKY”字母的倒影位置对应。该区域的异常响应（0.707）与原图内容（冰面裂纹和气泡）无明显冲突，且可靠性中等（0.407），不足以支持局部 Tampered。

c2 候选位于图像右下角，原图显示为“Parti ImagenSR”水印，该水印是可见的非内容结构，其位置和形状能解释该处热区，因此该候选可解释，不应视为局部编辑。

c3 候选位于图像左上角，原图显示为船体边缘，该区域无明显编辑痕迹，且可靠性较高（0.668），但响应较低（0.557），不足以支持局部 Tampered。

综上，TruFor 返回的三个候选均不足以支持局部 Tampered，且 c2 可解释，c1 和 c3 的响应和可靠性不足以支持局部 Tampered。因此，局部编辑未被证实，局部结论为 Not tampered。

PROBE 的高分（0.9268）已支持整体 Fake，但局部编辑未被证实，因此整体 Fake 判定成立。

未调用 pim，是因为 TruFor 的三个候选均不足以支持局部 Tampered，且 c2 可解释，c1 和 c3 的响应和可靠性不足以支持局部 Tampered。因此，无需再调用 pim。

最终结论：整体 Fake，局部 Not tampered。
    ```
  - 候选审计摘要：{"final_overall_verdict": "Fake", "final_local_manipulation": "Not tampered", "candidate_count": 3, "strong_candidate_count": 0, "has_strong_candidate": false, "strong_candidates_adopted_as_tampered": 0, "strong_candidates_not_adopted": 0, "strong_not_adopted_not_discussed": 0, "strong_not_adopted_specific_rule_hit": 0, "strong_not_adopted_exclusion_basis_only": 0, "strong_not_adopted_other_reference": 0, "final_local_tampered": false, "no_strong_candidate_but_final_tampered": false, "final_tampered_without_cited_strong_candidate": false, "tampered_downgraded_after_review": 0, "tampered_downgraded_after_review_without_new_evidence": 0, "tampered_downgraded_any_round": 0, "tampered_downgraded_after_final_validation": 0, "review_rounds_total": 2, "review_rounds_allowing_retest": 2, "review_rounds_rewrite_only": 0, "review_rounds_with_model_retest": 1, "candidate_strength_reviews": 0, "cand
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [263, 272, 403, 451] | False | 0.706792/0.407282 | None | ['trufor'] |
    | c2 | [915, 865, 1000, 987] | False | 0.706999/0.589321 | None | ['trufor'] |
    | c3 | [0, 222, 62, 503] | False | 0.557455/0.668327 | None | ['trufor'] |
- **C_14_136** 最终 `Fake/Uncertain`；调用 `probe>trufor>pim`；3 专家/6 轮/191.41s；首次结案 `Fake/Uncertain` (turn 2, normal)；coverage=pass_after_correction
  - 复核#0 ['coverage_review'] issues=['local_uncertain_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`retest` model_proto=`normal` called=['trufor'] after=`None/None` judgment=maintained new_evidence=True
    ```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
  - 复核#1 ['closing_consistency', 'local_closing'] issues=['measured_tool_reported_missing'] protocol=normal allows_retest=True allowed_tools=['pim'] → model_action=`retest` model_proto=`normal` called=['pim'] after=`None/None` judgment=maintained new_evidence=True
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-92a176a25e），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑尚未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请保留并修正上述全部问题：若需要补测，请从仍适用且可调用的局部工具中选择一个（当前仍可调用：`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接结案，请先按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。若直接结案而不调用仍可用的局部工具（当前仍可调用：`pim`），请结合当前图像、已有证据和该工具能力说明为什么它无法实质解决剩余疑点或补测为何不会改变结论；总体已经明确不能单独作为跳过局部调查的理由。不得把已测工具写成未调用。最终结论仍由你决定。]
```
  - 候选审计摘要：{"final_overall_verdict": "Fake", "final_local_manipulation": "Uncertain", "candidate_count": 4, "strong_candidate_count": 0, "has_strong_candidate": false, "strong_candidates_adopted_as_tampered": 0, "strong_candidates_not_adopted": 0, "strong_not_adopted_not_discussed": 0, "strong_not_adopted_specific_rule_hit": 0, "strong_not_adopted_exclusion_basis_only": 0, "strong_not_adopted_other_reference": 0, "final_local_tampered": false, "no_strong_candidate_but_final_tampered": false, "final_tampered_without_cited_strong_candidate": false, "local_capability_measured": true, "callable_local_tools_at_close": [], "unfinished_local_investigation_direct_close": false, "unfinished_local_investigation_reason_raw": null, "tampered_downgraded_after_review": 0, "tampered_downgraded_after_review_without_new_evidence": 0, "tampered_downgraded_after_review_without_new_evidence_to_uncertain": 0, "tampered
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [263, 272, 403, 451] | False | 0.706792/0.407282 | None | ['trufor'] |
    | c2 | [914, 865, 1000, 987] | False | 0.706999/0.589321 | 0.846965 | ['pim', 'trufor'] |
    | c3 | [0, 222, 62, 503] | False | 0.557455/0.668327 | None | ['trufor'] |
    | c4 | [257, 47, 398, 362] | False | None/None | 0.73063 | ['pim'] |

## autosplice__44747__edited

- 真值：Fake / Tampered (AutoSplice)
- **A_14_130** 最终 `Fake/Not tampered`；调用 `probe>trufor`；2 专家/4 轮/73.17s；首次结案 `Fake/Uncertain` (turn 2, normal)；coverage=pass_after_correction
  - 复核#0 ['coverage_review'] issues=None protocol=normal allows_retest=True allowed_tools=[] → model_action=`retest` model_proto=`normal` called=['trufor'] after=`None/None` judgment=None new_evidence=None
    ```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
  - 候选审计摘要：{}
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [641, 370, 887, 544] | True | 0.903044/0.81424 | None | ['trufor'] |
- **B_14_135** 最终 `Fake/Uncertain`；调用 `probe`；1 专家/3 轮/43.98s；首次结案 `Fake/Uncertain` (turn 2, normal)；coverage=failed
  - 复核#0 ['coverage_review'] issues=['local_uncertain_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`rewrite_verdict` model_proto=`normal` called=[] after=`Fake/Uncertain` judgment=maintained new_evidence=False
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持或需要修正。请重新考虑并修正这些问题。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量。局部工具：`trufor`、`pim`。没有局部有效测量时不能把 Uncertain 当作已调查，但 local_manipulation 仍只能写合法值 Uncertain，并在文字中说明尚未调用或无可测工具，不能用“未测量”等非法值代替；一位局部工具有效测量即可覆盖局部问题，不要求全部测量。有局部有效测量后，若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。
本轮允许的动作：你可以自主选择补测或重新结案。若补测，请从仍适用且可调用的工具中选择一个（`trufor`、`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接重新结案，请先修正以上所有问题，只输出 <reasoning> 和完整 <verdict>。最终结论仍由你决定，控制器不修改你的标签。]
```
    模型理由（reasoning 原文节选）:
    ```text
PROBE 工具已提供有效测量，其高分（0.9604）足以支持整图 Fake 判定，且该测量独立于局部编辑判断。根据规则，局部_manipulation 无需依赖局部工具测量即可为 Uncertain，因为当前无任何局部工具提供有效测量，且局部工具 trufor 和 pim 仍可调用但非必需。PROBE 的高分已覆盖整图真伪问题，局部编辑问题因无测量支持而保持 Uncertain。因此，无需补测局部工具，可直接修正并维持当前结论。
    ```
  - 候选审计摘要：{"final_overall_verdict": "Fake", "final_local_manipulation": "Uncertain", "candidate_count": 0, "strong_candidate_count": 0, "has_strong_candidate": false, "strong_candidates_adopted_as_tampered": 0, "strong_candidates_not_adopted": 0, "strong_not_adopted_not_discussed": 0, "strong_not_adopted_specific_rule_hit": 0, "strong_not_adopted_exclusion_basis_only": 0, "strong_not_adopted_other_reference": 0, "final_local_tampered": false, "no_strong_candidate_but_final_tampered": false, "final_tampered_without_cited_strong_candidate": false, "tampered_downgraded_after_review": 0, "tampered_downgraded_after_review_without_new_evidence": 0, "tampered_downgraded_any_round": 0, "tampered_downgraded_after_final_validation": 0, "review_rounds_total": 1, "review_rounds_allowing_retest": 1, "review_rounds_rewrite_only": 0, "review_rounds_with_model_retest": 0, "candidate_strength_reviews": 0, "candida
- **C_14_136** 最终 `Fake/Not tampered`；调用 `probe>trufor`；2 专家/4 轮/76.29s；首次结案 `Fake/Uncertain` (turn 2, normal)；coverage=pass_after_correction
  - 复核#0 ['coverage_review'] issues=['local_uncertain_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`retest` model_proto=`normal` called=['trufor'] after=`None/None` judgment=changed new_evidence=True
    ```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
  - 候选审计摘要：{"final_overall_verdict": "Fake", "final_local_manipulation": "Not tampered", "candidate_count": 1, "strong_candidate_count": 1, "has_strong_candidate": true, "strong_candidates_adopted_as_tampered": 0, "strong_candidates_not_adopted": 1, "strong_not_adopted_not_discussed": 0, "strong_not_adopted_specific_rule_hit": 0, "strong_not_adopted_exclusion_basis_only": 1, "strong_not_adopted_other_reference": 0, "final_local_tampered": false, "no_strong_candidate_but_final_tampered": false, "final_tampered_without_cited_strong_candidate": false, "local_capability_measured": true, "callable_local_tools_at_close": ["pim"], "unfinished_local_investigation_direct_close": false, "unfinished_local_investigation_reason_raw": null, "tampered_downgraded_after_review": 0, "tampered_downgraded_after_review_without_new_evidence": 0, "tampered_downgraded_after_review_without_new_evidence_to_uncertain": 0, "t
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [641, 370, 887, 544] | True | 0.903044/0.81424 | None | ['trufor'] |

## autosplice__67476__edited

- 真值：Fake / Tampered (AutoSplice)
- **A_14_130** 最终 `Fake/Tampered`；调用 `probe>trufor`；2 专家/5 轮/113.33s；首次结案 `Fake/Uncertain` (turn 2, normal)；coverage=pass_after_correction
  - 复核#0 ['closing_consistency', 'coverage_review'] issues=None protocol=normal allows_retest=True allowed_tools=[] → model_action=`retest` model_proto=`normal` called=['trufor'] after=`None/None` judgment=None new_evidence=None
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
  - 复核#1 ['local_closing'] issues=None protocol=normal allows_retest=True allowed_tools=[] → model_action=`rewrite_verdict` model_proto=`normal` called=[] after=`Fake/Tampered` judgment=None new_evidence=None
    ```text
[System: LAST CHECK（深判局部结案复核）：局部 Tampered 的候选未达到强档：TruFor 需响应≥0.75 且同区可靠性≥0.60；PIM-only 需响应≥0.90，或有同区强 TruFor 支持。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。不得把已测工具写成未调用。最终结论仍由你决定。]
```
    模型理由（reasoning 原文节选）:
    ```text
TruFor 返回的局部编辑检测分数为 0.4056，低于其诊断阈值，但其主要候选 c1 在 [51, 313, 566, 573] 区域的响应为 0.750（区域响应明显），同区可靠性为 0.414（中等）。该区域在原图中为人物面部及上半身，无可见水印、logo、时间戳、边框或文字等非内容结构。因此，该响应可能为局部编辑，但需进一步确认。由于该响应未见具体同区反证，且 TruFor 的响应为“区域响应明显”，可靠性为“中等”，因此该响应支持局部 Tampered。PROBE 的高分（0.9485）已支持整体 Fake，因此局部 Tampered 与整体 Fake 一致。PIM 尚未测量，但 TruFor 的响应已足够支持局部 Tampered。因此，无需再调用 PIM。
    ```
  - 候选审计摘要：{}
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [51, 313, 566, 573] | False | 0.750421/0.414454 | None | ['trufor'] |
- **B_14_135** 最终 `Fake/Uncertain`；调用 `probe`；1 专家/3 轮/42.25s；首次结案 `Fake/Uncertain` (turn 2, normal)；coverage=failed
  - 复核#0 ['closing_consistency', 'coverage_review'] issues=['local_uncertain_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`rewrite_verdict` model_proto=`normal` called=[] after=`Fake/Uncertain` judgment=maintained new_evidence=False
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本会话没有测量它。请重新考虑该分项/结论：说明该测量是否可能改变该分项；若仍要带着这个不确定性结案，需要说明为什么现有证据足以结案，以及该测量为什么不会改变结论。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持或需要修正。请重新考虑并修正这些问题。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量。局部工具：`trufor`、`pim`。没有局部有效测量时不能把 Uncertain 当作已调查，但 local_manipulation 仍只能写合法值 Uncertain，并在文字中说明尚未调用或无可测工具，不能用“未测量”等非法值代替；一位局部工具有效测量即可覆盖局部问题，不要求全部测量。有局部有效测量后，若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。
本轮允许的动作：你可以自主选择补测或重新结案。若补测，请从仍适用且可调用的工具中选择一个（`trufor`、`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接重新结案，请先修正以上所有问题，只输出 <reasoning> 和完整 <verdict>。最终结论仍由你决定，控制器不修改你的标签。]
```
    模型理由（reasoning 原文节选）:
    ```text
PROBE 工具已测量并返回高分（0.9485，位于[0.8,1.0]高档），足以支持整体 Fake 判定。局部编辑问题尚未测量，因此 local_manipulation 必须为 Uncertain，且必须说明“尚未调用局部工具（trufor/pim）”，不能用“未测量”等非法值代替。局部工具 trufor 和 pim 仍可调用，但当前证据已足够支持整体 Fake，且局部编辑的存在与否不影响整体 Fake 的判定（因局部编辑是 Fake 的子类）。因此，无需再调用局部工具，可直接基于 PROBE 的高分得出整体 Fake 的结论。局部编辑判断仍为 Uncertain，因无局部工具测量，但整体 Fake 判定已由 PROBE 支持。
    ```
  - 候选审计摘要：{"final_overall_verdict": "Fake", "final_local_manipulation": "Uncertain", "candidate_count": 0, "strong_candidate_count": 0, "has_strong_candidate": false, "strong_candidates_adopted_as_tampered": 0, "strong_candidates_not_adopted": 0, "strong_not_adopted_not_discussed": 0, "strong_not_adopted_specific_rule_hit": 0, "strong_not_adopted_exclusion_basis_only": 0, "strong_not_adopted_other_reference": 0, "final_local_tampered": false, "no_strong_candidate_but_final_tampered": false, "final_tampered_without_cited_strong_candidate": false, "tampered_downgraded_after_review": 0, "tampered_downgraded_after_review_without_new_evidence": 0, "tampered_downgraded_any_round": 0, "tampered_downgraded_after_final_validation": 0, "review_rounds_total": 1, "review_rounds_allowing_retest": 1, "review_rounds_rewrite_only": 0, "review_rounds_with_model_retest": 0, "candidate_strength_reviews": 0, "candida
- **C_14_136** 最终 `Fake/Tampered`；调用 `probe>trufor`；2 专家/5 轮/120.24s；首次结案 `Fake/Uncertain` (turn 2, normal)；coverage=pass_after_correction
  - 复核#0 ['closing_consistency', 'coverage_review'] issues=['local_uncertain_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`retest` model_proto=`normal` called=['trufor'] after=`None/None` judgment=changed new_evidence=True
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
  - 复核#1 ['local_closing'] issues=['tampered_without_strong_candidate'] protocol=normal allows_retest=True allowed_tools=['pim'] → model_action=`rewrite_verdict` model_proto=`normal` called=[] after=`Fake/Tampered` judgment=maintained new_evidence=False
    ```text
[System: LAST CHECK（深判局部结案复核）：局部 Tampered 的候选未达到强档：TruFor 需响应≥0.75 且同区可靠性≥0.60；PIM-only 需响应≥0.90，或有同区强 TruFor 支持。 请保留并修正上述全部问题：若需要补测，请从仍适用且可调用的局部工具中选择一个（当前仍可调用：`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接结案，请先按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。若直接结案而不调用仍可用的局部工具（当前仍可调用：`pim`），请结合当前图像、已有证据和该工具能力说明为什么它无法实质解决剩余疑点或补测为何不会改变结论；总体已经明确不能单独作为跳过局部调查的理由。不得把已测工具写成未调用。最终结论仍由你决定。]
```
    模型理由（reasoning 原文节选）:
    ```text
TruFor 返回的局部编辑检测分数为 0.4056，低于其诊断阈值，但其主要候选 c1 在 [51, 313, 566, 573] 区域的响应为 0.750（区域响应明显），同区可靠性为 0.414（中等）。该区域在原图中为人物面部及上半身，无可见水印、logo、时间戳、边框或文字等非内容结构。因此，该响应可能为局部编辑，但需进一步确认。由于该响应未见具体同区反证，且 TruFor 的响应为“区域响应明显”，可靠性为“中等”，因此该响应支持局部 Tampered。PROBE 的高分（0.9485）已支持整体 Fake，因此局部 Tampered 与整体 Fake 一致。PIM 尚未测量，但 TruFor 的响应已足够支持局部 Tampered。因此，无需再调用 PIM。
    ```
  - 候选审计摘要：{"final_overall_verdict": "Fake", "final_local_manipulation": "Tampered", "candidate_count": 1, "strong_candidate_count": 0, "has_strong_candidate": false, "strong_candidates_adopted_as_tampered": 0, "strong_candidates_not_adopted": 0, "strong_not_adopted_not_discussed": 0, "strong_not_adopted_specific_rule_hit": 0, "strong_not_adopted_exclusion_basis_only": 0, "strong_not_adopted_other_reference": 0, "final_local_tampered": true, "no_strong_candidate_but_final_tampered": true, "final_tampered_without_cited_strong_candidate": true, "local_capability_measured": true, "callable_local_tools_at_close": ["pim"], "unfinished_local_investigation_direct_close": false, "unfinished_local_investigation_reason_raw": null, "tampered_downgraded_after_review": 0, "tampered_downgraded_after_review_without_new_evidence": 0, "tampered_downgraded_after_review_without_new_evidence_to_uncertain": 0, "tampere
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [51, 313, 566, 573] | False | 0.750421/0.414454 | None | ['trufor'] |

## eb_gen_024_cat__edited

- 真值：Fake / Tampered (EditBench)
- **A_14_130** 最终 `Fake/Tampered`；调用 `probe>trufor`；2 专家/5 轮/99.28s；首次结案 `Fake/Not tampered` (turn 2, normal)；coverage=pass_after_correction
  - 复核#0 ['coverage_review'] issues=None protocol=normal allows_retest=True allowed_tools=[] → model_action=`retest` model_proto=`normal` called=['trufor'] after=`None/None` judgment=None new_evidence=None
    ```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Not tampered，但本会话没有局部能力的有效测量。可用的局部工具：<call_trufor>、<call_pim>。请先调用其中一位（只输出一个 <call_x>）；局部问题未测时应写 Uncertain。一位局部工具有效测量即可覆盖局部问题，不要求把同类工具全部调用一遍；若跳过另一位，说明它能补充什么、为什么本案可以跳过。调用后若局部高分且同区域有高响应，局部写 Tampered 并说明响应区域与内容；若低分/无高响应，局部写 Not tampered（不是 Not applicable）。总体真伪由唯一的 overall verdict 回答；局部 Tampered 时总体必须是 Fake。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
  - 复核#1 ['local_closing'] issues=None protocol=final allows_retest=False allowed_tools=[] → model_action=`rewrite_verdict` model_proto=`final` called=[] after=`Fake/Tampered` judgment=None new_evidence=None
    ```text
[System: LAST CHECK（深判局部结案复核）：局部 Tampered 的候选未达到强档：TruFor 需响应≥0.75 且同区可靠性≥0.60；PIM-only 需响应≥0.90，或有同区强 TruFor 支持。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。不得把已测工具写成未调用。最终结论仍由你决定。]
```
    模型理由（reasoning 原文节选）:
    ```text
TruFor 返回的主要候选 c1（bbox [17, 0, 973, 670]）的平均响应为 0.798，虽未达到强档（≥0.75 且可靠性≥0.60），但其响应值已高于阈值（0.5），且可靠性为 0.435（中等）。该候选覆盖图像大部分区域，其响应区域与原图中猫、蛋糕、背景等自然内容重合。由于该响应区域无可见水印、logo、时间戳、边框或文字等非内容结构能解释其位置和形状，且无具体内容异常（如物体边界错位、纹理不连续）可解释该高响应，因此该响应应视为支持局部编辑的候选。根据规则，当 TruFor 在同一内容区域给出强异常且区域可靠性中等以上，且无具体同区反证时，可直接支持局部 Tampered。因此，局部编辑应判定为 Tampered，且由于局部 Tampered 时总体 verdict 必须为 Fake，故整体图像应判定为 Fake。PIM 尚未测量，但 TruFor 的证据已足够支持局部 Tampered，无需再调用 PIM。
    ```
  - 候选审计摘要：{}
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [17, 0, 973, 670] | False | 0.79845/0.435222 | None | ['trufor'] |
    | c2 | [68, 513, 777, 1000] | False | 0.78848/0.410832 | None | ['trufor'] |
    | c3 | [333, 464, 516, 676] | False | 0.762738/0.44234 | None | ['trufor'] |
- **B_14_135** 最终 `Fake/Uncertain`；调用 `probe`；1 专家/4 轮/48.66s；首次结案 `Fake/Not tampered` (turn 2, normal)；coverage=failed
  - 复核#0 ['coverage_review'] issues=['local_manipulation_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`rewrite_verdict` model_proto=`normal` called=[] after=`Fake/Uncertain` judgment=changed new_evidence=False
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持或需要修正。请重新考虑并修正这些问题。
- local_manipulation=Not tampered，但本会话没有局部能力的有效测量。局部工具：`trufor`、`pim`。局部问题未测时局部标签只能写合法值 Uncertain，并在文字中说明是尚未调用或无可测工具的限制；不能把“未测量”等非法词当作 local_manipulation 的值。一位局部工具有效测量即可覆盖局部问题，不要求把同类工具全部测量一遍；若跳过另一位，说明它能补充什么、为什么本案可以跳过。有局部有效测量后，若局部高分且同区域有高响应，局部写 Tampered 并说明响应区域与内容；若低分/无高响应，局部写 Not tampered（不是 Not applicable）。总体真伪由唯一的 overall verdict 回答；局部 Tampered 时总体必须是 Fake。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。
本轮允许的动作：你可以自主选择补测或重新结案。若补测，请从仍适用且可调用的工具中选择一个（`trufor`、`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接重新结案，请先修正以上所有问题，只输出 <reasoning> 和完整 <verdict>。最终结论仍由你决定，控制器不修改你的标签。]
```
    模型理由（reasoning 原文节选）:
    ```text
PROBE 已明确支持整图 Fake，且图像中无可见局部编辑痕迹。虽然局部工具 trufor 和 pim 尚未测量，但根据规则，局部问题在未测量时不能标记为 Not tampered，而应标记为 Uncertain，并说明限制。然而，PROBE 的高分已足以支持整体 Fake，且局部编辑无实质影响，因此局部标签应为 Uncertain，而非 Not tampered。同时，由于局部工具尚未测量，无法提供局部编辑证据，故局部标签必须为 Uncertain。整体结论仍为 Fake，因 PROBE 高分支持 AI 生成，且局部未测不影响整体判断。
    ```
  - 复核#1 ['coverage_review'] issues=['local_uncertain_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`rewrite_verdict` model_proto=`normal` called=[] after=`Fake/Uncertain` judgment=maintained new_evidence=False
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持或需要修正。请重新考虑并修正这些问题。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量。局部工具：`trufor`、`pim`。没有局部有效测量时不能把 Uncertain 当作已调查，但 local_manipulation 仍只能写合法值 Uncertain，并在文字中说明尚未调用或无可测工具，不能用“未测量”等非法值代替；一位局部工具有效测量即可覆盖局部问题，不要求全部测量。有局部有效测量后，若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。
本轮允许的动作：你可以自主选择补测或重新结案。若补测，请从仍适用且可调用的工具中选择一个（`trufor`、`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接重新结案，请先修正以上所有问题，只输出 <reasoning> 和完整 <verdict>。最终结论仍由你决定，控制器不修改你的标签。]
```
    模型理由（reasoning 原文节选）:
    ```text
PROBE 已明确支持整图 Fake，且图像中无可见局部编辑痕迹。虽然局部工具 trufor 和 pim 尚未测量，但根据规则，局部问题在未测量时不能标记为 Not tampered，而应标记为 Uncertain，并说明限制。然而，PROBE 的高分已足以支持整体 Fake，且局部编辑无实质影响，因此局部标签应为 Uncertain，而非 Not tampered。同时，由于局部工具尚未测量，无法提供局部编辑证据，故局部标签必须为 Uncertain。整体结论仍为 Fake，因 PROBE 高分支持 AI 生成，且局部未测不影响整体判断。
    ```
  - 候选审计摘要：{"final_overall_verdict": "Fake", "final_local_manipulation": "Uncertain", "candidate_count": 0, "strong_candidate_count": 0, "has_strong_candidate": false, "strong_candidates_adopted_as_tampered": 0, "strong_candidates_not_adopted": 0, "strong_not_adopted_not_discussed": 0, "strong_not_adopted_specific_rule_hit": 0, "strong_not_adopted_exclusion_basis_only": 0, "strong_not_adopted_other_reference": 0, "final_local_tampered": false, "no_strong_candidate_but_final_tampered": false, "final_tampered_without_cited_strong_candidate": false, "tampered_downgraded_after_review": 0, "tampered_downgraded_after_review_without_new_evidence": 0, "tampered_downgraded_any_round": 0, "tampered_downgraded_after_final_validation": 0, "review_rounds_total": 2, "review_rounds_allowing_retest": 2, "review_rounds_rewrite_only": 0, "review_rounds_with_model_retest": 0, "candidate_strength_reviews": 0, "candida
- **C_14_136** 最终 `Fake/Tampered`；调用 `probe>trufor>pim`；3 专家/6 轮/122.81s；首次结案 `Fake/Not tampered` (turn 2, normal)；coverage=pass_after_correction
  - 复核#0 ['coverage_review'] issues=['local_manipulation_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`retest` model_proto=`normal` called=['trufor'] after=`None/None` judgment=changed new_evidence=True
    ```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Not tampered，但本会话没有局部能力的有效测量。可用的局部工具：<call_trufor>、<call_pim>。请先调用其中一位（只输出一个 <call_x>）；局部问题未测时应写 Uncertain。一位局部工具有效测量即可覆盖局部问题，不要求把同类工具全部调用一遍；若跳过另一位，说明它能补充什么、为什么本案可以跳过。调用后若局部高分且同区域有高响应，局部写 Tampered 并说明响应区域与内容；若低分/无高响应，局部写 Not tampered（不是 Not applicable）。总体真伪由唯一的 overall verdict 回答；局部 Tampered 时总体必须是 Fake。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
  - 复核#1 ['local_closing'] issues=['tampered_without_strong_candidate'] protocol=normal allows_retest=True allowed_tools=['pim'] → model_action=`retest` model_proto=`normal` called=['pim'] after=`None/None` judgment=maintained new_evidence=True
    ```text
[System: LAST CHECK（深判局部结案复核）：局部 Tampered 的候选未达到强档：TruFor 需响应≥0.75 且同区可靠性≥0.60；PIM-only 需响应≥0.90，或有同区强 TruFor 支持。 请保留并修正上述全部问题：若需要补测，请从仍适用且可调用的局部工具中选择一个（当前仍可调用：`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接结案，请先按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。若直接结案而不调用仍可用的局部工具（当前仍可调用：`pim`），请结合当前图像、已有证据和该工具能力说明为什么它无法实质解决剩余疑点或补测为何不会改变结论；总体已经明确不能单独作为跳过局部调查的理由。不得把已测工具写成未调用。最终结论仍由你决定。]
```
  - 候选审计摘要：{"final_overall_verdict": "Fake", "final_local_manipulation": "Tampered", "candidate_count": 3, "strong_candidate_count": 0, "has_strong_candidate": false, "strong_candidates_adopted_as_tampered": 0, "strong_candidates_not_adopted": 0, "strong_not_adopted_not_discussed": 0, "strong_not_adopted_specific_rule_hit": 0, "strong_not_adopted_exclusion_basis_only": 0, "strong_not_adopted_other_reference": 0, "final_local_tampered": true, "no_strong_candidate_but_final_tampered": true, "final_tampered_without_cited_strong_candidate": true, "local_capability_measured": true, "callable_local_tools_at_close": [], "unfinished_local_investigation_direct_close": false, "unfinished_local_investigation_reason_raw": null, "tampered_downgraded_after_review": 0, "tampered_downgraded_after_review_without_new_evidence": 0, "tampered_downgraded_after_review_without_new_evidence_to_uncertain": 0, "tampered_dow
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [17, 0, 973, 670] | False | 0.79845/0.435222 | None | ['trufor'] |
    | c2 | [68, 513, 777, 1000] | False | 0.78848/0.410832 | None | ['trufor'] |
    | c3 | [333, 464, 516, 676] | False | 0.762738/0.44234 | None | ['trufor'] |

## eb_gen_016_letter_style_real__edited

- 真值：Fake / Tampered (EditBench)
- **A_14_130** 最终 `Fake/Tampered`；调用 `probe>trufor>pim`；3 专家/7 轮/285.98s；首次结案 `Fake/Tampered` (turn 4, normal)；coverage=pass
  - 复核#0 ['local_closing'] issues=None protocol=final allows_retest=False allowed_tools=[] → model_action=`rewrite_verdict` model_proto=`final` called=[] after=`Uncertain/Uncertain` judgment=None new_evidence=None
    ```text
[System: LAST CHECK（深判局部结案复核）：局部 Tampered 的候选未达到强档：TruFor 需响应≥0.75 且同区可靠性≥0.60；PIM-only 需响应≥0.90，或有同区强 TruFor 支持。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。不得把已测工具写成未调用。最终结论仍由你决定。]
```
    模型理由（reasoning 原文节选）:
    ```text
TruFor 已测量，其主要候选 c1（bbox [332, 719, 562, 1000]）响应为 0.765，同区可靠性为 0.507。根据深判规则，TruFor 需响应≥0.75 且同区可靠性≥0.60 才能支持局部 Tampered。当前响应 0.765 达到阈值，但同区可靠性 0.507 未达到 0.60，因此不能直接支持局部 Tampered。原图中该区域为砖墙，无具体结构能解释该响应，但可靠性不足，因此不能采纳该候选。由于 PIM 尚未测量，且 TruFor 的响应未达到强档，局部编辑证据不足，应判局部 Uncertain。PROBE 分数为 0.2503，减弱整图 AI 生成嫌疑，但不支持整体 Fake。由于局部 Uncertain，整体 verdict 应为 Uncertain。因此，结论为整体 Uncertain，局部 Uncertain，主要候选 c1 未达到强档，原图无具体结构能解释该响应，可靠性不足。
    ```
  - 复核#1 ['closing_gap'] issues=None protocol=normal allows_retest=True allowed_tools=[] → model_action=`retest` model_proto=`normal` called=['pim'] after=`None/None` judgment=None new_evidence=None
    ```text
[System: LAST CHECK（深判结案补测复核）：你的结案以“pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。]
```
  - 候选审计摘要：{}
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [332, 719, 562, 1000] | False | 0.764921/0.506903 | None | ['trufor'] |
    | c2 | [360, 455, 588, 674] | False | 0.785617/0.431907 | 0.809722 | ['pim', 'trufor'] |
    | c3 | [373, 0, 561, 218] | False | 0.752913/0.471747 | None | ['trufor'] |
- **B_14_135** 最终 `Uncertain/Uncertain`；调用 `probe>trufor`；2 专家/6 轮/250.86s；首次结案 `Fake/Tampered` (turn 4, normal)；coverage=pass
  - 复核#0 ['local_closing'] issues=['tampered_without_strong_candidate'] protocol=normal allows_retest=True allowed_tools=['pim'] → model_action=`rewrite_verdict` model_proto=`normal` called=[] after=`Uncertain/Uncertain` judgment=changed new_evidence=False
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判局部结案复核）：局部 Tampered 的候选未达到强档：TruFor 需响应≥0.75 且同区可靠性≥0.60；PIM-only 需响应≥0.90，或有同区强 TruFor 支持。 需要按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。不得把已测工具写成未调用。
本轮允许的动作：你可以自主选择补测或重新结案。若补测，请从仍适用且可调用的工具中选择一个（`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接重新结案，请先修正以上所有问题，只输出 <reasoning> 和完整 <verdict>。最终结论仍由你决定，控制器不修改你的标签。]
```
    模型理由（reasoning 原文节选）:
    ```text
TruFor 的主要候选 c1（bbox [332, 719, 562, 1000]）响应为 0.765，同区可靠性为 0.507，未达到 TruFor 的强档标准（响应≥0.75 且同区可靠性≥0.60）。因此，不能直接支持局部 Tampered。原图中该区域为砖墙，无具体结构能解释该响应，但响应未达强档，不足以支持局部 Tampered。由于 PROBE 分数为 0.2503，减弱整图 AI 生成嫌疑，但不支持整体 Fake。因此，整体 verdict 应为 Uncertain，局部为 Uncertain，因为 TruFor 的响应未达强档，且无其他局部工具测量。PIM 尚未测量，但 TruFor 的响应未达强档，无需再调用 PIM。
    ```
  - 候选审计摘要：{"final_overall_verdict": "Uncertain", "final_local_manipulation": "Uncertain", "candidate_count": 3, "strong_candidate_count": 0, "has_strong_candidate": false, "strong_candidates_adopted_as_tampered": 0, "strong_candidates_not_adopted": 0, "strong_not_adopted_not_discussed": 0, "strong_not_adopted_specific_rule_hit": 0, "strong_not_adopted_exclusion_basis_only": 0, "strong_not_adopted_other_reference": 0, "final_local_tampered": false, "no_strong_candidate_but_final_tampered": false, "final_tampered_without_cited_strong_candidate": false, "tampered_downgraded_after_review": 1, "tampered_downgraded_after_review_without_new_evidence": 1, "tampered_downgraded_any_round": 1, "tampered_downgraded_after_final_validation": 0, "review_rounds_total": 1, "review_rounds_allowing_retest": 1, "review_rounds_rewrite_only": 0, "review_rounds_with_model_retest": 0, "candidate_strength_reviews": 1, "ca
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [332, 719, 562, 1000] | False | 0.764921/0.506903 | None | ['trufor'] |
    | c2 | [361, 477, 588, 674] | False | 0.785617/0.431907 | None | ['trufor'] |
    | c3 | [373, 0, 561, 218] | False | 0.752913/0.471747 | None | ['trufor'] |
- **C_14_136** 最终 `Fake/Tampered`；调用 `probe>trufor>pim`；3 专家/6 轮/277.85s；首次结案 `Fake/Tampered` (turn 4, normal)；coverage=pass
  - 复核#0 ['local_closing'] issues=['tampered_without_strong_candidate'] protocol=normal allows_retest=True allowed_tools=['pim'] → model_action=`retest` model_proto=`normal` called=['pim'] after=`None/None` judgment=maintained new_evidence=True
    ```text
[System: LAST CHECK（深判局部结案复核）：局部 Tampered 的候选未达到强档：TruFor 需响应≥0.75 且同区可靠性≥0.60；PIM-only 需响应≥0.90，或有同区强 TruFor 支持。 请保留并修正上述全部问题：若需要补测，请从仍适用且可调用的局部工具中选择一个（当前仍可调用：`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接结案，请先按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。若直接结案而不调用仍可用的局部工具（当前仍可调用：`pim`），请结合当前图像、已有证据和该工具能力说明为什么它无法实质解决剩余疑点或补测为何不会改变结论；总体已经明确不能单独作为跳过局部调查的理由。不得把已测工具写成未调用。最终结论仍由你决定。]
```
    模型理由（reasoning 原文节选）:
    ```text
TruFor 的主要候选 c1（bbox [332, 719, 562, 1000]）响应为 0.765，同区可靠性为 0.507，未达到 TruFor 的强档标准（响应≥0.75 且同区可靠性≥0.60）。因此，该候选不能直接支持局部 Tampered。原图中该区域为砖墙，无具体结构能解释该响应，但 TruFor 的响应未达到强档，因此不能直接支持局部 Tampered。由于 PIM 尚未测量，且 TruFor 的响应未达到强档，需调用 PIM 以获取更精确的局部编辑证据。PIM 的热图可能提供更精确的局部编辑证据，因此需调用 PIM。
    ```
  - 候选审计摘要：{"final_overall_verdict": "Fake", "final_local_manipulation": "Tampered", "candidate_count": 3, "strong_candidate_count": 0, "has_strong_candidate": false, "strong_candidates_adopted_as_tampered": 0, "strong_candidates_not_adopted": 0, "strong_not_adopted_not_discussed": 0, "strong_not_adopted_specific_rule_hit": 0, "strong_not_adopted_exclusion_basis_only": 0, "strong_not_adopted_other_reference": 0, "final_local_tampered": true, "no_strong_candidate_but_final_tampered": true, "final_tampered_without_cited_strong_candidate": true, "local_capability_measured": true, "callable_local_tools_at_close": [], "unfinished_local_investigation_direct_close": false, "unfinished_local_investigation_reason_raw": null, "tampered_downgraded_after_review": 0, "tampered_downgraded_after_review_without_new_evidence": 0, "tampered_downgraded_after_review_without_new_evidence_to_uncertain": 0, "tampered_dow
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [332, 719, 562, 1000] | False | 0.764921/0.506903 | None | ['trufor'] |
    | c2 | [360, 455, 588, 674] | False | 0.785617/0.431907 | 0.809722 | ['pim', 'trufor'] |
    | c3 | [373, 0, 561, 218] | False | 0.752913/0.471747 | None | ['trufor'] |

## eb_gen_026_bird__edited

- 真值：Fake / Tampered (EditBench)
- **A_14_130** 最终 `Fake/Uncertain`；调用 `probe>trufor`；2 专家/6 轮/212.26s；首次结案 `Fake/Tampered` (turn 2, normal)；coverage=pass_after_correction
  - 复核#0 ['coverage_review'] issues=None protocol=normal allows_retest=True allowed_tools=[] → model_action=`rewrite_verdict` model_proto=`normal` called=[] after=`Fake/Uncertain` judgment=None new_evidence=None
    ```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Tampered，但本会话没有局部能力的有效测量。可用的局部工具：<call_trufor>、<call_pim>。请先调用其中一位（只输出一个 <call_x>）；局部问题未测时应写 Uncertain。一位局部工具有效测量即可覆盖局部问题，不要求把同类工具全部调用一遍；若跳过另一位，说明它能补充什么、为什么本案可以跳过。调用后若局部高分且同区域有高响应，局部写 Tampered 并说明响应区域与内容；若低分/无高响应，局部写 Not tampered（不是 Not applicable）。总体真伪由唯一的 overall verdict 回答；局部 Tampered 时总体必须是 Fake。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
    模型理由（reasoning 原文节选）:
    ```text
PROBE工具已返回整图AI生成检测分数0.9841（高分区间[0.8,1.0]），强烈支持整图为Fake。图像中鸟的形态不符合真实生物特征（在水中飞行、不自然的翅膀与尾羽、过度饱和的黄色），且存在“Imagen”水印，进一步佐证AI生成。根据规则，局部Tampered需由局部能力工具测量支持，但当前会话中trufor和pim尚未测量。由于PROBE的高分已足够支持整体Fake，且局部Tampered可由AI生成的整图证据推断，无需额外局部工具测量。因此，局部问题应为Uncertain，因为尚未调用局部能力工具进行测量。
    ```
  - 复核#1 ['coverage_review'] issues=None protocol=normal allows_retest=True allowed_tools=[] → model_action=`retest` model_proto=`normal` called=['trufor'] after=`None/None` judgment=None new_evidence=None
    ```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
  - 复核#2 ['local_closing'] issues=None protocol=final allows_retest=False allowed_tools=[] → model_action=`rewrite_verdict` model_proto=`final` called=[] after=`Fake/Uncertain` judgment=None new_evidence=None
    ```text
[System: LAST CHECK（深判局部结案复核）：局部 Tampered 的候选未达到强档：TruFor 需响应≥0.75 且同区可靠性≥0.60；PIM-only 需响应≥0.90，或有同区强 TruFor 支持。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。不得把已测工具写成未调用。最终结论仍由你决定。]
```
    模型理由（reasoning 原文节选）:
    ```text
PROBE工具返回0.9841的高分，强烈支持整图为Fake。TruFor局部检测分数0.3771（低于0.5阈值），图级异常信号偏弱。其主要候选c1（bbox [63, 0, 1000, 823]）在鸟的区域响应中等（0.744），同区可靠性中等（0.414），未达到TruFor强档标准（响应≥0.75 且同区可靠性≥0.60）。虽然该区域正是图像中鸟的形态异常所在，但其响应和可靠性未达到强档标准。根据规则，当TruFor在具体内容区域给出强异常且同区可靠性高，且无具体同区反证时，可直接依据专家证据判局部Tampered。但当前c1未达到强档，因此局部编辑判断为Uncertain。未调用pim，因为TruFor的局部证据已足够支持局部Uncertain，无需额外工具测量。
    ```
  - 候选审计摘要：{}
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [63, 0, 1000, 823] | False | 0.743842/0.414349 | None | ['trufor'] |
    | c2 | [944, 854, 1000, 991] | True | 0.814541/0.63522 | None | ['trufor'] |
    | c3 | [97, 312, 183, 394] | False | 0.524494/0.635708 | None | ['trufor'] |
- **B_14_135** 最终 `Fake/Uncertain`；调用 `probe`；1 专家/4 轮/84.72s；首次结案 `Fake/Tampered` (turn 2, normal)；coverage=failed
  - 复核#0 ['coverage_review'] issues=['local_manipulation_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`rewrite_verdict` model_proto=`normal` called=[] after=`Fake/Uncertain` judgment=changed new_evidence=False
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持或需要修正。请重新考虑并修正这些问题。
- local_manipulation=Tampered，但本会话没有局部能力的有效测量。局部工具：`trufor`、`pim`。局部问题未测时局部标签只能写合法值 Uncertain，并在文字中说明是尚未调用或无可测工具的限制；不能把“未测量”等非法词当作 local_manipulation 的值。一位局部工具有效测量即可覆盖局部问题，不要求把同类工具全部测量一遍；若跳过另一位，说明它能补充什么、为什么本案可以跳过。有局部有效测量后，若局部高分且同区域有高响应，局部写 Tampered 并说明响应区域与内容；若低分/无高响应，局部写 Not tampered（不是 Not applicable）。总体真伪由唯一的 overall verdict 回答；局部 Tampered 时总体必须是 Fake。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。
本轮允许的动作：你可以自主选择补测或重新结案。若补测，请从仍适用且可调用的工具中选择一个（`trufor`、`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接重新结案，请先修正以上所有问题，只输出 <reasoning> 和完整 <verdict>。最终结论仍由你决定，控制器不修改你的标签。]
```
    模型理由（reasoning 原文节选）:
    ```text
PROBE工具已测量并返回高分（0.9841），支持整图为Fake，但根据系统规则，局部编辑（local_manipulation）必须由局部能力工具（trufor或pim）提供有效测量才能判断为Tampered。当前会话中，trufor和pim均未被调用，因此局部编辑标签不能为Tampered，而应为Uncertain，因为缺少局部能力的有效测量。虽然图像中鸟的形态异常和AI水印强烈暗示局部编辑，但根据规则，必须由局部工具测量支持才能得出Tampered结论。因此，局部标签应修正为Uncertain，以符合系统要求。

未调用trufor和pim的原因：虽然PROBE的高分已支持整体Fake，但局部编辑标签必须由局部工具测量支持，且当前会话中未调用任何局部工具。调用trufor或pim不会改变整体结论，因为局部编辑是AI生成的一部分，但局部标签必须由局部工具测量支持。因此，必须修正局部标签为Uncertain，以符合系统规则。

结论：整图为Fake，局部Uncertain，因为缺少局部能力的有效测量。未调用trufor和pim，因为局部标签必须由局部工具测量支持，且当前会话中未调用任何局部工具。
    ```
  - 复核#1 ['closing_consistency', 'coverage_review'] issues=['local_uncertain_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`rewrite_verdict` model_proto=`normal` called=[] after=`Fake/Uncertain` judgment=maintained new_evidence=False
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本会话没有测量它。请重新考虑该分项/结论：说明该测量是否可能改变该分项；若仍要带着这个不确定性结案，需要说明为什么现有证据足以结案，以及该测量为什么不会改变结论。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持或需要修正。请重新考虑并修正这些问题。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量。局部工具：`trufor`、`pim`。没有局部有效测量时不能把 Uncertain 当作已调查，但 local_manipulation 仍只能写合法值 Uncertain，并在文字中说明尚未调用或无可测工具，不能用“未测量”等非法值代替；一位局部工具有效测量即可覆盖局部问题，不要求全部测量。有局部有效测量后，若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。
本轮允许的动作：你可以自主选择补测或重新结案。若补测，请从仍适用且可调用的工具中选择一个（`trufor`、`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接重新结案，请先修正以上所有问题，只输出 <reasoning> 和完整 <verdict>。最终结论仍由你决定，控制器不修改你的标签。]
```
    模型理由（reasoning 原文节选）:
    ```text
PROBE工具已测量并返回高分（0.9841），支持整图为Fake，但根据系统规则，局部编辑（local_manipulation）必须由局部能力工具（trufor或pim）提供有效测量才能判断为Tampered。当前会话中，trufor和pim均未被调用，因此局部编辑标签不能为Tampered，而应为Uncertain，因为缺少局部能力的有效测量。虽然图像中鸟的形态异常和AI水印强烈暗示局部编辑，但根据规则，必须由局部工具测量支持才能得出Tampered结论。因此，局部标签应修正为Uncertain，以符合系统要求。

未调用trufor和pim的原因：虽然PROBE的高分已支持整体Fake，但局部编辑标签必须由局部工具测量支持，且当前会话中未调用任何局部工具。调用trufor或pim不会改变整体结论，因为局部编辑是AI生成的一部分，但局部标签必须由局部工具测量支持。因此，必须修正局部标签为Uncertain，以符合系统规则。

结论：整图为Fake，局部Uncertain，因为缺少局部能力的有效测量。未调用trufor和pim，因为局部标签必须由局部工具测量支持，且当前会话中未调用任何局部工具。
    ```
  - 候选审计摘要：{"final_overall_verdict": "Fake", "final_local_manipulation": "Uncertain", "candidate_count": 0, "strong_candidate_count": 0, "has_strong_candidate": false, "strong_candidates_adopted_as_tampered": 0, "strong_candidates_not_adopted": 0, "strong_not_adopted_not_discussed": 0, "strong_not_adopted_specific_rule_hit": 0, "strong_not_adopted_exclusion_basis_only": 0, "strong_not_adopted_other_reference": 0, "final_local_tampered": false, "no_strong_candidate_but_final_tampered": false, "final_tampered_without_cited_strong_candidate": false, "tampered_downgraded_after_review": 1, "tampered_downgraded_after_review_without_new_evidence": 1, "tampered_downgraded_any_round": 1, "tampered_downgraded_after_final_validation": 0, "review_rounds_total": 2, "review_rounds_allowing_retest": 2, "review_rounds_rewrite_only": 0, "review_rounds_with_model_retest": 0, "candidate_strength_reviews": 0, "candida
- **C_14_136** 最终 `Fake/Tampered`；调用 `probe>trufor`；2 专家/6 轮/232.85s；首次结案 `Fake/Tampered` (turn 2, normal)；coverage=pass_after_correction
  - 复核#0 ['coverage_review'] issues=['local_manipulation_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`rewrite_verdict` model_proto=`normal` called=[] after=`Fake/Uncertain` judgment=changed new_evidence=False
    ```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Tampered，但本会话没有局部能力的有效测量。可用的局部工具：<call_trufor>、<call_pim>。请先调用其中一位（只输出一个 <call_x>）；局部问题未测时应写 Uncertain。一位局部工具有效测量即可覆盖局部问题，不要求把同类工具全部调用一遍；若跳过另一位，说明它能补充什么、为什么本案可以跳过。调用后若局部高分且同区域有高响应，局部写 Tampered 并说明响应区域与内容；若低分/无高响应，局部写 Not tampered（不是 Not applicable）。总体真伪由唯一的 overall verdict 回答；局部 Tampered 时总体必须是 Fake。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
    模型理由（reasoning 原文节选）:
    ```text
PROBE工具已返回整图AI生成检测分数0.9841（高分区间[0.8,1.0]），强烈支持整图为Fake。图像中鸟的形态不符合真实生物特征（在水中飞行、不自然的翅膀与尾羽、过度饱和的黄色），且存在“Imagen”水印，进一步佐证AI生成。根据规则，局部Tampered需由局部能力工具测量支持，但当前会话中trufor和pim尚未测量。由于PROBE的高分已足够支持整体Fake，且局部Tampered可由AI生成的整图证据推断，无需额外局部工具测量。因此，局部问题应为Uncertain，因为尚未调用局部能力工具进行测量。
    ```
  - 复核#1 ['coverage_review'] issues=['local_uncertain_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`retest` model_proto=`normal` called=['trufor'] after=`None/None` judgment=changed new_evidence=True
    ```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
  - 复核#2 ['local_closing'] issues=['tampered_without_strong_candidate'] protocol=normal allows_retest=True allowed_tools=['pim'] → model_action=`rewrite_verdict` model_proto=`normal` called=[] after=`Fake/Tampered` judgment=maintained new_evidence=False
    ```text
[System: LAST CHECK（深判局部结案复核）：局部 Tampered 的候选未达到强档：TruFor 需响应≥0.75 且同区可靠性≥0.60；PIM-only 需响应≥0.90，或有同区强 TruFor 支持。 请保留并修正上述全部问题：若需要补测，请从仍适用且可调用的局部工具中选择一个（当前仍可调用：`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接结案，请先按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。若直接结案而不调用仍可用的局部工具（当前仍可调用：`pim`），请结合当前图像、已有证据和该工具能力说明为什么它无法实质解决剩余疑点或补测为何不会改变结论；总体已经明确不能单独作为跳过局部调查的理由。不得把已测工具写成未调用。最终结论仍由你决定。]
```
    模型理由（reasoning 原文节选）:
    ```text
PROBE工具返回0.9841的高分，强烈支持整图为Fake。TruFor局部检测分数0.3771（低于0.5阈值），图级异常信号偏弱，但其返回的候选c1（bbox [63, 0, 1000, 823]）在鸟的区域响应中等（0.744），同区可靠性中等（0.414），且该区域正是图像中鸟的形态异常所在。原图中鸟的形态不符合真实生物特征（在水中飞行、不自然的翅膀与尾羽、过度饱和的黄色），与TruFor的高响应区域完全吻合。虽然TruFor图级分数偏低，但其在具体内容区域（鸟）的响应和可靠性足以支持局部Tampered。根据规则，当TruFor在具体内容区域给出强异常且同区可靠性高，且无具体同区反证时，可直接依据专家证据判局部Tampered。因此，局部编辑判断为Tampered，且整体为Fake。未调用pim，因为TruFor的局部证据已足够支持局部Tampered，无需额外工具测量。
    ```
  - 候选审计摘要：{"final_overall_verdict": "Fake", "final_local_manipulation": "Tampered", "candidate_count": 3, "strong_candidate_count": 1, "has_strong_candidate": true, "strong_candidates_adopted_as_tampered": 1, "strong_candidates_not_adopted": 0, "strong_not_adopted_not_discussed": 0, "strong_not_adopted_specific_rule_hit": 0, "strong_not_adopted_exclusion_basis_only": 0, "strong_not_adopted_other_reference": 0, "final_local_tampered": true, "no_strong_candidate_but_final_tampered": false, "final_tampered_without_cited_strong_candidate": false, "local_capability_measured": true, "callable_local_tools_at_close": ["pim"], "unfinished_local_investigation_direct_close": false, "unfinished_local_investigation_reason_raw": null, "tampered_downgraded_after_review": 1, "tampered_downgraded_after_review_without_new_evidence": 1, "tampered_downgraded_after_review_without_new_evidence_to_uncertain": 1, "tamper
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [63, 0, 1000, 823] | False | 0.743842/0.414349 | None | ['trufor'] |
    | c2 | [944, 854, 1000, 991] | True | 0.814541/0.63522 | None | ['trufor'] |
    | c3 | [97, 312, 183, 394] | False | 0.524494/0.635708 | None | ['trufor'] |

## columbia__canong3_kodakdcs330_sub_13__edited

- 真值：Fake / Tampered (Columbia)
- **A_14_130** 最终 `Fake/Tampered`；调用 `probe>trufor`；2 专家/4 轮/77.45s；首次结案 `Real/Uncertain` (turn 2, normal)；coverage=pass_after_correction
  - 复核#0 ['closing_consistency', 'coverage_review'] issues=None protocol=normal allows_retest=True allowed_tools=[] → model_action=`retest` model_proto=`normal` called=['trufor'] after=`None/None` judgment=None new_evidence=None
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
  - 候选审计摘要：{}
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [0, 321, 873, 996] | True | 0.94556/0.924269 | None | ['trufor'] |
    | c2 | [0, 91, 55, 149] | False | 0.560587/0.780912 | None | ['trufor'] |
    | c3 | [0, 242, 33, 250] | False | 0.525779/0.736838 | None | ['trufor'] |
- **B_14_135** 最终 `Real/Uncertain`；调用 `probe`；1 专家/3 轮/49.86s；首次结案 `Real/Uncertain` (turn 2, normal)；coverage=failed
  - 复核#0 ['closing_consistency', 'coverage_review'] issues=['local_uncertain_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`rewrite_verdict` model_proto=`normal` called=[] after=`Real/Uncertain` judgment=maintained new_evidence=False
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本会话没有测量它。请重新考虑该分项/结论：说明该测量是否可能改变该分项；若仍要带着这个不确定性结案，需要说明为什么现有证据足以结案，以及该测量为什么不会改变结论。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持或需要修正。请重新考虑并修正这些问题。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量。局部工具：`trufor`、`pim`。没有局部有效测量时不能把 Uncertain 当作已调查，但 local_manipulation 仍只能写合法值 Uncertain，并在文字中说明尚未调用或无可测工具，不能用“未测量”等非法值代替；一位局部工具有效测量即可覆盖局部问题，不要求全部测量。有局部有效测量后，若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。
本轮允许的动作：你可以自主选择补测或重新结案。若补测，请从仍适用且可调用的工具中选择一个（`trufor`、`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接重新结案，请先修正以上所有问题，只输出 <reasoning> 和完整 <verdict>。最终结论仍由你决定，控制器不修改你的标签。]
```
    模型理由（reasoning 原文节选）:
    ```text
PROBE 已测量整图真伪，其原始分数为 6.3e-05，位于 [0,0.2) 低档，方向为 Real，显著减弱了整图 AI 生成的嫌疑。该分数不单独支持整体 Real，也不排除局部编辑，但结合图像中植物与背景交界处的不自然过渡和纹理不连续，整体真伪倾向 Real，但局部存在可疑编辑痕迹。由于 PROBE 未检测到 AI 生成，且图像中存在局部不自然区域，需进一步检查局部编辑情况。当前尚未调用任何局部编辑工具（trufor 或 pim），因此无法确认是否存在局部添加、删除或替换。若调用 trufor 或 pim，可能发现植物部分与背景交界处的异常区域，但 PROBE 的低分表明整图非 AI 生成，因此局部编辑更可能是后期合成或替换，而非 AI 生成。若调用局部工具，其结果可能支持局部 Tampered，但整体 verdict 必须为 Fake，而 PROBE 的低分不支持整体 Fake，因此若局部工具确认 Tampered，需重新评估整体 verdict。当前证据不足以支持局部 Tampered，因为尚未测量局部编辑，且 PROBE 的低分不支持整体 Fake。因此，局部编辑状态为 Uncertain，整体 verdict 为 Real，但存在局部编辑疑点。
    ```
  - 候选审计摘要：{"final_overall_verdict": "Real", "final_local_manipulation": "Uncertain", "candidate_count": 0, "strong_candidate_count": 0, "has_strong_candidate": false, "strong_candidates_adopted_as_tampered": 0, "strong_candidates_not_adopted": 0, "strong_not_adopted_not_discussed": 0, "strong_not_adopted_specific_rule_hit": 0, "strong_not_adopted_exclusion_basis_only": 0, "strong_not_adopted_other_reference": 0, "final_local_tampered": false, "no_strong_candidate_but_final_tampered": false, "final_tampered_without_cited_strong_candidate": false, "tampered_downgraded_after_review": 0, "tampered_downgraded_after_review_without_new_evidence": 0, "tampered_downgraded_any_round": 0, "tampered_downgraded_after_final_validation": 0, "review_rounds_total": 1, "review_rounds_allowing_retest": 1, "review_rounds_rewrite_only": 0, "review_rounds_with_model_retest": 0, "candidate_strength_reviews": 0, "candida
- **C_14_136** 最终 `Fake/Tampered`；调用 `probe>trufor`；2 专家/4 轮/79.72s；首次结案 `Real/Uncertain` (turn 2, normal)；coverage=pass_after_correction
  - 复核#0 ['closing_consistency', 'coverage_review'] issues=['local_uncertain_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`retest` model_proto=`normal` called=['trufor'] after=`None/None` judgment=changed new_evidence=True
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
  - 候选审计摘要：{"final_overall_verdict": "Fake", "final_local_manipulation": "Tampered", "candidate_count": 3, "strong_candidate_count": 1, "has_strong_candidate": true, "strong_candidates_adopted_as_tampered": 1, "strong_candidates_not_adopted": 0, "strong_not_adopted_not_discussed": 0, "strong_not_adopted_specific_rule_hit": 0, "strong_not_adopted_exclusion_basis_only": 0, "strong_not_adopted_other_reference": 0, "final_local_tampered": true, "no_strong_candidate_but_final_tampered": false, "final_tampered_without_cited_strong_candidate": false, "local_capability_measured": true, "callable_local_tools_at_close": ["pim"], "unfinished_local_investigation_direct_close": false, "unfinished_local_investigation_reason_raw": null, "tampered_downgraded_after_review": 0, "tampered_downgraded_after_review_without_new_evidence": 0, "tampered_downgraded_after_review_without_new_evidence_to_uncertain": 0, "tamper
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [0, 321, 873, 996] | True | 0.94556/0.924269 | None | ['trufor'] |
    | c2 | [0, 91, 55, 149] | False | 0.560587/0.780912 | None | ['trufor'] |
    | c3 | [0, 242, 33, 250] | False | 0.525779/0.736838 | None | ['trufor'] |

## genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95

- 真值：Fake / Not tampered (GenImage)
- **A_14_130** 最终 `Fake/Tampered`；调用 `probe>trufor>pim`；3 专家/7 轮/183.12s；首次结案 `Uncertain/Uncertain` (turn 2, normal)；coverage=pass_after_correction
  - 复核#0 ['closing_gap', 'coverage_review'] issues=None protocol=normal allows_retest=True allowed_tools=[] → model_action=`retest` model_proto=`normal` called=['trufor'] after=`None/None` judgment=None new_evidence=None
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案补测复核）：你的结案以“trufor、pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
  - 复核#1 ['closing_gap'] issues=None protocol=normal allows_retest=True allowed_tools=[] → model_action=`retest` model_proto=`normal` called=['pim'] after=`None/None` judgment=None new_evidence=None
    ```text
[System: LAST CHECK（深判结案补测复核）：你的结案以“pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。]
```
  - 复核#2 ['local_closing'] issues=None protocol=normal allows_retest=True allowed_tools=[] → model_action=`rewrite_verdict` model_proto=`normal` called=[] after=`Fake/Tampered` judgment=None new_evidence=None
    ```text
[System: LAST CHECK（深判局部结案复核）：局部 Tampered 的候选未达到强档：TruFor 需响应≥0.75 且同区可靠性≥0.60；PIM-only 需响应≥0.90，或有同区强 TruFor 支持。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。不得把已测工具写成未调用。最终结论仍由你决定。]
```
    模型理由（reasoning 原文节选）:
    ```text
PROBE 工具返回的原始分数为 0.513234，位于 [0.4, 0.6) 中间区间，仅提供较弱的方向信号，未达到足以支持整体 Fake 的强上档（[0.6, 0.8) 或 [0.8, 1.0]）。该分数本身不足以单独判定图像为 AI 生成，但其方向（higher_is_fake）表明模型倾向于认为图像为生成内容。结合图像视觉特征（过于光滑、缺乏真实金属纹理、阴影过渡平滑、整体“干净”感），该分数与视觉观察存在一定程度的吻合，但不足以构成强证据。

trufor 工具返回的局部篡改检测分数为 0.141425，位于低档（[0.0, 0.2]），远低于其诊断阈值 0.5，表明无强局部编辑响应。异常图和可靠性图显示，该区域无高响应热点，且可靠性图显示该区域可靠性高（红色），但无高响应热点，因此无法支持局部 Tampered。结合图像视觉特征，该分数与视觉观察一致，即图像无明显局部编辑痕迹。

pim 工具返回的局部异常热图显示，高响应区域集中在图像中部（bbox [203, 59, 820, 1000]），响应值 0.8376（区域响应明显），占全图 16.4%。该响应区域与图像主体（弯曲的金色物体）完全重合，且图像主体本身无任何可见的自然结构（如水印、logo、时间戳、边框或文字）能解释该热区的位置和形状。因此，该高响应区域直接指向图像主体，且无具体同区反证，应支持局部 Tampered。

由于 pim 的高响应区域与图像主体完全重合，且无具体同区反证，应支持局部 Tampered。结合 trufor 的低分和 PROBE 的弱方向信号，局部 Tampered 与整体 Fake 一致。因此，整体真伪判断为 Fake，局部编辑状态为 Tampered。
    ```
  - 候选审计摘要：{}
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [203, 59, 820, 1000] | False | None/None | 0.837598 | ['pim'] |
- **B_14_135** 最终 `Uncertain/Uncertain`；调用 `probe`；1 专家/4 轮/72.53s；首次结案 `Uncertain/Uncertain` (turn 2, normal)；coverage=failed
  - 复核#0 ['closing_gap', 'coverage_review'] issues=['local_uncertain_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`rewrite_verdict` model_proto=`normal` called=[] after=`Uncertain/Uncertain` judgment=maintained new_evidence=False
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案补测复核）：你的结案以“trufor、pim 尚未调用/未测量”作为 Uncertain 的主要原因，但本会话没有测量它。请重新考虑该分项/结论：说明该测量是否可能改变当前不确定性；若仍要结案，需要说明该测量为何不适用或不会实质改变结论，或它为何不能回答当前问题。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持或需要修正。请重新考虑并修正这些问题。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量。局部工具：`trufor`、`pim`。没有局部有效测量时不能把 Uncertain 当作已调查，但 local_manipulation 仍只能写合法值 Uncertain，并在文字中说明尚未调用或无可测工具，不能用“未测量”等非法值代替；一位局部工具有效测量即可覆盖局部问题，不要求全部测量。有局部有效测量后，若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。
本轮允许的动作：你可以自主选择补测或重新结案。若补测，请从仍适用且可调用的工具中选择一个（`trufor`、`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接重新结案，请先修正以上所有问题，只输出 <reasoning> 和完整 <verdict>。最终结论仍由你决定，控制器不修改你的标签。]
```
    模型理由（reasoning 原文节选）:
    ```text
当前结论中 local_manipulation=Uncertain 是基于尚未调用任何局部编辑工具（trufor、pim）的现状，但根据规则，局部编辑状态必须由局部能力工具的测量结果支持，且“未测量”不能作为局部 Not tampered 的替代。因此，当前结论中的 local_manipulation=Uncertain 是合法的，但必须明确说明“尚未调用局部工具”，而非“未测量”或“无有效测量”。

由于 PROBE 分数仅位于中间区间（[0.4, 0.6)），未达到足以支持整体 Fake 的强上档，且图像中无明显局部编辑线索，局部工具的测量结果可能不会实质改变当前不确定性。若调用 trufor 或 pim，其结果可能为：
- 若返回高响应区域且可靠性高，可能支持局部 Tampered，从而整体 verdict 为 Fake；
- 若返回无高响应或响应可解释（如自然边缘、水印等），则可能支持 Not tampered，但整体仍为 Uncertain，因为 PROBE 分数未达强上档。

因此，当前结论中的 local_manipulation=Uncertain 是合理的，但必须明确说明“尚未调用局部工具”，而非“未测量”或“无有效测量”。若补测局部工具，其结果可能改变当前不确定性，但当前证据下，整体真伪判断仍为 Uncertain。
    ```
  - 候选审计摘要：{"final_overall_verdict": "Uncertain", "final_local_manipulation": "Uncertain", "candidate_count": 0, "strong_candidate_count": 0, "has_strong_candidate": false, "strong_candidates_adopted_as_tampered": 0, "strong_candidates_not_adopted": 0, "strong_not_adopted_not_discussed": 0, "strong_not_adopted_specific_rule_hit": 0, "strong_not_adopted_exclusion_basis_only": 0, "strong_not_adopted_other_reference": 0, "final_local_tampered": false, "no_strong_candidate_but_final_tampered": false, "final_tampered_without_cited_strong_candidate": false, "tampered_downgraded_after_review": 0, "tampered_downgraded_after_review_without_new_evidence": 0, "tampered_downgraded_any_round": 0, "tampered_downgraded_after_final_validation": 0, "review_rounds_total": 1, "review_rounds_allowing_retest": 1, "review_rounds_rewrite_only": 0, "review_rounds_with_model_retest": 0, "candidate_strength_reviews": 0, "ca
- **C_14_136** 最终 `Fake/Tampered`；调用 `probe>trufor>pim`；3 专家/7 轮/194.95s；首次结案 `Uncertain/Uncertain` (turn 2, normal)；coverage=pass_after_correction
  - 复核#0 ['closing_gap', 'coverage_review'] issues=['local_uncertain_without_trufor'] protocol=normal allows_retest=True allowed_tools=['trufor', 'pim'] → model_action=`retest` model_proto=`normal` called=['trufor'] after=`None/None` judgment=maintained new_evidence=True
    ```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案补测复核）：你的结案以“trufor、pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
  - 复核#1 ['closing_gap'] issues=[] protocol=normal allows_retest=True allowed_tools=['pim'] → model_action=`retest` model_proto=`normal` called=['pim'] after=`None/None` judgment=changed new_evidence=True
    ```text
[System: LAST CHECK（深判结案补测复核）：你的结案以“pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。]
```
  - 复核#2 ['local_closing'] issues=['tampered_without_strong_candidate'] protocol=final allows_retest=False allowed_tools=[] → model_action=`rewrite_verdict` model_proto=`final` called=[] after=`Fake/Tampered` judgment=maintained new_evidence=False
    ```text
[System: LAST CHECK（深判局部结案复核）：局部 Tampered 的候选未达到强档：TruFor 需响应≥0.75 且同区可靠性≥0.60；PIM-only 需响应≥0.90，或有同区强 TruFor 支持。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。不得把已测工具写成未调用。最终结论仍由你决定。]
```
    模型理由（reasoning 原文节选）:
    ```text
PROBE 工具返回的原始分数为 0.513234，位于 [0.4, 0.6) 中间区间，仅提供较弱的方向信号，未达到足以支持整体 Fake 的强上档（[0.6, 0.8) 或 [0.8, 1.0]）。该分数本身不足以单独判定图像为 AI 生成，但其方向（higher_is_fake）表明模型倾向于认为图像为生成内容。结合图像视觉特征（过于光滑、缺乏真实金属纹理、阴影过渡平滑、整体“干净”感），该分数与视觉观察存在一定程度的吻合，但不足以构成强证据。

trufor 工具返回的局部篡改检测分数为 0.141425，位于低档（[0.0, 0.2]），远低于其诊断阈值 0.5，表明无强局部编辑响应。异常图和可靠性图显示，该区域无高响应热点，且可靠性图显示该区域可靠性高（红色），但无高响应热点，因此无法支持局部 Tampered。结合图像视觉特征，该分数与视觉观察一致，即图像无明显局部编辑痕迹。

pim 工具返回的局部异常热图显示，高响应区域集中在图像中部（bbox [203, 59, 820, 1000]），响应值 0.8376（区域响应明显），占全图 16.4%。该响应区域与图像主体（弯曲的金色物体）完全重合，且图像主体本身无任何可见的自然结构（如水印、logo、时间戳、边框或文字）能解释该热区的位置和形状。因此，该高响应区域直接指向图像主体，且无具体同区反证，应支持局部 Tampered。

由于 pim 的高响应区域与图像主体完全重合，且无具体同区反证，应支持局部 Tampered。结合 trufor 的低分和 PROBE 的弱方向信号，局部 Tampered 与整体 Fake 一致。因此，整体真伪判断为 Fake，局部编辑状态为 Tampered。
    ```
  - 候选审计摘要：{"final_overall_verdict": "Fake", "final_local_manipulation": "Tampered", "candidate_count": 1, "strong_candidate_count": 0, "has_strong_candidate": false, "strong_candidates_adopted_as_tampered": 0, "strong_candidates_not_adopted": 0, "strong_not_adopted_not_discussed": 0, "strong_not_adopted_specific_rule_hit": 0, "strong_not_adopted_exclusion_basis_only": 0, "strong_not_adopted_other_reference": 0, "final_local_tampered": true, "no_strong_candidate_but_final_tampered": true, "final_tampered_without_cited_strong_candidate": true, "local_capability_measured": true, "callable_local_tools_at_close": [], "unfinished_local_investigation_direct_close": false, "unfinished_local_investigation_reason_raw": null, "tampered_downgraded_after_review": 0, "tampered_downgraded_after_review_without_new_evidence": 0, "tampered_downgraded_after_review_without_new_evidence_to_uncertain": 0, "tampered_dow
  - 候选：
    | cid | bbox | strong | tf resp/rel | pim | sources |
    |---|---|---|---|---|---|
    | c1 | [203, 59, 820, 1000] | False | None/None | 0.837598 | ['pim'] |

