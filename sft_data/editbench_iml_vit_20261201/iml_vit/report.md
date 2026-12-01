# IML-ViT EditBench 5 对定位评测

checkpoint `iml-vit_checkpoint_trufor_20231104.pth`（sha256 `9fa9ae88cafeb6ea…`）；device `cuda`；输入 `sft_data/editbench_iml_vit_20261201/inputs.json`。

> IML-ViT **没有图像级 score/conf**；本报告只给 map 定位指标，不补造分数。每对 mask 独立，mask 只用于离线评估。完整 TruFor 对照见 `../comparison/report.md`。

| 项目 | 值 |
| --- | --- |
| forged variant IoU | mean 0.129，median 0.014 |
| forged variant F1 | mean 0.171，median 0.028 |
| forged source IoU | mean 0.129 |
| real high-response | mean 0.012，>1% sources 2/5 |
| score | 无（模型不提供） |

完整逐图指标、源级聚合、失败和资源字段见同目录 `report.json`。
