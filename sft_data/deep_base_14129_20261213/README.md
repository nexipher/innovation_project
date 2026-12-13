# §14.129 匿名证据路径与深判 Base

状态：13 图诊断 + 60 图回归完成；**不合并 main**。

## 变更

- deep 的 `visual_artifacts` 从 basename/full path 改为稳定匿名逻辑路径：
  `evidence/{evidence_id}/{role}.png`（`anomaly_map` / `reliability_map` / `region` / `original_crop` / 兜底 `artifact`）。
- 模型可见路径与真实文件路径分离；实际图片仍从内部真实路径加载，trace 的 `evidence_chain[*].artifact_display_map` 保留 actual/visible 对应关系。
- 保留 §14.127 的候选裁剪、最终标签一致性校验和其他工程修复；快判不变，未改提示词策略、专家分数、阈值和调用策略。
- 可见路径不含 sample_id、原文件名、数据集名、生成器名、edited/original/authentic 标签或 session 时间戳；evidence_id 为 `E-<hex>`。

## 结果

| 组 | 总体判对 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | 编辑局部弃权 | 同时判对 | bbox IoU | pixel IoU | 调用 | 耗时s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| main §14.100 | 53/60 | 3 | 2/24 | 33/36 | 9/18 | 6/42 | 5/18 | 33/60 | .3516 | .3104 | 157 | 6262.3 |
| §14.113.2 | 51/60 | 5 | 2/24 | 32/36 | 11/18 | 2/42 | 1/18 | 41/60 | .4331 | .3817 | 127 | 8030.6 |
| §14.127 basename | 53/60 | 4 | 1/24 | 33/36 | 8/18 | 3/42 | 7/18 | 32/60 | .3432 | .3015 | 133 | 8190.7 |
| **§14.129 E** | **51/60** | **5** | **2/24** | **32/36** | **10/18** | **4/42** | **3/18** | **36/60** | **.3863** | **.3466** | **131** | **8869.4** |

- 13 图：A/B/C/D/E 分别为 11/11/11/12/11 判对，both 11/11/10/2/7，局部 T 3/3/3/0/2；E 新增 Columbia sub04 authentic 真图 FP，44747 edited 未恢复 T。
- 60 图：E 总体 51/60，比 main/§14.127 低 2，和 §14.113.2 持平；both **36/60** 高于 main 33、§14.127 32，低于 §14.113.2 41；局部 T 10/18，高于 main 9、§14.127 8，低于 §14.113.2 11；局部 FP 4/42，高于 §14.113.2 2；bbox/pixel IoU 0.3863/0.3466，高于 main/§14.127，低于 §14.113.2。
- 真图 FP 2：`autosplice__67476__authentic`、`columbia__canong3_kodakdcs330_sub_04__authentic`；后者是相对 §14.127 的新增真图 FP。
- 2 个 format-exhausted 样本：`autosplice__51724__authentic`（9 retries/9 trunc，684.5s）、`eb_gen_045_letter_style_outdoor__edited`（4/3，411.7s），最终 `local_manipulation=null`；均计入整体/局部指标（按 Uncertain 处理）。
- 60 图运行：batch1 11:10–12:14（3870.3s），batch2 12:15–13:38（4999.1s）；总 8869.4 s（147.8 s/图），28 次截断、29 次格式重试。

## 路径审计

`analysis/path_audit_E60.json`：131 个 evidence token、133 条可见路径，**133/133 匿名**，0 条包含 sample_id、dataset、edited/original/authentic、生成器名、session 路径或实际文件路径；prompt_text 也无 sample_id/source_id/traces/evidence 命中。E13 同样 28/28。

## 文件

- `samples_60.json`、`samples_batch1.json`、`samples_batch2.json`、`prompt_deep.txt`
- `E13/`、`E60/batch1/`、`E60/batch2/`：records/traces/run_meta/prompt
- `analysis/summary.json`、`per_image.csv`、`changes_vs_*.json`、`path_audit_E13.json`、`path_audit_E60.json`、`E13_summary.json`、`E13_report.md`、`E13_conclusion.md`、`report.md`、`conclusion.md`
- `run_config.json`：运行配置、环境、路径模板、结果和失败样本。

## 结论

匿名路径投放正确且无可见标签泄漏，但 E60 总体 51/60 低于 main/§14.127 的 53，且新增 2 个真图 FP、2 个格式耗尽样本；暂不适合直接作为新深判基线或合并 main。保留分支，优先修复格式稳定性、AutoSplice 局部采纳和真图 FP 后再复测。
