#!/usr/bin/env python3
"""Compare §14.122 and §14.123 four-image offline evidence replays.

Reads the committed §14.122 results and the two §14.123 diagnostic runs
(v1 1024-token prompt, v2 1536-token corrected prompt), writes a compact
summary JSON, extracts the actual prompts/raw outputs, and prints Markdown
tables.  Truth/masks are evaluation-only; they never enter the prompts.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "sft_data/evidence_review60_20261210"
OLD = BASE / "rep14_122_evidence_replay_20261212"
NEW = BASE / "rep14_123_evidence_replay_20261212"
RUNS = {
    "122": OLD / "results.json",
    "123_v1_1024": NEW / "runs/v1_1024/results.json",
    "123_v2_1536": NEW / "runs/v2_1536/results.json",
    "123_v3_1536": NEW / "runs/v3_1536/results.json",
    "123_v4_1536": NEW / "runs/v4_1536/results.json",
}
SAMPLES = [
    "columbia__canonxt_kodakdcs330_sub_11__edited",
    "columbia__canong3_kodakdcs330_sub_04__edited",
    "eb_gen_026_bird__original",
    "autosplice__67476__edited",
]
GROUPS = ("A", "B")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def index(rows):
    return {(row["sample_id"], row["group"]): row for row in rows}


def compact(row):
    if row is None:
        return None
    verdict = row.get("final") or {}
    pim = row.get("pim_review") or verdict.get("pim_review")
    return {
        "round1_local": row.get("round1_local"),
        "final_local": row.get("final_local"),
        "final_verdict": row.get("final_verdict"),
        "final_iou": row.get("final_iou"),
        "local_changed": row.get("local_changed"),
        "local_revision_reason": row.get("local_revision_reason"),
        "probe_effect": row.get("probe_effect"),
        "pim_review": pim,
        "spatial_analysis": verdict.get("spatial_analysis"),
        "hotspot_object_alignment": verdict.get("hotspot_object_alignment"),
        "expert_evidence_adoption": verdict.get("expert_evidence_adoption"),
        "counter_evidence": verdict.get("counter_evidence"),
        "suspicious_regions": verdict.get("suspicious_regions"),
        "certainty": verdict.get("certainty"),
        "raw_round2_parse_ok": bool(verdict),
    }


def main():
    data = {name: index(load(path)) for name, path in RUNS.items()}
    out_dir = NEW / "analysis"
    prompt_dir = out_dir / "prompts"
    case_dir = out_dir / "cases"
    raw_dir = out_dir / "raw_outputs"
    for directory in (out_dir, prompt_dir, case_dir, raw_dir):
        directory.mkdir(parents=True, exist_ok=True)

    source = (ROOT / "scripts/run_replay_14122.py").read_text(encoding="utf-8")
    match = re.search(r'REPLAY_SYSTEM = """(.*?)"""', source, re.S)
    system_prompt = match.group(1) if match else ""
    (prompt_dir / "system.txt").write_text(system_prompt, encoding="utf-8")

    summary = {
        "schema": "evidence_replay_compare/1",
        "runs": {name: str(path.relative_to(ROOT)) for name, path in RUNS.items()},
        "samples": [],
        "system_prompt_sha256_16": __import__("hashlib").sha256(
            system_prompt.encode("utf-8")).hexdigest()[:16],
        "system_prompt_chars": len(system_prompt),
        "truth_used_in_prompt": False,
    }
    lines = []
    for sample in SAMPLES:
        entry = {"sample_id": sample, "groups": {}}
        for group in GROUPS:
            old = data["122"].get((sample, group))
            v1 = data["123_v1_1024"].get((sample, group))
            v2 = data["123_v2_1536"].get((sample, group))
            v3 = data["123_v3_1536"].get((sample, group))
            v4 = data["123_v4_1536"].get((sample, group))
            entry["truth"] = (v4 or v3 or v2 or old or {}).get("truth")
            entry["truth_local"] = (v4 or v3 or v2 or old or {}).get("truth_local")
            entry["candidate_bbox"] = (v4 or v3 or v2 or old or {}).get("candidate_bbox")
            entry["groups"][group] = {
                "122": compact(old),
                "123_v1_1024": compact(v1),
                "123_v2_1536": compact(v2),
                "123_v3_1536": compact(v3),
                "123_v4_1536": compact(v4),
            }
            if v4:
                key = f"{sample}__{group}"
                (prompt_dir / f"{key}__round1.txt").write_text(
                    v4.get("prompt_round1", ""), encoding="utf-8")
                (prompt_dir / f"{key}__round2.txt").write_text(
                    v4.get("prompt_round2", ""), encoding="utf-8")
                (raw_dir / f"{key}__round1.txt").write_text(
                    v4.get("round1", ""), encoding="utf-8")
                (raw_dir / f"{key}__round2.txt").write_text(
                    v4.get("round2", ""), encoding="utf-8")
                final = v4.get("final") or {}
                pim = v4.get("pim_review") or final.get("pim_review")
                (case_dir / f"{key}.md").write_text(
                    f"# {sample} — {group}\n\n"
                    f"- truth (offline): {v4.get('truth')}/{v4.get('truth_local')}\n"
                    f"- candidate bbox: {v4.get('candidate_bbox')}\n"
                    f"- round1 local: {v4.get('round1_local')}\n"
                    f"- final: {v4.get('final_verdict')}/{v4.get('final_local')} "
                    f"IoU={v4.get('final_iou')}\n"
                    f"- local changed: {v4.get('local_changed')}; "
                    f"revision: {v4.get('local_revision_reason')}\n"
                    f"- probe effect: {v4.get('probe_effect')}\n"
                    f"- PIM intent: {json.dumps(pim, ensure_ascii=False)}\n"
                    f"- spatial: {json.dumps(final.get('spatial_analysis'), ensure_ascii=False)}\n"
                    f"- alignment: {final.get('hotspot_object_alignment')}\n"
                    f"- adoption: {final.get('expert_evidence_adoption')}\n"
                    f"- counter: {final.get('counter_evidence')}\n\n"
                    f"## Round 1\n\n{v4.get('round1', '')}\n\n"
                    f"## Round 2\n\n{v4.get('round2', '')}\n",
                    encoding="utf-8")
        summary["samples"].append(entry)
        lines.append(f"\n### `{sample}`\n")
        lines.append("| run | group | r1 local | final local | overall | IoU | changed | PIM needed | PIM bbox |")
        lines.append("|---|---|---|---|---|---:|---|---|---|")
        for run_name in ("122", "123_v1_1024", "123_v2_1536", "123_v3_1536", "123_v4_1536"):
            for group in GROUPS:
                row = data[run_name].get((sample, group))
                if not row:
                    continue
                pim = row.get("pim_review") or (row.get("final") or {}).get("pim_review") or {}
                iou = row.get("final_iou")
                lines.append(
                    f"| {run_name} | {group} | {row.get('round1_local')} | "
                    f"{row.get('final_local')} | {row.get('final_verdict')} | "
                    f"{'' if iou is None else iou} | {row.get('local_changed')} | "
                    f"{pim.get('needed')} | {pim.get('bbox')} |")
    (out_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    (out_dir / "tables.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print("wrote", out_dir / "summary.json")
    print("wrote", out_dir / "tables.md")


if __name__ == "__main__":
    main()
