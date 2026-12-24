#!/usr/bin/env python3
"""Shared read-only helpers for §14.194 offline analyses."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from eval200_14142_common import bbox_iou, mask_data, regions_iou  # noqa: E402
from scripts.analyze_cross_domain80_14193 import (  # noqa: E402
    load_arm as load_arm80,
    load_experts as load_experts80,
    load_truth as load_truth80,
)

EXP = ROOT / "sft_data/deep_a1_validation_fix_14191_20261224"
OUT = ROOT / "sft_data/deep_validation_review_14194_20261224"
PILOT = ROOT / "sft_data/pilot50_cross_domain_14171_20261222"
EVAL30 = ROOT / "sft_data/eval30_standardized_14173_20261222"
ORIG60 = ROOT / "sft_data/original_image_context_14185_20261223"


def jload(path):
    path = Path(path)
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def load_records(paths):
    out = {}
    for p in paths:
        p = Path(p)
        if not p.exists():
            continue
        if p.suffix == ".jsonl":
            rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
        else:
            d = jload(p)
            rows = d if isinstance(d, list) else (d or {}).get("records", [])
        for r in rows:
            if isinstance(r, dict) and r.get("sample_id"):
                out[str(r["sample_id"])] = r
    return out


def load_60_records():
    import glob
    a0 = load_records(
        glob.glob(str(ORIG60 / "A1_16/records.json*"))
        + glob.glob(str(ORIG60 / "A1_remaining44/batch*/records.json*")))
    a1 = load_records(glob.glob(str(EXP / "A1Fix_60/**/records.json*"), recursive=True))
    return a0, a1


def load_truth():
    return load_truth80()


def trace_for(record):
    tp = record.get("trace_path") if isinstance(record, dict) else None
    if not tp:
        return {}
    p = Path(tp)
    if not p.is_absolute():
        p = ROOT / p
    return jload(p) or {}


def parse_messages(trace):
    """Return conversation as list of {index, role, text, images}."""
    out = []
    for i, m in enumerate(trace.get("conversations") or []):
        if not isinstance(m, dict):
            continue
        out.append({
            "index": i,
            "role": m.get("from"),
            "text": str(m.get("value") or ""),
            "images": list(m.get("image_paths") or []),
        })
    return out


def parse_calls(trace):
    return list((trace.get("metadata") or {}).get("model_calls") or [])


def assistant_action(text):
    acts = []
    for t in ("probe", "trufor", "pim"):
        if f"<call_{t}>" in (text or ""):
            acts.append(f"call_{t}")
    if "<verdict>" in (text or "") or "<conclusion>" in (text or ""):
        acts.append("verdict")
    return acts


def extract_verdict_json(text):
    """Best-effort extract final JSON object from <verdict> or <conclusion>."""
    s = text or ""
    m = re.search(r"<verdict>\s*(\{.*?\})\s*</verdict>", s, re.S)
    if not m:
        m = re.search(r"<conclusion>\s*(\{.*?\})\s*</conclusion>", s, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except Exception:
        try:
            # sometimes JSON is truncated/escaped; grab verdict/local by regex
            v = re.search(r'"verdict"\s*:\s*"([^"]+)"', m.group(1))
            l = re.search(r'"local_manipulation"\s*:\s*"([^"]+)"', m.group(1))
            return {"verdict": v.group(1) if v else None,
                    "local_manipulation": l.group(1) if l else None,
                    "_partial": True}
        except Exception:
            return None


def system_messages(messages):
    return [m for m in messages if m["role"] == "user" and m["text"].startswith("[System:")]


def local_hint_text(messages):
    for m in system_messages(messages):
        if "深判局部证据提示" in m["text"] or "局部证据复核提示" in m["text"]:
            return m["text"]
    return ""


def last_check_messages(messages):
    return [m for m in system_messages(messages) if "LAST CHECK" in m["text"]]


def evidence_messages(messages):
    out = []
    for m in messages:
        if m["role"] != "user" or m["text"].startswith("[System:"):
            continue
        t = m["text"].strip()
        if t.startswith("{") and '"evidence_id"' in t:
            try:
                d = json.loads(t)
            except Exception:
                d = {}
            out.append({"index": m["index"], "evidence_id": d.get("evidence_id"),
                        "expert": d.get("expert"), "capability": d.get("capability"),
                        "measurement": d.get("measurement"),
                        "score": d.get("score", {}).get("value") if isinstance(d.get("score"), dict) else None,
                        "raw_metric": (d.get("score") or {}).get("raw_metric") if isinstance(d.get("score"), dict) else None,
                        "images": m["images"], "text": t})
    return out


def assistant_messages(messages):
    return [m for m in messages if m["role"] == "gpt"]


def parse_turns(messages):
    """Return list of assistant turns with preceding system/evidence context."""
    turns = []
    pending_user_msgs = []
    for m in messages:
        if m["role"] == "user":
            pending_user_msgs.append(m)
        elif m["role"] == "gpt":
            turns.append({
                "index": m["index"],
                "actions": assistant_action(m["text"]),
                "verdict": extract_verdict_json(m["text"]),
                "text": m["text"],
                "preceding_user": pending_user_msgs,
            })
            pending_user_msgs = []
    return turns


def bbox_stats(bbox, sample):
    """Offline comparison of candidate bbox [y0,x0,y1,x1]/1000 with GT mask."""
    md = mask_data(sample)
    if not md or not bbox:
        return {}
    width, height, mask, truth_bbox = md
    y0, x0, y1, x1 = [float(x) for x in bbox]
    py0 = max(0, min(height - 1, int(round(y0 / 1000 * height))))
    px0 = max(0, min(width - 1, int(round(x0 / 1000 * width))))
    py1 = max(py0 + 1, min(height, int(round(y1 / 1000 * height))))
    px1 = max(px0 + 1, min(width, int(round(x1 / 1000 * width))))
    pred = np.zeros((height, width), bool)
    pred[py0:py1, px0:px1] = True
    inter = int((pred & mask).sum())
    union = int((pred | mask).sum())
    gt_area = int(mask.sum())
    pred_area = int(pred.sum())
    return {
        "bbox_pixels": [py0, px0, py1, px1],
        "bbox_iou_gt": round(float(bbox_iou([py0, px0, py1, px1], truth_bbox)), 4),
        "mask_iou_gt": round(inter / union if union else 0.0, 4),
        "gt_coverage_inside_bbox": round(inter / gt_area if gt_area else 0.0, 4),
        "bbox_precision_on_gt": round(inter / pred_area if pred_area else 0.0, 4),
        "intersects_gt": bool(inter > 0),
        "hit_iou_bbox_ge_0.1": bool(bbox_iou([py0, px0, py1, px1], truth_bbox) >= 0.1),
        "gt_mask_fraction": round(gt_area / (height * width), 4),
        "gt_bbox_pixels": truth_bbox,
    }


def bbox_pair_stats(a, b):
    if not a or not b:
        return {}
    # both normalized 1000 y0,x0,y1,x1
    return {"bbox_iou": round(float(bbox_iou(a, b)), 4),
            "intersects": not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])}


def map_gt_stats(map_array, sample, high=0.5):
    if map_array is None:
        return {}
    md = mask_data(sample)
    if not md:
        return {}
    width, height, mask, truth_bbox = md
    arr = np.asarray(map_array, dtype=np.float64)
    if arr.shape[:2] != (height, width):
        import cv2
        arr = cv2.resize(arr, (width, height), interpolation=cv2.INTER_LINEAR)
    hm = arr >= high
    ys, xs = np.where(hm)
    out = {
        "map_peak": round(float(np.nanmax(arr)), 4) if arr.size else None,
        "map_mean": round(float(np.nanmean(arr)), 4) if arr.size else None,
        "high_fraction": round(float(hm.mean()), 4),
        "high_fraction_in_gt": round(float((hm & mask).sum() / max(1, mask.sum())), 4),
        "high_pixels_on_gt_ratio": round(float((hm & mask).sum() / max(1, hm.sum())), 4),
        "gt_mean_response": round(float(arr[mask].mean()), 4) if mask.any() else None,
        "gt_peak_response": round(float(arr[mask].max()), 4) if mask.any() else None,
    }
    if hm.any():
        pred_bbox = [int(ys.min()), int(xs.min()), int(ys.max()) + 1, int(xs.max()) + 1]
        out["high_bbox_pixels"] = pred_bbox
        out["high_bbox_iou_gt"] = round(float(bbox_iou(pred_bbox, truth_bbox)), 4)
        out["high_hit"] = bool(out["high_bbox_iou_gt"] >= 0.1)
    else:
        out["high_hit"] = False
    return out


def summarize_trace(trace, record=None):
    messages = parse_messages(trace)
    turns = parse_turns(messages)
    ev = evidence_messages(messages)
    lc = last_check_messages(messages)
    sys_msgs = system_messages(messages)
    rec = record or {}
    # actions sequence
    action_seq = [{"index": t["index"], "actions": t["actions"],
                   "verdict": t["verdict"]} for t in turns]
    # verdict attempts
    verdicts = [a for a in action_seq if "verdict" in a["actions"]]
    # first assistant after each evidence source delivered
    def first_gpt_after(index):
        for t in turns:
            if t["index"] > index:
                return t
        return None
    post = {}
    for e in ev:
        g = first_gpt_after(e["index"])
        if g:
            post[e["expert"]] = {
                "assistant_index": g["index"], "actions": g["actions"],
                "verdict": g["verdict"],
                "text_excerpt": g["text"][:1800],
                "mentions_pim": bool(re.search(r"pim|PIM", g["text"])),
                "mentions_review": bool(re.search(r"补测|复核|进一步|需要.*测|调用.*pim", g["text"], re.I)),
            }
    first_verdict_attempt = rec.get("first_verdict_attempt") or {}
    # post-local first judgment: first assistant after first local evidence message
    local_ev = next((e for e in ev if e.get("expert") in ("trufor", "pim")), None)
    post_local = post.get(local_ev["expert"]) if local_ev else None
    return {
        "n_messages": len(messages),
        "n_model_turns": len(turns),
        "action_seq": action_seq,
        "verdict_attempts": [v["verdict"] for v in verdicts],
        "verdict_turn_indices": [v["index"] for v in verdicts],
        "evidence_delivered": [{k: e[k] for k in ("index", "evidence_id", "expert", "capability", "measurement", "score", "raw_metric", "images")} for e in ev],
        "state_system_msgs": [{"index": m["index"], "text": m["text"]} for m in sys_msgs if "本会话状态" in m["text"]],
        "local_hints": [{"index": m["index"], "text": m["text"]} for m in sys_msgs if "局部证据" in m["text"] or "复核提示" in m["text"]],
        "last_check_msgs": [{"index": m["index"], "text": m["text"]} for m in lc],
        "post_evidence_first_turn": post,
        "post_local_first_judgment": post_local,
        "first_verdict_attempt": first_verdict_attempt,
        "final_report": (trace.get("final_verdict") or {}).get("report"),
        "final_reasoning": (trace.get("final_verdict") or {}).get("reasoning"),
        "final_synthesis": (trace.get("final_verdict") or {}).get("independent_synthesis") or (trace.get("final_verdict") or {}).get("synthesis"),
        "final_status": (trace.get("final_verdict") or {}).get("final_status"),
    }


def fmt_short(x, n=220):
    return re.sub(r"\s+", " ", str(x or ""))[:n]
