# 8-image autonomous deep smoke

- model: Qwen3-VL-8B-Instruct @ 0c351dd0, base, deep, FIRST LOOK off, LAST CHECK on
- samples: 8

| sample | source truth | overall truth | pred overall | whole field | local | calls | mask IoU | localized | coverage reviews | LAST CHECK feedback | dup calls skipped |
|---|---|---|---|---|---|---|---:|---|---:|---:|---:|
| `autosplice__44747__edited` | Real | Fake | Uncertain | Uncertain | Uncertain | probe→trufor | 0.0 | False | 1 | 1 | 0 |
| `autosplice__63067__edited` | Real | Fake | Fake | Fake | Not tampered | probe→trufor→pim | 0.0 | False | 1 | 2 | 1 |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | Real | Fake | Fake | Fake | Tampered | trufor | 0.769288 | True | 0 | 0 | 0 |
| `eb_gen_016_letter_style_real__original` | AI-generated | Fake | Real | Real | Not tampered | probe→trufor→pim | — | False | 1 | 2 | 0 |
| `eb_gen_016_letter_style_real__edited` | AI-generated | Fake | Fake | Fake | Tampered | probe→trufor | 0.149283 | True | 1 | 1 | 0 |
| `autosplice__61270__authentic` | Real | Real | Uncertain | Uncertain | Not tampered | probe→trufor→pim | — | False | 1 | 2 | 0 |
| `mnw__Real__DIV2K_valid_HR__0808__q95` | Real | Real | Real | Real | Not tampered | probe→trufor→pim | — | False | 1 | 2 | 0 |
| `genimage__Midjourney__303_midjourney_198__q95` | AI-generated | Fake | Fake | Fake | Not tampered | probe→trufor→pim | — | False | 1 | 2 | 1 |

## Metrics

- overall accuracy: 5/8 = 0.625
- local detection: 2/4
- unedited local FP: 0/4
- main IoU (all edited with localization truth): 0.22964275 (n=4)
- localized-only IoU: 0.4592855 (n=2)
- whole field sync all: True
- format failures: 0; protocol violations: 0
- skipped duplicate calls: 2
- budget exhausted: ['autosplice__63067__edited', 'genimage__Midjourney__303_midjourney_198__q95']
- conflicts (local Tampered, overall != Fake): none
- conflicts routed to coverage_review: none
- duplicate feedback text: none
