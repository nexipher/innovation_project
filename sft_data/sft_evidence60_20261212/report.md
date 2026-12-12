# §14.126 证据采纳 / 主动复核 / 正确结案 SFT 训练数据准备报告

**状态：候选数据与审核工作台已完成；未训练、未跑正式评测、未合并 main。**
本轮交付 60 条独立源图的教师轨迹，等待人工审核通过后再启动 LoRA。

## 1. 基线、代码与配置

- 深判系统提示：§14.115 产物
  `sft_data/evidence_review60_20261210/rep14_115_v1_20261211/analysis/prompt_deep.txt`
  - 字符数 **15,545**，字节数 15,845
  - SHA256 前 16 位 **`b261f28f526fad42`**
- 模型：`Qwen/Qwen3-VL-8B-Instruct`，固定 revision
  `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`。教师文本由人工/脚本构建，
  **60 条轨迹没有使用 Base Qwen 生成作为监督**；PROBE/TruFor/PIM 的调用、证据
  token、工具图片和控制器校验全部是真实运行。
- 工具池：PROBE / TruFor / PIM；请求模式 deep；FIRST LOOK 关闭；LAST CHECK 开启；
  candidate exclusion 开启；greedy / non-thinking 只约束后续 Base/LoRA 评测，
  不用于本轮 teacher 文本生成。
- 保留的后续工程修复：
  - §14.121 最终标签一致性校验（含 `local Tampered → verdict Fake`）；
  - §14.117 evidence basename 路径；
  - §14.123/§14.124 的 **candidate-anchored** 视觉裁剪（不再使用模型预调用 bbox 决定裁剪）。
- **未迁入**：
  - §14.124 的 25% 周边上下文、整物体/三层空间提示；本轮
    `FORENSIC_LOCAL_CONTEXT_MARGIN=0`；
  - §14.125 的可靠性四档、PIM 复核触发提示与扩展局部 hint。
- 代码身份与脚本哈希见 `PROVENANCE.json`；运行配置见
  `trajectories/{config.json,run_meta.json}`。构建时 HEAD 为 `7335d9bb`，本报告、
  脚本与数据随后提交到 `codex/deep-evidence-review`。

## 2. 数据来源、隔离与去重

| 来源 | 可用训练侧 | 本轮使用 | 说明 |
|---|---|---:|---|
| AutoSplice | `split_manifest` 的 `dev` | **43** | 28 forged + 15 authentic；同一 source 只取一张 |
| GenImage | `GenImage_q95/split_manifest.json` 的 `dev` | **17** | 10 Fake + 7 Real；未用 test/val |
| MNW | 无独立训练划分 | **0** | `dev_final_split.json` 只有 dev/extension/final，均属评测/留出 |
| **合计** | | **60 独立源图** | 60 条轨迹，无重复 source_id |

隔离检查：
- 读取并排除 §14.115/§14.121/§14.124/§14.125 的 16+4、完整 60、base200、
  deep_eval24、screen40 等评测清单；
- 最终 60 条与排除清单的 `source_id` 交集为 **0**，路径交集为 **0**；
- 未使用 AutoSplice/GenImage 的 val/test；
- 真值与 mask 只进入离线选择/审核页，不进入系统提示、用户轮、工具 token 或教师输入。

数据集分布：AutoSplice 43（71.7%）、GenImage 17（28.3%）、MNW 0。
GenImage 组：ADM 2、Midjourney 3、Glide 2、SD14 1、SD15 1、VQDM 1、Wukong 0
（本轮随机池中 Wukong 未入选；不是能力缺口的有意排除）。

## 3. 规模与三类能力

每条轨迹有一个 **primary_capability**，允许同时带多个细分标签：

| 主要能力 | 数量 |
|---|---:|
| A 专家证据采纳 | **20** |
| B 主动复核与工具选择 | **20** |
| C 正确结案与证据综合 | **20** |
| **合计** | **60** |

细分标签覆盖（可重叠）：

| 标签组 | 覆盖数（近似） |
|---|---:|
| A1 强响应 + 高可靠 | 11 |
| A2 视觉不明显但证据强 | 2 |
| A3 整物体候选 | 5 |
| A4 中等可靠性 + 同区/第二专家 | 11 |
| A5 PIM 独立定位/PIM-only | 8 |
| A6 真实图误响应排除 | 14 |
| B1 强响应但可靠性不足 | 5 |
| B2 定位不清/小对象补充 | 2 |
| B3 PIM 首调/TruFor 复核 | 5 |
| B4 同区互相印证 | 11 |
| B5 专家冲突 | 4 |
| B6 单一专家充分停止 | 5 |
| B7 复核后仍不足 | 1 |
| C1 高 PROBE + 局部 Uncertain | 7 |
| C2 低/中 PROBE + 局部 Tampered | 13 |
| C3 低 PROBE + 无局部编辑 | 13 |
| C4 中间分数 + 局部调查 | 3 |
| C5 整图 Fake 仍做局部调查 | 7 |
| C6 局部 Tampered→总体 Fake | 1 |
| C7 证据不足 Uncertain | 4 |
| C8 视觉/证据冲突 | 8 |

## 4. 工具调用分布

| 指标 | 分布 |
|---|---|
| 首调 | PROBE 22 / TruFor 25 / PIM 13 |
| 单次调用 | 11（TruFor 8 / PIM 3） |
| 双次调用 | 41 |
| 三次调用 | 8 |
| 专家调用总计 | 117（PROBE 32 / TruFor 45 / PIM 40） |
| 双局部专家 | 25 条：TruFor→PIM 20、PIM→TruFor 5 |
| 实际调用序列 | `trufor→pim` 12、`trufor` 8、`probe→trufor` 8、`probe→trufor→pim` 7、`probe→pim` 7、`pim→trufor` 5、`pim→probe` 5、`trufor→probe` 4、`pim` 3、`trufor→pim→probe` 1 |

每条轨迹的调用顺序与 `call_order` 一致；工具调用标签实际进入监督，不是只在文字中
声称“需要复核”。PIM-only 的 3 条都基于 PIM 自身热区，不补造图级分数或可靠性。

## 5. 标签分布

| 分项 | Fake / Tampered | Real / Not tampered | Uncertain |
|---|---:|---:|---:|
| 总体 `verdict` | **37** | **19** | **4** |
| 局部 `local_manipulation` | **28** | **19** | **13** |
| 源数据真值 | 38 Fake | 22 Real | 0（二值真值） |

- 28 条局部 Tampered 均来自 AutoSplice forged；其 `suspicious_regions` 使用专家
  实际候选 bbox，离线与 mask 的 bbox IoU **均值 0.8406、最小 0.5647**
  （mask 仅用于离线核对，没有进入教师输入）。
- 4 条总体 Uncertain：
  - 44154、41158、62579：真实图，但整图高分/局部中等证据冲突；
  - `Glide GLIDE_1000_200_06_659`：PROBE 中间档、TruFor 无高响应候选。
- GenImage Fake 的 9 条局部标为 **Uncertain**，不是“Not tampered”。整图生成已成立时，
  局部热区与全局生成纹理重合，现有工具无法区分局部重绘和整图生成；这是有意保留的
  局部不确定性，避免把整图生成伪装成局部编辑证据。
- 3 条真实图总体 Uncertain，而不是强行判 Real；用于训练“证据冲突时不硬结案”。

## 6. 旧候选复用、改写与新增

- **旧候选复用：6 条**
  - `autosplice__55310__1__q95`
  - `autosplice__54029__1__q95`
  - `autosplice__40745__1__q95`
  - `autosplice__45713__authentic__q95`
  - `autosplice__41158__authentic__q95`
  - `autosplice__40323__authentic__q95`
  - 这 6 条均来自之前已审核的 train-side 候选（`sft_candidates_20261127` /
    `sft_deep_local_20261202`）；本轮重新测量真实专家并**重写监督文本**。
- **直接沿用旧模型轨迹：0 条。**
- **本轮新增独立源图：54 条。**
- **新增监督文本：54 条；重写旧候选监督文本：6 条。**
- 所有 60 条 `assistant_source = teacher_scripted_real_tools`，
  `raw_model_output = null`，并在审核页明确标注“未使用 Base 模型输出作为监督”。

## 7. 轨迹与监督设计

- 每条轨迹沿用当前 runtime 的多轮格式：原图首轮 → 真实证据 token + 工具图 →
  状态/复核反馈 → `<reasoning>` + `<verdict>`。
- 首轮只写可见内容、具体疑点和首调理由，不引用尚未收到的分数/热图/掩码/真值。
- 局部返回后先写候选覆盖内容、区域响应/覆盖、同区可靠性（TruFor；PIM 无可靠性图），
  再决定补测/结案；不把图级分数、区域响应和可靠性合成新分数。
- 复核轮明确“要解决的具体问题”，实际输出对应 `<call_x>`；PIM/TruFor 双向都有。
- 最终按实际字段输出 `verdict`、`local_manipulation`、`suspicious_regions`、
  `certainty`、`primary_evidence`、`synthesis`、`report`；证据 ID 与轨迹一致。
- 教师不根据 mask 反向编造理由；28 条局部 Tampered 的候选均落在真实编辑区域附近，
  且文本只描述候选覆盖内容，不声称具体编辑手法。
- 对存在明显视觉痕迹的样本（如 42407 喷气机、55316 红伞、56417 国旗）也没有把
  “肉眼可见”当作唯一证据；对视觉不明显的样本（68007 汤碗、58930 人像）则明确
  写出“肉眼未见明显接缝，但专家证据支持局部篡改”。

## 8. Dry-run：序列、图片与监督掩码

只加载 Qwen3-VL processor，未加载模型、未训练。完整数据见
`trajectories/dry_run.json` 与 `dry_run.md`。

| 指标 | 值 |
|---|---:|
| 样本 | 60 |
| 输入 token | min 7,311 / P50 9,318 / P90 12,627 / P95 14,007 / max **19,465** / mean 10,290.5 |
| 图片数 | min 3 / max 7 / mean 5.12 |
| 监督 token | min 673 / max 1,374 / mean 947.6 / 合计 **56,859** |
| 超 `max_length=20000` | 0 |
| 必需工具调用被监督 | **60/60** |
| 最终 verdict 被监督 | **60/60** |
| `local_manipulation` 被监督 | **60/60** |

决策轮监督分布：

| 轮类型 | 样本轮数 | 监督 token | 占比 |
|---|---:|---:|---:|
| `call_probe` | 32 | 4,129 | 7.3% |
| `call_trufor` | 45 | 6,023 | 10.6% |
| `call_pim` | 40 | 6,270 | 11.0% |
| 最终裁决/报告 | 60 | 40,437 | **71.1%** |

**是否需要分轮采样/加权（本轮不训练）：** 最终结案轮占监督 token 的 71.1%，
动作轮合计 28.9%。call 标签本身都在监督内，且工具调用只出现在动作轮末尾；
长报告文本可能让最终 verdict 的 token 主导梯度。如果首轮 LoRA 出现“会写报告但
不主动补测/PIM 首调偏少”，优先做 **按 assistant 轮归一化 loss** 或把动作轮权重
提高到 1.5–2×，而不是复制样本；不要简单截断 report/synthesis，否则会教出空报告。
本轮不改训练参数，等待审核。

## 9. 审核工作台

入口：

```
sft_data/sft_evidence60_20261212/review/index.html
```

- 直接双击/浏览器打开，无服务器；页面内嵌 `samples.json`，所有图片使用相对路径；
- 60 条卡片，支持按主要能力、数据集、首调、是否复核、最终标签、局部标签、
  审核状态和文本搜索筛选；
- 每条展示：
  1. 样本编号、数据集、来源、能力标签、真值/拟训练标签；
  2. 原图、审核辅助 bbox、TruFor 原图/异常/可靠性、PIM 热图/裁剪；
  3. 首轮画面描述、可见疑点、首调理由；
  4. 实际调用序列、每轮 assistant 候选答复与真实证据 ID/分数/候选；
  5. 最终 verdict/local/suspicious_regions/report/synthesis；
  6. 真值与 mask 单独放在“模型未收到”区；
  7. 监督 token/图片数/原始模型输出状态/来源与审核重点；
- 审核状态：通过、需修改、排除、已修改、待审核；备注；浏览器 localStorage 草稿；
- 导出 JSON、导入 JSON；页面不写回仓库；
- 压缩审核资源 13 MB、447 个文件；原始 66 MB 专家 artifact 与 180 MB TruFor cache
  留在本地，不提交。`review/samples.json` 与 `index.html` 同源。

## 10. 关键样本与风险

- **42407**：喷气机与道路场景，TruFor .982、区域 .865/.831；单 TruFor 结案，
  训练“强证据、单专家可停止”。审核重点：不要因视觉明显就虚构具体编辑手法。
- **55316**：山村红伞；TruFor .991、区域 .835/.909；局部 Tampered。
- **68007**：汤碗；TruFor .997、区域 .942/.945，但肉眼几乎没有明显接缝；训练
  “肉眼不明显也可采纳专家证据”。
- **58930**：人物与草地，TruFor 图级仅 .405，但区域 .865/.735；训练“图级分数不是
  局部判定的唯一依据”。
- **59634**：TruFor 区域 .914 但可靠性 .262；PIM 复核后仍支持局部 Tampered；训练
  低可靠性下的第二位专家路径。
- **40745**：PIM-only，热区落在黄色路牌；训练 PIM 单独定位，不补造可靠性。
- **51588 / 56338 / 46645**：真实图上的热狗纹理、刀刃边缘、画框纹理触发高响应；
  训练“具体同区自然结构”排除误响应。
- **44154 / 41158 / 62579**：高 PROBE 与局部中等证据冲突，保留总体 Uncertain；
  训练“不把未解决冲突写成 Real 或 Fake”。
- **GenImage Fake 44–52**：整体生成已成立，局部热区与生成纹理重合，局部保留
  Uncertain；训练“整体 Fake 不自动完成局部调查”。
- **53 Glide 白碗**：PROBE 中间档 .646、TruFor 无高响应候选；总体/局部都 Uncertain；
  训练“中间分数和弱局部证据时不硬判”。

## 11. 后续建议（待审核通过后）

### 11.1 LoRA 配置建议

- 基座：同 revision 的 Qwen3-VL-8B-Instruct；frozen vision tower + PROBE/TruFor/PIM；
- LoRA：rank 16、alpha 32、dropout 0.05，target q/k/v/o + gate/up/down；
- 优化：SGD lr 1e-3（与之前 7 条/24 条实验保持可比），bf16，gradient checkpointing，
  micro-batch 1，gradient accumulation 8，2 epochs（约 120 optimizer steps）；
- `max_length`：最长样本 19,465；建议 **20,480** 作为首轮配置（不截断），
  同时在 3 条最长样本上做 10-step profiling；若 OOM，明确报告并改用 24,576
  或减少图片/分辨率，绝不能静默截断；
- 固定 seed，保存 adapter 与 `run_manifest.json`；不把 adapter 权重提交仓库。

### 11.2 评测建议

- Base 与 LoRA 使用同一 §14.115 系统提示、同一工具池、同一 §14.121 一致性校验、
  同一 evidence basename 路径、`FORENSIC_LOCAL_CONTEXT_MARGIN=0`、greedy、
  max_new_tokens 一致；
- 先在 **16 代表图 + 4 张 §14.121 验证图** 上配对对照；若稳定，再跑完整 60；
  200 图与 test 不进入本轮；
- 汇报：总体正确/真图 FP/弃权/Fake 检出，局部 T/FP/U、IoU、总体+局部同时判对，
  首调分布、单/双/三调用、PIM 复核/采纳、LAST CHECK、validation、截断、耗时；
- 额外动作指标：首调工具是否满足样本目标、需要复核时是否实际调用、证据引用是否
  与实际 token 一致、PIM-only 是否被误写成图级分数；
- 停止条件：整体不升或真图 FP 增加、局部 T/IoU 下降、截断/格式失败增加时，
  不扩 60/200、不合并 main。

## 12. 产物与限制

- 训练候选与证据：
  `sft_data/sft_evidence60_20261212/{pool_manifest.json,selected.json,plans.json,evidence/measurements.json,evidence_reuse/measurements.json}`
- 轨迹与 dry-run：
  `sft_data/sft_evidence60_20261212/trajectories/{records.json,records.jsonl,traces/,config.json,run_meta.json,dry_run.json,dry_run.md,prompt_deep.txt}`
- 审核页：
  `sft_data/sft_evidence60_20261212/review/{index.html,assets/,samples.json,README.md}`
- 代码：`scripts/{prepare,measure,build_plans,build_trajectories,dry_run,build_workbench}_sft_evidence60*.py`；
  测试：`tests/test_sft_evidence60.py`。
- 验证：`pytest -q` **1890 passed, 6 skipped**（2026-12-12）；`tests/test_sft_evidence60.py`
  5 项通过；审核页在 jsdom 中执行成功（60 卡、A 筛选 20、状态按钮/备注校验生效）。
- 提交：代码 `49525675`；数据 `52cc2065`；审核页兼容修复 `6cf68a72`。
- 限制：
  - 教师轨迹是人工/脚本构建，不是 Base 模型输出；审核页已明确标注；
  - MNW 因无独立训练划分未使用；
  - 真实图高响应排除仍依赖教师判断，可能过于乐观；
  - GenImage Fake 的局部标签仅为 Uncertain，不声称“无局部编辑”；
  - 6 条旧候选已重新测量/重写，不是直接沿用旧轨迹。
