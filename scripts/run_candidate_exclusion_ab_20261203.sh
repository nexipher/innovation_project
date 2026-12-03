#!/usr/bin/env bash
# A/B: candidate_exclusion off vs on, same 5-image set and shared expert cache.
set -euo pipefail
cd "$(dirname "$0")/.."

BASE=sft_data/candidate_exclusion_ab_20261203
CACHE=/root/autodl-tmp/innovation_project/sft_data/deep_eval24_20261202/cache

date '+[%Y-%m-%d %H:%M:%S %Z] start A (candidate_exclusion=off)'
FORENSIC_ALLOW_GPU=1 FORENSIC_EVIDENCE_PRESENTATION=aligned_pim \
  python scripts/run_deep_eval7.py \
    --samples "$BASE/samples.json" \
    --out "$BASE/A_off" \
    --arm A_candidate_exclusion_off \
    --cache-dir "$CACHE" \
    --last-check \
    --candidate-exclusion off 2>&1 | tee "$BASE/A_off.log"

date '+[%Y-%m-%d %H:%M:%S %Z] start B (candidate_exclusion=on)'
FORENSIC_ALLOW_GPU=1 FORENSIC_EVIDENCE_PRESENTATION=aligned_pim \
  python scripts/run_deep_eval7.py \
    --samples "$BASE/samples.json" \
    --out "$BASE/B_on" \
    --arm B_candidate_exclusion_on \
    --cache-dir "$CACHE" \
    --last-check \
    --candidate-exclusion on 2>&1 | tee "$BASE/B_on.log"

date '+[%Y-%m-%d %H:%M:%S %Z] done'
