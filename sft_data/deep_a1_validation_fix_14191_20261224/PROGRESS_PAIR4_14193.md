# §14.193 跨域80图配对批次 4/4：eval30 standardized batch2（15 图，B0/B1）

- **B0 main fbe1c65b**：15/15，0失败，wall804.067s；产物 `cross_domain80/B0_main/eval30_standardized/batch2/`。
- **B1 A1-Fix**：15/15，0失败，wall767.685s；产物 `cross_domain80/B1_A1Fix/eval30_standardized/batch2/`。
- **累计完成**：四批全部完成，B0/B1 各 **80/80**，failures=0；B1 80/80 accepted、0 validation failure、synthesis80/80 completed（含 hotfix2 1002 单样本重跑）；B0 80/80 accepted/0 validation_failed（旧 evidence_check 有 2 次纠正/1 failed，含旧 ledger 误报）。
- **B0/B1 80图完整分析**：`cross_domain80/analysis/summary.json`（双口径/数据集/内容类/归因/行为/成本/CAT-Net/resized）、`extras.json`（变更文件列表、wall/GPU/prefix/工程审计）；主指标76（排除CORD4观察）B0 overall40/76、local37/76(TP11/FP0/unc11, recall.239,F1.386,loc_hit9,IoU .143/.120)；B1 overall43/76、local36/76(TP10/FP0/unc11, recall.217,F1.357,loc_hit9,IoU .126/.112)。B0→B1 overall净+3 (gain5/loss2)、local净−1 (gain7/loss8)。
