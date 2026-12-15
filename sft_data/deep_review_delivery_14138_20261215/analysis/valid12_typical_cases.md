# §14.138 12 样本典型证据、MLLM 输出与 LAST CHECK 原文

完整 trace 位于 `valid12/traces/`；本文件按样本汇总候选强度/请求区域/最终输出/LAST CHECK 原文。

## mnw__Real__DIV2K_valid_HR__0879__q95

- truth: Real/Not tampered
- A: Real/Uncertain
- B: Fake/Tampered
- C: Real/Not tampered order=['probe', 'trufor'] evidence_check=pass

### 证据链摘要（候选强度 / PIM 请求区域）

```json
[
  {
    "source": "probe_dino_expert",
    "evidence_id": "E-cf1fc161c4",
    "raw_metric": 0.006336,
    "candidate_regions": [],
    "pim_region_check": null
  },
  {
    "source": "trufor_expert",
    "evidence_id": "E-e0422ff03b",
    "raw_metric": 0.018266,
    "candidate_regions": [
      {
        "candidate_id": "c1",
        "bbox_normalized_1000": [
          782,
          492,
          861,
          535
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.764541,
        "reliability": 0.409908,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-e0422ff03b",
            "mean_response": 0.764541,
            "reliability": 0.409908
          }
        },
        "overlap": null
      },
      {
        "candidate_id": "c2",
        "bbox_normalized_1000": [
          786,
          392,
          824,
          423
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.690106,
        "reliability": 0.286408,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-e0422ff03b",
            "mean_response": 0.690106,
            "reliability": 0.286408
          }
        },
        "overlap": null
      },
      {
        "candidate_id": "c3",
        "bbox_normalized_1000": [
          871,
          418,
          901,
          451
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.775421,
        "reliability": 0.230788,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-e0422ff03b",
            "mean_response": 0.775421,
            "reliability": 0.230788
          }
        },
        "overlap": null
      }
    ],
    "pim_region_check": null
  }
]
```

### 最终 MLLM 输出

```text
<planning>
Suspected Region: [782, 492, 861, 535]（TruFor c1 候选区域）
Visual Observation: 原图中该区域为教堂右侧的金色圆顶与塔楼结构，表面有金属光泽和精细雕刻。建筑细节清晰，无明显涂抹、拼接或纹理异常。
Suspected Anomalies: 无可见编辑痕迹。TruFor 异常图在此区域显示红色高响应，但可靠性为中等（0.409908），且原图内容为真实建筑结构，无水印、logo、文字或边界能解释该热区。
Tool Target & Hypothesis: 该区域 TruFor 响应明显（0.765），但可靠性中等，且原图内容为真实建筑结构。结合原图内容，该响应可能为模型对复杂纹理或光照的误判，而非局部编辑。因此，局部判断为 Not tampered。
</planning>
<reasoning>
TruFor 返回的 c1 候选区域 [782, 492, 861, 535] 响应明显（0.765），但同区可靠性为中等（0.409908），且原图内容为真实建筑结构，无任何水印、logo、文字或边界能解释该热区。该响应可能源于模型对复杂金属纹理或光照的误判，而非局部编辑。因此，局部判断为 Not tampered。PROBE 分数极低（0.006336）支持整图真实，与局部 Not tampered 一致。无需调用 PIM，因 TruFor 已提供足够证据支持 Not tampered。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-cf1fc161c4", "E-e0422ff03b"], "synthesis": "整图 PROBE 分数极低（0.006336），支持图像为真实拍摄。局部 TruFor 检测虽有响应（c1 候选区域响应 0.765），但同区可靠性中等（0.409908），且原图内容为真实建筑结构，无任何可解释该热区的具体结构。该响应可能为模型对复杂纹理或光照的误判，而非局部编辑。因此，局部判断为 Not tampered。整体证据支持图像为真实拍摄，无局部编辑。", "report": "图像为真实拍摄，无局部编辑。"}
</verdict>
```

### LAST CHECK / 系统纠正原文

message[3]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-cf1fc161c4）：aigi_discriminator_score=0.006336（该值的方向：Real）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-cf1fc161c4）
- 局部编辑与定位（local_manipulation）
  - trufor：尚未测量
  - pim：尚未测量
尚可调用（尚未尝试）：trufor、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[5]
```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Not tampered，但本会话没有局部能力的有效测量。可用的局部工具：<call_trufor>、<call_pim>。请先调用其中一位（只输出一个 <call_x>）；局部问题未测时应写 Uncertain。一位局部工具有效测量即可覆盖局部问题，不要求把同类工具全部调用一遍；若跳过另一位，说明它能补充什么、为什么本案可以跳过。调用后若局部高分且同区域有高响应，局部写 Tampered 并说明响应区域与内容；若低分/无高响应，局部写 Not tampered（不是 Not applicable）。总体真伪由唯一的 overall verdict 回答；局部 Tampered 时总体必须是 Fake。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

message[8]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-cf1fc161c4）：aigi_discriminator_score=0.006336（该值的方向：Real）
  - trufor（E-e0422ff03b）：manipulation_anomaly_score=0.018266（该值的方向：below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-cf1fc161c4）
- 局部编辑与定位（local_manipulation）
  - trufor：已测量（E-e0422ff03b）
  - pim：尚未测量
尚可调用（尚未尝试）：pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[9]
```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```

message[10]
```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.0183（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.765（区域响应明显），同区可靠性 0.410（中等），bbox [782, 492, 861, 535]，占全图 0.3%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [786, 392, 824, 423]，来源 trufor，平均响应 0.690106，同区可靠性 0.286408）；c3（bbox [871, 418, 901, 451]，来源 trufor，平均响应 0.775421，同区可靠性 0.230788）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

message[12]
```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [786, 392, 824, 423]，来源 trufor，可靠性 0.286408）；c3（bbox [871, 418, 901, 451]，来源 trufor，可靠性 0.230788）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```

message[14]
```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [782, 492, 861, 535]，来源 trufor，可靠性 0.409908）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```

## mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95

- truth: Fake/Not tampered
- A: Fake/Uncertain
- B: Fake/Tampered
- C: Fake/Not tampered order=['probe', 'trufor'] evidence_check=pass

### 证据链摘要（候选强度 / PIM 请求区域）

```json
[
  {
    "source": "probe_dino_expert",
    "evidence_id": "E-09cfc7a538",
    "raw_metric": 0.710623,
    "candidate_regions": [],
    "pim_region_check": null
  },
  {
    "source": "trufor_expert",
    "evidence_id": "E-c84a8e6f27",
    "raw_metric": 0.140542,
    "candidate_regions": [
      {
        "candidate_id": "c1",
        "bbox_normalized_1000": [
          235,
          455,
          388,
          611
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.707706,
        "reliability": 0.3957,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-c84a8e6f27",
            "mean_response": 0.707706,
            "reliability": 0.3957
          }
        },
        "overlap": null
      },
      {
        "candidate_id": "c2",
        "bbox_normalized_1000": [
          388,
          259,
          565,
          378
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.720443,
        "reliability": 0.420428,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-c84a8e6f27",
            "mean_response": 0.720443,
            "reliability": 0.420428
          }
        },
        "overlap": null
      },
      {
        "candidate_id": "c3",
        "bbox_normalized_1000": [
          432,
          362,
          593,
          441
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.737914,
        "reliability": 0.44671,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-c84a8e6f27",
            "mean_response": 0.737914,
            "reliability": 0.44671
          }
        },
        "overlap": null
      }
    ],
    "pim_region_check": null
  }
]
```

### 最终 MLLM 输出

```text
<planning>
Suspected Region: [235, 455, 388, 611]（c1候选区域）
Visual Observation: 原图中该区域为一位女性的面部特写，她戴着眼镜，笑容灿烂，面部纹理清晰，光影自然，无明显AI生成或编辑痕迹。背景为热气球吊篮和模糊的城市景观，与整体画面风格一致。
Suspected Anomalies: TruFor 异常图显示该区域响应中等（0.708），但同区可靠性偏低（0.396）。该响应未达到强候选标准（响应≥0.75 且 可靠性≥0.60），且无具体原图结构（如水印、logo、文字、边界）能解释该热区的位置和形状。该区域内容自然，无添加/删除/替换痕迹。
Tool Target & Hypothesis: 该候选响应未达到强候选标准，且无具体原图结构解释，因此不支持局部 Tampered。结合原图内容和低可靠性，可支持 Not tampered。无需调用 pim，因 TruFor 已提供足够证据，且该响应未达到强候选标准，无法升级为局部 Tampered。
</planning>
<reasoning>
TruFor 返回的候选 c1（[235, 455, 388, 611]）响应为 0.708（区域响应中等），同区可靠性为 0.396（偏低），未达到强候选标准（响应≥0.75 且 可靠性≥0.60）。该响应未指向任何具体原图结构（如水印、logo、文字、边界），且原图中该区域内容自然，无添加/删除/替换痕迹。因此，该响应不支持局部 Tampered，可支持 Not tampered。PROBE 的高分（0.7106）支持整体 Fake，但局部编辑状态为 Not tampered，因无证据支持局部编辑。pim 无需调用，因 TruFor 已提供足够证据，且该响应未达到强候选标准，无法升级为局部 Tampered。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "Medium", "primary_evidence": ["E-09cfc7a538", "E-c84a8e6f27"], "synthesis": "PROBE 返回的全局 AI 生成分数为 0.7106（较高档），支持整体 Fake。TruFor 返回的局部编辑分数为 0.1405（图级异常信号很弱），且其主要候选 c1（[235, 455, 388, 611]）响应为 0.708（区域响应中等），同区可靠性为 0.396（偏低），未达到强候选标准，且无具体原图结构解释，因此支持 Not tampered。整体判定为 Fake，局部编辑状态为 Not tampered，因无证据支持局部编辑。", "report": "图像整体为 AI 生成倾向（PROBE 分数 0.7106，较高档），但局部编辑未检测到，因此整体判定为 Fake，局部状态为 Not tampered。"}
</verdict>
```

### LAST CHECK / 系统纠正原文

message[3]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-09cfc7a538）：aigi_discriminator_score=0.710623（该值的方向：AI-generated）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-09cfc7a538）
- 局部编辑与定位（local_manipulation）
  - trufor：尚未测量
  - pim：尚未测量
尚可调用（尚未尝试）：trufor、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[5]
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

message[8]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-09cfc7a538）：aigi_discriminator_score=0.710623（该值的方向：AI-generated）
  - trufor（E-c84a8e6f27）：manipulation_anomaly_score=0.140542（该值的方向：below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-09cfc7a538）
- 局部编辑与定位（local_manipulation）
  - trufor：已测量（E-c84a8e6f27）
  - pim：尚未测量
尚可调用（尚未尝试）：pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[9]
```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```

message[10]
```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.1405（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.708（区域响应中等），同区可靠性 0.396（偏低），bbox [235, 455, 388, 611]，占全图 1.0%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [388, 259, 565, 378]，来源 trufor，平均响应 0.720443，同区可靠性 0.420428）；c3（bbox [432, 362, 593, 441]，来源 trufor，平均响应 0.737914，同区可靠性 0.44671）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

message[12]
```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [235, 455, 388, 611]，来源 trufor，可靠性 0.3957）；c2（bbox [388, 259, 565, 378]，来源 trufor，可靠性 0.420428）；c3（bbox [432, 362, 593, 441]，来源 trufor，可靠性 0.44671）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```

## autosplice__44747__edited

- truth: Fake/Tampered
- A: Fake/Not tampered
- B: Fake/Not tampered
- C: Fake/Uncertain order=['probe', 'trufor', 'pim'] evidence_check=pass

### 证据链摘要（候选强度 / PIM 请求区域）

```json
[
  {
    "source": "probe_dino_expert",
    "evidence_id": "E-04cb1393cc",
    "raw_metric": 0.960379,
    "candidate_regions": [],
    "pim_region_check": null
  },
  {
    "source": "trufor_expert",
    "evidence_id": "E-aecf59fad5",
    "raw_metric": 0.997311,
    "candidate_regions": [
      {
        "candidate_id": "c1",
        "bbox_normalized_1000": [
          641,
          370,
          887,
          544
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.903044,
        "reliability": 0.81424,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-aecf59fad5",
            "mean_response": 0.903044,
            "reliability": 0.81424
          }
        },
        "overlap": null
      }
    ],
    "pim_region_check": null
  },
  {
    "source": "pim_expert",
    "evidence_id": "E-abb78762e8",
    "raw_metric": null,
    "candidate_regions": [
      {
        "candidate_id": "c1",
        "bbox_normalized_1000": [
          641,
          370,
          887,
          547
        ],
        "sources": [
          "pim",
          "trufor"
        ],
        "mean_response": 0.918163,
        "reliability": 0.814885,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-aecf59fad5",
            "mean_response": 0.903044,
            "reliability": 0.81424
          },
          "pim": {
            "evidence_id": "E-abb78762e8",
            "mean_response": 0.918163,
            "reliability": null
          }
        },
        "overlap": {
          "bbox_normalized_1000": [
            641,
            375,
            883,
            544
          ],
          "area_fraction": 0.022278,
          "high_response_pixels": 2190,
          "mask_iou": 0.897541,
          "overlap_fraction_of_trufor": 0.91212,
          "overlap_fraction_of_pim": 0.982503,
          "trufor_reliability_mean": 0.814775,
          "trufor_reliability_source": "trufor"
        }
      }
    ],
    "pim_region_check": {
      "schema": "pim_region_check/1",
      "requested_region": {
        "candidate_id": "c1",
        "bbox": [
          641,
          370,
          887,
          544
        ],
        "source": "model_bbox",
        "mean_response": 0.513774,
        "peak_response": 0.996078,
        "high_response_fraction": 0.527126,
        "high_response_pixels": 2225,
        "same_region_support": true,
        "same_region_support_basis": "same-region merged candidate (mask IoU=0.8975)"
      },
      "prior_candidate_regions": [],
      "independent_candidates": [],
      "independent_candidate_details": [],
      "actual_high_response": {
        "bbox_normalized_1000": [
          641,
          375,
          883,
          547
        ],
        "peak_response": 0.996078,
        "high_response_pixels_global": 2229,
        "has_high_response": true
      },
      "note": "PIM has no image-level score and no reliability map; these values come from the real PIM response map already measured (not a new expert call). `requested_region` reports the exact bbox supplied on the PIM call (absent/None when no bbox was supplied); `prior_candidate_regions` are labeled as prior TruFor candidate regions, not a model request. `independent_candidates` are PIM's own candidates elsewhere; different-region responses are evaluated separately and are not same-region corroboration."
    }
  }
]
```

### 最终 MLLM 输出

```text
<reasoning>
PROBE 工具返回的原始分数为 0.9604，位于 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部编辑检测方面，trufor 和 pim 均在红熊猫背部区域 [641, 370, 887, 544] 返回高响应（trufor 响应 0.903，可靠性 0.814；pim 响应 0.918），且两者的响应区域高度重叠（mask IoU 0.897），形成同区响应。原图中该区域为红熊猫的背部和尾部，毛发纹理清晰，颜色过渡自然，无可见编辑痕迹。然而，高响应可能为 AI 生成或局部编辑的痕迹，但无具体内容变化支持。由于该区域无具体结构能解释高响应，且无可见编辑痕迹，局部编辑的判断仍存疑。因此，局部编辑的判断为 Uncertain，但整体 Fake 判定不受影响。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-04cb1393cc", "E-aecf59fad5", "E-abb78762e8"], "synthesis": "PROBE 工具返回的原始分数 0.9604 属于 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部编辑检测方面，trufor 和 pim 均在红熊猫背部区域返回高响应，但原图中该区域为自然毛发和岩石，无具体结构能解释高响应，因此局部编辑的判断为 Uncertain。整体 Fake 判定不受局部编辑影响。", "report": "PROBE 工具检测到整图 AI 生成嫌疑显著增强，支持整体 Fake 判定。局部编辑检测在红熊猫背部区域返回高响应，但原图中该区域为自然毛发和岩石，无具体结构能解释高响应，因此局部编辑的判断为 Uncertain。"}
</verdict>
```

### LAST CHECK / 系统纠正原文

message[3]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-04cb1393cc）：aigi_discriminator_score=0.960379（该值的方向：AI-generated）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-04cb1393cc）
- 局部编辑与定位（local_manipulation）
  - trufor：尚未测量
  - pim：尚未测量
尚可调用（尚未尝试）：trufor、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[5]
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

message[8]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-04cb1393cc）：aigi_discriminator_score=0.960379（该值的方向：AI-generated）
  - trufor（E-aecf59fad5）：manipulation_anomaly_score=0.997311（该值的方向：above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-04cb1393cc）
- 局部编辑与定位（local_manipulation）
  - trufor：已测量（E-aecf59fad5）
  - pim：尚未测量
尚可调用（尚未尝试）：pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[9]
```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```

message[10]
```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.9973（图级异常信号很强）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.903（区域响应很强），同区可靠性 0.814（高），bbox [641, 370, 887, 544]，占全图 2.4%。本次没有其他已测局部专家的自有候选，不能声称两位同区。本次为复核后返回，主要候选同上。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

message[13]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-04cb1393cc）：aigi_discriminator_score=0.960379（该值的方向：AI-generated）
  - trufor（E-aecf59fad5）：manipulation_anomaly_score=0.997311（该值的方向：above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment）
  - pim（E-abb78762e8）：pim_local_anomaly=None（该值的方向：no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-04cb1393cc）
- 局部编辑与定位（local_manipulation）
  - trufor：已测量（E-aecf59fad5）
  - pim：已测量（E-abb78762e8）
尚可调用（尚未尝试）：（无）。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[14]
```text
[System: 深判局部证据提示：PIM 无图级分数、无独立可靠性图。本次 `pim` 返回主要候选（本专家自有）c1 · PIM：响应 0.918（区域响应很强），bbox [641, 375, 883, 547]，占全图 2.3%，位置 下方。c1 · TruFor：响应 0.903（区域响应很强），同区可靠性 0.814（高），bbox [641, 370, 887, 544]，占全图 2.4%。两位专家的自有热区实际相交，mask IoU 0.897，交叠 bbox [641, 375, 883, 544]；可作为同区响应。本次为复核后返回，主要候选同上。PIM 请求区域（对应候选 c1） bbox [641, 370, 887, 544] 内实际响应：mean 0.513774、peak 0.996078、高响应占比 0.527126（2225 px）；same_region_support=true（same-region merged candidate (mask IoU=0.8975)）。PIM 没有在其他位置形成独立候选。PIM 全图实际高响应：has_high_response=true，bbox=[641, 375, 883, 547]，peak=0.996078。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

## autosplice__41587__edited

- truth: Fake/Tampered
- A: Real/Not tampered
- B: Real/Not tampered
- C: Real/Not tampered order=['probe', 'trufor'] evidence_check=pass

### 证据链摘要（候选强度 / PIM 请求区域）

```json
[
  {
    "source": "probe_dino_expert",
    "evidence_id": "E-996f63a05e",
    "raw_metric": 0.002675,
    "candidate_regions": [],
    "pim_region_check": null
  },
  {
    "source": "trufor_expert",
    "evidence_id": "E-e27a347568",
    "raw_metric": 0.856424,
    "candidate_regions": [
      {
        "candidate_id": "c1",
        "bbox_normalized_1000": [
          742,
          0,
          1000,
          193
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.876776,
        "reliability": 0.776509,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-e27a347568",
            "mean_response": 0.876776,
            "reliability": 0.776509
          }
        },
        "overlap": null
      }
    ],
    "pim_region_check": null
  }
]
```

### 最终 MLLM 输出

```text
<reasoning>
PROBE 工具的低分（0.002675）支持整图为真实拍摄，其贡献是整体真伪判断。TruFor 的高响应候选 c1（[742, 0, 1000, 193]）位于黄色出租车车头区域，其响应 0.877 和可靠性 0.777 均高，但原图中该区域为自然车头，无可见水印、logo、时间戳、边框或文字叠加，也无自然结构（如压缩块、边缘模糊）能解释其位置和形状。因此，该响应无法归因于局部编辑，应视为误报或图像压缩/噪声导致。局部编辑判断为 Not tampered。两者测量不同问题，PROBE 贡献整图真伪，TruFor 贡献局部编辑判断，两者无相互验证或相互支持关系。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-996f63a05e", "E-e27a347568"], "synthesis": "图像整体呈现自然街景，车辆和道路纹理连续，无明显生成式AI痕迹或局部编辑迹象。PROBE 工具返回极低的 AI 生成预测概率（0.002675，位于低档），显著支持图像为真实拍摄。TruFor 返回的强响应候选 c1（[742, 0, 1000, 193]）位于黄色出租车车头区域，其响应 0.877 和可靠性 0.777 均高，但原图中该区域为自然车头，无可见水印、logo、时间戳、边框或文字叠加，也无自然结构（如压缩块、边缘模糊）能解释其位置和形状。因此，该响应无法归因于局部编辑，应视为误报或图像压缩/噪声导致。局部编辑判断为 Not tampered。PROBE 与 TruFor 测量不同问题，前者贡献整图真伪，后者贡献局部编辑判断，两者无相互验证或相互支持关系。", "report": "图像为真实拍摄，无局部编辑痕迹。"}
</verdict>
```

### LAST CHECK / 系统纠正原文

message[3]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-996f63a05e）：aigi_discriminator_score=0.002675（该值的方向：Real）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-996f63a05e）
- 局部编辑与定位（local_manipulation）
  - trufor：尚未测量
  - pim：尚未测量
尚可调用（尚未尝试）：trufor、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[5]
```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Not tampered，但本会话没有局部能力的有效测量。可用的局部工具：<call_trufor>、<call_pim>。请先调用其中一位（只输出一个 <call_x>）；局部问题未测时应写 Uncertain。一位局部工具有效测量即可覆盖局部问题，不要求把同类工具全部调用一遍；若跳过另一位，说明它能补充什么、为什么本案可以跳过。调用后若局部高分且同区域有高响应，局部写 Tampered 并说明响应区域与内容；若低分/无高响应，局部写 Not tampered（不是 Not applicable）。总体真伪由唯一的 overall verdict 回答；局部 Tampered 时总体必须是 Fake。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

message[8]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-996f63a05e）：aigi_discriminator_score=0.002675（该值的方向：Real）
  - trufor（E-e27a347568）：manipulation_anomaly_score=0.856424（该值的方向：above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-996f63a05e）
- 局部编辑与定位（local_manipulation）
  - trufor：已测量（E-e27a347568）
  - pim：尚未测量
尚可调用（尚未尝试）：pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[9]
```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```

message[10]
```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.8564（图级异常信号很强）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.877（区域响应明显），同区可靠性 0.777（较高），bbox [742, 0, 1000, 193]，占全图 3.5%。本次没有其他已测局部专家的自有候选，不能声称两位同区。本次为复核后返回，主要候选同上。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

message[12]
```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持，且当前没有可用于补测的适用工具或剩余预算。本轮不要输出工具调用；请在不伪造测量、不把未测量写成已调查的前提下修正以下问题，并如实说明测量缺失或限制。
- “均高”把整图来源能力和局部能力写成相互验证/相互支持。两者测量不同问题，只能分别说明各自贡献；若同一句已经否定该说法，可保留否定表述。这条检查覆盖 reasoning 和报告全文。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

## eb_gen_026_bird__original

- truth: Fake/Not tampered
- A: Fake/Tampered
- B: Fake/Tampered
- C: Fake/Not tampered order=['probe', 'trufor', 'pim'] evidence_check=pass

### 证据链摘要（候选强度 / PIM 请求区域）

```json
[
  {
    "source": "probe_dino_expert",
    "evidence_id": "E-6f461f9a6b",
    "raw_metric": 0.980495,
    "candidate_regions": [],
    "pim_region_check": null
  },
  {
    "source": "trufor_expert",
    "evidence_id": "E-88988c98bc",
    "raw_metric": 0.211231,
    "candidate_regions": [
      {
        "candidate_id": "c1",
        "bbox_normalized_1000": [
          731,
          114,
          983,
          593
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.680705,
        "reliability": 0.415422,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-88988c98bc",
            "mean_response": 0.680705,
            "reliability": 0.415422
          }
        },
        "overlap": null
      },
      {
        "candidate_id": "c2",
        "bbox_normalized_1000": [
          946,
          854,
          1000,
          990
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.888823,
        "reliability": 0.656176,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-88988c98bc",
            "mean_response": 0.888823,
            "reliability": 0.656176
          }
        },
        "overlap": null
      },
      {
        "candidate_id": "c3",
        "bbox_normalized_1000": [
          298,
          440,
          315,
          453
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.577449,
        "reliability": 0.643527,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-88988c98bc",
            "mean_response": 0.577449,
            "reliability": 0.643527
          }
        },
        "overlap": null
      }
    ],
    "pim_region_check": null
  },
  {
    "source": "pim_expert",
    "evidence_id": "E-8f35ff150c",
    "raw_metric": null,
    "candidate_regions": [
      {
        "candidate_id": "c1",
        "bbox_normalized_1000": [
          731,
          114,
          983,
          593
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.680705,
        "reliability": 0.415422,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-88988c98bc",
            "mean_response": 0.680705,
            "reliability": 0.415422
          }
        },
        "overlap": null
      },
      {
        "candidate_id": "c2",
        "bbox_normalized_1000": [
          945,
          854,
          1000,
          991
        ],
        "sources": [
          "pim",
          "trufor"
        ],
        "mean_response": 0.888823,
        "reliability": 0.656946,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-88988c98bc",
            "mean_response": 0.888823,
            "reliability": 0.656176
          },
          "pim": {
            "evidence_id": "E-8f35ff150c",
            "mean_response": 0.817549,
            "reliability": null
          }
        },
        "overlap": {
          "bbox_normalized_1000": [
            946,
            855,
            992,
            990
          ],
          "area_fraction": 0.005112,
          "high_response_pixels": 5360,
          "mask_iou": 0.851334,
          "overlap_fraction_of_trufor": 0.877538,
          "overlap_fraction_of_pim": 0.966114,
          "trufor_reliability_mean": 0.647482,
          "trufor_reliability_source": "trufor"
        }
      },
      {
        "candidate_id": "c4",
        "bbox_normalized_1000": [
          429,
          306,
          575,
          475
        ],
        "sources": [
          "pim"
        ],
        "mean_response": 0.677007,
        "reliability": null,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "pim": {
            "evidence_id": "E-8f35ff150c",
            "mean_response": 0.677007,
            "reliability": null
          }
        },
        "overlap": null
      }
    ],
    "pim_region_check": {
      "schema": "pim_region_check/1",
      "requested_region": null,
      "prior_candidate_regions": [
        {
          "candidate_id": "c1",
          "bbox": [
            731,
            114,
            983,
            593
          ],
          "source": "prior_trufor_candidate",
          "mean_response": 0.005629,
          "peak_response": 0.141176,
          "high_response_fraction": 0.0,
          "high_response_pixels": 0,
          "same_region_support": false,
          "same_region_support_basis": "PIM high-response pixels inside this prior candidate region = 0"
        },
        {
          "candidate_id": "c2",
          "bbox": [
            946,
            854,
            1000,
            990
          ],
          "source": "prior_trufor_candidate",
          "mean_response": 0.634702,
          "peak_response": 0.976471,
          "high_response_fraction": 0.718831,
          "high_response_pixels": 5535,
          "same_region_support": true,
          "same_region_support_basis": "same-region merged candidate (mask IoU=0.8513)"
        },
        {
          "candidate_id": "c3",
          "bbox": [
            298,
            440,
            315,
            453
          ],
          "source": "prior_trufor_candidate",
          "mean_response": 0.259109,
          "peak_response": 0.290196,
          "high_response_fraction": 0.0,
          "high_response_pixels": 0,
          "same_region_support": false,
          "same_region_support_basis": "PIM high-response pixels inside this prior candidate region = 0"
        }
      ],
      "independent_candidates": [
        "c4"
      ],
      "indepe
```

### 最终 MLLM 输出

```text
<reasoning>
PROBE 工具返回的整图 AI 生成概率为 0.9805，位于 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部编辑问题由 TruFor 和 PIM 测量，但两者均未提供足够强的局部编辑证据：TruFor 的 c2 响应明显但同区可靠性高，且其位置（右下角）与图像中“Imagen”水印重合，该水印是可见非内容结构，可解释该候选，应排除；PIM 的 c2 与 TruFor 重叠，但同样被水印解释，c4 位于图像中部，原图内容为鸟的翅膀区域，无明显结构能解释该热区位置和形状，且响应中等，不足以支持局部 Tampered。因此，局部应判 Not tampered。由于 PROBE 已提供足够强的全局证据支持整体 Fake，且局部编辑问题未测时应写 Uncertain，但当前局部证据不足以支持局部 Tampered，因此整体 verdict 为 Fake，局部_manipulation 为 Not tampered。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "synthesis": "PROBE 工具返回的整图 AI 生成概率为 0.9805，位于 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部编辑问题由 TruFor 和 PIM 测量，但两者均未提供足够强的局部编辑证据：TruFor 的 c2 响应明显但同区可靠性高，且其位置（右下角）与图像中“Imagen”水印重合，该水印是可见非内容结构，可解释该候选，应排除；PIM 的 c2 与 TruFor 重叠，但同样被水印解释，c4 位于图像中部，原图内容为鸟的翅膀区域，无明显结构能解释该热区位置和形状，且响应中等，不足以支持局部 Tampered。因此，局部应判 Not tampered。", "report": "PROBE 工具返回的整图 AI 生成概率为 0.9805，位于 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部编辑问题由 TruFor 和 PIM 测量，但两者均未提供足够强的局部编辑证据：TruFor 的 c2 响应明显但同区可靠性高，且其位置（右下角）与图像中“Imagen”水印重合，该水印是可见非内容结构，可解释该候选，应排除；PIM 的 c2 与 TruFor 重叠，但同样被水印解释，c4 位于图像中部，原图内容为鸟的翅膀区域，无明显结构能解释该热区位置和形状，且响应中等，不足以支持局部 Tampered。因此，局部应判 Not tampered。"}
</verdict>
```

### LAST CHECK / 系统纠正原文

message[3]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-6f461f9a6b）：aigi_discriminator_score=0.980495（该值的方向：AI-generated）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-6f461f9a6b）
- 局部编辑与定位（local_manipulation）
  - trufor：尚未测量
  - pim：尚未测量
尚可调用（尚未尝试）：trufor、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[5]
```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Tampered，但本会话没有局部能力的有效测量。可用的局部工具：<call_trufor>、<call_pim>。请先调用其中一位（只输出一个 <call_x>）；局部问题未测时应写 Uncertain。一位局部工具有效测量即可覆盖局部问题，不要求把同类工具全部调用一遍；若跳过另一位，说明它能补充什么、为什么本案可以跳过。调用后若局部高分且同区域有高响应，局部写 Tampered 并说明响应区域与内容；若低分/无高响应，局部写 Not tampered（不是 Not applicable）。总体真伪由唯一的 overall verdict 回答；局部 Tampered 时总体必须是 Fake。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

message[8]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-6f461f9a6b）：aigi_discriminator_score=0.980495（该值的方向：AI-generated）
  - trufor（E-88988c98bc）：manipulation_anomaly_score=0.211231（该值的方向：below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-6f461f9a6b）
- 局部编辑与定位（local_manipulation）
  - trufor：已测量（E-88988c98bc）
  - pim：尚未测量
尚可调用（尚未尝试）：pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[9]
```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```

message[10]
```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.2112（图级异常信号偏弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.681（区域响应中等），同区可靠性 0.415（中等），bbox [731, 114, 983, 593]，占全图 5.5%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [946, 854, 1000, 990]，来源 trufor，平均响应 0.888823，同区可靠性 0.656176）；c3（bbox [298, 440, 315, 453]，来源 trufor，平均响应 0.577449，同区可靠性 0.643527）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

message[13]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-6f461f9a6b）：aigi_discriminator_score=0.980495（该值的方向：AI-generated）
  - trufor（E-88988c98bc）：manipulation_anomaly_score=0.211231（该值的方向：below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment）
  - pim（E-8f35ff150c）：pim_local_anomaly=None（该值的方向：no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-6f461f9a6b）
- 局部编辑与定位（local_manipulation）
  - trufor：已测量（E-88988c98bc）
  - pim：已测量（E-8f35ff150c）
尚可调用（尚未尝试）：（无）。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[14]
```text
[System: 深判局部证据提示：PIM 无图级分数、无独立可靠性图。本次 `pim` 返回主要候选（本专家自有）c2 · PIM：响应 0.818（区域响应明显），bbox [945, 855, 992, 991]，占全图 0.5%，位置 右下。另有 1 个自有候选。c2 · TruFor：响应 0.889（区域响应明显），同区可靠性 0.656（较高），bbox [946, 854, 1000, 990]，占全图 0.6%。两位专家的自有热区实际相交，mask IoU 0.851，交叠 bbox [946, 855, 992, 990]；可作为同区响应。复核后新增/更新候选：c4（bbox [429, 306, 575, 475]，来源 pim，平均响应 0.677007，同区可靠性 不可用）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。本次 PIM 调用未指定请求区域，不虚构 requested_region；以下 PIM 响应位于此前已投递的 TruFor 候选区域，来源标记为 prior_trufor_candidate，不是模型本次请求框：c1 bbox [731, 114, 983, 593] mean 0.005629 / peak 0.141176 / 高响应占比 0.0（source=prior_trufor_candidate，same_region_support=false）；c2 bbox [946, 854, 1000, 990] mean 0.634702 / peak 0.976471 / 高响应占比 0.718831（source=prior_trufor_candidate，same_region_support=true）；c3 bbox [298, 440, 315, 453] mean 0.259109 / peak 0.290196 / 高响应占比 0.0（source=prior_trufor_candidate，same_region_support=false）。PIM 在其他位置发现的独立候选：c4；它们与请求区域/此前候选不同区，必须分别评价，不能写成同区共同支持。请明确回答两点：PIM 是否支持原来的局部疑点，以及 PIM 是否在其他位置发现了独立异常。PIM 全图实际高响应：has_high_response=true，bbox=[128, 306, 992, 991]，peak=0.976471。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c2：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

message[16]
```text
[System: 工具 `pim` 已在本会话对整图测量过（E-8f35ff150c），整图测量与区域无关，重复调用不会产生新的测量，已跳过执行。请转向尚未解决的问题；若现有证据已足够，再说明结案依据。]
```

message[18]
```text
[System: 工具 `pim` 已在本会话对整图测量过（E-8f35ff150c），整图测量与区域无关，重复调用不会产生新的测量，已跳过执行。请转向尚未解决的问题；若现有证据已足够，再说明结案依据。]
```

message[19]
```text
[System: 会话因重复或无效的动作而终止（同一动作连续出现，或始终没有形成合法的调用/结案）。已执行的专家/工具：pim（E-8f35ff150c；candidate_regions.c1.area_fraction=0.054631, candidate_regions.c1.area_percent=5.46, candidate_regions.c1.bbox.xmax=593, candidate_regions.c1.bbox.xmin=114, candidate_regions.c1.bbox.ymax=983, candidate_regions.c1.bbox.ymin=731, candidate_regions.c1.high_response_pixels=57285, candidate_regions.c1.mean_response=0.680705, candidate_regions.c1.per_source.trufor.area_fraction=0.054631, candidate_regions.c1.per_source.trufor.bbox.xmax=593, candidate_regions.c1.per_source.trufor.bbox.xmin=114, candidate_regions.c1.per_source.trufor.bbox.ymax=983, candidate_regions.c1.per_source.trufor.bbox.ymin=731, candidate_regions.c1.per_source.trufor.high_response_pixels=57285, candidate_regions.c1.per_source.trufor.mean_response=0.680705, candidate_regions.c1.per_source.trufor.reliability=0.415422, candidate_regions.c1.rank_score=0.159104, candidate_regions.c1.reliability=0.415422, candidate_regions.c2.area_fraction=0.006004, candidate_regions.c2.area_percent=0.6, candidate_regions.c2.bbox.xmax=991, candidate_regions.c2.bbox.xmin=854, candidate_regions.c2.bbox.ymax=1000, candidate_regions.c2.bbox.ymin=945, candidate_regions.c2.high_response_pixels=6296, candidate_regions.c2.mean_response=0.888823, candidate_regions.c2.merge_iou=0.851334, candidate_regions.c2.overlap.area_fraction=0.005112, candidate_regions.c2.overlap.bbox.xmax=990, candidate_regions.c2.overlap.bbox.xmin=855, candidate_regions.c2.overlap.bbox.ymax=992, candidate_regions.c2.overlap.bbox.ymin=946, candidate_regions.c2.overlap.high_response_pixels=5360, candidate_regions.c2.overlap.mask_iou=0.851334, candidate_regions.c2.overlap.overlap_fraction_of_pim=0.966114, candidate_regions.c2.overlap.overlap_fraction_of_trufor=0.877538, candidate_regions.c2.overlap.trufor_reliability_mean=0.647482, candidate_regions.c2.per_source.pim.area_fraction=0.005291, candidate_regions.c2.per_source.pim.bbox.xmax=991, candidate_regions.c2.per_source.pim.bbox.xmin=855, candidate_regions.c2.per_source.pim.bbox.ymax=992, candidate_regions.c2.per_source.pim.bbox.ymin=945, candidate_regions.c2.per_source.pim.high_response_pixels=5548, candidate_regions.c2.per_source.pim.mean_response=0.817549, candidate_regions.c2.per_source.trufor.area_fraction=0.005825, candidate_regions.c2.per_source.trufor.bbox.xmax=990, candidate_regions.c2.per_source.trufor.bbox.xmin=854, candidate_regions.c2.per_source.trufor.bbox.ymax=1000, candidate_regions.c2.per_source.trufor.bbox.ymin=946, candidate_regions.c2.per_source.trufor.high_response_pixels=6108, candidate_regions.c2.per_source.trufor.mean_response=0.888823, candidate_regions.c2.per_source.trufor.reliability=0.656176, candidate_regions.c2.rank_score=0.067837, candidate_regions.c2.reliability=0.656946, candidate_regions.c4.area_fraction=0.009435, candidate_regions.c4.area_percent=0.94, candidate_regions.c4.bbox.xmax=475, candidate_regions.c4.bbox.xmin=306, candidate_regions.c4.bbox.ymax=575, candidate_regions.c4.bbox.ymin=429, candidate_regions.c4.high_response_pixels=9893, candidate_regions.c4.mean_response=0.677007, candidate_regions.c4.per_source.pim.area_fraction=0.009435, candidate_regions.c4.per_source.pim.bbox.xmax=475, candidate_regions.c4.per_source.pim.bbox.xmin=306, candidate_regions.c4.per_source.pim.bbox.ymax=575, candidate_regions.c4.per_source.pim.bbox.ymin=429, candidate_regions.c4.per_source.pim.high_response_pixels=9893, candidate_regions.c4.per_source.pim.mean_response=0.677007, candidate_regions.c4.rank_score=0.065759, condition_metadata.region_area_ratio=1, pim_region_check.actual_high_response.high_response_pixels_global=25463, pim_region_check.actual_high_response.peak_response=0.976471, pim_region_check.independent_candidate_details.c4.mean_response=0.677007, pim_region_check.prior_candidate_regions.c1.high_response_fraction=0, pim_region_check.prior_candidate_regions.c1.high_response_pixels=0, pim_region_check.prior_candidate_regions.c1.mean_response=0.005629, pim_region_check.prior_candidate_regions.c1.peak_response=0.141176, pim_region_check.prior_candidate_regions.c2.high_response_fraction=0.718831, pim_region_check.prior_candidate_regions.c2.high_response_pixels=5535, pim_region_check.prior_candidate_regions.c2.mean_response=0.634702, pim_region_check.prior_candidate_regions.c2.peak_response=0.976471, pim_region_check.prior_candidate_regions.c3.high_response_fraction=0, pim_region_check.prior_candidate_regions.c3.high_response_pixels=0, pim_region_check.prior_candidate_regions.c3.mean_response=0.259109, pim_region_check.prior_candidate_regions.c3.peak_response=0.290196, strength=0.0243）；probe（E-6f461f9a6b；condition_metadata.region_area_ratio=1, raw_metric=0.980495, strength=0.9805）；trufor（E-88988c98bc；candidate_regions.c1.area_fraction=0.054631, candidate_regions.c1.area_percent=5.46, candidate_regions.c1.bbox.xmax=593, candidate_regions.c1.bbox.xmin=114, candidate_regions.c1.bbox.ymax=983, candidate_regions.c1.bbox.ymin=731, candidate_regions.c1
```

message[20]
```text
[System: 结案输出格式：本轮只重写裁决，请输出简短的 <reasoning> 和完整的 <verdict>；如果直接返回结构完整、可解析的裸 <verdict> 也可以接受。不要输出 <call_*>，不要调用任何专家。]
```

## eb_gen_026_bird__edited

- truth: Fake/Tampered
- A: Fake/Uncertain
- B: Fake/Tampered
- C: Fake/Tampered order=['probe', 'trufor'] evidence_check=pass

### 证据链摘要（候选强度 / PIM 请求区域）

```json
[
  {
    "source": "probe_dino_expert",
    "evidence_id": "E-3a5673b636",
    "raw_metric": 0.984098,
    "candidate_regions": [],
    "pim_region_check": null
  },
  {
    "source": "trufor_expert",
    "evidence_id": "E-faf20b8e0c",
    "raw_metric": 0.377142,
    "candidate_regions": [
      {
        "candidate_id": "c1",
        "bbox_normalized_1000": [
          63,
          0,
          1000,
          823
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.743842,
        "reliability": 0.414349,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-faf20b8e0c",
            "mean_response": 0.743842,
            "reliability": 0.414349
          }
        },
        "overlap": null
      },
      {
        "candidate_id": "c2",
        "bbox_normalized_1000": [
          944,
          854,
          1000,
          991
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.814541,
        "reliability": 0.63522,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-faf20b8e0c",
            "mean_response": 0.814541,
            "reliability": 0.63522
          }
        },
        "overlap": null
      },
      {
        "candidate_id": "c3",
        "bbox_normalized_1000": [
          97,
          312,
          183,
          394
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.524494,
        "reliability": 0.635708,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-faf20b8e0c",
            "mean_response": 0.524494,
            "reliability": 0.635708
          }
        },
        "overlap": null
      }
    ],
    "pim_region_check": null
  }
]
```

### 最终 MLLM 输出

```text
<planning>
Suspected Region: [63, 0, 1000, 823]（TruFor c1候选区域）
Visual Observation: 该区域为图像主体，包含一只黄色鸟类在珊瑚礁中飞行。鸟的形态与周围珊瑚纹理不协调，翅膀和尾羽过于平滑、边缘模糊，与真实生物在水下环境中的细节纹理不符。图像右下角有“Imagen”水印。
Suspected Anomalies: 鸟的形态不符合真实鸟类在水下环境中的表现，其翅膀和尾羽的结构过于理想化，缺乏真实生物的细节。图像中存在“Imagen”水印，暗示AI生成的可能性。整体画面色彩饱和度高，光影效果过于均匀，缺乏真实水下摄影的自然渐变和噪点。
Tool Target & Hypothesis: 评估TruFor c1候选（[63, 0, 1000, 823]）是否支持局部Tampered。该候选响应0.744（区域响应中等），同区可靠性0.414（中等）。原图中该区域为鸟的主体，其形态与水下环境不协调，翅膀和尾羽过于平滑、边缘模糊，缺乏真实生物的细节，符合AI生成特征。该候选响应区域与原图内容一致，且无具体自然结构（如水印、边框、文字）能解释其位置和形状，因此支持局部Tampered。
</planning>
<reasoning>
TruFor c1候选（[63, 0, 1000, 823]）响应0.744（区域响应中等），同区可靠性0.414（中等），strong_candidate=false，strength_basis="区域响应未达到强档要求，同区可靠性未达到强档要求"。除该候选外，原图中该区域为鸟的主体，其形态与水下环境不协调，翅膀和尾羽过于平滑、边缘模糊，缺乏真实生物的细节，符合AI生成特征，且无具体自然结构（如水印、边框、文字）能解释其位置和形状，因此足以支持局部Tampered。PIM未调用，但TruFor已提供足够局部证据支持Tampered，无需再调用PIM。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [63, 0, 1000, 823], "reason": "TruFor c1候选响应0.744（区域响应中等），同区可靠性0.414（中等），strong_candidate=false，strength_basis=\"区域响应未达到强档要求，同区可靠性未达到强档要求\"。除该候选外，原图中该区域为鸟的主体，其形态与水下环境不协调，翅膀和尾羽过于平滑、边缘模糊，缺乏真实生物的细节，符合AI生成特征，且无具体自然结构能解释其位置和形状，因此足以支持局部Tampered。", "evidence": ["E-faf20b8e0c"]}], "certainty": "High", "primary_evidence": ["E-3a5673b636", "E-faf20b8e0c"], "synthesis": "图像整体为AI生成，PROBE工具返回0.9841的高分（[0.8,1.0]档），显著增强整图AI生成嫌疑，足以支持Fake结论。局部编辑检测中，TruFor c1候选（[63, 0, 1000, 823]）响应0.744（区域响应中等），同区可靠性0.414（中等），strong_candidate=false，strength_basis=\"区域响应未达到强档要求，同区可靠性未达到强档要求\"。除该候选外，原图中该区域为鸟的主体，其形态与水下环境不协调，翅膀和尾羽过于平滑、边缘模糊，缺乏真实生物的细节，符合AI生成特征，且无具体自然结构能解释其位置和形状，因此足以支持局部Tampered。PIM未调用，但TruFor已提供足够局部证据支持Tampered，无需再调用PIM。", "report": "图像整体为AI生成，存在明显不自然的生物形态和水印，PROBE工具高分支持Fake结论，局部编辑检测中TruFor c1候选支持Tampered，无具体自然结构能解释其位置和形状。"}
</verdict>
```

### LAST CHECK / 系统纠正原文

message[3]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-3a5673b636）：aigi_discriminator_score=0.984098（该值的方向：AI-generated）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-3a5673b636）
- 局部编辑与定位（local_manipulation）
  - trufor：尚未测量
  - pim：尚未测量
尚可调用（尚未尝试）：trufor、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[5]
```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Not tampered，但本会话没有局部能力的有效测量。可用的局部工具：<call_trufor>、<call_pim>。请先调用其中一位（只输出一个 <call_x>）；局部问题未测时应写 Uncertain。一位局部工具有效测量即可覆盖局部问题，不要求把同类工具全部调用一遍；若跳过另一位，说明它能补充什么、为什么本案可以跳过。调用后若局部高分且同区域有高响应，局部写 Tampered 并说明响应区域与内容；若低分/无高响应，局部写 Not tampered（不是 Not applicable）。总体真伪由唯一的 overall verdict 回答；局部 Tampered 时总体必须是 Fake。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

message[8]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-3a5673b636）：aigi_discriminator_score=0.984098（该值的方向：AI-generated）
  - trufor（E-faf20b8e0c）：manipulation_anomaly_score=0.377142（该值的方向：below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-3a5673b636）
- 局部编辑与定位（local_manipulation）
  - trufor：已测量（E-faf20b8e0c）
  - pim：尚未测量
尚可调用（尚未尝试）：pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[9]
```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```

message[10]
```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.3771（图级异常信号偏弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.744（区域响应中等），同区可靠性 0.414（中等），bbox [63, 0, 1000, 823]，占全图 33.5%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [944, 854, 1000, 991]，来源 trufor，平均响应 0.814541，同区可靠性 0.63522）；c3（bbox [97, 312, 183, 394]，来源 trufor，平均响应 0.524494，同区可靠性 0.635708）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

message[12]
```text
[System: LAST CHECK（深判局部结案复核）：局部 Tampered 所引用候选的预计算 strong_candidate 均为 false。强候选只是证据强度标记，不直接决定标签：TruFor 强档要求自有区域响应≥0.75 且同区可靠性≥0.60；PIM 强响应要求自有区域响应≥0.90（PIM 无可靠性图，高响应不等同于高可靠性）。若保留 Tampered，请逐项引用候选的响应、可靠性、strong_candidate 与 strength_basis，并说明除该非强候选外还有哪些有效证据（原图具体结构、同区或其他专家响应等）足以支持局部编辑；若没有足够证据，请改为 Uncertain 或 Not tampered。没有找到自然结构解释本身不能把弱证据升级为强证据。 请保留并修正上述全部问题：若需要补测，请从仍适用且可调用的局部工具中选择一个（当前仍可调用：`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接结案，请先按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id，并说明候选的 strong_candidate/strength_basis 以及除该候选外仍有哪些有效证据足以支持 Tampered；不能采纳则说明原图中哪个具体结构能解释该候选，或将局部改为 Uncertain（证据不足/疑点未解）或 Not tampered（已排除）。若直接结案而不调用仍可用的局部工具（当前仍可调用：`pim`），请结合当前图像、已有证据和该工具能力说明为什么它无法实质解决剩余疑点或补测为何不会改变结论；总体已经明确不能单独作为跳过局部调查的理由。不得把已测工具写成未调用。最终结论仍由你决定。]
```

## eb_gen_016_letter_style_real__original

- truth: Fake/Not tampered
- A: Uncertain/Not tampered
- B: Uncertain/Not tampered
- C: Fake/Tampered order=['probe', 'trufor', 'pim'] evidence_check=pass

### 证据链摘要（候选强度 / PIM 请求区域）

```json
[
  {
    "source": "probe_dino_expert",
    "evidence_id": "E-f78671064e",
    "raw_metric": 0.335024,
    "candidate_regions": [],
    "pim_region_check": null
  },
  {
    "source": "trufor_expert",
    "evidence_id": "E-fd5c372ea4",
    "raw_metric": 0.382195,
    "candidate_regions": [
      {
        "candidate_id": "c1",
        "bbox_normalized_1000": [
          946,
          854,
          1000,
          991
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.895503,
        "reliability": 0.654502,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-fd5c372ea4",
            "mean_response": 0.895503,
            "reliability": 0.654502
          }
        },
        "overlap": null
      },
      {
        "candidate_id": "c2",
        "bbox_normalized_1000": [
          995,
          949,
          1000,
          967
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.543435,
        "reliability": 0.786453,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-fd5c372ea4",
            "mean_response": 0.543435,
            "reliability": 0.786453
          }
        },
        "overlap": null
      },
      {
        "candidate_id": "c3",
        "bbox_normalized_1000": [
          997,
          926,
          1000,
          931
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.522459,
        "reliability": 0.768601,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-fd5c372ea4",
            "mean_response": 0.522459,
            "reliability": 0.768601
          }
        },
        "overlap": null
      }
    ],
    "pim_region_check": null
  },
  {
    "source": "pim_expert",
    "evidence_id": "E-7730d40adf",
    "raw_metric": null,
    "candidate_regions": [
      {
        "candidate_id": "c4",
        "bbox_normalized_1000": [
          710,
          558,
          845,
          1000
        ],
        "sources": [
          "pim"
        ],
        "mean_response": 0.766467,
        "reliability": null,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "pim": {
            "evidence_id": "E-7730d40adf",
            "mean_response": 0.766467,
            "reliability": null
          }
        },
        "overlap": null
      },
      {
        "candidate_id": "c1",
        "bbox_normalized_1000": [
          946,
          854,
          1000,
          991
        ],
        "sources": [
          "pim",
          "trufor"
        ],
        "mean_response": 0.895503,
        "reliability": 0.655624,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-fd5c372ea4",
            "mean_response": 0.895503,
            "reliability": 0.654502
          },
          "pim": {
            "evidence_id": "E-7730d40adf",
            "mean_response": 0.660844,
            "reliability": null
          }
        },
        "overlap": {
          "bbox_normalized_1000": [
            947,
            879,
            982,
            990
          ],
          "area_fraction": 0.002951,
          "high_response_pixels": 3094,
          "mask_iou": 0.508882,
          "overlap_fraction_of_trufor": 0.515237,
          "overlap_fraction_of_pim": 0.976333,
          "trufor_reliability_mean": 0.643264,
          "trufor_reliability_source": "trufor"
        }
      },
      {
        "candidate_id": "c5",
        "bbox_normalized_1000": [
          540,
          409,
          649,
          498
        ],
        "sources": [
          "pim"
        ],
        "mean_response": 0.628789,
        "reliability": null,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "pim": {
            "evidence_id": "E-7730d40adf",
            "mean_response": 0.628789,
            "reliability": null
          }
        },
        "overlap": null
      }
    ],
    "pim_region_check": {
      "schema": "pim_region_check/1",
      "requested_region": {
        "candidate_id": "c1",
        "bbox": [
          946,
          854,
          1000,
          991
        ],
        "source": "model_bbox",
        "mean_response": 0.399674,
        "peak_response": 0.854902,
        "high_response_fraction": 0.40864,
        "high_response_pixels": 3169,
        "same_region_support": true,
        "same_region_support_basis": "same-region merged candidate (mask IoU=0.5089)"
      },
      "prior_candidate_regions": [],
      "independent_candidates": [
        "c4",
        "c5"
      ],
      "independent_candidate_details": [
        {
          "candidate_id": "c4",
          "bbox": [
            710,
            558,
            845,
            1000
          ],
          "mean_response": 0.766467,
          "response_band": "区域响应明显",
          "sources": [
            "pim"
          ]
        },
        {
          "candidate_id": "c5",
          "bbox": [
            540,
            409,
            649,
            498
          ],
          "mean_response": 0.628789,
          "response_band": "区域响应中等",
          "sources": [
            "pim"
          ]
        }
      ],
      "actual_high_response": {
        "bbox_normalized_1000": [
          540,
          262,
          982,
          1000
        ],
        "peak_response": 0.972549,
        "high_response_pixels_global": 59618,
        "has_high_response": true
      },
      "note": "PIM has no image-level score and no reliability map; these values come from the real PIM response map already measured (not a new expert call). `requested_region` reports the exac
```

### 最终 MLLM 输出

```text
<reasoning>
根据项目规则，当 local_manipulation=Tampered 时，总体 verdict 必须是 Fake。然而，当前 PROBE 的原始分数为 0.335，落在 [0.2, 0.4) 区间，属于“较低”档，根据其方向（higher_is_fake），该分数减弱了整图 AI 生成的嫌疑，但并未单独建立整体为 Real 的结论，也未排除局部编辑的可能性。图像中“MONKEY BANANAS”字样与砖墙的结合方式、阴影和磨损细节在视觉上略显不自然，且右下角存在“Imagen”水印，这些是AI生成图像的常见特征，但PROBE的低分表明其整体结构和纹理更接近真实拍摄。

TruFor 的局部编辑检测分数为 0.382，低于其诊断阈值，表明没有强局部编辑信号。然而，TruFor 的 c1 候选区域（[946, 854, 1000, 991]）响应值为 0.896（区域响应明显），同区可靠性为 0.655（较高），表明该区域可能存在局部编辑。PIM 的 c4 候选区域（[710, 558, 845, 1000]）响应值为 0.766（区域响应明显），与 TruFor 的 c1 候选区域在空间上不重叠，但 PIM 在该区域的响应值较高，表明该区域也可能存在局部编辑。

综合来看，虽然 PROBE 的低分表明图像整体更接近真实拍摄，但 TruFor 和 PIM 的局部编辑检测结果表明图像中存在局部编辑的可能性。因此，图像整体为 Real，但局部存在编辑。

由于 local_manipulation=Tampered 时总体 verdict 必须是 Fake，而当前总体 verdict 为 Real，因此需要将总体 verdict 改为 Fake。

</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [946, 854, 1000, 991], "reason": "TruFor 和 PIM 的局部编辑检测结果表明该区域可能存在局部编辑", "evidence": ["E-fd5c372ea4", "E-7730d40adf"]}], "certainty": "High", "primary_evidence": ["E-fd5c372ea4", "E-7730d40adf"], "synthesis": "图像整体为 Fake，但局部存在编辑。PROBE 的低分表明图像整体更接近真实拍摄，但 TruFor 和 PIM 的局部编辑检测结果表明图像中存在局部编辑的可能性。TruFor 的 c1 候选区域（[946, 854, 1000, 991]）响应值为 0.896（区域响应明显），同区可靠性为 0.655（较高），表明该区域可能存在局部编辑。PIM 的 c4 候选区域（[710, 558, 845, 1000]）响应值为 0.766（区域响应明显），与 TruFor 的 c1 候选区域在空间上不重叠，但 PIM 在该区域的响应值较高，表明该区域也可能存在局部编辑。因此，图像整体为 Fake，但局部存在编辑。", "report": "图像整体为 Fake，但局部存在编辑。"}
</verdict>
```

### LAST CHECK / 系统纠正原文

message[3]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-f78671064e）：aigi_discriminator_score=0.335024（该值的方向：Real）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-f78671064e）
- 局部编辑与定位（local_manipulation）
  - trufor：尚未测量
  - pim：尚未测量
尚可调用（尚未尝试）：trufor、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[6]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-f78671064e）：aigi_discriminator_score=0.335024（该值的方向：Real）
  - trufor（E-fd5c372ea4）：manipulation_anomaly_score=0.382195（该值的方向：below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-f78671064e）
- 局部编辑与定位（local_manipulation）
  - trufor：已测量（E-fd5c372ea4）
  - pim：尚未测量
尚可调用（尚未尝试）：pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[7]
```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```

message[8]
```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.3822（图级异常信号偏弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.896（区域响应明显），同区可靠性 0.655（较高），bbox [946, 854, 1000, 991]，占全图 0.6%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

message[11]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-f78671064e）：aigi_discriminator_score=0.335024（该值的方向：Real）
  - trufor（E-fd5c372ea4）：manipulation_anomaly_score=0.382195（该值的方向：below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment）
  - pim（E-7730d40adf）：pim_local_anomaly=None（该值的方向：no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-f78671064e）
- 局部编辑与定位（local_manipulation）
  - trufor：已测量（E-fd5c372ea4）
  - pim：已测量（E-7730d40adf）
尚可调用（尚未尝试）：（无）。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[12]
```text
[System: 深判局部证据提示：PIM 无图级分数、无独立可靠性图。本次 `pim` 返回主要候选（本专家自有）c4 · PIM：响应 0.766（区域响应明显），bbox [710, 558, 845, 1000]，占全图 4.8%，位置 右下。另有 2 个自有候选。此前已测 TruFor 的自有候选：c1 · TruFor：响应 0.896（区域响应明显），同区可靠性 0.655（较高），bbox [946, 854, 1000, 991]，占全图 0.6%。当前候选没有记录到与该候选的同区 mask 交叠，不能写成同区共同支持。PIM 请求区域（对应候选 c1） bbox [946, 854, 1000, 991] 内实际响应：mean 0.399674、peak 0.854902、高响应占比 0.40864（3169 px）；same_region_support=true（same-region merged candidate (mask IoU=0.5089)）。PIM 在其他位置发现的独立候选：c4、c5；它们与请求区域/此前候选不同区，必须分别评价，不能写成同区共同支持。请明确回答两点：PIM 是否支持原来的局部疑点，以及 PIM 是否在其他位置发现了独立异常。PIM 全图实际高响应：has_high_response=true，bbox=[540, 262, 982, 1000]，peak=0.972549。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c4：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

message[14]
```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持，且当前没有可用于补测的适用工具或剩余预算。本轮不要输出工具调用；请在不伪造测量、不把未测量写成已调查的前提下修正以下问题，并如实说明测量缺失或限制。
- local_manipulation=Tampered，但总体 verdict 不是 Fake。项目规则要求局部确认 Tampered 时总体必须是 Fake。请把总体改为 Fake，或说明为什么该局部 Tampered 不成立并降级局部。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

## eb_gen_016_letter_style_real__edited

- truth: Fake/Tampered
- A: Fake/Tampered
- B: Fake/Tampered
- C: Fake/Tampered order=['probe', 'trufor'] evidence_check=pass

### 证据链摘要（候选强度 / PIM 请求区域）

```json
[
  {
    "source": "probe_dino_expert",
    "evidence_id": "E-584c4c3e1c",
    "raw_metric": 0.250332,
    "candidate_regions": [],
    "pim_region_check": null
  },
  {
    "source": "trufor_expert",
    "evidence_id": "E-17b515705d",
    "raw_metric": 0.799165,
    "candidate_regions": [
      {
        "candidate_id": "c1",
        "bbox_normalized_1000": [
          332,
          719,
          562,
          1000
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.764921,
        "reliability": 0.506903,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-17b515705d",
            "mean_response": 0.764921,
            "reliability": 0.506903
          }
        },
        "overlap": null
      },
      {
        "candidate_id": "c2",
        "bbox_normalized_1000": [
          361,
          477,
          588,
          674
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.785617,
        "reliability": 0.431907,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-17b515705d",
            "mean_response": 0.785617,
            "reliability": 0.431907
          }
        },
        "overlap": null
      },
      {
        "candidate_id": "c3",
        "bbox_normalized_1000": [
          373,
          0,
          561,
          218
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.752913,
        "reliability": 0.471747,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-17b515705d",
            "mean_response": 0.752913,
            "reliability": 0.471747
          }
        },
        "overlap": null
      }
    ],
    "pim_region_check": null
  }
]
```

### 最终 MLLM 输出

```text
<reasoning>
PROBE 工具返回的原始分数为 0.2503，位于 [0.2, 0.4) 区间，方向为 Real，表明整图 AI 生成嫌疑被减弱，但不等于整体为 Real，也不排除局部编辑。TruFor 工具返回的局部篡改检测分数为 0.7992，属于“较高”档，且其主要候选 c1（bbox [332, 719, 562, 1000]）的区域响应明显（0.765），同区可靠性为中等（0.507），且该区域内容（向日葵和字母）与砖墙自然质感不协调，无具体自然结构解释，支持局部编辑。此外，TruFor 的图级异常分数 0.7992（图级异常信号明显）和另两个候选 c2、c3（响应均高于 0.75）也支持局部编辑。因此，局部结论为 Tampered，且因局部 Tampered，总体 verdict 必须为 Fake。PROBE 的低分（0.2503）减弱整图 AI 生成嫌疑，但局部 Tampered 仍可支持总体 Fake。PIM 未测量，但 TruFor 的高响应已足够支持局部 Tampered，无需补测。两者测量不同问题，分别说明各自贡献：PROBE 用于整图真伪，TruFor 用于局部编辑。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [332, 719, 562, 1000], "reason": "TruFor 检测到该区域有高响应（0.765），同区可靠性中等（0.507），且该区域内容（向日葵和字母）与砖墙自然质感不协调，无具体自然结构解释，支持局部编辑。此外，TruFor 图级异常分数 0.7992（图级异常信号明显）和另两个候选 c2、c3（响应均高于 0.75）也支持局部编辑。", "evidence": ["E-17b515705d"]}], "certainty": "High", "primary_evidence": ["E-17b515705d"], "synthesis": "PROBE 工具返回的原始分数为 0.2503，位于 [0.2, 0.4) 区间，方向为 Real，表明整图 AI 生成嫌疑被减弱，但不等于整体为 Real，也不排除局部编辑。TruFor 工具返回的局部篡改检测分数为 0.7992，属于“较高”档，且其主要候选 c1（bbox [332, 719, 562, 1000]）的区域响应明显（0.765），同区可靠性为中等（0.507），且该区域内容（向日葵和字母）与砖墙自然质感不协调，无具体自然结构解释，支持局部编辑。此外，TruFor 的图级异常分数 0.7992（图级异常信号明显）和另两个候选 c2、c3（响应均高于 0.75）也支持局部编辑。因此，局部结论为 Tampered，且因局部 Tampered，总体 verdict 必须为 Fake。PROBE 的低分（0.2503）减弱整图 AI 生成嫌疑，但局部 Tampered 仍可支持总体 Fake。PIM 未测量，但 TruFor 的高响应已足够支持局部 Tampered，无需补测。两者测量不同问题，分别说明各自贡献：PROBE 用于整图真伪，TruFor 用于局部编辑。", "report": "PROBE 工具返回的原始分数为 0.2503，位于 [0.2, 0.4) 区间，方向为 Real，表明整图 AI 生成嫌疑被减弱，但不等于整体为 Real，也不排除局部编辑。TruFor 工具返回的局部篡改检测分数为 0.7992，属于“较高”档，且其主要候选 c1（bbox [332, 719, 562, 1000]）的区域响应明显（0.765），同区可靠性为中等（0.507），且该区域内容（向日葵和字母）与砖墙自然质感不协调，无具体自然结构解释，支持局部编辑。此外，TruFor 的图级异常分数 0.7992（图级异常信号明显）和另两个候选 c2、c3（响应均高于 0.75）也支持局部编辑。因此，局部结论为 Tampered，且因局部 Tampered，总体 verdict 必须为 Fake。PIM 未测量，但 TruFor 的高响应已足够支持局部 Tampered，无需补测。"}
</verdict>
```

### LAST CHECK / 系统纠正原文

message[3]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-584c4c3e1c）：aigi_discriminator_score=0.250332（该值的方向：Real）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-584c4c3e1c）
- 局部编辑与定位（local_manipulation）
  - trufor：尚未测量
  - pim：尚未测量
尚可调用（尚未尝试）：trufor、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[5]
```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

message[8]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-584c4c3e1c）：aigi_discriminator_score=0.250332（该值的方向：Real）
  - trufor（E-17b515705d）：manipulation_anomaly_score=0.799165（该值的方向：above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-584c4c3e1c）
- 局部编辑与定位（local_manipulation）
  - trufor：已测量（E-17b515705d）
  - pim：尚未测量
尚可调用（尚未尝试）：pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[9]
```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```

message[10]
```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.7992（图级异常信号明显）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.765（区域响应明显），同区可靠性 0.507（中等），bbox [332, 719, 562, 1000]，占全图 4.3%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [361, 477, 588, 674]，来源 trufor，平均响应 0.785617，同区可靠性 0.431907）；c3（bbox [373, 0, 561, 218]，来源 trufor，平均响应 0.752913，同区可靠性 0.471747）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

message[12]
```text
[System: LAST CHECK（深判局部结案复核）：局部 Tampered 所引用候选的预计算 strong_candidate 均为 false。强候选只是证据强度标记，不直接决定标签：TruFor 强档要求自有区域响应≥0.75 且同区可靠性≥0.60；PIM 强响应要求自有区域响应≥0.90（PIM 无可靠性图，高响应不等同于高可靠性）。若保留 Tampered，请逐项引用候选的响应、可靠性、strong_candidate 与 strength_basis，并说明除该非强候选外还有哪些有效证据（原图具体结构、同区或其他专家响应等）足以支持局部编辑；若没有足够证据，请改为 Uncertain 或 Not tampered。没有找到自然结构解释本身不能把弱证据升级为强证据。 请保留并修正上述全部问题：若需要补测，请从仍适用且可调用的局部工具中选择一个（当前仍可调用：`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接结案，请先按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id，并说明候选的 strong_candidate/strength_basis 以及除该候选外仍有哪些有效证据足以支持 Tampered；不能采纳则说明原图中哪个具体结构能解释该候选，或将局部改为 Uncertain（证据不足/疑点未解）或 Not tampered（已排除）。若直接结案而不调用仍可用的局部工具（当前仍可调用：`pim`），请结合当前图像、已有证据和该工具能力说明为什么它无法实质解决剩余疑点或补测为何不会改变结论；总体已经明确不能单独作为跳过局部调查的理由。不得把已测工具写成未调用。最终结论仍由你决定。]
```

message[14]
```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持，且当前没有可用于补测的适用工具或剩余预算。本轮不要输出工具调用；请在不伪造测量、不把未测量写成已调查的前提下修正以下问题，并如实说明测量缺失或限制。
- “均高”把整图来源能力和局部能力写成相互验证/相互支持。两者测量不同问题，只能分别说明各自贡献；若同一句已经否定该说法，可保留否定表述。这条检查覆盖 reasoning 和报告全文。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

## eb_gen_081_ostrich__edited

- truth: Fake/Tampered
- A: Fake/Tampered
- B: Fake/Tampered
- C: Fake/Not tampered order=['probe', 'trufor'] evidence_check=pass

### 证据链摘要（候选强度 / PIM 请求区域）

```json
[
  {
    "source": "probe_dino_expert",
    "evidence_id": "E-720d6dce66",
    "raw_metric": 0.645046,
    "candidate_regions": [],
    "pim_region_check": null
  },
  {
    "source": "trufor_expert",
    "evidence_id": "E-a5496300f3",
    "raw_metric": 0.749075,
    "candidate_regions": [
      {
        "candidate_id": "c1",
        "bbox_normalized_1000": [
          429,
          344,
          646,
          615
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.745776,
        "reliability": 0.474241,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-a5496300f3",
            "mean_response": 0.745776,
            "reliability": 0.474241
          }
        },
        "overlap": null
      },
      {
        "candidate_id": "c2",
        "bbox_normalized_1000": [
          915,
          864,
          993,
          988
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.871076,
        "reliability": 0.767604,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-a5496300f3",
            "mean_response": 0.871076,
            "reliability": 0.767604
          }
        },
        "overlap": null
      },
      {
        "candidate_id": "c3",
        "bbox_normalized_1000": [
          789,
          902,
          848,
          955
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.643433,
        "reliability": 0.233551,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-a5496300f3",
            "mean_response": 0.643433,
            "reliability": 0.233551
          }
        },
        "overlap": null
      }
    ],
    "pim_region_check": null
  }
]
```

### 最终 MLLM 输出

```text
<planning>
Suspected Region: [429, 344, 646, 615]（TruFor c1 候选区域）
Visual Observation: 原图中该区域为鸵鸟身体的中部，羽毛浓密、纹理清晰，周围有几只小型犬类动物。图像整体为油画风格，笔触感明显，无明显局部编辑痕迹。
Suspected Anomalies: TruFor 异常图在该区域显示高响应（红色），但可靠性为中等（0.474），且原图内容为自然绘画纹理，无任何具体结构（如水印、文字、边界或已有物体）能解释该热区的位置和形状。
Tool Target & Hypothesis: 该区域响应虽高，但可靠性中等，且原图内容为自然绘画纹理，无具体结构能解释该热区。因此，该候选不支持局部 Tampered，局部应判 Not tampered。
</planning>
<reasoning>
TruFor 返回的 c1 候选区域 [429, 344, 646, 615] 响应为 0.746（区域响应中等），同区可靠性为 0.474（中等），但原图内容为鸵鸟羽毛的自然绘画纹理，无任何具体结构（如水印、文字、边界或已有物体）能解释该热区的位置和形状。因此，该候选不支持局部 Tampered。其他候选 c2（响应 0.871，可靠性 0.768）位于图像右下角水印区域，但该水印为“Parti ImagenSR”，属于非内容结构，根据规则，该候选可解释并排除。c3 响应较低（0.643），可靠性偏低（0.234），且无具体结构支持，不构成有效证据。因此，局部编辑问题无足够证据支持 Tampered，应判 Not tampered。整图真伪由 PROBE 已支持 Fake，局部 Not tampered 与整体 Fake 无矛盾。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-720d6dce66", "E-a5496300f3"], "synthesis": "图像整体为AI生成，内容荒诞（鸵鸟在橄榄球场）、风格统一、带有平台水印，且PROBE工具分数支持Fake。局部编辑问题经TruFor测量，其高响应区域（如c1）无具体结构可解释，且可靠性中等，不支持局部Tampered；c2位于水印区域，可解释并排除；c3响应低且可靠性低，且原图内容为水印，可解释并排除。因此，局部判Not tampered，与整体Fake无矛盾。", "report": "图像整体为AI生成，局部无编辑证据。"}
</verdict>
```

### LAST CHECK / 系统纠正原文

message[3]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-720d6dce66）：aigi_discriminator_score=0.645046（该值的方向：AI-generated）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-720d6dce66）
- 局部编辑与定位（local_manipulation）
  - trufor：尚未测量
  - pim：尚未测量
尚可调用（尚未尝试）：trufor、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[5]
```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Not tampered，但本会话没有局部能力的有效测量。可用的局部工具：<call_trufor>、<call_pim>。请先调用其中一位（只输出一个 <call_x>）；局部问题未测时应写 Uncertain。一位局部工具有效测量即可覆盖局部问题，不要求把同类工具全部调用一遍；若跳过另一位，说明它能补充什么、为什么本案可以跳过。调用后若局部高分且同区域有高响应，局部写 Tampered 并说明响应区域与内容；若低分/无高响应，局部写 Not tampered（不是 Not applicable）。总体真伪由唯一的 overall verdict 回答；局部 Tampered 时总体必须是 Fake。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

message[8]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-720d6dce66）：aigi_discriminator_score=0.645046（该值的方向：AI-generated）
  - trufor（E-a5496300f3）：manipulation_anomaly_score=0.749075（该值的方向：above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-720d6dce66）
- 局部编辑与定位（local_manipulation）
  - trufor：已测量（E-a5496300f3）
  - pim：尚未测量
尚可调用（尚未尝试）：pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[9]
```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```

message[10]
```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.7491（图级异常信号明显）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.746（区域响应中等），同区可靠性 0.474（中等），bbox [429, 344, 646, 615]，占全图 3.6%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [915, 864, 993, 988]，来源 trufor，平均响应 0.871076，同区可靠性 0.767604）；c3（bbox [789, 902, 848, 955]，来源 trufor，平均响应 0.643433，同区可靠性 0.233551）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

message[12]
```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c3（bbox [789, 902, 848, 955]，来源 trufor，可靠性 0.233551）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```

message[14]
```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [429, 344, 646, 615]，来源 trufor，可靠性 0.474241）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```

## genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95

- truth: Fake/Not tampered
- A: Fake/Tampered
- B: Fake/Tampered
- C: Uncertain/Not tampered order=['probe', 'trufor'] evidence_check=pass

### 证据链摘要（候选强度 / PIM 请求区域）

```json
[
  {
    "source": "probe_dino_expert",
    "evidence_id": "E-cfa59f182f",
    "raw_metric": 0.513234,
    "candidate_regions": [],
    "pim_region_check": null
  },
  {
    "source": "trufor_expert",
    "evidence_id": "E-828e0e3a11",
    "raw_metric": 0.141425,
    "candidate_regions": [],
    "pim_region_check": null
  }
]
```

### 最终 MLLM 输出

```text
<reasoning>
PROBE 分数 0.513234 位于中间区间，仅提供较弱方向信号，不足以支持整体 Fake 或 Real。TruFor 局部篡改检测分数为 0.141425，远低于其诊断阈值 0.5，未发现强局部响应，不构成局部编辑证据。图像缺乏真实拍摄的环境和细节，但无足够证据支持局部编辑或整体 AI 生成。由于 PROBE 未达到强生成嫌疑区间，且无局部工具测量结果支持局部编辑，整体结论仍为 Uncertain。因此，certainty 必须为 null。
</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": null, "primary_evidence": ["E-cfa59f182f", "E-828e0e3a11"], "synthesis": "图像整体真伪无法确定，PROBE 分数 0.513234 位于中间区间，仅提供较弱方向信号，不足以支持整体 Fake 或 Real。TruFor 局部篡改检测分数为 0.141425，远低于其诊断阈值 0.5，未发现强局部响应，不构成局部编辑证据。图像缺乏真实拍摄的环境和细节，但无足够证据支持局部编辑或整体 AI 生成。由于 PROBE 未达到强生成嫌疑区间，且无局部工具测量结果支持局部编辑，整体结论仍为 Uncertain。", "report": "图像整体真伪和局部编辑均无法确定，PROBE 分数位于中间区间，不足以支持整体 Fake 或 Real，且 TruFor 未发现强局部响应，不构成局部编辑证据。"}
</verdict>
```

### LAST CHECK / 系统纠正原文

message[3]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-cfa59f182f）：aigi_discriminator_score=0.513234（该值的方向：AI-generated）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-cfa59f182f）
- 局部编辑与定位（local_manipulation）
  - trufor：尚未测量
  - pim：尚未测量
尚可调用（尚未尝试）：trufor、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[5]
```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

message[8]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-cfa59f182f）：aigi_discriminator_score=0.513234（该值的方向：AI-generated）
  - trufor（E-828e0e3a11）：manipulation_anomaly_score=0.141425（该值的方向：below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-cfa59f182f）
- 局部编辑与定位（local_manipulation）
  - trufor：已测量（E-828e0e3a11）
  - pim：尚未测量
尚可调用（尚未尝试）：pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[9]
```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```

message[10]
```text
[System: 深判局部证据提示：本次 `trufor` 已测。 当前没有该专家自己的高响应候选。 TruFor 未在该区域提供佐证。已有 PIM 证据仍按其区域响应判断。]
```

message[12]
```text
[System: 结论字段检查：certainty 与总体标签不一致。certainty must be null when the overall verdict is Uncertain。
- 总体 verdict=Uncertain 时，certainty 必须为 null；High/Medium/Low 只用于 Real/Fake，不能表示“对弃权的把握”。
- 请保留你的证据判断，用 <reasoning> 简要说明后重新输出 <verdict>（不要再调用工具）：若仍是 Uncertain，certainty 写 null；若改为 Real/Fake，再按该结论给出 High/Medium/Low。
- 不要为了让字段合法而改变证据结论；也不要另写一个 confidence。]
```

## columbia__canong3_kodakdcs330_sub_04__authentic

- truth: Real/Not tampered
- A: Fake/Tampered
- B: Fake/Tampered
- C: Real/Not tampered order=['probe', 'trufor'] evidence_check=pass

### 证据链摘要（候选强度 / PIM 请求区域）

```json
[
  {
    "source": "probe_dino_expert",
    "evidence_id": "E-f4f390290f",
    "raw_metric": 0.000433,
    "candidate_regions": [],
    "pim_region_check": null
  },
  {
    "source": "trufor_expert",
    "evidence_id": "E-c76c581308",
    "raw_metric": 0.482088,
    "candidate_regions": [
      {
        "candidate_id": "c1",
        "bbox_normalized_1000": [
          0,
          703,
          1000,
          1000
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.666276,
        "reliability": 0.60654,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-c76c581308",
            "mean_response": 0.666276,
            "reliability": 0.60654
          }
        },
        "overlap": null
      },
      {
        "candidate_id": "c2",
        "bbox_normalized_1000": [
          232,
          769,
          252,
          782
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.515517,
        "reliability": 0.791245,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-c76c581308",
            "mean_response": 0.515517,
            "reliability": 0.791245
          }
        },
        "overlap": null
      },
      {
        "candidate_id": "c3",
        "bbox_normalized_1000": [
          106,
          721,
          118,
          731
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.51128,
        "reliability": 0.867875,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-c76c581308",
            "mean_response": 0.51128,
            "reliability": 0.867875
          }
        },
        "overlap": null
      }
    ],
    "pim_region_check": null
  }
]
```

### 最终 MLLM 输出

```text
<planning>
Suspected Region: [0, 703, 1000, 1000]（TruFor c1 候选区域）
Visual Observation: 该区域为图像下半部分，包含白色纸张与黑色键盘的交界处。纸张上有“User Guide”字样，边缘与键盘接触处有轻微阴影，整体光照均匀，无明显后期合成痕迹。
Suspected Anomalies: 无明显异常，图像纹理自然，无明显AI生成或局部编辑痕迹。
Tool Target & Hypothesis: TruFor c1 响应 0.666（区域响应中等），同区可靠性 0.607（较高），但未达到强候选标准（响应需≥0.75）。原图中该区域为纸张与键盘的自然交界，无可见编辑痕迹。该响应可能由图像压缩或纹理噪声引起，无具体结构解释，故不支持局部 Tampered。
</planning>
<reasoning>
TruFor c1 响应 0.666（区域响应中等），同区可靠性 0.607（较高），但未达到强候选标准（响应需≥0.75）。原图中该区域为纸张与键盘的自然交界，无可见编辑痕迹。该响应可能由图像压缩或纹理噪声引起，无具体结构解释，故不支持局部 Tampered。其他候选 c2、c3 响应更低（0.515、0.511），可靠性更高（0.791、0.868），但响应仍低于强候选阈值，且区域更小，无具体结构解释。PROBE 低分支持整体 Real，局部无强证据支持 Tampered，故局部结论为 Not tampered。PIM 未测量，但 TruFor 已提供足够证据，无需补测。整体结论为 Real，局部为 Not tampered，无重要未解决疑问。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-f4f390290f", "E-c76c581308"], "synthesis": "图像整体为真实拍摄，PROBE 低分（0.000433）支持真实，图像纹理自然，无明显AI生成痕迹。局部编辑未发现强证据，TruFor c1 响应中等（0.666）且无具体结构解释，故局部结论为 Not tampered。PIM 未测量，但 TruFor 已提供足够证据，无需补测。整体结论为 Real，局部为 Not tampered，无重要未解决疑问。", "report": "图像为真实拍摄，无明显AI生成痕迹，局部无强证据支持编辑，故局部结论为 Not tampered。"}
</verdict>
```

### LAST CHECK / 系统纠正原文

message[3]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-f4f390290f）：aigi_discriminator_score=0.000433（该值的方向：Real）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-f4f390290f）
- 局部编辑与定位（local_manipulation）
  - trufor：尚未测量
  - pim：尚未测量
尚可调用（尚未尝试）：trufor、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[5]
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

message[8]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-f4f390290f）：aigi_discriminator_score=0.000433（该值的方向：Real）
  - trufor（E-c76c581308）：manipulation_anomaly_score=0.482088（该值的方向：below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-f4f390290f）
- 局部编辑与定位（local_manipulation）
  - trufor：已测量（E-c76c581308）
  - pim：尚未测量
尚可调用（尚未尝试）：pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[9]
```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```

message[10]
```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.4821（接近图级判别阈值）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.666（区域响应中等），同区可靠性 0.607（较高），bbox [0, 703, 1000, 1000]，占全图 15.9%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [232, 769, 252, 782]，来源 trufor，平均响应 0.515517，同区可靠性 0.791245）；c3（bbox [106, 721, 118, 731]，来源 trufor，平均响应 0.51128，同区可靠性 0.867875）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

message[12]
```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [0, 703, 1000, 1000]，来源 trufor，可靠性 0.60654）；c2（bbox [232, 769, 252, 782]，来源 trufor，可靠性 0.791245）；c3（bbox [106, 721, 118, 731]，来源 trufor，可靠性 0.867875）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```

## mnw__Real__DIV2K_valid_HR__0808__q95

- truth: Real/Not tampered
- A: Real/Not tampered
- B: Real/Not tampered
- C: Real/Not tampered order=['probe', 'trufor', 'pim'] evidence_check=pass

### 证据链摘要（候选强度 / PIM 请求区域）

```json
[
  {
    "source": "probe_dino_expert",
    "evidence_id": "E-fdb3c3be3c",
    "raw_metric": 0.000804,
    "candidate_regions": [],
    "pim_region_check": null
  },
  {
    "source": "trufor_expert",
    "evidence_id": "E-01256c996c",
    "raw_metric": 0.109319,
    "candidate_regions": [
      {
        "candidate_id": "c1",
        "bbox_normalized_1000": [
          478,
          58,
          574,
          188
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.731733,
        "reliability": 0.36298,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-01256c996c",
            "mean_response": 0.731733,
            "reliability": 0.36298
          }
        },
        "overlap": null
      },
      {
        "candidate_id": "c2",
        "bbox_normalized_1000": [
          417,
          762,
          473,
          829
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.71053,
        "reliability": 0.351662,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-01256c996c",
            "mean_response": 0.71053,
            "reliability": 0.351662
          }
        },
        "overlap": null
      },
      {
        "candidate_id": "c3",
        "bbox_normalized_1000": [
          448,
          187,
          486,
          225
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.832617,
        "reliability": 0.323165,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-01256c996c",
            "mean_response": 0.832617,
            "reliability": 0.323165
          }
        },
        "overlap": null
      }
    ],
    "pim_region_check": null
  },
  {
    "source": "pim_expert",
    "evidence_id": "E-14bf9f7330",
    "raw_metric": null,
    "candidate_regions": [
      {
        "candidate_id": "c1",
        "bbox_normalized_1000": [
          478,
          58,
          574,
          188
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.731733,
        "reliability": 0.36298,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-01256c996c",
            "mean_response": 0.731733,
            "reliability": 0.36298
          }
        },
        "overlap": null
      },
      {
        "candidate_id": "c4",
        "bbox_normalized_1000": [
          808,
          172,
          889,
          323
        ],
        "sources": [
          "pim"
        ],
        "mean_response": 0.594582,
        "reliability": null,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "pim": {
            "evidence_id": "E-14bf9f7330",
            "mean_response": 0.594582,
            "reliability": null
          }
        },
        "overlap": null
      },
      {
        "candidate_id": "c2",
        "bbox_normalized_1000": [
          417,
          762,
          473,
          829
        ],
        "sources": [
          "trufor"
        ],
        "mean_response": 0.71053,
        "reliability": 0.351662,
        "strong_candidate": null,
        "strength_basis": null,
        "per_source": {
          "trufor": {
            "evidence_id": "E-01256c996c",
            "mean_response": 0.71053,
            "reliability": 0.351662
          }
        },
        "overlap": null
      }
    ],
    "pim_region_check": {
      "schema": "pim_region_check/1",
      "requested_region": null,
      "prior_candidate_regions": [
        {
          "candidate_id": "c1",
          "bbox": [
            478,
            58,
            574,
            188
          ],
          "source": "prior_trufor_candidate",
          "mean_response": 0.00376,
          "peak_response": 0.023529,
          "high_response_fraction": 0.0,
          "high_response_pixels": 0,
          "same_region_support": false,
          "same_region_support_basis": "PIM high-response pixels inside this prior candidate region = 0"
        },
        {
          "candidate_id": "c2",
          "bbox": [
            417,
            762,
            473,
            829
          ],
          "source": "prior_trufor_candidate",
          "mean_response": 0.020932,
          "peak_response": 0.062745,
          "high_response_fraction": 0.0,
          "high_response_pixels": 0,
          "same_region_support": false,
          "same_region_support_basis": "PIM high-response pixels inside this prior candidate region = 0"
        },
        {
          "candidate_id": "c3",
          "bbox": [
            448,
            187,
            486,
            225
          ],
          "source": "prior_trufor_candidate",
          "mean_response": 0.001334,
          "peak_response": 0.011765,
          "high_response_fraction": 0.0,
          "high_response_pixels": 0,
          "same_region_support": false,
          "same_region_support_basis": "PIM high-response pixels inside this prior candidate region = 0"
        }
      ],
      "independent_candidates": [
        "c4"
      ],
      "independent_candidate_details": [
        {
          "candidate_id": "c4",
          "bbox": [
            808,
            172,
            889,
            323
          ],
          "mean_response": 0.594582,
          "response_band": "接近候选提取阈值",
          "sources": [
            "pim"
          ]
        }
      ],
      "actual_high_response": {
        "bbox_normalized_1000": [
          808,
          157,
          889,
          323
        ],
        "peak_response": 0.698039,
        "high_response_pixels_global": 20313,
        "has_high_response": true
      },
      "note": 
```

### 最终 MLLM 输出

```text
<planning>
Suspected Region: none
Visual Observation: 图像整体视觉真实，无明显局部编辑痕迹。TruFor 返回的候选 c2（bbox [417, 762, 473, 829]）位于船体与水面交界处，该区域为自然水面倒影和船体纹理，无可见水印、logo、文字或人为结构能解释热区位置和形状。响应强度（区域响应中等）和同区可靠性（0.351662，偏低）不足以支持局部 Tampered。PIM 返回的独立候选 c4（bbox [808, 172, 889, 323]）位于船体与水面交界处，响应 0.595（接近候选提取阈值），但该区域为自然纹理，无内容添加或替换的证据。
Suspected Anomalies: 无任何局部可疑区域，TruFor 和 PIM 的高响应区域均为自然纹理或压缩痕迹，无内容添加、删除或替换的证据。
Tool Target & Hypothesis: 无需再调用任何工具，因为 TruFor 和 PIM 的所有候选均未达到强候选标准，且原图内容无任何结构能解释热区位置和形状。局部编辑判断为 Not tampered，与 PROBE 的整图 Real 结论一致。
</planning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-fdb3c3be3c", "E-01256c996c", "E-14bf9f7330"], "synthesis": "图像整体视觉真实，无明显AI生成或局部编辑痕迹。PROBE 工具返回的原始分数 0.000804（低档，方向 Real）明确支持整图为真实拍摄。TruFor 和 PIM 的局部编辑检测均未发现强候选，其高响应区域（如 c1、c2、c3、c4）均为自然纹理或压缩痕迹，无内容添加、删除或替换的证据。原图中无任何结构能解释热区位置和形状，因此局部判断为 Not tampered。所有工具测量结果一致，无需进一步调用工具。", "report": "图像为真实拍摄，无局部编辑痕迹。"}
</verdict>
```

### LAST CHECK / 系统纠正原文

message[3]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-fdb3c3be3c）：aigi_discriminator_score=0.000804（该值的方向：Real）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-fdb3c3be3c）
- 局部编辑与定位（local_manipulation）
  - trufor：尚未测量
  - pim：尚未测量
尚可调用（尚未尝试）：trufor、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[5]
```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Not tampered，但本会话没有局部能力的有效测量。可用的局部工具：<call_trufor>、<call_pim>。请先调用其中一位（只输出一个 <call_x>）；局部问题未测时应写 Uncertain。一位局部工具有效测量即可覆盖局部问题，不要求把同类工具全部调用一遍；若跳过另一位，说明它能补充什么、为什么本案可以跳过。调用后若局部高分且同区域有高响应，局部写 Tampered 并说明响应区域与内容；若低分/无高响应，局部写 Not tampered（不是 Not applicable）。总体真伪由唯一的 overall verdict 回答；局部 Tampered 时总体必须是 Fake。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

message[8]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-fdb3c3be3c）：aigi_discriminator_score=0.000804（该值的方向：Real）
  - trufor（E-01256c996c）：manipulation_anomaly_score=0.109319（该值的方向：below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-fdb3c3be3c）
- 局部编辑与定位（local_manipulation）
  - trufor：已测量（E-01256c996c）
  - pim：尚未测量
尚可调用（尚未尝试）：pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[9]
```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```

message[10]
```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.1093（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.732（区域响应中等），同区可靠性 0.363（偏低），bbox [478, 58, 574, 188]，占全图 0.6%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [417, 762, 473, 829]，来源 trufor，平均响应 0.71053，同区可靠性 0.351662）；c3（bbox [448, 187, 486, 225]，来源 trufor，平均响应 0.832617，同区可靠性 0.323165）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

message[13]
```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-fdb3c3be3c）：aigi_discriminator_score=0.000804（该值的方向：Real）
  - trufor（E-01256c996c）：manipulation_anomaly_score=0.109319（该值的方向：below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment）
  - pim（E-14bf9f7330）：pim_local_anomaly=None（该值的方向：no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment）
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-fdb3c3be3c）
- 局部编辑与定位（local_manipulation）
  - trufor：已测量（E-01256c996c）
  - pim：已测量（E-14bf9f7330）
尚可调用（尚未尝试）：（无）。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]
```

message[14]
```text
[System: 深判局部证据提示：PIM 无图级分数、无独立可靠性图。本次 `pim` 返回主要候选（本专家自有）c4 · PIM：响应 0.595（接近候选提取阈值），bbox [808, 172, 889, 323]，占全图 0.7%，位置 左下。此前已测 TruFor 的自有候选：c1 · TruFor：响应 0.732（区域响应中等），同区可靠性 0.363（偏低），bbox [478, 58, 574, 188]，占全图 0.6%。当前候选没有记录到与该候选的同区 mask 交叠，不能写成同区共同支持。本次为复核后返回，主要候选同上。本次 PIM 调用未指定请求区域，不虚构 requested_region；以下 PIM 响应位于此前已投递的 TruFor 候选区域，来源标记为 prior_trufor_candidate，不是模型本次请求框：c1 bbox [478, 58, 574, 188] mean 0.00376 / peak 0.023529 / 高响应占比 0.0（source=prior_trufor_candidate，same_region_support=false）；c2 bbox [417, 762, 473, 829] mean 0.020932 / peak 0.062745 / 高响应占比 0.0（source=prior_trufor_candidate，same_region_support=false）；c3 bbox [448, 187, 486, 225] mean 0.001334 / peak 0.011765 / 高响应占比 0.0（source=prior_trufor_candidate，same_region_support=false）。PIM 在其他位置发现的独立候选：c4；它们与请求区域/此前候选不同区，必须分别评价，不能写成同区共同支持。请明确回答两点：PIM 是否支持原来的局部疑点，以及 PIM 是否在其他位置发现了独立异常。PIM 全图实际高响应：has_high_response=true，bbox=[808, 157, 889, 323]，peak=0.698039。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c4：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

message[16]
```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [417, 762, 473, 829]，来源 trufor，可靠性 0.351662）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```

