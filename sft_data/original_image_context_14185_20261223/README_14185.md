# §14.185 original image / initial task context experiment (2026-12-23)

Branch: `codex/fix-original-image-context` (not merged into main)
Code/test commit: `546b18d2`
Full report: `REPORT_14185.md`

## Quick status

- P-01/P-14 engineering fix submitted in `546b18d2`.
- Engineering validation: `test_results_14185_summary.txt` / `test_results_14185_full_pytest.txt`
  (2108 passed, 6 skipped, 2 warnings in 80.57s); historical replay in
  `analysis/historical_message_comparison_14185.json`.
- A0_16 (main `7a353523`, detached worktree `/root/autodl-tmp/innovation_project_a0_14185`)
  and A1_16 (`546b18d2`) completed: 16/16 records, 0 failures each.
- Input/integrity validation: `analysis/validation_integrity_A1_16.json` and
  `analysis/validation_prompt_render_A1_16.json` — 0 violations (72/72 calls,
  16 traces, 153 expert attachments).
- **Stopped after 16-image gate**: overall accuracy equal (13/16 vs 13/16), but
  local accuracy/TP/recall/F1/IoU degraded (local correct 7/16 -> 6/16, TP 4 -> 2,
  recall 0.50 -> 0.25, F1 0.571 -> 0.333) and new Real->Fake/Tampered FP on 0824.
  Per user gate, remaining44/full60 were **not run** and main was not merged.

## Directory layout

- `manifests/`: frozen JPEG-q95 16/60/remaining44/remaining44_abs manifests + meta
  (sha256 verified; copied from §14.181 experiment).
- `A0_16/`, `A1_16/`:
  - `records.jsonl` (completion order), `records.json` (manifest order; keyed content identical)
  - `traces/*.json` (16 per arm; A1 trace `conversations` from controller and
    `metadata.model_calls` equal to records)
  - `run_meta.json`, `run.log`, `vllm_server.log`, `server_metrics_before.txt`,
    `perf_calls.jsonl`, `failures.jsonl` (empty)
  - evidence PNG artifacts are not copied into this directory: A0 under
    `/root/autodl-tmp/innovation_project_a0_14185/traces/evidence/`, A1 under
    `/root/autodl-tmp/innovation_project/traces/evidence/` (A0 122 files/81.38MB;
    A1 126 files/83.12MB; difference is one extra PIM package, not original copies)
- `analysis/`:
  - `summary_16.json`, `per_image_16.csv`, `per_image_16.json`,
    `turn_input_stats_16.csv`, `turn_input_stats_16.json`
  - `paired_A0_to_A1_16.json`, `paired_changed_16.json`,
    `paired_quality_changed_16.json`, `cases_16.json`
  - `validation_integrity_A1_16.json`, `validation_prompt_render_A1_16.json`,
    `historical_message_comparison_14185.json`, `config_14185.json`
- `REPORT_14185.md`: setup, implementation, 16 results, case/input comparison,
  cost, gate decision, 8-question answers.

## Reproduce offline analysis (CPU only)

```bash
python scripts/analyze_original_image_context_14185.py \
  --exp sft_data/original_image_context_14185_20261223
```

The analyzer skips phase `60` when remaining44 is absent (no bogus 60 summary).
A0/A1 `run_meta.json` show identical configuration except port and git commit;
A1 `env_before.git_commit=546b18d277c2bb7391e017c87f36a525c30d55ba`,
A0 `env_before.git_commit=7a353523173334f8d6a9fc28de59469dc3add750`.
