#!/usr/bin/env python3
"""Compare §14.136 actual review prompt_text with main (§14.130) wording."""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path('/root/autodl-tmp/innovation_project')
NEW = ROOT / 'sft_data/deep_review_preserve_coverage_14136_20261215'
OUT = NEW / 'analysis'

FINAL_FORBIDDEN = ('<call_x>', '<call_', '只输出一个', '请先调用',
                   '请先输出一个', '若需要补测', '若要补测', '请先做一次补测',
                   '你可以自主选择补测', '若这次测量可能改变')
MAIN_MARKERS = {
    'coverage_review': ('以下分项、总体标签关系或措辞没有得到本会话的测量支持',
                        '请保留由证据支持的总体结论'),
    'candidate_exclusion': ('Not tampered 候选复核',
                            '若需要补测，只输出一个 <call_x>'),
    'closing_gap': ('结案补测复核', '若要补测：只输出一个对应的 <call_x>'),
    'closing_consistency': ('结案一致性复核', '只输出一个对应的 '),
    'local_closing': ('局部结案复核',),
}
GENERIC_135 = ('本轮允许的动作：', '你可以自主选择补测')


def load_records():
    rows = []
    for b in ('batch1', 'batch2'):
        p = NEW / b / 'records.json'
        if p.exists():
            rows.extend(json.loads(p.read_text(encoding='utf-8')))
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    summary = Counter()
    for rec in load_records():
        trace = json.loads((ROOT / rec['trace_path']).read_text(encoding='utf-8'))
        fv = trace.get('final_verdict') or {}
        audit = fv.get('review_action_permission_audit') or {}
        calls = (trace.get('metadata') or {}).get('model_calls') or []
        for rr in audit.get('rounds') or []:
            perm = rr.get('permission') or {}
            types = rr.get('review_types') or [
                e.get('kind') for e in rr.get('review_entries') or []]
            fb = rr.get('feedback_text') or ''
            turn = rr.get('model_response_turn')
            matched = [c for c in calls if c.get('turn') == turn]
            valid_matched = [c for c in matched if c.get('valid')]
            call = (valid_matched or matched or [{}])[-1]
            prompt = call.get('prompt_text') or ''
            proto = perm.get('protocol_mode')
            category = None
            if proto == 'final':
                category = 'final_rewrite_only'
                forbidden = [x for x in FINAL_FORBIDDEN if x in fb]
                summary['final_forbidden_violations'] += bool(forbidden)
                summary['final_rounds'] += 1
            elif 'local_closing' in types:
                category = 'normal_local_closing_adapted'
                summary['normal_local_closing_rounds'] += 1
                if any('跳过局部调查' in fb or '无法实质解决剩余疑点' in fb
                       for _ in [0]):
                    summary['normal_local_closing_has_skip_reason_req'] += 1
                if ('请按最新工具状态重写结案文本' in fb
                        or '未调用或未测量' in fb or '候选未达到强档' in fb):
                    summary['normal_local_closing_keeps_main_corrections'] += 1
            else:
                category = 'normal_main_preserved'
                summary['normal_main_preserved_rounds'] += 1
                markers = []
                for k in types:
                    markers.extend(MAIN_MARKERS.get(k, ()))
                if markers and all(m in fb for m in markers):
                    summary['normal_main_markers_present'] += 1
                else:
                    # multiple notes: marker may exist in merged text; record
                    # per-kind fallback below.
                    pass
            if any(g in fb for g in GENERIC_135):
                summary['generic_135_footer_violations'] += 1
            summary['total_rounds'] += 1
            rows.append({
                'sample_id': rec['sample_id'],
                'review_round_id': rr.get('review_round_id'),
                'review_types': types,
                'permission_protocol_mode': proto,
                'model_protocol_mode': rr.get('model_protocol_mode'),
                'model_action': rr.get('model_action'),
                'prompt_turn': turn,
                'prompt_chars': len(prompt),
                'prompt_sha256': hashlib.sha256(
                    prompt.encode('utf-8')).hexdigest()[:16] if prompt else None,
                'feedback_in_prompt_text': bool(fb and fb in prompt),
                'wording_category': category,
                'feedback_text': fb,
                'prompt_tail': prompt[-1200:],
                'main_markers_present': {
                    k: all(m in fb for m in MAIN_MARKERS.get(k, ()))
                    for k in types if k in MAIN_MARKERS},
                'generic_135_violation': any(g in fb for g in GENERIC_135),
            })
    # system prompt comparison
    sys_hashes = {}
    for arm, p in (
            ('A_14_130', ROOT / 'sft_data/deep_base_14130_20261214/F60/batch1/run_meta.json'),
            ('C_14_136', NEW / 'batch1/run_meta.json')):
        text = None
        chars = sha = None
        if p.exists():
            m = json.loads(p.read_text(encoding='utf-8'))
            chars = (m.get('prompt') or {}).get('chars')
            sha = (m.get('prompt') or {}).get('sha256')
            text = (m.get('prompt') or {}).get('text')
        if not text and arm == 'A_14_130':
            tp = ROOT / 'sft_data/deep_base_14130_20261214/prompt_deep.txt'
            if tp.exists():
                text = tp.read_text(encoding='utf-8')
                chars = len(text)
                sha = hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]
        if not text and arm == 'C_14_136':
            tp = NEW / 'batch1/prompt_deep.txt'
            if tp.exists():
                text = tp.read_text(encoding='utf-8')
                chars = len(text)
                sha = hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]
        sys_hashes[arm] = {
            'chars': chars,
            'sha256': sha,
            'text_sha256': hashlib.sha256(text.encode('utf-8')).hexdigest()
            if text else None,
        }
    payload = {
        'schema': 'deep_review_14136_prompt_text_audit/1',
        'summary': dict(summary),
        'system_prompt': sys_hashes,
        'rounds': rows,
        'notes': [
            'normal coverage_review/closing_gap/candidate_exclusion/closing_consistency 使用 main 原文，未使用 §14.135 action-free 覆盖文案或通用允许动作结尾。',
            'normal local_closing（main 旧 status_rewrite_pending 会强制 final）仅在与其他允许补测复核合并/候选强度实质复核时改为 normal；保留全部 main 修正，并补充可用工具与跳过调查理由要求。',
            'final 权限反馈全部不含调用提示/标签。',
        ],
    }
    (OUT / 'prompt_text_audit.json').write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    lines = ['# §14.136 正常/最终复核 prompt_text 对照', '',
             '## 汇总', '', '```json',
             json.dumps(dict(summary), ensure_ascii=False, indent=2), '```', '',
             '## 系统 prompt 对照', '', '```json',
             json.dumps(sys_hashes, ensure_ascii=False, indent=2), '```', '',
             '## 分类计数（按轮）', '',
             str(dict(Counter(r['wording_category'] for r in rows))), '',
             '## 实际反馈分类样例', '']
    seen = set()
    for r in rows:
        key = (r['wording_category'], '+'.join(r['review_types']))
        if key in seen:
            continue
        seen.add(key)
        lines += [f"### {r['sample_id']} {r['review_types']} "
                  f"({r['wording_category']}, {r['permission_protocol_mode']})",
                  f"- prompt_chars={r['prompt_chars']} prompt_sha16={r['prompt_sha256']} "
                  f"feedback_in_prompt_text={r['feedback_in_prompt_text']}",
                  '```text', (r['feedback_text'] or '')[:2400], '```', '']
    (OUT / 'prompt_text_audit.md').write_text(
        '\n'.join(lines) + '\n', encoding='utf-8')
    print(json.dumps({'summary': dict(summary), 'rounds': len(rows)},
                     ensure_ascii=False))


if __name__ == '__main__':
    main()
