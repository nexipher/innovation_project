#!/usr/bin/env python3
"""§14.175 frozen-prefix paired replay for the decision turn after the
second local expert returns.

For samples whose autonomous A0/A1 runs did not both call TruFor and PIM:
- the historical trace conversation prefix through the first local expert
  evidence is frozen and identical for both arms;
- a common forced second-expert call turn is appended (marked auxiliary, not
  autonomous);
- the second-expert return messages come from the arm's own production
  controller using the real cached expert maps (capture script);
- the real Qwen3-VL-8B-Instruct (deep_vllm_d decode settings) generates the
  next decision turn for A0 and A1 separately.

Outputs are explicitly separate from the autonomous per-image metrics.
"""
from __future__ import annotations

import argparse
import copy
import csv
import json
import re
import sys
import threading
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from replay_spatial_relations_14175 import (  # noqa: E402
    PILOT_EXP, STD_EXP,
)
import analyze_spatial_real_compare_14175 as A  # noqa: E402

TRUTH_PATH = ROOT / "dataset/eval80_standardized/offline/truth.json"
MODEL_ID = "Qwen/Qwen3-VL-8B-Instruct"
MODEL_REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
CALL_LOCAL_RE = re.compile(r"<call_(trufor|pim)>")


def _read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def _write_csv(path: Path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = []
        for row in rows:
            for key in row:
                if key not in fields:
                    fields.append(key)
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for row in rows:
            w.writerow({
                k: (json.dumps(v, ensure_ascii=False)
                    if isinstance(v, (dict, list)) else v)
                for k, v in row.items()})


def _trace_index():
    out = {}
    for root in (STD_EXP / "E_deep", PILOT_EXP / "E_deep"):
        for f in root.glob("batch*/traces/*.json"):
            sid = f.stem.rsplit("_", 1)[-1]
            out.setdefault(sid, f)
    return out


def _historical_prefix(trace: dict):
    conv = trace.get("conversations") or []
    local_calls = []
    for i, turn in enumerate(conv):
        if turn.get("from") not in ("gpt", "assistant"):
            continue
        action = A._action_text(turn.get("value"))
        m = CALL_LOCAL_RE.search(action)
        if m:
            local_calls.append((i, m.group(1)))
    if not local_calls:
        raise ValueError("historical trace has no local expert call")
    first_idx, first_tool = local_calls[0]
    next_gpt = None
    for i in range(first_idx + 1, len(conv)):
        if conv[i].get("from") in ("gpt", "assistant"):
            next_gpt = i
            break
    if next_gpt is None:
        raise ValueError("historical trace has no assistant turn after first local call")
    prefix = []
    for turn in conv[:next_gpt]:
        item = copy.deepcopy(turn)
        paths = item.get("image_paths")
        if paths:
            fixed = []
            for p in paths:
                pp = Path(str(p))
                if not pp.is_absolute():
                    pp = ROOT / pp
                fixed.append(str(pp.resolve()))
            item["image_paths"] = fixed
        prefix.append(item)
    return prefix, first_tool


def _forced_call_turn(tool: str):
    return {
        "from": "gpt",
        "value": (
            "<planning>\nSuspected Region: none\n</planning>\n"
            f"<call_{tool}></call_{tool}>"
        ),
    }


def _build_frozen_history(prefix, forced_tool, suffix):
    history = copy.deepcopy(prefix)
    history.append(_forced_call_turn(forced_tool))
    history.extend(copy.deepcopy(suffix))
    return history


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=(
        ROOT / "sft_data/spatial_evidence_coverage_14175_20261223/real_compare"))
    ap.add_argument("--capture-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--server-url", default="http://127.0.0.1:36071")
    ap.add_argument("--samples", required=True,
                    help="comma separated sample ids needing frozen replay")
    args = ap.parse_args()
    sids = [s.strip() for s in args.samples.split(",") if s.strip()]
    truth_all = {t["sample_id"]: t for t in _read_json(TRUTH_PATH)}
    manifest = {s["sample_id"]: s for s in _read_json(
        args.root / "manifests/samples_16.json")["samples"]}
    traces = _trace_index()
    args.out.mkdir(parents=True, exist_ok=True)

    from transformers import Qwen3VLProcessor
    from mllm.vllm_client import VLLMHttpQwen3VLClient

    processor = Qwen3VLProcessor.from_pretrained(
        MODEL_ID, revision=MODEL_REVISION, local_files_only=True)
    processor_lock = threading.Lock()
    rows = []
    decisions = {}
    for sid in sids:
        if sid not in traces:
            raise SystemExit(f"no historical trace for {sid}")
        if sid not in manifest:
            raise SystemExit(f"no manifest sample for {sid}")
        hist = _read_json(traces[sid])
        prefix, first_tool = _historical_prefix(hist)
        capture_a0 = _read_json(args.capture_dir / f"{sid}_A0.json")
        capture_a1 = _read_json(args.capture_dir / f"{sid}_A1.json")
        second_tool = capture_a0.get("second_expert") or "pim"
        if first_tool == second_tool:
            raise SystemExit(f"{sid}: historical first local is same as second")
        rels = A._offline_relations(sid)
        non_disjoint = [r for r in rels
                        if str(r.get("spatial_relation")) != "disjoint"]
        per_arm = {}
        for arm, cap in (("A0", capture_a0), ("A1", capture_a1)):
            if not cap.get("captured"):
                raise SystemExit(f"{sid} {arm} capture failed: {cap.get('error')}")
            frozen = _build_frozen_history(
                prefix, second_tool, cap.get("suffix") or [])
            client = VLLMHttpQwen3VLClient(
                server_url=args.server_url,
                model_name="qwen3-vl-8b",
                system_prompt=cap.get("system_prompt"),
                max_new_tokens=2048,
                max_retries=2,
                temperature=0.0,
                do_sample=False,
                timeout_s=1200.0,
                processor=processor,
                processor_lock=processor_lock)
            output = client.generate(
                manifest[sid]["path"], frozen, protocol_mode="normal")
            call_log = copy.deepcopy(client.call_log())
            last_log = call_log[-1] if call_log else {}
            spatial = A._spatial_understanding(
                output, rels, both_local=True)
            per_arm[arm] = {
                "output": output,
                "spatial_label": spatial["label"],
                "spatial_understood": spatial["understood"],
                "false_denial": spatial["false_denial"],
                "overclaim_merged": spatial["overclaim_merged"],
                "supplement_language": spatial["supplement_language"],
                "denial_quotes": spatial["denial_quotes"],
                "overclaim_quotes": spatial["overclaim_quotes"],
                "prompt_sha256": last_log.get("prompt_sha256"),
                "prompt_text_chars": len(str(last_log.get("prompt_text") or "")),
                "input_stats": last_log.get("input_stats"),
                "valid": last_log.get("valid"),
                "format_error": last_log.get("format_error"),
                "parsed_verdict": last_log.get("parsed_verdict"),
                "frozen_history": frozen,
                "prefix_turns": len(prefix),
                "suffix_turns": len(cap.get("suffix") or []),
            }
            _write_json(args.out / "decisions" / f"{sid}_{arm}.json", {
                "sample_id": sid, "arm": arm,
                "spatial_relation_types": sorted({str(r.get("spatial_relation"))
                                                  for r in rels}),
                "historical_prefix_sha256": __import__("hashlib").sha256(
                    json.dumps(prefix, ensure_ascii=False, sort_keys=True
                               ).encode()).hexdigest(),
                "system_prompt_sha256": cap.get("system_prompt_sha256"),
                "code_head": cap.get("code_head"),
                **{k: v for k, v in per_arm[arm].items()
                   if k != "frozen_history"},
                "frozen_history_sha256": __import__("hashlib").sha256(
                    json.dumps(frozen, ensure_ascii=False, sort_keys=True
                               ).encode()).hexdigest(),
            })
        row = {
            "sample_id": sid,
            "dataset": truth_all[sid].get("dataset"),
            "truth_label": truth_all[sid].get("label"),
            "truth_local": truth_all[sid].get("local"),
            "historical_first_local": first_tool,
            "forced_second_local": second_tool,
            "relation_types": "|".join(sorted({
                str(r.get("spatial_relation")) for r in rels})),
            "non_disjoint_relation_n": len(non_disjoint),
            "same_prefix": (per_arm["A0"]["prefix_turns"] ==
                            per_arm["A1"]["prefix_turns"]),
            "same_prompt_sha": (per_arm["A0"]["prompt_sha256"] ==
                                per_arm["A1"]["prompt_sha256"]),
        }
        for arm in ("A0", "A1"):
            m = per_arm[arm]
            for key in (
                    "spatial_label", "spatial_understood", "false_denial",
                    "overclaim_merged", "supplement_language",
                    "prompt_sha256", "prompt_text_chars", "valid",
                    "format_error", "parsed_verdict"):
                row[f"{arm}_{key}"] = m[key]
            row[f"{arm}_output"] = m["output"]
            row[f"{arm}_output_chars"] = len(m["output"])
            row[f"{arm}_denial_quotes"] = m["denial_quotes"]
            row[f"{arm}_overclaim_quotes"] = m["overclaim_quotes"]
        row["decision_changed"] = (
            per_arm["A0"]["output"] != per_arm["A1"]["output"])
        row["spatial_label_changed"] = (
            per_arm["A0"]["spatial_label"] != per_arm["A1"]["spatial_label"])
        rows.append(row)
        decisions[sid] = per_arm
    _write_csv(args.out / "frozen_decisions_compare.csv", rows)
    summary = {
        "n": len(rows),
        "scope": "auxiliary forced-second-expert frozen-prefix replay; NOT autonomous metrics",
        "samples": sids,
        "decision_changed_n": sum(1 for r in rows if r["decision_changed"]),
        "spatial_label_transitions": dict(Counter(
            f"{r['A0_spatial_label']}->{r['A1_spatial_label']}" for r in rows)),
        "A0_spatial_label_counts": dict(Counter(
            r["A0_spatial_label"] for r in rows)),
        "A1_spatial_label_counts": dict(Counter(
            r["A1_spatial_label"] for r in rows)),
        "false_denial_n": {
            arm: sum(1 for r in rows if r[f"{arm}_false_denial"])
            for arm in ("A0", "A1")},
        "overclaim_n": {
            arm: sum(1 for r in rows if r[f"{arm}_overclaim_merged"])
            for arm in ("A0", "A1")},
        "prompt_changed_n": sum(1 for r in rows if not r["same_prompt_sha"]),
    }
    _write_json(args.out / "frozen_summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
