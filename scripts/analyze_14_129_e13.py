#!/usr/bin/env python3
"""Prepare the §14.129 13-image anonymous-path comparison (A/B/C/D/E)."""
from __future__ import annotations

import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import scripts.analyze_14_128 as a128

ROOT = Path('/root/autodl-tmp/innovation_project')
E_DIR = ROOT / 'sft_data/deep_base_14129_20261213'
OUT = E_DIR / 'analysis'


def load_e13():
    out = {}
    for record in json.loads((E_DIR / 'E13' / 'records.json').read_text(
            encoding='utf-8')):
        out[record['sample_id']] = {
            'record': record,
            'trace': json.loads(Path(record['trace_path']).read_text(
                encoding='utf-8')),
            'code_root': ROOT,
        }
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    samples = {x['sample_id']: x for x in json.loads(
        (ROOT / 'sft_data/deep_base_14128_20261212' / 'samples_13.json'
         ).read_text(encoding='utf-8'))['samples']}
    arms = {name: a128.load_arm(name) for name in ('A', 'B', 'C', 'D')}
    arms['E'] = load_e13()
    metrics = {name: a128.metrics(arms[name], samples)
               for name in ('A', 'B', 'C', 'D', 'E')}
    rows = {}
    for sid in samples:
        item = {'sample': samples[sid]}
        for name in ('A', 'B', 'C', 'D', 'E'):
            row = next(r for r in metrics[name]['rows']
                       if r['sample_id'] == sid)
            item[name] = row
        item['E_vs_A'] = a128.compare_calls(
            a128.model_calls(arms['A'][sid]['trace']),
            a128.model_calls(arms['E'][sid]['trace']))
        item['E_vs_D'] = a128.compare_calls(
            a128.model_calls(arms['D'][sid]['trace']),
            a128.model_calls(arms['E'][sid]['trace']))
        item['E_local_diff_vs_A'] = a128.local_diff(
            arms['A'][sid]['trace'], arms['E'][sid]['trace'])
        item['E_local_diff_vs_D'] = a128.local_diff(
            arms['D'][sid]['trace'], arms['E'][sid]['trace'])
        rows[sid] = item
    summary = {
        'schema': 'deep_base_14129_e13/1',
        'metrics': {name: {k: v for k, v in metrics[name].items()
                           if k != 'rows'} for name in metrics},
        'rows': rows,
        'path_audit': json.loads((OUT / 'path_audit_E13.json').read_text(
            encoding='utf-8')),
    }
    (OUT / 'E13_summary.json').write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')
    lines = [
        '# §14.129 13 图匿名路径对照（A/B/C/D/E）', '',
        'A 历史 §14.113.2；B 当前 GPU + 历史代码/路径；C 当前代码 + 历史路径；'
        'D §14.127 basename；E §14.129 匿名逻辑路径。13 图仅作路径诊断。', '',
        '| 组 | 总体判对 | 局部 T | 局部 FP | 局部弃权 | 同时判对 | IoU | 调用 | PIM | 轮次 | 耗时s |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',
    ]
    for name in ('A', 'B', 'C', 'D', 'E'):
        m = metrics[name]
        lines.append(
            f"| {name} | {m['correct']}/{m['n']} | {m['local_tampered']} | "
            f"{m['local_fp']} | {m['local_abstain']} | "
            f"{m['both_correct']}/{m['n']} | {m['iou']} | {m['calls']} | "
            f"{m['pim_calls']} | {m['turns']} | {m['elapsed_s']} |")
    lines += ['', '## 逐图', '',
              '| sample | 类别 | 真值 | A | B | C | D | E |',
              '|---|---|---|---|---|---|---|---|']
    for sid, item in rows.items():
        sample = item['sample']
        vals = [f"{item[n]['verdict']}/{item[n]['local']}"
                for n in ('A', 'B', 'C', 'D', 'E')]
        lines.append(f"| `{sid}` | {sample['category']} | {sample['label']}/"
                     f"{sample['truth_local']} | " + ' | '.join(vals) + ' |')
    def divtxt(value):
        if not value:
            return 'none'
        row = value[0]
        return f"call{row.get('call_index')}/{row.get('prompt_kind')}"

    lines += ['', '## E 的首次分歧', '']
    for sid, item in rows.items():
        lines.append(
            f"- `{sid}`：vs A {divtxt(item['E_vs_A'])}；"
            f"vs D {divtxt(item['E_vs_D'])}；"
            f"E 本地 {item['E_local_diff_vs_A'].get('kind')} / "
            f"{item['E_local_diff_vs_D'].get('kind')}")
    lines += ['', '## 匿名路径审计', '',
              '```json',
              json.dumps(summary['path_audit'], ensure_ascii=False, indent=2),
              '```', '',
              '结论与全 60 图结果见 `conclusion.md` / `report.md`（待 60 图完成后补齐）。']
    (OUT / 'E13_report.md').write_text('\n'.join(lines) + '\n',
                                       encoding='utf-8')
    print(json.dumps({k: {x: y for x, y in v.items() if x != 'rows'}
                      for k, v in summary['metrics'].items()},
                     ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
