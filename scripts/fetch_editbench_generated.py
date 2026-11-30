"""Download and validate the 120 EditBench generated pairs.

Only the three official bucket objects per row are used:
  reference_generated/<stem>.png       pre-edit generated base
  mask_generated/<stem>.png            edit mask
  im_generated_mask-rich_1/<stem>.png  actual Imagen Editor output

The five already-verified pairs are copied from /tmp/editbench_samples instead
of downloaded again.  No JPEG conversion or dev/holdout split happens here;
this step only records availability, dimensions and mask fraction.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import csv
import json
import shutil
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path("/root/autodl-tmp/innovation_project")
BUCKET = "https://storage.googleapis.com/editbench"
ANNOTATIONS = ROOT / "sft_data/editbench_generated_20261130/annotations_generated.csv"
OUT = ROOT / "sft_data/editbench_generated_20261130"
RAW = OUT / "raw"
LOCAL5 = Path("/tmp/editbench_samples")
EXISTING = {
    29: ("eb_gen_029_pig", "a=black_o=pig_s=outdoor"),
    25: ("eb_gen_025_dog", "a=blue_o=dog_s=painting"),
    15: ("eb_gen_015_sawfish", "a=cloth_o=sawfish_s=indoor"),
    64: ("eb_gen_064_triangle", "a=triangle_o=letter_style=real"),
    114: ("eb_gen_114_three", "a=three_o=letter_style=painting"),
}
KINDS = ("reference_generated", "mask_generated", "im_generated_mask-rich_1")


def sample_id(row: dict) -> str:
    index = int(row["index"])
    if index in EXISTING:
        return EXISTING[index][0]
    stem = row["aos"]
    obj = stem.split("_o=", 1)[1].split("_s=", 1)[0] if "_o=" in stem else "sample"
    obj = "".join(ch if ch.isalnum() else "_" for ch in obj).strip("_") or "sample"
    return f"eb_gen_{index:03d}_{obj}"


def fetch_one(stem: str, kind: str) -> tuple[str, str, str]:
    destination = RAW / kind / f"{stem}.png"
    if destination.exists() and destination.stat().st_size > 0:
        return kind, stem, "cached"
    url = f"{BUCKET}/{kind}/{urllib.parse.quote(stem, safe='')}.png"
    last_error = ""
    for attempt in range(3):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "forensic-agent/1.0"})
            with urllib.request.urlopen(request, timeout=90) as response:
                payload = response.read()
            if not payload:
                raise ValueError("empty response")
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(payload)
            return kind, stem, "downloaded"
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError,
                ValueError) as exc:
            last_error = f"{type(exc).__name__}: {exc}"
    return kind, stem, f"missing: {last_error}"


def copy_local5() -> None:
    for index, (_sid, stem) in EXISTING.items():
        for kind in KINDS:
            source = LOCAL5 / f"{kind}__{stem}.png"
            destination = RAW / kind / f"{stem}.png"
            destination.parent.mkdir(parents=True, exist_ok=True)
            if not source.exists():
                raise SystemExit(f"local verified source missing: {source}")
            if not destination.exists():
                shutil.copy2(source, destination)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if not ANNOTATIONS.exists():
        urllib.request.urlretrieve(f"{BUCKET}/annotations_generated.csv", ANNOTATIONS)
    rows = list(csv.DictReader(ANNOTATIONS.open(encoding="utf-8")))
    if len(rows) != 120:
        raise SystemExit(f"expected 120 annotation rows, got {len(rows)}")
    copy_local5()
    tasks = []
    for row in rows:
        stem = row["aos"]
        if int(row["index"]) in EXISTING:
            continue
        for kind in KINDS:
            tasks.append((stem, kind))
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(fetch_one, stem, kind) for stem, kind in tasks]
        for done, future in enumerate(concurrent.futures.as_completed(futures), 1):
            result = future.result()
            results.append(result)
            if done % 30 == 0 or done == len(futures):
                print(f"[download {done}/{len(futures)}] {result[0]} {result[1]} {result[2]}",
                      flush=True)

    availability = []
    missing = []
    for row in rows:
        index = int(row["index"])
        stem = row["aos"]
        sid = sample_id(row)
        status = "ok"
        error = ""
        metrics = {}
        try:
            with Image.open(RAW / "reference_generated" / f"{stem}.png") as image:
                ref = np.asarray(image.convert("RGB"))
            with Image.open(RAW / "im_generated_mask-rich_1" / f"{stem}.png") as image:
                edited = np.asarray(image.convert("RGB"))
            with Image.open(RAW / "mask_generated" / f"{stem}.png") as image:
                mask = np.asarray(image.convert("L")) > 0
            if ref.shape != edited.shape or ref.shape[:2] != mask.shape:
                status = "unpaired"
                error = f"shape mismatch ref={ref.shape} edited={edited.shape} mask={mask.shape}"
            else:
                ys, xs = np.where(mask)
                if not len(xs):
                    status = "unpaired"
                    error = "empty mask"
                else:
                    metrics = {
                        "width": int(ref.shape[1]),
                        "height": int(ref.shape[0]),
                        "mask_fraction": round(float(mask.mean()), 6),
                        "mask_bbox_xyxy": [int(xs.min()), int(ys.min()),
                                           int(xs.max()) + 1, int(ys.max()) + 1],
                    }
        except (OSError, ValueError) as exc:
            status = "missing"
            error = f"{type(exc).__name__}: {exc}"
        if status != "ok":
            missing.append({"index": index, "sample_id": sid, "stem": stem,
                            "status": status, "error": error})
        availability.append({
            "index": index,
            "sample_id": sid,
            "file_stem": stem,
            "scene_type": row["scene_type"],
            "attribute": row["attribute"],
            "object_type": row["object_type"],
            "status": status,
            "error": error,
            **metrics,
        })

    OUT.mkdir(parents=True, exist_ok=True)
    fields = ["index", "sample_id", "file_stem", "scene_type", "attribute",
              "object_type", "status", "error", "width", "height",
              "mask_fraction", "mask_bbox_xyxy"]
    with (OUT / "availability.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in availability:
            writer.writerow(row)
    summary = {
        "schema": "editbench_generated_availability/1",
        "annotations": str(ANNOTATIONS.relative_to(ROOT)),
        "rows": len(rows),
        "available": sum(1 for row in availability if row["status"] == "ok"),
        "missing_or_unpaired": missing,
        "download_errors": [{"kind": kind, "stem": stem, "result": result}
                            for kind, stem, result in results
                            if result.startswith("missing")],
        "mask_fraction": {
            "min": min((row["mask_fraction"] for row in availability
                        if row["status"] == "ok"), default=None),
            "max": max((row["mask_fraction"] for row in availability
                        if row["status"] == "ok"), default=None),
        },
    }
    (OUT / "availability.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: summary[k] for k in
                      ("rows", "available", "missing_or_unpaired", "mask_fraction")},
                     ensure_ascii=False, indent=2))
    return 0 if not missing else 1


if __name__ == "__main__":
    raise SystemExit(main())
