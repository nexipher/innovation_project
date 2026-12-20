# §14.158 48GB RTX 4090 快判原始串行 vs 并发6 完整60图对照

- 分支：`codex/inference-acceleration`（基于 §14.157 `7244d93a`，未合 main）
- 日期：2026-12-20；GPU：`NVIDIA GeForce RTX 4090` 48GB（49140 MiB）
- 配置：Qwen3-VL-8B-Instruct `0c351dd0`、BF16、greedy/temperature=0、non-thinking、max_new_tokens=1024；工具 PROBE/TruFor/PIM；fast 功能开关 FIRST LOOK=false、fast_first_look=false、fast_real_guard=false、LAST CHECK=false、candidate_exclusion=false；系统提示实测 27,754 chars / sha16 `7d4bfa117fab7a84`（与正式 main 快判一致）。
- 边界：不改鉴伪策略/提示词/专家阈值/控制器/加速实现；深判保持原始串行；未启动新200图、vLLM适配、SFT或合 main。

## 1. 固定60图清单与共享专家缓存

- `samples_60.json` / `samples_batch{1,2}.json`：从 §14.133 快判固定清单（`sft_data/fast_anonymous_14133_20261214/samples_batch{1,2}.json`）原样复制，保持 batch1/batch2 各30张及顺序；sha256 见 `run_config.json`。五数据集各12图（GenImage/MNW/AutoSplice/Columbia/EditBench），真值 Fake 36/Real 24；四类：真实未编辑24、整图生成18、真实底图篡改12、生成底图篡改6。
- 共享专家缓存：TruFor/PIM 核验复用 baseline60 cache 全部 60/60 命中（缺失0）；PROBE 运行前在当前48GB GPU 对全部60图真实测量补齐 `expert_cache/probe_cache.json`（60条，sha256 `b539b2a223e695a6…`，首调含加载34.20s、其余均值0.157s、峰值2.92GB；与 §14.157 12图重叠分数最大差0.0）。A/B 使用完全相同的 `--cache-dir` 与 `--probe-cache`；运行后核对：60/60样本首调prompt一致；59个有共同工具的样本同工具证据分数/support全部一致（84个证据token），1个样本`columbia__canonxt_kodakdcs330_sub_11__edited` A仅调TruFor/B仅调PIM（工具集合不相交，无共同工具可比较，标签均正确/Fake）；未发生重新专家推理或会话/图像/证据串用。

## 2. 运行配置与执行

| 组 | 批次 | 目录 | 配置 |
|---|---|---|---|
| A 原始串行 | A1→A2（30+30） | `A_serial/batch{1,2}/` | `--runtime baseline --release-mode per_sample --mode fast` |
| B 并发6 | B1→B2（30+30） | `B_c6/batch{1,2}/` | `--runtime shared_batch --mode fast --concurrency 6 --max-batch 6 --memory-profile auto --length-similarity-ratio 2.0 --batch-window-ms 500 --memory-safe --image-cache --preprocess-cache --release-mode none` |

严格按 A1→A2→B1→B2 顺序运行；四批均 30/30 成功、0 failures、0 OOM、0预算耗尽。每批运行后自动输出阶段统计 `analysis/phase_{A1,A2,B1,B2}_stats.{json,md}`；完整日志 `logs/{A1,A2,B1,B2}.log`、`logs/master.log`。

## 3. 主要结果

### 3.1 总体指标（弃权计入分母并单列）

| 组 | 正确/60 | Accuracy | Balanced Acc | Precision | Recall | F1 | 真图FP | 假图漏检(Fake→Real) | 假图弃权 | 总体弃权 | 错误 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A 原始串行 | 51 | 0.8500 | 0.8264 | 0.8947 | 0.9444 | 0.9189 | 4/24 | 2/36 | 0 | 3 | 6 |
| B 并发6 | 53 | 0.8833 | 0.8750 | 0.9167 | 0.9167 | 0.9167 | 3/24 | 2/36 | 1 | 2 | 5 |

- 差：正确 +2（51→53）、BA +0.0486、真图FP -1、总体弃权 -1、错误 -1；F1基本持平（.9189→.9167），Precision升、Recall降（TP 34→33，FP 4→3，FN2→2+假图弃权1）。
- 五数据集正确率（A→B）：GenImage 10→12、MNW 10→11、AutoSplice 8→9、Columbia 11→10、EditBench 12→11（每数据集12图）。
- 四类（A→B）：真实未编辑 17/24→20/24（FP 4→3，弃权3→1）；整图生成 18/18→17/18（A/B 均无Fake漏检Real，B新增1例Uncertain）；真实底图篡改 10/12→10/12（漏检2不变）；生成底图篡改 6/6→6/6。

### 3.2 专家调用、轮次与失败

- 工具调用数 A：PROBE 55 / TruFor 26 / PIM 12（总93，均值1.55/图）；B：PROBE 55 / TruFor 25 / PIM 9（总89，均值1.483/图）。
- 首调分布（P/T/M）：A 55/2/3；B 55/1/4。单专家结案：A 36/60（60.0%）、B 36/60（60.0%）。
- 模型轮次：A 180（均值3.00，P50 2/P95 5）；B 179（均值2.983，P50 3/P95 5）；模型调用尝试194 vs 193；格式重试14 vs 14（涉及样本13 vs 14）；截断1 vs 1；预算耗尽0 vs 0；推理失败0 vs 0；协议违规0 vs 0；halting_reason均全为 `model_concluded`。
- A调用序列：probe 31、probe→trufor 15、probe→trufor→pim 9、pim 3、trufor 2；B：probe 31、probe→trufor 19、probe→trufor→pim 5、pim 4、trufor 1。

### 3.3 总体改判与第一次分歧

- 总体改判6/60：改对1（错误→正确）、改错0、转为弃权2（正确→Uncertain）、解除弃权3（Uncertain→正确）；无Uncertain→错误。
- `genimage__Real__eb70b946…` Real：A Fake→B Real（改对）。相同 prompt/probe/TruFor(0.634/热区可靠性0.858)证据下，A把热区解释为局部篡改、B解释为自然背景无编辑证据。
- `mnw__Real__DIV2K_valid_HR__0879…` Real：A Uncertain→B Real（解除弃权）。probe低分0.0063后，A以“局部未测”弃权且未调局部工具；B先Real，复核调TruFor低分0.018后维持Real。
- `autosplice__51724__authentic` Real：A Uncertain→B Real（解除弃权）。call#1 A调TruFor、B直接判Real；随后B复核补测TruFor（含1次27字符格式重试）仍Real；A多调PIM后Uncertain。
- `genimage__Real__3aac7d1b…` Real：A Uncertain→B Real（解除弃权）。A首轮结案输出截断1024 token后重试弃权，触发结案前检查补测TruFor/PIM仍Uncertain；B正常Real，复核TruFor后维持Real。
- `columbia__canonxt_kodakdcs330_sub_11__authentic` Real：A Real→B Uncertain（转为弃权）。相同probe0.055后，A经复核补测TruFor0.086+PIM仍Real；B以“无局部测量”直接弃权未补测。
- `eb_gen_016_letter_style_real__original` Fake：A Fake→B Uncertain（转为弃权）。相同probe+TruFor0.382+PIM证据下，A把水印区域/重叠异常解释为支持AI生成→Fake；B认为未达强阈值无具体反证→Uncertain。
- 详细对话、证据、首次raw分歧字符偏移、动作分歧与逐案归因见 `analysis/causal_review.md`、`analysis/changed_cases.json`、`analysis/changed_cases/<sample>.md`。
- 行为字段变化（分开统计，不混称标签）：任意行为变化22/60；总体标签6；专家顺序12；专家次数11；模型轮次19；首工具1。

### 3.4 性能对照

| 指标 | A 原始串行 | B 并发6 | B/A |
|---|---:|---:|---:|
| 总墙钟 s（两批合计） | 1218.731 | 843.831 | 0.692（加速1.444x） |
| 模型加载合计 s | 16.995 | 17.112 | 1.007 |
| 去加载稳态墙钟 s | 1201.736 | 826.719 | 0.688（1.454x） |
| 吞吐 图/h | 177.23 | 255.97 | 1.444 |
| 平均单图摊销 s/图 | 20.312 | 14.064 | 0.692 |
| 单会话延迟均值 s | 19.811 | 78.960 | 3.986 |
| 单会话 P50 / P95 s | 14.246 / 35.450 | 62.953 / 164.003 | 4.419 / 4.626 |
| 输入 token 合计 | 1,726,511 | 1,713,944 | 0.993 |
| 输出 token 合计 | 36,305 | 35,679 | 0.983 |
| decode tokens/s | 35.893 | 56.930 | 1.586 |
| GPU 利用率均值 % | 91.24 | 93.83 | 1.028 |
| 峰值调用显存 GB | 24.075 | 36.186 | 1.503（+12.11GB） |
| GPU mem used max MB | 24375.1 | 36779.1 | — |

- B 分批：B1 墙钟381.67s（283.0图/h，decode58.93，峰值36.19GB）；B2 462.16s（233.7图/h，decode55.35，峰值35.84GB）。
- B 批量：49个batch事件，batch size分布 `{1:6, 2:6, 3:3, 4:13, 5:12, 6:9}`，平均3.939请求/batch，padding比例均值0.1245；queue_wait合计1167.06s（每次调用均6.047s，P50 0.382s/P95 21.739s/最大38.075s）。
- 显存限制缩批：**0次**（memory_limit延迟/候选失败0、single_fallback0、OOM0）；7次subset<pending来自 `length_spread` 相似长度聚簇（延迟10次，非显存不足）。显存估算49批均值14.372GB vs 实测增量均值11.237GB（均值高估3.134GB，最大绝对误差4.385GB）。
- 加速分解：wall 1.444x = decode吞吐比1.586 × 输出token比倒数(1/0.983=1.017) × decode时间占比B/A 0.895（A占比0.830、B0.743）；即吞吐提升主要来自批内并行decode；输出token/调用路径变化很小（输出token -1.7%、专家调用93→89、轮次180→179、重试14→14）；单会话延迟因排队/批量收集增加约4x，非单会话变快。

## 4. 结论与后续配置建议

- **准确率/稳定性**：B的总体指标未下降且略优（正确51→53、BA .8264→.875、真图FP4→3、假图漏检2→2、无correct→error改错；1改对+3解除弃权 vs 2转为弃权）。但逐图并非完全复现：6/60总体改判、22/60调用路径/轮次变化（其中专家顺序12、次数11、轮次19、首工具1）。因此不能声称“逐图完全保留原始串行输出”，应表述为“总体准确率保留且略升，但存在批量数值路径导致的行为漂移”；同一配置需整组一致使用、不可混用A/B逐图结果。
- **是否值得用于后续200/1000图**：若以吞吐为目标，**值得采用B固定并发6配置**（1.444x墙钟/吞吐提升、峰值36.2GB<48GB、0失败0 OOM、输出token基本不变）；若要求与正式main串行逐图严格一致或需要逐图复现，则使用A串行。后续新200图建议：固定使用B并发6（同一配置全批跑完并保存逐图对照），或先用A串行作为基准且将B作为性能/行为对照；深判继续原始串行。
- **200/1000图快判时间估算（基于实测线性外推，非新跑实测）**：200图 A 67.7min / B 46.9min（去加载66.8/45.9min）；1000图 A 338.5min / B 234.4min（去加载333.8/229.6min）。实际时间受图片长度、合批和排队影响。

## 5. 文件结构

- `run_config.json`：样本/缓存/配置/指标口径。
- `samples_60.json`、`samples_batch{1,2}.json`：固定60图清单（§14.133顺序）。
- `expert_cache/{probe_cache.json,expert_cache_prepare.json}`：60图共享专家测量缓存与校验报告。
- `A_serial/batch{1,2}/`、`B_c6/batch{1,2}/`：records/traces/perf_calls/gpu_samples/run_meta/backend_stats。
- `logs/`：A1/A2/B1/B2运行日志、阶段统计日志、master.log、run_progress_14158.json、命令记录。
- `analysis/`：`summary.json`、`report.md`、`per_image.csv/json`、`changed_cases.json`、`changed_cases/`、`causal_review.md`、`changed_behavior_samples.json`、`phase_*_stats.*`、`phase_stats.json`。
