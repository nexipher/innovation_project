#!/usr/bin/env bash
# Run one 50-image batch: experts, fast, autonomous deep, fixed deep.
set -euo pipefail

BATCH="${1:?usage: run_batch200.sh BATCH}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BASE="$ROOT/sft_data/five_dataset_200_20261208"
SAMPLES="$BASE/samples_200.json"
CACHE="$BASE/cache"
LOGS="$BASE/logs"
mkdir -p "$LOGS"

run_stage() {
  local name="$1"
  local out="$2"
  shift 2
  if [ -e "$out" ]; then
    echo "refusing to overwrite $out" >&2
    exit 1
  fi
  echo "START $name $(date '+%Y-%m-%d %H:%M:%S')" >> "$LOGS/batch${BATCH}.log"
  "$@" >> "$LOGS/batch${BATCH}.log" 2>&1
  echo "END $name $(date '+%Y-%m-%d %H:%M:%S')" >> "$LOGS/batch${BATCH}.log"
}

run_stage "experts" "$BASE/experts/batch${BATCH}" \
  env FORENSIC_ALLOW_GPU=1 python "$ROOT/scripts/run_experts200.py" \
  --samples "$SAMPLES" --out "$BASE/experts/batch${BATCH}" \
  --cache-dir "$CACHE" --batch "$BATCH"

run_stage "fast" "$BASE/batch${BATCH}/fast" \
  env FORENSIC_ALLOW_GPU=1 python "$ROOT/scripts/run_agent200.py" \
  --samples "$SAMPLES" --out "$BASE/batch${BATCH}/fast" \
  --cache-dir "$CACHE" --probe-cache "$BASE/experts/batch${BATCH}/probe_cache.json" \
  --batch "$BATCH" --mode fast --arm fast

run_stage "auto_deep" "$BASE/batch${BATCH}/auto_deep" \
  env FORENSIC_ALLOW_GPU=1 python "$ROOT/scripts/run_agent200.py" \
  --samples "$SAMPLES" --out "$BASE/batch${BATCH}/auto_deep" \
  --cache-dir "$CACHE" --probe-cache "$BASE/experts/batch${BATCH}/probe_cache.json" \
  --batch "$BATCH" --mode deep --arm auto_deep --last-check --candidate-exclusion on

run_stage "fixed_deep" "$BASE/batch${BATCH}/fixed_deep" \
  env FORENSIC_ALLOW_GPU=1 python "$ROOT/scripts/run_agent200.py" \
  --samples "$SAMPLES" --out "$BASE/batch${BATCH}/fixed_deep" \
  --cache-dir "$CACHE" --probe-cache "$BASE/experts/batch${BATCH}/probe_cache.json" \
  --batch "$BATCH" --mode deep --arm fixed_deep --fixed-calls probe,trufor,pim \
  --last-check --candidate-exclusion on
