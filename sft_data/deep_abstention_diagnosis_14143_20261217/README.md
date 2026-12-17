# §14.143 Deep-abstention diagnosis (33 matched samples)

- `diagnosis_report.md` — dedicated diagnosis report
- `per_image_comparison.md` — 33-image comparison table with key MLLM outputs and controller feedback originals
- `per_image_comparison.csv` — compact 33-row matrix
- `per_image_comparison.json` — full per-image outputs/feedback/audit payload
- `summary.json` — machine-readable counts and provenance

Offline only: no runtime change and no new inference. Reproduce with `python scripts/analyze_deep_abstention_14143.py`; raw traces are read from the worktree of branch `codex/base200-full-comparison` commit `4a99d8f4` (see DATA_SOURCES.md).
