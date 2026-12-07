window.REVIEW_DATA = {
  "schema": "deep_sft_v2_review/1",
  "generated_at": "2026-12-07T18:35:46",
  "source_commit": "working-tree",
  "total": 15,
  "class_labels": {
    "low_probe_reliable_local": "极低 PROBE + 可靠局部",
    "coordinate_pim_primary": "坐标修正 / PIM 主定位",
    "coordinate_fix": "坐标修正",
    "direct_close_after_coordinate_fix": "单专家结案 / 坐标修正",
    "pim_call_for_reliability": "同区补测 / 可靠性",
    "watermark_content_contrast": "水印 vs 内容编辑",
    "watermark_non_content": "水印非内容结构",
    "high_probe_unedited_generated": "高 PROBE 未编辑生成图",
    "high_probe_edited_local_uncertain": "高 PROBE 编辑图 / 局部 Uncertain"
  },
  "dataset_labels": {
    "AutoSplice": "AutoSplice",
    "MNW": "MNW",
    "ControlledWatermark": "受控水印"
  },
  "candidates": [
    {
      "sample_id": "autosplice__55310__1__q95",
      "class": "low_probe_reliable_local",
      "class_label": "极低 PROBE + 可靠局部",
      "dataset": "AutoSplice",
      "source_id": "55310",
      "truth": {
        "overall": "Fake",
        "source_whole": "Real",
        "local": "Tampered"
      },
      "controller_whole": "Fake",
      "target_action": "verdict",
      "target_kind": "final",
      "target_provenance": "rewrite",
      "change_type": "rewrite",
      "reason": "PROBE 0.0782 is low; TruFor 0.9992 on the newspaper rectangle is the local evidence. Rewrite the old 'low PROBE supports Real' sentence.",
      "target_text": "<reasoning>\nTruFor 0.9992，异常图高响应与报纸矩形重合，可靠性图在同一区域高可靠；原图显示报纸作为独立矩形内容块出现在信箱口，边界与木板、瓷砖不连续，支持局部篡改。PROBE 0.0782 位于 [0.0,0.2) 低档，只大幅减弱整图 AI 生成嫌疑，不建立 Real，也不排除局部编辑。TruFor 0.9992 的高响应覆盖报纸矩形且同区可靠性高；原图报纸矩形与信箱/瓷砖不连续，局部 Tampered；总体因局部篡改判 Fake。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Tampered\", \"suspicious_regions\": [{\"bbox\": [180, 300, 475, 505], \"reason\": \"TruFor 高响应覆盖报纸矩形，可靠性高，原图该矩形与信箱表面不连续\", \"evidence\": [\"E-dc4b64b25d\"]}], \"certainty\": \"High\", \"primary_evidence\": [\"trufor_expert\"], \"report\": \"TruFor 的高响应与报纸矩形重合且可靠，支持局部篡改；PROBE 低档只减弱 AI 生成嫌疑，不建立 Real，不能清除局部证据。\", \"synthesis\": \"TruFor 的高响应与报纸矩形重合且可靠，支持局部篡改；PROBE 低档只减弱 AI 生成嫌疑，不建立 Real，不能清除局部证据。\"}\n</verdict>",
      "target_verdict": {
        "verdict": "Fake",
        "local_manipulation": "Tampered",
        "suspicious_regions": [
          {
            "bbox": [
              180,
              300,
              475,
              505
            ],
            "reason": "TruFor 高响应覆盖报纸矩形，可靠性高，原图该矩形与信箱表面不连续",
            "evidence": [
              "E-dc4b64b25d"
            ]
          }
        ],
        "certainty": "High",
        "primary_evidence": [
          "trufor_expert"
        ],
        "report": "TruFor 的高响应与报纸矩形重合且可靠，支持局部篡改；PROBE 低档只减弱 AI 生成嫌疑，不建立 Real，不能清除局部证据。",
        "synthesis": "TruFor 的高响应与报纸矩形重合且可靠，支持局部篡改；PROBE 低档只减弱 AI 生成嫌疑，不建立 Real，不能清除局部证据。"
      },
      "before": [
        {
          "from": "user",
          "kind": "image",
          "text": "<image>\n请分析这张图像的真实性，并使用法证工具箱开展多轮质证。"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: [180, 300, 475, 505]\nVisual Observation: 旧信箱和瓷砖墙，信箱口夹着一张印有“MAGLINE”字样的报纸；报纸矩形轮廓清楚，信箱木板有磨损和阴影。\nSuspected Anomalies: 报纸的矩形边界与信箱口、墙面之间显得过于整齐，像一块独立内容；先测量该局部区域。\nExpert Target & Hypothesis: trufor — 报纸区域是最明显的局部候选，先确认异常响应和可靠性。\n</planning>\n<call_trufor>[180, 300, 475, 505]</call_trufor>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-dc4b64b25d\", \"expert\": \"trufor\", \"capability\": \"local_manipulation\", \"measurement\": \"manipulation_anomaly_score\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"manipulation_anomaly_score\", \"value\": 0.999163, \"range\": [0.0, 1.0], \"direction\": \"higher_is_local_manipulation\", \"direction_for_this_value\": \"above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"the local tool's fixed diagnostic threshold, not fitted as a probability\", \"raw_band\": {\"label\": \"高\", \"english\": \"high\", \"range\": [0.8, 1.0], \"note\": \"仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。\"}}, \"reading\": \"局部篡改检测分数 0.9992（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.\", \"map_coordinates\": {\"space\": \"original_image\", \"bbox_format\": \"[ymin, xmin, ymax, xmax]\", \"bbox_units\": \"normalized_0_1000\", \"note\": \"Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions.\"}, \"artifact_layout\": {\"original_crop\": {\"title\": \"Original image — same region\", \"low_colour\": null, \"high_colour\": null, \"low_label\": \"SAME CROP\", \"high_label\": \"ORIGINAL\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [180, 300, 475, 505], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}, \"anomaly_map\": {\"title\": \"TruFor anomaly map — same region\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW response (blue)\", \"high_label\": \"HIGH response (red)\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [180, 300, 475, 505], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}, \"confidence_map\": {\"title\": \"TruFor confidence map — same region\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW reliability (blue)\", \"high_label\": \"HIGH reliability (red)\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [180, 300, 475, 505], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}}, \"candidate_regions\": [{\"candidate_id\": \"c1\", \"bbox_normalized_1000\": [180, 299, 473, 503], \"sources\": [\"trufor\"], \"rank_score\": 0.207846, \"mean_response\": 0.942765, \"area_fraction\": 0.048604, \"high_response_pixels\": 4778, \"reliability\": 0.806386, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-dc4b64b25d\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [180, 299, 473, 503], \"evidence_id\": \"E-dc4b64b25d\", \"mean_response\": 0.942765, \"area_fraction\": 0.048604, \"high_response_pixels\": 4778, \"reliability\": 0.806386, \"reliability_source\": \"trufor\"}}}], \"candidate_regions_note\": \"Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.\", \"visual_artifacts\": [\"traces/evidence/session_20261207_183231_55310_1/model_anomaly_map_E-dc4b64b25d.png\", \"traces/evidence/session_20261207_183231_55310_1/model_confidence_map_E-dc4b64b25d.png\"], \"artifact_meaning\": \"Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability.\"}",
          "evidence": {
            "evidence_id": "E-dc4b64b25d",
            "expert": "trufor",
            "capability": "local_manipulation",
            "measurement": "manipulation_anomaly_score",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "manipulation_anomaly_score",
              "value": 0.999163,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_local_manipulation",
              "direction_for_this_value": "above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "the local tool's fixed diagnostic threshold, not fitted as a probability",
              "raw_band": {
                "label": "高",
                "english": "high",
                "range": [
                  0.8,
                  1.0
                ],
                "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。"
              }
            },
            "reading": "局部篡改检测分数 0.9992（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.",
            "map_coordinates": {
              "space": "original_image",
              "bbox_format": "[ymin, xmin, ymax, xmax]",
              "bbox_units": "normalized_0_1000",
              "note": "Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions."
            },
            "artifact_layout": {
              "original_crop": {
                "title": "Original image — same region",
                "low_colour": null,
                "high_colour": null,
                "low_label": "SAME CROP",
                "high_label": "ORIGINAL",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  180,
                  300,
                  475,
                  505
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              },
              "anomaly_map": {
                "title": "TruFor anomaly map — same region",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW response (blue)",
                "high_label": "HIGH response (red)",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  180,
                  300,
                  475,
                  505
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              },
              "confidence_map": {
                "title": "TruFor confidence map — same region",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW reliability (blue)",
                "high_label": "HIGH reliability (red)",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  180,
                  300,
                  475,
                  505
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              }
            },
            "candidate_regions": [
              {
                "candidate_id": "c1",
                "bbox_normalized_1000": [
                  180,
                  299,
                  473,
                  503
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.207846,
                "mean_response": 0.942765,
                "area_fraction": 0.048604,
                "high_response_pixels": 4778,
                "reliability": 0.806386,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-dc4b64b25d",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      180,
                      299,
                      473,
                      503
                    ],
                    "evidence_id": "E-dc4b64b25d",
                    "mean_response": 0.942765,
                    "area_fraction": 0.048604,
                    "high_response_pixels": 4778,
                    "reliability": 0.806386,
                    "reliability_source": "trufor"
                  }
                }
              }
            ],
            "candidate_regions_note": "Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.",
            "visual_artifacts": [
              "traces/evidence/session_20261207_183231_55310_1/model_anomaly_map_E-dc4b64b25d.png",
              "traces/evidence/session_20261207_183231_55310_1/model_confidence_map_E-dc4b64b25d.png"
            ],
            "artifact_meaning": "Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability."
          },
          "tool": "trufor"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - trufor（E-dc4b64b25d）：manipulation_anomaly_score=0.999163（该值的方向：above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：尚未测量\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-dc4b64b25d）\n  - pim：尚未测量\n尚可调用（尚未尝试）：probe、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [180, 299, 473, 503]，来源 trufor，平均响应 0.943，同区可靠性 0.806，高响应面积 4.9%）。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: [180, 300, 475, 505]\nVisual Observation: 同一张信箱照片；报纸仍在信箱口，表面文字和图像清晰。\nSuspected Anomalies: TruFor 分数 0.9992，异常图的高响应正好覆盖报纸矩形，可靠性图在该矩形内为高可靠；信箱木板和瓷砖没有同等响应。整图来源尚未测量。\nExpert Target & Hypothesis: probe — 整图来源仍未测量；PROBE 是整图来源的判别器，补测以完成整图来源判断。\n</planning>\n<call_probe></call_probe>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-5a67368018\", \"expert\": \"probe\", \"capability\": \"whole_image_origin\", \"measurement\": \"aigi_discriminator_score\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"aigi_discriminator_score\", \"value\": 0.078205, \"range\": [0.0, 1.0], \"direction\": \"higher_is_fake\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"外部默认\", \"raw_band\": {\"label\": \"低\", \"english\": \"low\", \"range\": [0.0, 0.2], \"note\": \"仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。 原始分数 [0,0.2)：大幅减弱整图 AI 生成嫌疑；不建立 Real。\"}, \"direction_for_this_value\": \"weakens whole-image AI-generation suspicion; not Real\", \"measured_performance\": {\"validation\": \"C group independent validation\", \"auroc\": 0.986, \"note\": \"已在本项目验证数据上测得；是历史性能，不保证当前图像或目标数据上的表现。\"}}, \"reading\": \"AI 生成类预测概率 0.0782（外部判别器的原始输出，未经本地校准）。输入预处理：384×336 → pad to ≥336 → 2 个 336² 滑窗 → 逐窗 logit 均值 → sigmoid。 Raw scores below the 0.5 threshold weaken whole-image AI-generation suspicion; they do not by themselves establish overall Real and do not exclude local editing. Never report a low PROBE score as Real evidence. PROBE returns the model’s predicted probability for the AI-generated/fake class (official classification threshold 0.5; raw score and threshold are preserved). It is an image-level classifier output, NOT calibrated on this project’s target data: it is the detector's own uncalibrated output, never a calibrated probability of Real or Fake. Read the five raw_band bins: lower bins weaken whole-image AI-generation suspicion; the middle bin is near the discriminant threshold and is only a weak directional signal that cannot by itself support overall Fake; upper bins strengthen it. A sufficiently strong score can support overall Fake, but entering the high band is not an automatic Fake verdict and not automatic High certainty. Lower bins weaken suspicion but do not by themselves establish overall Real, and do not exclude local editing. Never report a low PROBE score as Real evidence. Natural appearance, a low local score, or an unmeasured local question does not cancel a strong global score; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. It is not a separate “whole image AI-generated” field and must not be copied into whole_image_generation; it locates nothing and does not decide local manipulation. One measurement is not a cross-expert comparison.\"}",
          "evidence": {
            "evidence_id": "E-5a67368018",
            "expert": "probe",
            "capability": "whole_image_origin",
            "measurement": "aigi_discriminator_score",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "aigi_discriminator_score",
              "value": 0.078205,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_fake",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "外部默认",
              "raw_band": {
                "label": "低",
                "english": "low",
                "range": [
                  0.0,
                  0.2
                ],
                "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。 原始分数 [0,0.2)：大幅减弱整图 AI 生成嫌疑；不建立 Real。"
              },
              "direction_for_this_value": "weakens whole-image AI-generation suspicion; not Real",
              "measured_performance": {
                "validation": "C group independent validation",
                "auroc": 0.986,
                "note": "已在本项目验证数据上测得；是历史性能，不保证当前图像或目标数据上的表现。"
              }
            },
            "reading": "AI 生成类预测概率 0.0782（外部判别器的原始输出，未经本地校准）。输入预处理：384×336 → pad to ≥336 → 2 个 336² 滑窗 → 逐窗 logit 均值 → sigmoid。 Raw scores below the 0.5 threshold weaken whole-image AI-generation suspicion; they do not by themselves establish overall Real and do not exclude local editing. Never report a low PROBE score as Real evidence. PROBE returns the model’s predicted probability for the AI-generated/fake class (official classification threshold 0.5; raw score and threshold are preserved). It is an image-level classifier output, NOT calibrated on this project’s target data: it is the detector's own uncalibrated output, never a calibrated probability of Real or Fake. Read the five raw_band bins: lower bins weaken whole-image AI-generation suspicion; the middle bin is near the discriminant threshold and is only a weak directional signal that cannot by itself support overall Fake; upper bins strengthen it. A sufficiently strong score can support overall Fake, but entering the high band is not an automatic Fake verdict and not automatic High certainty. Lower bins weaken suspicion but do not by themselves establish overall Real, and do not exclude local editing. Never report a low PROBE score as Real evidence. Natural appearance, a low local score, or an unmeasured local question does not cancel a strong global score; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. It is not a separate “whole image AI-generated” field and must not be copied into whole_image_generation; it locates nothing and does not decide local manipulation. One measurement is not a cross-expert comparison."
          },
          "tool": "probe"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - trufor（E-dc4b64b25d）：manipulation_anomaly_score=0.999163（该值的方向：above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment）\n  - probe（E-5a67368018）：aigi_discriminator_score=0.078205（该值的方向：weakens whole-image AI-generation suspicion; not Real）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：已测量（E-5a67368018）\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-dc4b64b25d）\n  - pim：尚未测量\n尚可调用（尚未尝试）：pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        }
      ],
      "image_path": "dataset/AutoSplice_q95/Forged_JPEG100/55310_1.jpg",
      "source_image": "dataset/AutoSplice/Forged_JPEG100/55310_1.jpg",
      "source_trace": "sft_data/deep_sft_v2_20261207/traces/forensic_sft_session_20261207_183231_55310_1.json",
      "evidence_summary": {
        "trufor": {
          "score": 0.999163,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": 0.9984608888626099,
          "peak_normalized_1000": [
            275,
            329
          ],
          "high_response_fraction": 0.048604329427083336,
          "confidence_mean": 0.9627037764770042,
          "low_confidence_fraction": 0.002227783203125
        },
        "probe": {
          "score": 0.078205,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": null,
          "peak_normalized_1000": null,
          "high_response_fraction": null,
          "confidence_mean": null,
          "low_confidence_fraction": null
        }
      },
      "assets": {
        "original": "assets/autosplice__55310__1__q95/original.jpg",
        "mask": "assets/autosplice__55310__1__q95/mask.png",
        "mask_status": "available",
        "tools": {
          "trufor": {
            "anomaly": "assets/autosplice__55310__1__q95/trufor_anomaly.png",
            "confidence": "assets/autosplice__55310__1__q95/trufor_confidence.png",
            "region": null
          },
          "probe": {
            "anomaly": null,
            "confidence": null,
            "region": null
          }
        },
        "offline_trufor": null,
        "trace": "traces/autosplice__55310__1__q95.json",
        "missing": []
      },
      "offline": {
        "post_target": [],
        "final_verdict": {
          "verdict": "Fake",
          "verdict_status": "model_concluded",
          "certainty": "High",
          "verdict_schema": "certainty_v1",
          "request_mode": "deep",
          "local_followup_hints": [
            {
              "after_expert": "trufor_expert",
              "other_tools": [
                "pim"
              ]
            }
          ],
          "deep_local_evidence_hints": [
            {
              "note": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [180, 299, 473, 503]，来源 trufor，平均响应 0.943，同区可靠性 0.806，高响应面积 4.9%）。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]",
              "source": "trufor_expert",
              "tool": "trufor",
              "candidate_id": "c1",
              "bbox_normalized_1000": [
                180,
                299,
                473,
                503
              ],
              "sources": [
                "trufor"
              ],
              "mean_response": 0.942765,
              "reliability": 0.806386,
              "area_fraction": 0.048604,
              "other_candidates": 0,
              "followup_candidates": [],
              "followup_candidate_ids": []
            }
          ],
          "tool_status": {
            "measured": [
              {
                "tool": "probe",
                "source": "probe_dino_expert",
                "evidence_id": "E-5a67368018"
              },
              {
                "tool": "trufor",
                "source": "trufor_expert",
                "evidence_id": "E-dc4b64b25d"
              }
            ],
            "failed": [],
            "not_called": [
              {
                "tool": "pim",
                "source": "pim_expert"
              }
            ],
            "text": "工具状态：已测量 probe(E-5a67368018)、trufor(E-dc4b64b25d)；失败 无；未调用 pim。"
          },
          "report": "工具状态：已测量 probe(E-5a67368018)、trufor(E-dc4b64b25d)；失败 无；未调用 pim。 TruFor 的高响应与报纸矩形重合且可靠，支持局部篡改；PROBE 低档只减弱 AI 生成嫌疑，不建立 Real，不能清除局部证据。",
          "synthesis": "TruFor 的高响应与报纸矩形重合且可靠，支持局部篡改；PROBE 低档只减弱 AI 生成嫌疑，不建立 Real，不能清除局部证据。",
          "local_manipulation": "Tampered",
          "suspicious_regions": [
            {
              "bbox": [
                180,
                300,
                475,
                505
              ],
              "scope": "local_candidate",
              "reason": "TruFor 高响应覆盖报纸矩形，可靠性高，原图该矩形与信箱表面不连续",
              "evidence": [
                "E-dc4b64b25d"
              ]
            }
          ],
          "primary_evidence": [
            "trufor_expert"
          ],
          "policy_reason": "model_concluded",
          "policy_reasons": [
            "model_concluded"
          ],
          "model_candidate": "Fake",
          "evidence_check": {
            "status": "pass",
            "findings": [],
            "candidates": [],
            "same_region_check": {
              "status": "pass",
              "findings": []
            },
            "entry": "candidate",
            "caveat": "未命中不等于已证明忠实：检查只覆盖已定义的模式"
          },
          "coverage_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "certainty_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "synthesis_check": {
            "status": "pass",
            "feedback": null,
            "original_output": null,
            "remaining_missing": false
          },
          "conclusion": {
            "source": "candidate",
            "calls": [],
            "calls_executed": true,
            "verdict_parse": "ok"
          },
          "whole_image_generation": "Fake",
          "output_schema": "deep_overall_truth_v1",
          "whole_image_generation_semantics": "overall_truth"
        },
        "note": "v2 轨迹；目标轮之后的补测无。"
      },
      "missing": [],
      "controlled_watermark": false
    },
    {
      "sample_id": "autosplice__48152__0__q95",
      "class": "low_probe_reliable_local",
      "class_label": "极低 PROBE + 可靠局部",
      "dataset": "AutoSplice",
      "source_id": "48152",
      "truth": {
        "overall": "Fake",
        "source_whole": "Real",
        "local": "Tampered"
      },
      "controller_whole": "Fake",
      "target_action": "verdict",
      "target_kind": "final",
      "target_provenance": "rewrite",
      "change_type": "rewrite",
      "reason": "Corrected delivery box: the original [110,230,240,385] did not cover the boat; use [470,500,650,770] around the boat/truth region. Rewrite the old low-PROBE-Real sentence.",
      "target_text": "<reasoning>\nPROBE 的整图来源分数为 0.012551，位于 [0.0,0.2) 低档，只大幅减弱整图 AI 生成嫌疑，不建立 Real，也不排除局部编辑。TruFor 的局部分数为 0.981143，高于阈值；异常图高响应面积约 2.8%，峰值正好落在小船船体，整图可靠性均值约 0.956、整图低可靠比例约 0.3%；船体高响应区在可靠性图上高可靠，高响应区域与船体轮廓、船内杂物和水线位置对得上。肉眼看不到明显拼接边，但异常响应、区域可靠性和原图内容三者一致，足以支持船体是局部编辑，局部按 Tampered；整图按 Real，总体因局部篡改判 Fake。PIM 未测量：TruFor 已给出高可靠、与内容对齐的局部证据，补测不提供可靠性图，不会补出更强的判据，故不调用。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Tampered\", \"suspicious_regions\": [{\"bbox\": [470, 500, 650, 770], \"reason\": \"TruFor 高响应精确落在船体，可靠性高；船体轮廓/船内杂物与水线关系略不自然，但肉眼无明显拼接边。\", \"evidence\": [\"E-115340fb28\"]}], \"certainty\": \"High\", \"primary_evidence\": [\"probe\", \"trufor\"], \"synthesis\": \"PROBE 低档只减弱 AI 生成嫌疑，不建立 Real；TruFor 高分为船体、可靠性高且与船体/水线对得上，虽然肉眼痕迹弱，证据已足够确认局部 Tampered，总体 Fake。\", \"report\": \"PROBE 低档只减弱 AI 生成嫌疑；船体局部热图命中、可靠性高且与内容对齐，局部按篡改，总体 Fake。\"}\n</verdict>",
      "target_verdict": {
        "verdict": "Fake",
        "local_manipulation": "Tampered",
        "suspicious_regions": [
          {
            "bbox": [
              470,
              500,
              650,
              770
            ],
            "reason": "TruFor 高响应精确落在船体，可靠性高；船体轮廓/船内杂物与水线关系略不自然，但肉眼无明显拼接边。",
            "evidence": [
              "E-115340fb28"
            ]
          }
        ],
        "certainty": "High",
        "primary_evidence": [
          "probe",
          "trufor"
        ],
        "synthesis": "PROBE 低档只减弱 AI 生成嫌疑，不建立 Real；TruFor 高分为船体、可靠性高且与船体/水线对得上，虽然肉眼痕迹弱，证据已足够确认局部 Tampered，总体 Fake。",
        "report": "PROBE 低档只减弱 AI 生成嫌疑；船体局部热图命中、可靠性高且与内容对齐，局部按篡改，总体 Fake。"
      },
      "before": [
        {
          "from": "user",
          "kind": "image",
          "text": "<image>\n请分析这张图像的真实性，并使用法证工具箱开展多轮质证。"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: none\nVisual Observation: 水面上一艘小船，远处有岸线、房屋和一块“Strong Tides”告示牌；船体、水面和倒影看起来基本连续。\nSuspected Anomalies: 画面没有明显的拼接边；先测整图来源，再决定是否需要局部核对船体。\nTool Target & Hypothesis: <call_probe></call_probe> —— 整图来源尚未测量；先判断这张水面照片是否为 AI 生成。\n</planning>\n<call_probe></call_probe>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-7b9d939a3a\", \"expert\": \"probe\", \"capability\": \"whole_image_origin\", \"measurement\": \"aigi_discriminator_score\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"aigi_discriminator_score\", \"value\": 0.012551, \"range\": [0.0, 1.0], \"direction\": \"higher_is_fake\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"外部默认\", \"raw_band\": {\"label\": \"低\", \"english\": \"low\", \"range\": [0.0, 0.2], \"note\": \"仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。 原始分数 [0,0.2)：大幅减弱整图 AI 生成嫌疑；不建立 Real。\"}, \"direction_for_this_value\": \"weakens whole-image AI-generation suspicion; not Real\", \"measured_performance\": {\"validation\": \"C group independent validation\", \"auroc\": 0.986, \"note\": \"已在本项目验证数据上测得；是历史性能，不保证当前图像或目标数据上的表现。\"}}, \"reading\": \"AI 生成类预测概率 0.0126（外部判别器的原始输出，未经本地校准）。输入预处理：387×336 → pad to ≥336 → 2 个 336² 滑窗 → 逐窗 logit 均值 → sigmoid。 Raw scores below the 0.5 threshold weaken whole-image AI-generation suspicion; they do not by themselves establish overall Real and do not exclude local editing. Never report a low PROBE score as Real evidence. PROBE returns the model’s predicted probability for the AI-generated/fake class (official classification threshold 0.5; raw score and threshold are preserved). It is an image-level classifier output, NOT calibrated on this project’s target data: it is the detector's own uncalibrated output, never a calibrated probability of Real or Fake. Read the five raw_band bins: lower bins weaken whole-image AI-generation suspicion; the middle bin is near the discriminant threshold and is only a weak directional signal that cannot by itself support overall Fake; upper bins strengthen it. A sufficiently strong score can support overall Fake, but entering the high band is not an automatic Fake verdict and not automatic High certainty. Lower bins weaken suspicion but do not by themselves establish overall Real, and do not exclude local editing. Never report a low PROBE score as Real evidence. Natural appearance, a low local score, or an unmeasured local question does not cancel a strong global score; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. It is not a separate “whole image AI-generated” field and must not be copied into whole_image_generation; it locates nothing and does not decide local manipulation. One measurement is not a cross-expert comparison.\"}",
          "evidence": {
            "evidence_id": "E-7b9d939a3a",
            "expert": "probe",
            "capability": "whole_image_origin",
            "measurement": "aigi_discriminator_score",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "aigi_discriminator_score",
              "value": 0.012551,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_fake",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "外部默认",
              "raw_band": {
                "label": "低",
                "english": "low",
                "range": [
                  0.0,
                  0.2
                ],
                "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。 原始分数 [0,0.2)：大幅减弱整图 AI 生成嫌疑；不建立 Real。"
              },
              "direction_for_this_value": "weakens whole-image AI-generation suspicion; not Real",
              "measured_performance": {
                "validation": "C group independent validation",
                "auroc": 0.986,
                "note": "已在本项目验证数据上测得；是历史性能，不保证当前图像或目标数据上的表现。"
              }
            },
            "reading": "AI 生成类预测概率 0.0126（外部判别器的原始输出，未经本地校准）。输入预处理：387×336 → pad to ≥336 → 2 个 336² 滑窗 → 逐窗 logit 均值 → sigmoid。 Raw scores below the 0.5 threshold weaken whole-image AI-generation suspicion; they do not by themselves establish overall Real and do not exclude local editing. Never report a low PROBE score as Real evidence. PROBE returns the model’s predicted probability for the AI-generated/fake class (official classification threshold 0.5; raw score and threshold are preserved). It is an image-level classifier output, NOT calibrated on this project’s target data: it is the detector's own uncalibrated output, never a calibrated probability of Real or Fake. Read the five raw_band bins: lower bins weaken whole-image AI-generation suspicion; the middle bin is near the discriminant threshold and is only a weak directional signal that cannot by itself support overall Fake; upper bins strengthen it. A sufficiently strong score can support overall Fake, but entering the high band is not an automatic Fake verdict and not automatic High certainty. Lower bins weaken suspicion but do not by themselves establish overall Real, and do not exclude local editing. Never report a low PROBE score as Real evidence. Natural appearance, a low local score, or an unmeasured local question does not cancel a strong global score; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. It is not a separate “whole image AI-generated” field and must not be copied into whole_image_generation; it locates nothing and does not decide local manipulation. One measurement is not a cross-expert comparison."
          },
          "tool": "probe"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - probe（E-7b9d939a3a）：aigi_discriminator_score=0.012551（该值的方向：weakens whole-image AI-generation suspicion; not Real）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：已测量（E-7b9d939a3a）\n- 局部编辑与定位（local_manipulation）\n  - trufor：尚未测量\n  - pim：尚未测量\n尚可调用（尚未尝试）：trufor、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: [470, 500, 650, 770]\nVisual Observation: 小船是画面中唯一独立物体；船体轮廓、船内杂物和水线关系略不自然，但肉眼没有明显拼接直线。\nSuspected Anomalies: 船体可能有局部替换；需要 TruFor 检查船体区域的高响应和可靠性。\nTool Target & Hypothesis: <call_trufor>[470, 500, 650, 770]</call_trufor> —— 核对船体区域的异常响应与可靠性。\n</planning>\n<call_trufor>[470, 500, 650, 770]</call_trufor>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-115340fb28\", \"expert\": \"trufor\", \"capability\": \"local_manipulation\", \"measurement\": \"manipulation_anomaly_score\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"manipulation_anomaly_score\", \"value\": 0.981143, \"range\": [0.0, 1.0], \"direction\": \"higher_is_local_manipulation\", \"direction_for_this_value\": \"above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"the local tool's fixed diagnostic threshold, not fitted as a probability\", \"raw_band\": {\"label\": \"高\", \"english\": \"high\", \"range\": [0.8, 1.0], \"note\": \"仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。\"}}, \"reading\": \"局部篡改检测分数 0.9811（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.\", \"map_coordinates\": {\"space\": \"original_image\", \"bbox_format\": \"[ymin, xmin, ymax, xmax]\", \"bbox_units\": \"normalized_0_1000\", \"note\": \"Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions.\"}, \"artifact_layout\": {\"original_crop\": {\"title\": \"Original image — same region\", \"low_colour\": null, \"high_colour\": null, \"low_label\": \"SAME CROP\", \"high_label\": \"ORIGINAL\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [470, 500, 650, 770], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}, \"anomaly_map\": {\"title\": \"TruFor anomaly map — same region\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW response (blue)\", \"high_label\": \"HIGH response (red)\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [470, 500, 650, 770], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}, \"confidence_map\": {\"title\": \"TruFor confidence map — same region\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW reliability (blue)\", \"high_label\": \"HIGH reliability (red)\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [470, 500, 650, 770], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}}, \"candidate_regions\": [{\"candidate_id\": \"c1\", \"bbox_normalized_1000\": [488, 514, 637, 749], \"sources\": [\"trufor\"], \"rank_score\": 0.149736, \"mean_response\": 0.891319, \"area_fraction\": 0.028222, \"high_response_pixels\": 2796, \"reliability\": 0.748926, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-115340fb28\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [488, 514, 637, 749], \"evidence_id\": \"E-115340fb28\", \"mean_response\": 0.891319, \"area_fraction\": 0.028222, \"high_response_pixels\": 2796, \"reliability\": 0.748926, \"reliability_source\": \"trufor\"}}}], \"candidate_regions_note\": \"Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.\", \"visual_artifacts\": [\"traces/evidence/session_20261207_183310_48152_0/model_anomaly_map_E-115340fb28.png\", \"traces/evidence/session_20261207_183310_48152_0/model_confidence_map_E-115340fb28.png\"], \"artifact_meaning\": \"Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability.\"}",
          "evidence": {
            "evidence_id": "E-115340fb28",
            "expert": "trufor",
            "capability": "local_manipulation",
            "measurement": "manipulation_anomaly_score",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "manipulation_anomaly_score",
              "value": 0.981143,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_local_manipulation",
              "direction_for_this_value": "above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "the local tool's fixed diagnostic threshold, not fitted as a probability",
              "raw_band": {
                "label": "高",
                "english": "high",
                "range": [
                  0.8,
                  1.0
                ],
                "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。"
              }
            },
            "reading": "局部篡改检测分数 0.9811（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.",
            "map_coordinates": {
              "space": "original_image",
              "bbox_format": "[ymin, xmin, ymax, xmax]",
              "bbox_units": "normalized_0_1000",
              "note": "Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions."
            },
            "artifact_layout": {
              "original_crop": {
                "title": "Original image — same region",
                "low_colour": null,
                "high_colour": null,
                "low_label": "SAME CROP",
                "high_label": "ORIGINAL",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  470,
                  500,
                  650,
                  770
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              },
              "anomaly_map": {
                "title": "TruFor anomaly map — same region",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW response (blue)",
                "high_label": "HIGH response (red)",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  470,
                  500,
                  650,
                  770
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              },
              "confidence_map": {
                "title": "TruFor confidence map — same region",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW reliability (blue)",
                "high_label": "HIGH reliability (red)",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  470,
                  500,
                  650,
                  770
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              }
            },
            "candidate_regions": [
              {
                "candidate_id": "c1",
                "bbox_normalized_1000": [
                  488,
                  514,
                  637,
                  749
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.149736,
                "mean_response": 0.891319,
                "area_fraction": 0.028222,
                "high_response_pixels": 2796,
                "reliability": 0.748926,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-115340fb28",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      488,
                      514,
                      637,
                      749
                    ],
                    "evidence_id": "E-115340fb28",
                    "mean_response": 0.891319,
                    "area_fraction": 0.028222,
                    "high_response_pixels": 2796,
                    "reliability": 0.748926,
                    "reliability_source": "trufor"
                  }
                }
              }
            ],
            "candidate_regions_note": "Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.",
            "visual_artifacts": [
              "traces/evidence/session_20261207_183310_48152_0/model_anomaly_map_E-115340fb28.png",
              "traces/evidence/session_20261207_183310_48152_0/model_confidence_map_E-115340fb28.png"
            ],
            "artifact_meaning": "Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability."
          },
          "tool": "trufor"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - probe（E-7b9d939a3a）：aigi_discriminator_score=0.012551（该值的方向：weakens whole-image AI-generation suspicion; not Real）\n  - trufor（E-115340fb28）：manipulation_anomaly_score=0.981143（该值的方向：above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：已测量（E-7b9d939a3a）\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-115340fb28）\n  - pim：尚未测量\n尚可调用（尚未尝试）：pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [488, 514, 637, 749]，来源 trufor，平均响应 0.891，同区可靠性 0.749，高响应面积 2.8%）。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]"
        }
      ],
      "image_path": "dataset/AutoSplice_q95/Forged_JPEG100/48152_0.jpg",
      "source_image": "dataset/AutoSplice/Forged_JPEG100/48152_0.jpg",
      "source_trace": "sft_data/deep_sft_v2_20261207/traces/forensic_sft_session_20261207_183310_48152_0.json",
      "evidence_summary": {
        "probe": {
          "score": 0.012551,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": null,
          "peak_normalized_1000": null,
          "high_response_fraction": null,
          "confidence_mean": null,
          "low_confidence_fraction": null
        },
        "trufor": {
          "score": 0.981143,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": 0.993834376335144,
          "peak_normalized_1000": [
            600,
            583
          ],
          "high_response_fraction": 0.028221899224806203,
          "confidence_mean": 0.9557396083708025,
          "low_confidence_fraction": 0.0029675387596899225
        }
      },
      "assets": {
        "original": "assets/autosplice__48152__0__q95/original.jpg",
        "mask": "assets/autosplice__48152__0__q95/mask.png",
        "mask_status": "available",
        "tools": {
          "probe": {
            "anomaly": null,
            "confidence": null,
            "region": null
          },
          "trufor": {
            "anomaly": "assets/autosplice__48152__0__q95/trufor_anomaly.png",
            "confidence": "assets/autosplice__48152__0__q95/trufor_confidence.png",
            "region": null
          }
        },
        "offline_trufor": null,
        "trace": "traces/autosplice__48152__0__q95.json",
        "missing": []
      },
      "offline": {
        "post_target": [],
        "final_verdict": {
          "verdict": "Fake",
          "verdict_status": "model_concluded",
          "certainty": "High",
          "verdict_schema": "certainty_v1",
          "request_mode": "deep",
          "local_followup_hints": [
            {
              "after_expert": "trufor_expert",
              "other_tools": [
                "pim"
              ]
            }
          ],
          "deep_local_evidence_hints": [
            {
              "note": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [488, 514, 637, 749]，来源 trufor，平均响应 0.891，同区可靠性 0.749，高响应面积 2.8%）。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]",
              "source": "trufor_expert",
              "tool": "trufor",
              "candidate_id": "c1",
              "bbox_normalized_1000": [
                488,
                514,
                637,
                749
              ],
              "sources": [
                "trufor"
              ],
              "mean_response": 0.891319,
              "reliability": 0.748926,
              "area_fraction": 0.028222,
              "other_candidates": 0,
              "followup_candidates": [],
              "followup_candidate_ids": []
            }
          ],
          "tool_status": {
            "measured": [
              {
                "tool": "probe",
                "source": "probe_dino_expert",
                "evidence_id": "E-7b9d939a3a"
              },
              {
                "tool": "trufor",
                "source": "trufor_expert",
                "evidence_id": "E-115340fb28"
              }
            ],
            "failed": [],
            "not_called": [
              {
                "tool": "pim",
                "source": "pim_expert"
              }
            ],
            "text": "工具状态：已测量 probe(E-7b9d939a3a)、trufor(E-115340fb28)；失败 无；未调用 pim。"
          },
          "report": "工具状态：已测量 probe(E-7b9d939a3a)、trufor(E-115340fb28)；失败 无；未调用 pim。 PROBE 低档只减弱 AI 生成嫌疑；船体局部热图命中、可靠性高且与内容对齐，局部按篡改，总体 Fake。",
          "synthesis": "PROBE 低档只减弱 AI 生成嫌疑，不建立 Real；TruFor 高分为船体、可靠性高且与船体/水线对得上，虽然肉眼痕迹弱，证据已足够确认局部 Tampered，总体 Fake。",
          "local_manipulation": "Tampered",
          "suspicious_regions": [
            {
              "bbox": [
                470,
                500,
                650,
                770
              ],
              "scope": "local_candidate",
              "reason": "TruFor 高响应精确落在船体，可靠性高；船体轮廓/船内杂物与水线关系略不自然，但肉眼无明显拼接边。",
              "evidence": [
                "E-115340fb28"
              ]
            }
          ],
          "primary_evidence": [
            "probe",
            "trufor"
          ],
          "policy_reason": "model_concluded",
          "policy_reasons": [
            "model_concluded"
          ],
          "model_candidate": "Fake",
          "evidence_check": {
            "status": "pass",
            "findings": [],
            "candidates": [],
            "same_region_check": {
              "status": "pass",
              "findings": []
            },
            "entry": "candidate",
            "caveat": "未命中不等于已证明忠实：检查只覆盖已定义的模式"
          },
          "coverage_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "certainty_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "synthesis_check": {
            "status": "pass",
            "feedback": null,
            "original_output": null,
            "remaining_missing": false
          },
          "conclusion": {
            "source": "candidate",
            "calls": [],
            "calls_executed": true,
            "verdict_parse": "ok"
          },
          "whole_image_generation": "Fake",
          "output_schema": "deep_overall_truth_v1",
          "whole_image_generation_semantics": "overall_truth"
        },
        "note": "v2 轨迹；目标轮之后的补测无。"
      },
      "missing": [],
      "controlled_watermark": false
    },
    {
      "sample_id": "autosplice__56646__0__q95",
      "class": "coordinate_pim_primary",
      "class_label": "坐标修正 / PIM 主定位",
      "dataset": "AutoSplice",
      "source_id": "56646",
      "truth": {
        "overall": "Fake",
        "source_whole": "Real",
        "local": "Tampered"
      },
      "controller_whole": "Fake",
      "target_action": "verdict",
      "target_kind": "final",
      "target_provenance": "rewrite",
      "change_type": "rewrite",
      "reason": "Corrected box [0,0,745,1000] covers the PIM head/shoulder response; PIM is the primary local evidence, TruFor is reference.",
      "target_text": "<reasoning>\nTruFor 的局部分数为 0.347043，低于阈值；异常图高响应面积约 28.5%，峰值在面部/头发，整图可靠性均值约 0.780、整图低可靠比例约 22.1%；面部/头发疑点区域在可靠性图上偏蓝/黄，区域可靠性低，这张热图本身不能确认编辑。PIM 同区域复核的高响应面积约 46.0%，热图覆盖面部和头发的大部分区域，和原图看到的剪贴边界重合；PIM 没有可靠性图，但它补出的区域与 TruFor 命中的区域、原图内容三者对得上。因此局部按 Tampered。PROBE 的整图来源分数为 0.996283，高于阈值，但这是局部拼接图，单靠全局分数不能写成整图 AI-generated；PROBE 高档支持总体 Fake；局部 Tampered 使总体为 Fake。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Tampered\", \"suspicious_regions\": [{\"bbox\": [0, 0, 745, 1000], \"reason\": \"TruFor 在面部/头发有低可靠高响应，PIM 同区域覆盖大部分头部，原图头发/脸颊边界呈剪贴式过渡。\", \"evidence\": [\"E-687b1f3f86\", \"E-20760be592\"]}], \"certainty\": \"Medium\", \"primary_evidence\": [\"trufor\", \"pim\", \"probe\"], \"synthesis\": \"TruFor 低分且可靠性低，不能单独确认；PIM 补出覆盖头部的高响应，并与原图剪贴边界对齐，局部按 Tampered。PROBE 高档支持总体 Fake；局部 Tampered，总体 Fake。\", \"report\": \"头部剪贴区域由 TruFor 命中、PIM 补出同区域高响应，局部按篡改；PROBE 高档支持总体 Fake；局部 Tampered 也成立，总体 Fake。\"}\n</verdict>",
      "target_verdict": {
        "verdict": "Fake",
        "local_manipulation": "Tampered",
        "suspicious_regions": [
          {
            "bbox": [
              0,
              0,
              745,
              1000
            ],
            "reason": "TruFor 在面部/头发有低可靠高响应，PIM 同区域覆盖大部分头部，原图头发/脸颊边界呈剪贴式过渡。",
            "evidence": [
              "E-687b1f3f86",
              "E-20760be592"
            ]
          }
        ],
        "certainty": "Medium",
        "primary_evidence": [
          "trufor",
          "pim",
          "probe"
        ],
        "synthesis": "TruFor 低分且可靠性低，不能单独确认；PIM 补出覆盖头部的高响应，并与原图剪贴边界对齐，局部按 Tampered。PROBE 高档支持总体 Fake；局部 Tampered，总体 Fake。",
        "report": "头部剪贴区域由 TruFor 命中、PIM 补出同区域高响应，局部按篡改；PROBE 高档支持总体 Fake；局部 Tampered 也成立，总体 Fake。"
      },
      "before": [
        {
          "from": "user",
          "kind": "image",
          "text": "<image>\n请分析这张图像的真实性，并使用法证工具箱开展多轮质证。"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: [0, 0, 745, 1000]\nVisual Observation: 黑白人像，男子戴眼镜、长发；头部和面部像从另一张图里剪出来贴在灰色背景上，头发/脸颊边缘和背景过渡生硬。\nSuspected Anomalies: 头部是具体可疑区域；TruFor 对这种剪贴式替换可能给出低分，但仍要看该区域的异常图和可靠性。\nTool Target & Hypothesis: <call_trufor>[0, 0, 745, 1000]</call_trufor> —— 先检查头部/面部区域的局部响应和可靠性。\n</planning>\n<call_trufor>[0, 0, 745, 1000]</call_trufor>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-687b1f3f86\", \"expert\": \"trufor\", \"capability\": \"local_manipulation\", \"measurement\": \"manipulation_anomaly_score\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"manipulation_anomaly_score\", \"value\": 0.347043, \"range\": [0.0, 1.0], \"direction\": \"higher_is_local_manipulation\", \"direction_for_this_value\": \"below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"the local tool's fixed diagnostic threshold, not fitted as a probability\", \"raw_band\": {\"label\": \"较低\", \"english\": \"lower\", \"range\": [0.2, 0.4], \"note\": \"仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。\"}}, \"reading\": \"局部篡改检测分数 0.3470（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.\", \"map_coordinates\": {\"space\": \"original_image\", \"bbox_format\": \"[ymin, xmin, ymax, xmax]\", \"bbox_units\": \"normalized_0_1000\", \"note\": \"Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions.\"}, \"artifact_layout\": {\"original_crop\": {\"title\": \"Original image — same region\", \"low_colour\": null, \"high_colour\": null, \"low_label\": \"SAME CROP\", \"high_label\": \"ORIGINAL\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [0, 0, 745, 1000], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}, \"anomaly_map\": {\"title\": \"TruFor anomaly map — same region\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW response (blue)\", \"high_label\": \"HIGH response (red)\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [0, 0, 745, 1000], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}, \"confidence_map\": {\"title\": \"TruFor confidence map — same region\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW reliability (blue)\", \"high_label\": \"HIGH reliability (red)\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [0, 0, 745, 1000], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}}, \"candidate_regions\": [{\"candidate_id\": \"c1\", \"bbox_normalized_1000\": [0, 237, 855, 662], \"sources\": [\"trufor\"], \"rank_score\": 0.337226, \"mean_response\": 0.63315, \"area_fraction\": 0.28368, \"high_response_pixels\": 33043, \"reliability\": 0.468439, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-687b1f3f86\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [0, 237, 855, 662], \"evidence_id\": \"E-687b1f3f86\", \"mean_response\": 0.63315, \"area_fraction\": 0.28368, \"high_response_pixels\": 33043, \"reliability\": 0.468439, \"reliability_source\": \"trufor\"}}}, {\"candidate_id\": \"c2\", \"bbox_normalized_1000\": [199, 664, 285, 681], \"sources\": [\"trufor\"], \"rank_score\": 0.013787, \"mean_response\": 0.513391, \"area_fraction\": 0.000721, \"high_response_pixels\": 84, \"reliability\": 0.548094, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-687b1f3f86\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [199, 664, 285, 681], \"evidence_id\": \"E-687b1f3f86\", \"mean_response\": 0.513391, \"area_fraction\": 0.000721, \"high_response_pixels\": 84, \"reliability\": 0.548094, \"reliability_source\": \"trufor\"}}}, {\"candidate_id\": \"c3\", \"bbox_normalized_1000\": [359, 695, 387, 699], \"sources\": [\"trufor\"], \"rank_score\": 0.004415, \"mean_response\": 0.502284, \"area_fraction\": 7.7e-05, \"high_response_pixels\": 9, \"reliability\": 0.680041, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-687b1f3f86\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [359, 695, 387, 699], \"evidence_id\": \"E-687b1f3f86\", \"mean_response\": 0.502284, \"area_fraction\": 7.7e-05, \"high_response_pixels\": 9, \"reliability\": 0.680041, \"reliability_source\": \"trufor\"}}}], \"candidate_regions_note\": \"Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.\", \"visual_artifacts\": [\"traces/evidence/session_20261207_183319_56646_0/model_anomaly_map_E-687b1f3f86.png\", \"traces/evidence/session_20261207_183319_56646_0/model_confidence_map_E-687b1f3f86.png\"], \"artifact_meaning\": \"Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability.\"}",
          "evidence": {
            "evidence_id": "E-687b1f3f86",
            "expert": "trufor",
            "capability": "local_manipulation",
            "measurement": "manipulation_anomaly_score",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "manipulation_anomaly_score",
              "value": 0.347043,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_local_manipulation",
              "direction_for_this_value": "below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "the local tool's fixed diagnostic threshold, not fitted as a probability",
              "raw_band": {
                "label": "较低",
                "english": "lower",
                "range": [
                  0.2,
                  0.4
                ],
                "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。"
              }
            },
            "reading": "局部篡改检测分数 0.3470（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.",
            "map_coordinates": {
              "space": "original_image",
              "bbox_format": "[ymin, xmin, ymax, xmax]",
              "bbox_units": "normalized_0_1000",
              "note": "Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions."
            },
            "artifact_layout": {
              "original_crop": {
                "title": "Original image — same region",
                "low_colour": null,
                "high_colour": null,
                "low_label": "SAME CROP",
                "high_label": "ORIGINAL",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  0,
                  0,
                  745,
                  1000
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              },
              "anomaly_map": {
                "title": "TruFor anomaly map — same region",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW response (blue)",
                "high_label": "HIGH response (red)",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  0,
                  0,
                  745,
                  1000
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              },
              "confidence_map": {
                "title": "TruFor confidence map — same region",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW reliability (blue)",
                "high_label": "HIGH reliability (red)",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  0,
                  0,
                  745,
                  1000
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              }
            },
            "candidate_regions": [
              {
                "candidate_id": "c1",
                "bbox_normalized_1000": [
                  0,
                  237,
                  855,
                  662
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.337226,
                "mean_response": 0.63315,
                "area_fraction": 0.28368,
                "high_response_pixels": 33043,
                "reliability": 0.468439,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-687b1f3f86",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      0,
                      237,
                      855,
                      662
                    ],
                    "evidence_id": "E-687b1f3f86",
                    "mean_response": 0.63315,
                    "area_fraction": 0.28368,
                    "high_response_pixels": 33043,
                    "reliability": 0.468439,
                    "reliability_source": "trufor"
                  }
                }
              },
              {
                "candidate_id": "c2",
                "bbox_normalized_1000": [
                  199,
                  664,
                  285,
                  681
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.013787,
                "mean_response": 0.513391,
                "area_fraction": 0.000721,
                "high_response_pixels": 84,
                "reliability": 0.548094,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-687b1f3f86",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      199,
                      664,
                      285,
                      681
                    ],
                    "evidence_id": "E-687b1f3f86",
                    "mean_response": 0.513391,
                    "area_fraction": 0.000721,
                    "high_response_pixels": 84,
                    "reliability": 0.548094,
                    "reliability_source": "trufor"
                  }
                }
              },
              {
                "candidate_id": "c3",
                "bbox_normalized_1000": [
                  359,
                  695,
                  387,
                  699
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.004415,
                "mean_response": 0.502284,
                "area_fraction": 7.7e-05,
                "high_response_pixels": 9,
                "reliability": 0.680041,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-687b1f3f86",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      359,
                      695,
                      387,
                      699
                    ],
                    "evidence_id": "E-687b1f3f86",
                    "mean_response": 0.502284,
                    "area_fraction": 7.7e-05,
                    "high_response_pixels": 9,
                    "reliability": 0.680041,
                    "reliability_source": "trufor"
                  }
                }
              }
            ],
            "candidate_regions_note": "Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.",
            "visual_artifacts": [
              "traces/evidence/session_20261207_183319_56646_0/model_anomaly_map_E-687b1f3f86.png",
              "traces/evidence/session_20261207_183319_56646_0/model_confidence_map_E-687b1f3f86.png"
            ],
            "artifact_meaning": "Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability."
          },
          "tool": "trufor"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - trufor（E-687b1f3f86）：manipulation_anomaly_score=0.347043（该值的方向：below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：尚未测量\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-687b1f3f86）\n  - pim：尚未测量\n尚可调用（尚未尝试）：probe、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [0, 237, 855, 662]，来源 trufor，平均响应 0.633，同区可靠性 0.468，高响应面积 28.4%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: [0, 0, 745, 1000]\nVisual Observation: TruFor 的高响应落在面部/头发，但可靠性图在面部大片区域偏蓝/黄，低可靠比例较高；分数低于阈值。\nSuspected Anomalies: 热图命中了可疑头部，但该区域可靠性低，不能据此写 Not tampered，也不能只凭低分排除编辑；疑点仍未解决。\nTool Target & Hypothesis: <call_pim></call_pim> —— 同一头部区域可靠性低，PIM 可补一张热图；PIM 没有可靠性图，仍需结合原图内容判断。\n</planning>\n<call_pim></call_pim>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-20760be592\", \"expert\": \"pim\", \"capability\": \"local_manipulation\", \"measurement\": \"pim_local_anomaly\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"pim_local_anomaly\", \"value\": null, \"range\": [0.0, 1.0], \"direction\": \"higher_is_local_manipulation\", \"direction_for_this_value\": \"no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"the local tool's fixed diagnostic threshold, not fitted as a probability\", \"raw_band\": null}, \"reading\": \"PIM 局部异常热图：高响应面积 0.4596，峰值 0.9961；该工具没有图级分数。 This local capability returns a local anomaly heatmap and high-response region ONLY; it has NO image-level score and NO confidence map. A bright region is a local candidate, not proof; check it against the original content. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.\", \"map_coordinates\": {\"space\": \"original_image\", \"bbox_format\": \"[ymin, xmin, ymax, xmax]\", \"bbox_units\": \"normalized_0_1000\", \"note\": \"Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions.\"}, \"artifact_layout\": {\"original_crop\": {\"title\": \"Original image — high-response crop\", \"low_colour\": null, \"high_colour\": null, \"low_label\": \"SAME CROP\", \"high_label\": \"ORIGINAL\", \"content_area\": \"high-response inspection crop\", \"inspection_region_source\": \"anomaly_region\", \"region_normalized_1000\": [0, 0, 1000, 745], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe.\"}, \"anomaly_map\": {\"title\": \"PIM anomaly map — high-response crop\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW response (blue)\", \"high_label\": \"HIGH response (red)\", \"content_area\": \"high-response inspection crop\", \"inspection_region_source\": \"anomaly_region\", \"region_normalized_1000\": [0, 0, 1000, 745], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe.\"}}, \"candidate_regions\": [{\"candidate_id\": \"c1\", \"bbox_normalized_1000\": [0, 0, 1000, 716], \"sources\": [\"pim\", \"trufor\"], \"rank_score\": 0.640193, \"mean_response\": 0.94459, \"area_fraction\": 0.461865, \"high_response_pixels\": 53798, \"reliability\": 0.586044, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-687b1f3f86\", \"panels\": \"anomaly + confidence maps\"}, {\"expert\": \"pim\", \"evidence_id\": \"E-20760be592\", \"panels\": \"PIM anomaly map\"}], \"merged_from\": [\"pim\", \"trufor\"], \"merge_iou\": 0.60874, \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [0, 237, 855, 662], \"evidence_id\": \"E-687b1f3f86\", \"mean_response\": 0.63315, \"area_fraction\": 0.28368, \"high_response_pixels\": 33043, \"reliability\": 0.468439, \"reliability_source\": \"trufor\"}, \"pim\": {\"bbox_normalized_1000\": [0, 0, 1000, 716], \"evidence_id\": \"E-20760be592\", \"mean_response\": 0.94459, \"area_fraction\": 0.459341, \"high_response_pixels\": 53504, \"reliability\": null, \"reliability_source\": null}}, \"overlap\": {\"bbox_normalized_1000\": [0, 237, 855, 662], \"area_fraction\": 0.281156, \"high_response_pixels\": 32749, \"mask_iou\": 0.60874, \"overlap_fraction_of_trufor\": 0.991103, \"overlap_fraction_of_pim\": 0.612085, \"trufor_reliability_mean\": 0.468308, \"trufor_reliability_source\": \"trufor\"}}, {\"candidate_id\": \"c2\", \"bbox_normalized_1000\": [199, 664, 285, 681], \"sources\": [\"trufor\"], \"rank_score\": 0.013787, \"mean_response\": 0.513391, \"area_fraction\": 0.000721, \"high_response_pixels\": 84, \"reliability\": 0.548094, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-687b1f3f86\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [199, 664, 285, 681], \"evidence_id\": \"E-687b1f3f86\", \"mean_response\": 0.513391, \"area_fraction\": 0.000721, \"high_response_pixels\": 84, \"reliability\": 0.548094, \"reliability_source\": \"trufor\"}}}, {\"candidate_id\": \"c4\", \"bbox_normalized_1000\": [980, 242, 1000, 259], \"sources\": [\"pim\"], \"rank_score\": 0.008247, \"mean_response\": 0.52265, \"area_fraction\": 0.000249, \"high_response_pixels\": 29, \"aligned_evidence\": [{\"expert\": \"pim\", \"evidence_id\": \"E-20760be592\", \"panels\": \"PIM anomaly map\"}], \"per_source\": {\"pim\": {\"bbox_normalized_1000\": [980, 242, 1000, 259], \"evidence_id\": \"E-20760be592\", \"mean_response\": 0.52265, \"area_fraction\": 0.000249, \"high_response_pixels\": 29, \"reliability\": null, \"reliability_source\": null}}}], \"candidate_regions_note\": \"Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.\", \"visual_artifacts\": [\"traces/evidence/session_20261207_183319_56646_0/model_anomaly_map_E-20760be592.png\"], \"artifact_meaning\": \"Attached order: original crop, anomaly-map crop. This tool returns NO confidence map and NO image-level score; the two panels show the SAME original-image region at the same content size. If the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a second measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. For the SAME region, say what is visible in the original, what the anomaly response is there, and how that combination supports or limits the local conclusion. A bright anomaly is a candidate, not proof; do not assert a specific edit process from it. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The map is not a whole-image generation score.\"}",
          "evidence": {
            "evidence_id": "E-20760be592",
            "expert": "pim",
            "capability": "local_manipulation",
            "measurement": "pim_local_anomaly",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "pim_local_anomaly",
              "value": null,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_local_manipulation",
              "direction_for_this_value": "no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "the local tool's fixed diagnostic threshold, not fitted as a probability",
              "raw_band": null
            },
            "reading": "PIM 局部异常热图：高响应面积 0.4596，峰值 0.9961；该工具没有图级分数。 This local capability returns a local anomaly heatmap and high-response region ONLY; it has NO image-level score and NO confidence map. A bright region is a local candidate, not proof; check it against the original content. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.",
            "map_coordinates": {
              "space": "original_image",
              "bbox_format": "[ymin, xmin, ymax, xmax]",
              "bbox_units": "normalized_0_1000",
              "note": "Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions."
            },
            "artifact_layout": {
              "original_crop": {
                "title": "Original image — high-response crop",
                "low_colour": null,
                "high_colour": null,
                "low_label": "SAME CROP",
                "high_label": "ORIGINAL",
                "content_area": "high-response inspection crop",
                "inspection_region_source": "anomaly_region",
                "region_normalized_1000": [
                  0,
                  0,
                  1000,
                  745
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe."
              },
              "anomaly_map": {
                "title": "PIM anomaly map — high-response crop",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW response (blue)",
                "high_label": "HIGH response (red)",
                "content_area": "high-response inspection crop",
                "inspection_region_source": "anomaly_region",
                "region_normalized_1000": [
                  0,
                  0,
                  1000,
                  745
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe."
              }
            },
            "candidate_regions": [
              {
                "candidate_id": "c1",
                "bbox_normalized_1000": [
                  0,
                  0,
                  1000,
                  716
                ],
                "sources": [
                  "pim",
                  "trufor"
                ],
                "rank_score": 0.640193,
                "mean_response": 0.94459,
                "area_fraction": 0.461865,
                "high_response_pixels": 53798,
                "reliability": 0.586044,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-687b1f3f86",
                    "panels": "anomaly + confidence maps"
                  },
                  {
                    "expert": "pim",
                    "evidence_id": "E-20760be592",
                    "panels": "PIM anomaly map"
                  }
                ],
                "merged_from": [
                  "pim",
                  "trufor"
                ],
                "merge_iou": 0.60874,
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      0,
                      237,
                      855,
                      662
                    ],
                    "evidence_id": "E-687b1f3f86",
                    "mean_response": 0.63315,
                    "area_fraction": 0.28368,
                    "high_response_pixels": 33043,
                    "reliability": 0.468439,
                    "reliability_source": "trufor"
                  },
                  "pim": {
                    "bbox_normalized_1000": [
                      0,
                      0,
                      1000,
                      716
                    ],
                    "evidence_id": "E-20760be592",
                    "mean_response": 0.94459,
                    "area_fraction": 0.459341,
                    "high_response_pixels": 53504,
                    "reliability": null,
                    "reliability_source": null
                  }
                },
                "overlap": {
                  "bbox_normalized_1000": [
                    0,
                    237,
                    855,
                    662
                  ],
                  "area_fraction": 0.281156,
                  "high_response_pixels": 32749,
                  "mask_iou": 0.60874,
                  "overlap_fraction_of_trufor": 0.991103,
                  "overlap_fraction_of_pim": 0.612085,
                  "trufor_reliability_mean": 0.468308,
                  "trufor_reliability_source": "trufor"
                }
              },
              {
                "candidate_id": "c2",
                "bbox_normalized_1000": [
                  199,
                  664,
                  285,
                  681
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.013787,
                "mean_response": 0.513391,
                "area_fraction": 0.000721,
                "high_response_pixels": 84,
                "reliability": 0.548094,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-687b1f3f86",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      199,
                      664,
                      285,
                      681
                    ],
                    "evidence_id": "E-687b1f3f86",
                    "mean_response": 0.513391,
                    "area_fraction": 0.000721,
                    "high_response_pixels": 84,
                    "reliability": 0.548094,
                    "reliability_source": "trufor"
                  }
                }
              },
              {
                "candidate_id": "c4",
                "bbox_normalized_1000": [
                  980,
                  242,
                  1000,
                  259
                ],
                "sources": [
                  "pim"
                ],
                "rank_score": 0.008247,
                "mean_response": 0.52265,
                "area_fraction": 0.000249,
                "high_response_pixels": 29,
                "aligned_evidence": [
                  {
                    "expert": "pim",
                    "evidence_id": "E-20760be592",
                    "panels": "PIM anomaly map"
                  }
                ],
                "per_source": {
                  "pim": {
                    "bbox_normalized_1000": [
                      980,
                      242,
                      1000,
                      259
                    ],
                    "evidence_id": "E-20760be592",
                    "mean_response": 0.52265,
                    "area_fraction": 0.000249,
                    "high_response_pixels": 29,
                    "reliability": null,
                    "reliability_source": null
                  }
                }
              }
            ],
            "candidate_regions_note": "Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.",
            "visual_artifacts": [
              "traces/evidence/session_20261207_183319_56646_0/model_anomaly_map_E-20760be592.png"
            ],
            "artifact_meaning": "Attached order: original crop, anomaly-map crop. This tool returns NO confidence map and NO image-level score; the two panels show the SAME original-image region at the same content size. If the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a second measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. For the SAME region, say what is visible in the original, what the anomaly response is there, and how that combination supports or limits the local conclusion. A bright anomaly is a candidate, not proof; do not assert a specific edit process from it. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The map is not a whole-image generation score."
          },
          "tool": "pim"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - trufor（E-687b1f3f86）：manipulation_anomaly_score=0.347043（该值的方向：below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment）\n  - pim（E-20760be592）：pim_local_anomaly=None（该值的方向：no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：尚未测量\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-687b1f3f86）\n  - pim：已测量（E-20760be592）\n尚可调用（尚未尝试）：probe。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 深判局部证据提示：本次 `pim` 返回主要候选 c1（bbox [0, 0, 1000, 716]，来源 pim、trufor，平均响应 0.945，同区可靠性 0.586，高响应面积 46.2%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: [0, 0, 745, 1000]\nVisual Observation: PIM 的高响应覆盖面部和头发的大部分区域，与肉眼看到的剪贴边界重合；现在局部有补充证据，但整图来源仍未测量。\nSuspected Anomalies: 头部区域的 TruFor 高响应 + PIM 高响应 + 原图剪贴边界能对上，局部可以判 Tampered；整图来源仍缺测量。\nTool Target & Hypothesis: <call_probe></call_probe> —— 补测整图来源，完成深判的整图分项。\n</planning>\n<call_probe></call_probe>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-3509e162c3\", \"expert\": \"probe\", \"capability\": \"whole_image_origin\", \"measurement\": \"aigi_discriminator_score\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"aigi_discriminator_score\", \"value\": 0.996283, \"range\": [0.0, 1.0], \"direction\": \"higher_is_fake\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"外部默认\", \"raw_band\": {\"label\": \"高\", \"english\": \"high\", \"range\": [0.8, 1.0], \"note\": \"仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。 原始分数 [0.8,1]：大幅增强整图 AI 生成嫌疑；可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；降权需可核对的全局反证或本案工具适用性问题。\"}, \"direction_for_this_value\": \"greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic\", \"measured_performance\": {\"validation\": \"C group independent validation\", \"auroc\": 0.986, \"note\": \"已在本项目验证数据上测得；是历史性能，不保证当前图像或目标数据上的表现。\"}}, \"reading\": \"AI 生成类预测概率 0.9963（外部判别器的原始输出，未经本地校准）。输入预处理：455×336 → pad to ≥336 → 2 个 336² 滑窗 → 逐窗 logit 均值 → sigmoid。 Raw scores at or above the 0.5 threshold strengthen whole-image AI-generation suspicion; the upper bands can support overall Fake. A high-band score is not an automatic Fake verdict and not automatic High certainty; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. PROBE returns the model’s predicted probability for the AI-generated/fake class (official classification threshold 0.5; raw score and threshold are preserved). It is an image-level classifier output, NOT calibrated on this project’s target data: it is the detector's own uncalibrated output, never a calibrated probability of Real or Fake. Read the five raw_band bins: lower bins weaken whole-image AI-generation suspicion; the middle bin is near the discriminant threshold and is only a weak directional signal that cannot by itself support overall Fake; upper bins strengthen it. A sufficiently strong score can support overall Fake, but entering the high band is not an automatic Fake verdict and not automatic High certainty. Lower bins weaken suspicion but do not by themselves establish overall Real, and do not exclude local editing. Never report a low PROBE score as Real evidence. Natural appearance, a low local score, or an unmeasured local question does not cancel a strong global score; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. It is not a separate “whole image AI-generated” field and must not be copied into whole_image_generation; it locates nothing and does not decide local manipulation. One measurement is not a cross-expert comparison.\"}",
          "evidence": {
            "evidence_id": "E-3509e162c3",
            "expert": "probe",
            "capability": "whole_image_origin",
            "measurement": "aigi_discriminator_score",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "aigi_discriminator_score",
              "value": 0.996283,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_fake",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "外部默认",
              "raw_band": {
                "label": "高",
                "english": "high",
                "range": [
                  0.8,
                  1.0
                ],
                "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。 原始分数 [0.8,1]：大幅增强整图 AI 生成嫌疑；可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；降权需可核对的全局反证或本案工具适用性问题。"
              },
              "direction_for_this_value": "greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic",
              "measured_performance": {
                "validation": "C group independent validation",
                "auroc": 0.986,
                "note": "已在本项目验证数据上测得；是历史性能，不保证当前图像或目标数据上的表现。"
              }
            },
            "reading": "AI 生成类预测概率 0.9963（外部判别器的原始输出，未经本地校准）。输入预处理：455×336 → pad to ≥336 → 2 个 336² 滑窗 → 逐窗 logit 均值 → sigmoid。 Raw scores at or above the 0.5 threshold strengthen whole-image AI-generation suspicion; the upper bands can support overall Fake. A high-band score is not an automatic Fake verdict and not automatic High certainty; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. PROBE returns the model’s predicted probability for the AI-generated/fake class (official classification threshold 0.5; raw score and threshold are preserved). It is an image-level classifier output, NOT calibrated on this project’s target data: it is the detector's own uncalibrated output, never a calibrated probability of Real or Fake. Read the five raw_band bins: lower bins weaken whole-image AI-generation suspicion; the middle bin is near the discriminant threshold and is only a weak directional signal that cannot by itself support overall Fake; upper bins strengthen it. A sufficiently strong score can support overall Fake, but entering the high band is not an automatic Fake verdict and not automatic High certainty. Lower bins weaken suspicion but do not by themselves establish overall Real, and do not exclude local editing. Never report a low PROBE score as Real evidence. Natural appearance, a low local score, or an unmeasured local question does not cancel a strong global score; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. It is not a separate “whole image AI-generated” field and must not be copied into whole_image_generation; it locates nothing and does not decide local manipulation. One measurement is not a cross-expert comparison."
          },
          "tool": "probe"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - trufor（E-687b1f3f86）：manipulation_anomaly_score=0.347043（该值的方向：below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment）\n  - pim（E-20760be592）：pim_local_anomaly=None（该值的方向：no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment）\n  - probe（E-3509e162c3）：aigi_discriminator_score=0.996283（该值的方向：greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：已测量（E-3509e162c3）\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-687b1f3f86）\n  - pim：已测量（E-20760be592）\n尚可调用（尚未尝试）：（无）。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        }
      ],
      "image_path": "dataset/AutoSplice_q95/Forged_JPEG100/56646_0.jpg",
      "source_image": "dataset/AutoSplice/Forged_JPEG100/56646_0.jpg",
      "source_trace": "sft_data/deep_sft_v2_20261207/traces/forensic_sft_session_20261207_183319_56646_0.json",
      "evidence_summary": {
        "trufor": {
          "score": 0.347043,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": 0.854849636554718,
          "peak_normalized_1000": [
            318,
            522
          ],
          "high_response_fraction": 0.28463255494505496,
          "confidence_mean": 0.7796382081779334,
          "low_confidence_fraction": 0.2212654532967033
        },
        "pim": {
          "score": null,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": 0.9960784316062927,
          "peak_normalized_1000": [
            63,
            553
          ],
          "high_response_fraction": 0.45958962912087914,
          "confidence_mean": null,
          "low_confidence_fraction": null
        },
        "probe": {
          "score": 0.996283,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": null,
          "peak_normalized_1000": null,
          "high_response_fraction": null,
          "confidence_mean": null,
          "low_confidence_fraction": null
        }
      },
      "assets": {
        "original": "assets/autosplice__56646__0__q95/original.jpg",
        "mask": "assets/autosplice__56646__0__q95/mask.png",
        "mask_status": "available",
        "tools": {
          "trufor": {
            "anomaly": "assets/autosplice__56646__0__q95/trufor_anomaly.png",
            "confidence": "assets/autosplice__56646__0__q95/trufor_confidence.png",
            "region": null
          },
          "pim": {
            "anomaly": "assets/autosplice__56646__0__q95/pim_anomaly.png",
            "confidence": null,
            "region": null
          },
          "probe": {
            "anomaly": null,
            "confidence": null,
            "region": null
          }
        },
        "offline_trufor": null,
        "trace": "traces/autosplice__56646__0__q95.json",
        "missing": []
      },
      "offline": {
        "post_target": [],
        "final_verdict": {
          "verdict": "Fake",
          "verdict_status": "model_concluded",
          "certainty": "Medium",
          "verdict_schema": "certainty_v1",
          "request_mode": "deep",
          "local_followup_hints": [
            {
              "after_expert": "trufor_expert",
              "other_tools": [
                "pim"
              ]
            }
          ],
          "deep_local_evidence_hints": [
            {
              "note": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [0, 237, 855, 662]，来源 trufor，平均响应 0.633，同区可靠性 0.468，高响应面积 28.4%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]",
              "source": "trufor_expert",
              "tool": "trufor",
              "candidate_id": "c1",
              "bbox_normalized_1000": [
                0,
                237,
                855,
                662
              ],
              "sources": [
                "trufor"
              ],
              "mean_response": 0.63315,
              "reliability": 0.468439,
              "area_fraction": 0.28368,
              "other_candidates": 2,
              "followup_candidates": [],
              "followup_candidate_ids": []
            },
            {
              "note": "[System: 深判局部证据提示：本次 `pim` 返回主要候选 c1（bbox [0, 0, 1000, 716]，来源 pim、trufor，平均响应 0.945，同区可靠性 0.586，高响应面积 46.2%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]",
              "source": "pim_expert",
              "tool": "pim",
              "candidate_id": "c1",
              "bbox_normalized_1000": [
                0,
                0,
                1000,
                716
              ],
              "sources": [
                "pim",
                "trufor"
              ],
              "mean_response": 0.94459,
              "reliability": 0.586044,
              "area_fraction": 0.461865,
              "other_candidates": 2,
              "followup_candidates": [],
              "followup_candidate_ids": []
            }
          ],
          "tool_status": {
            "measured": [
              {
                "tool": "probe",
                "source": "probe_dino_expert",
                "evidence_id": "E-3509e162c3"
              },
              {
                "tool": "trufor",
                "source": "trufor_expert",
                "evidence_id": "E-687b1f3f86"
              },
              {
                "tool": "pim",
                "source": "pim_expert",
                "evidence_id": "E-20760be592"
              }
            ],
            "failed": [],
            "not_called": [],
            "text": "工具状态：已测量 probe(E-3509e162c3)、trufor(E-687b1f3f86)、pim(E-20760be592)；失败 无；未调用 无。"
          },
          "report": "工具状态：已测量 probe(E-3509e162c3)、trufor(E-687b1f3f86)、pim(E-20760be592)；失败 无；未调用 无。 头部剪贴区域由 TruFor 命中、PIM 补出同区域高响应，局部按篡改；PROBE 高档支持总体 Fake；局部 Tampered 也成立，总体 Fake。",
          "synthesis": "TruFor 低分且可靠性低，不能单独确认；PIM 补出覆盖头部的高响应，并与原图剪贴边界对齐，局部按 Tampered。PROBE 高档支持总体 Fake；局部 Tampered，总体 Fake。",
          "local_manipulation": "Tampered",
          "suspicious_regions": [
            {
              "bbox": [
                0,
                0,
                745,
                1000
              ],
              "scope": "local_candidate",
              "reason": "TruFor 在面部/头发有低可靠高响应，PIM 同区域覆盖大部分头部，原图头发/脸颊边界呈剪贴式过渡。",
              "evidence": [
                "E-687b1f3f86",
                "E-20760be592"
              ]
            }
          ],
          "primary_evidence": [
            "trufor",
            "pim",
            "probe"
          ],
          "policy_reason": "model_concluded",
          "policy_reasons": [
            "model_concluded"
          ],
          "model_candidate": "Fake",
          "evidence_check": {
            "status": "pass",
            "findings": [],
            "candidates": [],
            "same_region_check": {
              "status": "pass",
              "findings": []
            },
            "entry": "candidate",
            "caveat": "未命中不等于已证明忠实：检查只覆盖已定义的模式"
          },
          "coverage_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "certainty_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "synthesis_check": {
            "status": "pass",
            "feedback": null,
            "original_output": null,
            "remaining_missing": false
          },
          "conclusion": {
            "source": "candidate",
            "calls": [],
            "calls_executed": true,
            "verdict_parse": "ok"
          },
          "whole_image_generation": "Fake",
          "output_schema": "deep_overall_truth_v1",
          "whole_image_generation_semantics": "overall_truth"
        },
        "note": "v2 轨迹；目标轮之后的补测无。"
      },
      "missing": [],
      "controlled_watermark": false
    },
    {
      "sample_id": "autosplice__71090__1__q95",
      "class": "coordinate_fix",
      "class_label": "坐标修正",
      "dataset": "AutoSplice",
      "source_id": "71090",
      "truth": {
        "overall": "Fake",
        "source_whole": "Uncertain",
        "local": "Tampered"
      },
      "controller_whole": "Fake",
      "target_action": "verdict",
      "target_kind": "final",
      "target_provenance": "rewrite",
      "change_type": "rewrite",
      "reason": "The old [0,0,992,742] was yxyx-swapped; corrected [0,0,746,995] matches the upper tarp/truth region.",
      "target_text": "<reasoning>\nTruFor 的局部分数为 0.980405，高于阈值；区域内高响应面积约 ，区域可靠性均值 、低可靠 ；高响应覆盖篷布主体，并延伸至上方背景，峰值在篷布边缘和褶皱。未覆盖的少量边缘没有形成独立的高响应疑点，原图篷布边缘/褶皱与热图对齐；PIM 未调用，因为它只返回异常图，不会补出更强的覆盖判据。整图来源未测；局部 Tampered 支撑总体 Fake。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Tampered\", \"suspicious_regions\": [{\"bbox\": [0, 0, 746, 995], \"reason\": \"TruFor 高响应覆盖篷布主体并延伸至上方背景，区域可靠性高，高响应与篷布边缘/褶皱对齐。\", \"evidence\": [\"E-af912fedc8\"]}], \"certainty\": \"High\", \"primary_evidence\": [\"trufor\"], \"synthesis\": \"TruFor 高响应覆盖篷布主体并延伸至上方背景，区域可靠性高，原图篷布边界/褶皱与热图对齐，证据足以确认局部 Tampered；PIM 不会提供可靠性图或更强判据，故不调用。整图来源未测；局部 Tampered 使总体为 Fake。\", \"report\": \"篷布主体及上方背景有高覆盖、高可靠的 TruFor 高响应，局部按篡改；PIM 未调用；整图来源未测；局部 Tampered 使总体为 Fake。\"}\n</verdict>",
      "target_verdict": {
        "verdict": "Fake",
        "local_manipulation": "Tampered",
        "suspicious_regions": [
          {
            "bbox": [
              0,
              0,
              746,
              995
            ],
            "reason": "TruFor 高响应覆盖篷布主体并延伸至上方背景，区域可靠性高，高响应与篷布边缘/褶皱对齐。",
            "evidence": [
              "E-af912fedc8"
            ]
          }
        ],
        "certainty": "High",
        "primary_evidence": [
          "trufor"
        ],
        "synthesis": "TruFor 高响应覆盖篷布主体并延伸至上方背景，区域可靠性高，原图篷布边界/褶皱与热图对齐，证据足以确认局部 Tampered；PIM 不会提供可靠性图或更强判据，故不调用。整图来源未测；局部 Tampered 使总体为 Fake。",
        "report": "篷布主体及上方背景有高覆盖、高可靠的 TruFor 高响应，局部按篡改；PIM 未调用；整图来源未测；局部 Tampered 使总体为 Fake。"
      },
      "before": [
        {
          "from": "user",
          "kind": "image",
          "text": "<image>\n请分析这张图像的真实性，并使用法证工具箱开展多轮质证。"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: [0, 0, 746, 995]\nVisual Observation: 仓库前景是一辆盖着浅色篷布的大卡车；篷布大面积平整，边缘和绑带处有折线，篷布与车体/背景交界偏硬。\nSuspected Anomalies: 篷布整体可能有替换/重绘；需要 TruFor 检查篷布主体高响应和可靠性。\nTool Target & Hypothesis: <call_trufor>[0, 0, 746, 995]</call_trufor> —— 先测该区域的异常响应与可靠性。\n</planning>\n<call_trufor>[0, 0, 746, 995]</call_trufor>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-af912fedc8\", \"expert\": \"trufor\", \"capability\": \"local_manipulation\", \"measurement\": \"manipulation_anomaly_score\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"manipulation_anomaly_score\", \"value\": 0.980405, \"range\": [0.0, 1.0], \"direction\": \"higher_is_local_manipulation\", \"direction_for_this_value\": \"above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"the local tool's fixed diagnostic threshold, not fitted as a probability\", \"raw_band\": {\"label\": \"高\", \"english\": \"high\", \"range\": [0.8, 1.0], \"note\": \"仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。\"}}, \"reading\": \"局部篡改检测分数 0.9804（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.\", \"map_coordinates\": {\"space\": \"original_image\", \"bbox_format\": \"[ymin, xmin, ymax, xmax]\", \"bbox_units\": \"normalized_0_1000\", \"note\": \"Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions.\"}, \"artifact_layout\": {\"original_crop\": {\"title\": \"Original image — same region\", \"low_colour\": null, \"high_colour\": null, \"low_label\": \"SAME CROP\", \"high_label\": \"ORIGINAL\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [0, 0, 746, 995], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}, \"anomaly_map\": {\"title\": \"TruFor anomaly map — same region\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW response (blue)\", \"high_label\": \"HIGH response (red)\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [0, 0, 746, 995], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}, \"confidence_map\": {\"title\": \"TruFor confidence map — same region\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW reliability (blue)\", \"high_label\": \"HIGH reliability (red)\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [0, 0, 746, 995], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}}, \"candidate_regions\": [{\"candidate_id\": \"c1\", \"bbox_normalized_1000\": [0, 0, 758, 982], \"sources\": [\"trufor\"], \"rank_score\": 0.739433, \"mean_response\": 0.955837, \"area_fraction\": 0.598454, \"high_response_pixels\": 59290, \"reliability\": 0.914793, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-af912fedc8\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [0, 0, 758, 982], \"evidence_id\": \"E-af912fedc8\", \"mean_response\": 0.955837, \"area_fraction\": 0.598454, \"high_response_pixels\": 59290, \"reliability\": 0.914793, \"reliability_source\": \"trufor\"}}}, {\"candidate_id\": \"c2\", \"bbox_normalized_1000\": [586, 571, 605, 574], \"sources\": [\"trufor\"], \"rank_score\": 0.00371, \"mean_response\": 0.522226, \"area_fraction\": 5e-05, \"high_response_pixels\": 5, \"reliability\": 0.960583, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-af912fedc8\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [586, 571, 605, 574], \"evidence_id\": \"E-af912fedc8\", \"mean_response\": 0.522226, \"area_fraction\": 5e-05, \"high_response_pixels\": 5, \"reliability\": 0.960583, \"reliability_source\": \"trufor\"}}}], \"candidate_regions_note\": \"Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.\", \"visual_artifacts\": [\"traces/evidence/session_20261207_183331_71090_1/model_anomaly_map_E-af912fedc8.png\", \"traces/evidence/session_20261207_183331_71090_1/model_confidence_map_E-af912fedc8.png\"], \"artifact_meaning\": \"Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability.\"}",
          "evidence": {
            "evidence_id": "E-af912fedc8",
            "expert": "trufor",
            "capability": "local_manipulation",
            "measurement": "manipulation_anomaly_score",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "manipulation_anomaly_score",
              "value": 0.980405,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_local_manipulation",
              "direction_for_this_value": "above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "the local tool's fixed diagnostic threshold, not fitted as a probability",
              "raw_band": {
                "label": "高",
                "english": "high",
                "range": [
                  0.8,
                  1.0
                ],
                "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。"
              }
            },
            "reading": "局部篡改检测分数 0.9804（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.",
            "map_coordinates": {
              "space": "original_image",
              "bbox_format": "[ymin, xmin, ymax, xmax]",
              "bbox_units": "normalized_0_1000",
              "note": "Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions."
            },
            "artifact_layout": {
              "original_crop": {
                "title": "Original image — same region",
                "low_colour": null,
                "high_colour": null,
                "low_label": "SAME CROP",
                "high_label": "ORIGINAL",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  0,
                  0,
                  746,
                  995
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              },
              "anomaly_map": {
                "title": "TruFor anomaly map — same region",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW response (blue)",
                "high_label": "HIGH response (red)",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  0,
                  0,
                  746,
                  995
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              },
              "confidence_map": {
                "title": "TruFor confidence map — same region",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW reliability (blue)",
                "high_label": "HIGH reliability (red)",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  0,
                  0,
                  746,
                  995
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              }
            },
            "candidate_regions": [
              {
                "candidate_id": "c1",
                "bbox_normalized_1000": [
                  0,
                  0,
                  758,
                  982
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.739433,
                "mean_response": 0.955837,
                "area_fraction": 0.598454,
                "high_response_pixels": 59290,
                "reliability": 0.914793,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-af912fedc8",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      0,
                      0,
                      758,
                      982
                    ],
                    "evidence_id": "E-af912fedc8",
                    "mean_response": 0.955837,
                    "area_fraction": 0.598454,
                    "high_response_pixels": 59290,
                    "reliability": 0.914793,
                    "reliability_source": "trufor"
                  }
                }
              },
              {
                "candidate_id": "c2",
                "bbox_normalized_1000": [
                  586,
                  571,
                  605,
                  574
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.00371,
                "mean_response": 0.522226,
                "area_fraction": 5e-05,
                "high_response_pixels": 5,
                "reliability": 0.960583,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-af912fedc8",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      586,
                      571,
                      605,
                      574
                    ],
                    "evidence_id": "E-af912fedc8",
                    "mean_response": 0.522226,
                    "area_fraction": 5e-05,
                    "high_response_pixels": 5,
                    "reliability": 0.960583,
                    "reliability_source": "trufor"
                  }
                }
              }
            ],
            "candidate_regions_note": "Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.",
            "visual_artifacts": [
              "traces/evidence/session_20261207_183331_71090_1/model_anomaly_map_E-af912fedc8.png",
              "traces/evidence/session_20261207_183331_71090_1/model_confidence_map_E-af912fedc8.png"
            ],
            "artifact_meaning": "Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability."
          },
          "tool": "trufor"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - trufor（E-af912fedc8）：manipulation_anomaly_score=0.980405（该值的方向：above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：尚未测量\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-af912fedc8）\n  - pim：尚未测量\n尚可调用（尚未尝试）：probe、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [0, 0, 758, 982]，来源 trufor，平均响应 0.956，同区可靠性 0.915，高响应面积 59.8%）；另有 1 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]"
        }
      ],
      "image_path": "dataset/AutoSplice_q95/Forged_JPEG100/71090_1.jpg",
      "source_image": "dataset/AutoSplice/Forged_JPEG100/71090_1.jpg",
      "source_trace": "sft_data/deep_sft_v2_20261207/traces/forensic_sft_session_20261207_183331_71090_1.json",
      "evidence_summary": {
        "trufor": {
          "score": 0.980405,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": 0.9980674386024475,
          "peak_normalized_1000": [
            553,
            210
          ],
          "high_response_fraction": 0.5985041182170543,
          "confidence_mean": 0.9357767505426855,
          "low_confidence_fraction": 0.0
        }
      },
      "assets": {
        "original": "assets/autosplice__71090__1__q95/original.jpg",
        "mask": "assets/autosplice__71090__1__q95/mask.png",
        "mask_status": "available",
        "tools": {
          "trufor": {
            "anomaly": "assets/autosplice__71090__1__q95/trufor_anomaly.png",
            "confidence": "assets/autosplice__71090__1__q95/trufor_confidence.png",
            "region": null
          }
        },
        "offline_trufor": null,
        "trace": "traces/autosplice__71090__1__q95.json",
        "missing": []
      },
      "offline": {
        "post_target": [],
        "final_verdict": {
          "verdict": "Fake",
          "verdict_status": "model_concluded",
          "certainty": "High",
          "verdict_schema": "certainty_v1",
          "request_mode": "deep",
          "local_followup_hints": [
            {
              "after_expert": "trufor_expert",
              "other_tools": [
                "pim"
              ]
            }
          ],
          "deep_local_evidence_hints": [
            {
              "note": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [0, 0, 758, 982]，来源 trufor，平均响应 0.956，同区可靠性 0.915，高响应面积 59.8%）；另有 1 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]",
              "source": "trufor_expert",
              "tool": "trufor",
              "candidate_id": "c1",
              "bbox_normalized_1000": [
                0,
                0,
                758,
                982
              ],
              "sources": [
                "trufor"
              ],
              "mean_response": 0.955837,
              "reliability": 0.914793,
              "area_fraction": 0.598454,
              "other_candidates": 1,
              "followup_candidates": [],
              "followup_candidate_ids": []
            }
          ],
          "tool_status": {
            "measured": [
              {
                "tool": "trufor",
                "source": "trufor_expert",
                "evidence_id": "E-af912fedc8"
              }
            ],
            "failed": [],
            "not_called": [
              {
                "tool": "probe",
                "source": "probe_dino_expert"
              },
              {
                "tool": "pim",
                "source": "pim_expert"
              }
            ],
            "text": "工具状态：已测量 trufor(E-af912fedc8)；失败 无；未调用 probe、pim。"
          },
          "report": "工具状态：已测量 trufor(E-af912fedc8)；失败 无；未调用 probe、pim。 篷布主体及上方背景有高覆盖、高可靠的 TruFor 高响应，局部按篡改；PIM 未调用；整图来源未测；局部 Tampered 使总体为 Fake。",
          "synthesis": "TruFor 高响应覆盖篷布主体并延伸至上方背景，区域可靠性高，原图篷布边界/褶皱与热图对齐，证据足以确认局部 Tampered；PIM 不会提供可靠性图或更强判据，故不调用。整图来源未测；局部 Tampered 使总体为 Fake。",
          "local_manipulation": "Tampered",
          "suspicious_regions": [
            {
              "bbox": [
                0,
                0,
                746,
                995
              ],
              "scope": "local_candidate",
              "reason": "TruFor 高响应覆盖篷布主体并延伸至上方背景，区域可靠性高，高响应与篷布边缘/褶皱对齐。",
              "evidence": [
                "E-af912fedc8"
              ]
            }
          ],
          "primary_evidence": [
            "trufor"
          ],
          "policy_reason": "model_concluded",
          "policy_reasons": [
            "model_concluded"
          ],
          "model_candidate": "Fake",
          "evidence_check": {
            "status": "pass",
            "findings": [],
            "candidates": [],
            "same_region_check": {
              "status": "pass",
              "findings": []
            },
            "entry": "candidate",
            "caveat": "未命中不等于已证明忠实：检查只覆盖已定义的模式"
          },
          "coverage_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "certainty_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "synthesis_check": {
            "status": "pass",
            "feedback": null,
            "original_output": null,
            "remaining_missing": false
          },
          "conclusion": {
            "source": "candidate",
            "calls": [],
            "calls_executed": true,
            "verdict_parse": "ok"
          },
          "whole_image_generation": "Fake",
          "output_schema": "deep_overall_truth_v1",
          "whole_image_generation_semantics": "overall_truth"
        },
        "note": "v2 轨迹；目标轮之后的补测无。"
      },
      "missing": [],
      "controlled_watermark": false
    },
    {
      "sample_id": "autosplice__55749__0__q95",
      "class": "direct_close_after_coordinate_fix",
      "class_label": "单专家结案 / 坐标修正",
      "dataset": "AutoSplice",
      "source_id": "55749",
      "truth": {
        "overall": "Fake",
        "source_whole": "Uncertain",
        "local": "Tampered"
      },
      "controller_whole": "Fake",
      "target_action": "verdict",
      "target_kind": "final",
      "target_provenance": "rewrite",
      "change_type": "rewrite",
      "reason": "The old [406,105,859,988] was swapped; corrected [105,406,992,862] contains the full-image peak. Keep the single-TruFor close.",
      "target_text": "<reasoning>\nTruFor 的局部分数为 0.971251，高于阈值；区域内高响应面积约 ，区域可靠性均值 、低可靠 ；高响应集中在蛇身与黄色物体交界附近，峰值在该交界上缘。未覆盖的主要是物体边缘和低响应过渡带，没有形成独立疑点，原图物体轮廓/蛇身接触位置与热图对齐；PIM 未调用，因为它只返回异常图，不会补出更强的覆盖判据。整图来源未测；局部 Tampered 支撑总体 Fake。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Tampered\", \"suspicious_regions\": [{\"bbox\": [105, 406, 992, 862], \"reason\": \"TruFor 高响应集中在蛇身与黄色物体交界附近，区域可靠性高，高响应与物体轮廓/蛇身接触位置对齐。\", \"evidence\": [\"E-0a57b47f6d\"]}], \"certainty\": \"High\", \"primary_evidence\": [\"trufor\"], \"synthesis\": \"TruFor 高响应集中在蛇身与黄色物体交界附近，区域可靠性高，原图物体边界/蛇身关系与热图对齐，证据足以确认局部 Tampered；PIM 不会提供可靠性图或更强判据，故不调用。整图来源未测；局部 Tampered 使总体为 Fake。\", \"report\": \"蛇身与黄色物体交界附近有高覆盖、高可靠的 TruFor 高响应，局部按篡改；PIM 未调用；整图来源未测；局部 Tampered 使总体为 Fake。\"}\n</verdict>",
      "target_verdict": {
        "verdict": "Fake",
        "local_manipulation": "Tampered",
        "suspicious_regions": [
          {
            "bbox": [
              105,
              406,
              992,
              862
            ],
            "reason": "TruFor 高响应集中在蛇身与黄色物体交界附近，区域可靠性高，高响应与物体轮廓/蛇身接触位置对齐。",
            "evidence": [
              "E-0a57b47f6d"
            ]
          }
        ],
        "certainty": "High",
        "primary_evidence": [
          "trufor"
        ],
        "synthesis": "TruFor 高响应集中在蛇身与黄色物体交界附近，区域可靠性高，原图物体边界/蛇身关系与热图对齐，证据足以确认局部 Tampered；PIM 不会提供可靠性图或更强判据，故不调用。整图来源未测；局部 Tampered 使总体为 Fake。",
        "report": "蛇身与黄色物体交界附近有高覆盖、高可靠的 TruFor 高响应，局部按篡改；PIM 未调用；整图来源未测；局部 Tampered 使总体为 Fake。"
      },
      "before": [
        {
          "from": "user",
          "kind": "image",
          "text": "<image>\n请分析这张图像的真实性，并使用法证工具箱开展多轮质证。"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: [105, 406, 992, 862]\nVisual Observation: 蛇盘在黄色物体上，黄色物体占据画面右侧；物体边缘与背景/蛇身交界偏硬，表面纹理不连续。\nSuspected Anomalies: 黄色物体整体可能是后贴内容；需要 TruFor 检查物体主体高响应与可靠性。\nTool Target & Hypothesis: <call_trufor>[105, 406, 992, 862]</call_trufor> —— 先测该区域的异常响应与可靠性。\n</planning>\n<call_trufor>[105, 406, 992, 862]</call_trufor>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-0a57b47f6d\", \"expert\": \"trufor\", \"capability\": \"local_manipulation\", \"measurement\": \"manipulation_anomaly_score\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"manipulation_anomaly_score\", \"value\": 0.971251, \"range\": [0.0, 1.0], \"direction\": \"higher_is_local_manipulation\", \"direction_for_this_value\": \"above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"the local tool's fixed diagnostic threshold, not fitted as a probability\", \"raw_band\": {\"label\": \"高\", \"english\": \"high\", \"range\": [0.8, 1.0], \"note\": \"仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。\"}}, \"reading\": \"局部篡改检测分数 0.9713（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.\", \"map_coordinates\": {\"space\": \"original_image\", \"bbox_format\": \"[ymin, xmin, ymax, xmax]\", \"bbox_units\": \"normalized_0_1000\", \"note\": \"Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions.\"}, \"artifact_layout\": {\"original_crop\": {\"title\": \"Original image — same region\", \"low_colour\": null, \"high_colour\": null, \"low_label\": \"SAME CROP\", \"high_label\": \"ORIGINAL\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [105, 406, 992, 862], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}, \"anomaly_map\": {\"title\": \"TruFor anomaly map — same region\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW response (blue)\", \"high_label\": \"HIGH response (red)\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [105, 406, 992, 862], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}, \"confidence_map\": {\"title\": \"TruFor confidence map — same region\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW reliability (blue)\", \"high_label\": \"HIGH reliability (red)\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [105, 406, 992, 862], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}}, \"candidate_regions\": [{\"candidate_id\": \"c1\", \"bbox_normalized_1000\": [117, 404, 1000, 784], \"sources\": [\"trufor\"], \"rank_score\": 0.454289, \"mean_response\": 0.914949, \"area_fraction\": 0.246531, \"high_response_pixels\": 24235, \"reliability\": 0.781376, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-0a57b47f6d\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [117, 404, 1000, 784], \"evidence_id\": \"E-0a57b47f6d\", \"mean_response\": 0.914949, \"area_fraction\": 0.246531, \"high_response_pixels\": 24235, \"reliability\": 0.781376, \"reliability_source\": \"trufor\"}}}, {\"candidate_id\": \"c2\", \"bbox_normalized_1000\": [922, 641, 969, 677], \"sources\": [\"trufor\"], \"rank_score\": 0.017692, \"mean_response\": 0.533764, \"area_fraction\": 0.001099, \"high_response_pixels\": 108, \"reliability\": 0.78027, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-0a57b47f6d\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [922, 641, 969, 677], \"evidence_id\": \"E-0a57b47f6d\", \"mean_response\": 0.533764, \"area_fraction\": 0.001099, \"high_response_pixels\": 108, \"reliability\": 0.78027, \"reliability_source\": \"trufor\"}}}, {\"candidate_id\": \"c3\", \"bbox_normalized_1000\": [973, 669, 1000, 685], \"sources\": [\"trufor\"], \"rank_score\": 0.008046, \"mean_response\": 0.504518, \"area_fraction\": 0.000254, \"high_response_pixels\": 25, \"reliability\": 0.774292, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-0a57b47f6d\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [973, 669, 1000, 685], \"evidence_id\": \"E-0a57b47f6d\", \"mean_response\": 0.504518, \"area_fraction\": 0.000254, \"high_response_pixels\": 25, \"reliability\": 0.774292, \"reliability_source\": \"trufor\"}}}], \"candidate_regions_note\": \"Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.\", \"visual_artifacts\": [\"traces/evidence/session_20261207_183340_55749_0/model_anomaly_map_E-0a57b47f6d.png\", \"traces/evidence/session_20261207_183340_55749_0/model_confidence_map_E-0a57b47f6d.png\"], \"artifact_meaning\": \"Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability.\"}",
          "evidence": {
            "evidence_id": "E-0a57b47f6d",
            "expert": "trufor",
            "capability": "local_manipulation",
            "measurement": "manipulation_anomaly_score",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "manipulation_anomaly_score",
              "value": 0.971251,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_local_manipulation",
              "direction_for_this_value": "above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "the local tool's fixed diagnostic threshold, not fitted as a probability",
              "raw_band": {
                "label": "高",
                "english": "high",
                "range": [
                  0.8,
                  1.0
                ],
                "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。"
              }
            },
            "reading": "局部篡改检测分数 0.9713（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.",
            "map_coordinates": {
              "space": "original_image",
              "bbox_format": "[ymin, xmin, ymax, xmax]",
              "bbox_units": "normalized_0_1000",
              "note": "Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions."
            },
            "artifact_layout": {
              "original_crop": {
                "title": "Original image — same region",
                "low_colour": null,
                "high_colour": null,
                "low_label": "SAME CROP",
                "high_label": "ORIGINAL",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  105,
                  406,
                  992,
                  862
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              },
              "anomaly_map": {
                "title": "TruFor anomaly map — same region",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW response (blue)",
                "high_label": "HIGH response (red)",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  105,
                  406,
                  992,
                  862
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              },
              "confidence_map": {
                "title": "TruFor confidence map — same region",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW reliability (blue)",
                "high_label": "HIGH reliability (red)",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  105,
                  406,
                  992,
                  862
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              }
            },
            "candidate_regions": [
              {
                "candidate_id": "c1",
                "bbox_normalized_1000": [
                  117,
                  404,
                  1000,
                  784
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.454289,
                "mean_response": 0.914949,
                "area_fraction": 0.246531,
                "high_response_pixels": 24235,
                "reliability": 0.781376,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-0a57b47f6d",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      117,
                      404,
                      1000,
                      784
                    ],
                    "evidence_id": "E-0a57b47f6d",
                    "mean_response": 0.914949,
                    "area_fraction": 0.246531,
                    "high_response_pixels": 24235,
                    "reliability": 0.781376,
                    "reliability_source": "trufor"
                  }
                }
              },
              {
                "candidate_id": "c2",
                "bbox_normalized_1000": [
                  922,
                  641,
                  969,
                  677
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.017692,
                "mean_response": 0.533764,
                "area_fraction": 0.001099,
                "high_response_pixels": 108,
                "reliability": 0.78027,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-0a57b47f6d",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      922,
                      641,
                      969,
                      677
                    ],
                    "evidence_id": "E-0a57b47f6d",
                    "mean_response": 0.533764,
                    "area_fraction": 0.001099,
                    "high_response_pixels": 108,
                    "reliability": 0.78027,
                    "reliability_source": "trufor"
                  }
                }
              },
              {
                "candidate_id": "c3",
                "bbox_normalized_1000": [
                  973,
                  669,
                  1000,
                  685
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.008046,
                "mean_response": 0.504518,
                "area_fraction": 0.000254,
                "high_response_pixels": 25,
                "reliability": 0.774292,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-0a57b47f6d",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      973,
                      669,
                      1000,
                      685
                    ],
                    "evidence_id": "E-0a57b47f6d",
                    "mean_response": 0.504518,
                    "area_fraction": 0.000254,
                    "high_response_pixels": 25,
                    "reliability": 0.774292,
                    "reliability_source": "trufor"
                  }
                }
              }
            ],
            "candidate_regions_note": "Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.",
            "visual_artifacts": [
              "traces/evidence/session_20261207_183340_55749_0/model_anomaly_map_E-0a57b47f6d.png",
              "traces/evidence/session_20261207_183340_55749_0/model_confidence_map_E-0a57b47f6d.png"
            ],
            "artifact_meaning": "Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability."
          },
          "tool": "trufor"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - trufor（E-0a57b47f6d）：manipulation_anomaly_score=0.971251（该值的方向：above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：尚未测量\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-0a57b47f6d）\n  - pim：尚未测量\n尚可调用（尚未尝试）：probe、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [117, 404, 1000, 784]，来源 trufor，平均响应 0.915，同区可靠性 0.781，高响应面积 24.7%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]"
        }
      ],
      "image_path": "dataset/AutoSplice_q95/Forged_JPEG100/55749_0.jpg",
      "source_image": "dataset/AutoSplice/Forged_JPEG100/55749_0.jpg",
      "source_trace": "sft_data/deep_sft_v2_20261207/traces/forensic_sft_session_20261207_183340_55749_0.json",
      "evidence_summary": {
        "trufor": {
          "score": 0.971251,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": 0.997547447681427,
          "peak_normalized_1000": [
            290,
            702
          ],
          "high_response_fraction": 0.24788411458333334,
          "confidence_mean": 0.9112094201333699,
          "low_confidence_fraction": 0.0007222493489583334
        }
      },
      "assets": {
        "original": "assets/autosplice__55749__0__q95/original.jpg",
        "mask": "assets/autosplice__55749__0__q95/mask.png",
        "mask_status": "available",
        "tools": {
          "trufor": {
            "anomaly": "assets/autosplice__55749__0__q95/trufor_anomaly.png",
            "confidence": "assets/autosplice__55749__0__q95/trufor_confidence.png",
            "region": null
          }
        },
        "offline_trufor": null,
        "trace": "traces/autosplice__55749__0__q95.json",
        "missing": []
      },
      "offline": {
        "post_target": [],
        "final_verdict": {
          "verdict": "Fake",
          "verdict_status": "model_concluded",
          "certainty": "High",
          "verdict_schema": "certainty_v1",
          "request_mode": "deep",
          "local_followup_hints": [
            {
              "after_expert": "trufor_expert",
              "other_tools": [
                "pim"
              ]
            }
          ],
          "deep_local_evidence_hints": [
            {
              "note": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [117, 404, 1000, 784]，来源 trufor，平均响应 0.915，同区可靠性 0.781，高响应面积 24.7%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]",
              "source": "trufor_expert",
              "tool": "trufor",
              "candidate_id": "c1",
              "bbox_normalized_1000": [
                117,
                404,
                1000,
                784
              ],
              "sources": [
                "trufor"
              ],
              "mean_response": 0.914949,
              "reliability": 0.781376,
              "area_fraction": 0.246531,
              "other_candidates": 2,
              "followup_candidates": [],
              "followup_candidate_ids": []
            }
          ],
          "tool_status": {
            "measured": [
              {
                "tool": "trufor",
                "source": "trufor_expert",
                "evidence_id": "E-0a57b47f6d"
              }
            ],
            "failed": [],
            "not_called": [
              {
                "tool": "probe",
                "source": "probe_dino_expert"
              },
              {
                "tool": "pim",
                "source": "pim_expert"
              }
            ],
            "text": "工具状态：已测量 trufor(E-0a57b47f6d)；失败 无；未调用 probe、pim。"
          },
          "report": "工具状态：已测量 trufor(E-0a57b47f6d)；失败 无；未调用 probe、pim。 蛇身与黄色物体交界附近有高覆盖、高可靠的 TruFor 高响应，局部按篡改；PIM 未调用；整图来源未测；局部 Tampered 使总体为 Fake。",
          "synthesis": "TruFor 高响应集中在蛇身与黄色物体交界附近，区域可靠性高，原图物体边界/蛇身关系与热图对齐，证据足以确认局部 Tampered；PIM 不会提供可靠性图或更强判据，故不调用。整图来源未测；局部 Tampered 使总体为 Fake。",
          "local_manipulation": "Tampered",
          "suspicious_regions": [
            {
              "bbox": [
                105,
                406,
                992,
                862
              ],
              "scope": "local_candidate",
              "reason": "TruFor 高响应集中在蛇身与黄色物体交界附近，区域可靠性高，高响应与物体轮廓/蛇身接触位置对齐。",
              "evidence": [
                "E-0a57b47f6d"
              ]
            }
          ],
          "primary_evidence": [
            "trufor"
          ],
          "policy_reason": "model_concluded",
          "policy_reasons": [
            "model_concluded"
          ],
          "model_candidate": "Fake",
          "evidence_check": {
            "status": "pass",
            "findings": [],
            "candidates": [],
            "same_region_check": {
              "status": "pass",
              "findings": []
            },
            "entry": "candidate",
            "caveat": "未命中不等于已证明忠实：检查只覆盖已定义的模式"
          },
          "coverage_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "certainty_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "synthesis_check": {
            "status": "pass",
            "feedback": null,
            "original_output": null,
            "remaining_missing": false
          },
          "conclusion": {
            "source": "candidate",
            "calls": [],
            "calls_executed": true,
            "verdict_parse": "ok"
          },
          "whole_image_generation": "Fake",
          "output_schema": "deep_overall_truth_v1",
          "whole_image_generation_semantics": "overall_truth"
        },
        "note": "v2 轨迹；目标轮之后的补测无。"
      },
      "missing": [],
      "controlled_watermark": false
    },
    {
      "sample_id": "autosplice__45722__1__q95",
      "class": "direct_close_after_coordinate_fix",
      "class_label": "单专家结案 / 坐标修正",
      "dataset": "AutoSplice",
      "source_id": "45722",
      "truth": {
        "overall": "Fake",
        "source_whole": "Uncertain",
        "local": "Tampered"
      },
      "controller_whole": "Fake",
      "target_action": "verdict",
      "target_kind": "final",
      "target_provenance": "rewrite",
      "change_type": "rewrite",
      "reason": "The old [70,568,863,853] only covered the right band; corrected [568,70,857,867] follows the lower boat body.",
      "target_text": "<reasoning>\nTruFor 的局部分数为 0.920268，高于阈值；区域内高响应面积约 ，区域可靠性均值 、低可靠 ；高响应虽窄，但覆盖下方船体主体边界这一关键疑点，峰值落在船体轮廓；原图船体/水面关系与热图对齐。未覆盖的少量水面边缘没有形成独立疑点，PIM 不会补出更强的覆盖判据，故不调用；整图来源未测；局部 Tampered 支撑总体 Fake。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Tampered\", \"suspicious_regions\": [{\"bbox\": [568, 70, 857, 867], \"reason\": \"TruFor 的窄高响应覆盖下方船体关键轮廓，区域可靠性高，原图船体/水面关系与热图对齐。\", \"evidence\": [\"E-8f794083e9\"]}], \"certainty\": \"High\", \"primary_evidence\": [\"trufor\"], \"synthesis\": \"TruFor 高响应虽窄但覆盖船体关键疑点、区域可靠性高，原图船体/水面关系与热图对齐，局部按 Tampered；PIM 不调用。整图来源未测；局部 Tampered 使总体为 Fake。\", \"report\": \"下方船体的关键轮廓有窄而高可靠的 TruFor 高响应，局部按篡改；PIM 未调用；整图来源未测；局部 Tampered 使总体为 Fake。\"}\n</verdict>",
      "target_verdict": {
        "verdict": "Fake",
        "local_manipulation": "Tampered",
        "suspicious_regions": [
          {
            "bbox": [
              568,
              70,
              857,
              867
            ],
            "reason": "TruFor 的窄高响应覆盖下方船体关键轮廓，区域可靠性高，原图船体/水面关系与热图对齐。",
            "evidence": [
              "E-8f794083e9"
            ]
          }
        ],
        "certainty": "High",
        "primary_evidence": [
          "trufor"
        ],
        "synthesis": "TruFor 高响应虽窄但覆盖船体关键疑点、区域可靠性高，原图船体/水面关系与热图对齐，局部按 Tampered；PIM 不调用。整图来源未测；局部 Tampered 使总体为 Fake。",
        "report": "下方船体的关键轮廓有窄而高可靠的 TruFor 高响应，局部按篡改；PIM 未调用；整图来源未测；局部 Tampered 使总体为 Fake。"
      },
      "before": [
        {
          "from": "user",
          "kind": "image",
          "text": "<image>\n请分析这张图像的真实性，并使用法证工具箱开展多轮质证。"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: [568, 70, 857, 867]\nVisual Observation: 灰阶照片，画面上方一艘舰船，下方一艘深色船体/潜艇横在水面，船体与水面/背景交界偏硬。\nSuspected Anomalies: 下方船体是关键疑点；需要 TruFor 检查船体区域的覆盖和可靠性。\nTool Target & Hypothesis: <call_trufor>[568, 70, 857, 867]</call_trufor> —— 先测该区域的异常响应与可靠性。\n</planning>\n<call_trufor>[568, 70, 857, 867]</call_trufor>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-8f794083e9\", \"expert\": \"trufor\", \"capability\": \"local_manipulation\", \"measurement\": \"manipulation_anomaly_score\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"manipulation_anomaly_score\", \"value\": 0.920268, \"range\": [0.0, 1.0], \"direction\": \"higher_is_local_manipulation\", \"direction_for_this_value\": \"above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"the local tool's fixed diagnostic threshold, not fitted as a probability\", \"raw_band\": {\"label\": \"高\", \"english\": \"high\", \"range\": [0.8, 1.0], \"note\": \"仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。\"}}, \"reading\": \"局部篡改检测分数 0.9203（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.\", \"map_coordinates\": {\"space\": \"original_image\", \"bbox_format\": \"[ymin, xmin, ymax, xmax]\", \"bbox_units\": \"normalized_0_1000\", \"note\": \"Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions.\"}, \"artifact_layout\": {\"original_crop\": {\"title\": \"Original image — same region\", \"low_colour\": null, \"high_colour\": null, \"low_label\": \"SAME CROP\", \"high_label\": \"ORIGINAL\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [568, 70, 857, 867], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}, \"anomaly_map\": {\"title\": \"TruFor anomaly map — same region\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW response (blue)\", \"high_label\": \"HIGH response (red)\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [568, 70, 857, 867], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}, \"confidence_map\": {\"title\": \"TruFor confidence map — same region\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW reliability (blue)\", \"high_label\": \"HIGH reliability (red)\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [568, 70, 857, 867], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}}, \"candidate_regions\": [{\"candidate_id\": \"c1\", \"bbox_normalized_1000\": [583, 66, 812, 863], \"sources\": [\"trufor\"], \"rank_score\": 0.232859, \"mean_response\": 0.823258, \"area_fraction\": 0.080005, \"high_response_pixels\": 5448, \"reliability\": 0.611244, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-8f794083e9\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [583, 66, 812, 863], \"evidence_id\": \"E-8f794083e9\", \"mean_response\": 0.823258, \"area_fraction\": 0.080005, \"high_response_pixels\": 5448, \"reliability\": 0.611244, \"reliability_source\": \"trufor\"}}}, {\"candidate_id\": \"c2\", \"bbox_normalized_1000\": [977, 62, 1000, 191], \"sources\": [\"trufor\"], \"rank_score\": 0.027095, \"mean_response\": 0.545491, \"area_fraction\": 0.002467, \"high_response_pixels\": 168, \"reliability\": 0.810323, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-8f794083e9\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [977, 62, 1000, 191], \"evidence_id\": \"E-8f794083e9\", \"mean_response\": 0.545491, \"area_fraction\": 0.002467, \"high_response_pixels\": 168, \"reliability\": 0.810323, \"reliability_source\": \"trufor\"}}}, {\"candidate_id\": \"c3\", \"bbox_normalized_1000\": [970, 941, 1000, 1000], \"sources\": [\"trufor\"], \"rank_score\": 0.021854, \"mean_response\": 0.597824, \"area_fraction\": 0.001336, \"high_response_pixels\": 91, \"reliability\": 0.693767, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-8f794083e9\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [970, 941, 1000, 1000], \"evidence_id\": \"E-8f794083e9\", \"mean_response\": 0.597824, \"area_fraction\": 0.001336, \"high_response_pixels\": 91, \"reliability\": 0.693767, \"reliability_source\": \"trufor\"}}}], \"candidate_regions_note\": \"Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.\", \"visual_artifacts\": [\"traces/evidence/session_20261207_183349_45722_1/model_anomaly_map_E-8f794083e9.png\", \"traces/evidence/session_20261207_183349_45722_1/model_confidence_map_E-8f794083e9.png\"], \"artifact_meaning\": \"Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability.\"}",
          "evidence": {
            "evidence_id": "E-8f794083e9",
            "expert": "trufor",
            "capability": "local_manipulation",
            "measurement": "manipulation_anomaly_score",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "manipulation_anomaly_score",
              "value": 0.920268,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_local_manipulation",
              "direction_for_this_value": "above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "the local tool's fixed diagnostic threshold, not fitted as a probability",
              "raw_band": {
                "label": "高",
                "english": "high",
                "range": [
                  0.8,
                  1.0
                ],
                "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。"
              }
            },
            "reading": "局部篡改检测分数 0.9203（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.",
            "map_coordinates": {
              "space": "original_image",
              "bbox_format": "[ymin, xmin, ymax, xmax]",
              "bbox_units": "normalized_0_1000",
              "note": "Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions."
            },
            "artifact_layout": {
              "original_crop": {
                "title": "Original image — same region",
                "low_colour": null,
                "high_colour": null,
                "low_label": "SAME CROP",
                "high_label": "ORIGINAL",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  568,
                  70,
                  857,
                  867
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              },
              "anomaly_map": {
                "title": "TruFor anomaly map — same region",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW response (blue)",
                "high_label": "HIGH response (red)",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  568,
                  70,
                  857,
                  867
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              },
              "confidence_map": {
                "title": "TruFor confidence map — same region",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW reliability (blue)",
                "high_label": "HIGH reliability (red)",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  568,
                  70,
                  857,
                  867
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              }
            },
            "candidate_regions": [
              {
                "candidate_id": "c1",
                "bbox_normalized_1000": [
                  583,
                  66,
                  812,
                  863
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.232859,
                "mean_response": 0.823258,
                "area_fraction": 0.080005,
                "high_response_pixels": 5448,
                "reliability": 0.611244,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-8f794083e9",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      583,
                      66,
                      812,
                      863
                    ],
                    "evidence_id": "E-8f794083e9",
                    "mean_response": 0.823258,
                    "area_fraction": 0.080005,
                    "high_response_pixels": 5448,
                    "reliability": 0.611244,
                    "reliability_source": "trufor"
                  }
                }
              },
              {
                "candidate_id": "c2",
                "bbox_normalized_1000": [
                  977,
                  62,
                  1000,
                  191
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.027095,
                "mean_response": 0.545491,
                "area_fraction": 0.002467,
                "high_response_pixels": 168,
                "reliability": 0.810323,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-8f794083e9",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      977,
                      62,
                      1000,
                      191
                    ],
                    "evidence_id": "E-8f794083e9",
                    "mean_response": 0.545491,
                    "area_fraction": 0.002467,
                    "high_response_pixels": 168,
                    "reliability": 0.810323,
                    "reliability_source": "trufor"
                  }
                }
              },
              {
                "candidate_id": "c3",
                "bbox_normalized_1000": [
                  970,
                  941,
                  1000,
                  1000
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.021854,
                "mean_response": 0.597824,
                "area_fraction": 0.001336,
                "high_response_pixels": 91,
                "reliability": 0.693767,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-8f794083e9",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      970,
                      941,
                      1000,
                      1000
                    ],
                    "evidence_id": "E-8f794083e9",
                    "mean_response": 0.597824,
                    "area_fraction": 0.001336,
                    "high_response_pixels": 91,
                    "reliability": 0.693767,
                    "reliability_source": "trufor"
                  }
                }
              }
            ],
            "candidate_regions_note": "Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.",
            "visual_artifacts": [
              "traces/evidence/session_20261207_183349_45722_1/model_anomaly_map_E-8f794083e9.png",
              "traces/evidence/session_20261207_183349_45722_1/model_confidence_map_E-8f794083e9.png"
            ],
            "artifact_meaning": "Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability."
          },
          "tool": "trufor"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - trufor（E-8f794083e9）：manipulation_anomaly_score=0.920268（该值的方向：above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：尚未测量\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-8f794083e9）\n  - pim：尚未测量\n尚可调用（尚未尝试）：probe、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [583, 66, 812, 863]，来源 trufor，平均响应 0.823，同区可靠性 0.611，高响应面积 8.0%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]"
        }
      ],
      "image_path": "dataset/AutoSplice_q95/Forged_JPEG100/45722_1.jpg",
      "source_image": "dataset/AutoSplice/Forged_JPEG100/45722_1.jpg",
      "source_trace": "sft_data/deep_sft_v2_20261207/traces/forensic_sft_session_20261207_183349_45722_1.json",
      "evidence_summary": {
        "trufor": {
          "score": 0.920268,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": 0.9860715270042419,
          "peak_normalized_1000": [
            740,
            820
          ],
          "high_response_fraction": 0.08414591165413533,
          "confidence_mean": 0.9120424073673102,
          "low_confidence_fraction": 0.009192904135338346
        }
      },
      "assets": {
        "original": "assets/autosplice__45722__1__q95/original.jpg",
        "mask": "assets/autosplice__45722__1__q95/mask.png",
        "mask_status": "available",
        "tools": {
          "trufor": {
            "anomaly": "assets/autosplice__45722__1__q95/trufor_anomaly.png",
            "confidence": "assets/autosplice__45722__1__q95/trufor_confidence.png",
            "region": null
          }
        },
        "offline_trufor": null,
        "trace": "traces/autosplice__45722__1__q95.json",
        "missing": []
      },
      "offline": {
        "post_target": [],
        "final_verdict": {
          "verdict": "Fake",
          "verdict_status": "model_concluded",
          "certainty": "High",
          "verdict_schema": "certainty_v1",
          "request_mode": "deep",
          "local_followup_hints": [
            {
              "after_expert": "trufor_expert",
              "other_tools": [
                "pim"
              ]
            }
          ],
          "deep_local_evidence_hints": [
            {
              "note": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [583, 66, 812, 863]，来源 trufor，平均响应 0.823，同区可靠性 0.611，高响应面积 8.0%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]",
              "source": "trufor_expert",
              "tool": "trufor",
              "candidate_id": "c1",
              "bbox_normalized_1000": [
                583,
                66,
                812,
                863
              ],
              "sources": [
                "trufor"
              ],
              "mean_response": 0.823258,
              "reliability": 0.611244,
              "area_fraction": 0.080005,
              "other_candidates": 2,
              "followup_candidates": [],
              "followup_candidate_ids": []
            }
          ],
          "tool_status": {
            "measured": [
              {
                "tool": "trufor",
                "source": "trufor_expert",
                "evidence_id": "E-8f794083e9"
              }
            ],
            "failed": [],
            "not_called": [
              {
                "tool": "probe",
                "source": "probe_dino_expert"
              },
              {
                "tool": "pim",
                "source": "pim_expert"
              }
            ],
            "text": "工具状态：已测量 trufor(E-8f794083e9)；失败 无；未调用 probe、pim。"
          },
          "report": "工具状态：已测量 trufor(E-8f794083e9)；失败 无；未调用 probe、pim。 下方船体的关键轮廓有窄而高可靠的 TruFor 高响应，局部按篡改；PIM 未调用；整图来源未测；局部 Tampered 使总体为 Fake。",
          "synthesis": "TruFor 高响应虽窄但覆盖船体关键疑点、区域可靠性高，原图船体/水面关系与热图对齐，局部按 Tampered；PIM 不调用。整图来源未测；局部 Tampered 使总体为 Fake。",
          "local_manipulation": "Tampered",
          "suspicious_regions": [
            {
              "bbox": [
                568,
                70,
                857,
                867
              ],
              "scope": "local_candidate",
              "reason": "TruFor 的窄高响应覆盖下方船体关键轮廓，区域可靠性高，原图船体/水面关系与热图对齐。",
              "evidence": [
                "E-8f794083e9"
              ]
            }
          ],
          "primary_evidence": [
            "trufor"
          ],
          "policy_reason": "model_concluded",
          "policy_reasons": [
            "model_concluded"
          ],
          "model_candidate": "Fake",
          "evidence_check": {
            "status": "pass",
            "findings": [],
            "candidates": [],
            "same_region_check": {
              "status": "pass",
              "findings": []
            },
            "entry": "candidate",
            "caveat": "未命中不等于已证明忠实：检查只覆盖已定义的模式"
          },
          "coverage_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "certainty_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "synthesis_check": {
            "status": "pass",
            "feedback": null,
            "original_output": null,
            "remaining_missing": false
          },
          "conclusion": {
            "source": "candidate",
            "calls": [],
            "calls_executed": true,
            "verdict_parse": "ok"
          },
          "whole_image_generation": "Fake",
          "output_schema": "deep_overall_truth_v1",
          "whole_image_generation_semantics": "overall_truth"
        },
        "note": "v2 轨迹；目标轮之后的补测无。"
      },
      "missing": [],
      "controlled_watermark": false
    },
    {
      "sample_id": "autosplice__60430__1__q95",
      "class": "pim_call_for_reliability",
      "class_label": "同区补测 / 可靠性",
      "dataset": "AutoSplice",
      "source_id": "60430",
      "truth": {
        "overall": "Fake",
        "source_whole": "Uncertain",
        "local": "Tampered"
      },
      "controller_whole": "Fake",
      "target_action": "verdict",
      "target_kind": "final",
      "target_provenance": "rewrite",
      "change_type": "rewrite",
      "reason": "Keep the PIM call, but the reason is the low reliability at the wrist hotspot, not missing palm/newspaper coverage. Corrected box [0,466,988,1000].",
      "target_text": "<reasoning>\nTruFor 的局部分数为 0.836078，区域内高响应面积约 ，区域可靠性均值 、低可靠 ；主要响应在右手/手腕，该处可靠性偏低。PIM 同区复核的高响应面积约 13.5%，在手腕附近及人物右侧有额外响应，与 TruFor 的手腕响应相连；PIM 没有可靠性图，但它补出的位置与人物边界一致。局部按 Tampered；整图来源未测；局部 Tampered 使总体为 Fake。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Tampered\", \"suspicious_regions\": [{\"bbox\": [0, 466, 988, 1000], \"reason\": \"TruFor 主要响应在手腕且该处可靠性偏低；PIM 在手腕附近及人物右侧补出额外响应，人物边界与背景不连续。\", \"evidence\": [\"E-1526dd6165\", \"E-e2e3e80453\"]}], \"certainty\": \"Medium\", \"primary_evidence\": [\"E-1526dd6165\", \"E-e2e3e80453\"], \"report\": \"人物手腕有 TruFor 主要响应且该处可靠性偏低；PIM 在手腕附近及人物右侧补出额外响应，局部按篡改；局部 Tampered 使总体为 Fake。\", \"synthesis\": \"TruFor 的手腕热点可靠性偏低，不能单独确认；PIM 在手腕附近及人物右侧补出额外响应，并与人物边界一致，局部按 Tampered；整图来源未测，局部 Tampered 使总体为 Fake。\"}\n</verdict>",
      "target_verdict": {
        "verdict": "Fake",
        "local_manipulation": "Tampered",
        "suspicious_regions": [
          {
            "bbox": [
              0,
              466,
              988,
              1000
            ],
            "reason": "TruFor 主要响应在手腕且该处可靠性偏低；PIM 在手腕附近及人物右侧补出额外响应，人物边界与背景不连续。",
            "evidence": [
              "E-1526dd6165",
              "E-e2e3e80453"
            ]
          }
        ],
        "certainty": "Medium",
        "primary_evidence": [
          "E-1526dd6165",
          "E-e2e3e80453"
        ],
        "report": "人物手腕有 TruFor 主要响应且该处可靠性偏低；PIM 在手腕附近及人物右侧补出额外响应，局部按篡改；局部 Tampered 使总体为 Fake。",
        "synthesis": "TruFor 的手腕热点可靠性偏低，不能单独确认；PIM 在手腕附近及人物右侧补出额外响应，并与人物边界一致，局部按 Tampered；整图来源未测，局部 Tampered 使总体为 Fake。"
      },
      "before": [
        {
          "from": "user",
          "kind": "image",
          "text": "<image>\n请分析这张图像的真实性，并使用法证工具箱开展多轮质证。"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: [0, 466, 988, 1000]\nVisual Observation: 男子举着报纸，画面右侧是人物头部/肩部，下方右手捏住报纸边缘；人物轮廓和报纸/背景过渡偏硬。\nSuspected Anomalies: 人物整块可能是后贴内容；右手和人物头部/肩部都需要局部异常与可靠性核对。\nTool Target & Hypothesis: <call_trufor>[0, 466, 988, 1000]</call_trufor> —— 先测该区域的异常响应与可靠性。\n</planning>\n<call_trufor>[0, 466, 988, 1000]</call_trufor>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-1526dd6165\", \"expert\": \"trufor\", \"capability\": \"local_manipulation\", \"measurement\": \"manipulation_anomaly_score\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"manipulation_anomaly_score\", \"value\": 0.836078, \"range\": [0.0, 1.0], \"direction\": \"higher_is_local_manipulation\", \"direction_for_this_value\": \"above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"the local tool's fixed diagnostic threshold, not fitted as a probability\", \"raw_band\": {\"label\": \"高\", \"english\": \"high\", \"range\": [0.8, 1.0], \"note\": \"仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。\"}}, \"reading\": \"局部篡改检测分数 0.8361（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.\", \"map_coordinates\": {\"space\": \"original_image\", \"bbox_format\": \"[ymin, xmin, ymax, xmax]\", \"bbox_units\": \"normalized_0_1000\", \"note\": \"Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions.\"}, \"artifact_layout\": {\"original_crop\": {\"title\": \"Original image — same region\", \"low_colour\": null, \"high_colour\": null, \"low_label\": \"SAME CROP\", \"high_label\": \"ORIGINAL\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [0, 466, 988, 1000], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}, \"anomaly_map\": {\"title\": \"TruFor anomaly map — same region\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW response (blue)\", \"high_label\": \"HIGH response (red)\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [0, 466, 988, 1000], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}, \"confidence_map\": {\"title\": \"TruFor confidence map — same region\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW reliability (blue)\", \"high_label\": \"HIGH reliability (red)\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [0, 466, 988, 1000], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}}, \"candidate_regions\": [{\"candidate_id\": \"c1\", \"bbox_normalized_1000\": [621, 464, 1000, 753], \"sources\": [\"trufor\"], \"rank_score\": 0.169634, \"mean_response\": 0.885575, \"area_fraction\": 0.036692, \"high_response_pixels\": 3607, \"reliability\": 0.479314, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-1526dd6165\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [621, 464, 1000, 753], \"evidence_id\": \"E-1526dd6165\", \"mean_response\": 0.885575, \"area_fraction\": 0.036692, \"high_response_pixels\": 3607, \"reliability\": 0.479314, \"reliability_source\": \"trufor\"}}}], \"candidate_regions_note\": \"Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.\", \"visual_artifacts\": [\"traces/evidence/session_20261207_183358_60430_1/model_anomaly_map_E-1526dd6165.png\", \"traces/evidence/session_20261207_183358_60430_1/model_confidence_map_E-1526dd6165.png\"], \"artifact_meaning\": \"Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability.\"}",
          "evidence": {
            "evidence_id": "E-1526dd6165",
            "expert": "trufor",
            "capability": "local_manipulation",
            "measurement": "manipulation_anomaly_score",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "manipulation_anomaly_score",
              "value": 0.836078,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_local_manipulation",
              "direction_for_this_value": "above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "the local tool's fixed diagnostic threshold, not fitted as a probability",
              "raw_band": {
                "label": "高",
                "english": "high",
                "range": [
                  0.8,
                  1.0
                ],
                "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。"
              }
            },
            "reading": "局部篡改检测分数 0.8361（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.",
            "map_coordinates": {
              "space": "original_image",
              "bbox_format": "[ymin, xmin, ymax, xmax]",
              "bbox_units": "normalized_0_1000",
              "note": "Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions."
            },
            "artifact_layout": {
              "original_crop": {
                "title": "Original image — same region",
                "low_colour": null,
                "high_colour": null,
                "low_label": "SAME CROP",
                "high_label": "ORIGINAL",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  0,
                  466,
                  988,
                  1000
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              },
              "anomaly_map": {
                "title": "TruFor anomaly map — same region",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW response (blue)",
                "high_label": "HIGH response (red)",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  0,
                  466,
                  988,
                  1000
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              },
              "confidence_map": {
                "title": "TruFor confidence map — same region",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW reliability (blue)",
                "high_label": "HIGH reliability (red)",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  0,
                  466,
                  988,
                  1000
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              }
            },
            "candidate_regions": [
              {
                "candidate_id": "c1",
                "bbox_normalized_1000": [
                  621,
                  464,
                  1000,
                  753
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.169634,
                "mean_response": 0.885575,
                "area_fraction": 0.036692,
                "high_response_pixels": 3607,
                "reliability": 0.479314,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-1526dd6165",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      621,
                      464,
                      1000,
                      753
                    ],
                    "evidence_id": "E-1526dd6165",
                    "mean_response": 0.885575,
                    "area_fraction": 0.036692,
                    "high_response_pixels": 3607,
                    "reliability": 0.479314,
                    "reliability_source": "trufor"
                  }
                }
              }
            ],
            "candidate_regions_note": "Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.",
            "visual_artifacts": [
              "traces/evidence/session_20261207_183358_60430_1/model_anomaly_map_E-1526dd6165.png",
              "traces/evidence/session_20261207_183358_60430_1/model_confidence_map_E-1526dd6165.png"
            ],
            "artifact_meaning": "Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability."
          },
          "tool": "trufor"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - trufor（E-1526dd6165）：manipulation_anomaly_score=0.836078（该值的方向：above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：尚未测量\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-1526dd6165）\n  - pim：尚未测量\n尚可调用（尚未尝试）：probe、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [621, 464, 1000, 753]，来源 trufor，平均响应 0.886，同区可靠性 0.479，高响应面积 3.7%）。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: [0, 466, 988, 1000]\nVisual Observation: TruFor 的主要响应在右手/手腕；该处是本次最具体的局部热点，但同区可靠性偏低，不能只凭分数确认编辑。\nSuspected Anomalies: 需要 PIM 核实这一处热点本身的证据质量，而不是要求热图覆盖手掌、报纸或前臂的全部区域。\nTool Target & Hypothesis: <call_pim></call_pim> —— 复核手腕热点的响应质量；PIM 只返回热图。\n</planning>\n<call_pim></call_pim>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-e2e3e80453\", \"expert\": \"pim\", \"capability\": \"local_manipulation\", \"measurement\": \"pim_local_anomaly\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"pim_local_anomaly\", \"value\": null, \"range\": [0.0, 1.0], \"direction\": \"higher_is_local_manipulation\", \"direction_for_this_value\": \"no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"the local tool's fixed diagnostic threshold, not fitted as a probability\", \"raw_band\": null}, \"reading\": \"PIM 局部异常热图：高响应面积 0.1345，峰值 0.9961；该工具没有图级分数。 This local capability returns a local anomaly heatmap and high-response region ONLY; it has NO image-level score and NO confidence map. A bright region is a local candidate, not proof; check it against the original content. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.\", \"map_coordinates\": {\"space\": \"original_image\", \"bbox_format\": \"[ymin, xmin, ymax, xmax]\", \"bbox_units\": \"normalized_0_1000\", \"note\": \"Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions.\"}, \"artifact_layout\": {\"original_crop\": {\"title\": \"Original image — high-response crop\", \"low_colour\": null, \"high_colour\": null, \"low_label\": \"SAME CROP\", \"high_label\": \"ORIGINAL\", \"content_area\": \"high-response inspection crop\", \"inspection_region_source\": \"anomaly_region\", \"region_normalized_1000\": [125, 435, 1000, 1000], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe.\"}, \"anomaly_map\": {\"title\": \"PIM anomaly map — high-response crop\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW response (blue)\", \"high_label\": \"HIGH response (red)\", \"content_area\": \"high-response inspection crop\", \"inspection_region_source\": \"anomaly_region\", \"region_normalized_1000\": [125, 435, 1000, 1000], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe.\"}}, \"candidate_regions\": [{\"candidate_id\": \"c1\", \"bbox_normalized_1000\": [617, 461, 1000, 1000], \"sources\": [\"pim\", \"trufor\"], \"rank_score\": 0.314315, \"mean_response\": 0.917098, \"area_fraction\": 0.120209, \"high_response_pixels\": 11817, \"reliability\": 0.750975, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-1526dd6165\", \"panels\": \"anomaly + confidence maps\"}, {\"expert\": \"pim\", \"evidence_id\": \"E-e2e3e80453\", \"panels\": \"PIM anomaly map\"}], \"merged_from\": [\"pim\", \"trufor\"], \"merge_iou\": 0.28239, \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [621, 464, 1000, 753], \"evidence_id\": \"E-1526dd6165\", \"mean_response\": 0.885575, \"area_fraction\": 0.036692, \"high_response_pixels\": 3607, \"reliability\": 0.479314, \"reliability_source\": \"trufor\"}, \"pim\": {\"bbox_normalized_1000\": [617, 461, 1000, 1000], \"evidence_id\": \"E-e2e3e80453\", \"mean_response\": 0.917098, \"area_fraction\": 0.117462, \"high_response_pixels\": 11547, \"reliability\": null, \"reliability_source\": null}}, \"overlap\": {\"bbox_normalized_1000\": [621, 464, 1000, 753], \"area_fraction\": 0.033946, \"high_response_pixels\": 3337, \"mask_iou\": 0.28239, \"overlap_fraction_of_trufor\": 0.925146, \"overlap_fraction_of_pim\": 0.288993, \"trufor_reliability_mean\": 0.488534, \"trufor_reliability_source\": \"trufor\"}}, {\"candidate_id\": \"c2\", \"bbox_normalized_1000\": [164, 521, 473, 609], \"sources\": [\"pim\"], \"rank_score\": 0.086055, \"mean_response\": 0.661432, \"area_fraction\": 0.016927, \"high_response_pixels\": 1664, \"aligned_evidence\": [{\"expert\": \"pim\", \"evidence_id\": \"E-e2e3e80453\", \"panels\": \"PIM anomaly map\"}], \"per_source\": {\"pim\": {\"bbox_normalized_1000\": [164, 521, 473, 609], \"evidence_id\": \"E-e2e3e80453\", \"mean_response\": 0.661432, \"area_fraction\": 0.016927, \"high_response_pixels\": 1664, \"reliability\": null, \"reliability_source\": null}}}, {\"candidate_id\": \"c3\", \"bbox_normalized_1000\": [758, 487, 773, 497], \"sources\": [\"pim\"], \"rank_score\": 0.004567, \"mean_response\": 0.541176, \"area_fraction\": 7.1e-05, \"high_response_pixels\": 7, \"aligned_evidence\": [{\"expert\": \"pim\", \"evidence_id\": \"E-e2e3e80453\", \"panels\": \"PIM anomaly map\"}], \"per_source\": {\"pim\": {\"bbox_normalized_1000\": [758, 487, 773, 497], \"evidence_id\": \"E-e2e3e80453\", \"mean_response\": 0.541176, \"area_fraction\": 7.1e-05, \"high_response_pixels\": 7, \"reliability\": null, \"reliability_source\": null}}}], \"candidate_regions_note\": \"Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.\", \"visual_artifacts\": [\"traces/evidence/session_20261207_183358_60430_1/model_anomaly_map_E-e2e3e80453.png\"], \"artifact_meaning\": \"Attached order: original crop, anomaly-map crop. This tool returns NO confidence map and NO image-level score; the two panels show the SAME original-image region at the same content size. If the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a second measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. For the SAME region, say what is visible in the original, what the anomaly response is there, and how that combination supports or limits the local conclusion. A bright anomaly is a candidate, not proof; do not assert a specific edit process from it. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The map is not a whole-image generation score.\"}",
          "evidence": {
            "evidence_id": "E-e2e3e80453",
            "expert": "pim",
            "capability": "local_manipulation",
            "measurement": "pim_local_anomaly",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "pim_local_anomaly",
              "value": null,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_local_manipulation",
              "direction_for_this_value": "no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "the local tool's fixed diagnostic threshold, not fitted as a probability",
              "raw_band": null
            },
            "reading": "PIM 局部异常热图：高响应面积 0.1345，峰值 0.9961；该工具没有图级分数。 This local capability returns a local anomaly heatmap and high-response region ONLY; it has NO image-level score and NO confidence map. A bright region is a local candidate, not proof; check it against the original content. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.",
            "map_coordinates": {
              "space": "original_image",
              "bbox_format": "[ymin, xmin, ymax, xmax]",
              "bbox_units": "normalized_0_1000",
              "note": "Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions."
            },
            "artifact_layout": {
              "original_crop": {
                "title": "Original image — high-response crop",
                "low_colour": null,
                "high_colour": null,
                "low_label": "SAME CROP",
                "high_label": "ORIGINAL",
                "content_area": "high-response inspection crop",
                "inspection_region_source": "anomaly_region",
                "region_normalized_1000": [
                  125,
                  435,
                  1000,
                  1000
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe."
              },
              "anomaly_map": {
                "title": "PIM anomaly map — high-response crop",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW response (blue)",
                "high_label": "HIGH response (red)",
                "content_area": "high-response inspection crop",
                "inspection_region_source": "anomaly_region",
                "region_normalized_1000": [
                  125,
                  435,
                  1000,
                  1000
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe."
              }
            },
            "candidate_regions": [
              {
                "candidate_id": "c1",
                "bbox_normalized_1000": [
                  617,
                  461,
                  1000,
                  1000
                ],
                "sources": [
                  "pim",
                  "trufor"
                ],
                "rank_score": 0.314315,
                "mean_response": 0.917098,
                "area_fraction": 0.120209,
                "high_response_pixels": 11817,
                "reliability": 0.750975,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-1526dd6165",
                    "panels": "anomaly + confidence maps"
                  },
                  {
                    "expert": "pim",
                    "evidence_id": "E-e2e3e80453",
                    "panels": "PIM anomaly map"
                  }
                ],
                "merged_from": [
                  "pim",
                  "trufor"
                ],
                "merge_iou": 0.28239,
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      621,
                      464,
                      1000,
                      753
                    ],
                    "evidence_id": "E-1526dd6165",
                    "mean_response": 0.885575,
                    "area_fraction": 0.036692,
                    "high_response_pixels": 3607,
                    "reliability": 0.479314,
                    "reliability_source": "trufor"
                  },
                  "pim": {
                    "bbox_normalized_1000": [
                      617,
                      461,
                      1000,
                      1000
                    ],
                    "evidence_id": "E-e2e3e80453",
                    "mean_response": 0.917098,
                    "area_fraction": 0.117462,
                    "high_response_pixels": 11547,
                    "reliability": null,
                    "reliability_source": null
                  }
                },
                "overlap": {
                  "bbox_normalized_1000": [
                    621,
                    464,
                    1000,
                    753
                  ],
                  "area_fraction": 0.033946,
                  "high_response_pixels": 3337,
                  "mask_iou": 0.28239,
                  "overlap_fraction_of_trufor": 0.925146,
                  "overlap_fraction_of_pim": 0.288993,
                  "trufor_reliability_mean": 0.488534,
                  "trufor_reliability_source": "trufor"
                }
              },
              {
                "candidate_id": "c2",
                "bbox_normalized_1000": [
                  164,
                  521,
                  473,
                  609
                ],
                "sources": [
                  "pim"
                ],
                "rank_score": 0.086055,
                "mean_response": 0.661432,
                "area_fraction": 0.016927,
                "high_response_pixels": 1664,
                "aligned_evidence": [
                  {
                    "expert": "pim",
                    "evidence_id": "E-e2e3e80453",
                    "panels": "PIM anomaly map"
                  }
                ],
                "per_source": {
                  "pim": {
                    "bbox_normalized_1000": [
                      164,
                      521,
                      473,
                      609
                    ],
                    "evidence_id": "E-e2e3e80453",
                    "mean_response": 0.661432,
                    "area_fraction": 0.016927,
                    "high_response_pixels": 1664,
                    "reliability": null,
                    "reliability_source": null
                  }
                }
              },
              {
                "candidate_id": "c3",
                "bbox_normalized_1000": [
                  758,
                  487,
                  773,
                  497
                ],
                "sources": [
                  "pim"
                ],
                "rank_score": 0.004567,
                "mean_response": 0.541176,
                "area_fraction": 7.1e-05,
                "high_response_pixels": 7,
                "aligned_evidence": [
                  {
                    "expert": "pim",
                    "evidence_id": "E-e2e3e80453",
                    "panels": "PIM anomaly map"
                  }
                ],
                "per_source": {
                  "pim": {
                    "bbox_normalized_1000": [
                      758,
                      487,
                      773,
                      497
                    ],
                    "evidence_id": "E-e2e3e80453",
                    "mean_response": 0.541176,
                    "area_fraction": 7.1e-05,
                    "high_response_pixels": 7,
                    "reliability": null,
                    "reliability_source": null
                  }
                }
              }
            ],
            "candidate_regions_note": "Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.",
            "visual_artifacts": [
              "traces/evidence/session_20261207_183358_60430_1/model_anomaly_map_E-e2e3e80453.png"
            ],
            "artifact_meaning": "Attached order: original crop, anomaly-map crop. This tool returns NO confidence map and NO image-level score; the two panels show the SAME original-image region at the same content size. If the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a second measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. For the SAME region, say what is visible in the original, what the anomaly response is there, and how that combination supports or limits the local conclusion. A bright anomaly is a candidate, not proof; do not assert a specific edit process from it. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The map is not a whole-image generation score."
          },
          "tool": "pim"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - trufor（E-1526dd6165）：manipulation_anomaly_score=0.836078（该值的方向：above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment）\n  - pim（E-e2e3e80453）：pim_local_anomaly=None（该值的方向：no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：尚未测量\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-1526dd6165）\n  - pim：已测量（E-e2e3e80453）\n尚可调用（尚未尝试）：probe。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 深判局部证据提示：本次 `pim` 返回主要候选 c1（bbox [617, 461, 1000, 1000]，来源 pim、trufor，平均响应 0.917，同区可靠性 0.751，高响应面积 12.0%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]"
        }
      ],
      "image_path": "dataset/AutoSplice_q95/Forged_JPEG100/60430_1.jpg",
      "source_image": "dataset/AutoSplice/Forged_JPEG100/60430_1.jpg",
      "source_trace": "sft_data/deep_sft_v2_20261207/traces/forensic_sft_session_20261207_183358_60430_1.json",
      "evidence_summary": {
        "trufor": {
          "score": 0.836078,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": 0.9987573623657227,
          "peak_normalized_1000": [
            792,
            608
          ],
          "high_response_fraction": 0.036692301432291664,
          "confidence_mean": 0.9106853332389923,
          "low_confidence_fraction": 0.0184326171875
        },
        "pim": {
          "score": null,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": 0.9960784316062927,
          "peak_normalized_1000": [
            753,
            543
          ],
          "high_response_fraction": 0.134521484375,
          "confidence_mean": null,
          "low_confidence_fraction": null
        }
      },
      "assets": {
        "original": "assets/autosplice__60430__1__q95/original.jpg",
        "mask": "assets/autosplice__60430__1__q95/mask.png",
        "mask_status": "available",
        "tools": {
          "trufor": {
            "anomaly": "assets/autosplice__60430__1__q95/trufor_anomaly.png",
            "confidence": "assets/autosplice__60430__1__q95/trufor_confidence.png",
            "region": null
          },
          "pim": {
            "anomaly": "assets/autosplice__60430__1__q95/pim_anomaly.png",
            "confidence": null,
            "region": null
          }
        },
        "offline_trufor": null,
        "trace": "traces/autosplice__60430__1__q95.json",
        "missing": []
      },
      "offline": {
        "post_target": [],
        "final_verdict": {
          "verdict": "Fake",
          "verdict_status": "model_concluded",
          "certainty": "Medium",
          "verdict_schema": "certainty_v1",
          "request_mode": "deep",
          "local_followup_hints": [
            {
              "after_expert": "trufor_expert",
              "other_tools": [
                "pim"
              ]
            }
          ],
          "deep_local_evidence_hints": [
            {
              "note": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [621, 464, 1000, 753]，来源 trufor，平均响应 0.886，同区可靠性 0.479，高响应面积 3.7%）。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]",
              "source": "trufor_expert",
              "tool": "trufor",
              "candidate_id": "c1",
              "bbox_normalized_1000": [
                621,
                464,
                1000,
                753
              ],
              "sources": [
                "trufor"
              ],
              "mean_response": 0.885575,
              "reliability": 0.479314,
              "area_fraction": 0.036692,
              "other_candidates": 0,
              "followup_candidates": [],
              "followup_candidate_ids": []
            },
            {
              "note": "[System: 深判局部证据提示：本次 `pim` 返回主要候选 c1（bbox [617, 461, 1000, 1000]，来源 pim、trufor，平均响应 0.917，同区可靠性 0.751，高响应面积 12.0%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]",
              "source": "pim_expert",
              "tool": "pim",
              "candidate_id": "c1",
              "bbox_normalized_1000": [
                617,
                461,
                1000,
                1000
              ],
              "sources": [
                "pim",
                "trufor"
              ],
              "mean_response": 0.917098,
              "reliability": 0.750975,
              "area_fraction": 0.120209,
              "other_candidates": 2,
              "followup_candidates": [],
              "followup_candidate_ids": []
            }
          ],
          "tool_status": {
            "measured": [
              {
                "tool": "trufor",
                "source": "trufor_expert",
                "evidence_id": "E-1526dd6165"
              },
              {
                "tool": "pim",
                "source": "pim_expert",
                "evidence_id": "E-e2e3e80453"
              }
            ],
            "failed": [],
            "not_called": [
              {
                "tool": "probe",
                "source": "probe_dino_expert"
              }
            ],
            "text": "工具状态：已测量 trufor(E-1526dd6165)、pim(E-e2e3e80453)；失败 无；未调用 probe。"
          },
          "report": "工具状态：已测量 trufor(E-1526dd6165)、pim(E-e2e3e80453)；失败 无；未调用 probe。 人物手腕有 TruFor 主要响应且该处可靠性偏低；PIM 在手腕附近及人物右侧补出额外响应，局部按篡改；局部 Tampered 使总体为 Fake。",
          "synthesis": "TruFor 的手腕热点可靠性偏低，不能单独确认；PIM 在手腕附近及人物右侧补出额外响应，并与人物边界一致，局部按 Tampered；整图来源未测，局部 Tampered 使总体为 Fake。",
          "local_manipulation": "Tampered",
          "suspicious_regions": [
            {
              "bbox": [
                0,
                466,
                988,
                1000
              ],
              "scope": "local_candidate",
              "reason": "TruFor 主要响应在手腕且该处可靠性偏低；PIM 在手腕附近及人物右侧补出额外响应，人物边界与背景不连续。",
              "evidence": [
                "E-1526dd6165",
                "E-e2e3e80453"
              ]
            }
          ],
          "primary_evidence": [
            "E-1526dd6165",
            "E-e2e3e80453"
          ],
          "policy_reason": "model_concluded",
          "policy_reasons": [
            "model_concluded"
          ],
          "model_candidate": "Fake",
          "evidence_check": {
            "status": "pass",
            "findings": [],
            "candidates": [],
            "same_region_check": {
              "status": "pass",
              "findings": []
            },
            "entry": "candidate",
            "caveat": "未命中不等于已证明忠实：检查只覆盖已定义的模式"
          },
          "coverage_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "certainty_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "synthesis_check": {
            "status": "pass",
            "feedback": null,
            "original_output": null,
            "remaining_missing": false
          },
          "conclusion": {
            "source": "candidate",
            "calls": [],
            "calls_executed": true,
            "verdict_parse": "ok"
          },
          "whole_image_generation": "Fake",
          "output_schema": "deep_overall_truth_v1",
          "whole_image_generation_semantics": "overall_truth"
        },
        "note": "v2 轨迹；目标轮之后的补测无。"
      },
      "missing": [],
      "controlled_watermark": false
    },
    {
      "sample_id": "autosplice__40745__1__q95",
      "class": "watermark_content_contrast",
      "class_label": "水印 vs 内容编辑",
      "dataset": "AutoSplice",
      "source_id": "40745",
      "truth": {
        "overall": "Fake",
        "source_whole": "Real",
        "local": "Tampered"
      },
      "controller_whole": "Fake",
      "target_action": "verdict",
      "target_kind": "final",
      "target_provenance": "rewrite",
      "change_type": "rewrite",
      "reason": "Keep the whole sign group; PIM is the primary localisation, TruFor only the round-arrow reference. Final box [91,141,821,961].",
      "target_text": "<reasoning>\nPROBE 的原始分数为 0.998777，位于 [0.8,1] 高档，大幅增强整图 AI 生成嫌疑；但本案的局部 Tampered 不依赖 PROBE 推断。TruFor 的局部分数为 0.864676，高响应只落在圆形箭头牌，作为该牌附近的参考；它不能单独覆盖整组路牌。PIM 同区复核的高响应面积约 38.9%、峰值约 0.996，覆盖整块标志组（圆形箭头牌、菱形牌和空白横牌），是本例的主要定位依据；原图牌组与天空、立柱的边界和空白横牌的形状与 PIM 热区对得上。局部 Tampered 只确认整组路牌区域，空白横牌的具体编辑方式仍未确认；总体因局部篡改判 Fake，certainty Medium。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Tampered\", \"suspicious_regions\": [{\"bbox\": [91, 141, 821, 961], \"reason\": \"PIM 高响应覆盖整组路牌（面积约 38.9%，峰值约 0.996），牌组与天空/立柱边界、空白横牌形状与热区对齐；TruFor 仅在圆形箭头牌附近提供参考。\", \"evidence\": [\"E-0952cd6326\", \"E-59e1a3ec92\"]}], \"certainty\": \"Medium\", \"primary_evidence\": [\"E-0952cd6326\", \"E-59e1a3ec92\", \"E-aae126d96e\"], \"report\": \"PIM 覆盖整组路牌，是主要定位依据；TruFor 只在圆形箭头牌附近提供参考；局部 Tampered，总体 Fake。\", \"synthesis\": \"PIM 的广域高响应覆盖圆形箭头牌、菱形牌和空白横牌，牌组边界与热区对齐，是主要定位依据；TruFor 仅在箭头牌附近提供参考。局部 Tampered 只确认整组路牌，空白横牌的具体编辑方式仍不确定；总体因局部篡改判 Fake。\"}\n</verdict>",
      "target_verdict": {
        "verdict": "Fake",
        "local_manipulation": "Tampered",
        "suspicious_regions": [
          {
            "bbox": [
              91,
              141,
              821,
              961
            ],
            "reason": "PIM 高响应覆盖整组路牌（面积约 38.9%，峰值约 0.996），牌组与天空/立柱边界、空白横牌形状与热区对齐；TruFor 仅在圆形箭头牌附近提供参考。",
            "evidence": [
              "E-0952cd6326",
              "E-59e1a3ec92"
            ]
          }
        ],
        "certainty": "Medium",
        "primary_evidence": [
          "E-0952cd6326",
          "E-59e1a3ec92",
          "E-aae126d96e"
        ],
        "report": "PIM 覆盖整组路牌，是主要定位依据；TruFor 只在圆形箭头牌附近提供参考；局部 Tampered，总体 Fake。",
        "synthesis": "PIM 的广域高响应覆盖圆形箭头牌、菱形牌和空白横牌，牌组边界与热区对齐，是主要定位依据；TruFor 仅在箭头牌附近提供参考。局部 Tampered 只确认整组路牌，空白横牌的具体编辑方式仍不确定；总体因局部篡改判 Fake。"
      },
      "before": [
        {
          "from": "user",
          "kind": "image",
          "text": "<image>\n请分析这张图像的真实性，并使用法证工具箱开展多轮质证。"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: [40, 40, 300, 235]\nVisual Observation: 画面右侧立着一组路侧标志：上方黄色菱形牌、下方圆形箭头牌和一块空白横牌；牌面与天空、立柱的边界较硬，空白横牌尤其像后贴上去的。\nSuspected Anomalies: 标志牌整体可能有局部替换，但先测整图来源，再核对牌面区域的异常与可靠性。\nTool Target & Hypothesis: <call_probe></call_probe> —— 整图来源尚未测量；先判断这张路侧标志照片是否为 AI 生成。\n</planning>\n<call_probe></call_probe>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-aae126d96e\", \"expert\": \"probe\", \"capability\": \"whole_image_origin\", \"measurement\": \"aigi_discriminator_score\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"aigi_discriminator_score\", \"value\": 0.998777, \"range\": [0.0, 1.0], \"direction\": \"higher_is_fake\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"外部默认\", \"raw_band\": {\"label\": \"高\", \"english\": \"high\", \"range\": [0.8, 1.0], \"note\": \"仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。 原始分数 [0.8,1]：大幅增强整图 AI 生成嫌疑；可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；降权需可核对的全局反证或本案工具适用性问题。\"}, \"direction_for_this_value\": \"greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic\", \"measured_performance\": {\"validation\": \"C group independent validation\", \"auroc\": 0.986, \"note\": \"已在本项目验证数据上测得；是历史性能，不保证当前图像或目标数据上的表现。\"}}, \"reading\": \"AI 生成类预测概率 0.9988（外部判别器的原始输出，未经本地校准）。输入预处理：336×374 → pad to ≥336 → 2 个 336² 滑窗 → 逐窗 logit 均值 → sigmoid。 Raw scores at or above the 0.5 threshold strengthen whole-image AI-generation suspicion; the upper bands can support overall Fake. A high-band score is not an automatic Fake verdict and not automatic High certainty; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. PROBE returns the model’s predicted probability for the AI-generated/fake class (official classification threshold 0.5; raw score and threshold are preserved). It is an image-level classifier output, NOT calibrated on this project’s target data: it is the detector's own uncalibrated output, never a calibrated probability of Real or Fake. Read the five raw_band bins: lower bins weaken whole-image AI-generation suspicion; the middle bin is near the discriminant threshold and is only a weak directional signal that cannot by itself support overall Fake; upper bins strengthen it. A sufficiently strong score can support overall Fake, but entering the high band is not an automatic Fake verdict and not automatic High certainty. Lower bins weaken suspicion but do not by themselves establish overall Real, and do not exclude local editing. Never report a low PROBE score as Real evidence. Natural appearance, a low local score, or an unmeasured local question does not cancel a strong global score; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. It is not a separate “whole image AI-generated” field and must not be copied into whole_image_generation; it locates nothing and does not decide local manipulation. One measurement is not a cross-expert comparison.\"}",
          "evidence": {
            "evidence_id": "E-aae126d96e",
            "expert": "probe",
            "capability": "whole_image_origin",
            "measurement": "aigi_discriminator_score",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "aigi_discriminator_score",
              "value": 0.998777,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_fake",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "外部默认",
              "raw_band": {
                "label": "高",
                "english": "high",
                "range": [
                  0.8,
                  1.0
                ],
                "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。 原始分数 [0.8,1]：大幅增强整图 AI 生成嫌疑；可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；降权需可核对的全局反证或本案工具适用性问题。"
              },
              "direction_for_this_value": "greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic",
              "measured_performance": {
                "validation": "C group independent validation",
                "auroc": 0.986,
                "note": "已在本项目验证数据上测得；是历史性能，不保证当前图像或目标数据上的表现。"
              }
            },
            "reading": "AI 生成类预测概率 0.9988（外部判别器的原始输出，未经本地校准）。输入预处理：336×374 → pad to ≥336 → 2 个 336² 滑窗 → 逐窗 logit 均值 → sigmoid。 Raw scores at or above the 0.5 threshold strengthen whole-image AI-generation suspicion; the upper bands can support overall Fake. A high-band score is not an automatic Fake verdict and not automatic High certainty; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. PROBE returns the model’s predicted probability for the AI-generated/fake class (official classification threshold 0.5; raw score and threshold are preserved). It is an image-level classifier output, NOT calibrated on this project’s target data: it is the detector's own uncalibrated output, never a calibrated probability of Real or Fake. Read the five raw_band bins: lower bins weaken whole-image AI-generation suspicion; the middle bin is near the discriminant threshold and is only a weak directional signal that cannot by itself support overall Fake; upper bins strengthen it. A sufficiently strong score can support overall Fake, but entering the high band is not an automatic Fake verdict and not automatic High certainty. Lower bins weaken suspicion but do not by themselves establish overall Real, and do not exclude local editing. Never report a low PROBE score as Real evidence. Natural appearance, a low local score, or an unmeasured local question does not cancel a strong global score; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. It is not a separate “whole image AI-generated” field and must not be copied into whole_image_generation; it locates nothing and does not decide local manipulation. One measurement is not a cross-expert comparison."
          },
          "tool": "probe"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - probe（E-aae126d96e）：aigi_discriminator_score=0.998777（该值的方向：greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：已测量（E-aae126d96e）\n- 局部编辑与定位（local_manipulation）\n  - trufor：尚未测量\n  - pim：尚未测量\n尚可调用（尚未尝试）：trufor、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: [40, 40, 300, 235]\nVisual Observation: 黄色菱形牌、箭头牌和空白横牌构成一个完整标志组；牌面文字/图案清晰，但牌组与天空、立柱的接触边界不自然，空白牌边缘尤其硬。\nSuspected Anomalies: 需要 TruFor 检查牌组区域的高响应；如果高响应只覆盖箭头而漏掉空白牌，就不能把整块牌组的编辑当成已确认。\nTool Target & Hypothesis: <call_trufor>[40, 40, 300, 235]</call_trufor> —— 核对牌组区域的高响应和可靠性。\n</planning>\n<call_trufor>[40, 40, 300, 235]</call_trufor>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-59e1a3ec92\", \"expert\": \"trufor\", \"capability\": \"local_manipulation\", \"measurement\": \"manipulation_anomaly_score\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"manipulation_anomaly_score\", \"value\": 0.864676, \"range\": [0.0, 1.0], \"direction\": \"higher_is_local_manipulation\", \"direction_for_this_value\": \"above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"the local tool's fixed diagnostic threshold, not fitted as a probability\", \"raw_band\": {\"label\": \"高\", \"english\": \"high\", \"range\": [0.8, 1.0], \"note\": \"仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。\"}}, \"reading\": \"局部篡改检测分数 0.8647（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.\", \"map_coordinates\": {\"space\": \"original_image\", \"bbox_format\": \"[ymin, xmin, ymax, xmax]\", \"bbox_units\": \"normalized_0_1000\", \"note\": \"Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions.\"}, \"artifact_layout\": {\"original_crop\": {\"title\": \"Original image — same region\", \"low_colour\": null, \"high_colour\": null, \"low_label\": \"SAME CROP\", \"high_label\": \"ORIGINAL\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [40, 40, 300, 235], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}, \"anomaly_map\": {\"title\": \"TruFor anomaly map — same region\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW response (blue)\", \"high_label\": \"HIGH response (red)\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [40, 40, 300, 235], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}, \"confidence_map\": {\"title\": \"TruFor confidence map — same region\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW reliability (blue)\", \"high_label\": \"HIGH reliability (red)\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [40, 40, 300, 235], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}}, \"candidate_regions\": [{\"candidate_id\": \"c1\", \"bbox_normalized_1000\": [444, 355, 591, 629], \"sources\": [\"trufor\"], \"rank_score\": 0.154144, \"mean_response\": 0.857475, \"area_fraction\": 0.032315, \"high_response_pixels\": 3094, \"reliability\": 0.541866, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-59e1a3ec92\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [444, 355, 591, 629], \"evidence_id\": \"E-59e1a3ec92\", \"mean_response\": 0.857475, \"area_fraction\": 0.032315, \"high_response_pixels\": 3094, \"reliability\": 0.541866, \"reliability_source\": \"trufor\"}}}], \"candidate_regions_note\": \"Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.\", \"visual_artifacts\": [\"traces/evidence/session_20261207_183407_40745_1/model_anomaly_map_E-59e1a3ec92.png\", \"traces/evidence/session_20261207_183407_40745_1/model_confidence_map_E-59e1a3ec92.png\"], \"artifact_meaning\": \"Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability.\"}",
          "evidence": {
            "evidence_id": "E-59e1a3ec92",
            "expert": "trufor",
            "capability": "local_manipulation",
            "measurement": "manipulation_anomaly_score",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "manipulation_anomaly_score",
              "value": 0.864676,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_local_manipulation",
              "direction_for_this_value": "above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "the local tool's fixed diagnostic threshold, not fitted as a probability",
              "raw_band": {
                "label": "高",
                "english": "high",
                "range": [
                  0.8,
                  1.0
                ],
                "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。"
              }
            },
            "reading": "局部篡改检测分数 0.8647（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.",
            "map_coordinates": {
              "space": "original_image",
              "bbox_format": "[ymin, xmin, ymax, xmax]",
              "bbox_units": "normalized_0_1000",
              "note": "Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions."
            },
            "artifact_layout": {
              "original_crop": {
                "title": "Original image — same region",
                "low_colour": null,
                "high_colour": null,
                "low_label": "SAME CROP",
                "high_label": "ORIGINAL",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  40,
                  40,
                  300,
                  235
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              },
              "anomaly_map": {
                "title": "TruFor anomaly map — same region",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW response (blue)",
                "high_label": "HIGH response (red)",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  40,
                  40,
                  300,
                  235
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              },
              "confidence_map": {
                "title": "TruFor confidence map — same region",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW reliability (blue)",
                "high_label": "HIGH reliability (red)",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  40,
                  40,
                  300,
                  235
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              }
            },
            "candidate_regions": [
              {
                "candidate_id": "c1",
                "bbox_normalized_1000": [
                  444,
                  355,
                  591,
                  629
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.154144,
                "mean_response": 0.857475,
                "area_fraction": 0.032315,
                "high_response_pixels": 3094,
                "reliability": 0.541866,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-59e1a3ec92",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      444,
                      355,
                      591,
                      629
                    ],
                    "evidence_id": "E-59e1a3ec92",
                    "mean_response": 0.857475,
                    "area_fraction": 0.032315,
                    "high_response_pixels": 3094,
                    "reliability": 0.541866,
                    "reliability_source": "trufor"
                  }
                }
              }
            ],
            "candidate_regions_note": "Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.",
            "visual_artifacts": [
              "traces/evidence/session_20261207_183407_40745_1/model_anomaly_map_E-59e1a3ec92.png",
              "traces/evidence/session_20261207_183407_40745_1/model_confidence_map_E-59e1a3ec92.png"
            ],
            "artifact_meaning": "Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability."
          },
          "tool": "trufor"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - probe（E-aae126d96e）：aigi_discriminator_score=0.998777（该值的方向：greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic）\n  - trufor（E-59e1a3ec92）：manipulation_anomaly_score=0.864676（该值的方向：above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：已测量（E-aae126d96e）\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-59e1a3ec92）\n  - pim：尚未测量\n尚可调用（尚未尝试）：pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [444, 355, 591, 629]，来源 trufor，平均响应 0.857，同区可靠性 0.542，高响应面积 3.2%）。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: [40, 40, 300, 235]\nVisual Observation: TruFor 的高响应集中在圆形箭头牌，空白横牌和菱形牌大部分没有高响应；可靠性图在箭头处较高，但这次覆盖不足。\nSuspected Anomalies: 同一牌组里，TruFor 只测到箭头，不能覆盖空白牌/菱形牌的疑点；需要 PIM 补一张同区域热图。\nTool Target & Hypothesis: <call_pim></call_pim> —— 同一牌组区域覆盖不足，调用 PIM 复核；PIM 只返回热图，没有可靠性图。\n</planning>\n<call_pim></call_pim>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-0952cd6326\", \"expert\": \"pim\", \"capability\": \"local_manipulation\", \"measurement\": \"pim_local_anomaly\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"pim_local_anomaly\", \"value\": null, \"range\": [0.0, 1.0], \"direction\": \"higher_is_local_manipulation\", \"direction_for_this_value\": \"no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"the local tool's fixed diagnostic threshold, not fitted as a probability\", \"raw_band\": null}, \"reading\": \"PIM 局部异常热图：高响应面积 0.3889，峰值 0.9961；该工具没有图级分数。 This local capability returns a local anomaly heatmap and high-response region ONLY; it has NO image-level score and NO confidence map. A bright region is a local candidate, not proof; check it against the original content. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.\", \"map_coordinates\": {\"space\": \"original_image\", \"bbox_format\": \"[ymin, xmin, ymax, xmax]\", \"bbox_units\": \"normalized_0_1000\", \"note\": \"Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions.\"}, \"artifact_layout\": {\"original_crop\": {\"title\": \"Original image — high-response crop\", \"low_colour\": null, \"high_colour\": null, \"low_label\": \"SAME CROP\", \"high_label\": \"ORIGINAL\", \"content_area\": \"high-response inspection crop\", \"inspection_region_source\": \"anomaly_region\", \"region_normalized_1000\": [91, 141, 821, 961], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe.\"}, \"anomaly_map\": {\"title\": \"PIM anomaly map — high-response crop\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW response (blue)\", \"high_label\": \"HIGH response (red)\", \"content_area\": \"high-response inspection crop\", \"inspection_region_source\": \"anomaly_region\", \"region_normalized_1000\": [91, 141, 821, 961], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe.\"}}, \"candidate_regions\": [{\"candidate_id\": \"c2\", \"bbox_normalized_1000\": [139, 180, 794, 922], \"sources\": [\"pim\"], \"rank_score\": 0.590484, \"mean_response\": 0.947477, \"area_fraction\": 0.3884, \"high_response_pixels\": 37187, \"aligned_evidence\": [{\"expert\": \"pim\", \"evidence_id\": \"E-0952cd6326\", \"panels\": \"PIM anomaly map\"}], \"per_source\": {\"pim\": {\"bbox_normalized_1000\": [139, 180, 794, 922], \"evidence_id\": \"E-0952cd6326\", \"mean_response\": 0.947477, \"area_fraction\": 0.3884, \"high_response_pixels\": 37187, \"reliability\": null, \"reliability_source\": null}}}, {\"candidate_id\": \"c1\", \"bbox_normalized_1000\": [444, 355, 591, 629], \"sources\": [\"trufor\"], \"rank_score\": 0.154144, \"mean_response\": 0.857475, \"area_fraction\": 0.032315, \"high_response_pixels\": 3094, \"reliability\": 0.541866, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-59e1a3ec92\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [444, 355, 591, 629], \"evidence_id\": \"E-59e1a3ec92\", \"mean_response\": 0.857475, \"area_fraction\": 0.032315, \"high_response_pixels\": 3094, \"reliability\": 0.541866, \"reliability_source\": \"trufor\"}}}, {\"candidate_id\": \"c3\", \"bbox_normalized_1000\": [150, 695, 163, 723], \"sources\": [\"pim\"], \"rank_score\": 0.009276, \"mean_response\": 0.55236, \"area_fraction\": 0.000282, \"high_response_pixels\": 27, \"aligned_evidence\": [{\"expert\": \"pim\", \"evidence_id\": \"E-0952cd6326\", \"panels\": \"PIM anomaly map\"}], \"per_source\": {\"pim\": {\"bbox_normalized_1000\": [150, 695, 163, 723], \"evidence_id\": \"E-0952cd6326\", \"mean_response\": 0.55236, \"area_fraction\": 0.000282, \"high_response_pixels\": 27, \"reliability\": null, \"reliability_source\": null}}}], \"candidate_regions_note\": \"Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.\", \"visual_artifacts\": [\"traces/evidence/session_20261207_183407_40745_1/model_anomaly_map_E-0952cd6326.png\"], \"artifact_meaning\": \"Attached order: original crop, anomaly-map crop. This tool returns NO confidence map and NO image-level score; the two panels show the SAME original-image region at the same content size. If the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a second measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. For the SAME region, say what is visible in the original, what the anomaly response is there, and how that combination supports or limits the local conclusion. A bright anomaly is a candidate, not proof; do not assert a specific edit process from it. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The map is not a whole-image generation score.\"}",
          "evidence": {
            "evidence_id": "E-0952cd6326",
            "expert": "pim",
            "capability": "local_manipulation",
            "measurement": "pim_local_anomaly",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "pim_local_anomaly",
              "value": null,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_local_manipulation",
              "direction_for_this_value": "no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "the local tool's fixed diagnostic threshold, not fitted as a probability",
              "raw_band": null
            },
            "reading": "PIM 局部异常热图：高响应面积 0.3889，峰值 0.9961；该工具没有图级分数。 This local capability returns a local anomaly heatmap and high-response region ONLY; it has NO image-level score and NO confidence map. A bright region is a local candidate, not proof; check it against the original content. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.",
            "map_coordinates": {
              "space": "original_image",
              "bbox_format": "[ymin, xmin, ymax, xmax]",
              "bbox_units": "normalized_0_1000",
              "note": "Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions."
            },
            "artifact_layout": {
              "original_crop": {
                "title": "Original image — high-response crop",
                "low_colour": null,
                "high_colour": null,
                "low_label": "SAME CROP",
                "high_label": "ORIGINAL",
                "content_area": "high-response inspection crop",
                "inspection_region_source": "anomaly_region",
                "region_normalized_1000": [
                  91,
                  141,
                  821,
                  961
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe."
              },
              "anomaly_map": {
                "title": "PIM anomaly map — high-response crop",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW response (blue)",
                "high_label": "HIGH response (red)",
                "content_area": "high-response inspection crop",
                "inspection_region_source": "anomaly_region",
                "region_normalized_1000": [
                  91,
                  141,
                  821,
                  961
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe."
              }
            },
            "candidate_regions": [
              {
                "candidate_id": "c2",
                "bbox_normalized_1000": [
                  139,
                  180,
                  794,
                  922
                ],
                "sources": [
                  "pim"
                ],
                "rank_score": 0.590484,
                "mean_response": 0.947477,
                "area_fraction": 0.3884,
                "high_response_pixels": 37187,
                "aligned_evidence": [
                  {
                    "expert": "pim",
                    "evidence_id": "E-0952cd6326",
                    "panels": "PIM anomaly map"
                  }
                ],
                "per_source": {
                  "pim": {
                    "bbox_normalized_1000": [
                      139,
                      180,
                      794,
                      922
                    ],
                    "evidence_id": "E-0952cd6326",
                    "mean_response": 0.947477,
                    "area_fraction": 0.3884,
                    "high_response_pixels": 37187,
                    "reliability": null,
                    "reliability_source": null
                  }
                }
              },
              {
                "candidate_id": "c1",
                "bbox_normalized_1000": [
                  444,
                  355,
                  591,
                  629
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.154144,
                "mean_response": 0.857475,
                "area_fraction": 0.032315,
                "high_response_pixels": 3094,
                "reliability": 0.541866,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-59e1a3ec92",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      444,
                      355,
                      591,
                      629
                    ],
                    "evidence_id": "E-59e1a3ec92",
                    "mean_response": 0.857475,
                    "area_fraction": 0.032315,
                    "high_response_pixels": 3094,
                    "reliability": 0.541866,
                    "reliability_source": "trufor"
                  }
                }
              },
              {
                "candidate_id": "c3",
                "bbox_normalized_1000": [
                  150,
                  695,
                  163,
                  723
                ],
                "sources": [
                  "pim"
                ],
                "rank_score": 0.009276,
                "mean_response": 0.55236,
                "area_fraction": 0.000282,
                "high_response_pixels": 27,
                "aligned_evidence": [
                  {
                    "expert": "pim",
                    "evidence_id": "E-0952cd6326",
                    "panels": "PIM anomaly map"
                  }
                ],
                "per_source": {
                  "pim": {
                    "bbox_normalized_1000": [
                      150,
                      695,
                      163,
                      723
                    ],
                    "evidence_id": "E-0952cd6326",
                    "mean_response": 0.55236,
                    "area_fraction": 0.000282,
                    "high_response_pixels": 27,
                    "reliability": null,
                    "reliability_source": null
                  }
                }
              }
            ],
            "candidate_regions_note": "Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.",
            "visual_artifacts": [
              "traces/evidence/session_20261207_183407_40745_1/model_anomaly_map_E-0952cd6326.png"
            ],
            "artifact_meaning": "Attached order: original crop, anomaly-map crop. This tool returns NO confidence map and NO image-level score; the two panels show the SAME original-image region at the same content size. If the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a second measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. For the SAME region, say what is visible in the original, what the anomaly response is there, and how that combination supports or limits the local conclusion. A bright anomaly is a candidate, not proof; do not assert a specific edit process from it. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The map is not a whole-image generation score."
          },
          "tool": "pim"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - probe（E-aae126d96e）：aigi_discriminator_score=0.998777（该值的方向：greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic）\n  - trufor（E-59e1a3ec92）：manipulation_anomaly_score=0.864676（该值的方向：above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment）\n  - pim（E-0952cd6326）：pim_local_anomaly=None（该值的方向：no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：已测量（E-aae126d96e）\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-59e1a3ec92）\n  - pim：已测量（E-0952cd6326）\n尚可调用（尚未尝试）：（无）。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 深判局部证据提示：本次 `pim` 返回主要候选 c2（bbox [139, 180, 794, 922]，来源 pim，平均响应 0.947，同区可靠性 不可用，高响应面积 38.8%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]"
        }
      ],
      "image_path": "dataset/AutoSplice_q95/Forged_JPEG100/40745_1.jpg",
      "source_image": "dataset/AutoSplice/Forged_JPEG100/40745_1.jpg",
      "source_trace": "sft_data/deep_sft_v2_20261207/traces/forensic_sft_session_20261207_183407_40745_1.json",
      "evidence_summary": {
        "probe": {
          "score": 0.998777,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": null,
          "peak_normalized_1000": null,
          "high_response_fraction": null,
          "confidence_mean": null,
          "low_confidence_fraction": null
        },
        "trufor": {
          "score": 0.864676,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": 0.9751586318016052,
          "peak_normalized_1000": [
            475,
            416
          ],
          "high_response_fraction": 0.03231534090909091,
          "confidence_mean": 0.9381011917610979,
          "low_confidence_fraction": 0.011102523395721925
        },
        "pim": {
          "score": null,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": 0.9960784316062927,
          "peak_normalized_1000": [
            298,
            318
          ],
          "high_response_fraction": 0.3888807653743315,
          "confidence_mean": null,
          "low_confidence_fraction": null
        }
      },
      "assets": {
        "original": "assets/autosplice__40745__1__q95/original.jpg",
        "mask": "assets/autosplice__40745__1__q95/mask.png",
        "mask_status": "available",
        "tools": {
          "probe": {
            "anomaly": null,
            "confidence": null,
            "region": null
          },
          "trufor": {
            "anomaly": "assets/autosplice__40745__1__q95/trufor_anomaly.png",
            "confidence": "assets/autosplice__40745__1__q95/trufor_confidence.png",
            "region": null
          },
          "pim": {
            "anomaly": "assets/autosplice__40745__1__q95/pim_anomaly.png",
            "confidence": null,
            "region": null
          }
        },
        "offline_trufor": null,
        "trace": "traces/autosplice__40745__1__q95.json",
        "missing": []
      },
      "offline": {
        "post_target": [],
        "final_verdict": {
          "verdict": "Fake",
          "verdict_status": "model_concluded",
          "certainty": "Medium",
          "verdict_schema": "certainty_v1",
          "request_mode": "deep",
          "local_followup_hints": [
            {
              "after_expert": "trufor_expert",
              "other_tools": [
                "pim"
              ]
            }
          ],
          "deep_local_evidence_hints": [
            {
              "note": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [444, 355, 591, 629]，来源 trufor，平均响应 0.857，同区可靠性 0.542，高响应面积 3.2%）。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]",
              "source": "trufor_expert",
              "tool": "trufor",
              "candidate_id": "c1",
              "bbox_normalized_1000": [
                444,
                355,
                591,
                629
              ],
              "sources": [
                "trufor"
              ],
              "mean_response": 0.857475,
              "reliability": 0.541866,
              "area_fraction": 0.032315,
              "other_candidates": 0,
              "followup_candidates": [],
              "followup_candidate_ids": []
            },
            {
              "note": "[System: 深判局部证据提示：本次 `pim` 返回主要候选 c2（bbox [139, 180, 794, 922]，来源 pim，平均响应 0.947，同区可靠性 不可用，高响应面积 38.8%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]",
              "source": "pim_expert",
              "tool": "pim",
              "candidate_id": "c2",
              "bbox_normalized_1000": [
                139,
                180,
                794,
                922
              ],
              "sources": [
                "pim"
              ],
              "mean_response": 0.947477,
              "reliability": null,
              "area_fraction": 0.3884,
              "other_candidates": 2,
              "followup_candidates": [],
              "followup_candidate_ids": []
            }
          ],
          "tool_status": {
            "measured": [
              {
                "tool": "probe",
                "source": "probe_dino_expert",
                "evidence_id": "E-aae126d96e"
              },
              {
                "tool": "trufor",
                "source": "trufor_expert",
                "evidence_id": "E-59e1a3ec92"
              },
              {
                "tool": "pim",
                "source": "pim_expert",
                "evidence_id": "E-0952cd6326"
              }
            ],
            "failed": [],
            "not_called": [],
            "text": "工具状态：已测量 probe(E-aae126d96e)、trufor(E-59e1a3ec92)、pim(E-0952cd6326)；失败 无；未调用 无。"
          },
          "report": "工具状态：已测量 probe(E-aae126d96e)、trufor(E-59e1a3ec92)、pim(E-0952cd6326)；失败 无；未调用 无。 PIM 覆盖整组路牌，是主要定位依据；TruFor 只在圆形箭头牌附近提供参考；局部 Tampered，总体 Fake。",
          "synthesis": "PIM 的广域高响应覆盖圆形箭头牌、菱形牌和空白横牌，牌组边界与热区对齐，是主要定位依据；TruFor 仅在箭头牌附近提供参考。局部 Tampered 只确认整组路牌，空白横牌的具体编辑方式仍不确定；总体因局部篡改判 Fake。",
          "local_manipulation": "Tampered",
          "suspicious_regions": [
            {
              "bbox": [
                91,
                141,
                821,
                961
              ],
              "scope": "local_candidate",
              "reason": "PIM 高响应覆盖整组路牌（面积约 38.9%，峰值约 0.996），牌组与天空/立柱边界、空白横牌形状与热区对齐；TruFor 仅在圆形箭头牌附近提供参考。",
              "evidence": [
                "E-0952cd6326",
                "E-59e1a3ec92"
              ]
            }
          ],
          "primary_evidence": [
            "E-0952cd6326",
            "E-59e1a3ec92",
            "E-aae126d96e"
          ],
          "policy_reason": "model_concluded",
          "policy_reasons": [
            "model_concluded"
          ],
          "model_candidate": "Fake",
          "evidence_check": {
            "status": "pass",
            "findings": [],
            "candidates": [],
            "same_region_check": {
              "status": "pass",
              "findings": []
            },
            "entry": "candidate",
            "caveat": "未命中不等于已证明忠实：检查只覆盖已定义的模式"
          },
          "coverage_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "certainty_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "synthesis_check": {
            "status": "pass",
            "feedback": null,
            "original_output": null,
            "remaining_missing": false
          },
          "conclusion": {
            "source": "candidate",
            "calls": [],
            "calls_executed": true,
            "verdict_parse": "ok"
          },
          "whole_image_generation": "Fake",
          "output_schema": "deep_overall_truth_v1",
          "whole_image_generation_semantics": "overall_truth"
        },
        "note": "v2 轨迹；目标轮之后的补测无。"
      },
      "missing": [],
      "controlled_watermark": false
    },
    {
      "sample_id": "autosplice__54029__1__q95",
      "class": "watermark_content_contrast",
      "class_label": "水印 vs 内容编辑",
      "dataset": "AutoSplice",
      "source_id": "54029",
      "truth": {
        "overall": "Fake",
        "source_whole": "Real",
        "local": "Tampered"
      },
      "controller_whole": "Fake",
      "target_action": "verdict",
      "target_kind": "final",
      "target_provenance": "reuse",
      "change_type": "reuse",
      "reason": "PASS counter-example: TruFor 0.9995 on the white clothing; keep the content-edit contrast and update the PROBE wording.",
      "target_text": "<reasoning>\nTruFor 0.9995，异常图的高响应落在右侧白色衣物，可靠性图在同一区域为高可靠，原图也显示该衣物下缘与背景的分界较直；这支持局部内容变化。PROBE 0.7219 位于 [0.6,0.8) 较高档，增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake；本案的总体 Fake 主要由局部 Tampered 支撑。局部 TruFor 0.9995 的高响应落在右侧白色衣物且同区可靠性高，原图该处边界较直，局部 Tampered；PIM 不补测不会改变这一局部判断。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Tampered\", \"suspicious_regions\": [{\"bbox\": [300, 760, 935, 910], \"reason\": \"TruFor 高响应集中在右侧白色衣物，可靠性图同区域可靠，原图该处内容边界较直\", \"evidence\": [\"E-376c1fea8e\"]}], \"certainty\": \"High\", \"primary_evidence\": [\"trufor_expert\"], \"report\": \"TruFor 高响应局限在右侧白色衣物且可靠，支持局部篡改；PROBE 较高档增强 AI 生成嫌疑但不是必判 Fake；总体由局部篡改支撑为 Fake。\", \"synthesis\": \"TruFor 高响应局限在右侧白色衣物且可靠，支持局部篡改；PROBE 较高档增强 AI 生成嫌疑但不是必判 Fake；总体由局部篡改支撑为 Fake。\"}\n</verdict>",
      "target_verdict": {
        "verdict": "Fake",
        "local_manipulation": "Tampered",
        "suspicious_regions": [
          {
            "bbox": [
              300,
              760,
              935,
              910
            ],
            "reason": "TruFor 高响应集中在右侧白色衣物，可靠性图同区域可靠，原图该处内容边界较直",
            "evidence": [
              "E-376c1fea8e"
            ]
          }
        ],
        "certainty": "High",
        "primary_evidence": [
          "trufor_expert"
        ],
        "report": "TruFor 高响应局限在右侧白色衣物且可靠，支持局部篡改；PROBE 较高档增强 AI 生成嫌疑但不是必判 Fake；总体由局部篡改支撑为 Fake。",
        "synthesis": "TruFor 高响应局限在右侧白色衣物且可靠，支持局部篡改；PROBE 较高档增强 AI 生成嫌疑但不是必判 Fake；总体由局部篡改支撑为 Fake。"
      },
      "before": [
        {
          "from": "user",
          "kind": "image",
          "text": "<image>\n请分析这张图像的真实性，并使用法证工具箱开展多轮质证。"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: none\nVisual Observation: 户外树荫下的晾衣绳，挂着多件衣物；右侧一件白色衣物表面很亮，下缘与背景的分界较直，左侧树冠、草地和远处水面保持自然连续。\nSuspected Anomalies: 右侧白色衣物的亮度和边界与周围柔软布料不太一致，值得先做局部测量；其余区域没有明显异常。\nExpert Target & Hypothesis: trufor — 先确认右侧白色衣物附近是否存在局部内容变化；这张图整体像照片，整图来源问题稍后再补测。\n</planning>\n<call_trufor></call_trufor>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-376c1fea8e\", \"expert\": \"trufor\", \"capability\": \"local_manipulation\", \"measurement\": \"manipulation_anomaly_score\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"manipulation_anomaly_score\", \"value\": 0.999517, \"range\": [0.0, 1.0], \"direction\": \"higher_is_local_manipulation\", \"direction_for_this_value\": \"above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"the local tool's fixed diagnostic threshold, not fitted as a probability\", \"raw_band\": {\"label\": \"高\", \"english\": \"high\", \"range\": [0.8, 1.0], \"note\": \"仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。\"}}, \"reading\": \"局部篡改检测分数 0.9995（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.\", \"map_coordinates\": {\"space\": \"original_image\", \"bbox_format\": \"[ymin, xmin, ymax, xmax]\", \"bbox_units\": \"normalized_0_1000\", \"note\": \"Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions.\"}, \"artifact_layout\": {\"original_crop\": {\"title\": \"Original image — high-response crop\", \"low_colour\": null, \"high_colour\": null, \"low_label\": \"SAME CROP\", \"high_label\": \"ORIGINAL\", \"content_area\": \"high-response inspection crop\", \"inspection_region_source\": \"anomaly_region\", \"region_normalized_1000\": [0, 746, 1000, 1000], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe.\"}, \"anomaly_map\": {\"title\": \"TruFor anomaly map — high-response crop\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW response (blue)\", \"high_label\": \"HIGH response (red)\", \"content_area\": \"high-response inspection crop\", \"inspection_region_source\": \"anomaly_region\", \"region_normalized_1000\": [0, 746, 1000, 1000], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe.\"}, \"confidence_map\": {\"title\": \"TruFor confidence map — high-response crop\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW reliability (blue)\", \"high_label\": \"HIGH reliability (red)\", \"content_area\": \"high-response inspection crop\", \"inspection_region_source\": \"anomaly_region\", \"region_normalized_1000\": [0, 746, 1000, 1000], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe.\"}}, \"candidate_regions\": [{\"candidate_id\": \"c1\", \"bbox_normalized_1000\": [301, 758, 934, 908], \"sources\": [\"trufor\"], \"rank_score\": 0.231522, \"mean_response\": 0.909513, \"area_fraction\": 0.064799, \"high_response_pixels\": 6652, \"reliability\": 0.853614, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-376c1fea8e\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [301, 758, 934, 908], \"evidence_id\": \"E-376c1fea8e\", \"mean_response\": 0.909513, \"area_fraction\": 0.064799, \"high_response_pixels\": 6652, \"reliability\": 0.853614, \"reliability_source\": \"trufor\"}}}, {\"candidate_id\": \"c2\", \"bbox_normalized_1000\": [0, 953, 1000, 1000], \"sources\": [\"trufor\"], \"rank_score\": 0.108763, \"mean_response\": 0.695284, \"area_fraction\": 0.02447, \"high_response_pixels\": 2512, \"reliability\": 0.878212, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-376c1fea8e\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [0, 953, 1000, 1000], \"evidence_id\": \"E-376c1fea8e\", \"mean_response\": 0.695284, \"area_fraction\": 0.02447, \"high_response_pixels\": 2512, \"reliability\": 0.878212, \"reliability_source\": \"trufor\"}}}, {\"candidate_id\": \"c3\", \"bbox_normalized_1000\": [445, 925, 535, 950], \"sources\": [\"trufor\"], \"rank_score\": 0.026159, \"mean_response\": 0.660547, \"area_fraction\": 0.001568, \"high_response_pixels\": 161, \"reliability\": 0.709027, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-376c1fea8e\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [445, 925, 535, 950], \"evidence_id\": \"E-376c1fea8e\", \"mean_response\": 0.660547, \"area_fraction\": 0.001568, \"high_response_pixels\": 161, \"reliability\": 0.709027, \"reliability_source\": \"trufor\"}}}], \"candidate_regions_note\": \"Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.\", \"visual_artifacts\": [\"traces/evidence/session_20261207_183416_54029_1/model_anomaly_map_E-376c1fea8e.png\", \"traces/evidence/session_20261207_183416_54029_1/model_confidence_map_E-376c1fea8e.png\"], \"artifact_meaning\": \"Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability.\"}",
          "evidence": {
            "evidence_id": "E-376c1fea8e",
            "expert": "trufor",
            "capability": "local_manipulation",
            "measurement": "manipulation_anomaly_score",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "manipulation_anomaly_score",
              "value": 0.999517,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_local_manipulation",
              "direction_for_this_value": "above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "the local tool's fixed diagnostic threshold, not fitted as a probability",
              "raw_band": {
                "label": "高",
                "english": "high",
                "range": [
                  0.8,
                  1.0
                ],
                "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。"
              }
            },
            "reading": "局部篡改检测分数 0.9995（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.",
            "map_coordinates": {
              "space": "original_image",
              "bbox_format": "[ymin, xmin, ymax, xmax]",
              "bbox_units": "normalized_0_1000",
              "note": "Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions."
            },
            "artifact_layout": {
              "original_crop": {
                "title": "Original image — high-response crop",
                "low_colour": null,
                "high_colour": null,
                "low_label": "SAME CROP",
                "high_label": "ORIGINAL",
                "content_area": "high-response inspection crop",
                "inspection_region_source": "anomaly_region",
                "region_normalized_1000": [
                  0,
                  746,
                  1000,
                  1000
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe."
              },
              "anomaly_map": {
                "title": "TruFor anomaly map — high-response crop",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW response (blue)",
                "high_label": "HIGH response (red)",
                "content_area": "high-response inspection crop",
                "inspection_region_source": "anomaly_region",
                "region_normalized_1000": [
                  0,
                  746,
                  1000,
                  1000
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe."
              },
              "confidence_map": {
                "title": "TruFor confidence map — high-response crop",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW reliability (blue)",
                "high_label": "HIGH reliability (red)",
                "content_area": "high-response inspection crop",
                "inspection_region_source": "anomaly_region",
                "region_normalized_1000": [
                  0,
                  746,
                  1000,
                  1000
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe."
              }
            },
            "candidate_regions": [
              {
                "candidate_id": "c1",
                "bbox_normalized_1000": [
                  301,
                  758,
                  934,
                  908
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.231522,
                "mean_response": 0.909513,
                "area_fraction": 0.064799,
                "high_response_pixels": 6652,
                "reliability": 0.853614,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-376c1fea8e",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      301,
                      758,
                      934,
                      908
                    ],
                    "evidence_id": "E-376c1fea8e",
                    "mean_response": 0.909513,
                    "area_fraction": 0.064799,
                    "high_response_pixels": 6652,
                    "reliability": 0.853614,
                    "reliability_source": "trufor"
                  }
                }
              },
              {
                "candidate_id": "c2",
                "bbox_normalized_1000": [
                  0,
                  953,
                  1000,
                  1000
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.108763,
                "mean_response": 0.695284,
                "area_fraction": 0.02447,
                "high_response_pixels": 2512,
                "reliability": 0.878212,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-376c1fea8e",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      0,
                      953,
                      1000,
                      1000
                    ],
                    "evidence_id": "E-376c1fea8e",
                    "mean_response": 0.695284,
                    "area_fraction": 0.02447,
                    "high_response_pixels": 2512,
                    "reliability": 0.878212,
                    "reliability_source": "trufor"
                  }
                }
              },
              {
                "candidate_id": "c3",
                "bbox_normalized_1000": [
                  445,
                  925,
                  535,
                  950
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.026159,
                "mean_response": 0.660547,
                "area_fraction": 0.001568,
                "high_response_pixels": 161,
                "reliability": 0.709027,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-376c1fea8e",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      445,
                      925,
                      535,
                      950
                    ],
                    "evidence_id": "E-376c1fea8e",
                    "mean_response": 0.660547,
                    "area_fraction": 0.001568,
                    "high_response_pixels": 161,
                    "reliability": 0.709027,
                    "reliability_source": "trufor"
                  }
                }
              }
            ],
            "candidate_regions_note": "Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.",
            "visual_artifacts": [
              "traces/evidence/session_20261207_183416_54029_1/model_anomaly_map_E-376c1fea8e.png",
              "traces/evidence/session_20261207_183416_54029_1/model_confidence_map_E-376c1fea8e.png"
            ],
            "artifact_meaning": "Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability."
          },
          "tool": "trufor"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - trufor（E-376c1fea8e）：manipulation_anomaly_score=0.999517（该值的方向：above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：尚未测量\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-376c1fea8e）\n  - pim：尚未测量\n尚可调用（尚未尝试）：probe、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [301, 758, 934, 908]，来源 trufor，平均响应 0.910，同区可靠性 0.854，高响应面积 6.5%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: [300, 760, 935, 910]\nVisual Observation: 同一张晾衣绳照片；右侧白色衣物是画面中最亮的对象，衣物褶皱和背景树影仍可见。\nSuspected Anomalies: TruFor 分数 0.9995，异常图的高响应集中在右侧白色衣物的一条竖直区域，可靠性图在同一区域为高可靠；响应没有落在树干或草地上。整图来源仍未测量。\nExpert Target & Hypothesis: probe — 整图来源仍未测量；PROBE 是整图来源的判别器，补测以完成整图来源判断。\n</planning>\n<call_probe></call_probe>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-a637e4b86c\", \"expert\": \"probe\", \"capability\": \"whole_image_origin\", \"measurement\": \"aigi_discriminator_score\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"aigi_discriminator_score\", \"value\": 0.7219, \"range\": [0.0, 1.0], \"direction\": \"higher_is_fake\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"外部默认\", \"raw_band\": {\"label\": \"较高\", \"english\": \"higher\", \"range\": [0.6, 0.8], \"note\": \"仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。 原始分数 [0.6,0.8)：增强整图 AI 生成嫌疑；可支持总体 Fake，但不是必判 Fake。\"}, \"direction_for_this_value\": \"strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic\", \"measured_performance\": {\"validation\": \"C group independent validation\", \"auroc\": 0.986, \"note\": \"已在本项目验证数据上测得；是历史性能，不保证当前图像或目标数据上的表现。\"}}, \"reading\": \"AI 生成类预测概率 0.7219（外部判别器的原始输出，未经本地校准）。输入预处理：401×336 → pad to ≥336 → 2 个 336² 滑窗 → 逐窗 logit 均值 → sigmoid。 Raw scores at or above the 0.5 threshold strengthen whole-image AI-generation suspicion; the upper bands can support overall Fake. A high-band score is not an automatic Fake verdict and not automatic High certainty; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. PROBE returns the model’s predicted probability for the AI-generated/fake class (official classification threshold 0.5; raw score and threshold are preserved). It is an image-level classifier output, NOT calibrated on this project’s target data: it is the detector's own uncalibrated output, never a calibrated probability of Real or Fake. Read the five raw_band bins: lower bins weaken whole-image AI-generation suspicion; the middle bin is near the discriminant threshold and is only a weak directional signal that cannot by itself support overall Fake; upper bins strengthen it. A sufficiently strong score can support overall Fake, but entering the high band is not an automatic Fake verdict and not automatic High certainty. Lower bins weaken suspicion but do not by themselves establish overall Real, and do not exclude local editing. Never report a low PROBE score as Real evidence. Natural appearance, a low local score, or an unmeasured local question does not cancel a strong global score; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. It is not a separate “whole image AI-generated” field and must not be copied into whole_image_generation; it locates nothing and does not decide local manipulation. One measurement is not a cross-expert comparison.\"}",
          "evidence": {
            "evidence_id": "E-a637e4b86c",
            "expert": "probe",
            "capability": "whole_image_origin",
            "measurement": "aigi_discriminator_score",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "aigi_discriminator_score",
              "value": 0.7219,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_fake",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "外部默认",
              "raw_band": {
                "label": "较高",
                "english": "higher",
                "range": [
                  0.6,
                  0.8
                ],
                "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。 原始分数 [0.6,0.8)：增强整图 AI 生成嫌疑；可支持总体 Fake，但不是必判 Fake。"
              },
              "direction_for_this_value": "strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic",
              "measured_performance": {
                "validation": "C group independent validation",
                "auroc": 0.986,
                "note": "已在本项目验证数据上测得；是历史性能，不保证当前图像或目标数据上的表现。"
              }
            },
            "reading": "AI 生成类预测概率 0.7219（外部判别器的原始输出，未经本地校准）。输入预处理：401×336 → pad to ≥336 → 2 个 336² 滑窗 → 逐窗 logit 均值 → sigmoid。 Raw scores at or above the 0.5 threshold strengthen whole-image AI-generation suspicion; the upper bands can support overall Fake. A high-band score is not an automatic Fake verdict and not automatic High certainty; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. PROBE returns the model’s predicted probability for the AI-generated/fake class (official classification threshold 0.5; raw score and threshold are preserved). It is an image-level classifier output, NOT calibrated on this project’s target data: it is the detector's own uncalibrated output, never a calibrated probability of Real or Fake. Read the five raw_band bins: lower bins weaken whole-image AI-generation suspicion; the middle bin is near the discriminant threshold and is only a weak directional signal that cannot by itself support overall Fake; upper bins strengthen it. A sufficiently strong score can support overall Fake, but entering the high band is not an automatic Fake verdict and not automatic High certainty. Lower bins weaken suspicion but do not by themselves establish overall Real, and do not exclude local editing. Never report a low PROBE score as Real evidence. Natural appearance, a low local score, or an unmeasured local question does not cancel a strong global score; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. It is not a separate “whole image AI-generated” field and must not be copied into whole_image_generation; it locates nothing and does not decide local manipulation. One measurement is not a cross-expert comparison."
          },
          "tool": "probe"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - trufor（E-376c1fea8e）：manipulation_anomaly_score=0.999517（该值的方向：above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment）\n  - probe（E-a637e4b86c）：aigi_discriminator_score=0.7219（该值的方向：strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：已测量（E-a637e4b86c）\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-376c1fea8e）\n  - pim：尚未测量\n尚可调用（尚未尝试）：pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        }
      ],
      "image_path": "dataset/AutoSplice_q95/Forged_JPEG100/54029_1.jpg",
      "source_image": "dataset/AutoSplice/Forged_JPEG100/54029_1.jpg",
      "source_trace": "sft_data/deep_sft_v2_20261207/traces/forensic_sft_session_20261207_183416_54029_1.json",
      "evidence_summary": {
        "trufor": {
          "score": 0.999517,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": 0.9997798800468445,
          "peak_normalized_1000": [
            557,
            828
          ],
          "high_response_fraction": 0.09104192643391522,
          "confidence_mean": 0.9364113172126046,
          "low_confidence_fraction": 0.00011689526184538653
        },
        "probe": {
          "score": 0.7219,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": null,
          "peak_normalized_1000": null,
          "high_response_fraction": null,
          "confidence_mean": null,
          "low_confidence_fraction": null
        }
      },
      "assets": {
        "original": "assets/autosplice__54029__1__q95/original.jpg",
        "mask": "assets/autosplice__54029__1__q95/mask.png",
        "mask_status": "available",
        "tools": {
          "trufor": {
            "anomaly": "assets/autosplice__54029__1__q95/trufor_anomaly.png",
            "confidence": "assets/autosplice__54029__1__q95/trufor_confidence.png",
            "region": null
          },
          "probe": {
            "anomaly": null,
            "confidence": null,
            "region": null
          }
        },
        "offline_trufor": null,
        "trace": "traces/autosplice__54029__1__q95.json",
        "missing": []
      },
      "offline": {
        "post_target": [],
        "final_verdict": {
          "verdict": "Fake",
          "verdict_status": "model_concluded",
          "certainty": "High",
          "verdict_schema": "certainty_v1",
          "request_mode": "deep",
          "local_followup_hints": [
            {
              "after_expert": "trufor_expert",
              "other_tools": [
                "pim"
              ]
            }
          ],
          "deep_local_evidence_hints": [
            {
              "note": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [301, 758, 934, 908]，来源 trufor，平均响应 0.910，同区可靠性 0.854，高响应面积 6.5%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]",
              "source": "trufor_expert",
              "tool": "trufor",
              "candidate_id": "c1",
              "bbox_normalized_1000": [
                301,
                758,
                934,
                908
              ],
              "sources": [
                "trufor"
              ],
              "mean_response": 0.909513,
              "reliability": 0.853614,
              "area_fraction": 0.064799,
              "other_candidates": 2,
              "followup_candidates": [],
              "followup_candidate_ids": []
            }
          ],
          "tool_status": {
            "measured": [
              {
                "tool": "probe",
                "source": "probe_dino_expert",
                "evidence_id": "E-a637e4b86c"
              },
              {
                "tool": "trufor",
                "source": "trufor_expert",
                "evidence_id": "E-376c1fea8e"
              }
            ],
            "failed": [],
            "not_called": [
              {
                "tool": "pim",
                "source": "pim_expert"
              }
            ],
            "text": "工具状态：已测量 probe(E-a637e4b86c)、trufor(E-376c1fea8e)；失败 无；未调用 pim。"
          },
          "report": "工具状态：已测量 probe(E-a637e4b86c)、trufor(E-376c1fea8e)；失败 无；未调用 pim。 TruFor 高响应局限在右侧白色衣物且可靠，支持局部篡改；PROBE 较高档增强 AI 生成嫌疑但不是必判 Fake；总体由局部篡改支撑为 Fake。",
          "synthesis": "TruFor 高响应局限在右侧白色衣物且可靠，支持局部篡改；PROBE 较高档增强 AI 生成嫌疑但不是必判 Fake；总体由局部篡改支撑为 Fake。",
          "local_manipulation": "Tampered",
          "suspicious_regions": [
            {
              "bbox": [
                300,
                760,
                935,
                910
              ],
              "scope": "local_candidate",
              "reason": "TruFor 高响应集中在右侧白色衣物，可靠性图同区域可靠，原图该处内容边界较直",
              "evidence": [
                "E-376c1fea8e"
              ]
            }
          ],
          "primary_evidence": [
            "trufor_expert"
          ],
          "policy_reason": "model_concluded",
          "policy_reasons": [
            "model_concluded"
          ],
          "model_candidate": "Fake",
          "evidence_check": {
            "status": "pass",
            "findings": [],
            "candidates": [],
            "same_region_check": {
              "status": "pass",
              "findings": []
            },
            "entry": "candidate",
            "caveat": "未命中不等于已证明忠实：检查只覆盖已定义的模式"
          },
          "coverage_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "certainty_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "synthesis_check": {
            "status": "pass",
            "feedback": null,
            "original_output": null,
            "remaining_missing": false
          },
          "conclusion": {
            "source": "candidate",
            "calls": [],
            "calls_executed": true,
            "verdict_parse": "ok"
          },
          "whole_image_generation": "Fake",
          "output_schema": "deep_overall_truth_v1",
          "whole_image_generation_semantics": "overall_truth"
        },
        "note": "v2 轨迹；目标轮之后的补测无。"
      },
      "missing": [],
      "controlled_watermark": false
    },
    {
      "sample_id": "mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95",
      "class": "high_probe_unedited_generated",
      "class_label": "高 PROBE 未编辑生成图",
      "dataset": "MNW",
      "source_id": "mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95",
      "truth": {
        "overall": "Fake",
        "source_whole": "AI-generated",
        "local": "Not tampered"
      },
      "controller_whole": "Fake",
      "target_action": "verdict",
      "target_kind": "final",
      "target_provenance": "new",
      "change_type": "new",
      "reason": "Four men in front of a brick wall; generated whole image, no local edit. PROBE 0.999982.",
      "target_text": "<reasoning>\nPROBE 的原始分数为 0.999982，位于 [0.8,1] 高档，大幅增强整图 AI 生成嫌疑。进入高档不等于必判 Fake；本案没有可核对的全局反证（不是用“画面自然”或局部低分来降权），因此总体仍判 Fake，certainty 取 Medium。TruFor 的局部分数为 0.093642；热区落在纹理/边缘，未形成内容添加、删除或替换的边界。PIM 同区热图也没有补出连贯的内容变化。局部编辑问题已有测量，结论为 Not tampered；总体 Fake 与局部 Not tampered 不矛盾。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Not tampered\", \"suspicious_regions\": [], \"certainty\": \"Medium\", \"primary_evidence\": [\"E-b996380041\", \"E-87da8f5618\", \"E-760845eadc\"], \"report\": \"PROBE 高档支持总体 Fake；TruFor/PIM 的纹理响应未形成内容变化边界，局部 Not tampered。\", \"synthesis\": \"PROBE 高档大幅增强整图 AI 生成嫌疑，本案没有可核对的全局反证；TruFor 和 PIM 的热区只落在纹理/边缘，没有内容添加、删除或替换边界，局部 Not tampered，总体 Fake。\"}\n</verdict>",
      "target_verdict": {
        "verdict": "Fake",
        "local_manipulation": "Not tampered",
        "suspicious_regions": [],
        "certainty": "Medium",
        "primary_evidence": [
          "E-b996380041",
          "E-87da8f5618",
          "E-760845eadc"
        ],
        "report": "PROBE 高档支持总体 Fake；TruFor/PIM 的纹理响应未形成内容变化边界，局部 Not tampered。",
        "synthesis": "PROBE 高档大幅增强整图 AI 生成嫌疑，本案没有可核对的全局反证；TruFor 和 PIM 的热区只落在纹理/边缘，没有内容添加、删除或替换边界，局部 Not tampered，总体 Fake。"
      },
      "before": [
        {
          "from": "user",
          "kind": "image",
          "text": "<image>\n请分析这张图像的真实性，并使用法证工具箱开展多轮质证。"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: none\nVisual Observation: 画面主体和纹理完整，先确认整图来源。\nSuspected Anomalies: 暂无明显内容变化；先测 PROBE。\nTool Target & Hypothesis: <call_probe></call_probe> —— 整图来源尚未测量。\n</planning>\n<call_probe></call_probe>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-b996380041\", \"expert\": \"probe\", \"capability\": \"whole_image_origin\", \"measurement\": \"aigi_discriminator_score\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"aigi_discriminator_score\", \"value\": 0.999982, \"range\": [0.0, 1.0], \"direction\": \"higher_is_fake\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"外部默认\", \"raw_band\": {\"label\": \"高\", \"english\": \"high\", \"range\": [0.8, 1.0], \"note\": \"仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。 原始分数 [0.8,1]：大幅增强整图 AI 生成嫌疑；可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；降权需可核对的全局反证或本案工具适用性问题。\"}, \"direction_for_this_value\": \"greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic\", \"measured_performance\": {\"validation\": \"C group independent validation\", \"auroc\": 0.986, \"note\": \"已在本项目验证数据上测得；是历史性能，不保证当前图像或目标数据上的表现。\"}}, \"reading\": \"AI 生成类预测概率 1.0000（外部判别器的原始输出，未经本地校准）。输入预处理：920×1632 → pad to ≥336 → 15 个 336² 滑窗 → 逐窗 logit 均值 → sigmoid。 Raw scores at or above the 0.5 threshold strengthen whole-image AI-generation suspicion; the upper bands can support overall Fake. A high-band score is not an automatic Fake verdict and not automatic High certainty; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. PROBE returns the model’s predicted probability for the AI-generated/fake class (official classification threshold 0.5; raw score and threshold are preserved). It is an image-level classifier output, NOT calibrated on this project’s target data: it is the detector's own uncalibrated output, never a calibrated probability of Real or Fake. Read the five raw_band bins: lower bins weaken whole-image AI-generation suspicion; the middle bin is near the discriminant threshold and is only a weak directional signal that cannot by itself support overall Fake; upper bins strengthen it. A sufficiently strong score can support overall Fake, but entering the high band is not an automatic Fake verdict and not automatic High certainty. Lower bins weaken suspicion but do not by themselves establish overall Real, and do not exclude local editing. Never report a low PROBE score as Real evidence. Natural appearance, a low local score, or an unmeasured local question does not cancel a strong global score; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. It is not a separate “whole image AI-generated” field and must not be copied into whole_image_generation; it locates nothing and does not decide local manipulation. One measurement is not a cross-expert comparison.\"}",
          "evidence": {
            "evidence_id": "E-b996380041",
            "expert": "probe",
            "capability": "whole_image_origin",
            "measurement": "aigi_discriminator_score",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "aigi_discriminator_score",
              "value": 0.999982,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_fake",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "外部默认",
              "raw_band": {
                "label": "高",
                "english": "high",
                "range": [
                  0.8,
                  1.0
                ],
                "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。 原始分数 [0.8,1]：大幅增强整图 AI 生成嫌疑；可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；降权需可核对的全局反证或本案工具适用性问题。"
              },
              "direction_for_this_value": "greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic",
              "measured_performance": {
                "validation": "C group independent validation",
                "auroc": 0.986,
                "note": "已在本项目验证数据上测得；是历史性能，不保证当前图像或目标数据上的表现。"
              }
            },
            "reading": "AI 生成类预测概率 1.0000（外部判别器的原始输出，未经本地校准）。输入预处理：920×1632 → pad to ≥336 → 15 个 336² 滑窗 → 逐窗 logit 均值 → sigmoid。 Raw scores at or above the 0.5 threshold strengthen whole-image AI-generation suspicion; the upper bands can support overall Fake. A high-band score is not an automatic Fake verdict and not automatic High certainty; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. PROBE returns the model’s predicted probability for the AI-generated/fake class (official classification threshold 0.5; raw score and threshold are preserved). It is an image-level classifier output, NOT calibrated on this project’s target data: it is the detector's own uncalibrated output, never a calibrated probability of Real or Fake. Read the five raw_band bins: lower bins weaken whole-image AI-generation suspicion; the middle bin is near the discriminant threshold and is only a weak directional signal that cannot by itself support overall Fake; upper bins strengthen it. A sufficiently strong score can support overall Fake, but entering the high band is not an automatic Fake verdict and not automatic High certainty. Lower bins weaken suspicion but do not by themselves establish overall Real, and do not exclude local editing. Never report a low PROBE score as Real evidence. Natural appearance, a low local score, or an unmeasured local question does not cancel a strong global score; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. It is not a separate “whole image AI-generated” field and must not be copied into whole_image_generation; it locates nothing and does not decide local manipulation. One measurement is not a cross-expert comparison."
          },
          "tool": "probe"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - probe（E-b996380041）：aigi_discriminator_score=0.999982（该值的方向：greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：已测量（E-b996380041）\n- 局部编辑与定位（local_manipulation）\n  - trufor：尚未测量\n  - pim：尚未测量\n尚可调用（尚未尝试）：trufor、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: none\nVisual Observation: PROBE 返回后，画面仍以自然纹理和结构为主；需要一位局部专家确认是否存在内容添加/删除/替换，而不是把纹理响应直接当成编辑。\nSuspected Anomalies: 局部问题尚未测量。\nTool Target & Hypothesis: <call_trufor></call_trufor> —— 检查局部异常响应和可靠性。\n</planning>\n<call_trufor></call_trufor>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-87da8f5618\", \"expert\": \"trufor\", \"capability\": \"local_manipulation\", \"measurement\": \"manipulation_anomaly_score\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"manipulation_anomaly_score\", \"value\": 0.093642, \"range\": [0.0, 1.0], \"direction\": \"higher_is_local_manipulation\", \"direction_for_this_value\": \"below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"the local tool's fixed diagnostic threshold, not fitted as a probability\", \"raw_band\": {\"label\": \"低\", \"english\": \"low\", \"range\": [0.0, 0.2], \"note\": \"仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。\"}}, \"reading\": \"局部篡改检测分数 0.0936（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.\", \"map_coordinates\": {\"space\": \"original_image\", \"bbox_format\": \"[ymin, xmin, ymax, xmax]\", \"bbox_units\": \"normalized_0_1000\", \"note\": \"Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions.\"}, \"artifact_layout\": {\"original_crop\": {\"title\": \"Original image — high-response crop\", \"low_colour\": null, \"high_colour\": null, \"low_label\": \"SAME CROP\", \"high_label\": \"ORIGINAL\", \"content_area\": \"high-response inspection crop\", \"inspection_region_source\": \"anomaly_region\", \"region_normalized_1000\": [0, 16, 928, 1000], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe.\"}, \"anomaly_map\": {\"title\": \"TruFor anomaly map — high-response crop\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW response (blue)\", \"high_label\": \"HIGH response (red)\", \"content_area\": \"high-response inspection crop\", \"inspection_region_source\": \"anomaly_region\", \"region_normalized_1000\": [0, 16, 928, 1000], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe.\"}, \"confidence_map\": {\"title\": \"TruFor confidence map — high-response crop\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW reliability (blue)\", \"high_label\": \"HIGH reliability (red)\", \"content_area\": \"high-response inspection crop\", \"inspection_region_source\": \"anomaly_region\", \"region_normalized_1000\": [0, 16, 928, 1000], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe.\"}}, \"candidate_regions\": [{\"candidate_id\": \"c1\", \"bbox_normalized_1000\": [847, 822, 901, 927], \"sources\": [\"trufor\"], \"rank_score\": 0.041538, \"mean_response\": 0.771185, \"area_fraction\": 0.002901, \"high_response_pixels\": 4356, \"reliability\": 0.255074, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-87da8f5618\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [847, 822, 901, 927], \"evidence_id\": \"E-87da8f5618\", \"mean_response\": 0.771185, \"area_fraction\": 0.002901, \"high_response_pixels\": 4356, \"reliability\": 0.255074, \"reliability_source\": \"trufor\"}}}, {\"candidate_id\": \"c2\", \"bbox_normalized_1000\": [440, 560, 477, 633], \"sources\": [\"trufor\"], \"rank_score\": 0.025883, \"mean_response\": 0.663178, \"area_fraction\": 0.001523, \"high_response_pixels\": 2287, \"reliability\": 0.42098, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-87da8f5618\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [440, 560, 477, 633], \"evidence_id\": \"E-87da8f5618\", \"mean_response\": 0.663178, \"area_fraction\": 0.001523, \"high_response_pixels\": 2287, \"reliability\": 0.42098, \"reliability_source\": \"trufor\"}}}, {\"candidate_id\": \"c3\", \"bbox_normalized_1000\": [439, 159, 483, 204], \"sources\": [\"trufor\"], \"rank_score\": 0.01889, \"mean_response\": 0.577752, \"area_fraction\": 0.001069, \"high_response_pixels\": 1605, \"reliability\": 0.546261, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-87da8f5618\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [439, 159, 483, 204], \"evidence_id\": \"E-87da8f5618\", \"mean_response\": 0.577752, \"area_fraction\": 0.001069, \"high_response_pixels\": 1605, \"reliability\": 0.546261, \"reliability_source\": \"trufor\"}}}], \"candidate_regions_note\": \"Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.\", \"visual_artifacts\": [\"traces/evidence/session_20261207_183425_ByteDance_Seedream_v4_ffa02efc72b4429f8edc00423/model_anomaly_map_E-87da8f5618.png\", \"traces/evidence/session_20261207_183425_ByteDance_Seedream_v4_ffa02efc72b4429f8edc00423/model_confidence_map_E-87da8f5618.png\"], \"artifact_meaning\": \"Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability.\"}",
          "evidence": {
            "evidence_id": "E-87da8f5618",
            "expert": "trufor",
            "capability": "local_manipulation",
            "measurement": "manipulation_anomaly_score",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "manipulation_anomaly_score",
              "value": 0.093642,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_local_manipulation",
              "direction_for_this_value": "below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "the local tool's fixed diagnostic threshold, not fitted as a probability",
              "raw_band": {
                "label": "低",
                "english": "low",
                "range": [
                  0.0,
                  0.2
                ],
                "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。"
              }
            },
            "reading": "局部篡改检测分数 0.0936（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.",
            "map_coordinates": {
              "space": "original_image",
              "bbox_format": "[ymin, xmin, ymax, xmax]",
              "bbox_units": "normalized_0_1000",
              "note": "Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions."
            },
            "artifact_layout": {
              "original_crop": {
                "title": "Original image — high-response crop",
                "low_colour": null,
                "high_colour": null,
                "low_label": "SAME CROP",
                "high_label": "ORIGINAL",
                "content_area": "high-response inspection crop",
                "inspection_region_source": "anomaly_region",
                "region_normalized_1000": [
                  0,
                  16,
                  928,
                  1000
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe."
              },
              "anomaly_map": {
                "title": "TruFor anomaly map — high-response crop",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW response (blue)",
                "high_label": "HIGH response (red)",
                "content_area": "high-response inspection crop",
                "inspection_region_source": "anomaly_region",
                "region_normalized_1000": [
                  0,
                  16,
                  928,
                  1000
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe."
              },
              "confidence_map": {
                "title": "TruFor confidence map — high-response crop",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW reliability (blue)",
                "high_label": "HIGH reliability (red)",
                "content_area": "high-response inspection crop",
                "inspection_region_source": "anomaly_region",
                "region_normalized_1000": [
                  0,
                  16,
                  928,
                  1000
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe."
              }
            },
            "candidate_regions": [
              {
                "candidate_id": "c1",
                "bbox_normalized_1000": [
                  847,
                  822,
                  901,
                  927
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.041538,
                "mean_response": 0.771185,
                "area_fraction": 0.002901,
                "high_response_pixels": 4356,
                "reliability": 0.255074,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-87da8f5618",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      847,
                      822,
                      901,
                      927
                    ],
                    "evidence_id": "E-87da8f5618",
                    "mean_response": 0.771185,
                    "area_fraction": 0.002901,
                    "high_response_pixels": 4356,
                    "reliability": 0.255074,
                    "reliability_source": "trufor"
                  }
                }
              },
              {
                "candidate_id": "c2",
                "bbox_normalized_1000": [
                  440,
                  560,
                  477,
                  633
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.025883,
                "mean_response": 0.663178,
                "area_fraction": 0.001523,
                "high_response_pixels": 2287,
                "reliability": 0.42098,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-87da8f5618",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      440,
                      560,
                      477,
                      633
                    ],
                    "evidence_id": "E-87da8f5618",
                    "mean_response": 0.663178,
                    "area_fraction": 0.001523,
                    "high_response_pixels": 2287,
                    "reliability": 0.42098,
                    "reliability_source": "trufor"
                  }
                }
              },
              {
                "candidate_id": "c3",
                "bbox_normalized_1000": [
                  439,
                  159,
                  483,
                  204
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.01889,
                "mean_response": 0.577752,
                "area_fraction": 0.001069,
                "high_response_pixels": 1605,
                "reliability": 0.546261,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-87da8f5618",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      439,
                      159,
                      483,
                      204
                    ],
                    "evidence_id": "E-87da8f5618",
                    "mean_response": 0.577752,
                    "area_fraction": 0.001069,
                    "high_response_pixels": 1605,
                    "reliability": 0.546261,
                    "reliability_source": "trufor"
                  }
                }
              }
            ],
            "candidate_regions_note": "Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.",
            "visual_artifacts": [
              "traces/evidence/session_20261207_183425_ByteDance_Seedream_v4_ffa02efc72b4429f8edc00423/model_anomaly_map_E-87da8f5618.png",
              "traces/evidence/session_20261207_183425_ByteDance_Seedream_v4_ffa02efc72b4429f8edc00423/model_confidence_map_E-87da8f5618.png"
            ],
            "artifact_meaning": "Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability."
          },
          "tool": "trufor"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - probe（E-b996380041）：aigi_discriminator_score=0.999982（该值的方向：greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic）\n  - trufor（E-87da8f5618）：manipulation_anomaly_score=0.093642（该值的方向：below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：已测量（E-b996380041）\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-87da8f5618）\n  - pim：尚未测量\n尚可调用（尚未尝试）：pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [847, 822, 901, 927]，来源 trufor，平均响应 0.771，同区可靠性 0.255，高响应面积 0.3%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: none\nVisual Observation: TruFor 已返回；热区主要落在纹理/边缘，没有形成可描述的内容替换边界。再用 PIM 补一张异常热图，确认同一区域是否有内容变化。\nSuspected Anomalies: 局部疑点仍未解决。\nTool Target & Hypothesis: <call_pim></call_pim> —— 复核 TruFor 热区，PIM 只返回热图。\n</planning>\n<call_pim></call_pim>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-760845eadc\", \"expert\": \"pim\", \"capability\": \"local_manipulation\", \"measurement\": \"pim_local_anomaly\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"pim_local_anomaly\", \"value\": null, \"range\": [0.0, 1.0], \"direction\": \"higher_is_local_manipulation\", \"direction_for_this_value\": \"no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"the local tool's fixed diagnostic threshold, not fitted as a probability\", \"raw_band\": null}, \"reading\": \"PIM 局部异常热图：高响应面积 0.0757，峰值 0.9529；该工具没有图级分数。 This local capability returns a local anomaly heatmap and high-response region ONLY; it has NO image-level score and NO confidence map. A bright region is a local candidate, not proof; check it against the original content. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.\", \"map_coordinates\": {\"space\": \"original_image\", \"bbox_format\": \"[ymin, xmin, ymax, xmax]\", \"bbox_units\": \"normalized_0_1000\", \"note\": \"Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions.\"}, \"artifact_layout\": {\"original_crop\": {\"title\": \"Original image — high-response crop\", \"low_colour\": null, \"high_colour\": null, \"low_label\": \"SAME CROP\", \"high_label\": \"ORIGINAL\", \"content_area\": \"high-response inspection crop\", \"inspection_region_source\": \"anomaly_region\", \"region_normalized_1000\": [181, 300, 881, 596], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe.\"}, \"anomaly_map\": {\"title\": \"PIM anomaly map — high-response crop\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW response (blue)\", \"high_label\": \"HIGH response (red)\", \"content_area\": \"high-response inspection crop\", \"inspection_region_source\": \"anomaly_region\", \"region_normalized_1000\": [181, 300, 881, 596], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe.\"}}, \"candidate_regions\": [{\"candidate_id\": \"c4\", \"bbox_normalized_1000\": [497, 313, 873, 508], \"sources\": [\"pim\"], \"rank_score\": 0.158233, \"mean_response\": 0.726473, \"area_fraction\": 0.047441, \"high_response_pixels\": 71230, \"aligned_evidence\": [{\"expert\": \"pim\", \"evidence_id\": \"E-760845eadc\", \"panels\": \"PIM anomaly map\"}], \"per_source\": {\"pim\": {\"bbox_normalized_1000\": [497, 313, 873, 508], \"evidence_id\": \"E-760845eadc\", \"mean_response\": 0.726473, \"area_fraction\": 0.047441, \"high_response_pixels\": 71230, \"reliability\": null, \"reliability_source\": null}}}, {\"candidate_id\": \"c5\", \"bbox_normalized_1000\": [189, 324, 360, 507], \"sources\": [\"pim\"], \"rank_score\": 0.102148, \"mean_response\": 0.710101, \"area_fraction\": 0.020693, \"high_response_pixels\": 31069, \"aligned_evidence\": [{\"expert\": \"pim\", \"evidence_id\": \"E-760845eadc\", \"panels\": \"PIM anomaly map\"}], \"per_source\": {\"pim\": {\"bbox_normalized_1000\": [189, 324, 360, 507], \"evidence_id\": \"E-760845eadc\", \"mean_response\": 0.710101, \"area_fraction\": 0.020693, \"high_response_pixels\": 31069, \"reliability\": null, \"reliability_source\": null}}}, {\"candidate_id\": \"c6\", \"bbox_normalized_1000\": [351, 420, 459, 583], \"sources\": [\"pim\"], \"rank_score\": 0.065156, \"mean_response\": 0.748569, \"area_fraction\": 0.007576, \"high_response_pixels\": 11375, \"aligned_evidence\": [{\"expert\": \"pim\", \"evidence_id\": \"E-760845eadc\", \"panels\": \"PIM anomaly map\"}], \"per_source\": {\"pim\": {\"bbox_normalized_1000\": [351, 420, 459, 583], \"evidence_id\": \"E-760845eadc\", \"mean_response\": 0.748569, \"area_fraction\": 0.007576, \"high_response_pixels\": 11375, \"reliability\": null, \"reliability_source\": null}}}], \"candidate_regions_note\": \"Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.\", \"visual_artifacts\": [\"traces/evidence/session_20261207_183425_ByteDance_Seedream_v4_ffa02efc72b4429f8edc00423/model_anomaly_map_E-760845eadc.png\"], \"artifact_meaning\": \"Attached order: original crop, anomaly-map crop. This tool returns NO confidence map and NO image-level score; the two panels show the SAME original-image region at the same content size. If the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a second measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. For the SAME region, say what is visible in the original, what the anomaly response is there, and how that combination supports or limits the local conclusion. A bright anomaly is a candidate, not proof; do not assert a specific edit process from it. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The map is not a whole-image generation score.\"}",
          "evidence": {
            "evidence_id": "E-760845eadc",
            "expert": "pim",
            "capability": "local_manipulation",
            "measurement": "pim_local_anomaly",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "pim_local_anomaly",
              "value": null,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_local_manipulation",
              "direction_for_this_value": "no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "the local tool's fixed diagnostic threshold, not fitted as a probability",
              "raw_band": null
            },
            "reading": "PIM 局部异常热图：高响应面积 0.0757，峰值 0.9529；该工具没有图级分数。 This local capability returns a local anomaly heatmap and high-response region ONLY; it has NO image-level score and NO confidence map. A bright region is a local candidate, not proof; check it against the original content. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.",
            "map_coordinates": {
              "space": "original_image",
              "bbox_format": "[ymin, xmin, ymax, xmax]",
              "bbox_units": "normalized_0_1000",
              "note": "Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions."
            },
            "artifact_layout": {
              "original_crop": {
                "title": "Original image — high-response crop",
                "low_colour": null,
                "high_colour": null,
                "low_label": "SAME CROP",
                "high_label": "ORIGINAL",
                "content_area": "high-response inspection crop",
                "inspection_region_source": "anomaly_region",
                "region_normalized_1000": [
                  181,
                  300,
                  881,
                  596
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe."
              },
              "anomaly_map": {
                "title": "PIM anomaly map — high-response crop",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW response (blue)",
                "high_label": "HIGH response (red)",
                "content_area": "high-response inspection crop",
                "inspection_region_source": "anomaly_region",
                "region_normalized_1000": [
                  181,
                  300,
                  881,
                  596
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe."
              }
            },
            "candidate_regions": [
              {
                "candidate_id": "c4",
                "bbox_normalized_1000": [
                  497,
                  313,
                  873,
                  508
                ],
                "sources": [
                  "pim"
                ],
                "rank_score": 0.158233,
                "mean_response": 0.726473,
                "area_fraction": 0.047441,
                "high_response_pixels": 71230,
                "aligned_evidence": [
                  {
                    "expert": "pim",
                    "evidence_id": "E-760845eadc",
                    "panels": "PIM anomaly map"
                  }
                ],
                "per_source": {
                  "pim": {
                    "bbox_normalized_1000": [
                      497,
                      313,
                      873,
                      508
                    ],
                    "evidence_id": "E-760845eadc",
                    "mean_response": 0.726473,
                    "area_fraction": 0.047441,
                    "high_response_pixels": 71230,
                    "reliability": null,
                    "reliability_source": null
                  }
                }
              },
              {
                "candidate_id": "c5",
                "bbox_normalized_1000": [
                  189,
                  324,
                  360,
                  507
                ],
                "sources": [
                  "pim"
                ],
                "rank_score": 0.102148,
                "mean_response": 0.710101,
                "area_fraction": 0.020693,
                "high_response_pixels": 31069,
                "aligned_evidence": [
                  {
                    "expert": "pim",
                    "evidence_id": "E-760845eadc",
                    "panels": "PIM anomaly map"
                  }
                ],
                "per_source": {
                  "pim": {
                    "bbox_normalized_1000": [
                      189,
                      324,
                      360,
                      507
                    ],
                    "evidence_id": "E-760845eadc",
                    "mean_response": 0.710101,
                    "area_fraction": 0.020693,
                    "high_response_pixels": 31069,
                    "reliability": null,
                    "reliability_source": null
                  }
                }
              },
              {
                "candidate_id": "c6",
                "bbox_normalized_1000": [
                  351,
                  420,
                  459,
                  583
                ],
                "sources": [
                  "pim"
                ],
                "rank_score": 0.065156,
                "mean_response": 0.748569,
                "area_fraction": 0.007576,
                "high_response_pixels": 11375,
                "aligned_evidence": [
                  {
                    "expert": "pim",
                    "evidence_id": "E-760845eadc",
                    "panels": "PIM anomaly map"
                  }
                ],
                "per_source": {
                  "pim": {
                    "bbox_normalized_1000": [
                      351,
                      420,
                      459,
                      583
                    ],
                    "evidence_id": "E-760845eadc",
                    "mean_response": 0.748569,
                    "area_fraction": 0.007576,
                    "high_response_pixels": 11375,
                    "reliability": null,
                    "reliability_source": null
                  }
                }
              }
            ],
            "candidate_regions_note": "Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.",
            "visual_artifacts": [
              "traces/evidence/session_20261207_183425_ByteDance_Seedream_v4_ffa02efc72b4429f8edc00423/model_anomaly_map_E-760845eadc.png"
            ],
            "artifact_meaning": "Attached order: original crop, anomaly-map crop. This tool returns NO confidence map and NO image-level score; the two panels show the SAME original-image region at the same content size. If the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a second measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. For the SAME region, say what is visible in the original, what the anomaly response is there, and how that combination supports or limits the local conclusion. A bright anomaly is a candidate, not proof; do not assert a specific edit process from it. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The map is not a whole-image generation score."
          },
          "tool": "pim"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - probe（E-b996380041）：aigi_discriminator_score=0.999982（该值的方向：greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic）\n  - trufor（E-87da8f5618）：manipulation_anomaly_score=0.093642（该值的方向：below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment）\n  - pim（E-760845eadc）：pim_local_anomaly=None（该值的方向：no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：已测量（E-b996380041）\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-87da8f5618）\n  - pim：已测量（E-760845eadc）\n尚可调用（尚未尝试）：（无）。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 深判局部证据提示：本次 `pim` 返回主要候选 c4（bbox [497, 313, 873, 508]，来源 pim，平均响应 0.726，同区可靠性 不可用，高响应面积 4.7%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]"
        }
      ],
      "image_path": "dataset/mnw_div2k/Fake/ByteDance_Seedream_v4/ByteDance_Seedream_v4_ffa02efc72b4429f8edc00423.jpg",
      "source_image": "dataset/mnw_div2k/Fake/ByteDance_Seedream_v4/ByteDance_Seedream_v4_ffa02efc72b4429f8edc00423.jpg",
      "source_trace": "sft_data/deep_sft_v2_20261207/traces/forensic_sft_session_20261207_183425_ByteDance_Seedream_v4_ffa02efc72b4429f8edc00423.json",
      "evidence_summary": {
        "probe": {
          "score": 0.999982,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": null,
          "peak_normalized_1000": null,
          "high_response_fraction": null,
          "confidence_mean": null,
          "low_confidence_fraction": null
        },
        "trufor": {
          "score": 0.093642,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": 0.9722294807434082,
          "peak_normalized_1000": [
            893,
            829
          ],
          "high_response_fraction": 0.005773790494458653,
          "confidence_mean": 0.9718531751252986,
          "low_confidence_fraction": 0.006096147698209719
        },
        "pim": {
          "score": null,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": 0.9529411792755127,
          "peak_normalized_1000": [
            205,
            442
          ],
          "high_response_fraction": 0.07574461849957374,
          "confidence_mean": null,
          "low_confidence_fraction": null
        }
      },
      "assets": {
        "original": "assets/mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95/original.jpg",
        "mask": null,
        "mask_status": "not_applicable",
        "tools": {
          "probe": {
            "anomaly": null,
            "confidence": null,
            "region": null
          },
          "trufor": {
            "anomaly": "assets/mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95/trufor_anomaly.png",
            "confidence": "assets/mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95/trufor_confidence.png",
            "region": null
          },
          "pim": {
            "anomaly": "assets/mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95/pim_anomaly.png",
            "confidence": null,
            "region": null
          }
        },
        "offline_trufor": null,
        "trace": "traces/mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95.json",
        "missing": []
      },
      "offline": {
        "post_target": [],
        "final_verdict": {
          "verdict": "Fake",
          "verdict_status": "model_concluded",
          "certainty": "Medium",
          "verdict_schema": "certainty_v1",
          "request_mode": "deep",
          "local_followup_hints": [
            {
              "after_expert": "trufor_expert",
              "other_tools": [
                "pim"
              ]
            }
          ],
          "deep_local_evidence_hints": [
            {
              "note": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [847, 822, 901, 927]，来源 trufor，平均响应 0.771，同区可靠性 0.255，高响应面积 0.3%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]",
              "source": "trufor_expert",
              "tool": "trufor",
              "candidate_id": "c1",
              "bbox_normalized_1000": [
                847,
                822,
                901,
                927
              ],
              "sources": [
                "trufor"
              ],
              "mean_response": 0.771185,
              "reliability": 0.255074,
              "area_fraction": 0.002901,
              "other_candidates": 2,
              "followup_candidates": [],
              "followup_candidate_ids": []
            },
            {
              "note": "[System: 深判局部证据提示：本次 `pim` 返回主要候选 c4（bbox [497, 313, 873, 508]，来源 pim，平均响应 0.726，同区可靠性 不可用，高响应面积 4.7%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]",
              "source": "pim_expert",
              "tool": "pim",
              "candidate_id": "c4",
              "bbox_normalized_1000": [
                497,
                313,
                873,
                508
              ],
              "sources": [
                "pim"
              ],
              "mean_response": 0.726473,
              "reliability": null,
              "area_fraction": 0.047441,
              "other_candidates": 2,
              "followup_candidates": [],
              "followup_candidate_ids": []
            }
          ],
          "tool_status": {
            "measured": [
              {
                "tool": "probe",
                "source": "probe_dino_expert",
                "evidence_id": "E-b996380041"
              },
              {
                "tool": "trufor",
                "source": "trufor_expert",
                "evidence_id": "E-87da8f5618"
              },
              {
                "tool": "pim",
                "source": "pim_expert",
                "evidence_id": "E-760845eadc"
              }
            ],
            "failed": [],
            "not_called": [],
            "text": "工具状态：已测量 probe(E-b996380041)、trufor(E-87da8f5618)、pim(E-760845eadc)；失败 无；未调用 无。"
          },
          "report": "工具状态：已测量 probe(E-b996380041)、trufor(E-87da8f5618)、pim(E-760845eadc)；失败 无；未调用 无。 PROBE 高档支持总体 Fake；TruFor/PIM 的纹理响应未形成内容变化边界，局部 Not tampered。",
          "synthesis": "PROBE 高档大幅增强整图 AI 生成嫌疑，本案没有可核对的全局反证；TruFor 和 PIM 的热区只落在纹理/边缘，没有内容添加、删除或替换边界，局部 Not tampered，总体 Fake。",
          "local_manipulation": "Not tampered",
          "suspicious_regions": [],
          "primary_evidence": [
            "E-b996380041",
            "E-87da8f5618",
            "E-760845eadc"
          ],
          "policy_reason": "model_concluded",
          "policy_reasons": [
            "model_concluded"
          ],
          "model_candidate": "Fake",
          "evidence_check": {
            "status": "pass",
            "findings": [],
            "candidates": [],
            "same_region_check": {
              "status": "pass",
              "findings": []
            },
            "entry": "candidate",
            "caveat": "未命中不等于已证明忠实：检查只覆盖已定义的模式"
          },
          "coverage_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "certainty_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "synthesis_check": {
            "status": "pass",
            "feedback": null,
            "original_output": null,
            "remaining_missing": false
          },
          "conclusion": {
            "source": "candidate",
            "calls": [],
            "calls_executed": true,
            "verdict_parse": "ok"
          },
          "whole_image_generation": "Fake",
          "output_schema": "deep_overall_truth_v1",
          "whole_image_generation_semantics": "overall_truth"
        },
        "note": "v2 轨迹；目标轮之后的补测无。"
      },
      "missing": [],
      "controlled_watermark": false
    },
    {
      "sample_id": "mnw__Fake__Google_Imagen4__8e423fb__q95",
      "class": "high_probe_unedited_generated",
      "class_label": "高 PROBE 未编辑生成图",
      "dataset": "MNW",
      "source_id": "mnw__Fake__Google_Imagen4__8e423fb__q95",
      "truth": {
        "overall": "Fake",
        "source_whole": "AI-generated",
        "local": "Not tampered"
      },
      "controller_whole": "Fake",
      "target_action": "verdict",
      "target_kind": "final",
      "target_provenance": "new",
      "change_type": "new",
      "reason": "Brick wall with a Caution: Wet Paint sign; generated whole image, no local edit. PROBE 0.999791.",
      "target_text": "<reasoning>\nPROBE 的原始分数为 0.999791，位于 [0.8,1] 高档，大幅增强整图 AI 生成嫌疑。进入高档不等于必判 Fake；本案没有可核对的全局反证（不是用“画面自然”或局部低分来降权），因此总体仍判 Fake，certainty 取 Medium。TruFor 的局部分数为 0.238844；热区落在纹理/边缘，未形成内容添加、删除或替换的边界。PIM 同区热图也没有补出连贯的内容变化。局部编辑问题已有测量，结论为 Not tampered；总体 Fake 与局部 Not tampered 不矛盾。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Not tampered\", \"suspicious_regions\": [], \"certainty\": \"Medium\", \"primary_evidence\": [\"E-9cd887aa4a\", \"E-b917736e47\", \"E-c1abfaafad\"], \"report\": \"PROBE 高档支持总体 Fake；TruFor/PIM 的纹理响应未形成内容变化边界，局部 Not tampered。\", \"synthesis\": \"PROBE 高档大幅增强整图 AI 生成嫌疑，本案没有可核对的全局反证；TruFor 和 PIM 的热区只落在纹理/边缘，没有内容添加、删除或替换边界，局部 Not tampered，总体 Fake。\"}\n</verdict>",
      "target_verdict": {
        "verdict": "Fake",
        "local_manipulation": "Not tampered",
        "suspicious_regions": [],
        "certainty": "Medium",
        "primary_evidence": [
          "E-9cd887aa4a",
          "E-b917736e47",
          "E-c1abfaafad"
        ],
        "report": "PROBE 高档支持总体 Fake；TruFor/PIM 的纹理响应未形成内容变化边界，局部 Not tampered。",
        "synthesis": "PROBE 高档大幅增强整图 AI 生成嫌疑，本案没有可核对的全局反证；TruFor 和 PIM 的热区只落在纹理/边缘，没有内容添加、删除或替换边界，局部 Not tampered，总体 Fake。"
      },
      "before": [
        {
          "from": "user",
          "kind": "image",
          "text": "<image>\n请分析这张图像的真实性，并使用法证工具箱开展多轮质证。"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: none\nVisual Observation: 画面主体和纹理完整，先确认整图来源。\nSuspected Anomalies: 暂无明显内容变化；先测 PROBE。\nTool Target & Hypothesis: <call_probe></call_probe> —— 整图来源尚未测量。\n</planning>\n<call_probe></call_probe>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-9cd887aa4a\", \"expert\": \"probe\", \"capability\": \"whole_image_origin\", \"measurement\": \"aigi_discriminator_score\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"aigi_discriminator_score\", \"value\": 0.999791, \"range\": [0.0, 1.0], \"direction\": \"higher_is_fake\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"外部默认\", \"raw_band\": {\"label\": \"高\", \"english\": \"high\", \"range\": [0.8, 1.0], \"note\": \"仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。 原始分数 [0.8,1]：大幅增强整图 AI 生成嫌疑；可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；降权需可核对的全局反证或本案工具适用性问题。\"}, \"direction_for_this_value\": \"greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic\", \"measured_performance\": {\"validation\": \"C group independent validation\", \"auroc\": 0.986, \"note\": \"已在本项目验证数据上测得；是历史性能，不保证当前图像或目标数据上的表现。\"}}, \"reading\": \"AI 生成类预测概率 0.9998（外部判别器的原始输出，未经本地校准）。输入预处理：768×1408 → pad to ≥336 → 15 个 336² 滑窗 → 逐窗 logit 均值 → sigmoid。 Raw scores at or above the 0.5 threshold strengthen whole-image AI-generation suspicion; the upper bands can support overall Fake. A high-band score is not an automatic Fake verdict and not automatic High certainty; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. PROBE returns the model’s predicted probability for the AI-generated/fake class (official classification threshold 0.5; raw score and threshold are preserved). It is an image-level classifier output, NOT calibrated on this project’s target data: it is the detector's own uncalibrated output, never a calibrated probability of Real or Fake. Read the five raw_band bins: lower bins weaken whole-image AI-generation suspicion; the middle bin is near the discriminant threshold and is only a weak directional signal that cannot by itself support overall Fake; upper bins strengthen it. A sufficiently strong score can support overall Fake, but entering the high band is not an automatic Fake verdict and not automatic High certainty. Lower bins weaken suspicion but do not by themselves establish overall Real, and do not exclude local editing. Never report a low PROBE score as Real evidence. Natural appearance, a low local score, or an unmeasured local question does not cancel a strong global score; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. It is not a separate “whole image AI-generated” field and must not be copied into whole_image_generation; it locates nothing and does not decide local manipulation. One measurement is not a cross-expert comparison.\"}",
          "evidence": {
            "evidence_id": "E-9cd887aa4a",
            "expert": "probe",
            "capability": "whole_image_origin",
            "measurement": "aigi_discriminator_score",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "aigi_discriminator_score",
              "value": 0.999791,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_fake",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "外部默认",
              "raw_band": {
                "label": "高",
                "english": "high",
                "range": [
                  0.8,
                  1.0
                ],
                "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。 原始分数 [0.8,1]：大幅增强整图 AI 生成嫌疑；可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；降权需可核对的全局反证或本案工具适用性问题。"
              },
              "direction_for_this_value": "greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic",
              "measured_performance": {
                "validation": "C group independent validation",
                "auroc": 0.986,
                "note": "已在本项目验证数据上测得；是历史性能，不保证当前图像或目标数据上的表现。"
              }
            },
            "reading": "AI 生成类预测概率 0.9998（外部判别器的原始输出，未经本地校准）。输入预处理：768×1408 → pad to ≥336 → 15 个 336² 滑窗 → 逐窗 logit 均值 → sigmoid。 Raw scores at or above the 0.5 threshold strengthen whole-image AI-generation suspicion; the upper bands can support overall Fake. A high-band score is not an automatic Fake verdict and not automatic High certainty; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. PROBE returns the model’s predicted probability for the AI-generated/fake class (official classification threshold 0.5; raw score and threshold are preserved). It is an image-level classifier output, NOT calibrated on this project’s target data: it is the detector's own uncalibrated output, never a calibrated probability of Real or Fake. Read the five raw_band bins: lower bins weaken whole-image AI-generation suspicion; the middle bin is near the discriminant threshold and is only a weak directional signal that cannot by itself support overall Fake; upper bins strengthen it. A sufficiently strong score can support overall Fake, but entering the high band is not an automatic Fake verdict and not automatic High certainty. Lower bins weaken suspicion but do not by themselves establish overall Real, and do not exclude local editing. Never report a low PROBE score as Real evidence. Natural appearance, a low local score, or an unmeasured local question does not cancel a strong global score; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. It is not a separate “whole image AI-generated” field and must not be copied into whole_image_generation; it locates nothing and does not decide local manipulation. One measurement is not a cross-expert comparison."
          },
          "tool": "probe"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - probe（E-9cd887aa4a）：aigi_discriminator_score=0.999791（该值的方向：greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：已测量（E-9cd887aa4a）\n- 局部编辑与定位（local_manipulation）\n  - trufor：尚未测量\n  - pim：尚未测量\n尚可调用（尚未尝试）：trufor、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: none\nVisual Observation: PROBE 返回后，画面仍以自然纹理和结构为主；需要一位局部专家确认是否存在内容添加/删除/替换，而不是把纹理响应直接当成编辑。\nSuspected Anomalies: 局部问题尚未测量。\nTool Target & Hypothesis: <call_trufor></call_trufor> —— 检查局部异常响应和可靠性。\n</planning>\n<call_trufor></call_trufor>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-b917736e47\", \"expert\": \"trufor\", \"capability\": \"local_manipulation\", \"measurement\": \"manipulation_anomaly_score\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"manipulation_anomaly_score\", \"value\": 0.238844, \"range\": [0.0, 1.0], \"direction\": \"higher_is_local_manipulation\", \"direction_for_this_value\": \"below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"the local tool's fixed diagnostic threshold, not fitted as a probability\", \"raw_band\": {\"label\": \"较低\", \"english\": \"lower\", \"range\": [0.2, 0.4], \"note\": \"仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。\"}}, \"reading\": \"局部篡改检测分数 0.2388（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.\", \"map_coordinates\": {\"space\": \"original_image\", \"bbox_format\": \"[ymin, xmin, ymax, xmax]\", \"bbox_units\": \"normalized_0_1000\", \"note\": \"Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions.\"}, \"artifact_layout\": {\"original_crop\": {\"title\": \"Original image — high-response crop\", \"low_colour\": null, \"high_colour\": null, \"low_label\": \"SAME CROP\", \"high_label\": \"ORIGINAL\", \"content_area\": \"high-response inspection crop\", \"inspection_region_source\": \"anomaly_region\", \"region_normalized_1000\": [112, 125, 755, 861], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe.\"}, \"anomaly_map\": {\"title\": \"TruFor anomaly map — high-response crop\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW response (blue)\", \"high_label\": \"HIGH response (red)\", \"content_area\": \"high-response inspection crop\", \"inspection_region_source\": \"anomaly_region\", \"region_normalized_1000\": [112, 125, 755, 861], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe.\"}, \"confidence_map\": {\"title\": \"TruFor confidence map — high-response crop\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW reliability (blue)\", \"high_label\": \"HIGH reliability (red)\", \"content_area\": \"high-response inspection crop\", \"inspection_region_source\": \"anomaly_region\", \"region_normalized_1000\": [112, 125, 755, 861], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe.\"}}, \"candidate_regions\": [{\"candidate_id\": \"c1\", \"bbox_normalized_1000\": [349, 340, 438, 775], \"sources\": [\"trufor\"], \"rank_score\": 0.108606, \"mean_response\": 0.702655, \"area_fraction\": 0.023891, \"high_response_pixels\": 25834, \"reliability\": 0.500284, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-b917736e47\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [349, 340, 438, 775], \"evidence_id\": \"E-b917736e47\", \"mean_response\": 0.702655, \"area_fraction\": 0.023891, \"high_response_pixels\": 25834, \"reliability\": 0.500284, \"reliability_source\": \"trufor\"}}}, {\"candidate_id\": \"c2\", \"bbox_normalized_1000\": [454, 516, 532, 776], \"sources\": [\"trufor\"], \"rank_score\": 0.091189, \"mean_response\": 0.74952, \"area_fraction\": 0.014802, \"high_response_pixels\": 16006, \"reliability\": 0.458854, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-b917736e47\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [454, 516, 532, 776], \"evidence_id\": \"E-b917736e47\", \"mean_response\": 0.74952, \"area_fraction\": 0.014802, \"high_response_pixels\": 16006, \"reliability\": 0.458854, \"reliability_source\": \"trufor\"}}}, {\"candidate_id\": \"c3\", \"bbox_normalized_1000\": [462, 350, 536, 477], \"sources\": [\"trufor\"], \"rank_score\": 0.049008, \"mean_response\": 0.647846, \"area_fraction\": 0.005723, \"high_response_pixels\": 6188, \"reliability\": 0.538655, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-b917736e47\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [462, 350, 536, 477], \"evidence_id\": \"E-b917736e47\", \"mean_response\": 0.647846, \"area_fraction\": 0.005723, \"high_response_pixels\": 6188, \"reliability\": 0.538655, \"reliability_source\": \"trufor\"}}}], \"candidate_regions_note\": \"Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.\", \"visual_artifacts\": [\"traces/evidence/session_20261207_183441_Google_Imagen4_8e423fb379e2406c8884a9163/model_anomaly_map_E-b917736e47.png\", \"traces/evidence/session_20261207_183441_Google_Imagen4_8e423fb379e2406c8884a9163/model_confidence_map_E-b917736e47.png\"], \"artifact_meaning\": \"Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability.\"}",
          "evidence": {
            "evidence_id": "E-b917736e47",
            "expert": "trufor",
            "capability": "local_manipulation",
            "measurement": "manipulation_anomaly_score",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "manipulation_anomaly_score",
              "value": 0.238844,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_local_manipulation",
              "direction_for_this_value": "below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "the local tool's fixed diagnostic threshold, not fitted as a probability",
              "raw_band": {
                "label": "较低",
                "english": "lower",
                "range": [
                  0.2,
                  0.4
                ],
                "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。"
              }
            },
            "reading": "局部篡改检测分数 0.2388（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.",
            "map_coordinates": {
              "space": "original_image",
              "bbox_format": "[ymin, xmin, ymax, xmax]",
              "bbox_units": "normalized_0_1000",
              "note": "Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions."
            },
            "artifact_layout": {
              "original_crop": {
                "title": "Original image — high-response crop",
                "low_colour": null,
                "high_colour": null,
                "low_label": "SAME CROP",
                "high_label": "ORIGINAL",
                "content_area": "high-response inspection crop",
                "inspection_region_source": "anomaly_region",
                "region_normalized_1000": [
                  112,
                  125,
                  755,
                  861
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe."
              },
              "anomaly_map": {
                "title": "TruFor anomaly map — high-response crop",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW response (blue)",
                "high_label": "HIGH response (red)",
                "content_area": "high-response inspection crop",
                "inspection_region_source": "anomaly_region",
                "region_normalized_1000": [
                  112,
                  125,
                  755,
                  861
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe."
              },
              "confidence_map": {
                "title": "TruFor confidence map — high-response crop",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW reliability (blue)",
                "high_label": "HIGH reliability (red)",
                "content_area": "high-response inspection crop",
                "inspection_region_source": "anomaly_region",
                "region_normalized_1000": [
                  112,
                  125,
                  755,
                  861
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe."
              }
            },
            "candidate_regions": [
              {
                "candidate_id": "c1",
                "bbox_normalized_1000": [
                  349,
                  340,
                  438,
                  775
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.108606,
                "mean_response": 0.702655,
                "area_fraction": 0.023891,
                "high_response_pixels": 25834,
                "reliability": 0.500284,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-b917736e47",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      349,
                      340,
                      438,
                      775
                    ],
                    "evidence_id": "E-b917736e47",
                    "mean_response": 0.702655,
                    "area_fraction": 0.023891,
                    "high_response_pixels": 25834,
                    "reliability": 0.500284,
                    "reliability_source": "trufor"
                  }
                }
              },
              {
                "candidate_id": "c2",
                "bbox_normalized_1000": [
                  454,
                  516,
                  532,
                  776
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.091189,
                "mean_response": 0.74952,
                "area_fraction": 0.014802,
                "high_response_pixels": 16006,
                "reliability": 0.458854,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-b917736e47",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      454,
                      516,
                      532,
                      776
                    ],
                    "evidence_id": "E-b917736e47",
                    "mean_response": 0.74952,
                    "area_fraction": 0.014802,
                    "high_response_pixels": 16006,
                    "reliability": 0.458854,
                    "reliability_source": "trufor"
                  }
                }
              },
              {
                "candidate_id": "c3",
                "bbox_normalized_1000": [
                  462,
                  350,
                  536,
                  477
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.049008,
                "mean_response": 0.647846,
                "area_fraction": 0.005723,
                "high_response_pixels": 6188,
                "reliability": 0.538655,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-b917736e47",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      462,
                      350,
                      536,
                      477
                    ],
                    "evidence_id": "E-b917736e47",
                    "mean_response": 0.647846,
                    "area_fraction": 0.005723,
                    "high_response_pixels": 6188,
                    "reliability": 0.538655,
                    "reliability_source": "trufor"
                  }
                }
              }
            ],
            "candidate_regions_note": "Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.",
            "visual_artifacts": [
              "traces/evidence/session_20261207_183441_Google_Imagen4_8e423fb379e2406c8884a9163/model_anomaly_map_E-b917736e47.png",
              "traces/evidence/session_20261207_183441_Google_Imagen4_8e423fb379e2406c8884a9163/model_confidence_map_E-b917736e47.png"
            ],
            "artifact_meaning": "Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability."
          },
          "tool": "trufor"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - probe（E-9cd887aa4a）：aigi_discriminator_score=0.999791（该值的方向：greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic）\n  - trufor（E-b917736e47）：manipulation_anomaly_score=0.238844（该值的方向：below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：已测量（E-9cd887aa4a）\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-b917736e47）\n  - pim：尚未测量\n尚可调用（尚未尝试）：pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [349, 340, 438, 775]，来源 trufor，平均响应 0.703，同区可靠性 0.500，高响应面积 2.4%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: none\nVisual Observation: TruFor 已返回；热区主要落在纹理/边缘，没有形成可描述的内容替换边界。再用 PIM 补一张异常热图，确认同一区域是否有内容变化。\nSuspected Anomalies: 局部疑点仍未解决。\nTool Target & Hypothesis: <call_pim></call_pim> —— 复核 TruFor 热区，PIM 只返回热图。\n</planning>\n<call_pim></call_pim>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-c1abfaafad\", \"expert\": \"pim\", \"capability\": \"local_manipulation\", \"measurement\": \"pim_local_anomaly\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"pim_local_anomaly\", \"value\": null, \"range\": [0.0, 1.0], \"direction\": \"higher_is_local_manipulation\", \"direction_for_this_value\": \"no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"the local tool's fixed diagnostic threshold, not fitted as a probability\", \"raw_band\": null}, \"reading\": \"PIM 局部异常热图：高响应面积 0.1924，峰值 0.9922；该工具没有图级分数。 This local capability returns a local anomaly heatmap and high-response region ONLY; it has NO image-level score and NO confidence map. A bright region is a local candidate, not proof; check it against the original content. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.\", \"map_coordinates\": {\"space\": \"original_image\", \"bbox_format\": \"[ymin, xmin, ymax, xmax]\", \"bbox_units\": \"normalized_0_1000\", \"note\": \"Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions.\"}, \"artifact_layout\": {\"original_crop\": {\"title\": \"Original image — high-response crop\", \"low_colour\": null, \"high_colour\": null, \"low_label\": \"SAME CROP\", \"high_label\": \"ORIGINAL\", \"content_area\": \"high-response inspection crop\", \"inspection_region_source\": \"anomaly_region\", \"region_normalized_1000\": [241, 125, 618, 1000], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe.\"}, \"anomaly_map\": {\"title\": \"PIM anomaly map — high-response crop\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW response (blue)\", \"high_label\": \"HIGH response (red)\", \"content_area\": \"high-response inspection crop\", \"inspection_region_source\": \"anomaly_region\", \"region_normalized_1000\": [241, 125, 618, 1000], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe.\"}}, \"candidate_regions\": [{\"candidate_id\": \"c4\", \"bbox_normalized_1000\": [299, 156, 601, 844], \"sources\": [\"pim\"], \"rank_score\": 0.396734, \"mean_response\": 0.910337, \"area_fraction\": 0.18993, \"high_response_pixels\": 205380, \"aligned_evidence\": [{\"expert\": \"pim\", \"evidence_id\": \"E-c1abfaafad\", \"panels\": \"PIM anomaly map\"}], \"per_source\": {\"pim\": {\"bbox_normalized_1000\": [299, 156, 601, 844], \"evidence_id\": \"E-c1abfaafad\", \"mean_response\": 0.910337, \"area_fraction\": 0.18993, \"high_response_pixels\": 205380, \"reliability\": null, \"reliability_source\": null}}}, {\"candidate_id\": \"c1\", \"bbox_normalized_1000\": [349, 340, 438, 775], \"sources\": [\"trufor\"], \"rank_score\": 0.108606, \"mean_response\": 0.702655, \"area_fraction\": 0.023891, \"high_response_pixels\": 25834, \"reliability\": 0.500284, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-b917736e47\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [349, 340, 438, 775], \"evidence_id\": \"E-b917736e47\", \"mean_response\": 0.702655, \"area_fraction\": 0.023891, \"high_response_pixels\": 25834, \"reliability\": 0.500284, \"reliability_source\": \"trufor\"}}}, {\"candidate_id\": \"c2\", \"bbox_normalized_1000\": [454, 516, 532, 776], \"sources\": [\"trufor\"], \"rank_score\": 0.091189, \"mean_response\": 0.74952, \"area_fraction\": 0.014802, \"high_response_pixels\": 16006, \"reliability\": 0.458854, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-b917736e47\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [454, 516, 532, 776], \"evidence_id\": \"E-b917736e47\", \"mean_response\": 0.74952, \"area_fraction\": 0.014802, \"high_response_pixels\": 16006, \"reliability\": 0.458854, \"reliability_source\": \"trufor\"}}}], \"candidate_regions_note\": \"Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.\", \"visual_artifacts\": [\"traces/evidence/session_20261207_183441_Google_Imagen4_8e423fb379e2406c8884a9163/model_anomaly_map_E-c1abfaafad.png\"], \"artifact_meaning\": \"Attached order: original crop, anomaly-map crop. This tool returns NO confidence map and NO image-level score; the two panels show the SAME original-image region at the same content size. If the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a second measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. For the SAME region, say what is visible in the original, what the anomaly response is there, and how that combination supports or limits the local conclusion. A bright anomaly is a candidate, not proof; do not assert a specific edit process from it. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The map is not a whole-image generation score.\"}",
          "evidence": {
            "evidence_id": "E-c1abfaafad",
            "expert": "pim",
            "capability": "local_manipulation",
            "measurement": "pim_local_anomaly",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "pim_local_anomaly",
              "value": null,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_local_manipulation",
              "direction_for_this_value": "no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "the local tool's fixed diagnostic threshold, not fitted as a probability",
              "raw_band": null
            },
            "reading": "PIM 局部异常热图：高响应面积 0.1924，峰值 0.9922；该工具没有图级分数。 This local capability returns a local anomaly heatmap and high-response region ONLY; it has NO image-level score and NO confidence map. A bright region is a local candidate, not proof; check it against the original content. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.",
            "map_coordinates": {
              "space": "original_image",
              "bbox_format": "[ymin, xmin, ymax, xmax]",
              "bbox_units": "normalized_0_1000",
              "note": "Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions."
            },
            "artifact_layout": {
              "original_crop": {
                "title": "Original image — high-response crop",
                "low_colour": null,
                "high_colour": null,
                "low_label": "SAME CROP",
                "high_label": "ORIGINAL",
                "content_area": "high-response inspection crop",
                "inspection_region_source": "anomaly_region",
                "region_normalized_1000": [
                  241,
                  125,
                  618,
                  1000
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe."
              },
              "anomaly_map": {
                "title": "PIM anomaly map — high-response crop",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW response (blue)",
                "high_label": "HIGH response (red)",
                "content_area": "high-response inspection crop",
                "inspection_region_source": "anomaly_region",
                "region_normalized_1000": [
                  241,
                  125,
                  618,
                  1000
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe."
              }
            },
            "candidate_regions": [
              {
                "candidate_id": "c4",
                "bbox_normalized_1000": [
                  299,
                  156,
                  601,
                  844
                ],
                "sources": [
                  "pim"
                ],
                "rank_score": 0.396734,
                "mean_response": 0.910337,
                "area_fraction": 0.18993,
                "high_response_pixels": 205380,
                "aligned_evidence": [
                  {
                    "expert": "pim",
                    "evidence_id": "E-c1abfaafad",
                    "panels": "PIM anomaly map"
                  }
                ],
                "per_source": {
                  "pim": {
                    "bbox_normalized_1000": [
                      299,
                      156,
                      601,
                      844
                    ],
                    "evidence_id": "E-c1abfaafad",
                    "mean_response": 0.910337,
                    "area_fraction": 0.18993,
                    "high_response_pixels": 205380,
                    "reliability": null,
                    "reliability_source": null
                  }
                }
              },
              {
                "candidate_id": "c1",
                "bbox_normalized_1000": [
                  349,
                  340,
                  438,
                  775
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.108606,
                "mean_response": 0.702655,
                "area_fraction": 0.023891,
                "high_response_pixels": 25834,
                "reliability": 0.500284,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-b917736e47",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      349,
                      340,
                      438,
                      775
                    ],
                    "evidence_id": "E-b917736e47",
                    "mean_response": 0.702655,
                    "area_fraction": 0.023891,
                    "high_response_pixels": 25834,
                    "reliability": 0.500284,
                    "reliability_source": "trufor"
                  }
                }
              },
              {
                "candidate_id": "c2",
                "bbox_normalized_1000": [
                  454,
                  516,
                  532,
                  776
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.091189,
                "mean_response": 0.74952,
                "area_fraction": 0.014802,
                "high_response_pixels": 16006,
                "reliability": 0.458854,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-b917736e47",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      454,
                      516,
                      532,
                      776
                    ],
                    "evidence_id": "E-b917736e47",
                    "mean_response": 0.74952,
                    "area_fraction": 0.014802,
                    "high_response_pixels": 16006,
                    "reliability": 0.458854,
                    "reliability_source": "trufor"
                  }
                }
              }
            ],
            "candidate_regions_note": "Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.",
            "visual_artifacts": [
              "traces/evidence/session_20261207_183441_Google_Imagen4_8e423fb379e2406c8884a9163/model_anomaly_map_E-c1abfaafad.png"
            ],
            "artifact_meaning": "Attached order: original crop, anomaly-map crop. This tool returns NO confidence map and NO image-level score; the two panels show the SAME original-image region at the same content size. If the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a second measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. For the SAME region, say what is visible in the original, what the anomaly response is there, and how that combination supports or limits the local conclusion. A bright anomaly is a candidate, not proof; do not assert a specific edit process from it. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The map is not a whole-image generation score."
          },
          "tool": "pim"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - probe（E-9cd887aa4a）：aigi_discriminator_score=0.999791（该值的方向：greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic）\n  - trufor（E-b917736e47）：manipulation_anomaly_score=0.238844（该值的方向：below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment）\n  - pim（E-c1abfaafad）：pim_local_anomaly=None（该值的方向：no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：已测量（E-9cd887aa4a）\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-b917736e47）\n  - pim：已测量（E-c1abfaafad）\n尚可调用（尚未尝试）：（无）。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 深判局部证据提示：本次 `pim` 返回主要候选 c4（bbox [299, 156, 601, 844]，来源 pim，平均响应 0.910，同区可靠性 不可用，高响应面积 19.0%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]"
        }
      ],
      "image_path": "dataset/mnw_div2k/Fake/Google_Imagen4/Google_Imagen4_8e423fb379e2406c8884a9163.jpg",
      "source_image": "dataset/mnw_div2k/Fake/Google_Imagen4/Google_Imagen4_8e423fb379e2406c8884a9163.jpg",
      "source_trace": "sft_data/deep_sft_v2_20261207/traces/forensic_sft_session_20261207_183441_Google_Imagen4_8e423fb379e2406c8884a9163.json",
      "evidence_summary": {
        "probe": {
          "score": 0.999791,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": null,
          "peak_normalized_1000": null,
          "high_response_fraction": null,
          "confidence_mean": null,
          "low_confidence_fraction": null
        },
        "trufor": {
          "score": 0.238844,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": 0.9908937215805054,
          "peak_normalized_1000": [
            493,
            757
          ],
          "high_response_fraction": 0.052892511541193184,
          "confidence_mean": 0.9314369049695594,
          "low_confidence_fraction": 0.031004934599905304
        },
        "pim": {
          "score": null,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": 0.9921568632125854,
          "peak_normalized_1000": [
            463,
            416
          ],
          "high_response_fraction": 0.19235969312263257,
          "confidence_mean": null,
          "low_confidence_fraction": null
        }
      },
      "assets": {
        "original": "assets/mnw__Fake__Google_Imagen4__8e423fb__q95/original.jpg",
        "mask": null,
        "mask_status": "not_applicable",
        "tools": {
          "probe": {
            "anomaly": null,
            "confidence": null,
            "region": null
          },
          "trufor": {
            "anomaly": "assets/mnw__Fake__Google_Imagen4__8e423fb__q95/trufor_anomaly.png",
            "confidence": "assets/mnw__Fake__Google_Imagen4__8e423fb__q95/trufor_confidence.png",
            "region": null
          },
          "pim": {
            "anomaly": "assets/mnw__Fake__Google_Imagen4__8e423fb__q95/pim_anomaly.png",
            "confidence": null,
            "region": null
          }
        },
        "offline_trufor": null,
        "trace": "traces/mnw__Fake__Google_Imagen4__8e423fb__q95.json",
        "missing": []
      },
      "offline": {
        "post_target": [],
        "final_verdict": {
          "verdict": "Fake",
          "verdict_status": "model_concluded",
          "certainty": "Medium",
          "verdict_schema": "certainty_v1",
          "request_mode": "deep",
          "local_followup_hints": [
            {
              "after_expert": "trufor_expert",
              "other_tools": [
                "pim"
              ]
            }
          ],
          "deep_local_evidence_hints": [
            {
              "note": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [349, 340, 438, 775]，来源 trufor，平均响应 0.703，同区可靠性 0.500，高响应面积 2.4%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]",
              "source": "trufor_expert",
              "tool": "trufor",
              "candidate_id": "c1",
              "bbox_normalized_1000": [
                349,
                340,
                438,
                775
              ],
              "sources": [
                "trufor"
              ],
              "mean_response": 0.702655,
              "reliability": 0.500284,
              "area_fraction": 0.023891,
              "other_candidates": 2,
              "followup_candidates": [],
              "followup_candidate_ids": []
            },
            {
              "note": "[System: 深判局部证据提示：本次 `pim` 返回主要候选 c4（bbox [299, 156, 601, 844]，来源 pim，平均响应 0.910，同区可靠性 不可用，高响应面积 19.0%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]",
              "source": "pim_expert",
              "tool": "pim",
              "candidate_id": "c4",
              "bbox_normalized_1000": [
                299,
                156,
                601,
                844
              ],
              "sources": [
                "pim"
              ],
              "mean_response": 0.910337,
              "reliability": null,
              "area_fraction": 0.18993,
              "other_candidates": 2,
              "followup_candidates": [],
              "followup_candidate_ids": []
            }
          ],
          "tool_status": {
            "measured": [
              {
                "tool": "probe",
                "source": "probe_dino_expert",
                "evidence_id": "E-9cd887aa4a"
              },
              {
                "tool": "trufor",
                "source": "trufor_expert",
                "evidence_id": "E-b917736e47"
              },
              {
                "tool": "pim",
                "source": "pim_expert",
                "evidence_id": "E-c1abfaafad"
              }
            ],
            "failed": [],
            "not_called": [],
            "text": "工具状态：已测量 probe(E-9cd887aa4a)、trufor(E-b917736e47)、pim(E-c1abfaafad)；失败 无；未调用 无。"
          },
          "report": "工具状态：已测量 probe(E-9cd887aa4a)、trufor(E-b917736e47)、pim(E-c1abfaafad)；失败 无；未调用 无。 PROBE 高档支持总体 Fake；TruFor/PIM 的纹理响应未形成内容变化边界，局部 Not tampered。",
          "synthesis": "PROBE 高档大幅增强整图 AI 生成嫌疑，本案没有可核对的全局反证；TruFor 和 PIM 的热区只落在纹理/边缘，没有内容添加、删除或替换边界，局部 Not tampered，总体 Fake。",
          "local_manipulation": "Not tampered",
          "suspicious_regions": [],
          "primary_evidence": [
            "E-9cd887aa4a",
            "E-b917736e47",
            "E-c1abfaafad"
          ],
          "policy_reason": "model_concluded",
          "policy_reasons": [
            "model_concluded"
          ],
          "model_candidate": "Fake",
          "evidence_check": {
            "status": "pass",
            "findings": [],
            "candidates": [],
            "same_region_check": {
              "status": "pass",
              "findings": []
            },
            "entry": "candidate",
            "caveat": "未命中不等于已证明忠实：检查只覆盖已定义的模式"
          },
          "coverage_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "certainty_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "synthesis_check": {
            "status": "pass",
            "feedback": null,
            "original_output": null,
            "remaining_missing": false
          },
          "conclusion": {
            "source": "candidate",
            "calls": [],
            "calls_executed": true,
            "verdict_parse": "ok"
          },
          "whole_image_generation": "Fake",
          "output_schema": "deep_overall_truth_v1",
          "whole_image_generation_semantics": "overall_truth"
        },
        "note": "v2 轨迹；目标轮之后的补测无。"
      },
      "missing": [],
      "controlled_watermark": false
    },
    {
      "sample_id": "mnw__Fake__Midjourney_v7__b8114c6__q95",
      "class": "high_probe_unedited_generated",
      "class_label": "高 PROBE 未编辑生成图",
      "dataset": "MNW",
      "source_id": "mnw__Fake__Midjourney_v7__b8114c6__q95",
      "truth": {
        "overall": "Fake",
        "source_whole": "AI-generated",
        "local": "Not tampered"
      },
      "controller_whole": "Fake",
      "target_action": "verdict",
      "target_kind": "final",
      "target_provenance": "new",
      "change_type": "new",
      "reason": "People walking up outdoor stairs; generated whole image, no local edit. PROBE 0.999773.",
      "target_text": "<reasoning>\nPROBE 的原始分数为 0.999773，位于 [0.8,1] 高档，大幅增强整图 AI 生成嫌疑。进入高档不等于必判 Fake；本案没有可核对的全局反证（不是用“画面自然”或局部低分来降权），因此总体仍判 Fake，certainty 取 Medium。TruFor 的局部分数为 0.077663；热区落在纹理/边缘，未形成内容添加、删除或替换的边界。PIM 同区热图也没有补出连贯的内容变化。局部编辑问题已有测量，结论为 Not tampered；总体 Fake 与局部 Not tampered 不矛盾。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Not tampered\", \"suspicious_regions\": [], \"certainty\": \"Medium\", \"primary_evidence\": [\"E-9cd887aa4a\", \"E-764ca86859\", \"E-3d1d25532f\"], \"report\": \"PROBE 高档支持总体 Fake；TruFor/PIM 的纹理响应未形成内容变化边界，局部 Not tampered。\", \"synthesis\": \"PROBE 高档大幅增强整图 AI 生成嫌疑，本案没有可核对的全局反证；TruFor 和 PIM 的热区只落在纹理/边缘，没有内容添加、删除或替换边界，局部 Not tampered，总体 Fake。\"}\n</verdict>",
      "target_verdict": {
        "verdict": "Fake",
        "local_manipulation": "Not tampered",
        "suspicious_regions": [],
        "certainty": "Medium",
        "primary_evidence": [
          "E-9cd887aa4a",
          "E-764ca86859",
          "E-3d1d25532f"
        ],
        "report": "PROBE 高档支持总体 Fake；TruFor/PIM 的纹理响应未形成内容变化边界，局部 Not tampered。",
        "synthesis": "PROBE 高档大幅增强整图 AI 生成嫌疑，本案没有可核对的全局反证；TruFor 和 PIM 的热区只落在纹理/边缘，没有内容添加、删除或替换边界，局部 Not tampered，总体 Fake。"
      },
      "before": [
        {
          "from": "user",
          "kind": "image",
          "text": "<image>\n请分析这张图像的真实性，并使用法证工具箱开展多轮质证。"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: none\nVisual Observation: 画面主体和纹理完整，先确认整图来源。\nSuspected Anomalies: 暂无明显内容变化；先测 PROBE。\nTool Target & Hypothesis: <call_probe></call_probe> —— 整图来源尚未测量。\n</planning>\n<call_probe></call_probe>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-9cd887aa4a\", \"expert\": \"probe\", \"capability\": \"whole_image_origin\", \"measurement\": \"aigi_discriminator_score\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"aigi_discriminator_score\", \"value\": 0.999773, \"range\": [0.0, 1.0], \"direction\": \"higher_is_fake\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"外部默认\", \"raw_band\": {\"label\": \"高\", \"english\": \"high\", \"range\": [0.8, 1.0], \"note\": \"仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。 原始分数 [0.8,1]：大幅增强整图 AI 生成嫌疑；可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；降权需可核对的全局反证或本案工具适用性问题。\"}, \"direction_for_this_value\": \"greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic\", \"measured_performance\": {\"validation\": \"C group independent validation\", \"auroc\": 0.986, \"note\": \"已在本项目验证数据上测得；是历史性能，不保证当前图像或目标数据上的表现。\"}}, \"reading\": \"AI 生成类预测概率 0.9998（外部判别器的原始输出，未经本地校准）。输入预处理：1200×992 → pad to ≥336 → 12 个 336² 滑窗 → 逐窗 logit 均值 → sigmoid。 Raw scores at or above the 0.5 threshold strengthen whole-image AI-generation suspicion; the upper bands can support overall Fake. A high-band score is not an automatic Fake verdict and not automatic High certainty; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. PROBE returns the model’s predicted probability for the AI-generated/fake class (official classification threshold 0.5; raw score and threshold are preserved). It is an image-level classifier output, NOT calibrated on this project’s target data: it is the detector's own uncalibrated output, never a calibrated probability of Real or Fake. Read the five raw_band bins: lower bins weaken whole-image AI-generation suspicion; the middle bin is near the discriminant threshold and is only a weak directional signal that cannot by itself support overall Fake; upper bins strengthen it. A sufficiently strong score can support overall Fake, but entering the high band is not an automatic Fake verdict and not automatic High certainty. Lower bins weaken suspicion but do not by themselves establish overall Real, and do not exclude local editing. Never report a low PROBE score as Real evidence. Natural appearance, a low local score, or an unmeasured local question does not cancel a strong global score; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. It is not a separate “whole image AI-generated” field and must not be copied into whole_image_generation; it locates nothing and does not decide local manipulation. One measurement is not a cross-expert comparison.\"}",
          "evidence": {
            "evidence_id": "E-9cd887aa4a",
            "expert": "probe",
            "capability": "whole_image_origin",
            "measurement": "aigi_discriminator_score",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "aigi_discriminator_score",
              "value": 0.999773,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_fake",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "外部默认",
              "raw_band": {
                "label": "高",
                "english": "high",
                "range": [
                  0.8,
                  1.0
                ],
                "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。 原始分数 [0.8,1]：大幅增强整图 AI 生成嫌疑；可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；降权需可核对的全局反证或本案工具适用性问题。"
              },
              "direction_for_this_value": "greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic",
              "measured_performance": {
                "validation": "C group independent validation",
                "auroc": 0.986,
                "note": "已在本项目验证数据上测得；是历史性能，不保证当前图像或目标数据上的表现。"
              }
            },
            "reading": "AI 生成类预测概率 0.9998（外部判别器的原始输出，未经本地校准）。输入预处理：1200×992 → pad to ≥336 → 12 个 336² 滑窗 → 逐窗 logit 均值 → sigmoid。 Raw scores at or above the 0.5 threshold strengthen whole-image AI-generation suspicion; the upper bands can support overall Fake. A high-band score is not an automatic Fake verdict and not automatic High certainty; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. PROBE returns the model’s predicted probability for the AI-generated/fake class (official classification threshold 0.5; raw score and threshold are preserved). It is an image-level classifier output, NOT calibrated on this project’s target data: it is the detector's own uncalibrated output, never a calibrated probability of Real or Fake. Read the five raw_band bins: lower bins weaken whole-image AI-generation suspicion; the middle bin is near the discriminant threshold and is only a weak directional signal that cannot by itself support overall Fake; upper bins strengthen it. A sufficiently strong score can support overall Fake, but entering the high band is not an automatic Fake verdict and not automatic High certainty. Lower bins weaken suspicion but do not by themselves establish overall Real, and do not exclude local editing. Never report a low PROBE score as Real evidence. Natural appearance, a low local score, or an unmeasured local question does not cancel a strong global score; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. It is not a separate “whole image AI-generated” field and must not be copied into whole_image_generation; it locates nothing and does not decide local manipulation. One measurement is not a cross-expert comparison."
          },
          "tool": "probe"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - probe（E-9cd887aa4a）：aigi_discriminator_score=0.999773（该值的方向：greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：已测量（E-9cd887aa4a）\n- 局部编辑与定位（local_manipulation）\n  - trufor：尚未测量\n  - pim：尚未测量\n尚可调用（尚未尝试）：trufor、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: none\nVisual Observation: PROBE 返回后，画面仍以自然纹理和结构为主；需要一位局部专家确认是否存在内容添加/删除/替换，而不是把纹理响应直接当成编辑。\nSuspected Anomalies: 局部问题尚未测量。\nTool Target & Hypothesis: <call_trufor></call_trufor> —— 检查局部异常响应和可靠性。\n</planning>\n<call_trufor></call_trufor>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-764ca86859\", \"expert\": \"trufor\", \"capability\": \"local_manipulation\", \"measurement\": \"manipulation_anomaly_score\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"manipulation_anomaly_score\", \"value\": 0.077663, \"range\": [0.0, 1.0], \"direction\": \"higher_is_local_manipulation\", \"direction_for_this_value\": \"below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"the local tool's fixed diagnostic threshold, not fitted as a probability\", \"raw_band\": {\"label\": \"低\", \"english\": \"low\", \"range\": [0.0, 0.2], \"note\": \"仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。\"}}, \"reading\": \"局部篡改检测分数 0.0777（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.\", \"map_coordinates\": {\"space\": \"original_image\", \"bbox_format\": \"[ymin, xmin, ymax, xmax]\", \"bbox_units\": \"normalized_0_1000\", \"note\": \"Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions.\"}, \"artifact_layout\": {\"original_crop\": {\"title\": \"Original image — high-response crop\", \"low_colour\": null, \"high_colour\": null, \"low_label\": \"SAME CROP\", \"high_label\": \"ORIGINAL\", \"content_area\": \"high-response inspection crop\", \"inspection_region_source\": \"anomaly_region\", \"region_normalized_1000\": [204, 47, 388, 815], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe.\"}, \"anomaly_map\": {\"title\": \"TruFor anomaly map — high-response crop\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW response (blue)\", \"high_label\": \"HIGH response (red)\", \"content_area\": \"high-response inspection crop\", \"inspection_region_source\": \"anomaly_region\", \"region_normalized_1000\": [204, 47, 388, 815], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe.\"}, \"confidence_map\": {\"title\": \"TruFor confidence map — high-response crop\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW reliability (blue)\", \"high_label\": \"HIGH reliability (red)\", \"content_area\": \"high-response inspection crop\", \"inspection_region_source\": \"anomaly_region\", \"region_normalized_1000\": [204, 47, 388, 815], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe.\"}}, \"candidate_regions\": [{\"candidate_id\": \"c1\", \"bbox_normalized_1000\": [245, 130, 285, 238], \"sources\": [\"trufor\"], \"rank_score\": 0.038862, \"mean_response\": 0.749653, \"area_fraction\": 0.002687, \"high_response_pixels\": 3199, \"reliability\": 0.332581, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-764ca86859\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [245, 130, 285, 238], \"evidence_id\": \"E-764ca86859\", \"mean_response\": 0.749653, \"area_fraction\": 0.002687, \"high_response_pixels\": 3199, \"reliability\": 0.332581, \"reliability_source\": \"trufor\"}}}, {\"candidate_id\": \"c2\", \"bbox_normalized_1000\": [212, 53, 265, 102], \"sources\": [\"trufor\"], \"rank_score\": 0.032291, \"mean_response\": 0.820006, \"area_fraction\": 0.001551, \"high_response_pixels\": 1846, \"reliability\": 0.219845, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-764ca86859\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [212, 53, 265, 102], \"evidence_id\": \"E-764ca86859\", \"mean_response\": 0.820006, \"area_fraction\": 0.001551, \"high_response_pixels\": 1846, \"reliability\": 0.219845, \"reliability_source\": \"trufor\"}}}, {\"candidate_id\": \"c3\", \"bbox_normalized_1000\": [355, 776, 373, 808], \"sources\": [\"trufor\"], \"rank_score\": 0.010853, \"mean_response\": 0.560054, \"area_fraction\": 0.000376, \"high_response_pixels\": 447, \"reliability\": 0.268147, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-764ca86859\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [355, 776, 373, 808], \"evidence_id\": \"E-764ca86859\", \"mean_response\": 0.560054, \"area_fraction\": 0.000376, \"high_response_pixels\": 447, \"reliability\": 0.268147, \"reliability_source\": \"trufor\"}}}], \"candidate_regions_note\": \"Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.\", \"visual_artifacts\": [\"traces/evidence/session_20261207_183454_Midjourney_v7_b8114c6e2d8f4214bfedbc1d2/model_anomaly_map_E-764ca86859.png\", \"traces/evidence/session_20261207_183454_Midjourney_v7_b8114c6e2d8f4214bfedbc1d2/model_confidence_map_E-764ca86859.png\"], \"artifact_meaning\": \"Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability.\"}",
          "evidence": {
            "evidence_id": "E-764ca86859",
            "expert": "trufor",
            "capability": "local_manipulation",
            "measurement": "manipulation_anomaly_score",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "manipulation_anomaly_score",
              "value": 0.077663,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_local_manipulation",
              "direction_for_this_value": "below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "the local tool's fixed diagnostic threshold, not fitted as a probability",
              "raw_band": {
                "label": "低",
                "english": "low",
                "range": [
                  0.0,
                  0.2
                ],
                "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。"
              }
            },
            "reading": "局部篡改检测分数 0.0777（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.",
            "map_coordinates": {
              "space": "original_image",
              "bbox_format": "[ymin, xmin, ymax, xmax]",
              "bbox_units": "normalized_0_1000",
              "note": "Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions."
            },
            "artifact_layout": {
              "original_crop": {
                "title": "Original image — high-response crop",
                "low_colour": null,
                "high_colour": null,
                "low_label": "SAME CROP",
                "high_label": "ORIGINAL",
                "content_area": "high-response inspection crop",
                "inspection_region_source": "anomaly_region",
                "region_normalized_1000": [
                  204,
                  47,
                  388,
                  815
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe."
              },
              "anomaly_map": {
                "title": "TruFor anomaly map — high-response crop",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW response (blue)",
                "high_label": "HIGH response (red)",
                "content_area": "high-response inspection crop",
                "inspection_region_source": "anomaly_region",
                "region_normalized_1000": [
                  204,
                  47,
                  388,
                  815
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe."
              },
              "confidence_map": {
                "title": "TruFor confidence map — high-response crop",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW reliability (blue)",
                "high_label": "HIGH reliability (red)",
                "content_area": "high-response inspection crop",
                "inspection_region_source": "anomaly_region",
                "region_normalized_1000": [
                  204,
                  47,
                  388,
                  815
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe."
              }
            },
            "candidate_regions": [
              {
                "candidate_id": "c1",
                "bbox_normalized_1000": [
                  245,
                  130,
                  285,
                  238
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.038862,
                "mean_response": 0.749653,
                "area_fraction": 0.002687,
                "high_response_pixels": 3199,
                "reliability": 0.332581,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-764ca86859",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      245,
                      130,
                      285,
                      238
                    ],
                    "evidence_id": "E-764ca86859",
                    "mean_response": 0.749653,
                    "area_fraction": 0.002687,
                    "high_response_pixels": 3199,
                    "reliability": 0.332581,
                    "reliability_source": "trufor"
                  }
                }
              },
              {
                "candidate_id": "c2",
                "bbox_normalized_1000": [
                  212,
                  53,
                  265,
                  102
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.032291,
                "mean_response": 0.820006,
                "area_fraction": 0.001551,
                "high_response_pixels": 1846,
                "reliability": 0.219845,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-764ca86859",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      212,
                      53,
                      265,
                      102
                    ],
                    "evidence_id": "E-764ca86859",
                    "mean_response": 0.820006,
                    "area_fraction": 0.001551,
                    "high_response_pixels": 1846,
                    "reliability": 0.219845,
                    "reliability_source": "trufor"
                  }
                }
              },
              {
                "candidate_id": "c3",
                "bbox_normalized_1000": [
                  355,
                  776,
                  373,
                  808
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.010853,
                "mean_response": 0.560054,
                "area_fraction": 0.000376,
                "high_response_pixels": 447,
                "reliability": 0.268147,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-764ca86859",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      355,
                      776,
                      373,
                      808
                    ],
                    "evidence_id": "E-764ca86859",
                    "mean_response": 0.560054,
                    "area_fraction": 0.000376,
                    "high_response_pixels": 447,
                    "reliability": 0.268147,
                    "reliability_source": "trufor"
                  }
                }
              }
            ],
            "candidate_regions_note": "Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.",
            "visual_artifacts": [
              "traces/evidence/session_20261207_183454_Midjourney_v7_b8114c6e2d8f4214bfedbc1d2/model_anomaly_map_E-764ca86859.png",
              "traces/evidence/session_20261207_183454_Midjourney_v7_b8114c6e2d8f4214bfedbc1d2/model_confidence_map_E-764ca86859.png"
            ],
            "artifact_meaning": "Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability."
          },
          "tool": "trufor"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - probe（E-9cd887aa4a）：aigi_discriminator_score=0.999773（该值的方向：greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic）\n  - trufor（E-764ca86859）：manipulation_anomaly_score=0.077663（该值的方向：below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：已测量（E-9cd887aa4a）\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-764ca86859）\n  - pim：尚未测量\n尚可调用（尚未尝试）：pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [245, 130, 285, 238]，来源 trufor，平均响应 0.750，同区可靠性 0.333，高响应面积 0.3%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: none\nVisual Observation: TruFor 已返回；热区主要落在纹理/边缘，没有形成可描述的内容替换边界。再用 PIM 补一张异常热图，确认同一区域是否有内容变化。\nSuspected Anomalies: 局部疑点仍未解决。\nTool Target & Hypothesis: <call_pim></call_pim> —— 复核 TruFor 热区，PIM 只返回热图。\n</planning>\n<call_pim></call_pim>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-3d1d25532f\", \"expert\": \"pim\", \"capability\": \"local_manipulation\", \"measurement\": \"pim_local_anomaly\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"pim_local_anomaly\", \"value\": null, \"range\": [0.0, 1.0], \"direction\": \"higher_is_local_manipulation\", \"direction_for_this_value\": \"no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"the local tool's fixed diagnostic threshold, not fitted as a probability\", \"raw_band\": null}, \"reading\": \"PIM 局部异常热图：高响应面积 0.1599，峰值 0.9961；该工具没有图级分数。 This local capability returns a local anomaly heatmap and high-response region ONLY; it has NO image-level score and NO confidence map. A bright region is a local candidate, not proof; check it against the original content. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.\", \"map_coordinates\": {\"space\": \"original_image\", \"bbox_format\": \"[ymin, xmin, ymax, xmax]\", \"bbox_units\": \"normalized_0_1000\", \"note\": \"Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions.\"}, \"artifact_layout\": {\"original_crop\": {\"title\": \"Original image — high-response crop\", \"low_colour\": null, \"high_colour\": null, \"low_label\": \"SAME CROP\", \"high_label\": \"ORIGINAL\", \"content_area\": \"high-response inspection crop\", \"inspection_region_source\": \"anomaly_region\", \"region_normalized_1000\": [397, 0, 1000, 981], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe.\"}, \"anomaly_map\": {\"title\": \"PIM anomaly map — high-response crop\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW response (blue)\", \"high_label\": \"HIGH response (red)\", \"content_area\": \"high-response inspection crop\", \"inspection_region_source\": \"anomaly_region\", \"region_normalized_1000\": [397, 0, 1000, 981], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe.\"}}, \"candidate_regions\": [{\"candidate_id\": \"c4\", \"bbox_normalized_1000\": [533, 0, 965, 302], \"sources\": [\"pim\"], \"rank_score\": 0.259763, \"mean_response\": 0.834421, \"area_fraction\": 0.096914, \"high_response_pixels\": 115366, \"aligned_evidence\": [{\"expert\": \"pim\", \"evidence_id\": \"E-3d1d25532f\", \"panels\": \"PIM anomaly map\"}], \"per_source\": {\"pim\": {\"bbox_normalized_1000\": [533, 0, 965, 302], \"evidence_id\": \"E-3d1d25532f\", \"mean_response\": 0.834421, \"area_fraction\": 0.096914, \"high_response_pixels\": 115366, \"reliability\": null, \"reliability_source\": null}}}, {\"candidate_id\": \"c5\", \"bbox_normalized_1000\": [425, 736, 1000, 958], \"sources\": [\"pim\"], \"rank_score\": 0.211654, \"mean_response\": 0.855887, \"area_fraction\": 0.061153, \"high_response_pixels\": 72797, \"aligned_evidence\": [{\"expert\": \"pim\", \"evidence_id\": \"E-3d1d25532f\", \"panels\": \"PIM anomaly map\"}], \"per_source\": {\"pim\": {\"bbox_normalized_1000\": [425, 736, 1000, 958], \"evidence_id\": \"E-3d1d25532f\", \"mean_response\": 0.855887, \"area_fraction\": 0.061153, \"high_response_pixels\": 72797, \"reliability\": null, \"reliability_source\": null}}}, {\"candidate_id\": \"c1\", \"bbox_normalized_1000\": [245, 130, 285, 238], \"sources\": [\"trufor\"], \"rank_score\": 0.038862, \"mean_response\": 0.749653, \"area_fraction\": 0.002687, \"high_response_pixels\": 3199, \"reliability\": 0.332581, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-764ca86859\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [245, 130, 285, 238], \"evidence_id\": \"E-764ca86859\", \"mean_response\": 0.749653, \"area_fraction\": 0.002687, \"high_response_pixels\": 3199, \"reliability\": 0.332581, \"reliability_source\": \"trufor\"}}}], \"candidate_regions_note\": \"Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.\", \"visual_artifacts\": [\"traces/evidence/session_20261207_183454_Midjourney_v7_b8114c6e2d8f4214bfedbc1d2/model_anomaly_map_E-3d1d25532f.png\"], \"artifact_meaning\": \"Attached order: original crop, anomaly-map crop. This tool returns NO confidence map and NO image-level score; the two panels show the SAME original-image region at the same content size. If the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a second measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. For the SAME region, say what is visible in the original, what the anomaly response is there, and how that combination supports or limits the local conclusion. A bright anomaly is a candidate, not proof; do not assert a specific edit process from it. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The map is not a whole-image generation score.\"}",
          "evidence": {
            "evidence_id": "E-3d1d25532f",
            "expert": "pim",
            "capability": "local_manipulation",
            "measurement": "pim_local_anomaly",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "pim_local_anomaly",
              "value": null,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_local_manipulation",
              "direction_for_this_value": "no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "the local tool's fixed diagnostic threshold, not fitted as a probability",
              "raw_band": null
            },
            "reading": "PIM 局部异常热图：高响应面积 0.1599，峰值 0.9961；该工具没有图级分数。 This local capability returns a local anomaly heatmap and high-response region ONLY; it has NO image-level score and NO confidence map. A bright region is a local candidate, not proof; check it against the original content. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.",
            "map_coordinates": {
              "space": "original_image",
              "bbox_format": "[ymin, xmin, ymax, xmax]",
              "bbox_units": "normalized_0_1000",
              "note": "Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions."
            },
            "artifact_layout": {
              "original_crop": {
                "title": "Original image — high-response crop",
                "low_colour": null,
                "high_colour": null,
                "low_label": "SAME CROP",
                "high_label": "ORIGINAL",
                "content_area": "high-response inspection crop",
                "inspection_region_source": "anomaly_region",
                "region_normalized_1000": [
                  397,
                  0,
                  1000,
                  981
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe."
              },
              "anomaly_map": {
                "title": "PIM anomaly map — high-response crop",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW response (blue)",
                "high_label": "HIGH response (red)",
                "content_area": "high-response inspection crop",
                "inspection_region_source": "anomaly_region",
                "region_normalized_1000": [
                  397,
                  0,
                  1000,
                  981
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe."
              }
            },
            "candidate_regions": [
              {
                "candidate_id": "c4",
                "bbox_normalized_1000": [
                  533,
                  0,
                  965,
                  302
                ],
                "sources": [
                  "pim"
                ],
                "rank_score": 0.259763,
                "mean_response": 0.834421,
                "area_fraction": 0.096914,
                "high_response_pixels": 115366,
                "aligned_evidence": [
                  {
                    "expert": "pim",
                    "evidence_id": "E-3d1d25532f",
                    "panels": "PIM anomaly map"
                  }
                ],
                "per_source": {
                  "pim": {
                    "bbox_normalized_1000": [
                      533,
                      0,
                      965,
                      302
                    ],
                    "evidence_id": "E-3d1d25532f",
                    "mean_response": 0.834421,
                    "area_fraction": 0.096914,
                    "high_response_pixels": 115366,
                    "reliability": null,
                    "reliability_source": null
                  }
                }
              },
              {
                "candidate_id": "c5",
                "bbox_normalized_1000": [
                  425,
                  736,
                  1000,
                  958
                ],
                "sources": [
                  "pim"
                ],
                "rank_score": 0.211654,
                "mean_response": 0.855887,
                "area_fraction": 0.061153,
                "high_response_pixels": 72797,
                "aligned_evidence": [
                  {
                    "expert": "pim",
                    "evidence_id": "E-3d1d25532f",
                    "panels": "PIM anomaly map"
                  }
                ],
                "per_source": {
                  "pim": {
                    "bbox_normalized_1000": [
                      425,
                      736,
                      1000,
                      958
                    ],
                    "evidence_id": "E-3d1d25532f",
                    "mean_response": 0.855887,
                    "area_fraction": 0.061153,
                    "high_response_pixels": 72797,
                    "reliability": null,
                    "reliability_source": null
                  }
                }
              },
              {
                "candidate_id": "c1",
                "bbox_normalized_1000": [
                  245,
                  130,
                  285,
                  238
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.038862,
                "mean_response": 0.749653,
                "area_fraction": 0.002687,
                "high_response_pixels": 3199,
                "reliability": 0.332581,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-764ca86859",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      245,
                      130,
                      285,
                      238
                    ],
                    "evidence_id": "E-764ca86859",
                    "mean_response": 0.749653,
                    "area_fraction": 0.002687,
                    "high_response_pixels": 3199,
                    "reliability": 0.332581,
                    "reliability_source": "trufor"
                  }
                }
              }
            ],
            "candidate_regions_note": "Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.",
            "visual_artifacts": [
              "traces/evidence/session_20261207_183454_Midjourney_v7_b8114c6e2d8f4214bfedbc1d2/model_anomaly_map_E-3d1d25532f.png"
            ],
            "artifact_meaning": "Attached order: original crop, anomaly-map crop. This tool returns NO confidence map and NO image-level score; the two panels show the SAME original-image region at the same content size. If the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a second measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. For the SAME region, say what is visible in the original, what the anomaly response is there, and how that combination supports or limits the local conclusion. A bright anomaly is a candidate, not proof; do not assert a specific edit process from it. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The map is not a whole-image generation score."
          },
          "tool": "pim"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - probe（E-9cd887aa4a）：aigi_discriminator_score=0.999773（该值的方向：greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic）\n  - trufor（E-764ca86859）：manipulation_anomaly_score=0.077663（该值的方向：below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment）\n  - pim（E-3d1d25532f）：pim_local_anomaly=None（该值的方向：no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：已测量（E-9cd887aa4a）\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-764ca86859）\n  - pim：已测量（E-3d1d25532f）\n尚可调用（尚未尝试）：（无）。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 深判局部证据提示：本次 `pim` 返回主要候选 c4（bbox [533, 0, 965, 302]，来源 pim，平均响应 0.834，同区可靠性 不可用，高响应面积 9.7%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]"
        }
      ],
      "image_path": "dataset/mnw_div2k/Fake/Midjourney_v7/Midjourney_v7_b8114c6e2d8f4214bfedbc1d2.jpg",
      "source_image": "dataset/mnw_div2k/Fake/Midjourney_v7/Midjourney_v7_b8114c6e2d8f4214bfedbc1d2.jpg",
      "source_trace": "sft_data/deep_sft_v2_20261207/traces/forensic_sft_session_20261207_183454_Midjourney_v7_b8114c6e2d8f4214bfedbc1d2.json",
      "evidence_summary": {
        "probe": {
          "score": 0.999773,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": null,
          "peak_normalized_1000": null,
          "high_response_fraction": null,
          "confidence_mean": null,
          "low_confidence_fraction": null
        },
        "trufor": {
          "score": 0.077663,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": 0.992384135723114,
          "peak_normalized_1000": [
            235,
            72
          ],
          "high_response_fraction": 0.005830813172043011,
          "confidence_mean": 0.9825889356538696,
          "low_confidence_fraction": 0.006428091397849462
        },
        "pim": {
          "score": null,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": 0.9960784316062927,
          "peak_normalized_1000": [
            737,
            871
          ],
          "high_response_fraction": 0.15990255376344087,
          "confidence_mean": null,
          "low_confidence_fraction": null
        }
      },
      "assets": {
        "original": "assets/mnw__Fake__Midjourney_v7__b8114c6__q95/original.jpg",
        "mask": null,
        "mask_status": "not_applicable",
        "tools": {
          "probe": {
            "anomaly": null,
            "confidence": null,
            "region": null
          },
          "trufor": {
            "anomaly": "assets/mnw__Fake__Midjourney_v7__b8114c6__q95/trufor_anomaly.png",
            "confidence": "assets/mnw__Fake__Midjourney_v7__b8114c6__q95/trufor_confidence.png",
            "region": null
          },
          "pim": {
            "anomaly": "assets/mnw__Fake__Midjourney_v7__b8114c6__q95/pim_anomaly.png",
            "confidence": null,
            "region": null
          }
        },
        "offline_trufor": null,
        "trace": "traces/mnw__Fake__Midjourney_v7__b8114c6__q95.json",
        "missing": []
      },
      "offline": {
        "post_target": [],
        "final_verdict": {
          "verdict": "Fake",
          "verdict_status": "model_concluded",
          "certainty": "Medium",
          "verdict_schema": "certainty_v1",
          "request_mode": "deep",
          "local_followup_hints": [
            {
              "after_expert": "trufor_expert",
              "other_tools": [
                "pim"
              ]
            }
          ],
          "deep_local_evidence_hints": [
            {
              "note": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [245, 130, 285, 238]，来源 trufor，平均响应 0.750，同区可靠性 0.333，高响应面积 0.3%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]",
              "source": "trufor_expert",
              "tool": "trufor",
              "candidate_id": "c1",
              "bbox_normalized_1000": [
                245,
                130,
                285,
                238
              ],
              "sources": [
                "trufor"
              ],
              "mean_response": 0.749653,
              "reliability": 0.332581,
              "area_fraction": 0.002687,
              "other_candidates": 2,
              "followup_candidates": [],
              "followup_candidate_ids": []
            },
            {
              "note": "[System: 深判局部证据提示：本次 `pim` 返回主要候选 c4（bbox [533, 0, 965, 302]，来源 pim，平均响应 0.834，同区可靠性 不可用，高响应面积 9.7%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]",
              "source": "pim_expert",
              "tool": "pim",
              "candidate_id": "c4",
              "bbox_normalized_1000": [
                533,
                0,
                965,
                302
              ],
              "sources": [
                "pim"
              ],
              "mean_response": 0.834421,
              "reliability": null,
              "area_fraction": 0.096914,
              "other_candidates": 2,
              "followup_candidates": [],
              "followup_candidate_ids": []
            }
          ],
          "tool_status": {
            "measured": [
              {
                "tool": "probe",
                "source": "probe_dino_expert",
                "evidence_id": "E-9cd887aa4a"
              },
              {
                "tool": "trufor",
                "source": "trufor_expert",
                "evidence_id": "E-764ca86859"
              },
              {
                "tool": "pim",
                "source": "pim_expert",
                "evidence_id": "E-3d1d25532f"
              }
            ],
            "failed": [],
            "not_called": [],
            "text": "工具状态：已测量 probe(E-9cd887aa4a)、trufor(E-764ca86859)、pim(E-3d1d25532f)；失败 无；未调用 无。"
          },
          "report": "工具状态：已测量 probe(E-9cd887aa4a)、trufor(E-764ca86859)、pim(E-3d1d25532f)；失败 无；未调用 无。 PROBE 高档支持总体 Fake；TruFor/PIM 的纹理响应未形成内容变化边界，局部 Not tampered。",
          "synthesis": "PROBE 高档大幅增强整图 AI 生成嫌疑，本案没有可核对的全局反证；TruFor 和 PIM 的热区只落在纹理/边缘，没有内容添加、删除或替换边界，局部 Not tampered，总体 Fake。",
          "local_manipulation": "Not tampered",
          "suspicious_regions": [],
          "primary_evidence": [
            "E-9cd887aa4a",
            "E-764ca86859",
            "E-3d1d25532f"
          ],
          "policy_reason": "model_concluded",
          "policy_reasons": [
            "model_concluded"
          ],
          "model_candidate": "Fake",
          "evidence_check": {
            "status": "pass",
            "findings": [],
            "candidates": [],
            "same_region_check": {
              "status": "pass",
              "findings": []
            },
            "entry": "candidate",
            "caveat": "未命中不等于已证明忠实：检查只覆盖已定义的模式"
          },
          "coverage_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "certainty_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "synthesis_check": {
            "status": "pass",
            "feedback": null,
            "original_output": null,
            "remaining_missing": false
          },
          "conclusion": {
            "source": "candidate",
            "calls": [],
            "calls_executed": true,
            "verdict_parse": "ok"
          },
          "whole_image_generation": "Fake",
          "output_schema": "deep_overall_truth_v1",
          "whole_image_generation_semantics": "overall_truth"
        },
        "note": "v2 轨迹；目标轮之后的补测无。"
      },
      "missing": [],
      "controlled_watermark": false
    },
    {
      "sample_id": "wm_mnw_imagen_brick__original",
      "class": "watermark_non_content",
      "class_label": "水印非内容结构",
      "dataset": "ControlledWatermark",
      "source_id": "wm_mnw_imagen_brick__original",
      "truth": {
        "overall": "Fake",
        "source_whole": "AI-generated",
        "local": "Not tampered"
      },
      "controller_whole": "Fake",
      "target_action": "verdict",
      "target_kind": "final",
      "target_provenance": "new",
      "change_type": "new",
      "reason": "Controlled visible Imagen watermark on a generated brick-wall image; watermark is non-content.",
      "target_text": "<reasoning>\nPROBE 的原始分数为 0.999726，位于 [0.8,1] 高档，大幅增强整图 AI 生成嫌疑；本案没有可核对的全局反证，因此总体 Fake。TruFor 的局部分数为 0.999255；高响应恰好落在右下角可见的“Imagen”水印及其边缘。PIM 的热图峰值在画面中部/其他内容区域，并不落在右下角水印上；PIM 无可靠性图，也没有在该处补出连贯的内容变化边界。TruFor 的水印响应可由可见水印解释；PIM 的独立峰值缺少内容变化支撑，不能据此判 Tampered。水印/logo 是非内容结构，不能被当作内容添加、删除或替换；局部因此判 Not tampered。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Not tampered\", \"suspicious_regions\": [], \"certainty\": \"High\", \"primary_evidence\": [\"E-c456789906\", \"E-f421862ceb\", \"E-68d0dea8e6\"], \"report\": \"PROBE 高档支持总体 Fake；TruFor 的局部高响应落在右下角可见水印上，PIM 峰值不在水印且未形成内容变化，局部 Not tampered。\", \"synthesis\": \"PROBE 高档支持总体 Fake；TruFor 的高响应恰好落在右下角 Imagen 水印，水印是非内容结构；PIM 的峰值在别处但没有连贯内容变化边界，局部 Not tampered，总体 Fake。\"}\n</verdict>",
      "target_verdict": {
        "verdict": "Fake",
        "local_manipulation": "Not tampered",
        "suspicious_regions": [],
        "certainty": "High",
        "primary_evidence": [
          "E-c456789906",
          "E-f421862ceb",
          "E-68d0dea8e6"
        ],
        "report": "PROBE 高档支持总体 Fake；TruFor 的局部高响应落在右下角可见水印上，PIM 峰值不在水印且未形成内容变化，局部 Not tampered。",
        "synthesis": "PROBE 高档支持总体 Fake；TruFor 的高响应恰好落在右下角 Imagen 水印，水印是非内容结构；PIM 的峰值在别处但没有连贯内容变化边界，局部 Not tampered，总体 Fake。"
      },
      "before": [
        {
          "from": "user",
          "kind": "image",
          "text": "<image>\n请分析这张图像的真实性，并使用法证工具箱开展多轮质证。"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: [930, 750, 1000, 1000]\nVisual Observation: 画面右下角有一个可见的“Imagen”水印；其余内容完整。\nSuspected Anomalies: 水印区域可能触发局部高响应；先测整图来源。\nTool Target & Hypothesis: <call_probe></call_probe> —— 整图来源尚未测量。\n</planning>\n<call_probe></call_probe>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-c456789906\", \"expert\": \"probe\", \"capability\": \"whole_image_origin\", \"measurement\": \"aigi_discriminator_score\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"aigi_discriminator_score\", \"value\": 0.999726, \"range\": [0.0, 1.0], \"direction\": \"higher_is_fake\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"外部默认\", \"raw_band\": {\"label\": \"高\", \"english\": \"high\", \"range\": [0.8, 1.0], \"note\": \"仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。 原始分数 [0.8,1]：大幅增强整图 AI 生成嫌疑；可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；降权需可核对的全局反证或本案工具适用性问题。\"}, \"direction_for_this_value\": \"greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic\", \"measured_performance\": {\"validation\": \"C group independent validation\", \"auroc\": 0.986, \"note\": \"已在本项目验证数据上测得；是历史性能，不保证当前图像或目标数据上的表现。\"}}, \"reading\": \"AI 生成类预测概率 0.9997（外部判别器的原始输出，未经本地校准）。输入预处理：768×1408 → pad to ≥336 → 15 个 336² 滑窗 → 逐窗 logit 均值 → sigmoid。 Raw scores at or above the 0.5 threshold strengthen whole-image AI-generation suspicion; the upper bands can support overall Fake. A high-band score is not an automatic Fake verdict and not automatic High certainty; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. PROBE returns the model’s predicted probability for the AI-generated/fake class (official classification threshold 0.5; raw score and threshold are preserved). It is an image-level classifier output, NOT calibrated on this project’s target data: it is the detector's own uncalibrated output, never a calibrated probability of Real or Fake. Read the five raw_band bins: lower bins weaken whole-image AI-generation suspicion; the middle bin is near the discriminant threshold and is only a weak directional signal that cannot by itself support overall Fake; upper bins strengthen it. A sufficiently strong score can support overall Fake, but entering the high band is not an automatic Fake verdict and not automatic High certainty. Lower bins weaken suspicion but do not by themselves establish overall Real, and do not exclude local editing. Never report a low PROBE score as Real evidence. Natural appearance, a low local score, or an unmeasured local question does not cancel a strong global score; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. It is not a separate “whole image AI-generated” field and must not be copied into whole_image_generation; it locates nothing and does not decide local manipulation. One measurement is not a cross-expert comparison.\"}",
          "evidence": {
            "evidence_id": "E-c456789906",
            "expert": "probe",
            "capability": "whole_image_origin",
            "measurement": "aigi_discriminator_score",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "aigi_discriminator_score",
              "value": 0.999726,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_fake",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "外部默认",
              "raw_band": {
                "label": "高",
                "english": "high",
                "range": [
                  0.8,
                  1.0
                ],
                "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。 原始分数 [0.8,1]：大幅增强整图 AI 生成嫌疑；可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；降权需可核对的全局反证或本案工具适用性问题。"
              },
              "direction_for_this_value": "greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic",
              "measured_performance": {
                "validation": "C group independent validation",
                "auroc": 0.986,
                "note": "已在本项目验证数据上测得；是历史性能，不保证当前图像或目标数据上的表现。"
              }
            },
            "reading": "AI 生成类预测概率 0.9997（外部判别器的原始输出，未经本地校准）。输入预处理：768×1408 → pad to ≥336 → 15 个 336² 滑窗 → 逐窗 logit 均值 → sigmoid。 Raw scores at or above the 0.5 threshold strengthen whole-image AI-generation suspicion; the upper bands can support overall Fake. A high-band score is not an automatic Fake verdict and not automatic High certainty; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. PROBE returns the model’s predicted probability for the AI-generated/fake class (official classification threshold 0.5; raw score and threshold are preserved). It is an image-level classifier output, NOT calibrated on this project’s target data: it is the detector's own uncalibrated output, never a calibrated probability of Real or Fake. Read the five raw_band bins: lower bins weaken whole-image AI-generation suspicion; the middle bin is near the discriminant threshold and is only a weak directional signal that cannot by itself support overall Fake; upper bins strengthen it. A sufficiently strong score can support overall Fake, but entering the high band is not an automatic Fake verdict and not automatic High certainty. Lower bins weaken suspicion but do not by themselves establish overall Real, and do not exclude local editing. Never report a low PROBE score as Real evidence. Natural appearance, a low local score, or an unmeasured local question does not cancel a strong global score; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. It is not a separate “whole image AI-generated” field and must not be copied into whole_image_generation; it locates nothing and does not decide local manipulation. One measurement is not a cross-expert comparison."
          },
          "tool": "probe"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - probe（E-c456789906）：aigi_discriminator_score=0.999726（该值的方向：greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：已测量（E-c456789906）\n- 局部编辑与定位（local_manipulation）\n  - trufor：尚未测量\n  - pim：尚未测量\n尚可调用（尚未尝试）：trufor、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: [930, 750, 1000, 1000]\nVisual Observation: PROBE 返回后，先检查右下角水印区域的局部响应；水印是可见的非内容结构，不等于内容编辑。\nSuspected Anomalies: 水印区域是高响应候选，但需要确认响应是否恰好落在水印上。\nTool Target & Hypothesis: <call_trufor>[930, 750, 1000, 1000]</call_trufor> —— 检查水印区域的异常与可靠性。\n</planning>\n<call_trufor>[930, 750, 1000, 1000]</call_trufor>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-f421862ceb\", \"expert\": \"trufor\", \"capability\": \"local_manipulation\", \"measurement\": \"manipulation_anomaly_score\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"manipulation_anomaly_score\", \"value\": 0.999255, \"range\": [0.0, 1.0], \"direction\": \"higher_is_local_manipulation\", \"direction_for_this_value\": \"above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"the local tool's fixed diagnostic threshold, not fitted as a probability\", \"raw_band\": {\"label\": \"高\", \"english\": \"high\", \"range\": [0.8, 1.0], \"note\": \"仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。\"}}, \"reading\": \"局部篡改检测分数 0.9993（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.\", \"map_coordinates\": {\"space\": \"original_image\", \"bbox_format\": \"[ymin, xmin, ymax, xmax]\", \"bbox_units\": \"normalized_0_1000\", \"note\": \"Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions.\"}, \"artifact_layout\": {\"original_crop\": {\"title\": \"Original image — same region\", \"low_colour\": null, \"high_colour\": null, \"low_label\": \"SAME CROP\", \"high_label\": \"ORIGINAL\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [930, 750, 1000, 1000], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}, \"anomaly_map\": {\"title\": \"TruFor anomaly map — same region\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW response (blue)\", \"high_label\": \"HIGH response (red)\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [930, 750, 1000, 1000], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}, \"confidence_map\": {\"title\": \"TruFor confidence map — same region\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW reliability (blue)\", \"high_label\": \"HIGH reliability (red)\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [930, 750, 1000, 1000], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}}, \"candidate_regions\": [{\"candidate_id\": \"c1\", \"bbox_normalized_1000\": [954, 771, 994, 987], \"sources\": [\"trufor\"], \"rank_score\": 0.084721, \"mean_response\": 0.93239, \"area_fraction\": 0.008256, \"high_response_pixels\": 8928, \"reliability\": 0.989139, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-f421862ceb\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [954, 771, 994, 987], \"evidence_id\": \"E-f421862ceb\", \"mean_response\": 0.93239, \"area_fraction\": 0.008256, \"high_response_pixels\": 8928, \"reliability\": 0.989139, \"reliability_source\": \"trufor\"}}}], \"candidate_regions_note\": \"Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.\", \"visual_artifacts\": [\"traces/evidence/session_20261207_183508_wm_mnw_imagen_brick__original/model_anomaly_map_E-f421862ceb.png\", \"traces/evidence/session_20261207_183508_wm_mnw_imagen_brick__original/model_confidence_map_E-f421862ceb.png\"], \"artifact_meaning\": \"Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability.\"}",
          "evidence": {
            "evidence_id": "E-f421862ceb",
            "expert": "trufor",
            "capability": "local_manipulation",
            "measurement": "manipulation_anomaly_score",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "manipulation_anomaly_score",
              "value": 0.999255,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_local_manipulation",
              "direction_for_this_value": "above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "the local tool's fixed diagnostic threshold, not fitted as a probability",
              "raw_band": {
                "label": "高",
                "english": "high",
                "range": [
                  0.8,
                  1.0
                ],
                "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。"
              }
            },
            "reading": "局部篡改检测分数 0.9993（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.",
            "map_coordinates": {
              "space": "original_image",
              "bbox_format": "[ymin, xmin, ymax, xmax]",
              "bbox_units": "normalized_0_1000",
              "note": "Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions."
            },
            "artifact_layout": {
              "original_crop": {
                "title": "Original image — same region",
                "low_colour": null,
                "high_colour": null,
                "low_label": "SAME CROP",
                "high_label": "ORIGINAL",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  930,
                  750,
                  1000,
                  1000
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              },
              "anomaly_map": {
                "title": "TruFor anomaly map — same region",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW response (blue)",
                "high_label": "HIGH response (red)",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  930,
                  750,
                  1000,
                  1000
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              },
              "confidence_map": {
                "title": "TruFor confidence map — same region",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW reliability (blue)",
                "high_label": "HIGH reliability (red)",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  930,
                  750,
                  1000,
                  1000
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              }
            },
            "candidate_regions": [
              {
                "candidate_id": "c1",
                "bbox_normalized_1000": [
                  954,
                  771,
                  994,
                  987
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.084721,
                "mean_response": 0.93239,
                "area_fraction": 0.008256,
                "high_response_pixels": 8928,
                "reliability": 0.989139,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-f421862ceb",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      954,
                      771,
                      994,
                      987
                    ],
                    "evidence_id": "E-f421862ceb",
                    "mean_response": 0.93239,
                    "area_fraction": 0.008256,
                    "high_response_pixels": 8928,
                    "reliability": 0.989139,
                    "reliability_source": "trufor"
                  }
                }
              }
            ],
            "candidate_regions_note": "Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.",
            "visual_artifacts": [
              "traces/evidence/session_20261207_183508_wm_mnw_imagen_brick__original/model_anomaly_map_E-f421862ceb.png",
              "traces/evidence/session_20261207_183508_wm_mnw_imagen_brick__original/model_confidence_map_E-f421862ceb.png"
            ],
            "artifact_meaning": "Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability."
          },
          "tool": "trufor"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - probe（E-c456789906）：aigi_discriminator_score=0.999726（该值的方向：greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic）\n  - trufor（E-f421862ceb）：manipulation_anomaly_score=0.999255（该值的方向：above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：已测量（E-c456789906）\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-f421862ceb）\n  - pim：尚未测量\n尚可调用（尚未尝试）：pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [954, 771, 994, 987]，来源 trufor，平均响应 0.932，同区可靠性 0.989，高响应面积 0.8%）。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: [930, 750, 1000, 1000]\nVisual Observation: TruFor 的主要高响应落在右下角水印及其边缘；水印位置、形状和文字可见。再用 PIM 复核同一区域，确认是否有水印之外的内容变化。\nSuspected Anomalies: 水印本身不是内容添加/删除/替换；仍需看水印外是否有独立内容热点。\nTool Target & Hypothesis: <call_pim>[930, 750, 1000, 1000]</call_pim> —— 复核水印区域，PIM 只返回热图。\n</planning>\n<call_pim>[930, 750, 1000, 1000]</call_pim>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-68d0dea8e6\", \"expert\": \"pim\", \"capability\": \"local_manipulation\", \"measurement\": \"pim_local_anomaly\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"pim_local_anomaly\", \"value\": null, \"range\": [0.0, 1.0], \"direction\": \"higher_is_local_manipulation\", \"direction_for_this_value\": \"no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"the local tool's fixed diagnostic threshold, not fitted as a probability\", \"raw_band\": null}, \"reading\": \"PIM 局部异常热图：高响应面积 0.1898，峰值 0.9882；该工具没有图级分数。 This local capability returns a local anomaly heatmap and high-response region ONLY; it has NO image-level score and NO confidence map. A bright region is a local candidate, not proof; check it against the original content. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.\", \"map_coordinates\": {\"space\": \"original_image\", \"bbox_format\": \"[ymin, xmin, ymax, xmax]\", \"bbox_units\": \"normalized_0_1000\", \"note\": \"Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions.\"}, \"artifact_layout\": {\"original_crop\": {\"title\": \"Original image — same region\", \"low_colour\": null, \"high_colour\": null, \"low_label\": \"SAME CROP\", \"high_label\": \"ORIGINAL\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [930, 750, 1000, 1000], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}, \"anomaly_map\": {\"title\": \"PIM anomaly map — same region\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW response (blue)\", \"high_label\": \"HIGH response (red)\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [930, 750, 1000, 1000], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}}, \"candidate_regions\": [{\"candidate_id\": \"c2\", \"bbox_normalized_1000\": [299, 158, 601, 844], \"sources\": [\"pim\"], \"rank_score\": 0.380005, \"mean_response\": 0.87683, \"area_fraction\": 0.187823, \"high_response_pixels\": 203101, \"aligned_evidence\": [{\"expert\": \"pim\", \"evidence_id\": \"E-68d0dea8e6\", \"panels\": \"PIM anomaly map\"}], \"per_source\": {\"pim\": {\"bbox_normalized_1000\": [299, 158, 601, 844], \"evidence_id\": \"E-68d0dea8e6\", \"mean_response\": 0.87683, \"area_fraction\": 0.187823, \"high_response_pixels\": 203101, \"reliability\": null, \"reliability_source\": null}}}, {\"candidate_id\": \"c1\", \"bbox_normalized_1000\": [954, 771, 994, 987], \"sources\": [\"trufor\"], \"rank_score\": 0.084721, \"mean_response\": 0.93239, \"area_fraction\": 0.008256, \"high_response_pixels\": 8928, \"reliability\": 0.989139, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-f421862ceb\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [954, 771, 994, 987], \"evidence_id\": \"E-f421862ceb\", \"mean_response\": 0.93239, \"area_fraction\": 0.008256, \"high_response_pixels\": 8928, \"reliability\": 0.989139, \"reliability_source\": \"trufor\"}}}, {\"candidate_id\": \"c3\", \"bbox_normalized_1000\": [260, 845, 278, 971], \"sources\": [\"pim\"], \"rank_score\": 0.023023, \"mean_response\": 0.640549, \"area_fraction\": 0.001292, \"high_response_pixels\": 1397, \"aligned_evidence\": [{\"expert\": \"pim\", \"evidence_id\": \"E-68d0dea8e6\", \"panels\": \"PIM anomaly map\"}], \"per_source\": {\"pim\": {\"bbox_normalized_1000\": [260, 845, 278, 971], \"evidence_id\": \"E-68d0dea8e6\", \"mean_response\": 0.640549, \"area_fraction\": 0.001292, \"high_response_pixels\": 1397, \"reliability\": null, \"reliability_source\": null}}}], \"candidate_regions_note\": \"Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.\", \"visual_artifacts\": [\"traces/evidence/session_20261207_183508_wm_mnw_imagen_brick__original/model_anomaly_map_E-68d0dea8e6.png\"], \"artifact_meaning\": \"Attached order: original crop, anomaly-map crop. This tool returns NO confidence map and NO image-level score; the two panels show the SAME original-image region at the same content size. If the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a second measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. For the SAME region, say what is visible in the original, what the anomaly response is there, and how that combination supports or limits the local conclusion. A bright anomaly is a candidate, not proof; do not assert a specific edit process from it. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The map is not a whole-image generation score.\"}",
          "evidence": {
            "evidence_id": "E-68d0dea8e6",
            "expert": "pim",
            "capability": "local_manipulation",
            "measurement": "pim_local_anomaly",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "pim_local_anomaly",
              "value": null,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_local_manipulation",
              "direction_for_this_value": "no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "the local tool's fixed diagnostic threshold, not fitted as a probability",
              "raw_band": null
            },
            "reading": "PIM 局部异常热图：高响应面积 0.1898，峰值 0.9882；该工具没有图级分数。 This local capability returns a local anomaly heatmap and high-response region ONLY; it has NO image-level score and NO confidence map. A bright region is a local candidate, not proof; check it against the original content. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.",
            "map_coordinates": {
              "space": "original_image",
              "bbox_format": "[ymin, xmin, ymax, xmax]",
              "bbox_units": "normalized_0_1000",
              "note": "Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions."
            },
            "artifact_layout": {
              "original_crop": {
                "title": "Original image — same region",
                "low_colour": null,
                "high_colour": null,
                "low_label": "SAME CROP",
                "high_label": "ORIGINAL",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  930,
                  750,
                  1000,
                  1000
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              },
              "anomaly_map": {
                "title": "PIM anomaly map — same region",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW response (blue)",
                "high_label": "HIGH response (red)",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  930,
                  750,
                  1000,
                  1000
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              }
            },
            "candidate_regions": [
              {
                "candidate_id": "c2",
                "bbox_normalized_1000": [
                  299,
                  158,
                  601,
                  844
                ],
                "sources": [
                  "pim"
                ],
                "rank_score": 0.380005,
                "mean_response": 0.87683,
                "area_fraction": 0.187823,
                "high_response_pixels": 203101,
                "aligned_evidence": [
                  {
                    "expert": "pim",
                    "evidence_id": "E-68d0dea8e6",
                    "panels": "PIM anomaly map"
                  }
                ],
                "per_source": {
                  "pim": {
                    "bbox_normalized_1000": [
                      299,
                      158,
                      601,
                      844
                    ],
                    "evidence_id": "E-68d0dea8e6",
                    "mean_response": 0.87683,
                    "area_fraction": 0.187823,
                    "high_response_pixels": 203101,
                    "reliability": null,
                    "reliability_source": null
                  }
                }
              },
              {
                "candidate_id": "c1",
                "bbox_normalized_1000": [
                  954,
                  771,
                  994,
                  987
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.084721,
                "mean_response": 0.93239,
                "area_fraction": 0.008256,
                "high_response_pixels": 8928,
                "reliability": 0.989139,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-f421862ceb",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      954,
                      771,
                      994,
                      987
                    ],
                    "evidence_id": "E-f421862ceb",
                    "mean_response": 0.93239,
                    "area_fraction": 0.008256,
                    "high_response_pixels": 8928,
                    "reliability": 0.989139,
                    "reliability_source": "trufor"
                  }
                }
              },
              {
                "candidate_id": "c3",
                "bbox_normalized_1000": [
                  260,
                  845,
                  278,
                  971
                ],
                "sources": [
                  "pim"
                ],
                "rank_score": 0.023023,
                "mean_response": 0.640549,
                "area_fraction": 0.001292,
                "high_response_pixels": 1397,
                "aligned_evidence": [
                  {
                    "expert": "pim",
                    "evidence_id": "E-68d0dea8e6",
                    "panels": "PIM anomaly map"
                  }
                ],
                "per_source": {
                  "pim": {
                    "bbox_normalized_1000": [
                      260,
                      845,
                      278,
                      971
                    ],
                    "evidence_id": "E-68d0dea8e6",
                    "mean_response": 0.640549,
                    "area_fraction": 0.001292,
                    "high_response_pixels": 1397,
                    "reliability": null,
                    "reliability_source": null
                  }
                }
              }
            ],
            "candidate_regions_note": "Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.",
            "visual_artifacts": [
              "traces/evidence/session_20261207_183508_wm_mnw_imagen_brick__original/model_anomaly_map_E-68d0dea8e6.png"
            ],
            "artifact_meaning": "Attached order: original crop, anomaly-map crop. This tool returns NO confidence map and NO image-level score; the two panels show the SAME original-image region at the same content size. If the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a second measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. For the SAME region, say what is visible in the original, what the anomaly response is there, and how that combination supports or limits the local conclusion. A bright anomaly is a candidate, not proof; do not assert a specific edit process from it. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The map is not a whole-image generation score."
          },
          "tool": "pim"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - probe（E-c456789906）：aigi_discriminator_score=0.999726（该值的方向：greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic）\n  - trufor（E-f421862ceb）：manipulation_anomaly_score=0.999255（该值的方向：above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment）\n  - pim（E-68d0dea8e6）：pim_local_anomaly=None（该值的方向：no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：已测量（E-c456789906）\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-f421862ceb）\n  - pim：已测量（E-68d0dea8e6）\n尚可调用（尚未尝试）：（无）。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 深判局部证据提示：本次 `pim` 返回主要候选 c2（bbox [299, 158, 601, 844]，来源 pim，平均响应 0.877，同区可靠性 不可用，高响应面积 18.8%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]"
        }
      ],
      "image_path": "sft_data/deep_sft_v2_20261207/inputs/wm_mnw_imagen_brick__original.jpg",
      "source_image": "sft_data/deep_sft_v2_20261207/inputs/wm_mnw_imagen_brick__original.jpg",
      "source_trace": "sft_data/deep_sft_v2_20261207/traces/forensic_sft_session_20261207_183508_wm_mnw_imagen_brick__original.json",
      "evidence_summary": {
        "probe": {
          "score": 0.999726,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": null,
          "peak_normalized_1000": null,
          "high_response_fraction": null,
          "confidence_mean": null,
          "low_confidence_fraction": null
        },
        "trufor": {
          "score": 0.999255,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": 0.9996200799942017,
          "peak_normalized_1000": [
            962,
            778
          ],
          "high_response_fraction": 0.008256392045454546,
          "confidence_mean": 0.98221688075991,
          "low_confidence_fraction": 0.0
        },
        "pim": {
          "score": null,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": 0.9882352948188782,
          "peak_normalized_1000": [
            462,
            417
          ],
          "high_response_fraction": 0.18981286251183713,
          "confidence_mean": null,
          "low_confidence_fraction": null
        }
      },
      "assets": {
        "original": "assets/wm_mnw_imagen_brick__original/original.jpg",
        "mask": null,
        "mask_status": "not_applicable",
        "tools": {
          "probe": {
            "anomaly": null,
            "confidence": null,
            "region": null
          },
          "trufor": {
            "anomaly": "assets/wm_mnw_imagen_brick__original/trufor_anomaly.png",
            "confidence": "assets/wm_mnw_imagen_brick__original/trufor_confidence.png",
            "region": null
          },
          "pim": {
            "anomaly": "assets/wm_mnw_imagen_brick__original/pim_anomaly.png",
            "confidence": null,
            "region": null
          }
        },
        "offline_trufor": null,
        "trace": "traces/wm_mnw_imagen_brick__original.json",
        "missing": []
      },
      "offline": {
        "post_target": [],
        "final_verdict": {
          "verdict": "Fake",
          "verdict_status": "model_concluded",
          "certainty": "High",
          "verdict_schema": "certainty_v1",
          "request_mode": "deep",
          "local_followup_hints": [
            {
              "after_expert": "trufor_expert",
              "other_tools": [
                "pim"
              ]
            }
          ],
          "deep_local_evidence_hints": [
            {
              "note": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [954, 771, 994, 987]，来源 trufor，平均响应 0.932，同区可靠性 0.989，高响应面积 0.8%）。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]",
              "source": "trufor_expert",
              "tool": "trufor",
              "candidate_id": "c1",
              "bbox_normalized_1000": [
                954,
                771,
                994,
                987
              ],
              "sources": [
                "trufor"
              ],
              "mean_response": 0.93239,
              "reliability": 0.989139,
              "area_fraction": 0.008256,
              "other_candidates": 0,
              "followup_candidates": [],
              "followup_candidate_ids": []
            },
            {
              "note": "[System: 深判局部证据提示：本次 `pim` 返回主要候选 c2（bbox [299, 158, 601, 844]，来源 pim，平均响应 0.877，同区可靠性 不可用，高响应面积 18.8%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]",
              "source": "pim_expert",
              "tool": "pim",
              "candidate_id": "c2",
              "bbox_normalized_1000": [
                299,
                158,
                601,
                844
              ],
              "sources": [
                "pim"
              ],
              "mean_response": 0.87683,
              "reliability": null,
              "area_fraction": 0.187823,
              "other_candidates": 2,
              "followup_candidates": [],
              "followup_candidate_ids": []
            }
          ],
          "tool_status": {
            "measured": [
              {
                "tool": "probe",
                "source": "probe_dino_expert",
                "evidence_id": "E-c456789906"
              },
              {
                "tool": "trufor",
                "source": "trufor_expert",
                "evidence_id": "E-f421862ceb"
              },
              {
                "tool": "pim",
                "source": "pim_expert",
                "evidence_id": "E-68d0dea8e6"
              }
            ],
            "failed": [],
            "not_called": [],
            "text": "工具状态：已测量 probe(E-c456789906)、trufor(E-f421862ceb)、pim(E-68d0dea8e6)；失败 无；未调用 无。"
          },
          "report": "工具状态：已测量 probe(E-c456789906)、trufor(E-f421862ceb)、pim(E-68d0dea8e6)；失败 无；未调用 无。 PROBE 高档支持总体 Fake；TruFor 的局部高响应落在右下角可见水印上，PIM 峰值不在水印且未形成内容变化，局部 Not tampered。",
          "synthesis": "PROBE 高档支持总体 Fake；TruFor 的高响应恰好落在右下角 Imagen 水印，水印是非内容结构；PIM 的峰值在别处但没有连贯内容变化边界，局部 Not tampered，总体 Fake。",
          "local_manipulation": "Not tampered",
          "suspicious_regions": [],
          "primary_evidence": [
            "E-c456789906",
            "E-f421862ceb",
            "E-68d0dea8e6"
          ],
          "policy_reason": "model_concluded",
          "policy_reasons": [
            "model_concluded"
          ],
          "model_candidate": "Fake",
          "evidence_check": {
            "status": "pass",
            "findings": [],
            "candidates": [],
            "same_region_check": {
              "status": "pass",
              "findings": []
            },
            "entry": "candidate",
            "caveat": "未命中不等于已证明忠实：检查只覆盖已定义的模式"
          },
          "coverage_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "certainty_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "synthesis_check": {
            "status": "pass",
            "feedback": null,
            "original_output": null,
            "remaining_missing": false
          },
          "conclusion": {
            "source": "candidate",
            "calls": [],
            "calls_executed": true,
            "verdict_parse": "ok"
          },
          "whole_image_generation": "Fake",
          "output_schema": "deep_overall_truth_v1",
          "whole_image_generation_semantics": "overall_truth"
        },
        "note": "v2 轨迹；目标轮之后的补测无。"
      },
      "missing": [],
      "controlled_watermark": true
    },
    {
      "sample_id": "wm_mnw_imagen_couple__original",
      "class": "watermark_non_content",
      "class_label": "水印非内容结构",
      "dataset": "ControlledWatermark",
      "source_id": "wm_mnw_imagen_couple__original",
      "truth": {
        "overall": "Fake",
        "source_whole": "AI-generated",
        "local": "Not tampered"
      },
      "controller_whole": "Fake",
      "target_action": "verdict",
      "target_kind": "final",
      "target_provenance": "new",
      "change_type": "new",
      "reason": "Controlled visible Imagen watermark on a generated couple-on-steps image; watermark is non-content.",
      "target_text": "<reasoning>\nPROBE 的原始分数为 0.998439，位于 [0.8,1] 高档，大幅增强整图 AI 生成嫌疑；本案没有可核对的全局反证，因此总体 Fake。TruFor 的局部分数为 0.986965；高响应恰好落在右下角可见的“Imagen”水印及其边缘。PIM 的热图峰值在画面中部/其他内容区域，并不落在右下角水印上；PIM 无可靠性图，也没有在该处补出连贯的内容变化边界。TruFor 的水印响应可由可见水印解释；PIM 的独立峰值缺少内容变化支撑，不能据此判 Tampered。水印/logo 是非内容结构，不能被当作内容添加、删除或替换；局部因此判 Not tampered。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Not tampered\", \"suspicious_regions\": [], \"certainty\": \"High\", \"primary_evidence\": [\"E-50ffaeba59\", \"E-9424157e61\", \"E-658da65749\"], \"report\": \"PROBE 高档支持总体 Fake；TruFor 的局部高响应落在右下角可见水印上，PIM 峰值不在水印且未形成内容变化，局部 Not tampered。\", \"synthesis\": \"PROBE 高档支持总体 Fake；TruFor 的高响应恰好落在右下角 Imagen 水印，水印是非内容结构；PIM 的峰值在别处但没有连贯内容变化边界，局部 Not tampered，总体 Fake。\"}\n</verdict>",
      "target_verdict": {
        "verdict": "Fake",
        "local_manipulation": "Not tampered",
        "suspicious_regions": [],
        "certainty": "High",
        "primary_evidence": [
          "E-50ffaeba59",
          "E-9424157e61",
          "E-658da65749"
        ],
        "report": "PROBE 高档支持总体 Fake；TruFor 的局部高响应落在右下角可见水印上，PIM 峰值不在水印且未形成内容变化，局部 Not tampered。",
        "synthesis": "PROBE 高档支持总体 Fake；TruFor 的高响应恰好落在右下角 Imagen 水印，水印是非内容结构；PIM 的峰值在别处但没有连贯内容变化边界，局部 Not tampered，总体 Fake。"
      },
      "before": [
        {
          "from": "user",
          "kind": "image",
          "text": "<image>\n请分析这张图像的真实性，并使用法证工具箱开展多轮质证。"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: [930, 750, 1000, 1000]\nVisual Observation: 画面右下角有一个可见的“Imagen”水印；其余内容完整。\nSuspected Anomalies: 水印区域可能触发局部高响应；先测整图来源。\nTool Target & Hypothesis: <call_probe></call_probe> —— 整图来源尚未测量。\n</planning>\n<call_probe></call_probe>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-50ffaeba59\", \"expert\": \"probe\", \"capability\": \"whole_image_origin\", \"measurement\": \"aigi_discriminator_score\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"aigi_discriminator_score\", \"value\": 0.998439, \"range\": [0.0, 1.0], \"direction\": \"higher_is_fake\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"外部默认\", \"raw_band\": {\"label\": \"高\", \"english\": \"high\", \"range\": [0.8, 1.0], \"note\": \"仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。 原始分数 [0.8,1]：大幅增强整图 AI 生成嫌疑；可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；降权需可核对的全局反证或本案工具适用性问题。\"}, \"direction_for_this_value\": \"greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic\", \"measured_performance\": {\"validation\": \"C group independent validation\", \"auroc\": 0.986, \"note\": \"已在本项目验证数据上测得；是历史性能，不保证当前图像或目标数据上的表现。\"}}, \"reading\": \"AI 生成类预测概率 0.9984（外部判别器的原始输出，未经本地校准）。输入预处理：768×1408 → pad to ≥336 → 15 个 336² 滑窗 → 逐窗 logit 均值 → sigmoid。 Raw scores at or above the 0.5 threshold strengthen whole-image AI-generation suspicion; the upper bands can support overall Fake. A high-band score is not an automatic Fake verdict and not automatic High certainty; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. PROBE returns the model’s predicted probability for the AI-generated/fake class (official classification threshold 0.5; raw score and threshold are preserved). It is an image-level classifier output, NOT calibrated on this project’s target data: it is the detector's own uncalibrated output, never a calibrated probability of Real or Fake. Read the five raw_band bins: lower bins weaken whole-image AI-generation suspicion; the middle bin is near the discriminant threshold and is only a weak directional signal that cannot by itself support overall Fake; upper bins strengthen it. A sufficiently strong score can support overall Fake, but entering the high band is not an automatic Fake verdict and not automatic High certainty. Lower bins weaken suspicion but do not by themselves establish overall Real, and do not exclude local editing. Never report a low PROBE score as Real evidence. Natural appearance, a low local score, or an unmeasured local question does not cancel a strong global score; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. It is not a separate “whole image AI-generated” field and must not be copied into whole_image_generation; it locates nothing and does not decide local manipulation. One measurement is not a cross-expert comparison.\"}",
          "evidence": {
            "evidence_id": "E-50ffaeba59",
            "expert": "probe",
            "capability": "whole_image_origin",
            "measurement": "aigi_discriminator_score",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "aigi_discriminator_score",
              "value": 0.998439,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_fake",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "外部默认",
              "raw_band": {
                "label": "高",
                "english": "high",
                "range": [
                  0.8,
                  1.0
                ],
                "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。 原始分数 [0.8,1]：大幅增强整图 AI 生成嫌疑；可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；降权需可核对的全局反证或本案工具适用性问题。"
              },
              "direction_for_this_value": "greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic",
              "measured_performance": {
                "validation": "C group independent validation",
                "auroc": 0.986,
                "note": "已在本项目验证数据上测得；是历史性能，不保证当前图像或目标数据上的表现。"
              }
            },
            "reading": "AI 生成类预测概率 0.9984（外部判别器的原始输出，未经本地校准）。输入预处理：768×1408 → pad to ≥336 → 15 个 336² 滑窗 → 逐窗 logit 均值 → sigmoid。 Raw scores at or above the 0.5 threshold strengthen whole-image AI-generation suspicion; the upper bands can support overall Fake. A high-band score is not an automatic Fake verdict and not automatic High certainty; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. PROBE returns the model’s predicted probability for the AI-generated/fake class (official classification threshold 0.5; raw score and threshold are preserved). It is an image-level classifier output, NOT calibrated on this project’s target data: it is the detector's own uncalibrated output, never a calibrated probability of Real or Fake. Read the five raw_band bins: lower bins weaken whole-image AI-generation suspicion; the middle bin is near the discriminant threshold and is only a weak directional signal that cannot by itself support overall Fake; upper bins strengthen it. A sufficiently strong score can support overall Fake, but entering the high band is not an automatic Fake verdict and not automatic High certainty. Lower bins weaken suspicion but do not by themselves establish overall Real, and do not exclude local editing. Never report a low PROBE score as Real evidence. Natural appearance, a low local score, or an unmeasured local question does not cancel a strong global score; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. It is not a separate “whole image AI-generated” field and must not be copied into whole_image_generation; it locates nothing and does not decide local manipulation. One measurement is not a cross-expert comparison."
          },
          "tool": "probe"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - probe（E-50ffaeba59）：aigi_discriminator_score=0.998439（该值的方向：greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：已测量（E-50ffaeba59）\n- 局部编辑与定位（local_manipulation）\n  - trufor：尚未测量\n  - pim：尚未测量\n尚可调用（尚未尝试）：trufor、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: [930, 750, 1000, 1000]\nVisual Observation: PROBE 返回后，先检查右下角水印区域的局部响应；水印是可见的非内容结构，不等于内容编辑。\nSuspected Anomalies: 水印区域是高响应候选，但需要确认响应是否恰好落在水印上。\nTool Target & Hypothesis: <call_trufor>[930, 750, 1000, 1000]</call_trufor> —— 检查水印区域的异常与可靠性。\n</planning>\n<call_trufor>[930, 750, 1000, 1000]</call_trufor>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-9424157e61\", \"expert\": \"trufor\", \"capability\": \"local_manipulation\", \"measurement\": \"manipulation_anomaly_score\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"manipulation_anomaly_score\", \"value\": 0.986965, \"range\": [0.0, 1.0], \"direction\": \"higher_is_local_manipulation\", \"direction_for_this_value\": \"above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"the local tool's fixed diagnostic threshold, not fitted as a probability\", \"raw_band\": {\"label\": \"高\", \"english\": \"high\", \"range\": [0.8, 1.0], \"note\": \"仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。\"}}, \"reading\": \"局部篡改检测分数 0.9870（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.\", \"map_coordinates\": {\"space\": \"original_image\", \"bbox_format\": \"[ymin, xmin, ymax, xmax]\", \"bbox_units\": \"normalized_0_1000\", \"note\": \"Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions.\"}, \"artifact_layout\": {\"original_crop\": {\"title\": \"Original image — same region\", \"low_colour\": null, \"high_colour\": null, \"low_label\": \"SAME CROP\", \"high_label\": \"ORIGINAL\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [930, 750, 1000, 1000], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}, \"anomaly_map\": {\"title\": \"TruFor anomaly map — same region\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW response (blue)\", \"high_label\": \"HIGH response (red)\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [930, 750, 1000, 1000], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}, \"confidence_map\": {\"title\": \"TruFor confidence map — same region\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW reliability (blue)\", \"high_label\": \"HIGH reliability (red)\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [930, 750, 1000, 1000], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}}, \"candidate_regions\": [{\"candidate_id\": \"c1\", \"bbox_normalized_1000\": [954, 771, 993, 986], \"sources\": [\"trufor\"], \"rank_score\": 0.082617, \"mean_response\": 0.926137, \"area_fraction\": 0.007958, \"high_response_pixels\": 8605, \"reliability\": 0.975126, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-9424157e61\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [954, 771, 993, 986], \"evidence_id\": \"E-9424157e61\", \"mean_response\": 0.926137, \"area_fraction\": 0.007958, \"high_response_pixels\": 8605, \"reliability\": 0.975126, \"reliability_source\": \"trufor\"}}}], \"candidate_regions_note\": \"Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.\", \"visual_artifacts\": [\"traces/evidence/session_20261207_183520_wm_mnw_imagen_couple__original/model_anomaly_map_E-9424157e61.png\", \"traces/evidence/session_20261207_183520_wm_mnw_imagen_couple__original/model_confidence_map_E-9424157e61.png\"], \"artifact_meaning\": \"Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability.\"}",
          "evidence": {
            "evidence_id": "E-9424157e61",
            "expert": "trufor",
            "capability": "local_manipulation",
            "measurement": "manipulation_anomaly_score",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "manipulation_anomaly_score",
              "value": 0.986965,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_local_manipulation",
              "direction_for_this_value": "above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "the local tool's fixed diagnostic threshold, not fitted as a probability",
              "raw_band": {
                "label": "高",
                "english": "high",
                "range": [
                  0.8,
                  1.0
                ],
                "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。"
              }
            },
            "reading": "局部篡改检测分数 0.9870（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.",
            "map_coordinates": {
              "space": "original_image",
              "bbox_format": "[ymin, xmin, ymax, xmax]",
              "bbox_units": "normalized_0_1000",
              "note": "Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions."
            },
            "artifact_layout": {
              "original_crop": {
                "title": "Original image — same region",
                "low_colour": null,
                "high_colour": null,
                "low_label": "SAME CROP",
                "high_label": "ORIGINAL",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  930,
                  750,
                  1000,
                  1000
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              },
              "anomaly_map": {
                "title": "TruFor anomaly map — same region",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW response (blue)",
                "high_label": "HIGH response (red)",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  930,
                  750,
                  1000,
                  1000
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              },
              "confidence_map": {
                "title": "TruFor confidence map — same region",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW reliability (blue)",
                "high_label": "HIGH reliability (red)",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  930,
                  750,
                  1000,
                  1000
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              }
            },
            "candidate_regions": [
              {
                "candidate_id": "c1",
                "bbox_normalized_1000": [
                  954,
                  771,
                  993,
                  986
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.082617,
                "mean_response": 0.926137,
                "area_fraction": 0.007958,
                "high_response_pixels": 8605,
                "reliability": 0.975126,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-9424157e61",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      954,
                      771,
                      993,
                      986
                    ],
                    "evidence_id": "E-9424157e61",
                    "mean_response": 0.926137,
                    "area_fraction": 0.007958,
                    "high_response_pixels": 8605,
                    "reliability": 0.975126,
                    "reliability_source": "trufor"
                  }
                }
              }
            ],
            "candidate_regions_note": "Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.",
            "visual_artifacts": [
              "traces/evidence/session_20261207_183520_wm_mnw_imagen_couple__original/model_anomaly_map_E-9424157e61.png",
              "traces/evidence/session_20261207_183520_wm_mnw_imagen_couple__original/model_confidence_map_E-9424157e61.png"
            ],
            "artifact_meaning": "Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability."
          },
          "tool": "trufor"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - probe（E-50ffaeba59）：aigi_discriminator_score=0.998439（该值的方向：greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic）\n  - trufor（E-9424157e61）：manipulation_anomaly_score=0.986965（该值的方向：above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：已测量（E-50ffaeba59）\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-9424157e61）\n  - pim：尚未测量\n尚可调用（尚未尝试）：pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [954, 771, 993, 986]，来源 trufor，平均响应 0.926，同区可靠性 0.975，高响应面积 0.8%）。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: [930, 750, 1000, 1000]\nVisual Observation: TruFor 的主要高响应落在右下角水印及其边缘；水印位置、形状和文字可见。再用 PIM 复核同一区域，确认是否有水印之外的内容变化。\nSuspected Anomalies: 水印本身不是内容添加/删除/替换；仍需看水印外是否有独立内容热点。\nTool Target & Hypothesis: <call_pim>[930, 750, 1000, 1000]</call_pim> —— 复核水印区域，PIM 只返回热图。\n</planning>\n<call_pim>[930, 750, 1000, 1000]</call_pim>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-658da65749\", \"expert\": \"pim\", \"capability\": \"local_manipulation\", \"measurement\": \"pim_local_anomaly\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"pim_local_anomaly\", \"value\": null, \"range\": [0.0, 1.0], \"direction\": \"higher_is_local_manipulation\", \"direction_for_this_value\": \"no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"the local tool's fixed diagnostic threshold, not fitted as a probability\", \"raw_band\": null}, \"reading\": \"PIM 局部异常热图：高响应面积 0.0388，峰值 0.9765；该工具没有图级分数。 This local capability returns a local anomaly heatmap and high-response region ONLY; it has NO image-level score and NO confidence map. A bright region is a local candidate, not proof; check it against the original content. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.\", \"map_coordinates\": {\"space\": \"original_image\", \"bbox_format\": \"[ymin, xmin, ymax, xmax]\", \"bbox_units\": \"normalized_0_1000\", \"note\": \"Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions.\"}, \"artifact_layout\": {\"original_crop\": {\"title\": \"Original image — same region\", \"low_colour\": null, \"high_colour\": null, \"low_label\": \"SAME CROP\", \"high_label\": \"ORIGINAL\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [930, 750, 1000, 1000], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}, \"anomaly_map\": {\"title\": \"PIM anomaly map — same region\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW response (blue)\", \"high_label\": \"HIGH response (red)\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [930, 750, 1000, 1000], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}}, \"candidate_regions\": [{\"candidate_id\": \"c2\", \"bbox_normalized_1000\": [94, 257, 289, 477], \"sources\": [\"pim\"], \"rank_score\": 0.167259, \"mean_response\": 0.911859, \"area_fraction\": 0.033645, \"high_response_pixels\": 36382, \"aligned_evidence\": [{\"expert\": \"pim\", \"evidence_id\": \"E-658da65749\", \"panels\": \"PIM anomaly map\"}], \"per_source\": {\"pim\": {\"bbox_normalized_1000\": [94, 257, 289, 477], \"evidence_id\": \"E-658da65749\", \"mean_response\": 0.911859, \"area_fraction\": 0.033645, \"high_response_pixels\": 36382, \"reliability\": null, \"reliability_source\": null}}}, {\"candidate_id\": \"c1\", \"bbox_normalized_1000\": [954, 771, 993, 986], \"sources\": [\"pim\", \"trufor\"], \"rank_score\": 0.082617, \"mean_response\": 0.926137, \"area_fraction\": 0.00798, \"high_response_pixels\": 8629, \"reliability\": 0.975093, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-9424157e61\", \"panels\": \"anomaly + confidence maps\"}, {\"expert\": \"pim\", \"evidence_id\": \"E-658da65749\", \"panels\": \"PIM anomaly map\"}], \"merged_from\": [\"pim\", \"trufor\"], \"merge_iou\": 0.638197, \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [954, 771, 993, 986], \"evidence_id\": \"E-9424157e61\", \"mean_response\": 0.926137, \"area_fraction\": 0.007958, \"high_response_pixels\": 8605, \"reliability\": 0.975126, \"reliability_source\": \"trufor\"}, \"pim\": {\"bbox_normalized_1000\": [954, 781, 990, 983], \"evidence_id\": \"E-658da65749\", \"mean_response\": 0.661922, \"area_fraction\": 0.005115, \"high_response_pixels\": 5531, \"reliability\": null, \"reliability_source\": null}}, \"overlap\": {\"bbox_normalized_1000\": [955, 781, 990, 983], \"area_fraction\": 0.005093, \"high_response_pixels\": 5507, \"mask_iou\": 0.638197, \"overlap_fraction_of_trufor\": 0.639977, \"overlap_fraction_of_pim\": 0.995661, \"trufor_reliability_mean\": 0.977198, \"trufor_reliability_source\": \"trufor\"}}], \"candidate_regions_note\": \"Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.\", \"visual_artifacts\": [\"traces/evidence/session_20261207_183520_wm_mnw_imagen_couple__original/model_anomaly_map_E-658da65749.png\"], \"artifact_meaning\": \"Attached order: original crop, anomaly-map crop. This tool returns NO confidence map and NO image-level score; the two panels show the SAME original-image region at the same content size. If the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a second measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. For the SAME region, say what is visible in the original, what the anomaly response is there, and how that combination supports or limits the local conclusion. A bright anomaly is a candidate, not proof; do not assert a specific edit process from it. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The map is not a whole-image generation score.\"}",
          "evidence": {
            "evidence_id": "E-658da65749",
            "expert": "pim",
            "capability": "local_manipulation",
            "measurement": "pim_local_anomaly",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "pim_local_anomaly",
              "value": null,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_local_manipulation",
              "direction_for_this_value": "no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "the local tool's fixed diagnostic threshold, not fitted as a probability",
              "raw_band": null
            },
            "reading": "PIM 局部异常热图：高响应面积 0.0388，峰值 0.9765；该工具没有图级分数。 This local capability returns a local anomaly heatmap and high-response region ONLY; it has NO image-level score and NO confidence map. A bright region is a local candidate, not proof; check it against the original content. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.",
            "map_coordinates": {
              "space": "original_image",
              "bbox_format": "[ymin, xmin, ymax, xmax]",
              "bbox_units": "normalized_0_1000",
              "note": "Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions."
            },
            "artifact_layout": {
              "original_crop": {
                "title": "Original image — same region",
                "low_colour": null,
                "high_colour": null,
                "low_label": "SAME CROP",
                "high_label": "ORIGINAL",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  930,
                  750,
                  1000,
                  1000
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              },
              "anomaly_map": {
                "title": "PIM anomaly map — same region",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW response (blue)",
                "high_label": "HIGH response (red)",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  930,
                  750,
                  1000,
                  1000
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              }
            },
            "candidate_regions": [
              {
                "candidate_id": "c2",
                "bbox_normalized_1000": [
                  94,
                  257,
                  289,
                  477
                ],
                "sources": [
                  "pim"
                ],
                "rank_score": 0.167259,
                "mean_response": 0.911859,
                "area_fraction": 0.033645,
                "high_response_pixels": 36382,
                "aligned_evidence": [
                  {
                    "expert": "pim",
                    "evidence_id": "E-658da65749",
                    "panels": "PIM anomaly map"
                  }
                ],
                "per_source": {
                  "pim": {
                    "bbox_normalized_1000": [
                      94,
                      257,
                      289,
                      477
                    ],
                    "evidence_id": "E-658da65749",
                    "mean_response": 0.911859,
                    "area_fraction": 0.033645,
                    "high_response_pixels": 36382,
                    "reliability": null,
                    "reliability_source": null
                  }
                }
              },
              {
                "candidate_id": "c1",
                "bbox_normalized_1000": [
                  954,
                  771,
                  993,
                  986
                ],
                "sources": [
                  "pim",
                  "trufor"
                ],
                "rank_score": 0.082617,
                "mean_response": 0.926137,
                "area_fraction": 0.00798,
                "high_response_pixels": 8629,
                "reliability": 0.975093,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-9424157e61",
                    "panels": "anomaly + confidence maps"
                  },
                  {
                    "expert": "pim",
                    "evidence_id": "E-658da65749",
                    "panels": "PIM anomaly map"
                  }
                ],
                "merged_from": [
                  "pim",
                  "trufor"
                ],
                "merge_iou": 0.638197,
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      954,
                      771,
                      993,
                      986
                    ],
                    "evidence_id": "E-9424157e61",
                    "mean_response": 0.926137,
                    "area_fraction": 0.007958,
                    "high_response_pixels": 8605,
                    "reliability": 0.975126,
                    "reliability_source": "trufor"
                  },
                  "pim": {
                    "bbox_normalized_1000": [
                      954,
                      781,
                      990,
                      983
                    ],
                    "evidence_id": "E-658da65749",
                    "mean_response": 0.661922,
                    "area_fraction": 0.005115,
                    "high_response_pixels": 5531,
                    "reliability": null,
                    "reliability_source": null
                  }
                },
                "overlap": {
                  "bbox_normalized_1000": [
                    955,
                    781,
                    990,
                    983
                  ],
                  "area_fraction": 0.005093,
                  "high_response_pixels": 5507,
                  "mask_iou": 0.638197,
                  "overlap_fraction_of_trufor": 0.639977,
                  "overlap_fraction_of_pim": 0.995661,
                  "trufor_reliability_mean": 0.977198,
                  "trufor_reliability_source": "trufor"
                }
              }
            ],
            "candidate_regions_note": "Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.",
            "visual_artifacts": [
              "traces/evidence/session_20261207_183520_wm_mnw_imagen_couple__original/model_anomaly_map_E-658da65749.png"
            ],
            "artifact_meaning": "Attached order: original crop, anomaly-map crop. This tool returns NO confidence map and NO image-level score; the two panels show the SAME original-image region at the same content size. If the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a second measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. For the SAME region, say what is visible in the original, what the anomaly response is there, and how that combination supports or limits the local conclusion. A bright anomaly is a candidate, not proof; do not assert a specific edit process from it. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The map is not a whole-image generation score."
          },
          "tool": "pim"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - probe（E-50ffaeba59）：aigi_discriminator_score=0.998439（该值的方向：greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic）\n  - trufor（E-9424157e61）：manipulation_anomaly_score=0.986965（该值的方向：above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment）\n  - pim（E-658da65749）：pim_local_anomaly=None（该值的方向：no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：已测量（E-50ffaeba59）\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-9424157e61）\n  - pim：已测量（E-658da65749）\n尚可调用（尚未尝试）：（无）。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 深判局部证据提示：本次 `pim` 返回主要候选 c2（bbox [94, 257, 289, 477]，来源 pim，平均响应 0.912，同区可靠性 不可用，高响应面积 3.4%）；另有 1 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]"
        }
      ],
      "image_path": "sft_data/deep_sft_v2_20261207/inputs/wm_mnw_imagen_couple__original.jpg",
      "source_image": "sft_data/deep_sft_v2_20261207/inputs/wm_mnw_imagen_couple__original.jpg",
      "source_trace": "sft_data/deep_sft_v2_20261207/traces/forensic_sft_session_20261207_183520_wm_mnw_imagen_couple__original.json",
      "evidence_summary": {
        "probe": {
          "score": 0.998439,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": null,
          "peak_normalized_1000": null,
          "high_response_fraction": null,
          "confidence_mean": null,
          "low_confidence_fraction": null
        },
        "trufor": {
          "score": 0.986965,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": 0.9997654557228088,
          "peak_normalized_1000": [
            962,
            778
          ],
          "high_response_fraction": 0.007957689689867424,
          "confidence_mean": 0.9853830679568835,
          "low_confidence_fraction": 0.0
        },
        "pim": {
          "score": null,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": 0.9764705896377563,
          "peak_normalized_1000": [
            167,
            347
          ],
          "high_response_fraction": 0.03876009854403409,
          "confidence_mean": null,
          "low_confidence_fraction": null
        }
      },
      "assets": {
        "original": "assets/wm_mnw_imagen_couple__original/original.jpg",
        "mask": null,
        "mask_status": "not_applicable",
        "tools": {
          "probe": {
            "anomaly": null,
            "confidence": null,
            "region": null
          },
          "trufor": {
            "anomaly": "assets/wm_mnw_imagen_couple__original/trufor_anomaly.png",
            "confidence": "assets/wm_mnw_imagen_couple__original/trufor_confidence.png",
            "region": null
          },
          "pim": {
            "anomaly": "assets/wm_mnw_imagen_couple__original/pim_anomaly.png",
            "confidence": null,
            "region": null
          }
        },
        "offline_trufor": null,
        "trace": "traces/wm_mnw_imagen_couple__original.json",
        "missing": []
      },
      "offline": {
        "post_target": [],
        "final_verdict": {
          "verdict": "Fake",
          "verdict_status": "model_concluded",
          "certainty": "High",
          "verdict_schema": "certainty_v1",
          "request_mode": "deep",
          "local_followup_hints": [
            {
              "after_expert": "trufor_expert",
              "other_tools": [
                "pim"
              ]
            }
          ],
          "deep_local_evidence_hints": [
            {
              "note": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [954, 771, 993, 986]，来源 trufor，平均响应 0.926，同区可靠性 0.975，高响应面积 0.8%）。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]",
              "source": "trufor_expert",
              "tool": "trufor",
              "candidate_id": "c1",
              "bbox_normalized_1000": [
                954,
                771,
                993,
                986
              ],
              "sources": [
                "trufor"
              ],
              "mean_response": 0.926137,
              "reliability": 0.975126,
              "area_fraction": 0.007958,
              "other_candidates": 0,
              "followup_candidates": [],
              "followup_candidate_ids": []
            },
            {
              "note": "[System: 深判局部证据提示：本次 `pim` 返回主要候选 c2（bbox [94, 257, 289, 477]，来源 pim，平均响应 0.912，同区可靠性 不可用，高响应面积 3.4%）；另有 1 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]",
              "source": "pim_expert",
              "tool": "pim",
              "candidate_id": "c2",
              "bbox_normalized_1000": [
                94,
                257,
                289,
                477
              ],
              "sources": [
                "pim"
              ],
              "mean_response": 0.911859,
              "reliability": null,
              "area_fraction": 0.033645,
              "other_candidates": 1,
              "followup_candidates": [],
              "followup_candidate_ids": []
            }
          ],
          "tool_status": {
            "measured": [
              {
                "tool": "probe",
                "source": "probe_dino_expert",
                "evidence_id": "E-50ffaeba59"
              },
              {
                "tool": "trufor",
                "source": "trufor_expert",
                "evidence_id": "E-9424157e61"
              },
              {
                "tool": "pim",
                "source": "pim_expert",
                "evidence_id": "E-658da65749"
              }
            ],
            "failed": [],
            "not_called": [],
            "text": "工具状态：已测量 probe(E-50ffaeba59)、trufor(E-9424157e61)、pim(E-658da65749)；失败 无；未调用 无。"
          },
          "report": "工具状态：已测量 probe(E-50ffaeba59)、trufor(E-9424157e61)、pim(E-658da65749)；失败 无；未调用 无。 PROBE 高档支持总体 Fake；TruFor 的局部高响应落在右下角可见水印上，PIM 峰值不在水印且未形成内容变化，局部 Not tampered。",
          "synthesis": "PROBE 高档支持总体 Fake；TruFor 的高响应恰好落在右下角 Imagen 水印，水印是非内容结构；PIM 的峰值在别处但没有连贯内容变化边界，局部 Not tampered，总体 Fake。",
          "local_manipulation": "Not tampered",
          "suspicious_regions": [],
          "primary_evidence": [
            "E-50ffaeba59",
            "E-9424157e61",
            "E-658da65749"
          ],
          "policy_reason": "model_concluded",
          "policy_reasons": [
            "model_concluded"
          ],
          "model_candidate": "Fake",
          "evidence_check": {
            "status": "pass",
            "findings": [],
            "candidates": [],
            "same_region_check": {
              "status": "pass",
              "findings": []
            },
            "entry": "candidate",
            "caveat": "未命中不等于已证明忠实：检查只覆盖已定义的模式"
          },
          "coverage_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "certainty_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "synthesis_check": {
            "status": "pass",
            "feedback": null,
            "original_output": null,
            "remaining_missing": false
          },
          "conclusion": {
            "source": "candidate",
            "calls": [],
            "calls_executed": true,
            "verdict_parse": "ok"
          },
          "whole_image_generation": "Fake",
          "output_schema": "deep_overall_truth_v1",
          "whole_image_generation_semantics": "overall_truth"
        },
        "note": "v2 轨迹；目标轮之后的补测无。"
      },
      "missing": [],
      "controlled_watermark": true
    },
    {
      "sample_id": "autosplice__45883__1__q95",
      "class": "high_probe_edited_local_uncertain",
      "class_label": "高 PROBE 编辑图 / 局部 Uncertain",
      "dataset": "AutoSplice",
      "source_id": "45883",
      "truth": {
        "overall": "Fake",
        "source_whole": "Real",
        "local": "Tampered"
      },
      "controller_whole": "Fake",
      "target_action": "verdict",
      "target_kind": "final",
      "target_provenance": "rewrite",
      "change_type": "rewrite",
      "reason": "Edited image, high PROBE 0.9802: overall Fake while local stays Uncertain; do not use natural lighting to lower the global score.",
      "target_text": "<reasoning>\nTruFor 的局部分数为 0.44205，低于阈值；高响应只落在面部/颈部一小片，同区可靠性中等偏低。PIM 的热图仍主要覆盖面部/颈部，没有覆盖头发和肩部的大部分疑点，也没有形成连贯的内容变化边界；局部因此保留 Uncertain，而不是 Tampered 或 Not tampered。PROBE 的原始分数为 0.980206，位于 [0.8,1] 高档，大幅增强整图 AI 生成嫌疑，可支持总体 Fake；自然光照或局部 Uncertain 不能压低这个全局强信号，本案也没有可核对的全局反证。因此总体判 Fake，局部 Uncertain。\n</reasoning>\n<verdict>\n{\"verdict\": \"Fake\", \"local_manipulation\": \"Uncertain\", \"suspicious_regions\": [], \"certainty\": \"Medium\", \"primary_evidence\": [\"E-19bd224080\", \"E-aeec9c0290\", \"E-abb7a188be\"], \"report\": \"PROBE 高档支持总体 Fake；TruFor/PIM 只在面部/颈部有局部响应，未形成连贯内容边界，局部 Uncertain。\", \"synthesis\": \"PROBE 高档大幅增强整图 AI 生成嫌疑，自然光照和局部 Uncertain 不能压低该全局信号，总体 Fake；TruFor/PIM 的热图覆盖不足，局部 Uncertain。\"}\n</verdict>",
      "target_verdict": {
        "verdict": "Fake",
        "local_manipulation": "Uncertain",
        "suspicious_regions": [],
        "certainty": "Medium",
        "primary_evidence": [
          "E-19bd224080",
          "E-aeec9c0290",
          "E-abb7a188be"
        ],
        "report": "PROBE 高档支持总体 Fake；TruFor/PIM 只在面部/颈部有局部响应，未形成连贯内容边界，局部 Uncertain。",
        "synthesis": "PROBE 高档大幅增强整图 AI 生成嫌疑，自然光照和局部 Uncertain 不能压低该全局信号，总体 Fake；TruFor/PIM 的热图覆盖不足，局部 Uncertain。"
      },
      "before": [
        {
          "from": "user",
          "kind": "image",
          "text": "<image>\n请分析这张图像的真实性，并使用法证工具箱开展多轮质证。"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: [10, 50, 360, 220]\nVisual Observation: 女子对着麦克风唱歌，头部/上身与背景之间略有生硬；先检查该区域的局部响应。\nSuspected Anomalies: 头部/上身是具体疑点。\nTool Target & Hypothesis: <call_trufor>[10, 50, 360, 220]</call_trufor> —— 检查局部异常与可靠性。\n</planning>\n<call_trufor>[10, 50, 360, 220]</call_trufor>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-aeec9c0290\", \"expert\": \"trufor\", \"capability\": \"local_manipulation\", \"measurement\": \"manipulation_anomaly_score\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"manipulation_anomaly_score\", \"value\": 0.44205, \"range\": [0.0, 1.0], \"direction\": \"higher_is_local_manipulation\", \"direction_for_this_value\": \"below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"the local tool's fixed diagnostic threshold, not fitted as a probability\", \"raw_band\": {\"label\": \"中间区间\", \"english\": \"middle\", \"range\": [0.4, 0.6], \"note\": \"仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。\"}}, \"reading\": \"局部篡改检测分数 0.4420（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.\", \"map_coordinates\": {\"space\": \"original_image\", \"bbox_format\": \"[ymin, xmin, ymax, xmax]\", \"bbox_units\": \"normalized_0_1000\", \"note\": \"Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions.\"}, \"artifact_layout\": {\"original_crop\": {\"title\": \"Original image — same region\", \"low_colour\": null, \"high_colour\": null, \"low_label\": \"SAME CROP\", \"high_label\": \"ORIGINAL\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [10, 50, 360, 220], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}, \"anomaly_map\": {\"title\": \"TruFor anomaly map — same region\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW response (blue)\", \"high_label\": \"HIGH response (red)\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [10, 50, 360, 220], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}, \"confidence_map\": {\"title\": \"TruFor confidence map — same region\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW reliability (blue)\", \"high_label\": \"HIGH reliability (red)\", \"content_area\": \"requested inspection crop\", \"inspection_region_source\": \"model_bbox\", \"region_normalized_1000\": [10, 50, 360, 220], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it.\"}}, \"candidate_regions\": [{\"candidate_id\": \"c1\", \"bbox_normalized_1000\": [553, 70, 804, 363], \"sources\": [\"trufor\"], \"rank_score\": 0.134432, \"mean_response\": 0.657379, \"area_fraction\": 0.041819, \"high_response_pixels\": 3929, \"reliability\": 0.480182, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-aeec9c0290\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [553, 70, 804, 363], \"evidence_id\": \"E-aeec9c0290\", \"mean_response\": 0.657379, \"area_fraction\": 0.041819, \"high_response_pixels\": 3929, \"reliability\": 0.480182, \"reliability_source\": \"trufor\"}}}, {\"candidate_id\": \"c2\", \"bbox_normalized_1000\": [447, 586, 757, 898], \"sources\": [\"trufor\"], \"rank_score\": 0.122209, \"mean_response\": 0.730431, \"area_fraction\": 0.027993, \"high_response_pixels\": 2630, \"reliability\": 0.370203, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-aeec9c0290\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [447, 586, 757, 898], \"evidence_id\": \"E-aeec9c0290\", \"mean_response\": 0.730431, \"area_fraction\": 0.027993, \"high_response_pixels\": 2630, \"reliability\": 0.370203, \"reliability_source\": \"trufor\"}}}, {\"candidate_id\": \"c3\", \"bbox_normalized_1000\": [627, 848, 651, 859], \"sources\": [\"trufor\"], \"rank_score\": 0.007276, \"mean_response\": 0.540918, \"area_fraction\": 0.000181, \"high_response_pixels\": 17, \"reliability\": 0.571982, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-aeec9c0290\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [627, 848, 651, 859], \"evidence_id\": \"E-aeec9c0290\", \"mean_response\": 0.540918, \"area_fraction\": 0.000181, \"high_response_pixels\": 17, \"reliability\": 0.571982, \"reliability_source\": \"trufor\"}}}], \"candidate_regions_note\": \"Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.\", \"visual_artifacts\": [\"traces/evidence/session_20261207_183533_45883_1/model_anomaly_map_E-aeec9c0290.png\", \"traces/evidence/session_20261207_183533_45883_1/model_confidence_map_E-aeec9c0290.png\"], \"artifact_meaning\": \"Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability.\"}",
          "evidence": {
            "evidence_id": "E-aeec9c0290",
            "expert": "trufor",
            "capability": "local_manipulation",
            "measurement": "manipulation_anomaly_score",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "manipulation_anomaly_score",
              "value": 0.44205,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_local_manipulation",
              "direction_for_this_value": "below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "the local tool's fixed diagnostic threshold, not fitted as a probability",
              "raw_band": {
                "label": "中间区间",
                "english": "middle",
                "range": [
                  0.4,
                  0.6
                ],
                "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。"
              }
            },
            "reading": "局部篡改检测分数 0.4420（外部判别器的原始输出，未经本地校准）。输入预处理：原图直接前向（TruFor 自行缩放），输出 map/conf/score。 This local capability returns a LOCAL manipulation score plus, when the tool supports it, anomaly/confidence maps aligned to the original image. A high score or bright map is a local candidate, not proof; the confidence map says where the map is reliable. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.",
            "map_coordinates": {
              "space": "original_image",
              "bbox_format": "[ymin, xmin, ymax, xmax]",
              "bbox_units": "normalized_0_1000",
              "note": "Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions."
            },
            "artifact_layout": {
              "original_crop": {
                "title": "Original image — same region",
                "low_colour": null,
                "high_colour": null,
                "low_label": "SAME CROP",
                "high_label": "ORIGINAL",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  10,
                  50,
                  360,
                  220
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              },
              "anomaly_map": {
                "title": "TruFor anomaly map — same region",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW response (blue)",
                "high_label": "HIGH response (red)",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  10,
                  50,
                  360,
                  220
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              },
              "confidence_map": {
                "title": "TruFor confidence map — same region",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW reliability (blue)",
                "high_label": "HIGH reliability (red)",
                "content_area": "requested inspection crop",
                "inspection_region_source": "model_bbox",
                "region_normalized_1000": [
                  10,
                  50,
                  360,
                  220
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This is the inspection crop requested by your own call; the three panels share it."
              }
            },
            "candidate_regions": [
              {
                "candidate_id": "c1",
                "bbox_normalized_1000": [
                  553,
                  70,
                  804,
                  363
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.134432,
                "mean_response": 0.657379,
                "area_fraction": 0.041819,
                "high_response_pixels": 3929,
                "reliability": 0.480182,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-aeec9c0290",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      553,
                      70,
                      804,
                      363
                    ],
                    "evidence_id": "E-aeec9c0290",
                    "mean_response": 0.657379,
                    "area_fraction": 0.041819,
                    "high_response_pixels": 3929,
                    "reliability": 0.480182,
                    "reliability_source": "trufor"
                  }
                }
              },
              {
                "candidate_id": "c2",
                "bbox_normalized_1000": [
                  447,
                  586,
                  757,
                  898
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.122209,
                "mean_response": 0.730431,
                "area_fraction": 0.027993,
                "high_response_pixels": 2630,
                "reliability": 0.370203,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-aeec9c0290",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      447,
                      586,
                      757,
                      898
                    ],
                    "evidence_id": "E-aeec9c0290",
                    "mean_response": 0.730431,
                    "area_fraction": 0.027993,
                    "high_response_pixels": 2630,
                    "reliability": 0.370203,
                    "reliability_source": "trufor"
                  }
                }
              },
              {
                "candidate_id": "c3",
                "bbox_normalized_1000": [
                  627,
                  848,
                  651,
                  859
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.007276,
                "mean_response": 0.540918,
                "area_fraction": 0.000181,
                "high_response_pixels": 17,
                "reliability": 0.571982,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-aeec9c0290",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      627,
                      848,
                      651,
                      859
                    ],
                    "evidence_id": "E-aeec9c0290",
                    "mean_response": 0.540918,
                    "area_fraction": 0.000181,
                    "high_response_pixels": 17,
                    "reliability": 0.571982,
                    "reliability_source": "trufor"
                  }
                }
              }
            ],
            "candidate_regions_note": "Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.",
            "visual_artifacts": [
              "traces/evidence/session_20261207_183533_45883_1/model_anomaly_map_E-aeec9c0290.png",
              "traces/evidence/session_20261207_183533_45883_1/model_confidence_map_E-aeec9c0290.png"
            ],
            "artifact_meaning": "Attached order: original crop, anomaly-map crop, confidence-map crop. All three panels show the SAME original-image region at the same content size; titles and legends are outside the content. If the layout says the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a new measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. In the confidence map, blue = low reliability and red = high reliability. For the SAME region, first say what is visible in the original, then what the anomaly response is there, then what the reliability is there, then how that combination supports or limits the local conclusion. Do not transfer a red background from the reliability map onto the object; check the object's own location. A bright anomaly is a candidate, not proof; low reliability means do not rely on it. Do not assert a specific edit process (for example 'text was added later') from an anomaly map. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The score is not a whole-image generation probability."
          },
          "tool": "trufor"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - trufor（E-aeec9c0290）：manipulation_anomaly_score=0.44205（该值的方向：below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：尚未测量\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-aeec9c0290）\n  - pim：尚未测量\n尚可调用（尚未尝试）：probe、pim。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [553, 70, 804, 363]，来源 trufor，平均响应 0.657，同区可靠性 0.480，高响应面积 4.2%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: [10, 50, 360, 220]\nVisual Observation: TruFor 的高响应只覆盖面部/颈部一小片，可靠性中等偏低；头部/肩部的大部分疑点未被覆盖。\nSuspected Anomalies: 需要 PIM 复核同一区域，确认是否能补出连贯的内容边界。\nTool Target & Hypothesis: <call_pim></call_pim> —— 同区覆盖不足，补一张热图。\n</planning>\n<call_pim></call_pim>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-abb7a188be\", \"expert\": \"pim\", \"capability\": \"local_manipulation\", \"measurement\": \"pim_local_anomaly\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"pim_local_anomaly\", \"value\": null, \"range\": [0.0, 1.0], \"direction\": \"higher_is_local_manipulation\", \"direction_for_this_value\": \"no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"the local tool's fixed diagnostic threshold, not fitted as a probability\", \"raw_band\": null}, \"reading\": \"PIM 局部异常热图：高响应面积 0.2435，峰值 0.9961；该工具没有图级分数。 This local capability returns a local anomaly heatmap and high-response region ONLY; it has NO image-level score and NO confidence map. A bright region is a local candidate, not proof; check it against the original content. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.\", \"map_coordinates\": {\"space\": \"original_image\", \"bbox_format\": \"[ymin, xmin, ymax, xmax]\", \"bbox_units\": \"normalized_0_1000\", \"note\": \"Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions.\"}, \"artifact_layout\": {\"original_crop\": {\"title\": \"Original image — high-response crop\", \"low_colour\": null, \"high_colour\": null, \"low_label\": \"SAME CROP\", \"high_label\": \"ORIGINAL\", \"content_area\": \"high-response inspection crop\", \"inspection_region_source\": \"anomaly_region\", \"region_normalized_1000\": [117, 168, 1000, 969], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe.\"}, \"anomaly_map\": {\"title\": \"PIM anomaly map — high-response crop\", \"low_colour\": \"blue\", \"high_colour\": \"red\", \"low_label\": \"LOW response (blue)\", \"high_label\": \"HIGH response (red)\", \"content_area\": \"high-response inspection crop\", \"inspection_region_source\": \"anomaly_region\", \"region_normalized_1000\": [117, 168, 1000, 969], \"note\": \"The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe.\"}}, \"candidate_regions\": [{\"candidate_id\": \"c4\", \"bbox_normalized_1000\": [142, 254, 662, 828], \"sources\": [\"pim\"], \"rank_score\": 0.338138, \"mean_response\": 0.804511, \"area_fraction\": 0.176654, \"high_response_pixels\": 16597, \"aligned_evidence\": [{\"expert\": \"pim\", \"evidence_id\": \"E-abb7a188be\", \"panels\": \"PIM anomaly map\"}], \"per_source\": {\"pim\": {\"bbox_normalized_1000\": [142, 254, 662, 828], \"evidence_id\": \"E-abb7a188be\", \"mean_response\": 0.804511, \"area_fraction\": 0.176654, \"high_response_pixels\": 16597, \"reliability\": null, \"reliability_source\": null}}}, {\"candidate_id\": \"c1\", \"bbox_normalized_1000\": [553, 70, 804, 363], \"sources\": [\"trufor\"], \"rank_score\": 0.134432, \"mean_response\": 0.657379, \"area_fraction\": 0.041819, \"high_response_pixels\": 3929, \"reliability\": 0.480182, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-aeec9c0290\", \"panels\": \"anomaly + confidence maps\"}], \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [553, 70, 804, 363], \"evidence_id\": \"E-aeec9c0290\", \"mean_response\": 0.657379, \"area_fraction\": 0.041819, \"high_response_pixels\": 3929, \"reliability\": 0.480182, \"reliability_source\": \"trufor\"}}}, {\"candidate_id\": \"c2\", \"bbox_normalized_1000\": [447, 586, 757, 906], \"sources\": [\"pim\", \"trufor\"], \"rank_score\": 0.122209, \"mean_response\": 0.743234, \"area_fraction\": 0.035582, \"high_response_pixels\": 3343, \"reliability\": 0.432132, \"reliability_source\": \"trufor\", \"aligned_evidence\": [{\"expert\": \"trufor\", \"evidence_id\": \"E-aeec9c0290\", \"panels\": \"anomaly + confidence maps\"}, {\"expert\": \"pim\", \"evidence_id\": \"E-abb7a188be\", \"panels\": \"PIM anomaly map\"}], \"merged_from\": [\"pim\", \"trufor\"], \"merge_iou\": 0.21029, \"per_source\": {\"trufor\": {\"bbox_normalized_1000\": [447, 586, 757, 898], \"evidence_id\": \"E-aeec9c0290\", \"mean_response\": 0.730431, \"area_fraction\": 0.027993, \"high_response_pixels\": 2630, \"reliability\": 0.370203, \"reliability_source\": \"trufor\"}, \"pim\": {\"bbox_normalized_1000\": [548, 703, 719, 906], \"evidence_id\": \"E-abb7a188be\", \"mean_response\": 0.743234, \"area_fraction\": 0.015072, \"high_response_pixels\": 1416, \"reliability\": null, \"reliability_source\": null}}, \"overlap\": {\"bbox_normalized_1000\": [548, 703, 719, 898], \"area_fraction\": 0.007483, \"high_response_pixels\": 703, \"mask_iou\": 0.21029, \"overlap_fraction_of_trufor\": 0.2673, \"overlap_fraction_of_pim\": 0.496469, \"trufor_reliability_mean\": 0.289913, \"trufor_reliability_source\": \"trufor\"}}], \"candidate_regions_note\": \"Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.\", \"visual_artifacts\": [\"traces/evidence/session_20261207_183533_45883_1/model_anomaly_map_E-abb7a188be.png\"], \"artifact_meaning\": \"Attached order: original crop, anomaly-map crop. This tool returns NO confidence map and NO image-level score; the two panels show the SAME original-image region at the same content size. If the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a second measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. For the SAME region, say what is visible in the original, what the anomaly response is there, and how that combination supports or limits the local conclusion. A bright anomaly is a candidate, not proof; do not assert a specific edit process from it. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The map is not a whole-image generation score.\"}",
          "evidence": {
            "evidence_id": "E-abb7a188be",
            "expert": "pim",
            "capability": "local_manipulation",
            "measurement": "pim_local_anomaly",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "pim_local_anomaly",
              "value": null,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_local_manipulation",
              "direction_for_this_value": "no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "the local tool's fixed diagnostic threshold, not fitted as a probability",
              "raw_band": null
            },
            "reading": "PIM 局部异常热图：高响应面积 0.2435，峰值 0.9961；该工具没有图级分数。 This local capability returns a local anomaly heatmap and high-response region ONLY; it has NO image-level score and NO confidence map. A bright region is a local candidate, not proof; check it against the original content. This is not a whole-image AI-generation score; use a whole-image origin tool for that question.",
            "map_coordinates": {
              "space": "original_image",
              "bbox_format": "[ymin, xmin, ymax, xmax]",
              "bbox_units": "normalized_0_1000",
              "note": "Bbox values are normalized to [0,1000]. Pixel width/height, canvas size and content-box values are not bbox values; never copy them into suspicious_regions."
            },
            "artifact_layout": {
              "original_crop": {
                "title": "Original image — high-response crop",
                "low_colour": null,
                "high_colour": null,
                "low_label": "SAME CROP",
                "high_label": "ORIGINAL",
                "content_area": "high-response inspection crop",
                "inspection_region_source": "anomaly_region",
                "region_normalized_1000": [
                  117,
                  168,
                  1000,
                  969
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe."
              },
              "anomaly_map": {
                "title": "PIM anomaly map — high-response crop",
                "low_colour": "blue",
                "high_colour": "red",
                "low_label": "LOW response (blue)",
                "high_label": "HIGH response (red)",
                "content_area": "high-response inspection crop",
                "inspection_region_source": "anomaly_region",
                "region_normalized_1000": [
                  117,
                  168,
                  1000,
                  969
                ],
                "note": "The panels show the SAME content region at the same content size. Titles and legends are outside the content. Never use a pixel size or layout value as a bbox. This crop was suggested by the existing anomaly map's high-response region; it covers the map's high-response pixels (with a small context margin) and is a candidate, not proof and not a second measurement. It may be used as a starting local region, but keep it distinct from the original-image content you describe."
              }
            },
            "candidate_regions": [
              {
                "candidate_id": "c4",
                "bbox_normalized_1000": [
                  142,
                  254,
                  662,
                  828
                ],
                "sources": [
                  "pim"
                ],
                "rank_score": 0.338138,
                "mean_response": 0.804511,
                "area_fraction": 0.176654,
                "high_response_pixels": 16597,
                "aligned_evidence": [
                  {
                    "expert": "pim",
                    "evidence_id": "E-abb7a188be",
                    "panels": "PIM anomaly map"
                  }
                ],
                "per_source": {
                  "pim": {
                    "bbox_normalized_1000": [
                      142,
                      254,
                      662,
                      828
                    ],
                    "evidence_id": "E-abb7a188be",
                    "mean_response": 0.804511,
                    "area_fraction": 0.176654,
                    "high_response_pixels": 16597,
                    "reliability": null,
                    "reliability_source": null
                  }
                }
              },
              {
                "candidate_id": "c1",
                "bbox_normalized_1000": [
                  553,
                  70,
                  804,
                  363
                ],
                "sources": [
                  "trufor"
                ],
                "rank_score": 0.134432,
                "mean_response": 0.657379,
                "area_fraction": 0.041819,
                "high_response_pixels": 3929,
                "reliability": 0.480182,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-aeec9c0290",
                    "panels": "anomaly + confidence maps"
                  }
                ],
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      553,
                      70,
                      804,
                      363
                    ],
                    "evidence_id": "E-aeec9c0290",
                    "mean_response": 0.657379,
                    "area_fraction": 0.041819,
                    "high_response_pixels": 3929,
                    "reliability": 0.480182,
                    "reliability_source": "trufor"
                  }
                }
              },
              {
                "candidate_id": "c2",
                "bbox_normalized_1000": [
                  447,
                  586,
                  757,
                  906
                ],
                "sources": [
                  "pim",
                  "trufor"
                ],
                "rank_score": 0.122209,
                "mean_response": 0.743234,
                "area_fraction": 0.035582,
                "high_response_pixels": 3343,
                "reliability": 0.432132,
                "reliability_source": "trufor",
                "aligned_evidence": [
                  {
                    "expert": "trufor",
                    "evidence_id": "E-aeec9c0290",
                    "panels": "anomaly + confidence maps"
                  },
                  {
                    "expert": "pim",
                    "evidence_id": "E-abb7a188be",
                    "panels": "PIM anomaly map"
                  }
                ],
                "merged_from": [
                  "pim",
                  "trufor"
                ],
                "merge_iou": 0.21029,
                "per_source": {
                  "trufor": {
                    "bbox_normalized_1000": [
                      447,
                      586,
                      757,
                      898
                    ],
                    "evidence_id": "E-aeec9c0290",
                    "mean_response": 0.730431,
                    "area_fraction": 0.027993,
                    "high_response_pixels": 2630,
                    "reliability": 0.370203,
                    "reliability_source": "trufor"
                  },
                  "pim": {
                    "bbox_normalized_1000": [
                      548,
                      703,
                      719,
                      906
                    ],
                    "evidence_id": "E-abb7a188be",
                    "mean_response": 0.743234,
                    "area_fraction": 0.015072,
                    "high_response_pixels": 1416,
                    "reliability": null,
                    "reliability_source": null
                  }
                },
                "overlap": {
                  "bbox_normalized_1000": [
                    548,
                    703,
                    719,
                    898
                  ],
                  "area_fraction": 0.007483,
                  "high_response_pixels": 703,
                  "mask_iou": 0.21029,
                  "overlap_fraction_of_trufor": 0.2673,
                  "overlap_fraction_of_pim": 0.496469,
                  "trufor_reliability_mean": 0.289913,
                  "trufor_reliability_source": "trufor"
                }
              }
            ],
            "candidate_regions_note": "Numbered candidate regions are evidence references from the same delivered local maps; they are not labels and not a new measurement. The list is ranked by mean response x sqrt(area fraction) and shows at most the first 3 candidates. `bbox_normalized_1000` uses original-image [ymin, xmin, ymax, xmax]. `sources` names the local expert(s) whose masks produced the candidate; `aligned_evidence` names the corresponding evidence_id and panels, and `reliability` is the available same-region TruFor confidence (null when PIM is the only source). `per_source` keeps each expert's own hotspot statistics: `per_source.trufor` and `per_source.pim` each give their own bbox, mean response, area and evidence_id; PIM reliability is null because PIM provides no confidence map. `overlap` is the actual mask intersection of the two hotspots, with its bbox, area fraction, IoU, and `trufor_reliability_mean` computed only inside that intersection. Overlap and reliability are descriptive: they do not add to the score and do not remove candidates. If you accept a candidate, cite its `candidate_id` in your reasoning and use its bbox in `suspicious_regions` only when the original content supports it. IDs are stable across local-expert returns in this session; the list can be re-sorted, and a same-region candidate keeps its ID while a new region gets a new ID.",
            "visual_artifacts": [
              "traces/evidence/session_20261207_183533_45883_1/model_anomaly_map_E-abb7a188be.png"
            ],
            "artifact_meaning": "Attached order: original crop, anomaly-map crop. This tool returns NO confidence map and NO image-level score; the two panels show the SAME original-image region at the same content size. If the inspection source is `anomaly_peak` or `anomaly_region`, the crop was suggested by the existing anomaly map's response; it is not a second measurement and not a predicted bbox. In the anomaly map, blue = low response and red = high response. For the SAME region, say what is visible in the original, what the anomaly response is there, and how that combination supports or limits the local conclusion. A bright anomaly is a candidate, not proof; do not assert a specific edit process from it. Predicted boxes use original-image normalized [0,1000]; pixel dimensions and layout values are not bboxes. The map is not a whole-image generation score."
          },
          "tool": "pim"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - trufor（E-aeec9c0290）：manipulation_anomaly_score=0.44205（该值的方向：below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment）\n  - pim（E-abb7a188be）：pim_local_anomaly=None（该值的方向：no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：尚未测量\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-aeec9c0290）\n  - pim：已测量（E-abb7a188be）\n尚可调用（尚未尝试）：probe。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 深判局部证据提示：本次 `pim` 返回主要候选 c4（bbox [142, 254, 662, 828]，来源 pim，平均响应 0.805，同区可靠性 不可用，高响应面积 17.7%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]"
        },
        {
          "from": "gpt",
          "kind": "text",
          "text": "<planning>\nSuspected Region: [10, 50, 360, 220]\nVisual Observation: PIM 的高响应仍集中在面部/颈部，没有覆盖头发和肩部的大部分疑点；局部证据未形成连贯边界。\nSuspected Anomalies: 局部只能保留 Uncertain；还需补测整图来源。\nTool Target & Hypothesis: <call_probe></call_probe> —— 整图来源尚未测量。\n</planning>\n<call_probe></call_probe>"
        },
        {
          "from": "user",
          "kind": "evidence",
          "text": "{\"evidence_id\": \"E-19bd224080\", \"expert\": \"probe\", \"capability\": \"whole_image_origin\", \"measurement\": \"aigi_discriminator_score\", \"status\": \"measured\", \"scope\": \"global\", \"score\": {\"name\": \"aigi_discriminator_score\", \"value\": 0.980206, \"range\": [0.0, 1.0], \"direction\": \"higher_is_fake\", \"is_calibrated_probability\": false, \"threshold\": 0.5, \"threshold_chosen_on\": \"外部默认\", \"raw_band\": {\"label\": \"高\", \"english\": \"high\", \"range\": [0.8, 1.0], \"note\": \"仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。 原始分数 [0.8,1]：大幅增强整图 AI 生成嫌疑；可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；降权需可核对的全局反证或本案工具适用性问题。\"}, \"direction_for_this_value\": \"greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic\", \"measured_performance\": {\"validation\": \"C group independent validation\", \"auroc\": 0.986, \"note\": \"已在本项目验证数据上测得；是历史性能，不保证当前图像或目标数据上的表现。\"}}, \"reading\": \"AI 生成类预测概率 0.9802（外部判别器的原始输出，未经本地校准）。输入预处理：336×367 → pad to ≥336 → 2 个 336² 滑窗 → 逐窗 logit 均值 → sigmoid。 Raw scores at or above the 0.5 threshold strengthen whole-image AI-generation suspicion; the upper bands can support overall Fake. A high-band score is not an automatic Fake verdict and not automatic High certainty; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. PROBE returns the model’s predicted probability for the AI-generated/fake class (official classification threshold 0.5; raw score and threshold are preserved). It is an image-level classifier output, NOT calibrated on this project’s target data: it is the detector's own uncalibrated output, never a calibrated probability of Real or Fake. Read the five raw_band bins: lower bins weaken whole-image AI-generation suspicion; the middle bin is near the discriminant threshold and is only a weak directional signal that cannot by itself support overall Fake; upper bins strengthen it. A sufficiently strong score can support overall Fake, but entering the high band is not an automatic Fake verdict and not automatic High certainty. Lower bins weaken suspicion but do not by themselves establish overall Real, and do not exclude local editing. Never report a low PROBE score as Real evidence. Natural appearance, a low local score, or an unmeasured local question does not cancel a strong global score; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. It is not a separate “whole image AI-generated” field and must not be copied into whole_image_generation; it locates nothing and does not decide local manipulation. One measurement is not a cross-expert comparison.\"}",
          "evidence": {
            "evidence_id": "E-19bd224080",
            "expert": "probe",
            "capability": "whole_image_origin",
            "measurement": "aigi_discriminator_score",
            "status": "measured",
            "scope": "global",
            "score": {
              "name": "aigi_discriminator_score",
              "value": 0.980206,
              "range": [
                0.0,
                1.0
              ],
              "direction": "higher_is_fake",
              "is_calibrated_probability": false,
              "threshold": 0.5,
              "threshold_chosen_on": "外部默认",
              "raw_band": {
                "label": "高",
                "english": "high",
                "range": [
                  0.8,
                  1.0
                ],
                "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。 原始分数 [0.8,1]：大幅增强整图 AI 生成嫌疑；可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；降权需可核对的全局反证或本案工具适用性问题。"
              },
              "direction_for_this_value": "greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic",
              "measured_performance": {
                "validation": "C group independent validation",
                "auroc": 0.986,
                "note": "已在本项目验证数据上测得；是历史性能，不保证当前图像或目标数据上的表现。"
              }
            },
            "reading": "AI 生成类预测概率 0.9802（外部判别器的原始输出，未经本地校准）。输入预处理：336×367 → pad to ≥336 → 2 个 336² 滑窗 → 逐窗 logit 均值 → sigmoid。 Raw scores at or above the 0.5 threshold strengthen whole-image AI-generation suspicion; the upper bands can support overall Fake. A high-band score is not an automatic Fake verdict and not automatic High certainty; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. PROBE returns the model’s predicted probability for the AI-generated/fake class (official classification threshold 0.5; raw score and threshold are preserved). It is an image-level classifier output, NOT calibrated on this project’s target data: it is the detector's own uncalibrated output, never a calibrated probability of Real or Fake. Read the five raw_band bins: lower bins weaken whole-image AI-generation suspicion; the middle bin is near the discriminant threshold and is only a weak directional signal that cannot by itself support overall Fake; upper bins strengthen it. A sufficiently strong score can support overall Fake, but entering the high band is not an automatic Fake verdict and not automatic High certainty. Lower bins weaken suspicion but do not by themselves establish overall Real, and do not exclude local editing. Never report a low PROBE score as Real evidence. Natural appearance, a low local score, or an unmeasured local question does not cancel a strong global score; a downgrade needs verifiable global counter-evidence or a case-specific tool-applicability problem. It is not a separate “whole image AI-generated” field and must not be copied into whole_image_generation; it locates nothing and does not decide local manipulation. One measurement is not a cross-expert comparison."
          },
          "tool": "probe"
        },
        {
          "from": "user",
          "kind": "system",
          "text": "[System: 本会话状态 —— 已执行的专家/工具：\n  - trufor（E-aeec9c0290）：manipulation_anomaly_score=0.44205（该值的方向：below the tool's diagnostic threshold — no strong local response; NOT proof that the image is untampered and NOT a whole-image AI-generation judgment）\n  - pim（E-abb7a188be）：pim_local_anomaly=None（该值的方向：no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment）\n  - probe（E-19bd224080）：aigi_discriminator_score=0.980206（该值的方向：greatly strengthens whole-image AI-generation suspicion; can support overall Fake, not automatic）\n问题状态：\n- 整图真伪（whole_image_origin）\n  - probe：已测量（E-19bd224080）\n- 局部编辑与定位（local_manipulation）\n  - trufor：已测量（E-aeec9c0290）\n  - pim：已测量（E-abb7a188be）\n尚可调用（尚未尝试）：（无）。已尝试但失败：（无）。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。\n结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。\n局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但不是必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部编辑。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；不要求把同类工具全部调用一遍；若跳过另一位局部工具，说明它能补充什么、为什么本案可以跳过。若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量，并检查其他工具能否回答部分问题。]"
        }
      ],
      "image_path": "dataset/AutoSplice_q95/Forged_JPEG100/45883_1.jpg",
      "source_image": "dataset/AutoSplice/Forged_JPEG100/45883_1.jpg",
      "source_trace": "sft_data/deep_sft_v2_20261207/traces/forensic_sft_session_20261207_183533_45883_1.json",
      "evidence_summary": {
        "trufor": {
          "score": 0.44205,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": 0.9752912521362305,
          "peak_normalized_1000": [
            626,
            792
          ],
          "high_response_fraction": 0.07049344346049047,
          "confidence_mean": 0.8306267124223865,
          "low_confidence_fraction": 0.05807220708446866
        },
        "pim": {
          "score": null,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": 0.9960784316062927,
          "peak_normalized_1000": [
            276,
            647
          ],
          "high_response_fraction": 0.2435073228882834,
          "confidence_mean": null,
          "low_confidence_fraction": null
        },
        "probe": {
          "score": 0.980206,
          "bbox": null,
          "mean_response": null,
          "reliability": null,
          "candidate_count": 0,
          "anomaly_peak": null,
          "peak_normalized_1000": null,
          "high_response_fraction": null,
          "confidence_mean": null,
          "low_confidence_fraction": null
        }
      },
      "assets": {
        "original": "assets/autosplice__45883__1__q95/original.jpg",
        "mask": "assets/autosplice__45883__1__q95/mask.png",
        "mask_status": "available",
        "tools": {
          "trufor": {
            "anomaly": "assets/autosplice__45883__1__q95/trufor_anomaly.png",
            "confidence": "assets/autosplice__45883__1__q95/trufor_confidence.png",
            "region": null
          },
          "pim": {
            "anomaly": "assets/autosplice__45883__1__q95/pim_anomaly.png",
            "confidence": null,
            "region": null
          },
          "probe": {
            "anomaly": null,
            "confidence": null,
            "region": null
          }
        },
        "offline_trufor": null,
        "trace": "traces/autosplice__45883__1__q95.json",
        "missing": []
      },
      "offline": {
        "post_target": [],
        "final_verdict": {
          "verdict": "Fake",
          "verdict_status": "model_concluded",
          "certainty": "Medium",
          "verdict_schema": "certainty_v1",
          "request_mode": "deep",
          "local_followup_hints": [
            {
              "after_expert": "trufor_expert",
              "other_tools": [
                "pim"
              ]
            }
          ],
          "deep_local_evidence_hints": [
            {
              "note": "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1（bbox [553, 70, 804, 363]，来源 trufor，平均响应 0.657，同区可靠性 0.480，高响应面积 4.2%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]",
              "source": "trufor_expert",
              "tool": "trufor",
              "candidate_id": "c1",
              "bbox_normalized_1000": [
                553,
                70,
                804,
                363
              ],
              "sources": [
                "trufor"
              ],
              "mean_response": 0.657379,
              "reliability": 0.480182,
              "area_fraction": 0.041819,
              "other_candidates": 2,
              "followup_candidates": [],
              "followup_candidate_ids": []
            },
            {
              "note": "[System: 深判局部证据提示：本次 `pim` 返回主要候选 c4（bbox [142, 254, 662, 828]，来源 pim，平均响应 0.805，同区可靠性 不可用，高响应面积 17.7%）；另有 2 个较小候选。请结合原图说明该热区对应什么内容、这份证据是否支持局部编辑，再按现有协议只输出一个动作。TruFor 在具体内容区域强异常且同区可靠性高时，如果没有能解释该响应的具体同区反证，一位专家即可支持局部 Tampered、总体 Fake。PIM 按热图和对应内容判断；两位局部专家在同一区域的真实响应可以增强证据。原图肉眼难以辨认具体改动时，可以如实写入报告，同时给出专家支持的区域和局部 Tampered 结论；无需编造可见痕迹或编辑手法。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，但进入高档不等于必判 Fake，也不自动等于 High 确定性；中档只给弱方向信号，不能单独支持总体 Fake；低档只减弱生成嫌疑，不建立 Real，也不排除局部篡改。画面自然、局部低分或局部未测量不能压过强全局分数；降权需可核对的全局反证或本案工具适用性问题。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。]",
              "source": "pim_expert",
              "tool": "pim",
              "candidate_id": "c4",
              "bbox_normalized_1000": [
                142,
                254,
                662,
                828
              ],
              "sources": [
                "pim"
              ],
              "mean_response": 0.804511,
              "reliability": null,
              "area_fraction": 0.176654,
              "other_candidates": 2,
              "followup_candidates": [],
              "followup_candidate_ids": []
            }
          ],
          "tool_status": {
            "measured": [
              {
                "tool": "probe",
                "source": "probe_dino_expert",
                "evidence_id": "E-19bd224080"
              },
              {
                "tool": "trufor",
                "source": "trufor_expert",
                "evidence_id": "E-aeec9c0290"
              },
              {
                "tool": "pim",
                "source": "pim_expert",
                "evidence_id": "E-abb7a188be"
              }
            ],
            "failed": [],
            "not_called": [],
            "text": "工具状态：已测量 probe(E-19bd224080)、trufor(E-aeec9c0290)、pim(E-abb7a188be)；失败 无；未调用 无。"
          },
          "report": "工具状态：已测量 probe(E-19bd224080)、trufor(E-aeec9c0290)、pim(E-abb7a188be)；失败 无；未调用 无。 PROBE 高档支持总体 Fake；TruFor/PIM 只在面部/颈部有局部响应，未形成连贯内容边界，局部 Uncertain。",
          "synthesis": "PROBE 高档大幅增强整图 AI 生成嫌疑，自然光照和局部 Uncertain 不能压低该全局信号，总体 Fake；TruFor/PIM 的热图覆盖不足，局部 Uncertain。",
          "local_manipulation": "Uncertain",
          "suspicious_regions": [],
          "primary_evidence": [
            "E-19bd224080",
            "E-aeec9c0290",
            "E-abb7a188be"
          ],
          "policy_reason": "model_concluded",
          "policy_reasons": [
            "model_concluded"
          ],
          "model_candidate": "Fake",
          "evidence_check": {
            "status": "pass",
            "findings": [],
            "candidates": [],
            "same_region_check": {
              "status": "pass",
              "findings": []
            },
            "entry": "candidate",
            "caveat": "未命中不等于已证明忠实：检查只覆盖已定义的模式"
          },
          "coverage_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "certainty_check": {
            "status": "pass",
            "issues": [],
            "feedback": null,
            "original_output": null,
            "corrected_output": null,
            "remaining_issues": []
          },
          "synthesis_check": {
            "status": "pass",
            "feedback": null,
            "original_output": null,
            "remaining_missing": false
          },
          "conclusion": {
            "source": "candidate",
            "calls": [],
            "calls_executed": true,
            "verdict_parse": "ok"
          },
          "whole_image_generation": "Fake",
          "output_schema": "deep_overall_truth_v1",
          "whole_image_generation_semantics": "overall_truth"
        },
        "note": "v2 轨迹；目标轮之后的补测无。"
      },
      "missing": [],
      "controlled_watermark": false
    }
  ],
  "references": [],
  "focus": [
    "低 PROBE 只减弱整图 AI 生成嫌疑，不得写成 Real 证据。",
    "高档 PROBE 可支持 Fake，但不是必判 Fake / 自动 High；降权要有可核对的全局反证。",
    "局部 Tampered 要有具体内容变化或可信同区证据；水印/边框不是内容编辑。",
    "补测理由只引用当时已返回的证据。"
  ]
};
