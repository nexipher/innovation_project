# §14.129 analysis

- `summary.json`：main/§14.113.1/§14.113.2/§14.113.4/§14.115/§14.127/E 的 60 图指标、五数据集、变更计数、PIM、format-exhausted。
- `per_image.csv`：main/§14.113.2/§14.127/E 逐图宽表（verdict/local/both/bbox IoU/pixel IoU/calls）。
- `changes_vs_main_14_100.json`、`changes_vs_113_2.json`、`changes_vs_127.json`：E 的逐图变化。
- `report.md`：主表、五数据集、调用/耗时、变更摘要。
- `cases.md`：E 错误样本与相对 main/§14.113.2/§14.127 的变化，含原始输出和证据摘要。
- `conclusion.md`：完整结论、错例分类、历史路径泄露登记和新基线建议。
- `path_audit_E13.json`、`path_audit_E60.json`：匿名路径/泄漏审计；E60 为 133/133 匿名、0 命中。
- `E13_summary.json`、`E13_report.md`、`E13_conclusion.md`：13 图 A/B/C/D/E 对照。

bbox IoU 为 bbox→mask-bbox，18 张编辑图缺失预测记 0；pixel IoU 为预测 bbox 栅格化后与 mask 的像素 IoU，同样缺失记 0。E60 的 2 个 format-exhausted 样本按 Uncertain 计入。
