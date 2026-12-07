# v2b 监督目标类型与标签分布

- 候选样本：19；目标切片：20
- 目标类型：verdict 19；call_pim 1
- 总体：Fake 15；Real 2；Uncertain 2
- 局部：Tampered 9；Not tampered 6；Uncertain 4
- 变更类型：new 9；rewrite 10；reuse 1

## 按类别

| 类别 | 数量 |
|---|---:|
| 高 PROBE 未编辑生成图 | 3 |
| 极低 PROBE + 可靠局部 | 2 |
| 单专家结案 / 坐标修正 | 2 |
| 同区补测 / 可靠性 | 2 |
| 水印 vs 内容编辑 | 2 |
| 水印非内容结构 | 2 |
| 低 PROBE 局部干净 → Real | 2 |
| 局部高响应 / 可靠性疑点 → Uncertain | 2 |
| 坐标修正 / PIM 主定位 | 1 |
| 坐标修正 | 1 |
| 高 PROBE 编辑图 / 局部 Uncertain | 1 |

## 逐条

| target_id | action | change | overall | local |
|---|---|---|---|---|
| `autosplice__55310__1__q95` | verdict | rewrite | Fake | Tampered |
| `autosplice__48152__0__q95` | verdict | rewrite | Fake | Tampered |
| `autosplice__56646__0__q95` | verdict | rewrite | Fake | Tampered |
| `autosplice__71090__1__q95` | verdict | rewrite | Fake | Tampered |
| `autosplice__55749__0__q95` | verdict | rewrite | Fake | Tampered |
| `autosplice__45722__1__q95` | verdict | rewrite | Fake | Tampered |
| `autosplice__60430__1__q95` | verdict | rewrite | Fake | Tampered |
| `autosplice__40745__1__q95` | verdict | rewrite | Fake | Tampered |
| `autosplice__54029__1__q95` | verdict | reuse | Fake | Tampered |
| `mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95` | verdict | new | Fake | Not tampered |
| `mnw__Fake__Google_Imagen4__8e423fb__q95` | verdict | new | Fake | Not tampered |
| `mnw__Fake__Midjourney_v7__b8114c6__q95` | verdict | new | Fake | Uncertain |
| `wm_mnw_imagen_brick__original` | verdict | new | Fake | Not tampered |
| `wm_mnw_imagen_couple__original` | verdict | new | Fake | Not tampered |
| `autosplice__45883__1__q95` | verdict | rewrite | Fake | Uncertain |
| `autosplice__60480__authentic__q95` | verdict | new | Real | Not tampered |
| `autosplice__44608__authentic__q95` | verdict | new | Real | Not tampered |
| `autosplice__65547__authentic__q95` | verdict | new | Uncertain | Uncertain |
| `autosplice__52769__authentic__q95` | verdict | new | Uncertain | Uncertain |
| `autosplice__60430__1__q95__call_pim` | call_pim | rewrite | — | — |
