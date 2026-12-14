# §14.135 深判复核动作权限修复与强候选采纳审计

- 日期：2026-12-14–2026-12-15
- 分支：`codex/deep-review-protocol`（从 `origin/main` `0fe9de2d` 创建）
- 运行代码：`a8a33c4b` → `074e9c6d` → `92644d11` → `012ee3ea`（最终 60 图批 `run_meta.environment.git_commit=012ee3ea`；`conflict4` run_meta 记录 `92644d11`，其运行工作树已含 `012ee3ea` 覆盖措辞修复）
- 对照基线：`sft_data/deep_base_14130_20261214/F60/batch{1,2}`（§14.130 正式深判 Base）
- 配置：Qwen3-VL-8B-Instruct Base（无 LoRA）、BF16、greedy、non-thinking、`max_new_tokens=2048`、FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true、PROBE/TruFor/PIM、匿名证据路径、候选锚定裁剪、原 60 JPEG-q95 与 baseline60 专家缓存；deep prompt 41,654 chars / `c5236351e347a021` 未变。
- 范围：统一深判复核动作权限（每项复核记录允许补测/仅重写，汇总为统一反馈结尾与 protocol_mode）；增加只读候选采纳与降级审计；先复跑 4 张已知冲突样本，再跑完整 60 图两批各 30 张；未修改快判、未精简深判提示、未调整阈值/专家策略/预算，未做 synthesis/SFT/200 图，未合并 main。

## 结果摘要

- **4 张冲突样本**（`conflict4/`，4/4，0 failure，0 冲突，0 拒绝）：MNW 0808 Real/Uncertain（仅 probe，normal 重写）；Columbia canonxt15 authentic Real/Uncertain（probe>trufor；normal 重写→normal retest trufor→final 重写）；EB 016 original Uncertain/Not tampered（probe>trufor>pim；2 次 normal retest）；EB 024 original Fake/Uncertain（仅 probe，normal 重写）。旧版 4 例均属实际冲突；旧扫描另发现 `eb_gen_045_letter_style_outdoor__edited` 同机制冲突（旧共 5 轮）。
- **完整 60 图**（`batch1/`+`batch2/`，60/60，0 runtime failure，0 format exhausted）：总体判对 **48/60**（旧 53）、弃权 8（旧3）、真图 FP **1/24**（旧2）、Fake 检出 **29/36**（旧33）、局部 T **3/18**（旧9）、局部 FP **0/42**（旧4）、both **5/60**（旧36）、bbox IoU **0.1640**（旧 .3540）、pixel IoU **0.1423**（旧 .3169）、调用 **78**（旧126）、PIM **4**（旧9）、截断11/重试13（旧4/7）、耗时 **6244.2 s**（旧7509.5）。覆盖检查 failed **44/60**（旧2/60）。
- **复核权限审计**：91 轮（允许补测 88、只重写 3）；实际补测 14 轮/12 样本、重写 77 轮（允许轮中 74/88 选重写）；0 提示/协议/结尾不一致、0 拒绝、0 新版冲突。唯一 protocol_violations=1 为 MNW 0857 普通轮未闭合截断（5 截断/4 重试/898.6s），非权限冲突。
- **强候选审计**：52 候选/17 样本；强候选 5 个/5 样本，采纳 3（60%，均正确 Tampered；旧 9/17=52.94%）；未采纳 2（均未编辑，水印/自然边缘解释，审计不判语义真假）；无强候选仍 Tampered 0（旧5）；复核后无新证据降级 2（026e coverage_review、016e local_closing）。
- **归因**：新 18 编辑样本中 12 个无任何局部候选（模型直接 rewrite 未调局部工具；旧 18/18 有候选），3 个非强候选未采纳（专家证据强度），3 个强候选正确采纳；局部 FP0 伴随未编辑局部对 28→3、局部 Uncertain 14→51，不是判别力提升。**不建议直接合入 main**；详情与后续建议见 `analysis/report.md`、`analysis/conclusion.md`。

> 迭代说明：首版覆盖反馈删去“请先输出一个局部 `<call_x>`”后，模型曾把 local 写成非法字符串“未测量”（Parser 记录 joint issue 并将最终 local 置 None）；在首次完整批早期 Glide 复现后停止，补丁 `012ee3ea` 明确“局部未测仍写合法值 Uncertain、不能用未测量等非法值”，复测 Glide/冲突4 正常后重跑最终完整 60 图。最终数据无非法 local/null。

## 目录

- `run_config.json`、`samples_60.json`、`samples_batch1.json`、`samples_batch2.json`、`samples_conflict4.json`
- `conflict4/`、`conflict4.log`：最终代码 4 张已知冲突样本验证（records/records.jsonl/failures/traces/run_meta）
- `batch1/`、`batch2/`、`batch{1,2}.log`：完整 60 图两批各 30（records/traces/run_meta，failures=[]）
- `analysis/`：`report.md`、`conclusion.md`、`summary.json`、`per_image.{json,csv}`、`changes.{json,csv,md}`、`review_permission_audit.{json,md}`、`review_permission_rounds.csv`、`candidate_adoption_audit.{json,md}`、`candidate_adoption_candidates.csv`、`baseline_14_130_candidate_adoption_candidates.csv`、`focus_cases.{json,md}`、`edited_sample_diagnostics.json`、`conflict4_comparison.{json,md}`

## 运行命令

```bash
cd /root/autodl-tmp/innovation_project
# 4 张已知冲突样本（最终代码）
FORENSIC_ALLOW_GPU=1 python scripts/run_deep_review_protocol_14135.py \
  --samples sft_data/deep_review_protocol_14135_20261214/samples_conflict4.json \
  --out sft_data/deep_review_protocol_14135_20261214/conflict4 \
  --cache-dir /root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache \
  --arm deep_review_14135_conflict4
# 完整 60 图两批
FORENSIC_ALLOW_GPU=1 python scripts/run_deep_review_protocol_14135.py \
  --samples sft_data/deep_review_protocol_14135_20261214/samples_batch1.json \
  --out sft_data/deep_review_protocol_14135_20261214/batch1 \
  --cache-dir /root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache \
  --arm deep_review_14135_batch1
FORENSIC_ALLOW_GPU=1 python scripts/run_deep_review_protocol_14135.py \
  --samples sft_data/deep_review_protocol_14135_20261214/samples_batch2.json \
  --out sft_data/deep_review_protocol_14135_20261214/batch2 \
  --cache-dir /root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache \
  --arm deep_review_14135_batch2
# 分析（可重复）
python scripts/analyze_conflict4_14135.py
python scripts/analyze_14_135.py
python scripts/render_14_135_reports.py
python scripts/render_report_14_135.py   # 注：最终 analysis/report.md 已含人工归因章节
```

## 修复前/后的代码逻辑（摘要）

- 修复前：`state_machine/controller.py` 的 `local_closing` 独立设置 `status_rewrite_pending=True`，下一轮顶层据此强制 `protocol_mode=final`；合并后的 `review_notes` 里 `candidate_exclusion`/`closing_gap`/`coverage_review`/`closing_consistency` 各段文字仍可包含“若需要补测，只输出一个 `<call_x>`/请先调用其中一位”等允许调用的要求，`Parser.validate_tag_structure(protocol_mode='final')` 却拒绝工具调用，导致提示与解析/控制器实际动作冲突。
- 修复后：每项深判复核意见生成 `review_entries`（kind/issues/candidate_ids/substantive/applicable_tools/problem/check 引用）。`_review_permission_decision` 在收集完同一份裁决的全部意见后统一计算：仅纠正/引用/标签一致性/已测状态（非实质性）→ `final` 只重写；存在实质性证据疑点且仍有适用可调用专家与预算 → `normal` 允许自主补测或重新结案；专家用尽/失败/预算不足/最终标签一致性轮 → `final` 且提示只重写。每项检查文本只描述问题/需重新考虑的内容，允许动作统一写在反馈结尾。控制器在 deep 模式把统一权限写入 `review_permission_pending`，顶层决定 `protocol_mode`，`_generate_model` 传给 Qwen client；final 权限下若仍收到工具调用，控制器也拒绝并在提示/审计中记录；`Parser`/`QwenVLClient` 的 normal/final 格式重试继承同一权限。最终强制结案与独立最终标签一致性门保留，控制器不静默改标签；fast 路径未改。
- 覆盖复核措辞（`utils/coverage.py` `_coverage_reconsider_note`）：只述问题、无调用标签/输出指令；对局部未测明确仍只能使用合法值 `Tampered/Not tampered/Uncertain`，不能用“未测量”等非法值。
- 独立审计：trace `final_verdict`/`metadata` 新增 `candidate_adoption_audit` 与 `review_action_permission_audit`（只读），记录每候选/裁决轮/复核轮字段；不修改模型输入、结案、权限或标签。

## 产物文件清单

- 运行：`scripts/run_deep_review_protocol_14135.py`；分析/渲染：`scripts/analyze_conflict4_14135.py`、`scripts/analyze_14_135.py`、`scripts/render_14_135_reports.py`、`scripts/render_report_14_135.py`
- 测试：`tests/test_deep_review_protocol_14135.py`（10 项）
- 代码：`state_machine/controller.py`、`utils/coverage.py`
- 数据：本目录 `conflict4/`、`batch1/`、`batch2/`（records、traces、run_meta、failures）、`analysis/`
