# §14.120 §14.115 C full-60 evaluation

§14.115 C Instruct deep configuration on the original §14.113.4 60-image
development list (`/tmp/samples_60_abs.json`): 24 Real / 36 Fake,
18 edited / 42 unedited. Model `Qwen3-VL-8B-Instruct@0c351dd0`, C prompt
(hash `b261f28f526fad42`), C controller, probe/trufor/pim, baseline60 cache,
greedy 1024 tokens, FIRST LOOK off, LAST CHECK/candidate_exclusion on,
`FORENSIC_VISIBLE_ARTIFACT_PATHS=full`.

Result: overall 47/60 (A 48), abstain 10 (7), real FP 1 (3), Fake 29 (30),
local Tampered 9/18 (10), local FP 0/42 (4), IoU 0.3912 (0.4719), calls
106 (132), elapsed 3788.3 s (8037.9), PIM first 2 / review 0 (A 0/13),
local-T/overall-non-Fake 3 (1). The 16 representative subset improved
15 vs 13, but the other 44 fell 32 vs 35. See `analysis/report.md`,
`per_image.md`, `edited_cases.md`, `pim_first.md`, `conflicts.md`.
Not locked as a baseline without fixing the three final label conflicts.
