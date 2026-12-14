#!/usr/bin/env python3
"""Audit §14.129 model-visible evidence paths for leakage."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path('/root/autodl-tmp/innovation_project')
ANON_RE = re.compile(r'^evidence/E-[0-9a-f]{6,}/[a-z0-9_]+\.png$')
SESSION_RE = re.compile(r'session_\d{8}_\d{6}')
FORBIDDEN = (
    'autosplice', 'columbia', 'editbench', 'genimage', 'mnw',
    'midjourney', 'wukong', 'glide', 'firefly', 'seedream', 'imagen',
    'div2k', 'sd15', 'sd14', 'adm', 'authentic', 'spliced',
    'edited', 'dataset/', '.jpg', 'traces/evidence',
)


def iter_evidence_json(trace):
    for turn in trace.get('conversations') or []:
        value = (turn.get('value') or '').strip()
        if not value.startswith('{'):
            continue
        try:
            token = json.loads(value)
        except Exception:
            continue
        if 'evidence_id' in token or 'visual_artifacts' in token:
            yield token


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', type=Path, action='append', required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    report = {'schema': 'deep_base_14129_path_audit/1', 'runs': {}}
    for run in args.run:
        records = json.loads((run / 'records.json').read_text(encoding='utf-8'))
        hits = []
        evidence_count = 0
        path_count = 0
        anon_count = 0
        mapping_count = 0
        for record in records:
            trace = json.loads(Path(record['trace_path']).read_text(
                encoding='utf-8'))
            sid = record['sample_id']
            sample = record.get('source_id') or sid
            for token in iter_evidence_json(trace):
                evidence_count += 1
                paths = token.get('visual_artifacts') or []
                path_count += len(paths)
                for path in paths:
                    if ANON_RE.match(str(path)):
                        anon_count += 1
                    else:
                        hits.append({'sample_id': sid, 'kind': 'non_anonymous',
                                     'value': str(path)})
                    low = str(path).lower()
                    for word in FORBIDDEN:
                        if word in low:
                            hits.append({'sample_id': sid,
                                         'kind': 'forbidden_in_visible_path',
                                         'word': word, 'value': str(path)})
                    if sample.lower() in low or sid.lower() in low:
                        hits.append({'sample_id': sid,
                                     'kind': 'sample_name_in_visible_path',
                                     'value': str(path)})
            for token in trace.get('evidence_chain') or []:
                mapping = token.get('artifact_display_map') or []
                if mapping:
                    mapping_count += 1
                for item in mapping:
                    visible = item.get('visible') if isinstance(item, dict) else None
                    if visible and not ANON_RE.match(str(visible)):
                        hits.append({'sample_id': sid,
                                     'kind': 'non_anonymous_mapping',
                                     'value': str(visible)})
            for call in (trace.get('metadata') or {}).get('model_calls') or []:
                prompt = call.get('prompt_text') or ''
                low = prompt.lower()
                for marker in (sid, sample, 'traces/evidence/', 'session_2026',
                               '.jpg', 'dataset/'):
                    if marker and str(marker).lower() in low:
                        pos = low.find(str(marker).lower())
                        hits.append({
                            'sample_id': sid,
                            'kind': 'sample_or_path_in_prompt',
                            'marker': str(marker),
                            'snippet': prompt[max(0, pos - 80):pos + 160],
                        })
                for marker in ('traces/evidence/', 'session_2026', '.jpg',
                               'dataset/'):
                    if marker in low:
                        # Locate the first snippet for the report.
                        pos = low.find(marker)
                        hits.append({
                            'sample_id': sid,
                            'kind': 'prompt_path_marker',
                            'marker': marker,
                            'snippet': prompt[max(0, pos - 80):pos + 160],
                        })
                # Sample/dataset names are checked on the evidence JSON only;
                # model prose may legitimately use words like "original".
        report['runs'][str(run)] = {
            'n_samples': len(records),
            'evidence_tokens': evidence_count,
            'anonymous_paths': anon_count,
            'mappings': mapping_count,
            'hits': hits,
            'path_count': path_count,
            'ok': not hits and anon_count == path_count,
        }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n',
                        encoding='utf-8')
    print(json.dumps({
        run: {'samples': v['n_samples'], 'evidence': v['evidence_tokens'],
              'paths': v['path_count'],
              'anonymous': v['anonymous_paths'], 'hits': len(v['hits']),
              'ok': v['ok']}
        for run, v in report['runs'].items()}, ensure_ascii=False, indent=2))
    return 0 if all(v['ok'] for v in report['runs'].values()) else 1


if __name__ == '__main__':
    raise SystemExit(main())
