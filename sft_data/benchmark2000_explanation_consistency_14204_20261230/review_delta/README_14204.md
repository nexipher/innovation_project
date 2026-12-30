# §14.204 增量审核数据包（G/I/J 解释质量、证据与定位一致性）

- 生成：2026-12-30T09:01:38+08:00
- 用途：供本地统一 A–J 工作台按 `sample_id` 增量接入；原统一工作台/历史文件未改。
- 快速加载（file://）：
  ```html
  <script src="review_delta/data/resource_map.js"></script>
  <script src="review_delta/data/samples_index.js"></script>
  <script src="review_delta/data/samples_2000.js"></script>
  <script src="review_delta/data/review_samples_200.js"></script>
  <script src="review_delta/data/issue_cases.js"></script>
  <script src="review_delta/data/route_audit_94.js"></script>
  <script src="review_delta/data/g_evidence_audit_index.js"></script>
  <script src="review_delta/data/ai_prereview.js"></script>
  <script src="review_delta/data/human_review_blank.js"></script>
  ```
- 文件清单见 `FIELD_SCHEMA_14204.md`；资源路径见 `data/resource_map.json` 与 `samples_2000[].resources`。
- 统计：2000 样本；route94 审计 94 条；典型问题集 512 个唯一样本/618 行；随机代表集200（与典型集重叠 53 个，已标记）；G 最终区域叠加增量 156 张；人工字段全部空白 pending；AI 预审 8 条（非人工审核）。
- ZIP/SHA256：见包外 `review_delta_14204.zip`、`review_delta_14204.zip.sha256` 与 `review_delta_integrity.json`。
