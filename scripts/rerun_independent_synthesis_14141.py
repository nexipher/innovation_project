#!/usr/bin/env python3
"""§14.141 follow-up: regenerate only independent synthesis for saved 12 frozen verdicts.

Reuses the frozen verdict/report/reasoning/evidence and the original image plus
actual delivered expert images from the earlier §14.141 run; no investigation
turns, expert calls or verdict changes are performed.  The modified natural
report prompt/context are evaluated against the previous independent synthesis.
"""
from __future__ import annotations

import argparse
import copy
import gc
import hashlib
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _sha16(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()[:16]


def _digest(obj) -> str:
    return hashlib.sha256(json.dumps(
        obj, ensure_ascii=False, sort_keys=True, default=str
    ).encode("utf-8")).hexdigest()[:16]


def _release():
    gc.collect()
    try:
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:
        pass


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-run", type=Path, default=Path(
        "sft_data/deep_review_independent_synthesis_14141_20261215/run12"))
    parser.add_argument("--out", type=Path, default=Path(
        "sft_data/deep_review_independent_synthesis_14141_20261215/synthesis_v3"))
    parser.add_argument("--max-new-tokens", type=int, default=1024)
    parser.add_argument("--stage-version", default="v3")
    args = parser.parse_args()
    if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("GPU 未授权：设置 FORENSIC_ALLOW_GPU=1")

    from mllm.message_builder import (
        INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT,
    )
    from mllm.qwen3_client import Qwen3VLClient
    from state_machine.synthesis_report import (
        SYNTHESIS_CONTEXT_VERSION,
        SYNTHESIS_MAX_NEW_TOKENS,
        SYNTHESIS_SCHEMA,
        prepare_independent_synthesis,
    )

    source_run = args.source_run.resolve()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    source_records = _read_json(source_run / "records.json")
    if isinstance(source_records, dict):
        source_records = source_records.get("records", [])
    if len(source_records) != 12:
        raise SystemExit(f"expected 12 source records, got {len(source_records)}")

    started_at = datetime.now().isoformat(timespec="seconds")
    client = Qwen3VLClient(
        system_prompt=INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT,
        inference_mode="non-thinking", dtype="bfloat16",
        do_sample=False, temperature=0.0,
        max_new_tokens=args.max_new_tokens, local_files_only=True)
    t_load0 = time.perf_counter()
    client._ensure_loaded()
    model_load_s = round(time.perf_counter() - t_load0, 3)
    prompt_record = {
        "text": INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT,
        "chars": len(INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT),
        "sha16": _sha16(INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT),
        "context_version": SYNTHESIS_CONTEXT_VERSION,
        "max_new_tokens": args.max_new_tokens,
        "parser_protocol": False,
        "retry_loop": False,
    }
    (out / "synthesis_system_prompt.txt").write_text(
        INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT, encoding="utf-8")
    (out / "synthesis_system_prompt.json").write_text(
        json.dumps(prompt_record, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    served = [
        {"tool": "probe", "source": "probe_dino_expert",
         "capability": "whole_image_origin"},
        {"tool": "trufor", "source": "trufor_expert",
         "capability": "local_manipulation"},
        {"tool": "pim", "source": "pim_expert",
         "capability": "local_manipulation"},
    ]
    protected_keys = (
        "verdict", "verdict_status", "local_manipulation", "certainty",
        "report", "suspicious_regions", "whole_image_generation",
        "conclusion", "evidence_check", "coverage_check",
        "last_check_checks", "last_check_unresolved", "verdict_validation",
        "verdict_validation_failed", "tool_status",
        "candidate_adoption_audit", "review_action_permission_audit",
        "model_candidate", "joint_verdict_issues",
    )
    records, failures = [], []
    (out / "records.jsonl").write_text("", encoding="utf-8")
    for index, source in enumerate(source_records, 1):
        sid = source.get("sample_id")
        t0 = time.perf_counter()
        try:
            trace_path = Path(source["trace_path"])
            if not trace_path.is_absolute():
                trace_path = ROOT / trace_path
            trace = _read_json(trace_path)
            frozen_verdict = trace.get("final_verdict") or {}
            evidence_chain = trace.get("evidence_chain") or []
            reasoning = str(source.get("reasoning") or "")
            if not reasoning:
                reasoning = str((frozen_verdict.get("independent_synthesis") or {}).get(
                    "frozen_fields", {}).get("reasoning") or "")
            final_output = f"<reasoning>{reasoning}</reasoning>"
            measured_sources = {}
            failed_sources = set()
            for token in evidence_chain:
                src = token.get("source")
                if not src:
                    continue
                if token.get("status", "measured") == "failed":
                    failed_sources.add(src)
                else:
                    measured_sources[src] = token.get("evidence_id")
            frozen_before = copy.deepcopy({
                key: frozen_verdict.get(key)
                for key in protected_keys if key in frozen_verdict})
            evidence_before = _digest(evidence_chain)
            prepared = prepare_independent_synthesis(
                final_verdict=frozen_verdict,
                final_output=final_output,
                evidence_chain=evidence_chain,
                image_path=source.get("path") or trace.get("image_path") or "",
                served_tools=served,
                measured_sources=measured_sources,
                failed_sources=failed_sources,
                halting_reason=source.get("halting_reason"),
            )
            started = time.perf_counter()
            client_record = client.generate_independent_report(
                prepared["messages"], max_new_tokens=args.max_new_tokens)
            elapsed_s = round(time.perf_counter() - started, 3)
            raw_text = str(client_record.get("raw_output") or "")
            output_text = str(client_record.get("output_text") or raw_text).strip()
            status = client_record.get("status") or ("completed" if output_text else "failed")
            if status == "completed" and not output_text:
                status = "failed"
                client_record["failure_reason"] = "empty_output"
            input_stats = dict(client_record.get("input_stats") or {})
            gen_stats = dict(client_record.get("generation_stats") or {})
            prompt_text = client_record.get("prompt_text")
            prompt_sha = client_record.get("prompt_sha256") or (
                _sha16(prompt_text) if prompt_text else None)
            record = {
                "schema": SYNTHESIS_SCHEMA,
                "stage": "independent_post_verdict",
                "context_version": SYNTHESIS_CONTEXT_VERSION,
                "prompt_version": SYNTHESIS_CONTEXT_VERSION,
                "status": status,
                **({"failure_reason": client_record.get("failure_reason"),
                    "error": client_record.get("error")}
                   if status != "completed" else {}),
                "raw_output": raw_text,
                "output_text": output_text if status == "completed" else "",
                "max_new_tokens": int(args.max_new_tokens),
                "parser_protocol_used": False,
                "retry_count": int(client_record.get("retry_count") or 0),
                "call_attempts": int(client_record.get("call_attempts") or 1),
                "prompt_text": prompt_text,
                "prompt_sha256": prompt_sha,
                "images_attached": int(client_record.get("images_attached")
                                       or len(prepared["attached_images"])),
                "input_stats": input_stats,
                "generation_stats": gen_stats,
                "elapsed_s": elapsed_s,
                "input_tokens": input_stats.get("input_tokens",
                                                gen_stats.get("prompt_tokens")),
                "generated_tokens": gen_stats.get("generated_tokens"),
                "truncated": gen_stats.get("truncated"),
                "actual_input": {
                    "context_version": prepared.get("context_version"),
                    "system_prompt": prepared["system_prompt"],
                    "system_prompt_sha256": _sha16(prepared["system_prompt"]),
                    "context_text": prepared["context_text"],
                    "prompt_text": prompt_text,
                    "prompt_sha256": prompt_sha,
                    "images": prepared["attached_images"],
                    "mapping": prepared["mapping"],
                },
                "frozen_fields": prepared["frozen_fields"],
                "candidate_count": prepared["candidate_count"],
                "served_count": prepared["served_count"],
                "model": {
                    "name": getattr(client, "name", None),
                    "model_id": getattr(client, "model_id", None),
                    "revision": getattr(client, "revision", None),
                },
                "frozen_fields_preserved": bool(
                    frozen_before == {key: frozen_verdict.get(key)
                                      for key in protected_keys
                                      if key in frozen_verdict}),
                "evidence_chain_preserved": bool(
                    evidence_before == _digest(evidence_chain)),
                "source_trace_path": source.get("trace_path"),
            }
            synthesis_text = output_text if status == "completed" else ""
            investigation_elapsed = float(
                source.get("investigation_elapsed_s") or 0.0)
            total_elapsed = round(investigation_elapsed + elapsed_s, 3)
            timing = {
                "investigation_elapsed_s": investigation_elapsed,
                "synthesis_elapsed_s": elapsed_s,
                "total_elapsed_s": total_elapsed,
                "end_to_end_elapsed_s": total_elapsed,
            }
            record["investigation_elapsed_s"] = investigation_elapsed
            record["synthesis_elapsed_s"] = elapsed_s
            record["total_elapsed_s"] = total_elapsed
            record["timing"] = dict(timing)

            new_record = copy.deepcopy(source)
            new_record["record_schema"] = (
                f"independent_synthesis_14141_{args.stage_version}/1")
            new_record["synthesis"] = synthesis_text
            new_record["independent_synthesis"] = record
            new_record["synthesis_status"] = status
            new_record["synthesis_failure_reason"] = (
                client_record.get("failure_reason") if status != "completed" else None)
            new_record["synthesis_check"] = {
                "status": "pass" if status == "completed" else "failed",
                "stage": "independent_post_verdict",
                "independent": True,
                "context_version": SYNTHESIS_CONTEXT_VERSION,
                "feedback": None,
                "original_output": None,
                "remaining_missing": not bool(synthesis_text),
            }
            new_record["stage_timing"] = dict(timing)
            new_record["synthesis_elapsed_s"] = elapsed_s
            new_record["total_elapsed_s"] = total_elapsed
            new_record["end_to_end_elapsed_s"] = total_elapsed
            new_record["synthesis_input_prompt_sha256"] = prompt_sha
            new_record["synthesis_prompt_text"] = prompt_text
            new_record["synthesis_context_text"] = prepared["context_text"]
            new_record["synthesis_images"] = prepared["attached_images"]
            new_record["synthesis_mapping"] = prepared["mapping"]
            new_record["synthesis_raw_output"] = raw_text
            new_record["synthesis_input_tokens"] = record["input_tokens"]
            new_record["synthesis_generated_tokens"] = record["generated_tokens"]
            new_record["synthesis_truncated"] = record["truncated"]
            new_record["synthesis_images_attached"] = record["images_attached"]
            new_record["synthesis_call_attempts"] = record["call_attempts"]
            new_record["synthesis_retry_count"] = record["retry_count"]
            new_record["synthesis_parser_protocol_used"] = False
            new_record["synthesis_frozen_fields_preserved"] = record[
                "frozen_fields_preserved"]
            new_record["synthesis_evidence_chain_preserved"] = record[
                "evidence_chain_preserved"]
            new_record["synthesis_context_version"] = SYNTHESIS_CONTEXT_VERSION
            new_record[f"{args.stage_version}_output_elapsed_s"] = elapsed_s
            new_record["source_run_record_schema"] = source.get("record_schema")
            records.append(new_record)
            with (out / "records.jsonl").open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(new_record, ensure_ascii=False) + "\n")
            with (out / "records.json").open("w", encoding="utf-8") as fh:
                json.dump(records, fh, ensure_ascii=False, indent=2)
                fh.write("\n")
            print(
                f"[{index}/12] {sid} status={status} "
                f"elapsed={elapsed_s}s gen={record['generated_tokens']} "
                f"in={record['input_tokens']} preserved="
                f"{record['frozen_fields_preserved']}", flush=True)
        except Exception as exc:  # noqa: BLE001
            failures.append({
                "sample_id": sid,
                "error": f"{type(exc).__name__}: {exc}",
                "elapsed_s": round(time.perf_counter() - t0, 2),
            })
            print(f"[{index}/12] {sid} FAILED: {failures[-1]['error']}",
                  flush=True)
        finally:
            _release()
    (out / "records.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (out / "failures.json").write_text(
        json.dumps(failures, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (out / "run_meta.json").write_text(json.dumps({
        "schema": f"independent_synthesis_rerun_{args.stage_version}/1",
        "source_run": str(source_run.relative_to(ROOT)),
        "out": str(out.relative_to(ROOT)),
        "started_at": started_at,
        "finished_at": datetime.now().isoformat(timespec="seconds"),
        "model": "Qwen3-VL-8B-Instruct",
        "model_revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
        "model_identity": client.identity()
        if callable(getattr(client, "identity", None)) else {},
        "model_load_s": model_load_s,
        "prompt": prompt_record,
        "n": len(records),
        "failed": len(failures),
        "reused_frozen_investigation": True,
        "totals": {
            "status_counts": {
                "completed": sum(r.get("synthesis_status") == "completed"
                                 for r in records),
                "failed": sum(r.get("synthesis_status") == "failed"
                              for r in records),
            },
            "input_tokens": sum(int(r.get("synthesis_input_tokens") or 0)
                                for r in records),
            "generated_tokens": sum(int(r.get("synthesis_generated_tokens") or 0)
                                    for r in records),
            "elapsed_s": round(sum(float(r.get("synthesis_elapsed_s") or 0)
                                   for r in records), 3),
            "avg_elapsed_s": round(
                sum(float(r.get("synthesis_elapsed_s") or 0)
                    for r in records) / max(1, len(records)), 3),
            "truncated": sum(bool(r.get("synthesis_truncated"))
                             for r in records),
            "frozen_fields_preserved": sum(
                bool(r.get("synthesis_frozen_fields_preserved"))
                for r in records),
            "evidence_chain_preserved": sum(
                bool(r.get("synthesis_evidence_chain_preserved"))
                for r in records),
        },
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"done: {out} ({len(records)} records, {len(failures)} failures)")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
