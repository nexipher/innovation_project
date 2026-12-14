#!/usr/bin/env python3
"""Compare four known §14.130 review-conflict samples before/after §14.135."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path('/root/autodl-tmp/innovation_project')
NEW_DIR = ROOT / 'sft_data/deep_review_protocol_14135_20261214/conflict4'
OLD_DIR = ROOT / 'sft_data/deep_base_14130_20261214/F60'
OUT = ROOT / 'sft_data/deep_review_protocol_14135_20261214/analysis'
WANT = [
    'mnw__Real__DIV2K_valid_HR__0808__q95',
    'columbia__canong3_canonxt_sub_15__authentic',
    'eb_gen_016_letter_style_real__original',
    'eb_gen_024_cat__original',
]


def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def load_records(directory, batches=('batch1', 'batch2')):
    rows = []
    for batch in batches:
        p = directory / batch / 'records.json'
        if p.exists():
            rows.extend(load_json(p))
    return {row['sample_id']: row for row in rows}


def resolve_trace(record):
    p = Path(record.get('trace_path') or '')
    return p if p.is_absolute() else ROOT / p


def trace_summary(record, old=False):
    trace = load_json(resolve_trace(record))
    meta = trace.get('metadata') or {}
    verdict = trace.get('final_verdict') or {}
    model_calls = meta.get('model_calls') or []
    review_messages = []
    for index, turn in enumerate(trace.get('conversations') or []):
        value = turn.get('value') or ''
        if turn.get('from') != 'user':
            continue
        if not any(marker in value for marker in (
                'LAST CHECK', '最终裁决一致性校验')):
            continue
        next_assistant = None
        next_protocol = None
        for j in range(index + 1, len(trace.get('conversations') or [])):
            if trace['conversations'][j].get('from') == 'gpt':
                next_assistant = trace['conversations'][j].get('value')
                break
        if next_assistant is not None:
            # Find the next model_call whose raw_output matches the assistant turn.
            for call in model_calls:
                if (call.get('raw_output') or '') == next_assistant:
                    next_protocol = call.get('protocol_mode')
                    break
        review_messages.append({
            'conversation_index': index,
            'message': value,
            'next_assistant_excerpt': (next_assistant or '')[:1200],
            'next_protocol_mode': next_protocol,
        })
    audit = verdict.get('review_action_permission_audit') or {}
    candidate_audit = verdict.get('candidate_adoption_audit') or {}
    return {
        'sample_id': record['sample_id'],
        'label': record.get('label'),
        'truth_local': 'Tampered' if record.get('mask_path') else 'Not tampered',
        'verdict': record.get('verdict'),
        'local_manipulation': record.get('local_manipulation'),
        'executed_order': record.get('executed_order'),
        'untried_experts_not_in_executed_order': [
            tool for tool in ('probe', 'trufor', 'pim')
            if tool not in (record.get('executed_order') or [])],
        'expert_calls': record.get('expert_calls'),
        'model_turns': record.get('model_turns'),
        'elapsed_s': record.get('elapsed_s'),
        'last_check_checks': record.get('last_check_checks') or [],
        'model_call_protocol_modes': [
            {'turn': c.get('turn'), 'attempt': c.get('attempt'),
             'protocol_mode': c.get('protocol_mode'),
             'valid': c.get('valid'),
             'raw_excerpt': (c.get('raw_output') or '')[:500]}
            for c in model_calls],
        'review_messages': review_messages,
        'review_action_permission_audit': audit,
        'candidate_adoption_audit_summary': candidate_audit.get('summary') or {},
        'report': record.get('report'),
        'trace_path': record.get('trace_path'),
        'old': old,
    }


def main():
    new = load_records(NEW_DIR, ('',))
    old = load_records(OLD_DIR, ('batch1', 'batch2'))
    rows = []
    for sid in WANT:
        rows.append({
            'sample_id': sid,
            'old': trace_summary(old[sid], old=True),
            'new': trace_summary(new[sid], old=False),
        })
    failures_path = NEW_DIR / 'failures.json'
    failures = load_json(failures_path) if failures_path.exists() else []
    payload = {
        'schema': 'deep_review_14135_conflict4/1',
        'samples': rows,
        'failures': failures,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'conflict4_comparison.json').write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')
    lines = ['# §14.135 四张已知动作权限冲突样本：修改前后对照', '']
    for item in rows:
        o, n = item['old'], item['new']
        lines += [
            f"## {item['sample_id']}",
            '',
            f"- 真值：{o['label']} / {o['truth_local']}",
            f"- 旧 §14.130：`{o['verdict']} / {o['local_manipulation']}`，调用 `{o['executed_order']}`，"
            f"未出现在最终执行序列的专家：`{o.get('untried_experts_not_in_executed_order')}`，"
            f"{o['expert_calls']} 次专家调用，{o['model_turns']} 轮，{o['elapsed_s']} s",
            f"- 新 §14.135：`{n['verdict']} / {n['local_manipulation']}`，调用 `{n['executed_order']}`，"
            f"未出现在最终执行序列的专家：`{n.get('untried_experts_not_in_executed_order')}`，"
            f"{n['expert_calls']} 次专家调用，{n['model_turns']} 轮，{n['elapsed_s']} s",
            f"- 旧版触发检查：{json.dumps([{k: c.get(k) for k in ('turn','kind','issues','candidate_ids','after_check','cited_tools') if c.get(k) is not None} for c in o.get('last_check_checks', [])], ensure_ascii=False)}",
            '',
            '### 旧版复核路径 / protocol_mode',
            '',
        ]
        for msg in o['review_messages']:
            lines += [
                f"- 复核消息 #{msg['conversation_index']}（下轮 `protocol_mode={msg['next_protocol_mode']}`）：",
                '```text', msg['message'][:1800], '```',
                f"- 紧随其后的模型输出（节选）：`{msg['next_assistant_excerpt'][:500]}`",
            ]
        lines += ['', '### 新版统一复核权限 / 响应', '']
        rounds = (n.get('review_action_permission_audit') or {}).get('rounds') or []
        if not rounds:
            lines.append('- 本轮未触发复核。')
        for rr in rounds:
            lines += [
                f"- 复核轮 #{rr.get('review_round_id')}（feedback_turn={rr.get('feedback_turn')}）：",
                f"  - 类型：{rr.get('review_types')}；权限：{rr.get('permission')}",
                f"  - 模型实际：`model_action={rr.get('model_action')}`，`model_protocol_mode={rr.get('model_protocol_mode')}`，"
                f"called_tools={rr.get('called_tools')}，judgment_after_review={rr.get('judgment_after_review')}，"
                f"new_evidence_added_after_review={rr.get('new_evidence_added_after_review')}",
                '  - 实际复核反馈原文：',
                '```text', str(rr.get('feedback_text') or '')[:2400], '```',
            ]
            attempts = rr.get('model_attempts') or []
            if attempts:
                last = attempts[-1]
                lines.append(
                    f"  - 模型响应原文（turn {last.get('turn')}）："
                    f"`{(last.get('raw_output') or '')[:600]}`")
        old_modes = [m['protocol_mode'] for m in o['model_call_protocol_modes']]
        new_modes = [m['protocol_mode'] for m in n['model_call_protocol_modes']]
        lines += [
            '',
            f"- protocol_mode 序列：旧 `{old_modes}` → 新 `{new_modes}`",
            f"- 新旧模型调用 protocol/尝试：旧 {len(o['model_call_protocol_modes'])} 次；"
            f"新 {len(n['model_call_protocol_modes'])} 次",
            '',
        ]
    (OUT / 'conflict4_comparison.md').write_text(
        '\n'.join(lines) + '\n', encoding='utf-8')
    print(json.dumps({'failures': failures, 'samples': [
        {'sample_id': i['sample_id'],
         'old': [i['old']['verdict'], i['old']['local_manipulation'], i['old']['executed_order']],
         'new': [i['new']['verdict'], i['new']['local_manipulation'], i['new']['executed_order']],
         'new_reviews': [
             {'types': r.get('review_types'), 'permission': r.get('permission'),
              'model_action': r.get('model_action'),
              'protocol': r.get('model_protocol_mode')}
             for r in ((i['new'].get('review_action_permission_audit') or {}).get('rounds') or [])]}
        for i in rows]}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
