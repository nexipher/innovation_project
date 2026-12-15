# §14.141 后续审核工作台（v1 → v2 独立 synthesis）

- 入口：`review/index.html`（浏览器直接打开；图片均使用相对路径 `assets/...`，无外部依赖）。
- 覆盖 12 张样本；旧版 v1 synthesis 来自 `run12/records.json`，新版 v2 来自 `synthesis_v2/records.json`，冻结裁决/证据未重跑。
- 页面内容：原图、专家证据图、冻结裁决与 reasoning/report、专家测量与候选区域归属、
  v1/v2 独立 synthesis 并排全文、自动检查/术语/操作推断对照、耗时、026 original 完整深判复跑验证。
- 重新生成：`python scripts/compare_synthesis_v2_14141.py && python scripts/render_14141_review.py`。
