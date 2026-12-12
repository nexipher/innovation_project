#!/usr/bin/env python3
"""Build §14.126 teacher trajectories against real PROBE/TruFor/PIM.

Only the assistant text is teacher-written.  Every tool call goes through the
real controller, real expert adapters and the real evidence tokenizer.  The
system prompt is the §14.115 artifact; the controller's local hint is reduced
to its §14.115 form for this data-generation run, while the later engineering
fixes (final-label validation, stable basename evidence paths) remain active.

The teacher does not see masks or ground truth.  The plan's target/region is
used only to write the supervised answer; the region box is matched against a
candidate actually returned by the expert and the run fails if that candidate
is absent.

Inputs:  plans.json with one plan per selected sample.
Outputs: records.json, records.jsonl, traces/, failures.json, run_meta.json,
         config.json, prompt_deep.txt.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

BASELINE_PROMPT = (
    ROOT / "sft_data/evidence_review60_20261210/rep14_115_v1_20261211/"
           "analysis/prompt_deep.txt")
BASELINE_PROMPT_SHA16 = "b261f28f526fad42"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _fmt(value, digits=4) -> str:
    if isinstance(value, (int, float)):
        return f"{float(value):.{digits}f}"
    return "不可用"


def _user_json(history: List[dict]) -> List[dict]:
    out = []
    for turn in history:
        if turn.get("from") != "user":
            continue
        value = (turn.get("value") or "").strip()
        if not value.startswith("{"):
            continue
        try:
            payload = json.loads(value)
        except ValueError:
            continue
        if isinstance(payload, dict) and payload.get("expert"):
            out.append(payload)
    return out


def _token_for(history: List[dict], tool: str) -> Optional[dict]:
    for token in reversed(_user_json(history)):
        if token.get("expert") == tool:
            return token
    return None


def _own_candidate(token: Optional[dict], tool: str) -> Optional[dict]:
    if not token:
        return None
    for item in token.get("candidate_regions") or []:
        if not isinstance(item, dict):
            continue
        if tool in (item.get("sources") or []):
            per = (item.get("per_source") or {}).get(tool) or {}
            if per.get("bbox_normalized_1000") or item.get(
                    "bbox_normalized_1000"):
                return {"candidate": item, "per_source": per}
    return None


def _bbox_iou(left, right) -> float:
    if not (isinstance(left, list) and isinstance(right, list)
            and len(left) == 4 and len(right) == 4):
        return 0.0
    ay0, ax0, ay1, ax1 = [float(v) for v in left]
    by0, bx0, by1, bx1 = [float(v) for v in right]
    inter = max(0.0, min(ay1, by1) - max(ay0, by0)) * max(
        0.0, min(ax1, bx1) - max(ax0, bx0))
    union = ((ay1 - ay0) * (ax1 - ax0)
             + (by1 - by0) * (bx1 - bx0) - inter)
    return inter / union if union > 0 else 0.0


def _candidate_text(token: Optional[dict], tool: str, content: str) -> str:
    found = _own_candidate(token, tool)
    if not found:
        if tool == "pim":
            return "PIM 未返回明确的高响应候选"
        return "该工具未返回明确的自有候选"
    item = found["candidate"]
    per = found["per_source"]
    mean = per.get("mean_response") or item.get("mean_response")
    area = per.get("area_fraction") or item.get("area_fraction")
    bbox = per.get("bbox_normalized_1000") or item.get("bbox_normalized_1000")
    if tool == "trufor":
        rel = per.get("reliability") or item.get("reliability")
        return (f"候选 {item.get('candidate_id')} 覆盖{content}（bbox {bbox}），"
                f"区域响应 {_fmt(mean)}，同区可靠性 {_fmt(rel)}，"
                f"占全图 {float(area) * 100:.1f}%")
    return (f"候选 {item.get('candidate_id')} 覆盖{content}（bbox {bbox}），"
            f"区域响应 {_fmt(mean)}，占全图 {float(area) * 100:.1f}%；"
            "PIM 没有同区可靠性图")


def _image_score_text(token: Optional[dict], tool: str) -> str:
    if not token:
        return ""
    score = token.get("score") or {}
    value = score.get("value")
    band = (score.get("raw_band") or {}).get("label")
    if tool == "probe":
        return f"PROBE 图级分数 {_fmt(value)}" + (f"（{band}档）" if band else "")
    if tool == "trufor":
        return f"TruFor 图级异常分数 {_fmt(value)}" + (
            f"（{score.get('band_note')}）" if score.get("band_note") else "")
    return "PIM 没有图级分数"


class TeacherMLLM:
    name = "sft_evidence60_teacher"
    mode = "teacher_scripted_real_tools"

    def __init__(self, plan: dict, system_prompt: str):
        self.plan = plan
        self.system_prompt = system_prompt
        self._turn = 0
        self._generated = []

    def reset(self):
        self._turn = 0
        self._generated = []

    def call_log(self):
        return list(self._generated)

    def system_prompt_record(self):
        return {"text": self.system_prompt,
                "sha256": _sha(self.system_prompt),
                "chars": len(self.system_prompt)}

    def _record(self, output: str):
        self._turn += 1
        self._generated.append({"turn": self._turn, "output": output})

    def _first_output(self) -> str:
        tool = self.plan["sequence"][0]
        reason = self.plan["first_reason"]
        output = (
            "<planning>\n"
            "Suspected Region: none\n"
            f"Visual Observation: {self.plan['observation']}\n"
            f"Suspected Anomalies: {self.plan['first_suspicion']}\n"
            f"Tool Target & Hypothesis: {reason}\n"
            "</planning>\n"
            f"<call_{tool}></call_{tool}>"
        )
        return output

    def _next_output(self, history: List[dict]) -> str:
        tool = self.plan["sequence"][self._turn]
        previous = self.plan["sequence"][self._turn - 1]
        token = _token_for(history, previous)
        content = self.plan.get("region_content") or "原图中与候选对应的内容"
        evidence_text = _candidate_text(token, previous, content)
        score_text = _image_score_text(token, previous)
        reason = self.plan["next_reasons"][self._turn - 1]
        output = (
            "<planning>\n"
            "Suspected Region: none\n"
            f"Visual Observation: {self.plan['observation']} {score_text}；"
            f"{evidence_text}。\n"
            f"Suspected Anomalies: {self.plan['next_suspicions'][self._turn - 1]}\n"
            f"Tool Target & Hypothesis: {reason}\n"
            "</planning>\n"
            f"<call_{tool}></call_{tool}>"
        )
        return output

    def _target_region(self, history: List[dict]):
        spec = self.plan.get("region") or {}
        if not spec:
            return None
        tool = spec.get("tool")
        token = _token_for(history, tool)
        if not token:
            return None
        wanted = spec.get("bbox")
        best = None
        for item in token.get("candidate_regions") or []:
            if not isinstance(item, dict) or tool not in (item.get("sources") or []):
                continue
            per = (item.get("per_source") or {}).get(tool) or {}
            bbox = per.get("bbox_normalized_1000") or item.get(
                "bbox_normalized_1000")
            if not bbox:
                continue
            iou = _bbox_iou(wanted, bbox) if wanted else 0.0
            score = (iou, -len(token.get("candidate_regions") or []))
            if best is None or iou > best[0]:
                best = (iou, item, per, bbox)
        if best is None:
            return None
        iou, item, per, bbox = best
        if wanted and iou < 0.5:
            return None
        return {
            "tool": tool,
            "candidate_id": item.get("candidate_id"),
            "bbox": bbox,
            "evidence_id": token.get("evidence_id"),
            "mean_response": per.get("mean_response") or item.get("mean_response"),
            "reliability": per.get("reliability") if tool == "trufor" else None,
            "area_fraction": per.get("area_fraction") or item.get("area_fraction"),
            "content": spec.get("content") or self.plan.get("region_content"),
        }

    def _final_output(self, history: List[dict], revision: bool = False) -> str:
        target = self.plan["target"]
        evidence_ids = []
        pieces = []
        for tool in self.plan["sequence"]:
            token = _token_for(history, tool)
            if token and token.get("evidence_id"):
                evidence_ids.append(token["evidence_id"])
            pieces.append(
                f"{_image_score_text(token, tool)}；"
                f"{_candidate_text(token, tool, self.plan.get('region_content') or '候选内容')}。")
        region = None
        if target.get("local_manipulation") == "Tampered":
            region = self._target_region(history)
            if region is None:
                raise RuntimeError(
                    f"{self.plan['sample_id']}: target Tampered but no matching "
                    "expert candidate")
        local = target["local_manipulation"]
        verdict = target["verdict"]
        certainty = target.get("certainty")
        if local == "Tampered" and verdict != "Fake":
            raise RuntimeError(f"{self.plan['sample_id']}: inconsistent target")
        if local == "Tampered":
            reason = self.plan["region_reason"].format(
                content=region["content"],
                bbox=region["bbox"],
                response=_fmt(region.get("mean_response")),
                reliability=_fmt(region.get("reliability")))
            regions = [{
                "bbox": region["bbox"],
                "reason": reason,
                "evidence": ([region["evidence_id"]]
                             if region.get("evidence_id") else []),
            }]
            local_text = (f"局部 {local}：{reason}。")
        elif local == "Not tampered":
            regions = []
            local_text = f"局部 {local}：{self.plan['local_exclusion']}"
        else:
            regions = []
            local_text = f"局部 {local}：{self.plan['local_uncertainty']}"

        overall_text = self.plan["overall_reason"]
        report = self.plan["report"]
        synthesis = (
            f"{overall_text} 已实际执行 {', '.join(self.plan['sequence'])}；"
            f"{' '.join(pieces)} {local_text} 剩余不确定性："
            f"{self.plan.get('remaining_uncertainty', '无额外未测工具。')}"
        )
        if revision:
            synthesis += " 复核后维持同一结论，理由仍只引用已投递的真实证据。"
        payload = {
            "verdict": verdict,
            "local_manipulation": local,
            "suspicious_regions": regions,
            "certainty": certainty,
            "primary_evidence": evidence_ids,
            "synthesis": synthesis,
            "report": report,
        }
        reasoning = (
            f"逐项证据：{' '.join(pieces)} {local_text} "
            f"总体判断：{overall_text} "
            f"结论：{verdict}/{local}。"
        )
        if revision:
            reasoning += " 复核反馈已纳入；未新增专家调用，标签由证据支持。"
        return (f"<reasoning>\n{reasoning}\n</reasoning>\n"
                f"<verdict>{json.dumps(payload, ensure_ascii=False)}</verdict>")

    def generate(self, image_path: str, history: List[dict]) -> str:
        sequence = self.plan["sequence"]
        if self._turn < len(sequence):
            output = self._first_output() if self._turn == 0 else self._next_output(history)
            self._record(output)
            return output
        # A LAST CHECK / final-validation rewrite may ask for one more answer.
        output = self._final_output(history, revision=self._turn > len(sequence))
        self._record(output)
        return output


def _install_baseline_local_hint(fsm):
    """Reduce the controller's local return to its §14.115 wording.

    §14.125's reliability regimes and §14.124's three spatial levels belong to
    the later experimental prompts, not to this training baseline.  Candidate
    statistics and the same-region/own-candidate logic are kept because they
    existed in §14.115.
    """
    original = fsm._deep_local_evidence_note

    def baseline_note(evidence_chain, source):
        result = original(evidence_chain, source)
        if not result:
            return result
        note = result.get("note") or ""
        marker = "分档只解释专家证据，不是标签。"
        if marker in note:
            head = note.split(marker)[0]
            note = (
                head + marker
                + "候选由你结合原图和本区域证据自行判断；若采纳局部 Tampered，"
                  "在 suspicious_regions 写清 bbox、原图内容和对应 evidence_id；"
                  "若排除，说明原图中与该热区位置和形状相符的具体结构。]")
            result = dict(result)
            result["note"] = note
        return result

    fsm._deep_local_evidence_note = baseline_note


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--plans", type=Path,
                        default=ROOT / "sft_data/sft_evidence60_20261212/plans.json")
    parser.add_argument("--out", type=Path,
                        default=ROOT / "sft_data/sft_evidence60_20261212/trajectories")
    parser.add_argument("--cache-dir", type=Path, default=None)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()
    if args.device.startswith("cuda") and os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("GPU 未授权：设置 FORENSIC_ALLOW_GPU=1")

    os.environ["FORENSIC_LOCAL_CONTEXT_MARGIN"] = "0"
    os.environ.setdefault("FORENSIC_VISIBLE_ARTIFACT_PATHS", "basename")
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

    baseline_prompt = BASELINE_PROMPT.read_text(encoding="utf-8")
    prompt_hash = _sha(baseline_prompt)
    if prompt_hash[:16] != BASELINE_PROMPT_SHA16:
        raise SystemExit(
            f"baseline prompt hash {prompt_hash[:16]} != {BASELINE_PROMPT_SHA16}")
    plans = _load(args.plans)
    rows = plans["samples"] if isinstance(plans, dict) else plans
    if args.limit:
        rows = rows[:args.limit]
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / "traces").mkdir(exist_ok=True)
    (out / "prompt_deep.txt").write_text(baseline_prompt, encoding="utf-8")

    cache = (args.cache_dir.resolve() if args.cache_dir
             else (ROOT / "sft_data/sft_evidence60_20261212/evidence"))
    cache.mkdir(parents=True, exist_ok=True)
    os.environ["TRUFOR_RESULTS"] = str(cache / "trufor_raw")
    os.environ["PIM_RESULTS"] = str(cache / "pim_raw")

    from experts.pim import PIMExpert
    from experts.probe_dino import ProbeDinoExpert
    from experts.trufor import TruForExpert
    from state_machine.controller import ForensicStateMachine
    from utils.logger import SessionLogger

    experts = {
        "probe_dino_expert": ProbeDinoExpert(device=args.device),
        "trufor_expert": TruForExpert(device=args.device),
        "pim_expert": PIMExpert(device=args.device),
    }
    for name, expert in experts.items():
        reason = expert.unavailable_reason()
        if reason:
            raise SystemExit(f"{name} unavailable: {reason}")

    records, failures = [], []
    started = time.time()
    for index, plan in enumerate(rows, 1):
        sid = plan["sample_id"]
        logger = SessionLogger(sft_dir=str(out / "traces"))
        client = TeacherMLLM(plan, baseline_prompt)
        fsm = ForensicStateMachine(
            client, experts, logger=logger, request_mode="deep",
            last_check=True, candidate_exclusion=True)
        _install_baseline_local_hint(fsm)
        t0 = time.perf_counter()
        try:
            result = fsm.run(str(ROOT / plan["path"]),
                             ground_truth=plan["ground_truth"])
            elapsed = time.perf_counter() - t0
            trace_path = Path(result["sft_data_path"])
            trace = _load(trace_path)
            verdict = result.get("final_verdict") or {}
            chain = result.get("evidence_chain") or []
            executed = [
                token.get("call_id") or token.get("source")
                for token in chain
            ]
            if executed != plan["sequence"]:
                raise RuntimeError(
                    f"executed {executed} != planned {plan['sequence']}")
            for key in ("verdict", "local_manipulation"):
                if verdict.get(key) != plan["target"][key]:
                    raise RuntimeError(
                        f"final {key}={verdict.get(key)!r} != target "
                        f"{plan['target'][key]!r}")
            regions = verdict.get("suspicious_regions") or []
            if plan["target"]["local_manipulation"] == "Tampered":
                if not regions:
                    raise RuntimeError("target Tampered but no suspicious_regions")
                wanted = plan["region"]["bbox"]
                if _bbox_iou(regions[0].get("bbox"), wanted) < 0.5:
                    raise RuntimeError(
                        f"suspicious region {regions[0].get('bbox')} does not "
                        f"match planned {wanted}")
            if result.get("halting_reason") != "model_concluded":
                raise RuntimeError(f"halting reason {result.get('halting_reason')}")
            meta = trace.get("metadata") or {}
            if meta.get("failed_experts") or meta.get("failed_tool_calls"):
                raise RuntimeError("expert failure present")
            if verdict.get("verdict_validation_failed"):
                raise RuntimeError("final validation failed")
            record = {
                "record_schema": "sft_evidence60_trajectory/1",
                "sample_id": sid,
                "dataset": plan["dataset"],
                "group": plan["group"],
                "ground_truth": plan["ground_truth"],
                "task_truth": {
                    "whole_image_generation": plan["whole_image_generation"],
                    "local_manipulation": plan["local_manipulation"],
                },
                "target": plan["target"],
                "capabilities": plan.get("capabilities") or [],
                "selection_reason": plan.get("selection_reason"),
                "provenance": plan.get("provenance") or {},
                "path": plan["path"],
                "source_path": plan.get("source_path"),
                "mask_path": plan.get("mask_path"),
                "first_tool": plan["sequence"][0],
                "call_order": plan["sequence"],
                "executed_calls": executed,
                "evidence_ids": [t.get("evidence_id") for t in chain],
                "verdict": verdict.get("verdict"),
                "local_manipulation": verdict.get("local_manipulation"),
                "certainty": verdict.get("certainty"),
                "suspicious_regions": verdict.get("suspicious_regions"),
                "primary_evidence": verdict.get("primary_evidence"),
                "synthesis": verdict.get("synthesis"),
                "report": verdict.get("report"),
                "evidence": chain,
                "expert_calls": result.get("expert_call_count"),
                "model_turns": result.get("model_turn_count"),
                "last_check_checks": (verdict.get("last_check_checks")
                                      or meta.get("last_check_checks") or []),
                "verdict_validation": verdict.get("verdict_validation"),
                "verdict_validation_failed": verdict.get(
                    "verdict_validation_failed"),
                "trace_path": str(trace_path.relative_to(ROOT)),
                "assistant_source": "teacher_scripted_real_tools",
                "raw_model_output": None,
                "raw_model_note": (
                    "No Base-model turn is used as supervision. The teacher "
                    "text is human/script constructed; all tool outputs, tokens, "
                    "images and controller checks are real runtime output."),
                "elapsed_s": round(elapsed, 2),
                "system_prompt_sha16": prompt_hash[:16],
                "system_prompt_chars": len(baseline_prompt),
                "context_margin": 0.0,
            }
            records.append(record)
            print(f"[{index}/{len(rows)}] {sid} "
                  f"{record['verdict']}/{record['local_manipulation']} "
                  f"calls={executed} {elapsed:.1f}s", flush=True)
        except Exception as exc:
            elapsed = time.perf_counter() - t0
            failures.append({
                "sample_id": sid,
                "error": f"{type(exc).__name__}: {exc}",
                "elapsed_s": round(elapsed, 2),
            })
            print(f"[{index}/{len(rows)}] {sid} FAILED: {exc}", flush=True)
        finally:
            try:
                import torch
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
            except Exception:
                pass

    (out / "records.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "failures.json").write_text(
        json.dumps(failures, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (out / "records.jsonl").open("w", encoding="utf-8") as handle:
        for row in records:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    (out / "run_meta.json").write_text(json.dumps({
        "schema": "sft_evidence60_trajectory/1",
        "started_at": datetime.fromtimestamp(started).isoformat(timespec="seconds"),
        "finished_at": datetime.now().isoformat(timespec="seconds"),
        "n": len(records),
        "failed": len(failures),
        "system_prompt": {
            "path": str(BASELINE_PROMPT.relative_to(ROOT)),
            "sha256": prompt_hash,
            "chars": len(baseline_prompt),
            "sha16": prompt_hash[:16],
        },
        "tools": ["probe", "trufor", "pim"],
        "request_mode": "deep",
        "first_look": False,
        "last_check": True,
        "candidate_exclusion": True,
        "context_margin": 0.0,
        "assistant_source": "teacher_scripted_real_tools",
        "expert_cache": str(cache),
        "elapsed_s": round(time.time() - started, 1),
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "config.json").write_text(json.dumps({
        "schema": "sft_evidence60_config/1",
        "baseline": "§14.115",
        "system_prompt_file": str(BASELINE_PROMPT.relative_to(ROOT)),
        "system_prompt_sha16": prompt_hash[:16],
        "model": "Qwen/Qwen3-VL-8B-Instruct@0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
        "decoding": "greedy/non-thinking (not used: teacher scripted)",
        "tools": ["probe", "trufor", "pim"],
        "first_look": False,
        "last_check": True,
        "candidate_exclusion": True,
        "context_margin": 0.0,
        "changes_vs_14_115": [
            "candidate-anchored visual crop retained (§14.123/§14.124 fix)",
            "final verdict consistency validation retained (§14.121)",
            "stable basename evidence paths retained (§14.117)",
            "§14.124 25% context and §14.125 reliability regimes not used",
            "teacher scripted assistant text; real tools/evidence/controller",
        ],
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"done: {out} ({len(records)} records, {len(failures)} failures)")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
