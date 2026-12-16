# §14.141 报告层修复审核工作台（V2 → V3 独立 synthesis）

- 入口：`review/index.html`（浏览器直接打开；图片均使用相对路径 `assets/...`，无外部依赖）。
- 覆盖 12 张样本；上一版 V2 synthesis 来自 `synthesis_v2/records.json`，本阶段 V3 来自 `synthesis_v3/records.json`，冻结裁决/证据未重跑。
- 页面内容：原图、专家证据图、冻结裁决与 reasoning/report、专家测量与候选区域归属、
  V2/V3 独立 synthesis 并排全文、自动检查/术语/操作推断/语义检查对照、耗时，以及 026 original 完整深判复跑验证。
- 重新生成：`python scripts/compare_synthesis_v3_14141.py && python scripts/render_14141_review.py`。
