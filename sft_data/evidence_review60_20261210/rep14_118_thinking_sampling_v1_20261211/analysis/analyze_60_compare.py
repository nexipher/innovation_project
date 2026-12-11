#!/usr/bin/env python3
"""Compare two 60-image deep-eval arms with the §14.113.1 metric definitions."""
import argparse
import json
import statistics
from pathlib import Path

import numpy as np
from PIL import Image


def mask_data(sample):
    if not sample.get("mask_path"):
        return None
    image_path = Path(sample["path"])
    mask_path = Path(sample["mask_path"])
    with Image.open(image_path) as im:
        w, h = im.size
    mask = np.asarray(Image.open(mask_path).convert("L")) > 0
    if mask.shape != (h, w):
        mask = np.asarray(
            Image.open(mask_path).convert("L").resize((w, h), Image.NEAREST)
        ) > 0
    if not mask.any():
        return None
    ys, xs = np.where(mask)
    tight = [ys.min(), xs.min(), ys.max() + 1, xs.max() + 1]
    return w, h, mask, tight


def bbox_iou(a, b):
    inter = (
        max(0, min(a[2], b[2]) - max(a[0], b[0]))
        * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    )
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def iou_regions(regions, mask_info):
    if mask_info is None:
        return 0.0
    w, h, _mask, tight = mask_info
    best = 0.0
    for item in regions or []:
        bbox = item.get("bbox") if isinstance(item, dict) else None
        if not (isinstance(bbox, list) and len(bbox) == 4):
            continue
        y0, x0, y1, x1 = [float(v) for v in bbox]
        py0 = max(0, min(h - 1, int(round(y0 / 1000 * h))))
        px0 = max(0, min(w - 1, int(round(x0 / 1000 * w))))
        py1 = max(py0 + 1, min(h, int(round(y1 / 1000 * h))))
        px1 = max(px0 + 1, min(w, int(round(x1 / 1000 * w))))
        best = max(best, bbox_iou([py0, px0, py1, px1], tight))
    return best


def load_arm(directory, sample_map):
    directory = Path(directory)
    raw_records = json.load(open(directory / "records.json"))
    records = (
        raw_records
        if isinstance(raw_records, dict)
        else {item["sample_id"]: item for item in raw_records}
    )
    rows = []
    for sid, sample in sample_map.items():
        record = records[sid]
        trace = json.load(open(Path(record["trace_path"])))
        verdict = trace.get("final_verdict") or {}
        local = verdict.get("local_manipulation") or record.get("local_manipulation")
        overall = verdict.get("verdict") or record.get("verdict")
        iou = (
            iou_regions(verdict.get("suspicious_regions"), mask_data(sample))
            if sample["local_manipulation"] == "Tampered"
            else None
        )
        rows.append(
            {
                "sample_id": sid,
                "dataset": sample["dataset"],
                "truth": sample["label"],
                "truth_whole": sample["whole_image_generation"],
                "truth_local": sample["local_manipulation"],
                "verdict": overall,
                "local": local,
                "calls": record.get("expert_calls"),
                "iou": iou,
                "report": verdict.get("report") or record.get("report"),
                "trace": record.get("trace_path"),
                "status": verdict.get("verdict_status"),
            }
        )
    return {row["sample_id"]: row for row in rows}


def metrics(rows):
    values = list(rows.values())
    real = [r for r in values if r["truth"] == "Real"]
    edited = [r for r in values if r["truth_local"] == "Tampered"]
    unedited = [r for r in values if r["truth_local"] != "Tampered"]
    pure = [
        r
        for r in values
        if r["truth_whole"] == "AI-generated" and r["truth_local"] != "Tampered"
    ]
    rbe = [
        r
        for r in values
        if r["truth_whole"] != "AI-generated" and r["truth_local"] == "Tampered"
    ]
    gbe = [
        r
        for r in values
        if r["truth_whole"] == "AI-generated" and r["truth_local"] == "Tampered"
    ]
    ious = [r["iou"] for r in edited if isinstance(r["iou"], (int, float))]
    return {
        "n": len(values),
        "correct": sum(r["verdict"] == r["truth"] for r in values),
        "abstain": sum(r["verdict"] in (None, "Uncertain") for r in values),
        "real_n": len(real),
        "real_fp": sum(r["verdict"] == "Fake" for r in real),
        "fake_n": len(values) - len(real),
        "fake_detected": sum(
            r["truth"] == "Fake" and r["verdict"] == "Fake" for r in values
        ),
        "pure_n": len(pure),
        "pure_fake": sum(r["verdict"] == "Fake" for r in pure),
        "rbe_n": len(rbe),
        "rbe_fake": sum(r["verdict"] == "Fake" for r in rbe),
        "gbe_n": len(gbe),
        "gbe_fake": sum(r["verdict"] == "Fake" for r in gbe),
        "edited_n": len(edited),
        "local_tampered": sum(r["local"] == "Tampered" for r in edited),
        "local_abstain": sum(r["local"] in (None, "Uncertain") for r in edited),
        "local_fp": sum(r["local"] == "Tampered" for r in unedited),
        "unedited_n": len(unedited),
        "iou": round(statistics.mean(ious), 4) if ious else None,
        "calls": sum(int(r["calls"] or 0) for r in values),
        "one_call_correct": sum(
            1 for r in values if r["calls"] == 1 and r["verdict"] == r["truth"]
        ),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--old-dir", required=True)
    parser.add_argument("--new-dir", required=True)
    parser.add_argument("--samples", default="/tmp/samples_60_abs.json")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    sample_map = {
        item["sample_id"]: item
        for item in json.load(open(args.samples))["samples"]
    }
    old = load_arm(args.old_dir, sample_map)
    new = load_arm(args.new_dir, sample_map)
    old_metrics = metrics(old)
    new_metrics = metrics(new)
    changes = []
    for sid in sample_map:
        o, n = old[sid], new[sid]
        if (o["verdict"], o["local"]) != (n["verdict"], n["local"]):
            changes.append(
                {
                    "sample_id": sid,
                    "dataset": n["dataset"],
                    "truth": n["truth"],
                    "truth_local": n["truth_local"],
                    "old_verdict": o["verdict"],
                    "old_local": o["local"],
                    "new_verdict": n["verdict"],
                    "new_local": n["local"],
                    "old_calls": o["calls"],
                    "new_calls": n["calls"],
                    "new_report": n["report"],
                    "new_trace": n["trace"],
                }
            )
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema": "deep60_review/1",
        "old_metrics": old_metrics,
        "new_metrics": new_metrics,
        "changes": changes,
    }
    json.dump(payload, open(out / "summary.json", "w"), ensure_ascii=False, indent=1)
    json.dump(
        [dict(new[sid], **{"old_verdict": old[sid]["verdict"],
                           "old_local": old[sid]["local"],
                           "old_calls": old[sid]["calls"]})
         for sid in sample_map],
        open(out / "per_image.json", "w"),
        ensure_ascii=False,
        indent=1,
    )
    keys = [
        ("总体判对 /60", "correct"),
        ("弃权", "abstain"),
        ("真图误报 /24", "real_fp"),
        ("Fake 检出 /36", "fake_detected"),
        ("局部 Tampered /18", "local_tampered"),
        ("局部弃权 /18", "local_abstain"),
        ("局部误报 /42", "local_fp"),
        ("定位 IoU", "iou"),
        ("专家调用", "calls"),
        ("一次调用判对", "one_call_correct"),
    ]
    lines = [
        "# 深判局部采纳：60 图对照",
        "",
        "| 指标 | §14.113.1 | 本轮 |",
        "|---|---:|---:|",
    ]
    for label, key in keys:
        lines.append(f"| {label} | {old_metrics[key]} | {new_metrics[key]} |")
    lines += ["", "## 逐图变化", "", "| sample | truth | old | new |", "|---|---|---|---|"]
    for change in changes:
        lines.append(
            "| `{}` | {}/{} | {}/{} | {}/{} |".format(
                change["sample_id"],
                change["truth"],
                change["truth_local"],
                change["old_verdict"],
                change["old_local"],
                change["new_verdict"],
                change["new_local"],
            )
        )
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"old": old_metrics, "new": new_metrics,
                      "changes": len(changes)}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
