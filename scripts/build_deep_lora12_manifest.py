#!/usr/bin/env python3
"""Lock the 12-image LoRA comparison set from the original 60-image list.

The five requested anchors are mandatory; the remaining seven cover very-high
PROBE generated images, subtle local edits, watermark responses and ordinary
real photos.  The Base and LoRA arms both consume this one manifest.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "sft_data/deep60_probe_bands_20261207/samples_60.json"
OLD_RECORDS = [
    ROOT / "sft_data/deep60_probe_bands_20261207/batch1/records.json",
    ROOT / "sft_data/deep60_probe_bands_20261207/batch2/records.json",
]
OUT = ROOT / "sft_data/deep_lora12_20261207"

# (sample_id, category, reason)
SELECTION = [
    ("genimage__Wukong__425_wukong_image188__q95",
     "very_high_probe_generated",
     "PROBE 0.999958；旧 Base 曾把自然木屋判 Uncertain，是高档 PROBE 的核心对照"),
    ("genimage__Midjourney__303_midjourney_198__q95",
     "very_high_probe_generated",
     "PROBE 0.999782；旧 Base Fake/Not tampered，稳定高档生成图参照"),
    ("genimage__SD15__836_sdv5_00039__q95",
     "very_high_probe_generated",
     "PROBE 0.99997；旧 Base 局部 Tampered 误报，检查局部过度判读"),
    ("autosplice__67476__authentic",
     "high_probe_authentic",
     "PROBE 0.843676 的高档真图；旧 Base Fake 误报，是高档 PROBE 校准点"),
    ("autosplice__41587__edited",
     "subtle_local_edit",
     "PROBE 0.002675 + TruFor 0.856424；低 PROBE 隐蔽编辑，旧 Base Real 漏检"),
    ("autosplice__44747__edited",
     "subtle_local_edit",
     "PROBE 0.960379 + TruFor 0.997311；旧 Base 总体 Fake 但局部 Not tampered"),
    ("autosplice__63067__edited",
     "subtle_local_edit",
     "PROBE 0.941916 + TruFor 0.278338；旧 Base 局部 Uncertain，检查补测/结案"),
    ("eb_gen_024_cat__original",
     "watermark_high_response",
     "PROBE 0.754647；右下角 Imagen 水印被旧 Base 判局部 Tampered"),
    ("eb_gen_045_letter_style_outdoor__original",
     "watermark_high_response",
     "PROBE 0.935257；另一张 Imagen 水印底图，旧 Base 局部 Tampered 误报"),
    ("genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95",
     "ordinary_real",
     "PROBE 0.000208；普通真图，旧 Base Real/Not tampered"),
    ("mnw__Real__DIV2K_valid_HR__0814__q95",
     "ordinary_real",
     "PROBE 0.004989；普通真图，旧 Base Real/Not tampered"),
    ("autosplice__55762__authentic",
     "ordinary_real",
     "PROBE 0.001551；普通真图，旧 Base Real/Not tampered"),
]
MANDATORY = {
    "genimage__Wukong__425_wukong_image188__q95",
    "autosplice__67476__authentic",
    "autosplice__41587__edited",
    "autosplice__44747__edited",
    "eb_gen_024_cat__original",
}


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    source = load(SOURCE)
    samples = {s["sample_id"]: s for s in source["samples"]}
    old = {}
    for path in OLD_RECORDS:
        old.update({r["sample_id"]: r for r in load(path)})

    ids = [row[0] for row in SELECTION]
    assert len(ids) == 12 and len(set(ids)) == 12
    assert MANDATORY <= set(ids)
    missing = [sid for sid in ids if sid not in samples]
    if missing:
        raise SystemExit(f"missing samples: {missing}")

    selected = []
    rows = []
    for sid, category, reason in SELECTION:
        sample = dict(samples[sid])
        sample["eval_category"] = category
        sample["selection_reason"] = reason
        selected.append(sample)
        image_path = ROOT / sample["path"]
        mask_path = ROOT / sample["mask_path"] if sample.get("mask_path") else None
        if not image_path.exists():
            raise SystemExit(f"missing image: {image_path}")
        if mask_path is not None and not mask_path.exists():
            raise SystemExit(f"missing mask: {mask_path}")
        record = old.get(sid, {})
        rows.append({
            "sample_id": sid,
            "dataset": sample["dataset"],
            "category": category,
            "truth": sample["label"],
            "local_truth": sample["local_manipulation"],
            "probe": record.get("probe_score"),
            "trufor": record.get("trufor_score"),
            "old_verdict": record.get("verdict"),
            "old_local": record.get("local_manipulation"),
            "old_pim": record.get("pim_called"),
            "old_calls": record.get("executed_order"),
            "trace_path": record.get("trace_path"),
        })

    OUT.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema": "deep_lora12_manifest/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "purpose": "v2c first LoRA trial: Base vs LoRA on 12 locked images",
        "source": str(SOURCE.relative_to(ROOT)),
        "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "old_run": "sft_data/deep60_probe_bands_20261207 (41cb7b67)",
        "n": len(selected),
        "selection": rows,
        "samples": selected,
    }
    (OUT / "samples_12.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (OUT / "old_base_records.json").write_text(
        json.dumps([old[sid] for sid in ids], ensure_ascii=False, indent=2)
        + "\n", encoding="utf-8")

    lines = ["# 12 图锁定清单", "",
             f"- 来源：`{SOURCE.relative_to(ROOT)}`",
             f"- sha256：`{payload['source_sha256']}`",
             "- 五张指定图全部在列；两组复用同一清单。", "",
             "| sample_id | dataset | category | truth | old Base | old local | PROBE | TruFor | PIM |",
             "|---|---|---|---|---|---|---:|---:|---|"]
    for row in rows:
        lines.append(
            f"| `{row['sample_id']}` | {row['dataset']} | {row['category']} | "
            f"{row['truth']}/{row['local_truth']} | {row['old_verdict']} | "
            f"{row['old_local']} | {row['probe']} | {row['trufor']} | "
            f"{row['old_pim']} |")
    (OUT / "selection.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {OUT/'samples_12.json'} and {OUT/'selection.md'}")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
