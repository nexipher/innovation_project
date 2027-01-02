# §15　末级联合决策模型操作日志

[本阶段计划](plan.md) · [共用问题清单](KNOWN_ISSUES.md) · [§14 历史日志](docs/archive/phase14/claude_operation_log_14.md)

后续按实际执行时间追加。每项记录阶段、执行者、分支及提交、输入与输出、数据隔离、验证结果、问题编号和停止点。计划中的实验不计入完成项。

## §15.0　2027-01-02 16:37 +08:00　建立本地研究计划

- 执行者为 Codex。本地 `main`，HEAD `a6138164`，正式前级运行时以 `BASELINE.md` 的 `ff2f5370` 为准。
- 从 `dataset/Benchmark2000/Unified/tables.json` 按列名读取 G 组既有正式标签。复核 2000 条，37 条前级系统失败，总体弃权 77 条、局部弃权 479 条。429 条被判 Real 的假图包括 T 369、E 23、G 37。
- 确定末级采用总体与局部联合裁决，允许推翻前级，只接收本次实际调用取得的证据。将交叉验证安排在独立开发池，保留冻结测试集。改判后的报告呈现暂缓。
- 新建 `plan_15.md` 与本日志。保留原计划、原日志、既有本地修改和统一问题清单。没有修改运行代码、数据、模型或云端分支。
- 停止于计划阶段。下一步为 §15.1 盘点，尚未执行。

## §15.0　2027-01-02T16:51+08:00　归档历史并启用新计划

- Codex 在本地 main 的 `a6138164` 上整理文档。从评测分支 `88e61361` 提取完整历史，确认原 main 的三个文件均为对应历史版本的完整前缀。计划和日志原文移入 [历史目录](docs/archive/phase14/README.md)，共用问题清单纳入评测阶段的新增记录。
- 原 §15 初稿转为根目录 plan.md 和 claude_operation_log.md。开发图片从经授权且隔离的原始池选取，全部重新生成 B2 轨迹，历史调查输出不作训练输入。暂按 500 至 5,000 条分档估算。
- 本次仅变更文档。未执行 §15.1，未修改模型、控制器或评测分支。下一步另开研究分支。


## §15.1　2027-01-02 21:56 +0800　训练数据资源、深判轨迹接口与算力成本盘点（只读，离线）

- 执行者为 Claude Code。分支 `codex/final-decision-model`，基于 `origin/main` `8282b59ec43fefec9cf41aef4c8c32ff495c8fb4`；正式 Base `ff2f5370` 未改，main `a6138164` 未合并/未改。未正式选样、未运行 MLLM/专家/GPU、未训练、未修改任何运行时/历史数据。
- 输入与边界：读取 `plan.md`、`claude_operation_log.md`、`KNOWN_ISSUES.md`、`BASELINE.md`、`docs/archive/phase14/README.md`；只读扫描 `dataset/` 全部原始数据集/归档（AIForge、zip、LMDB、tar、目录）、历史 manifest、`benchmark2000_v1/truth.json`+reserve+source_provenance、G formal 2000 records/traces/专家测量与吞吐。云端 `dataset/` 未跟踪文件通过 `.gitignore` 归为本地资产，不入 Git。
- 数据盘点：原始 labeled 池 130,469 行（R30,352/G25,216/T70,781/E4,120）；精确重复 CRC32+size→SHA-256 验证 2701 组/多出3,225行（含 Chameleon↔GenImage Real 1,000 对跨数据集完全同图、WildRF 445 对、DocTamper 1,722 行、AIForge/IMD/Synth 内部重复）；同源结构组含 AIForge page_group、CASIA base、IMD 文件夹、FakeFlickr source_id、Synthbuster stem、FFHQ 跨子集身份、Columbia auth-tile 组件（96 auth+180 splc 巨组件）。排除冻结 formal2000+reserve200 整条组件+精确重复后移除6,553行→剩余123,916行→全局精确去重120,743独立图（R27,291/G23,828/T66,656/E2,968）→104,806来源组件；重点收缩：Columbia 仅69 R/0 T、OpenForensics R=0/T7,199、AIGI 13、Synthbuster G7/R867、FFHQ-FM 1,620行、FakeFlickr 726源/7,260行（E2,904）、AIForge 5,870行、AutoSplice 5,894行、Korus 132、COVERAGE 68、DocTamper 49,962 T/无R。许可分类：documented研究/非商业/学术38,661行（38,608独立图）、CoCoGlide逐图审核618、unverified 83,537（81,398独立图）、MNW评测禁用1,100、CORD无标注100。感知近重复全池未穷举（脚本已附，113张快速试点0命中），可用量为结构/精确重复上界。
- 接口/schema：冻结 G formal 2000 label=null；调用 PROBE1984/TruFor1997/PIM389（4370次=2.185/样本）；synthesis completed1963/系统失败37（验证失败36+无法解析1）/主动弃权83；executed_order 与 evidence_audit measured 2000/2000一致、failures0；文本长度 report/reasoning/synthesis 均值80/512/338字符。完成 `phase15_final_input_v1` schema（白名单：measurement_status、三专家原始证据+候选区域、跨专家空间关系、前级 verdict/local/reason/report/synthesis、可见决策笔记、证据ID；排除dataset/path/truth/sample_id/未调用缓存；系统失败v1不训练）与5个匿名示例（真实/整图生成/局部篡改/主动弃权/系统失败），泄露扫描通过。缓存复用规则：输入字节SHA+权重SHA+recipe/预处理/阈值/输出语义完全一致才可复用，且只允许B2实际调用工具；formal2000缓存属冻结测试开发池不可用，历史eval260 260样本缓存上限节省≤0.074 GPU·h，默认冷启动。
- 算力/存储：G formal 2000 实测 batch wall 合计21.53h、日历跨度31.88h、吞吐92.9图/h、有效38.75s/尝试、峰值显存47.94GiB/48GiB(49,140MiB，余量~48MiB)；冷专家A/B/C实测0.1744/0.8165/0.2162 s/张，加权1.0303s/尝试。500→5000有效轨迹需运行510/1019/2038/3057/5095次；冷启动GPU·h 5.64/11.26/22.52/33.78/56.30（缓存全命中5.49/10.97/21.94/32.91/54.84）；连续墙钟同GPU·h，历史停顿系数1.481×下8.34/16.67/33.35/50.02/83.37h；磁盘5.21/10.41/20.81/31.22/52.03GB；当前数据盘剩余47.5GiB，500–3000可容，5000不足须扩容（建议+70~100GiB至总容量320~350GiB/可用≥100GiB或裁剪）；小LLM Qwen3-1.7B LoRA 5折CV粗估1.3–2.6h→12.8–25.6 GPU·h、8–16GiB（未运行），sklearn/XGB CPU<0.5h。推荐第一轮500有效轨迹（R180/G110/T160/E50，约510次）按来源组件分层分组5折（每折≈100验证），先低成本基线再小LLM；许可未核实项先确认。
- 交付/验证：`docs/development/PHASE15_DATA_INVENTORY.md`；`sft_data/phase15_data_inventory_20270102/`（dataset_inventory/summary/frozen_exclusion_audit/exact_duplicate_groups/domain_availability/license_availability/historical_usage/unlabeled_and_restricted_assets/g_cost_baseline_measured/cost_estimates_500_5000/final_input_schema/anonymized_input_examples/near_dup_pilot JSON/CSV）；脚本 `scripts/phase15_inventory_common.py`、`phase15_build_summary.py`、`phase15_near_dup_audit.py`、`phase15_build_schema_examples.py`、`phase15_cost_model.py`、`test_phase15_inventory.py`（7/7通过）；更新 plan/KNOWN_ISSUES/本日志与 `.gitignore`（忽略 dataset 等未跟踪云端资产及本轮 raw_items/log checkpoint）。未改Base/A–J结果/冻结数据。
- 问题编号：KI-15.1-01~06（许可缺口、同源收缩、精确重复、感知近重复范围、显存紧与冷启动专家并发、磁盘/5000档）。停止于 §15.1 完成，等待审核许可/扩容后再开展 §15.2；未选样、未运行B2/专家、未训练。
