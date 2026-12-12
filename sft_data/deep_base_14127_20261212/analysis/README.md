# §14.127 analysis

- `summary.json`：六臂（main/113.1/113.2/113.4/115/127）统一口径指标、五数据集、PIM/LAST CHECK/校验/生成统计。
- `per_image.json`：逐 sample 的六臂 verdict/local/calls/IoU 与 127 的 evidence/原始最终输出。
- `per_image.csv`：六臂逐图宽表，便于排序和外部核对。
- `changes.json`：127 相对 main、相对 113.2 的变化。
- `cases.md`：变化样本的旧/新标签、调用、IoU、region、MLLM 原始最终输出与证据摘要。
- `errors.md`：本轮所有未同时判对（总体错误/弃权、局部漏检/误报）的样本、专家证据和原始 MLLM 输出。
- `conclusion.md`：总体解释、关键错例、五数据集与合入建议（本轮建议不合入 main）。
- `model_manifest.json`：模型 revision、prompt 哈希、批次时间、GPU 与运行代码版本。
- `history_manifest.json`：历史版本读取的 commit 与原始 records 路径；历史版本没有重跑。
- `reference_14_110_*`：§14.110 固定三专家/单专家的原报告与 summary，作为参考。

IoU 口径：预测 `suspicious_regions[0].bbox` 与 mask bbox 的 IoU，缺失预测记 0，平均于 18 张编辑图；113.2/113.4/115 使用各自保留的 per-image IoU（与历史报告同口径），main/113.1 从同版本 trace 的 final_verdict 复算。batch1 启动早于 `cde5813c`，records 不含 `suspicious_regions`，因此 127 的 IoU 从同批 trace 的 `final_verdict` 读取；batch2 records 直接包含该字段。
