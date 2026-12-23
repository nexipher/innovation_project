#!/usr/bin/env python3
"""§14.177 compare the 6-sample A3 scope-fix run against §14.176 A2."""
from __future__ import annotations

import csv
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "sft_data/spatial_evidence_coverage_14175_20261223/real_compare"
A2 = BASE / "A2_deep_vllm_d"
A3 = BASE / "A3_scope_14177"
OUT = BASE / "analysis_14177"
MANIFEST = BASE / "manifests/samples_6_14177.json"


def _load_records(out_dir: Path):
    rows = json.loads((out_dir / "records.json").read_text(encoding="utf-8"))
    return {str(r["sample_id"]): r for r in rows}


def _load_trace(out_dir: Path, sid: str):
    paths = sorted((out_dir / "traces").glob(f"*{sid}*.json"))
    if not paths:
        return {}
    return json.loads(paths[-1].read_text(encoding="utf-8"))


def _hints(trace):
    md = (trace or {}).get("metadata") or {}
    return [str(item.get("note") or "") for item in
            (md.get("deep_local_evidence_hints") or [])
            if isinstance(item, dict)]


def _model_calls(trace):
    return (((trace or {}).get("metadata") or {}).get("model_calls") or [])


def _call_prompts(trace):
    return [str(c.get("prompt_text") or "") for c in _model_calls(trace)
            if isinstance(c, dict) and c.get("prompt_text")]


def _last_input_tokens(trace):
    vals = []
    for call in _model_calls(trace):
        stats = call.get("input_stats") or {}
        if isinstance(stats.get("input_tokens"), (int, float)):
            vals.append(int(stats["input_tokens"]))
    return vals[-1] if vals else None


def _evidence_json(trace):
    out = []
    for turn in (trace or {}).get("conversations") or []:
        value = str(turn.get("value") or "")
        if value.startswith('{"evidence_id"'):
            out.append(value)
    return out


def _relation_summary(trace):
    rels = []
    candidates = []
    for token in (trace or {}).get("evidence_chain") or []:
        if not isinstance(token, dict):
            continue
        if isinstance(token.get("candidate_spatial_relations"), list):
            rels.extend(token["candidate_spatial_relations"])
        if isinstance(token.get("candidate_regions"), list):
            candidates.extend(token["candidate_regions"])
    return {
        "relation_count": len(rels),
        "relation_types": sorted({
            str(r.get("spatial_relation")) for r in rels
            if isinstance(r, dict)}),
        "relation_digest": hashlib.sha256(
            json.dumps(rels, ensure_ascii=False, sort_keys=True).encode()
        ).hexdigest(),
        "candidate_digest": hashlib.sha256(
            json.dumps(candidates, ensure_ascii=False,
                       sort_keys=True).encode()).hexdigest(),
    }


def _synthesis_prompt(trace):
    calls = ((trace or {}).get("metadata") or {}
             ).get("independent_synthesis_calls") or []
    if not calls:
        return ""
    return str(calls[0].get("prompt_text") or "")


def _report_text(record):
    return "\n".join([
        str(record.get("verdict") or ""),
        str(record.get("local_manipulation") or ""),
        str(record.get("reasoning") or ""),
        str(record.get("report") or ""),
        str(record.get("synthesis_output_text") or ""),
    ])


def _prompt_summary(prompts):
    return {
        "prompt_count": len(prompts),
        "prompt_digest": hashlib.sha256(
            "\n<<<>>>\n".join(prompts).encode()).hexdigest(),
        "prompt_chars": sum(len(p) for p in prompts),
    }


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    selected = [s["sample_id"] for s in json.loads(
        MANIFEST.read_text(encoding="utf-8"))["samples"]]
    r2 = _load_records(A2)
    r3 = _load_records(A3)
    rows = []
    detail = {}
    prompt_dir = OUT / "prompts"
    prompt_dir.mkdir(exist_ok=True)
    for sid in selected:
        a = r2.get(sid) or {}
        b = r3.get(sid) or {}
        t2 = _load_trace(A2, sid)
        t3 = _load_trace(A3, sid)
        p2 = _call_prompts(t2)
        p3 = _call_prompts(t3)
        hints2, hints3 = _hints(t2), _hints(t3)
        ev2, ev3 = _evidence_json(t2), _evidence_json(t3)
        rsum2, rsum3 = _relation_summary(t2), _relation_summary(t3)
        s2, s3 = _synthesis_prompt(t2), _synthesis_prompt(t3)
        row = {
            "sample_id": sid,
            "A2_called_tools": "|".join(a.get("executed_order") or []),
            "A3_called_tools": "|".join(b.get("executed_order") or []),
            "calls_equal": (a.get("executed_order") == b.get("executed_order")),
            "A2_verdict": a.get("verdict"),
            "A3_verdict": b.get("verdict"),
            "A2_local": a.get("local_manipulation"),
            "A3_local": b.get("local_manipulation"),
            "verdict_local_equal": (
                (a.get("verdict"), a.get("local_manipulation")) ==
                (b.get("verdict"), b.get("local_manipulation"))),
            "A2_model_turns": a.get("model_turns"),
            "A3_model_turns": b.get("model_turns"),
            "A2_expert_calls": a.get("expert_calls"),
            "A3_expert_calls": b.get("expert_calls"),
            "A2_input_tokens": a.get("input_tokens"),
            "A3_input_tokens": b.get("input_tokens"),
            "A2_last_turn_input": _last_input_tokens(t2),
            "A3_last_turn_input": _last_input_tokens(t3),
            "A2_generated_tokens": a.get("generated_tokens"),
            "A3_generated_tokens": b.get("generated_tokens"),
            "A2_synthesis_input": a.get("synthesis_input_tokens"),
            "A3_synthesis_input": b.get("synthesis_input_tokens"),
            "A2_synthesis_text_sha": hashlib.sha256(
                str(a.get("synthesis_output_text") or "").encode()).hexdigest(),
            "A3_synthesis_text_sha": hashlib.sha256(
                str(b.get("synthesis_output_text") or "").encode()).hexdigest(),
            "synthesis_text_equal": (
                str(a.get("synthesis_output_text") or "") ==
                str(b.get("synthesis_output_text") or "")),
            "synthesis_prompt_equal": s2 == s3,
            "report_equal": _report_text(a) == _report_text(b),
            "reasoning_equal": str(a.get("reasoning") or "") == str(
                b.get("reasoning") or ""),
            "report_sha_equal": (
                hashlib.sha256(str(a.get("report") or "").encode()).hexdigest()
                == hashlib.sha256(str(b.get("report") or "").encode()).hexdigest()),
            "evidence_json_equal": ev2 == ev3,
            "evidence_json_count_A2": len(ev2),
            "evidence_json_count_A3": len(ev3),
            "hints_equal": hints2 == hints3,
            "prompt_summary_equal": _prompt_summary(p2) == _prompt_summary(p3),
            "prompt_count_A2": len(p2),
            "prompt_count_A3": len(p3),
            "A2_relation_count": rsum2["relation_count"],
            "A3_relation_count": rsum3["relation_count"],
            "relation_types_A2": ",".join(rsum2["relation_types"]),
            "relation_types_A3": ",".join(rsum3["relation_types"]),
            "relation_digest_equal": (
                rsum2["relation_digest"] == rsum3["relation_digest"]),
            "candidate_digest_equal": (
                rsum2["candidate_digest"] == rsum3["candidate_digest"]),
            "evidence_check_A2": a.get("evidence_check_status"),
            "evidence_check_A3": b.get("evidence_check_status"),
            "A2_elapsed_s": a.get("elapsed_s"),
            "A3_elapsed_s": b.get("elapsed_s"),
        }
        rows.append(row)
        sample_dir = prompt_dir / sid
        sample_dir.mkdir(exist_ok=True)
        for arm, rec, trace, prompts, hints in (
                ("A2", a, t2, p2, hints2), ("A3", b, t3, p3, hints3)):
            ev = ev2 if arm == "A2" else ev3
            synth_prompt = s2 if arm == "A2" else s3
            (sample_dir / f"{arm}_deep_notes.txt").write_text(
                "\n\n---\n\n".join(hints), encoding="utf-8")
            (sample_dir / f"{arm}_evidence_tokens.txt").write_text(
                "\n\n---\n\n".join(ev), encoding="utf-8")
            (sample_dir / f"{arm}_synthesis_prompt.txt").write_text(
                synth_prompt, encoding="utf-8")
            (sample_dir / f"{arm}_last_prompt.txt").write_text(
                prompts[-1] if prompts else "", encoding="utf-8")
            (sample_dir / f"{arm}_final_report.md").write_text(
                f"## Report\n{rec.get('report') or ''}\n\n"
                f"## Reasoning\n{rec.get('reasoning') or ''}\n\n"
                f"## Synthesis\n{rec.get('synthesis_output_text') or ''}\n",
                encoding="utf-8")
        detail[sid] = {
            "row": row,
            "A2_hints": hints2,
            "A3_hints": hints3,
            "hint_diff": [
                {"index": i,
                 "old": hints2[i] if i < len(hints2) else None,
                 "new": hints3[i] if i < len(hints3) else None}
                for i in range(max(len(hints2), len(hints3)))
                if (hints2[i] if i < len(hints2) else None) !=
                (hints3[i] if i < len(hints3) else None)
            ],
        }
    fields = list(rows[0].keys())
    with (OUT / "per_image_compare_14177.csv").open(
            "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    summary = {
        "n": len(rows),
        "selected_samples": selected,
        "all_calls_equal": all(r["calls_equal"] for r in rows),
        "all_verdict_local_equal": all(
            r["verdict_local_equal"] for r in rows),
        "all_evidence_json_equal": all(
            r["evidence_json_equal"] for r in rows),
        "all_relation_digest_equal": all(
            r["relation_digest_equal"] for r in rows),
        "all_candidate_digest_equal": all(
            r["candidate_digest_equal"] for r in rows),
        "all_synthesis_prompt_equal": all(
            r["synthesis_prompt_equal"] for r in rows),
        "all_synthesis_text_equal": all(
            r["synthesis_text_equal"] for r in rows),
        "all_report_equal": all(r["report_equal"] for r in rows),
        "all_prompt_summary_equal": all(
            r["prompt_summary_equal"] for r in rows),
        "single_local_784c": {
            "hints_equal": detail[
                "784c2b3d6420bf6a386a"]["row"]["hints_equal"],
            "prompt_summary_equal": detail[
                "784c2b3d6420bf6a386a"]["row"]["prompt_summary_equal"],
            "report_equal": detail[
                "784c2b3d6420bf6a386a"]["row"]["report_equal"],
            "verdict_local_equal": detail[
                "784c2b3d6420bf6a386a"]["row"]["verdict_local_equal"],
        },
        "bb29_checks": {},
        "21781_checks": {},
        "1002_checks": {},
        "41624_checks": {},
        "1dcc_checks": {},
        "rows": rows,
    }
    def _note_text(sid, arm):
        return "\n".join(detail[sid][f"{arm}_hints"])
    b29 = "bb29d2110f918ca9a06d"
    b29a2 = _note_text(b29, "A2")
    b29a3 = _note_text(b29, "A3")
    summary["bb29_checks"] = {
        "A2_has_old_global_disjoint_phrase": (
            "本组跨专家实际掩码无交集" in b29a2),
        "A3_has_old_global_disjoint_phrase": (
            "本组跨专家实际掩码无交集" in b29a3),
        "A3_has_scoped_main_c4": (
            "PIM 主候选 c4" in b29a3 and
            "TruFor 各候选（c1/c2/c3）均无实际掩码交集" in b29a3),
        "A3_has_secondary_partial": (
            "PIM c5 与 TruFor c2 存在部分交叠（partial_overlap）" in b29a3),
        "A3_has_all_disjoint_claim": (
            "本次全部跨专家候选对均为实际掩码无交集" in b29a3),
    }
    s21781 = "d65c4d2827e6735fec67"
    a3_21781 = _note_text(s21781, "A3")
    summary["21781_checks"] = {
        "A3_has_main_c4": "PIM 主候选 c4" in a3_21781,
        "A3_lists_all_three_peers": (
            "TruFor 各候选（c1/c2/c3）" in a3_21781),
        "A3_has_containment": "空间包含关系" in a3_21781,
        "A3_has_all_disjoint_claim": (
            "本次全部跨专家候选对均为实际掩码无交集" in a3_21781),
    }
    s1002 = "1002b0012ba52394e29a"
    a3_1002 = _note_text(s1002, "A3")
    summary["1002_checks"] = {
        "A3_has_all_disjoint": (
            "本次全部跨专家候选对均为实际掩码无交集" in a3_1002),
        "A3_has_main_c4": "PIM 主候选 c4" in a3_1002,
    }
    for key, sid in (("41624_checks", "1a4ee05b9cc22fbf8fff"),
                     ("1dcc_checks", "1dcc59f630a123e8cc3a")):
        note = _note_text(sid, "A3")
        summary[key] = {
            "A3_has_overlap": "overlap" in note,
            "A3_has_main_candidate_scope": "主候选" in note,
            "A3_has_all_disjoint_claim": (
                "本次全部跨专家候选对均为实际掩码无交集" in note),
        }
    (OUT / "summary_14177.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (OUT / "detail_14177.json").write_text(
        json.dumps(detail, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2)[:4000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
