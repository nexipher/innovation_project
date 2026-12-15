#!/usr/bin/env python3
"""§14.136: compare 12 representative samples across §14.130/§14.135/§14.136."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path('/root/autodl-tmp/innovation_project')
sys.path.insert(0, str(ROOT))
from utils.parser import Parser

A_ROOT = ROOT
A_DIR = ROOT / 'sft_data/deep_base_14130_20261214/F60'
B_ROOT = Path('/root/autodl-tmp/innovation_project_baseline60/ref_14135_data')
B_DIR = B_ROOT / 'sft_data/deep_review_protocol_14135_20261214'
NEW_DIR = ROOT / 'sft_data/deep_review_preserve_coverage_14136_20261215'
OUT = NEW_DIR / 'analysis'
VALID12 = [s['sample_id'] for s in json.loads(
    (NEW_DIR / 'samples_valid12.json').read_text(encoding='utf-8'))['samples']]


def load_batches(directory):
    rows = {}
    for b in ('batch1', 'batch2'):
        p = directory / b / 'records.json'
        if p.exists():
            for r in json.loads(p.read_text(encoding='utf-8')):
                rows[r['sample_id']] = r
    return rows


def trace_path(record, root):
    p = Path(record.get('trace_path') or '')
    return p if p.is_absolute() else root / p


def parse_first_verdict(trace):
    calls = (trace.get('metadata') or {}).get('model_calls') or []
    for c in calls:
        raw = c.get('raw_output') or ''
        v = Parser.parse_verdict(raw) or {}
        if v.get('verdict'):
            return {
                'turn': c.get('turn'),
                'protocol_mode': c.get('protocol_mode'),
                'verdict': v.get('verdict'),
                'local_manipulation': v.get('local_manipulation'),
                'certainty': v.get('certainty'),
                'report': v.get('report'),
                'synthesis': v.get('synthesis'),
                'raw_output': raw,
            }
    return {}


def map_protocols(trace):
    calls = (trace.get('metadata') or {}).get('model_calls') or []
    valid = [c for c in calls if c.get('valid')]
    by_raw = {}
    for c in valid:
        by_raw.setdefault(c.get('raw_output') or '', []).append(c)
    out = {}
    for i, turn in enumerate(trace.get('conversations') or []):
        if turn.get('from') == 'gpt':
            matched = (by_raw.get(turn.get('value') or '') or [None])[0]
            out[i] = (matched or {}).get('protocol_mode')
    return out


def raw_candidates(trace):
    for token in reversed(trace.get('evidence_chain') or []):
        if isinstance(token.get('candidate_regions'), list):
            out = []
            for c in token.get('candidate_regions') or []:
                if not isinstance(c, dict):
                    continue
                if c.get('bbox_normalized_1000') == [0, 0, 1000, 1000]:
                    continue
                per = c.get('per_source') or {}
                tf = per.get('trufor') or {}
                pim = per.get('pim') or {}
                sources = list(c.get('sources') or [])
                tf_mean = tf.get('mean_response')
                tf_rel = tf.get('reliability')
                if 'trufor' in sources and not tf:
                    tf_mean = c.get('mean_response')
                    tf_rel = c.get('reliability')
                pim_mean = pim.get('mean_response')
                if pim_mean is None and 'pim' in sources and 'trufor' not in sources:
                    pim_mean = c.get('mean_response')
                strong = bool(
                    isinstance(tf_mean, (int, float)) and tf_mean >= 0.75
                    and isinstance(tf_rel, (int, float)) and tf_rel >= 0.60
                    or (isinstance(pim_mean, (int, float)) and pim_mean >= 0.90))
                out.append({
                    'candidate_id': c.get('candidate_id'),
                    'bbox_normalized_1000': c.get('bbox_normalized_1000'),
                    'sources': sources,
                    'trufor_region_response': tf_mean,
                    'trufor_region_reliability': tf_rel,
                    'pim_region_response': pim_mean,
                    'is_strong_candidate': strong,
                })
            return out
    return []


def arm_info(record, root):
    trace = json.loads(trace_path(record, root).read_text(encoding='utf-8'))
    fv = trace.get('final_verdict') or {}
    first = parse_first_verdict(trace)
    audit = fv.get('review_action_permission_audit') or {}
    review_audit = fv.get('candidate_adoption_audit') or {}
    reviews = []
    if audit.get('rounds'):
        for rr in audit['rounds']:
            reviews.append({
                'source': 'review_action_permission_audit',
                'review_round_id': rr.get('review_round_id'),
                'feedback_turn': rr.get('feedback_turn'),
                'review_types': rr.get('review_types') or [
                    e.get('kind') for e in rr.get('review_entries') or []],
                'issues': [i for e in rr.get('review_entries') or []
                           for i in (e.get('issues') or [])],
                'permission': rr.get('permission') or {},
                'feedback_text': rr.get('feedback_text'),
                'model_action': rr.get('model_action'),
                'model_protocol_mode': rr.get('model_protocol_mode'),
                'model_verdict': rr.get('model_verdict'),
                'model_local_manipulation': rr.get('model_local_manipulation'),
                'model_reasoning': rr.get('model_reasoning'),
                'model_report': rr.get('model_report'),
                'model_synthesis': rr.get('model_synthesis'),
                'model_output': rr.get('model_output'),
                'model_calls_requested': rr.get('model_calls_requested') or [],
                'called_tools': rr.get('called_tools') or [],
                'judgment_after_review': rr.get('judgment_after_review'),
                'new_evidence_added_after_review': rr.get(
                    'new_evidence_added_after_review'),
                'refused_attempts': rr.get('refused_attempts') or [],
            })
    else:
        # §14.130 main traces: derive per review message from conversations and
        # exact raw-output protocol mapping.
        conv = trace.get('conversations') or []
        protocols = map_protocols(trace)
        for idx, turn in enumerate(conv):
            if turn.get('from') != 'user':
                continue
            val = turn.get('value') or ''
            if 'LAST CHECK' not in val:
                continue
            next_idx = next((j for j in range(idx + 1, len(conv))
                             if conv[j].get('from') == 'gpt'), None)
            next_raw = (conv[next_idx].get('value') if next_idx is not None else '') or ''
            nv = Parser.parse_verdict(next_raw) or {}
            is_call = bool(Parser.executable_calls(next_raw, {'probe', 'trufor', 'pim'}))
            reviews.append({
                'source': 'main_trace_conversations',
                'feedback_turn': idx,
                'review_types': [
                    k for k, marker in (
                        ('closing_consistency', '结案一致性复核'),
                        ('local_closing', '局部结案复核'),
                        ('closing_gap', '结案补测复核'),
                        ('coverage_review', '证据覆盖复核'),
                        ('candidate_exclusion', 'Not tampered 候选复核'))
                    if marker in val],
                'permission': {
                    'protocol_mode': protocols.get(next_idx),
                    'retest_allowed': (protocols.get(next_idx) != 'final') if next_idx is not None else None,
                    'allowed_tools': [],
                    'note': 'main has no permission audit; inferred from next gpt protocol',
                },
                'feedback_text': val,
                'model_action': 'retest' if is_call else 'rewrite_verdict',
                'model_protocol_mode': protocols.get(next_idx),
                'model_verdict': nv.get('verdict'),
                'model_local_manipulation': nv.get('local_manipulation'),
                'model_reasoning': Parser.parse_reasoning(next_raw) or '',
                'model_report': nv.get('report'),
                'model_synthesis': nv.get('synthesis'),
                'model_output': next_raw,
                'called_tools': [n for n, _ in Parser.executable_calls(
                    next_raw, {'probe', 'trufor', 'pim'})],
            })
    cand_summary = review_audit.get('summary') or {}
    candidates = review_audit.get('candidates') or raw_candidates(trace)
    return {
        'final': {
            'verdict': record.get('verdict'),
            'local_manipulation': record.get('local_manipulation'),
            'executed_order': record.get('executed_order') or [],
            'expert_calls': record.get('expert_calls'),
            'model_turns': record.get('model_turns'),
            'elapsed_s': record.get('elapsed_s'),
            'report': record.get('report'),
            'synthesis': record.get('synthesis'),
            'coverage_check': (record.get('coverage_check') or {}).get('status'),
            'joint_verdict_issues': record.get('joint_verdict_issues'),
        },
        'first_verdict': first,
        'last_check_checks': record.get('last_check_checks') or [],
        'reviews': reviews,
        'model_call_protocols': [
            {'turn': c.get('turn'), 'protocol_mode': c.get('protocol_mode'),
             'valid': c.get('valid')}
            for c in (trace.get('metadata') or {}).get('model_calls') or []],
        'candidate_audit_summary': cand_summary,
        'candidates': candidates,
        'audit_present': bool(audit and audit.get('rounds')),
        'trace_path': str(trace_path(record, root)),
    }


def check_main_wording(feedback):
    text = feedback or ''
    return {
        'has_135_generic_footer': '本轮允许的动作：' in text,
        'has_135_choose_footer': '你可以自主选择补测' in text,
        'has_main_coverage_call': (
            '请先调用其中一位' in text or '请先输出一个局部 <call_x> 再结案' in text),
        'has_main_candidate_call': '若需要补测，只输出一个 <call_x>' in text,
        'has_main_closing_gap': '若要补测：只输出一个对应的 <call_x>' in text,
        'has_main_local_closing': '请按最新工具状态重写结案文本' in text,
        'mentions_call_tag': '<call_' in text or '<call_x>' in text,
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    a_rec = load_batches(A_DIR)
    b_rec = load_batches(B_DIR)
    c_rec = {}
    for b in ('valid12',):
        p = NEW_DIR / b / 'records.json'
        if p.exists():
            for r in json.loads(p.read_text(encoding='utf-8')):
                c_rec[r['sample_id']] = r
    result = {'schema': 'deep_review_14136_valid12/1', 'samples': []}
    for sid in VALID12:
        item = {'sample_id': sid}
        for arm, recs, root in (('A_14_130', a_rec, A_ROOT),
                                ('B_14_135', b_rec, B_ROOT),
                                ('C_14_136', c_rec, ROOT)):
            rec = recs.get(sid)
            if rec:
                info = arm_info(rec, root)
                info['truth'] = {
                    'label': rec.get('label'),
                    'local': 'Tampered' if rec.get('mask_path') else 'Not tampered',
                    'dataset': rec.get('dataset'),
                }
                for rv in info['reviews']:
                    rv['wording_check'] = check_main_wording(
                        rv.get('feedback_text'))
                item[arm] = info
            else:
                item[arm] = None
        result['samples'].append(item)
    (OUT / 'valid12_comparison.json').write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')

    lines = [
        '# §14.136 十二张代表样本三版本对照（§14.130 / §14.135 / §14.136）', '',
        'A=§14.130 正式基线；B=§14.135 统一权限实验；C=§14.136 当前版本。'
        '每例保留首次结案、复核触发/反馈原文/权限、模型补测或重写选择、'
        '调用路径、最终标签与候选审计；B/C 复核来自 audit，A 从 trace '
        'conversations+model_calls 精确映射重建。', '']
    for item in result['samples']:
        sid = item['sample_id']
        truth = (item.get('C_14_136') or {}).get('truth') or {}
        lines += [f"## {sid}", '',
                  f"- 真值：{truth.get('label')} / {truth.get('local')} "
                  f"({truth.get('dataset')})"]
        for arm in ('A_14_130', 'B_14_135', 'C_14_136'):
            a = item.get(arm)
            if not a:
                lines.append(f'- {arm}: 未找到记录')
                continue
            f = a['final']
            fv = a.get('first_verdict') or {}
            lines.append(
                f"- **{arm}** 最终 `{f.get('verdict')}/{f.get('local_manipulation')}`；"
                f"调用 `{'>'.join(f.get('executed_order') or [])}`；"
                f"{f.get('expert_calls')} 专家/{f.get('model_turns')} 轮/"
                f"{f.get('elapsed_s')}s；首次结案 "
                f"`{fv.get('verdict')}/{fv.get('local_manipulation')}` "
                f"(turn {fv.get('turn')}, {fv.get('protocol_mode')})；"
                f"coverage={f.get('coverage_check')}")
            if a.get('reviews'):
                for i, rv in enumerate(a['reviews']):
                    perm = rv.get('permission') or {}
                    lines.append(
                        f"  - 复核#{i} {rv.get('review_types')} "
                        f"issues={rv.get('issues')} protocol={perm.get('protocol_mode')} "
                        f"allows_retest={perm.get('retest_allowed')} "
                        f"allowed_tools={perm.get('allowed_tools')} → "
                        f"model_action=`{rv.get('model_action')}` "
                        f"model_proto=`{rv.get('model_protocol_mode')}` "
                        f"called={rv.get('called_tools')} "
                        f"after=`{rv.get('model_verdict')}/{rv.get('model_local_manipulation')}` "
                        f"judgment={rv.get('judgment_after_review')} "
                        f"new_evidence={rv.get('new_evidence_added_after_review')}")
                    fb = rv.get('feedback_text') or ''
                    lines += ['    ```text', fb[:2600], '```']
                    reason = rv.get('model_reasoning') or ''
                    if reason:
                        lines += ['    模型理由（reasoning 原文节选）:', '    ```text',
                                  reason[:1200], '    ```']
            else:
                lines.append('  - 无 LAST CHECK 复核')
            lines.append(
                f"  - 候选审计摘要：{json.dumps(a.get('candidate_audit_summary') or {}, ensure_ascii=False)[:900]}")
            if a.get('candidates'):
                lines += ['  - 候选：', '    | cid | bbox | strong | tf resp/rel | pim | sources |',
                          '    |---|---|---|---|---|---|']
                for c in a['candidates']:
                    lines.append(
                        f"    | {c.get('candidate_id')} | {c.get('bbox_normalized_1000')} | "
                        f"{c.get('is_strong_candidate')} | "
                        f"{c.get('trufor_region_response')}/{c.get('trufor_region_reliability')} | "
                        f"{c.get('pim_region_response')} | {c.get('sources') or c.get('expert_sources')} |")
        lines.append('')
    (OUT / 'valid12_comparison.md').write_text(
        '\n'.join(lines) + '\n', encoding='utf-8')
    print(json.dumps({
        'samples': len(result['samples']),
        'with_C': sum(bool(x.get('C_14_136')) for x in result['samples']),
        'out': str(OUT),
    }, ensure_ascii=False))


if __name__ == '__main__':
    main()
