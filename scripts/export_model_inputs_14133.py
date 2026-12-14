#!/usr/bin/env python3
"""Export the actual model-call inputs/outputs from §14.133 traces."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--run-dir', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for batch in ('batch1', 'batch2'):
        records_path = args.run_dir / batch / 'records.json'
        if not records_path.exists():
            continue
        records = json.loads(records_path.read_text(encoding='utf-8'))
        out_path = args.out / f'{batch}_model_inputs.jsonl'
        count = 0
        with out_path.open('w', encoding='utf-8') as fh:
            for record in records:
                trace_path = record.get('trace_path')
                if not trace_path:
                    continue
                tp = Path(trace_path)
                if not tp.is_absolute():
                    tp = Path(__file__).resolve().parents[1] / tp
                trace = json.loads(tp.read_text(encoding='utf-8'))
                for idx, call in enumerate(
                        (trace.get('metadata') or {}).get('model_calls') or []):
                    entry = {
                        'sample_id': record['sample_id'],
                        'batch': batch,
                        'call_index': idx,
                        'turn': call.get('turn'),
                        'attempt': call.get('attempt'),
                        'protocol_mode': call.get('protocol_mode'),
                        'prompt_sha256': call.get('prompt_sha256'),
                        'prompt_text': call.get('prompt_text'),
                        'raw_output': call.get('raw_output'),
                        'valid': call.get('valid'),
                        'format_error': call.get('format_error'),
                        'images_attached': call.get('images_attached'),
                        'input_stats': call.get('input_stats'),
                        'generation_stats': call.get('generation_stats'),
                        'trace_path': record.get('trace_path'),
                    }
                    fh.write(json.dumps(entry, ensure_ascii=False) + '\n')
                    count += 1
        print(f'{batch}: {count} model calls -> {out_path}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
