#!/usr/bin/env python3
"""Run the §14.128 13-image path/crop diagnosis for one arm.

This runner deliberately keeps the actual artifact files readable while
rewriting only the model-visible ``visual_artifacts`` text to the historical
path prefix.  Images are still loaded from the files produced by the current
run; the JSON text and the image tensor remain separate inputs.
"""
from __future__ import annotations

import argparse
import gc
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path('/root/autodl-tmp/innovation_project')
DEFAULT_CACHE = Path(
    '/root/autodl-tmp/innovation_project_baseline60/'
    'sft_data/five_dataset_baseline60_20261206/cache')


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1 << 22), b''):
            h.update(chunk)
    return h.hexdigest()


def image_info(path: Path) -> dict:
    from PIL import Image
    with Image.open(path) as image:
        return {
            'path': str(path),
            'sha256': sha256_file(path),
            'size': list(image.size),
            'mode': image.mode,
        }


def release_memory() -> None:
    gc.collect()
    try:
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:  # noqa: BLE001
        pass


def environment(fsm=None) -> dict:
    info = {
        'gpu_query': subprocess.run(
            ['nvidia-smi', '--query-gpu=name,memory.total,driver_version',
             '--format=csv,noheader'], capture_output=True, text=True).stdout.strip(),
        'cuda_visible_devices': os.environ.get('CUDA_VISIBLE_DEVICES'),
    }
    try:
        import torch
        info.update({
            'torch': torch.__version__,
            'cuda': torch.version.cuda,
            'cudnn': torch.backends.cudnn.version(),
            'device': torch.cuda.get_device_name(0),
            'device_capability': list(torch.cuda.get_device_capability(0)),
            'device_total_memory_gb': round(
                torch.cuda.get_device_properties(0).total_memory / 1e9, 2),
            'flash_sdp': bool(torch.backends.cuda.flash_sdp_enabled()),
            'mem_efficient_sdp': bool(
                torch.backends.cuda.mem_efficient_sdp_enabled()),
            'math_sdp': bool(torch.backends.cuda.math_sdp_enabled()),
        })
    except Exception as exc:  # noqa: BLE001
        info['torch_error'] = f'{type(exc).__name__}: {exc}'
    try:
        import transformers
        info['transformers'] = transformers.__version__
    except Exception:  # noqa: BLE001
        info['transformers'] = None
    if fsm is not None:
        mllm = getattr(fsm, '_mllm', None)
        try:
            info['model_identity'] = mllm.identity()
        except Exception:  # noqa: BLE001
            info['model_identity'] = None
        model = getattr(mllm, '_model', None)
        config = getattr(model, 'config', None)
        if config is not None:
            info['attn_implementation'] = getattr(
                config, '_attn_implementation', None)
            info['torch_dtype'] = str(getattr(config, 'torch_dtype', None))
    return info


def trace_local_inputs(code_root: Path, trace: dict) -> list[dict]:
    rows = []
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
        paths = turn.get('image_paths') or []
        resolved = []
        for rel in paths:
            path = Path(rel)
            if not path.is_absolute():
                path = code_root / path
            resolved.append(image_info(path) if path.exists() else {
                'path': str(path), 'exists': False})
        rows.append({
            'message_index': index,
            'evidence_id': token.get('evidence_id'),
            'expert': token.get('expert'),
            'status': token.get('status'),
            'visual_artifacts_text': token.get('visual_artifacts'),
            'artifact_layout': token.get('artifact_layout'),
            'image_paths': paths,
            'images': resolved,
        })
    return rows


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--code-root', type=Path, required=True)
    parser.add_argument('--samples', type=Path, required=True)
    parser.add_argument('--prefixes', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--arm', required=True)
    parser.add_argument('--cache-dir', type=Path, default=DEFAULT_CACHE)
    parser.add_argument('--last-check', action='store_true')
    parser.add_argument('--candidate-exclusion', choices=('on', 'off'),
                        default='on')
    args = parser.parse_args()

    code_root = args.code_root.resolve()
    out = args.out.resolve()
    samples = json.loads(args.samples.read_text(encoding='utf-8'))['samples']
    prefixes = json.loads(args.prefixes.read_text(encoding='utf-8'))

    os.chdir(code_root)
    sys.path.insert(0, str(code_root))
    os.environ.setdefault(
        'PROBE_WEIGHTS',
        '/root/autodl-tmp/third_party/probe/'
        'DINOv2_best_model_step_34999.pth')
    os.environ.setdefault('TRUFOR_HOME', '/root/autodl-tmp/third_party/TruFor')
    os.environ.setdefault('TRUFOR_PYTHON', '/root/miniconda3/bin/python')
    os.environ.setdefault('NO_ALBUMENTATIONS_UPDATE', '1')
    os.environ.setdefault('PYTORCH_CUDA_ALLOC_CONF', 'expandable_segments:True')
    os.environ.setdefault('PIM_WEIGHTS',
                          '/root/autodl-tmp/third_party/pim/weights/ckpt.pth')
    os.environ.setdefault('PIM_HOME',
                          '/root/autodl-tmp/third_party/pim/repo')
    os.environ.setdefault(
        'PIM_VENV_SITE',
        '/root/autodl-tmp/third_party/pim/venv/lib/python3.12/site-packages')
    cache = args.cache_dir.resolve()
    cache.mkdir(parents=True, exist_ok=True)
    os.environ['TRUFOR_RESULTS'] = str(cache / 'trufor_raw')
    os.environ['PIM_RESULTS'] = str(cache / 'pim_raw')

    from main import build_pipeline
    from state_machine.evidence_tokenizer import EvidenceTokenizer
    from utils.logger import SessionLogger

    current_prefix = {'value': None}
    original_model_visible = EvidenceTokenizer.model_visible.__func__

    @classmethod
    def patched_model_visible(cls, token, request_mode='deep'):
        visible = original_model_visible(cls, token, request_mode=request_mode)
        prefix = current_prefix['value']
        artifacts = token.get('visual_artifacts') or []
        if request_mode == 'deep' and prefix and artifacts:
            visible['visual_artifacts'] = [
                prefix.rstrip('/') + '/' + os.path.basename(str(path))
                for path in artifacts
            ]
        return visible

    EvidenceTokenizer.model_visible = patched_model_visible

    out.mkdir(parents=True, exist_ok=True)
    (out / 'traces').mkdir(exist_ok=True)
    (out / 'records.jsonl').write_text('', encoding='utf-8')
    (out / 'failures.jsonl').write_text('', encoding='utf-8')
    (out / 'path_prefixes.json').write_text(
        json.dumps(prefixes, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')

    fsm = build_pipeline(
        'qwen', greedy=True, inference_mode='non-thinking',
        local_files_only=True, tools=('probe', 'trufor', 'pim'),
        request_mode='deep', first_look=False,
        last_check=args.last_check,
        candidate_exclusion=args.candidate_exclusion == 'on',
        fast_first_look=False, fast_real_guard=False, adapter_path=None)
    started_at = time.strftime('%Y-%m-%dT%H:%M:%S')
    records, failures = [], []
    for index, sample in enumerate(samples, 1):
        sid = sample['sample_id']
        current_prefix['value'] = prefixes.get(sid, '')
        logger = SessionLogger(sft_dir=str(out / 'traces'))
        fsm._logger = logger
        t0 = time.perf_counter()
        try:
            result = fsm.run(sample['path'],
                             ground_truth=sample['label'])
            elapsed = round(time.perf_counter() - t0, 2)
            trace_path = Path(result['sft_data_path']).resolve()
            trace = json.loads(trace_path.read_text(encoding='utf-8'))
            verdict = trace.get('final_verdict') or {}
            chain = result.get('evidence_chain') or []
            order = [t.get('call_id') or t.get('source') for t in chain]
            scores = {}
            pim_token = None
            for token in chain:
                cid = token.get('call_id') or token.get('source')
                if cid in ('probe_dino_expert', 'probe'):
                    cid = 'probe'
                elif cid in ('trufor_expert', 'trufor'):
                    cid = 'trufor'
                elif cid in ('pim_expert', 'pim'):
                    cid = 'pim'
                if cid and isinstance(token.get('raw_metric'), (int, float)):
                    scores[cid] = token['raw_metric']
                if cid == 'pim':
                    pim_token = token
            meta = trace.get('metadata') or {}
            call_rows = []
            for call in meta.get('model_calls') or []:
                raw = call.get('raw_output') or ''
                prompt = call.get('prompt_text') or ''
                call_rows.append({
                    'turn': call.get('turn'),
                    'attempt': call.get('attempt'),
                    'valid': call.get('valid'),
                    'format_error': call.get('format_error'),
                    'prompt_sha256': call.get('prompt_sha256'),
                    'prompt_chars': len(prompt),
                    'prompt_text': prompt,
                    'raw_sha256': hashlib.sha256(
                        raw.encode('utf-8')).hexdigest(),
                    'raw_chars': len(raw),
                    'raw_output': raw,
                    'images_attached': call.get('images_attached'),
                    'input_stats': call.get('input_stats'),
                    'generation_stats': call.get('generation_stats'),
                })
            local_inputs = trace_local_inputs(code_root, trace)
            record = {
                **sample,
                'arm': args.arm,
                'code_root': str(code_root),
                'code_commit': subprocess.run(
                    ['git', 'rev-parse', 'HEAD'], cwd=code_root,
                    capture_output=True, text=True).stdout.strip(),
                'visible_artifact_prefix': current_prefix['value'],
                'verdict': verdict.get('verdict'),
                'local_manipulation': verdict.get('local_manipulation'),
                'suspicious_regions': verdict.get('suspicious_regions'),
                'certainty': verdict.get('certainty'),
                'report': verdict.get('report'),
                'synthesis': verdict.get('synthesis'),
                'tool_status': verdict.get('tool_status'),
                'verdict_validation': verdict.get('verdict_validation'),
                'verdict_validation_failed': verdict.get(
                    'verdict_validation_failed'),
                'first_tool': order[0] if order else None,
                'executed_order': order,
                'probe_score': scores.get('probe'),
                'trufor_score': scores.get('trufor'),
                'pim_called': pim_token is not None,
                'pim_map_stats': (pim_token or {}).get('map_stats'),
                'last_check_checks': (verdict.get('last_check_checks')
                                      or meta.get('last_check_checks') or []),
                'expert_calls': result.get('expert_call_count'),
                'model_turns': result.get('model_turn_count'),
                'halting_reason': result.get('halting_reason'),
                'elapsed_s': elapsed,
                'trace_path': str(trace_path),
                'trace_id': trace.get('id'),
                'model_calls': call_rows,
                'local_evidence_inputs': local_inputs,
                'input_image': image_info(Path(sample['path'])),
                'run_prefix': current_prefix['value'],
            }
            records.append(record)
            with (out / 'records.jsonl').open('a', encoding='utf-8') as handle:
                handle.write(json.dumps(record, ensure_ascii=False) + '\n')
            print(f"[{index}/{len(samples)}] {sid} "
                  f"{record['verdict']}/{record['local_manipulation']} "
                  f"calls={order} {elapsed:.1f}s", flush=True)
        except Exception as exc:  # noqa: BLE001
            failures.append({
                'sample_id': sid,
                'error': f'{type(exc).__name__}: {exc}',
                'elapsed_s': round(time.perf_counter() - t0, 2),
            })
            with (out / 'failures.jsonl').open('a', encoding='utf-8') as handle:
                handle.write(json.dumps(failures[-1], ensure_ascii=False) + '\n')
            print(f"[{index}/{len(samples)}] {sid} FAILED: "
                  f"{failures[-1]['error']}", flush=True)
        finally:
            release_memory()

    (out / 'records.json').write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')
    (out / 'failures.json').write_text(
        json.dumps(failures, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8')
    prompt = fsm._mllm.system_prompt_record()
    if prompt:
        (out / 'system_prompt.json').write_text(
            json.dumps(prompt, ensure_ascii=False, indent=2) + '\n',
            encoding='utf-8')
        (out / 'prompt_deep.txt').write_text(prompt['text'], encoding='utf-8')
    (out / 'run_meta.json').write_text(json.dumps({
        'schema': 'deep_path_diag/1',
        'arm': args.arm,
        'code_root': str(code_root),
        'code_commit': subprocess.run(
            ['git', 'rev-parse', 'HEAD'], cwd=code_root,
            capture_output=True, text=True).stdout.strip(),
        'started_at': started_at,
        'finished_at': time.strftime('%Y-%m-%dT%H:%M:%S'),
        'n': len(records),
        'failed': len(failures),
        'request_mode': 'deep',
        'first_look': False,
        'last_check': args.last_check,
        'candidate_exclusion': args.candidate_exclusion == 'on',
        'tools': ['probe', 'trufor', 'pim'],
        'decoding': 'greedy',
        'inference_mode': 'non-thinking',
        'max_new_tokens': getattr(fsm._mllm, '_max_new_tokens', None),
        'cache_dir': str(cache),
        'environment': environment(fsm),
        'prompt': prompt,
        'generation_totals': {
            'model_call_attempts': sum(
                len(r['model_calls']) for r in records),
            'generated_tokens': sum(
                int((c.get('generation_stats') or {}).get(
                    'generated_tokens') or 0)
                for r in records for c in r['model_calls']),
            'truncated_calls': sum(
                bool((c.get('generation_stats') or {}).get('truncated'))
                for r in records for c in r['model_calls']),
            'format_retries': sum(
                int(c.get('attempt') or 0) > 0
                for r in records for c in r['model_calls']),
            'elapsed_s': round(sum(r['elapsed_s'] for r in records), 1),
        },
    }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'done: {out} ({len(records)} records, {len(failures)} failures)')
    return 0 if not failures else 1


if __name__ == '__main__':
    raise SystemExit(main())
