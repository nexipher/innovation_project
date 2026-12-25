#!/usr/bin/env python3
"""§14.199.7 resume Stage 4 (from validated batch01) → Stage 5 with commits/push."""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
sys.path.insert(0, str(FIX / "scripts"))
from auto_pipeline_eval260_14199_7 import (  # noqa: E402
    EXP, PIPELINE_STATUS, jload, jwrite, log_entry, commit_stage, ts,
)


def main():
    st = jload(PIPELINE_STATUS, {}) or {}
    st.setdefault("schema", "eval260_auto_pipeline_14199_7/1")
    st["resumed_at"] = ts()
    for stage, group in ((4, "B0B2"), (5, "B2")):
        st["status"] = f"running_stage{stage}"
        jwrite(PIPELINE_STATUS, st)
        out_path = EXP / f"stage{stage}_driver.out"
        with out_path.open("a", encoding="utf-8") as fh:
            fh.write(f"\n[{ts()}] resume pipeline starting stage{stage}\n")
            fh.flush()
            rc = subprocess.call(
                [sys.executable, str(FIX / "scripts/run_eval260_vs_14199_7.py"),
                 "--stage", str(stage)],
                cwd=str(FIX), stdout=fh, stderr=subprocess.STDOUT)
        cur = jload(EXP / f"stage{stage}/stage_status.json", {}) or {}
        st.setdefault("stages", {})[str(stage)] = {
            "status": cur.get("status"), "rc": rc,
            "updated_at": cur.get("updated_at")}
        if rc != 0 or cur.get("status") != "completed":
            st["status"] = f"needs_attention_stage{stage}"
            st["detail"] = (f"stage{stage} rc={rc} status={cur.get('status')} "
                            f"detail={cur.get('detail')}")
            st["updated_at"] = ts()
            jwrite(PIPELINE_STATUS, st)
            print(f"[{ts()}] {st['detail']}", flush=True)
            return 2
        log_entry(stage, cur)
        if stage == 4:
            st["status"] = "running_stage5"
            jwrite(PIPELINE_STATUS, st)
        else:
            st["status"] = "completed"
            st["finished_at"] = ts()
            st["updated_at"] = ts()
            jwrite(PIPELINE_STATUS, st)
        if not commit_stage(stage, group):
            st["status"] = "failed"
            st["detail"] = f"stage{stage} commit/push failed"
            st["updated_at"] = ts()
            jwrite(PIPELINE_STATUS, st)
            print(f"[{ts()}] {st['detail']}", flush=True)
            return 2
        print(f"[{ts()}] Stage{stage} committed and pushed", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
