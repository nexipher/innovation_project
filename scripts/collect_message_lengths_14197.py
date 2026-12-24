#!/usr/bin/env python3
"""Measure actual rendered system/token/tool-hint/state-note lengths per arm."""
from __future__ import annotations
import json, statistics, sys
from pathlib import Path
ROOT = Path("/root/autodl-tmp/innovation_project")
BASE = ROOT / "sft_data/trufor_evidence_adoption_14197_20261224"


def jload(p, default=None):
    p = Path(p)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def load_records(d):
    paths = []
    for name in ("records.json", "records.jsonl"):
        p = Path(d) / name
        if p.exists():
            paths.append(p); break
    if not paths:
        paths = sorted(Path(d).rglob("records.json"))
    out = {}
    for p in paths:
        if p.suffix == ".jsonl":
            rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
        else:
            x = jload(p, []); rows = x if isinstance(x, list) else x.get("records", [])
        for r in rows:
            if r.get("sample_id"): out[r["sample_id"]] = r
    return out


def measure(arm_dir):
    recs = load_records(arm_dir)
    out = {"n_records": len(recs)}
    kinds = {"trufor_hint": [], "pim_hint": [], "state_note": [], "trufor_token_json": [],
             "pim_token_json": [], "system_prompt": []}
    for sid, rec in recs.items():
        tp = rec.get("trace_path")
        if not tp: continue
        p = Path(tp)
        if not p.is_absolute(): p = ROOT / p
        tr = jload(p, {}) or {}
        for m in tr.get("conversations") or []:
            if not isinstance(m, dict) or m.get("from") != "user": continue
            v = str(m.get("value") or "")
            if "局部证据提示" in v:
                if "本次 `pim`" in v or "本次 pim" in v:
                    kinds["pim_hint"].append(len(v))
                elif "本次 `trufor`" in v or "本次 trufor" in v:
                    kinds["trufor_hint"].append(len(v))
                elif "pim" in v.lower():
                    kinds["pim_hint"].append(len(v))
                elif "trufor" in v.lower():
                    kinds["trufor_hint"].append(len(v))
            if "本会话状态" in v:
                kinds["state_note"].append(len(v))
            if v.startswith("{") and '"evidence_id"' in v:
                try: j = json.loads(v)
                except Exception: continue
                exp = str(j.get("expert") or "").lower()
                if exp == "trufor": kinds["trufor_token_json"].append(len(v))
                if exp == "pim": kinds["pim_token_json"].append(len(v))
    for k, vals in kinds.items():
        if vals:
            out[k] = {"n": len(vals), "mean": round(statistics.mean(vals), 1),
                      "min": min(vals), "max": max(vals), "median": statistics.median(vals)}
    return out


def main():
    result = {}
    for arm, d in [
        ("fast_A0", BASE / "fast/A0"), ("fast_A1", BASE / "fast/A1"),
        ("deep_B0", BASE / "deep/B0"), ("deep_B1", BASE / "deep/B1"),
        ("cross_B0", BASE / "cross_domain_cases/B0"),
        ("cross_B1", BASE / "cross_domain_cases/B1"),
        ("cross_fast_A0", BASE / "cross_domain_cases/fast_A0"),
        ("cross_fast_A1", BASE / "cross_domain_cases/fast_A1"),
    ]:
        result[arm] = measure(d)
    (BASE / "analysis/message_lengths.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
