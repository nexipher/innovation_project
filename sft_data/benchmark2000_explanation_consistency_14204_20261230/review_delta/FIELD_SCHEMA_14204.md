# §14.204 增量审核数据包字段说明

- 包目录：`sft_data/benchmark2000_explanation_consistency_14204_20261230/review_delta/`
- 关联键：`sample_id`（冻结 benchmark2000_v1）。
- 数据格式：`data/*.json` 与同名 `data/*.js`（`window.REVIEW_DELTA_14204_* = ...;`，可 file:// 直接 `<script src>` 加载）；`csv/` 提供主要表格 CSV。
- 本包不重复打包原图/GT 掩码/专家热图：通过 `data/resource_map.json` 与 `samples_2000[].resources` 相对 `review_delta/` 引用已有统一 A–J 工作台或 J 工作台资源；仅生成必要的 G 最终区域叠加增量 `assets/g_final_regions/<sid>.jpg`（`accepted_region_audits[].bbox`，仅在随机200/典型问题集/AI预审样本且存在 accepted G bbox 时生成，未复制原图）。
- `samples_index.json/js`：2000 条索引（truth 字段、G/I/J 正式与解释 tier/GT/Pred 状态、review_sample_200/issue_categories/route94_anomaly/ai_pre_review_present 标记、资源路径）。
- `samples_2000.json/js`：每样本增量详情：truth、groups（G/I/J 解释质量/具体性/依据/模板/GT与预测一致性代理、正式标签、对象/方位/关键词）、mentions（逐句提取：sentence, modality, anomaly_terms, object_terms/directions/evidence_types, scope, reliable_spatial 等，字段来源 field=primary）、route_audit_94（94 条逐条）、g_evidence_audit（G 证据/阶段传递审计）、ai_pre_review、human_review 空白状态。
- `review_samples_200.json/js/csv`：固定 seed=14204 分层随机 200（R80/G40/T65/E15；覆盖18数据集/6内容类）；`issue_overlap_sample_ids` 标明与典型问题集重叠，不混用于代表集总体人工质量。
- `issue_cases.json/js/csv`：典型问题集 rows（category/sample_id/group/reason/in_review_200）、by_sample、counts；类别：route94_official_route_anomaly、high_iou_but_explanation_suspicious、explanation_clear_but_localization_wrong、text_prediction_contradiction、strong_evidence_not_adopted、synthesis_evidence_inconsistent、three_way_disagreement、all_three_good_representative。
- `route_audit_94.json/js`：94 条路由异常逐条（decision/anomaly_category/MFLM 输入前缀与描述、状态、mask_nonempty、IoU、pixel 指标等）；`csv/route94_detail.csv` 同源。
- `g_evidence_audit_index.json/js`：G 2000 条证据审计（工具/证据ID/数值引用、accepted region 来源、强/弱证据、candidate_adoption、spatial findings、ledger findings、stage_transfer reasoning→report→synthesis），完整明细见 `../../analysis/g_evidence_audit_2000.csv` 与 `../../audit/g_evidence_detail_2000.json`；`csv/g_evidence_audit_2000.csv` 为副本。
- `ai_prereview.json/js`：Claude Code AI 视觉预审意见（仅典型个案；含 observation/scores/rationale；明确不是独立人工审核）。
- `human_review_blank.json/js` + `csv/human_review_random200_blank.csv` / `human_review_issue_cases_blank.csv`：独立人工审核空白表；字段 content_description_accuracy, abnormal_object_accuracy, spatial_location_accuracy, evidence_rationality, explanation_conclusion_consistency, explanation_prediction_consistency, unsupported_fact_or_hallucination（0/1/2/N/A，定义见 JSON rubric），全部留空 pending。
- `data/resource_map.json/js`：模板与样本资源映射；`samples_index`/`samples_2000[].resources` 中路径相对 `review_delta/`（除 `gt_mask_frozen` 相对该路径本身）。已有原图/GT/热图/详情引用 `../../benchmark2000_formal_14200/review/workbench/...`；J 掩码/叠加/详情引用 `../../benchmark2000_j_fakeshield_14203/...`；G 最终区域叠加为 `assets/g_final_regions/<sid>.jpg`。
- 重要声明：所有自动/规则字段是代理指标，不是人工解释正确率；AI 预审不是人工审核；统一工作台原文件未修改。
