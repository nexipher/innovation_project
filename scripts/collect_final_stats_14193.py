#!/usr/bin/env python3
"""Collect §14.192/§14.193 paired stats into one JSON for final report."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
EXP = ROOT / "sft_data/deep_a1_validation_fix_14191_20261224"


def _j(path: Path, default=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def main() -> int:
    out = {"schema": "final_stats_14192_14193/1"}
    v60 = EXP / "view60/analysis_view60"
    main60 = _j(v60 / "full60_summary.json")
    main16 = _j(v60 / "full16_summary.json")
    main44 = _j(v60 / "fullremaining44_summary.json")
    if main60:
        out["images60"] = {
            "main_A0": {
                "quality": main60["arms"]["A0"]["quality"],
                "candidate_adoption": main60["arms"]["A0"]["candidate_adoption"],
                "active_investigation": main60["arms"]["A0"]["active_investigation"],
                "cost": main60["arms"]["A0"]["cost"],
            },
            "A1_Fix": {
                "quality": main60["arms"]["A1"]["quality"],
                "candidate_adoption": main60["arms"]["A1"]["candidate_adoption"],
                "active_investigation": main60["arms"]["A1"]["active_investigation"],
                "cost": main60["arms"]["A1"]["cost"],
            },
            "context": main60.get("context"),
            "localization": main60.get("localization"),
            "paired_changes": main60.get("paired_changes"),
            "subset16": {
                "main_A0": main16["arms"]["A0"] if main16 else None,
                "A1_Fix": main16["arms"]["A1"] if main16 else None,
            } if main16 else None,
            "subset_remaining44": {
                "main_A0": main44["arms"]["A0"] if main44 else None,
                "A1_Fix": main44["arms"]["A1"] if main44 else None,
            } if main44 else None,
        }
        out["compare_a1_original_vs_fix_16"] = _j(
            EXP / "analysis_60/summary.json", {}).get("compare_16")
        out["a1fix60_dual_subset"] = _j(
            EXP / "analysis_60/summary.json", {}).get("subsets")
    s80 = _j(EXP / "cross_domain80/analysis/summary.json")
    if s80:
        out["images80"] = s80
    (EXP / "final_stats_14192_14193.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote", EXP / "final_stats_14192_14193.json",
          "has60", bool(main60), "has80", bool(s80))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
