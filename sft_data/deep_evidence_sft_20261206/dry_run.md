# Deep evidence SFT dry-run

- candidates: 36
- passed: 36
- failed: 0
- max_length: 20000
- longest: autosplice__56646__0__q95 (15237 tokens)

| sample | class | target | tokens | supervised | evidence | images |
|---|---|---|---:|---:|---:|---:|
| `autosplice__54029__1__q95` | strong_edited | verdict | 12672 | 323 | 2 | 5 |
| `autosplice__55310__1__q95` | strong_edited | verdict | 12553 | 288 | 2 | 5 |
| `autosplice__45749__1__q95` | strong_edited | verdict | 12537 | 331 | 2 | 5 |
| `autosplice__69868__0__q95` | strong_edited | verdict | 12705 | 311 | 2 | 5 |
| `autosplice__48251__0__q95` | strong_edited | verdict | 12658 | 324 | 2 | 5 |
| `autosplice__45914__2__q95` | strong_edited | verdict | 12579 | 302 | 2 | 5 |
| `autosplice__64223__2__q95` | strong_edited | verdict | 12757 | 328 | 2 | 5 |
| `autosplice__72548__1__q95` | strong_edited | verdict | 12554 | 329 | 2 | 5 |
| `autosplice__40745__1__q95` | strong_edited | verdict | 15135 | 529 | 3 | 7 |
| `autosplice__48152__0__q95` | strong_edited | verdict | 12965 | 459 | 2 | 5 |
| `autosplice__56646__0__q95` | strong_edited | verdict | 15237 | 502 | 3 | 7 |
| `autosplice__71090__1__q95` | strong_edited | verdict | 12032 | 413 | 1 | 4 |
| `autosplice__51186__authentic__q95` | counter_evidence | verdict | 12617 | 304 | 2 | 5 |
| `autosplice__65547__authentic__q95` | counter_evidence | verdict | 12719 | 331 | 2 | 5 |
| `autosplice__40323__authentic__q95` | counter_evidence | verdict | 15086 | 402 | 3 | 7 |
| `autosplice__60480__authentic__q95` | counter_evidence | verdict | 13006 | 289 | 2 | 5 |
| `autosplice__41158__authentic__q95` | counter_evidence | verdict | 12925 | 363 | 2 | 5 |
| `autosplice__45713__authentic__q95` | counter_evidence | verdict | 14854 | 393 | 3 | 7 |
| `genimage__SD14__084_sdv4_00020__q95` | counter_evidence | verdict | 13244 | 340 | 2 | 5 |
| `genimage__Real__96d68646-b0a2-450e-ac0a-a5a1b58aa6c8__q95` | counter_evidence | verdict | 12592 | 217 | 2 | 5 |
| `genimage__Real__b3cfabea-3cae-414b-a9e7-37f421542552__q95` | counter_evidence | verdict | 12755 | 218 | 2 | 5 |
| `genimage__Real__e4ce4d06-00f7-456f-a17e-6049516d9668__q95` | counter_evidence | verdict | 13120 | 242 | 2 | 5 |
| `autosplice__44608__authentic__q95` | counter_evidence | verdict | 12949 | 278 | 2 | 5 |
| `autosplice__57332__authentic__q95` | counter_evidence | verdict | 12574 | 254 | 2 | 5 |
| `autosplice__60430__1__q95` | ambiguous_evidence | call_pim | 11686 | 175 | 1 | 4 |
| `autosplice__68120__2__q95` | ambiguous_evidence | call_pim | 11958 | 200 | 1 | 4 |
| `autosplice__62150__1__q95` | ambiguous_evidence | call_pim | 11729 | 199 | 1 | 4 |
| `autosplice__56257__2__q95` | ambiguous_evidence | call_pim | 12014 | 187 | 1 | 4 |
| `autosplice__73185__1__q95` | ambiguous_evidence | call_pim | 11941 | 174 | 1 | 4 |
| `autosplice__49342__0__q95` | ambiguous_evidence | call_pim | 12012 | 173 | 1 | 4 |
| `autosplice__55749__0__q95` | ambiguous_evidence | call_pim | 11678 | 170 | 1 | 4 |
| `autosplice__45722__1__q95` | ambiguous_evidence | call_pim | 11774 | 168 | 1 | 4 |
| `autosplice__45883__1__q95` | ambiguous_evidence | verdict | 15000 | 407 | 3 | 7 |
| `autosplice__52769__authentic__q95` | ambiguous_evidence | verdict | 12500 | 302 | 2 | 5 |
| `autosplice__70684__authentic__q95` | ambiguous_evidence | verdict | 12571 | 303 | 2 | 5 |
| `autosplice__55107__0__q95` | ambiguous_evidence | verdict | 14216 | 347 | 2 | 6 |

目标轮是最后一个 assistant turn；其 span 被计入 supervised tokens，证据 user turn 全部存在于输入，未发生截断。