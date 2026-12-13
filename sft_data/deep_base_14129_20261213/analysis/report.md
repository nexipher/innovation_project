# §14.129 匿名证据路径 60 图回归

E 使用 `evidence/{evidence_id}/{role}.png` 逻辑路径；实际图片仍从真实文件读取。
主表只比较 E 与 main/§14.113.2/§14.127，其他版本保留在 summary.json。

| arm | 总体判对 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | 编辑局部弃权 | 未编辑局部对 | 同时判对 | bbox IoU | pixel IoU | 调用 | 耗时s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| main §14.100 | 53/60 | 3 | 2/24 | 33/36 | 9/18 | 6/42 | 5/18 | 24/42 | 33/60 | 0.3516 | 0.3104 | 157 | 6262.3 |
| §14.113.2 | 51/60 | 5 | 2/24 | 32/36 | 11/18 | 2/42 | 1/18 | 33/42 | 41/60 | 0.4331 | 0.3817 | 127 | 8030.6 |
| §14.127 basename | 53/60 | 4 | 1/24 | 33/36 | 8/18 | 3/42 | 7/18 | 25/42 | 32/60 | 0.3432 | 0.3015 | 133 | 8190.7 |
| §14.129 anonymous logical path | 51/60 | 5 | 2/24 | 32/36 | 10/18 | 4/42 | 3/18 | 28/42 | 36/60 | 0.3863 | 0.3466 | 131 | 8869.4 |

## E 五数据集

| dataset | 总体判对 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | bbox IoU | pixel IoU | 同时判对 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| AutoSplice | 8/12 | 2 | 1/6 | 5/6 | 1/6 | 0/6 | 0.0279 | 0.0412 | 4/12 |
| Columbia | 10/12 | 0 | 1/6 | 5/6 | 5/6 | 1/6 | 0.8155 | 0.6912 | 9/12 |
| EditBench | 10/12 | 2 | 0/0 | 10/12 | 4/6 | 1/6 | 0.3155 | 0.3075 | 8/12 |
| GenImage | 12/12 | 0 | 0/6 | 6/6 | 0/0 | 2/12 | None | None | 10/12 |
| MNW | 11/12 | 1 | 0/6 | 6/6 | 0/0 | 0/12 | None | None | 5/12 |

## E 调用与行为

- 首调：{'probe': 57, 'trufor': 3}
- 单/双/三专家：2/45/13；总调用 131，PIM 13
- 轮次 308，生成 token 172021，截断 28，格式重试 29，总耗时 8869.4 s，平均 147.8 s
- 编辑局部弃权 3/18，未编辑局部弃权 10/42，未编辑局部判对 28/42
- runtime failures 0；format exhausted 2：['autosplice__51724__authentic', 'eb_gen_045_letter_style_outdoor__edited']

## E 相对历史版本

- vs main：{'new_correct': 2, 'new_wrong': 4, 'new_abstain': 3, 'local_new_t': 2, 'local_lost': 1, 'local_fp_new': 3, 'local_fp_removed': 5, 'full_changed': 23, 'iou_bbox_up_02': 1, 'iou_bbox_down_02': 0, 'iou_pixel_up_02': 2, 'iou_pixel_down_02': 0}
- vs §14.113.2：{'new_correct': 3, 'new_wrong': 3, 'new_abstain': 2, 'local_new_t': 0, 'local_lost': 1, 'local_fp_new': 3, 'local_fp_removed': 1, 'full_changed': 17, 'iou_bbox_up_02': 0, 'iou_bbox_down_02': 1, 'iou_pixel_up_02': 0, 'iou_pixel_down_02': 1}
- vs §14.127：{'new_correct': 0, 'new_wrong': 2, 'new_abstain': 1, 'local_new_t': 2, 'local_lost': 0, 'local_fp_new': 1, 'local_fp_removed': 0, 'full_changed': 17, 'iou_bbox_up_02': 1, 'iou_bbox_down_02': 0, 'iou_pixel_up_02': 2, 'iou_pixel_down_02': 0}

## 参考：固定/单专家

固定三专家 52/60、局部T14/18、bbox IoU .542、局部FP10/42、180调用；
单 PROBE 整图生成底图 22/24 ≥.5、真图 3/24 ≥.5；单 TruFor 局部 score≥.5 12/18、bbox IoU .574、未编辑 score FP 3/42；单 PIM bbox IoU≥.1 14/18、IoU .515、未编辑高响应面积均值 .081。

## 说明

- 历史 records/traces 只读，不重跑；113.2/113.4/115 的 bbox IoU 使用各自保留的 per-image 覆盖值；pixel IoU 由 trace bbox 栅格化对 mask 计算。
- 完整结论、逐图变化和典型错例见 `conclusion.md`、`changes_vs_*.json`、`cases.md`。
