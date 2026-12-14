#!/usr/bin/env python3
"""Analyze §14.133 fast anonymous-path 60-image regression."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from collections import Counter, OrderedDict
from pathlib import Path

ROOT = Path('/root/autodl-tmp/innovation_project')
DEFAULT_RUN = ROOT / 'sft_data/fast_anonymous_14133_20261214'
DEFAULT_OLD = Path('/tmp/hist_fast/sft_data/base_compare60_20261208/autonomous_fast_legacy')
DEFAULT_FIXED = Path('/tmp/hist_fixed/sft_data/base_compare60_20261208/fixed_deep')
DEFAULT_EXPERT = Path('/tmp/hist_fixed/sft_data/base_compare60_20261208/experts/expert_records.json')
DEFAULT_DEEP = ROOT / 'sft_data/deep_base_14130_20261214'
DATASETS = ('GenImage', 'MNW', 'AutoSplice', 'Columbia', 'EditBench')
CATS = ('real_photo', 'pure_ai', 'real_base_edit', 'ai_base_edit')
ANON_RE = re.compile(r'^evidence/E-[0-9a-f]{6,}/[a-z0-9_]+\.png$')
PATH_RE = re.compile(r'[^\s"\\\']+\.(?:png|jpg|jpeg)', re.I)
CLASS_TERMS = ('authentic', 'spliced', 'original', 'edited')
GEN_TERMS = ('midjourney', 'wukong', 'glide', 'firefly', 'seedream',
             'imagen', 'div2k', 'sd15', 'sd14', 'adm', 'canon', 'nikon',
             'kodak', 'editbench', 'eb_gen', 'canong3', 'canonxt')


def load_json(path: Path):
    return json.loads(path.read_text(encoding='utf-8'))


def load_batches(directory: Path, batches=('batch1', 'batch2')):
    rows = []
    for batch in batches:
        p = directory / batch / 'records.json'
        if p.exists():
            rows.extend(load_json(p))
    return rows


def sample_truth_map(run_dir: Path):
    payload = load_json(run_dir / 'samples_60.json')
    return {s['sample_id']: s for s in payload['samples']}


def category_of(sample: dict) -> str:
    label = sample['label']
    local = sample.get('local_manipulation')
    whole = sample.get('whole_image_generation')
    if label == 'Real':
        return 'real_photo'
    if local == 'Tampered' and whole == 'Real':
        return 'real_base_edit'
    if local == 'Tampered':
        return 'ai_base_edit'
    return 'pure_ai'


def truth_fields(sample: dict) -> dict:
    return {
        'sample_id': sample['sample_id'],
        'dataset': sample['dataset'],
        'label': sample['label'],
        'truth_whole': sample.get('whole_image_generation'),
        'truth_local': sample.get('local_manipulation'),
        'category': category_of(sample),
        'path_original': sample.get('path'),
        'mask_path': sample.get('mask_path'),
        'source_id': sample.get('source_id'),
    }


def trace_path_for(record: dict, base: Path, is_old=False):
    if not record.get('trace_path'):
        return None
    if is_old:
        return base / f"batch{record.get('batch', 1)}" / 'traces' / Path(record['trace_path']).name
    p = Path(record['trace_path'])
    return p if p.is_absolute() else ROOT / p


def trace_data(record: dict, base: Path, is_old=False) -> dict:
    p = trace_path_for(record, base, is_old=is_old)
    if p is None:
        return {}
    return load_json(p) if p.exists() else {}


def iter_evidence_tokens(trace: dict):
    for turn in trace.get('conversations') or []:
        value = (turn.get('value') or '').strip()
        if not value.startswith('{'):
            continue
        try:
            pack = json.loads(value)
        except Exception:
            continue
        if isinstance(pack, dict) and 'evidence_id' in pack:
            yield pack


def prompt_path_tokens(trace: dict) -> list[str]:
    paths = []
    for call in (trace.get('metadata') or {}).get('model_calls') or []:
        prompt = call.get('prompt_text') or ''
        paths.extend(PATH_RE.findall(prompt))
    return paths


def path_flags(paths: list[str]) -> dict:
    low = ' '.join(paths).lower()
    class_terms = sorted({term for term in CLASS_TERMS if term in low})
    gen_terms = sorted({term for term in GEN_TERMS if term in low})
    return {
        'has_visible_paths': bool(paths),
        'n_paths': len(paths),
        'unique_paths': len(set(paths)),
        'all_anonymous': bool(paths) and all(ANON_RE.match(str(p)) for p in paths),
        'has_full_or_traces_path': any(
            str(p).startswith('/') or 'traces/evidence/' in str(p)
            or str(p).startswith('dataset/') for p in paths),
        'has_session_timestamp': any('session_2026' in str(p) for p in paths),
        'has_class_terms': bool(class_terms),
        'class_terms': class_terms,
        'has_generator_or_dataset_terms': bool(gen_terms),
        'generator_or_dataset_terms': gen_terms,
        'has_label_or_generator_terms': bool(class_terms or gen_terms),
        'sample_paths': paths,
    }


def evidence_tool_summary(trace: dict) -> list[dict]:
    out = []
    for token in trace.get('evidence_chain') or []:
        source = token.get('source')
        tool = {'probe_dino_expert': 'probe', 'trufor_expert': 'trufor',
                'pim_expert': 'pim'}.get(source, token.get('call_id') or source)
        # Path-independent view of the expert's actual measurement/candidates.
        candidates = []
        for c in token.get('candidate_regions') or []:
            if isinstance(c, dict):
                candidates.append({
                    k: c.get(k) for k in (
                        'candidate_id', 'bbox_normalized_1000', 'sources',
                        'mean_response', 'reliability', 'area_fraction',
                        'per_source', 'overlap') if k in c
                })
        def strip_paths(value):
            if isinstance(value, dict):
                return {k: strip_paths(v) for k, v in value.items()
                        if k not in ('path', 'visual_artifacts',
                                     'artifact_display_map')}
            if isinstance(value, list):
                return [strip_paths(v) for v in value]
            return value
        out.append({
            'tool': tool,
            'evidence_id': token.get('evidence_id'),
            'status': token.get('status'),
            'raw_metric': token.get('raw_metric'),
            'candidate_regions': strip_paths(candidates),
            'artifact_layout': strip_paths(token.get('artifact_layout')),
            'map_stats': strip_paths(token.get('map_stats')),
        })
    return out


def model_calls_diff(old_trace: dict, new_trace: dict) -> dict:
    old_calls = (old_trace.get('metadata') or {}).get('model_calls') or []
    new_calls = (new_trace.get('metadata') or {}).get('model_calls') or []
    first_output_diff = None
    first_prompt_diff = None
    for i in range(max(len(old_calls), len(new_calls))):
        if i >= len(old_calls) or i >= len(new_calls):
            first_output_diff = first_output_diff or {
                'call_index': i, 'reason': 'call_count',
                'old_calls': len(old_calls), 'new_calls': len(new_calls)}
            break
        oc, nc = old_calls[i], new_calls[i]
        if first_prompt_diff is None and (oc.get('prompt_sha256') != nc.get('prompt_sha256')):
            old_prompt = oc.get('prompt_text') or ''
            new_prompt = nc.get('prompt_text') or ''
            norm_old = PATH_RE.sub('<PATH>', old_prompt)
            norm_new = PATH_RE.sub('<PATH>', new_prompt)
            first_prompt_diff = {
                'call_index': i, 'turn': oc.get('turn'),
                'attempt': oc.get('attempt'),
                'old_prompt_sha256': oc.get('prompt_sha256'),
                'new_prompt_sha256': nc.get('prompt_sha256'),
                'prompts_equal_after_path_normalization': norm_old == norm_new,
            }
        old_raw = oc.get('raw_output') or ''
        new_raw = nc.get('raw_output') or ''
        if old_raw != new_raw and first_output_diff is None:
            old_prompt = oc.get('prompt_text') or ''
            new_prompt = nc.get('prompt_text') or ''
            first_output_diff = {
                'call_index': i, 'turn': oc.get('turn'),
                'attempt': oc.get('attempt'),
                'old_valid': oc.get('valid'), 'new_valid': nc.get('valid'),
                'prompt_sha_equal': oc.get('prompt_sha256') == nc.get('prompt_sha256'),
                'prompt_text_equal': old_prompt == new_prompt,
                'old_prompt_path_count': len(PATH_RE.findall(old_prompt)),
                'new_prompt_path_count': len(PATH_RE.findall(new_prompt)),
                'old_raw': old_raw[:1000], 'new_raw': new_raw[:1000],
            }
    if first_output_diff is None:
        first_output_diff = None
    # first conversation message difference (normalized for paths)
    old_conv = old_trace.get('conversations') or []
    new_conv = new_trace.get('conversations') or []
    first_conv_diff = None
    for i in range(max(len(old_conv), len(new_conv))):
        if i >= len(old_conv) or i >= len(new_conv):
            first_conv_diff = {'index': i, 'reason': 'length',
                               'old_len': len(old_conv), 'new_len': len(new_conv)}
            break
        ov = old_conv[i].get('value') or ''
        nv = new_conv[i].get('value') or ''
        if ov != nv:
            first_conv_diff = {
                'index': i,
                'old_from': old_conv[i].get('from'),
                'new_from': new_conv[i].get('from'),
                'old_snippet': ov[:600], 'new_snippet': nv[:600],
                'equal_after_path_normalization': (
                    PATH_RE.sub('<PATH>', ov) == PATH_RE.sub('<PATH>', nv)),
            }
            break
    return {
        'old_model_calls': len(old_calls), 'new_model_calls': len(new_calls),
        'first_prompt_diff': first_prompt_diff,
        'first_output_diff': first_output_diff,
        'first_conversation_diff': first_conv_diff,
    }


def trace_cost_stats(records: list[dict], base: Path, is_old: bool) -> dict:
    calls = retry_attempts = format_errors = truncated = 0
    tokens = 0
    has_generation_stats = False
    for record in records:
        trace = trace_data(record, base, is_old=is_old)
        model_calls = (trace.get('metadata') or {}).get('model_calls') or []
        calls += len(model_calls)
        retry_attempts += sum(
            1 for c in model_calls if int(c.get('attempt') or 0) > 0)
        format_errors += sum(1 for c in model_calls if c.get('format_error'))
        for c in model_calls:
            stats = c.get('generation_stats')
            if isinstance(stats, dict):
                has_generation_stats = True
                tokens += int(stats.get('generated_tokens') or 0)
                truncated += int(bool(stats.get('truncated')))
    return {
        'trace_model_calls': calls,
        'trace_format_retries': retry_attempts,
        'trace_format_error_flags': format_errors,
        'trace_generated_tokens': tokens if has_generation_stats else None,
        'trace_truncated_calls': truncated if has_generation_stats else None,
    }


def conversation_path_audit(records: list[dict], base: Path,
                            is_old: bool) -> dict:
    samples_with_paths = 0
    paths_total = anon = non_anon = 0
    for record in records:
        trace = trace_data(record, base, is_old=is_old)
        text = '\n'.join(m.get('value') or ''
                          for m in trace.get('conversations') or [])
        paths = PATH_RE.findall(text)
        if paths:
            samples_with_paths += 1
        paths_total += len(paths)
        anon += sum(1 for p in paths if ANON_RE.match(str(p)))
        non_anon += sum(1 for p in paths if not ANON_RE.match(str(p)))
    return {
        'samples': len(records),
        'with_paths': samples_with_paths,
        'paths_total': paths_total,
        'anonymous_paths': anon,
        'non_anonymous_paths': non_anon,
        'note': ('trace metadata.model_calls has no prompt_text for §14.110; '
                 'paths audited from delivered conversation evidence JSON'),
    }


def prompt_leak_audit(records: list[dict], base: Path, is_old: bool) -> dict:
    per_sample = []
    count = {'samples': len(records), 'with_paths': 0, 'with_full_path': 0,
             'with_session': 0, 'with_class_terms': 0,
             'with_generator_or_dataset_terms': 0,
             'with_label_or_generator_terms': 0, 'all_anonymous': 0,
             'with_non_anonymous': 0, 'prompt_mentions_sample_or_dataset': 0,
             'paths_total': 0, 'anonymous_paths': 0, 'non_anonymous_paths': 0}
    for record in records:
        trace = trace_data(record, base, is_old=is_old)
        paths = prompt_path_tokens(trace)
        flags = path_flags(paths)
        prompt_text = '\n'.join(
            (c.get('prompt_text') or '')
            for c in (trace.get('metadata') or {}).get('model_calls') or [])
        low = prompt_text.lower()
        sid = str(record.get('sample_id') or '')
        dataset = str(record.get('dataset') or '')
        row = {
            'sample_id': sid,
            'dataset': dataset,
            'path_count': flags['n_paths'],
            'has_paths': flags['has_visible_paths'],
            'has_full_path': flags['has_full_or_traces_path'],
            'has_session_timestamp': flags['has_session_timestamp'],
            'has_class_terms': flags['has_class_terms'],
            'class_terms': flags['class_terms'],
            'has_generator_or_dataset_terms': flags['has_generator_or_dataset_terms'],
            'generator_or_dataset_terms': flags['generator_or_dataset_terms'],
            'all_anonymous': flags['all_anonymous'],
            'non_anonymous_paths': [p for p in paths if not ANON_RE.match(str(p))],
            'paths': paths,
            'prompt_mentions_sample_id': bool(sid and sid.lower() in low),
            'prompt_mentions_dataset': bool(dataset and dataset.lower() in low),
        }
        per_sample.append(row)
        if row['has_paths']:
            count['with_paths'] += 1
        count['paths_total'] += len(paths)
        count['anonymous_paths'] += sum(
            1 for p in paths if ANON_RE.match(str(p)))
        count['non_anonymous_paths'] += sum(
            1 for p in paths if not ANON_RE.match(str(p)))
        if row['has_full_path']:
            count['with_full_path'] += 1
        if row['has_session_timestamp']:
            count['with_session'] += 1
        if row['has_class_terms']:
            count['with_class_terms'] += 1
        if row['has_generator_or_dataset_terms']:
            count['with_generator_or_dataset_terms'] += 1
        if row['has_class_terms'] or row['has_generator_or_dataset_terms']:
            count['with_label_or_generator_terms'] += 1
        if paths and all(ANON_RE.match(str(p)) for p in paths):
            count['all_anonymous'] += 1
        if any(not ANON_RE.match(str(p)) for p in paths):
            count['with_non_anonymous'] += 1
        if row['prompt_mentions_sample_id'] or row['prompt_mentions_dataset']:
            count['prompt_mentions_sample_or_dataset'] += 1
    return {'summary': count, 'samples': per_sample}


def metrics(rows: list[dict]) -> dict:
    n = len(rows)
    correct = sum(r['verdict'] == r['truth']['label'] for r in rows)
    abstain = sum(r['verdict'] in (None, 'Uncertain') for r in rows)
    real = [r for r in rows if r['truth']['label'] == 'Real']
    fake = [r for r in rows if r['truth']['label'] == 'Fake']
    fake_detected = sum(r['verdict'] == 'Fake' for r in fake)
    out = {
        'n': n,
        'correct': correct,
        'accuracy': round(correct / n, 4) if n else None,
        'wrong': n - correct - abstain,
        'abstain': abstain,
        'real_n': len(real),
        'real_correct': sum(r['verdict'] == 'Real' for r in real),
        'real_fp': sum(r['verdict'] == 'Fake' for r in real),
        'real_abstain': sum(r['verdict'] in (None, 'Uncertain') for r in real),
        'fake_n': len(fake),
        'fake_detected': fake_detected,
        'fake_missed': len(fake) - fake_detected,
        'fake_missed_to_real': sum(r['verdict'] == 'Real' for r in fake),
        'fake_abstain': sum(r['verdict'] in (None, 'Uncertain') for r in fake),
        'whole_generated_fake': sum(
            r['verdict'] == 'Fake' for r in rows
            if r['truth']['truth_whole'] == 'AI-generated'),
        'whole_generated_n': sum(
            r['truth']['truth_whole'] == 'AI-generated' for r in rows),
        'calls_total': sum(len(r.get('executed_order') or []) for r in rows),
        'calls_mean': round(sum(len(r.get('executed_order') or []) for r in rows) / n, 2) if n else None,
        'first_tool_counts': dict(Counter(
            (r.get('first_tool') or 'none') for r in rows)),
        'expert_calls_by_tool': dict(Counter(
            t for r in rows for t in (r.get('executed_order') or []))),
        'single_expert_n': sum(len(r.get('executed_order') or []) == 1 for r in rows),
        'double_expert_n': sum(len(r.get('executed_order') or []) == 2 for r in rows),
        'triple_expert_n': sum(len(r.get('executed_order') or []) == 3 for r in rows),
        'one_call_correct': sum(
            len(r.get('executed_order') or []) == 1
            and r['verdict'] == r['truth']['label'] for r in rows),
        'model_turns_total': sum(int(r.get('model_turns') or 0) for r in rows),
        'generated_tokens_total': (sum(int(r.get('generated_tokens') or 0)
                                       for r in rows)
                                   if any('generated_tokens' in r for r in rows)
                                   else None),
        'truncated_calls': (sum(int(r.get('truncated_calls') or 0) for r in rows)
                            if any('truncated_calls' in r for r in rows) else None),
        'format_retries': (sum(int(r.get('format_retries') or 0) for r in rows)
                           if any('format_retries' in r for r in rows) else None),
        'model_call_attempts': (sum(int(r.get('model_call_attempts') or 0)
                                    for r in rows)
                                if any('model_call_attempts' in r for r in rows)
                                else None),
        'elapsed_s_total': round(sum(float(r.get('elapsed_s') or 0) for r in rows), 1),
        'elapsed_s_mean': round(sum(float(r.get('elapsed_s') or 0) for r in rows) / n, 2) if n else None,
    }
    # single expert closure / correctness by tool and per-category breakdown
    single = [r for r in rows if len(r.get('executed_order') or []) == 1]
    out['single_expert_correct'] = sum(
        r['verdict'] == r['truth']['label'] for r in single)
    out['single_expert_accuracy'] = (
        round(out['single_expert_correct'] / len(single), 4) if single else None)
    out['single_expert_by_tool'] = {}
    for tool in ('probe', 'trufor', 'pim'):
        sub = [r for r in single if (r.get('executed_order') or [None])[0] == tool]
        if sub:
            out['single_expert_by_tool'][tool] = {
                'n': len(sub),
                'correct': sum(r['verdict'] == r['truth']['label'] for r in sub),
                'verdicts': dict(Counter(r['verdict'] for r in sub)),
            }
    # high PROBE direct closure / low PROBE local retest / local first
    probe_only = [r for r in rows if (r.get('executed_order') or []) == ['probe']]
    out['probe_only'] = {
        'n': len(probe_only),
        'correct': sum(r['verdict'] == r['truth']['label'] for r in probe_only),
        'real_fp': sum(r['verdict'] == 'Fake' and r['truth']['label'] == 'Real'
                       for r in probe_only),
        'high_ge_05_n': sum(
            isinstance(r.get('probe_score'), (int, float))
            and float(r['probe_score']) >= 0.5 for r in probe_only),
        'high_ge_05_fake_correct': sum(
            isinstance(r.get('probe_score'), (int, float))
            and float(r['probe_score']) >= 0.5
            and r['verdict'] == 'Fake' and r['truth']['label'] == 'Fake'
            for r in probe_only),
        'high_ge_08_n': sum(
            isinstance(r.get('probe_score'), (int, float))
            and float(r['probe_score']) >= 0.8 for r in probe_only),
        'low_lt_05_n': sum(
            isinstance(r.get('probe_score'), (int, float))
            and float(r['probe_score']) < 0.5 for r in probe_only),
    }
    low_local = []
    for r in rows:
        order = r.get('executed_order') or []
        score = r.get('probe_score')
        if (order and 'probe' in order and isinstance(score, (int, float))
                and float(score) < 0.5
                and any(t in order for t in ('trufor', 'pim'))):
            low_local.append(r)
    out['low_probe_local_retest'] = {
        'n': len(low_local),
        'by_order': {order: count for order, count in Counter(
            '>'.join(r.get('executed_order') or []) for r in low_local
        ).most_common()},
        'correct': sum(r['verdict'] == r['truth']['label'] for r in low_local),
        'real_fp': sum(r['verdict'] == 'Fake' and r['truth']['label'] == 'Real'
                       for r in low_local),
        'low_lt_02_n': sum(
            isinstance(r.get('probe_score'), (int, float))
            and float(r['probe_score']) < 0.2 for r in low_local),
    }
    local_first = [r for r in rows
                   if (r.get('first_tool') in ('trufor', 'pim'))]
    out['local_first'] = {
        'n': len(local_first),
        'by_tool': dict(Counter(r.get('first_tool') for r in local_first)),
        'fake_correct': sum(r['verdict'] == 'Fake' and r['truth']['label'] == 'Fake'
                            for r in local_first),
        'overall_correct': sum(r['verdict'] == r['truth']['label']
                               for r in local_first),
        'direct_fake_local_evidence': sum(
            r['verdict'] == 'Fake' and r['truth']['label'] == 'Fake'
            and len(r.get('executed_order') or []) == 1
            for r in local_first),
    }
    out['by_category'] = {
        cat: category_metrics([r for r in rows if r['truth']['category'] == cat])
        for cat in CATS
    }
    out['by_dataset'] = {
        ds: dataset_metrics([r for r in rows if r['truth']['dataset'] == ds])
        for ds in DATASETS
    }
    return out


def category_metrics(rows):
    n = len(rows)
    return {
        'n': n,
        'correct': sum(r['verdict'] == r['truth']['label'] for r in rows),
        'abstain': sum(r['verdict'] in (None, 'Uncertain') for r in rows),
        'fake': sum(r['verdict'] == 'Fake' for r in rows),
        'real': sum(r['verdict'] == 'Real' for r in rows),
        'correct_rate': round(sum(r['verdict'] == r['truth']['label']
                                  for r in rows) / n, 4) if n else None,
    }


def dataset_metrics(rows):
    out = category_metrics(rows)
    out.update({
        'calls_total': sum(len(r.get('executed_order') or []) for r in rows),
        'calls_mean': round(sum(len(r.get('executed_order') or []) for r in rows)
                            / len(rows), 2) if rows else None,
        'elapsed_s_total': round(sum(float(r.get('elapsed_s') or 0)
                                     for r in rows), 1),
        'first_tool_counts': dict(Counter(r.get('first_tool') for r in rows)),
        'categories': {cat: category_metrics(
            [r for r in rows if r['truth']['category'] == cat])
            for cat in CATS if any(r['truth']['category'] == cat for r in rows)},
    })
    return out


def annotate(rows, trace_base, is_old=False):
    out = []
    for r in rows:
        trace = trace_data(r, trace_base, is_old=is_old)
        paths = prompt_path_tokens(trace)
        flags = path_flags(paths)
        row = dict(r)
        row['path_flags'] = flags
        row['trace_exists'] = bool(trace)
        out.append(row)
    return out


def build_records(samples: dict, raw_rows: list[dict], trace_base: Path,
                  is_old=False):
    out = []
    for r in raw_rows:
        sample = samples[r['sample_id']]
        row = dict(r)
        row['truth'] = truth_fields(sample)
        out.append(row)
    return annotate(out, trace_base, is_old=is_old)


def compare_old_new(old_rows, new_rows, old_base, new_base):
    old_by = {r['sample_id']: r for r in old_rows}
    new_by = {r['sample_id']: r for r in new_rows}
    changes = []
    for sid in sorted(new_by):
        o, n = old_by[sid], new_by[sid]
        ov, nv = o.get('verdict'), n.get('verdict')
        oo, no = o.get('executed_order') or [], n.get('executed_order') or []
        changed = any([
            ov != nv, oo != no, o.get('first_tool') != n.get('first_tool'),
            (o.get('executed_order') == ['probe']) != (n.get('executed_order') == ['probe']),
            (ov in (None, 'Uncertain')) != (nv in (None, 'Uncertain')),
        ])
        if not changed:
            continue
        old_trace = trace_data(o, old_base, is_old=True)
        new_trace = trace_data(n, new_base, is_old=False)
        old_flags = path_flags(prompt_path_tokens(old_trace))
        new_flags = path_flags(prompt_path_tokens(new_trace))
        ev_old = evidence_tool_summary(old_trace)
        ev_new = evidence_tool_summary(new_trace)
        item = {
            'sample_id': sid,
            'dataset': n['truth']['dataset'],
            'category': n['truth']['category'],
            'truth': n['truth']['label'],
            'truth_local': n['truth']['truth_local'],
            'old_verdict': ov, 'new_verdict': nv,
            'verdict_changed': ov != nv,
            'old_first_tool': o.get('first_tool'), 'new_first_tool': n.get('first_tool'),
            'old_order': oo, 'new_order': no,
            'order_changed': oo != no,
            'old_expert_calls': len(oo), 'new_expert_calls': len(no),
            'old_turns': o.get('model_turns'), 'new_turns': n.get('model_turns'),
            'old_elapsed_s': o.get('elapsed_s'), 'new_elapsed_s': n.get('elapsed_s'),
            'old_probe_score': o.get('probe_score'), 'new_probe_score': n.get('probe_score'),
            'old_abstain': ov in (None, 'Uncertain'),
            'new_abstain': nv in (None, 'Uncertain'),
            'only_probe_no_local_evidence': (
                oo == ['probe'] and no == ['probe']),
            'old_had_local_evidence_images': any(t in oo for t in ('trufor', 'pim')),
            'new_had_local_evidence_images': any(t in no for t in ('trufor', 'pim')),
            'old_path_flags': {k: v for k, v in old_flags.items() if k != 'sample_paths'},
            'new_path_flags': {k: v for k, v in new_flags.items() if k != 'sample_paths'},
            'expert_evidence_same': ev_old == ev_new,
            'old_evidence': ev_old, 'new_evidence': ev_new,
            'model_calls_diff': model_calls_diff(old_trace, new_trace),
            'old_report': o.get('report'), 'new_report': n.get('report'),
        }
        item['changed_because'] = []
        if ov != nv:
            item['changed_because'].append('verdict')
        if oo != no:
            item['changed_because'].append('tool_path')
        if (ov in (None, 'Uncertain')) != (nv in (None, 'Uncertain')):
            item['changed_because'].append('abstention')
        changes.append(item)
    return changes


def load_other_arms(samples, run_dir, old_dir, fixed_dir, expert_file,
                    deep_dir):
    arms = {}
    # old fast legacy
    old_rows = []
    for b in (1, 2):
        p = old_dir / f'batch{b}' / 'records.json'
        if p.exists():
            old_rows += load_json(p)
    arms['fast_legacy_14_111'] = build_records(samples, old_rows, old_dir, is_old=True)
    # new fast
    new_rows = load_batches(run_dir)
    arms['fast_anonymous_14_133'] = build_records(samples, new_rows, run_dir, is_old=False)
    # deep §14.130
    deep_rows = []
    for b in ('batch1', 'batch2'):
        p = deep_dir / 'F60' / b / 'records.json'
        if p.exists():
            deep_rows += load_json(p)
    arms['deep_14_130'] = build_records(samples, deep_rows, deep_dir, is_old=False)
    # fixed deep §14.110
    fixed_rows = []
    for b in (1, 2):
        p = fixed_dir / f'batch{b}' / 'records.json'
        if p.exists():
            fixed_rows += load_json(p)
    if fixed_rows:
        arms['fixed_deep_14_110'] = build_records(samples, fixed_rows,
                                                   fixed_dir, is_old=True)
    # single PROBE threshold rule (no MLLM)
    single = []
    if expert_file.exists():
        for r in load_json(expert_file):
            sample = samples[r['sample_id']]
            probe = r.get('probe') or {}
            score = probe.get('score')
            verdict = 'Fake' if isinstance(score, (int, float)) and score >= 0.5 else 'Real'
            single.append({
                'sample_id': r['sample_id'], 'dataset': sample['dataset'],
                'verdict': verdict, 'first_tool': 'probe',
                'executed_order': ['probe'], 'probe_score': score,
                'expert_calls': 1, 'model_turns': 0, 'elapsed_s': probe.get('elapsed_s'),
                'report': 'single PROBE threshold 0.5',
            })
    if single:
        arms['single_probe_14_110'] = build_records(samples, single, fixed_dir,
                                                     is_old=True)
    return arms


def simple_group_table(arms):
    out = {}
    for name, rows in arms.items():
        m = metrics(rows)
        out[name] = {
            'n': m['n'], 'correct': m['correct'], 'accuracy': m['accuracy'],
            'abstain': m['abstain'], 'real_fp': m['real_fp'],
            'real_n': m['real_n'], 'fake_detected': m['fake_detected'],
            'fake_n': m['fake_n'], 'calls_total': m['calls_total'],
            'calls_mean': m['calls_mean'], 'elapsed_s_total': m['elapsed_s_total'],
            'elapsed_s_mean': m['elapsed_s_mean'],
            'path_state': {
                'fast_legacy_14_111': 'historical full path (29/60 samples had visible artifacts)',
                'fast_anonymous_14_133': 'anonymous logical paths',
                'deep_14_130': 'anonymous logical paths',
                'fixed_deep_14_110': ('historical full path (trace conversations 60/60 samples, 180 full paths; metadata.model_calls empty so prompt_text audit N/A)'),
                'single_probe_14_110': 'no MLLM evidence path (threshold rule)',
            }.get(name, ''),
        }
    return out


def write_csv(rows, path):
    fields = ['sample_id', 'dataset', 'category', 'truth_label', 'truth_local',
              'old_verdict', 'new_verdict', 'verdict_changed', 'old_first_tool',
              'new_first_tool', 'old_order', 'new_order', 'old_calls', 'new_calls',
              'old_turns', 'new_turns', 'old_elapsed_s', 'new_elapsed_s',
              'old_has_paths', 'old_has_class_terms', 'old_has_generator_terms',
              'new_has_paths', 'new_all_anonymous', 'expert_evidence_same',
              'first_output_diff_call', 'first_output_diff_turn']
    with path.open('w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({
                'sample_id': r['sample_id'],
                'dataset': r['dataset'],
                'category': r['category'],
                'truth_label': r['truth'],
                'truth_local': r.get('truth_local'),
                'old_verdict': r.get('old_verdict'),
                'new_verdict': r.get('new_verdict'),
                'verdict_changed': r.get('verdict_changed'),
                'old_first_tool': r.get('old_first_tool'),
                'new_first_tool': r.get('new_first_tool'),
                'old_order': '>'.join(r.get('old_order') or []),
                'new_order': '>'.join(r.get('new_order') or []),
                'old_calls': r.get('old_expert_calls'),
                'new_calls': r.get('new_expert_calls'),
                'old_turns': r.get('old_turns'), 'new_turns': r.get('new_turns'),
                'old_elapsed_s': r.get('old_elapsed_s'),
                'new_elapsed_s': r.get('new_elapsed_s'),
                'old_has_paths': (r.get('old_path_flags') or {}).get('has_visible_paths'),
                'old_has_class_terms': (r.get('old_path_flags') or {}).get('has_class_terms'),
                'old_has_generator_terms': (r.get('old_path_flags') or {}).get('has_generator_or_dataset_terms'),
                'new_has_paths': (r.get('new_path_flags') or {}).get('has_visible_paths'),
                'new_all_anonymous': (r.get('new_path_flags') or {}).get('all_anonymous'),
                'expert_evidence_same': r.get('expert_evidence_same'),
                'first_output_diff_call': ((r.get('model_calls_diff') or {}).get('first_output_diff') or {}).get('call_index'),
                'first_output_diff_turn': ((r.get('model_calls_diff') or {}).get('first_output_diff') or {}).get('turn'),
            })


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run-dir', type=Path, default=DEFAULT_RUN)
    parser.add_argument('--old-dir', type=Path, default=DEFAULT_OLD)
    parser.add_argument('--fixed-dir', type=Path, default=DEFAULT_FIXED)
    parser.add_argument('--expert-file', type=Path, default=DEFAULT_EXPERT)
    parser.add_argument('--deep-dir', type=Path, default=DEFAULT_DEEP)
    parser.add_argument('--out', type=Path, default=None)
    args = parser.parse_args()
    run_dir = args.run_dir
    out = args.out or (run_dir / 'analysis')
    out.mkdir(parents=True, exist_ok=True)
    samples = sample_truth_map(run_dir)
    arms = load_other_arms(samples, run_dir, args.old_dir, args.fixed_dir,
                           args.expert_file, args.deep_dir)
    old_rows = arms['fast_legacy_14_111']
    new_rows = arms['fast_anonymous_14_133']
    changes = compare_old_new(old_rows, new_rows, args.old_dir, run_dir)
    path_old = prompt_leak_audit(old_rows, args.old_dir, is_old=True)
    path_new = prompt_leak_audit(new_rows, run_dir, is_old=False)
    path_fixed = prompt_leak_audit(arms.get('fixed_deep_14_110', []),
                                   args.fixed_dir, is_old=True) if 'fixed_deep_14_110' in arms else None
    old_metrics = metrics(old_rows)
    new_metrics = metrics(new_rows)
    old_metrics.update(trace_cost_stats(old_rows, args.old_dir, is_old=True))
    new_metrics.update(trace_cost_stats(new_rows, run_dir, is_old=False))
    group_table = simple_group_table(arms)
    if path_fixed is not None and 'fixed_deep_14_110' in arms:
        path_fixed['conversation_audit'] = conversation_path_audit(
            arms['fixed_deep_14_110'], args.fixed_dir, is_old=True)
    summary = {
        'schema': 'fast_anonymous_14133_analysis/1',
        'samples': {
            'n': len(samples),
            'datasets': dict(Counter(s['dataset'] for s in samples.values())),
            'categories': dict(Counter(category_of(s) for s in samples.values())),
        },
        'metrics': {
            'fast_legacy_14_111': old_metrics,
            'fast_anonymous_14_133': new_metrics,
        },
        'comparison_60': group_table,
        'changes_summary': {
            'n_changed': len(changes),
            'verdict_changed': sum(c['verdict_changed'] for c in changes),
            'tool_path_changed': sum(c['order_changed'] for c in changes),
            'abstention_changed': sum(c['old_abstain'] != c['new_abstain'] for c in changes),
            'only_probe_no_local_changed': sum(
                c['only_probe_no_local_evidence'] for c in changes),
            'old_class_info_changed': sum(
                c['old_path_flags']['has_class_terms'] for c in changes),
            'old_generator_or_dataset_changed': sum(
                c['old_path_flags']['has_generator_or_dataset_terms'] for c in changes),
            'old_no_class_info_changed': sum(
                not c['old_path_flags']['has_label_or_generator_terms'] for c in changes),
            'expert_evidence_same_changed': sum(
                c['expert_evidence_same'] for c in changes),
            'new_had_local_retest_changed': sum(
                any(t in c['new_order'] for t in ('trufor', 'pim'))
                for c in changes),
            'new_early_close_changed': [
                c['sample_id'] for c in changes
                if len(c['new_order']) < len(c['old_order'])],
            'new_extra_call_changed': [
                c['sample_id'] for c in changes
                if len(c['new_order']) > len(c['old_order'])],
            'old_probe_only_changed': [
                c['sample_id'] for c in changes
                if c['old_order'] == ['probe']],
            'new_probe_only_changed': [
                c['sample_id'] for c in changes
                if c['new_order'] == ['probe']],
            'first_divergence_prompt_identical': sum(
                1 for c in changes
                if ((c.get('model_calls_diff') or {}).get('first_output_diff') or {}).get('prompt_text_equal')),
            'first_divergence_no_path_tokens': sum(
                1 for c in changes
                if (((c.get('model_calls_diff') or {}).get('first_output_diff') or {}).get('old_prompt_path_count') == 0
                    and ((c.get('model_calls_diff') or {}).get('first_output_diff') or {}).get('new_prompt_path_count') == 0)),
            'first_divergence_call_histogram': dict(Counter(
                str(((c.get('model_calls_diff') or {}).get('first_output_diff') or {}).get('call_index'))
                for c in changes)),
        },
        'path_audit': {
            'old': path_old['summary'],
            'new': path_new['summary'],
            'fixed_deep_14_110_conversation': (
                path_fixed.get('conversation_audit') if path_fixed else None),
        },
        'run_meta': {
            'old': {
                'dir': str(args.old_dir),
                'note': 'historical §14.111 results extracted from cbb2524b; RTX 4090 49,140 MiB per plan',
            },
            'new': load_json(run_dir / 'batch1' / 'run_meta.json') if (run_dir / 'batch1' / 'run_meta.json').exists() else {},
        },
    }
    (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (out / 'changes.json').write_text(json.dumps(changes, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (out / 'path_audit_old.json').write_text(json.dumps(path_old, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (out / 'path_audit_new.json').write_text(json.dumps(path_new, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if path_fixed:
        (out / 'path_audit_fixed_14_110.json').write_text(json.dumps(path_fixed, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    write_csv(changes, out / 'changes.csv')
    # per-image comparison full 60
    old_by = {r['sample_id']: r for r in old_rows}
    new_by = {r['sample_id']: r for r in new_rows}
    per = []
    for sid in sorted(new_by):
        n, o = new_by[sid], old_by[sid]
        row = {
            'sample_id': sid,
            'dataset': n['truth']['dataset'],
            'truth': n['truth']['label'],
            'truth_whole': n['truth']['truth_whole'],
            'truth_local': n['truth']['truth_local'],
            'category': n['truth']['category'],
            'old_verdict': o.get('verdict'),
            'new_verdict': n.get('verdict'),
            'changed': o.get('verdict') != n.get('verdict') or o.get('executed_order') != n.get('executed_order'),
            'old_ok': o.get('verdict') == n['truth']['label'],
            'new_ok': n.get('verdict') == n['truth']['label'],
            'old_abstain': o.get('verdict') in (None, 'Uncertain'),
            'new_abstain': n.get('verdict') in (None, 'Uncertain'),
            'old_tool_path': '>'.join(o.get('executed_order') or []),
            'new_tool_path': '>'.join(n.get('executed_order') or []),
            'old_calls': len(o.get('executed_order') or []),
            'new_calls': len(n.get('executed_order') or []),
            'old_turns': o.get('model_turns'),
            'new_turns': n.get('model_turns'),
            'old_probe_score': o.get('probe_score'),
            'new_probe_score': n.get('probe_score'),
            'old_trufor_score': o.get('trufor_score'),
            'new_trufor_score': n.get('trufor_score'),
            'old_elapsed_s': o.get('elapsed_s'),
            'new_elapsed_s': n.get('elapsed_s'),
            'old_has_paths': o['path_flags']['has_visible_paths'],
            'old_has_class_terms': o['path_flags']['has_class_terms'],
            'old_generator_terms': o['path_flags']['generator_or_dataset_terms'],
            'new_all_anonymous': n['path_flags']['all_anonymous'],
            'old_report': o.get('report'),
            'new_report': n.get('report'),
        }
        per.append(row)
    (out / 'per_image.json').write_text(json.dumps(per, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    with (out / 'per_image.csv').open('w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(per[0].keys()))
        w.writeheader(); w.writerows(per)
    print(json.dumps({
        'old': old_metrics, 'new': new_metrics,
        'changes': summary['changes_summary'],
        'path_old': path_old['summary'], 'path_new': path_new['summary'],
        'comparison_60': group_table,
    }, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
