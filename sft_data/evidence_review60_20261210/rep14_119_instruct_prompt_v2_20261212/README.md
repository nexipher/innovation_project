# §14.119 final R (Instruct local-evidence prompt rewrite)

Final 16-image comparison arm. System-prompt hash `326f909a4657778b`
(16,113 chars); prompt used from code commit `9d559f6c`. Evidence delivery
used `FORENSIC_VISIBLE_ARTIFACT_PATHS=full` to match §14.115 C.

Result: overall 14/16 (C 15), Fake 11/12 (C 12), local Tampered 2/8 (C 3),
IoU 0.1291 (C 0.2085), PIM 0 (C 1), elapsed 1127.0 s (C 992.4). The rewrite
also produced a local-T + overall-U contradiction on Columbia 19 and skipped
local measurement on 44747/024e/026e. Not adopted; code reverted to C.
See `analysis/c_vs_r.md`, `analysis/report.md`, `analysis/prompt_diff.md`,
`analysis/cases.txt`, and `plan.md` §14.119.
