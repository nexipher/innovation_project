#!/usr/bin/env python3
"""§14.173 build compact local HTML workbench for standardized 80-image comparison."""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import zipfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PILOT = ROOT / "sft_data/pilot50_cross_domain_14171_20261222"
PILOT_CAT = ROOT / "sft_data/catnet_pilot50_14172_20261222"
STD_EXP = ROOT / "sft_data/eval30_standardized_14173_20261222"
OLD_EXP = ROOT / "sft_data/eval30_cross_domain_14173_20261222"
PILOT_DATA = ROOT / "dataset/pilot50"
STD_DATA = ROOT / "dataset/eval30_standardized"
THRESHOLDS = ("0.5", "0.75", "0.9")


def _read_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def _read_csv(p):
    with open(p, encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def _load_records(root: Path, group: str) -> dict:
    out = {}
    for batch in ("batch1", "batch2"):
        p = root / group / batch / "records.json"
        if p.exists():
            for rec in _read_json(p):
                out[rec["sample_id"]] = rec
    return out


def _load_audits(path: Path) -> dict:
    out = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                item = json.loads(line)
                out[item["sample_id"]] = item.get("audit") or {}
    return out


def _copy(src: Path | None, dst: Path) -> bool:
    if src and src.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        return True
    return False


def _parse_path(p) -> Path | None:
    if not p:
        return None
    q = Path(str(p))
    return q if q.is_absolute() else ROOT / q


def _draw_boxes(image_path: Path, boxes: list[dict], out_path: Path, color):
    img = cv2.imread(str(image_path))
    if img is None:
        return False
    h, w = img.shape[:2]
    for item in boxes or []:
        bbox = item.get("bbox_normalized_1000")
        if not (isinstance(bbox, (list, tuple)) and len(bbox) == 4):
            continue
        y0, x0, y1, x1 = [float(v) for v in bbox]
        p0 = (max(0, int(round(x0 / 1000 * w))), max(0, int(round(y0 / 1000 * h))))
        p1 = (min(w - 1, int(round(x1 / 1000 * w))), min(h - 1, int(round(y1 / 1000 * h))))
        cv2.rectangle(img, p0, p1, color, 2)
        label = str(item.get("candidate_id") or "")
        cv2.putText(img, label, (p0[0], max(14, p0[1] - 4)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_path), img, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return True


def _make_overlay(image_path: Path, mask_path: Path, out_path: Path):
    img = cv2.imread(str(image_path))
    if img is None:
        return False
    h, w = img.shape[:2]
    try:
        with Image.open(mask_path) as im:
            m = np.asarray(im.convert("L"))
        if m.shape[:2] != (h, w):
            m = cv2.resize(m, (w, h), interpolation=cv2.INTER_NEAREST)
    except Exception:  # noqa: BLE001
        return False
    overlay = img.copy()
    red = np.zeros_like(img); red[:, :, 2] = 255
    mb = m > 0
    overlay[mb] = (0.45 * overlay[mb] + 0.55 * red[mb]).astype(np.uint8)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_path), overlay)
    return True


def _compact_events(audit: dict) -> list[dict]:
    out = []
    for ev in (audit or {}).get("investigation_events") or []:
        kind = ev.get("kind")
        if kind not in ("expert_request", "expert_measurement", "expert_failure",
                        "first_verdict_attempt", "feedback", "termination",
                        "unavailable_tool_request", "duplicate_call_skipped"):
            continue
        out.append({
            "seq": ev.get("seq"), "turn": ev.get("turn"), "kind": kind,
            "tool": ev.get("tool"), "trigger": ev.get("trigger"),
            "role": ev.get("pim_call_role"), "status": ev.get("request_status"),
            "feedback": ev.get("feedback_kind"), "verdict": ev.get("verdict"),
            "local": ev.get("local_manipulation"),
            "evidence_id": ev.get("evidence_id"),
        })
    return out


def _compact_evidence(trace: dict | None) -> list[dict]:
    out = []
    if not trace:
        return out
    for tok in trace.get("evidence_chain") or []:
        if not isinstance(tok, dict):
            continue
        out.append({
            "call_id": tok.get("call_id"), "source": tok.get("source"),
            "evidence_id": tok.get("evidence_id"), "status": tok.get("status"),
            "support": tok.get("support"), "strength": tok.get("strength"),
            "raw_metric": tok.get("raw_metric"),
            "candidate_count": len(tok.get("candidate_regions") or []),
        })
    return out


def _trace_for_rec(rec: dict):
    tp = rec.get("trace_path") if rec else None
    p = _parse_path(tp)
    if p and p.exists():
        try:
            return _read_json(p)
        except Exception:  # noqa: BLE001
            return None
    return None


def _f(v):
    if v in (None, "", "None", "NaN", "nan"):
        return None
    try:
        x = float(v)
        return None if x != x else x
    except Exception:  # noqa: BLE001
        return None


def _b(v):
    return str(v).strip().lower() == "true"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=STD_EXP / "workbench80")
    ap.add_argument("--zip", type=Path, default=STD_EXP / "eval80_workbench_14173.zip")
    ap.add_argument("--analysis80", type=Path, default=STD_EXP / "analysis80")
    args = ap.parse_args()
    wb = args.out
    assets = wb / "assets"
    for sub in ("images", "masks", "overlays", "trufor", "pim", "catnet", "candidates"):
        (assets / sub).mkdir(parents=True, exist_ok=True)
    rows = _read_csv(args.analysis80 / "per_image_80.csv")
    summary80 = _read_json(args.analysis80 / "summary.json") if (args.analysis80 / "summary.json").exists() else {}
    recs = {
        "A_old": _load_records(PILOT, "A_probe"), "B_old": _load_records(PILOT, "B_trufor"),
        "C_old": _load_records(PILOT, "C_pim"), "D_old": _load_records(PILOT, "D_fast"),
        "E_old": _load_records(PILOT, "E_deep"), "F_old": _load_records(PILOT_CAT, "CAT_net"),
        "A_new": _load_records(STD_EXP, "A_probe"), "B_new": _load_records(STD_EXP, "B_trufor"),
        "C_new": _load_records(STD_EXP, "C_pim"), "F_new": _load_records(STD_EXP, "CAT_net"),
        "D_new": _load_records(STD_EXP, "D_fast"), "E_new": _load_records(STD_EXP, "E_deep"),
        "A_old_unstd": _load_records(OLD_EXP, "A_probe"),
    }
    audits = {
        "D_old": _load_audits(PILOT / "analysis/audit_D_fast.jsonl"),
        "E_old": _load_audits(PILOT / "analysis/audit_E_deep.jsonl"),
        "D_new": _load_audits(STD_EXP / "analysis_base/audit_D_fast.jsonl"),
        "E_new": _load_audits(STD_EXP / "analysis_base/audit_E_deep.jsonl"),
    }
    data = []
    for row in rows:
        sid = row["sample_id"]
        cohort = row.get("cohort")
        old = cohort == "original50"
        suffix = "old" if old else "new"
        data_root = PILOT_DATA if old else STD_DATA
        image_rel = row.get("image_path") or ""
        image_path = ROOT / image_rel if image_rel and (ROOT / image_rel).exists() else None
        if image_path is None:
            image_path = data_root / "images" / f"{sid}.jpg"
        # rows always have mask_path or mask; resolve against standard data root
        mask_rel = row.get("mask_path")
        if mask_rel and str(mask_rel).startswith("dataset/"):
            mask_path = ROOT / mask_rel
        elif mask_rel:
            mask_path = data_root / mask_rel
        else:
            mask_path = None
        orig_out = assets / "images" / f"{sid}.jpg"
        orig_out.parent.mkdir(parents=True, exist_ok=True)
        if image_path.exists():
            shutil.copy2(image_path, orig_out)
        images = {"original": f"assets/images/{sid}.jpg"}
        if mask_path and mask_path.exists():
            mout = assets / "masks" / f"{sid}.png"
            _copy(mask_path, mout)
            images["mask"] = f"assets/masks/{sid}.png"
            ov = assets / "overlays" / f"{sid}.jpg"
            if _make_overlay(image_path, mask_path, ov):
                images["overlay"] = f"assets/overlays/{sid}.jpg"
        br = recs[f"B_{suffix}"].get(sid, {}).get("trufor") or {}
        cr = recs[f"C_{suffix}"].get(sid, {}).get("pim") or {}
        fr = recs[f"F_{suffix}"].get(sid, {}).get("catnet") or {}
        dr = recs[f"D_{suffix}"].get(sid, {})
        er = recs[f"E_{suffix}"].get(sid, {})
        ar = recs[f"A_{suffix}"].get(sid, {})
        # copy maps
        for key, rel, sub, fname in (
                ("trufor_anomaly", br.get("anomaly_map_png"), "trufor", f"{sid}__trufor_anomaly.png"),
                ("trufor_reliability", br.get("reliability_map_png"), "trufor", f"{sid}__trufor_reliability.png"),
                ("pim_response", cr.get("response_map_png"), "pim", f"{sid}__pim_response.png"),
                ("catnet_heatmap", fr.get("heatmap_png"), "catnet", f"{sid}__catnet_heatmap.png"),
                ("catnet_mask", fr.get("mask_png"), "catnet", f"{sid}__catnet_mask_0.5.png")):
            src = _parse_path(rel)
            if src and src.exists():
                dst = assets / sub / fname
                if _copy(src, dst):
                    images[key] = f"assets/{sub}/{fname}"
        # candidate overlays
        for name, cands, col in (("B", br.get("candidates") or [], (0, 255, 255)),
                                 ("C", cr.get("candidates") or [], (0, 140, 255)),
                                 ("CAT", fr.get("candidates") or [], (255, 0, 255))):
            dst = assets / "candidates" / f"{sid}__{name}.jpg"
            if _draw_boxes(image_path, cands, dst, col):
                images[f"{name}_candidates"] = f"assets/candidates/{dst.name}"
        tr_d = _trace_for_rec(dr)
        tr_e = _trace_for_rec(er)
        aud_d = audits[f"D_{suffix}"].get(sid) or {}
        aud_e = audits[f"E_{suffix}"].get(sid) or {}
        tags = []
        # expert misses / hits
        if _b(row.get("score_primary")) and row.get("local") == "Tampered":
            th = _b(row.get("TruFor_hit_0.5")); ph = _b(row.get("PIM_hit_0.5")); ch = _b(row.get("CAT-Net_hit_0.5"))
            if not th: tags.append("TruFor_miss")
            if not ph: tags.append("PIM_miss")
            if not ch: tags.append("CAT_Net_miss")
            if not th and not ph: tags.append("existing_both_miss")
            if (th or ph) and not ch: tags.append("existing_hit_CAT_miss")
            if not th and not ph and not ch: tags.append("all_three_miss")
            if not th and not ph and ch: tags.append("existing_both_miss_CAT_hit")
            if th and ph and ch: tags.append("all_three_hit")
        if _b(row.get("score_primary")) and row.get("local") == "Not tampered":
            if _b(row.get("CAT-Net_has_high_0.5")): tags.append("CAT_response_unedited")
        for prefix, label in (("A_probe", "A"), ("D_fast", "D"), ("E_deep", "E")):
            out = row.get(f"{prefix}_overall_outcome")
            if out == "error": tags.append(f"{label}_overall_error")
            if out == "active_abstain": tags.append(f"{label}_overall_abstain")
        for prefix, label in (("B_trufor", "B"), ("E_deep", "E")):
            out = row.get(f"{prefix}_local_outcome")
            if out == "error": tags.append(f"{label}_local_error")
            if out == "active_abstain": tags.append(f"{label}_local_abstain")
        if row.get("D_fast_local_outcome") == "active_abstain": tags.append("D_local_abstain")
        # probe old/new comparison for resized extended images
        probe_old = None
        if not old:
            old_sid = row.get("original_sample_id")
            old_rec = recs["A_old_unstd"].get(old_sid) or {}
            probe_old = (old_rec.get("probe") or {}).get("raw_score")
        def metrics_for(th):
            out = {}
            for method in ("TruFor", "PIM", "CAT-Net"):
                mf = method.replace("-", "_")
                # catnet analyzer columns use TruFor_/PIM_/CAT-Net_
                keym = method
                out[method] = {
                    "has_high": _b(row.get(f"{keym}_has_high_{th}")),
                    "hit": _b(row.get(f"{keym}_hit_{th}")),
                    "iou_bbox": _f(row.get(f"{keym}_iou_bbox_{th}")),
                    "mask_coverage": _f(row.get(f"{keym}_mask_coverage_{th}")),
                    "high_fraction": _f(row.get(f"{keym}_high_fraction_{th}")),
                    "high_fraction_in_mask": _f(row.get(f"{keym}_high_fraction_in_mask_{th}")),
                    "peak": _f(row.get(f"{keym}_peak_{th}")),
                    "pixel_iou": _f(row.get(f"{keym}_pixel_iou_{th}")),
                    "pixel_f1": _f(row.get(f"{keym}_pixel_f1_{th}")),
                    "tp": int(float(row.get(f"{keym}_pixel_tp_{th}") or 0)),
                    "fp": int(float(row.get(f"{keym}_pixel_fp_{th}") or 0)),
                    "fn": int(float(row.get(f"{keym}_pixel_fn_{th}") or 0)),
                }
            return out
        entry = {
            "sample_id": sid, "cohort": cohort,
            "original_sample_id": row.get("original_sample_id", sid),
            "dataset": row.get("dataset"), "source_id": row.get("source_id"),
            "truth_group": row.get("truth_group") or row.get("group"),
            "truth_label": row.get("label"), "truth_local": row.get("local"),
            "score_primary": _b(row.get("score_primary")),
            "mask_kind": row.get("mask_kind"), "mask_ratio": _f(row.get("mask_ratio")),
            "notes": row.get("notes"),
            "width": int(float(row.get("width") or 0)),
            "height": int(float(row.get("height") or 0)),
            "original_width": int(float(row.get("original_width") or row.get("width") or 0)),
            "original_height": int(float(row.get("original_height") or row.get("height") or 0)),
            "resized": _b(row.get("resized")), "scale": _f(row.get("scale")),
            "source_archive": row.get("source_archive"), "source_member": row.get("source_member"),
            "images": images, "tags": sorted(set(tags)),
            "A": {"score": _f(row.get("A_probe_score")),
                  "decision": row.get("A_probe_decision"), "band": row.get("A_probe_band"),
                  "outcome": row.get("A_probe_overall_outcome"),
                  "old_score": probe_old,
                  "score_delta": (_f(row.get("A_probe_score")) - probe_old)
                  if probe_old is not None and _f(row.get("A_probe_score")) is not None else None,
                  "old_decision": (recs["A_old_unstd"].get(row.get("original_sample_id")) or {}).get("probe", {}).get("decision") if not old else None,
                  "reused": bool(ar.get("reused_from_unstandardized_14173"))},
            "B": {"score": br.get("score"), "local_decision": br.get("local_decision"),
                  "strong_candidate": br.get("strong_candidate"),
                  "strength_basis": br.get("strength_basis"),
                  "candidates": br.get("candidates") or [],
                  "stats": br.get("stats")},
            "C": {"has_image_level_score": False,
                  "peak": (cr.get("stats") or {}).get("anomaly_peak"),
                  "high_fraction": (cr.get("stats") or {}).get("high_response_fraction"),
                  "threshold_diagnostics": cr.get("threshold_diagnostics"),
                  "candidates": cr.get("candidates") or []},
            "CAT": {"has_image_level_score": False,
                    "peak": (fr.get("stats") or {}).get("anomaly_peak"),
                    "mean": (fr.get("stats") or {}).get("anomaly_mean"),
                    "high_fraction": (fr.get("stats") or {}).get("high_response_fraction"),
                    "threshold_diagnostics": fr.get("threshold_diagnostics"),
                    "candidates": fr.get("candidates") or [],
                    "stats": fr.get("stats"),
                    "preprocess_s": fr.get("preprocess_s"), "inference_s": fr.get("inference_s"),
                    "elapsed_s": fr.get("elapsed_s"),
                    "cuda_peak_allocated_mb": fr.get("cuda_peak_allocated_mb")},
            "D": {"verdict": dr.get("verdict"), "local": dr.get("local_manipulation"),
                  "verdict_status": dr.get("verdict_status"),
                  "report": dr.get("report"), "reasoning": dr.get("reasoning"),
                  "synthesis": dr.get("synthesis"),
                  "executed_order": dr.get("executed_order"), "first_tool": dr.get("first_tool"),
                  "expert_calls": dr.get("expert_calls"), "model_turns": dr.get("model_turns"),
                  "halting_reason": dr.get("halting_reason"), "elapsed_s": dr.get("elapsed_s"),
                  "pim_called": dr.get("pim_called"), "format_retries": dr.get("format_retries"),
                  "verdict_validation_failed": dr.get("verdict_validation_failed"),
                  "suspicious_regions": dr.get("suspicious_regions") or [],
                  "events": _compact_events(aud_d),
                  "evidence": _compact_evidence(tr_d),
                  "evidence_audit": aud_d.get("evidence_audit"),
                  "abstention": aud_d.get("abstention_reasons"),
                  "spatial": aud_d.get("spatial_evidence_audit"),
                  "overall_outcome": row.get("D_fast_overall_outcome")},
            "E": {"verdict": er.get("verdict"), "local": er.get("local_manipulation"),
                  "verdict_status": er.get("verdict_status"),
                  "report": er.get("report"), "reasoning": er.get("reasoning"),
                  "synthesis": er.get("synthesis"),
                  "executed_order": er.get("executed_order"), "first_tool": er.get("first_tool"),
                  "expert_calls": er.get("expert_calls"), "model_turns": er.get("model_turns"),
                  "halting_reason": er.get("halting_reason"), "elapsed_s": er.get("elapsed_s"),
                  "pim_called": er.get("pim_called"), "format_retries": er.get("format_retries"),
                  "verdict_validation_failed": er.get("verdict_validation_failed"),
                  "suspicious_regions": er.get("suspicious_regions") or [],
                  "events": _compact_events(aud_e),
                  "evidence": _compact_evidence(tr_e),
                  "evidence_audit": aud_e.get("evidence_audit"),
                  "abstention": aud_e.get("abstention_reasons"),
                  "spatial": aud_e.get("spatial_evidence_audit"),
                  "overall_outcome": row.get("E_deep_overall_outcome"),
                  "local_outcome": row.get("E_deep_local_outcome")},
            "metrics": {th: metrics_for(th) for th in THRESHOLDS},
        }
        data.append(entry)
    (wb / "data.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    def sj(obj):
        return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")
    # summary stats for header tiles from analysis80 summary
    summary = {
        "primary_n": summary80.get("primary_n"),
        "cord_n": summary80.get("cord_observation_n"),
        "truth_counts": summary80.get("truth_counts_full80"),
        "label_counts": summary80.get("label_counts_full80"),
        "local_counts": summary80.get("local_counts_full80"),
        "probe_scaling": summary80.get("probe_scaling_summary"),
    }
    html = _HTML.replace("__DATA__", sj(data)).replace("__SUMMARY__", sj(summary))
    (wb / "index.html").write_text(html, encoding="utf-8")
    for srcname, dstname in (("REPORT.md", "REPORT.md"),
                             ("analysis80/per_image_80.csv", "per_image_80.csv"),
                             ("analysis80/overall_metrics_by_cohort.csv", "overall_metrics_by_cohort.csv"),
                             ("analysis80/local_metrics_by_cohort.csv", "local_metrics_by_cohort.csv"),
                             ("analysis80/map_metrics_by_cohort_threshold.csv", "map_metrics_by_cohort_threshold.csv"),
                             ("analysis80/overall_metrics_by_subset.csv", "overall_metrics_by_subset.csv"),
                             ("analysis80/local_metrics_by_subset.csv", "local_metrics_by_subset.csv"),
                             ("analysis80/probe_scaling_comparison.csv", "probe_scaling_comparison.csv"),
                             ("analysis80/aiforge_pairs.csv", "aiforge_pairs.csv")):
        sp = STD_EXP / srcname
        if sp.exists():
            shutil.copy2(sp, wb / dstname)
    if args.zip:
        args.zip.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(args.zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for p in sorted(wb.rglob("*")):
                if p.is_file():
                    zf.write(p, p.relative_to(wb))
        print(f"zip {args.zip} {args.zip.stat().st_size/1e6:.2f} MB")
    print(f"workbench {wb} samples={len(data)}")
    return 0


_HTML = r'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>§14.173 标准输入 80图六组审核工作台</title>
<style>
:root{--bg:#f5f6f8;--card:#fff;--ink:#1f2937;--muted:#6b7280;--border:#e5e7eb;--accent:#2563eb;--warn:#b45309;--bad:#b91c1c;--ok:#047857}
*{box-sizing:border-box}
body{margin:0;font:13px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"PingFang SC","Microsoft YaHei",sans-serif;background:var(--bg);color:var(--ink)}
header{position:sticky;top:0;z-index:20;background:#111827;color:#fff;padding:9px 14px}
header h1{margin:0;font-size:16px;font-weight:600}
header .meta{color:#9ca3af;font-size:12px;margin-left:10px}
.tiles{display:flex;flex-wrap:wrap;gap:8px;padding:8px 14px;background:#fff;border-bottom:1px solid var(--border)}
.tile{border:1px solid var(--border);border-radius:6px;padding:6px 9px;min-width:170px;background:#fafafa}
.tile b{display:block;font-size:13px}.tile span{font-size:11px;color:var(--muted)}
.controls{display:flex;flex-wrap:wrap;gap:8px;padding:9px 14px;background:#fff;border-bottom:1px solid var(--border);position:sticky;top:43px;z-index:10}
.controls label{font-size:12px;color:var(--muted);display:flex;flex-direction:column;gap:2px}
select,input[type=search]{font:inherit;padding:4px 6px;border:1px solid var(--border);border-radius:4px;background:#fff;min-width:110px}
.count{margin-left:auto;align-self:center;color:var(--muted);font-size:12px}
main{padding:12px;display:flex;flex-direction:column;gap:8px;max-width:1950px;margin:0 auto}
.sample{background:var(--card);border:1px solid var(--border);border-radius:6px;overflow:hidden}
.sample summary{cursor:pointer;padding:7px 10px;display:flex;flex-wrap:wrap;gap:7px;align-items:center;list-style:none}
.sample summary::-webkit-details-marker{display:none}
.sid{font-family:ui-monospace,Menlo,monospace;font-weight:600}
.tag{display:inline-block;padding:1px 6px;border-radius:10px;font-size:11px;background:#eef2ff;color:#3730a3;white-space:nowrap}
.tag.dataset{background:#ecfdf5;color:#065f46}.tag.bad{background:#fef2f2;color:var(--bad)}.tag.ok{background:#ecfdf5;color:var(--ok)}.tag.warn{background:#fffbeb;color:var(--warn)}.tag.muted{background:#f3f4f6;color:#4b5563}
.body{padding:8px 10px 12px;border-top:1px solid var(--border)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(430px,1fr));gap:10px}
.panel{border:1px solid var(--border);border-radius:5px;padding:7px}
.panel h3{font-size:12px;margin:0 0 6px;color:#374151}
.thumbs{display:flex;flex-wrap:wrap;gap:6px}
.thumb{position:relative;background:#111;border-radius:4px;overflow:hidden;max-width:100%}
.thumb img{display:block;max-height:230px;max-width:100%;object-fit:contain}
.thumb .cap{position:absolute;left:0;bottom:0;background:rgba(0,0,0,.62);color:#fff;font-size:10px;padding:1px 5px}
.kv{font-size:12px;color:#374151;margin:2px 0}.kv b{color:#111827}
pre{white-space:pre-wrap;word-break:break-word;background:#f9fafb;border:1px solid var(--border);border-radius:4px;padding:6px;margin:4px 0;font-size:11.5px;max-height:200px;overflow:auto}
table.m{width:100%;border-collapse:collapse;font-size:11px;margin-top:4px}
table.m th,table.m td{border:1px solid var(--border);padding:2px 4px;text-align:left;vertical-align:top}
table.m th{background:#f9fafb;color:#4b5563}
.small{font-size:11px;color:var(--muted)}
details.sub{margin:4px 0}details.sub summary{cursor:pointer;color:var(--accent);font-size:12px}
@media(max-width:700px){.grid{grid-template-columns:1fr}.controls{position:static}}
</style>
</head>
<body>
<header><h1>§14.173 标准评测输入 80图六组审核工作台</h1><span class="meta">原50（§14.171/§14.172）+ 新30（统一最大长边2048 / 2,359,296像素 JPEG-q95；14张重编码缩放）</span></header>
<div class="tiles" id="tiles"></div>
<div class="controls">
  <label>数据集<select id="f_dataset"><option value="">全部</option></select></label>
  <label>真假(Real/Fake)<select id="f_label"><option value="">全部</option></select></label>
  <label>真实性类别(R/G/T/E)<select id="f_group"><option value="">全部</option></select></label>
  <label>来源队列<select id="f_cohort"><option value="">全部</option></select></label>
  <label>专家漏检<select id="f_miss"><option value="">全部</option></select></label>
  <label>Agent误判<select id="f_err"><option value="">全部</option></select></label>
  <label>弃权<select id="f_abst"><option value="">全部</option></select></label>
  <label>阈值<select id="f_th"><option value="0.5">0.5</option><option value="0.75">0.75</option><option value="0.9">0.9</option></select></label>
  <label>搜索 sample_id / source<input id="f_search" type="search" placeholder="sample id / source"/></label>
  <span class="count" id="count"></span>
</div>
<main id="main"></main>
<script>
const DATA = __DATA__;
const SUMMARY = __SUMMARY__;
function esc(x){return String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function fmt(v,d=3){return (v===null||v===undefined||Number.isNaN(Number(v)))?'N/A':Number(v).toFixed(d);}
function pct(v){return (v===null||v===undefined||Number.isNaN(Number(v)))?'N/A':(100*Number(v)).toFixed(1)+'%';}
function imgTag(src,cap){ if(!src) return ''; return `<div class="thumb"><img loading="lazy" src="${esc(src)}"><span class="cap">${esc(cap)}</span></div>`; }
function candTable(cands){
  if(!cands||!cands.length) return '<div class="small">无高响应候选</div>';
  return `<table class="m"><tr><th>ID</th><th>bbox</th><th>来源</th><th>区域响应</th><th>面积占比</th><th>强</th></tr>`+
   cands.map(c=>`<tr><td>${esc(c.candidate_id)}</td><td>[${(c.bbox_normalized_1000||[]).join(', ')}]</td><td>${esc((c.sources||[]).join('/'))}</td><td>${fmt(c.mean_response)}</td><td>${fmt(c.area_fraction,4)}</td><td>${c.strong_candidate?'★':''}</td></tr>`).join('')+`</table>`;
}
function eventsTable(events){
  if(!events||!events.length) return '<div class="small">无事件</div>';
  return `<table class="m"><tr><th>#</th><th>轮</th><th>类型</th><th>工具/反馈</th><th>触发</th><th>角色</th><th>状态/裁决</th></tr>`+
    events.map(e=>`<tr><td>${e.seq}</td><td>${e.turn??''}</td><td>${esc(e.kind)}</td><td>${esc(e.tool||e.feedback||e.verdict||'')}</td><td>${esc(e.trigger||'')}</td><td>${esc(e.role||'')}</td><td>${esc(e.status||e.local||'')}</td></tr>`).join('')+`</table>`;
}
function evidenceTable(ev){
  if(!ev||!ev.length) return '<div class="small">无 trace evidence</div>';
  return `<table class="m"><tr><th>call</th><th>source</th><th>id</th><th>status</th><th>support</th><th>strength</th><th>raw</th><th>cands</th></tr>`+
    ev.map(e=>`<tr><td>${esc(e.call_id)}</td><td>${esc(e.source)}</td><td>${esc(e.evidence_id)}</td><td>${esc(e.status)}</td><td>${esc(e.support)}</td><td>${fmt(e.strength)}</td><td>${fmt(e.raw_metric,4)}</td><td>${esc(e.candidate_count)}</td></tr>`).join('')+`</table>`;
}
function auditText(ab){
  if(!ab) return '';
  const parts=[];
  for(const dim of ['overall','local']){
    const x=ab[dim]||{};
    if(!x.label_uncertain) continue;
    parts.push(`<div class="kv"><b>${dim} Uncertain</b>: ${esc(x.abstention_kind)} / primary=${esc(x.primary_reason)} / upper=${esc(x.upper_category)} / sub=${esc((x.subreasons||[]).map(s=>s.code||s).join(','))}</div>`);
  }
  return parts.join('')||'<div class="small">无弃权</div>';
}
function metricTable(d,th){
  let rows='';
  for(const m of ['TruFor','PIM','CAT-Net']){
    const x=((d.metrics||{})[th]||{})[m]||{};
    rows+=`<tr><td>${m}</td><td>${x.has_high?'是':'否'}</td><td>${x.hit?'<b>命中</b>':'漏检'}</td><td>${fmt(x.iou_bbox)}</td><td>${fmt(x.mask_coverage)}</td><td>${fmt(x.pixel_iou)}</td><td>${fmt(x.pixel_f1)}</td><td>${esc(x.tp??'-')}/${esc(x.fp??'-')}/${esc(x.fn??'-')}</td><td>${pct(x.high_fraction)}</td><td>${fmt(x.peak,4)}</td></tr>`;
  }
  rows+=`<tr><td>E深判(现)</td><td colspan="2">${esc(d.E.verdict||'-')}/${esc(d.E.local||'-')}</td><td colspan="2">outcome overall=${esc(d.E.overall_outcome||'-')} local=${esc(d.E.local_outcome||'-')}</td><td colspan="5">累计合成与局部输出见下方</td></tr>`;
  return `<table class="m"><tr><th>方法</th><th>高响应</th><th>bbox hit</th><th>bbox IoU</th><th>mask覆盖</th><th>像素IoU</th><th>像素F1</th><th>TP/FP/FN</th><th>高响应面积</th><th>peak</th></tr>${rows}</table>`;
}
function fillSelect(id, values){const sel=document.getElementById(id);for(const v of values){const o=document.createElement('option');o.value=v;o.textContent=v;sel.appendChild(o);}}
const dsVals=[...new Set(DATA.map(d=>d.dataset))].sort();
const grpVals=[...new Set(DATA.map(d=>d.truth_group||'CORD/NA'))].sort();
const labVals=[...new Set(DATA.map(d=>d.truth_label||'NA'))].sort();
const cohVals=[...new Set(DATA.map(d=>d.cohort))].sort();
const missTags=['TruFor_miss','PIM_miss','CAT_Net_miss','existing_both_miss','existing_hit_CAT_miss','all_three_miss','existing_both_miss_CAT_hit','all_three_hit'];
const errTags=['A_overall_error','D_overall_error','E_overall_error','B_local_error','E_local_error'];
const abstTags=['A_overall_abstain','D_overall_abstain','E_overall_abstain','D_local_abstain','E_local_abstain'];
fillSelect('f_dataset',dsVals);fillSelect('f_label',labVals);fillSelect('f_group',grpVals);fillSelect('f_cohort',cohVals);fillSelect('f_miss',missTags);fillSelect('f_err',errTags);fillSelect('f_abst',abstTags);
function renderTiles(){
  const s=SUMMARY||{}; const tiles=[];
  tiles.push(`<div class="tile"><b>完整80图（76主指标+4 CORD）</b><span>R ${s.truth_counts?.R??'-'} / G ${s.truth_counts?.G??'-'} / T ${s.truth_counts?.T??'-'} / E ${s.truth_counts?.E??'-'}<br>Real ${s.label_counts?.Real??'-'} / Fake ${s.label_counts?.Fake??'-'} · 局部 Tampered ${s.local_counts?.Tampered??'-'} / Not ${s.local_counts?.['Not tampered']??'-'}</span></div>`);
  const ps=s.probe_scaling||{};
  tiles.push(`<div class="tile"><b>统一预处理（仅超限14张）</b><span>重缩放/重编码 ${ps.n_resized??'-'} · 不变复用 ${ps.n_unchanged??'-'}<br>PROBE 均值|Δ| ${fmt(ps.resized_mean_abs_delta,4)} · 最大|Δ| ${fmt(ps.resized_max_abs_delta,4)}<br>跨阈值/决策改变 ${ps.n_decision_changed??'-'} · 分档改变 ${ps.n_band_changed??'-'}</span></div>`);
  tiles.push(`<div class="tile"><b>筛选提示</b><span>编辑图专家漏检：TruFor/PIM/CAT-Net miss；Agent误判：A/D/E overall error 或 B/E local error；弃权：D/E overall/local。</span></div>`);
  document.getElementById('tiles').innerHTML=tiles.join('');
}
function render(){
  const fd=document.getElementById('f_dataset').value;
  const fl=document.getElementById('f_label').value;
  const fg=document.getElementById('f_group').value;
  const fc=document.getElementById('f_cohort').value;
  const fm=document.getElementById('f_miss').value;
  const fe=document.getElementById('f_err').value;
  const fa=document.getElementById('f_abst').value;
  const fth=document.getElementById('f_th').value;
  const fs=document.getElementById('f_search').value.trim().toLowerCase();
  const main=document.getElementById('main'); main.innerHTML='';
  let shown=0;
  for(const d of DATA){
    const g=d.truth_group||'CORD/NA';
    if(fd && d.dataset!==fd) continue;
    if(fl && (d.truth_label||'NA')!==fl) continue;
    if(fg && g!==fg) continue;
    if(fc && d.cohort!==fc) continue;
    if(fm && !(d.tags||[]).includes(fm)) continue;
    if(fe && !(d.tags||[]).includes(fe)) continue;
    if(fa && !(d.tags||[]).includes(fa)) continue;
    if(fs && !(String(d.sample_id).toLowerCase().includes(fs)||String(d.original_sample_id||'').toLowerCase().includes(fs)||String(d.source_id||'').toLowerCase().includes(fs))) continue;
    shown++;
    const el=document.createElement('details'); el.className='sample';
    const tagHtml=(d.tags||[]).slice(0,12).map(t=>`<span class="tag ${t.includes('error')||t.includes('miss')?'bad':t.includes('abstain')?'warn':t.includes('hit')?'ok':'muted'}">${esc(t)}</span>`).join('');
    const pDelta = d.resized ? `<span class="tag warn">缩放 ${fmt(d.scale,4)}；原 ${d.original_width}×${d.original_height} → 标准 ${d.width}×${d.height}</span>` : `<span class="tag muted">未缩放（字节复用/≤限制）</span>`;
    const probeDelta = d.A.score_delta!=null ? `<span class="tag warn">PROBE旧=${fmt(d.A.old_score,4)} Δ=${fmt(d.A.score_delta,4)} 旧判=${esc(d.A.old_decision||'-')}</span>` : '';
    el.innerHTML=`<summary>
      <span class="sid">${esc(d.sample_id)}</span>
      <span class="tag dataset">${esc(d.dataset)}</span>
      <span class="tag">${esc(d.cohort)}</span>
      <span class="tag">${esc(g)} 真值:${esc(d.truth_label||'-')}/${esc(d.truth_local||'-')}</span>
      ${pDelta}${probeDelta}
      <span class="tag">A ${esc(d.A.decision||'-')}(${fmt(d.A.score,3)})</span>
      <span class="tag">D ${esc(d.D.verdict||'-')}/${esc(d.D.local||'-')}</span>
      <span class="tag">E ${esc(d.E.verdict||'-')}/${esc(d.E.local||'-')}</span>
      ${tagHtml}
      <span class="small">${esc(d.source_id||'')}</span>
    </summary>
    <div class="body">
      <div class="grid">
        <div class="panel"><h3>标准输入 / GT 掩码 / 叠加 · 原始=原${d.original_width}×${d.original_height} → 标准=${d.width}×${d.height} · resized=${d.resized} scale=${fmt(d.scale,4)}</h3>
          <div class="thumbs">${imgTag(d.images.original,'标准输入')}${imgTag(d.images.mask,'GT掩码')}${imgTag(d.images.overlay,'叠加')}</div>
          <div class="kv small">${esc(d.notes||'')} · original_sample_id=${esc(d.original_sample_id)} · source=${esc(d.source_id)} · archive=${esc(d.source_archive||'-')} / ${esc(d.source_member||'-')}</div>
          <div class="kv"><b>PROBE</b> ${fmt(d.A.score,4)} band=${esc(d.A.band||'-')} decision=${esc(d.A.decision||'-')} outcome=${esc(d.A.outcome||'-')} ${d.A.score_delta!=null?`· 旧分数 ${fmt(d.A.old_score,4)} Δ ${fmt(d.A.score_delta,4)} 旧判 ${esc(d.A.old_decision||'-')}`:''}</div>
        </div>
        <div class="panel"><h3>定位指标（阈值=${esc(fth)}；标准输入坐标系）</h3>
          ${metricTable(d,fth)}
          <div class="kv small">bbox hit = map≥阈值并集bbox 与 GT mask bbox IoU≥0.1（§14.112/§14.171/§14.172 口径）；像素IoU/F1 按标准输入分辨率 vs GT掩码；PIM/CAT-Net 无官方图级分数，peak不当作图级概率；CORD无GT。</div>
        </div>
        <div class="panel"><h3>TruFor：异常图 / 可靠性图 / 候选</h3>
          <div class="thumbs">${imgTag(d.images.trufor_anomaly,'TruFor异常图')}${imgTag(d.images.trufor_reliability,'TruFor可靠性图')}${imgTag(d.images.B_candidates,'TruFor候选')}</div>
          <div class="kv"><b>score</b> ${fmt(d.B.score,4)} · <b>decision</b> ${esc(d.B.local_decision||'-')} · <b>strong</b> ${esc(d.B.strong_candidate)} · ${esc(d.B.strength_basis||'')}</div>
          ${candTable(d.B.candidates)}
        </div>
        <div class="panel"><h3>PIM：响应图 / 候选（无图级分数）</h3>
          <div class="thumbs">${imgTag(d.images.pim_response,'PIM响应图')}${imgTag(d.images.C_candidates,'PIM候选')}</div>
          <div class="kv"><b>peak</b> ${fmt(d.C.peak,4)} · <b>high_frac(0.5)</b> ${pct(d.C.high_fraction)} · ${esc(JSON.stringify(d.C.threshold_diagnostics||{}))}</div>
          ${candTable(d.C.candidates)}
        </div>
        <div class="panel"><h3>CAT-Net：响应热图 / 0.5掩码 / 候选（无官方图级分数）</h3>
          <div class="thumbs">${imgTag(d.images.catnet_heatmap,'CAT-Net热图')}${imgTag(d.images.catnet_mask,'CAT-Net 0.5掩码')}${imgTag(d.images.CAT_candidates,'CAT候选')}</div>
          <div class="kv"><b>peak</b> ${fmt(d.CAT.peak,4)} · <b>high_frac(0.5)</b> ${pct(d.CAT.high_fraction)} · <b>pre/inf/total</b> ${fmt(d.CAT.preprocess_s,3)}/${fmt(d.CAT.inference_s,3)}/${fmt(d.CAT.elapsed_s,3)}s · <b>CUDA peak</b> ${fmt(d.CAT.cuda_peak_allocated_mb,1)}MB</div>
          ${candTable(d.CAT.candidates)}
        </div>
        <div class="panel"><h3>快判 D：结论 / 调用顺序 / 依据 / synthesis</h3>
          <div class="kv"><b>verdict</b> ${esc(d.D.verdict||'-')}/${esc(d.D.local||'-')} · <b>status</b> ${esc(d.D.verdict_status||'-')} · <b>order</b> ${esc((d.D.executed_order||[]).join('→'))} · <b>calls</b> ${esc(d.D.expert_calls)} · <b>turns</b> ${esc(d.D.model_turns)} · <b>stop</b> ${esc(d.D.halting_reason||'-')} · <b>elapsed</b> ${esc(d.D.elapsed_s)}s</div>
          <details class="sub" open><summary>report / synthesis</summary><div class="kv"><b>report</b></div><pre>${esc(d.D.report||'')}</pre><div class="kv"><b>synthesis</b></div><pre>${esc(d.D.synthesis||'')}</pre></details>
          <details class="sub"><summary>实际调用/事件路径</summary>${eventsTable(d.D.events)}</details>
          <details class="sub"><summary>trace 关键证据</summary>${evidenceTable(d.D.evidence)}</details>
        </div>
        <div class="panel"><h3>深判 E：结论 / 调用顺序 / 关键证据 / 独立 synthesis</h3>
          <div class="kv"><b>verdict</b> ${esc(d.E.verdict||'-')}/${esc(d.E.local||'-')} · <b>status</b> ${esc(d.E.verdict_status||'-')} · <b>order</b> ${esc((d.E.executed_order||[]).join('→'))} · <b>calls</b> ${esc(d.E.expert_calls)} · <b>turns</b> ${esc(d.E.model_turns)} · <b>stop</b> ${esc(d.E.halting_reason||'-')} · <b>elapsed</b> ${esc(d.E.elapsed_s)}s</div>
          <details class="sub" open><summary>report / reasoning / synthesis</summary><div class="kv"><b>report</b></div><pre>${esc(d.E.report||'')}</pre><div class="kv"><b>reasoning</b></div><pre>${esc(d.E.reasoning||'')}</pre><div class="kv"><b>synthesis</b></div><pre>${esc(d.E.synthesis||'')}</pre></details>
          <details class="sub"><summary>实际调用/事件路径</summary>${eventsTable(d.E.events)}</details>
          <details class="sub"><summary>trace 关键证据</summary>${evidenceTable(d.E.evidence)}</details>
        </div>
        <div class="panel"><h3>D/E 弃权原因、证据采纳与空间引用审计</h3>
          <div class="kv"><b>D abstention</b> ${auditText(d.D.abstention)}</div>
          <div class="kv"><b>E abstention</b> ${auditText(d.E.abstention)}</div>
          <details class="sub"><summary>D evidence_audit / spatial</summary><pre>${esc(JSON.stringify({evidence_audit:d.D.evidence_audit,spatial:d.D.spatial},null,2))}</pre></details>
          <details class="sub"><summary>E evidence_audit / spatial</summary><pre>${esc(JSON.stringify({evidence_audit:d.E.evidence_audit,spatial:d.E.spatial},null,2))}</pre></details>
        </div>
      </div>
    </div>`;
    main.appendChild(el);
  }
  document.getElementById('count').textContent=`显示 ${shown} / ${DATA.length} 样本`;
}
renderTiles();
for(const id of ['f_dataset','f_label','f_group','f_cohort','f_miss','f_err','f_abst','f_th','f_search']){
  document.getElementById(id).addEventListener('input',render);
  document.getElementById(id).addEventListener('change',render);
}
render();
</script>
</body>
</html>'''


if __name__ == "__main__":
    raise SystemExit(main())
