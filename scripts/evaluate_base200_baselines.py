"""Single-expert and fixed-threshold baselines on the 200-image dev set.

Reuses the independent PROBE/TruFor score CSV; no model is run here.
Overall truth: Real for Real + AutoSplice authentic; Fake for GenImage
generated + AutoSplice forged (whole-image generation OR local tampering).
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
SOURCE = ROOT / "sft_data/independent_expert_20261127/per_sample.csv"
OUT = ROOT / "sft_data/base200_20261130_baselines"
THRESHOLD = 0.5


def _rows():
    rows = list(csv.DictReader(SOURCE.open(encoding="utf-8")))
    if len(rows) != 200:
        raise SystemExit(f"expected 200 rows, got {len(rows)}")
    for row in rows:
        row["probe_score"] = float(row["probe_score"])
        row["trufor_score"] = float(row["trufor_score"])
        row["truth"] = row["ground_truth"]
    return rows


def _metrics(rows, pred):
    def count(selected, fn):
        return sum(1 for row in selected if fn(row))
    real = [r for r in rows if r["truth"] == "Real"]
    fake = [r for r in rows if r["truth"] == "Fake"]
    generated = [r for r in rows if r["whole_truth"] == "AI-generated"]
    local_tampered = [r for r in rows if r["local_truth"] == "Tampered"]
    authentic = [r for r in rows if r["group"] == "AutoSplice_Authentic"]
    return {
        "n": len(rows),
        "correct": count(rows, lambda r: pred(r) == r["truth"]),
        "accuracy": round(count(rows, lambda r: pred(r) == r["truth"]) / len(rows), 4),
        "real_false_positive": count(real, lambda r: pred(r) == "Fake"),
        "real_n": len(real),
        "fake_missed": count(fake, lambda r: pred(r) == "Real"),
        "fake_n": len(fake),
        "generated_detected": count(generated, lambda r: pred(r) == "Fake"),
        "generated_n": len(generated),
        "local_tampered_detected": count(local_tampered, lambda r: pred(r) == "Fake"),
        "local_tampered_n": len(local_tampered),
        "autosplice_authentic_fp": count(authentic, lambda r: pred(r) == "Fake"),
        "autosplice_authentic_n": len(authentic),
        "abstain": 0,
    }


def main() -> int:
    rows = _rows()
    methods = {
        "probe_0.5": lambda r: "Fake" if r["probe_score"] >= THRESHOLD else "Real",
        "trufor_0.5": lambda r: "Fake" if r["trufor_score"] >= THRESHOLD else "Real",
        "fusion_or": lambda r: ("Fake" if (r["probe_score"] >= THRESHOLD
                                          or r["trufor_score"] >= THRESHOLD)
                                else "Real"),
        "fusion_and": lambda r: ("Fake" if (r["probe_score"] >= THRESHOLD
                                           and r["trufor_score"] >= THRESHOLD)
                                 else "Real"),
    }
    results = {name: _metrics(rows, fn) for name, fn in methods.items()}
    OUT.mkdir(parents=True, exist_ok=True)
    fields = ["sample_id", "family", "group", "whole_truth", "local_truth",
              "ground_truth", "probe_score", "trufor_score",
              "probe_pred", "trufor_pred", "fusion_or", "fusion_and"]
    with (OUT / "per_sample.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({
                "sample_id": row["sample_id"], "family": row["family"],
                "group": row["group"], "whole_truth": row["whole_truth"],
                "local_truth": row["local_truth"], "ground_truth": row["truth"],
                "probe_score": row["probe_score"], "trufor_score": row["trufor_score"],
                "probe_pred": methods["probe_0.5"](row),
                "trufor_pred": methods["trufor_0.5"](row),
                "fusion_or": methods["fusion_or"](row),
                "fusion_and": methods["fusion_and"](row),
            })
    payload = {"schema": "base200_baselines/1", "source": str(SOURCE.relative_to(ROOT)),
               "threshold": THRESHOLD,
               "definitions": {
                   "probe_0.5": "PROBE raw score >= 0.5 -> Fake",
                   "trufor_0.5": "TruFor image score >= 0.5 -> Fake",
                   "fusion_or": "either expert >= 0.5 -> Fake",
                   "fusion_and": "both experts >= 0.5 -> Fake",
               }, "metrics": results}
    (OUT / "report.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# 200 张开发集：单专家与固定阈值融合基线",
        "",
        "复用 `sft_data/independent_expert_20261127/per_sample.csv` 的现有专家分数；"
        "不加载 Qwen、不重跑专家。阈值均为 0.5。",
        "",
        "总体真值：Real 60（Real 30 + AutoSplice authentic 30）；Fake 140"
        "（GenImage generated 80 + AutoSplice forged 60）。",
        "",
        "| 方法 | 判对/200 | 真图误报/60 | 生成图检出/80 | 局部篡改检出/60 | 弃权 |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    labels = {"probe_0.5": "单 PROBE ≥0.5",
              "trufor_0.5": "单 TruFor ≥0.5",
              "fusion_or": "融合 OR（任一≥0.5）",
              "fusion_and": "融合 AND（两者≥0.5）"}
    for name in ("probe_0.5", "trufor_0.5", "fusion_or", "fusion_and"):
        m = results[name]
        lines.append(f"| {labels[name]} | {m['correct']}/200 ({m['accuracy']:.3f}) | "
                     f"{m['real_false_positive']}/{m['real_n']} | "
                     f"{m['generated_detected']}/{m['generated_n']} | "
                     f"{m['local_tampered_detected']}/{m['local_tampered_n']} | 0 |")
    lines += [
        "",
        "## 读法",
        "",
        "- 单 PROBE 对 AutoSplice forged 判 Fake，是因为整图分数高，不代表局部定位；"
        "单 TruFor 对 GenImage generated 大多判 Real，因为其图像级 score 是局部篡改检测，"
        "不是整图生成分数。",
        "- OR 融合把任一专家过阈值都判 Fake；AND 要求两者都过阈值。两者均无弃权，"
        "因此准确率不能与 Agent 的弃权口径直接等同。",
        "- 后续 Agent 汇总会把弃权计入分母；与这些二值基线比较时，同时给 coverage。",
        "",
        "逐图：`per_sample.csv`；完整指标：`report.json`。",
    ]
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(OUT), "metrics": results}, ensure_ascii=False,
                     indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
