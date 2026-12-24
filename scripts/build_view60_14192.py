#!/usr/bin/env python3
"""Build A0=formal-main-reference / A1=A1-Fix view for existing §14.186 analyzer."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
EXP = ROOT / "sft_data/deep_a1_validation_fix_14191_20261224"
VIEW = EXP / "view60"
BASELINE = ROOT / "sft_data/original_image_context_14185_20261223"
A1FIX = EXP / "A1Fix_60"


def _json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _load_records(p: Path):
    if p.is_dir():
        if (p / "records.json").exists():
            return _json(p / "records.json", []) or []
        if (p / "records.jsonl").exists():
            return [json.loads(x) for x in
                    (p / "records.jsonl").read_text(encoding="utf-8").splitlines()
                    if x.strip()]
    return []


def _link(src: Path, dst: Path):
    if dst.exists() or dst.is_symlink():
        if dst.is_symlink():
            dst.unlink()
        elif dst.is_dir():
            shutil.rmtree(dst)
        else:
            dst.unlink()
    dst.symlink_to(src)


def main() -> int:
    VIEW.mkdir(parents=True, exist_ok=True)
    # manifests
    m_dst = VIEW / "manifests"
    if m_dst.exists() or m_dst.is_symlink():
        if m_dst.is_symlink():
            m_dst.unlink()
        else:
            shutil.rmtree(m_dst)
    m_dst.symlink_to(BASELINE / "manifests")
    # A0 = formal main reference (old §14.186 A1 results; runtime == fbe1c65b)
    _link(BASELINE / "A1_16", VIEW / "A0_16")
    _link(BASELINE / "A1_remaining44", VIEW / "A0_remaining44")
    # A1 = A1-Fix
    _link(A1FIX / "16", VIEW / "A1_16")
    rem = VIEW / "A1_remaining44"
    if rem.exists() or rem.is_symlink():
        if rem.is_symlink():
            rem.unlink()
        else:
            shutil.rmtree(rem)
    rem.mkdir(parents=True)
    recs = []
    for batch in ("batch1", "batch2"):
        bdir = A1FIX / "remaining44" / batch
        for r in _load_records(bdir):
            tp = str(r.get("trace_path") or "")
            if tp and not Path(tp).is_absolute():
                cand = ROOT / tp
                if cand.exists():
                    r = dict(r)
                    r["trace_path"] = str(cand)
            recs.append(r)
    (rem / "records.json").write_text(
        json.dumps(recs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # concat perf_calls while fixing trace paths? perf calls independent
    perf_lines = []
    for batch in ("batch1", "batch2"):
        p = A1FIX / "remaining44" / batch / "perf_calls.jsonl"
        if p.exists():
            perf_lines.extend([x for x in p.read_text(encoding="utf-8").splitlines()
                               if x.strip()])
    (rem / "perf_calls.jsonl").write_text(
        "\n".join(perf_lines) + ("\n" if perf_lines else ""), encoding="utf-8")
    # combined run_meta walls
    metas = [_json(A1FIX / "remaining44" / b / "run_meta.json", {})
             for b in ("batch1", "batch2")]
    wall = round(sum(float(m.get("wall_elapsed_s") or 0) for m in metas
                     if isinstance(m, dict)), 3)
    meta = dict(metas[0] if metas and isinstance(metas[0], dict) else {})
    meta.update({
        "arm": "A1Fix_remaining44_combined",
        "wall_elapsed_s": wall,
        "n_records": len(recs),
        "n_failures": 0,
        "batches": [m.get("batch_wall_elapsed_s") for m in metas
                    if isinstance(m, dict)],
    })
    (rem / "run_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out = VIEW / "analysis_view60"
    cmd = [sys.executable, str(ROOT / "scripts/analyze_14186.py"),
           "--exp", str(VIEW), "--out", str(out),
           "--phases", "16,remaining44,60"]
    print("running", " ".join(cmd), flush=True)
    rc = subprocess.call(cmd, cwd=str(ROOT))
    print("analyzer rc", rc)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
