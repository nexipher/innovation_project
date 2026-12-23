#!/usr/bin/env python3
"""§14.175 capture forced second-expert return messages with production code.

This auxiliary script does NOT run the deciding model turn.  It builds the
production controller for one code root (A0 or A1), forces the first two local
expert calls (probe -> trufor -> pim) with scripted client outputs, uses the
real cached expert maps/probe cache, and captures the exact controller
conversation messages appended after the forced `call_pim` turn.  The frozen
prefix replay then combines the same historical prefix with these A0/A1-only
second-return messages and runs the real model on the next decision turn.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = Path("/root/autodl-tmp/innovation_project/sft_data/"
             "spatial_evidence_coverage_14175_20261223/real_compare/shared/cache")
PROBE = Path("/root/autodl-tmp/innovation_project/sft_data/"
             "spatial_evidence_coverage_14175_20261223/real_compare/shared/"
             "probe_cache_16.json")
MANIFEST = Path("/root/autodl-tmp/innovation_project/sft_data/"
                "spatial_evidence_coverage_14175_20261223/real_compare/"
                "manifests/samples_16.json")


class StopAfterCapture(Exception):
    pass


class ScriptedCaptureClient:
    """Returns fixed call actions; captures history before the 4th decision."""

    def __init__(self, system_prompt: str):
        self._system_prompt = system_prompt
        self.calls = 0
        self.captured_history = None
        self.progress = []

    @staticmethod
    def _script(tool: str) -> str:
        return (
            "<planning>\nSuspected Region: none\n</planning>\n"
            f"<call_{tool}></call_{tool}>"
        )

    def generate(self, image_path, history, protocol_mode="normal"):
        self.calls += 1
        self.progress.append({
            "call": self.calls,
            "history_len": len(history),
            "protocol_mode": protocol_mode,
        })
        if self.calls == 1:
            return self._script("probe")
        if self.calls == 2:
            return self._script("trufor")
        if self.calls == 3:
            return self._script("pim")
        self.captured_history = copy.deepcopy(history)
        raise StopAfterCapture()

    def reset(self):
        self.calls = 0
        self.progress = []
        self.captured_history = None

    def call_log(self):
        return []

    def report_log(self):
        return []

    def system_prompt_record(self):
        return {"text": self._system_prompt,
                "sha256": hashlib.sha256(
                    self._system_prompt.encode()).hexdigest()}


def _norm_paths(turns, work_dir: Path, code_root: Path):
    out = []
    for turn in turns:
        item = dict(turn)
        paths = item.get("image_paths")
        if paths:
            fixed = []
            for p in paths:
                pp = Path(str(p))
                if not pp.is_absolute():
                    candidate = code_root / pp
                    if not candidate.exists():
                        candidate = work_dir / pp
                    pp = candidate
                fixed.append(str(pp.resolve()))
            item["image_paths"] = fixed
        out.append(item)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--code-root", type=Path, required=True)
    ap.add_argument("--arm", required=True)
    ap.add_argument("--samples", required=True,
                    help="comma separated sample ids")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--work-root", type=Path, required=True)
    args = ap.parse_args()

    code_root = args.code_root.resolve()
    sys.path.insert(0, str(code_root))
    os.environ.setdefault(
        "PROBE_WEIGHTS",
        "/root/autodl-tmp/third_party/probe/DINOv2_best_model_step_34999.pth")
    os.environ["TRUFOR_HOME"] = "/root/autodl-tmp/third_party/TruFor"
    os.environ.setdefault("TRUFOR_PYTHON", "/root/miniconda3/bin/python")
    os.environ.setdefault("NO_ALBUMENTATIONS_UPDATE", "1")
    os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
    os.environ["PIM_WEIGHTS"] = "/root/autodl-tmp/third_party/pim/weights/ckpt.pth"
    os.environ.setdefault("PIM_HOME", "/root/autodl-tmp/third_party/pim/repo")
    os.environ.setdefault(
        "PIM_VENV_SITE",
        "/root/autodl-tmp/third_party/pim/venv/lib/python3.12/site-packages")
    os.environ["TRUFOR_RESULTS"] = str(CACHE / "trufor_raw")
    os.environ["PIM_RESULTS"] = str(CACHE / "pim_raw")
    os.environ.setdefault("FORENSIC_ALLOW_GPU", "1")

    from main import build_pipeline  # noqa: E402
    from state_machine.controller import ForensicStateMachine  # noqa: E402
    from experts.capabilities import load_registry  # noqa: E402
    from mllm.inference_runtime import wrap_raw_experts  # noqa: E402
    from utils.logger import SessionLogger  # noqa: E402

    samples = json.loads(MANIFEST.read_text(encoding="utf-8"))["samples"]
    by_sid = {s["sample_id"]: s for s in samples}
    probe_cache = json.loads(PROBE.read_text(encoding="utf-8"))
    sids = [s.strip() for s in args.samples.split(",") if s.strip()]
    args.out.mkdir(parents=True, exist_ok=True)
    results = []
    for sid in sids:
        if sid not in by_sid:
            raise SystemExit(f"unknown sample {sid}")
        sample = by_sid[sid]
        work_dir = (args.work_root / args.arm / sid).resolve()
        (work_dir / "traces").mkdir(parents=True, exist_ok=True)
        old_cwd = Path.cwd()
        os.chdir(work_dir)
        try:
            fsm = build_pipeline(
                "qwen", greedy=True, inference_mode="non-thinking",
                local_files_only=True, tools=("probe", "trufor", "pim"),
                request_mode="deep", first_look=False, fast_first_look=False,
                fast_real_guard=False, last_check=True,
                candidate_exclusion=True)
            system_prompt = fsm._mllm._system_prompt
            raw_experts = fsm._experts
            locks = {name: threading.RLock() for name in raw_experts}
            logger = SessionLogger(sft_dir=str(work_dir / "traces"))
            experts = wrap_raw_experts(
                raw_experts, locks, sid, [], probe_cache=probe_cache,
                locks_map=locks)
            client = ScriptedCaptureClient(system_prompt)
            fsm2 = ForensicStateMachine(
                client, experts, logger=logger, request_mode="deep",
                capability_registry=load_registry(),
                fast_real_guard=False, last_check=True,
                candidate_exclusion=True)
            error = None
            try:
                fsm2.run(str(sample["path"]), ground_truth=sample.get("label", "Unknown"))
            except StopAfterCapture:
                error = "captured"
            except Exception as exc:  # noqa: BLE001
                error = f"{type(exc).__name__}: {exc}"
            history = client.captured_history or []
            # Keep only the messages appended after the forced call_pim turn.
            idx = None
            for i, turn in enumerate(history):
                if (turn.get("from") == "gpt"
                        and "<call_pim>" in str(turn.get("value") or "")):
                    idx = i
            suffix = history[idx + 1:] if idx is not None else []
            suffix = _norm_paths(suffix, work_dir, code_root)
            payload = {
                "schema": "forced_second_capture_14175/1",
                "sample_id": sid, "arm": args.arm,
                "code_root": str(code_root),
                "code_head": os.popen(
                    f"git -C {code_root} rev-parse HEAD").read().strip(),
                "captured": bool(idx is not None),
                "error": error,
                "model_calls_scripted": client.progress,
                "forced_sequence": ["probe", "trufor", "pim"],
                "system_prompt": system_prompt,
                "system_prompt_sha256": hashlib.sha256(
                    system_prompt.encode()).hexdigest(),
                "second_expert": "pim",
                "suffix": suffix,
                "suffix_messages_n": len(suffix),
                "full_history_len": len(history),
                "work_dir": str(work_dir),
            }
            out_path = args.out / f"{sid}_{args.arm}.json"
            out_path.write_text(json.dumps(
                payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            results.append({"sample_id": sid, "arm": args.arm,
                            "captured": payload["captured"],
                            "suffix_messages_n": len(suffix),
                            "error": error, "out": str(out_path)})
            print(json.dumps(results[-1], ensure_ascii=False), flush=True)
        finally:
            os.chdir(old_cwd)
    (args.out / f"{args.arm}_capture_summary.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if all(r["captured"] for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
