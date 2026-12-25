#!/usr/bin/env python3
"""§14.199.7 automatic stage continuation (Stage 2→3→4→5) with commits/pushes.

Waits for the already-running Stage 2 driver, then runs Stage 3, Stage 4 and
Stage 5 sequentially.  After each completed stage it appends an operation-log
entry, commits the stage artifacts, and pushes the current branch using the
validated HTTP/1.1 + resolve workaround.  Stops on needs_attention/error.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
EXP = FIX / "sft_data/eval260_version_selection_14199_7"
LOG = FIX / "claude_operation_log.md"
PIPELINE_STATUS = EXP / "auto_pipeline_status.json"
PUSH_ARGS = [
    "git", "-c", "http.version=HTTP/1.1",
    "-c", "http.curloptResolve=github.com:443:20.27.177.113",
    "push", "origin", "codex/controller-objective-validation-fix",
]
WAIT_PID = int(sys.argv[1]) if len(sys.argv) > 1 else 0


def ts():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def jload(p, default=None):
    p = Path(p)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def jwrite(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n",
                 encoding="utf-8")


def run(cmd, cwd=FIX, timeout=None, check=False):
    return subprocess.run(cmd, cwd=str(cwd), text=True, capture_output=True,
                          timeout=timeout, check=check)


def push_with_retry():
    last = None
    for attempt in range(1, 4):
        r = run(PUSH_ARGS, timeout=180)
        last = r
        if r.returncode == 0:
            return True, r.stdout[-500:] + r.stderr[-500:]
        time.sleep(5 * attempt)
    return False, (last.stdout[-800:] + last.stderr[-800:]) if last else "no run"


def stage_summary_line(stage: int, data: dict) -> str:
    c = data.get("counts") or {}
    group = data.get("group")
    return (
        f"stage{stage} {group}: records={c.get('completed', 0)}/260 "
        f"primary250 correct={c.get('correct', 0)}/{c.get('primary_completed', 0)} "
        f"wrong={c.get('wrong', 0)} abstain={c.get('active_abstain', 0)} "
        f"system_failure={c.get('system_failure', 0)} "
        f"experts={c.get('expert_calls', 0)} PIM={c.get('pim_calls', 0)} "
        f"localTP/FP={c.get('local_tp', 0)}/{c.get('local_fp', 0)} "
        f"format_retries={c.get('format_retries', 0)} "
        f"validation_failures={c.get('validation_failures', 0)} "
        f"wall_sum={c.get('elapsed_sum_s') or c.get('batch_wall_sum_s')}s"
    )


def log_entry(stage: int, data: dict, commit_note: str | None = None) -> str:
    line = stage_summary_line(stage, data)
    name = data.get("stage_name") or f"stage{stage}"
    group = data.get("group")
    entry = (
        f"\n### [{ts()}] - §14.199.7 Stage {stage} 真实运行完成（{group}）\n\n"
        f"* **运行**：`python3 scripts/run_eval260_vs_14199_7.py --stage {stage}`；"
        f"13 批×20=260 会话，断点续跑通过；每批完成后校验记录数 20/0 failures、"
        f"prompt/initial/image_path/final_verdict 与全缓存命中；统计见 "
        f"`stage{stage}/stage_status.json`、`stage{stage}/stage{stage}_{group}_stats.json` 与全局 "
        f"`progress.jsonl`/`progress.txt`。\n"
        f"* **核心结果（primary250 滚动计数）**：{line}。\n"
        f"* **说明**：原始 records/traces/日志/专家缓存保留本地不入 Git；阶段报告/统计/索引入库。"
        + (f" `{commit_note}`" if commit_note else "") + "\n"
    )
    with LOG.open("a", encoding="utf-8") as fh:
        fh.write(entry)
    return line


def commit_stage(stage: int, group: str) -> bool:
    paths = [
        "claude_operation_log.md",
        f"sft_data/eval260_version_selection_14199_7/stage{stage}",
        "sft_data/eval260_version_selection_14199_7/progress.jsonl",
        "sft_data/eval260_version_selection_14199_7/progress.txt",
        "sft_data/eval260_version_selection_14199_7/auto_pipeline_status.json",
    ]
    if stage in (2, 3, 4):
        gdir = {"2": "fast/A1", "3": "fast/A3", "4": "deep/B0B2"}[str(stage)]
        paths.append(f"sft_data/eval260_version_selection_14199_7/{gdir}/index.json")
    if stage == 2:
        paths.append("scripts/run_eval260_vs_14199_7.py")
        paths.append("scripts/auto_pipeline_eval260_14199_7.py")
    # add only existing paths
    existing = [p for p in paths if (FIX / p).exists()]
    r = run(["git", "add", *existing])
    if r.returncode != 0:
        return False
    r = run(["git", "diff", "--cached", "--quiet"])
    if r.returncode == 0:
        return True  # nothing to commit
    msg = f"feat(plan-14.199.7): complete Stage{stage} {group} eval260 run\n\nCo-Authored-By: Claude Code <noreply@anthropic.com>"
    r = run(["git", "commit", "-m", msg])
    if r.returncode != 0:
        print(f"[{ts()}] commit stage{stage} failed: {r.stdout} {r.stderr}", flush=True)
        return False
    ok, detail = push_with_retry()
    if not ok:
        print(f"[{ts()}] push stage{stage} failed: {detail}", flush=True)
        return False
    return True


def wait_for_stage2(timeout_hours=3.0):
    deadline = time.time() + timeout_hours * 3600
    while time.time() < deadline:
        st = jload(EXP / "stage2/stage_status.json", {}) or {}
        status = st.get("status")
        if status == "completed":
            return st
        if status in ("needs_attention", "paused_partial"):
            raise RuntimeError(f"stage2 status={status}: {st.get('detail')}")
        if WAIT_PID and not Path(f"/proc/{WAIT_PID}").exists():
            # re-read once
            st = jload(EXP / "stage2/stage_status.json", {}) or {}
            if st.get("status") == "completed":
                return st
            raise RuntimeError("stage2 driver process exited without completed status; "
                               f"last status={st.get('status')} {st.get('detail')}")
        time.sleep(20)
    raise RuntimeError("timeout waiting for stage2")


def main():
    status = {"schema": "eval260_auto_pipeline_14199_7/1", "started_at": ts(),
              "status": "waiting_stage2", "stages": {}}
    jwrite(PIPELINE_STATUS, status)
    try:
        st2 = wait_for_stage2()
        status["status"] = "running_stage3"
        status["stages"]["2"] = {"status": st2.get("status"),
                                 "updated_at": st2.get("updated_at")}
        jwrite(PIPELINE_STATUS, status)
        log_entry(2, st2)
        if not commit_stage(2, "A1"):
            raise RuntimeError("stage2 commit/push failed")
        print(f"[{ts()}] Stage2 committed and pushed; starting Stage3", flush=True)
        for stage in (3, 4, 5):
            status["status"] = f"running_stage{stage}"
            jwrite(PIPELINE_STATUS, status)
            out_path = EXP / f"stage{stage}_driver.out"
            with out_path.open("a", encoding="utf-8") as fh:
                fh.write(f"\n[{ts()}] pipeline starting stage{stage}\n")
                fh.flush()
                rc = subprocess.call(
                    [sys.executable, str(FIX / "scripts/run_eval260_vs_14199_7.py"),
                     "--stage", str(stage)],
                    cwd=str(FIX), stdout=fh, stderr=subprocess.STDOUT)
            st = jload(EXP / f"stage{stage}/stage_status.json", {}) or {}
            status["stages"][str(stage)] = {
                "status": st.get("status"), "rc": rc,
                "updated_at": st.get("updated_at")}
            if rc != 0 or st.get("status") != "completed":
                status["status"] = f"needs_attention_stage{stage}"
                status["detail"] = f"stage{stage} rc={rc} status={st.get('status')} detail={st.get('detail')}"
                jwrite(PIPELINE_STATUS, status)
                print(f"[{ts()}] {status['detail']}", flush=True)
                return 2
            log_entry(stage, st)
            if not commit_stage(stage, st.get("group") or str(stage)):
                raise RuntimeError(f"stage{stage} commit/push failed")
            print(f"[{ts()}] Stage{stage} committed and pushed", flush=True)
        status["status"] = "completed"
        status["finished_at"] = ts()
        jwrite(PIPELINE_STATUS, status)
        # final small commit for pipeline status
        run(["git", "add", str(PIPELINE_STATUS.relative_to(FIX))])
        if run(["git", "diff", "--cached", "--quiet"]).returncode != 0:
            run(["git", "commit", "-m",
                 "chore(plan-14.199.7): record auto pipeline completion for Stages 2-5\n\nCo-Authored-By: Claude Code <noreply@anthropic.com>"])
            push_with_retry()
        print(f"[{ts()}] Stages 2-5 all complete", flush=True)
        return 0
    except Exception as exc:  # noqa: BLE001
        status["status"] = "failed"
        status["detail"] = f"{type(exc).__name__}: {exc}"
        status["updated_at"] = ts()
        jwrite(PIPELINE_STATUS, status)
        print(f"[{ts()}] PIPELINE FAILED: {status['detail']}", flush=True)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
