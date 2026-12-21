# §14.162 vLLM并发4稳定性、生成截断与证据引用诊断实验目录（2026-12-21 完成）

分支：`codex/deep-inference-acceleration`（基于 §14.161 `5a318912`，未合并 main）。**仅诊断与分析**：未修改鉴伪策略/模型权重0c351dd0/BF16/greedy/non-thinking/深判2048/synthesis1024/提示词/控制器/专家阈值/证据与结案策略；未做真实在线专家60、新200、策略优化或SFT；截断预算回放仅诊断，正式默认未变。代码只新增诊断/运行/回放脚本和 `mllm/vllm_client.py`/`scripts/run_vllm_14160.py` 的提交事件日志与 `--seed` 支持（默认路径不变）。

## 1. 固定诊断清单（40张）

- `diagnostic_manifest.json`：从 §14.161 A/B/C 60图中按严格条件取31张并集（A/B总体/局部标签变化、调用路径变化影响结论、B截断/重试/证据检查失败、A/C最终标签冲突）+2张C证据失败补充（ADM161、columbia sub19 authentic）+7张稳定参照=40张；保持原60图相对顺序；每张含 `diagnostic_reasons` 与 `original_14161` A/B/C原结果。
- `diagnostic_reasons.csv`、`B0_reference_14161.json`：入选原因、原A/B/C verdict/local/调用/截断/重试/证据/合成参照。
- 覆盖用户指定重点：AutoSplice 41587/55762/67476 edited、EditBench 026_bird/081_ostrich/045 edited、Columbia sub15 edited。

## 2. 固定配置重复 B1/B2/B3（40图）

- 完整沿用 §14.161 B组：RTX4090 48GB、Qwen3-VL-8B-Instruct `0c351dd0`、vLLM 0.13.0 隔离venv、并发4、Prefix Cache开、BF16/temperature0/greedy/non-thinking、gpu-memory-utilization0.78、max-model-len65536、max-num-batched-tokens8192、mm-processor-cache-gb4.0、max_num_seqs4、limit-images16、调查2048/synthesis1024、seed0、相同样本顺序/共享专家缓存/图像/证据路径；每轮**重新启动全新服务**。驱动 `scripts/run_14162_repeats.py`；B0为§14.161历史B组。
- 运行结果：三轮全部 **40/40、0失败、0OOM/抢占/推理错误**；冷启动43.136/41.080/41.118s；服务墙钟878.796/1008.644/833.304s；总墙钟922.029/1049.806/874.507s；提交请求245/251/240，逐请求提交事件与perf_call 100%配对；峰值活跃请求/会话均4；Prefix Cache命中76.16%/77.01%/76.23%（首调均87.89%，非首调74.65/75.66/74.68%），服务端计数器与逐请求cached tokens完全一致；KV峰值65.6/64.8/69.7%；日志error/抢占0；prompt_tokens与本地processor逐调用一致。
- 重复性：任意两轮40/40原始输出全不同（首处分歧call0 29–30/40）；verdict一致32/40、local一致16/40、联合标签15/40、顺序31/40、bbox29/40；总体正确32/33/30，局部23/28/21，编辑TP7/8/7，未编辑FP0/1/4，截断6/13/1，重试6/15/3；evidence_check failed 3/0/3（经复核均为检查器FP），synthesis完成40/39/39（B2/B3 invalid verdict skip）。
- 首调输入/证据一致性 vs A0：prompt_sha、input_tokens/image_tokens/images及B/C/首调input_hashes(input_ids/pixel/grid/mm)均40/40一致；同工具证据值40/40一致；各工具集合差异仅模型路径选择。

## 3. 波动子集四配置因子重复（5张×4配置×3重复）

- `factor/volatile_manifest.json`：按B1–B3波动排序选5张：0857(Real)、columbia sub15 edited、3aac(Real)、41587 edited、eb016 edited（与Imagen4同为34分，优先用户重点41587）。
- 配置：T=Transformers原始串行（factor/T1–T3，fresh进程）；V1P=vLLM并发1+Prefix Cache开（V1P1–3）；B=vLLM并发4+Cache开（复用B1–B3）；V4N=vLLM并发4+Cache关（V4N1–3）；均相同seed0/顺序/fresh服务。
- 结果：T与V1P三轮原始输出5/5全同（确定性）；B与V4N原始输出全同0/5（c4非确定性，关Cache仍波动）。后端：T vs V1P raw全同0/5、标签同2/5、首分歧call0 5/5、T overall/local正确9/12 vs V1P 6/6（15次），V1P生成15,267 tokens vs T9,815（+55.5%）。前缀：B vs V4N标签同2/5、顺序4/5、bbox3/5。并发：V1P稳定5/5 vs B不稳定0/5；V4N总墙钟231–283s/5图 vs V1P407s、T393s。

## 4. 截断/格式失败与预算回放

- 审计 `analysis/truncation/`：§14.161 A/B/C截断5/8/12、格式重试6/9/13；B1–B3截断6/13/1、重试6/15/3、format-only0/5/2；全部调查2048截断（synthesis无截断），阶段post_tool/LAST_CHECK，全部为退化重复循环+未闭合标签；重试多输出提前verdict被LAST_CHECK打回，另有B2 3aac重试耗尽`unclosed_output`被误当多动作协议违规、B2/B3 eb016edited缺`</reasoning>`完整verdict被拒重采样后invalid verdict/synthesis skip。
- 固定输入预算回放 `analysis/replays/truncation/`：5例2048回放5/5逐字节复现原失败输出；4096下4/5仍截断/同样循环（与2048前缀完全相同，耗时/token约翻倍），仅B51724edited在966 tokens stop生成有效Fake/Not tampered verdict。结论不支持全局增预算。

## 5. 证据引用审计与代码缺陷

- `analysis/evidence/evidence_audit.json`、`evidence_findings.csv`、`evidence_report.md`：全300条记录30行runtime finding、16非pass会话（11failed+5pass_after）；除C0 ADM两行“低响应”措辞歧义（数字/专家正确）外均为检查器FP/过严，无真实虚构专家结果、跨专家数值错配、错误E-id、未投递字段或跨会话污染。
- 明确缺陷位置：`utils/evidence_ledger.py:_number_field_role` L1279–1300、`_is_claim/NON_EXECUTION_MARKERS` L99–112/L1257、`_rule_threshold_context_at` L306–319、`ENUMERATOR` L81、`_matches` L240–244；`state_machine/controller.py:_same_region_citation_findings` L1330–1410、协议违规分支L2948–2957、`synthesis_check` L5338–5350。详见主报告§6.3。
- 可选语义漏检人工案例：C eb081_ostrich original水印强响应支持Tampered（checker pass）、B/C 41587 edited忽略强候选、A 41587报告方位右上与bbox左下矛盾、C closing方位错；独立synthesis运行时无内容检查，离线复核仅同类FP无新虚构。

## 6. 首次分歧固定前缀回放（5例）

- `analysis/replays/divergence/`：对41587edited、026bird、081ostrich、55762edited、67476edited 5例，共同前缀62–166 tokens处下一token：Transformers fixed-prefix top1−top2 logprob gap为0/0.5/0/0/0.25 nat（3/5精确并列），vLLM为0.25/0.25/0.5/0/0.125（1/5并列），均≤0.5 nat；A-B候选margin vLLM相对T在4/5向B偏移或保持并列。首次分歧发生在极端近边界token，输入/前缀token数本地与vLLM一致。

## 7. 目录结构

| 路径 | 内容 |
|---|---|
| `diagnostic_manifest.json`、`diagnostic_reasons.csv`、`B0_reference_14161.json` | 40图固定诊断清单/原因/历史参照 |
| `B1/`、`B2/`、`B3/` | fresh-server重复：records/traces/perf_calls/gpu/server metrics/run_meta/group_meta |
| `factor/T1..T3、V1P1..3、V4N1..3、volatile_manifest.json` | 5张波动子集因子重复（含 logs/） |
| `analysis/stability/` | stability_summary.json、per_image_stability.json/csv、first_divergence.json、volatile_samples.json、submissions/*.csv、stability_report.md |
| `analysis/factor/` | factor_analysis.json、factor_per_sample.csv、factor_pair_divergence.json、factor_report.md |
| `analysis/truncation/` | truncation_audit.json、truncation_attempts.csv、truncation_report.md |
| `analysis/evidence/` | evidence_audit.json、evidence_findings.csv、evidence_report.md |
| `analysis/replays/` | truncation/{budget_replay.json,raw_outputs,budget_replay_report.md}、divergence/{cases_plan.json,raw_*.json,divergence_replay.json,divergence_replay_report.md}、replays.log |
| `analysis/report.md`、`analysis/review_notes.md` | 主报告（七问）与复核要点 |
| `run_config.json`、`expert_cache/probe_cache.json`、`logs/` | 配置/缓存副本/运行日志 |

## 8. 复现命令

```bash
cd /root/autodl-tmp/innovation_project
# 1) B1/B2/B3（已运行）
FORENSIC_ALLOW_GPU=1 python scripts/run_14162_repeats.py --exp sft_data/inference_acceleration_14162_20261221
# 2) 稳定性/截断/证据离线审计
python scripts/analyze_stability_14162.py
python scripts/audit_truncation_14162.py
python scripts/audit_evidence_14162.py
# 3) 因子重复（已运行）
FORENSIC_ALLOW_GPU=1 python scripts/run_14162_factor.py --exp sft_data/inference_acceleration_14162_20261221
python scripts/analyze_factor_14162.py
# 4) 固定输入回放（诊断；串行避免双后端同驻显存）
python scripts/replay_truncation_budget_14162.py --mode transformers
python scripts/replay_truncation_budget_14162.py --mode vllm
python scripts/replay_truncation_budget_14162.py --mode merge
python scripts/replay_divergence_14162.py --mode plan
python scripts/replay_divergence_14162.py --mode transformers
python scripts/replay_divergence_14162.py --mode vllm
python scripts/replay_divergence_14162.py --mode merge
```

## 9. 结论速览

- vLLM c4 **不能稳定复现自身结果**（联合标签一致37.5%、原始输出40/40不同）；主因并发4连续批处理调度/数值路径，非Prefix Cache；确定性c1后端亦与Transformers存在固定输出/标签偏移（5/5 raw不同、标签2/5同、正确率更低）。
- §14.161 B相对A准确率下降**主要为运行间波动**（40图B1–B3局部均值= A0，范围21–28；总体均值31.67 vs33），不能断言持续退化；但定位IoU/hit三轮均低于A0、后端固定偏差真实存在。
- 截断为2048下重复退化循环；4096预算4/5仍失败，不应全局增预算；应优先修格式/重试/协议/重复处理。
- evidence_check失败主要是**检查器明确代码缺陷**导致的FP（角色绑定/条件假设/阈值比较/序号计数/舍入/单专家同区/协议分类），无真实证据虚构或跨会话污染；人工语义规则错误仍存在但检查器未覆盖；独立synthesis无运行时内容检查。
- **不建议保留vLLM c4作为正式深判批量评测/权威后端**；正式仍用A Transformers串行；c4仅可作非权威初筛且需重复+人工复核，先修P0/P1问题。
