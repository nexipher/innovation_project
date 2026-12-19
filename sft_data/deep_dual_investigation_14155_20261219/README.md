# §14.155 深判调查结束语义与空间证据引用一致性（A/B/C/D）

- 分支 `codex/deep-investigation-state`；D 沿用 §14.152/§14.154 配置，只改 §14.155 调查结束语义、空间证据引用一致性与 §14.154 验证/预算。
- 覆盖：A/B/C/D=60/60/60/60；D prompt mismatch=0。
- 完整对照见 `analysis/report.md`；原始 records/traces 见 `combined_60/`、`runs/representative/`、`runs/batch1/`、`runs/batch2/`。

| 指标 | A main | B 14.149 | C 14.152 | D 14.155 |
|---|---:|---:|---:|---:|
| 总体正确 | 53 | 48 | 50 | 48 |
| 局部正确 | 42 | 33 | 38 | 30 |
| both正确 | 40 | 31 | 35 | 30 |
| 真图FP | 2 | 3 | 3 | 2 |
| 未编辑局部FP | 3 | 6 | 8 | 6 |
| bbox IoU | 0.4578 | 0.4074 | 0.4776 | 0.4379 |
| pixel IoU | 0.4079 | 0.3554 | 0.4109 | 0.3699 |

- 首调 probe/trufor/pim（D）：{'probe': 40, 'trufor': 20, 'pim': 0, 'null': 0}；首裁前局部已测 D/C/B=28/26/41；LAST CHECK 返回样本 D/C=40/39；LC后补测次数 D/C=58/61。
- D 空间复核触发/修正/最终未解决=8/4/2；合理扩展样本=1。
- 弃权/稳定：总体/局部弃权 D/C=10/23 vs 6/12；validation_failed D/C=0/1；synthesis完成 D/C=60/59；端到端均值 D/C=227.0/178.6s。
- 结论：协议与空间引用有改善（validation失败0、synthesis60/60、空间修正4/未解决2），但完整60相对C总体/局部正确下降、弃权与成本上升、强证据采纳率下降；暂不适合作为下一阶段SFT唯一候选基线，详见七问回答。
- 详细七问回答、FP8逐图变化、成本、关键案例见 `analysis/report.md`。
