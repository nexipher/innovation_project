# Deep evidence SFT dry-run

- candidates: 20
- passed: 20
- failed: 0
- max_length: 20000
- longest: mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95 (19733 tokens)

| sample | class | target | tokens | supervised | evidence | images |
|---|---|---|---:|---:|---:|---:|
| `autosplice__55310__1__q95` | low_probe_reliable_local | verdict | 14250 | 370 | 0 | 1 |
| `autosplice__48152__0__q95` | low_probe_reliable_local | verdict | 14372 | 511 | 0 | 1 |
| `autosplice__56646__0__q95` | coordinate_pim_primary | verdict | 18809 | 555 | 0 | 1 |
| `autosplice__71090__1__q95` | coordinate_fix | verdict | 13158 | 429 | 0 | 1 |
| `autosplice__55749__0__q95` | direct_close_after_coordinate_fix | verdict | 13480 | 405 | 0 | 1 |
| `autosplice__45722__1__q95` | direct_close_after_coordinate_fix | verdict | 13426 | 390 | 0 | 1 |
| `autosplice__60430__1__q95` | pim_call_for_reliability | verdict | 16505 | 473 | 0 | 1 |
| `autosplice__40745__1__q95` | watermark_content_contrast | verdict | 17914 | 620 | 0 | 1 |
| `autosplice__54029__1__q95` | watermark_content_contrast | verdict | 15014 | 384 | 0 | 1 |
| `mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95` | high_probe_unedited_generated | verdict | 19733 | 502 | 0 | 1 |
| `mnw__Fake__Google_Imagen4__8e423fb__q95` | high_probe_unedited_generated | verdict | 19369 | 491 | 0 | 1 |
| `mnw__Fake__Midjourney_v7__b8114c6__q95` | high_probe_unedited_generated | verdict | 19481 | 512 | 0 | 1 |
| `wm_mnw_imagen_brick__original` | watermark_non_content | verdict | 18590 | 489 | 0 | 1 |
| `wm_mnw_imagen_couple__original` | watermark_non_content | verdict | 18684 | 500 | 0 | 1 |
| `autosplice__45883__1__q95` | high_probe_edited_local_uncertain | verdict | 18583 | 497 | 0 | 1 |
| `autosplice__60480__authentic__q95` | real_low_probe_local_clean | verdict | 14490 | 343 | 0 | 1 |
| `autosplice__44608__authentic__q95` | real_low_probe_local_clean | verdict | 14464 | 338 | 0 | 1 |
| `autosplice__65547__authentic__q95` | uncertain_local_reliability | verdict | 14361 | 433 | 0 | 1 |
| `autosplice__52769__authentic__q95` | uncertain_local_reliability | verdict | 14229 | 376 | 0 | 1 |
| `autosplice__60430__1__q95__call_pim` | pim_call_for_reliability | call_pim | 12625 | 150 | 0 | 1 |

目标轮是最后一个 assistant turn；其 span 被计入 supervised tokens，证据 user turn 全部存在于输入，未发生截断。