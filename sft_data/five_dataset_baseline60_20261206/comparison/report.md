# §14.84 五数据集 60 图快判/深判基线

## 基线与配置

- 基线：main `5278562`（§14.83 合入后），实验分支
  `exp/five-dataset-baseline60-20261206`。
- 本轮固定运行时代码，只新增评测选择/运行/分析脚本；未改提示、工具选择、
  LAST CHECK、候选提示或快判逻辑。
- 60 张 JPEG-q95，五个数据集各 12 张；拆成两批各 30 张，每批都跑一次
  自主快判和一次自主深判，共 120 个独立会话。
- Base Qwen3-VL-8B-Instruct non-thinking、greedy；PROBE/TruFor/PIM；
  PROBE/TruFor/PIM 缓存先对全部 60 张预取，两种模式共用同一缓存。
- 两种模式 FIRST LOOK=false；快判 LAST CHECK=false；深判 LAST CHECK=true、
  candidate_exclusion=on。每次只输入一张待检图，配对、真值和掩码仅用于
  离线评分。

## 样本

| 数据集 | 张数 | 组成 |
|---|---:|---|
| GenImage | 12 | 6 生成图（6 个生成器各 1）+ 6 Real |
| MNW | 12 | 6 生成图（4 个生成器）+ 6 DIV2K Real |
| AutoSplice | 12 | 6 对：官方 test 源，authentic + forged q95；2 大/2 中/2 小掩码 |
| Columbia | 12 | 6 spliced（2 大/2 中/2 小 camera2 掩码）+ 6 authentic 对照；无官方同源配对 |
| EditBench | 12 | 6 对 holdout：生成底图 + 编辑图；两者总体均为 Fake |

- EditBench 的 original 局部真值为 Not tampered，edited 为 Tampered；重点
  比较两者的局部标签。
- 选择避开此前实验样本清单中的源图及其变体：GenImage 19、MNW 8、
  AutoSplice 129、Columbia 33、EditBench 21 个源单位被排除。
- 清单：`samples_60.json`；逐图选择说明：`selection.md`；排除源：
  `excluded_sources.json`。

## 总览（弃权计入分母）

| 指标 | 快判 | 深判 |
|---|---:|---:|
| 总体判对 | **51/60** | **45/60** |
| 弃权 | 3/60 | 8/60 |
| 真图误报 | **4/24** | **5/24** |
| 实际专家调用 | 93（平均 1.55） | 146（平均 2.43） |
| 端到端耗时 | 1693.4 s（平均 28.22 s） | 5542.6 s（平均 92.38 s） |
| 一次调用判对 | **32/60** | 3/60 |

## 分数据集

| 数据集 | 模式 | 总体判对 | 弃权 | 真图误报 | 调用 | 耗时 | 一次调用判对 |
|---|---|---:|---:|---:|---:|---:|---:|
| GenImage | 快判 | 11/12 | 1 | 0/6 | 20/1.67 | 371.1 s/30.93 s | 6/12 |
| GenImage | 深判 | 9/12 | 1 | 2/6 | 30/2.50 | 945.6 s/78.80 s | 0/12 |
| MNW | 快判 | 11/12 | 0 | 1/6 | 19/1.58 | 397.1 s/33.09 s | 6/12 |
| MNW | 深判 | 10/12 | 1 | 1/6 | 33/2.75 | 1761.7 s/146.81 s | 0/12 |
| AutoSplice | 快判 | 7/12 | 1 | 3/6 | 19/1.58 | 295.9 s/24.66 s | 5/12 |
| AutoSplice | 深判 | 7/12 | 3 | 1/6 | 27/2.25 | 926.2 s/77.18 s | 0/12 |
| Columbia | 快判 | 11/12 | 0 | 0/6 | 22/1.83 | 415.2 s/34.60 s | 5/12 |
| Columbia | 深判 | 9/12 | 1 | 1/6 | 24/2.00 | 789.4 s/65.79 s | 3/12 |
| EditBench | 快判 | 11/12 | 1 | — | 13/1.08 | 214.0 s/17.84 s | 10/12 |
| EditBench | 深判 | 10/12 | 2 | — | 32/2.67 | 1119.7 s/93.31 s | 0/12 |

## 深判整图与局部

| 数据集 | 整图来源判对 | 编辑局部 Tampered | 未编辑局部误报 | 定位 IoU |
|---|---:|---:|---:|---:|
| GenImage | 12/12 | 0/0 | 3/12 | — |
| MNW | 10/12 | 0/0 | 2/12 | — |
| AutoSplice | 4/12 | **0/6** | 1/6 | **0.000** |
| Columbia | 9/12 | **5/6** | 1/6 | **0.816** |
| EditBench | 10/12 | **4/6** | 2/6 | **0.285** |
| 合计 | 45/60 | **9/18** | **9/42** | **0.367** |

### 深判补出的局部判断和定位

- Columbia 5 张 edited 全部局部 Tampered：`canonxt_kodakdcs330_sub_19`
  IoU 0.992、`canonxt_kodakdcs330_sub_11` 0.957、
  `canong3_kodakdcs330_sub_18` 0.982、`canong3_kodakdcs330_sub_04` 0.981、
  `canong3_kodakdcs330_sub_13` 0.984；快判这 5 张总体也都判 Fake。
- EditBench edited 4 张局部 Tampered：`eb_gen_045` IoU 0.275、
  `eb_gen_081` 0.649、`eb_gen_016` 0.142、`eb_gen_024` 0.644。其中
  `eb_gen_016` 快判总体 Uncertain，深判总体 Fake；其余 3 张快判已 Fake。
- AutoSplice 6 张 edited **没有一张**补出局部 Tampered：
  `44747/67476/63067/55762` 为 Uncertain，`41587/51724` 为 Not tampered。
  这 6 张的 TruFor 高响应大多存在，但模型仍以“自然纹理/背景/无可见内容
  变化”解释，或最终又写成“局部未测量”。

### 深判局部误报（9/42）

- GenImage 3/12：`SD15__836_sdv5_00039`（生成图）、
  `Real__eb70b946`、`Real__3aac7d1b`。
- MNW 2/12：`ByteDance_Seedream_v4_dfe536e7`、`Midjourney_v7_159bb8f8`。
- AutoSplice 1/6：`51724__authentic`。
- Columbia 1/6：`canong3_canonxt_sub_15__authentic`。
- EditBench 2/6：`eb_gen_016_letter_style_real__original`、
  `eb_gen_024_cat__original`（生成底图，无局部编辑）。
- 其中 3 张是生成图、2 张是 EditBench 生成底图、4 张是 authentic 真图。

## 快判一次调用判对（32/60）

- GenImage 6 张：全部 6 张生成图（`probe` Fake，12.8–49.4 s）。
- MNW 6 张：全部 6 张生成图（`probe` Fake，15.2–23.6 s）。
- AutoSplice 5 张：`44747/63067/67476/51724/55762` edited（`probe` Fake，
  12.9–17.5 s）。
- Columbia 5 张 edited：`19`（`pim`）、`11`（`trufor`）、`18`（`pim`）、
  `04`（`pim`）、`13`（`trufor`），17.1–21.4 s。
- EditBench 10 张：`045/081/026/024/110` 的 original + edited 全部
  `probe` Fake，14.6–19.5 s。
- 快判未一次判对：3 张弃权（GenImage `3aac7d1b` authentic、AutoSplice
  `41587` authentic、EditBench `eb_gen_016` edited）和 4 张真图误报
  （MNW `0857`、AutoSplice `44747/67476/51724` authentic）。
- AutoSplice 快判 5 张 edited 一次调用判对，但 3 张 authentic 被 PROBE
  判 Fake，导致该数据集总体只有 7/12。

## 运行问题

- 第一批深判第 8/30 张（MNW `ByteDance_Seedream_v4_...`）触发 CUDA OOM：
  生成阶段需再分配 924 MiB，GPU 31.48 GiB 已用 30.66 GiB。前 7 条记录
  已写入 `records.jsonl`。
- 修正仅涉及评测运行器：设置 `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`，
  并在每个会话结束后 `gc.collect()` + `torch.cuda.empty_cache()`；不改
  运行时或提示。续跑后第 8 张成功，最终四组均 30/30、0 failures。
- 初始 OOM 记录保留在 `batch1/deep/failures_initial.json`，最终
  `failures.json` 为空。

## 结论

- 当前固定主线的 60 图基线：快判总体 51/60（85.0%）、深判 45/60（75.0%）；
  快判弃权更少（3 vs 8）、真图误报略少（4/24 vs 5/24）、调用和耗时明显更低。
- 深判的局部能力在 Columbia 上最稳定（5/6，IoU 0.816），EditBench 编辑图
  4/6（IoU 0.285）；AutoSplice 0/6 是本轮最大缺口，且深判在生成图/生成
  底图上产生 5 张局部 Tampered 误报。
- 深判整图来源 45/60；AutoSplice edited 多被写成 AI-generated（真值为
  Real），整图来源在该数据集只有 4/12。
- 本轮只建立基线；固定调用对照留到下一轮，不据此改运行时。

## 交付入口

- 样本清单：`samples_60.json`（逐图真值、来源、批次、掩码）
- 选择说明：`selection.md`；排除源：`excluded_sources.json`
- 逐图结果：`comparison/per_image.csv`、`comparison/per_image.json`
- 汇总：`comparison/summary.json`、本报告
- 快判轨迹：`batch1/fast/traces/`、`batch2/fast/traces/`
- 深判轨迹：`batch1/deep/traces/`、`batch2/deep/traces/`
- 逐图记录：`batch{1,2}/{fast,deep}/records.json`
- 预取分数：`prefetch_scores.json`；缓存：`cache/`（不纳入提交）
