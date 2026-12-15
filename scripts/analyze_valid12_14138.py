#!/usr/bin/env python3
"""§14.138 12-sample validation comparison A (§14.130) / B (§14.136) / C (§14.138)."""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path('/root/autodl-tmp/innovation_project')
sys.path.insert(0, str(ROOT))
import scripts.analyze_14_138 as a138  # noqa: E402

VALID_DIR = ROOT / 'sft_data/deep_review_delivery_14138_20261215/valid12'
OUT = ROOT / 'sft_data/deep_review_delivery_14138_20261215/analysis'
A_DIR = ROOT / 'sft_data/deep_base_14130_20261214/F60'
B_DIR = ROOT / 'sft_data/deep_review_preserve_coverage_14136_20261215'


def load_records_dir(directory, root=ROOT):
    rows = []
    for batch in ('batch1', 'batch2'):
        for name in ('records.json', 'records.jsonl'):
            p = directory / batch / name
            if not p.exists():
                continue
            if name.endswith('jsonl'):
                rows.extend(json.loads(line) for line in
                            p.read_text(encoding='utf-8').splitlines()
                            if line.strip())
            else:
                rows.extend(json.loads(p.read_text(encoding='utf-8')))
            break
    for r in rows:
        tp = Path(r.get('trace_path') or '')
        if not tp.is_absolute():
            r['trace_path'] = str(root / tp)
    return {r['sample_id']: r for r in rows}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    valid = json.loads((VALID_DIR / 'records.json').read_text(encoding='utf-8'))
    valid = {r['sample_id']: r for r in valid}
    samples = json.loads((ROOT / 'sft_data/deep_review_delivery_14138_20261215/samples_valid12.json').read_text(encoding='utf-8'))['samples']
    samples_order = [s['sample_id'] for s in samples]
    A = load_records_dir(A_DIR, ROOT)
    B = load_records_dir(B_DIR, ROOT)
    c_traces = {}
    for sid in samples_order:
        tp = Path(valid[sid].get('trace_path') or '')
        if not tp.is_absolute():
            tp = ROOT / tp
        c_traces[sid] = json.loads(tp.read_text(encoding='utf-8'))
    # new audits on valid12
    c_rows = [valid[sid] for sid in samples_order]
    delivery_rows, delivery_summary = a138.candidate_delivery_audit(c_rows, c_traces)
    lc_rows, lc_summary = a138.local_closing_audit(c_rows, c_traces, 'C_14_138_valid12')
    num_rows, num_summary = a138.numeric_validation_audit(c_rows, c_traces, 'C_14_138_valid12')
    pim_rows, pim_summary = a138.pim_region_audit(c_rows, c_traces)
    truth = {s['sample_id']: s for s in samples}

    def arm_metrics(arm):
        out = Counter()
        out['elapsed_s'] = 0.0
        for sid in samples_order:
            r = arm[sid]
            t = truth[sid]
            label = t['label']
            local_truth = t['local_manipulation']
            edited = bool(t.get('mask_path'))
            out['n'] += 1
            out['correct'] += int(r.get('verdict') == label)
            out['abstain'] += int(r.get('verdict') == 'Uncertain')
            if label == 'Real':
                out['real_n'] += 1
                out['real_fp'] += int(r.get('verdict') == 'Fake')
            else:
                out['fake_n'] += 1
                out['fake_detected'] += int(r.get('verdict') == 'Fake')
            if edited:
                out['edited_n'] += 1
                out['local_tampered'] += int(r.get('local_manipulation') == 'Tampered')
                out['local_abstain_edited'] += int(
                    r.get('local_manipulation') == 'Uncertain')
            else:
                out['local_fp'] += int(r.get('local_manipulation') == 'Tampered')
                out['unedited_local_correct'] += int(
                    r.get('local_manipulation') == 'Not tampered')
            out['both_correct'] += int(
                r.get('verdict') == label
                and r.get('local_manipulation') == local_truth)
            out['calls'] += len(r.get('executed_order') or [])
            out['pim_calls'] += int('pim' in (r.get('executed_order') or []))
            out['turns'] += int(r.get('model_turns') or 0)
            out['generated_tokens'] += int(r.get('generated_tokens') or 0)
            out['truncated_calls'] += int(r.get('truncated_calls') or 0)
            out['format_retries'] += int(r.get('format_retries') or 0)
            out['protocol_violations'] += int(r.get('protocol_violations') or 0)
            out['elapsed_s'] += float(r.get('elapsed_s') or 0)
        out['elapsed_s'] = round(out['elapsed_s'], 1)
        return dict(out)
    metrics = {'A_14_130': arm_metrics(A), 'B_14_136': arm_metrics(B),
               'C_14_138': arm_metrics(valid)}
    health = {
        'failures': sum(1 for sid in samples_order
                        if not valid[sid].get('verdict')
                        or not valid[sid].get('local_manipulation')),
        'coverage_status_counts': dict(Counter(
            (valid[sid].get('coverage_check') or {}).get('status')
            for sid in samples_order)),
        'halting_reason_counts': dict(Counter(
            valid[sid].get('halting_reason') for sid in samples_order)),
        'evidence_check_status_counts': dict(Counter(
            valid[sid].get('evidence_check_status') for sid in samples_order)),
        'protocol_violations': sum(int(valid[sid].get('protocol_violations') or 0)
                                   for sid in samples_order),
        'final_label_conflicts': sum(
            1 for sid in samples_order
            if valid[sid].get('verdict_validation_failed')
            or (valid[sid].get('local_manipulation') == 'Tampered'
                and valid[sid].get('verdict') != 'Fake')),
        'protocol_permission_mismatches': sum(
            len((valid[sid].get('review_action_permission_audit_summary') or {})
                .get('protocol_permission_mismatches') or [])
            for sid in samples_order),
        'review_conflicts_old_style': sum(
            len((valid[sid].get('review_action_permission_audit_summary') or {})
                .get('old_style_conflict_rounds') or [])
            for sid in samples_order),
    }
    # Curated per-sample typical evidence / MLLM output / LAST CHECK originals.
    typical = []
    for sid in samples_order:
        c = valid[sid]
        tr = c_traces[sid]
        gpt = [t.get('value') or '' for t in tr.get('conversations') or []
               if t.get('from') == 'gpt']
        system_messages = [
            {'index': i, 'text': t.get('value') or ''}
            for i, t in enumerate(tr.get('conversations') or [])
            if t.get('from') == 'user'
            and str(t.get('value') or '').startswith('[System:')]
        typical.append({
            'sample_id': sid,
            'truth': {'label': truth[sid]['label'],
                      'local_manipulation': truth[sid]['local_manipulation']},
            'A_14_130': {'verdict': A[sid].get('verdict'),
                         'local': A[sid].get('local_manipulation'),
                         'order': A[sid].get('executed_order')},
            'B_14_136': {'verdict': B[sid].get('verdict'),
                         'local': B[sid].get('local_manipulation'),
                         'order': B[sid].get('executed_order')},
            'C_14_138': {'verdict': c.get('verdict'),
                         'local': c.get('local_manipulation'),
                         'order': c.get('executed_order'),
                         'trace_path': c.get('trace_path'),
                         'evidence_check': c.get('evidence_check'),
                         'coverage_check': c.get('coverage_check'),
                         'verdict_validation': c.get('verdict_validation')},
            'final_mllm_output': gpt[-1] if gpt else '',
            'last_check_system_messages': system_messages,
            'final_verdict_last_check_checks': (
                (tr.get('final_verdict') or {}).get('last_check_checks') or []),
            'evidence_chain': tr.get('evidence_chain') or [],
        })
    (OUT / 'valid12_typical_evidence.json').write_text(
        json.dumps({'schema': 'deep_review_14138_valid12_typical/1',
                    'samples': typical}, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')
    tmd = ['# §14.138 12 样本典型证据、MLLM 输出与 LAST CHECK 原文', '',
           '完整 trace 位于 `valid12/traces/`；本文件按样本汇总候选强度/请求区域/最终输出/'
           'LAST CHECK 原文。', '']
    for item in typical:
        tmd += [f"## {item['sample_id']}", '',
                f"- truth: {item['truth']['label']}/{item['truth']['local_manipulation']}",
                f"- A: {item['A_14_130']['verdict']}/{item['A_14_130']['local']}",
                f"- B: {item['B_14_136']['verdict']}/{item['B_14_136']['local']}",
                f"- C: {item['C_14_138']['verdict']}/{item['C_14_138']['local']} "
                f"order={item['C_14_138']['order']} "
                f"evidence_check={(item['C_14_138']['evidence_check'] or {}).get('status')}",
                '', '### 证据链摘要（候选强度 / PIM 请求区域）', '', '```json']
        ev_summary = []
        for tok in item['evidence_chain']:
            ev_summary.append({
                'source': tok.get('source'),
                'evidence_id': tok.get('evidence_id'),
                'raw_metric': tok.get('raw_metric'),
                'candidate_regions': [{
                    'candidate_id': cd.get('candidate_id'),
                    'bbox_normalized_1000': cd.get('bbox_normalized_1000'),
                    'sources': cd.get('sources'),
                    'mean_response': cd.get('mean_response'),
                    'reliability': cd.get('reliability'),
                    'strong_candidate': cd.get('strong_candidate'),
                    'strength_basis': cd.get('strength_basis'),
                    'per_source': {k: {kk: vv for kk, vv in v.items() if kk in (
                        'mean_response', 'reliability', 'response_band',
                        'reliability_band', 'strong_candidate', 'strength_basis',
                        'evidence_id')} for k, v in (cd.get('per_source') or {}).items()},
                    'overlap': cd.get('overlap'),
                } for cd in (tok.get('candidate_regions') or [])],
                'pim_region_check': tok.get('pim_region_check'),
            })
        tmd += [json.dumps(ev_summary, ensure_ascii=False, indent=2)[:6000],
                '```', '', '### 最终 MLLM 输出', '', '```text',
                item['final_mllm_output'][:6000], '```', '']
        if item['last_check_system_messages']:
            tmd += ['### LAST CHECK / 系统纠正原文', '']
            for msg in item['last_check_system_messages']:
                tmd += [f"message[{msg['index']}]", '```text',
                        msg['text'][:5000], '```', '']
    (OUT / 'valid12_typical_cases.md').write_text('\n'.join(tmd) + '\n',
                                                   encoding='utf-8')

    per = []
    for sid in samples_order:
        c = valid[sid]; a = A[sid]; b = B[sid]
        tr = truth[sid]
        c_audit = (c.get('candidate_adoption_audit_summary') or {})
        c_review = c.get('review_action_permission_audit_summary') or {}
        # local closing checks from trace
        c_trace = c_traces[sid]
        local_checks = [x for x in (c_trace.get('final_verdict') or {}).get(
            'last_check_checks') or [] if x.get('kind') == 'local_closing']
        token_pim = next((t for t in c_trace.get('evidence_chain') or []
                          if t.get('source') == 'pim_expert'), None)
        pim_check = (token_pim or {}).get('pim_region_check')
        per.append({
            'sample_id': sid,
            'truth_label': tr['label'],
            'truth_local': tr['local_manipulation'],
            'A_14_130': {'verdict': a.get('verdict'),
                  'local': a.get('local_manipulation'),
                  'order': a.get('executed_order'),
                  'calls': a.get('expert_calls'),
                  'turns': a.get('model_turns')},
            'B_14_136': {'verdict': b.get('verdict'),
                  'local': b.get('local_manipulation'),
                  'order': b.get('executed_order'),
                  'calls': b.get('expert_calls'),
                  'turns': b.get('model_turns')},
            'C_14_138': {'verdict': c.get('verdict'),
                  'local': c.get('local_manipulation'),
                  'order': c.get('executed_order'),
                  'first_tool': c.get('first_tool'),
                  'calls': c.get('expert_calls'),
                  'turns': c.get('model_turns'),
                  'pim_called': c.get('pim_called'),
                  'pim_region_check': pim_check,
                  'coverage': (c.get('coverage_check') or {}).get('status'),
                  'evidence_check': c.get('evidence_check'),
                  'evidence_check_status': c.get('evidence_check_status'),
                  'local_closing_checks': local_checks,
                  'candidate_adoption_audit_summary': c_audit,
                  'review_action_permission_audit_summary': c_review,
                  'verdict_validation': c.get('verdict_validation', {}).get('status') if isinstance(c.get('verdict_validation'), dict) else None,
                  'protocol_violations': c.get('protocol_violations'),
                  'format_retries': c.get('format_retries'),
                  'elapsed_s': c.get('elapsed_s'),
                  'report': c.get('report'),
                  'trace_path': c.get('trace_path'),
                  'A_matches_C_verdict_local': (a.get('verdict'), a.get('local_manipulation')) == (c.get('verdict'), c.get('local_manipulation')),
                  'B_matches_C_verdict_local': (b.get('verdict'), b.get('local_manipulation')) == (c.get('verdict'), c.get('local_manipulation')),
                  }}
        )
    summary = {
        'schema': 'deep_review_14138_valid12/1',
        'n': len(per),
        'metrics': metrics,
        'health': health,
        'delivery': delivery_summary,
        'local_closing': lc_summary,
        'numeric': num_summary,
        'pim_region': {k: v for k, v in pim_summary.items() if k != 'rows'},
        'per_sample': per,
        'C_vs_A_changed': [r['sample_id'] for r in per
                           if not r['C_14_138']['A_matches_C_verdict_local']],
        'C_vs_B_changed': [r['sample_id'] for r in per
                           if not r['C_14_138']['B_matches_C_verdict_local']],
    }
    (OUT / 'valid12_comparison.json').write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    a138.write_csv(OUT / 'valid12_delivery_rows.csv', delivery_rows)
    a138.write_csv(OUT / 'valid12_pim_rows.csv', pim_rows)
    # markdown
    md = ['# §14.138 12-sample validation', '',
          '## 三组汇总', '',
          '| 指标 | A §14.130 | B §14.136 | C §14.138 |',
          '|---|---:|---:|---:|']
    for key in ('correct', 'abstain', 'real_fp', 'fake_detected',
                'local_tampered', 'local_fp', 'local_abstain_edited',
                'unedited_local_correct', 'both_correct', 'calls',
                'pim_calls', 'turns', 'generated_tokens',
                'truncated_calls', 'format_retries', 'protocol_violations',
                'elapsed_s'):
        md.append(f"| {key} | {metrics['A_14_130'].get(key)} | "
                  f"{metrics['B_14_136'].get(key)} | **{metrics['C_14_138'].get(key)}** |")
    md += ['', '## 逐样本', '',
           '| sample | truth | A | B | C | order | pim | local_closing# | evidence_check |',
          '|---|---|---|---|---|---|---|---|---|']
    for r in per:
        c = r['C_14_138']
        md.append('| ' + ' | '.join(str(x) for x in [
            r['sample_id'], f"{r['truth_label']}/{r['truth_local']}",
            f"{r['A_14_130']['verdict']}/{r['A_14_130']['local']}",
            f"{r['B_14_136']['verdict']}/{r['B_14_136']['local']}",
            f"{c['verdict']}/{c['local']}",
            '>'.join(c.get('order') or []),
            str(c.get('pim_called')),
            str(len(c.get('local_closing_checks') or [])),
            str(c.get('evidence_check_status')),
        ]) + ' |')
    md += ['', '## summary', '```json',
           json.dumps({k: v for k, v in summary.items() if k != 'per_sample'},
                      ensure_ascii=False, indent=2), '```']
    (OUT / 'valid12_comparison.md').write_text('\n'.join(md) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in summary.items() if k != 'per_sample'},
                     ensure_ascii=False, indent=2)[:6000])


if __name__ == '__main__':
    main()
