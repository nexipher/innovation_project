#!/usr/bin/env python3
"""Analyze the §14.128 four-arm path/crop diagnosis (13 images)."""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

ROOT = Path('/root/autodl-tmp/innovation_project')
OUT = ROOT / 'sft_data/deep_base_14128_20261212'
A_DIR = Path('/tmp/14128A/sft_data/evidence_review60_20261210/'
             'full60_v8_20261210')
D_DIR = ROOT / 'sft_data/deep_base_14127_20261212'
SESSION_RE = re.compile(r'traces/evidence/session_[^/]+/')


def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def load_arm(name):
    if name == 'A':
        records = load_json(A_DIR / 'records.json')
        trace_base = A_DIR.parents[2]
    elif name in ('B', 'C'):
        records = load_json(OUT / name / 'records.json')
        trace_base = None
    else:
        records = []
        for batch in ('batch1', 'batch2'):
            records.extend(load_json(D_DIR / batch / 'records.json'))
        trace_base = ROOT
    out = {}
    for record in records:
        sid = record['sample_id']
        trace_path = Path(record['trace_path'])
        if not trace_path.is_absolute():
            trace_path = trace_base / trace_path
        trace = load_json(trace_path)
        out[sid] = {
            'record': record,
            'trace': trace,
            'trace_path': trace_path,
            'code_root': (Path(record['code_root'])
                          if name == 'B' else ROOT),
        }
    return out


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1 << 22), b''):
            h.update(chunk)
    return h.hexdigest()


def image_info(path: Path) -> dict:
    if not path.exists():
        return {'path': str(path), 'exists': False}
    from PIL import Image
    with Image.open(path) as image:
        return {
            'path': str(path),
            'exists': True,
            'sha256': sha256_file(path),
            'size': list(image.size),
            'mode': image.mode,
        }


def resolve_artifact(code_root: Path, rel: str) -> Path:
    path = Path(rel)
    return path if path.is_absolute() else code_root / path


def first_local_message(trace):
    for index, turn in enumerate(trace.get('conversations') or []):
        value = (turn.get('value') or '').strip()
        if not value.startswith('{'):
            continue
        try:
            token = json.loads(value)
        except Exception:
            continue
        if token.get('capability') != 'local_manipulation':
            continue
        return index, token, turn
    return None, None, None


def mask_bbox(path):
    image = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    if image is None:
        return None
    ys, xs = np.where(image > 0)
    if not len(ys):
        return None
    h, w = image.shape[:2]
    return [ys.min() / h * 1000, xs.min() / w * 1000,
            (ys.max() + 1) / h * 1000, (xs.max() + 1) / w * 1000]


def bbox_iou(a, b):
    if not a or not b or len(a) != 4 or len(b) != 4:
        return 0.0
    ay0, ax0, ay1, ax1 = [float(x) for x in a]
    by0, bx0, by1, bx1 = [float(x) for x in b]
    inter = max(0.0, min(ay1, by1) - max(ay0, by0)) * max(
        0.0, min(ax1, bx1) - max(ax0, bx0))
    union = ((ay1 - ay0) * (ax1 - ax0)
             + (by1 - by0) * (bx1 - bx0) - inter)
    return inter / union if union > 0 else 0.0


def model_calls(trace):
    return (trace.get('metadata') or {}).get('model_calls') or []


def first_char_diff(a, b):
    for index, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return index
    return min(len(a), len(b))


def prompt_kind(a: str, b: str) -> str:
    if a == b:
        return 'same'
    def strip_artifact_prefix(text):
        return re.sub(r'traces/evidence/[^/]+/', '', text)
    if strip_artifact_prefix(a) == strip_artifact_prefix(b):
        return 'artifact_path_only'
    # E-group logical paths change role names as well as the prefix.  Normalize
    # any quoted .png path so a visual_artifacts-only change is still visible as
    # a path change rather than being mislabeled as a layout change.
    png_re = re.compile(r'"(?:[^"\\]|\\.)*\.png"')
    if png_re.sub('"ARTIFACT"', a) == png_re.sub('"ARTIFACT"', b):
        return 'artifact_path_only'
    if '"artifact_layout"' in a and '"artifact_layout"' in b:
        # A coarse signal; exact field-level diagnosis is in local_diff.
        return 'layout_or_regions'
    return 'other_text'


def compare_calls(a_calls, b_calls):
    rows = []
    for index in range(max(len(a_calls), len(b_calls))):
        if index >= len(a_calls) or index >= len(b_calls):
            rows.append({
                'call_index': index,
                'missing': ('A' if index >= len(a_calls) else 'B'),
            })
            break
        a = a_calls[index]
        b = b_calls[index]
        same_prompt = (a.get('prompt_text') or '') == (b.get('prompt_text') or '')
        same_raw = (a.get('raw_output') or '') == (b.get('raw_output') or '')
        if same_prompt and same_raw:
            continue
        pa = a.get('prompt_text') or ''
        pb = b.get('prompt_text') or ''
        ra = a.get('raw_output') or ''
        rb = b.get('raw_output') or ''
        rows.append({
            'call_index': index,
            'turn': a.get('turn') or b.get('turn'),
            'attempt': a.get('attempt') or b.get('attempt'),
            'same_prompt': same_prompt,
            'same_raw': same_raw,
            'prompt_kind': prompt_kind(pa, pb),
            'prompt_chars': [len(pa), len(pb)],
            'prompt_first_char_diff': first_char_diff(pa, pb)
            if not same_prompt else None,
            'raw_chars': [len(ra), len(rb)],
            'raw_first_char_diff': first_char_diff(ra, rb)
            if not same_raw else None,
            'a_raw': ra[:1200],
            'b_raw': rb[:1200],
        })
        break
    return rows


def local_diff(trace_a, trace_b):
    ia, ta, _ = first_local_message(trace_a)
    ib, tb, _ = first_local_message(trace_b)
    if ta is None or tb is None:
        return {'a_index': ia, 'b_index': ib, 'missing': True}
    diffs = []

    def walk(a, b, path=''):
        if type(a) != type(b):
            diffs.append((path, 'type', type(a).__name__,
                          type(b).__name__))
            return
        if isinstance(a, dict):
            for key in sorted(set(a) | set(b)):
                if key not in a:
                    diffs.append((path + '/' + key, 'only_b', None, None))
                elif key not in b:
                    diffs.append((path + '/' + key, 'only_a', None, None))
                else:
                    walk(a[key], b[key], path + '/' + key)
        elif isinstance(a, list):
            if len(a) != len(b):
                diffs.append((path, 'len', len(a), len(b)))
            for index, (x, y) in enumerate(zip(a, b)):
                walk(x, y, f'{path}[{index}]')
        elif a != b:
            diffs.append((path, 'value', repr(a)[:120], repr(b)[:120]))

    walk(ta, tb)
    visual = [d for d in diffs if d[0].startswith('/visual_artifacts')]
    layout = [d for d in diffs if d[0].startswith('/artifact_layout')]
    other = [d for d in diffs if d not in visual and d not in layout]
    return {
        'a_index': ia,
        'b_index': ib,
        'visual_artifacts': visual,
        'artifact_layout': layout,
        'other': other,
        'kind': ('path_only' if not layout and not other and visual
                 else 'layout' if layout and not other
                 else 'other' if other else 'same'),
    }


def first_local_images(entry):
    trace = entry['trace']
    index, token, turn = first_local_message(trace)
    if token is None:
        return {'index': None, 'images': []}
    paths = turn.get('image_paths') or []
    return {
        'index': index,
        'evidence_id': token.get('evidence_id'),
        'visual_artifacts_text': token.get('visual_artifacts'),
        'artifact_layout': token.get('artifact_layout'),
        'images': [image_info(resolve_artifact(entry['code_root'], p))
                   for p in paths],
    }


def metrics(entries, samples):
    rows = []
    for sid, sample in samples.items():
        entry = entries.get(sid)
        if not entry:
            continue
        record = entry['record']
        verdict = record.get('verdict')
        local = record.get('local_manipulation') or 'Uncertain'
        truth_local = sample['truth_local']
        label = sample['label']
        regions = record.get('suspicious_regions')
        if regions is None:
            regions = (entry['trace'].get('final_verdict') or {}).get(
                'suspicious_regions') or []
        pred = (regions[0].get('bbox')
                if local == 'Tampered' and regions else None)
        gt = mask_bbox(sample['mask_path']) if sample.get('mask_path') else None
        iou = round(bbox_iou(pred, gt), 4) if gt else None
        rows.append({
            'sample_id': sid,
            'label': label,
            'truth_local': truth_local,
            'verdict': verdict,
            'local': local,
            'overall_correct': verdict == label,
            'local_correct': local == truth_local,
            'both_correct': verdict == label and local == truth_local,
            'local_tampered': truth_local == 'Tampered' and local == 'Tampered',
            'local_fp': truth_local == 'Not tampered' and local == 'Tampered',
            'local_abstain': local == 'Uncertain',
            'iou': iou,
            'calls': int(record.get('expert_calls') or 0),
            'pim': bool(record.get('pim_called')),
            'turns': int(record.get('model_turns') or 0),
            'elapsed_s': float(record.get('elapsed_s') or 0),
            'order': record.get('executed_order') or [],
        })
    n = len(rows)
    edited = [r for r in rows if r['truth_local'] == 'Tampered']
    return {
        'n': n,
        'correct': sum(r['overall_correct'] for r in rows),
        'local_tampered': sum(r['local_tampered'] for r in rows),
        'local_fp': sum(r['local_fp'] for r in rows),
        'local_abstain': sum(r['local_abstain'] for r in rows),
        'both_correct': sum(r['both_correct'] for r in rows),
        'iou': round(float(np.mean([r['iou'] for r in edited
                                   if r['iou'] is not None])), 4)
        if any(r['iou'] is not None for r in edited) else None,
        'iou_detected': round(float(np.mean(
            [r['iou'] for r in edited if r['iou'] is not None
             and r['local'] == 'Tampered'])), 4)
        if any(r['iou'] is not None and r['local'] == 'Tampered'
               for r in edited) else None,
        'calls': sum(r['calls'] for r in rows),
        'pim_calls': sum(r['pim'] for r in rows),
        'turns': sum(r['turns'] for r in rows),
        'elapsed_s': round(sum(r['elapsed_s'] for r in rows), 1),
        'rows': rows,
    }


def main():
    sample_payload = load_json(OUT / 'samples_13.json')
    samples = {x['sample_id']: x for x in sample_payload['samples']}
    arms = {name: load_arm(name) for name in ('A', 'B', 'C', 'D')}
    summary = {
        'schema': 'deep_base_14128_analysis/1',
        'n': len(samples),
        'samples': list(samples),
        'groups': {
            'A': {'label': 'historical §14.113.2',
                  'commit': '77a48d68', 'runtime': '9787587f'},
            'B': {'label': 'current GPU, §14.113.2 code + historical paths',
                  'commit': '9787587f'},
            'C': {'label': 'current §14.127 code + historical paths',
                  'commit': 'current'},
            'D': {'label': 'current §14.127, basename paths',
                  'commit': 'current'},
        },
        'metrics': {name: metrics(arms[name], samples)
                    for name in ('A', 'B', 'C', 'D')},
        'environment': {
            'B': load_json(OUT / 'B' / 'run_meta.json').get('environment'),
            'C': load_json(OUT / 'C' / 'run_meta.json').get('environment'),
        },
        'historical_environment': {
            'gpu': 'unknown (not recorded in §14.113.2 run_meta/log)',
            'model': 'Qwen3-VL-8B-Instruct@0c351dd0',
            'dtype': 'bfloat16',
            'decoding': 'greedy',
            'inference_mode': 'non-thinking',
            'max_new_tokens': 1024,
            'prompt': 'A trace system prompt / prompt_text',
        },
        'limits': [
            'Historical tensor/token-id hashes were not recorded; '
            'comparisons use prompt_text, raw_output, image hashes/sizes, '
            'and input_stats when present.',
            'A historical GPU/driver/CUDA/PyTorch versions are not available '
            'in the §14.113.2 run_meta; mark unknown.',
            'A artifacts exist under traces/evidence and are compared by '
            'sha256 when present.',
        ],
    }

    # Same-environment repeat on three representative samples.
    repeat = {'n': 0, 'exact_calls': 0, 'exact_local': 0, 'rows': []}
    repeat_path = OUT / 'C_repeat3' / 'records.json'
    if repeat_path.exists():
        for record in load_json(repeat_path):
            sid = record['sample_id']
            trace = load_json(record['trace_path'])
            base = arms['C'][sid]['trace']
            calls_same = not compare_calls(model_calls(base),
                                           model_calls(trace))
            local_kind = local_diff(base, trace).get('kind')
            repeat['n'] += 1
            repeat['exact_calls'] += int(calls_same)
            repeat['exact_local'] += int(local_kind == 'same')
            repeat['rows'].append({
                'sample_id': sid,
                'verdict': record['verdict'],
                'local': record['local_manipulation'],
                'calls_same': calls_same,
                'local_kind': local_kind,
            })
    summary['repeat'] = repeat

    # Per-sample four-arm rows and first divergence against A.
    per_sample = {}
    for sid in samples:
        item = {'sample': samples[sid], 'arms': {}}
        for name in ('A', 'B', 'C', 'D'):
            entry = arms[name].get(sid)
            if not entry:
                continue
            row = next(r for r in summary['metrics'][name]['rows']
                       if r['sample_id'] == sid)
            item['arms'][name] = row
        item['first_divergence_vs_A'] = {
            name: compare_calls(model_calls(arms['A'][sid]['trace']),
                                model_calls(arms[name][sid]['trace']))
            for name in ('B', 'C', 'D') if sid in arms[name]
        }
        item['local_diff_vs_A'] = {
            name: local_diff(arms['A'][sid]['trace'],
                             arms[name][sid]['trace'])
            for name in ('B', 'C', 'D') if sid in arms[name]
        }
        item['first_local_inputs'] = {
            name: first_local_images(arms[name][sid])
            for name in ('A', 'B', 'C', 'D') if sid in arms[name]
        }
        per_sample[sid] = item
    summary['per_sample'] = per_sample

    # Aggregate first divergence and local diff kinds.
    summary['first_divergence_summary'] = {}
    for name in ('B', 'C', 'D'):
        divs = []
        diffs = []
        for sid, item in per_sample.items():
            rows = item['first_divergence_vs_A'].get(name) or []
            if rows:
                divs.append({'sample_id': sid, **rows[0]})
            ld = item['local_diff_vs_A'].get(name) or {}
            if ld.get('kind'):
                diffs.append({'sample_id': sid, 'kind': ld['kind']})
        summary['first_divergence_summary'][name] = {
            'samples': len(divs),
            'rows': divs,
            'prompt_kinds': dict(Counter(
                r['prompt_kind'] for r in divs if 'prompt_kind' in r)),
            'local_diff_kinds': dict(Counter(r['kind'] for r in diffs)),
        }

    # Image-level difference for first local evidence.
    input_diff = {}
    for sid, item in per_sample.items():
        ref = item['first_local_inputs'].get('A') or {}
        variants = {}
        for name in ('B', 'C', 'D'):
            cur = item['first_local_inputs'].get(name) or {}
            ref_imgs = ref.get('images') or []
            cur_imgs = cur.get('images') or []
            variants[name] = {
                'same_visual_text': (ref.get('visual_artifacts_text')
                                     == cur.get('visual_artifacts_text')),
                'same_layout': ref.get('artifact_layout')
                == cur.get('artifact_layout'),
                'same_image_count': len(ref_imgs) == len(cur_imgs),
                'images': [
                    {
                        'index': i,
                        'a_sha256': (ref_imgs[i].get('sha256')
                                     if i < len(ref_imgs) else None),
                        'b_sha256': (cur_imgs[i].get('sha256')
                                     if i < len(cur_imgs) else None),
                        'same_hash': (i < len(ref_imgs)
                                      and i < len(cur_imgs)
                                      and ref_imgs[i].get('sha256')
                                      == cur_imgs[i].get('sha256')),
                        'a_size': ref_imgs[i].get('size')
                        if i < len(ref_imgs) else None,
                        'b_size': cur_imgs[i].get('size')
                        if i < len(cur_imgs) else None,
                    }
                    for i in range(max(len(ref_imgs), len(cur_imgs)))
                ],
            }
        input_diff[sid] = variants
    summary['input_diff'] = input_diff

    (OUT / 'analysis').mkdir(exist_ok=True)
    # Mechanical four-arm report; the interpretation is in conclusion.md.
    lines = [
        '# §14.128 深判路径/裁剪差异诊断（13 图）', '',
        'A：历史 §14.113.2；B：当前 GPU + §14.113.2 代码 + 历史路径；'
        'C：当前 §14.127 代码 + 历史路径；D：当前 §14.127 basename。',
        '结论与变量归因见同目录 `conclusion.md`。', '',
        '## 四组指标（13 图诊断集，不作整体性能评价）', '',
        '| 组 | 总体判对 | 局部 T | 局部 FP | 局部弃权 | 同时判对 | IoU | 调用 | PIM | 轮次 | 耗时s |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',
    ]
    for name in ('A', 'B', 'C', 'D'):
        m = summary['metrics'][name]
        lines.append(
            f"| {name} | {m['correct']}/{m['n']} | {m['local_tampered']} | "
            f"{m['local_fp']} | {m['local_abstain']} | "
            f"{m['both_correct']}/{m['n']} | {m['iou']} | "
            f"{m['calls']} | {m['pim_calls']} | {m['turns']} | "
            f"{m['elapsed_s']} |")
    lines += ['', f"- 同环境重复：C 组 3 张三代表样本重复推理，"
              f"prompt/raw 完全一致 {summary['repeat']['exact_calls']}/"
              f"{summary['repeat']['n']}，局部证据一致 "
              f"{summary['repeat']['exact_local']}/{summary['repeat']['n']}。", '',
              '## 逐图标签', '',
              '| sample | 类别 | 真值 | A | B | C | D | 首次分歧(vs A) | 局部差异 |',
              '|---|---|---|---|---|---|---|---|---|']
    for sid, item in per_sample.items():
        sample = item['sample']
        vals = []
        for name in ('A', 'B', 'C', 'D'):
            row = item['arms'].get(name)
            vals.append(f"{row['verdict']}/{row['local']}" if row else '—')
        divs = item['first_divergence_vs_A']
        div_txt = []
        for name in ('B', 'C', 'D'):
            rows = divs.get(name) or []
            if rows and 'call_index' in rows[0]:
                div_txt.append(
                    f"{name}:call{rows[0]['call_index']}/"
                    f"{rows[0].get('prompt_kind')}/raw"
                    f"{rows[0].get('raw_first_char_diff')}")
            elif rows:
                div_txt.append(f"{name}:missing")
            else:
                div_txt.append(f'{name}:none')
        ld = item['local_diff_vs_A']
        ld_txt = ','.join(f"{k}:{v.get('kind')}" for k, v in ld.items())
        lines.append(
            f"| `{sid}` | {sample['category']} | {sample['label']}/"
            f"{sample['truth_local']} | " + ' | '.join(vals)
            + f" | {'; '.join(div_txt)} | {ld_txt} |")
    lines += ['', '## 首次分歧汇总', '',
              json.dumps(summary['first_divergence_summary'],
                         ensure_ascii=False, indent=2),
              '', '## 首次局部证据输入差异', '',
              json.dumps({sid: {k: {
                  'same_visual_text': v['same_visual_text'],
                  'same_layout': v['same_layout'],
                  'same_image_count': v['same_image_count'],
                  'images': v['images']} for k, v in variants.items()}
                  for sid, variants in input_diff.items()},
                  ensure_ascii=False, indent=2),
              '', '## 环境', '',
              json.dumps(summary['environment'], ensure_ascii=False, indent=2),
              '', '## 限制', '']
    lines += [f"- {item}" for item in summary['limits']]
    (OUT / 'analysis' / 'report.md').write_text(
        '\n'.join(lines) + '\n', encoding='utf-8')

    (OUT / 'analysis' / 'summary.json').write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')
    (OUT / 'analysis' / 'first_divergence.json').write_text(
        json.dumps(summary['first_divergence_summary'],
                   ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (OUT / 'analysis' / 'input_diff.json').write_text(
        json.dumps(input_diff, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')
    import csv
    csv_path = OUT / 'analysis' / 'per_sample.csv'
    fields = ['sample_id', 'category', 'truth', 'truth_local']
    for name in ('A', 'B', 'C', 'D'):
        fields += [f'{name}_verdict', f'{name}_local', f'{name}_both']
    fields += ['first_call_B', 'first_kind_B', 'local_diff_B',
               'first_call_C', 'first_kind_C', 'local_diff_C',
               'first_call_D', 'first_kind_D', 'local_diff_D',
               'visual_text_same_B', 'visual_text_same_C', 'visual_text_same_D',
               'layout_same_B', 'layout_same_C', 'layout_same_D',
               'image_hash_same_B', 'image_hash_same_C', 'image_hash_same_D']
    with csv_path.open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for sid, item in per_sample.items():
            sample = item['sample']
            row = {
                'sample_id': sid,
                'category': sample['category'],
                'truth': sample['label'],
                'truth_local': sample['truth_local'],
            }
            for name in ('A', 'B', 'C', 'D'):
                arm = item['arms'].get(name) or {}
                row[f'{name}_verdict'] = arm.get('verdict')
                row[f'{name}_local'] = arm.get('local')
                row[f'{name}_both'] = arm.get('both_correct')
            for name in ('B', 'C', 'D'):
                divs = item['first_divergence_vs_A'].get(name) or []
                row[f'first_call_{name}'] = (
                    divs[0].get('call_index') if divs else None)
                row[f'first_kind_{name}'] = (
                    divs[0].get('prompt_kind') if divs else 'none')
                row[f'local_diff_{name}'] = (
                    item['local_diff_vs_A'].get(name) or {}).get('kind')
                diff = input_diff.get(sid, {}).get(name, {})
                row[f'visual_text_same_{name}'] = diff.get('same_visual_text')
                row[f'layout_same_{name}'] = diff.get('same_layout')
                imgs = diff.get('images') or []
                row[f'image_hash_same_{name}'] = (
                    all(x.get('same_hash') for x in imgs)
                    if imgs else None)
            writer.writerow(row)
    print(json.dumps({
        'metrics': {name: {k: v for k, v in summary['metrics'][name].items()
                           if k != 'rows'}
                   for name in ('A', 'B', 'C', 'D')},
        'divergence': {k: v['samples'] for k, v in
                       summary['first_divergence_summary'].items()},
    }, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
