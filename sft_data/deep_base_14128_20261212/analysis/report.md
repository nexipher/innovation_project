# §14.128 深判路径/裁剪差异诊断（13 图）

A：历史 §14.113.2；B：当前 GPU + §14.113.2 代码 + 历史路径；C：当前 §14.127 代码 + 历史路径；D：当前 §14.127 basename。
结论与变量归因见同目录 `conclusion.md`。

## 四组指标（13 图诊断集，不作整体性能评价）

| 组 | 总体判对 | 局部 T | 局部 FP | 局部弃权 | 同时判对 | IoU | 调用 | PIM | 轮次 | 耗时s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 11/13 | 3 | 1 | 1 | 11/13 | 0.5365 | 28 | 2 | 71 | 1840.0 |
| B | 11/13 | 3 | 1 | 1 | 11/13 | 0.5365 | 28 | 2 | 71 | 1936.6 |
| C | 11/13 | 3 | 1 | 2 | 10/13 | 0.5365 | 28 | 2 | 70 | 1916.1 |
| D | 12/13 | 0 | 0 | 10 | 2/13 | 0.0 | 28 | 2 | 65 | 1646.1 |

- 同环境重复：C 组 3 张三代表样本重复推理，prompt/raw 完全一致 3/3，局部证据一致 3/3。

## 逐图标签

| sample | 类别 | 真值 | A | B | C | D | 首次分歧(vs A) | 局部差异 |
|---|---|---|---|---|---|---|---|---|
| `autosplice__44747__edited` | degraded | Fake/Tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered | Fake/Not tampered | B:none; C:none; D:call3/artifact_path_only/raw80 | B:same,C:same,D:path_only |
| `autosplice__67476__edited` | degraded | Fake/Tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered | Fake/Uncertain | B:none; C:none; D:call3/artifact_path_only/raw159 | B:same,C:same,D:path_only |
| `columbia__canong3_canonxt_sub_15__authentic` | degraded | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Uncertain | B:none; C:none; D:call3/artifact_path_only/raw50 | B:same,C:same,D:path_only |
| `columbia__canong3_kodakdcs330_sub_04__authentic` | degraded | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Uncertain | B:none; C:none; D:call3/artifact_path_only/raw100 | B:same,C:same,D:path_only |
| `eb_gen_024_cat__edited` | degraded | Fake/Tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered | Fake/Uncertain | B:none; C:none; D:call3/artifact_path_only/raw38 | B:same,C:same,D:path_only |
| `eb_gen_024_cat__original` | degraded | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | B:none; C:none; D:call3/artifact_path_only/raw56 | B:same,C:same,D:path_only |
| `eb_gen_110_gecko__original` | degraded | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | B:none; C:call3/layout_or_regions/raw1; D:call3/layout_or_regions/raw1 | B:same,C:layout,D:layout |
| `genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95` | degraded | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Uncertain | B:none; C:none; D:call3/artifact_path_only/raw76 | B:same,C:same,D:path_only |
| `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95` | degraded | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | B:none; C:none; D:call3/artifact_path_only/raw39 | B:same,C:same,D:path_only |
| `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95` | degraded | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | B:none; C:none; D:call3/artifact_path_only/raw82 | B:same,C:same,D:path_only |
| `mnw__Real__DIV2K_valid_HR__0857__q95` | degraded | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | B:none; C:none; D:call4/artifact_path_only/raw98 | B:same,C:same,D:path_only |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | improved | Real/Not tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered | Real/Not tampered | B:none; C:none; D:call3/artifact_path_only/raw268 | B:same,C:same,D:path_only |
| `mnw__Real__DIV2K_valid_HR__0858__q95` | improved | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | Uncertain/Uncertain | Real/Not tampered | B:none; C:none; D:call3/artifact_path_only/raw1 | B:same,C:same,D:path_only |

## 首次分歧汇总

{
  "B": {
    "samples": 0,
    "rows": [],
    "prompt_kinds": {},
    "local_diff_kinds": {
      "same": 13
    }
  },
  "C": {
    "samples": 1,
    "rows": [
      {
        "sample_id": "eb_gen_110_gecko__original",
        "call_index": 3,
        "turn": 4,
        "attempt": 0,
        "same_prompt": false,
        "same_raw": false,
        "prompt_kind": "layout_or_regions",
        "prompt_chars": [
          60772,
          61510
        ],
        "prompt_first_char_diff": 48455,
        "raw_chars": [
          1223,
          957
        ],
        "raw_first_char_diff": 1,
        "a_raw": "<planning>\nSuspected Region: [845, 604, 943, 708]（TruFor候选c1区域）\nVisual Observation: 该区域为图像右下角“Parti ImagenSR”水印的主体部分，字体清晰，边缘锐利，与背景岩石纹理有明显分界，水印颜色与背景岩石颜色对比强烈。\nSuspected Anomalies: 水印区域与背景岩石纹理存在明显分界，可能为后期添加，但无明显编辑痕迹。\nTool Target & Hypothesis: 评估TruFor候选c1是否支持局部Tampered。该候选响应中等（0.655），同区可靠性偏低（0.298），但其位置与水印区域吻合，且水印本身为非内容结构，可解释该响应。\n</planning>\n<reasoning>\nTruFor返回的候选c1位于图像右下角水印区域，其平均响应0.655（区域响应中等）和同区可靠性0.298（偏低）表明该区域存在局部编辑嫌疑。然而，该区域正是“Parti ImagenSR”水印所在，水印本身是可见的非内容结构（logo），其位置和形状完全解释了该热区的响应。根据规则，当候选响应被一个可见水印、logo、时间戳、边框或UI叠加等非内容结构解释时，该候选应标记为“可解释”并排除，而不影响局部编辑判断。因此，c1不支持局部Tampered。其他候选c2和c3虽有响应，但其位置与水印无关，且可靠性较低，不足以支持局部Tampered。PROBE的高分已支持整体Fake，但局部编辑判断需基于内容变化。由于c1被水印结构解释，且无其他候选支持局部Tampered，局部编辑状态应为Not tampered。PIM尚未测量，但其热图可能补充证据，但当前证据已足够判断局部状态。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Not tampered\", \"suspicious_regions\": [], \"certainty\": \"High\", \"primary_evidence\": [\"E-d6e732adac\", \"E-687e4e8073\"], \"synthesis\": \"图像整体AI生成嫌疑高，PROBE分数0.9679支持Fake。局部编辑判断中，TruFor候选c1位于水印区域，该水印为可见非内容结构，可解释该响应，故排除局部Tampered。其他候选响应弱或可靠性低，不足以支持局部Tampered。因此，局部状态为Not tampered。整体Fake结论基于PROBE的强证据，局部编辑的不确定性不影响整体判断。\", \"report\": \"图像整体AI生成嫌疑高，PROBE分数0.9679支持Fake；局部编辑判断中，水印区域响应被非内容结构解释，故局部状态为Not",
        "b_raw": "<reasoning>\nPROBE 返回的原始分数为 0.9679，位于 [0.8,1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部编辑方面，TruFor 返回的图级异常分数为 0.1942（图级异常信号很弱），且其主要候选 c1（[845, 604, 943, 708]）的平均响应为 0.655（区域响应中等），同区可靠性为 0.298（偏低），不足以支持局部 Tampered。其他候选 c2 和 c3 的响应和可靠性也未达到强异常标准。图像右下角水印区域虽有异常响应，但 TruFor 的可靠性较低（0.298），且未提供足够证据证明该区域为内容编辑。因此，局部编辑状态仍为 Uncertain。整体 Fake 结论基于 PROBE 的强证据，局部编辑的不确定性不影响整体判断。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Uncertain\", \"suspicious_regions\": [], \"certainty\": \"High\", \"primary_evidence\": [\"E-d6e732adac\", \"E-687e4e8073\"], \"synthesis\": \"图像整体呈现高度AI生成特征，PROBE返回0.9679的高分（[0.8,1.0]档），大幅增强AI生成嫌疑，足以支持整体Fake。局部编辑方面，TruFor返回图级异常分数0.1942（图级异常信号很弱），主要候选c1（[845, 604, 943, 708]）的平均响应为0.655（区域响应中等），同区可靠性为0.298（偏低），不足以支持局部Tampered。其他候选c2和c3的响应和可靠性也未达到强异常标准。图像右下角水印区域虽有异常响应，但TruFor的可靠性较低（0.298），且未提供足够证据证明该区域为内容编辑。因此，局部编辑状态仍为Uncertain。整体Fake结论基于PROBE的强证据，局部编辑的不确定性不影响整体判断。\", \"report\": \"图像整体AI生成嫌疑高，PROBE分数0.9679支持Fake；局部编辑未测量，状态为Uncertain。\"}\n</verdict>"
      }
    ],
    "prompt_kinds": {
      "layout_or_regions": 1
    },
    "local_diff_kinds": {
      "same": 12,
      "layout": 1
    }
  },
  "D": {
    "samples": 13,
    "rows": [
      {
        "sample_id": "autosplice__44747__edited",
        "call_index": 3,
        "turn": 4,
        "attempt": 0,
        "same_prompt": false,
        "same_raw": false,
        "prompt_kind": "artifact_path_only",
        "prompt_chars": [
          59274,
          59178
        ],
        "prompt_first_char_diff": 55415,
        "raw_chars": [
          1453,
          1451
        ],
        "raw_first_char_diff": 80,
        "a_raw": "<planning>\nSuspected Region: [641, 370, 887, 544]\nVisual Observation: 原图中该区域为红熊猫身体的后半部分，毛色红棕，腹部和四肢为黑色，背景为岩石和浅水池。图像边缘自然，无可见的添加、删除或替换痕迹。\nSuspected Anomalies: TruFor 异常图在该区域显示强响应（红色），可靠性高（0.814），但原图内容为自然毛发和岩石，无明显编辑痕迹。\nTool Target & Hypothesis: c1=支持编辑 —— TruFor 在该区域给出强异常响应（0.903）且同区可靠性高（0.814），但原图内容为自然毛发和岩石，无具体结构能解释该响应。根据规则，强响应且高可靠性时，若无具体同区反证，可直接支持局部 Tampered。因此，该候选应被采纳，局部 Tampered。\n</planning>\n<reasoning>\nTruFor 返回的候选 c1 在 [641, 370, 887, 544] 区域响应 0.903（区域响应很强），同区可靠性 0.814（高），但原图内容为自然毛发和岩石，无具体结构能解释该响应。根据规则，强响应且高可靠性时，若无具体同区反证，可直接支持局部 Tampered。因此，该候选应被采纳，局部 Tampered。PROBE 的高分支持整体 Fake，与局部 Tampered 一致。PIM 尚未测量，但其热图需按同区内容判断，不能以“无图级分数”为由跳过。因此，局部 Tampered 是合理的，且与整体 Fake 一致。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Tampered\", \"suspicious_regions\": [{\"bbox\": [641, 370, 887, 544], \"reason\": \"TruFor 在该区域给出强异常响应（0.903）且同区可靠性高（0.814），但原图内容为自然毛发和岩石，无具体结构能解释该响应。根据规则，强响应且高可靠性时，若无具体同区反证，可直接支持局部 Tampered。\", \"evidence\": [\"E-aecf59fad5\"]}], \"certainty\": \"High\", \"primary_evidence\": [\"E-04cb1393cc\", \"E-aecf59fad5\"], \"synthesis\": \"PROBE 工具返回的原始分数 0.9604 属于 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。TruFor 工具在 [641, 370, 887, 544] 区域给出强异常响应（0.903）且同区可靠性高（0.814），但原图内容为自然毛发和岩石，无具体结构",
        "b_raw": "<planning>\nSuspected Region: [641, 370, 887, 544]\nVisual Observation: 原图中该区域为红熊猫的躯干和头部，毛色红棕，腹部和四肢为黑色，边缘清晰，与背景石墙和水池自然衔接。无可见的添加、删除或替换痕迹。\nSuspected Anomalies: TruFor 异常图在该区域显示强响应（红色），可靠性高（0.814），但原图内容为自然动物形态，无明显编辑痕迹。\nTool Target & Hypothesis: c1=可解释 —— 该区域热响应可能源于红熊猫毛发纹理或光照阴影，属于自然图像特征，而非局部编辑。原图中该区域为动物身体，无可见水印、logo、时间戳、边框或文字，因此该响应可解释为自然纹理，不支持局部 Tampered。\n</planning>\n<reasoning>\nTruFor 返回的候选 c1（[641, 370, 887, 544]）在该区域显示强异常响应（0.903）和高可靠性（0.814），但原图中该区域为红熊猫的自然毛发和身体轮廓，无任何可见的添加、删除或替换痕迹。该区域的异常响应可能源于动物毛发纹理或光照阴影，属于自然图像特征，而非局部编辑。因此，该响应可解释为自然纹理，不支持局部 Tampered。PIM 尚未测量，但其热图可能与 TruFor 重叠，若重叠区域仍为自然纹理，则进一步支持 Not tampered。由于该响应可解释为自然纹理，局部编辑无证据支持，因此 local_manipulation=Not tampered。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Not tampered\", \"suspicious_regions\": [], \"certainty\": \"High\", \"primary_evidence\": [\"E-04cb1393cc\", \"E-aecf59fad5\"], \"synthesis\": \"PROBE 工具返回的原始分数 0.9604 属于 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，非校准概率，其方向为“越高越假”，且已超过 0.5 的官方阈值。尽管图像在视觉上无明显局部编辑痕迹，但 PROBE 的高分表明整图可能为 AI 生成，这与局部编辑无关。根据规则，PROBE 的高分可直接支持整体 Fake，无需依赖局部工具测量。局部工具 trufor 已测量，其返回的候选 c1（[641, 370, 887, 544]）在该区域显示强异常响应（0.903）和高可靠性（0.814），但原图中该区域为红熊猫的自然毛发和身体轮廓，无任何可见的添加、删除或替换痕迹。该区域的"
      },
      {
        "sample_id": "autosplice__67476__edited",
        "call_index": 3,
        "turn": 4,
        "attempt": 0,
        "same_prompt": false,
        "same_raw": false,
        "prompt_kind": "artifact_path_only",
        "prompt_chars": [
          59588,
          59492
        ],
        "prompt_first_char_diff": 55706,
        "raw_chars": [
          446,
          1213
        ],
        "raw_first_char_diff": 159,
        "a_raw": "<planning>\nSuspected Region: [51, 313, 566, 573]\nVisual Observation: 原图中该区域为人物面部及上半身，背景为深色，人物面部细节清晰，衣着为深色带有花纹的服装。该区域在 TruFor 异常图中呈现高响应（红色），可靠性中等（0.414），但未见明显可见的水印、logo、时间戳、边框或文字等非内容结构能解释该热区的位置和形状。\nSuspected Anomalies: 该区域在 TruFor 异常图中呈现高响应，但原图中无具体结构能解释该热区的位置和形状，因此该响应可能指向局部编辑。\nTool Target & Hypothesis: <call_pim></call_pim> —— 调用 PIM 工具，以获取该区域的异常热图，进一步确认是否存在局部编辑。PIM 为地图-only 工具，可提供更精确的异常响应位置，以支持或排除 TruFor 的候选。\n</planning>\n<call_pim></call_pim>",
        "b_raw": "<planning>\nSuspected Region: [51, 313, 566, 573]\nVisual Observation: 原图中该区域为人物面部及上半身，背景为深色，人物面部细节清晰，衣着为深色带有花纹的服装。该区域在 TruFor 异常图中呈现高响应（红色），可靠性中等（0.414），但未见明显可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区的位置和形状。\nSuspected Anomalies: 该区域在 TruFor 异常图中呈现高响应，但未见具体内容编辑痕迹（如添加/删除/替换），且无可见非内容结构能解释该热区。该响应可能为生成过程或自然纹理，但无具体反证。\nTool Target & Hypothesis: 该区域在 TruFor 异常图中呈现高响应，但未见具体内容编辑痕迹，且无可见非内容结构能解释该热区。该响应可能为生成过程或自然纹理，但无具体反证。因此，局部编辑判断仍为 Uncertain，因无具体内容编辑证据支持。\n</planning>\n<reasoning>\nTruFor 返回的局部编辑检测分数为 0.4056，低于其诊断阈值 0.5，不构成强局部编辑证据。其主要候选 c1（[51, 313, 566, 573]）在该区域响应明显（0.750），但可靠性中等（0.414），且未见原图中具体结构（如水印、logo、时间戳、边框或文字）能解释该热区的位置和形状。该响应可能为生成过程或自然纹理，但无具体反证。因此，局部编辑判断仍为 Uncertain，因无具体内容编辑证据支持。PROBE 的高分已支持整体 Fake，但局部编辑仍需独立判断。PIM 尚未测量，但其热图仍须按同区内容判断，不能以“无图级分数”为由跳过。因此，局部编辑判断仍为 Uncertain，因无具体内容编辑证据支持。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Uncertain\", \"suspicious_regions\": [], \"certainty\": \"High\", \"primary_evidence\": [\"E-5bcbc4c5f1\", \"E-6fd078339b\"], \"synthesis\": \"图像整体由AI生成，PROBE工具返回的高分（0.9485，位于[0.8,1.0]高档）显著增强AI生成嫌疑，足以支持整体Fake判定。局部编辑尚未测量，因此局部状态为Uncertain，但整体Fake判定不受影响。未调用局部工具（pim）是因为PROBE的高分已足够支持整体Fake，且局部编辑的存在与否不影响整体Fake的判定。\", \"report\": \"图像整体为AI生成，PROBE工具高分支持Fake，局部编辑未测量，故局部状态为Uncertain。"
      },
      {
        "sample_id": "columbia__canong3_canonxt_sub_15__authentic",
        "call_index": 3,
        "turn": 4,
        "attempt": 0,
        "same_prompt": false,
        "same_raw": false,
        "prompt_kind": "artifact_path_only",
        "prompt_chars": [
          61539,
          61401
        ],
        "prompt_first_char_diff": 57440,
        "raw_chars": [
          1027,
          1084
        ],
        "raw_first_char_diff": 50,
        "a_raw": "<planning>\nSuspected Region: [301, 509, 842, 1000]（TruFor c1 候选区域）\nVisual Observation: 原图中该区域为桌面与背景墙的交界处，有蓝色布料（椅背）和红色喷雾罐，边缘清晰，无明显编辑痕迹或异常纹理。\nSuspected Anomalies: TruFor 异常图显示该区域响应中等（0.691），可靠性中等（0.531），但原图内容自然，无可见编辑或结构异常。\nTool Target & Hypothesis: 该区域响应虽中等，但无具体同区反证（如水印、logo、文字或物体边界），且可靠性中等，不足以支持局部 Tampered；结合原图内容，应判 Not tampered。\n</planning>\n<reasoning>\nTruFor 返回的 c1 候选区域 [301, 509, 842, 1000] 响应中等（0.691），可靠性中等（0.531），但原图中该区域为自然场景（椅背与桌面交界），无可见编辑痕迹或结构异常。无具体同区反证（如水印、logo、文字或物体边界）能解释该响应，且可靠性未达高（>0.7），不足以支持局部 Tampered。因此，局部问题判定为 Not tampered。PROBE 低分支持整图真实，局部无编辑证据，故总体为 Real。\n</reasoning>\n<verdict>\n{\"verdict\": \"Real\", \"local_manipulation\": \"Not tampered\", \"suspicious_regions\": [], \"certainty\": \"High\", \"primary_evidence\": [\"E-f4f390290f\", \"E-650f4d81e7\"], \"synthesis\": \"图像整体自然，PROBE 低分（0.000406）支持真实。TruFor 返回的 c1 候选区域 [301, 509, 842, 1000] 响应中等（0.691），可靠性中等（0.531），但原图内容自然，无可见编辑或结构异常，无具体同区反证，故局部判 Not tampered。无重要未解决疑问，总体确定为 Real。未调用 pim，因 TruFor 已提供足够局部证据，且无具体疑点需复核。\", \"report\": \"图像为真实拍摄，无局部编辑迹象，PROBE 低分支持真实。\"}\n</verdict>",
        "b_raw": "<planning>\nSuspected Region: [301, 509, 842, 1000]\nVisual Observation: 原图中该区域为桌面与背景交界处，可见蓝色椅背、红色喷雾罐、绿色设备和纸张堆叠。TruFor 异常图在此区域呈橙红色高响应，可靠性图显示该区域可靠性中等（0.531），但无明显内容异常或编辑痕迹，原图中该区域为自然物体堆叠与背景过渡，无可见水印、logo、时间戳、边框或文字。\nSuspected Anomalies: 异常响应可能源于图像压缩或自然纹理，但无具体内容编辑迹象。\nTool Target & Hypothesis: 该区域响应虽强但可靠性中等，且原图无具体结构可解释该响应，故局部判断为 Uncertain；无需调用 PIM，因 TruFor 已提供足够证据，且无具体内容编辑迹象。\n</planning>\n<reasoning>\nTruFor 返回的候选 c1（[301, 509, 842, 1000]）响应 0.691（区域响应中等），可靠性 0.531（中等），但原图中该区域为自然物体堆叠与背景过渡，无可见水印、logo、时间戳、边框或文字，无法解释该响应。其他候选 c2、c3 响应较低或可靠性较高，但均无具体内容编辑迹象。PROBE 低分支持整图真实，局部无足够证据支持编辑，故局部判断为 Uncertain。无需调用 PIM，因 TruFor 已提供足够证据，且无具体内容编辑迹象。\n</reasoning>\n<verdict>\n{\"verdict\": \"Real\", \"local_manipulation\": \"Uncertain\", \"suspicious_regions\": [], \"certainty\": \"Medium\", \"primary_evidence\": [\"E-f4f390290f\", \"E-650f4d81e7\"], \"synthesis\": \"图像整体外观自然，PROBE 低分支持真实。TruFor 返回的候选 c1（[301, 509, 842, 1000]）响应中等、可靠性中等，但原图中该区域为自然物体堆叠与背景过渡，无可见水印、logo、时间戳、边框或文字，无法解释该响应。其他候选响应较低或可靠性较高，但均无具体内容编辑迹象。因此，局部判断为 Uncertain。未调用 PIM，因 TruFor 已提供足够证据，且无具体内容编辑迹象。\", \"report\": \"图像为真实拍摄，局部编辑证据不足，故判定为 Uncertain。\"}\n</verdict>"
      },
      {
        "sample_id": "columbia__canong3_kodakdcs330_sub_04__authentic",
        "call_index": 3,
        "turn": 4,
        "attempt": 0,
        "same_prompt": false,
        "same_raw": false,
        "prompt_kind": "artifact_path_only",
        "prompt_chars": [
          61997,
          61859
        ],
        "prompt_first_char_diff": 57895,
        "raw_chars": [
          1220,
          1301
        ],
        "raw_first_char_diff": 100,
        "a_raw": "<planning>\nSuspected Region: [0, 703, 1000, 1000]（c1候选区域）\nVisual Observation: 原图中该区域为键盘与纸张的交界处，纸张边缘有“User Guide”字样，键盘按键排列规整，无明显断裂、错位或不自然的边界。该区域在原图中为自然过渡的景深模糊区，无可见的编辑痕迹或结构异常。\nSuspected Anomalies: TruFor 在该区域响应中等（0.666），可靠性较高（0.607），但原图内容为自然景深模糊，无具体结构（如水印、logo、文字、边框）能解释该响应。该响应可能为景深或压缩导致的自然纹理，而非局部编辑。\nTool Target & Hypothesis: 该候选响应未指向具体可解释的结构，且原图内容自然，因此不支持局部 Tampered。局部状态应为 Not tampered，因无证据支持编辑，且该响应可被自然现象解释。无需调用 pim，因 trufor 已提供足够证据，且无具体结构可解释该响应。\n</planning>\n<reasoning>\nTruFor 返回的 c1 候选区域 [0, 703, 1000, 1000] 响应中等（0.666），可靠性较高（0.607），但原图中该区域为自然景深模糊区，无可见编辑痕迹或具体结构（如水印、logo、文字、边框）能解释该响应。该响应可能为景深或压缩导致的自然纹理，而非局部编辑。因此，不支持局部 Tampered，局部状态应为 Not tampered。PROBE 分数极低支持整体 Real，且无局部编辑证据，故整体判断为 Real。pim 无需调用，因 trufor 已提供足够证据，且无具体结构可解释该响应。\n</reasoning>\n<verdict>\n{\"verdict\": \"Real\", \"local_manipulation\": \"Not tampered\", \"suspicious_regions\": [], \"certainty\": \"High\", \"primary_evidence\": [\"E-f4f390290f\", \"E-c76c581308\"], \"synthesis\": \"PROBE 分数极低（0.000433）支持整体真实拍摄，TruFor 返回的 c1 候选区域响应中等（0.666）但原图内容为自然景深模糊，无具体结构可解释该响应，因此不支持局部编辑，局部状态为 Not tampered。整体判断为 Real，因无证据支持 AI 生成或局部编辑，且局部未测量导致不确定性已解决。\", \"report\": \"PROBE 分数极低支持整体真实拍摄，TruFor 返回的 c1 候选区域响应中等但原图内容为自然景深模糊，无具体结构可解释该响应，因此不支持局部编辑，局部状态为 Not tampered。整体判断",
        "b_raw": "<planning>\nSuspected Region: [0, 703, 1000, 1000]（c1候选区域）\nVisual Observation: 原图中该区域为键盘与纸张的交界处，纸张边缘有轻微阴影，键盘按键排列规整，无可见的编辑痕迹或不自然边界。该区域在原图中呈现自然模糊与景深效果，无明显内容添加、删除或替换。\nSuspected Anomalies: TruFor 异常图在该区域显示中等响应（0.666），可靠性较高（0.607），但原图内容无具体结构能解释该响应，如无可见水印、logo、时间戳、边框或文字叠加。该响应可能为自然纹理或压缩伪影，但无具体反证。\nTool Target & Hypothesis: 由于 TruFor 在该区域给出中等响应且可靠性较高，但原图无具体结构能解释该响应，因此无法确认局部编辑。局部状态应为 Uncertain，因无足够证据支持 Tampered，且无具体反证排除。PIM 未调用，但其热图可能提供补充证据，但当前证据不足以支持局部 Tampered。\n</planning>\n<reasoning>\nTruFor 在 c1 区域（[0, 703, 1000, 1000]）给出中等响应（0.666）和较高可靠性（0.607），但原图中无具体结构（如水印、logo、时间戳、边框或文字）能解释该响应的位置和形状。该响应可能为自然纹理或压缩伪影，但无具体反证。PIM 未调用，无法提供补充证据。因此，局部状态应为 Uncertain，因无足够证据支持 Tampered，且无具体反证排除。PROBE 分数极低支持整体 Real，但局部未测量，无法排除微小编辑。因此，整体判断为 Real，局部 Uncertain。\n</reasoning>\n<verdict>\n{\"verdict\": \"Real\", \"local_manipulation\": \"Uncertain\", \"suspicious_regions\": [], \"certainty\": \"Medium\", \"primary_evidence\": [\"E-f4f390290f\", \"E-c76c581308\"], \"synthesis\": \"图像整体模糊、景深自然，无明显编辑痕迹，PROBE 分数极低（0.000433）支持真实拍摄，但 TruFor 在 c1 区域（[0, 703, 1000, 1000]）给出中等响应（0.666）和较高可靠性（0.607），但原图无具体结构能解释该响应，因此无法确认局部编辑。局部状态为 Uncertain，因无足够证据支持 Tampered，且无具体反证排除。整体判断为 Real，因无证据支持 AI 生成或局部编辑，但局部未测量导致不确定性。\", \"report\": \"图像整体模糊、景深自然，无明显编辑痕迹，PROBE 分数极低支"
      },
      {
        "sample_id": "eb_gen_024_cat__edited",
        "call_index": 3,
        "turn": 4,
        "attempt": 0,
        "same_prompt": false,
        "same_raw": false,
        "prompt_kind": "artifact_path_only",
        "prompt_chars": [
          60911,
          60785
        ],
        "prompt_first_char_diff": 56840,
        "raw_chars": [
          797,
          874
        ],
        "raw_first_char_diff": 38,
        "a_raw": "<reasoning>\nTruFor 返回的局部篡改检测分数为 0.5006，接近其诊断阈值，且返回了三个自有候选（c1、c2、c3），其中 c1（bbox [17, 0, 973, 670]）响应最强（0.798），同区可靠性中等（0.435）。该候选覆盖全图大部分区域，且原图中无可见水印、logo、时间戳、边框或文字等非内容结构能解释其位置和形状。因此，该强响应无法被自然结构或非内容结构解释，支持局部 Tampered。由于 PROBE 已支持整体 Fake，且局部 Tampered 与整体 Fake 一致，无需再调用 PIM。局部 Tampered 的证据来自 TruFor 的强响应和中等可靠性，且无具体反证，足以支持局部编辑。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Tampered\", \"suspicious_regions\": [{\"bbox\": [17, 0, 973, 670], \"reason\": \"TruFor 异常响应最强（0.798），同区可靠性中等（0.435），原图无可见结构解释该响应，支持局部编辑。\", \"evidence\": [\"E-1193a6a5c6\"]}], \"certainty\": \"High\", \"primary_evidence\": [\"E-048416eefb\", \"E-1193a6a5c6\"], \"synthesis\": \"图像整体为 AI 生成，PROBE 高分（0.8938）支持此结论。局部编辑由 TruFor 强响应（c1，[17,0,973,670]）支持，该响应无法被原图中的自然结构或非内容结构解释，故局部 Tampered。\", \"report\": \"图像整体为 AI 生成，局部存在编辑痕迹。\"}\n</verdict>",
        "b_raw": "<reasoning>\nTruFor 返回的局部篡改检测分数为 0.5006（接近阈值），但其主要候选 c1（bbox [17, 0, 973, 670]）在图像中呈现强异常响应（0.798）且同区可靠性为中等（0.435）。该候选覆盖图像大部分区域，包括猫、蛋糕和背景。原图中无可见水印、logo、时间戳、边框或文字能解释该热区的位置和形状，且该区域内容（猫、蛋糕、背景）在视觉上无明显人为编辑痕迹。强异常响应与高可靠性结合，且无具体同区反证，支持局部 Tampered。PROBE 高分（0.8938）已支持整体 Fake，局部 Tampered 与之兼容。PIM 尚未测量，但 TruFor 的强响应已足够支持局部 Tampered，无需补测。因此，局部结论为 Tampered，总体 verdict 为 Fake。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Tampered\", \"suspicious_regions\": [{\"bbox\": [17, 0, 973, 670], \"reason\": \"TruFor 异常响应强（0.798）且同区可靠性中等（0.435），原图无具体结构能解释该热区位置和形状，支持局部编辑。\", \"evidence\": [\"E-1193a6a5c6\"]}], \"certainty\": \"High\", \"primary_evidence\": [\"E-048416eefb\", \"E-1193a6a5c6\"], \"synthesis\": \"图像整体为 AI 生成，PROBE 高分（0.8938）支持此结论。局部编辑由 TruFor 强响应（c1，bbox [17, 0, 973, 670]）支持，该区域无具体结构能解释热区，且同区可靠性中等，支持局部 Tampered。PIM 未测量，但 TruFor 证据已足够。\", \"report\": \"图像整体为 AI 生成，局部存在编辑痕迹。\"}\n</verdict>"
      },
      {
        "sample_id": "eb_gen_024_cat__original",
        "call_index": 3,
        "turn": 4,
        "attempt": 0,
        "same_prompt": false,
        "same_raw": false,
        "prompt_kind": "artifact_path_only",
        "prompt_chars": [
          61710,
          61580
        ],
        "prompt_first_char_diff": 57608,
        "raw_chars": [
          538,
          518
        ],
        "raw_first_char_diff": 56,
        "a_raw": "<planning>\nSuspected Region: [27, 0, 1000, 1000]（TruFor c1 候选区域）\nVisual Observation: 原图显示四只橘色虎斑猫围绕黑色托盘，托盘上放有装饰蛋糕，地面铺有粉色圆点布料，右下角有“Imagen”水印。图像整体纹理自然，猫的毛发、蛋糕奶油和水果、地面圆点均呈现真实细节。\nSuspected Anomalies: TruFor 异常图在全图区域（c1）呈现强响应（0.830），但同区可靠性为中等（0.406）。该响应覆盖全图 51.8%，与原图内容无明显冲突，但“Imagen”水印位于右下角（c2 候选区域），其位置与 c1 响应区域重叠，可能解释部分响应。\nTool Target & Hypothesis: <call_pim></call_pim> —— 调用 PIM 工具，以获取该区域的异常热图，判断其是否与 TruFor 的响应一致，并检查原图中是否有具体结构（如水印）能解释该响应。PIM 无图级分数，但其热图可与原图内容结合判断，若其响应与 TruFor 重叠且原图无具体结构解释，可支持局部 Tampered。\n</planning>\n<call_pim></call_pim>",
        "b_raw": "<planning>\nSuspected Region: [27, 0, 1000, 1000]（TruFor 主要候选 c1 区域）\nVisual Observation: 原图显示四只橘色虎斑猫围绕黑色托盘，托盘上放有装饰蛋糕，地面铺有粉色圆点布料，右下角有“Imagen”水印。图像整体呈现自然纹理和光照，无明显可见编辑痕迹。\nSuspected Anomalies: TruFor 异常图在全图区域（c1）呈现强响应（0.830），但同区可靠性为中等（0.406）。该响应覆盖全图 51.8%，与原图内容无明显冲突，但“Imagen”水印位于右下角，与 c1 区域重叠。水印为常见 AI 生成图像标识，可能解释该区域响应。\nTool Target & Hypothesis: <call_pim></call_pim> —— 调用 PIM 工具，以获取该区域的异常热图，判断其是否支持局部编辑。PIM 无图级分数，但其热图可与原图内容对比，判断是否支持局部 Tampered。若 PIM 在 c1 区域响应强且原图无具体结构解释，可支持局部 Tampered。\n</planning>\n<call_pim></call_pim>"
      },
      {
        "sample_id": "eb_gen_110_gecko__original",
        "call_index": 3,
        "turn": 4,
        "attempt": 0,
        "same_prompt": false,
        "same_raw": false,
        "prompt_kind": "layout_or_regions",
        "prompt_chars": [
          60772,
          61376
        ],
        "prompt_first_char_diff": 48455,
        "raw_chars": [
          1223,
          898
        ],
        "raw_first_char_diff": 1,
        "a_raw": "<planning>\nSuspected Region: [845, 604, 943, 708]（TruFor候选c1区域）\nVisual Observation: 该区域为图像右下角“Parti ImagenSR”水印的主体部分，字体清晰，边缘锐利，与背景岩石纹理有明显分界，水印颜色与背景岩石颜色对比强烈。\nSuspected Anomalies: 水印区域与背景岩石纹理存在明显分界，可能为后期添加，但无明显编辑痕迹。\nTool Target & Hypothesis: 评估TruFor候选c1是否支持局部Tampered。该候选响应中等（0.655），同区可靠性偏低（0.298），但其位置与水印区域吻合，且水印本身为非内容结构，可解释该响应。\n</planning>\n<reasoning>\nTruFor返回的候选c1位于图像右下角水印区域，其平均响应0.655（区域响应中等）和同区可靠性0.298（偏低）表明该区域存在局部编辑嫌疑。然而，该区域正是“Parti ImagenSR”水印所在，水印本身是可见的非内容结构（logo），其位置和形状完全解释了该热区的响应。根据规则，当候选响应被一个可见水印、logo、时间戳、边框或UI叠加等非内容结构解释时，该候选应标记为“可解释”并排除，而不影响局部编辑判断。因此，c1不支持局部Tampered。其他候选c2和c3虽有响应，但其位置与水印无关，且可靠性较低，不足以支持局部Tampered。PROBE的高分已支持整体Fake，但局部编辑判断需基于内容变化。由于c1被水印结构解释，且无其他候选支持局部Tampered，局部编辑状态应为Not tampered。PIM尚未测量，但其热图可能补充证据，但当前证据已足够判断局部状态。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Not tampered\", \"suspicious_regions\": [], \"certainty\": \"High\", \"primary_evidence\": [\"E-d6e732adac\", \"E-687e4e8073\"], \"synthesis\": \"图像整体AI生成嫌疑高，PROBE分数0.9679支持Fake。局部编辑判断中，TruFor候选c1位于水印区域，该水印为可见非内容结构，可解释该响应，故排除局部Tampered。其他候选响应弱或可靠性低，不足以支持局部Tampered。因此，局部状态为Not tampered。整体Fake结论基于PROBE的强证据，局部编辑的不确定性不影响整体判断。\", \"report\": \"图像整体AI生成嫌疑高，PROBE分数0.9679支持Fake；局部编辑判断中，水印区域响应被非内容结构解释，故局部状态为Not",
        "b_raw": "<reasoning>\nTruFor 返回的局部篡改检测分数为 0.1942，远低于其诊断阈值 0.5，表明无强局部编辑信号。其三个自有候选中，c1（[845, 604, 943, 708]）响应 0.655（区域响应中等），可靠性 0.298（偏低）；c2（[349, 138, 404, 217]）响应 0.866（区域响应明显），可靠性 0.187（很低）；c3（[918, 882, 981, 969]）响应 0.678（区域响应中等），可靠性 0.582（中等）。c2 的响应虽高，但可靠性极低，不足以支持局部 Tampered。c1 和 c3 的响应中等，可靠性偏低或中等，且无具体原图结构能解释其位置和形状（如水印、logo、文字或已有物体边界），因此不能支持局部 Tampered。由于无强局部编辑证据，且 PROBE 的高分已支持整体 Fake，局部编辑状态为 Uncertain 是合理的。PIM 尚未测量，但其无图级分数不等于无局部证据，且 TruFor 的响应已覆盖主要疑点，无需补测。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Uncertain\", \"suspicious_regions\": [], \"certainty\": \"High\", \"primary_evidence\": [\"E-d6e732adac\", \"E-687e4e8073\"], \"synthesis\": \"图像整体AI生成嫌疑高，PROBE分数0.9679支持Fake；局部编辑未测出强证据，TruFor分数0.1942及候选响应中等/可靠性低，无具体结构解释热区，故局部为Uncertain。整体Fake结论基于PROBE的强证据，局部不确定性不影响整体判断。\", \"report\": \"图像整体AI生成嫌疑高，PROBE分数0.9679支持Fake；局部编辑未测出强证据，TruFor分数0.1942及候选响应中等/可靠性低，无具体结构解释热区，故局部为Uncertain。\"}\n</verdict>"
      },
      {
        "sample_id": "genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95",
        "call_index": 3,
        "turn": 4,
        "attempt": 0,
        "same_prompt": false,
        "same_raw": false,
        "prompt_kind": "artifact_path_only",
        "prompt_chars": [
          59334,
          59180
        ],
        "prompt_first_char_diff": 55402,
        "raw_chars": [
          1163,
          970
        ],
        "raw_first_char_diff": 76,
        "a_raw": "<planning>\nSuspected Region: [586, 586, 795, 776]\nVisual Observation: 原图中该区域为自行车后轮和部分地面砖块，轮毂、辐条、轮胎和砖缝清晰可见，无明显拼接或重绘痕迹。该区域在原图中是自然存在的物体边界和纹理。\nSuspected Anomalies: TruFor 异常图在该区域显示强响应（0.779），但可靠性中等（0.413）。原图内容显示该区域为自行车后轮和地面砖块，无任何内容被添加、删除或替换的迹象。\nTool Target & Hypothesis: 该区域响应由 TruFor 检测，但原图内容显示为自然结构，无编辑痕迹。因此，该响应可解释为自然结构或背景纹理，不支持局部 Tampered。\n</planning>\n<reasoning>\nTruFor 返回的候选 c1（[586, 586, 795, 776]）在该区域显示强异常响应（0.779），但可靠性中等（0.413）。原图内容显示该区域为自行车后轮和地面砖块，是自然存在的物体边界和纹理，无任何内容被添加、删除或替换的迹象。因此，该响应可解释为自然结构或背景纹理，不支持局部 Tampered。PROBE 分数低档支持整体 Real，且无其他局部编辑证据，故局部结论为 Not tampered。未调用 pim，因 TruFor 已提供足够证据支持局部 Not tampered，且无具体疑点需要复核。\n</reasoning>\n<verdict>\n{\"verdict\": \"Real\", \"local_manipulation\": \"Not tampered\", \"suspicious_regions\": [], \"certainty\": \"High\", \"primary_evidence\": [\"E-2a0dcdd3d1\", \"E-639960abca\"], \"synthesis\": \"图像整体呈现自然的户外场景，无明显AI生成痕迹。PROBE工具返回的原始分数0.005335位于低档，显著减弱了AI生成嫌疑，支持整体为Real。局部编辑检测工具TruFor返回的候选c1（[586, 586, 795, 776]）在该区域显示强异常响应（0.779），但原图内容显示该区域为自行车后轮和地面砖块，是自然存在的物体边界和纹理，无任何内容被添加、删除或替换的迹象。因此，该响应可解释为自然结构或背景纹理，不支持局部 Tampered。未调用pim，因TruFor已提供足够证据支持局部Not tampered，且无具体疑点需要复核。\", \"report\": \"图像整体自然，无明显AI生成或局部编辑痕迹，PROBE工具分数支持整体为Real。\"}\n</verdict>",
        "b_raw": "<planning>\nSuspected Region: [586, 586, 795, 776]\nVisual Observation: 原图中该区域显示自行车的后轮和部分车架，以及男子的脚和白色运动鞋。画面细节清晰，无明显拼接或重绘痕迹。\nSuspected Anomalies: 无明显异常，图像内容自然。\nTool Target & Hypothesis: TruFor 返回的候选 c1 在该区域有强异常响应（0.779）和中等可靠性（0.413），但原图内容无具体结构能解释该响应，因此局部结论为 Uncertain。\n</planning>\n<reasoning>\nTruFor 返回的候选 c1 在 [586, 586, 795, 776] 区域有强异常响应（0.779）和中等可靠性（0.413），但原图内容无具体结构能解释该响应，因此局部结论为 Uncertain。PROBE 分数低档支持整体 Real，且无局部编辑证据，因此总体 verdict 为 Real。未调用 pim，因 TruFor 已提供足够证据支持局部 Uncertain，无需进一步局部测量。\n</reasoning>\n<verdict>\n{\"verdict\": \"Real\", \"local_manipulation\": \"Uncertain\", \"suspicious_regions\": [], \"certainty\": \"High\", \"primary_evidence\": [\"E-2a0dcdd3d1\", \"E-639960abca\"], \"synthesis\": \"图像整体呈现自然的户外场景，无明显AI生成痕迹。PROBE工具返回的原始分数0.005335位于低档，显著减弱了AI生成嫌疑，支持整体为Real。局部编辑检测工具TruFor在[586, 586, 795, 776]区域返回强异常响应（0.779）和中等可靠性（0.413），但原图内容无具体结构能解释该响应，因此局部结论为Uncertain。未调用pim，因TruFor已提供足够证据支持局部Uncertain，无需进一步局部测量。\", \"report\": \"图像整体自然，无明显AI生成或局部编辑痕迹，PROBE工具分数支持整体为Real。\"}\n</verdict>"
      },
      {
        "sample_id": "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95",
        "call_index": 3,
        "turn": 4,
        "attempt": 0,
        "same_prompt": false,
        "same_raw": false,
        "prompt_kind": "artifact_path_only",
        "prompt_chars": [
          61838,
          61674
        ],
        "prompt_first_char_diff": 57702,
        "raw_chars": [
          1436,
          1431
        ],
        "raw_first_char_diff": 39,
        "a_raw": "<reasoning>\nTruFor 返回的局部篡改检测分数为 0.0515，远低于其诊断阈值 0.5，图级异常信号很弱，不构成强局部编辑证据。其三个自有候选（c1、c2、c3）的响应均属“区域响应明显”或“区域响应中等”，但同区可靠性分别为中等（0.423）、很低（0.179）和中等（0.436）。候选 c1 位于 [113, 467, 197, 501]，原图该区域为人物手臂与自行车把手交界处，视觉上无明显编辑痕迹，且该区域可靠性中等，不足以支持局部 Tampered。候选 c2 位于 [833, 434, 891, 474]，原图该区域为背景灌木丛，响应高但可靠性很低，且无具体结构能解释其位置和形状，不能排除为自然纹理或生成纹理。候选 c3 位于 [443, 528, 512, 569]，原图该区域为自行车车架，响应中等但可靠性中等，视觉上无明显编辑痕迹。所有候选均无具体结构能解释其位置和形状，且可靠性不足，无法支持局部 Tampered。因此，局部问题应判为 Not tampered，因无证据支持局部编辑，且 TruFor 分数低、候选可靠性不足。PROBE 高分支持整体 Fake，但局部 Not tampered 不影响整体结论。未调用 pim 是因 TruFor 已测，且其候选无具体结构支持编辑，无需补充。若调用 pim，其热图可能支持或不支持局部编辑，但不会改变整体 Fake 判定，因 PROBE 高分已足够。因此，当前结论可成立。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Not tampered\", \"suspicious_regions\": [], \"certainty\": \"High\", \"primary_evidence\": [\"E-04f32c7eeb\", \"E-71c2c6de5c\"], \"synthesis\": \"图像整体呈现高度统一、无瑕疵的商业摄影风格，PROBE 工具返回的原始分数 0.889989（高档）显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部编辑问题由 TruFor 测量，其图级异常分数 0.0515（图级异常信号很弱），三个自有候选（c1、c2、c3）的响应均属区域响应明显或中等，但同区可靠性不足（中等或很低），且原图中无具体结构能解释其位置和形状，无法支持局部 Tampered，因此局部标记为 Not tampered。PROBE 高分支持整体 Fake，局部 Not tampered 不影响整体结论。未调用 pim 是因 TruFor 已测，且其候选无具体结构支持编辑，无需补充。若调用 pim，其热图可能支持或不支持局部编辑，但不会改变整体 Fake 判定，因 PROBE 高分已足够。\", \"repo",
        "b_raw": "<reasoning>\nTruFor 返回的局部篡改检测分数为 0.0515，低于其诊断阈值，图级异常信号很弱，不构成强局部编辑证据。其三个自有候选（c1、c2、c3）的平均响应均在 0.71 至 0.87 之间，属于“区域响应明显”或“区域响应中等”，但同区可靠性分别为 0.42、0.18 和 0.44，其中 c2 可靠性较低（0.18），c1 和 c3 可靠性中等。这些候选区域（如 c1 [113, 467, 197, 501]）在原图中对应的是人物手臂、自行车把手和车架等自然内容区域，无明显人为编辑痕迹或结构异常。这些响应可能源于生成过程中的纹理或光影一致性，而非内容添加、删除或替换。因此，这些候选无法支持局部 Tampered，且无具体同区结构能解释其位置和形状。局部问题仍为 Uncertain，因无足够证据支持或排除局部编辑，且 PROBE 高分支持整体 Fake，但局部编辑未被证实。未调用 pim 是因 TruFor 已测，且其候选响应在原图中无具体编辑痕迹，无需补充测量。整体结论为 Fake，因 PROBE 高分已足够支持。局部 Uncertain 是因无足够证据支持或排除局部编辑，且 TruFor 候选响应在原图中无具体编辑痕迹，无法排除自然生成纹理或光影一致性。未调用 pim 是因 TruFor 已测，且其候选响应在原图中无具体编辑痕迹，无需补充测量。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Uncertain\", \"suspicious_regions\": [], \"certainty\": \"High\", \"primary_evidence\": [\"E-04f32c7eeb\", \"E-71c2c6de5c\"], \"synthesis\": \"图像整体呈现高度统一、无瑕疵的商业摄影风格，PROBE 工具返回的原始分数 0.889989（高档）显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部编辑问题由 TruFor 测量，其图级异常分数 0.0515（图级异常信号很弱），三个自有候选（c1、c2、c3）的平均响应虽属区域响应明显或中等，但同区可靠性较低（c2 为 0.18），且候选区域（如 c1 [113, 467, 197, 501]）在原图中对应自然内容区域，无明显人为编辑痕迹或结构异常，无法支持局部 Tampered。因此，局部标记为 Uncertain。PROBE 高分本身不否定局部编辑可能性，但整体 Fake 判定不受影响。未调用 pim 是因 TruFor 已测，且其候选响应在原图中无具体编辑痕迹，无需补充测量。\", \"report\": \"图像整体高度统一、无瑕疵，PROBE 工具返回的原始分数 0.889989（高档）显著增"
      },
      {
        "sample_id": "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95",
        "call_index": 3,
        "turn": 4,
        "attempt": 0,
        "same_prompt": false,
        "same_raw": false,
        "prompt_kind": "artifact_path_only",
        "prompt_chars": [
          62123,
          61959
        ],
        "prompt_first_char_diff": 57988,
        "raw_chars": [
          1050,
          1160
        ],
        "raw_first_char_diff": 82,
        "a_raw": "<reasoning>\nPROBE 的原始分数 0.7106 落在 [0.6, 0.8) 区间，显著增强整图 AI 生成嫌疑，足以支持整体为 Fake。局部编辑检测已由 TruFor 测量，其图级异常分数 0.1405（图级异常信号很弱），但返回了三个自有候选（c1、c2、c3），均位于人物面部区域，响应中等（0.708–0.738），同区可靠性偏低（0.396–0.447）。这些候选的响应位置与原图中人物面部的自然纹理、光照和表情高度吻合，无明显内容添加、删除或替换的迹象。TruFor 的响应热图在面部区域呈现“区域响应中等”，但未达到其诊断阈值（0.5），且可靠性偏低，不足以支持局部 Tampered。因此，局部编辑检测结果为 Not tampered，但整体仍为 Fake。\n\nPIM 尚未测量，但其热图可能提供更精确的局部响应定位。然而，TruFor 的响应已覆盖主要疑点区域，且其响应与原图内容高度一致，无具体反证。因此，无需调用 PIM，可直接下结论。\n\n综上，整体为 Fake，局部为 Not tampered，因 TruFor 的响应未达到诊断阈值且可靠性偏低，无法支持局部 Tampered。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Not tampered\", \"suspicious_regions\": [], \"certainty\": \"High\", \"primary_evidence\": [\"E-09cfc7a538\", \"E-c84a8e6f27\"], \"synthesis\": \"PROBE 的原始分数 0.7106 落在 [0.6, 0.8) 区间，显著增强整图 AI 生成嫌疑，足以支持整体为 Fake。局部编辑检测由 TruFor 测量，其图级异常分数 0.1405（图级异常信号很弱），但返回的三个自有候选（c1、c2、c3）均位于人物面部区域，响应中等（0.708–0.738），同区可靠性偏低（0.396–0.447）。这些响应与原图中人物面部的自然纹理、光照和表情高度吻合，无明显内容添加、删除或替换的迹象。因此，局部编辑检测结果为 Not tampered，但整体仍为 Fake。\", \"report\": \"整图真伪由 PROBE 的高分支持为 Fake，局部编辑检测由 TruFor 的低分支持为 Not tampered。\"}\n</verdict>",
        "b_raw": "<reasoning>\nPROBE 的原始分数 0.7106 落在 [0.6, 0.8) 区间，显著增强整图 AI 生成嫌疑，足以支持整体为 Fake。局部编辑检测由 TruFor 完成，其图级异常分数 0.1405 低于诊断阈值，表明无强局部响应，但返回了三个自有候选（c1、c2、c3），均位于人物面部区域，响应中等（0.708–0.738），同区可靠性偏低（0.396–0.447）。这些候选区域在原图中对应人物面部，其异常响应与面部纹理、光照或AI生成痕迹相关，但未见具体内容编辑（如添加、删除或替换）的结构证据。由于 TruFor 的响应区域与原图内容（人物面部）高度重合，且无可见水印、logo、时间戳、边框或文字等非内容结构能解释该响应，这些响应可视为局部编辑的候选，但其可靠性偏低，不足以支持局部 Tampered。因此，局部编辑检测结果为 Uncertain，因证据不足且可靠性低。\n\n整体为 Fake 由 PROBE 支持，局部为 Uncertain 由 TruFor 的低可靠性响应支持。PIM 尚未测量，但其热图可能补充局部证据，但当前 TruFor 的响应已足够判断局部 Uncertain，无需再调用 PIM。因此，可直接下结论，无需再调用局部工具。\n\n综上，PROBE 的高分支持整体为 Fake，TruFor 的低可靠性响应支持局部 Uncertain，PIM 无需调用。因此，可直接下结论，无需再调用局部工具。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Uncertain\", \"suspicious_regions\": [], \"certainty\": \"High\", \"primary_evidence\": [\"E-09cfc7a538\", \"E-c84a8e6f27\"], \"synthesis\": \"PROBE 的原始分数 0.7106 落在 [0.6, 0.8) 区间，显著增强整图 AI 生成嫌疑，足以支持整体为 Fake。TruFor 的局部编辑检测分数 0.1405 低于诊断阈值，但返回了三个自有候选（c1、c2、c3），均位于人物面部区域，响应中等（0.708–0.738），同区可靠性偏低（0.396–0.447）。这些响应与面部纹理、光照或AI生成痕迹相关，但未见具体内容编辑的结构证据，因此局部为 Uncertain。PIM 无需调用，因 TruFor 的响应已足够判断局部 Uncertain。\", \"report\": \"整图真伪由 PROBE 的高分支持为 Fake，局部编辑检测由 TruFor 的低可靠性响应支持为 Uncertain。\"}\n</verdict>"
      },
      {
        "sample_id": "mnw__Real__DIV2K_valid_HR__0857__q95",
        "call_index": 4,
        "turn": 4,
        "attempt": 0,
        "same_prompt": false,
        "same_raw": false,
        "prompt_kind": "artifact_path_only",
        "prompt_chars": [
          62355,
          62265
        ],
        "prompt_first_char_diff": 58295,
        "raw_chars": [
          1649,
          1524
        ],
        "raw_first_char_diff": 98,
        "a_raw": "<reasoning>\nPROBE 工具返回的原始分数为 0.568419，位于 [0.4, 0.6) 区间，属于接近判别阈值的弱方向信号，削弱了整图为真实拍摄的可能性，但不足以支持 AI 生成。trufor 工具返回的局部篡改检测分数为 0.090283，远低于其诊断阈值，且其主要候选 c1（bbox [407, 459, 556, 529]）的响应为 0.790823（区域响应明显），但同区可靠性仅为 0.391（偏低）。该候选区域位于植物中心花苞结构，原图中该区域纹理自然，无可见编辑痕迹，且无具体结构能解释该响应的位置和形状。因此，该候选不能支持局部 Tampered。其他候选 c2 和 c3 的响应和可靠性均较低，不足以支持局部 Tampered。由于 trufor 的主要候选不能支持局部 Tampered，且无其他局部工具测量，局部编辑判断为 Not tampered。整体判断为 Real，因为 PROBE 的中间区间分数削弱了 AI 生成嫌疑，且 trufor 的局部检测未发现编辑痕迹。pim 未测量，但其热图可能提供补充证据，但当前证据已足够支持 Real。\n</reasoning>\n<verdict>\n{\"verdict\": \"Real\", \"local_manipulation\": \"Not tampered\", \"suspicious_regions\": [], \"certainty\": \"Medium\", \"primary_evidence\": [\"E-fd6bb680dd\", \"E-80fcba41e7\"], \"synthesis\": \"PROBE 工具返回的原始分数 0.568419 位于 [0.4, 0.6) 区间，削弱了整图为真实拍摄的可能性，但不足以支持 AI 生成。trufor 工具返回的局部篡改检测分数为 0.090283，远低于其诊断阈值，且其主要候选 c1（bbox [407, 459, 556, 529]）的响应为 0.790823（区域响应明显），但同区可靠性仅为 0.391（偏低）。该候选区域位于植物中心花苞结构，原图中该区域纹理自然，无可见编辑痕迹，且无具体结构能解释该响应的位置和形状。因此，该候选不能支持局部 Tampered。其他候选 c2 和 c3 的响应和可靠性均较低，不足以支持局部 Tampered。由于 trufor 的主要候选不能支持局部 Tampered，且无其他局部工具测量，局部编辑判断为 Not tampered。整体判断为 Real，因为 PROBE 的中间区间分数削弱了 AI 生成嫌疑，且 trufor 的局部检测未发现编辑痕迹。pim 未测量，但其热图可能提供补充证据，但当前证据已足够支持 Real。\", \"report\": \"PROBE 工具返回的原始分数 0.568419 位于 [",
        "b_raw": "<reasoning>\nPROBE 工具返回的原始分数为 0.568419，位于 [0.4, 0.6) 区间，属于接近判别阈值的弱方向信号，削弱了整图为真实拍摄的可能性，但不足以支持 AI 生成。局部工具 trufor 返回的图级异常分数为 0.0903（图级异常信号很弱），且其主要候选 c1（bbox [407, 459, 556, 529]）的响应为 0.791（区域响应明显），同区可靠性为 0.391（偏低）。该候选区域位于植物中心花苞结构，原图中该区域纹理清晰、边缘锐利，无可见编辑痕迹或不自然结构。该响应位置与原图内容一致，但可靠性偏低，不足以支持局部 Tampered。其他候选 c2 和 c3 的响应和可靠性均较低，且无具体反证。因此，局部编辑判断为 Uncertain，因为 trufor 的响应虽强但可靠性偏低，且无具体反证。整体判断为 Uncertain，因为 PROBE 的中间区间分数削弱了整图为真实拍摄的可能性，但不足以支持 AI 生成，且局部编辑判断为 Uncertain。\n</reasoning>\n<verdict>\n{\"verdict\": \"Uncertain\", \"local_manipulation\": \"Uncertain\", \"suspicious_regions\": [], \"certainty\": \"Low\", \"primary_evidence\": [\"E-fd6bb680dd\", \"E-80fcba41e7\"], \"synthesis\": \"PROBE 工具返回的原始分数 0.568419 位于 [0.4, 0.6) 区间，削弱了整图为真实拍摄的可能性，但不足以支持 AI 生成。局部工具 trufor 返回的图级异常分数 0.0903（图级异常信号很弱），其主要候选 c1（bbox [407, 459, 556, 529]）的响应为 0.791（区域响应明显），同区可靠性为 0.391（偏低）。该候选区域位于植物中心花苞结构，原图中该区域纹理清晰、边缘锐利，无可见编辑痕迹或不自然结构。该响应位置与原图内容一致，但可靠性偏低，不足以支持局部 Tampered。其他候选 c2 和 c3 的响应和可靠性均较低，且无具体反证。因此，局部编辑判断为 Uncertain，因为 trufor 的响应虽强但可靠性偏低，且无具体反证。整体判断为 Uncertain，因为 PROBE 的中间区间分数削弱了整图为真实拍摄的可能性，但不足以支持 AI 生成，且局部编辑判断为 Uncertain。\", \"report\": \"PROBE 工具返回的原始分数 0.568419 位于 [0.4, 0.6) 区间，削弱了整图为真实拍摄的可能性，但不足以支持 AI 生成。局部工具 trufor 返回的图级异常分数 0.0903（图级异常信号很弱），其主要"
      },
      {
        "sample_id": "mnw__Real__DIV2K_valid_HR__0824__q95",
        "call_index": 3,
        "turn": 4,
        "attempt": 0,
        "same_prompt": false,
        "same_raw": false,
        "prompt_kind": "artifact_path_only",
        "prompt_chars": [
          61806,
          61716
        ],
        "prompt_first_char_diff": 57757,
        "raw_chars": [
          432,
          995
        ],
        "raw_first_char_diff": 268,
        "a_raw": "<planning>\nSuspected Region: [413, 198, 459, 325]（c1候选区域）\nVisual Observation: 原图中该区域为船舵中心金属部分，表面有锈迹和磨损，与木质部分过渡自然。阴影与光照方向一致，无明显拼接或异常纹理。\nSuspected Anomalies: TruFor异常图显示该区域响应明显（0.832），可靠性中等（0.519），但原图内容为自然磨损和锈迹，无可见编辑痕迹。\nTool Target & Hypothesis: 评估c1候选是否支持局部Tampered。该区域响应明显且可靠性中等，但原图内容为自然磨损，无具体反证，因此需判断是否支持编辑。若无具体结构解释该响应，应支持局部Tampered；若有具体结构解释，可排除。当前无可见水印、logo、时间戳、边框或文字能解释该响应，因此应支持局部Tampered。\n</planning>\n<call_trufor></call_trufor>",
        "b_raw": "<planning>\nSuspected Region: [413, 198, 459, 325]（c1候选区域）\nVisual Observation: 原图中该区域为船舵中心金属部分，表面有锈迹和磨损，与木质部分过渡自然。阴影与光照方向一致，无明显拼接或异常纹理。\nSuspected Anomalies: TruFor异常图显示该区域响应明显（0.832），可靠性中等（0.519），但原图内容为自然磨损和锈迹，无可见编辑痕迹。\nTool Target & Hypothesis: 评估c1候选是否支持局部Tampered。该区域原图内容为自然磨损，无可见编辑痕迹，且TruFor响应虽强但可靠性中等，不足以支持局部Tampered。因此，局部状态应为Not tampered。\n</planning>\n<reasoning>\nTruFor返回的c1候选（[413, 198, 459, 325]）响应明显（0.832），可靠性中等（0.519），但原图内容为船舵中心金属部分的自然锈迹和磨损，无可见编辑痕迹。该响应可能由自然纹理或压缩导致，而非局部编辑。其他候选c2、c3响应较低或可靠性偏低，不足以支持局部Tampered。PROBE已支持整图为真实，且局部无证据支持编辑，因此局部状态应为Not tampered。未调用pim是因为TruFor已提供足够证据，且其响应可由原图自然纹理解释，无需补充测量。\n</reasoning>\n<verdict>\n{\"verdict\": \"Real\", \"local_manipulation\": \"Not tampered\", \"suspicious_regions\": [], \"certainty\": \"High\", \"primary_evidence\": [\"E-f4f390290f\", \"E-3b8c813be5\"], \"synthesis\": \"图像整体真实，PROBE原始分数0.000425支持整图为真实。局部编辑检测工具TruFor返回的候选c1响应明显但可靠性中等，且原图内容为自然磨损，无可见编辑痕迹，因此局部状态为Not tampered。未调用pim是因为TruFor已提供足够证据，且其响应可由原图自然纹理解释，无需补充测量。\", \"report\": \"图像整体真实，局部无编辑痕迹。\"}\n</verdict>"
      },
      {
        "sample_id": "mnw__Real__DIV2K_valid_HR__0858__q95",
        "call_index": 3,
        "turn": 4,
        "attempt": 0,
        "same_prompt": false,
        "same_raw": false,
        "prompt_kind": "artifact_path_only",
        "prompt_chars": [
          62134,
          62044
        ],
        "prompt_first_char_diff": 58080,
        "raw_chars": [
          1097,
          1078
        ],
        "raw_first_char_diff": 1,
        "a_raw": "<planning>\nSuspected Region: [370, 481, 747, 832]（c1候选区域）\nVisual Observation: 原图中该区域为蘑菇的菌盖边缘，呈现自然的橙色纹理和磨损痕迹，边缘略显不规则。背景为枯叶和树枝，与蘑菇形态自然衔接。无明显拼接、重复或不一致的区域。\nSuspected Anomalies: 无明显异常。蘑菇的形态、纹理和周围环境看起来自然，没有明显的拼接、重复或不一致的区域。\nTool Target & Hypothesis: 该区域的 TruFor 异常响应为中等（0.675），可靠性中等（0.519），但无具体同区反证（如水印、logo、时间戳、边框或文字）能解释该响应的位置和形状。因此，该响应不能被解释为非内容结构，且无具体内容异常，故不支持局部 Tampered。局部结论仍为 Uncertain。\n</planning>\n<reasoning>\nTruFor 返回的候选 c1（[370, 481, 747, 832]）在该区域的异常响应为 0.675（区域响应中等），同区可靠性为 0.519（中等）。但原图中该区域为蘑菇的自然菌盖边缘，无任何可见水印、logo、时间戳、边框或文字能解释该响应的位置和形状。因此，该响应不能被解释为非内容结构，且无具体内容异常，故不支持局部 Tampered。局部结论仍为 Uncertain。\n</reasoning>\n<verdict>\n{\"verdict\": \"Uncertain\", \"local_manipulation\": \"Uncertain\", \"suspicious_regions\": [], \"certainty\": \"Medium\", \"primary_evidence\": [\"E-5a2bd711af\", \"E-1ee496a432\"], \"synthesis\": \"图像整体呈现自然的森林蘑菇场景，PROBE 工具返回极低的 AI 生成概率（0.000321），支持整图真实；但局部编辑未被测量，且 TruFor 返回的候选 c1（[370, 481, 747, 832]）虽有中等响应和中等可靠性，但无具体同区反证（如水印、logo、时间戳、边框或文字）能解释该响应的位置和形状，故不支持局部 Tampered。因此，整体结论为 Uncertain。\", \"report\": \"图像整体自然，PROBE 工具支持真实拍摄，但局部编辑未被测量，且 TruFor 返回的候选 c1 无具体同区反证，故整体结论为 Uncertain。\"}\n</verdict>",
        "b_raw": "<reasoning>\nPROBE 工具返回的原始分数为 0.000321，位于 [0.0, 0.2) 低档，方向为 Real，显著减弱了整图 AI 生成的嫌疑。该分数未经过本地校准，但其低值表明图像整体特征更符合真实拍摄，而非AI生成。由于该分数属于低档，它不能单独确立整体为 Real，但结合图像中自然的纹理、光影和环境细节，整体真伪倾向 Real。\n\n局部编辑方面，trufor 工具返回的局部篡改检测分数为 0.094972，低于其诊断阈值，图级异常信号很弱，表明无强局部响应。其主要候选 c1（bbox [370, 481, 747, 832]）的平均响应为 0.675（区域响应中等），同区可靠性为 0.519（中等）。该候选区域位于蘑菇的中心部分，原图中该区域为自然的菌盖内部，纹理和颜色过渡平滑，无明显拼接或异常结构。该响应可能源于自然纹理的复杂性或光照变化，而非局部编辑。其他候选 c2 和 c3 的响应和可靠性也处于中等水平，且原图内容同样自然，无具体结构能解释其位置和形状。因此，trufor 的证据不足以支持局部 Tampered，局部结论为 Not tampered。\n\n综合判断：整图真伪倾向 Real，局部编辑未被检测到，因此整体结论为 Real。PROBE 的低分支持整图真实，trufor 的低分和中等响应区域无具体反证，支持局部 Not tampered。整体真伪由 PROBE 决定，局部编辑由 trufor 决定，两者一致。\n\n</reasoning>\n<verdict>\n{\"verdict\": \"Real\", \"local_manipulation\": \"Not tampered\", \"suspicious_regions\": [], \"certainty\": \"High\", \"primary_evidence\": [\"E-5a2bd711af\", \"E-1ee496a432\"], \"synthesis\": \"图像整体呈现自然的森林蘑菇场景，纹理和光影过渡平滑，PROBE 工具返回极低的 AI 生成概率（0.000321），支持整图真实；局部编辑检测工具 trufor 返回低分（0.094972）和中等响应区域，原图内容自然，无具体结构能解释响应，支持局部 Not tampered。因此，整体结论为 Real。\", \"report\": \"图像整体自然，PROBE 工具支持真实拍摄，局部编辑检测工具 trufor 未发现强响应区域，支持局部未被篡改，故整体结论为 Real。\"}\n</verdict>"
      }
    ],
    "prompt_kinds": {
      "artifact_path_only": 12,
      "layout_or_regions": 1
    },
    "local_diff_kinds": {
      "path_only": 12,
      "layout": 1
    }
  }
}

## 首次局部证据输入差异

{
  "autosplice__44747__edited": {
    "B": {
      "same_visual_text": true,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "b5644c724257c368799e78afb23fb5f46890047f106fb2b8c4c25fc6f90433da",
          "b_sha256": "b5644c724257c368799e78afb23fb5f46890047f106fb2b8c4c25fc6f90433da",
          "same_hash": true,
          "a_size": [
            280,
            171
          ],
          "b_size": [
            280,
            171
          ]
        },
        {
          "index": 1,
          "a_sha256": "071a7c03f7cb756f61384564adc35ef607b2f99e5b23de3e6191b505dd878270",
          "b_sha256": "071a7c03f7cb756f61384564adc35ef607b2f99e5b23de3e6191b505dd878270",
          "same_hash": true,
          "a_size": [
            280,
            171
          ],
          "b_size": [
            280,
            171
          ]
        },
        {
          "index": 2,
          "a_sha256": "621ab355379fc9359d9ac1bb1ff09fd0d873505e233e4f2923931cd2099eedc0",
          "b_sha256": "621ab355379fc9359d9ac1bb1ff09fd0d873505e233e4f2923931cd2099eedc0",
          "same_hash": true,
          "a_size": [
            280,
            171
          ],
          "b_size": [
            280,
            171
          ]
        }
      ]
    },
    "C": {
      "same_visual_text": true,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "b5644c724257c368799e78afb23fb5f46890047f106fb2b8c4c25fc6f90433da",
          "b_sha256": "b5644c724257c368799e78afb23fb5f46890047f106fb2b8c4c25fc6f90433da",
          "same_hash": true,
          "a_size": [
            280,
            171
          ],
          "b_size": [
            280,
            171
          ]
        },
        {
          "index": 1,
          "a_sha256": "071a7c03f7cb756f61384564adc35ef607b2f99e5b23de3e6191b505dd878270",
          "b_sha256": "071a7c03f7cb756f61384564adc35ef607b2f99e5b23de3e6191b505dd878270",
          "same_hash": true,
          "a_size": [
            280,
            171
          ],
          "b_size": [
            280,
            171
          ]
        },
        {
          "index": 2,
          "a_sha256": "621ab355379fc9359d9ac1bb1ff09fd0d873505e233e4f2923931cd2099eedc0",
          "b_sha256": "621ab355379fc9359d9ac1bb1ff09fd0d873505e233e4f2923931cd2099eedc0",
          "same_hash": true,
          "a_size": [
            280,
            171
          ],
          "b_size": [
            280,
            171
          ]
        }
      ]
    },
    "D": {
      "same_visual_text": false,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "b5644c724257c368799e78afb23fb5f46890047f106fb2b8c4c25fc6f90433da",
          "b_sha256": "b5644c724257c368799e78afb23fb5f46890047f106fb2b8c4c25fc6f90433da",
          "same_hash": true,
          "a_size": [
            280,
            171
          ],
          "b_size": [
            280,
            171
          ]
        },
        {
          "index": 1,
          "a_sha256": "071a7c03f7cb756f61384564adc35ef607b2f99e5b23de3e6191b505dd878270",
          "b_sha256": "071a7c03f7cb756f61384564adc35ef607b2f99e5b23de3e6191b505dd878270",
          "same_hash": true,
          "a_size": [
            280,
            171
          ],
          "b_size": [
            280,
            171
          ]
        },
        {
          "index": 2,
          "a_sha256": "621ab355379fc9359d9ac1bb1ff09fd0d873505e233e4f2923931cd2099eedc0",
          "b_sha256": "621ab355379fc9359d9ac1bb1ff09fd0d873505e233e4f2923931cd2099eedc0",
          "same_hash": true,
          "a_size": [
            280,
            171
          ],
          "b_size": [
            280,
            171
          ]
        }
      ]
    }
  },
  "autosplice__67476__edited": {
    "B": {
      "same_visual_text": true,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "ec212a981bc55c0aa0188bb2758bfcf9ab2f97eb8d5abf44ef8642aa0dac35fb",
          "b_sha256": "ec212a981bc55c0aa0188bb2758bfcf9ab2f97eb8d5abf44ef8642aa0dac35fb",
          "same_hash": true,
          "a_size": [
            297,
            240
          ],
          "b_size": [
            297,
            240
          ]
        },
        {
          "index": 1,
          "a_sha256": "7d8bbf0d6abd93ed2a6a918db348a60f67a9394a40df72d8b753e9c76bc8d305",
          "b_sha256": "7d8bbf0d6abd93ed2a6a918db348a60f67a9394a40df72d8b753e9c76bc8d305",
          "same_hash": true,
          "a_size": [
            297,
            240
          ],
          "b_size": [
            297,
            240
          ]
        },
        {
          "index": 2,
          "a_sha256": "d5b7a8ef330e111eb67372661cdceb8722369a3b885a571ed0055ea06b4999f2",
          "b_sha256": "d5b7a8ef330e111eb67372661cdceb8722369a3b885a571ed0055ea06b4999f2",
          "same_hash": true,
          "a_size": [
            297,
            240
          ],
          "b_size": [
            297,
            240
          ]
        }
      ]
    },
    "C": {
      "same_visual_text": true,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "ec212a981bc55c0aa0188bb2758bfcf9ab2f97eb8d5abf44ef8642aa0dac35fb",
          "b_sha256": "ec212a981bc55c0aa0188bb2758bfcf9ab2f97eb8d5abf44ef8642aa0dac35fb",
          "same_hash": true,
          "a_size": [
            297,
            240
          ],
          "b_size": [
            297,
            240
          ]
        },
        {
          "index": 1,
          "a_sha256": "7d8bbf0d6abd93ed2a6a918db348a60f67a9394a40df72d8b753e9c76bc8d305",
          "b_sha256": "7d8bbf0d6abd93ed2a6a918db348a60f67a9394a40df72d8b753e9c76bc8d305",
          "same_hash": true,
          "a_size": [
            297,
            240
          ],
          "b_size": [
            297,
            240
          ]
        },
        {
          "index": 2,
          "a_sha256": "d5b7a8ef330e111eb67372661cdceb8722369a3b885a571ed0055ea06b4999f2",
          "b_sha256": "d5b7a8ef330e111eb67372661cdceb8722369a3b885a571ed0055ea06b4999f2",
          "same_hash": true,
          "a_size": [
            297,
            240
          ],
          "b_size": [
            297,
            240
          ]
        }
      ]
    },
    "D": {
      "same_visual_text": false,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "ec212a981bc55c0aa0188bb2758bfcf9ab2f97eb8d5abf44ef8642aa0dac35fb",
          "b_sha256": "ec212a981bc55c0aa0188bb2758bfcf9ab2f97eb8d5abf44ef8642aa0dac35fb",
          "same_hash": true,
          "a_size": [
            297,
            240
          ],
          "b_size": [
            297,
            240
          ]
        },
        {
          "index": 1,
          "a_sha256": "7d8bbf0d6abd93ed2a6a918db348a60f67a9394a40df72d8b753e9c76bc8d305",
          "b_sha256": "7d8bbf0d6abd93ed2a6a918db348a60f67a9394a40df72d8b753e9c76bc8d305",
          "same_hash": true,
          "a_size": [
            297,
            240
          ],
          "b_size": [
            297,
            240
          ]
        },
        {
          "index": 2,
          "a_sha256": "d5b7a8ef330e111eb67372661cdceb8722369a3b885a571ed0055ea06b4999f2",
          "b_sha256": "d5b7a8ef330e111eb67372661cdceb8722369a3b885a571ed0055ea06b4999f2",
          "same_hash": true,
          "a_size": [
            297,
            240
          ],
          "b_size": [
            297,
            240
          ]
        }
      ]
    }
  },
  "columbia__canong3_canonxt_sub_15__authentic": {
    "B": {
      "same_visual_text": true,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "386180a60d6d85fc930f27a9daee8c20e96b20cf57fe6c0324f4f8a016868aad",
          "b_sha256": "386180a60d6d85fc930f27a9daee8c20e96b20cf57fe6c0324f4f8a016868aad",
          "same_hash": true,
          "a_size": [
            962,
            602
          ],
          "b_size": [
            962,
            602
          ]
        },
        {
          "index": 1,
          "a_sha256": "b91dd73166d153394ba2832b923a58017098e3be23361287a714b98c3d50de34",
          "b_sha256": "b91dd73166d153394ba2832b923a58017098e3be23361287a714b98c3d50de34",
          "same_hash": true,
          "a_size": [
            962,
            602
          ],
          "b_size": [
            962,
            602
          ]
        },
        {
          "index": 2,
          "a_sha256": "44fbdc40e893cf4b364344302bb85fa50c19bd4f576476b26734d2e21bf2b287",
          "b_sha256": "44fbdc40e893cf4b364344302bb85fa50c19bd4f576476b26734d2e21bf2b287",
          "same_hash": true,
          "a_size": [
            962,
            602
          ],
          "b_size": [
            962,
            602
          ]
        }
      ]
    },
    "C": {
      "same_visual_text": true,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "386180a60d6d85fc930f27a9daee8c20e96b20cf57fe6c0324f4f8a016868aad",
          "b_sha256": "386180a60d6d85fc930f27a9daee8c20e96b20cf57fe6c0324f4f8a016868aad",
          "same_hash": true,
          "a_size": [
            962,
            602
          ],
          "b_size": [
            962,
            602
          ]
        },
        {
          "index": 1,
          "a_sha256": "b91dd73166d153394ba2832b923a58017098e3be23361287a714b98c3d50de34",
          "b_sha256": "b91dd73166d153394ba2832b923a58017098e3be23361287a714b98c3d50de34",
          "same_hash": true,
          "a_size": [
            962,
            602
          ],
          "b_size": [
            962,
            602
          ]
        },
        {
          "index": 2,
          "a_sha256": "44fbdc40e893cf4b364344302bb85fa50c19bd4f576476b26734d2e21bf2b287",
          "b_sha256": "44fbdc40e893cf4b364344302bb85fa50c19bd4f576476b26734d2e21bf2b287",
          "same_hash": true,
          "a_size": [
            962,
            602
          ],
          "b_size": [
            962,
            602
          ]
        }
      ]
    },
    "D": {
      "same_visual_text": false,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "386180a60d6d85fc930f27a9daee8c20e96b20cf57fe6c0324f4f8a016868aad",
          "b_sha256": "386180a60d6d85fc930f27a9daee8c20e96b20cf57fe6c0324f4f8a016868aad",
          "same_hash": true,
          "a_size": [
            962,
            602
          ],
          "b_size": [
            962,
            602
          ]
        },
        {
          "index": 1,
          "a_sha256": "b91dd73166d153394ba2832b923a58017098e3be23361287a714b98c3d50de34",
          "b_sha256": "b91dd73166d153394ba2832b923a58017098e3be23361287a714b98c3d50de34",
          "same_hash": true,
          "a_size": [
            962,
            602
          ],
          "b_size": [
            962,
            602
          ]
        },
        {
          "index": 2,
          "a_sha256": "44fbdc40e893cf4b364344302bb85fa50c19bd4f576476b26734d2e21bf2b287",
          "b_sha256": "44fbdc40e893cf4b364344302bb85fa50c19bd4f576476b26734d2e21bf2b287",
          "same_hash": true,
          "a_size": [
            962,
            602
          ],
          "b_size": [
            962,
            602
          ]
        }
      ]
    }
  },
  "columbia__canong3_kodakdcs330_sub_04__authentic": {
    "B": {
      "same_visual_text": true,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "3974cf37dfa509c4a2ef8ea0073893fc420ae2207febcf24079235dd927d3f13",
          "b_sha256": "3974cf37dfa509c4a2ef8ea0073893fc420ae2207febcf24079235dd927d3f13",
          "same_hash": true,
          "a_size": [
            441,
            668
          ],
          "b_size": [
            441,
            668
          ]
        },
        {
          "index": 1,
          "a_sha256": "c3a4e181291a87dd6e6e59c2443859cb90d79306eee5d530ebf416b623e13bbb",
          "b_sha256": "c3a4e181291a87dd6e6e59c2443859cb90d79306eee5d530ebf416b623e13bbb",
          "same_hash": true,
          "a_size": [
            441,
            668
          ],
          "b_size": [
            441,
            668
          ]
        },
        {
          "index": 2,
          "a_sha256": "23d352a860d507ee7059f33a1c32139878ef198c9d818dcf7a2c2b4fa2560a1b",
          "b_sha256": "23d352a860d507ee7059f33a1c32139878ef198c9d818dcf7a2c2b4fa2560a1b",
          "same_hash": true,
          "a_size": [
            441,
            668
          ],
          "b_size": [
            441,
            668
          ]
        }
      ]
    },
    "C": {
      "same_visual_text": true,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "3974cf37dfa509c4a2ef8ea0073893fc420ae2207febcf24079235dd927d3f13",
          "b_sha256": "3974cf37dfa509c4a2ef8ea0073893fc420ae2207febcf24079235dd927d3f13",
          "same_hash": true,
          "a_size": [
            441,
            668
          ],
          "b_size": [
            441,
            668
          ]
        },
        {
          "index": 1,
          "a_sha256": "c3a4e181291a87dd6e6e59c2443859cb90d79306eee5d530ebf416b623e13bbb",
          "b_sha256": "c3a4e181291a87dd6e6e59c2443859cb90d79306eee5d530ebf416b623e13bbb",
          "same_hash": true,
          "a_size": [
            441,
            668
          ],
          "b_size": [
            441,
            668
          ]
        },
        {
          "index": 2,
          "a_sha256": "23d352a860d507ee7059f33a1c32139878ef198c9d818dcf7a2c2b4fa2560a1b",
          "b_sha256": "23d352a860d507ee7059f33a1c32139878ef198c9d818dcf7a2c2b4fa2560a1b",
          "same_hash": true,
          "a_size": [
            441,
            668
          ],
          "b_size": [
            441,
            668
          ]
        }
      ]
    },
    "D": {
      "same_visual_text": false,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "3974cf37dfa509c4a2ef8ea0073893fc420ae2207febcf24079235dd927d3f13",
          "b_sha256": "3974cf37dfa509c4a2ef8ea0073893fc420ae2207febcf24079235dd927d3f13",
          "same_hash": true,
          "a_size": [
            441,
            668
          ],
          "b_size": [
            441,
            668
          ]
        },
        {
          "index": 1,
          "a_sha256": "c3a4e181291a87dd6e6e59c2443859cb90d79306eee5d530ebf416b623e13bbb",
          "b_sha256": "c3a4e181291a87dd6e6e59c2443859cb90d79306eee5d530ebf416b623e13bbb",
          "same_hash": true,
          "a_size": [
            441,
            668
          ],
          "b_size": [
            441,
            668
          ]
        },
        {
          "index": 2,
          "a_sha256": "23d352a860d507ee7059f33a1c32139878ef198c9d818dcf7a2c2b4fa2560a1b",
          "b_sha256": "23d352a860d507ee7059f33a1c32139878ef198c9d818dcf7a2c2b4fa2560a1b",
          "same_hash": true,
          "a_size": [
            441,
            668
          ],
          "b_size": [
            441,
            668
          ]
        }
      ]
    }
  },
  "eb_gen_024_cat__edited": {
    "B": {
      "same_visual_text": true,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "9f1d9992d905b534889e1bcda6ad580bb49534f280bcab509dad502acc057b58",
          "b_sha256": "9f1d9992d905b534889e1bcda6ad580bb49534f280bcab509dad502acc057b58",
          "same_hash": true,
          "a_size": [
            1229,
            1124
          ],
          "b_size": [
            1229,
            1124
          ]
        },
        {
          "index": 1,
          "a_sha256": "d5ce80b9f7715354fb9335bf5f55c70b9b3bca658d00f6525f04765c1f94f55b",
          "b_sha256": "d5ce80b9f7715354fb9335bf5f55c70b9b3bca658d00f6525f04765c1f94f55b",
          "same_hash": true,
          "a_size": [
            1229,
            1124
          ],
          "b_size": [
            1229,
            1124
          ]
        },
        {
          "index": 2,
          "a_sha256": "ea50ea25014317f3491da3d4fe1b2cc5239d329acb08aea15847b3df6f925f56",
          "b_sha256": "ea50ea25014317f3491da3d4fe1b2cc5239d329acb08aea15847b3df6f925f56",
          "same_hash": true,
          "a_size": [
            1229,
            1124
          ],
          "b_size": [
            1229,
            1124
          ]
        }
      ]
    },
    "C": {
      "same_visual_text": true,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "9f1d9992d905b534889e1bcda6ad580bb49534f280bcab509dad502acc057b58",
          "b_sha256": "9f1d9992d905b534889e1bcda6ad580bb49534f280bcab509dad502acc057b58",
          "same_hash": true,
          "a_size": [
            1229,
            1124
          ],
          "b_size": [
            1229,
            1124
          ]
        },
        {
          "index": 1,
          "a_sha256": "d5ce80b9f7715354fb9335bf5f55c70b9b3bca658d00f6525f04765c1f94f55b",
          "b_sha256": "d5ce80b9f7715354fb9335bf5f55c70b9b3bca658d00f6525f04765c1f94f55b",
          "same_hash": true,
          "a_size": [
            1229,
            1124
          ],
          "b_size": [
            1229,
            1124
          ]
        },
        {
          "index": 2,
          "a_sha256": "ea50ea25014317f3491da3d4fe1b2cc5239d329acb08aea15847b3df6f925f56",
          "b_sha256": "ea50ea25014317f3491da3d4fe1b2cc5239d329acb08aea15847b3df6f925f56",
          "same_hash": true,
          "a_size": [
            1229,
            1124
          ],
          "b_size": [
            1229,
            1124
          ]
        }
      ]
    },
    "D": {
      "same_visual_text": false,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "9f1d9992d905b534889e1bcda6ad580bb49534f280bcab509dad502acc057b58",
          "b_sha256": "9f1d9992d905b534889e1bcda6ad580bb49534f280bcab509dad502acc057b58",
          "same_hash": true,
          "a_size": [
            1229,
            1124
          ],
          "b_size": [
            1229,
            1124
          ]
        },
        {
          "index": 1,
          "a_sha256": "d5ce80b9f7715354fb9335bf5f55c70b9b3bca658d00f6525f04765c1f94f55b",
          "b_sha256": "d5ce80b9f7715354fb9335bf5f55c70b9b3bca658d00f6525f04765c1f94f55b",
          "same_hash": true,
          "a_size": [
            1229,
            1124
          ],
          "b_size": [
            1229,
            1124
          ]
        },
        {
          "index": 2,
          "a_sha256": "ea50ea25014317f3491da3d4fe1b2cc5239d329acb08aea15847b3df6f925f56",
          "b_sha256": "ea50ea25014317f3491da3d4fe1b2cc5239d329acb08aea15847b3df6f925f56",
          "same_hash": true,
          "a_size": [
            1229,
            1124
          ],
          "b_size": [
            1229,
            1124
          ]
        }
      ]
    }
  },
  "eb_gen_024_cat__original": {
    "B": {
      "same_visual_text": true,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "a5718c6dabed1964cfe2e81377b4cd3c3874e32205639089c2c46f310974b3e5",
          "b_sha256": "a5718c6dabed1964cfe2e81377b4cd3c3874e32205639089c2c46f310974b3e5",
          "same_hash": true,
          "a_size": [
            1229,
            1124
          ],
          "b_size": [
            1229,
            1124
          ]
        },
        {
          "index": 1,
          "a_sha256": "fe6976740ce66cf3b9e5e60d0d9f0ff52bf3e66d2d1623e7a91cb8e2bf296817",
          "b_sha256": "fe6976740ce66cf3b9e5e60d0d9f0ff52bf3e66d2d1623e7a91cb8e2bf296817",
          "same_hash": true,
          "a_size": [
            1229,
            1124
          ],
          "b_size": [
            1229,
            1124
          ]
        },
        {
          "index": 2,
          "a_sha256": "9c8c7ad6a643533e3ca1a4a148a618ec2e5ae700bcde291c59c9b8a69f90eefc",
          "b_sha256": "9c8c7ad6a643533e3ca1a4a148a618ec2e5ae700bcde291c59c9b8a69f90eefc",
          "same_hash": true,
          "a_size": [
            1229,
            1124
          ],
          "b_size": [
            1229,
            1124
          ]
        }
      ]
    },
    "C": {
      "same_visual_text": true,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "a5718c6dabed1964cfe2e81377b4cd3c3874e32205639089c2c46f310974b3e5",
          "b_sha256": "a5718c6dabed1964cfe2e81377b4cd3c3874e32205639089c2c46f310974b3e5",
          "same_hash": true,
          "a_size": [
            1229,
            1124
          ],
          "b_size": [
            1229,
            1124
          ]
        },
        {
          "index": 1,
          "a_sha256": "fe6976740ce66cf3b9e5e60d0d9f0ff52bf3e66d2d1623e7a91cb8e2bf296817",
          "b_sha256": "fe6976740ce66cf3b9e5e60d0d9f0ff52bf3e66d2d1623e7a91cb8e2bf296817",
          "same_hash": true,
          "a_size": [
            1229,
            1124
          ],
          "b_size": [
            1229,
            1124
          ]
        },
        {
          "index": 2,
          "a_sha256": "9c8c7ad6a643533e3ca1a4a148a618ec2e5ae700bcde291c59c9b8a69f90eefc",
          "b_sha256": "9c8c7ad6a643533e3ca1a4a148a618ec2e5ae700bcde291c59c9b8a69f90eefc",
          "same_hash": true,
          "a_size": [
            1229,
            1124
          ],
          "b_size": [
            1229,
            1124
          ]
        }
      ]
    },
    "D": {
      "same_visual_text": false,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "a5718c6dabed1964cfe2e81377b4cd3c3874e32205639089c2c46f310974b3e5",
          "b_sha256": "a5718c6dabed1964cfe2e81377b4cd3c3874e32205639089c2c46f310974b3e5",
          "same_hash": true,
          "a_size": [
            1229,
            1124
          ],
          "b_size": [
            1229,
            1124
          ]
        },
        {
          "index": 1,
          "a_sha256": "fe6976740ce66cf3b9e5e60d0d9f0ff52bf3e66d2d1623e7a91cb8e2bf296817",
          "b_sha256": "fe6976740ce66cf3b9e5e60d0d9f0ff52bf3e66d2d1623e7a91cb8e2bf296817",
          "same_hash": true,
          "a_size": [
            1229,
            1124
          ],
          "b_size": [
            1229,
            1124
          ]
        },
        {
          "index": 2,
          "a_sha256": "9c8c7ad6a643533e3ca1a4a148a618ec2e5ae700bcde291c59c9b8a69f90eefc",
          "b_sha256": "9c8c7ad6a643533e3ca1a4a148a618ec2e5ae700bcde291c59c9b8a69f90eefc",
          "same_hash": true,
          "a_size": [
            1229,
            1124
          ],
          "b_size": [
            1229,
            1124
          ]
        }
      ]
    }
  },
  "eb_gen_110_gecko__original": {
    "B": {
      "same_visual_text": true,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "9aeb6ea7e2f559ea0c064a6e2ea2dc8da1486a88407582e52515bdb8b0bc64b5",
          "b_sha256": "9aeb6ea7e2f559ea0c064a6e2ea2dc8da1486a88407582e52515bdb8b0bc64b5",
          "same_hash": true,
          "a_size": [
            307,
            233
          ],
          "b_size": [
            307,
            233
          ]
        },
        {
          "index": 1,
          "a_sha256": "ef3b207c17a52a1dc8dd1f0105b22bb02ab33c19063af9624b2f6fb58fa4494e",
          "b_sha256": "ef3b207c17a52a1dc8dd1f0105b22bb02ab33c19063af9624b2f6fb58fa4494e",
          "same_hash": true,
          "a_size": [
            307,
            233
          ],
          "b_size": [
            307,
            233
          ]
        },
        {
          "index": 2,
          "a_sha256": "4fe209d7498f89d98486c70b171fd87154c7819c9dd7401e3771038d998865a6",
          "b_sha256": "4fe209d7498f89d98486c70b171fd87154c7819c9dd7401e3771038d998865a6",
          "same_hash": true,
          "a_size": [
            307,
            233
          ],
          "b_size": [
            307,
            233
          ]
        }
      ]
    },
    "C": {
      "same_visual_text": true,
      "same_layout": false,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "9aeb6ea7e2f559ea0c064a6e2ea2dc8da1486a88407582e52515bdb8b0bc64b5",
          "b_sha256": "effea9a58ee0ee169af9a5908657d61574cf64f9603082cf4047a669bcb843f7",
          "same_hash": false,
          "a_size": [
            307,
            233
          ],
          "b_size": [
            1229,
            1107
          ]
        },
        {
          "index": 1,
          "a_sha256": "ef3b207c17a52a1dc8dd1f0105b22bb02ab33c19063af9624b2f6fb58fa4494e",
          "b_sha256": "59f062bf10d50f6c9aae87c712b34678b8c78838a7013c7a89346e43275ddb0b",
          "same_hash": false,
          "a_size": [
            307,
            233
          ],
          "b_size": [
            1229,
            1107
          ]
        },
        {
          "index": 2,
          "a_sha256": "4fe209d7498f89d98486c70b171fd87154c7819c9dd7401e3771038d998865a6",
          "b_sha256": "f9b024effed32cd0a3e6d8833f9ba561dc2429a349bc427d44bb670fc6e725aa",
          "same_hash": false,
          "a_size": [
            307,
            233
          ],
          "b_size": [
            1229,
            1107
          ]
        }
      ]
    },
    "D": {
      "same_visual_text": false,
      "same_layout": false,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "9aeb6ea7e2f559ea0c064a6e2ea2dc8da1486a88407582e52515bdb8b0bc64b5",
          "b_sha256": "effea9a58ee0ee169af9a5908657d61574cf64f9603082cf4047a669bcb843f7",
          "same_hash": false,
          "a_size": [
            307,
            233
          ],
          "b_size": [
            1229,
            1107
          ]
        },
        {
          "index": 1,
          "a_sha256": "ef3b207c17a52a1dc8dd1f0105b22bb02ab33c19063af9624b2f6fb58fa4494e",
          "b_sha256": "59f062bf10d50f6c9aae87c712b34678b8c78838a7013c7a89346e43275ddb0b",
          "same_hash": false,
          "a_size": [
            307,
            233
          ],
          "b_size": [
            1229,
            1107
          ]
        },
        {
          "index": 2,
          "a_sha256": "4fe209d7498f89d98486c70b171fd87154c7819c9dd7401e3771038d998865a6",
          "b_sha256": "f9b024effed32cd0a3e6d8833f9ba561dc2429a349bc427d44bb670fc6e725aa",
          "same_hash": false,
          "a_size": [
            307,
            233
          ],
          "b_size": [
            1229,
            1107
          ]
        }
      ]
    }
  },
  "genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95": {
    "B": {
      "same_visual_text": true,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "5528b8c3a2ab1ec7fad1eace48dc24cda069c7986a4971be12764fde4ec2f759",
          "b_sha256": "5528b8c3a2ab1ec7fad1eace48dc24cda069c7986a4971be12764fde4ec2f759",
          "same_hash": true,
          "a_size": [
            310,
            249
          ],
          "b_size": [
            310,
            249
          ]
        },
        {
          "index": 1,
          "a_sha256": "53546dcd9c708118fcd92a89e4499931dc6e4b7b497999514d4d6bdf022bbfea",
          "b_sha256": "53546dcd9c708118fcd92a89e4499931dc6e4b7b497999514d4d6bdf022bbfea",
          "same_hash": true,
          "a_size": [
            310,
            249
          ],
          "b_size": [
            310,
            249
          ]
        },
        {
          "index": 2,
          "a_sha256": "6cf89a3234c16d1a6d00bc4bbc5f59ce3370ee184fe3838c5261241d693fcb17",
          "b_sha256": "6cf89a3234c16d1a6d00bc4bbc5f59ce3370ee184fe3838c5261241d693fcb17",
          "same_hash": true,
          "a_size": [
            310,
            249
          ],
          "b_size": [
            310,
            249
          ]
        }
      ]
    },
    "C": {
      "same_visual_text": true,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "5528b8c3a2ab1ec7fad1eace48dc24cda069c7986a4971be12764fde4ec2f759",
          "b_sha256": "5528b8c3a2ab1ec7fad1eace48dc24cda069c7986a4971be12764fde4ec2f759",
          "same_hash": true,
          "a_size": [
            310,
            249
          ],
          "b_size": [
            310,
            249
          ]
        },
        {
          "index": 1,
          "a_sha256": "53546dcd9c708118fcd92a89e4499931dc6e4b7b497999514d4d6bdf022bbfea",
          "b_sha256": "53546dcd9c708118fcd92a89e4499931dc6e4b7b497999514d4d6bdf022bbfea",
          "same_hash": true,
          "a_size": [
            310,
            249
          ],
          "b_size": [
            310,
            249
          ]
        },
        {
          "index": 2,
          "a_sha256": "6cf89a3234c16d1a6d00bc4bbc5f59ce3370ee184fe3838c5261241d693fcb17",
          "b_sha256": "6cf89a3234c16d1a6d00bc4bbc5f59ce3370ee184fe3838c5261241d693fcb17",
          "same_hash": true,
          "a_size": [
            310,
            249
          ],
          "b_size": [
            310,
            249
          ]
        }
      ]
    },
    "D": {
      "same_visual_text": false,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "5528b8c3a2ab1ec7fad1eace48dc24cda069c7986a4971be12764fde4ec2f759",
          "b_sha256": "5528b8c3a2ab1ec7fad1eace48dc24cda069c7986a4971be12764fde4ec2f759",
          "same_hash": true,
          "a_size": [
            310,
            249
          ],
          "b_size": [
            310,
            249
          ]
        },
        {
          "index": 1,
          "a_sha256": "53546dcd9c708118fcd92a89e4499931dc6e4b7b497999514d4d6bdf022bbfea",
          "b_sha256": "53546dcd9c708118fcd92a89e4499931dc6e4b7b497999514d4d6bdf022bbfea",
          "same_hash": true,
          "a_size": [
            310,
            249
          ],
          "b_size": [
            310,
            249
          ]
        },
        {
          "index": 2,
          "a_sha256": "6cf89a3234c16d1a6d00bc4bbc5f59ce3370ee184fe3838c5261241d693fcb17",
          "b_sha256": "6cf89a3234c16d1a6d00bc4bbc5f59ce3370ee184fe3838c5261241d693fcb17",
          "same_hash": true,
          "a_size": [
            310,
            249
          ],
          "b_size": [
            310,
            249
          ]
        }
      ]
    }
  },
  "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95": {
    "B": {
      "same_visual_text": true,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "e04c2b949173f64b1417d29a4431c75852cc556160551c4065e663ca4a151e52",
          "b_sha256": "e04c2b949173f64b1417d29a4431c75852cc556160551c4065e663ca4a151e52",
          "same_hash": true,
          "a_size": [
            2811,
            1537
          ],
          "b_size": [
            2811,
            1537
          ]
        },
        {
          "index": 1,
          "a_sha256": "2a14f0a4218ae8306a9a69701b531c0e9a5b026397ea4da32624dbfac5596ed4",
          "b_sha256": "2a14f0a4218ae8306a9a69701b531c0e9a5b026397ea4da32624dbfac5596ed4",
          "same_hash": true,
          "a_size": [
            2811,
            1537
          ],
          "b_size": [
            2811,
            1537
          ]
        },
        {
          "index": 2,
          "a_sha256": "428453831cd57f0f488cc9aa178bf02fc169bc5b2df01186fe068d3cf74db82c",
          "b_sha256": "428453831cd57f0f488cc9aa178bf02fc169bc5b2df01186fe068d3cf74db82c",
          "same_hash": true,
          "a_size": [
            2811,
            1537
          ],
          "b_size": [
            2811,
            1537
          ]
        }
      ]
    },
    "C": {
      "same_visual_text": true,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "e04c2b949173f64b1417d29a4431c75852cc556160551c4065e663ca4a151e52",
          "b_sha256": "e04c2b949173f64b1417d29a4431c75852cc556160551c4065e663ca4a151e52",
          "same_hash": true,
          "a_size": [
            2811,
            1537
          ],
          "b_size": [
            2811,
            1537
          ]
        },
        {
          "index": 1,
          "a_sha256": "2a14f0a4218ae8306a9a69701b531c0e9a5b026397ea4da32624dbfac5596ed4",
          "b_sha256": "2a14f0a4218ae8306a9a69701b531c0e9a5b026397ea4da32624dbfac5596ed4",
          "same_hash": true,
          "a_size": [
            2811,
            1537
          ],
          "b_size": [
            2811,
            1537
          ]
        },
        {
          "index": 2,
          "a_sha256": "428453831cd57f0f488cc9aa178bf02fc169bc5b2df01186fe068d3cf74db82c",
          "b_sha256": "428453831cd57f0f488cc9aa178bf02fc169bc5b2df01186fe068d3cf74db82c",
          "same_hash": true,
          "a_size": [
            2811,
            1537
          ],
          "b_size": [
            2811,
            1537
          ]
        }
      ]
    },
    "D": {
      "same_visual_text": false,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "e04c2b949173f64b1417d29a4431c75852cc556160551c4065e663ca4a151e52",
          "b_sha256": "e04c2b949173f64b1417d29a4431c75852cc556160551c4065e663ca4a151e52",
          "same_hash": true,
          "a_size": [
            2811,
            1537
          ],
          "b_size": [
            2811,
            1537
          ]
        },
        {
          "index": 1,
          "a_sha256": "2a14f0a4218ae8306a9a69701b531c0e9a5b026397ea4da32624dbfac5596ed4",
          "b_sha256": "2a14f0a4218ae8306a9a69701b531c0e9a5b026397ea4da32624dbfac5596ed4",
          "same_hash": true,
          "a_size": [
            2811,
            1537
          ],
          "b_size": [
            2811,
            1537
          ]
        },
        {
          "index": 2,
          "a_sha256": "428453831cd57f0f488cc9aa178bf02fc169bc5b2df01186fe068d3cf74db82c",
          "b_sha256": "428453831cd57f0f488cc9aa178bf02fc169bc5b2df01186fe068d3cf74db82c",
          "same_hash": true,
          "a_size": [
            2811,
            1537
          ],
          "b_size": [
            2811,
            1537
          ]
        }
      ]
    }
  },
  "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95": {
    "B": {
      "same_visual_text": true,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "7fe5e9b1f622bc115b1c717fe0d72fd8d824187da5f467d02a234f8fe973cf77",
          "b_sha256": "7fe5e9b1f622bc115b1c717fe0d72fd8d824187da5f467d02a234f8fe973cf77",
          "same_hash": true,
          "a_size": [
            1908,
            1892
          ],
          "b_size": [
            1908,
            1892
          ]
        },
        {
          "index": 1,
          "a_sha256": "6323928f6098e94bef266501c6d4b425548cf6eef05c7f6bc2b52e90e4c15f1a",
          "b_sha256": "6323928f6098e94bef266501c6d4b425548cf6eef05c7f6bc2b52e90e4c15f1a",
          "same_hash": true,
          "a_size": [
            1908,
            1892
          ],
          "b_size": [
            1908,
            1892
          ]
        },
        {
          "index": 2,
          "a_sha256": "cee30ab3b979e44786154b1f9a4150fab18cc71c6f2439a062da4d09c3c3d725",
          "b_sha256": "cee30ab3b979e44786154b1f9a4150fab18cc71c6f2439a062da4d09c3c3d725",
          "same_hash": true,
          "a_size": [
            1908,
            1892
          ],
          "b_size": [
            1908,
            1892
          ]
        }
      ]
    },
    "C": {
      "same_visual_text": true,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "7fe5e9b1f622bc115b1c717fe0d72fd8d824187da5f467d02a234f8fe973cf77",
          "b_sha256": "7fe5e9b1f622bc115b1c717fe0d72fd8d824187da5f467d02a234f8fe973cf77",
          "same_hash": true,
          "a_size": [
            1908,
            1892
          ],
          "b_size": [
            1908,
            1892
          ]
        },
        {
          "index": 1,
          "a_sha256": "6323928f6098e94bef266501c6d4b425548cf6eef05c7f6bc2b52e90e4c15f1a",
          "b_sha256": "6323928f6098e94bef266501c6d4b425548cf6eef05c7f6bc2b52e90e4c15f1a",
          "same_hash": true,
          "a_size": [
            1908,
            1892
          ],
          "b_size": [
            1908,
            1892
          ]
        },
        {
          "index": 2,
          "a_sha256": "cee30ab3b979e44786154b1f9a4150fab18cc71c6f2439a062da4d09c3c3d725",
          "b_sha256": "cee30ab3b979e44786154b1f9a4150fab18cc71c6f2439a062da4d09c3c3d725",
          "same_hash": true,
          "a_size": [
            1908,
            1892
          ],
          "b_size": [
            1908,
            1892
          ]
        }
      ]
    },
    "D": {
      "same_visual_text": false,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "7fe5e9b1f622bc115b1c717fe0d72fd8d824187da5f467d02a234f8fe973cf77",
          "b_sha256": "7fe5e9b1f622bc115b1c717fe0d72fd8d824187da5f467d02a234f8fe973cf77",
          "same_hash": true,
          "a_size": [
            1908,
            1892
          ],
          "b_size": [
            1908,
            1892
          ]
        },
        {
          "index": 1,
          "a_sha256": "6323928f6098e94bef266501c6d4b425548cf6eef05c7f6bc2b52e90e4c15f1a",
          "b_sha256": "6323928f6098e94bef266501c6d4b425548cf6eef05c7f6bc2b52e90e4c15f1a",
          "same_hash": true,
          "a_size": [
            1908,
            1892
          ],
          "b_size": [
            1908,
            1892
          ]
        },
        {
          "index": 2,
          "a_sha256": "cee30ab3b979e44786154b1f9a4150fab18cc71c6f2439a062da4d09c3c3d725",
          "b_sha256": "cee30ab3b979e44786154b1f9a4150fab18cc71c6f2439a062da4d09c3c3d725",
          "same_hash": true,
          "a_size": [
            1908,
            1892
          ],
          "b_size": [
            1908,
            1892
          ]
        }
      ]
    }
  },
  "mnw__Real__DIV2K_valid_HR__0857__q95": {
    "B": {
      "same_visual_text": true,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "b978b6b6ba126dbd353b540d01f5ebacb0ea355edfe991dda61528f2ae193bdf",
          "b_sha256": "b978b6b6ba126dbd353b540d01f5ebacb0ea355edfe991dda61528f2ae193bdf",
          "same_hash": true,
          "a_size": [
            2205,
            1516
          ],
          "b_size": [
            2205,
            1516
          ]
        },
        {
          "index": 1,
          "a_sha256": "d62936dc339f7b2281438371d0689702c3418d0f1dc0fd6c6b84739f3dd97d8e",
          "b_sha256": "d62936dc339f7b2281438371d0689702c3418d0f1dc0fd6c6b84739f3dd97d8e",
          "same_hash": true,
          "a_size": [
            2205,
            1516
          ],
          "b_size": [
            2205,
            1516
          ]
        },
        {
          "index": 2,
          "a_sha256": "1131449f6c51c4d8be473f03e2ae539e8011e63e1cec24787d7b40f6458e9250",
          "b_sha256": "1131449f6c51c4d8be473f03e2ae539e8011e63e1cec24787d7b40f6458e9250",
          "same_hash": true,
          "a_size": [
            2205,
            1516
          ],
          "b_size": [
            2205,
            1516
          ]
        }
      ]
    },
    "C": {
      "same_visual_text": true,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "b978b6b6ba126dbd353b540d01f5ebacb0ea355edfe991dda61528f2ae193bdf",
          "b_sha256": "b978b6b6ba126dbd353b540d01f5ebacb0ea355edfe991dda61528f2ae193bdf",
          "same_hash": true,
          "a_size": [
            2205,
            1516
          ],
          "b_size": [
            2205,
            1516
          ]
        },
        {
          "index": 1,
          "a_sha256": "d62936dc339f7b2281438371d0689702c3418d0f1dc0fd6c6b84739f3dd97d8e",
          "b_sha256": "d62936dc339f7b2281438371d0689702c3418d0f1dc0fd6c6b84739f3dd97d8e",
          "same_hash": true,
          "a_size": [
            2205,
            1516
          ],
          "b_size": [
            2205,
            1516
          ]
        },
        {
          "index": 2,
          "a_sha256": "1131449f6c51c4d8be473f03e2ae539e8011e63e1cec24787d7b40f6458e9250",
          "b_sha256": "1131449f6c51c4d8be473f03e2ae539e8011e63e1cec24787d7b40f6458e9250",
          "same_hash": true,
          "a_size": [
            2205,
            1516
          ],
          "b_size": [
            2205,
            1516
          ]
        }
      ]
    },
    "D": {
      "same_visual_text": false,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "b978b6b6ba126dbd353b540d01f5ebacb0ea355edfe991dda61528f2ae193bdf",
          "b_sha256": "b978b6b6ba126dbd353b540d01f5ebacb0ea355edfe991dda61528f2ae193bdf",
          "same_hash": true,
          "a_size": [
            2205,
            1516
          ],
          "b_size": [
            2205,
            1516
          ]
        },
        {
          "index": 1,
          "a_sha256": "d62936dc339f7b2281438371d0689702c3418d0f1dc0fd6c6b84739f3dd97d8e",
          "b_sha256": "d62936dc339f7b2281438371d0689702c3418d0f1dc0fd6c6b84739f3dd97d8e",
          "same_hash": true,
          "a_size": [
            2205,
            1516
          ],
          "b_size": [
            2205,
            1516
          ]
        },
        {
          "index": 2,
          "a_sha256": "1131449f6c51c4d8be473f03e2ae539e8011e63e1cec24787d7b40f6458e9250",
          "b_sha256": "1131449f6c51c4d8be473f03e2ae539e8011e63e1cec24787d7b40f6458e9250",
          "same_hash": true,
          "a_size": [
            2205,
            1516
          ],
          "b_size": [
            2205,
            1516
          ]
        }
      ]
    }
  },
  "mnw__Real__DIV2K_valid_HR__0824__q95": {
    "B": {
      "same_visual_text": true,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "1f97e841f922843de02c26429e01cee0148e70e3b9049c0c05bd727ff03b8467",
          "b_sha256": "1f97e841f922843de02c26429e01cee0148e70e3b9049c0c05bd727ff03b8467",
          "same_hash": true,
          "a_size": [
            1699,
            1291
          ],
          "b_size": [
            1699,
            1291
          ]
        },
        {
          "index": 1,
          "a_sha256": "94e410037d0b32e3def999596f0b2f6e8a618325e796c88237d9587d32ebab85",
          "b_sha256": "94e410037d0b32e3def999596f0b2f6e8a618325e796c88237d9587d32ebab85",
          "same_hash": true,
          "a_size": [
            1699,
            1291
          ],
          "b_size": [
            1699,
            1291
          ]
        },
        {
          "index": 2,
          "a_sha256": "8a738d708007fd1a3eb941d0c406bfb95af1c50a95d1d412ea941295a8bddc7c",
          "b_sha256": "8a738d708007fd1a3eb941d0c406bfb95af1c50a95d1d412ea941295a8bddc7c",
          "same_hash": true,
          "a_size": [
            1699,
            1291
          ],
          "b_size": [
            1699,
            1291
          ]
        }
      ]
    },
    "C": {
      "same_visual_text": true,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "1f97e841f922843de02c26429e01cee0148e70e3b9049c0c05bd727ff03b8467",
          "b_sha256": "1f97e841f922843de02c26429e01cee0148e70e3b9049c0c05bd727ff03b8467",
          "same_hash": true,
          "a_size": [
            1699,
            1291
          ],
          "b_size": [
            1699,
            1291
          ]
        },
        {
          "index": 1,
          "a_sha256": "94e410037d0b32e3def999596f0b2f6e8a618325e796c88237d9587d32ebab85",
          "b_sha256": "94e410037d0b32e3def999596f0b2f6e8a618325e796c88237d9587d32ebab85",
          "same_hash": true,
          "a_size": [
            1699,
            1291
          ],
          "b_size": [
            1699,
            1291
          ]
        },
        {
          "index": 2,
          "a_sha256": "8a738d708007fd1a3eb941d0c406bfb95af1c50a95d1d412ea941295a8bddc7c",
          "b_sha256": "8a738d708007fd1a3eb941d0c406bfb95af1c50a95d1d412ea941295a8bddc7c",
          "same_hash": true,
          "a_size": [
            1699,
            1291
          ],
          "b_size": [
            1699,
            1291
          ]
        }
      ]
    },
    "D": {
      "same_visual_text": false,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "1f97e841f922843de02c26429e01cee0148e70e3b9049c0c05bd727ff03b8467",
          "b_sha256": "1f97e841f922843de02c26429e01cee0148e70e3b9049c0c05bd727ff03b8467",
          "same_hash": true,
          "a_size": [
            1699,
            1291
          ],
          "b_size": [
            1699,
            1291
          ]
        },
        {
          "index": 1,
          "a_sha256": "94e410037d0b32e3def999596f0b2f6e8a618325e796c88237d9587d32ebab85",
          "b_sha256": "94e410037d0b32e3def999596f0b2f6e8a618325e796c88237d9587d32ebab85",
          "same_hash": true,
          "a_size": [
            1699,
            1291
          ],
          "b_size": [
            1699,
            1291
          ]
        },
        {
          "index": 2,
          "a_sha256": "8a738d708007fd1a3eb941d0c406bfb95af1c50a95d1d412ea941295a8bddc7c",
          "b_sha256": "8a738d708007fd1a3eb941d0c406bfb95af1c50a95d1d412ea941295a8bddc7c",
          "same_hash": true,
          "a_size": [
            1699,
            1291
          ],
          "b_size": [
            1699,
            1291
          ]
        }
      ]
    }
  },
  "mnw__Real__DIV2K_valid_HR__0858__q95": {
    "B": {
      "same_visual_text": true,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "5df52335c4bd94cf328e4ba0028443608882bdcc94c4f31b73c9f70bb27302b7",
          "b_sha256": "5df52335c4bd94cf328e4ba0028443608882bdcc94c4f31b73c9f70bb27302b7",
          "same_hash": true,
          "a_size": [
            1971,
            1456
          ],
          "b_size": [
            1971,
            1456
          ]
        },
        {
          "index": 1,
          "a_sha256": "5c71f275a00ae47c65cf9c1b60c5403391cd3e85c609716bbc6b804c8754560a",
          "b_sha256": "5c71f275a00ae47c65cf9c1b60c5403391cd3e85c609716bbc6b804c8754560a",
          "same_hash": true,
          "a_size": [
            1971,
            1456
          ],
          "b_size": [
            1971,
            1456
          ]
        },
        {
          "index": 2,
          "a_sha256": "7433f0551f5bdd9c204204bfa2be2428720647084e2fdc2812210e3f0160972e",
          "b_sha256": "7433f0551f5bdd9c204204bfa2be2428720647084e2fdc2812210e3f0160972e",
          "same_hash": true,
          "a_size": [
            1971,
            1456
          ],
          "b_size": [
            1971,
            1456
          ]
        }
      ]
    },
    "C": {
      "same_visual_text": true,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "5df52335c4bd94cf328e4ba0028443608882bdcc94c4f31b73c9f70bb27302b7",
          "b_sha256": "5df52335c4bd94cf328e4ba0028443608882bdcc94c4f31b73c9f70bb27302b7",
          "same_hash": true,
          "a_size": [
            1971,
            1456
          ],
          "b_size": [
            1971,
            1456
          ]
        },
        {
          "index": 1,
          "a_sha256": "5c71f275a00ae47c65cf9c1b60c5403391cd3e85c609716bbc6b804c8754560a",
          "b_sha256": "5c71f275a00ae47c65cf9c1b60c5403391cd3e85c609716bbc6b804c8754560a",
          "same_hash": true,
          "a_size": [
            1971,
            1456
          ],
          "b_size": [
            1971,
            1456
          ]
        },
        {
          "index": 2,
          "a_sha256": "7433f0551f5bdd9c204204bfa2be2428720647084e2fdc2812210e3f0160972e",
          "b_sha256": "7433f0551f5bdd9c204204bfa2be2428720647084e2fdc2812210e3f0160972e",
          "same_hash": true,
          "a_size": [
            1971,
            1456
          ],
          "b_size": [
            1971,
            1456
          ]
        }
      ]
    },
    "D": {
      "same_visual_text": false,
      "same_layout": true,
      "same_image_count": true,
      "images": [
        {
          "index": 0,
          "a_sha256": "5df52335c4bd94cf328e4ba0028443608882bdcc94c4f31b73c9f70bb27302b7",
          "b_sha256": "5df52335c4bd94cf328e4ba0028443608882bdcc94c4f31b73c9f70bb27302b7",
          "same_hash": true,
          "a_size": [
            1971,
            1456
          ],
          "b_size": [
            1971,
            1456
          ]
        },
        {
          "index": 1,
          "a_sha256": "5c71f275a00ae47c65cf9c1b60c5403391cd3e85c609716bbc6b804c8754560a",
          "b_sha256": "5c71f275a00ae47c65cf9c1b60c5403391cd3e85c609716bbc6b804c8754560a",
          "same_hash": true,
          "a_size": [
            1971,
            1456
          ],
          "b_size": [
            1971,
            1456
          ]
        },
        {
          "index": 2,
          "a_sha256": "7433f0551f5bdd9c204204bfa2be2428720647084e2fdc2812210e3f0160972e",
          "b_sha256": "7433f0551f5bdd9c204204bfa2be2428720647084e2fdc2812210e3f0160972e",
          "same_hash": true,
          "a_size": [
            1971,
            1456
          ],
          "b_size": [
            1971,
            1456
          ]
        }
      ]
    }
  }
}

## 环境

{
  "B": {
    "gpu_query": "NVIDIA GeForce RTX 4080 SUPER, 32760 MiB, 580.105.08",
    "cuda_visible_devices": null,
    "torch": "2.5.1+cu124",
    "cuda": "12.4",
    "cudnn": 90100,
    "device": "NVIDIA GeForce RTX 4080 SUPER",
    "device_capability": [
      8,
      9
    ],
    "device_total_memory_gb": 33.79,
    "flash_sdp": true,
    "mem_efficient_sdp": true,
    "math_sdp": true,
    "transformers": "5.14.0",
    "model_identity": {
      "name": "Qwen3-VL-8B-Instruct",
      "checkpoint": "Qwen/Qwen3-VL-8B-Instruct",
      "revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
      "licence": "apache-2.0",
      "dtype": "bfloat16",
      "inference_mode": "non-thinking",
      "thinking_supported_by_template": false,
      "generation": {
        "temperature": 0.0,
        "do_sample": false,
        "max_new_tokens": 1024
      },
      "snapshot": "/root/.cache/huggingface/hub/models--Qwen--Qwen3-VL-8B-Instruct/snapshots/0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
      "shards": [
        "model-00001-of-00004.safetensors",
        "model-00002-of-00004.safetensors",
        "model-00003-of-00004.safetensors",
        "model-00004-of-00004.safetensors"
      ],
      "shard_bytes": 17534339512,
      "index_sha256": "520b2e05079402e9",
      "local_files_only": true
    },
    "attn_implementation": "sdpa",
    "torch_dtype": "torch.bfloat16"
  },
  "C": {
    "gpu_query": "NVIDIA GeForce RTX 4080 SUPER, 32760 MiB, 580.105.08",
    "cuda_visible_devices": null,
    "torch": "2.5.1+cu124",
    "cuda": "12.4",
    "cudnn": 90100,
    "device": "NVIDIA GeForce RTX 4080 SUPER",
    "device_capability": [
      8,
      9
    ],
    "device_total_memory_gb": 33.79,
    "flash_sdp": true,
    "mem_efficient_sdp": true,
    "math_sdp": true,
    "transformers": "5.14.0",
    "model_identity": {
      "name": "Qwen3-VL-8B-Instruct",
      "checkpoint": "Qwen/Qwen3-VL-8B-Instruct",
      "revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
      "licence": "apache-2.0",
      "dtype": "bfloat16",
      "inference_mode": "non-thinking",
      "thinking_supported_by_template": false,
      "generation": {
        "temperature": 0.0,
        "do_sample": false,
        "max_new_tokens": 1024
      },
      "snapshot": "/root/.cache/huggingface/hub/models--Qwen--Qwen3-VL-8B-Instruct/snapshots/0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
      "shards": [
        "model-00001-of-00004.safetensors",
        "model-00002-of-00004.safetensors",
        "model-00003-of-00004.safetensors",
        "model-00004-of-00004.safetensors"
      ],
      "shard_bytes": 17534339512,
      "index_sha256": "520b2e05079402e9",
      "local_files_only": true
    },
    "attn_implementation": "sdpa",
    "torch_dtype": "torch.bfloat16"
  }
}

## 限制

- Historical tensor/token-id hashes were not recorded; comparisons use prompt_text, raw_output, image hashes/sizes, and input_stats when present.
- A historical GPU/driver/CUDA/PyTorch versions are not available in the §14.113.2 run_meta; mark unknown.
- A artifacts exist under traces/evidence and are compared by sha256 when present.
