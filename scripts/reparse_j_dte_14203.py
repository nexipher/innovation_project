#!/usr/bin/env python3
"""Offline reparse of stored J DTE raw outputs with current versioned parser
(no model inference; raw outputs/token ids/elapsed unchanged). Updates parsed,
diagnostics, explanation_proxy, route in records/traces; recomputes progress."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import j_fakeshield_14203_common as J


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--batches", default="")
    args = ap.parse_args()
    batches = [int(x) for x in args.batches.split(",") if x.strip()] if args.batches else list(range(1, 101))
    changed = 0; n = 0
    for b in batches:
        d = J.det_batch_dir(b)
        if not (d / "records.json").exists():
            continue
        rows = J.jload(d / "records.json", []) or []
        out = []
        for r in rows:
            n += 1
            parsed = J.parse_dte_output(r.get("raw_output") or "", truncated=bool(r.get("truncated")),
                                        inference_failed=bool(r.get("inference_failed")),
                                        inference_error=r.get("inference_error"))
            diag = J.text_diagnostics(r.get("raw_output") or "",
                                      generated_tokens=r.get("generated_token_count"),
                                      max_new_tokens=1024, eos_generated=bool(r.get("eos_generated")))
            expl = J.explanation_proxy_metrics(r.get("raw_output") or "", parsed)
            route = J.route_analysis(parsed, r.get("raw_output") or "")
            if parsed != (r.get("parsed") or {}) or route != (r.get("route") or {}):
                changed += 1
            r["parsed"] = parsed
            r["diagnostics"] = {k: v for k, v in diag.items() if k != "normalized_text"}
            r["normalized_text"] = diag.get("normalized_text")
            r["explanation_proxy"] = expl
            r["route"] = route
            out.append(r)
            tp = J.ROOT / r.get("trace_path", "")
            if tp.exists():
                J.jwrite(tp, r)
        J.jwrite(d / "records.json", out)
        with (d / "records.jsonl").open("w", encoding="utf-8") as fh:
            for r in out:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    J.update_progress(event="reparse", extra={"changed": changed, "n": n, "batches": batches})
    print(json.dumps({"n": n, "changed": changed, "batches": batches}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
