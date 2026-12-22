#!/usr/bin/env python3
"""§14.173 package standardized eval30 data and full standardized eval80 data."""
from __future__ import annotations

import argparse
import json
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PILOT_DATA = ROOT / "dataset/pilot50"
STD30 = ROOT / "dataset/eval30_standardized"
PILOT_MANIFESTS = ROOT / "sft_data/pilot50_cross_domain_14171_20261222/manifests"
STD_EXP = ROOT / "sft_data/eval30_standardized_14173_20261222"


def _write_json(p, payload):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                 encoding="utf-8")


def _zip_dir(src: Path, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dst, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(src.rglob("*")):
            if p.is_file():
                zf.write(p, p.relative_to(src))
    print(f"zip {dst} {dst.stat().st_size/1e6:.2f} MB")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=ROOT / "dataset/eval80_standardized")
    args = ap.parse_args()
    out = args.out_dir.resolve()
    (out / "images").mkdir(parents=True, exist_ok=True)
    (out / "masks").mkdir(parents=True, exist_ok=True)
    (out / "manifests").mkdir(parents=True, exist_ok=True)
    # old pilot50 (all within limits; unchanged)
    pilot_truth = json.loads((PILOT_MANIFESTS / "truth_50.json").read_text(encoding="utf-8"))
    pilot_inputs = json.loads((PILOT_MANIFESTS / "inputs_anon.json").read_text(encoding="utf-8"))
    pilot_by = {t["sample_id"]: t for t in pilot_truth}
    truth80, inputs80, samples80 = [], [], []
    for t in pilot_truth:
        sid = t["sample_id"]
        src_img = PILOT_DATA / "images" / f"{sid}.jpg"
        if not src_img.exists():
            src_img = PILOT_DATA / f"images/{sid}.jpg"
        dst_img = out / "images" / f"{sid}.jpg"
        shutil.copy2(src_img, dst_img)
        nt = dict(t)
        nt.setdefault("original_sample_id", sid)
        nt.setdefault("resized", False)
        nt.setdefault("scale", 1.0)
        nt.setdefault("original_width", t.get("width"))
        nt.setdefault("original_height", t.get("height"))
        nt.setdefault("standardized_input", True)
        if t.get("mask"):
            src_m = PILOT_DATA / t["mask"]
            dst_m = out / "masks" / f"{sid}.png"
            shutil.copy2(src_m, dst_m)
            nt["mask"] = f"masks/{sid}.png"
        truth80.append(nt)
    for x in pilot_inputs:
        sid = x["sample_id"]
        inputs80.append({"sample_id": sid, "original_sample_id": sid,
                         "image": f"images/{sid}.jpg", "batch": x.get("batch")})
        samples80.append({"sample_id": sid, "path": f"images/{sid}.jpg",
                          "batch": x.get("batch"), "order": len(samples80) + 1,
                          "label": "Unknown", "cohort": "original50"})
    # standardized eval30 (30)
    std_inputs = json.loads((STD30 / "inputs.json").read_text(encoding="utf-8"))
    std_truth = json.loads((STD30 / "offline/truth.json").read_text(encoding="utf-8"))
    for t in std_truth:
        sid = t["sample_id"]
        shutil.copy2(STD30 / "images" / f"{sid}.jpg", out / "images" / f"{sid}.jpg")
        nt = dict(t)
        if t.get("mask"):
            shutil.copy2(STD30 / t["mask"], out / "masks" / f"{sid}.png")
            nt["mask"] = f"masks/{sid}.png"
        truth80.append(nt)
    for x in std_inputs:
        sid = x["sample_id"]
        inputs80.append({"sample_id": sid,
                         "original_sample_id": x.get("original_sample_id", sid),
                         "image": f"images/{sid}.jpg", "batch": x.get("batch")})
        samples80.append({"sample_id": sid, "path": f"images/{sid}.jpg",
                          "batch": x.get("batch"), "order": len(samples80) + 1,
                          "label": "Unknown", "cohort": "extension30"})
    _write_json(out / "inputs.json", inputs80)
    _write_json(out / "offline/truth.json", truth80)
    _write_json(out / "manifests/samples_80.json",
                {"schema": "eval80_standardized_manifest_14173/1", "samples": samples80})
    # copy standardization map/readme from std30 plus combined README
    for fname in ("standardization_manifest.csv", "standardization_manifest.json",
                  "standardization_map.json", "README.md"):
        sp = STD30 / fname
        if sp.exists():
            shutil.copy2(sp, out / fname)
    readme = [
        "# 完整80图标准评测数据（§14.173）",
        "",
        "- 组成：原 §14.171 Pilot50 50张（已符合限制，原JPEG字节不变）+ 标准化 eval30 30张（14张从原始档案重缩放并JPEG-q95重编码，16张字节复用）。",
        "- 主指标76张（R25/G5/T41/E5；CORD4仅观察）；局部 Tampered46/Not tampered30。",
        "- 统一限制：最大长边2048，最大像素2,359,296（2048×1152），仅缩小不放大，LANCZOS，JPEG quality=95 subsampling=2；掩码最近邻二值。",
        "- 图片：`images/<sample_id>.jpg`；掩码：`masks/<sample_id>.png`；真值 `offline/truth.json`；匿名推理清单 `manifests/samples_80.json`；`inputs.json`含 original_sample_id 映射。",
        "- 原50图与新增30图可直接按 sample_id 对照 /sft_data 分析结果。",
    ]
    (out / "README_80.md").write_text("\n".join(readme) + "\n", encoding="utf-8")
    _write_json(out / "package_summary.json", {
        "n_images": len(list((out / "images").glob("*.jpg"))),
        "n_masks": len(list((out / "masks").glob("*.png"))),
        "n_truth": len(truth80), "n_inputs": len(inputs80),
        "cohort_original50": 50, "cohort_extension30": 30,
        "scored_primary": 76, "cord_observation": 4,
    })
    # packages
    _zip_dir(STD30, STD_EXP / "eval30_standardized_14173.zip")
    _zip_dir(out, STD_EXP / "eval80_standardized_14173.zip")
    print("packaged eval30_standardized and eval80_standardized")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
