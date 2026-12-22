#!/usr/bin/env python3
"""§14.169 stage3: formal D (vLLM 0.35 c4, Prefix Cache on, BI on) for D0/D1.

One fresh server per group, two sequential 30-sample batches sharing it.
Batch runner code comes from --code-root (main worktree for D0, feature branch
for D1); this orchestration script only starts the server, runs batches, saves
progress/logs/GPU samples/server metrics, and validates record order/count.
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from mllm.perf_profile import GpuSampler  # noqa: E402
from vllm_14164_common import (  # noqa: E402
    MODEL_ID, MODEL_REVISION, SERVED_MODEL_NAME, now_iso,
    scrape_metrics, start_server, stop_server, write_json,
)

CACHE = Path("/root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache")


def sha256(path: Path):
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_json(path, default=None):
    p=Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding='utf-8'))


def run_batch(cmd, log_path: Path, tag: str):
    lines=[]; started=now_iso(); t0=time.perf_counter()
    proc=subprocess.Popen([str(x) for x in cmd], cwd=str(cmd_cwd), env=os.environ.copy(),
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    assert proc.stdout is not None
    for line in proc.stdout:
        lines.append(line); sys.stdout.write(line); sys.stdout.flush()
    rc=proc.wait(); wall=round(time.perf_counter()-t0,3)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(f"# started_at={started}\n$ {' '.join(str(x) for x in cmd)}\n"+''.join(lines)+
                        f"\n# finished_at={now_iso()} rc={rc} subprocess_wall_s={wall}\n", encoding='utf-8')
    return rc, wall


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--group', required=True, choices=('D0','D1'))
    ap.add_argument('--code-root', required=True)
    ap.add_argument('--out-root', required=True)
    ap.add_argument('--batch-dir', required=True)
    ap.add_argument('--probe-cache', required=True)
    ap.add_argument('--cache-dir', default=str(CACHE))
    args=ap.parse_args()
    global cmd_cwd
    code_root=Path(args.code_root).resolve(); cmd_cwd=str(code_root)
    out_root=Path(args.out_root).resolve(); group_dir=out_root/args.group
    group_dir.mkdir(parents=True, exist_ok=True)
    (group_dir/'traces').mkdir(exist_ok=True)
    batch_dir=Path(args.batch_dir).resolve()
    batches=[('batch1', batch_dir/'samples_batch1.json'),('batch2', batch_dir/'samples_batch2.json')]
    progress={'schema':'stage3_14169_progress/1','group':args.group,'status':'running',
              'started_at':now_iso(),'batches':{}}
    progress_path=group_dir/'progress.json'; progress_md=group_dir/'progress.md'
    write_json(progress_path, progress)
    progress_md.write_text(f"# §14.169 stage3 {args.group} progress\n\n- started: {progress['started_at']}\n", encoding='utf-8')
    sampler=GpuSampler(0.25); sampler.start()
    proc=log_f=None; base_url=None; smeta=None
    group_metrics_start=None; batch_entries=[]
    t_group0=time.perf_counter()
    try:
        os.environ['FORENSIC_ALLOW_GPU']='1'
        base_url, proc, smeta, log_f=start_server(
            group_dir, bi_enabled=True, log_name='vllm_server.log', dev_mode=False,
            enable_per_request_metrics=False, attention_backend='FLASH_ATTN',
            gpu_memory_utilization=0.78, max_model_len=65536,
            max_num_batched_tokens=8192, max_num_seqs=4, limit_images=16,
            mm_processor_cache_gb=4.0, seed=0, enable_prefix_caching=True)
        group_metrics_start=scrape_metrics(base_url, group_dir/'server_metrics_group_start.txt')
        for bi,(bname,manifest) in enumerate(batches,start=1):
            samples=load_json(manifest)['samples']; expected=[s['sample_id'] for s in samples]
            bdir=group_dir/bname; bdir.mkdir(parents=True,exist_ok=True)
            (bdir/'traces').mkdir(exist_ok=True)
            entry={'batch':bname,'manifest':str(manifest),'manifest_sha256':sha256(manifest),
                   'samples_n':len(expected),'started_at':now_iso(),'status':'running'}
            progress['batches'][bname]=entry; progress['current_batch']=bname
            write_json(progress_path,progress)
            with progress_md.open('a',encoding='utf-8') as fh:
                fh.write(f"\n## {bname}\n- started: {entry['started_at']}; expected {len(expected)}\n")
            cmd=[sys.executable, str(code_root/'scripts/run_vllm_14160.py'),
                 '--samples', str(manifest), '--out', str(bdir), '--mode','deep',
                 '--runtime','vllm_http','--concurrency','4','--arm',f'14169_{args.group}_{bname}',
                 '--server-url',base_url,'--model-id',MODEL_ID,'--model-revision',MODEL_REVISION,
                 '--served-model-name',SERVED_MODEL_NAME,'--max-model-len','65536',
                 '--gpu-memory-utilization','0.78','--max-num-seqs','4',
                 '--max-num-batched-tokens','8192','--limit-images','16',
                 '--mm-processor-cache-gb','4.0','--seed','0','--log-submit-events',
                 '--cache-dir',str(args.cache_dir),'--probe-cache',str(Path(args.probe_cache).resolve()),
                 '--enable-prefix-caching']
            cmd_meta={'group':args.group,'batch':bname,'code_root':str(code_root),
                      'manifest':str(manifest),'manifest_sha256':entry['manifest_sha256'],
                      'samples_n':len(expected),'cmd':cmd,'started_at':entry['started_at'],
                      'server_url':base_url,'server_meta':smeta}
            (out_root/'logs').mkdir(exist_ok=True)
            write_json(out_root/'logs'/f'{args.group}_{bname}.cmd.json',cmd_meta)
            rc,wall=run_batch(cmd, bdir/'run.log', f'{args.group}_{bname}')
            entry.update({'finished_at':now_iso(),'returncode':rc,'batch_wall_s':wall})
            recs=load_json(bdir/'records.json',[]) or []
            fails=load_json(bdir/'failures.json',[]) or []
            got=[r.get('sample_id') for r in recs]
            ok=(rc==0 and len(recs)==len(expected) and not fails and got==expected)
            entry.update({'records_n':len(recs),'failures_n':len(fails),
                          'records_order_matches_manifest':got==expected,'ok':ok,
                          'records_path':str(bdir/'records.json'),
                          'failures_path':str(bdir/'failures.json')})
            batch_entries.append(entry); progress['updated_at']=now_iso()
            write_json(progress_path,progress)
            with progress_md.open('a',encoding='utf-8') as fh:
                fh.write(f"- finished: {entry['finished_at']}; rc={rc}; wall={wall}s; records={len(recs)}/{len(expected)}; failures={len(fails)}; ok={ok}\n")
            if not ok:
                raise RuntimeError(f"{args.group}/{bname} failed rc={rc} records={len(recs)}/{len(expected)} failures={len(fails)} order_ok={got==expected}")
        group_metrics_end=scrape_metrics(base_url, group_dir/'server_metrics_group_end.txt')
        stop_server(proc,log_f); proc=log_f=None
        gpu_summary=sampler.stop()
        with (group_dir/'gpu_samples.jsonl').open('w',encoding='utf-8') as fh:
            for s in getattr(sampler,'samples',[]):
                fh.write(json.dumps(s)+'\n')
        write_json(group_dir/'gpu_summary.json', gpu_summary)
        total_wall=round(time.perf_counter()-t_group0,3)
        gm={'schema':'stage3_14169_group_meta/1','group':args.group,'status':'completed',
            'code_root':str(code_root),'started_at':progress['started_at'],'finished_at':now_iso(),
            'cold_start_s':smeta.get('cold_start_s'),'total_wall_s':total_wall,
            'records_n':sum(b['records_n'] for b in batch_entries),
            'failures_n':sum(b['failures_n'] for b in batch_entries),
            'batches':batch_entries,'gpu_summary':gpu_summary,
            'server_meta_path':str(group_dir/'vllm_server_meta.json'),
            'group_metrics_start':group_metrics_start,'group_metrics_end':group_metrics_end}
        write_json(group_dir/'group_meta.json',gm)
        progress.update({'status':'completed','finished_at':gm['finished_at']})
        write_json(progress_path,progress)
        with progress_md.open('a',encoding='utf-8') as fh:
            fh.write(f"\n- group completed: {gm['finished_at']}; total_wall={total_wall}s; records={gm['records_n']}/60\n")
        print(f"[{args.group}] completed: {gm['records_n']}/60 in {total_wall}s", flush=True)
        return 0
    except Exception as exc:
        progress.update({'status':'failed','error':str(exc),'failed_at':now_iso()})
        write_json(progress_path,progress)
        with progress_md.open('a',encoding='utf-8') as fh:
            fh.write(f"\n- FAILED: {exc}\n")
        if proc is not None:
            stop_server(proc,log_f)
        try:
            sampler.stop()
        except Exception:  # noqa: BLE001
            pass
        print(f"[{args.group}] FAILED: {exc}", flush=True)
        return 1


if __name__=='__main__':
    raise SystemExit(main())
