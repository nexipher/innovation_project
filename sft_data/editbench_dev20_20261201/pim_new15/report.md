# PIM — EditBench 独立评测

checkpoint `/root/autodl-tmp/third_party/pim/weights/ckpt.pth`；sha256 `ee57e86d542f8555…`；device `cuda`；输入 `sft_data/editbench_dev20_20261201/inputs_new15.json`；30 张图。

> PIM 只输出 manipulation probability map，**没有图级 score**；本报告只给 map 定位指标，不补造分数。mask 只在推理后用于离线评估。

| 指标 | 值 |
| --- | --- |
| 编辑图定位 IoU>=0.1 | 6/15 |
| 编辑图 IoU 均值 | 0.168 |
| 编辑图高响应面积均值 | 0.070 |
| 原图高响应面积均值 | 0.040 |
| 图级 score | 无 |

完整逐图指标见 `report.json`。
