# §14.144 深判局部裁决语义统一：原 60 图深判对照

## 配置与数据
- 分支 `codex/deep-abstention-diagnosis`；对比基线为 §14.141 正式深判 Base 原 60 图（运行时 `f64db0a7`，main 合并提交 `5b32d5cd`；main 运行时文件与该提交 `git diff` 为空，复用既有结果未重跑）。
- 新版运行时提交 `9ad45aca`（仅提示词/反馈措辞统一；模型、权重、采样、缓存、预算、开关、快判/独立 synthesis 提示不变）。
- 模型 Qwen3-VL-8B-Instruct Base（revision `0c351dd0`）、BF16、greedy、non-thinking、无 LoRA；调查 max_new_tokens=2048；独立 synthesis `natural_report_v3` max_new_tokens=1024。
- 开关：tools=probe,trufor,pim；FIRST LOOK=false、fast_first_look=false、fast_real_guard=false、LAST CHECK=true、candidate_exclusion=true；匿名证据路径；专家缓存 baseline60。
- 深判提示：基线 44,569 chars / sha16 `8270f418371e3fea`；新版 48,828 chars / sha16 `8a31770d4c122ea0`；实际 batch1/2 提示与 after 一致。独立 synthesis 提示 1865 chars / sha16 `aad42ae1eeb5f3dd`（未改）。
- 原 60 图两批各 30 张顺序执行：batch1 2026-12-18 09:53:17–11:01:20 CST，batch2 11:01:27–12:07:57 CST；60/60 记录、0 failures、0 protocol violations、0 verdict_validation_failed、0 evidence_check failed；调查 prompt 与配置见 `run_config.json` 和 `batch{1,2}/run_meta.json`。
- 环境：NVIDIA vGPU-32GB, 32760 MiB（新版 run_meta）；基线 run_meta 为 NVIDIA GeForce RTX 4080 SUPER, 32760 MiB；同为 32GB 级别、同 torch 2.5.1+cu124 / CUDA 12.4 / transformers 5.14.0，GPU 标签差异如实记录，耗时差异不能完全归因于提示词。

## 关键结果（基线→新版；弃权/失败计入分母，另单列）
- 总体：正确 53→49/60，准确率 .8833→.8167，Balanced Accuracy .868→.7917；真实图 FP 2→2/24，真实图判对 19→16，总体弃权 4→7，Fake 检出 34→33/36，Fake 主动漏检 1→2。
- 局部：编辑图 Tampered 12→8/18，编辑图漏检 5→9，编辑图弃权 1→1；未编辑图 Not tampered 正确 30→39/42，局部 FP 3→2，未编辑图弃权 9→1；局部弃权合计 10→2，局部正确（全 60）42→47，局部 BA .6905→.6865；both 40→40；mask-bbox/pixel IoU .4578/.4079→.3266/.2748。
- 弃权减少 8 张：原 10 张局部 Uncertain 全部转化（Uncertain→Not tampered 8、→Tampered 2），其中判对 7（均未编辑→Not tampered）、判错 3（026 edited 漏检 1 + Glide/eb70 未编辑局部 FP 2）；同时原 5 张正确 Tampered 退化（4 张→Not tampered、1 张→Uncertain），仅 1 张原漏检编辑图（55762 edited）改对；另有 2 张原正确样本（44747 authentic、024 cat edited）转为局部 Uncertain。局部正确 +5 但编辑召回、局部 BA、IoU 与总体准确率均下降，不能判定为减少弃权真正提升了整体局部裁决能力。
- 调用与成本：实际专家调用 123→122（模型工具调用请求 123，含 1 次重复 trufor 跳过）；首调 probe/trufor 55/5→58/2；PIM 调用 8→4（PIM 复核 8→4，独立候选 4→4，指定区域 1→0，同区支持 0→0，前后局部改变 1→2、总体改变 0→1，最终局部正确 1/8→2/4、总体正确 6/8→2/4）；LAST CHECK 后补测 60→59，自主追调（首裁前）0→1，自主补测（首裁后）3→2（请求 3 含 1 跳过）；模型轮次 292→304；LAST CHECK 样本 57→59/消息 105→115/检查 134→155；格式重试/截断 9/9 不变；调查 6392.15→7355.49s、独立 synthesis 624.54→692.36s、端到端 7020.64→8053.41s（+1032.77s）。
- 首裁/局部测量后首裁/终裁：基线首裁前未测局部 55/60，首裁局部 Uncertain 39、正确 18；新版 57/60，Uncertain 48、正确 10；局部测量后首裁局部正确 42→48，终裁局部正确 42→47；新版局部测量后首裁与终裁不一致 3 张（Glide 经 PIM 由 Uncertain/Not tampered→Fake/Tampered；columbia canonxt11 edited、canon18 edited 局部 Tampered 后总体经复核改为 Fake）。
- 强候选：新版强候选存在但最终局部非 Tampered 9 张（基线 6）；强候选讨论片段命中自然外观/无痕 2 张（SD15 836、41587 edited），命中结构/水印 5 张（SD15 836、081 orig/edited、026 orig、016 orig），未被讨论/引用 3 张（e283、026 edited、024 orig）；026 orig 错误声称“均未达强候选”。其中 41587 edited、081 edited、026 edited 为 Tampered 漏检；SD15 836 真值 Not tampered（旧 FP→新对，理由仍违反强候选优先级）；e283、026 orig、024 orig 为未编辑 Not tampered 正确。
- 弱/非强响应仍局部弃权：新版 2 张（44747 authentic、024 cat edited），基线 7 张。
- 工程稳定性：独立 synthesis 60/60 completed，冻结字段/证据链保持 60/60；defect 0，warning 0→2（de2be2cc unmeasured_expert_as_measured、canon18 authentic repetitive_phrasing），语义检查 0→2（081 edited、026 orig 的“AI生成图像常”泛化），jargon 7→6。

## 文件入口
- `prompt_deep_before.txt`、`prompt_deep_after.txt`、`prompt_deep.diff`：先后深判实际提示与关键 diff。
- `run_config.json`：计划/实际配置、批次时间、环境、关键结果。
- `batch1/`、`batch2/`：records.json/jsonl、traces/、run_meta.json、failures.json、prompt_deep.txt、synthesis_system_prompt.*。
- `analysis/report.md`：完整对照报告（指标总表、五数据集、迁移矩阵、逐图问题、结论）。
- `analysis/summary.json`、`analysis/per_image.csv`、`analysis/per_image_comparison.json`、`analysis/per_image_comparison.md`：机器可读汇总、逐图表、逐图完整对照与逐图说明。
- `analysis/runtime_correspondence.json`、`analysis/first_verdict_comparison.json`：基线/配置/环境对应与首裁对照。
- 复现：`python scripts/analyze_local_semantics_14144.py`（离线读取旧/新 records/traces；不调用模型/专家）。

## 状态
本轮完成语义统一与原 60 图对照后停止；不合并 main，不实施独立调查状态、调查与裁决阶段分离、SFT 或 200 图复测；等待审核决定下一步。
