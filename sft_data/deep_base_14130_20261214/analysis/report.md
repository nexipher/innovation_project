# §14.130 结案协议 + 2048 token 60 图回归

F 使用 §14.129 的匿名路径、候选裁剪和证据投递；仅修改结案格式协议与深判生成预算。

| 组 | 总体 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | 编辑局部弃权 | 未编辑局部对 | 同时判对 | bbox IoU | pixel IoU | 调用 | 耗时s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| main §14.100 | 53/60 | 3 | 2/24 | 33/36 | 9/18 | 6/42 | 5/18 | 24/42 | 33/60 | 0.3516 | 0.3104 | 157 | 6262.3 |
| §14.113.2 | 51/60 | 5 | 2/24 | 32/36 | 11/18 | 2/42 | 1/18 | 33/42 | 41/60 | 0.4331 | 0.3817 | 127 | 8030.6 |
| §14.127 basename | 53/60 | 4 | 1/24 | 33/36 | 8/18 | 3/42 | 7/18 | 25/42 | 32/60 | 0.3432 | 0.3015 | 133 | 8190.7 |
| §14.129 anonymous path / 1024 | 51/60 | 5 | 2/24 | 32/36 | 10/18 | 4/42 | 3/18 | 28/42 | 36/60 | 0.3863 | 0.3466 | 131 | 8869.4 |
| §14.130 final protocol / 2048 | 52/60 | 4 | 2/24 | 32/36 | 9/18 | 3/42 | 4/18 | 28/42 | 36/60 | 0.3567 | 0.3198 | 124 | 7817.8 |

## F 五数据集

| dataset | 总体 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | 同时判对 | bbox IoU | pixel IoU |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| AutoSplice | 8/12 | 2 | 1/6 | 5/6 | 1/6 | 0/6 | 4/12 | 0.0279 | 0.0412 |
| Columbia | 10/12 | 0 | 1/6 | 5/6 | 5/6 | 1/6 | 9/12 | 0.8155 | 0.6912 |
| EditBench | 11/12 | 1 | 0/0 | 11/12 | 3/6 | 1/6 | 7/12 | 0.2266 | 0.2269 |
| GenImage | 11/12 | 1 | 0/6 | 5/6 | 0/0 | 1/12 | 10/12 | None | None |
| MNW | 12/12 | 0 | 0/6 | 6/6 | 0/0 | 0/12 | 6/12 | None | None |

## F 行为

- 首调：{'probe': 57, 'trufor': 3}；单/双/三专家 2/52/6；PIM 7
- 轮次 308，tokens 159056，截断 4，重试 8，format exhausted 0，耗时 7817.8 s
- runtime failures 0；format exhausted 0
- 相对 E：{'new_correct': 2, 'new_wrong': 1, 'new_abstain': 1, 'local_new_t': 0, 'local_lost': 1, 'local_fp_new': 0, 'local_fp_removed': 1, 'full_changed': 4, 'iou_bbox_up_02': 0, 'iou_bbox_down_02': 1, 'iou_pixel_up_02': 0, 'iou_pixel_down_02': 1}
- 相对 §14.127：{'new_correct': 1, 'new_wrong': 2, 'new_abstain': 1, 'local_new_t': 2, 'local_lost': 1, 'local_fp_new': 1, 'local_fp_removed': 1, 'full_changed': 18, 'iou_bbox_up_02': 1, 'iou_bbox_down_02': 1, 'iou_pixel_up_02': 2, 'iou_pixel_down_02': 1}
- E → F 截断 28→4，格式重试 29→8，format exhausted 2→0；耗时 8869.4→7817.8 s

## 两张失败样本

[
  {
    "sample_id": "autosplice__51724__authentic",
    "verdict": "Uncertain",
    "local_manipulation": "Uncertain",
    "executed_order": [
      "trufor",
      "pim"
    ],
    "model_turns": 6,
    "format_retries": 0,
    "truncated_calls": 0,
    "elapsed_s": 248.49,
    "report": "工具状态：已测量 trufor(E-ed6eec74f0)、pim(E-b97166161a)；失败 无；未调用 probe。 图像中镜片反射区域存在非真实环境的卡通图像，其边界锐利、色彩饱和度高，与真实环境的自然过渡和光影不符，暗示该反射内容可能为后期添加或合成。TruFor 返回的局部篡改检测分数为 0.2381（低于阈值），其主要候选 c1（bbox [141, 327, 547, 620]）的响应值为 0.715（区域响应中等），同区可靠性为 0.475（中等），该区域覆盖全图 8.7%。该候选区域与原图中镜片反射的卡通图像区域高度重合，但 TruFor 的响应强度中等，可靠性中等，不足以直接支持局部 Tampered。然而，该区域的异常响应与原图中镜片反射内容的非真实环境特征高度吻合，且无任何可见的自然结构（如水印、边框、文字或已有物体边界）能解释该响应的位置和形状。因此，该候选 c1 的响应可视为支持局部编辑的证据，但其可靠性中等，不足以达到强证据标准。PIM 返回的局部异常热图显示，其高响应区域为 [258, 335, 758, 673]，与 TruFor 的主要候选 c1 存在部分重叠，但 PIM 未在该区域提供佐证，且其响应值为 0.3255（低响应），不足以支持局部 Tampered。因此，局部结论仍为 Uncertain。由于证据不足以达到强局部编辑的判定标准，且整体真伪尚未测量，总体 verdict 仍为 Uncertain。",
    "tool_status_text": "工具状态：已测量 trufor(E-ed6eec74f0)、pim(E-b97166161a)；失败 无；未调用 probe。"
  },
  {
    "sample_id": "eb_gen_045_letter_style_outdoor__edited",
    "verdict": "Fake",
    "local_manipulation": "Uncertain",
    "executed_order": [
      "probe",
      "trufor"
    ],
    "model_turns": 5,
    "format_retries": 0,
    "truncated_calls": 0,
    "elapsed_s": 182.46,
    "report": "工具状态：已测量 probe(E-95b4b2d9f0)、trufor(E-92a176a25e)；失败 无；未调用 pim。 图像整体为 AI 生成，PROBE 分数 0.9268（高档）支持此结论。局部编辑已测量（TruFor E-92a176a25e），但证据不足，因此局部为 Uncertain。整体 Fake 判定成立。",
    "tool_status_text": "工具状态：已测量 probe(E-95b4b2d9f0)、trufor(E-92a176a25e)；失败 无；未调用 pim。"
  }
]

## 路径审计

{
  "schema": "deep_base_14129_path_audit/1",
  "runs": {
    "sft_data/deep_base_14130_20261214/F60/batch1": {
      "n_samples": 30,
      "evidence_tokens": 65,
      "anonymous_paths": 65,
      "mappings": 65,
      "hits": [],
      "path_count": 65,
      "ok": true
    },
    "sft_data/deep_base_14130_20261214/F60/batch2": {
      "n_samples": 30,
      "evidence_tokens": 59,
      "anonymous_paths": 62,
      "mappings": 59,
      "hits": [],
      "path_count": 62,
      "ok": true
    },
    "sft_data/deep_base_14130_20261214/failed2": {
      "n_samples": 2,
      "evidence_tokens": 4,
      "anonymous_paths": 5,
      "mappings": 4,
      "hits": [],
      "path_count": 5,
      "ok": true
    }
  }
}

## 说明

- 历史版本只读；bbox IoU 使用既有口径，pixel IoU 由预测 bbox 栅格化对 mask 计算。
- 完整结论、错例和合入建议见 `conclusion.md`。
