# v2c 训练切片图像挂载与 dry-run

- slices: 20
- dry-run passed: 20/20
- max_length: 28000
- longest: mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95 (26163 tokens, verdict)

| target_id | action | evidence turns | evidence images | loaded images | tokens | target tokens | in loss |
|---|---|---:|---:|---:|---:|---:|---|
| `autosplice__55310__1__q95` | verdict | 2 | 3 | 4 | 14487 | 370 | True |
| `autosplice__48152__0__q95` | verdict | 2 | 3 | 4 | 14594 | 511 | True |
| `autosplice__56646__0__q95` | verdict | 3 | 5 | 6 | 19760 | 555 | True |
| `autosplice__71090__1__q95` | verdict | 1 | 3 | 4 | 13596 | 429 | True |
| `autosplice__55749__0__q95` | verdict | 1 | 3 | 4 | 13846 | 405 | True |
| `autosplice__45722__1__q95` | verdict | 1 | 3 | 4 | 13666 | 390 | True |
| `autosplice__60430__1__q95` | verdict | 2 | 5 | 6 | 17204 | 473 | True |
| `autosplice__40745__1__q95` | verdict | 3 | 5 | 6 | 18476 | 620 | True |
| `autosplice__54029__1__q95` | verdict | 2 | 3 | 4 | 15350 | 384 | True |
| `mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95` | verdict | 3 | 5 | 6 | 26163 | 502 | True |
| `mnw__Fake__Google_Imagen4__8e423fb__q95` | verdict | 3 | 5 | 6 | 22691 | 491 | True |
| `mnw__Fake__Midjourney_v7__b8114c6__q95` | verdict | 3 | 5 | 6 | 22328 | 512 | True |
| `wm_mnw_imagen_brick__original` | verdict | 3 | 5 | 6 | 18960 | 489 | True |
| `wm_mnw_imagen_couple__original` | verdict | 3 | 5 | 6 | 19054 | 500 | True |
| `autosplice__45883__1__q95` | verdict | 3 | 5 | 6 | 19147 | 497 | True |
| `autosplice__60480__authentic__q95` | verdict | 2 | 3 | 4 | 14712 | 343 | True |
| `autosplice__44608__authentic__q95` | verdict | 2 | 3 | 4 | 14668 | 338 | True |
| `autosplice__65547__authentic__q95` | verdict | 2 | 3 | 4 | 14682 | 433 | True |
| `autosplice__52769__authentic__q95` | verdict | 2 | 3 | 4 | 14445 | 376 | True |
| `autosplice__60430__1__q95__call_pim` | call_pim | 1 | 3 | 4 | 13060 | 150 | True |

20k 复跑：17/20 通过；3 张 MNW 生成图超过 20,000 tokens（26,163 / 22,691 / 22,328）。处理方式：保留完整证据和目标轮，训练 max_length 采用 28,000；28k 复跑 20/20，未截断。
