# §14.139 结论与合并准备

- 运行提交 `d8ebbb35`（main `0fe9de2d`；前序 §14.138 提交 `6db448d8`）。
- 代码修改：`state_machine/controller.py` 新增结构化 `suspicious_regions` 引用校验与纠错流程；`utils/evidence_ledger.py` 的数值/候选绑定已检查且本轮无需再改；新增 `tests/test_deep_review_evidence_citation_14139.py`、`scripts/run_deep_review_14139.py`、`scripts/replay_evidence_citation_14139.py`、`scripts/analyze_14139_focus.py`。未改快判、阈值、IoU、裁剪、系统提示主体。
- 专项验证：8 样本调用路径/verdict/local 全部与 §14.138 一致；仅 016 original 因结构化引用错误得到一次纠错（轮次 5→6，`evidence_check pass→pass_after_correction`），模型把 `suspicious_regions` 拆为 TruFor c1 与 PIM c4 两个区域，去除 c1 中错误的 PIM 正向支持 ID；7/8 pass，1/8 pass_after_correction，0 失败、0 协议违规、0 最终标签冲突。未要求且未改变该样本的 Fake/Tampered 判断（真值 Not tampered，局部 FP 仍在）。
- 回放：§14.138 全 60 图真实 trace 仅 016 original 触发 `text_structured_same_region_conflict`；12 项合法/反事实回放全部通过（合法独立区域、否定同区、单专家、真实双专家同区不误伤；反事实跨区 PIM ID 被 `evidence_candidate_mismatch` 捕获）。离线报告真值读取已修复：按 `sample_id` 从 `samples_60.json` 读取真值（016 original Fake/Not tampered、44747 edited Fake/Tampered），不再误用 records 的模型预测 local_manipulation；发现统计/结论不变。
- 测试：全量 `pytest -q` **1912 passed, 6 skipped, 2 warnings in 87.47s**。
- 合并准备：当前分支相对 main 运行时代码差异为 6 文件（`controller.py`、`candidate_policy.py`、`evidence_tokenizer.py`、`message_builder.py`、`coverage.py`、`evidence_ledger.py`），涵盖 §14.136 统一复核权限、§14.138 候选强度/PIM 语义/local_closing/PIM 请求区域/数值校验、§14.139 结构化区域引用校验。功能可合入，但分支整体仍携带 §14.138 全 60 图总体 53→51、Fake 33→31、局部 T 9→8、IoU 下降与强候选采纳率 41.2% 的回退；本轮未重跑 60 图，无法证明全量行为改善。**建议：§14.139 引用修复本身可合入；暂不建议无条件将整个分支合入 main，除非团队明确接受上述权衡；若要求总体不降，先完成强候选采纳/SFT 或提示策略修复并重跑 60 图后再合入。**
- 后续工作顺序已在 `plan.md` §14.139 记录：①确定并合并正式深判 Base；②将 synthesis 从最终裁决轮拆出、独立生成综合报告；③冻结双模式 Base；④复用 §14.112 已有同一批 200 张 JPEG-q95 和原始评测清单，在统一配置下开展完整 Base 对照，后续继续用于 SFT 前后对照，不进入训练集。
- 注：§14.140 正式定型经评估接受上述总体/召回回退与工程收益权衡，已将该实验分支合并入 main（合并提交 `d9ea5913`）；本结论保留当时工程风险判断作为历史记录。
