#!/usr/bin/env python3
"""Compare §14.130 final-protocol/2048-token run with §14.129 and history."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import scripts.analyze_14_129 as a129

ROOT = Path('/root/autodl-tmp/innovation_project')
E_DIR = ROOT / 'sft_data/deep_base_14129_20261213'
F_DIR = ROOT / 'sft_data/deep_base_14130_20261214'
OUT = F_DIR / 'analysis'
ARMS = ['main_14_100', '113_2', '127', 'E', 'F']
LABELS = {
    'main_14_100': 'main §14.100',
    '113_2': '§14.113.2',
    '127': '§14.127 basename',
    'E': '§14.129 anonymous path / 1024',
    'F': '§14.130 final protocol / 2048',
}


def load_f():
    rows = []
    for batch in ('batch1', 'batch2'):
        p = F_DIR / 'F60' / batch / 'records.json'
        if p.exists():
            rows.extend(json.loads(p.read_text(encoding='utf-8')))
    return rows


def enrich_f(rows, cache):
    out = a129.enrich_rows(rows, '127', cache)
    for r in out:
        r['arm'] = 'F'
        r['raw_final'], r['evidence'] = a129.base._current_trace_details(r)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cache = {}
    arms = {}
    for name in ('main_14_100', '113_2'):
        arms[name] = a129.enrich_rows(a129.base.load_hist(name), name, cache)
    d_rows = []
    for batch in ('batch1', 'batch2'):
        d_rows.extend(json.loads(
            (a129.base.OUT / batch / 'records.json').read_text(
                encoding='utf-8')))
    arms['127'] = a129.enrich_rows(d_rows, '127', cache)
    arms['E'] = a129.enrich_rows(a129.load_e(), 'E', cache)
    arms['F'] = enrich_f(load_f(), cache)
    metrics = {name: a129.metrics(arms[name]) for name in ARMS}
    changes = {
        'F_vs_E': a129.changes(arms['F'], arms['E'], '§14.129'),
        'F_vs_127': a129.changes(arms['F'], arms['127'], '§14.127'),
        'F_vs_main_14_100': a129.changes(arms['F'], arms['main_14_100'],
                                          'main §14.100'),
    }
    format_exhausted = [
        {'sample_id': r['sample_id'], 'verdict': r['verdict'],
         'local': r['local_manipulation'],
         'format_retries': r.get('format_retries'),
         'truncated_calls': r.get('truncated_calls'),
         'elapsed_s': r.get('elapsed_s'),
         'halting_reason': r.get('halting_reason')}
        for r in arms['F']
        if r.get('local_manipulation') is None]
    runtime_failures = 0
    for batch in ('batch1', 'batch2'):
        p = F_DIR / 'F60' / batch / 'failures.json'
        if p.exists():
            runtime_failures += len(json.loads(p.read_text(encoding='utf-8')))
    failed2 = []
    failed2_path = F_DIR / 'failed2' / 'records.json'
    if failed2_path.exists():
        for record in json.loads(failed2_path.read_text(encoding='utf-8')):
            failed2.append({
                'sample_id': record['sample_id'],
                'verdict': record['verdict'],
                'local_manipulation': record['local_manipulation'],
                'executed_order': record.get('executed_order'),
                'model_turns': record.get('model_turns'),
                'format_retries': record.get('format_retries'),
                'truncated_calls': record.get('truncated_calls'),
                'elapsed_s': record.get('elapsed_s'),
                'report': record.get('report'),
                'tool_status_text': (record.get('tool_status') or {}).get('text'),
            })
    summary = {
        'schema': 'deep_base_14130_analysis/1',
        'metrics': metrics,
        'changes': changes,
        'runtime_failures': runtime_failures,
        'format_exhausted': format_exhausted,
        'failed2': failed2,
        'path_audit': json.loads(
            (OUT / 'path_audit_F60.json').read_text(encoding='utf-8'))
        if (OUT / 'path_audit_F60.json').exists() else {},
    }
    (OUT / 'summary.json').write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')
    for key, (counts, rows) in changes.items():
        (OUT / f'changes_{key}.json').write_text(
            json.dumps(rows, ensure_ascii=False, indent=2) + '\n',
            encoding='utf-8')

    fields = ['sample_id', 'dataset', 'truth', 'truth_local']
    for name in ('main_14_100', '113_2', '127', 'E', 'F'):
        fields += [f'{name}_verdict', f'{name}_local', f'{name}_both',
                   f'{name}_iou_bbox', f'{name}_iou_pixel', f'{name}_calls']
    by = {name: {r['sample_id']: r for r in arms[name]} for name in ARMS}
    with (OUT / 'per_image.csv').open('w', encoding='utf-8', newline='') as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for r in arms['F']:
            row = {k: r[k] for k in ('sample_id', 'dataset', 'label',
                                     'truth_local')}
            row['truth'] = row.pop('label')
            for name in ARMS:
                o = by[name].get(r['sample_id'], {})
                row[f'{name}_verdict'] = o.get('verdict')
                row[f'{name}_local'] = o.get('local')
                row[f'{name}_both'] = o.get('both_correct')
                row[f'{name}_iou_bbox'] = o.get('iou_bbox')
                row[f'{name}_iou_pixel'] = o.get('iou_pixel')
                row[f'{name}_calls'] = o.get('calls')
            writer.writerow(row)

    case_lines = ['# §14.130 F 逐图变化与关键错误', '',
                  'F 使用 §14.129 匿名路径；E 为 1024-token 基线。', '']
    for key, label in (('F_vs_E', '§14.129'), ('F_vs_127', '§14.127')):
        case_lines += [f'## vs {label}', '']
        for item in changes[key][1]:
            case_lines += [
                f"### {item['sample_id']}",
                f"- 真值：{item['truth']} / {item['truth_local']}",
                f"- 旧：{item['old']}",
                f"- F：{item['new']}",
                '',
            ]
    case_lines += ['## F 未同时判对样本', '']
    for r in arms['F']:
        if r['both_correct']:
            continue
        case_lines += [
            f"### {r['sample_id']}",
            f"- 真值：{r['label']} / {r['truth_local']}",
            f"- F：{r['verdict']} / {r['local']}，调用 {r['calls']}，"
            f"顺序 {r['order']}，bbox IoU {r['iou_bbox']}，pixel IoU {r['iou_pixel']}",
            f"- report：{r.get('report')}",
            f"- raw final：{(r.get('raw_final') or '')[:2400]}",
            f"- evidence：{json.dumps(r.get('evidence') or [], ensure_ascii=False)}",
            '',
        ]
    (OUT / 'cases.md').write_text('\n'.join(case_lines), encoding='utf-8')

    lines = [
        '# §14.130 结案协议 + 2048 token 60 图回归', '',
        'F 使用 §14.129 的匿名路径、候选裁剪和证据投递；仅修改结案格式协议与深判生成预算。', '',
        '| 组 | 总体 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | 编辑局部弃权 | 未编辑局部对 | 同时判对 | bbox IoU | pixel IoU | 调用 | 耗时s |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',
    ]
    for name in ('main_14_100', '113_2', '127', 'E', 'F'):
        m = metrics[name]
        lines.append(
            f"| {LABELS[name]} | {m['correct']}/60 | {m['abstain']} | "
            f"{m['real_fp']}/24 | {m['fake_detected']}/36 | "
            f"{m['local_tampered']}/18 | {m['local_fp']}/42 | "
            f"{m['local_abstain_edited']}/18 | "
            f"{m['unedited_local_correct']}/42 | {m['both_correct']}/60 | "
            f"{m['iou_bbox']} | {m['iou_pixel']} | {m['calls']} | "
            f"{m['elapsed_s']} |")
    m = metrics['F']
    lines += ['', '## F 五数据集', '',
              '| dataset | 总体 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | 同时判对 | bbox IoU | pixel IoU |',
              '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for ds, dm in a129.per_dataset(arms['F']).items():
        lines.append(
            f"| {ds} | {dm['correct']}/{dm['n']} | {dm['abstain']} | "
            f"{dm['real_fp']}/{dm['real_n']} | {dm['fake_detected']}/{dm['fake_n']} | "
            f"{dm['local_tampered']}/{dm['edited_n']} | "
            f"{dm['local_fp']}/{dm['n'] - dm['edited_n']} | "
            f"{dm['both_correct']}/{dm['n']} | {dm['iou_bbox']} | "
            f"{dm['iou_pixel']} |")
    lines += ['', '## F 行为', '',
              f"- 首调：{m['first_tool_counts']}；单/双/三专家 "
              f"{m['single']}/{m['double']}/{m['triple']}；PIM {m['pim_calls']}",
              f"- 轮次 {m['turns']}，tokens {m['generated_tokens']}，"
              f"截断 {m['truncated_calls']}，重试 {m['format_retries']}，"
              f"format exhausted {len(format_exhausted)}，耗时 {m['elapsed_s']} s",
              f"- runtime failures {runtime_failures}；format exhausted "
              f"{len(format_exhausted)}",
              f"- 相对 E：{changes['F_vs_E'][0]}",
              f"- 相对 §14.127：{changes['F_vs_127'][0]}",
              f"- E → F 截断 {metrics['E']['truncated_calls']}→"
              f"{m['truncated_calls']}，格式重试 {metrics['E']['format_retries']}→"
              f"{m['format_retries']}，format exhausted "
              f"{len(json.loads((E_DIR / 'analysis' / 'summary.json').read_text(encoding='utf-8')).get('format_exhausted', []))}→"
              f"{len(format_exhausted)}；耗时 {metrics['E']['elapsed_s']}→"
              f"{m['elapsed_s']} s",
              '', '## 两张失败样本', '',
              json.dumps(summary['failed2'], ensure_ascii=False, indent=2),
              '', '## 路径审计', '',
              json.dumps(summary['path_audit'], ensure_ascii=False, indent=2),
              '', '## 说明', '',
              '- 历史版本只读；bbox IoU 使用既有口径，pixel IoU 由预测 bbox 栅格化对 mask 计算。',
              '- 完整结论、错例和合入建议见 `conclusion.md`。']
    (OUT / 'report.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(json.dumps({
        'metrics': {name: {k: v for k, v in metrics[name].items()
                           if k != 'first_tool_counts'}
                    for name in ('E', 'F')},
        'changes': {k: v[0] for k, v in changes.items()},
        'format_exhausted': format_exhausted,
    }, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
