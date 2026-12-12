#!/usr/bin/env python3
"""Run one deep arm (Base or LoRA) on a sample manifest.

Both arms use the same real PROBE/TruFor/PIM adapters and the same TruFor/PIM
cache directory.  By default the model chooses its own tool calls; with
``--fixed-calls`` both arms receive the same fixed real-tool sequence.  The
caller controls FIRST LOOK, LAST CHECK and candidate exclusion through the
pipeline flags.
"""

from __future__ import annotations

import argparse
import gc
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _release_session_memory() -> None:
    """Keep a long batch from fragmenting the CUDA cache (evaluation only)."""
    gc.collect()
    try:
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:  # noqa: BLE001
        pass


class FixedThenQwen:
    """Emit a fixed real-tool sequence, then let Qwen continue.

    With ``allow_followup`` the model may still call an available tool (e.g.
    PIM after a fixed TruFor result) before concluding; otherwise a final note
    tells it that evidence delivery is complete and it must not call tools.
    """

    def __init__(self, qwen, calls, allow_followup=False,
                 bbox_tools=("trufor",)):
        self.qwen = qwen
        self.calls = list(calls)
        self.allow_followup = allow_followup
        self.bbox_tools = tuple(bbox_tools)
        self.turn = 0
        self._final_note_sent = False
        self.bbox = None

    def set_bbox(self, bbox):
        """Per-sample suspicious bbox used by the fixed TruFor call."""
        self.bbox = list(bbox) if bbox else None

    @property
    def name(self):
        return f"{self.qwen.name}+fixed"

    @property
    def mode(self):
        return getattr(self.qwen, "mode", "fixed_then_qwen")

    def reset(self):
        self.turn = 0
        self._final_note_sent = False
        self.qwen.reset()

    def system_prompt_record(self):
        return self.qwen.system_prompt_record()

    def generate(self, image_path, history):
        if self.turn < len(self.calls):
            call = self.calls[self.turn]
            self.turn += 1
            labels = {"probe": "PROBE", "trufor": "TruFor", "pim": "PIM"}
            bbox = self.bbox if call in self.bbox_tools else None
            region = bbox if bbox else "none"
            arg = f"[{', '.join(str(int(v)) for v in bbox)}]" if bbox else ""
            planning = (
                f"<planning>\nSuspected Region: {region}\n"
                "Visual Observation: fixed-evidence evaluation; the image and real expert evidence are supplied.\n"
                "Suspected Anomalies: evaluate the delivered tool evidence.\n"
                f"Tool Target & Hypothesis: {labels[call]} — fixed evidence sequence.\n"
                "</planning>")
            return planning + f"\n<call_{call}>{arg}</call_{call}>"
        if self.allow_followup:
            return self.qwen.generate(image_path, history)
        if not self._final_note_sent:
            history = list(history) + [{
                "from": "user",
                "value": ("[System: 固定工具序列已完成，所有真实证据已投递。请只基于上述证据输出最终 "
                          "<verdict>，不要再调用工具。]")}]
            self._final_note_sent = True
        return self.qwen.generate(image_path, history)

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--arm", required=True)
    parser.add_argument("--adapter", default=None)
    parser.add_argument("--cache-dir", type=Path, required=True)
    parser.add_argument("--fixed-calls", default="",
                        help="comma-separated fixed tool sequence; empty keeps autonomy")
    parser.add_argument("--allow-followup", action="store_true",
                        help="after the fixed prefix, let the model call remaining "
                             "tools before concluding (e.g. PIM after TruFor)")
    parser.add_argument("--pim-bbox", action="store_true",
                        help="also pass the sample bbox to a fixed PIM call; default "
                             "keeps PIM whole-image as in the prior runs")
    parser.add_argument("--last-check", action="store_true",
                        help="enable the shared deep LAST CHECK, including the "
                             "closing-consistency review")
    parser.add_argument("--candidate-exclusion", choices=("on", "off"),
                        default="on",
                        help="A/B switch for the deep LAST CHECK per-region "
                             "Not-tampered candidate review (default: on)")
    parser.add_argument("--model-variant", choices=("instruct", "thinking"),
                        default="instruct",
                        help="Qwen3-VL-8B variant (default: instruct; preserves "
                             "the §14.115 behavior)")
    parser.add_argument("--model-dir", default=None,
                        help="local snapshot directory; defaults to the stable "
                             "-current symlink for the chosen variant if present")
    parser.add_argument("--max-new-tokens", type=int, default=None,
                        help="generation cap; default 1024 for Instruct and "
                             "16384 for Thinking")
    parser.add_argument("--decoding", choices=("greedy", "sampling"),
                        default="greedy",
                        help="greedy preserves §14.117; sampling uses the "
                             "official Qwen3-VL Thinking generation parameters "
                             "unless overridden")
    parser.add_argument("--temperature", type=float, default=0.6)
    parser.add_argument("--top-p", type=float, default=0.95)
    parser.add_argument("--top-k", type=int, default=20)
    parser.add_argument("--repetition-penalty", type=float, default=1.0)
    parser.add_argument("--presence-penalty", type=float, default=0.0)
    parser.add_argument("--seed", type=int, default=1234)
    args = parser.parse_args()
    if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("GPU 未授权：设置 FORENSIC_ALLOW_GPU=1")

    os.environ.setdefault(
        "PROBE_WEIGHTS",
        "/root/autodl-tmp/third_party/probe/DINOv2_best_model_step_34999.pth")
    os.environ.setdefault("TRUFOR_HOME", "/root/autodl-tmp/third_party/TruFor")
    os.environ.setdefault("TRUFOR_PYTHON", "/root/miniconda3/bin/python")
    os.environ.setdefault("NO_ALBUMENTATIONS_UPDATE", "1")
    os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
    os.environ.setdefault("PIM_WEIGHTS",
                          "/root/autodl-tmp/third_party/pim/weights/ckpt.pth")
    os.environ.setdefault("PIM_HOME",
                          "/root/autodl-tmp/third_party/pim/repo")
    os.environ.setdefault(
        "PIM_VENV_SITE",
        "/root/autodl-tmp/third_party/pim/venv/lib/python3.12/site-packages")
    cache = args.cache_dir.resolve()
    cache.mkdir(parents=True, exist_ok=True)
    os.environ["TRUFOR_RESULTS"] = str(cache / "trufor_raw")
    os.environ["PIM_RESULTS"] = str(cache / "pim_raw")

    from main import build_pipeline
    from utils.logger import SessionLogger

    payload = json.loads(args.samples.read_text(encoding="utf-8"))
    samples = payload["samples"]
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / "traces").mkdir(exist_ok=True)
    model_dir = args.model_dir
    if model_dir is None:
        stable = Path(f"/root/autodl-tmp/models/Qwen3-VL-8B-"
                      f"{args.model_variant.capitalize()}-current")
        if stable.is_dir():
            model_dir = str(stable)
    max_new_tokens = args.max_new_tokens
    if max_new_tokens is None:
        max_new_tokens = 16384 if args.model_variant == "thinking" else 1024
    greedy = args.decoding == "greedy"
    fsm = build_pipeline(
        "qwen", greedy=greedy,
        inference_mode=("thinking" if args.model_variant == "thinking"
                        else "non-thinking"),
        local_files_only=True, tools=("probe", "trufor", "pim"),
        request_mode="deep", first_look=False, last_check=args.last_check,
        candidate_exclusion=args.candidate_exclusion == "on",
        fast_first_look=False, fast_real_guard=False,
        adapter_path=str(Path(args.adapter).resolve()) if args.adapter else None,
        model_variant=args.model_variant,
        model_id=model_dir,
        max_new_tokens=max_new_tokens,
        temperature=(None if greedy else args.temperature),
        top_p=(None if greedy else args.top_p),
        top_k=(None if greedy else args.top_k),
        repetition_penalty=args.repetition_penalty,
        presence_penalty=args.presence_penalty,
        seed=(None if greedy else args.seed))
    fixed_calls = [x.strip() for x in args.fixed_calls.split(",") if x.strip()]
    if fixed_calls:
        fsm._mllm = FixedThenQwen(
            fsm._mllm, fixed_calls, allow_followup=args.allow_followup,
            bbox_tools=("trufor", "pim") if args.pim_bbox else ("trufor",))
    started_at = datetime.now().isoformat(timespec="seconds")
    records, failures = [], []
    (out / "records.jsonl").write_text("", encoding="utf-8")
    (out / "failures.jsonl").write_text("", encoding="utf-8")
    for index, sample in enumerate(samples, 1):
        logger = SessionLogger(sft_dir=str(out / "traces"))
        fsm._logger = logger
        if fixed_calls and hasattr(fsm._mllm, "set_bbox"):
            fsm._mllm.set_bbox(sample.get("bbox"))
        t0 = time.perf_counter()
        client = fsm._mllm
        if callable(getattr(client, "begin_sample", None)):
            client.begin_sample(
                sample["sample_id"], timeout_s=1200,
                progress_log_path=str(out / "thinking_progress.jsonl"))
        try:
            result = fsm.run(str(ROOT / sample["path"]),
                             ground_truth=sample["label"])
            elapsed = round(time.perf_counter() - t0, 2)
            trace_path = Path(result["sft_data_path"]).resolve()
            trace = json.loads(trace_path.read_text(encoding="utf-8"))
            verdict = trace.get("final_verdict") or {}
            chain = result.get("evidence_chain") or []
            order = [t.get("call_id") or t.get("source") for t in chain]
            scores = {}
            pim_token = None
            for token in chain:
                cid = token.get("call_id") or token.get("source")
                if cid in ("probe_dino_expert", "probe"):
                    cid = "probe"
                elif cid in ("trufor_expert", "trufor"):
                    cid = "trufor"
                elif cid in ("pim_expert", "pim"):
                    cid = "pim"
                if cid and isinstance(token.get("raw_metric"), (int, float)):
                    scores[cid] = token["raw_metric"]
                if cid == "pim":
                    pim_token = token
            meta = trace.get("metadata") or {}
            record = {
                **sample,
                "record_schema": "deep_eval7/1",
                "arm": args.arm,
                "adapter": str(Path(args.adapter).resolve()) if args.adapter else None,
                "verdict": verdict.get("verdict"),
                "whole_image_generation": verdict.get("whole_image_generation"),
                "whole_image_generation_semantics": verdict.get(
                    "whole_image_generation_semantics"),
                "output_schema": verdict.get("output_schema"),
                "local_manipulation": verdict.get("local_manipulation"),
                "certainty": verdict.get("certainty"),
                "report": verdict.get("report"),
                "synthesis": verdict.get("synthesis"),
                "tool_status": verdict.get("tool_status"),
                "candidate_assessment_check": verdict.get(
                    "candidate_assessment_check"),
                "first_tool": order[0] if order else None,
                "executed_order": order,
                "probe_score": scores.get("probe"),
                "trufor_score": scores.get("trufor"),
                "pim_called": pim_token is not None,
                "pim_map_stats": (pim_token or {}).get("map_stats"),
                "local_followup_hints": meta.get("local_followup_hints") or [],
                "candidate_followup_hints": verdict.get(
                    "candidate_followup_hints") or [],
                "last_check_checks": (verdict.get("last_check_checks")
                                      or meta.get("last_check_checks") or []),
                "last_check_unresolved": verdict.get("last_check_unresolved"),
                "verdict_validation": verdict.get("verdict_validation"),
                "verdict_validation_failed": verdict.get(
                    "verdict_validation_failed"),
                "coverage_check": verdict.get("coverage_check"),
                "joint_verdict_issues": verdict.get("joint_verdict_issues"),
                "last_check_feedback": [
                    turn.get("value") for turn in result.get("conversation") or []
                    if turn.get("from") == "user"
                    and "[System: LAST CHECK" in turn.get("value", "")],
                "counters": meta.get("counters") or {},
                "expert_calls": result.get("expert_call_count"),
                "model_turns": result.get("model_turn_count"),
                "halting_reason": result.get("halting_reason"),
                "elapsed_s": elapsed,
                "trace_path": str(trace_path.relative_to(ROOT)),
                "local_context_margin": float(
                    os.environ.get("FORENSIC_LOCAL_CONTEXT_MARGIN", "0.25")),
            }
            model_calls = meta.get("model_calls") or []
            gen_stats = [
                call.get("generation_stats") or {}
                for call in model_calls
            ]
            record.update({
                "model_call_attempts": len(model_calls),
                "format_retries": sum(
                    int(call.get("attempt") or 0) > 0 for call in model_calls),
                "protocol_violations": int(
                    meta.get("protocol_violations") or 0),
                "generated_tokens": sum(
                    int(stats.get("generated_tokens") or 0)
                    for stats in gen_stats),
                "thinking_chars": sum(
                    int(stats.get("thinking_chars") or 0)
                    for stats in gen_stats),
                "final_chars": sum(
                    int(stats.get("final_chars") or 0)
                    for stats in gen_stats),
                "truncated_calls": sum(
                    bool(stats.get("truncated")) for stats in gen_stats),
                "peak_vram_gb": max(
                    (float(stats.get("peak_vram_gb") or 0)
                     for stats in gen_stats), default=0.0),
                "inference_status": verdict.get("inference_status"),
                "timed_out": verdict.get("inference_status") == "timeout",
                "inference_failed": verdict.get("inference_status") == "failed",
                "thinking_truncated_calls": sum(
                    bool(stats.get("thinking_truncated"))
                    for stats in gen_stats),
                "thinking_unclosed_calls": sum(
                    bool(stats.get("thinking_unclosed"))
                    for stats in gen_stats),
                "repetition_suspected_calls": sum(
                    bool((stats.get("repetition") or {}).get("suspected"))
                    for stats in gen_stats),
            })
            records.append(record)
            with (out / "records.jsonl").open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            print(f"[{index}/{len(samples)}] {sample['sample_id']} "
                  f"{record['verdict']}/{record['whole_image_generation']}/"
                  f"{record['local_manipulation']} calls={order} "
                  f"pim={record['pim_called']} {elapsed:.1f}s", flush=True)
        except Exception as exc:  # noqa: BLE001
            failures.append({"sample_id": sample["sample_id"],
                             "error": f"{type(exc).__name__}: {exc}",
                             "elapsed_s": round(time.perf_counter() - t0, 2)})
            with (out / "failures.jsonl").open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(failures[-1], ensure_ascii=False) + "\n")
            print(f"[{index}/{len(samples)}] {sample['sample_id']} FAILED: "
                  f"{failures[-1]['error']}", flush=True)
        finally:
            if callable(getattr(client, "end_sample", None)):
                client.end_sample()
            _release_session_memory()
    (out / "records.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "failures.json").write_text(
        json.dumps(failures, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    identity_fn = getattr(fsm._mllm, "identity", None)
    model_identity = identity_fn() if callable(identity_fn) else {}
    totals = {
        "generated_tokens": sum(r.get("generated_tokens", 0) for r in records),
        "thinking_chars": sum(r.get("thinking_chars", 0) for r in records),
        "final_chars": sum(r.get("final_chars", 0) for r in records),
        "truncated_calls": sum(r.get("truncated_calls", 0) for r in records),
        "format_retries": sum(r.get("format_retries", 0) for r in records),
        "protocol_violations": sum(
            r.get("protocol_violations", 0) for r in records),
        "thinking_truncated_calls": sum(
            r.get("thinking_truncated_calls", 0) for r in records),
        "thinking_unclosed_calls": sum(
            r.get("thinking_unclosed_calls", 0) for r in records),
        "repetition_suspected_calls": sum(
            r.get("repetition_suspected_calls", 0) for r in records),
        "timed_out_samples": sum(bool(r.get("timed_out")) for r in records),
        "inference_failed_samples": sum(
            bool(r.get("inference_failed")) for r in records),
        "elapsed_s": round(sum(r.get("elapsed_s", 0) for r in records), 1),
        "peak_vram_gb": max(
            (r.get("peak_vram_gb", 0.0) for r in records), default=0.0),
    }
    (out / "run_meta.json").write_text(json.dumps({
        "schema": "deep_eval7/1",
        "arm": args.arm,
        "adapter": str(Path(args.adapter).resolve()) if args.adapter else None,
        "started_at": started_at,
        "finished_at": datetime.now().isoformat(timespec="seconds"),
        "model": model_identity.get("name"),
        "model_revision": model_identity.get("revision"),
        "model_variant": args.model_variant,
        "inference_mode": model_identity.get("inference_mode"),
        "decoding": args.decoding,
        "max_new_tokens": (model_identity.get("generation") or {}).get(
            "max_new_tokens"),
        "model_identity": model_identity,
        "request_mode": "deep",
        "first_look": False,
        "last_check": args.last_check,
        "candidate_exclusion": args.candidate_exclusion == "on",
        "evidence_presentation": os.environ.get(
            "FORENSIC_EVIDENCE_PRESENTATION", ""),
        "evidence_artifact_paths": os.environ.get(
            "FORENSIC_VISIBLE_ARTIFACT_PATHS", "basename"),
        "local_context_margin": float(
            os.environ.get("FORENSIC_LOCAL_CONTEXT_MARGIN", "0.25")),
        "deep_pim_guidance": os.environ.get(
            "FORENSIC_DEEP_PIM_GUIDANCE", "1"),
        "tools": ["probe", "trufor", "pim"],
        "fixed_calls": fixed_calls,
        "allow_followup": args.allow_followup,
        "pim_bbox": args.pim_bbox,
        "n": len(records),
        "failed": len(failures),
        "generation_totals": totals,
        "cache_dir": str(cache),
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"done: {out} ({len(records)} records, {len(failures)} failures)")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
