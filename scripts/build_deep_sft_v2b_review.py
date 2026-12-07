#!/usr/bin/env python3
"""Build the static review entry and candidate list for the §14.101 v2 set.

Reads the completed ``records.json`` produced by ``run_deep_sft_v2.py`` and
copies the original image, mask and tool maps into a self-contained
``review_platform_v2b``.  The review page reuses the existing static app; only
``review_data.js`` is new.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUN = ROOT / "sft_data/deep_sft_v2b_20261207"
OUT = RUN / "review_platform_v2b"
ASSETS = OUT / "assets"
TRACES = OUT / "traces"
OLD = ROOT / "sft_data/deep_evidence_sft_20261206/review_platform"

CLASS_LABELS = {
    "low_probe_reliable_local": "极低 PROBE + 可靠局部",
    "coordinate_pim_primary": "坐标修正 / PIM 主定位",
    "coordinate_fix": "坐标修正",
    "direct_close_after_coordinate_fix": "单专家结案 / 坐标修正",
    "pim_call_for_reliability": "同区补测 / 可靠性",
    "watermark_content_contrast": "水印 vs 内容编辑",
    "watermark_non_content": "水印非内容结构",
    "high_probe_unedited_generated": "高 PROBE 未编辑生成图",
    "high_probe_edited_local_uncertain": "高 PROBE 编辑图 / 局部 Uncertain",
    "real_low_probe_local_clean": "低 PROBE 局部干净 → Real",
    "uncertain_local_reliability": "局部高响应 / 可靠性疑点 → Uncertain",
    "pim_call_for_reliability": "同区补测 / 可靠性",
}


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def copy_file(src: Path, dest: Path) -> str | None:
    if not src.exists() or not src.is_file():
        return None
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)
    return str(dest.relative_to(OUT))


def normalise_turn(value: str, sender: str) -> dict:
    text = value or ""
    stripped = text.strip()
    if sender == "user" and stripped.startswith("{"):
        try:
            payload = json.loads(stripped)
        except json.JSONDecodeError:
            payload = None
        if isinstance(payload, dict):
            return {"from": sender, "kind": "evidence", "text": text,
                    "evidence": payload,
                    "tool": str(payload.get("expert") or "").split("_")[0]}
    if stripped.startswith("[System:"):
        return {"from": sender, "kind": "system", "text": text}
    if stripped.startswith("<image>"):
        return {"from": sender, "kind": "image", "text": text}
    return {"from": sender, "kind": "text", "text": text}


def parse_verdict(text: str) -> dict:
    match = re.search(r"<verdict>\s*(\{.*\})\s*</verdict>", text, re.S)
    return json.loads(match.group(1)) if match else {}


def evidence_summary(record: dict) -> dict:
    out = {}
    for token in record.get("evidence") or []:
        name = str(token.get("expert") or "").split("_")[0]
        if name not in ("probe", "trufor", "pim"):
            continue
        stats = token.get("map_stats") or {}
        bbox = None
        for region in (token.get("candidate_regions") or []):
            if isinstance(region, dict) and region.get("bbox_normalized_1000"):
                bbox = region["bbox_normalized_1000"]
                break
        out[name] = {
            "score": token.get("raw_metric"),
            "bbox": bbox,
            "mean_response": None,
            "reliability": None,
            "candidate_count": len(token.get("candidate_regions") or []),
            "anomaly_peak": stats.get("anomaly_peak"),
            "peak_normalized_1000": stats.get("anomaly_peak_normalized_1000"),
            "high_response_fraction": stats.get("high_response_fraction"),
            "confidence_mean": stats.get("confidence_mean"),
            "low_confidence_fraction": stats.get("low_confidence_fraction"),
        }
    return out


def copy_assets(record: dict, sample: dict, trace: dict) -> tuple[dict, list[str]]:
    sid = record["sample_id"]
    base = ASSETS / sid
    missing = []
    image = ROOT / record["path"]
    original = copy_file(image, base / ("original" + image.suffix.lower()))
    if original is None:
        missing.append("原图缺失")
    mask = None
    mask_status = "not_applicable"
    if record.get("mask_path"):
        mask_src = ROOT / record["mask_path"]
        mask = copy_file(mask_src, base / "mask.png")
        mask_status = "available" if mask else "missing"
        if mask is None:
            missing.append("掩码缺失")
    tools = {}
    for token in trace.get("evidence_chain") or []:
        name = str(token.get("source") or "").split("_")[0]
        if name not in ("probe", "trufor", "pim"):
            continue
        artifacts = token.get("visual_artifacts") or {}
        entry = {"anomaly": None, "confidence": None, "region": None}
        if isinstance(artifacts, list):
            for index, src in enumerate(artifacts):
                key = ("anomaly" if index == 0 else
                       "confidence" if index == 1 else "region")
                if isinstance(src, str):
                    entry[key] = copy_file(ROOT / src,
                                           base / f"{name}_{key}.png")
        elif isinstance(artifacts, dict):
            for src_key, key in (("anomaly_map", "anomaly"),
                                 ("confidence_map", "confidence"),
                                 ("original_crop", "region")):
                src = artifacts.get(src_key)
                if isinstance(src, str):
                    entry[key] = copy_file(ROOT / src,
                                           base / f"{name}_{key}.png")
        tools[name] = entry
    trace_copy = copy_file(ROOT / record["trajectory_path"],
                           TRACES / f"{sid}.json")
    if trace_copy is None:
        missing.append("轨迹缺失")
    return {
        "original": original,
        "mask": mask,
        "mask_status": mask_status,
        "tools": tools,
        "offline_trufor": None,
        "trace": trace_copy,
        "missing": missing,
    }, missing


def main() -> int:
    records = load(RUN / "records.json")
    manifest = {row["sample_id"]: row
                for row in load(RUN / "manifest.json")["samples"]}
    OUT.mkdir(parents=True, exist_ok=True)
    ASSETS.mkdir(exist_ok=True)
    TRACES.mkdir(exist_ok=True)
    for name in ("index.html", "app.js", "styles.css"):
        src = OLD / name
        if src.exists():
            shutil.copy2(src, OUT / name)
    candidates = []
    rows = []
    for index, record in enumerate(records, 1):
        sid = record["sample_id"]
        sample = manifest[sid]
        trace = load(ROOT / record["trajectory_path"])
        conversations = trace.get("conversations") or []
        assistant_indices = [i for i, turn in enumerate(conversations)
                             if turn.get("from") == "gpt"]
        target_index = assistant_indices[-1]
        target_text = conversations[target_index].get("value") or ""
        target_verdict = parse_verdict(target_text)
        before = [normalise_turn(turn.get("value") or "", turn.get("from"))
                  for turn in conversations[:target_index]]
        assets, missing = copy_assets(record, sample, trace)
        category = sample.get("category") or "candidate"
        new_ids = {
            "autosplice__60480__authentic__q95",
            "autosplice__44608__authentic__q95",
            "autosplice__65547__authentic__q95",
            "autosplice__52769__authentic__q95",
        }
        change_type = ("new" if sid.startswith(("mnw__", "wm_")) or sid in new_ids
                       else "reuse" if sid == "autosplice__54029__1__q95"
                       else "rewrite")
        reason = sample.get("selection_note") or ""
        candidates.append({
            "sample_id": sid,
            "class": category,
            "class_label": CLASS_LABELS.get(category, category),
            "dataset": ("ControlledWatermark" if sid.startswith("wm_")
                        else "MNW" if sid.startswith("mnw__")
                        else "AutoSplice"),
            "source_id": (sid.split("__")[1] if sid.startswith("autosplice__")
                          else sid),
            "truth": {
                "overall": record.get("ground_truth"),
                "source_whole": sample.get("task_truth", {}).get(
                    "whole_image_generation"),
                "local": sample.get("task_truth", {}).get(
                    "local_manipulation"),
            },
            "controller_whole": record.get("whole_image_generation"),
            "target_id": sid,
            "target_action": "verdict",
            "target_kind": "final",
            "target_provenance": change_type,
            "change_type": change_type,
            "reason": reason,
            "target_text": target_text,
            "target_verdict": target_verdict,
            "target_assistant_index": len(assistant_indices) - 1,
            "conversations": [normalise_turn(turn.get("value") or "",
                                              turn.get("from"))
                              for turn in conversations],
            "raw_conversations": [{"from": turn.get("from"),
                                    "value": turn.get("value") or ""}
                                   for turn in conversations],
            "before": before,
            "image_path": record.get("path"),
            "source_image": sample.get("source_path") or record.get("path"),
            "source_trace": record.get("trajectory_path"),
            "evidence_summary": evidence_summary(record),
            "assets": assets,
            "offline": {
                "post_target": [],
                "final_verdict": trace.get("final_verdict"),
                "note": "v2 轨迹；目标轮之后的补测无。",
            },
            "missing": missing,
            "controlled_watermark": bool(sample.get("controlled_watermark")),
        })
        rows.append({
            "index": index,
            "target_id": sid,
            "target_action": "verdict",
            "change_type": change_type,
            "category": category,
            "class_label": CLASS_LABELS.get(category, category),
            "sample_id": sid,
            "truth": record.get("ground_truth"),
            "verdict": target_verdict.get("verdict"),
            "local": target_verdict.get("local_manipulation"),
            "reason": reason,
            "trace": record.get("trajectory_path"),
        })

    # 60430 has a second, independent supervised target: the PIM call after
    # the TruFor return.  Its input stops before any PIM output exists.
    call_sid = "autosplice__60430__1__q95"
    call_record = next(r for r in records if r["sample_id"] == call_sid)
    call_sample = manifest[call_sid]
    call_trace = load(ROOT / call_record["trajectory_path"])
    call_conversations = call_trace.get("conversations") or []
    call_assistant_indices = [i for i, turn in enumerate(call_conversations)
                              if turn.get("from") == "gpt"]
    call_index = next(i for i in call_assistant_indices
                      if "<call_pim>" in (call_conversations[i].get("value") or ""))
    call_text = call_conversations[call_index].get("value") or ""
    call_before = [normalise_turn(turn.get("value") or "", turn.get("from"))
                   for turn in call_conversations[:call_index]]
    verdict_candidate = next(c for c in candidates if c["sample_id"] == call_sid)
    candidates.append({
        "sample_id": call_sid + "__call_pim",
        "source_sample_id": call_sid,
        "target_id": call_sid + "__call_pim",
        "class": "pim_call_for_reliability",
        "class_label": CLASS_LABELS.get("pim_call_for_reliability",
                                        "同区补测 / 可靠性"),
        "dataset": "AutoSplice",
        "source_id": call_sid.split("__")[1],
        "truth": verdict_candidate["truth"],
        "controller_whole": None,
        "target_action": "call_pim",
        "target_kind": "call",
        "target_provenance": "rewrite",
        "change_type": "rewrite",
        "reason": ("新增独立 call_pim 监督目标：TruFor 返回后，以手腕热点的同区"
                   "可靠性偏低为理由补测 PIM；输入截在 TruFor 返回后。"),
        "target_text": call_text,
        "target_verdict": {},
        "target_assistant_index": len(
            [i for i in call_assistant_indices if i <= call_index]) - 1,
        "conversations": [normalise_turn(turn.get("value") or "",
                                          turn.get("from"))
                          for turn in call_conversations[:call_index + 1]],
        "raw_conversations": [{"from": turn.get("from"),
                                "value": turn.get("value") or ""}
                               for turn in call_conversations[:call_index + 1]],
        "before": call_before,
        "image_path": call_record.get("path"),
        "source_image": call_sample.get("source_path") or call_record.get("path"),
        "source_trace": call_record.get("trajectory_path"),
        "evidence_summary": verdict_candidate["evidence_summary"],
        "assets": verdict_candidate["assets"],
        "offline": {"post_target": [], "final_verdict": None,
                    "note": "call target stops before PIM; the PIM-returned verdict is a separate target."},
        "missing": verdict_candidate["missing"],
        "controlled_watermark": False,
    })
    rows.append({
        "index": len(rows) + 1,
        "target_id": call_sid + "__call_pim",
        "target_action": "call_pim",
        "change_type": "rewrite",
        "category": "pim_call_for_reliability",
        "class_label": CLASS_LABELS.get("pim_call_for_reliability"),
        "sample_id": call_sid + "__call_pim",
        "truth": call_record.get("ground_truth"),
        "verdict": "call_pim",
        "local": "—",
        "reason": "TruFor 后独立补测 PIM；输入不含 PIM 输出。",
        "trace": call_record.get("trajectory_path"),
    })

    data = {
        "schema": "deep_sft_v2b_review/1",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "source_commit": "working-tree",
        "total": len(candidates),
        "class_labels": CLASS_LABELS,
        "dataset_labels": {"AutoSplice": "AutoSplice", "MNW": "MNW",
                           "ControlledWatermark": "受控水印"},
        "candidates": candidates,
        "references": [],
        "focus": [
            "低 PROBE 只减弱整图 AI 生成嫌疑，不得写成 Real 证据。",
            "高档 PROBE 可支持 Fake，但不是必判 Fake / 自动 High；降权要有可核对的全局反证。",
            "局部 Tampered 要有具体内容变化或可信同区证据；水印/边框不是内容编辑。",
            "补测理由只引用当时已返回的证据。",
        ],
    }
    (OUT / "review_data.js").write_text(
        "window.REVIEW_DATA = "
        + json.dumps(data, ensure_ascii=False, indent=2) + ";\n",
        encoding="utf-8")
    (RUN / "candidates_v2b.json").write_text(
        json.dumps({"schema": "deep_sft_v2b_candidates/1",
                    "samples": rows}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    training = []
    for candidate in candidates:
        training.append({
            "sample_id": candidate["sample_id"],
            "source_sample_id": candidate.get("source_sample_id",
                                              candidate["sample_id"]),
            "target_id": candidate["target_id"],
            "target_action": candidate["target_action"],
            "class": candidate["class"],
            "truth": candidate["truth"],
            "target_text": candidate["target_text"],
            "target_verdict": candidate["target_verdict"],
            "target_assistant_index": candidate["target_assistant_index"],
            "controller_whole_image_generation": candidate["controller_whole"],
            "conversations": candidate["raw_conversations"],
            "image_path": candidate["image_path"],
        })
    (RUN / "candidates_v2b_full.json").write_text(
        json.dumps({"schema": "deep_sft_v2b_training/1",
                    "samples": training}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    lines = ["# Deep SFT v2b candidates (20 target slices)", "",
             "| # | 目标类型 | 类型 | 类别 | 样本 | 目标 | 理由 |",
             "|---:|---|---|---|---|---|---|"]
    for row in rows:
        lines.append(
            f"| {row['index']} | {row['target_action']} | {row['change_type']} "
            f"| {row['class_label']} | `{row['sample_id']}` "
            f"| {row['verdict']}/{row['local']} | {row['reason']} |")
    (RUN / "candidate_list.md").write_text("\n".join(lines) + "\n",
                                           encoding="utf-8")
    print(f"wrote {OUT/'review_data.js'} and {RUN/'candidate_list.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
