#!/usr/bin/env python3
"""Compare §14.129 anonymous evidence paths with main/§14.113.2/§14.127."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path as _Path
sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

import scripts.analyze_deepbase_14127 as base

ROOT = Path('/root/autodl-tmp/innovation_project')
E_DIR = ROOT / 'sft_data/deep_base_14129_20261213'
OUT = E_DIR / 'analysis'
ARMS = ['main_14_100', '113_1', '113_2', '113_4', '115', '127', 'E']
LABELS = {
    'main_14_100': 'main §14.100',
    '113_1': '§14.113.1',
    '113_2': '§14.113.2',
    '113_4': '§14.113.4',
    '115': '§14.115/§14.120',
    '127': '§14.127 basename',
    'E': '§14.129 anonymous logical path',
}


def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def load_e():
    rows = []
    for batch in ('batch1', 'batch2'):
        p = E_DIR / 'E60' / batch / 'records.json'
        if not p.exists():
            p = E_DIR / 'E60' / batch / 'records.jsonl'
            if p.exists():
                rows.extend(json.loads(line) for line in p.read_text(
                    encoding='utf-8').splitlines() if line.strip())
            continue
        rows.extend(load_json(p))
    return rows


def raster_bbox_iou(bbox, mask_path):
    path = base.resolve_path(mask_path)
    if path is None or not path.exists() or not bbox or len(bbox) != 4:
        return 0.0
    mask = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    if mask is None:
        return 0.0
    h, w = mask.shape[:2]
    y0, x0, y1, x1 = [float(v) for v in bbox]
    pred = np.zeros((h, w), np.uint8)
    ys = max(0, min(h, int(round(y0 / 1000 * h))))
    ye = max(0, min(h, int(round(y1 / 1000 * h))))
    xs = max(0, min(w, int(round(x0 / 1000 * w))))
    xe = max(0, min(w, int(round(x1 / 1000 * w))))
    pred[ys:ye, xs:xe] = 1
    truth = mask > 0
    inter = np.logical_and(pred > 0, truth).sum()
    union = np.logical_or(pred > 0, truth).sum()
    return float(inter / union) if union else 0.0


def enrich_rows(rows, arm, cache):
    out = base.enrich(rows, '127' if arm == 'E' else arm, cache)
    for r in out:
        r['arm'] = arm
        if arm in base.IOU_OVERRIDES and not r.get('regions'):
            spec = base.HISTORY[arm]
            r['regions'] = base._trace_regions_from_git(
                spec['commit'], r.get('trace_path'), cache,
                f"{arm}:{r['sample_id']}") or []
        pred = (r['regions'][0].get('bbox')
                if r['local'] == 'Tampered' and r['regions'] else None)
        r['iou_bbox'] = r.get('iou')
        r['iou_pixel'] = (raster_bbox_iou(pred, r.get('mask_path'))
                          if r.get('mask_path') else None)
        if arm == 'E':
            r['raw_final'], r['evidence'] = base._current_trace_details(r)
    return out


def metrics(rows):
    n = len(rows)
    edited = [r for r in rows if r.get('mask_path')]
    unedited = [r for r in rows if not r.get('mask_path')]

    def mean(vals):
        return round(float(np.mean(vals)), 4) if vals else None

    return {
        'n': n,
        'correct': sum(r['overall_correct'] for r in rows),
        'abstain': sum(r['verdict'] == 'Uncertain' for r in rows),
        'real_n': sum(r['label'] == 'Real' for r in rows),
        'real_fp': sum(r['label'] == 'Real' and r['verdict'] == 'Fake'
                       for r in rows),
        'real_abstain': sum(r['label'] == 'Real'
                            and r['verdict'] == 'Uncertain' for r in rows),
        'fake_n': sum(r['label'] == 'Fake' for r in rows),
        'fake_detected': sum(r['label'] == 'Fake'
                             and r['verdict'] == 'Fake' for r in rows),
        'edited_n': len(edited),
        'local_tampered': sum(r['truth_local'] == 'Tampered'
                              and r['local'] == 'Tampered' for r in edited),
        'local_fp': sum(r['truth_local'] == 'Not tampered'
                        and r['local'] == 'Tampered' for r in unedited),
        'local_abstain_edited': sum(r['local'] == 'Uncertain'
                                    for r in edited),
        'local_abstain_unedited': sum(r['local'] == 'Uncertain'
                                      for r in unedited),
        'unedited_local_correct': sum(r['local'] == 'Not tampered'
                                      for r in unedited),
        'both_correct': sum(r['both_correct'] for r in rows),
        'iou_bbox': mean([r['iou_bbox'] if r['iou_bbox'] is not None else 0.0
                          for r in edited]),
        'iou_pixel': mean([r['iou_pixel'] if r['iou_pixel'] is not None else 0.0
                           for r in edited]),
        'iou_bbox_detected': mean([
            r['iou_bbox'] for r in edited
            if r['iou_bbox'] is not None and r['local'] == 'Tampered']),
        'iou_pixel_detected': mean([
            r['iou_pixel'] for r in edited
            if r['iou_pixel'] is not None and r['local'] == 'Tampered']),
        'calls': sum(r['calls'] for r in rows),
        'mean_calls': round(sum(r['calls'] for r in rows) / n, 3) if n else None,
        'first_tool_counts': dict(Counter(r['first'] for r in rows)),
        'single': sum(len(r['order']) == 1 for r in rows),
        'double': sum(len(r['order']) == 2 for r in rows),
        'triple': sum(len(r['order']) == 3 for r in rows),
        'pim_calls': sum('pim' in r['order'] for r in rows),
        'turns': sum(int(r.get('model_turns') or 0) for r in rows),
        'generated_tokens': sum(int(r.get('generated_tokens') or 0)
                                for r in rows),
        'truncated_calls': sum(int(r.get('truncated_calls') or 0)
                               for r in rows),
        'format_retries': sum(int(r.get('format_retries') or 0)
                              for r in rows),
        'elapsed_s': round(sum(float(r.get('elapsed_s') or 0)
                               for r in rows), 1),
        'mean_elapsed_s': round(
            sum(float(r.get('elapsed_s') or 0) for r in rows) / n, 1)
        if n else None,
        'failures': sum(r.get('inference_status') in ('failed', 'timeout')
                        for r in rows),
    }


def per_dataset(rows):
    return {ds: metrics([r for r in rows if r['dataset'] == ds])
            for ds in sorted({r['dataset'] for r in rows})}


def changes(cur, old, label):
    old_by = {r['sample_id']: r for r in old}
    changes_rows = []
    counts = {
        'new_correct': 0, 'new_wrong': 0, 'new_abstain': 0,
        'local_new_t': 0, 'local_lost': 0, 'local_fp_new': 0,
        'local_fp_removed': 0, 'full_changed': 0,
        'iou_bbox_up_02': 0, 'iou_bbox_down_02': 0,
        'iou_pixel_up_02': 0, 'iou_pixel_down_02': 0,
    }
    for r in cur:
        o = old_by.get(r['sample_id'])
        if not o:
            continue
        counts['new_correct'] += int(r['overall_correct'] and not o['overall_correct'])
        counts['new_wrong'] += int(o['overall_correct'] and not r['overall_correct'])
        counts['new_abstain'] += int(o['verdict'] != 'Uncertain'
                                     and r['verdict'] == 'Uncertain')
        if r['truth_local'] == 'Tampered':
            counts['local_new_t'] += int(o['local'] != 'Tampered'
                                         and r['local'] == 'Tampered')
            counts['local_lost'] += int(o['local'] == 'Tampered'
                                        and r['local'] != 'Tampered')
        else:
            counts['local_fp_new'] += int(o['local'] != 'Tampered'
                                          and r['local'] == 'Tampered')
            counts['local_fp_removed'] += int(o['local'] == 'Tampered'
                                              and r['local'] != 'Tampered')
        changed = (r['verdict'] != o['verdict']
                   or r['local'] != o['local']
                   or r['overall_correct'] != o['overall_correct']
                   or r['both_correct'] != o['both_correct'])
        if changed:
            counts['full_changed'] += 1
            changes_rows.append({
                'sample_id': r['sample_id'], 'dataset': r['dataset'],
                'truth': r['label'], 'truth_local': r['truth_local'],
                'old': {k: o.get(k) for k in
                        ('verdict', 'local', 'iou_bbox', 'iou_pixel', 'calls')},
                'new': {k: r.get(k) for k in
                        ('verdict', 'local', 'iou_bbox', 'iou_pixel', 'calls',
                         'order', 'report', 'raw_final')},
                'old_source': label,
            })
        for key, field in (('iou_bbox', 'iou_bbox'), ('iou_pixel', 'iou_pixel')):
            a, b = o.get(field), r.get(field)
            if a is not None and b is not None:
                counts[f'{key}_up_02'] += int(b - a >= 0.2)
                counts[f'{key}_down_02'] += int(a - b >= 0.2)
    return counts, changes_rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cache = {}
    arms = {}
    for name in ('main_14_100', '113_1', '113_2', '113_4', '115'):
        arms[name] = enrich_rows(base.load_hist(name), name, cache)
    d_rows = []
    for batch in ('batch1', 'batch2'):
        d_rows.extend(load_json(base.OUT / batch / 'records.json'))
    arms['127'] = enrich_rows(d_rows, '127', cache)
    arms['E'] = enrich_rows(load_e(), 'E', cache)

    format_exhausted = []
    runtime_failures = 0
    for batch in ('batch1', 'batch2'):
        failure_path = E_DIR / 'E60' / batch / 'failures.json'
        if failure_path.exists():
            runtime_failures += len(json.loads(failure_path.read_text(
                encoding='utf-8')))
    for r in arms['E']:
        if r.get('local_manipulation') is None:
            format_exhausted.append({
                'sample_id': r['sample_id'],
                'verdict': r['verdict'],
                'local': r['local'],
                'format_retries': r.get('format_retries'),
                'truncated_calls': r.get('truncated_calls'),
                'elapsed_s': r.get('elapsed_s'),
                'halting_reason': r.get('halting_reason'),
            })
    summary = {
        'schema': 'deep_base_14129_analysis/1',
        'runtime_failures': runtime_failures,
        'format_exhausted': format_exhausted,
        'n': 60,
        'arms': {name: LABELS[name] for name in ARMS},
        'metrics': {name: metrics(arms[name]) for name in ARMS},
        'per_dataset': {name: per_dataset(arms[name]) for name in ARMS},
        'first_tools': {name: dict(Counter(r['first'] for r in arms[name]))
                        for name in ARMS},
        'changes': {},
        'pim': {},
    }
    for name in ARMS:
        rows = arms[name]
        pim = [r for r in rows if 'pim' in r['order']]
        summary['pim'][name] = {
            'called': len(pim),
            'pim_first': sum(r['first'] == 'pim' for r in pim),
            'local_t_correct': sum(
                r['truth_local'] == 'Tampered' and r['local'] == 'Tampered'
                for r in pim),
            'overall_correct': sum(r['overall_correct'] for r in pim),
        }
    for old in ('main_14_100', '113_2', '127'):
        c, rows = changes(arms['E'], arms[old], LABELS[old])
        summary['changes'][f'E_vs_{old}'] = c
        (OUT / f'changes_vs_{old}.json').write_text(
            json.dumps(rows, ensure_ascii=False, indent=2) + '\n',
            encoding='utf-8')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'summary.json').write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')
    # per-image CSV
    fields = ['sample_id', 'dataset', 'truth', 'truth_local']
    for name in ('main_14_100', '113_2', '127', 'E'):
        fields += [f'{name}_verdict', f'{name}_local', f'{name}_both',
                   f'{name}_iou_bbox', f'{name}_iou_pixel',
                   f'{name}_calls']
    by = {name: {r['sample_id']: r for r in arms[name]} for name in ARMS}
    with (OUT / 'per_image.csv').open('w', encoding='utf-8',
                                      newline='') as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for r in arms['E']:
            row = {k: r[k] for k in ('sample_id', 'dataset', 'label',
                                     'truth_local')}
            row['truth'] = row.pop('label')
            for name in ('main_14_100', '113_2', '127', 'E'):
                o = by[name].get(r['sample_id'], {})
                row[f'{name}_verdict'] = o.get('verdict')
                row[f'{name}_local'] = o.get('local')
                row[f'{name}_both'] = o.get('both_correct')
                row[f'{name}_iou_bbox'] = o.get('iou_bbox')
                row[f'{name}_iou_pixel'] = o.get('iou_pixel')
                row[f'{name}_calls'] = o.get('calls')
            writer.writerow(row)
    # Cases: all E errors plus changed samples vs the main comparison arms.
    case_lines = ['# §14.129 E 逐图变化与关键错误', '',
                  'E 使用匿名逻辑路径；A/C/D 的历史结论只读。', '']
    for old in ('main_14_100', '113_2', '127'):
        case_lines += [f'## vs {LABELS[old]}', '']
        rows_path = OUT / f'changes_vs_{old}.json'
        if rows_path.exists():
            for item in json.loads(rows_path.read_text(encoding='utf-8')):
                case_lines += [
                    f"### {item['sample_id']}",
                    f"- 真值：{item['truth']} / {item['truth_local']}",
                    f"- 旧：{item['old']}",
                    f"- E：{item['new']}",
                ]
                case_lines.append('')
    case_lines += ['## E 未同时判对样本', '']
    for r in arms['E']:
        if r['both_correct']:
            continue
        case_lines += [
            f"### {r['sample_id']}",
            f"- 真值：{r['label']} / {r['truth_local']}",
            f"- E：{r['verdict']} / {r['local']}，调用 {r['calls']}，"
            f"顺序 {r['order']}，bbox IoU {r['iou_bbox']}，pixel IoU {r['iou_pixel']}",
            f"- report：{r.get('report')}",
            f"- raw final：{(r.get('raw_final') or '')[:2400]}",
            f"- evidence：{json.dumps(r.get('evidence') or [], ensure_ascii=False)}",
            '',
        ]
    (OUT / 'cases.md').write_text('\n'.join(case_lines), encoding='utf-8')

    # Mechanical report; interpretation goes in conclusion.md.
    lines = [
        '# §14.129 匿名证据路径 60 图回归', '',
        'E 使用 `evidence/{evidence_id}/{role}.png` 逻辑路径；实际图片仍从真实文件读取。',
        '主表只比较 E 与 main/§14.113.2/§14.127，其他版本保留在 summary.json。', '',
        '| arm | 总体判对 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | 编辑局部弃权 | 未编辑局部对 | 同时判对 | bbox IoU | pixel IoU | 调用 | 耗时s |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',
    ]
    for name in ('main_14_100', '113_2', '127', 'E'):
        m = summary['metrics'][name]
        lines.append(
            f"| {LABELS[name]} | {m['correct']}/60 | {m['abstain']} | "
            f"{m['real_fp']}/24 | {m['fake_detected']}/36 | "
            f"{m['local_tampered']}/18 | {m['local_fp']}/42 | "
            f"{m['local_abstain_edited']}/18 | "
            f"{m['unedited_local_correct']}/42 | {m['both_correct']}/60 | "
            f"{m['iou_bbox']} | {m['iou_pixel']} | {m['calls']} | "
            f"{m['elapsed_s']} |")
    lines += ['', '## E 五数据集', '',
              '| dataset | 总体判对 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | bbox IoU | pixel IoU | 同时判对 |',
              '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for ds, m in summary['per_dataset']['E'].items():
        lines.append(
            f"| {ds} | {m['correct']}/{m['n']} | {m['abstain']} | "
            f"{m['real_fp']}/{m['real_n']} | {m['fake_detected']}/{m['fake_n']} | "
            f"{m['local_tampered']}/{m['edited_n']} | "
            f"{m['local_fp']}/{m['n'] - m['edited_n']} | {m['iou_bbox']} | "
            f"{m['iou_pixel']} | {m['both_correct']}/{m['n']} |")
    m = summary['metrics']['E']
    lines += ['', '## E 调用与行为', '',
              f"- 首调：{m['first_tool_counts']}",
              f"- 单/双/三专家：{m['single']}/{m['double']}/{m['triple']}；"
              f"总调用 {m['calls']}，PIM {m['pim_calls']}",
              f"- 轮次 {m['turns']}，生成 token {m['generated_tokens']}，"
              f"截断 {m['truncated_calls']}，格式重试 {m['format_retries']}，"
              f"总耗时 {m['elapsed_s']} s，平均 {m['mean_elapsed_s']} s",
              f"- 编辑局部弃权 {m['local_abstain_edited']}/18，"
              f"未编辑局部弃权 {m['local_abstain_unedited']}/42，"
              f"未编辑局部判对 {m['unedited_local_correct']}/42",
              f"- runtime failures {summary['runtime_failures']}；"
              f"format exhausted {len(summary['format_exhausted'])}："
              f"{[x['sample_id'] for x in summary['format_exhausted']]}", '',
              '## E 相对历史版本', '',
              f"- vs main：{summary['changes']['E_vs_main_14_100']}",
              f"- vs §14.113.2：{summary['changes']['E_vs_113_2']}",
              f"- vs §14.127：{summary['changes']['E_vs_127']}", '',
              '## 参考：固定/单专家', '',
              '固定三专家 52/60、局部T14/18、bbox IoU .542、局部FP10/42、180调用；',
              '单 PROBE 整图生成底图 22/24 ≥.5、真图 3/24 ≥.5；单 TruFor 局部 score≥.5 12/18、bbox IoU .574、未编辑 score FP 3/42；单 PIM bbox IoU≥.1 14/18、IoU .515、未编辑高响应面积均值 .081。', '',
              '## 说明', '',
              '- 历史 records/traces 只读，不重跑；113.2/113.4/115 的 bbox IoU 使用各自保留的 per-image 覆盖值；pixel IoU 由 trace bbox 栅格化对 mask 计算。',
              '- 完整结论、逐图变化和典型错例见 `conclusion.md`、`changes_vs_*.json`、`cases.md`。']
    (OUT / 'report.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(json.dumps({
        'metrics': {name: {k: v for k, v in summary['metrics'][name].items()
                           if k not in ('first_tool_counts',)}
                    for name in ('main_14_100', '113_2', '127', 'E')},
        'changes': summary['changes'],
    }, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
