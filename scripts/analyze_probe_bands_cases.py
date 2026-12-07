#!/usr/bin/env python3
"""Extract the §14.99 evidence-reading cases for plan.md review.

Selects the focus cases named in the request (Wukong, EditBench 016,
AutoSplice 44747/41587, high-PROBE authentic false positives) plus the
borderline/local cases that changed between the §14.97 baseline and the
PROBE-five-band rerun, and writes a human-readable case table together with
the exact model reasoning and final reports.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

FOCUS = [
    "genimage__Wukong__425_wukong_image188__q95",
    "eb_gen_016_letter_style_real__original",
    "eb_gen_016_letter_style_real__edited",
    "autosplice__44747__authentic",
    "autosplice__44747__edited",
    "autosplice__41587__authentic",
    "autosplice__41587__edited",
    "autosplice__67476__authentic",
    "autosplice__67476__edited",
    "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95",
    "mnw__Real__DIV2K_valid_HR__0857__q95",
    "autosplice__51724__authentic",
    "eb_gen_045_letter_style_outdoor__original",
    "eb_gen_045_letter_style_outdoor__edited",
    "eb_gen_024_cat__original",
    "eb_gen_024_cat__edited",
    "eb_gen_026_bird__original",
    "eb_gen_026_bird__edited",
    "eb_gen_081_ostrich__original",
    "eb_gen_081_ostrich__edited",
    "eb_gen_110_gecko__original",
    "eb_gen_110_gecko__edited",
]


def load_records(run: Path) -> dict[str, dict]:
    out = {}
    for batch in (1, 2):
        path = run / f"batch{batch}" / "records.json"
        if not path.exists():
            raise SystemExit(f"missing {path}")
        out.update({item["sample_id"]: item for item in json.loads(
            path.read_text(encoding="utf-8"))})
    return out


def load_samples(run: Path) -> dict[str, dict]:
    out = {}
    for batch in (1, 2):
        path = run / f"manifests/batch{batch}.json"
        for sample in json.loads(path.read_text(encoding="utf-8"))["samples"]:
            out[sample["sample_id"]] = sample
    return out


def transcript(trace: dict) -> list[dict]:
    turns = []
    for index, turn in enumerate(trace.get("conversations") or []):
        if turn.get("from") != "gpt":
            continue
        text = turn.get("value") or ""
        reasoning = ""
        match = re.search(r"<reasoning>(.*?)</reasoning>", text, re.S)
        if match:
            reasoning = match.group(1).strip()
        planning = ""
        match = re.search(r"<planning>(.*?)</planning>", text, re.S)
        if match:
            planning = match.group(1).strip()
        if reasoning or planning:
            turns.append({"turn": index, "planning": planning,
                          "reasoning": reasoning})
    return turns


def evidence_reading(probe, trufor, verdict, local, report, turns) -> list[str]:
    text = report + "\n" + "\n".join(
        turn["reasoning"] for turn in turns)
    tags = []
    if probe is not None and probe >= 0.8 and verdict != "Fake":
        tags.append("high_probe_not_fake")
    if probe is not None and probe < 0.4:
        patterns = ("低分支持", "支持整体真实", "支持总体真实",
                    "支持图像整体为真实", "低分已足够支持整体真实",
                    "低分支持整图真实", "支持真实拍摄")
        if any(pattern in text for pattern in patterns):
            tags.append("low_probe_real_claim")
    if probe is not None and 0.4 <= probe < 0.6 and verdict == "Fake":
        tags.append("borderline_probe_fake")
    if trufor is not None and trufor >= 0.7 and local != "Tampered":
        tags.append("high_trufor_dismissed")
    if trufor is not None and trufor < 0.6 and local == "Tampered":
        tags.append("borderline_trufor_tampered")
    return tags


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--current", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    baseline = args.baseline.resolve()
    current = args.current.resolve()
    base_records = load_records(baseline)
    cur_records = load_records(current)
    samples = load_samples(current)

    cases = []
    for sid in FOCUS:
        sample = samples[sid]
        b = base_records[sid]
        c = cur_records[sid]
        trace = json.loads((ROOT / c["trace_path"]).read_text(encoding="utf-8"))
        turns = transcript(trace)
        cases.append({
            "sample_id": sid,
            "dataset": sample["dataset"],
            "truth": {
                "whole": sample.get("whole_image_generation"),
                "local": sample.get("local_manipulation"),
            },
            "baseline": {
                "verdict": b.get("verdict"),
                "local": b.get("local_manipulation"),
                "probe": b.get("probe_score"),
                "trufor": b.get("trufor_score"),
                "calls": b.get("expert_calls"),
                "report": b.get("report"),
                "trace": b.get("trace_path"),
            },
            "current": {
                "verdict": c.get("verdict"),
                "local": c.get("local_manipulation"),
                "probe": c.get("probe_score"),
                "trufor": c.get("trufor_score"),
                "calls": c.get("expert_calls"),
                "elapsed_s": c.get("elapsed_s"),
                "report": c.get("report"),
                "trace": c.get("trace_path"),
                "executed_order": c.get("executed_order"),
                "halting_reason": c.get("halting_reason"),
                "tags": evidence_reading(
                    c.get("probe_score"), c.get("trufor_score"),
                    c.get("verdict"), c.get("local_manipulation"),
                    c.get("report") or "", turns),
            },
            "reasoning": turns,
        })

    lines = ["# §14.99 PROBE five-band rerun — case extracts", ""]
    lines.append(f"Baseline: `{baseline}`")
    lines.append("")
    lines.append(f"Current: `{current}`")
    lines.append("")
    for case in cases:
        cur = case["current"]
        base = case["baseline"]
        lines.append(f"## {case['sample_id']}")
        lines.append("")
        lines.append(
            f"- truth: whole={case['truth']['whole']}, "
            f"local={case['truth']['local']}")
        lines.append(
            f"- baseline: {base['verdict']}/{base['local']} "
            f"(PROBE {base['probe']}, TruFor {base['trufor']}, "
            f"{base['calls']} calls)")
        lines.append(
            f"- current: {cur['verdict']}/{cur['local']} "
            f"(PROBE {cur['probe']}, TruFor {cur['trufor']}, "
            f"{cur['calls']} calls, {cur['elapsed_s']} s, "
            f"{cur['halting_reason']})")
        if cur["tags"]:
            lines.append(f"- tags: {', '.join(cur['tags'])}")
        lines.append(f"- executed: {cur['executed_order']}")
        lines.append("")
        lines.append("**Baseline report**")
        lines.append("")
        lines.append(f"> {base['report']}")
        lines.append("")
        lines.append("**Current report**")
        lines.append("")
        lines.append(f"> {cur['report']}")
        lines.append("")
        lines.append("**Current reasoning turns**")
        lines.append("")
        for turn in case["reasoning"]:
            body = turn["reasoning"] or turn["planning"]
            lines.append(f"- turn {turn['turn']}: {body}")
            lines.append("")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    (args.out.with_suffix(".json")).write_text(
        json.dumps(cases, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(f"wrote {args.out} and {args.out.with_suffix('.json')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
