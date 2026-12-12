#!/usr/bin/env python3
"""Compare §14.127 new deep Base with the retained historical 60-image arms.

Historical records are read from the extracted originals (``/tmp/14127hist``)
or from git by commit; they are never re-run.  Localization uses the
mask-bbox IoU definition: predicted suspicious_regions bbox vs the ground-truth
mask bounding box, missing prediction = 0, averaged over 18 edited images.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np

ROOT = Path('/root/autodl-tmp/innovation_project')
BASE60 = Path('/root/autodl-tmp/innovation_project_baseline60')
HIST = Path('/tmp/14127hist')
OUT = ROOT / 'sft_data/deep_base_14127_20261212'
COMMIT = 'd0484039'

HISTORY = {
    'main_14_100': {
        'label': '§14.100 main deep',
        'commit': '86972a32',
        'files': ['sft_data/deep60_probe_bands_20261207/batch1/records.json',
                  'sft_data/deep60_probe_bands_20261207/batch2/records.json'],
    },
    '113_1': {
        'label': '§14.113.1 candidates/bands',
        'commit': 'fd6ed26b',
        'files': ['sft_data/evidence_review60_20261210/full60/records.json'],
    },
    '113_2': {
        'label': '§14.113.2 local adoption',
        'commit': '77a48d68',
        'files': ['sft_data/evidence_review60_20261210/full60_v8_20261210/records.json'],
    },
    '113_4': {
        'label': '§14.113.4 closing/retest',
        'commit': 'e3131957',
        'files': ['sft_data/evidence_review60_20261210/full60_regression_20261210/records.json'],
    },
    '115': {
        'label': '§14.115 / §14.120 full60',
        'commit': 'b4b1a02e',
        'files': ['sft_data/evidence_review60_20261210/full60_rep14_115_20261212/records.json'],
    },
}
ARMS = ['main_14_100', '113_1', '113_2', '113_4', '115', '127']


def load_json(path: Path):
    return json.loads(path.read_text(encoding='utf-8'))


def load_hist(name: str):
    spec = HISTORY[name]
    rows = []
    for rel in spec['files']:
        p = HIST / f'{name}_{Path(rel).parent.name}.json'
        if p.exists():
            rows.extend(load_json(p))
            continue
        # Fallback: direct git show, cached next to the other extracts.
        data = subprocess.check_output(
            ['git', 'show', f"{spec['commit']}:{rel}"], cwd=ROOT)
        payload = json.loads(data)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(payload, ensure_ascii=False), encoding='utf-8')
        rows.extend(payload)
    return rows


def load_current():
    rows = []
    for name in ('batch1', 'batch2'):
        p = OUT / name / 'records.json'
        if p.exists():
            rows.extend(load_json(p))
            continue
        # A crashed batch may leave only the append-only records.jsonl.
        p = OUT / name / 'records.jsonl'
        if p.exists():
            rows.extend(json.loads(line) for line in p.read_text(
                encoding='utf-8').splitlines() if line.strip())
    return rows


def resolve_path(path):
    if not path:
        return None
    p = Path(path)
    if p.is_absolute():
        return p
    for root in (BASE60, ROOT):
        if (root / p).exists():
            return root / p
    return None


def mask_bbox(path):
    p = resolve_path(path)
    if p is None or not p.exists():
        return None
    m = cv2.imread(str(p), cv2.IMREAD_GRAYSCALE)
    if m is None:
        return None
    ys, xs = np.where(m > 0)
    if not len(ys):
        return None
    h, w = m.shape[:2]
    return [ys.min() / h * 1000, xs.min() / w * 1000,
            (ys.max() + 1) / h * 1000, (xs.max() + 1) / w * 1000]


def bbox_iou(a, b):
    if not a or not b or len(a) != 4 or len(b) != 4:
        return 0.0
    ay0, ax0, ay1, ax1 = [float(v) for v in a]
    by0, bx0, by1, bx1 = [float(v) for v in b]
    inter = max(0.0, min(ay1, by1) - max(ay0, by0)) * max(
        0.0, min(ax1, bx1) - max(ax0, bx0))
    union = ((ay1 - ay0) * (ax1 - ax0)
             + (by1 - by0) * (bx1 - bx0) - inter)
    return inter / union if union > 0 else 0.0


def _trace_regions_from_current(record):
    p = ROOT / record.get('trace_path', '')
    if not p.exists():
        return None
    try:
        return load_json(p).get('final_verdict', {}).get('suspicious_regions')
    except Exception:
        return None


def _current_trace_details(record):
    p = ROOT / record.get('trace_path', '')
    if not p.exists():
        return None, []
    try:
        trace = load_json(p)
    except Exception:
        return None, []
    assistant = [turn.get('value') or '' for turn in trace.get('conversations', [])
                 if turn.get('from') == 'gpt']
    raw_final = assistant[-1] if assistant else None
    evidence = []
    for token in trace.get('evidence_chain') or []:
        evidence.append({
            'tool': token.get('call_id') or token.get('source'),
            'evidence_id': token.get('evidence_id'),
            'status': token.get('status', 'measured'),
            'raw_metric': token.get('raw_metric'),
            'map_stats': token.get('map_stats'),
            'candidates': [
                {k: item.get(k) for k in (
                    'candidate_id', 'bbox_normalized_1000', 'sources',
                    'mean_response', 'reliability', 'area_fraction')}
                for item in (token.get('candidate_regions') or [])[:3]
                if isinstance(item, dict)],
        })
    return raw_final, evidence


def _trace_regions_from_git(commit, trace_path, cache, key):
    if key in cache:
        return cache[key]
    try:
        raw = subprocess.check_output(
            ['git', 'show', f'{commit}:{trace_path}'], cwd=ROOT,
            stderr=subprocess.DEVNULL)
        payload = json.loads(raw)
        regions = payload.get('final_verdict', {}).get('suspicious_regions')
    except Exception:
        regions = None
    cache[key] = regions
    return regions


IOU_OVERRIDES = {
    '113_2': ('json', '77a48d68',
              'sft_data/evidence_review60_20261210/full60_v8_20261210/comparison/per_image.json', 'iou'),
    '113_4': ('json', 'e3131957',
              'sft_data/evidence_review60_20261210/full60_regression_20261210/comparison/per_image.json', 'iou'),
    '115': ('csv', 'b4b1a02e',
            'sft_data/evidence_review60_20261210/full60_rep14_115_20261212/analysis/per_image.csv', 'c_iou'),
}


def load_iou_override(arm):
    spec = IOU_OVERRIDES.get(arm)
    if not spec:
        return {}
    kind, commit, path, field = spec
    try:
        raw = subprocess.check_output(['git', 'show', f'{commit}:{path}'],
                                      cwd=ROOT, stderr=subprocess.DEVNULL)
    except Exception:
        return {}
    out = {}
    if kind == 'json':
        for row in json.loads(raw):
            value = row.get(field)
            if value is not None:
                out[row['sample_id']] = round(float(value), 4)
    else:
        import io
        text = raw.decode('utf-8')
        for row in csv.DictReader(io.StringIO(text)):
            value = row.get(field)
            if value not in (None, ''):
                out[row['sample_id']] = round(float(value), 4)
    return out


def enrich(rows, arm, region_cache):
    out = []
    for row in rows:
        r = dict(row)
        r['arm'] = arm
        r['truth_local'] = ('Tampered' if row.get('mask_path')
                            else 'Not tampered')
        r['local'] = row.get('local_manipulation') or row.get('local') or 'Uncertain'
        r['verdict'] = row.get('verdict') or row.get('final_verdict')
        r['calls'] = int(row.get('expert_calls') or len(
            row.get('executed_order') or row.get('call_order') or []))
        r['first'] = row.get('first_tool') or (
            (row.get('executed_order') or [None])[0])
        r['order'] = list(row.get('executed_order') or row.get('call_order') or [])
        raw_final, trace_evidence = (None, [])
        regions = row.get('suspicious_regions')
        if regions is None:
            if arm == '127':
                regions = _trace_regions_from_current(row)
            elif arm in IOU_OVERRIDES:
                # The retained comparison files already carry the authoritative
                # per-image IoU for these arms; avoid re-reading 180 traces.
                regions = []
            else:
                spec = HISTORY[arm]
                regions = _trace_regions_from_git(
                    spec['commit'], row.get('trace_path'),
                    region_cache, f"{arm}:{row['sample_id']}")
        r['regions'] = regions or []
        r['overall_correct'] = bool(r['verdict'] == row.get('label'))
        r['local_correct'] = bool(r['local'] == r['truth_local'])
        r['both_correct'] = bool(r['overall_correct'] and r['local_correct'])
        r['iou'] = None
        if row.get('mask_path'):
            mb = mask_bbox(row['mask_path'])
            pred = (r['regions'][0].get('bbox')
                    if r['local'] == 'Tampered' and r['regions'] else None)
            r['iou'] = round(bbox_iou(pred, mb), 4) if mb else None
        if arm == '127':
            r['raw_final'], r['evidence'] = _current_trace_details(row)
        else:
            r['raw_final'], r['evidence'] = None, []
        out.append(r)
    override = load_iou_override(arm)
    if override:
        for r in out:
            if r['sample_id'] in override:
                r['iou'] = override[r['sample_id']]
    return out


def metrics(rows):
    n = len(rows)
    result = {
        'n': n,
        'correct': sum(r['overall_correct'] for r in rows),
        'accuracy_with_abstain_denominator': round(
            sum(r['overall_correct'] for r in rows) / n, 4) if n else 0.0,
        'abstain': sum(r['verdict'] == 'Uncertain' for r in rows),
        'real_n': sum(r['label'] == 'Real' for r in rows),
        'real_correct': sum(r['label'] == 'Real' and r['verdict'] == 'Real'
                            for r in rows),
        'real_fp': sum(r['label'] == 'Real' and r['verdict'] == 'Fake'
                       for r in rows),
        'real_abstain': sum(r['label'] == 'Real' and r['verdict'] == 'Uncertain'
                            for r in rows),
        'fake_n': sum(r['label'] == 'Fake' for r in rows),
        'fake_detected': sum(r['label'] == 'Fake' and r['verdict'] == 'Fake'
                             for r in rows),
        'edited_n': sum(bool(r['mask_path']) for r in rows),
        'local_tampered': sum(bool(r['mask_path']) and r['local'] == 'Tampered'
                              for r in rows),
        'local_not': sum(not r['mask_path'] and r['local'] == 'Not tampered'
                         for r in rows),
        'local_abstain': sum(bool(r['mask_path']) and r['local'] == 'Uncertain'
                             for r in rows),
        'edited_local_abstain': sum(
            bool(r['mask_path']) and r['local'] == 'Uncertain' for r in rows),
        'unedited_local_correct': sum(
            not r['mask_path'] and r['local'] == 'Not tampered' for r in rows),
        'unedited_local_abstain': sum(
            not r['mask_path'] and r['local'] == 'Uncertain' for r in rows),
        'local_fp': sum(not r['mask_path'] and r['local'] == 'Tampered'
                        for r in rows),
        'local_coverage': sum(any(tool in ('trufor', 'pim') for tool in r['order'])
                              or bool(r.get('trufor_score'))
                              or bool(r.get('pim_called')) for r in rows),
        'coverage_edited': sum(bool(r['mask_path']) and (
            any(tool in ('trufor', 'pim') for tool in r['order'])
            or bool(r.get('trufor_score')) or bool(r.get('pim_called')))
            for r in rows),
        'coverage_unedited': sum(not r['mask_path'] and (
            any(tool in ('trufor', 'pim') for tool in r['order'])
            or bool(r.get('trufor_score')) or bool(r.get('pim_called')))
            for r in rows),
        'both_correct': sum(r['both_correct'] for r in rows),
        'iou': round(float(np.mean([r['iou'] for r in rows
                                    if r['iou'] is not None])), 4)
               if any(r['iou'] is not None for r in rows) else None,
        'iou_n': sum(r['iou'] is not None for r in rows),
        'iou_hits_01': sum((r['iou'] or 0) >= 0.1 for r in rows
                           if r['iou'] is not None),
        'calls': sum(r['calls'] for r in rows),
        'mean_calls': round(sum(r['calls'] for r in rows) / n, 3) if n else None,
        'call_distribution': dict(Counter(r['calls'] for r in rows)),
        'first_tool_counts': dict(Counter(r['first'] for r in rows)),
        'single': sum(len(r['order']) == 1 for r in rows),
        'double': sum(len(r['order']) == 2 for r in rows),
        'triple': sum(len(r['order']) == 3 for r in rows),
        'pim_calls': sum('pim' in r['order'] for r in rows),
        'pim_first': sum(r['first'] == 'pim' for r in rows),
        'trufor_then_pim': sum(
            'trufor' in r['order'] and 'pim' in r['order']
            and r['order'].index('trufor') < r['order'].index('pim')
            for r in rows),
        'pim_then_trufor': sum(
            'trufor' in r['order'] and 'pim' in r['order']
            and r['order'].index('pim') < r['order'].index('trufor')
            for r in rows),
        'last_check_samples': sum(bool(r.get('last_check_checks')) for r in rows),
        'last_check_retests': sum(
            any(check.get('after_check') == 'called'
                for check in (r.get('last_check_checks') or []))
            for r in rows),
        'final_conflicts': sum(
            r['local'] == 'Tampered' and r['verdict'] != 'Fake' for r in rows),
        'validation_failed': sum(bool(r.get('verdict_validation_failed'))
                                 for r in rows),
        'validation_corrected': sum(
            (r.get('verdict_validation') or {}).get('status')
            == 'pass_after_correction' for r in rows),
        'local_downgrades': sum(
            bool((r.get('verdict_validation') or {}).get('local_downgrade'))
            for r in rows),
        'turns': sum(int(r.get('model_turns') or 0) for r in rows),
        'model_call_attempts': sum(int(r.get('model_call_attempts') or 0)
                                   for r in rows),
        'generated_tokens': sum(int(r.get('generated_tokens') or 0)
                                for r in rows),
        'truncated_calls': sum(int(r.get('truncated_calls') or 0)
                               for r in rows),
        'format_retries': sum(int(r.get('format_retries') or 0)
                              for r in rows),
        'elapsed_s': round(sum(float(r.get('elapsed_s') or 0) for r in rows), 1),
        'mean_elapsed_s': round(
            sum(float(r.get('elapsed_s') or 0) for r in rows) / n, 1) if n else None,
        'failures': sum(r.get('inference_status') in ('failed', 'timeout')
                        for r in rows),
    }
    return result


def per_dataset(rows):
    out = {}
    for ds in sorted(set(r['dataset'] for r in rows)):
        out[ds] = metrics([r for r in rows if r['dataset'] == ds])
    return out


def transitions(cur, old, old_label):
    by_old = {r['sample_id']: r for r in old}
    out = []
    for r in cur:
        o = by_old.get(r['sample_id'])
        if not o:
            continue
        item = {
            'sample_id': r['sample_id'],
            'dataset': r['dataset'],
            'truth': r['label'],
            'truth_local': r['truth_local'],
            old_label: {'verdict': o['verdict'], 'local': o['local'],
                        'calls': o['calls'], 'iou': o['iou']},
            '127': {'verdict': r['verdict'], 'local': r['local'],
                    'calls': r['calls'], 'iou': r['iou'],
                    'order': r['order'], 'report': r.get('report'),
                    'regions': r['regions'],
                    'raw_final': r.get('raw_final'),
                    'evidence': r.get('evidence')},
        }
        if r['sample_id'] and (r['verdict'] != o['verdict']
                               or r['local'] != o['local']
                               or abs((r['iou'] or 0) - (o['iou'] or 0)) >= 0.2):
            out.append(item)
    return out


def transition_counts(cur, old):
    by_old = {r['sample_id']: r for r in old}
    out = {'new_correct': 0, 'new_wrong': 0, 'new_abstain': 0,
           'recovered_from_abstain': 0, 'local_new_t': 0, 'local_lost': 0,
           'local_fp_new': 0, 'local_fp_removed': 0,
           'iou_up_02': 0, 'iou_down_02': 0}
    for r in cur:
        o = by_old.get(r['sample_id'])
        if not o:
            continue
        out['new_correct'] += int(r['overall_correct'] and not o['overall_correct'])
        out['new_wrong'] += int(o['overall_correct'] and not r['overall_correct'])
        out['new_abstain'] += int(o['verdict'] != 'Uncertain'
                                  and r['verdict'] == 'Uncertain')
        out['recovered_from_abstain'] += int(
            o['verdict'] == 'Uncertain' and r['overall_correct'])
        if r['truth_local'] == 'Tampered':
            out['local_new_t'] += int(o['local'] != 'Tampered'
                                      and r['local'] == 'Tampered')
            out['local_lost'] += int(o['local'] == 'Tampered'
                                     and r['local'] != 'Tampered')
        else:
            out['local_fp_new'] += int(o['local'] != 'Tampered'
                                       and r['local'] == 'Tampered')
            out['local_fp_removed'] += int(o['local'] == 'Tampered'
                                           and r['local'] != 'Tampered')
        if r['iou'] is not None and o['iou'] is not None:
            out['iou_up_02'] += int(r['iou'] - o['iou'] >= 0.2)
            out['iou_down_02'] += int(o['iou'] - r['iou'] >= 0.2)
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--history-dir', type=Path, default=HIST)
    parser.add_argument('--out', type=Path, default=OUT / 'analysis')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    region_cache = {}
    current = enrich(load_current(), '127', region_cache)
    arms = {'127': current}
    for name in HISTORY:
        arms[name] = enrich(load_hist(name), name, region_cache)
    run_failures = []
    for batch in ('batch1', 'batch2'):
        fp = OUT / batch / 'failures.json'
        if fp.exists():
            run_failures.extend(load_json(fp))
            continue
        fp = OUT / batch / 'failures.jsonl'
        if fp.exists():
            run_failures.extend(
                json.loads(line) for line in fp.read_text(
                    encoding='utf-8').splitlines() if line.strip())
    summary = {
        'schema': 'deepbase_14127_analysis/1',
        'run_failures': run_failures,
        'run_failure_count': len(run_failures),
        'metrics': {name: metrics(rows) for name, rows in arms.items()},
        'per_dataset': {name: per_dataset(rows) for name, rows in arms.items()},
        'history': HISTORY,
        'comparison_inputs': {
            'main': '§14.100 deep60_probe_bands_20261207 batch1+2',
            '113_1': '§14.113.1 full60',
            '113_2': '§14.113.2 full60_v8',
            '113_4': '§14.113.4 full60_regression',
            '115': '§14.115 full60_rep14_115',
            '127': 'this run',
        },
    }
    (args.out / 'summary.json').write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    per_image = {name: rows for name, rows in arms.items()}
    (args.out / 'per_image.json').write_text(
        json.dumps(per_image, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    by_arm = {name: {r['sample_id']: r for r in rows}
              for name, rows in arms.items()}
    csv_fields = ['sample_id', 'dataset', 'truth', 'truth_local']
    for name in ARMS:
        csv_fields += [f'{name}_verdict', f'{name}_local', f'{name}_iou',
                       f'{name}_calls']
    with (args.out / 'per_image.csv').open('w', encoding='utf-8', newline='') as fh:
        writer = csv.DictWriter(fh, fieldnames=csv_fields)
        writer.writeheader()
        for row in current:
            out_row = {k: row[k] for k in ('sample_id', 'dataset', 'label',
                                           'truth_local')}
            out_row['truth'] = out_row.pop('label')
            for name in ARMS:
                old = by_arm[name].get(row['sample_id'], {})
                out_row[f'{name}_verdict'] = old.get('verdict')
                out_row[f'{name}_local'] = old.get('local')
                out_row[f'{name}_iou'] = old.get('iou')
                out_row[f'{name}_calls'] = old.get('calls')
            writer.writerow(out_row)
    changes = {
        'vs_main': transitions(current, arms['main_14_100'], 'main'),
        'vs_113_2': transitions(current, arms['113_2'], '113_2'),
    }
    change_counts = {
        'vs_main': transition_counts(current, arms['main_14_100']),
        'vs_113_2': transition_counts(current, arms['113_2']),
    }
    summary['change_counts'] = change_counts
    pim_cases = []
    by_main = {r['sample_id']: r for r in arms['main_14_100']}
    by_1132 = {r['sample_id']: r for r in arms['113_2']}
    for r in current:
        if 'pim' not in r['order']:
            continue
        old_main = by_main.get(r['sample_id'], {})
        old_1132 = by_1132.get(r['sample_id'], {})
        pim_cases.append({
            'sample_id': r['sample_id'],
            'truth': r['label'],
            'truth_local': r['truth_local'],
            'first_tool': r['first'],
            'order': r['order'],
            '127': {'verdict': r['verdict'], 'local': r['local'],
                    'overall_correct': r['overall_correct'],
                    'local_correct': r['local_correct']},
            'main': {'verdict': old_main.get('verdict'),
                     'local': old_main.get('local')},
            '113_2': {'verdict': old_1132.get('verdict'),
                      'local': old_1132.get('local')},
        })
    summary['pim_cases'] = pim_cases
    summary['pim_summary'] = {
        'called': len(pim_cases),
        'pim_first': sum(c['first_tool'] == 'pim' for c in pim_cases),
        'trufor_then_pim': sum(
            'trufor' in c['order'] and 'pim' in c['order']
            and c['order'].index('trufor') < c['order'].index('pim')
            for c in pim_cases),
        'pim_then_trufor': sum(
            'trufor' in c['order'] and 'pim' in c['order']
            and c['order'].index('pim') < c['order'].index('trufor')
            for c in pim_cases),
        'overall_correct': sum(c['127']['overall_correct'] for c in pim_cases),
        'overall_correct_main': sum(
            c['main']['verdict'] == c['truth'] for c in pim_cases),
        'overall_correct_113_2': sum(
            c['113_2']['verdict'] == c['truth'] for c in pim_cases),
        'local_tampered': sum(
            c['truth_local'] == 'Tampered' and c['127']['local'] == 'Tampered'
            for c in pim_cases),
        'improved_vs_113_2': sum(
            c['127']['overall_correct']
            and c['113_2']['verdict'] != c['truth'] for c in pim_cases),
        'worsened_vs_113_2': sum(
            (not c['127']['overall_correct'])
            and c['113_2']['verdict'] == c['truth'] for c in pim_cases),
    }
    (args.out / 'summary.json').write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')
    (args.out / 'changes.json').write_text(
        json.dumps(changes, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (args.out / 'pim_cases.json').write_text(
        json.dumps(pim_cases, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')

    # Human-readable report
    def row(name):
        m = summary['metrics'][name]
        return (f"| {name} | {m['correct']}/60 | {m['abstain']} | {m['real_fp']}/24 | "
                f"{m['fake_detected']}/36 | {m['local_tampered']}/18 | "
                f"{m['local_fp']}/42 | {m['iou'] if m['iou'] is not None else '—'} | "
                f"{m['both_correct']}/60 | {m['calls']} | {m['elapsed_s']} |")
    lines = [
        '# §14.127 新深判 Base 60 图回归', '',
        '数据：原 60 张 JPEG-q95 开发图（GenImage/MNW/AutoSplice/Columbia/EditBench 各 12）；',
        '历史版本读取原始 records，不重跑。IoU 为 bbox→mask-bbox，缺失预测记 0，平均于 18 张编辑图。',
        '结论、关键错例与合入建议见同目录 `conclusion.md`。', '',
        '## 总体/局部主表', '',
        '| arm | 总体判对 | 弃权 | 真图误报 | Fake检出 | 局部T | 局部FP | IoU | 同时判对 | 调用 | 耗时s |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',
    ]
    for name in ['main_14_100', '113_1', '113_2', '113_4', '115', '127']:
        lines.append(row(name))
    lines += ['', '## 五数据集', '',
              '| dataset | 总体判对 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | 未编辑局部对 | IoU | 同时判对 |',
              '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for ds, m in summary['per_dataset']['127'].items():
        lines.append(f"| {ds} | {m['correct']}/{m['n']} | {m['abstain']} | "
                     f"{m['real_fp']}/{m['real_n']} | "
                     f"{m['fake_detected']}/{m['fake_n']} | "
                     f"{m['local_tampered']}/{m['edited_n']} | "
                     f"{m['local_fp']}/{m['n']-m['edited_n']} | "
                     f"{m['unedited_local_correct']}/{m['n']-m['edited_n']} | "
                     f"{m['iou'] if m['iou'] is not None else '—'} | "
                     f"{m['both_correct']}/{m['n']} |")
    lines += ['', '## 127 调用与行为', '',
              f"- 首调：{summary['metrics']['127']['first_tool_counts']}",
              f"- 局部：编辑 T {summary['metrics']['127']['local_tampered']}/18，"
              f"编辑弃权 {summary['metrics']['127']['edited_local_abstain']}/18，"
              f"未编辑判对 {summary['metrics']['127']['unedited_local_correct']}/42，"
              f"未编辑弃权 {summary['metrics']['127']['unedited_local_abstain']}/42，"
              f"未编辑局部 FP {summary['metrics']['127']['local_fp']}/42",
              f"- 单/双/三专家：{summary['metrics']['127']['single']}/"
              f"{summary['metrics']['127']['double']}/"
              f"{summary['metrics']['127']['triple']}",
              f"- 总调用 {summary['metrics']['127']['calls']}，局部覆盖 "
              f"{summary['metrics']['127']['local_coverage']}/60，"
              f"PIM {summary['metrics']['127']['pim_calls']} 次，"
              f"PIM 首调 {summary['metrics']['127']['pim_first']}，"
              f"TruFor→PIM {summary['metrics']['127']['trufor_then_pim']}，"
              f"PIM→TruFor {summary['metrics']['127']['pim_then_trufor']}",
              f"- PIM 样本 {summary['pim_summary']['called']}：总体判对 "
              f"{summary['pim_summary']['overall_correct']}/"
              f"{summary['pim_summary']['called']}（main "
              f"{summary['pim_summary']['overall_correct_main']}，§14.113.2 "
              f"{summary['pim_summary']['overall_correct_113_2']}），"
              f"较 §14.113.2 改善 {summary['pim_summary']['improved_vs_113_2']}、"
              f"变差 {summary['pim_summary']['worsened_vs_113_2']}；局部 T "
              f"{summary['pim_summary']['local_tampered']}",
              f"- LAST CHECK 样本 {summary['metrics']['127']['last_check_samples']}，"
              f"反馈后补测 {summary['metrics']['127']['last_check_retests']}，"
              f"最终冲突 {summary['metrics']['127']['final_conflicts']}，"
              f"局部降级 {summary['metrics']['127']['local_downgrades']}，"
              f"校验失败 {summary['metrics']['127']['validation_failed']}",
              f"- 模型轮次 {summary['metrics']['127']['turns']}，生成 token "
              f"{summary['metrics']['127']['generated_tokens']}，"
              f"截断 {summary['metrics']['127']['truncated_calls']}，"
              f"格式重试 {summary['metrics']['127']['format_retries']}",
              f"- 总耗时 {summary['metrics']['127']['elapsed_s']} s，"
              f"单图平均 {summary['metrics']['127']['mean_elapsed_s']} s，"
              f"运行失败 {summary['run_failure_count']}", '',
              '## 相对 main 与 §14.113.2 的变化', '',
              f"- 相对 main 变化 {len(changes['vs_main'])} 张，"
              f"相对 §14.113.2 变化 {len(changes['vs_113_2'])} 张；逐图见 changes.json。",
              f"- 相对 main：新增判对 {change_counts['vs_main']['new_correct']}、"
              f"新增判错 {change_counts['vs_main']['new_wrong']}、"
              f"新增弃权 {change_counts['vs_main']['new_abstain']}、"
              f"新增局部T {change_counts['vs_main']['local_new_t']}、"
              f"局部T丢失 {change_counts['vs_main']['local_lost']}、"
              f"新增局部FP {change_counts['vs_main']['local_fp_new']}、"
              f"移除局部FP {change_counts['vs_main']['local_fp_removed']}。",
              f"- 相对 §14.113.2：新增判对 {change_counts['vs_113_2']['new_correct']}、"
              f"新增判错 {change_counts['vs_113_2']['new_wrong']}、"
              f"新增弃权 {change_counts['vs_113_2']['new_abstain']}、"
              f"新增局部T {change_counts['vs_113_2']['local_new_t']}、"
              f"局部T丢失 {change_counts['vs_113_2']['local_lost']}、"
              f"新增局部FP {change_counts['vs_113_2']['local_fp_new']}、"
              f"移除局部FP {change_counts['vs_113_2']['local_fp_removed']}。", '',
              '## 参考：§14.110 固定/单专家 60 图', '',
              '固定三专家：52/60、弃权3、真图FP3/24、局部T14/18、IoU .542、局部FP10/42、180调用；',
              '单 PROBE：整图生成底图 22/24 ≥.5、真图 3/24 ≥.5、真实底图编辑仅 5/12；',
              '单 TruFor：局部 score≥.5 12/18、bbox IoU≥.1 16/18、IoU .574、未编辑 score FP 3/42；',
              '单 PIM：局部 bbox IoU≥.1 14/18、IoU .515、未编辑高响应面积均值 .081，无图级分数。', '',
              '## 说明', '',
              '- 历史 records 的 `suspicious_regions` 缺失时从同版本 trace 的 final_verdict 读取；',
              '- 当前 records 由 batch1+batch2 合并；旧版本没有重跑；',
              '- 主表数值由本脚本统一口径计算，不以旧报告手抄值替代。']
    (args.out / 'report.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    # Cases file
    case_lines = ['# §14.127 逐图变化与关键案例', '']
    for key, old_key, label in (
            ('vs_main', 'main', 'main'),
            ('vs_113_2', '113_2', '§14.113.2')):
        case_lines += [f'## 相对 {label}', '']
        for item in changes[key][:80]:
            old = item[old_key]
            case_lines += [
                f"### {item['sample_id']}",
                f"- 真值：{item['truth']} / {item['truth_local']}",
                f"- {label}：{old['verdict']} / {old['local']}，调用 {old['calls']}，IoU {old['iou']}",
                f"- 127：{item['127']['verdict']} / {item['127']['local']}，调用 {item['127']['calls']}，IoU {item['127']['iou']}，顺序 {item['127']['order']}",
                f"- 127 report：{item['127'].get('report')}",
                f"- 127 raw final：{(item['127'].get('raw_final') or '')[:1600]}",
                f"- 127 evidence：{json.dumps(item['127'].get('evidence') or [], ensure_ascii=False)}",
            ]
            if item['127'].get('regions'):
                case_lines.append(f"- 127 regions：{json.dumps(item['127']['regions'], ensure_ascii=False)}")
            case_lines.append('')
    (args.out / 'cases.md').write_text('\n'.join(case_lines), encoding='utf-8')
    # All remaining errors/abstentions, including cases unchanged vs history.
    error_lines = ['# §14.127 关键错误、弃权与局部误报', '',
                   '包含本轮未判对、及局部判断错误的样本；附专家证据与原始 MLLM 输出。', '']
    for r in current:
        if r['both_correct']:
            continue
        error_lines += [
            f"### {r['sample_id']}",
            f"- 真值：{r['label']} / {r['truth_local']}",
            f"- 127：{r['verdict']} / {r['local']}，调用 {r['calls']}，"
            f"顺序 {r['order']}，IoU {r['iou']}",
            f"- main：{by_main.get(r['sample_id'], {}).get('verdict')} / "
            f"{by_main.get(r['sample_id'], {}).get('local')}；"
            f"§14.113.2：{by_1132.get(r['sample_id'], {}).get('verdict')} / "
            f"{by_1132.get(r['sample_id'], {}).get('local')}",
            f"- report：{r.get('report')}",
            f"- raw final：{(r.get('raw_final') or '')[:2400]}",
            f"- evidence：{json.dumps(r.get('evidence') or [], ensure_ascii=False)}",
        ]
        if r.get('regions'):
            error_lines.append(
                f"- regions：{json.dumps(r['regions'], ensure_ascii=False)}")
        error_lines.append('')
    (args.out / 'errors.md').write_text(
        '\n'.join(error_lines), encoding='utf-8')
    print(json.dumps({'metrics': summary['metrics'], 'changes': {
        k: len(v) for k, v in changes.items()}}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
