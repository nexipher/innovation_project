#!/usr/bin/env python3
"""§14.175 offline replay: old vs new spatial evidence facts and delivery.

Reuses cached TruFor/PIM maps and historical §14.173/§14.171 deep traces only;
it never runs a model or expert forward pass.
"""
from __future__ import annotations

import argparse
import csv
import glob
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from state_machine.candidate_regions import (  # noqa: E402
    build_candidates, build_candidates_with_spatial,
)
from state_machine.controller import (  # noqa: E402
    ForensicStateMachine, _pim_region_check,
)
from state_machine.evidence_tokenizer import EvidenceTokenizer  # noqa: E402
from state_machine.spatial_relations import (  # noqa: E402
    SPATIAL_RELATION_THRESHOLDS, relation_delivery_text,
)
from experts.pim import PIMExpert  # noqa: E402

TRUTH_PATH = ROOT / "dataset/eval80_standardized/offline/truth.json"
PILOT_EXP = ROOT / "sft_data/pilot50_cross_domain_14171_20261222"
STD_EXP = ROOT / "sft_data/eval30_standardized_14173_20261222"
OUT_DEFAULT = ROOT / "sft_data/spatial_evidence_coverage_14175_20261223/offline_replay"

# 16 representative cases: 6 mandatory + 5 historical double-expert + 5
# category/control samples (weak overlap, containment on real, natural high
# response, merged overlap, real document containment).
SELECTED = [
    "d65c4d2827e6735fec67",  # FFHQ 21781 containment multi
    "1a4ee05b9cc22fbf8fff",  # FFHQ 41624 overlap merged, multi-person
    "784c2b3d6420bf6a386a",  # FFHQ 9442 offline PIM good, historical TruFor only
    "26d2a7d1e34b48afe9fc",  # FFHQ 39674 single TruFor correct positive
    "7a272a2256dbb7023fdc",  # WildReceipt b1fe strong TruFor excluded
    "3c8f31eb3b9336ae10e0",  # SROIE 5753 strong TruFor excluded
    "1dcc59f630a123e8cc3a",  # FakeFlickr overlap merged + disjoint (both called)
    "1002b0012ba52394e29a",  # DocTamper all disjoint (both called)
    "bb29d2110f918ca9a06d",  # WildReceipt real partial overlap (both called)
    "560c77d0b100b6242463",  # FakeFlickr Real weak overlap
    "a0ed14a375e5ab35ca6a",  # FakeFlickr Real containment
    "dafe4755258675806829",  # COVERAGE Real overlap merged
    "9b01b82a9ae23a2dae71",  # FFHQ Diffusion Real natural high TruFor
    "1feeab705e89f06968c9",  # COVERAGE Real high response / natural structure
    "5756d305c231a1ebd53b",  # FFHQ GAN Real partial overlap (resized)
    "e84a05f71de3d35bdc8e",  # WildReceipt real containment x3
]


def _write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def _read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _load_records_lookup():
    lookup = {}
    for root in (PILOT_EXP, STD_EXP):
        for group in ("B_trufor", "C_pim"):
            for f in sorted(glob.glob(str(root / group / "batch*" / "records.json"))):
                for rec in _read_json(f):
                    lookup.setdefault(rec["sample_id"], {})[group] = rec
    return lookup


def _trace_index():
    out = {}
    for root in (PILOT_EXP / "E_deep", STD_EXP / "E_deep"):
        for f in glob.glob(str(root / "batch*" / "traces" / "*.json")):
            sid = Path(f).stem.rsplit("_", 1)[-1]
            out[sid] = Path(f)
    return out


def _synth_eid(sid: str, tool: str) -> str:
    return "E-" + hashlib.sha1(f"{sid}:{tool}".encode()).hexdigest()[:10]


def _load_maps(sid: str, lookup: dict):
    entry = lookup[sid]
    b = entry["B_trufor"]
    c = entry["C_pim"]
    tf = np.load(b["trufor"]["map_cache_path"], allow_pickle=True)
    pf = np.load(c["pim"]["map_cache_path"], allow_pickle=True)
    pim_map = pf["map_uint8"].astype(np.float32) / 255.0
    h, w = [int(v) for v in b["image_size"]]
    maps = {
        "trufor_expert": {"map": tf["map"], "conf": tf["conf"]},
        "pim_expert": {"map": pim_map, "conf": None},
    }
    return maps, h, w, b, c


def _hist_tokens(trace):
    by_source = {}
    for token in trace.get("evidence_chain") or []:
        if isinstance(token, dict) and token.get("source") in (
                "trufor_expert", "pim_expert"):
            by_source[token["source"]] = token
    return by_source


def _subset_equal(old, new, tol=1e-6):
    if isinstance(old, dict):
        if not isinstance(new, dict):
            return False
        return all(k in new and _subset_equal(v, new[k], tol)
                   for k, v in old.items())
    if isinstance(old, list):
        if not isinstance(new, list) or len(old) != len(new):
            return False
        return all(_subset_equal(a, b, tol) for a, b in zip(old, new))
    if isinstance(old, (int, float)) and not isinstance(old, bool):
        if not isinstance(new, (int, float)) or isinstance(new, bool):
            return False
        return abs(float(old) - float(new)) <= tol * max(1.0, abs(float(old)))
    return old == new


def _candidate_core(cand: dict) -> dict:
    return {k: v for k, v in cand.items()
            if k not in ("spatial_relations",)}


def _offline_pim_expert(pim_map: np.ndarray):
    class _OfflinePIM:
        def __init__(self):
            self._last_map = pim_map

        def region_summary(self, *args, **kwargs):
            return PIMExpert.region_summary(self, *args, **kwargs)

    return _OfflinePIM()


def _fsm_stub():
    fsm = object.__new__(ForensicStateMachine)
    fsm._call_by_source = {"trufor_expert": "trufor", "pim_expert": "pim"}
    fsm._capabilities = {}
    fsm._tool_id = lambda source: fsm._call_by_source.get(source, source)
    fsm._capability_key = lambda source: "local_manipulation"
    return fsm


def _build_replay_tokens(sid, maps, h, w, lookup, trace, relations_out=None):
    b = lookup[sid]["B_trufor"]
    c = lookup[sid]["C_pim"]
    hist = _hist_tokens(trace) if trace else {}
    tru_eid = (hist.get("trufor_expert") or {}).get("evidence_id") or _synth_eid(sid, "trufor")
    pim_eid = (hist.get("pim_expert") or {}).get("evidence_id") or _synth_eid(sid, "pim")
    if trace and pim_eid.startswith("E-") and not hist.get("pim_expert"):
        pim_eid = _synth_eid(sid, "pim")
    labels = {"trufor_expert": "trufor", "pim_expert": "pim"}
    ids = {"trufor_expert": tru_eid, "pim_expert": pim_eid}

    step1_t = build_candidates_with_spatial(
        {"trufor_expert": maps["trufor_expert"]}, h, w,
        source_labels=labels, evidence_ids=ids)
    step2 = build_candidates_with_spatial(
        maps, h, w, source_labels=labels, evidence_ids=ids,
        previous=step1_t["candidates"])
    # reverse-order bundle for offline check (PIM first, TruFor second)
    step1_p = build_candidates_with_spatial(
        {"pim_expert": maps["pim_expert"]}, h, w,
        source_labels=labels, evidence_ids=ids)
    step2_rev = build_candidates_with_spatial(
        maps, h, w, source_labels=labels, evidence_ids=ids,
        previous=step1_p["candidates"])

    tru_token = {
        "source": "trufor_expert", "call_id": "trufor",
        "capability": "local_manipulation", "evidence_id": tru_eid,
        "evidence_name": "manipulation_anomaly_score", "status": "measured",
        "support": "Uncertain", "raw_metric": (b.get("trufor") or {}).get("score"),
        "strength": (b.get("trufor") or {}).get("score"),
        "threshold": 0.5, "score_available": True, "model_delivered": "slim",
        "candidate_regions": step1_t["candidates"],
    }
    if hist.get("trufor_expert"):
        kept = {k: v for k, v in hist["trufor_expert"].items()
                if k not in ("candidate_regions", "candidate_spatial_relations",
                             "pim_region_check")}
        kept["candidate_regions"] = step1_t["candidates"]
        kept["evidence_id"] = tru_eid
        keept = kept
    else:
        keept = tru_token
    pim_token = {
        "source": "pim_expert", "call_id": "pim",
        "capability": "local_manipulation", "evidence_id": pim_eid,
        "evidence_name": "manipulation_probability_map", "status": "measured",
        "support": "Uncertain", "raw_metric": None, "strength": 0.5,
        "threshold": 0.5, "score_available": False, "model_delivered": "slim",
        "candidate_regions": step2["candidates"],
        "candidate_spatial_relations": step2["spatial_relations"],
        "candidate_spatial_relation_basis": "actual_response_mask",
        "candidate_spatial_relation_thresholds": dict(SPATIAL_RELATION_THRESHOLDS),
    }
    if hist.get("pim_expert"):
        kept = {k: v for k, v in hist["pim_expert"].items()
                if k not in ("candidate_regions", "candidate_spatial_relations",
                             "candidate_spatial_relation_basis",
                             "candidate_spatial_relation_thresholds",
                             "pim_region_check")}
        kept.update({
            "candidate_regions": step2["candidates"],
            "candidate_spatial_relations": step2["spatial_relations"],
            "candidate_spatial_relation_basis": "actual_response_mask",
            "candidate_spatial_relation_thresholds": dict(SPATIAL_RELATION_THRESHOLDS),
        })
        pim_token_update = kept
    else:
        pim_token_update = pim_token
    fake_pim = _offline_pim_expert(maps["pim_expert"]["map"])
    pim_check = _pim_region_check(
        fake_pim, None, None, step1_t["candidates"],
        step2["candidates"], h, w,
        spatial_relations=step2["spatial_relations"])
    if step2["spatial_relations"]:
        pim_check["candidate_spatial_relations"] = step2["spatial_relations"]
        pim_check["spatial_relation_thresholds"] = dict(SPATIAL_RELATION_THRESHOLDS)
    pim_token_update = dict(pim_token_update)
    pim_token_update["pim_region_check"] = pim_check
    fsm = _fsm_stub()
    new_note = ForensicStateMachine._deep_local_evidence_note(
        fsm, [keept, pim_token_update], "pim_expert")
    new_visible = EvidenceTokenizer.model_visible(pim_token_update, request_mode="deep")
    old_note = None
    old_visible = None
    old_token = None
    if hist.get("pim_expert"):
        old_token = hist["pim_expert"]
        old_visible = EvidenceTokenizer.model_visible(old_token, request_mode="deep")
        if trace:
            for hint in reversed(trace.get("metadata", {}).get(
                    "deep_local_evidence_hints") or []):
                if hint.get("source") == "pim_expert" or hint.get("tool") == "pim":
                    old_note = hint
                    break
    # TruFor note comparison (before/after; should be unchanged when no peers)
    old_tru_note = None
    if trace:
        for hint in trace.get("metadata", {}).get("deep_local_evidence_hints") or []:
            if hint.get("source") == "trufor_expert" or hint.get("tool") == "trufor":
                old_tru_note = hint
                break
    new_tru_note = ForensicStateMachine._deep_local_evidence_note(
        fsm, [keept], "trufor_expert")
    result = {
        "sample_id": sid,
        "step1_trufor": {
            "n": len(step1_t["candidates"]),
            "ids": [x["candidate_id"] for x in step1_t["candidates"]],
            "candidates_core": [_candidate_core(x) for x in step1_t["candidates"]],
            "spatial_relations": step1_t["spatial_relations"],
        },
        "step2_trufor_then_pim": {
            "n": len(step2["candidates"]),
            "ids": [x["candidate_id"] for x in step2["candidates"]],
            "candidates_core": [_candidate_core(x) for x in step2["candidates"]],
            "spatial_relations": step2["spatial_relations"],
            "thresholds": step2["spatial_relation_thresholds"],
        },
        "reverse_pim_then_trufor": {
            "step1_ids": [x["candidate_id"] for x in step1_p["candidates"]],
            "step2_n": len(step2_rev["candidates"]),
            "step2_ids": [x["candidate_id"] for x in step2_rev["candidates"]],
            "relation_types": [r["spatial_relation"]
                               for r in step2_rev["spatial_relations"]],
            "relations": step2_rev["spatial_relations"],
        },
        "pim_region_check_new": pim_check,
        "old_pim_visible": old_visible,
        "new_pim_visible": new_visible,
        "old_pim_note": old_note,
        "new_pim_note": new_note,
        "old_trufor_note": old_tru_note,
        "new_trufor_note": new_tru_note,
        "equivalence": {
            "step1_vs_legacy": _subset_equal(
                [_candidate_core(x) for x in step1_t["candidates"]],
                [_candidate_core(x) for x in build_candidates(
                    {"trufor_expert": maps["trufor_expert"]}, h, w,
                    source_labels=labels, evidence_ids=ids)]),
            "step2_vs_legacy": _subset_equal(
                [_candidate_core(x) for x in step2["candidates"]],
                [_candidate_core(x) for x in build_candidates(
                    maps, h, w, source_labels=labels, evidence_ids=ids,
                    previous=step1_t["candidates"])]),
            "reverse_vs_legacy": _subset_equal(
                [_candidate_core(x) for x in step2_rev["candidates"]],
                [_candidate_core(x) for x in build_candidates(
                    maps, h, w, source_labels=labels, evidence_ids=ids,
                    previous=step1_p["candidates"])]),
        },
    }
    if trace:
        hist_cmp = {"step1_hist_equal": None, "step2_hist_equal": None}
        if hist.get("trufor_expert", {}).get("candidate_regions"):
            hist_cmp["step1_hist_equal"] = _subset_equal(
                [_candidate_core(x) for x in hist["trufor_expert"]["candidate_regions"]],
                [_candidate_core(x) for x in step1_t["candidates"]])
            hist_cmp["step1_hist_n"] = len(hist["trufor_expert"]["candidate_regions"])
        if hist.get("pim_expert", {}).get("candidate_regions"):
            hist_cmp["step2_hist_equal"] = _subset_equal(
                [_candidate_core(x) for x in hist["pim_expert"]["candidate_regions"]],
                [_candidate_core(x) for x in step2["candidates"]])
            hist_cmp["step2_hist_n"] = len(hist["pim_expert"]["candidate_regions"])
        result["historical_candidate_equivalence"] = hist_cmp
    return result, step2, step2_rev


def _heatmap_composite(sid, maps, h, w, step1, step2, out_path: Path):
    out_path.parent.mkdir(parents=True, exist_ok=True)

    def color(arr):
        arr = np.clip(np.asarray(arr, dtype=np.float64) * 255.0, 0, 255).astype(np.uint8)
        rgb = cv2.applyColorMap(arr, cv2.COLORMAP_JET)
        return cv2.cvtColor(rgb, cv2.COLOR_BGR2RGB)

    def annotate(img, candidates, color_box, prefix):
        for cand in candidates:
            b = cand.get("bbox_pixels")
            if not (isinstance(b, list) and len(b) == 4):
                continue
            y0, x0, y1, x1 = [int(v) for v in b]
            col = color_box if prefix == "TruFor" else color_box
            cv2.rectangle(img, (x0, y0), (x1, y1), col, 2)
            cv2.putText(img, f"{prefix}:{cand.get('candidate_id')}",
                        (x0 + 2, max(12, y0 - 4)), cv2.FONT_HERSHEY_SIMPLEX,
                        0.35, col, 1, cv2.LINE_AA)
        return img

    t_map = np.asarray(maps["trufor_expert"]["map"], dtype=np.float64)
    t_conf = np.asarray(maps["trufor_expert"]["conf"], dtype=np.float64)
    p_map = np.asarray(maps["pim_expert"]["map"], dtype=np.float64)
    panels = []
    for title, arr, mode in (
            ("TruFor anomaly + candidates", t_map, "trufor"),
            ("TruFor reliability + candidates", t_conf, "trufor"),
            ("PIM response + candidates", p_map, "pim")):
        img = color(arr)
        img = cv2.resize(img, (w, h), interpolation=cv2.INTER_LINEAR)
        def _norm_to_px(nb):
            return (
                int(round(float(nb[0]) * h / 1000.0)),
                int(round(float(nb[1]) * w / 1000.0)),
                int(round(float(nb[2]) * h / 1000.0)),
                int(round(float(nb[3]) * w / 1000.0)),
            )

        # Draw all delivered candidates on all panels, with source-coded boxes.
        drawn_ids = set()
        for cand in step2.get("candidates", []):
            b = cand.get("bbox_pixels")
            if isinstance(b, list) and len(b) == 4:
                y0, x0, y1, x1 = [int(v) for v in b]
            else:
                nb = cand.get("bbox_normalized_1000")
                if not (isinstance(nb, list) and len(nb) == 4):
                    continue
                y0, x0, y1, x1 = _norm_to_px(nb)
            srcs = "+".join(cand.get("sources") or [])
            drawn_ids.add((srcs, str(cand.get("candidate_id"))))
            col = (0, 255, 0) if srcs == "trufor" else (
                (255, 0, 255) if srcs == "pim" else (255, 255, 255))
            cv2.rectangle(img, (x0, y0), (x1, y1), col, 2)
            cv2.putText(img, f"{cand.get('candidate_id')}:{srcs}",
                        (x0 + 2, max(12, y0 - 4)), cv2.FONT_HERSHEY_SIMPLEX,
                        0.35, col, 1, cv2.LINE_AA)
        # Historical/relation-only candidates (e.g. 21781 TruFor c3 outside
        # the current top-3) are drawn in cyan so multi-to-one relations stay
        # visible in the case heatmap.
        for relation in step2.get("spatial_relations") or []:
            for expert in ("trufor", "pim"):
                cid = relation.get(f"{expert}_candidate_id")
                if cid is None or (expert, str(cid)) in drawn_ids:
                    continue
                nb = relation.get(f"{expert}_bbox_normalized_1000")
                if not (isinstance(nb, list) and len(nb) == 4):
                    continue
                y0, x0, y1, x1 = _norm_to_px(nb)
                drawn_ids.add((expert, str(cid)))
                cv2.rectangle(img, (x0, y0), (x1, y1), (0, 255, 255), 2)
                cv2.putText(img, f"{cid}:{expert}(relation-only)",
                            (x0 + 2, max(12, y0 - 4)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.32,
                            (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(img, title, (6, 18), cv2.FONT_HERSHEY_SIMPLEX,
                    0.48, (255, 255, 255), 1, cv2.LINE_AA)
        panels.append(img)
    composite = np.concatenate(panels, axis=1)
    max_w = 1500
    if composite.shape[1] > max_w:
        scale = max_w / float(composite.shape[1])
        composite = cv2.resize(composite, (max_w, int(round(composite.shape[0] * scale))))
    cv2.imwrite(str(out_path), cv2.cvtColor(composite, cv2.COLOR_RGB2BGR),
                [int(cv2.IMWRITE_JPEG_QUALITY), 82])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=OUT_DEFAULT)
    ap.add_argument("--selected", default=",".join(SELECTED))
    ap.add_argument("--no-heatmaps", action="store_true")
    args = ap.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    selected = [x.strip() for x in args.selected.split(",") if x.strip()]
    truth = _read_json(TRUTH_PATH)
    truth_by = {t["sample_id"]: t for t in truth}
    lookup = _load_records_lookup()
    traces = _trace_index()
    missing_lookup = [t["sample_id"] for t in truth if t["sample_id"] not in lookup]
    if missing_lookup:
        raise SystemExit(f"missing expert cache records: {missing_lookup[:5]}")

    # 1) all-80 scan: candidate equivalence, relation categories, historical
    scan_rows = []
    equivalence_counts = Counter()
    relation_type_samples = Counter()
    relation_pair_counts = Counter()
    for t in truth:
        sid = t["sample_id"]
        if sid not in lookup:
            continue
        maps, h, w, _b, _c = _load_maps(sid, lookup)
        trace = None
        if sid in traces:
            try:
                trace = _read_json(traces[sid])
            except Exception:
                trace = None
        res, step2, step2_rev = _build_replay_tokens(
            sid, maps, h, w, lookup, trace)
        eq = res.get("equivalence") or {}
        for k, v in eq.items():
            if v:
                equivalence_counts[k] += 1
        hist_eq = res.get("historical_candidate_equivalence") or {}
        for k, v in hist_eq.items():
            if k.endswith("_equal") and v is True:
                equivalence_counts[k] += 1
        rels = step2["spatial_relations"]
        rtypes = [r["spatial_relation"] for r in rels]
        for rt in set(rtypes):
            relation_type_samples[rt] += 1
        for rt in rtypes:
            relation_pair_counts[rt] += 1
        hist = _hist_tokens(trace) if trace else {}
        scan_rows.append({
            "sample_id": sid, "dataset": t.get("dataset"),
            "source_id": t.get("source_id"), "label": t.get("label"),
            "local": t.get("local"), "truth_group": t.get("group"),
            "resized": t.get("resized"),
            "historical_local_tokens": "|".join(
                k.replace("_expert", "") for k in sorted(hist)),
            "step1_n": len(step1 := res["step1_trufor"]["ids"]),
            "step1_ids": "|".join(step1),
            "step2_n": res["step2_trufor_then_pim"]["n"],
            "step2_ids": "|".join(res["step2_trufor_then_pim"]["ids"]),
            "relation_types": "|".join(rtypes),
            "relation_types_unique": "|".join(sorted(set(rtypes))),
            "relation_count": len(rels),
            "merge_count": sum(
                1 for c in res["step2_trufor_then_pim"]["candidates_core"]
                if "merged_from" in c),
            "equivalence_legacy": all(eq.values()) if eq else False,
            "equivalence_historical_step1": hist_eq.get("step1_hist_equal"),
            "equivalence_historical_step2": hist_eq.get("step2_hist_equal"),
            "reverse_order_relation_types": "|".join(
                res["reverse_pim_then_trufor"]["relation_types"]),
            "reverse_equivalence_legacy": eq.get("reverse_vs_legacy"),
        })
        if sid in selected and not args.no_heatmaps:
            _heatmap_composite(
                sid, maps, h, w, None, step2,
                out / "heatmaps" / f"{sid}_spatial_heatmap.jpg")
    fields = list(scan_rows[0].keys()) if scan_rows else []
    with (out / "all80_spatial_scan.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(scan_rows)
    _write_json(out / "all80_spatial_summary.json", {
        "n": len(scan_rows),
        "equivalence_true_counts": dict(equivalence_counts),
        "relation_type_sample_counts": dict(relation_type_samples),
        "relation_pair_counts": dict(relation_pair_counts),
        "relation_pairs_total": sum(relation_pair_counts.values()),
        "selected": selected,
        "historical_trace_coverage": sum(1 for r in scan_rows
                                          if r["historical_local_tokens"]),
        "all_step1_legacy_equal": all(
            r["equivalence_legacy"] for r in scan_rows),
        "historical_all_equal": all(
            (r["equivalence_historical_step1"] in (True, None))
            and (r["equivalence_historical_step2"] in (True, None))
            for r in scan_rows),
    })

    # 2) detailed selected cases + 21781 special analysis
    case_rows = []
    details = []
    for sid in selected:
        if sid not in truth_by:
            raise SystemExit(f"selected sample not in truth80: {sid}")
        t = truth_by[sid]
        maps, h, w, _b, _c = _load_maps(sid, lookup)
        trace = _read_json(traces[sid]) if sid in traces else None
        res, step2, step2_rev = _build_replay_tokens(
            sid, maps, h, w, lookup, trace)
        rec = {
            "sample_id": sid, "truth": {
                "dataset": t.get("dataset"), "source_id": t.get("source_id"),
                "label": t.get("label"), "local": t.get("local"),
                "truth_group": t.get("group"), "resized": t.get("resized"),
            },
            **res,
        }
        _write_json(out / "cases" / f"{sid}.json", rec)
        details.append(rec)
        # 21781 also emits explicit CSV/markdown extraction.
        if sid == "d65c4d2827e6735fec67":
            rels = res["step2_trufor_then_pim"]["spatial_relations"]
            csv_rows = []
            for r in rels:
                csv_rows.append({
                    "trufor_candidate": r["trufor_candidate_id"],
                    "pim_candidate": r["pim_candidate_id"],
                    "spatial_relation": r["spatial_relation"],
                    "containment": r["containment"],
                    "mask_iou": r["mask_iou"],
                    "trufor_covered_by_pim": r["trufor_covered_by_pim"],
                    "pim_covered_by_trufor": r["pim_covered_by_trufor"],
                    "trufor_area_pixels": r["trufor_area_pixels"],
                    "pim_area_pixels": r["pim_area_pixels"],
                    "pim_mask_mean": (r.get("pim_in_trufor_mask") or {}).get("mean_response"),
                    "pim_mask_peak": (r.get("pim_in_trufor_mask") or {}).get("peak_response"),
                    "pim_mask_high_fraction": (r.get("pim_in_trufor_mask") or {}).get("high_response_fraction"),
                    "pim_mask_trufor_reliability_mean": (r.get("pim_in_trufor_mask") or {}).get("trufor_reliability_mean"),
                    "trufor_mask_mean": (r.get("trufor_in_pim_mask") or {}).get("mean_response"),
                    "trufor_mask_reliability_mean": (r.get("trufor_in_pim_mask") or {}).get("reliability_mean"),
                    "pim_bbox_mean": ((r.get("bbox_response_stats") or {}).get("pim_in_trufor_bbox") or {}).get("mean_response"),
                    "pim_bbox_peak": ((r.get("bbox_response_stats") or {}).get("pim_in_trufor_bbox") or {}).get("peak_response"),
                    "pim_bbox_high_fraction": ((r.get("bbox_response_stats") or {}).get("pim_in_trufor_bbox") or {}).get("high_response_fraction"),
                    "merged_by_existing_rule": r["merged_by_existing_rule"],
                })
            if csv_rows:
                with (out / "ffhq21781_relations.csv").open(
                        "w", encoding="utf-8", newline="") as fh:
                    cw = csv.DictWriter(fh, fieldnames=list(csv_rows[0]))
                    cw.writeheader()
                    cw.writerows(csv_rows)
            _write_json(out / "ffhq21781_before_after.json", {
                "sample_id": sid,
                "old_note": res.get("old_pim_note"),
                "new_note": res.get("new_pim_note"),
                "old_pim_region_check_prior": (
                    (res.get("old_pim_visible") or {}).get("pim_region_check") or {}
                ).get("prior_candidate_regions"),
                "new_pim_region_check_prior": (
                    res.get("pim_region_check_new") or {}).get("prior_candidate_regions"),
                "old_visible_candidates": (
                    res.get("old_pim_visible") or {}).get("candidate_regions"),
                "new_visible_candidates": (
                    res.get("new_pim_visible") or {}).get("candidate_regions"),
                "new_candidate_spatial_relations": (
                    res.get("new_pim_visible") or {}).get("candidate_spatial_relations"),
                "relations": rels,
                "historical_candidate_equivalence": res.get(
                    "historical_candidate_equivalence"),
                "equivalence": res.get("equivalence"),
            })
        rels = res["step2_trufor_then_pim"]["spatial_relations"]
        case_rows.append({
            "sample_id": sid, "dataset": t.get("dataset"),
            "source_id": t.get("source_id"), "label": t.get("label"),
            "local": t.get("local"), "truth_group": t.get("group"),
            "resized": t.get("resized"),
            "historical_local_tokens": "|".join(
                k.replace("_expert", "") for k in sorted(
                    _hist_tokens(trace) if trace else {})),
            "old_has_pim_note": bool(res.get("old_pim_note")),
            "old_note_mentions_not_merged_or_overlap": (
                "未记录" in str((res.get("old_pim_note") or {}).get("note", ""))
                or "同区 mask 交叠" in str((res.get("old_pim_note") or {}).get("note", ""))
                or "没有记录到" in str((res.get("old_pim_note") or {}).get("note", ""))),
            "new_note_has_spatial_relation": any(
                k in str((res.get("new_pim_note") or {}).get("note", ""))
                for k in ("空间包含", "同区重合", "部分重合", "轻微交集", "空间分离")),
            "relation_types": "|".join(r["spatial_relation"] for r in rels),
            "relation_count": len(rels),
            "trufor_candidate_count": len(res["step1_trufor"]["ids"]),
            "step2_candidate_count": res["step2_trufor_then_pim"]["n"],
            "same_candidate_order": (
                res["step2_trufor_then_pim"]["ids"]),
            "legacy_equivalent": all((res.get("equivalence") or {}).values()),
            "historical_step1_equal": (res.get("historical_candidate_equivalence") or {}).get("step1_hist_equal"),
            "historical_step2_equal": (res.get("historical_candidate_equivalence") or {}).get("step2_hist_equal"),
            "reverse_order_relation_types": "|".join(
                res["reverse_pim_then_trufor"]["relation_types"]),
        })
    with (out / "selected_cases_summary.csv").open(
            "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(case_rows[0]))
        w.writeheader()
        w.writerows(case_rows)
    _write_json(out / "offline_replay_summary.json", {
        "schema": "spatial_evidence_offline_replay_14175/1",
        "selected_n": len(selected),
        "selected": selected,
        "all80_scan": json.loads((out / "all80_spatial_summary.json").read_text()),
        "case_rows": case_rows,
        "notes": [
            "Reuses existing cached TruFor/PIM maps and historical traces; no model or expert inference was run.",
            "Before evidence text is the historical trace deep_local_evidence_hint when PIM was actually called; for samples where historical E only called TruFor, old_pim_note is null and new_note is the hypothetical cached PIM return used for offline analysis.",
            "Equivalence compares all legacy candidate fields (ID/order/bbox/sources/rank/per_source/merge/overlap values) against the old implementation and historical trace snapshots; additive spatial fields are ignored.",
        ],
    })
    print(json.dumps({
        "out": str(out),
        "scan_n": len(scan_rows),
        "selected_n": len(selected),
        "all_step1_legacy_equal": all(
            r["equivalence_legacy"] for r in scan_rows),
        "historical_all_equal": all(
            (r["equivalence_historical_step1"] in (True, None))
            and (r["equivalence_historical_step2"] in (True, None))
            for r in scan_rows),
        "relation_counts_all80": dict(relation_type_samples),
        "relation_pair_counts": dict(relation_pair_counts),
        "relation_pairs_total": sum(relation_pair_counts.values()),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
