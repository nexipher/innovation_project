#!/usr/bin/env python3
"""Run the 10 blind pairs with four overlapping local views in the first turn.

Control is the existing §14.14 Base `fast_run` (one original image).  This
experiment adds four crops (2x2, 60% side, 20% overlap) to the same first user
turn.  The crops are input-only: experts, controller, thresholds and cache are
the Base set.  Masks and pairing are used only after the run for scoring.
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

from PIL import Image

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))

REVIEW = ROOT / "sft_data/autosplice_visible_fast_20261201/review"
SELECTED = ROOT / "sft_data/autosplice_visible_fast_20261201/annotation_check/selected_for_fast.json"
OUT = ROOT / "sft_data/autosplice_visible_fast_20261201/local_views_run"
TRUFOR_CACHE = ROOT / "sft_data/autosplice_visible_fast_20261201/fast_run/trufor_raw"


class LocalViewQwen3VLClient:
    """Qwen3 client that keeps a first user turn with four view images.

    The controller starts with an empty history, so the experiment client
    prepends the initial user turn on every generate call after reset.  It is
    not a controller/prompt-policy change; the same fast system prompt is used.
    """

    def __new__(cls, *args, **kwargs):
        # Defined as a thin wrapper so the import stays lazy until CUDA is available.
        from mllm.qwen3_client import Qwen3VLClient

        class _Client(Qwen3VLClient):
            def __init__(self, initial_value, view_paths, **kw):
                super().__init__(**kw)
                self._initial_value = initial_value
                self._view_paths = list(view_paths)
                self._prefix = None
                self.first_input_stats = None
                self.first_prompt_text = None

            def reset(self):
                super().reset()
                self._prefix = None
                self.first_input_stats = None
                self.first_prompt_text = None

            def generate(self, image_path, history):
                if self._prefix is None:
                    self._prefix = [{
                        "from": "user",
                        "value": self._initial_value,
                        "image_paths": self._view_paths,
                    }]
                output = super().generate(image_path, self._prefix + list(history))
                if self.first_input_stats is None:
                    self.first_input_stats = dict(self.last_input_stats or {})
                    self.first_prompt_text = self.last_prompt_text
                return output

        return _Client(*args, **kwargs)


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _crop_views(image_path: Path, out_dir: Path):
    image = Image.open(image_path).convert("RGB")
    w, h = image.size
    cw, ch = round(0.60 * w), round(0.60 * h)
    boxes = [
        (0, 0, cw, ch),
        (w - cw, 0, w, ch),
        (0, h - ch, cw, h),
        (w - cw, h - ch, w, h),
    ]
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for i, box in enumerate(boxes, 1):
        path = out_dir / f"view_{i}.png"
        image.crop(box).save(path)
        paths.append(str(path.relative_to(ROOT)))
    return {
        "image_size": [w, h],
        "crop_size": [cw, ch],
        "overlap": [round(2 * cw - w, 3), round(2 * ch - h, 3)],
        "boxes_xyxy": [list(box) for box in boxes],
        "paths": paths,
    }


def _build_inputs():
    manifest = _load(REVIEW / "manifest.json")
    selected = _load(SELECTED)
    order = {row["review_id"]: row for row in manifest["part1_order"]}
    candidates = {row["source_id"]: row for row in manifest["candidates"]}
    inputs = []
    for item in selected:
        entry = order[item["review_id"]]
        c = candidates[entry["source_id"]]
        common = {
            "source_id": c["source_id"], "variant": c["variant"],
            "mask_path": c["mask_path"], "mask_bbox_xyxy": c["mask_bbox_xyxy"],
        }
        inputs.append({**common, "sample_id": f"{c['source_id']}_{c['variant']}__edited",
                       "class": "edited", "ground_truth": "Fake",
                       "path": c["edited_path"]})
        inputs.append({**common, "sample_id": f"{c['source_id']}_{c['variant']}__original",
                       "class": "original", "ground_truth": "Real",
                       "path": c["original_path"]})
    return inputs


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    out = args.out.resolve()
    if (out / "records.json").exists():
        raise SystemExit(f"records already exist: {out}")
    if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("GPU 未授权：设置 FORENSIC_ALLOW_GPU=1")
    os.environ.setdefault(
        "PROBE_WEIGHTS",
        "/root/autodl-tmp/third_party/probe/DINOv2_best_model_step_34999.pth")
    os.environ.setdefault("TRUFOR_HOME", "/root/autodl-tmp/third_party/TruFor")
    os.environ.setdefault("TRUFOR_PYTHON", "/root/miniconda3/bin/python")
    os.environ.setdefault("NO_ALBUMENTATIONS_UPDATE", "1")
    os.environ["TRUFOR_RESULTS"] = str(TRUFOR_CACHE)
    (out / "prompts").mkdir(parents=True, exist_ok=True)
    (out / "views").mkdir(parents=True, exist_ok=True)

    from experts.probe_dino import ProbeDinoExpert
    from experts.trufor import TruForExpert
    from mllm.message_builder import build_forensic_prompt
    from state_machine.controller import ForensicStateMachine
    from utils.logger import SessionLogger

    rows = _build_inputs()
    if len(rows) != 20:
        raise SystemExit(f"expected 20 images, got {len(rows)}")
    system_prompt = build_forensic_prompt(
        ("probe", "trufor"), request_mode="fast", fast_first_look=False)
    experts = {
        "probe_dino_expert": ProbeDinoExpert(device="cuda"),
        "trufor_expert": TruForExpert(device="cuda"),
    }
    for name, expert in experts.items():
        reason = expert.unavailable_reason()
        if reason:
            raise SystemExit(f"{name} unavailable: {reason}")
    records = []
    for index, item in enumerate(rows, 1):
        sid = item["sample_id"]
        view_info = _crop_views(ROOT / item["path"], out / "views" / sid)
        initial = (
            "<image>\n请快速判断这张图像总体上更可能为 Real 还是 Fake。只回答总体结论和一句依据；"
            "证据充分就结案，有疑点再补测。\n"
            "同一原图的 4 个局部视图按左上、右上、左下、右下附在后面；每块约覆盖原图 "
            "60%×60%，相邻块约有 20% 重叠。局部视图只提供细节，所有 Suspected Region "
            "和 call 的 bbox 仍使用原图归一化 [ymin, xmin, ymax, xmax]（0–1000），"
            "不要使用局部视图坐标。发现具体疑点时标出原图区域并自主选择首个工具；"
            "看不出具体异常写 none。"
        )
        client = LocalViewQwen3VLClient(
            initial, view_info["paths"], system_prompt=system_prompt,
            inference_mode="non-thinking", do_sample=False,
            temperature=0.0, local_files_only=True, adapter_path=None,
        )
        logger = SessionLogger(sft_dir=str(out / "traces"))
        fsm = ForensicStateMachine(client, experts, logger=logger,
                                   request_mode="fast", fast_real_guard=False)
        started = time.perf_counter()
        result = fsm.run(str(ROOT / item["path"]), ground_truth=item["ground_truth"])
        elapsed = round(time.perf_counter() - started, 2)
        trace_path = Path(result["sft_data_path"]).resolve()
        trace = _load(trace_path)
        verdict = result.get("final_verdict") or {}
        stats = client.first_input_stats or {}
        if stats.get("pil_images_attached") != 5:
            raise SystemExit(f"{sid}: expected 5 images, got {stats}")
        prompt_text = client.first_prompt_text or ""
        prompt_path = out / "prompts" / f"{sid}.txt"
        prompt_path.write_text(prompt_text, encoding="utf-8")
        executed_order = [t.get("call_id") or t.get("source")
                          for t in (result.get("evidence_chain") or [])]
        record = {
            **item,
            **view_info,
            "view_paths": view_info["paths"],
            "first_input_stats": stats,
            "first_prompt_sha256": hashlib.sha256(prompt_text.encode()).hexdigest(),
            "first_prompt_path": str(prompt_path.relative_to(ROOT)),
            "verdict": verdict.get("verdict"),
            "report": verdict.get("report"),
            "expert_calls": result.get("expert_call_count"),
            "model_turns": result.get("model_turn_count"),
            "first_tool": executed_order[0] if executed_order else None,
            "direct_local_call": bool(executed_order and executed_order[0] == "trufor"),
            "executed_order": executed_order,
            "elapsed_s": elapsed,
            "trace_path": str(trace_path.relative_to(ROOT)),
        }
        records.append(record)
        print(f"[{index}/20] {sid} verdict={record['verdict']} "
              f"calls={record['executed_order']} images={stats.get('pil_images_attached')} "
              f"{elapsed:.1f}s", flush=True)
    (out / "records.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "run_meta.json").write_text(json.dumps({
        "schema": "autosplice_local_views_run/1",
        "started_at": datetime.now().isoformat(timespec="seconds"),
        "model": "Qwen3-VL-8B-Instruct",
        "request_mode": "fast",
        "fast_first_look": False,
        "tools": ["probe", "trufor"],
        "crop_rule": "2x2, 60% side, 20% overlap, original-normalized boxes",
        "n": len(records),
        "trufor_results": str(TRUFOR_CACHE.relative_to(ROOT)),
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"done: {out}")


if __name__ == "__main__":
    main()
