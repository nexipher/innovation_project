# 新版总体真伪口径 —— 36 条目标修订

新口径：模型只写总体 `verdict`、局部结论、定位和依据；不再写 `whole_image_generation`。控制器采纳总体 verdict 后，把同一个值填入该兼容字段。原始来源真值（拍摄/生成）单独保留。

| sample | class | 原始来源真值 | 新总体真值 | 旧模型（总体 / whole） | 新模型（总体 / 局部） | 控制器整图字段 | 修订摘要 |
|---|---|---|---|---|---|---|---|
| `autosplice__54029__1__q95` | strong_edited | Real | Fake | Fake / Uncertain | Fake / Tampered | Fake | 旧模型总体 Fake、whole_image_generation=Uncertain；新模型不再写整图字段，总体 Fake、局部 Tampered；控制器整图字段同步为 Fake。 |
| `autosplice__55310__1__q95` | strong_edited | Real | Fake | Fake / Real | Fake / Tampered | Fake | 旧模型总体 Fake、whole_image_generation=Real；新模型不再写整图字段，总体 Fake、局部 Tampered；控制器整图字段同步为 Fake。 |
| `autosplice__45749__1__q95` | strong_edited | Real | Fake | Fake / AI-generated | Fake / Tampered | Fake | 旧模型总体 Fake、whole_image_generation=AI-generated；新模型不再写整图字段，总体 Fake、局部 Tampered；控制器整图字段同步为 Fake。 |
| `autosplice__69868__0__q95` | strong_edited | Real | Fake | Fake / Uncertain | Fake / Tampered | Fake | 旧模型总体 Fake、whole_image_generation=Uncertain；新模型不再写整图字段，总体 Fake、局部 Tampered；控制器整图字段同步为 Fake。 |
| `autosplice__48251__0__q95` | strong_edited | Real | Fake | Fake / Uncertain | Fake / Tampered | Fake | 旧模型总体 Fake、whole_image_generation=Uncertain；新模型不再写整图字段，总体 Fake、局部 Tampered；控制器整图字段同步为 Fake。 |
| `autosplice__45914__2__q95` | strong_edited | Real | Fake | Fake / AI-generated | Fake / Tampered | Fake | 旧模型总体 Fake、whole_image_generation=AI-generated；新模型不再写整图字段，总体 Fake、局部 Tampered；控制器整图字段同步为 Fake。 |
| `autosplice__64223__2__q95` | strong_edited | Real | Fake | Fake / Uncertain | Fake / Tampered | Fake | 旧模型总体 Fake、whole_image_generation=Uncertain；新模型不再写整图字段，总体 Fake、局部 Tampered；控制器整图字段同步为 Fake。 |
| `autosplice__72548__1__q95` | strong_edited | Real | Fake | Fake / Uncertain | Fake / Tampered | Fake | 旧模型总体 Fake、whole_image_generation=Uncertain；新模型不再写整图字段，总体 Fake、局部 Tampered；控制器整图字段同步为 Fake。 |
| `autosplice__40745__1__q95` | strong_edited | Real | Fake | Fake / AI-generated | Fake / Tampered | Fake | 旧模型总体 Fake、whole_image_generation=AI-generated；新模型不再写整图字段，总体 Fake、局部 Tampered；控制器整图字段同步为 Fake。 |
| `autosplice__48152__0__q95` | strong_edited | Real | Fake | Fake / Real | Fake / Tampered | Fake | 旧模型总体 Fake、whole_image_generation=Real；新模型不再写整图字段，总体 Fake、局部 Tampered；控制器整图字段同步为 Fake。 |
| `autosplice__56646__0__q95` | strong_edited | Real | Fake | Fake / AI-generated | Fake / Tampered | Fake | 旧模型总体 Fake、whole_image_generation=AI-generated；新模型不再写整图字段，总体 Fake、局部 Tampered；控制器整图字段同步为 Fake。 |
| `autosplice__71090__1__q95` | strong_edited | Real | Fake | Fake / Uncertain | Fake / Tampered | Fake | 旧模型总体 Fake、whole_image_generation=Uncertain；新模型不再写整图字段，总体 Fake、局部 Tampered；控制器整图字段同步为 Fake。 |
| `autosplice__51186__authentic__q95` | counter_evidence | Real | Real | Real / Real | Real / Not tampered | Real | 旧模型总体 Real、whole_image_generation=Real；新模型不再写整图字段，总体 Real、局部 Not tampered；控制器整图字段同步为 Real。 |
| `autosplice__65547__authentic__q95` | counter_evidence | Real | Real | Uncertain / Real | Uncertain / Uncertain | Uncertain | 旧模型总体 Uncertain、whole_image_generation=Real；新模型不再写整图字段，总体 Uncertain、局部 Uncertain；控制器整图字段同步为 Uncertain。 |
| `autosplice__40323__authentic__q95` | counter_evidence | Real | Real | Real / Real | Real / Not tampered | Real | 旧模型总体 Real、whole_image_generation=Real；新模型不再写整图字段，总体 Real、局部 Not tampered；控制器整图字段同步为 Real。 |
| `autosplice__60480__authentic__q95` | counter_evidence | Real | Real | Real / Real | Real / Not tampered | Real | 旧模型总体 Real、whole_image_generation=Real；新模型不再写整图字段，总体 Real、局部 Not tampered；控制器整图字段同步为 Real。 |
| `autosplice__41158__authentic__q95` | counter_evidence | Real | Real | Uncertain / Uncertain | Uncertain / Not tampered | Uncertain | 旧模型总体 Uncertain、whole_image_generation=Uncertain；新模型不再写整图字段，总体 Uncertain、局部 Not tampered；控制器整图字段同步为 Uncertain。 |
| `autosplice__45713__authentic__q95` | counter_evidence | Real | Real | Real / Real | Real / Not tampered | Real | 旧模型总体 Real、whole_image_generation=Real；新模型不再写整图字段，总体 Real、局部 Not tampered；控制器整图字段同步为 Real。 |
| `autosplice__67006__authentic__q95` | counter_evidence | Real | Real | Uncertain / Uncertain | Uncertain / Not tampered | Uncertain | 旧模型总体 Uncertain、whole_image_generation=Uncertain；新模型不再写整图字段，总体 Uncertain、局部 Not tampered；控制器整图字段同步为 Uncertain。 |
| `genimage__Real__96d68646-b0a2-450e-ac0a-a5a1b58aa6c8__q95` | counter_evidence | Real | Real | Real / Real | Real / Not tampered | Real | 旧模型总体 Real、whole_image_generation=Real；新模型不再写整图字段，总体 Real、局部 Not tampered；控制器整图字段同步为 Real。 |
| `genimage__Real__b3cfabea-3cae-414b-a9e7-37f421542552__q95` | counter_evidence | Real | Real | Real / Real | Real / Not tampered | Real | 旧模型总体 Real、whole_image_generation=Real；新模型不再写整图字段，总体 Real、局部 Not tampered；控制器整图字段同步为 Real。 |
| `genimage__Real__e4ce4d06-00f7-456f-a17e-6049516d9668__q95` | counter_evidence | Real | Real | Real / Real | Real / Not tampered | Real | 旧模型总体 Real、whole_image_generation=Real；新模型不再写整图字段，总体 Real、局部 Not tampered；控制器整图字段同步为 Real。 |
| `autosplice__44608__authentic__q95` | counter_evidence | Real | Real | Real / Real | Real / Not tampered | Real | 旧模型总体 Real、whole_image_generation=Real；新模型不再写整图字段，总体 Real、局部 Not tampered；控制器整图字段同步为 Real。 |
| `autosplice__57332__authentic__q95` | counter_evidence | Real | Real | Real / Real | Real / Not tampered | Real | 旧模型总体 Real、whole_image_generation=Real；新模型不再写整图字段，总体 Real、局部 Not tampered；控制器整图字段同步为 Real。 |
| `autosplice__60430__1__q95` | ambiguous_evidence | Real | Fake | — / — | — / — | — | 目标为 PIM 调用，无整图裁决；未改。 |
| `autosplice__68120__2__q95` | ambiguous_evidence | Real | Fake | — / — | — / — | — | 目标为 PIM 调用，无整图裁决；未改。 |
| `autosplice__62150__1__q95` | ambiguous_evidence | Real | Fake | — / — | — / — | — | 目标为 PIM 调用，无整图裁决；未改。 |
| `autosplice__56257__2__q95` | ambiguous_evidence | Real | Fake | — / — | — / — | — | 目标为 PIM 调用，无整图裁决；未改。 |
| `autosplice__73185__1__q95` | ambiguous_evidence | Real | Fake | — / — | — / — | — | 目标为 PIM 调用，无整图裁决；未改。 |
| `autosplice__49342__0__q95` | ambiguous_evidence | Real | Fake | — / — | — / — | — | 目标为 PIM 调用，无整图裁决；未改。 |
| `autosplice__55749__0__q95` | ambiguous_evidence | Real | Fake | Fake / Uncertain | Fake / Tampered | Fake | 旧模型总体 Fake、whole_image_generation=Uncertain；新模型不再写整图字段，总体 Fake、局部 Tampered；控制器整图字段同步为 Fake。 |
| `autosplice__45722__1__q95` | ambiguous_evidence | Real | Fake | Fake / Uncertain | Fake / Tampered | Fake | 旧模型总体 Fake、whole_image_generation=Uncertain；新模型不再写整图字段，总体 Fake、局部 Tampered；控制器整图字段同步为 Fake。 |
| `autosplice__45883__1__q95` | ambiguous_evidence | Real | Fake | Uncertain / Uncertain | Uncertain / Uncertain | Uncertain | 旧模型总体 Uncertain、whole_image_generation=Uncertain；新模型不再写整图字段，总体 Uncertain、局部 Uncertain；控制器整图字段同步为 Uncertain。 |
| `autosplice__52769__authentic__q95` | ambiguous_evidence | Real | Real | Uncertain / Real | Uncertain / Uncertain | Uncertain | 旧模型总体 Uncertain、whole_image_generation=Real；新模型不再写整图字段，总体 Uncertain、局部 Uncertain；控制器整图字段同步为 Uncertain。 |
| `autosplice__70684__authentic__q95` | ambiguous_evidence | Real | Real | Uncertain / Real | Uncertain / Uncertain | Uncertain | 旧模型总体 Uncertain、whole_image_generation=Real；新模型不再写整图字段，总体 Uncertain、局部 Uncertain；控制器整图字段同步为 Uncertain。 |
| `autosplice__55107__0__q95` | ambiguous_evidence | Real | Fake | Uncertain / Uncertain | Uncertain / Uncertain | Uncertain | 旧模型总体 Uncertain、whole_image_generation=Uncertain；新模型不再写整图字段，总体 Uncertain、局部 Uncertain；控制器整图字段同步为 Uncertain。 |

## 重点 4 条

- `40745`、`45749`、`45914`、`56646`：模型目标均为总体 Fake、局部 Tampered、给出定位；PROBE 分数只作为总体 Fake 的证据，不再写成“整图 AI-generated”；控制器整图字段同步 Fake。原始来源真值仍为 Real（真实拍摄后局部编辑）。
- 其余 32 条同口径重写：局部 Tampered 全部总体 Fake；局部 Not/Uncertain 的总体保持 Real/Uncertain，并由控制器同步整图字段。

完整旧/新 report 见 `overall_truth_revision_audit.json`。目标答复见 `candidates.json` 和 `audit/`。
