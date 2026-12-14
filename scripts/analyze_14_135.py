#!/usr/bin/env python3
"""Analyze §14.135 60-image deep review-permission + candidate-adoption run."""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path('/root/autodl-tmp/innovation_project')
sys.path.insert(0, str(ROOT))
import scripts.analyze_14_129 as a129

NEW_DIR = ROOT / 'sft_data/deep_review_protocol_14135_20261214'
BASE_DIR = ROOT / 'sft_data/deep_base_14130_20261214/F60'
OUT = NEW_DIR / 'analysis'
ALLOW_CALL_PHRASES = (
    '若需要补测', '只输出一个对应的 <call_x>', '若这次测量可能改变',
    '请先调用其中一位', '请先输出一个局部 <call_x>', '请先做一次补测',
    '请重新选择：若这次测量',
)


def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def load_batches(directory, batches=('batch1', 'batch2')):
    rows = []
    for batch in batches:
        p = directory / batch / 'records.json'
        if p.exists():
            rows.extend(load_json(p))
    return rows


TRUTH_CATEGORY = {}


def load_truth_categories():
    payload = load_json(NEW_DIR / 'samples_60.json')
    for sample in payload.get('samples') or []:
        if sample.get('label') == 'Real':
            cat = 'real_photo'
        elif sample.get('local_manipulation') == 'Tampered' and \
                sample.get('whole_image_generation') == 'Real':
            cat = 'real_base_edit'
        elif sample.get('local_manipulation') == 'Tampered':
            cat = 'ai_base_edit'
        else:
            cat = 'pure_ai'
        TRUTH_CATEGORY[sample['sample_id']] = cat


def category(row):
    return TRUTH_CATEGORY.get(
        row.get('sample_id'),
        'real_photo' if row.get('label') == 'Real' else 'pure_ai')


def trace_of(record):
    p = Path(record.get('trace_path') or '')
    return load_json(p if p.is_absolute() else ROOT / p)


def map_conversation_protocols(trace):
    """Map each gpt conversation turn to the protocol_mode of its valid call.

    Exact raw-output matching only; retries and controller fallbacks may add
    turns that have no matching valid model_call, and those stay unmapped
    instead of borrowing a neighbouring turn's protocol.
    """
    calls = (trace.get('metadata') or {}).get('model_calls') or []
    valid = [c for c in calls if c.get('valid')]
    by_output = {}
    for c in valid:
        raw = c.get('raw_output') or ''
        by_output.setdefault(raw, []).append(c)
    out = []
    for idx, turn in enumerate(trace.get('conversations') or []):
        if turn.get('from') != 'gpt':
            continue
        value = turn.get('value') or ''
        matches = by_output.get(value) or []
        matched = matches[0] if matches else None
        out.append({
            'conversation_index': idx,
            'protocol_mode': (matched or {}).get('protocol_mode'),
            'turn': (matched or {}).get('turn'),
            'raw_output': value,
        })
    return out


def old_conflicts(trace):
    """Old-style check: review message allowing retest followed by final mode."""
    protocols = {x['conversation_index']: x for x in
                 map_conversation_protocols(trace)}
    conflicts = []
    conv = trace.get('conversations') or []
    for idx, turn in enumerate(conv):
        if turn.get('from') != 'user':
            continue
        value = turn.get('value') or ''
        if not any(marker in value for marker in (
                'LAST CHECK', '深判局部结案复核', '深判证据覆盖复核',
                '深判 Not tampered 候选复核', '深判结案一致性复核',
                '深判结案补测复核')):
            continue
        allows = any(phrase in value for phrase in ALLOW_CALL_PHRASES)
        next_gpt = next((j for j in range(idx + 1, len(conv))
                         if conv[j].get('from') == 'gpt'), None)
        proto = (protocols.get(next_gpt) or {}).get('protocol_mode') \
            if next_gpt is not None else None
        if allows and proto == 'final':
            conflicts.append({
                'conversation_index': idx,
                'message_excerpt': value[:1200],
                'next_protocol_mode': proto,
                'next_gpt_excerpt': ((conv[next_gpt].get('value') or '')[:500]
                                     if next_gpt is not None else None),
            })
    return conflicts


def review_audit_rows(record):
    trace = trace_of(record)
    verdict = trace.get('final_verdict') or {}
    audit = verdict.get('review_action_permission_audit') or {}
    rounds = audit.get('rounds') or []
    out = []
    for rr in rounds:
        feedback = rr.get('feedback_text') or ''
        problem = feedback.split('本轮允许的动作：')[0]
        footer = feedback.split('本轮允许的动作：')[-1]
        permission = rr.get('permission') or {}
        allows_phrase_problem = any(phrase in problem for phrase in ALLOW_CALL_PHRASES)
        footer_allows = '你可以自主选择补测' in footer
        out.append({
            'sample_id': record['sample_id'],
            'dataset': record.get('dataset'),
            'label': record.get('label'),
            'truth_local': 'Tampered' if record.get('mask_path') else 'Not tampered',
            'review_round_id': rr.get('review_round_id'),
            'feedback_turn': rr.get('feedback_turn'),
            'source_verdict_round_index': rr.get('source_verdict_round_index'),
            'source_verdict': rr.get('source_verdict'),
            'review_types': rr.get('review_types') or [],
            'review_entries': rr.get('review_entries') or [],
            'permission': permission,
            'protocol_mode': permission.get('protocol_mode'),
            'retest_allowed': permission.get('retest_allowed'),
            'allowed_tools': permission.get('allowed_tools') or [],
            'model_action': rr.get('model_action'),
            'model_protocol_mode': rr.get('model_protocol_mode'),
            'called_tools': rr.get('called_tools') or [],
            'model_verdict': rr.get('model_verdict'),
            'model_local_manipulation': rr.get('model_local_manipulation'),
            'judgment_after_review': rr.get('judgment_after_review'),
            'new_evidence_added_after_review': rr.get('new_evidence_added_after_review'),
            'new_evidence_ids_after_review': rr.get('new_evidence_ids_after_review') or [],
            'local_downgraded_after_review': rr.get('local_downgraded_after_review'),
            'downgraded_without_new_evidence': rr.get('downgraded_without_new_evidence'),
            'response_protocol_matches_permission': (
                rr.get('model_protocol_mode') == permission.get('protocol_mode')),
            'problem_contains_call_allow_phrase': allows_phrase_problem,
            'footer_allows_retest': footer_allows,
            'footer_matches_permission': footer_allows == bool(permission.get('retest_allowed')),
            'feedback_text': feedback,
            'model_attempts': rr.get('model_attempts') or [],
            'refused_attempts': rr.get('refused_attempts') or [],
            'model_output': rr.get('model_output'),
            'model_report': rr.get('model_report'),
            'model_reasoning': rr.get('model_reasoning'),
            'model_suspicious_regions': rr.get('model_suspicious_regions') or [],
            'candidate_strength_review': rr.get('candidate_strength_review'),
            'candidate_exclusion_review': rr.get('candidate_exclusion_review'),
        })
    return out, audit


def offline_candidate_audit(record):
    """Read-only audit reconstruction for a §14.130 trace (comparison only)."""
    from state_machine.controller import _build_candidate_adoption_audit
    from utils.parser import Parser
    trace = trace_of(record)
    verdict = trace.get('final_verdict') or {}
    raw_final = a129.base._current_trace_details(record)[0] or ''
    candidates = []
    for token in reversed(trace.get('evidence_chain') or []):
        if isinstance(token.get('candidate_regions'), list):
            candidates = [item for item in token.get('candidate_regions') or []
                          if isinstance(item, dict)]
            break
    model_candidate = Parser.parse_verdict(raw_final) or {}
    return _build_candidate_adoption_audit(
        raw_final, verdict, trace.get('evidence_chain') or [],
        candidates, [], [], model_candidate)


def candidate_audit_rows(record):
    trace = trace_of(record)
    verdict = trace.get('final_verdict') or {}
    audit = verdict.get('candidate_adoption_audit') or {}
    rows = []
    for c in audit.get('candidates') or []:
        row = dict(c)
        row.update({
            'sample_id': record['sample_id'],
            'dataset': record.get('dataset'),
            'truth_label': record.get('label'),
            'truth_local': 'Tampered' if record.get('mask_path') else 'Not tampered',
            'truth_category': category(record),
            'sample_final_overall': record.get('verdict'),
            'sample_final_local': record.get('local_manipulation'),
        })
        rows.append(row)
    return rows, audit


def per_dataset_metrics(rows):
    return a129.per_dataset(rows)


def category_metrics(rows):
    out = {}
    for cat in ('real_photo', 'pure_ai', 'real_base_edit', 'ai_base_edit'):
        sub = [r for r in rows if category(r) == cat]
        if not sub:
            continue
        out[cat] = {
            'n': len(sub),
            'correct': sum(r['overall_correct'] for r in sub),
            'abstain': sum(r['verdict'] == 'Uncertain' for r in sub),
            'real_fp': sum(r['label'] == 'Real' and r['verdict'] == 'Fake'
                           for r in sub),
            'fake_detected': sum(r['label'] == 'Fake' and r['verdict'] == 'Fake'
                                 for r in sub),
            'local_tampered': sum(r['truth_local'] == 'Tampered'
                                  and r['local'] == 'Tampered' for r in sub),
            'local_fp': sum(r['truth_local'] == 'Not tampered'
                            and r['local'] == 'Tampered' for r in sub),
            'local_correct': sum(r['local'] == r['truth_local'] for r in sub),
            'calls': sum(r['calls'] for r in sub),
        }
    return out


def enriched_edit_diagnostics(rows):
    """Objective per-edited-sample expert localization / adoption flags."""
    out = []
    for r in rows:
        if r.get('truth_local') != 'Tampered':
            continue
        trace = trace_of(r)
        mask_bbox = a129.base.mask_bbox(r.get('mask_path'))
        tokens = []
        best_iou = 0.0
        any_candidate = False
        any_strong = False
        strong_ids = []
        local_tools = []
        for token in trace.get('evidence_chain') or []:
            cap = token.get('capability')
            if cap == 'local_manipulation':
                local_tools.append(token.get('call_id') or token.get('source'))
            for cand in token.get('candidate_regions') or []:
                if not isinstance(cand, dict):
                    continue
                if cand.get('bbox_normalized_1000') == [0, 0, 1000, 1000]:
                    continue
                any_candidate = True
                strong = controller_strong(cand)
                if strong:
                    any_strong = True
                    strong_ids.append(cand.get('candidate_id'))
                if mask_bbox:
                    iou = a129.base.bbox_iou(
                        cand.get('bbox_normalized_1000'), mask_bbox)
                    best_iou = max(best_iou, iou)
        verdict = trace.get('final_verdict') or {}
        audit = verdict.get('candidate_adoption_audit') or {}
        summary = audit.get('summary') or {}
        out.append({
            'sample_id': r['sample_id'],
            'dataset': r['dataset'],
            'verdict': r['verdict'],
            'local': r['local'],
            'local_correct': bool(r['local'] == 'Tampered'),
            'overall_correct': bool(r['overall_correct']),
            'calls': r['calls'],
            'local_tools_called': sorted(set(local_tools)),
            'any_local_candidate': any_candidate,
            'any_strong_candidate': any_strong,
            'strong_candidate_ids': sorted(set(strong_ids)),
            'best_candidate_bbox_iou_to_mask': round(best_iou, 4),
            'candidate_coverage_iou_ge_0_1': best_iou >= 0.1,
            'strong_candidate_count': summary.get('strong_candidate_count', 0),
            'strong_adopted_as_tampered': summary.get(
                'strong_candidates_adopted_as_tampered', 0),
            'candidate_outcomes': [
                c.get('outcome_class') for c in audit.get('candidates') or []],
            'downgrade_events': audit.get('downgrade_events_after_review') or [],
        })
    return out


def controller_strong(candidate):
    per = candidate.get('per_source') or {}
    trufor = per.get('trufor') or {}
    mean = trufor.get('mean_response', candidate.get('mean_response'))
    rel = trufor.get('reliability', candidate.get('reliability'))
    if (isinstance(mean, (int, float)) and float(mean) >= 0.75
            and isinstance(rel, (int, float)) and float(rel) >= 0.60):
        return True
    pim = per.get('pim') or {}
    pim_mean = pim.get('mean_response')
    if pim_mean is None and 'pim' in (candidate.get('sources') or []):
        pim_mean = candidate.get('mean_response')
    return bool(isinstance(pim_mean, (int, float)) and float(pim_mean) >= 0.90)


def review_permission_summary(review_rows):
    by_kind = Counter()
    for r in review_rows:
        for kind in r['review_types']:
            by_kind[kind] += 1
    return {
        'review_rounds_total': len(review_rows),
        'review_rounds_allowing_retest': sum(
            bool(r['retest_allowed']) for r in review_rows),
        'review_rounds_rewrite_only': sum(
            not bool(r['retest_allowed']) for r in review_rows),
        'review_rounds_with_model_retest': sum(
            r['model_action'] == 'retest' for r in review_rows),
        'review_rounds_with_model_rewrite': sum(
            r['model_action'] == 'rewrite_verdict' for r in review_rows),
        'review_rounds_with_refused_call': sum(
            bool(r['refused_attempts']) for r in review_rows),
        'review_types_by_round': dict(by_kind),
        'review_rounds_by_kind_combination': dict(Counter(
            '+'.join(r['review_types']) for r in review_rows)),
        'problem_call_allow_phrase_violations': [
            r['sample_id'] for r in review_rows
            if r['problem_contains_call_allow_phrase']],
        'protocol_permission_mismatches': [
            r['sample_id'] for r in review_rows
            if not r['response_protocol_matches_permission']],
        'footer_permission_mismatches': [
            r['sample_id'] for r in review_rows
            if not r['footer_matches_permission']],
        'samples_with_any_review': sorted({r['sample_id'] for r in review_rows}),
        'samples_with_retest_allowed': sorted({
            r['sample_id'] for r in review_rows if r['retest_allowed']}),
        'samples_where_model_retested': sorted({
            r['sample_id'] for r in review_rows
            if r['model_action'] == 'retest'}),
        'retest_round_details': [
            {k: r[k] for k in (
                'sample_id', 'dataset', 'review_round_id', 'review_types',
                'allowed_tools', 'model_action', 'model_protocol_mode',
                'called_tools', 'model_verdict',
                'model_local_manipulation', 'judgment_after_review',
                'new_evidence_added_after_review')}
            for r in review_rows if r['retest_allowed']],
        'candidate_strength_review_rounds': [
            {k: r[k] for k in (
                'sample_id', 'review_round_id', 'model_action',
                'model_protocol_mode', 'called_tools',
                'judgment_after_review', 'new_evidence_added_after_review')}
            for r in review_rows if r['candidate_strength_review']],
    }


def candidate_summary(candidate_rows, audits, review_rows):
    strong = [c for c in candidate_rows if c.get('is_strong_candidate')]
    strong_adopted = [c for c in strong if c.get('adopted_as_tampered')]
    strong_not_adopted = [
        c for c in strong
        if c.get('final_local_manipulation') in ('Uncertain', 'Not tampered')]
    samples_with_strong = {c['sample_id'] for c in strong}
    samples_strong_adopted = {
        c['sample_id'] for c in strong if c.get('adopted_as_tampered')}
    samples_strong_not_adopted = {
        c['sample_id'] for c in strong_not_adopted}
    tampered_rows = [
        c for c in candidate_rows
        if c.get('final_local_manipulation') == 'Tampered']
    summary = {
        'candidate_samples_total': len(audits),
        'candidate_count': len(candidate_rows),
        'samples_with_any_candidate': len({
            c['sample_id'] for c in candidate_rows}),
        'strong_candidate_count': len(strong),
        'samples_with_strong_candidate': len(samples_with_strong),
        'strong_candidates_adopted_as_tampered': len(strong_adopted),
        'samples_with_strong_candidate_adopted_as_tampered': len(
            samples_strong_adopted),
        'strong_candidate_adoption_rate_candidate_level': (
            round(len(strong_adopted) / len(strong), 4) if strong else None),
        'strong_candidate_adoption_rate_sample_level': (
            round(len(samples_strong_adopted) / len(samples_with_strong), 4)
            if samples_with_strong else None),
        'strong_candidates_not_adopted_final_uncertain_or_not_tampered': len(
            strong_not_adopted),
        'samples_with_strong_candidate_not_adopted': len(
            samples_strong_not_adopted),
        'strong_not_adopted_by_outcome_class': dict(Counter(
            c.get('outcome_class') for c in strong_not_adopted)),
        'strong_not_adopted_edited_vs_unedited': {
            truth: dict(Counter(
                c.get('outcome_class') for c in strong_not_adopted
                if c.get('truth_local') == truth))
            for truth in ('Tampered', 'Not tampered')},
        'strong_adopted_edited_vs_unedited': {
            truth: sum(c.get('truth_local') == truth for c in strong_adopted)
            for truth in ('Tampered', 'Not tampered')},
        'no_strong_candidate_but_final_tampered_samples': sorted({
            sample_id for sample_id, a in audits.items()
            if (a.get('summary') or {}).get(
                'no_strong_candidate_but_final_tampered')}),
        'final_tampered_without_cited_strong_candidate_samples': sorted({
            sample_id for sample_id, a in audits.items()
            if (a.get('summary') or {}).get(
                'final_tampered_without_cited_strong_candidate')}),
        'strong_not_adopted_samples': sorted(samples_strong_not_adopted),
        'strong_adopted_samples': sorted(samples_strong_adopted),
        'downgrade_events_after_review': [],
        'candidate_strength_review_round_count': sum(
            bool(r['candidate_strength_review']) for r in review_rows),
        'candidate_strength_review_model_actions': dict(Counter(
            r['model_action'] for r in review_rows
            if r['candidate_strength_review'])),
        'candidate_strength_review_judgment_outcomes': dict(Counter(
            r['judgment_after_review'] for r in review_rows
            if r['candidate_strength_review'])),
        'review_rounds_no_new_evidence': {
            'total': sum(
                not r['new_evidence_added_after_review'] for r in review_rows),
            'maintained': sum(
                (not r['new_evidence_added_after_review'])
                and r['judgment_after_review'] == 'maintained'
                for r in review_rows),
            'changed': sum(
                (not r['new_evidence_added_after_review'])
                and r['judgment_after_review'] == 'changed'
                for r in review_rows),
        },
    }
    final_validation_events = []
    summary['tampered_downgraded_after_review'] = sum(
        (audit.get('summary') or {}).get(
            'tampered_downgraded_after_review', 0)
        for audit in audits.values())
    summary['tampered_downgraded_after_review_without_new_evidence'] = sum(
        (audit.get('summary') or {}).get(
            'tampered_downgraded_after_review_without_new_evidence', 0)
        for audit in audits.values())
    summary['tampered_downgraded_any_round'] = sum(
        (audit.get('summary') or {}).get(
            'tampered_downgraded_any_round', 0)
        for audit in audits.values())
    summary['tampered_downgraded_after_final_validation'] = sum(
        (audit.get('summary') or {}).get(
            'tampered_downgraded_after_final_validation', 0)
        for audit in audits.values())
    for sample_id, audit in audits.items():
        for ev in audit.get('downgrade_events_after_review') or []:
            item = dict(ev)
            item['sample_id'] = sample_id
            item['truth_local'] = None
            summary['downgrade_events_after_review'].append(item)
        for ev in audit.get('downgrade_events_after_final_validation') or []:
            item = dict(ev)
            item['sample_id'] = sample_id
            item['truth_local'] = None
            final_validation_events.append(item)
    summary['final_validation_downgrade_events'] = final_validation_events
    # fill truth for downgrade events from records map later in main
    return summary


def build_focus_cases(new_by_id, old_by_id):
    patterns = [
        'eb_gen_026_bird', 'eb_gen_024_cat',
        'canong3_kodakdcs330_sub_04',
        'autosplice__41587', 'autosplice__55762',
        'autosplice__51724', 'autosplice__67476',
        '836_sdv5_00039', 'glide_00035',
        '0808', 'canong3_canonxt_sub_15__authentic',
        'eb_gen_016_letter_style_real__original',
        'eb_gen_016_letter_style_real__edited',
        'eb_gen_045_letter_style_outdoor__edited',
    ]
    selected = []
    for sid in sorted(new_by_id):
        if any(p in sid for p in patterns):
            selected.append(sid)
    out = {}
    for sid in selected:
        n = new_by_id[sid]
        o = old_by_id.get(sid, {})
        nt, ot = trace_of(n), trace_of(o) if o else {}
        nv = nt.get('final_verdict') or {}
        ov = ot.get('final_verdict') or {}
        audit = nv.get('candidate_adoption_audit') or {}
        review_rows, _ = review_audit_rows(n)
        mask_bbox = a129.base.mask_bbox(n.get('mask_path'))
        cand_rows = []
        for c in audit.get('candidates') or []:
            item = dict(c)
            if mask_bbox and c.get('bbox_normalized_1000'):
                item['bbox_iou_to_truth_mask_bbox'] = round(
                    a129.base.bbox_iou(c['bbox_normalized_1000'], mask_bbox), 4)
            cand_rows.append(item)
        out[sid] = {
            'sample_id': sid,
            'dataset': n.get('dataset'),
            'label': n.get('label'),
            'truth_local': 'Tampered' if n.get('mask_path') else 'Not tampered',
            'old': {
                'verdict': o.get('verdict'),
                'local_manipulation': o.get('local_manipulation'),
                'executed_order': o.get('executed_order'),
                'expert_calls': o.get('expert_calls'),
                'model_turns': o.get('model_turns'),
                'elapsed_s': o.get('elapsed_s'),
                'review_messages': [
                    {'value': turn.get('value'),
                     'protocol': (protocols := {
                         x['conversation_index']: x['protocol_mode']
                         for x in map_conversation_protocols(ot)}).get(
                             next((j for j in range(idx + 1, len(
                                 ot.get('conversations') or []))
                                   if ot['conversations'][j].get('from') == 'gpt'),
                                  None))}
                    for idx, turn in enumerate(ot.get('conversations') or [])
                    if turn.get('from') == 'user'
                    and any(m in (turn.get('value') or '') for m in (
                        'LAST CHECK', '最终裁决一致性校验'))],
                'final_report': o.get('report'),
                'final_synthesis': o.get('synthesis'),
                'final_suspicious_regions': o.get('suspicious_regions'),
                'raw_final': a129.base._current_trace_details(o)[0],
            },
            'new': {
                'verdict': n.get('verdict'),
                'local_manipulation': n.get('local_manipulation'),
                'executed_order': n.get('executed_order'),
                'expert_calls': n.get('expert_calls'),
                'model_turns': n.get('model_turns'),
                'elapsed_s': n.get('elapsed_s'),
                'probe_score': n.get('probe_score'),
                'trufor_score': n.get('trufor_score'),
                'pim_called': n.get('pim_called'),
                'pim_map_stats': n.get('pim_map_stats'),
                'final_report': n.get('report'),
                'final_synthesis': n.get('synthesis'),
                'final_suspicious_regions': n.get('suspicious_regions'),
                'raw_final': a129.base._current_trace_details(n)[0],
                'review_rounds': review_rows,
                'candidate_adoption_audit_summary': audit.get('summary') or {},
                'candidates': cand_rows,
                'downgrade_events_after_review': audit.get(
                    'downgrade_events_after_review') or [],
            },
            'mask_bbox': mask_bbox,
        }
    return out


def write_csv(path, rows, fields=None):
    if not rows:
        Path(path).write_text('', encoding='utf-8')
        return
    fields = fields or list(rows[0].keys())
    with Path(path).open('w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    load_truth_categories()
    new_raw = load_batches(NEW_DIR)
    base_raw = load_batches(BASE_DIR)
    cache = {}
    new_rows = a129.enrich_rows(new_raw, '127', cache)
    base_rows = a129.enrich_rows(base_raw, '127', cache)
    for r in new_rows:
        r['arm'] = 'deep_review_14135'
    for r in base_rows:
        r['arm'] = 'F60_14_130'
    new_by = {r['sample_id']: r for r in new_rows}
    base_by = {r['sample_id']: r for r in base_rows}
    failures = []
    for batch in ('batch1', 'batch2'):
        p = NEW_DIR / batch / 'failures.json'
        if p.exists():
            failures.extend(load_json(p))
    format_exhausted = [
        r['sample_id'] for r in new_rows
        if r.get('local') in (None, '') or r.get('verdict') in (None, '')]
    new_metrics = a129.metrics(new_rows)
    base_metrics = a129.metrics(base_rows)
    new_metrics['format_exhausted'] = len(format_exhausted)
    base_metrics['format_exhausted'] = 0
    changes_counts, changes_rows = a129.changes(
        new_rows, base_rows, '§14.130 F60')
    per_image = []
    for sid in sorted(new_by):
        r, o = new_by[sid], base_by[sid]
        per_image.append({
            'sample_id': sid,
            'dataset': r['dataset'],
            'category': category(r),
            'truth': r['label'],
            'truth_local': r['truth_local'],
            'old_verdict': o['verdict'], 'new_verdict': r['verdict'],
            'old_local': o['local'], 'new_local': r['local'],
            'old_correct': o['overall_correct'],
            'new_correct': r['overall_correct'],
            'old_both': o['both_correct'], 'new_both': r['both_correct'],
            'old_order': '>'.join(o['order']), 'new_order': '>'.join(r['order']),
            'old_calls': o['calls'], 'new_calls': r['calls'],
            'old_pim': 'pim' in o['order'], 'new_pim': 'pim' in r['order'],
            'old_iou_bbox': o.get('iou_bbox'), 'new_iou_bbox': r.get('iou_bbox'),
            'old_iou_pixel': o.get('iou_pixel'), 'new_iou_pixel': r.get('iou_pixel'),
            'old_elapsed_s': o.get('elapsed_s'), 'new_elapsed_s': r.get('elapsed_s'),
            'changed': (o['verdict'] != r['verdict']
                        or o['local'] != r['local']),
            'old_report': o.get('report'), 'new_report': r.get('report'),
        })
    write_csv(OUT / 'per_image.csv', per_image)
    (OUT / 'per_image.json').write_text(
        json.dumps(per_image, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')
    # review permission
    review_rows = []
    candidate_rows = []
    audits = {}
    for r in new_rows:
        rr, audit = review_audit_rows(r)
        review_rows.extend(rr)
        cr, ca = candidate_audit_rows(r)
        candidate_rows.extend(cr)
        audits[r['sample_id']] = ca
    review_summary = review_permission_summary(review_rows)
    candidate_summary_payload = candidate_summary(
        candidate_rows, audits, review_rows)
    truth_by_id = {r['sample_id']: (
        'Tampered' if r.get('mask_path') else 'Not tampered') for r in new_rows}
    for ev in candidate_summary_payload['downgrade_events_after_review']:
        ev['truth_local'] = truth_by_id.get(ev.get('sample_id'))
    for ev in candidate_summary_payload.get('final_validation_downgrade_events') or []:
        ev['truth_local'] = truth_by_id.get(ev.get('sample_id'))
    # old conflicts scan
    old_conflict_samples = {}
    for r in base_rows:
        trace = trace_of(r)
        conflicts = old_conflicts(trace)
        if conflicts:
            old_conflict_samples[r['sample_id']] = conflicts
    new_conflicts = [
        r for r in review_rows
        if r['protocol_mode'] == 'final'
        and (r['footer_allows_retest'] or r['problem_contains_call_allow_phrase'])
    ]
    technical_audit = {
        'protocol_violations': sum(
            int(r.get('protocol_violations') or 0) for r in new_raw),
        'format_retries': sum(
            int(r.get('format_retries') or 0) for r in new_raw),
        'truncated_calls': sum(
            int(r.get('truncated_calls') or 0) for r in new_raw),
        'review_permission_refusals': sum(
            len(rr['refused_attempts']) for rr in review_rows),
        'verdict_validation_non_pass': [
            r['sample_id'] for r in new_raw
            if ((r.get('verdict_validation') or {}).get('status')
                not in (None, 'pass'))],
    }
    edit_diag = enriched_edit_diagnostics(new_rows)
    edit_diag_summary = {
        'edited_total': len(edit_diag),
        'local_correct': sum(d['local_correct'] for d in edit_diag),
        'local_miss': sum(not d['local_correct'] for d in edit_diag),
        'any_local_candidate': sum(d['any_local_candidate'] for d in edit_diag),
        'no_local_candidate': sum(
            not d['any_local_candidate'] for d in edit_diag),
        'any_strong_candidate': sum(
            d['any_strong_candidate'] for d in edit_diag),
        'nonstrong_only': sum(
            (not d['any_strong_candidate']) and d['any_local_candidate']
            for d in edit_diag),
        'strong_and_local_correct': [
            d['sample_id'] for d in edit_diag
            if d['any_strong_candidate'] and d['local_correct']],
        'strong_and_local_miss': [
            d['sample_id'] for d in edit_diag
            if d['any_strong_candidate'] and not d['local_correct']],
        'nonstrong_and_local_correct': [
            d['sample_id'] for d in edit_diag
            if (not d['any_strong_candidate']) and d['local_correct']],
        'nonstrong_and_local_miss': [
            d['sample_id'] for d in edit_diag
            if (not d['any_strong_candidate']) and d['any_local_candidate']
            and not d['local_correct']],
        'no_candidate_and_local_miss': [
            d['sample_id'] for d in edit_diag
            if (not d['any_local_candidate']) and not d['local_correct']],
        'candidate_coverage_iou_ge_0_1': [
            d['sample_id'] for d in edit_diag
            if d['candidate_coverage_iou_ge_0_1']],
        'final_label_miss_detail': [
            {k: d[k] for k in (
                'sample_id', 'verdict', 'local', 'local_tools_called',
                'any_local_candidate', 'any_strong_candidate',
                'strong_candidate_ids', 'best_candidate_bbox_iou_to_mask',
                'candidate_outcomes')}
            for d in edit_diag if not d['local_correct']],
    }
    # Offline comparator on §14.130 (same audit helper, no review rounds).
    base_candidate_rows, base_audits = [], {}
    for r in base_rows:
        try:
            ba = offline_candidate_audit(r)
        except Exception:  # noqa: BLE001
            ba = {}
        base_audits[r['sample_id']] = ba
        for c in ba.get('candidates') or []:
            item = dict(c)
            item.update({
                'sample_id': r['sample_id'],
                'dataset': r.get('dataset'),
                'truth_label': r.get('label'),
                'truth_local': 'Tampered' if r.get('mask_path') else 'Not tampered',
                'truth_category': category(r),
                'sample_final_overall': r.get('verdict'),
                'sample_final_local': r.get('local_manipulation'),
            })
            base_candidate_rows.append(item)
    base_candidate_summary = candidate_summary(
        base_candidate_rows, base_audits, [])
    focus = build_focus_cases(new_by, base_by)
    summary = {
        'schema': 'deep_review_14135_analysis/1',
        'runtime_failures': len(failures),
        'failures': failures,
        'format_exhausted': format_exhausted,
        'metrics': {
            'baseline_14_130': base_metrics,
            'new_14_135': new_metrics,
        },
        'per_dataset': {
            'baseline_14_130': per_dataset_metrics(base_rows),
            'new_14_135': per_dataset_metrics(new_rows),
        },
        'per_category': {
            'baseline_14_130': category_metrics(base_rows),
            'new_14_135': category_metrics(new_rows),
        },
        'changes_vs_14_130': changes_counts,
        'review_permission_audit': review_summary,
        'old_conflict_rounds': {
            'count': sum(len(v) for v in old_conflict_samples.values()),
            'samples': sorted(old_conflict_samples),
            'details': old_conflict_samples,
        },
        'new_conflict_rounds': {
            'count': len(new_conflicts),
            'samples': sorted({r['sample_id'] for r in new_conflicts}),
        },
        'technical_audit': technical_audit,
        'candidate_adoption_audit': candidate_summary_payload,
        'baseline_14_130_candidate_adoption_audit': base_candidate_summary,
        'edited_sample_diagnostics': edit_diag,
        'edited_sample_diagnostics_summary': edit_diag_summary,
    }
    (OUT / 'summary.json').write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')
    (OUT / 'changes.json').write_text(
        json.dumps({
            'counts': changes_counts, 'rows': changes_rows,
        }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    write_csv(OUT / 'changes.csv', changes_rows)
    (OUT / 'review_permission_audit.json').write_text(
        json.dumps({
            'summary': review_summary,
            'rounds': review_rows,
            'old_conflict_rounds': old_conflict_samples,
        }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    write_csv(OUT / 'review_permission_rounds.csv', review_rows)
    (OUT / 'candidate_adoption_audit.json').write_text(
        json.dumps({
            'summary': candidate_summary_payload,
            'baseline_14_130_summary': base_candidate_summary,
            'candidates': candidate_rows,
            'baseline_14_130_candidates': base_candidate_rows,
            'diagnostics': edit_diag,
        }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    write_csv(OUT / 'baseline_14_130_candidate_adoption_candidates.csv',
              base_candidate_rows)
    write_csv(OUT / 'candidate_adoption_candidates.csv', candidate_rows)
    (OUT / 'focus_cases.json').write_text(
        json.dumps(focus, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')
    (OUT / 'edited_sample_diagnostics.json').write_text(
        json.dumps(edit_diag, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')
    print(json.dumps({
        'metrics': {'baseline': {k: base_metrics[k] for k in (
            'correct', 'abstain', 'real_fp', 'fake_detected',
            'local_tampered', 'local_fp', 'both_correct', 'iou_bbox',
            'iou_pixel', 'calls', 'pim_calls', 'truncated_calls',
            'format_retries', 'elapsed_s')},
            'new': {k: new_metrics[k] for k in (
            'correct', 'abstain', 'real_fp', 'fake_detected',
            'local_tampered', 'local_fp', 'both_correct', 'iou_bbox',
            'iou_pixel', 'calls', 'pim_calls', 'truncated_calls',
            'format_retries', 'elapsed_s')}},
        'changes': changes_counts,
        'review': {k: review_summary[k] for k in (
            'review_rounds_total', 'review_rounds_allowing_retest',
            'review_rounds_rewrite_only', 'review_rounds_with_model_retest',
            'problem_call_allow_phrase_violations',
            'protocol_permission_mismatches', 'footer_permission_mismatches')},
        'old_conflict_rounds': summary['old_conflict_rounds']['count'],
        'new_conflict_rounds': summary['new_conflict_rounds']['count'],
        'candidate': {k: candidate_summary_payload[k] for k in (
            'candidate_count', 'samples_with_any_candidate',
            'strong_candidate_count', 'samples_with_strong_candidate',
            'strong_candidates_adopted_as_tampered',
            'samples_with_strong_candidate_adopted_as_tampered',
            'strong_candidate_adoption_rate_candidate_level',
            'strong_candidates_not_adopted_final_uncertain_or_not_tampered',
            'strong_not_adopted_by_outcome_class',
            'no_strong_candidate_but_final_tampered_samples',
            'downgrade_events_after_review',
            'candidate_strength_review_round_count')},
    }, ensure_ascii=False, indent=2, default=str))


if __name__ == '__main__':
    main()
