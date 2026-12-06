> 历史记录：本轮已切换到新版总体真伪口径，最新逐条修订见 `overall_truth_revision_audit.md`。

# PROBE 监督答复逐条修订

只改训练目标；运行时提示、工具规则、证据返回和源图均未改。整图标签以模型作答时已收到的 PROBE/TruFor/PIM token 和原图为依据，不使用掩码、数据集标签或事后真值。

## 优先 9 条：PROBE > 0.5 且旧整图 Uncertain 的强局部证据样本

| sample | PROBE | 旧整图 | 新整图 | 修订理由 |
|---|---:|---|---|---|
| `autosplice__54029__1__q95` | 0.7219 | Uncertain | Uncertain | Uncertain→Uncertain；PROBE 0.7219 明示支持整图 AI-generated；原图树皮/草地/水面/衣物褶皱具体连续，已确认异常只在右侧白色衣物，PROBE 无法区分整帧生成与局部合成插入。 |
| `autosplice__45749__1__q95` | 0.9994 | Uncertain | AI-generated | Uncertain→AI-generated；PROBE 0.9994 接近饱和，整图按 AI-generated；企鹅身体局部 Tampered，雪地/背景仍不确定。 |
| `autosplice__69868__0__q95` | 0.8101 | Uncertain | Uncertain | Uncertain→Uncertain；PROBE 0.8101 支持整图 AI-generated；老虎毛发/水滴/水花/岸边背景自然连续，已确认异常只在虎身，保留 Uncertain。 |
| `autosplice__48251__0__q95` | 0.9308 | Uncertain | Uncertain | Uncertain→Uncertain；PROBE 0.9308 支持整图 AI-generated；发丝/皮肤/墙面/室内透视自然，已确认异常只在头肩，保留 Uncertain。 |
| `autosplice__45914__2__q95` | 0.9899 | Uncertain | AI-generated | Uncertain→AI-generated；PROBE 0.9899 接近饱和，整图按 AI-generated；公交车车身局部 Tampered，道路/树木仍不确定。 |
| `autosplice__64223__2__q95` | 0.5434 | Uncertain | Uncertain | Uncertain→Uncertain；PROBE 0.5434 仅略高于阈值、支持力度有限；地面落叶/树枝/容器细节自然，已确认异常只在容器，保留 Uncertain。 |
| `autosplice__72548__1__q95` | 0.8643 | Uncertain | Uncertain | Uncertain→Uncertain；PROBE 0.8643 支持整图 AI-generated；舞者轮廓/舞台地面/背景光斑自然，已确认异常只在舞者身体，保留 Uncertain。 |
| `autosplice__40745__1__q95` | 0.9988 | Uncertain | AI-generated | Uncertain→AI-generated；PROBE 0.9988 接近饱和，整图按 AI-generated；TruFor/PIM 只确认牌组区域 Tampered，bbox 改为 PIM 高响应区 [91,141,821,961]。 |
| `autosplice__56646__0__q95` | 0.9963 | Uncertain | AI-generated | Uncertain→AI-generated；PROBE 0.9963 接近饱和，整图按 AI-generated；头部局部 Tampered，TruFor 低可靠、定位仅限头部。 |

## 其余 PROBE 高分且旧整图 Uncertain 的样本

| sample | class | PROBE | 旧整图 | 新整图 | 说明 |
|---|---|---:|---|---|---|
| `autosplice__41158__authentic__q95` | counter_evidence | 0.9758 | Uncertain | Uncertain | Uncertain→Uncertain；PROBE 0.9758 支持整图 AI-generated；原图皮肤/胡须/红衣/背景具体自然，TruFor 未发现局部编辑，高分与视觉反证冲突，保留 Uncertain。 |
| `autosplice__67006__authentic__q95` | counter_evidence | 0.5527 | Uncertain | Uncertain | Uncertain→Uncertain；PROBE 0.5527 仅略高于阈值；老照片相纸/帽檐/眼镜/皮肤细节自然，局部 Not tampered，保留 Uncertain。 |
| `autosplice__45883__1__q95` | ambiguous_evidence | 0.9802 | Uncertain | Uncertain | Uncertain→Uncertain；PROBE 0.9802 支持整图 AI-generated；舞台灯光/皮肤/头发/麦克风/衣料细节自然，TruFor/PIM 未形成一致局部边界，保留 Uncertain。 |

## 其余样本

| sample | class | PROBE | 旧整图 | 新整图 | 说明 |
|---|---|---:|---|---|---|
| `autosplice__55310__1__q95` | strong_edited | 0.078204 | Real | Real | PROBE 低于阈值，支持整图 Real；整图标签未改。 |
| `autosplice__48152__0__q95` | strong_edited | 0.012551 | Real | Real | PROBE 低于阈值，支持整图 Real；整图标签未改。 |
| `autosplice__71090__1__q95` | strong_edited | — | Uncertain | Uncertain | PROBE 未测；整图保持未测量（Uncertain），未改。 |
| `autosplice__51186__authentic__q95` | counter_evidence | 0.000812 | Real | Real | PROBE 低于阈值，支持整图 Real；整图标签未改。 |
| `autosplice__65547__authentic__q95` | counter_evidence | 0.037187 | Real | Real | PROBE 低于阈值，支持整图 Real；整图标签未改。 |
| `autosplice__40323__authentic__q95` | counter_evidence | 0.00592 | Real | Real | PROBE 低于阈值，支持整图 Real；整图标签未改。 |
| `autosplice__60480__authentic__q95` | counter_evidence | 0.232058 | Real | Real | PROBE 低于阈值，支持整图 Real；整图标签未改。 |
| `autosplice__45713__authentic__q95` | counter_evidence | 0.151565 | Real | Real | PROBE 低于阈值，支持整图 Real；整图标签未改。 |
| `genimage__Real__96d68646-b0a2-450e-ac0a-a5a1b58aa6c8__q95` | counter_evidence | 0.016567 | Real | Real | PROBE 低于阈值，支持整图 Real；整图标签未改。 |
| `genimage__Real__b3cfabea-3cae-414b-a9e7-37f421542552__q95` | counter_evidence | 0.001705 | Real | Real | PROBE 低于阈值，支持整图 Real；整图标签未改。 |
| `genimage__Real__e4ce4d06-00f7-456f-a17e-6049516d9668__q95` | counter_evidence | 0.00012 | Real | Real | PROBE 低于阈值，支持整图 Real；整图标签未改。 |
| `autosplice__44608__authentic__q95` | counter_evidence | 0.279506 | Real | Real | PROBE 低于阈值，支持整图 Real；整图标签未改。 |
| `autosplice__57332__authentic__q95` | counter_evidence | 0.457679 | Real | Real | PROBE 低于阈值，支持整图 Real；整图标签未改。 |
| `autosplice__60430__1__q95` | ambiguous_evidence | — | — | — | 目标为 call PIM，未给整图裁决；本表不适用。 |
| `autosplice__68120__2__q95` | ambiguous_evidence | — | — | — | 目标为 call PIM，未给整图裁决；本表不适用。 |
| `autosplice__62150__1__q95` | ambiguous_evidence | — | — | — | 目标为 call PIM，未给整图裁决；本表不适用。 |
| `autosplice__56257__2__q95` | ambiguous_evidence | — | — | — | 目标为 call PIM，未给整图裁决；本表不适用。 |
| `autosplice__73185__1__q95` | ambiguous_evidence | — | — | — | 目标为 call PIM，未给整图裁决；本表不适用。 |
| `autosplice__49342__0__q95` | ambiguous_evidence | — | — | — | 目标为 call PIM，未给整图裁决；本表不适用。 |
| `autosplice__55749__0__q95` | ambiguous_evidence | — | Uncertain | Uncertain | PROBE 未测；整图保持未测量（Uncertain），未改。 |
| `autosplice__45722__1__q95` | ambiguous_evidence | — | Uncertain | Uncertain | PROBE 未测；整图保持未测量（Uncertain），未改。 |
| `autosplice__52769__authentic__q95` | ambiguous_evidence | 0.093739 | Real | Real | PROBE 低于阈值，支持整图 Real；整图标签未改。 |
| `autosplice__70684__authentic__q95` | ambiguous_evidence | 0.002166 | Real | Real | PROBE 低于阈值，支持整图 Real；整图标签未改。 |
| `autosplice__55107__0__q95` | ambiguous_evidence | — | Uncertain | Uncertain | PROBE 未测；整图保持未测量（Uncertain），未改。 |

## 汇总

- 优先强局部样本：9 条。
- 全部 PROBE > 0.5 且旧整图 Uncertain：12 条。
- 整图标签改变：4 条（autosplice__45749__1__q95, autosplice__45914__2__q95, autosplice__40745__1__q95, autosplice__56646__0__q95）。
- 其余优先样本保留 Uncertain，但全部改为“先写 PROBE 分数与支持方向，再写原图具体反证/个案适用性疑点”；不再用“未校准”“不定位”“只有一个全局专家”单独弃权。
- 没有替换源图；36 条来源和三类各 12 条保持不变。完整旧/新 report 见 `probe_revision_audit.json` 和 `candidates.json`。
