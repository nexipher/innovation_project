#!/usr/bin/env python3
"""§14.166 orchestrator: A1-A4 -> C1-C4 -> D1-D4 sequential, progress after each
batch (by group runners), commit+push after each completed group (push failure
never interrupts evaluation), sample-level resume by skipping completed records."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
EXP_DEFAULT = ROOT / "sft_data/inference_acceleration_14166_20261221"
GROUPS = ("A", "C", "D")
ATTR = "Co-Authored-By: Claude Code <noreply@anthropic.com>"


def now_iso():
    return datetime.now().isoformat(timespec="seconds")


def write_json(path: Path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def load_json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def run_logged(cmd, log_path: Path, console_path: Path, master_path: Path):
    log_path.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    with log_path.open("a", encoding="utf-8") as lf, \
            console_path.open("a", encoding="utf-8") as cf, \
            master_path.open("a", encoding="utf-8") as mf:
        header = f"\n===== {now_iso()} $ {' '.join(str(c) for c in cmd)} =====\n"
        lf.write(header); lf.flush()
        cf.write(header); cf.flush()
        mf.write(header); mf.flush()
        proc = subprocess.Popen([str(c) for c in cmd], cwd=str(ROOT),
                                env=os.environ.copy(), stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, bufsize=1)
        assert proc.stdout is not None
        for line in proc.stdout:
            lf.write(line); lf.flush()
            cf.write(line); cf.flush()
            sys.stdout.write(line); sys.stdout.flush()
        rc = proc.wait()
        foot = f"===== {now_iso()} rc={rc} wall={round(time.perf_counter()-t0,3)}s =====\n"
        lf.write(foot); cf.write(foot); mf.write(foot)
    return rc


def group_complete(exp: Path, group: str):
    gm = load_json(exp / group / "group_meta.json", {}) or {}
    if gm.get("status") != "completed":
        return False
    recs_n = 0
    fails_n = 0
    for b in (1, 2, 3, 4):
        out = exp / group / f"batch{b}"
        recs = load_json(out / "records.json", []) or []
        fs = load_json(out / "failures.json", []) or []
        m = (load_json(exp / f"samples_batch{b}.json", {}) or {}).get("samples") or []
        ids = [s["sample_id"] for s in m]
        if [r.get("sample_id") for r in recs] != ids or fs:
            return False
        recs_n += len(recs)
        fails_n += len(fs)
    return recs_n == 200 and fails_n == 0


def commit_push_group(exp: Path, group: str, push_timeout_s: float = 240.0):
    push_log = exp / "logs" / "push_attempts.jsonl"
    def log(obj):
        obj["timestamp"] = now_iso()
        with push_log.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(obj, ensure_ascii=False) + "\n")
    if exp.resolve() != EXP_DEFAULT.resolve():
        print(f"[commit] test exp dir {exp}; skip git", flush=True)
        return {"skipped": True, "reason": "test_exp_dir"}
    paths = [
        f"sft_data/inference_acceleration_14166_20261221/{group}",
        "sft_data/inference_acceleration_14166_20261221/progress.md",
        "sft_data/inference_acceleration_14166_20261221/progress.json",
        "sft_data/inference_acceleration_14166_20261221/stage_stats.json",
        "sft_data/inference_acceleration_14166_20261221/stage_stats.csv",
        "sft_data/inference_acceleration_14166_20261221/logs",
    ]
    # required config/inputs with first group commit
    if group == "A":
        paths += [
            "sft_data/inference_acceleration_14166_20261221/samples_200.json",
            "sft_data/inference_acceleration_14166_20261221/samples_200.csv",
            "sft_data/inference_acceleration_14166_20261221/samples_batch1.json",
            "sft_data/inference_acceleration_14166_20261221/samples_batch2.json",
            "sft_data/inference_acceleration_14166_20261221/samples_batch3.json",
            "sft_data/inference_acceleration_14166_20261221/samples_batch4.json",
            "sft_data/inference_acceleration_14166_20261221/expert_cache",
            "scripts/run_14166_all.py",
            "scripts/run_14166_baseline_group.py",
            "scripts/run_14166_vllm_group.py",
            "scripts/progress_14166.py",
        ]
    r = subprocess.run(["git", "add", "-A", "-f", *paths], cwd=str(ROOT),
                       capture_output=True, text=True)
    if r.returncode != 0:
        log({"group": group, "stage": "git_add", "ok": False,
             "stderr": r.stderr[-2000:]})
        return {"ok": False, "stage": "git_add", "stderr": r.stderr}
    st = subprocess.run(["git", "status", "--porcelain", "--", *paths],
                        cwd=str(ROOT), capture_output=True, text=True)
    if not st.stdout.strip():
        log({"group": group, "stage": "git_commit", "ok": True, "skipped": "nothing staged"})
        return {"ok": True, "skipped": "nothing staged"}
    msg = (f"feat(plan-14.166): complete {group} group 200-image deep evaluation\n\n"
           f"Group {group} of fixed §14.142 200-image A/C/D deep evaluation completed and "
           f"pushed with stage progress; sample-level resume supported.\n\n{ATTR}\n")
    cm = subprocess.run(["git", "commit", "-m", msg], cwd=str(ROOT),
                        capture_output=True, text=True)
    if cm.returncode != 0:
        log({"group": group, "stage": "git_commit", "ok": False,
             "stdout": cm.stdout[-2000:], "stderr": cm.stderr[-2000:]})
        print(f"[commit] {group} commit failed: {cm.stderr[-500:]}", flush=True)
        return {"ok": False, "stage": "git_commit", "stderr": cm.stderr}
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(ROOT),
                          capture_output=True, text=True).stdout.strip()
    print(f"[commit] {group} committed {head}", flush=True)
    push_ok = False
    push_msg = ""
    try:
        pr = subprocess.run(["git", "push", "origin", "codex/deep-inference-acceleration"],
                            cwd=str(ROOT), capture_output=True, text=True,
                            timeout=push_timeout_s)
        push_ok = (pr.returncode == 0)
        push_msg = (pr.stdout + "\n" + pr.stderr)[-2000:]
    except subprocess.TimeoutExpired:
        push_msg = f"push timeout after {push_timeout_s}s"
    except Exception as exc:  # noqa: BLE001
        push_msg = f"push exception: {type(exc).__name__}: {exc}"
    log({"group": group, "stage": "git_push", "ok": push_ok,
         "commit": head, "message": push_msg})
    print(f"[push] {group} {'OK' if push_ok else 'FAILED (kept local commit)'}: {push_msg.strip()[-400:]}",
          flush=True)
    return {"ok": True, "commit": head, "push_ok": push_ok, "push_message": push_msg}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp-dir", default=str(EXP_DEFAULT))
    ap.add_argument("--groups", default="A,C,D")
    ap.add_argument("--no-commit", action="store_true")
    args = ap.parse_args()
    exp = Path(args.exp_dir).resolve()
    console = exp / "logs" / "console.log"
    master = exp / "logs" / "master.log"
    state_path = exp / "logs" / "orchestrator_state.json"
    (exp / "logs").mkdir(parents=True, exist_ok=True)
    groups = [x.strip() for x in args.groups.split(",") if x.strip()]
    state = load_json(state_path) or {"schema": "inference_accel_166_orchestrator/1",
                                      "started_at": now_iso(), "groups": {}}
    state["status"] = "running"
    state["updated_at"] = now_iso()
    state["groups_requested"] = groups
    write_json(state_path, state)
    for g in groups:
        if g not in GROUPS:
            raise SystemExit(f"unknown group {g}")
        if group_complete(exp, g):
            print(f"[SKIP] {g} group already complete (200/200, 0 failures)", flush=True)
            state["groups"].setdefault(g, {})["status"] = "completed_skipped"
            write_json(state_path, state)
            continue
        state["current_group"] = g
        state["groups"].setdefault(g, {})["started_at"] = now_iso()
        state["groups"][g]["status"] = "running"
        write_json(state_path, state)
        script = (ROOT / "scripts/run_14166_baseline_group.py" if g == "A"
                  else ROOT / "scripts/run_14166_vllm_group.py")
        cmd = [sys.executable, str(script), "--group", g, "--exp-dir", str(exp)]
        rc = run_logged(cmd, exp / "logs" / f"group_{g}.log", console, master)
        if rc != 0 or not group_complete(exp, g):
            state["groups"][g].update({"status": "failed", "returncode": rc,
                                       "failed_at": now_iso()})
            state["status"] = "stopped_on_failure"
            state["updated_at"] = now_iso()
            state["stop_reason"] = f"group {g} rc={rc} complete={group_complete(exp, g)}"
            write_json(state_path, state)
            print(f"[ORCH STOP] {state['stop_reason']}", flush=True)
            return 2
        state["groups"][g].update({"status": "completed", "finished_at": now_iso(),
                                   "returncode": rc})
        write_json(state_path, state)
        if not args.no_commit:
            commit_push_group(exp, g)
        state["updated_at"] = now_iso()
        write_json(state_path, state)
    state["status"] = "completed"
    state["finished_at"] = now_iso()
    state["updated_at"] = now_iso()
    state.pop("current_group", None)
    write_json(state_path, state)
    try:
        import progress_14166
        progress_14166.update_progress(exp)
    except Exception as exc:  # noqa: BLE001
        print(f"[ORCH] progress warning: {exc}", flush=True)
    print(f"[ORCH DONE] groups={groups} finished_at={now_iso()}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
