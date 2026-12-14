# §14.130 analysis

- `summary.json`：E/§14.127/main/§14.113.2/F 指标、变更计数、format exhausted、两张失败样本、路径审计。
- `per_image.csv`：main/§14.113.2/§14.127/E/F 逐图 verdict/local/both/bbox IoU/pixel IoU/calls。
- `changes_F_vs_E.json`、`changes_F_vs_127.json`、`changes_F_vs_main_14_100.json`：逐图变化。
- `report.md`：主表、五数据集、调用/耗时、E→F 截断/重试下降、失败样本和路径审计。
- `cases.md`：F 未同时判对样本及相对 E/§14.127 的变化，含原始输出和证据摘要。
- `conclusion.md`：完整结论、改判归因和基线建议。
- `path_audit_F60.json`：F60 126 evidence tokens /129 路径，129 匿名、0 泄漏。
