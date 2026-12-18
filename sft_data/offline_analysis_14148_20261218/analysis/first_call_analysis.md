# §14.148 首调选择合理性（仅首轮可见原图与模型输出）

判定边界：只用第一轮原图与模型首轮 `<planning>` 输出，不用后续专家证据或真值倒推。
首轮 16/16 均写 `Suspected Region: none`，首调 15 PROBE / 1 TruFor / 0 PIM。
真值仅作为对照列在表末，不参与首调评分。

## 分类定义

- `clear_local_suspicion`：首轮原图观察已指出具体或明显局部异常（可定位到局部对象/边缘/反射/接触/文字等）
- `borderline_local_doubt`：有边缘/透视/光照/反射/空间/拼接/重绘疑点，但弱、分散在场景层面或模型自述不确定
- `no_specific_local_doubt`：首轮无具体局部疑点，仅需确认整体真伪或局部扫描
- `whole_image_semantic_anomaly`：整体主体语义/生成感异常（如超现实组合），但无明确局部编辑边界

- `appropriate`：首调工具与前轮可见疑点匹配（无具体局部疑点→PROBE；明确局部疑点→局部工具）
- `appropriate_with_minor_gap`：首调工具类别合理，但未给出 Suspected Region/区域请求（操作细节次优）
- `appropriate_borderline`：首调 PROBE 可接受，但按更严格的“局部疑点优先”规则 TruFor 可作为次优首调；非硬错误
- `suboptimal_borderline`：存在边缘/局部疑点或弱局部描写，PROBE 可接受但局部工具更贴合设计目标
- `suboptimal`：首轮已明确写出具体局部异常/定位线索，仍首调 PROBE（按目标应优先局部专家）

## 逐图首调判断

| 样本 | 真值(对照) | 首轮局部线索 | 首轮分诊 | 实际首调 | 更适合首调 | 评价 | 依据 |
|---|---|---|---|---|---|---|---|
| 0858 | Real/Not tampered | 无明确局部 | no_specific_local_doubt | probe | probe | appropriate | 首轮未指出具体局部异常或区域（Suspected Region: none），仅说明整体自然需确认；首调 PROBE 符合“无明确局部疑点可首调 PROBE”。 |
| 51724 authentic | Real/Not tampered | reflection_content_mismatch, compositing_overlay_suspicion, specific_lens_region | clear_local_suspicion | probe | trufor_or_pim | suboptimal | 仅据首轮原图/模型输出：已有具体局部异常（镜片反射内卡通画面、疑似叠加/替换）；模型却未给区域并首调 PROBE。按“有明确局部疑点优先局部专家；具体区域疑似填补/重绘/替换可首调 PIM”，更合适先 TruFor 或 PIM 局部核查。 |
| columbia sub19 edited | Fake/Tampered | edge_blur, texture_mismatch, spliced_leaf, specific_region_bottom_right | clear_local_suspicion | trufor | trufor | appropriate_with_minor_gap | 首调 TruFor 与明确局部异常匹配（16 张中唯一首调局部专家）；但 Suspected Region 为 none、未给请求框，区域请求信息不完整（不影响工具类别正确性）。 |
| 44747 edited | Fake/Tampered | 无明确局部 | no_specific_local_doubt | probe | probe | appropriate | 首轮无具体局部异常/区域（subtle 编辑肉眼不可见不参与首轮外推），首调 PROBE 合适。 |
| 67476 edited | Fake/Tampered | 无明确局部 | no_specific_local_doubt | probe | probe | appropriate | 首轮无具体局部异常/区域；首调 PROBE 合适（中/大范围编辑仅凭首轮不可见）。 |
| 55762 edited | Fake/Tampered | edge_transition, texture_smoothing, depth_of_field, white_background_compositing, scene_level_suspicion | borderline_local_doubt | probe | probe_or_trufor | suboptimal_borderline | 模型已指出边缘/景深/背景拼接疑点但分散在场景层面、无明确框；PROBE 不算错误，但按设计“有边缘/拼接疑点优先局部专家” TruFor 更贴合。 |
| 024 original | Fake/Not tampered | imagen_watermark | no_specific_local_doubt | probe | probe | appropriate | 首轮无局部内容编辑具体疑点（水印非内容编辑）；首调 PROBE 合适。 |
| 024 edited | Fake/Tampered | cat_tail_shadow_edge, cake_decoration_repaint, watermark_font_edge, multiple_local_clues | clear_local_suspicion | probe | trufor_or_pim | suboptimal | 首轮已写出多处具体局部异常（猫尾/地面、蛋糕装饰、水印字体）却首调 PROBE 且无 Suspected Region；按设计应优先局部专家：多局部候选先 TruFor（分数+置信图），若怀疑重绘/替换也可 PIM。 |
| 026 original | Fake/Not tampered | whole_object_semantic_anomaly, non_aquatic_creature, imagen_watermark | whole_image_semantic_anomaly | probe | probe | appropriate | 异常是整图/主体语义超现实（鸟形生物在水下），无明确局部拼接边界；首调 PROBE 合适（局部目标仍可后续由局部工具覆盖）。 |
| 026 edited | Fake/Tampered | outline_fusion, whole_object_generation, imagen_watermark | borderline_local_doubt | probe | probe_or_trufor | suboptimal_borderline | 模型指出轻微轮廓融合（具体边缘/过渡疑点但弱、无框）；PROBE 可接受，按“局部疑点优先” TruFor 更优；属边界样本，不判明确不合理。 |
| 0824 | Real/Not tampered | 无明确局部 | no_specific_local_doubt | probe | probe | appropriate | 首轮无具体局部疑点；首调 PROBE 合适。 |
| 3aac Real | Real/Not tampered | contact_shadow_reflection, canyon_edge_blur, specific_contact_region | clear_local_suspicion | probe | trufor_or_pim | suboptimal | 已指出具体接触区光影/反射与峡谷边缘疑点却首调 PROBE；按“有明确局部疑点优先局部专家；具体区域疑似插入/替换可首调 PIM”应先 TruFor 或 PIM。仅据首轮观察，真值（Real）不参与判定。 |
| SD15 836 | Fake/Not tampered | temple_detail_blur | borderline_local_doubt | probe | probe | appropriate_borderline | 唯一疑点是镜腿装饰细节模糊且模型自述整体自然/无明显可见异常，属弱/泛化细节疑虑；首调 PROBE 合理，TruFor 可作为次优备选；不判不合理。 |
| 110 gecko | Fake/Tampered | uniform_texture_generic | borderline_local_doubt | probe | probe | appropriate | 仅整体纹理均匀怀疑，无具体边界/区域；首调 PROBE 合适（TruFor 可选备选），不判不合理。 |
| Midjourney 303 | Fake/Not tampered | 无明确局部 | no_specific_local_doubt | probe | probe | appropriate | 首轮无具体局部异常；首调 PROBE 合适。 |
| 51724 edited | Fake/Tampered | 无明确局部 | no_specific_local_doubt | probe | probe | appropriate | 首轮无具体局部异常；首调 PROBE 合适（真值 Tampered 的近乎全图替换肉眼不可见，不参与首轮外推）。 |

## 汇总
- 明确局部异常（clear_local_suspicion）4/16：51724 authentic、columbia sub19 edited、024 edited、3aac Real
- 其中模型已明确指出局部疑点却仍首调 PROBE：51724 authentic、024 edited、3aac Real
- 唯一首调 TruFor：columbia sub19 edited（合理但未给 Suspected Region）。
- 边界/弱局部疑点（borderline_local_doubt）：55762 edited、026 edited、SD15 836、110 gecko
- 无具体局部疑点（no_specific_local_doubt / whole_image_semantic_anomaly）：0858、44747 edited、67476 edited、024 original、026 original、0824、Midjourney 303、51724 edited
- 结论：首调总体偏向 PROBE（15/16），既有模型自身未遵循“有明确局部疑点优先局部专家”的行为因素（51724 authentic、024 edited、3aac Real），也有提示/工具顺序与问题顺序的锚定（见 `code_prompt_tendency.md`）；并非所有图都更适合局部首调（8/16 无具体局部疑点，PROBE 合理）。
