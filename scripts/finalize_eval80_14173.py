#!/usr/bin/env python3
"""§14.173 post-run pipeline: base analysis, CAT-Net pixel analysis, 80 merge,
report, workbench, and standard-data packages."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STD_EXP = ROOT / "sft_data/eval30_standardized_14173_20261222"
STD_DATA = ROOT / "dataset/eval30_standardized"


def run(cmd):
    print("$", " ".join(str(x) for x in cmd), flush=True)
    rc = subprocess.call([str(x) for x in cmd], cwd=str(ROOT))
    if rc != 0:
        raise SystemExit(f"command failed rc={rc}: {cmd}")


def main() -> int:
    base_out = STD_EXP / "analysis_base"
    cat_out = STD_EXP / "analysis_catnet"
    run([sys.executable, ROOT / "scripts/analyze_pilot50_14171.py",
         "--exp-dir", STD_EXP,
         "--truth-path", STD_EXP / "manifests/truth_30.json",
         "--inputs-path", STD_EXP / "manifests/inputs_anon.json",
         "--image-root", STD_DATA,
         "--image-rel-root", "dataset/eval30_standardized",
         "--out", base_out,
         "--schema", "eval30_base_analysis_14173/1"])
    run([sys.executable, ROOT / "scripts/analyze_catnet_pilot50_14172.py",
         "--base-exp", STD_EXP,
         "--cat-exp", STD_EXP,
         "--base-analysis-dir", base_out,
         "--truth-path", STD_EXP / "manifests/truth_30.json",
         "--image-root", STD_DATA,
         "--out", cat_out])
    run([sys.executable, ROOT / "scripts/analyze_eval80_14173.py",
         "--out", STD_EXP / "analysis80"])
    run([sys.executable, ROOT / "scripts/render_eval80_report_14173.py"])
    run([sys.executable, ROOT / "scripts/build_eval80_workbench_14173.py"])
    run([sys.executable, ROOT / "scripts/package_eval80_14173.py"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
