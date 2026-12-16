# §14.141 深判独立 synthesis 生成（12 张代表样本验证 + 后续 v1→v2 质量优化）

> 首轮记录见下方及 `run12/`、`analysis/`；后续同分支修复/重跑/对照见本节。

## 报告层修复（2026-12-16，同分支未合 main）

- **标签与证据语义修复**：`state_machine/synthesis_report.py` 将总体标签统一为「总体判断为真实（未发现足够的整图生成或局部编辑证据）/ 总体判断为假（存在整图 AI 生成或局部编辑证据）/ 当前证据不足以确定总体真实性」，局部为「存在局部编辑证据 / 未发现足以支持局部编辑的证据」；移除 Fake→“非真实拍摄”映射；`natural_report_v3` 上下文把结构化专家测量置于调查理由之前，区分 TruFor 图级异常分数、异常图全图峰值、区域平均响应、区域峰值与同区可靠性，区分未调用/失败/已测量但证据不足，增加关键测量核对、条件化写作要点与写作检查，并清理推理中的笼统概括/未经证实操作措辞。`mllm/message_builder.py` 独立提示同步要求 PROBE/TruFor/PIM 数值按实际测量提供（取消无条件凑齐整图分数、局部响应、同区可靠性），保留 V2 内部字段/编号/坐标/协议术语自然化；未改动快判/深判调查策略、阈值、调用逻辑或冻结机制。
- **V3 验证**：`synthesis_v3/`（`scripts/rerun_independent_synthesis_14141.py --out synthesis_v3 --stage-version v3`，复用 `run12` 12 张冻结裁决/原图/实际证据，不重跑调查；Qwen3-VL-8B-Instruct Base、BF16、greedy、non-thinking、1024 tokens）：12/12 completed、0 failures/0 truncated/0 retry/0 protocol、冻结字段与证据链保持 12/12；系统提示 1865 chars / sha16 `aad42ae1eeb5f3dd`，`context_version=natural_report_v3`；平均 266.6 中文字符（242–339，200–400 内 11/12，仅 024 edited 184 字），总耗时 141.485s（均 11.79s）。
- **V2 → V3 对照**（`analysis_v3/`，`scripts/compare_synthesis_v3_14141.py`；保留 `synthesis_v2/`、`analysis_v2/` 与 `synthesis_v3/`）：V2 平均 194.9 字、7/12 <200 字、自动检查 warning 1、语义检查命中 7 张（非真实拍摄替代总体标签、AI生成图像常伴随局部修改/相互印证、51724 未提未调用 PROBE、026edited 缺同区重叠、016edited 将图级 0.7992 当区域响应）；V3 平均 266.6 字、0 自动缺陷/警告、0 系统术语/内部字段泄漏、0 具体编辑操作推断、语义检查 0 命中；V3 12/12 有局部响应数字，11/12 有同区可靠性数字（Glide 无局部候选），整图分数 11/12（51724 未调用 PROBE，未编造）。重点：41587/Columbia 低 PROBE+局部编辑正确判总体假并保留底层真实拍摄可能性；44747、024 edited 分别说明整图生成与局部编辑证据；51724 明确未调用 PROBE 且证据不足；016 edited 分别写出图级异常分数 0.7992 与三个区域平均响应/同区可靠性；026 original/edited 写清水印、TruFor/PIM 重叠（0.889/0.656/0.818/0.851 与 0.815/0.635/0.806/0.826）、排除依据及局部不确定。
- **测试与审核页**：`tests/test_independent_synthesis_14141.py` 更新标签语义/提示/上下文断言与自然化回归；全量 `pytest -q` **1933 passed, 6 skipped, 2 warnings in 95.59s**；`review/index.html` 更新为 V2/V3 并排对照（原图、专家证据图、冻结裁决/推理/report、候选测量归属、自动检查/语义提示、耗时、026 完整复跑验证卡；相对本地路径、65 图片）。

## 后续更新（2026-12-15 23:55–2026-12-16 00:02 CST，同分支未合 main）

- **同区引用检查修复**：`state_machine/controller.py` 按候选作用域划分同区 claim 文本（句内子句绑定候选 ID/bbox、不跨候选继承），新增 `tests/test_same_region_scope_14141.py` 6 项；`tests/test_independent_synthesis_14141.py` 同步自然化断言。
- **026 original 完整深判复跑**：`rerun_026_original/`（输入 `samples_026_original.json`，正式深判配置 + baseline60 缓存，23:57:35–00:01:46 CST）：`evidence_check` 旧 `failed`（c4 同区引用误报 1 条）→ 新 `pass`（0 findings）；冻结裁决 Fake/Not tampered/High 不变，证据链保持；synthesis completed（9.898s、195 tokens、冻结保持）；调查 232.85s、总 242.901s。
- **v2 独立 synthesis 重生成**：`synthesis_v2/`（仅复用 `run12` 12 张冻结裁决/原图/证据，不重跑调查；23:55:03–23:57:15 CST）：上下文 `natural_report_v2`、系统提示 918 chars / sha16 `4d725fd63c2b5f83`；12/12 completed、0 failures/0 truncated/0 retry/0 protocol、冻结字段与证据链保持 12/12；总耗时 112.269s（均值 9.356s，范围 6.152–17.496s）、generated 2,108 / input 95,723 tokens。无新增控制器检查/格式重试/文本截断。
- **v1 → v2 对照**：`analysis_v2/`（脚本 `scripts/rerun_independent_synthesis_14141.py`、`scripts/compare_synthesis_v2_14141.py`、`scripts/render_14141_review.py`）：平均中文字符 321.8→194.9（v1 224–418、200–400 内 10/12；v2 123–236、200–400 内 5/12、7/12 <200）；系统术语/内部字段泄漏 12/12→0/12；具体编辑操作推断 5/12→0/12；自动检查 defect 2→0、warning 7→1（仅 Firefly 123 字过短）；总耗时 166.199s→112.269s。重点：026 original/edited 无 c1/c2/bbox/local_manipulation/冻结字段且关键数值保留；44747/41587 不虚构操作；Firefly 保留整图/局部范围关系但篇幅偏短；51724 说明不确定性；016 original 水印解释与冻结一致但遗漏同区可靠性 .655 数字。
- **HTML 审核工作台**：`review/index.html` 已更新为 v1/v2 并排对照（原图、v2 专家证据图、冻结裁决/reasoning/report、候选测量与归属、自动检查/术语/操作对照、耗时、026 完整复跑验证卡；相对本地图片路径、65 图片、无 ZIP）。旧 `analysis/` 与 `run12/` 保留为首轮历史记录。
- 全量测试：`pytest -q` **1932 passed, 6 skipped, 2 warnings in 87.79s**；仍不合并 main，等待用户审核；未开展 SFT 或 60/200 图评测。


- 分支：`codex/independent-synthesis`，基线 main `f483c2ef`，运行时代码提交 `40dbdc1b`（未合 main）。
- 正式深判配置：Qwen3-VL-8B-Instruct Base（revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`）、BF16、greedy、non-thinking；调查 `max_new_tokens=2048`；deep prompt 44,569 chars / sha16 `8270f418371e3fea`；`first_look=false`、`last_check=true`、`candidate_exclusion=true`；PROBE/TruFor/PIM；匿名证据路径；baseline60 专家缓存。
- 独立 synthesis：裁决全部检查并冻结后调用一次；`max_new_tokens=1024`；无 verdict/planning 解析协议、无格式重试；使用独立 `report_log` 与统计；系统提示 823 chars / sha16 `9dc3deb87b2b5de1`。
- 运行：12/12 成功，0 failures；全部 `synthesis_status=completed`，全部 `frozen_fields_preserved=true`、`evidence_chain_preserved=true`；synthesis 无截断/无重试/0 协议违规；12 次独立调用，input 102,136 tokens / generated 3,518 tokens / 166.20 s。
- 主要对照（旧来源：8 张 focus8 §14.139 + 4 张 §14.138 batch1/2；真值按 `sample_id` 读取 `sft_data/deep_review_delivery_14138_20261215/samples_60.json`）：
  - 总体判对 10/12 → 9/12；局部判对 8/12 → 9/12；两项同时判对 7/12 → 8/12。
  - 总体变化 3 张（41587e 修对；51724a / 016orig 退化），局部变化 5 张（44747e / 41587e / 016orig 修对；026e / Glide 退化），路径变化 6 张。
  - 成本：旧全程 1712.65 s / 调查 32,082 tokens / 67 次调用；新调查 1677.52 s（-35.13 s）/ 32,322 tokens / 65 次调用；独立 synthesis 166.20 s（占总耗时 9.01%）/ 3,518 tokens / 12 次调用；新全流程 1844.88 s（+7.72%）。
  - 自动检查：旧 synthesis defect/warning 20/8 → 新 2/7；新缺陷为 026orig 出现 `local_manipulation` 字段、026e 出现 `c1/c2` 内部编号；其余为措辞/强候选表述/字段名等 warning。
  - 新调查阶段 `evidence_check` 仅 026orig 失败（旧为 pass；触发器为同区引用核对对 PIM 独立 c4 的误判，合成阶段无关）。
- 入口：
  - 本地审核工作台：`review/index.html`（相对图片路径 `review/assets/...`，覆盖 12 张；另见 `review/README.md`）
  - 对照报告：`analysis/report.md`、`analysis/summary.json`、`analysis/comparison.json`、`analysis/per_image_comparison.csv`
  - 新运行：`run12/{records.json,records.jsonl,traces/,run_meta.json,failures.json,prompt_deep.txt,system_prompt.json,synthesis_system_prompt.*}`
  - 配置/样本：`run_config.json`、`samples_12.json`
- 说明：`review/assets/originals/` 为原图副本；`review/assets/evidence/` 为独立 synthesis 实际输入专家证据图的本地显示副本（JPEG q88，最长边 1600），页面与图片使用相对路径随分支提交，未打包 ZIP。所有旧对照与原始运行 trace 保留在原目录，未修改。

## 完整 60 图深判回归（2026-12-16，同分支，随后合并 main）
- 目录 `full60/`（见 `full60/README.md`）：两批 30 张于 10:36:25–12:34:02 CST 顺序完成，60/60、0 failures；配置沿用 §14.138 正式深判（Base 0c351dd0、BF16/greedy/non-thinking、FIRST LOOK=false/LAST CHECK=true/candidate_exclusion=true、PROBE/TruFor/PIM、匿名路径、调查 2048、synthesis 1024、baseline60 缓存），`natural_report_v3`，独立 prompt 1865/`aad42ae1eeb5f3dd`。
- 结果：总体 53/60（弃权4、真图FP2/24、Fake34/36），局部 T 12/18、局部 FP 3/42、未编辑局部对 30/42、both 40/60、bbox/pixel IoU .4578/.4079；对照 §14.138 C60 51/60：总体+2、Fake+3、局部T+4、局部FP+1、both+3、IoU 明显提升；对照 §14.130 F60 53/60：总体持平、局部T+3、FP-1、both+4、IoU 提升。
- 自主调用 123（首调 probe55/trufor5，单/双/三 4/49/7）、轮次 292、PIM 8（均后续复核；指定区域 1、同区支持 0、独立候选 4；PIM 前后局部改变 1，SD15 836 属新增 FP）、LAST CHECK 57 样本/105 次触发/补测 60（trufor55/pim5）。
- 工程：调查截断9/格式重试9/protocol0/verdict_validation_failed0/evidence_check failed0/failures0；独立 synthesis 60/60 completed、冻结字段/证据链保持 60/60、自动检查 0 defect/0 warning、语义检查 0、平均 257.5 中文字符（184–373），7/60 出现“阈值”措辞；调查 6392.15s + synthesis 624.54s = 总体 7020.64s；调查 generated/input 123111/4869473，synthesis 13236/528456。
- 结论：相对现有正式深判 Base（§14.138/§14.139 C60）总体与局部检出、同时判对与 IoU 均改善，无系统性退化或新增工程故障；满足合并条件，正常 merge 到 main（保留实验分支与历史提交）。
