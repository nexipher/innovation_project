#!/usr/bin/env python3
"""§14.138: three-arm 60-image comparison + review/candidate/PIM/numeric audits."""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path('/root/autodl-tmp/innovation_project')
sys.path.insert(0, str(ROOT))
import scripts.analyze_14_129 as a129
import scripts.analyze_deepbase_14127 as base
from utils.parser import Parser
from state_machine.controller import (
    _build_candidate_adoption_audit, _candidate_is_strong,
    _candidate_is_local)
from utils.evidence_ledger import Ledger as NumericLedger

A_DIR = ROOT / 'sft_data/deep_base_14130_20261214/F60'
B_DIR = ROOT / 'sft_data/deep_review_preserve_coverage_14136_20261215'
C_DIR = ROOT / 'sft_data/deep_review_delivery_14138_20261215'
OUT = C_DIR / 'analysis'
ARMS = ('A_14_130', 'B_14_136', 'C_14_138')
DIRS = {'A_14_130': (A_DIR, ROOT), 'B_14_136': (B_DIR, ROOT),
        'C_14_138': (C_DIR, ROOT)}

ALLOW_PHRASES = (
    '只输出一个', '请先调用', '请先输出一个局部', '若需要补测', '若要补测',
    '请先做一次补测', '若这次测量可能改变', '若你认为它能补足',
    '你可以自主选择补测')


def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def load_arm(arm):
    directory, root = DIRS[arm]
    rows = []
    for batch in ('batch1', 'batch2'):
        p = directory / batch / 'records.json'
        if not p.exists():
            p = directory / batch / 'records.jsonl'
            if not p.exists():
                continue
            rows.extend(json.loads(line) for line in p.read_text(
                encoding='utf-8').splitlines() if line.strip())
            continue
        rows.extend(load_json(p))
    return rows


def trace_of(record):
    p = Path(record.get('trace_path') or '')
    return load_json(p if p.is_absolute() else ROOT / p)


def truth_category(sample, sample_id):
    if sample.get('label') == 'Real':
        return 'real_photo'
    if sample.get('local_manipulation') == 'Tampered' and sample.get('whole_image_generation') == 'Real':
        return 'real_base_edit'
    if sample.get('local_manipulation') == 'Tampered':
        return 'ai_base_edit'
    return 'pure_ai'


def truth_map():
    samples = load_json(C_DIR / 'samples_60.json')['samples']
    return {s['sample_id']: truth_category(s, s['sample_id']) for s in samples}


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
            out[i] = matched
    return out


def scan_review_conflicts(trace):
    conv = trace.get('conversations') or []
    pmap = map_protocols(trace)
    reviews = []
    conflicts = []
    for idx, turn in enumerate(conv):
        if turn.get('from') != 'user':
            continue
        val = turn.get('value') or ''
        if 'LAST CHECK' not in val:
            continue
        next_idx = next((j for j in range(idx + 1, len(conv))
                         if conv[j].get('from') == 'gpt'), None)
        matched = pmap.get(next_idx) if next_idx is not None else None
        proto = (matched or {}).get('protocol_mode')
        allows = any(p in val for p in ALLOW_PHRASES)
        raw_next = (conv[next_idx].get('value') if next_idx is not None else '') or ''
        calls = Parser.executable_calls(raw_next, {'probe', 'trufor', 'pim'})
        item = {
            'conversation_index': idx,
            'next_protocol_mode': proto,
            'allows_call_phrase': allows,
            'next_action': 'call' if calls else 'verdict/other',
            'feedback_excerpt': val[:1600],
            'next_output_excerpt': raw_next[:600],
        }
        reviews.append(item)
        if allows and proto == 'final':
            conflicts.append(item)
    return reviews, conflicts


def audit_of(record, trace):
    fv = trace.get('final_verdict') or {}
    audit = fv.get('candidate_adoption_audit')
    if audit:
        return audit
    # Read-only reconstruction for §14.130 A (and fallback).
    chain = trace.get('evidence_chain') or []
    cands = []
    for token in reversed(chain):
        if isinstance(token.get('candidate_regions'), list):
            cands = [c for c in token.get('candidate_regions') or []
                     if isinstance(c, dict)]
            break
    assistant = [t.get('value') or '' for t in trace.get('conversations') or []
                 if t.get('from') == 'gpt']
    raw_final = assistant[-1] if assistant else ''
    mc = Parser.parse_verdict(raw_final) or {}
    return _build_candidate_adoption_audit(
        raw_final, fv, chain, cands, [], [], mc)


def local_token_info(trace):
    tools = []
    local_tools = []
    for token in trace.get('evidence_chain') or []:
        if token.get('status', 'measured') == 'failed':
            continue
        src = token.get('source') or ''
        cid = token.get('call_id') or src
        if cid in ('probe_dino_expert',):
            cid = 'probe'
        elif cid in ('trufor_expert',):
            cid = 'trufor'
        elif cid in ('pim_expert',):
            cid = 'pim'
        tools.append(cid)
        if token.get('capability') == 'local_manipulation':
            local_tools.append(cid)
    return sorted(set(tools)), sorted(set(local_tools))


def extended_metrics(rows, arm, trace_cache):
    base_m = a129.metrics(rows)
    extra = {
        'first_tool_counts': dict(base_m.get('first_tool_counts') or {}),
        'order_len_counts': {},
        'only_probe_samples': [],
        'local_expert_coverage': 0,
        'edited_local_coverage': 0,
        'pim_calls': 0,
        'dual_local_review_samples': [],
        'review_conflicts': 0,
        'protocol_violations': 0,
        'coverage_failed': 0,
        'joint_issues_any': 0,
        'final_label_conflicts': 0,
        'unfinished_local_direct_close_audit': 0,
        'unfinished_local_direct_close_heuristic': 0,
    }
    order_lens = Counter()
    for r in rows:
        sid = r['sample_id']
        rec = r
        trace = trace_cache[sid]
        order = rec.get('executed_order') or r.get('order') or []
        order_lens[len(order)] += 1
        if order == ['probe']:
            extra['only_probe_samples'].append(sid)
        if any(t in ('trufor', 'pim') for t in order):
            extra['local_expert_coverage'] += 1
            if rec.get('mask_path'):
                extra['edited_local_coverage'] += 1
        if 'pim' in order:
            extra['pim_calls'] += 1
        if 'trufor' in order and 'pim' in order:
            extra['dual_local_review_samples'].append(sid)
        _, conflicts = scan_review_conflicts(trace)
        extra['review_conflicts'] += len(conflicts)
        extra['protocol_violations'] += int(rec.get('protocol_violations') or 0)
        cov = (rec.get('coverage_check') or {}).get('status')
        if cov == 'failed':
            extra['coverage_failed'] += 1
        if rec.get('joint_verdict_issues'):
            extra['joint_issues_any'] += 1
        fv = trace.get('final_verdict') or {}
        if rec.get('verdict_validation_failed') or (
                rec.get('local_manipulation') == 'Tampered'
                and rec.get('verdict') != 'Fake'):
            extra['final_label_conflicts'] += 1
        audit = audit_of(rec, trace)
        if (audit.get('summary') or {}).get(
                'unfinished_local_investigation_direct_close'):
            extra['unfinished_local_direct_close_audit'] += 1
        _, local_measured = local_token_info(trace)
        if not local_measured and rec.get('local_manipulation') in (
                'Uncertain', 'Not tampered', None, ''):
            extra['unfinished_local_direct_close_heuristic'] += 1
    extra['order_len_counts'] = dict(order_lens)
    base_m.update(extra)
    return base_m


def per_dataset(rows):
    return a129.per_dataset(rows)


def category_metrics(rows, cats):
    out = {}
    for cat in ('real_photo', 'pure_ai', 'real_base_edit', 'ai_base_edit'):
        sub = [r for r in rows if cats.get(r['sample_id']) == cat]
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
            'both_correct': sum(r['both_correct'] for r in sub),
            'calls': sum(r['calls'] for r in sub),
        }
    return out


def enrich_arm(arm, cats, trace_cache):
    records = load_arm(arm)
    for r in records:
        trace_cache[r['sample_id'][arm]] = trace_of(r)
    rows = a129.enrich_rows(records, '127', {})
    for r in rows:
        r['truth_category'] = cats.get(r['sample_id'])
        r['_arm_key'] = arm
    return records, rows


def candidate_audit_reports(records, traces, rows):
    cand_rows = []
    audits = {}
    avg = {}
    for rec in records:
        sid = rec['sample_id']
        trace = traces[sid]
        audit = audit_of(rec, trace)
        audits[sid] = audit
        row = next((r for r in rows if r['sample_id'] == sid), rec)
        for c in audit.get('candidates') or []:
            item = dict(c)
            item.update({
                'sample_id': sid,
                'dataset': rec.get('dataset'),
                'truth_label': rec.get('label'),
                'truth_local': 'Tampered' if rec.get('mask_path') else 'Not tampered',
                'truth_category': row.get('truth_category'),
                'sample_final_overall': rec.get('verdict'),
                'sample_final_local': rec.get('local_manipulation'),
            })
            cand_rows.append(item)
        summary = audit.get('summary') or {}
        avg['candidates'] = avg.get('candidates', 0) + summary.get('candidate_count', 0)
        avg['samples_any'] = avg.get('samples_any', 0) + bool(
            summary.get('candidate_count'))
        avg['strong'] = avg.get('strong', 0) + summary.get('strong_candidate_count', 0)
        avg['samples_strong'] = avg.get('samples_strong', 0) + bool(
            summary.get('strong_candidate_count'))
        avg['strong_adopted'] = avg.get('strong_adopted', 0) + summary.get(
            'strong_candidates_adopted_as_tampered', 0)
        avg['samples_strong_adopted'] = avg.get('samples_strong_adopted', 0) + sum(
            1 for c in audit.get('candidates') or []
            if c.get('is_strong_candidate') and c.get('adopted_as_tampered'))
        avg['unfinished_direct_close'] = avg.get(
            'unfinished_direct_close', 0) + bool(
            summary.get('unfinished_local_investigation_direct_close'))
    strong = [c for c in cand_rows if c.get('is_strong_candidate')]
    strong_adopted = [c for c in strong if c.get('adopted_as_tampered')]
    strong_not_adopted = [
        c for c in strong
        if c.get('final_local_manipulation') in ('Uncertain', 'Not tampered')]
    samples_with_strong = {c['sample_id'] for c in strong}
    samples_strong_adopted = {
        c['sample_id'] for c in strong_adopted}
    samples_strong_not = {c['sample_id'] for c in strong_not_adopted}
    summary = {
        'candidate_count': len(cand_rows),
        'samples_with_any_candidate': len({c['sample_id'] for c in cand_rows}),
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
        'strong_candidates_not_adopted': len(strong_not_adopted),
        'samples_with_strong_candidate_not_adopted': len(samples_strong_not),
        'strong_not_adopted_by_outcome_class': dict(Counter(
            c.get('outcome_class') for c in strong_not_adopted)),
        'strong_not_adopted_samples': sorted(samples_strong_not),
        'strong_adopted_samples': sorted(samples_strong_adopted),
        'no_strong_candidate_but_final_tampered_samples': sorted({
            sid for sid, a in audits.items()
            if (a.get('summary') or {}).get('no_strong_candidate_but_final_tampered')}),
        'final_tampered_without_cited_strong_candidate_samples': sorted({
            sid for sid, a in audits.items()
            if (a.get('summary') or {}).get(
                'final_tampered_without_cited_strong_candidate')}),
        'tampered_downgraded_after_review': sum(
            len(a.get('downgrade_events_after_review') or [])
            for a in audits.values()),
        'tampered_downgraded_after_review_without_new_evidence': sum(
            1 for a in audits.values()
            for ev in (a.get('downgrade_events_after_review') or [])
            if ev.get('downgraded_without_new_evidence')),
        'tampered_downgraded_after_review_without_new_evidence_to_uncertain': sum(
            1 for a in audits.values()
            for ev in (a.get('downgrade_events_after_review') or [])
            if ev.get('downgraded_without_new_evidence')
            and ev.get('to_local') == 'Uncertain'),
        'tampered_downgraded_after_review_without_new_evidence_to_not_tampered': sum(
            1 for a in audits.values()
            for ev in (a.get('downgrade_events_after_review') or [])
            if ev.get('downgraded_without_new_evidence')
            and ev.get('to_local') == 'Not tampered'),
        'tampered_downgraded_after_review_still_not_tampered_final_samples': sorted(
            sid for sid, a in audits.items()
            if (a.get('downgrade_events_after_review') or [])
            and (a.get('summary') or {}).get('final_local_manipulation')
            in ('Uncertain', 'Not tampered')),
        'tampered_downgraded_events': [
            {'sample_id': sid, **ev}
            for sid, a in audits.items()
            for ev in (a.get('downgrade_events_after_review') or [])],
        'tampered_downgraded_after_final_validation': sum(
            (a.get('summary') or {}).get(
                'tampered_downgraded_after_final_validation', 0)
            for a in audits.values()),
        'review_rounds_total': sum(
            len(a.get('review_rounds') or []) for a in audits.values()),
        'review_rounds_allowing_retest': sum(
            1 for a in audits.values() for x in (a.get('review_rounds') or [])
            if (x.get('permission') or {}).get('retest_allowed')),
        'review_rounds_rewrite_only': sum(
            1 for a in audits.values() for x in (a.get('review_rounds') or [])
            if not (x.get('permission') or {}).get('retest_allowed')),
        'review_rounds_with_model_retest': sum(
            1 for a in audits.values() for x in (a.get('review_rounds') or [])
            if x.get('model_action') in ('retest', 'call')),
        'review_rounds_with_model_rewrite': sum(
            1 for a in audits.values() for x in (a.get('review_rounds') or [])
            if x.get('model_action') in ('rewrite_verdict', 'rewrite')),
        'candidate_strength_reviews': sum(
            (a.get('summary') or {}).get('candidate_strength_reviews', 0)
            for a in audits.values()),
        'unfinished_local_investigation_direct_close_samples': [
            sid for sid, a in audits.items()
            if (a.get('summary') or {}).get(
                'unfinished_local_investigation_direct_close')],
        'unfinished_local_investigation_reason_raw': {
            sid: (a.get('summary') or {}).get(
                'unfinished_local_investigation_reason_raw')
            for sid, a in audits.items()
            if (a.get('summary') or {}).get(
                'unfinished_local_investigation_direct_close')},
    }
    return cand_rows, audits, {
        'summary': summary,
        'aggregate': avg,
        'candidates': cand_rows,
    }


def audit_review_rows(records, traces):
    rows = []
    for rec in records:
        sid = rec['sample_id']
        trace = traces[sid]
        fv = trace.get('final_verdict') or {}
        audit = fv.get('review_action_permission_audit') or {}
        for rr in audit.get('rounds') or []:
            perm = rr.get('permission') or {}
            fb = rr.get('feedback_text') or ''
            entries = rr.get('review_entries') or []
            problem = fb
            rows.append({
                'sample_id': sid,
                'dataset': rec.get('dataset'),
                'review_round_id': rr.get('review_round_id'),
                'feedback_turn': rr.get('feedback_turn'),
                'source_verdict_round_index': rr.get('source_verdict_round_index'),
                'source_verdict': rr.get('source_verdict'),
                'review_types': rr.get('review_types') or [
                    e.get('kind') for e in entries],
                'issues': [i for e in entries for i in (e.get('issues') or [])],
                'substantive': any(e.get('substantive') for e in entries),
                'permission': perm,
                'protocol_mode': perm.get('protocol_mode'),
                'retest_allowed': perm.get('retest_allowed'),
                'allowed_tools': perm.get('allowed_tools') or [],
                'model_action': rr.get('model_action'),
                'model_protocol_mode': rr.get('model_protocol_mode'),
                'called_tools': rr.get('called_tools') or [],
                'model_verdict': rr.get('model_verdict'),
                'model_local_manipulation': rr.get('model_local_manipulation'),
                'judgment_after_review': rr.get('judgment_after_review'),
                'new_evidence_added_after_review': rr.get(
                    'new_evidence_added_after_review'),
                'new_tools_after_review': rr.get('new_tools_after_review') or [],
                'downgraded_without_new_evidence': rr.get(
                    'downgraded_without_new_evidence'),
                'refused_attempts': rr.get('refused_attempts') or [],
                'feedback_text': fb,
                'model_output': rr.get('model_output'),
                'model_report': rr.get('model_report'),
                'model_reasoning': rr.get('model_reasoning'),
                'model_synthesis': rr.get('model_synthesis'),
                'wording': {
                    'has_135_footer': '本轮允许的动作：' in fb,
                    'has_135_choose': '你可以自主选择补测' in fb,
                    'has_main_coverage_call': (
                        '请先调用其中一位' in fb
                        or '请先输出一个局部 <call_x> 再结案' in fb),
                    'has_main_candidate_call': '若需要补测，只输出一个 <call_x>' in fb,
                    'has_main_closing_gap': '若要补测：只输出一个对应的 <call_x>' in fb,
                    'has_main_local_closing': '请按最新工具状态重写结案文本' in fb,
                    'mentions_call_tag': '<call_' in fb or '<call_x>' in fb,
                },
            })
    return rows


def review_summary(review_rows, conflict_rounds_by_arm=None):
    by_kind = Counter()
    for r in review_rows:
        for k in r['review_types']:
            by_kind[k] += 1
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
        'wording_135_footer_rounds': sum(
            r['wording']['has_135_footer'] for r in review_rows),
        'wording_135_choose_rounds': sum(
            r['wording']['has_135_choose'] for r in review_rows),
        'wording_main_coverage_rounds': sum(
            r['wording']['has_main_coverage_call'] for r in review_rows),
        'wording_main_candidate_rounds': sum(
            r['wording']['has_main_candidate_call'] for r in review_rows),
        'wording_main_closing_gap_rounds': sum(
            r['wording']['has_main_closing_gap'] for r in review_rows),
        'wording_main_local_closing_rounds': sum(
            r['wording']['has_main_local_closing'] for r in review_rows),
        'protocol_permission_mismatches': [
            r['sample_id'] for r in review_rows
            if r['model_protocol_mode'] is not None
            and r['protocol_mode'] != r['model_protocol_mode']
            and r['model_action'] != 'call_refused_final_permission'],
        'retest_samples': sorted({
            r['sample_id'] for r in review_rows
            if r['model_action'] == 'retest'}),
        'retest_rounds': [
            {k: r[k] for k in (
                'sample_id', 'review_round_id', 'review_types',
                'allowed_tools', 'called_tools', 'model_verdict',
                'model_local_manipulation', 'judgment_after_review',
                'new_evidence_added_after_review', 'new_tools_after_review')}
            for r in review_rows if r['model_action'] == 'retest'],
        'candidate_strength_review_rounds': [
            {k: r[k] for k in (
                'sample_id', 'review_round_id', 'review_types',
                'model_action', 'called_tools', 'judgment_after_review',
                'new_evidence_added_after_review')}
            for r in review_rows
            if any(k == 'local_closing' for k in r['review_types'])
            and any(x == 'tampered_without_strong_candidate'
                    for x in r['issues'])],
    }


def mask_miss_analysis(records, traces, audits, arm):
    rows = []
    for rec in records:
        if not rec.get('mask_path'):
            continue
        sid = rec['sample_id']
        trace = traces[sid]
        mb = base.mask_bbox(rec['mask_path'])
        order = rec.get('executed_order') or []
        local_called = [t for t in order if t in ('trufor', 'pim')]
        audit = audits.get(sid) or {}
        fv = trace.get('final_verdict') or {}
        # latest candidate_regions
        cands = []
        for token in reversed(trace.get('evidence_chain') or []):
            if isinstance(token.get('candidate_regions'), list):
                cands = [c for c in token.get('candidate_regions') or []
                         if isinstance(c, dict)]
                break
        best_bbox_iou = 0.0
        best_pixel_iou = 0.0
        any_strong_hit = False
        hit_count = 0
        hit_details = []
        for c in cands:
            if not _candidate_is_local(c):
                continue
            if c.get('bbox_normalized_1000') == [0, 0, 1000, 1000]:
                continue
            bb = c.get('bbox_normalized_1000')
            biou = base.bbox_iou(bb, mb) if mb and bb else 0.0
            piou = a129.raster_bbox_iou(bb, rec.get('mask_path')) if bb else 0.0
            strong = bool(_candidate_is_strong(c))
            hit = (biou >= 0.1 or piou >= 0.1)
            if hit:
                hit_count += 1
                if strong:
                    any_strong_hit = True
            best_bbox_iou = max(best_bbox_iou, biou)
            best_pixel_iou = max(best_pixel_iou, piou)
            hit_details.append({
                'candidate_id': c.get('candidate_id'),
                'bbox': bb,
                'strong': strong,
                'bbox_iou_to_truth': round(biou, 4),
                'pixel_iou_to_truth': round(piou, 4),
                'hit': hit,
            })
        # downgrade without new evidence: audit or conversation history
        downgrade_wo_new = False
        downgrade_info = None
        for ev in audit.get('downgrade_events_after_review') or []:
            if (ev.get('from_local') == 'Tampered'
                    and ev.get('to_local') in ('Uncertain', 'Not tampered')
                    and not ev.get('new_evidence_added')):
                downgrade_wo_new = True
                downgrade_info = {
                    'from_local': ev.get('from_local'),
                    'to_local': ev.get('to_local'),
                    'received_review_round_id': ev.get('received_review_round_id'),
                    'new_evidence_added': ev.get('new_evidence_added'),
                }
                break
        if not downgrade_wo_new and not audit.get('review_rounds'):
            # Generic fallback for §14.130 main traces without audit fields:
            # walk gpt turns; a Tampered->Uncertain/Not tampered change between
            # two verdicts with no tool-call turn in between is a no-new-
            # evidence downgrade.
            prev_local_v = None
            calls_between = 0
            for turn in trace.get('conversations') or []:
                if turn.get('from') != 'gpt':
                    continue
                raw = turn.get('value') or ''
                if '<call_' in raw and not Parser.parse_verdict(raw):
                    calls_between += 1
                    continue
                vv = Parser.parse_verdict(raw) or {}
                if not vv.get('verdict'):
                    continue
                cur_local_v = vv.get('local_manipulation')
                if (prev_local_v == 'Tampered'
                        and cur_local_v in ('Uncertain', 'Not tampered')
                        and calls_between == 0):
                    downgrade_wo_new = True
                    downgrade_info = {
                        'from_local': prev_local_v,
                        'to_local': cur_local_v,
                        'received_review_round_id': None,
                        'new_evidence_added': False,
                        'source': 'conversation_verdict_history',
                    }
                    break
                prev_local_v = cur_local_v
                calls_between = 0
        final_local = rec.get('local_manipulation')
        is_miss = final_local != 'Tampered'
        if not is_miss:
            primary = 'local_correct_tampered'
        elif downgrade_wo_new:
            primary = '5_review_downgrade_without_new_evidence'
        elif not local_called:
            primary = '1_no_local_expert_called'
        elif any_strong_hit:
            primary = '4_strong_candidate_hit_not_adopted'
        elif hit_count > 0:
            primary = '3_candidate_hit_weak_response_or_reliability'
        elif local_called:
            primary = '2_expert_called_no_candidate_hit'
        else:
            primary = '6_other_format_budget_controller'
        # multi flags
        multi = []
        if not local_called:
            multi.append('no_local_expert_called')
        if local_called and hit_count == 0:
            multi.append('called_no_hit')
        if hit_count > 0:
            multi.append('candidate_hit')
        if any_strong_hit:
            multi.append('strong_hit')
        if any_strong_hit and final_local != 'Tampered':
            multi.append('strong_hit_not_adopted')
        if hit_count > 0 and not any_strong_hit:
            multi.append('hit_weak_evidence')
        if downgrade_wo_new:
            multi.append('review_downgrade_without_new_evidence')
        if (rec.get('format_retries') or 0) > 0 or rec.get('verdict_validation_failed'):
            multi.append('format_or_validation_event')
        rows.append({
            'sample_id': sid,
            'dataset': rec.get('dataset'),
            'truth_label': rec.get('label'),
            'verdict': rec.get('verdict'),
            'local': final_local,
            'local_correct': final_local == 'Tampered',
            'executed_order': order,
            'local_tools_called': local_called,
            'candidate_count': len([c for c in cands if _candidate_is_local(c)]),
            'hit_count': hit_count,
            'best_bbox_iou_to_truth': round(best_bbox_iou, 4),
            'best_pixel_iou_to_truth': round(best_pixel_iou, 4),
            'any_strong_hit': any_strong_hit,
            'hit_details': hit_details,
            'downgrade_without_new_evidence': downgrade_info,
            'primary_cause': primary,
            'multi_flags': multi,
            'format_retries': rec.get('format_retries'),
            'protocol_violations': rec.get('protocol_violations'),
        })
    summary = {
        'arm': arm,
        'edited_total': len(rows),
        'local_correct': sum(r['local_correct'] for r in rows),
        'local_miss': sum(not r['local_correct'] for r in rows),
        'primary_cause_counts_all': dict(Counter(
            r['primary_cause'] for r in rows)),
        'primary_cause_counts_misses': dict(Counter(
            r['primary_cause'] for r in rows if not r['local_correct'])),
        'multi_flag_counts_misses': dict(Counter(
            f for r in rows if not r['local_correct'] for f in r['multi_flags'])),
        'local_tools_called_misses': sum(
            1 for r in rows if not r['local_correct'] and r['local_tools_called']),
        'no_local_tools_called_misses': sum(
            1 for r in rows if not r['local_correct']
            and not r['local_tools_called']),
        'candidate_hit_misses': sum(
            1 for r in rows if not r['local_correct'] and r['hit_count'] > 0),
        'strong_hit_misses': sum(
            1 for r in rows if not r['local_correct'] and r['any_strong_hit']),
        'downgrade_without_new_evidence_misses': sum(
            1 for r in rows if not r['local_correct']
            and r['downgrade_without_new_evidence']),
    }
    return rows, summary


def unedited_fp_analysis(records, traces, audits):
    rows = []
    for rec in records:
        if rec.get('mask_path'):
            continue
        sid = rec['sample_id']
        audit = audits.get(sid) or {}
        cands = audit.get('candidates') or []
        if not cands and rec.get('local_manipulation') != 'Tampered':
            # still no candidate: record zero summary maybe only include
            # samples with TP-like signals for detail.
            continue
        fv = traces[sid].get('final_verdict') or {}
        raw_final = ''
        for turn in reversed(traces[sid].get('conversations') or []):
            if turn.get('from') == 'gpt':
                raw_final = turn.get('value') or ''
                break
        text = ' '.join(filter(None, [
            raw_final, fv.get('report') or '', fv.get('synthesis') or '']))
        tags = []
        if re.search(r'水印|watermark|Imagen|logo|文字|时间戳', text, re.I):
            tags.append('watermark_text_logo')
        if re.search(r'反射|倒影|镜面|reflection|高光', text, re.I):
            tags.append('reflection_highlight')
        if re.search(r'边缘|纹理|叶片|羽毛|毛发|岩石|轮廓|树枝|自然', text, re.I):
            tags.append('natural_edge_texture')
        if re.search(r'生成纹理|平滑|合成感|金属|光照|过于光滑|理想化', text, re.I):
            tags.append('generation_texture_lighting')
        if any((c.get('expert_sources') == ['pim']
                or (c.get('expert_sources') or []) == ['pim'])
               for c in cands):
            tags.append('pim_only_candidate')
        rows.append({
            'sample_id': sid,
            'dataset': rec.get('dataset'),
            'verdict': rec.get('verdict'),
            'local': rec.get('local_manipulation'),
            'local_fp': rec.get('local_manipulation') == 'Tampered',
            'executed_order': rec.get('executed_order'),
            'candidate_count': len(cands),
            'strong_candidate_count': sum(
                bool(c.get('is_strong_candidate')) for c in cands),
            'strong_not_adopted': sum(
                1 for c in cands if c.get('is_strong_candidate')
                and not c.get('adopted_as_tampered')),
            'candidate_outcomes': [c.get('outcome_class') for c in cands],
            'pim_only_candidate': any(
                (c.get('expert_sources') or []) == ['pim'] for c in cands),
            'heuristic_source_tags': tags,
            'final_reasoning_excerpt': (Parser.parse_reasoning(raw_final) or '')[:800],
            'final_report_excerpt': (rec.get('report') or '')[:600],
        })
    return rows, {
        'unedited_total': 42,
        'samples_with_candidates_or_fp': len(rows),
        'local_fp_samples': [r['sample_id'] for r in rows if r['local_fp']],
        'strong_candidate_samples': [r['sample_id'] for r in rows
                                     if r['strong_candidate_count']],
        'pim_only_candidate_samples': [r['sample_id'] for r in rows
                                       if r['pim_only_candidate']],
        'heuristic_source_tag_counts': dict(Counter(
            t for r in rows for t in r['heuristic_source_tags'])),
    }


def visible_local_packs(trace):
    """Yield model-visible local evidence JSON packs from the conversation."""
    for turn in trace.get('conversations') or []:
        if turn.get('from') != 'user':
            continue
        val = (turn.get('value') or '').strip()
        if not val.startswith('{'):
            continue
        try:
            pack = json.loads(val)
        except Exception:  # noqa: BLE001
            continue
        if isinstance(pack, dict) and pack.get('expert') in ('trufor', 'pim'):
            yield pack


def candidate_delivery_audit(records, traces):
    """§14.138 check: structured strength fields really delivered to model."""
    rows = []
    total_pack_candidates = 0
    complete = 0
    per_source_total = 0
    per_source_complete = 0
    mismatch = []
    missing_fields = Counter()
    samples_with_delivery = set()
    for rec in records:
        sid = rec['sample_id']
        trace = traces[sid]
        for pack in visible_local_packs(trace):
            for cand in pack.get('candidate_regions') or []:
                if not isinstance(cand, dict):
                    continue
                total_pack_candidates += 1
                samples_with_delivery.add(sid)
                cid = cand.get('candidate_id')
                ok = True
                for key in ('source', 'strong_candidate', 'strength_basis',
                            'response_band'):
                    if key not in cand:
                        missing_fields[key] += 1
                        ok = False
                for expert, item in (cand.get('per_source') or {}).items():
                    if not isinstance(item, dict):
                        continue
                    per_source_total += 1
                    ps_ok = True
                    for key in ('source', 'mean_response', 'response_band',
                                'strong_candidate', 'strength_basis'):
                        if key not in item:
                            missing_fields[f'per_source.{key}'] += 1
                            ps_ok = False
                    if expert == 'trufor' and 'reliability_band' not in item:
                        missing_fields['per_source.reliability_band'] += 1
                        ps_ok = False
                    if ps_ok:
                        per_source_complete += 1
                if ok:
                    complete += 1
                # expected strong status from per-source values
                per = cand.get('per_source') or {}
                expected = False
                for expert, item in per.items():
                    if not isinstance(item, dict):
                        continue
                    if expert == 'trufor':
                        mean = item.get('mean_response'); rel = item.get('reliability')
                        if isinstance(mean, (int, float)) and isinstance(rel, (int, float)):
                            expected = expected or (mean >= 0.75 and rel >= 0.60)
                    if expert == 'pim':
                        mean = item.get('mean_response')
                        if isinstance(mean, (int, float)):
                            expected = expected or (mean >= 0.90)
                if bool(cand.get('strong_candidate')) != expected:
                    mismatch.append({
                        'sample_id': sid, 'candidate_id': cid,
                        'delivered_strong': cand.get('strong_candidate'),
                        'expected_strong': expected,
                        'per_source': {k: {kk: vv for kk, vv in v.items()
                                           if kk in ('mean_response', 'reliability')}
                                       for k, v in per.items() if isinstance(v, dict)}})
                rows.append({
                    'sample_id': sid, 'expert': pack.get('expert'),
                    'candidate_id': cid, 'sources': cand.get('sources'),
                    'strong_candidate': cand.get('strong_candidate'),
                    'strength_basis': cand.get('strength_basis'),
                    'response_band': cand.get('response_band'),
                    'reliability_band': cand.get('reliability_band'),
                    'per_source_strength': {
                        k: {kk: vv for kk, vv in v.items()
                            if kk in ('strong_candidate', 'strength_basis',
                                      'response_band', 'reliability_band',
                                      'mean_response', 'reliability')}
                        for k, v in (cand.get('per_source') or {}).items()
                        if isinstance(v, dict)},
                })
    return rows, {
        'samples_with_delivered_local_pack': len(samples_with_delivery),
        'candidate_entries_delivered': total_pack_candidates,
        'candidate_entries_with_all_top_fields': complete,
        'per_source_entries_delivered': per_source_total,
        'per_source_entries_with_fields': per_source_complete,
        'missing_field_counts': dict(missing_fields),
        'strong_flag_mismatches': mismatch,
    }


def local_closing_audit(records, traces, arm):
    rows = []
    samples = {}
    for rec in records:
        sid = rec['sample_id']
        trace = traces[sid]
        checks = (trace.get('final_verdict') or {}).get('last_check_checks') or []
        for idx, chk in enumerate(checks):
            if chk.get('kind') != 'local_closing':
                continue
            rows.append({
                'sample_id': sid, 'dataset': rec.get('dataset'),
                'turn': chk.get('turn'), 'issues': chk.get('issues') or [],
                'evidence_ids': chk.get('evidence_ids') or [],
                'called_tool': chk.get('called_tool'),
                'allows_retest': chk.get('allows_retest'),
                'action_permission': chk.get('action_permission'),
                'after_check': chk.get('after_check'),
            })
            samples.setdefault(sid, []).append(chk)
    repeated = []
    for sid, checks in samples.items():
        ekeys = {tuple(sorted(chk.get('evidence_ids') or [])) for chk in checks}
        if len(checks) >= 2 and len(ekeys) >= 2:
            repeated.append(sid)
    return rows, {
        'arm': arm,
        'local_closing_checks_total': len(rows),
        'samples_with_local_closing': len(samples),
        'samples_with_local_closing_checks': {
            sid: len(v) for sid, v in sorted(samples.items())},
        'samples_rechecked_after_new_evidence': sorted(repeated),
        'recheck_after_new_evidence_count': sum(
            max(0, len(samples[sid]) - 1) for sid in repeated),
    }


def numeric_validation_audit(records, traces, arm):
    """Stored evidence_check stats (C) + current-ledger offline recheck."""
    rows = []
    summary = Counter()
    kinds = Counter()
    status_counts = Counter()
    correction_incomplete = Counter()
    false_interval_flags = []
    invented_threshold_misses = []
    # Match the runtime ledger's mapping: canonical source -> call ID only.
    # Extra reverse entries (e.g. 'trufor': 'trufor') create alias-only
    # pseudo-sources that steal the real expert's words and produce bogus
    # fabricated_expert_result findings offline.
    tool_names = {'probe_dino_expert': 'probe', 'trufor_expert': 'trufor',
                  'pim_expert': 'pim'}
    for rec in records:
        sid = rec['sample_id']
        trace = traces[sid]
        fv = trace.get('final_verdict') or {}
        stored = fv.get('evidence_check') or rec.get('evidence_check') or {}
        if stored:
            summary['stored_evidence_checks'] += 1
            st = stored.get('status') or 'unknown'
            status_counts[st] += 1
            if st == 'failed':
                summary['stored_failed'] += 1
                ci = stored.get('correction_incomplete')
                if ci:
                    correction_incomplete[ci] += 1
            for f in stored.get('findings') or []:
                kinds['stored.' + str(f.get('kind'))] += 1
            for f in stored.get('after_correction') or []:
                kinds['after_correction.' + str(f.get('kind'))] += 1
        # Offline current-ledger findings on the final model text
        gpt = [t.get('value') or '' for t in trace.get('conversations') or []
               if t.get('from') == 'gpt']
        final_text = gpt[-1] if gpt else ''
        system_texts = [t.get('value') or '' for t in trace.get('conversations') or []
                        if t.get('from') == 'user'
                        and str(t.get('value') or '').startswith('[System:')]
        try:
            led = NumericLedger.from_session(
                trace.get('evidence_chain') or [],
                skipped_sources=rec.get('skipped_sources') or [],
                served=['probe_dino_expert', 'trufor_expert', 'pim_expert'],
                system_texts=system_texts, tool_names=tool_names,
                strict_local_aliases=False)
            findings = led.findings(final_text)
        except Exception as exc:  # noqa: BLE001
            findings = []
            summary['offline_ledger_errors'] += 1
        fk = Counter(f.get('kind') for f in findings)
        for k, v in fk.items():
            kinds['offline.' + str(k)] += v
        if fk:
            summary['samples_with_offline_findings'] += 1
        # legal interval must not be flagged as fabricated_value
        if re.search(r"\[\s*0\.6\s*,\s*0\.8\s*\)", final_text):
            summary['final_text_has_legal_interval_0.6_0.8'] += 1
            if any(f.get('kind') == 'fabricated_value'
                   and re.search(r'0\.6|0\.8', str(f.get('sentence') or ''))
                   for f in findings):
                false_interval_flags.append(sid)
        # invented >0.3 threshold should be caught by new rule-threshold check
        invented_pat = re.compile(
            r"(可靠性|响应|强档|强候选|阈值)[^。；;\n]{0,24}[>≥]\s*0\.3(?![0-9])")
        if invented_pat.search(final_text):
            summary['final_text_has_invented_0.3_threshold'] += 1
            caught = any(f.get('kind') in (
                'unsupported_rule_threshold', 'fabricated_value')
                and '0.3' in str(f.get('sentence') or '') for f in findings)
            if not caught:
                invented_threshold_misses.append(sid)
        rows.append({
            'sample_id': sid, 'dataset': rec.get('dataset'),
            'stored_status': stored.get('status'),
            'stored_correction_incomplete': stored.get('correction_incomplete'),
            'stored_findings': stored.get('findings') or [],
            'stored_after_correction': stored.get('after_correction') or [],
            'offline_findings': findings,
            'offline_finding_kinds': dict(fk),
        })
    return rows, {
        'arm': arm,
        'stored_evidence_checks': summary.get('stored_evidence_checks', 0),
        'stored_status_counts': dict(status_counts),
        'stored_failed': summary.get('stored_failed', 0),
        'correction_incomplete_counts': dict(correction_incomplete),
        'finding_kind_counts': dict(kinds),
        'samples_with_offline_findings': summary.get(
            'samples_with_offline_findings', 0),
        'offline_ledger_errors': summary.get('offline_ledger_errors', 0),
        'final_text_has_legal_interval_0.6_0.8': summary.get(
            'final_text_has_legal_interval_0.6_0.8', 0),
        'false_interval_fabricated_value_samples': false_interval_flags,
        'final_text_has_invented_0.3_threshold': summary.get(
            'final_text_has_invented_0.3_threshold', 0),
        'invented_threshold_missed_samples': invented_threshold_misses,
    }


def pim_region_audit(records, traces):
    """PIM requested-region delivery + raw-cache numeric verification."""
    import cv2
    import numpy as np
    from pathlib import Path as _Path
    cache = _Path('/root/autodl-tmp/innovation_project_baseline60/'
                  'sft_data/five_dataset_baseline60_20261206/cache')
    wpath = _Path('/root/autodl-tmp/third_party/pim/weights/ckpt.pth')
    phash = hashlib.sha256(wpath.read_bytes()).hexdigest() if wpath.exists() else None
    rows = []
    summary = Counter()
    mismatches = []
    for rec in records:
        sid = rec['sample_id']
        trace = traces[sid]
        fv = trace.get('final_verdict') or {}
        # model call with <call_pim>
        calls = (trace.get('metadata') or {}).get('model_calls') or []
        pim_call_idx = None
        pim_call_bbox_text = None
        for i, call in enumerate(calls):
            raw = call.get('raw_output') or ''
            m = re.search(r'<call_pim(?:>|\s*>)?\s*(\[[^\]]*\])?\s*</call_pim>', raw)
            if m:
                pim_call_idx = i
                pim_call_bbox_text = m.group(1)
                break
        for tok in trace.get('evidence_chain') or []:
            if tok.get('source') != 'pim_expert':
                continue
            check = tok.get('pim_region_check')
            summary['pim_tokens'] += 1
            if not isinstance(check, dict):
                summary['missing_pim_region_check'] += 1
                rows.append({'sample_id': sid, 'has_check': False})
                continue
            req = check.get('requested_region')
            priors = check.get('prior_candidate_regions') or []
            indep = check.get('independent_candidates') or []
            summary['with_requested_region'] += int(isinstance(req, dict))
            summary['with_prior_candidate_regions'] += int(bool(priors))
            summary['with_independent_candidates'] += int(bool(indep))
            if isinstance(req, dict):
                summary['requested_zero_high_response'] += int(
                    int(req.get('high_response_pixels') or 0) == 0)
                summary['requested_same_region_support_true'] += int(
                    bool(req.get('same_region_support')))
                if req.get('candidate_id'):
                    summary['requested_matched_candidate'] += 1
            # verify requested-region numbers against raw PIM map cache
            verified = None
            if isinstance(req, dict) and phash and _Path(rec['path']).exists():
                try:
                    img = cv2.imread(rec['path'])
                    h, w = img.shape[:2]
                    d = hashlib.sha256()
                    d.update(np.ascontiguousarray(img).tobytes())
                    d.update(b'|'); d.update(phash.encode('ascii'))
                    d.update(b'|pim-v1|0.5')
                    key = d.hexdigest()[:24]
                    mp = cache / 'pim_raw' / key / 'map.npz'
                    if mp.exists():
                        pm = np.load(mp)['map_uint8'].astype(np.float32) / 255.0
                        if pm.shape[:2] != (h, w):
                            pm = cv2.resize(pm, (w, h), interpolation=cv2.INTER_LINEAR)
                        b = req.get('bbox') or []
                        if len(b) == 4:
                            y0 = int(round(b[0] / 1000 * h)); x0 = int(round(b[1] / 1000 * w))
                            y1 = max(y0 + 1, int(round(b[2] / 1000 * h)))
                            x1 = max(x0 + 1, int(round(b[3] / 1000 * w)))
                            sub = pm[y0:y1, x0:x1]
                            actual = {
                                'mean_response': round(float(sub.mean()), 6),
                                'peak_response': round(float(sub.max()), 6),
                                'high_response_fraction': round(float((sub >= 0.5).mean()), 6),
                                'high_response_pixels': int((sub >= 0.5).sum()),
                            }
                            ok = (abs(float(req.get('mean_response') or 0) - actual['mean_response']) <= 1e-4
                                  and abs(float(req.get('peak_response') or 0) - actual['peak_response']) <= 1e-4
                                  and abs(float(req.get('high_response_fraction') or 0) - actual['high_response_fraction']) <= 1e-4
                                  and int(req.get('high_response_pixels') or 0) == actual['high_response_pixels'])
                            verified = ok
                            summary['raw_map_verified'] += 1
                            if not ok:
                                mismatches.append({
                                    'sample_id': sid, 'reported': {
                                        k: req.get(k) for k in actual},
                                    'actual_from_map': actual})
                except Exception:  # noqa: BLE001
                    verified = None
            # model-visible pack includes pim_region_check?
            visible_has = any(
                pack.get('expert') == 'pim' and
                pack.get('evidence_id') == tok.get('evidence_id') and
                isinstance(pack.get('pim_region_check'), dict)
                for pack in visible_local_packs(trace))
            summary['visible_pack_has_pim_region_check'] += int(visible_has)
            # post-PIM model text
            post_text = ''
            if pim_call_idx is not None:
                for call in calls[pim_call_idx + 1:]:
                    raw = call.get('raw_output') or ''
                    if '<verdict>' in raw:
                        post_text = raw
                        break
            rows.append({
                'sample_id': sid, 'has_check': True,
                'has_visible_pack_check': visible_has,
                'model_pim_call_bbox_text': pim_call_bbox_text,
                'requested_region': req,
                'prior_candidate_regions': priors,
                'independent_candidates': indep,
                'actual_high_response': check.get('actual_high_response'),
                'raw_map_verified': verified,
                'post_pim_mentions_requested': bool(
                    isinstance(req, dict) and (
                        str(req.get('candidate_id') or '') in post_text or
                        '请求区域' in post_text or '请求框' in post_text)),
                'post_pim_mentions_independent': any(
                    str(cid) in post_text for cid in indep),
                'post_pim_verdict_excerpt': post_text[:1400],
            })
    return rows, {
        'pim_tokens': summary['pim_tokens'],
        'missing_pim_region_check': summary['missing_pim_region_check'],
        'with_requested_region': summary['with_requested_region'],
        'with_prior_candidate_regions': summary['with_prior_candidate_regions'],
        'with_independent_candidates': summary['with_independent_candidates'],
        'requested_zero_high_response': summary['requested_zero_high_response'],
        'requested_same_region_support_true': summary[
            'requested_same_region_support_true'],
        'requested_matched_candidate': summary['requested_matched_candidate'],
        'visible_pack_has_pim_region_check': summary[
            'visible_pack_has_pim_region_check'],
        'raw_map_verified': summary['raw_map_verified'],
        'raw_map_mismatches': mismatches,
        'samples_missing_check': [r['sample_id'] for r in rows
                                  if not r.get('has_check')],
    }


def pim_contribution_audit(records, traces, truth_by_id):
    rows = []
    for rec in records:
        sid = rec['sample_id']
        if 'pim' not in (rec.get('executed_order') or []):
            continue
        trace = traces[sid]
        calls = (trace.get('metadata') or {}).get('model_calls') or []
        pim_idx = None
        for i, call in enumerate(calls):
            raw = call.get('raw_output') or ''
            if '<call_pim' in raw:
                pim_idx = i
                break
        def verdict_at(raw):
            mm = list(re.finditer(r'<verdict>\s*(\{.*?\})\s*</verdict>',
                                  raw or '', re.S))
            if not mm:
                return None
            try:
                return json.loads(mm[-1].group(1))
            except Exception:  # noqa: BLE001
                return None
        pre = None
        if pim_idx is not None:
            for call in reversed(calls[:pim_idx]):
                v = verdict_at(call.get('raw_output'))
                if v:
                    pre = v
                    break
        post = None
        if pim_idx is not None:
            for call in calls[pim_idx + 1:]:
                v = verdict_at(call.get('raw_output'))
                if v:
                    post = v
                    break
        tok = next((t for t in trace.get('evidence_chain') or []
                    if t.get('source') == 'pim_expert'), None)
        check = (tok or {}).get('pim_region_check') or {}
        req = check.get('requested_region')
        cands = (tok or {}).get('candidate_regions') or []
        same_region = [
            {'candidate_id': c.get('candidate_id'),
             'mask_iou': (c.get('overlap') or {}).get('mask_iou'),
             'sources': c.get('sources')}
            for c in cands if 'pim' in (c.get('sources') or [])
            and 'trufor' in (c.get('sources') or [])]
        truth = truth_by_id.get(sid) or {}
        final = rec.get('local_manipulation')
        pre_l = (pre or {}).get('local_manipulation')
        post_l = (post or {}).get('local_manipulation')
        # simple contribution label; detailed semantic labels are in the report
        if pre_l != post_l:
            change = 'changed'
        else:
            change = 'unchanged'
        rows.append({
            'sample_id': sid, 'dataset': rec.get('dataset'),
            'truth_label': truth.get('label'),
            'truth_local': truth.get('local_manipulation'),
            'pre_pim_local': pre_l, 'post_pim_local': post_l,
            'final_verdict': rec.get('verdict'), 'final_local': final,
            'local_change_pre_to_post': change,
            'final_local_correct': final == truth.get('local_manipulation'),
            'pim_requested_region': req,
            'pim_same_region_merged': same_region,
            'pim_independent_candidates': check.get('independent_candidates') or [],
            'pim_actual_high_response': check.get('actual_high_response'),
        })
    return rows, {
        'pim_samples': len(rows),
        'pre_to_post_changed': sum(
            r['local_change_pre_to_post'] == 'changed' for r in rows),
        'pre_to_post_unchanged': sum(
            r['local_change_pre_to_post'] == 'unchanged' for r in rows),
        'rows': rows,
    }


def write_csv(path, rows):
    if not rows:
        Path(path).write_text('', encoding='utf-8')
        return
    keys = []
    for r in rows:
        for k in r.keys():
            if k not in keys:
                keys.append(k)
    with Path(path).open('w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=keys, extrasaction='ignore')
        w.writeheader()
        for r in rows:
            flat = {}
            for k, v in r.items():
                flat[k] = json.dumps(v, ensure_ascii=False) if isinstance(
                    v, (dict, list)) else v
            w.writerow(flat)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cats = truth_map()
    traces = {arm: {} for arm in ARMS}
    records_by = {}
    rows_by = {}
    for arm in ARMS:
        recs = load_arm(arm)
        for r in recs:
            # store in nested map keyed arm:sample later
            pass
        rows = a129.enrich_rows(recs, '127', {})
        # enrich validates raw_final from trace_path; B trace absolute works
        for r in rows:
            r['truth_category'] = cats.get(r['sample_id'])
        records_by[arm] = recs
        rows_by[arm] = rows
        for r in recs:
            traces[arm][r['sample_id']] = trace_of(r)
    search = {arm: {r['sample_id']: r for r in rows_by[arm]} for arm in ARMS}

    # enriched fix for B raw_final if needed: raw_final may be None due path;
    # compute fresh for all arms from trace cache
    for arm in ARMS:
        for r in rows_by[arm]:
            trace = traces[arm].get(r['sample_id']) or {}
            assistant = [t.get('value') or '' for t in trace.get('conversations') or []
                         if t.get('from') == 'gpt']
            r['raw_final'] = assistant[-1] if assistant else ''
            r['evidence'] = [
                {'tool': t.get('call_id') or t.get('source'),
                 'evidence_id': t.get('evidence_id')}
                for t in trace.get('evidence_chain') or []]

    # metrics
    metrics = {}
    for arm in ARMS:
        recs = records_by[arm]
        trace_cache = traces[arm]
        code = recs[0].get('record_schema') if recs else ''
        # extended_metrics expects rows + recs; create merged view
        merged = []
        byid = {r['sample_id']: r for r in rows_by[arm]}
        for rec in recs:
            m = dict(byid[rec['sample_id']])
            m.update(rec)
            merged.append(m)
        # use base metrics from enriched rows, extras from rec
        m = a129.metrics(rows_by[arm])
        extras = {
            'first_tool_counts': dict(m.get('first_tool_counts') or {}),
            'order_len_counts': {},
            'only_probe_samples': [],
            'local_expert_coverage': 0,
            'edited_local_coverage': 0,
            'pim_calls': 0,
            'dual_local_review_samples': [],
            'review_conflicts': 0,
            'protocol_violations': 0,
            'coverage_failed': 0,
            'joint_issues_any': 0,
            'final_label_conflicts': 0,
            'unfinished_local_direct_close_audit': 0,
            'unfinished_local_direct_close_heuristic': 0,
        }
        order_lens = Counter()
        for rec in recs:
            sid = rec['sample_id']
            trace = trace_cache[sid]
            order = rec.get('executed_order') or []
            order_lens[len(order)] += 1
            if order == ['probe']:
                extras['only_probe_samples'].append(sid)
            if any(t in ('trufor', 'pim') for t in order):
                extras['local_expert_coverage'] += 1
                if rec.get('mask_path'):
                    extras['edited_local_coverage'] += 1
            if 'pim' in order:
                extras['pim_calls'] += 1
            if 'trufor' in order and 'pim' in order:
                extras['dual_local_review_samples'].append(sid)
            _, conflicts = scan_review_conflicts(trace)
            extras['review_conflicts'] += len(conflicts)
            extras['protocol_violations'] += int(rec.get('protocol_violations') or 0)
            if (rec.get('coverage_check') or {}).get('status') == 'failed':
                extras['coverage_failed'] += 1
            if rec.get('joint_verdict_issues'):
                extras['joint_issues_any'] += 1
            if rec.get('verdict_validation_failed') or (
                    rec.get('local_manipulation') == 'Tampered'
                    and rec.get('verdict') != 'Fake'):
                extras['final_label_conflicts'] += 1
            audit = audit_of(rec, trace)
            if (audit.get('summary') or {}).get(
                    'unfinished_local_investigation_direct_close'):
                extras['unfinished_local_direct_close_audit'] += 1
            _, local_measured = local_token_info(trace)
            if not local_measured and rec.get('local_manipulation') in (
                    'Uncertain', 'Not tampered', None, ''):
                extras['unfinished_local_direct_close_heuristic'] += 1
        extras['order_len_counts'] = dict(order_lens)
        m.update(extras)
        m['format_exhausted'] = sum(
            1 for r in recs if not r.get('verdict') or not r.get('local_manipulation'))
        m['protocol_violations'] = extras['protocol_violations']
        metrics[arm] = m

    datasets = {arm: a129.per_dataset(rows_by[arm]) for arm in ARMS}
    categories = {arm: category_metrics(rows_by[arm], cats) for arm in ARMS}

    per_image = []
    for sid in sorted(search['C_14_138']):
        row = {
            'sample_id': sid,
            'dataset': search['C_14_138'][sid].get('dataset'),
            'category': cats.get(sid),
            'truth_label': search['C_14_138'][sid].get('label'),
            'truth_local': search['C_14_138'][sid].get('truth_local'),
        }
        for arm, prefix in (('A_14_130', 'A'), ('B_14_136', 'B'), ('C_14_138', 'C')):
            r = search[arm][sid]
            rec = next(x for x in records_by[arm] if x['sample_id'] == sid)
            row.update({
                f'{prefix}_verdict': r['verdict'],
                f'{prefix}_local': r['local'],
                f'{prefix}_correct': r['overall_correct'],
                f'{prefix}_both': r['both_correct'],
                f'{prefix}_order': '>'.join(r['order']),
                f'{prefix}_calls': r['calls'],
                f'{prefix}_iou_bbox': r.get('iou_bbox'),
                f'{prefix}_iou_pixel': r.get('iou_pixel'),
                f'{prefix}_coverage': (rec.get('coverage_check') or {}).get('status'),
            })
        per_image.append(row)
    write_csv(OUT / 'per_image_3way.csv', per_image)
    (OUT / 'per_image_3way.json').write_text(
        json.dumps(per_image, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    # reviews
    reviews_by_arm = {}
    review_summaries = {}
    conflicts_detail = {}
    for arm in ARMS:
        recs = records_by[arm]
        traces_map = traces[arm]
        conflict_all = {}
        for rec in recs:
            sid = rec['sample_id']
            rv, cf = scan_review_conflicts(traces_map[sid])
            if cf:
                conflict_all[sid] = cf
        conflicts_detail[arm] = conflict_all
        if arm == 'C_14_138':
            rrows = audit_review_rows(recs, traces_map)
            review_summaries[arm] = review_summary(rrows)
            review_summaries[arm]['old_style_conflict_rounds'] = sum(
                len(v) for v in conflict_all.values())
            review_summaries[arm]['old_style_conflict_samples'] = sorted(conflict_all)
        elif arm == 'B_14_136':
            rrows = audit_review_rows(recs, traces_map)
            review_summaries[arm] = review_summary(rrows)
            review_summaries[arm]['old_style_conflict_rounds'] = sum(
                len(v) for v in conflict_all.values())
            review_summaries[arm]['old_style_conflict_samples'] = sorted(conflict_all)
        else:
            # A summary from conversations scan
            total_reviews = 0
            actions = Counter()
            sample_rows = []
            for rec in recs:
                sid = rec['sample_id']
                rv, cf = scan_review_conflicts(traces_map[sid])
                total_reviews += len(rv)
                for x in rv:
                    actions[x['next_action']] += 1
                    sample_rows.append({'sample_id': sid, **x})
            review_summaries[arm] = {
                'review_rounds_total': total_reviews,
                'next_action_counts': dict(actions),
                'old_style_conflict_rounds': sum(
                    len(v) for v in conflict_all.values()),
                'old_style_conflict_samples': sorted(conflict_all),
            }
            rrows = sample_rows
        reviews_by_arm[arm] = rrows
    write_csv(OUT / 'C_review_permission_rounds.csv', reviews_by_arm['C_14_138'])
    (OUT / 'review_permission_audit.json').write_text(
        json.dumps({
            'summary_by_arm': review_summaries,
            'conflicts_by_arm': conflicts_detail,
            'rounds_C': reviews_by_arm['C_14_138'],
            'rounds_B': reviews_by_arm['B_14_136'],
        }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    # candidates:
    cand_payload = {}
    cand_summaries = {}
    for arm in ARMS:
        recs = records_by[arm]
        crows, audits, rep = candidate_audit_reports(
            recs, traces[arm], rows_by[arm])
        cand_summaries[arm] = rep['summary']
        cand_payload[arm] = rep
    (OUT / 'candidate_adoption_audit.json').write_text(
        json.dumps(cand_payload, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')
    write_csv(OUT / 'C_candidate_adoption_candidates.csv',
              cand_payload['C_14_138']['candidates'])
    write_csv(OUT / 'B_candidate_adoption_candidates.csv',
              cand_payload['B_14_136']['candidates'])
    write_csv(OUT / 'A_candidate_adoption_candidates.csv',
              cand_payload['A_14_130']['candidates'])

    # edited miss causes per arm
    miss_payload = {}
    for arm in ARMS:
        recs = records_by[arm]
        audits = {a['sample_id']: (audit_of(
            a, traces[arm][a['sample_id']])) for a in recs}
        mrows, msum = mask_miss_analysis(recs, traces[arm], audits, arm)
        miss_payload[arm] = {'summary': msum, 'rows': mrows}
        write_csv(OUT / f'{arm.split("_")[0]}_edited_miss_causes.csv', mrows)
    (OUT / 'edited_miss_causes.json').write_text(
        json.dumps(miss_payload, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')

    # unedited high-response/FP analysis per arm
    unedited_payload = {}
    for arm in ARMS:
        recs = records_by[arm]
        audits = {a['sample_id']: audit_of(a, traces[arm][a['sample_id']])
                  for a in recs}
        urows, usum = unedited_fp_analysis(recs, traces[arm], audits)
        unedited_payload[arm] = {'summary': usum, 'rows': urows}
        write_csv(OUT / f'{arm.split("_")[0]}_unedited_fp_sources.csv', urows)
    (OUT / 'unedited_fp_sources.json').write_text(
        json.dumps(unedited_payload, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')

    # §14.138 new audits
    truth_by_id = {x['sample_id']: x for x in load_json(
        C_DIR / 'samples_60.json')['samples']}
    delivery_rows, delivery_summary = candidate_delivery_audit(
        records_by['C_14_138'], traces['C_14_138'])
    write_csv(OUT / 'C_candidate_strength_delivery.csv', delivery_rows)
    (OUT / 'candidate_strength_delivery.json').write_text(
        json.dumps(delivery_summary, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')

    local_closing_summaries = {}
    local_closing_rows = {}
    for arm in ARMS:
        lc_rows, lc_sum = local_closing_audit(
            records_by[arm], traces[arm], arm)
        local_closing_rows[arm] = lc_rows
        local_closing_summaries[arm] = lc_sum
        write_csv(OUT / f'{arm.split("_")[0]}_local_closing_checks.csv', lc_rows)
    (OUT / 'local_closing_recheck_audit.json').write_text(
        json.dumps({'summary_by_arm': local_closing_summaries},
                   ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    numeric_summaries = {}
    for arm in ARMS:
        nrows, nsum = numeric_validation_audit(
            records_by[arm], traces[arm], arm)
        numeric_summaries[arm] = nsum
        write_csv(OUT / f'{arm.split("_")[0]}_numeric_validation_audit.csv', nrows)
    (OUT / 'numeric_validation_audit.json').write_text(
        json.dumps({'summary_by_arm': numeric_summaries},
                   ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    pim_region_rows, pim_region_summary = pim_region_audit(
        records_by['C_14_138'], traces['C_14_138'])
    write_csv(OUT / 'C_pim_region_check.csv', pim_region_rows)
    (OUT / 'pim_region_check_audit.json').write_text(
        json.dumps({'summary': pim_region_summary,
                    'rows': pim_region_rows}, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')

    pim_contrib_rows, pim_contrib_summary = pim_contribution_audit(
        records_by['C_14_138'], traces['C_14_138'], truth_by_id)
    write_csv(OUT / 'C_pim_contribution_calls.csv', pim_contrib_rows)
    (OUT / 'pim_contribution_audit.json').write_text(
        json.dumps(pim_contrib_summary, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')

    # changes C vs A and C vs B
    def changes(new_rows, old_rows, prefix):
        new_by = {r['sample_id']: r for r in new_rows}
        old_by = {r['sample_id']: r for r in old_rows}
        changes_rows = []
        counts = Counter()
        for sid in sorted(new_by):
            n, o = new_by[sid], old_by[sid]
            vchange = n['verdict'] != o['verdict']
            lchange = n['local'] != o['local']
            if vchange:
                counts['verdict_changed'] += 1
            if lchange:
                counts['local_changed'] += 1
            if o['overall_correct'] and not n['overall_correct']:
                counts['old_correct_to_new_wrong_or_abstain'] += 1
            if not o['overall_correct'] and n['overall_correct']:
                counts['old_wrong_or_abstain_to_new_correct'] += 1
            if o['both_correct'] and not n['both_correct']:
                counts['old_both_to_new_not_both'] += 1
            if not o['both_correct'] and n['both_correct']:
                counts['old_not_both_to_new_both'] += 1
            if vchange or lchange or (n['order'] != o['order']):
                changes_rows.append({
                    'sample_id': sid,
                    'dataset': n.get('dataset'),
                    'truth': n.get('label'),
                    'truth_local': n.get('truth_local'),
                    'old_verdict': o['verdict'], 'new_verdict': n['verdict'],
                    'old_local': o['local'], 'new_local': n['local'],
                    'old_order': '>'.join(o['order']),
                    'new_order': '>'.join(n['order']),
                    'old_coverage': o.get('coverage_check'),
                    'new_coverage': n.get('coverage_check'),
                })
        return dict(counts), changes_rows

    ch_ca_counts, ch_ca_rows = changes(rows_by['C_14_138'], rows_by['A_14_130'], 'CA')
    ch_cb_counts, ch_cb_rows = changes(rows_by['C_14_138'], rows_by['B_14_136'], 'CB')
    write_csv(OUT / 'changes_C_vs_A.csv', ch_ca_rows)
    write_csv(OUT / 'changes_C_vs_B.csv', ch_cb_rows)

    summary = {
        'schema': 'deep_review_14138_analysis/1',
        'metrics': metrics,
        'per_dataset': datasets,
        'per_category': categories,
        'review_permission': review_summaries,
        'candidate_adoption': cand_summaries,
        'candidate_strength_delivery': delivery_summary,
        'local_closing_recheck': local_closing_summaries,
        'numeric_validation': numeric_summaries,
        'pim_region_check': pim_region_summary,
        'pim_contribution': {k: v for k, v in pim_contrib_summary.items()
                             if k != 'rows'},
        'edited_miss_causes': {arm: miss_payload[arm]['summary'] for arm in ARMS},
        'unedited_fp_sources': {arm: unedited_payload[arm]['summary'] for arm in ARMS},
        'changes_C_vs_A': ch_ca_counts,
        'changes_C_vs_B': ch_cb_counts,
        'runtime_failures': {
            arm: sum(1 for r in records_by[arm]
                     if not r.get('verdict') or not r.get('local_manipulation'))
            for arm in ARMS},
    }
    (OUT / 'summary.json').write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')
    print(json.dumps({
        'metrics': {arm: {k: metrics[arm].get(k) for k in (
            'correct', 'abstain', 'real_fp', 'fake_detected', 'local_tampered',
            'local_fp', 'local_abstain_edited', 'unedited_local_correct',
            'both_correct', 'iou_bbox', 'iou_pixel', 'calls', 'pim_calls',
            'local_expert_coverage', 'edited_local_coverage', 'only_probe_samples',
            'truncated_calls', 'format_retries', 'elapsed_s')}
            for arm in ARMS},
        'changes_CA': ch_ca_counts,
        'changes_CB': ch_cb_counts,
        'out': str(OUT),
    }, ensure_ascii=False, indent=2, default=str))


if __name__ == '__main__':
    main()
