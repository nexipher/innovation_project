#!/usr/bin/env python3
"""§14.200.4–7 persistent formal benchmark2000 seven-group orchestrator.

Strict order: A → B → C → F → G → D → E. Batch001 must already pass the
seven-group engineering validation (scripts/validate_benchmark2000_batch001.py)
before this orchestrator runs stage batches 002–100. It:
  * updates progress before/after every 20-image batch (progress.json/txt/html);
  * skips completed batches; partial batches resume without rerunning completed samples;
  * checkpoints/commits/pushes every 10 batches and at each group completion;
  * keeps one persistent frozen deep-vLLM server for G/D/E;
  * pauses with a concrete reason on config drift, missing evidence, OOM/GPU loss,
    persistent service failure, or insufficient disk space;
  * never changes runtime code/prompts/weights/thresholds/budgets and never reruns
    completed records for better scores.
"""
from __future__ import annotations
import argparse, fcntl, json, os, signal, subprocess, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import benchmark2000_common as C
from benchmark2000_progress import update_progress, build_snapshot, GROUP_ORDER

GROUP_STAGE = {
    "A_probe": "14.200.5", "B_trufor": "14.200.5", "C_pim": "14.200.5",
    "F_fast": "14.200.6", "G_auto_deep": "14.200.6",
    "D_fixed_dual": "14.200.7", "E_fixed_triple": "14.200.7",
}
LIGHT_PATHS = [
    "plan.md", "KNOWN_ISSUES.md", "claude_operation_log.md",
    "scripts/benchmark2000_common.py", "scripts/prepare_benchmark2000_eval.py",
    "scripts/run_benchmark2000_experts.py", "scripts/run_benchmark2000_fast.py",
    "scripts/run_benchmark2000_deep.py", "scripts/run_benchmark2000_vllm.py",
    "scripts/run_benchmark2000_formal.py", "scripts/benchmark2000_progress.py",
    "scripts/launch_benchmark2000_vllm_server.py",
    "scripts/validate_benchmark2000_batch001.py", "scripts/analyze_benchmark2000_formal.py",
    "scripts/benchmark2000_analysis_features.py",
    "scripts/build_workbench_benchmark2000.py", "scripts/show_benchmark2000_progress.py",
    "scripts/render_benchmark2000_reports.py", "scripts/validate_workbench_benchmark2000.js",
    "docs/development/14.200.5.md",
    "sft_data/benchmark2000_formal_14200/config",
    "sft_data/benchmark2000_formal_14200/manifests",
    "sft_data/benchmark2000_formal_14200/analysis",
    "sft_data/benchmark2000_formal_14200/progress.json",
    "sft_data/benchmark2000_formal_14200/progress.txt",
    "sft_data/benchmark2000_formal_14200/progress.html",
    "sft_data/benchmark2000_formal_14200/progress.jsonl",
    "sft_data/benchmark2000_formal_14200/state.json",
    "sft_data/benchmark2000_formal_14200/stage_reports",
    "sft_data/benchmark2000_formal_14200/BENCHMARK2000_REPORT.md",
    "sft_data/benchmark2000_formal_14200/EXECUTIVE_SUMMARY.md",
    "sft_data/benchmark2000_formal_14200/summary.json",
    "sft_data/benchmark2000_formal_14200/README.md",
]


def log(msg: str):
    C.LOGS.mkdir(parents=True, exist_ok=True)
    line = f"[{C.ts()}] {msg}"
    print(line, flush=True)
    with (C.LOGS / "formal_orchestrator.log").open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def pause(reason: str, group: str | None = None, batch: int | None = None):
    log(f"PAUSE: {reason}")
    try:
        (C.EXP / "PAUSED_REASON.txt").write_text(f"[{C.ts()}] {reason}\n", encoding="utf-8")
    except Exception:
        pass
    update_progress(group=group, batch=batch, event="paused", status="paused",
                    paused_reason=reason)
    return 2


def check_environment(need_gpu: bool = True, min_disk_gb: float = 8.0, min_free_gpu_gb: float | None = None):
    issues = []
    try:
        mm = int(Path("/sys/fs/cgroup/memory.max").read_text().strip())
        if mm < 40 * (1024 ** 3):
            issues.append(f"cgroup memory.max unexpectedly small: {mm}")
    except Exception:
        pass
    try:
        ev = Path("/sys/fs/cgroup/memory.events").read_text()
        if "oom_kill 0" not in ev:
            issues.append(f"cgroup oom_kill event present: {ev.strip()}")
    except Exception:
        pass
    try:
        st = os.statvfs("/root/autodl-tmp")
        free_gb = st.f_bavail * st.f_frsize / (1024 ** 3)
        if free_gb < min_disk_gb:
            issues.append(f"disk free too small: {free_gb:.2f}GB < {min_disk_gb}GB")
    except Exception:
        pass
    if need_gpu:
        try:
            out = subprocess.check_output(
                ["nvidia-smi", "--query-gpu=name,memory.total,memory.used", "--format=csv,noheader,nounits"],
                text=True, timeout=15).strip().splitlines()
            if not out:
                issues.append("nvidia-smi returned no GPU")
            elif min_free_gpu_gb is not None:
                parts = [x.strip() for x in out[0].split(",")]
                free_gb = (float(parts[1]) - float(parts[2])) / 1024.0
                if free_gb < min_free_gpu_gb:
                    issues.append(f"GPU free memory too small: {free_gb:.2f}GB < {min_free_gpu_gb}GB")
        except Exception as exc:  # noqa: BLE001
            issues.append(f"GPU check failed: {exc}")
    return issues


def _light_files(paths):
    out = []
    for rel in paths:
        p = ROOT / rel
        if not p.exists():
            continue
        if p.is_file():
            if p.stat().st_size <= 25 * (1024 ** 2) and not p.name.startswith("per_image_long"):
                out.append(rel)
        else:
            for q in p.rglob("*"):
                if not q.is_file():
                    continue
                r = str(q.relative_to(ROOT))
                if q.stat().st_size > 25 * (1024 ** 2) or q.name.startswith("per_image_long"):
                    continue
                if any(part in ("logs", "expert_cache", "expert_measurements", "deep", "fast", "review") for part in q.parts):
                    continue
                if q.name.startswith("progress.lock") or q.name.endswith(".zip") or q.name.endswith(".npz"):
                    continue
                out.append(r)
    return sorted(set(out))


def git_commit_push(message: str, allow_push: bool = True, paths: list[str] | None = None) -> bool:
    use = paths if paths is not None else LIGHT_PATHS
    existing = _light_files(use)
    if not existing:
        return False
    try:
        subprocess.check_call(["git", "add", "--"] + existing, cwd=str(ROOT))
        diff = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=str(ROOT))
        if diff.returncode == 0:
            log("git: nothing to commit")
            return True
        subprocess.check_call(["git", "commit", "-m", message], cwd=str(ROOT))
        log(f"git: committed {subprocess.check_output(['git','rev-parse','--short','HEAD'], cwd=str(ROOT), text=True).strip()}")
    except Exception as exc:  # noqa: BLE001
        log(f"git commit failed: {exc}")
        return False
    if allow_push:
        ok = False
        for i in range(2):
            try:
                subprocess.check_call(["git", "push", "origin", "HEAD"], cwd=str(ROOT),
                                      timeout=25)
                ok = True; break
            except Exception as exc:  # noqa: BLE001
                log(f"git push attempt {i+1} failed: {exc}")
                time.sleep(2)
        if not ok:
            log("git: push temporarily failed; local commit preserved (will retry at next checkpoint/final)")
        else:
            log("git: pushed")
    return True


def start_or_reuse_vllm_server():
    info = C.jload(C.DEEP_DIR / "vllm_server/server_info.json", None) or {}
    url = info.get("server_url")
    if url:
        try:
            with urllib.request.urlopen(url.rstrip("/") + "/health", timeout=3) as resp:
                if resp.status == 200:
                    log(f"using existing vLLM server {url} pid={info.get('pid')}")
                    return url, None
        except Exception:
            pass
    server_dir = C.DEEP_DIR / "vllm_server"; server_dir.mkdir(parents=True, exist_ok=True)
    log_path = C.LOGS / "vllm_server_launcher.log"
    lf = log_path.open("a", encoding="utf-8")
    cmd = [sys.executable, str(ROOT / "scripts/launch_benchmark2000_vllm_server.py"),
           "--out-dir", str(server_dir), "--startup-timeout-s", "900"]
    env = os.environ.copy(); env["FORENSIC_ALLOW_GPU"] = "1"; env["PYTHONUNBUFFERED"] = "1"
    proc = subprocess.Popen(cmd, cwd=str(ROOT), env=env, stdout=lf, stderr=subprocess.STDOUT,
                            start_new_session=True)
    C.jwrite(C.LOGS / "vllm_server_launcher.pid.json", {"pid": proc.pid, "started_at": C.ts()})
    deadline = time.time() + 960
    while time.time() < deadline:
        cur = C.jload(server_dir / "server_info.json", {}) or {}
        if cur.get("status") == "running" and cur.get("server_url"):
            try:
                with urllib.request.urlopen(cur["server_url"].rstrip("/") + "/health", timeout=3) as resp:
                    if resp.status == 200:
                        log(f"started vLLM server {cur['server_url']} pid={cur.get('pid')}")
                        return cur["server_url"], proc
            except Exception:
                pass
        if proc.poll() is not None:
            break
        time.sleep(2)
    raise RuntimeError(f"vLLM server failed to become healthy; see {log_path}")


def stop_vllm_server_if_running():
    info = C.jload(C.DEEP_DIR / "vllm_server/server_info.json", None) or {}
    if info.get("status") == "running" and info.get("pgid"):
        try:
            os.killpg(int(info["pgid"]), signal.SIGTERM)
            log(f"stopped vLLM server pgid={info['pgid']} before non-deep stage")
        except Exception as exc:  # noqa: BLE001
            log(f"vLLM stop warning: {exc}")
    lp = C.jload(C.LOGS / "vllm_server_launcher.pid.json", None) or {}
    if lp.get("pid"):
        try:
            os.kill(int(lp["pid"]), signal.SIGTERM)
        except Exception:
            pass
    for _ in range(30):
        try:
            out = subprocess.check_output(
                ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                text=True, timeout=10).strip().splitlines()[0]
            if float(out) < 5000.0:
                return
        except Exception:
            return
        time.sleep(1)
    time.sleep(5)


def run_cmd_logged(cmd: list[str], log_name: str, env_extra: dict | None = None):
    C.LOGS.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy(); env["FORENSIC_ALLOW_GPU"] = "1"; env["PYTHONUNBUFFERED"] = "1"
    if env_extra:
        env.update(env_extra)
    with (C.LOGS / log_name).open("a", encoding="utf-8") as lf:
        lf.write(f"\n[{C.ts()}] CMD {' '.join(cmd)}\n"); lf.flush()
        proc = subprocess.Popen(cmd, cwd=str(ROOT), env=env, stdout=lf, stderr=subprocess.STDOUT)
        rc = proc.wait()
        lf.write(f"[{C.ts()}] RC {rc}\n")
    return rc


def group_complete(group: str) -> bool:
    base = C.group_out_dir(group)
    for b in range(1, 101):
        d = C.jload(base / f"batch{b:03d}" / "batch_done.json", None)
        if not d or not d.get("done"):
            return False
    return True


def group_done_count(group: str) -> int:
    base = C.group_out_dir(group)
    n = 0
    for b in range(1, 101):
        d = C.jload(base / f"batch{b:03d}" / "batch_done.json", None)
        if d and d.get("done"):
            n += 1
    return n


def batch_done(group: str, batch: int) -> bool:
    d = C.jload(C.group_out_dir(group, batch) / "batch_done.json", None)
    return bool(d and d.get("done"))


def checkpoint_snapshot(group: str, batch: int):
    snap = build_snapshot()
    snap_dir = C.ANALYSIS / "progress_snapshots"; snap_dir.mkdir(parents=True, exist_ok=True)
    C.jwrite(snap_dir / f"{group}_batch{batch:03d}.json", snap)
    C.LOGS.mkdir(parents=True, exist_ok=True)
    (C.LOGS / f"{group}_batch{batch:03d}_checkpoint.txt").write_text(
        f"[{C.ts()}] checkpoint group={group} batch={batch}\n", encoding="utf-8")


def stage_report(group: str) -> str | None:
    """Call unified analysis stage reporter if available (light artifact)."""
    script = ROOT / "scripts/analyze_benchmark2000_formal.py"
    if not script.exists():
        return None
    stage = GROUP_STAGE[group]
    fn = {"A_probe": "ABC", "B_trufor": "ABC", "C_pim": "ABC",
          "F_fast": "FG", "G_auto_deep": "FG",
          "D_fixed_dual": "DE", "E_fixed_triple": "DE"}[group]
    rc = run_cmd_logged([sys.executable, str(script), "--stage", fn, "--group", group],
                        f"analysis_{group}.log")
    return f"rc={rc}"


def run_expert_stage(group, letter, args):
    C.LOGS.mkdir(parents=True, exist_ok=True)
    log_path = C.LOGS / f"expert_worker_{letter}.log"
    cmd = [sys.executable, str(ROOT / "scripts/run_benchmark2000_experts.py"),
           "--group", letter, "--batch-start", str(args.batch_start),
           "--batch-end", str(args.batch_end)]
    env = os.environ.copy(); env["FORENSIC_ALLOW_GPU"] = "1"; env["PYTHONUNBUFFERED"] = "1"
    last_ckpt = (group_done_count(group) // args.checkpoint_every) * args.checkpoint_every
    next_ckpt = last_ckpt + args.checkpoint_every
    with log_path.open("a", encoding="utf-8") as lf:
        lf.write(f"\n[{C.ts()}] CMD {' '.join(cmd)}\n"); lf.flush()
        proc = subprocess.Popen(cmd, cwd=str(ROOT), env=env, stdout=lf, stderr=subprocess.STDOUT)
        while proc.poll() is None:
            time.sleep(15)
            done = group_done_count(group)
            if done >= next_ckpt:
                checkpoint_snapshot(group, min(done, 100))
                if not args.no_commit:
                    git_commit_push(f"chore(plan-14.200.5): {group} checkpoint batch{min(done,100):03d}",
                                    allow_push=not args.no_push)
                last_ckpt = next_ckpt
                next_ckpt += args.checkpoint_every
        rc = proc.wait()
        lf.write(f"[{C.ts()}] RC {rc}\n")
    return rc


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--groups", default=",".join(GROUP_ORDER))
    ap.add_argument("--batch-start", type=int, default=2,
                    help="first batch for full run (batch001 validated separately)")
    ap.add_argument("--batch-end", type=int, default=100)
    ap.add_argument("--no-push", action="store_true")
    ap.add_argument("--no-commit", action="store_true")
    ap.add_argument("--checkpoint-every", type=int, default=10)
    ap.add_argument("--validate-first-batch", action="store_true",
                    help="require batch001 validation JSON passed flag before running")
    args = ap.parse_args(argv)
    C.ensure_dirs()
    groups = [g for g in args.groups.split(",") if g]
    for g in groups:
        if g not in GROUP_ORDER:
            raise SystemExit(f"unknown group {g}")
        if (GROUP_ORDER.index(g) < max(GROUP_ORDER.index(x) for x in groups)) and False:
            pass
    # enforce strict order regardless of input order
    groups = [g for g in GROUP_ORDER if g in groups]
    if args.validate_first_batch:
        v = C.jload(C.ANALYSIS / "batch001_validation.json", None)
        if not v or not v.get("all_passed"):
            raise SystemExit("batch001 validation not passed; run validate_benchmark2000_batch001.py first")
    env_issues = check_environment(need_gpu=False, min_disk_gb=8.0)
    if env_issues:
        return pause("; ".join(env_issues))
    update_progress(status="running", current_group=groups[0], current_batch=args.batch_start,
                    stage=GROUP_STAGE[groups[0]])
    log(f"formal orchestrator start groups={groups} batches={args.batch_start}-{args.batch_end}")
    server_url = None; server_proc = None
    try:
        for group in groups:
            if group_complete(group):
                log(f"{group}: all 100 batches already complete; skipping")
                continue
            update_progress(group=group, batch=args.batch_start, current_group=group,
                            current_batch=args.batch_start, status="running",
                            stage=GROUP_STAGE[group])
            if group in ("A_probe", "B_trufor", "C_pim"):
                stop_vllm_server_if_running()
                issues = check_environment(need_gpu=True, min_free_gpu_gb=15.0)
                if issues:
                    return pause("; ".join(issues), group=group)
                letter = {"A_probe": "A", "B_trufor": "B", "C_pim": "C"}[group]
                log(f"{group}: launch persistent expert worker {args.batch_start}..{args.batch_end}")
                rc = run_expert_stage(group, letter, args)
                log(f"{group}: expert worker rc={rc}; done_batches={group_done_count(group)}")
                if not group_complete(group):
                    return pause(f"{group}: persistent expert worker exited rc={rc} with "
                                 f"{group_done_count(group)}/100 complete", group=group)
            elif group == "F_fast":
                stop_vllm_server_if_running()
                for batch in range(args.batch_start, args.batch_end + 1):
                    if batch_done(group, batch):
                        continue
                    issues = check_environment(need_gpu=True, min_free_gpu_gb=35.0)
                    if issues:
                        return pause("; ".join(issues), group=group, batch=batch)
                    update_progress(group=group, batch=batch, current_group=group,
                                    current_batch=batch, status="running", stage="14.200.6")
                    rc = run_cmd_logged(
                        [sys.executable, str(ROOT / "scripts/run_benchmark2000_fast.py"),
                         "--batches", str(batch)], f"fast_stage.log")
                    if not batch_done(group, batch):
                        return pause(f"{group} batch{batch:03d}: wrapper rc={rc} did not produce "
                                     f"complete batch_done", group=group, batch=batch)
                    log(f"{group} batch{batch:03d} complete")
                    if batch % args.checkpoint_every == 0:
                        checkpoint_snapshot(group, batch)
                        if not args.no_commit:
                            git_commit_push(f"chore(plan-14.200.6): {group} checkpoint batch{batch:03d}",
                                            allow_push=not args.no_push)
            else:
                # G/D/E deep persistent server
                issues = check_environment(need_gpu=True, min_free_gpu_gb=None)
                if issues:
                    return pause("; ".join(issues), group=group)
                if server_url is None:
                    server_url, server_proc = start_or_reuse_vllm_server()
                for batch in range(args.batch_start, args.batch_end + 1):
                    if batch_done(group, batch):
                        continue
                    issues = check_environment(need_gpu=True, min_free_gpu_gb=None)
                    if issues:
                        return pause("; ".join(issues), group=group, batch=batch)
                    update_progress(group=group, batch=batch, current_group=group,
                                    current_batch=batch, status="running", stage=GROUP_STAGE[group])
                    rc = run_cmd_logged(
                        [sys.executable, str(ROOT / "scripts/run_benchmark2000_deep.py"),
                         "--group", group, "--server-url", server_url,
                         "--batches", str(batch), "--stop-on-incomplete"],
                        f"deep_{group}.log")
                    if not batch_done(group, batch):
                        return pause(f"{group} batch{batch:03d}: deep wrapper rc={rc} did not "
                                     f"produce complete batch_done", group=group, batch=batch)
                    log(f"{group} batch{batch:03d} complete")
                    if batch % args.checkpoint_every == 0:
                        checkpoint_snapshot(group, batch)
                        if not args.no_commit:
                            git_commit_push(f"chore(plan-14.200.{'6' if group=='G_auto_deep' else '7'}): "
                                            f"{group} checkpoint batch{batch:03d}",
                                            allow_push=not args.no_push)
            # group complete
            if not group_complete(group):
                return pause(f"{group}: group incomplete after stage run", group=group)
            sr = stage_report(group)
            log(f"{group}: stage complete; report={sr}")
            update_progress(group=group, batch=args.batch_end, current_group=group,
                            current_batch=args.batch_end, status="running",
                            stage=GROUP_STAGE[group], event="group_complete",
                            extra={"stage_report": sr})
            if not args.no_commit:
                git_commit_push(f"feat(plan-{GROUP_STAGE[group]}): formal 2000 {group} complete + stage report",
                                allow_push=not args.no_push)
        # all requested groups complete
        # late report + workbench if all seven groups complete
        if all(group_complete(g) for g in GROUP_ORDER):
            update_progress(status="running", current_group="all", current_batch=100,
                            stage="14.200.8", event="all_groups_complete_start_final_analysis")
            for script, extra in (("analyze_benchmark2000_formal.py", []),
                                  ("render_benchmark2000_reports.py", []),
                                  ("build_workbench_benchmark2000.py", [])):
                sp = ROOT / "scripts" / script
                if sp.exists():
                    rc = run_cmd_logged([sys.executable, str(sp), *extra], f"final_{script}.log")
                    log(f"final step {script} rc={rc}")
                else:
                    log(f"final step {script} missing; skipped")
            stop_vllm_server_if_running()
            update_progress(status="completed", current_group="all", current_batch=100,
                            stage="14.200.8", event="all_groups_complete")
            if not args.no_commit:
                git_commit_push("feat(plan-14.200.8): all seven groups complete + unified analysis/workbench",
                                allow_push=not args.no_push)
        else:
            update_progress(status="running", event="requested_groups_complete")
        return 0
    except Exception as exc:  # noqa: BLE001
        return pause(f"orchestrator exception: {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    raise SystemExit(main())
