# Deep evidence SFT dry-run

- candidates: 20
- passed: 20
- failed: 0
- max_length: 28000
- longest: mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95 (26163 tokens)

| sample | class | target | tokens | target tokens | evidence turns | evidence images | loaded images |
|---|---|---|---:|---:|---:|---:|---:|
| `autosplice__55310__1__q95` | low_probe_reliable_local | verdict | 14487 | 370 | 2 | 3 | 4 |
| `autosplice__48152__0__q95` | low_probe_reliable_local | verdict | 14594 | 511 | 2 | 3 | 4 |
| `autosplice__56646__0__q95` | coordinate_pim_primary | verdict | 19760 | 555 | 3 | 5 | 6 |
| `autosplice__71090__1__q95` | coordinate_fix | verdict | 13596 | 429 | 1 | 3 | 4 |
| `autosplice__55749__0__q95` | direct_close_after_coordinate_fix | verdict | 13846 | 405 | 1 | 3 | 4 |
| `autosplice__45722__1__q95` | direct_close_after_coordinate_fix | verdict | 13666 | 390 | 1 | 3 | 4 |
| `autosplice__60430__1__q95` | pim_call_for_reliability | verdict | 17204 | 473 | 2 | 5 | 6 |
| `autosplice__40745__1__q95` | watermark_content_contrast | verdict | 18476 | 620 | 3 | 5 | 6 |
| `autosplice__54029__1__q95` | watermark_content_contrast | verdict | 15350 | 384 | 2 | 3 | 4 |
| `mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95` | high_probe_unedited_generated | verdict | 26163 | 502 | 3 | 5 | 6 |
| `mnw__Fake__Google_Imagen4__8e423fb__q95` | high_probe_unedited_generated | verdict | 22691 | 491 | 3 | 5 | 6 |
| `mnw__Fake__Midjourney_v7__b8114c6__q95` | high_probe_unedited_generated | verdict | 22328 | 512 | 3 | 5 | 6 |
| `wm_mnw_imagen_brick__original` | watermark_non_content | verdict | 18960 | 489 | 3 | 5 | 6 |
| `wm_mnw_imagen_couple__original` | watermark_non_content | verdict | 19054 | 500 | 3 | 5 | 6 |
| `autosplice__45883__1__q95` | high_probe_edited_local_uncertain | verdict | 19147 | 497 | 3 | 5 | 6 |
| `autosplice__60480__authentic__q95` | real_low_probe_local_clean | verdict | 14712 | 343 | 2 | 3 | 4 |
| `autosplice__44608__authentic__q95` | real_low_probe_local_clean | verdict | 14668 | 338 | 2 | 3 | 4 |
| `autosplice__65547__authentic__q95` | uncertain_local_reliability | verdict | 14682 | 433 | 2 | 3 | 4 |
| `autosplice__52769__authentic__q95` | uncertain_local_reliability | verdict | 14445 | 376 | 2 | 3 | 4 |
| `autosplice__60430__1__q95__call_pim` | pim_call_for_reliability | call_pim | 13060 | 150 | 1 | 3 | 4 |

目标轮是最后一个 assistant turn；其 span 被计入 supervised tokens，证据 user turn 全部存在于输入，未发生截断。