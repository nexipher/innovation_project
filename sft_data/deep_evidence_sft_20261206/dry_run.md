# Deep evidence SFT dry-run

- candidates: 36
- passed: 36
- failed: 0
- max_length: 20000
- longest: autosplice__56646__0__q95 (14314 tokens)

| sample | class | target | tokens | supervised | evidence | images |
|---|---|---|---:|---:|---:|---:|
| `autosplice__54029__1__q95` | strong_edited | verdict | 11749 | 323 | 2 | 5 |
| `autosplice__55310__1__q95` | strong_edited | verdict | 11630 | 288 | 2 | 5 |
| `autosplice__45749__1__q95` | strong_edited | verdict | 11614 | 331 | 2 | 5 |
| `autosplice__69868__0__q95` | strong_edited | verdict | 11782 | 311 | 2 | 5 |
| `autosplice__48251__0__q95` | strong_edited | verdict | 11735 | 324 | 2 | 5 |
| `autosplice__45914__2__q95` | strong_edited | verdict | 11656 | 302 | 2 | 5 |
| `autosplice__64223__2__q95` | strong_edited | verdict | 11834 | 328 | 2 | 5 |
| `autosplice__72548__1__q95` | strong_edited | verdict | 11631 | 329 | 2 | 5 |
| `autosplice__40745__1__q95` | strong_edited | verdict | 14212 | 529 | 3 | 7 |
| `autosplice__48152__0__q95` | strong_edited | verdict | 12042 | 459 | 2 | 5 |
| `autosplice__56646__0__q95` | strong_edited | verdict | 14314 | 502 | 3 | 7 |
| `autosplice__71090__1__q95` | strong_edited | verdict | 11109 | 413 | 1 | 4 |
| `autosplice__51186__authentic__q95` | counter_evidence | verdict | 11694 | 304 | 2 | 5 |
| `autosplice__65547__authentic__q95` | counter_evidence | verdict | 11796 | 331 | 2 | 5 |
| `autosplice__40323__authentic__q95` | counter_evidence | verdict | 14163 | 402 | 3 | 7 |
| `autosplice__60480__authentic__q95` | counter_evidence | verdict | 12083 | 289 | 2 | 5 |
| `autosplice__41158__authentic__q95` | counter_evidence | verdict | 12002 | 363 | 2 | 5 |
| `autosplice__45713__authentic__q95` | counter_evidence | verdict | 13931 | 393 | 3 | 7 |
| `autosplice__67006__authentic__q95` | counter_evidence | verdict | 11635 | 340 | 2 | 5 |
| `genimage__Real__96d68646-b0a2-450e-ac0a-a5a1b58aa6c8__q95` | counter_evidence | verdict | 11669 | 217 | 2 | 5 |
| `genimage__Real__b3cfabea-3cae-414b-a9e7-37f421542552__q95` | counter_evidence | verdict | 11832 | 218 | 2 | 5 |
| `genimage__Real__e4ce4d06-00f7-456f-a17e-6049516d9668__q95` | counter_evidence | verdict | 12197 | 242 | 2 | 5 |
| `autosplice__44608__authentic__q95` | counter_evidence | verdict | 12026 | 278 | 2 | 5 |
| `autosplice__57332__authentic__q95` | counter_evidence | verdict | 11651 | 254 | 2 | 5 |
| `autosplice__60430__1__q95` | ambiguous_evidence | call_pim | 10763 | 175 | 1 | 4 |
| `autosplice__68120__2__q95` | ambiguous_evidence | call_pim | 11035 | 200 | 1 | 4 |
| `autosplice__62150__1__q95` | ambiguous_evidence | call_pim | 10806 | 199 | 1 | 4 |
| `autosplice__56257__2__q95` | ambiguous_evidence | call_pim | 11091 | 187 | 1 | 4 |
| `autosplice__73185__1__q95` | ambiguous_evidence | call_pim | 11018 | 174 | 1 | 4 |
| `autosplice__49342__0__q95` | ambiguous_evidence | call_pim | 11089 | 173 | 1 | 4 |
| `autosplice__55749__0__q95` | ambiguous_evidence | verdict | 11011 | 426 | 1 | 4 |
| `autosplice__45722__1__q95` | ambiguous_evidence | verdict | 11065 | 382 | 1 | 4 |
| `autosplice__45883__1__q95` | ambiguous_evidence | verdict | 14077 | 407 | 3 | 7 |
| `autosplice__52769__authentic__q95` | ambiguous_evidence | verdict | 11577 | 302 | 2 | 5 |
| `autosplice__70684__authentic__q95` | ambiguous_evidence | verdict | 11648 | 303 | 2 | 5 |
| `autosplice__55107__0__q95` | ambiguous_evidence | verdict | 13293 | 347 | 2 | 6 |

目标轮是最后一个 assistant turn；其 span 被计入 supervised tokens，证据 user turn 全部存在于输入，未发生截断。