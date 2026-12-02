#!/usr/bin/env python3
"""Replay 65749 through the original LoRA and ask one explicit clarification.

The eval10 LoRA trace contains two mutually inconsistent statements: it says
PIM is needed for a closer look, then says PIM cannot add a stronger criterion,
and finally emits a verdict instead of calling PIM.  This script does not
re-run the whole controller.  It loads the same trace prefix (the same
PROBE -> TruFor evidence and the same real tool images), replays the original
assistant turn, appends the original turn plus one clarification, and records
what the model does when forced to choose one action.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))

TRACE = (ROOT / "sft_data/sft_deep_local_20261202/trufor_region_20261202/"
         "eval10/new_lora/traces/forensic_sft_session_20261202_163716_65749.json")
ADAPTER = (ROOT / "sft_data/sft_deep_local_20261202/trufor_region_20261202/"
           "train_lora_160/adapter")
OUT = (ROOT / "sft_data/sft_deep_local_20261202/trufor_region_20261202/"
       "diagnostics_14_45/65749_clarify")

CLARIFICATION = (
    "[System: 澄清：你刚才同时写了“需要 PIM 复核”和“PIM 不会补出更强判据”，"
    "但最后直接提交了 verdict。请只做一个明确选择："
    "如果 PIM 的结果会影响局部分项，就只输出一个 <call_pim>，不要同时给 verdict；"
    "如果你仍要结案，就说明为什么在已有证据下可以保留局部 Uncertain。"
    "不要重复两种互相矛盾的说法。]"
)

KNOWN_TOOLS = ("probe", "trufor", "pim")


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _last_assistant_index(conversation: list[dict]) -> int:
    for index in range(len(conversation) - 1, -1, -1):
        if conversation[index].get("from") == "gpt":
            return index
    raise SystemExit("trace has no assistant turn")


def _parse(text: str) -> dict:
    from utils.parser import Parser

    action = Parser.protocol_action(text, KNOWN_TOOLS)
    verdict = Parser.parse_verdict(text)
    return {
        "action": action,
        "verdict": verdict,
        "calls": action["calls"],
        "violation": action["violation"],
        "has_verdict_tag": Parser.has_verdict(text),
    }


def _controller_basis(trace: dict) -> dict:
    meta = trace.get("metadata") or {}
    verdict = trace.get("final_verdict") or {}
    preclose = meta.get("preclose_checks") or []
    return {
        "halting_policy": "v3",
        "halting_reason": meta.get("halting_reason"),
        "policy_reason": meta.get("policy_reason"),
        "policy_reasons": meta.get("policy_reasons"),
        "conclusion_source": meta.get("conclusion_source"),
        "conclusion_verdict_parse": meta.get("conclusion_verdict_parse"),
        "verdict_status": meta.get("verdict_status"),
        "model_turns": meta.get("model_turn_count"),
        "expert_calls": meta.get("expert_call_count"),
        "preclose_checks": preclose,
        "last_check": meta.get("last_check"),
        "accepted_fields": {
            "verdict": verdict.get("verdict"),
            "label_legal": verdict.get("verdict") in ("Real", "Fake", "Uncertain"),
            "report_nonempty": bool(str(verdict.get("report") or "").strip()),
        },
        "why_no_closing_check": (
            "v3 在 candidate verdict 合法且 report 非空时直接采纳 "
            "(controller.py:1116-1124)；深判的 closing-gap 检查只在 "
            "request_mode=fast 或 last_check=True 时运行 "
            "(controller.py:1195-1203)，本会话 last_check=false。"
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--trace", type=Path, default=TRACE)
    parser.add_argument("--adapter", type=Path, default=ADAPTER)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("GPU 未授权：设置 FORENSIC_ALLOW_GPU=1")

    trace = _load(args.trace)
    conversation = trace["conversations"]
    target_index = _last_assistant_index(conversation)
    original_output = conversation[target_index]["value"]
    prefix = conversation[:target_index]
    image_path = trace["image_path"]
    system_prompt = ((trace.get("metadata") or {}).get("system_prompt") or {}).get("text")
    if not system_prompt:
        raise SystemExit("trace metadata has no system_prompt text")
    if not Path(image_path).exists():
        raise SystemExit(f"image missing: {image_path}")

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    from mllm.qwen3_client import Qwen3VLClient

    client = Qwen3VLClient(
        system_prompt=system_prompt,
        inference_mode="non-thinking",
        do_sample=False,
        temperature=0.0,
        local_files_only=True,
        adapter_path=str(args.adapter.resolve()),
        max_new_tokens=1024,
    )
    client.reset()
    replayed = client.generate(image_path, prefix)
    replay_parse = _parse(replayed)

    clarified_history = list(prefix) + [
        {"from": "gpt", "value": replayed},
        {"from": "user", "value": CLARIFICATION},
    ]
    clarified = client.generate(image_path, clarified_history)
    clarified_parse = _parse(clarified)

    result = {
        "schema": "65749_clarification/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "sample_id": "val__autosplice__65749__authentic__q95",
        "trace": str(args.trace.resolve().relative_to(ROOT)),
        "adapter": str(args.adapter.resolve().relative_to(ROOT)),
        "image_path": str(Path(image_path).resolve().relative_to(ROOT)),
        "system_prompt_sha256": hashlib.sha256(
            system_prompt.encode("utf-8")).hexdigest()[:16],
        "prefix_turns": len(prefix),
        "prefix_ends_with": {
            "from": prefix[-1].get("from"),
            "value": prefix[-1].get("value", "")[:300],
        },
        "original": {
            "assistant_index": target_index,
            "raw_output": original_output,
            "parsed": _parse(original_output),
            "controller": _controller_basis(trace),
        },
        "replay": {
            "raw_output": replayed,
            "parsed": replay_parse,
            "matches_original": replayed.strip() == original_output.strip(),
            "model_calls": client.call_log(),
        },
        "clarification": {
            "prompt": CLARIFICATION,
            "raw_output": clarified,
            "parsed": clarified_parse,
            "model_calls": client.call_log()[-1:],
        },
        "decision": {
            "clarified_action": (
                "pim" if any(name == "pim" for name, _ in clarified_parse["calls"])
                else ("verdict" if clarified_parse["has_verdict_tag"] else "other")
            ),
            "clarified_local": (clarified_parse["verdict"] or {}).get(
                "local_manipulation"),
            "kept_uncertain": (clarified_parse["verdict"] or {}).get(
                "local_manipulation") == "Uncertain",
        },
    }
    (out / "result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "original_output.txt").write_text(original_output + "\n", encoding="utf-8")
    (out / "replayed_output.txt").write_text(replayed + "\n", encoding="utf-8")
    (out / "clarified_output.txt").write_text(clarified + "\n", encoding="utf-8")
    (out / "clarification_prompt.txt").write_text(CLARIFICATION + "\n", encoding="utf-8")

    print(json.dumps({
        "replay_matches_original": result["replay"]["matches_original"],
        "original_action": result["original"]["parsed"]["calls"],
        "original_verdict": (result["original"]["parsed"]["verdict"] or {}).get(
            "local_manipulation"),
        "clarified_action": result["decision"]["clarified_action"],
        "clarified_local": result["decision"]["clarified_local"],
        "clarified_has_verdict": clarified_parse["has_verdict_tag"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
