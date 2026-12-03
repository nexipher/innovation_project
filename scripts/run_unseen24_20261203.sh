#!/usr/bin/env bash
# main a36f24b8 vs fixed branch (e57af01) on the frozen unseen-24 set.
set -euo pipefail
BR=/root/autodl-tmp/innovation_project_candidate_ab
MAIN=/root/autodl-tmp/innovation_project
BASE=$BR/sft_data/unseen24_20261203
SAMPLES=$BASE/samples.json
CACHE=$MAIN/sft_data/deep_eval24_20261202/cache

date '+[%Y-%m-%d %H:%M:%S %Z] start main a36f24b8'
cd "$MAIN"
FORENSIC_ALLOW_GPU=1 FORENSIC_EVIDENCE_PRESENTATION=aligned_pim \
  python scripts/run_deep_eval7.py \
    --samples "$SAMPLES" \
    --out "$MAIN/sft_data/unseen24_20261203/main" \
    --arm main_a36f24b8 \
    --cache-dir "$CACHE" \
    --last-check 2>&1 | tee "$BASE/main.log"
rm -rf "$BASE/main"
cp -a "$MAIN/sft_data/unseen24_20261203/main" "$BASE/main"

date '+[%Y-%m-%d %H:%M:%S %Z] start branch e57af01'
cd "$BR"
FORENSIC_ALLOW_GPU=1 FORENSIC_EVIDENCE_PRESENTATION=aligned_pim \
  python scripts/run_deep_eval7.py \
    --samples "$SAMPLES" \
    --out "$BASE/branch" \
    --arm branch_e57af01 \
    --cache-dir "$CACHE" \
    --last-check \
    --candidate-exclusion on 2>&1 | tee "$BASE/branch.log"

date '+[%Y-%m-%d %H:%M:%S %Z] done'
