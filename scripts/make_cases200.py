#!/usr/bin/env python3
"""Write a representative-case report from the 200-image per-image table."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ARMS = ("fast", "auto_deep", "fixed_deep")
LABELS = {"fast": "自主快判", "auto_deep": "自主深判", "fixed_deep": "固定三专家深判"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--per-image", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rows = json.loads(args.per_image.read_text(encoding="utf-8"))
    lines = ["# 200 图代表性案例", ""]

    lines += ["## AutoSplice 编辑图", "",
              "| sample | truth | 快判 | 自主深判（局部） | 固定深判（局部） |",
              "|---|---|---|---|---|"]
    for row in rows:
        if row["dataset"] != "AutoSplice" or row["truth_local"] != "Tampered":
            continue
        lines.append(
            f"| `{row['sample_id']}` | Fake/Tampered | "
            f"{row.get('fast_verdict')} | {row.get('auto_deep_verdict')}"
            f"（{row.get('auto_deep_local')}） | "
            f"{row.get('fixed_deep_verdict')}"
            f"（{row.get('fixed_deep_local')}） |")
    lines += [""]

    for arm in ARMS:
        lines += [f"## {LABELS[arm]}：总体错误与弃权", "",
                  "| sample | dataset | truth | verdict | local | calls | report |",
                  "|---|---|---|---|---|---|---|"]
        for row in rows:
            verdict = row.get(f"{arm}_verdict")
            if verdict == row["truth"]:
                continue
            report = (row.get(f"{arm}_report") or "").replace("|", "\\|")
            lines.append(
                f"| `{row['sample_id']}` | {row['dataset']} | {row['truth']} | "
                f"{verdict} | {row.get(f'{arm}_local') or '—'} | "
                f"{row.get(f'{arm}_calls')} | {report} |")
        lines += [""]

    lines += ["## 真图误报（三组）", "",
              "| sample | 快判 | 自主深判 | 固定深判 |",
              "|---|---|---|---|"]
    for row in rows:
        if row["truth"] != "Real":
            continue
        values = [row.get(f"{arm}_verdict") for arm in ARMS]
        if "Fake" in values:
            lines.append(f"| `{row['sample_id']}` | " + " | ".join(
                str(value) for value in values) + " |")
    lines += ["", "## 编辑图局部漏检（深判）", "",
              "| sample | dataset | 自主深判 | 固定深判 |",
              "|---|---|---|---|"]
    for row in rows:
        if row["truth_local"] != "Tampered":
            continue
        if (row.get("auto_deep_local") == "Tampered"
                and row.get("fixed_deep_local") == "Tampered"):
            continue
        lines.append(
            f"| `{row['sample_id']}` | {row['dataset']} | "
            f"{row.get('auto_deep_local')} | {row.get('fixed_deep_local')} |")
    args.out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
