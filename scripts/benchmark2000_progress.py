#!/usr/bin/env python3
"""Progress state + live snapshots for §14.200.4–8 formal benchmark2000 eval.

Scans per-group batch_done/records markers (never trusting only an in-memory
counter), maintains EXP/progress.json + progress.txt + progress.jsonl and a
lightweight review/progress.html page. Atomic writes + advisory file lock allow
the orchestrator and a persistent expert worker to update safely.
"""
from __future__ import annotations
import argparse, fcntl, json, os, subprocess, sys, time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import benchmark2000_common as C

GROUP_ORDER = list(C.GROUP_ORDER)
GROUP_LABELS = {
    "A_probe": "A PROBE single expert",
    "B_trufor": "B TruFor single expert",
    "C_pim": "C PIM single expert",
    "F_fast": "F Autonomous fast A3",
    "G_auto_deep": "G Autonomous deep B2",
    "D_fixed_dual": "D Fixed dual deep (PROBE→TruFor)",
    "E_fixed_triple": "E Fixed triple deep (PROBE→TruFor→PIM)",
}
STAGES = [
    {"stage": "14.200.4", "groups": [], "title": "environment + batch001 seven-group validation"},
    {"stage": "14.200.5", "groups": ["A_probe", "B_trufor", "C_pim"], "title": "single experts 2000"},
    {"stage": "14.200.6", "groups": ["F_fast", "G_auto_deep"], "title": "autonomous fast/deep 2000"},
    {"stage": "14.200.7", "groups": ["D_fixed_dual", "E_fixed_triple"], "title": "fixed dual/triple 2000"},
    {"stage": "14.200.8", "groups": [], "title": "unified analysis + workbench"},
]


def _lock_file(name="progress.lock"):
    C.ensure_dirs()
    p = C.EXP / name
    fh = open(p, "a+", encoding="utf-8")
    fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
    return fh


def load_state() -> dict:
    return C.jload(C.EXP / "state.json", {}) or {}


def save_state(state: dict):
    C.jwrite(C.EXP / "state.json", state)


def _gpu_info():
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.used,memory.total,utilization.gpu",
             "--format=csv,noheader,nounits"], text=True, timeout=10).strip()
        parts = [x.strip() for x in out.splitlines()[0].split(",")]
        return {"mem_used_mb": float(parts[0]), "mem_total_mb": float(parts[1]),
                "util_gpu": float(parts[2])}
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc)}


def _disk_info():
    try:
        st = os.statvfs("/root/autodl-tmp")
        return {"free_gb": round(st.f_bavail * st.f_frsize / (1024 ** 3), 2),
                "total_gb": round(st.f_blocks * st.f_frsize / (1024 ** 3), 2)}
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc)}


def _read_jsonl_last_sid_count(path: Path):
    if not path.exists():
        return 0, 0
    ids, lines = set(), 0
    try:
        with path.open("r", encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                lines += 1
                try:
                    d = json.loads(line)
                    if d.get("sample_id"):
                        ids.add(d["sample_id"])
                except Exception:
                    pass
    except Exception:
        return 0, 0
    return len(ids), lines


def scan_group(group: str) -> dict:
    base = C.group_out_dir(group)
    batches_done = []
    batches_partial = []
    total_records = 0
    total_failures = 0
    total_new = 0
    total_reused = 0
    batch_wall = {}
    failed_batches = []
    for batch in range(1, 101):
        bdir = base / f"batch{batch:03d}"
        if not bdir.exists():
            continue
        done = C.jload(bdir / "batch_done.json", None)
        nrec, nlines = _read_jsonl_last_sid_count(bdir / "records.jsonl")
        nfail = 0
        fj = C.jload(bdir / "failures.json", None)
        if isinstance(fj, list):
            nfail = len(fj)
        elif (bdir / "failures.jsonl").exists():
            fn, _ = _read_jsonl_last_sid_count(bdir / "failures.jsonl")
            nfail = fn
        meta = C.jload(bdir / "run_meta.json", {}) or {}
        wall = meta.get("wall_elapsed_s") or meta.get("elapsed_s")
        if done and done.get("done") and int(done.get("n_records", nrec)) == 20:
            batches_done.append(batch)
            total_records += int(done.get("n_records", 20))
            total_failures += int(done.get("n_failures", 0) or 0)
            if wall:
                batch_wall[batch] = float(wall)
            total_new += int(done.get("n_new_inferred", 20) or 0)
            total_reused += int(done.get("n_reused", 0) or 0)
        elif nrec > 0 or nfail > 0:
            batches_partial.append(batch)
            total_records += nrec
            total_failures += nfail
            if nrec + nfail >= 20 and nfail > 0:
                failed_batches.append(batch)
    return {
        "group": group, "label": GROUP_LABELS.get(group, group),
        "batches_done": len(batches_done), "completed_batches": batches_done,
        "partial_batches": sorted(set(batches_partial)),
        "failed_batches": sorted(set(failed_batches)),
        "records_done": total_records, "total_requested": 2000,
        "n_new_inferred": total_new, "n_reused": total_reused,
        "failures_seen": total_failures,
        "batch_wall_s": batch_wall,
        "mean_batch_wall_s": round(sum(batch_wall.values()) / len(batch_wall), 3) if batch_wall else None,
    }


def build_snapshot() -> dict:
    state = load_state()
    groups = {g: scan_group(g) for g in GROUP_ORDER}
    total_records = sum(g["records_done"] for g in groups.values())
    total_batches = sum(g["batches_done"] for g in groups.values())
    total_requested = 7 * 2000
    now = C.ts()
    # ETA from observed completed batch walls per group
    remaining_eta_s = 0.0
    for g, info in groups.items():
        if info["mean_batch_wall_s"] and info["batches_done"] < 100:
            remaining_eta_s += info["mean_batch_wall_s"] * (100 - info["batches_done"])
    shape = {
        "schema": "benchmark2000_progress_14200/1",
        "updated_at": now,
        "status": state.get("status", "initialized"),
        "stage": state.get("stage"),
        "stage_index": state.get("stage_index"),
        "current_group": state.get("current_group"),
        "current_batch": state.get("current_batch"),
        "paused_reason": state.get("paused_reason"),
        "started_at": state.get("started_at"),
        "last_event": state.get("last_event"),
        "batch_done_total": total_batches,
        "records_done_total": total_records,
        "records_requested_total": total_requested,
        "overall_progress_pct": round(100.0 * total_records / total_requested, 3),
        "eta_remaining_hours_from_observed": round(remaining_eta_s / 3600.0, 2),
        "gpu": _gpu_info(),
        "disk_autodl_tmp": _disk_info(),
        "groups": groups,
        "group_order": GROUP_ORDER,
    }
    return shape


def render_text(snap: dict) -> str:
    lines = []
    lines.append(f"benchmark2000 formal seven-group progress @ {snap['updated_at']}")
    lines.append(f"status={snap['status']} stage={snap['stage']} stage_index={snap['stage_index']} "
                 f"current={snap['current_group']} batch={snap['current_batch']}")
    if snap.get("paused_reason"):
        lines.append(f"PAUSED_REASON: {snap['paused_reason']}")
    lines.append(f"records={snap['records_done_total']}/{snap['records_requested_total']} "
                 f"({snap['overall_progress_pct']}%) batches_done={snap['batch_done_total']}/700 "
                 f"eta_remaining_hours(observed)={snap['eta_remaining_hours_from_observed']}")
    g = snap.get("gpu", {}); d = snap.get("disk_autodl_tmp", {})
    lines.append(f"gpu={g} disk={d}")
    for name in GROUP_ORDER:
        x = snap["groups"][name]
        lines.append(f"  {name:15s} batches={x['batches_done']:3d}/100 records={x['records_done']:4d}/2000 "
                     f"partial={x['partial_batches']} failed_batches={x['failed_batches']} "
                     f"failures={x['failures_seen']} mean_batch_wall_s={x['mean_batch_wall_s']}")
    return "\n".join(lines) + "\n"


def render_html(snap: dict) -> str:
    rows = []
    for name in GROUP_ORDER:
        x = snap["groups"][name]
        pct = round(100.0 * x["records_done"] / 2000, 1)
        rows.append(
            f"<tr><td>{name}</td><td>{x['label']}</td><td>{x['batches_done']}/100</td>"
            f"<td>{x['records_done']}/2000</td><td>{pct}%</td>"
            f"<td>{x['failures_seen']}</td><td>{x['mean_batch_wall_s']}</td></tr>")
    return f"""<!doctype html><html lang="zh"><head><meta charset="utf-8">
<title>benchmark2000 eval progress</title>
<style>body{{font-family:system-ui,sans-serif;margin:24px;background:#fafafa;color:#17202a}}
table{{border-collapse:collapse;width:100%;background:#fff}}td,th{{border:1px solid #dcdfe3;padding:6px 10px;font-size:14px}}
.bar{{height:16px;background:#e6e8eb;border-radius:8px;overflow:hidden}}.fill{{height:100%;background:#2f6fde}}
.muted{{color:#5a6572;font-size:13px}}</style></head><body>
<h1>benchmark2000 七组正式评测进度</h1>
<p>status=<b>{snap['status']}</b> stage=<b>{snap['stage']}</b> current=<b>{snap['current_group']} / batch {snap['current_batch']}</b> updated={snap['updated_at']}</p>
<div class="bar"><div class="fill" style="width:{snap['overall_progress_pct']}%"></div></div>
<p class="muted">records {snap['records_done_total']}/{snap['records_requested_total']} ({snap['overall_progress_pct']}%) · batches {snap['batch_done_total']}/700 · ETA(observed) {snap['eta_remaining_hours_from_observed']}h · {snap.get('paused_reason') or ''}</p>
<table><thead><tr><th>group</th><th>label</th><th>batches</th><th>records</th><th>pct</th><th>failures</th><th>mean batch wall s</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table>
<p class="muted">Generated by scripts/benchmark2000_progress.py — refresh to update. Full dataset/cache/workbench stays on cloud.</p>
</body></html>"""


def write_snapshot(extra_event: dict | None = None):
    snap = build_snapshot()
    C.jwrite(C.EXP / "progress.json", snap)
    (C.EXP / "progress.txt").write_text(render_text(snap), encoding="utf-8")
    html = render_html(snap)
    (C.EXP / "progress.html").write_text(html, encoding="utf-8")
    try:
        C.REVIEW.mkdir(parents=True, exist_ok=True)
        (C.REVIEW / "progress.html").write_text(html, encoding="utf-8")
    except Exception:
        pass
    if extra_event is not None:
        C.write_progress_line(extra_event)
    return snap


def update_progress(group=None, batch=None, meta=None, event="tick", stage=None,
                    status=None, current_group=None, current_batch=None,
                    paused_reason=None, extra=None) -> dict:
    fh = _lock_file()
    try:
        state = load_state()
        if not state.get("started_at"):
            state["started_at"] = C.ts()
        if stage is not None:
            state["stage"] = stage
        if status is not None:
            state["status"] = status
        if current_group is not None:
            state["current_group"] = current_group
        if current_batch is not None:
            state["current_batch"] = current_batch
        elif group is not None and batch is not None:
            state["current_group"] = group
            state["current_batch"] = batch
        if paused_reason is not None:
            state["paused_reason"] = paused_reason
        if status == "running":
            state["paused_reason"] = None
        ev = {"schema": "benchmark2000_progress_event_14200/1", "timestamp": C.ts(),
              "event": event, "group": group, "batch": batch,
              "stage": state.get("stage"), "status": state.get("status"),
              "current_group": state.get("current_group"),
              "current_batch": state.get("current_batch"),
              "meta": meta or {}, "extra": extra or {}}
        state["last_event"] = ev
        state["updated_at"] = C.ts()
        save_state(state)
        snap = write_snapshot(ev)
        return snap
    finally:
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
        finally:
            fh.close()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--watch", type=float, default=0.0,
                    help="refresh every N seconds (0 = once)")
    args = ap.parse_args(argv)
    while True:
        if args.write:
            fh = _lock_file()
            try:
                snap = write_snapshot()
            finally:
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN); fh.close()
        else:
            snap = build_snapshot()
        if args.json:
            print(json.dumps(snap, ensure_ascii=False, indent=1))
        else:
            print(render_text(snap), flush=True)
        if args.watch <= 0:
            return 0
        time.sleep(args.watch)


if __name__ == "__main__":
    raise SystemExit(main())
