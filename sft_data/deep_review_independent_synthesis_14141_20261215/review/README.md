# §14.141 独立 synthesis 审核工作台

- 入口：`review/index.html`（浏览器直接打开；所有图片使用相对路径 `assets/...`，无外部依赖）。
- 覆盖样本：12/12；旧对照来源与逐图统计见 `analysis/report.md` / `analysis/comparison.json`。
- 页面内容：原图、独立 synthesis 实际输入专家证据图、关键测量/区域归属、真值与旧/新标签、
  旧/新调用路径与次数、新最终 reasoning/report、旧 synthesis 与新独立 synthesis 并排全文、
  调查/报告/总耗时、自动检查发现；侧栏可按变化/异常筛选。
- 重新生成：`python scripts/analyze_14141_synthesis.py && python scripts/render_14141_review.py`。
