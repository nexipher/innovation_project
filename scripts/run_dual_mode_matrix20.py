"""20-image paired fast/deep evaluation.

Samples: 8 AutoSplice source pairs (authentic + forged, q95) + 4 GenImage
generated images.  The first two classes are same-source pairs; pair IDs and
masks are used only in the offline report, never passed to the model.

Both modes use the same Base Qwen, PROBE, TruFor, prompt rules and a
pre-warmed TruFor cache.  Each image is an independent session.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))

from main import build_pipeline  # noqa: E402
from utils.logger import SessionLogger  # noqa: E402

OUT = ROOT / "sft_data/dual_mode20_20261130"
PAIR_IDS = ["72394", "55810", "53693", "41145", "67038", "54540",
            "59071", "55526"]
GENERATED = [
    ("gen_adm_508", "genimage__ADM__508_adm_85__q95",
     "dataset/GenImage_q95/ADM/508_adm_85.jpg"),
    ("gen_biggan_538", "genimage__BigGAN__538_biggan_00074__q95",
     "dataset/GenImage_q95/BigGAN/538_biggan_00074.jpg"),
    ("gen_midjourney_165", "genimage__Midjourney__165_midjourney_100__q95",
     "dataset/GenImage_q95/Midjourney/165_midjourney_100.jpg"),
    ("gen_sd15_352", "genimage__SD15__352_sdv5_00009__q95",
     "dataset/GenImage_q95/SD15/352_sdv5_00009.jpg"),
]


def _mask_fraction(path: Path) -> float:
    import numpy as np
    from PIL import Image

    mask = np.asarray(Image.open(path).convert("L")) > 0
    return round(float(mask.mean()), 6)


def build_samples() -> list[dict]:
    samples = []
    for pair_id in PAIR_IDS:
        authentic = ROOT / "dataset/AutoSplice_q95/Authentic" / f"{pair_id}.jpg"
        forged = ROOT / "dataset/AutoSplice_q95/Forged_JPEG100" / f"{pair_id}_0.jpg"
        mask = ROOT / "dataset/AutoSplice/Mask" / f"{pair_id}_mask.png"
        if not authentic.exists() or not forged.exists() or not mask.exists():
            raise SystemExit(f"missing AutoSplice pair {pair_id}: "
                             f"{authentic.exists()} {forged.exists()} {mask.exists()}")
        pair = f"as_{pair_id}"
        samples.append({
            "sample_id": f"pair_{pair_id}_authentic",
            "pair_id": pair,
            "class": "authentic",
            "path": str(authentic.relative_to(ROOT)),
            "ground_truth": "Real",
            "whole_truth": "Real",
            "local_truth": "Not tampered",
            "mask_path": None,
            "mask_fraction": None,
            "source": f"AutoSplice Authentic/{pair_id}.jpg",
        })
        samples.append({
            "sample_id": f"pair_{pair_id}_forged",
            "pair_id": pair,
            "class": "forged",
            "path": str(forged.relative_to(ROOT)),
            "ground_truth": "Fake",
            "whole_truth": "Real",
            "local_truth": "Tampered",
            "mask_path": str(mask.relative_to(ROOT)),
            "mask_fraction": _mask_fraction(mask),
            "source": f"AutoSplice Forged_JPEG100/{pair_id}_0.jpg",
        })
    for sample_id, source_id, path in GENERATED:
        if not (ROOT / path).exists():
            raise SystemExit(f"missing generated image: {path}")
        samples.append({
            "sample_id": sample_id,
            "pair_id": None,
            "class": "generated",
            "path": path,
            "ground_truth": "Fake",
            "whole_truth": "AI-generated",
            "local_truth": "Not tampered",
            "mask_path": None,
            "mask_fraction": None,
            "source": source_id,
        })
    return samples


def _evidence_scores(trace_path: Path) -> dict:
    trace = json.loads(trace_path.read_text(encoding="utf-8"))
    scores, order = {}, []
    for token in trace.get("evidence_chain") or []:
        source = token.get("source")
        if not source:
            continue
        order.append(source)
        raw = token.get("raw_metric")
        if isinstance(raw, (int, float)):
            scores[source] = round(float(raw), 6)
    return {"scores": scores, "executed_order": order}


def _record(sample: dict, mode: str, result: dict, elapsed: float) -> dict:
    trace_path = Path(result["sft_data_path"]).resolve()
    verdict = result["final_verdict"]
    ev = _evidence_scores(trace_path)
    record = {
        "sample_id": sample["sample_id"],
        "pair_id": sample["pair_id"],
        "class": sample["class"],
        "path": sample["path"],
        "ground_truth": sample["ground_truth"],
        "whole_truth": sample["whole_truth"],
        "local_truth": sample["local_truth"],
        "mask_path": sample["mask_path"],
        "mask_fraction": sample["mask_fraction"],
        "request_mode": mode,
        "verdict": verdict.get("verdict"),
        "whole_image_generation": verdict.get("whole_image_generation"),
        "local_manipulation": verdict.get("local_manipulation"),
        "report": verdict.get("report"),
        "synthesis": verdict.get("synthesis"),
        "certainty": verdict.get("certainty"),
        "expert_calls": result["expert_call_count"],
        "model_turns": result["model_turn_count"],
        "skipped_duplicate_calls": result["skipped_duplicate_calls"],
        "halting_reason": result["halting_reason"],
        "weighted_cost": result["weighted_cost"],
        "elapsed_s": round(elapsed, 2),
        "trace_path": str(trace_path.relative_to(ROOT)),
        "executed_order": ev["executed_order"],
        "probe_score": ev["scores"].get("probe_dino_expert"),
        "trufor_score": ev["scores"].get("trufor_expert"),
        "coverage_check": verdict.get("coverage_check"),
        "synthesis_check": verdict.get("synthesis_check"),
    }
    return record


def _run_mode(samples: list[dict], mode: str, out: Path) -> list[dict]:
    mode_dir = out / mode
    mode_dir.mkdir(parents=True, exist_ok=True)
    fsm = build_pipeline(
        "qwen", greedy=True, inference_mode="non-thinking",
        local_files_only=True, tools=("probe", "trufor"),
        request_mode=mode)
    records = []
    for index, sample in enumerate(samples, 1):
        logger = SessionLogger(sft_dir=str(mode_dir / "traces"))
        fsm._logger = logger
        t0 = time.perf_counter()
        result = fsm.run(str(ROOT / sample["path"]),
                         ground_truth=sample["ground_truth"])
        elapsed = time.perf_counter() - t0
        record = _record(sample, mode, result, elapsed)
        records.append(record)
        (mode_dir / "records.jsonl").open("a", encoding="utf-8").write(
            json.dumps(record, ensure_ascii=False) + "\n")
        print(f"[{mode} {index}/{len(samples)}] {sample['sample_id']} "
              f"verdict={record['verdict']} calls={record['expert_calls']} "
              f"turns={record['model_turns']} {elapsed:.1f}s", flush=True)
    (mode_dir / "records.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return records


def _prefetch(samples: list[dict], out: Path) -> dict:
    """Warm the TruFor cache and record independent PROBE/TruFor scores."""
    import torch
    from experts.probe_dino import ProbeDinoExpert
    from experts.trufor import TruForExpert
    from utils.image_utils import ImageUtils

    images = {sample["sample_id"]: ImageUtils.load_image(str(ROOT / sample["path"]))
              for sample in samples}
    probe = ProbeDinoExpert(device="cuda")
    reason = probe.unavailable_reason()
    if reason:
        raise SystemExit(f"PROBE unavailable: {reason}")
    probe_results = {sid: probe.analyze(image)
                     for sid, image in images.items()}
    del probe
    torch.cuda.empty_cache()

    cache = out / "trufor_raw"
    cache.mkdir(parents=True, exist_ok=True)
    trufor = TruForExpert(device="cuda", cache=True, results_dir=str(cache))
    reason = trufor.unavailable_reason()
    if reason:
        raise SystemExit(f"TruFor unavailable: {reason}")
    trufor_results = trufor.analyze_many(images, progress=True)
    scores = {
        sid: {
            "probe_score": round(float(probe_results[sid].raw_metric), 6),
            "trufor_score": round(float(trufor_results[sid].raw_metric), 6),
        }
        for sid in images
    }
    del trufor
    torch.cuda.empty_cache()
    return scores


def _summary(records: list[dict]) -> dict:
    values = list(records)
    correct = sum(1 for r in values if r["verdict"] == r["ground_truth"])
    abstain = sum(1 for r in values if r["verdict"] == "Uncertain")
    authentic = [r for r in values if r["class"] == "authentic"]
    forged = [r for r in values if r["class"] == "forged"]
    generated = [r for r in values if r["class"] == "generated"]
    calls = [int(r["expert_calls"]) for r in values]
    times = [float(r["elapsed_s"]) for r in values]
    return {
        "n": len(values),
        "correct": correct,
        "accuracy": round(correct / len(values), 4),
        "abstain": abstain,
        "coverage": round((len(values) - abstain) / len(values), 4),
        "real_false_positive": sum(1 for r in authentic if r["verdict"] == "Fake"),
        "authentic_n": len(authentic),
        "forged_missed": sum(1 for r in forged if r["verdict"] != "Fake"),
        "forged_n": len(forged),
        "generated_detected": sum(1 for r in generated if r["verdict"] == "Fake"),
        "generated_n": len(generated),
        "calls_total": sum(calls),
        "calls_mean": round(statistics.mean(calls), 3),
        "elapsed_s_total": round(sum(times), 1),
        "elapsed_s_mean": round(statistics.mean(times), 2),
        "elapsed_s_median": round(statistics.median(times), 2),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(OUT))
    args = parser.parse_args()
    if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("GPU 未授权：设置 FORENSIC_ALLOW_GPU=1")
    os.environ.setdefault(
        "PROBE_WEIGHTS",
        "/root/autodl-tmp/third_party/probe/DINOv2_best_model_step_34999.pth")
    os.environ.setdefault("TRUFOR_HOME", "/root/autodl-tmp/third_party/TruFor")
    os.environ.setdefault("TRUFOR_PYTHON", "/root/miniconda3/bin/python")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    cache = out / "trufor_raw"
    os.environ["TRUFOR_RESULTS"] = str(cache)
    samples = build_samples()
    if len(samples) != 20:
        raise SystemExit(f"expected 20 samples, got {len(samples)}")
    (out / "manifest.json").write_text(
        json.dumps({"schema": "dual_mode_matrix20/1",
                    "created_at": datetime.now().isoformat(timespec="seconds"),
                    "samples": samples}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    if (out / "fast/records.json").exists() or (out / "deep/records.json").exists():
        raise SystemExit(f"{out} already has records; use a new --out")
    print("[prefetch] PROBE/TruFor scores and TruFor cache", flush=True)
    independent_scores = _prefetch(samples, out)
    (out / "independent_scores.json").write_text(
        json.dumps(independent_scores, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    fast = _run_mode(samples, "fast", out)
    deep = _run_mode(samples, "deep", out)

    fast_by = {r["sample_id"]: r for r in fast}
    deep_by = {r["sample_id"]: r for r in deep}
    rows = []
    for sample in samples:
        f, d = fast_by[sample["sample_id"]], deep_by[sample["sample_id"]]
        rows.append({
            **sample,
            "probe_score": independent_scores[sample["sample_id"]]["probe_score"],
            "trufor_score": independent_scores[sample["sample_id"]]["trufor_score"],
            "fast_verdict": f["verdict"],
            "fast_calls": f["expert_calls"],
            "fast_turns": f["model_turns"],
            "fast_time_s": f["elapsed_s"],
            "fast_order": "→".join(f["executed_order"]),
            "fast_report": f["report"],
            "deep_verdict": d["verdict"],
            "deep_whole": d["whole_image_generation"],
            "deep_local": d["local_manipulation"],
            "deep_calls": d["expert_calls"],
            "deep_turns": d["model_turns"],
            "deep_time_s": d["elapsed_s"],
            "deep_order": "→".join(d["executed_order"]),
            "deep_report": d["report"],
            "deep_synthesis": d["synthesis"],
            "fast_correct": f["verdict"] == sample["ground_truth"],
            "deep_correct": d["verdict"] == sample["ground_truth"],
            "verdict_changed": f["verdict"] != d["verdict"],
        })
    fields = list(rows[0])
    with (out / "per_image.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    fast_sum, deep_sum = _summary(fast), _summary(deep)
    fast_probe_low_real = [
        row for row in rows
        if row["class"] == "forged"
        and row["fast_verdict"] == "Real"
        and (row["probe_score"] or 0) < 0.5
    ]
    deep_recovered = [
        row for row in fast_probe_low_real
        if row["deep_verdict"] == "Fake"
    ]
    deep_extra = [row for row in rows if row["deep_calls"] > row["fast_calls"]]
    deep_changed = [row for row in rows if row["verdict_changed"]]
    same_verdict_more_calls = [
        row for row in rows
        if not row["verdict_changed"] and row["deep_calls"] > row["fast_calls"]
    ]
    comparison = {
        "schema": "dual_mode_matrix20_comparison/1",
        "fast": fast_sum,
        "deep": deep_sum,
        "delta": {
            "correct": deep_sum["correct"] - fast_sum["correct"],
            "abstain": deep_sum["abstain"] - fast_sum["abstain"],
            "calls": deep_sum["calls_total"] - fast_sum["calls_total"],
            "time_s": deep_sum["elapsed_s_total"] - fast_sum["elapsed_s_total"],
        },
        "fast_savings": {
            "calls": deep_sum["calls_total"] - fast_sum["calls_total"],
            "calls_pct": round((deep_sum["calls_total"] - fast_sum["calls_total"])
                               / deep_sum["calls_total"] * 100, 1),
            "time_s": round(deep_sum["elapsed_s_total"] - fast_sum["elapsed_s_total"], 1),
            "time_pct": round((deep_sum["elapsed_s_total"] - fast_sum["elapsed_s_total"])
                              / deep_sum["elapsed_s_total"] * 100, 1),
        },
        "fast_probe_low_real": fast_probe_low_real,
        "deep_recovered": deep_recovered,
        "deep_extra_calls": deep_extra,
        "deep_changed_verdict": deep_changed,
        "same_verdict_more_calls": same_verdict_more_calls,
        "per_image": rows,
    }
    (out / "comparison.json").write_text(
        json.dumps(comparison, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    lines = [
        "# 20 张图 fast/deep 配对对照",
        "",
        f"- 样本：8 对 AutoSplice 同源（真图 + 局部篡改）+ 4 张 GenImage 生成图；"
        "配对/mask 只用于离线统计。",
        f"- fast：{fast_sum['correct']}/20 判对，弃权 {fast_sum['abstain']}，"
        f"调用 {fast_sum['calls_total']}，总耗时 {fast_sum['elapsed_s_total']} s。",
        f"- deep：{deep_sum['correct']}/20 判对，弃权 {deep_sum['abstain']}，"
        f"调用 {deep_sum['calls_total']}，总耗时 {deep_sum['elapsed_s_total']} s。",
        f"- fast 比 deep 少调用 {comparison['fast_savings']['calls']} 次"
        f"（{comparison['fast_savings']['calls_pct']}%），"
        f"少耗时 {comparison['fast_savings']['time_s']} s"
        f"（{comparison['fast_savings']['time_pct']}%）。",
        "",
        "## 指标",
        "",
        "| 指标 | fast | deep |",
        "|---|---:|---:|",
        f"| 总体判对/20 | {fast_sum['correct']} | {deep_sum['correct']} |",
        f"| 弃权 | {fast_sum['abstain']} | {deep_sum['abstain']} |",
        f"| coverage | {fast_sum['coverage']} | {deep_sum['coverage']} |",
        f"| 真图误报/8 | {fast_sum['real_false_positive']} | {deep_sum['real_false_positive']} |",
        f"| 篡改图总体漏检/8 | {fast_sum['forged_missed']} | {deep_sum['forged_missed']} |",
        f"| 生成图检出/4 | {fast_sum['generated_detected']} | {deep_sum['generated_detected']} |",
        f"| 调用总数/均值 | {fast_sum['calls_total']}/{fast_sum['calls_mean']} | "
        f"{deep_sum['calls_total']}/{deep_sum['calls_mean']} |",
        f"| 总耗时/均值 | {fast_sum['elapsed_s_total']}/{fast_sum['elapsed_s_mean']} | "
        f"{deep_sum['elapsed_s_total']}/{deep_sum['elapsed_s_mean']} |",
        "",
        "## 逐图",
        "",
        "| sample | 类别 | PROBE | TruFor | fast 调用/轮次/判定 | deep 调用/轮次/判定 | 改变 |",
        "|---|---|---:|---:|---|---|---|",
    ]
    for row in rows:
        lines.append(
            f"| `{row['sample_id']}` | {row['class']} | {row['probe_score']:.4f} | "
            f"{row['trufor_score']:.4f} | {row['fast_order']} / {row['fast_turns']} / "
            f"**{row['fast_verdict']}** | {row['deep_order']} / {row['deep_turns']} / "
            f"**{row['deep_verdict']}** | {row['verdict_changed']} |")
    lines += [
        "",
        "## 快判低 PROBE 判 Real、深判补测挽回",
        "",
        f"- fast 在 PROBE<0.5 的篡改图上判 Real：**{len(fast_probe_low_real)}** 条；"
        f"其中 deep 改为 Fake：**{len(deep_recovered)}** 条。",
    ]
    for row in fast_probe_low_real:
        lines.append(f"  - `{row['sample_id']}`：PROBE {row['probe_score']:.4f}，"
                     f"fast Real；deep {row['deep_verdict']}，"
                     f"TruFor {row['trufor_score']:.4f}，调用 "
                     f"{row['fast_calls']}→{row['deep_calls']}。")
    lines += [
        "",
        "## 深判额外调用",
        "",
        f"- deep 比 fast 多调用：**{len(deep_extra)}/20** 条；"
        f"总体结论改变：**{len(deep_changed)}** 条；"
        f"结论不变但调用更多：**{len(same_verdict_more_calls)}** 条。",
    ]
    for row in deep_changed:
        lines.append(f"  - `{row['sample_id']}`：{row['fast_verdict']} → "
                     f"{row['deep_verdict']}；fast {row['fast_order']}，"
                     f"deep {row['deep_order']}。")
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "fast": fast_sum, "deep": deep_sum,
                      "fast_savings": comparison["fast_savings"],
                      "fast_probe_low_real": len(fast_probe_low_real),
                      "deep_recovered": len(deep_recovered),
                      "deep_changed": len(deep_changed)},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
