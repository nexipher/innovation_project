#!/usr/bin/env python3
"""Prepare the §14.128 13-image diagnosis set and historical path prefixes."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path('/root/autodl-tmp/innovation_project')
OUT = ROOT / 'sft_data/deep_base_14128_20261212'
A_COMMIT = '77a48d68'
A_RECORDS = ('sft_data/evidence_review60_20261210/'
             'full60_v8_20261210/records.json')


def git_show(path: str) -> bytes:
    return subprocess.check_output(['git', 'show', f'{A_COMMIT}:{path}'],
                                   cwd=ROOT)


def truth_local(mask_path):
    return 'Tampered' if mask_path else 'Not tampered'


def first_local_prefix(trace: dict) -> str:
    for turn in trace.get('conversations') or []:
        value = (turn.get('value') or '').strip()
        if not value.startswith('{'):
            continue
        try:
            token = json.loads(value)
        except Exception:
            continue
        if token.get('capability') != 'local_manipulation':
            continue
        artifacts = token.get('visual_artifacts') or []
        if artifacts:
            return str(Path(artifacts[0]).parent)
    # Fallback: the historical logger's session directory.
    return f"traces/evidence/{trace.get('id')}"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    a_rows = json.loads(git_show(A_RECORDS))
    d_rows = []
    for batch in ('batch1', 'batch2'):
        d_rows.extend(json.loads(
            (ROOT / 'sft_data/deep_base_14127_20261212' / batch /
             'records.json').read_text(encoding='utf-8')))
    base = json.loads((ROOT / 'sft_data/deep_base_14127_20261212' /
                       'samples_60.json').read_text(encoding='utf-8'))['samples']
    base_by_id = {s['sample_id']: s for s in base}
    a_by_id = {r['sample_id']: r for r in a_rows}
    d_by_id = {r['sample_id']: r for r in d_rows}

    selected = []
    prefixes = {}
    for sample in base:
        sid = sample['sample_id']
        a = a_by_id.get(sid)
        d = d_by_id.get(sid)
        if not a or not d:
            continue
        tl = truth_local(sample.get('mask_path'))
        a_ok = (a.get('verdict') == sample['label']
                and a.get('local_manipulation') == tl)
        d_ok = (d.get('verdict') == sample['label']
                and d.get('local_manipulation') == tl)
        if a_ok == d_ok:
            continue
        trace = json.loads(git_show(a['trace_path']))
        prefix = first_local_prefix(trace)
        item = dict(sample)
        item.update({
            'truth_local': tl,
            'category': 'degraded' if a_ok and not d_ok else 'improved',
            'a_verdict': a.get('verdict'),
            'a_local': a.get('local_manipulation'),
            'a_both_correct': a_ok,
            'a_trace_path': a['trace_path'],
            'a_session_id': trace.get('id'),
            'd_verdict': d.get('verdict'),
            'd_local': d.get('local_manipulation'),
            'd_both_correct': d_ok,
            'd_trace_path': d['trace_path'],
            'visible_artifact_prefix': prefix,
        })
        selected.append(item)
        prefixes[sid] = prefix

    selected.sort(key=lambda x: (x['category'] != 'degraded', x['sample_id']))
    payload = {
        'schema': 'deep_base_14128_samples/1',
        'a_commit': A_COMMIT,
        'a_records': A_RECORDS,
        'n': len(selected),
        'degraded': sum(x['category'] == 'degraded' for x in selected),
        'improved': sum(x['category'] == 'improved' for x in selected),
        'samples': selected,
    }
    (OUT / 'samples_13.json').write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')
    (OUT / 'path_prefixes.json').write_text(
        json.dumps(prefixes, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')
    print(json.dumps({k: payload[k] for k in
                      ('n', 'degraded', 'improved')}, ensure_ascii=False))
    for item in selected:
        print(item['category'], item['sample_id'], item['a_verdict'],
              item['a_local'], '->', item['d_verdict'], item['d_local'])


if __name__ == '__main__':
    main()
