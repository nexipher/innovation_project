#!/usr/bin/env bash
# Locked 24-image, three-arm Base deep evaluation (A default, B enhanced, C fixed).
set -euo pipefail
cd /root/autodl-tmp/innovation_project
BASE=sft_data/deep_eval24_20261202
SAMPLES="$BASE/samples.json"
CACHE="$BASE/cache"
date '+[%Y-%m-%d %H:%M:%S %Z] start A'
FORENSIC_ALLOW_GPU=1 python scripts/run_deep_eval7.py \
  --samples "$SAMPLES" --out "$BASE/A" --arm A_default \
  --cache-dir "$CACHE" 2>&1 | tee "$BASE/A.log"
date '+[%Y-%m-%d %H:%M:%S %Z] start B'
FORENSIC_ALLOW_GPU=1 FORENSIC_EVIDENCE_PRESENTATION=aligned_pim \
  python scripts/run_deep_eval7.py \
  --samples "$SAMPLES" --out "$BASE/B" --arm B_enhanced \
  --cache-dir "$CACHE" --last-check 2>&1 | tee "$BASE/B.log"
date '+[%Y-%m-%d %H:%M:%S %Z] start C'
FORENSIC_ALLOW_GPU=1 FORENSIC_EVIDENCE_PRESENTATION=aligned_pim \
  python scripts/run_deep_eval7.py \
  --samples "$SAMPLES" --out "$BASE/C" --arm C_fixed \
  --cache-dir "$CACHE" --last-check \
  --fixed-calls probe,trufor,pim 2>&1 | tee "$BASE/C.log"
date '+[%Y-%m-%d %H:%M:%S %Z] done'
