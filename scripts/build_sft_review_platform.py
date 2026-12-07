#!/usr/bin/env python3
"""Build the static, file://-openable review platform for the 36 SFT candidates.

The generator is deliberately separate from the runtime: it only copies the
images/maps already used by the existing audit pages and serialises the
candidate conversations.  Review state is handled by the browser (localStorage
plus JSON import/export), so no server or build step is needed after cloning.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SFT = ROOT / "sft_data/deep_evidence_sft_20261206"
OUT = SFT / "review_platform"
ASSETS = OUT / "assets"
TRACES = OUT / "traces"
RECOVERY = OUT / "recovered_trufor"

# Existing audit assets use a short source slug for the six representative
# traces; other traces use the full sample ID in review_assets.
AUDIT_SLUGS = {
    "autosplice__40745__1__q95": "40745",
    "autosplice__54029__1__q95": "54029",
    "autosplice__67006__authentic__q95": "67006",
    "autosplice__65547__authentic__q95": "65547",
    "autosplice__60430__1__q95": "60430",
    "autosplice__55749__0__q95": "55749",
}

CLASS_LABELS = {
    "strong_edited": "强局部证据",
    "counter_evidence": "同区反证",
    "ambiguous_evidence": "歧义 / 补测",
}

DATASET_LABELS = {"AutoSplice": "AutoSplice", "GenImage": "GenImage"}


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def trufor_recovery() -> dict[str, dict]:
    path = RECOVERY / "manifest.json"
    if not path.exists():
        return {}
    return {row["sample_id"]: row for row in load(path)["records"]}


def copy_file(src: Path, dest: Path) -> str | None:
    if not src or not src.exists() or not src.is_file():
        return None
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)
    return str(dest.relative_to(OUT))


def first_copy(candidates: list[Path], dest: Path) -> str | None:
    for candidate in candidates:
        if candidate.exists():
            return copy_file(candidate, dest)
    return None


def sample_source_id(sample_id: str) -> str | None:
    if sample_id.startswith("autosplice__"):
        return sample_id.split("__")[1]
    return None


def dataset_for(sample_id: str) -> str:
    return "GenImage" if sample_id.startswith("genimage__") else "AutoSplice"


def _source_trace(record: dict) -> dict:
    path = ROOT / record["source_trace"]
    return load(path) if path.exists() else {}


def _assistant_index(conversations: list[dict], ordinal: int) -> int:
    indices = [i for i, turn in enumerate(conversations)
               if turn.get("from") == "gpt"]
    if ordinal < 0 or ordinal >= len(indices):
        raise ValueError(f"assistant ordinal {ordinal} out of range")
    return indices[ordinal]


def _normalise(value: str, sender: str) -> dict:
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


def _copy_assets(record: dict) -> tuple[dict, list[str]]:
    sid = record["sample_id"]
    aid = sid.replace("/", "_")
    base = ASSETS / aid
    missing = []
    image = Path(record.get("image_path") or record.get("source_image") or "")
    if not image.is_absolute():
        image = ROOT / image
    original = copy_file(image, base / ("original" + image.suffix.lower()))
    if original is None:
        missing.append("原图缺失")

    mask = None
    mask_status = "not_applicable"
    if sid.startswith("autosplice__") and record.get("local_truth") == "Tampered":
        source_id = sample_source_id(sid)
        mask_src = ROOT / "dataset/AutoSplice/Mask" / f"{source_id}_mask.png"
        mask = copy_file(mask_src, base / "mask.png")
        if mask is None:
            mask_status = "missing"
            missing.append("掩码缺失")
        else:
            mask_status = "available"

    review_dir = ROOT / "sft_data/sft_candidates_20261127/review_assets" / sid
    audit_dir = SFT / "audit_assets" / AUDIT_SLUGS.get(sid, "")
    audit = {
        "trufor_anomaly": audit_dir / "trufor_anomaly.png",
        "trufor_confidence": audit_dir / "trufor_confidence.png",
        "pim_anomaly": audit_dir / "pim_anomaly.png",
    }
    tools = {}
    trufor_anomaly = first_copy([
        audit["trufor_anomaly"],
        review_dir / "trufor_anomaly_map.png",
    ], base / "trufor_anomaly.png")
    trufor_confidence = first_copy([
        audit["trufor_confidence"],
        review_dir / "trufor_confidence_map.png",
    ], base / "trufor_confidence.png")
    pim_anomaly = first_copy([
        audit["pim_anomaly"],
        review_dir / "pim_anomaly_map.png",
        ROOT / "sft_data/sft_deep_local_20261202/pim_measure_all/maps" /
        f"{sid}__anomaly_map.png",
        ROOT / "sft_data/sft_deep_local_20261202/pim_coverage_contrast/maps" /
        f"{sid}__anomaly_map.png",
        ROOT / "sft_data/sft_deep_local_20261202/pim_region_evidence/maps" /
        f"{sid}__anomaly_map.png",
    ], base / "pim_anomaly.png")
    probe_region = first_copy([review_dir / "probe_region.png"],
                              base / "probe_region.png")
    tools["trufor"] = {"anomaly": trufor_anomaly,
                       "confidence": trufor_confidence}
    tools["pim"] = {"anomaly": pim_anomaly}
    tools["probe"] = {"region": probe_region}

    recovery = trufor_recovery().get(sid)
    offline_trufor = None
    if recovery:
        recovery_dir = RECOVERY / sid
        offline_anomaly = copy_file(
            recovery_dir / "trufor_anomaly.png",
            base / "offline_trufor_anomaly.png")
        offline_confidence = copy_file(
            recovery_dir / "trufor_confidence.png",
            base / "offline_trufor_confidence.png")
        if offline_anomaly and offline_confidence:
            offline_trufor = {
                "anomaly": offline_anomaly,
                "confidence": offline_confidence,
                "treatment": "rerun_offline_only",
                "note": recovery.get("note"),
                "original_score": recovery.get("original_score"),
                "rerun_score": recovery.get("rerun_score"),
                "score_delta": recovery.get("score_delta"),
                "source_trace": recovery.get("source_trace"),
                "input_matches_source_trace": recovery.get(
                    "input_matches_source_trace"),
                "map_scope": recovery.get("map_scope"),
            }

    trace_src = ROOT / record["source_trace"]
    trace_rel = None
    if trace_src.exists():
        dest = TRACES / f"{aid}.json"
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(trace_src, dest)
        trace_rel = str(dest.relative_to(OUT))
    else:
        missing.append("源轨迹缺失")

    return {
        "original": original,
        "mask": mask,
        "mask_status": mask_status,
        "tools": tools,
        "offline_trufor": offline_trufor,
        "trace": trace_rel,
        "missing": missing,
    }, missing


def _expected_tools(record: dict, before: list[dict], post: list[dict]) -> list[str]:
    seen = []
    for turn in before + post:
        if turn.get("kind") != "evidence":
            continue
        tool = turn.get("tool") or ""
        if tool and tool not in seen:
            seen.append(tool)
    return seen


def build_candidate(record: dict) -> dict:
    conversations = record.get("conversations") or []
    target_ordinal = int(record.get("target_assistant_index") or 0)
    target_index = _assistant_index(conversations, target_ordinal)
    before = [_normalise(turn.get("value", ""), turn.get("from", ""))
              for turn in conversations[:target_index]]
    target_turn = conversations[target_index]
    source = _source_trace(record)
    source_conversations = source.get("conversations") or []
    post = []
    if source_conversations:
        try:
            source_index = _assistant_index(source_conversations, target_ordinal)
            post = [_normalise(turn.get("value", ""), turn.get("from", ""))
                    for turn in source_conversations[source_index + 1:]]
        except ValueError:
            post = []
    assets, missing = _copy_assets(record)
    expected = _expected_tools(record, before, post)
    source_asset_notes = []
    for tool in expected:
        if tool == "trufor" and (not assets["tools"]["trufor"]["anomaly"]
                                 or not assets["tools"]["trufor"]["confidence"]):
            if assets.get("offline_trufor"):
                source_asset_notes.append(
                    "原轨迹 TruFor 热图/可靠性图缺失；离线复跑图见审核区")
            else:
                missing.append("TruFor 热图/可靠性图缺失")
        if tool == "pim" and not assets["tools"]["pim"]["anomaly"]:
            missing.append("PIM 热图缺失")
    missing = list(dict.fromkeys(missing))
    source_asset_notes = list(dict.fromkeys(source_asset_notes))
    return {
        "sample_id": record["sample_id"],
        "class": record.get("class"),
        "class_label": CLASS_LABELS.get(record.get("class"), record.get("class")),
        "dataset": dataset_for(record["sample_id"]),
        "source_id": sample_source_id(record["sample_id"]),
        "truth": {
            "overall": record.get("overall_truth"),
            "source_whole": record.get("source_whole_truth"),
            "local": record.get("local_truth"),
        },
        "target_action": record.get("target_action"),
        "target_kind": record.get("target_kind"),
        "target_provenance": record.get("target_provenance"),
        "target_text": record.get("target_text"),
        "target_verdict": record.get("target_verdict"),
        "controller_whole": record.get("controller_whole_image_generation"),
        "before": before,
        "target_turn": {
            "index": target_index,
            "from": target_turn.get("from", ""),
            "text": record.get("target_text") or target_turn.get("value", ""),
        },
        "offline": {
            "post_target": post,
            "final_verdict": source.get("final_verdict"),
            "note": ("目标轮之后的证据只放在这里，不进入目标轮前输入。" if post
                     else "源轨迹没有目标轮之后的补测。"),
        },
        "assets": assets,
        "expected_tools": expected,
        "source_asset_notes": source_asset_notes,
        "missing": missing,
        "source_trace": record.get("source_trace"),
        "source_image": record.get("source_image"),
        "image_path": record.get("image_path"),
        "evidence_summary": record.get("evidence"),
    }


def deep60_samples() -> dict[str, dict]:
    samples = {}
    for batch in (1, 2):
        path = ROOT / "sft_data/deep60_current_20261207/manifests" / f"batch{batch}.json"
        if path.exists():
            for sample in load(path)["samples"]:
                samples[sample["sample_id"]] = sample
    return samples


def deep60_records() -> dict[str, dict]:
    records = {}
    for batch in (1, 2):
        path = ROOT / "sft_data/deep60_current_20261207/batch{batch}/records.json"
        path = Path(str(path).replace("{batch}", str(batch)))
        if path.exists():
            for record in load(path):
                records[record["sample_id"]] = record
    return records


def build_references() -> list[dict]:
    samples = deep60_samples()
    records = deep60_records()
    notes = {
        "genimage__Wukong__425_wukong_image188__q95":
            "生成图；新版 Base 以“视觉自然/PROBE 可能误判”保留 Uncertain。",
        "autosplice__44747__edited":
            "编辑图；TruFor 0.9973、候选 0.903/0.814 仍被写成局部 Uncertain。",
        "autosplice__51724__authentic":
            "真图；LAST CHECK 后局部被推成 Tampered，成为真图误报。",
    }
    refs = []
    for sid, note in notes.items():
        sample = samples.get(sid)
        record = records.get(sid)
        if not sample or not record:
            continue
        aid = "ref_" + sid.replace("/", "_")
        base = ASSETS / aid
        image = Path(record.get("path") or sample.get("path") or "")
        if not image.is_absolute():
            image = ROOT / image
        original = copy_file(image, base / ("original" + image.suffix.lower()))
        mask = None
        if sample.get("mask_path"):
            mask = copy_file(ROOT / sample["mask_path"], base / "mask.png")
        trace = None
        trace_path = ROOT / record["trace_path"]
        if trace_path.exists():
            dest = TRACES / f"{aid}.json"
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(trace_path, dest)
            trace = str(dest.relative_to(OUT))
        refs.append({
            "sample_id": sid,
            "dataset": sample.get("dataset"),
            "class": sample.get("class"),
            "truth": {
                "overall": "Fake" if (sample.get("local_manipulation") == "Tampered"
                                      or sample.get("whole_image_generation") == "AI-generated")
                           else "Real",
                "source_whole": sample.get("whole_image_generation"),
                "local": sample.get("local_manipulation"),
            },
            "new": {
                "verdict": record.get("verdict"),
                "local": record.get("local_manipulation"),
                "report": record.get("report"),
                "synthesis": record.get("synthesis"),
                "executed_order": record.get("executed_order"),
                "probe_score": record.get("probe_score"),
                "trufor_score": record.get("trufor_score"),
                "pim_called": record.get("pim_called"),
            },
            "image": original,
            "mask": mask,
            "trace": trace,
            "note": note,
        })
    return refs


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    ASSETS.mkdir(exist_ok=True)
    TRACES.mkdir(exist_ok=True)
    candidates = [build_candidate(record)
                  for record in load(SFT / "candidates.json")]
    data = {
        "schema": "deep_evidence_sft_review_platform/1",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "source_commit": _git_head(),
        "total": len(candidates),
        "class_labels": CLASS_LABELS,
        "dataset_labels": DATASET_LABELS,
        "candidates": candidates,
        "references": build_references(),
        "focus": [
            "全局高分时，画面看起来正常或局部工具低分，不能单凭这些理由否定全局证据。",
            "视觉上看不出局部编辑时，可靠的同区响应仍可支持局部 Tampered 和总体 Fake。",
            "高分误报要写清针对该证据的具体反证。区域描述要与实际热点对应，不能把投递裁剪框直接当作热区。",
        ],
    }
    (OUT / "review_data.js").write_text(
        "window.REVIEW_DATA = " + json.dumps(data, ensure_ascii=False, indent=2)
        + ";\n", encoding="utf-8")
    (OUT / "data_manifest.json").write_text(
        json.dumps({
            "schema": "deep_evidence_sft_review_assets/1",
            "generated_at": data["generated_at"],
            "candidates": len(candidates),
            "references": len(data["references"]),
            "assets": str(ASSETS.relative_to(OUT)),
            "traces": str(TRACES.relative_to(OUT)),
            "sha256_review_data": hashlib.sha256(
                (OUT / "review_data.js").read_bytes()).hexdigest(),
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"built {OUT}: {len(candidates)} candidates, "
          f"{len(data['references'])} references")
    print("missing examples:",
          [(c["sample_id"], c["missing"]) for c in candidates if c["missing"]][:8])
    return 0


def _git_head() -> str | None:
    import subprocess
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:  # noqa: BLE001
        return None


if __name__ == "__main__":
    raise SystemExit(main())
